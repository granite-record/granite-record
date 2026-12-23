# src/ops/

The tools that keep the site running rather than build it: what the
workflows, the morning triage and a person run by its path.

- `cloud.py` -- the private R2 bucket: the nightly's kit and state going down
  and up, the built site handed between jobs, the laptop's backup, its
  restore and its pull. Both workflows run it as `python src/ops/cloud.py ...`.
- `backup_weekly.py` -- the laptop's weekly backup under Task Scheduler, with
  a sample restore every four weeks (see below); `backup_weekly.xml` is its
  Task Scheduler entry, which `--task-xml` fills in for a checkout.
- `livestreams.py` -- the night's new livestreams, indexed, captioned and
  read into the start times (`--since-state` in the nightly workflow,
  `--markers` in the build, `--catch-up` by hand on the laptop). It is the
  one script outside `src/fetch/youtube/` that asks YouTube, and preflight
  holds it to that. Since 17 October 2026 `--to-inbox` is the laptop's
  evening job under Task Scheduler: it asks YouTube for what the night's
  state lists as waiting and puts each caption file in the bucket's captions
  inbox, which the night takes with `--since-state --inbox` (cloud.py
  `inbox-down` before it, `inbox-clear` after the state goes back).
- `compile_reports.py` -- the reader reports from the report box's database,
  screened for the morning triage; the person's production pull.
- `inventory.py` and `handoff.py` -- a session's first and third commands:
  every file and its version, and `STATE.md` with the counts as measured.
- `person_numbers.py` -- the register of person numbers
  (`generated/person_numbers.json`, joined by `src/lib/people.py`): with no
  argument it says what tonight's join would add and writes nothing,
  `--issue` adds those so the number is frozen. A person's run, after a
  build; the nightly reads the register and never writes it.
- `record_moves.py` -- keeps every address a former member's page has moved
  from in `generated/moved_addresses.json`, so it answers with a 301 for
  good: merges what `site/former.json` names, never drops or re-points one
  (`--check` writes nothing).
- `translations.py` -- the site's translations: what is translated, what has
  gone stale, the proofreader's sheet out (`--sheet`) and back (`--take`),
  one entry set (`--set`) and the unused ones dropped (`--drop-unused`).
- `election_week.py` -- election week's routine work around the one step a
  person does, saving the Secretary of State's results files in a browser:
  `status`, `check`, and the `draft-*` commands that prepare entries for a
  person to review. Asks nobody anything.
- `file_printouts.py` -- puts the person's printouts of official pages where
  the guides' evidence is kept, under the names
  `records/sources/printouts/INDEX.csv` gives them, found by sha256 and
  copied, never moved (`--check` says which are filed).
- `state_sources.py` -- the state documents the guides and Learn pages rest
  on: the laptop, where a browser can read them, sends them (`up`) and a
  session takes them (`down`); also `check`, `report`, `due`, `officials`
  and `file`.
- `quick_preview.py` -- the quick preview: `plan`, `apply`, `check` and
  `deploy` put a change to the browser's files into the last good night's
  site, for the preview workflow.
- `captions_watch.py` -- read-only: warns when the laptop's evening job or
  the weekly canary has gone quiet, and when a read recording has no
  timestamp on the record (see below).
- `gr_register.py` -- the register of Granite Record's own ids
  (`generated/gr_ids.json`, `src/lib/gr_ids.py`): `--issue` gives the next one
  to a person the record names and the General Court gives no number, with
  the evidence, and `--found` records the General Court's number for one when
  it is found. A person's run: the nightly reads the register and never writes
  it, and an id once issued is never renumbered, reissued or deleted.
  `--offices` lists the holders of the first offices with pages whom
  `corrections/officials.json` links to no General Court record, with the ids
  they would get, and writes nothing; `--offices --apply` issues them, each
  naming the place it was issued for, and a name two places share is left to
  the person.

Run each from the repository root, `python3 src/ops/inventory.py`; each finds
the rest of the code by bare name through `_paths.py`. They moved here from
the root in the root tidy (8 October 2026), and the workflows, the morning
triage's commands and the documents name the new paths.

