// GRANITE_VERSION: 2026-12-05.9
// Her admin dashboard, on the page (workers/bench/page.js; the owner, 5 December 2026): the
// page's own script run in a context of its own, on a stub of its elements and of fetch, as
// input_page.test.js runs it. Her link lands on Home, with six tabs and a menu of four; a
// contributor's opens the bench alone and asks nothing of the dashboard. Home says "Not measured
// yet" where nothing measures, and never a number in its place; Claude's last read comes from
// the receipts; every time is the state's clock's. Your input carries the Message Claude box,
// each answer's and message's trail, Claude's reply, and the filters. Updates, Roadmap, Site
// and Activity are drawn from the records, a link the page's rule refuses never drawn as a
// link, and every word either of us writes drawn as text. Every token and link is made up.
// Her device's sign-in (the design's D6): a device not signed in is shown "Confirm this device"
// and nothing of hers; a one-time link's page sends nothing before its button is pressed; the
// menu's Devices lists her devices, and signing this one out draws the sign-in at once. Her
// passkeys and codes (6 December 2026): a device with no link asks the bench with none, and her
// device signed in lands on Home; any other is shown her two ways in; a passkey's prompt and a
// code sign it in, and what refuses is said in one line; Devices makes a code and lists, adds and
// removes her passkeys. A browser's passkeys are stood in for (passkeys() below).

import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import { SCRIPT, benchPage } from "../../workers/bench/page.js";

const TOKEN = "D".repeat(40) + "ddd";
const OWNER = { role: "owner", state: "active", queue: "mix", queues: [{ queue: "topic", label: "Topics" }], items: [],
                progress: null, far: [], asks: 2 };
const SAM = { role: "contributor", state: "active", queue: "mix", queues: [{ queue: "topic", label: "Topics" }],
              items: [], progress: null, far: [] };
const BAD = "<img src=x onerror=alert(1)>";

// 04:10 on 5 December in UTC is 11:10 pm on Friday 4 December by the state's clock.
const READ = "2026-12-05T04:10:00.000Z";
const NOW = "2026-12-05T06:10:00.000Z";
const home = (o = {}) => ({ waiting: 2, now: NOW, night: "2026-12-05T08:17:00.000Z",
  top: [{ key: "nav-rows", title: "Navigation in two rows", section: "In the update" },
        { key: "map-dots", title: "Map dots", section: "In the update" }],
  claude: { read_at: READ, checked_at: "2026-12-05T05:58:00.000Z", key: "active", progress: 1, done: 3, done_week: 2 },
  followers: { count: 41, week: 3 },
  issues: [{ key: "map-faint", title: "The map's dots are faint", status: "watching", began_at: "2026-12-01T15:00:00.000Z" }],
  release: { key: "org-day", title: "Organization Day", live_at: "2026-12-04T17:21:00.000Z" },
  waiting_release: { key: "next-batch", title: "The next batch", preview: "https://dry-run.graniterecord.pages.dev/" }, ...o });
const UPDATES = { releases: [
  { key: "next-batch", state: "waiting", live_at: null, title: "The next batch", readers: ["A town page shows its races."],
    pages: [{ label: "A town", url: "https://dry-run.graniterecord.pages.dev/town/x" },
            { label: "Not a link", url: "javascript:alert(1)" }],
    behind: [], preview: "https://dry-run.graniterecord.pages.dev/", note: "" },
  { key: "org-day", state: "live", live_at: "2026-12-04T17:21:00.000Z", title: "Organization Day",
    readers: ["Each committee page says who sits on it."], pages: [], behind: ["Members.txt read anew."],
    preview: "", note: "A short note." }] };
const ROADMAP = { items: [
  { key: "votes-hub", lane: "now", ord: 1, title: "A votes hub", status: "waiting", aim: "2027-01", was_aim: "2026-12",
    slip_why: "Waits on the new roster.", waits_on: ["nav-rows", "old-one"], note: "" },
  { key: "live-one", lane: "now", ord: 2, title: "Something live", status: "live", aim: "", was_aim: "", slip_why: "",
    waits_on: [], note: "" },
  { key: "map-idea", lane: "parked", ord: 1, title: "A map of seats", status: "designing", aim: "", was_aim: "",
    slip_why: "", waits_on: [], note: "One day." }],
  asks: { "nav-rows": { title: "Navigation in two rows", open: true, answered: false },
          "old-one": { title: "An old one", open: false, answered: false } } };
const VISITORS = { followers: { count: 41, week: 3 }, watch: null };
const SITE = { issues: [
  { key: "map-faint", status: "watching", began_at: "2026-12-01T15:00:00.000Z", ended_at: null, title: "Faint dots",
    saw: "Dots too faint.", why: "", back: "A darker dot.", check_added: "", checks: [] },
  { key: "night-late", status: "fixed", began_at: "2026-10-22T08:00:00.000Z", ended_at: "2026-10-23T09:00:00.000Z",
    title: "The nightly started late", saw: "Bills a day behind.", why: "GitHub ran late.", back: "Our own timer.",
    check_added: "The night says when it began.", checks: ["graniterecord nightly"] }] };
// Readers' reports as admin.js reportsView gives them, one with an address no page of ours has.
const REPORTS = { n: { first: "2026-09-13", total: 5, d7: 3, d30: 4 },
  by: { since: "2026-12", fields: [{ k: "vote", now: 2, last: 1, total: 1204 }, { k: "other", now: 1, last: 0, total: 1 }],
        kinds: [{ k: "bill", now: 3, last: 1, total: 1205 }] }, rows: [
  { id: 5, at: READ, record: "bill:2026/HB100", kind: "bill", url: "/bill/2026/hb100", tab: "Votes", field: "vote",
    note: "The count is wrong.\nSee https://evil.example/x", hidden: true },
  { id: 4, at: READ, record: "member:736", kind: "member", url: "javascript:alert(1)", tab: "", field: "vote", note: "Wrong.",
    hidden: false },
  { id: 3, at: READ, record: "town:concord-ward-4", kind: "town", url: "/town/concord-ward-4", tab: "", field: "other",
    note: "Hello.", hidden: false }] };
const ACTIVITY = [
  { id: 9, at: NOW, actor: "manager", what: "read", ref: "", n: 2, label: "" },
  { id: 8, at: READ, actor: "owner", what: "answer", ref: "nav-rows", n: 0, label: "Navigation in two rows" },
  { id: 7, at: READ, actor: "owner", what: "link.pause", ref: "sam234", n: 0, label: "Sam" },
  { id: 6, at: READ, actor: "manager", what: "reply", ref: "message:1", n: 0, label: "" }];
const trail = o => ({ read_at: null, pulled: false, status: null, status_at: null, reply: "", reply_at: null, ...o });
const card = (title, section = "In the update") => ({ section, title, what: "What it is.", where: [],
  question: "Does it read right?", answers: { yes: "Looks right", no: "Needs changes" }, recommended: null, added: "2026-12-01" });
const ASKS = [
  { key: "nav-rows", card: card("Navigation in two rows"), answer: null },
  { key: "map-dots", card: card("Map dots"),
    answer: { answer: "no", note: "Too faint.", at: "2026-12-04T20:00:00.000Z", id: 4,
              trail: trail({ read_at: READ, pulled: true, status: "progress", reply: "Planned: <b>one</b> darker dot." }) } },
  { key: "town-rows", card: card("Town pages in the row"),
    answer: { answer: "yes", note: "", at: "2026-12-03T20:00:00.000Z", id: 3,
              trail: trail({ read_at: READ, pulled: true, status: "done", reply: "Done in the batch." }) } },
  { key: "old-one", card: card("An answer pulled before the receipts"),
    answer: { answer: "yes", note: "", at: "2026-11-25T20:00:00.000Z", id: 1, trail: trail({ pulled: true }) } },
  { key: "new-one", card: card("Not read yet"),
    answer: { answer: "no", note: "", at: "2026-12-05T06:00:00.000Z", id: 5, trail: trail() } }];
const MESSAGES = [
  { id: 2, note: "Second message.", at: "2026-12-05T05:00:00.000Z", trail: trail() },
  { id: 1, note: "First message.\nTwo lines.", at: "2026-12-04T22:00:00.000Z",
    trail: trail({ read_at: READ, pulled: false, reply: "Read; the map is next.", reply_at: READ }) }];
const DEVICES = [
  { id: "dev234", label: "Firefox on Windows", signed_in_at: READ, last_at: NOW, expires_at: "2027-01-04T04:10:00.000Z",
    this: true },
  { id: "saf567", label: "Safari on iPhone", signed_in_at: "2026-12-01T15:00:00.000Z", last_at: READ,
    expires_at: "2026-12-31T15:00:00.000Z" }];
// WHAT THE WATCH MEASURED (workers/bench/admin.js watchView): a day uncounted on 20 November, then
// seven days at 90 visits and seven at 96, to 4 December; followers on two days.
const isoAdd = (d, n) => new Date(Date.parse(d + "T00:00:00Z") + n * 86400000).toISOString().slice(0, 10);
const DAYS = [{ day: "2026-11-19", visits: 50, views: 120, followers: null },
              { day: "2026-11-20", visits: null, views: null, followers: null },
              ...Array.from({ length: 14 }, (_, i) => ({ day: isoAdd("2026-11-21", i), visits: i < 7 ? 90 : 96, views: 300,
                                                          followers: i === 0 ? 35 : null })),
              { day: "2026-12-05", visits: null, views: null, followers: 41 }];
const NIGHT = { run_id: 900, title: "nightly", event: "workflow_dispatch", branch: "main", status: "completed",
                conclusion: "success", started_at: "2026-12-04T08:17:03.000Z", updated_at: "2026-12-04T09:02:00.000Z" };
const WATCH = {
  look: { at: "2026-12-05T06:05:00.000Z", home_status: 200, home_ms: 412, build_status: 200, build_ms: 95 },
  published: { commit: "abcdef1" + "0".repeat(33), built: "2026-12-05T03:40:00", since: "2026-12-05T03:45:00.000Z" },
  nights: { main: NIGHT }, visits: { avg: 96, views: 300, days: 7, through: "2026-12-04", before: 90 }, days: DAYS,
  follow30: { now: 41, then: 35, since: "2026-11-21" } };
const WATCH_VISITORS = { visits: WATCH.visits, days: DAYS, follow30: WATCH.follow30,
  reads: { through: "2026-12-04", days: 12, sources: [{ name: "Google", n7: 1240, n30: 2100 }, { name: "exa<b>mple", n7: 3, n30: 3 }],
           pages: [{ name: "/", n7: 900, n30: 1500 }, { name: "/calendar", n7: 40, n30: 66 }],
           bills: [{ name: "HB 118 (2027)", path: "/bill/2027/hb118", n7: 12, n30: 12 }] } };
