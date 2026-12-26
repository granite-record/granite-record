// GRANITE_VERSION: 2026-12-05.6
/*
 * POST /api/bench/admin -- what the admin dashboard's tabs read (the owner,
 * 5 December 2026: "rework the bench into more of an admin dashboard for me"),
 * which only her own link opens, on a device she has signed in, whose cookie
 * finds her link where no token is sent (workers/bench/device.js linkOf). Any
 * other link, a wrong token, or a link turned off, is the same 404 as no bench
 * at all, as /api/bench/links answers.
 * Reads alone: what she changes is changed through asks (her answers and
 * messages) and links (links, and the manager's key).
 *
 * Body, JSON: { t, action, ... }:
 *   home                 how many entries wait and the first three, the
 *                        manager's state (when it last read her input and
 *                        asked for it, its key, her items in progress and
 *                        done), followers (a count, and how many joined this
 *                        week), the open issues, the latest update and one
 *                        waiting, when the next night starts, what the watch
 *                        measured (`watch`: its last look, the build published,
 *                        the last night, the days' visits), and the bench's
 *                        clock (`now`), which the page counts "ago" from
 *   updates              every release: waiting first, then newest first
 *   roadmap              every item, lane by lane, and the entries it waits on
 *   visitors             the days' visits and page views, followers, and where
 *                        readers came from and what they read: totals alone
 *   site                 every issue, open first, what the watch
 *                        measured with uptime, the health checks, the last runs
 *                        and its reads besides, readers' reports as they were
 *                        sent, still in their own database, and `now`
 *   activity  before     the log, newest first, 50 at a time: a device's and a
 *                        passkey's rows named by its browser and system
 * What the watch Worker (workers/watch/) has not measured yet is sent as
 * nothing (workers/bench/admin.js watchView), and the page says so.
 */

import { activityList, followers, homeView, records, reportsView, roadmapView, visitorsView, watchView } from "../../../workers/bench/admin.js";
import { linkOf, ownerDevice } from "../../../workers/bench/device.js";
import { askWaiting, iso, touch } from "../../../workers/bench/store.js";
import { clock, errName, json, note, notHere, plain, readJson, rightPlace, sameSite }
  from "../../../workers/bench/common.js";

const PATH = "/api/bench/admin";

export async function onRequest({ request, env }) {
  if (!env.BENCH_DB || !rightPlace(request, env, PATH)) return notHere();
  if (request.method !== "POST") return plain(405, "POST only\n", { Allow: "POST" });
  if (!sameSite(request, env)) return plain(403, "Forbidden\n");
  try {
    const db = env.BENCH_DB, body = await readJson(request);
    const link = body && await linkOf(db, env, request, body);
    if (!link || link.role !== "owner" || link.state !== "active") return notHere();
    const now = clock(env), action = String(body.action || "home");
    const gate = await ownerDevice(db, env, request, link, now);
    if (!gate.ok) return gate.response;
    await touch(db, link, now);
    if (action === "home") {
      note("admin.home");
      return json(200, { ...await homeView(db, env, now, await askWaiting(db)), now: iso(now) });
    }
    if (action === "updates") return json(200, { releases: await records(db, "release") });
    if (action === "roadmap") return json(200, await roadmapView(db));
    if (action === "visitors")
      return json(200, { followers: await followers(env, now), watch: await visitorsView(db, now), now: iso(now) });
    if (action === "site")
      return json(200, { issues: await records(db, "issue"),
                         watch: await watchView(db, now, { site: true }),
                         reports: await reportsView(env, now, { words: true }), now: iso(now) });
    if (action === "activity") return json(200, await activityList(db, body.before));
    return json(400, { why: "no such action" });
  } catch (e) {
    note(`admin.error.${errName(e)}`);
    return json(503, { error: "unavailable" });
  }
}
