// GRANITE_VERSION: 2026-12-05.6
/*
 * THE WATCH (the design's D5; the owner approved it on 5 December 2026). A Worker with no
 * address whose cron, every five minutes, looks at graniterecord.org and writes what it saw
 * to the bench's database (BENCH_DB; workers/bench/schema.sql, THE WATCH), where her
 * dashboard's Home and Site read it (workers/bench/admin.js watchView). It answers no request
 * and writes nowhere else.
 *
 * EVERY RUN: the home page and /build.json -- each one's HTTP status and how long it took to
 * its last byte, and the build /build.json names (its commit, and when it finished) -- in one
 * row keyed to the run's scheduled minute; and since when that build has been the one
 * published: the first look that saw it, or none where it was published before the watch
 * began. Then a ping to its own Healthchecks check, so that a watch that stops is said.
 *
 * EVERY HOUR (a read at most once in 55 minutes, whether it worked or not): Healthchecks'
 * checks, each one's name and state and its flips between up and down, with a read-only key;
 * and the nightly's runs on GitHub (nightly.yml), with a token that reads Actions and nothing
 * else.
 *
 * EVERY DAY: after 06:00 by New Hampshire's clock, yesterday's visits and page views there,
 * from Cloudflare Web Analytics (a token that reads Account Analytics); and, in a request of
 * its own, the day's totals for each site that sent readers here and each page of the site
 * read (the owner, 23 December 2026); and how many people
 * follow bills, the one figure /api/follow/count publishes. A daily read that fails is asked
 * again an hour later, until it works that day. And what is past its keeping is deleted:
 * looks, flips and nights after 90 days, days after 400.
 *
 * OF READERS, COUNTS ALONE: visits and page views a day, those totals by the site a visit
 * came from (its host, never its address) and by the site's own public page (PUBLIC; any
 * other address is counted as "other" and not kept), and how many follow bills. It is
 * given no database but the bench's -- never the follow database -- and keeps of a request
 * it made nothing but its status and how long it took. Its own requests are not visits:
 * Cloudflare counts a page view from the page's script, which nothing here runs.
 *
 * WHAT IT ASKS, AND WITH WHAT. Five hosts (HOSTS), each sent its own secret and no other: the
 * site, nothing; healthchecks.io, HC_READ_KEY; api.github.com, GITHUB_TOKEN;
 * api.cloudflare.com, CF_API_TOKEN with CF_ACCOUNT_ID and CF_SITE_TAG; and HEALTHCHECK_URL,
 * asked only where it is https on hc-ping.com or healthchecks.io. A Healthchecks key that can
 * change the checks -- its answer carries a check's ping, update, pause or resume address, or
 * its uuid -- is refused, and nothing of its answer kept. Every answer is waited for 10
 * seconds and read to 1 MiB at most, and none is followed where it redirects: a redirect is
 * the answer, so a secret never goes on to a host it was not sent to.
 *
 * WHO IS TOLD WHEN IT BREAKS. Every run pings HEALTHCHECK_URL: a plain ping, its body the
 * run's codes; /fail only where the look could not be recorded (no database bound, or a
 * write refused), which is the watch itself failing. A site found down is a look recorded,
 * shown on her dashboard, and not a failure of the watch. A read that fails is written to
 * watch_tasks with a code, which her Site tab shows.
 *
 * ITS LOG is one line a run (line()): codes and numbers, never a secret, an address, or
 * anything an answer said.
 *
 * NOT TRIED AGAINST THE REAL SERVICES. Each answer's shape is the one its documentation
 * gives, and the tests hold the code to that shape. Cloudflare's GraphQL query for visits
 * (VISITS_QUERY) most of all: the first morning's read says whether it reads, on her Site tab.
 */

import { addDays, errName, nhClock } from "../follow/common.js";

