// GRANITE_VERSION: 2026-12-05.1
/*
 * POST /api/bench/device -- her devices (the admin sign-in, the design's D6, 5 December
 * 2026): the one-time link that signs a device in, and the Devices menu. Her own link's
 * alone: any other link, a wrong token, or a link turned off, is the same 404 as no bench at
 * all, as /api/bench/links answers. workers/bench/device.js says how it works.
 *
 * Body, JSON: { t, action, ... }:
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
 *                       it signed in, when it was last used, and which is this one
 *   out       id        one signed out; this one's cookie cleared where it is this one
 *   outall              every one, this one with them, and every one-time link not spent
 * ask and confirm need her link alone, since they are how a device comes to be signed in;
 * list, out and outall need this device signed in too (401 { why: "device" } otherwise).
 * Without ADMIN_EMAIL every action answers 503 { why: "setup" }, and nothing of hers opens.
 * Activity keeps "device.ask", "device.in", "device.out" and "device.outall", each with which
 * one-time link or device, and never an address.
 */

import { ConfigError, hashToken } from "../../../workers/follow/address.js";
import { sendMail } from "../../../workers/follow/mail.js";
import { logActivity } from "../../../workers/bench/admin.js";
import { ASK_COOKIE, ASK_MINUTES, adminEmail, askCookie, askSignIn, clearAsk, clearDevice, confirmSignIn,
         cookieOf, deviceCookie, deviceList, deviceWords, families, mailSpent, ownerDevice, pruneSignIns,
         signInEmail, signOut, signOutAll } from "../../../workers/bench/device.js";
import { TOKEN, linkFor, newToken, noTable } from "../../../workers/bench/store.js";
import { clock, errName, json, jsonCookies, note, notHere, plain, readJson, rightPlace, sameSite }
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

export async function onRequest({ request, env }) {
  if (!env.BENCH_DB || !rightPlace(request, env, PATH)) return notHere();
  if (request.method !== "POST") return plain(405, "POST only\n", { Allow: "POST" });
  if (!sameSite(request, env)) return plain(403, "Forbidden\n");
  try {
    const db = env.BENCH_DB, body = await readJson(request);
    const link = body && await linkFor(db, body.t);
    if (!link || link.role !== "owner" || link.state !== "active") return notHere();
    const now = clock(env), action = String(body.action || "list");
    if (!adminEmail(env)) {
      note("device.setup");
      return json(503, { why: "setup" });
    }
    if (action === "ask") return await ask(db, env, request, link, now);
    if (action === "confirm") return await confirm(db, request, link, body.c, now);
    const gate = await ownerDevice(db, env, request, link, now);
    if (!gate.ok) return gate.response;
    const me = gate.device.id;
    if (action === "list") return json(200, { devices: await deviceList(db, link, now, me) });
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
    return json(400, { why: "no such action" });
  } catch (e) {
    note(`device.error.${errName(e)}`);
    return json(503, { error: "unavailable" });
  }
}
