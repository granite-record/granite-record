#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-25.38
"""
The nightly's kit and the laptop's backup, in the project's private R2 bucket.

    python3 src/ops/cloud.py kit-list [--sizes]        the kit's paths, from cloud_kit.json
    python3 src/ops/cloud.py seed-kit [--dry-run]      the laptop sends the kit, the first time
    python3 src/ops/cloud.py kit-down                  an empty machine takes the kit
    python3 src/ops/cloud.py kit-up [--dry-run]        ... and sends back what its night changed,
                                                       with the night's logs and state
    python3 src/ops/cloud.py kit-up --hold RUN         a New term run's: what it changed waits
                                                       under nights/RUN/kit/, out of kit/
    python3 src/ops/cloud.py kit-up --dry-night        a dry run's: only what it fetched goes
                                                       back, and its logs, apart (state-up too)
    python3 src/ops/cloud.py kit-release --run RUN     ... and goes into kit/, once that
                                                       run's build has been published
    python3 src/ops/cloud.py state-down | state-up     the small state files only; and
                                                       state-down's one look at the date of
                                                       the laptop's backup (THE LAPTOP'S
                                                       BACKUP, AS THE NIGHT SEES IT)
    python3 src/ops/cloud.py clear-refusal             lift the refusal record the night
                                                       keeps in the bucket (a person's call)
    python3 src/ops/cloud.py site-up --run ID          the night's built site, as one archive,
                                                       with that night's own verdict
    python3 src/ops/cloud.py site-down --run ID        ... and back, for the publish job
    python3 src/ops/cloud.py site-down --latest        ... the newest night fit for production
                                                       (the quick preview's baseline; read only)
    python3 src/ops/cloud.py backup [--dry-run] [--with-site] [--extras]
                                                       everything git does not hold, and
                                                       first the extras: the repository's
                                                       bundle, the memory, the scheduled
                                                       tasks (THE BACKUP'S EXTRAS)
    python3 src/ops/cloud.py restore DEST [--only PATH ...] [--dry-run]
                                                       ... and back, into an empty folder,
                                                       every file checked against the
                                                       backup's manifest; --only, paths or
                                                       globs, for a few (THE BACKUP,
                                                       BROUGHT BACK)
    python3 src/ops/cloud.py restore --sample N [--dry-run]
                                                       N files from across the backup,
                                                       restored, checked and deleted, and
                                                       the result recorded (A SAMPLE
                                                       RESTORE, MONTHLY)
    python3 src/ops/cloud.py pull [--dry-run] [--day YYYY-MM-DD] [--changes-only]
                                  [--take PATH ...]    the laptop takes back what the
                                                       nights changed: their files, logs,
                                                       change lists, verdicts and refusal
    python3 src/ops/cloud.py send-refusal [--dry-run]  a refusal met here, to the bucket,
                                                       when refusal.py could not send it
                                                       or it waited behind another
    python3 src/ops/cloud.py send-night PATH [PATH ...] [--from FILE ...]
                             [--allow-dropping NAME ...] [--dry-run]
                                                       the caption results, this laptop's
                                                       copy (or FILE) over the bucket's:
                                                       a person's deliberate send. PATH
                                                       straight after send-night; --from
                                                       and --allow-dropping once for each
    python3 src/ops/cloud.py inbox-down                the night takes the captions inbox
                                                       down, before its livestream step
    python3 src/ops/cloud.py inbox-clear [--dry-run]   ... and clears what its sent state no
                                                       longer waits for; never on a dry run
    python3 src/ops/cloud.py sources-up [--dry-run]    the state documents read on the laptop,
                                                       to the bucket's sources/ (state_sources.py)
    python3 src/ops/cloud.py sources-down              ... and into a session's sources/
    python3 src/ops/cloud.py bucket-size               the weekly's: the bucket's size by its
                                                       top-level prefix, read only (THE
                                                       BUCKET'S SIZE, BY PREFIX)

    --local-bucket FOLDER   a folder stands in for the bucket, for testing
    --root FOLDER           the working folder (default: the current one)
    --workers N             transfers at once (default 8; kit-down and restore 64)

Run from the repository root. Credentials come from keys.r2(): the
environment on GitHub's machine, secrets.json on the laptop. Nothing here asks
the General Court, YouTube or GitHub anything; it talks to the bucket only,
and boto3 is needed only for that.

WHY THIS EXISTS

The nightly moved to GitHub's machines, which start empty every night. The
build reads 1.9 GB that git does not hold -- the day's files, the saved bill
pages, the dumped database, the outputs a build reads before it rewrites
them -- out of the 44.5 GB on the laptop, and cloud_kit.json lists it. The
laptop sends it once (seed-kit); each night takes it down (kit-down), builds,
and sends back what it changed (kit-up). The laptop's own copy of everything
else goes up with backup.

WHAT IT WILL NOT DO

Overwrite or delete anything in the bucket outright. An object about to be
replaced or removed is first copied to replaced/<date>/<prefix>/<path>, which
the bucket's lifecycle rule keeps for 30 days. Removals also stop above a
small share of what is there, because a walk of the wrong folder looks
exactly like a thousand deletions.

Report success for a partial transfer. Every file is checked against its size
and sha256 on the way down, every command ends on a line of counts and bytes,
and anything short is a non-zero exit with a plain sentence saying what.

Let two machines each overwrite the other. Each kit file has one owner. The
laptop's seed-kit never sends a file the night owns over the night's copy --
only send-night does, when a person names the file -- and the night's kit-up
never sends a file the laptop owns; if the bucket's
copy of a file changed after this machine took it down, kit-up keeps the
bucket's and files its own under replaced/ rather than choose.

Send a secret or a reader's words. cloud_kit.json's "never" list is applied to
every command, and preflight holds the list to what it must contain.

THE BUCKET

    kit/<path>             the kit, laid out as the working folder is
    backup/<path>          the laptop's backup
    replaced/<date>/...    what a command would otherwise have overwritten or removed
    logs/<date>/<file>     the night's logs
    nights/<run>/          the night's built site, one archive, and site.json, which
                           carries the night's own verdict, for the publish job,
                           with first-seen.json, the ledger its build left
                           (FIRST_SEEN_NEXT), and api-hashes.json, the data
                           API's hashes it left (API_HASHES_NEXT), which a New
                           term run's deploy keeps;
                           and under kit/, with kit.json, what a New term run's
                           night changed, waiting for its build to be published
    state/<file>           refused.json, census.json and the rest (cloud_kit.json);
                           kit-manifest.json and backup-manifest.json, the size,
                           sha256 and date of every file sent, which is how an
                           unchanged file is never sent twice
    inbox/captions/        the captions inbox: <video>.json, a manifest, and
                           <video>/<sha256>/<file>, the caption file it names
                           (THE CAPTIONS INBOX)
    inbox/laptop/          a record of each of the laptop's runs that fill it,
                           <YYYYMMDDTHHMMSSZ>.json (THE CAPTIONS INBOX)

On a machine, small state lives under archive/ -- archive/refused.json,
archive/census.json -- and only the bucket calls it state/. This machine's
own record lives in archive/cloud/: what kit-down fetched, which build_all.py
reads as "this folder is built from the kit"; what state-down took, which
state-up reads so a copy taken down is never sent back over a newer one; what
state-down saw of the laptop's backup, which the night's verdict reads
(backup-seen.json); and a cache of hashes so an unchanged file is not read
twice either.

THE ONE NIGHT A TERM TURNS OVER: kit-up --hold, kit-release (1 October 2026)

The New term run (nightly.py --new-term) installs files the shrink rule would
refuse on any other night, and the switch to a new term waits for the
person's approval. Sent to kit/ in the ordinary way, those files would be the
installed copies the next scheduled night compares with -- so that night
would take the new term's files without complaint and publish the switch,
whether the person had approved it, rejected it, or not yet looked. So that
run's kit-up is given --hold RUN: every file of the night's it changed goes
to nights/RUN/kit/<path> instead, with nights/RUN/kit.json saying what waits
and which copy of each the night had taken down, and kit/ and its manifest
keep what they held. (An entry cloud_kit.json marks "held": false goes to
kit/ all the same: the day's archive copy and the livestream index.) The
publish job runs kit-release --run RUN after the deploy has landed: each
waiting file is copied into kit/ over the copy the night took down -- all of
them or none, and none if kit/ has changed underneath since -- and the
manifest follows. A run never published is never released, and nights/ is
deleted by the bucket's lifecycle rule a few days on.

A DRY RUN SENDS BACK ONLY WHAT IT FETCHED: --dry-night (7 October 2026)

A dry run is how code not yet on main is tried, on dev, and until this its
kit-up sent back every file of the night's it had changed, and its state-up
every state file: the outputs a build carries (text_sponsors.json,
narratives.json, proceedings.csv and the rest), the one file of the site a
build reads, the study views, the bill requests, the list of calendars, the
livestream index, the census and the night's verdict -- every one of them
written by that branch's code, and every one taken down and read by main's
next night. So a dry run's code reached production a night later, without a
merge. --dry-night, which the workflow's DRY_RUN (DRY_ENV) implies on
GitHub's machine whatever a step passes -- and so does a run of any branch
but main (REF_ENV, MAIN_REF), which is a dry run whatever its boxes say (the
person's decision of 7 October 2026) -- sends back only what cloud_kit.json's
"dry_run" names:

  what it fetched     the archive's copy of each file the General Court's
                      export served tonight: a blob of nh-archive/store that
                      kit-down did not bring, sent only where its bytes,
                      unpacked, are the sha256 its name says (dry_sends,
                      blob_holds). The General Court's bytes, which no code
                      shapes; nothing is lost of what the run fetched
  not what it chose   THE REVIEW OF 7 OCTOBER 2026. This sent the day's files
                      as the run installed them too, where the store held
                      their bytes, and the archive's index.json and its
                      snapshots/<day>/ records. Those are the branch's code's
                      work: its index, in whatever shape it writes, is what
                      main's next snapshot opens and appends to and what
                      installed_day and gc_changes read; its install.json is
                      its own judging; and "the store holds it" is true of
                      every file the export ever served, so a branch that put
                      an older docket back sent that to kit/ for main's next
                      night to install. None of them goes back now: the kit's
                      day files, index and day records stay main's, and the
                      next real night fetches and indexes its own. Nor the
                      database nights' copies under nh-archive/from-db/
  its logs            under logs/<day>/dry-run/, apart from the night's, so
                      that pull, which takes logs/<day>/<name> alone, never
                      takes a dry run's log or change list for the night's
  the state           a refusal and a hold on the SQL host, which are facts
                      about another server and stop the next night's asking
                      whoever met them, and its own verdict
                      (state/last-dry-run.json, or a dry weekly's
                      state/last-dry-weekly.json); never the census, the
                      night's verdict, the week's, the first-seen ledger or
                      the data API's hashes (DRY_NEVER)

Nothing is removed from the kit on a dry night, and the rest it changed is
named as kept back. The weekly's dry run -- every run of it off main, since 7
October 2026 -- is the same command and the same rule: it archives nothing
in the store, so none of the lists it took goes back, only its logs, a refusal or a
hold, and its verdict, apart. A dev weekly proves the weekly's code and keeps
nothing it fetched. A New term run ticked with Dry run, which nightly.py
refuses before it asks for anything, is still given --hold by the workflow:
on a dry night that holds nothing and sends nothing of the kit, only the
logs and the state above.

BACK TO THE LAPTOP: pull (26 September 2026)

kit-down is for an empty machine and treats a differing file as a clash, so
until pull nothing brought the nights' work back: the laptop's data froze at
the stand-down, its nightly logs stopped, and the morning triage could not
read the day's change list. pull is the laptop's, never GitHub's (kit-down is
the command there), and it only ever READS the bucket -- it puts, copies and
deletes nothing there, and preflight holds its code to that.

  the night's kit files   brought down where the bucket's differs, but only
                          over the copy this laptop last had in common with
                          the bucket: archive/cloud/pull.json records each
                          one pull took or found the same, and before a
                          file's first pull the bucket's own manifests say
                          which copies it ever held (the current one and
                          those kept under replaced/). A night's file changed
                          here since is left alone and named, and pull exits
                          1: --take PATH sets this laptop's copy aside under
                          archive/cloud/set-aside/<day>/ and takes the
                          bucket's. The laptop's own files are never touched;
                          they flow the other way, with seed-kit. site/ is
                          never pulled: the laptop's site/ is its own build's,
                          and one file of the night's in it is neither build.
  the night's logs        logs/<day>/nightly-<day>.log, weekly-<day>.log and
                          site-<day>.sha256 to logs/; gc-changes-<day>.md and
                          gc-changes-weekly-<day>.md to reports/, where the
                          morning triage looks. Since the last pull, at most
                          PULL_DAYS days, or --day. A local file of the same
                          name that differs, and that pull did not write, is
                          a clash like a kit file's. The days start the day
                          before the last pull's, because a night's folder is
                          named for the day it started in Eastern time.
  the verdicts            state/last-night.json, last-dry-run.json,
                          last-weekly.json and last-dry-weekly.json to
                          archive/cloud/ -- NOT archive/, where state-down's
                          record would take them for this machine's own. A
                          night's from before yesterday is called STALE; a dry
                          run's is said to be one, kept apart from the night's
                          or the week's (nightly.DRY_VERDICT,
                          WEEKLY_DRY_VERDICT).
  the refusal             state/refused.json comes down as archive/refused.json
                          when the laptop has none (a refusal the night met
                          stops this laptop's fetches too); where both hold
                          one the newer stands and the older is set aside,
                          never dropped. When pull read it is recorded, with
                          the kind of bucket, and refusal.check() on a
                          stood-down laptop refuses to start a General Court
                          fetch until a read of the REAL bucket since
                          GitHub's last night window. A bucket holding
                          neither the kit manifest nor a night's verdict is
                          empty or not the night's: pull stops before
                          reading anything from it. A standing refusal here
                          that the bucket holds none of is a failure.

--changes-only is the morning triage's: the refusal, the verdicts and the
change lists, and nothing else -- except a line saying how old the last full
pull is and how many of the night's files the bucket's kit manifest has
changed since, which pull.json's "full" records and preflight holds to 48
hours on a stood-down laptop. Every pull ends with this laptop's own word on
its backup, read from its records here and never from the bucket: the last
backup, which every backup but a dry run records in archive/cloud/backup.json
however it ends (BACKUP FAILED, or STALE past 14 days, as the night warns),
and the last sample restore (A SAMPLE RESTORE, MONTHLY).

--local-bucket is for tests, and pull refuses it in the stood-down
repository that holds secrets.json unless --allow-local-bucket says a test
there is meant; its read of the refusal record never counts either way.

send-refusal is the other direction for the one file that must cross at
once: a refusal refusal.py records on a stood-down laptop goes to the
bucket's state/refused.json when the bucket holds none, so the night stops
too -- to the real bucket only from the repository that holds secrets.json.
refusal.note() calls send_refusal() itself; when the bucket cannot be
reached, or holds another refusal this one must wait behind (the night stops
at that one, and it is never overwritten from here), it leaves
archive/cloud/refusal-unsent.json saying which, and pull, state-up and
preflight report it until the bucket holds this refusal or a person lifts it
here. clear-refusal says when this machine holds a refusal the bucket does
not, which is the moment a waiting one needs sending.

THE BACKUP'S EXTRAS (16 November 2026)

The backup sends what git does not hold in the working folder, and left out
.git, which GitHub holds -- but not the local commits and tags no push has
sent -- and everything outside the folder: Claude Code's memory of the
owner's decisions, the scheduled Claude tasks' instructions (the morning
triage's among them) and the Task Scheduler entries that run the laptop's
jobs. So a backup from the repository that holds secrets.json, or any with
--extras, first copies them into archive/backup-extras/ (EXTRAS), which it
then sends like any other file there: a git bundle of every ref, made again
only when one moved and kept only once git verifies it; the memory folder;
every granite-* scheduled task's files; and each "Granite Record" entry, as
schtasks exports it. Each source is only read; a copy is only ever added or
brought up to date, never removed, since a source that vanished is when its
copy is wanted; and nothing shaped like a credential is copied, or bundled:
it is named instead, and fails the backup once the rest has gone. A dry run
gathers nothing. The comment above gather_extras says the rest. Every backup
but a dry run records how it ended in archive/cloud/backup.json (THE BACKUP'S
OWN RECORD), which pull prints, and the laptop's weekly job,
src/ops/backup_weekly.py under Task Scheduler, runs it every Sunday.

THE BACKUP, BROUGHT BACK: restore (16 November 2026)

backup has sent the laptop's 46 GB to backup/ since 26 September 2026, and
until this nothing read it back. restore DEST brings it back by
state/backup-manifest.json, which names every file the backup holds with its
size, sha256 and date, and it only ever READS the bucket -- it puts, copies
and deletes nothing there, and preflight holds its code to that, as it holds
pull's. Each file comes down to DEST/<path> as kit-down takes the kit: to a
.part beside it, read back against the manifest's size and sha256, and put in
place with its date only when both match. One that arrives different is kept
under DEST/_mismatched/<path>, not dropped: its bytes may be all that is left
of it. DEST must be a folder with nothing in it, or none yet, and outside the
working folder, where the next backup would send everything brought back as
new files. --only PATH, as often as wanted, names files as the backup does
(private/LAUNCH.md) or by glob (private/**), for a look at a few. The last
line counts what was restored, verified, missing from the bucket and
mismatched; anything short of every file verified is exit 1, with the first
few named, and so is an --only that names nothing the backup holds. A file on
the "never" list is never brought back, and a manifest path that would climb
out of DEST is refused. It takes no machine lock, which pull and backup do:
it writes nothing either reads, and a whole restore takes hours that the
morning triage's pull would otherwise wait out.

A SAMPLE RESTORE, MONTHLY: restore --sample N (16 November 2026)

A restore that works on the day it is tried says nothing of a month later.
restore --sample N chooses N files from across the backup -- one from each
folder at the top of the working folder first, then the rest at random, none
over SAMPLE_FILE_MOST and SAMPLE_BYTES_MOST in all, by a seed that is the day,
so a day's sample is repeatable -- restores them into a folder of its own in
the system's temporary space, checked as restore checks every file, and
deletes the folder. Whatever its end, it records when it ran, how many it
asked for, chose, restored, verified, found missing or mismatched, and every
problem, in archive/cloud/restore-sample.json (SAMPLE_RECORD); --dry-run says
what it would take and records nothing. Every pull prints that record
(backup_news), a failure as SAMPLE RESTORE FAILED and one older than
SAMPLE_DAYS and a week as STALE, which is how the morning triage, reading
pull's lines, hears of it. The laptop's weekly job (src/ops/backup_weekly.py)
runs one of SAMPLE_FILES when the last good one is SAMPLE_DAYS old.

A PERSON'S SEND OF A NIGHT'S FILE: send-night (17 October 2026)

candidate_segments.json and caption_spans.json are the night's since 10
October 2026, and seed-kit never sends the laptop's copy over the night's.
But a change to segment_markers.py's patterns reaches older recordings only
by a re-read on the laptop, which holds the captions the night does not, and
until this nothing could send that re-read. send-night is that send, and it
is a person's: each PATH named, which must be one of the two caption-results
files, goes from this laptop -- or from the FILE given by --from, once for
each PATH, in order -- over the bucket's copy, and nothing else does. It
refuses, saying why and exiting 1, and sends nothing:

  a path that is not theirs        the laptop's (seed-kit sends those), one the
                                   kit does not hold, anything under site/ or
                                   on the "never" list, and any other file of
                                   the night's, which goes back only with the
                                   night's own kit-up: these two are the files
                                   whose recordings this can count and whose
                                   times it can score
  a copy that drops a recording    candidate_segments.json's recordings and the
                                   maps beside them (segment_markers.SIDES),
                                   and caption_spans.json's recordings: every
                                   one the bucket's copy holds must be in the
                                   copy sent, because a re-read on a subset is
                                   how 842 recordings' results were lost once
                                   (CLAUDE.md). --allow-dropping NAME, once for
                                   each, names the ones a person accepts
                                   losing. A copy sent that will not read as
                                   its file is refused too; a bucket's copy
                                   that will not read protects nothing
  a copy that scores worse         candidate_segments.json is scored by the
                                   timestamp probe (probe_alignment.py --truth,
                                   through livestreams.probe, in the working
                                   folder), the bucket's copy and the copy
                                   sent, and a worse median on the hand-timed
                                   proceedings both place, newly placed ones
                                   more than a minute off at the median, or
                                   fewer placed (livestreams.worse, like with
                                   like since 24 October 2026) is refused, as the
                                   laptop's evening job refused it before 10
                                   October 2026 -- the night's own guard takes
                                   whatever kit/ holds as its baseline. A probe
                                   that will not run is a refusal too
  a night that may hold the copy   inside GitHub's night window
                                   (refusal.NIGHT_WINDOWS); after it, until the
                                   night that opened it has sent its verdict
                                   (state/last-night.json, of that day), for as
                                   long as its job may run (NIGHT_JOB_MINUTES
                                   past the window, nightly.yml's timeout,
                                   from a start that is often late); and while
                                   a build or a nightly writes here
                                   (.build.lock, .nightly.lock). A night's
                                   kit-up would find the copy sent in place of
                                   the one it took down, keep it, and fail. A
                                   run started by hand is not known here: a dry
                                   run never sends these files back, but look
                                   at GitHub's Actions tab for a run of main
  a release still waiting          a New term run's night that holds the file
                                   for kit-release, which refuses to release
                                   over a copy that is not the one it took down
  a refusal the bucket lacks       one on file here, in force or marked unsent,
                                   while the bucket holds none: send-refusal
                                   first, which is the more urgent send
  another writer's copy            kit/ holding a copy that is neither the one
                                   the manifest records nor the one sent, or
                                   the manifest's copy changing between the
                                   comparison and the send

--dry-run is what a person runs first: for each file its size and sha256 and
the bucket's, the recordings added, changed and dropped, and both copies'
timestamp probe, and nothing is sent or written; what would refuse the send
now is said. The send keeps the bucket's copy under replaced/<day>/kit/
first, reads each copy back against its sha256, and writes the kit manifest,
so the next night takes the new copy. On this laptop it records the copy sent
in pull's record (archive/cloud/pull.json) as the copy it holds in common
with the bucket, so the next pull reports no clash for it; a --from FILE
also takes this laptop's copy's place, which is set aside under
archive/cloud/set-aside/<day>/ first, as pull --take does.

A send that stops after the upload and before the manifest is written
leaves kit/ holding the new copy under the old manifest, which the next
night's kit-down calls a short kit. Run again, it finds kit/ already holding
the copy sent -- by that copy's own sha256, as resumed() does for seed-kit --
compares it with the copy it replaced (under replaced/) as the first run did,
and records it without sending it again. --local-bucket in the stood-down
repository that holds secrets.json needs --allow-local-bucket, as pull does.

THE CAPTIONS INBOX: inbox-down, inbox-clear (17 October 2026)

YouTube refuses GitHub's machine and answers the laptop, so the laptop asks
for the captions the night's state says wait (livestreams.py --to-inbox, from
Task Scheduler) and puts each caption file under inbox/captions/ through
inbox_add, which only ever adds: a key that is not there, under that prefix,
read back against its sha256 before the manifest naming it is written. And
since 18 October 2026, a record of each run under inbox/laptop/, named for
when it ran (inbox_report), which adds the same way: when it ran, what it
asked and sent, and the laptop's latest refusal by YouTube and its hold. A
run YouTube refused exits 0 on the laptop, and the night, which knew only
what arrived, said only that YouTube had refused GitHub's machine. The
laptop writes nothing else in the bucket, no state and no kit.

inbox-down is the night's, before its livestream step: every entry, its
manifest and the file the manifest names, to archive/captions-inbox/ (laid out
<video>.json and <video>/<file>), and it writes nothing in the bucket. It
brings an entry down whatever its bytes and says which do not match their
manifest: the livestream step judges each one itself (livestreams.py, THE
CAPTIONS INBOX), and a refusal it records is what clears the entry, so the
laptop can send another. Leaving one in the bucket would keep the laptop from
ever replacing it. It brings the laptop's newest run record as well, to
archive/captions-laptop.json, where the night's verdict reads it
(nightly.LAPTOP_RUN), and removes any copy there when the bucket holds none
that reads, so a night never judges the laptop by an older record.

inbox-clear is the night's too, after its last state-up: it reads the state
the bucket now holds (state/livestreams.json, never this machine's copy, so a
night whose state did not go back clears nothing) and removes each entry that
state no longer waits for, by livestreams.inbox_spent, copying it to
replaced/ first; and every run record of the laptop's but the newest, the
same way. A dry run's never: what a dry run took went into its own
state, which does not go back, so the entry must still be there for the next
real night. --dry-run says what it would clear.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import hashlib
import json
import os
import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import child

KIT_FILE = "cloud_kit.json"
LOCAL = "archive/cloud"
KIT_RECORD = f"{LOCAL}/kit-down.json"
STATE_RECORD = f"{LOCAL}/state-down.json"
HASHES = f"{LOCAL}/hashes.json"
LOCK = f"{LOCAL}/lock"
MANIFEST = "state/{}-manifest.json"
MB = 1 << 20

# pull's own record, and where it puts what is not the working folder's.
PULL_RECORD = f"{LOCAL}/pull.json"
UNSENT = f"{LOCAL}/refusal-unsent.json"
SET_ASIDE = f"{LOCAL}/set-aside"
VERDICTS = {"last-night.json": f"{LOCAL}/last-night.json",
            "last-dry-run.json": f"{LOCAL}/last-dry-run.json",
            "last-weekly.json": f"{LOCAL}/last-weekly.json",
            "last-dry-weekly.json": f"{LOCAL}/last-dry-weekly.json"}
# ... and how pull names a dry run's verdict, which is never the night's or
# the week's (nightly.DRY_VERDICT, nightly.WEEKLY_DRY_VERDICT).
DRY_VERDICTS = {"last-dry-run.json": "a dry run, kept apart from the night's,",
                "last-dry-weekly.json": "a dry run of the weekly, kept apart from the week's,"}
# THE PUBLISH JOB DEPLOYS A RUN'S OWN BUILD BY ITS OWN VERDICT (7 October
# 2026). site-up sends the night's verdict, from where nightly.py writes it
# (nightly.VERDICT), inside nights/<run>/site.json, and site-down writes it
# where --deploy-to production reads it (nightly.RUN_VERDICT). preflight holds
# both names to nightly.py's.
NIGHT_VERDICT = "archive/last-night.json"
SITE_VERDICT = "archive/run-verdict.json"
# The workflow's word that a run is a dry run, which every step inherits
# (nightly.DRY_ENV). On GitHub's machine it makes kit-up and state-up a dry
# night's whatever they were told (--dry-night), and keeps site-up from
# sending a dry run's site for production.
DRY_ENV = "DRY_RUN"
# ... and every run of a branch other than main is one, whatever DRY_RUN says
# (7 October 2026, the person's decision): GitHub names the run's branch in
# GITHUB_REF, read here again so that an edit to the workflow's DRY_RUN line
# cannot reopen what it closes (nightly.REF_ENV and MAIN_REF, which preflight
# holds these to). Main is MAIN_REF exactly: a missing ref is not, and nor is
# refs/heads/Main, which the workflow's expressions cannot tell from it.
REF_ENV = "GITHUB_REF"
MAIN_REF = "refs/heads/main"
# Where a dry night's logs go, under logs/<day>/: a folder pull does not read.
DRY_LOGS = "dry-run"
# The state a dry night never sends, whatever cloud_kit.json's "dry_run" says:
# what the next real night is gated against, the night's own verdict, and the
# week's, which a dry weekly -- every weekly off main -- keeps apart too (7
# October 2026), and the first-seen ledger, which says what the email sender
# has been told is new (src/pages/follow_changes.py): a dry run reads the
# night's and sends none. Nor the data API's hashes, what its change feed
# compares each night with (src/pages/api_records.py, 16 November 2026).
DRY_NEVER = ("census.json", "last-night.json", "last-weekly.json", "first-seen.json",
             "api-hashes.json")
# The first-seen ledger a build leaves, beside the one it read
# (follow_changes.CANDIDATE; preflight holds the two names together). nightly.py
# keeps it for a build it accepts, and a New term run's only once its build is
# published -- on the publish job's machine, so site-up sends it with the site
# and site-down brings it back here, as the run's verdict travels. Only a real
# run's: site-up refuses a dry run -- every run off main -- before it reads it.
FIRST_SEEN_NEXT = "archive/first-seen.next.json"
# ... and the data API's hashes a build leaves (api_records.CANDIDATE,
# nightly.API_HASHES_NEXT), which travel with a New term run's site the same
# way, whole or not at all.
API_HASHES_NEXT = "archive/api-hashes.next.json"
PULL_DAYS = 7
# THE CAPTIONS INBOX: the bucket's prefix, where the night's inbox-down puts it
# (livestreams.py --since-state --inbox names the same folder; preflight holds
# the workflow to both), and the bucket's copy of the livestream state that
# says what still waits.
INBOX = "inbox/captions/"
INBOX_LOCAL = "archive/captions-inbox"
INBOX_STATE = "state/livestreams.json"
# A manifest is <video>.json, its file <video>/<sha256>/<name>: a video id as
# YouTube makes them, and a caption file's name, nothing that climbs a folder.
_INBOX_MANIFEST = re.compile(r"^inbox/captions/([A-Za-z0-9_-]{1,64})\.json$")
_INBOX_FILE = re.compile(r"^inbox/captions/([A-Za-z0-9_-]{1,64})/[0-9a-f]{64}/"
                         r"(captions\.[A-Za-z-]{1,20}\.json3)$")
# THE LAPTOP'S RUN RECORDS (18 October 2026): one key a --to-inbox run, named
# for when it ran (UTC), outside inbox/captions/ so that no listing of the
# entries ever takes one for a recording's; where inbox-down puts the newest,
# for the night's verdict (nightly.LAPTOP_RUN, which preflight holds to this);
# and the most a record may weigh -- a few hundred bytes is what one is.
INBOX_RUNS = "inbox/laptop/"
INBOX_RUN_LOCAL = "archive/captions-laptop.json"
_INBOX_RUN = re.compile(r"^inbox/laptop/(\d{8}T\d{6}Z)\.json$")
INBOX_RUN_MOST = 1 << 16
# What pull takes from logs/<day>/, and the folder each goes to. Anything
# else there stays in the bucket: a name this does not know could be one the
# laptop uses for a log of its own.
CHANGES = re.compile(r"^gc-changes-(?:weekly-)?\d{4}-\d\d-\d\d\.md$")
PULL_LOGS = ((re.compile(r"^(?:nightly|weekly)-\d{4}-\d\d-\d\d\.log$"), "logs"),
             (re.compile(r"^site-\d{4}-\d\d-\d\d\.sha256$"), "logs"),
             (CHANGES, "reports"))
# The night's files pull never takes: the laptop's built site is its own, and
# so is its build cache (build_cache.py, 23 October 2026), which every build
# here rewrites -- taken back, each morning's pull would find the laptop's
# copy changed under the night's and stop on a clash nobody needs to settle.
PULL_NOT = ("site/", ".build_cache/")
# Set by preflight for itself and everything it runs: with it, nothing here
# reaches the real bucket, whatever a check drives. A folder bucket still works.
NO_BUCKET = "GRANITE_NO_BUCKET"

# A removal is a decision. A walk of the wrong folder, or a disk that did not
# mount, looks exactly like a thousand files deleted, and moving them all to
# replaced/ would have them gone in 30 days. Above this share (or this count),
# nothing is removed without --allow-removals.
REMOVE_SHARE, REMOVE_MAX = 0.02, 1000

# Long transfers record their progress this often, so an interrupted first
# backup resumes rather than starting again.
CHECKPOINT = 300

# TRANSFERS AT ONCE (23 October 2026). Every command takes WORKERS unless
# --workers says otherwise, and kit-down takes DOWN_WORKERS. The kit is about
# 35,600 files and 30,400 of them are the saved bill pages, a few KB each, so
# its time on GitHub's machine was waiting, not bandwidth: on night 99 the
# first 2.9 GB arrived in two minutes and the rest at about 45 files a second
# for twelve and a half, 881 seconds in all, at 8 at once with a HEAD and a
# GET for every file (boto3's download_file). Measured on 23 October 2026 on
# one machine, the whole kit, 35,666 files and 3.64 GB, every one checked as
# before: 772 seconds the old way; 180 with one GET each (R2Bucket.get_file
# below) and 32 at once; 155 with 64 at once. The others stay at 8, because
# they read the laptop's disk or send, where more at once is not what they
# wait on -- except restore (16 November 2026), which brings the backup's
# many small files down as kit-down does the kit's.
WORKERS = 8
DOWN_WORKERS = 64
# How often get_file asks again for a small file whose read broke part way:
# download_file's own number (s3transfer's num_download_attempts).
GET_TRIES = 5
# kit-down's second ask, one file at a time, for what did not arrive in its
# first pass, after this pause (seconds; kit_down, ONE MORE ASK).
SECOND_PASS_PAUSE = 30


class Failed(Exception):
    """A command that cannot go on: its message is the sentence the person reads."""


# What must never reach a log: GitHub's run logs of a public repository are
# public, and an error from the S3 client can carry the endpoint -- the
# account ID is in its host name -- which GitHub masks only if it was saved
# as a secret. R2Bucket adds the values it was given; everything printed
# passes through scrub().
_PRIVATE = []


def scrub(msg):
    msg = str(msg)
    for v in _PRIVATE:
        if v:
            msg = msg.replace(v, "<private>")
    return msg


def say(msg=""):
    print(scrub(msg), flush=True)


def human(n):
    n = float(n)
    if n < 1000:
        return f"{n:,.0f} bytes"
    for unit in ("KB", "MB", "GB", "TB"):
        n /= 1000
        if n < 1000 or unit == "TB":
            return f"{n:,.2f} {unit}"


# ---------------------------------------------------------------- patterns --

def glob_re(pat):
    """A glob over /-separated relative paths, as a regex. * and ? stay inside
    one folder; ** crosses any number of folders, none included."""
    out, i = ["^"], 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out.append("(?:[^/]*/)*")
            i += 3
        elif pat.startswith("**", i):
            out.append(".*")
            i += 2
        else:
            c = pat[i]
            out.append("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c))
            i += 1
    out.append("$")
    return re.compile("".join(out))


def check_rel(p):
    """A relative /-path that cannot climb out of the working folder."""
    if (not isinstance(p, str) or not p or "\\" in p or p.startswith("/")
            or re.match(r"^[A-Za-z]:", p)
            or any(s in ("", ".", "..") for s in p.split("/"))):
        raise Failed(f"{KIT_FILE}: {p!r} is not a plain relative path")
    return p


def local(root, rel):
    return Path(root).joinpath(*rel.split("/"))


def expand(root, pat):
    """Every file under root matching one glob, as sorted /-paths. Only the
    folders the pattern can reach are walked: "Docket_*.txt" reads the root,
    not the 44 GB below it."""
    segs = pat.split("/")
    fixed = []
    for s in segs[:-1]:
        if "*" in s or "?" in s:
            break
        fixed.append(s)
    base = local(root, "/".join(fixed)) if fixed else Path(root)
    rx, deep, depth = glob_re(pat), "**" in pat, len(segs) - len(fixed)
    out = []
    if not base.is_dir():
        return out
    stack = [(base, "/".join(fixed), 1)]
    while stack:
        d, rel, lvl = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            r = f"{rel}/{e.name}" if rel else e.name
            if e.is_dir(follow_symlinks=False):
                if deep or lvl < depth:
                    stack.append((Path(e.path), r, lvl + 1))
            elif e.is_file(follow_symlinks=False) and rx.match(r):
                out.append(r)
    return sorted(out)


# --------------------------------------------------------------- the kit ----

def load_kit(root):
    p = Path(root) / KIT_FILE
    if not p.exists():
        raise Failed(f"No {KIT_FILE} in {Path(root).resolve()}. Run this from the "
                     "repository root, or give --root.")
    try:
        kit = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise Failed(f"{KIT_FILE} will not read: {e}")
    for e in kit.get("kit", []):
        if e.get("owner") not in ("night", "laptop"):
            raise Failed(f"{KIT_FILE}: an entry's owner is {e.get('owner')!r}, "
                         "not 'night' or 'laptop'")
        for x in list(e.get("paths", [])) + list(e.get("globs", [])):
            check_rel(x)
        if "held" in e and (e["held"] is not False or e["owner"] != "night"):
            raise Failed(f"{KIT_FILE}: an entry says held: {e['held']!r}. Only a night's "
                         "entry may say it, and only false: every other file of the "
                         "night's is held on a New term run")
    for s in kit.get("state", []):
        check_rel(s["path"])
        if not s.get("key") or "/" in s["key"]:
            raise Failed(f"{KIT_FILE}: state key {s.get('key')!r} is not a plain name")
    # What a dry night sends back: only the night's own files, and of the
    # state never what the next real night is gated against.
    d = kit.get("dry_run") or {}
    keys = {s["key"] for s in kit.get("state", [])}
    for x in list(d.get("globs", [])) + [d.get("store") or "x"]:
        check_rel(x)
    for x in [re.sub(r"\*+", "x", g) for g in d.get("globs", [])]:
        if owner_of(kit, x) != "night":
            raise Failed(f"{KIT_FILE}: \"dry_run\" names {x}, which is not a night's kit file")
    if "served" in d:
        raise Failed(f"{KIT_FILE}: \"dry_run\" names day files to send, and a dry night sends none "
                     "since the review of 7 October 2026: what it installed is its code's choice")
    bad = [k for k in d.get("state", []) if k not in keys or k in DRY_NEVER]
    if bad:
        raise Failed(f"{KIT_FILE}: \"dry_run\" sends state {bad}, which is not in the state list "
                     f"or is one a dry night never sends ({', '.join(DRY_NEVER)})")
    return kit


def dry_night(a):
    """Whether kit-up or state-up is a dry run's: --dry-night, or the
    workflow's word on GitHub's machine (dry_by_workflow), whatever a step
    passed."""
    return bool(getattr(a, "dry_night", False)) or dry_by_workflow()


def dry_sends(kit, root, rel, before):
    """Whether a dry night sends this night's file back: only the archive's
    copy of something the export served tonight -- a blob of "dry_run"'s
    store, matched by its globs, that kit-down did not bring (`before`, the
    record of what it did) and whose bytes unpacked are the sha256 its name
    says. Nothing else: not a day's file, whatever its bytes, nor the
    archive's index or its day records (the docstring says why)."""
    d = kit.get("dry_run") or {}
    store = d.get("store")
    if not store or rel in before or not any(glob_re(g).match(rel) for g in d.get("globs", [])):
        return False
    m = re.fullmatch(re.escape(store) + r"/([0-9a-f]{64})\.gz", rel)
    return bool(m) and blob_holds(local(root, rel), m.group(1))


