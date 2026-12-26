-- What the shared bench keeps, in a D1 database of its own (binding BENCH_DB),
-- apart from the reports and the follows.
--
-- Applied once to each database, by hand (README.md has the commands):
--   npx wrangler d1 execute graniterecord-bench --remote --file workers/bench/schema.sql
--   npx wrangler d1 execute graniterecord-bench-preview --remote --file workers/bench/schema.sql
-- IF NOT EXISTS throughout, so applying it again changes nothing.
--
-- WHAT IS KEPT ABOUT A PERSON: the name the owner gives a link, the day it was
-- made and the day it was last used. There is no column for an email address,
-- an IP address, a cookie, a device, a browser or a referrer, and adding one
-- is a decision about the page's promise ("nothing else about you is kept"),
-- not about this schema. A link's token is never kept: only its SHA-256, which
-- finds the link a request carries in one indexed read. The one exception is
-- the owner's own: ADMIN SIGN-IN, below, keeps of each device she signs in, and
-- of each passkey she adds, its browser's and system's family, for her Devices
-- menu (her decisions, 5 and 6 December 2026), and of no one else's.
--
-- WHAT IS ANSWERED BECOMES OPEN DATA, with no name on it: the owner merges an
-- answer into review/checked.jsonl (src/checks/bench_pull.py) under the
-- link's id, never its name.
--
-- Times are ISO 8601 UTC with milliseconds ("2026-11-20T19:04:12.345Z");
-- days are YYYY-MM-DD, UTC.

-- One link a person. The owner's own link (role 'owner') is made on the laptop
-- (bench_pull.py --owner-link); every other is made on the owner's Links page.
CREATE TABLE IF NOT EXISTS links (
  id          TEXT PRIMARY KEY,             -- six letters and digits: what the ledger names
  name        TEXT NOT NULL,                -- what the owner calls the link; never leaves here
  token_hash  TEXT NOT NULL UNIQUE,         -- SHA-256 of the link's token, hex
  role        TEXT NOT NULL CHECK (role IN ('owner', 'contributor')),
  queues      TEXT NOT NULL,                -- JSON array of the queues it may judge
  state       TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active', 'paused', 'off')),
  made_on     TEXT NOT NULL,                -- day
  last_on     TEXT,                         -- day it was last used
  daily_cap   INTEGER                       -- answers a day; NULL: no cap (the owner's)
);

-- A queue: what the page's chooser names, and how far along the whole of it
-- is -- its pool, and how many of the pool the ledger had judged when the
-- last pack or merge said so (`judged`, as of `as_of`). `options` is the list
-- a No may choose a better answer from (a topic), or NULL.
CREATE TABLE IF NOT EXISTS queues (
  queue    TEXT PRIMARY KEY,                -- timing, topic, tag
  label    TEXT NOT NULL,
  pool     INTEGER NOT NULL,
  judged   INTEGER NOT NULL,
  as_of    TEXT NOT NULL,
  options  TEXT,
  ord      INTEGER NOT NULL
);

-- A group of items worked through together: a tag's thirty, a term's topics,
-- a year's recordings.
CREATE TABLE IF NOT EXISTS groups (
  grp    TEXT PRIMARY KEY,
  queue  TEXT NOT NULL,
  label  TEXT NOT NULL,
  ord    INTEGER NOT NULL
);

-- What to judge, one row a question, loaded by a pack (src/checks/bench_pack.py).
-- SERVED ONCE: claimed by one statement (store.js claimOne) that holds it for
-- one link for ten minutes, renewed while the page is open; an answer marks
-- it judged in the same batch; 'elsewhere' is an item the owner judged on the
-- laptop after it was packed.
CREATE TABLE IF NOT EXISTS items (
  kind        TEXT NOT NULL,                -- the ledger's kind: timestamp, older, topic, tag
  key         TEXT NOT NULL,                -- the ledger's key
  queue       TEXT NOT NULL REFERENCES queues(queue),
  pack        TEXT NOT NULL,                -- the pack that loaded it
  grp         TEXT NOT NULL REFERENCES groups(grp),
  ord         INTEGER NOT NULL,             -- the order it is served in
  card        TEXT NOT NULL,                -- JSON: what the page draws
  shown       TEXT NOT NULL,                -- JSON: the item as the sampler drew it, kept in the ledger
  state       TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'judged', 'elsewhere')),
  held_by     TEXT REFERENCES links(id),
  held_until  TEXT,
  PRIMARY KEY (kind, key)
);
CREATE INDEX IF NOT EXISTS items_next ON items(state, queue, ord);
CREATE INDEX IF NOT EXISTS items_held ON items(held_by);
CREATE INDEX IF NOT EXISTS items_grp ON items(grp, state);

