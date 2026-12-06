// GRANITE_VERSION: 2026-12-05.2
// Her device, signed in by email (the admin sign-in, the design's D6; the owner, 5 December 2026:
// "Yes, 30 days"): workers/bench/device.js and functions/api/bench/device.js, on the fake D1,
// with fetch stood in for so that nothing reaches Resend. One test for each guard: her link alone
// opens nothing of hers; a device opens hers only once signed in, with no link, and not once
// signed out, run out or its link turned off (passkey.test.js holds the passkeys and the codes); a
// one-time link works once, within 15 minutes, and only in the browser that asked; a prefetch
// spends nothing; a device signed out is refused; a contributor's link and the manager's key are
// as they were; the cookies' flags; the caps; ADMIN_EMAIL missing fails closed; and no address in
// any answer, page, log line or row.
// Her address here is ADMIN_TEST_EMAIL, made up; every token is made at run time.

import test from "node:test";
import assert from "node:assert/strict";
import { onRequest as page } from "../../functions/bench.js";
import { onRequest as nextFn } from "../../functions/api/bench/next.js";
import { onRequest as judgeFn } from "../../functions/api/bench/judge.js";
import { onRequest as undoFn } from "../../functions/api/bench/undo.js";
import { onRequest as holdFn } from "../../functions/api/bench/hold.js";
import { onRequest as linksFn } from "../../functions/api/bench/links.js";
import { onRequest as asksFn } from "../../functions/api/bench/asks.js";
import { onRequest as adminFn } from "../../functions/api/bench/admin.js";
import { onRequest as deviceFn } from "../../functions/api/bench/device.js";
import { onRequest as managerFn } from "../../functions/api/bench/manager.js";
import { activityList } from "../../workers/bench/admin.js";
import { ASK_COOKIE, DEVICE_COOKIE, adminEmail, deviceWords, families, linkOf, signInEmail } from "../../workers/bench/device.js";
import { ADMIN_TEST_EMAIL, SITE, T0, addLink, addManagerKey, askCard, benchBeforeSignIn, loadAsks, loadPack,
         makeBench, signedIn } from "./world.js";

const ROUTES = { "/bench": page, "/api/bench/next": nextFn, "/api/bench/judge": judgeFn, "/api/bench/undo": undoFn,
                 "/api/bench/hold": holdFn, "/api/bench/links": linksFn, "/api/bench/asks": asksFn,
                 "/api/bench/admin": adminFn, "/api/bench/device": deviceFn };
// Every route her link uses, and a body each takes.
const HERS = [["/api/bench/next", { queue: "topic" }], ["/api/bench/judge", { queue: "topic", ref: "x", answer: { answer: "yes" } }],
              ["/api/bench/undo", { queue: "topic" }], ["/api/bench/hold", {}], ["/api/bench/links", { action: "list" }],
              ["/api/bench/asks", { action: "list" }], ["/api/bench/admin", { action: "home" }]];
const FIREFOX = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0";
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) " +
  "Version/18.1 Mobile/15E148 Safari/604.1";
const NOT_SIGNED = [401, { why: "device" }];
const SETUP = [503, { why: "setup" }];
const iso = ms => new Date(ms).toISOString();

function captureConsole() {
  const lines = [], saved = {};
  for (const m of ["log", "info", "warn", "error", "debug"]) {
    saved[m] = console[m];
    console[m] = (...a) => lines.push(a.map(String).join(" "));
  }
  return { lines, restore() { Object.assign(console, saved); } };
}

// Resend, stood in for: every email kept here, and nothing sent anywhere.
function mailbox() {
  const box = { mails: [], asked: [], status: 200, saved: globalThis.fetch };
  globalThis.fetch = async (input, init) => {
    const req = new Request(input, init);
    box.asked.push(req.url);
    if (req.url !== "https://api.resend.com/emails") return new Response("not here", { status: 404 });
    const body = await req.json();
    if (box.status !== 200) return new Response("{}", { status: box.status });
    box.mails.push({ ...body, key: req.headers.get("Idempotency-Key") });
    return Response.json({ id: `email-${box.mails.length}` });
  };
  box.restore = () => { globalThis.fetch = box.saved; };
  return box;
}