def blob_holds(path, sha256):
    """Whether the archive's blob at `path` unpacks to bytes whose sha256 is
    `sha256`: what the store's names promise, read rather than trusted."""
    import gzip
    h = hashlib.sha256()
    try:
        with gzip.open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except (OSError, EOFError, ValueError):
        return False
    return h.hexdigest() == sha256


def never_rx(kit):
    return [glob_re(g) for g in (kit.get("never") or {}).get("globs", [])]


def entry_matches(e, rel):
    return rel in e.get("paths", []) or any(glob_re(g).match(rel)
                                            for g in e.get("globs", []))


def owner_of(kit, rel):
    for e in kit.get("kit", []):
        if entry_matches(e, rel):
            return e["owner"]
    return None


def held_back(kit, rel):
    """Whether kit-up --hold keeps this file out of kit/ until the New term
    run's build is published: every file of the night's, unless its entry
    says "held": false."""
    for e in kit.get("kit", []):
        if entry_matches(e, rel):
            return e["owner"] == "night" and e.get("held", True) is not False
    return False


def kit_files(root, kit):
    """({path: owner}, [entries that match nothing], [held back by never]).

    A required entry that matches nothing is missing: a partial kit builds a
    smaller site that passes its own checks, so it is a failure, not a note.
    """
    never = never_rx(kit)
    files, missing, held = {}, [], []
    for e in kit.get("kit", []):
        owner, found = e["owner"], []
        for p in e.get("paths", []):
            if local(root, p).is_file():
                found.append(p)
            elif not e.get("optional"):
                missing.append(p)
        for g in e.get("globs", []):
            got = expand(root, g)
            if not got and not e.get("optional"):
                missing.append(g)
            found.extend(got)
        for p in found:
            if any(rx.match(p) for rx in never):
                held.append(p)
                continue
            if files.get(p, owner) != owner:
                raise Failed(f"{KIT_FILE} gives {p} two owners; one file has one writer")
            files[p] = owner
    return files, missing, held


# ---------------------------------------------------------------- swapping --

def swap(tmp, dst, waits=(0.05, 0.1, 0.2, 0.4, 0.8, 1.6)):
    """os.replace, tried again over about three seconds while Windows holds a
    file that was just written: a virus scan or the search index opens it for
    a moment, and the replace is refused with PermissionError (a pull on the
    PC, 27 December 2026, twice in twenty runs). A file refused to the end is
    refused, with its error, as before."""
    for wait in waits:
        try:
            return os.replace(tmp, dst)
        except PermissionError:
            time.sleep(wait)
    return os.replace(tmp, dst)


# ----------------------------------------------------------------- hashing --

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(4 * MB)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


class Hashes:
    """sha256 per file, reused while its size and date are unchanged."""

    def __init__(self, root):
        self.root = Path(root)
        self.path = local(root, HASHES)
        self.lock = threading.Lock()
        try:
            self.seen = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.seen = {}

    def entry(self, rel):
        """{"size", "sha256", "mtime_ns"} for a file as it stands now."""
        st = local(self.root, rel).stat()
        with self.lock:
            hit = self.seen.get(rel)
        if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
            sha = hit[2]
        else:
            sha = sha256_of(local(self.root, rel))
            with self.lock:
                self.seen[rel] = [st.st_size, st.st_mtime_ns, sha]
        return {"size": st.st_size, "sha256": sha, "mtime_ns": st.st_mtime_ns}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        with self.lock:
            tmp.write_text(json.dumps(self.seen), encoding="utf-8")
        swap(tmp, self.path)


def hash_all(hashes, rels, workers, what):
    """({rel: entry}, [failures]) for every file, several at a time."""
    out, bad = {}, []
    t0, last = time.time(), [time.time()]

    def one(rel):
        try:
            return rel, hashes.entry(rel), None
        except OSError as e:
            return rel, None, str(e)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n, (rel, ent, err) in enumerate(ex.map(one, rels), 1):
            if err:
                bad.append(f"{rel}: {err}")
            else:
                out[rel] = ent
            if time.time() - last[0] > 30:
                last[0] = time.time()
                say(f"  read {n:,} of {len(rels):,} {what} ({time.time() - t0:.0f}s)")
    return out, bad


# ---------------------------------------------------------------- buckets --

class FolderBucket:
    """A folder standing in for the bucket: the same keys, as files. Object
    metadata sits beside them under .meta/, which no listing shows.

    kind and name say which bucket a read was of, for pull's record: only a
    read of the real one ("r2") frees a stood-down laptop's fetches."""
    kind = "folder"

    def __init__(self, folder, create=True):
        self.root = Path(folder)
        # A dry run makes no folder: every read below answers "nothing there"
        # for a folder that does not exist.
        if create:
            self.root.mkdir(parents=True, exist_ok=True)
        self.name = str(self.root.resolve())

    def describe(self):
        return f"the folder {self.root}"

    def _p(self, key):
        return self.root.joinpath(*key.split("/"))

    def _meta(self, key):
        return Path(str(self.root.joinpath(".meta", *key.split("/"))) + ".json")

    def list(self, prefix):
        base = self._p(prefix.rstrip("/"))
        out = {}
        if not base.is_dir():
            return out
        for dirpath, _, names in os.walk(base):
            for n in names:
                f = Path(dirpath) / n
                out[f.relative_to(self.root).as_posix()] = f.stat().st_size
        return out

    def dated(self, prefix):
        """{key: (size, when it was last written, in seconds since the epoch)}
        under prefix: its files' dates. "" is every key but .meta/'s."""
        base = self._p(prefix.rstrip("/")) if prefix else self.root
        out = {}
        if not base.is_dir():
            return out
        for dirpath, dirs, names in os.walk(base):
            if Path(dirpath) == self.root:
                dirs[:] = [d for d in dirs if d != ".meta"]
            for n in names:
                f = Path(dirpath) / n
                st = f.stat()
                out[f.relative_to(self.root).as_posix()] = (st.st_size, st.st_mtime)
        return out

    def head(self, key):
        if not self._p(key).exists():
            return None
        try:
            return json.loads(self._meta(key).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def modified(self, key):
        """When the object at key was last written, in seconds since the
        epoch: its file's date. None where there is none."""
        p = self._p(key)
        return p.stat().st_mtime if p.is_file() else None

    def put_file(self, src, key, meta):
        dst = self._p(key)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        shutil.copyfile(src, tmp)
        swap(tmp, dst)
        m = self._meta(key)
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps(meta), encoding="utf-8")

    def get_file(self, key, dst, size=None):
        shutil.copyfile(self._p(key), dst)

    def copy(self, src, dst):
        d = self._p(dst)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self._p(src), d)
        if self._meta(src).exists():
            self._meta(dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self._meta(src), self._meta(dst))

    def delete(self, key):
        self._p(key).unlink(missing_ok=True)
        self._meta(key).unlink(missing_ok=True)

    def get_bytes(self, key):
        try:
            return self._p(key).read_bytes()
        except FileNotFoundError:
            return None

    def put_bytes(self, key, data):
        dst = self._p(key)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        tmp.write_bytes(data)
        swap(tmp, dst)


class NotAsked(FolderBucket):
    """For a --dry-run on a machine that cannot reach the bucket yet: an empty
    bucket, so the run can still show everything a first upload would send."""

    kind = "none"

    def __init__(self, why):
        self.why = why
        self.name = ""

    def describe(self):
        return f"the bucket (not asked: {self.why})"

    def list(self, prefix):
        return {}

    def dated(self, prefix):
        return {}

    def head(self, key):
        return None

    def modified(self, key):
        return None

    def get_bytes(self, key):
        return None


class R2Bucket:
    """Cloudflare R2 through its S3 endpoint. boto3 is imported here and
    nowhere else, so every other command, preflight included, runs without it."""
    kind = "r2"

    def __init__(self, cfg, workers, quick=False):
        # quick: one small object, sent by refusal.note() as a fetch gives up,
        # which should hear "unreachable" in seconds rather than after ten
        # retries of five minutes each.
        _PRIVATE.extend(v for v in (cfg["account"], cfg["key_id"], cfg["secret"])
                        if len(v) >= 6)
        try:
            import boto3
            from boto3.s3.transfer import TransferConfig
            from botocore.config import Config
            from botocore.exceptions import ClientError
        except ImportError:
            raise Failed("cloud.py needs boto3 to reach R2: python3 -m pip install "
                         "boto3. --local-bucket FOLDER tests without it.")
        self.ClientError = ClientError
        # A large file goes up in four parts at once, beside the other workers.
        kw = dict(retries={"max_attempts": 2 if quick else 10, "mode": "standard"},
                  max_pool_connections=workers * 4 + 4,
                  connect_timeout=10 if quick else 30, read_timeout=30 if quick else 300,
                  signature_version="s3v4")
        try:
            # botocore 1.36 began sending checksums R2 did not accept at first;
            # asking for them only when an operation requires one works with
            # both.
            conf = Config(request_checksum_calculation="when_required",
                          response_checksum_validation="when_required", **kw)
        except TypeError:
            conf = Config(**kw)
        self.s3 = boto3.client(
            "s3", endpoint_url=f"https://{cfg['account']}.r2.cloudflarestorage.com",
            aws_access_key_id=cfg["key_id"], aws_secret_access_key=cfg["secret"],
            region_name="auto", config=conf)
        self.bucket = self.name = cfg["bucket"]
        # R2 wants every part but the last the same size, which this gives.
        # A file under one part comes down in one GET (get_file).
        self.part = 64 * MB
        self.tc = TransferConfig(multipart_threshold=self.part,
                                 multipart_chunksize=self.part, max_concurrency=4)
        # The reads download_file asks again when they break part way, which
        # get_file's single GET asks again in the same way.
        try:
            from s3transfer.utils import S3_RETRYABLE_DOWNLOAD_ERRORS as again
        except ImportError:
            import botocore.exceptions as be
            again = tuple(getattr(be, n) for n in ("ReadTimeoutError", "IncompleteReadError",
                                                   "ResponseStreamingError") if hasattr(be, n))
            again += (TimeoutError, ConnectionError)
        self.again = tuple(again)

    def describe(self):
        return f"the R2 bucket {self.bucket}"

    def _missing(self, e):
        err = getattr(e, "response", {}) or {}
        return (err.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound")
                or err.get("ResponseMetadata", {}).get("HTTPStatusCode") == 404)

    def list(self, prefix):
        out = {}
        pages = self.s3.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefix)
        for page in pages:
            for o in page.get("Contents") or []:
                out[o["Key"]] = o["Size"]
        return out

    def dated(self, prefix):
        """{key: (size, when it was last written, in seconds since the epoch)}
        under prefix, from the same listing: R2 gives the date with each key."""
        out = {}
        pages = self.s3.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefix)
        for page in pages:
            for o in page.get("Contents") or []:
                out[o["Key"]] = (o["Size"], o["LastModified"].timestamp())
        return out

    def head(self, key):
        try:
            got = self.s3.head_object(Bucket=self.bucket, Key=key)
        except self.ClientError as e:
            if self._missing(e):
                return None
            raise
        return dict(got.get("Metadata") or {})

    def modified(self, key):
        """When the object at key was last written, in seconds since the
        epoch, from one HEAD request; None where there is none."""
        try:
            got = self.s3.head_object(Bucket=self.bucket, Key=key)
        except self.ClientError as e:
            if self._missing(e):
                return None
            raise
        when = got.get("LastModified")
        if not hasattr(when, "timestamp"):
            raise ValueError(f"the HEAD of {key} gave no date it was written")
        return when.timestamp()

    def put_file(self, src, key, meta):
        self.s3.upload_file(str(src), self.bucket, key,
                            ExtraArgs={"Metadata": meta}, Config=self.tc)

    def get_file(self, key, dst, size=None):
        """The object at key, written to dst.

        ONE GET FOR A SMALL FILE (23 October 2026). download_file asks for an
        object's size (a HEAD) before it asks for the object, which for the
        kit's thousands of small files was half the requests and most of the
        wait. Where the caller knows the size from a manifest and it is under
        the part size, the object comes from a single GET, streamed to dst,
        and a read that breaks part way is asked again from the start, up to
        GET_TRIES times, as download_file does. A large file, or one whose
        size the caller does not know, still goes through download_file,
        which takes it in parts at once. Either way the caller checks what
        arrived: kit-down reads its size and sha256 back off the disk."""
        if size is None or size >= self.part:
            self.s3.download_file(self.bucket, key, str(dst), Config=self.tc)
            return
        for attempt in range(1, GET_TRIES + 1):
            body = None
            try:
                body = self.s3.get_object(Bucket=self.bucket, Key=key)["Body"]
                with open(dst, "wb") as fh:
                    for chunk in iter(lambda: body.read(MB), b""):
                        fh.write(chunk)
                return
            except self.again:
                if attempt == GET_TRIES:
                    raise
            finally:
                if body is not None:
                    body.close()

    def copy(self, src, dst):
        self.s3.copy({"Bucket": self.bucket, "Key": src}, self.bucket, dst,
                     Config=self.tc)

    def delete(self, key):
        self.s3.delete_object(Bucket=self.bucket, Key=key)

    def get_bytes(self, key):
        try:
            return self.s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        except self.ClientError as e:
            if self._missing(e):
                return None
            raise

    def put_bytes(self, key, data):
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=data)


def make_bucket(local_bucket, workers, quick=False):
    """A folder standing in for the bucket, or R2 through keys.r2() -- never R2
    while NO_BUCKET is set, which preflight sets for everything it runs."""
    if local_bucket:
        return FolderBucket(local_bucket)
    if os.environ.get(NO_BUCKET):
        raise Failed(f"{NO_BUCKET} is set (preflight sets it for everything it runs), so "
                     "nothing here reaches the real bucket; --local-bucket FOLDER does")
    import keys
    return R2Bucket(keys.r2(), workers, quick=quick)


def home(root):
    """Whether root is the repository that holds secrets.json -- the one
    whose refusals are the real ones, and whose pull records a read of the
    real bucket. A temp folder with a stand-down file in it is not, and
    neither is a checkout with no secrets.json in it: keys.PATH names the
    file at the checkout's root whether it is there or not, so a worktree or
    a fresh clone would otherwise count as home."""
    import keys
    p = Path(keys.PATH)
    return p.exists() and Path(root).resolve() == p.resolve().parent


def open_bucket(a, preview=False):
    """The bucket named on the command line or by keys.r2(). With preview, a
    dry run that cannot reach it compares with an empty bucket and says so.
    A dry run's folder bucket is not created."""
    if a.local_bucket:
        return FolderBucket(a.local_bucket, create=not getattr(a, "dry_run", False))
    try:
        return make_bucket(None, a.workers)
    except (Failed, SystemExit) as e:
        if preview and a.dry_run:
            msg = str(e)
            return NotAsked("no R2 credentials here" if "R2_" in msg else
                            "boto3 is not installed" if "boto3" in msg else
                            msg.splitlines()[0][:80])
        raise Failed(str(e))


# ------------------------------------------------------- what the bucket holds --

def read_manifest(bucket, name):
    """(doc, raw) for the bucket's manifest; (None, None) when it has none."""
    key = MANIFEST.format(name)
    try:
        raw = bucket.get_bytes(key)
    except Exception as e:                                      # noqa: BLE001
        raise Failed(f"could not read {key} from {bucket.describe()}: "
                     f"{type(e).__name__}: {e}")
    if raw is None:
        return None, None
    try:
        doc = json.loads(raw.decode("utf-8"))
        if not isinstance(doc.get("files"), dict):
            raise ValueError("no files table")
    except (ValueError, AttributeError) as e:
        raise Failed(f"{key} in {bucket.describe()} will not read ({e}); nothing "
                     "was changed")
    return doc, raw


class Replacer:
    """Copies an object to replaced/<date>/<prefix>/<path> before it is
    overwritten or removed. A path replaced twice in a day keeps both: the
    second copy takes the time as a suffix rather than overwrite the first."""

    def __init__(self, bucket, day):
        self.bucket, self.day = bucket, day
        self.stamp = datetime.now().strftime("%H%M%S")
        self.taken = set(bucket.list(f"replaced/{day}/"))
        self.lock = threading.Lock()
        self.n = 0

    def keep(self, key):
        dst = f"replaced/{self.day}/{key}"
        with self.lock:
            if dst in self.taken:
                dst = f"{dst}~{self.stamp}"
            self.taken.add(dst)
        self.bucket.copy(key, dst)
        with self.lock:
            self.n += 1
        return dst


def write_manifest(bucket, name, changes, removed, by, replacer, keep_old=True):
    """Merge this run's changes into the bucket's manifest as it stands NOW,
    so what another machine recorded meanwhile is kept, and put it back. The
    copy it replaces goes to replaced/ like anything else -- except a
    checkpoint's, which only ever adds to the one it replaces."""
    cur, raw = read_manifest(bucket, name)
    files = dict((cur or {}).get("files", {}))
    files.update(changes)
    for p in removed:
        files.pop(p, None)
    doc = {"prefix": name, "written": datetime.now().isoformat(timespec="seconds"),
           "by": by, "count": len(files),
           "bytes": sum(e["size"] for e in files.values()),
           "files": dict(sorted(files.items()))}
    key = MANIFEST.format(name)
    if raw is not None and keep_old:
        replacer.keep(key)
    bucket.put_bytes(key, json.dumps(doc, indent=0).encode("utf-8"))
    return doc


# -------------------------------------------------------------- transfers --

class Progress:
    def __init__(self, what, n, total):
        self.what, self.n, self.total = what, n, total
        self.done = self.bytes = 0
        self.t0 = self.last = time.time()
        self.lock = threading.Lock()

    def tick(self, size):
        with self.lock:
            self.done += 1
            self.bytes += size
            now = time.time()
            if now - self.last < 30:
                return
            self.last = now
            done, got = self.done, self.bytes
            rate = got / max(1.0, now - self.t0)
        left = (self.total - got) / rate if rate else 0
        say(f"  {self.what} {done:,} of {self.n:,} files, {human(got)} of "
            f"{human(self.total)}, {human(rate)}/s"
            + (f", about {left / 3600:.1f} h left" if left > 5400 else
               f", about {left / 60:.0f} min left" if left > 90 else ""))


class Checkpoint:
    """Records each file as it lands, and writes the manifest every
    CHECKPOINT seconds, so an interrupted run resumes rather than restarts."""

    def __init__(self, bucket, name, by, replacer, base=None):
        self.bucket, self.name, self.by, self.replacer = bucket, name, by, replacer
        self.done = dict(base or {})
        self.lock = threading.Lock()
        self.last = time.time()
        self.writing = False
        self.first = True

    def __call__(self, rel, ent):
        with self.lock:
            self.done[rel] = ent
            if self.writing or time.time() - self.last < CHECKPOINT:
                return
            self.writing = True
            snap, first = dict(self.done), self.first
        try:
            write_manifest(self.bucket, self.name, snap, [], self.by + " (in progress)",
                           self.replacer, keep_old=first)
            with self.lock:
                self.first = False
        except Exception as e:                                  # noqa: BLE001
            say(f"  (progress not recorded this time: {type(e).__name__}: {e})")
        finally:
            with self.lock:
                self.last, self.writing = time.time(), False


def send(bucket, root, prefix, todo, remote_keys, replacer, workers, record=None):
    """Upload {rel: entry} under prefix/, keeping any object it replaces.
    Returns ({rel: entry} sent, [failures])."""
    sent, bad = {}, []
    lock = threading.Lock()
    prog = Progress("sent", len(todo), sum(e["size"] for e in todo.values()))

    def one(item):
        rel, ent = item
        key = f"{prefix}/{rel}"
        try:
            src = local(root, rel)
            st = src.stat()
            if st.st_size != ent["size"] or st.st_mtime_ns != ent["mtime_ns"]:
                raise OSError("it changed while this ran; the next run sends it")
            if key in remote_keys:
                replacer.keep(key)
            bucket.put_file(src, key, {"sha256": ent["sha256"],
                                       "mtime_ns": str(ent["mtime_ns"])})
        except Exception as e:                                  # noqa: BLE001
            with lock:
                bad.append(f"{rel}: {type(e).__name__}: {e}")
            return
        with lock:
            sent[rel] = ent
        prog.tick(ent["size"])
        if record:
            record(rel, ent)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, sorted(todo.items())))
    return sent, bad


