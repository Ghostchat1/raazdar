// Raazdar blind codes: a verifiable oblivious PRF (VOPRF) on P-384, in the style of Privacy Pass.
// The buyer's browser picks a secret token t and sends the server only B = r·H(t) (r random), so the server
// signs ("evaluates") without ever seeing t. Later the app redeems t; the server can check it is genuine,
// but cannot tell which payment it came from. A DLEQ proof shows the server used its published key,
// so it can't secretly use a different key per buyer to recognise them later.
// Each plan (1 month, 12 months) has its own key, so a token can't be upgraded to a longer plan.
// Shared by the browser (bundled into public/rzvoprf.js) and the server.
const { p384, hashToCurve } = require("@noble/curves/p384");
const { sha384 } = require("@noble/hashes/sha2");
const P = p384.ProjectivePoint, G = P.BASE, n = p384.CURVE.n;
const te = new TextEncoder();
const PLANS = { 1: "plus-1", 2: "plus-12" }, PLAN_N = { "plus-1": 1, "plus-12": 2 };
const cat = (...a) => { const o = new Uint8Array(a.reduce((x, y) => x + y.length, 0)); let i = 0; for (const x of a) { o.set(x, i); i += x.length; } return o; };
const hex = (b) => Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
const unhex = (s) => Uint8Array.from(String(s).match(/../g) || [], (h) => parseInt(h, 16));
const toBig = (b) => BigInt("0x" + (hex(b) || "0"));
const scalarOf = (b) => { const x = toBig(b) % n; return x === 0n ? 1n : x; };
const randScalar = (rand) => { for (;;) { const x = toBig(rand(56)) % n; if (x !== 0n) return x; } };
const ptBytes = (p) => p.toRawBytes(true);
const pt = (b) => { const p = P.fromHex(b); p.assertValidity(); if (p.equals(P.ZERO)) throw new Error("bad point"); return p; };
function hashPoint(plan, t) { const a = hashToCurve(cat(te.encode(plan + "|"), t), { DST: "RZD-VOPRF-P384-v1" }).toAffine(); return P.fromAffine(a); }
function challenge(K, B, Z, A1, A2) { return scalarOf(sha384(cat(te.encode("RZD-DLEQ-v1"), ...[G, K, B, Z, A1, A2].map(ptBytes)))); }
function output(plan, t, N) { return sha384(cat(te.encode("RZD-OPRF-v1|" + plan + "|"), t, ptBytes(N))).subarray(0, 12); }

// ---- server side ----
function keygen(rand) { const k = randScalar(rand); return { k: k.toString(16), K: hex(ptBytes(G.multiply(k))) }; }
function evaluate(kHex, Bhex, rand) {
  const k = BigInt("0x" + kHex), B = pt(unhex(Bhex)), K = G.multiply(k), Z = B.multiply(k), w = randScalar(rand);
  const c = challenge(K, B, Z, G.multiply(w), B.multiply(w)), s = (((w - c * k) % n) + n) % n;
  if (s === 0n) return evaluate(kHex, Bhex, rand); // astronomically rare; keeps the proof well-formed
  return { Z: hex(ptBytes(Z)), c: c.toString(16), s: s.toString(16) };
}
function check(kHex, plan, t, y) { // is this (t, y) a genuine token for this key?
  const N = hashPoint(plan, t).multiply(BigInt("0x" + kHex)), want = output(plan, t, N);
  let d = want.length ^ y.length; for (let i = 0; i < want.length; i++) d |= want[i] ^ (y[i] || 0); return d === 0;
}

// ---- buyer side ----
function blind(plan, rand) { const t = rand(12), r = randScalar(rand); return { t: hex(t), r: r.toString(16), B: hex(ptBytes(hashPoint(plan, t).multiply(r))) }; }
function finalize(plan, st, Khex, ev) { // verify the proof, unblind, and build the token bytes
  const K = pt(unhex(Khex)), B = pt(unhex(st.B)), Z = pt(unhex(ev.Z)), c = BigInt("0x" + ev.c), s = BigInt("0x" + ev.s);
  if (c <= 0n || c >= n || s <= 0n || s >= n) throw new Error("bad proof");
  const A1 = G.multiply(s).add(K.multiply(c)), A2 = B.multiply(s).add(Z.multiply(c));
  if (challenge(K, B, Z, A1, A2) !== c) throw new Error("The server's proof didn't check out");
  const r = BigInt("0x" + st.r), N = Z.multiply(modInv(r)), t = unhex(st.t);
  return cat(Uint8Array.of(2, PLAN_N[plan]), t, output(plan, t, N));
}
function modInv(a) { let [o, r] = [a % n, n], [x, y] = [1n, 0n]; while (r) { const q = o / r; [o, r] = [r, o - q * r]; [x, y] = [y, x - q * y]; } return ((x % n) + n) % n; }
function parse(bytes) { // token bytes -> {plan, t, y} or null
  if (!bytes || bytes.length !== 26 || bytes[0] !== 2 || !PLANS[bytes[1]]) return null;
  return { plan: PLANS[bytes[1]], t: bytes.subarray(2, 14), y: bytes.subarray(14, 26) };
}
const fingerprint = (Khex) => hex(sha384(unhex(Khex))).slice(0, 16).toUpperCase().match(/.{4}/g).join(" ");
module.exports = { keygen, evaluate, check, blind, finalize, parse, fingerprint, PLANS, PLAN_N, hex, unhex };
