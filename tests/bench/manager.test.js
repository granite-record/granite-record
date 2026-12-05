// GRANITE_VERSION: 2026-12-05.2
// The manager's key (the admin dashboard's D3, 5 December 2026): functions/api/bench/manager.js
// and workers/bench/admin.js, on the fake D1. The key kept as its hash alone, sent in a header
// alone, and refused from a page; paused, resumed and turned off from her Links page, and off
// for good; her answers and messages read after a cursor and marked read, a mark never making
// up a moment; a status and a reply on her page; the dashboard's records checked whole,
// written only where they changed, and pruned; and what the key cannot do -- answer an entry,
// make or change a link, send an email, approve anything, or read a contributor. Every token
// and key here is made at run time.

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { onRequest as managerFn, checkRecord } from "../../functions/api/bench/manager.js";
import { onRequest as asksFn } from "../../functions/api/bench/asks.js";
import { onRequest as linksFn } from "../../functions/api/bench/links.js";
import { onRequest as adminFn } from "../../functions/api/bench/admin.js";
import { onRequest as nextFn } from "../../functions/api/bench/next.js";
import { onRequest as judgeFn } from "../../functions/api/bench/judge.js";
import { MANAGER_BODY, MANAGER_WRITES, spend, keyState, managerFor } from "../../workers/bench/admin.js";
import { ADMIN_TEST_EMAIL, SITE, T0, addLink, addManagerKey, askCard, at, loadAsks, loadPack, makeBench, signedIn }
  from "./world.js";

const ROUTES = { "/api/bench/asks": asksFn, "/api/bench/links": linksFn, "/api/bench/admin": adminFn,
                 "/api/bench/next": nextFn, "/api/bench/judge": judgeFn };
const LIST = [
  { key: "nav-rows", section: "release", ord: 1, card: askCard() },
  { key: "map-dots", section: "release", ord: 2, card: askCard({ title: "Map dots" }) },
];
const sha = s => createHash("sha256").update(s).digest("hex");

function captureConsole() {
  const lines = [], saved = {};
  for (const m of ["log", "info", "warn", "error", "debug"]) {
    saved[m] = console[m];
    console[m] = (...a) => lines.push(a.map(String).join(" "));
  }
  return { lines, restore() { Object.assign(console, saved); } };
}

async function world() {
  const d1 = makeBench();
  await loadPack(d1, { topics: 6 });
  loadAsks(d1, LIST);
  const owner = await addLink(d1, { id: "owner2", name: "You", role: "owner" });
  const sam = await addLink(d1, { id: "sam234", name: "Sam" });
  const mk = await addManagerKey(d1);
  const device = await signedIn(d1, owner);
  const w = { d1, owner, sam, mk, device, key: mk.key, now: new Date(T0), logs: captureConsole() };
  w.env = { BENCH_DB: d1, REPORT_ORIGINS: "graniterecord.org", CLOCK: () => w.now.getTime(),
            ADMIN_EMAIL: ADMIN_TEST_EMAIL };
  w.later = s => { w.now = new Date(w.now.getTime() + s * 1000); };
  const answer = async (res) => {
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch { /* not JSON */ }
    return { status: res.status, text, data };
  };
  // Her page's routes, as her page calls them, from her device signed in by email. The
  // manager's key is not a link, and its route asks for no device.
  w.call = async (path, body) => answer(await ROUTES[path]({ env: w.env, request: new Request(SITE + path, {
    method: "POST", headers: { "Content-Type": "application/json", Origin: SITE, "Sec-Fetch-Site": "same-origin",
                               Cookie: device.cookie },
    body: JSON.stringify(body ?? {}) }) }));
  // The laptop's call: the key in the Authorization header, and no Origin.
  w.manager = async (body, { key = w.key, headers = {}, raw = null, method = "POST", path = "/api/bench/manager",
                             env = w.env, type = "application/json" } = {}) =>
    answer(await managerFn({ env, request: new Request(SITE + path, { method,
      headers: { ...(type ? { "Content-Type": type } : {}), ...(key ? { Authorization: `Bearer ${key}` } : {}),
                 ...headers },
      ...(method === "POST" ? { body: raw ?? JSON.stringify(body ?? {}) } : {}) }) }));
  w.close = () => w.logs.restore();
  return w;
}

