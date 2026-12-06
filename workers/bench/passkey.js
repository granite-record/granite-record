// GRANITE_VERSION: 2026-12-05.1
/*
 * HER PASSKEYS (the owner, 6 December 2026: "a passkey alone signs a device in"). WebAuthn by
 * hand, with no package. A passkey is added from a device of hers already signed in (the
 * Devices menu, functions/api/bench/device.js), and afterwards signs a device in by itself, with
 * Face ID, a fingerprint or the screen lock (functions/api/bench/signin.js). The device it signs
 * in is the same row a confirmed one-time link makes (workers/bench/device.js): bound to her
 * owner link, with the same cookie, for the same 30 days.
 *
 * WHAT IS CHECKED (checkAttestation adds a passkey, checkAssertion signs a device in):
 *   clientDataJSON     its type ("webauthn.create", "webauthn.get"); its challenge, which must
 *                      be one of ours (below), made for that purpose, not expired, and for
 *                      adding, made for the very device that adds; its origin, exactly the
 *                      request's own; crossOrigin not true.
 *   authenticatorData  rpIdHash, the SHA-256 of the rpId (BENCH_RP_ID where it is set, otherwise
 *                      the request's host without a leading "www."); the UP and UV flags, and AT
 *                      to add one (and not to sign in); BS only beside BE; nothing after its end.
 *   adding             the credential id in authData equal to the response's own; its COSE key
 *                      ES256 (-7, P-256) or RS256 (-257), made a JWK and imported; attestation
 *                      "none": any fmt, and attStmt not read.
 *   signing in         a passkey of hers that is not removed; userHandle, where one is sent, the
 *                      fixed user id; the signature over authData || SHA-256(clientDataJSON);
 *                      and the sign count, which must grow wherever it or the one kept is not 0
 *                      (a synced passkey reports 0 every time).
 *
 * CHALLENGES ARE STAMPED, NOT KEPT, so nothing a person not signed in sends writes a row:
 * "1.<purpose>.<device or ->.<expiry>.<nonce>.<HMAC-SHA-256 of the rest>", under a key the
 * bench makes once (stamp_key, on her first "Add a passkey") and keeps. A challenge is spent by a
 * row (spent_challenges) written only after every check above, in the batch that keeps what it
 * does, so a second use is refused; spent rows go once past their expiry.
 *
 * WHAT IS KEPT of a passkey (schema.sql, PASSKEYS AND CODES): its credential id; its public key,
 * as a JWK; its algorithm; its sign count; the browser's and system's family it was added from,
 * in device.js's words; when it was added, last used and removed. No address and no name: every
 * passkey is made for the same fixed user ("granite-record-owner", "Granite Record dashboard").
 *
 * EACH ONE ADDED SENDS HER A NOTICE, to ADMIN_EMAIL alone, through workers/follow/mail.js, as the
 * one-time link's email goes, and before the passkey is kept: one whose notice could not be sent
 * is not kept, so none is ever kept that she was not told of.
 */

import { nhClock } from "../follow/common.js";
import { MAIL_P, PALETTE, clockTime, longDate, mailFrame } from "../follow/mail.js";
import { esc } from "./common.js";
import { KEEP_DAYS, deviceInsert, deviceWords } from "./device.js";
import { iso, newId } from "./store.js";

export const CHALLENGE_MINUTES = 5;                 // a challenge, and the prompt that signs it
export const PASSKEY_HOUR = 5;                      // passkeys added in an hour, and in a day
export const PASSKEY_DAY = 10;
export const OWNER_USER = "granite-record-owner";   // the user id every passkey is made for: no one's
export const USER_WORDS = "Granite Record dashboard";
export const RP_NAME = "Granite Record";
export const ES256 = -7, RS256 = -257;

const PROMPT_MS = CHALLENGE_MINUTES * 60 * 1000, HOUR_MS = 3600 * 1000, DAY_MS = 24 * HOUR_MS;
const UP = 0x01, UV = 0x04, BE = 0x08, BS = 0x10, AT = 0x40, ED = 0x80;
const enc = new TextEncoder();
const utf8 = b => new TextDecoder("utf-8", { fatal: true }).decode(b);
const sha256 = async b => new Uint8Array(await crypto.subtle.digest("SHA-256", b));
const later = (now, ms) => iso(new Date(now.getTime() + ms));

