# Reporting a security issue

Email **contact@graniterecord.org**. Please do not open a public issue for
anything that looks exploitable.

Tell us what you found, how to reproduce it, and what you think it lets someone
do. You will get an acknowledgement. This is a small project run by one person,
so the honest answer on timing is days rather than hours.

You are welcome to look. Nothing here is a trap, and the surface is small
enough to read in an afternoon.

## What the surface actually is

**graniterecord.org is files on a CDN.** Every page a reader asks for was built
ahead of time by the scripts in this repository. There is no application
server, no database any page waits on, and no login, session or cookie for a
reader. The one cookie this code sets is the owner's own, on a device she has
signed in to her bench dashboard (below).

What arrives is not quite byte-for-byte what the build produced, which is worth
knowing before you go looking for the difference. The pages link Public Sans,
Source Serif 4 and IBM Plex Mono from Google's font CDN, so every view fetches
a stylesheet and the faces from there; nothing is self-hosted. And Cloudflare rewrites the HTML
on the way out — the analytics beacon `/about` describes, and an email
obfuscation pass that replaces every `mailto` with a hex string salted per
request, which is why a contact address on the page only resolves once a
Cloudflare script has run. Those two are dashboard switches rather than
anything this repository emits, and `src/checks/check_live.py` reports both.

**In this project's own code there are seven exceptions**, and each says so
in its own header or README:

- `functions/api/report.js`, the endpoint behind the "report a problem" box
  on bill, member and committee pages, and behind the box on a page in
  another language that reports a mistake in its translation (since 24
  October 2026; it takes a report only from a page the site built in that
  language). It is write-only, it is on no page's critical path, and when it
  is down the box falls back to an email link. It has been red-teamed once,
  and the seven real defects that turned up are listed in the file's header
  — knowing what was already wrong is more useful than a claim that nothing
  is.