const WATCH_SITE = { ...WATCH, from: "2026-09-06T06:10:00.000Z", to: NOW,
  uptime: { d30: { looks: 8640, up: 8637 }, d90: { looks: 25920, up: 25900 }, first: "2026-09-01T00:00:00.000Z",
            down: { at: "2026-12-04T03:05:00.000Z", status: 0 } },
  checks: [
    { key: "k1", label: "follow sender <b>", status: "down", last_ping: "2026-12-05T05:10:00.000Z",
      read_at: "2026-12-05T05:40:00.000Z", down: [["2026-12-05T05:30:00.000Z", null]] },
    { key: "k2", label: "graniterecord nightly", status: "up", last_ping: "2026-12-04T09:02:00.000Z",
      read_at: "2026-12-05T05:40:00.000Z", down: [["2026-11-01T09:00:00.000Z", "2026-11-01T15:30:00.000Z"],
                                                  ["2026-11-20T09:00:00.000Z", "2026-11-20T09:20:00.000Z"]] },
    { key: "k3", label: "calendar", status: "grace", last_ping: null, read_at: "2026-12-05T05:40:00.000Z", down: [] }],
  nights: { main: NIGHT, d30: { cancelled: 1, failure: 2, success: 28 }, last: [
    { run_id: 901, title: "nightly <i>", event: "workflow_dispatch", branch: "dev", status: "waiting", conclusion: null,
      started_at: "2026-12-05T05:00:00.000Z", updated_at: "2026-12-05T05:30:00.000Z" }, NIGHT,
    { ...NIGHT, run_id: 800, conclusion: "failure", started_at: "2026-12-03T08:17:00.000Z", updated_at: "2026-12-03T10:20:00.000Z" }] },
  tasks: { checks: { at: "2026-12-05T05:40:00.000Z", ok: true, said: "ok 3", ok_at: "2026-12-05T05:40:00.000Z" },
           nights: { at: "2026-12-05T05:40:00.000Z", ok: false, said: "http-401", ok_at: "2026-12-04T05:40:00.000Z" },
           visits: { at: "2026-12-05T05:40:00.000Z", ok: false, said: "no-token", ok_at: null } } };

function run({ view = OWNER, data = {}, respond = null, confirmed = true, hash = "", stored = TOKEN, pk = null,
               clock = null } = {}) {
  const sent = [], els = {}, on = {}, asked = [], ticks = [];
  const el = id => (els[id] ||= { id, hidden: id === "forget", innerHTML: "", textContent: "", value: "", className: "",
    style: {}, dataset: {}, attrs: {}, focused: 0, classList: { add() {}, remove() {} },
    toggleAttribute(k, v) { if (v) this.attrs[k] = ""; else delete this.attrs[k]; },
    setAttribute(k, v) { this.attrs[k] = String(v); }, appendChild() {}, focus() { this.focused++; }, addEventListener() {} });
  el("forget");
  // In the markup before the script runs, hidden: the panes, the tabs, the menu and its button.
  for (const id of ["home", "input", "updates", "roadmap", "visitors", "site", "links", "devices", "activity", "tabs", "menu", "menubtn"])
    el(id).hidden = true;
  const store = stored ? { "gr.bench": stored } : {};
  const storage = m => ({ getItem: k => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); },
                          removeItem: k => { delete m[k]; } });
  const d = { home: home(), updates: UPDATES, roadmap: ROADMAP, visitors: VISITORS, site: SITE, asks: ASKS, messages: MESSAGES,
              activity: { rows: ACTIVITY, more: true, ready: true }, keys: [], devices: DEVICES, ...data };
  const answer = (path, body) => {
    if (respond) { const r = respond(path, body, d); if (r) return r; }
    if (path === "/api/bench/next") return { status: 200, data: view };
    if (path === "/api/bench/admin") {
      if (body.action === "activity" && body.before)
        return { status: 200, data: { rows: [{ id: 3, at: READ, actor: "owner", what: "message", ref: "1", n: 0, label: "" }],
                                      more: false, ready: true } };
      return d[body.action] ? { status: 200, data: d[body.action] } : { status: 400, data: { why: "no such action" } };
    }
    if (path === "/api/bench/asks" && body.action === "list")
      return { status: 200, data: { asks: d.asks, waiting: 1, messages: d.messages, claude: d.home.claude } };
    if (path === "/api/bench/asks" && body.action === "message") {
      d.messages = [{ id: 3, note: body.note, at: NOW, trail: trail() }, ...d.messages];
      return { status: 200, data: { sent: { id: 3 }, asks: d.asks, waiting: 1, messages: d.messages, claude: d.home.claude } };
    }
    if (path === "/api/bench/links") return { status: 200, data: { links: [], keys: d.keys } };
    if (path === "/api/bench/device" && body.action === "list") return { status: 200, data: { devices: d.devices } };
    return { status: 404, data: null };
  };
  const ctx = vm.createContext({
    location: { hash, pathname: "/bench", search: "", origin: "https://example.test", reload() {} },
    history: { state: null, replaceState() {}, pushState() {}, back() {} },
    localStorage: storage(store), sessionStorage: storage({}),
    document: { hidden: false, head: { appendChild() {} }, createElement: () => ({}), querySelectorAll: () => [],
                getElementById: id => el(id), addEventListener: (t, f) => { on[t] = f; } },
    window: { addEventListener() {}, scrollTo() {}, ...(pk ? { PublicKeyCredential: pk.PKC } : {}) },
    navigator: pk ? { credentials: pk.credentials } : {},
    confirm: q => { asked.push(q); return confirmed; },
    setInterval: (f, ms) => { ticks.push({ f, ms }); return ticks.length; }, setTimeout: () => 0, clearTimeout() {},
    btoa, atob, ...(clock ? { Date: clock.Date } : {}),
    fetch: (path, opts) => {
      const body = JSON.parse(opts.body);
      sent.push({ path, body });
      const r = answer(path, body);
      return Promise.resolve({ status: r.status, text: () => Promise.resolve(JSON.stringify(r.data)) });
    },
  });
  vm.runInContext(SCRIPT, ctx);
  const settle = async () => { for (let i = 0; i < 4; i++) await new Promise(r => setImmediate(r)); };
  const click = dataset => on.click({ target: { closest: () => ({ id: "", dataset }) } });
  const key = k => on.keydown({ key: k, target: { matches: () => false }, preventDefault() {} });
  const type = (id, text) => { el(id).value = text; on.input({ target: { id } }); };
  const look = () => on.visibilitychange();
  const enter = id => on.keydown({ key: "Enter", target: { id, matches: () => true }, preventDefault() {} });
  const tick = ms => ticks.filter(t => t.ms === ms).forEach(t => t.f());
  return { sent, els, settle, click, key, type, look, d, store, asked, enter, tick };
}

async function at(tab, opts) {
  const p = run(opts);
  await p.settle();
  if (tab !== "home") { p.click({ tab }); await p.settle(); }
  return p;
}

const calls = p => p.sent.map(s => [s.path, s.body.action || ""]);

