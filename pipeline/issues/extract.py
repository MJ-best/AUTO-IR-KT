"""공시 원문에서 사안·안건·영향 항목 후보를 뽑아 검토 대기열을 만든다.

실행: python3 -m pipeline.issues.extract --stocks 017670 030200 032640
결과는 pipeline/data/issues/candidates/{종목}.json. 후보는 자동으로 계산에 들어가지 않는다(review.py에서 승인).
어떤 말을 찾을지는 playbooks/*.json의 detect에 있다.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pipeline import ledger
from pipeline.issues import filing
from pipeline.issues.collect import RAW, collect
from pipeline.issues.verify import amounts_in

PLAYBOOKS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (Path(__file__).parent / "playbooks").glob("*.json")}
OUT = ledger.DATA / "issues" / "candidates"
MATERIAL = 0.001  # 자본총계의 0.1% = ROE 0.1%p. 이보다 작은 항목은 건수만 센다
INCOME = {"provision_reversal", "non_operating_income", "cost_saving"}
NOW = r"당기|당반기|당분기"
UNKNOWN = re.compile(r"(?:추정|측정|예측|산정)할 수 (?:없|있는 상황이 아)|예측하기 어렵|조사를? ?받고 있")
PENDING = re.compile(r"소송 ?(?:금액|가액)|청구 ?금액|과징금.{0,60}(?:취소|행정소송)")
SANCTION = re.compile(r"^(20\d\d)\s*[.년]\s*(\d{1,2})\s*[.월]\s*(\d{1,2})\D.*?과징금")
quarter = lambda y, q: f"{y}Q{q}"


def account_of(text: str) -> Optional[str]:
    """문장·행 이름 -> 계정. 앞의 규칙이 우선한다."""
    for pattern, account in (
        (r"과징금|과태료", "non_operating_expense"), (r"환입", "provision_reversal"), (r"충당부채", "provision_expense"),
        (r"차감|감면|위약금 ?면제|수익|매출", "revenue"), (r"손상차손", "non_operating_expense"), (r"비용|위로금|지출", "operating_expense"),
    ):
        if re.search(pattern, text):
            return account
    return None


def cost_amounts(sentence: str) -> List[float]:
    """비용·과징금 등에 바로 붙은 금액만. '영업이익은 … 8,095억원을 기록' 같은 총액은 뺀다."""
    out, start = [], 0
    for m in re.finditer(r"\d[\d,.조억백만천\s]*원", sentence):
        before = sentence[max(start, m.start() - 45):m.start()]
        start = m.end()
        if re.search(r"과징금|과태료|비용|위로금|면제|감면|보상|환입|손실|패키지", before) and not re.search(r"(?:증가|감소|기록|달성)\S*\s*$|(?:이익|매출액?)[은이]?\s*$", before):
            out += amounts_in(m.group())
    return out


def scan(raw: str, report: Tuple[int, int]) -> Dict[str, Any]:
    """정기보고서 1건 -> 관측값, 안건, 금액을 알 수 없는 의무, 자본총계."""
    obs, unknown, sanctions, contingent, equity, entities = [], [], [], [], None, set()
    for row in filing.rows(raw):
        entities.add(row.entity)
        if equity is None and re.fullmatch(r"자본 ?총계|자본", row.label):
            equity = next((v.amount for v in row.values if v.scope == "CFS" and not v.member), None)
        for kind, pb in PLAYBOOKS.items():
            for rule in pb.get("detect", {}).get("rows", []):
                pattern = pb["detect"]["terms"] if rule["label"] == "@terms" else rule["label"]
                if len(row.label) > 90 or not re.search(pattern, row.label) or re.search(rule.get("exclude", r"$^"), row.label):
                    continue
                account = rule.get("account") or account_of(row.label)
                values = [v for v in row.values if v.period and v.cumulative and v.amount and not (kind == "asset_sale" and v.amount < 0)]  # 처분이익의 음수는 현금흐름표 조정
                if "member" in rule:
                    values = [v for v in values if rule["member"] in v.member]
                else:
                    totals = {(v.period, v.scope) for v in values if not v.member}
                    values = [v for v in values if not v.member or (not rule.get("total") and (v.period, v.scope) not in totals)]
                three_months = {(v.period, v.scope, v.member): v.amount for v in row.values if v.period and not v.cumulative}
                for v in values:
                    recent = three_months.get((v.period, v.scope, v.member))
                    obs.append({"type": kind, "account": account, "label": re.sub(r"\s", "", row.label), "entity": row.entity, "fy": v.period[0], "q": v.period[1],
                                "scope": v.scope, "amount": abs(v.amount), "recent": None if recent is None else recent * (1 if v.amount > 0 else -1), "quote": row.quote, "unit": row.unit,
                                "needs_issue": rule.get("only_with_issue", False), "one_per_period": rule.get("one_per_period", False)})
                break
    for s in dict.fromkeys(filing.sentences(raw)):
        d = SANCTION.match(s) if len(s) < 3000 else None
        if d and 1 <= int(d[2]) <= 12:
            sanctions += [{"date": f"{d[1]}-{int(d[2]):02d}-{int(d[3]):02d}", "amount": a, "quote": s} for a in amounts_in(s[d.end() - 3:])[:1]]
        if len(s) > 700:
            continue
        if PENDING.search(s):
            contingent += [{"amount": a, "quote": s} for a in amounts_in(s)]
        for kind, pb in PLAYBOOKS.items():
            hit = re.search(pb.get("detect", {}).get("terms", r"$^"), s)
            if not hit:
                continue
            if UNKNOWN.search(s) and re.search(r"의무|사고|소송|피해", s) and kind == "security_incident":
                unknown.append({"type": kind, "quote": s})
            if not re.search(rf"{NOW}|전기|전반기|전분기", s) or kind in ("impairment", "asset_sale"):
                continue  # 기간이 적히지 않은 금액은 어느 재무제표에 잡혔는지 알 수 없다
            for amount in cost_amounts(s):
                fy, q = report if re.search(NOW, s) else (report[0] - 1, report[1])
                obs.append({"type": kind, "account": account_of(s), "label": f"문장:{amount:.0f}", "entity": None, "fy": fy, "q": q, "scope": None,
                            "amount": amount, "recent": None, "quote": s, "unit": None, "needs_issue": False, "one_per_period": False})
    board = [{"date": d, "title": t, "result": r, "type": k} for d, t, r in dict.fromkeys(filing.agenda(raw))
             for k, pb in PLAYBOOKS.items() if re.search(pb.get("detect", {}).get("terms", r"$^") + "|" + pb.get("detect", {}).get("board_terms", r"$^"), t)]
    return {"observations": obs, "unknown": unknown, "board": board, "sanctions": sanctions, "contingent": contingent, "equity": equity, "entities": entities}


def scan_event(raw: str, name: str, date: str) -> Optional[Dict[str, Any]]:
    """수시공시 1건 -> 회사가 직접 밝힌 사건·원인 문장."""
    text = filing.strip_tags(raw)
    cause = re.search(r"변동 ?주요 ?원인\s*(.+?)\s*\d\.\s*이사회", text)
    body = cause[1] if cause else re.sub(r"^.*?(?=1\. )", "", text)
    types = [k for k, pb in PLAYBOOKS.items() if re.search(pb.get("detect", {}).get("terms", r"$^"), body)]
    if not cause and not types:
        return None
    if not cause:
        hit = min(m.start() for k in types for m in [re.search(PLAYBOOKS[k]["detect"]["terms"], body)] if m)
        body = body[max(0, hit - 120):hit + 280]
    claimed = re.search(r"청구금액\(원\)\s*([\d,]+)", text)
    extra = {"claimed_krw_m": round(float(claimed[1].replace(",", "")) / 1e6)} if claimed else {}
    return {**extra, "date": date, "name": re.sub(r"\s+", " ", name), "types": types, "kind": "cause" if cause else "event", "quote": body[:400]}


def build_claims(observations: List[Dict[str, Any]], collected: set, entity_reports: Dict[str, set]) -> List[Dict[str, Any]]:
    """같은 항목의 누적 관측값을 이어 분기별 금액으로 나눈다."""
    groups: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for o in observations:
        groups[(o["type"], o["account"], "" if o["one_per_period"] else o["label"], o["scope"] or "CFS", o["entity"])].append(o)
    first_year = min(collected)[0]  # 그 전 연도는 비교 열로만 나온 값이라 계산 구간 밖이다
    claims = []
    for (kind, account, _, scope, entity), items in groups.items():
        reports = entity_reports.get(entity, set()) if entity else collected  # 자회사가 아직 안 나온 보고서는 0이 아니라 모름
        values = defaultdict(set)
        for o in items:
            if o["unit"] and o["scope"] is None:
                values[(o["report"], o["fy"], o["q"])].add(round(o["amount"]))
        mixed = any(len(v) > 1 for v in values.values())
        for fy in sorted({o["fy"] for o in items if o["fy"] >= first_year}):
            at: Dict[int, Dict[str, Any]] = {}
            for o in sorted((o for o in items if o["fy"] == fy), key=lambda o: o["report"]):
                old = at.get(o["q"])
                # 같은 보고서에 여러 줄이면 큰 값(합계), 보고서가 다르면 나중 보고서
                same = old is not None and round(o["amount"]) == round(old["amount"])
                if old is None or o["report"] > old["report"] or o["amount"] > old["amount"]:
                    at[o["q"]] = {**o, "recent": old["recent"]} if same and o["recent"] is None else o
                elif same and old["recent"] is None:
                    at[o["q"]] = {**old, "recent": o["recent"]}
            before, last = 0.0, 0
            for q in sorted(at):
                o, delta = at[q], at[q]["amount"] - before
                known = max([last] + [x for x in range(1, q) if (fy, x) in reports])  # 여기까지는 보고서에 없던 금액
                gap, start = known + 1 < q, known + 1
                note = f"{quarter(fy, start)}~{quarter(fy, q)} 사이 금액이 적힌 보고서가 없어 기간을 나누지 못함" if gap else None
                if mixed:
                    note = "이름이 같은 행이 여러 개라 금액이 섞였을 수 있음"
                parts = [(start, q, delta, o["amount"], last == 0, note)]
                if last < q - 1 and o["unit"]:
                    # 바로 앞 분기에 같은 이름의 행이 없다. 새로 생긴 금액일 수도, 행 이름만 바뀐 누적액일 수도 있다
                    if o["recent"] is not None:
                        earlier = delta - o["recent"]
                        parts = [(last + 1, q - 1, earlier, before + earlier, False, note if last + 1 < q - 1 else None),
                                 (q, q, o["recent"], o["amount"], False, "이름이 같은 행이 여러 개라 금액이 섞였을 수 있음" if mixed else None)]
                    elif not note:
                        parts = [(start, q, delta, o["amount"], last == 0, "앞 분기 보고서에 같은 이름의 행이 없고 3개월 금액도 없어, 앞 분기 금액이 포함됐을 수 있음")]
                for first, end, amount, cumulative, first_seen, note in parts:
                    if abs(amount) < 0.5:
                        continue
                    claims.append({"type": kind, "account": account, "scope": scope, "entity": entity, "fy": fy, "q": end, "start": first, "amount": amount,
                                   "cumulative": cumulative, "quoted": o["amount"], "first_seen": first_seen, "needs_issue": o["needs_issue"], "label": o["label"],
                                   "quote": o["quote"], "unit": o["unit"], "rcept_no": o["rcept_no"], "note": note})
                before, last = o["amount"], q
    return claims


def merge(claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """연결·별도, 문장·표에 겹쳐 나온 같은 금액을 하나로 모은다. 연결 재무제표의 표를 대표로 쓴다."""
    out: List[Dict[str, Any]] = []
    for c in sorted(claims, key=lambda c: (c["scope"] != "CFS", c["unit"] is None)):
        same = next((o for o in out if (o["type"], o["fy"]) == (c["type"], c["fy"]) and (
            abs(o["cumulative"] - c["cumulative"]) <= 0.002 * o["cumulative"]
            or (o["q"] == c["q"] and o["account"] == c["account"] and o["scope"] == "CFS" and c["scope"] == "OFS" and o["label"] == c["label"]))), None)
        if same:
            same["evidence"].append(c["quote"])
            same["account"] = same["account"] or c["account"]
            if (c["q"], -c["start"]) < (same["q"], -same["start"]):  # 먼저 보고된 분기가 실제 인식 시점이다
                same.update({k: c[k] for k in ("q", "start", "amount", "note", "first_seen")})
                if round(c["quoted"]) != round(c["cumulative"]) or round(same["quoted"]) != round(same["cumulative"]):
                    same.update({k: c[k] for k in ("cumulative", "quoted", "quote", "unit", "rcept_no")})  # 금액과 인용문이 어긋나지 않게
        else:
            out.append({**c, "evidence": [c["quote"]]})
    return out


def link_fines(claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """'과징금 134,799'처럼 이유가 없는 과징금을, 같은 금액을 보안사고와 함께 적은 문장이 있으면 보안사고로 옮긴다."""
    terms = PLAYBOOKS["security_incident"]["detect"]["terms"]
    for c in claims:
        if c["type"] == "litigation_regulation" and any(re.search(terms, e) for e in c["evidence"]):
            c["type"] = "security_incident"
            c["quote"], c["unit"] = next((e, None) for e in c["evidence"] if re.search(terms, e)) if c["unit"] is None else (c["quote"], c["unit"])
    out: List[Dict[str, Any]] = []
    for c in claims:
        same = next((o for o in out if o["type"] == c["type"] and o["fy"] == c["fy"] and abs(o["cumulative"] - c["cumulative"]) <= 0.002 * o["cumulative"]), None)
        if same:
            same["evidence"] += c["evidence"]
        else:
            out.append(c)
    return out


def matches(claim: Dict[str, Any], known: Dict[str, Any], issues: Dict[str, Any]) -> bool:
    span = known["recognized_period"]
    span = [span] if isinstance(span, str) else span
    return (known.get("amount_krw_m") is not None and issues[known["issue_id"]]["type"] == claim["type"] and claim["account"] == known["account"]
            and quarter(claim["fy"], claim["q"]) in span
            and min(abs(claim[k] - abs(known["amount_krw_m"])) for k in ("amount", "cumulative")) <= 0.01 * abs(known["amount_krw_m"]))


def extract(stock: str, filings: List[Dict[str, Any]], registered: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    registered = registered or {"issues": [], "claims": [], "decisions": []}
    entity_reports: Dict[str, set] = defaultdict(set)
    observations, board, unknown, sanctions, contingent, events, equity = [], {}, {}, {}, {}, [], None
    for f in filings:
        raw = filing.read_raw(RAW / f["rcept_no"])
        if not f["period"]:
            e = scan_event(raw, f["name"], f["date"])
            if e:
                events.append({**e, "rcept_no": f["rcept_no"]})
            continue
        found = scan(raw, tuple(f["period"]))
        equity = found["equity"] or equity
        for name in found["entities"]:
            entity_reports[name].add(tuple(f["period"]))
        observations += [{**o, "rcept_no": f["rcept_no"], "report": tuple(f["period"])} for o in found["observations"]]
        for b in found["board"]:
            board.setdefault((b["date"], re.sub(r"\s", "", b["title"])), {**b, "rcept_no": f["rcept_no"]})
        for s in found["sanctions"]:
            sanctions.setdefault((s["date"], round(s["amount"])), {**s, "rcept_no": f["rcept_no"]})
        contingent = {round(x["amount"]): {**x, "rcept_no": f["rcept_no"]} for x in found["contingent"]}  # 진행 중인 소송은 최근 보고서 것만
        for u in found["unknown"]:
            unknown.setdefault(u["type"], {**u, "rcept_no": f["rcept_no"], "period": quarter(*f["period"])})
    collected = {tuple(f["period"]) for f in filings if f["period"]}
    claims = link_fines(merge(build_claims(observations, collected, entity_reports)))
    floor = (equity or 0) * MATERIAL
    for c in claims:  # 처분일이 적힌 과징금은 그 분기로 좁힌다
        day = next((d for d, a in sanctions if abs(a - c["cumulative"]) <= 0.002 * c["cumulative"] and d[:4] == str(c["fy"])), None)
        if day and "과징금" in c["quote"] and c["first_seen"] and (int(day[5:7]) + 2) // 3 <= c["q"]:
            c.update(q=(int(day[5:7]) + 2) // 3, start=(int(day[5:7]) + 2) // 3, note=f"처분일 {day} 기준")
    small = [c for c in claims if abs(c["amount"]) < floor]
    claims = [c for c in claims if abs(c["amount"]) >= floor]

    # 사안: 유형별로 처음 드러난 분기부터 하나로 묶는다. 이미 등록된 사안이 있으면 거기에 붙인다
    seen = defaultdict(list)
    for d, k in [(e["date"], k) for e in events for k in e["types"]] + [(b["date"], b["type"]) for b in board.values()]:
        seen[k].append(quarter(int(d[:4]), (int(d[5:7]) + 2) // 3))
    for c in claims:
        if not c["needs_issue"]:
            seen[c["type"]].append(quarter(c["fy"], c["start"]))
    issues = {i["issue_id"]: i for i in registered["issues"]}
    known_issue = {i["type"]: i for i in reversed(registered["issues"])}  # 같은 유형이 여럿이면 먼저 등록된 사안
    if known_issue.get("security_incident"):
        seen["security_incident"].append(known_issue["security_incident"]["occurred_period"])
    out_claims = []
    for c in claims:
        first = min(seen[c["type"]], default=None)
        end = quarter(c["fy"], c["q"])
        if c["needs_issue"] and (first is None or first > end):
            continue  # 이어 붙일 사안이 없는 충당부채 변동
        start, note = c["start"], c["note"]
        if c["type"] == "security_incident" and c["first_seen"] and c["q"] == 4 and first[:4] == str(c["fy"]) and first < end and not c["needs_issue"] and start == 4:
            start, note = int(first[-1]), "사업보고서에 연간 금액만 있어 사고 분기부터 고르게 나눔"
        period = [quarter(c["fy"], q) for q in range(start, c["q"] + 1)]
        sign = 1 if (c["account"] in INCOME or c["type"] == "asset_sale") else -1
        if c["needs_issue"]:
            note = "사안과의 연결은 추정. 같은 사안의 다른 비용과 겹치는지 확인 필요"
        if c["scope"] == "OFS":
            note = "별도 재무제표에만 있음. 연결에서는 지워졌을 수 있음"
        known = next((k for k in registered["claims"] if matches(c, k, issues)), None)
        # 언론·회사 발표로만 등록된 항목을 공시에서 찾았으면 근거를 바꿀 후보다
        status = "pending" if not known else "registered" if known["amount_certainty"] == "disclosed" else "upgrade"
        out_claims.append({
            "candidate_id": f"{stock}-{c['type']}-{c['account']}-{end}-{abs(c['amount']):.0f}",
            "status": status, "registered_claim_id": known and known["claim_id"],
            "type": c["type"], "issue_id": known_issue.get(c["type"], {}).get("issue_id") or f"{stock}-{c['type']}-{first}",
            "account": c["account"], "amount_krw_m": round(sign * c["amount"]), "recognized_period": period[0] if len(period) == 1 else period,
            "amount_certainty": "disclosed", "attribution_certainty": "inferred" if c["needs_issue"] or c["type"] == "litigation_regulation" else "direct",
            "scope": c["scope"], "entity": c["entity"], "note": note, "mentions": len(set(c["evidence"])),
            "citation": {"source_type": "filing", "rcept_no": c["rcept_no"], "quote": c["quote"], **({"quote_unit": c["unit"], "cumulative_krw_m": round(c["quoted"])} if c["unit"] else {})},
        })
    return {
        "stock_code": stock, "filings_read": len(filings), "materiality_krw_m": round(floor),
        "claims": sorted(out_claims, key=lambda c: (c["type"], -abs(c["amount_krw_m"]))),
        "unquantified": sorted(unknown.values(), key=lambda u: u["type"]),
        "decisions": sorted(board.values(), key=lambda b: (b["date"], b["title"])),
        "sanctions": [s for s in sorted(sanctions.values(), key=lambda s: s["date"]) if s["amount"] >= floor],
        "contingent": [x for x in sorted(contingent.values(), key=lambda x: -x["amount"]) if x["amount"] >= floor],
        "events": events, "below_materiality": len(small),
    }


def main() -> None:
    from pipeline.adapters.dart import DartClient, load_env
    from pipeline.fetch_timeseries import known_corp_code

    ap = argparse.ArgumentParser(description="공시에서 사안·금액 후보 추출")
    ap.add_argument("--stocks", nargs="+", default=["017670", "030200", "032640"])
    ap.add_argument("--since", default="20250101")
    ap.add_argument("--refresh", action="store_true", help="공시 목록을 다시 받는다")
    args = ap.parse_args()
    load_env(ledger.DATA.parent.parent / ".env")
    client = DartClient(cache_dir=ledger.DATA / "cache")
    OUT.mkdir(parents=True, exist_ok=True)
    for sc in args.stocks:
        path = ledger.DATA / "issues" / f"{sc}.json"
        registered = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        corp = known_corp_code(sc) or client.get_corp_code(sc)["corp_code"]
        res = extract(sc, collect(client, sc, corp, args.since, args.refresh), registered)
        old = OUT / f"{sc}.json"
        rejected = {c["candidate_id"] for c in json.loads(old.read_text(encoding="utf-8"))["claims"] if c["status"] == "rejected"} if old.exists() else set()
        for c in res["claims"]:
            if c["candidate_id"] in rejected:
                c["status"] = "rejected"
        (OUT / f"{sc}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report(res)


def report(res: Dict[str, Any]) -> None:
    print(f"\n[{res['stock_code']}] 공시 {res['filings_read']}건 → 금액 후보 {len(res['claims'])}, 안건 {len(res['decisions'])}, 회사 설명 {len(res['events'])}, 기준({res['materiality_krw_m']:,}백만원) 미만 {res['below_materiality']}")
    for c in res["claims"]:
        mark = {"registered": "등록됨", "upgrade": "근거 보강", "rejected": "기각"}.get(c["status"], "검토")
        print(f"  [{mark}] {c['type']} {c['account']} {c['amount_krw_m']:,} {c['recognized_period']} {c['entity'] or ''} | {c['citation']['quote'][:90]}")
    for d in res["decisions"]:
        print(f"  안건 {d['date']} {d['type']} {d['result']} {d['title'][:70]}")
    for s in res["sanctions"]:
        print(f"  처분 {s['date']} {s['amount']:,.0f}백만원 {s['quote'][:80]}")
    for x in res["contingent"]:
        print(f"  우발 {x['amount']:,.0f}백만원 {x['quote'][:110]}")
    for e in res["events"]:
        print(f"  공시 {e['date']} {e['types']} {e['quote'][:110]}")
    for u in res["unquantified"]:
        print(f"  금액 미상 {u['type']} {u['period']} {u['quote'][:110]}")


if __name__ == "__main__":
    main()
