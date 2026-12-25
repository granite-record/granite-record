// GRANITE_VERSION: 2026-12-05.6
// The watch (workers/watch/index.js; the design's D5), on the bench's own schema in the
// follow tests' fake D1, against an internet that is a function: the site, Healthchecks,
// GitHub and Cloudflare each answering in the shape its documentation gives. What it looks
// at and keeps, when each read is asked, what it refuses, that each secret goes to its own
// host alone, and that nothing of a secret or an answer's words reaches a log line or a row.
// preflight runs this file (_watch_worker). Every secret here is made up.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { FakeD1 } from "./follow/fake_d1.js";
import watch, { BODY_MOST, HOSTS, READS_QUERY, VISITS_QUERY, buildNamed, dayStarts, due, flipsOf, line, pageOf,
              pingAddress, run, sourceOf }
  from "../workers/watch/index.js";

// No test reaches the network: every run is handed a fetch of its own, and the global one fails.
globalThis.fetch = async url => { throw new Error(`a watch test reached for the network (${String(url).split("?")[0]})`); };

const SCHEMA = fileURLToPath(new URL("../workers/bench/schema.sql", import.meta.url));
const read = rel => readFileSync(new URL(rel, import.meta.url), "utf8").replace(/\r\n/g, "\n");
const COMMIT = "a".repeat(40), COMMIT2 = "b".repeat(40);
// Made-up secrets, each a word the tests look for wherever it must not be.
const SECRETS = { HEALTHCHECK_URL: "https://hc-ping.com/PINGKEYWATCH/graniterecord-watch", HC_READ_KEY: "HCREADKEYWATCH",
                  GITHUB_TOKEN: "GHTOKENWATCH", CF_API_TOKEN: "CFTOKENWATCH", CF_ACCOUNT_ID: "cfaccount0001",
                  CF_SITE_TAG: "cfsitetag0001" };
const NIGHTLY = "1234abcd".repeat(5), SENDER = "5678ef01".repeat(5);

const CHECKS = [
  { name: "graniterecord nightly", slug: "nightly", tags: "", desc: "", grace: 3600, n_pings: 40, status: "up",
    started: false, last_ping: "2026-12-05T09:40:00+00:00", next_ping: "2026-12-06T09:40:00+00:00", manual_resume: false,
    methods: "", unique_key: NIGHTLY, timeout: 86400 },
  { name: "follow sender", slug: "sender", tags: "", desc: "", grace: 600, n_pings: 900, status: "down", started: false,
    last_ping: "2026-12-05T12:00:00+00:00", next_ping: null, manual_resume: false, methods: "", unique_key: SENDER,
    timeout: 3600 }];
const FLIPS = {
  [NIGHTLY]: [{ timestamp: "2026-11-20T09:00:00+00:00", up: 0 }, { timestamp: "2026-11-20T15:30:00+00:00", up: 1 }],
  [SENDER]: [{ timestamp: "2026-12-05T13:00:00+00:00", up: 0 }] };
const RUNS = [
  { id: 901, name: "nightly", display_title: "nightly (scheduled, by the timer)", event: "workflow_dispatch",
    head_branch: "main", status: "in_progress", conclusion: null, run_started_at: "2026-12-05T08:17:03Z",
    created_at: "2026-12-05T08:17:01Z", updated_at: "2026-12-05T08:30:00Z" },
  { id: 900, name: "nightly", display_title: "nightly (scheduled, by the timer)", event: "workflow_dispatch",
    head_branch: "main", status: "completed", conclusion: "failure", run_started_at: "2026-12-04T08:17:02Z",
    created_at: "2026-12-04T08:17:01Z", updated_at: "2026-12-04T09:02:00Z" }];

// Cloudflare's day by the host a visit came from and by the page viewed; a private link's
// address among the pages, and this site among the hosts.
const group = (dimensions, visits, count) => ({ count, sum: { visits }, dimensions });
const SOURCES = [group({ refererHost: "www.google.com" }, 120, 150), group({ refererHost: "" }, 90, 200),
  group({ refererHost: "graniterecord.org" }, 0, 800), group({ refererHost: "dry-run.graniterecord.pages.dev" }, 2, 3),
  group({ refererHost: "google.com" }, 5, 5), group({ refererHost: "owner@example.test" }, 1, 1),
  group({ refererHost: "example.org" }, 0, 4)];
const PAGES = [group({ requestPath: "/" }, 200, 260), group({ requestPath: "/bill/2027/hb118" }, 30, 45),
  group({ requestPath: "/bill/2027/HB118.html" }, 1, 2), group({ requestPath: "/bills/" }, 10, 90),
  group({ requestPath: "/bench/PRIVATELINKWATCH" }, 3, 9), group({ requestPath: "/wp-login.php" }, 1, 1)];

