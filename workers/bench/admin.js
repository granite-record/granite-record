// GRANITE_VERSION: 2026-12-05.7
/*
 * The admin dashboard's database calls (schema.sql, THE ADMIN DASHBOARD of
 * 5 December 2026), on BENCH_DB: what her own link's six tabs read
 * (functions/api/bench/admin.js), her messages and each item's trail
 * (functions/api/bench/asks.js), the manager's key and its switch
 * (functions/api/bench/manager.js, functions/api/bench/links.js), and the
 * activity log. Every value is bound, never written into the SQL; a table's
 * name is one of this file's own constants.
 *
 * ONE COUNT FROM ANOTHER DATABASE. Home and Visitors show how many people follow
 * bills: workers/follow/store.js countConfirmed, the figure /api/follow/count
 * already publishes, and how many confirmed in the last seven days -- two
 * numbers, read only where FOLLOW_DB is bound, and nothing else of it.
 *
 * A DATABASE MADE BEFORE THESE TABLES reads as holding nothing yet (store.js
 * orNone): no key, no messages, no trail, no records, and her bench as it was.
 *
 * WHAT THE WATCH MEASURED (watchView): the watch Worker (workers/watch/, the
 * design's D5) writes its looks at the site, Healthchecks' checks, the nights
 * and the days' visits and followers to this database, and Home, Visitors and
 * Site read them here (visitorsView the visits, their sources and the pages). What it has not measured -- a table not loaded, or no row in it
 * yet -- is sent as nothing, and the page says "not measured yet", never a
 * number. What nothing measures (the bills' refresh, the most-read pages, the
 * reports waiting, the files deployed) is in no answer at all.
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

// READERS' REPORTS (the owner, 25 December 2026: "put reports in the bench so I can see them as
// well and observe if there is a pattern"), read where functions/api/report.js keeps them (DB,
// env.DB) and copied nowhere, so they go when the week the About page promises is up and a
// compile has deleted them (compile_reports.py). `rows`, newest first, are what was sent, the
// reader's words among it, which nobody has screened: the page draws them as text and links
// nothing in them. `n` is how many came in the last 7 and 30 days and since the first, from
// report_days, which holds a count a day and no report. `by` is what they were about and which
// kinds of page, this month, last month and in all, from report_subjects, which outlives the
// reports and holds no page and no words: null on a database made before that table. The whole
// is null where DB is not bound or will not read. `words` false leaves the rows and `by` out:
// Home wants the counts alone.
export const REPORTS_SHOWN = 100;
export async function reportsView(env, now, { words = false } = {}) {
  const db = env.DB;
  if (!db) return null;
  try {
    const today = now.toISOString().slice(0, 10);       // report_days counts by the UTC day
    const c = await db.prepare("SELECT MIN(day) AS first, COALESCE(SUM(n), 0) AS total, " +
      "COALESCE(SUM(CASE WHEN day > ?1 THEN n ELSE 0 END), 0) AS d7, " +
      "COALESCE(SUM(CASE WHEN day > ?2 THEN n ELSE 0 END), 0) AS d30 FROM report_days")
      .bind(addDays(today, -7), addDays(today, -30)).first();
    const n = { first: c.first || null, total: Number(c.total), d7: Number(c.d7), d30: Number(c.d30) };
    if (!words) return { n };
    const rows = await all(db.prepare("SELECT id, at, record, kind, url, tab, field, note, hidden FROM reports " +
      "ORDER BY id DESC LIMIT ?1").bind(REPORTS_SHOWN));
    return { n, by: await reportSubjects(db, now), rows: rows.map(r => ({ ...r, hidden: Number(r.hidden) === 1 })) };
  } catch {
    return null;
  }
}

async function reportSubjects(db, now) {
  const month = nhClock(now).date.slice(0, 7), last = addDays(`${month}-01`, -1).slice(0, 7);
  // `col` is one of the two names below and never a value sent here.
  const by = async col => (await all(db.prepare(`SELECT ${col} AS k, SUM(n) AS total, ` +
    "SUM(CASE WHEN month = ?1 THEN n ELSE 0 END) AS now, SUM(CASE WHEN month = ?2 THEN n ELSE 0 END) AS last " +
    `FROM report_subjects GROUP BY ${col} ORDER BY total DESC, ${col}`).bind(month, last)))
    .map(r => ({ k: r.k, now: Number(r.now), last: Number(r.last), total: Number(r.total) }));
  return await orNone(async () => ({
    since: await db.prepare("SELECT MIN(month) AS m FROM report_subjects").first("m") || null,
    fields: await by("field"), kinds: await by("kind") }), null);
}

// When the next night starts: NIGHT_CRON's minute and hour, today or tomorrow (UTC).
export function nextNight(now) {
  const [mm, hh] = NIGHT_CRON.split(" ").map(Number);
  const t = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), hh, mm));
  if (t.getTime() <= now.getTime()) t.setUTCDate(t.getUTCDate() + 1);
  return iso(t);
}

// ---- what the watch measured (workers/watch/; the design's D5) ----------------------------------

const DAY_MS = 24 * 3600 * 1000;
// How far back Site's uptime, strips and days reach, and the runs it lists.
export const WATCH_DAYS = 90;
export const NIGHTS_SHOWN = 14;
// A look is up where the home page answered 2xx or 3xx (the watch follows a redirect).
const UP = "home_status BETWEEN 200 AND 399";

// A check's down periods from `from` on, out of its flips (oldest first, { at, up }) and its
// state now: before its first flip it was what that flip left, and with no flip it has been
// as it is now all along. [[start, end]], end null where it is down still.
export function downPeriods(flips, status, from) {
  const out = [];
  let down = flips.length ? Number(flips[0].up) === 1 : status === "down";
  let start = down ? from : null;
  for (const f of flips) {
    const up = Number(f.up) === 1;
    if (!up && !down) { down = true; start = f.at < from ? from : f.at; }
    else if (up && down) { out.push([start, f.at]); down = false; }
  }
  if (down) out.push([start, null]);
  return out;
}

const sumOf = (L, k) => L.reduce((n, d) => n + (Number(d[k]) || 0), 0);

// Visits and page views a day: the average of the last seven days counted (to the latest
// counted, `through`; fewer where fewer are), and of the seven before, where all seven are.
export function visitsOf(days) {
  const counted = days.filter(d => d.visits !== null && d.visits !== undefined);
  if (!counted.length) return null;
  const through = counted[counted.length - 1].day;
  const week = counted.filter(d => d.day > addDays(through, -7));
  const prior = counted.filter(d => d.day > addDays(through, -14) && d.day <= addDays(through, -7));
  return { avg: Math.round(sumOf(week, "visits") / week.length), views: Math.round(sumOf(week, "views") / week.length),
           days: week.length, through, before: prior.length === 7 ? Math.round(sumOf(prior, "visits") / 7) : null };
}

// How many follow bills now and 30 days ago, as the watch counted them each day: the first
// and the latest count of the last 30 days, where there are two.
export function followTrend(days, today) {
  const f = days.filter(d => d.followers !== null && d.followers !== undefined && d.day >= addDays(today, -30));
  if (f.length < 2) return null;
  return { now: Number(f[f.length - 1].followers), then: Number(f[0].followers), since: f[0].day };
}

const all = async stmt => (await stmt.all()).results || [];

// A SOURCE'S NAME IN WORDS: a site's many hosts under one name, so that Google's is one row.
const KNOWN = [[/^google(\.[a-z]{2,3}){1,2}$/, "Google"], [/(^|\.)bing\.com$/, "Bing"], [/^duckduckgo\.com$/, "DuckDuckGo"],
  [/(^|\.)search\.yahoo\.com$/, "Yahoo"], [/^mail\.google\.com$/, "Gmail"], [/(^|\.)facebook\.com$/, "Facebook"],
  [/(^|\.)instagram\.com$/, "Instagram"], [/^(t\.co|x\.com|(mobile\.)?twitter\.com)$/, "X (Twitter)"],
  [/(^|\.)reddit\.com$/, "Reddit"], [/(^|\.)linkedin\.com$|^lnkd\.in$/, "LinkedIn"], [/^bsky\.app$|^go\.bsky\.app$/, "Bluesky"],
  [/(^|\.)gc\.nh\.gov$|(^|\.)gencourt\.state\.nh\.us$/, "The General Court's site"]];
export function sourceLabel(name) {
  if (name === "direct") return "Typed in, bookmarked or not named";
  if (name === "other") return "Other";
  const k = KNOWN.find(([re]) => re.test(name));
  return k ? k[1] : name;
}

// WHERE READERS CAME FROM AND WHAT THEY READ, over the last 7 and 30 days counted: the ten
// sources of the most visits, and the ten pages and ten bills most viewed. null until the
// watch has written a day, and on a database made before the table.
const READS_SHOWN = 10, BILL_PATH = /^\/bill\/(\d{4})\/([a-z]+)(\d+)$/;
export async function readsView(db) {
  return await orNone(async () => {
    const through = await db.prepare("SELECT MAX(day) AS day FROM watch_reads").first("day");
    if (!through) return null;
    const from = addDays(through, -30), week = addDays(through, -7);
    const days = Number(await db.prepare("SELECT COUNT(DISTINCT day) AS n FROM watch_reads WHERE day > ?1").bind(from).first("n"));
    const rows = await all(db.prepare("SELECT kind, item AS name, SUM(CASE WHEN kind = 'source' THEN visits ELSE views END) AS n30, " +
      "SUM(CASE WHEN day <= ?2 THEN 0 WHEN kind = 'source' THEN visits ELSE views END) AS n7 " +
      "FROM watch_reads WHERE day > ?1 GROUP BY kind, item").bind(from, week));
    const top = L => L.filter(r => r.n30 > 0).sort((a, b) => b.n7 - a.n7 || b.n30 - a.n30 || (a.name < b.name ? -1 : 1))
      .slice(0, READS_SHOWN);
    const by = new Map();
    for (const r of rows.filter(r => r.kind === "source")) {
      const name = sourceLabel(r.name), t = by.get(name) || { name, n7: 0, n30: 0 };
      t.n7 += Number(r.n7); t.n30 += Number(r.n30);
      by.set(name, t);
    }
    const pages = rows.filter(r => r.kind === "page").map(r => ({ name: r.name, n7: Number(r.n7), n30: Number(r.n30) }));
    return { through, days, sources: top([...by.values()]),
             pages: top(pages.filter(p => p.name !== "other" && !BILL_PATH.test(p.name))),
             bills: top(pages.filter(p => BILL_PATH.test(p.name))).map(p => {
               const [, year, kind, n] = BILL_PATH.exec(p.name);
               return { ...p, path: p.name, name: `${kind.toUpperCase()} ${n} (${year})` };
             }) };
  }, null);
}

// WHAT THE WATCH MEASURED, as Home reads it -- its last look, the build published and since
// when, the last night on main, and the days' visits and followers -- and Site besides (site
// true): uptime over 30 and 90 days, the health checks and their down periods, the last runs
// and 30 days' outcomes, and when each of the watch's reads last ran. Each part null until the
// watch has written one; the whole null on a database made before its tables.
const watchDays = async (db, today) =>
  await all(db.prepare("SELECT day, visits, views, followers FROM watch_days WHERE day > ?1 ORDER BY day")
    .bind(addDays(today, -WATCH_DAYS)));

// VISITORS (the owner, 26 December 2026: the visitor analytics on a tab of their own): the 90
// days' visits and page views, the followers' month, and where readers came from and what they
// read (readsView). null until the watch's tables are loaded, each part until it is counted.
export async function visitorsView(db, now) {
  return await orNone(async () => {
    const today = nhClock(now).date, days = await watchDays(db, today);
    return { visits: visitsOf(days), days: days.length ? days : null, follow30: followTrend(days, today),
             reads: await readsView(db) };
  }, null);
}

export async function watchView(db, now, { site = false } = {}) {
  return await orNone(async () => {
    const back = days => iso(new Date(now.getTime() - days * DAY_MS));
    const from = back(WATCH_DAYS), today = nhClock(now).date;
    const look = await db.prepare("SELECT at, home_status, home_ms, build_status, build_ms FROM watch_probes " +
      "ORDER BY at DESC LIMIT 1").first();
    const pub = await db.prepare("SELECT commit_sha, built, since FROM watch_probes WHERE built IS NOT NULL " +
      "ORDER BY at DESC LIMIT 1").first();
    const days = await watchDays(db, today);
    // The last night: the latest run on main that is not a dry run, by the name nightly.yml's
    // run-name gives a dry run ("nightly (dry run)"), which publishes nothing.
    const main = await db.prepare("SELECT run_id, title, event, branch, status, conclusion, started_at, updated_at " +
      "FROM watch_nights WHERE branch = 'main' AND title NOT LIKE '%dry run%' ORDER BY started_at DESC, run_id DESC " +
      "LIMIT 1").first();
    const out = {
      look: look || null,
      published: pub ? { commit: pub.commit_sha || null, built: pub.built, since: pub.since || null } : null,
      nights: main ? { main } : null,
      visits: visitsOf(days),
      days: days.length ? days : null,
      follow30: followTrend(days, today),
    };
    if (!site) return out;
    const share = async since => db.prepare(`SELECT COUNT(*) AS looks, COALESCE(SUM(CASE WHEN ${UP} THEN 1 ELSE 0 END), 0) ` +
      "AS up FROM watch_probes WHERE at >= ?1").bind(since).first();
    const d30 = await share(back(30)), d90 = await share(from);
    const first = await db.prepare("SELECT MIN(at) AS at FROM watch_probes").first("at");
    const down = await db.prepare(`SELECT at, home_status FROM watch_probes WHERE at >= ?1 AND NOT (${UP}) ` +
      "ORDER BY at DESC LIMIT 1").bind(from).first();
    const checks = await all(db.prepare("SELECT key, label, status, last_ping, read_at FROM watch_checks ORDER BY label, key"));
    const flips = await all(db.prepare("SELECT check_key, at, up FROM watch_flips WHERE at >= ?1 ORDER BY check_key, at")
      .bind(from));
    const runs = await all(db.prepare("SELECT run_id, title, event, branch, status, conclusion, started_at, updated_at " +
      "FROM watch_nights ORDER BY started_at DESC, run_id DESC LIMIT ?1").bind(NIGHTS_SHOWN));
    const ends = await all(db.prepare("SELECT COALESCE(conclusion, status) AS o, COUNT(*) AS n FROM watch_nights " +
      "WHERE started_at >= ?1 GROUP BY o ORDER BY o").bind(back(30)));
    const tasks = await all(db.prepare("SELECT task, at, ok, said, ok_at FROM watch_tasks ORDER BY task"));
    return {
      ...out,
      to: iso(now), from,
      uptime: Number(d90.looks) ? {
        d30: { looks: Number(d30.looks), up: Number(d30.up) }, d90: { looks: Number(d90.looks), up: Number(d90.up) },
        first, down: down ? { at: down.at, status: down.home_status } : null } : null,
      checks: checks.length ? checks.map(c => ({ ...c, down: downPeriods(flips.filter(f => f.check_key === c.key), c.status,
                                                                         from) })) : null,
      nights: runs.length ? { main: main || null, last: runs,
                              d30: Object.fromEntries(ends.map(e => [e.o, Number(e.n)])) } : null,
      tasks: tasks.length ? Object.fromEntries(tasks.map(t => [t.task, { at: t.at, ok: Number(t.ok) === 1, said: t.said,
                                                                         ok_at: t.ok_at || null }])) : null,
    };
  }, null);
}

// HOME: what waits (the count, and the first three in her list's order), the manager's state,
// followers, the open issues, the latest update and one waiting, the next night, and what the
// watch measured.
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
    watch: await watchView(db, now),
    reports: await reportsView(env, now),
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
