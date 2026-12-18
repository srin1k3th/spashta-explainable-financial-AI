"use strict";

fetch("/lan/demo").then(res => res.ok ? res.json() : null).then(info => {
  if (!info || !info.public) return;
  const box = document.getElementById("demo-password");
  box.textContent = "Demo password for all three screens: " + info.password
    + ". The customer app then shows a one-time code on screen.";
  box.hidden = false;
}).catch(() => {});
