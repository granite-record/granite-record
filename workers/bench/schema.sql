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
-- finds the link a request carries in one indexed read.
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
