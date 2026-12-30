// 원인 추적: 사안 → 재무제표 항목 → 경영성과·재무상태 → ROE·ROI를 잇고, 앱의 다른 화면과 양방향으로 연결한다.
// 자료: data/{종목}_impact.json (pipeline/issues/webapp.py). 금액 단위 억원, 손익은 최근 4개 분기 합계.
const Impact = (() => {
  const cache = {};
  let D = null;
  const S = { base: "", target: "", metric: "ROE", issue: "", node: "" };
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = (v) => Math.abs(v).toLocaleString("ko-KR", { maximumFractionDigits: 0 });
  const won = (v) => (Math.abs(v) >= 10000 ? `${(Math.abs(v) / 10000).toFixed(1)}조` : `${num(v)}억`);
  const sign = (v) => (v > 0 ? "+" : v < 0 ? "-" : "");
  const swon = (v) => `${sign(v)}${won(v)}`;
  const pp = (v) => `${sign(v)}${Math.abs(v).toFixed(2)}`;
  const range = (a, b) => (a === b ? pp(a) : `${pp(a)} ~ ${pp(b)}`);
  const full = (p) => `${p.slice(0, 4)}년 ${p.slice(5)}분기`;
  const cut = (s, n) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);
  const RED = "#BE123C", TEAL = "#0F766E", GREY = "#94A3B8";
  const tone = (v) => (v < 0 ? RED : v > 0 ? TEAL : GREY);
  const q = (p) => D.quarters.find((x) => x.period === p);
  const issue = (k) => D.issues.find((i) => i.key === k);
  const claimsOf = (k) => D.claims.filter((c) => c.issue === k);
  // 이전 구간에 있던 이익·비용이 이번 구간에서 빠져 생긴 변화인지. 새로 난 손실로 오해하지 않게 따로 알린다
  const faded = (k) => {
    const cs = claimsOf(k).filter((c) => c.ltm[S.base] !== c.ltm[S.target] && c.amount != null);
    return cs.length > 0 && cs.every((c) => c.ltm[S.base] != null && c.ltm[S.target] != null && Math.abs(c.ltm[S.target]) < Math.abs(c.ltm[S.base])) ? (cs.reduce((n, c) => n + c.amount, 0) > 0 ? "이익" : "비용") : "";
  };
  const pair = () => D.pairs[`${S.base}|${S.target}`];
  const SEAT = { operating: "매출·영업비용", provision: "충당부채", non_operating: "영업외손익", impairment: "유·무형자산 손상", other: "투자(금액 미확인)" };
  const TAB = { operating: "tab-sankey", non_operating: "tab-sankey", provision: "tab-bs", impairment: "tab-bs", other: "tab-ccc" };

  async function get(stock) {
    if (!cache[stock]) {
      const r = await fetch(`data/${stock}_impact.json?t=${Date.now()}`);
      if (!r.ok) throw new Error(`impact ${r.status}`);
      cache[stock] = await r.json();
    }
    return cache[stock];
  }

  async function load(stock) {
    D = null;
    try {
      const d = await get(stock);
      if (stock !== currentStock) return;
      D = d;
    } catch (e) {
      console.warn("원인 추적 자료 없음", e);
    }
    $("sec-impact").style.display = D ? "" : "none";
    Object.assign(S, { issue: "", node: "" });
    if (!D) return;
    S.base = D.base;
    S.target = D.target;
    S.issue = top()?.key || "";
  }

  // 고른 구간에서 지표를 가장 크게 움직인 사안
  function ranked(metric = S.metric) {
    const m = pair()[metric];
    return Object.entries(m.issues).map(([key, r]) => ({ key, ...r, size: Math.max(Math.abs(r.low), Math.abs(r.high)) })).sort((a, b) => b.size - a.size);
  }
  const top = () => ranked()[0];

  // ── 1. 인과 지도 ───────────────────────────────────────────────
  function graph() {
    const A = q(S.base), B = q(S.target), nodes = {}, edges = [];
    const edge = (from, to, issueKey, amount, sure = true) => {
      let e = edges.find((x) => x.from === from && x.to === to && x.sure === sure);
      if (!e) edges.push((e = { from, to, issues: new Set(), own: {}, amount: 0, sure }));
      if (issueKey) e.issues.add(issueKey);
      if (amount == null) e.sure = false;
      else { e.amount += amount; if (issueKey) e.own[issueKey] = (e.own[issueKey] || 0) + amount; }
    };
    const moved = new Set();
    D.claims.forEach((c) => {
      const a = c.ltm[S.base], b = c.ltm[S.target];
      if (a === b && a !== null) return;
      const d = a === null || b === null ? null : b - a;
      moved.add(c.issue);
      nodes[c.seat] = nodes[c.seat] || { col: 1, amount: 0 };
      nodes[c.seat].amount += d || 0;
      nodes[c.seat].unknown = nodes[c.seat].unknown || d === null;
      edge(c.issue, c.seat, c.issue, d, c.sure && d !== null);
      if (c.seat === "other") return;
      const results = { operating: ["oi"], provision: ["oi", "liabilities"], non_operating: ["ni"], impairment: ["ni", "assets"] }[c.seat];
      results.forEach((r) => edge(c.seat, r, c.issue, d));
      const op = c.seat === "operating" || c.seat === "provision";
      if (op) { edge("oi", "ni", c.issue, d); edge("oi", "ROI", c.issue, d); }
      edge("ni", "ROE", c.issue, d);
      edge("ni", "equity", c.issue, d);
    });
    edge("equity", "ROE", "", B.equity - A.equity);
    edge("equity", "ROI", "", B.equity - A.equity);
    return { A, B, nodes, edges, moved };
  }

  function lit(edges) {
    if (S.node) {
      const up = new Set([S.node]), down = new Set([S.node]);
      for (let i = 0; i < 5; i++) edges.forEach((e) => { if (up.has(e.to)) up.add(e.from); if (down.has(e.from)) down.add(e.to); });
      return { edge: (e) => (up.has(e.to) && up.has(e.from)) || (down.has(e.from) && down.has(e.to)), node: (n) => up.has(n) || down.has(n) };
    }
    if (!S.issue) return { edge: () => true, node: () => true };
    const es = edges.filter((e) => e.issues.has(S.issue)), ns = new Set([S.issue, ...es.flatMap((e) => [e.from, e.to])]);
    return { edge: (e) => es.includes(e), node: (n) => ns.has(n) };
  }

  function renderMap() {
    const { A, B, nodes, edges, moved } = graph(), on = lit(edges), W = 1080;
    const left = [...D.issues.filter((i) => moved.has(i.key))].sort((a, b) => weight(b.key) - weight(a.key));
    function weight(k) { return edges.filter((e) => e.from === k).reduce((s, e) => s + Math.abs(e.amount), 0); }
    const mids = ["operating", "provision", "non_operating", "impairment", "other"].filter((k) => nodes[k]);
    const H = Math.max(420, 40 + left.length * 66, 40 + mids.length * 66), pos = {};
    const place = (keys, x, w, h) => keys.forEach((k, i) => { const step = (H - 34) / keys.length; pos[k] = { x, w, h, y: 34 + step * i + (step - h) / 2 }; });
    place(left.map((i) => i.key), 0, 268, 54);
    place(mids, 350, 178, 54);
    place(["oi", "ni", "assets", "liabilities", "equity"], 610, 206, 54);
    place(["ROE", "ROI"], 900, 180, 84);
    const cy = (k) => pos[k].y + pos[k].h / 2, max = Math.max(1, ...edges.filter((e) => e.from !== "equity").map((e) => Math.abs(e.amount)));
    let s = "";
    edges.forEach((e) => {
      const a = pos[e.from], b = pos[e.to];
      if (!a || !b) return;
      const act = on.edge(e), v = act && S.issue && !S.node ? e.own[S.issue] || 0 : e.amount, wd = e.from === "equity" ? 2 : 2 + 12 * (Math.abs(v) / max), y1 = cy(e.from), y2 = cy(e.to);
      const path = a.x === b.x
        ? `M${a.x + a.w},${y1} C${a.x + a.w + 26},${y1} ${b.x + b.w + 26},${y2} ${b.x + b.w},${y2}`
        : `M${a.x + a.w},${y1} C${(a.x + a.w + b.x) / 2},${y1} ${(a.x + a.w + b.x) / 2},${y2} ${b.x},${y2}`;
      s += `<path d="${path}" fill="none" stroke="${e.from === "equity" ? GREY : tone(v)}" stroke-width="${wd.toFixed(1)}" stroke-opacity="${act ? 0.5 : 0.07}"${e.sure ? "" : ' stroke-dasharray="6 4"'}/>`;
    });
    const node = (k, kind, title, sub, o = {}) => {
      const p = pos[k], act = on.node(k), sel = k === S.issue && !S.node || k === S.node;
      s += `<g class="im-node" role="button" tabindex="0" data-${kind}="${esc(k)}" aria-label="${esc(`${title} ${sub}`)}" opacity="${act ? 1 : 0.38}">
        <rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" rx="9" fill="${o.dark ? "#1E293B" : "#FFFFFF"}" stroke="${sel ? "#1E293B" : o.dark ? "none" : "#CBD5E1"}" stroke-width="${sel ? 2.6 : 1.2}"/>
        ${o.bar ? `<rect x="${p.x}" y="${p.y + 6}" width="4" height="${p.h - 12}" rx="2" fill="${o.bar}"/>` : ""}
        <text x="${p.x + 14}" y="${p.y + (o.big ? 24 : 23)}" font-size="${o.big ? 12 : 13}" font-weight="700" fill="${o.dark ? "#CBD5E1" : "#111827"}">${esc(title)}</text>
        ${o.big ? `<text x="${p.x + 14}" y="${p.y + 48}" font-size="17" font-weight="800" fill="#FFFFFF">${esc(o.big)}</text>` : ""}
        <text x="${p.x + 14}" y="${p.y + (o.big ? 69 : 42)}" font-size="12" fill="${o.dark ? "#E2E8F0" : "#4B5563"}">${esc(sub)}</text></g>`;
    };
    [["원인: 보안·조치·위험", 134], ["재무제표 항목", 439], ["경영성과·재무상태", 713], ["수익성", 990]].forEach(([t, x]) => (s += `<text x="${x}" y="16" text-anchor="middle" font-size="12" font-weight="700" fill="#64748B">${t}</text>`));
    left.forEach((i) => {
      const es = edges.filter((e) => e.from === i.key), amt = es.reduce((n, e) => n + e.amount, 0), unk = claimsOf(i.key).some((c) => c.ltm[S.target] === null || c.ltm[S.base] === null);
      node(i.key, "issue", cut(i.title, 17), `${i.group} · ${amt ? (faded(i.key) ? `지난 ${faded(i.key)} ${won(amt)} 빠짐` : `이익 ${swon(amt)}`) : "금액 미확인"}${amt && unk ? " + 미확인" : ""}`, { bar: tone(amt) });
    });
    mids.forEach((k) => node(k, "node", SEAT[k], nodes[k].amount ? `이익 ${swon(nodes[k].amount)}` : "금액 미확인"));
    [["oi", "영업이익"], ["ni", "순이익"], ["assets", "자산"], ["liabilities", "부채"], ["equity", "자본"]].forEach(([k, t]) => node(k, "node", `${t} ${swon(B[k] - A[k])}`, `${sign(A[k]) === "-" ? "-" : ""}${won(A[k])} → ${sign(B[k]) === "-" ? "-" : ""}${won(B[k])}`));
    [["ROE", "roe"], ["ROI", "roi"]].forEach(([k, f]) => node(k, "node", k, `${pp(B[f] - A[f])}%p`, { dark: 1, big: `${A[f].toFixed(2)} → ${B[f].toFixed(2)}%` }));
    $("impactMap").innerHTML = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="사안에서 ROE와 ROI까지의 인과 지도">${s}</svg>`;
    const still = D.issues.filter((i) => !moved.has(i.key));
    $("impactStill").innerHTML = still.length ? `<span>이 구간의 변화와 무관한 사안</span>${still.map((i) => chip(i.key)).join("")}` : "";
  }

  // ── 2. 원인별 기여 ─────────────────────────────────────────────
  function renderBars() {
    const m = pair()[S.metric], A = q(S.base), B = q(S.target), f = S.metric.toLowerCase();
    const rows = ranked().map((r) => ({ key: r.key, label: issue(r.key).title, low: r.low, high: r.high, note: faded(r.key) ? `이전 구간의 ${faded(r.key)}이 빠진 효과` : r.unknown ? "일부 금액 미확인" : r.split ? "분기 배분 추정" : "" }));
    rows.push({ label: "자본 규모 변화", low: m.capital, high: m.capital }, { label: "아직 설명 안 됨", low: m.rest[0], high: m.rest[1], rest: 1 });
    const max = Math.max(0.01, ...rows.flatMap((r) => [Math.abs(r.low), Math.abs(r.high)]));
    $("impactBars").innerHTML = `<div class="im-total"><strong>${S.metric} ${A[f].toFixed(2)}% → ${B[f].toFixed(2)}%</strong><span>${pp(B[f] - A[f])}%p</span></div>` + rows.map((r) => {
      const lo = Math.min(r.low, r.high), hi = Math.max(r.low, r.high), x = (v) => 50 + (v / max) * 48;
      // 진한 막대는 확실한 만큼, 옅은 막대는 추정까지 넣은 범위
      const core = r.low * r.high > 0 ? (Math.abs(r.low) < Math.abs(r.high) ? r.low : r.high) : r.low === r.high ? r.low : 0;
      const bar = (a, b, o) => `<i style="left:${x(Math.min(a, b))}%;width:${Math.max(0.4, x(Math.max(a, b)) - x(Math.min(a, b)))}%;background:${r.rest || !r.key ? GREY : tone(lo + hi)};opacity:${o}"></i>`;
      const body = `<span class="im-l">${esc(r.label)}${r.note ? `<small>${r.note}</small>` : ""}</span><span class="im-b">${bar(Math.min(0, lo), Math.max(0, hi), 0.3)}${core ? bar(0, core, 1) : ""}</span><span class="im-v">${range(r.low, r.high)}</span>`;
      return r.key ? `<button class="im-row ${r.key === S.issue ? "on" : ""}" data-issue="${esc(r.key)}">${body}</button>` : `<div class="im-row">${body}</div>`;
    }).join("");
  }

  // ── 3. 사안 따라가기 ───────────────────────────────────────────
  function renderFollow() {
    const i = issue(S.issue);
    if (!i) { $("impactFollow").innerHTML = ""; return; }
    const cs = claimsOf(i.key), ds = D.decisions.filter((d) => d.issue === i.key), unk = cs.filter((c) => c.amount == null), weak = cs.filter((c) => c.amount != null && !c.checked), P = pair();
    const link = (c) => (/^https:\/\//.test(c.url) ? ` <a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">근거</a>` : "");
    const tabs = [...new Set(cs.map((c) => TAB[c.seat]))], names = { "tab-sankey": "손익 흐름", "tab-bs": "자산·부채", "tab-ccc": "현금 배분" };
    const eff = (m) => { const r = P[m].issues[i.key]; return r ? (r.unknown && !r.low && !r.high ? "금액을 몰라 계산 불가" : `${range(r.low, r.high)}%p`) : "변화 없음"; };
    const planned = ds.filter((d) => d.planned && !cs.some((c) => c.decision === d.id && c.amount != null));
    const todo = [...unk.map((c) => `${c.account} 금액 확인 (${c.when})`), ...planned.map((d) => `‘${d.title}’ ${won(d.planned)} 가운데 실제 집행액 확인`), ...weak.map((c) => `${c.when} ${c.account} ${swon(c.amount)}의 공시 원문 대조`)];
    const step = (n, t, body) => `<li><div class="im-step"><b>${n}</b>${t}</div>${body}</li>`;
    $("impactFollow").innerHTML = `<div class="im-head"><h3>${esc(i.title)}</h3><span class="impact-tag">${i.group}</span>${i.status ? `<span class="impact-tag">${i.status}</span>` : ""}</div><ol class="im-steps">` +
      step(1, "무슨 일이 있었나", `<p>${i.kind}, ${i.since} 시작${i.entity ? `. ${esc(i.entity)}` : ""}</p>${i.segment ? `<button class="im-link" data-segment="${esc(i.segment)}">${esc(i.segment)} 부문 보기</button>` : ""}`) +
      step(2, "어떻게 대응했나", ds.length ? `<ul>${ds.map((d) => `<li>${d.date} ${d.body}: ${esc(d.title)}${d.result ? ` (${esc(d.result)})` : ""}${d.planned ? `, ${won(d.planned)}` : ""}</li>`).join("")}</ul>` : "<p>확인된 의사결정이 없습니다.</p>") +
      step(3, "재무제표에 얼마나 잡혔나", `<ul>${cs.map((c) => `<li>${c.when} ${c.account} <strong style="color:${tone(c.amount)}">${c.amount == null ? "미확인" : swon(c.amount)}</strong>${c.certainty !== "공시" ? ` <small>${c.certainty}</small>` : ""}${link(c)}</li>`).join("")}</ul>${tabs.map((t) => `<button class="im-link" data-tab="${t}">${names[t]} 도식</button>`).join("")}${i.key.includes("restructur") ? '<button class="im-link" data-svc="net">계열사 용역비 변화</button>' : ""}`) +
      step(4, "성과가 얼마나 달라졌나", `<p>${q(S.base).label} → ${q(S.target).label} ROE <strong>${eff("ROE")}</strong><br>ROI <strong>${eff("ROI")}</strong></p>${faded(i.key) ? `<p>새로 생긴 ${faded(i.key) === "이익" ? "손실이 아니라" : "이익이 아니라"}, 이전 구간에 있던 일시적 ${faded(i.key)}이 비교 끝 구간에서 빠진 효과입니다.</p>` : ""}<p>지금(${q(D.latest).label}) 수준에 남은 영향: ROE ${range(...i.now.ROE)}%p</p><button class="im-link" data-tab="tab-dupont">ROE 분해 도식</button>`) +
      step(5, "앞으로 확인할 것", todo.length ? `<ul>${todo.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : "<p>남은 확인 사항이 없습니다.</p>") + "</ol>";
  }

  // ── 4. 조치와 위험 ─────────────────────────────────────────────
  function renderBoard() {
    const own = D.decisions.filter((d) => d.body !== "규제기관"), reg = D.decisions.filter((d) => d.body === "규제기관"), W = D.watch || [], outer = (w) => w.kind === "소송" || w.kind === "규제";
    const dec = (d) => {
      const cs = D.claims.filter((c) => c.decision === d.id && c.amount != null), sum = cs.reduce((n, c) => n + c.amount, 0);
      return `<button class="im-item" data-issue="${esc(d.issue)}"><span>${esc(d.title)}</span><small>${d.date} ${d.body}${d.planned ? ` · 계획·부과액 ${won(d.planned)}` : ""}</small><em style="color:${cs.length ? tone(sum) : "#6B7280"}">${cs.length ? `재무 반영 ${swon(sum)}` : "재무 반영액 미확인"}</em></button>`;
    };
    const wat = (w) => `<a class="im-item" href="${esc(w.url)}" target="_blank" rel="noopener noreferrer"><span>${esc(w.title)}</span><small>${w.date}${w.amount ? ` · ${won(w.amount)}` : ""} · ${esc(w.status)}</small><em style="color:${w.effect ? tone(w.effect) : "#6B7280"}">${w.effect ? `모두 실현되면 ROE ${pp(w.effect)}%p` : "영향 계산 안 함"}</em></a>`;
    const col = (t, items, empty) => `<div><h4>${t}</h4>${items.join("") || `<p class="im-note">${empty}</p>`}</div>`;
    $("impactBoard").innerHTML = col("회사의 조치", [...own.map(dec), ...W.filter((w) => !outer(w)).map(wat)], "확인된 조치가 없습니다.") +
      col("외부 위험", [...reg.map(dec), ...W.filter(outer).map(wat)], D.watch ? "등록된 위험이 없습니다." : "이 회사의 소송·규제 위험은 아직 공시에서 조사하지 않았습니다.");
  }

  // ── 앱의 다른 화면과 연결 ──────────────────────────────────────
  const chip = (k, extra = "") => `<button class="im-chip ${k === S.issue ? "on" : ""}" data-go="${esc(k)}">${esc(issue(k).title)}${extra}</button>`;
  function strips() {
    const L = D.latest, uniq = (f) => [...new Set(D.claims.filter(f).map((c) => c.issue))], amt = (k, f) => { const v = claimsOf(k).filter(f).reduce((n, c) => n + (c.amount || 0), 0); return v ? ` ${swon(v)}` : ""; };
    const put = (id, label, keys, f, empty) => { const el = $(id); if (el) el.innerHTML = `<span>${label}</span>${keys.map((k) => chip(k, f ? amt(k, f) : "")).join("") || `<small>${empty}</small>`}`; };
    const now = (c) => c.from <= L && L <= c.to && c.seat !== "other", bs = (c) => c.seat === "provision" || c.seat === "impairment", cash = (c) => c.seat === "other";
    put("strip-bs", "자산·부채에 잡힌 사안", uniq(bs), bs, "없음");
    put("strip-sankey", `${q(L).label} 손익에 잡힌 사안`, uniq(now), null, "이 분기에 등록된 사안이 없습니다.");
    put("strip-ccc", "집행액을 아직 모르는 투자", uniq(cash), null, "없음");
    put("strip-dupont", "순이익률을 움직인 사안", ranked("ROE").filter((r) => r.size).slice(0, 4).map((r) => r.key), null, "없음");
    put("strip-tree", "부문이 확인된 사안", D.issues.filter((i) => i.segment).map((i) => i.key), null, "아직 부문을 확인하지 못했습니다.");
    const by = {};
    D.claims.filter((c) => c.to >= "2025Q1" && c.amount).forEach((c) => { const g = (by[c.when] = by[c.when] || { at: c.from, m: {} }); g.m[c.issue] = (g.m[c.issue] || 0) + c.amount; });
    $("strip-time").innerHTML = "<span>분기별로 잡힌 사안</span>" + Object.entries(by).sort((a, b) => a[1].at.localeCompare(b[1].at)).map(([w, g]) => `<b>${w}</b>${Object.entries(g.m).map(([k, v]) => chip(k, ` ${swon(v)}`)).join("")}`).join("");
  }
  const segmentChips = (name) => (D ? D.issues.filter((i) => i.segment && name.startsWith(i.segment)).map((i) => chip(i.key)).join("") : "");
  const why = (node, text = "왜 변했나") => (D ? `<button class="im-why" data-why="${node}">${text}</button>` : "");
  const latest = () => (D ? q(D.latest) : null);

  function headline() {
    const A = q(S.base), B = q(S.target), d = B.roe - A.roe, r = ranked("ROE").filter((x) => x.size && Math.sign(x.low + x.high) === Math.sign(d))[0], sec = D.issues.find((i) => i.group === "보안 이슈"), se = sec && pair().ROE.issues[sec.key], L = q(D.latest);
    $("impactLead").textContent = `ROE가 ${full(S.base)} ${A.roe.toFixed(2)}%에서 ${full(S.target)} ${B.roe.toFixed(2)}%로 ${Math.abs(d).toFixed(2)}%p ${d < 0 ? "내렸습니다" : "올랐습니다"}.` +
      (r ? ` 가장 크게 움직인 사안은 ‘${issue(r.key).title}’(${range(r.low, r.high)}%p${faded(r.key) ? `, 이전 구간의 ${faded(r.key)}이 빠진 효과` : ""})입니다.` : "") +
      (sec && (!r || sec.key !== r.key) ? ` 보안 이슈의 영향은 ${!se ? "이 구간에 없습니다" : se.low || se.high ? `${range(se.low, se.high)}%p입니다` : "금액이 공개되지 않아 계산하지 못했습니다"}.` : "") +
      (S.target !== D.latest ? ` 최근(${full(D.latest)})은 ${L.roe.toFixed(2)}%입니다.` : "");
  }

  function render() {
    if (!D) return;
    ["impactBase", "impactTarget"].forEach((id, n) => {
      const el = $(id);
      el.innerHTML = D.quarters.filter((x) => (n ? x.period > S.base : x.period < D.latest)).map((x) => `<option value="${x.period}">${full(x.period)}</option>`).join("");
      el.value = n ? S.target : S.base;
    });
    document.querySelectorAll("[data-metric]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.metric === S.metric));
    headline(); renderMap(); renderBars(); renderFollow(); renderBoard(); strips(); bar();
  }

  // 다른 화면을 보는 동안 따라가던 사안을 잃지 않게 하는 막대
  let visible = true;
  function bar() {
    const el = $("impactBar"), i = D && issue(S.issue), r = i && pair().ROE.issues[i.key], show = i && !visible && $("singleCompanyMain").style.display !== "none";
    el.classList.toggle("open", !!show);
    if (show) el.innerHTML = `<div><strong>${esc(i.title)}</strong><small>ROE ${r && (r.low || r.high) ? `${range(r.low, r.high)}%p` : r && r.unknown ? "금액 미확인" : "변화 없음"}</small></div><button data-why="">원인 추적으로</button>`;
  }

  function openTab(id) {
    document.querySelector(`#studioTabs [data-tab="${id}"]`)?.click();
    scrollToSec("sec-diagrams");
  }
  function act(t) {
    if (!D) return false;
    const d = t.dataset;
    if (d.metric) S.metric = d.metric;
    else if (d.issue) { S.issue = d.issue; S.node = ""; }
    else if (d.node) S.node = S.node === d.node ? "" : d.node;
    else if (d.go) { S.issue = d.go; S.node = ""; scrollToSec("sec-impact"); }
    else if (d.why !== undefined) { if (d.why) { S.node = d.why; if (d.why === "ROE" || d.why === "ROI") S.metric = d.why; } scrollToSec("sec-impact"); }
    else if (d.tab && t.classList.contains("im-link")) { openTab(d.tab); return true; }
    else if (d.segment) { const s = (currentDoc.L2_segments?.segments || []).find((x) => x.name.startsWith(d.segment)); if (s && selectedSegment !== s.name) toggleSegment(s.name); scrollToSec("sec-l2"); return true; }
    else return false;
    render();
    renderL2(currentDoc);
    return true;
  }

  const HIT = ".im-node,.im-row[data-issue],.im-item[data-issue],.im-chip,.im-why,.im-link,[data-metric],#impactBar button";
  document.addEventListener("click", (e) => {
    const t = e.target.closest(HIT);
    if (t && act(t)) e.stopPropagation();
  }, true); // 부문 카드의 onclick보다 먼저 처리
  document.addEventListener("keydown", (e) => {
    const t = (e.key === "Enter" || e.key === " ") && e.target.closest?.(".im-node");
    if (!t) return;
    e.preventDefault();
    const { issue: i, node: n } = t.dataset;
    act(t);
    document.querySelector(i ? `.im-node[data-issue="${i}"]` : `.im-node[data-node="${n}"]`)?.focus();
  });
  $("impactBase").addEventListener("change", (e) => { S.base = e.target.value; if (S.target <= S.base) S.target = D.latest; S.issue = S.issue || top()?.key || ""; render(); });
  $("impactTarget").addEventListener("change", (e) => { S.target = e.target.value; render(); });
  new IntersectionObserver((es) => { visible = es[0].isIntersecting; bar(); }).observe($("sec-impact"));

  // 3사 비교: 같은 정의로 계산한 ROE 변화와 보안 이슈
  async function peers(codes) {
    let all;
    try { all = await Promise.all(codes.map(get)); } catch (e) { $("peerImpactCard").style.display = "none"; return; }
    $("peerImpactCard").style.display = "";
    const name = { "030200": "KT", "017670": "SKT", "032640": "LGU+" };
    const row = (t, f) => `<tr><td>${t}</td>${all.map((d) => `<td>${f(d)}</td>`).join("")}</tr>`;
    const sec = (d) => d.issues.find((i) => i.group === "보안 이슈"), Q = (d, p) => d.quarters.find((x) => x.period === p), P = (d) => d.pairs[`${d.base}|${d.target}`].ROE;
    $("peerImpact").innerHTML = `<thead><tr><th>항목</th>${all.map((d) => `<th>${name[d.stock]}</th>`).join("")}</tr></thead><tbody>` +
      row("비교 구간", (d) => `${Q(d, d.base).label} → ${Q(d, d.target).label}`) +
      row("ROE 변화", (d) => `${Q(d, d.base).roe.toFixed(2)}% → ${Q(d, d.target).roe.toFixed(2)}%`) +
      row("보안 이슈", (d) => esc(sec(d)?.title || "-")) +
      row("보안 이슈의 ROE 기여", (d) => { const r = P(d).issues[sec(d)?.key]; return !r ? "변화 없음" : r.low || r.high ? `<strong>${range(r.low, r.high)}%p</strong>` : "금액 미공개"; }) +
      row("아직 설명 안 됨", (d) => `${range(...P(d).rest)}%p`) +
      row("최근 ROE", (d) => `${Q(d, d.latest).roe.toFixed(2)}%`) +
      row("", (d) => `<button class="im-link" onclick="document.querySelector('#companySwitcher [data-stock=&quot;${d.stock}&quot;]').click()">원인 추적</button>`) + "</tbody>";
  }

  return { load, render, why, segmentChips, latest, peers, hideBar: () => $("impactBar").classList.remove("open") };
})();
