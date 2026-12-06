/*
 * POST /api/bench/hold -- the page is open: what this link holds is held for
 * another ten minutes (workers/bench/store.js hold). The page asks every two
 * minutes while it is open, so a page closed lets its items go within ten.
 *
 * Body, JSON: { t }. Answers 200 and { held: n }. A wrong token is a 404. The
 * owner's own link answers only on a device she has signed in, by email, a
 * passkey or a code, whose cookie finds her link where no token is sent
 * (workers/bench/device.js ownerDevice, linkOf).
 */

import { hold } from "../../../workers/bench/store.js";
import { clock, errName, json, note, notHere, plain, readJson, rightPlace, sameSite }
  from "../../../workers/bench/common.js";
import { linkOf, ownerDevice } from "../../../workers/bench/device.js";

const PATH = "/api/bench/hold";

export async function onRequest({ request, env }) {
  if (!env.BENCH_DB || !rightPlace(request, env, PATH)) return notHere();
  if (request.method !== "POST") return plain(405, "POST only\n", { Allow: "POST" });
  if (!sameSite(request, env)) return plain(403, "Forbidden\n");
  try {
    const db = env.BENCH_DB, body = await readJson(request);
    const link = body && await linkOf(db, env, request, body);
    if (!link || link.state === "off") return notHere();
    const now = clock(env);
    const gate = await ownerDevice(db, env, request, link, now);
    if (!gate.ok) return gate.response;
    const n = link.state === "active" ? await hold(db, link, now) : 0;
    return json(200, { held: n });
  } catch (e) {
    note(`hold.error.${errName(e)}`);
    return json(503, { error: "unavailable" });
  }
}
