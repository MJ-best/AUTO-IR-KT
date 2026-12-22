"""Multi-company auto-discovery test: Run AUTO-IR pipeline on SKT (017670) as 2nd company."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.adapters.dart import DartClient, load_env


def discover_latest_periodic_filing(client: DartClient, corp_code: str):
    """Automatically find the latest quarterly/half-year/annual filing and its matching reprt_code."""
    end_dt = datetime.now()
    bgn_dt = end_dt - timedelta(days=400)
    filings = client.list_disclosures(
        corp_code=corp_code,
        bgn_de=bgn_dt.strftime("%Y%m%d"),
        end_de=end_dt.strftime("%Y%m%d"),
        pblntf_ty="A",  # 정기공시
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


def main() -> None:
    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")

    for sc in ("030200", "017670"):  # KT, SKT
        corp = client.get_corp_code(sc)
        latest = discover_latest_periodic_filing(client, corp["corp_code"])
        print(f"[{corp['corp_name']} ({sc})] corp_code={corp['corp_code']} -> {latest['period']} | {latest['rcept_no']} | {latest['report_nm']}")

        # Check CFS availability and download XML for SKT to inspect segment/R&D headings
        cfs = client.get_financial_statements(corp["corp_code"], latest["year"], latest["reprt_code"], "CFS")
        print(f"  CFS rows: {len(cfs)}")
        if sc == "017670":
            raw_dir = ROOT / "pipeline/data/raw"
            (raw_dir / f"{sc}_cfs_{latest['period']}.json").write_text(
                json.dumps(cfs, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            files = client.download_document_xml(latest["rcept_no"], raw_dir / "filings")
            main_xml = max(files, key=lambda p: p.stat().st_size)
            raw = main_xml.read_text(encoding="utf-8", errors="ignore")
            titles = [re.sub(r"<[^>]+>", "", t).strip() for t in re.findall(r"<TITLE[^>]*>(.*?)</TITLE>", raw, flags=re.DOTALL)]
            print(f"  SKT XML size={main_xml.stat().st_size / 1024 / 1024:.2f}MB, titles={len(titles)}")
            for t in titles:
                if any(k in t for k in ("부문별", "영업부문", "매출 및 수주", "연구개발", "주요계약")):
                    print(f"    - {t}")


if __name__ == "__main__":
    main()