def resumed(bucket, prefix, entries, known, remote_keys):
    """Objects in the bucket the manifest does not know, left by a run that
    stopped before it recorded them. Where one holds the same bytes -- its own
    sha256 says so -- it is recorded, not sent again, and not moved to
    replaced/ as though it were something older."""
    have = {}
    for rel, ent in entries.items():
        key = f"{prefix}/{rel}"
        if rel in known or remote_keys.get(key) != ent["size"]:
            continue
        if (bucket.head(key) or {}).get("sha256") == ent["sha256"]:
            have[rel] = ent
    return have


def diff(entries, known, have, prefix, remote_keys):
    """(to send, unchanged): a file is unchanged when what the bucket holds
    under its key has its size and sha256. A manifest entry whose object has
    gone from the bucket is sent again rather than trusted."""
    todo, same = {}, []
    for rel, ent in entries.items():
        was = have.get(rel) or (known.get(rel) if f"{prefix}/{rel}" in remote_keys
                                else None)
        if was and was["sha256"] == ent["sha256"] and was["size"] == ent["size"]:
            same.append(rel)
        else:
            todo[rel] = ent
    return todo, same


# ----------------------------------------------------------------- guards --

class machine_lock:
    """One cloud.py at a time on a machine: two would each write a manifest
    from what they alone had seen."""

    def __init__(self, root):
        self.path = local(root, LOCK)

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists() and time.time() - self.path.stat().st_mtime < 180:
            held = self.path.read_text(encoding="utf-8", errors="replace").strip()
            raise Failed(f"{LOCK} is held ({held}): another cloud.py is running "
                         "here. Wait for it.")
        self.path.write_text(f"pid {os.getpid()} since {datetime.now():%H:%M}",
                             encoding="utf-8")
        self.stop = threading.Event()

        def beat():
            while not self.stop.wait(60):
                try:
                    os.utime(self.path, None)
                except OSError:
                    pass
        threading.Thread(target=beat, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.path.unlink(missing_ok=True)
        return False


def quiet_disk(root):
    """A build or a nightly rewriting the outputs right now would have this
    send a file half written. build_all touches .build.lock every 30 seconds
    and nightly.py holds .nightly.lock for the night."""
    for name, live in ((".build.lock", 180), (".nightly.lock", 6 * 3600)):
        p = local(root, name)
        if p.exists() and time.time() - p.stat().st_mtime < live:
            raise Failed(f"{name} is fresh: a build or a nightly is writing the "
                         "files this would send. Run this when it has finished.")


def removal_ok(n, total, allow):
    return allow or n <= max(1, min(REMOVE_MAX, int(total * REMOVE_SHARE)))


def show(label, rels, sizes, limit=8):
    if not rels:
        return
    say(f"  {label}: {len(rels):,} files, {human(sum(sizes.get(r, 0) for r in rels))}")
    for r in sorted(rels)[:limit]:
        say(f"      {r}")
    if len(rels) > limit and limit:
        say(f"      ... and {len(rels) - limit:,} more")


def sizes_of(entries):
    return {r: e["size"] for r, e in entries.items()}


# --------------------------------------------------------------- commands --

def cmd_kit_list(a, root):
    kit = load_kit(root)
    files, missing, held = kit_files(root, kit)
    sizes = {p: local(root, p).stat().st_size for p in files}
    for p in sorted(files):
        print(f"{sizes[p]}\t{p}" if a.sizes else p)
    err = sys.stderr
    if a.sizes:
        for e in kit["kit"]:
            mine = [p for p in files if entry_matches(e, p)]
            print(f"  {len(mine):>7,} files {human(sum(sizes[p] for p in mine)):>12}  "
                  f"[{e['owner']}] {e['what'][:72]}", file=err)
    print(f"kit: {len(files):,} files, {human(sum(sizes.values()))} "
          f"({sum(1 for o in files.values() if o == 'night'):,} the night's, "
          f"{sum(1 for o in files.values() if o == 'laptop'):,} the laptop's)",
          file=err, flush=True)
    if held:
        print(f"  {len(held):,} matched and held back by the never list: "
              + ", ".join(held[:5]), file=err)
    if missing:
        raise Failed(f"{len(missing)} entr{'y' if len(missing) == 1 else 'ies'} of "
                     f"{KIT_FILE} match nothing here: {', '.join(missing[:8])}")


def cmd_seed_kit(a, root):
    kit = load_kit(root)
    quiet_disk(root)
    files, missing, _ = kit_files(root, kit)
    if missing:
        raise Failed(f"not sending a partial kit: {', '.join(missing[:8])} "
                     f"{'is' if len(missing) == 1 else 'are'} missing here, and a kit "
                     "without them builds a smaller site that passes its own checks.")
    bucket = open_bucket(a, preview=True)
    hashes = Hashes(root)
    say(f"seed-kit: {len(files):,} files in {KIT_FILE}; reading them")
    entries, bad = hash_all(hashes, sorted(files), a.workers, "kit files")
    hashes.save()
    if bad:
        raise Failed(f"{len(bad)} kit files would not read: {'; '.join(bad[:4])}")
    man, _ = read_manifest(bucket, "kit")
    known = (man or {}).get("files", {})
    remote = bucket.list("kit/")
    have = resumed(bucket, "kit", entries, known, remote)
    todo, same = diff(entries, known, have, "kit", remote)
    # The night's own files: sent while the bucket's kit has none, never over
    # a copy the kit records -- which, after the first night, is the night's.
    kept = [r for r in todo if files[r] == "night" and r in known
            and f"kit/{r}" in remote]
    for r in kept:
        todo.pop(r)
    # --only: the files it names and nothing else, as the term turn sends the
    # frozen term (and as the laptop's evening job sent the caption results
    # until 8 October 2026, which are the night's now and so held above).
    # Every other change here waits, and its copy in the bucket, and its
    # manifest entry, stand.
    held = []
    if getattr(a, "only", None):
        pats = [glob_re(g) for g in a.only]
        held = [r for r in todo if not any(p.match(r) for p in pats)]
        for r in held:
            todo.pop(r)
    elsewhere = [r for r in known if r not in entries]
    total = sum(e["size"] for e in entries.values())
    say(f"  {'first seed of' if man is None else 'the kit is already in'} "
        f"{bucket.describe()}: {len(entries):,} files, {human(total)} here")
    sz = sizes_of(entries)
    show("to send", list(todo), sz)
    show("unchanged, not sent", same, sz, limit=0)
    show("the night's own; its copy in the bucket stands", kept, sz)
    show("changed here and not named by --only; its copy in the bucket stands", held, sz)
    show("in the bucket's kit and not here; left as they are", elsewhere,
         {r: known[r]["size"] for r in elsewhere})
    if a.dry_run:
        say(f"--dry-run: nothing sent. {len(todo):,} files, "
            f"{human(sum(e['size'] for e in todo.values()))} would go to kit/ in "
            f"{bucket.describe()}.")
        return
    day = f"{datetime.now():%Y-%m-%d}"
    rep = Replacer(bucket, day)
    ck = Checkpoint(bucket, "kit", "seed-kit", rep, base=have)
    sent, fails = send(bucket, root, "kit", todo, remote, rep, a.workers, record=ck)
    doc = write_manifest(bucket, "kit", {**have, **sent}, [], "seed-kit", rep,
                         keep_old=ck.first)
    say(f"seed-kit: sent {len(sent):,} files, "
        f"{human(sum(e['size'] for e in sent.values()))}; {len(same):,} unchanged; "
        f"{len(kept):,} left as the night has them; {rep.n:,} older copies kept "
        f"under replaced/{day}/")
    say(f"  {MANIFEST.format('kit')}: {doc['count']:,} files, {human(doc['bytes'])}")
    if fails:
        raise Failed(f"{len(fails)} of {len(todo):,} files did not send, so the kit "
                     f"in the bucket is short: {'; '.join(fails[:4])}. Run seed-kit "
                     "again: what did send is recorded and will not go twice.")


def cmd_kit_down(a, root):
    kit = load_kit(root)
    bucket = open_bucket(a)
    man, _ = read_manifest(bucket, "kit")
    if man is None:
        raise Failed(f"{bucket.describe()} has no {MANIFEST.format('kit')}: the "
                     "laptop's seed-kit has not run, so there is no kit to take.")
    want = man["files"]
    # What the kit's definition requires and the bucket does not hold is the
    # same partial kit as a failed download, and is found before one.
    short = []
    for e in kit.get("kit", []):
        if e.get("optional"):
            continue
        short += [p for p in e.get("paths", []) if p not in want]
        short += [g for g in e.get("globs", [])
                  if not any(glob_re(g).match(p) for p in want)]
    rec_path = local(root, KIT_RECORD)
    prev = {}
    if rec_path.exists():
        try:
            prev = json.loads(rec_path.read_text(encoding="utf-8")).get("files", {})
        except (OSError, ValueError):
            prev = {}
    todo, here, clash = {}, [], []
    for rel, ent in want.items():
        f = local(root, rel)
        if not f.exists():
            todo[rel] = ent
            continue
        sha = sha256_of(f)
        if sha == ent["sha256"] and f.stat().st_size == ent["size"]:
            here.append(rel)
        elif rel in prev and prev[rel][1] == sha:
            todo[rel] = ent             # an earlier kit-down's copy: safe to replace
        else:
            clash.append(rel)           # this machine's own: left alone
    total = sum(e["size"] for e in want.values())
    say(f"kit-down: {len(want):,} files, {human(total)} in kit/ of "
        f"{bucket.describe()}; {len(todo):,} to fetch, {len(here):,} already here")
    if a.dry_run:
        say(f"--dry-run: nothing fetched. {len(todo):,} files, "
            f"{human(sum(e['size'] for e in todo.values()))} would come down; "
            f"{len(clash):,} here differ from the kit; the definition requires "
            f"{len(short):,} the bucket lacks.")
        return
    got, bad, failed = set(), [], []
    lock = threading.Lock()
    prog = Progress("fetched", len(todo), sum(e["size"] for e in todo.values()))

    def one(item):
        rel, ent = item
        dst = local(root, rel)
        tmp = dst.with_name(dst.name + ".part")
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            bucket.get_file(f"kit/{rel}", tmp, size=ent["size"])
            size, sha = tmp.stat().st_size, sha256_of(tmp)
            if size != ent["size"] or sha != ent["sha256"]:
                raise OSError(f"arrived as {size:,} bytes, sha256 {sha[:12]}; the "
                              f"manifest says {ent['size']:,}, {ent['sha256'][:12]}")
            swap(tmp, dst)
            ns = int(ent.get("mtime_ns") or 0)
            if ns:
                os.utime(dst, ns=(ns, ns))
        except Exception as e:                                  # noqa: BLE001
            tmp.unlink(missing_ok=True)
            with lock:
                bad.append(f"{rel}: {type(e).__name__}: {e}")
                failed.append(item)
            return
        with lock:
            got.add(rel)
        prog.tick(size)
    # The largest first, so that the few big files are under way while the
    # many small ones come down beside them, rather than last and alone.
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(one, sorted(todo.items(), key=lambda kv: (-kv[1]["size"], kv[0]))))
    # ONE MORE ASK, ONE FILE AT A TIME (25 November 2026). R2 answered a dev
    # dry run's kit-down with "ServiceUnavailable: Reduce your rate of
    # simultaneous reads on the same object" for 9 of 36,255 files, after
    # botocore's own ten tries each, and the night stopped on a short kit
    # (run 45678782588). What did not arrive in the first pass is asked for
    # again once, after a pause, one file at a time; only what fails that ask
    # too makes the kit short, and the night still stops on it.
    if failed:
        say(f"kit-down: {len(failed):,} files did not arrive in the first pass; asking for "
            f"them again, one at a time, after {SECOND_PASS_PAUSE} s")
        time.sleep(SECOND_PASS_PAUSE)
        again = sorted(failed, key=lambda kv: kv[0])
        failed.clear()
        bad.clear()
        for item in again:
            one(item)
        say(f"kit-down: {len(again) - len(failed):,} of them arrived on the second ask")
    # THE RECORD: what arrived, which kit-up compares the night's files with,
    # and which build_all.py reads as "this folder is built from the kit".
    now = datetime.now()
    arrived = {r: [want[r]["size"], want[r]["sha256"], int(want[r].get("mtime_ns") or 0)]
               for r in sorted(set(here) | got)}
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    rec_path.write_text(json.dumps({
        "at": now.isoformat(timespec="seconds"), "date": f"{now:%Y-%m-%d}",
        "epoch": time.time(), "manifest_written": man.get("written"),
        "files": arrived}), encoding="utf-8")
    say(f"kit-down: fetched {len(got):,} files, {human(sum(want[r]['size'] for r in got))}; "
        f"{len(here):,} were already here; every one checked against its size and "
        "sha256")
    problems = []
    if bad:
        problems.append(f"{len(bad)} files did not arrive whole: {'; '.join(bad[:4])}.")
    if clash:
        problems.append(f"{len(clash)} files here differ from the kit and were left "
                        f"as they are, kit-down being for an empty machine: "
                        f"{', '.join(clash[:4])}.")
    if short:
        problems.append(f"{KIT_FILE} requires {', '.join(short[:6])}, and the "
                        "bucket's kit holds none of it: run seed-kit on the laptop.")
    if problems:
        raise Failed("THE KIT IS SHORT. " + " ".join(problems)
                     + " A partial kit builds a smaller site that passes its own checks.")


def log_files(root, kit, since):
    never = never_rx(kit)
    out = set()
    for g in (kit.get("logs") or {}).get("globs", []):
        for rel in expand(root, g):
            if not any(rx.match(rel) for rx in never) \
                    and local(root, rel).stat().st_mtime >= since - 1:
                out.add(rel)
    return sorted(out)


def put_logs(bucket, root, logs, day, sub=None):
    """The logs to logs/<day>/, or a dry night's to logs/<day>/<sub>/."""
    sent, bad = [], []
    folder = f"logs/{day}/{sub}/" if sub else f"logs/{day}/"
    existing = bucket.list(folder)
    stamp = datetime.now().strftime("%H%M%S")
    for rel in logs:
        key = f"{folder}{rel.rsplit('/', 1)[-1]}"
        if key in existing:
            key = f"{key}~{stamp}"
        try:
            bucket.put_file(local(root, rel), key, {})
            sent.append(rel)
        except Exception as e:                                  # noqa: BLE001
            bad.append(f"{rel} (log): {type(e).__name__}: {e}")
    return sent, bad


def state_present(root, kit):
    return [s for s in kit.get("state", []) if local(root, s["path"]).is_file()]


def _sha(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def load_state_record(root):
    """What the bucket held of each state file when this machine last took
    them down or sent them: {"files": {key: sha256 or None}, "cleared": {...}},
    or None when this machine has no such record."""
    try:
        d = json.loads(local(root, STATE_RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and isinstance(d.get("files"), dict) else None


def save_state_record(root, rec):
    p = local(root, STATE_RECORD)
    p.parent.mkdir(parents=True, exist_ok=True)
    rec["at"] = datetime.now().isoformat(timespec="seconds")
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    swap(tmp, p)


def state_up(bucket, root, kit, rep, day, only=None):
    """Send each state file this machine changed, and nothing it merely holds.
    `only`, a dry night's: the keys it may send, and no other is even read.

    ONE WRITER, AGAIN. Both machines hold these files, and a copy taken down
    last night is not news: sent back, it would put last night's census over
    tonight's. So a file goes up where the bucket holds none, or where it
    changed here since this machine took it down and did not change in the
    bucket. Where both changed, the bucket's stands and this machine's is
    kept under replaced/<day>/state-conflict/ -- a failure, except for a
    refusal on both sides, which is one fact however it arrived. A file
    cleared from the bucket by a person is never sent back, and one absent
    here is never removed there: a refusal is cleared by a person, not by a
    machine that happens not to hold it. Returns (sent, bytes, unchanged,
    notes, failures).
    """
    rec = load_state_record(root)
    base = dict((rec or {}).get("files", {}))
    cleared = dict((rec or {}).get("cleared", {}))
    n = size = same = 0
    notes, bad = [], []
    for s in state_present(root, kit):
        key, obj = s["key"], f"state/{s['key']}"
        if only is not None and key not in only:
            continue
        try:
            data = local(root, s["path"]).read_bytes()
            mine = _sha(data)
            old = bucket.get_bytes(obj)
            theirs = _sha(old)
            if theirs == mine:
                same += 1
                base[key] = mine
                continue
            if cleared.get(key) == mine:
                notes.append(f"{s['path']} is the {key} a person cleared from the "
                             "bucket, and is not sent back")
                continue
            known = rec is not None and key in base
            was = base.get(key) if known else None
            if old is None:
                if known and was is not None and was == mine:
                    notes.append(f"{s['path']} was removed from the bucket after this "
                                 "machine took it down, and is not sent back")
                    continue
            elif not known:
                bad.append(f"{obj}: the bucket holds another copy and this machine "
                           "has no record of taking it down; run state-down first")
                continue
            elif mine == was:
                notes.append(f"{obj}: the bucket's is newer than this machine's copy, "
                             "which is left as it is")
                continue
            elif theirs != was:
                kept = f"replaced/{day}/state-conflict/{key}"
                bucket.put_bytes(kept, data)
                if key == "refused.json":
                    notes.append(f"a refusal is on file in the bucket and here; the "
                                 f"bucket's stands, this machine's is at {kept}")
                else:
                    bad.append(f"{obj} changed in the bucket and here since this "
                               f"machine took it down; the bucket's stands, this "
                               f"machine's is at {kept}")
                continue
            if old is not None:
                rep.keep(obj)
            bucket.put_bytes(obj, data)
            base[key] = mine
            n += 1
            size += len(data)
        except Exception as e:                                  # noqa: BLE001
            bad.append(f"{obj}: {type(e).__name__}: {e}")
    save_state_record(root, {"files": base, "cleared": cleared})
    return n, size, same, notes, bad


def cmd_kit_up(a, root):
    kit = load_kit(root)
    rec_path = local(root, KIT_RECORD)
    if not rec_path.exists():
        raise Failed(f"no {KIT_RECORD}: kit-up sends what changed since kit-down, "
                     "and this machine has no record of a kit-down.")
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    before = rec.get("files", {})
    day = rec.get("date") or f"{datetime.now():%Y-%m-%d}"
    files, _, _ = kit_files(root, kit)
    bucket = open_bucket(a)
    hashes = Hashes(root)
    # Unchanged since kit-down, by size and date, needs no reading.
    entries, maybe = {}, []
    for rel in sorted(files):
        st = local(root, rel).stat()
        b = before.get(rel)
        if b and b[0] == st.st_size and b[2] == st.st_mtime_ns:
            entries[rel] = {"size": b[0], "sha256": b[1], "mtime_ns": b[2]}
        else:
            maybe.append(rel)
    got, bad = hash_all(hashes, maybe, a.workers, "changed files")
    entries.update(got)
    if bad:
        raise Failed(f"{len(bad)} kit files would not read: {'; '.join(bad[:4])}")
    changed = [r for r, e in entries.items()
               if r not in before or before[r][1] != e["sha256"]]
    night = [r for r in changed if files[r] == "night"]
    theirs = [r for r in changed if files[r] == "laptop"]
    gone = [r for r in before if r not in files and not local(root, r).exists()
            and owner_of(kit, r) == "night"]
    # --hold RUN, a New term run's: what the night changed waits under
    # nights/RUN/kit/ and kit/ keeps the copies it had, until kit-release.
    hold = getattr(a, "hold", None)
    waiting, gone_waiting = [], []
    if hold:
        hprefix, hkey = _held_keys(hold)
        waiting = [r for r in night if held_back(kit, r)]
        night = [r for r in night if r not in waiting]
        gone_waiting = [r for r in gone if held_back(kit, r)]
        gone = [r for r in gone if r not in gone_waiting]
    # A DRY RUN SENDS BACK ONLY WHAT IT FETCHED (the docstring): the rest of
    # what it changed is its branch's code's work, and stays out of kit/.
    dry = dry_night(a)
    kept_back, unserved, gone_left = [], [], []
    held_off = None
    if dry:
        if hold:
            # A NEW TERM RUN TICKED WITH DRY RUN -- the Dry run box is ticked
            # unless a person unticks it -- gets --hold from the workflow, and
            # nightly.py refuses it before it asks for anything. Nothing is
            # held, and nothing of the kit goes back for it, not even a day
            # file: only its logs, apart, and a dry run's state. (Until the
            # review of 7 October 2026 this failed, and the refused run's logs
            # never reached the bucket.)
            held_off, hold = hold, None
            night, gone = night + waiting, gone + gone_waiting
            waiting, gone_waiting = [], []
        archived = [glob_re(g) for g in (kit.get("dry_run") or {}).get("globs", [])]
        sendable = [] if held_off else [r for r in night if dry_sends(kit, root, r, before)]
        unserved = [r for r in night if r not in sendable and any(x.match(r) for x in archived)]
        kept_back = [r for r in night if r not in sendable and r not in unserved]
        night, gone_left, gone = sendable, gone, []
    man, _ = read_manifest(bucket, "kit")
    cur = (man or {}).get("files", {})
    # The bucket's copy must still be the one this machine took down -- or
    # already be this very file, from a kit-up of the same night that is
    # being run again. Anything else is another writer's.
    there = {r: (cur.get(r) or {}).get("sha256") for r in night}
    already = [r for r in night if there[r] == entries[r]["sha256"]]
    conflict = [r for r in night if r not in already
                and there[r] != (before[r][1] if r in before else None)]
    night = [r for r in night if r not in conflict and r not in already]
    since = max(rec.get("epoch") or 0, rec.get("logs_sent") or 0)
    logs = log_files(root, kit, since)
    here_state = state_present(root, kit)
    sz = sizes_of(entries)
    say(f"kit-up: {len(files):,} kit files here; {len(changed):,} changed or new "
        f"since kit-down at {rec.get('at', '?')}")
    show("the night's, to send", night, sz)
    show("the laptop's, changed here and not sent: the laptop owns them", theirs, sz)
    show("changed in the bucket since kit-down; its copy stands and this "
         "machine's goes to replaced/", conflict, sz)
    show("the night's, gone since kit-down", gone, {r: before[r][0] for r in gone})
    if hold:
        say(f"  --hold {hold}: a New term run. What it changed stays out of kit/ until "
            f"its build is published (kit-release --run {hold})")
        show(f"the night's, to wait under {hprefix}/", waiting, sz)
        show("the night's, gone since kit-down; the removal waits too", gone_waiting,
             {r: before[r][0] for r in gone_waiting})
    if dry:
        say("  a dry run: only what it fetched goes back -- the archive's copies of what the "
            f"export served tonight, each read against its name -- and its logs go to "
            f"logs/{day}/{DRY_LOGS}/; of the state only "
            + (", ".join((kit.get("dry_run") or {}).get("state", [])) or "nothing"))
        if held_off:
            say(f"  --hold {held_off} on a dry run: a New term run ticked with Dry run, which "
                "nightly.py refuses, so nothing is held and nothing of the kit goes back")
        show("kept back: what the run's own code made or chose -- the day's files it "
             "installed, the archive's index and day records, the outputs a build carries -- "
             "which main's next night would read", kept_back, sz)
        show("kept back: archive copies kit-down brought, or whose bytes are not what their "
             "names say", unserved, sz)
        show("gone since kit-down, and left in kit/: a dry run removes nothing", gone_left,
             {r: before[r][0] for r in gone_left})
    say(f"  logs for logs/{day}/{DRY_LOGS + '/' if dry else ''}: {len(logs):,} files, "
        f"{human(sum(local(root, r).stat().st_size for r in logs))}; state files "
        f"here: {len(here_state)}")
    if not removal_ok(len(gone) + len(gone_waiting), len(before), a.allow_removals):
        raise Failed(f"{len(gone) + len(gone_waiting):,} of the night's kit files are gone since kit-down, "
                     "more than a night removes. Nothing was sent. "
                     "--allow-removals if it is meant.")
    if a.dry_run:
        say(f"--dry-run: nothing sent. {len(night):,} files, "
            f"{human(sum(sz[r] for r in night))} would go to kit/; {len(gone):,} "
            f"would move to replaced/; {len(logs):,} logs; state compared and sent "
            "where it differs."
            + (f" {len(waiting):,} files, {human(sum(sz[r] for r in waiting))} would "
               f"wait under {hprefix}/." if hold else ""))
        return
    rep = Replacer(bucket, day)
    remote = bucket.list("kit/")
    sent, fails = send(bucket, root, "kit", {r: entries[r] for r in night}, remote,
                       rep, a.workers)
    for r in conflict:
        try:
            bucket.put_file(local(root, r), f"replaced/{day}/kit-conflict/{r}",
                            {"sha256": entries[r]["sha256"],
                             "mtime_ns": str(entries[r]["mtime_ns"])})
        except Exception as e:                                  # noqa: BLE001
            fails.append(f"{r} (the conflicting copy): {type(e).__name__}: {e}")
    removed = []
    for r in gone:
        try:
            if f"kit/{r}" in remote:
                rep.keep(f"kit/{r}")
                bucket.delete(f"kit/{r}")
            removed.append(r)
        except Exception as e:                                  # noqa: BLE001
            fails.append(f"{r} (moving to replaced/): {type(e).__name__}: {e}")
    held = None
    if hold:
        # The waiting files, each under the run's own prefix, then the record
        # of them -- written only when every one arrived, so that kit-release
        # never moves half a night into kit/. kit/ and its manifest are not
        # touched for any of them, and neither is this machine's record of
        # what it took down: they are not in the kit.
        there_h = bucket.list(f"nights/{hold}/")
        want = {r: entries[r] for r in waiting}
        have = [r for r, e in want.items()
                if there_h.get(f"{hprefix}/{r}") == e["size"]
                and (bucket.head(f"{hprefix}/{r}") or {}).get("sha256") == e["sha256"]]
        hsent, hfail = send(bucket, root, hprefix,
                            {r: e for r, e in want.items() if r not in have},
                            there_h, rep, a.workers)
        fails += [f"{f} (to wait under {hprefix}/)" for f in hfail]
        if not hfail:
            held = {"run": hold, "day": day,
                    "written": datetime.now().isoformat(timespec="seconds"),
                    "files": dict(sorted(want.items())),
                    "base": {r: (before[r][1] if r in before else None)
                             for r in sorted(set(want) | set(gone_waiting))},
                    "removed": sorted(gone_waiting)}
            try:
                if hkey in there_h:
                    rep.keep(hkey)
                bucket.put_bytes(hkey, json.dumps(held, indent=1).encode("utf-8"))
            except Exception as e:                              # noqa: BLE001
                held = None
                fails.append(f"{hkey}: {type(e).__name__}: {e}")
    doc = write_manifest(bucket, "kit", sent, removed, "kit-up", rep)
    # What this machine now holds in common with the bucket: a second kit-up
    # the same night starts from here, not from what came down.
    for r, e in list(sent.items()) + [(r, entries[r]) for r in already]:
        before[r] = [e["size"], e["sha256"], e["mtime_ns"]]
    for r in removed:
        before.pop(r, None)
    rec["files"] = before
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    lsent, lfail = put_logs(bucket, root, logs, day, DRY_LOGS if dry else None)
    if not lfail:
        rec["logs_sent"] = time.time()
        rec_path.write_text(json.dumps(rec), encoding="utf-8")
    sn, sbytes, ssame, snotes, sfail = state_up(
        bucket, root, kit, rep, day,
        only=(kit.get("dry_run") or {}).get("state", []) if dry else None)
    fails += lfail + sfail
    for note in snotes:
        say(f"  state: {note}")
    say(f"kit-up: sent {len(sent):,} files, "
        f"{human(sum(e['size'] for e in sent.values()))}; moved {len(removed):,} to "
        f"replaced/; {len(lsent):,} logs, "
        f"{human(sum(local(root, r).stat().st_size for r in lsent))}; {sn} state "
        f"files sent, {ssame} unchanged, {human(sbytes)}; {rep.n:,} older copies "
        f"kept under replaced/{day}/")
    say(f"  {MANIFEST.format('kit')}: {doc['count']:,} files, {human(doc['bytes'])}")
    if dry:
        say(f"  a dry run: {len(kept_back) + len(unserved):,} changed files kept back, "
            f"{len(gone_left):,} gone and left in kit/")
    if hold:
        say(f"  held for run {hold}: " + (
            f"{len(held['files']):,} files, "
            f"{human(sum(e['size'] for e in held['files'].values()))}, wait under "
            f"{hprefix}/ and are not in kit/; {hkey} lists them"
            + (f", and {len(held['removed']):,} removals" if held["removed"] else "")
            if held is not None else
            f"NOT RECORDED. {hkey} was not written, so kit-release has nothing to release"))
    if fails or conflict:
        raise Failed(
            (f"{len(fails)} did not send: {'; '.join(fails[:4])}. " if fails else "")
            + (f"{len(conflict)} kit file(s) changed in the bucket after this machine "
               f"took them down, which is two writers for one file: "
               f"{', '.join(conflict[:4])}. The bucket's copy stands; this machine's "
               f"is under replaced/{day}/kit-conflict/." if conflict else ""))


def cmd_state_up(a, root):
    kit = load_kit(root)
    here = state_present(root, kit)
    # A dry night's: only a refusal, a hold and its own verdict (the docstring).
    only = (kit.get("dry_run") or {}).get("state", []) if dry_night(a) else None
    if only is not None:
        here = [s for s in here if s["key"] in only]
        say("state-up: a dry run, so only " + (", ".join(only) or "nothing")
            + " may go; never the census, the night's verdict, the week's or the "
              "first-seen ledger")
    bucket = open_bucket(a)
    if a.dry_run:
        say(f"--dry-run: nothing sent. {len(here)} state files here would be "
            f"compared with state/ and sent where they differ: "
            + (", ".join(s["path"] for s in here) or "none"))
        return
    day = f"{datetime.now():%Y-%m-%d}"
    rep = Replacer(bucket, day)
    n, size, same, notes, bad = state_up(bucket, root, kit, rep, day, only=only)
    for note in notes:
        say(f"  {note}")
    unsent = unsent_after(bucket, root)
    if unsent:
        bad.append(unsent)
    say(f"state-up: {len(here)} state files here; sent {n}, {human(size)}; {same} "
        f"unchanged; {rep.n} older copies kept under replaced/")
    if bad:
        raise Failed(f"{len(bad)} state files did not send: {'; '.join(bad)}")


def write_unsent(root, why):
    """archive/cloud/refusal-unsent.json, saying why the refusal on file here
    is not in the bucket -- the shape refusal.tell_the_bucket writes."""
    p = local(root, UNSENT)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "epoch": time.time(),
                             "refusal": "archive/refused.json", "why": str(why)[:300]},
                            indent=1), encoding="utf-8")


