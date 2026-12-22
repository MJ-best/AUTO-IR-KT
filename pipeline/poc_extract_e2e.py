"""Phase 0 PoC: Extract L1 -> L2 -> L3 -> L4 E2E JSON for KT (2026Q3) from OpenDART."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "pipeline/data/raw"
XML_PATH = RAW_DIR / "filings/20261116001593/20261116001593.xml"
CFS_PATH = RAW_DIR / "kt_cfs_2026Q3.json"
OUT_PATH = ROOT / "pipeline/data/kt_2026q3_e2e.json"


def strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&nbsp;|&#160;", " ", s)
    s = re.sub(r"&amp;", "&", s)
    s = re.sub(r"&lt;", "<", s)
    s = re.sub(r"&gt;", ">", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_int(val: str) -> Optional[int]:
    if not val:
        return None
    cleaned = val.replace(",", "").replace(" ", "").strip()
    if cleaned in ("-", "", "—"):
        return 0
    neg = False
    if cleaned.startswith("(") and cleaned.endswith(")"):
        neg = True
        cleaned = cleaned[1:-1]
    try:
        n = int(cleaned)
        return -n if neg else n
    except ValueError:
        return None


def extract_section(raw: str, title_substr: str) -> str:
    m = re.search(rf"<TITLE[^>]*>[^<]*{re.escape(title_substr)}[^<]*</TITLE>", raw)
    if not m:
        return ""
    start = m.start()
    next_m = re.search(r"<TITLE[^>]*>", raw[m.end() :])
    end = m.end() + next_m.start() if next_m else min(len(raw), start + 120000)
    return raw[start:end]


def parse_dart_tables(section_xml: str) -> List[List[List[str]]]:
    """Parse DART XML tables supporting TD, TH, TE, TU cell tags."""
    tables = re.findall(r"<TABLE[^>]*>.*?</TABLE>", section_xml, flags=re.DOTALL | re.IGNORECASE)
    parsed: List[List[List[str]]] = []
    for tbl in tables:
        rows: List[List[str]] = []
        for tr in re.findall(r"<TR[^>]*>(.*?)</TR>", tbl, flags=re.DOTALL | re.IGNORECASE):
            cells = [
                strip_tags(c)
                for c in re.findall(
                    r"<(?:TD|TH|TE|TU)[^>]*>(.*?)</(?:TD|TH|TE|TU)>",
                    tr,
                    flags=re.DOTALL | re.IGNORECASE,
                )
            ]
            if any(cells):
                rows.append(cells)
        if rows:
            parsed.append(rows)
    return parsed


def build_l1_financials(cfs_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Standardize L1 financial summary (KRW millions for consistency with segment footnotes)."""
    def find_amt(sj_divs: List[str], keywords: List[str], field: str = "thstrm_amount") -> Optional[int]:
        for r in cfs_rows:
            if r.get("sj_div") in sj_divs:
                nm = r.get("account_nm", "")
                if any(kw == nm or kw in nm for kw in keywords):
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        return None

    rev_3m = find_amt(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_amount")
    rev_ytd = find_amt(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_add_amount")
    cost_3m = find_amt(["IS", "CIS"], ["영업비용"], "thstrm_amount")
    cost_ytd = find_amt(["IS", "CIS"], ["영업비용"], "thstrm_add_amount")
    op_3m = find_amt(["IS", "CIS"], ["영업이익"], "thstrm_amount")
    op_ytd = find_amt(["IS", "CIS"], ["영업이익"], "thstrm_add_amount")
    assets = find_amt(["BS"], ["자산총계"], "thstrm_amount")
    liabilities = find_amt(["BS"], ["부채총계"], "thstrm_amount")
    equity = find_amt(["BS"], ["자본총계"], "thstrm_amount")

    # Convert KRW won -> KRW million (백만원)
    to_m = lambda x: round(x / 1_000_000) if x is not None else None

    return {
        "unit": "KRW_MILLION",
        "income_statement": {
            "revenue_3m": to_m(rev_3m),
            "revenue_ytd": to_m(rev_ytd),
            "operating_cost_3m": to_m(cost_3m),
            "operating_cost_ytd": to_m(cost_ytd),
            "operating_income_3m": to_m(op_3m),
            "operating_income_ytd": to_m(op_ytd),
            "operating_margin_3m_pct": round((op_3m / rev_3m) * 100, 2) if (op_3m and rev_3m) else None,
            "operating_margin_ytd_pct": round((op_ytd / rev_ytd) * 100, 2) if (op_ytd and rev_ytd) else None,
        },
        "balance_sheet": {
            "total_assets": to_m(assets),
            "total_liabilities": to_m(liabilities),
            "total_equity": to_m(equity),
        },
    }


def build_l2_segments(raw_xml: str, l1_inc: Dict[str, Any]) -> Dict[str, Any]:
    """Parse Note 28 (Segment Reporting - Consolidated) including YoY comparison & L1 reconciliation."""
    sec = extract_section(raw_xml, "28. 부문별 보고 (연결)")
    tables = parse_dart_tables(sec)

    descriptions: Dict[str, str] = {}
    perf_tables: List[List[List[str]]] = []

    for tbl in tables:
        flat_hdr = " ".join(tbl[0]) if tbl else ""
        if "내용" in flat_hdr and len(tbl) >= 4:
            for r in tbl[1:]:
                if len(r) >= 2:
                    descriptions[r[-2]] = r[-1]
        elif "영업수익" in flat_hdr and "영업이익" in flat_hdr and len(tbl) >= 6:
            perf_tables.append(tbl)

    def extract_perf_map(tbl: List[List[str]]) -> Dict[str, Dict[str, int]]:
        result: Dict[str, Dict[str, int]] = {}
        for r in tbl[2:]:
            # Find first numeric index
            num_start = None
            for i, c in enumerate(r):
                if parse_int(c) is not None and any(ch.isdigit() for ch in c):
                    num_start = i
                    break
            if num_start is None or num_start == 0:
                continue
            label = r[num_start - 1]
            # Special disambiguation for '부문 합계' vs '부문간 제거'
            if "제거" in " ".join(r[:num_start]):
                label = "부문간 제거(조정)"
            nums = [parse_int(c) for c in r[num_start:]]
            nums = [n for n in nums if n is not None]
            if len(nums) >= 4:
                result[label] = {
                    "revenue_3m": nums[0],
                    "revenue_ytd": nums[1],
                    "operating_income_3m": nums[2],
                    "operating_income_ytd": nums[3],
                }
        return result

    cur_map = extract_perf_map(perf_tables[0]) if len(perf_tables) >= 1 else {}
    prev_map = extract_perf_map(perf_tables[1]) if len(perf_tables) >= 2 else {}

    segments: List[Dict[str, Any]] = []
    reconciliation: Dict[str, Any] = {}

    for name, cur in cur_map.items():
        prev = prev_map.get(name, {})
        rev_3m = cur["revenue_3m"]
        op_3m = cur["operating_income_3m"]
        prev_rev = prev.get("revenue_3m")
        prev_op = prev.get("operating_income_3m")

        entry = {
            "segment_id": re.sub(r"[^a-zA-Z0-9가-힣]+", "_", name).strip("_"),
            "name": name,
            "description": descriptions.get(name.replace("부문", ""), descriptions.get(name, "")),
            "revenue_3m": rev_3m,
            "revenue_ytd": cur["revenue_ytd"],
            "revenue_3m_yoy_pct": round(((rev_3m - prev_rev) / abs(prev_rev)) * 100, 2) if prev_rev else None,
            "operating_income_3m": op_3m,
            "operating_income_ytd": cur["operating_income_ytd"],
            "operating_income_3m_yoy_pct": round(((op_3m - prev_op) / abs(prev_op)) * 100, 2) if prev_op else None,
            "operating_margin_3m_pct": round((op_3m / rev_3m) * 100, 2) if rev_3m else None,
        }
        if any(k in name for k in ("합계", "제거", "조정")):
            reconciliation[name] = entry
        else:
            segments.append(entry)

    # Verify exact match with L1 consolidated income statement
    total_row = reconciliation.get("부문의 합계 합계", {})
    reconciled = (
        total_row.get("revenue_3m") == l1_inc.get("revenue_3m")
        and total_row.get("operating_income_3m") == l1_inc.get("operating_income_3m")
    )

    return {
        "unit": "KRW_MILLION",
        "source_section": "28. 부문별 보고 (연결)",
        "reconciled_with_l1": reconciled,
        "segments": segments,
        "reconciliation": reconciliation,
    }


def infer_segment_and_tags(title: str, effect: str) -> Dict[str, Any]:
    """Rule-based baseline mapper (to be upgraded with LLM extractor in Phase 1)."""
    text = f"{title} {effect}".lower()
    if any(k in text for k in ("클라우드", "cloud", "반도체", "리벨리온", "idc", "ms", "마이크로소프트", "팔란티어", "llm", "믿:음", "ax", "aicc")):
        seg = "ICT / Cloud & AI"
    elif any(k in text for k in ("지니", "미디어", "tv", "콘텐츠", "음성", "광고")):
        seg = "미디어/콘텐츠"
    elif any(k in text for k in ("5g", "6g", "오픈랜", "open ran", "기지국", "위성", "uam", "양자", "네트워크", "구내망")):
        seg = "ICT (네트워크/통신)"
    else:
        seg = "ICT (전사/공통)"

    tags = []
    if any(k in text for k in ("b2b", "사업", "상품화", "신규", "출시", "유치", "광고", "솔루션")):
        tags.append("revenue_driver")
    if any(k in text for k in ("효율", "자동화", "절감", "품질", "진단", "최적화")):
        tags.append("cost_efficiency")
    if any(k in text for k in ("기지국", "망", "위성", "인프라", "gpu", "반도체", "구축")):
        tags.append("capex")
    if not tags:
        tags.append("strategic_rd")
    return {"mapped_segment": seg, "impact_tags": tags}


def build_l3_l4_org_and_projects(raw_xml: str, rcept_no: str) -> Dict[str, Any]:
    """Extract L3 org units and L4 R&D projects with source citations."""
    # L3 Org Units from Section 6
    sec6 = extract_section(raw_xml, "6. (제조서비스업)주요계약 및 연구개발활동")
    t6 = parse_dart_tables(sec6)
    org_units: List[Dict[str, Any]] = []
    current_div = "연구개발/기술조직"
    for tbl in t6:
        if any("주요 업무" in " ".join(r) for r in tbl):
            for r in tbl:
                if len(r) == 3 and r[0] != "주요 업무":
                    current_div = r[0]
                    org_units.append({"division": current_div, "team": r[1], "responsibility": r[2]})
                elif len(r) == 2 and r[0] != "주요 업무":
                    org_units.append({"division": current_div, "team": r[0], "responsibility": r[1]})

    # L4 Projects from Detailed Table 4 (연구개발 실적)
    sec_rd = extract_section(raw_xml, "4. 연구개발 실적")
    rd_tables = parse_dart_tables(sec_rd)
    projects: List[Dict[str, Any]] = []
    dart_url = f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}"

    proj_idx = 1
    for ti, tbl in enumerate(rd_tables):
        if len(tbl) < 2:
            continue
        header = " ".join(tbl[0])
        if "연구개발 실적" not in header:
            continue
        for r in tbl[1:]:
            if len(r) < 2 or not r[0]:
                continue
            title = r[0]
            effect = r[1]
            inferred = infer_segment_and_tags(title, effect)
            projects.append(
                {
                    "project_id": f"kt_2026q3_rd_{proj_idx:03d}",
                    "title": title,
                    "expected_impact": effect,
                    "mapped_segment": inferred["mapped_segment"],
                    "impact_tags": inferred["impact_tags"],
                    "citation": {
                        "source_type": "DART_FILING",
                        "rcept_no": rcept_no,
                        "section": f"상세표-4. 연구개발 실적 (Table {ti})",
                        "url": dart_url,
                    },
                }
            )
            proj_idx += 1

    return {"org_units": org_units, "projects": projects}


def main() -> None:
    cfs_rows = json.loads(CFS_PATH.read_text(encoding="utf-8"))
    raw_xml = XML_PATH.read_text(encoding="utf-8", errors="ignore")
    rcept_no = "20261116001593"

    l1 = build_l1_financials(cfs_rows)
    l2 = build_l2_segments(raw_xml, l1["income_statement"])
    l3_l4 = build_l3_l4_org_and_projects(raw_xml, rcept_no)

    e2e_doc = {
        "schema_version": "0.1-poc",
        "company": {
            "corp_code": "00190321",
            "stock_code": "030200",
            "name": "케이티 (KT)",
        },
        "period": "2026Q3",
        "rcept_no": rcept_no,
        "L1_financials": l1,
        "L2_segments": l2,
        "L3_org_units": l3_l4["org_units"],
        "L4_projects": l3_l4["projects"],
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(e2e_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    # Print verification report
    print("=== AUTO-IR Phase 0 PoC Verification Report (KT 2026Q3) ===")
    inc = l1["income_statement"]
    print(f"\n[L1 전사 연결 손익계산서 (백만원)]")
    print(f"  영업수익: 3Q {inc['revenue_3m']:,} | 누적 {inc['revenue_ytd']:,}")
    print(f"  영업비용: 3Q {inc['operating_cost_3m']:,} | 누적 {inc['operating_cost_ytd']:,}")
    print(f"  영업이익: 3Q {inc['operating_income_3m']:,} ({inc['operating_margin_3m_pct']}%) | 누적 {inc['operating_income_ytd']:,} ({inc['operating_margin_ytd_pct']}%)")

    print(f"\n[L2 사업부문별 실적 ({len(l2['segments'])}개 부문 추출, 단위: 백만원, L1 대사 일치={l2['reconciled_with_l1']})]")
    for s in l2["segments"]:
        rev_yoy = f"{s['revenue_3m_yoy_pct']:+.1f}%" if s.get("revenue_3m_yoy_pct") is not None else "-"
        op_yoy = f"{s['operating_income_3m_yoy_pct']:+.1f}%" if s.get("operating_income_3m_yoy_pct") is not None else "-"
        print(f"  - {s['name']}: 매출 {s['revenue_3m']:,} ({rev_yoy} YoY) | 영업이익 {s['operating_income_3m']:,} ({op_yoy} YoY, OPM {s['operating_margin_3m_pct']}%)")
    if l2["reconciliation"]:
        print("  [L1 ↔ L2 대사(Reconciliation)]")
        for k, v in l2["reconciliation"].items():
            print(f"    * {k}: 매출(3Q) {v['revenue_3m']:,} / 영업이익(3Q) {v['operating_income_3m']:,}")

    print(f"\n[L3 추출된 조직/팀 단위]: {len(l3_l4['org_units'])}개")
    for u in l3_l4["org_units"][:6]:
        print(f"  - {u['division']} > {u['team']}: {u['responsibility'][:50]}")

    print(f"\n[L4 추출된 실제 프로젝트]: 총 {len(l3_l4['projects'])}개 (모두 DART 원문 근거 포함)")
    for p in l3_l4["projects"][:6]:
        print(f"  - [{p['mapped_segment']}] {p['title'][:55]} | tags={p['impact_tags']}")

    print(f"\nSaved E2E JSON -> {OUT_PATH}")


if __name__ == "__main__":
    main()