async function world({ before = false, email = ADMIN_TEST_EMAIL } = {}) {
  const d1 = before ? benchBeforeSignIn() : makeBench();
  await loadPack(d1, { topics: 6 });
  loadAsks(d1, [{ key: "nav-rows", section: "release", ord: 1, card: askCard() }]);
  const owner = await addLink(d1, { id: "owner2", name: "You", role: "owner" });
  const sam = await addLink(d1, { id: "sam234", name: "Sam" });
  const w = { d1, owner, sam, now: new Date(T0), logs: captureConsole(), box: mailbox(), seen: [] };
  w.env = { BENCH_DB: d1, REPORT_ORIGINS: "graniterecord.org", CLOCK: () => w.now.getTime(),
            RESEND_API_KEY: "test-not-a-key", MAIL_FROM: "Granite Record <updates@example.com>",
            ...(email === null ? {} : { ADMIN_EMAIL: email }) };
  w.later = s => { w.now = new Date(w.now.getTime() + s * 1000); };
  // A call as a browser makes it: its cookies, its User-Agent and the site's Origin. Every answer
  // is kept (w.seen), for the test that no address is in any of them.
  w.call = async (path, body, { cookie = "", agent = FIREFOX, method = "POST", env = w.env } = {}) => {
    const req = new Request(SITE + path, { method, headers: { "Content-Type": "application/json", Origin: SITE,
      "Sec-Fetch-Site": "same-origin", "User-Agent": agent, ...(cookie ? { Cookie: cookie } : {}) },
      ...(method === "POST" ? { body: JSON.stringify(body ?? {}) } : {}) });
    const res = await ROUTES[path]({ request: req, env });
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch { /* not JSON */ }
    const r = { status: res.status, text, data, cookies: res.headers.getSetCookie(), headers: Object.fromEntries(res.headers) };
    w.seen.push(text, JSON.stringify(r.headers), ...r.cookies);
    return r;
  };
  // A BROWSER: a jar of cookies kept as a browser keeps them -- each sent only on its own Path,
  // taken from every answer that sets one, and let go when an answer clears it (Max-Age=0).
  w.browser = (agent = FIREFOX) => {
    const jar = new Map();
    const b = { jar, agent };
    b.set = (name, value, path = "/api/bench") => jar.set(name, { value, path });
    b.call = async (path, body, o = {}) => {
      const cookie = [...jar].filter(([, c]) => path === c.path || path.startsWith(c.path + "/"))
        .map(([k, c]) => `${k}=${c.value}`).join("; ");
      const r = await w.call(path, body, { cookie, agent, ...o });
      for (const line of r.cookies) {
        const [nv, ...attrs] = line.split(";").map(s => s.trim());
        const i = nv.indexOf("="), name = nv.slice(0, i), value = nv.slice(i + 1);
        const at = attrs.find(a => /^path=/i.test(a)), age = attrs.find(a => /^max-age=/i.test(a));
        if (!value || (age && Number(age.slice(8)) <= 0)) jar.delete(name);
        else jar.set(name, { value, path: at ? at.slice(5) : path });
      }
      return r;
    };
    // Her page's own actions on this browser, with her link.
    b.ask = () => b.call("/api/bench/device", { t: w.owner.token, action: "ask" });
    b.confirm = c => b.call("/api/bench/device", { t: w.owner.token, action: "confirm", c });
    return b;
  };
  // The one-time link in the latest email: its token, read off the link as she would open it.
  w.lastLink = () => {
    const m = /\/bench#confirm=([A-Za-z0-9_-]{43})\s/.exec(w.box.mails.at(-1).text + "\n");
    assert.ok(m, "the email carries its link");
    return m[1];
  };
  w.close = () => { w.logs.restore(); w.box.restore(); };
  return w;
}

test("her link alone opens nothing of hers: every route she uses answers 401, and nothing of hers is read or kept", async () => {
  const w = await world();
  try {
    const b = w.browser();
    for (const [path, body] of HERS) {
      const r = await b.call(path, { t: w.owner.token, ...body });
      assert.deepEqual([r.status, r.data], NOT_SIGNED, path);
    }
    for (const action of ["list", "out", "outall"]) {
      const r = await b.call("/api/bench/device", { t: w.owner.token, action, id: "dev234" });
      assert.deepEqual([r.status, r.data], NOT_SIGNED, action);
    }
    // A cookie that is no device's, one malformed, and a device of hers signed in with no cookie sent.
    await signedIn(w.d1, w.owner);
    for (const value of ["A".repeat(43), "short", "A".repeat(42) + "!"]) {
      b.set(DEVICE_COOKIE, value);
      const r = await b.call("/api/bench/next", { t: w.owner.token, queue: "topic" });
      assert.deepEqual([r.status, r.data], NOT_SIGNED, value);
    }
    assert.equal(w.d1.rows("links").find(l => l.id === "owner2").last_on, null, "her link not even touched");
    assert.ok(w.d1.rows("items").every(r => !r.held_by), "nothing held for her");
    assert.equal(w.d1.rows("judgments").length, 0);
    assert.ok(w.logs.lines.includes("bench device.refused"));
  } finally { w.close(); }
});