// ---- base64url ---------------------------------------------------------------------------------
export function b64u(bytes) {
  let s = "";
  for (const x of bytes) s += String.fromCharCode(x);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

// Bytes of a base64url string with no padding, or null for anything else: another alphabet, a
// length no encoding has, or bits past the end (only the one way of writing each value passes).
export function unb64u(s, most = 16384) {
  if (typeof s !== "string" || s.length > most || !/^[A-Za-z0-9_-]*$/.test(s) || s.length % 4 === 1) return null;
  let bin;
  try {
    bin = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));
  } catch {
    return null;
  }
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return b64u(out) === s ? out : null;
}

const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);

// ---- CBOR, as much as an attestation object and a COSE key need ------------------------------------
// One item at `at`: [value, the offset after it]. Definite lengths alone: unsigned and negative
// integers, byte strings (Uint8Array), text, arrays, maps (a Map, keyed by integers or text),
// false, true and null. A tag, a float, an indefinite length, a duplicate key, a nesting deeper
// than eight, or an item that runs past the end throws.
function cborItem(b, at, depth) {
  if (depth > 8) throw new Error("cbor: too deep");
  if (at >= b.length) throw new Error("cbor: short");
  const first = b[at++], major = first >> 5, info = first & 31;
  const need = n => { if (n > b.length - at) throw new Error("cbor: short"); };
  let n;
  if (info < 24) n = info;
  else if (info === 24) { need(1); n = b[at]; at += 1; }
  else if (info === 25) { need(2); n = b[at] * 0x100 + b[at + 1]; at += 2; }
  else if (info === 26) { need(4); n = ((b[at] << 24) >>> 0) + b[at + 1] * 0x10000 + b[at + 2] * 0x100 + b[at + 3]; at += 4; }
  else if (info === 27) {
    need(8);
    const hi = ((b[at] << 24) >>> 0) + b[at + 1] * 0x10000 + b[at + 2] * 0x100 + b[at + 3];
    if (hi > 0x1fffff) throw new Error("cbor: too large");
    n = hi * 0x100000000 + ((b[at + 4] << 24) >>> 0) + b[at + 5] * 0x10000 + b[at + 6] * 0x100 + b[at + 7];
    at += 8;
  } else throw new Error("cbor: indefinite or reserved");
  switch (major) {
    case 0: return [n, at];
    case 1: return [-1 - n, at];
    case 2: need(n); return [b.slice(at, at + n), at + n];
    case 3: need(n); return [utf8(b.subarray(at, at + n)), at + n];
    case 4: {
      const out = [];
      for (let i = 0; i < n; i++) { let v; [v, at] = cborItem(b, at, depth + 1); out.push(v); }
      return [out, at];
    }
    case 5: {
      const out = new Map();
      for (let i = 0; i < n; i++) {
        let k, v;
        [k, at] = cborItem(b, at, depth + 1);
        if (typeof k !== "number" && typeof k !== "string") throw new Error("cbor: a key not a number or text");
        if (out.has(k)) throw new Error("cbor: a key twice");
        [v, at] = cborItem(b, at, depth + 1);
        out.set(k, v);
      }
      return [out, at];
    }
    case 7:
      if (first === 0xf4) return [false, at];
      if (first === 0xf5) return [true, at];
      if (first === 0xf6) return [null, at];
      throw new Error("cbor: a float or a simple value");
    default: throw new Error("cbor: a tag");
  }
}

// The first item of `b`, and how many bytes it took.
export function cborFirst(b) {
  const [v, end] = cborItem(b, 0, 0);
  return [v, end];
}

// The one item `b` is: anything after it throws.
export function cbor(b) {
  const [v, end] = cborItem(b, 0, 0);
  if (end !== b.length) throw new Error("cbor: bytes after the item");
  return v;
}

