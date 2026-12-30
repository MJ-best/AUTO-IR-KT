/* AUTO-IR Responsive iPhone/iPad/Web E2E Dashboard */
const DATA_FILES = {
  "030200": "./data/030200_2026Q3_e2e_enriched.json",
  "017670": "./data/017670_2026Q3_e2e_enriched.json",
  "032640": "./data/032640_2026Q3_e2e_enriched.json",
};

// 세무 · 회계 · 재무 전문 용어 사전 (공식 용어 + 쉬운 풀이 + 투자자 포인트)
const FINANCIAL_GLOSSARY = {
  revenue: {
    cat: "손익계산서 (IS)",
    title: "영업수익 · 매출액 (Revenue)",
    plain: "회사가 본업(통신, 클라우드, 부동산 분양 등)으로 상품이나 서비스를 팔아 벌어들인 총 금액입니다.",
    tip: "부가가치세(세무)를 제외한 순수 매출액이며, 기업 성장의 출발점(Top-line)입니다.",
  },
  op_income: {
    cat: "손익계산서 (IS)",
    title: "영업이익 (Operating Income)",
    plain: "매출액에서 인건비·감가상각비·수수료 등 본업에 들어간 모든 영업비용을 빼고 남은 '본업의 순수 이익'입니다.",
    tip: "이자나 일회성 매각이익이 제외되어 회사의 진짜 사업 실력을 보여줍니다.",
  },
  opm: {
    cat: "수익성 지표",
    title: "영업이익률 (OPM · Operating Profit Margin)",
    plain: "매출 100원당 본업에서 몇 원의 이익을 남겼는지 보여주는 마진율입니다. (영업이익 ÷ 매출액 × 100)",
    tip: "같은 업종(예: KT vs SKT vs LGU+)의 원가 통제력과 가격 결정력을 비교하는 핵심 지표입니다.",
  },
  net_income: {
    cat: "손익·세무 (IS/Tax)",
    title: "당기순이익 · 법인세비용 (Net Income & Tax)",
    plain: "영업이익에서 이자(금융손익)와 국가에 내는 세금(법인세비용)까지 모두 정산하고 최종적으로 회사에 남은 돈입니다.",
    tip: "세무상 법인세 유효세율 변화나 이자비용 증감이 순이익에 직접 영향을 줍니다.",
  },
  assets: {
    cat: "재무상태표 (BS)",
    title: "자산총계 (Total Assets = 자금운용)",
    plain: "회사가 현재 보유한 모든 재산(현금, 매출채권, 기지국·건물, 부동산 등)의 합계입니다.",
    tip: "1년 내 현금화할 수 있는 '유동자산'과 장기 사업에 쓰는 '비유동(고정)자산'으로 나뉩니다.",
  },
  equity: {
    cat: "재무상태표 (BS)",
    title: "자본총계 · 주주가치 (Total Equity)",
    plain: "총자산에서 갚아야 할 빚(부채)을 모두 뺀 순수한 주주 몫(순자산, 장부가치)입니다.",
    tip: "지배주주지분(모회사 주주 몫)과 비지배지분(자회사 소수주주 몫)으로 구성됩니다.",
  },
  retained: {
    cat: "재무상태표 (BS)",
    title: "이익잉여금 (Retained Earnings)",
    plain: "회사가 설립 이후 매년 번 순이익 중 주주에게 배당으로 나눠주고 회사 안에 차곡차곡 쌓아둔 누적 이익입니다.",
    tip: "이익잉여금이 두터울수록 외부 차입 없이 신사업 투자나 안정적 배당이 가능합니다.",
  },
  net_debt: {
    cat: "재무상태표 (BS)",
    title: "순차입금 (Net Debt)",
    plain: "은행 대출·회사채 등 이자가 붙는 총차입금에서 회사가 당장 쥔 현금및현금성자산을 뺀 '실질적인 빚'입니다.",
    tip: "순차입금이 줄거나 마이너스(순현금)일수록 금리 상승기에 재무 안정성이 높습니다.",
  },
  ppe: {
    cat: "재무상태표 (BS)",
    title: "유형자산 · 감가상각비 (PP&E & D&A)",
    plain: "통신 기지국, 데이터센터, 사옥처럼 눈에 보이는 장기 설비 자산입니다. 사용 기간에 걸쳐 매년 비용(감가상각비)으로 나눠 처리합니다.",
    tip: "감가상각비는 회계상 비용이지만 실제 현금이 나가지 않으므로 영업현금흐름(OCF)에서는 다시 더해집니다.",
  },
  inv_prop: {
    cat: "재무상태표 (BS)",
    title: "투자부동산 (Investment Property)",
    plain: "본업용 사옥이 아니라 임대수익이나 시세차익·개발 분양을 목적으로 보유한 부동산 자산입니다.",
    tip: "KT는 과거 전화국 부지 등을 활용한 투자부동산 규모가 커서 부동산 부문 이익 기여도가 높습니다.",
  },
  intangible: {
    cat: "재무상태표 (BS)",
    title: "무형자산 (Intangible Assets)",
    plain: "주파수 이용권, 소프트웨어, 특허권, 영업권처럼 형태는 없지만 사업에 핵심적인 권리 자산입니다.",
    tip: "통신사는 5G 주파수 이용권과 R&D 개발비 자산화 항목이 무형자산에 크게 반영됩니다.",
  },
  nwc: {
    cat: "운전자본 (Working Capital)",
    title: "순운전자본 (NWC · Net Working Capital)",
    plain: "영업에 묶여 있는 단기 자금입니다. [매출채권(받을 돈) + 재고자산 - 매입채무(줄 돈)]으로 계산합니다.",
    tip: "NWC가 증가(↑)하면 장부상 매출은 늘었어도 현금이 채권·재고에 묶였다는 뜻이며, 감소(↓)하면 현금이 회수된 것입니다.",
  },
  ar_ap: {
    cat: "운전자본 (Working Capital)",
    title: "매출채권(AR) · 매입채무(AP)",
    plain: "매출채권은 서비스·단말기를 먼저 팔고 나중에 받을 외상값(할인·유동화 대상), 매입채무는 거래처에 나중에 줄 외상값입니다.",
    tip: "매출채권을 빨리 회수하거나 유동화(팩토링/할인)하면 단기 현금흐름이 개선됩니다.",
  },
  ccc: {
    cat: "현금효율 (CCC)",
    title: "현금전환주기 (CCC · Cash Conversion Cycle)",
    plain: "사업에 돈을 투입해 재고(DIO)와 외상매출(DSO)을 거쳐 현금으로 돌아오기까지의 순 일수입니다. (DIO + DSO - DPO) 3사 모두 유동 매출채권·매입채무만 넣고 미수금·미지급금은 뺐습니다. 전기말 값은 전기말 잔액을 당기 1~3분기 매출·비용으로 나눈 것입니다.",
    tip: "CCC가 짧거나 마이너스일수록 거래처 신용(매입채무)을 잘 활용해 현금 회전력이 뛰어남을 의미합니다.",
  },
  ocf: {
    cat: "현금흐름표 (CF)",
    title: "영업활동현금흐름 (OCF)",
    plain: "장부상 이익이 아니라 실제로 본업을 통해 회사 통장에 들어온 순수 현금입니다.",
    tip: "영업이익에 비현금 비용(감가상각비 등)을 더하고 운전자본 변동·법인세 납부를 반영해 산출합니다.",
  },
  icf: {
    cat: "현금흐름표 (CF)",
    title: "투자활동현금흐름 (ICF · CAPEX 포함)",
    plain: "설비투자(CAPEX: 기지국·IDC 증설), 무형자산 취득, 지분투자 등으로 나가거나 자산 매각으로 들어온 현금입니다.",
    tip: "성장 투자가 활발한 기업은 보통 마이너스(-)를 보입니다.",
  },
  fcf: {
    cat: "현금흐름표 (CF)",
    title: "잉여현금흐름 (FCF · Free Cash Flow)",
    plain: "영업으로 번 현금(OCF)에 투자활동현금흐름(ICF)을 더한 추정치로, 회사가 배당·자사주·부채상환에 자유롭게 쓸 수 있는 현금입니다.",
    tip: "투자활동에는 설비투자뿐 아니라 금융상품 매매와 지분 거래도 들어 있어, OCF에서 설비투자만 뺀 값과는 다릅니다.",
  },
  fin_cf: {
    cat: "현금흐름표 (CF)",
    title: "재무활동현금흐름 (Financing CF)",
    plain: "은행 차입·회사채 발행(유입) 및 대출 상환·주주 배당금 지급(유출) 등 자금 조달과 환원에 따른 현금 이동입니다.",
    tip: "배당금 지급과 차입금 상환이 크면 마이너스(-)로 나타납니다.",
  },
  roe: {
    cat: "수익성 · 듀퐁 (DuPont)",
    title: "자기자본이익률 (ROE · Return on Equity)",
    plain: "주주가 투자한 자본으로 1년 동안 몇 %의 순이익을 벌어들였는지 보여주는 대표 수익성 지표입니다.",
    tip: "듀퐁 공식: ROE = 순이익률(마진) × 총자산회전율(효율) × 재무레버리지(부채 활용).",
  },
  turnover: {
    cat: "수익성 · 듀퐁 (DuPont)",
    title: "총자산회전율 (Asset Turnover)",
    plain: "보유한 자산 1원으로 1년 동안 몇 원의 매출을 만들어냈는지 보여주는 자산 효율성 지표입니다. (연매출 ÷ 총자산)",
    tip: "회전율이 높을수록 적은 설비·자산으로 효율적으로 매출을 뽑아내고 있다는 뜻입니다.",
  },
  leverage: {
    cat: "수익성 · 듀퐁 (DuPont)",
    title: "재무레버리지 · 자본승수 (Equity Multiplier)",
    plain: "총자산이 자기자본의 몇 배인지(총자산 ÷ 자본총계) 보여줍니다. 2.0배면 자산의 절반이 부채(부채비율 100%)입니다.",
    tip: "적절한 레버리지는 ROE를 높여주지만 과도하면 이자비용과 재무 위험이 커집니다.",
  },
  backlog: {
    cat: "사업 · 수주 (L4)",
    title: "수주잔고 (Order Backlog)",
    plain: "이미 계약을 체결했지만 아직 공사·납품이 남아 있어 향후 매출로 인식될 예정인 확정 물량입니다.",
    tip: "부동산·SI·컨택센터 사업에서 향후 1~3년 매출 가시성을 미리 확인하는 선행 지표입니다.",
  },
};

function termBadge(key, label) {
  const g = FINANCIAL_GLOSSARY[key];
  if (!g) return label;
  const safeTip = g.plain.replace(/"/g, "&quot;");
  return `<span class="term-tip" title="${safeTip}" onclick="event.stopPropagation(); openTermModal('${key}')">${label}<span class="term-q">?</span></span>`;
}

window.openTermModal = (key) => {
  const g = FINANCIAL_GLOSSARY[key];
  if (!g) return;
  document.getElementById("termCategory").textContent = g.cat;
  document.getElementById("termTitle").textContent = g.title;
  document.getElementById("termPlain").textContent = g.plain;
  document.getElementById("termTip").innerHTML = `<strong>💡 투자·리서치 포인트:</strong> ${g.tip}`;
  document.getElementById("termModal").classList.add("open");
};

function renderGlossaryList(query = "") {
  const q = query.trim().toLowerCase();
  const entries = Object.values(FINANCIAL_GLOSSARY).filter(
    (g) => !q || `${g.title} ${g.cat} ${g.plain} ${g.tip}`.toLowerCase().includes(q)
  );
  document.getElementById("glossaryList").innerHTML = entries
    .map(
      (g) => `
      <div class="glossary-item">
        <div class="glossary-head">
          <span class="glossary-name">${g.title}</span>
          <span class="glossary-cat">${g.cat}</span>
        </div>
        <div class="glossary-plain">${g.plain}</div>
        <div class="glossary-point">💡 ${g.tip}</div>
      </div>
    `
    )
    .join("");
}

let currentStock = "030200";
let currentDoc = null;
let selectedSegment = null;
let activeTypeFilter = "ALL";
let activeTagFilter = null;
let searchQuery = "";
let incomeChart = null;
let segmentChart = null;
let bsWaterfallChart = null;
let cfWaterfallChart = null;
let peerRevOpChart = null;
let peerCfChart = null;
let peerOpmTrendChart = null;
let peerOpTrendChart = null;
let tsPerfChart = null;
let tsBsChart = null;
const peerCache = {};

// Custom plugin to render signed/total value labels above/below each waterfall bar
const waterfallLabelPlugin = {
  id: "waterfallLabelPlugin",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const ds = chart.data.datasets[0];
    if (!ds || !ds._displayLabels) return;
    const meta = chart.getDatasetMeta(0);
    ctx.save();
    ctx.font = "700 10.5px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.textAlign = "center";
    meta.data.forEach((bar, i) => {
      const lbl = ds._displayLabels[i];
      if (!lbl) return;
      const raw = ds.data[i];
      const topY = Math.min(bar.y, bar.base);
      const bottomY = Math.max(bar.y, bar.base);
      const isNeg = Array.isArray(raw) && raw[1] < raw[0] && !ds._isTotal?.[i];
      ctx.fillStyle = ds._labelColors?.[i] || "#1C1C1E";
      if (isNeg) {
        ctx.fillText(lbl, bar.x, bottomY + 12);
      } else {
        ctx.fillText(lbl, bar.x, topY - 6);
      }
    });
    ctx.restore();
  },
};