test("her link lands on Home: six tabs in a bar or a rail, a menu of four; a contributor's opens the bench alone", async () => {
  const p = await at("home");
  assert.deepEqual(calls(p), [["/api/bench/next", ""], ["/api/bench/admin", "home"]]);
  assert.ok(p.sent.every(s => s.body.t === TOKEN), "the token in the body");
  assert.equal(p.els.home.hidden, false);
  for (const pane of ["judge", "input", "updates", "roadmap", "visitors", "site", "links", "devices", "activity"])
    assert.equal(p.els[pane].hidden, true, pane);
  assert.equal(p.els.answers.hidden, true, "no answers bar off the bench");
  assert.deepEqual([p.els.tabs.hidden, p.els.menubtn.hidden, p.els.menu.hidden], [false, false, true]);
  assert.equal(p.els.brandword.textContent, "Admin");
  assert.equal(p.els.main.className, "own");
  assert.equal(p.els.hometab.attrs["aria-current"], "page");
  assert.equal(p.els.inputtab.attrs["aria-label"], "Your input, 2 waiting");
  const html = await benchPage().text();
  const tabs = html.slice(html.indexOf('<nav class="tabs"'), html.indexOf("</nav>", html.indexOf('<nav class="tabs"')));
  assert.deepEqual([...tabs.matchAll(/data-tab="(\w+)"><span class="ic">[^]*?<\/span><span>([^<]+)<\/span>/g)].map(m => [m[1], m[2]]),
                   [["home", "Home"], ["input", "Your input"], ["updates", "Updates"], ["roadmap", "Roadmap"],
                    ["visitors", "Visitors"], ["site", "Site"]]);
  const menu = html.slice(html.indexOf('<nav class="menu"'), html.indexOf("</nav>", html.indexOf('<nav class="menu"')));
  assert.deepEqual([...menu.matchAll(/data-tab="(\w+)">([^<]+)</g)].map(m => [m[1], m[2]]),
                   [["judge", "Judging"], ["links", "Links"], ["devices", "Devices"], ["activity", "Activity"]]);
  assert.match(html, /<button type="button" class="menubtn" id="menubtn" data-do="menu" aria-expanded="false" aria-controls="menu" hidden>/);
  assert.match(html, /\.tabs\{position:fixed;left:0;right:0;bottom:0;/, "a bar along a phone's foot");
  assert.match(html, /@media \(min-width:900px\)\{\n\.tabs\{top:0;bottom:0;right:auto;width:212px;/, "a rail down a computer's left");
  assert.match(html, /@media \(min-width:900px\)\{\.grid\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)\}\}/, "Home a grid");
  // A contributor: the bench as it was. No tab, no menu, and nothing of the dashboard asked.
  const sam = run({ view: SAM });
  await sam.settle();
  assert.deepEqual(calls(sam), [["/api/bench/next", ""]]);
  assert.deepEqual([sam.els.judge.hidden, sam.els.tabs.hidden, sam.els.menubtn.hidden, sam.els.answers.hidden],
                   [false, true, true, false]);
  assert.equal(sam.els.brandword.textContent, "Bench");
  assert.equal(sam.els.main.className, "");
  assert.equal(sam.els.top.className, "top");
  for (const tab of ["home", "input", "updates", "roadmap", "visitors", "site", "links", "devices", "activity"]) sam.click({ tab });
  sam.click({ goask: "nav-rows" });
  sam.click({ do: "menu" });
  await sam.settle();
  assert.deepEqual(calls(sam), [["/api/bench/next", ""]], "a tab pressed on a contributor's page asks nothing");
  assert.deepEqual([sam.els.judge.hidden, sam.els.menu.hidden], [false, true], "and opens no menu");
});

test("Home: what nothing measures yet says so, never a number; Claude's last read from the receipts; Eastern time", async () => {
  const p = await at("home");
  const h = p.els.homebody.innerHTML;
  for (const what of ["Up or down", "Last published", "Bills last refreshed"])
    assert.match(h, new RegExp(`<dt>${what}</dt><dd><span class="none">Not measured yet</span></dd>`), what);
  assert.match(h, /<h2>Visits a day<\/h2><p class="none">Not measured yet<\/p>/);
  assert.match(h, /<dt>Next night starts<\/dt><dd>Sat 5 Dec, 3:17 am<\/dd>/, "08:17 UTC, by the state's clock");
  assert.match(h, /<dt>Last read your input<\/dt><dd>Fri 4 Dec, 11:10 pm \(2 hours ago\)<\/dd>/);
  assert.match(h, /<dt>Last looked for it<\/dt><dd>12 min ago<\/dd>/);
  assert.match(h, /<dt>Your items in progress<\/dt><dd>1<\/dd>/);
  assert.match(h, /<dt>Done<\/dt><dd>3 \(2 this week\)<\/dd>/);
  assert.match(h, /<p class="big">2<small>waiting<\/small><\/p>/);
  assert.match(h, /<li><button type="button" data-goask="nav-rows">Navigation in two rows<\/button><\/li>/);
  assert.match(h, /<dt>People following bills<\/dt><dd>41 \(3 this week\)<\/dd>/);
  assert.match(h, /The map&#39;s dots are faint <span class="flag amber">Watching<\/span>/);
  assert.match(h, /<p>Organization Day<\/p><p class="small">Fri 4 Dec, 12:21 pm<\/p>/);
  assert.match(h, /<span class="flag amber">Waiting for your word<\/span> The next batch/);
  // Not measured: no number stands in, on Home, Visitors or Site.
  const site = (await at("site")).els.sitebody.innerHTML, visitors = (await at("visitors")).els.visitorsbody.innerHTML;
  for (const x of [h, visitors]) {
    const unmeasured = [...x.matchAll(/<dt>([^<]+)<\/dt><dd><span class="none">Not measured yet<\/span><\/dd>/g)].map(m => m[1]);
    assert.ok(unmeasured.length >= 3, unmeasured);
  }
  assert.match(site, /<h2>Uptime<\/h2><p class="none">Not measured yet<\/p>/);
  assert.match(site, /<h2>Health checks<\/h2><p class="none">Not measured yet<\/p>/);
  assert.match(site, /<dt>Reader reports<\/dt><dd><span class="none">Not measured yet<\/span><\/dd>/);
  for (const what of ["Visits a day", "Page views a day"])
    assert.match(visitors, new RegExp(`<dt>${what}</dt><dd><span class="none">Not measured yet</span></dd>`), what);
  // The first three open their entry on Your input.
  p.click({ goask: "nav-rows" });
  await p.settle();
  assert.equal(p.els.input.hidden, false);
  assert.match(p.els.inputbody.innerHTML, /<h2 id="asktitle" tabindex="-1">Navigation in two rows<\/h2>/);
  // Before the dashboard's tables, and with the key paused: said, with no number made up.
  const none = await at("home", { data: { home: home({ claude: null, followers: null, waiting: null }) } });
  assert.match(none.els.homebody.innerHTML, /Nothing is read through the dashboard yet/);
  assert.match(none.els.homebody.innerHTML, /<dt>People following bills<\/dt><dd><span class="none">Not readable here<\/span>/);
  assert.match(none.els.homebody.innerHTML, /Your list is not loaded yet\./);
  const paused = await at("home", { data: { home: home({ claude: { ...home().claude, key: "paused", read_at: null } }) } });
  assert.match(paused.els.homebody.innerHTML, /<dt>Last read your input<\/dt><dd><span class="none">Not yet<\/span>/);
  assert.match(paused.els.homebody.innerHTML, /Claude’s key is paused: nothing is read until you resume it on Links\./);
});

test("Your input: the Message Claude box, each answer's and message's trail, Claude's reply as text, and the filters", async () => {
  const p = await at("input");
  assert.deepEqual(calls(p).at(-1), ["/api/bench/asks", "list"]);
  const h = p.els.inputbody.innerHTML;
  const row = key => h.slice(h.indexOf(`data-ask="${key}"`), h.indexOf("</li>", h.indexOf(`data-ask="${key}"`)));
  assert.match(row("nav-rows"), /<span class="st">Waiting<\/span><\/button>$/, "an entry waiting has no trail");
  assert.match(row("map-dots"), /<span class="trail">Read by Claude Fri 4 Dec, 11:10 pm &middot; <span class="flag amber">In progress<\/span><\/span><span class="reply">Planned: &lt;b&gt;one&lt;\/b&gt; darker dot\.<\/span>/);
  assert.match(row("town-rows"), /&middot; <span class="flag ok">Done<\/span><\/span><span class="reply">Done in the batch\.<\/span>/);
  assert.match(row("old-one"), /<span class="trail">Read by Claude<\/span><\/button>$/, "read before the receipts: no time made up");
  assert.match(row("new-one"), /<span class="trail">Not read by Claude yet<\/span><\/button>$/);
  assert.equal(p.els.claudeline.hidden, false);
  assert.equal(p.els.claudeline.textContent, "Claude last read your input Fri 4 Dec, 11:10 pm (2 hours ago).");
  const m = p.els.msgs.innerHTML;
  assert.match(m, /<h3 class="label">Your messages<\/h3>/);
  assert.match(m, /<li class="msg"><p>Second message\.<\/p><span class="trail">Sent Sat 5 Dec, 12:00 am &middot; Not read by Claude yet<\/span><\/li>/);
  assert.match(m, /<p>First message\.\nTwo lines\.<\/p><span class="trail">Sent Fri 4 Dec, 5:00 pm &middot; Read by Claude Fri 4 Dec, 11:10 pm<\/span><span class="reply">Read; the map is next\.<\/span>/);
  // The filters: all, waiting on her (with how many), answered, done.
  assert.deepEqual([...p.els.chips.innerHTML.matchAll(/data-filter="(\w*)" aria-pressed="(\w+)">([^<]+)</g)].map(x => [x[1], x[2], x[3]]),
                   [["", "true", "All"], ["wait", "false", "Waiting on you &middot; 1"], ["answered", "false", "Answered"],
                    ["done", "false", "Done"]]);
  const keys = () => [...p.els.inputbody.innerHTML.matchAll(/data-ask="([\w-]+)"/g)].map(x => x[1]);
  p.click({ filter: "done" });
  assert.deepEqual(keys(), ["town-rows"]);
  assert.match(p.els.chips.innerHTML, /data-filter="done" aria-pressed="true"/);
  p.click({ filter: "wait" });
  assert.deepEqual(keys(), ["nav-rows"]);
  p.click({ filter: "answered" });
  assert.deepEqual(keys(), ["map-dots", "old-one", "new-one"]);
  p.click({ filter: "nonsense" });
  assert.deepEqual(keys(), ["map-dots", "old-one", "new-one"], "a filter the page has not is ignored");
  p.click({ filter: "" });
  assert.equal(keys().length, 5);
  // An entry opened: its trail, and Claude's reply whole.
  p.click({ ask: "map-dots" });
  assert.match(p.els.inputbody.innerHTML, /<p class="trailbox"><span class="trail">Read by Claude Fri 4 Dec, 11:10 pm &middot; <span class="flag amber">In progress<\/span><\/span><span class="reply">Planned: &lt;b&gt;one&lt;\/b&gt; darker dot\.<\/span><\/p>/);
  p.key("Escape");
  await p.settle();
  // A message: nothing sent without words; sent with hers, the box emptied and the list back.
  p.click({ do: "msgsend" });
  assert.equal(p.els.msgsay.textContent, "Write something first.");
  assert.ok(!p.sent.some(s => s.body.action === "message"));
  p.type("msgnote", "The search box reads <wrong>.\n\nOn a phone.");
  p.click({ do: "msgsend" });
  await p.settle();
  assert.deepEqual(p.sent.at(-1), { path: "/api/bench/asks", body: { t: TOKEN, action: "message",
                                                                    note: "The search box reads <wrong>.\n\nOn a phone." } });
  assert.equal(p.els.msgnote.value, "");
  assert.equal(p.els.toastwords.textContent, "Sent.");
  assert.match(p.els.msgs.innerHTML, /<li class="msg"><p>The search box reads &lt;wrong&gt;\.\n\nOn a phone\.<\/p>/);
  // Refused: her words stay in the box, and the page says why.
  const q = await at("input", { respond: (path, body) => (body.action === "message"
    ? { status: 409, data: { why: "unready", asks: ASKS, waiting: 1, messages: [], claude: null } } : null) });
  q.type("msgnote", "Kept.");
  q.click({ do: "msgsend" });
  await q.settle();
  assert.equal(q.els.msgnote.value, "Kept.");
  assert.match(q.els.msgsay.textContent, /^Not sent: the dashboard is not ready for messages yet\. Your message is still here to copy\.$/);
  q.type("msgnote", "x".repeat(2001));
  q.click({ do: "msgsend" });
  assert.equal(q.els.msgsay.textContent, "Not sent: a message is 2,000 characters at most.");
  q.type("msgnote", "x".repeat(1750));
  assert.equal(q.els.msgcount.textContent, "250 characters left");
});

test("Updates, Roadmap, Site and Activity, from the records: a link the page's rule refuses is never a link", async () => {
  const u = (await at("updates")).els.updatesbody.innerHTML;
  assert.ok(u.indexOf("The next batch") < u.indexOf("Organization Day"), "a batch waiting for her word first");
  assert.match(u, /<article class="rec waiting"><p class="when"><span class="flag amber">Waiting for your word<\/span><\/p><h2>The next batch<\/h2><ul class="where"><li><a href="https:\/\/dry-run\.graniterecord\.pages\.dev\/" target="_blank" rel="noopener noreferrer">The preview<\/a>/);
  assert.match(u, /<a href="https:\/\/dry-run\.graniterecord\.pages\.dev\/town\/x" target="_blank" rel="noopener noreferrer">A town<\/a>/);
  assert.match(u, /<span class="plain">Not a link<\/span>/);
  assert.doesNotMatch(u, /javascript:/);
  assert.match(u, /<p class="when">Fri 4 Dec, 12:21 pm<\/p><h2>Organization Day<\/h2>/);
  assert.match(u, /<details><summary>Behind the scenes<\/summary><ul class="lines"><li>Members\.txt read anew\.<\/li><\/ul><\/details>/);
  const r = (await at("roadmap")).els.roadmapbody.innerHTML;
  assert.deepEqual([...r.matchAll(/<section class="lane"><h2>([^<]+)<\/h2>/g)].map(x => x[1]), ["Now", "Ideas parked"],
                   "a lane with nothing in it is not drawn");
  assert.match(r, /<h3>A votes hub<\/h3><span class="flag amber">Waiting on you<\/span>/);
  assert.match(r, /<p class="small">Aim: January 2027<\/p><p class="small"><span class="flag amber">Slipped<\/span> from December 2026: Waits on the new roster\.<\/p>/);
  assert.match(r, /Waits on: <button type="button" class="goask" data-goask="nav-rows">Navigation in two rows<\/button>, An old one \(withdrawn\)/);
  assert.match(r, /<h3>Something live<\/h3><span class="flag ok">Live<\/span>/);
  assert.match(r, /<h3>A map of seats<\/h3><span class="flag">Designing<\/span>/, "a status with no outcome in it: no colour");
  const s = (await at("site")).els.sitebody.innerHTML;
  assert.match(s, /<h3>Faint dots<\/h3><span class="flag amber">Watching<\/span>/);
  assert.match(s, /<dt>How it is coming back<\/dt><dd>A darker dot\.<\/dd>/);
  assert.match(s, /<h3>The nightly started late<\/h3><span class="flag ok">Fixed<\/span><\/div><p class="small">Thu 22 Oct, 4:00 am to Fri 23 Oct, 5:00 am<\/p>/);
  assert.match(s, /<dt>How it came back<\/dt><dd>Our own timer\.<\/dd><dt>The check added so it cannot happen again<\/dt>/);
  assert.match(s, /Explains the down periods of: graniterecord nightly/);
  assert.match((await at("visitors")).els.visitorsbody.innerHTML, /<dt>People following bills<\/dt><dd>41 \(3 this week\)<\/dd>/);
  // Activity, from the menu: what and which, with older ones on asking.
  const p = await at("home");
  p.click({ do: "menu" });
  p.click({ tab: "activity" });
  await p.settle();
  const a = p.els.activitybody.innerHTML;
  assert.match(a, /<span class="at">Sat 5 Dec, 1:10 am<\/span><span><b>Claude<\/b> read your input \(2 items\)<\/span>/);
  assert.match(a, /<b>You<\/b> answered &ldquo;Navigation in two rows&rdquo;/);
  assert.match(a, /<b>You<\/b> paused the link of &ldquo;Sam&rdquo;/);
  assert.match(a, /<b>Claude<\/b> replied to your message<\/span>/);
  p.click({ do: "older" });
  await p.settle();
  assert.deepEqual(p.sent.at(-1).body, { t: TOKEN, action: "activity", before: 6 });
  assert.match(p.els.activitybody.innerHTML, /<b>You<\/b> sent a message<\/span><\/li><\/ul>$/, "added at the foot, and no more to show");
  // Empty, and not yet loaded: said so.
  const e = await at("updates", { data: { updates: { releases: [] } } });
  assert.match(e.els.updatesbody.innerHTML, /No updates are recorded here yet\./);
  const before = await at("activity", { data: { activity: { rows: [], more: false, ready: false } } });
  assert.match(before.els.activitybody.innerHTML, /The log begins once the dashboard’s tables are loaded\./);
  const down = await at("roadmap", { respond: (path, body) => (body.action === "roadmap" ? { status: 503, data: null } : null) });
  assert.match(down.els.roadmapbody.innerHTML, /This cannot be read just now\. Try again in a minute\.[^]*data-do="adminretry"/);
});

test("what the watch measured: Home's look, publish, night and visits; Visitors' weeks, sources and pages; Site's uptime, checks, nights and the watch's reads", async () => {
  const h = (await at("home", { data: { home: home({ watch: WATCH }) } })).els.homebody.innerHTML;
  assert.match(h, /<dt>Up or down<\/dt><dd><span class="flag ok">Up<\/span> <small>412 ms, 5 min ago<\/small><\/dd>/);
  assert.match(h, /<dt>Last published<\/dt><dd>Fri 4 Dec, 10:45 pm <small>abcdef1<\/small><\/dd>/);
  assert.match(h, /<dt>Bills last refreshed<\/dt><dd><span class="none">Not measured yet<\/span><\/dd>/, "nothing measures it");
  assert.match(h, /<dt>Last night<\/dt><dd><span class="flag ok">Succeeded<\/span> <small>Fri 4 Dec, 3:17 am, 45 min<\/small><\/dd>/);
  assert.match(h, /the bills’ refresh is not measured yet\./);
  assert.match(h, /<h2>Visits a day<\/h2><p class="big">96<small>7-day average to 4 Dec<\/small><\/p><p class="small delta">Up 7% on the 7 days before \(90 a day\)<\/p><svg class="spark"/);
  const svg = h.slice(h.indexOf('<svg class="spark"'), h.indexOf("</svg>") + 6);
  assert.match(svg, /role="img" aria-label="Visits a day, the 90 days to 4 Dec"/);
  assert.equal((svg.match(/<rect class="hit"/g) || []).length, 15, "a column for each day counted");
  assert.match(svg, /<title>4 Dec: 96 visits, 300 page views<\/title>/);
  const all = /<path class="all" d="([^"]+)"/.exec(svg)[1], week = /<path class="week" d="([^"]+)"/.exec(svg)[1];
  assert.equal(all.match(/M/g).length, 2, "the day not counted is a gap in the line, never a nought");
  assert.equal(week.match(/[ML]/g).length, 7, "the last seven days, in pine");
  assert.match(svg, /<circle class="end" cx="295\.0" cy="[\d.]+" r="4"\/>/, "the last day a dot, at the line's end");
  assert.match(h, /<p class="axis"><span>6 Sep<\/span><span>4 Dec<\/span><\/p>/);
  assert.match(h, /<details class="tv"><summary>Each day<\/summary><table>[^]*<tbody><tr><td>4 Dec<\/td><td>96<\/td><td>300<\/td><\/tr>/,
               "the days as a table, newest first");
  assert.doesNotMatch(h, /<td>20 Nov<\/td>/, "a day not counted is not a row of nought");
  // A look too old to be what the site is doing now; the site down; a build published before the watch.
  const stale = await at("home", { data: { home: home({ watch: { ...WATCH, look: { ...WATCH.look, at: "2026-12-05T05:40:00.000Z" } } }) } });
  assert.match(stale.els.homebody.innerHTML, /<dt>Up or down<\/dt><dd><span class="flag amber">No look since<\/span> <small>Sat 5 Dec, 12:40 am<\/small><\/dd>/);
  for (const [status, words] of [[503, "it answered 503"], [0, "no answer"]]) {
    const down = await at("home", { data: { home: home({ watch: { ...WATCH, look: { ...WATCH.look, home_status: status } } }) } });
    assert.match(down.els.homebody.innerHTML, new RegExp(`<dd><span class="flag bad">Down</span> <small>${words}, 5 min ago</small></dd>`));
  }
  const before = await at("home", { data: { home: home({ watch: { ...WATCH, published: { ...WATCH.published, since: null } } }) } });
  assert.match(before.els.homebody.innerHTML, /<dt>Last published<\/dt><dd>Before the watch began <small>abcdef1<\/small><\/dd>/);
  // Site.
  const s = (await at("site", { data: { site: { ...SITE, watch: WATCH_SITE } } })).els.sitebody.innerHTML;
  assert.match(s, /<h2>Uptime<\/h2><dl class="rows"><div><dt>Last 30 days<\/dt><dd>99\.96% <small>of 8,640 looks<\/small><\/dd><\/div><div><dt>Last 90 days<\/dt><dd>99\.92% <small>of 25,920 looks<\/small><\/dd><\/div><div><dt>Last found down<\/dt><dd>Thu 3 Dec, 10:05 pm <small>no answer<\/small><\/dd>/);
  assert.doesNotMatch(s, /The watch began/, "a watch older than 90 days counts all of them");
  assert.match(s, /<li><div class="recrow"><b>follow sender &lt;b&gt;<\/b><span class="flag bad">Down<\/span><\/div><svg class="strip" viewBox="0 0 900 10" preserveAspectRatio="none" role="img" aria-label="Down since Sat 5 Dec, 12:30 am"><rect class="track" x="0" y="0" width="900" height="10"\/><rect class="down" x="895\.0" y="0" width="5\.0" height="10"><title>Down Sat 5 Dec, 12:30 am, and still<\/title><\/rect><\/svg><p class="small">Down since Sat 5 Dec, 12:30 am &middot; last ping 60 min ago<\/p><\/li>/,
               "a period of forty minutes is still a mark two pixels wide, inside the strip");
  assert.match(s, /<p class="small">Down 2 times in 90 days; the last Fri 20 Nov, 4:00 am, for 20 min &middot; last ping/);
  assert.equal((s.match(/<rect class="down"/g) || []).length, 3);
  assert.match(s, /<b>calendar<\/b><span class="flag amber">Late<\/span><\/div><svg class="strip"[^>]*><rect class="track"[^>]*\/><\/svg><p class="small">Not down in 90 days<\/p>/);
  assert.match(s, /Read from Healthchecks 30 min ago; each strip runs from 6 Sep to now\./);
  assert.match(s, /<li><span class="flag amber">Waiting for approval<\/span><span class="at">Sat 5 Dec, 12:00 am<\/span><span>nightly &lt;i&gt; <small>dev<\/small><\/span><\/li>/);
  assert.match(s, /<span class="flag bad">Failed<\/span><span class="at">Thu 3 Dec, 3:17 am, 2 h 3 min<\/span>/);
  assert.match(s, /In 30 days: 28 succeeded, 2 failed, 1 other\./);
  for (const what of ["Reader reports", "Files deployed, of the 100,000 allowed"])
    assert.match(s, new RegExp(`<dt>${what}</dt><dd><span class="none">Not measured yet</span></dd>`), `${what}: nothing measures it`);
  // Visitors, a tab of its own (the owner, 26 December 2026), and nothing of it on Site.
  const v = (await at("visitors", { data: { visitors: { ...VISITORS, watch: WATCH_VISITORS } } })).els.visitorsbody.innerHTML;
  assert.match(v, /^<section class="tile wide"><h2>Visits a day<\/h2><p class="big">96<small>7-day average to 4 Dec<\/small><\/p>/);
  assert.match(v, /<svg class="spark"[^]*<details class="tv"><summary>Each day<\/summary>/, "the 90 days, drawn and as a table");
  assert.doesNotMatch(v, /data-tab="visitors"/, "it leads nowhere it is not");
  assert.match(h, /<button type="button" class="goask" data-tab="visitors">Every visitor number<\/button>/, "Home leads to it");
  assert.match(v, /<dt>Visits a day<\/dt><dd>96 <small>7-day average to 4 Dec<\/small><\/dd>/);
  assert.match(v, /<dt>Page views a day<\/dt><dd>300 <small>7-day average to 4 Dec<\/small><\/dd>/);
  assert.match(v, /<dt>Pages viewed a visit<\/dt><dd>3\.1 <small>/);
  assert.match(v, /<dt>Busiest day in 90<\/dt><dd>28 Nov <small>96 visits<\/small><\/dd>/, "the first of those as busy");
  assert.match(v, /<dt>Change in 30 days<\/dt><dd>Up 6 since 21 Nov<\/dd>/);
  assert.match(v, /<h2>By week<\/h2><div class="tv"><table><thead><tr><th scope="col">7 days to<\/th>/);
  assert.deepEqual([...v.slice(v.indexOf("<h2>By week")).matchAll(/<tr><td>(.*?)<\/td><td>([\d,]+)<\/td><td>([\d,]+)<\/td><\/tr>/g)]
    .slice(0, 3).map(m => m.slice(1)), [["4 Dec", "672", "2,100"], ["27 Nov", "630", "2,100"],
    ["20 Nov <small>1 of 7 days counted</small>", "50", "120"]], "a week short of its days says so");
  assert.doesNotMatch(s, /<h2>Readers<\/h2>|Visits a day<\/dt>|People following bills/);
  assert.match(v, /<h2>Readers<\/h2><p class="small">Totals to 4 Dec, from 12 days counted so far\. Nobody is followed from one page to the next\.<\/p><div class="reads"><div class="tv"><h3>Where visits came from<\/h3>/);
  assert.match(v, /<tr><td>Google<\/td><td>1,240<\/td><td>2,100<\/td><\/tr><tr><td>exa&lt;b&gt;mple<\/td>/);
  assert.match(v, /<td><a href="https:\/\/graniterecord\.org\/" target="_blank" rel="noopener noreferrer">Home page<\/a><\/td><td>900<\/td><td>1,500<\/td>/);
  assert.match(v, /<h3>Most-viewed bills<\/h3>[^]*<a href="https:\/\/graniterecord\.org\/bill\/2027\/hb118"[^>]*>HB 118 \(2027\)<\/a><\/td><td>12<\/td>/);
  const uncounted = (await at("visitors", { data: { visitors: { ...VISITORS, watch: { ...WATCH_VISITORS, reads: null } } } }))
    .els.visitorsbody.innerHTML;
  assert.match(uncounted, /<h2>Readers<\/h2><p class="none">Not measured yet<\/p>/);
  assert.match(s, /<h2>The watch<\/h2><dl class="rows"><div><dt>Last look<\/dt><dd>5 min ago<\/dd><\/div><div><dt>Health checks, hourly<\/dt><dd>30 min ago<\/dd>/);
  assert.match(s, /<dt>Nights, hourly<\/dt><dd><span class="flag amber">Not read<\/span> <small>refused \(401\); last read 25 hours ago<\/small><\/dd>/);
  assert.match(s, /<dt>Visits, each morning<\/dt><dd><span class="flag amber">Not read<\/span> <small>its token is not set<\/small><\/dd>/);
  assert.match(s, /<dt>Followers, daily<\/dt><dd><span class="none">Not yet<\/span><\/dd>/);
  // Measured, every flag carries its word, and the uptime said 100% only where every look was up.
  for (const m of s.matchAll(/<span class="flag( \w+)?">([^<]*)<\/span>/g)) assert.ok(m[2].trim(), "a flag always carries its word");
  const full = (await at("site", { data: { site: { ...SITE, watch: { ...WATCH_SITE,
    uptime: { ...WATCH_SITE.uptime, d30: { looks: 8640, up: 8640 }, d90: { looks: 100000, up: 99999 },
              first: "2026-11-01T00:00:00.000Z" } } } } })).els.sitebody.innerHTML;
  assert.match(full, /<dd>100% <small>of 8,640 looks<\/small><\/dd>/);
  assert.match(full, /<dd>99\.99% <small>of 100,000 looks<\/small><\/dd>/, "never rounded up to 100%");
  assert.match(full, /The watch began Sat 31 Oct, 8:00 pm: the days before it are not counted\./);
  // Before the watch runs, its tile says so, and nothing else stands in.
  const none = (await at("site")).els.sitebody.innerHTML;
  assert.match(none, /<h2>The watch<\/h2><p class="none">Not running yet<\/p>/);
  assert.match(none, /<h2>Nights<\/h2><p class="none">Not measured yet<\/p>/);
  const uncountedAll = (await at("visitors")).els.visitorsbody.innerHTML;
  assert.match(uncountedAll, /<dt>Change in 30 days<\/dt><dd><span class="none">Not measured yet<\/span><\/dd>/);
  assert.match(uncountedAll, /<h2>By week<\/h2><p class="none">Not measured yet<\/p>/);
});

test("every word either of us writes is drawn as text: an <img onerror> in every field", async () => {
  const deep = v => (typeof v === "string" ? (/^\d{4}-|^https:/.test(v) || /^[a-z-]+$/.test(v) ? v : BAD + v)
    : Array.isArray(v) ? v.map(deep) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) =>
      [k, ["key", "status", "state", "lane", "actor", "what", "answer"].includes(k) ? x : deep(x)])) : v);
  const data = { home: deep(home({ watch: WATCH })), updates: deep(UPDATES), roadmap: deep(ROADMAP),
                 visitors: deep({ ...VISITORS, watch: WATCH_VISITORS }),
                 site: deep({ ...SITE, watch: WATCH_SITE, reports: REPORTS }),
                 activity: deep({ rows: ACTIVITY, more: false, ready: true }), asks: deep(ASKS), messages: deep(MESSAGES),
                 keys: [{ id: BAD, state: BAD, made_on: BAD, last_at: "", checked_at: "" }], devices: deep(DEVICES) };
  const seen = [];
  for (const tab of ["home", "updates", "roadmap", "visitors", "site", "activity", "input", "links", "devices"]) {
    const p = await at(tab, { data });
    seen.push(p.els[`${tab}body`].innerHTML);
    if (tab === "input") seen.push(p.els.msgs.innerHTML, p.els.chips.innerHTML);
  }
  for (const h of seen) {
    assert.ok(h.length > 40, h);
    assert.doesNotMatch(h.replace(/&lt;img src=x onerror=alert\(1\)&gt;/g, ""), /<img|onerror/, h.slice(0, 300));
  }
  assert.ok(seen.some(h => h.includes("&lt;img src=x onerror=alert(1)&gt;")));
});