// ---- COSE keys, signatures ------------------------------------------------------------------------
// A COSE key of the two algorithms asked for, as { alg, jwk }; anything else throws. ES256: an EC2
// key (kty 2) on P-256 (crv 1) with 32-byte x and y. RS256: an RSA key (kty 3) of 2048 to 4096
// bits, its exponent at most eight bytes.
export function coseToJwk(m) {
  if (!(m instanceof Map)) throw new Error("cose: not a map");
  const kty = m.get(1), alg = m.get(3);
  if (kty === 2 && alg === ES256) {
    const crv = m.get(-1), x = m.get(-2), y = m.get(-3);
    if (crv !== 1 || !(x instanceof Uint8Array) || x.length !== 32 || !(y instanceof Uint8Array) || y.length !== 32)
      throw new Error("cose: not a P-256 key");
    return { alg, jwk: { kty: "EC", crv: "P-256", x: b64u(x), y: b64u(y) } };
  }
  if (kty === 3 && alg === RS256) {
    let n = m.get(-1);
    const e = m.get(-2);
    if (!(n instanceof Uint8Array) || !(e instanceof Uint8Array) || !e.length || e.length > 8 || !e.some(x => x))
      throw new Error("cose: not an RSA key");
    let i = 0;
    while (i < n.length && n[i] === 0) i++;
    n = n.subarray(i);
    if (n.length < 256 || n.length > 512) throw new Error("cose: an RSA key of another size");
    return { alg, jwk: { kty: "RSA", n: b64u(n), e: b64u(e) } };
  }
  throw new Error("cose: another algorithm");
}

export function importJwk(jwk, alg) {
  return alg === ES256
    ? crypto.subtle.importKey("jwk", jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"])
    : crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
}

// An ECDSA signature as an authenticator writes it (DER: a SEQUENCE of two INTEGERs) to the raw
// r || s of 32 bytes each that WebCrypto verifies; null for anything else.
export function derToRaw(der) {
  if (!(der instanceof Uint8Array) || der.length < 8 || der.length > 72 || der[0] !== 0x30 || der[1] !== der.length - 2)
    return null;
  const out = new Uint8Array(64);
  let at = 2;
  for (const half of [0, 1]) {
    if (der[at] !== 0x02) return null;
    const len = der[at + 1];
    if (!len || at + 2 + len > der.length) return null;
    let v = der.subarray(at + 2, at + 2 + len);
    if (v[0] & 0x80) return null;                     // negative: no signature is
    let i = 0;
    while (i < v.length - 1 && v[i] === 0) i++;
    v = v.subarray(i);
    if (v.length > 32) return null;
    out.set(v, half * 32 + 32 - v.length);
    at += 2 + len;
  }
  return at === der.length ? out : null;
}

async function verified(jwk, alg, sig, data) {
  const key = await importJwk(jwk, alg);
  if (alg === ES256) {
    const raw = derToRaw(sig);
    return !!raw && crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, key, raw, data);
  }
  return crypto.subtle.verify({ name: "RSASSA-PKCS1-v1_5" }, key, sig, data);
}

// ---- what a browser and an authenticator send ------------------------------------------------------
// authenticatorData: { rpIdHash, flags, count, cred } -- cred, where AT is set, the credential id
// and its COSE key -- or null where it is short, runs on, or has anything after its last part.
export function readAuthData(b) {
  if (!(b instanceof Uint8Array) || b.length < 37) return null;
  const flags = b[32];
  const count = ((b[33] << 24) >>> 0) + b[34] * 0x10000 + b[35] * 0x100 + b[36];
  let at = 37, cred = null;
  try {
    if (flags & AT) {
      if (b.length < at + 18) return null;
      const len = b[at + 16] * 0x100 + b[at + 17];
      at += 18;
      if (!len || len > 1023 || b.length < at + len) return null;
      const id = b.slice(at, at + len);
      at += len;
      const [key, used] = cborFirst(b.subarray(at));
      at += used;
      cred = { id, key };
    }
    if (flags & ED) {
      const [ext, used] = cborFirst(b.subarray(at));
      if (!(ext instanceof Map)) return null;
      at += used;
    }
  } catch {
    return null;
  }
  return at === b.length ? { rpIdHash: b.subarray(0, 32), flags, count, cred } : null;
}

function readClientData(bytes) {
  try {
    const c = JSON.parse(utf8(bytes));
    return c && typeof c === "object" && !Array.isArray(c) ? c : null;
  } catch {
    return null;
  }
}

// ---- challenges ----------------------------------------------------------------------------------
// The key every challenge is stamped with, made once (where `make`: her own "Add a passkey", on a
// device signed in) and read otherwise; null where none has been made.
export async function stampKey(db, now, make) {
  const read = async () => (await db.prepare("SELECT secret FROM stamp_key WHERE id = 1").first())?.secret ?? null;
  let secret = await read();
  if (!secret && make) {
    await db.prepare("INSERT OR IGNORE INTO stamp_key (id, secret, made_at) VALUES (1, ?1, ?2)")
      .bind(b64u(crypto.getRandomValues(new Uint8Array(32))), iso(now)).run();
    secret = await read();
  }
  const raw = secret && unb64u(secret);
  if (!raw || raw.length !== 32) return null;
  return crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}

