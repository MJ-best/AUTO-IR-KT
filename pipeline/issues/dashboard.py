"""KT IR 이슈 영향 대시보드용 데이터. 실행: python3 -m pipeline.issues.dashboard [--stock 030200]

숫자는 모두 원장, 등록 사안, 기여도 엔진에서 온다. 화면은 계산하지 않고 그리기만 한다.
공시 원문(pipeline/data/raw)이 있어야 부문 실적과 인용문을 확인할 수 있다.
"""
from __future__ import annotations

import argparse
import json
import re
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List

from pipeline import ledger, metrics
from pipeline.extractors import dart_parser
from pipeline.issues import filing
from pipeline.issues.attribute import CONFIRMED, active, attribute, effect_of, level
from pipeline.issues.collect import period_of
from pipeline.issues.extract import OUT as CANDIDATES
from pipeline.issues.extract import RAW
from pipeline.issues.run import ISSUES, analyze

BOARD = Path(__file__).resolve().parents[2] / "analysis" / "out_ir"
SEGMENTS = ["ICT", "금융", "위성방송", "부동산", "기타"]
KIND = {"security_incident": "보안사고", "asset_sale": "자산 매각", "impairment": "손상차손", "restructuring": "구조조정", "litigation_regulation": "소송·규제", "equity_revaluation": "지분 평가"}
ACCOUNT = {"provision_expense": "충당부채 전입", "provision_reversal": "충당부채 환입", "non_operating_expense": "영업외비용", "non_operating_income": "영업외수익",
           "revenue": "매출·영업이익", "operating_expense": "영업비용", "capex": "투자"}
CERTAINTY = {"disclosed": "공시", "company_statement": "회사 발표", "estimated": "추정", "unknown": "금액 미확인"}
dart_url = lambda r: f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={r}"
short = lambda p: f"{p[2:4]}.{p[-1]}Q"
eok = lambda v: None if v is None else round(v / 100)
r2 = lambda v: None if v is None else round(v, 2)
squash = lambda s: re.sub(r"\s+", " ", s).strip()


def controlling(stock: str) -> Dict[str, float]:
    """회사 정의 ROE(%): 지배주주순이익 최근 4개 분기 / 지배지분."""
    ni, eq = {}, {}
    for path in sorted((ledger.DATA / "raw").glob(f"{stock}_cfs_*.json")):
        tag = path.stem[-6:]
        doc = json.loads(path.read_text(encoding="utf-8"))
        rows = doc if isinstance(doc, list) else doc["list"]
        pick = lambda key, div: next((r for r in rows if r.get("account_id") == key and r["sj_div"] in div), None)
        p, e = pick("ifrs-full_ProfitLossAttributableToOwnersOfParent", ("IS", "CIS")), pick("ifrs-full_EquityAttributableToOwnersOfParent", ("BS",))
        if not p or not e:
            continue
        q = f"{tag[:4]}Q4" if tag.endswith("FY") else tag
        eq[q] = float(e["thstrm_amount"]) / 1e6
        ni[q] = float(p["thstrm_amount"]) / 1e6
    for y in {q[:4] for q in ni}:  # 사업보고서는 연간이라 앞 세 분기를 뺀다
        parts = [ni.get(f"{y}Q{i}") for i in (1, 2, 3)]
        if f"{y}Q4" in ni:
            ni[f"{y}Q4"] = None if None in parts else ni[f"{y}Q4"] - sum(parts)
    return {q: metrics.ltm(ni, q) / eq[q] * 100 for q in eq if metrics.ltm(ni, q) is not None}


def segments(stock: str) -> Dict[str, Dict[str, float]]:
    """부문 -> 분기별 영업이익(백만원). 연간에서 3분기 누적을 빼 4분기를 만든다."""
    three: Dict[str, Dict[str, float]] = {s: {} for s in SEGMENTS + ["조정"]}
    ytd: Dict[tuple, float] = {}
    for f in json.loads((ledger.DATA / "raw" / f"disclosures_{stock}.json").read_text(encoding="utf-8")):
        per = period_of(f["report_nm"])
        if not per or not list((RAW / f["rcept_no"]).glob("*.xml")):
            continue
        _, sec = dart_parser.extract_section_any(filing.read_raw(RAW / f["rcept_no"]), [r"(?:부문별\s*보고|부문별\s*정보|부문정보|영업부문).*연결"])
        tables = [t for t in dart_parser.parse_dart_tables(sec) if len(t) > 5 and "영업수익" in " ".join(t[0]) and "영업이익" in " ".join(t[0])]
        for back, table in enumerate(tables[:2]):  # 당기, 전기
            year, q, got = per[0] - back, per[1], {}
            for row in table[1:]:
                nums = [n for n in (dart_parser.parse_int(c) for c in row) if n is not None]
                text = [c for c in row if c and dart_parser.parse_int(c) is None]
                if len(nums) not in (3, 6) or not text:
                    continue
                name = "조정" if "조정" in " ".join(text) or "제거" in " ".join(text) else text[-1].replace("부문", "").strip()
                if text[-1] == "부문 합계" and name != "조정":  # 조정 표가 여러 행으로 쪼개지면 두 번째 '부문 합계'가 제거 금액이다
                    name = "조정" if "합계" in got else "합계"
                pair = (nums[1], nums[1]) if len(nums) == 3 else (nums[2], nums[3])  # (3개월, 누적) 영업이익
                if name in SEGMENTS + ["조정", "합계"]:
                    got.setdefault(name, pair)
            got.pop("합계", None)
            for name, (m3, cum) in got.items():
                ytd[(name, year, q)] = cum
                if q < 4:
                    three[name][f"{year}Q{q}"] = m3
    for (name, year, q), v in ytd.items():
        if q == 4 and (name, year, 3) in ytd:
            three[name][f"{year}Q4"] = v - ytd[(name, year, 3)]
    return three