def _who(doc):
    return f"{doc.get('where') or '?'} at {doc.get('at') or '?'}"


def unsent_after(bucket, root):
    """The sentence for a refusal met here that the bucket was never told of,
    or "". The marker goes once the bucket holds THIS refusal, or there is
    none here any more. While the bucket holds another one it stays, and is
    said, but is no failure: the night stops at any refusal the bucket holds,
    so this one waits behind it rather than being lost -- until a person
    lifts that one, when send-refusal sends this."""
    marker = local(root, UNSENT)
    if not marker.exists():
        return ""
    here = local(root, _refusal_entry(load_kit(root))["path"])
    mine = here.read_bytes() if here.exists() else None
    theirs = bucket.get_bytes("state/refused.json")
    cleared = ((load_state_record(root) or {}).get("cleared") or {}).get("refused.json")
    if mine is None or (theirs is not None and theirs == mine) or cleared == _sha(mine):
        marker.unlink(missing_ok=True)
        say(f"  {UNSENT}: " + ("there is no refusal on file here any more" if mine is None else
                               "the bucket holds this refusal, so the night stops at it"
                               if theirs == mine else
                               "a person cleared this refusal from the bucket")
            + "; the marker is lifted")
        return ""
    if theirs is not None:
        say(f"  {UNSENT} stays: this machine's refusal ({_who(_refusal_doc(mine))}) waits "
            f"behind the one the bucket holds ({_who(_refusal_doc(theirs))}), which stops the "
            "night until a person lifts it; then python3 src/ops/cloud.py send-refusal sends this one")
        return ""
    return (f"{UNSENT} says a refusal met here never reached the bucket, and the bucket "
            "still holds none, so GitHub's night would ask the General Court: python3 "
            "src/ops/cloud.py send-refusal")


# THE LAPTOP'S BACKUP, AS THE NIGHT SEES IT (16 November 2026; the refactor's
# stage 0, ops item 6). The laptop's backup went to the bucket when a person
# ran it, and nothing said how old it was. state-down, the night's first read
# of the bucket, looks once -- one HEAD request of the backup's manifest, which
# every backup rewrites, never its 70,000 lines -- and leaves what it saw at
# BACKUP_SEEN for the night's verdict (nightly.backup_warned, which warns past
# two weeks; preflight holds the two names together): when the manifest was
# last written, that the bucket holds none, or why the look failed. The look
# never fails state-down, and a dry state-down records nothing.
BACKUP_SEEN = f"{LOCAL}/backup-seen.json"


def backup_seen(bucket):
    """What one look at state/backup-manifest.json says, as BACKUP_SEEN keeps
    it: {"key", "seen", "seen_epoch", "line"}, with "written" and
    "written_epoch", or "absent", or "error"."""
    key, now = MANIFEST.format("backup"), time.time()
    rec = {"key": key, "seen": datetime.fromtimestamp(now).isoformat(timespec="seconds"),
           "seen_epoch": now}
    try:
        when = bucket.modified(key)
    except Exception as e:                                      # noqa: BLE001
        rec["error"] = scrub(f"{type(e).__name__}: {e}")[:300]
        rec["line"] = f"{key} could not be looked at ({rec['error'][:160]})"
        return rec
    if when is None:
        rec["absent"] = True
        rec["line"] = f"the bucket holds no {key}, so no backup of the laptop has reached it"
        return rec
    rec.update(written=datetime.fromtimestamp(when).isoformat(timespec="seconds"),
               written_epoch=when)
    rec["line"] = (f"{key} was last written {rec['written']}, {(now - when) / 86400:.1f} days "
                   "ago: the laptop's last backup")
    return rec


def cmd_state_down(a, root):
    """Each state file the bucket holds comes down, and what it held is
    recorded for state-up. One the bucket lacks is left alone here: an absence
    is not an instruction to delete. One changed here since the last
    state-down, and not yet sent, is left as well: taking the bucket's over it
    would lose what this machine wrote. And one look at the laptop's backup
    (THE LAPTOP'S BACKUP, AS THE NIGHT SEES IT)."""
    kit = load_kit(root)
    bucket = open_bucket(a)
    rec = load_state_record(root)
    base = dict((rec or {}).get("files", {}))
    n, size, same, absent, kept, bad = 0, 0, 0, [], [], []
    for s in kit.get("state", []):
        key = s["key"]
        try:
            data = bucket.get_bytes(f"state/{key}")
        except Exception as e:                                  # noqa: BLE001
            bad.append(f"state/{key}: {type(e).__name__}: {e}")
            continue
        dst = local(root, s["path"])
        if data is None:
            absent.append(key)
            if not a.dry_run:
                base[key] = None
            continue
        here = dst.read_bytes() if dst.exists() else None
        if here == data:
            same += 1
            base[key] = _sha(data)
            continue
        if here is not None and rec is not None and _sha(here) != base.get(key):
            kept.append(s["path"])
            continue
        if a.dry_run:
            say(f"  would take state/{key} -> {s['path']}, {human(len(data))}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        tmp.write_bytes(data)
        swap(tmp, dst)
        base[key] = _sha(data)
        n += 1
        size += len(data)
    if not a.dry_run:
        save_state_record(root, {"files": base,
                                 "cleared": dict((rec or {}).get("cleared", {}))})
    seen = backup_seen(bucket)
    if not a.dry_run:
        write_whole(local(root, BACKUP_SEEN), json.dumps(seen, indent=1).encode("utf-8"))
    say(f"  backup: {seen['line']}")
    say(f"state-down{' --dry-run, nothing taken' if a.dry_run else ''}: took {n} "
        f"state files, {human(size)}; {same} already here"
        + (f"; the bucket holds no {', '.join(absent)}" if absent else "")
        + (f"; left {', '.join(kept)} as this machine changed it, for state-up"
           if kept else ""))
    if bad:
        raise Failed(f"{len(bad)} state files could not be read: {'; '.join(bad)}")


def cmd_clear_refusal(a, root):
    """Lift the refusal record the nightly's machine keeps in the bucket.

    refusal.py --clear lifts this machine's archive/refused.json. The nightly
    starts empty and takes its refusal record from the bucket's
    state/refused.json, so after the move that copy is the one that stops a
    night, and it outlives any machine. This moves it to replaced/, never
    deletes it, and records that it was cleared, so no state-up sends the same
    refusal back. Clearing it is a person's decision, after netcheck.py.

    It exits 1 when the refusal it cleared had a newer one of this laptop's
    waiting behind it -- one still in force, or one the unsent marker names:
    the bucket then holds no refusal at all, and the night would ask the
    address this laptop was refused by until send-refusal sends it. The
    clearing stands; the status is so a person, or the morning triage, does
    not read the run as the end of the matter.
    """
    kit = load_kit(root)
    entry = next((s for s in kit.get("state", []) if s["key"] == "refused.json"), None)
    if entry is None:
        raise Failed(f"{KIT_FILE} names no refused.json in its state list")
    bucket = open_bucket(a)
    obj = "state/refused.json"
    data = bucket.get_bytes(obj)
    here = local(root, entry["path"])
    mine = here.read_bytes() if here.exists() else None

    def about_here():
        # A refusal this machine holds that the bucket does not is the one
        # clearing the bucket's can lose: the night would stop at neither.
        if mine is None:
            return
        if data is not None and mine == data:
            say(f"  this machine still holds the same refusal at {entry['path']}: python3 "
                "refusal.py --clear lifts it here")
            return
        say(f"  THIS MACHINE HOLDS A REFUSAL THE BUCKET DOES NOT ({_who(_refusal_doc(mine))}), "
            f"at {entry['path']}. Clearing the bucket's does not lift it, and GitHub's night "
            f"will not stop at it until it is sent: python3 src/ops/cloud.py send-refusal"
            + (" (this machine's is newer than the one cleared, and was waiting behind it)"
               if data is not None and float(_refusal_doc(mine).get("epoch") or 0)
               > float(_refusal_doc(data).get("epoch") or 0) else "")
            + ". python3 refusal.py --clear lifts it here instead, if a person has decided "
              "it is over.")

    if data is None:
        say("clear-refusal: the bucket holds no refusal (state/refused.json); "
            "nothing to clear there")
    elif a.dry_run:
        say(f"--dry-run: state/refused.json ({human(len(data))}) would move to "
            "replaced/; nothing moved")
        about_here()
        return
    else:
        day = f"{datetime.now():%Y-%m-%d}"
        moved = Replacer(bucket, day).keep(obj)
        bucket.delete(obj)
        say(f"clear-refusal: state/refused.json ({human(len(data))}) moved to "
            f"{moved}; nothing in the bucket stops a fetch now")
    rec = load_state_record(root) or {"files": {}}
    rec["files"]["refused.json"] = None
    if data is not None:
        rec.setdefault("cleared", {})["refused.json"] = _sha(data)
    save_state_record(root, rec)
    about_here()
    if data is not None and mine is not None and mine != data:
        import refusal
        m, t = _refusal_doc(mine), _refusal_doc(data)
        newer = float(m.get("epoch") or 0) > float(t.get("epoch") or 0)
        marker = local(root, UNSENT).exists()
        if marker or (newer and refusal.hours_left(m) is not None):
            raise Failed(f"the bucket's refusal ({_who(t)}) is lifted, and this machine's "
                         f"({_who(m)}), which was waiting behind it"
                         + (f" ({UNSENT} names it)" if marker else
                            ", is newer and still in force")
                         + ", is not in the bucket: GitHub's night would ask the address this "
                           "machine was refused by. Send it: python3 src/ops/cloud.py send-refusal "
                           "(or python3 refusal.py --clear here, if a person has decided it "
                           "is over)")


def _refusal_entry(kit):
    entry = next((s for s in kit.get("state", []) if s["key"] == "refused.json"), None)
    if entry is None:
        raise Failed(f"{KIT_FILE} names no refused.json in its state list")
    return entry


def send_refusal(root, local_bucket=None, dry_run=False):
    """This machine's refusal record to the bucket's state/refused.json, when
    the bucket holds none, so GitHub's night stops at it too. (done, the
    sentence to print); Failed when it could not be sent.

    done is True when nothing is left to send: the bucket holds this refusal
    (sent now, or before), there is none here, or it is the one a person
    cleared from the bucket (clear-refusal records it, and it is never sent
    back). It is False while the bucket holds ANOTHER refusal: that one stops
    the night already, and is never overwritten from here, so this one waits
    behind it -- the unsent marker stays, saying so, until the bucket holds
    this refusal or a person lifts it here. Giving up there, as this once
    did, lost a newer laptop refusal the moment a person cleared the
    bucket's older one.

    refusal.note() calls this on a stood-down laptop, the moment a fetch meets
    a refusal; `cloud.py send-refusal` is the same by hand. The real bucket
    only from the repository that holds secrets.json (home()): a refusal
    recorded in a test's temp folder beside a stand-down file must never
    reach the night, so anywhere else needs a folder bucket.
    """
    root = Path(root)
    kit = load_kit(root)
    entry = _refusal_entry(kit)
    src, marker = local(root, entry["path"]), local(root, UNSENT)
    if not src.exists():
        if not dry_run:
            marker.unlink(missing_ok=True)
        return True, f"no refusal on file here ({entry['path']}); nothing to send"
    data = src.read_bytes()
    mine = _sha(data)
    rec = load_state_record(root)
    if (rec or {}).get("cleared", {}).get("refused.json") == mine:
        if not dry_run:
            marker.unlink(missing_ok=True)
        return True, (f"{entry['path']} is the refusal a person cleared from the bucket with "
                      "clear-refusal, and is not sent back; python3 refusal.py --clear lifts "
                      "it here")
    if not local_bucket and not home(root):
        import keys
        raise Failed(f"{root.resolve()} is not the repository that holds secrets.json "
                     f"({Path(keys.PATH).resolve().parent}), so its refusal is not sent to the "
                     "real bucket: only that repository's refusals are the night's business. "
                     "A test gives a folder bucket (--local-bucket FOLDER, or "
                     "refusal.CLOUD_BUCKET)")
    obj = "state/refused.json"
    try:
        bucket = make_bucket(local_bucket, 1, quick=True)
        theirs = bucket.get_bytes(obj)
        if theirs is None and dry_run:
            return True, f"--dry-run: {entry['path']} would go to {obj} in {bucket.describe()}"
        if theirs is None:
            bucket.put_bytes(obj, data)
            if bucket.get_bytes(obj) != data:
                raise Failed(f"{obj} did not read back as it was sent")
    except Failed:
        raise
    except (Exception, SystemExit) as e:                        # noqa: BLE001
        raise Failed(scrub(f"{type(e).__name__}: {e}"))
    if theirs is not None and theirs != data:
        t, m = _refusal_doc(theirs), _refusal_doc(data)
        older = float(t.get("epoch") or 0) <= float(m.get("epoch") or 0)
        why = (f"waiting behind the bucket's older refusal ({_who(t)}), which stops the night "
               "until a person lifts it with python3 src/ops/cloud.py clear-refusal; python3 src/ops/cloud.py "
               "send-refusal then sends this one" if older else
               f"the bucket holds a newer refusal ({_who(t)}), which stops the night; python3 "
               "src/ops/cloud.py pull takes it here and sets this one aside")
        if not dry_run:
            write_unsent(root, why)
        return False, (f"{bucket.describe()} holds another refusal at {obj}, so this one "
                       f"({_who(m)}) is not sent over it: {why}")
    if theirs is None:
        rec = rec or {"files": {}, "cleared": {}}
        rec["files"]["refused.json"] = mine
        save_state_record(root, rec)
        said = f"sent to {obj} in {bucket.describe()}, and GitHub's night stops at it too"
    else:
        said = f"{bucket.describe()} already holds this refusal at {obj}"
    if not dry_run:
        marker.unlink(missing_ok=True)
    return True, said


def cmd_send_refusal(a, root):
    done, said = send_refusal(root, a.local_bucket, a.dry_run)
    say(f"send-refusal: {said}")
    if not done and not a.dry_run:
        raise Failed(f"not sent; {UNSENT} stays and says why, and pull, state-up and "
                     "preflight report it until the bucket holds this refusal or a person "
                     "lifts it here")


# THE NIGHT'S BUILT SITE, AS ONE FILE. The publish job runs on another
# machine and needs the night's site/. Handed over as a GitHub artifact it
# would be downloadable by anyone signed in to GitHub, the repository being
# public, and it carries the licensed logo. Sent as 55,000 objects it would be
# 55,000 billed writes a night. So it goes to the private bucket as one
# archive, nights/<run>/site.tar.gz, with nights/<run>/site.json beside it
# saying what it holds; the bucket's lifecycle rule deletes nights/ after a
# few days.
RUN_ID = re.compile(r"^[A-Za-z0-9._-]{1,80}$")


def _night_keys(run):
    if not run or not RUN_ID.match(run):
        raise Failed(f"--run {run!r} is not a run id (letters, digits, . _ -)")
    return f"nights/{run}/site.tar.gz", f"nights/{run}/site.json"


def _first_seen_key(run):
    """Where a night's first-seen ledger (FIRST_SEEN_NEXT) waits beside its site."""
    return f"nights/{run}/first-seen.json"


def _api_hashes_key(run):
    """Where a night's data API hashes (API_HASHES_NEXT) wait beside its site."""
    return f"nights/{run}/api-hashes.json"


def _held_keys(run):
    """(prefix, record) for what a New term run's kit-up --hold keeps waiting:
    nights/<run>/kit/<path> for each file, nights/<run>/kit.json listing them."""
    if not run or not RUN_ID.match(run):
        raise Failed(f"{run!r} is not a run id (letters, digits, . _ -)")
    return f"nights/{run}/kit", f"nights/{run}/kit.json"


def cmd_kit_release(a, root):
    """What a New term run's night changed, into kit/, once that run's build
    is published: the publish job runs this after its deploy has landed.

    All of it or none. Each waiting file replaces the copy the night took
    down, and only that copy: if kit/ holds anything else for one of them --
    another night or the weekly job wrote it since -- nothing is released,
    because a kit of some of that night's files and some of a later one's is
    the kit of no night. The copy each replaces goes to replaced/ first, like
    anything else. Run again after a failure, it finds what is already in
    kit/ and moves the rest.
    """
    kit = load_kit(root)
    hprefix, hkey = _held_keys(a.run)
    bucket = open_bucket(a)
    raw = bucket.get_bytes(hkey)
    if raw is None:
        raise Failed(f"{bucket.describe()} has no {hkey}: kit-up --hold did not finish "
                     f"for run {a.run}, or the lifecycle rule has deleted what it held. "
                     "Nothing was released, so the next night still compares with the "
                     "kit as it was; a new New term run is the way forward.")
    try:
        doc = json.loads(raw.decode("utf-8"))
        held, base = doc["files"], doc.get("base") or {}
        removed = list(doc.get("removed") or [])
        if not isinstance(held, dict) or not isinstance(base, dict) or not all(
                isinstance(e, dict) and isinstance(e.get("sha256"), str)
                and isinstance(e.get("size"), int) for e in held.values()):
            raise ValueError("not a record of held files")
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise Failed(f"{hkey} will not read ({e}); nothing was released")
    never = never_rx(kit)
    for rel in list(held) + removed:
        check_rel(rel)
        if not held_back(kit, rel) or any(rx.match(rel) for rx in never):
            raise Failed(f"{hkey} names {rel}, which {KIT_FILE} does not hold back for "
                         "a New term run; nothing was released")
    man, _ = read_manifest(bucket, "kit")
    if man is None:
        raise Failed(f"{bucket.describe()} has no {MANIFEST.format('kit')}; nothing "
                     "was released")
    cur = man["files"]
    remote = bucket.list("kit/")
    waits = bucket.list(f"{hprefix}/")
    todo, already, clash, short = {}, [], [], []
    for rel, ent in sorted(held.items()):
        there = (cur.get(rel) or {}).get("sha256")
        if there == ent["sha256"] and f"kit/{rel}" in remote:
            already.append(rel)
        elif there != base.get(rel):
            clash.append(rel)
        elif waits.get(f"{hprefix}/{rel}") != ent["size"] or                 (bucket.head(f"{hprefix}/{rel}") or {}).get("sha256") != ent["sha256"]:
            short.append(rel)
        else:
            todo[rel] = ent
    drop = []
    for rel in removed:
        if rel not in cur:
            continue
        if cur[rel].get("sha256") != base.get(rel):
            clash.append(rel)
        else:
            drop.append(rel)
    say(f"kit-release: run {a.run} holds {len(held):,} files, "
        f"{human(sum(e['size'] for e in held.values()))}, under {hprefix}/ of "
        f"{bucket.describe()}; {len(todo):,} to move into kit/, {len(already):,} "
        f"already there, {len(drop):,} to remove")
    if clash or short:
        raise Failed(
            "NOTHING WAS RELEASED. "
            + (f"kit/ no longer holds the copy run {a.run} took down of "
               f"{', '.join(clash[:6])}: another night or the weekly job has written "
               "there since, and one file has one writer. " if clash else "")
            + (f"{', '.join(short[:6])} {'is' if len(short) == 1 else 'are'} not under "
               f"{hprefix}/ as {hkey} records. " if short else "")
            + "The next night still compares with the kit as it was, and refuses the "
              "smaller files; a new New term run is the way forward.")
    if a.dry_run:
        say(f"--dry-run: nothing moved. {len(todo):,} files, "
            f"{human(sum(e['size'] for e in todo.values()))} would go into kit/.")
        return
    day = f"{datetime.now():%Y-%m-%d}"
    rep = Replacer(bucket, day)
    done, gone, fails = {}, [], []
    for rel, ent in todo.items():
        try:
            if f"kit/{rel}" in remote:
                rep.keep(f"kit/{rel}")
            bucket.copy(f"{hprefix}/{rel}", f"kit/{rel}")
            done[rel] = ent
        except Exception as e:                                  # noqa: BLE001
            fails.append(f"{rel}: {type(e).__name__}: {e}")
    for rel in drop:
        try:
            if f"kit/{rel}" in remote:
                rep.keep(f"kit/{rel}")
                bucket.delete(f"kit/{rel}")
            gone.append(rel)
        except Exception as e:                                  # noqa: BLE001
            fails.append(f"{rel} (moving to replaced/): {type(e).__name__}: {e}")
    mdoc = write_manifest(bucket, "kit", done, gone, f"kit-release {a.run}", rep)
    say(f"kit-release: moved {len(done):,} files, "
        f"{human(sum(e['size'] for e in done.values()))}, into kit/; {len(already):,} "
        f"were already there; removed {len(gone):,}; {rep.n:,} older copies kept under "
        f"replaced/{day}/")
    say(f"  {MANIFEST.format('kit')}: {mdoc['count']:,} files, {human(mdoc['bytes'])}")
    if fails:
        raise Failed(f"{len(fails)} of {len(todo) + len(drop):,} did not move, so kit/ "
                     f"holds part of run {a.run}'s night: {'; '.join(fails[:4])}. Run "
                     "kit-release again: what did move is recorded and is not moved twice.")


def _site_dir(root, name):
    try:
        return local(root, check_rel(name))
    except Failed:
        raise Failed(f"--site {name!r} is not a plain relative folder")


def _site_files(site):
    out = []
    for dirpath, _, names in os.walk(site):
        for nm in names:
            p = Path(dirpath) / nm
            out.append((p.relative_to(site).as_posix(), p))
    return sorted(out)


def dry_by_workflow():
    """Whether the workflow says this run is a dry run (DRY_ENV), or it is not
    a run of main (REF_ENV is not MAIN_REF exactly: another branch, a case
    variant of main, or no ref at all), on GitHub's machine --
    nightly.dry_by_workflow()'s rule, and nightly.py says why missing is not
    main (MAIN IS MAIN_REF EXACTLY)."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return False
    return os.environ.get(DRY_ENV) == "true" or os.environ.get(REF_ENV) != MAIN_REF


def _night_verdict(root, run):
    """The verdict the night of run `run` wrote (NIGHT_VERDICT), which goes
    with its site: a dict naming that run and not a dry run's, or Failed.
    The publish job deploys a run's own build by its own verdict, so a site
    never travels without it."""
    p = local(root, NIGHT_VERDICT)
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Failed(f"{NIGHT_VERDICT} will not read ({type(e).__name__}): the site goes up with "
                     "its night's verdict, and there is none here")
    if not isinstance(v, dict) or str(v.get("run_id") or "") != run:
        raise Failed(f"{NIGHT_VERDICT} is the verdict of run "
                     f"{(v.get('run_id') if isinstance(v, dict) else None) or '(none)'}, not run "
                     f"{run}: the site goes up with its own night's verdict, or not at all")
    if (v.get("asked") or {}).get("dry_run"):
        raise Failed(f"{NIGHT_VERDICT} is a dry run's, and a dry run sends no site for production")
    return v


def cmd_site_up(a, root):
    import tarfile
    key, meta_key = _night_keys(a.run)
    if dry_by_workflow():
        raise Failed("the workflow says this run is a dry run, and a dry run sends no site for "
                     "production")
    site = _site_dir(root, a.site)
    files = _site_files(site) if site.is_dir() else []
    if not files:
        raise Failed(f"no built site in {a.site}/ to send")
    verdict = _night_verdict(root, a.run)
    total = sum(p.stat().st_size for _, p in files)
    ledger = local(root, FIRST_SEEN_NEXT)
    ledger = ledger.read_bytes() if ledger.is_file() else None
    hashes = local(root, API_HASHES_NEXT)
    hashes = hashes.read_bytes() if hashes.is_file() else None
    say(f"site-up: {a.site}/ holds {len(files):,} files, {human(total)}, and run {a.run}'s "
        f"verdict goes with them"
        + (f", and the first-seen ledger its build left ({FIRST_SEEN_NEXT})" if ledger else "")
        + (f", and the data API's hashes it left ({API_HASHES_NEXT})" if hashes else ""))
    if a.dry_run:
        say(f"--dry-run: nothing sent. They would go as one archive to {key}.")
        return
    bucket = open_bucket(a)
    tmp = local(root, f"{LOCAL}/site-{a.run}.tar.gz")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(tmp, "w:gz", compresslevel=6) as tf:
            for rel, p in files:
                tf.add(p, arcname=rel, recursive=False)
        size, sha = tmp.stat().st_size, sha256_of(tmp)
        remote = bucket.list(f"nights/{a.run}/")
        rep = Replacer(bucket, f"{datetime.now():%Y-%m-%d}")
        for k in (key, meta_key, _first_seen_key(a.run), _api_hashes_key(a.run)):
            if k in remote:
                rep.keep(k)
        bucket.put_file(tmp, key, {"sha256": sha, "files": str(len(files))})
        got = bucket.list(f"nights/{a.run}/").get(key)
        if got != size:
            raise Failed(f"{key} arrived as {got} bytes, not {size:,}")
        if ledger is not None:
            bucket.put_bytes(_first_seen_key(a.run), ledger)
        if hashes is not None:
            bucket.put_bytes(_api_hashes_key(a.run), hashes)
        bucket.put_bytes(meta_key, json.dumps({
            "run": a.run, "files": len(files), "bytes": total, "size": size,
            "sha256": sha, "written": datetime.now().isoformat(timespec="seconds"),
            "verdict": verdict,
            "first_seen": ({"size": len(ledger), "sha256": hashlib.sha256(ledger).hexdigest()}
                           if ledger is not None else None),
            "api_hashes": ({"size": len(hashes), "sha256": hashlib.sha256(hashes).hexdigest()}
                           if hashes is not None else None),
        }, indent=1).encode("utf-8"))
    finally:
        tmp.unlink(missing_ok=True)
    say(f"site-up: {len(files):,} files, {human(total)}, sent as one archive of "
        f"{human(size)} to {key}")


def latest_night(bucket):
    """The run id of the newest night whose site is in the bucket whole (the
    archive and its site.json) and whose own verdict says it was fit for
    production: the baseline of the quick preview (src/ops/quick_preview.py).
    Newest is the highest run id (GitHub's ids only grow). A night kept from
    production, or one whose site.json will not read, is passed over, and the
    one before it is looked at. Failed where the bucket holds none, which the
    lifecycle rule makes true three days after the last real night."""
    have = {}
    for k in bucket.list("nights/"):
        parts = k.split("/")
        if len(parts) == 3 and parts[1].isdigit() and parts[2] in ("site.tar.gz", "site.json"):
            have.setdefault(parts[1], set()).add(parts[2])
    runs = sorted((r for r, v in have.items() if len(v) == 2), key=int, reverse=True)
    for run in runs:
        raw = bucket.get_bytes(_night_keys(run)[1])
        try:
            v = json.loads((raw or b"").decode("utf-8")).get("verdict")
        except (ValueError, UnicodeDecodeError, AttributeError):
            continue
        if isinstance(v, dict) and str(v.get("run_id") or "") == run and v.get("publishable") \
                and not (v.get("asked") or {}).get("dry_run"):
            return run
    raise Failed(f"{bucket.describe()} holds no night's site fit for production under nights/ "
                 f"({len(runs)} whole archive(s) looked at): the lifecycle rule deletes them "
                 "three days on, and a dry run sends none")


def cmd_site_down(a, root):
    import tarfile
    bucket = open_bucket(a)
    if getattr(a, "latest", False):
        if a.run:
            raise Failed("--latest and --run together: name the night, or take the newest")
        a.run = latest_night(bucket)
        say(f"site-down: the newest night fit for production is run {a.run}")
    key, meta_key = _night_keys(a.run)
    raw = bucket.get_bytes(meta_key)
    if raw is None:
        raise Failed(f"{bucket.describe()} has no {meta_key}: no site was sent for "
                     f"run {a.run}, or the lifecycle rule has deleted it")
    meta = json.loads(raw.decode("utf-8"))
    verdict = meta.get("verdict")
    if not isinstance(verdict, dict) or str(verdict.get("run_id") or "") != a.run:
        raise Failed(f"{meta_key} carries no verdict of run {a.run}: the site was sent without "
                     "its own night's verdict, and the publish job deploys a run's own build by "
                     "that verdict and no other")
    site = _site_dir(root, a.site)
    if site.exists() and any(site.iterdir()):
        raise Failed(f"{a.site}/ is not empty here; site-down unpacks the night's "
                     "site into an empty folder, and nothing already here is "
                     "overwritten")
    say(f"site-down: run {a.run}'s site, {meta['files']:,} files, "
        f"{human(meta['bytes'])} in an archive of {human(meta['size'])}, with its verdict")
    if a.dry_run:
        say("--dry-run: nothing fetched.")
        return
    tmp = local(root, f"{LOCAL}/site-{a.run}.tar.gz")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    try:
        bucket.get_file(key, tmp)
        size, sha = tmp.stat().st_size, sha256_of(tmp)
        if size != meta["size"] or sha != meta["sha256"]:
            raise Failed(f"{key} arrived as {size:,} bytes, sha256 {sha[:12]}; "
                         f"{meta_key} says {meta['size']:,}, {meta['sha256'][:12]}")
        site.mkdir(parents=True, exist_ok=True)
        with tarfile.open(tmp, "r:gz") as tf:
            tf.extractall(site, filter="data")
    finally:
        tmp.unlink(missing_ok=True)
    files = _site_files(site)
    total = sum(p.stat().st_size for _, p in files)
    if len(files) != meta["files"] or total != meta["bytes"]:
        raise Failed(f"the site unpacked as {len(files):,} files, {human(total)}; "
                     f"{meta_key} says {meta['files']:,}, {human(meta['bytes'])}")
    # The first-seen ledger the night's build left, where nightly.py keeps it
    # once a New term run's deploy has landed; whole, or not at all.
    led = meta.get("first_seen")
    if isinstance(led, dict):
        raw = bucket.get_bytes(_first_seen_key(a.run))
        if raw is None or len(raw) != led.get("size") or \
                hashlib.sha256(raw).hexdigest() != led.get("sha256"):
            raise Failed(f"{_first_seen_key(a.run)} is missing or not the ledger {meta_key} "
                         "names")
        dst = local(root, FIRST_SEEN_NEXT)
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".part")
        part.write_bytes(raw)
        swap(part, dst)
        say(f"site-down: the first-seen ledger its build left, at {FIRST_SEEN_NEXT}")
    # And the data API's hashes, the same way: whole, or not at all.
    led = meta.get("api_hashes")
    if isinstance(led, dict):
        raw = bucket.get_bytes(_api_hashes_key(a.run))
        if raw is None or len(raw) != led.get("size") or \
                hashlib.sha256(raw).hexdigest() != led.get("sha256"):
            raise Failed(f"{_api_hashes_key(a.run)} is missing or not the hashes {meta_key} names")
        dst = local(root, API_HASHES_NEXT)
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".part")
        part.write_bytes(raw)
        swap(part, dst)
        say(f"site-down: the data API's hashes its build left, at {API_HASHES_NEXT}")
    # Its own night's verdict, where --deploy-to production reads it: written
    # last, once the site is whole, so a verdict here always has its site.
    dst = local(root, SITE_VERDICT)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    tmp.write_text(json.dumps(verdict, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    swap(tmp, dst)
    say(f"site-down: {len(files):,} files, {human(total)} unpacked into {a.site}/, "
        f"every one accounted for; run {a.run}'s verdict at {SITE_VERDICT}")


# ------------------------------------------------------------- the extras ---
#
# THE BACKUP'S EXTRAS (16 November 2026; the refactor's stage 0, ops item 7).
# What the backup could not reach as files git does not hold, copied into
# EXTRAS before each backup from the repository that holds secrets.json (or
# with --extras), so that the backup sends them as it sends anything there:
#
#   repository.bundle   git bundle --all: every branch, tag and the stash --
#                       the local commits and tags no push has sent among
#                       them, which leaving .git out left unsaved -- made
#                       again only when a ref moved (repository.refs lists
#                       them as they were), and kept only once git bundle
#                       verify passes
#   memory/             Claude Code's memory of the project: every file of
#                       ~/.claude/projects/<the working folder, as Claude
#                       Code names it>/memory
#   scheduled-tasks/    every file of ~/.claude/scheduled-tasks/granite-*/,
#                       the morning triage's instructions among them
#   task-scheduler/     each Task Scheduler entry whose name begins "Granite
#                       Record", as schtasks /query /xml gives it, in the
#                       UTF-16 that schtasks /create /xml takes back
#   extras.json         what was gathered, from where, and when
#
# Each source is only read. The copies only add: a file gone from its source
# keeps its last copy here, because a source that has vanished -- the memory
# after a reinstall, a task deleted -- is when the copy is wanted. And never a
# secret: every file is read for a credential's shape before it is copied
# (SECRET_SHAPES: preflight's list, and Resend's, Healthchecks' and R2's), and
# so is every object of the repository no remote holds before a bundle is
# made; one that carries a shape is not copied, or no bundle is made, and it
# is named without its value, which fails the backup once it has sent the
# rest. Task Scheduler never exports a password, and names an entry's account
# by number.
EXTRAS = "archive/backup-extras"
TASK_PREFIX = "Granite Record"
SKILL_PREFIX = "granite"
SECRET_SHAPES = (
    ("a Google API key", rb"AIza[0-9A-Za-z_\-]{30,}"),
    ("an OpenAI key", rb"sk-[A-Za-z0-9]{32,}"),
    ("a GitHub token", rb"gh[pousr]_[A-Za-z0-9]{30,}"),
    ("a GitHub fine-grained token", rb"github_pat_[A-Za-z0-9_]{40,}"),
    ("a Slack token", rb"xox[baprs]-[A-Za-z0-9-]{10,}"),
    ("an AWS access key", rb"AKIA[0-9A-Z]{16}"),
    ("a private key", rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("a Cloudflare token", rb"CLOUDFLARE_API_TOKEN\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{20,}"),
    ("a Resend key", rb"\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{16,}"),
    ("a Healthchecks ping address", rb"hc-ping\.com/[A-Za-z0-9_-]{20,}"),
    ("an R2 secret", rb"R2_SECRET_ACCESS_KEY[\"']?\s*[:=]\s*[\"']?[0-9a-f]{64}"),
)
_SHAPES = [(what, re.compile(rx)) for what, rx in SECRET_SHAPES]


def secret_in(data):
    """What `data` (bytes) carries the shape of, or None."""
    for what, rx in _SHAPES:
        if rx.search(data):
            return what
    return None


def claude_home():
    return Path.home() / ".claude"


def memory_folder(root):
    """Where Claude Code keeps its memory of the project in `root`: it names a
    project by its folder's path, each character not a letter or a digit a
    hyphen (D:\\nh is D--nh)."""
    return claude_home() / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(root).resolve())) \
        / "memory"


def copy_in(src, dst, data):
    """`data`, src's bytes, to dst through a .part, with src's date, unless dst
    holds them already. Whether it wrote."""
    if dst.is_file() and dst.read_bytes() == data:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    tmp.write_bytes(data)
    st = src.stat()
    os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))
    swap(tmp, dst)
    return True


def gather_folder(src, dst):
    """Every file under src, copied to dst (THE BACKUP'S EXTRAS: adding only,
    never a credential): {"files", "bytes", "copied", "kept", "refused":
    [(path, what)]}, "kept" counting the copies whose source is gone."""
    got = {"files": 0, "bytes": 0, "copied": 0, "kept": 0, "refused": []}
    seen = set()
    for p in sorted(src.rglob("*")):
        if p.is_symlink() or not p.is_file():
            continue
        rel = p.relative_to(src).as_posix()
        data = p.read_bytes()
        what = secret_in(data)
        if what:
            got["refused"].append((rel, what))
            continue
        seen.add(rel)
        got["files"] += 1
        got["bytes"] += len(data)
        got["copied"] += copy_in(p, local(dst, rel), data)
    if dst.is_dir():
        got["kept"] = sum(1 for q in dst.rglob("*") if q.is_file() and not q.name.endswith(".part")
                          and q.relative_to(dst).as_posix() not in seen)
    return got


def local_only_shapes(root, git="git"):
    """([(path, what)], objects read) for the repository's objects that no
    remote holds -- what a bundle carries that GitHub does not -- each blob,
    commit and tag read for a credential's shape; (None, why) where git would
    not say."""
    import subprocess
    r = child.run([git, "-C", str(root), "rev-list", "--objects", "--all", "--not", "--remotes"],
                  capture_output=True)
    if r.returncode != 0:
        return None, (r.stderr or "").strip()[:200] or f"git rev-list exited {r.returncode}"
    names = {}
    for ln in r.stdout.splitlines():
        oid, _, path = ln.partition(" ")
        if oid:
            names.setdefault(oid, path)
    if not names:
        return [], 0
    kinds = subprocess.run([git, "-C", str(root), "cat-file", "--batch-check"],
                           input=("\n".join(names) + "\n").encode(), capture_output=True)
    if kinds.returncode != 0:
        return None, kinds.stderr.decode("utf-8", "replace").strip()[:200]
    read = [ln.split()[0] for ln in kinds.stdout.decode("utf-8", "replace").splitlines()
            if len(ln.split()) == 3 and ln.split()[1] in ("blob", "commit", "tag")]
    found = []
    p = subprocess.Popen([git, "-C", str(root), "cat-file", "--batch"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for oid in read:
            p.stdin.write(oid.encode() + b"\n")
            p.stdin.flush()
            head = p.stdout.readline().split()
            data = p.stdout.read(int(head[2])) if len(head) == 3 else b""
            p.stdout.read(1)
            what = secret_in(data)
            if what:
                found.append((names[oid] or f"the object {oid[:12]}", what))
    finally:
        p.stdin.close()
        p.wait()
    return found, len(read)


def bundle_repository(root, out, git="git"):
    """repository.bundle and repository.refs in `out` (THE BACKUP'S
    EXTRAS): ([lines], [problems])."""
    refs = child.run([git, "-C", str(root), "for-each-ref", "--format=%(objectname) %(refname)"],
                     capture_output=True)
    if refs.returncode != 0:
        return [], [f"the repository's refs would not read ({(refs.stderr or '').strip()[:160]}), "
                    "so no bundle was made"]
    head = child.run([git, "-C", str(root), "rev-parse", "HEAD"], capture_output=True)
    listing = refs.stdout.strip() + "\n" + (f"{head.stdout.strip()} HEAD\n"
                                            if head.returncode == 0 else "")
    n = sum(1 for ln in refs.stdout.splitlines() if ln.strip())
    bundle, refs_file = out / "repository.bundle", out / "repository.refs"
    if bundle.is_file() and refs_file.is_file() and \
            refs_file.read_text(encoding="utf-8") == listing:
        return [f"the repository's bundle: no ref has moved since it was made, so it stands "
                f"({n:,} refs, {human(bundle.stat().st_size)})"], []
    found, read = local_only_shapes(root, git)
    if found is None:
        return [], [f"the objects only this laptop's repository holds could not be read for a "
                    f"credential ({read}), so no bundle was made"]
    if found:
        return [], [f"no bundle of the repository was made: {len(found)} object(s) no remote holds "
                    "carry the shape of a credential -- "
                    + "; ".join(f"{path} looks like {what}" for path, what in found[:4])
                    + " -- so take it out of the history and change the key; the last bundle stands"]
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "repository.bundle.part"
    made = child.run([git, "-C", str(root), "bundle", "create", str(tmp), "--all"],
                     capture_output=True)
    if made.returncode != 0 or not tmp.is_file():
        tmp.unlink(missing_ok=True)
        return [], [f"git bundle create failed ({(made.stderr or '').strip()[-200:]}); the last "
                    "bundle stands"]
    ok = child.run([git, "-C", str(root), "bundle", "verify", str(tmp)], capture_output=True)
    if ok.returncode != 0:
        tmp.unlink(missing_ok=True)
        return [], [f"the new bundle did not verify ({(ok.stderr or '').strip()[-200:]}); the "
                    "last one stands"]
    swap(tmp, bundle)
    write_whole(refs_file, listing.encode("utf-8"))
    return [f"the repository's bundle: made, {human(bundle.stat().st_size)}, {n:,} refs, "
            f"verified; the {read:,} objects no remote holds were read first, and none carries "
            "a credential's shape"], []


def scheduler_entries():
    """{name: XML text} for each Task Scheduler entry whose name begins
    TASK_PREFIX, as schtasks /query /xml gives it, its doubled line ends made
    single; None where there is no schtasks (not Windows)."""
    import csv
    import io
    import subprocess
    exe = shutil.which("schtasks")
    if not exe:
        return None
    enc = "oem" if os.name == "nt" else "utf-8"
    r = subprocess.run([exe, "/query", "/fo", "csv", "/nh"], capture_output=True)
    if r.returncode != 0:
        raise OSError(f"schtasks /query exited {r.returncode}")
    names = sorted({row[0] for row in csv.reader(io.StringIO(r.stdout.decode(enc, "replace")))
                    if row and row[0].rsplit("\\", 1)[-1].startswith(TASK_PREFIX)})
    out = {}
    for name in names:
        x = subprocess.run([exe, "/query", "/tn", name, "/xml"], capture_output=True)
        if x.returncode != 0:
            raise OSError(f"schtasks /query /tn {name!r} /xml exited {x.returncode}")
        out[name] = x.stdout.decode(enc, "replace").replace("\r\r\n", "\r\n")
    return out


def gather_extras(root, memory=None, tasks=None, scheduler=None, git="git"):
    """THE BACKUP'S EXTRAS, copied into EXTRAS under root: {"lines",
    "problems", "bytes"}. Nothing here stops the backup: a part that fails is
    a problem, said, and the backup sends the rest and then fails on it.
    `memory`, `tasks` and `scheduler` stand in for the memory folder, the
    scheduled tasks' folder and scheduler_entries in a check."""
    out = local(root, EXTRAS)
    lines, problems = [], []
    memory = memory_folder(root) if memory is None else Path(memory)
    tasks = claude_home() / "scheduled-tasks" if tasks is None else Path(tasks)
    scheduler = scheduler_entries if scheduler is None else scheduler
    index = {"gathered": datetime.now().isoformat(timespec="seconds"),
             "from": {"repository": str(Path(root).resolve()), "memory": str(memory),
                      "scheduled_tasks": str(tasks)}}
    try:
        got, bad = bundle_repository(root, out, git)
        lines += got
        problems += bad
    except (OSError, ValueError) as e:
        problems.append(f"the repository's bundle: {type(e).__name__}: {e}")

    def folder(label, src, dst, key):
        if not src.is_dir():
            lines.append(f"{label}: none at {src}"
                         + (", so the copy here stands" if dst.is_dir() else ""))
            return
        try:
            g = gather_folder(src, dst)
        except OSError as e:
            problems.append(f"{label}: {type(e).__name__}: {e}")
            return
        index[key] = {k: v for k, v in g.items() if k != "refused"}
        lines.append(f"{label}: {g['files']:,} files, {human(g['bytes'])}, {g['copied']:,} copied "
                     "anew" + (f"; {g['kept']:,} kept whose source is gone" if g["kept"] else ""))
        problems.extend(f"{label}: {rel} was not copied, as it looks like it holds {what}"
                        for rel, what in g["refused"])
    folder("the memory folder", memory, out / "memory", "memory")
    try:
        picked = sorted(p for p in tasks.iterdir()
                        if p.is_dir() and p.name.startswith(SKILL_PREFIX)) if tasks.is_dir() else []
    except OSError as e:
        picked = []
        problems.append(f"the scheduled tasks: {type(e).__name__}: {e}")
    if not picked:
        lines.append(f"the scheduled tasks: none named {SKILL_PREFIX}* at {tasks}")
    for p in picked:
        folder(f"the scheduled task {p.name}", p, out / "scheduled-tasks" / p.name, f"task {p.name}")
    try:
        entries = scheduler()
    except OSError as e:
        entries = {}
        problems.append(f"Task Scheduler would not list its entries ({e})")
    if entries is None:
        lines.append("Task Scheduler: not on this machine")
    else:
        written = 0
        for name, text in sorted(entries.items()):
            what = secret_in(text.encode("utf-8"))
            if what:
                problems.append(f"Task Scheduler's {name.strip(chr(92))!r} was not copied, as it "
                                f"looks like it holds {what}")
                continue
            dst = out / "task-scheduler" / (re.sub(r'[\\/:*?"<>|]+', "-", name.strip("\\")) + ".xml")
            if not (dst.is_file() and dst.read_bytes().decode("utf-16", "replace") == text):
                write_whole(dst, text.encode("utf-16"))
                written += 1
        index["task_scheduler"] = sorted(entries)
        lines.append(f"Task Scheduler: {len(entries)} entr{'y' if len(entries) == 1 else 'ies'} "
                     f"named {TASK_PREFIX}*, {written} written anew"
                     + (f" ({'; '.join(n.strip(chr(92)) for n in sorted(entries))})"
                        if entries else ""))
    index["problems"] = problems
    write_whole(out / "extras.json", json.dumps(index, indent=1).encode("utf-8"))
    total = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    lines.append(f"{human(total)} in {EXTRAS}/ in all, which the backup sends with the rest")
    return {"lines": lines, "problems": problems, "bytes": total}


def tracked_files(root):
    try:
        r = child.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True)
    except OSError as e:
        raise Failed(f"git will not run ({e}), so what git holds cannot be told "
                     "from what it does not")
    if r.returncode != 0:
        raise Failed(f"{root} is not a git checkout, so what git holds cannot be "
                     "told from what it does not")
    return {p for p in (r.stdout or "").split("\0") if p}


