// GRANITE_VERSION: 2026-12-05.1
// Her passkeys, and the codes her devices signed in make (the owner, 6 December 2026: "a passkey
// alone signs a device in"): workers/bench/passkey.js, device.js's codes, functions/api/bench/
// signin.js and the passkey and code actions of functions/api/bench/device.js, on the fake D1,
// with real keys. An authenticator is stood in for as one works: an ES256 or RS256 key pair made
// in node's WebCrypto, the attestation object and authenticator data built byte by byte (a small
// CBOR encoder below), clientDataJSON as a browser writes it, and each assertion signed with the
// private key. One test for each promise: a passkey alone signs a device in, which opens her
// dashboard with no link; each check refuses, with nothing written; adding needs her device signed
// in, and a contributor's link and the manager's key can do none of it; the notice goes to
// ADMIN_EMAIL alone; a code works once, within 10 minutes, and five wrong tries void every live
// one; Sign out everywhere voids the codes and leaves the passkeys; and without ADMIN_EMAIL or
// her owner link nothing signs in. Her address is ADMIN_TEST_EMAIL, made up.

import test from "node:test";
import assert from "node:assert/strict";
import { onRequest as nextFn } from "../../functions/api/bench/next.js";
import { onRequest as adminFn } from "../../functions/api/bench/admin.js";
import { onRequest as linksFn } from "../../functions/api/bench/links.js";
import { onRequest as deviceFn } from "../../functions/api/bench/device.js";
import { onRequest as signinFn } from "../../functions/api/bench/signin.js";
import { onRequest as managerFn } from "../../functions/api/bench/manager.js";
import { activityList } from "../../workers/bench/admin.js";
import { CODE_DAY, CODE_HOUR, CODE_MINUTES, CODE_TRIES, DEVICE_COOKIE, families, newCode, newDevice, ownerLink }
  from "../../workers/bench/device.js";
import { CHALLENGE_MINUTES, PASSKEY_DAY, PASSKEY_HOUR, addPasskey, b64u, cbor, checkAssertion, checkAttestation, coseToJwk,
         derToRaw, newChallenge, passkeyEmail, passkeySignIn, readAuthData, readChallenge, removePasskey, rpIdOf, unb64u }
  from "../../workers/bench/passkey.js";
import { hashToken } from "../../workers/follow/address.js";
import { ADMIN_TEST_EMAIL, SITE, T0, addLink, addManagerKey, benchBeforePasskeys, benchBeforeSignIn, loadPack,
         makeBench, signedIn } from "./world.js";

const ROUTES = { "/api/bench/next": nextFn, "/api/bench/admin": adminFn, "/api/bench/links": linksFn,
                 "/api/bench/device": deviceFn, "/api/bench/signin": signinFn };
const FIREFOX = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0";
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) " +
  "Version/18.1 Mobile/15E148 Safari/604.1";
