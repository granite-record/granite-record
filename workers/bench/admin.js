// GRANITE_VERSION: 2026-12-05.2
/*
 * The admin dashboard's database calls (schema.sql, THE ADMIN DASHBOARD of
 * 5 December 2026), on BENCH_DB: what her own link's five tabs read
 * (functions/api/bench/admin.js), her messages and each item's trail
 * (functions/api/bench/asks.js), the manager's key and its switch
 * (functions/api/bench/manager.js, functions/api/bench/links.js), and the
 * activity log. Every value is bound, never written into the SQL; a table's
 * name is one of this file's own constants.
 *
 * ONE COUNT FROM ANOTHER DATABASE. Home and Site show how many people follow
 * bills: workers/follow/store.js countConfirmed, the figure /api/follow/count
 * already publishes, and how many confirmed in the last seven days -- two
 * numbers, read only where FOLLOW_DB is bound, and nothing else of it.
 *
 * A DATABASE MADE BEFORE THESE TABLES reads as holding nothing yet (store.js
 * orNone): no key, no messages, no trail, no records, and her bench as it was.
 *
 * WHAT IS NOT MEASURED YET is not here at all: uptime, the health checks'
 * history, visits and the nights are the watch Worker's (the design's D5, a
 * later stage), and the page says "not measured yet" for each, never a number.
 */

import { hashToken } from "../follow/address.js";
import { addDays, nhClock } from "../follow/common.js";
import { countConfirmed } from "../follow/store.js";
import { deviceLabels } from "./device.js";
import { ASK_NOTE_MOST, GAP_MS, LINK_ID, TOKEN, day, iso, noTable, orNone } from "./store.js";

// The manager's key: a body of 256 KiB at most (a put of records), 2,000 writes a day, the
// inbox 200 items of each kind to an answer, a put 50 records, a prune 1,000 keys kept.
export const MANAGER_BODY = 256 * 1024;
export const MANAGER_WRITES = 2000;
export const INBOX_MOST = 200;
export const RECORDS_MOST = 50;
export const KEEP_MOST = 1000;
export const REPLY_MOST = ASK_NOTE_MOST;
export const STATUSES = ["progress", "done"];

// The night's start, as workers/night-timer/wrangler.toml's cron has it (08:17 UTC every day;
// preflight holds the two the same): Home's "next night".
export const NIGHT_CRON = "17 8 * * *";

const parse = (s, fallback) => { try { return JSON.parse(s); } catch { return fallback; } };
const WEEK = 7 * 24 * 3600 * 1000;

// ---- the activity log ----------------------------------------------------------------------
// What and which, never the words. `actor` is "owner" or "manager".

export function activityStmt(db, actor, what, ref, n, now) {
  return db.prepare("INSERT INTO activity (at, actor, what, ref, n) VALUES (?1, ?2, ?3, ?4, ?5)")
    .bind(iso(now), actor, String(what).slice(0, 40), String(ref ?? "").slice(0, 80), Math.trunc(Number(n) || 0));
}

// Her own changes are logged beside them, never in their way: a database made before the
// log, or a log that will not take the line, leaves what she did done.
export async function logActivity(db, actor, what, ref, n, now) {
  try {
    await activityStmt(db, actor, what, ref, n, now).run();
    return true;
  } catch {
    return false;
  }
}

// ---- the manager's key ---------------------------------------------------------------------

// The key a request carries, or null: one indexed read of its hash, whatever the key.
export async function managerFor(db, key) {
  if (typeof key !== "string" || !TOKEN.test(key)) return null;
  const h = await hashToken(key);
  return await orNone(() => db.prepare(
    "SELECT id, state, made_on, last_at, checked_at, writes_day, writes FROM manager_keys WHERE key_hash = ?1")
    .bind(h).first(), null);
}

// Every key, newest first, for her Links page: its id, state and days, never its hash.
export async function managerKeys(db) {
  const rows = await orNone(async () => (await db.prepare(
    "SELECT id, state, made_on, last_at, checked_at FROM manager_keys ORDER BY state = 'off', made_on DESC, id")
    .all()).results || [], []);
  return rows.map(r => ({ id: r.id, state: r.state, made_on: r.made_on, last_at: r.last_at || "",
                          checked_at: r.checked_at || "" }));
}

