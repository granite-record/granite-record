// GRANITE_VERSION: 2026-12-05.2
// The bench's routes answered over a pipe, for preflight's checks of the laptop's reader,
// src/checks/bench_pull.py (pf_bench's _bench_reader, _bench_reader_brief, _bench_send and
// _bench_manager_key). The reader runs in Python as the owner runs it, with its one transport
// (bench_pull.send) stood in for by a line to this process, and functions/api/bench/manager.js
// itself answers it, on the fake D1 with the bench's own schema: the reader and the route are
// held to each other with nothing on the network.
//
// One JSON request a line on stdin; one JSON answer a line on stdout:
//   {"fetch": {"url", "headers", "body"}}   what the reader sends: {status, body}, the route's answer
//   {"page": {"path", "body"}}              her page's routes (asks, links, admin), as her page
//                                           calls them from her device signed in, her token
//                                           added: {status, data}
//   {"sql": "..."}                          statements run on the database, a pack's among them: {ok}
//   {"query": "..."}                        {rows}: what a statement reads
//   {"log": true}                           {lines}: everything the routes logged, and empties it
// The bench's clock starts at T0 and moves a second after each fetch and two after each page
// call, so her answers and messages are never refused as too quick.
// The first line out is {"key", "kid"}: the manager's key and its id, made at run time and
// kept in memory alone. With --before-dashboard the database is made before the dashboard's
// tables, as production's stands until a key's pack is loaded, and no key is made.
//   node tests/bench/manager_pipe.js [--before-dashboard]

import { createInterface } from "node:readline";
import { onRequest as managerFn } from "../../functions/api/bench/manager.js";
import { onRequest as asksFn } from "../../functions/api/bench/asks.js";
import { onRequest as linksFn } from "../../functions/api/bench/links.js";
import { onRequest as adminFn } from "../../functions/api/bench/admin.js";
import { ADMIN_TEST_EMAIL, SITE, T0, addLink, addManagerKey, askCard, benchBeforeDashboard, loadAsks, makeBench,
         signedIn } from "./world.js";

// Whatever the routes log goes here, never to stdout, which is the answers' alone.
const logged = [];
for (const m of ["log", "info", "warn", "error", "debug"]) console[m] = (...a) => logged.push(a.map(String).join(" "));
const out = o => process.stdout.write(JSON.stringify(o) + "\n");

const before = process.argv.includes("--before-dashboard");
const d1 = before ? benchBeforeDashboard() : makeBench();
loadAsks(d1, [
  { key: "nav-rows", section: "release", ord: 1, card: askCard() },
  { key: "map-dots", section: "release", ord: 2, card: askCard({ title: "Map dots" }) },
  { key: "anything-else", section: "notes", ord: 3,
    card: askCard({ title: "Anything else", answers: { yes: "Save the note" }, recommended: "yes" }) },
]);
const owner = await addLink(d1, { id: "owner2", name: "You", role: "owner" });
// Her page's calls come from her device, signed in by email (the admin sign-in); the manager's
// key is not a link, and its route asks for no device.
const device = await signedIn(d1, owner);
const mk = before ? null : await addManagerKey(d1);
let now = new Date(T0);
const env = { BENCH_DB: d1, REPORT_ORIGINS: "graniterecord.org *.graniterecord.pages.dev", CLOCK: () => now.getTime(),
              ADMIN_EMAIL: ADMIN_TEST_EMAIL };
const PAGE = { "/api/bench/asks": asksFn, "/api/bench/links": linksFn, "/api/bench/admin": adminFn };
const later = s => { now = new Date(now.getTime() + s * 1000); };

out({ key: mk ? mk.key : null, kid: mk ? mk.id : null });
for await (const line of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
  if (!line.trim()) continue;
  try {
    const q = JSON.parse(line);
    if (q.fetch) {
      const { url, headers, body } = q.fetch;
      const res = await managerFn({ env, request: new Request(url, { method: "POST", headers, body }) });
      out({ status: res.status, body: await res.text() });
      later(1);
    } else if (q.page) {
      const fn = PAGE[q.page.path];
      const res = await fn({ env, request: new Request(SITE + q.page.path, {
        method: "POST", headers: { "Content-Type": "application/json", Origin: SITE, "Sec-Fetch-Site": "same-origin",
                                   Cookie: device.cookie },
        body: JSON.stringify({ t: owner.token, ...q.page.body }) }) });
      const text = await res.text();
      let data = null;
      try { data = JSON.parse(text); } catch { /* not JSON */ }
      out({ status: res.status, data });
      later(2);
    } else if (typeof q.sql === "string") {
      d1.sql.exec(q.sql);
      out({ ok: true });
    } else if (typeof q.query === "string") {
      out({ rows: d1.sql.prepare(q.query).all().map(r => ({ ...r })) });
    } else if (q.log) {
      out({ lines: logged.splice(0) });
    } else {
      out({ error: "no such request" });
    }
  } catch (e) {
    out({ error: String(e && e.message || e).slice(0, 300) });
  }
}
