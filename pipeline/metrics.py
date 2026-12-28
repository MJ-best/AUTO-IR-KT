"""ROE·ROI의 유일한 정의. 금액 단위: 백만원.

ROE = 최근 4개 분기 순이익 / 기말 자본총계(비지배지분 포함)
ROI = 최근 4개 분기 세후 영업이익 / (기말 자본총계 + 차입금)
"""
from __future__ import annotations

from typing import Dict, List, Mapping, Optional

TAX_RATE = 0.264  # 가정: 지방세 포함 법인세율
Flow = Mapping[str, Optional[float]]


def shift(period: str, n: int) -> str:
    """'2026Q1', -1 -> '2025Q4'"""
    i = int(period[:4]) * 4 + int(period[5]) - 1 + n
    return f"{i // 4}Q{i % 4 + 1}"


def window(period: str) -> List[str]:
    return [shift(period, i) for i in (-3, -2, -1, 0)]


def ltm(flow: Flow, period: str) -> Optional[float]:
    """4개 분기 합. 한 분기라도 비면 0으로 채우지 않고 None."""
    vals = [flow.get(p) for p in window(period)]
    return None if any(v is None for v in vals) else sum(vals)  # type: ignore[arg-type]


def compute(series: Mapping[str, Flow], period: str) -> Dict[str, Dict[str, Optional[float]]]:
    """지표별 {numerator, denominator, value(%)}."""
    ni, oi = ltm(series["net_income"], period), ltm(series["operating_income"], period)
    eq, debt = series["total_equity"].get(period), series["total_debt"].get(period)
    ic = eq + debt if eq is not None and debt is not None else None
    out = {}
    for name, num, den in (("ROE", ni, eq), ("ROI", oi * (1 - TAX_RATE) if oi is not None else None, ic)):
        ok = num is not None and den is not None and den > 0
        out[name] = {"numerator": num, "denominator": den, "value": num / den * 100 if ok else None}
    return out