const RP = new URL(SITE).hostname;
const UP = 0x01, UV = 0x04, BE = 0x08, BS = 0x10, AT = 0x40;
const enc = s => new TextEncoder().encode(s);
const sha = async b => new Uint8Array(await crypto.subtle.digest("SHA-256", b));
const cat = (...parts) => {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) { out.set(p, at); at += p.length; }
  return out;
};
const u16 = n => new Uint8Array([n >> 8, n & 255]);
const u32 = n => new Uint8Array([(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255]);

// ---- an authenticator, stood in for ------------------------------------------------------------------
// CBOR as an authenticator writes it: definite lengths, the shortest head for each.
function cborEnc(v) {
  const out = [];
  const head = (major, n) => {
    if (n < 24) out.push((major << 5) | n);
    else if (n < 0x100) out.push((major << 5) | 24, n);
    else if (n < 0x10000) out.push((major << 5) | 25, n >> 8, n & 255);
    else out.push((major << 5) | 26, (n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255);
  };
  const put = x => {
    if (typeof x === "number") { if (x >= 0) head(0, x); else head(1, -1 - x); }
    else if (typeof x === "string") { const b = enc(x); head(3, b.length); out.push(...b); }
    else if (x instanceof Uint8Array) { head(2, x.length); out.push(...x); }
    else if (Array.isArray(x)) { head(4, x.length); x.forEach(put); }
    else if (x instanceof Map) { head(5, x.size); for (const [k, y] of x) { put(k); put(y); } }
    else if (x === false) out.push(0xf4);
    else if (x === true) out.push(0xf5);
    else if (x === null) out.push(0xf6);
    else throw new Error(`cborEnc: ${typeof x}`);
  };
  put(v);
  return new Uint8Array(out);
}

// An ECDSA signature as an authenticator sends it: DER, each INTEGER with a leading 0 where its
// top bit is set.
function rawToDer(raw) {
  const int = b => {
    let i = 0;
    while (i < b.length - 1 && b[i] === 0) i++;
    let v = b.slice(i);
    if (v[0] & 0x80) v = cat(new Uint8Array([0]), v);
    return cat(new Uint8Array([2, v.length]), v);
  };
  const r = int(raw.slice(0, 32)), s = int(raw.slice(32));
  return cat(new Uint8Array([0x30, r.length + s.length]), r, s);
}

// A key pair of its algorithm, a credential id, and -- for one that keeps a sign count -- the
// count; a synced passkey reports 0 every time.
async function authenticator(alg = -7, { counter = false } = {}) {
  const pair = alg === -7
    ? await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"])
    : await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048,
                                        publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
  const jwk = await crypto.subtle.exportKey("jwk", pair.publicKey);
  const cose = alg === -7 ? new Map([[1, 2], [3, -7], [-1, 1], [-2, unb64u(jwk.x)], [-3, unb64u(jwk.y)]])
                          : new Map([[1, 3], [3, -257], [-1, unb64u(jwk.n)], [-2, unb64u(jwk.e)]]);
  return { alg, pair, cose, id: crypto.getRandomValues(new Uint8Array(32)), count: 0, counter };
}

async function authData({ rpId = RP, flags = UP | UV, count = 0, cred = null, ext = null }) {
  const parts = [await sha(enc(rpId)), new Uint8Array([flags]), u32(count)];
  if (cred) parts.push(new Uint8Array(16), u16(cred.id.length), cred.id, cborEnc(cred.cose));
  if (ext) parts.push(cborEnc(ext));
  return cat(...parts);
}

const clientData = ({ type, challenge, origin = SITE, crossOrigin = false }) =>
  enc(JSON.stringify({ type, challenge, origin, crossOrigin }));

async function sign(a, data) {
  return a.alg === -7
    ? rawToDer(new Uint8Array(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, a.pair.privateKey, data)))
    : new Uint8Array(await crypto.subtle.sign({ name: "RSASSA-PKCS1-v1_5" }, a.pair.privateKey, data));
}

// navigator.credentials.create, given what the bench sent: the body her page posts. `o` changes
// one thing, as an attacker or a broken authenticator would.
async function create(a, options, o = {}) {
  const cd = clientData({ type: o.type ?? "webauthn.create", challenge: "challenge" in o ? o.challenge : options.challenge,
                          origin: o.origin, crossOrigin: o.crossOrigin });
  const ad = await authData({ rpId: o.rpId ?? options.rp.id, flags: o.flags ?? (UP | UV | AT), count: 0,
                              cred: o.flags !== undefined && !(o.flags & AT) ? null : { id: o.credId ?? a.id, cose: o.cose ?? a.cose } });
  const att = cborEnc(new Map([["fmt", o.fmt ?? "none"], ["attStmt", new Map()], ["authData", ad]]));
  return { action: "passkey.add", id: b64u(o.id ?? a.id), clientData: b64u(cd), attestation: b64u(att) };
}

// navigator.credentials.get: the body the page posts.
async function get(a, options, o = {}) {
  if (a.counter) a.count++;
  const cd = clientData({ type: o.type ?? "webauthn.get", challenge: "challenge" in o ? o.challenge : options.challenge,
                          origin: o.origin, crossOrigin: o.crossOrigin });
  const ad = await authData({ rpId: o.rpId ?? options.rpId, flags: o.flags ?? (UP | UV),
                              count: o.count ?? (a.counter ? a.count : 0), cred: o.cred, ext: o.ext });
  const data = cat(ad, await sha(cd));
  const sig = o.badSig ? await sign(a, cat(data, new Uint8Array([1]))) : await sign(o.signer ?? a, data);
  return { action: "passkey", id: b64u(o.id ?? a.id), clientData: b64u(cd), authData: b64u(ad), sig: b64u(sig),
           userHandle: o.userHandle === undefined ? b64u(enc("granite-record-owner")) : o.userHandle };
}

// ---- the bench, and browsers -----------------------------------------------------------------------
function captureConsole() {
  const lines = [], saved = {};
  for (const m of ["log", "info", "warn", "error", "debug"]) {
    saved[m] = console[m];
    console[m] = (...x) => lines.push(x.map(String).join(" "));
  }
  return { lines, restore() { Object.assign(console, saved); } };
}

// Resend, stood in for: every email kept here, and nothing sent anywhere.
function mailbox() {
  const box = { mails: [], asked: [], status: 200, saved: globalThis.fetch };
  globalThis.fetch = async (input, init) => {
    const req = new Request(input, init);
    box.asked.push(req.url);
    if (req.url !== "https://api.resend.com/emails") return new Response("not here", { status: 404 });
    const body = await req.json();
    if (box.status !== 200) return new Response("{}", { status: box.status });
    box.mails.push({ ...body, key: req.headers.get("Idempotency-Key") });
    return Response.json({ id: `email-${box.mails.length}` });
  };
  box.restore = () => { globalThis.fetch = box.saved; };
  return box;
}

async function world({ d1 = makeBench(), email = ADMIN_TEST_EMAIL } = {}) {
  await loadPack(d1, { topics: 4 });
  const owner = await addLink(d1, { id: "owner2", name: "You", role: "owner" });
  const sam = await addLink(d1, { id: "sam234", name: "Sam" });
  const w = { d1, owner, sam, now: new Date(T0), logs: captureConsole(), box: mailbox(), seen: [] };
  w.env = { BENCH_DB: d1, REPORT_ORIGINS: "graniterecord.org", CLOCK: () => w.now.getTime(),
            RESEND_API_KEY: "test-not-a-key", MAIL_FROM: "Granite Record <updates@example.com>",
            ...(email === null ? {} : { ADMIN_EMAIL: email }) };
  w.later = s => { w.now = new Date(w.now.getTime() + s * 1000); };
  w.call = async (path, body, { cookie = "", agent = FIREFOX, method = "POST", headers = {} } = {}) => {
    const req = new Request(SITE + path, { method, headers: { "Content-Type": "application/json", Origin: SITE,
      "Sec-Fetch-Site": "same-origin", "User-Agent": agent, ...(cookie ? { Cookie: cookie } : {}), ...headers },
      ...(method === "POST" ? { body: JSON.stringify(body ?? {}) } : {}) });
    const res = await ROUTES[path]({ request: req, env: w.env });
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch { /* not JSON */ }
    const r = { status: res.status, text, data, cookies: res.headers.getSetCookie() };
    w.seen.push(text, ...r.cookies);
    return r;
  };
  // A BROWSER: its cookies kept as a browser keeps them, each sent on its own Path alone.
  w.browser = (agent = FIREFOX) => {
    const jar = new Map();
    const b = { jar };
    b.set = (name, value, path = "/api/bench") => jar.set(name, { value, path });
    b.call = async (path, body, o = {}) => {
      const cookie = [...jar].filter(([, c]) => path === c.path || path.startsWith(c.path + "/"))
        .map(([k, c]) => `${k}=${c.value}`).join("; ");
      const r = await w.call(path, body, { cookie, agent, ...o });
      for (const line of r.cookies) {
        const [nv, ...attrs] = line.split(";").map(s => s.trim());
        const i = nv.indexOf("="), name = nv.slice(0, i), value = nv.slice(i + 1);
        const at = attrs.find(x => /^path=/i.test(x)), age = attrs.find(x => /^max-age=/i.test(x));
        if (!value || (age && Number(age.slice(8)) <= 0)) jar.delete(name);
        else jar.set(name, { value, path: at ? at.slice(5) : path });
      }
      return r;
    };
    return b;
  };
  // HER LAPTOP, signed in by her link and an email (world.js signedIn), with no link sent after.
  w.laptop = async (id = "lap234", agent = FIREFOX) => {
    const b = w.browser(agent);
    b.set(DEVICE_COOKIE, (await signedIn(d1, owner, { id, at: iso(w.now) })).token);
    b.id = id;
    return b;
  };
  w.addPasskey = async (b, a) => {
    const o = await b.call("/api/bench/device", { action: "passkey.options" });
    assert.equal(o.status, 200, JSON.stringify(o.data));
    const r = await b.call("/api/bench/device", await create(a, o.data.options));
    assert.equal(r.status, 200, `adding: ${JSON.stringify(r.data)} ${w.logs.lines.slice(-2)}`);
    return r;
  };
  w.options = async b => {
    const o = await b.call("/api/bench/signin", { action: "options" });
    assert.equal(o.status, 200, JSON.stringify(o.data));
    return o.data.options;
  };
  w.passkeyIn = async (b, a, o = {}) => b.call("/api/bench/signin", await get(a, await w.options(b), o));
  w.close = () => { w.logs.restore(); w.box.restore(); };
  return w;
}

const iso = d => d.toISOString();
// Everything the database holds, but when a device was last seen, which any call of hers writes
// every five minutes.
const held = d1 => JSON.stringify(d1.tables().map(t => [t, d1.rows(t).map(r => (t === "devices" ? { ...r, last_at: "" } : r))]));
// What was written since the `n`th statement: anything but a read, and the gate's last-seen.
const writes = (d1, n) => d1.prepared.slice(n).filter(s => !/^\s*SELECT\b/i.test(s) && !/^UPDATE devices SET last_at/.test(s));

// ---- the promises ---------------------------------------------------------------------------------
test("a passkey alone signs a device in, which then opens her dashboard with no link: ES256 and RS256", async () => {
  for (const alg of [-7, -257]) {
    const w = await world();
    try {
      const laptop = await w.laptop(), a = await authenticator(alg);
      const added = await w.addPasskey(laptop, a);
      assert.deepEqual(added.data.passkeys.map(p => [p.label, p.added_at, p.last_at]), [["Firefox on Windows", T0, null]]);
      const kept = w.d1.rows("passkeys")[0];
      assert.deepEqual([kept.alg, kept.sign_count, kept.credential_id, kept.removed_at], [alg, 0, b64u(a.id), null]);
      assert.deepEqual(Object.keys(JSON.parse(kept.public_key)).sort(), alg === -7 ? ["crv", "kty", "x", "y"] : ["e", "kty", "n"]);
      // Her phone: nothing of hers before; a passkey, and then hers with no link at all.
      const phone = w.browser(IPHONE);
      assert.equal((await phone.call("/api/bench/next", { queue: "topic" })).status, 404, "not signed in: the 404");
      w.later(60);
      const asked = await w.options(phone);
      assert.deepEqual({ ...asked, challenge: typeof asked.challenge },
                       { challenge: "string", rpId: RP, timeout: 300000, userVerification: "required", allowCredentials: [] },
                       "any passkey of hers on this site, with the device's own lock");
      const r = await w.passkeyIn(phone, a);
      assert.deepEqual([r.status, r.data], [200, { signed: true, device: "Safari on iPhone" }], w.logs.lines.slice(-3).join("; "));
      assert.equal(r.cookies.length, 1);
      assert.match(r.cookies[0], new RegExp(`^${DEVICE_COOKIE}=[A-Za-z0-9_-]{43}; Path=/api/bench; Max-Age=2592000; ` +
                                           "HttpOnly; Secure; SameSite=Strict$"));
      const next = await phone.call("/api/bench/next", { queue: "topic" });
      assert.deepEqual([next.status, next.data.role], [200, "owner"], "her dashboard, with no link");
      assert.equal((await phone.call("/api/bench/admin", { action: "home" })).status, 200);
      const list = await phone.call("/api/bench/device", { action: "list" });
      assert.deepEqual(list.data.devices.map(d => [d.label, !!d.this]), [["Safari on iPhone", true], ["Firefox on Windows", false]]);
      assert.deepEqual(list.data.passkeys.map(p => [p.label, p.last_at]), [["Firefox on Windows", iso(w.now)]]);
      // The device is the same row a confirmed email makes: bound to her owner link, for 30 days.
      const dev = w.d1.rows("devices").find(d => d.browser === "Safari");
      assert.deepEqual([dev.link, dev.os, dev.signed_in_at, dev.expires_at, dev.out_at],
                       ["owner2", "iPhone", iso(w.now), new Date(w.now.getTime() + 30 * 86400000).toISOString(), null]);
      // Its challenge spent once, and Activity saying which way it signed in.
      assert.deepEqual(w.d1.rows("spent_challenges").map(s => [s.purpose, s.ref]), [["add", kept.id], ["in", dev.id]]);
      const acts = (await activityList(w.d1)).rows.map(x => [x.what, x.label]);
      assert.deepEqual(acts.filter(x => /^(device\.passkey|passkey\.add)$/.test(x[0])),
                       [["device.passkey", "Safari on iPhone"], ["passkey.add", "Firefox on Windows"]]);
      assert.ok(w.logs.lines.includes("bench signin.passkey"));
    } finally { w.close(); }
  }
});

test("signing in is refused, and nothing written, for each check of a passkey's response", async () => {
  const w = await world();
  try {
    const laptop = await w.laptop(), a = await authenticator(-7), counted = await authenticator(-257, { counter: true });
    const other = await authenticator(-7), gone = await authenticator(-7);
    for (const x of [a, counted, gone]) { await w.addPasskey(laptop, x); w.later(1); }
    // A passkey removed in Devices.
    const goneId = w.d1.rows("passkeys").find(p => p.credential_id === b64u(gone.id)).id;
    assert.equal((await laptop.call("/api/bench/device", { action: "passkey.remove", id: goneId })).status, 200);
    // A count that grows signs in; afterwards it is 1.
    assert.equal((await w.passkeyIn(w.browser(IPHONE), counted)).status, 200);
    // A challenge made for adding, under another key, and one changed after it was stamped.
    const addOpts = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    const foreign = await newChallenge(await crypto.subtle.generateKey({ name: "HMAC", hash: "SHA-256" }, false, ["sign"]),
                                       "in", "", w.now);
    const tamper = (ch, f) => b64u(enc(f(new TextDecoder().decode(unb64u(ch)))));
    // A response signed in once, sent again.
    const spentPhone = w.browser(IPHONE), opts0 = await w.options(spentPhone), once = await get(a, opts0);
    assert.equal((await spentPhone.call("/api/bench/signin", once)).status, 200);
    const cases = [
      ["origin", a, { origin: "https://evil.example" }],
      ["origin", a, { origin: "https://www.graniterecord.org" }],     // the site's other name: not this request's own
      ["origin", a, { origin: "http://graniterecord.org" }],
      ["rpid", a, { rpId: "evil.example" }],
      ["rpid", a, { rpId: "www.graniterecord.org" }],
      ["type", a, { type: "webauthn.create" }],
      ["crossorigin", a, { crossOrigin: true }],
      ["uv", a, { flags: UP }],
      ["up", a, { flags: UV }],
      ["flags", a, { flags: UP | UV | BS }],
      ["flags", a, { flags: UP | UV | AT, cred: { id: a.id, cose: a.cose } }],    // a credential made, in a sign-in
      ["signature", a, { badSig: true }],
      ["signature", a, { signer: other }],
      ["unknown", other, {}],
      ["user", a, { userHandle: b64u(enc("someone-else")) }],
      ["removed", gone, {}],
      ["count", counted, { count: 1 }],                                // the same as kept
      ["count", counted, { count: 0 }],                                // gone back to 0
      ["purpose", a, { challenge: addOpts.challenge }],
      ["challenge", a, { challenge: foreign }],
      ["challenge", a, { challenge: "x" + "A".repeat(40) }],
      ["challenge", a, { challenge: null }],
      ["challenge", a, { challenge: "" }],
      ["challenge", a, { challenge: 5 }],
      ["challenge", a, { challengeFrom: ch => tamper(ch, s => s.replace(/\.(\d{13})\./, (m, e) => `.${Number(e) + 60000}.`)) }],
      ["challenge", a, { challengeFrom: ch => tamper(ch, s => s.slice(0, -2) + (s.at(-2) === "A" ? "BA" : "AA")) }],
      ["challenge", a, { challengeFrom: ch => tamper(ch, s => s.replace("1.in.-.", "1.add.lap234.")) }],
      ["used", a, { replay: once }],
      ["expired", a, { wait: CHALLENGE_MINUTES * 60 + 1 }],
    ];
    for (const [why, who, o] of cases) {
      const phone = w.browser(IPHONE);
      const opts = await w.options(phone);
      if (o.wait) w.later(o.wait);
      const body = o.replay ?? await get(who, opts, { ...o, ...(o.challengeFrom ? { challenge: o.challengeFrom(opts.challenge) } : {}) });
      const before = held(w.d1), n = w.d1.prepared.length, logged = w.logs.lines.length;
      const r = await phone.call("/api/bench/signin", body);
      const label = `${why} ${JSON.stringify(o).slice(0, 80)}`;
      assert.deepEqual([r.status, r.data, r.cookies], [401, { why: "passkey" }, []], label);
      assert.deepEqual(w.logs.lines.slice(logged), [`bench signin.passkey.${why}`], label);
      assert.deepEqual(writes(w.d1, n), [], `${label}: a statement that writes`);
      assert.equal(held(w.d1), before, `${label}: the database changed`);
      assert.equal((await phone.call("/api/bench/next", { queue: "topic" })).status, 404, `${label}: signed in`);
      if (o.wait) w.later(-o.wait);
    }
    // Malformed: not base64url, cut short, or no signature at all.
    for (const change of [{ sig: "" }, { authData: "AAAA" }, { clientData: "!!" }, { id: "" }]) {
      const phone = w.browser(IPHONE), body = { ...await get(a, await w.options(phone)), ...change };
      const before = held(w.d1);
      assert.deepEqual([(await phone.call("/api/bench/signin", body)).data], [{ why: "passkey" }]);
      assert.equal(w.logs.lines.at(-1), "bench signin.passkey.malformed", JSON.stringify(change));
      assert.equal(held(w.d1), before);
    }
    // The count kept is what grew it, and a count that grows again signs in.
    assert.equal(w.d1.rows("passkeys").find(p => p.credential_id === b64u(counted.id)).sign_count, 1);
    assert.equal((await w.passkeyIn(w.browser(IPHONE), counted, { count: 7 })).status, 200);
    assert.equal(w.d1.rows("passkeys").find(p => p.credential_id === b64u(counted.id)).sign_count, 7);
    // Extensions an authenticator adds (ED, and a CBOR map after the rest), and BS beside BE, sign in.
    const ext = new Map([["credProtect", 2]]);
    assert.equal((await w.passkeyIn(w.browser(IPHONE), a, { flags: UP | UV | BE | BS | 0x80, ext })).status, 200);
    // ED with nothing after it, or something not a map, is not read.
    for (const bad of [{ flags: UP | UV | 0x80 }, { flags: UP | UV | 0x80, ext: [1] }, { flags: UP | UV, ext }]) {
      const phone = w.browser(IPHONE);
      assert.deepEqual((await phone.call("/api/bench/signin", await get(a, await w.options(phone), bad))).data, { why: "passkey" });
      assert.equal(w.logs.lines.at(-1), "bench signin.passkey.malformed", JSON.stringify(bad));
    }
  } finally { w.close(); }
});

test("adding a passkey needs her device signed in, its own challenge and every check of the attestation; a contributor's link and the manager's key can do none of it", async () => {
  const w = await world();
  try {
    const a = await authenticator(-7);
    // No device and no link, her link on a device not signed in, a contributor's link.
    const bare = w.browser();
    for (const action of ["passkey.options", "passkey.add", "passkey.remove", "code"]) {
      assert.equal((await bare.call("/api/bench/device", { action })).status, 404, `${action}: no link, no device`);
      assert.deepEqual((await bare.call("/api/bench/device", { t: w.owner.token, action })).data, { why: "device" }, action);
      assert.equal((await bare.call("/api/bench/device", { t: w.sam.token, action })).status, 404, `${action}: a contributor's`);
    }
    // The manager's key: not a link on her routes, and no such action on its own.
    const mk = await addManagerKey(w.d1);
    const auth = { Authorization: `Bearer ${mk.key}` };
    for (const action of ["passkey.options", "passkey.add", "code"]) {
      assert.equal((await bare.call("/api/bench/device", { action }, { headers: auth })).status, 404, `${action}: the key`);
      assert.equal((await bare.call("/api/bench/device", { t: mk.key, action })).status, 404, `${action}: the key as a link`);
      const res = await managerFn({ env: w.env, request: new Request(`${SITE}/api/bench/manager`, { method: "POST",
        headers: { "Content-Type": "application/json", ...auth }, body: JSON.stringify({ action }) }) });
      assert.equal(res.status, 400, `${action}: the manager's own route has no such action`);
    }
    const signs = await bare.call("/api/bench/signin", { action: "code", code: "12345678" }, { headers: auth });
    assert.deepEqual([signs.status, signs.cookies], [401, []], "the key signs nothing in");
    assert.deepEqual([w.d1.rows("passkeys"), w.d1.rows("stamp_key"), w.box.mails], [[], [], []]);
    // Signed in: each check of the attestation refuses, and nothing is written or sent.
    const laptop = await w.laptop(), second = await w.laptop("sec234");
    const opts = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    assert.deepEqual([opts.rp, opts.user, opts.attestation, opts.authenticatorSelection, opts.pubKeyCredParams.map(p => p.alg),
                      opts.excludeCredentials, opts.timeout],
                     [{ id: RP, name: "Granite Record" }, { id: b64u(enc("granite-record-owner")), name: "Granite Record dashboard",
                       displayName: "Granite Record dashboard" }, "none",
                      { residentKey: "required", requireResidentKey: true, userVerification: "required" }, [-7, -257], [], 300000]);
    const none = await w.browser().call("/api/bench/signin", { action: "options" });
    assert.deepEqual([none.status, none.data], [409, { why: "none" }], "no passkey yet, so nothing to sign in with");
    const ed = new Map([[1, 1], [3, -8], [-1, 6], [-2, new Uint8Array(32)]]);   // EdDSA, not asked for
    const p384 = new Map([[1, 2], [3, -7], [-1, 2], [-2, new Uint8Array(48)], [-3, new Uint8Array(48)]]);
    const offCurve = new Map([[1, 2], [3, -7], [-1, 1], [-2, new Uint8Array(32).fill(1)], [-3, new Uint8Array(32).fill(2)]]);
    const cases = [
      ["type", laptop, { type: "webauthn.get" }],
      ["origin", laptop, { origin: "https://evil.example" }],
      ["crossorigin", laptop, { crossOrigin: true }],
      ["rpid", laptop, { rpId: "evil.example" }],
      ["up", laptop, { flags: UV | AT }],
      ["uv", laptop, { flags: UP | AT }],
      ["at", laptop, { flags: UP | UV }],
      ["flags", laptop, { flags: UP | UV | AT | BS }],
      ["credid", laptop, { id: crypto.getRandomValues(new Uint8Array(32)) }],
      ["key", laptop, { cose: ed }],
      ["key", laptop, { cose: p384 }],
      ["key", laptop, { cose: offCurve }],
      ["device", second, {}],                                           // the laptop's challenge, from another device
      ["challenge", laptop, { challenge: b64u(enc("1.add.lap234.9999999999999.AAAAAAAAAAAAAAAAAAAAAA." + "A".repeat(43))) }],
      ["expired", laptop, { wait: CHALLENGE_MINUTES * 60 + 1 }],
    ];
    for (const [why, b, o] of cases) {
      const fresh = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
      if (o.wait) w.later(o.wait);
      const before = held(w.d1), n = w.d1.prepared.length, logged = w.logs.lines.length;
      const r = await b.call("/api/bench/device", await create(a, fresh, o));
      assert.deepEqual([r.status, r.data], [409, { why: "passkey" }], why);
      assert.deepEqual(w.logs.lines.slice(logged), [`bench device.passkey.${why}`], why);
      assert.deepEqual(writes(w.d1, n), [], `${why}: a statement that writes`);
      assert.equal(held(w.d1), before, `${why}: the database changed`);
      if (o.wait) w.later(-o.wait);
    }
    // A challenge made for signing in cannot add one; first a passkey, so that one can be had.
    const once = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    assert.equal((await laptop.call("/api/bench/device", await create(a, once))).status, 200);
    // Its challenge, spent, adds no other.
    const spentBefore = held(w.d1);
    assert.deepEqual((await laptop.call("/api/bench/device", await create(await authenticator(-7), once))).data, { why: "passkey" });
    assert.deepEqual([w.logs.lines.at(-1), held(w.d1) === spentBefore], ["bench device.passkey.used", true]);
    const b2 = await authenticator(-7);
    const inOpts = await w.options(w.browser());
    const before = held(w.d1);
    const r = await laptop.call("/api/bench/device", await create(b2, { ...opts, challenge: inOpts.challenge }));
    assert.deepEqual([r.data, w.logs.lines.at(-1), held(w.d1) === before], [{ why: "passkey" }, "bench device.passkey.purpose", true]);
    // The same passkey again: left out of the options, and refused if sent all the same.
    const again = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    assert.deepEqual(again.excludeCredentials, [{ type: "public-key", id: b64u(a.id) }]);
    assert.deepEqual((await laptop.call("/api/bench/device", await create(a, again))).data, { why: "passkey" });
    assert.equal(w.logs.lines.at(-1), "bench device.passkey.known");
    assert.equal(w.d1.rows("passkeys").length, 1);
    assert.equal(w.box.mails.length, 1, "one notice, for the one kept");
    // Signed out: nothing more.
    await laptop.call("/api/bench/device", { action: "outall" });
    assert.equal((await laptop.call("/api/bench/device", { action: "passkey.options" })).status, 404);
  } finally { w.close(); }
});

test("the notice goes to her admin address alone, before a passkey is kept, and no address is in any answer, page, log line or row", async () => {
  const w = await world();
  try {
    const laptop = await w.laptop(), a = await authenticator(-7);
    // The notice could not be sent: nothing kept, and said.
    w.box.status = 422;
    const opts = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    const failed = await laptop.call("/api/bench/device", await create(a, opts));
    assert.deepEqual([failed.status, failed.data], [502, { why: "mail" }]);
    assert.deepEqual([w.d1.rows("passkeys"), w.d1.rows("spent_challenges")], [[], []], "nothing kept without its notice");
    assert.ok(w.logs.lines.includes("bench device.mail.refused.422"));
    // Sent: one email, to her admin address alone, before the passkey is kept.
    w.box.status = 200;
    await w.addPasskey(laptop, a);
    const mail = w.box.mails.at(-1);
    assert.deepEqual(mail.to, [ADMIN_TEST_EMAIL]);
    assert.equal(mail.subject, "A passkey was added to your Granite Record dashboard");
    assert.match(mail.text, /Firefox on Windows, at 10:00 a\.m\. on (Friday, )?November 20(, 2026)?, New Hampshire time/);
    assert.match(mail.text, /If it was not you, remove it in Devices and sign out everywhere\./);
    assert.match(mail.key, /^bench-passkey-[A-Za-z0-9_-]{22}$/);
    assert.doesNotMatch(mail.html, /<a\b[^>]*href="[^"]*bench/, "no link to the bench in the notice");
    // Then everything else: a sign-in, a code, Activity, the list.
    const phone = w.browser(IPHONE);
    await w.passkeyIn(phone, a);
    const c = (await laptop.call("/api/bench/device", { action: "code" })).data.code;
    await w.browser().call("/api/bench/signin", { action: "code", code: c });
    await phone.call("/api/bench/device", { action: "list" });
    await phone.call("/api/bench/admin", { action: "activity" });
    const everything = [...w.seen, ...w.logs.lines, ...w.d1.everyCell(), ...w.box.mails.map(m => m.subject + m.text + m.html)].join("\n");
    assert.ok(!everything.includes(ADMIN_TEST_EMAIL), "her address, anywhere but the email's To");
    assert.doesNotMatch(everything, /@example\.test/);
    for (const line of w.logs.lines) assert.match(line, /^bench [A-Za-z0-9_.?-]+( \d+)?$/, line);
    const cells = w.d1.everyCell();
    assert.ok(cells.every(x => !x.includes("Mozilla")), "the browser's own string is never kept");
    assert.ok(cells.every(x => !x.includes(c)), "the code: its SHA-256 alone");
    assert.ok(cells.includes(await hashToken(c)));
    assert.ok(!cells.some(x => /Granite Record dashboard|granite-record-owner/.test(x)), "no user name kept");
  } finally { w.close(); }
});