-- An item the owner has judged already, asked again of a contributor one time
-- in twenty-five, and never of a link that has answered it (calibration).
-- `hers` is which way she went: 'yes' (the site is right) or 'no'. Kept here
-- alone: a calibration answer is never merged into the ledger.
CREATE TABLE IF NOT EXISTS calib (
  kind   TEXT NOT NULL,
  key    TEXT NOT NULL,
  queue  TEXT NOT NULL REFERENCES queues(queue),
  card   TEXT NOT NULL,
  hers   TEXT NOT NULL CHECK (hers IN ('yes', 'no')),
  ord    INTEGER NOT NULL,
  PRIMARY KEY (kind, key)
);

-- A calibration item given to a link and not answered yet.
CREATE TABLE IF NOT EXISTS calib_holds (
  link        TEXT NOT NULL REFERENCES links(id),
  kind        TEXT NOT NULL,
  key         TEXT NOT NULL,
  held_until  TEXT NOT NULL,
  PRIMARY KEY (link, kind, key)
);

-- An answer, in the ledger's words: `verdict` (correct, wrong, unsure; yes,
-- no, unsure for a tag), `fields` (JSON: a time marked, a better topic) and
-- `note`, cleaned as the report box cleans a reader's words, with `hidden`
-- saying it carried characters that hide text, which were taken out (the
-- owner's merge screens it, as compile_reports.py screens a report); `side`
-- is which way it went for the agreement measure ('yes' the site is right,
-- 'no', 'unsure'). 'kept' until the owner merges it or it is taken back
-- ('undone').
CREATE TABLE IF NOT EXISTS judgments (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  kind     TEXT NOT NULL,
  key      TEXT NOT NULL,
  link     TEXT NOT NULL REFERENCES links(id),
  verdict  TEXT NOT NULL,
  fields   TEXT NOT NULL DEFAULT '{}',
  note     TEXT NOT NULL DEFAULT '',
  hidden   INTEGER NOT NULL DEFAULT 0,
  side     TEXT NOT NULL CHECK (side IN ('yes', 'no', 'unsure')),
  at       TEXT NOT NULL,
  calib    INTEGER NOT NULL DEFAULT 0,
  state    TEXT NOT NULL DEFAULT 'kept' CHECK (state IN ('kept', 'undone', 'merged'))
);
CREATE INDEX IF NOT EXISTS judgments_link ON judgments(link, id);
CREATE INDEX IF NOT EXISTS judgments_item ON judgments(kind, key);
CREATE INDEX IF NOT EXISTS judgments_state ON judgments(state);

-- A link's answers on a day, counted and raised in one statement: the daily cap.
CREATE TABLE IF NOT EXISTS link_days (
  link  TEXT NOT NULL REFERENCES links(id),
  day   TEXT NOT NULL,
  n     INTEGER NOT NULL,
  PRIMARY KEY (link, day)
);

-- THE OWNER'S LIST (23 November 2026): what waits on her word, on the Your
-- input tab that her own link alone opens (functions/api/bench/asks.js),
-- loaded by a pack (bench_pack.py --asks) from the list the manager keeps in
-- private/, and never part of the open data. Kept apart from judgments, so the
-- merge, the Links counts, undo, the daily cap, calibration and how far along
-- never read it. bench_pack.py writes these two statements into a pack as they
-- stand here, so that one wrangler command makes them on a database made
-- before them.
CREATE TABLE IF NOT EXISTS asks (
  key       TEXT PRIMARY KEY,             -- the list's key, kept when an entry is revised
  section   TEXT NOT NULL,                -- the id of the section it is listed under
  ord       INTEGER NOT NULL,             -- the order it is listed in: its section, then the list
  card      TEXT NOT NULL,                -- JSON: the entry as the page draws it
  pack      TEXT NOT NULL,                -- the pack that wrote it last
  state     TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'withdrawn')),
  added_on  TEXT NOT NULL                 -- day it was first asked
);
CREATE INDEX IF NOT EXISTS asks_open ON asks(state, ord);

