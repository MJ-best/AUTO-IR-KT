"""Quickly inspect tables in Section 28 (Segment Reporting), Section 6 (Contracts/R&D), and R&D Results."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
XML_PATH = ROOT / "pipeline/data/raw/filings/20261116001593/20261116001593.xml"


def strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&nbsp;|&#160;", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def extract_section(raw: str, title_substr: str) -> str:
    m = re.search(rf"<TITLE[^>]*>[^<]*{re.escape(title_substr)}[^<]*</TITLE>", raw)
    if not m:
        return ""
    start = m.start()
    # Find next <TITLE> at same or higher level (or just next TITLE)
    next_m = re.search(r"<TITLE[^>]*>", raw[m.end() :])
    end = m.end() + next_m.start() if next_m else min(len(raw), start + 30000)
    return raw[start:end]


def parse_tables(section_xml: str):
    tables = re.findall(r"<TABLE[^>]*>.*?</TABLE>", section_xml, flags=re.DOTALL | re.IGNORECASE)
    parsed = []
    for tbl in tables:
        rows = []
        for tr in re.findall(r"<TR[^>]*>(.*?)</TR>", tbl, flags=re.DOTALL | re.IGNORECASE):
            cells = [strip_tags(c) for c in re.findall(r"<(?:TD|TH)[^>]*>(.*?)</(?:TD|TH)>", tr, flags=re.DOTALL | re.IGNORECASE)]
            if any(cells):
                rows.append(cells)
        if rows:
            parsed.append(rows)
    return parsed


def main() -> None:
    raw = XML_PATH.read_text(encoding="utf-8", errors="ignore")

    for name in ("28. 부문별 보고 (연결)", "6. (제조서비스업)주요계약 및 연구개발활동", "4. 연구개발 실적"):
        sec = extract_section(raw, name)
        tables = parse_tables(sec)
        print(f"\n================ {name} (len={len(sec)}, tables={len(tables)}) ================")
        for ti, rows in enumerate(tables[:6]):
            print(f"  [Table {ti}] {len(rows)} rows:")
            for r in rows[:8]:
                print("    ", " | ".join(c[:35] for c in r[:8]))


if __name__ == "__main__":
    main()