def backup_files(root, kit, with_site):
    """Everything here git does not track, less what the backup leaves out and
    what is never sent, as sorted /-paths."""
    tracked = tracked_files(root)
    leave = [g for grp in (kit.get("backup") or {}).get("leave_out", [])
             for g in grp["globs"] if not (with_site and g.startswith("site/"))]
    rxs = [glob_re(g) for g in leave + (kit.get("never") or {}).get("globs", [])]
    prune = [glob_re(g[:-3]) for g in leave if g.endswith("/**")]
    out, stack = [], [(Path(root), "")]
    while stack:
        d, rel = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            r = f"{rel}/{e.name}" if rel else e.name
            if e.is_dir(follow_symlinks=False):
                if not any(rx.match(r) for rx in prune):
                    stack.append((Path(e.path), r))
            elif e.is_file(follow_symlinks=False) and r not in tracked \
                    and not any(rx.match(r) for rx in rxs):
                out.append(r)
    return sorted(out)


# THE BACKUP'S OWN RECORD (16 November 2026; the refactor's stage 0, ops item
# 6). Every backup but a dry run records how it ended at BACKUP_RECORD: when,
# what it sent, what the manifest holds after it, and the sentence it failed
# with -- which every pull prints (backup_news), as STALE past BACKUP_DAYS like
# the night's warning (nightly.BACKUP_DAYS, which preflight holds to this),
# and which the laptop's weekly job writes itself where the backup could not
# (src/ops/backup_weekly.py).
BACKUP_RECORD = f"{LOCAL}/backup.json"
BACKUP_DAYS = 14


def cmd_backup(a, root):
    """Everything here git does not hold, to backup/, the extras first; every
    run but a dry one recorded at BACKUP_RECORD, however it ends."""
    if a.dry_run:
        return backup_now(a, root, {})
    t0 = time.time()
    rec = {"at": datetime.now().isoformat(timespec="seconds"), "epoch": t0, "ok": False}
    try:
        backup_now(a, root, rec)
        rec["ok"] = True
    except BaseException as e:                                  # noqa: BLE001
        rec["said"] = scrub(e if isinstance(e, Failed) else
                            "interrupted" if isinstance(e, KeyboardInterrupt) else
                            f"{type(e).__name__}: {e}")[:600]
        raise
    finally:
        rec["seconds"] = round(time.time() - t0, 1)
        save_record(root, BACKUP_RECORD, rec)


def backup_now(a, root, rec):
    """The backup itself (cmd_backup), filling `rec` as it goes."""
    kit = load_kit(root)
    quiet_disk(root)
    # THE BACKUP'S EXTRAS first, so that this backup sends them.
    extras = {"problems": []}
    if a.dry_run:
        say("backup: the extras are not gathered on a dry run; a backup gathers them first")
    elif a.extras or home(root):
        say(f"backup: the extras first, into {EXTRAS}/")
        extras = gather_extras(root)
        for ln in extras["lines"]:
            say(f"  {ln}")
        for p in extras["problems"]:
            say(f"  NOT GATHERED -- {p}")
    else:
        say("backup: the extras are not gathered, as this is not the repository that holds "
            "secrets.json (--extras gathers them here)")
    rels = backup_files(root, kit, a.with_site)
    bucket = open_bucket(a, preview=True)
    rec["bucket"] = {"kind": bucket.kind, "name": bucket.name}
    hashes = Hashes(root)
    say(f"backup: {len(rels):,} files here that git does not hold"
        + ("" if a.with_site else ", site/ left out") + "; reading them")
    entries, unread = hash_all(hashes, rels, a.workers, "files")
    hashes.save()
    man, _ = read_manifest(bucket, "backup")
    known = (man or {}).get("files", {})
    remote = bucket.list("backup/")
    have = resumed(bucket, "backup", entries, known, remote)
    todo, same = diff(entries, known, have, "backup", remote)
    # Gone from here since the last backup: moved to replaced/, never deleted,
    # and only below the share a real tidy-up reaches. site/ is not "gone"
    # when --with-site was simply not given, and a file that would not read
    # is not gone either.
    unread_rels = {u.split(": ", 1)[0] for u in unread}
    gone = [r for r in known if r not in entries and r not in unread_rels
            and not local(root, r).exists()
            and (a.with_site or not r.startswith("site/"))]
    total = sum(e["size"] for e in entries.values())
    rec.update(files=len(entries), bytes=total, extras=extras.get("bytes"))
    say(f"  {'first backup to' if man is None else 'changes since the last backup to'} "
        f"{bucket.describe()}: {len(entries):,} files, {human(total)} here")
    sz = sizes_of(entries)
    show("to send", list(todo), sz)
    show("unchanged, not sent", same, sz, limit=0)
    show("gone from here since the last backup, to be moved to replaced/", gone,
         {r: known[r]["size"] for r in gone})
    if unread:
        say(f"  {len(unread):,} files would not read and are not sent: "
            + "; ".join(unread[:3]))
    if not removal_ok(len(gone), len(known), a.allow_removals):
        raise Failed(f"{len(gone):,} files the backup holds are gone from here, which "
                     "looks like the wrong folder or a missing disk rather than a "
                     "tidy-up. Nothing was sent or moved. --allow-removals if it is "
                     "meant.")
    if a.dry_run:
        say(f"--dry-run: nothing sent. {len(todo):,} files, "
            f"{human(sum(e['size'] for e in todo.values()))} would go to backup/ in "
            f"{bucket.describe()}; {len(gone):,} would move to replaced/.")
        return
    day = f"{datetime.now():%Y-%m-%d}"
    rep = Replacer(bucket, day)
    ck = Checkpoint(bucket, "backup", "backup", rep, base=have)
    sent, fails = send(bucket, root, "backup", todo, remote, rep, a.workers, record=ck)
    removed = []
    for r in gone:
        try:
            if f"backup/{r}" in remote:
                rep.keep(f"backup/{r}")
                bucket.delete(f"backup/{r}")
            removed.append(r)
        except Exception as e:                                  # noqa: BLE001
            fails.append(f"{r} (moving to replaced/): {type(e).__name__}: {e}")
    doc = write_manifest(bucket, "backup", {**have, **sent}, removed, "backup", rep,
                         keep_old=ck.first)
    say(f"backup: sent {len(sent):,} files, "
        f"{human(sum(e['size'] for e in sent.values()))}; {len(same):,} unchanged; "
        f"{len(removed):,} moved to replaced/; {rep.n:,} older copies kept under "
        f"replaced/{day}/")
    say(f"  {MANIFEST.format('backup')}: {doc['count']:,} files, {human(doc['bytes'])}")
    rec.update(sent=len(sent), sent_bytes=sum(e["size"] for e in sent.values()),
               unchanged=len(same), moved=len(removed),
               manifest={"count": doc["count"], "bytes": doc["bytes"]})
    fails = unread + fails
    short = extras["problems"]
    if fails or short:
        raise Failed(" ".join(
            ([f"{len(fails)} files did not go, so the backup is short: "
              f"{'; '.join(fails[:4])}. Run backup again: what did send is "
              "recorded and will not go twice."] if fails else [])
            + ([f"The backup went, and its extras are short: {'; '.join(short[:3])}."]
               if short else [])))


# ---------------------------------------------------------------- restore ---
#
# THE BACKUP, BROUGHT BACK (16 November 2026). READ-ONLY TOWARDS THE BUCKET:
# nothing below puts, copies or deletes an object there, and preflight reads
# every function cmd_restore reaches to hold it to that, as it does pull's.

# Where a file that arrived different from the manifest is kept, under DEST.
MISMATCHED = "_mismatched"


def plain_rel(p):
    """Whether `p` is a relative /-path that cannot climb out of the folder it
    is joined to: what a manifest path must be before anything is written for
    it. No colon either, which on Windows names a file's hidden stream."""
    return (isinstance(p, str) and bool(p) and "\\" not in p and ":" not in p
            and not p.startswith("/")
            and not any(s in ("", ".", "..") for s in p.split("/")))


def restore_select(files, only):
    """({path: entry} of the manifest's `files` that `only` names, [each of
    `only` that names none]). An --only is a path as the backup names it --
    a backslash or a leading ./ is read as the person meant it -- or a glob
    over those paths (glob_re). No `only` is every file."""
    if not only:
        return dict(files), []
    pats = []
    for p in only:
        p = p.replace("\\", "/")
        while p.startswith("./"):
            p = p[2:]
        pats.append((p, glob_re(p)))
    picked = {rel: e for rel, e in files.items()
              if any(rel == p or rx.match(rel) for p, rx in pats)}
    unmatched = [p for p, rx in pats if not any(rel == p or rx.match(rel) for rel in picked)]
    return picked, unmatched


def empty_dest(dest, root):
    """DEST, resolved, once it is safe to restore into: a folder with nothing
    in it, or none yet, and not the working folder or inside it."""
    d, r = Path(dest).resolve(), Path(root).resolve()
    if d == r or r in d.parents:
        raise Failed(f"{dest} is inside the working folder ({r}). restore writes only "
                     "outside it: the next backup would send everything brought back "
                     "there as new files. Name a folder elsewhere.")
    if d.exists() and not d.is_dir():
        raise Failed(f"{dest} is a file. restore writes into an empty folder.")
    if d.is_dir() and any(d.iterdir()):
        raise Failed(f"{dest} is not empty. restore writes only into an empty folder, so "
                     "nothing in it is overwritten or mixed with what comes back: name a "
                     "new folder, or empty this one.")
    return d


def open_to_read(a):
    """The bucket, for a command that only reads it: a --local-bucket folder
    that is not there is not made, and reads as empty."""
    if a.local_bucket:
        return FolderBucket(a.local_bucket, create=False)
    try:
        return make_bucket(None, a.workers)
    except (Failed, SystemExit) as e:
        raise Failed(str(e))


def restore_into(bucket, dest, picked, listed, workers):
    """Each of `picked` ({path: manifest entry}) from backup/<path> to
    dest/<path>, checked as kit-down checks the kit: to a .part, its size and
    sha256 read back, and put in place with the manifest's date only when both
    match. One that arrives different goes to dest/_mismatched/<path>.
    `listed` is the bucket's listing of backup/, which tells a file the
    bucket does not hold from one it could not send. Returns {"verified":
    [paths], "mismatched": [(path, why)], "missing": [paths], "failed":
    [(path, why)], "bytes": bytes verified}."""
    out = {"verified": [], "mismatched": [], "missing": [], "failed": [], "bytes": 0}
    todo = {}
    for rel, ent in picked.items():
        if f"backup/{rel}" in listed:
            todo[rel] = ent
        else:
            out["missing"].append(rel)
    lock = threading.Lock()
    prog = Progress("restored", len(todo), sum(e["size"] for e in todo.values()))

    def one(item):
        rel, ent = item
        dst = local(dest, rel)
        tmp = dst.with_name(dst.name + ".part")
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            bucket.get_file(f"backup/{rel}", tmp, size=ent["size"])
            size, sha = tmp.stat().st_size, sha256_of(tmp)
            if size != ent["size"] or sha != ent["sha256"]:
                aside = local(dest, f"{MISMATCHED}/{rel}")
                aside.parent.mkdir(parents=True, exist_ok=True)
                swap(tmp, aside)
                with lock:
                    out["mismatched"].append(
                        (rel, f"arrived as {size:,} bytes, sha256 {sha[:12]}; the manifest says "
                              f"{ent['size']:,}, {ent['sha256'][:12]}"))
                return
            swap(tmp, dst)
            ns = int(ent.get("mtime_ns") or 0)
            if ns:
                os.utime(dst, ns=(ns, ns))
        except Exception as e:                                  # noqa: BLE001
            tmp.unlink(missing_ok=True)
            with lock:
                out["failed"].append((rel, f"{type(e).__name__}: {e}"))
            return
        with lock:
            out["verified"].append(rel)
            out["bytes"] += size
        prog.tick(size)
    # The largest first, as kit-down takes them, so the few big files are
    # under way while the many small ones come down beside them.
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, sorted(todo.items(), key=lambda kv: (-kv[1]["size"], kv[0]))))
    for k in ("verified", "mismatched", "missing", "failed"):
        out[k].sort()
    return out


def restore_said(got, asked, where):
    """The last line's counts, and [problems], for what restore_into brought."""
    v, m, gone, bad = (len(got[k]) for k in ("verified", "mismatched", "missing", "failed"))
    line = (f"of {asked:,} files asked for, {v + m:,} restored, {v:,} verified against the "
            f"manifest's size and sha256 ({human(got['bytes'])}), {m:,} mismatched"
            + (f" (kept under {Path(where) / MISMATCHED})" if m and where else "")
            + f"; {gone:,} missing from the bucket; {bad:,} could not be read")
    problems = ([f"{rel} is in the manifest and not in the bucket" for rel in got["missing"]]
                + [f"{rel} {why}" for rel, why in got["mismatched"]]
                + [f"{rel} could not be read ({why})" for rel, why in got["failed"]])
    return line, problems