const ok = body => [200, typeof body === "string" ? body : JSON.stringify(body)];
// The fake D1 gives a table's rows in the order they were written; a day's row is written by
// whichever read reaches it first, so the days are put in order before they are compared.
const byDay = rows => [...rows].sort((a, b) => a.day.localeCompare(b.day));
const ANSWERS = {
  home: () => ok("<!doctype html><title>Granite Record</title>"),
  build: () => ok({ finished: "2026-12-05T09:12:44", seconds: 1800, ok: true, commit: COMMIT }),
  count: () => ok("41\n"),
  checks: () => ok({ checks: CHECKS }),
  flips: key => ok(FLIPS[key] || []),
  runs: () => ok({ total_count: RUNS.length, workflow_runs: RUNS }),
  graphql: () => ok({ data: { viewer: { accounts: [{ rumPageloadEventsAdaptiveGroups: [{ count: 1234, sum: { visits: 456 } }] }] } },
                      errors: null }),
  reads: () => ok({ data: { viewer: { accounts: [{ sources: SOURCES, pages: PAGES }] } }, errors: null }),
  ping: () => ok("OK"),
};

// A bench database, and an internet that answers by host and path, recording every request.
function world({ env = SECRETS, answers = {} } = {}) {
  const d1 = new FakeD1(SCHEMA), asked = [], A = { ...ANSWERS, ...answers };
  const fetchImpl = async (url, init = {}) => {
    const u = new URL(url);
    asked.push({ url: String(url), host: u.hostname, path: u.pathname, search: u.search, method: init.method || "GET",
                 headers: { ...(init.headers || {}) }, body: init.body, redirect: init.redirect });
    const flips = /^\/api\/v3\/checks\/([^/]+)\/flips\/$/.exec(u.pathname);
    const route = u.hostname === "graniterecord.org"
      ? { "/": "home", "/build.json": "build", "/api/follow/count": "count" }[u.pathname]
      : u.hostname === "healthchecks.io" ? (u.pathname === "/api/v3/checks/" ? "checks" : flips ? "flips" : null)
      : u.hostname === "api.github.com" ? "runs" : u.hostname === "api.cloudflare.com"
        ? (String(init.body).includes("query Reads") ? "reads" : "graphql")
      : u.hostname === "hc-ping.com" ? "ping" : null;
    const a = route ? A[route](flips ? flips[1] : u, init) : [404, "no"];
    if (a === "hang")
      return new Promise((_, no) => init.signal.addEventListener("abort", () => no(init.signal.reason)));
    if (a instanceof Error) throw a;
    return new Response(a[1], { status: a[0] });
  };
  let clock = 0;
  const net = { fetchImpl, tick: () => (clock += 37), timeoutMs: 50 };
  const go = (at, more = {}) => run({ BENCH_DB: d1, ...env, ...more }, { now: new Date(at), ...net });
  const n = host => asked.filter(a => a.host === host).length;
  const task = name => d1.rows("watch_tasks").find(t => t.task === name);
  return { d1, asked, A, go, n, task, net };
}

test("a look every five minutes: the home page and /build.json, each timed, in one row keyed to the run's minute", async () => {
  const w = world();
  const out = await w.go("2026-12-05T14:00:07.250Z");
  assert.deepEqual(w.d1.rows("watch_probes"), [{ at: "2026-12-05T14:00:00.000Z", home_status: 200, home_ms: 37,
    build_status: 200, build_ms: 37, commit_sha: COMMIT, built: "2026-12-05T09:12:44", since: null }]);
  const site = w.asked.filter(a => a.host === "graniterecord.org");
  assert.deepEqual(site.slice(0, 2).map(a => [a.method, a.path]), [["GET", "/"], ["GET", "/build.json"]]);
  assert.equal(site[1].headers["Cache-Control"], "no-cache", "the build published, not a copy kept on the way");
  assert.deepEqual(out.codes.slice(0, 2), ["home 200", "build 200"]);
  assert.equal(out.fail, false);
  // A second run in the same minute writes no second look.
  await w.go("2026-12-05T14:00:40.000Z");
  assert.equal(w.d1.rows("watch_probes").length, 1);
});

test("since: none for a build published before the watch began, the minute a new one is first seen, kept through a look that could not read it", async () => {
  const w = world();
  await w.go("2026-12-05T14:00:00Z");
  w.A.build = () => [503, ""];
  await w.go("2026-12-05T14:05:00Z");
  w.A.build = () => ok({ finished: "2026-12-06T08:40:00", commit: COMMIT2 });
  await w.go("2026-12-06T08:45:00Z");
  await w.go("2026-12-06T08:50:00Z");
  // A build published from the laptop names no commit: a build all the same, and a new one.
  w.A.build = () => ok({ finished: "2026-12-06T15:00:00" });
  await w.go("2026-12-06T15:05:00Z");
  w.A.build = () => ok("<!doctype html><p>a page wearing the name</p>");
  await w.go("2026-12-06T15:10:00Z");
  w.A.build = () => ok({ finished: "2026-12-06T15:00:00" });
  await w.go("2026-12-06T15:15:00Z");
  assert.deepEqual(w.d1.rows("watch_probes").map(r => [r.at.slice(5, 16), r.build_status, r.commit_sha && r.commit_sha[0],
                                                       r.since && r.since.slice(5, 16)]),
    [["12-05T14:00", 200, "a", null], ["12-05T14:05", 503, null, null], ["12-06T08:45", 200, "b", "12-06T08:45"],
     ["12-06T08:50", 200, "b", "12-06T08:45"], ["12-06T15:05", 200, null, "12-06T15:05"], ["12-06T15:10", 200, null, null],
     ["12-06T15:15", 200, null, "12-06T15:05"]]);
});

