"""DART 공시 원문 XML -> 표의 행, 문장, 이사회 안건.

표의 숫자에는 XBRL 문맥(ACONTEXT)이 붙어 있어 연결·별도, 당기·전기, 3개월·누적을 추측 없이 읽는다.
예: CFY2026dTQA_…_ConsolidatedMember = 2026년 3분기 누적, 연결
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from pipeline.extractors.dart_parser import strip_tags

UNIT = {"백만원": 1.0, "천원": 0.001, "원": 0.000001, "억원": 100.0}
_CTX = re.compile(r"(B?P|C)FY(\d{4})[de](FY|HY|FQ|TQ)([AQ]?)(?:_|$)")
_SCOPE = re.compile(r"StatementsAxis_ifrs-full_(Consolidated|Separate)Member(.*)")
_NUM = re.compile(r"\(?-?\d[\d,]*(?:\.\d+)?\)?|-")
_QUARTER = {"FQ": 1, "HY": 2, "TQ": 3, "FY": 4}


@dataclass
class Value:
    amount: float               # 백만원, 표에 적힌 부호
    period: Optional[Tuple[int, int]] = None  # (사업연도, 누적 분기 수)
    cumulative: bool = True     # False면 3개월 값
    scope: Optional[str] = None  # CFS / OFS
    member: str = ""            # 합계 열이면 빈 문자열


@dataclass
class Row:
    label: str
    quote: str
    unit: str
    entity: Optional[str] = None  # 표 앞 제목에 적힌 회사. 태그 없는 표에만 붙인다
    values: List[Value] = field(default_factory=list)


def read_raw(folder: Path) -> str:
    """접수 폴더에서 본문(가장 큰 파일)을 읽는다. 나머지는 첨부 감사보고서다."""
    data = max(folder.glob("*.xml"), key=lambda p: p.stat().st_size).read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("cp949", errors="replace")
    return re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)


def number(text: str) -> Optional[float]:
    text = text.strip()
    if not _NUM.fullmatch(text) or text == "-":
        return None
    value = float(text.strip("()-").replace(",", ""))
    return -value if text[0] in "(-" else value


def parse_context(ctx: str) -> Tuple[Optional[Tuple[int, int]], bool, Optional[str], str]:
    m, s = _CTX.match(ctx), _SCOPE.search(ctx)
    period = (int(m[2]), _QUARTER[m[3]]) if m else None
    member = s[2] if s else ""
    if "CarryingAmountAccumulated" in member:  # 값이 하나뿐인 표에 붙는 기본 축
        member = ""
    return period, not (m and m[4] == "Q"), {"Consolidated": "CFS", "Separate": "OFS"}[s[1]] if s else None, member


def _header_periods(cells: List[str]) -> List[Tuple[int, int]]:
    out = []
    for c in cells:
        m = re.search(r"(20\d\d)년?\s*(반기|[13]분기)?", c)
        if m:
            out.append((int(m[1]), {"반기": 2, "1분기": 1, "3분기": 3}.get(m[2] or "", 4)))
    return out


def _heading_entity(gap: str, current: Optional[str]) -> Optional[str]:
    """표 사이의 짧은 제목에서 회사 이름을 읽는다. '○ 넥스트커넥트㈜', '[3] 부동산사업 : ㈜케이티에스테이트가. 최근 …'"""
    parts = re.split(r"</TITLE>", gap, flags=re.I)
    if len(parts) > 1:
        current = None  # 장이 바뀌면 앞 회사는 이어지지 않는다
    for block in re.split(r"</?P[^>]*>|<BR[^>]*>", parts[-1], flags=re.I):
        block = re.split(r"[가-하]\.\s", strip_tags(block))[0]
        m = re.search(r"(?:㈜|\(주\)|주식회사)\s*([가-힣A-Za-z0-9&]+)|([가-힣A-Za-z0-9&]+)\s*(?:㈜|\(주\))", block)
        if m and len(block) <= 60 and not block.endswith("다."):
            current = m[1] or m[2]
    return current


def rows(raw: str) -> Iterator[Row]:
    unit, headers, entity, table_end = None, [], None, 0
    token = re.compile(r"\(\s*단위\s*[::]\s*([^)<]*)\)|</?TABLE[^>]*>|<TR[^>]*>(.*?)</TR>", re.S | re.I)
    for m in token.finditer(raw):
        if m[1] is not None:
            unit = next((u for u in ("백만원", "천원", "억원", "원") if u in m[1].replace(" ", "")), None)
            continue
        if m[2] is None:
            if m[0].startswith("</"):
                table_end = m.end()
            else:
                headers, entity = [], _heading_entity(raw[table_end:m.start()], entity)
            continue
        inner = re.search(r"\(\s*단위\s*[::]\s*([^)<]*)\)", m[2])
        if inner:
            unit = next((u for u in ("백만원", "천원", "억원", "원") if u in inner[1].replace(" ", "")), unit)
        cells = [(strip_tags(c), a) for a, c in re.findall(r"<T[DHEU]([^>]*)>(.*?)</T[DHEU]>", m[2], re.S | re.I)]
        first = next((i for i, (t, _) in enumerate(cells) if _NUM.fullmatch(t)), len(cells))
        if first == len(cells):
            headers = _header_periods([t for t, _ in cells]) or headers
            continue
        label = " ".join(t for t, _ in cells[:first]).strip()
        if not label or unit is None:
            continue
        row, body = Row(label, strip_tags(m[2]), unit), cells[first:]
        tagged = any("ACONTEXT" in a for _, a in body)
        row.entity = None if tagged else entity
        step = len(body) // len(headers) if headers and not tagged and len(body) % len(headers) == 0 else 0
        for i, (text, attrs) in enumerate(body):
            n = number(text)
            if n is None:
                continue
            ctx = re.search(r'ACONTEXT="([^"]+)"', attrs)
            if ctx:
                period, cumulative, scope, member = parse_context(ctx[1])
                row.values.append(Value(n * UNIT[unit], period, cumulative, scope, member))
            elif step and i % step == 0:
                row.values.append(Value(n * UNIT[unit], headers[i // step]))
        if row.values:
            yield row


def sentences(raw: str) -> List[str]:
    text = strip_tags(re.sub(r"</(?:P|TR|TABLE|TITLE)>", " ¶ ", raw, flags=re.I))
    out = []
    for block in text.split("¶"):
        out += [s.strip() for s in re.split(r"(?<=다\.)\s*", block) if s.strip()]
    return out


def agenda(raw: str) -> Iterator[Tuple[str, str, str]]:
    """이사회 표 -> (개최일, 안건, 결과). 한 회차에 안건이 여럿이면 날짜는 첫 행에만 있다."""
    for table in re.findall(r"<TABLE[^>]*>.*?</TABLE>", raw, re.S | re.I):
        if not re.search(r"가결|안건|의안", table):
            continue
        day = None
        for tr in re.findall(r"<TR[^>]*>(.*?)</TR>", table, re.S | re.I):
            cells = [strip_tags(c) for c in re.findall(r"<T[DHEU][^>]*>(.*?)</T[DHEU]>", tr, re.S | re.I)]
            for c in cells:
                d = re.fullmatch(r"\D{0,3}(\d{4}|\d\d)\s*[.\-년/]\s*(\d{1,2})\s*[.\-월/]\s*(\d{1,2})\D{0,4}", c)
                if d and 1 <= int(d[2]) <= 12:
                    day = f"{int(d[1]) % 100 + 2000}-{int(d[2]):02d}-{int(d[3]):02d}"
                    break
            result = next((c for c in cells if len(c) < 15 and re.search(r"가결|부결|보고|승인|보류", c)), None)
            title = max((c for c in cells if c != result), key=len, default="")
            if day and result and len(title) > 5:
                yield day, title, result
