// GRANITE_VERSION: 2026-12-05.1
/*
 * POST /api/bench/signin -- a device signed in to her dashboard without her link (the owner, 6
 * December 2026: "a passkey alone signs a device in"): by one of her passkeys, or by a code one
 * of her devices signed in made ("Sign in another device"). The one route of the bench that no
 * link and no device opens, since it is how a device comes to be signed in; it finds no link by
 * a token or a cookie, and asks for no device. workers/bench/passkey.js says how a passkey is
 * checked and device.js how a code is.
 *
 * Body, JSON of at most 16 KiB (PASSKEY_BODY): { action, ... }:
 *   options                  a challenge for any passkey of hers to sign: 200 { options },
 *                            stamped and kept nowhere, so asking writes nothing; 409 { why:
 *                            "none" } where no passkey of hers is there to sign it
 *   passkey   id, clientData, authData, sig, userHandle    what navigator.credentials.get
 *                            gave: every check of passkey.js checkAssertion, and the device
 *                            signed in (its cookie, 30 days, the same as by email). 200 { signed,
 *                            device }; 401 { why: "passkey" } where any check refuses it (the log
 *                            says which), with nothing written
 *   code      code           the eight digits, spaces allowed: the device signed in. 200 { signed,
 *                            device }; 401 { why: "code" } for a code that is wrong, spent, past
 *                            its 10 minutes or voided -- five wrong tries while any is live void
 *                            them all; 400 { why: "bad" } for anything not eight digits
 * Without ADMIN_EMAIL, or with no owner link that is active, every action answers 503 { why:
 * "setup" }, and nothing signs in. On a database made before the passkeys' and codes' tables,
 * 409 { why: "unready" }. A device it signs in is bound to her owner link (device.js ownerLink),
 * and Activity keeps "device.passkey" or "device.code" with which device, never an address.
 */

import { logActivity } from "../../../workers/bench/admin.js";
import { adminEmail, codeSignIn, deviceCookie, deviceWords, families, newDevice, ownerLink }
  from "../../../workers/bench/device.js";
import { checkAssertion, livePasskeys, newChallenge, originOf, passkeySignIn, prunePasskeys, requestOptions,
         rpIdOf, stampKey } from "../../../workers/bench/passkey.js";
import { noTable } from "../../../workers/bench/store.js";
import { PASSKEY_BODY, clock, errName, json, jsonCookies, note, notHere, plain, readJson, rightPlace, sameSite }
  from "../../../workers/bench/common.js";

const PATH = "/api/bench/signin";

// A database made before the passkeys' and codes' tables: said, and nothing else tried.
const unready = what => { note(`signin.${what}.unready`); return json(409, { why: "unready" }); };

async function options(db, request, env, now) {
  let key, live;
  try {
    key = await stampKey(db, now, false);
    live = (await livePasskeys(db)).length;
  } catch (e) {
    if (noTable(e)) return unready("options");
    throw e;
  }
  if (!key || !live) {
    note("signin.options.none");
    return json(409, { why: "none" });
  }
  return json(200, { options: requestOptions(await newChallenge(key, "in", "", now), rpIdOf(request, env)) });
}

// A device signed in, by either way: its row made in the batch that spent what signed it in, and
// its cookie set here.
async function signedIn(db, how, dev, now) {
  await logActivity(db, "owner", `device.${how}`, dev.id, 0, now);
  try { await prunePasskeys(db, now); } catch (e) { note(`signin.prune.${errName(e)}`); }
  note(`signin.${how}`);
  return jsonCookies(200, { signed: true, device: deviceWords(dev.browser, dev.os) }, [deviceCookie(dev.token)]);
}

async function passkey(db, env, request, link, body, now) {
  let got;
  try {
    got = await checkAssertion(db, { body, now, origin: originOf(request), rpId: rpIdOf(request, env) });
  } catch (e) {
    if (noTable(e)) return unready("passkey");
    throw e;
  }
  if (!got.ok) {
    note(`signin.passkey.${got.why}`);
    return json(401, { why: "passkey" });
  }
  const dev = await newDevice(link, families(request.headers.get("User-Agent")), now);
  const done = await passkeySignIn(db, got, dev, link, now);
  if (!done.ok) {
    note(`signin.passkey.${done.why}`);
    return done.why === "busy" ? json(503, { why: "busy" }) : json(401, { why: "passkey" });
  }
  return signedIn(db, "passkey", dev, now);
}

async function code(db, request, link, body, now) {
  const c = typeof body.code === "string" && body.code.length <= 40 ? body.code.replace(/[\s-]/g, "") : "";
  if (!/^\d{8}$/.test(c)) {
    note("signin.code.bad");
    return json(400, { why: "bad" });
  }
  const dev = await newDevice(link, families(request.headers.get("User-Agent")), now);
  let got;
  try {
    got = await codeSignIn(db, link, c, dev, now);
  } catch (e) {
    if (noTable(e)) return unready("code");
    throw e;
  }
  if (!got.ok) {
    note(`signin.code.${got.why}`);
    if (got.voided) note("signin.code.voided", got.voided);
    return got.why === "busy" ? json(503, { why: "busy" }) : json(401, { why: "code" });
  }
  return signedIn(db, "code", dev, now);
}

export async function onRequest({ request, env }) {
  if (!env.BENCH_DB || !rightPlace(request, env, PATH)) return notHere();
  if (request.method !== "POST") return plain(405, "POST only\n", { Allow: "POST" });
  if (!sameSite(request, env)) return plain(403, "Forbidden\n");
  try {
    const db = env.BENCH_DB, body = await readJson(request, PASSKEY_BODY);
    if (!body) return json(400, { why: "bad" });
    const now = clock(env), action = String(body.action || "");
    if (!adminEmail(env)) {
      note("signin.setup");
      return json(503, { why: "setup" });
    }
    const link = await ownerLink(db);
    if (!link) {
      note("signin.setup.link");
      return json(503, { why: "setup" });
    }
    if (action === "options") return await options(db, request, env, now);
    if (action === "passkey") return await passkey(db, env, request, link, body, now);
    if (action === "code") return await code(db, request, link, body, now);
    return json(400, { why: "no such action" });
  } catch (e) {
    note(`signin.error.${errName(e)}`);
    return json(503, { error: "unavailable" });
  }
}