const release = (o = {}) => ({ key: "organization-day", state: "live", live_at: "2026-12-04T17:21:00Z",
  title: "The new General Court, from Organization Day", readers: ["Each committee page says who sits on it."],
  pages: [{ label: "The House", url: "https://graniterecord.org/house" }], behind: ["Members.txt read anew."],
  ...o });
const waiting = (o = {}) => ({ key: "elections-tabs", state: "waiting", title: "Elections tabs, and nine guides",
  preview: "https://dry-run.graniterecord.pages.dev/", readers: ["A town page shows its races."], ...o });
const item = (o = {}) => ({ key: "votes-hub", lane: "now", ord: 1, title: "A votes hub", status: "designing",
  aim: "2027-01", waits_on: ["nav-rows"], ...o });
const issue = (o = {}) => ({ key: "night-late", status: "fixed", began_at: "2026-10-22T08:00:00Z",
  ended_at: "2026-10-23T09:00:00Z", title: "The nightly started hours late", saw: "Bills a day behind.",
  why: "GitHub's scheduler ran late.", back: "A timer of our own starts it.", check_added: "The night says when it began.",
  checks: ["graniterecord nightly"], ...o });

test("the key is kept as its hash alone, travels in a header alone, and no page can use the route", async () => {
  const w = await world();
  try {
    const row = w.d1.rows("manager_keys")[0];
    assert.equal(row.key_hash, sha(w.key), "the key's SHA-256, hex, as a link's token is kept");
    assert.ok(w.d1.everyCell().every(c => !c.includes(w.key)), "the key itself is in no cell");
    let r = await w.manager({ action: "inbox" });
    assert.equal(r.status, 200);
    assert.ok(w.d1.everyCell().every(c => !c.includes(w.key)), "nor after it was used");
    // No key, a short one, a wrong one: 401, a wrong one asking one read and no more.
    for (const [what, o] of [["no key", { key: null }], ["a short key", { key: "short" }],
                             ["a key in the address", { key: null, path: `/api/bench/manager?key=${w.key}` }],
                             ["another scheme", { key: null, headers: { Authorization: `Basic ${w.key}` } }]]) {
      r = await w.manager({ action: "inbox" }, o);
      assert.deepEqual([r.status, r.data], [401, { why: "key" }], what);
    }
    const before = w.d1.prepared.length;
    r = await w.manager({ action: "inbox" }, { key: "A".repeat(43) });
    assert.deepEqual([r.status, r.data], [401, { why: "key" }]);
    assert.equal(w.d1.prepared.length - before, 1, "one read for a wrong key");
    r = await w.manager({ action: "inbox", key: w.key, t: w.key }, { key: null });
    assert.equal(r.status, 401, "a key in the body is no key");
    // A request a page makes -- an Origin, or a Sec-Fetch-Site -- is refused before the key is read.
    for (const headers of [{ Origin: SITE }, { "Sec-Fetch-Site": "same-origin" }, { "Sec-Fetch-Site": "none" }]) {
      const n = w.d1.prepared.length;
      r = await w.manager({ action: "inbox" }, { headers });
      assert.deepEqual([r.status, r.text], [403, "Forbidden\n"], JSON.stringify(headers));
      assert.equal(w.d1.prepared.length, n, "and nothing asked of the database");
    }
    r = await w.manager(null, { method: "GET" });
    assert.deepEqual([r.status, r.text], [405, "POST only\n"]);
    r = await w.manager({ action: "inbox" }, { env: { REPORT_ORIGINS: "graniterecord.org" } });
    assert.deepEqual([r.status, r.text], [404, "Not found\n"], "no route until BENCH_DB is bound");
    r = await w.manager({ action: "inbox" }, { path: "/api/bench/manager/" });
    assert.equal(r.status, 404, "and only at its own address");
    // A body that is not JSON, or over 256 KiB.
    r = await w.manager(null, { raw: "{not json" });
    assert.deepEqual([r.status, r.data], [400, { why: "body" }]);
    r = await w.manager(null, { type: "text/plain", raw: "{}" });
    assert.deepEqual([r.status, r.data], [400, { why: "body" }]);
    r = await w.manager(null, { raw: JSON.stringify({ action: "look", x: "y".repeat(MANAGER_BODY) }) });
    assert.deepEqual([r.status, r.data], [400, { why: "body" }]);
  } finally { w.close(); }
});