test("fetch is called as a function, as Cloudflare's own fetch requires: a `this` of another object is refused", async () => {
  const w = world();
  // Cloudflare's fetch throws "Illegal invocation" when called as a method of another object;
  // node's does not, so the stand-in here refuses it the same way.
  const strict = function (url, init) {
    if (this !== undefined && this !== globalThis) throw new TypeError("Illegal invocation: function called with incorrect `this` reference");
    return w.net.fetchImpl(url, init);
  };
  const out = await run({ BENCH_DB: w.d1, ...SECRETS }, { now: new Date("2026-12-05T14:00:07.250Z"), fetchImpl: strict,
                                                          tick: w.net.tick, timeoutMs: 50 });
  const [row] = w.d1.rows("watch_probes");
  assert.deepEqual([row.home_status, row.build_status], [200, 200]);
  assert.deepEqual(out.codes.slice(0, 2), ["home 200", "build 200"]);
  assert.ok(!out.codes.some(c => /http-0|unreachable/.test(c)), out.codes.join(" | "));
  assert.equal(w.n("hc-ping.com"), 1, "the ping went out");
});

test("a site that does not answer is a look recorded as down, and the run's ping is a plain one", async () => {
  const w = world({ answers: { home: () => new Error("connection refused"), build: () => [503, "busy"] } });
  const out = await w.go("2026-12-05T14:00:00Z");
  const [row] = w.d1.rows("watch_probes");
  assert.deepEqual([row.home_status, row.home_ms, row.build_status, row.commit_sha], [0, null, 503, null]);
  assert.equal(out.fail, false, "the site down is what the watch is for, not the watch failing");
  const ping = w.asked.find(a => a.host === "hc-ping.com");
  assert.equal(ping.url, "https://hc-ping.com/PINGKEYWATCH/graniterecord-watch");
  assert.equal(ping.method, "POST");
  assert.match(ping.body, /^home 0\nbuild 503 unnamed\n/);
});

test("its ping is /fail only where the look could not be recorded: no database, or a write refused", async () => {
  const w = world();
  w.d1.failWhen = sql => (/INSERT INTO watch_probes/.test(sql) ? new Error("D1_ERROR: database is locked") : null);
  const out = await w.go("2026-12-05T14:00:00Z");
  assert.equal(out.fail, true);
  assert.ok(out.codes.includes("look-unrecorded error"), out.codes);
  assert.equal(w.asked.filter(a => a.host === "hc-ping.com").at(-1).url, "https://hc-ping.com/PINGKEYWATCH/graniterecord-watch/fail");
  const bare = world();
  const none = await run({ ...SECRETS }, { now: new Date("2026-12-05T14:00:00Z"), ...bare.net });
  assert.deepEqual(none.codes, ["no-database"]);
  assert.deepEqual(bare.asked.map(a => a.url), ["https://hc-ping.com/PINGKEYWATCH/graniterecord-watch/fail"]);
});

test("it asks five hosts alone, and each is sent its own secret and no other", async () => {
  const w = world();
  await w.go("2026-12-05T14:00:00Z");
  assert.deepEqual([...new Set(w.asked.map(a => a.host))].sort(), [...HOSTS].sort(), "each of its hosts, and no other");
  const where = s => [...new Set(w.asked.filter(a => JSON.stringify([a.url, a.headers, a.body ?? ""]).includes(s))
    .map(a => a.host))];
  assert.deepEqual(where("HCREADKEYWATCH"), ["healthchecks.io"]);
  assert.deepEqual(where("GHTOKENWATCH"), ["api.github.com"]);
  assert.deepEqual(where("CFTOKENWATCH"), ["api.cloudflare.com"]);
  assert.deepEqual(where("cfaccount0001"), ["api.cloudflare.com"]);
  assert.deepEqual(where("cfsitetag0001"), ["api.cloudflare.com"]);
  assert.deepEqual(where("PINGKEYWATCH"), ["hc-ping.com"]);
  assert.ok(w.asked.every(a => a.headers["User-Agent"] === "graniterecord-watch"), "every request names the watch");
  assert.ok(w.asked.every(a => a.redirect === "manual"),
            "no redirect is followed, so a secret never goes on to a host it was not sent to");
  for (const a of w.asked.filter(x => x.host === "graniterecord.org"))
    assert.deepEqual(Object.keys(a.headers).filter(k => !["User-Agent", "Cache-Control", "Accept"].includes(k)), [], a.path);
  // A ping address anywhere but Healthchecks' own hosts, or not https, is never asked.
  for (const bad of ["http://hc-ping.com/abc", "https://example.com/abc", "https://hc-ping.com.example.com/abc",
                     "https://user:pw@hc-ping.com/abc", "https://hc-ping.com/abc?x=1", "https://hc-ping.com:8443/abc",
                     "https://hc-ping.com/", "not an address"])
    assert.equal(pingAddress(bad), null, bad);
  assert.equal(pingAddress(" https://hc-ping.com/abc/ "), "https://hc-ping.com/abc");
  assert.equal(pingAddress("https://healthchecks.io/ping/abc"), "https://healthchecks.io/ping/abc");
  const elsewhere = world({ env: { ...SECRETS, HEALTHCHECK_URL: "https://example.com/ping" } });
  const out = await elsewhere.go("2026-12-05T14:00:00Z");
  assert.equal(elsewhere.n("example.com"), 0);
  assert.ok(out.codes.includes("ping-refused"), out.codes);
});

