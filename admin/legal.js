"use strict";
// Replies to police and government agencies, on Raazdar letterhead.
// The letter is written here in the browser. The server keeps only a numbered register entry
// (reference, date, agency, law, outcome) and never the Raazdar IDs named in the request.

const LR = { cfg: {}, data: [], ref: "", made: null, list: [] };
const OUTCOME = { ack: "Acknowledged", disclose: "Records provided", nodata: "No record", clarify: "Returned for details", preserve: "Preserved", takedown: "ID removed", decline: "Not held" };
const ID_RE = /^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/;
const fmtDate = (d) => new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Kolkata" });
const fmtTime = (d) => new Date(d).toLocaleString("en-IN", { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata" }) + " IST";
const lrv = (id) => ($("#" + id).value || "").trim();

fetch("/site/config.json").then((r) => r.json()).then((c) => (LR.cfg = c)).catch(() => {});
const SIGN_FIELDS = ["lr-sname", "lr-sdesig", "lr-udyam", "lr-phone"];
try { const s = JSON.parse(localStorage.getItem("rz-lr-sign") || "{}"); SIGN_FIELDS.forEach((f) => ($("#" + f).value = s[f] || "")); } catch {}
SIGN_FIELDS.forEach((f) => ($("#" + f).oninput = () => { try { localStorage.setItem("rz-lr-sign", JSON.stringify(Object.fromEntries(SIGN_FIELDS.map((x) => [x, lrv(x)])))); } catch {} }));
// the request date is left empty on purpose: type the date printed on their letter
$("#lr-law").onchange = () => $("#lr-lawother-w").classList.toggle("hidden", $("#lr-law").value !== "other");
$("#lr-outcome").onchange = () => { const o = $("#lr-outcome").value; $("#lr-missing").classList.toggle("hidden", o !== "clarify"); };

function lrIds() { return [...new Set(lrv("lr-ids").toUpperCase().split(/[\s,;]+/).filter(Boolean))]; }
function lrLaw() { const v = $("#lr-law").value; return v === "other" ? lrv("lr-lawother") : v; }

async function lrGather() {
  const ids = lrIds(), bad = ids.filter((i) => !ID_RE.test(i));
  if (bad.length) throw new Error("Not a Raazdar ID: " + bad.join(", "));
  if (!lrv("lr-agency")) throw new Error("Type the agency or office name");
  const o = $("#lr-outcome").value;
  if (["disclose", "nodata", "preserve", "takedown", "decline"].includes(o) && !ids.length) throw new Error("Add the Raazdar ID(s) named in the request");
  LR.data = [];
  if (["disclose", "nodata", "preserve", "takedown", "decline"].includes(o)) for (const id of ids) LR.data.push(await api("lookup", { id }));
  return ids;
}

const yes = (b) => (b ? "Yes" : "No");
function recordTable(j) {
  const rows = j.registered || j.removed ? [
    ["Registered", yes(j.registered)],
    ["Removed from the service", yes(j.removed)],
    ["Privacy notice accepted", j.consent ? `Version ${esc(j.consent.version)}, on ${esc(fmtTime(j.consent.at))}` : "No record"],
    ["Linked devices", `${nf(j.linkedDevices)} (random device names and public keys only)`],
    ["Connected at the time of this check", yes(j.online) + " (live status only, not stored)"],
    ["Encrypted messages waiting for delivery", `${nf(j.waitingMessages)} (unreadable to us; destroyed after at most 7 days)`],
    ["Push notifications", j.notifications ? "On (a notification token only, no content)" : "Off"],
    ["Public signing key", j.keys ? `<span class="mono">${esc(j.keys.sign)}</span>` : "None"],
    ["Public encryption key", j.keys ? `<span class="mono">${esc(j.keys.ecdh)}</span>` : "None"],
  ] : [["Registered", "No. No account exists for this ID, so no records are held."]];
  return `<table><tr><td colspan="2" class="idh">Raazdar ID ${esc(j.id)}</td></tr>${rows.map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join("")}<tr><th>Checked at</th><td>${esc(fmtTime(j.checkedAt))}</td></tr></table>`;
}

const NOT_HELD = ["Messages, photos, files, voice notes, or call audio or video. Raazdar is end-to-end encrypted; content is never readable by us.",
  "Who sent a message to whom, or who called whom.",
  "Names, phone numbers, email addresses or postal addresses of users. Sign-up does not ask for them.",
  "IP addresses, device models, locations, or logs of users' connections or activity.",
  "Contact lists, group memberships or nicknames.",
  "Any link between a payment and a Raazdar ID (subscription codes are signed blind)."];

function conditions(c, ref) {
  return [
    `This information is provided only in response to, and for the purpose stated in, the request referred to above. Any use for another purpose, or disclosure to anyone outside the investigating authority, requires fresh lawful process.`,
    `It relates to users of our service and is confidential. It must be held securely and handled in accordance with applicable law, including the Digital Personal Data Protection Act, 2023.`,
    `The records are accurate as on the time stated, are drawn directly from our automated systems and are complete. We do not create, alter or interpret records, and no inference should be drawn from the absence of data that our service does not collect.`,
    `Raazdar is end-to-end encrypted by design. We have not built, and will not build, any means to read users' messages or calls.`,
    `This response is given without prejudice to the rights and remedies of ${esc(c.COMPANY || "Hyperviz Labs")}, including the right to seek clarification of or challenge any request, and is not an admission of any kind.`,
    `Unless the law or the request requires secrecy, we may inform the affected user, as stated in our published policy.`,
    `To confirm this letter is genuine, write to ${esc(c.EMAIL || "privacy@raazdar.app")} quoting reference ${esc(ref)}. A letter whose reference is not in our register is not genuine.`,
    `Subject to the laws of India and the courts at ${esc(c.JURISDICTION || "Ludhiana, Punjab, India")}.`,
  ];
}

function body(c, ref, now) {
  const o = $("#lr-outcome").value, ids = lrIds(), law = lrLaw(), tref = lrv("lr-theirref"), rdate = lrv("lr-date"), email = c.EMAIL || "privacy@raazdar.app";
  const theirs = `your request${tref ? " reference " + esc(tref) : ""}${rdate ? " dated " + fmtDate(rdate) : ""}${law ? ", issued under " + esc(law) + "," : ""}`;
  const idList = ids.length ? ` concerning the Raazdar ID${ids.length > 1 ? "s" : ""} ${ids.map((i) => "<b>" + esc(i) + "</b>").join(", ")}` : "";
  const P = [`We refer to ${theirs}${idList}. Raazdar is an end-to-end encrypted messaging service operated by ${esc(c.COMPANY || "Hyperviz Labs")}, India.`];
  if (lrv("lr-asked")) P.push(`The request seeks: ${esc(lrv("lr-asked"))}.`);
  if (lrv("lr-verified")) P.push(`Before responding, we verified the request: ${esc(lrv("lr-verified"))}.`);
  const recs = LR.data.map(recordTable).join(""), when = fmtTime(now);
  let extra = "";
  if (o === "ack") P.push(`This is to acknowledge that we received the request on ${fmtDate(now)}. We are processing it and will respond within 72 hours of receipt, as required by rule 3(1)(j) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021. Please quote our reference <b>${esc(ref)}</b> in further correspondence.`);
  if (o === "disclose") { P.push(`In compliance with the request, the records that exist on our systems for the ID${ids.length > 1 ? "s" : ""} named are set out below, as on ${when}. There are no other records for ${ids.length > 1 ? "these IDs" : "this ID"}.`); extra = "<h4>Records</h4>" + recs; }
  if (o === "nodata") { P.push(`We have searched our systems. The result for each ID named is set out below. Where an ID is not registered, no account exists and we hold no records to provide.`); extra = "<h4>Search result</h4>" + recs; }
  if (o === "clarify") {
    const miss = $$("#lr-missing input:checked").map((x) => x.value);
    P.push(`We are unable to act on the request in its present form because it does not include ${miss.length ? "the following:" : "the details required by law and by our published policy."}`);
    if (miss.length) extra = `<ul>${miss.map((m) => `<li>${esc(m.charAt(0).toUpperCase() + m.slice(1))}</li>`).join("")}</ul>`;
    extra += `<p>This is not a refusal. We will respond within 72 hours of receiving a request that includes these details, sent in writing on official letterhead to ${esc(email)}.</p>`;
  }
  if (o === "preserve") { P.push(`As requested, we have preserved a copy of the records listed below, as they existed on ${when}, for 90 days from the date of this letter, pending a formal order. We cannot preserve message content, because we never hold it in readable form.`); extra = "<h4>Records preserved</h4>" + recs; }
  if (o === "takedown") { P.push(`In compliance with the direction, the Raazdar ID${ids.length > 1 ? "s" : ""} named ${ids.length > 1 ? "were" : "was"} removed from our service on ${fmtDate(now)}. A removed ID can no longer send or receive messages and cannot be registered again. The records that existed are set out below and have been retained for the investigation.`); extra = "<h4>Records retained</h4>" + recs; }
  if (o === "decline") { P.push(`We are unable to provide the information sought because it does not exist on our systems. Raazdar is end-to-end encrypted: message content, contacts and calls are never accessible to us, and we do not log users' IP addresses or activity. We cannot create records that do not exist. What our systems do hold for the ID${ids.length > 1 ? "s" : ""} named is set out below.`); extra = "<h4>What exists</h4>" + recs; }
  return { P, extra };
}

async function sha256(s) { const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join(""); }

async function buildLetter(ref, now) {
  const c = LR.cfg, sname = lrv("lr-sname") || c.GRIEVANCE_NAME || "", sdesig = lrv("lr-sdesig") || "Grievance Officer, Raazdar", udyam = lrv("lr-udyam"), phone = lrv("lr-phone"), email = c.EMAIL || "privacy@raazdar.app";
  const { P, extra } = body(c, ref, now), draft = ref === "DRAFT";
  const to = [lrv("lr-officer"), lrv("lr-agency"), lrv("lr-addr")].filter(Boolean).map(esc).join("<br>");
  const ids = lrIds(), tref = lrv("lr-theirref");
  const subj = `Response to ${tref ? "request " + esc(tref) : "your request"}${ids.length ? " regarding Raazdar ID" + (ids.length > 1 ? "s " : " ") + ids.map(esc).join(", ") : ""}`;
  const head = `<div class="lh"><div class="lh-l"><img src="${LR.logo || "/icon.svg"}" alt=""><div><div class="wm">Raazdar</div><div class="lt-tag">End-to-end encrypted messenger</div></div></div>
    <div class="lh-r"><b>${esc(c.COMPANY || "Hyperviz Labs")}</b><br>${esc(c.ADDRESS || "")}<br>${esc(email)} · raazdar.app${phone ? "<br>" + esc(phone) : ""}${udyam ? "<br>Udyam: " + esc(udyam) : ""}</div></div>
    <div class="conf">${draft ? '<span class="draft">DRAFT · NOT SENT</span>' : "CONFIDENTIAL · FOR THE ADDRESSEE ONLY"}</div>`;
  const foot = `<div class="foot"><span>Ref. ${esc(ref)} · ${esc(c.COMPANY || "Hyperviz Labs")}, operator of Raazdar</span><span>Policy: raazdar.app/law-enforcement · Verify: ${esc(email)}</span></div>`;
  const sign = `<div class="signb"><div>Yours faithfully,<div class="sigline"><b>${esc(sname)}</b><br>${esc(sdesig)}<br>for ${esc(c.COMPANY || "Hyperviz Labs")} (Raazdar)<br>${esc(email)}${phone ? " · " + esc(phone) : ""}</div><div class="small">Place: ${esc((c.JURISDICTION || "Ludhiana").split(",")[0])} · Date: ${fmtDate(now)}</div></div><div class="seal">Seal /<br>stamp</div></div>`;
  let html = `${head}<div class="meta"><span>Our ref.: <b>${esc(ref)}</b></span><span>${fmtDate(now)}</span></div>
    ${to ? `<div class="to">To,<br>${to}</div>` : ""}<p class="subj">Subject: ${subj}</p><p>Sir / Madam,</p>
    ${P.map((p) => `<p>${p}</p>`).join("")}${extra}
    ${lrv("lr-extra") ? `<p>${esc(lrv("lr-extra")).replace(/\n/g, "<br>")}</p>` : ""}
    ${$("#lr-nothold").checked && $("#lr-outcome").value !== "ack" ? `<h4>What Raazdar does not hold</h4><div class="box small"><ul>${NOT_HELD.map((x) => `<li>${x}</li>`).join("")}</ul></div>` : ""}
    <p>For any clarification, please write to ${esc(email)} quoting our reference ${esc(ref)}. Our policy on requests from authorities is published at raazdar.app/law-enforcement.</p>
    ${sign}
    <h4>Conditions of disclosure</h4><ol class="small">${conditions(c, ref).map((x) => `<li>${x}</li>`).join("")}</ol>${foot}`;
  if ($("#lr-bsa").checked && LR.data.length) {
    const hash = await sha256(JSON.stringify(LR.data));
    html += `<div class="pb pb-screen">${head}<p class="subj">CERTIFICATE UNDER SECTION 63(4)(c) OF THE BHARATIYA SAKSHYA ADHINIYAM, 2023 · Part A</p>
      <p>I, <b>${esc(sname)}</b>, ${esc(sdesig)} of ${esc(c.COMPANY || "Hyperviz Labs")}, which operates the Raazdar service, state as follows:</p>
      <ol><li>The electronic records set out in our letter reference ${esc(ref)} dated ${fmtDate(now)} (the "records") were produced by computer servers operated by us, in the ordinary course of our activities, at ${esc(fmtTime(LR.data[0].checkedAt))}.</li>
      <li>During that period the servers were used regularly to store and process information of the kind contained in the records, and I occupy a responsible position in relation to the operation of those servers and the management of the relevant activities.</li>
      <li>Throughout that period the servers were operating properly, and the accuracy of the records was not affected by any malfunction.</li>
      <li>The information in the records is reproduced from information stored in the servers in the ordinary course of those activities, without alteration.</li>
      <li>SHA-256 hash of the records as produced: <span class="mono">${hash}</span></li></ol>
      <p>I state that the above is true to the best of my knowledge and belief.</p>${sign}${foot}</div>`;
  }
  return html;
}

function plainText(ref, now) { // email body version
  const el = document.createElement("div"); el.innerHTML = $("#lr-letter").innerHTML;
  el.querySelectorAll(".seal, img, .conf").forEach((x) => x.remove());
  el.querySelectorAll("tr").forEach((tr) => tr.insertAdjacentText("beforeend", "\n"));
  el.querySelectorAll("th").forEach((th) => th.insertAdjacentText("beforeend", ": "));
  el.querySelectorAll("p, h4, li, .to, .meta, .lh, .signb, .foot, br").forEach((x) => x.insertAdjacentText(x.tagName === "BR" ? "afterend" : "beforeend", "\n"));
  el.querySelectorAll("li").forEach((li) => li.insertAdjacentText("afterbegin", "• "));
  el.querySelectorAll("h4").forEach((h) => (h.textContent = "\n" + h.textContent.toUpperCase()));
  return el.textContent.replace(/[ \t]+/g, " ").replace(/ *\n */g, "\n").replace(/\n{3,}/g, "\n\n").trim();
}

async function lrRender(final) {
  try {
    await lrGather(); const now = Date.now(); let ref = "DRAFT";
    if (final) {
      if (!(await confirmBox("Give this letter a number?", "It is added to the register (reference, date, agency, law, outcome). User IDs are not stored.", "Finalise"))) return;
      const e = await api("legal", { action: "add", agency: lrv("lr-agency"), law: lrLaw(), outcome: $("#lr-outcome").value, theirRef: lrv("lr-theirref"), n: lrIds().length });
      ref = e.ref; lrLoad();
    }
    LR.ref = ref; LR.made = now;
    $("#lr-letter").innerHTML = await buildLetter(ref, now); $("#lr-out").classList.remove("hidden");
    $("#lr-out").scrollIntoView({ behavior: "smooth", block: "start" });
    toast(final ? "Letter " + ref + " is ready. Print it, sign and stamp it, then send" : "Draft preview. Finalise to give it a number", "ok");
  } catch (e) { handle(e); }
}
$("#lr-preview").onclick = () => lrRender(false);
$("#lr-make").onclick = () => lrRender(true);

async function lrStyles() { // the letter styles live in style.css between /*LETTER*/ markers, so print, preview and download match
  const css = await (await fetch("/admin/style.css")).text(), m = css.match(/\/\*LETTER\*\/([\s\S]*?)\/\*\/LETTER\*\//);
  return (m ? m[1] : "") + "body{margin:0;background:#eee}.letter{background:#fff;max-width:800px;margin:20px auto;padding:44px 52px}@media print{body{background:#fff}.letter{margin:0;padding:0;max-width:none}.letter .pb-screen{border:0;margin:0}}@page{size:A4;margin:16mm}";
}
async function lrLogo() { if (!LR.logo) { const svg = await (await fetch("/icon.svg")).text(); LR.logo = "data:image/svg+xml;base64," + btoa(unescape(encodeURIComponent(svg))); } return LR.logo; }
const lrName = () => "Raazdar-letter-" + (LR.ref || "draft").replace(/\//g, "-");
async function lrFile() {
  await lrLogo(); const html = $("#lr-letter").innerHTML.replace(/src="\/icon\.svg"/g, `src="${LR.logo}"`);
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(LR.ref)} · Raazdar</title><style>${await lrStyles()}</style></head><body><div class="letter">${html}</div></body></html>`;
}
$("#lr-print").onclick = () => {
  const inv = $("#invoice"); inv.className = "invoice letter"; inv.innerHTML = $("#lr-letter").innerHTML.replace("pb-screen", "");
  setTimeout(() => window.print(), 200);
};
$("#lr-dl").onclick = async () => { download(new Blob([await lrFile()], { type: "text/html" }), lrName() + ".html"); toast("Downloaded. Open it and use Print → Save as PDF for a PDF copy", "ok"); };
$("#lr-copy").onclick = () => navigator.clipboard.writeText(plainText()).then(() => toast("Copied. Paste it into the email body, and attach the signed PDF", "ok"), () => toast("Couldn't copy. Use Download instead", "bad"));
$("#lr-share").onclick = async () => {
  try {
    const f = new File([await lrFile()], lrName() + ".html", { type: "text/html" }), t = "Raazdar · " + LR.ref;
    if (navigator.canShare && navigator.canShare({ files: [f] })) await navigator.share({ title: t, files: [f] });
    else if (navigator.share) await navigator.share({ title: t, text: plainText() });
    else { await navigator.clipboard.writeText(plainText()); toast("Sharing isn't available in this browser. Copied the text instead", "ok"); }
  } catch (e) { if (e.name !== "AbortError") toast("Couldn't share. Use Download instead", "bad"); }
};

// register
async function lrLoad() {
  try {
    LR.list = (await api("legal", {})).list || [];
    $("#lr-reg").innerHTML = LR.list.map((e) => `<tr><td><code>${esc(e.ref)}</code></td><td>${new Date(e.t).toLocaleDateString("en-IN")}</td><td class="sens">${esc(e.agency)}</td><td>${esc(e.law || "–")}</td><td>${esc(OUTCOME[e.outcome] || e.outcome)}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">No letters yet.</td></tr>`;
  } catch (e) { handle(e); }
}
$("#lr-verify").onclick = async () => {
  try {
    const j = await api("legal", { action: "verify", ref: lrv("lr-vref") });
    $("#lr-vout").innerHTML = j.found ? `<p class="lr-ok">✓ Genuine: issued ${esc(new Date(j.entry.t).toLocaleDateString("en-IN"))} to ${esc(j.entry.agency)} (${esc(OUTCOME[j.entry.outcome])}).</p>` : `<p class="lr-bad">✗ Not in our register. A letter with this reference did not come from Raazdar.</p>`;
  } catch (e) { handle(e); }
};
$("#lr-csv").onclick = () => {
  const q = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  download(new Blob([["reference,date,agency,their_ref,law,outcome,ids_named"].concat(LR.list.map((e) => [e.ref, new Date(e.t).toISOString().slice(0, 10), e.agency, e.theirRef, e.law, OUTCOME[e.outcome], e.n].map(q).join(","))).join("\n")], { type: "text/csv" }), "raazdar-agency-register.csv");
};
$$('#nav a[data-v="safety"]').forEach((a) => a.addEventListener("click", lrLoad));
if (SESSION) setTimeout(lrLoad, 800);