test("she pauses, resumes or turns off the key on her Links page; a key turned off stays off", async () => {
  const w = await world();
  try {
    let r = await w.call("/api/bench/links", { t: w.owner.token, action: "list" });
    assert.deepEqual(r.data.keys, [{ id: "key234", state: "active", made_on: "2026-11-20", last_at: "", checked_at: "" }]);
    assert.ok(!r.text.includes(sha(w.key)), "her page is never told the key's hash");
    r = await w.call("/api/bench/links", { t: w.owner.token, action: "keypause", id: "key234" });
    assert.deepEqual([r.status, r.data.changed, r.data.keys[0].state], [200, 1, "paused"]);
    r = await w.manager({ action: "inbox" });
    assert.deepEqual([r.status, r.data], [403, { why: "paused" }]);
    r = await w.call("/api/bench/links", { t: w.owner.token, action: "keyresume", id: "key234" });
    assert.equal(r.data.keys[0].state, "active");
    assert.equal((await w.manager({ action: "inbox" })).status, 200);
    r = await w.call("/api/bench/links", { t: w.owner.token, action: "keyoff", id: "key234" });
    assert.equal(r.data.keys[0].state, "off");
    r = await w.manager({ action: "inbox" });
    assert.deepEqual([r.status, r.data], [403, { why: "off" }]);
    for (const action of ["keyresume", "keypause"]) {
      r = await w.call("/api/bench/links", { t: w.owner.token, action, id: "key234" });
      assert.deepEqual([r.status, r.data.changed, r.data.keys[0].state], [409, 0, "off"], `${action} after off`);
    }
    assert.equal((await w.manager({ action: "read", answers: [1] })).status, 403, "off for good");
    // A contributor's link cannot switch it, nor anyone without her link.
    r = await w.call("/api/bench/links", { t: w.sam.token, action: "keyresume", id: "key234" });
    assert.equal(r.status, 404);
    assert.deepEqual(w.d1.rows("activity").map(a => [a.actor, a.what, a.ref]),
                     [["owner", "key.pause", "key234"], ["owner", "key.resume", "key234"], ["owner", "key.off", "key234"]]);
    // Switched off between its read and its write: the write's own statement refuses it.
    const other = await addManagerKey(w.d1, { id: "key567" });
    const found = await managerFor(w.d1, other.key);
    w.d1.sql.prepare("UPDATE manager_keys SET state = 'paused' WHERE id = 'key567'").run();
    assert.equal(await spend(w.d1, found, 1, w.now), false);
    assert.equal(await keyState(w.d1, found), "paused");
  } finally { w.close(); }
});

