"""웹앱의 원인 추적 화면 자료를 만든다. 실행: python3 -m pipeline.issues.webapp

저장소에 있는 파일만 읽는다(공시 원자료 불필요). 결과: web/data/{종목}_impact.json, 금액 단위 억원.
"""
from __future__ import annotations

import json
from itertools import combinations
from typing import Any, Dict, List

from pipeline import ledger, metrics
from pipeline.issues.attribute import CONFIRMED, active, attribute, effect_of, level, recognized
from pipeline.issues.dashboard import ACCOUNT, BOARD, CERTAINTY, KIND, dart_url, eok, r2, short
from pipeline.issues.run import ISSUES, analyze

OUT = ledger.DATA.parents[1] / "web" / "data"
STOCKS = ("030200", "017670", "032640")
# 사안 유형 -> 화면의 원인 묶음
GROUP = {"security_incident": "보안 이슈", "litigation_regulation": "외부 위험", "restructuring": "경영 조치", "asset_sale": "경영 조치",
         "shareholder_return": "경영 조치", "large_contract": "경영 조치", "impairment": "자산가치", "equity_revaluation": "자산가치"}
STATUS = {"ongoing": "진행 중", "closed": "마무리됨", "litigation": "소송 중"}
BODY = {"board": "이사회", "regulator": "규제기관", "management": "경영진"}


def seat(kind: str, account: str) -> str:
    """항목이 재무제표에서 놓이는 자리."""
    if account.startswith("provision"):
        return "provision"
    if kind == "impairment":
        return "impairment"
    effect = effect_of(kind, account)
    return {"operating": "operating", "non_operating": "non_operating"}.get(effect or "", "other")


def build(stock: str) -> Dict[str, Any]:
    doc = json.loads((ISSUES / f"{stock}.json").read_text(encoding="utf-8"))
    series = ledger.load(stock).series()
    assets = {r["period"]: r["total_assets"] for r in json.loads((ledger.DATA / "ledger" / f"{stock}_CFS.json").read_text(encoding="utf-8"))}
    state = analyze(stock)
    if state["publish_status"] == "blocked":
        raise SystemExit(f"{stock}: 검증 실패로 내보내지 않음")
    flagged = {f["claim_id"] for f in state["claim_flags"]}
    ready = [p for p in sorted(series["total_equity"]) if metrics.compute(series, p)["ROE"]["value"] is not None]
    last = ready[-1]

    quarters = []
    for p in ready:
        m = metrics.compute(series, p)
        quarters.append({"period": p, "label": short(p), "roe": r2(m["ROE"]["value"]), "roi": r2(m["ROI"]["value"]),
                         "oi": eok(metrics.ltm(series["operating_income"], p)), "ni": eok(metrics.ltm(series["net_income"], p)),
                         "assets": eok(assets[p]), "liabilities": eok(assets[p] - series["total_equity"][p]), "equity": eok(series["total_equity"][p]), "debt": eok(series["total_debt"][p])})

    pairs: Dict[str, Any] = {}
    for a, b in combinations(ready, 2):
        pairs[f"{a}|{b}"] = {}
        for name, v in attribute(series, doc, a, b)["metrics"].items():
            left = [v["change"] - v["denominator_effect_pp"] - sum(r[k] for r in v["issues"]) for k in ("low_pp", "high_pp")]
            pairs[f"{a}|{b}"][name] = {
                "capital": r2(v["denominator_effect_pp"]), "rest": [r2(x) for x in left],
                "issues": {r["issue_id"]: {"low": r2(r["low_pp"]), "high": r2(r["high_pp"]), "unknown": len(r["claims_unknown"]), "split": bool(r["claims_allocated"]), "top_down": r["high_method"] == "top_down"}
                           for r in v["issues"] if r["low_pp"] or r["high_pp"] or r["claims_unknown"]}}

    kinds = {i["issue_id"]: i["type"] for i in doc["issues"]}
    claims: List[Dict[str, Any]] = []
    for c in active(doc["claims"]):
        span = [c["recognized_period"]] if isinstance(c["recognized_period"], str) else c["recognized_period"]
        cit = c["citation"]
        claims.append({"issue": c["issue_id"], "decision": c.get("decision_id") or "", "account": ACCOUNT[c["account"]], "seat": seat(kinds[c["issue_id"]], c["account"]),
                       "from": span[0], "to": span[-1], "when": short(span[0]) + (f"~{short(span[-1])}" if len(span) > 1 else ""), "amount": eok(c["amount_krw_m"]),
                       "ltm": {p: eok(recognized(c, p)) for p in ready},  # 최근 4개 분기에 들어간 금액. null은 금액이나 분기를 모름
                       "certainty": CERTAINTY[c["amount_certainty"]], "sure": c["amount_certainty"] in CONFIRMED and c["attribution_certainty"] == "direct",
                       "checked": c["claim_id"] not in flagged and bool(cit.get("quote")), "split": bool(c.get("allocation")),
                       "quote": cit.get("quote") or cit.get("source_title") or "", "url": cit.get("source_url") or (dart_url(cit["rcept_no"]) if cit.get("rcept_no") else "")})

    issues = []
    for i in doc["issues"]:
        now = {m: [r2(x) for x in level(series, doc, i["issue_id"], m, last)] for m in ("ROE", "ROI")}
        issues.append({"key": i["issue_id"], "title": i["title"], "kind": KIND[i["type"]], "group": GROUP[i["type"]], "since": short(i["occurred_period"]),
                       "status": STATUS.get(i["status"], ""), "segment": i.get("segment") or "", "entity": i.get("entity") or "", "now": now})

    decisions = [{"id": d["decision_id"], "issue": d["issue_id"], "date": d.get("decided_at") or "날짜 미확인", "body": BODY[d["body"]], "title": d["title"],
                  "result": d.get("result") or "", "planned": None if d["planned_amount_krw_m"] is None else abs(eok(d["planned_amount_krw_m"]))} for d in doc["decisions"]]
    # 앞으로의 위험·계획은 KT만 공시를 조사해 두었다
    watch = json.loads((BOARD / "watch.json").read_text(encoding="utf-8"))["rows"] if stock == "030200" else None
    window = doc["windows"][0]
    return {"stock": stock, "latest": last, "base": window["base"], "target": window["target"], "quarters": quarters, "issues": issues, "claims": claims,
            "decisions": decisions, "watch": watch, "pairs": pairs}


def main() -> None:
    for stock in STOCKS:
        out = OUT / f"{stock}_impact.json"
        out.write_text(json.dumps(build(stock), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(out.name, out.stat().st_size)


if __name__ == "__main__":
    main()
