"use strict";
// Raazdar owner panel. Signing in swaps the admin key (plus a 6-digit code when two-step sign-in is on)
// for a session token that lives only in this tab and expires after 30 idle minutes.
const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
let SESSION = sessionStorage.getItem("rzsess") || "";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const sum = (o) => Object.values(o || {}).reduce((a, b) => a + b, 0);
const nf = (n) => Number(n || 0).toLocaleString("en-IN");
const dur = (s) => s >= 86400 ? Math.floor(s / 86400) + "d " + Math.floor((s % 86400) / 3600) + "h" : s >= 3600 ? Math.floor(s / 3600) + "h " + Math.floor((s % 3600) / 60) + "m" : Math.max(1, Math.floor(s / 60)) + "m";

async function api(op, body = {}, extra = {}) {
  const r = await fetch("/api/admin/" + op, { method: "POST", headers: { "Content-Type": "application/json", ...(SESSION ? { "X-Admin-Session": SESSION } : {}), ...extra }, body: JSON.stringify(body) });
  if ((r.headers.get("content-type") || "").includes("json")) {
    const j = await r.json().catch(() => ({}));
    if (!r.ok) { const e = new Error(j.error || "Error " + r.status); e.status = r.status; throw e; }
    return j;
  }
  if (!r.ok) { const e = new Error("Error " + r.status); e.status = r.status; throw e; }
  return r.blob();
}
function toast(msg, kind = "") { const t = document.createElement("div"); t.className = "toast " + kind; t.textContent = msg; $("#toasts").appendChild(t); setTimeout(() => t.remove(), 4200); }
function confirmBox(title, body, yes = "Confirm") {
  return new Promise((res) => {
    $("#cf-t").textContent = title; $("#cf-b").textContent = body; $("#cf-yes").textContent = yes; $("#confirm").classList.remove("hidden");
    const done = (v) => { $("#confirm").classList.add("hidden"); $("#cf-yes").onclick = $("#cf-no").onclick = null; res(v); };
    $("#cf-yes").onclick = () => done(true); $("#cf-no").onclick = () => done(false);
  });
}
function download(blob, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
const handle = (e) => { if (e.status === 401 || e.status === 429) { signOut(); $("#lerr").textContent = e.status === 429 ? e.message : "Session ended. Sign in again."; } else toast(e.message, "bad"); };

// ---------- sign in / out ----------
async function signIn(ev) {
  if (ev) ev.preventDefault();
  $("#lerr").textContent = ""; $("#go").disabled = true;
  try {
    const key = $("#key").value.trim(), otp = $("#otp").value.trim();
    if (!key) throw new Error("Paste your admin key");
    const j = await api("login", {}, { "X-Admin-Key": key, ...(otp ? { "X-Admin-OTP": otp } : {}) });
    SESSION = j.session; sessionStorage.setItem("rzsess", SESSION); $("#key").value = ""; $("#otp").value = "";
    await enter();
  } catch (e) {
    if (e.message === "otp") { $("#otp-wrap").classList.remove("hidden"); $("#otp").focus(); $("#lerr").textContent = "Enter the 6-digit code from your authenticator app."; }
    else $("#lerr").textContent = e.message;
  } finally { $("#go").disabled = false; }
}
async function enter() {
  if (!(await refresh())) return;
  $("#login").classList.add("hidden"); $("#shell").classList.remove("hidden");
  loadHistory(); loadActivity();
}
async function signOut() {
  if (SESSION) api("logout").catch(() => {});
  SESSION = ""; sessionStorage.removeItem("rzsess");
  $("#shell").classList.add("hidden"); $("#login").classList.remove("hidden"); $("#otp-wrap").classList.add("hidden");
}
$("#login-form").onsubmit = signIn;
$("#out").onclick = signOut;

// ---------- navigation ----------
const VIEWS = { overview: ["Overview", "Live server health. Refreshes every 15 seconds."], codes: ["Codes & plans", "Make, check and cancel voucher codes."], safety: ["Safety & notices", "Lawful requests, abuse removals and the in-app notice."], activity: ["Activity & logs", "Audit trail and CERT-In security logs."], settings: ["Security & server", "Two-step sign-in, admin key and backups."] };
function show(v) {
  $$("#nav a").forEach((a) => a.classList.toggle("on", a.dataset.v === v));
  $$(".view").forEach((s) => s.classList.toggle("hidden", s.dataset.view !== v));
  $("#vtitle").textContent = VIEWS[v][0]; $("#vsub").textContent = VIEWS[v][1];
  if (v === "activity") loadActivity();
  history.replaceState(null, "", "#" + v);
}
$$("#nav a").forEach((a) => (a.onclick = () => show(a.dataset.v)));

// ---------- overview ----------
const IC = {
  users: '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14a6 6 0 0 1 3.5 6"/></svg>',
  live: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M5.6 5.6a9 9 0 0 0 0 12.8M18.4 5.6a9 9 0 0 1 0 12.8M8.5 8.5a5 5 0 0 0 0 7M15.5 8.5a5 5 0 0 1 0 7"/></svg>',
  mail: '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
  chip: '<svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>',
};
let HIST = [];
function spark(key) {
  const pts = HIST.map((p) => +p[key] || 0); if (pts.length < 2) return '<svg class="spark"></svg>';
  const max = Math.max(...pts, 1), min = Math.min(...pts, 0), w = 200, h = 38, k = (w - 2) / (pts.length - 1);
  const xy = pts.map((v, i) => [1 + i * k, h - 3 - ((v - min) / (max - min || 1)) * (h - 8)]);
  const line = xy.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><defs><linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2c27a" stop-opacity=".28"/><stop offset="1" stop-color="#e2c27a" stop-opacity="0"/></linearGradient></defs><path class="a" d="${line} L${w - 1} ${h} L1 ${h} Z"/><path class="l" d="${line}"/></svg>`;
}
function kpi(icon, label, val, sub, key, pct) {
  return `<div class="kpi"><div class="lbl">${IC[icon]}${esc(label)}</div><div class="val">${esc(val)}</div><div class="sub">${esc(sub)}</div>${pct !== undefined ? `<div class="bar${pct > 85 ? " bad" : pct > 70 ? " warn" : ""}"><b data-w="${Math.min(100, pct)}"></b></div>` : spark(key)}</div>`;
}
const mini = (label, val, cls = "") => `<div class="mini"><span>${esc(label)}</span><b class="${cls}">${esc(val)}</b></div>`;
let LAST = null;
async function refresh() {
  try {
    const s = await api("stats"); LAST = s;
    const ramPct = Math.round((1 - s.freeMB / s.ramTotalMB) * 100), diskPct = s.disk ? Math.round((1 - s.disk.freeGB / s.disk.totalGB) * 100) : 0;
    const warn = [];
    if (s.tight) warn.push("Memory is low: new sign-ups and big files are being refused until it frees up");
    if (s.disk && s.disk.freeGB < 2) warn.push("Disk almost full (" + s.disk.freeGB + " GB free)");
    if (!s.calls) warn.push("Calls relay is off: voice and video calls won't connect");
    if (!s.twoStep) warn.push("Two-step sign-in is off for this panel (Security & server)");
    if (s.sockets > s.caps.sockets * 0.8) warn.push("Connections near the limit");
    $("#health").className = "banner" + (warn.length ? " warn" : "");
    $("#health").innerHTML = warn.length ? `<svg viewBox="0 0 24 24"><path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/></svg><div>${warn.length} thing${warn.length > 1 ? "s" : ""} to look at<small>${warn.map(esc).join(" · ")}</small></div>`
      : `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/></svg><div>All systems normal<small>${esc(s.version)} · up ${dur(s.uptime)} · ${s.online} online</small></div>`;
    $("#kpis").innerHTML = kpi("users", "Registered IDs", nf(s.users), `of ${nf(s.caps.users)} capacity`, "users") + kpi("live", "Online now", nf(s.online), `${s.sockets} connections`, "online")
      + kpi("mail", "Messages waiting", s.queueMB + " MB", `${s.files} files · ${s.filesMB} MB`, "queueMB") + kpi("chip", "Memory used", ramPct + "%", `${s.freeMB} MB free of ${nf(s.ramTotalMB)} MB`, null, ramPct);
    $$(".bar b[data-w]").forEach((b) => (b.style.width = b.dataset.w + "%")); // set by script: the panel's CSP allows no inline styles
    $("#minis").innerHTML = mini("Plus online", s.onlinePlus) + mini("Work online", s.onlineWork) + mini("Linked devices", s.linked ?? 0) + mini("Calls relay", s.calls ? "On" : "Off", s.calls ? "ok" : "bad")
      + mini("Online payments", s.payments ? "Razorpay on" : "Not connected", s.payments ? "ok" : "off") + mini("CPU load", s.load) + mini("Disk", s.disk ? `${s.disk.freeGB} GB free` : "n/a", diskPct > 90 ? "bad" : "") + mini("Removed IDs", s.banned ?? 0);
    const plans = new Set([...Object.keys(s.issued || {}), ...Object.keys(s.redeemed || {}), ...Object.keys(s.paid || {})]);
    $("#plans").innerHTML = plans.size ? `<table class="tbl"><thead><tr><th>Plan</th><th>Codes made</th><th>Paid online</th><th>Redeemed</th></tr></thead><tbody>${[...plans].sort().map((p) => `<tr><td>${esc(p.replace("-", " · ").replace(/(\d+)m$/, (x, n) => n + (n === "1" ? " month" : " months")).replace("plus", "Plus").replace("work", "Work"))}</td><td>${nf((s.issued || {})[p])}</td><td>${nf((s.paid || {})[p])}</td><td>${nf((s.redeemed || {})[p])}</td></tr>`).join("")}</tbody></table><p class="tiny muted">${nf(s.used)} codes used or cancelled in total.</p>` : `<p class="muted">No codes made or redeemed yet.</p>`;
    $("#ver").textContent = s.version + " · Node " + (s.node || "");
    $("#live").className = "pill ok"; $("#live").innerHTML = "<i></i>Live · " + new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    if (document.activeElement !== $("#notice")) { $("#notice").value = s.notice || ""; previewNotice(); }
    settings(s);
    return true;
  } catch (e) { if (e.status === 401 || e.status === 429) { signOut(); $("#lerr").textContent = e.status === 429 ? e.message : ""; } else { $("#live").className = "pill bad"; $("#live").innerHTML = "<i></i>Offline"; } return false; }
}
async function loadHistory() { try { HIST = (await api("history")).points || []; if (LAST) refresh(); } catch {} }
setInterval(() => { if (SESSION && !document.hidden) refresh(); }, 15000);
setInterval(() => { if (SESSION) loadHistory(); }, 5 * 60e3);

// ---------- codes ----------
let TIER = "plus", last = null;
$$("#tierseg button").forEach((b) => (b.onclick = () => { TIER = b.dataset.t; $$("#tierseg button").forEach((x) => x.classList.toggle("on", x === b)); $("#seatsl").classList.toggle("hidden", TIER !== "work"); }));
$("#make").onclick = async () => {
  try {
    last = await api("vouchers", { tier: TIER, months: +$("#months").value, seats: +$("#seats").value, count: +$("#count").value });
    $("#codelist").innerHTML = last.codes.map(esc).join("<br>"); $("#codes").classList.remove("hidden");
    toast(`${last.codes.length} code${last.codes.length > 1 ? "s" : ""} made. Save them now: they're shown only once`, "ok"); refresh();
  } catch (e) { handle(e); }
};
$("#copy").onclick = async () => { try { await navigator.clipboard.writeText(last.codes.join("\n")); toast("Copied", "ok"); } catch { toast("Select the codes and copy them", "bad"); } };
$("#csv").onclick = () => {
  if (!last) return;
  const rows = ["code,plan,months,seats,made"].concat(last.codes.map((c) => `${c},${last.tier},${last.months},${last.seats || ""},${new Date().toISOString().slice(0, 10)}`));
  download(new Blob([rows.join("\n")], { type: "text/csv" }), `raazdar-${last.tier}-${last.months}m-${Date.now()}.csv`);
};
$("#check").onclick = async () => {
  try {
    const r = await api("check", { code: $("#ccode").value.trim() });
    $("#cres").innerHTML = !r.valid ? `<div class="result bad">Not a valid Raazdar code</div>`
      : `<div class="result ${r.used ? "bad" : "ok"}"><b>${r.used ? "Already used or cancelled" : "Valid, not used yet"}</b><div class="kv"><b>Plan</b><span>${esc(r.tier)}${r.blind ? " (blind, paid online)" : ""}</span><b>Length</b><span>${r.months} months</span>${r.tier === "work" ? `<b>Seats</b><span>${r.seats}</span>` : ""}${r.serial ? `<b>Serial</b><span>#${esc(r.serial)}</span>` : ""}</div></div>`;
  } catch (e) { handle(e); }
};
$("#cancel").onclick = async () => {
  if (!(await confirmBox("Cancel this code?", "It can never be used after this. Use it for refunds or leaked codes.", "Cancel code"))) return;
  try { await api("cancel", { code: $("#ccode").value.trim() }); $("#cres").innerHTML = `<div class="result ok">Cancelled</div>`; toast("Code cancelled", "ok"); refresh(); } catch (e) { handle(e); }
};

// ---------- safety ----------
const idv = () => $("#banid").value.trim().toUpperCase();
$("#lookup").onclick = async () => {
  try {
    const j = await api("lookup", { id: idv() });
    const row = (k, v) => `<b>${esc(k)}</b><span>${v}</span>`;
    $("#lookupout").innerHTML = `<div class="result"><div class="kv">${row("ID", esc(j.id))}${row("Registered", j.registered ? "Yes" : "No")}${row("Removed", j.removed ? "Yes" : "No")}${row("Online now", j.online ? "Yes" : "No")}${row("Consent", j.consent ? esc(j.consent.version + " · " + j.consent.at) : "none recorded")}${row("Waiting messages", nf(j.waitingMessages) + " (encrypted, unreadable)")}${row("Linked devices", nf(j.linkedDevices))}${row("Notifications", j.notifications ? "On" : "Off")}${row("Public keys", j.keys ? "<code>" + esc(j.keys.sign.slice(0, 24)) + "…</code>" : "none")}${row("Checked at", esc(j.checkedAt))}</div><p class="tiny muted">This is everything that exists on the server for this ID. Messages, contacts and names don't exist here.</p><button class="btn ghost sm" id="lkcopy">Copy as text</button></div>`;
    $("#lkcopy").onclick = () => navigator.clipboard.writeText(JSON.stringify(j, null, 2)).then(() => toast("Copied", "ok"));
  } catch (e) { handle(e); }
};
for (const op of ["ban", "unban"]) $("#" + op).onclick = async () => {
  const id = idv();
  if (op === "ban" && !(await confirmBox("Remove " + id + "?", "The ID is deleted from the server and can't sign up again. Do this only after saving the report and filing it with the police.", "Remove ID"))) return;
  try { await api(op, { id }); toast((op === "ban" ? "Removed " : "Allowed again: ") + id, "ok"); refresh(); } catch (e) { handle(e); }
};
function previewNotice() { const t = $("#notice").value.trim(); $("#nbar").textContent = t || "No notice is showing."; $("#nbar").classList.toggle("empty", !t); }
$("#notice").oninput = previewNotice;
$("#savenotice").onclick = async () => { try { await api("notice", { text: $("#notice").value }); toast($("#notice").value.trim() ? "Notice is live in every app" : "Notice removed", "ok"); } catch (e) { handle(e); } };
$("#clearnotice").onclick = async () => { $("#notice").value = ""; previewNotice(); $("#savenotice").onclick(); };

// ---------- activity ----------
async function loadActivity() {
  try {
    const { lines } = await api("activity");
    $("#feed").innerHTML = lines.length ? lines.map((l) => {
      const t = new Date(l.slice(0, 24)), msg = l.slice(25).replace(/^owner panel: /, "");
      const bad = /wrong|locked/i.test(msg), ok = /signed in/i.test(msg);
      return `<li class="${bad ? "bad" : ok ? "ok" : ""}"><time>${isNaN(t) ? "" : t.toLocaleString([], { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}</time><span>${esc(msg.charAt(0).toUpperCase() + msg.slice(1))}</span></li>`;
    }).join("") : `<li><span class="muted">No activity yet.</span></li>`;
  } catch (e) { if (e.status === 401) handle(e); }
}
$("#actrefresh").onclick = loadActivity;
$("#seclogs").onclick = async () => {
  $("#seclogmsg").textContent = "Preparing…";
  try { download(await api("seclogs"), "raazdar-security-logs-" + new Date().toISOString().slice(0, 10) + ".txt"); $("#seclogmsg").textContent = "Downloaded. Keep it with last month's copies."; loadActivity(); }
  catch (e) { $("#seclogmsg").textContent = ""; handle(e); }
};

// ---------- settings ----------
function settings(s) {
  $("#tspill").className = "pill " + (s.twoStep ? "ok" : "warn"); $("#tspill").textContent = s.twoStep ? "On" : "Off";
  $("#ts-on").classList.toggle("hidden", !s.twoStep); $("#ts-off").classList.toggle("hidden", s.twoStep || !$("#ts-setup").classList.contains("hidden"));
  const kv = (k, v) => `<b>${esc(k)}</b><span>${esc(v)}</span>`;
  $("#srvinfo").innerHTML = kv("Version", s.version) + kv("Up for", dur(s.uptime)) + kv("Node.js", s.node || "") + kv("Storage", s.persistent ? "Disk (survives restarts)" : "Memory only (wiped on restart)")
    + kv("Memory", `${s.ramMB} MB used by Raazdar · ${s.freeMB} MB free`) + kv("Disk", s.disk ? `${s.disk.freeGB} GB free of ${s.disk.totalGB} GB` : "n/a")
    + kv("Limits", `${nf(s.caps.users)} IDs · ${nf(s.caps.sockets)} connections · ${s.caps.queueMB} MB messages · ${s.caps.filesMB} MB files`);
}
let tsSecret = "";
$("#tsstart").onclick = async () => {
  try {
    const j = await api("totp_setup"); tsSecret = j.secret;
    $("#tsqr").innerHTML = self.QR ? self.QR(j.uri, "#111") : ""; $("#tssecret").textContent = j.secret.replace(/(.{4})/g, "$1 ").trim();
    $("#ts-off").classList.add("hidden"); $("#ts-setup").classList.remove("hidden"); $("#tscode").focus();
  } catch (e) { handle(e); }
};
$("#tsenable").onclick = async () => {
  try { await api("totp_enable", { secret: tsSecret, code: $("#tscode").value.trim() }); tsSecret = ""; $("#ts-setup").classList.add("hidden"); $("#tscode").value = ""; toast("Two-step sign-in is on. You'll need the app's code next time", "ok"); refresh(); }
  catch (e) { handle(e); }
};
$("#tsdisable").onclick = async () => {
  if (!(await confirmBox("Turn off two-step sign-in?", "Anyone with the admin key alone could then open this panel.", "Turn off"))) return;
  try { await api("totp_disable", { code: $("#tsoffcode").value.trim() }); $("#tsoffcode").value = ""; toast("Two-step sign-in is off", "ok"); refresh(); } catch (e) { handle(e); }
};
$("#rotate").onclick = async () => {
  if (!(await confirmBox("Change the admin key?", "You'll get a new key once. Every other open panel is signed out, and the old key stops working at once.", "Change key"))) return;
  try { const j = await api("rotatekey"); $("#newkeyval").textContent = j.key; $("#newkey").classList.remove("hidden"); toast("New admin key made. Save it now", "ok"); loadActivity(); } catch (e) { handle(e); }
};
$("#copykey").onclick = () => navigator.clipboard.writeText($("#newkeyval").textContent).then(() => toast("Key copied", "ok"));
$("#backup").onclick = async () => { try { download(await api("backup"), "raazdar-server-backup-" + new Date().toISOString().slice(0, 10) + ".json"); toast("Backup downloaded. Keep it private", "ok"); } catch (e) { handle(e); } };

// ---------- start ----------
if (SESSION) enter().then(() => { const v = location.hash.slice(1); if (VIEWS[v]) show(v); });
