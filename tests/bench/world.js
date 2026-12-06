// A bench to test on: the fake D1 of tests/follow/ with the bench's own schema
// (workers/bench/schema.sql), a small pack of each kind of card, links, and the
// owner's list for her Your input tab (and a database made before its tables).
// Every token is made at run time and lives only in memory.

import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { FakeD1 } from "../follow/fake_d1.js";
import { hashToken } from "../../workers/follow/address.js";
import { newToken } from "../../workers/bench/store.js";

export const SCHEMA = fileURLToPath(new URL("../../workers/bench/schema.sql", import.meta.url));
export const SITE = "https://graniterecord.org";
export const T0 = "2026-11-20T15:00:00.000Z";

export const TOPICS = ["Education - General", "Employment", "Police", "Miscellaneous"];
const CLAIMS = { yes: "correct", no: "wrong", unsure: "unsure" };
const TAGS = { yes: "yes", no: "no", unsure: "unsure" };

export function momentCard(bill, at, end) {
  const step = (field, t) => ({ field, at: t, label: field === "end" ? "the end" : "the start",
    q: field === "end" ? `Does ${bill} end at {t}?` : `Does the chair open ${bill} at {t}?`,
    mark: field === "end" ? "Mark end" : "Mark start", lost: "Can’t find it",
    find: `Play or skip to where ${bill} really ${field === "end" ? "ends" : "starts"}, then mark it. The site said {t}.` });
  return { type: "moment", head: `${bill} · public hearing`, meta: "Election Law · 3 February 2026",
           title: "a title", what: "hearing", player: { host: "youtube", id: "VIDEO000001" },
           steps: end === null ? [step("start", at)] : [step("start", at), step("end", end)], words: CLAIMS };
}

export function topicCard(bill, claim) {
  return { type: "claim", head: `${bill} · 2023-2024`, title: "relative to a thing.", what: "topic",
           label: "The drafters’ analysis", body: "This bill does a thing.", q: "Is {claim} a fair topic for it?",
           claim, words: CLAIMS,
           better: { field: "better_topic", label: "A better topic? (if you know one)",
                     none: "Leave it — just say No", from: "The site’s own list of topics." } };
}

export function tagCard(bill, tag) {
  return { type: "claim", head: `${bill} · 2025-2026`, title: "relative to care.", what: "tag",
           label: "The drafters’ analysis", body: "This bill does a thing.", q: "Is this bill about {claim}?",
           claim: tag, def: "Bills about it.", words: TAGS };
}

