// Live Now's script (src/pages/live.js) under node, after components.js as
// the page loads them (the live layer's design, section 7.1's page tests):
// stale is said as stale against next_check, and a quiet evening checked
// every 30 minutes is not; "not streaming" and "nothing is live" never
// appear; every status code of the votes file has its own sentence and an
// unknown one "Not read since"; a stream is matched to its meeting by stem;
// and a refresh keeps an opened player's iframe. preflight runs this suite
// (_live_tests).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import vm from "node:vm";
import { stem as workerStem } from "../../workers/live/youtube.js";

const read = rel => readFileSync(new URL(`../../${rel}`, import.meta.url), "utf8");
const CASES = JSON.parse(read("tests/components_cases.json"));

// The words site/components.js carries (build_pages.words_js): each file of
// src/pages/words/, its notes ("_" keys) left out, as components.py reads them.
const WORDBOOK = Object.fromEntries(readdirSync(new URL("../../src/pages/words/", import.meta.url))
  .filter(f => f.endsWith(".json")).sort().map(f =>
    [f.slice(0, -5), Object.fromEntries(Object.entries(JSON.parse(read(`src/pages/words/${f}`))).filter(([k]) => !k.startsWith("_")))]));

// components.js then live.js, in one context, as a page's head and body run them.
function load(extra = {}) {
  const ctx = vm.createContext({ console, Intl, Date, Math, JSON, Promise, setTimeout, clearTimeout, WORDBOOK, ...extra });
  ctx.window = ctx;
  vm.runInContext(read("src/pages/components.js"), ctx, { filename: "components.js" });
  vm.runInContext(read("src/pages/motions.js"), ctx, { filename: "motions.js" });
  vm.runInContext(read("src/pages/live.js"), ctx, { filename: "live.js" });
  return ctx;
}
const ctx = load();
const L = ctx.GRLive;
const T = s => Date.parse(s);
const NBSP = " ";

const file = (over = {}) => ({ kind: "live.streams", day: "2027-01-07", checked: "2027-01-07T19:14:00Z",
  next_check: "2027-01-07T19:16:00Z", status: { ok: true, problem: null, since: null }, streams: [], ...over });
const stream = over => ({ video: "AbCdEfGhIjK", chamber: "H", title: "House Finance (01/07/2027)", status: "live",
  scheduled: "2027-01-07T15:00:00Z", started: "2027-01-07T15:02:00Z", ended: null, embeddable: true, ...over });
const SCHEDULE = { days: { "2027-01-07": [
  { id: "H|Finance|2027-01-07", chamber: "H", kind: "standing", name: "House Finance", href: "/committee/H09",
    card: '<div class="calcard">House Finance, 10:00 AM</div>', match: ["house finance", "finance"] },
  { id: "H|Floor|2027-01-07", chamber: "H", kind: "floor", name: "House Session", href: "/session/H/2027-01-07",
    card: "", match: ["house session"] },
  { id: "S|Judiciary|2027-01-07", chamber: "S", kind: "standing", name: "Senate Judiciary", href: "/committee/S11",
    card: "", match: ["senate judiciary", "judiciary"] }] } };

test("times are the site's own: components.clock's cases, through New Hampshire's clock", () => {
  for (const c of CASES.clock.filter(c => typeof c.args[0] === "string" && /^\d{1,2}:\d\d$/.test(c.args[0]) && !c.args[1] && Number(c.args[0].split(":")[0]) < 24)) {
    const [h, m] = c.args[0].split(":").map(Number);
    const iso = new Date(Date.UTC(2027, 0, 7, h + 5, m)).toISOString();
    assert.equal(L.timeOf(iso), c.want, c.args[0]);
  }
  assert.equal(L.timeOf("2027-07-07T14:02:00Z"), `10:02${NBSP}AM`, "daylight time");
});

