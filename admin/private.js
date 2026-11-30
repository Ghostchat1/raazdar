"use strict";
// Private & continuity: invite-only server, Guardian status, a backup person for alerts, and the handover pack.

let PV = null, INVITES = [];
const ivLink = (code) => location.origin + "/app#join=" + code;
const fmtD = (t) => (t ? new Date(t).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "2-digit" }) : "–");
const IVST = { open: "Open", used: "Used", expired: "Expired", revoked: "Cancelled" };

async function loadPrivate() {
  try {
    PV = await api("private");
    $("#pvpill").textContent = PV.on ? "On" : "Off"; $("#pvpill").className = "pill " + (PV.on ? "ok" : "");
    $("#pvon").textContent = PV.on ? "Save name" : "Turn on invite-only"; $("#pvoff").classList.toggle("hidden", !PV.on);
    if (document.activeElement !== $("#pvname")) $("#pvname").value = PV.name || "";
    $("#faCount").textContent = (PV.admins || []).length + " admin" + ((PV.admins || []).length === 1 ? "" : "s");
    $("#faList").innerHTML = (PV.admins || []).map((x) => `<div class="row famrow"><code>${esc(x)}</code><button class="btn ghost sm" data-farm="${esc(x)}">Remove</button></div>`).join("") || `<p class="muted tiny">No family admins yet. Add the family head's ID (they find it in the app: You → My ID).</p>`;
    $$("#faList [data-farm]").forEach((b) => (b.onclick = async () => { if (!(await confirmBox("Remove this family admin?", "They stay a member, but can no longer manage the family from the app.", "Remove"))) return; try { await api("private", { admins: PV.admins.filter((x) => x !== b.dataset.farm) }); loadPrivate(); } catch (e) { handle(e); } }));
    const open = PV.invites.filter((i) => i.status === "open").length, used = PV.invites.filter((i) => i.status === "used").length;
    $("#pvstats").textContent = `${nf(PV.members)} IDs on this server${PV.staff ? " (" + nf(PV.staff) + " staff)" : ""} · ${open} invite${open === 1 ? "" : "s"} waiting · ${used} used`;
    $("#ivtable").innerHTML = PV.invites.map((i) => `<tr><td class="sens">${esc(i.label || "–")}</td><td>${i.role === "staff" ? "Staff" : "Member"}</td><td>${fmtD(i.t)}</td><td>${fmtD(i.exp)}</td><td><span class="st ${i.status}">${IVST[i.status]}${i.status === "used" ? " " + fmtD(i.used) : ""}</span></td><td>${i.status === "open" ? `<button class="btn ghost sm" data-rv="${esc(i.h)}">Cancel</button>` : ""}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">No invites yet.</td></tr>`;
    $$("#ivtable [data-rv]").forEach((b) => (b.onclick = async () => {
      if (!(await confirmBox("Cancel this invite?", "The link will stop working. Anyone who already joined stays.", "Cancel invite"))) return;
      try { await api("invite_revoke", { h: b.dataset.rv }); toast("Invite cancelled", "ok"); loadPrivate(); } catch (e) { handle(e); }
    }));
  } catch (e) { handle(e); }
  loadGuardian(); loadBackup();
}
self.loadPrivate = loadPrivate;

$("#pvon").onclick = async () => {
  const name = $("#pvname").value.trim();
  if (!PV || !PV.on) { if (!(await confirmBox("Make this server invite-only?", "From now on, new people can join only with an invite you make here. Everyone already on the server keeps working.", "Turn on"))) return; }
  try { await api("private", { on: true, name }); toast(PV && PV.on ? "Saved" : "Invite-only is on. Make invites below", "ok"); loadPrivate(); } catch (e) { handle(e); }
};
$("#pvoff").onclick = async () => {
  if (!(await confirmBox("Turn off invite-only?", "Anyone who finds this server could then create an ID on it.", "Turn off"))) return;
  try { await api("private", { on: false }); toast("Invite-only is off", "ok"); loadPrivate(); } catch (e) { handle(e); }
};
$("#ivmake").onclick = async () => {
  try {
    if (PV && !PV.on) toast("Tip: turn on invite-only above, or anyone can still join without an invite", "bad");
    if (+$("#ivdays").value > 90) { $("#ivdays").value = 90; toast("Invites can last at most 90 days. Set to 90", "bad"); }
    const j = await api("invite_make", { label: $("#ivlabel").value, days: +$("#ivdays").value || 7, count: +$("#ivcount").value || 1, role: $("#ivrole").value });
    INVITES = j.codes;
    $("#ivlist").innerHTML = j.codes.map((c, i) => `<div class="ivitem"><div class="qrbox" id="ivq${i}">${self.QR ? self.QR(ivLink(c), "#111") : ""}</div><div><b>${esc(($("#ivlabel").value || "Invite") + (j.codes.length > 1 ? " " + (i + 1) : ""))}</b><code>${esc(ivLink(c))}</code><span class="tiny muted">Code: ${esc(c)} · valid ${j.days} days</span></div></div>`).join("");
    $("#ivout").classList.remove("hidden"); secret($("#ivlist"), "invites"); remask($("#ivlist"));
    $("#ivlabel").value = ""; toast(j.codes.length + " invite" + (j.codes.length > 1 ? "s" : "") + " made", "ok"); loadPrivate();
  } catch (e) { handle(e); }
};
$("#ivcopy").onclick = () => navigator.clipboard.writeText(INVITES.map((c) => "Join our private Raazdar: " + ivLink(c)).join("\n")).then(() => toast("Copied", "ok"));

// Guardian
async function loadGuardian() {
  try {
    const g = await api("guardian");
    if (!g.installed) { $("#gdpill").textContent = "Starts after the next update"; $("#gdpill").className = "pill warn"; $("#gdbody").innerHTML = `<b>Status</b><span>Run <code>ghostchat-update</code> on the server once; the Guardian then runs every 5 minutes by itself.</span>`; $("#gdhist").innerHTML = ""; return; }
    const age = Date.now() - g.t, late = age > 15 * 60e3;
    $("#gdpill").textContent = late ? "Not reporting" : g.ok ? "All good" : "Needs attention"; $("#gdpill").className = "pill " + (late || !g.ok ? "bad" : "ok");
    const label = { app: "Raazdar", caddy: "Website (Caddy)", coturn: "Calls (TURN)", tor: "Tor", disk: "Disk used", memory: "Memory", certificate: "HTTPS certificate", "security-updates": "Security updates", "restart-needed": "Restart needed", backups: "Daily backups kept", "private-server": "Private server", standby: "Standby server" };
    $("#gdbody").innerHTML = `<b>Last check</b><span>${new Date(g.t).toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}${late ? " (late: is the server on?)" : ""}</span>`
      + (g.checks || []).map((c) => { const [k, v] = c.split(/:(.*)/); return `<b>${esc(label[k] || k)}</b><span>${esc(v === "ok" ? "✓ running" : v === "on" ? "✓ on" : v === "restarted" ? "✓ restarted by the Guardian" : v === "down" ? "✗ down" : v)}</span>`; }).join("")
      + (g.problems && g.problems.length ? `<b>Problems</b><span class="neg">${g.problems.map(esc).join("; ")}</span>` : "");
    $("#gdhist").innerHTML = (g.history || []).slice(0, 8).map((h) => `<li><span class="tiny muted">${new Date(h.t).toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}</span> ${esc(h.a)}</li>`).join("") || `<li class="muted tiny">No repairs needed so far.</li>`;
  } catch (e) { handle(e); }
}

// Backup person
async function loadBackup() {
  try {
    const a = await api("alerts");
    $("#bkpill").textContent = !a.on ? "Alerts off" : a.backup ? "On" : "Off"; $("#bkpill").className = "pill " + (a.backup ? "ok" : "");
    $("#bkon").disabled = !a.on; $("#bk-off").classList.toggle("hidden", !!a.backup); $("#bk-on").classList.toggle("hidden", !a.backup);
    if (a.backup) { $("#bkurl").textContent = a.backup; $("#bkqr").innerHTML = self.QR ? self.QR(a.backup, "#111") : ""; secret($("#bkurl"), "address"); secret($("#bkqr"), "QR"); }
  } catch (e) { handle(e); }
}
$("#bkon").onclick = async () => { try { await api("alerts", { action: "backup_on" }); toast("Backup person added. Send them the address privately", "ok"); loadBackup(); } catch (e) { handle(e); } };
$("#bkoff").onclick = async () => { if (!(await confirmBox("Remove the backup person?", "They'll stop getting alerts at once.", "Remove"))) return; try { await api("alerts", { action: "backup_off" }); loadBackup(); } catch (e) { handle(e); } };
$("#bkcopy").onclick = () => navigator.clipboard.writeText($("#bkurl").textContent).then(() => toast("Copied", "ok"));

// Handover pack
const HO_FIELDS = ["hoit", "hosup", "hoesc", "hohost"];
try { const s = JSON.parse(localStorage.getItem("rz-handover") || "{}"); HO_FIELDS.forEach((f) => ($("#" + f).value = s[f] || "")); } catch {}
HO_FIELDS.forEach((f) => ($("#" + f).oninput = () => { try { localStorage.setItem("rz-handover", JSON.stringify(Object.fromEntries(HO_FIELDS.map((x) => [x, $("#" + x).value.trim()])))); } catch {} }));

async function handoverHtml() {
  let st = {}, g = {}; try { st = await api("stats"); } catch {} try { g = await api("guardian"); } catch {}
  const v = (id) => esc($("#" + id).value.trim()) || "<i>(not filled in)</i>", host = esc(location.host), today = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
  const sec = (h, body) => `<h4>${h}</h4>${body}`;
  return `<div class="lh"><div class="lh-l"><img src="/icon.svg" alt=""><div><div class="wm">Raazdar</div><div class="lt-tag">Handover pack · ${host}</div></div></div><div class="lh-r"><b>Private Raazdar server</b><br>${host}<br>Prepared ${today}<br>Version ${esc(st.version || "")}</div></div>
  <div class="conf">KEEP WITH THE SERVER PASSWORDS · NO SECRETS IN THIS DOCUMENT</div>
  <p class="subj">What to do if the person who set up this server is unavailable</p>
  <p>This server runs Raazdar, a private end-to-end encrypted messenger, for ${PV && PV.name ? esc(PV.name) : "your organisation"}. <b>Nothing needs to be done day to day.</b> Messages are encrypted on each phone; this server only passes on sealed envelopes it cannot open, so it holds no chats, contacts, phone numbers or names.</p>
  ${sec("Who to call", `<table><tr><th>Your IT contact</th><td>${v("hoit")}</td></tr><tr><th>Raazdar support</th><td>${v("hosup")}</td></tr><tr><th>Server passwords (sealed)</th><td>${v("hoesc")}</td></tr><tr><th>Hosting company / account</th><td>${v("hohost")}</td></tr></table>`)}
  ${sec("It looks after itself", `<p>The <b>Guardian</b> checks the server every 5 minutes. It restarts Raazdar, the website and the call service if they stop, clears space if the disk fills up, renews the HTTPS certificate, keeps security updates switched on and keeps 14 daily copies of the business file. When it can't fix something, it sends an alert to the owner's phone${"" /* backup person */} and to the backup person, if one is set.</p><table><tr><th>Guardian status when printed</th><td>${g.installed ? (g.ok ? "All good" : "Needs attention: " + esc((g.problems || []).join("; "))) : "Not installed yet (run ghostchat-update once)"}</td></tr><tr><th>Invite-only</th><td>${PV && PV.on ? "On: new people need an invite from the owner panel" : "Off"}</td></tr><tr><th>IDs on this server</th><td>${nf(st.users)}</td></tr></table>`)}
  ${sec("Everyday tasks", `<ol><li><b>Add a person:</b> owner panel (https://${host}/admin) → Private &amp; continuity → Invite someone. Send them the link privately.</li><li><b>Someone lost their phone:</b> they set a panic option in the app; otherwise, owner panel → Safety &amp; notices → look up their ID → Remove ID, then invite them again.</li><li><b>Install a Raazdar update:</b> log in to the server and type <code>ghostchat-update</code>. It takes about a minute; messages waiting for delivery are kept.</li><li><b>Check health:</b> owner panel → Private &amp; continuity → Guardian.</li></ol>`)}
  ${sec("If something is wrong", `<table><tr><th>App says it can't reach the server</th><td>Check the hosting company's dashboard: is the server switched on? Restart it there. The Guardian starts everything again within 5 minutes.</td></tr><tr><th>Server was lost or deleted</th><td>Create a new server (Ubuntu), run the Raazdar install from github.com/raazdarapp/raazdar, copy the latest backup file from <code>/var/lib/raazdar/backups/</code> (or your downloaded server backup) to <code>/var/lib/raazdar/plans.json</code>, and point the domain to the new server. People keep their IDs and chats, which live on their phones.</td></tr><tr><th>Moving to another company</th><td>Same as above. Nothing about users needs to be moved: their keys and chats are on their phones.</td></tr><tr><th>Owner-panel key lost</th><td>On the server: <code>cat /var/lib/raazdar/admin.key</code></td></tr></table>`)}
  ${sec("Nobody is locked in", `<ul><li>The full source code is public at github.com/raazdarapp/raazdar under its licence, so any competent engineer can maintain this server.</li><li>The family owns the server, the domain and all passwords. Keep them in a sealed envelope with your lawyer and change them whenever someone with access leaves.</li><li>Raazdar's developer cannot read your messages, and neither can anyone who takes over this server.</li></ul>`)}
  <div class="foot"><span>Raazdar handover pack · ${host}</span><span>No passwords or keys are written in this document</span></div>`;
}
$("#hoprint").onclick = async () => { const inv = $("#invoice"); inv.className = "invoice letter"; inv.innerHTML = await handoverHtml(); setTimeout(() => window.print(), 250); };
$("#hodl").onclick = async () => {
  await lrLogo(); const html = (await handoverHtml()).replace(/src="\/icon\.svg"/g, `src="${LR.logo}"`);
  download(new Blob([`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Raazdar handover pack · ${esc(location.host)}</title><style>${await lrStyles()}</style></head><body><div class="letter">${html}</div></body></html>`], { type: "text/html" }), "Raazdar-handover-" + location.host + ".html");
  toast("Downloaded. Print it and keep a copy with the family and one with your lawyer", "ok");
};

$("#faAdd").onclick = async () => {
  const v = $("#faId").value.toUpperCase().replace(/[^A-Z0-9]/g, ""), id = v.length === 16 ? v.match(/.{4}/g).join("-") : "";
  if (!id) return toast("That doesn't look like a Raazdar ID", "bad");
  try { await api("private", { admins: [...new Set([...(PV.admins || []), id])] }); $("#faId").value = ""; toast("Family admin added. They'll see You → Family in the app", "ok"); loadPrivate(); } catch (e) { handle(e); }
};