// A pack: three queues; two groups of timings, one of topics, one of tags;
// and calibration items the owner judged.
export async function loadPack(d1, { timings = 6, topics = 4, tags = 3, calib = 3 } = {}) {
  const run = (sql, ...a) => d1.sql.prepare(sql).run(...a);
  run("INSERT INTO queues (queue, label, pool, judged, as_of, options, ord) VALUES (?, ?, ?, ?, ?, ?, ?)",
      "timing", "Hearing times", 12545, 34, T0, null, 0);
  run("INSERT INTO queues (queue, label, pool, judged, as_of, options, ord) VALUES (?, ?, ?, ?, ?, ?, ?)",
      "topic", "Topics", 31449, 44, T0, JSON.stringify(TOPICS), 1);
  run("INSERT INTO queues (queue, label, pool, judged, as_of, options, ord) VALUES (?, ?, ?, ?, ?, ?, ?)",
      "tag", "Tags", 1994, 18, T0, null, 2);
  for (const [grp, queue, label, ord] of [["timing|2026", "timing", "2026 recordings", 0],
                                          ["timing|2025", "timing", "2025 recordings", 1],
                                          ["topic|2023-2024", "topic", "Bills of 2023-2024", 0],
                                          ["tag|medicaid", "tag", "Medicaid and public assistance", 0]])
    run("INSERT INTO groups (grp, queue, label, ord) VALUES (?, ?, ?, ?)", grp, queue, label, ord);
  const add = (kind, key, queue, grp, ord, card, shown) =>
    run("INSERT INTO items (kind, key, queue, pack, grp, ord, card, shown) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        kind, key, queue, "2026-11-19", grp, ord, JSON.stringify(card), JSON.stringify(shown));
  for (let i = 0; i < timings; i++) {
    const grp = i < timings / 2 ? "timing|2026" : "timing|2025";
    add(i < timings / 2 ? "timestamp" : "timestamp", `VID${i}|HB${100 + i}|public hearing`, "timing", grp,
        i, momentCard(`HB ${100 + i}`, 600 + i, i % 2 ? null : 900 + i),
        { video_id: `VID${i}`, bill: `HB${100 + i}`, proceeding: "public hearing", start: 600 + i });
  }
  for (let i = 0; i < topics; i++)
    add("topic", `topic|2023-2024|HB${200 + i}`, "topic", "topic|2023-2024", i,
        topicCard(`HB ${200 + i}`, "Education - General"), { bill: `HB${200 + i}`, topic: "Education - General" });
  for (let i = 0; i < tags; i++)
    add("tag", `tag|medicaid|title|2025-2026/SB${300 + i}`, "tag", "tag|medicaid", i,
        tagCard(`SB ${300 + i}`, "Medicaid and public assistance"), { bill: `SB${300 + i}`, hard: false });
  for (let i = 0; i < calib; i++)
    run("INSERT INTO calib (kind, key, queue, card, hers, ord) VALUES (?, ?, ?, ?, ?, ?)",
        "topic", `topic|2021-2022|HB${900 + i}`, "topic", JSON.stringify(topicCard(`HB ${900 + i}`, "Police")),
        i % 2 ? "no" : "yes", i);
}

// A link straight into the table, as bench_pull.py --owner-link writes the
// owner's: { id, token, ...row }.
export async function addLink(d1, { id, name = "Sam", role = "contributor", queues = ["timing", "topic", "tag"],
                                    state = "active", cap = 500 } = {}) {
  const token = newToken();
  d1.sql.prepare("INSERT INTO links (id, name, token_hash, role, queues, state, made_on, daily_cap) " +
                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
    .run(id, name, await hashToken(token), role, JSON.stringify(queues), state, "2026-11-19",
         role === "owner" ? null : cap);
  return { id, token, name, role, queues, state, daily_cap: role === "owner" ? null : cap };
}

export function makeBench() {
  return new FakeD1(SCHEMA);
}

// THE OWNER'S LIST, as a pack loads it (bench_pack.py --asks): a card is the entry as the
// page draws it, with its section's label.
export function askCard({ section = "In the update waiting for your word", title = "Navigation in two rows",
                          what = "Each section's pages now sit in a second row.\n\nOn a phone the row scrolls.",
                          where = [{ label: "The home page on the preview", url: "https://dry-run.graniterecord.pages.dev/" }],
                          question = "Does the new navigation read right on a computer and on a phone?",
                          answers = { yes: "Looks right", no: "Needs changes", unsure: "Let’s discuss" },
                          recommended = "yes", added = "2026-11-23" } = {}) {
  return { section, title, what, where, question, answers, recommended, added };
}

// Entries straight into the table: [{ key, section, ord, card, state }].
export function loadAsks(d1, entries) {
  entries.forEach((e, i) => d1.sql.prepare(
    "INSERT INTO asks (key, section, ord, card, pack, state, added_on) VALUES (?, ?, ?, ?, ?, ?, ?)")
    .run(e.key, e.section || "release", e.ord ?? i, JSON.stringify(e.card || askCard()), "2026-11-23-asks",
         e.state || "open", "2026-11-23"));
}

// A bench whose database was made before the tables a part of the schema makes: the schema
// cut where that part's header begins. The admin sign-in's tables are added back unless they are
// what is cut (signIn false): every route her link uses asks for her device, so what such a bench
// tests is the part cut away, not the gate (device.test.js holds a bench before the sign-in).
const SIGN_IN = "-- ADMIN SIGN-IN", AFTER_SIGN_IN = "-- THE WATCH";
function benchCutAt(marker, what, { signIn = true } = {}) {
  const text = readFileSync(SCHEMA, "utf8");
  const cut = text.indexOf(marker);
  if (cut < 0) throw new Error(`schema.sql no longer marks where ${what} begins`);
  const from = text.indexOf(SIGN_IN), to = text.indexOf(AFTER_SIGN_IN);
  if (from < 0 || to < from) throw new Error("schema.sql no longer marks where the admin sign-in begins and ends");
  const dir = mkdtempSync(join(tmpdir(), "gr-bench-"));
  const path = join(dir, "schema-before.sql");
  writeFileSync(path, text.slice(0, cut) + (signIn && from >= cut ? "\n" + text.slice(from, to) : ""));
  try {
    return new FakeD1(path);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

// Before the asks tables were: as the preview's and production's databases stood until a
// pack brought the list.
export function benchBeforeAsks() {
  return benchCutAt("-- THE OWNER'S LIST", "the owner's list");
}

// Before the admin dashboard's tables (5 December 2026): her list and the bench, and no key,
// message, receipt, record or activity, as production's stands until the key's pack is loaded.
export function benchBeforeDashboard() {
  return benchCutAt("-- THE ADMIN DASHBOARD", "the admin dashboard");
}

// Before the admin sign-in's tables (5 December 2026): the dashboard's, and no one-time link or
// device, as a database stands until the sign-in's schema is loaded.
export function benchBeforeSignIn() {
  return benchCutAt(SIGN_IN, "the admin sign-in", { signIn: false });
}

// Before the passkeys' and codes' tables (6 December 2026): the one-time link and the devices, and
// no passkey, challenge, stamp key or code, as a database stands until that part of the schema is
// loaded. The watch's tables, which follow it, are cut with it; nothing these tests ask reads them.
export function benchBeforePasskeys() {
  return benchCutAt("-- PASSKEYS AND CODES", "the passkeys and codes");
}

// HER ADMIN ADDRESS, made up: what every test gives env.ADMIN_EMAIL. The real one is a secret
// on the Pages project, and in no file here.
export const ADMIN_TEST_EMAIL = "admin@example.test";

// A DEVICE SIGNED IN with a link, straight into its table as a confirmed one-time link leaves it
// (workers/bench/device.js): { id, token, cookie }, the token made at run time and kept in memory
// alone, and cookie the request header a browser holding it sends.
export async function signedIn(d1, link, { id = "dev234", browser = "Firefox", os = "Windows", at: when = T0,
                                           days = 30, out = null } = {}) {
  const token = newToken();
  const expires = new Date(new Date(when).getTime() + days * 86400000).toISOString();
  d1.sql.prepare("INSERT INTO devices (id, link, token_hash, browser, os, signed_in_at, last_at, expires_at, out_at) " +
                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)")
    .run(id, link.id, await hashToken(token), browser, os, when, when, expires, out);
  return { id, token, cookie: `__Secure-bench-device=${token}` };
}

// THE MANAGER'S KEY straight into its table, as bench_pull.py --manager-key's pack writes it:
// { id, key }, the key made at run time and kept in memory alone.
export async function addManagerKey(d1, { id = "key234", state = "active", made_on = "2026-11-20" } = {}) {
  const key = newToken();
  d1.sql.prepare("INSERT INTO manager_keys (id, key_hash, state, made_on) VALUES (?, ?, ?, ?)")
    .run(id, await hashToken(key), state, made_on);
  return { id, key };
}

export const at = (s, base = T0) => new Date(new Date(base).getTime() + s * 1000);
