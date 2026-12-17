// Sign-in for the customer app and the bank console: ID + password, then a one-time code.
// In demo mode the code arrives as a simulated text message on screen (no SMS is sent).
import { state, t, api, esc, icon, whoami } from "./core.js";

export async function login(el, { app, note, onDone }) {
  const bank = app !== "customer";  // bank console and monitor use the card layout
  const mon = app === "monitor";
  let step = "password", challenge = null, userId = "", password = "", err = "", demo = null;
  try { demo = await api("/api/auth/demo", undefined, "GET", app); } catch { /* demo helper off */ }

  const render = () => {
    const sms = challenge && challenge.demo_code ? `<div class="sms" role="status">
        <div class="small muted">${esc(t("auth.sms.label"))}</div>
        <div>${esc(t("auth.sms.body", { code: challenge.demo_code }))}</div>
      </div>` : "";
    const form = step === "password" ? `
      <form id="lf" class="stack" autocomplete="off">
        <label>${esc(t(bank ? "auth.staff_id" : "auth.customer_id"))}<input name="user" required maxlength="40" value="${esc(userId)}" autocapitalize="characters" spellcheck="false"></label>
        <label>${esc(t("auth.password"))}<input name="pw" type="password" required maxlength="200" autocomplete="current-password"></label>
        <button class="btn block">${icon("lock")} ${esc(t("auth.continue"))}</button>
      </form>` : `
      <p>${esc(t("auth.code.sent", { to: challenge.sent_to }))}</p>
      ${sms}
      <form id="cf" class="stack" autocomplete="off">
        <label>${esc(t("auth.code"))}<input name="code" required inputmode="numeric" pattern="[0-9]{6}" maxlength="6" autocomplete="one-time-code"></label>
        <button class="btn block">${icon("check")} ${esc(t("auth.signin"))}</button>
        <button type="button" class="btn ghost block" id="resend">${esc(t("auth.code.resend"))}</button>
      </form>`;
    const helper = demo ? `<details class="card soft small"><summary>${esc(t("auth.demo.title"))}</summary>
        <p class="muted">${esc(t("auth.demo.body"))} <b class="mono">${esc(demo.password)}</b></p>
        <div class="stack">${(mon ? demo.monitors : bank ? demo.staff : demo.customers).map((u) => `<button type="button" class="action" data-fill="${esc(u.user_id)}">
          <span class="disc">${esc(u.name[0])}</span><span class="grow"><span class="t">${esc(u.name)}</span><br><span class="s mono">${esc(u.user_id)}${u.role ? " · " + esc(u.role) : ""}</span></span></button>`).join("")}</div>
      </details>` : "";
    const inner = `
      ${note ? `<div class="note">${esc(note)}</div>` : ""}
      ${err ? `<div class="note-red" role="alert">${esc(err)}</div>` : ""}
      ${form}
      <div class="note small">${icon("shield")} ${esc(t("auth.warn"))}</div>
      ${step === "password" ? helper : ""}`;
    el.innerHTML = bank
      ? `<div class="loginwrap"><div class="card login"><h1>${icon(mon ? "eye" : "bank")} ${esc(mon ? "Monitor screen" : t("auth.bank.title"))}</h1>
          <p class="muted">${esc(mon ? "The audience screen for the live demo. Read-only; it has its own sign-in." : t("auth.bank.sub"))}</p>${inner}</div></div>`
      : `<div class="phone-wrap"><div class="phone"><div class="ph-head"><span class="disc sm">S</span><h1 class="grow">${esc(t("auth.customer.title"))}</h1></div>
         <div class="ph-body"><p class="muted">${esc(t("auth.customer.sub"))}</p>${inner}</div></div></div>`;
    bind();
  };

  const bind = () => {
    el.querySelectorAll("[data-fill]").forEach((b) => b.addEventListener("click", () => {
      userId = b.dataset.fill;
      const i = el.querySelector("input[name=user]");
      if (i) i.value = userId;
      const pw = el.querySelector("input[name=pw]");
      if (pw) pw.focus();
    }));
    const lf = el.querySelector("#lf");
    if (lf) {
      lf.querySelector(userId ? "input[name=pw]" : "input[name=user]").focus();
      lf.addEventListener("submit", async (e) => {
        e.preventDefault();
        const f = new FormData(lf);
        userId = String(f.get("user")).trim().toUpperCase();
        password = String(f.get("pw"));
        await sendCode();
      });
    }
    const cf = el.querySelector("#cf");
    if (cf) {
      cf.querySelector("input").focus();
      cf.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await api("/api/auth/code", { app, challenge_id: challenge.challenge_id, code: String(new FormData(cf).get("code")).trim() }, "POST", app);
          password = "";
          await whoami(app);
          onDone(state.me[app]);
        } catch (x) { err = x.message; if (x.status === 410 || x.status === 429) { step = "password"; challenge = null; } render(); }
      });
      el.querySelector("#resend").addEventListener("click", sendCode);
    }
  };

  const sendCode = async () => {
    try {
      challenge = await api("/api/auth/login", { app, user_id: userId, password }, "POST", app);
      step = "code"; err = "";
    } catch (x) { err = x.message; step = "password"; }
    render();
  };

  render();
}