// Pause, resume or turn off a key; a key turned off stays off. The number changed: 0 for a key
// already in that state, or off.
export async function setKeyState(db, id, state) {
  if (!LINK_ID.test(String(id)) || !["active", "paused", "off"].includes(state)) return 0;
  const r = await orNone(() => db.prepare(
    "UPDATE manager_keys SET state = ?1 WHERE id = ?2 AND state != 'off' AND state != ?1")
    .bind(state, id).run(), null);
  return r?.meta?.changes ?? 0;
}

// `n` writes of the day's cap, raised and checked in the statement that spends them, and only
// while the key is active: true, or false for a key over its cap or switched off meanwhile.
export async function spend(db, mk, n, now) {
  const d = day(now), k = Math.max(1, Math.trunc(n));
  const row = await db.prepare(
    "UPDATE manager_keys SET writes = CASE WHEN writes_day = ?2 THEN writes + ?3 ELSE ?3 END, writes_day = ?2, " +
    "last_at = ?4 WHERE id = ?1 AND state = 'active' AND " +
    "(CASE WHEN writes_day = ?2 THEN writes + ?3 ELSE ?3 END) <= ?5 RETURNING writes")
    .bind(mk.id, d, k, iso(now), MANAGER_WRITES).first();
  return !!row;
}

// The key's state now: why a spend that failed failed.
export async function keyState(db, mk) {
  return await db.prepare("SELECT state FROM manager_keys WHERE id = ?1").bind(mk.id).first("state");
}

// ---- her input, as the manager's key reads it -----------------------------------------------

const ids = (list, most = 500) => (Array.isArray(list) ? list : [])
  .map(Number).filter(x => Number.isSafeInteger(x) && x > 0).slice(0, most);

const trailOf = r => ({ read_at: r.read_at || null, pulled: Number(r.pulled) === 1, status: r.status || null,
                        status_at: r.status_at || null, reply: r.reply || "", reply_at: r.reply_at || null });

// What the laptop is given: her answers and messages numbered after its cursor (`after`, the
// highest id of each it holds), and any not read yet whatever their number -- so a read
// whose mark did not land is given again. An answer carries its entry as it was drawn (the
// card's JSON text), and every item its trail. `checked_at` is kept: Home shows when the
// manager last asked.
export async function inbox(db, mk, after, now, most = INBOX_MOST) {
  const a = Math.max(0, Math.trunc(Number(after?.answer) || 0));
  const m = Math.max(0, Math.trunc(Number(after?.message) || 0));
  const answers = (await db.prepare(
    "SELECT x.id, x.key, x.answer, x.note, x.hidden, x.at, x.pulled, a.card, r.read_at, r.status, r.status_at, " +
    "r.reply, r.reply_at FROM ask_answers x LEFT JOIN asks a ON a.key = x.key LEFT JOIN receipts r " +
    "ON r.kind = 'answer' AND r.ref = x.id WHERE x.id > ?1 OR (x.pulled = 0 AND r.read_at IS NULL) " +
    "ORDER BY x.id LIMIT ?2").bind(a, most + 1).all()).results || [];
  const messages = (await db.prepare(
    "SELECT m.id, m.note, m.hidden, m.at, r.read_at, r.status, r.status_at, r.reply, r.reply_at FROM messages m " +
    "LEFT JOIN receipts r ON r.kind = 'message' AND r.ref = m.id WHERE m.id > ?1 OR r.read_at IS NULL " +
    "ORDER BY m.id LIMIT ?2").bind(m, most + 1).all()).results || [];
  await db.prepare("UPDATE manager_keys SET checked_at = ?1, last_at = ?1 WHERE id = ?2").bind(iso(now), mk.id).run();
  return {
    answers: answers.slice(0, most).map(r => ({
      id: r.id, key: r.key, answer: r.answer, note: r.note || "", hidden: Number(r.hidden) || 0, at: r.at,
      card: r.card || null, unread: !r.read_at && Number(r.pulled) !== 1, trail: trailOf(r) })),
    messages: messages.slice(0, most).map(r => ({
      id: r.id, note: r.note || "", hidden: Number(r.hidden) || 0, at: r.at, unread: !r.read_at, trail: trailOf(r) })),
    more: answers.length > most || messages.length > most,
  };
}

