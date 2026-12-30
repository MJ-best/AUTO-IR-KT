"""Gemini LLM insight & clustering enricher (zero external deps via REST API)."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List


GEMINI_MODEL = "gemini-2.5-flash"


def build_numeric_brief(e2e_doc: Dict[str, Any]) -> Dict[str, Any]:
    """AI 없이 공시 숫자만으로 쓰는 요약. 부문은 전년 같은 분기 대비 영업이익 증감액으로 고른다."""
    eok = lambda m: f"{m / 100:,.0f}억원"
    inc = e2e_doc["L1_financials"]["income_statement"]
    segs = [s for s in e2e_doc["L2_segments"]["segments"] if s.get("operating_income_3m_prior") is not None]
    change = lambda s: s["operating_income_3m"] - s["operating_income_3m_prior"]
    orders = e2e_doc["L4_order_projects"]

    lines = [
        f"3분기 연결 매출 {eok(inc['revenue_3m'])}, 영업이익 {eok(inc['operating_income_3m'])}(영업이익률 {inc['operating_margin_3m_pct']}%). "
        f"1~3분기 누적 매출 {eok(inc['revenue_ytd'])}, 영업이익 {eok(inc['operating_income_ytd'])}."
    ]
    for s in sorted(segs, key=change, reverse=True):
        note = f", {s['operating_income_3m_yoy_label']}" if s.get("operating_income_3m_yoy_label") else ""
        lines.append(
            f"{s['name']}: 3분기 매출 {eok(s['revenue_3m'])}(전년 동기 대비 {s['revenue_3m_yoy_pct']:+.1f}%), "
            f"영업이익 {eok(s['operating_income_3m'])}(전년 동기 {eok(s['operating_income_3m_prior'])}{note})."
        )
    backlog = sum(o.get("backlog_krw_m") or 0 for o in orders)
    if backlog:
        lines.append(f"공시된 주요 수주 {len(orders)}건의 남은 수주잔고 합계 {eok(backlog)}.")
    return {"mode": "공시 숫자 자동 요약", "executive_brief": lines, "segment_drivers": [], "strategic_themes": []}


def enrich_with_gemini(e2e_doc: Dict[str, Any], api_key: str | None = None) -> Dict[str, Any]:
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key or key == "your_gemini_api_key_here":
        return build_numeric_brief(e2e_doc)

    # Pre-format amounts in 억원 (100M KRW) in Python so LLM never does unit-conversion math
    to_eok = lambda m: round(m / 100, 1) if m is not None else None
    inc = e2e_doc["L1_financials"]["income_statement"]

    compact_context = {
        "company": e2e_doc["company"],
        "period": e2e_doc["period"],
        "unit_note": "모든 *_eok 필드는 이미 '억원' 단위로 변환 완료된 정확한 숫자입니다. 절대 단위를 다시 나누거나 곱하지 말고 그대로 인용하세요.",
        "L1_income_statement_eok": {
            "revenue_3m_eok": to_eok(inc["revenue_3m"]),
            "revenue_ytd_eok": to_eok(inc["revenue_ytd"]),
            "operating_cost_3m_eok": to_eok(inc["operating_cost_3m"]),
            "operating_income_3m_eok": to_eok(inc["operating_income_3m"]),
            "operating_income_ytd_eok": to_eok(inc["operating_income_ytd"]),
            "operating_margin_3m_pct": inc["operating_margin_3m_pct"],
            "operating_margin_ytd_pct": inc["operating_margin_ytd_pct"],
        },
        "L2_segments_eok": [
            {
                "name": s.get("name"),
                "revenue_3m_eok": to_eok(s.get("revenue_3m")),
                "revenue_3m_yoy_pct": s.get("revenue_3m_yoy_pct"),
                "operating_income_3m_eok": to_eok(s.get("operating_income_3m")),
                "operating_income_3m_yoy_pct": s.get("operating_income_3m_yoy_pct"),
                "operating_margin_3m_pct": s.get("operating_margin_3m_pct"),
            }
            for s in e2e_doc["L2_segments"]["segments"]
        ],
        "L25_subsidiaries_eok": [
            {
                "entity": s["entity"],
                "parent_segment": s["parent_segment"],
                "rev_2026_ytd_eok": to_eok(s["revenue_2026_ytd"]),
                "rev_2025_fy_eok": to_eok(s["revenue_2025_fy"]),
                "ytd_vs_prev_fy_pct": s["ytd_vs_prev_fy_pct"],
            }
            for s in e2e_doc["L25_subsidiaries"]
        ],
        "L4_order_projects": [
            {
                "entity": o["entity"],
                "parent_segment": o["parent_segment"],
                "title": o["title"],
                "total_contract_eok": to_eok(o.get("total_contract_krw_m")),
                "backlog_eok": to_eok(o.get("backlog_krw_m")),
                "progress_pct": o.get("progress_pct"),
            }
            for o in e2e_doc["L4_order_projects"]
        ],
        "L4_rd_all_titles": [
            {"id": p["project_id"], "seg": p["mapped_segment"], "title": p["title"]}
            for p in e2e_doc["L4_rd_projects"]
        ],
    }

    prompt = (
        "당신은 한국 상장사 전문 바이사이드(Buy-side) 애널리스트입니다. "
        "아래 DART 공식 데이터를 바탕으로 투자자용 E2E 인사이트 JSON을 생성하세요. "
        "반드시 제공된 숫자와 프로젝트명만 인용하고, 추측하지 마세요.\n"
        "- executive_brief: 전사 실적, 핵심 성장 부문, 수익성 점검 부문, 미래 성장동력(AI/AX 등)을 포함한 4줄 핵심 요약 (억원 단위 병기).\n"
        "- segment_drivers: L2_segments에 있는 모든 사업부문(5개 전부)을 빠짐없이 포함하고, 각 부문별 연결된 자회사/수주/R&D 프로젝트를 linked_evidence에 매핑.\n"
        "- strategic_themes: L4_order_projects와 L4_rd_all_titles(143건)를 종합해 4~5개 핵심 전략 테마(예: AI/AX·클라우드, 차세대 네트워크/위성, 미디어/콘텐츠, 부동산 개발 등)로 클러스터링.\n\n"
        "출력 JSON 스키마:\n"
        "{\n"
        '  "executive_brief": ["핵심 요약 1", "핵심 요약 2", "핵심 요약 3", "핵심 요약 4"],\n'
        '  "segment_drivers": [{"segment": "부문명", "signal": "positive|neutral|caution", "headline": "변동 핵심 요약", "linked_evidence": ["연결된 자회사/수주/프로젝트명"]}],\n'
        '  "strategic_themes": [{"theme": "전략 테마명", "financial_impact": "revenue_driver|cost_efficiency|capex", "project_count_estimate": 10, "summary": "투자자 관점 1줄 의미", "key_projects": ["프로젝트명"]}]\n'
        "}\n\n"
        f"데이터:\n{json.dumps(compact_context, ensure_ascii=False)}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        parsed["mode"] = f"gemini_llm ({GEMINI_MODEL})"
        return parsed
    except (urllib.error.URLError, KeyError, json.JSONDecodeError) as e:
        fb = build_numeric_brief(e2e_doc)
        fb["llm_error"] = str(e)
        return fb


def extract_l2_segments_with_gemini(section_text: str, l1_inc: Dict[str, Any], api_key: str | None = None) -> List[Dict[str, Any]]:
    """Hybrid fallback: parse arbitrary company's Note on Segment Reporting into standard L2 schema via Gemini."""
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key or key == "your_gemini_api_key_here" or not section_text.strip():
        return []

    prompt = (
        "아래는 한국 상장사 분기/사업보고서의 '부문별 보고(부문정보)' 주석 원문입니다.\n"
        "당기(최신 분기 3개월 및 누적) 영업부문별 매출액(영업수익)과 영업이익을 **백만원 단위 정수**로 추출하세요.\n"
        "보고서에 3개월 구분 없이 누적(YTD) 금액만 있으면 revenue_3m/operating_income_3m은 null로 두세요. 누적 금액이나 0을 대신 넣지 마세요.\n"
        "단위가 '천원'이면 1,000으로 나누어 백만원 단위 정수로 변환하고, '백만원'이면 그대로 사용하세요.\n"
        "합계/조정/제거 행은 제외하고 실제 영업부문만 배열로 반환하세요.\n"
        f"(참고용 당기 연결 매출 3Q={l1_inc.get('revenue_3m')}백만원 / 누적={l1_inc.get('revenue_ytd')}백만원, 영업이익 3Q={l1_inc.get('operating_income_3m')}백만원 / 누적={l1_inc.get('operating_income_ytd')}백만원)\n\n"
        "출력 JSON 스키마:\n"
        '{"segments": [{"segment_id": "id", "name": "부문명", "description": "주요사업", '
        '"revenue_3m": 0, "revenue_ytd": 0, "operating_income_3m": 0, "operating_income_ytd": 0}]}\n\n'
        f"원문:\n{section_text[:36000]}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        segs = json.loads(text).get("segments", [])
        for s in segs:
            rev = s.get("revenue_3m")
            op = s.get("operating_income_3m")
            s["operating_margin_3m_pct"] = round((op / rev) * 100, 2) if (rev and op is not None) else None
            s["extraction_mode"] = "gemini_fallback"
        return segs
    except Exception:
        return []