-- Her answers, every one kept: the latest is the one the tab shows. A pull
-- (bench_pull.py --asks) appends each to private/asks/answers.jsonl once, and
-- then marks it pulled. `note` is cleaned as the report box cleans a reader's
-- words, several lines and 2,000 characters at most, with `hidden` saying it
-- carried characters that hide text, which were taken out.
CREATE TABLE IF NOT EXISTS ask_answers (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  key     TEXT NOT NULL REFERENCES asks(key),
  link    TEXT NOT NULL REFERENCES links(id),
  answer  TEXT NOT NULL CHECK (answer IN ('yes', 'no', 'unsure')),
  note    TEXT NOT NULL DEFAULT '',
  hidden  INTEGER NOT NULL DEFAULT 0,
  at      TEXT NOT NULL,
  pulled  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ask_answers_key ON ask_answers(key, id);
CREATE INDEX IF NOT EXISTS ask_answers_pulled ON ask_answers(pulled, id);

-- THE ADMIN DASHBOARD (5 December 2026): what her own link opens besides the
-- bench (functions/api/bench/admin.js), and the manager's key, with which the
-- laptop reads her input over the site itself and keeps the dashboard's
-- records (functions/api/bench/manager.js; bench_pull.py --asks, --send).
-- ADDITIVE: new tables only, IF NOT EXISTS throughout, and nothing above is
-- changed (links.role still allows only 'owner' and 'contributor'), so loading
-- this file again on a database made before them makes them and touches
-- nothing else. bench_pull.py --manager-key writes these statements into its
-- pack as they stand here. Every route that reads them treats a database made
-- before them as holding nothing yet.

-- The manager's key. Never the key: its SHA-256 alone, as a link's token is
-- kept. A new key's pack turns every earlier one off; she pauses, resumes or
-- turns it off on her Links page, and a key turned off stays off. `writes`
-- counts the day's writes (`writes_day`), raised and checked in the statement
-- that spends them: the key's daily cap.
CREATE TABLE IF NOT EXISTS manager_keys (
  id          TEXT PRIMARY KEY,             -- six letters and digits, as a link's id
  key_hash    TEXT NOT NULL UNIQUE,         -- SHA-256 of the key, hex
  state       TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active', 'paused', 'off')),
  made_on     TEXT NOT NULL,                -- day
  last_at     TEXT,                         -- the moment it was last used
  checked_at  TEXT,                         -- the moment it last asked for her input
  writes_day  TEXT,                         -- the day `writes` counts
  writes      INTEGER NOT NULL DEFAULT 0
);

-- Her messages: what she sends from the Message Claude box at the top of Your
-- input, anything that is not an answer to an entry. Cleaned as her notes are,
-- several lines and 2,000 characters at most, with `hidden` saying characters
-- that hide text were taken out.
CREATE TABLE IF NOT EXISTS messages (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  link    TEXT NOT NULL REFERENCES links(id),
  note    TEXT NOT NULL,
  hidden  INTEGER NOT NULL DEFAULT 0,
  at      TEXT NOT NULL
);

-- What became of each of her answers and messages: one row an item, made when
-- the manager's key first reads it (or replies to it). `status` is where it
-- stands (NULL: read, nothing said yet), `reply` what the manager wrote back.
-- An answer pulled before receipts existed has none, and reads as read at a
-- moment not kept.
CREATE TABLE IF NOT EXISTS receipts (
  kind       TEXT NOT NULL CHECK (kind IN ('answer', 'message')),
  ref        INTEGER NOT NULL,             -- ask_answers.id or messages.id
  read_at    TEXT NOT NULL,
  status     TEXT CHECK (status IN ('progress', 'done')),
  status_at  TEXT,
  reply      TEXT NOT NULL DEFAULT '',
  reply_at   TEXT,
  PRIMARY KEY (kind, ref)
);

-- THE DASHBOARD'S RECORDS: releases (Updates), the roadmap, and issues (Site).
-- Each is written whole by the manager's key from a file on the laptop
-- (private/admin/; bench_pull.py --send), so the laptop holds the source and
-- this is never the only copy. Words alone, drawn as plain text; an address
-- only where the page's LINK_RULE takes it. `digest` is the SHA-256 of the
-- record as it was sent, so a record sent again unchanged is not written again.
CREATE TABLE IF NOT EXISTS releases (
  key         TEXT PRIMARY KEY,
  state       TEXT NOT NULL CHECK (state IN ('waiting', 'live')),
  live_at     TEXT,                         -- the moment it went live; NULL while it waits
  title       TEXT NOT NULL,                -- its one-line summary
  readers     TEXT NOT NULL DEFAULT '[]',   -- JSON: "For readers", one line each
  pages       TEXT NOT NULL DEFAULT '[]',   -- JSON: [{label, url}], the pages to compare
  behind      TEXT NOT NULL DEFAULT '[]',   -- JSON: "Behind the scenes", one line each
  preview     TEXT NOT NULL DEFAULT '',     -- a waiting batch's preview address
  note        TEXT NOT NULL DEFAULT '',
  digest      TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS roadmap (
  key         TEXT PRIMARY KEY,
  lane        TEXT NOT NULL CHECK (lane IN ('now', 'next', 'later', 'parked')),
  ord         INTEGER NOT NULL,             -- its place in its lane, as the file lists it
  title       TEXT NOT NULL,
  status      TEXT NOT NULL CHECK (status IN ('planned', 'designing', 'building', 'testing', 'waiting', 'live')),
  aim         TEXT NOT NULL DEFAULT '',     -- the month aimed at, YYYY-MM, or ''
  was_aim     TEXT NOT NULL DEFAULT '',     -- the aim it slipped from, YYYY-MM, or ''
  slip_why    TEXT NOT NULL DEFAULT '',     -- why it slipped: said whenever was_aim is
  waits_on    TEXT NOT NULL DEFAULT '[]',   -- JSON: the keys of the entries of hers it waits on
  note        TEXT NOT NULL DEFAULT '',
  digest      TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS issues (
  key          TEXT PRIMARY KEY,
  status       TEXT NOT NULL CHECK (status IN ('watching', 'progress', 'fixed')),
  began_at     TEXT NOT NULL,               -- when readers began to see it
  ended_at     TEXT,                        -- when it was brought back; NULL while it is not
  title        TEXT NOT NULL,
  saw          TEXT NOT NULL DEFAULT '',    -- what readers saw
  why          TEXT NOT NULL DEFAULT '',
  back         TEXT NOT NULL DEFAULT '',    -- how it was brought back
  check_added  TEXT NOT NULL DEFAULT '',    -- the check added so it cannot happen again
  checks       TEXT NOT NULL DEFAULT '[]',  -- JSON: the health checks whose down periods it explains
  digest       TEXT NOT NULL,
  updated_at   TEXT NOT NULL
);

-- ACTIVITY: every change on the dashboard, with its moment -- her answers and
-- messages, a link made, paused, resumed, turned off or answers taken back, the
-- key switched, and each read, reply and record of the manager's key. What and
-- which, never the words: no note, no reply, no name (a link's is read from
-- links when the page draws it).
CREATE TABLE IF NOT EXISTS activity (
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  at     TEXT NOT NULL,
  actor  TEXT NOT NULL CHECK (actor IN ('owner', 'manager')),
  what   TEXT NOT NULL,                     -- a code: answer, message, link.pause, key.off, read, put.release...
  ref    TEXT NOT NULL DEFAULT '',          -- which: an entry's key, a link's or key's id, a record's key
  n      INTEGER NOT NULL DEFAULT 0         -- how many, where it counts
);

-- ADMIN SIGN-IN (5 December 2026; the design's D6, which the owner approved: "Yes, 30
-- days"; and the passkeys and codes of 6 December, below). Her dashboard opens only on a
-- device signed in to it -- by her link and an email, by a passkey, or by a code from a device
-- of hers signed in already -- so her link alone opens nothing of hers, and a device signed in
-- opens it with no link until it is signed out or runs out (workers/bench/device.js says how).
-- ADDITIVE, as the dashboard's tables are: new tables only, IF NOT EXISTS throughout, and
-- nothing above changed. On a database made before them her link reads as a device not signed
-- in, and nothing of hers opens until they are loaded.
--
-- HER DEVICES, AND NO ONE ELSE'S. These tables are the one place the bench keeps anything of a
-- device, and they keep it of her own alone: a contributor's link is never asked for a device
-- and never makes a row here. Of a device, its browser's family and its
-- system's, one word each from device.js's fixed lists ("Firefox", "Windows"; "Other" for
-- anything else), never the browser's own string; no address of any kind, no IP. Of a token
-- or a cookie, its SHA-256 alone. Her email address is not here: it is ADMIN_EMAIL, a secret
-- on the Pages project, and nothing writes it anywhere.

-- A one-time sign-in link: good once, for 15 minutes, and only in the browser that asked for
-- it, which carries a cookie whose hash is `pending_hash`. Counted for the cap, 3 an hour and
-- 10 a day for a link; one whose email could not be sent is counted all the same, and
-- unusable (`expires_at` = `asked_at`). Kept 90 days.
CREATE TABLE IF NOT EXISTS sign_ins (
  id            TEXT PRIMARY KEY,             -- six letters and digits
  link          TEXT NOT NULL REFERENCES links(id),
  token_hash    TEXT NOT NULL UNIQUE,         -- SHA-256 of the one-time link's token, hex
  pending_hash  TEXT NOT NULL,                -- SHA-256 of the asking browser's cookie, hex
  browser       TEXT NOT NULL,                -- the asking browser's family: Firefox, Chrome... or Other
  os            TEXT NOT NULL,                -- its system's family: Windows, Mac, iPhone... or Other
  asked_at      TEXT NOT NULL,
  expires_at    TEXT NOT NULL,
  used_at       TEXT                          -- the moment it signed a device in
);
CREATE INDEX IF NOT EXISTS sign_ins_link ON sign_ins(link, asked_at);

-- A device signed in, for 30 days from the moment it signed in, unless signed out sooner.
-- `last_at` is written at most every five minutes.
CREATE TABLE IF NOT EXISTS devices (
  id            TEXT PRIMARY KEY,             -- six letters and digits
  link          TEXT NOT NULL REFERENCES links(id),
  token_hash    TEXT NOT NULL UNIQUE,         -- SHA-256 of the device cookie's token, hex
  browser       TEXT NOT NULL,                -- as sign_ins.browser
  os            TEXT NOT NULL,                -- as sign_ins.os
  signed_in_at  TEXT NOT NULL,
  last_at       TEXT NOT NULL,
  expires_at    TEXT NOT NULL,
  out_at        TEXT                          -- the moment it was signed out
);
CREATE INDEX IF NOT EXISTS devices_link ON devices(link, out_at);

-- PASSKEYS AND CODES (6 December 2026; the owner: "a passkey alone signs a device in"): the two
-- ways a device signs in without her link (workers/bench/passkey.js and device.js). ADDITIVE, as
-- the tables above are: new tables only, IF NOT EXISTS, and nothing above changed, so loading
-- this file again by the commands at its top makes them and touches nothing else. On a database
-- made before them, adding a passkey, making a code and signing in by either answer "not ready",
-- and everything else is as it was. From a device not signed in, nothing is written here before a
-- passkey's signature or a code checks -- but a wrong code's count, while a code is live -- since
-- a challenge is stamped (stamp_key), not kept.

-- Her passkeys. Of each, what checks its signatures -- its credential id, its public key as a
-- JWK, its algorithm (-7 ES256, -257 RS256) and its sign count -- and, for her Devices menu, the
-- browser's and system's family it was added from, in device.js's words, and when it was added,
-- last used and removed. No name and no address: every passkey is made for one fixed user,
-- "granite-record-owner". One removed signs nothing in, and is kept 90 days.
CREATE TABLE IF NOT EXISTS passkeys (
  id             TEXT PRIMARY KEY,             -- six letters and digits
  credential_id  TEXT NOT NULL UNIQUE,         -- base64url, as the authenticator made it
  public_key     TEXT NOT NULL,                -- JSON: the public key, a JWK
  alg            INTEGER NOT NULL CHECK (alg IN (-7, -257)),
  sign_count     INTEGER NOT NULL DEFAULT 0,
  browser        TEXT NOT NULL,                -- as devices.browser, of the device it was added from
  os             TEXT NOT NULL,                -- as devices.os
  added_at       TEXT NOT NULL,
  last_at        TEXT,                         -- the moment it last signed a device in
  removed_at     TEXT
);

-- The key every challenge is stamped with (HMAC-SHA-256): made once, by her first "Add a
-- passkey", on a device signed in, and kept. One row.
CREATE TABLE IF NOT EXISTS stamp_key (
  id       INTEGER PRIMARY KEY CHECK (id = 1),
  secret   TEXT NOT NULL,                      -- 32 random bytes, base64url
  made_at  TEXT NOT NULL
);

-- A challenge spent: written only once its passkey's signature (to sign in), or its attestation
-- and her device signed in (to add one), have checked, in the batch that does what it was for,
-- so a challenge is used once. `ref` is what it made: the device it signed in, or the passkey it
-- added, each new to the one request that spent it, which is how what the batch keeps knows that
-- request was this one. Kept until the challenge's own expiry, five minutes after it was made.
CREATE TABLE IF NOT EXISTS spent_challenges (
  nonce       TEXT PRIMARY KEY,                -- the challenge's random part, base64url
  purpose     TEXT NOT NULL CHECK (purpose IN ('in', 'add')),
  ref         TEXT NOT NULL,                   -- a device's id ('in') or a passkey's ('add')
  expires_at  TEXT NOT NULL,
  spent_at    TEXT NOT NULL
);

-- A code from a device signed in ("Sign in another device"): eight digits, good once, for 10
-- minutes, kept as its SHA-256 alone. Counted for the cap, 5 an hour and 20 a day. `misses`
-- counts the wrong tries made while it was live, and at 5 every live code is voided
-- (`expires_at` = that moment). `made_by` is the device that made it, `used_by` the one it
-- signed in. Kept 90 days.
CREATE TABLE IF NOT EXISTS codes (
  id          TEXT PRIMARY KEY,                -- six letters and digits
  link        TEXT NOT NULL REFERENCES links(id),
  code_hash   TEXT NOT NULL UNIQUE,            -- SHA-256 of the eight digits, hex
  made_by     TEXT NOT NULL,                   -- a device's id
  made_at     TEXT NOT NULL,
  expires_at  TEXT NOT NULL,
  misses      INTEGER NOT NULL DEFAULT 0,
  used_at     TEXT,
  used_by     TEXT                             -- a device's id
);
CREATE INDEX IF NOT EXISTS codes_made ON codes(made_at);

-- THE WATCH (5 December 2026; the design's D5, which the owner approved): what the watch
-- Worker measures -- workers/watch/, a cron every five minutes, bound to this database alone
-- -- and her dashboard's Home and Site draw. ADDITIVE: new tables only, IF NOT EXISTS, and
-- nothing above changed; until a row is here the dashboard says "Not measured yet". Of
-- readers, counts alone: visits and page views a day, and how many follow bills. No address,
-- no person, and nothing a request carried but its HTTP status and how long it took.

-- One look at the site, every five minutes: the home page's and /build.json's status and how
-- long each took, the build /build.json names, and since when it has been the one published.
-- Kept 90 days.
CREATE TABLE IF NOT EXISTS watch_probes (
  at            TEXT PRIMARY KEY,             -- the run's scheduled moment, to the minute
  home_status   INTEGER NOT NULL,             -- the home page's HTTP status; 0 where none came
  home_ms       INTEGER,                      -- how long it took, in milliseconds
  build_status  INTEGER NOT NULL,             -- /build.json's
  build_ms      INTEGER,
  commit_sha    TEXT,                         -- the commit /build.json names (40 hex), or NULL
  built         TEXT,                         -- its "finished", as written there, or NULL
  since         TEXT                          -- when the watch first saw that commit published;
                                              -- NULL where it was published before the watch began
);

-- Healthchecks' checks, as a read-only key reads them every hour: each one's name and state.
CREATE TABLE IF NOT EXISTS watch_checks (
  key        TEXT PRIMARY KEY,                -- the check's unique_key, a read-only key's name for it
  label      TEXT NOT NULL,                   -- the check's name in Healthchecks, 100 characters at most
  status     TEXT NOT NULL,                   -- new, started, up, grace, down or paused (Healthchecks' words); other for anything else
  last_ping  TEXT,
  read_at    TEXT NOT NULL
);

-- Each check's changes between up and down (Healthchecks' "flips"). Kept 90 days.
CREATE TABLE IF NOT EXISTS watch_flips (
  check_key  TEXT NOT NULL,
  at         TEXT NOT NULL,
  up         INTEGER NOT NULL CHECK (up IN (0, 1)),
  PRIMARY KEY (check_key, at)
);

-- The nightly's runs on GitHub (nightly.yml), read every hour. Kept 90 days.
CREATE TABLE IF NOT EXISTS watch_nights (
  run_id      INTEGER PRIMARY KEY,
  title       TEXT NOT NULL,                  -- the run's name, as GitHub shows it
  event       TEXT NOT NULL,                  -- schedule, workflow_dispatch...
  branch      TEXT NOT NULL,
  status      TEXT NOT NULL,                  -- queued, in_progress, completed
  conclusion  TEXT,                           -- success, failure, cancelled... once completed
  started_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS watch_nights_started ON watch_nights(started_at);

-- A day, by New Hampshire's date: its visits and page views (Cloudflare Web Analytics, read
-- the next morning), and how many people followed bills when it was read that day. Counts
-- alone. Kept 400 days.
CREATE TABLE IF NOT EXISTS watch_days (
  day        TEXT PRIMARY KEY,                -- YYYY-MM-DD, New Hampshire's
  visits     INTEGER,
  views      INTEGER,
  followers  INTEGER,
  read_at    TEXT NOT NULL
);

-- A day's totals by where its visits came from (kind 'source': the referring site's host
-- without "www.", 'direct' where the browser named none, or 'other') and by the page viewed
-- (kind 'page': a public page's address on the site, or 'other'), read the next morning from
-- Cloudflare Web Analytics. Totals alone: a row says how many, and nothing of who, and no two
-- rows can be tied to one reader. Kept 400 days.
CREATE TABLE IF NOT EXISTS watch_reads (
  day     TEXT NOT NULL,                       -- YYYY-MM-DD, New Hampshire's
  kind    TEXT NOT NULL CHECK (kind IN ('source', 'page')),
  item    TEXT NOT NULL,
  visits  INTEGER NOT NULL,
  views   INTEGER NOT NULL,
  PRIMARY KEY (day, kind, item)
);

-- When each of the watch's reads last ran, whether it worked, and the last time it did: a
-- code alone, never a secret, an address or anything an answer said (checks, nights, visits,
-- reads, followers, prune; the look itself is watch_probes).
CREATE TABLE IF NOT EXISTS watch_tasks (
  task   TEXT PRIMARY KEY,
  at     TEXT NOT NULL,
  ok     INTEGER NOT NULL CHECK (ok IN (0, 1)),
  said   TEXT NOT NULL DEFAULT '',
  ok_at  TEXT
);