export const SITE = "https://graniterecord.org";
export const REPO = "granite-record/granite-record";
export const WORKFLOW = "nightly.yml";
const HC_API = "https://healthchecks.io/api/v3";
const GITHUB = "https://api.github.com";
const CF_GRAPHQL = "https://api.cloudflare.com/client/v4/graphql";
// Every host the watch asks, and the only ones.
export const HOSTS = ["graniterecord.org", "healthchecks.io", "hc-ping.com", "api.github.com", "api.cloudflare.com"];
export const AGENT = "graniterecord-watch";
export const TIMEOUT_MS = 10000;
export const BODY_MOST = 1 << 20;
// An hourly read is asked at most once in 55 minutes, so that one cron in twelve asks it.
export const HOURLY_MS = 55 * 60 * 1000;
export const KEEP_DAYS = 90;
export const DAYS_KEPT = 400;
// Yesterday's visits are read after this hour of New Hampshire's morning.
export const MORNING = 6;
// Healthchecks' checks read, and GitHub's runs asked for, at most.
export const CHECKS_MOST = 20;
export const RUNS_ASKED = 30;
const DAY_MS = 86400000;

// THE COUNTER THAT COUNTS READERS (25 December 2026). Each page carries two of Cloudflare's
// counters: the one Pages adds to every page it serves, and the zone's automatic one, which also
// goes on the answer to an address that is no page. A page with both sends its view to the first
// alone, so the second counts nothing but wrong addresses. CF_SITE_TAG is the second's, and until
// this day the visits here were its: on 23 December all 197 addresses it named were 404s, a
// crawler's that set the menu's links after a bill's address. So that one is left out, and what
// is counted is graniterecord.org's own pages: the test copies on pages.dev carry the first too.
const READERS = "{ siteTag_neq: $site }, { requestHost: \"graniterecord.org\" }, ";

// Cloudflare Web Analytics: one New Hampshire day's page views (count) and visits. Written from
// Cloudflare's documentation of its GraphQL API, and not tried from here (see the head of this
// file).
export const VISITS_QUERY = "query Visits($account: string!, $site: string!, $from: Time!, $to: Time!) { " +
  "viewer { accounts(filter: { accountTag: $account }) { rumPageloadEventsAdaptiveGroups(limit: 1, " +
  "filter: { AND: [" + READERS + "{ datetime_geq: $from }, { datetime_lt: $to }] }) " +
  "{ count sum { visits } } } } }";

// The same day by the host a visit came from, and by the page viewed: two lists of totals in
// one request. Not in Cloudflare's own documentation: the two dimensions' names are from
// published queries of the same dataset, so it is asked apart from VISITS_QUERY, whose counts
// stand whatever becomes of this one.
const READS_OF = "filter: { AND: [" + READERS + "{ datetime_geq: $from }, { datetime_lt: $to }] }) " +
  "{ count sum { visits } dimensions ";
export const READS_QUERY = "query Reads($account: string!, $site: string!, $from: Time!, $to: Time!) { " +
  "viewer { accounts(filter: { accountTag: $account }) { " +
  "sources: rumPageloadEventsAdaptiveGroups(limit: 200, orderBy: [sum_visits_DESC], " + READS_OF + "{ refererHost } } " +
  "pages: rumPageloadEventsAdaptiveGroups(limit: 1000, orderBy: [count_DESC], " + READS_OF + "{ requestPath } } } } }";
// The site's public sections, by the first part of an address; "" is the home page.
export const PUBLIC = ["", "about", "bill", "bills", "calendar", "changes", "committee", "committees", "data", "directory",
  "elections", "es", "guides", "laws", "learn", "legislator", "legislators", "live", "officials", "request", "resources",
  "search", "session", "sponsors", "town", "votes"];
const HOST = /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/;