// A DEVICE ALONE OPENED NOTHING until the owner's decision of 6 December 2026 ("a passkey alone
// signs a device in"). What holds instead: a device opens hers only once it is signed in -- by her
// link and an email (here), by a passkey or by a code (passkey.test.js) -- with no link at all,
// and not once it is signed out, has run out, or its link is turned off.
test("a device opens hers only once signed in, and not once signed out, run out, or its link turned off", async () => {
  const w = await world();
  try {
    const b = w.browser();
    const MINE = [...HERS, ["/api/bench/device", { action: "list" }]];
    // Not signed in: no link and no cookie, a cookie that is no device's, or one malformed.
    for (const [path, body] of MINE) assert.equal((await b.call(path, body)).status, 404, `${path}, no link, no device`);
    for (const value of ["A".repeat(43), "short", "A".repeat(42) + "!"]) {
      b.set(DEVICE_COOKIE, value);
      assert.equal((await b.call("/api/bench/next", { queue: "topic" })).status, 404, value);
    }
    // Signed in: hers with no link, as with it -- each route answers as her own, never 401 or 404.
    const dev = await signedIn(w.d1, w.owner);
    b.set(DEVICE_COOKIE, dev.token);
    for (const [path, body] of MINE) {
      const r = await b.call(path, body);
      assert.ok(![401, 404].includes(r.status), `${path} on her device signed in, with no link: ${r.status}`);
    }
    const mine = await b.call("/api/bench/next", { queue: "topic" });
    assert.deepEqual([mine.status, mine.data.role], [200, "owner"]);
    assert.equal((await b.call("/api/bench/admin", { action: "home" })).status, 200);
    assert.deepEqual((await b.call("/api/bench/device", { action: "list" })).data.devices.map(d => [d.id, d.this]),
                     [["dev234", true]]);
    // A token sent is the token's alone, right or wrong, whatever the cookie: a wrong one is the 404.
    for (const t of ["A".repeat(43), w.owner.token.slice(1), "short"])
      for (const [path, body] of MINE) assert.equal((await b.call(path, { t, ...body })).status, 404, `${path}, ${t}`);
    // The email's way in still needs her link's token: asking or confirming without it is the 404.
    for (const action of ["ask", "confirm"])
      assert.equal((await b.call("/api/bench/device", { action, c: "A".repeat(43) })).status, 404, action);
    assert.equal(w.box.mails.length, 0, "no email asked for without her link");
    // A contributor's link in a browser her device's cookie is in: the contributor's bench, and nothing of hers.
    const r = await b.call("/api/bench/next", { t: w.sam.token, queue: "topic" });
    assert.equal(r.status, 200);
    assert.equal(r.data.role, "contributor");
    assert.ok(!("asks" in r.data), "no word of her list");
    for (const path of ["/api/bench/links", "/api/bench/asks", "/api/bench/admin", "/api/bench/device"])
      assert.equal((await b.call(path, { t: w.sam.token, action: "list" })).status, 404, path);
    // Signed out, or run out past its 30 days: nothing with no link, and with her link the sign-in.
    for (const gone of [await signedIn(w.d1, w.owner, { id: "out234", out: T0 }),
                        await signedIn(w.d1, w.owner, { id: "old234", at: "2026-10-01T15:00:00.000Z" })]) {
      const g = w.browser();
      g.set(DEVICE_COOKIE, gone.token);
      for (const [path, body] of MINE) assert.equal((await g.call(path, body)).status, 404, `${gone.id}: ${path}`);
      assert.deepEqual([(await g.call("/api/bench/next", { t: w.owner.token, queue: "topic" })).status], [401], gone.id);
    }
    // Signed out from its own Devices menu, with no link, and its cookie kept anyway (copied before): nothing.
    const s = w.browser(), sel = await signedIn(w.d1, w.owner, { id: "sel234" });
    s.set(DEVICE_COOKIE, sel.token);
    assert.equal((await s.call("/api/bench/device", { action: "out", id: "sel234" })).data.self, true);
    assert.ok(!s.jar.has(DEVICE_COOKIE), "its cookie let go");
    s.set(DEVICE_COOKIE, sel.token);
    assert.equal((await s.call("/api/bench/next", { queue: "topic" })).status, 404, "signed out, its cookie opens nothing");
    // The link a device's cookie finds (device.js linkOf), read straight: her owner link while it is
    // on, and nothing for a link paused or turned off, or for a device row planted on a contributor's
    // link -- which no route makes, since a contributor always sends a token.
    const asking = token => new Request(SITE + "/api/bench/next", { method: "POST", headers: { Cookie: `${DEVICE_COOKIE}=${token}` } });
    const her = await signedIn(w.d1, w.owner, { id: "her234" });
    assert.equal((await linkOf(w.d1, w.env, asking(her.token), {}))?.id, "owner2");
    for (const state of ["paused", "off"]) {
      w.d1.sql.prepare(`UPDATE links SET state = '${state}' WHERE id = 'owner2'`).run();
      assert.equal(await linkOf(w.d1, w.env, asking(her.token), {}), null, `her link ${state}`);
    }
    w.d1.sql.prepare("UPDATE links SET state = 'active' WHERE id = 'owner2'").run();
    const planted = await signedIn(w.d1, w.sam, { id: "sam567" });
    assert.equal(await linkOf(w.d1, w.env, asking(planted.token), {}), null, "a contributor's link is never a cookie's");
    // Her link made again (bench_pull.py --owner-link turns the earlier one off): a device signed in
    // for the earlier link opens nothing, with no link or with the new one, until it signs in again.
    w.d1.sql.prepare("UPDATE links SET state = 'off' WHERE id = 'owner2'").run();
    const again = await addLink(w.d1, { id: "owner3", name: "You", role: "owner" });
    for (const [path, body] of MINE) assert.equal((await b.call(path, body)).status, 404, `link off: ${path}`);
    const n = await b.call("/api/bench/next", { t: again.token, queue: "topic" });
    assert.deepEqual([n.status, n.data], NOT_SIGNED);
    assert.equal((await b.call("/api/bench/next", { t: w.owner.token, queue: "topic" })).status, 404, "the old link is off");
  } finally { w.close(); }
});