Does not belong here: a step of the build (`src/parse/`, `src/pages/` and the
rest, in `build_all.py`'s `plan()`), or a fetch from the General Court
(`src/fetch/gc_web/`). `build_all.py`, `nightly.py`, `preflight.py`,
`refusal.py` and `netcheck.py` stay at the root, where a person or a workflow
names them. The laptop's evening job, `laptop_evening.py`, which Task
Scheduler ran there, was retired on 10 October 2026, when the night
took the captions over (and deleted on 23 October); YouTube then refused the
night, and the captions inbox (17 October 2026) gave the laptop back an
evening job that writes no state: `python3 src/ops/livestreams.py --to-inbox`.

## The captions inbox's evening job (17 October 2026)

Once by hand first, in cmd: what it would ask for and send, then a real run.

    cd /d <checkout>
    python3 -X utf8 src\ops\livestreams.py --to-inbox --dry-run
    python3 -X utf8 src\ops\livestreams.py --to-inbox

Then registered with Task Scheduler, in cmd, from any folder, as one line:

    schtasks /create /tn "Granite Record captions inbox" /sc daily /st 19:30 /tr "cmd /c cd /d <checkout> && python3 -X utf8 src\ops\livestreams.py --to-inbox >> logs\captions-inbox.log 2>&1" /f

- `<checkout>` is the folder the repository is cloned into (for example
  `C:\code\granite-record`). `cd /d <checkout>` is in the task's own command because schtasks has no
  start-in folder: without it the task starts in System32, where nothing of
  this repository, `secrets.json` included, is found.
- `-X utf8`: output redirected to a file is otherwise written in the ANSI
  code page, and a recording's title with a character outside it would stop
  the run part way.
- `>>` appends each evening's run to `logs\captions-inbox.log`; the first
  line of each run carries its time.
- The command given to `/tr` is 103 characters, inside schtasks' limit of 261.
- With no `/ru`, the task is registered under your own account as "Run only
  when user is logged on" (Logon Mode: Interactive only), with no password
  kept. Where `python3` is the WindowsApps alias it must stay that way: the
  alias exists only in your logged-on session. An evening the machine is off
  or signed out is skipped, and the next one takes up whatever still waits.
- Since 22 December 2026 the working machine is a desktop, where this entry
  and the weekly backup's are both registered to run only while signed in,
  to start as soon as they can after a start they missed, and not to wake
  the machine. "The laptop" below is whichever machine runs them.

To see that it ran:

    schtasks /query /tn "Granite Record captions inbox" /v /fo list | findstr /c:"Last Run Time" /c:"Last Result" /c:"Logon Mode"
    findstr /c:"LIVESTREAMS TO-INBOX" <checkout>\logs\captions-inbox.log

Last Result 0 is a run that finished, a YouTube refusal included (its line in
the log says so); 1 is the bucket, the state in it or a send failing; 3 is
yt-dlp not installed; 9009 is `python3` not found. The next morning the
night's verdict counts what it took: "captioned tonight", the inbox's share
beside it.

Task Scheduler cannot tell a refused evening from a good one, so the night
does (18 October 2026). Each run adds a record of itself to the bucket,
`inbox/laptop/<when it ran>.json`: what it asked and sent, and the laptop's
latest refusal by YouTube and its hold. The night's verdict prints that
refusal beside GitHub's machine's, says what the run sent, and warns -- on
the run's page and to the warnings' Healthchecks check -- when there is no
record, when the newest is two evenings old, or when nothing has arrived in
the inbox for three days while recordings wait. The record also names each
waiting recording the laptop has closed with no captions published, and the
night records it so -- the schedule's approximate start kept -- and warns of
it no more (29 October 2026; `livestreams.py`, WHAT THE LAPTOP CLOSED).

## The captions canary, the silences and the heartbeat (12 November 2026)

The evening job asks YouTube for nothing when nothing waits, so a drift in
yt-dlp, node, the solver or YouTube went unseen until the next recording
(`reports/faster-updates-and-live-2026-11.md`, section 5). Three additions,
approved on 11 November, none of which touches the night's state, the inbox
or the bucket:

- `python3 -X utf8 src\ops\livestreams.py --canary`, weekly on the laptop:
  asks for the captions of one recording captioned in October
  (`CANARY_VIDEO`) into a scratch folder, checks they read and have October's
  shape (`CANARY_REFERENCE`), deletes them, and appends one line to
  `logs\captions-canary.log`: `<time> CANARY ok|FAIL|skipped -- <what>`.
  Exit 0 only for ok. It honours the laptop's refusal hold (a `skipped` week
  is not a pass) and never writes it.