test("a code works once, within 10 minutes; five wrong tries void every live code; a device not signed in cannot make one", async () => {
  const w = await world();
  try {
    assert.deepEqual([CODE_MINUTES, CODE_TRIES, CODE_HOUR, CODE_DAY], [10, 5, 5, 20]);
    const laptop = await w.laptop();
    const make = async () => {
      const r = await laptop.call("/api/bench/device", { action: "code" });
      assert.equal(r.status, 200, JSON.stringify(r.data));
      return r.data;
    };
    const tryCode = (b, code) => b.call("/api/bench/signin", { action: "code", code });
    const wrong = c => String((Number(c) + 1) % 100000000).padStart(8, "0");
    // Made, shown once with its 10 minutes, and kept as its SHA-256 alone.
    const one = await make();
    assert.match(one.code, /^\d{8}$/);
    assert.deepEqual([one.expires, one.now, one.minutes], [new Date(w.now.getTime() + 600000).toISOString(), T0, 10]);
    assert.deepEqual(w.d1.rows("codes").map(x => [x.code_hash, x.made_by, x.link, x.misses]),
                     [[await hashToken(one.code), "lap234", "owner2", 0]]);
    // Typed on her phone, with the space the page shows: signed in, and hers with no link.
    const phone = w.browser(IPHONE);
    const r = await tryCode(phone, `${one.code.slice(0, 4)} ${one.code.slice(4)}`);
    assert.deepEqual([r.status, r.data], [200, { signed: true, device: "Safari on iPhone" }]);
    assert.equal((await phone.call("/api/bench/next", { queue: "topic" })).data.role, "owner");
    // Once: the same code again signs nothing in.
    const other = w.browser();
    assert.deepEqual((await tryCode(other, one.code)).data, { why: "code" });
    // Within 10 minutes: one a moment past them signs nothing in.
    const late = await make();
    w.later(CODE_MINUTES * 60);
    assert.deepEqual((await tryCode(other, late.code)).data, { why: "code" }, "at 10 minutes, run out");
    // Four wrong tries are not five: the code still works.
    const four = await make();
    for (let i = 0; i < CODE_TRIES - 1; i++) assert.equal((await tryCode(other, wrong(four.code))).status, 401);
    assert.equal((await tryCode(other, four.code)).status, 200);
    // Five wrong tries, counted across every live code, void them all.
    const x = await make(), y = await make(), stranger = w.browser();
    for (let i = 0; i < CODE_TRIES; i++) assert.equal((await tryCode(stranger, "00000000" === x.code ? "11111111" : "00000000")).status, 401);
    assert.ok(w.logs.lines.includes("bench signin.code.voided 2"), w.logs.lines.slice(-4).join("; "));
    for (const c of [x, y]) assert.deepEqual((await tryCode(other, c.code)).data, { why: "code" }, "voided");
    // A try when no code is live writes nothing.
    w.later(CODE_MINUTES * 60);
    const before = held(w.d1);
    for (const c of ["12345678", x.code]) assert.equal((await tryCode(stranger, c)).status, 401);
    assert.equal(held(w.d1), before, "a try with no code live wrote something");
    // Not eight digits: refused before anything is asked of the database.
    const n = w.d1.prepared.length;
    for (const c of ["1234567", "123456789", "abcdefgh", 12345678, "", null])
      assert.deepEqual((await tryCode(stranger, c)).data, { why: "bad" }, String(c));
    assert.equal(w.d1.prepared.slice(n).filter(s => /codes/.test(s)).length, 0);
    // A device not signed in cannot make one: no device, her link alone, a device signed out, a contributor's.
    assert.equal((await w.browser().call("/api/bench/device", { action: "code" })).status, 404);
    assert.deepEqual((await w.browser().call("/api/bench/device", { t: w.owner.token, action: "code" })).data, { why: "device" });
    assert.equal((await w.browser().call("/api/bench/device", { t: w.sam.token, action: "code" })).status, 404);
    const out = await w.laptop("out234");
    await out.call("/api/bench/device", { action: "out", id: "out234" });
    assert.equal((await out.call("/api/bench/device", { action: "code" })).status, 404);
    // Five an hour, and said when another can be made; twenty a day.
    w.later(3600);
    for (let i = 0; i < CODE_HOUR; i++) await make();
    const capped = await laptop.call("/api/bench/device", { action: "code" });
    assert.deepEqual([capped.status, capped.data.why], [429, "hour"]);
    assert.ok(capped.data.next > iso(w.now));
    // Every code made today counts, used, run out or voided: made an hour apart up to twenty, and
    // then none, even in an hour of its own.
    while (w.d1.rows("codes").length < CODE_DAY) {
      w.later(3601);
      for (let i = 0; i < CODE_HOUR && w.d1.rows("codes").length < CODE_DAY; i++) await make();
    }
    w.later(3601);
    const day = await laptop.call("/api/bench/device", { action: "code" });
    assert.deepEqual([day.status, day.data.why, day.data.next], [429, "day", new Date(new Date(T0).getTime() + 86400000).toISOString()]);
    assert.equal(w.d1.rows("codes").length, CODE_DAY);
    // Activity: which way each device signed in, and the codes made.
    const acts = (await activityList(w.d1)).rows;
    assert.deepEqual(acts.filter(a => a.what === "device.code").map(a => a.label), ["Firefox on Windows", "Safari on iPhone"]);
    assert.ok(acts.filter(a => a.what === "code.make").length >= 2);
  } finally { w.close(); }
});