// A challenge, as the bytes a browser is asked to sign, in base64url: "add" bound to the device
// that asks, or "in"; good for CHALLENGE_MINUTES.
export async function newChallenge(key, purpose, ref, now) {
  const exp = now.getTime() + PROMPT_MS;
  const nonce = b64u(crypto.getRandomValues(new Uint8Array(16)));
  const stamped = `1.${purpose}.${purpose === "add" ? ref : "-"}.${exp}.${nonce}`;
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(stamped)));
  return b64u(enc.encode(`${stamped}.${b64u(mac)}`));
}

// What a challenge a browser sent back says, where it is one of ours whole: { purpose, ref, exp,
// nonce }; null for anything else -- another shape, or a stamp that is not ours for what it says.
export async function readChallenge(key, echoed) {
  if (!key || typeof echoed !== "string" || echoed.length > 256) return null;
  const bytes = unb64u(echoed);
  let s;
  try { s = bytes && utf8(bytes); } catch { return null; }
  const m = s && /^1\.(in|add)\.(-|[a-z2-9]{6})\.(\d{13})\.([A-Za-z0-9_-]{22})\.([A-Za-z0-9_-]{43})$/.exec(s);
  if (!m || (m[1] === "in") !== (m[2] === "-")) return null;
  const mac = unb64u(m[5]);
  if (!mac || mac.length !== 32 ||
      !await crypto.subtle.verify("HMAC", key, mac, enc.encode(s.slice(0, s.lastIndexOf("."))))) return null;
  return { purpose: m[1], ref: m[2] === "-" ? "" : m[2], exp: Number(m[3]), nonce: m[4] };
}

// The rpId every passkey is made for and signs: BENCH_RP_ID where it is set, otherwise the host
// the request came to without a leading "www.", so the site's two names share her passkeys. The
// origin allowed is the request's own, which sameSite() holds to the site's own names.
export function rpIdOf(request, env) {
  const set = String(env?.BENCH_RP_ID ?? "").trim().toLowerCase();
  return set || new URL(request.url).hostname.replace(/^www\./, "");
}
export const originOf = request => new URL(request.url).origin;

// What the page hands the browser: for signing in, a discoverable passkey of any of hers
// (allowCredentials empty); for adding, one that lives on the authenticator (residentKey
// required), the two algorithms, attestation "none", and none of hers made again.
export function requestOptions(challenge, rpId) {
  return { challenge, rpId, timeout: PROMPT_MS, userVerification: "required", allowCredentials: [] };
}

export function creationOptions(challenge, rpId, exclude) {
  return { challenge, rp: { id: rpId, name: RP_NAME },
           user: { id: b64u(enc.encode(OWNER_USER)), name: USER_WORDS, displayName: USER_WORDS },
           pubKeyCredParams: [{ type: "public-key", alg: ES256 }, { type: "public-key", alg: RS256 }],
           timeout: PROMPT_MS, attestation: "none",
           authenticatorSelection: { residentKey: "required", requireResidentKey: true, userVerification: "required" },
           excludeCredentials: exclude.map(id => ({ type: "public-key", id })) };
}

// ---- the checks ----------------------------------------------------------------------------------
// The parts every response shares, in the order checked: { c, cd, ch } or { why }.
async function common(db, body, now, origin, type, purpose) {
  const cd = unb64u(body?.clientData, 8192), c = cd && readClientData(cd);
  if (!c) return { why: "malformed" };
  if (c.type !== type) return { why: "type" };
  const ch = await readChallenge(await stampKey(db, now, false), c.challenge);
  if (!ch) return { why: "challenge" };
  if (ch.purpose !== purpose) return { why: "purpose" };
  if (!(ch.exp > now.getTime())) return { why: "expired" };
  if (c.origin !== origin) return { why: "origin" };
  if (c.crossOrigin === true) return { why: "crossorigin" };
  return { c, cd, ch };
}

const spent = async (db, nonce) => !!await db.prepare("SELECT 1 AS x FROM spent_challenges WHERE nonce = ?1").bind(nonce).first();