def cmd_restore(a, root):
    """The backup, brought back into an empty folder (THE BACKUP, BROUGHT
    BACK), or a sample of it (A SAMPLE RESTORE, MONTHLY). Reads the bucket
    and nothing else."""
    if getattr(a, "sample", None) is not None:
        return restore_sample(a, root)
    if len(a.paths) != 1:
        raise Failed("restore takes one DEST, the empty folder the backup comes back into: "
                     "python3 src/ops/cloud.py restore DEST [--only PATH ...]")
    dest = empty_dest(a.paths[0], root)
    kit = load_kit(root)
    bucket = open_to_read(a)
    man, _ = read_manifest(bucket, "backup")
    if man is None:
        raise Failed(f"{bucket.describe()} has no {MANIFEST.format('backup')}, so it holds no "
                     "backup to restore: python3 src/ops/cloud.py backup sends one.")
    picked, unmatched = restore_select(man["files"], a.only)
    never = never_rx(kit)
    held = sorted(r for r in picked if any(rx.match(r) for rx in never))
    climbs = sorted(r for r in picked if not plain_rel(r))
    for r in held + climbs:
        picked.pop(r, None)
    say(f"restore: {len(picked):,} of the backup's {len(man['files']):,} files, "
        f"{human(sum(e['size'] for e in picked.values()))}, from backup/ of "
        f"{bucket.describe()} (its manifest written {man.get('written') or '?'} by "
        f"{man.get('by') or '?'}), into {dest}")
    if held:
        show("on the never list, and not brought back", held, sizes_of(man["files"]))
    if climbs:
        show("named as a path that would climb out of DEST, and refused", climbs, {})
    for p in unmatched:
        say(f"  --only {p} names nothing the backup holds")
    listed = bucket.list("backup/")
    if a.dry_run:
        gone = [r for r in picked if f"backup/{r}" not in listed]
        show("missing from the bucket", gone, sizes_of(man["files"]))
        say(f"--dry-run: nothing restored. {len(picked) - len(gone):,} files, "
            f"{human(sum(e['size'] for r, e in picked.items() if r not in gone))} would come "
            f"down into {dest}; {len(gone):,} the bucket does not hold.")
        return
    if not picked:
        raise Failed("nothing to restore: " + ("--only named nothing the backup holds"
                                               if a.only else "the manifest names no file")
                     + ". Nothing was written.")
    dest.mkdir(parents=True, exist_ok=True)
    got = restore_into(bucket, dest, picked, listed, a.workers)
    line, problems = restore_said(got, len(picked), dest)
    say(f"restore: {line}")
    problems += [f"--only {p} names nothing the backup holds" for p in unmatched]
    problems += [f"{r} is a path that would climb out of DEST" for r in climbs]
    if problems:
        raise Failed(f"{len(problems)} of what was asked for did not come back whole: "
                     + "; ".join(problems[:4]) + (" ..." if len(problems) > 4 else "")
                     + f". What did is in {dest}, each file checked.")


# A SAMPLE RESTORE, MONTHLY (16 November 2026; the refactor's stage 0, ops item
# 5): the module docstring says what it does. Its record, which pull prints
# (backup_news); how many the laptop's weekly job asks for, and how old the
# last good one may be before that job runs another.
SAMPLE_RECORD = f"{LOCAL}/restore-sample.json"
SAMPLE_FILES = 50
SAMPLE_DAYS = 28
# No file over a quarter of a gigabyte, and two in all: a sample proves the
# way back, file by file, and a few large files would be most of its time.
SAMPLE_FILE_MOST = 256 * MB
SAMPLE_BYTES_MOST = 2048 * MB


def sample_of(files, n, seed, file_most=SAMPLE_FILE_MOST, bytes_most=SAMPLE_BYTES_MOST):
    """N paths of `files` ({path: entry}), chosen across the backup: one from
    each folder at the top of the working folder first (the root's own files
    counting as one), in an order the seed shuffles, then the rest at random
    from all that is left; none over `file_most` bytes, and `bytes_most` in
    all. The same seed chooses the same files."""
    import random
    rng = random.Random(seed)
    groups = {}
    for rel in sorted(files):
        if files[rel]["size"] <= file_most:
            groups.setdefault(rel.split("/", 1)[0] if "/" in rel else "", []).append(rel)
    picked, total = [], [0]

    def take(rel):
        if len(picked) < n and total[0] + files[rel]["size"] <= bytes_most:
            picked.append(rel)
            total[0] += files[rel]["size"]
    names = sorted(groups)
    rng.shuffle(names)
    for name in names:
        take(rng.choice(groups[name]))
    chosen = set(picked)
    rest = [rel for name in sorted(groups) for rel in groups[name] if rel not in chosen]
    rng.shuffle(rest)
    for rel in rest:
        if len(picked) >= n:
            break
        take(rel)
    return sorted(picked)


def save_record(root, rel, rec):
    """One of this machine's records under archive/cloud/, whole or not at all."""
    write_whole(local(root, rel), json.dumps(rec, indent=1).encode("utf-8"))


