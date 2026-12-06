// GRANITE_VERSION: 2026-12-05.2
/*
 * HER DEVICE, SIGNED IN (the design's D6; the owner, 5 December 2026: "Yes, 30 days"; and 6
 * December 2026: "a passkey alone signs a device in"). Her dashboard opens only on a device
 * signed in to it. Every route her link uses -- next, judge, undo, hold, links, asks and admin
 * -- asks ownerDevice() for this device's cookie, so her link alone opens nothing of hers. A
 * device is signed in three ways, and each makes the same row here, bound to her owner link,
 * for DEVICE_DAYS:
 *   her link and an email  "Confirm this device", below: the way back in, which needs nothing
 *                          but her link and her admin address;
 *   a passkey              Face ID, a fingerprint or the screen lock, and no link at all
 *                          (workers/bench/passkey.js; functions/api/bench/signin.js);
 *   a code                 eight digits one of her devices signed in shows ("Sign in another
 *                          device", below), typed on the new one within CODE_MINUTES.
 * Every route finds its link by linkOf(): the one whose token the request sends, or, where it
 * sends none, the owner link this device's cookie is signed in for, while the device is signed
 * in and the link active. So a device signed in opens her dashboard at /bench with no link, and
 * opens nothing once it is signed out, has run out, or its link is turned off. A contributor's
 * link is never asked for a device: the gate looks at nothing of a contributor's request but
 * its link's role. The manager's key (functions/api/bench/manager.js) is not a link, is not
 * asked, and has no way to add a passkey, make a code or sign anything in.
 *
 * THE FLOW (functions/api/bench/device.js; ask and confirm need her link's token):
 *   ask      her page's "Confirm this device": a one-time link to ADMIN_EMAIL through the
 *            follow feature's mail path (workers/follow/mail.js sendMail, Resend), and a
 *            pending cookie on this browser, which the link is bound to, so opened in
 *            another browser it signs nothing in. ASK_HOUR an hour and ASK_DAY a day for a
 *            link, counted and kept in one statement; past them, refused, and said so.
 *   confirm  the button on the page the link opens (/bench#confirm=<token>). Only that
 *            POST spends the link: once, within ASK_MINUTES, from the browser that asked.
 *            So a mail scanner's prefetch spends nothing -- the token is after "#", which no
 *            request carries, and the page asks nothing until the button is pressed -- and
 *            a scanner that presses it has no pending cookie. It sets the device cookie:
 *            HttpOnly, Secure, SameSite=Strict, Path=/api/bench, DEVICE_DAYS days.
 *   list, out, outall   the Devices menu: her devices signed in and her passkeys; one device
 *            signed out, or all of them (and every one-time link and code not spent with them;
 *            her passkeys stay until she removes them).
 *   code     "Sign in another device": eight digits, good once, for CODE_MINUTES, CODE_HOUR an
 *            hour and CODE_DAY a day. CODE_TRIES wrong tries, counted across every live code,
 *            void them all; a try when none is live writes nothing.
 *   passkey.options, passkey.add, passkey.remove   her passkeys (workers/bench/passkey.js).
 *
 * WHAT IS KEPT (schema.sql, ADMIN SIGN-IN): of a token, a cookie or a code, its SHA-256 alone;
 * of a device, its browser's and its system's family, a word each from BROWSERS and SYSTEMS,
 * never the browser's own string; no address of any kind. Her email address is ADMIN_EMAIL,
 * a secret on the Pages project, read from env alone and written nowhere: not the database,
 * an answer, the page or the log. Without it nothing of hers opens and no device signs in, by
 * any of the three ways (fail closed), and her page says the secret is missing without naming
 * any address.
 */

import { hashToken } from "../follow/address.js";
import { nhClock } from "../follow/common.js";
import { MAIL_P, PALETTE, clockTime, longDate, mailButton, mailFrame } from "../follow/mail.js";
import { clock, esc, json, note } from "./common.js";
import { LINK_ID, TOKEN, iso, linkFor, newId, newToken, noTable, orNone, queuesOf } from "./store.js";

