"""회사 공시 목록을 받고, 영향 분석에 쓰는 공시만 골라 원문을 내려받는다."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any, Dict, List

from pipeline import ledger
from pipeline.adapters.dart import DartClient

RAW = ledger.DATA / "raw" / "filings"
PERIODIC = re.compile(r"(사업|반기|분기)보고서 \((\d{4})\.(\d{2})\)")
EVENT = re.compile(r"풍문|조회공시|손익구조|소송|횡령|영업실적등에대한전망|투자판단|기타경영|장래사업|신규시설|중대재해|자산양도|부동산매도|타법인주식")


def period_of(name: str):
    m = PERIODIC.search(name)
    return (int(m[2]), (int(m[3]) + 2) // 3) if m and "해외" not in name else None


def collect(client: DartClient, stock: str, corp_code: str, since: str = "20250101", refresh: bool = False) -> List[Dict[str, Any]]:
    """[{rcept_no, date, name, period}] 접수일 순. 원문이 있는 것만 돌려준다."""
    index = ledger.DATA / "raw" / f"disclosures_{stock}.json"
    if refresh or not index.exists():
        index.parent.mkdir(parents=True, exist_ok=True)
        listing = client.list_all_disclosures(corp_code, since, date.today().strftime("%Y%m%d"))
        index.write_text(json.dumps(listing, ensure_ascii=False), encoding="utf-8")
    picked = [
        {"rcept_no": x["rcept_no"], "date": f"{x['rcept_dt'][:4]}-{x['rcept_dt'][4:6]}-{x['rcept_dt'][6:]}", "name": x["report_nm"].strip(), "period": period_of(x["report_nm"])}
        for x in json.loads(index.read_text(encoding="utf-8"))
        if period_of(x["report_nm"]) or EVENT.search(x["report_nm"])
    ]

    def fetch(item: Dict[str, Any]) -> bool:
        if any((RAW / item["rcept_no"]).glob("*.xml")):
            return True
        try:
            return bool(client.download_document_xml(item["rcept_no"], RAW))
        except Exception as exc:  # 한 건이 없어도 나머지는 진행하고, 빠진 공시는 알린다
            print(f"  원문 없음: {item['rcept_no']} {item['name']} ({type(exc).__name__})")
            return False

    with ThreadPoolExecutor(4) as pool:
        ok = list(pool.map(fetch, picked))
    return sorted((p for p, good in zip(picked, ok) if good), key=lambda p: (p["date"], p["rcept_no"]))