const iso = d => d.toISOString();
const parse = s => { try { return JSON.parse(s); } catch { return null; } };
// A moment as an ISO string in UTC, or null where it is not one.
const moment = x => {
  if (typeof x !== "string" || !/^\d{4}-\d\d-\d\dT/.test(x)) return null;
  const t = Date.parse(x);
  return Number.isNaN(t) ? null : iso(new Date(t));
};
// A word of a service's own vocabulary (a state, an event, a branch), or "other".
const word = (x, most = 40) => (typeof x === "string" && x.length <= most && /^[A-Za-z0-9_./-]+$/.test(x) ? x : "other");
// A name to show, one line, `most` characters at most.
const line1 = (x, most) => String(x ?? "").replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029]+/g, " ").trim().slice(0, most);
const count = x => {
  const n = typeof x === "string" && /^\d+$/.test(x) ? Number(x) : x;
  return typeof n === "number" && Number.isFinite(n) && n >= 0 ? Math.round(n) : null;
};

// ---- asking ---------------------------------------------------------------------------------

// One request: its status (0 where no answer came in time), how long it took to its last byte
// read, and its body as text, read to BODY_MOST (`whole` false, and no text, past it). A
// redirect is not followed: its 3xx is the answer, and the secret a header carries stays with
// the host it was sent to.
export async function ask(net, url, { method = "GET", headers = {}, body } = {}) {
  const t0 = net.tick();
  try {
    const r = await net.fetchImpl(url, { method, body, redirect: "manual",
      headers: { "User-Agent": AGENT, ...headers }, signal: AbortSignal.timeout(net.timeoutMs) });
    const { text, whole } = await readBody(r);
    return { status: Number(r.status) || 0, ms: Math.max(0, Math.round(net.tick() - t0)), text, whole };
  } catch {
    return { status: 0, ms: null, text: "", whole: false };
  }
}

async function readBody(r) {
  if (!r.body || typeof r.body.getReader !== "function") return { text: "", whole: true };
  const reader = r.body.getReader(), parts = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > BODY_MOST) {
      try { await reader.cancel(); } catch { /* cut short either way */ }
      return { text: "", whole: false };
    }
    parts.push(value);
  }
  const all = new Uint8Array(size);
  let at = 0;
  for (const p of parts) { all.set(p, at); at += p.byteLength; }
  return { text: new TextDecoder().decode(all), whole: true };
}

// An answer read as JSON: { d } where it came 200, whole and as a JSON object or list; else
// { failed }, a code: http-<status> (http-0: no answer in time), or unreadable.
const answerOf = r => {
  if (r.status !== 200) return { failed: `http-${r.status}` };
  const d = r.whole ? parse(r.text) : null;
  return d && typeof d === "object" ? { d } : { failed: "unreadable" };
};

// ---- every run: the look --------------------------------------------------------------------

// The build a /build.json names: when it finished, as written there, and its commit where the
// night stamped one (40 hex; a build published from the laptop names none). null where it is
// not JSON or names no moment it finished.
export function buildNamed(text) {
  const d = parse(text);
  if (!d || typeof d !== "object" || Array.isArray(d)) return null;
  const built = typeof d.finished === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)?$/.test(d.finished)
    ? d.finished : null;
  if (!built) return null;
  return { built, commit: typeof d.commit === "string" && /^[0-9a-f]{40}$/.test(d.commit) ? d.commit : null };
}

// The look: one row, keyed to the run's minute (a second run in the same minute writes
// nothing). `since` is when the build it names was first seen published: carried on from the
// last look that named a build where that build is this one, this look's minute where it is
// another, and none where no look named one before (published before the watch began).
export async function probe(db, at, net) {
  const home = await ask(net, `${SITE}/`);
  const build = await ask(net, `${SITE}/build.json`, { headers: { "Cache-Control": "no-cache", Accept: "application/json" } });
  const named = build.status === 200 && build.whole ? buildNamed(build.text) : null;
  let since = null;
  if (named) {
    const last = await db.prepare("SELECT commit_sha, built, since FROM watch_probes WHERE built IS NOT NULL AND at < ?1 " +
      "ORDER BY at DESC LIMIT 1").bind(at).first();
    since = !last ? null : last.built === named.built && (last.commit_sha || null) === named.commit ? last.since : at;
  }
  await db.prepare("INSERT INTO watch_probes (at, home_status, home_ms, build_status, build_ms, commit_sha, built, since) " +
    "VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8) ON CONFLICT(at) DO NOTHING")
    .bind(at, home.status, home.ms, build.status, build.ms, named ? named.commit : null, named ? named.built : null, since)
    .run();
  return { home: home.status, build: build.status, named: !!named };
}

