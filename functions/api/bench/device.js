// GRANITE_VERSION: 2026-12-05.2
/*
 * POST /api/bench/device -- her devices (the admin sign-in, the design's D6, 5 December
 * 2026; her passkeys and codes, 6 December): the one-time link that signs a device in, and the
 * Devices menu. Her own link's alone, found as every route of hers finds it (device.js linkOf:
 * the token sent, or her device's cookie where none is): any other link, a wrong token, or a
 * link turned off, is the same 404 as no bench at all, as /api/bench/links answers.
 * workers/bench/device.js and passkey.js say how it works.
 *
 * Body, JSON of at most 16 KiB (PASSKEY_BODY): { t, action, ... }:
 *   ask                 a one-time link sent to her admin address (ADMIN_EMAIL, through
 *                       workers/follow/mail.js), and this browser's pending cookie, which the
 *                       link is bound to. 200 { sent, minutes }; 429 { why: "hour" | "day",
 *                       next } past 3 an hour or 10 a day; 502 { why: "mail" } where the email
 *                       could not be sent (counted all the same, and unusable); 409 { why:
 *                       "unready" } on a database made before the sign-in tables
 *   confirm   c         the one-time link's token, posted by the button of the page its
 *                       address opens, and by nothing else: spent once, within 15 minutes,
 *                       from the browser that asked, and this device signed in (its cookie, 30
 *                       days). 200 { signed, device }; 409 { why: "unknown" | "used" |
 *                       "expired" | "elsewhere" }, each spending nothing
 *   list                her devices signed in: each as its browser's and system's family, when
 *                       it signed in, when it was last used, and which is this one; and her
 *                       passkeys (null on a database made before their tables)
 *   out       id        one signed out; this one's cookie cleared where it is this one
 *   outall              every one, this one with them, and every one-time link and code not
 *                       spent; her passkeys stay
 *   code                "Sign in another device": 200 { code, expires, now, minutes }, eight
 *                       digits good once for 10 minutes; 429 { why: "hour" | "day", next } past
 *                       5 an hour or 20 a day
 *   passkey.options     what this browser is asked to make a passkey with: 200 { options }, its
 *                       challenge bound to this device
 *   passkey.add   id, clientData, attestation   a passkey kept, its notice sent to ADMIN_EMAIL
 *                       first: 200 { added, passkeys }; 409 { why: "passkey" } where a check
 *                       refuses it (the log says which); 429 { why: "hour" | "day", next } past
 *                       5 an hour or 10 a day; 502 { why: "mail" } where the notice could not
 *                       be sent, and nothing kept
 *   passkey.remove  id  one removed: 200 { changed, passkeys }
 * ask and confirm need her link's token, since they are how her link signs a device in; every
 * other action needs this device signed in (401 { why: "device" } otherwise), and the passkey
 * and code actions answer 409 { why: "unready" } on a database made before their tables. The
 * manager's key is no link, and has none of these. Without ADMIN_EMAIL every action answers
 * 503 { why: "setup" }, and nothing of hers opens. Activity keeps "device.ask", "device.in",
 * "device.out", "device.outall", "code.make", "passkey.add" and "passkey.remove", each with which
 * one-time link, device, code or passkey, and never an address.
 */

import { ConfigError, hashToken } from "../../../workers/follow/address.js";
import { sendMail } from "../../../workers/follow/mail.js";
import { logActivity } from "../../../workers/bench/admin.js";
import { ASK_COOKIE, ASK_MINUTES, CODE_MINUTES, adminEmail, askCookie, askSignIn, clearAsk, clearDevice,
         confirmSignIn, cookieOf, deviceCookie, deviceList, deviceWords, families, linkOf, mailSpent, makeCode,
         ownerDevice, pruneSignIns, signInEmail, signOut, signOutAll, tokenSent } from "../../../workers/bench/device.js";
import { addPasskey, checkAttestation, creationOptions, livePasskeys, newChallenge, originOf, passkeyCapped,
         passkeyEmail, passkeyList, prunePasskeys, removePasskey, rpIdOf, stampKey } from "../../../workers/bench/passkey.js";
import { TOKEN, iso, newToken, noTable, orNone } from "../../../workers/bench/store.js";
import { PASSKEY_BODY, clock, errName, json, jsonCookies, note, notHere, plain, readJson, rightPlace, sameSite }
  from "../../../workers/bench/common.js";