def build(stock: str) -> Dict[str, List[Dict[str, Any]]]:
    doc = json.loads((ISSUES / f"{stock}.json").read_text(encoding="utf-8"))
    watch = json.loads((ISSUES / f"{stock}_watch.json").read_text(encoding="utf-8"))
    cand = json.loads((CANDIDATES / f"{stock}.json").read_text(encoding="utf-8"))
    series = ledger.load(stock).series()
    sep = {r["period"]: r["operating_income"] for r in json.loads((ledger.DATA / "ledger" / f"{stock}_OFS.json").read_text(encoding="utf-8"))}
    state, own = analyze(stock), controlling(stock)
    periods = sorted(series["total_equity"])
    last, out = periods[-1], {}

    out["quarters"] = [{"period": p, "label": short(p), "revenue": eok(series["revenue"][p]), "operating_income": eok(series["operating_income"][p]),
                        "net_income": eok(series["net_income"][p]), "separate_oi": eok(sep.get(p)),
                        "roe": r2(metrics.compute(series, p)["ROE"]["value"]), "roi": r2(metrics.compute(series, p)["ROI"]["value"]), "roe_company": r2(own.get(p))}
                       for p in periods if p >= "2024Q1"]

    ready = [p for p in periods if metrics.compute(series, p)["ROE"]["value"] is not None]
    impacts = []
    for a, b in combinations(ready, 2):
        for m, v in attribute(series, doc, a, b)["metrics"].items():
            base = {"pair": f"{a}|{b}|{m}", "base": a, "target": b, "metric": m}
            add = lambda kind, key, label, low, high, **kw: impacts.append({**base, "kind": kind, "key": key, "label": label, "low": r2(low), "high": r2(high), "unknown": 0, "method": "", **kw})
            add("total", "base", short(a), v["base"], v["base"])
            for r in v["issues"]:
                add("issue", r["issue_id"], r["title"], r["low_pp"], r["high_pp"], unknown=len(r["claims_unknown"]), method=r["high_method"])
            add("capital", "capital", "자본 규모 변화", v["denominator_effect_pp"], v["denominator_effect_pp"])
            # 확인된 사안(low)만 뺐을 때 남는 변화와, 상한까지 뺐을 때 남는 변화
            left = [v["change"] - v["denominator_effect_pp"] - sum(r[k] for r in v["issues"]) for k in ("low_pp", "high_pp")]
            add("rest", "rest", "아직 설명 안 됨", *left, warn=int(v["unexplained"]))
            add("total", "target", short(b), v["target"], v["target"], change=r2(v["change"]))
    out["impacts"] = impacts

    levels = {(m, i["issue_id"]): level(series, doc, i["issue_id"], m, last) for m in ("ROE", "ROI") for i in doc["issues"]}
    issues = []
    for i in doc["issues"]:
        mine = [c for c in active(doc["claims"]) if c["issue_id"] == i["issue_id"]]
        known = [c for c in mine if c["amount_krw_m"] is not None]
        sure = [c for c in known if c["amount_certainty"] in CONFIRMED and c["attribution_certainty"] == "direct"]
        issues.append({"key": i["issue_id"], "title": i["title"], "kind": KIND[i["type"]], "since": short(i["occurred_period"]),
                       "confirmed": eok(sum(c["amount_krw_m"] for c in sure)), "inferred": eok(sum(c["amount_krw_m"] for c in known if c not in sure)),
                       "missing": len(mine) - len(known), "recurring": int(any(c["recurrence"] == "recurring" for c in mine)),
                       "roe_low": r2(levels["ROE", i["issue_id"]][0]), "roe_high": r2(levels["ROE", i["issue_id"]][1]),
                       "roi_low": r2(levels["ROI", i["issue_id"]][0]), "roi_high": r2(levels["ROI", i["issue_id"]][1])})
    out["issues"] = issues

    flagged, types = {f["claim_id"] for f in state["claim_flags"]}, {i["issue_id"]: i["type"] for i in doc["issues"]}
    claims = []
    for c in active(doc["claims"]):
        span = [c["recognized_period"]] if isinstance(c["recognized_period"], str) else c["recognized_period"]
        cit = c["citation"]
        claims.append({"id": c["claim_id"], "key": c["issue_id"], "account": ACCOUNT[c["account"]], "from": span[0], "to": span[-1],
                       "when": short(span[0]) + (f"~{short(span[-1])}" if len(span) > 1 else ""), "amount": eok(c["amount_krw_m"]),
                       "in_roi": int(effect_of(types[c["issue_id"]], c["account"]) == "operating"), "certainty": CERTAINTY[c["amount_certainty"]],
                       "link": "직접" if c["attribution_certainty"] == "direct" else "추정", "checked": int(c["claim_id"] not in flagged and bool(cit.get("quote"))),
                       "quote": cit.get("quote") or cit.get("source_title") or "", "unit": cit.get("quote_unit") or "",
                       "source": "DART 공시" if cit.get("rcept_no") else (cit.get("source_title") or ""), "url": cit.get("source_url") or ""})
    out["claims"] = claims
    out["decisions"] = [{"key": d["issue_id"], "date": d.get("decided_at") or "날짜 미확인", "body": {"board": "이사회", "regulator": "규제기관", "management": "경영진"}[d["body"]],
                         "title": d["title"], "result": d.get("result") or "", "planned": eok(d["planned_amount_krw_m"])} for d in doc["decisions"]]

    seg = segments(stock)
    total = series["operating_income"]
    for p in [x["period"] for x in out["quarters"]]:  # 부문 합이 전사 영업이익과 맞지 않으면 화면에 올리지 않는다
        got = [seg[s].get(p) for s in seg]
        if None in got or abs(sum(got) - total[p]) > 5:
            raise SystemExit(f"부문 합계 불일치 {p}: {got} != {total[p]}")
    names = {"기타": "기타 자회사", "조정": "내부거래 조정"}
    out["segments"] = [{"segment": names.get(s, s), "period": p, "label": short(p), "operating_income": eok(v)} for s, vals in seg.items() for p, v in sorted(vals.items()) if p >= "2024Q1"]

    eq, ni = series["total_equity"][last], metrics.ltm(series["net_income"], last)
    rows = []
    for w in watch["items"] + [{**watch["roe_target"], "id": "target", "check": True}]:
        if squash(w["quote"]) not in squash(filing.strip_tags(filing.read_raw(RAW / w["rcept_no"]))):
            raise SystemExit(f"인용문이 원문에 없음: {w['id']}")
        if w.get("check"):
            continue
        effect = None
        if w["simulate"] == "loss":
            effect = w["amount_krw_m"] * (1 - metrics.TAX_RATE) / eq * 100
        elif w["simulate"] == "equity":
            effect = ni / (eq - w["amount_krw_m"]) * 100 - ni / eq * 100
        rows.append({"id": w["id"], "title": w["title"], "kind": w["kind"], "date": w["date"], "amount": None if w["amount_krw_m"] is None else abs(eok(w["amount_krw_m"])),
                     "effect": r2(effect), "status": w["status"], "quote": w["quote"], "url": dart_url(w["rcept_no"]), "amount_url": w.get("amount_url", "")})
    out["watch"] = rows

    prev = metrics.shift(last, -4)
    yoy = lambda k: r2((series[k][last] / series[k][prev] - 1) * 100)
    window = doc["windows"][0]
    out["facts"] = [{"latest": last, "base": window["base"], "target": window["target"], "latest_label": f"{last[:4]}년 {last[-1]}분기", "revenue": eok(series["revenue"][last]), "oi": eok(series["operating_income"][last]), "ni": eok(series["net_income"][last]),
                     "roe": r2(metrics.compute(series, last)["ROE"]["value"]), "roi": r2(metrics.compute(series, last)["ROI"]["value"]), "roe_company": r2(own.get(last)), "gap": r2(own[last] - watch["roe_target"]["low"]),
                     "yoy_revenue": yoy("revenue"), "yoy_oi": yoy("operating_income"), "yoy_ni": yoy("net_income"),
                     "target_low": watch["roe_target"]["low"], "target_high": watch["roe_target"]["high"], "target_year": watch["roe_target"]["year"], "target_url": dart_url(watch["roe_target"]["rcept_no"]),
                     "claims": len(claims), "checked": sum(c["checked"] for c in claims), "review": len(state["claim_flags"]),
                     "pending": sum(c["status"] in ("pending", "upgrade") for c in cand["claims"]), "ledger_ok": int(all(c["ok"] for c in state["ledger_checks"])),
                     "materiality": eok(cand["materiality_krw_m"])}]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="이슈 영향 대시보드 데이터 생성")
    ap.add_argument("--stock", default="030200")
    BOARD.mkdir(exist_ok=True)
    meta = [{"label": "dashboard.py", "type": "code", "lang": "python", "value": Path(__file__).read_text(encoding="utf-8")}]
    for name, rows in build(ap.parse_args().stock).items():
        (BOARD / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False), encoding="utf-8")
        print(name, len(rows))


if __name__ == "__main__":
    main()
