// Router, top bar, landing page and the stage view. Hash routes:
//   #/                      landing
//   #/c                     sign-in, then own home   #/c/:aid               C1 home (own record only)
//   #/c/:aid/apply          online loan application
//   #/c/:aid/loan           C2 decision
//   #/c/:aid/act?tab=       C4 what can I do         #/c/:aid/draft         C5 correction draft
//   #/c/:aid/offers         C6 offers                #/c/:aid/payment       C7 held payment
//   #/b  #/b/work[/:aid|new]  #/b/tickets[/:tid]  #/b/apps  #/b/record  #/b/report  #/b/models  #/b/audit
//   #/b/fraud  #/b/security (auditor)          Both apps need sign-in (js/auth.js); roles come from the server.
//   #/stage[/:aid]          customer app and bank console side by side, live
//   #/monitor               three-PC demo audience screen (bank sign-in, e.g. MON-401); /applicant, /banker
//                           and /monitor on the server redirect each PC to its screen
// Append ?embed=1 to hide the top bar (used inside the stage view's frames).
import { state, t, loadCopy, setLang, icon, esc, api, whoami, signOut, ago, live, onLive } from "./core.js";
import { monitor } from "./monitor.js";
import { login } from "./auth.js";
import * as C from "./customer.js";
import * as B from "./bank.js";

const app = document.getElementById("app");
let cleanup = null;

function parse() {
  const raw = location.hash.slice(1) || "/";
  const [path, qs] = raw.split("?");
  const params = Object.fromEntries(new URLSearchParams(qs || ""));
  return { parts: path.split("/").filter(Boolean), params };
}

const liveDot = () => live.status === "live" ? `<span style="color:var(--primary)">●</span> Live`
  : live.status === "polling" ? `<span style="color:var(--warn)">●</span> Polling` : live.status === "off" ? "" : `<span style="color:var(--warn)">●</span> Reconnecting…`;
onLive((m) => { if (m.kind === "status") { const d = document.getElementById("livedot"); if (d) d.innerHTML = liveDot(); } });

function topbar(area) {
  if (state.embed) return "";
  const me = area === "b" ? state.me.bank : area === "monitor" ? state.me.monitor : area === "c" ? state.me.customer : null;
  return `<header class="top"><div class="in">
    <a class="brand" href="#/"><span class="disc">S</span><span class="name">${esc(t("app.name"))}</span></a>
    <nav>
      <a href="#/c" class="${area === "c" ? "on" : ""}">${icon("user")} <span class="lbl">${esc(t("nav.customer"))}</span></a>
      <a href="#/b" class="${area === "b" ? "on" : ""}">${icon("bank")} <span class="lbl">${esc(t("nav.bank"))}</span></a>
      <a href="#/stage" class="${area === "stage" ? "on" : ""}">${icon("split")} <span class="lbl">${esc(t("nav.stage"))}</span></a>
      <a href="#/monitor" class="${area === "monitor" ? "on" : ""}">${icon("eye")} <span class="lbl">Monitor</span></a>
    </nav>
    <span class="grow"></span>
    ${me ? `<span class="small" id="livedot" title="Live connection to the bank">${liveDot()}</span>` : ""}
    ${me ? `<span class="who small"><span class="t">${esc(me.name)}</span>${me.last_sign_in ? ` · ${esc(t("auth.last", { when: ago(me.last_sign_in) }))}` : ""}</span>
      <button class="btn sm ghost" id="signout">${esc(t("auth.signout"))}</button>` : ""}
    <span class="chip warn">${esc(t("chip.synthetic"))}</span>
    <div class="seg" role="group" aria-label="Language"><button data-tl="en" class="${state.lang === "en" ? "on" : ""}">EN</button><button data-tl="ta" class="${state.lang === "ta" ? "on" : ""}">தமிழ்</button></div>
    <div class="seg" role="group" aria-label="${esc(t("a11y.title"))}">
      <button data-a11y="lg" class="${document.body.classList.contains("lg") ? "on" : ""}" title="${esc(t("a11y.large"))}">A+</button>
      <button data-a11y="hc" class="${document.body.classList.contains("hc") ? "on" : ""}" title="${esc(t("a11y.contrast"))}">◐</button>
    </div>
  </div></header>`;
}

let signedOutNote = "";
window.addEventListener("sp-signed-out", () => { signedOutNote = t("auth.signedout"); route(); });

async function gate(view, app) {
  if (state.me[app] || await whoami(app)) return state.me[app];
  const note = signedOutNote; signedOutNote = "";
  await login(view, { app, note, onDone: () => route() });
  return null;
}

