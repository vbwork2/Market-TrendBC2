const workspaceCleanups = new WeakMap();
const workspaceSelections = new WeakMap();
const publishedSnapshots = new WeakMap();

export default function ({parentElement, data: update, setTriggerValue}) {
// Dispose the previous render when Streamlit sends new data to the same component.
workspaceCleanups.get(parentElement)?.();
if (update.snapshot) {
  publishedSnapshots.set(parentElement, {version: update.snapshotVersion, content: update.snapshot});
}
const published = publishedSnapshots.get(parentElement);
if (!published || published.version !== update.snapshotVersion) {
  // A reconnected component can lose its browser cache while its server session survives.
  setTriggerValue("open_view", {page: "reload-snapshot"});
  return;
}
const data = {...published.content, ...update};
const root = parentElement.querySelector(".artifact-workspace");
const host = parentElement instanceof ShadowRoot ? parentElement.host : parentElement;
const events = new AbortController();
const byId = id => root.querySelector("#" + id);
const listen = (target, type, callback, options = {}) =>
  target.addEventListener(type, callback, {...options, signal: events.signal});
// Native Streamlit content (chat, downloads, operations) drawn under this page header, if any.
const NATIVE = data.native || null;
const NATIVE_ROUTES = data.nativeRoutes || {};
const canOperate = data.admin.length > 0;
const restrictedRoute = page => !canOperate && ["quan-tri", "luong-loc"].includes(page);
root.querySelectorAll(".nav[data-route]").forEach(link => {
  link.hidden = restrictedRoute(link.dataset.route);
});
const accountButton = root.querySelector("#account-user");
const hasProfile = Boolean(NATIVE_ROUTES["ho-so"]);
accountButton.hidden = !data.profileName;
root.querySelector(".side-foot").hidden = !accountButton.hidden;
const accountLabel = (data.accountName || data.profileName || "").trim() || "Người dùng";
const accountSub = data.profileName && accountLabel !== data.profileName
  ? `Hồ sơ · ${data.profileName}`
  : (data.profileName ? "Đang hoạt động" : "Chưa đăng nhập");
const accountInitial = (accountLabel[0] || "N").toUpperCase();
accountButton.replaceChildren();
const avatarEl = document.createElement("span");
avatarEl.className = "acc-avatar";
avatarEl.setAttribute("aria-hidden", "true");
avatarEl.textContent = accountInitial;
const infoEl = document.createElement("span");
infoEl.className = "acc-info nl";
const nameEl = document.createElement("strong");
nameEl.textContent = accountLabel;
const subEl = document.createElement("small");
subEl.textContent = hasProfile ? accountSub : "Đăng xuất";
infoEl.append(nameEl, subEl);
accountButton.append(avatarEl, infoEl);
accountButton.setAttribute("aria-label", hasProfile ? `Tài khoản: ${accountLabel}` : "Đăng xuất");
accountButton.title = `${accountLabel} · ${subEl.textContent}`;
listen(accountButton, "click", () => openNative(hasProfile ? "Hồ sơ" : "logout"));
const docEl = document.documentElement;
root.classList.toggle("native-host", !!NATIVE);
let pendingTimer = 0;
const clearPending = () => {
  clearTimeout(pendingTimer);
  pendingTimer = 0;
  host.removeAttribute("data-aw-request");
  const reportSelect = byId("wk-rep");
  if (reportSelect?.disabled) {
    reportSelect.disabled = false;
    reportSelect.value = data.reportWeek;
  }
};
const openNative = (page, details = {}) => {
  if (pendingTimer) return;
  if (page !== "follow-topic") {
    host.setAttribute("data-aw-request", "");
    pendingTimer = setTimeout(clearPending, 20000);
  }
  setTriggerValue("open_view", {page, ...details});
};
const session = {
  get(k) { try { return sessionStorage.getItem("bc02p-" + k); } catch (e) { return null; } },
  set(k, v) { try { sessionStorage.setItem("bc02p-" + k, v); } catch (e) {} },
};
const DATA = data.catalogue;
const STREAMS = data.streams;
const EXTRAS = data.extras;
byId("dataset-status").textContent = data.fixture
  ? "Dữ liệu fixture · Demo cục bộ"
  : `${data.catalogue.stories.length.toLocaleString("vi-VN")} tin đã xuất bản · Chỉ hiển thị snapshot qua publish gate`;
const notes = byId("toggle-notes");
root.classList.toggle("notes", notes.checked);
listen(notes, "change", () => root.classList.toggle("notes", notes.checked));
byId("artifact-brand").replaceChildren(document.createRange().createContextualFragment(data.brand));
root.querySelectorAll(".nav[data-route]").forEach(link => {
  const image = data.navMarks[link.dataset.route];
  if (image) link.style.setProperty("--nav-mark", `url("${image}")`);
});
byId("side-toggle").style.setProperty("--nav-mark", `url("${data.navMarks.toggle}")`);
const STREAM_IDS = ["newsletter_website", "search_engine", "web_crawl", "social_community"];
const STREAM_NAME = { newsletter_website: "RSS / Website", search_engine: "Tìm kiếm", web_crawl: "Web crawl", social_community: "Cộng đồng" };
const STREAM_DESC = { newsletter_website: "Báo, tạp chí, website qua RSS", search_engine: "Bing News, Naver Search", web_crawl: "Trang danh sách và sitemap", social_community: "Hỏi đáp cộng đồng công khai" };
const ENT = Object.fromEntries(EXTRAS.entities.map(e => [e.id, e]));
const ROLE = EXTRAS.roles;
const CAT = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)"];
// Labels from config/pipeline.yaml dimension_labels (BRD 3.3).
const DIM_NAME = data.dimensions;
const STREAM_COLOR = Object.fromEntries(STREAM_IDS.map((x, k) => [x, CAT[k]]));
const REASON = { outside_scope: "Ngoài phạm vi 4 scope", too_old: "Quá cũ so với cửa sổ thu thập", no_market_signal: "Chưa thấy tín hiệu thị trường", market_candidate: "Ứng viên thị trường", community_candidate: "Ứng viên từ cộng đồng", listing_page: "Trang danh sách, không phải bài" };
const MIN_WEEK = data.trends.minStories;
const SHIFT_MIN = data.trends.change;
const BASE_WEEKS = data.trends.baseline;
const SCOPE_SHORT = {...DATA.scopes, o_cu: "Ở cữ", cham_soc_sau_sinh: "Chăm sóc sau sinh",
  thai_san: "Thai sản", ho_tro_sinh_san: "IVF"};
const scopeOrder = ["o_cu", "cham_soc_sau_sinh", "thai_san", "ho_tro_sinh_san"];
const SCOPE_IDS = [...new Set([...scopeOrder, ...data.scopeOrder])]
  .filter(scope => Object.hasOwn(DATA.scopes, scope));
const KIND_ORDER = ["policy", "service", "price", "demand", "capacity", "funding", "technology"];
const KIND_SHORT = { policy: "Chính sách", service: "Dịch vụ", price: "Giá", demand: "Nhu cầu", capacity: "Quy mô", funding: "Vốn", technology: "Công nghệ" };
const HELD = data.held;
const MISSING = "[Chưa có thông tin]";
const S = DATA.stories;
const WEEKS = data.weeks;
const wLabel = w => { if (!w) return "—"; const p = w.split("-").map(Number); return `${p[2]}/${p[1]}`; };
const wRange = w => { if (!w) return "Chưa có kỳ"; const a = new Date(w + "T00:00:00"); const b = new Date(a); b.setDate(a.getDate() + 6); const f = x => `${String(x.getDate()).padStart(2, "0")}/${String(x.getMonth() + 1).padStart(2, "0")}`; return `${f(a)} – ${f(b)}/${b.getFullYear()}`; };
const fmt = (x, d = 0) => x == null || Number.isNaN(x) ? "–" : Number(x).toLocaleString("vi-VN", { maximumFractionDigits: d, minimumFractionDigits: d });
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const topicLabel = (d, t) => (DATA.topics[d] || {})[t] || t;

// ---------- state ----------
const store = {
  get(k, f) { try { const v = localStorage.getItem("bc02p-" + k); return v == null ? f : JSON.parse(v); } catch (e) { return f; } },
  set(k, v) { try { localStorage.setItem("bc02p-" + k, JSON.stringify(v)); } catch (e) {} },
};
const LIST_RESET = { q: "", scope: [], topic: [], country: [], weekFrom: "", weekTo: "", stream: [], dm: [], ev: [], minScore: 0, multi: false, flagged: false, followed: false, page: 0 };
const matchesChoice = (choices, value) => !choices.length || choices.includes(value);
const matchesAny = (choices, values) => !choices.length || values.some(value => choices.includes(value));
const toggleChoice = (choices, value) => value ? (choices.includes(value) ? choices.filter(item => item !== value) : [...choices, value]) : [];
const singleWeek = week => ({weekFrom: week, weekTo: week});
const previous = workspaceSelections.get(parentElement);
const profileName = data.profile?.name || "";
const reuseSelections = previous && previous.profileName === profileName && previous.fixture === data.fixture;
const state = reuseSelections ? previous.state : {
  week: WEEKS.length - 1,
  scope: store.get("scope", SCOPE_IDS[0]),
  list: { ...LIST_RESET, sort: "score", view: store.get("list-view", "list"),
    per: store.get("list-per", 15), top: store.get("list-top", 10),
    compact: store.get("list-compact", false) },
  stream: [], streamScope: [], dim: "",
  market: { country: "", kind: "", q: "", allWeeks: false, useProfile: !!data.profile },
};
if (reuseSelections) {
  // Keep the chosen calendar week even if the eight-week window moves.
  const week = WEEKS.indexOf(previous.weeks[state.week]);
  state.week = week < 0 || state.week === previous.weeks.length - 1 ? WEEKS.length - 1 : week;
}
state.follows = new Set(data.follows);
if (!SCOPE_IDS.includes(state.scope)) state.scope = SCOPE_IDS[0];
workspaceSelections.set(parentElement, {state, weeks: WEEKS, profileName, fixture: data.fixture});

// ---------- derived data ----------
const idx = Object.create(null);
for (const s of S) { ((idx[s.w] ||= {})[s.d] ||= []).push(s); }
// The trend and market views share the dimension filter.
let VIEW_DM = "";
const inWeekAll = (wi, d) => d ? ((idx[WEEKS[wi]] || {})[d] || []) : Object.values(idx[WEEKS[wi]] || {}).flat();
const inWeek = (wi, d) => VIEW_DM ? inWeekAll(wi, d).filter(s => s.dm === VIEW_DM) : inWeekAll(wi, d);
const DIM_PAGES = ["xu-huong", "thi-truong"];
function dimBar(rows) {
  const n = x => rows.filter(s => s.dm === x).length;
  return `<div class="frow dim-row dim-bar" role="group" aria-label="Chiều thông tin"><span class="tag">Chiều thông tin</span><button class="chip" data-vdm="" aria-pressed="${!state.dim}">Tất cả<b>${fmt(rows.length)}</b></button>${Object.keys(DIM_NAME).map(x => `<button class="chip" data-vdm="${x}" aria-pressed="${state.dim === x}">${esc(DIM_NAME[x])}<b>${fmt(n(x))}</b></button>`).join("")}${state.dim ? `<span class="disclaimer">Biểu đồ và bảng chỉ tính tin thuộc chiều “${esc(DIM_NAME[state.dim])}”. Bộ lọc dùng chung cho Xu hướng và Thị trường.</span>` : ""}</div>`;
}
const total = (wi, d) => inWeek(wi, d).length;
function topicStats(d, wi) {
  // Share of a scope's stories that mention each topic: selected week against the pooled previous weeks.
  const base = []; for (let i = Math.max(0, wi - BASE_WEEKS); i < wi; i++) base.push(i);
  const now = inWeek(wi, d), lt = now.length;
  const bRows = base.flatMap(i => inWeek(i, d)), bt = bRows.length;
  return { lt, bt, topics: Object.keys(DATA.topics[d] || {}).map(t => {
    const n = now.filter(s => s.tp.includes(t)).length, bn = bRows.filter(s => s.tp.includes(t)).length;
    return { id: t, label: topicLabel(d, t), n, bn, now: lt ? 100 * n / lt : 0, base: bt ? 100 * bn / bt : 0 };
  }).filter(r => r.n || r.bn) };
}
function shiftsFor(wi) {
  return data.shifts[WEEKS[wi]] || [];
}
const factsOf = rows => rows.flatMap(s => s.fx.map(f => ({ kind: f[0], entity: f[1], value: f[2], unit: f[3], asOf: f[4], eid: f[5] || "", s })));

// Rule-based period paragraph (about 200-300 words): descriptive only, every number from the rows.
function periodParagraph(wi) {
  const rows = inWeek(wi), n = rows.length, prev = wi ? total(wi - 1) : null;
  const range = wRange(WEEKS[wi]);
  const scopeCounts = SCOPE_IDS.map(d => [d, total(wi, d)]).sort((a, b) => b[1] - a[1]);
  const byC = Object.create(null); rows.forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]);
  const multi = rows.filter(s => s.n >= 2).length, flagged = rows.filter(s => s.f).length;
  const lead = [];
  lead.push(`Trong tuần ${range}, hệ thống xuất bản ${n} tin trên bốn scope${prev == null ? "" : `, ${n >= prev ? "tăng" : "giảm"} ${Math.abs(n - prev)} tin so với tuần trước (${prev} tin)`}.`);
  lead.push(`${DATA.scopes[scopeCounts[0][0]]} chiếm phần lớn với ${scopeCounts[0][1]} tin (${fmt(pc(scopeCounts[0][1], n))}%), tiếp theo là ${scopeCounts.slice(1).map(([d, k]) => `${DATA.scopes[d]} ${k} tin`).join(", ")}.`);
  const heldNote = SCOPE_IDS.filter(d => HELD[d] && wi === WEEKS.length - 1).map(d => `${DATA.scopes[d]} chỉ có ${total(wi, d)} tin vì kỳ mới chưa đạt publish gate, nên chưa so sánh được với các tuần trước`);
  if (heldNote.length) lead.push(heldNote.join("; ") + ".");
  if (cs.length) lead.push(`Tin tập trung ở ${cs.slice(0, 2).map(([c, k]) => `${c} (${fmt(pc(k, n))}%)`).join(" và ")}, phản ánh độ phủ nguồn hơn là quy mô thị trường.`);
  const shifts = [];
  for (const d of SCOPE_IDS) {
    const st = topicStats(d, wi); if (st.lt < MIN_WEEK || !st.bt) continue;
    const c = st.topics.filter(r => r.n >= 3).map(r => ({ ...r, diff: r.now - r.base }));
    const up = c.filter(r => r.diff >= SHIFT_MIN).sort((a, b) => b.diff - a.diff)[0], dn = c.filter(r => r.diff <= -SHIFT_MIN).sort((a, b) => a.diff - b.diff)[0];
    if (up) shifts.push({ dir: "up", d, ...up }); if (dn) shifts.push({ dir: "dn", d, ...dn });
  }
  const ups = shifts.filter(x => x.dir === "up").sort((a, b) => b.diff - a.diff).slice(0, 3), dns = shifts.filter(x => x.dir === "dn").sort((a, b) => a.diff - b.diff).slice(0, 2);
  const shiftText = [ups.length && `tăng rõ nhất là ${ups.map(x => `“${x.label}” ở ${SCOPE_SHORT[x.d]} (${fmt(x.base)}% → ${fmt(x.now)}%)`).join(", ")}`, dns.length && `giảm rõ nhất là ${dns.map(x => `“${x.label}” ở ${SCOPE_SHORT[x.d]} (${fmt(x.base)}% → ${fmt(x.now)}%)`).join(", ")}`].filter(Boolean).join("; ");
  const body = [];
  const figs = keyFigures(rows, 3);
  if (figs.length) body.push(`Các số liệu thị trường đáng chú ý gồm ${figs.map(f => `${ENT[f.eid]?.name || f.entity}: ${factText(f)} (${f.s.c})`).join("; ")}.`);
  if (shiftText) body.push(`So với bình quân bốn tuần trước, các chủ đề ${shiftText}.`);
  const pol = factsOf(rows).filter(f => f.kind === "policy");
  if (pol.length) { const by = {}; pol.forEach(f => by[f.s.c] = (by[f.s.c] || 0) + 1); const [c, k] = Object.entries(by).sort((a, b) => b[1] - a[1])[0]; body.push(`Ở mảng chính sách, ${c} có ${k} trên ${pol.length} số liệu chính sách được trích trong tuần.`); }
  const top = [...rows].sort((a, b) => b.n - a.n || b.sc - a.sc)[0];
  if (top) body.push(`Tin được nhiều nguồn độc lập cùng đưa nhất là “${top.t}” (${top.n} nguồn, ${top.c}).`);
  const ch = EXTRAS.changes.filter(c => c.after_week === WEEKS[wi]);
  if (ch.length) body.push(`Có ${ch.length} số liệu thay đổi so với tuần trước, chủ yếu ở ${[...new Set(ch.map(c => c.country))].join(", ")}.`);
  const tail = [];
  const streams = STREAM_IDS.map(x => [x, rows.filter(s => (s.st || []).includes(x)).length]).sort((a, b) => b[1] - a[1]);
  tail.push(`${streams[0] && STREAM_NAME[streams[0][0]]} và ${streams[1] && STREAM_NAME[streams[1][0]]} là hai luồng cho nhiều tin nhất (${fmt(pc(streams[0][1], n))}% và ${fmt(pc(streams[1][1], n))}%).`);
  tail.push(`Về độ tin cậy, chỉ ${fmt(pc(multi, n))}% tin có từ hai nguồn độc lập trở lên và ${fmt(pc(flagged, n))}% tin đang gắn cờ Tiêu điểm, vì vậy các con số trên cần được đối chiếu với nguồn gốc trước khi sử dụng.`);
  // Fill toward 200-300 words: lead and tail are kept, body sentences are added while the total stays under 300.
  const out = [...lead];
  for (const s of body) if (words([...out, s, ...tail].join(" ")) <= 300) out.push(s);
  out.push(...tail);
  const text = out.join(" ");
  return { text, words: words(text) };
}

// Published readings and their verified citations.
const CONF = ["", "Thấp", "Vừa", "Cao"];
function readingLimits(wi) {
  const rows = inWeek(wi), n = rows.length, byC = {};
  rows.forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]), two = cs.slice(0, 2), share = pc(two.reduce((a, e) => a + e[1], 0), n);
  const vn = byC["Việt Nam"] || 0, e0 = pc(rows.filter(s => s.e === "E0").length, n), multi = pc(rows.filter(s => s.n >= 2).length, n);
  return [`${fmt(share)}% tin đến từ ${two.map(e => e[0]).join(" và ")}, nên nhận định phản ánh chủ yếu hai thị trường này.`,
    `Việt Nam có ${vn} tin${vn ? ", chưa đủ để rút ra nhận định riêng" : ""}.`,
    `${fmt(e0)}% tin chỉ từ cộng đồng (E0); ${fmt(multi)}% tin có từ hai nguồn độc lập.`];
}
function readingBox(wi, full) {
  const week = WEEKS[wi];
  const reading = data.readings[week];
  if (!reading) {
    return `<section class="reading" id="reading">
      <span class="eyebrow">Nhận định kỳ · Tuần ${wRange(week)}</span>
      <div class="empty">Chưa có nhận định đã kiểm chứng cho kỳ này.</div>${NOTICE}
    </section>`;
  }
  const byId = new Map(S.map(story => [story.id, story]));
  const average = reading.cards.reduce((sum, card) => sum + card.conf, 0) / reading.cards.length;
  const cards = (full ? reading.cards : reading.cards.slice(0, 4)).map((card, index) => {
    const stories = card.ids.map(id => byId.get(id)).filter(Boolean);
    const first = stories[0];
    const citations = stories.map((story, ref) =>
      `<button class="ref" data-story="${esc(story.id)}|${story.w}"><b>S${ref + 1}</b> · ${esc(shortLabel(story.t, 34))}</button>`
    ).join("");
    return `<article class="rd-card">
      <div class="rd-top"><span class="rd-no">${String(index + 1).padStart(2, "0")}</span>
        <span class="pill info">${esc(SCOPE_SHORT[first?.d])}</span><span>${esc(first?.c)}</span></div>
      <h3>${esc(card.claim)}</h3><p class="why">${esc(card.why)}</p>
      ${full ? "" : '<button class="link more" data-more>Đọc lý do đầy đủ</button>'}
      <div class="rd-refs">${citations}</div>
      <div class="rd-conf"><span class="meter" data-level="${card.conf}"><i></i><i></i><i></i>
        <b>Chắc chắn: ${CONF[card.conf]}</b></span></div>
      ${card.watch ? `<p class="rd-watch"><b>Theo dõi tiếp:</b> ${esc(card.watch)}</p>` : ""}
    </article>`;
  }).join("");
  const thesis = reading.thesis ? `<h2 class="thesis">${esc(reading.thesis.text)}</h2>` : "";
  const paragraph = reading.paragraph;
  const limits = readingLimits(wi).map(text => `<li>${esc(text)}</li>`).join("");
  const details = full
    ? `<div class="rd-cols"><div class="insight"><b class="lbl">Tóm tắt kỳ · ${words(paragraph)} từ</b>
       <p class="paragraph">${esc(paragraph)}</p></div><div class="rd-side"><h4>Giới hạn của nhận định</h4>
       <ul>${limits}</ul></div></div>`
    : `<details><summary>Đọc đoạn tóm tắt kỳ (${words(paragraph)} từ)</summary><p class="paragraph">${esc(paragraph)}</p></details>`;
  const metadata = [reading.model, reading.version, `${fmt(reading.cost, 4)} USD`].map(esc).join(" · ");
  return `<section class="reading${full ? "" : " compact"}" id="reading">
    <div class="rd-head">
      <div class="controls" style="justify-content:space-between"><span class="eyebrow">Nhận định kỳ · Tuần ${wRange(week)}</span>
        <span class="controls"><span class="pill llm">Đã kiểm chứng</span>
          <span class="pill plain">${reading.cards.length} nhận định</span>
          <span class="pill plain">Chắc chắn TB: ${CONF[Math.round(average)] || "–"}</span></span>
      </div>${thesis}
      <p class="rd-by">Mỗi nhận định đối chiếu với các tin được dẫn bên dưới.</p>
    </div>
    <div class="rd-grid">${cards}</div>${paragraph ? details : ""}
    ${!full && reading.cards.length > 4 ? '<button class="btn" data-go="bao-cao">Đọc đủ nhận định</button>' : ""}
    <details class="rd-flow"><summary>Cách hệ thống tạo nhận định</summary>
      <p class="disclaimer">${metadata}</p>
    </details>${NOTICE}
  </section>`;
}

