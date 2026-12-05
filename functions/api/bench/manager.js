// GRANITE_VERSION: 2026-12-05.1
/*
 * POST /api/bench/manager -- the manager's key (the design's D3, approved on
 * 5 December 2026): what the laptop uses to read the owner's input over the
 * site itself, with no wrangler and no Cloudflare login, and to keep the
 * dashboard's records. src/checks/bench_pull.py is its one caller.
 *
 * THE KEY TRAVELS IN A HEADER, "Authorization: Bearer <key>", never in an
 * address, so no log of an address ever holds it; only its SHA-256 is kept
 * (manager_keys). Not a page's route: a request that says where it came from
 * (Origin, or Sec-Fetch-Site, which every browser sends) is refused 403. An
 * unknown key, or none, is 401; a key she paused or turned off on her Links
 * page is 403 { why: "paused" | "off" }.
 *
 * Body, JSON of at most MANAGER_BODY (256 KiB): { action, ... }:
 *   inbox  after: {answer, message}   her answers and messages numbered after
 *                                     the laptop's cursor, and any not read
 *                                     yet, each with its trail; more: true
 *                                     when there are more than 200 of a kind
 *   read   answers: [id], messages: [id]   each marked read now (a receipt),
 *                                     an answer marked pulled too
 *   reply  kind, id, status, reply    an item's status ("progress", "done")
 *                                     and the reply to it, either or both
 *   put    kind, records: [...]       releases ("release"), roadmap items
 *                                     ("roadmap") or issues ("issue"), 50 at
 *                                     most, each checked here whole (checkRecord)
 *                                     and written only where it changed
 *   prune  kind, keep: [key]          every record of the kind not named, removed
 *   look                              every record, as the dashboard holds them
 * Every write is spent from the key's 2,000 a day (spend), counted and checked
 * in the statement that spends it: 429 past it.
 *
 * WHAT THE KEY CANNOT DO, by having no way to: answer or change an entry of
 * hers, make or change a link, send an email, approve anything, or read
 * anything of a contributor's. Her own link's routes do not know it (it is no
 * link's token), and it knows no route but this one.
 */

import { longNote } from "./asks.js";
import { KEEP_MOST, MANAGER_BODY, RECORDS, RECORDS_MOST, REPLY_MOST, STATUSES, inbox, keyState, managerFor,
         markRead, pruneRecords, putRecords, records, replyTo, spend } from "../../../workers/bench/admin.js";
import { ASK_KEY, iso } from "../../../workers/bench/store.js";
import { LINK_RULE } from "../../../workers/bench/page.js";
import { clock, errName, json, note, notHere, oneNote, plain, readJson, rightPlace }
  from "../../../workers/bench/common.js";

const PATH = "/api/bench/manager";
const LINK = new RegExp(LINK_RULE);
const MOMENT = /^\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d{1,3})?)?Z$/;
const MONTH = /^\d{4}-(?:0[1-9]|1[0-2])$/;

// The key a request carries in its Authorization header, or null.
export function bearer(request) {
  const m = /^Bearer ([A-Za-z0-9_-]{43})$/.exec(request.headers.get("Authorization") || "");
  return m ? m[1] : null;
}

// ---- a record, checked whole ----------------------------------------------------------------
// The fields each kind may have, in the order its digest is taken; anything else is refused,
// so a field misspelt in a file on the laptop is said rather than dropped.
export const FIELDS = {
  release: ["key", "state", "live_at", "title", "readers", "pages", "behind", "preview", "note"],
  roadmap: ["key", "lane", "ord", "title", "status", "aim", "was_aim", "slip_why", "waits_on", "note"],
  issue: ["key", "status", "began_at", "ended_at", "title", "saw", "why", "back", "check_added", "checks"],
};

class Bad extends Error {}
const bad = why => { throw new Bad(why); };

// One line: the report box's cleaning, whitespace run together; `need`: not empty.
function line(v, name, most, need = false) {
  if (v === undefined || v === null) return need ? bad(`${name}: missing`) : "";
  if (typeof v !== "string") bad(`${name}: not text`);
  if (v.length > most) bad(`${name}: over ${most} characters`);
  const t = oneNote(longNote(v, most), most).text;
  if (need && !t) bad(`${name}: empty`);
  return t;
}

// Several lines: her notes' cleaning (asks.js longNote).
function text(v, name, most) {
  if (v === undefined || v === null) return "";
  if (typeof v !== "string") bad(`${name}: not text`);
  if (v.length > most) bad(`${name}: over ${most} characters`);
  return longNote(v, most).text;
}

function oneOf(v, name, allowed) {
  if (!allowed.includes(v)) bad(`${name}: one of ${allowed.join(", ")}`);
  return v;
}