test("her answers and messages are read after the cursor, and any not read yet; marked read, a moment never made up", async () => {
  const w = await world();
  try {
    const t = w.owner.token;
    // An answer pulled through wrangler before the receipts existed: read, at a moment not kept.
    w.d1.sql.prepare("INSERT INTO ask_answers (key, link, answer, note, hidden, at, pulled) VALUES (?, ?, ?, ?, ?, ?, 1)")
      .run("map-dots", "owner2", "yes", "", 0, "2026-11-19T12:00:00.000Z");
    assert.equal((await w.call("/api/bench/asks", { t, action: "answer", key: "nav-rows", answer: "no",
                                                  note: "It wraps on my phone." })).status, 200);
    w.later(2);
    let r = await w.call("/api/bench/asks", { t, action: "message", note: "The map's dots are too faint.\n\nAnd small." });
    assert.equal(r.status, 200);
    assert.equal(r.data.messages[0].note, "The map's dots are too faint.\n\nAnd small.");
    assert.deepEqual(r.data.messages[0].trail, { read_at: null, pulled: false, status: null, status_at: null, reply: "",
                                                 reply_at: null });
    assert.deepEqual(r.data.claude, { read_at: null, checked_at: null, key: "active", progress: 0, done: 0, done_week: 0 });
    w.later(60);
    r = await w.manager({ action: "inbox", after: { answer: 0, message: 0 } });
    assert.equal(r.status, 200);
    assert.deepEqual(r.data.answers.map(a => [a.id, a.key, a.answer, a.unread]),
                     [[1, "map-dots", "yes", false], [2, "nav-rows", "no", true]]);
    assert.equal(r.data.answers[1].note, "It wraps on my phone.");
    assert.equal(JSON.parse(r.data.answers[1].card).title, "Navigation in two rows", "each with its entry as drawn");
    assert.deepEqual(r.data.messages.map(m => [m.id, m.note, m.unread]),
                     [[1, "The map's dots are too faint.\n\nAnd small.", true]]);
    assert.equal(r.data.more, false);
    assert.equal(r.data.now, w.now.toISOString());
    assert.doesNotMatch(r.text, /sam234|owner2|"Sam"|"link"/, "nothing of a link, hers or a contributor's");
    assert.equal(w.d1.rows("manager_keys")[0].checked_at, w.now.toISOString(), "when it last asked, for her Home");
    // Marked read: a receipt for each named one not read yet, and an answer marked pulled.
    r = await w.manager({ action: "read", answers: [1, 2, 99], messages: [1, "x", -3] });
    assert.deepEqual([r.status, r.data], [200, { marked: { answers: 1, messages: 1 } }]);
    assert.deepEqual(w.d1.rows("receipts").map(x => [x.kind, x.ref, x.read_at]),
                     [["answer", 2, w.now.toISOString()], ["message", 1, w.now.toISOString()]],
                     "no receipt for the answer pulled before receipts: when it was read is not known");
    assert.deepEqual(w.d1.rows("ask_answers").map(x => x.pulled), [1, 1]);
    // After the cursor, nothing; a second mark marks nothing again.
    r = await w.manager({ action: "inbox", after: { answer: 2, message: 1 } });
    assert.deepEqual([r.data.answers, r.data.messages], [[], []]);
    r = await w.manager({ action: "read", answers: [2], messages: [1] });
    assert.deepEqual(r.data.marked, { answers: 0, messages: 0 });
    // A mark that did not land is given again, whatever the cursor.
    w.d1.sql.prepare("DELETE FROM receipts WHERE kind = 'message'").run();
    r = await w.manager({ action: "inbox", after: { answer: 2, message: 1 } });
    assert.deepEqual(r.data.messages.map(m => m.id), [1]);
    await w.manager({ action: "read", messages: [1] });
    // Her page: each trail, and when Claude last read her input.
    r = await w.call("/api/bench/asks", { t, action: "list" });
    const trail = key => r.data.asks.find(k => k.key === key).answer.trail;
    assert.deepEqual(trail("nav-rows"), { read_at: "2026-11-20T15:01:02.000Z", pulled: true, status: null, status_at: null,
                                          reply: "", reply_at: null });
    assert.deepEqual([trail("map-dots").read_at, trail("map-dots").pulled], [null, true]);
    assert.equal(r.data.claude.read_at, "2026-11-20T15:01:02.000Z");
    assert.equal(r.data.claude.checked_at, "2026-11-20T15:01:02.000Z");
    assert.deepEqual(w.d1.rows("activity").filter(a => a.actor === "manager").map(a => [a.what, a.n]),
                     [["read", 2], ["read", 1]]);
  } finally { w.close(); }
});

test("a status and a reply, either alone, shown on her page; an item not there and a reply too long refused", async () => {
  const w = await world();
  try {
    const t = w.owner.token;
    await w.call("/api/bench/asks", { t, action: "answer", key: "nav-rows", answer: "no", note: "It wraps." });
    w.later(2);
    await w.call("/api/bench/asks", { t, action: "message", note: "A thought." });
    w.later(60);
    let r = await w.manager({ action: "reply", kind: "answer", id: 1, status: "progress",
                              reply: "Planned: one row​ on a phone." });
    assert.deepEqual([r.status, r.data], [200, { ok: true }]);
    w.later(60);
    r = await w.manager({ action: "reply", kind: "answer", id: 1, status: "done" });
    assert.equal(r.status, 200);
    r = await w.manager({ action: "reply", kind: "message", id: 1, reply: "Read; the map is next." });
    assert.equal(r.status, 200);
    r = await w.call("/api/bench/asks", { t, action: "list" });
    const a = r.data.asks.find(k => k.key === "nav-rows").answer.trail;
    assert.deepEqual(a, { read_at: "2026-11-20T15:01:02.000Z", pulled: true, status: "done", status_at: "2026-11-20T15:02:02.000Z",
                          reply: "Planned: one row on a phone.", reply_at: "2026-11-20T15:01:02.000Z" },
                     "a status alone keeps the reply; the reply cleaned as her notes are");
    assert.deepEqual(r.data.messages[0].trail, { read_at: "2026-11-20T15:02:02.000Z", pulled: false, status: null,
                                                 status_at: null, reply: "Read; the map is next.",
                                                 reply_at: "2026-11-20T15:02:02.000Z" });
    assert.deepEqual([r.data.claude.progress, r.data.claude.done, r.data.claude.done_week], [0, 1, 1]);
    assert.equal(w.d1.rows("ask_answers")[0].pulled, 1, "an answer replied to is read");
    for (const [body, status, why] of [
      [{ kind: "link", id: 1, status: "done" }, 400, "bad"], [{ kind: "answer", id: 0, status: "done" }, 400, "bad"],
      [{ kind: "answer", id: 1, status: "approved" }, 400, "bad"], [{ kind: "answer", id: 1 }, 400, "bad"],
      [{ kind: "answer", id: 1, reply: 7 }, 400, "bad"], [{ kind: "answer", id: 1, reply: "x".repeat(2001) }, 400, "long"],
      [{ kind: "answer", id: 99, status: "done" }, 409, "gone"], [{ kind: "message", id: 99, reply: "x" }, 409, "gone"]]) {
      r = await w.manager({ action: "reply", ...body });
      assert.deepEqual([r.status, r.data.why], [status, why], JSON.stringify(body).slice(0, 80));
    }
    const words = w.d1.rows("activity").map(x => JSON.stringify(x)).join(" ");
    assert.doesNotMatch(words, /Planned|map is next|thought|wraps/, "the log keeps what and which, never the words");
    assert.deepEqual(w.d1.rows("activity").filter(x => x.what === "reply").map(x => x.ref),
                     ["answer:1", "answer:1", "message:1"]);
  } finally { w.close(); }
});