const fmtEok = (krwMillion) => {
  if (krwMillion === null || krwMillion === undefined) return "-";
  const eok = krwMillion / 100;
  return `${eok.toLocaleString("ko-KR", { maximumFractionDigits: 0 })}억`;
};

const fmtYoY = (val, label) => {
  if (label) return `<span class="${label === "흑자전환" || label === "적자축소" ? "yoy-up" : "yoy-down"}">${label}</span>`;
  if (val === null || val === undefined) return "";
  const cls = val >= 0 ? "yoy-up" : "yoy-down";
  return `<span class="${cls}">${val >= 0 ? "+" : ""}${val.toFixed(1)}% YoY</span>`;
};

window.scrollToSec = (id) => {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
};

window.closeModal = (e) => {
  if (e.target.id === "citationModal") {
    e.target.classList.remove("open");
  }
};

function openCitation(title, body, citation, extraHtml = "") {
  document.getElementById("modalTitle").textContent = title;
  document.getElementById("modalBody").textContent = body || "상세 설명이 공시 표에 포함되어 있습니다.";
  document.getElementById("modalMeta").innerHTML = `
    <div><strong>출처:</strong> ${citation?.source_type || "DART_FILING"} · 접수번호 ${citation?.rcept_no || currentDoc?.rcept_no}</div>
    <div><strong>섹션:</strong> ${citation?.section || "-"}</div>
    ${extraHtml}
  `;
  const link = document.getElementById("modalLink");
  link.href = citation?.url || `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${currentDoc?.rcept_no}`;
  document.getElementById("citationModal").classList.add("open");
}

async function loadCompany(stockCode) {
  currentStock = stockCode;
  if (stockCode === "COMPARE") {
    document.getElementById("singleCompanyMain").style.display = "none";
    document.getElementById("singleNav").style.display = "none";
    document.getElementById("peerCompareMain").style.display = "flex";
    Impact.hideBar();
    await Promise.all([renderPeerCompare(), Impact.peers(["030200", "017670", "032640"]), Service.load().then(Service.peers)]);
    return;
  }

  document.getElementById("peerCompareMain").style.display = "none";
  document.getElementById("singleCompanyMain").style.display = "flex";
  document.getElementById("singleNav").style.display = "flex";

  selectedSegment = null;
  activeTypeFilter = "ALL";
  activeTagFilter = null;
  searchQuery = "";
  document.getElementById("projSearch").value = "";

  if (!peerCache[stockCode]) {
    const resp = await fetch(`${DATA_FILES[stockCode]}?t=${Date.now()}`);
    peerCache[stockCode] = await resp.json();
  }
  await Promise.all([Impact.load(stockCode), Service.load()]);
  if (stockCode !== currentStock) return; // 읽는 동안 다른 회사를 눌렀다
  currentDoc = peerCache[stockCode];
  renderAll();
}

