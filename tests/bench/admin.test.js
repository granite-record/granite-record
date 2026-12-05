// GRANITE_VERSION: 2026-12-05.2
// Her dashboard's reads (functions/api/bench/admin.js, workers/bench/admin.js), on the fake D1:
// her own link's alone; Home's what waits and the first three, Claude's last read from the
// receipts, followers as two counts and nothing else, the open issues, the latest update and
// the next night; Updates, Roadmap and Site in their order; the activity log, what and which
// and never the words; and a database made before the dashboard's tables, on which Home, her
// list, her links and the bench work as they did. Every token and key is made at run time.

import test from "node:test";
import assert from "node:assert/strict";
import { onRequest as adminFn } from "../../functions/api/bench/admin.js";
import { onRequest as asksFn } from "../../functions/api/bench/asks.js";
import { onRequest as linksFn } from "../../functions/api/bench/links.js";
import { onRequest as nextFn } from "../../functions/api/bench/next.js";
import { onRequest as managerFn } from "../../functions/api/bench/manager.js";
import { NIGHT_CRON, nextNight } from "../../workers/bench/admin.js";
import { FakeD1 } from "../follow/fake_d1.js";
import { ADMIN_TEST_EMAIL, SITE, T0, addLink, addManagerKey, askCard, benchBeforeDashboard, loadAsks, loadPack, makeBench,
         signedIn } from "./world.js";

const ROUTES = { "/api/bench/admin": adminFn, "/api/bench/asks": asksFn, "/api/bench/links": linksFn,
                 "/api/bench/next": nextFn };
const LIST = [
  { key: "nav-rows", section: "release", ord: 1, card: askCard() },
  { key: "map-dots", section: "release", ord: 2, card: askCard({ title: "Map dots" }) },
  { key: "town-rows", section: "design", ord: 3, card: askCard({ title: "Town pages in the row" }) },
  { key: "write-ins", section: "design", ord: 4, card: askCard({ title: "A one-seat race's write-ins" }) },
  { key: "old-one", section: "design", ord: 5, card: askCard({ title: "An old one" }), state: "withdrawn" },
];

function quiet() {
  const saved = {};
  for (const m of ["log", "info", "warn", "error", "debug"]) { saved[m] = console[m]; console[m] = () => {}; }
  return () => Object.assign(console, saved);
}