function moment(v, name, need) {
  if (v === undefined || v === null || v === "") return need ? bad(`${name}: missing`) : null;
  if (typeof v !== "string" || !MOMENT.test(v) || Number.isNaN(Date.parse(v))) bad(`${name}: not a moment in UTC`);
  return new Date(v).toISOString();
}

function month(v, name) {
  if (v === undefined || v === null || v === "") return "";
  if (typeof v !== "string" || !MONTH.test(v)) bad(`${name}: not a month (YYYY-MM)`);
  return v;
}

function list(v, name, most, each) {
  if (v === undefined || v === null) return [];
  if (!Array.isArray(v)) bad(`${name}: not a list`);
  if (v.length > most) bad(`${name}: over ${most} entries`);
  return v.map((x, i) => each(x, `${name}[${i}]`));
}

function url(v, name, need) {
  if (v === undefined || v === null || v === "") return need ? bad(`${name}: missing`) : "";
  if (typeof v !== "string" || v.length > 400 || !LINK.test(v)) bad(`${name}: not an address the page links to`);
  return v;
}

function page(v, name) {
  if (!v || typeof v !== "object" || Array.isArray(v)) bad(`${name}: not {label, url}`);
  const extra = Object.keys(v).filter(k => k !== "label" && k !== "url");
  if (extra.length) bad(`${name}: no field ${extra[0]}`);
  return { label: line(v.label, `${name}.label`, 120, true), url: url(v.url, `${name}.url`, true) };
}

const CHECK = {
  release: r => {
    const state = oneOf(r.state, "state", ["waiting", "live"]);
    const at = moment(r.live_at, "live_at", state === "live");
    if (state === "waiting" && at) bad("live_at: a release waiting has not gone live");
    return { key: r.key, state, live_at: at, title: line(r.title, "title", 160, true),
             readers: list(r.readers, "readers", 20, (x, n) => line(x, n, 400, true)),
             pages: list(r.pages, "pages", 12, page),
             behind: list(r.behind, "behind", 30, (x, n) => line(x, n, 400, true)),
             preview: url(r.preview, "preview", false), note: line(r.note, "note", 300) };
  },
  roadmap: r => {
    const ord = r.ord === undefined ? 0 : r.ord;
    if (!Number.isSafeInteger(ord) || ord < 0 || ord > 100000) bad("ord: a whole number from 0 to 100000");
    const was = month(r.was_aim, "was_aim"), why = line(r.slip_why, "slip_why", 400);
    if (was && !why) bad("slip_why: an aim that slipped says why");
    if (why && !was) bad("was_aim: a reason for a slip names the aim it slipped from");
    return { key: r.key, lane: oneOf(r.lane, "lane", ["now", "next", "later", "parked"]), ord,
             title: line(r.title, "title", 160, true),
             status: oneOf(r.status, "status", ["planned", "designing", "building", "testing", "waiting", "live"]),
             aim: month(r.aim, "aim"), was_aim: was, slip_why: why,
             waits_on: list(r.waits_on, "waits_on", 12, (x, n) => {
               if (typeof x !== "string" || !ASK_KEY.test(x)) bad(`${n}: not an entry's key`);
               return x;
             }),
             note: line(r.note, "note", 400) };
  },
  issue: r => {
    const status = oneOf(r.status, "status", ["watching", "progress", "fixed"]);
    return { key: r.key, status, began_at: moment(r.began_at, "began_at", true),
             ended_at: moment(r.ended_at, "ended_at", status === "fixed"), title: line(r.title, "title", 160, true),
             saw: text(r.saw, "saw", 1200), why: text(r.why, "why", 1200), back: text(r.back, "back", 1200),
             check_added: line(r.check_added, "check_added", 400),
             checks: list(r.checks, "checks", 8, (x, n) => line(x, n, 80, true)) };
  },
};

async function sha256(s) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(d)].map(x => x.toString(16).padStart(2, "0")).join("");
}

// { ok: true, rec } -- the record cleaned, in its fields' order, with its digest -- or
// { ok: false, why }, naming the field.
export async function checkRecord(kind, raw) {
  try {
    if (!Object.hasOwn(CHECK, kind)) bad("kind: release, roadmap or issue");
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) bad("not a record");
    const extra = Object.keys(raw).filter(k => !FIELDS[kind].includes(k));
    if (extra.length) bad(`no field ${extra[0]}`);
    if (typeof raw.key !== "string" || !ASK_KEY.test(raw.key)) bad("key: 3 to 60 small letters, digits and hyphens");
    const c = CHECK[kind](raw);
    const rec = {};
    for (const f of FIELDS[kind]) rec[f] = c[f];
    return { ok: true, rec: { ...rec, digest: await sha256(JSON.stringify(rec)) } };
  } catch (e) {
    if (e instanceof Bad) return { ok: false, why: e.message };
    throw e;
  }
}