// ---------- tooltip ----------
const tip = byId("tip");
function moveTip(ev) { tip.style.left = Math.max(8, Math.min(ev.clientX + 14, innerWidth - tip.offsetWidth - 8)) + "px"; tip.style.top = Math.max(8, Math.min(ev.clientY + 14, innerHeight - tip.offsetHeight - 8)) + "px"; }
function hideTip() { tip.hidden = true; }
listen(root, "pointerover", e => { const el = e.target.closest("[data-tip]"); if (el) { tip.textContent = el.dataset.tip.replaceAll("<br>", "\n"); tip.hidden = false; moveTip(e); } });
listen(root, "pointermove", e => { if (!tip.hidden) moveTip(e); });
listen(root, "pointerout", e => { const el = e.target.closest("[data-tip]"); if (el && !el.contains(e.relatedTarget)) hideTip(); });

const NS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }
const observers = [];
function drawLater(svg, fn) { fn(); const o = new ResizeObserver(fn); o.observe(svg); observers.push(o); }
function heatStyle(p, max) { const a = Math.round(8 + 72 * Math.min(1, max ? p / max : 0)); return `background:color-mix(in oklab, var(--seq) ${a}%, var(--card));color:${a > 50 ? "var(--card)" : "var(--fg)"}`; }


// ---------- shared pieces ----------
function weekSelect(id) {
  return `<label class="controls"><span class="tag">Tuần</span><select id="${id}">${WEEKS.map((w, i) => `<option value="${i}" ${i === state.week ? "selected" : ""}>${wRange(w)}</option>`).join("")}</select></label>`;
}

function bindWeek(id) {
  byId(id).addEventListener("change", event => {
    state.week = Number(event.currentTarget.value);
    render();
  });
}

function bindChartScope(view, key) {
  view.querySelectorAll("[data-" + key + "]").forEach(button => button.addEventListener("click", () => {
    const scope = button.dataset[key];
    if (scope === state.scope) return;
    state.scope = scope;
    state.trendFocus = null;
    store.set("scope", scope);
    render();
  }));
}
function sparkline(series, sel, label) {
  const w = 200, h = 34, max = Math.max(...series, 1) * 1.1;
  const pts = series.map((v, i) => [4 + i * (w - 8) / Math.max(1, series.length - 1), h - 3 - (v / max) * (h - 8)]);
  const s = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, preserveAspectRatio: "none", role: "img", "aria-label": label });
  s.appendChild(svgEl("path", { d: `M${pts[0][0]},${h} L` + pts.map(p => p.join(",")).join(" L") + ` L${pts[pts.length - 1][0]},${h} Z`, fill: "var(--seq)", "fill-opacity": ".12" }));
  s.appendChild(svgEl("polyline", { points: pts.map(p => p.join(",")).join(" "), fill: "none", stroke: "var(--seq)", "stroke-width": 2, "vector-effect": "non-scaling-stroke" }));
  if (sel != null) s.appendChild(svgEl("line", { x1: pts[sel][0], x2: pts[sel][0], y1: 0, y2: h, stroke: "var(--fg)", "stroke-width": 1, "stroke-dasharray": "2 2", "vector-effect": "non-scaling-stroke" }));
  return s.outerHTML;
}
const NOTICE = '<p class="disclaimer">Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược.</p>';

// ---------- amounts, key figures, insight text ----------
// Same display rule as the translation layer: 만/万/萬/vạn = 10,000; 억/亿/億 = 100,000,000; 천 = 1,000.
const numOf = t => parseFloat(String(t).replace(/,(?=\d{3}\b)/g, "").replace(",", "."));
const bigFmt = n => Math.round(n).toLocaleString("vi-VN");
function plainAmount(v) {
  return String(v ?? "")
    .replace(/(\d[\d.,]*)\s*[억亿億]\s*(?:(\d[\d.,]*)\s*[만万萬])?/g, (m, a, b) => bigFmt(numOf(a) * 1e8 + (b ? numOf(b) * 1e4 : 0)))
    .replace(/(\d[\d.,]*)\s*(?:[만万萬]|vạn)\s*(?:(\d[\d.,]*)\s*천)?/g, (m, a, b) => bigFmt(numOf(a) * 1e4 + (b ? numOf(b) * 1e3 : 0)))
    .replace(/\s*원/g, " won").replace(/\s*円/g, " yên").replace(/\s*元/g, " tệ").replace(/\bwon\s+won\b/g, "won");
}
const hasNum = v => /\d/.test(v || "");
function factText(f) { const v = plainAmount(f.value), u = f.unit && f.unit !== MISSING && !v.toLowerCase().includes(String(f.unit).toLowerCase()) ? " " + f.unit : ""; return v + u; }
function keyFigures(rows, limit) {
  // Key figures: quantitative facts, preferring multi-source stories and market kinds; one per entity.
  const weight = { price: 3, capacity: 3, funding: 3, demand: 2, policy: 1, service: 1, technology: 0 };
  const seen = new Set();
  return factsOf(rows).filter(f => hasNum(f.value) && f.value !== MISSING && f.value.length <= 60 && f.entity && f.entity !== MISSING)
    .map(f => ({ ...f, w: (weight[f.kind] || 0) + (f.s.n >= 2 ? 3 : 0) + f.s.sc + (f.asOf && f.asOf !== MISSING ? .5 : 0) }))
    .sort((a, b) => b.w - a.w)
    .filter(f => { const k = (f.eid || f.entity) + f.kind; if (seen.has(k)) return false; seen.add(k); return true; })
    .slice(0, limit);
}
function figCard(f) {
  return `<button class="fig-card" data-story="${esc(f.s.id)}|${f.s.w}"><span class="meta"><span class="pill info">${KIND_SHORT[f.kind] || esc(f.kind)}</span><span class="pill ${f.s.n >= 2 ? "ok" : "plain"}">${esc(f.s.e)} · ${f.s.n} nguồn</span></span>
    <span class="big">${esc(factText(f))}</span><span class="ent">${esc(f.eid && ENT[f.eid] ? ENT[f.eid].name : f.entity)}</span>
    <span class="meta">${esc(f.s.c)} · ${esc(SCOPE_SHORT[f.s.d])}${f.asOf && f.asOf !== MISSING ? " · " + esc(f.asOf) : ""}${f.s.f ? ' · <span class="pill warn">Tiêu điểm</span>' : ""}</span></button>`;
}
const insight = (text, label = "Nhận định") => `<div class="insight"><b class="lbl">${esc(label)}</b><p>${esc(text)}</p></div>`;
const pc = (a, b) => b ? 100 * a / b : 0;
const words = t => String(t).replace(/<[^>]+>/g, " ").trim().split(/\s+/).filter(Boolean).length;
const strip = t => String(t).replace(/<[^>]+>/g, "");