def read_record(root, rel):
    """One of this machine's records, or None where it is not there or will not read."""
    try:
        d = json.loads(local(root, rel).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def restore_sample(a, root):
    """restore --sample N (A SAMPLE RESTORE, MONTHLY): reads the bucket and
    nothing else, writes only a folder of its own, which it deletes, and its
    record, whatever its end."""
    import tempfile
    if a.paths or a.only:
        raise Failed("--sample chooses its own files and restores them into a folder of its "
                     "own, which it deletes: give it no DEST and no --only")
    if a.sample < 1:
        raise Failed("--sample takes how many files to restore, 1 or more")
    t0, now = time.time(), datetime.now()
    rec = {"at": now.isoformat(timespec="seconds"), "epoch": t0, "asked": a.sample,
           "seed": f"{now:%Y-%m-%d}", "ok": False}
    folder = None
    try:
        kit = load_kit(root)
        bucket = open_to_read(a)
        rec["bucket"] = {"kind": bucket.kind, "name": bucket.name}
        man, _ = read_manifest(bucket, "backup")
        if man is None:
            raise Failed(f"{bucket.describe()} has no {MANIFEST.format('backup')}, so it holds "
                         "no backup to sample: python3 src/ops/cloud.py backup sends one.")
        rec["manifest"] = {"written": man.get("written"), "by": man.get("by"),
                           "count": len(man["files"]),
                           "bytes": sum(e["size"] for e in man["files"].values())}
        never = never_rx(kit)
        files = {r: e for r, e in man["files"].items()
                 if plain_rel(r) and not any(rx.match(r) for rx in never)}
        picked = sample_of(files, a.sample, rec["seed"])
        tops = sorted({r.split("/", 1)[0] if "/" in r else "(the root)" for r in picked})
        rec.update(picked=len(picked), folders=len(tops),
                   picked_bytes=sum(files[r]["size"] for r in picked))
        say(f"restore --sample: {len(picked):,} of the backup's {len(man['files']):,} files, "
            f"{human(rec['picked_bytes'])}, from {len(tops)} of its folders "
            f"({', '.join(tops[:8])}{', ...' if len(tops) > 8 else ''}), from backup/ of "
            f"{bucket.describe()} (its manifest written {man.get('written') or '?'})")
        if not picked:
            raise Failed("the backup's manifest names no file a sample could take")
        if a.dry_run:
            show("would be restored and checked", picked, sizes_of(files))
            say("--dry-run: nothing restored and nothing recorded.")
            return
        listed = bucket.list("backup/")
        folder = Path(tempfile.mkdtemp(prefix="granite-restore-sample-"))
        rec["folder"] = str(folder)
        got = restore_into(bucket, folder, {r: files[r] for r in picked}, listed, a.workers)
        line, problems = restore_said(got, len(picked), None)
        rec.update({k: len(got[k]) for k in ("verified", "mismatched", "missing", "failed")})
        rec.update(restored=rec["verified"] + rec["mismatched"], bytes=got["bytes"],
                   problems=problems[:8], line=line)
        say(f"restore --sample: {line}")
        if problems:
            raise Failed(f"the sample restore found {len(problems)} of {len(picked)} files short: "
                         + "; ".join(problems[:4]) + (" ..." if len(problems) > 4 else ""))
        rec["ok"] = True
    except Failed as e:
        rec["said"] = scrub(e)[:600]
        raise
    except Exception as e:                                      # noqa: BLE001
        rec["said"] = scrub(f"{type(e).__name__}: {e}")[:600]
        raise
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
            rec["removed"] = not folder.exists()
            if not rec["removed"]:
                say(f"  the sample's folder could not all be removed: {folder}")
        rec["seconds"] = round(time.time() - t0, 1)
        if not a.dry_run:
            save_record(root, SAMPLE_RECORD, rec)


def backup_news(root, now):
    """pull's word on this laptop's own backup, from its records here and
    nothing of the bucket, in two lines: the last backup (THE BACKUP'S OWN
    RECORD), a failure as BACKUP FAILED and one more than BACKUP_DAYS old as
    STALE; and the last sample restore (A SAMPLE RESTORE, MONTHLY), a failure
    as SAMPLE RESTORE FAILED and one more than a week past due as STALE. The
    morning triage reads them in pull's lines."""
    return [backup_line(root, now), sample_line(root, now)]


def _days_since(rec, now):
    return max(0.0, (now.timestamp() - float(rec.get("epoch") or 0)) / 86400)


def _a_test(rec):
    """What a line adds for a record of a folder standing in for the bucket."""
    return ("" if (rec.get("bucket") or {}).get("kind") in (None, "r2") else
            "; it was a test against a folder, not the real bucket")


def backup_line(root, now):
    """backup_news's line on the last backup (THE BACKUP'S OWN RECORD)."""
    rec = read_record(root, BACKUP_RECORD)
    if not rec:
        return (f"NO BACKUP on record here ({BACKUP_RECORD}), which every backup has written since "
                "16 November 2026: python3 src/ops/cloud.py backup")
    days, test = _days_since(rec, now), _a_test(rec)
    if not rec.get("ok"):
        return (f"BACKUP FAILED -- the last one, {days:.0f} days ago ({rec.get('at')}): "
                f"{str(rec.get('said') or 'it recorded no reason')[:300]}{test}")
    man = rec.get("manifest") or {}
    said = (f"the last backup was {days:.0f} days ago ({rec.get('at')}): "
            f"{int(rec.get('sent') or 0):,} files sent, {human(rec.get('sent_bytes') or 0)}; the "
            f"backup holds {int(man.get('count') or 0):,} files, {human(man.get('bytes') or 0)}{test}")
    if days > BACKUP_DAYS:
        return f"STALE -- {said}; more than {BACKUP_DAYS} days: python3 src/ops/cloud.py backup"
    return said


def sample_line(root, now):
    """backup_news's line on the last sample restore (A SAMPLE RESTORE, MONTHLY)."""
    rec = read_record(root, SAMPLE_RECORD)
    if not rec:
        return (f"NO SAMPLE RESTORE on record here ({SAMPLE_RECORD}): python3 src/ops/cloud.py "
                f"restore --sample {SAMPLE_FILES} tries {SAMPLE_FILES} of the backup's files")
    days, test = _days_since(rec, now), _a_test(rec)
    if not rec.get("ok"):
        return (f"SAMPLE RESTORE FAILED -- the last one, {days:.0f} days ago ({rec.get('at')}): "
                f"{str(rec.get('said') or 'it recorded no reason')[:300]}{test}")
    said = (f"the last sample restore was {days:.0f} days ago ({rec.get('at')}): "
            f"{rec.get('verified', 0)} of {rec.get('picked', 0)} files verified, from "
            f"{rec.get('folders', 0)} folders of the backup{test}")
    if days > SAMPLE_DAYS + 7:
        return (f"STALE -- {said}; one is due every {SAMPLE_DAYS} days: python3 src/ops/cloud.py "
                f"restore --sample {SAMPLE_FILES}")
    return said


# ------------------------------------------------------------------- pull ---
#
# The laptop takes back what the nights did. READ-ONLY TOWARDS THE BUCKET:
# nothing below puts, copies or deletes an object there, and preflight reads
# every function cmd_pull reaches to hold it to that.

def load_pull_record(root):
    try:
        d = json.loads(local(root, PULL_RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def save_pull_record(root, rec):
    p = local(root, PULL_RECORD)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")
    swap(tmp, p)


def write_whole(dst, data):
    """Bytes to a file, whole or not at all: beside it first, then renamed."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    tmp.write_bytes(data)
    swap(tmp, dst)


def create_whole(dst, data):
    """Bytes to a file that must not exist yet, whole or not at all.
    FileExistsError, with nothing written, when one is there -- however late
    it arrived. Written beside it first and hard-linked into place, so the
    name appears only complete and only if it is free; where the disk cannot
    make a hard link, an O_EXCL create, which is exclusive though not whole."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    tmp.write_bytes(data)
    try:
        os.link(tmp, dst)
    except FileExistsError:
        raise
    except OSError:
        fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0))
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
    finally:
        tmp.unlink(missing_ok=True)


def set_aside(root, rel, day):
    """This machine's copy of rel, kept under archive/cloud/set-aside/<day>/
    before pull puts the bucket's in its place. Returns where."""
    dst = local(root, f"{SET_ASIDE}/{day}/{rel}")
    if dst.exists():
        dst = dst.with_name(f"{dst.name}~{datetime.now():%H%M%S}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(local(root, rel), dst)
    return dst.relative_to(Path(root)).as_posix()


def pull_days(a, rec, today):
    """(days, note): the days whose logs this pull looks for -- --day, or from
    the day BEFORE the last pull's to today, at most PULL_DAYS of them -- and
    a sentence when the record needed correcting, or "".

    The day before, because a night's folder is named for the day it started
    in Eastern time, and a pull can run before that night has sent it: the
    weekly starts at 04:17 UTC on Monday, which in winter is 11:17 p.m. on
    Sunday, so a pull early on Monday records Monday as done while Sunday's
    folder is still to come. A day looked at twice costs a listing; the
    files already here are "already here". A through-date after today (a
    clock that was wrong, or a record from another machine) would make the
    range empty for as long as it stays ahead, so it is taken as today, and
    said."""
    from datetime import date, timedelta
    if a.day:
        try:
            return [date.fromisoformat(a.day).isoformat()], ""
        except ValueError:
            raise Failed(f"--day {a.day!r} is not a date (YYYY-MM-DD)")
    earliest = today - timedelta(days=PULL_DAYS - 1)
    key = "changes_through" if a.changes_only else "logs_through"
    last, note = rec.get(key), ""
    try:
        through = date.fromisoformat(last) if last else None
    except ValueError:
        through, note = None, f"the pull record's {key} ({last!r}) is not a date, and is ignored"
    if through and through > today:
        note = (f"the pull record says the last pull took them through {through}, which is "
                f"after today ({today}): this machine's clock, or the record, is wrong, so "
                "today is used")
        through = today
    start = max(earliest, through - timedelta(days=1)) if through else earliest
    return ([(start + timedelta(days=k)).isoformat() for k in range((today - start).days + 1)],
            note)


def _refusal_doc(data):
    try:
        d = json.loads(data.decode("utf-8"))
        return d if isinstance(d, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def pull_refusal(bucket, root, kit, dry, day):
    """The bucket's refusal record against this laptop's. ([lines], [failures],
    what the bucket holds). A refusal only ever arrives or stays here; the
    older of two is set aside, never dropped.

    What each stops is refusal.force()'s sentence, because three readers read
    one differently: check() for 24 hours, the lane and GitHub's night for as
    long as it is on file. And a refusal on this laptop the bucket holds none
    of is a FAILURE while it stands -- the night would ask the address this
    laptop was refused by -- unless it is the one a person cleared from the
    bucket. The unsent marker is lifted only once the bucket holds the
    refusal this laptop holds, or there is none here.

    Where the laptop holds none, the bucket's is CREATED here, never written
    over whatever is there by then (create_whole): a fetch's refusal.note()
    can record one between the look above and the write, and replacing it
    would lose the laptop's newest refusal. When one did arrive, the two are
    compared as any two are."""
    import refusal
    entry = _refusal_entry(kit)
    here_p, marker = local(root, entry["path"]), local(root, UNSENT)
    theirs = bucket.get_bytes("state/refused.json")
    mine = here_p.read_bytes() if here_p.exists() else None
    lines, bad = [], []
    if theirs is not None and mine is None and not dry:
        try:
            create_whole(here_p, theirs)
        except FileExistsError:
            mine = here_p.read_bytes()
            lines.append(f"a refusal was recorded here ({_who(_refusal_doc(mine))}) while this "
                         f"pull read the bucket's; it is not written over, and the two are "
                         "compared")
    t = _refusal_doc(theirs) if theirs is not None else {}
    held = ("none" if theirs is None else
            {"where": t.get("where"), "at": t.get("at"), "sha256": _sha(theirs)})
    what = _who(t)
    cleared = ((load_state_record(root) or {}).get("cleared") or {}).get("refused.json")
    after = mine                    # what this laptop holds once this pull is done
    told = False                    # a failure already names send-refusal
    if theirs is None and mine is None:
        lines.append("no refusal on file in the bucket or here")
    elif theirs is None:
        m = _refusal_doc(mine)
        if cleared == _sha(mine):
            lines.append(f"{entry['path']} ({_who(m)}) is on file here and the bucket holds "
                         "none: a person cleared this one from the bucket, and python3 "
                         "refusal.py --clear lifts it here")
        elif refusal.hours_left(m) is not None:
            told = True
            bad.append(f"THIS LAPTOP'S REFUSAL ({_who(m)}, {entry['path']}) IS NOT IN THE BUCKET, "
                       f"which holds none, so GitHub's night would still ask the address this "
                       f"laptop was refused by. python3 src/ops/cloud.py send-refusal sends it (to the "
                       f"bucket, not the General Court); python3 refusal.py --clear lifts it "
                       f"here, if a person has decided it is over")
        else:
            lines.append(f"{entry['path']} ({_who(m)}) is on file here and the bucket holds "
                         f"none. It is older than {refusal.QUIET_HOURS} hours, so hand fetches "
                         "here are not stopped by it; the lane here is, and GitHub's night "
                         "never sees it: python3 src/ops/cloud.py send-refusal sends it if it should "
                         "stop the night too, and python3 refusal.py --clear lifts it here")
    elif mine is None:
        after = theirs                  # created here above, unless dry
        lines.append(f"THE BUCKET HOLDS A REFUSAL ({what}): "
                     f"{'it would go' if dry else 'it is now'} on file here too, as "
                     f"{entry['path']}. It is {refusal.force(t)}. Lifting it is a person's "
                     "decision, after netcheck.py: python3 src/ops/cloud.py clear-refusal lifts the "
                     "bucket's and python3 refusal.py --clear this one; lifting only this one "
                     "brings it back at the next pull")
    elif mine == theirs:
        lines.append(f"the same refusal ({what}) is on file in the bucket and here. It is "
                     f"{refusal.force(t)}")
    else:
        m = _refusal_doc(mine)
        newer = float(t.get("epoch") or 0) > float(m.get("epoch") or 0)
        if newer:
            after = theirs
            kept = f"{SET_ASIDE}/{day}/{entry['path']}" if dry else set_aside(root, entry["path"], day)
            if not dry:
                write_whole(here_p, theirs)
            lines.append(f"the bucket's refusal ({what}) is newer than this laptop's "
                         f"({_who(m)}), and {'would take' if dry else 'takes'} its place here; "
                         f"this laptop's is kept at {kept}. It is {refusal.force(t)}")
        else:
            lines.append(f"this laptop's refusal ({_who(m)}) is newer than the bucket's ({what}) "
                         f"and stays. The bucket's is {refusal.force(t)}; this laptop's waits "
                         "behind it, and when a person lifts the bucket's, python3 src/ops/cloud.py "
                         "send-refusal sends this one")
    if marker.exists():
        lift = (after is None or (theirs is not None and after == theirs)
                or (theirs is None and cleared == _sha(after)))
        if lift:
            if not dry:
                marker.unlink(missing_ok=True)
            lines.append(f"{UNSENT}: " + ("there is no refusal here to send" if after is None else
                                          "a person cleared this one from the bucket"
                                          if theirs is None else
                                          "the bucket holds this laptop's refusal, so the night "
                                          "stops at it")
                         + f"; the marker {'would be' if dry else 'is'} lifted")
        elif theirs is not None:
            lines.append(f"{UNSENT} stays: this laptop's refusal is not the bucket's, and waits "
                         "behind it (above)")
        elif not told:
            bad.append(f"a refusal met on this laptop never reached the bucket ({UNSENT}), "
                       "which holds none, so GitHub's night would still ask the General "
                       "Court: python3 src/ops/cloud.py send-refusal")
    return lines, bad, held


def pull_livestream_state(bucket, root, kit, dry):
    """state/livestreams.json to where livestreams.py reads it. ([lines])

    The night's record of the recordings it has seen and of those still
    waiting for captions, which the laptop's `livestreams.py --catch-up`
    reads and never writes: the night is its one writer, and this copy is
    only ever replaced by the bucket's. Until 30 September 2026 no pull
    brought it, so the catch-up could not start on the laptop at all."""
    entry = next((s for s in kit.get("state", []) if s["key"] == "livestreams.json"), None)
    if entry is None:
        return []
    data = bucket.get_bytes(f"state/{entry['key']}")
    if data is None:
        return ["the livestream state: the bucket holds none"]
    dst = local(root, entry["path"])
    if dst.exists() and dst.read_bytes() == data:
        return ["the livestream state: already here"]
    if not dry:
        write_whole(dst, data)
    return [f"the livestream state: {'would come down' if dry else 'taken'} "
            f"({human(len(data))}) to {entry['path']}"]


def pull_verdicts(bucket, root, dry, today):
    """state/last-night.json, last-dry-run.json, last-weekly.json and
    last-dry-weekly.json to archive/cloud/. ([lines], taken).

    A night's verdict from before yesterday is STALE: the morning triage
    reading "CLEAN" off it would be reading about a night that is not the
    last one, because the nightly on GitHub has not sent a verdict since. A
    dry run's is kept apart from the night's (nightly.DRY_VERDICT) and said to
    be one, so that it is never read as the night's; it is never stale, since
    dry runs are started by hand, when there is something to try. A dry
    weekly's -- a run of the weekly off main -- is kept apart from the week's
    the same way, and said to be one (DRY_VERDICTS)."""
    from datetime import timedelta
    lines, taken = [], 0
    yesterday = (today - timedelta(days=1)).isoformat()
    for key, rel in VERDICTS.items():
        data = bucket.get_bytes(f"state/{key}")
        if data is None:
            lines.append(f"{key}: the bucket holds none")
            continue
        v = _refusal_doc(data)
        dst = local(root, rel)
        same = dst.exists() and dst.read_bytes() == data
        if not same and not dry:
            write_whole(dst, data)
        taken += 0 if same else 1
        stale = key == "last-night.json" and str(v.get("day") or "") < yesterday
        kind = DRY_VERDICTS.get(key) or v.get("kind") or "?"
        lines.append(("STALE -- the newest night's verdict is from before yesterday, so the "
                      "nightly on GitHub has not sent one since (its Actions tab says why): "
                      if stale else "")
                     + f"{key}: {kind} of {v.get('day') or '?'}, "
                     f"{'CLEAN' if v.get('clean') else 'NOT CLEAN'}"
                     + ("" if v.get("clean") else
                        " -- " + "; ".join(str(x) for x in (v.get("not_clean") or [])[:3]))
                     + (" -- with a warning: " + "; ".join(str(x) for x in v["warnings"][:2])
                        if v.get("clean") and v.get("warnings") else "")
                     + (f"; already at {rel}" if same else
                        f"; {'would go' if dry else 'now'} at {rel}"))
    return lines, taken


def pull_logs(bucket, root, kit, days, changes_only, known, take, dry, day):
    """The night's logs and change lists for `days`, from logs/<day>/.

    The newest copy of each name wins: kit-up sends a second one of a day under
    the name with ~HHMMSS after it. A local file of that name is replaced only
    when pull wrote it and it is unchanged since (`known`), or --take names it.
    Returns (taken {rel: sha256}, same {rel: sha256}, clashes, set aside,
    failures, other names left in the bucket, {rel: size} of what was taken).
    """
    never, want = never_rx(kit), set(days)
    groups, other = {}, 0
    for key, size in bucket.list("logs/").items():
        parts = key.split("/")
        if len(parts) != 3 or parts[1] not in want:
            continue
        base, _, stamp = parts[2].partition("~")
        folder = next((f for rx, f in PULL_LOGS if rx.match(base)), None)
        if folder is None:
            other += 1
            continue
        rel = f"{folder}/{base}"
        if (changes_only and not CHANGES.match(base)) or any(rx.match(rel) for rx in never):
            continue
        groups.setdefault(rel, []).append((stamp, key, size))
    taken, same, clash, aside, bad, sizes = {}, {}, [], [], [], {}
    for rel, variants in sorted(groups.items()):
        _, key, size = max(variants)
        try:
            data = bucket.get_bytes(key)
            if data is None or len(data) != size:
                raise OSError(f"arrived as {None if data is None else len(data)} bytes, "
                              f"not the {size:,} the listing says")
            sha, dst = _sha(data), local(root, rel)
            if dst.exists():
                here = sha256_of(dst)
                if here == sha:
                    same[rel] = sha
                    continue
                if known.get(rel) != here and rel not in take:
                    clash.append(rel)
                    continue
                if known.get(rel) != here and not dry:
                    aside.append(set_aside(root, rel, day))
            if not dry:
                write_whole(dst, data)
            taken[rel] = sha
            sizes[rel] = len(data)
        except Exception as e:                                  # noqa: BLE001
            bad.append(f"{key}: {type(e).__name__}: {e}")
    return taken, same, clash, aside, bad, other, sizes


def kit_history(bucket, today, days=35):
    """{path: {sha256, ...}}: every copy of each file the bucket's kit manifest
    has recorded -- the current manifest and the older ones kept under
    replaced/<day>/state/ (the lifecycle rule keeps them 30 days). Settles a
    night's file this laptop has no pull record of: a copy the bucket ever
    held is one the laptop sent or took, not one it changed."""
    from datetime import timedelta
    hist = {}

    def add(doc):
        for rel, e in ((doc or {}).get("files") or {}).items():
            hist.setdefault(rel, set()).add((e or {}).get("sha256"))
    add(read_manifest(bucket, "kit")[0])
    name = MANIFEST.format("kit").split("/", 1)[1]
    for k in range(days):
        d = f"{today - timedelta(days=k):%Y-%m-%d}"
        rx = re.compile(rf"^replaced/{d}/state/{re.escape(name)}(?:~\d+)?$")
        for key in bucket.list(f"replaced/{d}/state/"):
            if rx.match(key):
                try:
                    add(json.loads((bucket.get_bytes(key) or b"{}").decode("utf-8")))
                except (ValueError, UnicodeDecodeError):
                    pass
    return hist


def pull_kit(a, bucket, root, kit, known, take, day, today):
    """The night's kit files, down to this laptop where the bucket's differs
    and this laptop's copy is still the one it last had in common with the
    bucket. Returns a dict of what it found and did."""
    man, _ = read_manifest(bucket, "kit")
    if man is None:
        raise Failed(f"{bucket.describe()} has no {MANIFEST.format('kit')}: seed-kit has "
                     "not run, so there is no kit to take anything back from")
    never = never_rx(kit)
    night, r = {}, {"laptop": 0, "nobody": 0, "site": 0, "never": 0}
    for rel, ent in man["files"].items():
        owner = owner_of(kit, rel)
        if any(rx.match(rel) for rx in never):
            r["never"] += 1
        elif owner == "laptop":
            r["laptop"] += 1
        elif owner is None:
            r["nobody"] += 1
        elif rel.startswith(PULL_NOT):
            r["site"] += 1
        else:
            night[rel] = ent
    hashes = Hashes(root)
    todo, here, clash, unknown, bad = {}, [], [], [], []
    # (size, mtime_ns) of each file as it was judged -- None for one that was
    # not there -- so that one changed between then and its replacement is a
    # clash, not overwritten: the judging can take minutes on a large kit.
    pre = {}
    for rel, ent in sorted(night.items()):
        try:
            check_rel(rel)
            if not local(root, rel).exists():
                todo[rel] = ent
                pre[rel] = None
                continue
            cur = hashes.entry(rel)
        except (Failed, OSError) as e:
            bad.append(f"{rel}: {e}")
            continue
        pre[rel] = (cur["size"], cur["mtime_ns"])
        if cur["sha256"] == ent["sha256"] and cur["size"] == ent["size"]:
            here.append(rel)
        elif rel in known and known[rel][1] == cur["sha256"]:
            todo[rel] = ent
        elif rel in known:
            clash.append(rel)
        else:
            unknown.append((rel, cur["sha256"]))
    if unknown:
        hist = kit_history(bucket, today)
        for rel, sha in unknown:
            if sha in hist.get(rel, ()):
                todo[rel] = night[rel]
            else:
                clash.append(rel)
    taking = sorted(rel for rel in clash if rel in take)
    clash = sorted(rel for rel in clash if rel not in take)
    for rel in taking:
        todo[rel] = night[rel]
    gone = sorted(rel for rel in known if rel not in man["files"])
    r.update(todo=todo, here=here, clash=clash, taking=taking, gone=gone, got=set(),
             bad=bad, aside=[], night=len(night), moved=[])
    if a.dry_run:
        return r
    for rel in taking:
        r["aside"].append(set_aside(root, rel, day))
    lock = threading.Lock()
    prog = Progress("taken", len(todo), sum(e["size"] for e in todo.values()))

    def one(item):
        rel, ent = item
        dst = local(root, rel)
        tmp = dst.with_name(dst.name + ".part")
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            bucket.get_file(f"kit/{rel}", tmp, size=ent["size"])
            size, sha = tmp.stat().st_size, sha256_of(tmp)
            if size != ent["size"] or sha != ent["sha256"]:
                raise OSError(f"arrived as {size:,} bytes, sha256 {sha[:12]}; the "
                              f"manifest says {ent['size']:,}, {ent['sha256'][:12]}")
            # Looked at again just before it is replaced: a file written here
            # since it was judged -- a build, an editor -- is this laptop's
            # change, and a clash like any other.
            try:
                st = dst.stat()
                now_is = (st.st_size, st.st_mtime_ns)
            except FileNotFoundError:
                now_is = None
            if now_is != pre.get(rel):
                tmp.unlink(missing_ok=True)
                with lock:
                    r["clash"].append(rel)
                    r["moved"].append(rel)
                return
            swap(tmp, dst)
            ns = int(ent.get("mtime_ns") or 0)
            if ns:
                os.utime(dst, ns=(ns, ns))
            st = dst.stat()
            with hashes.lock:
                hashes.seen[rel] = [st.st_size, st.st_mtime_ns, sha]
        except Exception as e:                                  # noqa: BLE001
            tmp.unlink(missing_ok=True)
            with lock:
                r["bad"].append(f"{rel}: {type(e).__name__}: {e}")
            return
        with lock:
            r["got"].add(rel)
        prog.tick(size)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(one, sorted(todo.items())))
    hashes.save()
    for rel in here + sorted(r["got"]):
        known[rel] = [night[rel]["size"], night[rel]["sha256"]]
    for rel in gone:
        known.pop(rel, None)
    return r


def take_paths(root, raw):
    """--take's paths as the /-relative paths pull names clashes by.

    A person copies a path from pull's own message, from a listing or from
    Explorer, so .\\x, ./x, x\\y and an absolute path under the working folder
    are all the same file. Anything that is not a file in the working folder
    is refused, naming --take -- not cloud_kit.json, which check_rel names."""
    return {rel_path(root, p, "--take", "as pull names a clash: Docket.txt, "
                                        "logs/nightly-2026-09-26.log") for p in raw or []}


def rel_path(root, p, flag, like):
    """One path a person typed, as the /-relative path the kit names it by.

    Shared by pull --take and send-night since 17 October 2026: a person
    copies a path from a message, a listing or Explorer, and both read it the
    same way. A path outside the working folder is refused naming `flag`,
    with `like` saying how a right one looks."""
    base = Path(root).resolve()
    q = p.strip()
    if Path(q).is_absolute() or re.match(r"^[A-Za-z]:", q):
        try:
            q = Path(q).resolve().relative_to(base).as_posix()
        except ValueError:
            raise Failed(f"{flag} {p!r} is not under the working folder {base}")
    q = q.replace("\\", "/")
    while q.startswith("./"):
        q = q[2:]
    try:
        return check_rel(q)
    except Failed:
        raise Failed(f"{flag} {p!r} is not a path of a file in the working folder ({like})")


def bucket_is_the_nights(bucket):
    """Whether the bucket holds what a night leaves: the kit manifest or a
    night's verdict. One with neither is empty, or not the night's, and
    reading "no refusal" from it proves nothing -- so pull stops before it
    reads the refusal record, and records no read."""
    for key in (MANIFEST.format("kit"), "state/last-night.json"):
        if bucket.head(key) is not None:
            return True
    return False


def full_pull_news(bucket, kit, rec, now):
    """--changes-only's word on everything else: how old the last FULL pull
    is, and how many of the night's files the bucket's kit manifest has
    changed since -- which a morning of changes-only pulls would otherwise
    leave unsaid while the laptop's copies of them grow old. Read-only: the
    manifest, and this laptop's pull record."""
    full = rec.get("full") or {}
    try:
        man = read_manifest(bucket, "kit")[0]
    except Failed as e:
        return [f"the bucket's kit manifest would not read ({e}), so what the nights changed "
                "since the last full pull is not known"]
    if man is None:
        return ["the bucket holds no kit manifest"]
    never, known = never_rx(kit), rec.get("kit") or {}
    night = {rel: e for rel, e in man["files"].items()
             if owner_of(kit, rel) == "night" and not rel.startswith(PULL_NOT)
             and not any(rx.match(rel) for rx in never)}
    newer = sorted(rel for rel, e in night.items()
                   if (known.get(rel) or [None, None])[1] != e.get("sha256"))
    if not full.get("epoch"):
        return [f"NO FULL PULL has run here: the night's {len(night):,} files in the bucket's "
                f"kit are not on this laptop as the nights left them ({len(newer):,} differ "
                "from anything pull brought). python3 src/ops/cloud.py pull brings them"]
    hours = (now.timestamp() - float(full["epoch"])) / 3600
    return [f"the last full pull was {hours:.0f} hours ago ({full.get('at') or '?'}); the "
            f"bucket's kit manifest has {len(newer):,} of the night's {len(night):,} files "
            "changed since"
            + (": python3 src/ops/cloud.py pull brings them" if newer else ", so nothing waits")
            + (". OLDER THAN 48 HOURS: preflight fails on it" if hours > 48 else "")]


def cmd_pull(a, root):
    """The laptop takes back what the nights changed. The module docstring says
    what comes down and where; this only ever reads the bucket."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        raise Failed("pull is the laptop's. On GitHub's machine, which starts empty, "
                     "state-down and kit-down are the commands.")
    # A FOLDER IS NOT THE BUCKET. Its read of the refusal record never counts
    # (refusal.refusal_read wants a read of R2), but a folder pull in the
    # repository whose fetches that record governs would still bring a test's
    # files over the laptop's real ones.
    if a.local_bucket and home(root) and (Path(root) / "archive/runs-in-the-cloud.json").exists() \
            and not a.allow_local_bucket:
        raise Failed("--local-bucket is a test, and this is the stood-down repository that "
                     "holds secrets.json: a folder's files and refusal record are not the "
                     "night's. Pull from the real bucket here, or test in another folder "
                     "(--root); --allow-local-bucket says a test here is meant")
    quiet_disk(root)
    kit = load_kit(root)
    bucket = open_bucket(a)
    rec = load_pull_record(root)
    now = datetime.now()
    today, day = now.date(), f"{now:%Y-%m-%d}"
    take = take_paths(root, a.take)
    days, note = pull_days(a, rec, today)
    mode = "--changes-only" if a.changes_only else "a full pull"
    say(f"pull{' --dry-run' if a.dry_run else ''}: {mode} from {bucket.describe()}, "
        f"logs of {days[0]}" + (f" to {days[-1]}" if len(days) > 1 else ""))
    if note:
        say(f"  ({note})")
    last = rec.get("changes_through" if a.changes_only else "logs_through")
    if not a.day and last and not note and last < days[0]:
        say(f"  (the last pull took them to {last}; days before {days[0]} are not looked "
            f"for, {PULL_DAYS} being the most one pull looks back. --day YYYY-MM-DD takes "
            "one of them; the bucket keeps a month)")
    if not bucket_is_the_nights(bucket):
        raise Failed(f"{bucket.describe()} holds neither {MANIFEST.format('kit')} nor "
                     "state/last-night.json: it is empty, or not the night's. Nothing was "
                     "taken, and its refusal record was not read or recorded, because \"no "
                     "refusal\" from a bucket the night never wrote to says nothing")
    failures, clashes = [], []

    # 1. THE REFUSAL, first and recorded at once: it is what a General Court
    # fetch on this laptop waits for, whatever happens to the rest. The time
    # recorded is taken before the read, so a read is never dated later than
    # it happened; and which bucket was read, because only a read of the real
    # one counts (refusal.refusal_read).
    read_at = time.time()
    lines, bad, held = pull_refusal(bucket, root, kit, a.dry_run, day)
    for ln in lines:
        say(f"  refusal: {ln}")
    failures += bad
    if not a.dry_run:
        rec["refusal"] = {"read": read_at, "at": now.isoformat(timespec="seconds"),
                          "kind": bucket.kind, "bucket": bucket.name, "holds": held}
        save_pull_record(root, rec)
        if bucket.kind != "r2":
            say(f"  refusal: read from {bucket.describe()}, which is not the real bucket, so "
                "it does not count as reading the night's refusal record")

    # 2. THE VERDICTS
    lines, n_verdicts = pull_verdicts(bucket, root, a.dry_run, today)
    for ln in lines:
        say(f"  verdict: {ln}")

    # 3. THE LOGS AND THE CHANGE LISTS
    files = rec.setdefault("files", {})
    taken, same, lclash, laside, lbad, other, lsizes = pull_logs(
        bucket, root, kit, days, a.changes_only, files, take, a.dry_run, day)
    if not a.dry_run:
        files.update(taken)
        files.update(same)
    show("logs and change lists " + ("that would come down" if a.dry_run else "taken"),
         list(taken), lsizes)
    for p in laside:
        say(f"  this laptop's copy kept at {p}")
    clashes += lclash
    failures += lbad
    changes = sorted(r for r in {**taken, **same} if r.startswith("reports/"))
    if not changes:
        say(f"  NO CHANGE LIST in the bucket for {days[0]}"
            + (f" to {days[-1]}" if len(days) > 1 else "")
            + ": no night installed the day's files then, or none has sent its logs yet. "
              "The verdict above says what the night did.")
    if not a.changes_only and not any(r.startswith("logs/nightly-") for r in {**taken, **same}):
        say(f"  NO NIGHTLY LOG in the bucket for {days[0]}"
            + (f" to {days[-1]}" if len(days) > 1 else "")
            + ": the night has not run since, or has not reached kit-up, which sends it")

    # 4. THE KIT -- or, for --changes-only, how far behind it this laptop is.
    k = None
    if a.changes_only:
        for ln in full_pull_news(bucket, kit, rec, now):
            say(f"  kit: {ln}")
    else:
        known = rec.setdefault("kit", {})
        k = pull_kit(a, bucket, root, kit, known, take, day, today)
        todo = k["todo"]
        show("the night's files " + ("that would come down" if a.dry_run else "to take"),
             list(todo), {r: e["size"] for r, e in todo.items()})
        for p in k["aside"]:
            say(f"  this laptop's copy kept at {p}")
        show("in this laptop's pull record and gone from the bucket's kit; left as they "
             "are", k["gone"], {})
        show("changed on this laptop while this pull ran, and left as they are", k["moved"], {})
        clashes += k["clash"]
        failures += k["bad"]

    # 5. THE LIVESTREAM STATE, which the laptop's caption catch-up reads.
    if not a.changes_only:
        for ln in pull_livestream_state(bucket, root, kit, a.dry_run):
            say(f"  {ln}")

    # 6. THIS LAPTOP'S OWN BACKUP, from its records here: never a failure of
    # the pull's, and never a read of the bucket.
    for ln in backup_news(root, now):
        say(f"  backup: {ln}")

    stray = sorted(take - set(k["taking"] if k else []) - set(taken))
    if stray:
        say(f"  --take named {', '.join(stray)}, which {'is' if len(stray) == 1 else 'are'} "
            "not a clash in this pull; nothing was set aside for "
            f"{'it' if len(stray) == 1 else 'them'}")
    if not a.dry_run:
        rec.update(at=now.isoformat(timespec="seconds"), epoch=time.time(),
                   mode="changes-only" if a.changes_only else "full")
        # THE LAST FULL PULL: the one --changes-only and preflight measure
        # the laptop's copies of the night's files by. A pull whose kit step
        # could not bring every file down whole does not count; one with
        # clashes does, because a clash is this laptop's own change, named
        # by every pull until --take settles it.
        if k and not k["bad"]:
            rec["full"] = {"epoch": time.time(), "at": now.isoformat(timespec="seconds"),
                           "clashes": len(k["clash"])}
        if not a.day:
            rec["changes_through"] = days[-1]
            if not a.changes_only:
                rec["logs_through"] = days[-1]
        save_pull_record(root, rec)

    would = "to take" if a.dry_run else "taken"
    parts = []
    if k:
        moved = k["todo"] if a.dry_run else {r: k["todo"][r] for r in k["got"]}
        parts.append(f"the night's files {len(moved):,} {would} "
                     f"({human(sum(e['size'] for e in moved.values()))}), "
                     f"{len(k['here']):,} already here, {len(k['clash']):,} clashing, "
                     f"{k['laptop']:,} the laptop's left alone")
    parts.append(f"logs and change lists {len(taken)} {would} "
                 f"({human(sum(lsizes.values()))}), {len(same)} already here, "
                 f"{len(lclash)} clashing"
                 + (f", {other} other names left in the bucket" if other else ""))
    parts.append(f"verdicts {n_verdicts} {would}")
    parts.append("the refusal record read" + ("" if a.dry_run else " and recorded"))
    say(f"pull{' --dry-run, nothing written' if a.dry_run else ''}: " + "; ".join(parts))
    problems = []
    if failures:
        problems.append(f"{len(failures)} did not come down whole or need a person: "
                        + "; ".join(failures[:4]) + ".")
    if clashes:
        problems.append(
            f"{len(clashes)} file(s) the night owns differ here from the copy this laptop "
            f"last had in common with the bucket, so this laptop changed them and pull left "
            f"them alone: {', '.join(clashes[:8])}. A night's file never goes back up from "
            "the laptop, so what changed here reaches nobody; a laptop build rewriting the "
            "carried outputs is the usual cause. To set this laptop's copies aside under "
            f"{SET_ASIDE}/{day}/ and take the bucket's:\n  python3 src/ops/cloud.py pull --take "
            + " ".join(clashes))
    if problems:
        raise Failed(" ".join(problems))


# ------------------------------------------------------------- send-night ---
#
# A PERSON'S SEND OF A NIGHT'S FILE (17 October 2026). The module docstring
# says what it is for and what it refuses; what follows keeps those rules.

# The only files send-night sends: the caption results, whose entries are
# recordings it can count, and whose times the timestamp probe can score. A
# re-read on a subset of the recordings is how 842 recordings' results were
# once discarded (CLAUDE.md). Every other file of the night's goes back only
# with the night's own kit-up: a laptop's copy of the day's files or the
# archive is something this could check against nothing.
KEYED = ("candidate_segments.json", "caption_spans.json")
# The one of them the timestamp probe scores (livestreams.MARKERS).
SCORED = "candidate_segments.json"
# How long GitHub gives the night's job: nightly.yml's timeout-minutes, which
# preflight holds this to. A night started as late as its window allows may
# still be running this long after the window closes, and the job is often
# started late.
NIGHT_JOB_MINUTES = 300


def recordings_in(rel, data):
    """({recording: entry}, {side: map}) of a caption-results file's bytes.
    ValueError when the bytes are not that file's shape.

    The maps beside candidate_segments.json's recordings are segment_markers'
    one definition of them (SIDES): this kept a copy of that list for an
    afternoon, and it lacked _named_before, which would have counted as a
    recording. Their entries come and go with a re-read -- a recording read
    again answers for its own _absent -- so only a map gone whole counts as
    dropped."""
    from segment_markers import SIDES
    doc = json.loads(data)
    if not isinstance(doc, dict):
        raise ValueError("not a JSON object")
    if rel == "caption_spans.json":
        recs = doc.get("recordings")
        if not isinstance(recs, dict):
            raise ValueError('no "recordings" map')
        return recs, {}
    sides = {s: doc[s] for s in SIDES if s in doc}
    bad = [s for s, v in sides.items() if not isinstance(v, dict)]
    if bad:
        raise ValueError(f"{', '.join(bad)} is not a map of recordings")
    return {k: v for k, v in doc.items() if k not in SIDES}, sides


def send_night_late(root):
    """Why a send now could cross a night's own copy of the file, or "".

    Inside GitHub's night window (refusal.NIGHT_WINDOWS, the one definition)
    a scheduled night or weekly may hold the copy it took down; its kit-up
    would find this one in its place, keep it, file the night's under
    replaced/ and fail, and what that night read would reach no site. And a
    build or a nightly writing here would have this send a file half
    written. night_unfinished() asks the bucket about the time after the
    window."""
    import refusal
    w = refusal.night_window()
    if w:
        s, e, what = w
        return (f"GitHub's night window is open ({refusal.describe_window(s, e, what)}), so a "
                "night may hold the copy it took down, and its kit-up would find this one in "
                "its place. Send once the window has closed")
    try:
        quiet_disk(root)
    except Failed as e:
        return str(e).rstrip(".")
    return ""


def last_night(now):
    """(start, end) of the newest nightly window to have opened by `now`:
    the entry of refusal.NIGHT_WINDOWS that is every day's."""
    import refusal
    from datetime import timedelta, timezone
    (sh, sm), (eh, em) = next((s, e) for wd, s, e, _ in refusal.NIGHT_WINDOWS if wd is None)
    for back in (0, 1):
        d = (now - timedelta(days=back)).date()
        start = datetime(d.year, d.month, d.day, sh, sm, tzinfo=timezone.utc)
        if start <= now:
            return start, datetime(d.year, d.month, d.day, eh, em, tzinfo=timezone.utc)
    raise Failed("refusal.NIGHT_WINDOWS has no window that opened in the last two days")


def night_unfinished(bucket):
    """The sentence for a night that may still be running past its window,
    or "".

    THE WINDOW IS NOT THE NIGHT. It closes at 13:30 UTC, but GitHub often
    starts the night late and gives its job NIGHT_JOB_MINUTES, so a night
    can be running well after. The tool learns that a night has finished
    the way pull does: its verdict, state/last-night.json, which the night
    sends at its end whatever happened, carrying the day it started in
    Eastern time. Until that day's verdict is there, and until no night
    started inside the window could still be running, nothing is sent. The
    clock is the one refusal's guards read (GRANITE_CLOCK_UTC in a test)."""
    import refusal
    from datetime import timedelta
    now = refusal._utc()
    start, end = last_night(now)
    until = end + timedelta(minutes=NIGHT_JOB_MINUTES)
    if now >= until:
        return ""
    day = refusal.eastern(start)[0].date().isoformat()
    raw = bucket.get_bytes("state/last-night.json")
    had = str((_refusal_doc(raw) if raw is not None else {}).get("day") or "")
    if had >= day:
        return ""
    return (f"the night of {day} has sent no verdict to state/last-night.json (the newest is "
            f"{had or 'none'}), and GitHub gives its job {NIGHT_JOB_MINUTES} minutes from a start "
            f"that is often late, so it may still hold the copy it took down until "
            f"{until:%H:%M} UTC. Look at the Actions tab; send once its verdict is in, or after "
            "then")


def refusal_unsent(bucket, root, kit):
    """The sentence for a refusal on file here that the bucket does not hold,
    or "": one in force, or one the unsent marker names, while the bucket
    holds none and a person has not cleared it -- the case pull and state-up
    fail on, read here without writing anything. The night would ask the
    address this laptop was refused by, which matters more than any send."""
    import refusal
    here = local(root, _refusal_entry(kit)["path"])
    mine = here.read_bytes() if here.exists() else None
    if mine is None or bucket.get_bytes("state/refused.json") is not None:
        return ""
    cleared = ((load_state_record(root) or {}).get("cleared") or {}).get("refused.json")
    if cleared == _sha(mine):
        return ""
    if local(root, UNSENT).exists() or refusal.hours_left(_refusal_doc(mine)) is not None:
        return (f"a refusal on file here ({_who(_refusal_doc(mine))}) is not in the bucket, "
                "which holds none, so GitHub's night would still ask the address this laptop "
                "was refused by: python3 src/ops/cloud.py send-refusal first")
    return ""


def waiting_release(bucket, cur, rels):
    """{path: run} for each path a New term run's night holds for kit-release
    that is not yet released: kit/ still holds the copy that night took down.
    kit-release refuses to release over any other copy, so a send now would
    cost that run its release."""
    out = {}
    for key in sorted(bucket.list("nights/")):
        parts = key.split("/")
        if len(parts) != 3 or parts[2] != "kit.json":
            continue
        try:
            doc = json.loads((bucket.get_bytes(key) or b"{}").decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        files, base = doc.get("files") or {}, doc.get("base") or {}
        for rel in rels:
            if rel not in files and rel not in (doc.get("removed") or []):
                continue
            there = (cur.get(rel) or {}).get("sha256")
            if there == base.get(rel) and there != (files.get(rel) or {}).get("sha256"):
                out.setdefault(rel, parts[1])
    return out


def kept_copy(bucket, key, sha, today, days=7):
    """The bytes of the copy of `key` whose sha256 is `sha` that a Replacer
    kept under replaced/<day>/ in the last `days` days, newest first, or None:
    what a send that stopped halfway replaced, and so what it compared with."""
    from datetime import timedelta
    folder, name = key.rsplit("/", 1)
    for back in range(days):
        d = f"{today - timedelta(days=back):%Y-%m-%d}"
        prefix = f"replaced/{d}/{folder}/"
        names = [k for k in bucket.list(prefix)
                 if k == prefix + name or k.startswith(prefix + name + "~")]
        for k in sorted(names, reverse=True):
            data = bucket.get_bytes(k)
            if data is not None and _sha(data) == sha:
                return data
    return None


def probe_line(score):
    """The timestamp probe's header for one copy, in the words the night's
    verdict uses (livestreams)."""
    if score is None:
        return "the probe would not run"
    if not score.get("marked"):
        return "nothing to score"
    return (f"places {score['placed']} of {score['marked']} hand-timed proceedings, median "
            f"{score['median']}s")


def score_markers(root, old, new):
    """(why the copy sent scores worse, or "", the probe of the bucket's copy,
    the probe of the copy sent).

    THE TIMESTAMP GUARD, kept by the send that brings a pattern re-read to
    the site. CLAUDE.md: nothing about timestamps goes on the site before
    probe_alignment.py --truth has been run and the median has not
    regressed. The laptop's evening job held its send to that until it was
    retired on 10 October 2026, and the night's own guard (livestreams.guard)
    holds every reading of the night's to it -- taking whatever copy kit/
    holds as its baseline, so a worse copy sent from here would become the
    standard the night is measured by. Both copies are scored by livestreams'
    own probe and judged by its own rule (worse), run in the working folder,
    where the hand-timed proceedings are."""
    import livestreams
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="gr-send-probe-"))
    try:
        before = {"marked": 0, "placed": 0, "median": None}
        if old is not None:
            (d / "bucket.json").write_bytes(old)
            before = livestreams.probe(d / "bucket.json", cwd=root)
        (d / "sent.json").write_bytes(new)
        after = livestreams.probe(d / "sent.json", cwd=root)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if after is None or before is None:
        return ("the timestamp probe (probe_alignment.py --truth) would not run on "
                + ("either copy" if after is None and before is None else
                   "the copy sent" if after is None else "the bucket's copy")
                + ", so the copy sent could not be scored"), before, after
    if before.get("marked"):
        return livestreams.worse(before, after), before, after
    return "", before, after


def cmd_send_night(a, root):
    """A night's caption results, from this laptop, over the bucket's copy: a
    person's deliberate act. The module docstring says why, and what it
    refuses; --dry-run is what the person runs first."""
    import tempfile
    if os.environ.get("GITHUB_ACTIONS") == "true":
        raise Failed("send-night is a person's, on the laptop. On GitHub's machine kit-up "
                     "sends what the night changed.")
    # A FOLDER IS NOT THE BUCKET, as for pull: a folder send in the
    # repository that holds secrets.json would rewrite this laptop's pull
    # record, and its copy of the file, to match a test's folder.
    if a.local_bucket and home(root) and (Path(root) / "archive/runs-in-the-cloud.json").exists() \
            and not a.allow_local_bucket:
        raise Failed("--local-bucket is a test, and this is the stood-down repository that "
                     "holds secrets.json: a send to a folder would record a folder's copy as "
                     "the bucket's in this laptop's pull record. Send to the real bucket here, "
                     "or test in another folder (--root); --allow-local-bucket says a test "
                     "here is meant")
    kit = load_kit(root)
    like = "as cloud_kit.json names it: candidate_segments.json"
    rels = [rel_path(root, p, "send-night", like) for p in a.paths or []]
    if not rels:
        raise Failed("send-night sends the night's caption results a person names, and none "
                     "was named: python3 src/ops/cloud.py send-night candidate_segments.json "
                     "caption_spans.json --dry-run")
    twice = sorted({r for r in rels if rels.count(r) > 1})
    if twice:
        raise Failed(f"send-night names {', '.join(twice)} twice")
    froms = a.from_files or []
    if froms and len(froms) != len(rels):
        raise Failed(f"--from names {len(froms)} file(s) for {len(rels)} path(s): give one "
                     "--from for each PATH, in the same order, or none to send this laptop's "
                     "own copies")
    # ONLY THE CAPTION RESULTS, AND NEVER WHAT NO COMMAND SENDS.
    never = never_rx(kit)
    for rel in rels:
        if any(rx.match(rel) for rx in never):
            raise Failed(f"{rel} is on {KIT_FILE}'s never list, which no command sends "
                         "anywhere. Nothing was sent.")
        if rel.startswith(PULL_NOT):
            raise Failed(f"{rel} is the built site's or the build cache's, which are each "
                         "build's own and never sent by hand. Nothing was sent.")
        owner = owner_of(kit, rel)
        if owner == "laptop":
            raise Failed(f"{rel} is the laptop's in {KIT_FILE}, and seed-kit sends the "
                         "laptop's files; send-night sends only the night's. Nothing was sent.")
        if owner != "night":
            raise Failed(f"{rel} is not in the kit {KIT_FILE} describes, so it is no night's "
                         "file. Nothing was sent.")
        if rel not in KEYED:
            raise Failed(f"{rel} is the night's, but send-night sends only the caption results "
                         f"({', '.join(KEYED)}), whose recordings it can count and whose times "
                         "it can score; the night's other files go back only with its own "
                         "kit-up. Nothing was sent.")
    srcs = {}
    for i, rel in enumerate(rels):
        src = (Path(froms[i]) if froms else local(root, rel)).resolve()
        if not src.is_file():
            raise Failed(f"{src} is not a file here, so there is no copy of {rel} to send")
        srcs[rel] = src
    late = send_night_late(root)
    if late and not a.dry_run:
        raise Failed(late + ". Nothing was sent.")
    bucket = open_bucket(a)
    man, _ = read_manifest(bucket, "kit")
    if man is None:
        raise Failed(f"{bucket.describe()} has no {MANIFEST.format('kit')}: seed-kit has not "
                     "run, so there is no kit to send a night's file into")
    cur = man["files"]
    remote = bucket.list("kit/")
    running = night_unfinished(bucket)
    unsent = refusal_unsent(bucket, root, kit)
    if not a.dry_run:
        for why in (running, unsent):
            if why:
                raise Failed(why + ". Nothing was sent.")
    waiting = waiting_release(bucket, cur, rels)
    allowed = set(a.allow_dropping or [])
    now = datetime.now()
    today, day = now.date(), f"{now:%Y-%m-%d}"
    say(f"send-night{' --dry-run' if a.dry_run else ''}: {len(rels)} of the night's caption "
        f"results to kit/ in {bucket.describe()}")
    plan, todo, halfway, same, refused, used = {}, [], [], [], [], set()
    for rel in rels:
        src, key, there = srcs[rel], f"kit/{rel}", cur.get(rel)
        # The bytes read once, so the copy counted and scored is the copy sent.
        data = src.read_bytes()
        ent = {"size": len(data), "sha256": _sha(data), "mtime_ns": src.stat().st_mtime_ns}
        plan[rel] = {"src": src, "ent": ent, "data": data}
        mine_is = "this laptop's own copy" if src == local(root, rel).resolve() else f"--from {src}"
        say(f"  {rel}, {mine_is}")
        say(f"    sends {ent['size']:>13,} bytes, sha256 {ent['sha256']}")
        if there is not None and key not in remote:
            raise Failed(f"the bucket's kit manifest records {rel}, and {key} is not there: "
                         "the kit is not what its manifest says. Nothing was sent.")
        if there is not None:
            say(f"    over  {there['size']:>13,} bytes, sha256 {there['sha256']}, the bucket's")
        else:
            say("    the bucket's kit manifest records no copy of it")
        if there is not None and there["sha256"] == ent["sha256"] and there["size"] == ent["size"]:
            say("    already the bucket's copy: nothing to send")
            same.append(rel)
            continue
        # A SEND THAT STOPPED HALFWAY (the review of 17 October 2026): kit/
        # already holds this very copy, and the manifest and this laptop's
        # record were never written, so the next night's kit-down would find
        # the kit short. Its own sha256 says so, as resumed() reads one for
        # seed-kit: it is compared with what it replaced, as that send
        # compared it, and recorded, not sent again. Any other copy in kit/
        # that the manifest does not record is another writer's.
        meta = (bucket.head(key) or {}) if key in remote else None
        old = None
        if meta is not None and meta.get("sha256") == ent["sha256"]:
            halfway.append(rel)
            say("    kit/ holds this copy already, from a send that stopped before it was "
                "recorded: compared as that send compared it, and recorded, not sent again")
            if there is not None:
                old = kept_copy(bucket, key, there["sha256"], today)
                if old is None:
                    raise Failed(f"{key} is the copy sent, from a send that stopped halfway, "
                                 f"but the copy it replaced (sha256 {there['sha256'][:12]}) is "
                                 "not under replaced/ to be compared with. Nothing was recorded.")
        elif meta is not None and (there is None
                                   or meta.get("sha256") not in (None, there["sha256"])):
            raise Failed(f"{key} is not the copy the kit manifest records (its sha256 is "
                         f"{str(meta.get('sha256'))[:12]}, the manifest's "
                         f"{(there or {}).get('sha256', 'none')[:12]}): another machine may be "
                         "sending it now. Nothing was sent.")
        else:
            todo.append(rel)
            if there is not None:
                old = bucket.get_bytes(key)
                if old is None or _sha(old) != there["sha256"]:
                    raise Failed(f"{key} did not read as the copy the kit manifest records. "
                                 "Nothing was sent.")
        # WHAT THE COPY SENT HOLDS, against what the bucket's does.
        try:
            mine, mine_sides = recordings_in(rel, data)
        except ValueError as e:
            refused.append(f"{rel} from {src} will not read as {rel} ({e})")
            continue
        theirs, their_sides, old_reads = {}, {}, old is not None
        if old is not None:
            try:
                theirs, their_sides = recordings_in(rel, old)
            except ValueError as e:
                old_reads = False
                say(f"    THE BUCKET'S COPY WILL NOT READ ({e}): it holds no recording this "
                    "send can keep or lose, and goes to replaced/ like any other")
        added = sorted(set(mine) - set(theirs))
        dropped = sorted(set(theirs) - set(mine)) + sorted(set(their_sides) - set(mine_sides))
        changed = sorted(k for k in set(mine) & set(theirs) if mine[k] != theirs[k])
        say(f"    recordings: {len(mine):,} in the copy sent, {len(theirs):,} in the bucket's: "
            f"{len(added):,} added, {len(changed):,} changed, {len(dropped):,} dropped")
        for label, names in (("added", added), ("changed", changed)):
            if names:
                say(f"      {label}: {', '.join(names[:8])}"
                    + (f" and {len(names) - 8:,} more" if len(names) > 8 else ""))
        for s in sorted(set(mine_sides) | set(their_sides)):
            m, t = mine_sides.get(s) or {}, their_sides.get(s) or {}
            say(f"      {s}: {len(m):,} recordings in the copy sent, {len(t):,} in the "
                f"bucket's, {len(set(t) - set(m)):,} of the bucket's not in it")
        used |= allowed & set(dropped)
        lost = [k for k in dropped if k not in allowed]
        if dropped:
            say(f"      DROPPED: {', '.join(dropped[:20])}"
                + (f" and {len(dropped) - 20:,} more" if len(dropped) > 20 else "")
                + (f" ({len(dropped) - len(lost):,} of them named by --allow-dropping)"
                   if len(lost) < len(dropped) else ""))
        if lost:
            refused.append(f"{rel} from {src} drops {len(lost):,} of the bucket's "
                           f"{len(theirs) + len(their_sides):,} recordings and maps "
                           f"({', '.join(lost[:8])}{' ...' if len(lost) > 8 else ''}): a "
                           "re-read on a subset destroys the rest. --allow-dropping names the "
                           "ones a person accepts losing")
        if rel == SCORED:
            why, before, after = score_markers(root, old if old_reads else None, data)
            say(f"    timestamp probe, the bucket's copy: {probe_line(before)}")
            say(f"    timestamp probe, the copy sent:     {probe_line(after)}")
            import livestreams
            like = livestreams.paired_line(livestreams.paired(before, after))
            if like:
                say(f"    like with like: {like}")
            if why:
                refused.append(f"{rel} from {src} scores worse than the bucket's: {why}. "
                               "Nothing about timestamps goes on the site that makes the "
                               "probe's median worse (CLAUDE.md)")
    if allowed - used:
        say(f"  --allow-dropping names {', '.join(sorted(allowed - used))}, which no copy "
            "sent drops")
    for rel, run in sorted(waiting.items()):
        refused.append(f"run {run}'s New term night holds {rel} for kit-release, which "
                       "refuses to release over a copy that is not the one it took down: "
                       "send once that run is released or gone")
    if refused:
        raise Failed("; ".join(refused) + ". Nothing was sent.")
    total = sum(plan[r]["ent"]["size"] for r in todo)
    if a.dry_run:
        for why in (late, running, unsent):
            if why:
                say(f"  A SEND NOW WOULD BE REFUSED: {why}")
        say(f"--dry-run: nothing sent. {len(todo):,} files, {human(total)} would go to kit/ "
            f"in {bucket.describe()}, each copy it replaces kept under replaced/{day}/kit/ "
            f"first; {len(halfway):,} left in kit/ by a send that stopped would be recorded; "
            f"{len(same):,} already the bucket's.")
        return
    # THE COPY EACH REPLACES MUST STILL BE THE ONE COMPARED WITH: a night's
    # kit-up between the comparison and the send would otherwise be written
    # over by a copy that was never compared with what it sent.
    now_man, _ = read_manifest(bucket, "kit")
    moved = [r for r in todo + halfway
             if ((now_man or {}).get("files", {}).get(r) or {}).get("sha256")
             != (cur.get(r) or {}).get("sha256")]
    if moved:
        raise Failed(f"the bucket's copy of {', '.join(moved)} changed while this ran, so it "
                     "is not the one compared with. Nothing was sent; run it again.")
    rep = Replacer(bucket, day)
    sent, fails = {}, []
    stage = Path(tempfile.mkdtemp(prefix="gr-send-night-"))
    try:
        for rel in todo + halfway:
            ent, key = plan[rel]["ent"], f"kit/{rel}"
            try:
                if rel in todo:
                    staged = stage / rel
                    staged.write_bytes(plan[rel]["data"])
                    if key in remote:
                        rep.keep(key)
                    bucket.put_file(staged, key, {"sha256": ent["sha256"],
                                                  "mtime_ns": str(ent["mtime_ns"])})
                back = bucket.get_bytes(key)
                if back is None or len(back) != ent["size"] or _sha(back) != ent["sha256"]:
                    raise OSError(f"{key} did not read back as it was sent; the copy it "
                                  f"replaced is under replaced/")
            except Exception as e:                              # noqa: BLE001
                fails.append(f"{rel}: {type(e).__name__}: {e}")
                continue
            sent[rel] = ent
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    doc = None
    if sent:
        try:
            doc = write_manifest(bucket, "kit", sent, [], "send-night", rep)
        except Exception as e:                                  # noqa: BLE001
            raise Failed(f"{', '.join(sent)} went to kit/, and the kit manifest was not written "
                         f"({type(e).__name__}: {e}), so the next night's kit-down would find "
                         "the kit short. Run send-night again: it finds the copy sent in kit/ "
                         "and records it.")
    # THIS LAPTOP'S SIDE. The copy sent is now the one this laptop holds in
    # common with the bucket, so pull's record says so and the next pull
    # finds no clash. A --from copy takes this laptop's copy's place, which
    # is set aside first, as pull --take sets one aside.
    rec = load_pull_record(root)
    known = rec.setdefault("kit", {})
    hashes = Hashes(root)
    aside = []
    for rel in list(sent) + same:
        src, ent = plan[rel]["src"], plan[rel]["ent"]
        dst = local(root, rel)
        try:
            if src != dst.resolve():
                if dst.exists() and sha256_of(dst) != ent["sha256"]:
                    aside.append(set_aside(root, rel, day))
                write_whole(dst, plan[rel]["data"])
                os.utime(dst, ns=(ent["mtime_ns"], ent["mtime_ns"]))
                st = dst.stat()
                hashes.seen[rel] = [st.st_size, st.st_mtime_ns, ent["sha256"]]
        except OSError as e:
            fails.append(f"{rel} (this laptop's copy): {type(e).__name__}: {e}")
            continue
        known[rel] = [ent["size"], ent["sha256"]]
    hashes.save()
    save_pull_record(root, rec)
    for p in aside:
        say(f"  this laptop's own copy kept at {p}; the copy sent is in its place")
    fresh = [r for r in sent if r in todo]
    say(f"send-night: sent {len(fresh):,} files, "
        f"{human(sum(sent[r]['size'] for r in fresh))}; {len(sent) - len(fresh):,} a stopped "
        f"send left in kit/ recorded; {len(same):,} already the bucket's; {rep.n:,} older "
        f"copies kept under replaced/{day}/; {PULL_RECORD} records the copy sent")
    if doc:
        say(f"  {MANIFEST.format('kit')}: {doc['count']:,} files, {human(doc['bytes'])}")
    if fails:
        raise Failed(f"{len(fails)} of {len(todo) + len(halfway) + len(same):,} did not go "
                     f"whole: {'; '.join(fails[:4])}. Run send-night again: a copy that reached "
                     "kit/ is found there and recorded, not sent twice.")


# ------------------------------------------------------- the captions inbox --

def inbox_listing(bucket):
    """{video: {"manifest": key or None, "files": {key: size}}}: what the inbox
    holds, from one listing. A key under INBOX of no shape inbox_add writes is
    filed under the video "", so that inbox-clear can say it is there; no
    command here writes one, and none removes one."""
    out = {}
    for key, size in sorted(bucket.list(INBOX).items()):
        m, f = _INBOX_MANIFEST.match(key), _INBOX_FILE.match(key)
        e = out.setdefault((m or f).group(1) if (m or f) else "",
                           {"manifest": None, "files": {}})
        if m:
            e["manifest"] = key
        else:
            e["files"][key] = size
    return out


def inbox_add(bucket, video, src, doc):
    """The laptop's one write to the bucket (livestreams.py --to-inbox): one
    recording's caption file, and the manifest naming it, under INBOX. The
    manifest written, or None where the recording has one already, which is
    left as it is.

    It adds and never replaces. The file goes to a key named for its own
    sha256, sent only where nothing is, and is read back against that sha256
    before the manifest is written, so a manifest never names a file that is
    not whole in the bucket; the manifest goes last, and only where there is
    none. Removing an entry is the night's (inbox-clear), never the laptop's.
    A key outside INBOX, or of another shape, is refused before anything is
    sent."""
    src = Path(src)
    data = src.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    mkey, fkey = f"{INBOX}{video}.json", f"{INBOX}{video}/{sha}/{src.name}"
    if not (_INBOX_MANIFEST.match(mkey) and _INBOX_FILE.match(fkey)):
        raise Failed(f"{fkey} is not an inbox key: only a recording's caption file goes "
                     "in the captions inbox")
    if bucket.head(mkey) is not None:
        return None
    if bucket.head(fkey) is None:
        bucket.put_file(src, fkey, {"sha256": sha})
    back = bucket.get_bytes(fkey)
    if back is None or hashlib.sha256(back).hexdigest() != sha:
        raise Failed(f"{fkey} did not read back as the file sent, so its manifest was not "
                     "written; the next run sends it again")
    manifest = dict(doc, video=video, file=src.name, key=fkey, size=len(data), sha256=sha)
    bucket.put_bytes(mkey, (json.dumps(manifest, indent=1, sort_keys=True)
                            + "\n").encode("utf-8"))
    return manifest


def inbox_report(bucket, doc):
    """The laptop's other write to the bucket (livestreams.py --to-inbox):
    the record of one run, under INBOX_RUNS, named for its "at" (THE LAPTOP'S
    RUN RECORDS). Added like an entry, and never written over: the key, or
    None where a record of that second is there already. A record naming no
    time, or heavier than INBOX_RUN_MOST, is refused before anything is
    sent."""
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)Z", str(doc.get("at") or ""))
    key = f"{INBOX_RUNS}{''.join(m.groups()[:3])}T{''.join(m.groups()[3:])}Z.json" if m else ""
    if not _INBOX_RUN.match(key):
        raise Failed(f"a run's record names no time it ran ({str(doc.get('at'))[:40]!r}), so it "
                     "was not sent")
    data = (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode("utf-8")
    if len(data) > INBOX_RUN_MOST:
        raise Failed(f"a run's record of {len(data):,} bytes is not one, so it was not sent")
    if bucket.head(key) is not None:
        return None
    bucket.put_bytes(key, data)
    return key


def inbox_runs(bucket):
    """The laptop's run records in the bucket, oldest first: [key]. A key
    under INBOX_RUNS of another shape is not one, and is left alone."""
    return sorted(k for k in bucket.list(INBOX_RUNS) if _INBOX_RUN.match(k))


def cmd_inbox_down(a, root):
    """The night's, before its livestream step: every entry of the captions
    inbox to INBOX_LOCAL, whatever its bytes (THE CAPTIONS INBOX). Writes
    nothing in the bucket."""
    bucket = open_bucket(a)
    entries = inbox_listing(bucket)
    dst = local(root, INBOX_LOCAL)
    if not a.dry_run:
        # What an earlier run left here is not tonight's inbox.
        shutil.rmtree(dst, ignore_errors=True)
        dst.mkdir(parents=True, exist_ok=True)
    whole, short, loose, size = 0, [], 0, 0
    for vid, e in sorted(entries.items()):
        if not vid or not e["manifest"]:
            loose += len(e["files"])
            continue
        raw = bucket.get_bytes(e["manifest"])
        if raw is None:
            continue
        why, doc, data, name = "", None, None, ""
        try:
            doc = json.loads(raw.decode("utf-8"))
            key, name = str(doc.get("key") or ""), str(doc.get("file") or "")
            fm = _INBOX_FILE.match(key)
            if not (fm and fm.group(1) == vid and fm.group(2) == name):
                why = "its manifest names no caption file of its own"
        except (ValueError, UnicodeDecodeError, AttributeError):
            why = "its manifest will not read"
        if not why:
            data = bucket.get_bytes(key)
            if data is None:
                why = f"{name} is not in the bucket"
            elif len(data) != doc.get("size") \
                    or hashlib.sha256(data).hexdigest() != doc.get("sha256"):
                why = f"{name} does not match its manifest"
        if not a.dry_run:
            write_whole(dst / f"{vid}.json", raw)
            if data is not None:
                write_whole(dst / vid / name, data)
        size += len(raw) + len(data or b"")
        if why:
            short.append(f"{vid} ({why})")
        else:
            whole += 1
    for s in short:
        say(f"  does not pass, and the livestream step will refuse it: {s}")
    # The laptop's newest run record, for the night's verdict (THE LAPTOP'S RUN
    # RECORDS), beside the inbox and not in it. One that will not read as a
    # record is not brought: the verdict says there is none, which is the
    # truth about the laptop's reports.
    runs, run_dst, ran = inbox_runs(bucket), local(root, INBOX_RUN_LOCAL), None
    if runs:
        raw = bucket.get_bytes(runs[-1])
        try:
            if raw is not None and len(raw) <= INBOX_RUN_MOST and \
                    isinstance(json.loads(raw.decode("utf-8")), dict):
                ran = raw
        except (ValueError, UnicodeDecodeError):
            ran = None
    if not a.dry_run:
        if ran is not None:
            write_whole(run_dst, ran)
        else:
            run_dst.unlink(missing_ok=True)
    say(f"inbox-down: {whole} entr{'y' if whole == 1 else 'ies'} whole, {len(short)} that "
        f"will not pass, {loose} loose file(s) with no manifest; {human(size)} "
        + ("would come down (dry run)" if a.dry_run else f"to {INBOX_LOCAL}")
        + "; " + (f"the laptop's newest run record, {runs[-1][len(INBOX_RUNS):-len('.json')]}"
                  + ("" if ran is not None else ", will not read, so none")
                  if runs else "no record of the laptop's runs")
        + ("" if a.dry_run or ran is None else f", to {INBOX_RUN_LOCAL}"))


def cmd_inbox_clear(a, root):
    """The night's, after its last state-up: each entry the bucket's state no
    longer waits for (livestreams.inbox_spent) copied to replaced/ and
    removed (THE CAPTIONS INBOX). Never on a dry night."""
    if dry_night(a):
        say("inbox-clear: a dry run clears nothing from the captions inbox. What it took "
            "went into its own state, which does not go back, so the next real night "
            "takes it again.")
        return
    bucket = open_bucket(a)
    entries = inbox_listing(bucket)
    unknown = len((entries.pop("", None) or {}).get("files") or {})
    raw = bucket.get_bytes(INBOX_STATE)
    if raw is None:
        say(f"inbox-clear: {bucket.describe()} holds no {INBOX_STATE}, so nothing says what "
            f"the night took; nothing is cleared, and {len(entries)} entr"
            f"{'y stays' if len(entries) == 1 else 'ies stay'}")
        return
    try:
        videos = json.loads(raw.decode("utf-8")).get("videos")
        if not isinstance(videos, dict):
            raise ValueError("no videos table")
    except (ValueError, UnicodeDecodeError, AttributeError) as e:
        raise Failed(f"{INBOX_STATE} in {bucket.describe()} will not read ({e}); nothing "
                     "was cleared from the captions inbox")
    import livestreams
    spent, kept = {}, 0
    for vid, e in sorted(entries.items()):
        entry = None
        if e["manifest"]:
            mraw = bucket.get_bytes(e["manifest"])
            entry = hashlib.sha256(mraw).hexdigest() if mraw is not None else None
        why = livestreams.inbox_spent(videos.get(vid), entry)
        if why:
            # The manifest first: an entry cut short is then loose files, which
            # no laptop mistakes for an entry and the next clear removes.
            spent[vid] = (why, ([e["manifest"]] if e["manifest"] else []) + sorted(e["files"]))
        else:
            kept += 1
    for vid, (why, _) in spent.items():
        say(f"  {vid}: {'would be ' if a.dry_run else ''}cleared -- {why}")
    # The laptop's run records but the newest (THE LAPTOP'S RUN RECORDS): the
    # night read the newest, and the older say nothing it needs.
    older = inbox_runs(bucket)[:-1]
    if (spent or older) and not a.dry_run:
        rep = Replacer(bucket, f"{datetime.now():%Y-%m-%d}")
        for key in [k for _, keys in spent.values() for k in keys] + older:
            rep.keep(key)
            bucket.delete(key)
    say(f"inbox-clear: {len(spent)} entr{'y' if len(spent) == 1 else 'ies'} "
        + ("would be cleared (dry run)" if a.dry_run else "cleared, to replaced/")
        + f", {kept} kept for the night" + (f", {unknown} key(s) of no inbox shape left "
                                              "alone" if unknown else "")
        + (f"; {len(older)} older record(s) of the laptop's runs "
           + ("would be cleared" if a.dry_run else "cleared") if older else ""))


# THE BUCKET'S SIZE, BY PREFIX (19 November 2026; the refactor's ops inventory,
# item 13: "nothing reads the bucket's size by prefix"). The weekly, after its
# state-down and before its fetches, lists the whole bucket once -- read only,
# one listing, no object read -- and keeps for each top-level prefix (kit/,
# state/, nights/, logs/, replaced/, inbox/, sources/, backup/) how many files,
# how many bytes and how old its oldest file is, with the change since last
# week's (the week's verdict's "bucket", which state-down brought), in
# BUCKET_RECORD; nightly.py --weekly --close folds it into the week's results.
#
# THE WARNING IS A LIFECYCLE RULE THAT IS NOT DELETING. The bucket has no size
# limit and its cost grows by the gigabyte, so no size is a natural line. The
# prefixes the bucket's lifecycle rules empty are: nights/ after a few days
# (three, as preview.yml and nightly.held_for_approval say; seven in the plan,
# and the rule itself never read back), logs/ after 30 days (seen on 7
# November 2026), and replaced/ after 30 (this file's docstring). A file older
# than the longest of those, and a day, means the rule is gone or not working,
# and the prefix grows without end: that is a warning, once a week.
BUCKET_RECORD = "logs/bucket-size.json"
# Last week's record, in the week's verdict, where state-down puts it
# (cloud_kit.json's state list; nightly.WEEKLY_VERDICT).
BUCKET_LAST_WEEK = "archive/last-weekly.json"
BUCKET_KEPT_DAYS = {"nights/": 7, "logs/": 30, "replaced/": 30}
BUCKET_GRACE_DAYS = 1
BUCKET_TOP = "(top level)"


def bucket_sizes(bucket, now=None, before=None):
    """THE BUCKET'S SIZE, BY PREFIX, from one dated listing of `bucket`: the
    record BUCKET_RECORD holds. `now` is seconds since the epoch; `before`
    last week's record, or None."""
    now = time.time() if now is None else now
    pre = {}
    for key, (size, when) in bucket.dated("").items():
        p = key.split("/", 1)[0] + "/" if "/" in key else BUCKET_TOP
        e = pre.setdefault(p, {"files": 0, "bytes": 0, "oldest": when})
        e["files"] += 1
        e["bytes"] += int(size)
        e["oldest"] = min(e["oldest"], when)
    prefixes = {p: {"files": e["files"], "bytes": e["bytes"],
                    "oldest_days": max(0, int((now - e["oldest"]) // 86400))}
                for p, e in sorted(pre.items(), key=lambda kv: (-kv[1]["bytes"], kv[0]))}
    rec = {"format": 1, "at": datetime.fromtimestamp(now).isoformat(timespec="seconds"),
           "bucket": bucket.describe(), "files": sum(e["files"] for e in prefixes.values()),
           "bytes": sum(e["bytes"] for e in prefixes.values()), "prefixes": prefixes}
    if isinstance(before, dict) and isinstance(before.get("bytes"), int):
        rec["before"] = {"at": before.get("at"), "bytes": before["bytes"],
                         "prefixes": {p: e.get("bytes") for p, e in
                                      (before.get("prefixes") or {}).items()
                                      if isinstance(e, dict)}}
    rec["warnings"] = bucket_warned(rec)
    rec["said"] = bucket_said(rec)
    return rec


def bucket_said(rec):
    """The record as one line of the week's results."""
    was = rec.get("before") or {}
    change = ""
    if isinstance(was.get("bytes"), int):
        d = rec["bytes"] - was["bytes"]
        change = f" ({'+' if d >= 0 else '-'}{human(abs(d))} since {str(was.get('at'))[:10]})"
    parts = ", ".join(f"{p} {human(e['bytes'])}" for p, e in rec["prefixes"].items())
    return (f"{human(rec['bytes'])} in {rec['files']:,} files{change}: "
            + (parts or "nothing in it"))


def bucket_warned(rec):
    """[sentence] for each prefix a lifecycle rule should empty whose oldest
    file is older than the rule keeps, and a day (BUCKET_KEPT_DAYS); [] for none."""
    out = []
    for p, days in BUCKET_KEPT_DAYS.items():
        e = rec["prefixes"].get(p)
        if e and e["oldest_days"] > days + BUCKET_GRACE_DAYS:
            out.append(f"The bucket's {p} holds a file {e['oldest_days']} days old, where its "
                       f"lifecycle rule keeps {days} days at most, so it keeps growing "
                       f"({human(e['bytes'])} now): check the rule for {p} in R2's settings "
                       "for the bucket.")
    return out


def cmd_bucket_size(a, root):
    """bucket-size: THE BUCKET'S SIZE, BY PREFIX, into BUCKET_RECORD, beside
    the run's id; and said. Read only toward the bucket."""
    bucket = open_to_read(a)
    week = Path(root) / BUCKET_LAST_WEEK
    try:
        last = json.loads(week.read_text(encoding="utf-8")).get("bucket")
    except (OSError, ValueError, AttributeError):
        last = None
    rec = bucket_sizes(bucket, before=last)
    rec["run_id"] = os.environ.get("GITHUB_RUN_ID", "")
    out = Path(root) / BUCKET_RECORD
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    say(f"{bucket.describe()}: {rec['said']}")
    for p, e in rec["prefixes"].items():
        say(f"  {p:<14}{e['files']:>9,} files  {human(e['bytes']):>12}  oldest {e['oldest_days']} days")
    for w in rec["warnings"]:
        say(f"WARNING {w}")
    say(f"kept in {BUCKET_RECORD}")


COMMANDS = {"kit-list": cmd_kit_list, "seed-kit": cmd_seed_kit,
            "kit-down": cmd_kit_down, "kit-up": cmd_kit_up,
            "state-down": cmd_state_down, "state-up": cmd_state_up,
            "clear-refusal": cmd_clear_refusal,
            "site-up": cmd_site_up, "site-down": cmd_site_down,
            "kit-release": cmd_kit_release,
            "backup": cmd_backup, "restore": cmd_restore,
            "pull": cmd_pull, "send-refusal": cmd_send_refusal,
            "send-night": cmd_send_night,
            "inbox-down": cmd_inbox_down, "inbox-clear": cmd_inbox_clear,
            "sources-up": lambda a, root: _sources("up", a, root),
            "sources-down": lambda a, root: _sources("down", a, root),
            "bucket-size": cmd_bucket_size}


def _sources(cmd, a, root):
    """The state documents, which state_sources.py carries: its own run, so
    its rules (one file per reading, nothing replaced) are kept in one place."""
    import state_sources
    argv = [cmd, "--root", str(root)] + (["--dry-run"] if a.dry_run else []) \
        + (["--local-bucket", a.local_bucket] if a.local_bucket else [])
    if state_sources.main(argv, locked=True) != 0:
        raise Failed(f"state_sources.py {cmd} did not finish; it says why above")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="The nightly's kit and the laptop's backup, in R2.")
    ap.add_argument("command", choices=sorted(COMMANDS))
    ap.add_argument("paths", nargs="*", metavar="PATH",
                    help="send-night: the night's kit files to send, as cloud_kit.json "
                         "names them; restore: DEST, the empty folder it restores into")
    ap.add_argument("--from", dest="from_files", action="append", metavar="FILE",
                    help="send-night: send this file as the PATH in the same place, instead "
                         "of this laptop's copy; once for each PATH, in order")
    ap.add_argument("--allow-dropping", action="append", metavar="NAME",
                    help="send-night: a recording of the bucket's copy a person accepts the "
                         "copy sent not holding; once for each")
    ap.add_argument("--dry-run", action="store_true",
                    help="say what would be sent, and send nothing")
    ap.add_argument("--sizes", action="store_true", help="kit-list: with sizes")
    ap.add_argument("--with-site", action="store_true",
                    help="backup: include the built site/, which it leaves out")
    ap.add_argument("--extras", action="store_true",
                    help="backup: gather the extras here too; a backup gathers them of itself "
                         "only in the repository that holds secrets.json")
    ap.add_argument("--allow-removals", action="store_true",
                    help="move more files to replaced/ than a normal run would")
    ap.add_argument("--local-bucket", metavar="FOLDER",
                    help="use a folder as the bucket (testing; no credentials)")
    ap.add_argument("--root", default=".", help="the working folder")
    ap.add_argument("--workers", type=int, default=None,
                    help=f"transfers at once (default {WORKERS}; kit-down and restore "
                         f"{DOWN_WORKERS})")
    ap.add_argument("--run", help="site-up, site-down, kit-release: the night's run id "
                                  "(GitHub's run id), which names nights/<run>/")
    ap.add_argument("--latest", action="store_true",
                    help="site-down: the newest night whose site was fit for production, "
                         "instead of --run")
    ap.add_argument("--dry-night", action="store_true",
                    help="kit-up, state-up: a dry run's night -- only what it fetched, its "
                         "logs apart and a refusal, a hold and its own verdict go back; "
                         "inbox-clear: nothing is cleared; on "
                         "GitHub's machine the workflow's DRY_RUN, or a run of a branch "
                         "other than main, says so whatever is passed")
    ap.add_argument("--hold", metavar="RUN",
                    help="kit-up, on a New term run: what the night changed waits under "
                         "nights/RUN/kit/ and stays out of kit/ until kit-release --run RUN")
    ap.add_argument("--site", default="site",
                    help="site-up, site-down: the built site's folder")
    ap.add_argument("--day", metavar="YYYY-MM-DD",
                    help="pull: that day's logs and change lists, instead of those "
                         "since the last pull")
    ap.add_argument("--changes-only", action="store_true",
                    help="pull: the refusal, the verdicts and the change lists, and "
                         "nothing else (the morning triage's)")
    ap.add_argument("--only", nargs="+", action="extend", metavar="GLOB",
                    help="seed-kit: send only the kit files these globs name; every "
                         "other change waits; restore: bring back only the files these "
                         "paths or globs name. As often as wanted")
    ap.add_argument("--take", nargs="+", metavar="PATH",
                    help="pull: set this laptop's copy of each named clash aside under "
                         f"{SET_ASIDE}/<day>/ and take the bucket's")
    ap.add_argument("--sample", type=int, metavar="N",
                    help="restore: N files chosen across the backup, restored into a folder "
                         "of their own, checked, deleted, and the result recorded at "
                         f"{SAMPLE_RECORD}")
    ap.add_argument("--allow-local-bucket", action="store_true",
                    help="tests only: let pull or send-night --local-bucket run in the "
                         "stood-down repository that holds secrets.json (pull's read of the "
                         "refusal record still never counts)")
    a = ap.parse_args(argv)
    if a.paths and a.command not in ("send-night", "restore"):
        ap.error(f"{a.command} takes no PATH; only send-night and restore do (pull names its "
                 "paths with --take)")
    if a.workers is None:
        a.workers = DOWN_WORKERS if a.command in ("kit-down", "restore") else WORKERS
    root = Path(a.root).resolve()
    t0 = time.time()
    try:
        if a.command == "kit-list":
            cmd_kit_list(a, root)
        elif a.command in ("pull", "send-night", "inbox-down", "inbox-clear") and a.dry_run \
                or a.command in ("restore", "bucket-size"):
            # A dry pull writes nothing, so there is no writer for the lock to
            # keep out -- and taking it would make archive/cloud/, a folder a
            # dry run has no business making. A dry send-night writes nothing
            # either, nor a dry inbox-down or inbox-clear (17 October 2026).
            # Nor does restore write anything another command reads, and a
            # whole one takes hours (16 November 2026). Nor bucket-size, whose
            # one file only the weekly's --close reads.
            COMMANDS[a.command](a, root)
        else:
            with machine_lock(root):
                COMMANDS[a.command](a, root)
    except Failed as e:
        print(scrub(f"\ncloud.py {a.command} FAILED: {e}"), file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print(f"\ncloud.py {a.command} FAILED: interrupted; what had been sent is "
              "recorded up to the last checkpoint", file=sys.stderr, flush=True)
        return 1
    except Exception as e:                                      # noqa: BLE001
        print(scrub(f"\ncloud.py {a.command} FAILED: {type(e).__name__}: {e}"),
              file=sys.stderr, flush=True)
        return 1
    if a.command != "kit-list":
        say(f"({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