// ADDING ONE (navigator.credentials.create), from her device `device` signed in: { ok, credId,
// jwk, alg, count, ch } where every check holds, or { ok: false, why } naming the first that does
// not. Reads alone: nothing is written here.
export async function checkAttestation(db, { body, now, origin, rpId, device }) {
  const id = unb64u(body?.id, 1400);
  if (!id || !id.length || id.length > 1023) return { ok: false, why: "malformed" };
  const head = await common(db, body, now, origin, "webauthn.create", "add");
  if (head.why) return { ok: false, why: head.why };
  if (head.ch.ref !== device) return { ok: false, why: "device" };
  let att;
  try {
    const raw = unb64u(body?.attestation, 12000);
    att = raw && cbor(raw);
  } catch {
    att = null;
  }
  if (!(att instanceof Map) || typeof att.get("fmt") !== "string" || !(att.get("attStmt") instanceof Map) ||
      !(att.get("authData") instanceof Uint8Array)) return { ok: false, why: "malformed" };
  const ad = readAuthData(att.get("authData"));
  if (!ad) return { ok: false, why: "malformed" };
  const why = await flagsWrong(ad, rpId, true);
  if (why) return { ok: false, why };
  if (!same(ad.cred.id, id)) return { ok: false, why: "credid" };
  let key;
  try {
    key = coseToJwk(ad.cred.key);
    await importJwk(key.jwk, key.alg);
  } catch {
    return { ok: false, why: "key" };
  }
  const credId = b64u(id);
  if (await db.prepare("SELECT 1 AS x FROM passkeys WHERE credential_id = ?1").bind(credId).first())
    return { ok: false, why: "known" };
  if (await spent(db, head.ch.nonce)) return { ok: false, why: "used" };
  return { ok: true, credId, jwk: key.jwk, alg: key.alg, count: ad.count, ch: head.ch };
}

// SIGNING IN (navigator.credentials.get): { ok, passkey, count, ch } where every check holds, the
// signature too, or { ok: false, why }. Reads alone: nothing is written here.
export async function checkAssertion(db, { body, now, origin, rpId }) {
  const id = unb64u(body?.id, 1400), ad0 = unb64u(body?.authData, 4096), sig = unb64u(body?.sig, 1400);
  if (!id || !id.length || id.length > 1023 || !ad0 || !sig || !sig.length) return { ok: false, why: "malformed" };
  if (body.userHandle !== undefined && body.userHandle !== null) {
    const u = unb64u(body.userHandle, 128);
    if (!u || !same(u, enc.encode(OWNER_USER))) return { ok: false, why: "user" };
  }
  const head = await common(db, body, now, origin, "webauthn.get", "in");
  if (head.why) return { ok: false, why: head.why };
  const ad = readAuthData(ad0);
  if (!ad) return { ok: false, why: "malformed" };
  const why = await flagsWrong(ad, rpId, false);
  if (why) return { ok: false, why };
  const pk = await db.prepare(
    "SELECT id, public_key, alg, sign_count, removed_at FROM passkeys WHERE credential_id = ?1").bind(b64u(id)).first();
  if (!pk) return { ok: false, why: "unknown" };
  if (pk.removed_at) return { ok: false, why: "removed" };
  if (await spent(db, head.ch.nonce)) return { ok: false, why: "used" };
  let good = false;
  try {
    const data = new Uint8Array(ad0.length + 32);
    data.set(ad0);
    data.set(await sha256(head.cd), ad0.length);
    good = await verified(JSON.parse(pk.public_key), Number(pk.alg), sig, data);
  } catch {
    good = false;
  }
  if (!good) return { ok: false, why: "signature" };
  const kept = Number(pk.sign_count) || 0;
  if ((ad.count > 0 || kept > 0) && !(ad.count > kept)) return { ok: false, why: "count" };
  return { ok: true, passkey: pk, count: ad.count, ch: head.ch };
}

// What is wrong with authData's rpIdHash and flags, or "".
async function flagsWrong(ad, rpId, adding) {
  if (!same(ad.rpIdHash, await sha256(enc.encode(rpId)))) return "rpid";
  if (!(ad.flags & UP)) return "up";
  if (!(ad.flags & UV)) return "uv";
  if (adding ? !(ad.flags & AT) || !ad.cred : ad.flags & AT) return adding ? "at" : "flags";
  if ((ad.flags & BS) && !(ad.flags & BE)) return "flags";
  return "";
}

