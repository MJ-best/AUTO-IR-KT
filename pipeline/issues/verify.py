"""검증 관문과 판정."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from pipeline import metrics
from pipeline.issues.attribute import active, effect_of

STRONG_MIN_LOW, PARTIAL_MIN_HIGH = 33.0, 10.0
_KO = {"조": 1_000_000.0, "천억": 100_000.0, "백억": 10_000.0, "억": 100.0, "천만": 10.0, "백만": 1.0, "만": 0.01, "천": 0.001}
_UNITS = "|".join(_KO)


def amounts_in(text: str) -> List[float]:
    """한국어 금액 표현 -> 백만원. '539억7900만원' -> 53979, '1조 732억원' -> 1073200"""
    out = []
    unit = rf"\d[\d,]*(?:\.\d+)?\s*(?:{_UNITS})"
    for m in re.finditer(rf"{unit}(?:\s*{unit})*\s*원", text):
        parts = re.findall(rf"(\d[\d,]*(?:\.\d+)?)\s*({_UNITS})", m.group())
        out.append(sum(float(n.replace(",", "")) * _KO[u] for n, u in parts))
    return out


def check_citation(claim: Dict[str, Any], source_text: Optional[str]) -> Optional[str]:
    """문제가 있으면 사유, 없으면 None. 원문이 없는 환경에서는 저장된 대조 기록(같은 인용문)을 인정한다."""
    cit = claim["citation"]
    quote = cit.get("quote")
    if not quote or (source_text is None and cit.get("verified_quote") != quote):
        return "원문 미대조"
    squash = lambda s: re.sub(r"\s+", " ", s).strip()
    if source_text is not None and squash(quote) not in squash(source_text):
        return "인용문이 원문에 없음"
    # 표에서 딴 인용문은 단위가 표 머리에 있어 quote_unit으로 준다
    found = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", quote)] if cit.get("quote_unit") else amounts_in(quote)
    found = [n * {"천원": 0.001, "원": 1e-6, "억원": 100.0}.get(cit.get("quote_unit"), 1.0) for n in found]
    want = cit.get("cumulative_krw_m") or abs(claim["amount_krw_m"])  # 분기 금액은 누적 공시액의 차이라 인용문에는 누적액이 있다
    if not any(abs(a - want) <= max(1.0, want * 0.001) for a in found):
        return "금액이 인용문에 없음"
    return None


def check_claims(doc: Dict[str, Any], series: Dict[str, Any], sources: Optional[Dict[str, str]] = None) -> List[Dict[str, str]]:
    issues, seen, out = {i["issue_id"]: i for i in doc["issues"]}, {}, []
    flag = lambda c, gate, why, level="review": out.append({"claim_id": c["claim_id"], "gate": gate, "level": level, "reason": why})
    for c in active(doc["claims"]):
        issue = issues.get(c["issue_id"])
        if issue is None:
            flag(c, "issue", "등록되지 않은 사안", "reject")
            continue
        if effect_of(issue["type"], c["account"]) is None:
            flag(c, "account", f"플레이북에 없는 계정: {c['account']}")
        if c["amount_krw_m"] is None:
            continue
        why = check_citation(c, (sources or {}).get(c["claim_id"]))
        if why:
            flag(c, "citation", why, "review" if why == "원문 미대조" else "reject")
        ps = c["recognized_period"]
        ps = [ps] if isinstance(ps, str) else ps
        revs = [series["revenue"].get(p) for p in ps]
        if all(revs) and abs(c["amount_krw_m"]) > sum(revs):
            flag(c, "unit", "금액이 해당 기간 매출보다 큼", "reject")
        split = c.get("allocation")
        if split and (sorted(split["amounts_krw_m"]) != sorted(ps) or abs(sum(split["amounts_krw_m"].values()) - c["amount_krw_m"]) > 1):
            flag(c, "allocation", "분기 배분의 기간이나 합계가 항목과 다름", "reject")
        if max(ps) < issue["occurred_period"]:
            flag(c, "timing", "사안 발생 전 기간에 인식됨")
        for other in seen.get((c["issue_id"], tuple(ps)), []):
            if abs(other["amount_krw_m"] - c["amount_krw_m"]) <= 0.01 * abs(c["amount_krw_m"]):
                flag(c, "duplicate", f"{other['claim_id']}와 기간·금액이 같음")
        seen.setdefault((c["issue_id"], tuple(ps)), []).append(c)
    return out


def missing_channels(doc: Dict[str, Any], issue_id: str) -> List[str]:
    """이 유형이면 보통 있어야 하는데 항목이 하나도 없는 계정."""
    from pipeline.issues.attribute import playbook
    issue = next(i for i in doc["issues"] if i["issue_id"] == issue_id)
    have = {c["account"] for c in doc["claims"] if c["issue_id"] == issue_id}
    return [c["account"] for c in playbook(issue["type"])["channels"] if c["expected"] and c["account"] not in have]


def decline_starts_after(series: Dict[str, Any], metric: str, base: str, target: str, occurred: str) -> bool:
    """구간 고점이 사안 직전 분기이거나 그 뒤인가."""
    p, vals = base, {}
    while p <= target:
        v = metrics.compute(series, p)[metric]["value"]
        if v is not None:
            vals[p] = v
        p = metrics.shift(p, 1)
    return bool(vals) and max(vals, key=vals.get) >= metrics.shift(occurred, -1)  # type: ignore[arg-type]


def verdict(attr: Dict[str, Any], metric: str, issue: Dict[str, Any], series: Dict[str, Any], blocked: bool) -> str:
    m = attr["metrics"][metric]
    if blocked or m["change"] is None:
        return "판단 보류"
    row = next(r for r in m["issues"] if r["issue_id"] == issue["issue_id"])
    if m["change"] >= 0 or not row["claims_used"]:
        return "드러나지 않음"
    if row["low_share_pct"] >= STRONG_MIN_LOW and decline_starts_after(series, metric, attr["base"], attr["target"], issue["occurred_period"]):
        return "강함"
    return "부분적" if row["high_share_pct"] >= PARTIAL_MIN_HIGH else "미미"
