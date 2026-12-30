"""Unified AUTO-IR Multi-Company Runner: DART auto-discovery -> L1~L4 -> Gemini LLM -> JSON."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.adapters.dart import DartClient, load_env
from pipeline.extractors.dart_parser import (
    build_l1_financials,
    extract_trade_balances,
    build_l25_subsidiaries_and_orders,
    build_l3_l4_rd,
    extract_section_any,
    strip_tags,
)
from pipeline.refresh_numbers import segments_for
from pipeline.extractors.llm_enricher import enrich_with_gemini, extract_l2_segments_with_gemini


def discover_latest_periodic_filing(client: DartClient, corp_code: str) -> Dict[str, str]:
    end_dt = datetime.now()
    bgn_dt = end_dt - timedelta(days=400)
    filings = client.list_disclosures(
        corp_code=corp_code,
        bgn_de=bgn_dt.strftime("%Y%m%d"),
        end_de=end_dt.strftime("%Y%m%d"),
        pblntf_ty="A",
        page_count=20,
    )
    for f in filings:
        nm = f.get("report_nm", "")
        m = re.search(r"(사업보고서|반기보고서|분기보고서)\s*\((\d{4})\.(\d{2})\)", nm)
        if not m:
            continue
        kind, year, month = m.group(1), m.group(2), m.group(3)
        if kind == "사업보고서":
            reprt_code, period = "11011", f"{year}FY"
        elif kind == "반기보고서":
            reprt_code, period = "11012", f"{year}Q2"
        elif month == "03":
            reprt_code, period = "11013", f"{year}Q1"
        else:
            reprt_code, period = "11014", f"{year}Q3"
        return {
            "rcept_no": f["rcept_no"],
            "report_nm": nm,
            "rcept_dt": f["rcept_dt"],
            "year": year,
            "reprt_code": reprt_code,
            "period": period,
        }
    raise RuntimeError(f"No periodic filing found for corp_code={corp_code}")


def run_for_company(stock_code: str, skip_llm: bool = False) -> Path:
    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")

    corp = client.get_corp_code(stock_code)
    corp_code = corp["corp_code"]
    latest = discover_latest_periodic_filing(client, corp_code)
    year, reprt_code, period, rcept_no = (
        latest["year"],
        latest["reprt_code"],
        latest["period"],
        latest["rcept_no"],
    )

    raw_dir = ROOT / "pipeline/data/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    cfs_file = raw_dir / f"{stock_code}_cfs_{period}.json"
    if cfs_file.exists():
        cfs_rows = json.loads(cfs_file.read_text(encoding="utf-8"))
    else:
        cfs_rows = client.get_financial_statements(corp_code, year, reprt_code, fs_div="CFS")
        cfs_file.write_text(json.dumps(cfs_rows, ensure_ascii=False, indent=2), encoding="utf-8")

    xml_files = client.download_document_xml(rcept_no, raw_dir / "filings")
    main_xml = max(xml_files, key=lambda p: p.stat().st_size)
    raw_xml = main_xml.read_text(encoding="utf-8", errors="ignore")

    l1 = build_l1_financials(cfs_rows, extract_trade_balances(raw_xml))
    l2 = segments_for(client, stock_code, period, raw_xml, l1["income_statement"])
    if not l2["segments"] and not skip_llm:
        _, seg_sec = extract_section_any(
            raw_xml,
            [r"(?:부문별\s*보고|부문별\s*정보|부문정보|영업부문).*연결", r"(?:부문별\s*보고|부문별\s*정보|부문정보|영업부문)"],
        )
        fallback_segs = extract_l2_segments_with_gemini(strip_tags(seg_sec), l1["income_statement"])
        if fallback_segs:
            l2["segments"] = fallback_segs
    l25_orders = build_l25_subsidiaries_and_orders(raw_xml, rcept_no)
    l3_l4_rd = build_l3_l4_rd(raw_xml, rcept_no)

    e2e_doc = {
        "schema_version": "1.1-multicompany",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "company": {
            "corp_code": corp_code,
            "stock_code": stock_code,
            "name": corp["corp_name"],
        },
        "period": period,
        "rcept_no": rcept_no,
        "report_nm": latest["report_nm"],
        "rcept_dt": latest["rcept_dt"],
        "L1_financials": l1,
        "L2_segments": l2,
        "L25_subsidiaries": l25_orders["subsidiaries"],
        "L3_org_units": l3_l4_rd["org_units"],
        "L3_sales_orgs": l25_orders["sales_orgs"],
        "L3_rd_expense": l3_l4_rd["rd_expense"],
        "L4_order_projects": l25_orders["order_projects"],
        "L4_rd_projects": l3_l4_rd["rd_projects"],
    }

    e2e_doc["AI_insights"] = enrich_with_gemini(e2e_doc, api_key="" if skip_llm else None)

    out_path = ROOT / f"pipeline/data/{stock_code}_{period}_e2e_enriched.json"
    out_path.write_text(json.dumps(e2e_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="AUTO-IR Multi-Company E2E Pipeline")
    parser.add_argument("--stocks", nargs="+", default=["030200"], help="6-digit KRX stock codes (e.g. 030200 017670)")
    parser.add_argument("--skip-llm", action="store_true", help="Use deterministic baseline instead of Gemini API")
    args = parser.parse_args()

    for sc in args.stocks:
        out_path = run_for_company(sc, skip_llm=args.skip_llm)
        doc = json.loads(out_path.read_text(encoding="utf-8"))
        inc = doc["L1_financials"]["income_statement"]
        print(f"\n=== [{doc['company']['name']} ({sc})] {doc['period']} ({doc['rcept_no']}) ===")
        print(f"  L1: 매출 {inc['revenue_3m'] / 100:,.1f}억 | 영업이익 {inc['operating_income_3m'] / 100:,.1f}억 (OPM {inc['operating_margin_3m_pct']}%)")
        print(f"  L2: {len(doc['L2_segments']['segments'])}개 부문 (L1 대사={doc['L2_segments']['reconciled_with_l1']}, 출처={doc['L2_segments']['source_section']})")
        print(f"  L2.5: {len(doc['L25_subsidiaries'])}개 자회사/사업부 | L3 조직: {len(doc['L3_org_units'])}팀 | L4 수주 {len(doc['L4_order_projects'])}건 + R&D {len(doc['L4_rd_projects'])}건")
        print(f"  AI: mode={doc['AI_insights'].get('mode')} -> {doc['AI_insights'].get('executive_brief', [''])[0]}")
        print(f"  Saved -> {out_path}")


if __name__ == "__main__":
    main()
