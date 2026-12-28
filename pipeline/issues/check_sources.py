"""영향 항목의 인용문을 DART 원문과 대조하고 기록한다. 실행: python3 -m pipeline.issues.check_sources"""
from __future__ import annotations

import json
from datetime import date

from pipeline import ledger
from pipeline.adapters.dart import DartClient, load_env
from pipeline.extractors.dart_parser import strip_tags
from pipeline.issues.verify import check_citation


def main() -> None:
    load_env(ledger.DATA.parent.parent / ".env")
    client, texts = DartClient(cache_dir=ledger.DATA / "cache"), {}
    for path in sorted((ledger.DATA / "issues").glob("[0-9]*[0-9].json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for c in doc["claims"]:
            cit = c["citation"]
            rn = cit.get("rcept_no")
            if not rn or c["amount_krw_m"] is None:
                continue
            if rn not in texts:
                files = client.download_document_xml(rn, ledger.DATA / "raw/filings")
                texts[rn] = strip_tags(max(files, key=lambda p: p.stat().st_size).read_text(encoding="utf-8", errors="ignore"))
            why = check_citation(c, texts[rn])
            cit.pop("verified_quote", None)
            cit.pop("verified_at", None)
            if why is None:
                cit.update(verified_quote=cit["quote"], verified_at=date.today().isoformat())
            print(f"{path.stem} {c['claim_id']}: {why or '원문 일치'}")
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