// MARKED READ: a receipt for each named item not read yet, its moment now, and an answer
// marked pulled as the wrangler pull marks one, in one batch. An answer pulled before
// receipts existed is left as it is: when it was read is not known, and is not made up.
export async function markRead(db, { answers = [], messages = [] } = {}, now) {
  const a = JSON.stringify(ids(answers)), m = JSON.stringify(ids(messages)), t = iso(now);
  const r = await db.batch([
    db.prepare("INSERT INTO receipts (kind, ref, read_at) SELECT 'answer', x.id, ?2 FROM ask_answers x " +
      "WHERE x.id IN (SELECT value FROM json_each(?1)) AND x.pulled = 0 ON CONFLICT (kind, ref) DO NOTHING").bind(a, t),
    db.prepare("UPDATE ask_answers SET pulled = 1 WHERE pulled = 0 AND id IN (SELECT value FROM json_each(?1))").bind(a),
    db.prepare("INSERT INTO receipts (kind, ref, read_at) SELECT 'message', x.id, ?2 FROM messages x " +
      "WHERE x.id IN (SELECT value FROM json_each(?1)) ON CONFLICT (kind, ref) DO NOTHING").bind(m, t),
  ]);
  const out = { answers: r[0]?.meta?.changes ?? 0, messages: r[2]?.meta?.changes ?? 0 };
  if (out.answers + out.messages) await activityStmt(db, "manager", "read", "", out.answers + out.messages, now).run();
  return out;
}

// A STATUS AND A REPLY on one item: either or both, each as given (`null` keeps what was
// there). The item read now if it was not before. { ok } or { ok: false, why: "gone" }.
export async function replyTo(db, { kind, id, status = null, reply = null }, now) {
  const table = kind === "answer" ? "ask_answers" : kind === "message" ? "messages" : null;
  if (!table || !Number.isSafeInteger(id) || id < 1) return { ok: false, why: "gone" };
  if (!await db.prepare(`SELECT 1 AS y FROM ${table} WHERE id = ?1`).bind(id).first()) return { ok: false, why: "gone" };
  const t = iso(now);
  const stmts = [
    db.prepare("INSERT INTO receipts (kind, ref, read_at, status, status_at, reply, reply_at) VALUES (?1, ?2, ?3, ?4, " +
      "CASE WHEN ?4 IS NULL THEN NULL ELSE ?3 END, COALESCE(?5, ''), CASE WHEN ?5 IS NULL THEN NULL ELSE ?3 END) " +
      "ON CONFLICT (kind, ref) DO UPDATE SET status = COALESCE(?4, receipts.status), " +
      "status_at = CASE WHEN ?4 IS NULL THEN receipts.status_at ELSE ?3 END, " +
      "reply = CASE WHEN ?5 IS NULL THEN receipts.reply ELSE ?5 END, " +
      "reply_at = CASE WHEN ?5 IS NULL THEN receipts.reply_at ELSE ?3 END").bind(kind, id, t, status, reply),
    activityStmt(db, "manager", "reply", `${kind}:${id}`, 0, now),
  ];
  if (kind === "answer") stmts.splice(1, 0, db.prepare("UPDATE ask_answers SET pulled = 1 WHERE id = ?1 AND pulled = 0").bind(id));
  await db.batch(stmts);
  return { ok: true };
}

// ---- the dashboard's records ------------------------------------------------------------------
// Each kind's table and its columns beside key, digest and updated_at; which are JSON.
export const RECORDS = {
  release: { table: "releases", cols: ["state", "live_at", "title", "readers", "pages", "behind", "preview", "note"],
             json: ["readers", "pages", "behind"] },
  roadmap: { table: "roadmap", cols: ["lane", "ord", "title", "status", "aim", "was_aim", "slip_why", "waits_on", "note"],
             json: ["waits_on"] },
  issue: { table: "issues", cols: ["status", "began_at", "ended_at", "title", "saw", "why", "back", "check_added", "checks"],
           json: ["checks"] },
};