test("an hourly read is asked once in 55 minutes, not every five, whether it worked or not", async () => {
  const w = world({ answers: { runs: () => [502, "bad gateway"] } });
  await w.go("2026-12-05T14:00:00Z");
  const hc = w.n("healthchecks.io"), gh = w.n("api.github.com");
  assert.deepEqual([hc, gh], [3, 1], "the checks, each check's flips, and the runs");
  for (let m = 5; m < 55; m += 5) await w.go(`2026-12-05T14:${String(m).padStart(2, "0")}:00Z`);
  assert.deepEqual([w.n("healthchecks.io"), w.n("api.github.com")], [hc, gh]);
  assert.equal(w.d1.rows("watch_probes").length, 11, "and the site looked at every time");
  assert.deepEqual([w.task("nights").ok, w.task("nights").said], [0, "http-502"]);
  await w.go("2026-12-05T14:55:00Z");
  assert.deepEqual([w.n("healthchecks.io"), w.n("api.github.com")], [hc + 3, gh + 1]);
});

test("a Healthchecks key that can change the checks is refused, and nothing of its answer kept", async () => {
  for (const extra of [{ ping_url: "https://hc-ping.com/x" }, { update_url: "https://healthchecks.io/api/v3/checks/x" },
                       { uuid: "x" }, { pause_url: "https://healthchecks.io/api/v3/checks/x/pause" }]) {
    const w = world({ answers: { checks: () => ok({ checks: [{ ...CHECKS[0], ...extra }] }) } });
    await w.go("2026-12-05T14:00:00Z");
    assert.deepEqual(w.d1.rows("watch_checks"), [], Object.keys(extra)[0]);
    assert.deepEqual([w.task("checks").ok, w.task("checks").said], [0, "key-not-read-only"]);
    assert.equal(w.n("healthchecks.io"), 1, "no flips asked with it");
  }
});

test("the health checks: each one's name and state, and its flips from the last kept, each kept once", async () => {
  const w = world();
  await w.go("2026-12-05T14:00:00Z");
  assert.deepEqual(w.d1.rows("watch_checks").map(c => [c.label, c.status, c.last_ping, c.read_at]), [
    ["graniterecord nightly", "up", "2026-12-05T09:40:00.000Z", "2026-12-05T14:00:00.000Z"],
    ["follow sender", "down", "2026-12-05T12:00:00.000Z", "2026-12-05T14:00:00.000Z"]]);
  const first = w.asked.filter(a => a.path.endsWith("/flips/"));
  assert.deepEqual(first.map(a => [a.path, a.search]), [
    [`/api/v3/checks/${NIGHTLY}/flips/`, `?start=${Date.parse("2026-09-06T14:00:00Z") / 1000}`],
    [`/api/v3/checks/${SENDER}/flips/`, `?start=${Date.parse("2026-09-06T14:00:00Z") / 1000}`]]);
  assert.ok(first.every(a => a.headers["X-Api-Key"] === "HCREADKEYWATCH"));
  assert.deepEqual(w.d1.rows("watch_flips").map(f => [f.check_key === NIGHTLY ? "nightly" : "sender", f.at, f.up]), [
    ["nightly", "2026-11-20T09:00:00.000Z", 0], ["nightly", "2026-11-20T15:30:00.000Z", 1],
    ["sender", "2026-12-05T13:00:00.000Z", 0]]);
  // An hour on: asked from the last flip kept, the one it already has answered again and kept once; and a
  // check taken out of Healthchecks taken out here.
  FLIPS[SENDER].push({ timestamp: "2026-12-05T14:20:00+00:00", up: 1 });
  w.A.checks = () => ok({ checks: [CHECKS[1]] });
  await w.go("2026-12-05T15:00:00Z");
  assert.equal(w.asked.filter(a => a.path.endsWith("/flips/")).at(-1).search,
               `?start=${Date.parse("2026-12-05T13:00:00Z") / 1000}`);
  assert.deepEqual(w.d1.rows("watch_checks").map(c => c.label), ["follow sender"]);
  assert.equal(w.d1.rows("watch_flips").filter(f => f.check_key === SENDER).length, 2);
  FLIPS[SENDER].pop();
  // Healthchecks' words for a flip, and nothing else, are read.
  assert.deepEqual(flipsOf([{ timestamp: "2026-12-05T13:00:00+00:00", up: 1 }, { timestamp: "yesterday", up: 0 }, null]),
                   [{ at: "2026-12-05T13:00:00.000Z", up: 1 }]);
  assert.deepEqual(flipsOf({ flips: [{ timestamp: "2026-12-05T13:00:00Z", up: false }] }), [{ at: "2026-12-05T13:00:00.000Z", up: 0 }]);
  assert.equal(flipsOf("no"), null);
});

