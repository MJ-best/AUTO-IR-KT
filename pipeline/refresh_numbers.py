"""화면 IR 자료의 재무·부문·자회사 숫자를 DART 원자료로 다시 만든다. 실행: python3 -m pipeline.refresh_numbers

시계열과 R&D·조직 목록은 그대로 둔다. AI 요약은 부문 숫자가 바뀐 회사만 공시 숫자로 다시 쓴다.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from pipeline.adapters.dart import DartClient, load_env
from pipeline.extractors.dart_parser import (
    CUMULATIVE_SEGMENTS,
    build_l1_financials,
    build_l2_from_cumulative,
    build_l2_segments,
    build_l25_subsidiaries_and_orders,
    extract_trade_balances,
)
from pipeline.extractors.llm_enricher import build_numeric_brief

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "pipeline/data/raw"


def report_xml(client: DartClient, rcept_no: str) -> str:
    files = client.download_document_xml(rcept_no, RAW / "filings")
    return max(files, key=lambda p: p.stat().st_size).read_text(encoding="utf-8", errors="ignore")


def previous_report_xml(client: DartClient, stock: str, period: str) -> str | None:
    """직전 분기 보고서 원문. 1분기는 뺄 누적이 없어 None."""
    year, q = period.split("Q")
    if q == "1":
        return None
    path = RAW / f"{stock}_cfs_{year}Q{int(q) - 1}.json"
    if not path.exists():
        corp = client.get_corp_code(stock)["corp_code"]
        rows = client.get_financial_statements(corp, year, {"2": "11013", "3": "11012", "4": "11014"}[q], fs_div="CFS")
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return report_xml(client, json.loads(path.read_text(encoding="utf-8"))[0]["rcept_no"])


def segments_for(client: DartClient, stock: str, period: str, xml: str, income: Dict[str, Any]) -> Dict[str, Any]:
    if stock in CUMULATIVE_SEGMENTS:
        return build_l2_from_cumulative(stock, xml, previous_report_xml(client, stock, period), income)
    return build_l2_segments(xml, income)


def refresh(client: DartClient, stock: str, period: str) -> Dict[str, Any]:
    name = f"{stock}_{period}_e2e_enriched.json"
    doc = json.loads((ROOT / "pipeline/data" / name).read_text(encoding="utf-8"))
    rows = json.loads((RAW / f"{stock}_cfs_{period}.json").read_text(encoding="utf-8"))
    xml = report_xml(client, doc["rcept_no"])
    doc["L1_financials"] = build_l1_financials(rows, extract_trade_balances(xml))
    doc["L2_segments"] = segments_for(client, stock, period, xml, doc["L1_financials"]["income_statement"])
    if not doc["L2_segments"]["reconciled_with_l1"]:
        raise ValueError(f"{stock} {period}: 부문 합계가 전사 실적과 다름")
    doc["L25_subsidiaries"] = build_l25_subsidiaries_and_orders(xml, doc["rcept_no"])["subsidiaries"]
    if stock in CUMULATIVE_SEGMENTS:
        doc["AI_insights"] = build_numeric_brief(doc)
    text = json.dumps(doc, ensure_ascii=False, indent=2)
    for folder in ("pipeline/data", "web/data"):
        (ROOT / folder / name).write_text(text, encoding="utf-8")
    return doc


def main() -> None:
    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")
    for path in sorted((ROOT / "web/data").glob("*_e2e_enriched.json")):
        stock, period = path.name.split("_")[:2]
        doc = refresh(client, stock, period)
        print(stock, period, [(s["name"], s["revenue_3m"], s["operating_income_3m"]) for s in doc["L2_segments"]["segments"]], doc["L1_financials"]["ccc_metrics"])


if __name__ == "__main__":
    main()
