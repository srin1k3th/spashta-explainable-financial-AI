"use strict";

const accountsByRole = { applicant: "customer", banker: "banker", monitor: "monitor", auditor: "auditor" };

let demoInfoRequest;
function demoInfo() {
  demoInfoRequest ??= fetch("/lan/demo").then(res => res.ok ? res.json() : { public: false }).catch(() => ({ public: false }));
  return demoInfoRequest;
}

function signInForm(roleName, onDone, host) {
  const body = el("div", undefined, "stack");
  host.replaceChildren(body);
  const start = () => {
    const account = el("input");
    Object.assign(account, { name: "account", type: "text", value: accountsByRole[roleName], required: true,
      autocomplete: "username", maxLength: 64 });
    const password = el("input");
    Object.assign(password, { name: "password", type: "password", required: true, autocomplete: "current-password" });
    const passwordOnly = ["banker", "monitor"].includes(roleName);
    const send = el("button", t(passwordOnly ? "Sign in" : "Continue"));
    const login = wrap("form", "stack", wrap("label", "", t(roleName === "applicant" ? "Email or customer ID" : "Staff ID"), account),
      wrap("label", "", t("Password"), password), send);
    body.replaceChildren(el("p", t("Sign in with your demo account."), "muted"), login);
    demoInfo().then(info => {
      if (!info.public || !login.isConnected) return;
      if (!password.value) password.value = info.password;
      body.insertBefore(wrap("div", "demo-sms", el("p", t("Public demo"), "muted"),
        el("p", t("Staff ID") + " / " + t("Email or customer ID") + ": " + accountsByRole[roleName]),
        el("p", t("Password") + ": " + info.password)), login);
    });
    login.onsubmit = event => {
      event.preventDefault();
      perform(async () => {
        const challenge = await api(roleName + "/login", { account: account.value, password: password.value });
        password.value = "";
        if (challenge) showCode(challenge);
        else await onDone();
      }, send);
    };
  };
  const showCode = challenge => {
    const field = el("input");
    Object.assign(field, { name: "otp", inputMode: "numeric", pattern: "[0-9]{6}", required: true, maxLength: 6,
      autocomplete: "one-time-code" });
    const send = el("button", t("Verify and sign in"));
    const resend = button(t("Send a new code"), async () => {
      challenge = await api(roleName + "/login/resend", { challenge_id: challenge.challenge_id });
      showCode(challenge);
    }, true);
    resend.disabled = true;
    const timer = setTimeout(() => { resend.disabled = false; }, 15000);
    const verify = wrap("form", "stack", wrap("label", "", t("One-time code"), field), send);
    body.replaceChildren(wrap("div", "demo-sms", el("p", t("Simulated text message"), "muted"),
      el("strong", challenge.demo_code, "mono"), el("p", t("The six-digit code expires in three minutes."), "muted")),
    verify, wrap("div", "actions", resend, button(t("Back to sign in"), () => { clearTimeout(timer); start(); }, true)));
    verify.onsubmit = event => {
      event.preventDefault();
      perform(async () => {
        await api(roleName + "/login/verify", { challenge_id: challenge.challenge_id, code: field.value });
        clearTimeout(timer);
        await onDone();
      }, send);
    };
    field.focus();
  };
  start();
}