// ---- every hour: the health checks and the nights -------------------------------------------

// Words a read-only key's answer never carries: a key whose answer has them can change checks.
const READ_WRITE = ["ping_url", "update_url", "pause_url", "resume_url", "uuid"];
const HC_STATES = ["new", "up", "grace", "down", "paused", "started"];

// The flips an answer lists ({timestamp, up}, newest or oldest first), as rows; null where
// the answer is not a list of them.
export function flipsOf(d) {
  const list = Array.isArray(d) ? d : d && Array.isArray(d.flips) ? d.flips : null;
  if (!list) return null;
  return list.map(f => ({ at: moment(f && f.timestamp), up: f && (f.up === 1 || f.up === true) ? 1 : 0 }))
    .filter(f => f.at);
}

export async function readChecks(env, db, now, net) {
  const key = String(env.HC_READ_KEY || "").trim();
  if (!key) return { ok: false, said: "no-key" };
  const headers = { "X-Api-Key": key };
  const { d, failed } = answerOf(await ask(net, `${HC_API}/checks/`, { headers }));
  if (failed) return { ok: false, said: failed };
  if (!Array.isArray(d.checks)) return { ok: false, said: "unreadable" };
  if (d.checks.some(c => c && typeof c === "object" && READ_WRITE.some(k => k in c)))
    return { ok: false, said: "key-not-read-only" };
  const checks = d.checks.filter(c => c && typeof c.unique_key === "string" && /^[A-Za-z0-9_-]{8,64}$/.test(c.unique_key))
    .slice(0, CHECKS_MOST);
  const at = iso(now);
  await db.batch([
    ...checks.map(c => db.prepare("INSERT INTO watch_checks (key, label, status, last_ping, read_at) " +
      "VALUES (?1, ?2, ?3, ?4, ?5) ON CONFLICT(key) DO UPDATE SET label = excluded.label, status = excluded.status, " +
      "last_ping = excluded.last_ping, read_at = excluded.read_at")
      .bind(c.unique_key, line1(c.name || c.slug, 100) || "A check", HC_STATES.includes(c.status) ? c.status : "other",
            moment(c.last_ping), at)),
    db.prepare("DELETE FROM watch_checks WHERE key NOT IN (SELECT value FROM json_each(?1))")
      .bind(JSON.stringify(checks.map(c => c.unique_key))),
  ]);
  // Each check's flips since the last one kept, or the last 90 days for a check new here.
  const kept = (await db.prepare("SELECT check_key, MAX(at) AS at FROM watch_flips GROUP BY check_key").all()).results || [];
  const last = Object.fromEntries(kept.map(r => [r.check_key, r.at]));
  const rows = [];
  let unread = 0;
  for (const c of checks) {
    const from = last[c.unique_key] ? Date.parse(last[c.unique_key]) : now.getTime() - KEEP_DAYS * DAY_MS;
    const f = await ask(net, `${HC_API}/checks/${c.unique_key}/flips/?start=${Math.floor(from / 1000)}`, { headers });
    const flips = f.status === 200 && f.whole ? flipsOf(parse(f.text)) : null;
    if (!flips) { unread++; continue; }
    for (const x of flips)
      rows.push(db.prepare("INSERT OR IGNORE INTO watch_flips (check_key, at, up) VALUES (?1, ?2, ?3)")
        .bind(c.unique_key, x.at, x.up));
  }
  if (rows.length) await db.batch(rows);
  return unread ? { ok: false, said: `flips-unread ${unread}` } : { ok: true, said: `ok ${checks.length}` };
}

