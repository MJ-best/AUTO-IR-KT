"""Phase 0 PoC: Fetch KT's real financials & disclosures from OpenDART."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.adapters.dart import DartClient, load_env


def fmt_eok(val: str) -> str:
    if not val:
        return "-"
    try:
        n = int(val.replace(",", ""))
        return f"{n / 1e8:,.0f}억원"
    except ValueError:
        return val


def main() -> None:
    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")

    # 1. Resolve KT corp_code via stock_code 030200
    corp = client.get_corp_code("030200")
    corp_code = corp["corp_code"]
    print(f"[Company] {corp['corp_name']} (stock={corp['stock_code']}, dart_corp_code={corp_code})")

    # 2. Recent disclosures (last 18 months)
    end_dt = datetime.now()
    bgn_dt = end_dt - timedelta(days=540)
    disclosures = client.list_disclosures(
        corp_code=corp_code,
        bgn_de=bgn_dt.strftime("%Y%m%d"),
        end_de=end_dt.strftime("%Y%m%d"),
        page_count=100,
    )
    print(f"[Disclosures] Found {len(disclosures)} filings since {bgn_dt.strftime('%Y-%m-%d')}")

    # Show periodic reports and key IR/contract disclosures
    periodic = [d for d in disclosures if any(k in d["report_nm"] for k in ("사업보고서", "반기보고서", "분기보고서"))]
    ir_related = [
        d for d in disclosures
        if any(k in d["report_nm"] for k in ("기업설명회", "영업(잠정)실적", "단일판매", "투자판단", "신규시설투자"))
    ]

    print("\n--- Recent Periodic Reports ---")
    for d in periodic[:8]:
        print(f"  {d['rcept_dt']} | {d['rcept_no']} | {d['report_nm']}")

    print("\n--- Recent IR / Contract / Investment Disclosures ---")
    for d in ir_related[:12]:
        print(f"  {d['rcept_dt']} | {d['rcept_no']} | {d['report_nm']}")

    # 3. Try fetching the latest available consolidated financial statements
    # Check 2026 Q3 -> 2026 H1 -> 2026 Q1 -> 2025 Annual -> 2025 Q3 -> 2024 Annual
    candidates = [
        ("2026", "11014", "2026Q3"),
        ("2026", "11012", "2026Q2"),
        ("2026", "11013", "2026Q1"),
        ("2025", "11011", "2025FY"),
        ("2025", "11014", "2025Q3"),
        ("2024", "11011", "2024FY"),
    ]
    found_periods = []
    out_raw = ROOT / "pipeline/data/raw"
    out_raw.mkdir(parents=True, exist_ok=True)

    for year, code, label in candidates:
        rows = client.get_financial_statements(corp_code, year, code, fs_div="CFS")
        if rows:
            found_periods.append((label, year, code, len(rows)))
            (out_raw / f"kt_cfs_{label}.json").write_text(
                json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            if len(found_periods) >= 2:
                break

    print("\n--- Fetched Financial Statements (CFS) ---")
    for label, year, code, cnt in found_periods:
        print(f"  {label} ({year}/{code}): {cnt} account rows saved")

    # Print key IS/BS/CF items from the newest period
    if found_periods:
        newest_label = found_periods[0][0]
        rows = json.loads((out_raw / f"kt_cfs_{newest_label}.json").read_text(encoding="utf-8"))
        print(f"\n--- Key Financial Highlights ({newest_label}, CFS) ---")
        key_sj = {"IS", "CIS", "BS", "CF"}
        shown = 0
        for r in rows:
            sj = r.get("sj_div", "")
            nm = r.get("account_nm", "")
            if sj in key_sj and any(
                kw in nm
                for kw in (
                    "영업수익",
                    "매출액",
                    "영업비용",
                    "영업이익",
                    "당기순이익",
                    "자산총계",
                    "부채총계",
                    "자본총계",
                    "영업활동현금흐름",
                    "투자활동현금흐름",
                )
            ):
                thstrm = fmt_eok(r.get("thstrm_amount", ""))
                add_amt = fmt_eok(r.get("thstrm_add_amount", ""))
                frmtrm = fmt_eok(r.get("frmtrm_amount", ""))
                extra = f" (누적: {add_amt})" if add_amt != "-" else ""
                print(f"  [{sj}] {nm}: 당기 {thstrm}{extra} | 전기 {frmtrm}")
                shown += 1
                if shown >= 20:
                    break


if __name__ == "__main__":
    main()
