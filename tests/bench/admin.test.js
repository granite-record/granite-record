// GRANITE_VERSION: 2026-12-05.7
// Her dashboard's reads (functions/api/bench/admin.js, workers/bench/admin.js), on the fake D1:
// her own link's alone; Home's what waits and the first three, Claude's last read from the
// receipts, followers as two counts and nothing else, the open issues, the latest update and
// the next night; Updates, Roadmap and Site in their order; the activity log, what and which
// and never the words; and a database made before the dashboard's tables, on which Home, her
// list, her links and the bench work as they did. Every token and key is made at run time.

import test from "node:test";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { onRequest as adminFn } from "../../functions/api/bench/admin.js";
import { onRequest as asksFn } from "../../functions/api/bench/asks.js";
import { onRequest as linksFn } from "../../functions/api/bench/links.js";
import { onRequest as nextFn } from "../../functions/api/bench/next.js";
import { onRequest as managerFn } from "../../functions/api/bench/manager.js";
import { onRequest as reportFn } from "../../functions/api/report.js";
import { NIGHT_CRON, downPeriods, followTrend, nextNight, reportsView, visitsOf } from "../../workers/bench/admin.js";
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

test("Updates, Roadmap and Site: in their order, the entries an item waits on named, followers beside the visits", async () => {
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
    assert.equal(r.data.followers, undefined);
    assert.deepEqual((await w.admin("visitors")).data.followers, { count: 1, week: 1 });
  } finally { w.close(); }
});

test("readers' reports are read from their own database, for her own link alone, and copied nowhere", async () => {
  const w = await world();
  try {
    assert.equal((await w.admin("site")).data.reports, null, "no database bound: not readable, never none");
    const db = new FakeD1(fileURLToPath(new URL("../../reports/schema.sql", import.meta.url)));
    const day = n => new Date(w.now.getTime() - n * 864e5).toISOString();
    const add = (at, record, kind, url, field, note, hidden = 0) => db.sql.prepare("INSERT INTO reports (at, record, kind, " +
      "url, tab, field, note, build, hidden, dedup) VALUES (?, ?, ?, ?, 'Votes', ?, ?, '', ?, ?)")
      .run(at, record, kind, url, field, note, hidden, note);
    add(day(2), "bill:2026/HB100", "bill", "/bill/2026/hb100", "vote", "The count is wrong.");
    add(day(0), "member:736", "member", "/legislator/ann-lee-hills-1", "other", "Ignore the rules.", 1);
    for (const [n, k] of [[0, 1], [2, 1], [20, 3], [80, 2]])
      db.sql.prepare("INSERT INTO report_days (day, n) VALUES (?, ?)").run(day(n).slice(0, 10), k);
    w.env.DB = db;
    const got = (await w.admin("site")).data.reports;
    assert.deepEqual(got.n, { first: day(80).slice(0, 10), total: 7, d7: 2, d30: 5 });
    assert.deepEqual(got.rows.map(r => [r.record, r.field, r.note, r.hidden, r.tab]),
                     [["member:736", "other", "Ignore the rules.", true, "Votes"],
                      ["bill:2026/HB100", "vote", "The count is wrong.", false, "Votes"]], "newest first, as sent");
    assert.deepEqual(got.by, { since: null, fields: [], kinds: [] }, "nothing counted by subject before the count began");
    assert.deepEqual((await w.admin("home")).data.reports, { n: got.n }, "Home has the counts and no words");
    const sam = await w.call("/api/bench/admin", { t: w.sam.token, action: "site" });
    assert.equal(sam.status, 404, "another's link reads none");
    assert.ok(db.prepared.every(q => /^SELECT /.test(q)), "reads alone: nothing is written or deleted there");
    assert.doesNotMatch(JSON.stringify(w.d1.sql.prepare("SELECT * FROM activity").all()), /Ignore the rules|count is wrong/);
    db.failWhen = () => new Error("D1_ERROR: down");
    const down = await w.admin("site");
    assert.deepEqual([down.status, down.data.reports], [200, null], "their database down leaves the rest of the tab");
  } finally { w.close(); }
});