test("a one-time link works once, within 15 minutes, and only in the browser that asked for it", async () => {
  const w = await world();
  try {
    const b = w.browser(FIREFOX);
    let r = await b.ask();
    assert.deepEqual([r.status, r.data], [200, { sent: true, minutes: 15 }]);
    assert.equal(w.box.mails.length, 1);
    assert.deepEqual(w.box.mails[0].to, [ADMIN_TEST_EMAIL], "to her address, from env alone");
    const token = w.lastLink();
    assert.ok(w.box.mails[0].html.includes(`href="https://graniterecord.org/bench#confirm=${token}"`));
    // Another browser holding her link, but not the cookie the link is bound to: refused, nothing spent.
    const other = w.browser(IPHONE);
    r = await other.confirm(token);
    assert.deepEqual([r.status, r.data, r.cookies], [409, { why: "elsewhere" }, []]);
    assert.equal(w.d1.rows("sign_ins")[0].used_at, null);
    // The browser that asked: signed in, its pending cookie let go, and her dashboard open there.
    r = await b.confirm(token);
    assert.deepEqual([r.status, r.data], [200, { signed: true, device: "Firefox on Windows" }]);
    assert.ok(b.jar.has(DEVICE_COOKIE) && !b.jar.has(ASK_COOKIE));
    assert.equal((await b.call("/api/bench/admin", { t: w.owner.token, action: "home" })).status, 200);
    assert.equal((await b.call("/api/bench/next", { t: w.owner.token, queue: "topic" })).data.role, "owner");
    assert.deepEqual((await other.call("/api/bench/next", { t: w.owner.token, queue: "topic" })).status, 401);
    // Once: pressed again, from this browser or the other, it is spent.
    for (const x of [b, other]) assert.deepEqual((await x.confirm(token)).data, { why: "used" });
    assert.equal(w.d1.rows("devices").length, 1, "one device, however often it is pressed");
    // Within 15 minutes: one opened at 14:59 signs in; one opened at 15:01 is refused, spending nothing.
    const c = w.browser(IPHONE);
    await c.ask();
    const soon = w.lastLink();
    w.later(14 * 60 + 59);
    assert.equal((await c.confirm(soon)).status, 200);
    const d = w.browser(IPHONE);
    await d.ask();
    const late = w.lastLink();
    w.later(15 * 60 + 1);
    assert.deepEqual((await d.confirm(late)).data, { why: "expired" });
    assert.equal(w.d1.rows("devices").length, 2);
    // A link the bench never sent, one cut short, and none: unknown, and nothing read but the one row.
    for (const t of ["Z".repeat(43), late.slice(1), undefined])
      assert.deepEqual((await d.confirm(t)).data, { why: "unknown" }, String(t));
    // And one of her one-time links is no other link's: a contributor's link is the same 404 as no bench.
    assert.equal((await d.call("/api/bench/device", { t: w.sam.token, action: "confirm", c: late })).status, 404);
  } finally { w.close(); }
});