// ---------- small SVG chart kit (hover tooltips, theme tokens) ----------
function lineChart(el, { labels, series, yMax, yFmt = v => fmt(v), height = 260, reverse = false, small = [] }) {
  const draw = () => {
    const W = el.clientWidth || 600, H = height, L = 40, R = series.some(s => s.endLabel && !s.hidden) ? 150 : 16, T = 12, B = 28, iw = W - L - R, ih = H - T - B;
    const max = yMax ?? Math.max(1, ...series.flatMap(s => s.values.filter(v => v != null))) * 1.1;
    const x = i => L + (labels.length > 1 ? i * iw / (labels.length - 1) : iw / 2);
    const y = v => reverse ? T + (v - 1) / Math.max(1, max - 1) * ih : T + ih - (v / max) * ih;
    let g = "";
    const ticks = reverse ? [...Array(Math.min(max, 8)).keys()].map(i => i + 1) : [0, .25, .5, .75, 1].map(f => f * max);
    for (const t of ticks) g += `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="var(--border)"/><text x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${reverse ? t : yFmt(t)}</text>`;
    labels.forEach((l, i) => { g += `<text x="${x(i)}" y="${H - 8}" text-anchor="middle">${esc(l)}</text>`; if (small.includes(i)) g += `<rect x="${x(i) - 10}" y="${T}" width="20" height="${ih}" fill="var(--muted)" opacity=".08"/>`; });
    for (const s of series) {
      if (s.hidden) continue;
      const pts = s.values.map((v, i) => v == null ? null : [x(i), y(v)]);
      let d = "", pen = false; pts.forEach(p => { if (!p) { pen = false; return; } d += (pen ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1); pen = true; });
      const op = s.dim ? .18 : 1;
      g += `<path class="ln" pathLength="1" d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.bold ? 3 : 2}" opacity="${op}" stroke-linejoin="round"/>`;
      pts.forEach((p, i) => { if (p) g += `<circle class="pt" style="--k:${i}" cx="${p[0]}" cy="${p[1]}" r="${s.bold ? 4 : 3}" fill="${s.color}" stroke="var(--card)" stroke-width="1.5" opacity="${op}"/>`; });
      const last = pts.map((p, i) => [p, i]).filter(e => e[0]).pop();
      if (last && s.endLabel) g += `<text x="${last[0][0] + 6}" y="${last[0][1] + 4}" class="lbl-strong" opacity="${op}">${esc(s.endLabel)}</text>`;
    }
    labels.forEach((l, i) => {
      const tipText = `<b>${esc(l)}</b>` + series.filter(s => !s.hidden).map(s => `<br>${esc(s.name)}: ${s.values[i] == null ? "–" : (reverse ? "hạng " + s.values[i] : yFmt(s.values[i]))}`).join("") + (small.includes(i) ? "<br>(tuần ít tin)" : "");
      g += `<rect x="${x(i) - iw / labels.length / 2}" y="${T}" width="${iw / labels.length}" height="${ih}" fill="transparent" data-tip="${esc(tipText)}"/>`;
    });
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="Biểu đồ đường">${g}</svg>`;
  };
  drawLater(el, draw);
}
function stackedBars(el, { labels, series, percent = true, height = 240 }) {
  const draw = () => {
    const W = el.clientWidth || 600, H = height, L = 40, R = 8, T = 10, B = 28, iw = W - L - R, ih = H - T - B;
    const totals = labels.map((_, i) => series.reduce((a, s) => a + (s.values[i] || 0), 0));
    const max = percent ? 100 : Math.max(1, ...totals) * 1.05, bw = Math.min(46, iw / labels.length * .62);
    let g = "";
    for (const f of [0, .25, .5, .75, 1]) { const v = f * max, yy = T + ih - f * ih; g += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" stroke="var(--border)"/><text x="${L - 6}" y="${yy + 4}" text-anchor="end">${fmt(v)}${percent ? "%" : ""}</text>`; }
    labels.forEach((l, i) => {
      const cx = L + (i + .5) * iw / labels.length; let acc = 0;
      series.forEach(s => {
        const raw = s.values[i] || 0, v = percent ? pc(raw, totals[i]) : raw, h = v / max * ih;
        if (h > 0) g += `<rect class="sb" style="--k:${i}" x="${cx - bw / 2}" y="${T + ih - (acc + v) / max * ih}" width="${bw}" height="${Math.max(0, h - 1.5)}" fill="${s.color}" rx="2" data-tip="<b>${esc(l)}</b><br>${esc(s.name)}: ${raw}${percent ? ` (${fmt(v)}%)` : ""}"/>`;
        acc += v;
      });
      g += `<text x="${cx}" y="${H - 8}" text-anchor="middle">${esc(l)}</text>`;
      if (!percent || totals[i] < MIN_WEEK) g += `<text x="${cx}" y="${T + ih - (percent ? 100 : totals[i]) / max * ih - 4}" text-anchor="middle">${percent ? "n=" + totals[i] : totals[i]}</text>`;
    });
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="Biểu đồ cột chồng">${g}</svg>`;
  };
  drawLater(el, draw);
}
function legendHtml(series) { return `<div class="legend">${series.map(s => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>`; }
function scatterChart(el, { points, xMax, yMin, yMax, height = 300, xLabel, yLabel }) {
  const draw = () => {
    const W = el.clientWidth || 600, H = height, L = 44, R = 16, T = 14, B = 36, iw = W - L - R, ih = H - T - B;
    const x = v => L + v / xMax * iw, y = v => T + ih - (v - yMin) / (yMax - yMin) * ih;
    let g = "";
    for (let v = 0; v <= xMax; v += xMax / 4) g += `<line x1="${x(v)}" x2="${x(v)}" y1="${T}" y2="${T + ih}" stroke="var(--border)"/><text x="${x(v)}" y="${T + ih + 14}" text-anchor="middle">${fmt(v)}%</text>`;
    const step = (yMax - yMin) / 4;
    for (let v = yMin; v <= yMax + .01; v += step) g += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="${Math.abs(v) < .01 ? "var(--muted)" : "var(--border)"}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v > 0 ? "+" : ""}${fmt(v)}</text>`;
    g += `<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" stroke="var(--muted)" stroke-dasharray="3 3"/>`;
    g += `<text x="${W - R}" y="${T + ih + 30}" text-anchor="end">${esc(xLabel)}</text><text x="${L}" y="${T - 2}" >${esc(yLabel)}</text>`;
    for (const [k, p] of [...points].sort((a, b) => b.r - a.r).entries()) {
      g += `<circle class="dot" style="--k:${k}" cx="${x(p.x)}" cy="${y(Math.max(yMin, Math.min(yMax, p.y)))}" r="${p.r}" fill="${p.color}" fill-opacity=".75" stroke="var(--card)" stroke-width="2" data-tip="${esc(p.tip)}" ${p.topic ? `data-topic="${p.topic}"` : ""} style="cursor:pointer"/>`;
      // Flip the label to the left of the dot when it would run past the plot edge.
      const flip = p.label && x(p.x) + p.r + 3 + p.label.length * 6.6 > W - R;
      if (p.label) g += `<text x="${flip ? x(p.x) - p.r - 3 : x(p.x) + p.r + 3}" y="${y(Math.max(yMin, Math.min(yMax, p.y))) + 4}" text-anchor="${flip ? "end" : "start"}" class="lbl-strong">${esc(p.label)}</text>`;
    }
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="Biểu đồ phân tán">${g}</svg>`;
  };
  drawLater(el, draw);
}
function shortLabel(t, n = 22) { return t.length > n ? t.slice(0, n - 1) + "…" : t; }

// ---------- routing ----------
const PAGES = { "cua-toi": renderMine, "tong-quan": renderOverview, "xu-huong": renderTrends, "thi-truong": renderMarket, "tin-nguon": renderStories, "hoi-dap": renderChat, "bao-cao": renderReports, "luong-loc": renderStreams, "quan-tri": renderAdmin };
const streamPills = s => (s.st || []).map(x => `<span class="pill plain sp"><i style="background:${STREAM_COLOR[x]}"></i>${esc(STREAM_NAME[x] || x)}</span>`).join("");
function route() {
  if (NATIVE) return NATIVE.route;
  const h = location.hash.slice(1);
  if (Object.hasOwn(PAGES, h) && !restrictedRoute(h)) return h;
  return Object.hasOwn(PAGES, data.route) && !restrictedRoute(data.route) ? data.route : "tong-quan";
}
function render() {
  observers.splice(0).forEach(o => o.disconnect()); hideTip();
  const r = route();
  root.querySelectorAll(".nav").forEach(a => { if (a.dataset.route === r) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  VIEW_DM = DIM_PAGES.includes(r) ? state.dim : "";
  const view = byId("view");
  const needsStories = !["cua-toi", "luong-loc", "quan-tri", "hoi-dap"].includes(r);
  if (NATIVE && !NATIVE.below) {
    renderNativeHeader(view);
  } else if (needsStories && !WEEKS.length) {
    view.innerHTML = `<header class="page"><h1>${PAGE_NAMES[r]}</h1></header>
      <section class="panel"><h2>Chưa có kỳ xuất bản</h2>
        <p class="lede">Giao diện hiển thị dữ liệu khi có snapshot qua publish gate.</p>
      </section>${NOTICE}`;
  } else {
    PAGES[r](view);
  }
  afterRender(r);
}
function showRoute() {
  closeDrawer(true);
  render();
  root.scrollIntoView({block: "start"});
}
function setHash(page, push = true) {
  if (location.hash === "#" + page) return;
  if (push) history.pushState(null, "", "#" + page); else history.replaceState(null, "", "#" + page);
}
// Pages drawn here change at once; pages with Streamlit content ask the server for them.
function go(page, push = true) {
  if (restrictedRoute(page)) return;
  const target = NATIVE_ROUTES[page];
  if (target && !(NATIVE && NATIVE.page === target)) {
    const details = target === "Báo cáo" && state.week >= 0 && state.week < WEEKS.length - 1
      ? {week: WEEKS[state.week]} : {};
    openNative(target, details);
    return;
  }
  if (!target && NATIVE) {
    openNative("route", {route: page});
    return;
  }
  setHash(page, push);
  showRoute();
}
listen(window, "hashchange", () => {
  const h = location.hash.slice(1);
  // Anchors inside the Streamlit content are not workspace pages.
  if (!Object.hasOwn(PAGES, h) && !Object.hasOwn(NATIVE_ROUTES, h)) return;
  if (NATIVE ? h !== NATIVE.route : Object.hasOwn(NATIVE_ROUTES, h)) go(h, false);
  else showRoute();
});

// Overview.
function briefLines(wi) {
  const lines = [];
  for (const d of SCOPE_IDS) {
    const st = topicStats(d, wi);
    if (st.lt < MIN_WEEK) { lines.push([SCOPE_SHORT[d], `Chưa so sánh được: tuần này chỉ có ${st.lt} tin${HELD[d] && wi === WEEKS.length - 1 ? " (kỳ mới chưa đạt publish gate)" : ""}.`]); continue; }
    if (!st.bt) { lines.push([SCOPE_SHORT[d], "Chưa có tuần trước để so sánh."]); continue; }
    const c = st.topics.filter(r => r.n >= 3).map(r => ({ ...r, diff: r.now - r.base }));
    const up = c.filter(r => r.diff >= SHIFT_MIN).sort((a, b) => b.diff - a.diff)[0];
    const dn = c.filter(r => r.diff <= -SHIFT_MIN).sort((a, b) => a.diff - b.diff)[0];
    const parts = [];
    if (up) parts.push(`<button class="link" data-topic="${d}|${up.id}">${esc(up.label)}</button> <span class="up">tăng từ ${fmt(up.base)}% lên ${fmt(up.now)}%</span> tin của scope`);
    if (dn) parts.push(`<button class="link" data-topic="${d}|${dn.id}">${esc(dn.label)}</button> <span class="down">giảm từ ${fmt(dn.base)}% xuống ${fmt(dn.now)}%</span>`);
    lines.push([SCOPE_SHORT[d], (parts.length ? parts.join(". ") : `Không chủ đề nào đổi quá ${SHIFT_MIN} điểm %`) + `. (${st.lt} tin)`]);
  }
  const facts = factsOf(inWeek(wi)).filter(f => f.kind === "policy");
  if (facts.length) {
    const by = {}; for (const f of facts) by[f.s.c] = (by[f.s.c] || 0) + 1;
    const [c, n] = Object.entries(by).sort((a, b) => b[1] - a[1])[0];
    lines.push(["Quốc gia", `<button class="link" data-market="${esc(c)}|policy">${esc(c)}</button> có <strong>${n} trong ${facts.length}</strong> số liệu chính sách của tuần (${fmt(100 * n / facts.length)}%).`]);
  }
  return lines;
}
function keyFigure(s) {
  const ok = f => f[2] && f[2] !== MISSING && f[2].length <= 28;
  const pick = s.fx.find(f => ["price", "capacity", "funding", "demand"].includes(f[0]) && ok(f)) || s.fx.find(ok);
  return pick ? [pick[2], pick[1]] : null;
}
function itemHtml(s) {
  const k = keyFigure(s);
  return `<div class="item" role="button" tabindex="0" data-story="${esc(s.id)}|${s.w}">
    <div class="fig">${k ? esc(k[0]) + `<small>${esc(k[1])}</small>` : `<span class="pill plain">${s.n} nguồn</span>`}</div>
    <div><h3>${esc(s.t)}</h3><div class="meta"><span class="pill info">${esc(SCOPE_SHORT[s.d])}</span>${esc(s.c)} · ${esc(s.e)} · ${s.n} nguồn độc lập · Đăng ${esc(s.p)}${s.f ? ' <span class="pill warn">Tiêu điểm</span>' : ""}</div></div>
    <span class="link">Chi tiết</span></div>`;
}
function renderOverview(v) {
  const wi = state.week, w = WEEKS[wi];
  const totals = WEEKS.map((_, i) => total(i));
  const rows = inWeek(wi), prev = wi ? totals[wi - 1] : null;
  const sh = shiftsFor(wi), ups = sh.filter(r => r.diff > 0).length, downs = sh.length - ups;
  const multi = rows.filter(s => s.n >= 2).length, flagged = rows.filter(s => s.f).length;
  const byC = Object.create(null); rows.forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]);
  const top2 = cs.slice(0, 2), top2share = rows.length ? 100 * top2.reduce((a, b) => a + b[1], 0) / rows.length : 0;
  const pct = n => fmt(rows.length ? 100 * n / rows.length : 0);
  const hot = [...rows].sort((a, b) => b.n - a.n || b.sc - a.sc).slice(0, 6);
  v.innerHTML = `
  <header class="page"><div><h1>Tổng quan · Tuần ${wRange(w)}</h1><p class="sub">So với ${Math.min(BASE_WEEKS, wi)} tuần trước. ${fmt(rows.length)} tin đã xuất bản trong tuần.</p></div>${weekSelect("wk")}</header>
  <div class="note">Đổi tuần để xem số liệu, nhận định và biểu đồ của kỳ đó. Bấm vào thẻ hoặc tin để xem chi tiết.</div>
  ${heroBox(wi)}
  ${readingBox(wi, false)}
  <section class="panel" id="shift"><div class="panel-head"><div><h2>Chủ đề thay đổi tỷ trọng</h2><p class="lede">Phần trăm tin của scope có nhắc chủ đề (một tin có thể thuộc nhiều chủ đề). Chấm xám: ${Math.min(BASE_WEEKS, wi)} tuần trước gộp lại. Chấm màu: tuần đang chọn. Bấm dòng để mở chủ đề.</p></div>
    <div class="chips" role="group" aria-label="Chọn scope">${SCOPE_IDS.map(d => `<button class="chip" data-scope="${d}" aria-pressed="${d === state.scope}">${esc(SCOPE_SHORT[d])}</button>`).join("")}</div></div>
    <div class="legend"><span><i style="background:var(--base-dot)"></i>Các tuần trước</span><span><i style="background:var(--up)"></i>Tuần này, tăng</span><span><i style="background:var(--down)"></i>Tuần này, giảm</span><span>Dòng mờ: dưới 3 tin</span></div>
    <div id="shift-box"></div>
    ${insight(shiftInsight(state.scope, wi))}</section>
  <section class="panel"><div><h2>Diễn biến 8 tuần · ${esc(DATA.scopes[state.scope])}</h2><p class="lede">Tỷ trọng (%) từng chủ đề theo tuần. Cột viền đậm là tuần đang chọn. Ô gạch chéo: tuần có dưới ${MIN_WEEK} tin. Bấm ô để mở chủ đề.</p></div>
    <div class="scroll"><table class="heat" id="heat"></table></div>${insight(heatInsight(state.scope, wi))}</section>
  <section class="panel"><div class="panel-head"><div><h2>Điều đáng chú ý</h2><p class="lede">Tin của tuần, xếp theo số nguồn độc lập rồi điểm xếp hạng. Bấm để xem chi tiết.</p></div><button class="btn" data-go="tin-nguon" data-filter="week">Xem tất cả ${rows.length} tin</button></div>
    <div class="items">${hot.map(itemHtml).join("") || '<div class="empty">Chưa có tin trong tuần này.</div>'}</div>
    ${hot.length ? insight(`${hot.filter(s => s.n >= 2).length} trong ${hot.length} tin nổi bật có từ hai nguồn độc lập. Các tin này đến từ ${[...new Set(hot.map(s => s.c))].join(", ")} và thuộc ${[...new Set(hot.map(s => SCOPE_SHORT[s.d]))].join(", ")}. ${hot.some(s => s.f) ? `${hot.filter(s => s.f).length} tin đang gắn cờ Tiêu điểm.` : "Không tin nào trong nhóm này bị gắn cờ."}`) : ""}
  </section>
  <section class="panel"><h2>Độ tin cậy của tuần</h2>
    <div class="quality"><span><b>${fmt(rows.length)}</b> tin</span><span><b>${multi}</b> tin (${pct(multi)}%) có từ 2 nguồn độc lập</span><span><b>${flagged}</b> tin (${pct(flagged)}%) gắn cờ Tiêu điểm</span><span><b>${fmt(top2share)}%</b> tin từ ${top2.map(c => esc(c[0])).join(" và ")}</span>${wi === WEEKS.length - 1 && Object.keys(HELD).length ? `<span><span class="pill warn">Đang giữ</span> ${Object.entries(HELD).map(([scope, value]) => `${esc(SCOPE_SHORT[scope])}: ${esc(value)}`).join(" · ")}</span>` : ""}</div>
    <div class="grid2"><div><h4 style="margin:0 0 6px;font-size:13px;color:var(--muted);font-weight:500">Mức bằng chứng theo scope (tuần này)</h4><div class="chart" id="ev-chart" style="min-height:200px"></div>${legendHtml(EV_SERIES)}</div>
      <div><h4 style="margin:0 0 6px;font-size:13px;color:var(--muted);font-weight:500">Tỷ lệ tin ≥ 2 nguồn và tin Tiêu điểm, 8 tuần</h4><div class="chart" id="q-chart" style="min-height:200px"></div>${legendHtml([{ name: "≥ 2 nguồn độc lập", color: "var(--c3)" }, { name: "Tiêu điểm", color: "var(--c2)" }])}</div></div>
    ${insight(qualityInsight(wi))}
    <div class="quality"><span class="tag">Tin theo luồng</span>${STREAM_IDS.map(x => { const n = rows.filter(s => (s.st || []).includes(x)).length; return `<button class="link" data-stream="${x}" data-tip="${esc(STREAM_DESC[x])}. Bấm để xem bộ lọc của luồng.">${esc(STREAM_NAME[x])}: <b>${n}</b> (${pct(n)}%)</button>`; }).join("")}</div>${NOTICE}</section>`;
  bindWeek("wk");
  bindChartScope(v, "scope");
  renderShift(byId("shift-box"), state.scope, wi);
  renderHeat(byId("heat"), state.scope, wi);
  stackedBars(byId("ev-chart"), { labels: SCOPE_IDS.map(d => SCOPE_SHORT[d]), series: EV_SERIES.map(e => ({ ...e, values: SCOPE_IDS.map(d => inWeek(wi, d).filter(s => s.e === e.code).length) })), height: 200 });
  lineChart(byId("q-chart"), { labels: WEEKS.map(wLabel), height: 200, yMax: 50, yFmt: v => fmt(v) + "%", small: WEEKS.map((_, i) => i).filter(i => total(i) < MIN_WEEK),
    series: [{ name: "≥ 2 nguồn độc lập", color: "var(--c3)", values: WEEKS.map((_, i) => pc(inWeek(i).filter(s => s.n >= 2).length, total(i))) },
             { name: "Tiêu điểm", color: "var(--c2)", values: WEEKS.map((_, i) => pc(inWeek(i).filter(s => s.f).length, total(i))) }] });
}

// Ordered evidence levels use one hue light to dark; E0 keeps a separate warning hue.
const EV_SERIES = [
  { code: "E4", name: "E4 · Nghiên cứu", color: "color-mix(in oklab, var(--seq) 100%, var(--card))" },
  { code: "E3", name: "E3 · Cơ quan công quyền", color: "color-mix(in oklab, var(--seq) 78%, var(--card))" },
  { code: "E2", name: "E2 · Nhiều nguồn", color: "color-mix(in oklab, var(--seq) 56%, var(--card))" },
  { code: "E1", name: "E1 · Một nguồn", color: "color-mix(in oklab, var(--seq) 34%, var(--card))" },
  { code: "E0", name: "E0 · Chỉ cộng đồng / nghi quảng cáo", color: "var(--c2)" },
];
// Headline statistics of the week: computed from the published stories, each with a mini visual.
function segBar(parts, total) {
  return `<span class="seg" role="img" aria-label="${esc(parts.map(p => `${p.name} ${p.v}`).join(", "))}">${parts.filter(p => p.v).map(p => `<i style="flex:${p.v};background:${p.color}" data-tip="${esc(p.name)}: ${p.v} (${fmt(pc(p.v, total))}%)"></i>`).join("")}</span>`;
}
function heroSpark(series, sel) {
  const w = 240, h = 56, max = Math.max(...series, 1) * 1.12;
  const pts = series.map((v, i) => [4 + i * (w - 8) / Math.max(1, series.length - 1), h - 4 - (v / max) * (h - 10)]);
  const line = pts.map(p => p.map(n => n.toFixed(1)).join(",")).join(" L");
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="Số tin 8 tuần: ${series.join(", ")}">
    <defs><linearGradient id="sg-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D9488" stop-opacity=".35"/><stop offset="1" stop-color="#0D9488" stop-opacity="0"/></linearGradient>
    <linearGradient id="sg-line" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#F43F5E"/><stop offset="1" stop-color="#0D9488"/></linearGradient></defs>
    <path d="M${pts[0][0]},${h} L${line} L${pts[pts.length - 1][0]},${h} Z" fill="url(#sg-fill)"/>
    <path d="M${line}" fill="none" stroke="url(#sg-line)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
    <circle cx="${pts[sel][0]}" cy="${pts[sel][1]}" r="4.5" fill="#0D9488" stroke="var(--card)" stroke-width="2"/></svg>`;
}
function ring(p, label) {
  const r = 26, c = 2 * Math.PI * r, f = Math.max(0, Math.min(1, p / 100));
  return `<svg class="ring" viewBox="0 0 64 64" role="img" aria-label="${esc(label)}"><circle cx="32" cy="32" r="${r}" fill="none" stroke="var(--border)" stroke-width="7"/>
    <circle cx="32" cy="32" r="${r}" fill="none" stroke="url(#ring-g)" stroke-width="7" stroke-linecap="round" stroke-dasharray="${(c * f).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 32 32)"/>
    <defs><linearGradient id="ring-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F43F5E"/><stop offset="1" stop-color="#FDA481"/></linearGradient></defs></svg>`;
}
function heroBox(wi) {
  const rows = inWeek(wi), n = rows.length, prev = wi ? total(wi - 1) : null;
  if (!n) return "";
  const totals = WEEKS.map((_, i) => total(i));
  const sh = shiftsFor(wi).sort((a, b) => b.diff - a.diff), up = sh[0] && sh[0].diff > 0 ? sh[0] : null, dn = sh.length && sh[sh.length - 1].diff < 0 ? sh[sh.length - 1] : null;
  const lead = up || dn;
  const scopes = SCOPE_IDS.map((d, k) => ({ name: DATA.scopes[d], short: SCOPE_SHORT[d], d, v: total(wi, d), color: CAT[k] })).sort((a, b) => b.v - a.v);
  const byC = Object.create(null); rows.forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]);
  const cParts = [...cs.slice(0, 4).map(([c, v], k) => ({ name: c, v, color: CAT[k] })), { name: "Khác", v: cs.slice(4).reduce((a, e) => a + e[1], 0), color: "var(--c-other)" }];
  const strs = STREAM_IDS.map((x, k) => ({ name: STREAM_NAME[x], x, v: rows.filter(s => (s.st || []).includes(x)).length, color: CAT[k] })).sort((a, b) => b.v - a.v);
  const multi = rows.filter(s => s.n >= 2).length, flagged = rows.filter(s => s.f).length, e0 = rows.filter(s => s.e === "E0").length;
  const facts = factsOf(rows), changes = EXTRAS.changes.filter(c => c.after_week === WEEKS[wi]).length;
  const ups = sh.filter(r => r.diff > 0).length, downs = sh.length - ups;
  const held = SCOPE_IDS.filter(d => HELD[d] && wi === WEEKS.length - 1);
  const shiftBars = r => { const m = Math.max(r.base, r.now, 1); return `<span class="pair" title="Trước: bình quân ${Math.min(BASE_WEEKS, wi)} tuần trước. Nay: tuần đang chọn."><span><em>Trước</em><i style="width:${(100 * r.base / m).toFixed(1)}%" class="b"></i><b>${fmt(r.base)}%</b></span><span><em>Nay</em><i style="width:${(100 * r.now / m).toFixed(1)}%" class="${r.diff >= 0 ? "u" : "d"}"></i><b>${fmt(r.now)}%</b></span></span>`; };
  return `<section class="stats-hero" aria-labelledby="h-hero">
    <div class="sh-head"><div><span class="eyebrow">Số liệu chủ lực · Tuần ${wRange(WEEKS[wi])}</span>
      <h2 id="h-hero"><span class="num">${fmt(n)}</span> tin · <span class="num">${scopes.filter(s => s.v).length}</span> scope · <span class="num">${cs.length}</span> quốc gia</h2></div>
      <div class="sh-chips"><span class="pill ${ups ? "ok" : "plain"}">${ups} chủ đề tăng tỷ trọng</span><span class="pill ${downs ? "warn" : "plain"}">${downs} chủ đề giảm</span><span class="pill info">${facts.length} số liệu mới</span><span class="pill plain">${changes} số liệu thay đổi</span></div></div>
    <div class="sh-body">
      ${lead ? `<button class="lead-card" data-topic="${lead.d}|${lead.id}">
        <span class="eyebrow">Insight nổi bật nhất tuần</span>
        <span class="mega ${lead.diff >= 0 ? "g-up" : "g-down"}">${lead.diff >= 0 ? "+" : "−"}${fmt(Math.abs(lead.diff))}<small>điểm</small></span>
        <span class="lead-title">${esc(lead.label)}</span>
        <span class="lead-sub">${lead.diff >= 0 ? "Tăng" : "Giảm"} tỷ trọng mạnh nhất trong ${esc(DATA.scopes[lead.d])}: chiếm ${fmt(lead.now)}% tin tuần này, so với ${fmt(lead.base)}% bình quân ${Math.min(BASE_WEEKS, wi)} tuần trước.</span>
        ${shiftBars(lead)}
        <span class="lead-foot">${lead.n} trên ${total(wi, lead.d)} tin · Bấm để mở chủ đề →</span></button>` : `<div class="lead-card"><span class="eyebrow">Insight nổi bật nhất tuần</span><span class="lead-title">Không chủ đề nào đổi quá ${SHIFT_MIN} điểm %</span></div>`}
      <div class="stat-grid">
        <button class="stat" data-go="tin-nguon" data-filter="week"><span class="s-label">Tin đã xuất bản</span><span class="s-value">${fmt(n)}</span>
          <span class="s-delta ${prev != null && n >= prev ? "up" : "down"}">${prev == null ? "Tuần đầu tiên" : `${n >= prev ? "▲ +" : "▼ −"}${fmt(Math.abs(n - prev))} so với tuần trước`}</span>${heroSpark(totals, wi)}
          <span class="s-note">${held.length ? `${held.map(d => SCOPE_SHORT[d]).join(", ")} đang bị giữ ở publish gate.` : `Cao nhất 8 tuần: ${Math.max(...totals)} tin.`}</span></button>
        ${dn && dn !== lead ? `<button class="stat" data-topic="${dn.d}|${dn.id}"><span class="s-label">Giảm tỷ trọng mạnh nhất</span><span class="s-value g-down">−${fmt(Math.abs(dn.diff))}<small> điểm</small></span><span class="s-note strong">${esc(shortLabel(dn.label, 44))}</span>${shiftBars(dn)}<span class="s-note">${esc(DATA.scopes[dn.d])}</span></button>`
          : sh[1] ? `<button class="stat" data-topic="${sh[1].d}|${sh[1].id}"><span class="s-label">Tăng mạnh thứ hai</span><span class="s-value g-up">+${fmt(sh[1].diff)}<small> điểm</small></span><span class="s-note strong">${esc(shortLabel(sh[1].label, 44))}</span>${shiftBars(sh[1])}<span class="s-note">${esc(DATA.scopes[sh[1].d])}</span></button>` : ""}
        <button class="stat" data-tscope="${scopes[0].d}"><span class="s-label">Scope sôi động nhất</span><span class="s-value">${fmt(pc(scopes[0].v, n))}<small>%</small></span><span class="s-note strong">${esc(scopes[0].name)} · ${scopes[0].v} tin</span>${segBar(scopes, n)}<span class="s-legend">${scopes.map(s => `<span><i style="background:${s.color}"></i>${esc(s.short)} ${s.v}</span>`).join("")}</span></button>
        <button class="stat" data-market="${esc(cs[0][0])}|"><span class="s-label">Thị trường được nhắc nhiều nhất</span><span class="s-value">${fmt(pc(cs[0][1], n))}<small>%</small></span><span class="s-note strong">${esc(cs[0][0])} · ${cs[0][1]} tin</span>${segBar(cParts, n)}<span class="s-legend">${cParts.map(p => `<span><i style="background:${p.color}"></i>${esc(p.name)}</span>`).join("")}</span></button>
        <button class="stat" data-stream="${strs[0].x}"><span class="s-label">Luồng tin chính</span><span class="s-value">${fmt(pc(strs[0].v, n))}<small>%</small></span><span class="s-note strong">${esc(strs[0].name)} · ${strs[0].v} tin</span>${segBar(strs, strs.reduce((a, s) => a + s.v, 0))}<span class="s-legend">${strs.map(s => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</span></button>
        <button class="stat" data-go="tin-nguon" data-filter="multi"><span class="s-label">Độ tin cậy</span><span class="s-row">${ring(pc(multi, n), `${fmt(pc(multi, n))}% tin có từ 2 nguồn`)}<span style="display:grid;gap:4px"><span class="s-value">${fmt(pc(multi, n))}<small>%</small></span><span class="s-note">tin có ≥ 2 nguồn độc lập</span></span></span>
          <span class="s-note">${fmt(pc(flagged, n))}% tin Tiêu điểm · ${fmt(pc(e0, n))}% mức E0</span></button>
      </div>
    </div>
    <div class="sh-foot">${insight(heroInsight(wi, { n, prev, lead, scopes, cs, strs, multi, flagged }), "Đọc nhanh")}</div>
  </section>`;
}
function heroInsight(wi, x) {
  const parts = [];
  parts.push(`Tuần này có ${x.n} tin${x.prev == null ? "" : `, ${x.n >= x.prev ? "nhiều hơn" : "ít hơn"} tuần trước ${Math.abs(x.n - x.prev)} tin`}, trong đó ${x.scopes[0].name} chiếm ${fmt(pc(x.scopes[0].v, x.n))}%.`);
  if (x.lead) parts.push(`Thay đổi đáng chú ý nhất là “${x.lead.label}” ${x.lead.diff >= 0 ? "tăng" : "giảm"} ${fmt(Math.abs(x.lead.diff))} điểm tỷ trọng ở ${DATA.scopes[x.lead.d]}.`);
  parts.push(`${x.cs[0][0]} và ${x.cs[1] ? x.cs[1][0] : ""} chiếm ${fmt(pc(x.cs[0][1] + (x.cs[1] ? x.cs[1][1] : 0), x.n))}% số tin; ${x.strs[0].name} là luồng cho nhiều tin nhất.`);
  parts.push(`Chỉ ${fmt(pc(x.multi, x.n))}% tin có từ hai nguồn độc lập, nên các con số cần đối chiếu nguồn trước khi dùng.`);
  return parts.join(" ");
}
function shiftInsight(d, wi) {
  const st = topicStats(d, wi);
  if (st.lt < MIN_WEEK) return `Tuần này ${DATA.scopes[d]} chỉ có ${st.lt} tin, dưới ngưỡng ${MIN_WEEK} tin, nên các thay đổi tỷ trọng ở trên chưa đủ mẫu để đọc thành xu hướng.`;
  if (!st.bt) return "Chưa có tuần trước để so sánh.";
  const c = st.topics.map(r => ({ ...r, diff: r.now - r.base })).sort((a, b) => b.diff - a.diff);
  const up = c.filter(r => r.diff >= SHIFT_MIN && r.n >= 3), dn = c.filter(r => r.diff <= -SHIFT_MIN && r.n >= 3), flat = c.filter(r => Math.abs(r.diff) < SHIFT_MIN).length;
  const biggest = [...c].sort((a, b) => b.now - a.now)[0];
  return `Trong ${st.lt} tin ${DATA.scopes[d]} tuần này, “${biggest.label}” vẫn là chủ đề được nhắc nhiều nhất (${fmt(biggest.now)}%). ${up.length ? `${up.length} chủ đề tăng tỷ trọng rõ, mạnh nhất là “${up[0].label}” (+${fmt(up[0].diff, 1)} điểm).` : "Không chủ đề nào tăng quá " + SHIFT_MIN + " điểm."} ${dn.length ? `${dn.length} chủ đề giảm, rõ nhất là “${dn[dn.length - 1].label}” (−${fmt(Math.abs(dn[dn.length - 1].diff), 1)} điểm).` : ""} ${flat} chủ đề còn lại đổi dưới ${SHIFT_MIN} điểm. Mức thay đổi tính trên ${st.lt} tin tuần này và ${st.bt} tin của các tuần trước.`;
}
function heatInsight(d, wi) {
  const totals = WEEKS.map((_, i) => total(i, d)), ok = WEEKS.map((_, i) => i).filter(i => totals[i] >= MIN_WEEK);
  if (ok.length < 2) return `Chỉ ${ok.length} tuần có từ ${MIN_WEEK} tin trở lên, chưa đủ để nhận xét diễn biến.`;
  const ids = Object.keys(DATA.topics[d] || {});
  const share = (t, i) => pc(inWeek(i, d).filter(s => s.tp.includes(t)).length, totals[i]);
  const leaders = {}; ok.forEach(i => { const top = ids.map(t => [t, share(t, i)]).sort((a, b) => b[1] - a[1])[0]; leaders[top[0]] = (leaders[top[0]] || 0) + 1; });
  const [lead, cnt] = Object.entries(leaders).sort((a, b) => b[1] - a[1])[0];
  const last3 = ok.slice(-3);
  const rising = last3.length === 3 ? ids.filter(t => share(t, last3[0]) < share(t, last3[1]) && share(t, last3[1]) < share(t, last3[2]) && share(t, last3[2]) >= 5) : [];
  const spread = ids.map(t => { const v = ok.map(i => share(t, i)); return [t, Math.max(...v) - Math.min(...v)]; }).sort((a, b) => b[1] - a[1])[0];
  return `Trong ${ok.length} tuần đủ mẫu, “${topicLabel(d, lead)}” dẫn đầu ${cnt} tuần. ${rising.length ? `${rising.map(t => `“${topicLabel(d, t)}”`).join(", ")} tăng tỷ trọng liên tục trong ba tuần đủ mẫu gần nhất.` : "Không chủ đề nào tăng liên tục ba tuần đủ mẫu gần nhất."} Chủ đề biến động nhiều nhất là “${topicLabel(d, spread[0])}”, dao động khoảng ${fmt(spread[1])} điểm giữa các tuần. Biến động lớn có thể đến từ việc thêm hoặc bớt nguồn, không chỉ từ thị trường.`;
}
function qualityInsight(wi) {
  const rows = inWeek(wi), n = rows.length;
  const multi = pc(rows.filter(s => s.n >= 2).length, n), flag = pc(rows.filter(s => s.f).length, n);
  const avgMulti = pc(S.filter(s => s.n >= 2).length, S.length);
  const worst = SCOPE_IDS.map(d => [d, pc(inWeek(wi, d).filter(s => s.f).length, total(wi, d)), total(wi, d)]).filter(e => e[2]).sort((a, b) => b[1] - a[1])[0];
  return `Tuần này ${fmt(multi, 1)}% tin có từ hai nguồn độc lập (bình quân 8 tuần ${fmt(avgMulti, 1)}%), nghĩa là gần như mọi tin mới dựa trên một nguồn. ${fmt(flag)}% tin gắn cờ Tiêu điểm; cao nhất ở ${worst ? `${DATA.scopes[worst[0]]} (${fmt(worst[1])}%)` : "–"}. ${(() => { const e0 = rows.filter(s => s.e === "E0").length, e34 = rows.filter(s => s.e === "E3" || s.e === "E4").length; return `${e0} tin (${fmt(pc(e0, n))}%) ở mức E0, tức chỉ có bài cộng đồng công khai hoặc nghi quảng cáo trá hình; ${e34} tin có nguồn cơ quan công quyền hoặc nghiên cứu (E3–E4).`; })()} Tin E0 không bị xóa mà được trừ điểm và gắn cờ.`;
}
function renderShift(box, d, wi) {
  const st = topicStats(d, wi), small = st.lt < MIN_WEEK;
  let html = small ? `<div class="banner">Tuần này chỉ có ${st.lt} tin cho ${esc(DATA.scopes[d])}${HELD[d] && wi === WEEKS.length - 1 ? " (kỳ mới chưa đạt publish gate)" : ""}. Chưa đủ mẫu để so sánh; số liệu chỉ để tham khảo.</div>` : "";
  if (!st.bt) { box.innerHTML = html + '<div class="empty">Chưa có tuần trước để so sánh.</div>'; return; }
  const rows = [...st.topics].sort((a, b) => (b.now - b.base) - (a.now - a.base));
  const max = Math.min(100, Math.ceil(Math.max(10, ...rows.map(r => Math.max(r.now, r.base))) / 10) * 10 + 10);
  html += `<div class="db"><div class="db-axis"><span></span><div><span>0%</span><span>${max / 2}%</span><span>${max}%</span></div><span style="text-align:right">Thay đổi</span></div>`;
  for (const r of rows) {
    const diff = r.now - r.base, dir = diff >= 0 ? "up" : "down";
    html += `<button class="db-row ${small || r.n < 3 ? "faded" : ""}" data-topic="${d}|${r.id}" data-tip="<b>${esc(r.label)}</b><br>Tuần này: ${r.n}/${st.lt} tin (${fmt(r.now, 1)}%)<br>Các tuần trước: ${r.bn}/${st.bt} tin (${fmt(r.base, 1)}%)">
      <span class="t">${esc(r.label)}<small>${r.n}/${st.lt} tin tuần này</small></span>
      <svg data-a="${r.base}" data-b="${r.now}" data-dir="${dir}" data-max="${max}" role="img" aria-label="${esc(r.label)}: từ ${fmt(r.base, 1)}% thành ${fmt(r.now, 1)}%"></svg>
      <span class="d ${dir}">${diff >= 0 ? "+" : "−"}${fmt(Math.abs(diff), 1)} điểm</span></button>`;
  }
  box.innerHTML = html + "</div>";
  box.querySelectorAll("svg[data-a]").forEach(s => drawLater(s, () => {
    const w = s.clientWidth || 300, max2 = +s.dataset.max, a = +s.dataset.a, b = +s.dataset.b, dir = s.dataset.dir; s.innerHTML = "";
    const x = val => 7 + (val / max2) * (w - 14);
    for (const g of [0, .5, 1]) s.appendChild(svgEl("line", { x1: x(max2 * g), x2: x(max2 * g), y1: 2, y2: 24, stroke: "var(--border)" }));
    s.appendChild(svgEl("line", { x1: x(a), x2: x(b), y1: 13, y2: 13, stroke: `var(--${dir})`, "stroke-width": 2, "stroke-opacity": .55 }));
    s.appendChild(svgEl("circle", { cx: x(a), cy: 13, r: 5, fill: "var(--base-dot)", stroke: "var(--card)", "stroke-width": 2 }));
    s.appendChild(svgEl("circle", { cx: x(b), cy: 13, r: 6, fill: `var(--${dir})`, stroke: "var(--card)", "stroke-width": 2 }));
  }));
}
function renderHeat(t, d, wi) {
  const totals = WEEKS.map((_, i) => total(i, d));
  const share = (id, i) => totals[i] ? 100 * inWeek(i, d).filter(s => s.tp.includes(id)).length / totals[i] : null;
  const rows = Object.keys(DATA.topics[d] || {}).map(id => ({ id, label: topicLabel(d, id), v: WEEKS.map((_, i) => share(id, i)) })).filter(r => r.v.some(x => x));
  const max = Math.max(1, ...rows.flatMap(r => r.v.filter((x, i) => x != null && totals[i] >= MIN_WEEK)));
  rows.sort((a, b) => (b.v[wi] ?? 0) - (a.v[wi] ?? 0));
  let html = `<thead><tr><th class="row">Chủ đề</th>${WEEKS.map((w, i) => `<th class="${i === wi ? "sel" : ""}">${wLabel(w)}</th>`).join("")}</tr></thead><tbody>`;
  for (const r of rows) html += `<tr><th class="row"><button class="link" data-topic="${d}|${r.id}">${esc(r.label)}</button></th>` + r.v.map((x, i) => {
    const n = totals[i], tt = `${esc(r.label)} · tuần ${wRange(WEEKS[i])}: ${fmt(x)}% của ${n} tin`;
    if (!n) return `<td class="small">–</td>`;
    if (n < MIN_WEEK) return `<td class="small" data-topic="${d}|${r.id}" data-tip="${tt} (mẫu nhỏ)">${fmt(x)}</td>`;
    return `<td class="${i === wi ? "on" : ""}" style="${heatStyle(x, max)}" data-topic="${d}|${r.id}" data-tip="${tt}">${fmt(x)}</td>`;
  }).join("") + "</tr>";
  t.innerHTML = html + `</tbody><tfoot><tr><td style="text-align:left">Số tin của scope</td>${totals.map(n => `<td>${n}</td>`).join("")}</tr></tfoot>`;
}