test("the dashboard's records: each checked whole, a refusal naming its field; written only where changed; pruned", async () => {
  const w = await world();
  try {
    let r = await w.manager({ action: "put", kind: "release", records: [release(), waiting()] });
    assert.deepEqual([r.status, r.data], [200, { written: ["organization-day", "elections-tabs"], same: 0 }]);
    r = await w.manager({ action: "put", kind: "release", records: [release(), waiting()] });
    assert.deepEqual(r.data, { written: [], same: 2 }, "sent again unchanged, nothing written");
    r = await w.manager({ action: "put", kind: "release", records: [release({ title: "Organization Day" })] });
    assert.deepEqual(r.data, { written: ["organization-day"], same: 0 });
    r = await w.manager({ action: "put", kind: "roadmap", records: [item(), item({ key: "ideas-map", lane: "parked", ord: 2,
      status: "planned", aim: "", waits_on: [] }), item({ key: "member-votes", lane: "next", status: "testing",
      aim: "2027-02", was_aim: "2026-12", slip_why: "Waits on the new roster." })] });
    assert.equal(r.status, 200);
    r = await w.manager({ action: "put", kind: "issue", records: [issue(), issue({ key: "map-faint", status: "watching",
      ended_at: null, began_at: "2026-12-01T10:00:00Z" })] });
    assert.equal(r.status, 200);
    r = await w.manager({ action: "look" });
    assert.deepEqual(r.data.releases.map(x => [x.key, x.state]), [["elections-tabs", "waiting"], ["organization-day", "live"]],
                     "a release waiting first");
    assert.deepEqual(r.data.releases[1].pages, [{ label: "The House", url: "https://graniterecord.org/house" }]);
    assert.equal(r.data.releases[1].live_at, "2026-12-04T17:21:00.000Z", "a moment as UTC, whole");
    assert.deepEqual(r.data.roadmap.map(x => x.key), ["votes-hub", "member-votes", "ideas-map"], "lane by lane");
    assert.deepEqual(r.data.issues.map(x => [x.key, x.status]), [["map-faint", "watching"], ["night-late", "fixed"]],
                     "an open issue first");
    // Refused, naming the record and its field.
    const refuse = async (kind, rec, field) => {
      const x = await w.manager({ action: "put", kind, records: [release({ key: "fine-one" }), rec].slice(kind === "release" ? 0 : 1) });
      assert.equal(x.status, 400, field);
      assert.equal(x.data.why, "record", field);
      assert.ok(String(x.data.field).startsWith(field), `${field}: ${x.data.field}`);
    };
    await refuse("release", release({ colour: "red" }), "no field colour");
    await refuse("release", release({ key: "Bad Key" }), "key:");
    await refuse("release", release({ title: "" }), "title: empty");
    await refuse("release", release({ title: "x".repeat(161) }), "title: over 160");
    await refuse("release", release({ live_at: "4 December" }), "live_at: not a moment");
    await refuse("release", release({ live_at: null }), "live_at: missing");
    await refuse("release", waiting({ live_at: "2026-12-04T17:21:00Z" }), "live_at: a release waiting");
    await refuse("release", release({ state: "approved" }), "state: one of");
    for (const url of ["javascript:alert(1)", "https://evil.example/", "http://graniterecord.org/", "https://graniterecord.org/\"><b>"])
      await refuse("release", release({ pages: [{ label: "x", url }] }), "pages[0].url: not an address");
    await refuse("release", waiting({ preview: "https://evil.example/" }), "preview: not an address");
    await refuse("release", release({ readers: "one line" }), "readers: not a list");
    await refuse("release", release({ readers: Array(21).fill("x") }), "readers: over 20");
    await refuse("roadmap", item({ status: "approved" }), "status: one of");
    await refuse("roadmap", item({ was_aim: "2026-12" }), "slip_why:");
    await refuse("roadmap", item({ slip_why: "Late." }), "was_aim:");
    await refuse("roadmap", item({ aim: "January" }), "aim: not a month");
    await refuse("roadmap", item({ waits_on: ["Not A Key"] }), "waits_on[0]: not an entry's key");
    await refuse("roadmap", item({ ord: -1 }), "ord:");
    await refuse("issue", issue({ ended_at: null }), "ended_at: missing");
    await refuse("issue", issue({ checks: [""] }), "checks[0]: empty");
    for (const [body, why] of [[{ kind: "links", records: [release()] }, "kind"], [{ kind: "release", records: [] }, "records"],
                               [{ kind: "release", records: Array(51).fill(release()) }, "records"],
                               [{ kind: "release", records: [release(), release()] }, "a key twice"]]) {
      r = await w.manager({ action: "put", ...body });
      assert.deepEqual([r.status, r.data.why], [400, why]);
    }
    assert.equal(w.d1.rows("releases").length, 2, "a refused put writes nothing");
    // Words are cleaned as her notes are, one line where one line is kept.
    const c = await checkRecord("issue", issue({ title: "Late​  night\nstart", why: "One.\n\n\n\nTwo." }));
    assert.deepEqual([c.ok, c.rec.title, c.rec.why], [true, "Late night start", "One.\n\nTwo."]);
    // Pruned to the keys the laptop's file names.
    r = await w.manager({ action: "prune", kind: "release", keep: ["organization-day"] });
    assert.deepEqual([r.status, r.data], [200, { removed: ["elections-tabs"] }]);
    assert.deepEqual(w.d1.rows("releases").map(x => x.key), ["organization-day"]);
    for (const keep of [null, "organization-day", ["Bad Key"], Array(1001).fill("a-key")]) {
      r = await w.manager({ action: "prune", kind: "release", keep });
      assert.deepEqual([r.status, r.data.why], [400, "keep"]);
    }
    assert.deepEqual(w.d1.rows("activity").map(x => x.what).filter((x, i, a) => a.indexOf(x) === i),
                     ["put.release", "put.roadmap", "put.issue", "prune.release"]);
  } finally { w.close(); }
});

