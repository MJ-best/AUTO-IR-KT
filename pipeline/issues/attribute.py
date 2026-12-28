"""사안별 ROE·ROI 기여도(%p). 하한과 상한을 따로 계산하고 잔차를 항상 남긴다."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from pipeline import metrics

PLAYBOOKS = Path(__file__).resolve().parent / "playbooks"
CONFIRMED = {"disclosed", "company_statement"}


@lru_cache(maxsize=None)
def playbook(issue_type: str) -> Dict[str, Any]:
    return json.loads((PLAYBOOKS / f"{issue_type}.json").read_text(encoding="utf-8"))


def effect_of(issue_type: str, account: str) -> Optional[str]:
    return next((c["effect"] for c in playbook(issue_type)["channels"] if c["account"] == account), None)


def active(claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """정정된 옛 항목은 계산에서 뺀다."""
    old = {c["supersedes"] for c in claims if c.get("supersedes")}
    return [c for c in claims if c["claim_id"] not in old]


def in_window(claim: Dict[str, Any], period: str) -> Optional[bool]:
    """LTM 구간 포함 여부. 여러 분기에 걸친 항목이 일부만 겹치면 분기별 금액을 모르므로 None."""
    ps = claim["recognized_period"]
    ps = [ps] if isinstance(ps, str) else ps
    hit = [p in metrics.window(period) for p in ps]
    return True if all(hit) else (None if any(hit) else False)


def recognized(claim: Dict[str, Any], period: str) -> Optional[float]:
    """LTM 구간에 들어간 금액(백만원). 일부 분기만 겹치면 추정 배분(allocation)을 쓰고, 그것도 없으면 None."""
    hit = in_window(claim, period)
    if hit is None and claim.get("allocation"):
        return float(sum(v for p, v in claim["allocation"]["amounts_krw_m"].items() if p in metrics.window(period)))
    if hit is None or (hit and claim["amount_krw_m"] is None):
        return None
    return claim["amount_krw_m"] if hit else 0.0


def claim_delta(claim: Dict[str, Any], effect: str, metric: str, base: str, target: str) -> Optional[float]:
    """세후 이익 변화(백만원). 미확인이면 None, 해당 지표나 구간과 무관하면 0."""
    if effect not in ("operating", "non_operating") or (metric == "ROI" and effect != "operating"):
        return 0.0
    a, b = in_window(claim, base), in_window(claim, target)
    if a is not None and a == b:
        return 0.0  # 양쪽에 모두 있거나 모두 없음: 수준에만 영향
    was, now = recognized(claim, base), recognized(claim, target)
    if was is None or now is None:
        return None
    # ROI의 분자는 영업이익 전체에 표준세율을 적용하므로 항목도 똑같이 처리한다
    rate = metrics.TAX_RATE if metric == "ROI" or claim["tax_deductible"] else 0.0
    return (now - was) * (1 - rate)


def level(series: Dict[str, Any], doc: Dict[str, Any], issue_id: str, metric: str, period: str) -> tuple:
    """그 시점의 지표가 사안 때문에 얼마나 높거나 낮은가(%p). (확인된 하한, 상한). 규칙은 attribute와 같고, 분기 배분을 모르는 항목은 뺀다."""
    kind = next(i["type"] for i in doc["issues"] if i["issue_id"] == issue_id)
    low = high = 0.0
    for c in active(doc["claims"]):
        eff = effect_of(kind, c["account"])
        if (c["issue_id"] != issue_id or not recognized(c, period)
                or eff not in ("operating", "non_operating") or (metric == "ROI" and eff != "operating")):
            continue
        d = recognized(c, period) * (1 - (metrics.TAX_RATE if metric == "ROI" or c["tax_deductible"] else 0.0))
        sure = c["amount_certainty"] in CONFIRMED
        low += d if d > 0 or (sure and c["attribution_certainty"] == "direct") else 0.0
        high += d if d < 0 or sure else 0.0
    den = metrics.compute(series, period)[metric]["denominator"]
    return low / den * 100, high / den * 100


def attribute(series: Dict[str, Any], doc: Dict[str, Any], base: str, target: str) -> Dict[str, Any]:
    mb, mt = metrics.compute(series, base), metrics.compute(series, target)
    issues = {i["issue_id"]: i for i in doc["issues"]}
    out: Dict[str, Any] = {"base": base, "target": target, "metrics": {}}
    for m in ("ROE", "ROI"):
        b, t = mb[m], mt[m]
        if b["value"] is None or t["value"] is None:
            out["metrics"][m] = {"base": b["value"], "target": t["value"], "change": None, "issues": []}
            continue
        den, change = t["denominator"], t["value"] - b["value"]
        denom_effect = b["numerator"] / den * 100 - b["value"]
        rows = []
        for iid, issue in issues.items():
            low = high = high_nonop = 0.0
            unknown, used, split = [], [], []
            for c in active(doc["claims"]):
                if c["issue_id"] != iid:
                    continue
                eff = effect_of(issue["type"], c["account"])
                d = claim_delta(c, eff or "", m, base, target)
                if d is None:
                    unknown.append(c["claim_id"])
                    continue
                if not d:
                    continue
                used.append(c["claim_id"])
                if None in (in_window(c, base), in_window(c, target)):
                    split.append(c["claim_id"])  # 분기 배분이 추정인 항목
                sure = c["amount_certainty"] in CONFIRMED
                if d > 0 or (sure and c["attribution_certainty"] == "direct"):
                    low += d  # 상쇄 항목은 불확실해도 하한에서 뺀다
                if d < 0 or sure:
                    high += d
                    high_nonop += d if eff == "non_operating" else 0.0
            td = issue.get("top_down", {}).get(f"{base}..{target}")
            method = "bottom_up"
            if td:
                alt = td["operating_change_krw_m"] * (1 - metrics.TAX_RATE) + high_nonop
                if alt < high:
                    high, method = alt, "top_down"
            pp = lambda x: x / den * 100
            share = lambda x: max(0.0, pp(x) / change * 100) if change < 0 else None
            rows.append({"issue_id": iid, "title": issue["title"], "low_pp": pp(low), "high_pp": pp(high),
                         "low_share_pct": share(low), "high_share_pct": share(high), "high_method": method,
                         "claims_used": used, "claims_unknown": unknown, "claims_allocated": split})
        explained = lambda k: sum(r[k] for r in rows) + denom_effect
        res = sorted((change - explained("low_pp"), change - explained("high_pp")))
        out["metrics"][m] = {"base": b["value"], "target": t["value"], "change": change, "denominator_effect_pp": denom_effect,
                             "issues": rows, "residual_pp": res,
                             # 어느 가정에서도 20%를 넘게 못 설명할 때만 경고
                             "unexplained": res[0] * res[1] > 0 and min(map(abs, res)) > 0.2 * abs(change)}
    return out