// Topic trends.
function renderTrends(v) {
  const wi = state.week, d = state.scope;
  const totalsD = WEEKS.map((_, i) => total(i, d)), okIdx = WEEKS.map((_, i) => i).filter(i => totalsD[i] >= MIN_WEEK);
  const ids = Object.keys(DATA.topics[d] || {});
  const share = (t, i) => totalsD[i] ? pc(inWeek(i, d).filter(s => s.tp.includes(t)).length, totalsD[i]) : null;
  const ranked = ids.map(t => ({ t, now: share(t, wi) ?? 0 })).sort((a, b) => b.now - a.now);
  const focus = state.trendFocus && ids.includes(state.trendFocus) ? state.trendFocus : null;
  const colorOf = t => { const k = ranked.findIndex(r => r.t === t); return k < 4 ? CAT[k] : "var(--c-other)"; };
  const lineSeries = ranked.map(({ t }) => ({ name: topicLabel(d, t), values: WEEKS.map((_, i) => share(t, i)), color: colorOf(t), bold: focus === t, dim: focus ? focus !== t : colorOf(t) === "var(--c-other)" }));
  // Momentum: current share vs change against the pooled previous weeks, for every scope with enough stories.
  const pts = [];
  for (const sd of SCOPE_IDS) {
    const st = topicStats(sd, wi); if (st.lt < MIN_WEEK || !st.bt) continue;
    st.topics.forEach(r => pts.push({ name: r.label, x: r.now, y: r.now - r.base, r: 4 + Math.sqrt(r.n) * 1.6, color: r.now - r.base >= 0 ? "var(--up)" : "var(--down)", label: Math.abs(r.now - r.base) >= 8 ? shortLabel(r.label, 18) : "", topic: `${sd}|${r.id}`, tip: `<b>${esc(r.label)}</b><br>${esc(DATA.scopes[sd])}<br>Tuần này ${fmt(r.now, 1)}% (${r.n} tin)<br>Thay đổi ${r.now - r.base >= 0 ? "+" : "−"}${fmt(Math.abs(r.now - r.base), 1)} điểm` }));
  }
  const yAbs = Math.max(10, Math.ceil(Math.max(...pts.map(p => Math.abs(p.y)), 0) / 5) * 5);
  const rankSeries = ranked.slice(0, 6).map(({ t }, k) => ({ name: topicLabel(d, t), color: k < 4 ? CAT[k] : "var(--c-other)", endLabel: shortLabel(topicLabel(d, t), 20),
    values: WEEKS.map((_, i) => okIdx.includes(i) ? 1 + ids.filter(o => (share(o, i) ?? 0) > (share(t, i) ?? 0)).length : null) }));
  const totals = WEEKS.map((_, i) => total(i));
  const allC = {}; WEEKS.flatMap((_, i) => inWeek(i)).forEach(s => allC[s.c] = (allC[s.c] || 0) + 1);
  const topC = Object.entries(allC).sort((a, b) => b[1] - a[1]).slice(0, 4).map(e => e[0]);
  const cSeries = [...topC.map((c, k) => ({ name: c, color: CAT[k], values: WEEKS.map((_, i) => inWeek(i).filter(s => s.c === c).length) })), { name: "Khác", color: "var(--c-other)", values: WEEKS.map((_, i) => inWeek(i).filter(s => !topC.includes(s.c)).length) }];
  const sSeries = STREAM_IDS.map((x, k) => ({ name: STREAM_NAME[x], color: CAT[k], values: WEEKS.map((_, i) => inWeek(i).filter(s => (s.st || []).includes(x)).length) }));
  const lastOk = okIdx[okIdx.length - 1], firstOk = okIdx[0];
  const lineIns = okIdx.length < 2 ? "Chưa đủ tuần có mẫu lớn để nhận xét." : (() => {
    const ch = ranked.map(({ t }) => [t, (share(t, lastOk) ?? 0) - (share(t, firstOk) ?? 0)]).sort((a, b) => b[1] - a[1]);
    return `Từ tuần ${wLabel(WEEKS[firstOk])} đến ${wLabel(WEEKS[lastOk])} (các tuần đủ mẫu), “${topicLabel(d, ch[0][0])}” tăng nhiều nhất (+${fmt(ch[0][1])} điểm), còn “${topicLabel(d, ch[ch.length - 1][0])}” giảm nhiều nhất (−${fmt(Math.abs(ch[ch.length - 1][1]))} điểm). Bốn chủ đề lớn nhất tuần đang chọn được tô màu; bấm tên trong chú giải để làm nổi một chủ đề.`; })();
  const quad = { a: pts.filter(p => p.x >= 30 && p.y >= SHIFT_MIN), b: pts.filter(p => p.x < 30 && p.y >= SHIFT_MIN), c: pts.filter(p => p.x >= 30 && p.y <= -SHIFT_MIN) };
  const scatIns = pts.length ? `Góc trên bên phải là chủ đề đã lớn và còn tăng tỷ trọng: ${quad.a.length ? quad.a.map(p => `“${p.name}”`).join(", ") : "chưa có"}. Góc trên bên trái là chủ đề còn nhỏ nhưng tăng nhanh: ${quad.b.length} chủ đề. Góc dưới bên phải là chủ đề lớn nhưng đang giảm: ${quad.c.length} chủ đề. Kích thước chấm theo số tin tuần này.` : "Tuần này không scope nào đủ mẫu để vẽ.";
  const rankIns = okIdx.length < 2 ? "" : (() => {
    const moves = rankSeries.map(s => [s.name, s.values[firstOk], s.values[lastOk]]).filter(m => m[1] && m[2]);
    const best = [...moves].sort((a, b) => (a[2] - a[1]) - (b[2] - b[1]))[0];
    const stable = moves.filter(m => m[1] === m[2]).map(m => `“${m[0]}”`);
    return `${best && best[2] < best[1] ? `“${best[0]}” lên từ hạng ${best[1]} lên hạng ${best[2]} giữa hai tuần đủ mẫu đầu và cuối.` : "Không chủ đề nào tăng hạng giữa tuần đủ mẫu đầu và cuối."} ${stable.length ? `${stable.join(", ")} giữ nguyên hạng.` : ""} Thứ hạng chỉ tính ở tuần có từ ${MIN_WEEK} tin.`; })();
  const cIns = WEEKS.every((_, i) => totals[i] < MIN_WEEK) || !topC.length ? `Chưa tuần nào có từ ${MIN_WEEK} tin với bộ lọc này, nên chưa nhận xét cơ cấu quốc gia.` : (() => { const first = WEEKS.findIndex((_, i) => totals[i] >= MIN_WEEK), last = WEEKS.length - 1; const a = pc(cSeries[0].values[first], totals[first]), b = pc(cSeries[0].values[last], totals[last]);
    return `${topC[0]} chiếm ${fmt(b)}% tin tuần ${wLabel(WEEKS[last])}, so với ${fmt(a)}% ở tuần ${wLabel(WEEKS[first])}. ${topC[1]} chiếm ${fmt(pc(cSeries[1].values[last], totals[last]))}% tuần gần nhất. Cơ cấu này chủ yếu phản ánh nguồn nào đang được thu, nên không nên đọc thành quy mô thị trường của từng nước.`; })();
  const sIns = (() => { const last = WEEKS.length - 1, prev = last - 1; const rows = sSeries.map(s => [s.name, s.values[last], s.values[prev]]).sort((a, b) => b[1] - a[1]);
    return `Tuần gần nhất, ${rows[0][0]} cho nhiều tin nhất (${rows[0][1]} tin, tuần trước ${rows[0][2]}), ${rows[rows.length - 1][0]} ít nhất (${rows[rows.length - 1][1]} tin). Một tin có thể đến từ nhiều luồng nên tổng cột có thể lớn hơn số tin của tuần.`; })();
  v.innerHTML = `
  <header class="page"><div><h1>Xu hướng</h1><p class="sub">Tỷ trọng chủ đề, thứ hạng, động lượng, quốc gia và luồng qua ${WEEKS.length} tuần đã xuất bản.</p></div><div class="controls">${weekSelect("wk")}</div></header>
  ${dimBar(WEEKS.flatMap((_, i) => inWeekAll(i)))}
  <section class="panel"><div class="panel-head"><div><h2>Tỷ trọng chủ đề theo tuần · ${esc(DATA.scopes[d])}</h2><p class="lede">Phần trăm tin của scope nhắc chủ đề. Dải xám: tuần dưới ${MIN_WEEK} tin.</p></div>
    <div class="chips">${SCOPE_IDS.map(x => `<button class="chip" data-tscope="${x}" aria-pressed="${x === d}">${esc(SCOPE_SHORT[x])}</button>`).join("")}</div></div>
    <div class="chart" id="t-line"></div>
    <div class="legend">${lineSeries.map((s, k) => `<button data-focus="${ranked[k].t}" aria-pressed="${!focus || focus === ranked[k].t}"><i style="background:${s.color}"></i>${esc(s.name)}</button>`).join("")}</div>
    ${insight(lineIns)}</section>
  <div class="grid2">
    <section class="panel"><div><h2>Bản đồ động lượng chủ đề</h2><p class="lede">Ngang: tỷ trọng tuần đang chọn. Dọc: thay đổi so với các tuần trước (điểm %). Mọi scope đủ mẫu. Bấm chấm để mở chủ đề.</p></div>
      <div class="chart" id="t-scatter"></div>${legendHtml([{ name: "Tăng tỷ trọng", color: "var(--up)" }, { name: "Giảm tỷ trọng", color: "var(--down)" }])}${insight(scatIns)}</section>
    <section class="panel"><div><h2>Thứ hạng chủ đề · ${esc(SCOPE_SHORT[d])}</h2><p class="lede">Hạng 1 là chủ đề được nhắc nhiều nhất trong tuần. Chỉ tuần đủ mẫu.</p></div>
      <div class="chart" id="t-bump"></div>${insight(rankIns)}</section>
    <section class="panel"><div><h2>Cơ cấu quốc gia theo tuần</h2><p class="lede">Phần trăm tin của tuần theo quốc gia. Số trên cột: tuần ít tin.</p></div>
      <div class="chart" id="t-country"></div>${legendHtml(cSeries)}${insight(cIns)}</section>
    <section class="panel"><div><h2>Tin theo luồng thu thập</h2><p class="lede">Số tin mỗi tuần có bài từ từng luồng.</p></div>
      <div class="chart" id="t-stream"></div>${legendHtml(sSeries)}${insight(sIns)}</section>
  </div>
  <div id="t-heat" style="display:flex;flex-direction:column;gap:18px"></div>`;
  bindWeek("wk");
  bindChartScope(v, "tscope");
  v.querySelectorAll("[data-vdm]").forEach(button => button.addEventListener("click", () => {
    if (state.dim === button.dataset.vdm) return;
    state.dim = button.dataset.vdm;
    render();
  }));
  v.querySelectorAll("[data-focus]").forEach(b => b.addEventListener("click", () => { state.trendFocus = state.trendFocus === b.dataset.focus ? null : b.dataset.focus; render(); }));
  lineChart(byId("t-line"), { labels: WEEKS.map(wLabel), series: lineSeries, yMax: Math.min(100, Math.max(1, ...lineSeries.flatMap(s => s.values.filter(x => x != null))) * 1.1), yFmt: x => fmt(x) + "%", small: WEEKS.map((_, i) => i).filter(i => totalsD[i] < MIN_WEEK), height: 280 });
  scatterChart(byId("t-scatter"), { points: pts, xMax: Math.min(100, Math.ceil(Math.max(20, ...pts.map(p => p.x)) / 20) * 20), yMin: -yAbs, yMax: yAbs, xLabel: "Tỷ trọng tuần này (%)", yLabel: "Thay đổi (điểm %)" });
  lineChart(byId("t-bump"), { labels: WEEKS.map(wLabel), series: rankSeries, reverse: true, yMax: ids.length, height: 260 });
  stackedBars(byId("t-country"), { labels: WEEKS.map(wLabel), series: cSeries });
  stackedBars(byId("t-stream"), { labels: WEEKS.map(wLabel), series: sSeries, percent: false });
  renderTrendsHeat(byId("t-heat"));
}

function renderTrendsHeat(v) {
  const wi = state.week, totals = WEEKS.map((_, i) => total(i));
  const countries = {}; WEEKS.flatMap((_, i) => inWeek(i)).forEach(s => countries[s.c] = (countries[s.c] || 0) + 1);
  const top = Object.entries(countries).sort((a, b) => b[1] - a[1]).slice(0, 8).map(c => c[0]);
  const cell = (c, i) => { const n = inWeek(i).filter(s => s.c === c).length; return { n, p: totals[i] ? 100 * n / totals[i] : 0 }; };
  const cmax = Math.max(1, ...top.flatMap(c => WEEKS.map((_, i) => totals[i] >= MIN_WEEK ? cell(c, i).p : 0)));
  v.innerHTML = `
  <div class="grid2">${SCOPE_IDS.map(d => `<section class="panel"><div class="panel-head"><div><h2>${esc(DATA.scopes[d])}</h2><p class="lede">Tỷ trọng (%) theo tuần. Bấm ô để mở chủ đề.</p></div>${HELD[d] ? '<span class="pill warn">Kỳ mới đang giữ</span>' : ""}</div><div class="scroll"><table class="heat" id="heat-${d}"></table></div></section>`).join("")}</div>
  <section class="panel"><div><h2>Quốc gia theo tuần</h2><p class="lede">Phần trăm tin của tuần đến từ mỗi quốc gia. Đây là độ phủ của nguồn thu thập, không phải quy mô thị trường. Bấm để xem số liệu của nước đó.</p></div>
    <div class="scroll"><table class="heat"><thead><tr><th class="row">Quốc gia</th>${WEEKS.map((w, i) => `<th class="${i === wi ? "sel" : ""}">${wLabel(w)}</th>`).join("")}</tr></thead><tbody>
    ${top.map(c => `<tr><th class="row"><button class="link" data-market="${esc(c)}|">${esc(c)}</button></th>${WEEKS.map((w, i) => { const { n, p } = cell(c, i); return totals[i] < MIN_WEEK ? `<td class="small" data-market="${esc(c)}|" data-tip="${esc(c)} · ${n}/${totals[i]} tin (mẫu nhỏ)">${fmt(p)}</td>` : `<td class="${i === wi ? "on" : ""}" style="${heatStyle(p, cmax)}" data-market="${esc(c)}|" data-tip="${esc(c)} · tuần ${wRange(w)}: ${n}/${totals[i]} tin (${fmt(p)}%)">${fmt(p)}</td>`; }).join("")}</tr>`).join("")}
    </tbody><tfoot><tr><td style="text-align:left">Số tin của tuần</td>${totals.map(n => `<td>${n}</td>`).join("")}</tr></tfoot></table></div></section>`;
  SCOPE_IDS.forEach(d => renderHeat(byId("heat-" + d), d, wi));
}

