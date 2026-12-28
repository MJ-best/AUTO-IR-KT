"""사안별 재무 영향 계산. 실행: python3 -m pipeline.issues.run --stocks 017670 030200 032640"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

from pipeline import ledger, metrics
from pipeline.issues.attribute import attribute
from pipeline.issues.verify import check_claims, missing_channels, verdict

ISSUES = ledger.DATA / "issues"


def rounded(x: Any) -> Any:
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    return [rounded(v) for v in x] if isinstance(x, list) else x


def analyze(stock_code: str) -> Dict[str, Any]:
    led = ledger.load(stock_code)
    series = led.series()
    doc = json.loads((ISSUES / f"{stock_code}.json").read_text(encoding="utf-8"))
    checks, flags = led.run_checks(), check_claims(doc, series)
    blocked = any(not c["ok"] for c in checks) or any(f["level"] == "reject" for f in flags)
    issues = {i["issue_id"]: i for i in doc["issues"]}
    windows = []
    for w in doc["windows"]:
        a = attribute(series, doc, w["base"], w["target"])
        focus = issues[w["focus_issue_id"]]
        a.update(window_id=w["window_id"], focus_issue_id=focus["issue_id"],
                 verdict={m: verdict(a, m, focus, series, blocked) for m in a["metrics"]},
                 missing_channels=missing_channels(doc, focus["issue_id"]))
        windows.append(a)
    trend = [{"period": p, **{m: v["value"] for m, v in metrics.compute(series, p).items()}} for p in sorted(series["total_equity"])]
    return rounded({
        "stock_code": stock_code,
        "publish_status": "blocked" if blocked else ("needs_review" if flags else "ready"),
        "trend": trend, "windows": windows, "ledger_checks": checks, "ledger_conflicts": led.conflicts(), "claim_flags": flags,
        "assumptions": {"tax_rate": metrics.TAX_RATE, "roe": "LTM 순이익 / 기말 자본총계", "roi": "LTM 세후 영업이익 / (자본총계 + 차입금)"},
    })


def main() -> None:
    ap = argparse.ArgumentParser(description="사안 → 재무제표 영향 계산")
    ap.add_argument("--stocks", nargs="+", default=["017670", "030200", "032640"])
    for sc in ap.parse_args().stocks:
        res = analyze(sc)
        out: Path = ISSUES / f"{sc}_attribution.json"
        out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n[{sc}] 게시 상태: {res['publish_status']} (검토 {len(res['claim_flags'])}건, 원장 충돌 {len(res['ledger_conflicts'])}건)")
        for w in res["windows"]:
            for m, v in w["metrics"].items():
                if v["change"] is None:
                    print(f"  {m} {w['base']}→{w['target']}: 재무 수치 없음")
                    continue
                print(f"  {m} {w['base']}→{w['target']}: {v['base']:.2f}→{v['target']:.2f} ({v['change']:+.2f}%p) 판정={w['verdict'][m]}")
                for r in v["issues"]:
                    share = "" if r["low_share_pct"] is None else f" = 하락의 {r['low_share_pct']:.0f}~{r['high_share_pct']:.0f}%"
                    unk = f", 미확인 {len(r['claims_unknown'])}건" if r["claims_unknown"] else ""
                    print(f"    {r['title']}: {r['low_pp']:+.2f}~{r['high_pp']:+.2f}%p{share}{unk}")
                lo, hi = v["residual_pp"]
                print(f"    분모 효과 {v['denominator_effect_pp']:+.2f}, 잔차 {lo:+.2f}~{hi:+.2f}{' ← 다른 원인을 더 찾아야 함' if v['unexplained'] else ''}")


if __name__ == "__main__":
    main()