test("what keeps a passkey or signs a device in checks again what was read: two sent at once, or a passkey removed, a count moved, a device signed out or her link turned off in between, keep nothing", async () => {
  const w = await world();
  try {
    const laptop = await w.laptop(), a = await authenticator(-7), counted = await authenticator(-257, { counter: true });
    const fam = families(FIREFOX), dev = { id: laptop.id };
    const checkAdd = body => checkAttestation(w.d1, { body, now: w.now, origin: SITE, rpId: RP, device: laptop.id });
    const addOpts = async () => (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    const live = () => w.d1.rows("passkeys").map(p => p.credential_id);
    // ADDING. One challenge sent twice at once from her one device, in one millisecond, with two
    // credentials and then with one: both pass the checks, which only read, and one is kept.
    const o1 = await addOpts(), b = await authenticator(-7);
    const [x1, x2] = [await checkAdd(await create(a, o1)), await checkAdd(await create(b, o1))];
    assert.ok(x1.ok && x2.ok, "both pass the checks");
    assert.equal((await addPasskey(w.d1, x1, fam, dev, w.now)).ok, true);
    assert.deepEqual(await addPasskey(w.d1, x2, fam, dev, w.now), { ok: false, why: "used" });
    const o2 = await addOpts();
    const [y1, y2] = [await checkAdd(await create(counted, o2)), await checkAdd(await create(counted, o2))];
    assert.ok(y1.ok && y2.ok);
    assert.equal((await addPasskey(w.d1, y1, fam, dev, w.now)).ok, true);
    assert.deepEqual(await addPasskey(w.d1, y2, fam, dev, w.now), { ok: false, why: "used" });
    assert.deepEqual(live(), [b64u(a.id), b64u(counted.id)]);
    // Her device signed out, or her link turned off, between the checks and the keeping: none kept.
    for (const [off, on] of [["UPDATE devices SET out_at = '2026-11-20T15:00:00.000Z' WHERE id = 'lap234'",
                              "UPDATE devices SET out_at = NULL WHERE id = 'lap234'"],
                             ["UPDATE links SET state = 'off' WHERE id = 'owner2'", "UPDATE links SET state = 'active' WHERE id = 'owner2'"]]) {
      const z = await checkAdd(await create(b, await addOpts()));
      assert.ok(z.ok);
      w.d1.sql.prepare(off).run();
      assert.deepEqual(await addPasskey(w.d1, z, fam, dev, w.now), { ok: false, why: "device" }, off);
      w.d1.sql.prepare(on).run();
    }
    assert.deepEqual(live(), [b64u(a.id), b64u(counted.id)]);
    // SIGNING IN.
    const link = await ownerLink(w.d1), phone = families(IPHONE);
    const check = body => checkAssertion(w.d1, { body, now: w.now, origin: SITE, rpId: RP });
    const signIn = async got => passkeySignIn(w.d1, got, await newDevice(link, phone, w.now), link, w.now);
    const devices = () => w.d1.rows("devices").length, n = devices();
    // One response sent twice at once: one device signed in.
    const r = await get(a, await w.options(w.browser()));
    const [g1, g2] = [await check(r), await check(r)];
    assert.ok(g1.ok && g2.ok);
    assert.deepEqual([await signIn(g1), await signIn(g2), devices()], [{ ok: true }, { ok: false, why: "used" }, n + 1]);
    // Two responses of a passkey that counts, each checked against the count kept: the one kept
    // second finds it moved, and the count stays the higher.
    const c1 = await check(await get(counted, await w.options(w.browser())));
    const c2 = await check(await get(counted, await w.options(w.browser())));
    assert.ok(c1.ok && c2.ok && c2.count > c1.count);
    assert.deepEqual([await signIn(c2), await signIn(c1)], [{ ok: true }, { ok: false, why: "used" }]);
    assert.equal(w.d1.rows("passkeys").find(p => p.credential_id === b64u(counted.id)).sign_count, c2.count);
    // Removed in between, or her link turned off in between: nothing signs in.
    const g3 = await check(await get(a, await w.options(w.browser())));
    assert.ok(g3.ok);
    assert.equal(await removePasskey(w.d1, g3.passkey.id, w.now), 1);
    assert.deepEqual(await signIn(g3), { ok: false, why: "used" });
    const g4 = await check(await get(counted, await w.options(w.browser())));
    assert.ok(g4.ok);
    w.d1.sql.prepare("UPDATE links SET state = 'off' WHERE id = 'owner2'").run();
    assert.deepEqual(await signIn(g4), { ok: false, why: "used" });
    assert.equal(devices(), n + 2);
    assert.equal(w.d1.rows("passkeys").find(p => p.credential_id === b64u(counted.id)).sign_count, c2.count);
  } finally { w.close(); }
});

test("five passkeys an hour and ten a day: past either, refused before the notice, and said when another can be added", async () => {
  const w = await world();
  try {
    const laptop = await w.laptop();
    const add = async () => {
      const o = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
      return laptop.call("/api/bench/device", await create(await authenticator(-7), o));
    };
    for (let i = 0; i < PASSKEY_HOUR; i++) assert.equal((await add()).status, 200);
    const mails = w.box.mails.length;
    const hour = await add();
    assert.deepEqual([hour.status, hour.data], [429, { why: "hour", next: new Date(new Date(T0).getTime() + 3600000).toISOString() }]);
    assert.deepEqual([w.box.mails.length, w.d1.rows("passkeys").length, w.d1.rows("spent_challenges").length],
                     [mails, PASSKEY_HOUR, PASSKEY_HOUR], "nothing sent or kept past the cap");
    // Two sent at once can both pass the check before the notice; the batch that keeps one counts
    // again, so one past the cap that reaches it keeps nothing.
    const o6 = (await laptop.call("/api/bench/device", { action: "passkey.options" })).data.options;
    const got = await checkAttestation(w.d1, { body: await create(await authenticator(-7), o6), now: w.now,
                                               origin: new URL(SITE).origin, rpId: RP, device: laptop.id });
    assert.equal(got.ok, true, got.why);
    assert.deepEqual(await addPasskey(w.d1, got, { browser: "Firefox", os: "Windows" }, { id: laptop.id }, w.now),
                     { ok: false, why: "hour", next: new Date(new Date(T0).getTime() + 3600000).toISOString() });
    assert.deepEqual([w.d1.rows("passkeys").length, w.d1.rows("spent_challenges").length], [PASSKEY_HOUR, PASSKEY_HOUR],
                     "the batch keeps nothing past the cap");
    w.later(3601);
    for (let i = 0; i < PASSKEY_DAY - PASSKEY_HOUR; i++) assert.equal((await add()).status, 200);
    w.later(3601);
    const day = await add();
    assert.deepEqual([day.status, day.data], [429, { why: "day", next: new Date(new Date(T0).getTime() + 86400000).toISOString() }]);
    assert.deepEqual([w.box.mails.length, w.d1.rows("passkeys").length], [PASSKEY_DAY, PASSKEY_DAY]);
    assert.deepEqual([PASSKEY_HOUR, PASSKEY_DAY], [5, 10]);
  } finally { w.close(); }
});

test("sign out everywhere voids every code not used, and her passkeys stay until removed", async () => {
  const w = await world();
  try {
    const laptop = await w.laptop(), a = await authenticator(-7);
    await w.addPasskey(laptop, a);
    const c = (await laptop.call("/api/bench/device", { action: "code" })).data.code;
    const r = await laptop.call("/api/bench/device", { action: "outall" });
    assert.deepEqual([r.status, r.data.self], [200, true]);
    assert.deepEqual((await w.browser().call("/api/bench/signin", { action: "code", code: c })).data, { why: "code" }, "voided");
    // The passkey stays: it signs a device in, and that device can remove it.
    const phone = w.browser(IPHONE);
    assert.equal((await w.passkeyIn(phone, a)).status, 200);
    const pk = (await phone.call("/api/bench/device", { action: "list" })).data.passkeys[0];
    const removed = await phone.call("/api/bench/device", { action: "passkey.remove", id: pk.id });
    assert.deepEqual([removed.status, removed.data], [200, { changed: 1, passkeys: [] }]);
    assert.deepEqual((await phone.call("/api/bench/device", { action: "passkey.remove", id: pk.id })).data.changed, 0);
    const again = await phone.call("/api/bench/signin", { action: "options" });
    assert.deepEqual([again.status, again.data], [409, { why: "none" }], "no passkey left to sign in with");
    const acts = (await activityList(w.d1)).rows.filter(x => /^passkey\./.test(x.what)).map(x => [x.what, x.label]);
    assert.deepEqual(acts, [["passkey.remove", "Firefox on Windows"], ["passkey.add", "Firefox on Windows"]]);
  } finally { w.close(); }
});

test("without ADMIN_EMAIL or her owner link nothing signs in; before their tables, not ready", async () => {
  // No ADMIN_EMAIL: every way in is the setup answer, and nothing is asked of a passkey or a code.
  let w = await world({ email: null });
  try {
    const laptop = await w.laptop();
    for (const body of [{ action: "options" }, { action: "passkey" }, { action: "code", code: "12345678" }])
      assert.deepEqual([(await w.browser().call("/api/bench/signin", body)).data], [{ why: "setup" }], body.action);
    for (const action of ["code", "passkey.options", "passkey.add", "passkey.remove", "list"])
      assert.deepEqual((await laptop.call("/api/bench/device", { action })).data, { why: "setup" }, action);
    assert.deepEqual([w.d1.rows("codes"), w.d1.rows("stamp_key")], [[], []]);
  } finally { w.close(); }
  // No owner link active (turned off, and none made since): the setup answer.
  w = await world();
  try {
    const laptop = await w.laptop(), a = await authenticator(-7);
    await w.addPasskey(laptop, a);
    const c = (await laptop.call("/api/bench/device", { action: "code" })).data.code;
    const opts = await w.options(w.browser());
    w.d1.sql.prepare("UPDATE links SET state = 'off' WHERE role = 'owner'").run();
    const phone = w.browser(IPHONE);
    for (const body of [{ action: "options" }, await get(a, opts), { action: "code", code: c }])
      assert.deepEqual([(await phone.call("/api/bench/signin", body)).data], [{ why: "setup" }], body.action);
    // A new owner link: a passkey signs in for it, and a code made for the old one does not.
    await addLink(w.d1, { id: "owner3", name: "You", role: "owner" });
    assert.deepEqual((await phone.call("/api/bench/signin", { action: "code", code: c })).data, { why: "code" });
    assert.equal((await w.passkeyIn(phone, a)).status, 200);
    assert.equal(w.d1.rows("devices").find(d => d.browser === "Safari").link, "owner3");
    assert.equal((await phone.call("/api/bench/next", { queue: "topic" })).data.role, "owner");
  } finally { w.close(); }
  // Made before the passkeys' and codes' tables: not ready, said; the rest as it was. What is
  // sent is well formed, so that it reaches the tables: a response that is not is refused before
  // any is read, as on any bench.
  const a = await authenticator(-7);
  const foreign = await newChallenge(await crypto.subtle.generateKey({ name: "HMAC", hash: "SHA-256" }, false, ["sign"]),
                                     "in", "", new Date(T0));
  for (const d1 of [benchBeforePasskeys(), benchBeforeSignIn()]) {
    w = await world({ d1 });
    try {
      const has = w.d1.tables().includes("devices");
      for (const body of [{ action: "options" }, await get(a, { challenge: foreign, rpId: RP }), { action: "code", code: "12345678" }]) {
        const r = await w.browser().call("/api/bench/signin", body);
        assert.deepEqual([r.status, r.data], [409, { why: "unready" }], `${has ? "before passkeys" : "before sign-in"}: ${body.action}`);
        assert.equal(w.logs.lines.at(-1), `bench signin.${body.action}.unready`);
      }
      if (has) {
        const laptop = await w.laptop();
        const add = await create(a, { challenge: foreign, rp: { id: RP } });
        for (const body of [{ action: "code" }, { action: "passkey.options" }, add, { action: "passkey.remove", id: "abc234" }])
          assert.deepEqual((await laptop.call("/api/bench/device", body)).data, { why: "unready" }, body.action);
        const list = await laptop.call("/api/bench/device", { action: "list" });
        assert.deepEqual([list.status, list.data.passkeys], [200, null]);
        assert.equal((await laptop.call("/api/bench/device", { action: "outall" })).status, 200, "signing out works without the codes' table");
        assert.equal((await laptop.call("/api/bench/next", { queue: "topic" })).status, 404);
      }
    } finally { w.close(); }
  }
});

test("the sign-in route: a GET is 405 before anything is read, and it finds no link by a token or a cookie", async () => {
  const w = await world();
  try {
    const n = w.d1.prepared.length;
    const r = await w.call("/api/bench/signin", null, { method: "GET" });
    assert.deepEqual([r.status, r.text], [405, "POST only\n"]);
    assert.equal(w.d1.prepared.length, n, "nothing read");
    // Her link and her device's cookie mean nothing here: only a passkey or a code signs in.
    const laptop = await w.laptop();
    for (const body of [{ t: w.owner.token, action: "code" }, { t: w.owner.token, action: "passkey" }, { t: w.owner.token }]) {
      const s = await laptop.call("/api/bench/signin", body);
      assert.ok([400, 401].includes(s.status) && !s.cookies.length, JSON.stringify(body));
    }
    assert.equal(w.d1.rows("devices").length, 1);
    // Asking for a challenge, as anyone may, writes nothing: no stamp key is made where there is
    // none, and the challenge is kept nowhere.
    const m = w.d1.prepared.length;
    const none = await w.call("/api/bench/signin", { action: "options" });
    assert.deepEqual([none.status, none.data, w.d1.rows("stamp_key"), writes(w.d1, m)], [409, { why: "none" }, [], []]);
    await w.addPasskey(laptop, await authenticator(-7));
    const before = held(w.d1), k = w.d1.prepared.length;
    for (let i = 0; i < 3; i++) assert.equal((await w.call("/api/bench/signin", { action: "options" })).status, 200);
    assert.deepEqual(writes(w.d1, k), []);
    assert.equal(held(w.d1), before);
    // Another site, or a body too long: refused.
    assert.equal((await w.call("/api/bench/signin", { action: "options" }, { headers: { Origin: "https://evil.example" } })).status, 403);
    assert.deepEqual((await w.call("/api/bench/signin", { action: "code", code: "1".repeat(17000) })).data, { why: "bad" });
  } finally { w.close(); }
});

test("the WebAuthn pieces read only what they should: base64url, CBOR, DER, COSE, authData, the stamp and the rpId", async () => {
  // base64url: one way of writing each value, and nothing else.
  assert.deepEqual([...unb64u("AQID")], [1, 2, 3]);
  for (const bad of ["AQ==", "A+/B", "A", "AB", "AQIE=", 5, null]) assert.equal(unb64u(bad), null, String(bad));
  // CBOR: definite lengths and plain values; a tag, a float, an indefinite length, a key twice,
  // bytes after the item, or nesting past eight throw.
  assert.deepEqual(cbor(cborEnc(new Map([["a", 1], [-2, new Uint8Array([9])]]))), new Map([["a", 1], [-2, new Uint8Array([9])]]));
  for (const bad of [[0xc0, 0x01], [0xf9, 0x3c, 0x00], [0x5f, 0x41, 0x00, 0xff], [0xa2, 0x01, 0x01, 0x01, 0x02], [0x01, 0x02],
                     [0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0x00], [0x5a, 0xff, 0xff, 0xff, 0xff], [0xa1, 0x80, 0x01],
                     [0x82, 0xc0, 0x01]])
    assert.throws(() => cbor(new Uint8Array(bad)), Error, JSON.stringify(bad));
  // DER to raw: a leading 0 taken off, a short integer padded; a negative, a long one or bytes after it refused.
  const r = new Uint8Array(32).fill(0x81), s = new Uint8Array(32).fill(0x11);
  assert.deepEqual([...derToRaw(rawToDer(cat(r, s)))], [...cat(r, s)]);
  assert.deepEqual([...derToRaw(new Uint8Array([0x30, 6, 2, 1, 5, 2, 1, 7]))], [...new Uint8Array(31), 5, ...new Uint8Array(31), 7]);
  for (const bad of [[0x30, 6, 2, 1, 0x85, 2, 1, 7], [0x30, 7, 2, 1, 5, 2, 1, 7, 0], [0x30, 6, 2, 1, 5, 3, 1, 7],
                     [0x30, 37, 2, 33, ...new Uint8Array(33).fill(1), 2, 1, 7]])
    assert.equal(derToRaw(new Uint8Array(bad)), null, JSON.stringify(bad.slice(0, 6)));
  // COSE: ES256 on P-256 and RS256 of 2048 bits or more, and nothing else.
  const ec = await authenticator(-7), rsa = await authenticator(-257);
  assert.equal(coseToJwk(ec.cose).jwk.crv, "P-256");
  assert.equal(coseToJwk(rsa.cose).jwk.kty, "RSA");
  for (const bad of [new Map([...ec.cose, [3, -8]]), new Map([...ec.cose, [-1, 2]]), new Map([...ec.cose, [-2, new Uint8Array(31)]]),
                     new Map([...rsa.cose, [-1, new Uint8Array(128).fill(0xc1)]]), new Map([...rsa.cose, [3, -7]]), new Map(), "x"])
    assert.throws(() => coseToJwk(bad), Error);
  // authData: short, running past its end, or with anything after it, is not read.
  const good = await authData({ flags: UP | UV | AT, cred: { id: ec.id, cose: ec.cose } });
  assert.ok(readAuthData(good).cred);
  for (const bad of [good.slice(0, 36), good.slice(0, -1), cat(good, new Uint8Array([0]))]) assert.equal(readAuthData(bad), null);
  // The stamp: what it says, read back under its key alone; nothing else is one.
  const key = await crypto.subtle.importKey("raw", new Uint8Array(32).fill(7), { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
  const ch = await newChallenge(key, "add", "dev234", new Date(T0));
  assert.deepEqual({ ...await readChallenge(key, ch), nonce: "" },
                   { purpose: "add", ref: "dev234", exp: new Date(T0).getTime() + 300000, nonce: "" });
  assert.equal(await readChallenge(key, ch + "A"), null);
  assert.equal(await readChallenge(null, ch), null);
  // Ours by its HMAC, and still refused where it says what is never stamped: "in" bound to a
  // device, or "add" bound to none.
  const stamp = async s => b64u(enc(`${s}.${b64u(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc(s))))}`));
  const exp = new Date(T0).getTime() + 300000, nonce = "A".repeat(22);
  assert.deepEqual(await readChallenge(key, await stamp(`1.in.-.${exp}.${nonce}`)), { purpose: "in", ref: "", exp, nonce });
  for (const s of [`1.in.dev234.${exp}.${nonce}`, `1.add.-.${exp}.${nonce}`])
    assert.equal(await readChallenge(key, await stamp(s)), null, s);
  // The rpId: BENCH_RP_ID where it is set, else the request's host without "www.".
  assert.equal(rpIdOf(new Request("https://www.graniterecord.org/api/bench/signin"), {}), "graniterecord.org");
  assert.equal(rpIdOf(new Request("https://abc.graniterecord.pages.dev/api/bench/signin"), {}), "abc.graniterecord.pages.dev");
  assert.equal(rpIdOf(new Request("https://www.graniterecord.org/x"), { BENCH_RP_ID: " Example.test " }), "example.test");
  // A code: eight digits, and a draw past the last whole multiple of 10^8 drawn again.
  const saved = crypto.getRandomValues.bind(crypto);
  const draws = [4294967295, 4200000000, 4199999999];
  crypto.getRandomValues = a => { a[0] = draws.shift(); return a; };
  try {
    assert.equal(newCode(), "99999999", "4,200,000,000 and up drawn again, so 4,199,999,999 gives 99999999");
    assert.deepEqual(draws, []);
  } finally { crypto.getRandomValues = saved; }
  for (let i = 0; i < 200; i++) assert.match(newCode(), /^\d{8}$/);
  // The notice, in words.
  const m = passkeyEmail({ origin: SITE, browser: "Safari", os: "iPhone", now: new Date("2026-12-05T18:30:00.000Z") });
  assert.match(m.text, /^A passkey was added to your Granite Record dashboard, from:\n\n {2}Safari on iPhone, at 1:30 p\.m\. on/);
  assert.match(m.text, /It signs a device in to your dashboard by itself, with no link, until you remove it\./);
  assert.ok(PASSKEY_HOUR === 5 && PASSKEY_DAY === 10 && CHALLENGE_MINUTES === 5);
});
