"""통신 3사 ROE/ROI와 보안사고 비용의 관계 검증. 단위: 십억원. 실행: python3 analysis/telco_security.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = 1 - 0.264  # 가정: 지방세 포함 법인세율, 과징금은 손금불산입
CODE = {"SKT": "017670", "KT": "030200", "LGU+": "032640"}
OI24 = {"SKT": [498.5, 537.5, 533.3, 254.1], "KT": [506.5, 494.0, 464.1, -655.1], "LGU+": [220.9, 254.0, 246.0, 142.2]}
# DART 정기보고서(분기, 연간 - 9개월 누적)로 확인한 값
NI24 = {"SKT": [361.9, 350.2, 280.2, 394.8], "KT": [393.0, 410.5, 383.2, -769.6], "LGU+": [130.4, 164.6, 134.9, -115.3]}
# 저장소 시계열에서 비어 있던 순이익: 이후 DART로 확인해 일치함
FILL = {"SKT": {"2025Q3": -166.7, "2025Q4": 97.0, "2026Q1": 316.4},
        "KT": {"2025Q2": 733.282, "2026Q2": 480.536}, "LGU+": {"2025Q2": 217.1, "2026Q2": 217.7}}
YTD26 = {"SKT": 1194.153, "KT": 1236.122, "LGU+": 576.815}
P = [f"{y}Q{q}" for y in (2024, 2025, 2026) for q in (1, 2, 3, 4)][:11]
r2 = lambda x: round(x, 2)
R, trend = {}, []
for c, code in CODE.items():
    ts = {r["period"]: r for r in json.loads((HERE.parent / f"pipeline/data/{code}_2026Q3_e2e_enriched.json").read_text())["L1_timeseries"]}
    oi = OI24[c] + [ts[p]["operating_income"] / 1e3 for p in P[4:]]
    ni = NI24[c] + [FILL[c][p] if p in FILL[c] else ts[p]["net_income"] / 1e3 for p in P[4:]]
    assert abs(sum(ni[8:]) - YTD26[c]) < 0.3, (c, sum(ni[8:]))
    R[c] = {}
    for i in range(4, 11):
        p = P[i]; e = ts[p]["total_equity"] / 1e3; k = e + ts[p]["total_debt"] / 1e3
        n, o = sum(ni[i-3:i+1]), sum(oi[i-3:i+1])
        R[c][p] = dict(roe=n / e * 100, roi=o * T / k * 100, e=e, k=k)
        trend.append(dict(company=c, period=f"{p[2:4]}.{p[-1]}Q", roe=r2(n / e * 100), roi=r2(o * T / k * 100),
                          net_income_eok=round(ni[i] * 10), operating_income_eok=round(oi[i] * 10)))
for t in trend: print(t)

# 확인된 보안 비용. op=영업이익 영향(세전), fine=과징금(영업외)
SEC = {("SKT", "2025Q4"): (454.143 + 211.998, 134.8), ("KT", "2025Q4"): (199.448, 0.0), ("LGU+", "2025Q4"): (0, 0),
       ("SKT", "2026Q3"): (0, 0), ("KT", "2026Q3"): (199.448 + 32.1 + 66.8 - 50.501, 53.979), ("LGU+", "2026Q3"): (0, 0)}
drag = []
for (c, p), (op, fine) in SEC.items():
    v = R[c][p]
    d, di = (op * T + fine) / v["e"] * 100, op * T / v["k"] * 100
    drag.append(dict(key=f"{c} {'2025년' if p=='2025Q4' else '26.3Q'}", company=c, period="2025년 연간" if p == "2025Q4" else "2026년 3분기까지 1년",
                     roe=r2(v["roe"]), roe_drag=r2(d), roe_ex=r2(v["roe"] + d), roi=r2(v["roi"]), roi_drag=r2(di), roi_ex=r2(v["roi"] + di),
                     # SKT 보상은 2025년 4분기에도 이어졌지만 분기별 금액이 없어 0이 아니라 미확인으로 표시
                     note={("SKT", "2026Q3"): "25.4Q 보상분 금액 미확인", ("LGU+", "2025Q4"): "확인된 비용 없음", ("LGU+", "2026Q3"): "유심 교체비 미확인"}.get((c, p), "")))
    print(drag[-1])
D = {(x["company"], x["period"][:5]): x for x in drag}

def change(c, a, b, m): return R[c][b][m] - R[c][a][m]
s, k, l = (("SKT", "2025Q1", "2025Q4"), ("KT", "2025Q4", "2026Q3"), ("LGU+", "2025Q1", "2026Q3"))
sd = D[("SKT", "2025년")]
share = lambda d, x: round(-d / x * 100)
sr, si = share(sd["roe_drag"], change(*s, "roe")), share(sd["roi_drag"], change(*s, "roi"))
verdict = [
    dict(company="SKT", window="25.1Q → 25.4Q", roe_change=r2(change(*s, "roe")), roi_change=r2(change(*s, "roi")), roe_share=f"약 {sr}%", roi_share=f"약 {si}%", verdict="강함", why="사고 직후 하락, 보상 종료 뒤 회복"),
    dict(company="KT", window="25.4Q → 26.3Q", roe_change=r2(change(*k, "roe")), roi_change=r2(change(*k, "roi")), roe_share="3~35%", roi_share="0~30%", verdict="부분적", why="부동산 분양이익 소멸이 더 큰 원인"),
    dict(company="LGU+", window="25.1Q → 26.3Q", roe_change=r2(change(*l, "roe")), roi_change=r2(change(*l, "roi")), roe_share="확인 안 됨", roi_share="확인 안 됨", verdict="드러나지 않음", why="ROE·ROI 상승, 과징금 없음")]
for v in verdict: print(v)
lo, hi = 32 * T / R["LGU+"]["2026Q3"]["e"] * 100, 105.5 * T / R["LGU+"]["2026Q3"]["e"] * 100
facts = dict(skt_share=sr, skt_roi_share=si, skt_a=r2(R["SKT"]["2025Q1"]["roe"]), skt_low=r2(min(v["roe"] for v in R["SKT"].values())),
             skt_now=r2(R["SKT"]["2026Q3"]["roe"]), skt_ex=sd["roe_ex"], lgu_a=r2(R["LGU+"]["2025Q1"]["roe"]), lgu_b=r2(R["LGU+"]["2026Q3"]["roe"]),
             lgu_lo=r2(lo), lgu_hi=r2(hi), lgu_hv=r2(164.591 * T / R["LGU+"]["2026Q3"]["e"] * 100), skt_total=round((454.143 + 211.998 + 134.8) * 10), kt_total=round((199.448 + 98.9 + 53.979 - 50.501) * 10))
print(facts)
items = [dict(id=str(n), company=c, item=i, amount=a, status=st, source=so, url=u) for n, (c, i, a, st, so, u) in enumerate([
    ("SKT", "요금 감면·위약금 면제로 줄어든 무선매출(2025년)", -4541, "공시", "SKT 사업보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000532"),
    ("SKT", "유심 교체 등 대응 비용(2025년)", -2120, "공시", "SKT 사업보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000532"),
    ("SKT", "개인정보위 과징금(2025년 3분기)", -1348, "공시, 소송 중", "SKT 사업보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000532"),
    ("KT", "유심 교체·고객 보답 비용(2025년 4분기)", -1994, "공시, 용도는 회사 발표", "KT 사업보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001553"),
    ("KT", "무선 매출 감소(2026년 2·3분기)", -989, "해킹 때문인지는 추정", "KT 3Q26 실적자료", "https://corp.kt.com/attach/record/2026/3Q26_KT_ER_PT_KOR_FIN.pdf"),
    ("KT", "개인정보위 과징금(2026년 2분기)", -540, "공시", "KT 반기보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260814003463"),
    ("KT", "충당부채 환입(2026년 1~3분기)", 505, "공시, 해킹 관련인지는 추정", "KT 3분기보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261116001593"),
    ("LGU+", "과징금(2026년 7월 심의)", 0, "대상에서 제외, 수사 의뢰", "한국경제", "https://www.hankyung.com/article/202607305101g")])]
out = HERE / "out3"; out.mkdir(exist_ok=True)
META = [{"label": "telco_security.py", "type": "code", "lang": "python", "value": Path(__file__).read_text()}]
for n, rows in dict(trend=trend, drag=drag, verdict=verdict, facts=[facts], items=items).items():
    (out / f"{n}.json").write_text(json.dumps({"rows": rows, "meta": META}, ensure_ascii=False))