- **Email following**, live on graniterecord.org since 23 October 2026: the
  endpoints under `functions/api/follow/` (sign up, confirm, manage,
  unsubscribe, the count, the mail provider's bounce webhook) and the sender
  Worker in `workers/follow/`, on one database. It is the only code here
  that keeps a reader's email address, and it keeps it sealed;
  `workers/follow/README.md` says how, and what each endpoint answers.
- `workers/night-timer/`, a Worker with no address that starts the nightly
  build on GitHub at its hour. It answers no request and stores nothing.
- `workers/live/`, a Worker with no address whose cron, every two minutes,
  asks YouTube's Data API which House and Senate streams are live and keeps
  that day's list in a private R2 bucket for the Live Now page. It answers no
  request, keeps nothing a reader gives it, and deletes what YouTube gave it
  after 30 days. Its one switch, `control.json` in that bucket, is written
  only by a person; the Worker reads it and never writes it. Its reader of
  the General Court's public SQL database, built and not yet switched on, is
  SELECT only, with the login the General Court publishes, through a small
  TDS client (`tds.js`) that refuses any host but the loopback address
  outside production, and stops before the login if the server asks for
  encryption, which a Worker cannot carry.
- `functions/api/live/`, three read-only Pages Functions. Two serve what the
  live Worker wrote: `/api/live/votes/<date>` (the public, provisional live
  votes file) and `/api/live/streams` (Live Now's own data, with no CORS
  header). The third, `/api/live/picture/<video>`, passes on YouTube's still
  of a stream on that day's list, and of no other video. They can read the bucket and nothing else -- `_store.js` hands
  them `get` and `head` alone -- and every other object in it, the switch
  and the Worker's state among them, is unreachable from them.
- **The shared bench** (approved 17 November 2026), where people the owner
  invites check the site's work one item at a time: the page
  `functions/bench.js` (`/bench`), the endpoints under `functions/api/bench/`
  (next, judge, undo, hold, and the owner's links, her list of what waits
  on her word, her dashboard, her devices, and the sign-in by her passkey or
  a code), and `workers/bench/`, its
  database's schema and the code they share, on a D1 database of its own. It
  is reached only through a private link the owner sends, whose token travels
  after "#" and in request bodies, never in an address; it keeps of a person
  the name the owner gives the link and the day it was last used; and it
  answers 404 everywhere until that database is bound. The owner's
  dashboard (5 December 2026) opens only on a device she has signed in, one
  of three ways: by her link and a one-time link sent to an address held as
  a secret on the Pages project (`ADMIN_EMAIL`, never in the repository),
  good once, for 15 minutes, and only in the browser that asked, three an
  hour and ten a day at most; by one of her passkeys (6 December 2026),
  WebAuthn checked by hand in `workers/bench/passkey.js` -- the origin, the
  relying party, user presence and verification, the signature and the sign
  count -- against a challenge stamped with an HMAC and spent once, each
  passkey's addition sent to that address as a notice before it is kept; or
  by an eight-digit code one of her signed-in devices made, good once for 10
  minutes, kept as its SHA-256, and voided with every other live code after
  five wrong tries. The device then holds an HttpOnly, Secure,
  SameSite=Strict cookie on `/api/bench` for 30 days; the bench keeps its
  SHA-256 and the browser's and system's family, a word each, for her
  Devices menu, and no address. Her link alone opens nothing of hers; a
  device opens it only while it is signed in and its link is on; and without
  the secret nothing of hers opens or signs in at all. One endpoint there,
  `/api/bench/manager` (5 December 2026), is no page's: the laptop reads the
  owner's input and writes her dashboard's records through it with a key of
  its own, sent in an `Authorization` header and kept as its SHA-256 alone.
  It refuses any request that says it came from a page, cannot answer for
  her, make or change a link, send an email or read anything of a
  contributor's, spends at most 2,000 writes a day, and the owner turns it
  off from her Links menu.
  `workers/bench/README.md` says what it keeps and what each part does.
- `workers/watch/` (5 December 2026), a Worker with no address whose cron,
  every five minutes, loads the home page and `/build.json` as anyone could
  and pings its own Healthchecks check; every hour it reads Healthchecks'
  checks and the nightly's runs on GitHub, and every morning the day
  before's visits and page views from Cloudflare Web Analytics and the
  follower count `/api/follow/count` already publishes, for the owner's
  dashboard. It answers no request, is bound to the bench's database and no
  other, keeps of readers counts alone, and deletes its looks after 90 days.
  Its three keys and its check's ping address are secrets on the Worker,
  each sent to its own host alone. Each key is made to read and nothing
  more, as `workers/watch/README.md` says how, and a Healthchecks key that
  could change the checks is refused.

If you are looking for something to attack, it is the first two, and the
bench once its database is bound.

## Things that look like bugs and are not

Worth saying in advance, so you do not spend an evening on them:

- **Nearly every POST to `/api/report` answers `204`.** Success, a duplicate, a
  rejected field, a honeypot hit — the same empty response. That is
  deliberate, so that a script learns nothing from the difference. It does
  mean you cannot tell from outside whether your report was stored. The two
  exceptions are a well-formed report that could not be kept: `503` when the
  database could not keep it, and `429` when the day's ceiling had already
  been reached. Each makes the box on the page offer the reader the email
  address instead of thanking them, and each tells a sender only that storage
  is down or that the day is full.
- **A well-formed `POST /api/follow/signup` answers `202` whatever the
  address**, and in the same time: the confirmation is sent after the answer,
  so neither the answer nor its timing says whether an address is already
  signed up.
- **The database credentials for the General Court's SQL host are public.** The
  General Court publishes them at gc.nh.gov/downloads. They are not ours and
  they are not a leak.
- **`site/_headers` sets `Access-Control-Allow-Origin: *` on the JSON and CSV.**
  That is on purpose: the published record is meant to be readable from another
  origin. It is not set site-wide: `src/pages/build_pages.py` writes it for
  the bill index under `/idx/`, the roster, the roll calls and the downloads
  under `/data/`, and nothing else.
- **Legislators' contact details are published.** Those are official addresses
  the members themselves list as official. Members of the public who submit
  testimony are never named — testimony appears as counts only.

## What we would consider serious

- Anything that lets someone write to the site, the deployment, or the report
  database.
- Anything that de-anonymises a reader — of the site, or of a submitted report.
  The report schema has no column for an address, a cookie, a session or a
  name, and `about.html` promises that. A way around it is a real finding.
- Anything that reads a follower's address or what they follow, sends mail
  to an address that never confirmed, or lets one reader's link change
  another reader's follows.
- A way into the owner's bench dashboard without both her link and a device
  she confirmed by email, or a way to make the bench send its sign-in email
  anywhere but her own address.
- A way to get the project's fetching to hammer the General Court. Their
  firewall has blocked this address twice already, and the cost of a third
  block falls on a Clerk's office as much as on us. Every script that asks
  gc.nh.gov, but `netcheck.py`, which a person runs to diagnose a refusal,
  consults `refusal.py`'s record before its first request and records a
  refusal it meets, and the fetch lane, the pipeline's General
  Court steps and the nightly do not ask while one is on file; a way past
  that, or a way to make two fetches run at once, is a real finding.
- A credential or key findable in the repository or its history. `preflight.py`
  has three checks aimed at this — one for key shapes in tracked files, one for
  the contact address, and one that every commit is authored by the project
  address — and if you get past them, that is worth knowing.

## What is out of scope

Wrong data. A bill with the wrong committee, a misattributed vote, a timestamp
that lands in the wrong place — those are not security issues, they are the
thing this project is for, and the report box on the page is the right route.
They are taken just as seriously; they simply go somewhere else.
