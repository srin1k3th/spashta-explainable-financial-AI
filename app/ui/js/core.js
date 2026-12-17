// Shared helpers: API client, EN/TA copy, icons, formatting, tiny DOM helpers. No framework, no build step.

export const state = {
  lang: localStorage.getItem("sp.lang") || "en",
  role: localStorage.getItem("sp.role") || "officer",
  embed: new URLSearchParams(location.search).has("embed") || location.hash.includes("embed=1"),
  copy: { en: {}, ta: {} },
  me: { customer: null, bank: null }, // signed-in session per app (from /api/auth/me)
};

// Which app this page is: the bank console under #/b, otherwise the customer app.
export const currentApp = () => (location.hash.startsWith("#/b") ? "bank" : "customer");

// ---------------------------------------------------------------- copy (EN / TA)
export async function loadCopy() {
  for (const f of ["common", "loans", "apply"]) {
    const j = await (await fetch(`/copy/${f}.json`)).json();
    Object.assign(state.copy.en, j.en);
    Object.assign(state.copy.ta, j.ta);
  }
}
export function t(key, vars = {}) {
  let s = state.copy[state.lang][key] ?? state.copy.en[key] ?? key;
  for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, v);
  return s;
}
export function setLang(l) {
  state.lang = l;
  localStorage.setItem("sp.lang", l);
  document.documentElement.lang = l;
}

// ---------------------------------------------------------------- API
export async function api(path, body, method, app) {
  const headers = { "X-Spashta-App": app || currentApp() };
  const opt = body !== undefined ? { method: method || "POST", headers: { ...headers, "Content-Type": "application/json" }, body: JSON.stringify(body) } : { method: method || "GET", headers };
  const r = await fetch(path, opt);
  if (r.status === 401 && !path.startsWith("/api/auth/")) {
    state.me[app || currentApp()] = null;
    window.dispatchEvent(new CustomEvent("sp-signed-out", { detail: app || currentApp() }));
  }
  let data = null;
  try { data = await r.json(); } catch { /* non-JSON */ }
  if (!r.ok) {
    const err = new Error((data && data.detail) || r.statusText);
    err.status = r.status;
    throw err;
  }
  return data;
}

// ---------------------------------------------------------------- formatting
export const inr = (n) => n == null ? "–" : "₹" + Math.round(n).toLocaleString("en-IN");
export const pct = (x, d = 0) => x == null ? "–" : (x * 100).toFixed(d) + "%";
export const num = (x, d = 2) => x == null ? "–" : Number(x).toFixed(d);
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const ago = (ts) => {
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 60) return Math.round(s) + "s ago";
  if (s < 3600) return Math.round(s / 60) + " min ago";
  return Math.round(s / 3600) + " h ago";
};
export function valueLabel(v) { return t("values." + v) === "values." + v ? v : t("values." + v); }
export function reasonText(r) { return t("reason." + r.feature, { v: valueLabel(r.value_label) }); }

// ---------------------------------------------------------------- icons (lucide, ISC licence)
const P = {
  chevron: '<path d="m9 18 6-6-6-6"/>',
  back: '<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  bank: '<line x1="3" x2="21" y1="22" y2="22"/><line x1="6" x2="6" y1="18" y2="11"/><line x1="10" x2="10" y1="18" y2="11"/><line x1="14" x2="14" y1="18" y2="11"/><line x1="18" x2="18" y1="18" y2="11"/><polygon points="12 2 20 7 4 7"/>',
  user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  layers: '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
  scale: '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
  list: '<path d="M8 6h13"/><path d="M8 12h13"/><path d="M8 18h13"/><path d="M3 6h.01"/><path d="M3 12h.01"/><path d="M3 18h.01"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  tag: '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r="1"/>',
  card: '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/>',
  home: '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
  eye: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  chart: '<line x1="12" x2="12" y1="20" y2="10"/><line x1="18" x2="18" y1="20" y2="4"/><line x1="6" x2="6" y1="20" y2="16"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
  wallet: '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
  split: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M12 3v18"/>',
  lock: '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
};
export const icon = (name, cls = "ico") =>
  `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[name] || ""}</svg>`;

// ---------------------------------------------------------------- DOM
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
export function on(root, sel, ev, fn) {
  root.addEventListener(ev, (e) => {
    const el = e.target.closest(sel);
    if (el && root.contains(el)) fn(e, el);
  });
}
export function toast(msg) {
  const d = document.createElement("div");
  d.className = "toast";
  d.textContent = msg;
  document.body.appendChild(d);
  setTimeout(() => d.remove(), 2600);
}
export const loading = (msg) => `<div class="loading"><span class="spin"></span>${esc(msg || t("common.loading"))}</div>`;
export const errorBox = (e) => `<div class="note-red"><b>${esc(t("common.error"))}</b><div class="small muted">${esc(e && e.message)}</div></div>`;

// Poll /api/events and call fn for each new event (used by stage view, queues, status timelines).
let evSeq = null;
const evSubs = new Set();
export function onEvents(fn) { evSubs.add(fn); return () => evSubs.delete(fn); }
async function pollEvents() {
  if (!state.me[currentApp()]) { setTimeout(pollEvents, 1500); return; }
  try {
    if (evSeq === null) {
      const all = await api("/api/events?since=0");
      evSeq = all.length ? all[all.length - 1].seq : 0;
      // fast-forward: fetch until caught up
      let more = all.length === 100;
      while (more) { const n = await api(`/api/events?since=${evSeq}`); if (n.length) evSeq = n[n.length - 1].seq; more = n.length === 100; }
    } else {
      const evs = await api(`/api/events?since=${evSeq}`);
      for (const e of evs) { evSeq = e.seq; evSubs.forEach((f) => { try { f(e); } catch (err) { console.error(err); } }); }
    }
  } catch { /* server restarting */ }
  setTimeout(pollEvents, 1500);
}
pollEvents();

// ---------------------------------------------------------------- session and idle sign-out
export async function whoami(app) {
  try { state.me[app] = await api("/api/auth/me", undefined, "GET", app); }
  catch { state.me[app] = null; }
  return state.me[app];
}
export async function signOut(app) {
  try { await api("/api/auth/logout", {}, "POST", app); } catch { /* already out */ }
  state.me[app] = null;
}
// Client-side idle timer mirrors the server's: warn one minute before, then sign out.
let lastActive = Date.now();
["click", "keydown", "touchstart"].forEach((ev) => document.addEventListener(ev, () => { lastActive = Date.now(); }, { passive: true }));
setInterval(async () => {
  const app = currentApp();
  const me = state.me[app];
  if (!me) return;
  const idle = (Date.now() - lastActive) / 1000;
  let bar = document.getElementById("idlebar");
  if (idle > me.idle_seconds) {
    if (bar) bar.remove();
    await signOut(app);
    window.dispatchEvent(new CustomEvent("sp-signed-out", { detail: app, reason: "idle" }));
  } else if (idle > me.idle_seconds - 60) {
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "idlebar";
      bar.className = "idlebar";
      bar.innerHTML = `<span>${esc(t("auth.idle.warn"))}</span> <button class="btn sm">${esc(t("auth.idle.stay"))}</button>`;
      bar.querySelector("button").onclick = async () => { lastActive = Date.now(); await whoami(app); bar.remove(); };
      document.body.appendChild(bar);
    }
  } else if (bar) bar.remove();
}, 5000);