test("the menu opens and closes; Judging is the bench as it was; Links holds Claude's key and its switch", async () => {
  const p = await at("home");
  p.click({ do: "menu" });
  assert.deepEqual([p.els.menu.hidden, p.els.menubtn.attrs["aria-expanded"]], [false, "true"]);
  p.key("Escape");
  assert.deepEqual([p.els.menu.hidden, p.els.menubtn.attrs["aria-expanded"]], [true, "false"]);
  assert.ok(p.els.menubtn.focused, "the focus back on its button");
  p.click({ do: "menu" });
  p.click({ tab: "judge" });
  await p.settle();
  assert.equal(p.els.menu.hidden, true, "a choice closes it");
  assert.deepEqual(calls(p).at(-1), ["/api/bench/next", ""], "the bench asked afresh");
  assert.deepEqual([p.els.judge.hidden, p.els.home.hidden, p.els.answers.hidden], [false, true, false]);
  assert.equal(p.els.main.className, "own judging");
  assert.equal(p.els.judgetab.attrs["aria-current"], "page");
  assert.equal(p.els.kindrow.hidden, false, "what to judge, under the bar as before");
  // Links: Claude's key, its state and days, and her switch; never the key.
  const keyed = await at("links", { data: { keys: [{ id: "key234", state: "active", made_on: "2026-12-05",
                                                     last_at: NOW, checked_at: "2026-12-05T05:58:00.000Z" }] } });
  const l = keyed.els.linksbody.innerHTML;
  assert.match(l, /<p class="label" id="keystitle">Claude’s key<\/p><div class="keyrow"><div class="who"><b>Key key234<\/b><span class="state active">Active<\/span><\/div><p class="meta">Made 5 Dec &middot; last looked for your input Sat 5 Dec, 12:58 am<\/p>/);
  assert.match(l, /data-link="keypause" data-id="key234">Pause<\/button><button class="btn warn" type="button" data-link="keyoff" data-id="key234">Turn off<\/button>/);
  assert.match(l, /It cannot answer an entry, make or change a link, send an email or approve anything\./);
  keyed.click({ link: "keyoff", id: "key234" });
  await keyed.settle();
  assert.deepEqual(keyed.sent.at(-1).body, { t: TOKEN, action: "keyoff", id: "key234" });
  const kept = await at("links", { confirmed: false, data: { keys: [{ id: "key234", state: "paused", made_on: "2026-12-05",
                                                                     last_at: "", checked_at: "" }] } });
  assert.match(kept.els.linksbody.innerHTML, /data-link="keyresume" data-id="key234">Resume<\/button>/);
  kept.click({ link: "keyoff", id: "key234" });
  await kept.settle();
  assert.ok(!kept.sent.some(s => s.body.action === "keyoff"), "Cancel turns nothing off");
  const off = await at("links", { data: { keys: [{ id: "key234", state: "off", made_on: "2026-12-05", last_at: "", checked_at: "" }] } });
  assert.doesNotMatch(off.els.linksbody.innerHTML, /data-link="key/, "a key turned off has no switch");
  const none = await at("links");
  assert.match(none.els.linksbody.innerHTML, /Claude has no key yet\./);
});

test("a reader's report is drawn as text beside the page it names, links nothing it says, and is counted by what it is about", async () => {
  const s = (await at("site", { data: { site: { ...SITE, reports: REPORTS } } })).els.sitebody.innerHTML;
  const tile = s.slice(s.indexOf("<h2>Reader reports</h2>"), s.indexOf("<h2>Issues</h2>"));
  assert.match(tile, /5 since 13 Sep, tests included: 3 in the last 7 days, 4 in 30\./);
  assert.match(tile, /<h3><a href="\/bill\/2026\/hb100" target="_blank" rel="noopener noreferrer">HB 100 \(2026\)<\/a><\/h3><span class="flag">A vote or its count<\/span>/);
  assert.match(tile, /<p class="rwords">The count is wrong\.\nSee https:\/\/evil\.example\/x<\/p><p class="small">Characters that do not show/);
  assert.deepEqual([...tile.matchAll(/href="([^"]*)"/g)].map(m => m[1]), ["/bill/2026/hb100", "/town/concord-ward-4"],
                   "an address that is not a page's own path, and one in a reader's words, are no links");
  assert.match(tile, /Counted since Dec(?:ember)? 2026\. These counts stay when a report is deleted/);
  assert.match(tile, /<tr><td>A vote or its count<\/td><td>2<\/td><td>1<\/td><td>1,204<\/td><\/tr><tr><td>Something else<\/td><td>1<\/td><td>0<\/td><td>1<\/td><\/tr>/);
  assert.match(tile, /<tr><td>Bills<\/td><td>3<\/td><td>1<\/td><td>1,205<\/td><\/tr>/);
  assert.match(s, /<dt>Reader reports<\/dt><dd>3 this week, 4 in 30 days<\/dd>/);
  const none = (await at("site", { data: { site: { ...SITE, reports: { n: { first: null, total: 0, d7: 0, d30: 0 }, rows: [],
    by: { since: null, fields: [], kinds: [] } } } } })).els.sitebody.innerHTML;
  assert.match(none, /None has been counted yet\.<\/p><p class="none">None waiting<\/p><p class="label">By subject<\/p><p class="none">Counting begins with the next report<\/p>/);
  assert.match((await at("site")).els.sitebody.innerHTML, /<h2>Reader reports<\/h2><p class="none">Not readable here<\/p>/);
});

test("every value of the dashboard reaches the page through esc(), and its colours only beside a word", async () => {
  const src = SCRIPT.replace(/confirm\(.*?\)\)return;/g, "");
  const opening = (s, close) => {
    for (let i = close - 1, depth = 0; i >= 0; i--) {
      if (s[i] === ")") depth++;
      else if (s[i] === "(") { if (!depth) return i; depth--; }
    }
    return -1;
  };
  const joined = (s, at, len) => {
    let i = at + len;
    while (s[i] === " ") i++;
    if (s[i] === "+" || /\+\s*$/.test(s.slice(Math.max(0, at - 3), at))) return true;
    while (s[i] === ")") {
      const o = opening(s, i);
      if (o < 0 || s.slice(Math.max(0, o - 3), o) === "esc") return false;
      i++;
      while (s[i] === " ") i++;
      if (s[i] === "+") return true;
    }
    return false;
  };
  const fields = ["x.title", "x.note", "x.saw", "x.why", "x.back", "x.check_added", "x.slip_why", "x.preview", "x.key",
                  "g.label", "g.url", "t.reply", "m.note", "y.id", "q.title", "rel.title", "wr.title",
                  // her devices, and her passkeys
                  "v.label", "v.id", "k.label", "k.id",
                  // what the watch read from Healthchecks and GitHub
                  "c.label", "n.title", "n.branch",
                  // what a reader sent with the report box
                  "x.field", "x.tab", "x.at", "x.k"];
  for (const f of fields) {
    const hits = [...src.matchAll(new RegExp(`\\b${f.replace(".", "\\.")}\\b(?!\\s*[?=!&|])`, "g"))];
    assert.ok(hits.length, `${f} is drawn somewhere`);
    for (const m of hits)
      assert.ok(!joined(src, m.index, f.length), `${f} is joined into the page unescaped: ` +
                JSON.stringify(src.slice(m.index - 40, m.index + 30)));
  }
  // Green and amber are a word's background alone; pine marks where she is and what she can press.
  const html = await benchPage().text();
  const css = html.slice(html.indexOf("<style>"), html.indexOf("</style>"));
  const okUses = [...css.matchAll(/([^{}]+)\{[^}]*var\(--ok(?:-soft)?\)/g)].map(m => m[1].trim());
  assert.deepEqual(okUses, [".flag.ok"], "the dashboard's green belongs to a flag with its word");
  assert.doesNotMatch(css, /\.flag[^{]*\{[^}]*--pine/, "no outcome in pine");
  assert.match(css, /\.tabs button\[aria-current\]\{color:var\(--pine\)\}/);
  assert.match(css, /\.chip\[aria-pressed="true"\]\{border-color:var\(--pine\)/);
  const p = await at("roadmap");
  for (const m of p.els.roadmapbody.innerHTML.matchAll(/<span class="flag( \w+)?">([^<]*)<\/span>/g))
    assert.ok(m[2].trim(), "a flag always carries its word");
});

// ---- her device's sign-in (the design's D6) ----------------------------------------------------
const NOT_SIGNED = { status: 401, data: { why: "device" } };
const ONCE = "C".repeat(40) + "ccc";

test("her link on a device not signed in: Confirm this device, and nothing of hers drawn or asked", async () => {
  let signed = false, reply = { status: 200, data: { sent: true, minutes: 15 } };
  const p = run({ respond: (path, body) => (path === "/api/bench/next" && !signed ? NOT_SIGNED
    : path === "/api/bench/device" && body.action === "ask" ? reply : null) });
  await p.settle();
  assert.deepEqual(calls(p), [["/api/bench/next", ""]], "nothing of the dashboard asked");
  const b = p.els.body.innerHTML;
  assert.match(b, /^<h1>This device is not signed in<\/h1><p class="prose">Your dashboard opens only on a device you have signed in\. Press Confirm this device, and a one-time link goes to your admin address\./);
  assert.match(b, /<p><button type="button" class="btn primary" data-do="devask">Confirm this device<\/button><\/p><p class="small" id="devsay" role="status"><\/p>/);
  assert.deepEqual([p.els.tabs.hidden, p.els.menubtn.hidden, p.els.home.hidden, p.els.judge.hidden], [true, true, true, false]);
  assert.equal(p.store["gr.bench"], TOKEN, "her link stays on the device");
  assert.equal(p.els.forget.hidden, false, "and can be forgotten on a shared one");
  // Asked: one POST with the link in its body, and what the bench said.
  p.click({ do: "devask" });
  await p.settle();
  assert.deepEqual(p.sent.at(-1), { path: "/api/bench/device", body: { t: TOKEN, action: "ask" } });
  assert.equal(p.els.devsay.textContent, "Sent. Open the link in the email on this device, in this browser, within 15 minutes.");
  const said = [];
  for (reply of [{ status: 429, data: { why: "hour", next: "2026-12-05T07:10:00.000Z" } },
                 { status: 429, data: { why: "day", next: "2026-12-06T04:10:00.000Z" } },
                 { status: 502, data: { why: "mail" } }, { status: 409, data: { why: "unready" } }, { status: 0, data: null }]) {
    p.click({ do: "devask" });
    await p.settle();
    said.push(p.els.devsay.textContent);
  }
  assert.deepEqual(said, [
    "Not sent: three links have been asked for in the last hour. Ask again after Sat 5 Dec, 2:10 am.",
    "Not sent: ten links have been asked for in the last day. Ask again after Sat 5 Dec, 11:10 pm.",
    "Not sent: the email could not be sent. Try again in a few minutes.",
    "Not sent: device sign-in is not ready yet, since the bench’s tables for it are not loaded.",
    "Not sent: the bench could not be reached. Try again."]);
  // Looked at again: still not signed in, and what was said stays; signed in meanwhile in another tab, Home.
  p.look();
  await p.settle();
  assert.equal(p.els.devsay.textContent, said.at(-1));
  signed = true;
  p.look();
  await p.settle();
  assert.deepEqual(calls(p).slice(-2), [["/api/bench/next", ""], ["/api/bench/admin", "home"]]);
  assert.deepEqual([p.els.home.hidden, p.els.tabs.hidden], [false, false]);
  // Signed out on another device while she works: the next thing asked draws the sign-in, and nothing of hers.
  signed = false;
  p.click({ tab: "judge" });
  await p.settle();
  assert.match(p.els.body.innerHTML, /<h1>This device is not signed in<\/h1>/);
  assert.deepEqual([p.els.tabs.hidden, p.els.home.hidden], [true, true]);
});

test("a bench without the ADMIN_EMAIL secret says so, names no address, and opens nothing of hers", async () => {
  const p = run({ respond: path => (path === "/api/bench/next" ? { status: 503, data: { why: "setup" } } : null) });
  await p.settle();
  const b = p.els.body.innerHTML;
  assert.match(b, /^<h1>Device sign-in is not set up<\/h1><p class="prose">Your dashboard opens only on a device you have signed in, and signing one in needs the ADMIN_EMAIL secret on the Pages project\. Until it is set, nothing of your dashboard opens\.<\/p>/);
  assert.doesNotMatch(b, /@|data-do="devask"/, "no address, and no button that could not send");
  assert.match(b, /data-do="retry">Try again<\/button>/);
  assert.deepEqual([p.els.tabs.hidden, p.els.home.hidden], [true, true]);
  assert.equal(p.store["gr.bench"], TOKEN);
});

test("a one-time link's page sends nothing until Sign in is pressed, keeps the token nowhere, and lands on Home", async () => {
  const p = run({ hash: "#confirm=" + ONCE, respond: (path, body) => (path === "/api/bench/device" && body.action === "confirm"
    ? { status: 200, data: { signed: true, device: "Firefox on Windows" } } : null) });
  await p.settle();
  assert.equal(p.sent.length, 0, "a mail scanner or a preview that opens the address spends nothing");
  assert.match(p.els.body.innerHTML, /^<h1>Sign in this device\?<\/h1>/);
  assert.match(p.els.body.innerHTML, /data-do="devconfirm">Sign in<\/button>/);
  assert.deepEqual(p.store, { "gr.bench": TOKEN }, "the one-time token is kept in no storage");
  p.click({ do: "devconfirm" });
  await p.settle();
  assert.deepEqual(p.sent[0], { path: "/api/bench/device", body: { t: TOKEN, action: "confirm", c: ONCE } });
  assert.deepEqual(calls(p).slice(1), [["/api/bench/next", ""], ["/api/bench/admin", "home"]], "signed in, Home");
  assert.equal(p.els.home.hidden, false);
  p.click({ do: "devconfirm" });
  await p.settle();
  assert.equal(p.sent.filter(s => s.body.action === "confirm").length, 1, "spent: never sent again");
  // Refused: said, the token let go, and Try again asks the bench afresh.
  for (const [why, words] of [["used", /This link has been used: each one works once\./],
                              ["expired", /This link has expired: each one works for 15 minutes\./],
                              ["elsewhere", /A sign-in link works only in the browser that asked for it/],
                              ["unknown", /This link is not one the bench sent, or Sign out everywhere voided it\./],
                              ["unready", /Device sign-in is not ready yet/]]) {
    const q = run({ hash: "#confirm=" + ONCE, respond: (path, body) => (body.action === "confirm" ? { status: 409, data: { why } } : null) });
    await q.settle();
    q.click({ do: "devconfirm" });
    await q.settle();
    assert.match(q.els.body.innerHTML, /^<h1>Not signed in<\/h1>/, why);
    assert.match(q.els.body.innerHTML, words, why);
    q.click({ do: "devconfirm" });
    q.click({ do: "retry" });
    await q.settle();
    assert.deepEqual(calls(q), [["/api/bench/device", "confirm"], ["/api/bench/next", ""], ["/api/bench/admin", "home"]], why);
  }
  // Opened where her link is not kept, or cut short: said, and nothing sent.
  const away = run({ hash: "#confirm=" + ONCE, stored: null });
  await away.settle();
  assert.match(away.els.body.innerHTML, /^<h1>Open it where you asked<\/h1>/);
  assert.deepEqual([away.sent.length, away.store], [0, {}]);
  const cut = run({ hash: "#confirm=" + ONCE.slice(0, 20) });
  await cut.settle();
  assert.match(cut.els.body.innerHTML, /^<h1>This sign-in link is not whole<\/h1>/);
  assert.equal(cut.sent.length, 0);
});

test("Devices: each by browser and system with its days, This device marked; signing out, and this one's sign-in drawn", async () => {
  const p = await at("devices");
  assert.deepEqual(calls(p).at(-1), ["/api/bench/device", "list"]);
  assert.deepEqual([p.els.devices.hidden, p.els.home.hidden, p.els.devicestab.attrs["aria-current"]], [false, true, "page"]);
  const h = p.els.devicesbody.innerHTML;
  assert.match(h, /<article class="rec"><div class="recrow"><h3>Firefox on Windows<\/h3><span class="flag">This device<\/span><\/div><p class="small">Signed in Fri 4 Dec, 11:10 pm &middot; last used just now &middot; signed in until Sun 3 Jan, 11:10 pm<\/p><div class="acts"><button class="btn warn" type="button" data-dev="out" data-id="dev234">Sign out<\/button><\/div><\/article>/);
  assert.match(h, /<h3>Safari on iPhone<\/h3><\/div><p class="small">Signed in Tue 1 Dec, 10:00 am &middot; last used 2 hours ago &middot; signed in until Thu 31 Dec, 10:00 am<\/p>/);
  assert.match(h, /<p><button class="btn warn" type="button" data-dev="outall">Sign out everywhere<\/button><\/p>$/);
  // Another device signed out: the list as the bench sends it back.
  let reply = { status: 200, data: { changed: 1, devices: [DEVICES[0]] } };
  const q = await at("devices", { respond: (path, body) => (path === "/api/bench/device" && body.action !== "list" ? reply : null) });
  q.click({ dev: "out", id: "saf567" });
  await q.settle();
  assert.deepEqual(q.sent.at(-1).body, { t: TOKEN, action: "out", id: "saf567" });
  assert.doesNotMatch(q.els.devicesbody.innerHTML, /Safari/);
  // This one: asked first, then the sign-in drawn at once.
  reply = { status: 200, data: { changed: 1, self: true, devices: [] } };
  q.click({ dev: "out", id: "dev234" });
  await q.settle();
  assert.deepEqual(q.sent.at(-1).body, { t: TOKEN, action: "out", id: "dev234" });
  assert.match(q.els.body.innerHTML, /<h1>This device is not signed in<\/h1>/);
  assert.deepEqual([q.els.devices.hidden, q.els.tabs.hidden], [true, true]);
  // Everywhere, after its question; Cancel signs nothing out.
  const all = await at("devices", { respond: (path, body) => (body.action === "outall"
    ? { status: 200, data: { changed: 2, self: true, devices: [] } } : null) });
  all.click({ dev: "outall" });
  await all.settle();
  assert.deepEqual(all.sent.at(-1).body, { t: TOKEN, action: "outall" });
  assert.match(all.els.body.innerHTML, /<h1>This device is not signed in<\/h1>/);
  const kept = await at("devices", { confirmed: false });
  kept.click({ dev: "out", id: "dev234" });
  kept.click({ dev: "outall" });
  await kept.settle();
  assert.ok(!kept.sent.some(s => s.body.action === "out" || s.body.action === "outall"), "Cancel signs nothing out");
  assert.equal(kept.els.devices.hidden, false);
});

test("Activity names a device by its browser and system, never an id or an address; what is kept says so", async () => {
  const rows = [{ id: 14, at: NOW, actor: "owner", what: "device.outall", ref: "", n: 2, label: "" },
                { id: 13, at: NOW, actor: "owner", what: "device.out", ref: "saf567", n: 0, label: "Safari on iPhone" },
                { id: 12, at: READ, actor: "owner", what: "device.in", ref: "dev234", n: 0, label: "Firefox on Windows" },
                { id: 11, at: READ, actor: "owner", what: "device.ask", ref: "ask234", n: 0, label: "Firefox on Windows" },
                { id: 10, at: READ, actor: "owner", what: "device.in", ref: "gone23", n: 0, label: "" }];
  const a = (await at("activity", { data: { activity: { rows, more: false, ready: true } } })).els.activitybody.innerHTML;
  assert.deepEqual([...a.matchAll(/<b>You<\/b> ([^<]*)<\/span>/g)].map(m => m[1]), [
    "signed out every device (2)", "signed out &ldquo;Safari on iPhone&rdquo;", "signed in &ldquo;Firefox on Windows&rdquo;",
    "asked for a sign-in link for &ldquo;Firefox on Windows&rdquo;", "signed in"]);
  assert.doesNotMatch(a, /saf567|dev234|ask234|gone23|@/);
  // What is kept: hers names her devices; a contributor's is as it was.
  const p = await at("home");
  assert.match(p.els.kept.textContent, /^Your answers are kept with this link, and of each device you sign in, its browser and system and when it signed in and was last used, and of each passkey you add, its id and public key, the browser and system it was added on, and when it was added and last used; nothing else about you is\./);
  const sam = run({ view: SAM });
  await sam.settle();
  assert.match(sam.els.kept.textContent, /^Your answers are kept with this link, and nothing else about you is\./);
});

// ---- her passkeys and codes (6 December 2026) ------------------------------------------------------
// A BROWSER WITH PASSKEYS, stood in for: what navigator.credentials.get and .create were asked, and
// what they give back (made-up bytes, which the page sends as base64url), or the error they throw.
function passkeys({ platform = true, getError = null, createError = null } = {}) {
  const asked = { get: [], create: [] };
  const buf = a => new Uint8Array(a).buffer;
  const fail = name => Object.assign(new Error(name), { name });
  const PKC = function PublicKeyCredential() {};
  PKC.isUserVerifyingPlatformAuthenticatorAvailable = async () => platform;
  const credentials = {
    get: async o => {
      asked.get.push(o);
      if (getError) throw fail(getError);
      return { rawId: buf([1, 2, 3]), response: { clientDataJSON: buf([123, 125]), authenticatorData: buf([5, 6, 7]),
                                                  signature: buf([8, 9]), userHandle: buf([10]) } };
    },
    create: async o => {
      asked.create.push(o);
      if (createError) throw fail(createError);
      return { rawId: buf([4, 5, 6]), response: { clientDataJSON: buf([123, 125]), attestationObject: buf([160]) } };
    },
  };
  return { PKC, credentials, asked };
}

// The page's clock, set by the test: Date.now() and a new Date() read it.
function fakeClock(at) {
  const clock = { now: Date.parse(at) };
  clock.Date = class extends Date {
    constructor(...a) { super(...(a.length ? a : [clock.now])); }
    static now() { return clock.now; }
  };
  return clock;
}

const OPTIONS_IN = { challenge: "AAECAw", rpId: "example.test", timeout: 300000, userVerification: "required",
                     allowCredentials: [] };
const OPTIONS_ADD = { challenge: "BwgJ", rp: { id: "example.test", name: "Granite Record" },
  user: { id: Buffer.from("granite-record-owner").toString("base64url"), name: "Granite Record dashboard",
          displayName: "Granite Record dashboard" },
  pubKeyCredParams: [{ type: "public-key", alg: -7 }, { type: "public-key", alg: -257 }], timeout: 300000,
  attestation: "none", authenticatorSelection: { residentKey: "required", requireResidentKey: true, userVerification: "required" },
  excludeCredentials: [{ type: "public-key", id: "AQID" }] };
const PASSKEYS = [{ id: "pk2345", label: "Safari on iPhone", added_at: READ, last_at: null }];
const NOT_HERE = { status: 404, data: { error: "not here" } };
const SIGNED = { status: 200, data: { signed: true, device: "Firefox on Windows" } };

// A DEVICE WITH NO LINK: nothing of hers until the sign-in's answer sets its cookie (here, the
// bench's own `signed`), and then her dashboard by the cookie alone.
function noLink({ pk = null, signin = {}, device = {}, clock = null } = {}) {
  const state = { signed: false };
  const p = run({ stored: null, pk, clock, respond: (path, body) => {
    if (path === "/api/bench/signin") {
      const r = typeof signin[body.action] === "function" ? signin[body.action](body) : signin[body.action];
      if (r && r.status === 200 && r.data && r.data.signed) state.signed = true;
      return r || { status: 400, data: { why: "no such action" } };
    }
    if (!state.signed) return NOT_HERE;
    if (path === "/api/bench/device" && device[body.action]) return device[body.action];
    return null;
  } });
  p.state = state;
  return p;
}

test("with no link the page asks the bench once with none: her device signed in lands on Home, and any other is told how to begin, with her two ways in", async () => {
  // Her device signed in, with no link on it: Home, and no token in anything it sends.
  const her = run({ stored: null });
  await her.settle();
  assert.deepEqual(calls(her), [["/api/bench/next", ""], ["/api/bench/admin", "home"]]);
  assert.ok(her.sent.every(s => !("t" in s.body)), "no token in any body");
  assert.deepEqual([her.els.home.hidden, her.els.tabs.hidden, her.els.forget.hidden], [false, false, true]);
  // Any other: asked once, and how to begin, with quietly under it her two ways in -- the passkey
  // only where the browser has passkeys, and the code's box shut until asked for.
  const other = noLink();
  await other.settle();
  assert.deepEqual(other.sent, [{ path: "/api/bench/next", body: { queue: "mix" } }]);
  assert.match(other.els.body.innerHTML, new RegExp("^<h1>This page needs a link</h1><p class=\"prose\">Open the private link " +
    "you were sent once on this device, and this page will remember it\\.</p><section class=\"quiet\" aria-labelledby=\"quiettitle\">" +
    "<h2 id=\"quiettitle\">Signing in to your dashboard\\?</h2><p><button type=\"button\" class=\"btn\" data-do=\"codeopen\">" +
    "Sign in with a code</button></p><p class=\"small\">To sign in by email, open your private link here first\\. The button to " +
    "send the email is on the page it opens\\.</p><div class=\"codein\" id=\"codewrap\" hidden><p class=\"small\">On a device already signed " +
    "in, open Devices in the menu and press Sign in another device\\. Type the code it shows here\\.</p><input type=\"text\" " +
    "id=\"codein\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"12\" spellcheck=\"false\" aria-label=\"The code\">" +
    "<button type=\"button\" class=\"btn primary\" data-do=\"codesend\">Sign in</button></div><p class=\"small\" id=\"devsay\" " +
    "role=\"status\"></p></section>$"));
  assert.deepEqual([other.els.tabs.hidden, other.els.home.hidden, other.els.forget.hidden], [true, true, true]);
  const pk = noLink({ pk: passkeys() });
  await pk.settle();
  assert.match(pk.els.body.innerHTML, /<p><button type="button" class="btn" data-do="pkin">Sign in with a passkey<\/button><button type="button" class="btn" data-do="codeopen">Sign in with a code<\/button><\/p>/);
  // Her link on a device not signed in: the passkey beside Confirm this device.
  const linked = run({ pk: passkeys(), respond: path => (path === "/api/bench/next" ? NOT_SIGNED : null) });
  await linked.settle();
  assert.match(linked.els.body.innerHTML, /<p><button type="button" class="btn primary" data-do="devask">Confirm this device<\/button><button type="button" class="btn" data-do="pkin">Sign in with a passkey<\/button><\/p><p class="small" id="devsay" role="status"><\/p>$/);
  // A device with no link that signs itself out from Devices: how to begin, and no Confirm this
  // device, which needs her link.
  const out = run({ stored: null, respond: (path, body) => (path === "/api/bench/device" && body.action === "out"
    ? { status: 200, data: { changed: 1, self: true, devices: [] } } : null) });
  await out.settle();
  out.click({ tab: "devices" });
  await out.settle();
  out.click({ dev: "out", id: "dev234" });
  await out.settle();
  assert.match(out.els.body.innerHTML, /^<h1>This page needs a link<\/h1>[^]*Signing in to your dashboard\?/);
  assert.doesNotMatch(out.els.body.innerHTML, /data-do="devask"/);
  assert.deepEqual([out.els.tabs.hidden, out.els.devices.hidden], [true, true]);
});

test("a passkey signs this device in: the bench's challenge to the browser, what it signed sent back, and Home; refused or closed, said in one line and the buttons left", async () => {
  const pk = passkeys();
  const p = noLink({ pk, signin: { options: { status: 200, data: { options: OPTIONS_IN } }, passkey: SIGNED } });
  await p.settle();
  p.click({ do: "pkin" });
  await p.settle();
  const o = pk.asked.get[0].publicKey;
  assert.deepEqual([[...o.challenge], o.rpId, o.timeout, o.userVerification, [...o.allowCredentials]],
                   [[0, 1, 2, 3], "example.test", 300000, "required", []]);
  assert.deepEqual(p.sent.slice(1, 3), [
    { path: "/api/bench/signin", body: { action: "options" } },
    { path: "/api/bench/signin", body: { action: "passkey", id: "AQID", clientData: "e30", authData: "BQYH", sig: "CAk", userHandle: "Cg" } }]);
  assert.deepEqual(calls(p).slice(3), [["/api/bench/next", ""], ["/api/bench/admin", "home"]], "signed in: Home");
  assert.ok(p.sent.every(s => !("t" in s.body)), "no link in anything sent");
  assert.equal(p.els.home.hidden, false);
  const IN = { status: 200, data: { options: OPTIONS_IN } };
  for (const [o2, words] of [
    [{ signin: { options: { status: 409, data: { why: "none" } } } },
     "No passkey is set up for your dashboard yet. Sign in another way, then add one in Devices."],
    [{ signin: { options: IN, passkey: { status: 401, data: { why: "passkey" } } } },
     "Not signed in: the bench did not accept that passkey. Try again, or sign in another way."],
    [{ signin: { options: IN }, pk: passkeys({ getError: "NotAllowedError" }) }, "Not signed in: the passkey prompt was closed or timed out."],
    [{ signin: { options: IN }, pk: passkeys({ getError: "SecurityError" }) }, "Not signed in: this browser could not use a passkey here."],
    [{ signin: { options: { status: 503, data: { why: "setup" } } } },
     "Not signed in: device sign-in is not set up, since the ADMIN_EMAIL secret is not set."],
    [{ signin: { options: { status: 409, data: { why: "unready" } } } },
     "Not signed in: this way in is not ready yet, since the bench’s tables for it are not loaded."],
    [{ signin: { options: { status: 0, data: null } } }, "Not signed in: the bench could not be reached. Try again."]]) {
    const q = noLink({ pk: passkeys(), ...o2 });
    await q.settle();
    const before = q.els.body.innerHTML;
    q.click({ do: "pkin" });
    await q.settle();
    assert.equal(q.els.devsay.textContent, words);
    assert.equal(q.els.body.innerHTML, before, `${words}: the buttons stay`);
    assert.equal(q.sent.filter(s => s.path === "/api/bench/next").length, 1, "nothing of hers asked");
  }
});

test("a code signs this device in: eight digits, spaces allowed, by Enter or Sign in; refused, said; after it a passkey offered once, where the browser can make one", async () => {
  const p = noLink({ signin: { code: b => (b.code === "48217730" ? SIGNED : { status: 401, data: { why: "code" } }) } });
  await p.settle();
  assert.match(p.els.body.innerHTML, /<div class="codein" id="codewrap" hidden>/, "the box shut until asked for");
  p.els.codewrap = { hidden: true };
  p.click({ do: "codeopen" });
  assert.deepEqual([p.els.codewrap.hidden, p.els.codein.focused], [false, 1]);
  // Not eight digits: said, and nothing sent.
  p.type("codein", "4821 773");
  p.enter("codein");
  await p.settle();
  assert.deepEqual([p.els.devsay.textContent, p.sent.length], ["A code is eight digits.", 1]);
  // Wrong: said, and the box left to try again.
  p.type("codein", "1234 5678");
  p.enter("codein");
  await p.settle();
  assert.deepEqual(p.sent.at(-1), { path: "/api/bench/signin", body: { action: "code", code: "12345678" } });
  assert.equal(p.els.devsay.textContent, "Not signed in: that code is wrong, used, or past its 10 minutes. Make a new one and try again.");
  // Right, by the button: the box emptied, and Home, with no passkey offered where the browser has none.
  p.type("codein", "4821-7730");
  p.click({ do: "codesend" });
  await p.settle();
  assert.deepEqual(p.sent.at(-3), { path: "/api/bench/signin", body: { action: "code", code: "48217730" } });
  assert.deepEqual(calls(p).slice(-2), [["/api/bench/next", ""], ["/api/bench/admin", "home"]]);
  assert.deepEqual([p.els.codein.value, p.els.home.hidden], ["", false]);
  // Where the browser can make a passkey with the device's own lock: offered, before Home, once.
  const pk = passkeys();
  const q = noLink({ pk, signin: { code: SIGNED }, device: { "passkey.options": { status: 200, data: { options: OPTIONS_ADD } },
                                                              "passkey.add": { status: 200, data: { added: true, passkeys: PASSKEYS } } } });
  await q.settle();
  q.click({ do: "codeopen" });
  q.type("codein", "48217730");
  q.enter("codein");
  await q.settle();
  assert.match(q.els.body.innerHTML, /^<h1>Signed in<\/h1><p class="prose">This device is signed in for 30 days\. Add a passkey for it, and it signs in again by itself, with its screen lock, a fingerprint or your face, and no code\.<\/p><p><button type="button" class="btn primary" data-do="pkadd">Add a passkey for this device<\/button><button type="button" class="btn" data-do="pknot">Not now<\/button><\/p>/);
  assert.equal(q.sent.at(-1).path, "/api/bench/signin", "nothing of hers asked before she chooses");
  q.click({ do: "pkadd" });
  await q.settle();
  const c = pk.asked.create[0].publicKey, plain = x => JSON.parse(JSON.stringify(x));
  assert.deepEqual([[...c.challenge], plain(c.rp), [...c.user.id], c.user.name, c.user.displayName, c.attestation, c.timeout,
                    plain(c.authenticatorSelection), plain(c.pubKeyCredParams),
                    [...c.excludeCredentials].map(x => [x.type, [...x.id]])],
                   [[7, 8, 9], OPTIONS_ADD.rp, [...Buffer.from("granite-record-owner")], "Granite Record dashboard",
                    "Granite Record dashboard", "none", 300000, OPTIONS_ADD.authenticatorSelection, OPTIONS_ADD.pubKeyCredParams,
                    [["public-key", [1, 2, 3]]]]);
  assert.deepEqual(q.sent.slice(-4, -2).map(s => s.body), [{ action: "passkey.options" },
                   { action: "passkey.add", id: "BAUG", clientData: "e30", attestation: "oA" }]);
  assert.deepEqual(calls(q).slice(-2), [["/api/bench/next", ""], ["/api/bench/admin", "home"]]);
  // Not now: Home, and nothing made; a device with no lock the browser can use: no offer at all.
  for (const [r, press] of [[noLink({ pk: passkeys(), signin: { code: SIGNED } }), true],
                            [noLink({ pk: passkeys({ platform: false }), signin: { code: SIGNED } }), false]]) {
    await r.settle();
    r.click({ do: "codeopen" });
    r.type("codein", "48217730");
    r.enter("codein");
    await r.settle();
    assert.equal(/Add a passkey for this device/.test(r.els.body.innerHTML), press);
    if (press) {
      r.click({ do: "pknot" });
      await r.settle();
    }
    assert.deepEqual(calls(r).slice(-2), [["/api/bench/next", ""], ["/api/bench/admin", "home"]]);
    assert.ok(!r.sent.some(s => s.body.action === "passkey.options"), "nothing made");
  }
  // Refused by the bench, or not reachable: said.
  for (const [reply, words] of [[{ status: 503, data: { why: "setup" } }, "Not signed in: device sign-in is not set up, since the ADMIN_EMAIL secret is not set."],
                                [{ status: 409, data: { why: "unready" } }, "Not signed in: this way in is not ready yet, since the bench’s tables for it are not loaded."],
                                [{ status: 0, data: null }, "Not signed in: the bench could not be reached. Try again."]]) {
    const r = noLink({ signin: { code: reply } });
    await r.settle();
    r.type("codein", "48217730");
    r.click({ do: "codesend" });
    await r.settle();
    assert.equal(r.els.devsay.textContent, words);
  }
});

test("Devices: Sign in another device shows a code with its time left and Done; her passkeys with Remove and Add a passkey; Sign out everywhere last, its question saying her passkeys stay", async () => {
  const clock = fakeClock(NOW);
  let made = { status: 200, data: { code: "48217730", expires: "2026-12-05T06:20:00.000Z", now: NOW, minutes: 10 } };
  const p = await at("devices", { clock, respond: (path, body) => (path !== "/api/bench/device" ? null
    : body.action === "list" ? { status: 200, data: { devices: DEVICES, passkeys: PASSKEYS } }
    : body.action === "code" ? made
    : body.action === "passkey.remove" ? { status: 200, data: { changed: 1, passkeys: [] } } : null) });
  let h = p.els.devicesbody.innerHTML;
  assert.match(h, /<\/article><section class="sub" aria-labelledby="codetitle"><h2 id="codetitle">Sign in another device<\/h2><p class="small">A code to type on another device, under Sign in with a code\. It works once, within 10 minutes\.<\/p><p><button class="btn" type="button" data-dev="code">Sign in another device<\/button><\/p>/);
  assert.match(h, /<section class="sub" aria-labelledby="pktitle"><h2 id="pktitle">Passkeys<\/h2><p class="small">A passkey signs a device in by itself, with no link or code, until you remove it\. Adding one sends a notice to your admin address\.<\/p><article class="rec"><div class="recrow"><h3>Safari on iPhone<\/h3><\/div><p class="small">Added Fri 4 Dec, 11:10 pm &middot; not used yet<\/p><div class="acts"><button class="btn warn" type="button" data-dev="pkremove" data-id="pk2345">Remove<\/button><\/div><\/article><p class="small">This browser cannot make a passkey\.<\/p>/);
  assert.match(h, /<p><button class="btn warn" type="button" data-dev="outall">Sign out everywhere<\/button><\/p>$/);
  // A code: two fours, its ten minutes counting down each second, and Done.
  p.click({ dev: "code" });
  await p.settle();
  assert.deepEqual(p.sent.at(-1).body, { t: TOKEN, action: "code" });
  h = p.els.devicesbody.innerHTML;
  assert.match(h, /<p class="code">4821 7730<\/p><p class="small" id="codeleft">Type it on the other device within 10:00\. It works once\.<\/p><p><button class="btn" type="button" data-dev="codedone">Done<\/button><\/p>/);
  clock.now += 61500;
  p.tick(1000);
  assert.equal(p.els.codeleft.textContent, "Type it on the other device within 8:59. It works once.");
  clock.now += 600000;
  p.tick(1000);
  assert.equal(p.els.codeleft.textContent, "This code has run out. Make another if you need one.");
  p.click({ dev: "codedone" });
  assert.match(p.els.devicesbody.innerHTML, /data-dev="code">Sign in another device<\/button>/);
  assert.doesNotMatch(p.els.devicesbody.innerHTML, /4821/);
  // Past a cap, or not ready: said, with when another can be made.
  for (const [reply, words] of [
    [{ status: 429, data: { why: "hour", next: "2026-12-05T07:10:00.000Z" } },
     "Not made: five codes have been made in the last hour. Make another after Sat 5 Dec, 2:10 am."],
    [{ status: 429, data: { why: "day", next: "2026-12-06T04:10:00.000Z" } },
     "Not made: twenty codes have been made in the last day. Make another after Sat 5 Dec, 11:10 pm."],
    [{ status: 409, data: { why: "unready" } }, "Not made: codes are not ready yet, since the bench’s tables for them are not loaded."]]) {
    made = reply;
    p.click({ dev: "code" });
    await p.settle();
    assert.equal(p.els.codesay.textContent, words);
  }
  // Remove: asked first; then the list as the bench sends it back.
  p.click({ dev: "pkremove", id: "pk2345" });
  await p.settle();
  assert.equal(p.asked.at(-1), "Remove this passkey? It signs no device in again. Devices it signed in stay signed in until you sign them out.");
  assert.deepEqual(p.sent.at(-1).body, { t: TOKEN, action: "passkey.remove", id: "pk2345" });
  assert.doesNotMatch(p.els.devicesbody.innerHTML, /pk2345/);
  // Cancel signs nothing out and removes nothing; Sign out everywhere's question says the passkeys stay.
  const kept = await at("devices", { confirmed: false });
  kept.click({ dev: "outall" });
  kept.click({ dev: "pkremove", id: "pk2345" });
  await kept.settle();
  assert.equal(kept.asked[0], "Sign out every device, this one too? Each opens your dashboard again only once you sign it in again. " +
                              "Codes not yet used stop working; your passkeys stay until you remove them.");
  assert.ok(!kept.sent.some(s => ["outall", "passkey.remove"].includes(s.body.action)));
  // A bench made before the passkeys' tables: said in place of the list.
  const old = await at("devices", { respond: (path, body) => (path === "/api/bench/device" && body.action === "list"
    ? { status: 200, data: { devices: DEVICES, passkeys: null } } : null) });
  assert.match(old.els.devicesbody.innerHTML, /<h2 id="pktitle">Passkeys<\/h2><p class="small">Passkeys are not ready yet, since the bench’s tables for them are not loaded\.<\/p>/);
  // A browser with passkeys: Add a passkey, and the list drawn again with the one added.
  for (const [addReply, err, words] of [
    [{ status: 200, data: { added: true, passkeys: PASSKEYS } }, null, "Added. A notice went to your admin address."],
    [{ status: 409, data: { why: "passkey" } }, null, "Not added: the bench did not accept what this browser made. Try again."],
    [{ status: 502, data: { why: "mail" } }, null, "Not added: the notice to your admin address could not be sent. Try again in a few minutes."],
    [{ status: 429, data: { why: "day", next: "2026-12-06T04:10:00.000Z" } }, null,
     "Not added: ten passkeys have been added in the last day. Add another after Sat 5 Dec, 11:10 pm."],
    [null, "NotAllowedError", "Not added: the passkey prompt was closed or timed out."],
    [null, "InvalidStateError", "Not added: a passkey of yours is on this device already."]]) {
    const pk = passkeys({ createError: err });
    const q = await at("devices", { pk, respond: (path, body) => (path !== "/api/bench/device" ? null
      : body.action === "list" ? { status: 200, data: { devices: DEVICES, passkeys: [] } }
      : body.action === "passkey.options" ? { status: 200, data: { options: OPTIONS_ADD } }
      : body.action === "passkey.add" ? addReply : null) });
    assert.match(q.els.devicesbody.innerHTML, /<p><button class="btn" type="button" data-dev="pkadd">Add a passkey<\/button><\/p>/);
    q.click({ dev: "pkadd" });
    await q.settle();
    assert.deepEqual(q.sent.slice(-2).map(s => s.body.action), err ? ["list", "passkey.options"] : ["passkey.options", "passkey.add"]);
    assert.equal(q.els.pksay.textContent, words);
    assert.equal(/data-dev="pkremove" data-id="pk2345"/.test(q.els.devicesbody.innerHTML), addReply?.status === 200,
                 "the passkey added is listed, and only once added");
    assert.equal(q.els.devices.hidden, false, "still on Devices");
  }
});

test("Activity: a device signed in by a passkey or a code says which way, and a code made or a passkey added or removed is named by where; never an id", async () => {
  const rows = [{ id: 20, at: NOW, actor: "owner", what: "passkey.remove", ref: "pk2345", n: 0, label: "Safari on iPhone" },
                { id: 19, at: NOW, actor: "owner", what: "device.code", ref: "lap234", n: 0, label: "Firefox on Windows" },
                { id: 18, at: NOW, actor: "owner", what: "code.make", ref: "cod234", n: 0, label: "" },
                { id: 17, at: READ, actor: "owner", what: "device.passkey", ref: "saf567", n: 0, label: "Safari on iPhone" },
                { id: 16, at: READ, actor: "owner", what: "passkey.add", ref: "pk2345", n: 0, label: "Safari on iPhone" },
                { id: 15, at: READ, actor: "owner", what: "device.passkey", ref: "gone23", n: 0, label: "" }];
  const a = (await at("activity", { data: { activity: { rows, more: false, ready: true } } })).els.activitybody.innerHTML;
  assert.deepEqual([...a.matchAll(/<b>You<\/b> ([^<]*)<\/span>/g)].map(m => m[1]), [
    "removed the passkey added on &ldquo;Safari on iPhone&rdquo;", "signed in &ldquo;Firefox on Windows&rdquo; with a code",
    "made a sign-in code", "signed in &ldquo;Safari on iPhone&rdquo; with a passkey",
    "added a passkey on &ldquo;Safari on iPhone&rdquo;", "signed in with a passkey"]);
  assert.doesNotMatch(a, /pk2345|lap234|cod234|saf567|gone23|@/);
});