// Verified market figures.
function renderMarket(v) {
  const m = state.market, wi = state.week;
  const p = data.profile;
  const profileFilter = m.useProfile && p && (p.scopes.length || p.countries.length || p.kinds.length);
  const period = m.allWeeks ? WEEKS.flatMap((_, i) => inWeek(i)) : inWeek(wi);
  const facts = factsOf(period);
  const cnt = Object.create(null); facts.forEach(f => { cnt[f.s.c] ||= Object.create(null); cnt[f.s.c][f.kind] = (cnt[f.s.c][f.kind] || 0) + 1; });
  const sum = c => Object.values(cnt[c]).reduce((x, y) => x + y, 0);
  const countries = Object.keys(cnt).sort((a, b) => sum(b) - sum(a)).slice(0, 8);
  if (m.country && !countries.includes(m.country) && cnt[m.country]) countries.push(m.country);
  const max = Math.max(1, ...countries.flatMap(c => KIND_ORDER.map(k => cnt[c][k] || 0)));
  const matchingFacts = facts.filter(f => (!m.country || f.s.c === m.country) && (!m.kind || f.kind === m.kind)
    && (!profileFilter || ((!p.scopes.length || p.scopes.includes(f.s.d))
      && (!p.countries.length || p.countries.includes(f.s.c)) && (!p.kinds.length || p.kinds.includes(f.kind)))));
  v.innerHTML = `
  <header class="page"><div><h1>Thị trường</h1><p class="sub">Số liệu trích từ tin: giá, chính sách, dịch vụ, quy mô, theo quốc gia.</p></div>
    <div class="controls">${weekSelect("wk")}<label class="controls"><input type="checkbox" id="allw" ${m.allWeeks ? "checked" : ""}> Cả 8 tuần</label></div></header>
  ${dimBar(m.allWeeks ? WEEKS.flatMap((_, i) => inWeekAll(i)) : inWeekAll(wi))}
  ${(() => { const figs = keyFigures(period, 6); return figs.length ? `<section class="panel"><div><h2>Số liệu thị trường nổi bật</h2><p class="lede">Giá, quy mô, vốn và nhu cầu trích từ tin, ưu tiên tin có nhiều nguồn. Bấm để mở tin gốc.</p></div><div class="hero-grid">${figs.map(figCard).join("")}</div></section>` : ""; })()}
  <section class="panel"><div><h2>Quốc gia × loại số liệu</h2><p class="lede">${m.allWeeks ? "Cả 8 tuần" : "Tuần " + wRange(WEEKS[wi])}. Bấm một ô để lọc bảng số liệu ngay.</p></div>
    <div class="scroll"><table class="heat"><thead><tr><th class="row">Quốc gia</th>${KIND_ORDER.map(k => `<th>${KIND_SHORT[k]}</th>`).join("")}<th>Tổng</th></tr></thead><tbody>
    ${countries.map(c => `<tr><th class="row">${esc(c)}</th>${KIND_ORDER.map(k => { const n = cnt[c][k] || 0; return `<td class="${m.country === c && m.kind === k ? "on" : ""}" style="${n ? heatStyle(Math.sqrt(n), Math.sqrt(max)) : "color:var(--muted)"}" data-cell="${esc(c)}|${k}" data-tip="${esc(c)} · ${KIND_SHORT[k]}: ${n} số liệu">${n || "·"}</td>`; }).join("")}<td class="${m.country === c && !m.kind ? "on" : ""}" data-cell="${esc(c)}|" style="font-weight:600" data-tip="Tất cả số liệu của ${esc(c)}">${sum(c)}</td></tr>`).join("") || `<tr><td colspan="9">Không có số liệu trong tuần này.</td></tr>`}
    </tbody></table></div>
    ${insight(marketInsight(cnt, countries))}</section>
  <section class="panel"><div class="panel-head"><div><h2>Bảng số liệu</h2><p class="lede" id="market-results"></p></div></div>
    ${profileFilter ? `<p class="lede">Theo hồ sơ ${esc(p.name)} · ${esc([...p.scopes.map(id => SCOPE_SHORT[id]), ...p.countries, ...p.kinds.map(id => KIND_SHORT[id])].filter(Boolean).join(", "))}</p>` : ""}
    <div class="controls"><input type="search" id="fq" placeholder="Tìm thực thể, giá trị…" value="${esc(m.q)}" aria-label="Tìm số liệu">${KIND_ORDER.map(k => `<button class="chip" data-kind="${k}" aria-pressed="${m.kind === k}">${KIND_SHORT[k]}</button>`).join("")}<button class="btn" id="fclear">Bỏ lọc</button></div>
    <div class="tablebox"><table class="data"><thead><tr><th>Loại</th><th>Thực thể</th><th>Giá trị</th><th>Đơn vị</th><th>Thời điểm</th><th>Quốc gia</th><th>Tin</th></tr></thead><tbody id="market-rows">
    </tbody></table></div><p class="disclaimer" id="market-limit" hidden></p></section>
  ${changesPanel(m.allWeeks ? null : WEEKS[wi])}
  ${entitiesPanel(VIEW_DM ? WEEKS.flatMap((_, i) => inWeek(i)) : S)}
  <section class="panel"><div><h2>Nên tìm hiểu thêm</h2><p class="lede">Khoảng trống trong dữ liệu đã thu: loại số liệu đã có ở nước này nhưng chưa thấy ở nước khác. Sinh bằng hàm open_questions, dùng chung với chatbot.</p></div>
    <ul style="margin:0;padding-left:20px;display:grid;gap:6px">${EXTRAS.questions.map(q => `<li>${esc(q.text.replace(/^Nên tìm hiểu thêm:\s*/, ""))} ${q.links.slice(0, 1).map(u => `<a href="${esc(u)}" target="_blank" rel="noopener" class="disclaimer">ví dụ ↗</a>`).join("")}</li>`).join("") || "<li>[Chưa có thông tin]</li>"}</ul>
    ${insight(`${EXTRAS.questions.length} khoảng trống được ghi nhận. Đây là khoảng trống của nguồn đang thu, không có nghĩa là thị trường đó không có thông tin.`)}</section>
  ${NOTICE}`;
  const renderResults = () => {
    const query = m.q.trim().toLowerCase();
    const list = matchingFacts.filter(f => !query || (f.entity + " " + f.value + " " + f.s.t).toLowerCase().includes(query));
    byId("market-results").textContent = `${fmt(list.length)} số liệu${m.country ? " · " + m.country : ""}${m.kind ? " · " + KIND_SHORT[m.kind] : ""}. Bấm dòng để mở tin gốc.`;
    byId("market-rows").innerHTML = list.slice(0, 200).map(f => `<tr class="click" data-story="${esc(f.s.id)}|${f.s.w}"><td><span class="pill info">${KIND_SHORT[f.kind] || esc(f.kind)}</span></td><td>${esc(f.eid && ENT[f.eid] ? ENT[f.eid].name : f.entity)}</td><td>${f.value === MISSING ? '<span class="pill warn">Chưa có thông tin</span>' : esc(plainAmount(f.value))}</td><td>${f.unit === MISSING ? "–" : esc(f.unit)}</td><td>${f.asOf === MISSING ? "–" : esc(f.asOf)}</td><td>${esc(f.s.c)}</td><td>${esc(f.s.t)}</td></tr>`).join("") || '<tr><td colspan="7">Không có số liệu khớp bộ lọc. Thử bật “Cả 8 tuần”.</td></tr>';
    const limit = byId("market-limit");
    limit.hidden = list.length <= 200;
    limit.textContent = `Đang hiện 200 / ${fmt(list.length)} dòng. Thu hẹp bộ lọc để xem thêm.`;
  };
  renderResults();
  const search = byId("fq");
  const updateSearch = () => {
    m.q = search.value;
    renderResults();
  };
  search.addEventListener("input", event => { if (!event.isComposing) updateSearch(); });
  search.addEventListener("compositionend", updateSearch);
  bindWeek("wk");
  byId("allw").addEventListener("change", event => {
    m.allWeeks = event.currentTarget.checked;
    render();
  });
  v.querySelectorAll("[data-vdm]").forEach(button => button.addEventListener("click", () => {
    if (state.dim === button.dataset.vdm) return;
    state.dim = button.dataset.vdm;
    render();
  }));
  const selectFact = (country, kind) => {
    Object.assign(m, {country, kind, useProfile: false});
    render();
  };
  v.querySelectorAll("[data-kind]").forEach(button => button.addEventListener("click", () => {
    const kind = button.dataset.kind;
    selectFact(m.country, m.kind === kind ? "" : kind);
  }));
  v.querySelectorAll("[data-cell]").forEach(cell => cell.addEventListener("click", () => {
    const [country, kind] = cell.dataset.cell.split("|");
    if (country === m.country && kind === m.kind) selectFact("", "");
    else selectFact(country, kind);
  }));
  byId("fclear").addEventListener("click", () => {
    Object.assign(m, {country: "", kind: "", q: "", useProfile: false, allWeeks: false});
    state.dim = "";
    render();
  });

}

function marketInsight(cnt, countries) {
  if (!countries.length) return "Tuần này chưa có số liệu được trích.";
  const tot = c => Object.values(cnt[c]).reduce((a, b) => a + b, 0), all = countries.reduce((a, c) => a + tot(c), 0);
  const top = countries[0], topKind = Object.entries(cnt[top]).sort((a, b) => b[1] - a[1])[0];
  const thin = countries.filter(c => Object.keys(cnt[c]).length <= 2);
  return `${top} có ${tot(top)} trên ${all} số liệu (${fmt(pc(tot(top), all))}%), nhiều nhất là ${KIND_SHORT[topKind[0]].toLowerCase()} (${topKind[1]}). ${countries[1] ? `${countries[1]} đứng thứ hai với ${tot(countries[1])} số liệu.` : ""} ${thin.length ? `${thin.join(", ")} mới có số liệu ở tối đa hai loại, nên khó so sánh ngang với các nước có nhiều loại.` : "Các nước đều có số liệu ở từ ba loại trở lên."}`;
}
function changesPanel(week) {
  const list = EXTRAS.changes.filter(c => !week || c.after_week === week);
  const byC = Object.create(null); list.forEach(c => byC[c.country] = (byC[c.country] || 0) + 1);
  return `<section class="panel"><div><h2>Số liệu thay đổi so với tuần trước</h2><p class="lede">Cùng thực thể, quốc gia, loại và đơn vị nhưng giá trị khác tuần trước. ${week ? "Tuần " + wRange(week) : "Mọi tuần"}: ${list.length} thay đổi.</p></div>
    ${list.length ? `<div class="tablebox"><table class="data"><thead><tr><th>Thực thể</th><th>Loại</th><th>Trước</th><th>Sau</th><th>Tuần</th><th></th></tr></thead><tbody>${list.map(c => `<tr><td><strong>${esc(c.entity_id && ENT[c.entity_id] ? ENT[c.entity_id].name : c.entity)}</strong><div class="meta">${esc(c.country)} · ${esc(SCOPE_SHORT[c.domain_id] || c.domain_id)}</div></td><td><span class="pill info">${KIND_SHORT[c.kind] || esc(c.kind)}</span></td><td style="color:var(--muted)">${esc(plainAmount(c.before))}</td><td>${esc(plainAmount(c.after))}${c.direction ? ` <span class="${c.direction === "tăng" ? "up" : "down"}">${c.direction === "tăng" ? "▲ tăng" : "▼ giảm"}</span>` : ""}</td><td>${wLabel(c.before_week)} → ${wLabel(c.after_week)}</td><td><button class="link" data-story="${esc(c.story)}|${c.after_week}">Tin</button></td></tr>`).join("")}</tbody></table></div>` : '<div class="empty">Không có số liệu thay đổi trong tuần này. Bật “Cả 8 tuần” để xem toàn bộ.</div>'}
    ${list.length ? insight(`${list.length} số liệu đổi giá trị, ${Object.entries(byC).map(([c, k]) => `${k} ở ${c}`).join(", ")}. Chỉ có mũi tên khi cả hai giá trị là số nguyên cùng đơn vị.`) : ""}</section>`;
}
function entityStats(rows = S) {
  const by = {}; factsOf(rows).forEach(f => { if (!f.eid) return; (by[f.eid] ||= { facts: 0, stories: new Set(), last: null }); by[f.eid].facts++; by[f.eid].stories.add(f.s.id); if (!by[f.eid].last || f.s.w > by[f.eid].last.s.w) by[f.eid].last = f; });
  return by;
}
function entitiesPanel(pool = S) {
  const by = entityStats(pool), rows = EXTRAS.entities.map(e => ({ e, st: by[e.id] })).sort((a, b) => (b.st?.facts || 0) - (a.st?.facts || 0));
  const withData = rows.filter(r => r.st).length;
  return `<section class="panel"><div><h2>Thực thể</h2><p class="lede">${EXTRAS.entities.length} thực thể trong danh mục đã duyệt (config/entities.yaml). Bấm tên để xem số liệu và theo dõi.</p></div>
    <div class="tablebox"><table class="data"><thead><tr><th>Thực thể</th><th>Loại</th><th>Quốc gia</th><th>Số liệu</th><th>Tin</th><th>Số liệu gần nhất</th><th></th></tr></thead><tbody>
    ${rows.map(({ e, st }) => `<tr class="click" data-entity="${e.id}"><td><strong>${esc(e.name)}</strong></td><td>${esc(e.kind)}</td><td>${esc(e.country)}</td><td>${st?.facts || 0}</td><td>${st ? st.stories.size : 0}</td><td>${st?.last ? esc(shortLabel(factText(st.last), 60)) : '<span class="disclaimer">Chưa có</span>'}</td><td>${""}</td></tr>`).join("")}
    </tbody></table></div>${insight(`${withData} trên ${EXTRAS.entities.length} thực thể đã có số liệu khớp trong kho. ${withData ? `Nhiều nhất là “${rows[0].e.name}” với ${rows[0].st?.facts || 0} số liệu.` : ""} Các thực thể chưa có số liệu có thể do tên trong tin chưa khớp alias; danh sách gợi ý alias nằm ở trang Vận hành.`)}</section>`;
}

// Profile, followed topics, and saved questions.
function renderMine(v) {
  const p = data.profile;
  const scope = p?.scopes || [];
  const countries = p?.countries || [];
  const kinds = p?.kinds || [];
  const hasInterests = scope.length || countries.length || kinds.length;
  const selection = inWeek(state.week).filter(story => hasInterests &&
    (!scope.length || scope.includes(story.d)) &&
    (!countries.length || countries.includes(story.c)) &&
    (!kinds.length || story.fx.some(fact => kinds.includes(fact[0]))));
  const chips = (values, label) => values.map(value =>
    `<span class="chip">${esc(label(value))}</span>`
  ).join("") || '<span class="disclaimer">Chưa chọn</span>';
  const profile = (label, values) => `<div class="form-row"><span class="tag">${label}</span>
    <div class="chips">${values}</div></div>`;
  v.innerHTML = `
    <header class="page"><div><h1>Tôi</h1><p class="sub">Hồ sơ quan tâm, tin theo dõi và câu hỏi đang chờ.</p></div>${weekSelect("wk")}</header>
    <section class="hero"><div class="panel-head"><div><h2>Từ lần trước bạn xem</h2>
      <p class="lede">Xem cập nhật của các chủ đề bạn đang theo dõi.</p></div>
      <button class="btn primary" data-native="Cập nhật của tôi">Xem cập nhật</button></div></section>
    <div class="grid2">
      <section class="panel"><h2>${p ? esc(p.name) : "Hồ sơ quan tâm"}</h2>
        ${profile("Scope", chips(scope, id => SCOPE_SHORT[id]))}
        ${profile("Thị trường", chips(countries, value => value))}
        ${profile("Loại số liệu", chips(kinds, id => KIND_SHORT[id]))}
        ${NATIVE_ROUTES["ho-so"] ? '<button class="btn" data-go="ho-so">Mở hồ sơ</button>' : ""}
      </section>
      <section class="panel"><h2>Luồng tin đang theo dõi</h2>
        ${profile(p ? "Chủ đề" : "Chủ đề chung", chips([...state.follows], key => topicLabel(...key.split("|"))))}
        <div class="chart" id="me-chart"></div>
        ${p ? '<button class="btn" data-go="ho-so">Quản lý chủ đề theo dõi</button>' : '<button class="btn" data-native="Chủ đề">Mở danh mục chủ đề</button>'}
      </section>
    </div>
    <section class="panel"><div><h2>Phù hợp với bạn · Tuần ${wRange(WEEKS[state.week])}</h2>
      <p class="lede">${selection.length} tin khớp hồ sơ.</p></div>
      <div class="items">${selection.slice(0, 6).map(itemHtml).join("") || '<div class="empty">Chưa có tin khớp hồ sơ.</div>'}</div>
    </section>
    <div class="grid2">
      ${NATIVE_ROUTES["ho-so"] ? `<section class="panel"><h2>Thực thể đang theo dõi</h2>
        ${profile("Thực thể", chips(p?.entities || [], value => value))}
        <div class="items">${inWeek(state.week).filter(story => p?.entityStories.includes(story.id)).slice(0, 6).map(itemHtml).join("")}</div>
        <button class="btn" data-go="ho-so">Quản lý thực thể</button></section>` : ""}
      <section class="panel"><h2>Câu hỏi đang chờ</h2><button class="btn" data-native="Cập nhật của tôi">Mở câu hỏi đang chờ</button></section>
    </div>${NOTICE}`;
  bindWeek("wk");
  if (hasInterests) {
    const totals = WEEKS.map((_, index) => inWeek(index).filter(story =>
      (!scope.length || scope.includes(story.d)) &&
      (!countries.length || countries.includes(story.c)) &&
      (!kinds.length || story.fx.some(fact => kinds.includes(fact[0])))).length);
    stackedBars(byId("me-chart"), {labels: WEEKS.map(wLabel),
      series: [{name: "Tin khớp", color: "var(--c1)", values: totals}], percent: false, height: 180});
  }
}

function openEntity(id) {
  const e = ENT[id]; if (!e) return;
  const fs = factsOf(S).filter(f => f.eid === id).sort((a, b) => b.s.w.localeCompare(a.s.w));
  const perWeek = WEEKS.map(w => fs.filter(f => f.s.w === w).length);
  const kinds = {}; fs.forEach(f => kinds[f.kind] = (kinds[f.kind] || 0) + 1);
  openDrawer(e.name, `${esc(e.country)} · ${esc(e.kind)} · thực thể`, `
    <div class="controls"><button class="btn" id="ent-ask">Hỏi về thực thể này</button></div>
    ${insight(fs.length ? `${e.name} có ${fs.length} số liệu từ ${new Set(fs.map(f => f.s.id)).size} tin, chủ yếu là ${Object.entries(kinds).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([k, n]) => `${KIND_SHORT[k].toLowerCase()} (${n})`).join(" và ")}. Số liệu gần nhất ở tuần ${wRange(fs[0].s.w)}: ${factText(fs[0])}.` : `Chưa có số liệu nào khớp ${e.name}. Tên trong tin có thể chưa khớp alias của danh mục.`, "Tóm tắt")}
    <div><h4>Số liệu theo tuần</h4><div class="bars">${WEEKS.map((w, i) => `<div class="bar"><span>${wRange(w).slice(0, 5)}</span><span class="track"><i style="width:${(100 * perWeek[i] / Math.max(1, ...perWeek)).toFixed(1)}%"></i></span><span class="v">${perWeek[i]}</span></div>`).join("")}</div></div>
    <div><h4>Số liệu (${fs.length})</h4><div class="tablebox"><table class="data" style="min-width:0"><thead><tr><th>Loại</th><th>Giá trị</th><th>Thời điểm</th><th>Tuần</th></tr></thead><tbody>${fs.slice(0, 40).map(f => `<tr class="click" data-story="${esc(f.s.id)}|${f.s.w}"><td>${KIND_SHORT[f.kind]}</td><td>${esc(factText(f))}</td><td>${f.asOf === MISSING ? "–" : esc(f.asOf)}</td><td>${wLabel(f.s.w)}</td></tr>`).join("") || '<tr><td colspan="4">Chưa có.</td></tr>'}</tbody></table></div></div>
    ${e.aliases?.length ? `<p class="disclaimer">Tên khác: ${e.aliases.map(esc).join(" · ")}</p>` : ""}`);
  byId("ent-ask").addEventListener("click", () => { openNative("Hỏi đáp", {question: `Có số liệu nào đã kiểm chứng về ${e.name}?`}); });
}

