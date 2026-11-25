# src/

All of Granite Record's code that is not an entry point. The scripts at the
repository root are what people, workflows and schedulers run by name;
everything they call is here.

```
(root)            entry points, config and docs; the day's files, untracked
_paths.py         puts every code folder on the import path
src/
  fetch/          asks other servers, one folder per whose server
    gc_web/       gc.nh.gov's web server; refusal.check() applies
    gc_db/        the General Court's SQL host
    youtube/      YouTube
    other/        anyone else
  parse/          decides the record from what is already on disk
  towns/          towns, districts, counties and their officials
  hearings/       proceedings, their recordings, timestamps and the scorer
  pages/          writes what a reader gets in site/, and the browser's files
    words/        the words the pages say, as JSON, for both languages
  checks/         looks at something and reports
    suite/        preflight's registry, runner and shared helpers
  lib/            the few modules every stage shares
  sources/        the state's sources, declared: nh.json, read by lib/sources.py
  ops/            keeps the site running: the bucket, the livestreams, the
                  reader reports, a session's first commands
corrections/      what a person corrects or adds to the record by hand
review/           a person's checks: the stopwatch times and the bench
records/          official lists and documents as published
collected/        what was gathered from outside sources, kept
generated/        what is computed ahead of time, kept
functions/        Cloudflare Pages Functions (must stay at the root)
workers/          Cloudflare Workers deployed on their own
watchers/         the General Court fetch lane
tests/            tests and their fixtures
```

`fetch/` asks other servers (one folder per whose server, because that
decides what can go wrong); `parse/` decides the record from what is on
disk; `towns/` builds the reference files for the places members are
elected from and the officials who govern them; `hearings/` finds and times
proceedings in their recordings; `pages/` writes what a reader gets in
`site/`; `checks/` looks and reports; `lib/` holds the few modules every
stage shares; `ops/` holds the tools the workflows, the morning triage and a
person run by path to keep the site running. Each folder's README says what
is in it, what runs it, and what does not belong there. `TWINS.md`, beside
this file, lists the rules written both in Python and in JavaScript, and the
check that holds each pair to one answer.