const PATH = "/api/bench/device";

// A database made before the sign-in tables: said, and nothing else tried.
const unready = what => { note(`device.${what}.unready`); return json(409, { why: "unready" }); };

async function ask(db, env, request, link, now) {
  const pending = cookieOf(request, ASK_COOKIE) || newToken();
  const fam = families(request.headers.get("User-Agent"));
  let got;
  try {
    got = await askSignIn(db, link, await hashToken(pending), fam, now);
  } catch (e) {
    if (noTable(e)) return unready("ask");
    throw e;
  }
  if (!got.ok) {
    note(`device.ask.${got.why}`);
    return json(got.why === "busy" ? 503 : 429, { why: got.why, ...(got.next ? { next: got.next } : {}) });
  }
  const mail = signInEmail({ origin: new URL(request.url).origin, token: got.token, ...fam, now });
  let sent;
  try {
    sent = await sendMail(env, { to: adminEmail(env), ...mail }, `bench-sign-in-${got.id}`);
  } catch (e) {
    note(`device.mail.${e instanceof ConfigError ? "unset" : errName(e)}`);
    sent = { ok: false };
  }
  if (!sent.ok) {
    if (sent.status) note(`device.mail.refused.${sent.status}`);
    await mailSpent(db, got.id);
    return json(502, { why: "mail" });
  }
  await logActivity(db, "owner", "device.ask", got.id, 0, now);
  try { await pruneSignIns(db, now); } catch (e) { note(`device.prune.${errName(e)}`); }
  note("device.ask.sent");
  return jsonCookies(200, { sent: true, minutes: ASK_MINUTES }, [askCookie(pending)]);
}

async function confirm(db, request, link, c, now) {
  if (typeof c !== "string" || !TOKEN.test(c)) {
    note("device.confirm.unknown");
    return json(409, { why: "unknown" });
  }
  const pending = cookieOf(request, ASK_COOKIE);
  let got;
  try {
    got = await confirmSignIn(db, link, c, pending ? await hashToken(pending) : "", now);
  } catch (e) {
    if (noTable(e)) return unready("confirm");
    throw e;
  }
  if (!got.ok) {
    note(`device.confirm.${got.why}`);
    return json(got.why === "busy" ? 503 : 409, { why: got.why });
  }
  await logActivity(db, "owner", "device.in", got.id, 0, now);
  note("device.in");
  return jsonCookies(200, { signed: true, device: deviceWords(got.browser, got.os) },
                     [deviceCookie(got.token), clearAsk()]);
}

// "SIGN IN ANOTHER DEVICE": a code, made on this device signed in, for its link.
async function code(db, link, device, now) {
  let got;
  try {
    got = await makeCode(db, link, device, now);
  } catch (e) {
    if (noTable(e)) return unready("code");
    throw e;
  }
  if (!got.ok) {
    note(`device.code.${got.why}`);
    return json(got.why === "busy" ? 503 : 429, { why: got.why, ...(got.next ? { next: got.next } : {}) });
  }
  await logActivity(db, "owner", "code.make", got.id, 0, now);
  note("device.code.made");
  return json(200, { code: got.code, expires: got.expires, now: iso(now), minutes: CODE_MINUTES });
}

// What this browser makes a passkey with: a challenge bound to this device, and her passkeys
// left out. The stamp's key is made here, the first time, and nowhere a device not signed in
// reaches.
async function passkeyOptions(db, env, request, device, now) {
  let key, exclude;
  try {
    key = await stampKey(db, now, true);
    exclude = await livePasskeys(db);
  } catch (e) {
    if (noTable(e)) return unready("passkey");
    throw e;
  }
  if (!key) {
    note("device.passkey.nokey");
    return json(503, { why: "busy" });
  }
  return json(200, { options: creationOptions(await newChallenge(key, "add", device.id, now), rpIdOf(request, env),
                                              exclude) });
}