// Published stories and source streams.
const median = a => { if (!a.length) return null; const b = [...a].sort((x, y) => x - y), m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
const MIN_SCORES = [0, 0.3, 0.5, 0.7, 0.9];
const inStream = (s, x) => (s.st || []).includes(x);
function filterChoices(id, label, choices, selected) {
  return `<details class="filter-choices" id="${id}"><summary>${esc(label)} <span data-choice-count>${selected.length || ""}</span></summary>
    <div class="filter-options" role="group" aria-label="${esc(label)}">${choices.map(([value, text]) =>
      `<label><input type="checkbox" value="${esc(value)}" ${selected.includes(value) ? "checked" : ""}> ${esc(text)}</label>`
    ).join("")}</div></details>`;
}

function renderStories(v) {
  const L = state.list, q = L.q.toLowerCase();
  const countries = [...new Set(S.map(s => s.c))].sort((a, b) => a.localeCompare(b, "vi"));
  const evs = EV_SERIES.map(e => e.code).filter(c => S.some(s => s.e === c));
  const topics = SCOPE_IDS.flatMap(scope => Object.entries(DATA.topics[scope] || {}).map(([id, label]) =>
    [scope + "|" + id, DATA.scopes[scope] + " · " + label]));
  // Every filter except stream and dimension, so their tabs can show what each choice would give.
  const pre = S.filter(s => matchesChoice(L.scope, s.d) && matchesAny(L.topic, s.tp.map(id => s.d + "|" + id)) && matchesChoice(L.country, s.c)
    && (!L.weekFrom || s.w >= L.weekFrom) && (!L.weekTo || s.w <= L.weekTo) && matchesChoice(L.ev, s.e) && s.sc >= L.minScore
    && (!L.multi || s.n >= 2) && (!L.flagged || s.f) && (!L.followed || s.tp.some(t => state.follows.has(s.d + "|" + t)))
    && (!q || (s.t + " " + s.s + " " + s.c).toLowerCase().includes(q)));
  const base = pre.filter(s => matchesChoice(L.dm, s.dm));
  const dimCount = x => pre.filter(s => s.dm === x && matchesAny(L.stream, s.st || [])).length;
  const rows = base.filter(s => matchesAny(L.stream, s.st || []));
  const singleStream = L.stream.length === 1 ? L.stream[0] : "";
  // Ranks use the existing ranking score; grouping by stream only changes who is compared with whom.
  const byScore = [...base].sort((a, b) => b.sc - a.sc);
  const overall = new Map(byScore.map((s, i) => [s, i + 1]));
  const ranked = Object.fromEntries(STREAM_IDS.map(x => [x, byScore.filter(s => inStream(s, x))]));
  const streamRank = Object.fromEntries(STREAM_IDS.map(x => [x, new Map(ranked[x].map((s, i) => [s, i + 1]))]));
  const scoreOf = x => { const sc = ranked[x].map(s => s.sc); return { n: sc.length, top: sc[0], med: median(sc) }; };
  const cmp = { new: (a, b) => (b.p || "").localeCompare(a.p || ""), src: (a, b) => b.n - a.n || b.sc - a.sc, flag: (a, b) => b.f - a.f || b.sc - a.sc, score: (a, b) => b.sc - a.sc };
  rows.sort(cmp[L.sort]);
  const per = L.per, pages = Math.max(1, Math.ceil(rows.length / per)); L.page = Math.min(L.page, pages - 1);
  const shown = rows.slice(L.page * per, L.page * per + per);
  const active = [
    ["stream", L.stream.map(id => STREAM_NAME[id]).join(", ")], ["scope", L.scope.map(id => DATA.scopes[id]).join(", ")],
    ["topic", L.topic.map(key => topicLabel(...key.split("|"))).join(", ")], ["dm", L.dm.map(id => DIM_NAME[id]).join(", ")],
    ["country", L.country.join(", ")], ["ev", L.ev.join(", ")],
    ["weekFrom", L.weekFrom && "Từ tuần " + wRange(L.weekFrom)], ["weekTo", L.weekTo && "Đến tuần " + wRange(L.weekTo)],
    ["minScore", L.minScore && "Điểm ≥ " + fmt(L.minScore, 1)], ["multi", L.multi && "≥ 2 nguồn"], ["flagged", L.flagged && "Tiêu điểm"], ["q", L.q && `“${L.q}”`],
  ].filter(e => e[1]);
  const opt = (val, cur, label) => `<option value="${esc(String(val))}" ${String(cur) === String(val) ? "selected" : ""}>${esc(label)}</option>`;
  const rangeSelect = (id, label, value) => `<label class="controls"><span>${label}</span><select id="${id}">
    ${opt("", value, "Không giới hạn")}${[...new Set([...WEEKS, ...(value ? [value] : [])])].sort().map(week => opt(week, value, wRange(week))).join("")}</select></label>`;
  const streamTab = x => {
    const k = scoreOf(x);
    return `<button class="st-tab" style="--sc:${STREAM_COLOR[x]}" data-lstream="${x}" aria-pressed="${L.stream.includes(x)}" data-tip="${esc(STREAM_DESC[x])}">
      <span class="st-name"><i></i>${esc(STREAM_NAME[x])}</span><b>${fmt(k.n)}</b>
      <span class="st-sub">${k.n ? `cao nhất ${fmt(k.top, 2)} · trung vị ${fmt(k.med, 2)}` : "không có tin khớp"}</span>
      <span class="st-meter"><i style="width:${base.length ? (100 * k.n / base.length).toFixed(1) : 0}%"></i></span></button>`;
  };
  const scoreCell = s => {
    const best = STREAM_IDS.filter(x => inStream(s, x)).map(x => [x, streamRank[x].get(s)]).sort((a, b) => a[1] - b[1])[0];
    return `<span class="score"><b>${fmt(s.sc, 2)}</b><span class="sbar"><i style="width:${(100 * s.sc).toFixed(1)}%"></i></span>
      <span>${best ? `#${best[1]} ${esc(STREAM_NAME[best[0]])}` : "chưa có luồng"}</span><span>hạng chung #${overall.get(s)}</span></span>`;
  };
  const storyCard = s => `<button class="story ranked${L.compact ? " compact" : ""}" data-story="${esc(s.id)}|${s.w}">
    <span class="rk">#${singleStream ? streamRank[singleStream].get(s) : overall.get(s)}</span>
    <span class="body"><span class="meta"><span class="pill info">${esc(SCOPE_SHORT[s.d])}</span>${streamPills(s)}${esc(DIM_NAME[s.dm] || "Chưa gắn chiều")} · ${esc(s.c)} · Tuần ${wLabel(s.w)} · ${esc(s.e)} · ${s.n} nguồn độc lập${s.f ? ' <span class="pill warn">Tiêu điểm</span>' : ""}</span><h3>${esc(s.t)}</h3><p>${esc(s.s)}</p></span>
    ${scoreCell(s)}</button>`;
  const rankCol = x => {
    const k = scoreOf(x), list = ranked[x].slice(0, L.top);
    return `<section class="rank-col" style="--sc:${STREAM_COLOR[x]}"><header><span class="st-name"><i></i>${esc(STREAM_NAME[x])}</span><span class="disclaimer">${fmt(k.n)} tin${k.n ? ` · trung vị ${fmt(k.med, 2)}` : ""}</span></header>
      ${list.length ? `<ol>${list.map((s, i) => `<li><button class="rank-row" data-story="${esc(s.id)}|${s.w}"><span class="rk">${i + 1}</span>
        <span class="rt"><b>${esc(s.t)}</b><small>${esc(SCOPE_SHORT[s.d])} · ${esc(DIM_NAME[s.dm] || "Chưa gắn chiều")} · ${esc(s.c)} · Tuần ${wLabel(s.w)} · ${esc(s.e)} · hạng chung #${overall.get(s)}</small></span>
        <span class="rs"><b>${fmt(s.sc, 2)}</b><span class="sbar"><i style="width:${(100 * s.sc).toFixed(1)}%"></i></span></span></button></li>`).join("")}</ol>` : '<div class="empty">Không có tin khớp bộ lọc.</div>'}
      ${k.n > list.length ? `<button class="btn" data-seeall="${x}">Xem cả ${fmt(k.n)} tin của luồng</button>` : ""}</section>`;
  };
  // The stream whose best story sits lowest in the shared ranking is the one a single list hides.
  const buried = STREAM_IDS.filter(x => ranked[x].length).map(x => [x, overall.get(ranked[x][0])]).sort((a, b) => b[1] - a[1])[0];
  const rankNote = buried && buried[1] > 10
    ? `${STREAM_NAME[buried[0]]} có ${fmt(ranked[buried[0]].length)} tin (${fmt(pc(ranked[buried[0]].length, base.length))}% tin khớp bộ lọc), nhưng tin điểm cao nhất của luồng này chỉ đứng hạng ${buried[1]} trong xếp hạng chung (điểm ${fmt(ranked[buried[0]][0].sc, 2)}). Xếp riêng theo luồng để không bỏ sót tin tốt nhất của từng luồng.`
    : "Mỗi luồng đều có tin trong top 10 của xếp hạng chung với bộ lọc hiện tại.";
  v.innerHTML = `
  <header class="page"><div><h1>Tin &amp; nguồn</h1><p class="sub">Tìm, lọc và xếp hạng tin đã qua publish gate theo 4 luồng tin. Gộp Danh sách tin và Cập nhật của tôi.</p></div>
    <div class="seg-switch" role="group" aria-label="Cách xem"><button data-view="list" aria-pressed="${L.view === "list"}">Danh sách</button><button data-view="rank" aria-pressed="${L.view === "rank"}">Xếp hạng theo luồng</button></div></header>
  <div class="tabs" role="tablist"><button class="tab" role="tab" id="tab-all" aria-selected="${!L.followed}">Tất cả tin</button><button class="tab" role="tab" id="tab-fol" aria-selected="${L.followed}">Chủ đề tôi theo dõi (${state.follows.size})</button></div>
  <div class="stream-tabs" role="group" aria-label="Lọc theo luồng tin">
    <button class="st-tab" data-lstream="" aria-pressed="${!L.stream.length}"><span class="st-name"><i></i>Cả 4 luồng</span><b>${fmt(base.length)}</b><span class="st-sub">tin khớp bộ lọc</span><span class="st-meter"><i style="width:${base.length ? 100 : 0}%"></i></span></button>
    ${STREAM_IDS.map(streamTab).join("")}</div>
  <section class="panel">
    <div class="fbar">
      <div class="frow"><input type="search" id="q" placeholder="Tìm tiêu đề, tóm tắt, quốc gia…" value="${esc(L.q)}" aria-label="Tìm tin">
        ${L.view === "list" ? `<label class="frow"><span class="tag">Sắp xếp</span><select id="f-sort" aria-label="Sắp xếp">${opt("score", L.sort, "Điểm cao nhất")}${opt("new", L.sort, "Mới nhất")}${opt("src", L.sort, "Nhiều nguồn nhất")}${opt("flag", L.sort, "Tiêu điểm trước")}</select></label>` : ""}</div>
      <div class="frow dim-row" role="group" aria-label="Chiều thông tin"><span class="tag">Chiều</span><button class="chip" data-dm="" aria-pressed="${!L.dm.length}">Mọi chiều thông tin</button>${Object.keys(DIM_NAME).map(x => `<button class="chip" data-dm="${x}" aria-pressed="${L.dm.includes(x)}">${esc(DIM_NAME[x])}<b>${fmt(dimCount(x))}</b></button>`).join("")}</div>
      <div class="frow"><span class="tag">Lọc</span>
        ${filterChoices("f-scope", "Scope", SCOPE_IDS.map(id => [id, DATA.scopes[id]]), L.scope)}
        ${filterChoices("f-topic", "Chủ đề", topics, L.topic)}
        ${filterChoices("f-country", "Quốc gia", countries.map(country => [country, country]), L.country)}
        ${filterChoices("f-ev", "Mức bằng chứng", evs.map(code => [code, EV_SERIES.find(e => e.code === code).name]), L.ev)}
        ${rangeSelect("f-week-from", "Từ tuần", L.weekFrom)}${rangeSelect("f-week-to", "Đến tuần", L.weekTo)}
        <select id="f-min" aria-label="Điểm tối thiểu">${MIN_SCORES.map(m => opt(m, L.minScore, m ? "Điểm ≥ " + fmt(m, 1) : "Mọi điểm")).join("")}</select>
        <button class="chip" id="f-multi" aria-pressed="${L.multi}">≥ 2 nguồn</button><button class="chip" id="f-flag" aria-pressed="${L.flagged}">Tiêu điểm</button><button class="btn" id="f-apply">Áp dụng bộ lọc</button></div>
      <div class="frow"><span class="tag">Hiển thị</span>
        ${L.view === "list"
          ? `<select id="f-per" aria-label="Số tin mỗi trang">${[15, 30, 50].map(n => opt(n, L.per, n + " tin mỗi trang")).join("")}</select><button class="chip" id="f-compact" aria-pressed="${L.compact}">Ẩn tóm tắt</button>`
          : `<select id="f-top" aria-label="Số tin mỗi luồng">${[5, 10, 20].map(n => opt(n, L.top, "Top " + n + " mỗi luồng")).join("")}</select>`}</div>
      ${active.length ? `<div class="active-f"><span>Đang lọc:</span>${active.map(([key, label]) => `<button class="chip x" data-unset="${key}" aria-label="Bỏ lọc ${esc(label)}">${esc(label)}</button>`).join("")}<button class="link" id="f-clear">Bỏ tất cả</button></div>` : ""}
    </div>
    ${L.followed && !state.follows.size ? '<div class="empty">Bạn chưa theo dõi chủ đề nào. Mở một chủ đề ở Tổng quan hoặc Xu hướng rồi bấm “Theo dõi”.</div>'
      : L.view === "rank" ? `${insight(rankNote, "Vì sao xếp theo luồng")}
        <div class="rank-grid${singleStream ? " one" : ""}">${STREAM_IDS.filter(x => matchesChoice(L.stream, x)).map(rankCol).join("")}</div>
        <p class="disclaimer">Điểm là điểm xếp hạng hiện có của tin (0–1), không đổi công thức. Tin có bài từ hai luồng xuất hiện ở cả hai cột. “Hạng chung” là thứ hạng trong mọi luồng với cùng bộ lọc.</p>`
      : `<div class="pager"><span>${fmt(rows.length)} tin · số # là hạng theo điểm ${singleStream ? "trong luồng " + esc(STREAM_NAME[singleStream]) : "chung"}</span>${singleStream ? `<button class="link" data-stream="${singleStream}">Xem phễu lọc của luồng ${esc(STREAM_NAME[singleStream])}</button>` : ""}</div>
        <div class="list">${shown.map(storyCard).join("") || '<div class="empty">Không có tin khớp bộ lọc.</div>'}</div>
        <div class="pager"><button class="btn" id="pg-prev" ${L.page === 0 ? "disabled" : ""}>Trang trước</button><span>Trang ${L.page + 1} / ${pages}</span><button class="btn" id="pg-next" ${L.page >= pages - 1 ? "disabled" : ""}>Trang sau</button></div>`}
  </section>${NOTICE}`;
  const set = (k, val) => { L[k] = val; L.page = 0; render(); };
  const keep = (k, val) => { store.set("list-" + k, val); set(k, val); };
  const on = (id, ev, fn) => { const n = byId(id); if (n) n.addEventListener(ev, fn); };
  const checked = id => [...byId(id).querySelectorAll("input:checked")].map(input => input.value);
  const pressed = key => [...v.querySelectorAll(`[data-${key}][aria-pressed="true"]`)].map(button => button.dataset[key]).filter(Boolean);
  const apply = () => {
    const filters = {
      q: byId("q").value.trim(), scope: checked("f-scope"), topic: checked("f-topic"),
      country: checked("f-country"), weekFrom: byId("f-week-from").value, weekTo: byId("f-week-to").value, ev: checked("f-ev"),
      minScore: Number(byId("f-min").value), sort: byId("f-sort")?.value ?? L.sort,
      multi: byId("f-multi").getAttribute("aria-pressed") === "true",
      flagged: byId("f-flag").getAttribute("aria-pressed") === "true",
      dm: pressed("dm"), stream: pressed("lstream"),
    };
    if (Object.entries(filters).every(([key, value]) => Array.isArray(value)
      ? value.length === L[key].length && value.every(item => L[key].includes(item))
      : L[key] === value)) return;
    Object.assign(L, filters, {page: 0});
    render();
  };
  on("f-apply", "click", apply);
  on("q", "keydown", event => { if (event.key === "Enter" && !event.isComposing) apply(); });
  for (const id of ["f-scope", "f-topic", "f-country", "f-ev"]) {
    on(id, "change", () => { byId(id).querySelector("[data-choice-count]").textContent = checked(id).length || ""; });
  }
  v.querySelectorAll(".filter-choices").forEach(group => group.addEventListener("toggle", () => {
    if (group.open) v.querySelectorAll(".filter-choices[open]").forEach(other => { if (other !== group) other.open = false; });
  }));
  const weekFrom = byId("f-week-from"), weekTo = byId("f-week-to");
  for (const input of [weekFrom, weekTo]) {
    input.addEventListener("change", () => {
      if (!weekFrom.value || !weekTo.value || weekFrom.value <= weekTo.value) return;
      (input === weekFrom ? weekTo : weekFrom).value = input.value;
    });
  }
  on("f-per", "change", e => keep("per", +e.target.value));
  on("f-top", "change", e => keep("top", +e.target.value));
  on("f-compact", "click", () => keep("compact", !L.compact));
  for (const id of ["f-multi", "f-flag"]) {
    on(id, "click", event => {
      const button = event.currentTarget;
      button.setAttribute("aria-pressed", button.getAttribute("aria-pressed") !== "true");
    });
  }
  on("tab-all", "click", () => set("followed", false));
  on("tab-fol", "click", () => set("followed", true));
  on("f-clear", "click", () => { Object.assign(L, LIST_RESET, { followed: L.followed }); render(); });
  v.querySelectorAll("[data-view]").forEach(b => b.addEventListener("click", () => keep("view", b.dataset.view)));
  for (const key of ["dm", "lstream"]) {
    const buttons = v.querySelectorAll(`[data-${key}]`);
    buttons.forEach(button => button.addEventListener("click", () => {
      const chosen = toggleChoice(pressed(key), button.dataset[key]);
      buttons.forEach(item => item.setAttribute("aria-pressed", item.dataset[key] ? chosen.includes(item.dataset[key]) : !chosen.length));
    }));
  }
  v.querySelectorAll("[data-unset]").forEach(b => b.addEventListener("click", () => { const key = b.dataset.unset; set(key, LIST_RESET[key]); }));
  v.querySelectorAll("[data-seeall]").forEach(b => b.addEventListener("click", () => { Object.assign(L, { stream: [b.dataset.seeall], sort: "score" }); keep("view", "list"); root.scrollIntoView({block: "start"}); }));
  on("pg-prev", "click", () => { L.page--; render(); root.scrollIntoView({block: "start"}); });
  on("pg-next", "click", () => { L.page++; render(); root.scrollIntoView({block: "start"}); });
}

function renderChat(v) {
  renderNativeHeader(v, { route: "hoi-dap", title: "Trợ lý", sub: "Đang mở…" });
}

function renderReports(v) {
  if (!data.reportWeeks) {
    v.innerHTML = '<header class="page"><h1>Báo cáo</h1></header>';
    return;
  }
  const reportWeek = data.reportWeek;
  const summaryWeek = reportWeek || data.currentSummaryWeek;
  const summaryIndex = WEEKS.indexOf(summaryWeek);
  v.innerHTML = `
  <header class="page"><div><h1>Báo cáo</h1><p class="sub">Kỳ đã xuất bản, trạng thái từng scope, Excel và email hằng tuần.</p></div>
    <label class="controls"><span class="tag">Kỳ báo cáo</span><select id="wk-rep">${data.reportWeeks.map(week =>
      `<option value="${esc(week)}" ${week === reportWeek ? "selected" : ""}>${week ? wRange(week) : "Kỳ hiện hành"}</option>`
    ).join("")}</select></label></header>
  ${summaryIndex >= 0 ? richBrief(summaryIndex) : ""}
  <div class="controls"><button class="btn" id="report-download">Đến phần tải Excel</button><button class="btn" data-native="Bản tổng hợp">Bản tổng hợp</button></div>
  <section class="panel"><h2>Các kỳ gần đây</h2><div class="tablebox"><table class="data"><thead><tr><th>Tuần</th>${SCOPE_IDS.map(d => `<th>${esc(SCOPE_SHORT[d])}</th>`).join("")}<th>Tổng</th></tr></thead><tbody>
  ${WEEKS.map((w, i) => i).reverse().map(i => `<tr ${i === summaryIndex ? 'style="outline:2px solid var(--fg);outline-offset:-2px"' : ""}><td><strong>${wRange(WEEKS[i])}</strong></td>${SCOPE_IDS.map(d => { const n = total(i, d); const held = HELD[d] && i === WEEKS.length - 1; return `<td>${n} ${held ? '<span class="pill warn">Giữ</span>' : n >= MIN_WEEK ? '<span class="pill ok">Đủ</span>' : n ? '<span class="pill plain">Ít</span>' : ""}</td>`; }).join("")}<td>${total(i)}</td></tr>`).join("")}
  </tbody></table></div><p class="disclaimer">“Đủ”: từ ${MIN_WEEK} tin trở lên. “Ít”: dưới ${MIN_WEEK} tin, không dùng để so sánh tỷ trọng.</p></section>`;
  byId("wk-rep").addEventListener("change", event => {
    const select = event.currentTarget;
    if (select.value === reportWeek || pendingTimer) return;
    select.disabled = true;
    openNative("Báo cáo", {week: select.value});
  });
  byId("report-download").addEventListener("click", () => {
    document.querySelector(".st-key-section-report-download")?.scrollIntoView({block: "start"});
  });
  byId("rb-copy")?.addEventListener("click", async e => {
    const text = byId("rb-body").innerText.replace(/\n{3,}/g, "\n\n");
    const b = e.currentTarget;
    try { await navigator.clipboard.writeText(text); b.textContent = "Đã sao chép"; }
    catch (err) { const r = document.createRange(); r.selectNodeContents(byId("rb-body")); const s = getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = "Đã chọn văn bản, nhấn Ctrl+C"; }
    setTimeout(() => { b.textContent = "Sao chép bản tóm tắt"; }, 2500);
  });
}

// Rule-based period summary: descriptive counts, shifts, countries, facts and stories only.
const FACT_PRIORITY = ["price", "policy", "capacity", "funding", "service", "demand", "technology"];
function factLine(f) {
  const unit = f.unit && f.unit !== MISSING && !String(f.value).includes(f.unit) ? " " + f.unit : "";
  const when = f.asOf && f.asOf !== MISSING ? ` (${f.asOf})` : "";
  return `<li><span class="pill info">${KIND_SHORT[f.kind] || esc(f.kind)}</span> ${esc(f.entity)}: <strong>${esc(f.value)}${esc(unit)}</strong>${esc(when)} · ${esc(f.s.c)} · <button class="link" data-story="${esc(f.s.id)}|${f.s.w}">nguồn</button></li>`;
}
function pickFacts(rows, limit) {
  const seen = new Set();
  return factsOf(rows).filter(f => f.value && f.value !== MISSING && f.value.length <= 90 && f.entity)
    .sort((a, b) => FACT_PRIORITY.indexOf(a.kind) - FACT_PRIORITY.indexOf(b.kind) || b.s.n - a.s.n || b.s.sc - a.s.sc)
    .filter(f => { const k = f.entity + "|" + f.value; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, limit);
}
function scopeBrief(d, wi) {
  const rows = inWeek(wi, d), n = rows.length, prev = wi ? total(wi - 1, d) : null;
  const baseIdx = []; for (let i = Math.max(0, wi - BASE_WEEKS); i < wi; i++) baseIdx.push(i);
  const avg = baseIdx.length ? baseIdx.reduce((a, i) => a + total(i, d), 0) / baseIdx.length : null;
  const held = HELD[d] && wi === WEEKS.length - 1, small = n < MIN_WEEK;
  const st = topicStats(d, wi);
  const biggest = [...st.topics].sort((a, b) => b.now - a.now).filter(r => r.n).slice(0, 3);
  const moves = small || !st.bt ? [] : st.topics.filter(r => r.n >= 3).map(r => ({ ...r, diff: r.now - r.base })).filter(r => Math.abs(r.diff) >= SHIFT_MIN).sort((a, b) => b.diff - a.diff);
  const byC = Object.create(null); rows.forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]).slice(0, 3);
  const top = [...rows].sort((a, b) => b.n - a.n || b.sc - a.sc).slice(0, 3);
  const flagged = rows.filter(s => s.f), multi = rows.filter(s => s.n >= 2).length;
  const facts = pickFacts(rows, 4);
  const streams = STREAM_IDS.map(x => [x, rows.filter(s => (s.st || []).includes(x)).length]).filter(e => e[1]);
  const delta = (a, b) => b == null ? "" : `<span class="${a >= b ? "up" : "down"}">${a >= b ? "+" : "−"}${fmt(Math.abs(a - b))}</span>`;
  return `<article class="rb">
    <h3>${esc(DATA.scopes[d])} ${held ? '<span class="pill warn">Kỳ mới đang giữ</span>' : small ? '<span class="pill plain">Ít tin</span>' : '<span class="pill ok">Đủ dữ liệu</span>'}</h3>
    <div class="meta num"><span><strong style="color:var(--fg)">${n} tin</strong></span><span>Tuần trước ${prev ?? "–"} ${delta(n, prev)}</span><span>TB ${baseIdx.length} tuần ${avg == null ? "–" : fmt(avg, 1)}</span><span>${multi} tin ≥ 2 nguồn</span></div>
    ${held ? `<div class="banner">${esc(HELD[d])}</div>` : ""}
    <div><h4>Chủ đề được nhắc nhiều nhất</h4><ul>${biggest.map(r => `<li><button class="link" data-topic="${d}|${r.id}">${esc(r.label)}</button> <span class="num">${fmt(r.now)}% (${r.n} tin)</span></li>`).join("") || "<li>[Chưa có thông tin]</li>"}</ul></div>
    <div><h4>Thay đổi so với ${baseIdx.length} tuần trước</h4><ul>${small ? `<li>Chưa so sánh: dưới ${MIN_WEEK} tin.</li>` : moves.length ? moves.slice(0, 4).map(r => `<li><button class="link" data-topic="${d}|${r.id}">${esc(r.label)}</button> <span class="${r.diff > 0 ? "up" : "down"}">${fmt(r.base)}% → ${fmt(r.now)}%</span></li>`).join("") : `<li>Không chủ đề nào đổi quá ${SHIFT_MIN} điểm %.</li>`}</ul></div>
    <div><h4>Quốc gia</h4><ul>${cs.map(([c, k]) => `<li><button class="link" data-market="${esc(c)}|">${esc(c)}</button> <span class="num">${k} tin (${fmt(100 * k / Math.max(1, n))}%)</span></li>`).join("") || "<li>[Chưa có thông tin]</li>"}</ul></div>
    <div><h4>Số liệu mới trong kỳ</h4><ul>${facts.map(factLine).join("") || "<li>[Chưa có thông tin] Không có số liệu trích được trong tuần.</li>"}</ul></div>
    <div><h4>Tin nổi bật</h4><ul>${top.map(s => `<li><button class="link" data-story="${esc(s.id)}|${s.w}">${esc(s.t)}</button> <span class="meta" style="display:inline">· ${esc(s.c)} · ${s.n} nguồn${s.f ? " · Tiêu điểm" : ""}</span></li>`).join("") || "<li>[Chưa có thông tin]</li>"}</ul></div>
    <div class="meta">${flagged.length ? `<span class="pill warn">Tiêu điểm</span> ${flagged.length} tin (${fmt(100 * flagged.length / Math.max(1, n))}%)` : '<span class="pill ok">Không có tin gắn cờ</span>'} · Luồng: ${streams.map(([x, k]) => `${esc(STREAM_NAME[x])} ${k}`).join(", ") || "–"}</div>
  </article>`;
}
function richBrief(wi) {
  const rows = inWeek(wi), n = rows.length, prev = wi ? total(wi - 1) : null;
  const byC = Object.create(null); rows.forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]).slice(0, 4);
  const kinds = {}; factsOf(rows).forEach(f => kinds[f.kind] = (kinds[f.kind] || 0) + 1);
  const multi = rows.filter(s => s.n >= 2).length, flagged = rows.filter(s => s.f).length;
  const pct = k => fmt(100 * k / Math.max(1, n));
  const scopeState = SCOPE_IDS.map(d => { const k = total(wi, d); return `${esc(SCOPE_SHORT[d])} ${k}${HELD[d] && wi === WEEKS.length - 1 ? " (giữ)" : k < MIN_WEEK ? " (ít)" : ""}`; }).join(" · ");
  return `<section class="panel" id="rep"><div class="panel-head"><div><h2>Bản tóm tắt kỳ · Tuần ${wRange(WEEKS[wi])}</h2><p class="lede">Bản đi kèm email hằng tuần. Nhận định do LLM tổng hợp từ tin đã xuất bản và đã kiểm chứng từng câu; số liệu bên dưới tính bằng quy tắc. Mỗi mục bấm được để mở nguồn.</p></div>
    <div class="controls"><button class="btn primary" id="rb-copy">Sao chép bản tóm tắt</button></div></div>
    <div id="rb-body" style="display:grid;gap:14px">
    ${readingBox(wi, true)}
    ${heroBox(wi)}
    <div class="overall">
      <div><span class="tag">Toàn kỳ</span><strong class="num" style="font-size:20px">${fmt(n)} tin</strong><span class="num">Tuần trước ${prev ?? "–"}${prev == null ? "" : ` (${n >= prev ? "+" : "−"}${fmt(Math.abs(n - prev))})`}</span><span>${scopeState}</span></div>
      <div><span class="tag">Quốc gia chính</span>${cs.map(([c, k]) => `<span class="num">${esc(c)}: ${k} tin (${pct(k)}%)</span>`).join("")}</div>
      <div><span class="tag">Số liệu trích được</span>${KIND_ORDER.filter(k => kinds[k]).map(k => `<span class="num">${KIND_SHORT[k]}: ${kinds[k]}</span>`).join("") || "<span>[Chưa có thông tin]</span>"}</div>
      <div><span class="tag">Độ tin cậy</span><span class="num">${multi} tin (${pct(multi)}%) có từ 2 nguồn độc lập</span><span class="num">${flagged} tin (${pct(flagged)}%) gắn cờ Tiêu điểm</span></div>
      <div class="wide"><span class="tag">Tin theo luồng</span><span class="num">${STREAM_IDS.map(x => { const k = rows.filter(s => (s.st || []).includes(x)).length; return `${esc(STREAM_NAME[x])}: ${k} (${pct(k)}%)`; }).join(" · ")}</span></div>
    </div>
    <ul class="brief">${briefLines(wi).map(([t, s]) => `<li><span class="tag">${esc(t)}</span><span>${s}</span></li>`).join("")}</ul>
    <div class="rb-grid">${SCOPE_IDS.map(d => scopeBrief(d, wi)).join("")}</div>
    ${NOTICE}</div></section>`;
}