**The move is in stages.** Stage 0 made the code able to live here and moved
nothing. Stage 1 (7 October 2026) moved the 49 scripts nothing the night
touches -- the by-hand fetchers and probes, the reference builders, the UNH
work, the bench and the by-hand reports -- and retired `fetch_testimony.py`
to `obsolete/`, a folder of retired code deleted on 23 October 2026 (git
history keeps it). Stage 2 (7 October 2026) moved the 41 modules the night
imports but runs by no name: five of `lib/`'s six, the helpers of `parse/`,
`towns/`, `hearings/` and `pages/`, and `fetch_legislation.py` and
`fetch_rollcalls_db.py`, whose parsers night steps import. Stage 3 (7 October
2026) moved the 43 scripts `build_all` runs as steps: 15 to `parse/`,
`parse_districts` to `towns/`, 5 to `hearings/`, 14 to `pages/`, and its
network steps to `fetch/` (4 to `gc_web/`, 3 to `gc_db/` and
`fetch_channel_index` to `youtube/`). Stage 4 (7 October 2026) moved the 15
that the night, the weekly or the laptop's evening job runs by name:
`freeze_term` to `lib/`, `dayfiles_from_db` to `parse/`, `probe_alignment`
to `hearings/`, the night's and the weekly's fetchers to `fetch/gc_web/` and
`fetch/gc_db/` with `probe_db`, and `check_site`, `check_live` and
`gc_changes` to `checks/`, with `publish.bat`'s two lines. Stage 5 (8 October
2026) moved the front end, `bills.html`, `app.js`, `find.js` and `app.css`, to
`pages/` beside the builders that read and copy it, and `dom_stub.js` to
`tests/`. Stage 6, the root tidy (8 October 2026), moved `cloud.py`,
`livestreams.py`, `compile_reports.py`, `inventory.py` and `handoff.py` to
`ops/`, with the workflows' and the documents' commands, and the data git
keeps into five folders at the root (`corrections/`, `review/`, `records/`,
`collected/`, `generated/`; README.md's "What's where"). What is left at the
root is what something outside the repository names (below). Each stage moved a group of files without changing an import,
a build step or a lane line that names them; a command line a person types
names the path, and changed in the same commit.

## How a script here is run, and imports

Run a script from the repository root: `python3 src/parse/narrative.py`.
Names are unique across these folders, the root, `watchers/` and `tests/`,
and every import is by bare name: `_paths.py` puts each folder on the path,
so moving a file between folders changes no import. Every runnable script
starts, after its docstring, with the same five lines (`_paths.BOOTSTRAP`),
which find `_paths.py` above the script's own file and import it before any
other module of this project. Anything that starts a script as a process --
`build_all.py`'s steps, `nightly.py`, the laptop's evening job, the lane --
finds it by its bare name through `_paths.script`, so a lane line or a build
step never changes when a file moves.

The order the build runs things in is `build_all.py`'s `plan()`, not the
folder order: `python3 build_all.py --dry-run`.

## Where a new file goes

A script goes at the root only if something outside the repository has to
name it -- a workflow, Task Scheduler, a scheduled task, `publish.bat`, the
session's first commands -- or the person chose it. Everything else goes here:

- **A data source.** Its fetcher goes in `fetch/<whose server>/` and saves raw
  files; its reader goes in `parse/`, or in `towns/` if it is about a town,
  a district or a county. It gets one `Step()` in
  `build_all.plan()`, a `cloud_kit.json` entry if the night needs what it
  saved, and a piece in the state's declaration, `src/sources/nh.json`,
  which preflight holds to all of these. If it asks gc.nh.gov it calls
  `refusal.check()` straight after its arguments and the Host's
  `GC.begin()` on the next line (`src/lib/hosts.py`), and
  `refusal.note()` on a refusal it meets; if it asks
  `bill_status/legacy/bs2016/`, it takes `hosts.add_flag(ap)` and asks
  `GC.before()` before each request.
- **A build step.** `parse/` if it decides a fact, `hearings/` if it is about
  a proceeding or a recording, `pages/` if it writes what a reader gets.
- **A page.** `pages/build_<page>.py` on `shell.py`, plus a `Step()`.
- **A report.** `checks/`. A guard that must fail the night is a check in
  `preflight.py`.
- **Cloudflare code.** A request handler on graniterecord.org goes in
  `functions/api/`; anything deployed on its own goes in `workers/<name>/`.
- **A helper.** Beside its users; `lib/` only once several folders import it
  and it belongs to none of them.

Copy the bootstrap from any runnable script, give the file a name no other
code file has, and give it a version stamp, as the root's scripts have. A new folder under `src/` goes on
`_paths.SRC_DIRS` in the same commit: `CODE_DIRS`, which puts it on the
import path, and `SCRIPT_DIRS`, which the guards that read every script
read, are made from it.

## What preflight holds this to

`python3 preflight.py --code` fails when two code files share a name, when a
runnable script does not start with the bootstrap, when a script finds a
folder from its own `__file__` rather than `_paths.ROOT` or starts another by
a path it made rather than through `_paths.script`, when a `python3 -c` in
the code or the docs imports a module of ours before `_paths`, when a
command the code or the docs give names a script under `src/` without its
folder (`python3 x.py`, or a backticked `x.py --flag` in a document), when a name
`build_all`, the night, the lane, the evening job, a workflow or `publish.bat`
uses finds no file or two, when a file sits in the folder of a network it
does not ask (a `refusal.check()` outside `fetch/gc_web/`, the SQL host
outside `fetch/gc_db/`, yt-dlp outside `fetch/youtube/` but the night's
`ops/livestreams.py`, a request from any folder outside `fetch/` but one
from `checks/` to graniterecord.org and the livestreams'), and
when git cannot see a file of code. Asking nobody is the default: a new
folder outside `fetch/` is held to it the day it is listed.
