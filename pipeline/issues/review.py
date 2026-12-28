"""추출 후보를 사람이 승인·기각한다. 승인한 것만 계산에 들어간다.

  python3 -m pipeline.issues.review 030200                     # 대기 목록
  python3 -m pipeline.issues.review 030200 --accept <후보 id>   # 등록
  python3 -m pipeline.issues.review 030200 --accept <후보 id> --new-issue <사안 id> --title <제목>   # 별도 사안으로 등록
  python3 -m pipeline.issues.review 030200 --reject <후보 id>   # 기각(다시 추출해도 유지)
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from typing import Any, Dict, Optional

from pipeline.issues.extract import OUT, PLAYBOOKS
from pipeline.issues.run import ISSUES


def accept(doc: Dict[str, Any], cand: Dict[str, Any], new_issue: Optional[str] = None, title: Optional[str] = None) -> str:
    """후보를 사안 문서에 넣고 claim_id를 돌려준다. 처음 보는 사안이면 사안도 만든다."""
    if cand["status"] == "registered":
        raise ValueError(f"이미 등록됨: {cand['registered_claim_id']}")
    if new_issue:
        if any(i["issue_id"] == new_issue for i in doc["issues"]):
            raise ValueError(f"이미 있는 사안: {new_issue}")
        cand["issue_id"] = new_issue
    span = cand["recognized_period"]
    if not any(i["issue_id"] == cand["issue_id"] for i in doc["issues"]):
        doc["issues"].append({"issue_id": cand["issue_id"], "type": cand["type"], "title": title or PLAYBOOKS[cand["type"]]["name"], "status": "ongoing",
                              "occurred_period": span if isinstance(span, str) else span[0], "disclosed_at": None})
    cit = {**cand["citation"], "source_url": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={cand['citation']['rcept_no']}",
           "verified_quote": cand["citation"]["quote"], "verified_at": date.today().isoformat()}
    # 이미 있는 항목의 근거를 공시로 바꾸거나, 금액 미상으로 남겨 둔 항목을 채운다
    old = next((c for c in doc["claims"] if c["claim_id"] == cand["registered_claim_id"]
                or (c["issue_id"] == cand["issue_id"] and c["account"] == cand["account"] and c.get("amount_krw_m") is None and c["recognized_period"] == span)), None)
    if old:
        # 공시 행에는 금액만 있고 용도가 없을 때가 많다. 사안과 이어 준 기존 출처를 함께 남긴다
        if old.get("citation"):
            old.setdefault("supporting_sources", []).append(old["citation"])
        old.update(amount_krw_m=cand["amount_krw_m"], recognized_period=span, amount_certainty=cand["amount_certainty"], citation=cit)
        return old["claim_id"]
    doc["claims"].append({
        "claim_id": cand["candidate_id"], "issue_id": cand["issue_id"], "account": cand["account"], "amount_krw_m": cand["amount_krw_m"],
        "recognized_period": span, "tax_deductible": "과징금" not in cit["quote"] and "과태료" not in cit["quote"], "recurrence": "one_off",
        "amount_certainty": cand["amount_certainty"], "attribution_certainty": cand["attribution_certainty"], "citation": cit,
    })
    return cand["candidate_id"]


def main() -> None:
    ap = argparse.ArgumentParser(description="추출 후보 검토")
    ap.add_argument("stock")
    ap.add_argument("--accept", nargs="*", default=[])
    ap.add_argument("--reject", nargs="*", default=[])
    ap.add_argument("--new-issue", help="후보 하나를 기존 사안에 합치지 않고 이 id의 새 사안으로 등록")
    ap.add_argument("--title", help="새 사안의 제목")
    args = ap.parse_args()
    if args.new_issue and len(args.accept) != 1:
        raise SystemExit("--new-issue는 후보 하나씩만 쓸 수 있음")
    cpath, ipath = OUT / f"{args.stock}.json", ISSUES / f"{args.stock}.json"
    cands = json.loads(cpath.read_text(encoding="utf-8"))
    by_id = {c["candidate_id"]: c for c in cands["claims"]}
    missing = [i for i in args.accept + args.reject if i not in by_id]
    if missing:
        raise SystemExit(f"없는 후보: {missing}")
    if args.accept:
        doc = json.loads(ipath.read_text(encoding="utf-8")) if ipath.exists() else {"stock_code": args.stock, "issues": [], "decisions": [], "claims": [], "windows": []}
        for i in args.accept:
            by_id[i].update(registered_claim_id=accept(doc, by_id[i], args.new_issue, args.title), status="registered")
        ipath.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for i in args.reject:
        by_id[i]["status"] = "rejected"
    if args.accept or args.reject:
        cpath.write_text(json.dumps(cands, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for c in cands["claims"]:
        if c["status"] in ("pending", "upgrade"):
            print(f"{c['candidate_id']}" + (f" ← {c['registered_claim_id']}의 근거 보강" if c["status"] == "upgrade" else "") + f"\n  {c['amount_krw_m']:,}백만원 {c['recognized_period']} {c['account']} {c['entity'] or ''} (공시 {c['citation']['rcept_no']})\n  “{c['citation']['quote'][:160]}”" + (f"\n  주의: {c['note']}" if c["note"] else ""))


if __name__ == "__main__":
    main()
