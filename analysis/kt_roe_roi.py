"""KT ROE/ROI 하락 요인 분해. 단위: 십억원. 실행: python3 analysis/kt_roe_roi.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAX = 0.264  # 가정: 지방세 포함 법인세율

ts = json.loads((ROOT / "pipeline/data/030200_2026Q3_e2e_enriched.json").read_text())["L1_timeseries"]
OI = {"2024Q1": 506.5, "2024Q2": 494.0, "2024Q3": 464.1, "2024Q4": -655.1}
NI = {"2024Q1": 393.0, "2024Q2": 410.5, "2024Q3": 383.2}  # DART 분기보고서로 확인
NI["2024Q4"] = 417.1 - sum(NI.values())
EQ, IC = {}, {}
for r in ts:
    p = r["period"]
    OI[p] = r["operating_income"] / 1e3
    NI[p] = r["net_income"] / 1e3 if r["net_income"] else None
    EQ[p] = r["total_equity"] / 1e3
    IC[p] = EQ[p] + r["total_debt"] / 1e3
# 저장소 시계열에서 비어 있는 2분기 순이익: 반기보고서
NI["2025Q2"], NI["2026Q2"] = 733.282, 480.536

q = sorted(OI)
def ltm(d, p):
    i = q.index(p)
    return sum(d[x] for x in q[i - 3:i + 1])

trend = {p: (ltm(NI, p) / EQ[p] * 100, ltm(OI, p) * (1 - TAX) / IC[p] * 100) for p in EQ}
for p, (roe, roi) in trend.items():
    print(f"{p} OI {OI[p]:8.1f} NI {NI[p]:7.1f} LTM_NI {ltm(NI,p):7.1f} LTM_OI {ltm(OI,p):7.1f} ROE {roe:5.2f} ROI {roi:5.2f}")

a, b = "2025Q4", "2026Q3"
NCP = 600.0                       # KT 밸류업 계획(6-K) '25 NCP 이익 0.6조 (1~3Q에 전액 반영 가정)
FINE = 53.979                     # 과징금, 영업외, 손금불산입 가정
WIRELESS = 32.1 + 66.8            # 2Q 무선매출 -1.8%, 3Q 무선서비스매출 -3.9%
REVERSAL = 50.501                 # 2026년 1~3분기 기타충당부채 환입(3분기보고서)
PROV = 199.448                    # 4Q25 기타충당부채 전입(사업보고서 연간 - 3분기 누적)
SEP = 207.563  # 별도 영업이익 감소
T = 1 - TAX
# 하한은 공시된 과징금 - 환입만. 무선 매출 감소는 해킹 탓인지 추정이라 상한에만 넣는다(pipeline.issues와 같은 규칙)
base_ni = FINE - REVERSAL * T
high_ni = FINE + SEP * T
E, C = EQ[b], IC[b]

d_roe = trend[b][0] - trend[a][0]
cap = ltm(NI, a) / E * 100 - trend[a][0]
ncp = -NCP * T / E * 100
hb, hh = -base_ni / E * 100, -high_ni / E * 100
print(f"\nROE Δ {d_roe:.2f} | NCP {ncp:.2f} | hack {hb:.2f} (상한 {hh:.2f}) | 자본증가 {cap:.2f} | 기타 {d_roe-ncp-hb-cap:+.2f}")
print(f"  hack 비중 {hb/d_roe:.0%}~{hh/d_roe:.0%}, NCP {ncp/d_roe:.0%}; NCP 비과세 가정 {-NCP/E*100:.2f}")
d_roi = trend[b][1] - trend[a][1]
capi = ltm(OI, a) * T / C * 100 - trend[a][1]
n2 = -NCP * T / C * 100
h2, h2h = REVERSAL * T / C * 100, -SEP * T / C * 100
print(f"ROI Δ {d_roi:.2f} | NCP {n2:.2f} | hack {h2:.2f} (상한 {h2h:.2f}) | 투하자본 {capi:.2f} | 기타 {d_roi-n2-h2-capi:+.2f}")
print(f"  hack 비중 {h2/d_roi:.0%}~{h2h/d_roi:.0%}, NCP {n2/d_roi:.0%}")
prov = PROV * T / E * 100
low_level = prov - hb
level = low_level + WIRELESS * T / E * 100  # 무선 매출 감소까지 해킹 탓으로 볼 때
print(f"LTM ROE 수준 효과: {low_level:.2f}~{level:.2f}; 해킹 없을 때 {trend[b][0]+low_level:.2f}~{trend[b][0]+level:.2f}")
o25, o26 = (sum(OI[f'{y}Q{i}'] for i in (1, 2, 3)) for y in (2025, 2026))
print(f"9M OI {o25:.1f}->{o26:.1f}: NCP -600, 별도 {-SEP:.1f}, 그룹사 {o26-o25+600+SEP:+.1f}; 별도4Q25 {1305.0-1209.7:.1f}")

# ---- 대시보드용 데이터 (analysis/out/*.json) ----
def r2(x): return round(x, 2)
out = Path(__file__).resolve().parent / "out"
out.mkdir(exist_ok=True)
META = [{"label": "kt_roe_roi.py", "type": "code", "lang": "python", "value": Path(__file__).read_text()}]
def dump(name, rows):
    (out / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": META}, ensure_ascii=False))

lab = lambda p: f"{p[2:4]}.{p[-1]}Q"
dump("trend", [{"period": lab(p), "roe": r2(v[0]), "roi": r2(v[1]), "net_income_eok": round(NI[p] * 10),
                "operating_income_eok": round(OI[p] * 10), "ltm_net_income_eok": round(ltm(NI, p) * 10)}
               for p, v in trend.items()])

def bridge(metric, s, n, h, hmax, c, e):
    return [dict(metric=metric, step=k, kind=t, value=r2(v), max_value=r2(m)) for k, t, v, m in [
        ("2025년 말", "total", s, s), ("부동산 분양이익 소멸", "ncp", n, n), ("해킹 관련", "hack", h, hmax),
        ("자본 증가", "cap", c, c), ("그 외 순효과", "other", e - s - n - h - c, e - s - n - h - c),
        ("2026년 3분기", "total", e, e)]]
dump("bridge", bridge("ROE", trend[a][0], ncp, hb, hh, cap, trend[b][0])
     + bridge("ROI", trend[a][1], n2, h2, h2h, capi, trend[b][1]))

sep = [(400.1, 313.9), (468.7, 389.0), (340.9, 299.3)]
rows = []
for i, (n, (s5, s6)) in enumerate(zip([160.0, 390.0, 50.0], sep), 1):
    tot = OI[f"2026Q{i}"] - OI[f"2025Q{i}"]
    rows.append(dict(quarter=f"{i}분기", total=round(tot * 10), ncp=round(-n * 10),
                     separate=round((s6 - s5) * 10), group=round((tot + n - (s6 - s5)) * 10)))
dump("oi_yoy", rows)

dump("facts", [dict(
    roe_a=r2(trend[a][0]), roe_b=r2(trend[b][0]), roe_d=r2(d_roe), roi_a=r2(trend[a][1]), roi_b=r2(trend[b][1]),
    roi_d=r2(d_roi), hack_lo=round(hb / d_roe * 100), hack_hi=round(hh / d_roe * 100), ncp_share=round(ncp / d_roe * 100),
    hack_pp=r2(-hb), hack_pp_hi=r2(-hh), roi_lo=max(0, round(h2 / d_roi * 100)), roi_hi=round(h2h / d_roi * 100),
    ncp_roi_share=round(n2 / d_roi * 100), level_min=r2(low_level), level=r2(level), prov=r2(prov), clean_min=r2(trend[b][0] + low_level), clean=r2(trend[b][0] + level),
    ni_a=round(ltm(NI, a) * 10), ni_b=round(ltm(NI, b) * 10), o25=round(o25 * 10), o26=round(o26 * 10))])

dump("hack_items", [dict(item=i, timing=t, amount=x, in_change=c, basis=g, source=s, url=u) for i, t, x, c, g, s, u in [
    ("유심 교체·고객 보답 비용(충당부채)", "25.4Q", -1994, "수준만 낮춤", "공시된 충당부채 전입. 용도는 회사 발표(약 0.2조원)", "KT 사업보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001553"),
    ("개인정보위 과징금(영업외비용)", "26.2Q", -540, "하락에 포함", "공시 539.8억원", "KT 반기보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260814003463"),
    ("무선 매출 감소", "26.2Q", -321, "상한에만 포함", "해킹 때문인지는 추정. 매출 -1.8%에서 역산", "디지털타임스 외", "https://www.dt.co.kr/article/12077847"),
    ("무선 서비스 매출 감소", "26.3Q", -668, "상한에만 포함", "해킹 때문인지는 추정. 17,336억 → 16,668억원", "KT 3Q26 실적자료", "https://corp.kt.com/attach/record/2026/3Q26_KT_ER_PT_KOR_FIN.pdf"),
    ("충당부채 환입(이익 증가)", "26.1~3Q", 505, "하락을 일부 상쇄", "공시 누적액. 해킹 관련인지는 추정", "KT 3분기보고서", "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261116001593")]])