// Records already checked and cleaned (manager.js checkRecord), each with its digest: those
// whose digest differs from the one kept written, each with a line of the log, in one batch.
export async function putRecords(db, kind, records, now) {
  const R = RECORDS[kind];
  const have = new Map(((await db.prepare(`SELECT key, digest FROM ${R.table} WHERE key IN ` +
    "(SELECT value FROM json_each(?1))").bind(JSON.stringify(records.map(r => r.key))).all()).results || [])
    .map(r => [r.key, r.digest]));
  const changed = records.filter(r => have.get(r.key) !== r.digest);
  if (!changed.length) return { written: [], same: records.length };
  const cols = R.cols, n = cols.length;
  const sql = `INSERT INTO ${R.table} (key, ${cols.join(", ")}, digest, updated_at) VALUES (` +
    Array.from({ length: n + 3 }, (_, i) => `?${i + 1}`).join(", ") + ") ON CONFLICT (key) DO UPDATE SET " +
    [...cols, "digest", "updated_at"].map(c => `${c} = excluded.${c}`).join(", ");
  const stmts = [];
  for (const r of changed) {
    const vals = cols.map(c => (R.json.includes(c) ? JSON.stringify(r[c]) : r[c]));
    stmts.push(db.prepare(sql).bind(r.key, ...vals, r.digest, iso(now)));
    stmts.push(activityStmt(db, "manager", `put.${kind}`, r.key, 0, now));
  }
  await db.batch(stmts);
  return { written: changed.map(r => r.key), same: records.length - changed.length };
}

// Every record of a kind whose key `keep` does not name, removed, each with a line of the log.
export async function pruneRecords(db, kind, keep, now) {
  const R = RECORDS[kind];
  const k = JSON.stringify(keep);
  const gone = ((await db.prepare(`SELECT key FROM ${R.table} WHERE key NOT IN (SELECT value FROM json_each(?1)) ` +
    "ORDER BY key").bind(k).all()).results || []).map(r => r.key);
  if (!gone.length) return [];
  await db.batch([...gone.map(key => activityStmt(db, "manager", `prune.${kind}`, key, 0, now)),
                  db.prepare(`DELETE FROM ${R.table} WHERE key NOT IN (SELECT value FROM json_each(?1))`).bind(k)]);
  return gone;
}

function recordOut(kind, r) {
  const R = RECORDS[kind], out = { key: r.key };
  for (const c of R.cols) out[c] = R.json.includes(c) ? parse(r[c], []) : (r[c] ?? null);
  out.updated_at = r.updated_at;
  return out;
}

// Every record, as the dashboard draws them: releases waiting first, then the live ones newest
// first; the roadmap lane by lane in each lane's order; issues open first, then the fixed ones
// brought back latest first.
export async function records(db, kind) {
  const order = {
    release: "state = 'live', COALESCE(live_at, updated_at) DESC, key",
    roadmap: "CASE lane WHEN 'now' THEN 0 WHEN 'next' THEN 1 WHEN 'later' THEN 2 ELSE 3 END, ord, key",
    issue: "status = 'fixed', COALESCE(ended_at, began_at) DESC, key",
  }[kind];
  const rows = await orNone(async () => (await db.prepare(
    `SELECT key, ${RECORDS[kind].cols.join(", ")}, updated_at FROM ${RECORDS[kind].table} ORDER BY ${order}`)
    .all()).results || [], []);
  return rows.map(r => recordOut(kind, r));
}

// ---- her side: messages, trails, Home ----------------------------------------------------------

// HER MESSAGE, kept only a second or more after her last (GAP_MS), read again in the statement
// that writes it. { ok: true, id } or { ok: false, why }: "empty", "long", "fast", or "unready"
// (a database made before the table).
export async function sendMessage(db, link, note, now) {
  const text = String(note?.text ?? "");
  if (!text.trim()) return { ok: false, why: "empty" };
  if (text.length > ASK_NOTE_MOST) return { ok: false, why: "long" };
  const t = iso(now), gap = iso(new Date(now.getTime() - GAP_MS));
  let row;
  try {
    row = await db.prepare("INSERT INTO messages (link, note, hidden, at) SELECT ?1, ?2, ?3, ?4 " +
      "WHERE NOT EXISTS (SELECT 1 FROM messages WHERE link = ?1 AND at > ?5) RETURNING id")
      .bind(link.id, text, note?.hidden ? 1 : 0, t, gap).first();
  } catch (e) {
    if (noTable(e)) return { ok: false, why: "unready" };
    throw e;
  }
  return row ? { ok: true, id: row.id } : { ok: false, why: "fast" };
}

