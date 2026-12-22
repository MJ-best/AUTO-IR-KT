"""Inspect KT's latest DART filing XML (2026Q3) to see L2/L3/L4 extractable sections."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.adapters.dart import DartClient, load_env


def strip_tags(html_text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html_text)
    text = re.sub(r"&nbsp;|&#160;", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def main() -> None:
    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")

    rcept_no = "20261116001593"  # KT 2026.09 분기보고서
    out_dir = ROOT / "pipeline/data/raw/filings"
    files = client.download_document_xml(rcept_no, out_dir)
    print(f"Downloaded {len(files)} XML file(s) for {rcept_no}:")
    for f in files:
        print(f"  - {f.name} ({f.stat().st_size / 1024 / 1024:.2f} MB)")

    # Parse main XML (largest file)
    main_xml = max(files, key=lambda p: p.stat().st_size)
    raw = main_xml.read_text(encoding="utf-8", errors="ignore")

    # Find section titles (<TITLE ...>...</TITLE>)
    titles = re.findall(r"<TITLE[^>]*>(.*?)</TITLE>", raw, flags=re.DOTALL | re.IGNORECASE)
    clean_titles = [strip_tags(t) for t in titles if strip_tags(t)]
    print(f"\nFound {len(clean_titles)} <TITLE> headings. Key business/segment/R&D headings:")
    for idx, t in enumerate(clean_titles):
        if any(
            kw in t
            for kw in (
                "사업의 내용",
                "사업의 개요",
                "주요 제품",
                "매출",
                "수주",
                "연구개발",
                "부문별",
                "영업부문",
                "종속기업",
                "신규사업",
                "조직",
            )
        ):
            print(f"  [{idx:03d}] {t}")

    # Extract a short preview of '영업부문' or '연구개발' to verify richness
    for keyword in ("영업부문", "연구개발실적", "주요 제품 및 서비스"):
        m = re.search(rf"<TITLE[^>]*>[^<]*{keyword}[^<]*</TITLE>", raw, flags=re.IGNORECASE)
        if m:
            snippet = strip_tags(raw[m.start() : m.start() + 3500])[:650]
            print(f"\n--- Preview [{keyword}] ---")
            print(snippet)


if __name__ == "__main__":
    main()
