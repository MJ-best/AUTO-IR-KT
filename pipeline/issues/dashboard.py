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


def dupont(series: Dict[str, Any], p: str) -> Dict[str, Any]:
    """ROE = 순이익률 x 총자산회전율 x 자본승수. 손익은 최근 4개 분기 합계, 재무상태는 기말."""
    ni, rev = metrics.ltm(series["net_income"], p), metrics.ltm(series["revenue"], p)
    if ni is None or rev is None:
        return {"margin": None, "turnover": None, "leverage": None}
    return {"margin": r2(ni / rev * 100), "turnover": round(rev / series["total_assets"][p], 3), "leverage": r2(series["total_assets"][p] / series["total_equity"][p])}


def segments(stock: str) -> List[Dict[str, Dict[str, float]]]:
    """[매출, 영업이익] 각각 부문 -> 분기별 금액(백만원). 연간에서 3분기 누적을 빼 4분기를 만든다."""
    three: List[Dict[str, Dict[str, float]]] = [{s: {} for s in SEGMENTS + ["조정"]} for _ in range(2)]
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
                pair = [(nums[k], nums[k]) if len(nums) == 3 else (nums[2 * k], nums[2 * k + 1]) for k in (0, 1)]  # 매출, 영업이익의 (3개월, 누적)
                if name in SEGMENTS + ["조정", "합계"]:
                    got.setdefault(name, pair)
            got.pop("합계", None)
            for name, pair in got.items():
                for k, (m3, cum) in enumerate(pair):
                    ytd[(k, name, year, q)] = cum
                    if q < 4:
                        three[k][name][f"{year}Q{q}"] = m3
    for (k, name, year, q), v in ytd.items():
        if q == 4 and (k, name, year, 3) in ytd:
            three[k][name][f"{year}Q4"] = v - ytd[(k, name, year, 3)]
    return three