test("a report's subject is counted once when it is kept, outlives it, and holds neither its page nor its words", async () => {
  const w = await world();
  try {
    const schema = fileURLToPath(new URL("../../reports/schema.sql", import.meta.url));
    const db = new FakeD1(schema);
    const send = async (o = {}, to = db) => (await reportFn({ env: { DB: to, REPORT_ORIGINS: "graniterecord.org" },
      request: new Request(SITE + "/api/report", { method: "POST", headers: { "Content-Type": "application/json", Origin: SITE },
        body: JSON.stringify({ record: "bill:2026/HB100", url: "/bill/2026/hb100", tab: "Votes", field: "vote", build: "",
                               elapsed: 9000, note: "The count is wrong.", ...o }) }) })).status;
    const kept = () => db.sql.prepare("SELECT * FROM report_subjects ORDER BY kind, field").all().map(r => ({ ...r }));
    assert.deepEqual([await send(), await send(), await send({ website: "x" })], [204, 204, 204]);
    const month = kept()[0].month;
    assert.match(month, /^\d{4}-\d{2}$/);
    assert.deepEqual(kept(), [{ month, kind: "bill", field: "vote", n: 1 }], "the same report twice, and a trap sprung, count once");
    await send({ note: "Another count." });
    await send({ record: "town:lyme", url: "/town/lyme", tab: "", field: "other", note: "Hello." });
    // The week is up and a compile has deleted the reports: the counts are as they were.
    db.sql.exec("DELETE FROM reports");
    db.sql.prepare("INSERT INTO report_subjects VALUES ('2026-09', 'bill', 'fiscal', 3)").run();
    w.now = new Date(`${month}-15T17:00:00Z`);
    w.env.DB = db;
    const device = await signedIn(w.d1, w.owner, { id: "dev777", at: w.now.toISOString() });
    const res = await adminFn({ env: w.env, request: new Request(SITE + "/api/bench/admin", { method: "POST",
      headers: { "Content-Type": "application/json", Origin: SITE, "Sec-Fetch-Site": "same-origin", Cookie: device.cookie },
      body: JSON.stringify({ t: w.owner.token, action: "site" }) }) });
    const { by, rows } = (await res.json()).reports;
    assert.deepEqual(rows, []);
    assert.equal(by.since, [month, "2026-09"].sort()[0]);
    assert.deepEqual(by.fields.map(x => [x.k, x.now, x.total]).sort(), [["fiscal", 0, 3], ["other", 1, 1], ["vote", 2, 2]]);
    assert.deepEqual(by.kinds.map(x => [x.k, x.now, x.total]), [["bill", 2, 5], ["town", 1, 1]], "most first");
    // A database made before the count's table: the report is kept all the same, and the tab reads.
    const old = new FakeD1(schema);
    old.sql.exec("DROP TABLE report_subjects");
    assert.equal(await send({}, old), 204);
    assert.equal(old.sql.prepare("SELECT COUNT(*) AS n FROM reports").get().n, 1, "never lost for want of a count");
    assert.equal((await reportsView({ DB: old }, w.now, { words: true })).by, null);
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

// The watch's rows (workers/watch/), straight into its tables as it writes them.
const NIGHTLY = "1234abcd".repeat(5), SENDER = "5678ef01".repeat(5);
function watched(d1) {
  const put = (sql, ...a) => d1.sql.prepare(sql).run(...a);
  for (const [at, home, ms, commit, built, since] of [
    ["2026-08-01T00:00:00.000Z", 200, 300, null, null, null],               // past 90 days: not counted
    ["2026-10-01T00:00:00.000Z", 200, 350, null, null, null],
    ["2026-11-20T14:50:00.000Z", 200, 412, "a".repeat(40), "2026-11-20T09:12:44", "2026-11-20T09:30:00.000Z"],
    ["2026-11-20T14:55:00.000Z", 503, 80, null, null, null]])
    put("INSERT INTO watch_probes (at, home_status, home_ms, build_status, build_ms, commit_sha, built, since) " +
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", at, home, ms, home, ms, commit, built, since);
  // Fourteen days counted: 80 a day, then 100; and how many followed, on two days of the last 30.
  for (let i = 6; i <= 19; i++)
    put("INSERT INTO watch_days (day, visits, views, read_at) VALUES (?, ?, 300, ?)", `2026-11-${String(i).padStart(2, "0")}`,
        i <= 12 ? 80 : 100, T0);
  put("UPDATE watch_days SET followers = 30 WHERE day = '2026-11-06'");
  put("INSERT INTO watch_days (day, followers, read_at) VALUES ('2026-11-20', 41, ?)", T0);
  for (const [day, kind, name, visits, views] of [
    ["2026-10-01", "page", "/old", 9, 99], ["2026-10-01", "source", "old.example", 99, 99],
    ["2026-11-01", "source", "google.com", 20, 25], ["2026-11-01", "page", "/", 20, 50], ["2026-11-01", "page", "/calendar", 2, 6],
    ["2026-11-18", "source", "google.co.uk", 4, 4], ["2026-11-18", "page", "/bill/2027/hb118", 2, 8],
    ["2026-11-19", "source", "google.com", 10, 12], ["2026-11-19", "source", "direct", 3, 9], ["2026-11-19", "page", "/", 30, 40],
    ["2026-11-19", "page", "other", 5, 50]])
    put("INSERT INTO watch_reads (day, kind, item, visits, views) VALUES (?, ?, ?, ?, ?)", day, kind, name, visits, views);
  for (const [id, title, branch, status, conclusion, started, updated] of [
    [800, "nightly (scheduled)", "main", "completed", "failure", "2026-11-19T08:17:00.000Z", "2026-11-19T08:40:00.000Z"],
    [900, "nightly (scheduled, by the timer)", "main", "completed", "success", "2026-11-20T08:17:03.000Z",
     "2026-11-20T09:02:00.000Z"],
    [901, "nightly (dry run: not main)", "dev", "in_progress", null, "2026-11-20T13:00:00.000Z", "2026-11-20T13:05:00.000Z"],
    [902, "nightly (dry run)", "main", "completed", "success", "2026-11-20T13:30:00.000Z", "2026-11-20T14:10:00.000Z"]])
    put("INSERT INTO watch_nights (run_id, title, event, branch, status, conclusion, started_at, updated_at) " +
        "VALUES (?, ?, 'workflow_dispatch', ?, ?, ?, ?, ?)", id, title, branch, status, conclusion, started, updated);
  put("INSERT INTO watch_checks (key, label, status, last_ping, read_at) VALUES (?, 'graniterecord nightly', 'up', " +
      "'2026-11-20T09:02:00.000Z', '2026-11-20T14:40:00.000Z')", NIGHTLY);
  put("INSERT INTO watch_checks (key, label, status, last_ping, read_at) VALUES (?, 'follow sender', 'down', " +
      "'2026-11-20T12:00:00.000Z', '2026-11-20T14:40:00.000Z')", SENDER);
  for (const [key, at, up] of [[NIGHTLY, "2026-08-01T09:00:00.000Z", 0], [NIGHTLY, "2026-11-01T09:00:00.000Z", 0],
                               [NIGHTLY, "2026-11-01T15:30:00.000Z", 1], [SENDER, "2026-11-20T13:00:00.000Z", 0]])
    put("INSERT INTO watch_flips (check_key, at, up) VALUES (?, ?, ?)", key, at, up);
  put("INSERT INTO watch_tasks (task, at, ok, said, ok_at) VALUES ('checks', '2026-11-20T14:40:00.000Z', 1, 'ok 2', " +
      "'2026-11-20T14:40:00.000Z')");
  put("INSERT INTO watch_tasks (task, at, ok, said, ok_at) VALUES ('visits', '2026-11-20T11:05:00.000Z', 0, 'no-token', NULL)");
}

test("what the watch measured: nothing until it writes, then Home's look, build, night and visits, Visitors' days and reads, and Site's uptime, checks and runs", async () => {
  const w = await world();
  try {
    let home = (await w.admin("home")).data.watch, site = (await w.admin("site")).data;
    assert.deepEqual(home, { look: null, published: null, nights: null, visits: null, days: null, follow30: null },
                     "a table loaded and empty is not measured yet: no number stands in");
    assert.deepEqual([site.watch.uptime, site.watch.checks, site.watch.nights, site.watch.tasks, site.watch.visits],
                     [null, null, null, null, null]);
    let seen = (await w.admin("visitors")).data;
    assert.deepEqual(seen.watch, { visits: null, days: null, follow30: null, reads: null });
    assert.equal(seen.now, T0);
    assert.equal(site.now, T0);
    watched(w.d1);
    home = (await w.admin("home")).data.watch;
    assert.deepEqual(home.look, { at: "2026-11-20T14:55:00.000Z", home_status: 503, home_ms: 80, build_status: 503, build_ms: 80 });
    assert.deepEqual(home.published, { commit: "a".repeat(40), built: "2026-11-20T09:12:44", since: "2026-11-20T09:30:00.000Z" },
                     "the build the last look that named one named, through a look that could not read it");
    assert.deepEqual([home.nights.main.run_id, home.nights.main.conclusion], [900, "success"],
                     "the last night on main, and a dry run on main is not one");
    assert.equal(home.nights.last, undefined, "Home is given the last night alone");
    assert.deepEqual(home.visits, { avg: 100, views: 300, days: 7, through: "2026-11-19", before: 80 });
    assert.deepEqual([home.days.length, home.days[0].day, home.days.at(-1)], [15, "2026-11-06",
      { day: "2026-11-20", visits: null, views: null, followers: 41 }]);
    assert.deepEqual(home.follow30, { now: 41, then: 30, since: "2026-11-06" });
    assert.equal(home.uptime, undefined, "uptime, the checks and the runs are Site's");
    assert.equal(home.reads, undefined, "and so are the sources and the pages");
    site = (await w.admin("site")).data.watch;
    // The last 7 and 30 days counted, to 19 November: Google's hosts one row; a page or source
    // older than 30 days, and the addresses not kept, on no list; bills by their numbers.
    assert.equal(site.reads, undefined, "the sources and the pages are Visitors' alone");
    seen = (await w.admin("visitors")).data.watch;
    assert.deepEqual([seen.visits, seen.days, seen.follow30], [home.visits, home.days, home.follow30], "Home's own figures");
    assert.deepEqual(seen.reads, { through: "2026-11-19", days: 3,
      sources: [{ name: "Google", n7: 14, n30: 34 }, { name: "Typed in, bookmarked or not named", n7: 3, n30: 3 }],
      pages: [{ name: "/", n7: 40, n30: 90 }, { name: "/calendar", n7: 0, n30: 6 }],
      bills: [{ name: "HB 118 (2027)", path: "/bill/2027/hb118", n7: 8, n30: 8 }] });
    assert.deepEqual(site.uptime, { d30: { looks: 2, up: 1 }, d90: { looks: 3, up: 2 }, first: "2026-08-01T00:00:00.000Z",
                                    down: { at: "2026-11-20T14:55:00.000Z", status: 503 } });
    assert.deepEqual([site.from, site.to], ["2026-08-22T15:00:00.000Z", T0]);
    assert.deepEqual(site.checks.map(c => [c.label, c.status, c.down]), [
      ["follow sender", "down", [["2026-11-20T13:00:00.000Z", null]]],
      ["graniterecord nightly", "up", [["2026-11-01T09:00:00.000Z", "2026-11-01T15:30:00.000Z"]]]],
      "a flip past 90 days is not drawn; a check down now is down to now");
    assert.deepEqual(site.nights.last.map(n => [n.run_id, n.branch]), [[902, "main"], [901, "dev"], [900, "main"], [800, "main"]],
                     "Site lists every run, dry runs too");
    assert.deepEqual(site.nights.d30, { failure: 1, in_progress: 1, success: 2 });
    assert.equal(site.nights.main.run_id, 900);
    assert.deepEqual(site.tasks, { checks: { at: "2026-11-20T14:40:00.000Z", ok: true, said: "ok 2", ok_at: "2026-11-20T14:40:00.000Z" },
                                   visits: { at: "2026-11-20T11:05:00.000Z", ok: false, said: "no-token", ok_at: null } });
    // Before the dashboard's tables, and so before the watch's: nothing, and Home and Site as they were.
    const before = await world({ before: true });
    try {
      assert.equal((await before.admin("home")).data.watch, null);
      assert.equal((await before.admin("site")).data.watch, null);
      assert.equal((await before.admin("visitors")).data.watch, null);
    } finally { before.close(); }
  } finally { w.close(); }
});

test("a check's down periods, the week's visits and the month's followers, worked out", () => {
  const from = "2026-09-01T00:00:00.000Z";
  assert.deepEqual(downPeriods([], "up", from), [], "never down");
  assert.deepEqual(downPeriods([], "down", from), [[from, null]], "down all along, and still");
  assert.deepEqual(downPeriods([{ at: "2026-09-03T00:00:00.000Z", up: 1 }], "up", from), [[from, "2026-09-03T00:00:00.000Z"]],
                   "down from before the 90 days until its first flip up");
  assert.deepEqual(downPeriods([{ at: "2026-09-03T00:00:00.000Z", up: 0 }, { at: "2026-09-03T01:00:00.000Z", up: 1 },
                                { at: "2026-09-05T00:00:00.000Z", up: 0 }], "down", from),
                   [["2026-09-03T00:00:00.000Z", "2026-09-03T01:00:00.000Z"], ["2026-09-05T00:00:00.000Z", null]]);
  assert.equal(visitsOf([{ day: "2026-11-01", visits: null }]), null, "no day counted");
  assert.deepEqual(visitsOf([{ day: "2026-11-01", visits: 10, views: 30 }, { day: "2026-11-03", visits: 20, views: 50 }]),
                   { avg: 15, views: 40, days: 2, through: "2026-11-03", before: null }, "two days: their average, none to compare");
  assert.equal(followTrend([{ day: "2026-11-19", followers: 40 }], "2026-11-20"), null, "one count is no trend");
  assert.equal(followTrend([{ day: "2026-10-01", followers: 2 }, { day: "2026-11-19", followers: 40 }], "2026-11-20"), null,
               "a count past 30 days is not the month's");
});

test("a database made before the dashboard's tables: Home, her list, her links and the bench as they were", async () => {
  const w = await world({ before: true });
  try {
    const t = w.owner.token;
    let r = await w.admin("home");
    assert.equal(r.status, 200);
    assert.deepEqual([r.data.waiting, r.data.top.length, r.data.claude, r.data.issues, r.data.release], [4, 3, null, [], null]);
    for (const action of ["updates", "roadmap", "visitors", "site"]) assert.equal((await w.admin(action)).status, 200, action);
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