export const DEVICE_COOKIE = "__Secure-bench-device";
export const ASK_COOKIE = "__Secure-bench-ask";
export const DEVICE_PATH = "/api/bench";            // every route her link uses
export const ASK_PATH = "/api/bench/device";        // the one route that reads the pending cookie
export const DEVICE_DAYS = 30;
export const ASK_MINUTES = 15;
export const ASK_HOUR = 3;
export const ASK_DAY = 10;
export const SEEN_EVERY_MS = 5 * 60 * 1000;         // a device's last use, written at most this often
export const KEEP_DAYS = 90;                        // a one-time link, or a device signed out, kept this long

const HOUR_MS = 3600 * 1000, DAY_MS = 24 * HOUR_MS;
const later = (now, ms) => iso(new Date(now.getTime() + ms));

// ---- her address, from env alone ------------------------------------------------------------
// One address, or "" where ADMIN_EMAIL is not set or is not one address: then nothing of hers
// opens, and nothing says which address it should be.
export function adminEmail(env) {
  const a = String(env?.ADMIN_EMAIL ?? "").trim();
  return a.length <= 254 && /^[^\s@<>()",;:]+@[^\s@<>()",;:]+\.[^\s@<>()",;:]+$/.test(a) ? a : "";
}

// ---- cookies --------------------------------------------------------------------------------
// A cookie of the request's, by name: its value where that is a token, and "" otherwise.
export function cookieOf(request, name) {
  for (const part of String(request.headers.get("Cookie") || "").split(";")) {
    const i = part.indexOf("=");
    if (i > 0 && part.slice(0, i).trim() === name) {
      const v = part.slice(i + 1).trim();
      return TOKEN.test(v) ? v : "";
    }
  }
  return "";
}

// A Set-Cookie line: HttpOnly (the page's own scripts cannot read it), Secure, SameSite=Strict,
// and on the bench's own paths alone.
export function setCookie(name, value, path, maxAge) {
  return `${name}=${value}; Path=${path}; Max-Age=${maxAge}; HttpOnly; Secure; SameSite=Strict`;
}
export const deviceCookie = token => setCookie(DEVICE_COOKIE, token, DEVICE_PATH, DEVICE_DAYS * 86400);
export const askCookie = token => setCookie(ASK_COOKIE, token, ASK_PATH, ASK_MINUTES * 60);
export const clearDevice = () => setCookie(DEVICE_COOKIE, "", DEVICE_PATH, 0);
export const clearAsk = () => setCookie(ASK_COOKIE, "", ASK_PATH, 0);

// ---- a device in words ----------------------------------------------------------------------
// The browser's family and the system's, each one word of these lists, the first that the
// browser's own string names; "Other" for anything else. The order matters: Edge, Opera and
// Samsung Internet say "Chrome" too, and Chrome says "Safari"; an iPhone says "Mac OS X".
export const BROWSERS = [["Edge", /\bEdg(?:e|A|iOS)?\//], ["Opera", /\bOPR\/|\bOpera\b/],
  ["Samsung Internet", /\bSamsungBrowser\//], ["Firefox", /\bFirefox\/|\bFxiOS\//],
  ["Chrome", /\bChrome\/|\bCriOS\//], ["Safari", /\bSafari\//]];
export const SYSTEMS = [["iPhone", /\biPhone\b/], ["iPad", /\biPad\b/], ["Android", /\bAndroid\b/],
  ["Windows", /\bWindows\b/], ["ChromeOS", /\bCrOS\b/], ["Mac", /\bMacintosh\b|\bMac OS X\b/],
  ["Linux", /\bLinux\b/]];
export const OTHER = "Other";

export function families(agent) {
  const s = String(agent || "").slice(0, 512);
  const pick = list => (list.find(([, rx]) => rx.test(s)) || [OTHER])[0];
  return { browser: pick(BROWSERS), os: pick(SYSTEMS) };
}

const KNOWN_B = new Set(BROWSERS.map(([b]) => b)), KNOWN_S = new Set(SYSTEMS.map(([s]) => s));
// "Firefox on Windows"; "A browser on Windows", or "Firefox" alone, where one is not known.
export function deviceWords(browser, os) {
  const b = KNOWN_B.has(browser) ? browser : "", o = KNOWN_S.has(os) ? os : "";
  return b && o ? `${b} on ${o}` : b || (o ? `A browser on ${o}` : "A browser");
}

// ---- the gate --------------------------------------------------------------------------------
// The device this request's cookie signed in for this link, or null: one indexed read. A
// device of another link, signed out, or past its 30 days is null; so is every device on a
// database made before the sign-in tables. Its last use is written at most every five minutes.
export async function deviceFor(db, request, link, now) {
  const token = cookieOf(request, DEVICE_COOKIE);
  if (!token) return null;
  const h = await hashToken(token);
  const row = await orNone(() => db.prepare(
    "SELECT id, link, browser, os, last_at, expires_at, out_at FROM devices WHERE token_hash = ?1")
    .bind(h).first(), null);
  return row && await seen(db, row, link, now);
}

async function seen(db, row, link, now) {
  const t = iso(now);
  if (row.link !== link.id || row.out_at || !(row.expires_at > t)) return null;
  if (!(row.last_at > iso(new Date(now.getTime() - SEEN_EVERY_MS))))
    await db.prepare("UPDATE devices SET last_at = ?1 WHERE id = ?2").bind(t, row.id).run();
  return { id: row.id, browser: row.browser, os: row.os };
}

// THE GATE, for every route her link uses. { ok: true } for a contributor's link, whose
// request it reads nothing more of, and for hers on a device signed in; otherwise the answer
// to give, which says nothing of hers: 503 { why: "setup" } where ADMIN_EMAIL is not set,
// 401 { why: "device" } where this device is not signed in for her link.
export async function ownerDevice(db, env, request, link, now) {
  if (link.role !== "owner") return { ok: true, device: null };
  if (!adminEmail(env)) {
    note("device.setup");
    return { ok: false, response: json(503, { why: "setup" }) };
  }
  const device = await deviceFor(db, request, link, now);
  if (!device) {
    note("device.refused");
    return { ok: false, response: json(401, { why: "device" }) };
  }
  return { ok: true, device };
}

// ---- finding her link ------------------------------------------------------------------------
// Whether a request sends a token at all. One that does is found by its token alone, right or
// wrong: a wrong one is the same 404 as no bench, whatever cookie comes with it.
export const tokenSent = body => body?.t !== undefined && body?.t !== null && body?.t !== "";

const LINK_COLUMNS = "id, name, role, queues, state, made_on, last_on, daily_cap";

// THE LINK A REQUEST IS FOR: the token's, where one is sent (store.js linkFor); where none is,
// the owner link this device's cookie is signed in for, while the device is signed in and the
// link is active (one indexed read); null otherwise. A contributor always sends a token.
export async function linkOf(db, env, request, body) {
  if (tokenSent(body)) return linkFor(db, body.t);
  const token = cookieOf(request, DEVICE_COOKIE);
  if (!token) return null;
  const h = await hashToken(token);
  const row = await orNone(() => db.prepare(
    `SELECT ${LINK_COLUMNS.split(", ").map(c => "l." + c).join(", ")} FROM devices d JOIN links l ON l.id = d.link ` +
    "WHERE d.token_hash = ?1 AND d.out_at IS NULL AND d.expires_at > ?2 AND l.role = 'owner' AND l.state = 'active'")
    .bind(h, iso(clock(env))).first(), null);
  return row ? { ...row, queues: queuesOf(row) } : null;
}

// HER OWNER LINK, which a device a passkey or a code signs in is bound to: the one link with role
// 'owner' and state 'active'. bench_pull.py --owner-link turns every earlier one off as it makes
// a new one, so there is one; were there more, the newest is taken. null where there is none.
export async function ownerLink(db) {
  const row = await db.prepare(`SELECT ${LINK_COLUMNS} FROM links WHERE role = 'owner' AND state = 'active' ` +
    "ORDER BY made_on DESC, rowid DESC LIMIT 1").first();
  return row ? { ...row, queues: queuesOf(row) } : null;
}

// ---- a device signed in without her link -----------------------------------------------------------
// A device to sign in, for `link`: its id, its cookie's token and that token's hash, the asking
// browser's family, and its DEVICE_DAYS. Nothing is written until deviceInsert's proof holds.
export async function newDevice(link, fam, now) {
  const token = newToken();
  return { id: newId(), token, hash: await hashToken(token), link: link.id, browser: fam.browser, os: fam.os,
           at: iso(now), expires: later(now, DEVICE_DAYS * DAY_MS) };
}

// The device's row, made only where `proof` holds in the same statement: SQL over the device's
// own ?1 to ?7 and `args` from ?8 on -- the spent challenge (passkey.js) or the spent code
// (codeSignIn) that signs it in, spent by this device id at this moment.
export function deviceInsert(db, d, proof, ...args) {
  return db.prepare(
    "INSERT OR IGNORE INTO devices (id, link, token_hash, browser, os, signed_in_at, last_at, expires_at) " +
    `SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?6, ?7 WHERE ${proof}`)
    .bind(d.id, d.link, d.hash, d.browser, d.os, d.at, d.expires, ...args);
}

// ---- a code from a device signed in ---------------------------------------------------------------
// "SIGN IN ANOTHER DEVICE" (the owner, 6 December 2026): eight digits that one of her devices
// signed in shows, typed on the new one. Good once, for CODE_MINUTES; kept as its SHA-256 alone.
// CODE_HOUR may be made in an hour and CODE_DAY in a day, which leaves a guesser at most
// CODE_TRIES tries at each, among a hundred million.
export const CODE_MINUTES = 10;
export const CODE_HOUR = 5;
export const CODE_DAY = 20;
export const CODE_TRIES = 5;

// Eight digits, every one of the 100,000,000 as likely: a draw at or past 4,200,000,000, the last
// whole multiple of 10^8 that 32 bits hold, is drawn again, so no remainder is likelier.
export function newCode() {
  const x = new Uint32Array(1);
  for (;;) {
    crypto.getRandomValues(x);
    if (x[0] < 4200000000) return String(x[0] % 100000000).padStart(8, "0");
  }
}

// Which cap making a code has met, and when one may be made again, or null.
async function codeCapped(db, now) {
  const r = await db.prepare(
    "SELECT (SELECT COUNT(*) FROM codes WHERE made_at > ?1) AS h, (SELECT MIN(made_at) FROM codes WHERE made_at > ?1) AS h0, " +
    "(SELECT COUNT(*) FROM codes WHERE made_at > ?2) AS d, (SELECT MIN(made_at) FROM codes WHERE made_at > ?2) AS d0")
    .bind(iso(new Date(now.getTime() - HOUR_MS)), iso(new Date(now.getTime() - DAY_MS))).first();
  if (Number(r.d) >= CODE_DAY) return { why: "day", next: later(new Date(r.d0), DAY_MS) };
  if (Number(r.h) >= CODE_HOUR) return { why: "hour", next: later(new Date(r.h0), HOUR_MS) };
  return null;
}

// A CODE MADE on her device signed in (`device`), for its link: counted and kept in one statement,
// so codes asked for at once cannot all pass the caps. { ok, id, code, expires }, or { ok: false,
// why, next } past a cap.
export async function makeCode(db, link, device, now) {
  const t = iso(now), expires = later(now, CODE_MINUTES * 60 * 1000);
  const hour = iso(new Date(now.getTime() - HOUR_MS)), day = iso(new Date(now.getTime() - DAY_MS));
  for (let tries = 0; tries < 3; tries++) {
    const id = newId(), code = newCode();
    const r = await db.prepare(
      "INSERT OR IGNORE INTO codes (id, link, code_hash, made_by, made_at, expires_at) SELECT ?1, ?2, ?3, ?4, ?5, ?6 " +
      "WHERE (SELECT COUNT(*) FROM codes WHERE made_at > ?7) < ?8 AND (SELECT COUNT(*) FROM codes WHERE made_at > ?9) < ?10")
      .bind(id, link.id, await hashToken(code), device.id, t, expires, hour, CODE_HOUR, day, CODE_DAY).run();
    if (r?.meta?.changes) return { ok: true, id, code, expires };
    const cap = await codeCapped(db, now);
    if (cap) return { ok: false, ...cap };
    // Neither a cap nor kept: an id, or a code of the last 90 days, drawn again. Another.
  }
  return { ok: false, why: "busy" };
}

// A CODE TYPED on a new device, in one batch: the code spent -- once, within its minutes, for her
// owner link -- and the device `dev` (newDevice) made where this device spent it just now; where
// not, every live code's wrong tries counted one more, and every live code voided once any has
// CODE_TRIES. (A code voided here keeps its moment as its expiry, so the last statement still
// counts it as it works down the rows.) Where no code is live, nothing is written. { ok }, or
// { ok: false, why: "code" | "busy", voided }.
export async function codeSignIn(db, link, code, dev, now) {
  const t = iso(now), h = await hashToken(code);
  const r = await db.batch([
    db.prepare("UPDATE codes SET used_at = ?1, used_by = ?2 WHERE code_hash = ?3 AND link = ?4 AND used_at IS NULL " +
               "AND expires_at > ?1").bind(t, dev.id, h, link.id),
    deviceInsert(db, dev, "EXISTS (SELECT 1 FROM codes WHERE code_hash = ?8 AND used_by = ?1 AND used_at = ?6)", h),
    db.prepare("UPDATE codes SET misses = misses + 1 WHERE used_at IS NULL AND expires_at > ?1 AND NOT EXISTS " +
               "(SELECT 1 FROM codes WHERE code_hash = ?2 AND used_by = ?3 AND used_at = ?1)").bind(t, h, dev.id),
    db.prepare("UPDATE codes SET expires_at = ?1 WHERE used_at IS NULL AND expires_at > ?1 AND " +
               "(SELECT MAX(misses) FROM codes WHERE used_at IS NULL AND expires_at >= ?1) >= ?2").bind(t, CODE_TRIES),
  ]);
  if (r[1]?.meta?.changes) return { ok: true };
  return { ok: false, why: r[0]?.meta?.changes ? "busy" : "code", voided: r[3]?.meta?.changes ?? 0 };
}

// ---- asking: a one-time link -----------------------------------------------------------------
// Which cap a link has met, and when it may ask again, or null.
async function capped(db, link, now) {
  const r = await db.prepare(
    "SELECT (SELECT COUNT(*) FROM sign_ins WHERE link = ?1 AND asked_at > ?2) AS h, " +
    "(SELECT MIN(asked_at) FROM sign_ins WHERE link = ?1 AND asked_at > ?2) AS h0, " +
    "(SELECT COUNT(*) FROM sign_ins WHERE link = ?1 AND asked_at > ?3) AS d, " +
    "(SELECT MIN(asked_at) FROM sign_ins WHERE link = ?1 AND asked_at > ?3) AS d0")
    .bind(link.id, iso(new Date(now.getTime() - HOUR_MS)), iso(new Date(now.getTime() - DAY_MS))).first();
  if (Number(r.d) >= ASK_DAY) return { why: "day", next: later(new Date(r.d0), DAY_MS) };
  if (Number(r.h) >= ASK_HOUR) return { why: "hour", next: later(new Date(r.h0), HOUR_MS) };
  return null;
}

// HER ASK: a one-time link, kept as its hash beside the hash of this browser's pending
// cookie, within the caps -- counted and kept in one statement, so asks at once cannot all
// pass -- with the asking browser's family. { ok, id, token, expires } or { ok: false, why,
// next } past a cap.
export async function askSignIn(db, link, pendingHash, fam, now) {
  const t = iso(now), hour = iso(new Date(now.getTime() - HOUR_MS)), day = iso(new Date(now.getTime() - DAY_MS));
  const expires = later(now, ASK_MINUTES * 60 * 1000);
  for (let tries = 0; tries < 3; tries++) {
    const id = newId(), token = newToken();
    const r = await db.prepare(
      "INSERT OR IGNORE INTO sign_ins (id, link, token_hash, pending_hash, browser, os, asked_at, expires_at) " +
      "SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8 WHERE " +
      "(SELECT COUNT(*) FROM sign_ins WHERE link = ?2 AND asked_at > ?9) < ?10 AND " +
      "(SELECT COUNT(*) FROM sign_ins WHERE link = ?2 AND asked_at > ?11) < ?12")
      .bind(id, link.id, await hashToken(token), pendingHash, fam.browser, fam.os, t, expires,
            hour, ASK_HOUR, day, ASK_DAY).run();
    if (r?.meta?.changes) return { ok: true, id, token, expires };
    const cap = await capped(db, link, now);
    if (cap) return { ok: false, ...cap };
    // Neither a cap nor kept: an id or a token taken already, once in a billion. Another.
  }
  return { ok: false, why: "busy" };
}

// An email that could not be sent: its link counted all the same, and never usable.
export async function mailSpent(db, id) {
  await db.prepare("UPDATE sign_ins SET expires_at = asked_at WHERE id = ?1").bind(id).run();
}

// ---- confirming: the device signed in --------------------------------------------------------
// THE CONFIRM: the one-time link spent once, within its minutes, from the browser that asked
// (its pending cookie's hash), for this link -- one statement, so two presses spend it once --
// and a device made, signed in for DEVICE_DAYS. { ok, id, token, browser, os }, or { ok: false,
// why }: "unknown", "used", "expired" or "elsewhere", each found without spending anything.
export async function confirmSignIn(db, link, token, pendingHash, now) {
  const h = await hashToken(token), t = iso(now);
  const got = pendingHash ? await db.prepare(
    "UPDATE sign_ins SET used_at = ?1 WHERE token_hash = ?2 AND pending_hash = ?3 AND link = ?4 " +
    "AND used_at IS NULL AND expires_at > ?1 RETURNING id, browser, os")
    .bind(t, h, pendingHash, link.id).first() : null;
  if (!got) {
    const row = await db.prepare("SELECT link, used_at, expires_at FROM sign_ins WHERE token_hash = ?1").bind(h).first();
    return { ok: false, why: !row || row.link !== link.id ? "unknown" : row.used_at ? "used"
                            : !(row.expires_at > t) ? "expired" : "elsewhere" };
  }
  for (let tries = 0; tries < 3; tries++) {
    const id = newId(), dt = newToken();
    const r = await db.prepare(
      "INSERT OR IGNORE INTO devices (id, link, token_hash, browser, os, signed_in_at, last_at, expires_at) " +
      "VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?6, ?7)")
      .bind(id, link.id, await hashToken(dt), got.browser, got.os, t, later(now, DEVICE_DAYS * DAY_MS)).run();
    if (r?.meta?.changes) return { ok: true, id, token: dt, browser: got.browser, os: got.os };
  }
  return { ok: false, why: "busy" };
}

// ---- the Devices menu --------------------------------------------------------------------------
// Her devices signed in, the latest used first: each in words, when it signed in, when it was
// last used and until when it stays signed in, and which is this one. Never a hash.
export async function deviceList(db, link, now, thisId) {
  const rows = (await db.prepare(
    "SELECT id, browser, os, signed_in_at, last_at, expires_at FROM devices WHERE link = ?1 " +
    "AND out_at IS NULL AND expires_at > ?2 ORDER BY last_at DESC, id").bind(link.id, iso(now)).all()).results || [];
  return rows.map(r => ({ id: r.id, label: deviceWords(r.browser, r.os), signed_in_at: r.signed_in_at,
                          last_at: r.last_at, expires_at: r.expires_at, ...(r.id === thisId ? { this: true } : {}) }));
}

// One of her devices signed out: 1, or 0 for one not hers or signed out already.
export async function signOut(db, link, id, now) {
  if (!LINK_ID.test(String(id))) return 0;
  const r = await db.prepare("UPDATE devices SET out_at = ?1 WHERE id = ?2 AND link = ?3 AND out_at IS NULL")
    .bind(iso(now), id, link.id).run();
  return r?.meta?.changes ?? 0;
}

// Every device of hers signed out, and every one-time link of hers and every code not spent made
// unusable, in one batch: how many devices. Her passkeys stay until she removes them. On a
// database made before the codes' table, the devices and the one-time links, as before it.
export async function signOutAll(db, link, now) {
  const t = iso(now);
  const out = () => [
    db.prepare("UPDATE devices SET out_at = ?1 WHERE link = ?2 AND out_at IS NULL AND expires_at > ?1").bind(t, link.id),
    db.prepare("UPDATE sign_ins SET expires_at = ?1 WHERE link = ?2 AND used_at IS NULL AND expires_at > ?1")
      .bind(t, link.id)];
  let r;
  try {
    r = await db.batch([...out(), db.prepare("UPDATE codes SET expires_at = ?1 WHERE used_at IS NULL AND expires_at > ?1").bind(t)]);
  } catch (e) {
    if (!noTable(e)) throw e;
    r = await db.batch(out());
  }
  return r[0]?.meta?.changes ?? 0;
}

// What is kept no longer than KEEP_DAYS: one-time links, and devices signed out or run out.
export async function pruneSignIns(db, now) {
  const old = iso(new Date(now.getTime() - KEEP_DAYS * DAY_MS));
  await db.batch([
    db.prepare("DELETE FROM sign_ins WHERE asked_at < ?1").bind(old),
    db.prepare("DELETE FROM devices WHERE (out_at IS NOT NULL AND out_at < ?1) OR expires_at < ?1").bind(old),
  ]);
}

// Activity's words for a row about a device or a passkey (admin.js activityList): the device's,
// from the one-time link, the device or the passkey the row names; "" where none is kept any more.
// A device's rows: signed in by email ("device.in"), by a passkey or by a code, and signed out.
const DEVICE_ROWS = ["device.in", "device.passkey", "device.code", "device.out"];
const PASSKEY_ROWS = ["passkey.add", "passkey.remove"];
export async function deviceLabels(db, rows) {
  const refs = whats => rows.filter(r => whats.includes(r.what)).map(r => r.ref);
  const read = async (table, ids) => (ids.length ? await orNone(async () => (await db.prepare(
    `SELECT id, browser, os FROM ${table} WHERE id IN (SELECT value FROM json_each(?1))`)
    .bind(JSON.stringify(ids)).all()).results || [], []) : []);
  const words = async (table, whats) => new Map((await read(table, refs(whats))).map(r => [r.id, deviceWords(r.browser, r.os)]));
  const a = await words("sign_ins", ["device.ask"]), d = await words("devices", DEVICE_ROWS),
        p = await words("passkeys", PASSKEY_ROWS);
  return rows.map(r => (r.what === "device.ask" ? a.get(r.ref) : DEVICE_ROWS.includes(r.what) ? d.get(r.ref)
                        : PASSKEY_ROWS.includes(r.what) ? p.get(r.ref) : null) || "");
}

// ---- the email -------------------------------------------------------------------------------
// ONE OF THE BENCH'S TWO EMAILS (the other is passkey.js's notice of a passkey added), to her
// admin address alone: plain and short, in the follow emails' frame (workers/follow/mail.js, the
// site's header and its pine button). What it is for, the browser that asked and when, the 15
// minutes, and what to do if it was not her. No tracking: its one link is the sign-in page's,
// with the token after "#".
export const confirmPage = (origin, token) => `${origin}/bench#confirm=${token}`;

export function signInEmail({ origin, token, browser, os, now }) {
  const c = nhClock(now);
  const hhmm = `${String(c.hour).padStart(2, "0")}:${String(c.minute).padStart(2, "0")}`;
  const asked = `${deviceWords(browser, os)}, at ${clockTime(hhmm)} on ${longDate(c.date, true)}, New Hampshire time`;
  const link = confirmPage(origin, token);
  const subject = "Confirm a device for your Granite Record dashboard";
  const head = "Someone with your private link asked to open your Granite Record dashboard on a new device:";
  const how = `If that was you, open the link below on that device, in that browser, and press Sign in. ` +
    `It works once, within ${ASK_MINUTES} minutes.`;
  const notYou = "If it was not you, ignore this email: nothing of yours opens without it. Someone has your " +
    "private link, so make a new one, which turns the old one off.";
  const foot = "Granite Record is a public record of the New Hampshire General Court. This address takes no replies.";
  const text = [head, "", `  ${asked}`, "", how, "", link, "", notYou, "", foot].join("\n");
  const small = `${MAIL_P};font-size:14px;color:${PALETTE.ink2}`;
  const html = mailFrame(origin,
    `<p style="${MAIL_P}">${esc(head)}</p>` +
    `<p style="${MAIL_P};padding-left:12px;border-left:3px solid ${PALETTE.rule}">${esc(asked)}</p>` +
    `<p style="${MAIL_P}">${esc(how)}</p>` + mailButton(link, "Confirm this device") +
    `<p style="${small}">${esc(notYou)}</p><p style="${small}">${esc(foot)}</p>`,
    { preheader: `Open it within ${ASK_MINUTES} minutes, on the device that asked.`, title: subject });
  return { subject, text, html };
}