test("the nights: nightly.yml's runs on GitHub, kept, and brought up to date as they finish", async () => {
  const w = world();
  await w.go("2026-12-05T08:40:00Z");
  const asked = w.asked.find(a => a.host === "api.github.com");
  assert.equal(asked.url, "https://api.github.com/repos/granite-record/granite-record/actions/workflows/nightly.yml/runs?per_page=30");
  assert.equal(asked.headers.Authorization, "Bearer GHTOKENWATCH");
  const nights = () => w.d1.rows("watch_nights").sort((a, b) => b.run_id - a.run_id);
  assert.deepEqual(nights().map(r => [r.run_id, r.status, r.conclusion, r.started_at]), [
    [901, "in_progress", null, "2026-12-05T08:17:03.000Z"], [900, "completed", "failure", "2026-12-04T08:17:02.000Z"]]);
  w.A.runs = () => ok({ workflow_runs: [{ ...RUNS[0], status: "completed", conclusion: "success",
                                           updated_at: "2026-12-05T09:15:00Z" }, RUNS[1]] });
  await w.go("2026-12-05T09:40:00Z");
  assert.deepEqual(nights().map(r => [r.run_id, r.status, r.conclusion, r.updated_at]), [
    [901, "completed", "success", "2026-12-05T09:15:00.000Z"], [900, "completed", "failure", "2026-12-04T09:02:00.000Z"]]);
});

test("visits: yesterday by New Hampshire's date, read after six in the morning there, once a day, and again an hour after a failure", async () => {
  const w = world();
  await w.go("2026-12-05T10:30:00Z");
  assert.equal(w.n("api.cloudflare.com"), 0, "5:30 in the morning in New Hampshire");
  await w.go("2026-12-05T11:05:00Z");
  const visits = () => w.asked.filter(a => a.host === "api.cloudflare.com" && a.body.includes("query Visits"));
  const asked = visits();
  assert.equal(asked.length, 1);
  assert.equal(asked[0].url, "https://api.cloudflare.com/client/v4/graphql");
  assert.deepEqual([asked[0].method, asked[0].headers.Authorization], ["POST", "Bearer CFTOKENWATCH"]);
  const q = JSON.parse(asked[0].body);
  assert.equal(q.query, VISITS_QUERY);
  assert.deepEqual(q.variables, { account: "cfaccount0001", site: "cfsitetag0001", from: "2026-12-04T05:00:00.000Z",
                                  to: "2026-12-05T05:00:00.000Z" });
  assert.deepEqual(byDay(w.d1.rows("watch_days")).map(d => [d.day, d.visits, d.views]),
                   [["2026-12-04", 456, 1234], ["2026-12-05", null, null]]);
  await w.go("2026-12-05T13:05:00Z");
  assert.equal(visits().length, 1, "once a day");
  w.A.graphql = () => ok({ data: null, errors: [{ message: "not authorized" }] });
  await w.go("2026-12-06T11:05:00Z");
  assert.deepEqual([w.task("visits").ok, w.task("visits").said], [0, "query-refused"]);
  await w.go("2026-12-06T11:50:00Z");
  assert.equal(visits().length, 2, "not again within the hour");
  w.A.graphql = () => ok({ data: { viewer: { accounts: [{ rumPageloadEventsAdaptiveGroups: [] }] } } });
  await w.go("2026-12-06T12:05:00Z");
  assert.equal(visits().length, 3);
  assert.deepEqual(w.d1.rows("watch_days").find(d => d.day === "2026-12-05"), { day: "2026-12-05", visits: 0, views: 0,
    followers: 41, read_at: "2026-12-06T12:05:00.000Z" }, "a day nobody visited is nought, not unknown");
  // Days begin at New Hampshire's midnight, on either side of a change of the clock.
  assert.deepEqual([dayStarts("2027-03-14"), dayStarts("2027-03-15"), dayStarts("2026-11-01"), dayStarts("2026-11-02")],
    ["2027-03-14T05:00:00.000Z", "2027-03-15T04:00:00.000Z", "2026-11-01T04:00:00.000Z", "2026-11-02T05:00:00.000Z"]);
});

test("the counter that counts readers: the automatic one, which reports only wrong addresses, is left out, and so are the test copies", () => {
  for (const q of [VISITS_QUERY, READS_QUERY]) {
    const filters = q.match(/filter: \{ AND: \[.*?\] \}/g);
    assert.equal(filters.length, q === READS_QUERY ? 2 : 1);
    for (const f of filters) {
      assert.match(f, /\{ siteTag_neq: \$site \}, \{ requestHost: "graniterecord\.org" \}/);
      assert.doesNotMatch(f, /siteTag:/, "CF_SITE_TAG is the automatic counter's");
    }
  }
});

