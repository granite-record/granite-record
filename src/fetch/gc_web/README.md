# src/fetch/gc_web/

Every script here sends requests to gc.nh.gov, whose firewall has blocked
this address twice; another block costs days and an email to a Clerk's
office. Nothing here runs without the person's say-so, and never two at
once: look at `archive/.lock` and `logs/gc_lane.log` first
(`watchers/README.md`). Every script calls `refusal.check()` straight after
parsing its arguments, and preflight fails if one does not or if a script
outside this folder does. Every script records a refusal it meets with
`refusal.note()` and stops with status 2, and preflight fails one that calls
`refusal.check()` and never `refusal.note()`. `bill_status/legacy/bs2016/`
(`fetch_archive_bills`, `resolve_members`) is the path IT asked be requested
lightly on session days.

Every request waits at least 10 seconds after the one before it, the
weekly's two committee lists 5 (the owner's pace, 25 November 2026;
`src/lib/hosts.py`'s floor). So a script here sleeps only seconds the Host
has floored -- `time.sleep(GC.wait(use, a.delay))` where the pace table
names it, `time.sleep(GC.pause(seconds))` where it keeps its own -- reads
its `--delay` with `type=GC.seconds()`, which raises a smaller number to
the floor and says so, and pauses before every request that follows
another, a retry and the first document after a list among them. preflight
reads the first two off every script it finds by the address it asks, and
that it pauses at all (`_host_pace_floor`), and drives each script on fake
answers for the third (`_host_pace_driven`).

Run by: the night (`snapshot_gencourt`, `fetch_lsrs`,
`fetch_calendar_archive --listing`, and since 16 November 2026
`fetch_calendar_archive --night` for the documents the list names and the kit
lacks, and `fetch_committee_reports --offline --text`, which asks nobody), the
weekly (`fetch_committees`), `build_all`'s network steps (not on `--local`),
the lane, and a person.

Does not belong here: a script that only writes a gc.nh.gov link into a page
(`pages/`), or one that reads what was saved (`parse/`). `netcheck.py` and
`refusal.py` stay at the root.

The scripts moved here in stages 1 to 4 (`src/README.md`): the by-hand
fetchers and probes in stage 1, `fetch_legislation` in stage 2, `build_all`'s
network steps in stage 3, and what the night and the weekly run by name in
stage 4.