- `python3 src/ops/captions_watch.py`, read-only, for the morning triage on the
  laptop: warns when the evening job has not written a line for 2 days, when
  the canary has not passed for 8, and, in the night's verdict too
  (`nightly.recordings_waiting_long`, for the read-but-unplaced half only; the
  night's own captions-wait warning already covers the waiting half), when a
  finished recording has waited for captions or been read with no timestamp on
  the record for more than 3 nights. A recording whose meeting the calendar's
  notices (`meetings.json`) show listed no bill can never have a timestamp,
  so it is left out of that last warning and the night's log says once how
  many; where the notices cannot tell, it stays in. Warnings, never failures.
- A heartbeat: with `GRANITE_HEARTBEAT_URL` in the environment, or
  `heartbeat_url` in `secrets.json`, `--to-inbox` and `--canary` ping that
  address when they finish, `/fail` appended when the run did not exit 0.
  Neither set, nothing is sent. The address is never committed.

## The weekly backup (16 November 2026)

The laptop's backup of everything git does not hold went to the bucket when
a person ran it, and nothing said how old it was. `backup_weekly.py` is its
job, once a week: `cloud.py backup`, which gathers the extras first -- the
repository's bundle, the memory, the scheduled tasks' instructions and these
Task Scheduler entries (`cloud.py`, THE BACKUP'S EXTRAS) -- tried three times
twenty minutes apart, since a build in progress refuses it; then
`cloud.py restore --sample 50` when the last good sample is four weeks old or
the last one failed; then one line, `BACKUP WEEKLY ok` or `BACKUP WEEKLY
FAILED -- what`. A failure is heard three ways: each step's record in
`archive/cloud/` (`backup.json`, `restore-sample.json`), which every
`cloud.py pull` prints at its end and the morning triage reads -- FAILED, or
STALE when the backup is more than two weeks old or the sample more than five;
Task Scheduler's Last Result, which is the job's exit code; and the night's
warning when the bucket's backup manifest is more than two weeks old, which
catches a week the job never ran at all.

Once by hand first, in cmd: what it would send and sample, then its Task
Scheduler entry for this checkout, registered with the settings the captions
inbox's entry has (run whether you are logged on or not, on battery too,
waking the laptop, and as soon as it can after a start it missed), which is
why it asks for your Windows password:

    cd /d <checkout>
    python3 -X utf8 src\ops\backup_weekly.py --dry-run
    python3 src\ops\backup_weekly.py --task-xml archive\backup-weekly-task.xml
    schtasks /create /tn "Granite Record weekly backup" /xml archive\backup-weekly-task.xml /ru "%USERDOMAIN%\%USERNAME%" /rp *

- `--task-xml` writes `backup_weekly.xml` with this checkout's folder in it,
  in the UTF-16 schtasks reads; the template names no one's folder. The entry
  runs `cmd /c cd /d "<checkout>" && python3 -X utf8 src\ops\backup_weekly.py
  >> logs\backup-weekly.log 2>&1` every Sunday at 05:30, and stops it after six
  hours.
- `logs/` is left out of the backup (`cloud_kit.json`), so the log stays here.

To see that it ran:

    schtasks /query /tn "Granite Record weekly backup" /v /fo list | findstr /c:"Last Run Time" /c:"Last Result"
    findstr /c:"BACKUP WEEKLY" <checkout>\logs\backup-weekly.log

and `python3 src/ops/cloud.py pull --changes-only` ends with the backup's and
the sample's lines.
