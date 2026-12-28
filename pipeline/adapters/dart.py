"""Common OpenDART API adapter (multi-company ready)."""
from __future__ import annotations

import gzip
import http.client
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional


BASE_URL = "https://opendart.fss.or.kr/api"


def load_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip())


class DartClient:
    def __init__(self, api_key: Optional[str] = None, cache_dir: Optional[Path] = None) -> None:
        self.api_key = api_key or os.environ.get("DART_API_KEY")
        if not self.api_key:
            raise ValueError("DART_API_KEY is required")
        self.cache_dir = cache_dir or Path("pipeline/data/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_bytes(self, endpoint: str, params: Dict[str, Any]) -> bytes:
        q = {"crtfc_key": self.api_key, **params}
        url = f"{BASE_URL}/{endpoint}?{urllib.parse.urlencode(q)}"
        req = urllib.request.Request(url, headers={"User-Agent": "AUTO-IR/0.1", "Accept-Encoding": "gzip"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    body = resp.read()
                    return gzip.decompress(body) if resp.headers.get("Content-Encoding") == "gzip" else body
            except urllib.error.HTTPError as e:
                if e.code < 500 or attempt == 3:
                    raise
            except (urllib.error.URLError, OSError, http.client.IncompleteRead):
                if attempt == 3:
                    raise
            time.sleep(2 * 2**attempt)
        raise AssertionError("unreachable")

    def _get_json(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        raw = self._get_bytes(endpoint, params)
        data = json.loads(raw.decode("utf-8"))
        status = data.get("status")
        if status not in ("000", "013"):  # 000: OK, 013: No data
            raise RuntimeError(f"DART API error ({endpoint}): {status} - {data.get('message')}")
        return data

    def get_corp_code(self, stock_code: str) -> Dict[str, str]:
        """Resolve 6-digit KRX stock_code to 8-digit DART corp_code."""
        cache_file = self.cache_dir / "corp_codes.json"
        if cache_file.exists():
            mapping = json.loads(cache_file.read_text(encoding="utf-8"))
        else:
            raw_zip = self._get_bytes("corpCode.xml", {})
            mapping = {}
            with zipfile.ZipFile(io.BytesIO(raw_zip)) as zf:
                xml_name = zf.namelist()[0]
                root = ET.fromstring(zf.read(xml_name))
                for item in root.findall("list"):
                    sc = (item.findtext("stock_code") or "").strip()
                    if sc:
                        mapping[sc] = {
                            "corp_code": (item.findtext("corp_code") or "").strip(),
                            "corp_name": (item.findtext("corp_name") or "").strip(),
                            "stock_code": sc,
                            "modify_date": (item.findtext("modify_date") or "").strip(),
                        }
            cache_file.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")

        if stock_code not in mapping:
            raise KeyError(f"Stock code {stock_code} not found in DART corpCode list")
        return mapping[stock_code]

    def get_company_overview(self, corp_code: str) -> Dict[str, Any]:
        return self._get_json("company.json", {"corp_code": corp_code})

    def list_disclosures(
        self,
        corp_code: str,
        bgn_de: str,
        end_de: str,
        pblntf_ty: Optional[str] = None,
        page_count: int = 50,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "corp_code": corp_code,
            "bgn_de": bgn_de,
            "end_de": end_de,
            "page_count": page_count,
        }
        if pblntf_ty:
            params["pblntf_ty"] = pblntf_ty
        data = self._get_json("list.json", params)
        return data.get("list", [])

    def list_all_disclosures(self, corp_code: str, bgn_de: str, end_de: str) -> List[Dict[str, Any]]:
        """기간 안의 모든 유형 공시(정기·주요사항·거래소 등)를 페이지를 넘기며 모은다."""
        out: List[Dict[str, Any]] = []
        page = 1
        while True:
            data = self._get_json("list.json", {"corp_code": corp_code, "bgn_de": bgn_de, "end_de": end_de, "page_count": 100, "page_no": page})
            out += data.get("list", [])
            if page >= int(data.get("total_page", 1)):
                return out
            page += 1

    def get_financial_statements(
        self,
        corp_code: str,
        bsns_year: str,
        reprt_code: str,
        fs_div: str = "CFS",
    ) -> List[Dict[str, Any]]:
        """
        reprt_code:
          11013: 1Q report
          11012: Half-year report
          11014: 3Q report
          11011: Annual business report
        fs_div: CFS (consolidated) or OFS (separate)
        """
        data = self._get_json(
            "fnlttSinglAcntAll.json",
            {
                "corp_code": corp_code,
                "bsns_year": bsns_year,
                "reprt_code": reprt_code,
                "fs_div": fs_div,
            },
        )
        return data.get("list", [])

    def download_document_xml(self, rcept_no: str, out_dir: Path) -> List[Path]:
        """Download and extract filing XML files for a given rcept_no."""
        target = out_dir / rcept_no
        target.mkdir(parents=True, exist_ok=True)
        existing = list(target.glob("*.xml"))
        if existing:
            return existing
        raw_zip = self._get_bytes("document.xml", {"rcept_no": rcept_no})
        extracted: List[Path] = []
        with zipfile.ZipFile(io.BytesIO(raw_zip)) as zf:
            for name in zf.namelist():
                p = target / name
                p.write_bytes(zf.read(name))
                extracted.append(p)
        return extracted