// Her messages, newest first, each with its trail.
export async function messageList(db, most = 100) {
  const rows = await orNone(async () => (await db.prepare(
    "SELECT m.id, m.note, m.at, r.read_at, r.status, r.status_at, r.reply, r.reply_at FROM messages m " +
    "LEFT JOIN receipts r ON r.kind = 'message' AND r.ref = m.id ORDER BY m.id DESC LIMIT ?1").bind(most).all())
    .results || [], []);
  return rows.map(r => ({ id: r.id, note: r.note || "", at: r.at, trail: trailOf(r) }));
}

// Each entry's latest answer given its id and its trail (askList's rows, as the route sends them).
export async function withTrails(db, asks) {
  const rows = await orNone(async () => (await db.prepare(
    "SELECT x.key, x.id, x.pulled, r.read_at, r.status, r.status_at, r.reply, r.reply_at FROM ask_answers x " +
    "LEFT JOIN receipts r ON r.kind = 'answer' AND r.ref = x.id WHERE x.id IN " +
    "(SELECT MAX(id) FROM ask_answers GROUP BY key)").all()).results || [], null);
  if (!rows) return asks;
  const by = new Map(rows.map(r => [r.key, r]));
  return asks.map(k => {
    const r = k.answer && by.get(k.key);
    return r ? { ...k, answer: { ...k.answer, id: r.id, trail: trailOf(r) } } : k;
  });
}

// What Home and Your input say of the manager: when it last read her input (the latest
// receipt) and last asked for it, its key's state, and how many of her items are in progress
// and done (done this week too). null before the tables.
export async function claudeState(db, now) {
  const r = await orNone(() => db.prepare(
    "SELECT (SELECT MAX(read_at) FROM receipts) AS read_at, (SELECT MAX(checked_at) FROM manager_keys) AS checked_at, " +
    "(SELECT state FROM manager_keys ORDER BY state = 'off', made_on DESC, id LIMIT 1) AS key_state, " +
    "(SELECT COUNT(*) FROM receipts WHERE status = 'progress') AS progress, " +
    "(SELECT COUNT(*) FROM receipts WHERE status = 'done') AS done, " +
    "(SELECT COUNT(*) FROM receipts WHERE status = 'done' AND status_at > ?1) AS done_week")
    .bind(iso(new Date(now.getTime() - WEEK))).first(), null);
  return r ? { read_at: r.read_at || null, checked_at: r.checked_at || null, key: r.key_state || null,
               progress: Number(r.progress) || 0, done: Number(r.done) || 0, done_week: Number(r.done_week) || 0 }
           : null;
}

// How many people follow bills, and how many confirmed in the last seven days (the state's
// dates, as subscribers.confirmed_on keeps them): null where FOLLOW_DB is not bound or will not
// read. Counts alone.
export async function followers(env, now) {
  const db = env.FOLLOW_DB;
  if (!db) return null;
  try {
    const since = addDays(nhClock(now).date, -7);
    const week = Number(await db.prepare("SELECT COUNT(*) AS n FROM subscribers WHERE confirmed_on > ?1")
      .bind(since).first("n")) || 0;
    return { count: await countConfirmed(db), week };
  } catch {
    return null;
  }
}

// When the next night starts: NIGHT_CRON's minute and hour, today or tomorrow (UTC).
export function nextNight(now) {
  const [mm, hh] = NIGHT_CRON.split(" ").map(Number);
  const t = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), hh, mm));
  if (t.getTime() <= now.getTime()) t.setUTCDate(t.getUTCDate() + 1);
  return iso(t);
}

