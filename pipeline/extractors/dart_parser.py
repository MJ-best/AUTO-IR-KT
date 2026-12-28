"""Modular OpenDART E2E parser (L1 Financials -> L2 Segments -> L2.5 Subsidiaries -> L3 Org -> L4 Orders & R&D)."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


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


def find_by_account_id(rows: List[Dict[str, Any]], sj_divs: List[str], account_id: str, field: str) -> Optional[int]:
    """계정명은 회사·보고서마다 달라(당기/반기/분기순이익, '(손실)') 표준 계정 ID로 찾는다."""
    for r in rows:
        if r.get("sj_div") in sj_divs and r.get("account_id") == account_id:
            amt = parse_int(r.get(field, ""))
            if amt is not None:
                return amt
    return None


def parse_float(val: str) -> Optional[float]:
    if not val:
        return None
    cleaned = val.replace(",", "").replace("%", "").strip()
    if cleaned in ("-", "", "—"):
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        return None


def extract_section(raw: str, title_substr: str, is_regex: bool = False) -> str:
    pattern = title_substr if is_regex else re.escape(title_substr)
    m = re.search(rf"<TITLE[^>]*>[^<]*{pattern}[^<]*</TITLE>", raw)
    if not m:
        return ""
    start = m.start()
    next_m = re.search(r"<TITLE[^>]*>", raw[m.end() :])
    end = m.end() + next_m.start() if next_m else min(len(raw), start + 150000)
    return raw[start:end]


def extract_section_any(raw: str, regex_candidates: List[str]) -> tuple[str, str]:
    """Return (matched_title, section_xml) for the first matching regex among candidates."""
    for pat in regex_candidates:
        m = re.search(rf"<TITLE[^>]*>([^<]*{pat}[^<]*)</TITLE>", raw)
        if m:
            start = m.start()
            next_m = re.search(r"<TITLE[^>]*>", raw[m.end() :])
            end = m.end() + next_m.start() if next_m else min(len(raw), start + 150000)
            return strip_tags(m.group(1)), raw[start:end]
    return "", ""


def parse_dart_tables(section_xml: str) -> List[List[List[str]]]:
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
    def find_amt(sj_divs: List[str], keywords: List[str], field: str = "thstrm_amount") -> Optional[int]:
        for r in cfs_rows:
            if r.get("sj_div") in sj_divs:
                nm = r.get("account_nm", "")
                if any(kw == nm or kw in nm for kw in keywords):
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        return None

    def sum_amts(sj_divs: List[str], exact_or_sub: List[str], exclude: List[str] = ()) -> int:
        total = 0
        for r in cfs_rows:
            if r.get("sj_div") in sj_divs:
                nm = r.get("account_nm", "")
                if any(kw in nm for kw in exact_or_sub) and not any(ex in nm for ex in exclude):
                    amt = parse_int(r.get("thstrm_amount", ""))
                    if amt is not None:
                        total += amt
        return total

    rev_3m = find_amt(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_amount")
    rev_ytd = find_amt(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_add_amount")
    cost_3m = find_amt(["IS", "CIS"], ["영업비용"], "thstrm_amount")
    cost_ytd = find_amt(["IS", "CIS"], ["영업비용"], "thstrm_add_amount")
    op_3m = find_amt(["IS", "CIS"], ["영업이익"], "thstrm_amount")
    op_ytd = find_amt(["IS", "CIS"], ["영업이익"], "thstrm_add_amount")
    def find_exact_is(keywords: List[str], field: str = "thstrm_amount") -> Optional[int]:
        by_id = find_by_account_id(cfs_rows, ["IS", "CIS"], "ifrs-full_ProfitLoss", field)
        if by_id is not None:
            return by_id
        for kw in keywords:
            for r in cfs_rows:
                if r.get("sj_div") in ("IS", "CIS") and r.get("account_nm", "").strip() == kw:
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        return find_amt(["IS", "CIS"], keywords, field)

    ni_3m = find_exact_is(["당기순이익", "분기순이익", "반기순이익"], "thstrm_amount")
    ni_ytd = find_exact_is(["당기순이익", "분기순이익", "반기순이익"], "thstrm_add_amount")
    tax_3m = find_amt(["IS", "CIS"], ["법인세비용"], "thstrm_amount")
    fin_cost_3m = find_amt(["IS", "CIS"], ["금융비용"], "thstrm_amount")

    # Detailed operating cost breakdown (when disclosed on IS face, e.g. SKT)
    cost_item_keywords = [
        "지급수수료",
        "감가상각비",
        "종업원급여",
        "상품및기타구입비용",
        "망접속정산비용",
        "전용회선료및전파사용료",
        "광고선전비",
        "지급임차료",
        "기타영업비용",
    ]
    cost_breakdown_3m: List[Dict[str, Any]] = []
    for kw in cost_item_keywords:
        val = find_amt(["IS"], [kw], "thstrm_amount")
        if val and val > 0:
            cost_breakdown_3m.append({"name": kw, "amount": round(val / 1_000_000)})

    # BS core accounts
    assets = find_amt(["BS"], ["자산총계"], "thstrm_amount")
    liabilities = find_amt(["BS"], ["부채총계"], "thstrm_amount")
    equity = find_amt(["BS"], ["자본총계"], "thstrm_amount")
    controlling_equity = find_amt(["BS"], ["지배기업의 소유주지분", "지배기업의 소유주에게 귀속되는 자본"], "thstrm_amount")
    non_controlling_equity = find_amt(["BS"], ["비지배지분"], "thstrm_amount") or 0
    cash = find_amt(["BS"], ["현금및현금성자산"], "thstrm_amount") or 0
    ppe = find_amt(["BS"], ["유형자산"], "thstrm_amount") or 0
    intangible = find_amt(["BS"], ["무형자산"], "thstrm_amount") or 0
    inv_prop = find_amt(["BS"], ["투자부동산"], "thstrm_amount") or 0
    rou_asset = find_amt(["BS"], ["사용권자산"], "thstrm_amount") or 0

    # Interest-bearing debt (차입금 + 사채, excluding non-debt items)
    total_debt = sum_amts(["BS"], ["차입금", "사채"], exclude=["이자", "자산", "전환권"])
    net_debt = total_debt - cash
    operating_liabilities = (liabilities - total_debt) if liabilities is not None else 0
    operating_business_value = (assets - cash) if assets is not None else 0

    # BS T-Account (Current vs Non-Current, Capital Stock & Retained Earnings)
    def find_exact_or_first(keywords: List[str], field: str = "thstrm_amount", exact_only: bool = False) -> Optional[int]:
        for kw in keywords:
            for r in cfs_rows:
                if r.get("sj_div") == "BS" and r.get("account_nm", "").strip() == kw:
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        return None if exact_only else find_amt(["BS"], keywords, field)

    cur_assets = find_exact_or_first(["유동자산"], "thstrm_amount", exact_only=True)
    non_cur_assets = find_exact_or_first(["비유동자산"], "thstrm_amount", exact_only=True)
    cur_liab = find_exact_or_first(["유동부채"], "thstrm_amount", exact_only=True)
    non_cur_liab = find_exact_or_first(["비유동부채"], "thstrm_amount", exact_only=True)
    capital_stock = find_exact_or_first(["자본금"], "thstrm_amount") or 0
    retained_earnings = find_exact_or_first(["이익잉여금"], "thstrm_amount") or 0

    # Working Capital (Current vs Prior Period)
    ar_cur = find_exact_or_first(["매출채권", "매출채권및기타채권"], "thstrm_amount") or 0
    ar_prev = find_exact_or_first(["매출채권", "매출채권및기타채권"], "frmtrm_amount") or 0
    inv_cur = find_exact_or_first(["재고자산"], "thstrm_amount") or 0
    inv_prev = find_exact_or_first(["재고자산"], "frmtrm_amount") or 0
    ap_cur = find_exact_or_first(["매입채무", "매입채무및기타채무"], "thstrm_amount") or 0
    ap_prev = find_exact_or_first(["매입채무", "매입채무및기타채무"], "frmtrm_amount") or 0

    # Fallback for companies (like KT) where 유동자산/유동부채 subtotal rows omit explicit label
    if cur_assets is None and assets is not None:
        non_cur_est = ppe + intangible + inv_prop + rou_asset
        cur_assets = max(cash + ar_cur + inv_cur, assets - non_cur_est)
        non_cur_assets = assets - cur_assets
    if cur_liab is None and liabilities is not None:
        # Approximate current liabilities from current trade payables + short-term debt (first 차입금 row)
        st_debt = find_exact_or_first(["단기차입금", "차입금"], "thstrm_amount") or 0
        other_cur_liab = find_exact_or_first(["기타유동부채"], "thstrm_amount") or 0
        cur_liab = min(liabilities, ap_cur + st_debt + other_cur_liab)
        non_cur_liab = liabilities - cur_liab

    nwc_cur = ar_cur + inv_cur - ap_cur
    nwc_prev = ar_prev + inv_prev - ap_prev
    nwc_delta = nwc_cur - nwc_prev

    # CF core accounts (YTD cumulative)
    ocf = find_amt(["CF"], ["영업활동으로 인한 현금흐름", "영업활동현금흐름"], "thstrm_amount")
    icf = find_amt(["CF"], ["투자활동으로 인한 현금흐름", "투자활동현금흐름"], "thstrm_amount")
    fcf_fin = find_amt(["CF"], ["재무활동으로 인한 현금흐름", "재무활동현금흐름"], "thstrm_amount")
    dividends_paid = find_amt(["CF"], ["배당금지급", "배당금의 지급"], "thstrm_amount")
    capex_ppe = find_amt(["CF"], ["유형자산의 취득"], "thstrm_amount")
    capex_intangible = find_amt(["CF"], ["무형자산의 취득"], "thstrm_amount")

    non_cash_adj = (ocf - op_ytd) if (ocf is not None and op_ytd is not None) else None
    free_cf = (ocf + icf) if (ocf is not None and icf is not None) else None
    net_cash_change = (ocf + icf + fcf_fin) if (ocf is not None and icf is not None and fcf_fin is not None) else None

    # Cash Conversion Cycle (CCC, 270-day YTD basis)
    days_ytd = 270.0
    dso = round((ar_cur / rev_ytd) * days_ytd, 1) if (rev_ytd and rev_ytd > 0) else 0.0
    dio = round((inv_cur / cost_ytd) * days_ytd, 1) if (cost_ytd and cost_ytd > 0) else 0.0
    dpo = round((ap_cur / cost_ytd) * days_ytd, 1) if (cost_ytd and cost_ytd > 0) else 0.0
    ccc = round(dio + dso - dpo, 1)

    dso_prev = round((ar_prev / rev_ytd) * days_ytd, 1) if (rev_ytd and rev_ytd > 0) else 0.0
    dio_prev = round((inv_prev / cost_ytd) * days_ytd, 1) if (cost_ytd and cost_ytd > 0) else 0.0
    dpo_prev = round((ap_prev / cost_ytd) * days_ytd, 1) if (cost_ytd and cost_ytd > 0) else 0.0
    ccc_prev = round(dio_prev + dso_prev - dpo_prev, 1)

    # DuPont ROE Decomposition (Annualized from 1~3Q YTD: x 4/3)
    ann_factor = 4.0 / 3.0
    net_margin_pct = round((ni_ytd / rev_ytd) * 100, 2) if (ni_ytd is not None and rev_ytd) else 0.0
    asset_turnover = round(((rev_ytd * ann_factor) / assets), 2) if (rev_ytd and assets) else 0.0
    equity_multiplier = round((assets / equity), 2) if (assets and equity) else 0.0
    roe_ann_pct = round(net_margin_pct * asset_turnover * equity_multiplier, 2)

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
            "net_income_3m": to_m(ni_3m),
            "net_income_ytd": to_m(ni_ytd),
            "tax_expense_3m": to_m(tax_3m),
            "finance_cost_3m": to_m(fin_cost_3m),
            "operating_margin_3m_pct": round((op_3m / rev_3m) * 100, 2) if (op_3m and rev_3m) else None,
            "operating_margin_ytd_pct": round((op_ytd / rev_ytd) * 100, 2) if (op_ytd and rev_ytd) else None,
            "cost_breakdown_3m": cost_breakdown_3m,
        },
        "balance_sheet": {
            "total_assets": to_m(assets),
            "total_liabilities": to_m(liabilities),
            "total_equity": to_m(equity),
            "controlling_equity": to_m(controlling_equity),
            "non_controlling_equity": to_m(non_controlling_equity),
            "cash_and_equivalents": to_m(cash),
            "total_debt": to_m(total_debt),
            "net_debt": to_m(net_debt),
            "operating_liabilities": to_m(operating_liabilities),
            "operating_business_assets": to_m(operating_business_value),
            "ppe": to_m(ppe),
            "intangible_assets": to_m(intangible),
            "investment_property": to_m(inv_prop),
            "right_of_use_assets": to_m(rou_asset),
            "current_assets": to_m(cur_assets),
            "non_current_assets": to_m(non_cur_assets),
            "current_liabilities": to_m(cur_liab),
            "non_current_liabilities": to_m(non_cur_liab),
            "capital_stock": to_m(capital_stock),
            "retained_earnings": to_m(retained_earnings),
        },
        "working_capital": {
            "prior_label": "전기말 (2025.12)",
            "current_label": "당기말 (2026.09)",
            "prior": {
                "receivables": to_m(ar_prev),
                "inventory": to_m(inv_prev),
                "payables": to_m(ap_prev),
                "nwc": to_m(nwc_prev),
            },
            "current": {
                "receivables": to_m(ar_cur),
                "inventory": to_m(inv_cur),
                "payables": to_m(ap_cur),
                "nwc": to_m(nwc_cur),
            },
            "nwc_delta": to_m(nwc_delta),
        },
        "cash_flow_ytd": {
            "operating_income_ytd": to_m(op_ytd),
            "non_cash_and_wc_adj": to_m(non_cash_adj),
            "operating_cf": to_m(ocf),
            "investing_cf": to_m(icf),
            "free_cf_est": to_m(free_cf),
            "financing_cf": to_m(fcf_fin),
            "net_cash_change": to_m(net_cash_change),
            "dividends_paid": to_m(dividends_paid),
            "capex_ppe": to_m(capex_ppe),
            "capex_intangible": to_m(capex_intangible),
        },
        "ccc_metrics": {
            "dio_days": dio,
            "dso_days": dso,
            "dpo_days": dpo,
            "ccc_days": ccc,
            "prior_ccc_days": ccc_prev,
            "ccc_delta_days": round(ccc - ccc_prev, 1),
        },
        "dupont_roe": {
            "net_margin_pct": net_margin_pct,
            "asset_turnover": asset_turnover,
            "equity_multiplier": equity_multiplier,
            "roe_annualized_pct": roe_ann_pct,
            "roa_annualized_pct": round(net_margin_pct * asset_turnover, 2),
        },
    }


def build_l2_segments(raw_xml: str, l1_inc: Dict[str, Any]) -> Dict[str, Any]:
    matched_title, sec = extract_section_any(
        raw_xml,
        [
            r"(?:부문별\s*보고|부문별\s*정보|부문정보|영업부문).*연결",
            r"(?:부문별\s*보고|부문별\s*정보|부문정보|영업부문)",
        ],
    )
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
            num_start = None
            for i, c in enumerate(r):
                if parse_int(c) is not None and any(ch.isdigit() for ch in c):
                    num_start = i
                    break
            if num_start is None or num_start == 0:
                continue
            label = r[num_start - 1]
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

    total_row = reconciliation.get("부문의 합계 합계", {})
    reconciled = (
        total_row.get("revenue_3m") == l1_inc.get("revenue_3m")
        and total_row.get("operating_income_3m") == l1_inc.get("operating_income_3m")
    )

    return {
        "unit": "KRW_MILLION",
        "source_section": matched_title or "부문별 보고 (연결)",
        "reconciled_with_l1": reconciled,
        "segments": segments,
        "reconciliation": reconciliation,
    }


def _extract_entity_label(prev_text: str) -> Optional[str]:
    """Identify entity/subsidiary heading immediately preceding a revenue or order table."""
    patterns = [
        r"\[\d+\]\s*[^:\n]+:\s*([㈜()가-힣A-Za-z0-9\s]+?)(?=\s*가\.\s*최근|$)",
        r"○\s*([㈜()가-힣A-Za-z0-9]+)(?=\s*가\.\s*최근|\s|$)",
    ]
    for pat in patterns:
        matches = re.findall(pat, prev_text)
        if matches:
            name = matches[-1].strip()
            name = re.sub(r"가$", "", name).strip()
            if name:
                return name
    return None


def _map_parent_segment(entity_name: str) -> str:
    if any(k in entity_name for k in ("에스테이트", "부동산", "넥스트커넥트")):
        return "부동산"
    if any(k in entity_name for k in ("스카이라이프", "위성방송")):
        return "위성방송"
    if any(k in entity_name for k in ("비씨카드", "BC카드", "금융")):
        return "금융"
    if any(k in entity_name for k in ("주식회사 케이티", "ICT")):
        return "ICT"
    return "기타부문"


def build_l25_subsidiaries_and_orders(raw_xml: str, rcept_no: str) -> Dict[str, Any]:
    """Parse Section 4 (매출 및 수주상황) into L2.5 subsidiary revenue breakdown & L4 order backlog projects."""
    _, sec = extract_section_any(raw_xml, [r"4\.\s*(?:\([^)]+\))?\s*매출\s*및\s*수주상황"])
    parts = re.split(r"(<TABLE[^>]*>.*?</TABLE>)", sec, flags=re.DOTALL | re.IGNORECASE)
    dart_url = f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}"

    subsidiaries: List[Dict[str, Any]] = []
    order_projects: List[Dict[str, Any]] = []
    sales_orgs: List[Dict[str, Any]] = []

    current_entity = "㈜케이티"
    in_orders_section = False
    order_idx = 1

    for i, part in enumerate(parts):
        if not part.upper().startswith("<TABLE"):
            txt = strip_tags(part)
            if "4.2 주요 수주 현황" in txt or "주요 수주 현황" in txt:
                in_orders_section = True
            ent = _extract_entity_label(txt)
            if ent:
                # Strip trailing '가.' if glued
                ent = re.sub(r"가\.\s*최근.*$", "", ent).strip()
                current_entity = ent
            continue

        # Parse single table
        rows = []
        for tr in re.findall(r"<TR[^>]*>(.*?)</TR>", part, flags=re.DOTALL | re.IGNORECASE):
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

        if len(rows) < 2:
            continue

        hdr_all = " ".join(" ".join(r) for r in rows[:2])

        # 1) Order Backlog Tables (4.2 주요 수주 현황)
        if in_orders_section and ("수주총액" in hdr_all or "수주일자" in hdr_all):
            parent_seg = _map_parent_segment(current_entity)
            for r in rows[1:]:
                if not r or any(k in r[0] for k in ("품목", "품 목", "규 모", "규모", "합 계", "합계")):
                    continue
                title = r[0]
                if "수주총액" in hdr_all and len(r) >= 7:
                    # Format: 품목 | 수주일자 | 납기 | 수주규모(%) | 수주총액 | 기납품규모(%) | 기납품액 | 잔고규모(%) | 수주잔고
                    order_date = r[1]
                    due_date = r[2]
                    nums = [parse_int(c) for c in r[3:]]
                    pcts = [parse_float(c) for c in r[3:]]
                    # Identify large integer amounts (> 1000 KRW million typically)
                    large_amts = [n for n in nums if n is not None and n >= 500]
                    total_amt = large_amts[0] if len(large_amts) >= 1 else None
                    delivered_amt = large_amts[1] if len(large_amts) >= 2 else None
                    backlog_amt = large_amts[2] if len(large_amts) >= 3 else (
                        (total_amt - delivered_amt) if (total_amt is not None and delivered_amt is not None) else None
                    )
                    progress_pct = round((delivered_amt / total_amt) * 100, 1) if (total_amt and delivered_amt is not None) else None

                    order_projects.append(
                        {
                            "project_id": f"kt_2026q3_order_{order_idx:03d}",
                            "project_type": "ORDER_BACKLOG",
                            "entity": current_entity,
                            "parent_segment": parent_seg,
                            "title": title,
                            "order_date": order_date,
                            "due_date": due_date,
                            "total_contract_krw_m": total_amt,
                            "delivered_krw_m": delivered_amt,
                            "backlog_krw_m": backlog_amt,
                            "progress_pct": progress_pct,
                            "impact_tags": ["revenue_driver", "backlog_visibility"],
                            "citation": {
                                "source_type": "DART_FILING",
                                "rcept_no": rcept_no,
                                "section": f"4.2 주요 수주 현황 ({current_entity})",
                                "url": dart_url,
                            },
                        }
                    )
                    order_idx += 1
                elif len(r) >= 4:
                    # Format: 품목 | 내용 | 수주일자 | 금액
                    order_projects.append(
                        {
                            "project_id": f"kt_2026q3_order_{order_idx:03d}",
                            "project_type": "SERVICE_CONTRACT",
                            "entity": current_entity,
                            "parent_segment": parent_seg,
                            "title": title,
                            "description": r[1],
                            "order_date": r[2],
                            "total_contract_krw_m": parse_int(r[3]),
                            "impact_tags": ["revenue_driver", "recurring_contract"],
                            "citation": {
                                "source_type": "DART_FILING",
                                "rcept_no": rcept_no,
                                "section": f"4.2 주요 수주 현황 ({current_entity})",
                                "url": dart_url,
                            },
                        }
                    )
                    order_idx += 1
            continue

        # 2) Sales organization table (e.g., KT Telecop)
        if any("기업고객영업단" in " ".join(r) or "법인영업단" in " ".join(r) for r in rows):
            for r in rows[1:]:
                sales_orgs.append({"entity": current_entity, "unit": r[-1], "scope": r[0] if len(r) > 1 else ""})
            continue

        # 3) Subsidiary 3-year revenue tables (L2.5)
        if not in_orders_section and any(k in hdr_all for k in ("2026년 3분기", "제45기 3분기")):
            items: List[Dict[str, Any]] = []
            total_2026_ytd: Optional[int] = None
            total_2025_fy: Optional[int] = None
            total_2024_fy: Optional[int] = None

            # Special 2-row compact table (e.g., KT Cloud: header years, row 1 amounts)
            if len(rows) == 2 and len(rows[1]) >= 3 and parse_int(rows[1][0]) is not None:
                total_2026_ytd = parse_int(rows[1][0])
                total_2025_fy = parse_int(rows[1][1])
                total_2024_fy = parse_int(rows[1][2])
                items.append(
                    {
                        "category": "클라우드/IDC 통합 매출",
                        "rev_2026_ytd": total_2026_ytd,
                        "rev_2025_fy": total_2025_fy,
                        "rev_2024_fy": total_2024_fy,
                        "share_pct": 100.0,
                    }
                )
            else:
                for r in rows[1:]:
                    if not r or any(h in " ".join(r) for h in ("매출액", "비율", "비중")):
                        continue
                    # Extract integer amounts (exclude small percentages by checking index pattern or decimal)
                    # Standard layout: label(s) | amt_26 | pct_26 | amt_25 | pct_25 | amt_24 | pct_24
                    num_idx = None
                    for idx, c in enumerate(r):
                        if parse_int(c) is not None and (any(ch.isdigit() for ch in c) or c == "-"):
                            num_idx = idx
                            break
                    if num_idx is None or num_idx == 0:
                        continue
                    label = " / ".join(x for x in r[:num_idx] if x)
                    vals = r[num_idx:]
                    # Heuristic: if values alternate (amount, ratio with '.' or <=100), step by 2
                    has_ratio = len(vals) >= 6 and ("." in vals[1] or vals[1] == "-")
                    if has_ratio:
                        a26 = parse_int(vals[0])
                        p26 = parse_float(vals[1])
                        a25 = parse_int(vals[2])
                        a24 = parse_int(vals[4])
                    elif len(vals) >= 3:
                        a26 = parse_int(vals[0])
                        p26 = None
                        a25 = parse_int(vals[1])
                        a24 = parse_int(vals[2])
                    else:
                        continue

                    if any(k in label for k in ("합 계", "합계", "매출 총계")):
                        total_2026_ytd = a26
                        total_2025_fy = a25
                        total_2024_fy = a24
                    else:
                        items.append(
                            {
                                "category": label,
                                "rev_2026_ytd": a26,
                                "rev_2025_fy": a25,
                                "rev_2024_fy": a24,
                                "share_pct": p26,
                            }
                        )

            if items or total_2026_ytd is not None:
                subsidiaries.append(
                    {
                        "entity": current_entity,
                        "parent_segment": _map_parent_segment(current_entity),
                        "unit": "KRW_MILLION",
                        "revenue_2026_ytd": total_2026_ytd,
                        "revenue_2025_fy": total_2025_fy,
                        "revenue_2024_fy": total_2024_fy,
                        "ytd_vs_prev_fy_pct": round((total_2026_ytd / total_2025_fy) * 100, 1)
                        if (total_2026_ytd and total_2025_fy)
                        else None,
                        "breakdown": items,
                        "citation": {
                            "source_type": "DART_FILING",
                            "rcept_no": rcept_no,
                            "section": f"4.1 매출에 관한 사항 ({current_entity})",
                            "url": dart_url,
                        },
                    }
                )

    return {
        "subsidiaries": subsidiaries,
        "order_projects": order_projects,
        "sales_orgs": sales_orgs,
    }


def _infer_rd_segment_and_tags(title: str, effect: str) -> Dict[str, Any]:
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


def build_l3_l4_rd(raw_xml: str, rcept_no: str) -> Dict[str, Any]:
    _, sec6 = extract_section_any(raw_xml, [r"6\.\s*(?:\([^)]+\))?\s*주요계약\s*및\s*연구개발활동"])
    t6 = parse_dart_tables(sec6)
    org_units: List[Dict[str, Any]] = []
    rd_expense: Dict[str, Any] = {}
    current_div = "연구개발/기술조직"

    for tbl in t6:
        flat = " ".join(" ".join(r) for r in tbl)
        if "연구개발비용 총계" in flat:
            for r in tbl[1:]:
                if "연구개발비용 총계" in r[0] and len(r) >= 4:
                    rd_expense["total_2026_ytd_krw_m"] = parse_int(r[1])
                    rd_expense["total_2025_fy_krw_m"] = parse_int(r[2])
                    rd_expense["total_2024_fy_krw_m"] = parse_int(r[3])
                elif "연구개발비/매출액비율" in r[0] and len(r) >= 4:
                    rd_expense["ratio_to_rev_2026_ytd_pct"] = parse_float(r[1])
                    rd_expense["ratio_to_rev_2025_fy_pct"] = parse_float(r[2])
        elif "주요 업무" in flat:
            for r in tbl:
                if len(r) == 3 and r[0] != "주요 업무":
                    current_div = r[0]
                    org_units.append({"division": current_div, "team": r[1], "responsibility": r[2]})
                elif len(r) == 2 and r[0] != "주요 업무":
                    org_units.append({"division": current_div, "team": r[0], "responsibility": r[1]})

    _, sec_rd = extract_section_any(raw_xml, [r"4\.\s*연구개발\s*실적"])
    rd_tables = parse_dart_tables(sec_rd)
    rd_projects: List[Dict[str, Any]] = []
    dart_url = f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}"

    proj_idx = 1
    for ti, tbl in enumerate(rd_tables):
        if len(tbl) < 2 or "연구개발 실적" not in " ".join(tbl[0]):
            continue
        for r in tbl[1:]:
            if len(r) < 2 or not r[0]:
                continue
            inferred = _infer_rd_segment_and_tags(r[0], r[1])
            rd_projects.append(
                {
                    "project_id": f"kt_2026q3_rd_{proj_idx:03d}",
                    "project_type": "RD_INITIATIVE",
                    "title": r[0],
                    "expected_impact": r[1],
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

    return {"rd_expense": rd_expense, "org_units": org_units, "rd_projects": rd_projects}