def balance(stock: str, series: Dict[str, Any]) -> List[Dict[str, Any]]:
    """분기말 재무상태, 운전자본, 현금전환주기, 연초 이후 현금 사용(억원). 합계가 공시와 다르면 멈춘다."""
    rows = []
    rd = json.loads((ledger.DATA / f"{stock}_2026Q3_e2e_enriched.json").read_text(encoding="utf-8"))
    for path in sorted((ledger.DATA / "raw").glob(f"{stock}_cfs_*.json")):
        tag = path.stem[-6:]
        p = f"{tag[:4]}Q4" if tag.endswith("FY") else tag
        if p < "2023Q4":
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc = doc if isinstance(doc, list) else doc["list"]

        def get(div: str, *keys: str) -> float:
            """계정코드 또는 띄어쓰기를 뺀 계정명으로 찾는다. 분기마다 계정명의 띄어쓰기가 다르다."""
            r = next((r for k in keys for r in doc if r["sj_div"] in div.split("|") and k in (r["account_id"], r["account_nm"].replace(" ", ""))), None)
            if r is None and keys[0] == "ifrs-full_DividendsPaidClassifiedAsFinancingActivities":
                return 0.0  # 배당이 없던 분기는 공시에 항목 자체가 없다(2026년 1분기: 나머지 항목 합 = 재무활동 합계)
            if r is None:
                raise SystemExit(f"{p} 계정 없음: {keys}")
            return float(r["thstrm_amount"] or 0) / 1e6

        bs = {"assets": get("BS", "ifrs-full_Assets"), "cur_assets": get("BS", "ifrs-full_CurrentAssets"), "non_assets": get("BS", "ifrs-full_NoncurrentAssets"),
              "cur_liab": get("BS", "ifrs-full_CurrentLiabilities"), "non_liab": get("BS", "ifrs-full_NoncurrentLiabilities"), "equity": get("BS", "ifrs-full_Equity"),
              "intangible": get("BS", "ifrs-full_IntangibleAssetsAndGoodwill"),
              "provisions": get("BS", "ifrs-full_CurrentProvisions") + get("BS", "ifrs-full_NoncurrentProvisions"),
              "receivables": get("BS", "ifrs-full_TradeAndOtherCurrentReceivables"), "inventory": get("BS", "ifrs-full_Inventories"), "payables": get("BS", "ifrs-full_TradeAndOtherCurrentPayables")}
        if abs(bs["cur_assets"] + bs["non_assets"] - bs["assets"]) > 2 or abs(bs["cur_liab"] + bs["non_liab"] + bs["equity"] - bs["assets"]) > 2:
            raise SystemExit(f"{p} 재무상태표 합계 불일치")
        ocf, icf, fcf = (get("CF", f"ifrs-full_CashFlowsFromUsedIn{k}Activities") for k in ("Operating", "Investing", "Financing"))
        cf = {"ocf": ocf, "capex": -get("CF", "유형자산및투자부동산의취득"), "intangibles": -get("CF", "ifrs-full_PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities"),
              "dividends": -get("CF", "ifrs-full_DividendsPaidClassifiedAsFinancingActivities"), "treasury": -get("CF", "dart_AcquisitionOfTreasuryShares"),
              "borrowing": get("CF", "ifrs-full_ProceedsFromBorrowingsClassifiedAsFinancingActivities") - get("CF", "ifrs-full_RepaymentsOfBorrowingsClassifiedAsFinancingActivities")}
        cf["other_investing"] = icf - cf["capex"] - cf["intangibles"]
        cf["other_financing"] = fcf - cf["dividends"] - cf["treasury"] - cf["borrowing"]
        cf["cash_change"] = ocf + icf + fcf
        fx = get("CF", "ifrs-full_EffectOfExchangeRateChangesOnCashAndCashEquivalents")
        moved = get("BS", "ifrs-full_CashAndCashEquivalents") - next(float(r["thstrm_amount"]) / 1e6 for r in doc if r["sj_div"] == "CF" and r["account_nm"].replace(" ", "").startswith("기초"))
        if abs(cf["cash_change"] + fx - moved) > 2:
            raise SystemExit(f"{p} 현금흐름 합계 불일치: {cf['cash_change'] + fx} != {moved}")
        # 회전일수는 최근 4개 분기 매출·영업비용 기준. 4분기는 연간 값과 같다.
        if p.endswith("Q4"):
            rev, op = get("IS|CIS", "ifrs-full_Revenue"), get("IS|CIS", "dart_OperatingIncomeLoss")
        else:
            rev, op = metrics.ltm(series["revenue"], p), metrics.ltm(series["operating_income"], p)
        days = {"dso": None, "dio": None, "dpo": None}
        if rev is not None and op is not None:
            days = {"dso": round(bs["receivables"] / rev * 365, 1), "dio": round(bs["inventory"] / (rev - op) * 365, 1), "dpo": round(bs["payables"] / (rev - op) * 365, 1)}
        rows.append({"period": p, "label": short(p), **{k: eok(v) for k, v in {**bs, **cf}.items()}, **days,
                     "rd": eok(rd["L3_rd_expense"]["total_2026_ytd_krw_m"]) if p == rd["period"] else None})
    return rows