test("a prefetch spends nothing: the link's token never reaches the bench, and only the button's POST spends it", async () => {
  const w = await world();
  try {
    const b = w.browser();
    await b.ask();
    const token = w.lastLink();
    const before = w.d1.prepared.length;
    // A mail scanner that opens the address asks for /bench: the token is after "#", which no request carries.
    const p = await w.call("/bench", null, { method: "GET" });
    assert.equal(p.status, 200);
    assert.ok(!p.text.includes(token));
    // A GET or a HEAD of the route, even with the token in its address: 405, and nothing read.
    for (const method of ["GET", "HEAD"])
      for (const q of ["", `?c=${token}`, `?action=confirm&c=${token}`]) {
        const res = await deviceFn({ env: w.env, request: new Request(`${SITE}/api/bench/device${q}`, { method }) });
        assert.deepEqual([res.status, res.headers.get("Allow")], [405, "POST"], `${method}${q}`);
      }
    assert.equal(w.d1.prepared.length, before, "nothing read or written");
    // A POST from somewhere other than the page, or another of her actions: nothing spent either.
    const cross = await deviceFn({ env: w.env, request: new Request(`${SITE}/api/bench/device`, { method: "POST",
      headers: { "Content-Type": "application/json", Origin: "https://evil.example", "Sec-Fetch-Site": "cross-site" },
      body: JSON.stringify({ t: w.owner.token, action: "confirm", c: token }) }) });
    assert.equal(cross.status, 403);
    // A scanner that presses the button has no pending cookie: refused, and the link not spent.
    assert.deepEqual((await w.browser().confirm(token)).data, { why: "elsewhere" });
    assert.equal(w.d1.rows("sign_ins")[0].used_at, null);
    assert.equal(w.d1.rows("devices").length, 0);
    // The button, in the browser that asked: signed in.
    assert.equal((await b.confirm(token)).status, 200);
  } finally { w.close(); }
});

test("a device signed out is refused: one, this one, every one with the links not spent, and one past 30 days", async () => {
  const w = await world();
  try {
    const t = w.owner.token;
    const a = await signedIn(w.d1, w.owner, { id: "dev234" });
    const s = await signedIn(w.d1, w.owner, { id: "saf567", browser: "Safari", os: "iPhone" });
    const c = await signedIn(w.d1, w.owner, { id: "chr892", browser: "Chrome", os: "Android" });
    const [A, S, C] = [a, s, c].map(x => { const b = w.browser(); b.set(DEVICE_COOKIE, x.token); return b; });
    // The menu: each by its browser and system, this one marked, and nothing else of it.
    let r = await A.call("/api/bench/device", { t, action: "list" });
    assert.deepEqual(r.data.devices.map(x => [x.id, x.label, !!x.this]).sort(),
                     [["chr892", "Chrome on Android", false], ["dev234", "Firefox on Windows", true],
                      ["saf567", "Safari on iPhone", false]]);
    assert.deepEqual(Object.keys(r.data.devices.find(x => x.this)).sort(),
                     ["expires_at", "id", "label", "last_at", "signed_in_at", "this"]);
    // Another one, from this one: refused at once, and the list as it now stands.
    r = await A.call("/api/bench/device", { t, action: "out", id: "saf567" });
    assert.deepEqual([r.status, r.data.changed, r.data.devices.map(x => x.id).sort()], [200, 1, ["chr892", "dev234"]]);
    assert.deepEqual(r.cookies, [], "this one's cookie kept");
    assert.deepEqual([(await S.call("/api/bench/next", { t, queue: "topic" })).status], [401]);
    // One not hers, signed out already, or no id: nothing changed.
    for (const id of ["saf567", "zzz999", "nope", undefined])
      assert.deepEqual([(r = await A.call("/api/bench/device", { t, action: "out", id })).status, r.data.changed], [409, 0], String(id));
    // This one: signed out, its cookie cleared, and refused -- by a browser that kept the cookie too.
    r = await A.call("/api/bench/device", { t, action: "out", id: "dev234" });
    assert.deepEqual([r.status, r.data], [200, { changed: 1, self: true, devices: [] }]);
    assert.ok(!A.jar.has(DEVICE_COOKIE));
    const kept = w.browser();
    kept.set(DEVICE_COOKIE, a.token);
    assert.equal((await kept.call("/api/bench/admin", { t, action: "home" })).status, 401);
    // Everywhere, from the last one: every device, and every one-time link of hers not spent.
    const e = w.browser(IPHONE);
    await e.ask();
    const pending = w.lastLink();
    r = await C.call("/api/bench/device", { t, action: "outall" });
    assert.deepEqual([r.status, r.data], [200, { changed: 1, self: true, devices: [] }]);
    assert.ok(!C.jar.has(DEVICE_COOKIE));
    assert.equal((await C.call("/api/bench/next", { t, queue: "topic" })).status, 401);
    assert.deepEqual((await e.confirm(pending)).data, { why: "expired" }, "the link asked before it, voided");
    // Past its 30 days: refused, though never signed out.
    const old = await signedIn(w.d1, w.owner, { id: "old234", at: "2026-10-01T00:00:00.000Z" });
    const O = w.browser();
    O.set(DEVICE_COOKIE, old.token);
    assert.equal((await O.call("/api/bench/next", { t, queue: "topic" })).status, 401);
    // What Activity keeps: what and which device, and the count of everywhere.
    const acts = w.d1.rows("activity").map(x => [x.actor, x.what, x.ref, x.n]);
    assert.deepEqual(acts.filter(x => /^device\.(out|outall)$/.test(x[1])),
                     [["owner", "device.out", "saf567", 0], ["owner", "device.out", "dev234", 0],
                      ["owner", "device.outall", "", 1]]);
  } finally { w.close(); }
});

