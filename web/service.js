// 계열사 용역비: 본사 비용 → 역할 → 계열사 → 인건비를 잇고 통신 3사를 비교한다.
// 자료: data/service_costs.json (pipeline/service_costs.py). 금액 단위 억원, 연간은 2025년 별도재무제표 기준.
const Service = (() => {
  let D = null, role = "field";
  const CODES = ["030200", "017670", "032640"], INK = "#1E293B", MID = "#64748B", PALE = "#CBD5E1";
  const $ = (id) => document.getElementById(id);
  const n = (v) => v.toLocaleString("ko-KR");
  const won = (v) => (Math.abs(v) >= 10000 ? `${(v / 10000).toFixed(2)}조` : `${n(v)}억`);
  const diff = (v) => `${v > 0 ? "+" : v < 0 ? "-" : ""}${won(Math.abs(v))}`;
  const line = (v) => `${n(Math.round(v * 1000))}원`; // 자료는 천원
  const pc = (v) => `${v.toFixed(1)}%`;
  const dart = (no) => `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${no}`;
  const R = (c, k) => c.roles.find((r) => r.key === k);
  const estimated = (c) => { const rs = c.roles.filter((r) => r.labor !== null); return { labor: rs.reduce((s, r) => s + r.labor, 0), base: rs.reduce((s, r) => s + r.labor_base, 0) }; };

  async function load() {
    if (D) return D;
    try {
      const r = await fetch(`data/service_costs.json?t=${Date.now()}`);
      if (!r.ok) throw new Error(`service ${r.status}`);
      D = await r.json();
    } catch (e) { console.warn("계열사 용역비 자료 없음", e); }
    return D;
  }

  function flow(c) {
    const roles = c.roles.filter((r) => r["2025"] > 0), subs = roles.flatMap((r) => c.affiliates.filter((a) => a.role === r.key));
    const W = 1080, step = 40, H = Math.max(380, 34 + subs.length * step), pos = {}, max = Math.max(...roles.map((r) => r["2025"]));
    const place = (keys, x, w, h) => keys.forEach((k, i) => { const s = (H - 34) / keys.length; pos[k] = { x, w, h, y: 34 + s * i + (s - h) / 2 }; });
    const shown = (k) => k === role;
    place(["hq"], 0, 150, 84); place(roles.map((r) => `r:${r.key}`), 235, 200, 50); place(subs.map((a) => `a:${a.name}`), 540, 250, 32); place(["labor", "rest", "unknown"], 888, 190, 60);
    let s = "";
    const link = (a, b, v, k, color) => {
      const p = pos[a], q = pos[b], x1 = p.x + p.w, y1 = p.y + p.h / 2, y2 = q.y + q.h / 2, m = (x1 + q.x) / 2;
      s += `<path d="M${x1},${y1} C${m},${y1} ${m},${y2} ${q.x},${y2}" fill="none" stroke="${color}" stroke-width="${(1.5 + 24 * (v / max)).toFixed(1)}" stroke-opacity="${shown(k) ? 0.75 : 0.13}"/>`;
    };
    roles.forEach((r) => link("hq", `r:${r.key}`, r["2025"], r.key, MID));
    subs.forEach((a) => {
      link(`r:${a.role}`, `a:${a.name}`, a["2025"], a.role, MID);
      if (a.labor === null) link(`a:${a.name}`, "unknown", a["2025"], a.role, PALE);
      else { link(`a:${a.name}`, "labor", a.labor, a.role, INK); link(`a:${a.name}`, "rest", a["2025"] - a.labor, a.role, "#94A3B8"); }
    });
    const box = (k, title, sub, o = {}) => {
      const p = pos[k], one = p.h < 40;
      s += `<g ${o.role ? `class="im-node" role="button" tabindex="0" data-role="${o.role}" aria-label="${title} ${sub}"` : ""} opacity="${o.on === false ? 0.45 : 1}"><rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" rx="9" fill="${o.dark ? INK : "#FFFFFF"}" stroke="${o.on && o.role ? INK : PALE}" stroke-width="${o.on && o.role ? 2.2 : 1.2}"/>
        <text x="${p.x + 12}" y="${p.y + (one ? 21 : p.h / 2 - 4)}" font-size="13" font-weight="700" fill="${o.dark ? "#FFFFFF" : "#111827"}">${title}</text>
        <text x="${one ? p.x + p.w - 12 : p.x + 12}" y="${p.y + (one ? 21 : p.h / 2 + 15)}" text-anchor="${one ? "end" : "start"}" font-size="12" fill="${o.dark ? "#E2E8F0" : "#4B5563"}">${sub}</text></g>`;
    };
    [["통신사", 75], ["맡긴 일", 335], ["돈을 받은 계열사", 665], ["쓰인 곳(추정)", 985]].forEach(([t, x]) => (s += `<text x="${x}" y="16" text-anchor="middle" font-size="12" font-weight="700" fill="${MID}">${t}</text>`));
    box("hq", c.filings.SKB ? "SKT+SKB" : `${c.label} 본사`, won(c.total["2025"]), { dark: 1 });
    roles.forEach((r) => box(`r:${r.key}`, r.name, `${won(r["2025"])} · 영업비용의 ${pc(r.opex_pct)}`, { role: r.key, on: shown(r.key) }));
    subs.forEach((a) => box(`a:${a.name}`, a.name, won(a["2025"]), { on: shown(a.role) }));
    const e = estimated(c), other = c.affiliates.filter((a) => a.labor === null).reduce((t, a) => t + a["2025"], 0);
    box("labor", "계열사 직원 인건비", `약 ${won(e.labor)}`); box("rest", "외주·재료·기타 비용", `약 ${won(e.base - e.labor)}`); box("unknown", "인건비 비율 미확인", won(other));
    return `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="${c.label}가 계열사에 준 용역비의 흐름">${s}</svg>`;
  }

  // 같은 역할을 3사가 나란히
  function bars(get, text, mine) {
    const v = CODES.map((k) => get(D.companies[k])), max = Math.max(...v, 1e-9);
    return CODES.map((k, i) => `<div class="im-row ${k === mine ? "on" : ""}"><span class="im-l">${D.companies[k].label}</span><span class="im-b sv-b"><i style="left:0;width:${v[i] ? Math.max(1, (v[i] / max) * 100) : 0}%;background:${k === mine ? INK : "#94A3B8"}"></i></span><span class="im-v">${text(D.companies[k])}</span></div>`).join("");
  }

  const MEANING = {
    call: () => "세 회사 모두 상담을 자회사에 맡깁니다. SKT와 LGU+의 상담 자회사는 받은 돈의 80~90%가 직원 인건비라 사실상 인건비 지급입니다. KTis·KTcs는 유통과 외부 기업 상담도 해서 비율이 낮습니다.",
    field: () => { const [k, s, l] = CODES.map((x) => D.companies[x]), v = (c, f) => line(c[f]["2025"]); return `초고속인터넷 한 회선으로 나누면 KT ${v(k, "field_per_line")}, SK브로드밴드 ${v(s, "field_per_line")}, LGU+ ${v(l, "field_per_line")}입니다. 공중전화·물류(KT)와 고객 모집(SK)을 뺀 순수 개통·AS는 KT ${v(k, "field_core_per_line")}, SK ${v(s, "field_core_per_line")}입니다. KT 자회사는 직원 인건비와 별도로 개통·서비스 원가 1,806억원을 써서 인건비 비율이 낮습니다. LGU+는 비계열 업체에 맡긴 몫이 공시되지 않아 실제보다 낮게 보입니다.`; },
    sales: () => "직영 매장 자회사에 준 돈입니다. 일반 대리점까지 포함한 수수료는 ‘대리점 유치수수료’에 따로 있습니다. LGU+는 유통 전담 자회사가 확인되지 않습니다.",
    net: () => "KT는 2024년 말 선로·전원 업무를 넷코어와 P&M으로 옮겨 이 항목이 두 배 넘게 늘었습니다. LGU+는 망 운용 자회사가 없어 비계열 외주로 나가는 것으로 보이며 내역은 공시되지 않습니다.",
    it: () => "세 회사 모두 그룹 IT 회사에 맡깁니다. SK㈜ 금액에는 브랜드 사용료 등이 섞여 있어 단순 비교는 어렵습니다.",
    other: () => "보안, 건물 관리, 콘텐츠, 광고처럼 통신 운영과 직접 관련이 적은 거래의 합입니다.",
  };

  function detail(c, stock) {
    const r = R(c, role), rows = c.affiliates.filter((a) => a.role === role);
    const ytd = (a) => (a["2026Q3"] === null ? "-" : `${n(a["2026Q3"])} <small>(${diff(a["2026Q3"] - a["2025Q3"])})</small>`);
    const table = rows.length ? `<div class="table-scroll"><table class="peer-table sv-table"><thead><tr><th>계열사</th><th>2024년</th><th>2025년</th><th>인건비 추정</th><th>2026년 1~3분기<br>(전년 대비)</th></tr></thead><tbody>${rows.map((a) => `<tr><td>${a.name}${a.note ? `<small>${a.note}</small>` : ""}</td><td>${a["2024"] === null ? "-" : n(a["2024"])}</td><td><strong>${n(a["2025"])}</strong></td><td>${a.labor === null ? "미확인" : `${a.capped ? "최대 " : "약 "}${n(a.labor)} <small>(${Math.round(a.labor_pct)}%)</small>${a.rcept_no ? ` <a href="${dart(a.rcept_no)}" target="_blank" rel="noopener noreferrer">근거</a>` : ""}`}</td><td>${ytd(a)}</td></tr>`).join("")}</tbody></table></div>` : role === "other" ? "" : '<p class="im-note">이 역할을 맡은 계열사가 확인되지 않습니다.</p>';
    $("serviceDetail").innerHTML = `<div class="im-head"><h3>${r.name}</h3><span class="impact-tag">${r.what}</span></div>` +
      bars((x) => R(x, role).opex_pct, (x) => { const y = R(x, role); return y["2025"] ? `${won(y["2025"])} · ${pc(y.opex_pct)}` : "해당 없음"; }, stock) +
      `<p class="im-note">막대는 단말기 매입을 뺀 영업비용 대비 비중입니다. ${MEANING[role]()}</p>${table}`;
  }

  function side(c, stock) {
    const once = c.payroll_one_off["2024"] || 0, pay = c.payroll["2025"] - (c.payroll["2024"] - once), svc = c.total["2025"] - c.total["2024"], net = R(c, "net")["2025"] - R(c, "net")["2024"];
    const cut = stock === "030200" ? '<button class="im-chip" data-go="kt-restructuring-2024">2024년 4분기 인력구조 개선</button>' : "";
    $("serviceSide").innerHTML = `<div class="im-head"><h3>대리점 유치수수료</h3><span class="impact-tag">계열·비계열 모두</span></div>` +
      bars((x) => x.commission_pct, (x) => `${won(x.commission["2025"])} · ${pc(x.commission_pct)}`, stock) +
      `<p class="im-note">가입자를 데려온 대가를 가입 기간에 나눠 비용으로 잡은 금액(단말기 매입을 뺀 영업비용 대비)입니다. ${c.label}는 2024년보다 ${won(Math.abs(c.commission["2025"] - c.commission["2024"]))}원 ${c.commission["2025"] >= c.commission["2024"] ? "늘었습니다" : "줄었습니다"}. ${c.commission_note}. 대리점별 금액은 공시되지 않습니다.</p>
      <div class="im-head sv-gap"><h3>본사 인건비와 계열사 용역비</h3></div>
      <div class="im-row"><span class="im-l">본사 인건비${once ? `<small>2024년 희망퇴직 등 ${won(once)} 제외</small>` : ""}</span><span>${won(c.payroll["2024"] - once)} → ${won(c.payroll["2025"])}</span><span class="im-v">${diff(pay)}</span></div>
      <div class="im-row"><span class="im-l">계열사 용역비</span><span>${won(c.total["2024"])} → ${won(c.total["2025"])}</span><span class="im-v">${diff(svc)}</span></div>
      <p class="im-note">${stock === "030200" ? `본사 인건비가 줄어드는 동안 망 운용 자회사 비용이 ${won(net)}원 늘었습니다. 인력을 옮긴 뒤 비용이 사라지기보다 용역비로 자리를 바꾼 모습입니다(두 변화의 인과는 공시에 명시되지 않은 해석).` : stock === "017670" ? "SKT와 SK브로드밴드를 합친 값이며 두 회사 사이의 거래는 뺐습니다. 2025년 본사 인건비에는 희망퇴직 비용이 들어 있습니다." : `계열사 용역비 비중이 3사 중 가장 낮습니다. 별도로 외주용역비 ${won(c.outsourcing["2025"])}원이 있으나 업체별 내역은 공시되지 않습니다. 2025년 본사 인건비에는 희망퇴직 비용이 들어 있습니다.`}</p>
      ${cut}<button class="im-link" data-tab="tab-sankey">손익 흐름 도식</button>`;
  }

  function lead(c, stock) {
    const e = estimated(c), base = `${c.label}는 2025년 계열사에 ${won(c.total["2025"])}원을 용역비로 줬고, 단말기 매입을 뺀 영업비용의 ${pc(c.opex_pct)}입니다.`, share = `인건비 비율을 확인한 ${won(e.base)}원 가운데 약 ${won(e.labor)}원(${Math.round((e.labor / e.base) * 100)}%)이 계열사 직원 인건비로 추정됩니다.`;
    const up = c.total["2025"] - c.total["2024"], net = R(c, "net");
    return `${base} ${share} ${stock === "030200" ? `2024년보다 ${won(up)}원 늘었는데, 그중 ${won(net["2025"] - net["2024"])}원은 새로 만든 망 운용 자회사 등에서 나왔습니다.` : `2024년보다 ${won(Math.abs(up))}원 ${up >= 0 ? "늘었습니다" : "줄었습니다"}.`}`;
  }

  function render(stock = currentStock) {
    const c = D && D.companies[stock];
    $("sec-service").style.display = c ? "" : "none";
    if (!c) return;
    if (!R(c, role)["2025"]) role = "field"; // 이 회사에 없는 역할을 보고 있었으면 되돌린다
    $("serviceLead").textContent = lead(c, stock);
    $("serviceMap").innerHTML = flow(c);
    detail(c, stock); side(c, stock);
    $("serviceSource").innerHTML = `근거: ${Object.entries(c.filings).map(([k, no]) => `<a href="${dart(no)}" target="_blank" rel="noopener noreferrer">${{ 2025: "2025년 사업보고서", 2024: "2024년 사업보고서", "2026Q3": "2026년 3분기보고서", SKB: "SK브로드밴드 2025년 사업보고서" }[k]}</a>`).join(", ")}`;
  }

  function peers() {
    $("peerServiceCard").style.display = D ? "" : "none";
    if (!D) return;
    const all = CODES.map((k) => D.companies[k]), row = (t, f, sub = "") => `<tr><td>${t}${sub ? `<small>${sub}</small>` : ""}</td>${all.map((c) => `<td>${f(c)}</td>`).join("")}</tr>`;
    const cell = (v, p) => `<strong>${won(v)}</strong> <small>${pc(p)}</small>`;
    $("peerService").innerHTML = `<thead><tr><th>2025년 (단말기 매입을 뺀 영업비용 대비)</th>${all.map((c) => `<th>${c.label}</th>`).join("")}</tr></thead><tbody>` +
      row("계열사 용역비 합계", (c) => cell(c.total["2025"], c.opex_pct)) +
      all[0].roles.map(({ key, name, what }) => row(name, (c) => { const r = R(c, key); return r["2025"] ? cell(r["2025"], r.opex_pct) + (r.labor === null ? "" : `<small class="sv-sub">인건비 ${key === "sales" ? "최대" : "약"} ${Math.round(r.labor_pct)}%</small>`) : "해당 없음"; }, what)).join("") +
      row("대리점 유치수수료", (c) => cell(c.commission["2025"], c.commission_pct), "계열·비계열 모두, 연간 비용 인식액") +
      row("인터넷 회선당 출동비", (c) => `${line(c.field_per_line["2025"])}${c.field_core_per_line["2025"] ? `<small class="sv-sub">순수 개통·AS ${line(c.field_core_per_line["2025"])}</small>` : '<small class="sv-sub">비계열 몫 미공시</small>'}`, "자회사에 준 금액 기준") +
      row("본사 인건비", (c) => won(c.payroll["2025"])) +
      `<tr><td></td>${CODES.map((k) => `<td><button class="im-link" data-svc-stock="${k}">흐름 보기</button></td>`).join("")}</tr></tbody>`;
  }

  let after = false;
  function open(k) { if (k && D) { role = k; render(); } scrollToSec("sec-service"); }
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-role],[data-svc],[data-svc-stock]");
    if (!t) return;
    if (t.dataset.role) { role = t.dataset.role; render(); }
    else if (t.dataset.svc !== undefined) open(t.dataset.svc);
    else { after = true; document.querySelector(`#companySwitcher [data-stock="${t.dataset.svcStock}"]`).click(); }
  });
  document.addEventListener("keydown", (e) => {
    const t = (e.key === "Enter" || e.key === " ") && e.target.closest?.("[data-role]");
    if (!t) return;
    e.preventDefault();
    role = t.dataset.role; render();
    document.querySelector(`[data-role="${role}"]`)?.focus();
  });
  // 비교 화면에서 넘어왔으면 회사 화면이 다 그려진 뒤 이 구역으로 간다
  const arrive = () => { if (after) { after = false; setTimeout(() => scrollToSec("sec-service"), 50); } };
  return { load, render, peers, arrive };
})();
