"""Firestore Multi-Company Sync Engine (supports dry-run, Firebase Emulator, and Production REST/Admin)."""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent.parent


def _to_firestore_value(v: Any) -> Dict[str, Any]:
    """Convert Python value to Firestore REST API Value object."""
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    if isinstance(v, str):
        return {"stringValue": v}
    if isinstance(v, list):
        return {"arrayValue": {"values": [_to_firestore_value(x) for x in v]}}
    if isinstance(v, dict):
        return {"mapValue": {"fields": {str(k): _to_firestore_value(val) for k, val in v.items()}}}
    return {"stringValue": str(v)}


def build_firestore_documents(e2e_doc: Dict[str, Any]) -> List[Tuple[str, Dict[str, Any]]]:
    """
    Transform a single E2E enriched JSON into normalized multi-company Firestore documents:
      - companies/{stock_code}
      - companies/{stock_code}/periods/{period}
      - companies/{stock_code}/periods/{period}/segments/{segment_id}
      - companies/{stock_code}/periods/{period}/subsidiaries/{sub_id}
      - companies/{stock_code}/periods/{period}/projects/{project_id}
    """
    sc = e2e_doc["company"]["stock_code"]
    period = e2e_doc["period"]
    docs: List[Tuple[str, Dict[str, Any]]] = []

    # 1. Company root profile
    docs.append(
        (
            f"companies/{sc}",
            {
                "stock_code": sc,
                "corp_code": e2e_doc["company"]["corp_code"],
                "name": e2e_doc["company"]["name"],
                "latest_period": period,
                "latest_rcept_no": e2e_doc["rcept_no"],
                "updated_at": e2e_doc.get("generated_at", ""),
            },
        )
    )

    # 2. Period summary (L1 Financials + L3 Org/R&D Expense + AI Insights)
    docs.append(
        (
            f"companies/{sc}/periods/{period}",
            {
                "period": period,
                "rcept_no": e2e_doc["rcept_no"],
                "report_nm": e2e_doc.get("report_nm", ""),
                "rcept_dt": e2e_doc.get("rcept_dt", ""),
                "reconciled_with_l1": e2e_doc["L2_segments"].get("reconciled_with_l1", False),
                "L1_financials": e2e_doc["L1_financials"],
                "L2_reconciliation": e2e_doc["L2_segments"].get("reconciliation", {}),
                "L3_org_units": e2e_doc.get("L3_org_units", []),
                "L3_sales_orgs": e2e_doc.get("L3_sales_orgs", []),
                "L3_rd_expense": e2e_doc.get("L3_rd_expense", {}),
                "AI_insights": e2e_doc.get("AI_insights", {}),
            },
        )
    )

    # 3. L2 Segments
    for idx, seg in enumerate(e2e_doc["L2_segments"].get("segments", []), start=1):
        seg_id = seg.get("segment_id") or f"seg_{idx:02d}"
        docs.append((f"companies/{sc}/periods/{period}/segments/{seg_id}", seg))

    # 4. L2.5 Subsidiaries
    for idx, sub in enumerate(e2e_doc.get("L25_subsidiaries", []), start=1):
        docs.append((f"companies/{sc}/periods/{period}/subsidiaries/sub_{idx:02d}", sub))

    # 5. L4 Projects (Orders + R&D Initiatives)
    for proj in e2e_doc.get("L4_order_projects", []):
        docs.append((f"companies/{sc}/periods/{period}/projects/{proj['project_id']}", proj))
    for proj in e2e_doc.get("L4_rd_projects", []):
        docs.append((f"companies/{sc}/periods/{period}/projects/{proj['project_id']}", proj))

    return docs


def push_to_firestore(
    docs: List[Tuple[str, Dict[str, Any]]],
    project_id: str,
    emulator_host: str | None = None,
    access_token: str | None = None,
) -> int:
    """Write documents to Firestore via REST API (Emulator or Production)."""
    if emulator_host:
        base = f"http://{emulator_host}/v1/projects/{project_id}/databases/(default)/documents"
    else:
        base = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents"

    headers = {"Content-Type": "application/json"}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    written = 0
    for doc_path, data in docs:
        url = f"{base}/{doc_path}"
        body = json.dumps({"fields": {k: _to_firestore_value(v) for k, v in data.items()}}).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="PATCH")
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status in (200, 201):
                written += 1
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync AUTO-IR E2E JSON files to Firestore")
    parser.add_argument("--files", nargs="+", required=True, help="Paths to *_e2e_enriched.json")
    parser.add_argument("--project", default=os.environ.get("FIREBASE_PROJECT_ID", "auto-ir-demo"))
    parser.add_argument("--emulator", default=os.environ.get("FIRESTORE_EMULATOR_HOST"))
    parser.add_argument("--dry-run", action="store_true", help="Validate & print Firestore document plan without network calls")
    args = parser.parse_args()

    total_docs = 0
    for fpath in args.files:
        doc = json.loads(Path(fpath).read_text(encoding="utf-8"))
        fs_docs = build_firestore_documents(doc)
        total_docs += len(fs_docs)
        sc = doc["company"]["stock_code"]
        print(f"[{doc['company']['name']} ({sc}) / {doc['period']}] Prepared {len(fs_docs)} Firestore documents:")
        # Show collection counts
        counts: Dict[str, int] = {}
        for path, _ in fs_docs:
            parts = path.split("/")
            bucket = "/".join(parts[i] if i % 2 == 0 else "{id}" for i in range(len(parts)))
            counts[bucket] = counts.get(bucket, 0) + 1
        for k, v in counts.items():
            print(f"  - {k}: {v} doc(s)")

        if not args.dry_run:
            token = os.environ.get("GOOGLE_OAUTH_ACCESS_TOKEN")
            written = push_to_firestore(fs_docs, args.project, emulator_host=args.emulator, access_token=token)
            print(f"  -> Synced {written}/{len(fs_docs)} docs to Firestore (project={args.project})")

    if args.dry_run:
        print(f"\n[Dry-Run Complete] Total {total_docs} Firestore documents validated and ready for sync.")


if __name__ == "__main__":
    main()