// Collection funnel and published source coverage.
function renderStreams(v) {
  const streams = state.stream, scopes = state.streamScope;
  const sel = streams.length === 1 ? streams[0] : "";
  const ids = STREAM_IDS.filter(id => matchesChoice(streams, id));
  const sc = scopes.map(id => DATA.scopes[id]).join(", ");
  const scopeIds = SCOPE_IDS.filter(id => matchesChoice(scopes, id));
  const C = STREAMS.collection, F = STREAMS.filter, R = STREAMS.reasons, SF = STREAMS.scope_filter;
  const sumv = o => Object.values(o || {}).reduce((a, b) => a + b, 0);
  const pubRows = x => S.filter(s => inStream(s, x) && matchesChoice(scopes, s.d));
  const scopeStatus = (x, k) => scopes.length
    ? Object.entries(STREAMS.filter_by_scopes[x] || {}).reduce((total, [key, counts]) =>
      total + (matchesAny(scopes, key.split("|")) ? counts[k] || 0 : 0), 0)
    : (F[x] || {})[k] || 0;
  const passed = x => scopeStatus(x, "candidate") + scopeStatus(x, "review");
  const errs = x => sumv(STREAMS.errors[x]);
  const gateWeeks = Math.ceil(STREAMS.gate.window / 7);
  const win = WEEKS.slice(-gateWeeks);
  const gateCount = (d, x) => S.filter(s => s.d === d && (s.st || []).includes(x) && win.includes(s.w)).length;
  const card = x => {
    const c = C[x] || {}, pub = pubRows(x).length;
    return `<button class="kpi" data-pick="${x}" aria-pressed="${streams.includes(x)}">
      <span class="label">${esc(STREAM_NAME[x])} ${errs(x) ? `<span class="pill warn">${errs(x)} nguồn lỗi</span>` : '<span class="pill ok">Ổn</span>'}</span>
      <span class="value">${fmt(pub)}</span><span class="delta">tin đã xuất bản${sc ? " · " + esc(sc) : ""}</span>
      <span class="delta">${esc(STREAM_DESC[x])} · ${STREAMS.enabled[x] || 0} nguồn bật</span>
      <span class="delta">${fmt(c.discovered)} link → ${fmt(STREAMS.raw[x])} bài lưu → ${fmt(passed(x))} qua bộ lọc → ${fmt(STREAMS.processed[x])} xử lý AI</span></button>`;
  };
  const stages = x => {
    const c = C[x] || {};
    return [
      { label: "Link tìm thấy", v: c.discovered, unit: "link", note: "Số lượt tìm thấy link trong lần thu thập gần nhất.", drops: [["Quá cũ", c.too_old], ["Quá ngắn", c.too_short], ["Lạc đề theo từ khóa", c.off_topic]] },
      { label: "Đã tải nội dung", v: c.fetched, unit: "lần tải", drops: [["Lỗi tải", c.failed]] },
      { label: "Bài đã lưu", v: STREAMS.raw[x], unit: "bài", note: "Bài duy nhất trong kho, sau khi bỏ trùng." },
      { label: "Qua bộ lọc phạm vi", v: passed(x), unit: "bài", note: sc ? `Theo scope ${sc}.` : "Ứng viên cộng cần xem xét, mọi scope.", drops: [["Bị loại", scopeStatus(x, "excluded")]], split: [["Ứng viên", scopeStatus(x, "candidate")], ["Cần xem xét", scopeStatus(x, "review")]] },
      { label: "Đã xử lý AI", v: STREAMS.processed[x], unit: "bài", note: "Gộp tin, tóm tắt và kiểm chứng; mọi scope." },
      { label: "Tin đã xuất bản", v: pubRows(x).length, unit: "tin", note: "Tin qua publish gate có ít nhất một bài từ luồng này." },
    ];
  };
  const logw = (n, max) => n > 0 ? Math.max(2, 100 * Math.log10(n + 1) / Math.log10(max + 1)) : 0;
  const funnel = x => {
    const st = stages(x), max = Math.max(1, ...st.map(s => s.v || 0));
    return `<div class="bars">${st.map((s, i) => {
      const prev = i ? st[i - 1].v : null, rate = prev ? 100 * (s.v || 0) / prev : null;
      return `<div class="funnel-step"><div class="bar" style="grid-template-columns:150px minmax(0,1fr) 120px" data-tip="${esc(s.label)}: ${fmt(s.v)} ${s.unit}${s.note ? "<br>" + esc(s.note) : ""}"><span><b>${esc(s.label)}</b></span><span class="track" style="height:14px"><i style="width:${logw(s.v || 0, max).toFixed(1)}%"></i></span><span class="v">${fmt(s.v)} <small style="color:var(--muted)">${rate != null ? `(${fmt(rate, rate < 1 ? 1 : 0)}%)` : s.unit}</small></span></div>
        ${(s.split || []).concat((s.drops || []).map(d => ["−" + d[0], d[1]])).filter(d => d[1]).map(d => `<div class="meta" style="padding-left:158px">${esc(d[0])}: ${fmt(d[1])}</div>`).join("")}</div>`;
    }).join("")}</div>`;
  };
  const reasons = x => { const r = Object.entries(R[x] || {}).sort((a, b) => b[1] - a[1]), m = Math.max(1, ...r.map(e => e[1])); return `<div class="bars">${r.map(([k, n]) => `<div class="bar" style="grid-template-columns:200px minmax(0,1fr) 60px"><span>${esc(REASON[k] || k)}</span><span class="track"><i style="width:${(100 * n / m).toFixed(1)}%;${/candidate/.test(k) ? "background:var(--up)" : /no_market/.test(k) ? "background:var(--base-dot)" : ""}"></i></span><span class="v">${fmt(n)}</span></div>`).join("")}</div>`; };
  v.innerHTML = `
  <header class="page"><div><h1>Luồng thông tin</h1><p class="sub">Mỗi luồng thu được bao nhiêu, bị lọc ở bước nào, vì lý do gì, và còn lại bao nhiêu tin xuất bản.</p></div>
    <div class="chips" role="group" aria-label="Scope"><button class="chip" data-stream-scope="" aria-pressed="${!scopes.length}">Mọi scope</button>${SCOPE_IDS.map(id => `<button class="chip" data-stream-scope="${esc(id)}" aria-pressed="${scopes.includes(id)}">${esc(DATA.scopes[id])}</button>`).join("")}</div></header>
  <div class="kpis">${STREAM_IDS.map(card).join("")}</div>
  ${data.fixture ? "" : `<div class="controls"><button class="btn" data-native="Thu thập dữ liệu">Thu thập dữ liệu</button><button class="btn" data-native="Kho bài đã cào">Kho bài đã cào</button><button class="btn" data-native="Kiểm tra xuất bản">Kiểm tra xuất bản</button></div>`}
  <section class="panel"><div class="panel-head"><div><h2>${sel ? "Phễu lọc · " + esc(STREAM_NAME[sel]) : "Phễu lọc của " + ids.length + " luồng"}</h2><p class="lede">Độ dài thanh theo thang log để thấy được cả bước nhỏ. Số trong ngoặc: phần còn lại so với bước trước. Các bước đếm khác đơn vị (link, bài, tin) nên chỉ dùng để so tương đối.</p></div>
    <div class="chips" role="group" aria-label="Luồng"><button class="chip" data-pick="" aria-pressed="${!streams.length}">Cả 4 luồng</button>${STREAM_IDS.map(x => `<button class="chip" data-pick="${x}" aria-pressed="${streams.includes(x)}">${esc(STREAM_NAME[x])}</button>`).join("")}</div></div>
    <div class="${sel ? "" : "grid2"}">${ids.map(x => `<div style="display:grid;gap:10px;min-width:0">${sel ? "" : `<h3 style="margin:0;font-size:15px">${esc(STREAM_NAME[x])}</h3>`}${funnel(x)}</div>`).join("")}</div>
    ${sel ? `<div class="controls"><button class="btn" data-liststream="${sel}">Xem ${pubRows(sel).length} tin của luồng này</button></div>` : ""}
    ${insight(sel ? (() => { const c = C[sel] || {}, drops = [["quá cũ", c.too_old], ["lạc đề theo từ khóa", c.off_topic], ["quá ngắn", c.too_short]].sort((a, b) => b[1] - a[1]); const rs = Object.entries(R[sel] || {}).filter(([k]) => !/candidate/.test(k)).sort((a, b) => b[1] - a[1])[0];
        return `Từ ${fmt(c.discovered)} link, luồng ${STREAM_NAME[sel]} giữ lại ${fmt(STREAMS.raw[sel])} bài và cho ra ${fmt(pubRows(sel).length)} tin xuất bản${sc ? " ở " + sc : ""}, tức khoảng ${fmt(pc(pubRows(sel).length, c.discovered), 2)}% số link. Bước lọc mạnh nhất lúc thu thập là ${drops[0][0]} (${fmt(drops[0][1])} link). ${rs ? `Ở bộ lọc phạm vi, lý do phổ biến nhất là “${REASON[rs[0]] || rs[0]}” (${fmt(rs[1])} bài).` : ""} ${errs(sel) ? `Lượt gần nhất có ${errs(sel)} nguồn lỗi.` : ""}`; })()
      : (() => { const y = ids.map(x => [x, pc(pubRows(x).length, (C[x] || {}).discovered || 1)]).sort((a, b) => b[1] - a[1]); const big = ids.map(x => [x, pubRows(x).length]).sort((a, b) => b[1] - a[1]);
        return `${STREAM_NAME[big[0][0]]} cho nhiều tin xuất bản nhất (${big[0][1]} tin), ${STREAM_NAME[big.at(-1)[0]]} ít nhất (${big.at(-1)[1]} tin). Tính theo hiệu suất từ link đến tin, ${STREAM_NAME[y[0][0]]} cao nhất (${fmt(y[0][1], 2)}%) và ${STREAM_NAME[y.at(-1)[0]]} thấp nhất (${fmt(y.at(-1)[1], 2)}%). Luồng có hiệu suất thấp tốn nhiều lượt tải cho ít tin, nhưng vẫn có thể là luồng duy nhất cho một scope.`; })())}</section>
  <section class="panel"><div><h2>Nhóm nguồn đưa tin đầu tiên</h2><p class="lede">Với mỗi tin, nhóm nguồn có bài đăng sớm nhất theo trail. ${sc ? esc(sc) : "Mọi scope"}.</p></div>
    ${(() => { const rows = S.filter(s => matchesChoice(scopes, s.d) && matchesAny(streams, s.st || []) && (s.rl || []).length), first = {}; rows.forEach(s => first[s.rl[0]] = (first[s.rl[0]] || 0) + 1);
      const paths = {}; rows.forEach(s => { const p = s.rl.filter((r, i) => r !== s.rl[i - 1]).map(r => ROLE[r] || r).join(" → "); paths[p] = (paths[p] || 0) + 1; });
      const fe = Object.entries(first).sort((a, b) => b[1] - a[1]), mx = Math.max(1, ...fe.map(e => e[1])), pe = Object.entries(paths).sort((a, b) => b[1] - a[1]).slice(0, 5);
      return `<div class="grid2"><div class="bars">${fe.map(([r, k]) => `<div class="bar" style="grid-template-columns:180px minmax(0,1fr) 60px"><span>${esc(ROLE[r] || r)}</span><span class="track"><i style="width:${(100 * k / mx).toFixed(1)}%"></i></span><span class="v">${k}</span></div>`).join("")}</div>
        <div><h4 style="margin:0 0 6px;font-size:13px;color:var(--muted);font-weight:500">Đường đi phổ biến của nguồn</h4><ul style="margin:0;padding-left:18px;display:grid;gap:4px;font-size:13px">${pe.map(([p, k]) => `<li>${esc(p)} <span class="disclaimer">${k} tin</span></li>`).join("")}</ul></div></div>
        ${insight(`${fe.length ? `${fmt(pc(fe[0][1], rows.length))}% tin xuất hiện đầu tiên ở nhóm “${ROLE[fe[0][0]] || fe[0][0]}”.` : ""} ${pe.filter(([p]) => p.includes("→")).length ? `Có ${pe.filter(([p]) => p.includes("→")).reduce((a, [, k]) => a + k, 0)} tin đi qua nhiều nhóm nguồn trong 5 đường đi phổ biến.` : "Hầu hết tin chỉ có một nhóm nguồn, nên chưa thấy đường lan truyền giữa các nhóm."} Thứ tự dựa trên ngày đăng; bài đăng trước không chứng minh bài sau đã dẫn lại.`)}`; })()}</section>
  <div class="grid2">
    <section class="panel"><div><h2>Lý do lọc${sel ? " · " + esc(STREAM_NAME[sel]) : ""}</h2><p class="lede">Nhãn của bộ lọc phạm vi trên bài đã lưu, mọi scope. Xanh: được giữ. Xám: chờ xem xét. Đậm: bị loại.</p></div>
      ${ids.map(x => `${sel ? "" : `<h4 style="margin:4px 0 0;font-size:13px;color:var(--muted)">${esc(STREAM_NAME[x])}</h4>`}${reasons(x)}`).join("")}</section>
    <section class="panel"><div><h2>Bộ lọc phạm vi theo scope</h2><p class="lede">Bài đã lưu: ứng viên / cần xem xét / bị loại, theo từng scope.</p></div>
      <div class="scroll"><table class="data" style="min-width:420px"><thead><tr><th>Luồng</th>${scopeIds.map(d => `<th>${esc(SCOPE_SHORT[d])}</th>`).join("")}</tr></thead><tbody>
      ${ids.map(x => `<tr><td><strong>${esc(STREAM_NAME[x])}</strong></td>${scopeIds.map(d => { const f = (SF[x] || {})[d] || {}; return `<td><span class="up">${fmt(f.candidate || 0)}</span> / ${fmt(f.review || 0)} / <span style="color:var(--muted)">${fmt(f.excluded || 0)}</span></td>`; }).join("")}</tr>`).join("")}
      </tbody></table></div></section>
  </div>
  <section class="panel"><div><h2>Điều kiện publish gate: số luồng có tin</h2><p class="lede">Tin đã xuất bản trong ${gateWeeks} tuần gần nhất (minh họa cửa sổ ${STREAMS.gate.window} ngày), theo scope và luồng. Mỗi scope cần tin từ ít nhất ${STREAMS.gate.min_streams} trong 4 luồng. Bấm ô để xem tin. Kết quả chính thức nằm ở Kiểm tra xuất bản.</p></div>
    <div class="scroll"><table class="heat"><thead><tr><th class="row">Scope</th>${ids.map(x => `<th>${esc(STREAM_NAME[x])}</th>`).join("")}<th>Số luồng</th></tr></thead><tbody>
    ${scopeIds.map(d => { const cnt = STREAM_IDS.map(x => gateCount(d, x)), ok = cnt.filter(n => n > 0).length, mx = Math.max(1, ...cnt);
      return `<tr><th class="row">${esc(DATA.scopes[d])}</th>${ids.map(x => { const n = cnt[STREAM_IDS.indexOf(x)]; return `<td style="${n ? heatStyle(Math.sqrt(n), Math.sqrt(mx)) : "color:var(--down);font-weight:600"}" data-gate="${d}|${x}" data-tip="${esc(DATA.scopes[d])} · ${esc(STREAM_NAME[x])}: ${n} tin trong 6 tuần">${n || "0"}</td>`; }).join("")}<td style="cursor:default"><span class="pill plain">${ok}/4</span></td></tr>`; }).join("")}
    </tbody></table></div>
  </section>
  <section class="panel"><div><h2>Tin xuất bản theo tuần và luồng</h2><p class="lede">${sc ? esc(sc) : "Mọi scope"}. Bấm ô để mở danh sách tin.</p></div>
    <div class="scroll"><table class="heat"><thead><tr><th class="row">Luồng</th>${WEEKS.map(w => `<th>${wLabel(w)}</th>`).join("")}</tr></thead><tbody>
    ${(() => { const m = ids.map(x => WEEKS.map(w => pubRows(x).filter(s => s.w === w).length)), mx = Math.max(1, ...m.flat());
      return ids.map((x, r) => `<tr><th class="row">${esc(STREAM_NAME[x])}</th>${m[r].map((n, i) => `<td style="${n ? heatStyle(Math.sqrt(n), Math.sqrt(mx)) : "color:var(--muted)"}" data-wk="${x}|${i}" data-tip="${esc(STREAM_NAME[x])} · tuần ${wRange(WEEKS[i])}: ${n} tin">${n || "·"}</td>`).join("")}</tr>`).join(""); })()}
    </tbody></table></div></section>
  <section class="panel"><div><h2>Nguồn lỗi ở lượt gần nhất</h2><p class="lede">Theo quy tắc thu thập: không đọc được robots.txt hoặc HTTP 403 thì dừng nguồn và ghi log.</p></div>
    <div class="quality">${STREAM_IDS.map(x => { const e = Object.entries(STREAMS.errors[x] || {}); return `<span><b>${esc(STREAM_NAME[x])}</b>: ${e.length ? e.map(([k, n]) => `${esc(k)} × ${n}`).join(", ") : "không có lỗi"}</span>`; }).join("")}</div></section>`;
  v.querySelectorAll("[data-pick], [data-stream-scope]").forEach(button => button.addEventListener("click", () => {
    if (Object.hasOwn(button.dataset, "pick")) state.stream = toggleChoice(streams, button.dataset.pick);
    else state.streamScope = toggleChoice(scopes, button.dataset.streamScope);
    render();
  }));
  const toList = patch => { Object.assign(state.list, LIST_RESET, patch); go("tin-nguon"); };
  v.querySelectorAll("[data-liststream]").forEach(b => b.addEventListener("click", () => toList({ stream: [b.dataset.liststream], scope: scopes })));
  v.querySelectorAll("[data-gate]").forEach(td => td.addEventListener("click", () => { const [d, x] = td.dataset.gate.split("|"); toList({ scope: [d], stream: [x] }); }));
  v.querySelectorAll("[data-wk]").forEach(td => td.addEventListener("click", () => { const [x, i] = td.dataset.wk.split("|"); toList({ stream: [x], ...singleWeek(WEEKS[i]), scope: scopes }); }));
}

