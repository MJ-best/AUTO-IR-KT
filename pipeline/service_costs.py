"""통신 3사가 계열사에 준 용역비를 역할별로 나눠 웹앱 자료를 만든다. 실행: python3 -m pipeline.service_costs

입력: pipeline/data/service_costs/raw.json (공시에서 옮긴 값, 백만원). 결과: web/data/service_costs.json (억원).
인건비는 공시되지 않아, 계열사의 매출 대비 인건비 비율을 통신사가 준 금액에 곱해 추정한다.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "pipeline" / "data" / "service_costs" / "raw.json"
OUT = ROOT / "web" / "data" / "service_costs.json"
ROLES = {
    "call": ("고객센터", "상담 인력 운영비"),
    "field": ("개통·AS 출동", "인터넷·TV 설치와 고장 수리 출동"),
    "sales": ("유통 자회사", "직영 매장 운영과 판매 수수료"),
    "net": ("망 운용·공사", "기지국·선로 유지보수"),
    "it": ("IT·데이터센터", "전산 개발·운영, 클라우드"),
    "other": ("기타 계열사", "보안·건물·콘텐츠·광고 등"),
}
PERIODS = ("2024", "2025", "2025Q3", "2026Q3")


def eok(v: float) -> int:
    return round(v / 100)


def pct(a: float, b: float) -> float:
    return round(a / b * 100, 1)


def labor(a: Dict[str, Any], year: str) -> float | None:
    """준 돈 가운데 인건비 추정액(백만원). 비율은 2025년 감사보고서 기준."""
    lab, amount = a.get("labor"), a.get(year)
    if not lab or amount is None:
        return None
    return min(lab["payroll"], amount) if lab.get("direct") else amount * lab["payroll"] / lab["revenue"]


def company(c: Dict[str, Any]) -> Dict[str, Any]:
    # 단말기를 본사가 사서 파는 정도가 회사마다 달라, 비중은 상품 매입을 뺀 영업비용으로 잰다
    opex = {y: v - c.get("goods", {}).get(y, 0) for y, v in c["opex"].items()}
    total = {p: c["related_total"][p] - c["excluded"][p] for p in PERIODS}
    # 연간은 전 역할, 2026년은 회사 본인이 준 금액만 있다(SK브로드밴드 분기 자료는 없음)
    roles = []
    for key, (name, what) in ROLES.items():
        rows = [a for a in c["affiliates"] if a["role"] == key]
        if key == "other":
            amount = {p: total[p] - sum(a.get(p) or 0 for a in c["affiliates"]) for p in PERIODS}
        else:
            amount = {p: sum(a.get(p) or 0 for a in rows) for p in PERIODS}
        known = [a for a in rows if labor(a, "2025") is not None]
        est, base = sum(labor(a, "2025") for a in known), sum(a["2025"] for a in known)
        roles.append({
            "key": key, "name": name, "what": what, **{p: eok(v) for p, v in amount.items()},
            "opex_pct": pct(amount["2025"], opex["2025"]), "opex_pct_2024": pct(amount["2024"], opex["2024"]),
            "labor": eok(est) if known else None, "labor_pct": pct(est, base) if known else None, "labor_base": eok(base),
        })
    out = {
        "name": c["name"], "label": c["label"], "goods": {y: eok(v) for y, v in c.get("goods", {}).items()}, "total": {p: eok(v) for p, v in total.items()},
        "opex": {y: eok(v) for y, v in opex.items()}, "opex_pct": pct(total["2025"], opex["2025"]), "opex_pct_2024": pct(total["2024"], opex["2024"]),
        "payroll": {y: eok(v) for y, v in c["payroll"].items()}, "payroll_one_off": {y: eok(v) for y, v in c.get("payroll_one_off", {}).items()},
        "roles": roles,
        "affiliates": [{
            "name": a["name"], "role": a["role"], **{p: eok(a[p]) if a.get(p) is not None else None for p in PERIODS},
            "labor": eok(labor(a, "2025")) if a.get("labor") else None, "labor_pct": pct(labor(a, "2025"), a["2025"]) if a.get("labor") else None,
            "labor_items": a.get("labor", {}).get("items", ""), "capped": bool(a.get("labor", {}).get("direct")),
            "asset": eok(a["asset_2025"]) if a.get("asset_2025") else None, "note": a.get("note", ""), "rcept_no": a.get("labor", {}).get("rcept_no", ""),
        } for a in c["affiliates"]],
        "commission": {y: eok(v) for y, v in c["commission"].items()}, "commission_pct": pct(c["commission"]["2025"], opex["2025"]), "commission_note": c["commission_note"],
        "field_per_line": {y: round(sum(a[y] or 0 for a in c["affiliates"] if a["role"] == "field") / c["broadband"][y], 1) for y in ("2024", "2025")},
        "field_core_per_line": {y: round(v / c["broadband"][y], 1) for y, v in c.get("field_core", {}).items()}, "field_core_label": c.get("field_core_label", ""),
        "filings": c["filings"],
    }
    if c.get("outsourcing"):
        out["outsourcing"] = {y: eok(v) for y, v in c["outsourcing"].items()}
    return out


def build() -> Dict[str, Any]:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    return {"unit": "억원", "basis": raw["basis"], "companies": {s: company(c) for s, c in raw["companies"].items()}}


if __name__ == "__main__":
    d = build()
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for c in d["companies"].values():
        print(c["label"], c["total"], f"영업비용의 {c['opex_pct']}%", "유치수수료", c["commission"], c["commission_pct"], "회선당(천원)", c["field_per_line"], c["field_core_per_line"], "인건비", c["payroll"])
        for r in c["roles"]:
            print("  ", r["name"], r["2024"], r["2025"], f"{r['opex_pct']}%", "인건비", r["labor"], r["labor_pct"], "|", r["2025Q3"], r["2026Q3"])