async function renderPeerCompare() {
  const codes = ["030200", "017670", "032640"];
  await Promise.all(
    codes.map(async (c) => {
      if (!peerCache[c]) {
        const resp = await fetch(`${DATA_FILES[c]}?t=${Date.now()}`);
        peerCache[c] = await resp.json();
      }
    })
  );
  const docs = codes.map((c) => peerCache[c]);

  // Update header for compare mode
  document.getElementById("corpName").textContent = "통신 3사 동종업계 비교";
  document.getElementById("stockCode").textContent = "KT · SKT · LGU+";
  document.getElementById("periodLabel").textContent = "2026Q3 연결 기준";
  document.getElementById("reportNm").textContent = "DART 공식 분기보고서 3사 비교";
  document.getElementById("aiModeBadge").textContent = "Peer Benchmark";
  document.getElementById("reconcileBadge").textContent = "✓ DART 연결 분기보고서 기준";

  // 1. Comparison Table (with interactive glossary terms)
  const metrics = [
    { label: termBadge("revenue", "3Q 연결 영업수익(매출)"), get: (d) => d.L1_financials.income_statement.revenue_3m, fmt: (v) => fmtEok(v), best: "max" },
    { label: termBadge("op_income", "3Q 영업이익"), get: (d) => d.L1_financials.income_statement.operating_income_3m, fmt: (v) => fmtEok(v), best: "max" },
    { label: termBadge("opm", "3Q 영업이익률 (OPM)"), get: (d) => d.L1_financials.income_statement.operating_margin_3m_pct, fmt: (v) => `${v}%`, best: "max" },
    { label: termBadge("assets", "자산총계 (BS 규모)"), get: (d) => d.L1_financials.balance_sheet.total_assets, fmt: (v) => fmtJo(v), best: "max" },
    { label: termBadge("equity", "자본총계 (주주가치)"), get: (d) => d.L1_financials.balance_sheet.total_equity, fmt: (v) => fmtJo(v), best: "max" },
    { label: termBadge("roe", "연율화 자기자본이익률 (ROE)"), get: (d) => d.L1_financials.dupont_roe.roe_annualized_pct, fmt: (v) => `${v}%`, best: "max" },
    { label: `└ ${termBadge("net_income", "순이익률 (수익성)")}`, get: (d) => d.L1_financials.dupont_roe.net_margin_pct, fmt: (v) => `${v}%`, best: "max" },
    { label: `└ ${termBadge("turnover", "총자산회전율 (효율성)")}`, get: (d) => d.L1_financials.dupont_roe.asset_turnover, fmt: (v) => `${v}회`, best: "max" },
    { label: `└ ${termBadge("leverage", "재무레버리지 (자본승수)")}`, get: (d) => d.L1_financials.dupont_roe.equity_multiplier, fmt: (v) => `${v}배`, best: "none" },
    { label: termBadge("ocf", "1~3Q 영업활동현금흐름 (OCF)"), get: (d) => d.L1_financials.cash_flow_ytd.operating_cf, fmt: (v) => fmtEok(v), best: "max" },
    { label: termBadge("fcf", "1~3Q 잉여현금흐름 (FCF 추정)"), get: (d) => d.L1_financials.cash_flow_ytd.free_cf_est, fmt: (v) => fmtEok(v), best: "max" },
    { label: termBadge("ccc", "현금전환주기 (CCC · 낮을수록 우수)"), get: (d) => d.L1_financials.ccc_metrics.ccc_days, fmt: (v) => `${v}일`, best: "min" },
  ];

  const thead = `<thead><tr><th>비교 지표</th>${docs.map((d) => `<th>${d.company.name} (${d.company.stock_code})</th>`).join("")}</tr></thead>`;
  const tbody = metrics
    .map((m) => {
      const vals = docs.map((d) => m.get(d));
      const target = m.best === "max" ? Math.max(...vals) : m.best === "min" ? Math.min(...vals) : null;
      return `<tr><td>${m.label}</td>${vals
        .map((v) => `<td class="${target !== null && v === target ? "best-val" : ""}">${m.fmt(v)}</td>`)
        .join("")}</tr>`;
    })
    .join("");
  document.getElementById("peerTable").innerHTML = thead + `<tbody>${tbody}</tbody>`;

  // 2A. SVG Peer DuPont Comparison
  const rowsDupont = [
    { label: "연율화 ROE (%)", vals: docs.map((d) => d.L1_financials.dupont_roe.roe_annualized_pct), unit: "%", max: 12 },
    { label: "순이익률 (%)", vals: docs.map((d) => d.L1_financials.dupont_roe.net_margin_pct), unit: "%", max: 10 },
    { label: "자산회전율 (회)", vals: docs.map((d) => d.L1_financials.dupont_roe.asset_turnover), unit: "회", max: 1.0 },
    { label: "재무레버리지 (배)", vals: docs.map((d) => d.L1_financials.dupont_roe.equity_multiplier), unit: "배", max: 3.0 },
  ];
  const barColors = ["#1E293B", "#0F766E", "#64748B"];
  const shortNames = ["KT", "SKT", "LGU+"];
  let svgDp = `<svg viewBox="0 0 490 250" xmlns="http://www.w3.org/2000/svg">
    <g font-size="10.5" font-weight="700">
      <rect x="24" y="8" width="10" height="10" rx="2" fill="#1E293B"/><text x="38" y="17" fill="#334155">KT</text>
      <rect x="80" y="8" width="10" height="10" rx="2" fill="#0F766E"/><text x="94" y="17" fill="#334155">SKT</text>
      <rect x="142" y="8" width="10" height="10" rx="2" fill="#64748B"/><text x="156" y="17" fill="#334155">LGU+</text>
    </g>`;

  rowsDupont.forEach((row, ri) => {
    const baseY = 34 + ri * 54;
    svgDp += `<text x="24" y="${baseY + 11}" font-size="11" font-weight="700" fill="#111827">${row.label}</text>`;
    row.vals.forEach((v, ci) => {
      const y = baseY + 17 + ci * 11;
      const w = Math.max(12, Math.round((v / row.max) * 260));
      svgDp += `
        <rect x="135" y="${y}" width="${w}" height="8" rx="3" fill="${barColors[ci]}"/>
        <text x="${135 + w + 6}" y="${y + 7.5}" font-size="9.5" font-weight="700" fill="#334155">${shortNames[ci]} ${v}${row.unit}</text>
      `;
    });
  });
  svgDp += `</svg>`;
  document.getElementById("svgPeerDupont").innerHTML = svgDp;

  // 2B. SVG Peer Capital Structure & CCC
  let svgSt = `<svg viewBox="0 0 490 250" xmlns="http://www.w3.org/2000/svg">
    <text x="18" y="18" font-size="11.5" font-weight="700" fill="#111827">자본구조 비중 (자본 vs 부채)</text>`;
  docs.forEach((d, i) => {
    const bs = d.L1_financials.balance_sheet;
    const eqPct = Math.round((bs.total_equity / bs.total_assets) * 100);
    const liabPct = 100 - eqPct;
    const y = 30 + i * 32;
    const wEq = Math.round((eqPct / 100) * 320);
    svgSt += `
      <text x="18" y="${y + 15}" font-size="11.5" font-weight="800" fill="#1E293B">${shortNames[i]}</text>
      <rect x="68" y="${y}" width="${wEq}" height="22" rx="4" fill="#0F766E"/>
      <text x="${68 + wEq / 2}" y="${y + 15}" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">자본 ${eqPct}%</text>
      <rect x="${68 + wEq + 2}" y="${y}" width="${320 - wEq - 2}" height="22" rx="4" fill="#CBD5E1"/>
      <text x="${68 + wEq + (320 - wEq) / 2}" y="${y + 15}" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">부채 ${liabPct}%</text>
      <text x="396" y="${y + 15}" font-size="10.5" font-weight="700" fill="#475569">${fmtJo(bs.total_assets)}</text>
    `;
  });

  svgSt += `<text x="18" y="146" font-size="11.5" font-weight="700" fill="#111827">현금전환주기 (CCC, 짧을수록 현금 회수 빠름)</text>`;
  const maxCcc = Math.max(...docs.map((d) => Math.abs(d.L1_financials.ccc_metrics.ccc_days)), 45);
  docs.forEach((d, i) => {
    const ccc = d.L1_financials.ccc_metrics;
    const y = 158 + i * 28;
    const w = Math.max(18, Math.round((Math.max(0, ccc.ccc_days) / maxCcc) * 260));
    svgSt += `
      <text x="18" y="${y + 14}" font-size="11.5" font-weight="800" fill="#1E293B">${shortNames[i]}</text>
      <rect x="68" y="${y + 2}" width="${w}" height="16" rx="4" fill="${i === 0 ? "#0F766E" : "#475569"}"/>
      <text x="${68 + w + 8}" y="${y + 14}" font-size="10.5" font-weight="700" fill="#111827">${ccc.ccc_days}일 (DSO ${ccc.dso_days} · DPO ${ccc.dpo_days})</text>
    `;
  });
  svgSt += `</svg>`;
  document.getElementById("svgPeerStructure").innerHTML = svgSt;

  // 3. Peer Charts (Chart.js)
  if (peerRevOpChart) peerRevOpChart.destroy();
  peerRevOpChart = new Chart(document.getElementById("peerRevOpChart").getContext("2d"), {
    type: "bar",
    data: {
      labels: shortNames,
      datasets: [
        { label: "3Q 매출 (억원)", data: docs.map((d) => Math.round(d.L1_financials.income_statement.revenue_3m / 100)), backgroundColor: "#334155", borderRadius: 6 },
        { label: "3Q 영업이익 (억원)", data: docs.map((d) => Math.round(d.L1_financials.income_statement.operating_income_3m / 100)), backgroundColor: "#0F766E", borderRadius: 6 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
  });

  if (peerCfChart) peerCfChart.destroy();
  peerCfChart = new Chart(document.getElementById("peerCfChart").getContext("2d"), {
    type: "bar",
    data: {
      labels: shortNames,
      datasets: [
        { label: "OCF (억원)", data: docs.map((d) => Math.round(d.L1_financials.cash_flow_ytd.operating_cf / 100)), backgroundColor: "#1E293B", borderRadius: 6 },
        { label: "투자 ICF (억원)", data: docs.map((d) => Math.round(d.L1_financials.cash_flow_ytd.investing_cf / 100)), backgroundColor: "#94A3B8", borderRadius: 6 },
        { label: "잉여현금 FCF (억원)", data: docs.map((d) => Math.round(d.L1_financials.cash_flow_ytd.free_cf_est / 100)), backgroundColor: "#0F766E", borderRadius: 6 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  // 3B. Peer 7-Quarter Timeseries Comparison (OPM % & Operating Income)
  const qLabels = (docs[0].L1_timeseries || []).map((r) => r.period.replace("20", ""));
  const lineStyles = [
    { label: "KT", color: "#1E293B", dash: [] },
    { label: "SKT", color: "#0F766E", dash: [] },
    { label: "LGU+", color: "#64748B", dash: [5, 4] },
  ];

  if (peerOpmTrendChart) peerOpmTrendChart.destroy();
  peerOpmTrendChart = new Chart(document.getElementById("peerOpmTrendChart").getContext("2d"), {
    type: "line",
    data: {
      labels: qLabels,
      datasets: docs.map((d, i) => ({
        label: `${lineStyles[i].label} OPM(%)`,
        data: (d.L1_timeseries || []).map((r) => r.operating_margin_pct),
        borderColor: lineStyles[i].color,
        backgroundColor: lineStyles[i].color,
        borderDash: lineStyles[i].dash,
        borderWidth: 2.2,
        tension: 0.25,
        pointRadius: 3.5,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, ticks: { callback: (v) => `${v}%` } } },
    },
  });

  if (peerOpTrendChart) peerOpTrendChart.destroy();
  peerOpTrendChart = new Chart(document.getElementById("peerOpTrendChart").getContext("2d"), {
    type: "line",
    data: {
      labels: qLabels,
      datasets: docs.map((d, i) => ({
        label: `${lineStyles[i].label} 영업이익(억)`,
        data: (d.L1_timeseries || []).map((r) => Math.round((r.operating_income || 0) / 100)),
        borderColor: lineStyles[i].color,
        backgroundColor: lineStyles[i].color,
        borderDash: lineStyles[i].dash,
        borderWidth: 2.2,
        tension: 0.25,
        pointRadius: 3.5,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, ticks: { callback: (v) => `${v.toLocaleString("ko-KR")}억` } } },
    },
  });

  // 4. Peer AI Summary Cards (Click to drill into company)
  document.getElementById("peerAiCards").innerHTML = docs
    .map(
      (d) => `
      <div class="peer-ai-card" onclick="jumpToCompany('${d.company.stock_code}')">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong style="font-size:15px;">${d.company.name}</strong>
          <span class="ticker-pill">${d.company.stock_code}</span>
        </div>
        <div style="margin-top:8px;font-size:12.5px;color:var(--text-secondary);line-height:1.5;">
          ${(d.AI_insights?.executive_brief || [])[0] || "-"}
        </div>
        <div style="margin-top:10px;font-size:12px;font-weight:700;color:#1E293B;">E2E 상세 분석 보기 ›</div>
      </div>
    `
    )
    .join("");
}

window.jumpToCompany = (stockCode) => {
  document.querySelectorAll("#companySwitcher button").forEach((b) => {
    b.classList.toggle("active", b.dataset.stock === stockCode);
  });
  loadCompany(stockCode);
};

function renderAll() {
  const d = currentDoc;
  if (!d) return;

  // Header
  document.getElementById("corpName").textContent = d.company.name;
  document.getElementById("stockCode").textContent = d.company.stock_code;
  document.getElementById("periodLabel").textContent = d.period;
  document.getElementById("reportNm").textContent = d.report_nm || "분기보고서";
  document.getElementById("aiModeBadge").textContent = `AI: ${d.AI_insights?.mode || "-"}`;

  const rec = d.L2_segments?.reconciled_with_l1;
  const badge = document.getElementById("reconcileBadge");
  badge.textContent = rec ? "✓ 부문 합계 = 전사 실적 일치" : "부문 합계 대조 안 됨";

  renderAI(d);
  renderTimeseries(d);
  renderDiagrams(d);
  renderWaterfalls(d);
  renderL1(d);
  renderL2(d);
  renderL25(d);
  renderL3(d);
  renderL4(d);
  Impact.render();
  Service.render();
  Service.arrive();
}

function renderTimeseries(d) {
  const ts = d.L1_timeseries || [];
  if (!ts.length) return;
  const labels = ts.map((r) => r.period.replace("20", ""));

  // Chart 1: Revenue (Bar) + Operating Income (Bar) + OPM % (Line on right Y-axis)
  if (tsPerfChart) tsPerfChart.destroy();
  tsPerfChart = new Chart(document.getElementById("tsPerfChart").getContext("2d"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          type: "bar",
          label: "매출액 (억원)",
          data: ts.map((r) => Math.round((r.revenue || 0) / 100)),
          backgroundColor: "#CBD5E1",
          borderRadius: 5,
          yAxisID: "y",
        },
        {
          type: "bar",
          label: "영업이익 (억원)",
          data: ts.map((r) => Math.round((r.operating_income || 0) / 100)),
          backgroundColor: "#1E293B",
          borderRadius: 5,
          yAxisID: "y",
        },
        {
          type: "line",
          label: "영업이익률 OPM (%)",
          data: ts.map((r) => r.operating_margin_pct),
          borderColor: "#0F766E",
          backgroundColor: "#0F766E",
          borderWidth: 2.4,
          tension: 0.25,
          pointRadius: 3.5,
          yAxisID: "y1",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, position: "left", ticks: { callback: (v) => `${(v / 10000).toFixed(1)}조` }, grid: { color: "rgba(0,0,0,0.05)" } },
        y1: { beginAtZero: true, position: "right", ticks: { callback: (v) => `${v}%` }, grid: { drawOnChartArea: false } },
        x: { grid: { display: false } },
      },
    },
  });

  // Chart 2: Total Assets, Total Equity, Total Debt (Trillion KRW)
  if (tsBsChart) tsBsChart.destroy();
  tsBsChart = new Chart(document.getElementById("tsBsChart").getContext("2d"), {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "자산총계 (조원)",
          data: ts.map((r) => Number(((r.total_assets || 0) / 1e6).toFixed(2))),
          borderColor: "#1E293B",
          backgroundColor: "#1E293B",
          borderWidth: 2.2,
          tension: 0.2,
          pointRadius: 3,
        },
        {
          label: "자본총계 (조원)",
          data: ts.map((r) => Number(((r.total_equity || 0) / 1e6).toFixed(2))),
          borderColor: "#0F766E",
          backgroundColor: "#0F766E",
          borderWidth: 2.2,
          tension: 0.2,
          pointRadius: 3,
        },
        {
          label: "총차입금 (조원)",
          data: ts.map((r) => Number(((r.total_debt || 0) / 1e6).toFixed(2))),
          borderColor: "#94A3B8",
          backgroundColor: "#94A3B8",
          borderDash: [5, 4],
          borderWidth: 2,
          tension: 0.2,
          pointRadius: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, ticks: { callback: (v) => `${v}조` }, grid: { color: "rgba(0,0,0,0.05)" } },
        x: { grid: { display: false } },
      },
    },
  });
}

function fmtJo(krwMillion) {
  if (krwMillion === null || krwMillion === undefined) return "-";
  const eok = krwMillion / 100;
  if (Math.abs(eok) >= 10000) return `${(eok / 10000).toFixed(1)}조`;
  return `${Math.round(eok).toLocaleString("ko-KR")}억`;
}

function renderDiagrams(d) {
  const bs = d.L1_financials?.balance_sheet || {};
  const inc = d.L1_financials?.income_statement || {};
  const cf = d.L1_financials?.cash_flow_ytd || {};
  const wc = d.L1_financials?.working_capital || {};

  // === Diagram A: E2E Money & Asset Cycle Flow SVG ===
  const cycleNodes = [
    {
      step: "01 자금조달",
      main: fmtJo(bs.total_assets),
      lines: [`부채 ${fmtJo(bs.total_liabilities)} (차입 ${fmtJo(bs.total_debt)})`, `자본 ${fmtJo(bs.total_equity)} (이익잉여 ${fmtJo(bs.retained_earnings)})`],
      accent: "#334155",
    },
    {
      step: "02 자산운용",
      main: fmtJo(bs.operating_business_assets),
      lines: [`유형자산 ${fmtJo(bs.ppe)}`, `부동산 ${fmtJo(bs.investment_property)} · 무형 ${fmtJo(bs.intangible_assets)}`],
      accent: "#1E293B",
    },
    {
      step: "03 수익창출 (누적)",
      main: fmtJo(inc.revenue_ytd),
      lines: [`영업이익 ${fmtJo(inc.operating_income_ytd)}`, `영업이익률 ${inc.operating_margin_ytd_pct ?? "-"}%`],
      accent: "#0F766E",
    },
    {
      step: "04 채권·운전자본",
      main: `NWC ${fmtJo(wc.current?.nwc)}`,
      lines: [`매출채권 ${fmtJo(wc.current?.receivables)} · 재고 ${fmtJo(wc.current?.inventory)}`, `매입채무 ${fmtJo(wc.current?.payables)} (전기대비 ${wc.nwc_delta >= 0 ? "+" : ""}${fmtJo(wc.nwc_delta)})`],
      accent: wc.nwc_delta > 0 ? "#BE123C" : "#0F766E",
    },
    {
      step: "05 현금회수·배분",
      main: `OCF ${fmtJo(cf.operating_cf)}`,
      lines: [`투자 ${fmtJo(cf.investing_cf)} (설비 ${fmtJo(cf.capex_ppe)})`, `배당 ${fmtJo(cf.dividends_paid)} · 순현금 ${fmtJo(cf.net_cash_change)}`],
      accent: "#111827",
    },
  ];

  const boxW = 192, boxH = 104, gap = 26, startX = 12, startY = 16;
  const totalW = startX * 2 + cycleNodes.length * boxW + (cycleNodes.length - 1) * gap;
  let cycleSvg = `<svg viewBox="0 0 ${totalW} 172" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrowDark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
      </marker>
    </defs>`;

  cycleNodes.forEach((n, i) => {
    const x = startX + i * (boxW + gap);
    cycleSvg += `
      <rect x="${x}" y="${startY}" width="${boxW}" height="${boxH}" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/>
      <rect x="${x}" y="${startY}" width="${boxW}" height="6" rx="3" fill="${n.accent}"/>
      <text x="${x + 12}" y="${startY + 25}" font-size="11" font-weight="700" fill="#64748B">${n.step}</text>
      <text x="${x + 12}" y="${startY + 49}" font-size="17" font-weight="800" fill="#111827">${n.main}</text>
      <text x="${x + 12}" y="${startY + 70}" font-size="10.5" fill="#4B5563">${n.lines[0]}</text>
      <text x="${x + 12}" y="${startY + 87}" font-size="10.5" fill="#4B5563">${n.lines[1]}</text>
    `;
    if (i < cycleNodes.length - 1) {
      const ax1 = x + boxW + 3;
      const ax2 = x + boxW + gap - 4;
      const ay = startY + boxH / 2;
      cycleSvg += `<line x1="${ax1}" y1="${ay}" x2="${ax2}" y2="${ay}" stroke="#475569" stroke-width="1.8" marker-end="url(#arrowDark)"/>`;
    }
  });

  // Feedback loop arrow (Cash & Retained Earnings back to Funding)
  const loopXRight = startX + (cycleNodes.length - 1) * (boxW + gap) + boxW / 2;
  const loopXLeft = startX + boxW / 2;
  const loopYBottom = startY + boxH + 34;
  cycleSvg += `
    <path d="M ${loopXRight} ${startY + boxH + 2} L ${loopXRight} ${loopYBottom} L ${loopXLeft} ${loopYBottom} L ${loopXLeft} ${startY + boxH + 6}"
          fill="none" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="5 4" marker-end="url(#arrowDark)"/>
    <rect x="${totalW / 2 - 190}" y="${loopYBottom - 11}" width="380" height="22" rx="11" fill="#F8F9FA" stroke="#E5E7EB"/>
    <text x="${totalW / 2}" y="${loopYBottom + 4}" text-anchor="middle" font-size="11" font-weight="600" fill="#475569">
      ↩ 이익잉여금 재축적 · 매출채권 회수/유동화 → 자금 재순환
    </text>
  </svg>`;
  document.getElementById("svgMoneyCycle").innerHTML = cycleSvg;

  // === Diagram B: BS Proportional T-Account (자금운용 vs 자금조달) ===
  const totA = Math.max(1, bs.total_assets || 1);
  const curA = bs.current_assets || 0;
  const nonCurA = Math.max(0, totA - curA);
  const curL = bs.current_liabilities || 0;
  const nonCurL = bs.non_current_liabilities || 0;
  const totL = bs.total_liabilities || (curL + nonCurL);
  const totE = bs.total_equity || Math.max(0, totA - totL);

  const H = 220, topY = 44, leftX = 24, colW = 148;
  const hCurA = Math.max(36, Math.round((curA / totA) * H));
  const hNonCurA = H - hCurA;
  const hLiab = Math.max(48, Math.round((totL / totA) * H));
  const hEq = H - hLiab;
  const hCurL = Math.max(24, Math.round((curL / Math.max(1, totL)) * hLiab));
  const hNonCurL = hLiab - hCurL;

  const bsSvg = `<svg viewBox="0 0 530 288" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrowLeft" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
      </marker>
    </defs>

    <!-- Column Titles (T-Account Header) -->
    <text x="${leftX + colW / 2}" y="22" text-anchor="middle" font-size="13" font-weight="800" fill="#111827">자금운용 (자산)</text>
    <text x="${leftX + colW + colW / 2}" y="22" text-anchor="middle" font-size="13" font-weight="800" fill="#111827">자금조달 (부채 · 자본)</text>
    <line x1="${leftX}" y1="34" x2="${leftX + colW * 2}" y2="34" stroke="#111827" stroke-width="2.2"/>
    <line x1="${leftX + colW}" y1="10" x2="${leftX + colW}" y2="${topY + H + 8}" stroke="#111827" stroke-width="2.2"/>

    <!-- Left: Assets (Current / Non-Current) -->
    <rect x="${leftX + 4}" y="${topY}" width="${colW - 8}" height="${hCurA - 2}" rx="6" fill="#F1F5F9" stroke="#CBD5E1"/>
    <text x="${leftX + colW / 2}" y="${topY + hCurA / 2 - 4}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">유동자산 (${Math.round((curA / totA) * 100)}%)</text>
    <text x="${leftX + colW / 2}" y="${topY + hCurA / 2 + 12}" text-anchor="middle" font-size="12" font-weight="800" fill="#111827">${fmtJo(curA)}</text>

    <rect x="${leftX + 4}" y="${topY + hCurA + 2}" width="${colW - 8}" height="${hNonCurA - 2}" rx="6" fill="#E2E8F0" stroke="#94A3B8"/>
    <text x="${leftX + colW / 2}" y="${topY + hCurA + hNonCurA / 2 - 5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1E293B">비유동(고정)자산 (${Math.round((nonCurA / totA) * 100)}%)</text>
    <text x="${leftX + colW / 2}" y="${topY + hCurA + hNonCurA / 2 + 13}" text-anchor="middle" font-size="13" font-weight="800" fill="#111827">${fmtJo(nonCurA)}</text>

    <!-- Right Top: Liabilities (Current / Non-Current) -->
    <rect x="${leftX + colW + 4}" y="${topY}" width="${colW - 8}" height="${hCurL - 1}" rx="6" fill="#FFF1F2" stroke="#FECDD3"/>
    <text x="${leftX + colW * 1.5}" y="${topY + hCurL / 2 + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="#9F1239">유동부채 ${fmtJo(curL)}</text>

    <rect x="${leftX + colW + 4}" y="${topY + hCurL + 2}" width="${colW - 8}" height="${hNonCurL - 3}" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>
    <text x="${leftX + colW * 1.5}" y="${topY + hCurL + hNonCurL / 2 + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">비유동부채 ${fmtJo(nonCurL)}</text>

    <!-- Right Bottom: Equity -->
    <rect x="${leftX + colW + 4}" y="${topY + hLiab + 2}" width="${colW - 8}" height="${hEq - 2}" rx="6" fill="#F0FDFA" stroke="#99F6E4"/>
    <text x="${leftX + colW * 1.5}" y="${topY + hLiab + hEq / 2 - 10}" text-anchor="middle" font-size="12" font-weight="800" fill="#0F766E">자본총계 (${Math.round((totE / totA) * 100)}%)</text>
    <text x="${leftX + colW * 1.5}" y="${topY + hLiab + hEq / 2 + 7}" text-anchor="middle" font-size="13" font-weight="800" fill="#111827">${fmtJo(totE)}</text>
    <text x="${leftX + colW * 1.5}" y="${topY + hLiab + hEq / 2 + 22}" text-anchor="middle" font-size="10" fill="#475569">자본금 ${fmtJo(bs.capital_stock)} · 이익잉여 ${fmtJo(bs.retained_earnings)}</text>

    <!-- External Funding Arrows (Matching hand-drawn sketch!) -->
    <line x1="368" y1="${topY + hLiab / 2}" x2="${leftX + colW * 2 + 4}" y2="${topY + hLiab / 2}" stroke="#334155" stroke-width="1.8" marker-end="url(#arrowLeft)"/>
    <text x="374" y="${topY + hLiab / 2 - 5}" font-size="11.5" font-weight="700" fill="#111827">← 타인자본 유입</text>
    <text x="374" y="${topY + hLiab / 2 + 11}" font-size="10.5" fill="#64748B">차입·사채 ${fmtJo(bs.total_debt)}</text>
    <text x="374" y="${topY + hLiab / 2 + 25}" font-size="10.5" fill="#64748B">영업·기타 ${fmtJo(bs.operating_liabilities)}</text>

    <line x1="368" y1="${topY + hLiab + hEq / 2}" x2="${leftX + colW * 2 + 4}" y2="${topY + hLiab + hEq / 2}" stroke="#0F766E" stroke-width="1.8" marker-end="url(#arrowLeft)"/>
    <text x="374" y="${topY + hLiab + hEq / 2 - 5}" font-size="11.5" font-weight="700" fill="#0F766E">← 주주자본·이익유보</text>
    <text x="374" y="${topY + hLiab + hEq / 2 + 11}" font-size="10.5" fill="#64748B">지배주주 ${fmtJo(bs.controlling_equity)}</text>
    <text x="374" y="${topY + hLiab + hEq / 2 + 25}" font-size="10.5" fill="#64748B">비지배 ${fmtJo(bs.non_controlling_equity)}</text>

    <!-- Bottom Total Line -->
    <text x="${leftX + colW}" y="${topY + H + 22}" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">총자산 = 총부채 + 총자본 = ${fmtJo(totA)}</text>
  </svg>`;
  document.getElementById("svgBsTAccount").innerHTML = bsSvg;

  // === Diagram C: Working Capital Shift (Prior -> Current, Matching hand-drawn sketch!) ===
  const p = wc.prior || { receivables: 0, inventory: 0, payables: 0, nwc: 0 };
  const c = wc.current || { receivables: 0, inventory: 0, payables: 0, nwc: 0 };
  const pLeftTot = Math.max(1, (p.receivables || 0) + (p.inventory || 0));
  const cLeftTot = Math.max(1, (c.receivables || 0) + (c.inventory || 0));
  const maxScale = Math.max(pLeftTot, cLeftTot, p.payables || 0, c.payables || 0, 1);

  const wcH = 185, wcTop = 44, wCol = 92;
  const px = 18, cx = 296;
  const scaleH = (v) => Math.max(22, Math.round((Math.abs(v) / maxScale) * wcH));

  const pArH = scaleH(p.receivables), pInvH = Math.max(22, scaleH(p.inventory));
  const pApH = Math.min(wcH, scaleH(p.payables));
  const cArH = scaleH(c.receivables), cInvH = Math.max(22, scaleH(c.inventory));
  const cApH = Math.min(wcH, scaleH(c.payables));

  const delta = wc.nwc_delta || 0;
  const deltaColor = delta > 0 ? "#BE123C" : "#0F766E";
  const deltaText = delta > 0 ? `운전자본 +${fmtJo(delta)} (현금 묶임 ↑)` : `운전자본 ${fmtJo(delta)} (현금 회수 ↓)`;

  const wcSvg = `<svg viewBox="0 0 510 288" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrowWc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="${deltaColor}"/>
      </marker>
    </defs>

    <!-- Prior T-Account -->
    <text x="${px + wCol}" y="20" text-anchor="middle" font-size="12" font-weight="800" fill="#475569">${wc.prior_label || "전기말"}</text>
    <line x1="${px}" y1="32" x2="${px + wCol * 2}" y2="32" stroke="#64748B" stroke-width="1.8"/>
    <line x1="${px + wCol}" y1="26" x2="${px + wCol}" y2="${wcTop + wcH + 14}" stroke="#64748B" stroke-width="1.8"/>

    <rect x="${px + 3}" y="${wcTop}" width="${wCol - 6}" height="${Math.min(wcH - 26, pArH)}" rx="5" fill="#F1F5F9" stroke="#CBD5E1"/>
    <text x="${px + wCol / 2}" y="${wcTop + Math.min(wcH - 26, pArH) / 2 - 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#334155">매출채권</text>
    <text x="${px + wCol / 2}" y="${wcTop + Math.min(wcH - 26, pArH) / 2 + 11}" text-anchor="middle" font-size="11" font-weight="800" fill="#111827">${fmtJo(p.receivables)}</text>

    <rect x="${px + 3}" y="${wcTop + Math.min(wcH - 26, pArH) + 3}" width="${wCol - 6}" height="${Math.min(48, pInvH)}" rx="5" fill="#E2E8F0" stroke="#94A3B8"/>
    <text x="${px + wCol / 2}" y="${wcTop + Math.min(wcH - 26, pArH) + 17}" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">재고 ${fmtJo(p.inventory)}</text>

    <rect x="${px + wCol + 3}" y="${wcTop}" width="${wCol - 6}" height="${Math.min(wcH - 36, pApH)}" rx="5" fill="#F8FAFC" stroke="#CBD5E1"/>
    <text x="${px + wCol * 1.5}" y="${wcTop + Math.min(wcH - 36, pApH) / 2 - 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#475569">매입채무</text>
    <text x="${px + wCol * 1.5}" y="${wcTop + Math.min(wcH - 36, pApH) / 2 + 11}" text-anchor="middle" font-size="11" font-weight="800" fill="#111827">${fmtJo(p.payables)}</text>

    <rect x="${px + wCol + 3}" y="${wcTop + Math.min(wcH - 36, pApH) + 4}" width="${wCol - 6}" height="32" rx="5" fill="#FFFFFF" stroke="#94A3B8" stroke-dasharray="3 2"/>
    <text x="${px + wCol * 1.5}" y="${wcTop + Math.min(wcH - 36, pApH) + 17}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#64748B">운전자본(NWC)</text>
    <text x="${px + wCol * 1.5}" y="${wcTop + Math.min(wcH - 36, pApH) + 30}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#111827">${fmtJo(p.nwc)}</text>

    <!-- Center Transition Arrow -->
    <line x1="${px + wCol * 2 + 12}" y1="${wcTop + wcH / 2}" x2="${cx - 12}" y2="${wcTop + wcH / 2}" stroke="${deltaColor}" stroke-width="2.2" marker-end="url(#arrowWc)"/>
    <text x="${(px + wCol * 2 + cx) / 2}" y="${wcTop + wcH / 2 - 10}" text-anchor="middle" font-size="11" font-weight="800" fill="${deltaColor}">${delta >= 0 ? "+" : ""}${fmtJo(delta)}</text>

    <!-- Current T-Account -->
    <text x="${cx + wCol}" y="20" text-anchor="middle" font-size="12" font-weight="800" fill="#111827">${wc.current_label || "당기말"}</text>
    <line x1="${cx}" y1="32" x2="${cx + wCol * 2}" y2="32" stroke="#111827" stroke-width="2.2"/>
    <line x1="${cx + wCol}" y1="26" x2="${cx + wCol}" y2="${wcTop + wcH + 14}" stroke="#111827" stroke-width="2.2"/>

    <rect x="${cx + 3}" y="${wcTop}" width="${wCol - 6}" height="${Math.min(wcH - 30, cArH)}" rx="5" fill="#E2E8F0" stroke="#64748B"/>
    <text x="${cx + wCol / 2}" y="${wcTop + Math.min(wcH - 30, cArH) / 2 - 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1E293B">매출채권</text>
    <text x="${cx + wCol / 2}" y="${wcTop + Math.min(wcH - 30, cArH) / 2 + 11}" text-anchor="middle" font-size="11.5" font-weight="800" fill="#111827">${fmtJo(c.receivables)}</text>

    <rect x="${cx + 3}" y="${wcTop + Math.min(wcH - 30, cArH) + 3}" width="${wCol - 6}" height="${Math.min(54, cInvH)}" rx="5" fill="#CBD5E1" stroke="#64748B"/>
    <text x="${cx + wCol / 2}" y="${wcTop + Math.min(wcH - 30, cArH) + 18}" text-anchor="middle" font-size="10" font-weight="700" fill="#1E293B">재고 ${fmtJo(c.inventory)}</text>

    <rect x="${cx + wCol + 3}" y="${wcTop}" width="${wCol - 6}" height="${Math.min(wcH - 52, cApH)}" rx="5" fill="#F8FAFC" stroke="#94A3B8"/>
    <text x="${cx + wCol * 1.5}" y="${wcTop + Math.min(wcH - 52, cApH) / 2 - 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#334155">매입채무</text>
    <text x="${cx + wCol * 1.5}" y="${wcTop + Math.min(wcH - 52, cApH) / 2 + 11}" text-anchor="middle" font-size="11.5" font-weight="800" fill="#111827">${fmtJo(c.payables)}</text>

    <!-- Dashed baseline & NWC change indicator (hand-drawn sketch!) -->
    <line x1="${cx + wCol + 3}" y1="${wcTop + Math.min(wcH - 52, cApH) + 12}" x2="${cx + wCol * 2 - 3}" y2="${wcTop + Math.min(wcH - 52, cApH) + 12}" stroke="${deltaColor}" stroke-width="1.3" stroke-dasharray="4 3"/>
    <rect x="${cx + wCol + 3}" y="${wcTop + Math.min(wcH - 52, cApH) + 16}" width="${wCol - 6}" height="42" rx="5" fill="${delta > 0 ? "#FFF1F2" : "#F0FDFA"}" stroke="${deltaColor}"/>
    <text x="${cx + wCol * 1.5}" y="${wcTop + Math.min(wcH - 52, cApH) + 32}" text-anchor="middle" font-size="10" font-weight="700" fill="${deltaColor}">운전자본 ${delta > 0 ? "↑" : "↓"}</text>
    <text x="${cx + wCol * 1.5}" y="${wcTop + Math.min(wcH - 52, cApH) + 48}" text-anchor="middle" font-size="11.5" font-weight="800" fill="#111827">${fmtJo(c.nwc)}</text>

    <!-- Footer insight bar -->
    <rect x="18" y="254" width="474" height="24" rx="12" fill="${delta > 0 ? "#FFF1F2" : "#F0FDFA"}" stroke="${deltaColor}" stroke-opacity="0.35"/>
    <text x="255" y="270" text-anchor="middle" font-size="11" font-weight="700" fill="${deltaColor}">${deltaText}</text>
  </svg>`;
  // Footer insight bar
  document.getElementById("svgWorkingCapital").innerHTML = wcSvg;

  // Render the 5 additional studio diagrams
  renderSankey(d);
  renderCccTimeline(d);
  renderCapAlloc(d);
  renderDupont(d);
  renderE2eTree(d);
}

function renderSankey(d) {
  const inc = d.L1_financials?.income_statement || {};
  const segs = (d.L2_segments?.segments || []).filter((s) => (s.revenue_3m || 0) > 0);
  const rev3m = inc.revenue_3m || 1;
  const op3m = Math.max(0, inc.operating_income_3m || 0);
  const cost3m = Math.max(0, inc.operating_cost_3m || (rev3m - op3m));
  const ni3m = Math.max(0, inc.net_income_3m || 0);
  const nonOpTax = Math.max(0, op3m - ni3m);

  // Left nodes: L2 segments (scaled proportionally to center revenue)
  const segSum = segs.reduce((a, s) => a + (s.revenue_3m || 0), 0) || rev3m;
  const leftNodes = segs.length
    ? segs.map((s) => ({ name: s.name, val: s.revenue_3m, pct: Math.round((s.revenue_3m / segSum) * 100) }))
    : [{ name: "전사 매출", val: rev3m, pct: 100 }];

  // Right nodes: Cost items (detailed if available, else single Operating Cost) + Operating Income
  const detailedCosts = (inc.cost_breakdown_3m || []).slice(0, 5);
  const detailedSum = detailedCosts.reduce((a, c) => a + c.amount, 0);
  const rightNodes = [];
  if (detailedCosts.length >= 3) {
    detailedCosts.forEach((c) => rightNodes.push({ name: c.name, val: c.amount, color: "#94A3B8", fill: "#F1F5F9" }));
    if (cost3m > detailedSum) {
      rightNodes.push({ name: "기타영업비용", val: cost3m - detailedSum, color: "#CBD5E1", fill: "#F8FAFC" });
    }
  } else {
    rightNodes.push({ name: "영업비용", val: cost3m, color: "#94A3B8", fill: "#F1F5F9" });
  }
  rightNodes.push({ name: "영업이익", val: op3m, color: "#0F766E", fill: "#F0FDFA", isProfit: true });

  const W = 940, H = 310, topPad = 24, usableH = 250;
  const xL = 12, wBox = 148, xC = 350, wC = 150, xR = 670, wR = 146;

  // Build proportional vertical layouts
  let yL = topPad;
  const lRects = leftNodes.map((n) => {
    const h = Math.max(24, (n.val / segSum) * (usableH - (leftNodes.length - 1) * 6));
    const r = { ...n, x: xL, y: yL, h };
    yL += h + 6;
    return r;
  });

  const cY = topPad + 10, cH = usableH - 20;
  const rTotal = rightNodes.reduce((a, n) => a + n.val, 0) || rev3m;
  let yR = topPad;
  const rRects = rightNodes.map((n) => {
    const h = Math.max(24, (n.val / rTotal) * (usableH - (rightNodes.length - 1) * 6));
    const r = { ...n, x: xR, y: yR, h };
    yR += h + 6;
    return r;
  });

  const ribbon = (x1, y1a, y1b, x2, y2a, y2b, fill, opacity = 0.25) => {
    const mx = (x1 + x2) / 2;
    return `<path d="M ${x1} ${y1a} C ${mx} ${y1a}, ${mx} ${y2a}, ${x2} ${y2a} L ${x2} ${y2b} C ${mx} ${y2b}, ${mx} ${y1b}, ${x1} ${y1b} Z" fill="${fill}" fill-opacity="${opacity}"/>`;
  };

  let svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;

  // Left -> Center ribbons
  let curCY = cY;
  lRects.forEach((lr) => {
    const sliceH = (lr.val / segSum) * cH;
    svg += ribbon(lr.x + wBox, lr.y, lr.y + lr.h, xC, curCY, curCY + sliceH, "#64748B", 0.18);
    curCY += sliceH;
  });

  // Center -> Right ribbons
  curCY = cY;
  rRects.forEach((rr) => {
    const sliceH = (rr.val / rTotal) * cH;
    svg += ribbon(xC + wC, curCY, curCY + sliceH, rr.x, rr.y, rr.y + rr.h, rr.isProfit ? "#0F766E" : "#94A3B8", rr.isProfit ? 0.28 : 0.20);
    curCY += sliceH;
  });

  // Draw Left Nodes
  lRects.forEach((lr) => {
    svg += `
      <rect x="${lr.x}" y="${lr.y}" width="${wBox}" height="${lr.h}" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/>
      <rect x="${lr.x}" y="${lr.y}" width="5" height="${lr.h}" rx="2" fill="#475569"/>
      <text x="${lr.x + 12}" y="${lr.y + lr.h / 2 + 4}" font-size="11.5" font-weight="700" fill="#1E293B">${lr.name} ${fmtJo(lr.val)}</text>
    `;
  });

  // Center Node (Consolidated Revenue)
  svg += `
    <rect x="${xC}" y="${cY}" width="${wC}" height="${cH}" rx="10" fill="#1E293B"/>
    <text x="${xC + wC / 2}" y="${cY + cH / 2 - 14}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#CBD5E1">3Q 연결 영업수익</text>
    <text x="${xC + wC / 2}" y="${cY + cH / 2 + 10}" text-anchor="middle" font-size="20" font-weight="800" fill="#FFFFFF">${fmtJo(rev3m)}</text>
    <text x="${xC + wC / 2}" y="${cY + cH / 2 + 30}" text-anchor="middle" font-size="10.5" fill="#94A3B8">OPM ${inc.operating_margin_3m_pct ?? "-"}%</text>
  `;

  // Right Nodes + Net Income callout
  rRects.forEach((rr) => {
    const txtColor = rr.isProfit ? "#0F766E" : "#334155";
    svg += `
      <rect x="${rr.x}" y="${rr.y}" width="${wR}" height="${rr.h}" rx="6" fill="${rr.fill}" stroke="${rr.color}" stroke-width="1.2"/>
      <text x="${rr.x + 10}" y="${rr.y + rr.h / 2 + 4}" font-size="11.5" font-weight="700" fill="${txtColor}">${rr.name} ${fmtJo(rr.val)}</text>
    `;
    if (rr.isProfit && ni3m > 0) {
      svg += `
        <line x1="${rr.x + wR}" y1="${rr.y + rr.h / 2}" x2="${rr.x + wR + 18}" y2="${rr.y + rr.h / 2}" stroke="#0F766E" stroke-width="1.5"/>
        <rect x="${rr.x + wR + 18}" y="${rr.y - 8}" width="102" height="${Math.max(40, rr.h + 16)}" rx="6" fill="#0F766E"/>
        <text x="${rr.x + wR + 69}" y="${rr.y + rr.h / 2 - 4}" text-anchor="middle" font-size="10" font-weight="600" fill="#CCFBF1">분기순이익</text>
        <text x="${rr.x + wR + 69}" y="${rr.y + rr.h / 2 + 12}" text-anchor="middle" font-size="12.5" font-weight="800" fill="#FFFFFF">${fmtJo(ni3m)}</text>
      `;
    }
  });

  // Column Labels
  svg += `
    <text x="${xL + wBox / 2}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">사업부문 유입 (L2)</text>
    <text x="${xC + wC / 2}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">전사 매출 (L1)</text>
    <text x="${xR + wR / 2}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">비용 유출 &amp; 이익 잔여</text>
  </svg>`;
  document.getElementById("svgSankey").innerHTML = svg;
}

function renderCccTimeline(d) {
  const ccc = d.L1_financials?.ccc_metrics || { dio_days: 0, dso_days: 0, dpo_days: 0, ccc_days: 0, prior_ccc_days: 0, ccc_delta_days: 0 };
  const maxDays = Math.max(ccc.dio_days + ccc.dso_days, ccc.dpo_days, 30);
  const x0 = 24, barMaxW = 420;
  const px = (days) => Math.max(24, Math.round((Math.max(0, days) / maxDays) * barMaxW));

  const wDio = Math.max(66, px(ccc.dio_days));
  const wDso = Math.min(barMaxW - wDio - 6, px(ccc.dso_days));
  const wDpo = px(ccc.dpo_days);
  const delta = ccc.ccc_delta_days || 0;
  const deltaColor = delta > 0 ? "#BE123C" : "#0F766E";

  const svg = `<svg viewBox="0 0 490 250" xmlns="http://www.w3.org/2000/svg">
    <!-- Top Operating Cycle: DIO + DSO -->
    <text x="${x0}" y="22" font-size="11.5" font-weight="700" fill="#1E293B">영업사이클 (투입 → 판매 → 매출채권 회수): ${(ccc.dio_days + ccc.dso_days).toFixed(1)}일</text>

    <rect x="${x0}" y="32" width="${wDio}" height="38" rx="6" fill="#CBD5E1" stroke="#94A3B8"/>
    <text x="${x0 + wDio / 2}" y="55" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1E293B">재고 ${ccc.dio_days}일</text>

    <rect x="${x0 + wDio + 3}" y="32" width="${wDso}" height="38" rx="6" fill="#334155"/>
    <text x="${x0 + wDio + 3 + wDso / 2}" y="55" text-anchor="middle" font-size="11" font-weight="700" fill="#FFFFFF">매출채권 회수(DSO) ${ccc.dso_days}일</text>

    <!-- Bottom Payables Deferral: DPO -->
    <text x="${x0}" y="102" font-size="11.5" font-weight="700" fill="#475569">매입채무 지급 유예(DPO): ${ccc.dpo_days}일 (공급자 신용 활용)</text>
    <rect x="${x0}" y="112" width="${wDpo}" height="36" rx="6" fill="#F0FDFA" stroke="#0F766E" stroke-width="1.2"/>
    <text x="${x0 + wDpo / 2}" y="134" text-anchor="middle" font-size="11" font-weight="700" fill="#0F766E">매입채무(DPO) ${ccc.dpo_days}일</text>

    <!-- Net Cash Conversion Cycle Result Box -->
    <rect x="${x0}" y="170" width="442" height="62" rx="10" fill="#FFFFFF" stroke="#CBD5E1"/>
    <text x="${x0 + 16}" y="195" font-size="11.5" font-weight="700" fill="#64748B">순 현금전환주기 (CCC = DIO + DSO - DPO)</text>
    <text x="${x0 + 16}" y="220" font-size="20" font-weight="800" fill="#111827">${ccc.ccc_days}일</text>
    <text x="${x0 + 120}" y="218" font-size="12" font-weight="700" fill="${deltaColor}">
      (전기말 ${ccc.prior_ccc_days}일 대비 ${delta >= 0 ? "+" : ""}${delta}일 ${delta > 0 ? "· 현금회수 지연" : "· 현금회수 단축"})
    </text>
  </svg>`;
  document.getElementById("svgCccTimeline").innerHTML = svg;
}

function renderCapAlloc(d) {
  const cf = d.L1_financials?.cash_flow_ytd || {};
  const rd = d.L3_rd_expense || {};
  const ocf = Math.max(1, cf.operating_cf || 1);
  const invest = Math.abs(cf.investing_cf || 0);
  const divPaid = Math.abs(cf.dividends_paid || 0);
  const otherFin = (cf.financing_cf || 0) + divPaid; // 배당을 뺀 재무활동: 음수면 순상환, 양수면 순유입
  const rdYtd = rd.total_2026_ytd_krw_m || 0;

  const pipes = [
    { label: "투자활동 (CAPEX · M&A 등)", val: invest, pct: Math.round((invest / ocf) * 100), color: "#334155" },
    { label: "주주환원 (배당금 지급)", val: divPaid, pct: Math.round((divPaid / ocf) * 100), color: "#0F766E" },
    { label: otherFin > 0 ? "차입 등 순유입 (들어온 돈)" : "차입 상환 및 기타 재무", val: Math.abs(otherFin), pct: Math.round((Math.abs(otherFin) / ocf) * 100), color: "#64748B" },
    { label: "미래 R&D 투자 (비용·자산화 포함)", val: rdYtd, pct: Math.round((rdYtd / ocf) * 100), color: "#94A3B8" },
  ];

  const maxV = Math.max(ocf, ...pipes.map((p) => p.val), 1);
  let svg = `<svg viewBox="0 0 540 250" xmlns="http://www.w3.org/2000/svg">
    <!-- Source Box: OCF -->
    <rect x="14" y="28" width="118" height="190" rx="10" fill="#1E293B"/>
    <text x="73" y="102" text-anchor="middle" font-size="11" font-weight="600" fill="#CBD5E1">영업현금흐름</text>
    <text x="73" y="122" text-anchor="middle" font-size="11" font-weight="600" fill="#CBD5E1">(OCF 1~3Q)</text>
    <text x="73" y="150" text-anchor="middle" font-size="18" font-weight="800" fill="#FFFFFF">${fmtJo(ocf)}</text>
  `;

  pipes.forEach((p, i) => {
    const y = 26 + i * 52;
    const barW = Math.max(24, Math.round((p.val / maxV) * 165));
    svg += `
      <path d="M 132 123 C 160 123, 160 ${y + 20}, 190 ${y + 20}" fill="none" stroke="${p.color}" stroke-width="2.2" stroke-opacity="0.55"/>
      <text x="196" y="${y + 13}" font-size="11" font-weight="700" fill="#334155">${p.label}</text>
      <rect x="196" y="${y + 19}" width="${barW}" height="18" rx="4" fill="${p.color}"/>
      <text x="${196 + barW + 8}" y="${y + 32}" font-size="11.5" font-weight="800" fill="#111827">${fmtJo(p.val)} (OCF의 ${p.pct}%)</text>
    `;
  });

  svg += `</svg>`;
  document.getElementById("svgCapAlloc").innerHTML = svg;
}

function renderDupont(d) {
  const dp = d.L1_financials?.dupont_roe || {};
  const inc = d.L1_financials?.income_statement || {};
  const bs = d.L1_financials?.balance_sheet || {};

  const svg = `<svg viewBox="0 0 920 270" xmlns="http://www.w3.org/2000/svg">
    <!-- Level 0: ROE -->
    <rect x="355" y="12" width="210" height="62" rx="10" fill="#1E293B"/>
    <text x="460" y="34" text-anchor="middle" font-size="11.5" font-weight="600" fill="#CBD5E1">연율화 ROE (자기자본이익률)</text>
    <text x="460" y="61" text-anchor="middle" font-size="24" font-weight="800" fill="#FFFFFF">${dp.roe_annualized_pct ?? "-"}%</text>

    <!-- Connectors -->
    <path d="M 460 74 L 460 96 M 155 96 L 765 96 M 155 96 L 155 114 M 460 96 L 460 114 M 765 96 L 765 114" fill="none" stroke="#64748B" stroke-width="1.8"/>
    <circle cx="308" cy="148" r="13" fill="#F1F5F9" stroke="#CBD5E1"/><text x="308" y="153" text-anchor="middle" font-size="14" font-weight="800" fill="#334155">×</text>
    <circle cx="612" cy="148" r="13" fill="#F1F5F9" stroke="#CBD5E1"/><text x="612" y="153" text-anchor="middle" font-size="14" font-weight="800" fill="#334155">×</text>

    <!-- Branch 1: Net Margin -->
    <rect x="35" y="114" width="240" height="72" rx="10" fill="#F0FDFA" stroke="#0F766E" stroke-width="1.4"/>
    <text x="155" y="136" text-anchor="middle" font-size="12" font-weight="700" fill="#0F766E">1. 순이익률 (수익성)</text>
    <text x="155" y="164" text-anchor="middle" font-size="22" font-weight="800" fill="#111827">${dp.net_margin_pct ?? "-"}%</text>
    <text x="155" y="210" text-anchor="middle" font-size="11" fill="#4B5563">누적 순이익 ${fmtJo(inc.net_income_ytd)} ÷ 매출 ${fmtJo(inc.revenue_ytd)}</text>
    <text x="155" y="227" text-anchor="middle" font-size="10.5" fill="#6B7280">영업이익률(누적) ${inc.operating_margin_ytd_pct ?? "-"}%</text>

    <!-- Branch 2: Asset Turnover -->
    <rect x="340" y="114" width="240" height="72" rx="10" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.4"/>
    <text x="460" y="136" text-anchor="middle" font-size="12" font-weight="700" fill="#334155">2. 총자산회전율 (자산효율)</text>
    <text x="460" y="164" text-anchor="middle" font-size="22" font-weight="800" fill="#111827">${dp.asset_turnover ?? "-"}회</text>
    <text x="460" y="210" text-anchor="middle" font-size="11" fill="#4B5563">연율화 매출 ÷ 총자산 ${fmtJo(bs.total_assets)}</text>
    <text x="460" y="227" text-anchor="middle" font-size="10.5" fill="#6B7280">연율화 ROA = ${dp.roa_annualized_pct ?? "-"}%</text>

    <!-- Branch 3: Equity Multiplier -->
    <rect x="645" y="114" width="240" height="72" rx="10" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.4"/>
    <text x="765" y="136" text-anchor="middle" font-size="12" font-weight="700" fill="#334155">3. 재무레버리지 (자본승수)</text>
    <text x="765" y="164" text-anchor="middle" font-size="22" font-weight="800" fill="#111827">${dp.equity_multiplier ?? "-"}배</text>
    <text x="765" y="210" text-anchor="middle" font-size="11" fill="#4B5563">총자산 ${fmtJo(bs.total_assets)} ÷ 자본총계 ${fmtJo(bs.total_equity)}</text>
    <text x="765" y="227" text-anchor="middle" font-size="10.5" fill="#6B7280">부채비율 ${bs.total_equity ? Math.round((bs.total_liabilities / bs.total_equity) * 100) : "-"}%</text>
  </svg>`;
  document.getElementById("svgDupont").innerHTML = svg;
}

function renderE2eTree(d) {
  const segs = (d.L2_segments?.segments || []).slice(0, 5);
  const subs = (d.L25_subsidiaries || []).slice(0, 6);
  const themes = (d.AI_insights?.strategic_themes || []).slice(0, 4);
  const orders = (d.L4_order_projects || []).slice(0, 3);

  const l4Nodes = [
    ...orders.map((o) => ({ label: o.title.slice(0, 18), sub: `수주 ${fmtJo(o.total_contract_krw_m)}`, isOrder: true })),
    ...themes.map((t) => ({ label: t.theme, sub: `${t.financial_impact || "전략"} · ${t.key_projects?.length || 0}개 핵심`, isOrder: false })),
  ].slice(0, 6);

  const W = 940, H = 320;
  const colX = [14, 210, 440, 685];
  const colW = [150, 180, 195, 240];

  let svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">
    <text x="${colX[0] + colW[0] / 2}" y="18" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">L1 전사</text>
    <text x="${colX[1] + colW[1] / 2}" y="18" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">L2 사업부문</text>
    <text x="${colX[2] + colW[2] / 2}" y="18" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">L2.5 주요 자회사</text>
    <text x="${colX[3] + colW[3] / 2}" y="18" text-anchor="middle" font-size="11" font-weight="700" fill="#64748B">L4 수주 · 전략 테마</text>
  `;

  // Root L1 Node
  const rootY = 120, rootH = 82;
  svg += `
    <rect x="${colX[0]}" y="${rootY}" width="${colW[0]}" height="${rootH}" rx="10" fill="#1E293B"/>
    <text x="${colX[0] + colW[0] / 2}" y="${rootY + 28}" text-anchor="middle" font-size="14" font-weight="800" fill="#FFFFFF">${d.company.name}</text>
    <text x="${colX[0] + colW[0] / 2}" y="${rootY + 49}" text-anchor="middle" font-size="11" fill="#CBD5E1">매출 ${fmtJo(d.L1_financials?.income_statement?.revenue_3m)}</text>
    <text x="${colX[0] + colW[0] / 2}" y="${rootY + 67}" text-anchor="middle" font-size="11" fill="#99F6E4">OP ${fmtJo(d.L1_financials?.income_statement?.operating_income_3m)}</text>
  `;

  // L2 Segments
  const segYs = [];
  const segStep = Math.min(54, Math.floor(270 / Math.max(1, segs.length)));
  segs.forEach((s, i) => {
    const y = 34 + i * segStep;
    const h = Math.min(44, segStep - 8);
    segYs.push({ name: s.name, cy: y + h / 2 });
    svg += `<path d="M ${colX[0] + colW[0]} ${rootY + rootH / 2} C ${colX[0] + colW[0] + 24} ${rootY + rootH / 2}, ${colX[1] - 24} ${y + h / 2}, ${colX[1]} ${y + h / 2}" fill="none" stroke="#94A3B8" stroke-width="1.4"/>`;
    svg += `
      <rect x="${colX[1]}" y="${y}" width="${colW[1]}" height="${h}" rx="7" fill="#FFFFFF" stroke="#CBD5E1"/>
      <text x="${colX[1] + 10}" y="${y + 18}" font-size="11.5" font-weight="700" fill="#111827">${s.name}</text>
      <text x="${colX[1] + 10}" y="${y + 34}" font-size="10" fill="#4B5563">매출 ${fmtJo(s.revenue_3m)} · OP ${fmtJo(s.operating_income_3m)}</text>
    `;
  });

  // L2.5 Subsidiaries (or placeholder if none)
  const subList = subs.length ? subs : [{ entity: "부문별 통합 공시", parent_segment: segs[0]?.name || "", revenue_2026_ytd: null }];
  const subStep = Math.min(46, Math.floor(276 / Math.max(1, subList.length)));
  const subYs = [];
  subList.forEach((sub, i) => {
    const y = 32 + i * subStep;
    const h = Math.min(38, subStep - 6);
    subYs.push({ cy: y + h / 2 });
    const parent = segYs.find((s) => s.name === sub.parent_segment) || segYs[Math.min(i, segYs.length - 1)] || { cy: 160 };
    svg += `<path d="M ${colX[1] + colW[1]} ${parent.cy} C ${colX[1] + colW[1] + 24} ${parent.cy}, ${colX[2] - 24} ${y + h / 2}, ${colX[2]} ${y + h / 2}" fill="none" stroke="#CBD5E1" stroke-width="1.3"/>`;
    svg += `
      <rect x="${colX[2]}" y="${y}" width="${colW[2]}" height="${h}" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>
      <text x="${colX[2] + 10}" y="${y + 16}" font-size="11" font-weight="700" fill="#1E293B">${sub.entity.slice(0, 14)}</text>
      <text x="${colX[2] + 10}" y="${y + 30}" font-size="9.5" fill="#64748B">${sub.revenue_2026_ytd ? "누적 " + fmtJo(sub.revenue_2026_ytd) : "분기보고서 요약"}</text>
    `;
  });

  // L4 Projects & Themes
  const l4Step = Math.min(46, Math.floor(276 / Math.max(1, l4Nodes.length)));
  l4Nodes.forEach((n, i) => {
    const y = 32 + i * l4Step;
    const h = Math.min(38, l4Step - 6);
    const srcY = subYs[Math.min(i, subYs.length - 1)]?.cy || 160;
    svg += `<path d="M ${colX[2] + colW[2]} ${srcY} C ${colX[2] + colW[2] + 24} ${srcY}, ${colX[3] - 24} ${y + h / 2}, ${colX[3]} ${y + h / 2}" fill="none" stroke="${n.isOrder ? "#0F766E" : "#94A3B8"}" stroke-width="1.3" stroke-dasharray="${n.isOrder ? "none" : "4 3"}"/>`;
    svg += `
      <rect x="${colX[3]}" y="${y}" width="${colW[3]}" height="${h}" rx="6" fill="${n.isOrder ? "#F0FDFA" : "#FFFFFF"}" stroke="${n.isOrder ? "#0F766E" : "#CBD5E1"}"/>
      <text x="${colX[3] + 10}" y="${y + 16}" font-size="11" font-weight="700" fill="${n.isOrder ? "#0F766E" : "#1E293B"}">${n.label}</text>
      <text x="${colX[3] + 10}" y="${y + 30}" font-size="9.5" fill="#64748B">${n.sub}</text>
    `;
  });

  svg += `</svg>`;
  document.getElementById("svgE2eTree").innerHTML = svg;
}

function renderWaterfalls(d) {
  const bs = d.L1_financials?.balance_sheet || {};
  const cf = d.L1_financials?.cash_flow_ytd || {};
  const toEokInt = (m) => Math.round((m || 0) / 100);
  const fmtCompact = (v, isTotal) => {
    const abs = Math.abs(v);
    const sign = isTotal ? (v < 0 ? "-" : "") : v >= 0 ? "+" : "-";
    if (abs >= 10000) return `${sign}${(abs / 10000).toFixed(1)}조`;
    return `${sign}${abs.toLocaleString("ko-KR")}억`;
  };

  // --- 1. BS Enterprise Value Waterfall ---
  const ctrlEq = toEokInt(bs.controlling_equity);
  const nci = toEokInt(bs.non_controlling_equity);
  const totalEq = toEokInt(bs.total_equity);
  const netDebt = toEokInt(bs.net_debt);
  const opLiab = toEokInt(bs.operating_liabilities);
  const bizAssets = toEokInt(bs.operating_business_assets);
  const cash = toEokInt(bs.cash_and_equivalents);
  const totalAssets = toEokInt(bs.total_assets);

  const bsSteps = [
    { label: ["지배주주지분", "(주주가치)"], range: [0, ctrlEq], val: ctrlEq, total: true, color: "#334155" },
    { label: ["+ 비지배지분", ""], range: [ctrlEq, totalEq], val: nci, total: false, color: "#94A3B8" },
    { label: ["= 자본총계", "(총 주주가치)"], range: [0, totalEq], val: totalEq, total: true, color: "#1E293B" },
    { label: ["+ 순차입금", "(차입-현금)"], range: [totalEq, totalEq + netDebt], val: netDebt, total: false, color: "#94A3B8" },
    { label: ["+ 영업부채", "(기타부채)"], range: [totalEq + netDebt, bizAssets], val: opLiab, total: false, color: "#CBD5E1" },
    { label: ["= 사업가치", "(순투하자본)"], range: [0, bizAssets], val: bizAssets, total: true, color: "#0F766E" },
    { label: ["+ 보유현금", "(현금성자산)"], range: [bizAssets, totalAssets], val: cash, total: false, color: "#94A3B8" },
    { label: ["= 기업규모", "(BS 자산총계)"], range: [0, totalAssets], val: totalAssets, total: true, color: "#111827" },
  ];

  if (bsWaterfallChart) bsWaterfallChart.destroy();
  const bsCtx = document.getElementById("bsWaterfallChart").getContext("2d");
  bsWaterfallChart = new Chart(bsCtx, {
    type: "bar",
    plugins: [waterfallLabelPlugin],
    data: {
      labels: bsSteps.map((s) => s.label),
      datasets: [
        {
          label: "억원",
          data: bsSteps.map((s) => s.range),
          backgroundColor: bsSteps.map((s) => s.color),
          borderRadius: 6,
          borderSkipped: false,
          _displayLabels: bsSteps.map((s) => fmtCompact(s.val, s.total)),
          _isTotal: bsSteps.map((s) => s.total),
          _labelColors: bsSteps.map((s) => (s.total ? "#1C1C1E" : s.color)),
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      layout: { padding: { top: 22, bottom: 4 } },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const s = bsSteps[ctx.dataIndex];
              const sign = s.total ? (s.val < 0 ? "-" : "") : s.val >= 0 ? "+" : "-";
              return ` ${sign}${Math.abs(s.val).toLocaleString("ko-KR")}억 (누적 ${s.range[1].toLocaleString("ko-KR")}억)`;
            },
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          suggestedMax: totalAssets * 1.12,
          ticks: { callback: (v) => `${(v / 10000).toFixed(0)}조` },
          grid: { color: "rgba(0,0,0,0.05)" },
        },
        x: { grid: { display: false }, ticks: { font: { size: 10 } } },
      },
    },
  });

  document.getElementById("bsBreakdownChips").innerHTML = `
    <span class="wf-chip">${termBadge("ppe", "유형자산")} <strong>${fmtEok(bs.ppe)}</strong></span>
    <span class="wf-chip">${termBadge("inv_prop", "투자부동산")} <strong>${fmtEok(bs.investment_property)}</strong></span>
    <span class="wf-chip">${termBadge("intangible", "무형자산")} <strong>${fmtEok(bs.intangible_assets)}</strong></span>
    <span class="wf-chip">${termBadge("net_debt", "총차입금(리스부채 제외)")} <strong>${fmtEok(bs.total_debt)}</strong></span>
    <span class="wf-chip">${termBadge("nwc", "순운전자본")} <strong>${fmtEok(d.L1_financials?.working_capital?.current?.nwc)}</strong></span>
  `;

  // --- 2. Operating Income -> Cash Flow Waterfall (YTD) ---
  const opYtd = toEokInt(cf.operating_income_ytd);
  const nonCash = toEokInt(cf.non_cash_and_wc_adj);
  const ocf = toEokInt(cf.operating_cf);
  const icf = toEokInt(cf.investing_cf);
  const fcf = toEokInt(cf.free_cf_est);
  const finCf = toEokInt(cf.financing_cf);
  const netCash = toEokInt(cf.net_cash_change);

  const cfSteps = [
    { label: ["영업이익", "(1~3Q 누적)"], range: [0, opYtd], val: opYtd, total: true, color: "#334155" },
    { label: ["비현금·WC", "(감가상각 등)"], range: [opYtd, ocf], val: nonCash, total: false, color: nonCash >= 0 ? "#0F766E" : "#BE123C" },
    { label: ["= 영업현금", "(OCF)"], range: [0, ocf], val: ocf, total: true, color: "#1E293B" },
    { label: ["투자활동", "(CAPEX 등)"], range: [ocf, fcf], val: icf, total: false, color: icf >= 0 ? "#0F766E" : "#BE123C" },
    { label: ["= 잉여현금", "(FCF 추정)"], range: [0, fcf], val: fcf, total: true, color: "#334155" },
    { label: ["재무활동", "(배당·차입)"], range: [fcf, fcf + finCf], val: finCf, total: false, color: finCf >= 0 ? "#0F766E" : "#BE123C" },
    { label: ["환율 등", "(환산·재분류)"], range: [fcf + finCf, netCash], val: toEokInt(cf.fx_and_other), total: false, minor: true, color: netCash >= fcf + finCf ? "#0F766E" : "#BE123C" },
    { label: ["= 순현금증감", "(3Q 누적)"], range: [0, netCash], val: netCash, total: true, color: "#111827" },
  ];

  const allCfVals = cfSteps.flatMap((s) => s.range);
  const cfMax = Math.max(...allCfVals, 1000) * 1.18;
  const cfMin = Math.min(...allCfVals, 0) * 1.28;

  if (cfWaterfallChart) cfWaterfallChart.destroy();
  const cfCtx = document.getElementById("cfWaterfallChart").getContext("2d");
  cfWaterfallChart = new Chart(cfCtx, {
    type: "bar",
    plugins: [waterfallLabelPlugin],
    data: {
      labels: cfSteps.map((s) => s.label),
      datasets: [
        {
          label: "억원",
          data: cfSteps.map((s) => s.range),
          backgroundColor: cfSteps.map((s) => s.color),
          borderRadius: 6,
          borderSkipped: false,
          _displayLabels: cfSteps.map((s) => (s.minor && cfCtx.canvas.clientWidth < 420 ? "" : fmtCompact(s.val, s.total))),
          _isTotal: cfSteps.map((s) => s.total),
          _labelColors: cfSteps.map((s) => (s.total ? "#1C1C1E" : s.color)),
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      layout: { padding: { top: 22, bottom: 18 } },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const s = cfSteps[ctx.dataIndex];
              const sign = s.total ? (s.val < 0 ? "-" : "") : s.val >= 0 ? "+" : "-";
              return ` ${sign}${Math.abs(s.val).toLocaleString("ko-KR")}억`;
            },
          },
        },
      },
      scales: {
        y: {
          suggestedMin: cfMin,
          suggestedMax: cfMax,
          ticks: { callback: (v) => `${v.toLocaleString("ko-KR")}억` },
          grid: { color: "rgba(0,0,0,0.05)" },
        },
        x: { grid: { display: false }, ticks: { font: { size: 10 } } },
      },
    },
  });

  document.getElementById("cfBreakdownChips").innerHTML = `
    <span class="wf-chip">${termBadge("ocf", "OCF(영업현금)")} <strong>${fmtEok(cf.operating_cf)}</strong></span>
    <span class="wf-chip">${termBadge("icf", "ICF(투자활동)")} <strong>${fmtEok(cf.investing_cf)}</strong></span>
    <span class="wf-chip">${termBadge("fcf", "FCF(잉여현금)")} <strong style="color:${fcf >= 0 ? "var(--green)" : "var(--red)"}">${fmtEok(cf.free_cf_est)}</strong></span>
    <span class="wf-chip">${termBadge("fin_cf", "배당금지급")} <strong>${fmtEok(cf.dividends_paid)}</strong></span>
    <span class="wf-chip">순현금증감 <strong>${fmtEok(cf.net_cash_change)}</strong></span>
  `;
}

