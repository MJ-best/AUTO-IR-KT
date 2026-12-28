"""L1 재무 원장: 공시 시계열 + 출처가 있는 보충값. 같은 항목의 다른 값은 버리지 않고 이력으로 남긴다."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA = Path(__file__).resolve().parent / "data"
FLOWS = ("net_income", "operating_income", "revenue")
METRICS = FLOWS + ("total_equity", "total_debt")


class Ledger:
    def __init__(self, stock_code: str) -> None:
        self.stock_code = stock_code
        self.entries: List[Dict[str, Any]] = []
        self.checks: List[Dict[str, Any]] = []

    def add(self, period: str, metric: str, value: Optional[float], source: Dict[str, Any], preferred: bool = True) -> None:
        if metric not in METRICS:
            raise ValueError(f"unknown metric: {metric}")
        if value is not None:
            self.entries.append({"period": period, "metric": metric, "value": value, "source": source, "preferred": preferred})

    def candidates(self, period: str, metric: str) -> List[Dict[str, Any]]:
        return [e for e in self.entries if e["period"] == period and e["metric"] == metric]

    def entry(self, period: str, metric: str) -> Optional[Dict[str, Any]]:
        """공시(접수일이 가장 늦은 것) > 보충값(preferred)."""
        rank = lambda e: (e["source"]["type"] == "filing", e["preferred"], e["source"].get("published_at") or "")
        return max(self.candidates(period, metric), key=rank, default=None)

    def series(self) -> Dict[str, Dict[str, float]]:
        keys = {(e["metric"], e["period"]) for e in self.entries}
        out: Dict[str, Dict[str, float]] = {m: {} for m in METRICS}
        for m, p in sorted(keys):
            out[m][p] = self.entry(p, m)["value"]  # type: ignore[index]
        return out

    def conflicts(self, tolerance: float = 0.005) -> List[Dict[str, Any]]:
        out = []
        for m, p in sorted({(e["metric"], e["period"]) for e in self.entries}):
            vals = sorted({e["value"] for e in self.candidates(p, m)})
            if vals[-1] - vals[0] > tolerance * max(abs(v) for v in vals):
                out.append({"period": p, "metric": m, "values": vals, "used": self.entry(p, m)["value"]})  # type: ignore[index]
        return out

    def run_checks(self) -> List[Dict[str, Any]]:
        """분기 합 = 공시 누적/연간."""
        s, out = self.series(), []
        for c in self.checks:
            vals = [s[c["metric"]].get(p) for p in c["periods"]]
            total = None if any(v is None for v in vals) else sum(vals)  # type: ignore[arg-type]
            out.append({**c, "actual": total, "ok": total is not None and abs(total - c["expected"]) <= c["tolerance"]})
        return out


def load(stock_code: str, period: str = "2026Q3") -> Ledger:
    led = Ledger(stock_code)
    doc = json.loads((DATA / f"{stock_code}_{period}_e2e_enriched.json").read_text(encoding="utf-8"))
    src = {"type": "filing", "title": "DART 연결재무제표", "url": None}
    for row in doc["L1_timeseries"]:
        for m in METRICS:
            led.add(row["period"], m, row.get(m), src)

    hist = DATA / "ledger" / f"{stock_code}_CFS.json"
    if hist.exists():  # fetch_timeseries가 만든 접수번호별 이력
        for row in json.loads(hist.read_text(encoding="utf-8")):
            rn = row.get("rcept_no") or ""
            for m in METRICS:
                led.add(row["period"], m, row.get(m), {**src, "rcept_no": rn, "published_at": rn[:8]})

    sup_path = DATA / "supplements" / f"{stock_code}.json"
    if sup_path.exists():
        sup = json.loads(sup_path.read_text(encoding="utf-8"))
        for e in sup["entries"]:
            led.add(e["period"], e["metric"], e["value_krw_m"], e["source"], e.get("preferred", True))
        led.checks += sup.get("checks", [])

    inc, year, q = doc["L1_financials"]["income_statement"], period[:4], int(period[5])
    for m in FLOWS:
        if inc.get(f"{m}_ytd") is not None:
            led.checks.append({"metric": m, "periods": [f"{year}Q{i}" for i in range(1, q + 1)],
                               "expected": inc[f"{m}_ytd"], "tolerance": 100, "note": "공시 누적"})
    return led