async function route() {
  if (cleanup) { try { cleanup(); } catch { /* ignore */ } cleanup = null; }
  const { parts, params } = parse();
  const area = parts[0] || "";
  const appName = area === "b" ? "bank" : area === "monitor" ? "monitor" : area === "c" ? "customer" : null;
  if (appName && !state.me[appName]) await whoami(appName);
  document.body.classList.toggle("embed", state.embed);
  app.innerHTML = topbar(area) + `<div id="view"></div>`;
  const view = document.getElementById("view");
  rebindTop();
  let r;
  if (area === "c") {
    const me = await gate(view, "customer");
    if (!me) return;
    const aid = parts[1];
    if (!aid || aid !== me.user_id) { location.replace(`#/c/${me.user_id}${parts[2] ? "/" + parts.slice(2).join("/") : ""}`); return; }
    if (!parts[2]) r = C.home(view, { aid });
    else if (parts[2] === "apply") r = C.apply(view, { aid });
    else if (parts[2] === "programs") r = C.programs(view, { aid });
    else if (parts[2] === "loan") r = C.loan(view, { aid });
    else if (parts[2] === "act") r = C.act(view, { aid, tab: params.tab });
    else if (parts[2] === "draft") r = C.draft(view, { aid });
    else if (parts[2] === "offers") r = C.offers(view, { aid });
    else if (parts[2] === "payment") r = C.payment(view, { aid });
  } else if (area === "b") {
    const me = await gate(view, "bank");
    if (!me) return;
    state.role = me.role;
    const s = parts[1] || "";
    if (s === "") r = B.overview(view);
    else if (s === "work") r = B.workbench(view, { aid: parts[2] });
    else if (s === "tickets") r = B.tickets(view, { tid: parts[2] });
    else if (s === "record") r = B.record(view);
    else if (s === "report") r = B.report(view);
    else if (s === "models") r = B.models(view);
    else if (s === "audit") r = B.audit(view);
    else if (s === "fraud") r = B.fraud(view);
    else if (s === "apps") r = B.applications(view);
    else if (s === "consults") r = B.consults(view, { cid: parts[2] });
    else if (s === "risk") r = B.risk(view, { aid: parts[2] });
    else if (s === "programs") r = B.programsFor(view, { aid: parts[2] });
    else if (s === "security") r = B.security(view);
  } else if (area === "monitor") {
    const me = await gate(view, "monitor");
    if (!me) return;
    r = monitor(view);
  } else if (area === "stage") {
    r = stage(view);
  } else {
    landing(view);
  }
  const res = await r;
  if (typeof res === "function") cleanup = res;
}

function rebindTop() {
  app.querySelectorAll("[data-tl]").forEach((b) => b.addEventListener("click", () => { setLang(b.dataset.tl); route(); }));
  app.querySelectorAll("[data-a11y]").forEach((b) => b.addEventListener("click", () => {
    document.body.classList.toggle(b.dataset.a11y);
    localStorage.setItem("sp.a11y", [...document.body.classList].filter((c) => c === "lg" || c === "hc").join(" "));
    route();
  }));
  const so = app.querySelector("#signout");
  if (so) so.addEventListener("click", async () => {
    const which = location.hash.startsWith("#/monitor") ? "monitor" : location.hash.startsWith("#/b") ? "bank" : "customer";
    await signOut(which);
    const target = { monitor: "#/monitor", bank: "#/b", customer: "#/c" }[which];
    if (location.hash === target) route(); else location.hash = target;
  });
}

function landing(view) {
  view.innerHTML = `<div class="landing">
    <div class="hero"><h1>${esc(t("app.name"))}</h1><p class="muted" style="font-size:1.15em">${esc(t("app.tagline"))}</p></div>
    <div class="doors">
      <a class="door" href="#/c"><div class="card"><span class="disc">${icon("user")}</span><h2 style="margin-top:.7rem">${esc(t("landing.customer.title"))}</h2><p class="muted">${esc(t("landing.customer.body"))}</p></div></a>
      <a class="door" href="#/b"><div class="card"><span class="disc">${icon("bank")}</span><h2 style="margin-top:.7rem">${esc(t("landing.bank.title"))}</h2><p class="muted">${esc(t("landing.bank.body"))}</p></div></a>
      <a class="door" href="#/stage"><div class="card"><span class="disc">${icon("split")}</span><h2 style="margin-top:.7rem">${esc(t("landing.stage.title"))}</h2><p class="muted">${esc(t("landing.stage.body"))}</p></div></a>
    </div>
    <div class="card" style="margin-top:1.2rem"><h3>${esc(t("landing.how"))}</h3><p>${esc(t("landing.how.body"))}</p>
      <p class="small muted">${esc(t("picker.body"))}</p></div>
  </div>`;
}

async function stage(view) {
  view.innerHTML = `<div class="stage">
    <div class="pane"><h3>${icon("user")} ${esc(t("nav.customer"))}</h3>
      <iframe title="Customer app" src="/?embed=1#/c"></iframe></div>
    <div class="pane bank"><h3>${icon("bank")} ${esc(t("nav.bank"))}</h3>
      <iframe title="Bank console" src="/?embed=1#/b/tickets"></iframe></div>
  </div>`;
}

(async () => {
  const saved = (localStorage.getItem("sp.a11y") || "").split(" ").filter(Boolean);
  saved.forEach((c) => document.body.classList.add(c));
  document.documentElement.lang = state.lang;
  await loadCopy();
  window.addEventListener("hashchange", route);
  window.addEventListener("sp-lang", () => { if (!state.embed) route(); });
  route();
})();