test("a day the watch ran and holds no count for is asked for on a later morning, a few at a time, and one it cannot have stops the rest", async () => {
  const w = world();
  const put = (day, visits) => w.d1.sql.prepare("INSERT INTO watch_days (day, visits, views, read_at) VALUES (?, ?, ?, ?)")
    .run(day, visits, visits, "2026-12-01T00:00:00.000Z");
  for (let d = 1; d <= 9; d++) put(`2026-12-${String(d + 9)}`, null);   // 10 to 18 December, cleared
  put("2026-12-09", 77);
  put("2026-11-01", null);                                              // past BACK_DAYS
  await w.go("2026-12-20T11:05:00Z");
  const held = () => w.d1.rows("watch_days").filter(d => d.visits !== null).map(d => d.day).sort();
  assert.deepEqual(held(), ["2026-12-09", "2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16",
                            "2026-12-17", "2026-12-18", "2026-12-19"], "yesterday and eight more, the newest first");
  assert.equal(w.d1.rows("watch_days").find(d => d.day === "2026-12-09").visits, 77, "a day counted is not asked again");
  assert.equal(w.task("visits").said, "ok back 8 of 8");
  await w.go("2026-12-21T11:05:00Z");
  assert.ok(held().includes("2026-12-10") && !held().includes("2026-11-01"));
  // Yesterday is had, an older day refused: the read worked, and says how far it got.
  const asked = [];
  w.d1.sql.prepare("UPDATE watch_days SET visits = NULL, views = NULL WHERE day IN ('2026-12-12', '2026-12-13')").run();
  w.A.graphql = init => { asked.push(1); return asked.length === 1 ? ANSWERS.graphql() : ok({ data: null, errors: [{}] }); };
  await w.go("2026-12-22T11:05:00Z");
  assert.deepEqual([w.task("visits").ok, w.task("visits").said, asked.length], [1, "ok back 0 of 2", 2]);
  assert.ok(!held().includes("2026-12-13"), "a day refused stays unknown, never nought");
});

test("sources and pages: the day's totals by host and by public page, a private address never kept, and the visits' count apart from it", async () => {
  const w = world();
  await w.go("2026-12-05T10:30:00Z");
  assert.equal(w.n("api.cloudflare.com"), 0, "5:30 in the morning in New Hampshire");
  await w.go("2026-12-05T11:05:00Z");
  const asked = w.asked.filter(a => a.host === "api.cloudflare.com" && a.body.includes("query Reads"));
  assert.equal(asked.length, 1);
  assert.equal(JSON.parse(asked[0].body).query, READS_QUERY);
  const rows = () => w.d1.rows("watch_reads").map(r => [r.day, r.kind, r.item, r.visits, r.views].join(" ")).sort();
  const day = ["2026-12-04 page / 200 260", "2026-12-04 page /bill/2027/hb118 31 47", "2026-12-04 page /bills 10 90",
               "2026-12-04 page other 4 10", "2026-12-04 source direct 90 200", "2026-12-04 source google.com 125 155",
               "2026-12-04 source other 1 1"];
  assert.deepEqual(rows(), day, "one name a page and a host; the site's own links, and a host no visit came from, no source");
  for (const s of ["PRIVATELINKWATCH", "privatelinkwatch", "/bench", "wp-login", "owner@example.test"])
    assert.ok(!w.d1.everyCell().some(c => String(c).includes(s)), `a row keeps ${s}`);
  assert.deepEqual([w.task("reads").ok, w.task("reads").said], [1, "ok 7"]);
  // A total Cloudflare sampled down to nothing takes the sources' sum; one that is larger stands.
  const visits = () => w.d1.rows("watch_days").find(d => d.day === "2026-12-04").visits;
  for (const [was, is] of [[0, 216], [900, 900]]) {
    w.d1.sql.prepare("UPDATE watch_days SET visits = ? WHERE day = '2026-12-04'").run(was);
    w.d1.sql.prepare("DELETE FROM watch_reads").run();
    w.d1.sql.prepare("UPDATE watch_tasks SET at = '2026-12-01T00:00:00.000Z', ok_at = '2026-12-01T00:00:00.000Z' WHERE task = 'reads'").run();
    await w.go("2026-12-05T11:06:00Z");
    assert.equal(visits(), is);
  }
  // Refused, or an answer of another shape: said, the day before kept, and the visits counted all the same.
  w.A.reads = () => ok({ data: null, errors: [{ message: "unknown field refererHost" }] });
  await w.go("2026-12-06T11:05:00Z");
  assert.deepEqual([w.task("reads").ok, w.task("reads").said, w.task("visits").said], [0, "query-refused", "ok"]);
  w.A.reads = () => ok({ data: { viewer: { accounts: [{ sources: [{ count: 1 }], pages: [] }] } } });
  await w.go("2026-12-06T12:05:00Z");
  assert.equal(w.task("reads").said, "unreadable");
  assert.deepEqual(rows(), day);
  // Read again, a day is written afresh and never added to.
  w.A.reads = ANSWERS.reads;
  await w.go("2026-12-06T13:05:00Z");
  w.d1.sql.prepare("UPDATE watch_tasks SET ok_at = NULL WHERE task = 'reads'").run();
  await w.go("2026-12-06T14:05:00Z");
  assert.equal(rows().length, 14);
  assert.equal(w.d1.rows("watch_reads").find(r => r.day === "2026-12-05" && r.item === "/").views, 260);
});