// A key over its day's writes is 429; one switched off since it was read, 403.
async function refused(db, mk) {
  const s = await keyState(db, mk);
  if (s !== "active") {
    note(`manager.refused.${s === "paused" ? "paused" : "off"}`);
    return json(403, { why: s === "paused" ? "paused" : "off" });
  }
  note("manager.refused.cap");
  return json(429, { why: "cap" });
}

export async function onRequest({ request, env }) {
  if (!env.BENCH_DB || !rightPlace(request, env, PATH)) return notHere();
  if (request.method !== "POST") return plain(405, "POST only\n", { Allow: "POST" });
  if (request.headers.get("Origin") || request.headers.get("Sec-Fetch-Site")) return plain(403, "Forbidden\n");
  try {
    const db = env.BENCH_DB, now = clock(env);
    const mk = await managerFor(db, bearer(request));
    if (!mk) {
      note("manager.refused.key");
      return json(401, { why: "key" });
    }
    if (mk.state !== "active") {
      note(`manager.refused.${mk.state === "paused" ? "paused" : "off"}`);
      return json(403, { why: mk.state === "paused" ? "paused" : "off" });
    }
    const body = await readJson(request, MANAGER_BODY);
    if (!body) {
      note("manager.refused.body");
      return json(400, { why: "body" });
    }
    const action = String(body.action || "");
    if (action === "inbox") {
      const got = await inbox(db, mk, body.after, now);
      note("manager.inbox", got.answers.length + got.messages.length);
      return json(200, { ...got, now: iso(now) });
    }
    if (action === "look") {
      note("manager.look");
      return json(200, { releases: await records(db, "release"), roadmap: await records(db, "roadmap"),
                         issues: await records(db, "issue") });
    }
    if (action === "read") {
      if (!await spend(db, mk, 1, now)) return refused(db, mk);
      const n = await markRead(db, { answers: body.answers, messages: body.messages }, now);
      note("manager.read", n.answers + n.messages);
      return json(200, { marked: n });
    }
    if (action === "reply") {
      const kind = body.kind, id = Number(body.id);
      const status = body.status === undefined || body.status === null ? null : body.status;
      if (!["answer", "message"].includes(kind) || !Number.isSafeInteger(id) || id < 1 ||
          (status !== null && !STATUSES.includes(status)) || (body.reply != null && typeof body.reply !== "string"))
        return json(400, { why: "bad" });
      if (typeof body.reply === "string" && body.reply.length > REPLY_MOST) return json(400, { why: "long" });
      const reply = typeof body.reply === "string" ? longNote(body.reply, REPLY_MOST).text : null;
      if (status === null && reply === null) return json(400, { why: "bad" });
      if (!await spend(db, mk, 1, now)) return refused(db, mk);
      const r = await replyTo(db, { kind, id, status, reply }, now);
      note(r.ok ? "manager.replied" : "manager.refused.gone");
      return r.ok ? json(200, { ok: true }) : json(409, { why: "gone" });
    }
    if (action === "put" || action === "prune") {
      const kind = body.kind;
      if (!Object.hasOwn(RECORDS, kind)) return json(400, { why: "kind" });
      if (action === "prune") {
        const keep = body.keep;
        if (!Array.isArray(keep) || keep.length > KEEP_MOST || !keep.every(k => typeof k === "string" && ASK_KEY.test(k)))
          return json(400, { why: "keep" });
        if (!await spend(db, mk, 1, now)) return refused(db, mk);
        const gone = await pruneRecords(db, kind, keep, now);
        note("manager.pruned", gone.length);
        return json(200, { removed: gone });
      }
      const given = body.records;
      if (!Array.isArray(given) || !given.length || given.length > RECORDS_MOST) return json(400, { why: "records" });
      const recs = [];
      for (const [i, raw] of given.entries()) {
        const c = await checkRecord(kind, raw);
        if (!c.ok) {
          note("manager.refused.record");
          return json(400, { why: "record", at: i, field: c.why });
        }
        recs.push(c.rec);
      }
      if (new Set(recs.map(r => r.key)).size !== recs.length) return json(400, { why: "a key twice" });
      if (!await spend(db, mk, 1 + recs.length, now)) return refused(db, mk);
      const r = await putRecords(db, kind, recs, now);
      note("manager.put", r.written.length);
      return json(200, r);
    }
    return json(400, { why: "no such action" });
  } catch (e) {
    note(`manager.error.${errName(e)}`);
    return json(503, { error: "unavailable" });
  }
}
