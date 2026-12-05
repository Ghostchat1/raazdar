// Raazdar call shield (worker). Adds a second, post-quantum layer of encryption to every audio and video frame
// of a call. The 256-bit key is made fresh for each call and travels only inside Raazdar's end-to-end encrypted
// messages (hybrid ML-KEM-768 + P-384), so recorded call traffic can't be opened later by breaking the
// classical DTLS handshake. AES-256-GCM, a fresh random 96-bit nonce per frame. The few codec header bytes the
// phone needs to send the frame are left readable and are authenticated (they can't be changed).
"use strict";
const S = { key: null, on: false, enc: 0, dec: 0, bad: 0 };
const clearBytes = (f) => (f.type === "key" ? 10 : f.type === "delta" ? 3 : 1); // VP8 key/delta, audio (Opus TOC)
async function seal(f, c) {
  if (S.on && !S.key) return; // key still loading: never send a frame unprotected
  if (S.on) {
    const d = new Uint8Array(f.data), h = Math.min(clearBytes(f), d.length), iv = crypto.getRandomValues(new Uint8Array(12));
    const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: d.subarray(0, h) }, S.key, d.subarray(h)));
    const out = new Uint8Array(h + ct.length + 12); out.set(d.subarray(0, h)); out.set(ct, h); out.set(iv, h + ct.length);
    f.data = out.buffer; S.enc++;
  }
  c.enqueue(f);
}
async function open(f, c) {
  if (S.on && !S.key) return;
  if (S.on) {
    const d = new Uint8Array(f.data), h = clearBytes(f);
    if (d.length < h + 28) { S.bad++; return; }
    try {
      const pt = new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: d.subarray(d.length - 12), additionalData: d.subarray(0, h) }, S.key, d.subarray(h, d.length - 12)));
      const out = new Uint8Array(h + pt.length); out.set(d.subarray(0, h)); out.set(pt, h); f.data = out.buffer; S.dec++;
    } catch { S.bad++; return; } // a frame that isn't ours (or was changed) is dropped, never played
  }
  c.enqueue(f);
}
const pipe = (rd, wr, side) => rd.pipeThrough(new TransformStream({ transform: side === "send" ? seal : open })).pipeTo(wr).catch(() => {});
self.onrtctransform = (e) => { const t = e.transformer; pipe(t.readable, t.writable, t.options && t.options.side); };
self.onmessage = async (e) => {
  const m = e.data || {};
  if (m.ping) return self.postMessage({ pong: 1 });
  if (m.key) S.key = await crypto.subtle.importKey("raw", m.key, "AES-GCM", false, ["encrypt", "decrypt"]);
  if ("on" in m) S.on = !!m.on;
  if (m.stats) self.postMessage({ stats: { enc: S.enc, dec: S.dec, bad: S.bad } });
  if (m.wipe) { S.key = null; S.on = false; }
};