// ---- what is written, once everything checks ------------------------------------------------------------
// THE SIGN-IN: in one batch, the challenge spent -- where the passkey is still hers, not removed,
// with the count read, and her link still active -- then the passkey's count and last use, and the
// device made (device.js newDevice), each only where that challenge was spent by this device just
// now. { ok } or { ok: false, why: "used" | "busy" }.
export async function passkeySignIn(db, got, dev, link, now) {
  const t = iso(now), pk = got.passkey, ch = got.ch;
  const r = await db.batch([
    db.prepare("INSERT OR IGNORE INTO spent_challenges (nonce, purpose, ref, expires_at, spent_at) " +
      "SELECT ?1, 'in', ?2, ?3, ?4 WHERE EXISTS (SELECT 1 FROM passkeys WHERE id = ?5 AND removed_at IS NULL " +
      "AND sign_count = ?6) AND EXISTS (SELECT 1 FROM links WHERE id = ?7 AND role = 'owner' AND state = 'active')")
      .bind(ch.nonce, dev.id, iso(new Date(ch.exp)), t, pk.id, Number(pk.sign_count) || 0, link.id),
    db.prepare("UPDATE passkeys SET sign_count = ?1, last_at = ?2 WHERE id = ?3 AND EXISTS " +
      "(SELECT 1 FROM spent_challenges WHERE nonce = ?4 AND ref = ?5 AND spent_at = ?2)")
      .bind(got.count, t, pk.id, ch.nonce, dev.id),
    deviceInsert(db, dev, "EXISTS (SELECT 1 FROM spent_challenges WHERE nonce = ?8 AND ref = ?1 AND spent_at = ?6)",
                 ch.nonce),
  ]);
  if (r[2]?.meta?.changes) return { ok: true };
  return { ok: false, why: r[0]?.meta?.changes ? "busy" : "used" };
}

// Which cap adding one has met, and when it may be added again, or null.
export async function passkeyCapped(db, now) {
  const r = await db.prepare(
    "SELECT (SELECT COUNT(*) FROM passkeys WHERE added_at > ?1) AS h, (SELECT MIN(added_at) FROM passkeys " +
    "WHERE added_at > ?1) AS h0, (SELECT COUNT(*) FROM passkeys WHERE added_at > ?2) AS d, " +
    "(SELECT MIN(added_at) FROM passkeys WHERE added_at > ?2) AS d0")
    .bind(iso(new Date(now.getTime() - HOUR_MS)), iso(new Date(now.getTime() - DAY_MS))).first();
  if (Number(r.d) >= PASSKEY_DAY) return { why: "day", next: later(new Date(r.d0), DAY_MS) };
  if (Number(r.h) >= PASSKEY_HOUR) return { why: "hour", next: later(new Date(r.h0), HOUR_MS) };
  return null;
}

// KEEPING ONE, once its notice is sent: in one batch, its challenge spent -- by her device still
// signed in, on her owner link still active, within the caps, for a credential not kept already --
// naming the passkey this request makes, and that passkey kept where the challenge was spent for
// it just now. The name is new to each request, so two sent at once with one challenge, even from
// one device in one millisecond, keep one passkey at most. { ok, id } or { ok: false, why }.
export async function addPasskey(db, got, fam, device, now) {
  const t = iso(now), id = newId();
  const r = await db.batch([
    db.prepare("INSERT OR IGNORE INTO spent_challenges (nonce, purpose, ref, expires_at, spent_at) " +
      "SELECT ?1, 'add', ?2, ?3, ?4 WHERE EXISTS (SELECT 1 FROM devices d JOIN links l ON l.id = d.link WHERE " +
      "d.id = ?10 AND d.out_at IS NULL AND d.expires_at > ?4 AND l.role = 'owner' AND l.state = 'active') AND " +
      "NOT EXISTS (SELECT 1 FROM passkeys WHERE credential_id = ?5) AND " +
      "(SELECT COUNT(*) FROM passkeys WHERE added_at > ?6) < ?7 AND (SELECT COUNT(*) FROM passkeys WHERE added_at > ?8) < ?9")
      .bind(got.ch.nonce, id, iso(new Date(got.ch.exp)), t, got.credId,
            iso(new Date(now.getTime() - HOUR_MS)), PASSKEY_HOUR, iso(new Date(now.getTime() - DAY_MS)), PASSKEY_DAY,
            device.id),
    db.prepare("INSERT OR IGNORE INTO passkeys (id, credential_id, public_key, alg, sign_count, browser, os, added_at) " +
      "SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8 WHERE EXISTS (SELECT 1 FROM spent_challenges WHERE nonce = ?9 AND " +
      "ref = ?1 AND spent_at = ?8)")
      .bind(id, got.credId, JSON.stringify(got.jwk), got.alg, got.count, fam.browser, fam.os, t, got.ch.nonce),
  ]);
  if (r[1]?.meta?.changes) return { ok: true, id };
  if (r[0]?.meta?.changes) return { ok: false, why: "busy" };
  if (await spent(db, got.ch.nonce)) return { ok: false, why: "used" };
  if (await db.prepare("SELECT 1 AS x FROM passkeys WHERE credential_id = ?1").bind(got.credId).first())
    return { ok: false, why: "known" };
  const cap = await passkeyCapped(db, now);
  return cap ? { ok: false, ...cap } : { ok: false, why: "device" };
}