def ir_views(stock: str, doc: Dict[str, Any], buyback: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """초기 웹앱(web/)의 자금순환 도식과 사업 맵에 사안을 얹은 자료. 재무 수치는 앱과 같은 파일에서 온다."""
    d = json.loads((ledger.DATA / f"{stock}_2026Q3_e2e_enriched.json").read_text(encoding="utf-8"))
    inc, bs, cf, wc = (d["L1_financials"][k] for k in ("income_statement", "balance_sheet", "cash_flow_ytd", "working_capital"))
    jo = lambda v: ("-" if v < 0 else "") + (f"{abs(v) / 1e6:.1f}조" if abs(v) >= 1e6 else f"{abs(v) / 100:,.0f}억")
    funds = [
        {"box": 1, "title": "자금조달", "value": jo(bs["total_assets"]), "line1": f"부채 {jo(bs['total_liabilities'])} (차입 {jo(bs['total_debt'])})", "line2": f"자본 {jo(bs['total_equity'])}"},
        {"box": 2, "title": "자산운용", "value": jo(bs["operating_business_assets"]), "line1": f"유형자산 {jo(bs['ppe'])}", "line2": f"부동산 {jo(bs['investment_property'])} · 무형 {jo(bs['intangible_assets'])}"},
        {"box": 3, "title": "수익창출 (누적)", "value": jo(inc["revenue_ytd"]), "line1": f"영업이익 {jo(inc['operating_income_ytd'])}", "line2": f"영업이익률 {inc['operating_margin_ytd_pct']:.1f}%"},
        {"box": 4, "title": "운전자본", "value": jo(wc["current"]["nwc"]), "line1": f"채권 {jo(wc['current']['receivables'])} · 재고 {jo(wc['current']['inventory'])}", "line2": f"매입채무 {jo(wc['current']['payables'])}"},
        {"box": 5, "title": "현금회수 (누적)", "value": jo(cf["operating_cf"]), "line1": f"투자 {jo(cf['investing_cf'])}", "line2": f"배당 {jo(cf['dividends_paid'])}"},
    ]
    kinds, put = {i["issue_id"]: i for i in doc["issues"]}, {}
    for c in active(doc["claims"]):
        kind, acc = kinds[c["issue_id"]]["type"], c["account"]
        if acc.startswith("provision"):
            box, how = 1, "충당부채(부채)"
        elif kind == "impairment":
            box, how = 2, "무형자산 감소"
        elif acc == "capex":
            continue  # 집행액이 확인되지 않음
        elif acc == "non_operating_income":
            box, how = 2, "보유 지분 처분"
        elif acc == "non_operating_expense":
            box, how = 5, "과징금(납부 시 유출)"
        else:
            box, how = 3, "영업이익"
        r = put.setdefault((box, c["issue_id"], how), {"box": box, "key": c["issue_id"], "label": kinds[c["issue_id"]]["title"], "how": how, "amount": 0})
        r["amount"] += c["amount_krw_m"] or 0
    placed = [{**r, "amount": eok(r["amount"])} for r in put.values()]
    placed.append({"box": 1, "key": "", "label": "자사주 매입·소각 계획", "how": "자본 감소 예정", "amount": -eok(buyback["amount_krw_m"])})
    # 앱 자료는 PFV를 부동산으로 묶었지만 공시의 수주 현황은 기타사업으로 적는다
    owner = lambda o: {"segment": "기타", "entity": "넥스트커넥트PFV"} if "넥스트커넥트" in o["entity"] else {"segment": o["parent_segment"], "entity": o["entity"].replace("㈜", "")}
    orders = sorted(d["L4_order_projects"], key=lambda o: -o["total_contract_krw_m"])[:3]
    tree = [{"kind": "issue", "key": i["issue_id"], "label": i["title"], "segment": i.get("segment") or "", "entity": i.get("entity") or "", "sub": ""} for i in doc["issues"]]
    tree += [{"kind": "order", "key": "", "label": o["title"], **owner(o), "sub": f"수주 {jo(o['total_contract_krw_m'])} · 진행 {o['progress_pct']}%"} for o in orders]
    return {"funds": funds, "placed": placed, "tree": tree}


def build(stock: str) -> Dict[str, List[Dict[str, Any]]]:
    doc = json.loads((ISSUES / f"{stock}.json").read_text(encoding="utf-8"))
    watch = json.loads((ISSUES / f"{stock}_watch.json").read_text(encoding="utf-8"))
    cand = json.loads((CANDIDATES / f"{stock}.json").read_text(encoding="utf-8"))
    series = ledger.load(stock).series()
    sep = {r["period"]: r["operating_income"] for r in json.loads((ledger.DATA / "ledger" / f"{stock}_OFS.json").read_text(encoding="utf-8"))}
    series["total_assets"] = {r["period"]: r["total_assets"] for r in json.loads((ledger.DATA / "ledger" / f"{stock}_CFS.json").read_text(encoding="utf-8"))}
    state, own = analyze(stock), controlling(stock)
    periods = sorted(series["total_equity"])
    last, out = periods[-1], {}

    out["quarters"] = [{"period": p, "label": short(p), "revenue": eok(series["revenue"][p]), "operating_income": eok(series["operating_income"][p]),
                        "net_income": eok(series["net_income"][p]), "separate_oi": eok(sep.get(p)),
                        "roe": r2(metrics.compute(series, p)["ROE"]["value"]), "roi": r2(metrics.compute(series, p)["ROI"]["value"]), "roe_company": r2(own.get(p)),
                        **dupont(series, p)}
                       for p in periods if p >= "2024Q1"]

    ready = [p for p in periods if metrics.compute(series, p)["ROE"]["value"] is not None]
    impacts = []
    for a, b in combinations(ready, 2):
        for m, v in attribute(series, doc, a, b)["metrics"].items():
            base = {"pair": f"{a}|{b}|{m}", "base": a, "target": b, "metric": m}
            add = lambda kind, key, label, low, high, **kw: impacts.append({**base, "kind": kind, "key": key, "label": label, "low": r2(low), "high": r2(high), "unknown": 0, "method": "", "split": 0, **kw})
            add("total", "base", short(a), v["base"], v["base"])
            for r in v["issues"]:
                add("issue", r["issue_id"], r["title"], r["low_pp"], r["high_pp"], unknown=len(r["claims_unknown"]), method=r["high_method"], split=int(bool(r["claims_allocated"])))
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
        cit, split = c["citation"], c.get("allocation")
        claims.append({"id": c["claim_id"], "key": c["issue_id"], "account": ACCOUNT[c["account"]], "from": span[0], "to": span[-1],
                       "when": short(span[0]) + (f"~{short(span[-1])}" if len(span) > 1 else ""), "amount": eok(c["amount_krw_m"]),
                       "in_roi": int(effect_of(types[c["issue_id"]], c["account"]) == "operating"), "certainty": CERTAINTY[c["amount_certainty"]],
                       "link": "직접" if c["attribution_certainty"] == "direct" else "추정", "checked": int(c["claim_id"] not in flagged and bool(cit.get("quote"))),
                       "quote": cit.get("quote") or cit.get("source_title") or "", "unit": cit.get("quote_unit") or "",
                       "source": "DART 공시" if cit.get("rcept_no") else (cit.get("source_title") or ""), "url": cit.get("source_url") or "",
                       # 추정 배분은 10억원 단위로 어림해 보여준다
                       "split": " / ".join(f"{short(p)} 약 {round(v / 1000) * 10:,}" for p, v in split["amounts_krw_m"].items()) if split else "", "split_basis": split["basis"] if split else "", "split_url": split["source_url"] if split else ""})
    out["claims"] = claims
    out["decisions"] = [{"key": d["issue_id"], "date": d.get("decided_at") or "날짜 미확인", "body": {"board": "이사회", "regulator": "규제기관", "management": "경영진"}[d["body"]],
                         "title": d["title"], "result": d.get("result") or "", "planned": eok(d["planned_amount_krw_m"])} for d in doc["decisions"]]

    seg_rev, seg = segments(stock)
    for p in [x["period"] for x in out["quarters"]]:  # 부문 합이 전사 영업이익과 맞지 않으면 화면에 올리지 않는다
        for part, total in ((seg_rev, series["revenue"]), (seg, series["operating_income"])):
            got = [part[s].get(p) for s in part]
            if None in got or abs(sum(got) - total[p]) > 5:
                raise SystemExit(f"부문 합계 불일치 {p}: {got} != {total[p]}")
    names = {"기타": "기타 자회사", "조정": "내부거래 조정"}
    out["segments"] = [{"segment": names.get(s, s), "period": p, "label": short(p), "revenue": eok(seg_rev[s][p]), "operating_income": eok(v)} for s, vals in seg.items() for p, v in sorted(vals.items()) if p >= "2024Q1"]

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

    out["balance"] = balance(stock, series)
    out.update(ir_views(stock, doc, next(w for w in watch["items"] if w["id"] == "buyback")))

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