async function world({ before = false, follow = null } = {}) {
  const d1 = before ? benchBeforeDashboard() : makeBench();
  await loadPack(d1, { topics: 6 });
  loadAsks(d1, LIST);
  const owner = await addLink(d1, { id: "owner2", name: "You", role: "owner" });
  const sam = await addLink(d1, { id: "sam234", name: "Sam" });
  const mk = before ? null : await addManagerKey(d1);
  // Her device, signed in by email (the admin sign-in): its cookie goes with every page call.
  const device = await signedIn(d1, owner);
  const w = { d1, owner, sam, mk, device, now: new Date(T0), restore: quiet() };
  w.env = { BENCH_DB: d1, REPORT_ORIGINS: "graniterecord.org", CLOCK: () => w.now.getTime(),
            ADMIN_EMAIL: ADMIN_TEST_EMAIL, ...(follow ? { FOLLOW_DB: follow } : {}) };
  w.later = s => { w.now = new Date(w.now.getTime() + s * 1000); };
  const answer = async res => {
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch { /* not JSON */ }
    return { status: res.status, text, data };
  };
  w.call = async (path, body) => answer(await ROUTES[path]({ env: w.env, request: new Request(SITE + path, {
    method: "POST", headers: { "Content-Type": "application/json", Origin: SITE, "Sec-Fetch-Site": "same-origin",
                               Cookie: device.cookie },
    body: JSON.stringify(body ?? {}) }) }));
  w.admin = (action, o = {}) => w.call("/api/bench/admin", { t: w.owner.token, action, ...o });
  w.manager = async body => answer(await managerFn({ env: w.env, request: new Request(SITE + "/api/bench/manager", {
    method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${w.mk.key}` },
    body: JSON.stringify(body) }) }));
  w.close = () => w.restore();
  return w;
}

// The follows' database, with `confirmed` readers on these days (the state's dates).
function followDb(days) {
  const db = new FakeD1();
  days.forEach((d, i) => db.sql.prepare("INSERT INTO subscribers (email_hmac, email_enc, confirmed_on, manage_hash, " +
    "unsub_hash) VALUES (?, ?, ?, ?, ?)").run(`h${i}`, `v1.x.y${i}`, d, `m${i}`, `u${i}`));
  return db;
}

test("her dashboard's route is her own link's alone: every other is the same 404 as no bench", async () => {
  const w = await world();
  try {
    assert.equal((await w.admin("home")).status, 200);
    for (const t of [w.sam.token, "A".repeat(43), "short", w.mk.key]) {
      const r = await w.call("/api/bench/admin", { t, action: "home" });
      assert.deepEqual([r.status, r.text], [404, "Not found\n"]);
    }
    w.d1.sql.prepare("UPDATE links SET state = 'off' WHERE id = 'owner2'").run();
    assert.equal((await w.admin("home")).status, 404, "her link turned off");
    w.d1.sql.prepare("UPDATE links SET state = 'active' WHERE id = 'owner2'").run();
    assert.deepEqual([(await w.admin("approve")).status, (await w.admin("approve")).data.why], [400, "no such action"]);
  } finally { w.close(); }
});

test("Home: what waits and the first three; Claude's last read from the receipts; followers as counts; the next night", async () => {
  const w = await world({ follow: followDb(["2026-10-01", "2026-11-18", "2026-11-19", "2026-11-13"]) });
  try {
    let r = await w.admin("home");
    assert.equal(r.status, 200);
    assert.equal(r.data.waiting, 4);
    assert.deepEqual(r.data.top, [{ key: "nav-rows", title: "Navigation in two rows", section: "In the update waiting for your word" },
                                  { key: "map-dots", title: "Map dots", section: "In the update waiting for your word" },
                                  { key: "town-rows", title: "Town pages in the row", section: "In the update waiting for your word" }]);
    assert.deepEqual(r.data.claude, { read_at: null, checked_at: null, key: "active", progress: 0, done: 0, done_week: 0 });
    assert.deepEqual(r.data.followers, { count: 4, week: 2 }, "two numbers, and nothing else of the follows");
    assert.deepEqual([r.data.issues, r.data.release, r.data.waiting_release], [[], null, null]);
    assert.equal(r.data.night, "2026-11-21T08:17:00.000Z");
    assert.equal(NIGHT_CRON, "17 8 * * *");
    assert.equal(nextNight(new Date("2026-11-21T08:16:59Z")), "2026-11-21T08:17:00.000Z");
    assert.equal(nextNight(new Date("2026-11-21T08:17:00Z")), "2026-11-22T08:17:00.000Z");
    // She answers one; Claude reads it; Home says when, and the top three move on.
    await w.call("/api/bench/asks", { t: w.owner.token, action: "answer", key: "nav-rows", answer: "yes" });
    w.later(3600);
    await w.manager({ action: "inbox" });
    await w.manager({ action: "read", answers: [1] });
    await w.manager({ action: "reply", kind: "answer", id: 1, status: "progress" });
    await w.manager({ action: "put", kind: "issue", records: [{ key: "map-faint", status: "watching",
      began_at: "2026-11-19T10:00:00Z", title: "The map's dots are faint" }] });
    await w.manager({ action: "put", kind: "release", records: [
      { key: "org-day", state: "live", live_at: "2026-11-18T17:00:00Z", title: "Organization Day" },
      { key: "older", state: "live", live_at: "2026-11-01T17:00:00Z", title: "An older one" },
      { key: "next-batch", state: "waiting", title: "The next batch", preview: "https://dry-run.graniterecord.pages.dev/" }] });
    r = await w.admin("home");
    assert.equal(r.data.waiting, 3);
    assert.deepEqual(r.data.top.map(x => x.key), ["map-dots", "town-rows", "write-ins"]);
    assert.deepEqual(r.data.claude, { read_at: "2026-11-20T16:00:00.000Z", checked_at: "2026-11-20T16:00:00.000Z",
                                      key: "active", progress: 1, done: 0, done_week: 0 });
    assert.deepEqual(r.data.issues, [{ key: "map-faint", title: "The map's dots are faint", status: "watching",
                                       began_at: "2026-11-19T10:00:00.000Z" }]);
    assert.deepEqual(r.data.release, { key: "org-day", title: "Organization Day", live_at: "2026-11-18T17:00:00.000Z" });
    assert.deepEqual(r.data.waiting_release, { key: "next-batch", title: "The next batch",
                                               preview: "https://dry-run.graniterecord.pages.dev/" });
    assert.doesNotMatch(r.text, /email|hmac|v1\.x|sam234|"Sam"/, "nothing of a reader or a contributor");
    // No follows database bound, or one that will not read: no number, rather than a made-up one.
    const bare = await world();
    try { assert.equal((await bare.admin("home")).data.followers, null); } finally { bare.close(); }
    const broken = await world({ follow: { prepare() { throw new Error("D1_ERROR"); } } });
    try { assert.equal((await broken.admin("home")).data.followers, null); } finally { broken.close(); }
  } finally { w.close(); }
});

test("Updates, Roadmap and Site: in their order, the entries an item waits on named, followers beside the issues", async () => {
  const w = await world({ follow: followDb(["2026-11-19"]) });
  try {
    await w.manager({ action: "put", kind: "release", records: [
      { key: "org-day", state: "live", live_at: "2026-11-18T17:00:00Z", title: "Organization Day" },
      { key: "next-batch", state: "waiting", title: "The next batch" }] });
    await w.manager({ action: "put", kind: "roadmap", records: [
      { key: "later-one", lane: "later", ord: 1, title: "Later", status: "planned" },
      { key: "now-two", lane: "now", ord: 2, title: "Now, second", status: "building", waits_on: ["map-dots", "old-one", "gone-one"] },
      { key: "now-one", lane: "now", ord: 1, title: "Now, first", status: "waiting", waits_on: ["nav-rows"] }] });
    await w.manager({ action: "put", kind: "issue", records: [
      { key: "fixed-one", status: "fixed", began_at: "2026-11-01T00:00:00Z", ended_at: "2026-11-02T00:00:00Z", title: "Fixed" },
      { key: "open-one", status: "progress", began_at: "2026-10-01T00:00:00Z", title: "Open" }] });
    await w.call("/api/bench/asks", { t: w.owner.token, action: "answer", key: "map-dots", answer: "no" });
    let r = await w.admin("updates");
    assert.deepEqual(r.data.releases.map(x => x.key), ["next-batch", "org-day"]);
    r = await w.admin("roadmap");
    assert.deepEqual(r.data.items.map(x => x.key), ["now-one", "now-two", "later-one"]);
    assert.deepEqual(r.data.asks, { "map-dots": { title: "Map dots", open: true, answered: true },
                                    "old-one": { title: "An old one", open: false, answered: false },
                                    "nav-rows": { title: "Navigation in two rows", open: true, answered: false } },
                     "an entry no longer kept is not named");
    r = await w.admin("site");
    assert.deepEqual(r.data.issues.map(x => x.key), ["open-one", "fixed-one"]);
    assert.deepEqual(r.data.followers, { count: 1, week: 1 });
  } finally { w.close(); }
});

test("the activity log: her changes and Claude's, newest first, what and which, never the words", async () => {
  const w = await world();
  try {
    const t = w.owner.token;
    await w.call("/api/bench/asks", { t, action: "answer", key: "nav-rows", answer: "no", note: "Words of an answer." });
    w.later(2);
    await w.call("/api/bench/asks", { t, action: "message", note: "Words of a message." });
    const made = await w.call("/api/bench/links", { t, action: "make", name: "Ann", queues: ["topic"] });
    const ann = made.data.made.id;
    await w.call("/api/bench/links", { t, action: "pause", id: ann });
    await w.call("/api/bench/links", { t, action: "keypause", id: "key234" });
    assert.equal((await w.call("/api/bench/links", { t, action: "keypause", id: "key234" })).status, 409,
                 "a key paused again: nothing changed, and no line");
    await w.call("/api/bench/links", { t, action: "keyresume", id: "key234" });
    w.later(60);
    await w.manager({ action: "inbox" });
    await w.manager({ action: "read", answers: [1], messages: [1] });
    await w.manager({ action: "reply", kind: "message", id: 1, reply: "Words of a reply." });
    await w.manager({ action: "put", kind: "release", records: [{ key: "org-day", state: "waiting", title: "Organization Day" }] });
    await w.manager({ action: "prune", kind: "release", keep: [] });
    const r = await w.admin("activity");
    assert.equal(r.status, 200);
    assert.equal(r.data.ready, true);
    assert.deepEqual(r.data.rows.map(x => [x.actor, x.what, x.ref, x.n, x.label]), [
      ["manager", "prune.release", "org-day", 0, ""],
      ["manager", "put.release", "org-day", 0, ""],
      ["manager", "reply", "message:1", 0, ""],
      ["manager", "read", "", 2, ""],
      ["owner", "key.resume", "key234", 0, ""],
      ["owner", "key.pause", "key234", 0, ""],
      ["owner", "link.pause", ann, 0, "Ann"],
      ["owner", "link.make", ann, 0, "Ann"],
      ["owner", "message", "1", 0, ""],
      ["owner", "answer", "nav-rows", 0, "Navigation in two rows"]]);
    assert.doesNotMatch(JSON.stringify(w.d1.rows("activity")), /Words of/, "no note, message or reply in the log");
    // Fifty at a time, older ones after the last shown.
    for (let i = 0; i < 55; i++) w.d1.sql.prepare("INSERT INTO activity (at, actor, what, ref, n) VALUES (?, 'owner', 'answer', 'nav-rows', 0)")
      .run(T0);
    const first = await w.admin("activity");
    assert.deepEqual([first.data.rows.length, first.data.more], [50, true]);
    const next = await w.admin("activity", { before: first.data.rows.at(-1).id });
    assert.deepEqual([next.data.rows.length, next.data.more], [15, false]);
    assert.ok(next.data.rows[0].id < first.data.rows.at(-1).id);
  } finally { w.close(); }
});

test("a database made before the dashboard's tables: Home, her list, her links and the bench as they were", async () => {
  const w = await world({ before: true });
  try {
    const t = w.owner.token;
    let r = await w.admin("home");
    assert.equal(r.status, 200);
    assert.deepEqual([r.data.waiting, r.data.top.length, r.data.claude, r.data.issues, r.data.release], [4, 3, null, [], null]);
    for (const action of ["updates", "roadmap", "site"]) assert.equal((await w.admin(action)).status, 200, action);
    assert.deepEqual((await w.admin("activity")).data, { rows: [], more: false, ready: false });
    r = await w.call("/api/bench/asks", { t, action: "list" });
    assert.deepEqual([r.status, r.data.messages, r.data.claude, r.data.asks.length], [200, [], null, 4]);
    r = await w.call("/api/bench/asks", { t, action: "answer", key: "nav-rows", answer: "yes" });
    assert.equal(r.status, 200, "her answers are kept as before");
    assert.equal(r.data.asks.find(k => k.key === "nav-rows").answer.answer, "yes");
    w.later(2);
    r = await w.call("/api/bench/asks", { t, action: "message", note: "Hello." });
    assert.deepEqual([r.status, r.data.why], [409, "unready"], "a message waits for the tables");
    r = await w.call("/api/bench/links", { t, action: "list" });
    assert.deepEqual([r.status, r.data.keys], [200, []]);
    r = await w.call("/api/bench/links", { t, action: "make", name: "Ann", queues: ["topic"] });
    assert.equal(r.status, 200, "a link made, though the log is not there to say so");
    assert.equal((await w.call("/api/bench/links", { t, action: "keyoff", id: "key234" })).status, 409);
    assert.equal((await w.call("/api/bench/next", { t: w.sam.token, queue: "topic" })).data.items.length, 2);
  } finally { w.close(); }
});