// A PASSKEY ADDED: every check of passkey.js checkAttestation, the caps, and the notice to her
// admin address sent; then kept, its challenge spent in the same batch. Nothing is written until
// all of that holds, and nothing at all where the notice could not be sent.
async function passkeyAdd(db, env, request, device, body, now) {
  let got;
  try {
    got = await checkAttestation(db, { body, now, origin: originOf(request), rpId: rpIdOf(request, env),
                                       device: device.id });
  } catch (e) {
    if (noTable(e)) return unready("passkey");
    throw e;
  }
  if (!got.ok) {
    note(`device.passkey.${got.why}`);
    return json(409, { why: "passkey" });
  }
  const cap = await passkeyCapped(db, now);
  if (cap) {
    note(`device.passkey.${cap.why}`);
    return json(429, cap);
  }
  const fam = families(request.headers.get("User-Agent"));
  const mail = passkeyEmail({ origin: new URL(request.url).origin, ...fam, now });
  let sent;
  try {
    sent = await sendMail(env, { to: adminEmail(env), ...mail }, `bench-passkey-${got.ch.nonce}`);
  } catch (e) {
    note(`device.mail.${e instanceof ConfigError ? "unset" : errName(e)}`);
    sent = { ok: false };
  }
  if (!sent.ok) {
    if (sent.status) note(`device.mail.refused.${sent.status}`);
    return json(502, { why: "mail" });
  }
  const kept = await addPasskey(db, got, fam, device, now);
  if (!kept.ok) {
    note(`device.passkey.${kept.why}`);
    return kept.why === "hour" || kept.why === "day" ? json(429, { why: kept.why, next: kept.next })
      : json(kept.why === "busy" ? 503 : 409, { why: kept.why === "busy" ? "busy" : "passkey" });
  }
  await logActivity(db, "owner", "passkey.add", kept.id, 0, now);
  try { await prunePasskeys(db, now); } catch (e) { note(`device.prune.${errName(e)}`); }
  note("device.passkey.added");
  return json(200, { added: true, passkeys: await passkeyList(db) });
}

async function passkeyRemove(db, body, now) {
  let n;
  try {
    n = await removePasskey(db, body.id, now);
  } catch (e) {
    if (noTable(e)) return unready("passkey");
    throw e;
  }
  note("device.passkey.removed", n);
  if (n) await logActivity(db, "owner", "passkey.remove", String(body.id), 0, now);
  return json(n ? 200 : 409, { changed: n, passkeys: await passkeyList(db) });
}

export async function onRequest({ request, env }) {
  if (!env.BENCH_DB || !rightPlace(request, env, PATH)) return notHere();
  if (request.method !== "POST") return plain(405, "POST only\n", { Allow: "POST" });
  if (!sameSite(request, env)) return plain(403, "Forbidden\n");
  try {
    const db = env.BENCH_DB, body = await readJson(request, PASSKEY_BODY);
    const link = body && await linkOf(db, env, request, body);
    if (!link || link.role !== "owner" || link.state !== "active") return notHere();
    const now = clock(env), action = String(body.action || "list");
    if (!adminEmail(env)) {
      note("device.setup");
      return json(503, { why: "setup" });
    }
    if (action === "ask") return tokenSent(body) ? await ask(db, env, request, link, now) : notHere();
    if (action === "confirm") return tokenSent(body) ? await confirm(db, request, link, body.c, now) : notHere();
    const gate = await ownerDevice(db, env, request, link, now);
    if (!gate.ok) return gate.response;
    const me = gate.device.id;
    if (action === "list") return json(200, { devices: await deviceList(db, link, now, me),
                                              passkeys: await orNone(() => passkeyList(db), null) });
    if (action === "out") {
      const n = await signOut(db, link, body.id, now);
      note("device.out", n);
      if (n) await logActivity(db, "owner", "device.out", String(body.id), 0, now);
      if (n && body.id === me) return jsonCookies(200, { changed: n, self: true, devices: [] }, [clearDevice()]);
      return json(n ? 200 : 409, { changed: n, devices: await deviceList(db, link, now, me) });
    }
    if (action === "outall") {
      const n = await signOutAll(db, link, now);
      note("device.outall", n);
      await logActivity(db, "owner", "device.outall", "", n, now);
      return jsonCookies(200, { changed: n, self: true, devices: [] }, [clearDevice()]);
    }
    if (action === "code") return await code(db, link, gate.device, now);
    if (action === "passkey.options") return await passkeyOptions(db, env, request, gate.device, now);
    if (action === "passkey.add") return await passkeyAdd(db, env, request, gate.device, body, now);
    if (action === "passkey.remove") return await passkeyRemove(db, body, now);
    return json(400, { why: "no such action" });
  } catch (e) {
    note(`device.error.${errName(e)}`);
    return json(503, { error: "unavailable" });
  }
}