// One removed: 1, or 0 for one not there or removed already. It signs nothing in afterwards.
export async function removePasskey(db, id, now) {
  if (typeof id !== "string" || !/^[a-z2-9]{6}$/.test(id)) return 0;
  const r = await db.prepare("UPDATE passkeys SET removed_at = ?1 WHERE id = ?2 AND removed_at IS NULL")
    .bind(iso(now), id).run();
  return r?.meta?.changes ?? 0;
}

// Her passkeys, the latest added first: each in words, when it was added and last used. Never a
// key or a credential id.
export async function passkeyList(db) {
  const rows = (await db.prepare("SELECT id, browser, os, added_at, last_at FROM passkeys WHERE removed_at IS NULL " +
    "ORDER BY added_at DESC, id").all()).results || [];
  return rows.map(r => ({ id: r.id, label: deviceWords(r.browser, r.os), added_at: r.added_at, last_at: r.last_at || null }));
}

// The credential ids of her passkeys not removed: what adding one again leaves out, and whether
// signing in with one can work at all.
export async function livePasskeys(db) {
  const rows = (await db.prepare("SELECT credential_id FROM passkeys WHERE removed_at IS NULL ORDER BY added_at")
    .all()).results || [];
  return rows.map(r => r.credential_id);
}

// What is kept no longer than it is needed: a spent challenge once past its expiry, a code or a
// removed passkey once KEEP_DAYS old (device.js's, as a one-time link is kept).
export async function prunePasskeys(db, now) {
  const t = iso(now), old = iso(new Date(now.getTime() - KEEP_DAYS * DAY_MS));
  await db.batch([
    db.prepare("DELETE FROM spent_challenges WHERE expires_at < ?1").bind(t),
    db.prepare("DELETE FROM codes WHERE made_at < ?1").bind(old),
    db.prepare("DELETE FROM passkeys WHERE removed_at IS NOT NULL AND removed_at < ?1").bind(old),
  ]);
}

// ---- the notice ----------------------------------------------------------------------------------
// THE NOTICE OF A PASSKEY ADDED, to her admin address alone: what was added, from which browser and
// system, and when, and what to do if it was not her. No link at all: she opens her dashboard as
// she always does.
export function passkeyEmail({ origin, browser, os, now }) {
  const c = nhClock(now);
  const hhmm = `${String(c.hour).padStart(2, "0")}:${String(c.minute).padStart(2, "0")}`;
  const added = `${deviceWords(browser, os)}, at ${clockTime(hhmm)} on ${longDate(c.date, true)}, New Hampshire time`;
  const subject = "A passkey was added to your Granite Record dashboard";
  const head = "A passkey was added to your Granite Record dashboard, from:";
  const what = "It signs a device in to your dashboard by itself, with no link, until you remove it.";
  const notYou = "If it was not you, remove it in Devices and sign out everywhere.";
  const foot = "Granite Record is a public record of the New Hampshire General Court. This address takes no replies.";
  const text = [head, "", `  ${added}`, "", what, "", notYou, "", foot].join("\n");
  const small = `${MAIL_P};font-size:14px;color:${PALETTE.ink2}`;
  const html = mailFrame(origin,
    `<p style="${MAIL_P}">${esc(head)}</p>` +
    `<p style="${MAIL_P};padding-left:12px;border-left:3px solid ${PALETTE.rule}">${esc(added)}</p>` +
    `<p style="${MAIL_P}">${esc(what)}</p><p style="${MAIL_P}">${esc(notYou)}</p>` +
    `<p style="${small}">${esc(foot)}</p>`,
    { preheader: notYou, title: subject });
  return { subject, text, html };
}
