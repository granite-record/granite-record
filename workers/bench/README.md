# workers/bench/

The shared bench: people the owner invites check the site's work one item at
a time from a private link -- whether a hearing starts and ends where the
site says, whether a bill's topic or tag is fair -- and their answers reach
`review/checked.jsonl` only through the owner's merge. Approved by the owner
on 17 November 2026 (the design's decisions 1 to 14 as recommended; 15: no
rate rule on the zone at first, the Functions' own limits only).

No Worker of its own: this folder holds the database's schema and the code
the Pages Functions share, outside `functions/` so that none of it can become
a route, as `workers/follow/`'s does.

- `schema.sql` -- the tables, and what each column keeps.
- `store.js` -- every database call: a link found by its token's hash, an
  item claimed in one statement and held, an answer kept with its item marked
  judged in one batch, undo, the daily cap, calibration, how far along, the
  owner's Links page, and her Your input list.
- `common.js` -- the switch, the address and origin rules, reading a body,
  answering (the page's own rules for scripts and frames among them) and the
  log, which is a code and a count and nothing else.
- `view.js` -- what the page is told after each call: an item as `{ ref,
  queue, card }`, never its key (which says, of a tag, how the rule attached
  it) or whether it is a calibration item.
- `admin.js` -- the admin dashboard's calls (5 December 2026): the manager's
  key, her messages and what became of each item of hers, the dashboard's
  records, Home, and the log of changes.
- `device.js` -- her device's sign-in (5 December 2026): the gate every
  route her link uses asks, the one-time link and its email, the cookies, the
  Devices menu, and the code one device of hers makes to sign in another
  (6 December).
- `passkey.js` -- her passkeys (6 December 2026): WebAuthn checked by hand,
  with no package -- a CBOR reader, a COSE key made a JWK, the stamped
  challenge and every check of a passkey made and of one used -- and the
  notice each one added sends her.
- `page.js` -- the page itself, which `functions/bench.js` answers: the
  judging bench for a contributor's link, the admin dashboard for hers.

## The routes

Every one answers 404 until `BENCH_DB` is bound in `wrangler.toml` for the
environment, and only at its own address on the site's own names:

| route | what |
|---|---|
| `GET /bench` | the page (`functions/bench.js`) |
| `POST /api/bench/next` | what this link holds, two at most, and how far along |
| `POST /api/bench/judge` | an answer, kept; the next items |
| `POST /api/bench/undo` | the latest answer back, while not merged |
| `POST /api/bench/hold` | the open page's items held ten more minutes |
| `POST /api/bench/links` | the owner's Links menu: list, make, pause, resume, take back, turn off; the manager's key paused, resumed or turned off |
| `POST /api/bench/asks` | the owner's Your input tab: her list, her answer to one entry, a message to the manager |
| `POST /api/bench/admin` | the owner's dashboard: Home, Updates, Roadmap, Site, Activity (reads alone); readers' reports on Site, read from `functions/api/report.js`'s own database and copied nowhere |
| `POST /api/bench/device` | the owner's device: a one-time link by email, the button that signs the device in, and her Devices menu -- a code for another device, and her passkeys (*Her device*, below) |
| `POST /api/bench/signin` | a device signed in without her link: by one of her passkeys, or by a code (*Her device*, below) |
| `POST /api/bench/manager` | the laptop's reader, with the manager's key: no page's route (below) |

Each post but the manager's is JSON of at most 4 KiB (8 KiB to
`/api/bench/asks`, for a note of 2,000 characters, and 16 KiB to
`/api/bench/device` and `/api/bench/signin`, for a passkey's) from the site's
own page (its Origin, and Sec-Fetch-Site where the browser sends it),
carrying the token from after "#" in the link -- or, from her device signed
in, none at all. A wrong token, or a link turned off, is one indexed read and
the same 404 as no bench at all; so is any link but hers on `links`, `asks`,
`admin` and `device`. Her own link answers on every route it uses only from a
device she has signed in (*Her device*): 401 `{ why: "device" }` from any
other, and 503 `{ why: "setup" }` everywhere while the `ADMIN_EMAIL` secret
is not set. `/api/bench/manager` is the other way
round: a request that says it came from a page is refused, and the key
travels in a header (*The manager's key*).

## What it keeps

Of a person: the name the owner gives the link, the day it was made and the
day it was last used. No email, IP address, cookie, device or referrer; the
token itself is never kept, only its SHA-256. An answer is kept with the
link's id, and goes into the public ledger under that id, never the name,
once the owner approves it on the laptop (`src/checks/bench_pull.py`).

The one exception is the owner's own (her decisions, 5 and 6 December 2026):
of each device she signs in (`sign_ins` and `devices`), its browser's family
and its system's, a word each from `device.js`'s fixed lists, and when it was
asked, signed in, last used and signed out, with its cookie's and its
one-time link's tokens as their SHA-256; of each passkey she adds
(`passkeys`), what checks its signatures -- its credential id, its public
key, its algorithm and its sign count -- with the browser's and system's
family it was added from and when it was added, last used and removed; and of
each code (`codes`), its SHA-256 alone, which of her devices made it and
which it signed in, and when. Never the browser's own string, never a name or
an address (every passkey is made for one fixed user, `granite-record-owner`),
and never anything of a contributor's.

The dashboard's tables keep the owner's own input and the manager's work, and
nothing about anyone else: her messages, and for each answer and message of
hers when the manager read it, where it stands and the reply (`receipts`);
the releases, roadmap items and issues the manager writes; the manager's key
as its SHA-256 alone; and a log of changes that says what was done and to
which, never the words (`activity`). Of readers, Home and Site show counts
alone -- how many follow bills -- and never who.

On the device, the page keeps the token in the browser's own storage
(`localStorage`, under `gr.bench`), so `/bench` alone opens the bench again
there, until the link is turned off (the bench then answers 404 and the page
forgets it) or "Forget this link on this device" is pressed. A token in the
address always replaces the kept one. Nothing new is kept on the server. Her
own device holds one cookie besides, the bench's (*Her device*), which the
page's script cannot read.

## The limits

Each a guess of the design's, written once in `store.js`: an item held ten
minutes, renewed every two while the page is open (`HOLD_MS`); two held at
once (`HELD_MOST`); 500 answers a day for a contributor's link
(`DAILY_CAP`, counted and raised in one statement); one answer a second
(`GAP_MS`); notes of 280 characters (`NOTE_MOST`); one item in 25 a
contributor is given is one the owner judged already (`CALIB_EVERY`), never
one that link has answered, and its answer is never merged.

## What is asked: a pack

`python3 src/checks/bench_pack.py --preview` (or without `--preview` for
production's) draws what contributors are asked next from `review.py`'s own
pools -- hearing timings a year a group, placed topics a term a group, a
tag's single-bill samples a tag a group -- leaving out every key the ledger
holds and every key an earlier pack for that database holds, with the
owner's own judgments for calibration. It writes
`reports/bench/packs/<preview|production>/<date>.sql` and prints the one
wrangler command that loads it; the owner runs that.

A later pack is served after every earlier one: its items and groups are
numbered from a million times the packs already in that folder (`ord`), and
calibration keeps its own order. `--queues tag,topic` draws only those
queues, `--groups-of tag=all` (or a number) sets one queue's groups in place
of `--groups`, and `--pools DIR` and `--ledger FILE` read the pools and a
copy of the ledger from elsewhere, so a pack can be drawn in a scratch tree
with nothing written in `review/`.

## What was answered: the merge

`python3 src/checks/bench_pull.py` (the owner's, on the laptop) pulls every
answer not merged yet, screens every note with `compile_reports.screen`
(a contributor's note is untrusted, like a reader's report; one it holds is
not printed or merged, and `--show ID` prints its words for her), and
prints each link's answers, its agreement with hers on calibration items,
and any clash with an answer of hers. `--approve <name or id>` appends that
link's answers to `review/checked.jsonl` through `review.record`, as
`"by": "link:<id>"` (hers as `"hand"`), each once, and marks them merged;
only production's. `--withdraw <id>` is one appended line every reader
honours. `--owner-link` makes her own link, shown once.

## Your input

The owner's own tab (23 November 2026), beside Judge and Links and shown to
her link alone: what waits on her word -- a change in the update waiting
for her, a design waiting for her choice, a decision, a step only she can
take -- grouped by section, with the number waiting beside the tab's name.
An entry shows what it is, where to look, the question and the entry's own
answers; she chooses one, adds a note of up to 2,000 characters if she
likes, and saves. Her latest answer is shown, and every one is kept. A
contributor's link sees no tab, is told nothing of the list, and is answered
404 by `/api/bench/asks`.

The list is the manager's, kept in `private/asks/asks.json` (never in the
repository), and is loaded by a pack:

    python3 src/checks/bench_pack.py --asks private/asks/asks.json --only-asks --preview

which refuses a list that breaks a rule of its format, naming the entry and
the field, and otherwise writes the list's two tables where a database lacks
them, each entry (a revised one keeps its key and her answers) and each
withdrawal; she runs the wrangler command it prints. `--asks` beside a draw
puts the list in that pack instead. Two tables of their own, `asks` and
`ask_answers`, keep the list and her answers: nothing else here reads them,
and her notes never reach `review/checked.jsonl` or the open data. Her
answers, and her messages from the Message Claude box at the top of the tab,
come back to the laptop with

    python3 src/checks/bench_pull.py --asks            # or with --preview

which reads them over the site with the manager's key (below), appends each
not read yet to `private/asks/answers.jsonl` once (the entry's title, the
words of the button she chose, her note), prints them, and only then marks
them read, each once the file holds it; her page then shows each item's
trail: sent, read by Claude and when, in progress or done, and the reply. An
item numbered as one the file already holds for another (a database made
again) stops the pull with nothing written. `--asks --wrangler` reads the
database through wrangler instead, for when the site cannot answer;
`--rows FILE` reads answers from a file and is a look: nothing appended,
nothing marked. A pull that finishes writes `private/asks/last_pull.txt`, the
moment in UTC to the minute (`2026-12-05T05:58Z`).

A message's line in `answers.jsonl` has an answer's fields, so one reader
reads both:

    {"id": "m12", "key": "message", "title": "Message to Claude", "answer": "message",
     "words": "Message", "note": "her words", "at": "2026-12-05T04:00:00.000Z",
     "db": "graniterecord-bench"}

Its id is "m" and the message's number, which no answer's id (a number) can
be; the file's highest of each, for its database, is where the next read
starts.

## The admin dashboard

What her own link opens (the design's D1 to D9 but D4, answered 5 December
2026): six tabs -- Home, Your input, Updates, Roadmap, Visitors and Site -- and a menu
of Judging (the bench, as it was), Links (her links, and the manager's key
with its switch), Devices (the devices she has signed in, *Her device*) and
Activity (every change, hers and the manager's, newest first: what and which,
never the words). On a phone, one column and a bar of
the six tabs at the foot; on a desktop, a rail at the left and Home as a
grid. Times are Eastern. A contributor's link opens the judging bench alone,
as before, and is told nothing of any of it.

Home is drawn from the bench's own tables: what waits on her and the first
three, when Claude last read her input (from the receipts) and last looked for
it, her items in progress and done, the open issues, the latest update and
one waiting, the next night (`NIGHT_CRON`, which preflight holds to
`workers/night-timer/`'s cron), and how many follow bills (a count from the
follow database, where it is bound). The rest is what the watch measured
(`workers/watch/`, every five minutes, into this database's `watch_*` tables;
`admin.js`'s `watchView` reads them): on Home, up or down at the last look,
the build last published and since when, the last night on `main`, and
visits a day with their 90-day line; on Visitors (a tab of their own since
26 December 2026), the same line, visits and page views by week, the
followers' month, and the sources, pages and bills most read; on Site, uptime
over 30 and 90 days, each health check and its down periods, the nightly's
last 14 runs, and when each of the watch's reads last
worked. Each says "Not measured yet", never a number, until the watch has
written its row, and four say so still because nothing measures them: when
the bills were last refreshed, the most-read pages, reader reports waiting,
and the files deployed.

Everything either of them writes -- her notes and messages, the manager's
replies and records -- is drawn as plain text (`esc()`), and a link only
where the page's own rule (`LINK_RULE`) takes the address.

## Her device

Her dashboard opens only on a device she has signed in (the design's D6;
her answers of 5 December 2026, "Yes, 30 days", and 6 December, "a passkey
alone signs a device in"; `device.js` and `passkey.js`), three ways: by her
link and an email, by one of her passkeys, or by a code from another of her
devices. Every route her link uses -- `next`, `judge`, `undo`, `hold`,
`links`, `asks` and `admin` -- asks for the device straight after the link is
found, before anything of hers is read or touched. The link is the token's
where one is sent, right or wrong; with none, it is the owner link her
device's cookie is bound to, where the device is signed in and the link is
on (`device.js` `linkOf`). So her link alone opens nothing of hers; a device
signed in opens her dashboard with no link at all; and a device signed out,
run out past its 30 days, or bound to a link turned off opens nothing. A new
link of hers (`python3 src/checks/bench_pull.py --owner-link`) means signing
each device in again. A contributor's link is never asked, and the manager's
key is not a link: it can make no code, add no passkey and sign nothing in.

1. **Confirm this device.** A device not signed in shows her that button
   and nothing else of hers. Pressing it posts `ask`: a one-time link goes
   to `ADMIN_EMAIL` through the follow feature's mail path
   (`workers/follow/mail.js`, Resend), and this browser is given a pending
   cookie, which the link is bound to.
2. **The email.** Plain and short, in the follow emails' frame: what it is
   for, the browser and system that asked and when, that it works once
   within 15 minutes, and what to do if it was not her (make a new link,
   which turns the old one off). Its one link is
   `https://graniterecord.org/bench#confirm=<token>`: the token after "#",
   which no request carries.
3. **Sign in.** That address opens the page with one button, and the page
   asks the bench nothing until it is pressed, so a mail scanner that opens
   the link spends nothing. The button posts `confirm`, which spends the
   link once, within 15 minutes, from the browser holding the pending
   cookie, and gives the device its cookie for 30 days.

| action | answers |
|---|---|
| `ask` | 200 `{ sent, minutes }` and the pending cookie; 429 `{ why: "hour" \| "day", next }` past 3 an hour or 10 a day for her link, with no email sent; 502 `{ why: "mail" }` where the email could not be sent (counted all the same, and its link unusable); 409 `{ why: "unready" }` before the tables |
| `confirm`, `c` | 200 `{ signed, device }` and the device's cookie; 409 `{ why: "unknown" \| "used" \| "expired" \| "elsewhere" }`, each spending nothing |
| `list` | her devices signed in: each as `Firefox on Windows`, when it signed in, when it was last used, until when, and which is this one |
| `out`, `id` | one signed out (this one's cookie cleared where it is this one); 409 for one not hers or out already |
| `outall` | every one, this one with them, and every one-time link and code not yet used; her passkeys stay |
| `code` | "Sign in another device": 200 `{ code, expires, now, minutes }`, eight digits good once for 10 minutes; 429 `{ why: "hour" \| "day", next }` past 5 an hour or 20 a day |
| `passkey.options` | what this browser is asked to make a passkey with: 200 `{ options }`, its challenge bound to this device |
| `passkey.add`, `id`, `clientData`, `attestation` | the passkey kept, once every check holds and its notice has gone to `ADMIN_EMAIL`: 200 `{ added, passkeys }`; 409 `{ why: "passkey" }` where a check refuses it (the log says which); 429 `{ why: "hour" \| "day", next }` past 5 an hour or 10 a day; 502 `{ why: "mail" }` where the notice could not be sent, and nothing kept |
| `passkey.remove`, `id` | one removed: it signs nothing in again, and the devices it signed in stay signed in until signed out |

`ask` and `confirm` need her link's token; every other action needs this
device signed in too, and the code's and passkeys' answer 409 `{ why:
"unready" }` on a database made before their tables.

**Her passkeys.** Added from Devices on a device already signed in: the
bench hands the browser a challenge bound to that device, the browser makes a
passkey with the device's own lock (Face ID, a fingerprint, the screen lock),
and `passkey.js` checks what it made -- the challenge, the origin (exactly the
page's own), the relying party's hash, the user-present, user-verified and
attested-data flags, and the key (ES256 or RS256; attestation "none", so any
format, its statement not read). A notice goes to `ADMIN_EMAIL` before the
passkey is kept: what was added, from which browser and system, when, and "if
it was not you, remove it in Devices and sign out everywhere". Afterwards,
"Sign in with a passkey" on `/bench` asks `/api/bench/signin` for a challenge
and the browser offers her passkeys; the bench checks the same and the
signature, refuses a passkey removed and a sign count that did not grow, and
signs the device in as a confirmed link does. A challenge is stamped, not
kept -- `1.<purpose>.<device>.<expiry>.<nonce>.<HMAC>`, under a key the
bench makes on her first "Add a passkey" -- and good for 5 minutes, and
spent by a row written only after every check, so it works once and nothing a
device not signed in sends writes a row. The relying party is `BENCH_RP_ID`
where it is set, else the address's host without "www.", so a passkey made on
`graniterecord.org` is that address's, and a preview's address needs its own.

**Her codes.** "Sign in another device" in Devices shows eight digits, as
`4821 7730`, with the time it has left. On the other device, "Sign in with a
code" on `/bench` takes them, once, within 10 minutes. A code is kept as its
SHA-256 alone; five wrong tries, counted across every live code, void them
all; and a try while none is live writes nothing. After a code, where the
browser can make a passkey with the device's own lock, the page offers "Add a
passkey for this device" once.

| `/api/bench/signin` action | answers |
|---|---|
| `options` | 200 `{ options }`: a challenge for any passkey of hers, written nowhere; 409 `{ why: "none" }` before she has added one |
| `passkey`, `id`, `clientData`, `authData`, `sig`, `userHandle` | 200 `{ signed, device }` and the device's cookie; 401 `{ why: "passkey" }` where any check refuses it, with nothing written |
| `code`, `code` | 200 `{ signed, device }` and the device's cookie; 401 `{ why: "code" }` for one wrong, spent, run out or voided; 400 `{ why: "bad" }` for anything not eight digits |

It finds no link by a token or a cookie: a device it signs in is bound to her
active owner link (the newest, where there are several). Without
`ADMIN_EMAIL`, or with no owner link on, every action answers 503 `{ why:
"setup" }`; before the tables, 409 `{ why: "unready" }`.

The cookies are the bench's own and the page's script never reads them:
`__Secure-bench-device` on `Path=/api/bench` for 30 days, and the pending
`__Secure-bench-ask` on `Path=/api/bench/device` for 15 minutes, each
HttpOnly, Secure and SameSite=Strict. "Sign out everywhere" signs every
device out and voids every one-time link and code not yet used; her passkeys
stay until she removes them, and its question says so. Activity records
"asked to sign in", "signed in" (by which way), "signed out", "made a sign-in
code", and a passkey added or removed, with which device, never an address.
One-time links, codes, passkeys removed, and devices signed out or run out,
are deleted after 90 days.

`ADMIN_EMAIL` is a secret on the Pages project, read from env alone: it is in
no file here, no answer, no page and no log line, and no test holds a real
one (`admin@example.test`). Without it, or with anything but one address in
it, every route of hers answers 503 `{ why: "setup" }` and her page says
device sign-in needs the secret, naming no address: nothing of hers opens.

**Going live, in this order** (the person's steps; the assistant runs no
wrangler):

1. Load the schema again on each database, which makes whichever of its
   tables are not there yet -- `sign_ins` and `devices`; the passkeys' and
   codes', `passkeys`, `stamp_key`, `spent_challenges` and `codes`; and the
   watch's -- and changes nothing else:

       npx wrangler d1 execute graniterecord-bench-preview --remote --file workers/bench/schema.sql
       npx wrangler d1 execute graniterecord-bench --remote --file workers/bench/schema.sql

2. Set the secret, for Production and for Preview, typing the address at the
   prompt so it is in no command line or history:

       npx wrangler pages secret put ADMIN_EMAIL --project-name graniterecord
       npx wrangler pages secret put ADMIN_EMAIL --project-name graniterecord --env preview

3. Then deploy. Deployed before the secret, her dashboard says the secret is
   missing and opens nothing of hers until it is set; before the schema, her
   link reads as a device not signed in, and asking says it is not ready;
   before the passkeys' and codes' tables, everything else is as it was, and
   adding a passkey, making a code and signing in by either say not ready.

## The manager's key

The laptop reads her input, and keeps the dashboard's records, with a key of
its own rather than wrangler and a Cloudflare login (the design's D3):

    python3 src/checks/bench_pull.py --manager-key     # or with --preview

makes one -- 43 characters of `secrets.token_urlsafe`, as a link's token --
and writes it to `private/asks/manager.key` (`manager-preview.key` for the
preview) and nowhere else: it is never printed, and a file already there is
never written over. Its SHA-256 goes into a pack,
`reports/bench/packs/<preview|production>/<date>-manager-key-<id>.sql`, with
the dashboard's tables as `schema.sql` makes them (IF NOT EXISTS: loading it
on a database made before them makes them, and changes nothing else), every
earlier key turned off, and a line of the log; the owner loads its
`.load.sql` copy with the wrangler command it prints. `manager_keys` keeps
the hash, never the key.

The key travels in one header, `Authorization: Bearer <key>`, never in an
address (so no log of one holds it) or a body, and only to
`https://graniterecord.org` or a preview of it,
`https://<name>.graniterecord.pages.dev` (`--base`); the reader follows no
redirect, which would carry the header on. The owner pauses, resumes or turns
it off from her Links menu; one turned off stays off, and a new one is made
on the laptop.

`POST /api/bench/manager`, a JSON body of at most 256 KiB, `{ action, ... }`:

| action | body | answers |
|---|---|---|
| `inbox` | `after: {answer, message}` | her answers and messages numbered after the cursor, and any not read yet whatever their number, each with its trail (`unread`, `read_at`, `status`, `reply`); `more` past 200 of a kind; `now` |
| `read` | `answers: [id]`, `messages: [id]` | each not read yet given a receipt, now (an answer marked pulled too); `marked: {answers, messages}` |
| `reply` | `kind` (`answer`/`message`), `id`, `status` (`progress`/`done`), `reply` | either or both, shown under the item on her page; 409 for an item not there |
| `put` | `kind` (`release`/`roadmap`/`issue`), `records: [...]` (50 at most) | each record checked whole and written only where it changed: `written`, `same`; a refusal names the record (`at`) and the field |
| `prune` | `kind`, `keep: [key]` (1,000 at most) | every record of the kind not named removed: `removed` |
| `look` | | every record, as the dashboard holds them |

Refused: an unknown key, or none, 401; a key paused or turned off, 403 `{ why:
"paused" | "off" }`; a request with an Origin or a Sec-Fetch-Site (a page's),
403; a body not JSON or too long, 400; past the key's 2,000 writes a day
(each `read`, `reply`, `prune`, and a `put` of n records 1 + n), 429. Every
read and write goes into the log as a code and a count.

What the key cannot do, by having no way to: answer or change an entry of
hers, make or change a link, send an email, approve anything, or read
anything of a contributor's. It is no link's token, so her page's routes do
not know it, and it knows no route but its own.

On the laptop (`src/checks/bench_pull.py`, standard library only):

| command | what |
|---|---|
| `--asks` | her new input, read, appended to `answers.jsonl` and marked read |
| `--brief` | the same, for the reminder at the start of each of the assistant's turns: at most ten short lines within about five seconds, and exit 0 whatever happens |
| `--send` | `private/admin/`'s records, to the dashboard (below) |
| `--look` | the dashboard's records, as the site holds them |
| `--reply ID --status progress\|done --text "..."` | an item's status and the reply she reads under it: ID an answer's number, or `m` and a message's |
| `--manager-key` | a new key and its pack |

## The dashboard's records: `private/admin/`

Updates, Roadmap and Site are drawn from records the manager writes on the
laptop, in `private/admin/` (never in the repository), and sends with
`python3 src/checks/bench_pull.py --send`. Each file is a JSON list of records and the whole
list of its kind: each record is written where it changed, and every record of
the kind the file does not name is removed, so a file holding `[]` empties its
kind; a file not there leaves its kind as it is. A record the site refuses
stops the send, naming the file, the record and the field, with nothing of
that kind removed. Every record has a `key`: 3 to 60 small letters, digits and
hyphens, its own within the file. A field not listed is refused, so a
misspelt one is said rather than dropped. A moment is UTC,
`2026-12-04T17:21:00Z`; a month is `2027-01`; an address is one the page's
`LINK_RULE` takes (https on the site, a preview of it, or claude.ai). One
line of text runs whitespace together; text of several lines keeps its
breaks.

`releases.json`, the Updates tab, one record a release:

| field | what |
|---|---|
| `state` | `waiting` (for her word) or `live` |
| `live_at` | the moment it went live: required when live, none while waiting |
| `title` | one line, 160 at most; required |
| `readers` | what changed for readers: a list of 20 lines at most, 400 each |
| `pages` | pages to compare: a list of 12 at most, each `{label, url}` |
| `behind` | behind the scenes: a list of 30 lines at most, 400 each |
| `preview` | the preview's address, for one waiting |
| `note` | one line, 300 at most |

`roadmap.json`, the Roadmap tab:

| field | what |
|---|---|
| `lane` | `now`, `next`, `later` or `parked` (ideas parked, at the foot) |
| `ord` | its place in the lane, a whole number from 0 to 100,000 |
| `title` | one line, 160 at most; required |
| `status` | `planned`, `designing`, `building`, `testing`, `waiting` (on her) or `live` |
| `aim` | the month it is aimed at |
| `was_aim`, `slip_why` | the month it was aimed at before, and why it slipped: both or neither |
| `waits_on` | the keys of entries on her Your input tab it waits on, 12 at most |
| `note` | one line, 400 at most |

`issues.json`, the Site tab:

| field | what |
|---|---|
| `status` | `watching`, `progress` (a fix in progress) or `fixed` |
| `began_at`, `ended_at` | moments; `ended_at` required when fixed |
| `title` | one line, 160 at most; required |
| `saw` | what readers saw: text, 1,200 at most |
| `why` | why: text, 1,200 at most |
| `back` | how it came back, or is coming back: text, 1,200 at most |
| `check_added` | the check added so it cannot happen again: one line, 400 at most |
| `checks` | the health checks whose down periods it explains: 8 names at most, 80 each |

## The database

Two, made by the owner, never by an assistant or the night:

    npx wrangler d1 create graniterecord-bench-preview
    npx wrangler d1 create graniterecord-bench
    npx wrangler d1 execute graniterecord-bench-preview --remote --file workers/bench/schema.sql
    npx wrangler d1 execute graniterecord-bench --remote --file workers/bench/schema.sql

Applying the schema again changes nothing (IF NOT EXISTS throughout), and
the dashboard's tables are new tables alone, so a database made before them
takes them from the schema, or from a key's pack, with nothing else changed.

Run by: nothing on its own. Tested by `tests/bench/` (`node --test
tests/bench/index.js`), on the follow tests' fake D1 with this schema;
preflight's `_bench_tests` runs them. The laptop's reader is tested against
the route itself, answering over a pipe (`tests/bench/manager_pipe.js`), by
preflight's `_bench_reader`, `_bench_reader_brief`, `_bench_manager_key` and
`_bench_send`. Her device's sign-in is held by `_bench_sign_in_holds`: the
gate's place in each of her routes, the sign-in route's finding no link, the
terms (30 days, 15 minutes, 3 an hour, 10 a day; a code's 10 minutes, 5 an
hour, 20 a day and 5 tries; a challenge's 5 minutes, and 5 passkeys an hour
and 10 a day), the cookies' flags, no `ADMIN_EMAIL` in any `wrangler.toml`,
and one named test in `tests/bench/device.test.js`, `passkey.test.js` (real
ES256 and RS256 keys) or `dashboard_page.test.js` for each promise above.
