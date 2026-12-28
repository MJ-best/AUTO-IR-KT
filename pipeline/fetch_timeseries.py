"""DART 분기 시계열 수집: 앱용 최근 7개 분기 + 전체 이력 원장(연결·별도, 접수번호별).

실행: python3 -m pipeline.fetch_timeseries --latest 2026Q3 --quarters 12 [--refresh]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.adapters.dart import DartClient, load_env
from pipeline.extractors.dart_parser import find_by_account_id, parse_int
from pipeline.metrics import shift


REPRT = {"Q1": "11013", "Q2": "11012", "Q3": "11014", "FY": "11011"}
APP_QUARTERS = 7  # 앱 화면(L1_timeseries)에 붙이는 분기 수. 전체 이력은 pipeline/data/ledger/에 둔다


def period_specs(latest: str, quarters: int = 12) -> List[Tuple[str, str, str]]:
    """latest까지 quarters개 분기를 만드는 데 필요한 보고서. 4분기는 연간 - 3분기 누적으로 구한다."""
    labels: List[str] = []
    for i in range(quarters - 1, -1, -1):
        p = shift(latest, -i)
        # 4분기에는 3분기 누적이, 분기 현금흐름에는 직전 누적이 필요하다
        need = [f"{p[:4]}Q3", f"{p[:4]}FY"] if p.endswith("Q4") else ([shift(p, -1)] if p[-1] != "1" else []) + [p]
        labels += [x for x in need if x not in labels]
    return [(x, x[:4], REPRT[x[4:]]) for x in labels]


def _extract_period_metrics(rows: List[Dict[str, Any]], is_annual: bool = False) -> Dict[str, Optional[int]]:
    def find_exact_or_sub(sj_divs: List[str], keywords: List[str], field: str, exact_only: bool = False) -> Optional[int]:
        for kw in keywords:
            for r in rows:
                if r.get("sj_div") in sj_divs and r.get("account_nm", "").strip() == kw:
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        if exact_only:
            return None
        for r in rows:
            if r.get("sj_div") in sj_divs:
                nm = r.get("account_nm", "")
                if any(kw in nm for kw in keywords):
                    amt = parse_int(r.get(field, ""))
                    if amt is not None:
                        return amt
        return None

    def sum_debt() -> int:
        tot = 0
        for r in rows:
            if r.get("sj_div") == "BS":
                nm = r.get("account_nm", "")
                if any(k in nm for k in ("차입금", "사채")) and not any(ex in nm for ex in ("이자", "자산", "전환권")):
                    amt = parse_int(r.get("thstrm_amount", ""))
                    if amt is not None:
                        tot += amt
        return tot

    rev_q = find_exact_or_sub(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_amount")
    rev_ytd = rev_q if is_annual else find_exact_or_sub(["IS", "CIS"], ["영업수익", "매출액"], "thstrm_add_amount") or rev_q
    op_q = find_exact_or_sub(["IS", "CIS"], ["영업이익"], "thstrm_amount")
    op_ytd = op_q if is_annual else find_exact_or_sub(["IS", "CIS"], ["영업이익"], "thstrm_add_amount") or op_q
    is_div = ["IS", "CIS"]
    ni_names = ["당기순이익", "분기순이익", "반기순이익", "당기순이익(손실)", "분기순이익(손실)", "반기순이익(손실)"]

    def net_income(field: str) -> Optional[int]:
        amt = find_by_account_id(rows, is_div, "ifrs-full_ProfitLoss", field)
        return amt if amt is not None else find_exact_or_sub(is_div, ni_names, field, exact_only=True)

    ni_q = net_income("thstrm_amount")
    ni_ytd = ni_q if is_annual else net_income("thstrm_add_amount")
    if ni_ytd is None:
        ni_ytd = ni_q

    assets = find_exact_or_sub(["BS"], ["자산총계"], "thstrm_amount", exact_only=True)
    equity = find_exact_or_sub(["BS"], ["자본총계"], "thstrm_amount", exact_only=True)
    debt = sum_debt()
    ocf_ytd = find_exact_or_sub(["CF"], ["영업활동으로 인한 현금흐름", "영업활동현금흐름"], "thstrm_amount")

    to_m = lambda x: round(x / 1_000_000) if x is not None else None
    return {
        "rev_q": to_m(rev_q),
        "rev_ytd": to_m(rev_ytd),
        "op_q": to_m(op_q),
        "op_ytd": to_m(op_ytd),
        "ni_q": to_m(ni_q),
        "ni_ytd": to_m(ni_ytd),
        "assets": to_m(assets),
        "equity": to_m(equity),
        "debt": to_m(debt),
        "ocf_ytd": to_m(ocf_ytd),
    }


def known_corp_code(stock_code: str) -> Optional[str]:
    """이미 수집한 회사는 전 상장사 목록(수 MB)을 다시 받지 않는다."""
    for f in sorted((ROOT / "pipeline/data").glob(f"{stock_code}_*_e2e_enriched.json")):
        code = json.loads(f.read_text(encoding="utf-8")).get("company", {}).get("corp_code")
        if code:
            return code
    return None


def fetch_reports(client: DartClient, stock_code: str, specs: List[Tuple[str, str, str]], fs_div: str = "CFS", refresh: bool = False) -> Dict[str, Dict[str, Any]]:
    corp_code = known_corp_code(stock_code) or client.get_corp_code(stock_code)["corp_code"]
    raw_dir = ROOT / "pipeline/data/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    fetched: Dict[str, Dict[str, Any]] = {}
    for label, year, reprt_code in specs:
        cache_f = raw_dir / f"{stock_code}_{fs_div.lower()}_{label}.json"
        if cache_f.exists() and not refresh:
            rows = json.loads(cache_f.read_text(encoding="utf-8"))
        else:
            rows = client.get_financial_statements(corp_code, year, reprt_code, fs_div=fs_div)
            if rows:  # 아직 나오지 않은 보고서의 빈 응답은 캐시하지 않는다
                cache_f.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        if rows:
            fetched[label] = {**_extract_period_metrics(rows, is_annual=label.endswith("FY")), "rcept_no": rows[0].get("rcept_no")}
    return fetched


def build_series(fetched: Dict[str, Dict[str, Any]], latest: str, quarters: int) -> List[Dict[str, Any]]:
    diff = lambda a, b, k: a[k] - b[k] if a and b and a[k] is not None and b[k] is not None else None
    series: List[Dict[str, Any]] = []
    for i in range(quarters - 1, -1, -1):
        q = shift(latest, -i)
        year = q[:4]
        prev = fetched.get(shift(q, -1))
        if q.endswith("Q4"):
            cur = fetched.get(f"{year}FY")
            if not cur or not prev:
                continue
            rev, op, ni = (diff(cur, prev, k) for k in ("rev_ytd", "op_ytd", "ni_ytd"))
        else:
            cur = fetched.get(q)
            if not cur:
                continue
            rev, op, ni = cur["rev_q"], cur["op_q"], cur["ni_q"]
        # 현금흐름표는 누적만 공시한다. 직전 누적이 없으면 누적값을 분기값으로 쓰지 않는다
        ocf = cur["ocf_ytd"] if q.endswith("Q1") else diff(cur, prev, "ocf_ytd")
        series.append(
            {
                "period": q,
                "revenue": rev,
                "operating_income": op,
                "operating_margin_pct": round(op / rev * 100, 2) if op is not None and rev else None,
                "net_income": ni,
                "operating_cf": ocf,
                "total_assets": cur["assets"],
                "total_equity": cur["equity"],
                "total_debt": cur["debt"],
                "rcept_no": cur["rcept_no"],
            }
        )
    return series


def merge_history(old: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """정정 공시로 접수번호나 값이 바뀌면 옛 행을 남기고 새 행을 더한다."""
    return sorted(old + [r for r in new if r not in old], key=lambda r: (r["period"], r.get("rcept_no") or ""))


def main() -> None:
    ap = argparse.ArgumentParser(description="DART 분기 시계열 수집")
    ap.add_argument("--stocks", nargs="+", default=["030200", "017670", "032640"])
    ap.add_argument("--latest", default="2026Q3")
    ap.add_argument("--quarters", type=int, default=12)
    ap.add_argument("--refresh", action="store_true", help="캐시를 무시하고 다시 받아 정정 공시를 반영")
    args = ap.parse_args()

    load_env(ROOT / ".env")
    client = DartClient(cache_dir=ROOT / "pipeline/data/cache")
    specs = period_specs(args.latest, args.quarters)
    ledger_dir = ROOT / "pipeline/data/ledger"
    ledger_dir.mkdir(parents=True, exist_ok=True)

    for sc in args.stocks:
        for fs_div in ("CFS", "OFS"):
            ts = build_series(fetch_reports(client, sc, specs, fs_div, args.refresh), args.latest, args.quarters)
            hist = ledger_dir / f"{sc}_{fs_div}.json"
            old = json.loads(hist.read_text(encoding="utf-8")) if hist.exists() else []
            hist.write_text(json.dumps(merge_history(old, ts), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            empty = [f"{r['period']}.{k}" for r in ts for k in ("revenue", "operating_income", "net_income", "total_equity") if r[k] is None]
            print(f"[{sc} {fs_div}] {len(ts)}개 분기, 빈 값 {len(empty)}개 {empty or ''}")
            if fs_div == "CFS" and ts:
                target = ROOT / f"pipeline/data/{sc}_{args.latest}_e2e_enriched.json"
                doc = json.loads(target.read_text(encoding="utf-8"))
                doc["L1_timeseries"] = [{k: v for k, v in r.items() if k != "rcept_no"} for r in ts[-APP_QUARTERS:]]
                target.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
