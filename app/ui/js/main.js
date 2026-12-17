// Router, top bar, landing page and the stage view. Hash routes:
//   #/                      landing
//   #/c?filter=&q=          customer picker          #/c/:aid               C1 home
//   #/c/:aid/loan           C2 decision
//   #/c/:aid/act?tab=       C4 what can I do         #/c/:aid/draft         C5 correction draft
//   #/c/:aid/offers         C6 offers                #/c/:aid/payment       C7 held payment
//   #/b  #/b/work[/:aid|new]  #/b/tickets[/:tid]  #/b/record  #/b/report  #/b/models  #/b/audit  #/b/fraud
//   #/stage[/:aid]          customer app and bank console side by side, live
// Append ?embed=1 to hide the top bar (used inside the stage view's frames).
import { state, t, loadCopy, setLang, icon, esc, api } from "./core.js";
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

function topbar(area) {
  if (state.embed) return "";
  return `<header class="top"><div class="in">
    <a class="brand" href="#/"><span class="disc">S</span><span class="name">${esc(t("app.name"))}</span></a>
    <nav>
      <a href="#/c" class="${area === "c" ? "on" : ""}">${icon("user")} <span class="lbl">${esc(t("nav.customer"))}</span></a>
      <a href="#/b" class="${area === "b" ? "on" : ""}">${icon("bank")} <span class="lbl">${esc(t("nav.bank"))}</span></a>
      <a href="#/stage" class="${area === "stage" ? "on" : ""}">${icon("split")} <span class="lbl">${esc(t("nav.stage"))}</span></a>
    </nav>
    <span class="grow"></span>
    <span class="chip warn">${esc(t("chip.synthetic"))}</span>
    <div class="seg" role="group" aria-label="Language"><button data-tl="en" class="${state.lang === "en" ? "on" : ""}">EN</button><button data-tl="ta" class="${state.lang === "ta" ? "on" : ""}">தமிழ்</button></div>
    <div class="seg" role="group" aria-label="${esc(t("a11y.title"))}">
      <button data-a11y="lg" class="${document.body.classList.contains("lg") ? "on" : ""}" title="${esc(t("a11y.large"))}">A+</button>
      <button data-a11y="hc" class="${document.body.classList.contains("hc") ? "on" : ""}" title="${esc(t("a11y.contrast"))}">◐</button>
    </div>
  </div></header>`;
}

async function route() {
  if (cleanup) { try { cleanup(); } catch { /* ignore */ } cleanup = null; }
  const { parts, params } = parse();
  const area = parts[0] || "";
  document.body.classList.toggle("embed", state.embed);
  app.innerHTML = topbar(area) + `<div id="view"></div>`;
  const view = document.getElementById("view");
  app.querySelectorAll("[data-tl]").forEach((b) => b.addEventListener("click", () => { setLang(b.dataset.tl); route(); }));
  app.querySelectorAll("[data-a11y]").forEach((b) => b.addEventListener("click", () => {
    document.body.classList.toggle(b.dataset.a11y);
    localStorage.setItem("sp.a11y", [...document.body.classList].filter((c) => c === "lg" || c === "hc").join(" "));
    route();
  }));
  let r;
  if (area === "c") {
    const aid = parts[1];
    if (!aid) r = C.picker(view, params);
    else if (!parts[2]) r = C.home(view, { aid });
    else if (parts[2] === "loan") r = C.loan(view, { aid });
    else if (parts[2] === "act") r = C.act(view, { aid, tab: params.tab });
    else if (parts[2] === "draft") r = C.draft(view, { aid });
    else if (parts[2] === "offers") r = C.offers(view, { aid });
    else if (parts[2] === "payment") r = C.payment(view, { aid });
  } else if (area === "b") {
    const s = parts[1] || "";
    if (s === "") r = B.overview(view);
    else if (s === "work") r = B.workbench(view, { aid: parts[2] });
    else if (s === "tickets") r = B.tickets(view, { tid: parts[2] });
    else if (s === "record") r = B.record(view);
    else if (s === "report") r = B.report(view);
    else if (s === "models") r = B.models(view);
    else if (s === "audit") r = B.audit(view);
    else if (s === "fraud") r = B.fraud(view);
  } else if (area === "stage") {
    r = stage(view, parts[1]);
  } else {
    landing(view);
  }
  const res = await r;
  if (typeof res === "function") cleanup = res;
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

async function stage(view, aid) {
  if (!aid) {
    try {
      const d = await api("/api/applicants?filter=denied_flagged&limit=1");
      aid = d.items[0]?.applicant_id;
    } catch { /* ignore */ }
  }
  view.innerHTML = `<div class="stage">
    <div class="pane"><h3>${icon("user")} ${esc(t("nav.customer"))} · <span class="mono">${esc(aid || "")}</span>
      <a class="small" href="#/c?filter=denied_flagged" style="margin-left:auto">change</a></h3>
      <iframe title="Customer app" src="/?embed=1#/c/${aid}/loan"></iframe></div>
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