// HOME: what waits (the count, and the first three in her list's order), the manager's state,
// followers, the open issues, the latest update and one waiting, and the next night.
export async function homeView(db, env, now, waiting) {
  const top = await orNone(async () => (await db.prepare(
    "SELECT a.key, a.card FROM asks a WHERE a.state = 'open' AND NOT EXISTS (SELECT 1 FROM ask_answers x " +
    "WHERE x.key = a.key) ORDER BY a.ord, a.key LIMIT 3").all()).results || [], []);
  const open = await orNone(async () => (await db.prepare(
    "SELECT key, title, status, began_at FROM issues WHERE status != 'fixed' ORDER BY began_at DESC, key")
    .all()).results || [], []);
  const live = await orNone(() => db.prepare("SELECT key, title, live_at FROM releases WHERE state = 'live' " +
    "ORDER BY live_at DESC, key LIMIT 1").first(), null);
  const held = await orNone(() => db.prepare("SELECT key, title, preview FROM releases WHERE state = 'waiting' " +
    "ORDER BY updated_at DESC, key LIMIT 1").first(), null);
  return {
    waiting,
    top: top.map(r => { const c = parse(r.card, {}); return { key: r.key, title: String(c.title || r.key),
                                                             section: String(c.section || "") }; }),
    claude: await claudeState(db, now),
    followers: await followers(env, now),
    issues: open.map(r => ({ key: r.key, title: r.title, status: r.status, began_at: r.began_at })),
    release: live ? { key: live.key, title: live.title, live_at: live.live_at } : null,
    waiting_release: held ? { key: held.key, title: held.title, preview: held.preview || "" } : null,
    night: nextNight(now),
  };
}

// THE ROADMAP: its items, and the entries of hers they wait on: each one's title, and whether
// it is still asked and answered.
export async function roadmapView(db) {
  const items = await records(db, "roadmap");
  const keys = [...new Set(items.flatMap(i => (Array.isArray(i.waits_on) ? i.waits_on : [])))];
  const rows = keys.length ? await orNone(async () => (await db.prepare(
    "SELECT a.key, a.card, a.state, EXISTS (SELECT 1 FROM ask_answers x WHERE x.key = a.key) AS answered " +
    "FROM asks a WHERE a.key IN (SELECT value FROM json_each(?1))").bind(JSON.stringify(keys)).all()).results || [], [])
    : [];
  const asks = {};
  for (const r of rows) asks[r.key] = { title: String(parse(r.card, {}).title || r.key), open: r.state === "open",
                                        answered: Number(r.answered) === 1 };
  return { items, asks };
}

// ACTIVITY, newest first, `most` at a time before the row `before` (0: from the newest), each
// with the name of what it names where that is still kept: a link's name, an entry's title, a
// record's title. Her own page alone reads it.
export async function activityList(db, before = 0, most = 50) {
  const b = Math.max(0, Math.trunc(Number(before) || 0));
  const rows = await orNone(async () => (await db.prepare(
    "SELECT a.id, a.at, a.actor, a.what, a.ref, a.n, CASE " +
    "WHEN a.what LIKE 'link.%' THEN (SELECT name FROM links WHERE id = a.ref) " +
    "WHEN a.what = 'answer' THEN (SELECT json_extract(card, '$.title') FROM asks WHERE key = a.ref) " +
    "WHEN a.what IN ('put.release', 'prune.release') THEN (SELECT title FROM releases WHERE key = a.ref) " +
    "WHEN a.what IN ('put.roadmap', 'prune.roadmap') THEN (SELECT title FROM roadmap WHERE key = a.ref) " +
    "WHEN a.what IN ('put.issue', 'prune.issue') THEN (SELECT title FROM issues WHERE key = a.ref) " +
    "END AS label FROM activity a WHERE (?1 = 0 OR a.id < ?1) ORDER BY a.id DESC LIMIT ?2")
    .bind(b, most + 1).all()).results || [], null);
  if (!rows) return { rows: [], more: false, ready: false };
  const shown = rows.slice(0, most);
  // A device's row (the admin sign-in) is named for the device: its browser and system, never more.
  const devices = await deviceLabels(db, shown);
  return { rows: shown.map((r, i) => ({ id: r.id, at: r.at, actor: r.actor, what: r.what, ref: r.ref,
                                       n: Number(r.n) || 0,
                                       label: r.label == null ? devices[i] : String(r.label) })),
           more: rows.length > most, ready: true };
}