function renderAI(d) {
  const ai = d.AI_insights || {};
  const list = document.getElementById("aiBriefList");
  list.innerHTML = (ai.executive_brief || []).map((line) => `<li>${line}</li>`).join("");

  const themes = ai.strategic_themes || [];
  const chips = document.getElementById("themeChips");
  chips.innerHTML = themes
    .map(
      (t) =>
        `<span class="impact-tag ${t.financial_impact || ""}" title="${t.summary || ""}">#${t.theme}</span>`
    )
    .join("");
}

function renderL1(d) {
  const inc = d.L1_financials.income_statement;
  const bs = d.L1_financials.balance_sheet;
  const grid = document.getElementById("l1KpiGrid");
  grid.innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">${termBadge("revenue", "3Q 연결 영업수익(매출)")}</div>
      <div class="kpi-value">${fmtEok(inc.revenue_3m)}</div>
      <div class="kpi-sub">누적 ${fmtEok(inc.revenue_ytd)}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">${termBadge("op_income", "3Q 영업이익")}</div>
      <div class="kpi-value" style="color:var(--blue)">${fmtEok(inc.operating_income_3m)}</div>
      <div class="kpi-sub">누적 ${fmtEok(inc.operating_income_ytd)}</div>
      ${Impact.why("oi")}
    </div>
    <div class="kpi-card">
      <div class="kpi-label">${termBadge("opm", "영업이익률 (OPM)")}</div>
      <div class="kpi-value">${inc.operating_margin_3m_pct ?? "-"}%</div>
      <div class="kpi-sub">${termBadge("net_income", "분기순이익")} ${fmtEok(inc.net_income_3m)}</div>
      ${Impact.why("ni", "순이익은 왜 변했나")}
    </div>
    <div class="kpi-card">
      <div class="kpi-label">${termBadge("assets", "자산총계")} / ${termBadge("equity", "자본총계")}</div>
      <div class="kpi-value">${fmtEok(bs.total_assets)}</div>
      <div class="kpi-sub">자본 ${fmtEok(bs.total_equity)} · ${termBadge("roe", "ROE")} ${Impact.latest() ? `${Impact.latest().roe.toFixed(2)}% (최근 4개 분기)` : `${d.L1_financials?.dupont_roe?.roe_annualized_pct ?? "-"}%`}</div>
      ${Impact.why("ROE", "ROE는 왜 변했나")}
    </div>
  `;

  // Chart 1: Income Breakdown
  if (incomeChart) incomeChart.destroy();
  const ctx1 = document.getElementById("l1IncomeChart").getContext("2d");
  incomeChart = new Chart(ctx1, {
    type: "bar",
    data: {
      labels: ["영업수익(매출)", "영업비용", "영업이익"],
      datasets: [
        {
          label: "3Q (억원)",
          data: [
            Math.round((inc.revenue_3m || 0) / 100),
            Math.round((inc.operating_cost_3m || 0) / 100),
            Math.round((inc.operating_income_3m || 0) / 100),
          ],
          backgroundColor: ["#334155", "#CBD5E1", "#0F766E"],
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, grid: { color: "rgba(0,0,0,0.05)" } }, x: { grid: { display: false } } },
    },
  });

  // Chart 2: L2 Segment Operating Income
  if (segmentChart) segmentChart.destroy();
  const segs = d.L2_segments?.segments || [];
  const ctx2 = document.getElementById("l2SegmentChart").getContext("2d");
  segmentChart = new Chart(ctx2, {
    type: "bar",
    data: {
      labels: segs.map((s) => s.name),
      datasets: [
        {
          label: "영업이익 (억원)",
          data: segs.map((s) => Math.round((s.operating_income_3m || 0) / 100)),
          backgroundColor: segs.map((s) => (segOpChange(s) > 0 ? "#0F766E" : "#64748B")),
          borderRadius: 6,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { beginAtZero: true, grid: { color: "rgba(0,0,0,0.05)" } }, y: { grid: { display: false } } },
    },
  });
}

// 전년 같은 분기보다 영업이익이 늘었는지(비율). 흑자·적자 전환도 부호로 가린다
const segOpChange = (s) => (s.operating_income_3m_prior ? (s.operating_income_3m - s.operating_income_3m_prior) / Math.abs(s.operating_income_3m_prior) : 0);

function renderL2(d) {
  const segs = d.L2_segments?.segments || [];
  document.getElementById("l2Basis").textContent = `3분기(3개월) 기준. ${d.L2_segments?.basis_note || "매출은 부문간 거래 제거 전입니다."}`;
  const drivers = Object.fromEntries((d.AI_insights?.segment_drivers || []).map((x) => [x.segment, x]));
  const grid = document.getElementById("l2SegmentGrid");

  grid.innerHTML = segs
    .map((s) => {
      const drv = drivers[s.name];
      const opChange = segOpChange(s);
      const sig = drv?.signal || (opChange > 0 && s.operating_income_3m > 0 ? "positive" : s.operating_income_3m < 0 || opChange < -0.1 ? "caution" : "neutral");
      const sigLabel = sig === "positive" ? "성장 견인" : sig === "caution" ? "수익성 점검" : "안정/보합";
      const isSel = selectedSegment === s.name;
      return `
        <div class="seg-card ${isSel ? "selected" : ""}" onclick="toggleSegment('${s.name}')">
          <div class="seg-top">
            <span class="seg-name">${s.name}</span>
            <span class="signal-dot sig-${sig}">${sigLabel}</span>
          </div>
          <div style="font-size:11.5px;color:var(--text-secondary);margin-top:4px;">${s.description || drv?.headline || ""}</div>
          <div class="seg-metrics">
            <div>
              <div style="color:var(--text-tertiary);font-size:11px;">매출</div>
              <strong>${fmtEok(s.revenue_3m)}</strong> ${fmtYoY(s.revenue_3m_yoy_pct)}
            </div>
            <div style="text-align:right;">
              <div style="color:var(--text-tertiary);font-size:11px;">영업이익 (OPM ${s.operating_margin_3m_pct ?? "-"}%)</div>
              <strong>${fmtEok(s.operating_income_3m)}</strong> ${fmtYoY(s.operating_income_3m_yoy_pct, s.operating_income_3m_yoy_label)}
            </div>
          </div>
          <div class="im-strip">${Impact.segmentChips(s.name)}</div>
        </div>
      `;
    })
    .join("");
}

window.toggleSegment = (segName) => {
  selectedSegment = selectedSegment === segName ? null : segName;
  renderL2(currentDoc);
  renderL25(currentDoc);
  renderL4(currentDoc);
};

function renderL25(d) {
  const allSubs = d.L25_subsidiaries || [];
  const filtered = selectedSegment ? allSubs.filter((s) => s.parent_segment === selectedSegment) : allSubs;
  document.getElementById("l25FilterLabel").textContent = selectedSegment
    ? `필터 적용: ${selectedSegment} (${filtered.length}개사) · 다시 탭하여 해제`
    : `전체 ${allSubs.length}개 자회사/사업부 (2026 3Q 누적)`;

  const grid = document.getElementById("l25Grid");
  if (!filtered.length) {
    grid.innerHTML = `<div style="font-size:13px;color:var(--text-tertiary);">해당 부문에 매핑된 개별 자회사 매출 표가 없거나 별도 공시되지 않았습니다.</div>`;
    return;
  }

  grid.innerHTML = filtered
    .map((s) => {
      const pace = s.ytd_vs_prev_fy_pct || 0;
      const barW = Math.min(100, Math.max(4, pace));
      const hot = pace >= 100;
      const topItems = (s.breakdown || [])
        .slice(0, 3)
        .map((b) => `${b.category} ${fmtEok(b.rev_2026_ytd)}`)
        .join(" · ");
      return `
        <div class="sub-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
            <strong style="font-size:13.5px;">${s.entity}</strong>
            <span class="impact-tag">${s.parent_segment}</span>
          </div>
          <div style="margin-top:6px;display:flex;justify-content:space-between;align-items:baseline;">
            <span style="font-size:17px;font-weight:800;">${fmtEok(s.revenue_2026_ytd)}</span>
            <span style="font-size:11.5px;font-weight:700;color:${hot ? "#1E8E3E" : "var(--text-secondary)"};">
              전년 연간 대비 ${pace ? pace + "%" : "-"}
            </span>
          </div>
          <div class="progress-track"><div class="progress-fill ${hot ? "hot" : ""}" style="width:${barW}%"></div></div>
          <div style="font-size:11.5px;color:var(--text-secondary);margin-top:7px;">${topItems || "세부 항목 없음"}</div>
        </div>
      `;
    })
    .join("");
}

function renderL3(d) {
  const rd = d.L3_rd_expense || {};
  document.getElementById("rdExpenseSummary").textContent = rd.total_2026_ytd_krw_m
    ? `2026 3Q 누적 R&D 비용 ${fmtEok(rd.total_2026_ytd_krw_m)} (매출 대비 ${rd.ratio_to_rev_2026_ytd_pct}%)`
    : "공시 내 별도 R&D 조직 표 없음";

  const orgs = d.L3_org_units || [];
  const sales = d.L3_sales_orgs || [];
  const grid = document.getElementById("l3OrgGrid");

  if (!orgs.length && !sales.length) {
    grid.innerHTML = `<div style="font-size:13px;color:var(--text-tertiary);">분기보고서 내 세부 팀 조직표가 생략된 기업입니다 (사업보고서에서 확장 추출 예정).</div>`;
    return;
  }

  grid.innerHTML = [
    ...orgs.map(
      (o) => `<div class="org-pill"><strong>${o.division} › ${o.team}</strong><div style="color:var(--text-secondary);font-size:11.5px;">${o.responsibility}</div></div>`
    ),
    ...sales.map(
      (s) => `<div class="org-pill"><strong>${s.entity} › ${s.unit}</strong><div style="color:var(--text-secondary);font-size:11.5px;">영업/현장 조직</div></div>`
    ),
  ].join("");
}

function renderL4(d) {
  const orders = (d.L4_order_projects || []).map((o) => ({ ...o, _kind: "ORDER" }));
  const rds = (d.L4_rd_projects || []).map((r) => ({ ...r, _kind: "RD" }));
  let items = [...orders, ...rds];

  if (selectedSegment) {
    items = items.filter((it) => {
      const seg = (it.parent_segment || it.mapped_segment || "").toLowerCase();
      return seg.includes(selectedSegment.replace("부문", "").toLowerCase());
    });
  }
  if (activeTypeFilter !== "ALL") {
    items = items.filter((it) => it._kind === activeTypeFilter);
  }
  if (activeTagFilter) {
    items = items.filter((it) => (it.impact_tags || []).includes(activeTagFilter));
  }
  if (searchQuery) {
    const q = searchQuery.toLowerCase();
    items = items.filter((it) =>
      `${it.title} ${it.expected_impact || ""} ${it.entity || ""} ${it.mapped_segment || ""}`.toLowerCase().includes(q)
    );
  }

  document.getElementById("l4CountLabel").textContent = `표시 중 ${items.length}건 (수주 ${orders.length} · R&D ${rds.length})`;

  const list = document.getElementById("l4ProjectList");
  if (!items.length) {
    list.innerHTML = `<div style="font-size:13px;color:var(--text-tertiary);">조건에 맞는 프로젝트가 없습니다. 필터를 초기화해 보세요.</div>`;
    return;
  }

  // Render up to 36 cards for snappy mobile performance
  const visible = items.slice(0, 36);
  list.innerHTML = visible
    .map((p, idx) => {
      const isOrder = p._kind === "ORDER";
      const badgeText = isOrder ? `수주 · ${p.entity}` : p.mapped_segment || "R&D";
      const orderBar =
        isOrder && p.progress_pct !== null && p.progress_pct !== undefined
          ? `
            <div style="font-size:12px;display:flex;justify-content:space-between;margin-top:4px;">
              <span>총액 <strong>${fmtEok(p.total_contract_krw_m)}</strong></span>
              <span>잔고 <strong>${fmtEok(p.backlog_krw_m)}</strong> (${p.progress_pct}%)</span>
            </div>
            <div class="progress-track"><div class="progress-fill ${p.progress_pct >= 70 ? "hot" : ""}" style="width:${Math.min(100, p.progress_pct)}%"></div></div>
          `
          : isOrder && p.total_contract_krw_m
          ? `<div style="font-size:12px;margin-top:4px;">계약금액 <strong>${fmtEok(p.total_contract_krw_m)}</strong> (${p.order_date || ""})</div>`
          : "";

      const tagsHtml = (p.impact_tags || [])
        .map((t) => `<span class="impact-tag ${t}">${t}</span>`)
        .join("");

      return `
        <div class="proj-card">
          <div>
            <div class="tag-row" style="margin-bottom:6px;">
              <span class="level-tag" style="background:${isOrder ? "#334155" : "#475569"}">${badgeText}</span>
              ${tagsHtml}
            </div>
            <div class="proj-title">${p.title}</div>
            ${p.expected_impact ? `<div class="proj-desc" style="margin-top:4px;">${p.expected_impact}</div>` : ""}
            ${orderBar}
          </div>
          <button class="cite-btn" data-idx="${idx}">📄 DART 원문 근거 보기 ›</button>
        </div>
      `;
    })
    .join("");

  // Bind citation clicks
  list.querySelectorAll(".cite-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = visible[Number(btn.dataset.idx)];
      const extra =
        p._kind === "ORDER"
          ? `<div><strong>수주총액:</strong> ${fmtEok(p.total_contract_krw_m)} · <strong>잔고:</strong> ${fmtEok(p.backlog_krw_m)}</div>`
          : "";
      openCitation(p.title, p.expected_impact || p.description || "", p.citation, extra);
    });
  });
}

// Event Listeners
document.querySelectorAll("#companySwitcher button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#companySwitcher button").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    loadCompany(btn.dataset.stock);
  });
});

document.querySelectorAll("#deviceSwitcher button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#deviceSwitcher button").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const frame = document.getElementById("appFrame");
    frame.classList.remove("mode-iphone", "mode-ipad", "mode-web");
    frame.classList.add(`mode-${btn.dataset.mode}`);
    setTimeout(() => {
      bsWaterfallChart?.resize();
      cfWaterfallChart?.resize();
      incomeChart?.resize();
      segmentChart?.resize();
      peerRevOpChart?.resize();
      peerCfChart?.resize();
      peerOpmTrendChart?.resize();
      peerOpTrendChart?.resize();
      tsPerfChart?.resize();
      tsBsChart?.resize();
    }, 320);
  });
});

document.getElementById("projSearch").addEventListener("input", (e) => {
  searchQuery = e.target.value.trim();
  renderL4(currentDoc);
});

document.querySelectorAll(".filter-bar .chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    if (chip.dataset.type) {
      activeTypeFilter = chip.dataset.type;
      document.querySelectorAll(".filter-bar .chip[data-type]").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
    } else if (chip.dataset.tag) {
      const t = chip.dataset.tag;
      activeTagFilter = activeTagFilter === t ? null : t;
      document.querySelectorAll(".filter-bar .chip[data-tag]").forEach((c) => c.classList.remove("active"));
      if (activeTagFilter) chip.classList.add("active");
    }
    renderL4(currentDoc);
  });
});

// Studio 5-Tab Switcher
document.querySelectorAll("#studioTabs .studio-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll("#studioTabs .studio-tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".studio-pane").forEach((p) => p.classList.remove("active"));
    tab.classList.add("active");
    const target = document.getElementById(tab.dataset.tab);
    if (target) target.classList.add("active");
  });
});

// Glossary modal events
document.getElementById("openGlossaryBtn").addEventListener("click", () => {
  document.getElementById("glossarySearch").value = "";
  renderGlossaryList("");
  document.getElementById("glossaryModal").classList.add("open");
});
document.getElementById("glossarySearch").addEventListener("input", (e) => {
  renderGlossaryList(e.target.value);
});

// Initial load
loadCompany("030200");