test("the title's stem is the Worker's, on every synthetic title and the committed index's", () => {
  const titles = JSON.parse(read("tests/live/youtube_items.json")).items.map(i => i.item.snippet && i.item.snippet.title).filter(Boolean);
  const csv = read("collected/videos/videos_house_2026-01-01_to_2026-06-30.csv").split("\n").slice(1, 400)
    .map(l => (l.match(/^[^,]*,("(?:[^"]|"")*"|[^,]*)/) || [])[1] || "").map(t => t.replace(/^"|"$/g, "").replace(/""/g, '"'));
  titles.push(...csv, "Committee of Conference on SB 534  (05/22/2026", "Ways & Means (1/7/27 - morning session)");
  assert.ok(titles.length > 300);
  for (const t of titles) assert.equal(L.stem(t), workerStem(t), t);
  assert.equal(L.sessionOf("House Session (12/04/2024)"), "H");
  assert.equal(L.sessionOf("Full Committee Work Session (01/07/2027)"), null);
});

test("stale is said as stale against next_check; a quiet evening checked every 30 minutes is not", () => {
  const f = file();
  assert.equal(L.streamsStatus(f, T("2027-01-07T19:21:00Z")).sentence, `No stream found right now (checked 2:14${NBSP}PM)`);
  assert.equal(L.streamsStatus(f, T("2027-01-07T19:21:01Z")).sentence, `Live status has not been checked since 2:14${NBSP}PM`);
  const evening = file({ checked: "2027-01-08T01:00:00Z", next_check: "2027-01-08T01:30:00Z" });
  assert.equal(L.streamsStatus(evening, T("2027-01-08T01:34:00Z")).kind, "fresh", "20:34, between looks");
  assert.equal(L.streamsStatus(file({ streams: [stream()] }), T("2027-01-07T19:15:00Z")).sentence,
               `Checked 2:14${NBSP}PM`);
  assert.equal(L.streamsStatus(file({ status: { ok: false, problem: "off" } }), T("2027-01-07T19:15:00Z")).sentence,
               "Live status is turned off");
  assert.equal(L.streamsStatus(null, T("2027-01-07T19:15:00Z"), 404).sentence, "Live status is not available");
  assert.equal(L.streamsStatus(file({ status: { ok: false, problem: "quota" } }), T("2027-01-07T19:15:00Z")).kind, "stale");
  assert.equal(L.streamsStatus(file(), T("2027-01-08T05:30:00Z")).kind, "stale", "yesterday's file is not today's");
  assert.equal(L.streamsStatus(null, T("2027-01-07T19:15:00Z"), 0).sentence, "Live status has not been checked yet today");
});

test('"not streaming" and "nothing is live" never appear, in any state the page can be in', () => {
  const said = [];
  const states = [file(), file({ streams: [stream()] }), file({ streams: [stream({ status: "ended", ended: "2027-01-07T17:00:00Z" })] }),
                  file({ status: { ok: false, problem: "off" } }), file({ status: { ok: false, problem: "key" } }), null];
  for (const f of states) for (const t of ["2027-01-07T19:15:00Z", "2027-01-07T23:00:00Z", "2027-01-08T12:00:00Z"]) {
    for (const http of [200, 404, 0]) {
      const v = L.view(f, SCHEDULE, T(t), http);
      said.push(v.status.sentence, ...v.live.map(c => c.parts.head + c.parts.foot), ...v.scheduled, ...v.nostream, ...v.earlier);
    }
  }
  const text = said.join("\n").toLowerCase();
  for (const bad of ["not streaming", "nothing is live", "no streams", "isn't live", "is not live"]) {
    assert.ok(!text.includes(bad), bad);
  }
});

test("a stream is matched to its meeting by stem; a session stream to the chamber's floor; another committee's is not", () => {
  const rows = SCHEDULE.days["2027-01-07"];
  assert.equal(L.match(stream(), rows).id, "H|Finance|2027-01-07");
  assert.equal(L.match(stream({ title: "House Finance - Division II (01/07/2027)" }), rows).id, "H|Finance|2027-01-07");
  assert.equal(L.match(stream({ title: "House Session (01/07/2027)" }), rows).id, "H|Floor|2027-01-07");
  assert.equal(L.match(stream({ title: "Senate Judiciary (01/07/2027)" }), rows), null, "the House's stream is not the Senate's committee");
  assert.equal(L.match(stream({ title: "Financial Institutions (01/07/2027)" }), rows), null, "'finance' is not 'financial'");
  const v = L.view(file({ streams: [stream(), stream({ video: "zzzzzzzzzzz", title: "Fiscal Committee (01/07/2027)" })] }),
                   SCHEDULE, T("2027-01-07T19:15:00Z"), 200);
  assert.deepEqual(Array.from(v.live, c => c.name), ["Fiscal Committee", "House Finance"]);
  assert.match(v.live[1].parts.head, /href="\/committee\/H09"/);
  assert.match(v.live[1].parts.head, new RegExp(`Live since 10:02${NBSP}AM`));
  assert.match(v.live[1].parts.foot, /calcard/);
  assert.equal(v.nostream.length, 2, "the floor and Senate Judiciary: on today's calendar, no stream found");
});

test("every status code of the votes file has its own sentence, and an unknown one is 'Not read since'", () => {
  const now = T("2027-01-07T15:44:00Z");
  const v = (status, over = {}) => ({ read_at: "2027-01-07T15:42:00Z", next_read_by: "2027-01-07T15:46:00Z",
                                      status, rollcalls: [{ body: "H", seq: 1 }], ...over });
  const got = {};
  for (const p of ["connect", "login", "encrypt", "query", "budget", "off", "day_over", "a_new_one"]) {
    got[p] = L.votesSentence(v({ state: "reading", problem: p, since: "2027-01-07T15:43:00Z" }), now, "H");
  }
  assert.equal(new Set(Object.values(got)).size, 8, "each its own");
  assert.match(got.connect, /could not be reached since/);
  assert.match(got.login, /refused the published login/);
  assert.match(got.encrypt, /encrypted connection/);
  assert.match(got.budget, /today's limit/);
  assert.match(got.off, new RegExp(`turned off by this site at 10:43${NBSP}AM`));
  assert.match(got.day_over, /Reading stopped for the day/);
  assert.match(got.a_new_one, new RegExp(`^Not read since 10:42${NBSP}AM\\.`));
  for (const s of Object.values(got)) assert.match(s, /Every vote reaches this page with tomorrow morning's record\.$/);
  assert.match(L.votesSentence(v({ state: "reading", problem: null }), now, "H"), /^Read from the General Court's database at 10:42/);
  assert.match(L.votesSentence(v({ state: "reading", problem: null }), T("2027-01-07T15:52:00Z"), "H"), /^Not read since/,
               "past next_read_by by more than 5 minutes");
  const none = L.votesSentence(v({ state: "reading", problem: null }, { rollcalls: [] }), now, "S");
  assert.match(none, /^No roll calls read yet today \(read at 10:42.*The Senate enters its roll calls after it rises\./);
  assert.match(L.votesSentence(null, now, "H"), /^No roll calls read today\./);
  for (const s of [...Object.values(got), none]) assert.doesNotMatch(s.toLowerCase(), /no votes/);
});

test("a chamber's roll calls, newest first, with the docket's outcome named as the docket's", () => {
  const f = { rollcalls: [
    { id: "2027-H-14", body: "H", seq: 14, bill: "2027-2028/HB2", bill_as_recorded: "HB2", question: "Ought to Pass", taken: "2027-01-07T15:41:07Z",
      yeas: 190, nays: 171, ballots_complete: true, docket: { outcome: "Motion Adopted" }, note: null },
    { id: "2027-H-15", body: "H", seq: 15, bill_as_recorded: "HB3", question: "Table", taken: "2027-01-07T15:50:00Z",
      yeas: 100, nays: 250, ballots_complete: false, docket: null, note: null },
    { id: "2027-S-3", body: "S", seq: 3, bill_as_recorded: "SB12", question: "OTP", taken: null, saved: "2027-01-08T14:12:00Z",
      yeas: 15, nays: 8, ballots_complete: true, docket: null, note: null }] };
  const h = L.votesItems(f, "H", { "2027-2028": { 2027: ["HB2", "HB3"] } });
  assert.equal(h.length, 2);
  assert.match(h[0], /data-id="2027-H-15".*outcome not yet in the docket.*names follow/);
  assert.match(h[1], /href="\/bill\/2027\/hb2".*Motion Adopted, clerk's docket.*names: in/);
  assert.match(L.votesItems(f, "S")[0], new RegExp(`saved at 9:12${NBSP}AM`));
});

test("a roll call's bill links to the page of the year it was introduced, through the term's index", () => {
  // The term's own index, as build_live.bill_years writes it: HB 1 of 2025
  // carried over into 2026; CACR 13 and HB 1442 introduced in 2026.
  const bills = { "2025-2026": { 2025: ["CACR5", "HB1", "SB12"], 2026: ["CACR13", "HB1442"] } };
  const rc = (b, term) => ({ id: "2026-H-3", body: "H", seq: 3, bill: `${term || "2025-2026"}/${b}`, bill_as_recorded: b,
    question: "OTP", taken: "2026-01-08T15:00:00Z", yeas: 1, nays: 0, ballots_complete: true, docket: null, note: null });
  // Voted in 2026, introduced in 2025: the 2025 page, never /bill/2026/hb1.
  assert.equal(L.billHref(rc("HB1"), bills), "/bill/2025/hb1");
  assert.equal(L.billHref(rc("HB 1"), bills), "/bill/2025/hb1");
  assert.equal(L.billHref(rc("CACR13"), bills), "/bill/2026/cacr13");
  const li = L.votesItems({ rollcalls: [rc("HB1")] }, "H", bills)[0];
  assert.match(li, /href="\/bill\/2025\/hb1"/);
  assert.doesNotMatch(li, /\/bill\/2026\//);
  // Not in the index, another term's, or no index at all: the number, unlinked.
  for (const [r, b] of [[rc("HB9999"), bills], [rc("HB1", "2027-2028"), bills], [rc("HB1"), undefined], [rc("HB1"), {}]]) {
    assert.equal(L.billHref(r, b), null);
    const item = L.votesItems({ rollcalls: [r] }, "H", b)[0];
    assert.doesNotMatch(item, /href=/);
    assert.match(item, /<span class="bmention" translate="no">HB/);
  }
  // A key the index would only hold by inheritance is not a bill.
  assert.equal(L.billHref(rc("HB1", "constructor"), bills), null);
  assert.equal(L.billHref({ ...rc("HB1"), bill: null, bill_as_recorded: "<b>x" }, bills), null);
  assert.match(L.votesItems({ rollcalls: [{ ...rc("HB1"), bill: null, bill_as_recorded: "<b>x" }] }, "H", bills)[0], /&lt;b&gt;x/);
  // A procedural vote: the words as typed, no bill, no link.
  assert.equal(L.billHref({ ...rc("SUSPRULE"), bill: null }, bills), null);
  // The link follows the record's reading of the field, not its words.
  assert.equal(L.billHref({ ...rc("HB 1-FN"), bill: "2025-2026/HB1" }, bills), "/bill/2025/hb1");
});

// ---- the votes file's rings, union and session card ----------------------------
const rcOf = over => ({ id: "2027-H-14", body: "H", seq: 14, bill: "2027-2028/HB2", bill_as_recorded: "HB2",
  question: "Ought to Pass", taken: "2027-01-07T15:41:07Z", saved: null, yeas: 186, nays: 169,
  ballots_complete: true, docket: null, note: null, ...over });

test("which side prevailed is a source's: the record's passed, else the clerk's docket; never the tally", () => {
  assert.equal(L.passedOf(rcOf({ passed: false })), false, "186-169 and sustained: the record says so");
  assert.equal(L.passedOf(rcOf({ docket: { outcome: "Motion Adopted" } })), true);
  assert.equal(L.passedOf(rcOf({ docket: { outcome: "Amendment Adopted" } })), true);
  assert.equal(L.passedOf(rcOf({ docket: { outcome: "Motion Failed" } })), false);
  assert.equal(L.passedOf(rcOf({ docket: { outcome: "Amendment Lost" } })), false);
  assert.equal(L.passedOf(rcOf({})), null, "no docket line yet: nobody says");
  assert.equal(L.passedOf(rcOf({ docket: { outcome: null } })), null);
  assert.equal(L.passedOf(rcOf({ passed: true, docket: { outcome: "Motion Failed" } })), true, "the record wins");
});

test("a ring is app.js's simpleDonut, drawn for the record's rows only", () => {
  const drawn = [];
  const c2 = load({ simpleDonut: (rc, bid, i, what) => { drawn.push({ rc, bid, i, what }); return `<svg data-i="${i}"></svg>`; } });
  const L2 = c2.GRLive;
  assert.equal(L.ring(rcOf({ passed: true }), 0), "", "no app.js on the page: no ring, the tally stands as text");
  assert.match(L2.ring(rcOf({ passed: false, threshold_needed: 237 }), 3), /data-i="3"/);
  assert.deepEqual(JSON.parse(JSON.stringify(drawn[0].rc)), { yeas: 186, nays: 169, passed: false, threshold_needed: 237 },
                   "the record's own outcome and threshold");
  assert.equal(drawn[0].what, "Roll call");
  // A live row: even with the docket's outcome, its threshold is not on record
  // (an override needs two thirds), and a ring would say one. Text only.
  for (const r of [rcOf({ yeas: 220, nays: 150, docket: { outcome: "Motion Failed" } }), rcOf({})]) {
    assert.equal(L2.ring(r, 4), "");
    assert.doesNotMatch(L2.votesItems({ rollcalls: [r] }, "H", undefined, { rings: true })[0], /<svg/);
  }
  assert.equal(drawn.length, 1, "simpleDonut asked for the record's row alone");
  const broken = load({ simpleDonut: () => { throw new Error("x"); } }).GRLive;
  assert.equal(broken.ring(rcOf({ passed: true }), 0), "", "a ring that throws costs the ring, not the list");
});

test("the overlay is the union by roll-call id, the record winning", () => {
  const record = { rollcalls: [rcOf({ id: "2027-H-14", seq: 14 }), rcOf({ id: "2027-H-15", seq: 15 })] };
  const live = { read_at: "2027-01-07T16:43:00Z", rollcalls: [rcOf({ id: "2027-H-14", seq: 14, yeas: 1 }), rcOf({ id: "2027-H-16", seq: 16 }),
    rcOf({ id: "2027-H-17", seq: 17 }), rcOf({ id: "2027-S-3", body: "S", seq: 3 })] };
  assert.deepEqual(L.overlay(record, live, "H").map(r => r.id), ["2027-H-17", "2027-H-16"]);
  assert.deepEqual(L.overlay(null, live, "H").map(r => r.id), ["2027-H-17", "2027-H-16", "2027-H-14"], "no record yet: every live one");
  assert.deepEqual([...L.overlay(record, null, "H")], []);
  assert.deepEqual([...L.overlay({ rollcalls: live.rollcalls }, live, "H")], [], "the record has every id: nothing overlaid");
  const items = L.votesItems(live, "H", undefined, { rollcalls: L.overlay(record, live, "H"), provisional: true });
  assert.equal(items.length, 2);
  assert.match(items[0], new RegExp(`data-id="2027-H-17".*provisional · read at 11:43${NBSP}AM`));
});

test("the votes file is asked every 30 seconds while a reader is at work, else every 2 minutes", () => {
  const now = T("2027-01-07T16:00:00Z");
  assert.equal(L.votesEvery({ next_read_by: "2027-01-07T16:02:00Z" }, now), 30000);
  assert.equal(L.votesEvery({ next_read_by: "2027-01-07T15:51:00Z" }, now), 30000, "overdue by 9 minutes: still close");
  assert.equal(L.votesEvery({ next_read_by: "2027-01-07T16:15:00Z" }, now), 120000, "the quarter-hour heartbeat");
  assert.equal(L.votesEvery({ next_read_by: "2027-01-07T13:00:00Z" }, now), 120000, "a reader stopped hours ago");
  assert.equal(L.votesEvery({ next_read_by: null }, now), 0, "no next read: the day is finished");
  assert.equal(L.votesEvery(null, now), 120000);
});

test("a finished day is asked no more: day_over, off, or no next read", () => {
  const now = T("2027-01-07T22:00:00Z");
  const done = [{ status: { state: "day_over" }, next_read_by: "2027-01-07T22:02:00Z" },
                { status: { state: "off" }, next_read_by: "2027-01-07T22:02:00Z" },
                { status: { state: "reading" }, next_read_by: null }];
  for (const f of done) {
    assert.equal(L.votesDone(f), true, JSON.stringify(f));
    assert.equal(L.votesEvery(f, now), 0);
  }
  assert.equal(L.votesDone(null), false, "no file yet: the sitting may not have started");
  assert.equal(L.votesEvery(null, now), 120000);
  assert.equal(L.votesEvery({ status: { state: "reading" }, next_read_by: "2027-01-07T22:02:00Z" }, now), 30000);
});

test("the poller: a finished file is not asked again on returning to the tab; resume() asks again", async () => {
  const asked = [];
  const doc = { hidden: false, _on: {}, addEventListener(t, f) { (this._on[t] = this._on[t] || []).push(f); } };
  let body = { n: 1, done: true };
  const p = L.poller({ doc, url: () => "/x", every: f => (f && f.done ? 0 : 60000),
    fetch: async u => { asked.push(u); return { status: 200, ok: true, headers: { get: () => '"e"' }, json: async () => body }; },
    onFile: () => {} });
  try {
    await p.first;
    assert.equal(asked.length, 1);
    doc.hidden = true; doc._on.visibilitychange.forEach(f => f());
    doc.hidden = false; doc._on.visibilitychange.forEach(f => f());
    await new Promise(r => setImmediate(r));
    assert.equal(asked.length, 1, "done: back to the tab asks nothing");
    body = { n: 2, done: true };
    await p.resume();
    assert.equal(asked.length, 2, "resume() asks");
  } finally { p.stop(); }
});

test("/live's card: a finished day stops asking; the next reader's day starts a fresh poller", async () => {
  const sched = { days: { "2027-01-07": [{ id: "f", chamber: "H", kind: "floor", name: "House Session", match: [] }],
                          "2027-01-08": [{ id: "g", chamber: "H", kind: "floor", name: "House Session", match: [] }] } };
  let at = T("2027-01-07T23:00:00Z");
  const { doc, els } = page();
  els["live-schedule"] = { textContent: JSON.stringify(sched) };
  els["live-now-votes"] = { hidden: true, innerHTML: "" };
  const asked = [];
  const fetch = async url => {
    asked.push(url);
    if (url === "/api/live/streams") return { status: 200, ok: true, headers: { get: () => '"s"' }, json: async () => file() };
    return { status: 200, ok: true, headers: { get: () => '"v"' },
             json: async () => ({ status: { state: "day_over", problem: "day_over", since: "2027-01-07T22:30:00Z" }, next_read_by: null, rollcalls: [] }) };
  };
  const p = L.start(doc, { fetch, now: () => at });
  try {
    await p.first;
    await p.votes.first;
    const first = p.votes;
    assert.deepEqual(asked.filter(u => u.startsWith("/api/live/votes/")), ["/api/live/votes/2027-01-07"]);
    at = T("2027-01-08T12:00:00Z");                                // 07:00 on the 8th
    await p.poll();
    assert.notEqual(p.votes, first, "a fresh poller for the new day");
    await p.votes.first;
    assert.equal(asked.at(-1), "/api/live/votes/2027-01-08");
  } finally { p.stop(); }
});

test("the poller: If-None-Match, a 304 keeps the file, a 404 forgets it, a new address starts afresh", async () => {
  const asked = [], heard = [];
  let answer = { status: 200, etag: '"a"', body: { n: 1 } };
  const doc = { hidden: false, addEventListener() {} };
  let url = "/x/1";
  const p = L.poller({ doc, url: () => url, every: () => 0,
    // As the browser's fetch: called with any `this` but the global, it throws.
    fetch: async function (u, init) {
      if (this !== undefined && this !== globalThis) throw new TypeError("Illegal invocation");
      asked.push([u, init.headers["If-None-Match"] || null]);
      return { status: answer.status, ok: answer.status === 200, headers: { get: () => answer.etag }, json: async () => answer.body }; },
    onFile: (f, code) => heard.push([f && f.n, code]) });
  await p.first;
  answer = { status: 304 };
  await p.poll();
  answer = { status: 503 };
  await p.poll();
  answer = { status: 404 };
  await p.poll();
  answer = { status: 200, etag: '"b"', body: { n: 2 } };
  await p.poll();
  url = "/x/2";
  await p.poll();
  assert.deepEqual(asked, [["/x/1", null], ["/x/1", '"a"'], ["/x/1", '"a"'], ["/x/1", '"a"'], ["/x/1", null], ["/x/2", null]]);
  assert.deepEqual(heard, [[1, 200], [1, 304], [1, 503], [null, 404], [2, 200], [2, 200]]);
  p.stop();
  await p.poll();
  assert.equal(asked.length, 6, "stopped: asks no more");
});

test("Live Now's session card: the chamber's list, its sentence, provisional, and its day's dated page", () => {
  const f = { read_at: "2027-01-07T16:43:00Z", next_read_by: "2027-01-07T16:45:00Z", status: { state: "reading", problem: null, since: null },
    rollcalls: [rcOf({ docket: { outcome: "Motion Adopted" } })] };
  const now = T("2027-01-07T16:44:00Z");
  const h = L.sessionCard(f, "H", now, 200, { "2027-2028": { 2027: ["HB2"] } });
  assert.match(h, /<h2 class="lv-name">House roll calls today<\/h2>/);
  assert.match(h, /href="\/bill\/2027\/hb2"/);
  assert.match(h, /Read from the General Court's database at 11:43/);
  assert.match(h, /Provisional: the night's record replaces this tomorrow morning; excusals settle days later\./);
  assert.match(h, /href="\/session\/H\/2027-01-07">The House today</);
  assert.doesNotMatch(h, /\/today"/, "the retired today page is linked nowhere");
  assert.doesNotMatch(h, /Senate names follow/);
  const s = L.sessionCard(f, "S", now, 200);
  assert.doesNotMatch(s, /<ol/, "no Senate roll calls: no list");
  assert.match(s, /No roll calls read yet today/);
  assert.doesNotMatch(s, /Provisional/);
  assert.match(L.sessionCard({ ...f, rollcalls: [rcOf({ body: "S", id: "2027-S-1" })] }, "S", now, 200),
               /Senate names follow once the Senate enters them/);
  assert.deepEqual([...L.sessionBodies(SCHEDULE, null, "2027-01-07")], ["H"], "the House's floor row");
  assert.deepEqual([...L.sessionBodies(SCHEDULE, { rollcalls: [rcOf({ body: "S" })] }, "2027-01-07")], ["H", "S"]);
  assert.deepEqual([...L.sessionBodies(SCHEDULE, null, "2027-01-08")], [], "no sitting: no card");
});

test("/live asks for the votes file only on a day the schedule has a sitting", async () => {
  for (const [day, want] of [["2027-01-07T16:44:00Z", 2], ["2027-01-08T16:44:00Z", 1]]) {
    const { doc, els } = page();
    els["live-now-votes"] = { hidden: true, innerHTML: "" };
    const asked = [];
    const fetch = async url => { asked.push(url);
      if (url === "/api/live/streams") return { status: 200, ok: true, headers: { get: () => '"s"' }, json: async () => file() };
      return { status: 404, ok: false, headers: { get: () => null }, json: async () => null }; };
    const p = L.start(doc, { fetch, now: () => T(day) });
    try {                                    // stopped whatever fails: no timer left to hang the run
      await p.first;
      if (p.votes) await p.votes.first;
      assert.equal(asked.length, want, day);
      if (want === 2) {
        assert.deepEqual(asked, ["/api/live/streams", "/api/live/votes/2027-01-07"]);
        assert.match(els["live-now-votes"].innerHTML, /No roll calls read today\./);
        assert.equal(els["live-now-votes"].hidden, false);
      }
    } finally { p.stop(); }
  }
});

test("a votes file that could not be fetched is said as such, never as a day with none", () => {
  const now = T("2027-01-07T15:45:00Z");
  for (const code of [0, 503]) {
    const s = L.votesSentence(null, now, "H", code);
    assert.match(s, new RegExp(`^The live votes could not be fetched at 10:45${NBSP}AM; this page asks again\\.`), String(code));
    assert.doesNotMatch(s, /No roll calls/);
  }
  assert.match(L.votesSentence(null, now, "H", 404), /^No roll calls read today\./, "a 404 is a day with no file");
});

test("Live Now's session card shows tallies as text, even where app.js is loaded", () => {
  const c2 = load({ simpleDonut: () => "<svg></svg>" });
  const h = c2.GRLive.sessionCard({ rollcalls: [rcOf({ docket: { outcome: "Motion Adopted" } })], status: {} }, "H", T("2027-01-07T16:44:00Z"), 200);
  assert.doesNotMatch(h, /<svg/);
  assert.match(h, /186&ndash;169/);
});

test("/live's session card keeps a sitting past midnight until 06:00, and an open page finds the next morning's", async () => {
  const sched = { days: { "2027-01-07": [{ id: "f", chamber: "H", kind: "floor", name: "House Session", match: [] }],
                          "2027-01-08": [], "2027-01-11": [{ id: "g", chamber: "S", kind: "floor", name: "Senate Session", match: [] }] } };
  let at = T("2027-01-08T05:10:00Z");                                    // 00:10 on the 8th
  const { doc, els } = page();
  els["live-schedule"] = { textContent: JSON.stringify(sched) };
  els["live-now-votes"] = { hidden: true, innerHTML: "" };
  const asked = [];
  const fetch = async url => {
    asked.push(url);
    if (url === "/api/live/streams") return { status: 200, ok: true, headers: { get: () => '"s"' }, json: async () => file() };
    return { status: 404, ok: false, headers: { get: () => null }, json: async () => null };
  };
  const p = L.start(doc, { fetch, now: () => at });
  try {
    await p.first;
    await p.votes.first;
    assert.ok(asked.includes("/api/live/votes/2027-01-07"), "the 7th's sitting, at 00:10 on the 8th");
    assert.equal(els["live-now-votes"].hidden, false);
    p.votes.stop();
    p.votes = null;
    // Monday morning, the page still open: the next streams poll starts the Senate's.
    at = T("2027-01-11T14:00:00Z");
    await p.poll();
    assert.ok(p.votes, "a poller for the new day");
    await p.votes.first;
    assert.equal(asked.at(-1), "/api/live/votes/2027-01-11");
  } finally { p.stop(); }
});

test("/live's votes poller: none before the streams answer or after a 404 there, stopped on a day with no sitting", async () => {
  const sched = { days: { "2027-01-07": [{ id: "f", chamber: "H", kind: "floor", name: "House Session", match: [] }], "2027-01-08": [] } };
  let at = T("2027-01-07T16:00:00Z"), streams = 404;
  const { doc, els } = page();
  els["live-schedule"] = { textContent: JSON.stringify(sched) };
  els["live-now-votes"] = { hidden: true, innerHTML: "" };
  const asked = [];
  const fetch = async url => {
    asked.push(url);
    if (url === "/api/live/streams" && streams === 200) return { status: 200, ok: true, headers: { get: () => '"s"' }, json: async () => file() };
    return { status: 404, ok: false, headers: { get: () => null }, json: async () => null };
  };
  let p = L.start(doc, { fetch, now: () => at });
  try {
    await p.first;
    assert.deepEqual(asked, ["/api/live/streams"], "no binding: the votes file is never asked");
    assert.equal(p.votes, null);
  } finally { p.stop(); }
  asked.length = 0; streams = 200;
  p = L.start(doc, { fetch, now: () => at });
  try {
    await p.first;
    await p.votes.first;
    assert.deepEqual(asked, ["/api/live/streams", "/api/live/votes/2027-01-07"]);
    const v = p.votes;
    at = T("2027-01-08T16:00:00Z");                                      // the next day: no sitting
    await p.poll();
    assert.equal(p.votes, null, "stopped");
    assert.equal(els["live-now-votes"].hidden, true);
    const n = asked.length;
    await v.poll();
    assert.equal(asked.length, n, "the stopped poller asks nothing");
  } finally { p.stop(); }
});

test("/live's session card before 06:00 is the day before's, and says so by its date", () => {
  const now = T("2027-01-08T09:30:00Z");                                // 04:30 on the 8th
  const h = L.sessionCard(null, "H", now, 404);
  assert.match(h, /<h2 class="lv-name">House roll calls of Thursday, January 7<\/h2>/);
  assert.match(h, /No roll calls read on Thursday, January 7\. Every vote reaches this page with this morning's record\./);
  assert.doesNotMatch(h, /today<\/h2>|tomorrow/);
  assert.match(h, /href="\/session\/H\/2027-01-07">The House on Thursday, January 7</, "the day before's dated page");
  assert.match(L.sessionCard(null, "S", T("2027-01-07T16:00:00Z"), 404), /Senate roll calls today/);
});

test("a stream's own committee is the longest name it begins with, and as each channel writes it", () => {
  const rows = [
    { id: "ed", chamber: "S", kind: "standing", match: ["senate education", "education"] },
    { id: "edfin", chamber: "S", kind: "standing", match: ["senate education finance", "education finance"] },
    { id: "housing", chamber: "H", kind: "standing", match: ["house housing", "housing", "house committee on housing"] },
    { id: "jlcar", chamber: "", kind: "study", match: ["administrative rules", "jlcar administrative rules"] },
    { id: "c564", chamber: "", kind: "conference", match: ["committee of conference on sb564"] },
    { id: "c1099", chamber: "", kind: "conference", match: ["committee of conference on hb1099"] },
    { id: "c1807", chamber: "", kind: "conference", match: ["committee of conference on hb1807"] },
  ];
  const of = (title, chamber) => [...L.covers({ title, chamber }, rows)].map(r => r.id);   // an array of this realm
  assert.deepEqual(of("Senate Education Finance (03/03/2026)", "S"), ["edfin"], "not Senate Education, listed first");
  assert.deepEqual(of("Senate Education (03/03/2026)", "S"), ["ed"]);
  assert.deepEqual(of("House Committee on Housing (02/10/2026)", "H"), ["housing"]);
  assert.deepEqual(of("JLCAR Administrative Rules (02/20/2026)", "H"), ["jlcar"]);
  assert.deepEqual(of("Committee of Conference on SB 564 (05/22/2026)", "S"), ["c564"], "the bill spaced or not");
  assert.deepEqual(of("Committee of Conference on SB564 (05/22/2026)", "S"), ["c564"]);
  assert.deepEqual(of("Committee of Conference on HB 1099, HB 1807 (05/22/2026)", "H"), ["c1099", "c1807"]);
  assert.deepEqual(of("Committee of Conference on HB 109 (05/22/2026)", "H"), [], "HB 109 is not HB 1099");
});

test("the wall: a stream its owner keeps to YouTube is a link and never a player; every tile says what its meeting is", () => {
  const { doc, els } = page(), box = els["live-now-streams"];
  const row = { id: "f", chamber: "H", kind: "standing", name: "House Finance", href: "/committee/H34",
                labels: [["Standing Committee", "k-other"], ["Work Session", "k-meet"]], match: ["house finance"],
                card: '<details class="calmeet"><summary><span class="calcmte">House Finance</span>'
                  + '<span class="chip calkind k-meet">Work Session</span></summary><p class="calslot"><span class="chip calkind k-meet">Work Session</span></p></details>' };
  const card = (video, over = {}) => { const s = stream({ video, ...over }); return { video, row, name: "House Finance", stream: s,
    parts: L.cardParts(s, row), embeddable: s.embeddable !== false }; };
  L.drawWall(doc, box, [card("AAAAAAAAAAA"), card("BBBBBBBBBBB", { embeddable: false })]);
  assert.match(box.children[0].innerHTML, /data-embed="AAAAAAAAAAA\|0\|lv-AAAAAAAAAAA"/);
  assert.match(box.children[0].innerHTML, /src="\/api\/live\/picture\/AAAAAAAAAAA"/, "the picture is asked of this site");
  assert.doesNotMatch(box.children[0].innerHTML, /ytimg|<iframe/, "nothing of YouTube's before a press");
  assert.doesNotMatch(box.children[1].innerHTML, /data-embed|lv-sound/);
  assert.match(box.children[1].innerHTML, /Watch on YouTube/);
  assert.match(box.children[0].querySelector(".lv-head").innerHTML, /Standing Committee.*Work Session.*House Finance/);
  const foot = box.children[0].querySelector(".lv-foot").innerHTML;
  assert.match(foot, /Today's calendar/);
  assert.equal(foot.match(/calkind/g).length, 1, "the kinds are said on the tile, and by each time in the calendar");
  assert.equal(box.getAttribute("data-focus"), "", "two are side by side");
  L.drawWall(doc, box, [card("AAAAAAAAAAA")]);
  assert.equal(box.getAttribute("data-focus"), "AAAAAAAAAAA", "one alone has its calendar beside it");
  assert.match(L.labels(null), /Not on today's calendar/);
});

test("the latest roll call: the motion, the bill, its title from the day's calendar and the count; only on its own chamber's sitting", () => {
  const row = { kind: "floor", chamber: "H", card: '<a class="cbn" href="bill/2026/hb1477.html">HB 1477</a><span class="cbt">relative to a tax.</span>' };
  const f = { rollcalls: [rcOf({ id: "a", seq: 1, body: "H", bill_as_recorded: "HB 2", question: "Ought to Pass" }),
                          rcOf({ id: "b", seq: 2, body: "H", bill_as_recorded: "HB 1477", question: "Lay on Table", yeas: 185, nays: 149, docket: null })] };
  const h = L.latestVote(f, row, {});
  assert.match(h, /<strong>Lay on the Table:<\/strong> HB 1477, relative to a tax <span class="lv-tally">\(185 Yes, 149 No\)<\/span>/);
  assert.doesNotMatch(h, /passed|failed|adopted/i, "no source for the outcome, so none is said");
  assert.equal(L.latestVote(f, { kind: "floor", chamber: "S", card: "" }, {}), "");
  assert.equal(L.latestVote(f, { kind: "standing", chamber: "H", card: "" }, {}), "");
  assert.equal(L.latestVote(null, row, {}), "");
});

// A page just deep enough for L.start: the stream cards' box, keyed children.
function page() {
  const els = {};
  const mk = tag => {
    const on = new Set();
    const e = { tagName: tag, attrs: {}, children: [], hidden: false, textContent: "", className: "", _html: "",
      classList: { toggle(k, v) { if (v === undefined ? !on.has(k) : v) on.add(k); else on.delete(k); }, add: k => on.add(k), contains: k => on.has(k) },
      setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return this.attrs[k] ?? null; },
      appendChild(c) { c.parent = this; this.children.push(c); return c; },
      remove() { if (this.parent) this.parent.children = this.parent.children.filter(x => x !== this); },
      querySelector(sel) {
        const m = /^\[data-video="(.*)"\]$/.exec(sel);
        if (m) return this.children.find(c => c.attrs["data-video"] === m[1]) || null;
        const k = sel.replace(/^\./, "");
        this.parts = this.parts || {};
        return (this.parts[k] = this.parts[k] || mk("div"));
      },
      querySelectorAll(sel) { return sel === "[data-video]" || sel === ".lv-tile" ? this.children.filter(c => c.attrs["data-video"]) : []; } };
    Object.defineProperty(e, "innerHTML", { get() { return this._html; }, set(v) { this._html = String(v); } });
    return e;
  };
  for (const id of ["live-now-streams", "live-now-status", "live-now-scheduled", "live-now-nostream", "live-now-earlier",
                    "live-now-scheduled-h", "live-now-earlier-h"]) els[id] = mk("div");
  els["live-schedule"] = { textContent: JSON.stringify(SCHEDULE) };
  const doc = { hidden: false, _on: {}, getElementById: id => els[id] || null, createElement: mk,
                addEventListener(t, f) { (this._on[t] = this._on[t] || []).push(f); } };
  return { doc, els };
}

test("a refresh keeps an opened player's card, and a card whose stream ended goes; a 404 asks no more", async () => {
  const { doc, els } = page();
  let answer = { status: 200, etag: '"e1"', body: file({ streams: [stream()] }) };
  const asked = [];
  const fetch = async (url, init) => {
    asked.push(init.headers["If-None-Match"] || null);
    return { status: answer.status, ok: answer.status === 200, headers: { get: () => answer.etag },
             json: async () => answer.body };
  };
  const now = () => T("2027-01-07T19:15:00Z");
  const p = L.start(doc, { fetch, now });
  try {                                      // stopped whatever fails: no timer left to hang the run
  await p.first;
  const box = els["live-now-streams"];
  assert.equal(box.children.length, 1);
  const card = box.children[0];
  card.playerOpened = true;                  // the reader pressed play: the iframe lives in this card
  answer = { status: 200, etag: '"e2"', body: file({ checked: "2027-01-07T19:16:00Z", next_check: "2027-01-07T19:18:00Z",
                                                     streams: [stream()] }) };
  await p.poll();
  assert.equal(box.children[0], card, "the same card, its player untouched");
  assert.ok(box.children[0].playerOpened);
  assert.deepEqual(asked, [null, '"e1"'], "If-None-Match on the next poll");
  answer = { status: 200, etag: '"e3"', body: file({ streams: [stream({ status: "ended", ended: "2027-01-07T19:10:00Z" })] }) };
  await p.poll();
  assert.equal(box.children.length, 0, "its stream ended: the card goes");
  assert.match(els["live-now-earlier"].innerHTML, /House Finance/);
  assert.equal(els["live-now-earlier-h"].hidden, false, "a list with a line: its heading");
  assert.equal(els["live-now-scheduled-h"].hidden, true, "an empty list shows no heading");
  answer = { status: 404, etag: null, body: null };
  await p.poll();
  assert.equal(els["live-now-status"].textContent, "Live status is not available");
  const n = asked.length;
  await p.poll();
  assert.equal(asked.length, n, "after a 404 it asks no more");
  } finally { p.stop(); }
});

// ---- the session-day pages (sections 4.2 and 4.3) --------------------------------
// A morning page or a dated page's hook, deep enough for startDay and
// startOverlay: elements by id. The morning page's #lv-cards holds a .lv-rcs
// place for each bill on the agenda; a card startDay adds is a child whose
// .lv-rcs is its querySelector's part.
function dayPage({ body = "H", day = "2027-01-07", agenda = [], bills = {}, hook = null } = {}) {
  const mk = (attrs = {}, cls = "") => {
    const e = { attrs: { ...attrs }, className: cls, hidden: false, textContent: "", children: [], _html: "",
      getAttribute(k) { return this.attrs[k] ?? null; }, setAttribute(k, v) { this.attrs[k] = String(v); },
      appendChild(c) { c.parent = this; this.children.push(c); return c; },
      remove() { if (this.parent) this.parent.children = this.parent.children.filter(x => x !== this); },
      querySelector(sel) {
        this.parts = this.parts || {};
        return (this.parts[sel] = this.parts[sel] || mk());
      },
      querySelectorAll(sel) {
        if (sel === ".lv-rcs") return this.places || [];
        if (sel.startsWith(".")) return this.children.filter(c => c.className.split(" ").includes(sel.slice(1)));
        return [];
      } };
    Object.defineProperty(e, "innerHTML", { get() { return this._html; }, set(v) { this._html = String(v); } });
    return e;
  };
  const els = {};
  if (hook) {
    els["live-votes"] = mk({ "data-day": hook.day, "data-body": hook.body || body });
  } else {
    els["live-day"] = mk({ "data-morning": "1", "data-day": day, "data-body": body });
    els["live-day-status"] = mk();
    els["lv-cards"] = mk();
    els["lv-cards"].places = agenda.map(b => mk({ "data-bill": b }, "lv-rcs"));
    els["lv-nobill"] = mk();
    if (!agenda.length) els["lv-none"] = mk();             // the night's "No bills are listed" line
    els["nobill"] = mk();
    els["nobill"].hidden = true;
  }
  els["live-bills"] = { textContent: JSON.stringify(bills) };
  const doc = { hidden: false, _on: {}, getElementById: id => els[id] || null, createElement: () => mk(),
                addEventListener(t, f) { (this._on[t] = this._on[t] || []).push(f); } };
  return { doc, els };
}
// A fetch answering by address: {url: body} for 200, a missing address 404.
function server(files) {
  const asked = [];
  const fetch = async (url, init) => {
    asked.push(url);
    const body = files[url];
    const status = body === undefined ? 404 : 200;
    return { status, ok: status === 200, headers: { get: () => (status === 200 ? `"${url}"` : null) }, json: async () => body };
  };
  return { fetch, asked };
}
const liveFile = (date, rcs, over = {}) => ({ api: 1, kind: "session.votes", date, provisional: true,
  read_at: `${date}T16:43:00Z`, next_read_by: `${date}T16:45:00Z`, status: { state: "reading", problem: null, since: null },
  rollcalls: rcs, tallies: [], ...over });

test("the reader's session day is New Hampshire's, the day before until 06:00", () => {
  assert.equal(L.readerDay(T("2027-01-08T10:59:00Z")), "2027-01-07", "05:59 EST: still the 7th");
  assert.equal(L.readerDay(T("2027-01-08T11:00:00Z")), "2027-01-08", "06:00 EST");
  assert.equal(L.readerDay(T("2027-01-08T04:30:00Z")), "2027-01-07", "23:30 EST on the 7th");
  assert.equal(L.readerDay(T("2027-03-01T10:00:00Z")), "2027-02-28", "05:00 EST on 1 March: across a month");
  assert.equal(L.readerDay(T("2027-06-01T09:59:00Z")), "2027-05-31", "05:59 EDT");
  assert.equal(L.readerDay(T("2027-06-01T10:00:00Z")), "2027-06-01", "06:00 EDT");
  assert.equal(L.daysBetween("2027-01-07", "2027-01-21"), 14);
  assert.equal(L.daysBetween("2027-03-13", "2027-03-15"), 2, "across the change to daylight time");
  assert.equal(L.dayWords("2027-01-07"), "Thursday, January 7");
});

test("a roll call on the day is the session page's vote block: its motion in the vote words, the outcome a source gives, the count; no time, no names", () => {
  const b = L.voteBlock(rcOf({ id: "2027-H-14", passed: true, taken: "2027-01-07T15:31:00Z", ballots_complete: true }), "H");
  assert.match(b, /^<div class="dvote" data-rc="2027-H-14"><p class="dvh">Ought to Pass \(<span data-term="OTP">OTP<\/span>, Pass the bill\)<\/p>/,
               "the head in votes.json's words, as the session page heads it");
  assert.match(b, /class="chip rcres pass">Motion Passed: Bill Passed</);
  assert.match(b, /<b>186&ndash;169<\/b> on a roll call/);
  assert.doesNotMatch(b, /10:31|names|provisional|rcrec/, "no clock, no names, and no record line where the words are the head's");
  const otp = L.voteBlock(rcOf({ question: "OTP", passed: true }), "H");
  assert.match(otp, /<p class="dvh">Ought to Pass \(/, "the clerk's OTP read as the motion");
  assert.match(otp, /<p class="rcrec">In the record: OTP<\/p>/, "and the clerk's words kept under it");
  const open = L.voteBlock(rcOf({ docket: null, passed: null }), "H");
  assert.match(open, /outcome not yet in the docket/);
  assert.doesNotMatch(open, /rcres/, "no source, no chip: the tally never says who prevailed");
  assert.match(L.voteBlock(rcOf({ docket: { outcome: "Motion Failed" } }), "H"), /rcres fail/);
});

// The words the night writes into the page (build_live_session.live_words),
// enough of narrative.RECOMMENDATION for these votes; closing.json's from
// WORDBOOK, as components.js carries them.
const WORDS = { closing: WORDBOOK.closing, roll_call: "roll call",
  recommendation: [["ought to pass with amendment", "pass it with changes"], ["ought to pass", "pass it"],
                   ["inexpedient to legislate", "kill it"], ["lay on table", "lay it on the table"],
                   ["indefinitely postpone", "kill it and keep it from coming back this session"]] };

test("In short: each vote in the session page's sentence, in the day's order, a second alike said again", () => {
  const rcs = [rcOf({ id: "a", seq: 1, question: "Inexpedient to Legislate", passed: false, yeas: 150, nays: 200 }),
               rcOf({ id: "b", seq: 2, question: "Ought to Pass", passed: true }),
               rcOf({ id: "c", seq: 3, question: "Ought to Pass", passed: true })];
  const h = L.inShort(rcs, "H", WORDS);
  assert.equal(h, '<p class="dsum"><span class="dsumlab">In short</span> The House rejected a motion to kill it on a '
    + "roll call 150–200. The House voted to pass it on a roll call 186–169. The House again voted to pass "
    + "it on a roll call 186–169.</p>");
  assert.match(L.inShort([rcOf({ question: "Ought to Pass", passed: null, docket: null })], "S", WORDS),
               /The Senate took up a motion to pass it on a roll call 186–169; the record does not say whether it carried\./,
               "no source for the outcome: said as open, never guessed from the count");
  assert.match(L.inShort([rcOf({ question: "Ought to Pass", passed: false, yeas: 220, nays: 150, threshold_needed: 247 })], "H", WORDS),
               /short of the two-thirds majority it needed/);
  assert.equal(L.inShort([], "H", WORDS), "", "no vote: no In short");
  assert.doesNotMatch(h, /goes to|sends it|Governor/, "nothing the day cannot know about what the votes mean");
});

test("In short says a veto vote and a failed two-thirds motion as the night's page does", () => {
  assert.match(L.inShort([rcOf({ question: "Veto Override", passed: true, yeas: 250, nays: 110 })], "H", WORDS),
               /The House voted 250–110 to override the governor's veto on a roll call, meeting the two thirds threshold\./);
  assert.match(L.inShort([rcOf({ question: "VETO MESSAGE - Roll Call Required", passed: false, yeas: 14, nays: 10, body: "S" })], "S", WORDS),
               /the veto was sustained/, "the clerk's veto question is a veto, never quoted");
  const s = L.inShort([rcOf({ question: "Suspend the Rules", bill: null, passed: false, yeas: 220, nays: 150 })], "H", WORDS);
  assert.match(s, /short of the two-thirds majority it needed/, "a majority of yeas and Motion Failed say why, with no threshold in the file");
  assert.doesNotMatch(L.inShort([rcOf({ question: "Ought to Pass", passed: false, yeas: 220, nays: 150 })], "H", WORDS), /short of/,
                      "a majority motion is never said to have needed more");
});

test("the day over, a bill still pending had no roll call, and says so", async () => {
  const pg = dayPage({ agenda: ["HB2", "HB9"], bills: { "2027-2028": { 2027: ["HB2", "HB9"] } } });
  for (const p of pg.els["lv-cards"].places) p.innerHTML = '<p class="lv-pending">Pending: Ought to Pass ...</p>';
  const done = liveFile("2027-01-07", [rcOf({ id: "2027-H-14", seq: 14, passed: true })],
    { status: { state: "day_over", problem: "day_over", since: "2027-01-07T22:30:00Z" }, next_read_by: null });
  const p = L.startDay(pg.doc, { fetch: server({ "/api/live/votes/2027-01-07": done }).fetch, now: () => T("2027-01-07T23:00:00Z") });
  try {
    await p.first;
    const [hb2, hb9] = pg.els["lv-cards"].places;
    assert.match(hb2.innerHTML, /data-rc="2027-H-14"/);
    assert.match(hb9.innerHTML, /No roll call on this bill was read today\. The night's record will say what happened to it\./);
    assert.doesNotMatch(hb9.innerHTML, /Pending/);
  } finally { p.stop(); }
  // While the day is still being read, the pending line stands.
  const pg2 = dayPage({ agenda: ["HB9"] });
  pg2.els["lv-cards"].places[0].innerHTML = '<p class="lv-pending">Pending: Ought to Pass ...</p>';
  const p2 = L.startDay(pg2.doc, { fetch: server({ "/api/live/votes/2027-01-07": liveFile("2027-01-07", []) }).fetch,
                                   now: () => T("2027-01-07T16:44:00Z") });
  try { await p2.first; assert.match(pg2.els["lv-cards"].places[0].innerHTML, /Pending/); } finally { p2.stop(); }
});

test("the morning page draws In short under a bill's votes, replacing the night's pending line", async () => {
  const pg = dayPage({ agenda: ["HB2"], bills: { "2027-2028": { 2027: ["HB2"] } } });
  pg.els["lv-cards"].places[0].innerHTML = '<p class="lv-pending">Pending: the committee recommends ...</p>';
  pg.els["live-words"] = { textContent: JSON.stringify({ recommendation: WORDS.recommendation, roll_call: "roll call" }) };
  const files = { "/api/live/votes/2027-01-07": liveFile("2027-01-07", [rcOf({ id: "2027-H-14", seq: 14, passed: true })]) };
  const p = L.startDay(pg.doc, { fetch: server(files).fetch, now: () => T("2027-01-07T16:44:00Z") });
  try {
    await p.first;
    const place = pg.els["lv-cards"].places[0].innerHTML;
    assert.doesNotMatch(place, /lv-pending/, "the first vote replaces the pending line");
    assert.match(place, /data-rc="2027-H-14".*<p class="dsum"><span class="dsumlab">In short<\/span> The House voted to pass it/);
  } finally { p.stop(); }
});

test("the day's roll calls by bill, in the order each was first voted on; a vote on no bill apart; the other chamber's not", () => {
  const g = L.byBill([rcOf({ id: "c", seq: 16, bill: "2027-2028/HB2" }), rcOf({ id: "a", seq: 14, bill: "2027-2028/HB9" }),
                      rcOf({ id: "b", seq: 15, bill: "2027-2028/HB2" }), rcOf({ id: "n", seq: 13, bill: null }),
                      rcOf({ id: "s", body: "S", seq: 1, bill: "2027-2028/SB1" })], "H");
  assert.deepEqual([...g.bills].map(x => [x[0], [...x[1]].map(r => r.id)]), [["HB9", ["a"]], ["HB2", ["b", "c"]]]);
  assert.deepEqual([...g.nobill].map(r => r.id), ["n"]);
  const none = L.byBill(null, "H");
  assert.deepEqual([[...none.bills], [...none.nobill]], [[], []]);
});

test("the morning page fills each card's place, adds a card for a bill off the calendar, and keeps a vote on no bill apart", async () => {
  const now = () => T("2027-01-07T16:44:00Z");
  const { doc, els } = dayPage({ agenda: ["HB9", "HB2"], bills: { "2027-2028": { 2027: ["HB2", "HB9", "HB40"] } } });
  const live = liveFile("2027-01-07", [rcOf({ id: "2027-H-14", seq: 14, bill: "2027-2028/HB2", passed: true }),
                                       rcOf({ id: "2027-H-15", seq: 15, bill: "2027-2028/HB40", docket: null }),
                                       rcOf({ id: "2027-H-16", seq: 16, bill: null, bill_as_recorded: "SUSPRULE" }),
                                       rcOf({ id: "2027-S-1", body: "S", seq: 1, bill: "2027-2028/SB1" })]);
  const { fetch, asked } = server({ "/api/live/votes/2027-01-07": live });
  const p = L.startDay(doc, { fetch, now });
  try {
    await p.first;
    assert.deepEqual(asked, ["/api/live/votes/2027-01-07"], "the day's file and nothing else");
    const [hb9, hb2] = els["lv-cards"].places;
    assert.equal(hb9.innerHTML, "", "a bill not voted on yet keeps its empty place");
    assert.match(hb2.innerHTML, /data-rc="2027-H-14".*186&ndash;169/);
    const added = els["lv-cards"].children;
    assert.equal(added.length, 1, "one card added: HB 40, voted on and not on the calendar");
    assert.match(added[0].innerHTML, /data-id="HB40".*href="\/bill\/2027\/hb40".*HB 40/);
    assert.match(added[0].innerHTML, /class="lv-offcal">Voted on today; not on the day's calendar\.</,
                 "an added card says why it is there");
    assert.match(added[0].querySelector(".lv-rcs").innerHTML, /data-rc="2027-H-15".*outcome not yet in the docket/);
    assert.match(els["lv-nobill"].innerHTML, /data-rc="2027-H-16"/);
    assert.equal(els["nobill"].hidden, false);
    assert.doesNotMatch(els["lv-cards"].children.map(c => c.innerHTML).join("") + hb2.innerHTML + hb9.innerHTML, /2027-S-1/,
                        "the Senate's roll call is not on the House's page");
    assert.match(els["live-day-status"].textContent, /^Read from the General Court's database at 11:43/);
    // The next read: the same card is filled again, not added twice.
    await p.votes.poll();
    assert.equal(els["lv-cards"].children.length, 1);
  } finally { p.stop(); }
});

test("the morning page polls only on its own day, and a finished day is asked no more", async () => {
  const timers = [];
  const c2 = load({ setTimeout: (f, ms) => { timers.push(ms); return timers.length; }, clearTimeout: () => {} });
  const files = { "/api/live/votes/2027-01-07": liveFile("2027-01-07", [rcOf({})]) };
  for (const [at, want, file] of [["2027-01-07T16:44:00Z", [30000]], ["2027-01-07T20:00:00Z", [120000]],
                                  ["2027-01-08T10:30:00Z", [120000], "05:30 on the 8th: still the 7th's day"],
                                  ["2027-01-08T11:30:00Z", [], "06:30 on the 8th: asked once, no more"],
                                  ["2027-01-07T10:30:00Z", [120000], "05:30 on its own day: asked every 2 minutes, to find the day"],
                                  ["2027-01-06T20:00:00Z", [120000], "the day before: asked every 2 minutes"]]) {
    timers.length = 0;
    const pg = dayPage();
    const p = c2.GRLive.startDay(pg.doc, { fetch: server(files).fetch, now: () => T(at) });
    try {
      await p.first;
      await new Promise(r => setImmediate(r));
      assert.deepEqual([...timers], want, file || at);
    } finally { p.stop(); }
  }
  timers.length = 0;
  const done = { "/api/live/votes/2027-01-07": liveFile("2027-01-07", [], {
    status: { state: "day_over", problem: "day_over", since: "2027-01-07T22:30:00Z" }, next_read_by: null }) };
  const p = c2.GRLive.startDay(dayPage().doc, { fetch: server(done).fetch, now: () => T("2027-01-07T23:00:00Z") });
  try {
    await p.first;
    await new Promise(r => setImmediate(r));
    assert.deepEqual([...timers], [], "day_over: no timer");
  } finally { p.stop(); }
});

test("live.js starts the morning page by itself where the page has #live-day, and asks nothing on a page without one", async () => {
  for (const [ids, want] of [[true, ["/api/live/votes/2027-01-07"]], [false, []]]) {
    const pg = dayPage();
    if (!ids) delete pg.els["live-day"];
    pg.doc.querySelectorAll = () => [];                // components.js's own wiring finds nothing to wire
    const asked = [];
    const held = [];
    const ctx = load({ document: pg.doc, setTimeout: (f, ms) => { held.push(ms); return held.length; }, clearTimeout: () => {},
                       Date: class extends Date { static now() { return T("2027-01-07T16:44:00Z"); } },
                       fetch: async url => { asked.push(url); return { status: 404, ok: false, headers: { get: () => null }, json: async () => null }; } });
    await new Promise(r => setImmediate(r));
    assert.deepEqual(asked, want, ids ? "the page's own day, asked by itself" : "no #live-day: nothing asked");
    assert.ok(ctx.GRLive);
  }
});

test("a sitting with no bills listed: the night's line stays until a bill's first vote adds its card", async () => {
  const pg = dayPage({ bills: { "2027-2028": { 2027: ["HB1"] } } });
  const files = { "/api/live/votes/2027-01-07": liveFile("2027-01-07", [rcOf({ bill: null, bill_as_recorded: "SUSPRULE" })]) };
  const p = L.startDay(pg.doc, { fetch: server(files).fetch, now: () => T("2027-01-07T16:44:00Z") });
  try {
    await p.first;
    assert.equal(pg.els["lv-none"].hidden, false, "a vote on no bill adds no card");
    files["/api/live/votes/2027-01-07"] = liveFile("2027-01-07", [rcOf({ id: "2027-H-2", seq: 2, bill: "2027-2028/HB1" })]);
    await p.votes.poll();
    assert.equal(pg.els["lv-cards"].children.length, 1);
    assert.equal(pg.els["lv-none"].hidden, true, "the first card: the line goes");
  } finally { p.stop(); }
});

test("the morning page with no live file: says so, never as a sitting with no votes yet when it could not be fetched", async () => {
  let pg = dayPage({ body: "S" });
  let p = L.startDay(pg.doc, { fetch: server({}).fetch, now: () => T("2027-01-07T15:45:00Z") });
  try {
    await p.first;
    assert.match(pg.els["live-day-status"].textContent, /^No roll calls read today\./);
    assert.equal(pg.els["nobill"].hidden, true);
  } finally { p.stop(); }
  pg = dayPage();
  const fetch = async () => ({ status: 503, ok: false, headers: { get: () => null }, json: async () => null });
  p = L.startDay(pg.doc, { fetch, now: () => T("2027-01-07T15:45:00Z") });
  try {
    await p.first;
    assert.match(pg.els["live-day-status"].textContent, /^The live votes could not be fetched at 10:45/);
  } finally { p.stop(); }
  assert.equal(L.startDay(dayPage({ day: "today" }).doc, { fetch: server({}).fetch }), null, "a day that is no date asks nothing");
});

test("the dated page's overlay: within 14 days, the live roll calls the record lacks; none without a record; older pages ask nothing", async () => {
  const record = { date: "2027-01-07", rollcalls: [rcOf({ id: "2027-H-14", seq: 14 })] };
  const live = liveFile("2027-01-07", [rcOf({ id: "2027-H-14", seq: 14 }), rcOf({ id: "2027-H-16", seq: 16 }),
                                       rcOf({ id: "2027-S-2", body: "S", seq: 2 })]);
  const files = { "/session/H/2027-01-07.json": record, "/api/live/votes/2027-01-07": live };
  // On the day: drawn, and polling.
  let pg = dayPage({ hook: { day: "2027-01-07" } });
  let s = server(files);
  let p = L.startOverlay(pg.doc, { fetch: s.fetch, now: () => T("2027-01-07T20:00:00Z") });
  try {
    await p.first;
    const html = pg.els["live-votes"].innerHTML;
    assert.match(html, /Read during the day/);
    assert.equal((html.match(/<li /g) || []).length, 1);
    assert.match(html, /data-id="2027-H-16".*provisional · read at/);
    assert.equal(pg.els["live-votes"].hidden, false);
    assert.equal(L.votesEvery(live, T("2027-01-07T20:00:00Z")) > 0, true);
  } finally { p.stop(); }
  // The record has caught up: nothing drawn.
  pg = dayPage({ hook: { day: "2027-01-07" } });
  s = server({ ...files, "/session/H/2027-01-07.json": { date: "2027-01-07", rollcalls: live.rollcalls } });
  p = L.startOverlay(pg.doc, { fetch: s.fetch, now: () => T("2027-01-09T20:00:00Z") });
  try {
    await p.first;
    assert.equal(pg.els["live-votes"].innerHTML, "");
    assert.equal(pg.els["live-votes"].hidden, true);
  } finally { p.stop(); }
  // No record file: nothing drawn, the live file not even asked.
  pg = dayPage({ hook: { day: "2027-01-07" } });
  s = server({ "/api/live/votes/2027-01-07": live });
  p = L.startOverlay(pg.doc, { fetch: s.fetch, now: () => T("2027-01-08T20:00:00Z") });
  await p.first;
  assert.deepEqual(s.asked, ["/session/H/2027-01-07.json"]);
  assert.equal(pg.els["live-votes"].innerHTML, "");
  p.stop();
  // Fifteen days on, or a page dated ahead: no request at all.
  for (const at of ["2027-01-22T20:00:00Z", "2027-01-06T20:00:00Z"]) {
    pg = dayPage({ hook: { day: "2027-01-07" } });
    s = server(files);
    assert.equal(L.startOverlay(pg.doc, { fetch: s.fetch, now: () => T(at) }), null, at);
    assert.deepEqual(s.asked, []);
  }
  const last = L.startOverlay(dayPage({ hook: { day: "2027-01-07" } }).doc, { fetch: server(files).fetch, now: () => T("2027-01-21T20:00:00Z") });
  try { assert.ok(last, "fourteen days on: still asked"); await last.first; } finally { last.stop(); }
});

test("the overlay polls only while its date is today in New Hampshire", async () => {
  const files = { "/session/H/2027-01-07.json": { date: "2027-01-07", rollcalls: [] },
                  "/api/live/votes/2027-01-07": liveFile("2027-01-07", [rcOf({})]) };
  const timers = [];
  const c2 = load({ setTimeout: (f, ms) => { timers.push(ms); return timers.length; }, clearTimeout: () => {} });
  for (const [at, want] of [["2027-01-07T16:44:00Z", [30000]], ["2027-01-07T20:00:00Z", [120000]], ["2027-01-08T20:00:00Z", []]]) {
    timers.length = 0;
    const pg = dayPage({ hook: { day: "2027-01-07" } });
    const p = c2.GRLive.startOverlay(pg.doc, { fetch: server(files).fetch, now: () => T(at) });
    await p.first;
    await new Promise(r => setImmediate(r));
    assert.deepEqual([...timers], want, at);
  }
});
