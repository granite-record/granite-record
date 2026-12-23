// GRANITE_VERSION: 2026-12-22.1
/*
 * GET /api/live/picture/<video> -- the still of a stream on today's list, for
 * Live Now's tiles (22 December 2026). The reader's browser asks this site and
 * never YouTube: nothing of YouTube's reaches a reader before they press
 * Watch, which the site has said since October, and a tile with no picture
 * was a black box. NOT public API, as streams.js says of itself.
 *
 * It answers only for a video today's streams file names, so it is no open
 * door to YouTube's pictures. It keeps nothing: each data centre holds a copy
 * for five minutes, and the page draws the meeting's name where there is none.
 *
 *   200  the picture, a JPEG of 320 by 180
 *   404  not on today's list, no file, no binding, or YouTube has no such picture
 *   405  anything but GET or HEAD
 *   503  the bucket or YouTube could not be read
 */
import { nhClock } from "../../../../workers/follow/common.js";
import { NOSNIFF, cached, liveStore, methodNotAllowed, notFound } from "../_store.js";

export const MAX_AGE = 300;
export const TIMEOUT_MS = 5000;
// A picture of 320 by 180 is some 15 KB: anything far past it is not one.
export const MOST_BYTES = 300_000;
const PRIVATE = { "X-Robots-Tag": "noindex" };
const unread = () => new Response("The picture could not be read\n", { status: 503, headers: {
  "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store", ...NOSNIFF, ...PRIVATE } });

// opts.now and opts.fetch (tests).
export async function onRequest({ request, env, params, waitUntil }, opts = {}) {
  const store = liveStore(env);
  if (!store) return notFound(60, PRIVATE);
  if (request.method !== "GET" && request.method !== "HEAD") return methodNotAllowed(PRIVATE);
  const id = String((params && params.id) || "");
  if (!/^[\w-]{11}$/.test(id) || new URL(request.url).pathname !== `/api/live/picture/${id}`) return notFound(60, PRIVATE);
  const day = nhClock(opts.now ? new Date(+opts.now) : new Date()).date;
  try {
    return await cached(request, { waitUntil }, MAX_AGE, async () => {
      const o = await store.get(`streams/${day}.json`);
      const file = o ? JSON.parse(await o.text()) : null;
      if (!((file && file.streams) || []).some(s => s.video === id)) return notFound(60, PRIVATE);
      const r = await (opts.fetch || fetch)(`https://i.ytimg.com/vi/${id}/mqdefault.jpg`,
                                            { signal: AbortSignal.timeout(TIMEOUT_MS) });
      if (r.status === 404) return notFound(60, PRIVATE);
      if (!r.ok || !/^image\/jpeg\b/.test(r.headers.get("Content-Type") || "")) return unread();
      const body = await r.arrayBuffer();
      if (!body.byteLength || body.byteLength > MOST_BYTES) return unread();
      return new Response(body, { status: 200, headers: {
        "Content-Type": "image/jpeg", "Cache-Control": `public, max-age=${MAX_AGE}`, ...NOSNIFF, ...PRIVATE } });
    });
  } catch {
    return unread();
  }
}