test("a contributor's link is as it was: no cookie asked, no ADMIN_EMAIL needed; the manager's key the same", async () => {
  const w = await world({ email: null });
  try {
    const b = w.browser();
    const t = w.sam.token;
    let r = await b.call("/api/bench/next", { t, queue: "topic" });
    assert.equal(r.status, 200);
    const item = r.data.items[0];
    assert.equal((await b.call("/api/bench/hold", { t })).status, 200);
    r = await b.call("/api/bench/judge", { t, queue: "topic", ref: item.ref, answer: { answer: "yes" } });
    assert.equal(r.status, 200);
    w.later(2);
    assert.equal((await b.call("/api/bench/undo", { t, queue: "topic" })).data.undone, true);
    for (const path of ["/api/bench/links", "/api/bench/asks", "/api/bench/admin", "/api/bench/device"])
      assert.equal((await b.call(path, { t, action: "list" })).status, 404, `${path}: the same 404 as no bench`);
    assert.ok(w.d1.rows("judgments").length >= 1);
    assert.ok(!w.logs.lines.some(l => /device/.test(l)), "the gate read nothing of a contributor's but its role");
    // The manager's key is no link, and asks for no device and no ADMIN_EMAIL.
    const mk = await addManagerKey(w.d1);
    const res = await managerFn({ env: w.env, request: new Request(`${SITE}/api/bench/manager`, { method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${mk.key}` },
      body: JSON.stringify({ action: "inbox" }) }) });
    assert.equal(res.status, 200);
  } finally { w.close(); }
});

test("ADMIN_EMAIL not set, or not one address: nothing of hers opens, no email is sent, and nothing names an address", async () => {
  for (const email of [null, "", "  ", "not an address", "a@example.test, b@example.test", "<a@example.test>",
                       `${"a".repeat(250)}@example.test`]) {
    const w = await world({ email });
    try {
      const dev = await signedIn(w.d1, w.owner);
      const b = w.browser();
      b.set(DEVICE_COOKIE, dev.token);
      for (const [path, body] of HERS) {
        const r = await b.call(path, { t: w.owner.token, ...body });
        assert.deepEqual([r.status, r.data], SETUP, `${path} with ${JSON.stringify(email)}`);
      }
      for (const action of ["ask", "confirm", "list", "out", "outall"]) {
        const r = await b.call("/api/bench/device", { t: w.owner.token, action, c: "A".repeat(43), id: dev.id });
        assert.deepEqual([r.status, r.data], SETUP, action);
      }
      assert.deepEqual([w.box.asked, w.d1.rows("sign_ins").length], [[], 0]);
      assert.equal((await b.call("/api/bench/next", { t: w.sam.token, queue: "topic" })).status, 200, "a contributor's works");
      assert.ok(!w.seen.join("\n").includes("@"), "no address in any answer");
    } finally { w.close(); }
  }
  assert.equal(adminEmail({ ADMIN_EMAIL: ` ${ADMIN_TEST_EMAIL} ` }), ADMIN_TEST_EMAIL);
});

test("the cookies: HttpOnly, Secure, SameSite=Strict, the bench's own paths, 30 days and 15 minutes; no other route sets one", async () => {
  const w = await world();
  try {
    const b = w.browser();
    let r = await b.ask();
    const pending = b.jar.get(ASK_COOKIE).value;
    assert.match(pending, /^[A-Za-z0-9_-]{43}$/);
    assert.deepEqual(r.cookies, [`${ASK_COOKIE}=${pending}; Path=/api/bench/device; Max-Age=900; HttpOnly; Secure; SameSite=Strict`]);
    // Asked again from the same browser: the same pending cookie, which both links are bound to.
    r = await b.ask();
    assert.deepEqual(r.cookies, [`${ASK_COOKIE}=${pending}; Path=/api/bench/device; Max-Age=900; HttpOnly; Secure; SameSite=Strict`]);
    const rows = w.d1.rows("sign_ins");
    assert.equal(new Set(rows.map(x => x.pending_hash)).size, 1);
    r = await b.confirm(w.lastLink());
    const device = b.jar.get(DEVICE_COOKIE).value;
    assert.deepEqual(r.cookies, [
      `${DEVICE_COOKIE}=${device}; Path=/api/bench; Max-Age=2592000; HttpOnly; Secure; SameSite=Strict`,
      `${ASK_COOKIE}=; Path=/api/bench/device; Max-Age=0; HttpOnly; Secure; SameSite=Strict`]);
    assert.equal(2592000, 30 * 24 * 3600);
    // The device's cookie goes with every route of hers (its Path), and none of them sets a cookie.
    for (const [path, body] of HERS) {
      r = await b.call(path, { t: w.owner.token, ...body });
      assert.notEqual(r.status, 401, path);
      assert.deepEqual(r.cookies, [], path);
    }
    r = await b.call("/api/bench/device", { t: w.owner.token, action: "out", id: w.d1.rows("devices")[0].id });
    assert.deepEqual(r.cookies, [`${DEVICE_COOKIE}=; Path=/api/bench; Max-Age=0; HttpOnly; Secure; SameSite=Strict`]);
    // Its name begins __Secure-, which a browser keeps only from https and only with Secure.
    assert.ok(DEVICE_COOKIE.startsWith("__Secure-") && ASK_COOKIE.startsWith("__Secure-"));
    // What is kept of either: its SHA-256 alone.
    assert.ok(w.d1.everyCell().every(x => !x.includes(pending) && !x.includes(device)));
  } finally { w.close(); }
});

test("three an hour and ten a day for her link; past either, refused and said when, and no email sent", async () => {
  const w = await world();
  try {
    const b = w.browser();
    for (let i = 0; i < 3; i++) { assert.equal((await b.ask()).status, 200); w.later(1); }
    let r = await b.ask();
    assert.deepEqual([r.status, r.data], [429, { why: "hour", next: iso(Date.parse(T0) + 3600 * 1000) }]);
    assert.equal(w.box.mails.length, 3, "no email past the cap");
    // Twenty-one minutes apart, never more than three in an hour: ten in the day, and then no more.
    const w2 = await world();
    try {
      const c = w2.browser();
      for (let i = 0; i < 10; i++) { assert.equal((await c.ask()).status, 200, `ask ${i + 1}`); w2.later(21 * 60); }
      r = await c.ask();
      assert.deepEqual([r.status, r.data], [429, { why: "day", next: iso(Date.parse(T0) + 24 * 3600 * 1000) }]);
      assert.equal(w2.box.mails.length, 10);
    } finally { w2.close(); }
    // An email that could not be sent: counted all the same, said, and its link never usable.
    w.later(3600);
    w.box.status = 500;
    r = await b.ask();
    assert.deepEqual([r.status, r.data], [502, { why: "mail" }]);
    const row = w.d1.rows("sign_ins").at(-1);
    assert.equal(row.expires_at, row.asked_at);
    assert.ok(w.logs.lines.includes("bench device.mail.refused.500"));
  } finally { w.close(); }
});

test("no address in any answer, page, log line or row; a token kept as its hash alone; Activity says which device", async () => {
  const w = await world();
  try {
    const b = w.browser();
    await b.ask();
    const token = w.lastLink();
    await b.confirm(token);
    for (const [path, body] of HERS) await b.call(path, { t: w.owner.token, ...body });
    await b.call("/api/bench/device", { t: w.owner.token, action: "list" });
    await b.call("/bench", null, { method: "GET" });
    w.box.status = 422;
    w.later(60);
    await b.ask();
    await b.call("/api/bench/device", { t: w.owner.token, action: "outall" });
    const mail = w.box.mails[0];
    const everything = [...w.seen, ...w.logs.lines, ...w.d1.everyCell(), mail.subject, mail.text, mail.html].join("\n");
    assert.ok(!everything.includes(ADMIN_TEST_EMAIL), "her address, anywhere but the email's To");
    assert.doesNotMatch(everything, /@example\.test/);
    for (const line of w.logs.lines) assert.match(line, /^bench [A-Za-z0-9_.?-]+( \d+)?$/, line);
    assert.ok(w.d1.everyCell().every(x => !x.includes(token)), "the one-time link's token: its hash alone");
    assert.ok(w.d1.everyCell().every(x => !x.includes("Mozilla")), "the browser's own string is never kept");
    // Activity: what and which, and the device in words, never an address.
    const acts = (await activityList(w.d1)).rows.filter(x => x.what.startsWith("device."));
    assert.deepEqual(acts.map(x => [x.what, x.label]).reverse(),
                     [["device.ask", "Firefox on Windows"], ["device.in", "Firefox on Windows"], ["device.outall", ""]]);
  } finally { w.close(); }
});

test("the email: what it is for, the browser and when, 15 minutes, what to do if it was not her; no tracking", () => {
  const m = signInEmail({ origin: SITE, token: "T".repeat(43), browser: "Firefox", os: "Windows",
                          now: new Date("2026-12-05T18:30:00.000Z") });
  assert.equal(m.subject, "Confirm a device for your Granite Record dashboard");
  assert.match(m.text, /^Someone with your private link asked to open your Granite Record dashboard on a new device:\n/);
  assert.match(m.text, /\n {2}Firefox on Windows, at 1:30 p\.m\. on Saturday, December 5, 2026, New Hampshire time\n/);
  assert.match(m.text, /It works once, within 15 minutes\./);
  assert.match(m.text, /If it was not you, ignore this email: nothing of yours opens without it\./);
  assert.match(m.text, /\nhttps:\/\/graniterecord\.org\/bench#confirm=T{43}\n/);
  // Its links: the site, and the page that signs the device in, the token after "#"; its one
  // picture the follow emails' mark. Nothing in any of them says who opened it.
  assert.deepEqual([...m.html.matchAll(/href="([^"]+)"/g)].map(x => x[1]),
                   ["https://graniterecord.org/", `https://graniterecord.org/bench#confirm=${"T".repeat(43)}`]);
  assert.deepEqual([...m.html.matchAll(/<img src="([^"]+)"/g)].map(x => x[1]), ["https://graniterecord.org/mail-mark.png"]);
  assert.doesNotMatch(m.text + m.html, /\b(build|deploy|wrangler|worker|function|database|token|hash|cookie|API|D1)\b/i,
                      "no build words");
  assert.doesNotMatch(m.text + m.html, /[?&](utm_|ref=|id=)/, "no tracking");
});

test("a device in words: the browser's family and the system's, one word each, and nothing else of its string", () => {
  const cases = [
    [FIREFOX, "Firefox", "Windows"], [IPHONE, "Safari", "iPhone"],
    ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0", "Edge", "Windows"],
    ["Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36", "Chrome", "Android"],
    ["Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/26.0 Chrome/122.0.0.0 Mobile Safari/537.36", "Samsung Internet", "Android"],
    ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15", "Safari", "Mac"],
    ["Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Chrome", "ChromeOS"],
    ["Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0", "Firefox", "Linux"],
    ["curl/8.4.0", "Other", "Other"], ["", "Other", "Other"], [null, "Other", "Other"]];
  for (const [agent, browser, os] of cases) assert.deepEqual(families(agent), { browser, os }, String(agent));
  assert.deepEqual([deviceWords("Firefox", "Windows"), deviceWords("Other", "Windows"), deviceWords("Firefox", "Other"),
                    deviceWords("Other", "Other"), deviceWords("<b>", "Mac")],
                   ["Firefox on Windows", "A browser on Windows", "Firefox", "A browser", "A browser on Mac"]);
});

test("a database made before the sign-in's tables: her link refused, asking says not ready, a contributor's as it was", async () => {
  const w = await world({ before: true });
  try {
    assert.ok(!w.d1.tables().includes("devices") && !w.d1.tables().includes("sign_ins"));
    const b = w.browser();
    b.set(DEVICE_COOKIE, "A".repeat(43));
    for (const [path, body] of HERS)
      assert.deepEqual([(await b.call(path, { t: w.owner.token, ...body })).status], [401], path);
    for (const action of ["ask", "confirm"])
      assert.deepEqual((await b.call("/api/bench/device", { t: w.owner.token, action, c: "A".repeat(43) })).data,
                       { why: "unready" }, action);
    assert.equal(w.box.asked.length, 0, "no email");
    assert.equal((await b.call("/api/bench/next", { t: w.sam.token, queue: "topic" })).status, 200);
  } finally { w.close(); }
});

test("a GET answers 405 before anything is read, on every route of hers and on the sign-in's, as the night's probe holds", async () => {
  const w = await world();
  try {
    for (const path of [...HERS.map(([p]) => p), "/api/bench/device"]) {
      const before = w.d1.prepared.length;
      const r = await w.call(path, null, { method: "GET" });
      assert.deepEqual([r.status, r.text, r.headers.allow], [405, "POST only\n", "POST"], path);
      assert.equal(w.d1.prepared.length, before, `${path}: nothing read`);
    }
  } finally { w.close(); }
});