test("what the key cannot do: answer an entry, make or change a link, send an email, approve anything, read a contributor", async () => {
  const w = await world();
  try {
    const count = () => ["ask_answers", "messages", "links", "judgments", "items", "receipts"]
      .map(t => JSON.stringify(w.d1.rows(t))).join("|");
    const before = count();
    // Her page's routes do not know it: as a link's token, a 404, as from anyone.
    for (const [path, body] of [["/api/bench/asks", { action: "answer", key: "nav-rows", answer: "yes" }],
                                ["/api/bench/asks", { action: "message", note: "x" }],
                                ["/api/bench/links", { action: "make", name: "Mallory", queues: ["topic"] }],
                                ["/api/bench/links", { action: "keyresume", id: "key234" }],
                                ["/api/bench/admin", { action: "home" }], ["/api/bench/next", { queue: "topic" }],
                                ["/api/bench/judge", { queue: "topic", ref: "x", answer: { answer: "yes" } }]]) {
      const r = await w.call(path, { t: w.key, ...body });
      assert.equal(r.status, 404, `${path} ${body.action || ""}`);
    }
    // Its own route has no such action.
    for (const action of ["answer", "message", "make", "pause", "resume", "off", "takeback", "keyresume", "approve",
                          "merge", "email", "send", "mail", "links", "list", "judge", ""]) {
      const r = await w.manager({ action, key: "nav-rows", answer: "yes", name: "Mallory", id: "sam234", to: "admin@example.test" });
      assert.deepEqual([r.status, r.data.why], [400, "no such action"], action);
    }
    assert.equal(count(), before, "nothing of hers, of a link's or of the bench changed");
    // What it reads names no link and no contributor: her input and the dashboard's records alone.
    await w.call("/api/bench/next", { t: w.sam.token, queue: "topic" });
    for (const action of ["inbox", "look"]) {
      const r = await w.manager({ action });
      assert.doesNotMatch(r.text, /sam234|owner2|Sam\b|token|"link"|judgments/, action);
    }
    // And the route reaches for no email, link or answer of the store's: what it imports says so.
    const src = readFileSync(fileURLToPath(new URL("../../functions/api/bench/manager.js", import.meta.url)), "utf8");
    const lib = readFileSync(fileURLToPath(new URL("../../workers/bench/admin.js", import.meta.url)), "utf8");
    const imports = [src, lib].flatMap(s => [...s.matchAll(/^import[\s\S]*?from\s+"([^"]+)";/gm)].map(m => m[0])).join("\n");
    assert.doesNotMatch(imports, /mail|makeLink|setState|takeBack|askAnswer|judge|linkFor|ADMIN_EMAIL/,
                        "the key's code imports nothing that sends, links or answers");
    assert.doesNotMatch(src + lib, /env\.ADMIN_EMAIL|sendMail|fetch\(/, "and sends nothing anywhere");
  } finally { w.close(); }
});

test("the day's writes are capped, counted in the statement that spends them", async () => {
  const w = await world();
  try {
    const day = T0.slice(0, 10);
    w.d1.sql.prepare("UPDATE manager_keys SET writes = ?, writes_day = ?").run(MANAGER_WRITES - 1, day);
    assert.equal((await w.manager({ action: "read", answers: [] })).status, 200, "the last write of the day");
    let r = await w.manager({ action: "read", answers: [] });
    assert.deepEqual([r.status, r.data], [429, { why: "cap" }]);
    r = await w.manager({ action: "inbox" });
    assert.equal(r.status, 200, "reading is no write");
    w.d1.sql.prepare("UPDATE manager_keys SET writes = ?").run(MANAGER_WRITES - 10);
    r = await w.manager({ action: "put", kind: "release", records: Array.from({ length: 10 }, (_, i) => release({ key: `rel-${i}` })) });
    assert.deepEqual([r.status, r.data.why], [429, "cap"], "a put of ten spends eleven");
    assert.equal(w.d1.rows("releases").length, 0, "and writes nothing");
    w.later(24 * 3600);
    assert.equal((await w.manager({ action: "read", answers: [] })).status, 200, "a new day");
    assert.equal(w.d1.rows("manager_keys")[0].writes, 1);
  } finally { w.close(); }
});

test("the log is codes and counts: no key, no note, no reply, no title", async () => {
  const w = await world();
  try {
    await w.call("/api/bench/asks", { t: w.owner.token, action: "answer", key: "nav-rows", answer: "no", note: "Secret-ish note." });
    w.later(2);
    await w.call("/api/bench/asks", { t: w.owner.token, action: "message", note: "A message of hers." });
    await w.manager({ action: "inbox" });
    await w.manager({ action: "read", answers: [1], messages: [1] });
    await w.manager({ action: "reply", kind: "answer", id: 1, reply: "A reply of mine." });
    await w.manager({ action: "put", kind: "release", records: [release()] });
    await w.manager({ action: "put", kind: "release", records: [release({ colour: "x" })] });
    await w.manager({ action: "inbox" }, { key: "B".repeat(43) });
    w.d1.failWhen = sql => (/FROM ask_answers x LEFT JOIN asks/.test(sql) ? new Error(`boom ${w.key}`) : null);
    assert.equal((await w.manager({ action: "inbox" })).status, 503);
    w.d1.failWhen = null;
    const said = w.logs.lines.join("\n");
    for (const s of [w.key, "Secret-ish", "message of hers", "reply of mine", "Organization Day", "colour", "B".repeat(43)])
      assert.ok(!said.includes(s), `the log holds ${s.slice(0, 12)}`);
    assert.match(said, /manager\.inbox/);
    assert.match(said, /manager\.refused\.key/);
    assert.match(said, /manager\.error\./);
  } finally { w.close(); }
});