test("a source's name and a page's, as they are kept", () => {
  assert.deepEqual(["", null, "WWW.Bing.com", "graniterecord.org", "www.graniterecord.org", "nightly.graniterecord.pages.dev",
                    "notgraniterecord.org", "localhost", "a b.com", "x".repeat(120) + ".com"].map(sourceOf),
                   ["direct", "direct", "bing.com", null, null, null, "notgraniterecord.org", "other", "other", "other"]);
  assert.deepEqual(["/", "", "/index.html", "/bills.html", "/committee/H07", "/directory/legislators", "/legislator/ann-lee-merr-6",
                    "/es/", "/follow/confirm", "/bench/abc", "/api/report", "/bills/../bench/x", "/bill/2027/hb1?x=1", "/a".repeat(300)]
                     .map(pageOf),
                   ["/", "/", "/", "/bills", "/committee/h07", "/directory/legislators", "/legislator/ann-lee-merr-6", "/es",
                    "other", "other", "other", "other", "other", "other"]);
});

test("followers: the one figure /api/follow/count publishes, once a day, in that day's row", async () => {
  const w = world();
  await w.go("2026-12-05T14:00:00Z");
  assert.equal(w.d1.rows("watch_days").find(d => d.day === "2026-12-05").followers, 41);
  w.A.count = () => ok("<!doctype html>");
  await w.go("2026-12-06T14:00:00Z");
  assert.deepEqual([w.task("followers").ok, w.task("followers").said], [0, "unreadable"]);
  assert.equal(w.d1.rows("watch_days").find(d => d.day === "2026-12-06"), undefined);
});

test("what is past its keeping goes: looks, flips and nights after 90 days, days after 400", async () => {
  const w = world();
  const put = (sql, ...a) => w.d1.sql.prepare(sql).run(...a);
  for (const at of ["2026-09-06T13:55:00.000Z", "2026-09-06T14:05:00.000Z"]) {
    put("INSERT INTO watch_probes (at, home_status, build_status) VALUES (?, 200, 200)", at);
    put("INSERT INTO watch_flips (check_key, at, up) VALUES (?, ?, 1)", NIGHTLY, at);
    put("INSERT INTO watch_nights (run_id, title, event, branch, status, started_at, updated_at) VALUES (?, 'n', 'schedule', " +
        "'main', 'completed', ?, ?)", Date.parse(at) / 1000, at, at);
  }
  for (const day of ["2025-10-30", "2025-10-31"]) put("INSERT INTO watch_days (day, visits, read_at) VALUES (?, 1, ?)", day, day);
  for (const day of ["2025-10-30", "2025-10-31"])
    put("INSERT INTO watch_reads (day, kind, item, visits, views) VALUES (?, 'page', '/', 1, 1)", day);
  await w.go("2026-12-05T14:00:00Z");
  assert.deepEqual([...new Set(w.d1.rows("watch_reads").map(r => r.day))].sort(), ["2025-10-31", "2026-12-04"]);
  assert.deepEqual(w.d1.rows("watch_probes").map(r => r.at), ["2026-09-06T14:05:00.000Z", "2026-12-05T14:00:00.000Z"]);
  assert.ok(w.d1.rows("watch_flips").every(f => f.at >= "2026-09-06T14:00:00.000Z"));
  assert.deepEqual(w.d1.rows("watch_nights").filter(r => r.title === "n").map(r => r.started_at), ["2026-09-06T14:05:00.000Z"]);
  assert.deepEqual(byDay(w.d1.rows("watch_days")).map(d => d.day), ["2025-10-31", "2026-12-04", "2026-12-05"]);
  assert.deepEqual([w.task("prune").ok, w.task("prune").said], [1, "ok 5"]);
});

test("no secret, address or answer's words in its log line, its rows or its ping", async () => {
  const w = world({ answers: {
    graphql: () => ok({ errors: [{ message: "cfaccount0001 is not open to owner@example.test" }] }),
    reads: () => ok({ errors: [{ message: "cfaccount0001 is not open to owner@example.test" }] }),
    runs: () => [401, '{"message":"Bad credentials GHTOKENWATCH"}'],
    count: () => [500, "owner@example.test"] } });
  const out = await w.go("2026-12-05T14:00:00Z");
  const said = line(out);
  assert.match(said, /^watch home 200 \| build 200 \| checks ok 2 \| nights http-401 \| visits query-refused \| reads query-refused \| followers http-500 \| prune ok 0$/);
  const ping = w.asked.find(a => a.host === "hc-ping.com");
  const words = [...Object.values(SECRETS), "PINGKEYWATCH", "hc-ping", "owner@example.test", "Bad credentials", "not open"];
  for (const s of words) {
    assert.ok(!said.includes(s), `the log line says ${s}`);
    assert.ok(!String(ping.body).includes(s), `the ping says ${s}`);
    assert.ok(!w.d1.everyCell().some(c => c.includes(s)), `a row keeps ${s}`);
  }
  // As the cron runs it: one line on the console, the run's.
  const logged = [], was = console.log, waits = [];
  console.log = (...a) => logged.push(a.join(" "));
  try {
    await watch.scheduled({ scheduledTime: Date.parse("2026-12-05T14:00:00Z") }, { ...SECRETS, BENCH_DB: new FakeD1(SCHEMA) },
                          { waitUntil: p => waits.push(p) });
    await Promise.all(waits);
  } finally {
    console.log = was;
  }
  assert.equal(logged.length, 1, logged);
  assert.match(logged[0], /^watch home 0 \| build 0 unnamed \| checks http-0 \| /);
  assert.ok(!words.some(s => logged[0].includes(s)), logged[0]);
});