function renderAdmin(v) {
  renderNativeHeader(v, { route: "quan-tri", title: "Vận hành hệ thống", sub: "Đang mở…" });
}
// Header of a page whose body is Streamlit content: title and way back.
function renderNativeHeader(v, info = NATIVE) {
  const home = NATIVE_ROUTES[info.route];
  const back = info.page && info.route !== "quan-tri" && info.route !== "cua-toi" && info.page !== home
    ? `<button class="btn" data-go="${info.route}">← ${esc(PAGE_NAMES[info.route])}</button>` : "";
  v.innerHTML = `<header class="page"><div><h1>${esc(info.title)}</h1>
    ${info.sub ? `<p class="sub">${esc(info.sub)}</p>` : ""}</div>${back}</header>`;
}
// Scroll to a section of the Streamlit content, waiting briefly until the server has drawn it.
// Sections further down can take several seconds to arrive; the reader's own scroll cancels it.
function jumpTo(slug, smooth = true) {
  const started = performance.now();
  let cancelled = false;
  const cancel = () => { cancelled = true; };
  addEventListener("wheel", cancel, { once: true, passive: true });
  addEventListener("touchmove", cancel, { once: true, passive: true });
  const find = () => {
    if (cancelled) return;
    const target = document.querySelector(".st-key-admin-" + CSS.escape(slug));
    if (target) {
      removeEventListener("wheel", cancel);
      removeEventListener("touchmove", cancel);
      target.scrollIntoView({ behavior: smooth && !REDUCED ? "smooth" : "auto", block: "start" });
      return;
    }
    if (performance.now() - started < 20000) setTimeout(find, 150);
  };
  find();
}

// ---------- drawers ----------
let lastFocus = null;
function closeDrawer(silent) { const root = byId("drawer-root"); if (!root.innerHTML) return; root.innerHTML = ""; hideTip(); if (!silent && lastFocus && lastFocus.isConnected) lastFocus.focus(); }
function openDrawer(title, sub, body) {
  if (!byId("drawer-root").innerHTML) lastFocus = parentElement.activeElement;
  byId("drawer-root").innerHTML = `<div class="scrim" data-close></div><section class="drawer" role="dialog" aria-modal="true" aria-label="${esc(title)}"><header><div><div class="meta">${sub}</div><h2>${esc(title)}</h2></div><button class="btn" data-close>Đóng</button></header><div class="body">${body}</div></section>`;
  root.querySelector(".drawer [data-close]").focus();
}
if (NATIVE?.route === "hoi-dap") {
  listen(document, "click", event => {
    const link = event.target.closest?.('a[href^="#chat-reference-"]');
    const target = link && document.getElementById(link.hash.slice(1));
    if (!target || !target.closest(".st-key-chat-thread")) return;
    event.preventDefault();
    for (let node = target.parentElement; node; node = node.parentElement) {
      if (node instanceof HTMLDetailsElement) node.open = true;
    }
    target.scrollIntoView({block: "center"});
    target.focus({preventScroll: true});
  });
  listen(document, "keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented) return;
    const toggle = document.querySelector(".st-key-chat-options-open input:checked");
    if (toggle) {
      toggle.click();
      toggle.focus();
    }
  });
}
listen(root, "keydown", e => { if (e.key === "Escape") closeDrawer(); });


function openTopic(d, t) {
  const label = topicLabel(d, t), wi = state.week;
  const totals = WEEKS.map((_, i) => total(i, d)), counts = WEEKS.map((_, i) => inWeek(i, d).filter(s => s.tp.includes(t)).length);
  const shares = counts.map((n, i) => totals[i] ? 100 * n / totals[i] : 0), maxS = Math.max(1, ...shares);
  const now = inWeek(wi, d).filter(s => s.tp.includes(t)).sort((a, b) => b.sc - a.sc);
  const byC = Object.create(null); S.filter(s => s.d === d && s.tp.includes(t)).forEach(s => byC[s.c] = (byC[s.c] || 0) + 1);
  const cs = Object.entries(byC).sort((a, b) => b[1] - a[1]).slice(0, 6), cmax = Math.max(1, ...cs.map(c => c[1]));
  const key = d + "|" + t, on = state.follows.has(key);
  openDrawer(label, `${esc(DATA.scopes[d])} · chủ đề`, `
    <div class="controls"><button class="star" id="follow" aria-pressed="${on}">${on ? "Đang theo dõi" : "Theo dõi"}</button><button class="btn" id="t-list">Xem tin của scope</button><button class="btn" id="t-detail">Hồ sơ chủ đề</button><button class="btn" id="t-ask">Hỏi về chủ đề này</button></div>
    ${(() => { const st = topicStats(d, wi), r = st.topics.find(x => x.id === t) || { n: 0, now: 0, base: 0 }; const fs = keyFigures(now, 2); const lastS = now[0];
      return insight(`${label} chiếm ${fmt(r.now)}% tin ${DATA.scopes[d]} trong tuần ${wRange(WEEKS[wi])} (${r.n} trên ${st.lt} tin), so với ${fmt(r.base)}% bình quân các tuần trước. ${cs.length ? `Tin về chủ đề này đến chủ yếu từ ${cs.slice(0, 2).map(([c, k]) => `${c} (${k} tin trong 8 tuần)`).join(" và ")}.` : ""} ${lastS ? `Tin nổi bật tuần này: “${lastS.t}”.` : "Tuần này chưa có tin."} ${fs.length ? `Số liệu đáng chú ý: ${fs.map(f => `${ENT[f.eid]?.name || f.entity} ${factText(f)}`).join("; ")}.` : ""}${st.lt < MIN_WEEK ? ` Tuần này scope chỉ có ${st.lt} tin nên tỷ trọng chưa đủ tin cậy.` : ""}`, "Tình hình chủ đề"); })()}
    <div><h4>Tỷ trọng trong scope theo tuần</h4><div class="bars">${WEEKS.map((w, i) => `<div class="bar" data-tip="Tuần ${wRange(w)}: ${counts[i]}/${totals[i]} tin${totals[i] < MIN_WEEK ? " (mẫu nhỏ)" : ""}"><span>${wRange(w).slice(0, 5)}${i === wi ? " ●" : ""}${totals[i] < MIN_WEEK ? " · ít" : ""}</span><span class="track"><i style="width:${(100 * shares[i] / maxS).toFixed(1)}%;${totals[i] < MIN_WEEK ? "opacity:.4" : ""}"></i></span><span class="v">${fmt(shares[i])}%</span></div>`).join("")}</div></div>
    <div><h4>Quốc gia (cả 8 tuần, số tin)</h4><div class="bars">${cs.map(([c, n]) => `<div class="bar"><span>${esc(c)}</span><span class="track"><i style="width:${(100 * n / cmax).toFixed(1)}%"></i></span><span class="v">${n}</span></div>`).join("")}</div></div>
    <div><h4>Tin tuần ${wRange(WEEKS[wi])} (${now.length})</h4><div class="list">${now.slice(0, 8).map(s => `<button class="story" data-story="${esc(s.id)}|${s.w}"><span class="meta">${esc(s.c)} · ${esc(s.e)}${s.f ? ' <span class="pill warn">Tiêu điểm</span>' : ""}</span><h3>${esc(s.t)}</h3></button>`).join("") || '<div class="empty">Không có tin trong tuần này.</div>'}</div></div>`);
  byId("follow").addEventListener("click", e => {
    if (state.follows.has(key)) state.follows.delete(key); else state.follows.add(key);
    const b = e.currentTarget, x = state.follows.has(key);
    b.setAttribute("aria-pressed", x); b.textContent = x ? "Đang theo dõi" : "Theo dõi";
    openNative("follow-topic", {topic: key.replace("|", "/"), active: x});
  });
  byId("t-list").addEventListener("click", () => { Object.assign(state.list, LIST_RESET, { scope: [d], ...singleWeek(WEEKS[wi]) }); closeDrawer(true); go("tin-nguon"); });
  byId("t-detail").addEventListener("click", () => openNative("Chủ đề", {topic: key.replace("|", "/")}));
  byId("t-ask").addEventListener("click", () => { openNative("Hỏi đáp", {topic: key.replace("|", "/"), question: `Có gì mới về ${label}?`}); });
}
function openStory(id, w) {
  const s = S.find(x => x.id === id && x.w === w) || S.find(x => x.id === id); if (!s) return;
  const streams = (s.st || []).map(stream => {
    const label = esc(STREAM_NAME[stream] || stream);
    return canOperate ? `<button class="link" data-stream="${esc(stream)}">${label}</button>` : label;
  }).join(", ");
  openDrawer(s.t, `<span class="pill info">${esc(SCOPE_SHORT[s.d])}</span> ${esc(s.c)} · Tuần ${wRange(s.w)} · Đăng ${esc(s.p)}`, `
    <div class="meta"><span class="pill ${s.n >= 2 ? "ok" : "plain"}">${esc(s.e)} · ${s.n} nguồn độc lập</span>${s.f ? '<span class="pill warn">Tiêu điểm</span>' : ""}<span>Luồng:</span>${streams || "chưa ghi nhận"}</div>
    <p style="margin:0">${esc(s.s)}</p>
    ${s.fx.length ? `<div><h4>Số liệu trích từ tin</h4><div class="tablebox"><table class="data" style="min-width:0"><thead><tr><th>Loại</th><th>Thực thể</th><th>Giá trị</th><th>Thời điểm</th></tr></thead><tbody>${s.fx.map(f => `<tr><td>${KIND_SHORT[f[0]] || esc(f[0])}</td><td>${esc(f[1])}</td><td>${f[2] === MISSING ? '<span class="pill warn">Chưa có thông tin</span>' : esc(f[2])}${f[3] && f[3] !== MISSING ? " · " + esc(f[3]) : ""}</td><td>${f[4] === MISSING ? "–" : esc(f[4])}</td></tr>`).join("")}</tbody></table></div></div>` : ""}
    <div><h4>Chủ đề (bấm để mở)</h4><div class="chips">${s.tp.map(t => `<button class="chip" data-topic="${esc(s.d)}|${esc(t)}">${esc(topicLabel(s.d, t))}</button>`).join("") || '<span class="disclaimer">Chưa gắn chủ đề</span>'}</div></div>
    <div><h4>Nguồn</h4><div class="controls">${s.l.map((u, i) => `<a class="btn" href="${esc(u)}" target="_blank" rel="noopener">Mở nguồn ${i + 1} ↗</a>`).join("")}</div></div>
    <div class="controls"><button class="btn" id="s-ask">Hỏi chatbot về tin này</button></div>${NOTICE}`);
  byId("s-ask").addEventListener("click", () => { openNative("Hỏi đáp", {story: s.id, question: `Tin “${s.t}” nêu gì và có nguồn nào?`}); });
}

// One delegated click handler for elements that open drawers or other pages.
listen(root, "click", e => {
  const navigation = e.target.closest("a[data-route]");
  if (navigation) {
    e.preventDefault();
    go(navigation.dataset.route);
    return;
  }
  if (e.target.closest("a[href^='http']")) return;
  const jump = e.target.closest("[data-jump]");
  if (jump) { jumpTo(jump.dataset.jump); return; }
  const action = e.target.closest("[data-native]");
  if (action) {
    openNative(action.dataset.native, {week: action.dataset.reportWeek});
    return;
  }
  if (e.target.closest("[data-close]")) { closeDrawer(); return; }
  const tp = e.target.closest("[data-topic]"); if (tp) { const [d, t] = tp.dataset.topic.split("|"); openTopic(d, t); return; }
  const more = e.target.closest("[data-more]"); if (more) { more.closest(".rd-card").classList.add("open"); return; }
  const st = e.target.closest("[data-story]"); if (st) { const i = st.dataset.story.lastIndexOf("|"); openStory(st.dataset.story.slice(0, i), st.dataset.story.slice(i + 1)); return; }
  const en = e.target.closest("[data-entity]"); if (en) { openEntity(en.dataset.entity); return; }
  const ts = e.target.closest(".stat[data-tscope]"); if (ts) { state.scope = ts.dataset.tscope; store.set("scope", state.scope); go("xu-huong"); return; }
  const sm = e.target.closest("[data-stream]"); if (sm) { state.stream = [sm.dataset.stream]; closeDrawer(true); go("luong-loc"); return; }
  const mk = e.target.closest("[data-market]"); if (mk) { const [c, k] = mk.dataset.market.split("|"); Object.assign(state.market, { country: c, kind: k, q: "", useProfile: false }); closeDrawer(true); go("thi-truong"); return; }
  const g = e.target.closest("[data-go]"); if (g) {
    if (g.dataset.filter === "week") Object.assign(state.list, LIST_RESET, singleWeek(WEEKS[state.week]));
    if (g.dataset.filter === "multi") Object.assign(state.list, LIST_RESET, {...singleWeek(WEEKS[state.week]), multi: true});
    go(g.dataset.go); return;
  }
  const sc = e.target.closest("[data-scroll]"); if (sc) byId(sc.dataset.scroll).scrollIntoView({ behavior: "smooth", block: "start" });
});
listen(root, "keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches(".item[role=button]")) { e.preventDefault(); e.target.click(); } });

// ---------- visual layer: theme, reveal, count-up, spotlight ----------
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PAGE_NAMES = { "tong-quan": "Tổng quan", "cua-toi": "Tôi", "xu-huong": "Xu hướng", "thi-truong": "Thị trường", "tin-nguon": "Tin & nguồn", "hoi-dap": "Trợ lý", "bao-cao": "Báo cáo", "ho-so": "Hồ sơ", "luong-loc": "Luồng thông tin", "quan-tri": "Vận hành hệ thống" };
// Streamlit reads its theme choice from this key when the page loads; both sides use one choice.
const ST_THEME_KEY = `stActiveTheme-${location.pathname}-v2`;
const ST_THEME_NAME = { light: "Light", dark: "Dark", auto: "System" };
function streamlitTheme() {
  try {
    const name = JSON.parse(localStorage.getItem(ST_THEME_KEY));
    return name === "Light" ? "light" : name === "Dark" ? "dark" : "auto";
  } catch (e) { return "auto"; }
}
function streamlitIsDark() {
  const app = document.querySelector(".stApp");
  const rgb = app && getComputedStyle(app).backgroundColor.match(/\d+/g);
  if (!rgb) return matchMedia("(prefers-color-scheme: dark)").matches;
  const [r, g, b] = rgb.map(Number);
  return 0.299 * r + 0.587 * g + 0.114 * b < 128;
}
function applyTheme(mode, chosen = false) {
  if (mode === "auto") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", mode);
  root.querySelectorAll("[data-theme-set]").forEach(b => b.setAttribute("aria-pressed", b.dataset.themeSet === mode));
  store.set("theme", mode);
  if (!chosen) return;
  try { localStorage.setItem(ST_THEME_KEY, JSON.stringify(ST_THEME_NAME[mode])); } catch (e) { return; }
  // Streamlit widgets only change theme on load, so reload once when their colors differ.
  const dark = mode === "dark" || mode === "auto" && matchMedia("(prefers-color-scheme: dark)").matches;
  if (dark !== streamlitIsDark()) location.reload();
}
root.querySelectorAll("[data-theme-set]").forEach(b =>
  listen(b, "click", () => applyTheme(b.dataset.themeSet, true)));
applyTheme(streamlitTheme());

// Count a number up from zero, keeping the vi-VN format and any sign or suffix around it.
function countUp(el) {
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walker.nextNode()) if (/\d/.test(walker.currentNode.nodeValue)) nodes.push(walker.currentNode);
  for (const node of nodes) {
    const src = node.nodeValue, m = src.match(/\d[\d.]*(?:,\d+)?/); if (!m) continue;
    const dec = (m[0].split(",")[1] || "").length, target = parseFloat(m[0].replace(/\./g, "").replace(",", "."));
    if (!isFinite(target) || target === 0) continue;
    const t0 = performance.now(), dur = 900 + Math.min(600, target * 2);
    const step = now => {
      const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      node.nodeValue = src.slice(0, m.index) + fmt(target * e, dec) + src.slice(m.index + m[0].length);
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
}
const COUNT_SEL = ".mega, .s-value, .kpi .value, .sh-head h2 .num, .countup";
const SPOT_SEL = ".panel, .stat, .lead-card, .rd-card, .fig-card, .story, .kpi, .reading, .stats-hero";
const io = "IntersectionObserver" in window ? new IntersectionObserver(entries => {
  for (const en of entries) if (en.isIntersecting) {
    en.target.classList.add("in"); io.unobserve(en.target);
    en.target.querySelectorAll(COUNT_SEL).forEach(countUp);
    if (en.target.matches(COUNT_SEL)) countUp(en.target);
  }
}, { rootMargin: "0px 0px -8% 0px", threshold: .08 }) : null;
let fxKey = "";
function afterRender(r) {
  byId("crumb-page").textContent = (NATIVE && NATIVE.route === r && NATIVE.title) || PAGE_NAMES[r] || "";
  byId("crumb-week").textContent = `· Tuần ${wRange(WEEKS[state.week])} · ${fmt(total(state.week))} tin`;
  const view = byId("view");
  view.querySelectorAll(SPOT_SEL).forEach(el => el.classList.add("fx-spot"));
  view.querySelectorAll("table.heat").forEach(t => t.querySelectorAll("td").forEach((td, i) => td.style.setProperty("--d", `${(i % 48) * 14}ms`)));
  // Motion only when the page or week changes, not on every filter keystroke.
  const key = r + "|" + state.week; if (key === fxKey || REDUCED || !io) { fxKey = key; return; }
  fxKey = key;
  [...view.children].forEach((el, i) => { el.classList.add("rv"); el.style.setProperty("--rd", `${Math.min(i, 4) * 70}ms`); io.observe(el); });
}
byId("side-week").textContent = `Kỳ ${wRange(WEEKS[WEEKS.length - 1])}`;
byId("side-count").textContent = `${fmt(total(WEEKS.length - 1))} tin mới · ${fmt(S.length)} tin trong 8 tuần`;
listen(root, "pointermove", e => {
  const el = e.target.closest && e.target.closest(".fx-spot"); if (!el) return;
  const b = el.getBoundingClientRect(); el.style.setProperty("--mx", `${e.clientX - b.left}px`); el.style.setProperty("--my", `${e.clientY - b.top}px`);
}, { passive: true });

// ---------- sidebar collapse (remembered in this browser) ----------
function setSide(collapsed) {
  const shell = root.querySelector(".shell"), btn = byId("side-toggle");
  shell.classList.toggle("collapsed", collapsed);
  btn.setAttribute("aria-expanded", String(!collapsed));
  const label = collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên";
  btn.setAttribute("aria-label", label); btn.querySelector(".nl").textContent = collapsed ? "Mở rộng" : "Thu gọn"; if (collapsed) btn.dataset.tip = label; else delete btn.dataset.tip;
  // Names show as tooltips only while the rail hides them.
  root.querySelectorAll(".nav").forEach(a => { if (collapsed) a.dataset.tip = a.getAttribute("aria-label"); else delete a.dataset.tip; });
  store.set("side", collapsed ? "collapsed" : "open");
}
listen(byId("side-toggle"), "click", () => { hideTip(); setSide(!root.querySelector(".shell").classList.contains("collapsed")); });
setSide(store.get("side", "open") === "collapsed");

// Streamlit updates browser history for server navigation. Add the hash to that entry.
const navigated = data.go && session.get("go") !== data.go;
if (NATIVE) setHash(NATIVE.route, false);
else if (navigated && Object.hasOwn(PAGES, data.route)) setHash(data.route, false);
if (data.go) session.set("go", data.go);
// Streamlit content sits right of the sidebar, so it needs the sidebar's live width.
const aside = root.querySelector("aside");
const sideWidth = () => docEl.style.setProperty("--aw-side", aside.getBoundingClientRect().width + "px");
const sideObserver = new ResizeObserver(sideWidth);
sideObserver.observe(aside);
sideWidth();
if (navigated) showRoute(); else render();
host.setAttribute("data-aw-ready", "");
if (NATIVE && NATIVE.section) jumpTo(NATIVE.section, false);
// A bookmarked page with Streamlit content is requested once the page is mounted.
const opened = location.hash.slice(1);
if (!NATIVE && Object.hasOwn(NATIVE_ROUTES, opened)) {
  setTimeout(() => { if (!events.signal.aborted) go(opened, false); }, 0);
}
const cleanup = () => {
  if (workspaceCleanups.get(parentElement) !== cleanup) return;
  workspaceCleanups.delete(parentElement);
  host.removeAttribute("data-aw-ready");
  sideObserver.disconnect();
  clearPending();
  events.abort();
  io?.disconnect();
  observers.splice(0).forEach(observer => observer.disconnect());
};
workspaceCleanups.set(parentElement, cleanup);
return cleanup;
}