export async function readNights(env, db, now, net) {
  const token = String(env.GITHUB_TOKEN || "").trim();
  if (!token) return { ok: false, said: "no-token" };
  const { d, failed } = answerOf(await ask(net,
    `${GITHUB}/repos/${REPO}/actions/workflows/${WORKFLOW}/runs?per_page=${RUNS_ASKED}`, {
      headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" } }));
  if (failed) return { ok: false, said: failed };
  if (!Array.isArray(d.workflow_runs)) return { ok: false, said: "unreadable" };
  const runs = d.workflow_runs.filter(r => r && Number.isSafeInteger(r.id) && r.id > 0 && moment(r.run_started_at || r.created_at));
  if (runs.length) await db.batch(runs.map(r => {
    const started = moment(r.run_started_at || r.created_at);
    return db.prepare("INSERT INTO watch_nights (run_id, title, event, branch, status, conclusion, started_at, updated_at) " +
      "VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8) ON CONFLICT(run_id) DO UPDATE SET title = excluded.title, " +
      "status = excluded.status, conclusion = excluded.conclusion, updated_at = excluded.updated_at")
      .bind(r.id, line1(r.display_title || r.name, 160) || "nightly", word(r.event), word(r.head_branch, 100), word(r.status),
            r.conclusion ? word(r.conclusion) : null, started, moment(r.updated_at) || started);
  }));
  return { ok: true, said: `ok ${runs.length}` };
}

// ---- every day: visits, followers, and what is past its keeping -----------------------------

// The moment a New Hampshire day begins, in UTC.
export function dayStarts(day) {
  const base = Date.UTC(+day.slice(0, 4), +day.slice(5, 7) - 1, +day.slice(8, 10));
  for (let h = -14; h <= 14; h++) {
    const t = new Date(base + h * 3600000), c = nhClock(t);
    if (c.date === day && c.hour === 0 && c.minute === 0) return iso(t);
  }
  throw new Error("no midnight");
}

// One day, asked of Cloudflare Web Analytics with `query`: {day, account}, the account's part
// of its answer, or {said}, the code of why there is none.
async function analytics(env, net, query, day) {
  const token = String(env.CF_API_TOKEN || "").trim(), account = String(env.CF_ACCOUNT_ID || "").trim();
  const site = String(env.CF_SITE_TAG || "").trim();
  if (!token || !account || !site) return { said: "no-token" };
  if (!/^[A-Za-z0-9_-]{6,64}$/.test(account) || !/^[A-Za-z0-9_-]{6,64}$/.test(site)) return { said: "bad-id" };
  const { d, failed } = answerOf(await ask(net, CF_GRAPHQL, { method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ query,
                           variables: { account, site, from: dayStarts(day), to: dayStarts(addDays(day, 1)) } }) }));
  if (failed) return { said: failed };
  if (Array.isArray(d.errors) && d.errors.length) return { said: "query-refused" };
  const accounts = d.data && d.data.viewer && d.data.viewer.accounts;
  return Array.isArray(accounts) && accounts[0] ? { day, account: accounts[0] } : { said: "unreadable" };
}

// Yesterday, and after it the days of the last BACK_DAYS the watch was running and holds no count
// for (`missing`, a query of them), BACK_MOST at most a morning: a morning that failed is made
// good by the next, and so is a day whose count was found wrong and cleared. `keep` keeps one
// day's answer and says its code, or null where it cannot be read. What yesterday came to is what
// the read says; an older day that cannot be had stops the older days alone.
export const BACK_DAYS = 30, BACK_MOST = 8;
async function eachDay(env, db, now, net, query, missing, keep) {
  const yesterday = addDays(nhClock(now).date, -1);
  const a = await analytics(env, net, query, yesterday);
  const said = a.said ? null : await keep(yesterday, a.account);
  if (!said) return { ok: false, said: a.said || "unreadable" };
  const back = (await db.prepare(missing).bind(addDays(yesterday, -BACK_DAYS), yesterday, BACK_MOST).all()).results || [];
  let had = 0;
  for (const { day } of back) {
    const b = await analytics(env, net, query, day);
    if (b.said || !await keep(day, b.account)) break;
    had++;
  }
  return { ok: true, said: back.length ? `${said} back ${had} of ${back.length}` : said };
}

export async function readVisits(env, db, now, net) {
  const missing = "SELECT day FROM watch_days WHERE day >= ?1 AND day < ?2 AND visits IS NULL ORDER BY day DESC LIMIT ?3";
  return eachDay(env, db, now, net, VISITS_QUERY, missing, async (day, account) => {
    const groups = account.rumPageloadEventsAdaptiveGroups;
    if (!Array.isArray(groups)) return null;
    // A day nobody visited has no group: its counts are nought.
    const g = groups[0] || { count: 0, sum: { visits: 0 } };
    const views = count(g.count), visits = count(g.sum && g.sum.visits);
    if (views === null || visits === null) return null;
    await db.prepare("INSERT INTO watch_days (day, visits, views, read_at) VALUES (?1, ?2, ?3, ?4) ON CONFLICT(day) DO UPDATE " +
      "SET visits = excluded.visits, views = excluded.views, read_at = excluded.read_at").bind(day, visits, views, iso(now)).run();
    return "ok";
  });
}

// The name a source is kept under: "direct" where the browser named none, its host without
// "www.", null for this site itself, whose own links are no source, and "other" for the rest.
export function sourceOf(host) {
  const h = String(host ?? "").trim().toLowerCase().replace(/^www\./, "");
  if (!h) return "direct";
  if (h === "graniterecord.org" || h.endsWith(".graniterecord.org") || h === "graniterecord.pages.dev"
      || h.endsWith(".graniterecord.pages.dev")) return null;
  return h.length <= 100 && HOST.test(h) ? h : "other";
}

// The name a page is kept under: its address in lower case, without ".html" or a last slash,
// where it is in a public section of the site (PUBLIC) and shaped as the site writes one;
// "other" for anything else, a private link's address among them, which is not kept.
export function pageOf(path) {
  const p = String(path ?? "").toLowerCase().replace(/\/index(\.html)?$/, "/").replace(/\.html$/, "").replace(/\/+$/, "") || "/";
  if (p === "/") return p;
  return /^(\/[a-z0-9][a-z0-9._-]{0,79}){1,4}$/.test(p) && PUBLIC.includes(p.split("/")[1]) ? p : "other";
}

// One list's rows, added up under the names kept: [kind, name, visits, views], or null where a
// count could not be read.
function totals(kind, groups, dimension, nameOf) {
  const by = new Map();
  for (const g of groups) {
    const views = count(g && g.count), visits = count(g && g.sum && g.sum.visits);
    if (views === null || visits === null || !g.dimensions) return null;
    const name = nameOf(g.dimensions[dimension]);
    if (name === null) continue;
    const t = by.get(name) || [0, 0];
    by.set(name, [t[0] + visits, t[1] + views]);
  }
  return [...by].map(([name, [visits, views]]) => [kind, name, visits, views]);
}

export async function readReads(env, db, now, net) {
  const missing = "SELECT day FROM watch_days d WHERE day >= ?1 AND day < ?2 AND NOT EXISTS " +
    "(SELECT 1 FROM watch_reads r WHERE r.day = d.day) ORDER BY day DESC LIMIT ?3";
  return eachDay(env, db, now, net, READS_QUERY, missing, async (day, account) => {
    if (!Array.isArray(account.sources) || !Array.isArray(account.pages)) return null;
    const sources = totals("source", account.sources, "refererHost", sourceOf);
    const pages = totals("page", account.pages, "requestPath", pageOf);
    if (!sources || !pages) return null;
    // A source nobody came from that day (a page view that began no visit) is no row.
    const rows = [...sources.filter(r => r[2] > 0), ...pages];
    await db.batch([
      db.prepare("DELETE FROM watch_reads WHERE day = ?1").bind(day),
      db.prepare("INSERT INTO watch_reads (day, kind, item, visits, views) SELECT ?1, json_extract(value, '$[0]'), " +
        "json_extract(value, '$[1]'), json_extract(value, '$[2]'), json_extract(value, '$[3]') FROM json_each(?2)")
        .bind(day, JSON.stringify(rows)),
      // On a busy day Cloudflare answers the day's one total from a sample, which gave 0 visits
      // for 21 and 22 December 2026 beside 374 and 345 by source. The larger of the two stands.
      db.prepare("UPDATE watch_days SET visits = ?2 WHERE day = ?1 AND visits < ?2")
        .bind(day, sources.reduce((n, r) => n + r[2], 0)),
    ]);
    return `ok ${rows.length}`;
  });
}

export async function readFollowers(env, db, now, net) {
  const r = await ask(net, `${SITE}/api/follow/count`);
  const n = r.status === 200 && r.whole && /^\d{1,9}\s*$/.test(r.text) ? Number(r.text.trim()) : null;
  if (n === null) return { ok: false, said: r.status === 200 ? "unreadable" : `http-${r.status}` };
  await db.prepare("INSERT INTO watch_days (day, followers, read_at) VALUES (?1, ?2, ?3) ON CONFLICT(day) DO UPDATE " +
    "SET followers = excluded.followers, read_at = excluded.read_at").bind(nhClock(now).date, n, iso(now)).run();
  return { ok: true, said: "ok" };
}

export async function prune(db, now) {
  const cut = iso(new Date(now.getTime() - KEEP_DAYS * DAY_MS));
  const done = await db.batch([
    db.prepare("DELETE FROM watch_probes WHERE at < ?1").bind(cut),
    db.prepare("DELETE FROM watch_flips WHERE at < ?1").bind(cut),
    db.prepare("DELETE FROM watch_nights WHERE started_at < ?1").bind(cut),
    db.prepare("DELETE FROM watch_days WHERE day < ?1").bind(addDays(nhClock(now).date, -DAYS_KEPT)),
    db.prepare("DELETE FROM watch_reads WHERE day < ?1").bind(addDays(nhClock(now).date, -DAYS_KEPT)),
  ]);
  return { ok: true, said: `ok ${done.reduce((n, r) => n + (Number(r && r.meta && r.meta.changes) || 0), 0)}` };
}

// ---- the reads' timetable -------------------------------------------------------------------

// Whether a read is due: never asked, or asked more than 55 minutes ago -- and, for a daily
// read, not yet worked today by New Hampshire's date.
export function due(t, now, daily = false) {
  if (!t) return true;
  if (now.getTime() - Date.parse(t.at) < HOURLY_MS) return false;
  return !daily || !t.ok_at || nhClock(new Date(t.ok_at)).date !== nhClock(now).date;
}

const CODE = /^[a-z0-9][a-z0-9 .-]{0,59}$/;

async function record(db, task, now, ok, said) {
  const at = iso(now);
  await db.prepare("INSERT INTO watch_tasks (task, at, ok, said, ok_at) VALUES (?1, ?2, ?3, ?4, ?5) " +
    "ON CONFLICT(task) DO UPDATE SET at = excluded.at, ok = excluded.ok, said = excluded.said, " +
    "ok_at = COALESCE(excluded.ok_at, watch_tasks.ok_at)")
    .bind(task, at, ok ? 1 : 0, CODE.test(said) ? said : "other", ok ? at : null).run();
}

// ---- the run --------------------------------------------------------------------------------

// HEALTHCHECK_URL, where it is an https address on Healthchecks' own hosts with nothing after
// its path; null for anything else, which is not asked.
export function pingAddress(v) {
  let u;
  try { u = new URL(String(v || "").trim()); } catch { return null; }
  if (u.protocol !== "https:" || !["hc-ping.com", "healthchecks.io"].includes(u.hostname) || u.port || u.username
      || u.password || u.search || u.hash || u.pathname.length < 2) return null;
  return `${u.origin}${u.pathname.replace(/\/+$/, "")}`;
}

export async function ping(env, net, out) {
  if (!env.HEALTHCHECK_URL) { out.codes.push("ping-none"); return false; }
  const url = pingAddress(env.HEALTHCHECK_URL);
  if (!url) { out.codes.push("ping-refused"); return false; }
  const r = await ask(net, out.fail ? `${url}/fail` : url, { method: "POST", body: out.codes.join("\n") });
  if (!r.status) out.codes.push("ping-unreachable");
  return r.status >= 200 && r.status < 300;
}

// The run's one log line: its codes, printable and short.
export function line(out) {
  return `watch ${out.codes.join(" | ")}`.replace(/[^\x20-\x7e]/g, "?").slice(0, 400);
}

export async function run(env, { now = new Date(), fetchImpl = fetch, tick = Date.now, timeoutMs = TIMEOUT_MS } = {}) {
  const out = { codes: [], fail: false };
  // fetch is called as a function, never as `net.fetchImpl(...)`: Cloudflare's fetch refuses a
  // `this` that is not its own ("Illegal invocation"), and every request then failed as no answer
  // (the first deploy, 6 December 2026: home 0, every read http-0, the ping unreachable). Node's
  // fetch does not mind, which is how the tests missed it until they asked the same of theirs.
  const net = { fetchImpl: (url, init) => fetchImpl(url, init), tick: () => tick(), timeoutMs };
  const db = env.BENCH_DB;
  if (!db) {
    out.codes.push("no-database");
    out.fail = true;
    await ping(env, net, out);
    return out;
  }
  const at = iso(new Date(Math.floor(now.getTime() / 60000) * 60000));
  try {
    const p = await probe(db, at, net);
    out.codes.push(`home ${p.home}`, `build ${p.build}${p.named ? "" : " unnamed"}`);
  } catch (e) {
    out.codes.push(`look-unrecorded ${errName(e).toLowerCase()}`);
    out.fail = true;
  }
  let tasks = null;
  try {
    tasks = Object.fromEntries(((await db.prepare("SELECT task, at, ok, ok_at FROM watch_tasks").all()).results || [])
      .map(r => [r.task, r]));
  } catch (e) {
    out.codes.push(`tasks-unread ${errName(e).toLowerCase()}`);
  }
  if (tasks) {
    const morning = nhClock(now).hour >= MORNING;
    for (const [task, go, read] of [
      ["checks", due(tasks.checks, now), () => readChecks(env, db, now, net)],
      ["nights", due(tasks.nights, now), () => readNights(env, db, now, net)],
      ["visits", morning && due(tasks.visits, now, true), () => readVisits(env, db, now, net)],
      ["reads", morning && due(tasks.reads, now, true), () => readReads(env, db, now, net)],
      ["followers", due(tasks.followers, now, true), () => readFollowers(env, db, now, net)],
      ["prune", due(tasks.prune, now, true), () => prune(db, now)],
    ]) {
      if (!go) continue;
      let r;
      try { r = await read(); } catch (e) { r = { ok: false, said: `error ${errName(e).toLowerCase()}` }; }
      out.codes.push(`${task} ${r.said}`);
      try { await record(db, task, now, r.ok, r.said); } catch { out.codes.push(`${task} unrecorded`); }
    }
  }
  await ping(env, net, out);
  return out;
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(run(env, { now: new Date(event.scheduledTime || Date.now()) })
      .then(out => console.log(line(out)), e => console.log(`watch error ${errName(e)}`)));
  },
  // No address answers anything: the Worker is a cron, and workers_dev is off.
  async fetch() { return new Response("Not found", { status: 404 }); },
};