test("without its secrets it reads what it can, asks nothing else, and says which are missing", async () => {
  const w = world({ env: {} });
  const out = await w.go("2026-12-05T14:00:00Z");
  assert.deepEqual([...new Set(w.asked.map(a => a.path))], ["/", "/build.json", "/api/follow/count"]);
  assert.deepEqual(Object.fromEntries(w.d1.rows("watch_tasks").map(t => [t.task, [t.ok, t.said]])), {
    checks: [0, "no-key"], nights: [0, "no-token"], visits: [0, "no-token"], reads: [0, "no-token"], followers: [1, "ok"], prune: [1, "ok 0"] });
  assert.equal(w.d1.rows("watch_probes").length, 1);
  assert.equal(out.codes.at(-1), "ping-none");
});

test("an answer past 1 MiB is not read, and one that does not come in time is no answer", async () => {
  const w = world({ answers: { home: () => "hang",
                               build: () => ok({ finished: "2026-12-05T09:12:44", commit: COMMIT, pad: "x".repeat(BODY_MOST) }) } });
  await w.go("2026-12-05T14:00:00Z");
  const [row] = w.d1.rows("watch_probes");
  assert.deepEqual([row.home_status, row.home_ms, row.build_status, row.commit_sha, row.built], [0, null, 200, null, null]);
});

test("the timetable: an hourly read is due after 55 minutes; a daily one once its day's read has worked", () => {
  const at = s => new Date(s);
  assert.equal(due(undefined, at("2026-12-05T14:00:00Z")), true);
  const t = { at: "2026-12-05T14:00:00.000Z", ok: 1, ok_at: "2026-12-05T14:00:00.000Z" };
  assert.equal(due(t, at("2026-12-05T14:54:59Z")), false);
  assert.equal(due(t, at("2026-12-05T14:55:00Z")), true);
  assert.equal(due(t, at("2026-12-05T20:00:00Z"), true), false, "worked today in New Hampshire");
  assert.equal(due(t, at("2026-12-06T04:59:00Z"), true), false, "still the 5th there");
  assert.equal(due(t, at("2026-12-06T05:00:00Z"), true), true, "the 6th there");
  assert.equal(due({ at: "2026-12-05T15:00:00.000Z", ok: 0, ok_at: "2026-12-04T14:00:00.000Z" }, at("2026-12-05T16:00:00Z"), true),
               true, "failed today, an hour ago");
});

test("a build is read as /build.json names it, and as nothing else", () => {
  assert.deepEqual(buildNamed(JSON.stringify({ finished: "2026-12-05T09:12:44", commit: COMMIT })),
                   { built: "2026-12-05T09:12:44", commit: COMMIT });
  assert.deepEqual(buildNamed(JSON.stringify({ finished: "2026-12-05T09:12:44", commit: "abc" })),
                   { built: "2026-12-05T09:12:44", commit: null });
  for (const bad of ["<!doctype html>", "[]", "null", JSON.stringify({ commit: COMMIT }), JSON.stringify({ finished: "yesterday" })])
    assert.equal(buildNamed(bad), null, bad);
});

test("its own address answers nothing; its wrangler.toml: every five minutes, the bench's production database alone, no route, no secret's value", async () => {
  assert.equal((await watch.fetch(new Request("https://graniterecord-watch.example/"))).status, 404);
  const toml = read("../workers/watch/wrangler.toml");
  assert.match(toml, /^crons = \["\*\/5 \* \* \* \*"\]$/m);
  assert.match(toml, /^workers_dev = false$/m);
  assert.doesNotMatch(toml, /^\s*routes?\s*=/m);
  const site = read("../wrangler.toml");
  const prod = /\[\[env\.production\.d1_databases\]\]\nbinding = "BENCH_DB"\ndatabase_name = "graniterecord-bench"\ndatabase_id = "([^"]+)"/
    .exec(site);
  assert.ok(prod, "the site's production BENCH_DB is where this reads it");
  assert.ok(toml.includes(`[[d1_databases]]\nbinding = "BENCH_DB"\ndatabase_name = "graniterecord-bench"\ndatabase_id = "${prod[1]}"\n`));
  assert.equal((toml.match(/^binding = /gm) || []).length, 1, "one binding");
  assert.doesNotMatch(toml, /\[vars\]|FOLLOW_DB|r2_buckets|kv_namespaces|services/);
  for (const name of ["HEALTHCHECK_URL", "HC_READ_KEY", "GITHUB_TOKEN", "CF_API_TOKEN", "CF_ACCOUNT_ID", "CF_SITE_TAG"]) {
    assert.match(toml, new RegExp(`^#\\s+${name}\\s`, "m"), `${name} is named`);
    assert.doesNotMatch(toml, new RegExp(`^\\s*${name}\\s*=`, "m"), `${name} is given a value`);
  }
});
