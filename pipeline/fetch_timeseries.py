"""Fetch 7-quarter (2025Q1 ~ 2026Q3) DART CFS timeseries and attach to *_2026Q3_e2e_enriched.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.adapters.dart import DartClient, load_env
from pipeline.extractors.dart_parser import parse_int


PERIOD_SPECS = [
    ("2025Q1", "2025", "11013"),
    ("2025Q2", "2025", "11012"),
    ("2025Q3", "2025", "11014"),
    ("2025FY", "2025", "11011"),  # Used to compute 2025Q4 = 2025FY - 2025Q3_YTD
    ("2026Q1", "2026", "11013"),
    ("2026Q2", "2026", "11012"),
    ("2026Q3", "2026", "11014"),
]


def _extract_period_metrics(rows: List[Dict[str, Any]], is_annual: bool = False) -> Dict[str, Optional[int]]:
    def find_exact_or_sub(sj_divs: List[str], keywords: List[str], field: str, exact_only: bool = False) -> Optional[int]:
        for kw in keywords:
            for r in rows:
                if r.get("sj_div") in sj_divs and r.get("account_nm", "").strip() == kw:
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        if exact_only:
            return None
        for r in rows:
            if r.get("sj_div") in sj_divs:
                nm = r.get("account_nm", "")
                if any(kw in nm for kw in keywords):
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        return None

    def sum_debt() -> int:
        tot = 0
        for r in rows:
            if r.get("sj_div") == "BS":
                nm = r.get("account_nm", "")
                if any(k in nm for k in ("차입금", "사채")) and not any(ex in nm for ex in ("이자", "자산", "전환권")):
                    amt = parse_int(r.get("thstrm_amount", ""))
                    if amt is not None:
                        tot += amt
        return tot

    rev_q = find_exact_or_sub(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_amount")
    rev_ytd = rev_q if is_annual else find_exact_or_sub(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_add_amount") or rev_q
    op_q = find_exact_or_sub(["IS", "CIS"], ["영업이익"], "thstrm_amount")
    op_ytd = op_q if is_annual else find_exact_or_sub(["IS", "CIS"], ["영업이익"], "thstrm_add_amount") or op_q
    ni_q = find_exact_or_sub(["IS", "CIS"], ["당기순이익", "분기순이익"], "thstrm_amount", exact_only=True)
    ni_ytd = ni_q if is_annual else find_exact_or_sub(["IS", "CIS"], ["당기순이익", "분기순이익"], "thstrm_add_amount", exact_only=True) or ni_q

    assets = find_exact_or_sub(["BS"], ["자산총계"], "thstrm_amount", exact_only=True)
    equity = find_exact_or_sub(["BS"], ["자본총계"], "thstrm_amount", exact_only=True)
    debt = sum_debt()
    ocf_ytd = find_exact_or_sub(["CF"], ["영업활동으로 인한 현금흐름", "영업활동현금흐름"], "thstrm_amount")

    to_m = lambda x: round(x / 1_000_000) if x is not None else None
    return {
        "rev_q": to_m(rev_q),
        "rev_ytd": to_m(rev_ytd),
        "op_q": to_m(op_q),
        "op_ytd": to_m(op_ytd),
        "ni_q": to_m(ni_q),
        "ni_ytd": to_m(ni_ytd),
        "assets": to_m(assets),
        "equity": to_m(equity),
        "debt": to_m(debt),
        "ocf_ytd": to_m(ocf_ytd),
    }


def build_timeseries_for_stock(client: DartClient, stock_code: str) -> List[Dict[str, Any]]:
    corp = client.get_corp_code(stock_code)
    corp_code = corp["corp_code"]
    raw_dir = ROOT / "pipeline/data/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    fetched: Dict[str, Dict[str, Optional[int]]] = {}
    for label, year, reprt_code in PERIOD_SPECS:
        cache_f = raw_dir / f"{stock_code}_cfs_{label}.json"
        if cache_f.exists():
            rows = json.loads(cache_f.read_text(encoding="utf-8"))
        else:
            rows = client.get_financial_statements(corp_code, year, reprt_code, fs_div="CFS")
            cache_f.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        if rows:
            fetched[label] = _extract_period_metrics(rows, is_annual=(label.endswith("FY")))

    series: List[Dict[str, Any]] = []
    ordered_quarters = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

    for q in ordered_quarters:
        if q == "2025Q4":
            fy = fetched.get("2025FY")
            q3 = fetched.get("2025Q3")
            if not fy or not q3:
                continue
            rev = (fy["rev_ytd"] - q3["rev_ytd"]) if (fy["rev_ytd"] is not None and q3["rev_ytd"] is not None) else None
            op = (fy["op_ytd"] - q3["op_ytd"]) if (fy["op_ytd"] is not None and q3["op_ytd"] is not None) else None
            ni = (fy["ni_ytd"] - q3["ni_ytd"]) if (fy["ni_ytd"] is not None and q3["ni_ytd"] is not None) else None
            ocf_q = (fy["ocf_ytd"] - q3["ocf_ytd"]) if (fy["ocf_ytd"] is not None and q3["ocf_ytd"] is not None) else None
            assets, equity, debt = fy["assets"], fy["equity"], fy["debt"]
        else:
            cur = fetched.get(q)
            if not cur:
                continue
            rev, op, ni = cur["rev_q"], cur["op_q"], cur["ni_q"]
            assets, equity, debt = cur["assets"], cur["equity"], cur["debt"]
            # Standalone quarterly OCF from YTD diff
            prev_q = {"2025Q2": "2025Q1", "2025Q3": "2025Q2", "2026Q2": "2026Q1", "2026Q3": "2026Q2"}.get(q)
            if prev_q and prev_q in fetched and cur["ocf_ytd"] is not None and fetched[prev_q]["ocf_ytd"] is not None:
                ocf_q = cur["ocf_ytd"] - fetched[prev_q]["ocf_ytd"]
            else:
                ocf_q = cur["ocf_ytd"]

        opm = round((op / rev) * 100, 2) if (op is not None and rev) else None
        series.append(
            {
                "period": q,
                "revenue": rev,
                "operating_income": op,
                "operating_margin_pct": opm,
                "net_income": ni,
                "operating_cf": ocf_q,
                "total_assets": assets,
                "total_equity": equity,
                "total_debt": debt,
            }
        )
    return series


def main() -> None:
    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")

    for sc in ("030200", "017670", "032640"):
        ts = build_timeseries_for_stock(client, sc)
        target = ROOT / f"pipeline/data/{sc}_2026Q3_e2e_enriched.json"
        doc = json.loads(target.read_text(encoding="utf-8"))
        doc["L1_timeseries"] = ts
        target.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{doc['company']['name']} ({sc})] Attached {len(ts)} quarters:")
        for row in ts:
            rev_e = f"{row['revenue']/100:,.0f}억" if row["revenue"] is not None else "-"
            op_e = f"{row['operating_income']/100:,.0f}억" if row["operating_income"] is not None else "-"
            print(f"  {row['period']}: 매출 {rev_e:>8s} | 영업이익 {op_e:>7s} (OPM {row['operating_margin_pct']}%)")


if __name__ == "__main__":
    main()
