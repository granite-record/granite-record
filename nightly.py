#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-04.125
"""
The nightly run. Fetch the day's bulk files, rebuild, check, compile what
readers reported and what changed -- and publish only if told to.

    python3 nightly.py                 fetch, rebuild, check, write the day's reports
    python3 nightly.py --deploy        ... and publish, if every gate passes
    python3 nightly.py --no-fetch      rebuild and report from what is on disk
    python3 nightly.py --force         past the census gate (never past the file ceiling)

Meant for Task Scheduler. Everything it prints also goes to
logs/nightly-YYYY-MM-DD.log.

WHAT IT ASKS THE GENERAL COURT FOR

First the day's bulk files: snapshot_gencourt.py opens the Dynamic Data
Files page once, which rebuilds them, and takes its thirteen files and
Members.txt, ten seconds or a little more apart (src/lib/hosts.py's pace
for the General Court's web server). They are enough to notice what a day
changed -- Docket.txt drives the build, and a newly scheduled hearing, a
status change, a referral, a roll call and a new sponsor all arrive through it
-- and they are the one fetch that cannot be done later, because the files are
live views overwritten as a session moves. On the laptop that is all, and
once. On GitHub's machine (--runner, below) an export that comes back empty is
asked again, with the database once in its place (EMPTY_TRIES, DB_AFTER_TRIES,
TRIES_AFTER_DB); and under the same lock, each only while no refusal is on
file, the night goes on to the SQL host the General Court publishes (the study
committees' meetings, the current term's data, and the statutes on the nights
a new law takes effect), next session's bill requests (fetch_lsrs.py), the
two index pages of its calendars and journals (fetch_calendar_archive.py
--listing), and, since 16 November 2026, the calendars and journals those
pages list that the kit does not hold, DOCS_MOST a night at most
(fetch_calendar_archive.py --night). Every other network step build_all has
(bill pages, testimony, committee pages) stays out of the nightly; the build
runs --local. Sunday
night's weekly job (weekly(), on GitHub's machine only) asks for more: the
database's views of the committee rosters, the members who have left, the
study committees and the statutes, then two pages of gc.nh.gov for
committees.json.

IT ASKS ONLY WHEN NOTHING ELSE IS ASKING. This address has blocked the project
twice, the second time for two fetches at once, and the bill-text lane runs for
days. So before any request: a refusal on file, at any age, means no fetch
tonight (a run nobody watches does not decide a refusal is over); the lane's
lock held means no fetch tonight; a build already running means no run at all.
Deferring is not a failure and the log's first line says why. The lock is taken
for the fetch and released before the hour of building, which asks nothing.

IT DOES NOT PUBLISH UNLESS TOLD TO. `publish` deploys the live site, and a
nightly that published by default would publish whatever the working tree held
at three in the morning -- including someone's half-finished edit. With
--deploy it publishes only a tree whose tracked files are all committed, and
only past every gate.

THE GATES, before any deploy

  preflight --code passes (first, on the laptop; on GitHub's machine in a job
  of its own beside the night, CHECKS_JOB, which the publish job needs);
  check_site passes;
  the census has not fallen past its threshold (below); the site changed;
  and the file count is under 95,000 of Cloudflare's 100,000 -- a ceiling
  --force cannot lift, because stopping short of the cap beats having the
  upload rejected halfway. GitHub's workflow passes no --force: the one run
  there that may pass the census is the New term run (--new-term, below), and
  it cannot pass the ceiling either.

    bills          2% fewer in the bill index (idx/<term>.json, as meta.json
                   names them); none where it is not there or will not read
    legislators    2% fewer in legislators.json
    bill_data      2% fewer per-bill JSON files
    bill_pages     5% fewer static pages
    feeds          5% fewer feed files -- without this, a failed build_feeds
                   unpublishes every feed and no other count moves
    terms          1% fewer bills in any term but the newest, by its own list
                   (site/idx/<term>.json), on every run, the New term run
                   included (5 October 2026, terms_fell)

WHAT IT WRITES FOR THE MORNING

  reports/gc-changes-<date>.md          what the General Court's files changed (gc_changes.py)
  reports/triage-production-<date>.md   what readers reported, screened (compile_reports.py)
  reports/FAILED-<date>.txt             written only when the reports step failed

The triage file is named for the database it was pulled from. The nightly pulls
production's; a file for the preview database is only ever made by hand, and is
never triaged. Until 13 September this docstring and reports/TRIAGE.md both
left the database out of the name -- a file nothing writes -- so the session
told to open it would have found nothing on every night, and could not have
told a failed pull from a quiet one.

Neither can change the night's exit status: a broken report step is logged and
the site is unaffected. But it is not allowed to be quiet either. The log gets
a line beginning REPORTS FAILED: with the reason, and reports/FAILED-<date>.txt
says so where the triage session looks. preflight's data check fails on that
line in the newest log that reached the reports step, on a newest log more
than 48 hours old once the logs show a schedule, and on seven nights meant to
fetch that installed nothing, whatever stopped them. It reads the lines this
file writes at the start of a line, so a change to their wording is a change
to preflight too.

ON GITHUB'S MACHINE: --runner (25 September 2026)

The same night, run by GitHub Actions on a fresh Windows machine
(.github/workflows/nightly.yml), because the person accepted
reports/cloud/CLOUD_MOVE.md. The workflow brings the kit and state/ down from
R2 before this runs and takes what changed back up afterwards; everything the
night itself does is here, and what differs on that machine is behind --runner:

  the refusal record  archive/refused.json as ever, but the machine is gone by
                      morning and a refusal has to outlive it: cloud.py brings
                      R2's state/refused.json down to it before the night, and
                      the workflow sends it back the moment one is on file
  the day's data      the website's fourteen files as ever, then the study
                      committees' meetings and details from the database (the
                      calendar shows them), each into a scratch folder first
                      and swapped in only if it arrived whole
  the code checks     preflight.py --code, not here: nightly.yml's job of
                      their own beside the night (CHECKS_JOB), so the fetch
                      and the build do not wait for them; --checks-result
                      reads their result at the end and --close folds it in,
                      and only a night whose checks passed is clean or goes
                      to production
  the build           build_all.py --local --no-captions: that machine holds
                      no caption files but the night's new few, so the step
                      that reads every one is skipped and says so; the
                      livestream step's --markers reads the new few into
                      candidate_segments.json and caption_spans.json, the
                      night's files in the kit since 10 October 2026, behind
                      the timestamp probe's guard (livestreams.py)
  the captions        what the livestream step captioned and read, and what
                      still waits and why, in the verdict ("captions") and on
                      the run's page; a recording waiting three days is a
                      warning, and keeps the schedule's approximate start.
                      YouTube refusing GitHub's machine is not a failure: the
                      night publishes. The laptop's evening run, which fills
                      the captions inbox, reports each run to the bucket, and
                      its refusal and hold are said beside GitHub's. Nor is
                      a missing or refused YouTube key since 19 November
                      2026: a warning, and the site keeps the recordings it
                      had (youtube_warned)
  the record moving  whether it has stopped under a night that publishes:
                      the docket standing still longer than its season ever
                      has, a database piece not taken, the laptop's share or
                      its caption runs behind, the inbox silent -- a warning
                      each, and a line of the verdict's standing warnings
                      (WHEN THE RECORD STOPS MOVING)
  who started it      the night's timer, GitHub's own schedule or a person,
                      in the verdict ("started_by") and on the run's page; a
                      night the schedule had to start late, because the timer
                      started none, warns (WHO STARTED THE NIGHT)
  renewal dates       a private list, state/expiries.json, brought down with
                      the state files: each token, certificate, domain or card
                      on it warns 30 days before its day and after, its words
                      kept to the verdict and the night's own log, both
                      private; the public page counts them (KNOWN EXPIRIES)
  the sources         one line each in the verdict ("sources"), the log and
                      the run's page: what it brought, when it last brought
                      something new, and what stood in; the study meetings,
                      the calendars and journals, the recordings and the
                      term's data warn past the record's longest stillness
                      for the season (ONE LINE PER SOURCE). The lines are
                      the state's declaration's, src/sources/nh.json: its
                      order, names and limits, and in the verdict its
                      pieces, owner and cadence, with tonight's outcome,
                      rows and whether each changed (THE DECLARATION'S).
                      And what the night does not ask -- the weekly's
                      pieces, the laptop's and a person's -- a line each
                      in the verdict ("sources_not_asked") and the log, the
                      page giving those with a limit: when each last
                      changed, and the weekly's since it was taken and the
                      laptop's share behind the docket, warning past their
                      limits (WHAT THE NIGHT DOES NOT ASK)
  the gates           against archive/census.json, the last good build's
                      counts, which cloud.py carries in R2's state/, because
                      site/ starts empty. No census is no baseline, and that
                      night cannot go to production
  production          never from the night itself. A build may go only if the
                      gates had a baseline and passed, the late-caption check
                      covered the recordings as it does on the laptop (with no
                      caption file and no summary of one it covers none, and
                      156 timestamps would go out an hour early), no tracked
                      code changed on the machine, and graniterecord.org is not
                      already serving it. Then a separate job behind the
                      "production" environment deploys it, once approved
  deploys             --deploy-to preview|production, workflow steps of their
                      own that alone hold the Pages token; wrangler pinned;
                      the live check retried before a deploy is called failed;
                      and once one lands, each Function asked once by GET, a
                      failure a warning that never fails the deploy (THE
                      FUNCTIONS AFTER A DEPLOY)
  reader reports      not pulled there. They stay on the laptop, where the
                      morning triage pulls them
  the log             the whole log to logs/nightly-<date>.log, which goes to
                      R2; GitHub's log, which is public, gets each step's name
                      and result, a failing step's last lines, and preflight's
                      line of its slowest checks (SLOWEST_LINE)
  the verdict         archive/last-night.json (R2's state/last-night.json):
                      what the night did and whether it was clean, finished
                      by --close with the workflow's own step results. A dry
                      run's is kept apart (below)

--runner --weekly is Sunday night's job (.github/workflows/weekly.yml): the
committee rosters, the members who have left and the study committees'
members and bills, one fetch at a time, each whole or not at all, with a
report of what changed in reports/gc-changes-weekly-<date>.md, beside the
night's own what-changed reports. Since 16 November 2026 the week also builds
the site again from the folder as the night left it, with no build cache and
the night's day stated, and compares it with the night's own build file for
file (--cold-aside, --cold-build; NIGHT_SITE says why): a difference is a
warning in the week's verdict, and holds no night.

A WEEKLY OFF MAIN IS A DRY RUN TOO (7 October 2026). The weekly has no Dry
run box, and a run of it by hand on dev sent every list it took back to the
kit and its verdict to state/last-weekly.json, and main's next night built
from them. Now a run of any branch but main (weekly.yml's DRY_RUN, which
reads the ref, or not_main here) proves the weekly's code -- it fetches and
checks as any week -- and keeps nothing it fetched: its verdict goes to
archive/last-dry-weekly.json (WEEKLY_DRY_VERDICT; R2's
state/last-dry-weekly.json, brought to archive/cloud/ by pull and said to be
a dry run's), never archive/last-weekly.json, which the morning reads as the
week's; cloud.py's dry night sends back none of its lists, its logs under
logs/<day>/dry-run/, and a refusal or a hold on the SQL host, which hold
every lane whichever branch met them. A New term week there is refused, and
says to run it from main.

A DRY RUN IS KEPT APART (7 October 2026)

Every run of the workflow wrote the bucket's state/last-night.json, a dry run
by hand as much as a scheduled night, and the publish job deployed only when
that file named its own run. So a dry run started on dev while the scheduled
night waited for approval made that night's deploy unapprovable ("A newer
night has run since"). And the next real night read what a dry run left as
its own: its census as the baseline, its verdict's records for the gate, and
every file of the kit the dry run's branch had rebuilt -- code not yet on
main, carried into main's next build. Dry runs on dev are routine, so none
of this may depend on remembering not to start one:

  its verdict         archive/last-dry-run.json (DRY_VERDICT; R2's
                      state/last-dry-run.json, which cloud.py pull brings to
                      archive/cloud/), never archive/last-night.json. Its
                      preview deploy and --close read and finish that file,
                      and the verdict and the run's page say so (DRY_APART)
  its preview         https://dry-run.graniterecord.pages.dev
                      (DRY_PREVIEW_BRANCH), never the night's preview, where
                      a night waiting for approval is looked at
  what it leaves      archive/last-night.json, archive/census.json, the
                      first-seen ledger (FIRST_SEEN), the data API's hashes
                      (API_HASHES) and the gate's records
                      in the verdict -- the warning kinds, the published
                      kinds, the release commit read off production --
                      exactly as the last real night left them. A dry run is
                      judged against them and writes none
  how it is known     --dry-run, or on GitHub's machine the workflow's
                      DRY_RUN (DRY_ENV), which every step of a run inherits:
                      a step that forgets the flag is a dry run's all the same
  every run off main  is one, whatever its boxes say (the person's decision
                      of 7 October 2026): DRY_RUN reads the ref, and so does
                      this, from GITHUB_REF (MAIN_REF, not_main), so that a
                      by-hand run on dev with Dry run unticked -- which wrote
                      the night's verdict, the census and the kit like a real
                      night -- keeps apart too, and its page says why. A
                      scheduled night is always main's. Main is
                      refs/heads/main exactly: no ref, or refs/heads/Main,
                      which GitHub's expressions take for main, is a dry run
                      here (MAIN IS MAIN_REF EXACTLY), and its step output
                      sends nothing to production
  what it sends back  only what it fetched: cloud.py's --dry-night, which the
                      same DRY_RUN implies, says what (its docstring)

THE PUBLISH JOB DEPLOYS A RUN'S OWN BUILD BY ITS OWN VERDICT (7 October 2026).
cloud.py site-up sends the night's verdict with its site, and site-down
brings it to RUN_VERDICT on the publish job's machine: --deploy-to production
reads that, and nothing else, for what it may deploy. The newest real
night's verdict, as state-down brings it, answers one question: has a NEWER
night built a site fit for production since (NEWEST_FIT, newer_fit)? If one
has, the older is not deployed over it. A dry run never writes that record,
and a newer night that did not build, or whose checks kept its build from
production, does not stand in the way -- nor one whose job failed, which no
publish job follows: a night that exits non-zero never writes the record,
and --close puts back the one it replaced when a later step of its job
failed (FIT_CARRIED; the review of 7 October 2026 found a night that built
a site fit for production and then failed its job -- the livestreams not
set up, a preview that did not land -- refusing the waiting night with
nothing to approve in its place).

THE ONE NIGHT A TERM TURNS OVER: --new-term (30 September 2026)

Each guard below is right to stop an ordinary night and wrong for the night
the General Court's files first show a new term, when they really do get
smaller. --new-term is "New term: accept the General Court's smaller files
once", a box on the nightly and the weekly run by hand, and only there: a
scheduled night never carries it. For that one run:

  the day's files     snapshot_gencourt.py --allow-shrink: tonight's files
                      are installed though they are much smaller, and the
                      log names each one. An empty file is still refused,
                      but for the two roll-call files when every other file
                      arrived whole and names the new term: none has voted
                      yet (snapshot_gencourt.MAY_BE_EMPTY, 5 October 2026)
  the study views     taken however much smaller, though never empty
  the feeds           build_all.py --allow-prune, for build_feeds.py. On
                      GitHub's machine site/ starts empty and nothing is
                      stale, so there the census is what sees feeds fall
  the build's cache   build_all.py --cold: no step reads .build_cache, so
                      nothing worked out under the old term is taken into
                      the new one (16 November 2026); what the build works
                      out is kept, and waits in the held kit with the rest
  the census gates   a fall of the feeds is reported and does not stop the
                      night (NEW_TERM_MAY_FALL, since 5 October 2026: until
                      then any fall). Any other gate's fall, the sitting
                      legislators' included, a finished term that lost bills
                      and the file ceiling still stop it
  the weekly          the committee rosters, the committee list and the
                      study committees' views taken however much smaller,
                      never empty; the members who have left are a merge and
                      can never be smaller, so that guard stays

It is never a dry run, and never a run that does not fetch: the switch is the
run that takes the smaller files and may publish them, and it waits for the
person's approval in the "production" environment (nightly.yml says why that
must outlast the approvals of ordinary nights). Ticked with Dry run, or
without the fetch, it does nothing and says which boxes to tick; on a branch
other than main, which makes any run a dry run, it does nothing and says to
run it from main (NEW_TERM_NOT_MAIN).

A NEW TERM IS SEEN BY ITS YEARS (5 October 2026). Size was the only sign of a
turn, and on a copy a docket holding 2025, 2026 and 2027 grew, nothing shrank,
and a scheduled night would have published the new term unasked. Now the
snapshot refuses files that name a newer term than the installed ones,
whatever their size (snapshot_gencourt.judge), and the page says so
(NEW_TERM_TURN); the New term run passes --allow-turn as well. The switch is
the first night the files show the new term, Organization Day's resolutions
included (the person's decision of 5 October). And before that run asks
anything, the term it would leave must be frozen as installed
(new_term_ready, freeze_term.ready), or it stops and says to freeze first:
after the turn that term is built every night from its frozen inputs and
from nothing else. A file that turns on a later night -- LSRs.txt in January,
the roll calls at the first vote -- goes in on an ordinary night when the
copy it replaces is the finished term's frozen one, byte for byte; the page
names it among the warnings.

WHAT IT ACCEPTED IS KEPT ONLY ONCE ITS BUILD IS PUBLISHED (1 October 2026).
The first version of this wrote tonight's counts to archive/census.json and
let the workflow send the smaller files back to the kit the same night,
before anyone had approved anything. So a New term run that was rejected, or
still waiting when the next scheduled night began, or kept from production by
another blocker, had already made the smaller files the installed copies and
the lower counts the baseline: the next scheduled night would have taken the
new term's files without complaint and published the switch unasked. Now the
night of a New term run keeps nothing for later nights:

  the census          not written. The verdict carries tonight's counts, and
                      --deploy-to production writes them to archive/census.json
                      when, and only when, that deploy has landed
  the kit             the workflow's kit-up is given --hold: every file the
                      night changed waits under nights/<run>/kit/ in the
                      bucket, and kit/ keeps the copies it had. The publish job
                      runs cloud.py kit-release after the deploy has landed
  production          the publish job runs even when graniterecord.org already
                      serves this very build, because publishing is what lets
                      what the run accepted be kept

Until then the next night takes down the kit and the census as they were: it
meets the smaller files, refuses them, and its page says "a new term?" and
which boxes to tick -- and, when a New term run built the switch and was never
published, that too. The weekly job publishes nothing, so there is nothing
for its New term run to wait for: what it takes reaches the site with the
next night's build.

A NIGHT THE EXPORT FAILS: THE DATABASE (1 October 2026)

On 27 and 28 September and on 1 October the General Court's export came back
empty on every try -- its own page said "Error Generating ... File : Execution
Timeout Expired" -- and nothing was built those days. The same record is in
the SQL host the General Court publishes credentials for, and the person
approved the night asking it, gently, as the fallback. On GitHub's night only:

  when                the export was asked once and came back empty with
                      nothing else wrong (2 October 2026, DB_AFTER_TRIES:
                      until then it was asked EMPTY_TRIES times first, half
                      an hour apart, and the database only after the last);
                      no refusal from the web server is on file; no hold on
                      the SQL host is on file (probe_db.py's
                      archive/sql-held.json); the installed files are there
                      to take the years and the row order from; and it is not
                      a New term run. Never when the export arrived whole:
                      one source for the night's seven files. At once, with
                      no wait, and once a night at most
  what                fetch_day_db.py asks six views and five lookups, one
                      connection each, a few seconds apart (about 170,000
                      rows); dayfiles_from_db.py rebuilds the seven files that
                      change and guards them against the installed ones; the
                      seven and tonight's Members.txt go in through
                      snapshot_gencourt.install(), shrink rule and all, or
                      none does. The six lookups stay as the last good export
                      left them
  then                the night goes on as any night: the study committees'
                      views, next session's requests, the what-changed report
                      (on the columns both sources carry), the build, and the
                      same check_site, census and other gates
  it says so          the verdict keeps "fetch" as the truth about the export
                      and gains "day_files", which names the database; a
                      warning leads the run's page; DB_NIGHTS_MOST such nights
                      in a row is an error there, and the build still goes out.
                      "files_from" is the one word for where the installed
                      files came from, and "tried" lists what was asked for
                      them, in order, with how each ended
  what it let by      under a ceiling a few rows may differ from the installed
                      ones and the night install: a warning says how many,
                      and the rows -- the General Court's words, a member's
                      name -- are in the verdict (day_files, told), the log
                      and the what-changed report, never on the page. They
                      are not what "looked wrong" means below: only a check
                      that stops is
  a night it stops    one of the checks fired and nothing was installed: the
                      page says how many did, where they are named, that the
                      export was not asked again that night, that the site is
                      as it was, and what the next night will do, since the
                      installed files have not moved: the same check stops
                      the fallback again -- unless what stopped it is a
                      ceiling on a night's work, which is wider the older
                      those files are, and may let the same views by a night
                      later (stopped_next); that night's page says it did.
                      DB_STOPPED_MOST such nights since the files last moved,
                      counted by night and not by run, is an error
  how old             the checks' ceilings are a night's, and the installed
                      files may be older (nights_since): the checks are told
  a copy              nh-archive/from-db/<day>/, with a source.json that names
                      the files it replaced by their sha256, which is what the
                      what-changed report compares it with. The archive's
                      index stays the history of the website's files
  if it cannot be     a hold on file, a connection or a query that fails, a
  used                view cut short or not readable as the view it is, the
                      night's own step failing, no installed files: nothing
                      is installed from it, and none of these says anything
                      of the record itself. The
                      export is asked ONCE more, EMPTY_WAIT minutes later
                      (TRIES_AFTER_DB, which says why it is no longer five
                      times more), and a try that arrives whole is installed.
                      The database is not asked again that night, for the
                      study committees' views either (STUDY_NOT_AGAIN)
  if what it gave     a guard that stops, or rebuilt files much smaller than
  looked wrong        the copies installed (DB_LOOKED_WRONG): nothing is
                      installed and the export is not asked again that night
                      either. It is written from the same record, and a later
                      try would go in on the export's own, coarser, checks
  a New term run      never asks the database, and still asks the export up
                      to EMPTY_TRIES times, EMPTY_WAIT minutes apart: a person
                      started it, and a new term's files come from nowhere else

When nothing is installed the night is not clean. Its page says in this file's
own sentences what the export said and, when every try came back empty, what
the database did after which try and whether the export was asked again -- and,
of a night the checks stopped, how many did and where they are named; and it
lists what was asked for the day's files, in order, whichever way the last try
ended.

THAT HOST'S HOLD, ON A NIGHT THE EXPORT IS WHOLE. A connection to the SQL host
that fails is held (probe_db.py), and while the hold stands the night does not
ask it for the study committees' meetings either. That is a warning on the
night's page, the installed meetings stay, and the day's files are built and
published: another server's bad week does not hold the day's bills back. The
night the views' own connection is tried and fails is not clean, as it never
was. A connection that failed earlier the same night, when the database was
turned to for the day's files, has left its hold by then: the views are not
asked for, and that is the warning of a night whose export then arrived.

THE CALENDARS AND JOURNALS THE GENERAL COURT LISTS (1 October 2026)

The Calendar page links every House and Senate calendar and journal at the
General Court's own viewer address, from archive/queue.csv -- a list the
laptop last read on 13 September, so by 1 October it was three House calendars
behind and nothing refreshed it. The person approved the night reading it. On
GitHub's night only, with the day's files, under the same lock:

  what                fetch_calendar_archive.py --listing asks each chamber's
                      index page for its calendars and its journals of the
                      newest year: four requests, ten seconds apart and as
                      long before the first, and eight while two years' lists
                      can both still grow (its docstring says when). No
                      document is downloaded by the listing itself: the next
                      step does that (below)
  after the bill      it asks the address the bill requests were asked of a
  requests            moment before. If that fetch did not complete -- a
                      dropped connection ends it on 1 with no refusal on
                      record -- the list is not asked for that night
                      (EXITS): the lane's rule, that a step which fails
                      stops the chain, kept between these two
  whole or not        its answer goes to the scratch folder, and replaces the
                      installed list only if every list was read, none came
                      back empty or sharply shorter than the page listed when
                      it was last installed, nothing on file is missing or
                      moved, and each new address is the General Court's own
                      (its judge()). With it goes
                      archive/documents_listed.json: what each page listed,
                      in its words, and when
  short, night        a list that is only short is not taken that night. One
  after night         that comes back short the same way LIST_SAME_NIGHTS
                      nights running is the page's own, not a page half
                      served, and is taken then: the count rides in the
                      verdict (documents_short), so nobody has to edit the
                      night's file to let a real change through
  one writer          archive/queue.csv is the night's file in the kit from
                      this day. What the laptop's drain fetches reaches this
                      list through its own file (archive/queue_fetched.csv)
  a failure           is a warning on the night's page and never a failed
                      night: the list installed stays, and a picker a few
                      days behind is no reason to hold back the day's docket.
                      A refusal met while asking is recorded as every
                      refusal is, and the next night does not ask at all

AND THE DOCUMENTS THEMSELVES (16 November 2026; the owner: "Have the night
fetch the journals and calendars"). Until then the list was the night's and
the documents the laptop's drain's, so in session the House committees'
reports, the meetings and their rooms, the amendments and the session days'
speakers -- all read off the documents -- stood still between a person's
runs. take_document_files, after the listing and under the same lock:

  what                the documents the list names that this disk does not
                      hold, PDF or the text beside it, DOCS_MOST a night at
                      most, DOCS_DRY_MOST on a dry run; with the laptop's own
                      drain (fetch_calendar_archive.py --night), 15 seconds
                      apart with jitter and as long before the first
  only after the      the list's own fetch asks the same address a moment
  list                before: where it did not complete, or was not asked
                      for, nothing more is asked that night (EXITS)
  read                the text of each by the laptop's own program,
                      pdftotext -layout (extract_calendar_text.py
                      --layout-only, which finds Git for Windows' copy);
                      with no pdftotext on the machine nothing is asked
  and read again      the House committees' reports of each year a House
                      calendar arrived for, the amendments when one did, the
                      meetings when any calendar did: offline, from the text,
                      each whole or not at all (take_json)
  the kit             the text and the three files the night's since this
                      day, so kit-up takes them back; a dry run's go nowhere
  said                how many arrived and how many still wait, on the run's
                      page (document_files); a refusal is recorded as every
                      refusal is, and like any failure here it is a warning
                      and never a failed night

AND THE BILL REQUESTS' TEXTS (17 November 2026; the owner: the text "shows as
a PDF on the lsr search page along with the co-sponsors"). The list's fetch
reads each request's link to its text where the list gives one
(fetch_lsrs.py, THE TEXT, ONCE IT IS PUBLIC); take_lsr_texts, after the
calendars and journals and under the same lock, fetches the texts this disk
does not hold the same way, LSR_TEXTS_MOST a night, and reads each with
pdftotext -layout. Only after every request of the address tonight
completed; said on the run's page (lsr_texts), a failure a warning.

THE GATE, IN SHADOW (6 October 2026)

Every night that passes its checks waits for approval in GitHub's "production"
environment, and the record lags by however long that takes. The design the
person approved on 6 October 2026 lets an ordinary data night publish itself
and keeps their look for a night that is a New term run, the first night after
a release (its commit is not the one production's build.json names, or either
is not known), a night that changed far more than a data night does (a
finished term's bill list rewritten, or more than REVIEW_ROWS_MOST of the
current term's rows), or one with a kind of warning neither the build
production serves nor a night published in the last fourteen days carried.
The day's files coming from the General Court's database, and every other
note of that fallback, never hold a night, nor does an error on the run's
page: both stay on the page and in the verdict, for the morning triage (the
person's decision of 6 October 2026). Every night that builds says so in its
verdict ("review"), its output ("review") and one line on its run's page. The
workflow's REVIEW_GATE says whether the publish job is routed by it; until the
person switches it on, after
five scheduled nights where its answer matches theirs, it is "shadow", the
page says what the gate WOULD have done, and nothing about what is published,
when, or behind which environment changes. THE GATE, below, has the detail.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import functools
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from datetime import date, datetime

import child
import refusal
import site_read as SR
from check_live import NOT_CHECKED as LIVE_NOT_CHECKED

LOG = []

# The Pages project's production branch -- what --branch tells Cloudflare a
# deploy is. The same value as publish.bat's PRODUCTION_BRANCH, and preflight
# holds the two together.
PRODUCTION_BRANCH = "master"

# The branch this FOLDER must be on for a deploy to happen, which since
# 17 September is a different name. The repository was renamed master -> main
# for the open-source release; the Pages project was not, and its production
# branch still answers to master.
#
# These were one constant, and the rename therefore stopped the nightly
# deploying at all: it compared the folder's branch, now main, against the
# Cloudflare name, still master, and would have said NOT DEPLOYED every night
# it ran with --deploy. Renaming the Cloudflare value instead would have been
# worse -- deploys would have gone to a PREVIEW while wrangler reported
# success, which is what happened on 6 September in mirror image.
REPO_BRANCH = "main"

# What a fall in each of these means: something upstream failed, not that the
# legislature deleted its own record.
GATES = [("bills", 0.02), ("legislators", 0.02), ("bill_data", 0.02),
         ("bill_pages", 0.05), ("feeds", 0.05)]
FILE_CEILING = 95_000
BUILD_LOCK = Path(".build.lock")
BUILD_LIVE = 180          # build_all touches its lock every 30 s

# What compile_reports.py writes for the production database, and what the
# nightly writes in the same folder when that step fails. preflight holds the
# first to the writer, and both to reports/TRIAGE.md, which tells the triage
# session to open them.
REPORTS = Path("reports")
TRIAGE_NAME = "triage-production-{day}.md"
FAILED_NAME = "FAILED-{day}.txt"

# ---- GitHub's machine --------------------------------------------------------

# The branch a runner's preview goes to. Anything that is not PRODUCTION_BRANCH
# is a preview to Cloudflare, and this one answers at
# https://nightly.graniterecord.pages.dev.
PREVIEW_BRANCH = "nightly"
# A DRY RUN'S PREVIEW IS ITS OWN (7 October 2026). PREVIEW_BRANCH is where a
# night waiting for approval is looked at before anyone approves it, and a dry
# run deployed its build there too: a run of dev -- every one a dry run, and
# one may be started while a night waits -- put dev's site where the person
# was about to approve main's, which production would then deploy unseen. A
# dry run's preview goes here instead, https://dry-run.graniterecord.pages.dev,
# and the night job's environment names the address its run deployed to.
DRY_PREVIEW_BRANCH = "dry-run"

# npx takes whatever wrangler is newest unless told. CLOUD_MOVE.md recorded
# 4.140.0 in the laptop's npx cache on 25 September, which is the version the
# laptop's own deploys have been made with.
WRANGLER = "wrangler@4.140.0"

# What travels between nights: cloud.py carries each of these to R2's state/
# prefix and back (cloud_kit.json's "state" list). The refusal record travels
# the same way, and is refusal.MARK itself.
CENSUS = Path("archive/census.json")          # the last good build's counts and fingerprint
# THE FIRST-SEEN LEDGER of the changes files the email sender reads
# (src/pages/follow_changes.py, 7 October 2026): what has been told as new, and
# when. build_feeds reads FIRST_SEEN and leaves its own at FIRST_SEEN_NEXT, and
# it is kept exactly where the census is written -- a real night's build that
# the gates accept, or a New term run's once its deploy has landed -- so a
# night that is stopped, a dry run, or a switch the person rejects leaves the
# last good night's ledger as it was. cloud_kit.json's state list carries it;
# a dry night never sends it (cloud.DRY_NEVER), and site-up carries a New term
# run's to the publish job (cloud.FIRST_SEEN_NEXT, which preflight holds to this).
FIRST_SEEN = Path("archive/first-seen.json")
FIRST_SEEN_NEXT = Path("archive/first-seen.next.json")
# THE DATA API'S HASHES (src/pages/api_records.py, 16 November 2026): what the
# change feed under /api/changes/ compares each night with. build_exports reads
# API_HASHES and leaves its own at API_HASHES_NEXT, and the night keeps it
# exactly as it keeps the first-seen ledger, where it writes the census; a dry
# night never sends it (cloud.DRY_NEVER), and site-up carries a New term run's
# to the publish job (cloud.API_HASHES_NEXT, which preflight holds to this).
API_HASHES = Path("archive/api-hashes.json")
API_HASHES_NEXT = Path("archive/api-hashes.next.json")
CHANGES_CURRENT = "changes/current.json"       # under the site: what tonight's build said
# A finished term's rows that tonight's files still carried, counted and left
# out by build_data, with the bills they name (build_data.LEFT_OUT, under its
# --out; preflight holds the two names together). A night with none has none.
LEFT_OUT = Path("data/left_out.json")
VERDICT = Path("archive/last-night.json")     # what the last real night did, and whether it was clean
WEEKLY_VERDICT = Path("archive/last-weekly.json")
# A DRY RUN IS KEPT APART (7 October 2026; the docstring says why). Its verdict
# is this file and never VERDICT; cloud_kit.json's state list carries it as
# state/last-dry-run.json, and cloud.py pull brings it to archive/cloud/.
DRY_VERDICT = Path("archive/last-dry-run.json")
# ... and a dry weekly's -- every run of the weekly off main -- is this, and
# never WEEKLY_VERDICT, which the morning reads as the week's (7 October 2026;
# cloud_kit.json carries it as state/last-dry-weekly.json, and pull brings it
# to archive/cloud/ and says it is a dry run's).
WEEKLY_DRY_VERDICT = Path("archive/last-dry-weekly.json")
# The publish job's: the verdict of the run whose site it deploys, which
# cloud.py site-down brings down with that site (cloud.SITE_VERDICT, which
# preflight holds to this). --deploy-to production reads nothing else for it.
RUN_VERDICT = Path("archive/run-verdict.json")
# A DEPLOY NOT MADE ON PURPOSE (15 October 2026). The publish job's last step
# tells Healthchecks' publish check that the publish failed whenever the job
# failed, so the person hears in minutes rather than when the check's period
# runs out. One refusal is no failure: an older night approved after a newer
# one has built a site fit for production. With the gate on that is any held
# night approved late. --deploy-to production writes its sentence here then,
# and the workflow's step stays quiet where this file is.
PUBLISH_QUIET = Path("logs/publish-quiet.txt")
# The workflow's word that a run is a dry run (its top-level env, which every
# step inherits). cloud.DRY_ENV is the same name; preflight holds the two and
# the workflow's line together.
DRY_ENV = "DRY_RUN"
# EVERY RUN OFF MAIN IS A DRY RUN (7 October 2026, the person's decision).
# GitHub names the branch a run is of in GITHUB_REF, and a run of any branch
# but REPO_BRANCH is a dry run's whatever its boxes say (not_main,
# dry_by_workflow): a run by hand on dev with Dry run unticked wrote the
# night's verdict, the census and the kit like a real night, so dev's code
# reached main's next night through the bucket, and it could make a night
# waiting for approval unapprovable. The workflow's DRY_RUN says the same;
# this reads the ref again, so that an edit to that line cannot reopen it.
# cloud.REF_ENV and cloud.MAIN_REF are the same; preflight sets REF_ENV to
# MAIN_REF for its own checks, and takes DRY_ENV out.
#
# MAIN IS MAIN_REF EXACTLY (the review of 7 October 2026). A ref that is
# missing or empty on GitHub's machine is not main's: the workflow's own test
# (github.ref != 'refs/heads/main') reads an empty ref as a dry run's, and
# this read it as main's -- the two disagreed, and the disagreement was open.
# Nor is refs/heads/Main: GitHub compares strings in a workflow's expressions
# without regard to case, so its DRY_RUN, its Healthchecks steps and its
# publish job all take a branch named Main for main, and only this, which
# compares exactly, sees otherwise. So a dry run's step output says its
# build is not for production (gh_output, in the verdict below), which
# keeps the pack step and the publish job from running for one, and the
# workflow's Healthchecks steps compare the ref exactly themselves.
REF_ENV = "GITHUB_REF"
MAIN_REF = f"refs/heads/{REPO_BRANCH}"
# What not_main() says of a run on GitHub's machine whose ref is missing or empty.
NO_REF = "(no ref)"
# In a real night's verdict, carried from night to night: the newest real
# night whose build its checks found fit for production -- {"run_id", "day",
# "started", "fingerprint"} -- whether or not production already served it.
# What newer_fit() reads to keep an older night from being deployed over it.
NEWEST_FIT = "newest_fit"
# ... and, in the verdict of a night that made itself that record, the one it
# replaced (a dict, or None where there was none), which --close puts back
# when a step of the night's job failed: a failed job has no publish job, so
# it is no newer night production can get.
FIT_CARRIED = "newest_fit_carried"
# What a dry run's verdict and its run's page say of it, in these words.
DRY_APART = ("This dry run's verdict is kept apart, in archive/last-dry-run.json: the last "
             "real night's verdict, the census and the gate's records are as that night left "
             "them, and a night waiting for approval can still be approved. It sends back only "
             "what it fetched, and its logs.")
# ... and a dry weekly's, which keeps nothing it fetched at all: a dev weekly
# is for proving the weekly's code.
WEEKLY_DRY_APART = ("This dry run's verdict is kept apart, in archive/last-dry-weekly.json: the "
                    "week's verdict is as the last real weekly left it, and none of the lists it "
                    "took goes back to the kit for the next night to build from. It proves the "
                    "weekly's code and keeps nothing it fetched; its logs go back, and a refusal "
                    "or a hold on the SQL host, which hold every lane whichever run met them.")

# Scratch space for a fetch that must arrive whole before it replaces anything.
# Inside the working folder, so a swap is a rename on the same disk.
SCRATCH = Path(".night")

# The study committees' views, from the General Court's database. The calendar
# shows the meetings, so those two come every night; the members and the bills
# that made each committee come on Sunday. fetch_archive_db.GITHUB_VIEWS names
# the same four, and preflight holds the lists together.
STUDY_NIGHTLY = ("StatStudMeetings", "StatStudDetails")

# NEXT SESSION'S BILL REQUESTS (30 September 2026). fetch_lsrs.py merges each
# download into lsrs.json and marks a request that has gone as withdrawn, so a
# truncated download would withdraw real requests. The night keeps yesterday's
# file and puts it back when the fetch fails, writes nothing, or would newly
# withdraw more than LSR_GONE_MOST of the standing requests (and more than
# LSR_GONE_FLOOR). It warns rather than blocks: a list beside the record going
# stale for a night is no reason to hold back the day's docket, and a site
# left alone for a month must not stop because one page changed.
#
# EXCEPT THE REQUESTS OF MEMBERS NOT RETURNING (the nights of 19 and 20
# November 2026, which refused the list for the 76, then 78, requests the
# General Court took off it after the election, and with them the 200 filed
# since). Before the count, the requests gone that build_lsrs would drop as a
# member's not returning (build_lsrs.unreturned_of, its own decision) are set
# aside and said, and the guard counts the rest. They are still marked
# withdrawn, as every request gone is. Who is not returning is read from
# site/ where this machine has the site's roster, and on GitHub's machine,
# whose site/ starts empty, from the site production serves (LSR_ROSTER):
# last night's roster and members-elect, which the requests kept were built
# beside.
#
# AND THE REQUESTS THE CSV DOES NOT HOLD (the night of 23 November 2026: the
# CSV held 908, the page of every request listed 1,264). fetch_lsrs takes
# from the page each request the CSV lacks. Those are growth, which the guard
# does not count; and on a night the page cannot be used, the ones taken from
# it before are kept as they stood rather than withdrawn, so a page misread
# does not trip it. The line says the three counts (lsrs_listed).
LSRS = Path("lsrs.json")
LSR_GONE_MOST = 0.10
LSR_GONE_FLOOR = 5
LSR_ROSTER = ("meta.json", "legislators.json", "former.json")
LSR_ROSTER_MAY = ("members_elect.json", "elect_pages.json", "districts.json")

# THE CALENDARS AND JOURNALS THE GENERAL COURT LISTS (1 October 2026): the
# list the Calendar page's picker is built from, and what its pages listed
# when they were last read. fetch_calendar_archive.QUEUE and its
# listed_file(), which preflight holds these to. take_documents() says how
# the night takes them; like the bill requests, a night that cannot is a
# warning and never a stop.
DOCS = Path("archive/queue.csv")
DOCS_LISTED = Path("archive/documents_listed.json")
# A list that comes back sharply shorter is refused as a page half served. A
# page half served is one night's accident; the same documents missing on
# this many nights running is what the General Court's page now lists, and
# the night takes it. Without this a real change -- two files renamed in one
# day is enough, of sixteen -- refused all four lists every night after.
LIST_SAME_NIGHTS = 3
# How the night's own requests of the General Court's site ended, by script:
# take_lsrs writes its fetch's exit status, and take_documents, which asks
# the same address next, reads it; take_documents writes the listing's, and
# take_document_files, which asks it next, reads that. Emptied before they run.
EXITS = {}

# THE CALENDARS AND JOURNALS THEMSELVES (16 November 2026; the owner: "Have
# the night fetch the journals and calendars"). take_document_files fetches
# what the night's list names and this disk does not hold, after the listing
# and under the same lock, with the laptop's drain (fetch_calendar_archive.py
# --night): 15 seconds apart with jitter, a pause before the first, and at
# most DOCS_MOST a night -- in session the House and Senate post a handful a
# week, and the backlog on 16 November was 20. A dry run asks for at most
# DOCS_DRY_MOST: nothing it fetches goes back to the kit (cloud.py's dry
# night), so the next real night asks for the same documents again, and a
# few are enough to prove the way. Then the text of each, read by the
# laptop's own pdftotext -layout (extract_calendar_text.py --layout-only),
# and the three readers of that text that ask nobody, each run again only
# where what it reads changed tonight, each whole or not at all (take_json):
#
#   committee_reports.json  fetch_committee_reports.py --offline --text, for
#                           each year a House calendar of arrived tonight
#   amendments.json         extract_amendments.py --text, when one did
#   meetings.json           calendar_meetings.py, when any calendar did
#
# The text and the three files are the night's in the kit since that day, so
# the night's kit-up sends them back, and archive/queue.csv, the night's
# already, says which documents are held. A failure is a warning on the
# night's page and never a failed night, as the list's is.
DOCS_MOST = 25
DOCS_DRY_MOST = 3
KIND_DOC_FILES = "the calendars and journals themselves: "

# NEXT SESSION'S BILL REQUESTS' TEXTS (the owner, 17 November 2026: "Once the
# co-sponsors and sponsor have signed off, the bill text shows as a PDF on the
# lsr search page"). take_lsr_texts, after the calendars and journals and
# under the same lock: the texts the request list links that this disk does
# not hold, with fetch_lsrs.py --texts --night (its docstring, THE TEXT, ONCE
# IT IS PUBLIC), at most LSR_TEXTS_MOST a night and LSR_TEXTS_DRY_MOST on a
# dry run; then their text, read by fetch_lsrs.py --read-texts, which asks
# nobody. Only where every request the night made of the address tonight
# completed (EXITS), and where this machine has pdftotext. The text and the
# record (archive/lsr_text/*.txt, archive/lsr_texts.json) are the night's in
# the kit; a failure is a warning, never a failed night.
# SIXTY (the owner, 23 December 2026; ten until then): 122 were public the day
# the night could first read one, and more come every day to the session's
# opening. At fifteen seconds apart they are about a quarter of an hour.
LSR_TEXTS_MOST = 60
# AND ONE NIGHT TAKES THEM ALL (the owner, 23 December 2026, asked whether
# "tonight's update" should ask for all of them, about 178, instead: "All
# tonight"): the night of that day alone, at the same fifteen seconds apart,
# about three quarters of an hour. Every other night takes LSR_TEXTS_MOST.
LSR_TEXTS_ONCE = {"2026-12-24": 300}
LSR_TEXTS_DRY_MOST = 2
KIND_LSR_TEXTS = "next session's bill requests' texts: "

# RECORDINGS WAITING FOR THEIR START TIMES (30 September 2026; the night's own
# since 10 October 2026). The night's livestream step captions the new
# recordings and its --markers step reads them into the start times; the
# laptop's evening job, which did that from 30 September, is switched off. A
# finished recording with no reading CAPTION_WAIT_DAYS after it ended is a
# warning, which says why it waits -- YouTube refusing GitHub's machine, most
# likely -- and that it keeps the schedule's approximate start. Past
# CAPTION_WAIT_MOST days it is no longer counted, so no recording can hold a
# warning up for ever, and one with no captions published at all is not
# waiting for anything. Every night's verdict also says, in "captions", what
# the step captioned and read that night and how many wait (captions_record).
LIVE_STATE = Path("archive/livestreams.json")
CAPTION_WAIT_DAYS = 3
CAPTION_WAIT_MOST = 30
# The kinds of the two caption warnings (WARNING KINDS). The first is the
# kind the warning has carried since 30 September, kept although its words
# changed, so that the gate does not hold a night for news that is not news;
# the second is new, and a night that carries it is held for a person.
KIND_CAPTIONS_WAIT = "recordings with no start time from their captions yet"
KIND_CAPTIONS_PUT_BACK = "the start times read tonight put back by the timestamp guard"
# What a captions state answers that does not say "captions waiting".
CAPTIONS_WAITING = ("waiting", "deferred", "failed", "for-laptop", "none-yet")
STUDY_WEEKLY = ("StatStudMembers", "vStatStudTemp")
# THE STATUTES, WEEKLY (the person, 11 October 2026: the statutes list "needs
# to be confirmed and updated regularly automatically without requiring
# maintenance from me"). One view, NH_RSA: every section's text and source
# note, about 30,000 rows and 108 MB, 17 seconds to dump on 8 September. The
# SQL host the General Court publishes credentials for, not the web server;
# once a week, in the weekly's own sequence, after the study views. The law
# changes on fixed effective dates, so a week behind is never the news. Its
# own shrink, whatever the New term box says: a statute table does not lose a
# twentieth of its sections in a week, and one that seems to has come back
# short.
STATUTE_VIEWS = ("NH_RSA",)
STATUTE_SHRINK = 0.05
# ... AND ON THE NIGHTS A NEW LAW TAKES EFFECT (the person, 22 October 2026:
# the Laws page nightly, if it costs a couple of minutes at most). A whole
# download is 108 seconds and 112 MB sent on (the weekly of 19 October), and
# the table carries no date a part of it could be asked by. Most laws take
# effect on January 1 or July 1, so the night takes the table on the first
# three nights of each, and the weekly keeps it current between.
STATUTE_NIGHTS = ((1, 1), (1, 2), (1, 3), (7, 1), (7, 2), (7, 3))


def statute_night(day):
    """Whether tonight takes the statutes as well (STATUTE_NIGHTS)."""
    return (day.month, day.day) in STATUTE_NIGHTS

# A result this much smaller than the copy it would replace is not swapped in:
# snapshot_gencourt's rule for the day's files, used for every other fetch.
SWAP_SHRINK = 0.30
# The New term run's: any fall at all, for that one run. An empty result is
# still refused -- take_json and take_views refuse one whatever this says.
NEW_TERM_SHRINK = 1.0
# What snapshot_gencourt's --into did, in the day's snapshot folder: its
# INSTALL_RECORD, which preflight holds to this.
INSTALL_RECORD = "install.json"
# ... and its MIN_BYTES, likewise held: a file shorter than this is an empty
# one (fetch_status, not_empty_file).
EMPTY_BYTES = 40

# The late-caption check has to cover the recordings as it does on the laptop,
# where on 25 September it compared 2,850 of the 2,851 recordings with
# published times. On GitHub's machine it can compare only what has a caption
# file there or the laptop's summary of one, and the livestream step's few new
# caption files are no cover for the rest. More left unchecked than this, or
# than 1% of them, and the build does not go to production.
LATE_CAPTION_UNCHECKED = 10

# The live check is retried before a deploy is called failed: on 24 September
# the laptop's publish said THE DEPLOY DID NOT LAND for a deploy that had,
# because it looked eight seconds after the upload.
LIVE_WAITS = (10, 30, 60, 120)
# What a deploy is called when the live check could not read a file to its end
# (check_live's NOT_CHECKED). Not "not serving what was built": nothing said it
# was not, and nothing said it was.
LIVE_UNREAD = ("DEPLOYED, BUT NOT CHECKED: the live check could not read a file "
               "to its end (it names the file above), so whether the site is "
               "serving what was built is not known.")

# THE COMMIT A BUILD WAS MADE FROM, PUBLISHED WITH IT (6 October 2026). The gate
# below holds the first night after a release for a person's look, and to know
# that night it has to know the code of the build production serves, which the
# site did not carry. So the night writes its own commit into site/build.json --
# a file build_all already writes, which the fingerprint does not hash -- and
# reads production's copy back where it reads production for live_fingerprint.
# Read from production rather than recorded at deploy, because production is
# what it is about: a deploy rolled back in Cloudflare, or one made from the
# laptop (whose build.json names no commit), is seen as it is. A build.json
# that cannot be read, or names no commit, is a commit not known, and the
# gate's answer to that is to wait.
BUILD_RECORD = "build.json"
BUILD_RECORD_MOST = 1 << 20     # build.json is a few KB; more is not one
COMMIT = re.compile(r"[0-9a-f]{40}")
# What live_fingerprint read of production beside the fingerprint, for the
# gate: "commit", what production's build.json names (None where it could not
# be read or names none). Emptied at the start of every read, and by judge
# before it reads, so a night never judges by an earlier night's answer.
SERVED = {}

# THE GATE (6 October 2026). Every night that passes its checks waits today for
# a person's approval in the "production" environment, and the live record
# lags by however long that takes. The design approved on 6 October 2026 lets an
# ordinary data night publish itself and keeps the look for a night that is
# one of these:
#
#   a New term run       always: the person's rule of 30 September 2026
#   a release            tonight's code is not the code of the build production
#                        serves (BUILD_RECORD): the first night after a merge to
#                        main, which is the person's one look at it. Where
#                        production's commit cannot be read, the answer is wait
#   far more changed     than a data night changes (REVIEW_ROWS_MOST)
#   a new warning        of a kind the build production serves did not carry,
#                        nor a night published in the last KINDS_RECENT_DAYS;
#                        never one of the database fallback's (KINDS_FALLBACK)
#
# An error on the run's page (Night.alarms) is none of them: it goes to the
# verdict and the page, for the morning triage, and holds nothing.
#
# Every night that builds says in its verdict, as "review": {"needed", "why"},
# whether the gate holds it and why; the night's step says it to the workflow
# as the output "review", and the run's page says it in one line. Nothing here
# decides what is published, or when: the workflow does, by its publish job's
# environment, and it tells the night which way it does in GATE_ENV --
#
#   "shadow"  every night waits for approval in "production" as before, and
#             the page says what the gate WOULD have done (REVIEW_LINES). So
#             from 6 October 2026, until the person has seen five scheduled
#             nights where its answer matches theirs
#   "on"      the publish job goes through "production", with no reviewer, for
#             a night the gate clears, and through "production-review", which
#             has one, for a night it holds and for every New term run; the
#             page says which (REVIEW_LINES_ON). preflight holds the
#             workflow's word to its environment line
#
# Anything else, or nothing (the laptop, a check), is read as shadow.
GATE_ENV, GATE_SHADOW, GATE_ON = "REVIEW_GATE", "shadow", "on"
REVIEW_LINES = ("Would have published without approval.",
                "Would have waited for approval: {why}.")
REVIEW_LINES_ON = ("Goes to production without approval.", "Waits for approval: {why}.")
# ... for a dry run, whichever way, and for a build that could not go at all.
REVIEW_DRY = ("A dry run, so nothing was published; had it not been one, it would have "
              "published without approval.",
              "A dry run, so nothing was published; had it not been one, it would have waited "
              "for approval: {why}.")
REVIEW_NOT_FOR = "Not for production tonight, so there was nothing to approve."
# The gate's second reason: a release. A release is a merge to main, the
# person's own act, and the first night after it is their one look at it; a
# night whose code is production's is a data night. Commit for commit: a merge
# of nothing but documents waits too, which is the safe side. Where either
# commit is not known, the night waits.
REVIEW_RELEASE = ("tonight's code (commit {tonight}) is not the code of the build production "
                  "serves (commit {served}): the first night after a release")
REVIEW_LIVE_UNKNOWN = ("the commit of the build production serves could not be read, so whether "
                       "tonight's code is a release's is not known")
REVIEW_SHA_UNKNOWN = ("tonight's own commit is not known, so whether its code is a release's is "
                      "not known")
# The third: a night that changed far more than a data night does. Measured on
# the bill lists, site/idx/<term>.json, against production's copies, which
# live_fingerprint reads already -- and not on pages: the date of the build is
# printed on every page, so every page changes every night (38,013 of the
# 54,975 files between the builds of 25 and 26 September 2026). Two measures,
# both only on a night whose code is not known to be a release's, which
# rewrites what it likes and waits anyway -- or on a release a dry run has
# proven (proven_by_dry_run), which no longer waits, and is measured:
#
#   a finished term   its list differing from production's at all. A data night
#                     does not rewrite a finished term: of the nights whose
#                     every built file is on record, the three whose code was
#                     the night before's (29 and 30 September, 4 October 2026)
#                     rewrote none, and the four whose code had moved rewrote
#                     none, eight, all eighteen and all eighteen
#   the current term  more than REVIEW_ROWS_MOST of its bills' rows changed,
#                     added or gone, by bill
#
# REVIEW_ROWS_MOST, FROM THE TERM'S OWN DOCKET. The nights' what-changed
# reports, 13 September to 6 October 2026, moved 35 bills at most, but they
# are all of the interim, and three times that, 105, would have held 59 of the
# 355 days of 2025-2026 that the docket gained lines on -- most session days. The
# docket itself (Docket.txt, each line by when it was entered) holds the
# session: 346 bills on its busiest day (5 February 2026), and 579 over its
# busiest three days running (21 to 23 January 2025), which is what a night
# after two failed ones would carry. A bill's row moves with its docket, so
# 600 holds no night that term had, and holds one that rewrote more than about
# a quarter of the term's 2,243 bills.
REVIEW_ROWS_MOST = 600
REVIEW_UNREAD = ("production's bill list of {terms} could not be read, so how much tonight "
                 "changed is not known")
REVIEW_FINISHED = ("the bill list of {terms} differs from production's, and a data night does "
                   "not rewrite a finished term")
REVIEW_ROWS = ("{n:,} of the {of:,} bills of {term} changed against production's, more than "
               "the {most:,} a data night changes")
REVIEW_FAILED = "the gate could not work out {what} ({kind}), so it would wait"
# WARNING KINDS, the fourth reason: a warning of a kind the build production
# serves did not carry -- "new since the last published night", in the design's
# words. A warning a published night carried already -- the recordings the
# laptop has yet to read, night after night -- is not news; a check that warns
# for the first time since is. Kinds, not numbers: 27 recordings waiting after
# 26 is the same kind. Every verdict keeps its own kinds ("warning_kinds").
#
# NOT THE NIGHT BEFORE'S. Compared with the night before's verdict, a night
# held for a new warning and never published was followed by a night that
# cleared the same warning, though no build carrying it had been approved;
# and a dry run by hand, which publishes nothing, made a warning old for the
# scheduled night after it. So the verdict carries two records, each
# {"fingerprint", "kinds"}: "sendable_kinds", the newest build a night sent for
# production (fit for it, not a dry run), which production may serve by the
# next night if it was approved; and "served_kinds", what production served
# when the night read it. Production's own fingerprint, read for the gate
# already, says which it serves now (served_kinds()); one it serves that
# neither names -- a rollback, a publish from the laptop -- has kinds not
# known, and so has a verdict from before this (none named). Not known, every
# warning tonight is news, unless a recent published night carried it (below).
# A night that does not build, or never started, carries all three records as
# they were.
#
# RECENT PUBLISHED NIGHTS (the person, 6 October 2026). Compared with the
# build production serves alone, a warning that comes and goes was news every
# time it came back after a published night that did not carry it: the
# database fallback did that from 2 to 6 October, and the recordings waiting
# will the first time the laptop catches up. So a kind is known as well when a
# night production actually served carried it within KINDS_RECENT_DAYS of
# tonight. The verdict carries "published_kinds", {kind: the day of the newest
# published night that carried it}: judge() adds the kinds of the build
# production serves, told by production's own fingerprint as above -- so a
# night held and never published, or a dry run, adds nothing, nor a New term
# run sent for a build production already served (finish) -- at that
# build's own day, which "sendable_kinds" carries for it, and lets go of
# every kind older than the window. A verdict without the record, or a build
# whose record names no day (one sent before this), adds nothing, and the gate
# holds as it did before.
KINDS_RECENT_DAYS = 14
REVIEW_WARNING = ("a kind of warning the build production serves did not carry, and no night "
                  f"published in the last {KINDS_RECENT_DAYS} days is known to have: {{said}}")
REVIEW_WARNING_UNKNOWN = ("a kind of warning the build production serves is not known to have "
                          f"carried, nor any night published in the last {KINDS_RECENT_DAYS} "
                          "days: {said}")
REVIEW_WARNING_SAID = 140       # characters of the warning the reason quotes
KINDS_SERVED, KINDS_SENDABLE = "served_kinds", "sendable_kinds"
KINDS_PUBLISHED = "published_kinds"
#
# THE FALLBACK HOLDS NOTHING (the person, 6 October 2026: "if the page itself
# is still publishing fine, then I'd prefer to let it update"). The day's
# files built from the General Court's database because its export came back
# empty or unusable is never a reason to hold a night that builds and passes
# its checks, new kind or not, and nor is any other note of that fallback:
# the database's own notes on the files it gave, the export's files taken
# after the database installed nothing, the study committees' views left
# unasked because the database had failed earlier that night. Each stays a
# warning, on the run's page and in the verdict ("warnings", "warning_kinds"),
# exactly as before, and DB_NIGHTS_MOST of those nights in a row stays an
# error there: a long run is what the morning triage investigates, since it
# may mean something underneath is wrong. warned() names these kinds from
# these constants, so the two cannot part. Not the SQL host's own hold
# (STUDY_HELD): that is a refusal on somebody else's server, not the fallback.
KIND_FROM_DB = "the day's files from the General Court's database"
KIND_DB_FILES = "the database's files: "
KIND_DB_NOTHING = "the export's files after the database installed nothing: "
KIND_STUDY_NOT_AGAIN = "the study committees' meetings not asked for: not asked twice"
# A DROPPED CONNECTION, THE FIRST OF TWO (24 December 2026, the owner's word:
# "Let it carry on"; refusal.py, A DROPPED CONNECTION IS NOT A PAGE THAT SAID
# NO). The night asks the website nothing more, takes the day's files from the
# database, publishes, and asks the website again the next night. DROPPED is how
# every sentence says it, and its kind never holds a night, as the fallback's
# never do.
DROPPED = "the General Court's website dropped the connection"
KIND_DROPPED = "a dropped connection"
KINDS_FALLBACK = (KIND_FROM_DB, KIND_DB_FILES, KIND_DB_NOTHING, KIND_STUDY_NOT_AGAIN,
                  KIND_DROPPED)
#
# THE CHECKS OF TONIGHT'S BUILD (15 October 2026, the person's decision).
# preflight.py --code ran before the night fetched or built (beside it since
# 16 November 2026, CHECKS_JOB, and never on a built site either), so every check
# that reads the built site skipped there or never ran, and from 12 to 15
# October the report box dropped readers' reports from nearly every
# legislator page with no night to say so. Now, after check_site, the night
# runs `preflight.py --built` -- the data checks and the code checks that read
# a built site, less those that need the laptop -- and it writes BUILT_CHECKS,
# each check's status and tier: "hold", a check of the site itself, or
# "warn", a check of the site against the official record, or a reminder that
# waits on a date. What a failure does: on a dry run, any makes it not clean,
# so a release that breaks one is never proven; on a real night a failed
# "hold" check is a reason for the gate to wait for a person, and a failed
# "warn" check a warning of a kind that never holds -- a slip or a change in
# the record never stops the site. Both reach the person, each on its own
# Healthchecks check (ALERTS THAT REACH THE PERSON, below).
BUILT_CHECKS = Path("logs/built-checks.json")
KIND_BUILT_WARN = "a check of the built site against the record: "
#
# THE CODE CHECKS BESIDE THE NIGHT (16 November 2026, the owner's word:
# "preflight --code as its own job beside the night, not before the fetch").
# On GitHub's machine `preflight.py --code` ran here first, ten minutes of the
# night's path, and a check that failed stopped the night before it asked for
# anything: the day's files, which cannot be taken later, were lost with it,
# as they were on 16 November. It is nightly.yml's job CHECKS_JOB now, on a
# machine of its own from the same commit, started with the night; the fetch
# and the build no longer wait for it, the publish job needs it to have
# passed, and at the end of the night --checks-result reads its result off
# this run's own list of jobs (checks_result), waiting while it runs, and
# --close folds it in (--checks): a night whose code checks did not pass is
# not clean, its job fails, and the newest night fit for production goes back
# to the one before it, as for any failed step (FIT_CARRIED). So a dry run is
# clean only when its code checks passed, and a release is proven by it only
# then. The laptop's nightly runs them first, as before.
CHECKS_JOB = "the code checks"      # nightly.yml's job "checks", by its name; preflight holds the two
PREFLIGHT_BESIDE = "beside the night, in its own job"
CHECKS_WAIT = 50 * 60               # seconds --checks-result waits for that job at most
CHECKS_EVERY = 30                   # seconds between two looks at it
GITHUB_API = "https://api.github.com"
# What a job's result may be called in the verdict and on the run's page: the
# words GitHub's API gives a finished job, and this file's own for a result
# not read. Anything else is "unknown", so nothing but these reaches the page.
CHECKS_WORDS = {"success": "passed", "failure": "failed", "cancelled": "were cancelled",
                "skipped": "did not run", "timed_out": "ran out of time",
                "startup_failure": "could not start", "action_required": "waited for a person",
                "neutral": "ended without passing", "stale": "ended without passing",
                "not finished": "had not finished when the night ended",
                "not in this run": "are not a job of this run",
                "unknown": "could not be read off this run"}
#
# THE CURRENT TERM'S DATA FROM THE DATABASE (16 October 2026; the person, 15
# October: "The night may read the current term's data from the sql host
# nightly"). Until then the bills' texts and their versions, the Senate's
# hearing and committee reports, the hearings' sign-ins and what the bill
# status pages left blank came to the night from the laptop alone, as the
# laptop last fetched them -- the views from a dump of 8 September -- and in
# session every new bill would have arrived with none of them. The host is the
# one the night asks for the study committees every night, the General
# Court's published database and not the web server, and each piece is taken
# as theirs are, whole or not at all (take_views, take_json). A piece not taken
# is a warning of a kind that never holds the night, and the night goes out
# with the copy it had. Not on a New term run, whose term turns under these
# views; the freeze (freeze_term.py) keeps the finished term's.
#
# NOT DocumentVersion (16 October 2026). It was here, and the first dry run to
# fetch (38911019354) refused it as take_views should: the column list the
# host gives for it is not the installed one, and its rows were already wider
# than that list (freeze_term.view_rows says so; document_versions_from_db
# reads it by position), so a swapped copy could move its fields under a
# reader that cannot tell. It is the vocabulary of version names, some forty
# rows the term does not change, and a name it lacks reads as unknown rather
# than as wrong (build_bill_versions counts them). The laptop's, as before.
#
# ONE TERM, AND THE THREE TOGETHER (16 October 2026, the release review). Each
# view was first judged on its own, and against the whole installed copy, and
# December breaks both. After the New term run the views hold 2027-2028 alone,
# a few hundred rows against 2025-2026's thousands, and SWAP_SHRINK would have
# refused them against the old term for months, so the new term's bills had
# no text and no versions from the database; and a view taken beside another
# refused could leave a Legislation of one term beside a LegislationText of
# the other, whose legislationID starts again every term -- bill_text_from_db
# and build_bill_versions would have filed 2026's printings under 2027's
# bills. So the three are taken together or not at all (take_views, together):
# none goes in unless all may, and the night says which held the rest and why.
# Each is judged against the installed copy's rows of the same term
# (view_terms), so a view that has turned is not refused for being smaller
# than the term it replaces; and a text or a report of a term Legislation does
# not hold refuses the set whole (term_set). The first is the record the other
# two are filed against, and preflight holds it there.
#
# AND NOT BEFORE THE NEW TERM RUN (16 October 2026, the review of the above).
# Weighing each term on its own would let a turned set in on any ordinary
# night, and an ordinary night refuses files that name a newer term than the
# installed ones (A NEW TERM IS SEEN BY ITS YEARS, above); these views were the
# one path left that took one. It matters: build_bill_versions reads the
# current views for the session's term, and the freeze of a term waits while
# it is still the session's, so views of 2027-2028 alone, taken while the day
# files are still 2025-2026's, would have taken every 2025-2026 bill's
# Versions tab off the site. What kept that from happening was coincidence --
# a turned CandH_Reports holds no report until the term's first (released on
# 10 January in 2025), and an empty view is refused; and a refused export
# leaves the views unasked. So a set whose Legislation holds a later term than
# the installed files' (proceedings.session_term) and none of theirs is
# refused whole, saying so, until the New term run has turned them. A
# Legislation that holds 2025-2026 and next session's first requests as well
# is still taken, as it is one more term the first holds.
#
# AN EMPTY VIEW OF A NEW TERM IS TAKEN (16 October 2026, the person's
# decision). After the New term run the term's committee reports can come back
# with no rows for weeks -- a new term has none until its first, released on
# 10 January in 2025 -- and an empty view was refused as "nothing came back".
# Taken together, that one refusal held Legislation and LegislationText back
# with it, and the new term's bills would have had no text from the database
# until that first report. So a view that comes back with no rows is taken, as
# the empty view it is and with its manifest entry, where the query itself
# succeeded (no error, an empty file for the query's count of none, and a
# fetch that finished) and the installed copy of that view holds no row of any
# term Legislation holds tonight: a set that has turned (term_set). Legislation
# itself never: it is what says which term the set is. An empty view of a
# term the installed copy holds is still refused, and holds the other two:
# that is a failure, not a new term. The run's page says of every view taken
# empty that it was (term_warned), and the two readers that stopped on an
# empty view take one the dump's own manifest counts no rows of as "none yet"
# (senate_hearing_reports, bill_text_from_db).
TERM_VIEWS = ("Legislation", "LegislationText", "CandH_Reports")
# What take_views says of a view of the term taken with no rows, and what
# term_warned knows one by.
TAKEN_EMPTY = "installed, no rows"
TERM_FILES = (
    ("the Senate's committee reports, from the database", "fetch_reports_db.py",
     "senate_reports.json"),
    ("the hearings' sign-ins, from the database", "fetch_testimony_db.py", "testimony_db.json"),
    ("what the bill status pages left blank, from the database", "fetch_status_db.py",
     "bill_status.json"),
)
KIND_TERM_DATA = "the current term's data from the database: "
REVIEW_BUILT = "a check of the built site failed: {names}"
BUILT_NAMES_SAID = 4
#
# AN ERROR ON THE PAGE HOLDS NOTHING EITHER (the same decision). Night.alarms()
# -- the seventh database night in a row, the fallback stopped by its own
# checks night after night -- is what somebody has to act on, and the build is
# not held back for it: it reaches the verdict ("alarms") and the top of the
# run's page as an error, where the morning triage reads it. It is not one of
# the gate's reasons, and none is added for it.

# Tracked files that are code. On GitHub's machine nobody edits anything, so a
# tracked code file differing from the commit means something wrote where it
# should not have, and that build does not go to production. A tracked DATA
# file the build rewrote is reported and does not stop it; the two tracked
# files the night's own fetch installs (GeneralCodes.txt, BodyStatusCodes.txt)
# are its job and are not even reported.
CODE_SUFFIXES = (".py", ".js", ".mjs", ".css", ".html", ".bat", ".cmd", ".ps1",
                 ".sh", ".toml", ".yml", ".yaml")

# ---- a night the export fails: the day's files from the database ---------------
#
# fetch_day_db.py's folder, which is dayfiles_from_db.VIEWS_DIR; and where a
# database night's files are kept, beside the archive of the website's own.
# preflight holds these to the modules they name.
DB_DAY = SCRATCH / "dbday"
FROM_DB = "from-db"
DB_SOURCE = "database"
# This many nights in a row built from the database is an error on the run's
# page: the export has come back empty that many nights running (on its one
# try, since 2 October: a night no longer asks it six times before turning to
# the database), the committee list and the other lookups are that old, and
# it is time to tell the General Court's IT office.
DB_NIGHTS_MOST = 7
# This many nights the fallback was tried and stopped by one of its own
# checks, since the installed files last moved, is an error too. The files
# tonight's are compared with are the installed ones, and a stopped night
# leaves those where they were: the check that stopped one night stops the
# next, and the one after, until the export returns or a person reads what it
# named and decides -- a ceiling that widens with the nights aside
# (stopped_next). The first such night may be the export's bad day; the
# second is a fallback that is stuck. Counted by the night's day
# (db_stopped_day), so that a second run on the day of the first is not the
# second night; and not "in a row", which a night that failed another way in
# between made untrue: the count is kept across such a night, since the
# files have not moved, and the sentences say what it counts.
DB_STOPPED_MOST = 2
# The SQL host's own hold (probe_db.HELD and HELD_ENV). Every step the night
# starts is told its full path: take_views runs its fetch in a scratch folder,
# where "archive/" would be somewhere else.
SQL_HELD = Path("archive/sql-held.json")
SQL_HELD_ENV = "GRANITE_SQL_HELD"
# What take_views says of a view it did not ask for because that hold stands.
# The night chose not to ask and the installed view stays: a warning on its
# page, and never a reason it was not clean. As first written it was one, and
# a night that is not clean exits 1, which publishes nothing: two failed
# connections in a row would have kept the next night's export, whole and
# built, off the site, and four in a row the next six nights'.
STUDY_HELD = "not taken: a hold on the General Court's database is on file"
# ... and of one it did not ask for because the database had been asked for
# the day's files earlier the same night and had not given them (2 October
# 2026). Until the export could be asked again AFTER the database, a database
# that failed ended the night's asking, and "is not asked twice" was true by
# construction. With the new order a failed query could be followed by an
# export that arrived, and take_views then asked the same host, minutes after
# it had timed out, for two more views. A warning, as the hold's is: the
# installed views stay, and the day's files are built and go out.
STUDY_NOT_AGAIN = ("not taken: the General Court's database did not give the day's files "
                   "earlier tonight, and it is not asked again the same night")
STUDY_UNASKED = (STUDY_HELD, STUDY_NOT_AGAIN)
# Why a fallback that was tried installed nothing. One of these, chosen by the
# night's own code, is all the run's page says of it: the page is public, and
# takes none of a server's own words. The detail is in the log and the verdict.
# "query" said "and nothing is asked twice in one night" until 2 October 2026,
# when the page of such a night went on to list the export asked again: it is
# the database that is not asked again, and DB_ASKED holds the night to that.
DB_WHY = {
    "held": "a hold on it is on file, so it was not asked",
    "connect": "its server could not be connected to",
    "query": "a query of it failed, so it was not asked again tonight",
    "short": "what came back from it was not whole, or could not be read",
    "guard": "what came back from it did not pass the night's checks against the installed files",
    "shrink": "the files rebuilt from it were much smaller than the copies installed",
    "error": "the night's own step for it failed",
}
# The reasons that mean the database WAS asked tonight and gave nothing the
# night could use: it is asked for nothing more that night (STUDY_NOT_AGAIN).
# Not "held": it was never asked, and the hold speaks for itself in
# take_views, as a failed connection's does once it is recorded.
DB_ASKED = ("connect", "query", "short", "error")

QUIET = False             # --runner: child output to the log file only

# THE LONGEST A STEP MAY RUN (11 November 2026). run() waited for ever on a
# child; on GitHub only the job's 300 minutes stopped a hung one, and on the
# laptop nothing did. The longest step in logs/nightly-*.log took 2,585 s
# (43 min); three times that is 7,755 s, so 7,800 s (130 min). A step over it
# is killed, the night says which step and fails, and the lock is released.
STEP_TIMEOUT = 7800
TIMED_OUT = 124           # the exit code of a step killed for it (as timeout(1))


def kill_tree(proc):
    """Kill the child and what it started: taskkill /T on Windows, where
    Popen.kill leaves grandchildren running."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           capture_output=True, check=False)
        proc.kill()
    except OSError:
        pass


def take_lock(lock, text, stale=6 * 3600):
    """Make `lock` only if it is not there (O_EXCL), so two starts in the same
    second cannot both pass: True, or False if another run holds it. A lock
    older than `stale` is a run that died holding it, and is taken over. On
    Windows a lock just deleted can refuse a new one with PermissionError for
    a moment: that is still held."""
    lock = Path(lock)
    for _ in range(2):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except (FileExistsError, PermissionError):
            try:
                if time.time() - lock.stat().st_mtime > stale:
                    lock.unlink()
                    continue
            except OSError:
                pass
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        return True
    return False


def say(msg="", echo=True):
    """Print and log a line. With --runner a step's own output is logged and not
    printed (echo=False), because GitHub's log is public."""
    if echo or not QUIET:
        print(msg, flush=True)
    LOG.append(msg)


def last_words(lines):
    """The last line a step printed, from its stretch of LOG: the reason it gave.

    run() logs a header, the step's own lines, and a closing "(Ns, exit N)".
    """
    said = [ln.strip() for ln in lines[1:-1] if ln.strip()]
    return said[-1][:300] if said else "it printed nothing"


def triage_written(days):
    """Whether a production triage file exists for any of these dates.

    compile_reports.py names a second compile on the same day -2, -3, so any
    of those counts.
    """
    return any(next(REPORTS.glob(TRIAGE_NAME.format(day=d)[:-len(".md")] + "*.md"), None)
               for d in days)


def mark_reports_failed(day, log_name):
    """The file the triage session finds on a night the reports step failed.

    One fixed sentence and none of what the step printed: a failed pull's
    output can carry whatever the database sent back, which includes what
    strangers typed, and the session that reads this file must meet a reader's
    words only inside the triage file's quotation. The reason is in the log,
    for the person.
    """
    REPORTS.mkdir(exist_ok=True)
    out = REPORTS / FAILED_NAME.format(day=day)
    out.write_text(f"REPORTS FAILED: the reader reports for {day} were not compiled. "
                   f"Nothing here says there were none. The reason is in logs/{log_name}, "
                   "for the person to read.\n", encoding="utf-8", newline="\n")
    return out


def run(args, label, cwd=None, env=None, root=None):
    """Stream the step's output as it happens, and log it too. The exit code.

    A child of this process, run with this interpreter directly and no shell,
    so a fetch it starts sees this process as its parent and runs under the
    lock this process holds. `env`: more for the child's environment; `root`:
    the checkout to find the script in, where it is not this one (the weekly's
    cold build runs the copy it set aside, and states its day so).
    """
    say(f"\n--- {label} ---")
    WATCH["step"] = label
    t0 = time.time()
    mark = len(LOG)
    # The script by its bare name, in whichever code folder holds it
    # (_paths.script): "fetch_lsrs.py" finds src/fetch/gc_web/fetch_lsrs.py
    # as it found ./fetch_lsrs.py, from any working directory.
    try:
        args = [_paths.script(args[0]) if root is None else _paths.script(args[0], root)] \
            + list(args[1:])
    except LookupError as e:
        say(f"  {e}")
        say("  (0s, exit 1)")
        return 1
    proc = child.popen([sys.executable, "-u"] + args,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, bufsize=1, cwd=cwd,
                       env={SQL_HELD_ENV: str(SQL_HELD.resolve())} | (env or {}))
    import threading
    expired = threading.Event()

    def stop():
        expired.set()
        kill_tree(proc)
    timer = threading.Timer(STEP_TIMEOUT, stop)
    timer.daemon = True
    timer.start()
    try:
        for ln in proc.stdout:
            say("  " + ln.rstrip(), echo=False)
        proc.wait()
    finally:
        timer.cancel()
    if expired.is_set():
        say(f"  TIMED OUT: step '{label}' ran {STEP_TIMEOUT}s and was killed. "
            "The night fails here; it did not finish this step.")
        if QUIET:
            print(f"TIMED OUT: step '{label}' ran {STEP_TIMEOUT}s and was killed", flush=True)
        say(f"  ({time.time() - t0:.0f}s, exit {TIMED_OUT})")
        return TIMED_OUT
    if QUIET:
        public = slowest_said(args, LOG[mark:])
        # GitHub's log says why a step failed without anyone opening the
        # whole log: its failure lines and its last few.
        if proc.returncode:
            public += [ln for ln in failure_lines(LOG[mark:]) if ln not in public]
        for ln in public:
            print(ln, flush=True)
    say(f"  ({time.time() - t0:.0f}s, exit {proc.returncode})")
    return proc.returncode


# PREFLIGHT'S SLOWEST CHECKS IN GITHUB'S LOG (27 October 2026). Every
# preflight run ends on a line naming its ten slowest checks
# (preflight._slowest), so that growth like the night's --code, from 110 s on
# 9 October to 285 s on 26 October, is seen. But with --runner a step's own
# lines go to the log file only (say), and GitHub's job log, where that growth
# went unseen, showed the step's header and its seconds. So that one line of
# a preflight step is printed there too, and only in exactly its shape:
# counts, seconds and the names of preflight's own functions, nothing a check
# read. preflight's _slowest_reaches_the_job_log holds the two together.
SLOWEST_LINE = re.compile(
    r"slowest \d+ of \d+ checks, of \d+ s in all \(\d+ s of it compiling and loading "
    r"preflight\.py\): [A-Za-z_]\w* \d+\.\d s(?:; [A-Za-z_]\w* \d+\.\d s)*", re.ASCII)


def slowest_said(args, lines):
    """The lines of `lines`, a step's stretch of LOG, that are preflight's
    line of its slowest checks, where the step `args` runs preflight.py."""
    if Path(args[0]).name != "preflight.py":
        return []
    return [ln for ln in lines if SLOWEST_LINE.fullmatch(ln.strip())]


# WHAT FAILED FIRST (23 November 2026). The weekly of 23 November stopped on
# one failed check and GitHub's log named none: the twelve lines kept were
# checks that passed and say "refused". Preflight's own "What is broken:" block
# comes first now, in whole entries (a failed check's name, as its [ FAIL ] or
# [ERROR ] line gives it, with every line under it), then those [ FAIL ] and
# [ERROR ] lines, then the other lines that say failing, twelve in all, then
# the step's last few outside the block, as before. Never one of preflight's
# lines of a check that passed, was skipped or failed as expected: its status
# line, the words under it, its entry in the closing lists.
# preflight's _failure_lines_lead_with_what_failed holds it, with the shapes
# pf_runner.main prints.
CHECK_FAILED = re.compile(r"\s*\[(?: FAIL |ERROR ?)\]")
CHECK_DID_NOT_FAIL = re.compile(r"(\s*)\[(?:  ok  | skip |xfail )\]")
CLOSING_LISTS = ("Skipped, mostly because", "Expected to fail, each until")


def _without_passing(lines):
    """`lines` less preflight's lines of each check that did not fail: its
    status line, the words under it (they start under its name, nine past the
    status line's indent) and its entry in the closing lists, which run from
    their heading to a blank line or a rule."""
    out, under, listed = [], None, False
    for ln in lines:
        said, bare = CHECK_DID_NOT_FAIL.match(ln), ln.strip()
        if said:
            under = " " * (len(said.group(1)) + 9)
        elif not (under and (ln.startswith(under) or not bare)):
            under = None
            listed = bare.startswith(CLOSING_LISTS) or (listed and bare and set(bare) != {"="})
            if not listed:
                out.append(ln)
    return out


def failure_lines(lines, tail=6, cap=12):
    """What a failed step said about failing, for a log that shows no more."""
    lines = _without_passing(lines)
    at = next((i for i, ln in enumerate(lines) if ln.strip() == "What is broken:"), len(lines))
    end = next((i for i in range(at, len(lines)) if not lines[i].strip()), len(lines))
    block, hits, rest = lines[at + 1:end], lines[at:at + 1], lines[:at] + lines[end:]
    failed = {ln.split("] ", 1)[-1] for ln in rest if CHECK_FAILED.match(ln)}
    names = [i for i, ln in enumerate(block) if not i or ln.strip().partition("/")[2] in failed]
    for a, b in zip(names, names[1:] + [len(block)]):
        if len(hits) > 1 and len(hits) + b - a > cap:     # entries whole, the first cut if it must be
            break
        hits += block[a:b]
    hits = hits[:cap]
    for ln in [ln for ln in rest if CHECK_FAILED.match(ln)] + [
            ln for ln in rest if re.search(r"\b(FAIL\w*|ERROR|STOPPED|NOT|Traceback|[Rr]efused)\b", ln)]:
        if len(hits) < cap and ln not in hits:
            hits.append(ln)
    last = [ln for ln in rest if ln.strip()][-tail:]
    return hits + [ln for ln in last if ln not in hits]


def web_said_no():
    """Whether a refusal is on file that is more than a first dropped
    connection: what the General Court's database is not turned to after."""
    return refusal.MARK.exists() and not refusal.first_drop()


def drop_said(after=None):
    """The words for a web fetch that ended on 2 with the record on file: a
    first dropped connection, or a refusal. `after` is how many it had
    fetched, where it fetches many."""
    said = (f"{DROPPED}: asked again tomorrow night" if refusal.first_drop() else
            "the General Court refused a request: it is recorded, and every fetch waits for a "
            "person")
    n = "" if after is None else f" after {after} {'was' if after == 1 else 'were'} fetched"
    return said.replace(":", n + ":", 1)


def dropped_kind(kind, said):
    """`kind`, or KIND_DROPPED where the sentence is a dropped connection's."""
    return f"{KIND_DROPPED}: {kind}" if DROPPED in str(said) else kind


def gc_quiet():
    """Whether tonight may ask the General Court for anything: (ok, why)."""
    if refusal.MARK.exists():
        try:
            d = json.loads(refusal.MARK.read_text(encoding="utf-8"))
            why = f"{d.get('where', '?')} at {d.get('at', '?')}"
        except (ValueError, OSError):
            why = "unreadable"
        return False, (f"a refusal is on file ({why}); clearing one is a person's "
                       "decision, after netcheck.py")
    if refusal.LOCK.exists():
        held = refusal.LOCK.read_text(encoding="utf-8", errors="replace").strip()
        return False, f"archive/.lock is held (pid {held or '?'}): the lane or a fetch is running"
    return True, ""


def carry_on(v):
    """After a run's last request to the General Court (DROPPED): a first
    dropped connection's record is set aside, with "dropped" in the verdict,
    so the next run asks the website again; and a day's files the website gave,
    or answered with none in them, end the count of one."""
    d = refusal.set_aside()
    if d:
        v["dropped"] = {"at": d.get("at"), "where": d.get("where")}
        say(f"\n  {DROPPED} ({d.get('where')}). Nothing more was asked of it, and the next "
            "night asks again. A second in a row waits for a person.")
    elif not refusal.MARK.exists() and str(v.get("fetch") or "").startswith(
            ("installed", "empty", "turned", "smaller", "roster")) and refusal.answered():
        say("\n  The General Court's website answered again after a dropped connection.")
    return d


def build_running():
    try:
        return time.time() - BUILD_LOCK.stat().st_mtime < BUILD_LIVE
    except OSError:
        return False


def census(site, walk=None):
    """The few numbers that say whether this is still the site, from what was built.
    With `walk`, a SiteWalk of `site`, the counts of files are taken from its
    one walk rather than four more (ONE READ OF THE BUILT SITE): the same
    numbers."""
    def count_json(name):
        try:
            return len(json.loads((site / name).read_text(encoding="utf-8")))
        except Exception:
            return 0

    def count_bills():
        # The bill index as the pages read it (site_read.bill_index). No site,
        # or one whose index does not hold together, counts none, so that the
        # gate names the fall rather than this stopping the night.
        try:
            return len(SR.bill_index(site) or [])
        except SR.Broken:
            return 0
    def count_elect():
        # The members-elect pages (elect_pages.json's pages), which a New term run's
        # legislators gate may count (NEW_TERM_ELECT_MAKES_UP); none where the file is
        # missing or will not read.
        try:
            pages = json.loads((site / "elect_pages.json").read_text(encoding="utf-8")).get("pages")
            return len(pages) if isinstance(pages, list) else 0
        except Exception:
            return 0
    if walk is not None:
        return {"bills": count_bills(),
                "legislators": count_json("legislators.json"),
                "elect": count_elect(),
                "bill_data": walk.count("bills/*/*.json", "bills/*.json"),
                "bill_pages": walk.count("bill/**/*.html"),
                "feeds": walk.count("feed/**/*.xml"),
                "files": len(walk.files),
                "terms": term_counts(site)}
    return {"bills": count_bills(),
            "legislators": count_json("legislators.json"),
            "elect": count_elect(),
            "bill_data": (sum(1 for _ in (site / "bills").glob("*/*.json"))
                          + sum(1 for _ in (site / "bills").glob("*.json"))),
            "bill_pages": sum(1 for _ in (site / "bill").rglob("*.html")),
            "feeds": sum(1 for _ in (site / "feed").rglob("*.xml")),
            "files": sum(1 for p in site.rglob("*") if p.is_file()),
            "terms": term_counts(site)}


# THE CENSUS BY TERM (5 October 2026). The bills gate counts the whole index,
# and a turn that lost 2025-2026 and gained 2027's first batch fell 6% --
# which a New term run let through as a fall it expects. So every term is
# counted from its own list, site/idx/<term>.json, and on EVERY run, the New
# term run included, a term other than the newest that has lost more than
# TERM_FALL_MOST of its bills stops the night. A little, not nothing: a
# correction that merges a duplicate or withholds a record takes one or two
# away. A baseline with no counts by term is no baseline for this gate.
TERM_FALL_MOST = 0.01
# What a New term run may let fall, of the gates above: the feeds, because the
# last term's moving bills stop being current (215 of 703 on 3 October 2026).
# Nothing else -- the design's word, and the review's of 5 October 2026: the
# sitting legislators were let fall too, so a legislators.txt cut short on
# the switch night passed every gate and was left to the approver. Organization
# Day fills the seats an election left empty (406 of 424 sat on 5 October
# 2026), so a real one does not fall past the 2% gate.
NEW_TERM_MAY_FALL = ("feeds",)
# AND THE SITTING LEGISLATORS, AS FAR AS THE MEMBERS-ELECT PAGES MAKE UP AND NO FURTHER (the
# owner, 19 December 2026). The turn of 2027-2028 came with the General Court's legislators.txt
# holding 238 members, 213 of the House, because it had not yet numbered the newcomers, two weeks
# after Organization Day; the other 174 had their members-elect pages (site/elect_pages.json).
# So on a New term run the legislators may fall where those pages bring the count back within
# the gate (238 + 174 against 406), and a roster cut short with nothing to make it up -- the
# review's case of 5 October -- still stops it. A night that is not a New term run never counts them.
NEW_TERM_ELECT_MAKES_UP = "legislators"


def term_counts(site):
    """{term: bills} from each term's list, site/idx/<term>.json."""
    out = {}
    for p in sorted((site / "idx").glob("*.json")) if (site / "idx").is_dir() else []:
        if re.fullmatch(r"\d{4}-\d{4}", p.stem):
            try:
                out[p.stem] = len(json.loads(p.read_text(encoding="utf-8")))
            except Exception:
                out[p.stem] = 0
    return out


def terms_fell(before, after):
    """["2025-2026 fell from 2,243 to 19", ...]: each term but the newest the
    build holds that lost more than TERM_FALL_MOST of its bills, or all."""
    was, now = before.get("terms"), after.get("terms")
    if not isinstance(was, dict) or not was or not isinstance(now, dict):
        return []
    newest = max(now) if now else ""
    out = []
    for t, n in sorted(was.items()):
        if t == newest or not isinstance(n, int) or not n:
            continue
        m = now.get(t, 0)
        if m < n * (1 - TERM_FALL_MOST):
            out.append(f"{t} fell from {n:,} to {m:,}")
    return out


def fingerprinted(meta):
    """The files the fingerprint is of, in order: meta.json, then the bill
    index it names -- each term's file and the bill requests' -- then
    home.json and legislators.json.

    THE TERM FILES, NOT index.json (5 October 2026), which was the same rows
    in one file that no page read, at 23.7 MB of the 25 MiB a file may be.
    Every term's file is in it, so a change to an archived term's bills is a
    change; and the requests file, which index.json never held."""
    return ["meta.json", *SR.bill_index_files(meta), "home.json", "legislators.json"]


def _meta_of(raw):
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return {}


def fingerprint(site):
    """Changed or not, without caring about file order or timestamps."""
    h = hashlib.sha256()
    mp = site / "meta.json"
    meta = _meta_of(mp.read_bytes()) if mp.exists() else {}
    for name in fingerprinted(meta):
        f = site / name
        if f.exists():
            h.update(f.read_bytes())
    return h.hexdigest()[:16]


def tree_clean():
    """(clean, what): tracked files all committed, so a deploy publishes a commit."""
    try:
        r = child.run(["git", "status", "--porcelain", "--untracked-files=no"],
                      capture_output=True)
    except OSError as e:
        return False, f"git would not run: {e}"
    dirty = [ln for ln in (r.stdout or "").splitlines() if ln.strip()]
    return (r.returncode == 0 and not dirty), ("; ".join(dirty[:6]) or f"git exit {r.returncode}")


def gated(before, after, force, new_term=False):
    """(stop, blocked, lines) for the census gates, the terms and the file
    ceiling. `force` (the laptop's --force) lets every gate's fall through
    but the ceiling's; `new_term` only NEW_TERM_MAY_FALL's."""
    lines = [f"  {'':<14}{'before':>10}{'after':>10}   change"]
    blocked, held = [], []
    for key, tol in GATES:
        b, n = before[key], after[key]
        made_up = ""
        if b and n < b * (1 - tol):
            blocked.append(f"{key} fell from {b:,} to {n:,}")
            elect = int(after.get("elect") or 0)
            if new_term and key == NEW_TERM_ELECT_MAKES_UP and elect and n + elect >= b * (1 - tol):
                made_up = f", with {elect:,} members-elect pages {n + elect:,}"
            elif new_term and key not in NEW_TERM_MAY_FALL:
                held.append(blocked[-1])
        pct = f"{(n - b) / b * 100:+.1f}%" if b else "n/a"
        lines.append(f"  {key:<14}{b:>10,}{n:>10,}   {pct}{made_up}")
    fell = terms_fell(before, after)
    blocked += fell
    if not isinstance(before.get("terms"), dict) or not before.get("terms"):
        lines.append(f"  {'terms':<14}{'-':>10}{len(after.get('terms') or {}):>10}   "
                     "no counts by term to compare with")
    else:
        lines.append(f"  {'terms':<14}{len(before['terms']):>10}{len(after.get('terms') or {}):>10}   "
                     + ("; ".join(fell) if fell else "no term but the newest fell"))
    ceiling = after["files"] >= FILE_CEILING
    lines.append(f"  {'files':<14}{before['files']:>10,}{after['files']:>10,}   "
                 f"ceiling {FILE_CEILING:,}")
    hard = [f"{after['files']:,} files is past the {FILE_CEILING:,} ceiling"] if ceiling else []
    if force:
        return hard, blocked, lines
    if new_term:
        return hard + held + fell, blocked, lines
    return hard + blocked, blocked, lines


def _watch_ends(main):
    """`main` with the machine watch it may start (machine_watch) stopped
    however it returns: a value, SystemExit or an error."""
    @functools.wraps(main)
    def night():
        try:
            return main()
        finally:
            machine_unwatch()
    return night


@_watch_ends
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="site")
    ap.add_argument("--project", default="graniterecord")
    ap.add_argument("--base", default="https://graniterecord.org")
    ap.add_argument("--archive", default="nh-archive")
    ap.add_argument("--deploy", action="store_true",
                    help="publish if every gate passes (off unless given)")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--force", action="store_true", help="past the census gate")
    # GitHub's machine. The docstring says what each one changes.
    ap.add_argument("--runner", action="store_true",
                    help="the night on GitHub's machine, not the laptop")
    ap.add_argument("--dry-run", action="store_true",
                    help="(--runner) a supervised run: nothing goes to production, and "
                         "what would have stopped it is reported without failing the night")
    ap.add_argument("--weekly", action="store_true",
                    help="(--runner) Sunday night's fetches instead of the night")
    ap.add_argument("--deploy-to", choices=("preview", "production"),
                    help="(--runner) deploy tonight's build; a workflow step of its own")
    ap.add_argument("--close", action="store_true",
                    help="(--runner) finish the verdict with the workflow's step results")
    ap.add_argument("--outcome", action="append", default=[], metavar="STEP=RESULT",
                    help="(--close) one workflow step's result; repeatable")
    ap.add_argument("--checks-result", action="store_true",
                    help=f"(--runner) wait for this run's job {CHECKS_JOB!r} and give its result "
                         "as the step output result; a workflow step of its own")
    ap.add_argument("--checks", metavar="RESULT", default=None,
                    help=f"(--close) the result --checks-result read of {CHECKS_JOB!r}; anything "
                         "but success makes the night not clean")
    ap.add_argument("--cold-aside", metavar="DIR",
                    help="(--runner --weekly) set the folder as the night left it aside in DIR, "
                         "for the cold build")
    ap.add_argument("--cold-build", metavar="DIR",
                    help="(--runner --weekly) build DIR with no cache and the night's day, and "
                         f"compare it with the night's build; writes {COLD_RECORD.as_posix()}")
    ap.add_argument("--cold", metavar="OUTCOME", default=None,
                    help="(--weekly --close) the cold build step's outcome: its record is folded "
                         "into the week's verdict, a warning where it differs or did not finish")
    ap.add_argument("--bucket", metavar="OUTCOME", default=None,
                    help="(--weekly --close) the bucket-size step's outcome: its record of the "
                         "bucket's size by prefix is folded into the week's verdict")
    ap.add_argument("--new-term", action="store_true",
                    help="(--runner) the night, or the weekly job, a term turns over: the "
                         "General Court's smaller files accepted, once")
    a = ap.parse_args()

    # THE STAND-DOWN. Once GitHub runs the nightly, the laptop does not, in any
    # form: two builds from two copies of the data, two writers of every
    # carried file. Never on GitHub's own machine.
    refusal.stand_down("The nightly", 'On GitHub, "Run workflow" on the nightly in '
                       "the repository's Actions tab runs it by hand.")
    if a.runner:
        if a.deploy:
            ap.error("--deploy is the laptop's. On GitHub's machine the deploys are "
                     "--deploy-to steps, and production is behind its own environment.")
        # A DRY RUN IS KNOWN BY THE WORKFLOW'S WORD (7 October 2026) as well as
        # by the flag: every step of a run inherits DRY_RUN, so a step that
        # forgets --dry-run still keeps its verdict apart. And by the ref: a
        # run of a branch other than main is one, whatever DRY_RUN says --
        # the weekly's too, which has no box (A WEEKLY OFF MAIN IS A DRY RUN
        # TOO, in the docstring).
        if not a.dry_run and dry_by_workflow():
            a.dry_run = True
        if a.new_term and (a.deploy_to or a.close or a.checks_result):
            ap.error("--new-term is for the night or the weekly job: a deploy and the "
                     "verdict are the same on every night")
        if (a.cold_aside or a.cold_build or a.cold is not None) and not a.weekly:
            ap.error("--cold-aside, --cold-build and --cold are the weekly job's")
        on_the_runner()
        if a.checks_result:
            return checks_step()
        if a.close:
            return close_verdict(a)
        if a.deploy_to:
            return runner_deploy(a)
        if a.cold_aside:
            n = cold_aside(a.cold_aside)
            say(f"the folder as the night left it is set aside for the cold build: {n:,} files, "
                f"in {a.cold_aside}")
            return 0
        machine_watch()
        if a.cold_build:
            cold_build(a.cold_build)
            return 0
        if a.weekly:
            return weekly(a)
    elif a.weekly or a.deploy_to or a.close or a.dry_run or a.new_term or a.checks_result \
            or a.checks is not None or a.cold_aside or a.cold_build or a.cold is not None:
        ap.error("--weekly, --deploy-to, --close, --dry-run, --new-term, --checks-result, "
                 "--checks and the cold build's are for GitHub's machine, with --runner")

    lock = Path(".nightly.lock")
    if not take_lock(lock, f"{datetime.now():%Y-%m-%d %H:%M} pid {os.getpid()}"):
        try:
            who = lock.read_text(encoding='utf-8', errors='replace').strip()
        except OSError:
            who = "(its lock is being made)"
        print(f"Another nightly is already going: {who}")
        return 1

    started = datetime.now()
    day = f"{started:%Y-%m-%d}"
    site = Path(a.site)
    code = 1
    reports = not a.runner  # the reports are pulled on every run on the laptop,
                            # including a deferred one: see the build_running
                            # branch below. Never on GitHub's machine.
    night = Night(a, started) if a.runner else None
    say("=" * 74)
    say(f"Granite Record nightly  {started:%Y-%m-%d %H:%M}")
    say("=" * 74)
    if night:
        night.intro()
    try:
        if night and a.new_term and (a.dry_run or a.no_fetch):
            # The switch is the run that takes the smaller files and may
            # publish them, behind approval. A dry run cannot publish; and a
            # run that does not fetch takes no files, yet would let a build
            # that fell for some other reason through the census as though a
            # term had turned over. A run by hand has Dry run ticked and the
            # fetch unticked unless a person changes them, so both are said.
            # A run of a branch other than main is a dry run whatever its
            # boxes say (7 October 2026), and no box answers that: it says so.
            refused = (REFUSED_NOT_MAIN if night.v.get("off_main") else
                       REFUSED_DRY if a.dry_run else REFUSED_NO_FETCH)
            say("\nSTOPPED: " + NEW_TERM_REFUSED[refused])
            night.v["new_term"] = {"refused": refused}
            return 1
        if build_running():
            # THE REPORTS ARE STILL PULLED, and the line above used to say the
            # opposite. A reader's report sits in the D1 database until
            # something fetches it; compile_reports.py reads it with wrangler
            # and touches the built site only to list which member pages exist,
            # for grouping. So a build running here is a reason to skip the
            # fetch and the rebuild, and no reason at all to leave a reader's
            # words in a database nobody has read.
            #
            # It cost two days. The nightly deferred on 15 and 16 September,
            # wrote a 434-byte log and exited 0 both times, and a report filed
            # on the evening of the 14th -- Senate Finance listing members from
            # an older session -- was still unpulled when the person asked on
            # the 16th whether reports were arriving. An exit 0 and a short log
            # nobody reads is exactly what CLAUDE.md means by "silence is not
            # success".
            say("\nDEFERRED: a build is running (.build.lock is fresh). Nothing "
                "fetched and nothing rebuilt. The reader reports are still "
                "pulled below: they come from the database, not from the pages "
                "the build is rewriting.")
            if night:
                night.v["build"] = "deferred: a build was running"
                return 1
            code = 0
            return 0

        if night:
            # THE CODE CHECKS BESIDE THE NIGHT (CHECKS_JOB): on GitHub's machine
            # they are a job of their own, and nothing here waits for them.
            # --close folds in what they came to.
            say(f"\n--- the code checks ---\n  {PREFLIGHT_BESIDE} ({CHECKS_JOB!r}): the fetch "
                "and the build do not wait for them, and the verdict says what they came to")
            night.v["preflight"] = PREFLIGHT_BESIDE
        elif run(["preflight.py", "--code"], "preflight") != 0:
            say("\nSTOPPED: preflight failed. Nothing fetched, nothing built.")
            return 1

        installed = False
        if a.no_fetch:
            say("\n--- fetch ---\n  skipped: --no-fetch")
            if night:
                night.v["fetch"] = "not asked"
        else:
            ok, why = gc_quiet()
            if ok and night and a.new_term:
                # THE TERM BEING LEFT IS FROZEN FIRST (5 October 2026), before
                # anything is asked: a New term run that took the new term's
                # files over a term this disk does not hold whole would lose
                # it, and the snapshot would only refuse it after asking.
                ready, said = new_term_ready()
                night.v["new_term"]["freeze"] = said
                say(f"\n--- the term being left ---\n  {said}")
                if not ready:
                    say("\nSTOPPED: " + NEW_TERM_FREEZE)
                    night.v["new_term"]["refused"] = REFUSED_FREEZE
                    return 1
            if not ok:
                say(f"\nFETCH DEFERRED: {why}")
                if night:
                    night.v["fetch"] = f"deferred: {why}"
            else:
                # THE PAGE'S FIRST ERROR IS THE ONE KEPT (1 October 2026). Every
                # try opens the General Court's data page again and overwrites
                # what the last one recorded. On 1 October try 1 was told
                # "Error Generating LSR File : Execution Timeout Expired...",
                # the later tries' page timed out, and the verdict, reading
                # only the last try's answer, said nothing of it.
                asked, page_said, page_at = datetime.now(), "", 0
                db_day = False          # tonight's files came from the database
                db_asked = False        # the database is turned to once a night, at most
                last = EMPTY_TRIES      # the last try an empty export gets tonight
                if night:
                    # What was asked for the day's files, in the order it was
                    # asked, each with how it ended: the verdict's "tried".
                    night.v["tried"] = []
                try:
                    with refusal.hold("nightly"):
                        for tries in range(1, EMPTY_TRIES + 1):
                            asked = datetime.now()
                            rc = run(["snapshot_gencourt.py", "--dir", a.archive, "--into", "."]
                                     + (["--allow-shrink", "--allow-turn"] if a.new_term else []),
                                     "the day's bulk files"
                                     + (f", try {tries} of {last}" if tries > 1 else ""))
                            got = fetch_status(rc, a.archive, asked)
                            said = data_page(a.archive, asked)
                            if said and not page_said:
                                page_said, page_at = said, tries
                            # A first dropped connection goes to the database as
                            # an empty export does, and the website is asked
                            # nothing more tonight (DROPPED).
                            drop = bool(night and a.runner and not a.new_term and rc == 2
                                        and refusal.first_drop())
                            if drop:
                                got = "dropped: " + DROPPED
                            if night:
                                night.v["tried"].append(f"the export, try {tries}: {got}")
                            if not drop and (not a.runner or not got.startswith("empty")
                                             or refusal.MARK.exists()):
                                break
                            # THE DATABASE, AS SOON AS THE EXPORT COMES BACK
                            # EMPTY (2 October 2026; DB_AFTER_TRIES says why it
                            # no longer waits for the last try), under the same
                            # lock: all seven changing files from it, or none.
                            # Never when a try arrived whole, or failed another
                            # way, and never a second time in one night.
                            if night and not db_asked and tries >= DB_AFTER_TRIES:
                                db_asked = True
                                night.v["fetch_tries"] = tries
                                db_day = from_database(a, night, tries, asked)
                                if db_day:
                                    break
                                if db_looked_wrong(night.v):
                                    # DB_LOOKED_WRONG says why this ends the
                                    # night's asking, and a hold does not.
                                    say("\n  The export is not asked again tonight: what the "
                                        "database gave looked wrong beside the installed files, "
                                        "and a later export would be installed on its own, "
                                        "coarser, checks. Nothing was installed.")
                                    night.v["tried"].append(EXPORT_NOT_AGAIN)
                                    break
                                if not a.new_term:
                                    # It could not be used: TRIES_AFTER_DB more
                                    # of the export, and not the old five.
                                    last = min(EMPTY_TRIES, tries + TRIES_AFTER_DB)
                            if drop or tries >= last:
                                break
                            say(f"\n  {got}: the General Court's files are sometimes half "
                                f"written in the early morning. Asking again in {EMPTY_WAIT} "
                                f"minutes (try {tries + 1} of {last}).")
                            time.sleep(EMPTY_WAIT * 60)
                        if night:
                            night.v["fetch_tries"] = tries
                        # On GitHub's machine the study committees' meetings
                        # come with the day's files, under the same lock: the
                        # calendar shows them, and nothing else refreshes them.
                        if night and (rc == 0 or db_day) and not web_said_no():
                            night.v["study_meetings"] = take_views(
                                STUDY_NIGHTLY, "the study committees' meetings, from the database",
                                shrink=NEW_TERM_SHRINK if a.new_term else SWAP_SHRINK,
                                not_again=db_asked_in_vain(night.v))
                            if a.new_term:
                                night.v["new_term"]["study views"] = "; ".join(
                                    f"{k} {r}" for k, r in night.v["study_meetings"].items())
                            # And the current term's data, from the same host
                            # (TERM_VIEWS, TERM_FILES): not on a New term run.
                            elif not web_said_no():
                                night.v["term_data"] = take_term_data(
                                    not_again=db_asked_in_vain(night.v))
                            # And next session's bill requests, from the site.
                            EXITS.clear()
                            if not refusal.MARK.exists():
                                night.v["lsrs"] = take_lsrs(a.base)
                            # And the statutes, on the nights a new law takes
                            # effect (STATUTE_NIGHTS), from the same host.
                            if not a.new_term and not web_said_no() \
                                    and statute_night(datetime.now()):
                                night.v["statutes"] = take_views(
                                    STATUTE_VIEWS, "the statutes, from the database, on a night "
                                    "a new law takes effect", shrink=STATUTE_SHRINK,
                                    not_again=db_asked_in_vain(night.v))
                            # And the calendars and journals the General
                            # Court lists, from its two index pages.
                            if not refusal.MARK.exists():
                                night.v["documents"] = take_documents(night.v)
                                # And those documents themselves, the ones this
                                # disk does not hold, with what is read off them
                                # (THE CALENDARS AND JOURNALS THEMSELVES).
                                if not refusal.MARK.exists():
                                    night.v["document_files"] = take_document_files(
                                        dry_run=a.dry_run)
                                # And the bill requests' texts the list links
                                # (NEXT SESSION'S BILL REQUESTS' TEXTS).
                                if not refusal.MARK.exists():
                                    night.v["lsr_texts"] = take_lsr_texts(dry_run=a.dry_run)
                except SystemExit as e:
                    rc = e.code if isinstance(e.code, int) else 3
                    say(f"  the lock was taken by someone else first (exit {rc})")
                installed = rc == 0 or db_day
                if night:
                    # The truth about the export, whatever the database did;
                    # and, in one word, where the installed files came from.
                    night.v["fetch"] = ("dropped: " + DROPPED
                                        if rc == 2 and a.runner and not a.new_term
                                        and refusal.first_drop()
                                        else fetch_status(rc, a.archive, asked))
                    if a.runner and not a.new_term:
                        carry_on(night.v)
                    night.v["files_from"] = ("export" if rc == 0 else
                                             DB_SOURCE if db_day else "none")
                    # A database night is counted where its files went in
                    # (from_database), so that a night stopped after that
                    # still counts; here only the export starts it again.
                    night.v["db_nights"] = 0 if rc == 0 else night.v["db_nights"]
                    # ... and the nights the fallback's own checks stopped it
                    # since the installed files last moved: one more for a
                    # night they stop, which is a night the export is not
                    # asked again; none after a night either source installs
                    # (from_database says that of its own files where they go
                    # in); and as it was after a night that failed another
                    # way.
                    # Counted by night and not by run: a second run on a
                    # day already counted -- a dry run, a run again by hand
                    # -- read "night 2" on the day of the first stop, and
                    # raised the error.
                    stopped = (night.v.get("day_files") or {}).get("why_code") == "guard"
                    again = night.v.get("db_stopped_day") == night.day
                    if rc == 0 or db_day:
                        night.v["db_stopped"] = 0
                        night.v.pop("db_stopped_day", None)
                    elif stopped:
                        night.v["db_stopped"] += 0 if again else 1
                        night.v["db_stopped_day"] = night.day
                    if a.new_term and rc == 0:
                        night.v["new_term"]["files"] = shrink_accepted(a.archive, asked)
                    if rc == 0 and released_tonight(a.archive, asked):
                        night.v["released"] = released_tonight(a.archive, asked)
                    _rec = load_json(snapshot_day(a.archive, asked) / INSTALL_RECORD)
                    if rc == 0 and isinstance(_rec, dict) and isinstance(_rec.get("empty"), dict):
                        # The roll-call files, empty and taken as no roll
                        # call yet (snapshot_gencourt.empty_is_data).
                        night.v["empty_rollcalls"] = _rec["empty"]
                    if page_said:
                        night.v["data_page_said"] = page_said
                        night.v["data_page_try"] = page_at
                    if rc == 0:
                        # The files went in: whatever an unpublished New term
                        # run had accepted is no longer the question.
                        night.v.pop("new_term_unpublished", None)
                if rc == 2 and not (night and night.v.get("dropped")):
                    say("\nREFUSED while fetching. Recorded; every fetch now waits "
                        "for a person.")
                elif rc != 0 and db_day:
                    say(f"\nThe export did not complete (exit {rc}). The day's files were "
                        "installed from the General Court's database instead, and the "
                        "night goes on with them.")
                elif rc != 0:
                    say(f"\nThe fetch did not complete (exit {rc}); nothing was "
                        "installed, so tonight's build would be yesterday's.")

        if installed:
            rc = run(["gc_changes.py", "--archive", a.archive,
                      "--out", f"reports/gc-changes-{day}.md"]
                     + (["--db-night", day] if db_day else []),
                     "what the General Court changed")
            if night:
                night.v["changes_report"] = ("written" if rc == 0 and
                                             Path(f"reports/gc-changes-{day}.md").exists()
                                             else f"not written (exit {rc})")

        rebuilt = False
        if installed or a.no_fetch:
            if night:
                # site/ starts empty on GitHub's machine: last night's counts
                # come from archive/census.json, or there is no baseline.
                before, before_fp = night.baseline()
            else:
                before = census(site)
                before_fp = fingerprint(site)
            if night and a.new_term:
                # On this machine site/ starts empty, so build_feeds finds
                # nothing stale and the census gates are what see feeds fall;
                # the prune is allowed for a build wherever site/ is kept.
                night.v["new_term"]["feeds"] = "the prune allowed, for this build"
            if run(["build_all.py", "--local"] + (["--no-captions"] if a.runner else [])
                   + (["--allow-prune", "--cold"] if a.new_term else []),
                   "rebuild") != 0:
                say("\nSTOPPED: the build failed. The live site is untouched.")
                if night:
                    night.v["build"] = "failed"
                return 1
            if run(["check_site.py", "--site", a.site, "--base", a.base],
                   "check the built site") != 0:
                say("\nSTOPPED: check_site failed. The live site is untouched.")
                if night:
                    night.v.update(build="passed", check_site="failed")
                return 1
            rebuilt = True
            # The checks of tonight's build (BUILT_CHECKS), before the census
            # and the gate, which read what they found.
            if night:
                night.v["built_checks"] = built_checks()
            # A finished term's rows in tonight's files, left out of the build
            # (build_data.LEFT_OUT), go on the run's page: the count reached
            # build_data's log and nothing else (the review of 5 October 2026).
            left = load_json(LEFT_OUT)
            if night and isinstance(left, dict) and left.get("rows"):
                night.v["left_out"] = left
            # ONE READ OF THE BUILT SITE: the census, the tree hash and the list
            # of every file are made from one walk of it (SiteWalk).
            walk = SiteWalk(site, night.tree_days()) if night else None
            if night:
                night.walk = walk
            after = census(site, walk)
            if before is None:
                stop, blocked = [], []
                lines = [f"  {'':<14}{'before':>10}{'after':>10}"]
                lines += [f"  {key:<14}{'-':>10}{after[key]:>10,}" for key, _ in GATES]
                lines.append(f"  {'files':<14}{'-':>10}{after['files']:>10,}   "
                             f"ceiling {FILE_CEILING:,}")
                if after["files"] >= FILE_CEILING:
                    stop = [f"{after['files']:,} files is past the {FILE_CEILING:,} ceiling"]
            else:
                stop, blocked, lines = gated(before, after, a.force, a.new_term)
            say("\n--- gates ---")
            for ln in lines:
                say(ln)
            if stop:
                say("\nNOT PUBLISHABLE: " + "; ".join(stop))
            elif blocked and a.new_term:
                say("\n  the census objected, and this is the New term run: the fall is let "
                    "through, and tonight's counts become the baseline once this build is "
                    "published: " + "; ".join(blocked))
            elif blocked:
                say("\n  the census objected, --force given: " + "; ".join(blocked))
            changed = fingerprint(site) != before_fp
            say(f"\n  the site {'changed' if changed else 'did not change'}")

            if night:
                night.judge(site, before, after, stop, changed,
                            accepted=blocked if a.new_term and not stop else [])
            elif a.deploy and not stop and changed:
                clean, what = tree_clean()
                if not clean:
                    say(f"\nNOT DEPLOYED: tracked files are not all committed ({what}). "
                        "A nightly publishes a commit, not a working tree.")
                else:
                    if not deploy(a):
                        return 1
            elif not a.deploy:
                say("\nNot deploying: --deploy was not given. Publishing is a person's "
                    "decision unless they have handed it to the nightly.")
            if stop:
                return 1
        else:
            say("\nNothing new was installed, so there is nothing to rebuild.")

        if night:
            code = night.exit_code()
            return code
        code = 0
        return 0
    finally:
        # The reports are written whatever happened above, and cannot change
        # the exit status: a person reads them in the morning either way.
        #
        # Until 13 September a failure here was one indented line in the middle
        # of the log, and the triage session, finding no file, had nothing to
        # tell a failed pull from a night nobody reported anything. So a
        # failure -- a non-zero exit, a step that could not start, or an exit 0
        # that left no triage file -- now says REPORTS FAILED: at the start of
        # a line, and leaves a marker beside where the triage file would be.
        if reports:
            failed = ""
            t0 = datetime.now()
            mark = len(LOG)
            try:
                rc = run(["compile_reports.py", "--site", a.site], "what readers reported")
                if rc != 0:
                    failed = f"compile_reports.py exit {rc}: {last_words(LOG[mark:])}"
                elif not triage_written({f"{t0:%Y-%m-%d}", f"{datetime.now():%Y-%m-%d}"}):
                    failed = ("compile_reports.py exit 0, but there is no "
                              f"{REPORTS / TRIAGE_NAME.format(day=f'{t0:%Y-%m-%d}')}")
            except Exception as e:                              # noqa: BLE001
                failed = f"the reports step could not run: {e}"
            if failed:
                say(f"\nREPORTS FAILED: {failed}")
                try:
                    out = mark_reports_failed(f"{t0:%Y-%m-%d}", f"nightly-{day}.log")
                    say(f"  {out} says so for the triage session. The site is unaffected, "
                        "and the night's exit status is not changed by it.")
                except OSError as e:
                    say(f"  and the marker for the triage session could not be written: {e}")
        elif night:
            say("\nThe reader reports are not pulled on GitHub's machine. They stay on the "
                "laptop, where the morning triage pulls them.")
            night.finish(code)
        lock.unlink(missing_ok=True)
        say("\n" + "=" * 74)
        say(f"finished {datetime.now():%H:%M}, "
            f"{(datetime.now() - started).seconds // 60} min, exit {code}")
        say(cpu_line(cpu_record()))
        if machine_lows():
            say(f"the machine: {machine_lows()}")
        logs = Path("logs")
        logs.mkdir(exist_ok=True)
        (logs / f"nightly-{day}.log").write_text("\n".join(LOG) + "\n", encoding="utf-8")
        for old in sorted(logs.glob("nightly-*.log"))[:-14]:
            old.unlink()


def current_branch():
    try:
        r = child.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True)
        return (r.stdout or "").strip()
    except OSError:
        return ""


def deploy(a):
    say("\n--- publish ---")
    # --branch sends the deploy to production whatever git says, so a branch
    # checked out in this folder would be published as the site. publish.bat
    # refuses the same way.
    branch = current_branch()
    if branch != REPO_BRANCH:
        say(f"\nNOT DEPLOYED: this folder is on branch {branch or '(unknown)'}, not "
            f"{REPO_BRANCH}. A deploy publishes whatever the folder holds.")
        return False
    for attempt in range(1, 5):
        # --branch names the production branch rather than letting wrangler
        # take it from git; publish.bat says why. Four attempts, as
        # publish.bat: a timeout uploading the large files, not a refusal.
        r = child.run(["npx", "wrangler", "pages", "deploy", a.site,
                       f"--project-name={a.project}",
                       f"--branch={PRODUCTION_BRANCH}", "--commit-dirty=true"],
                      capture_output=True, shell=(sys.platform == "win32"))
        for ln in ((r.stdout or "") + (r.stderr or "")).rstrip().splitlines()[-12:]:
            say("  " + ln)
        if r.returncode == 0:
            break
        say(f"  upload attempt {attempt} of 4 failed")
    else:
        say("\nSTOPPED: the deploy failed four times. The previous version is still live.")
        return False
    time.sleep(8)
    rc = run(["check_live.py", "--gate", "--base", a.base, "--site", a.site],
             "what the live site is now serving")
    if rc == LIVE_NOT_CHECKED:
        say(f"\n{LIVE_UNREAD}")
        return False
    if rc != 0:
        say("\nDEPLOYED, BUT THE LIVE SITE IS NOT SERVING WHAT WAS BUILT.\n"
            "A previous version can be restored from the Deployments tab in Cloudflare.")
        return False
    say(f"\nLive at {a.base}")
    return True


# =============================================================================
# GitHub's machine. Nothing below runs without --runner.
# =============================================================================

def on_the_runner():
    """What --runner changes before anything else happens: a step's own output
    goes to the log file only, archive/ is there for what travels, the night
    runs below normal priority. The night and the weekly are watched
    (machine_watch); a deploy and the verdict are minutes long."""
    global QUIET
    QUIET = True
    Path("archive").mkdir(exist_ok=True)
    yield_to_runner()


# A RUNNER LOST MID-NIGHT (run 70, 12 October 2026). GitHub said "The hosted
# runner lost communication with the server", an hour into the night, with no
# log kept and nothing after the step run: what ends that way is the machine,
# not the code -- the agent that reports to GitHub starved of CPU or memory,
# or the machine killed. Two things follow on GitHub's machine only.
#
# The night yields: this process runs below normal priority, which every
# child it starts inherits on Windows, so the agent always has the CPU to
# answer GitHub. Nothing here is waiting on an interactive reader, so the
# night loses nothing it needs.
#
# And it says what the machine has, once a minute, in GitHub's log, which is
# what a lost runner leaves behind: free memory, the commit charge against
# its limit (memory and the page file together, which is what runs out),
# free disk, and the step running. Numbers only; the log is public. The
# lowest seen goes into the night's own log at the end, so a night that
# lived says how close it came.
WATCH = {"step": "", "low_mem": None, "low_commit": None, "low_disk": None}
WATCH_EVERY = 60


def yield_to_runner():
    if os.name != "nt":
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)   # BELOW_NORMAL_PRIORITY_CLASS
    except (OSError, AttributeError):
        pass


def machine_now():
    """(free memory GB, commit headroom GB, commit limit GB, free disk GB);
    None for what this machine cannot say."""
    mem = head = limit = None
    if os.name == "nt":
        try:
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong),
                            ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                            ("pagetotal", ctypes.c_ulonglong), ("pageavail", ctypes.c_ulonglong),
                            ("virt", ctypes.c_ulonglong), ("virtavail", ctypes.c_ulonglong),
                            ("ext", ctypes.c_ulonglong)]
            m = MS()
            m.len = ctypes.sizeof(MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                mem, head, limit = m.avail / 2**30, m.pageavail / 2**30, m.pagetotal / 2**30
        except (OSError, AttributeError):
            pass
    else:
        try:
            info = dict(ln.split(":", 1) for ln in Path("/proc/meminfo").read_text().splitlines())
            kb = lambda k: int(info[k].split()[0]) / 2**20
            mem, limit = kb("MemAvailable"), kb("CommitLimit")
            head = limit - kb("Committed_AS")
        except (OSError, KeyError, ValueError):
            pass
    try:
        disk = shutil.disk_usage(".").free / 2**30
    except OSError:
        disk = None
    return mem, head, limit, disk


def machine_line():
    mem, head, limit, disk = machine_now()
    for k, v in (("low_mem", mem), ("low_commit", head), ("low_disk", disk)):
        if v is not None and (WATCH[k] is None or v < WATCH[k][0]):
            WATCH[k] = (v, WATCH["step"] or "-")
    g = lambda v: "?" if v is None else f"{v:.1f}"
    return (f"[machine {datetime.now():%H:%M}] memory free {g(mem)} GB, commit headroom "
            f"{g(head)} of {g(limit)} GB, disk free {g(disk)} GB; step: {WATCH['step'] or '-'}")


# THE WATCH ENDS WITH main() (26 October 2026). It had no way to stop, and
# preflight runs main() in its own process dozens of times: every run of the
# night or the week there left a thread behind that printed a [machine ...]
# line a minute into whatever came next: 222 threads after one
# `preflight.py --code`, and over a thousand such lines in its output. One
# watch at a time now, and main() stops it however it returns (_watch_ends).
# On GitHub's machine nothing changes: the watch ran until the process ended,
# and main()'s return is that end.
WATCHING = {}


def machine_watch():
    """Start the watch: machine_line() now and every WATCH_EVERY seconds,
    until machine_unwatch()."""
    import threading

    machine_unwatch()
    # Its own clock, not time.sleep, which the checks replace to count a
    # night's waits.
    stop = threading.Event()

    def watch():
        while not stop.is_set():
            print(machine_line(), flush=True)
            stop.wait(WATCH_EVERY)
    t = threading.Thread(target=watch, name="machine-watch", daemon=True)
    WATCHING.update(stop=stop, thread=t)
    t.start()


def machine_unwatch():
    """Stop the watch machine_watch() started, if one is going."""
    stop, t = WATCHING.pop("stop", None), WATCHING.pop("thread", None)
    if stop is not None:
        stop.set()
        t.join(timeout=5)


def machine_lows():
    """The lowest the watch saw, with the step it saw it in, for the night's log."""
    out = []
    for k, name in (("low_mem", "free memory"), ("low_commit", "commit headroom"),
                    ("low_disk", "free disk")):
        if WATCH[k]:
            out.append(f"lowest {name} {WATCH[k][0]:.1f} GB, during {WATCH[k][1]}")
    return "; ".join(out)


# THE MACHINE'S PROCESSOR, AND A FIXED PROBE (19 November 2026; the refactor's
# B14). GitHub gives the night whichever machine it has, and a night's
# minutes moved with it as much as with any change of the code's, so no
# saving could be told from a faster machine. The night says the processor's
# model, how many logical CPUs it has, and how long one fixed loop of pure
# Python took (CPU_PROBE_STEPS steps, the best of CPU_PROBE_RUNS runs), once,
# in its log and in the verdict ("cpu"), which stay in the private bucket.
# Not in site/build.json: no reader needs it, and on GitHub's machine it is
# GitHub's hardware, but a build.json from anywhere else would publish that
# machine's. The loop never changes: CPU_PROBE_SUM is what it adds up to,
# and a different loop is a different probe, whose times no older night's
# can be compared with.
CPU_PROBE_STEPS = 500_000
CPU_PROBE_RUNS = 3
CPU_PROBE_SUM = 2270474384
CPU = {}


def cpu_model():
    """The processor's model as the machine names it; "" where it does not."""
    try:
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return " ".join(str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).split())
        for ln in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.lower().startswith("model name") and ":" in ln:
                return " ".join(ln.split(":", 1)[1].split())
    except (OSError, ImportError, ValueError):
        pass
    import platform
    return " ".join(platform.processor().split())


def cpu_probe(steps=CPU_PROBE_STEPS, runs=CPU_PROBE_RUNS):
    """(the best of `runs` timings of the fixed loop in milliseconds, what the
    loop adds up to). The clock is the time module's own perf_counter, imported
    here, because the checks replace this module's `time` to count a night's
    waits."""
    from time import perf_counter
    best, x = None, 0
    for _ in range(max(1, runs)):
        t = perf_counter()
        x = 0
        for i in range(steps):
            x = (x * 31 + i) & 0xFFFFFFFF
        s = perf_counter() - t
        best = s if best is None else min(best, s)
    return round(best * 1000, 1), x


def cpu_record():
    """{"model", "cpus", "probe_ms", "probe", "python"}: THE MACHINE'S
    PROCESSOR, AND A FIXED PROBE, worked out once a process."""
    if not CPU:
        import platform
        ms, total = cpu_probe()
        CPU.update(model=cpu_model() or "not named", cpus=os.cpu_count() or 0, probe_ms=ms,
                   probe=f"best of {CPU_PROBE_RUNS} runs of a fixed {CPU_PROBE_STEPS:,}-step loop"
                   + ("" if total == CPU_PROBE_SUM else ", which no longer adds up as it did"),
                   python=platform.python_version())
    return dict(CPU)


def cpu_line(rec):
    """cpu_record() as the night's log says it."""
    return (f"the machine's processor: {rec.get('model')}, {rec.get('cpus')} logical CPUs; the "
            f"fixed probe ({rec.get('probe')}) took {rec.get('probe_ms')} ms on Python "
            f"{rec.get('python')}")


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                   newline="\n")
    os.replace(tmp, path)


def changes_said(site):
    """What tonight's build wrote for the email sender, off its
    changes/current.json: how it decided "new" and for how many records; or
    that it wrote none. The verdict carries it, and warned() says when it is
    not first-seen."""
    c = load_json(Path(site) / CHANGES_CURRENT)
    if not isinstance(c, dict) or not isinstance(c.get("followable"), dict):
        return {"written": False}
    return {"written": True, "new_by": c.get("new_by"), "date": c.get("date"),
            "followable": len(c["followable"])}


def keep_first_seen():
    """The first-seen ledger tonight's build left becomes the one the next
    build reads (FIRST_SEEN). Called only where the census is written.
    Returns what to say."""
    if not FIRST_SEEN_NEXT.is_file():
        return (f"no {FIRST_SEEN_NEXT.as_posix()} was left to keep: {FIRST_SEEN.as_posix()} "
                "is as it was")
    os.replace(FIRST_SEEN_NEXT, FIRST_SEEN)
    return f"the first-seen ledger this build left is kept: {FIRST_SEEN.as_posix()}"


def keep_api_hashes():
    """The data API's hashes tonight's build left become the ones the next
    build compares with (API_HASHES). Called only where the census is
    written, beside keep_first_seen. Returns what to say."""
    if not API_HASHES_NEXT.is_file():
        return (f"no {API_HASHES_NEXT.as_posix()} was left to keep: {API_HASHES.as_posix()} "
                "is as it was")
    os.replace(API_HASHES_NEXT, API_HASHES)
    return f"the data API's hashes this build left are kept: {API_HASHES.as_posix()}"


def github(name, default=""):
    return os.environ.get(name, default)


def not_main():
    """The ref of a run on GitHub's machine that is not MAIN_REF exactly
    ("refs/heads/dev", say, or "refs/heads/Main"), NO_REF where GitHub names
    none, or "": for a run of main, and off GitHub's machine. Missing is not
    main (MAIN IS MAIN_REF EXACTLY), as the workflow's own test reads it."""
    if github("GITHUB_ACTIONS") != "true":
        return ""
    ref = github(REF_ENV)
    return "" if ref == MAIN_REF else ref or NO_REF


def off_main_line(ref):
    """What a run off main says of itself, on its page and in its log."""
    if ref == NO_REF:
        return (f"GitHub named no branch for this run ({REF_ENV} is empty), so it is not a run "
                f"of {REPO_BRANCH}: every run of a branch other than {REPO_BRANCH} is a dry "
                "run, whatever its boxes say.")
    name = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref
    return (f"This run is of {name}, not {REPO_BRANCH}"
            + (" (a branch's name is compared exactly)" if name.lower() == REPO_BRANCH else "")
            + f": every run of a branch other than {REPO_BRANCH} is a dry run, whatever its "
            "boxes say.")


def dry_by_workflow():
    """Whether the workflow says this run is a dry run (DRY_ENV), or it is a
    run of a branch other than main (not_main), on GitHub's machine: what
    makes a step that forgets --dry-run a dry run's anyway."""
    return github("GITHUB_ACTIONS") == "true" and (github(DRY_ENV) == "true" or bool(not_main()))


def gh_output(**kv):
    """Step outputs for the workflow's later steps and jobs, when there is one."""
    out = github("GITHUB_OUTPUT")
    if not out:
        return
    with open(out, "a", encoding="utf-8") as fh:
        for k, v in kv.items():
            fh.write(f"{k}={str(v).lower() if isinstance(v, bool) else v}\n")


def gh_summary(lines):
    """A few lines on the run's page on GitHub, when there is one. Public."""
    out = github("GITHUB_STEP_SUMMARY")
    if not out:
        return
    with open(out, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def gh_annotate(level, title, message):
    """A note at the top of the run's page on GitHub, when there is one: the
    first thing a person sees after "View workflow run" in GitHub's email.
    Public, like the summary."""
    if github("GITHUB_ACTIONS") != "true":
        return

    def esc(x, prop=False):
        x = str(x).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        return x.replace(":", "%3A").replace(",", "%2C") if prop else x
    print(f"::{level} title={esc(title, True)}::{esc(message)}", flush=True)


# WHY A NIGHT STOPPED, IN ONE SENTENCE (27 September 2026). GitHub's email for
# the first scheduled night listed two notes, both "Process completed with exit
# code 1", and the person could not tell from it why the night had failed: the
# day's files had come back empty. The verdict step now puts one sentence at
# the top of the run's page. The page is public, so the sentence is one of
# these, chosen by the verdict's own fields, and never a step's own words.
STEP_WHY = {
    "state-down": "the state files could not be brought down from the private bucket",
    "kit-down": "the night's data could not be brought down from the private bucket",
    "livestreams": "the livestream step failed",
    "night": "the night's own step failed",
    "preview": "the preview could not be deployed",
    "pack": "the site could not be sent to the private bucket for the publish job",
    "kit-up": "the night's data could not be sent back to the private bucket",
}

# THE NEW TERM, ON THE RUN'S PAGE (30 September 2026). The first is what an
# ordinary night says when the snapshot refused files much smaller than the
# copies installed: the one night that is right is the night a term turns
# over, and the box for it is on the nightly run by hand. The second is what
# the New term run says when it was also ticked as a dry run, which it will not
# be. preflight holds both to the box's name in nightly.yml.
NEW_TERM_BOX = "New term"
# The gate's first reason (THE GATE, above): a New term run waits for approval
# whatever else is true of it, because the person decided on 30 September 2026
# that the switch to a new term keeps their approval after ordinary nights
# stop needing it (the note above the box in nightly.yml).
REVIEW_NEW_TERM = (f"a {NEW_TERM_BOX} run, and the switch to a new term always waits for "
                   "approval")
# "OR A NEW SESSION YEAR" (5 October 2026): a term's second January shrinks
# LSRs.txt to the new year's few requests and meets the same rule, and the
# same box answers it. A new TERM is no longer seen by size at all: the
# snapshot reads the files' years (NEW_TERM_TURN, below).
NEW_TERM_HINT = (f"The General Court's files are much smaller: a new term, or a new session "
                 f"year? Run the nightly by hand with {NEW_TERM_BOX} ticked.")
# What an ordinary night says when the snapshot refused files that name a
# newer term than the installed ones (snapshot_gencourt.judge, "turned"),
# whatever their size. The person decided on 5 October 2026 that the switch
# is the first night the files show the new term, even if Organization Day
# brings only resolutions, and that it keeps their approval.
NEW_TERM_TURN = (f"The General Court's files show a new term, which only a run by hand with "
                 f"{NEW_TERM_BOX} ticked may take, once the term being left is frozen "
                 "(python3 src/lib/freeze_term.py --session, sent with seed-kit).")
# ... and when tonight's roster is another House's and the installed term's own
# roster is not frozen (snapshot_gencourt.roster_moved, the review of 5
# October 2026): Organization Day can seat the next House before the files
# show the next term, and the term's members are named from its frozen
# roster. No box takes it; a freeze lets the next night take it.
NEW_TERM_ROSTER = ("The General Court's roster is a new House, and the term the site holds has "
                   "no frozen roster of its own to name its members by, so nothing was "
                   "installed. Freeze it (python3 src/lib/freeze_term.py --session, sent with seed-kit, while "
                   "the installed roster is still the term's) and the next night takes the files.")
# The other boxes that run needs, by the words each one starts with on GitHub's
# "Run workflow" form: a run by hand has Dry run ticked and the fetch unticked
# unless a person changes them, and the hint alone named neither. preflight
# holds each to its box in the workflow.
DRY_BOX = "Dry run"
FETCH_BOX = "Take the day's data"
WEEKLY_FETCH_BOX = "Take the rosters and study committees"
NEW_TERM_HOW = (f'That run also needs "{FETCH_BOX}" ticked and {DRY_BOX} unticked, and what it '
                "builds waits for approval: nothing it accepts is kept until that build is "
                "published.")
NEW_TERM_AGAIN = (f'Run the nightly by hand again with {NEW_TERM_BOX} and "{FETCH_BOX}" ticked '
                  f"and {DRY_BOX} unticked.")
NEW_TERM_DRY = (f"{NEW_TERM_BOX} was ticked with {DRY_BOX}, so nothing was fetched or built: the "
                "switch to a new term is a run that may publish, and it waits for approval. "
                + NEW_TERM_AGAIN)
NEW_TERM_NO_FETCH = (f'{NEW_TERM_BOX} was ticked without "{FETCH_BOX}", so nothing was fetched or '
                     "built: the switch to a new term is the run that takes the General Court's "
                     "smaller files. " + NEW_TERM_AGAIN)
# A run of a branch other than main is a dry run whatever its boxes say (7
# October 2026, MAIN_REF), so a New term run there is refused as one ticked
# with Dry run is, and its page says that the branch, not a box, stopped it.
# GitHub's "Run workflow" form chooses the branch under "Use workflow from".
NEW_TERM_NOT_MAIN = (f"{NEW_TERM_BOX} was ticked on a run of a branch other than {REPO_BRANCH}, "
                     "which is a dry run whatever its boxes say, so nothing was fetched or built: "
                     "the switch to a new term is a run that may publish, and only a run of "
                     f"{REPO_BRANCH} may. Run the nightly by hand from {REPO_BRANCH} (\"Use "
                     f"workflow from\") with {NEW_TERM_BOX} and \"{FETCH_BOX}\" ticked and "
                     f"{DRY_BOX} unticked.")
# What a New term run's verdict records when its other boxes stopped it.
REFUSED_DRY = "ticked with Dry run"
REFUSED_NO_FETCH = "ticked without the fetch"
# ... or its branch.
REFUSED_NOT_MAIN = "ticked on a branch other than main"
# ... and when the term it would leave is not frozen as installed: it stops
# before any request (new_term_ready).
REFUSED_FREEZE = "stopped before any request: the term it would leave is not frozen as installed"
NEW_TERM_FREEZE = (f"{NEW_TERM_BOX} was ticked, and the term the installed files hold is not "
                   "frozen as they are, so nothing was asked for: installing a new term would "
                   "lose what of the old one is not frozen. Freeze it (python3 src/lib/freeze_term.py --session, "
                   f"sent with seed-kit) and run the nightly by hand with {NEW_TERM_BOX} ticked "
                   "again.")
# Each refusal's sentence, on the run's page and in its log.
NEW_TERM_REFUSED = {REFUSED_DRY: NEW_TERM_DRY, REFUSED_NO_FETCH: NEW_TERM_NO_FETCH,
                    REFUSED_NOT_MAIN: NEW_TERM_NOT_MAIN, REFUSED_FREEZE: NEW_TERM_FREEZE}
# The weekly job's own sentences: it has no Dry run box and publishes nothing.
WEEKLY_NEW_TERM_HINT = ("The General Court's committee lists are much smaller: a new term? Run "
                        f'the weekly by hand with {NEW_TERM_BOX} and "{WEEKLY_FETCH_BOX}" ticked.')
WEEKLY_NEW_TERM_NO_FETCH = (f'{NEW_TERM_BOX} was ticked without "{WEEKLY_FETCH_BOX}", so nothing '
                            "was taken. Run the weekly by hand again with both ticked.")
# ... and, since 7 October 2026, a New term week of a branch other than main,
# which is a dry run and keeps nothing it takes; or one told --dry-run by
# hand, which the workflow never does on main.
WEEKLY_NEW_TERM_NOT_MAIN = (f"{NEW_TERM_BOX} was ticked on a run of a branch other than "
                            f"{REPO_BRANCH}, which is a dry run and keeps nothing it takes, so "
                            f"nothing was taken. Run the weekly by hand from {REPO_BRANCH} (\"Use "
                            f"workflow from\") with {NEW_TERM_BOX} and \"{WEEKLY_FETCH_BOX}\" "
                            "ticked.")
WEEKLY_NEW_TERM_DRY = (f"{NEW_TERM_BOX} was ticked on a dry run, which keeps nothing it takes, so "
                       f"nothing was taken. Run the weekly by hand from {REPO_BRANCH} with "
                       f"{NEW_TERM_BOX} and \"{WEEKLY_FETCH_BOX}\" ticked.")
WEEKLY_NEW_TERM_REFUSED = {REFUSED_NO_FETCH: WEEKLY_NEW_TERM_NO_FETCH,
                           REFUSED_NOT_MAIN: WEEKLY_NEW_TERM_NOT_MAIN,
                           REFUSED_DRY: WEEKLY_NEW_TERM_DRY}

# What take_views and take_json say of a result kept out for being much smaller
# than the copy installed -- and of nothing else they keep out.
KEPT_SMALLER = re.compile(r"^not taken: [\d,]+(?: rows)? against [\d,]+ installed$")


def kept_smaller(results):
    """Whether any of these fetch results was kept out for being much smaller."""
    return any(KEPT_SMALLER.match(str(r)) for r in (results or {}).values())


def plain_why(v, weekly=False):
    """The one sentence a run's page leads with when it was not clean."""
    failed = [k for k, r in (v.get("steps") or {}).items()
              if r not in ("success", "skipped", "")]
    first = next((k for k in failed if k in STEP_WHY and k != "night"), "")
    step = STEP_WHY.get(first, "")
    new_term = v.get("new_term") if isinstance(v.get("new_term"), dict) else {}
    if weekly:
        if new_term.get("refused"):
            return WEEKLY_NEW_TERM_REFUSED.get(new_term["refused"], WEEKLY_NEW_TERM_NO_FETCH)
        # The members who have left are a merge: one that came back smaller
        # is a failed fetch in any week, and says nothing about a term.
        if not step and kept_smaller({k: r for k, r in (v.get("results") or {}).items()
                                      if k != "former_members"}):
            return (WEEKLY_NEW_TERM_HINT + " If no term has begun, a fetch came back cut "
                    "short: the lists installed were kept, and next week asks again.")
        return ("The weekly job did not finish cleanly"
                + (f": {step}." if step else "; its summary lists what fell short."))
    fetch = str(v.get("fetch") or "")
    # A night whose files came from the database installed them: the export's
    # failure is its warning, not why it was not clean.
    if from_db(v) and fetch.startswith(("empty", "dropped")):
        fetch = "installed"
    if new_term.get("refused"):
        why = NEW_TERM_REFUSED.get(new_term["refused"], NEW_TERM_DRY)
    elif v.get("preflight") == "failed":
        # Beside the night (CHECKS_JOB) a failure stops nothing but the publish.
        why = (checks_why(v["checks"]) if isinstance(v.get("checks"), dict)
               else "The code checks failed, so nothing was fetched or built.")
    elif fetch == "refused":
        why = ("The General Court refused a request. Nothing more was asked, and "
               "every fetch waits until a person clears the refusal.")
    elif fetch.startswith("dropped"):
        why = (DROPPED[0].upper() + DROPPED[1:] + ", so nothing was installed or built."
               + db_tried(v) + " It is asked again tomorrow night.")
    elif fetch.startswith("empty"):
        # Some or all: at 02:04 on 20 September two of the fourteen came back
        # 3 bytes long, at 06:33 on 27 September thirteen.
        m = re.search(r"(\d+) of (\d+)", fetch)
        some = m and m.group(1) != m.group(2)
        tries = int(v.get("fetch_tries") or 1)
        why = ((f"{m.group(1)} of the General Court's {m.group(2)} daily files"
                if some else "The General Court's daily files")
               + " came back empty"
               + (f" on each of {tries} tries, {EMPTY_WAIT} minutes apart" if tries > 1 else "")
               + ", so nothing was installed or built."
               + (f' Their data page said{page_try(v)}: "{v["data_page_said"]}"'
                  if v.get("data_page_said") else "")
               + db_tried(v))
    elif fetch.startswith("turned"):
        # The files name a newer term than the installed ones: never taken on
        # a night nobody started, whatever their size (5 October 2026).
        why = (NEW_TERM_TURN + " " + NEW_TERM_HOW + unpublished_note(v)
               + " The site still serves the last term's files as they were installed.")
    elif fetch.startswith("roster"):
        # Organization Day's roster before the term's own is frozen (the
        # review of 5 October 2026): no box answers it, a freeze does.
        why = (NEW_TERM_ROSTER + unpublished_note(v)
               + " The site still serves the files as they were installed.")
    elif fetch.startswith("smaller"):
        # The shrink rule, which is right on every night but the one a term
        # turns over -- and that night is a person's to call.
        why = (NEW_TERM_HINT + " " + NEW_TERM_HOW + unpublished_note(v)
               + " If no term has begun, a file came back cut short: "
               "nothing was installed or built, and the next night asks again.")
    elif fetch.startswith("deferred"):
        why = ("The day's files were not asked for: a refusal on file or another "
               "fetch was in the way.")
    elif fetch.startswith("did not complete"):
        why = ("Not all of the General Court's daily files arrived, so nothing was "
               "installed or built." + db_tried(v))
    elif v.get("build") and v["build"] != "passed":
        why = "The build failed."
    elif v.get("check_site") and v["check_site"] != "passed":
        why = "The built site failed its checks."
    elif kept_smaller(v.get("study_meetings")):
        why = ("The study committees' meetings came back from the General Court's database "
               "much smaller, and were not taken. " + NEW_TERM_HINT + " " + NEW_TERM_HOW)
    elif step:
        # The state and the kit come down before the night; the rest after it.
        why = (f"The night could not start: {step}." if first in ("state-down", "kit-down")
               else f"The night ran, but {step}.")
    elif str(v.get("gates") or "").startswith("blocked:") and \
            re.search(r"\d{4}-\d{4} fell from", v["gates"]):
        # A term other than the newest has lost bills (terms_fell): never a
        # new term's doing, so no box answers it.
        why = ("The site was built, but a finished term has fewer bills than the last good "
               "night's build had, and no run may publish that, New term or not: "
               + "; ".join(re.findall(r"\d{4}-\d{4} fell from [\d,]+ to [\d,]+", v["gates"]))
               + ". The term's frozen inputs and its build are the place to look.")
    elif str(v.get("gates") or "").startswith("blocked:") and "fell from" in v["gates"]:
        # The census gates: a build that counts far less than the last good
        # night's. Wrong on the one night a term turns over, as the shrink
        # rule is, and the same box answers it.
        why = ("The site was built, but it counts far less than the last good night's did. "
               + NEW_TERM_HINT + " " + NEW_TERM_HOW + unpublished_note(v)
               + " If no term has begun, something upstream failed, and the night's checks "
               "kept the build from production.")
    elif v.get("blocking"):
        why = "The site was built, but the night's checks kept it from production."
    elif study_missed(v):
        # Asked for, and not taken. This night's page used to say it had
        # "stopped before it recorded what it did", of a night that had
        # installed the day's files and built the site.
        why = ("The day's files were installed and the site was built, but the study "
               "committees' meetings could not be taken from the General Court's database.")
    else:
        why = "The night stopped before it recorded what it did."
    return why + " Nothing was published."


def from_db(v):
    """Whether this verdict's day files were installed from the database."""
    return isinstance(v.get("day_files"), dict) and v["day_files"].get("source") == DB_SOURCE


def study_held(v):
    """Whether the night left the study committees' views unasked because a
    hold on the SQL host stood (take_views)."""
    got = v.get("study_meetings")
    return isinstance(got, dict) and any(r == STUDY_HELD for r in got.values())


def study_missed(v):
    """Whether a study committees' view was asked for and not taken."""
    got = v.get("study_meetings")
    return isinstance(got, dict) and any(
        r not in STUDY_UNASKED and not str(r).startswith("installed") for r in got.values())


def study_not_again(v):
    """Whether the night left the study committees' views unasked because the
    database had not given the day's files earlier that night (take_views)."""
    got = v.get("study_meetings")
    return isinstance(got, dict) and any(r == STUDY_NOT_AGAIN for r in got.values())


def sql_hold_said():
    """The hold on the SQL host, in probe_db's own sentence: when, how many
    times in a row, until when. Its words are this project's and none of the
    server's, so it is fit for the run's page."""
    import probe_db
    d = probe_db.hold_standing() or probe_db.hold_record()
    if isinstance(d, dict) and d.get("held"):
        return probe_db.hold_sentence(d)
    return "a hold on the General Court's database was on file"


def db_nights_of(v):
    """How many nights in a row the day's files had come from the database, by
    an earlier night's verdict; 0 when it says nothing of it."""
    if not isinstance(v, dict) or v.get("kind") != "nightly":
        return 0
    try:
        return max(0, int(v.get("db_nights") or 0))
    except (TypeError, ValueError):
        return 0


def db_stopped_of(v):
    """How many nights the fallback had been stopped by its own checks since
    the installed files last moved, by an earlier night's verdict; 0 when it
    says nothing of it."""
    if not isinstance(v, dict) or v.get("kind") != "nightly":
        return 0
    try:
        return max(0, int(v.get("db_stopped") or 0))
    except (TypeError, ValueError):
        return 0


def db_stopped_day_of(v):
    """The day of the last night counted in db_stopped_of(v), or ""."""
    if not isinstance(v, dict) or v.get("kind") != "nightly":
        return ""
    return str(v.get("db_stopped_day") or "")


def stops_wider_of(df):
    """(how many checks stopped a night, how many of them on a ceiling that is
    wider the older the installed files are), from a verdict's day_files:
    dayfiles_from_db.judge()'s "stops" and "wider"."""
    n = len(df["stops"]) if isinstance(df.get("stops"), list) else 0
    try:
        return n, max(0, min(n, int(df.get("stops_wider") or 0)))
    except (TypeError, ValueError):
        return n, 0


# What a stopped night's page, and the error of the second such night, say of
# the nights to come. It was one sentence: "the same check stops the fallback
# every night until the export returns or a person decides". That is true of
# a check on what the installed files hold, which do not move. It is false of
# a ceiling on a night's work, which dayfiles_from_db.py widens with every
# night the installed files are behind (SPAN, through nights_since): 1,631
# new docket rows over two days stopped a night whose installed files were
# two nights old, and the same views were installed the night after, by a
# page that had said they could not be.
STOPPED_UNTIL = ("the same check stops the fallback every night until the export returns or a "
                 "person decides")
STOPPED_WIDER = ("what stopped it is a ceiling on a night's work, which is wider the more nights "
                 "old those files are: a later night may let the same files by with nobody "
                 "deciding, and its page will say so")


def stopped_next(df):
    """What a night its checks stopped says of the nights after it, by which
    kind of check stopped it (stops_wider_of)."""
    n, wider = stops_wider_of(df)
    if n and wider == n:
        return "and " + STOPPED_WIDER
    if wider:
        return (f"so {STOPPED_UNTIL} -- {wider} of the {n} aside, a ceiling on a night's work "
                "that is wider the more nights old those files are")
    return "so " + STOPPED_UNTIL


def db_tried(v):
    """" The night then turned to the General Court's database, and ..." for a
    night the database was turned to and installed nothing, or "": after which
    try of the export (since 2 October 2026 the first, and the export may have
    been asked again afterwards), what the database did (DB_WHY), and, when
    what it gave looked wrong, that the export was not asked again. A night
    its checks stopped says more: how many did and where they are named,
    before that sentence; and after it that the site is as it was, and what
    the next night will do -- the same check stops it, or, where what stopped
    it is a ceiling that widens, may not (stopped_next) -- and none of what
    they named, which is the General Court's words. Sentences of this file's
    own, fit for the public run page."""
    df = v.get("day_files") if isinstance(v.get("day_files"), dict) else {}
    code = str(df.get("why_code") or "")
    why = DB_WHY.get(code)
    if not why or df.get("source") == DB_SOURCE:
        return ""
    tries = int(v.get("fetch_tries") or 1)
    after = int(df.get("after_try") or tries)
    when = (" The night then turned to" if after >= tries else
            " After the first empty try the night turned to" if after == 1 else
            f" After {after} empty tries the night turned to")
    said = f"{when} the General Court's database, and {why}."
    if code == "guard":
        n = stops_wider_of(df)[0]
        said += ((f" {n} checks stopped it, each" if n > 1 else " One check stopped it,")
                 + " named in the night's verdict (day_files, stops) and in its log.")
    if db_looked_wrong(v):
        said += (" The export was not asked again tonight, so that what looked wrong by one "
                 "route could not be installed by the other.")
    if code == "guard":
        # "Until the export returns" is a later night's export: tonight's is
        # not asked again, and every night asks it before the database.
        row = db_stopped_of(v)
        said += (" The site still serves the last build published. The files tonight's were "
                 f"compared with have not moved, {stopped_next(df)}."
                 + (f" Its checks have now stopped the fallback on {row} nights since those "
                    "files last moved." if row > 1 else ""))
    return said


def page_try(v):
    """", on try 1 of 6", for the data page's words on a night that asked more
    than once: the page is asked again on every try, and the first error it
    reported is the one kept."""
    tries, at = int(v.get("fetch_tries") or 1), int(v.get("data_page_try") or 0)
    return f", on try {at} of {tries}" if tries > 1 and at else ""


def unpublished_note(v):
    """" The New term run of <day> was not published, ..." when the verdict
    carries one (unpublished_new_term), or "". The run's page is public: the
    day is one of this project's own, and is checked to be a date."""
    was = v.get("new_term_unpublished") if isinstance(v.get("new_term_unpublished"), dict) else {}
    day = str(was.get("day") or "")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
        return ""
    return (f" The {NEW_TERM_BOX} run of {day} was not published, so nothing it accepted "
            "was kept.")


def unpublished_new_term(prev, census):
    """{"day", "run_id"} of a New term run that built the switch and was never
    published, or None: from the verdict of the night before (which carries an
    earlier one forward) and the census, which names the run whose counts it
    holds -- and a New term run's are written there only by its publish."""
    if not isinstance(prev, dict):
        return None
    was = prev.get("new_term_unpublished")
    was = was if isinstance(was, dict) else None
    if (prev.get("asked") or {}).get("new_term") and prev.get("built"):
        was = {"day": str(prev.get("day") or ""), "run_id": str(prev.get("run_id") or "")}
    if not was:
        return None
    c = census if isinstance(census, dict) else {}
    if c.get("new_term") and was.get("run_id") and str(c.get("run_id") or "") == was["run_id"]:
        return None
    return was


# THE DAY'S FILES ARE SOMETIMES HALF WRITTEN IN THE EARLY MORNING (28 September
# 2026). The first two scheduled nights on GitHub failed on them: at 06:33 UTC
# on the 27th all thirteen under dynamicdatadump/ came back 3 bytes long, and
# at 08:42 UTC on the 28th eight of them, in no order a rewrite in progress
# would leave. The laptop's snapshots had met it once, two files at 02:04 EDT on
# 20 September, and got whole files at 02:32 and 03:45 on other nights and at
# every run after 7 a.m. So no hour is safe on the evidence, and moving the
# schedule from 06:17 to 08:17 UTC, on one night's evidence, did not fix it.
# The night asks again instead: a snapshot that comes back with empty files
# and nothing else wrong is run again, whole, every EMPTY_WAIT minutes, up to
# EMPTY_TRIES times -- at most 84 requests over two and a half hours, each
# try one complete pass, so the files installed are still all from one moment.
# Since 2 October 2026 that wait is no longer the first answer to an empty
# export, and a scheduled night makes one such wait at most: DB_AFTER_TRIES
# and TRIES_AFTER_DB, below. Only the New term run still asks all six times.
EMPTY_TRIES = 6
EMPTY_WAIT = 30         # minutes

# THE DATABASE FIRST, AND NO LONG WAIT AFTER IT EITHER (2 October 2026).
# How many times the export is asked before an empty one sends the night to
# the database (from_database): once. As first written, on 1 October, it was
# EMPTY_TRIES: the database was asked only when the sixth try was empty, two
# and a half hours in. But on 27 and 28 September and 1 October the export
# came back empty on every try those nights made, and the person's reading
# of them is that asking again "tends to not work even if you try half an
# hour apart". On 2 October they decided, in their words: "I don't think
# retrying the export being empty is worth doing 5 times", "if the backup
# method works to fill in all the same information as the export, we should
# use that much quicker", and the system is not to "unnecessarily wait for
# 2.5 hours every time". So an export that is empty with nothing else wrong
# goes to the database at once, under the same lock and on every condition
# from_database() keeps. Putting EMPTY_TRIES here is the night of 1 October
# again, and preflight holds this to 1.
#
# TRIES_AFTER_DB is what is left for a night the database could not be used
# -- a hold on file, a connection or a query that fails, a view cut short,
# the night's own step failing, no installed files: how many MORE times the
# export is asked, EMPTY_WAIT minutes apart. The first version of this order
# kept all five, so every night that host failed or stood held (probe_db's
# hold is 20 to 164 hours) was the night of 1 October unchanged: 150 minutes
# and five more passes at the web server, for tries the person had just said
# were not worth making. They did not say what an unusable database should
# cost, so ONE is this file's reading and not their word, and a hedge rather
# than a finding: a file caught half written may be whole half an hour on,
# and a night with neither source loses half an hour finding out. 0 ends
# such a night at once. Whatever it is, the database is not asked a second
# time, and a try that arrives whole is installed.
#
# A New term run is the one night that still asks EMPTY_TRIES times: it never
# asks the database, a person started it, and a new term's files come from
# the export or from nowhere.
#
# THE EXPORT IS STILL ASKED FIRST, every night, whatever this says: 0 is 1.
# The person also said that if the export stays this unreliable all year "we
# may end up just making the backup method the primary update method". That
# is not this setting and is not built. The database rebuilds seven of the
# fourteen files; Members.txt, the six lookups, the page's own "Error
# Generating" and the archive's history of the website's files come only
# from asking the website; a new session year and a new term reach the
# installed files only through an export; and from_database()'s guards
# compare with the installed files, which after a run of database nights are
# the database's own. A night that never asked the export would need an
# answer to each. It is a person's decision, and a piece of work of its own.
DB_AFTER_TRIES = 1
TRIES_AFTER_DB = 1

# WHEN THE DATABASE'S FILES LOOKED WRONG, THE EXPORT IS NOT ASKED AGAIN THAT
# NIGHT (2 October 2026). These two of DB_WHY's reasons are the ones where the
# database answered whole and what it gave was refused: a guard stopped
# (dayfiles_from_db.judge), or the rebuilt files were much smaller than the
# copies installed. Every other reason is the database not being reachable,
# or not answering whole, and says nothing about the record, so the export is
# tried again. These two say the record itself may be wrong tonight -- a term
# turning over, the General Court part-way through a change of its own -- and
# the export is written from the same record. A later try that arrived whole
# would be installed on the export's own checks, which are coarser: it must
# not be empty and not much smaller, where the guards count a single bill
# missing from the docket. So nothing is installed, the night is not clean,
# its page says what the database's files failed on, and a person reads that
# before the next night asks the export again. It costs a day when the guard
# was wrong and the export would have been right; the other mistake would
# publish what the night's own checks had just refused.
#
# WHAT IS NOT "LOOKED WRONG", now that the guards read what a row says and
# name what they let by (dayfiles_from_db.judge's "stops" and "told"). Only a
# stop is: one check that fires, on any of the seven files, and the night is
# "guard". Rows counted under a ceiling and named ("told") are a night that
# installs, with a warning that says how many: the checks passed. And "short"
# stays with the reasons the database could not be used, though it now also
# means a view that could not be read -- written in another encoding, begun
# with a byte-order mark, a line not as wide as the view: the rebuild stopped
# before any guard saw a row, so nothing has been said of the record, and it
# is how the view travelled that failed. The export is asked once more.
DB_LOOKED_WRONG = ("guard", "shrink")
# The line that ends such a night's "tried".
EXPORT_NOT_AGAIN = ("the export: not asked again tonight, because what the database gave "
                    "looked wrong beside the installed files")


def db_looked_wrong(v):
    """Whether the database was asked tonight and what it gave was refused
    (DB_LOOKED_WRONG), rather than not reached or not whole."""
    df = v.get("day_files") if isinstance(v.get("day_files"), dict) else {}
    return df.get("source") != DB_SOURCE and df.get("why_code") in DB_LOOKED_WRONG


def db_asked_in_vain(v):
    """Whether the database was asked for the day's files tonight and gave
    nothing the night could use (DB_ASKED): it is asked for nothing more."""
    df = v.get("day_files") if isinstance(v.get("day_files"), dict) else {}
    return df.get("source") != DB_SOURCE and df.get("why_code") in DB_ASKED


def on_tries(n):
    """" on 6 tries", or "" for the one try an empty export now gets before
    the database is asked."""
    return f" on {n} tries" if n > 1 else ""


def tried_lines(v):
    """The run's page, on a night more than one thing was asked for the day's
    files: each, in the order it was asked, with how it ended (the verdict's
    "tried"). Every line is this file's own words."""
    tried = [str(t) for t in (v.get("tried") or [])]
    if len(tried) < 2:
        return []
    return (["- what was asked for the day's files, in order:"]
            + [f"  {i}. {t}" for i, t in enumerate(tried, 1)])


def page_quote(said):
    """The General Court's own words about a failed rebuild, fit for the public
    run page: only a message that starts "Error Generating", only letters,
    digits and ordinary punctuation, and only its first sentence."""
    s = re.sub(r"\s+", " ", re.sub(r"[^A-Za-z0-9 .,:;'()/-]", " ", said or "")).strip()
    m = re.match(r"(Error Generating .{1,120}?\.)(?:\s|$)", s)
    return m.group(1) if m else ""


def snapshot_day(archive, since=None):
    """The folder a snapshot wrote in. snapshot_gencourt.py names it for the
    day it STARTED, and this reads it when it has finished: a run started
    before midnight and read after it used to be looked for under the new
    day, and "left no record". since is the moment just before the snapshot
    was started; the folder is that day's, or the next day's if midnight fell
    in between, whichever holds a manifest written since. Without since, today's."""
    root = Path(archive) / "snapshots"
    if since is None:
        return root / f"{datetime.now():%Y-%m-%d}"
    from datetime import timedelta
    for d in (since, since + timedelta(days=1)):
        man = root / f"{d:%Y-%m-%d}" / "manifest.json"
        try:
            if man.stat().st_mtime >= since.timestamp() - 2:
                return man.parent
        except OSError:
            continue
    return root / f"{since:%Y-%m-%d}"


def data_page(archive, since=None):
    """What the snapshot says the Dynamic Data Files page reported about its
    rebuild, as page_quote() gives it, or "" when it reported nothing wrong.
    With since, only a page asked since then: an earlier run's page.json, which
    comes down with the kit, does not speak for this one."""
    f = snapshot_day(archive, since) / "page.json"
    try:
        if since is not None and f.stat().st_mtime < since.timestamp() - 2:
            return ""
    except OSError:
        return ""
    page = load_json(f)
    return page_quote(page.get("said")) if isinstance(page, dict) and page.get("status") == "error" else ""


def shrink_sizes(small):
    """"Docket.txt 900 bytes against 90,000 (-99%)" for each file the snapshot
    recorded as much smaller: the run's page gave the names alone, and a
    person approving a New term run could not tell a new term's Docket from a
    file cut short -- the General Court's files are sometimes half written in
    the early morning."""
    out = []
    for x in small or []:
        if not isinstance(x, dict):
            continue
        now, was = x.get("bytes"), x.get("installed_bytes")
        if isinstance(now, int) and isinstance(was, int) and was:
            out.append(f"{x.get('name')} {now:,} bytes against {was:,} ({(now - was) / was:+.0%})")
        else:
            out.append(str(x.get("name")))
    return out


def not_empty_file(err):
    """Whether a snapshot's "not a data file (N bytes)" is of a body too big
    to be an empty file (EMPTY_BYTES): a page of some kind. One that gives no
    size is not known to be empty either."""
    m = re.search(r"not a data file \(([\d,]+) bytes\)", str(err))
    return not m or int(m.group(1).replace(",", "")) >= EMPTY_BYTES


def fetch_status(rc, archive, since=None):
    """The day's files as the verdict records them. A failed snapshot is told
    apart by its own manifest: the first scheduled night, 27 September 2026,
    met the General Court's daily files 3 bytes long, and its verdict said only
    "did not complete (exit 1)".

    Every file arriving and none installed is the shrink rule: its record,
    snapshots/<day>/install.json, names the files much smaller than the copies
    installed, and the verdict says "smaller" -- a new term, or a file cut
    short -- rather than "did not complete"."""
    if rc in (0, 2):
        return {0: "installed", 2: "refused"}[rc]
    day = snapshot_day(archive, since)
    man = load_json(day / "manifest.json")
    errs = [x["error"] for x in (man.values() if isinstance(man, dict) else [])
            if isinstance(x, dict) and x.get("error")]
    if errs and all("not a data file" in e for e in errs):
        # EMPTY IS A FILE WITH NOTHING IN IT, AND NOT A WEB PAGE (2 October
        # 2026). The snapshot says "not a data file" of two things: a body
        # under its MIN_BYTES, which is the 3-byte file of the failed nights,
        # and a body of any size that opens as HTML. "empty" is what sends
        # the night to the database and then on to the bill requests and the
        # calendar list; a page where a file should be is not known to be
        # that, and may be a refusal in words refusal.py does not know yet.
        # So it is "did not complete": nothing more is asked, by any door.
        pages = [e for e in errs if not_empty_file(e)]
        if pages:
            return (f"did not complete (exit {rc}): {len(pages)} of {len(man)} files came "
                    "back as something that is neither data nor an empty file")
        return f"empty: {len(errs)} of {len(man)} files came back with no data in them"
    rec = load_json(day / INSTALL_RECORD)
    # A NEW TERM, BY ITS YEARS (5 October 2026): before the size, because a
    # turn need not shrink anything, and one that does is still a turn.
    turned = rec.get("turned") if isinstance(rec, dict) and not rec.get("installed") else None
    if isinstance(turned, dict) and turned.get("to"):
        return (f"turned: {', '.join(turned.get('files') or []) or 'the files'} name "
                f"{turned['to']}, and the installed files {turned.get('from') or '?'}, so none "
                "was installed"
                + (": the term they would leave is not frozen as installed"
                   if rec.get("refused") == "freeze" else ""))
    # A NEW ROSTER BEFORE THE TERM'S OWN IS FROZEN (the review of 5 October
    # 2026; snapshot_gencourt.roster_moved): nothing installed, whatever else
    # tonight's files hold.
    roster = rec.get("roster") if isinstance(rec, dict) and not rec.get("installed") else None
    if isinstance(roster, dict) and rec.get("refused") == "roster":
        return (f"roster: legislators.txt is another roster, {roster.get('moved', '?')} against "
                f"the {roster.get('installed', '?')} members installed gone from it or past the "
                "seats there are, and "
                f"{roster.get('term') or 'the term'}'s own roster is not frozen, so none was "
                "installed")
    small = rec.get("shrunk") if isinstance(rec, dict) and not rec.get("installed") else None
    if small and isinstance(small, list):
        # Not a file whose installed copy was a finished term's frozen one:
        # that one was let through (snapshot_gencourt.frozen_copy).
        freed = {x.get("name") for x in (rec.get("released") or []) if isinstance(x, dict)}
        small = [x for x in small if not isinstance(x, dict) or x.get("name") not in freed]
    if small and isinstance(small, list):
        names = shrink_sizes(small)
        return (f"smaller: {len(names)} of the files much smaller than the copies installed "
                f"({'; '.join(names[:4])}{' ...' if len(names) > 4 else ''}), so none was installed")
    return f"did not complete (exit {rc})"


def shrink_accepted(archive, since=None):
    """What the New term run's --allow-shrink let in tonight, from the
    snapshot's own record: the files much smaller than the copies they
    replaced, each with its size and how far it fell, or that none was."""
    rec = load_json(snapshot_day(archive, since) / INSTALL_RECORD)
    small = rec.get("shrunk") if isinstance(rec, dict) else None
    names = shrink_sizes(small)
    if not isinstance(rec, dict):
        return "the snapshot left no record of what it installed"
    turned = rec.get("turned") if isinstance(rec.get("turned"), dict) else None
    return ((f"accepted {len(names)} much smaller than the copies installed: {'; '.join(names)}"
             if names else "none of the files was much smaller")
            + (f"; the new term taken, {turned.get('from')} to {turned.get('to')}"
               if turned and turned.get("to") else ""))


def released_tonight(archive, since=None):
    """[[file, term]] the night's snapshot installed though much smaller,
    because the copy each replaced was that finished term's frozen one; []
    when it installed nothing."""
    rec = load_json(snapshot_day(archive, since) / INSTALL_RECORD)
    if not isinstance(rec, dict) or not rec.get("installed"):
        return []
    return [[str(x.get("name")), str(x.get("term"))] for x in rec.get("released") or []
            if isinstance(x, dict) and x.get("name")]


def new_term_ready(root="."):
    """(ok, sentence): whether a New term run may ask for tonight's files.

    Only where the installed files are in the LAST session of their term is
    the run's turn a new term, and then that term must be frozen as
    installed (freeze_term.ready: its docket and roll calls byte for byte,
    its views under db/term/). Before that the run can only be taking a new
    session year, which loses nothing and needs no freeze; files that name a
    new term would still be refused by the snapshot unless the term were
    frozen.

    THE LAST SESSION, NOT A DOCKET OF TWO YEARS (the review of 5 October
    2026). This asked whether the docket held both years of its term, and it
    does from the November of the first: 3,498 of today's 2026 rows are dated
    in 2025, the first 328 on 7 November 2025. So in a term's second January,
    when RollCallSummary.txt -- one session year -- meets its first vote of
    the new year and shrinks past the 30% rule, the box every scheduled night
    pointed to would have stopped for a freeze of an unfinished term. The
    files are in the last session when LSRs.txt and RollCallSummary.txt,
    which each hold one session year, both name the term's second year and
    nothing else: 2026 on 2 December 2026, 2027 in January 2028."""
    import freeze_term
    import proceedings as P
    import snapshot_gencourt as SG
    term = P.session_term(root)
    docket = Path(root) / "Docket.txt"
    years = SG.years_in(docket.read_bytes(), "Docket.txt") if docket.exists() else set()
    second = max(freeze_term.term_years(term)) if term else ""
    last = {}
    for name in ("LSRs.txt", "RollCallSummary.txt"):
        p = Path(root) / name
        last[name] = SG.years_in(p.read_bytes(), name) if p.exists() else set()
    if not term or not freeze_term.term_years(term) <= years or \
            any(ys != {second} for ys in last.values()):
        return True, ("the installed files are not in the last session of "
                      + (term or "a term") + " (LSRs.txt "
                      + (", ".join(sorted(last["LSRs.txt"])) or "no year")
                      + ", RollCallSummary.txt "
                      + (", ".join(sorted(last["RollCallSummary.txt"])) or "no year")
                      + "): a new session year needs no freeze, and the snapshot still refuses "
                        "a new term's files unless the term they leave is frozen")
    return freeze_term.ready(Path(root), term)


def installed_day(archive, docket):
    """Which day's files are installed here, by the docket: the day the
    archive first held this export, "<day> (from the database)" for a
    database night's copy, or "" when it is neither."""
    digest = hashlib.sha256(docket).hexdigest()
    idx = load_json(Path(archive) / "index.json") or {}
    hist = (idx.get("Docket.txt") or {}).get("history") if isinstance(idx, dict) else None
    days = [h[0] for h in (hist or []) if isinstance(h, list) and len(h) == 2 and h[1] == digest]
    if days:
        return str(days[-1])
    for src in sorted((Path(archive) / FROM_DB).glob("*/source.json"), reverse=True):
        rec = load_json(src) or {}
        if ((rec.get("files") or {}).get("Docket.txt") or {}).get("sha256") == digest:
            return f"{src.parent.name} (from the database)"
    return ""


def nights_since(archive, docket, day):
    """How many nights old the installed files are on the night of `day`, by
    the docket: the days since the archive last had these bytes as the
    General Court's newest -- the last night its export was fetched and was
    this, or a database night's copy -- and 1 when the archive cannot say.

    A database night's ceilings are a night's (dayfiles_from_db.SPAN), and a
    night that installs nothing leaves the files where they were: the next
    night's are compared with files two nights old, and four real days
    running bring more citations than a night's ceiling allows. One is the
    strictest answer, and the one given when nothing is known."""
    digest = hashlib.sha256(docket).hexdigest()
    days = []
    for ref in (Path(archive) / "snapshots").glob("*/Docket.txt.sha256"):
        try:
            if ref.read_text(encoding="utf-8").strip() == digest:
                days.append(ref.parent.name)
        except OSError:
            continue
    for src in (Path(archive) / FROM_DB).glob("*/source.json"):
        rec = load_json(src) or {}
        if ((rec.get("files") or {}).get("Docket.txt") or {}).get("sha256") == digest:
            days.append(src.parent.name)
    try:
        last = max(date.fromisoformat(d) for d in days if d < day)
        return max(1, (date.fromisoformat(day) - last).days)
    except ValueError:
        return 1


def tonights_members(archive, since):
    """Members.txt as the website served it tonight, or None. It is not part
    of the failing export, lives under /downloads/, and arrived whole on every
    failed night; the snapshot stored it though it installed nothing."""
    man = load_json(snapshot_day(archive, since) / "manifest.json")
    entry = man.get("Members.txt") if isinstance(man, dict) else None
    digest = entry.get("sha256") if isinstance(entry, dict) else None
    if not digest:
        return None
    try:
        with gzip.open(Path(archive) / "store" / f"{digest}.gz", "rb") as fh:
            data = fh.read()
    except (OSError, EOFError):
        return None
    return data if hashlib.sha256(data).hexdigest() == digest else None


def keep_db_copy(archive, day, files, block, src, was=None):
    """nh-archive/from-db/<day>/: what a database night installed, and a
    source.json saying when each view was asked, its rows, how many nights
    old the files it was judged against were, and each file's sha256. Beside
    the archive of the website's files, never in its index.

    `was` is the installed files the night's replaced, {name: bytes}: their
    sha256 goes in as "replaced", and gc_changes.py finds the copy to compare
    with by it. By date it took the archive's newest export, and on a night
    some of the export arrived whole that is tonight's own, which was never
    installed: the report compared the database's files with it and said
    nothing of what had changed since the installed day."""
    root = Path(archive) / FROM_DB / day
    root.mkdir(parents=True, exist_ok=True)
    rec = {"day": day, "asked": src.get("asked"), "views": src.get("views"),
           "compared_with": block.get("compared_with"), "years": block.get("years"),
           "nights": (block.get("held") or {}).get("nights"),
           "members": block.get("members"), "files": {},
           "replaced": {name: hashlib.sha256(data).hexdigest()
                        for name, data in sorted((was or {}).items())}}
    for name, data in sorted(files.items()):
        tmp = root / f"{name}.gz.part"
        with gzip.open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, root / f"{name}.gz")
        rec["files"][name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    write_json(root / "source.json", rec)
    return root


def from_database(a, night, tries, since):
    """A night the export came back empty -- on its first try, since
    2 October 2026 (DB_AFTER_TRIES); `tries` is how many had been made: the
    seven day files that change, from the General Court's database. True when
    they were installed -- all seven, with tonight's Members.txt -- and False
    when nothing was.

    The verdict's "day_files" is written here: its source ("database", or
    "none" with why_code and why when the fallback was tried and installed
    nothing), when the views were asked and how long they took, their rows,
    which day's files tonight's were compared with, the differences, what the
    content guards counted ("held": rows reworded, records changed, ballots
    cast otherwise, and how many nights old the installed files were -- every
    database night, so a threshold can be set from what a session shows), the
    rows behind every count that sits under a ceiling ("told": the General
    Court's own words, so they are in the verdict, the log and the
    what-changed report, and a warning says only how many), what was carried
    from the last good export, and the warnings; and, of a night the guards
    stopped, each stop ("stops") and how many of them are on a ceiling that
    widens with the nights ("stops_wider"). A night that may not fall back at
    all -- a New term run, a refusal on file, no installed files -- gets no
    "day_files" and one line in the log. Either way the verdict's "tried"
    gains a line in this file's own words, after the export try that sent the
    night here.
    """
    import dayfiles_from_db as DF
    import probe_db
    import snapshot_gencourt
    say("\n--- the day's files, from the General Court's database ---")
    tried = night.v.setdefault("tried", [])
    if a.new_term:
        say("  not asked: a New term run takes the new term's files from the export, or none")
        tried.append("the database: not asked, because a New term run takes its files from "
                     "the export or not at all")
        return False
    if web_said_no():
        say("  not asked: a refusal from the web server is on file, and carrying on by "
            "another door is a person's decision")
        tried.append("the database: not asked, because a refusal from the web server is on file")
        return False
    try:
        was = DF.installed_files(".")
        DF.scope(was)
    except DF.Problem as e:
        say(f"  not asked: {e}", echo=False)
        say("  not asked: there are no installed files to take the years and the row order "
            "from. A machine with no last good day does not fall back.")
        tried.append("the database: not asked, because there are no installed files here to "
                     "compare its files with")
        return False
    block = night.v["day_files"] = {"source": "none", "after_try": tries,
                                    "because": DROPPED if refusal.first_drop() else
                                    "the export came back empty" + on_tries(tries)}

    def stop(code, detail=""):
        block.update(why_code=code, why=DB_WHY[code] + (f": {detail}" if detail else ""))
        tried.append(f"the database: nothing installed, because {DB_WHY[code]}")
        say(f"\nNOT INSTALLED FROM THE DATABASE: {DB_WHY[code]}. Nothing was installed.")
        if detail:
            say(f"  {detail}", echo=False)
        return False

    try:
        held = probe_db.hold_standing()
        if held:
            return stop("held", probe_db.hold_sentence(held))
        shutil.rmtree(DB_DAY, ignore_errors=True)
        t0 = time.time()
        rc = run(["fetch_day_db.py", "--fetch-only"],
                 "the day's records, from the General Court's database")
        src = load_json(DB_DAY / DF.SOURCE)
        src = src if isinstance(src, dict) else {}
        views = {k: e for k, e in (src.get("views") or {}).items() if isinstance(e, dict)}
        block.update(asked=src.get("asked"), seconds=round(time.time() - t0),
                     rows={k: e.get("rows") for k, e in views.items() if not e.get("error")})
        if rc != 0:
            # "query" only when a view says what failed. An exit with no
            # view's error beside it -- the lock gone, GitHub's window, the
            # script not starting -- was recorded as "a query of it failed",
            # and since 2 October 2026 the run's page prints that line.
            errs = [str(e.get("error") or "") for e in views.values()]
            code = ("held" if rc == probe_db.SQL_HELD else
                    "connect" if any(x.startswith("CONNECT_FAIL") for x in errs) else
                    "query" if any(errs) else "error")
            return stop(code, "; ".join(x for x in errs if x)[:300] or f"exit {rc}")
        try:
            files, facts = DF.rebuild(DB_DAY, ".")
        except DF.Problem as e:
            return stop("short", str(e))
        # The ceilings are a night's, and the installed files may be older.
        facts["nights"] = nights_since(a.archive, was["Docket.txt"], night.day)
        # Tonight's Members.txt, from the website: a changed roster is taken
        # when it names the database's (dayfiles_from_db.roster_named, the
        # person's decision of 5 October 2026). Never written to the verdict.
        facts["members"] = tonights_members(a.archive, since)
        result = DF.judge(files, was, facts)
        block.update(years=facts["years"], files=facts["rows"],
                     differences=result["differences"], held=result.get("held"),
                     told=result.get("told") or {},
                     compared_with=installed_day(a.archive, was["Docket.txt"]))
        for ln in DF.report(result, facts):
            say(ln, echo=False)
        if result["stops"]:
            block["stops"] = result["stops"]
            block["stops_wider"] = int(result.get("wider") or 0)
            return stop("guard", "; ".join(result["stops"]))
        notes = list(result["warnings"]) + DF.lookup_notes(DB_DAY, ".")
        fetched = dict(files)
        carried = sorted(set(snapshot_gencourt.FILES) - set(DF.DAY_FILES))
        members = tonights_members(a.archive, since)
        # MEMBERS.TXT IS THE WEBSITE'S, AND IS JUDGED AS THE WEBSITE'S
        # (2 October 2026). It went into the one install() with the seven
        # rebuilt files, so a short Members.txt alone tripped the shrink
        # rule, and the night's page said the files rebuilt from the
        # database were much smaller -- none was -- and, with the new order,
        # that the export was not asked again because of what the database
        # gave. A short one is treated as one that did not arrive.
        short = (snapshot_gencourt.shrunk({"Members.txt": members}, ".")
                 if members is not None else [])
        if short:
            carried.append("Members.txt")
            block["members"] = "the installed one: tonight's, from the website, was much smaller"
            notes.append("Members.txt from the website tonight was much smaller than the "
                         f"installed one ({short[0][1]:,} bytes against {short[0][2]:,}), so the "
                         "installed one stays")
            members = None
        elif members is not None:
            fetched["Members.txt"] = members
            block["members"] = "tonight's, from the website"
        else:
            carried.append("Members.txt")
            block["members"] = "the installed one: tonight's did not arrive"
            notes.append("Members.txt did not arrive from the website tonight, so the "
                         "installed one stays")
        done = (f"all seven of the day's changing files, {sum(facts['rows'].values()):,} rows, "
                "and " + ("tonight's Members.txt" if members is not None else "no Members.txt")
                + f"; compared with the files of {block['compared_with'] or 'an unknown day'}: "
                + (", ".join(f"{n} +{d['new']:,}/-{d['gone']:,}"
                             for n, d in result["differences"].items() if d["new"] or d["gone"])
                   or "no row differs"))
        ok, lines = snapshot_gencourt.install(fetched, ".")
        for ln in lines:
            say("  " + ln.strip(), echo=False)
        if not ok:
            return stop("shrink", lines[0])
    except Exception as e:                                      # noqa: BLE001
        return stop("error", f"{type(e).__name__}: {e}")
    # THE FILES ARE IN. Nothing from here on may say they are not: a copy that
    # could not be kept is a warning, never a night that installed nothing.
    block.update(source=DB_SOURCE, carried=carried, warnings=notes,
                 nights=night.v["db_nights"] + 1)
    # ... and the verdict names the source and counts the night from this
    # moment (2 October 2026), not from the end of the fetch: a night stopped
    # in a later step, with the seven files in and on their way back to the
    # kit, left a verdict that named no source and had not counted it. The
    # run of nights its checks stopped the fallback ends here as well: the
    # installed files have moved, which is what that count says they have not.
    night.v["files_from"], night.v["db_nights"] = DB_SOURCE, block["nights"]
    # A NIGHT THAT INSTALLS AFTER ONE THE CHECKS STOPPED SAYS SO. The files
    # the stopped night's were compared with had not moved and nobody had
    # decided anything; what let tonight's by is a ceiling that is wider a
    # night later, or views the General Court has changed since. Its page
    # said nothing of the night before, whose own page had said it could not
    # happen.
    # (Short: the run's page cuts a note off at 300 characters.)
    before = db_stopped_of(night.v)
    if before:
        notes.append("the night's own checks stopped this fallback on "
                     + (f"the {before} nights" if before > 1 else "the night")
                     + " before and passed it tonight, against the same installed files, with "
                     "nobody deciding in between: a night's ceilings are wider the older those "
                     "files are. What stopped it then is in that night's verdict and log")
    night.v["db_stopped"] = 0
    night.v.pop("db_stopped_day", None)
    say("\n  INSTALLED FROM THE DATABASE: " + done)
    tried.append("the database: all seven of the day's changing files installed")
    try:
        keep_db_copy(a.archive, night.day, fetched, block, src, was)
    except Exception as e:                                      # noqa: BLE001
        notes.append(f"the copy under {a.archive}/{FROM_DB}/{night.day}/ could not be "
                     f"written ({type(e).__name__})")
    return True


def count_lines(path):
    n = 0
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            n += chunk.count(b"\n")
    return n


def _captions_late(st, now=None):
    """The state's entries for the finished recordings CAPTION_WAIT_DAYS to
    CAPTION_WAIT_MOST days old that have no reading yet: [entry]."""
    from datetime import timedelta, timezone
    if not isinstance(st, dict):
        return []
    now = now or datetime.now(timezone.utc)
    out = []
    for v in (st.get("videos") or {}).values():
        if not isinstance(v, dict) or v.get("status") != "finished" or v.get("adopted"):
            continue
        if v.get("captions") not in CAPTIONS_WAITING:
            continue
        try:
            ended = datetime.fromisoformat(str(v.get("ended") or v.get("seen")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if timedelta(days=CAPTION_WAIT_DAYS) < now - ended <= timedelta(days=CAPTION_WAIT_MOST):
            out.append(v)
    return out


def refusal_said(why):
    """YouTube's refusal in a few words, for the run's page: what yt-dlp was
    told, never the whole of what it printed."""
    w = str(why or "").lower()
    if "not a bot" in w:
        return "its bot check"
    if "429" in w or "too many requests" in w:
        return "HTTP 429, too many requests"
    if "no captions" in w:
        return "no captions from any recording asked, read as a refusal"
    return (str(why or "")[:60] or "a refusal").strip()


def captions_why(st, now=None, laptop=None):
    """Why the finished recordings with no reading wait, as one clause, most
    first: YouTube's refusal of GitHub's machine (with when it is next asked),
    and beside it the laptop's latest refusal and its hold, from `laptop`, the
    record of its caption runs (LAPTOP_RUN, laptop_refused); no captions
    published yet, failures, the ones left for a person, and the ones not
    asked yet. "" for none."""
    from datetime import timezone
    if not isinstance(st, dict):
        return ""
    videos = [v for v in (st.get("videos") or {}).values() if isinstance(v, dict)
              and v.get("status") == "finished" and not v.get("adopted")
              and v.get("captions") in CAPTIONS_WAITING]
    if not videos:
        return ""
    now = now or datetime.now(timezone.utc)
    ref = ((st.get("refusals") or {}).get("runner") or {})
    try:
        held = bool(ref.get("count")) and float(ref.get("until") or 0) > now.timestamp()
    except (TypeError, ValueError):
        held = False
    by = {}
    for v in videos:
        by[v.get("captions")] = by.get(v.get("captions"), 0) + 1
    parts = []
    stopped = by.get("deferred", 0) + by.get("waiting", 0)
    if ref.get("count") and stopped:
        parts.append(f"YouTube refused GitHub's machine on {str(ref.get('at'))[:10]} "
                     f"({refusal_said(ref.get('why'))}), and "
                     + (f"nothing is asked until "
                        f"{str(ref.get('until_iso'))[:16].replace('T', ' ')} UTC"
                        if held else "the next night asks again"))
    elif by.get("waiting"):
        parts.append(f"{by['waiting']} not asked yet")
    # THE LAPTOP'S REFUSAL, BESIDE GITHUB'S (18 October 2026). The laptop asks
    # for what waits of an evening (the captions inbox), and YouTube refused it
    # on 17 and 18 October while this said only that it had refused GitHub's
    # machine: its own record of each run now reaches the night (LAPTOP_RUN).
    lap = laptop_refused(laptop, now)
    if lap:
        who = "the laptop" if ref.get("count") and stopped else "YouTube refused the laptop"
        parts.append(f"{who} on {lap[0]} ({lap[1]}), "
                     + (f"held until {lap[2]} UTC" if lap[2]
                        else "and its next evening asks again"))
    if by.get("none-yet"):
        parts.append(f"{by['none-yet']} with no captions published yet")
    if by.get("failed"):
        parts.append(f"{by['failed']} where yt-dlp failed or the reading was not kept")
    if by.get("for-laptop"):
        parts.append(f"{by['for-laptop']} left for a person after three failures")
    return "; ".join(parts)


# The livestream step runs before nightly.py starts, and takes at most about
# an hour and a quarter (livestreams.BUDGET and LAST_ASK_MINUTES): a run of it
# this much before the night's start is tonight's. The night before's is a day
# older.
CAPTION_STEP_HOURS = 3


def _utc_of(s):
    """A time the livestream state wrote ("...Z"), or a night's own "started"
    (local, naive: the machine's clock), as an aware UTC datetime; None."""
    from datetime import timezone
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d.astimezone(timezone.utc)


def captions_record(started, st=None, now=None, laptop=None):
    """What the night's caption step did tonight and what still waits, for
    the verdict's "captions": None where there is no livestream state.

    "step" says whether the livestream step ran tonight (a night that does
    not fetch, and a New term run, ask YouTube nothing); "asked" is its
    answers by outcome; "read" and "guard" are what --markers read into the
    start times and how the guard judged it (THE GUARD in livestreams.py);
    "waiting" every finished recording with no reading, "late" those
    CAPTION_WAIT_DAYS to CAPTION_WAIT_MOST days old, and "why" why they wait;
    "laptop", what the laptop's newest caption run did (laptop_said). The
    state and the laptop's record are read from disk where `st` is not given."""
    from datetime import timedelta
    if st is None:
        st, laptop = load_json(LIVE_STATE), laptop_run()
    if not isinstance(st, dict):
        return None
    begun = _utc_of(started)
    lr, mk = st.get("last_run") or {}, st.get("markers") or {}
    ran, marked = _utc_of(lr.get("at")), _utc_of(mk.get("at"))
    tonight = bool(begun and ran and ran >= begun - timedelta(hours=CAPTION_STEP_HOURS))
    read_tonight = bool(begun and marked and marked >= begun - timedelta(minutes=5))
    waiting = sum(1 for v in (st.get("videos") or {}).values() if isinstance(v, dict)
                  and v.get("status") == "finished" and not v.get("adopted")
                  and v.get("captions") in CAPTIONS_WAITING)
    rec = {"step": "tonight" if tonight else f"not tonight (last ran {lr.get('at') or 'never'})",
           "asked": dict(lr.get("captions") or {}) if tonight else {},
           "read": int(mk.get("read") or 0) if read_tonight else 0,
           "guard": str(mk.get("guard") or "") if read_tonight else "did not run tonight",
           "waiting": waiting, "late": len(_captions_late(st, now)),
           "why": captions_why(st, now, laptop)}
    if tonight and lr.get("setup"):
        rec["setup"] = lr["setup"]
    # What the step said is not set up tonight, its exit 3 (youtube_warned).
    if tonight and isinstance(lr.get("not_set_up"), list) and lr["not_set_up"]:
        rec["not_set_up"] = [str(x) for x in lr["not_set_up"]]
    if read_tonight and mk.get("probe"):
        rec["probe"] = mk["probe"]
    if laptop_said(laptop, now):
        rec["laptop"] = laptop_said(laptop, now)
    return rec


def captions_line(rec):
    """captions_record() as one line for the run's page, or ""."""
    if not rec:
        return ""
    asked = rec.get("asked") or {}
    got = int(asked.get("captioned") or 0)
    head = (f"{got} captioned tonight" if rec.get("step") == "tonight"
            else "the livestream step did not run tonight")
    if rec.get("read") or str(rec.get("guard") or "").startswith("put back"):
        head += (f", {rec.get('read', 0)} read into the start times "
                 f"(the guard: {rec.get('guard')})")
    tail = (f"; {rec['waiting']} wait: {rec['why']}" if rec.get("waiting") and rec.get("why")
            else f"; {rec['waiting']} wait" if rec.get("waiting") else "; none waits")
    return "captions: " + head + tail + (f"; {rec['laptop']}" if rec.get("laptop") else "")


# ---- when the record stops moving ---------------------------------------------
#
# WHEN THE RECORD STOPS MOVING (18 October 2026; the person, 17 October:
# "reliable automation to ensure that the site would stay up to date even if I
# wasn't actively developing it for several months";
# private/UNATTENDED_AUDIT_2026-10-18.md, sections 4.4 to 4.6 and its fourth
# fix). A night builds and publishes on time over a record that has stopped --
# the General Court's export serving the same files, nothing installed night
# after night, a database view refused, the laptop's share never sent, the
# captions inbox silent -- and every page's "Data rebuilt" date stays fresh
# over all of it. None of these stops or holds the site, so none reached
# anyone. Each is a line now: in the verdict ("not_moving", [kind, sentence]
# each), on the run's page as a warning of a kind that never holds the night
# (KIND_NOT_MOVING), and in the verdict's standing warnings (warns_of; no
# longer emailed since 7 November 2026, ONLY A NIGHT WAITING FOR APPROVAL IS
# EMAILED), saying what stopped, since when, and what usually starts it again. A signal that cannot be worked out is said in the
# log and stops nothing (not_moving).
KIND_NOT_MOVING = "the record not moving: "

# THE GENERAL COURT'S RECORD, BY ITS DOCKET. Docket.txt drives the build: a
# hearing scheduled, a status changed, a referral, a roll call and a new
# sponsor all arrive through it, each line with the time it was entered and the
# time it was last changed (its third and seventh fields). The newest of those
# on or before the night's own day, against that day, is how long the record
# the site is built from has stood still: whether the export kept serving the
# same files, the database's copy did, or nothing was installed at all. A line
# dated after the night is not counted, or one typed with a wrong year would
# hide a stop for as long as it stood.
DOCKET = Path("Docket.txt")
DOCKET_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\b")
# HOW LONG IT MAY STAND STILL, FROM ITS OWN HISTORY. Every night of the six
# terms of the General Court's export on disk on 18 October 2026
# (Docket_2015-2016.txt to Docket_2023-2024.txt, and Docket.txt of 2025-2026
# to that day), the age of the newest line that night would have read, by
# season (still_ceilings):
#
#   the session, 10 January to 30 June    7 days at the most: 7 to 14 May 2020;
#                                         5 or 6 in four of the six terms, and
#                                         5 in 2025-2026
#   the interim, 1 July to 9 January      42 days at the most: from 2015-2016's
#                                         last line, of 28 October 2016, to
#                                         2017-2018's first, Organization Day's
#                                         of 9 December. 37 from 29 October to 5
#                                         December 2018 and 36 from 1 November
#                                         to 7 December 2022, the same way; and
#                                         within a term 35, 29 October to 3
#                                         December 2020, 33 across the turn of
#                                         2014 into 2015, 32 across that of 2020
#                                         into 2021 and 30 in August and
#                                         September 2022
#
# The turn of a term is the interim's, both halves of it. Until Organization
# Day in early December the export's docket is the finished term's, whose last
# line is of about 1 November, so a night of November reads a record that has
# stood still for weeks and is ordinary: from one term's last line to the next
# one's first it stood still for 42, 37, 36 and 34 days in the four elections
# from 2016 to 2024 (still_ceilings measures that stretch where two terms on
# disk follow one another). As first written, on 18 October 2026, each term
# was measured alone, the figure was 35, and the turns of 2016, 2018 and 2022
# would each have warned. And from Organization Day to the first lines of
# January it stood still for 33 days into 5 January 2015 and 32 into 4 January
# 2021, and in the database's older dockets for 28 to 35 into 8 January 2003
# at the latest, so the session is measured from 10 January. Set aside
# (STILL_SET_ASIDE): the nights of March and April 2020,
# when the pandemic suspended the session and the record stood still for 17
# and then 24 days. A warning on nights like those is true, and to count them
# would have let a session go three weeks unwatched. The database's past view
# (Docket_db_*.txt) is another source -- its 2015-2016 copy has a hole of 198
# days -- and is not used. preflight holds STILL_DAYS to the export's finished
# terms on disk (_still_days_from_history).
STILL_DAYS = {"session": 7, "interim": 42}
STILL_SESSION = ((1, 10), (6, 30))                  # (month, day), from and to
STILL_SAID = {"session": "from 10 January to 30 June", "interim": "from 1 July to 9 January"}
STILL_SET_ASIDE = (("2020-03-01", "2020-04-30"),)

# A DATABASE PIECE NOT TAKEN, NIGHT AFTER NIGHT. The study committees' views
# and the current term's data (STUDY_NIGHTLY, TERM_VIEWS, TERM_FILES) are
# taken whole or not at all, and a piece not taken is that night's warning,
# or for a study view asked for and refused, a night not clean. The nights'
# logs of 26 September to 17 October 2026 have each piece taken on every night
# that asked for it, and the one piece ever refused, DocumentVersion on 16
# October for its columns, would have been refused every night after: a piece
# not taken is one night's accident, or it stays. So the second night running
# is the line. The verdict carries, for each piece not taken, the night it
# was first not taken and on how many nights since, one a day (DB_MISSED); a
# night that takes it again lets it go, and a night that does not ask leaves
# it as it was.
DB_MISSED = "db_not_taken"
DB_MISSED_NIGHTS = 2

# THE LAPTOP'S SHARE. What the night reads that only the laptop refreshes --
# the bills' text for the search, the committees' schedule and rooms, and the
# older links to calendars and journals (AUTOMATION_ROADBLOCKS.md, section 2)
# -- comes down in the kit as the laptop last sent it, and kit-down records
# each file with the time the laptop last changed it (cloud.KIT_RECORD, its
# mtime). The calendars' and journals' text, and the House committees' reports,
# the amendments and the meetings read off it, were the laptop's too until 16
# November 2026, and are the night's since (THE CALENDARS AND JOURNALS
# THEMSELVES). These are the files of that share that move with the current
# term; the past terms' and the rarely changing ones (member_party.json,
# committee_details.json) are not among them. preflight holds each to a
# laptop-owned kit entry. They move only
# when the record gives them something, so they are measured against the
# record: the General Court's newest docket line more than STILL_DAYS past
# the laptop's newest change, for the season that line is in, is a share that
# stopped while the record went on -- for longer than the record itself ever
# stands still.
KIT_DOWN = Path("archive/cloud/kit-down.json")
LAPTOP_SHARE = ("bill_text.json", "calendars.json", "journals.json",
                "schedule_pages/_events.json")

# THE CAPTIONS INBOX, SILENT. The laptop's evening run asks YouTube for what
# waits and puts each caption file in the inbox, and the livestream step
# records the night something came of it (livestreams.py's "inbox_arrived").
# Replayed against every recording of 2021 to 2026 at one run an evening and
# up to twenty a run, no recording waited CAPTION_WAIT_DAYS (livestreams.py,
# HOW MUCH A RUN ASKS FOR): a recording that has waited that long while
# nothing at all arrived for as long is a route that has stopped, not one
# that is slow. Before the first arrival is recorded, the silence counts from
# the day the inbox began.
INBOX_SILENT_DAYS = CAPTION_WAIT_DAYS
INBOX_BEGAN = "2026-10-17"

# THE LAPTOP'S OWN RECORD OF ITS CAPTION RUNS (18 October 2026). Its evening
# run (livestreams.py --to-inbox, from Task Scheduler at 7:30 pm) exits 0 for
# a run YouTube refused, so Task Scheduler showed success on 17 and 18 October
# while nothing was delivered, and the night could say only that YouTube had
# refused GitHub's machine. Each run now adds a small record to the bucket
# (cloud.inbox_report): when it ran, what it asked and sent, and the laptop's
# latest refusal by YouTube and its hold. The night's inbox-down brings the
# newest here (cloud.INBOX_RUN_LOCAL), and the verdict prints the laptop's
# refusal beside GitHub's (captions_why). A night that took the day's data
# and found no record, or one more than LAPTOP_RUN_STALE_HOURS old, warns: the
# run is once an evening, and the night reads it eight to sixteen hours after
# it at most, so 48 hours is two evenings or more that did not report.
LAPTOP_RUN = Path("archive/captions-laptop.json")
LAPTOP_RUN_STALE_HOURS = 48
LAPTOP_RUN_MOST = 1 << 16       # a run's record is a few hundred bytes


def _and(names):
    names = [str(n) for n in names]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def docket_dates(path):
    """({day any line was entered or changed on}, {session year}) of a
    Docket.txt: its third and seventh fields, and its first. (set(), set())
    where there is no file."""
    days, years = set(), set()
    try:
        fh = open(path, encoding="utf-8-sig", errors="replace")
    except OSError:
        return days, years
    with fh:
        for ln in fh:
            f = ln.split("|")
            if len(f) < 7:
                continue
            if f[0].strip().isdigit():
                years.add(int(f[0].strip()))
            for c in (f[2], f[6]):
                m = DOCKET_DATE.match(c.strip())
                if m:
                    try:
                        days.add(date(int(m.group(3)), int(m.group(1)), int(m.group(2))))
                    except ValueError:
                        pass
    return days, years


def docket_newest(path=DOCKET, until=None):
    """The newest day a line of the docket at `path` was entered or changed
    on, no later than `until` (a date); None where there is none."""
    days, _years = docket_dates(path)
    days = [d for d in days if until is None or d <= until]
    return max(days) if days else None


def still_season(d):
    """"session" or "interim" for a day, by STILL_SESSION."""
    lo, hi = STILL_SESSION
    return "session" if lo <= (d.month, d.day) <= hi else "interim"


def still_ceilings(paths):
    """{season: (days, path, from, to)}: the longest the newest line of each
    term's docket in `paths` stood still on any night of each season, the
    nights STILL_SET_ASIDE leaves out not counted. A term's own span is from
    15 November before its first session year to the end of its second: a
    line dated years later, a correction to a finished term, does not end a
    stretch it was never part of. And the turn of the term: where the next
    term in `paths` follows on (its first session year the year after this
    one's last), the stretch from this term's last line to that one's first
    is the night's too, which read the finished term's docket until the new
    one's first line (HOW LONG IT MAY STAND STILL says what the export's
    terms give); a term with none on disk before it starts afresh."""
    from datetime import timedelta
    aside = [(date.fromisoformat(a), date.fromisoformat(b)) for a, b in STILL_SET_ASIDE]
    best = {"session": (0, None, None, None), "interim": (0, None, None, None)}
    terms = []
    for p in paths:
        days, years = docket_dates(p)
        if not years:
            continue
        lo, hi = date(min(years) - 1, 11, 15), date(max(years), 12, 31)
        days = sorted(d for d in days if lo <= d <= hi)
        if days:
            terms.append((min(years), max(years), str(p), days))
    before = None                   # (last session year, last day) of the term before
    for first, last, p, days in sorted(terms):
        run = days
        if before and before[0] + 1 == first and before[1] < days[0]:
            run = [before[1]] + days
        before = (last, days[-1])
        for a, b in zip(run, run[1:]):
            d = a + timedelta(days=1)
            while d <= b:
                if not any(x <= d <= y for x, y in aside):
                    s, age = still_season(d), (d - a).days
                    if age > best[s][0]:
                        best[s] = (age, str(p), a.isoformat(), b.isoformat())
                d += timedelta(days=1)
    return best


def docket_still(v, today, path=DOCKET):
    """[(kind, sentence)]: the General Court's record standing still for
    longer than the season's STILL_DAYS on the night of `today`, by the
    newest line of the installed docket; [] where it has moved, or there is
    no docket to read."""
    newest = docket_newest(path, today)
    if newest is None:
        return []
    age, season = (today - newest).days, still_season(today)
    if age <= STILL_DAYS[season]:
        return []
    came = v.get("files_from") in ("export", DB_SOURCE)
    whose = "tonight's" if came else "the installed"
    said = (f"The General Court's record has not moved for {age} days: the newest line of "
            f"{whose} Docket.txt is of {newest}, and "
            f"{STILL_SAID[season]} no night on record since 2015 went more than "
            f"{STILL_DAYS[season]} days without a newer one. ")
    if came:
        said += (f"Tonight's files arrived whole from the General Court's "
                 f"{'database' if v.get('files_from') == DB_SOURCE else 'export'}, so it is the "
                 "record itself that stands still: the next sitting or committee action moves "
                 "it, and while the House or Senate is meeting, an export that has stopped "
                 "refreshing is the General Court's IT office's to start again.")
    else:
        said += (f"Nothing was installed tonight ({str(v.get('fetch') or 'not asked')[:120]}), "
                 "so the site stands still with it until a night installs the day's files again.")
    return [(KIND_NOT_MOVING + "the General Court's docket", said)]


def db_missed_of(prev, v, day):
    """Tonight's DB_MISSED: `prev`, the night before's, with tonight's
    pieces (`v`'s "study_meetings" and "term_data") folded in -- a piece
    taken (installed, or installed with no rows) let go, one not taken
    counted, once a day, from the night it was first not taken. It runs
    outside not_moving's guard, in finish(), so a count carried that will not
    read as a number is read as none rather than stopping the verdict."""
    out = {}
    if isinstance(prev, dict):
        out = {str(k): dict(r) for k, r in prev.items()
               if isinstance(r, dict) and day_of(r.get("since"))}
    for of, got in (("study", v.get("study_meetings")), ("term", v.get("term_data"))):
        if not isinstance(got, dict):
            continue
        for piece, what in got.items():
            what = str(what)
            if what.startswith("installed"):
                out.pop(str(piece), None)
                continue
            r = out.setdefault(str(piece), {"since": day, "nights": 0})
            if r.get("last") != day:
                r["nights"] = _db_nights(r) + 1
                r["last"] = day
            r.update(of=of, why=what[:200])
    return out


def _db_nights(r):
    """A DB_MISSED entry's count of nights; 0 where it will not read."""
    try:
        return max(0, int(r.get("nights") or 0))
    except (TypeError, ValueError, OverflowError):
        return 0


def db_missed_said(rec):
    """[(kind, sentence)] for the database pieces not taken on
    DB_MISSED_NIGHTS nights or more (DB_MISSED), one for the current term's
    and one for the study committees'."""
    if not isinstance(rec, dict):
        return []
    out = []
    for of, whose in (("term", "the current term's"), ("study", "the study committees'")):
        late = {p: r for p, r in rec.items() if isinstance(r, dict) and r.get("of") == of
                and _db_nights(r) >= DB_MISSED_NIGHTS}
        if not late:
            continue
        names = sorted(late)
        since = min(str(r.get("since")) for r in late.values())
        nights = max(_db_nights(r) for r in late.values())
        out.append((KIND_NOT_MOVING + f"{whose} data from the database",
                    f"{whose[0].upper()}{whose[1:]} {_and(names)} "
                    f"{'has' if len(names) == 1 else 'have'} not been taken from the General "
                    f"Court's database on {nights} nights since {since}: "
                    f"{str(late[names[0]].get('why') or '')[:150]}. Each night went out with the "
                    "copy it had. A hold on the database, or a dropped connection, ends when the "
                    "host answers again; the night's own checks refusing the same piece night "
                    "after night is a change in it, for a person to read in the night's log."))
    return out


def laptop_share_moved(record=KIT_DOWN):
    """(day, path): the newest change the laptop made to a file of
    LAPTOP_SHARE, by kit-down's record of the time the laptop sent each with
    (the machine's own clock's day); (None, None) where there is no record,
    or none of them is in it."""
    rec = load_json(record)
    files = rec.get("files") if isinstance(rec, dict) else None
    if not isinstance(files, dict):
        return None, None
    best = None
    for p in LAPTOP_SHARE:
        e = files.get(p)
        ns = e[2] if isinstance(e, list) and len(e) >= 3 else None
        if isinstance(ns, int) and ns > 0 and (best is None or ns > best[0]):
            best = (ns, p)
    if best is None:
        return None, None
    return datetime.fromtimestamp(best[0] / 1e9).date(), best[1]


def laptop_share_behind(today, kit=KIT_DOWN, docket=DOCKET):
    """[(kind, sentence)]: the laptop's share of the record standing still
    while the General Court's record moved on, for longer than STILL_DAYS
    of the season the record last moved in (THE LAPTOP'S SHARE): a record
    that has itself stopped since is docket_still's to say. [] otherwise, or
    where either is not known. The calendars and journals the night has not
    fetched are its own step's to say (take_document_files), not this."""
    moved, path = laptop_share_moved(kit)
    newest = docket_newest(docket, today)
    if moved is None or newest is None:
        return []
    gap, season = (newest - moved).days, still_season(newest)
    if gap <= STILL_DAYS[season]:
        return []
    return [(KIND_NOT_MOVING + "the laptop's share",
             f"The laptop's share of the record last moved on {moved} ({path}), and the General "
             f"Court's record has moved on since, to {newest}: {gap} days, longer than the record "
             f"itself ever stands still {STILL_SAID[season]} ({STILL_DAYS[season]} days). The "
             "night builds the bills' text for the search, the committees' schedule and the "
             "older links to calendars and journals from that share as the laptop last sent it. "
             "It moves again when the laptop's fetches run and seed-kit sends what they made, "
             "both a person's to start.")]


def laptop_run(path=LAPTOP_RUN):
    """The laptop's newest caption-run record, as inbox-down brought it
    (LAPTOP_RUN): a dict, or None where there is none, or it will not read."""
    try:
        if Path(path).stat().st_size > LAPTOP_RUN_MOST:
            return None
    except OSError:
        return None
    d = load_json(path)
    return d if isinstance(d, dict) else None


def laptop_refused(laptop, now=None):
    """(day, said, until): the laptop's latest refusal by YouTube, as its
    run's record carries it -- the day, refusal_said()'s few words, and when
    its hold ends ("YYYY-MM-DD HH:MM", or "" where it has ended); None where
    the last thing YouTube gave the laptop was not a refusal, or there is no
    record."""
    from datetime import timezone
    r = laptop.get("refusal") if isinstance(laptop, dict) else None
    if not isinstance(r, dict) or not r.get("count"):
        return None
    now = now or datetime.now(timezone.utc)
    try:
        held = float(r.get("until") or 0) > now.timestamp()
    except (TypeError, ValueError):
        held = False
    return (str(r.get("at") or "")[:10], refusal_said(r.get("why")),
            str(r.get("until_iso") or "")[:16].replace("T", " ") if held else "")


def laptop_said(laptop, now=None):
    """The laptop's newest caption run in a few words, for the verdict's
    "captions" and the run's page: when it ran, what it sent to the inbox,
    and whether YouTube's last word to it was a refusal; "" where there is
    no record."""
    at = _utc_of(laptop.get("at")) if isinstance(laptop, dict) else None
    if at is None:
        return ""
    try:
        sent = int(laptop.get("sent") or 0)
    except (TypeError, ValueError):
        sent = 0
    return (f"the laptop's run of {at:%Y-%m-%d %H:%M} UTC sent {sent} to the inbox"
            + (" (YouTube refused it)" if laptop_refused(laptop, now) else "")
            + ("; yt-dlp is not installed there" if laptop.get("code") == 3 else ""))


def inbox_silent(st, laptop, now):
    """[(kind, sentence)]: nothing arriving in the captions inbox for
    INBOX_SILENT_DAYS while recordings finished that long ago wait (THE
    CAPTIONS INBOX, SILENT); [] otherwise."""
    if not isinstance(st, dict):
        return []
    # Not one left for a person after three failures: the laptop asks for
    # none of those (livestreams.inbox_wants), so its silence says nothing.
    late = [v for v in _captions_late(st, now) if v.get("captions") != "for-laptop"]
    if not late:
        return []
    arrived = st.get("inbox_arrived") if isinstance(st.get("inbox_arrived"), dict) else {}
    since = _utc_of(arrived.get("at"))
    began = since is None
    since = since or _utc_of(INBOX_BEGAN + "T00:00:00Z")
    days = (now - since).days
    if days < INBOX_SILENT_DAYS:
        return []
    n, lap, at = len(late), laptop_refused(laptop, now), (
        _utc_of(laptop.get("at")) if isinstance(laptop, dict) else None)
    did = (f": the laptop's last run, of {at:%Y-%m-%d %H:%M} UTC, "
           + (f"was refused by YouTube ({lap[1]}), and asks nothing until {lap[2]} UTC"
              if lap and lap[2] else f"was refused by YouTube ({lap[1]})" if lap
              else "found no yt-dlp there" if laptop.get("code") == 3
              else f"sent {laptop.get('sent') or 0}")
           if at else ": no record of the laptop's runs came down")
    return [(KIND_NOT_MOVING + "the captions inbox",
             f"Nothing has arrived in the captions inbox since "
             + (f"it began on {INBOX_BEGAN}" if began else f"{since:%Y-%m-%d}")
             + f" ({days} days), and {n} recording{'s' if n != 1 else ''} finished more than "
             f"{CAPTION_WAIT_DAYS} days ago wait{'' if n != 1 else 's'} for "
             f"{'their' if n != 1 else 'its'} start time{'s' if n != 1 else ''}{did}. The "
             "laptop's evening run (livestreams.py --to-inbox, from Task Scheduler at 7:30 pm) "
             "sends them, and they arrive again once that run is on, logged in and answered by "
             "YouTube.")]


def laptop_run_said(laptop, now):
    """[(kind, sentence)]: no record of the laptop's caption runs, or one
    more than LAPTOP_RUN_STALE_HOURS old; [] for a fresh one."""
    at = _utc_of(laptop.get("at")) if isinstance(laptop, dict) else None
    if at is None:
        return [(KIND_NOT_MOVING + "the laptop's caption runs not on record",
                 f"No record of the laptop's caption runs came down tonight "
                 f"({LAPTOP_RUN.as_posix()}): the captions inbox did not come down, or the "
                 "laptop's evening run (livestreams.py --to-inbox) has written none, so whether "
                 "it runs is not known. logs/captions-inbox.log on the laptop says what it last "
                 "did.")]
    hours = (now - at).total_seconds() / 3600
    if hours <= LAPTOP_RUN_STALE_HOURS:
        return []
    return [(KIND_NOT_MOVING + "the laptop's caption runs",
             f"The laptop's last caption run on record is of {at:%Y-%m-%d %H:%M} UTC, "
             f"{hours:.0f} hours ago: its evening run (livestreams.py --to-inbox, from Task "
             "Scheduler at 7:30 pm) has not reported for two evenings or more. It runs again "
             "when the laptop is on and logged in at 7:30 pm; logs/captions-inbox.log there "
             "says what it last did.")]


def recordings_waiting_long(st, now):
    """[(kind, sentence)]: finished recordings that were read and have no timestamp on the record, for more than three
    nights (captions_watch.waiting_long). Read-only, and a warning of the
    kind that never holds a night; proceedings.csv is read where it is on
    this machine and its half left out where it is not."""
    import captions_watch
    placed = captions_watch.placed_ids("proceedings.csv")
    # A meeting the calendar's notices show took up no bill can never have a
    # timestamp: it is left out, and the log says once how many and why.
    # Where the notices are not on this machine, or cannot say, it stays in.
    meetings = load_json(Path("meetings.json")) if Path("meetings.json").exists() else None
    left = []
    out = [(KIND_NOT_MOVING + "recordings read with no timestamp on the record", said)
           for said in captions_watch.waiting_long(
               st, placed, now, waiting_too=False, left_out=left,
               no_bill=captions_watch.no_bill_noticed(meetings))]
    if left:
        say(f"  {len(left)} recording{'s' if len(left) != 1 else ''} read from captions with no "
            f"timestamp on the record {'were' if len(left) != 1 else 'was'} left out of the "
            "warning: the calendar's notices for the meeting list no bill, so none could give "
            "one")
    elif meetings is None and out:
        say("  whether a recording read with no timestamp took up no bill could not be told: "
            "meetings.json is not here, so every one stays in the warning")
    return out


def not_moving(v, day, st, laptop, now=None, fetched=True):
    """[(kind, sentence)] for tonight's verdict `v` on the night of `day`
    ("YYYY-MM-DD"): each part of the record that has stood still for longer
    than it does (WHEN THE RECORD STOPS MOVING). `st` is the livestream
    state, `laptop` the laptop's caption-run record (laptop_run), and
    `fetched` whether the night took the day's data, and so brought the
    captions inbox down: only then is the laptop's record looked for. A
    signal that cannot be worked out is said in the log and left out."""
    from datetime import timezone
    now = now or datetime.now(timezone.utc)
    today = day_of(day)
    if today is None:
        return []
    out = []
    for name, said in (("the General Court's docket", lambda: docket_still(v, today)),
                       ("the database's pieces", lambda: db_missed_said(v.get(DB_MISSED))),
                       ("the laptop's share", lambda: laptop_share_behind(today)),
                       ("the captions inbox", lambda: inbox_silent(st, laptop, now)),
                       ("the laptop's caption runs",
                        lambda: laptop_run_said(laptop, now) if fetched else []),
                       ("recordings read with no timestamp on the record",
                        lambda: recordings_waiting_long(st, now))):
        try:
            out += said()
        except Exception as e:      # noqa: BLE001 -- a warning never stops the verdict
            say(f"  whether {name} stopped moving could not be worked out: "
                f"{type(e).__name__}: {e}", echo=False)
    return out


def not_moving_of(v):
    """[(kind, sentence)] a verdict's "not_moving" carries; [] for none."""
    got = v.get("not_moving") if isinstance(v, dict) else None
    return [(str(x[0]), str(x[1])) for x in got or []
            if isinstance(x, (list, tuple)) and len(x) == 2]


def take_lsrs(base=None):
    """Next session's bill requests into lsrs.json, whole or not at all, and a
    line saying what happened: "installed, ..." or "not taken: ...", with how
    many the CSV held, how many the page of every request listed and how many
    were taken from the page, where the fetch said so (lsrs_listed). The fetch
    runs here, in the working folder, so that a refusal it meets is recorded in
    the refusal record every other fetch reads. Where the requests gone would
    trip the guard, those of members not returning are set aside from its
    count (NEXT SESSION'S BILL REQUESTS), read from site/ or else from the
    site `base` serves (lsr_roster); the rest are counted as before."""
    before = LSRS.read_bytes() if LSRS.exists() else None
    old = load_json(LSRS) if before is not None else []
    old = old if isinstance(old, list) else []
    standing = {r.get("lsr") for r in old if isinstance(r, dict) and not r.get("withdrawn")}
    mark = len(LOG)
    rc = run(["fetch_lsrs.py"], "next session's bill requests, from the General Court")
    EXITS["fetch_lsrs.py"] = rc
    # What the fetch said of tonight's two lists, for the line (lsrs_listed).
    listed = lsrs_listed(LOG[mark:])
    new = load_json(LSRS)
    # A REQUEST THAT LEFT THE LIST AS A BILL IS NO WITHDRAWAL (the rehearsal of
    # 17 November 2026). fetch_lsrs marks every request gone from the list
    # withdrawn, the list being unable to tell a withdrawal from a request
    # filed as a bill (build_lsrs.became_bills tells them apart from the
    # bills). Counted here as withdrawals, a day the General Court files more
    # than a tenth of the standing requests as bills -- 48 House bills on 23
    # December 2024 -- would refuse the list, and every night after it, since
    # each compares with the list kept: no new request and no withdrawal
    # taken for the rest of the season. So a request whose year and number
    # the installed docket files a bill under is not counted.
    billed = billed_lsrs()
    left = [r for r in (new if isinstance(new, list) else [])
            if isinstance(r, dict) and r.get("withdrawn") and r.get("lsr") in standing]
    gone = [r for r in left if r.get("lsr") not in billed]
    most = max(LSR_GONE_FLOOR, LSR_GONE_MOST * len(standing))
    # Asked only where the guard would trip: a night of a few withdrawals
    # needs nobody's roster, and is said as it always was.
    aside, untold = ([], "")
    if rc == 0 and isinstance(new, list) and new and len(gone) > most:
        aside, untold = unreturned(gone, base)
    counted = [r for r in gone if r not in aside]
    who = lsr_sponsors(aside)
    why = ""
    if rc != 0:
        why = f"the fetch did not complete (exit {rc})"
    elif not isinstance(new, list) or not new:
        why = "the fetch wrote no requests"
    elif len(counted) > most:
        # The aside in brackets, where kind_of reads past them: the same
        # warning is the same kind whatever the election took.
        why = (f"it would newly withdraw {len(counted)} of the {len(standing)} standing requests"
               + (f" (beside {len(aside)} by members not returning: {who})" if aside else
                  f" (who is not returning could not be told: {untold})" if untold else ""))
    if why:
        if before is not None:
            tmp = LSRS.with_name(LSRS.name + ".part")
            tmp.write_bytes(before)
            os.replace(tmp, LSRS)
        else:
            LSRS.unlink(missing_ok=True)
        say(f"  bill requests not taken: {why}")
        return (f"not taken: {why}; "
                + (f"the earlier {len(standing)} kept" if before is not None else "none on file")
                + (f"; {listed}" if listed else ""))
    active = sum(1 for r in new if isinstance(r, dict) and not r.get("withdrawn"))
    filed = len(left) - len(gone)
    said = (f"installed, {active} requests (was {len(standing)})"
            + (f"; {listed}" if listed else "")
            + (f"; {filed} filed as bills" if filed else "")
            + (f"; {len(gone)} no longer listed, {len(aside)} of them by members not returning "
               f"(set aside from the check: {who})" if aside else
               f"; {len(gone)} newly withdrawn" if gone else ""))
    if aside:
        say(f"  bill requests {said}")
    return said


def lsrs_listed(lines):
    """What fetch_lsrs said of tonight's two lists -- how many requests the CSV
    held, how many the page of every request listed, how many were taken from
    the page (fetch_lsrs.LISTED, AND THE REQUESTS THE CSV DOES NOT HOLD) --
    from its stretch of LOG, for take_lsrs's line; "" where it said nothing
    of them."""
    try:
        import fetch_lsrs as FL
    except Exception:       # noqa: BLE001 -- the line's words never stop the night
        return ""
    said = [ln.strip()[len(FL.LISTED):] for ln in lines if ln.strip().startswith(FL.LISTED)]
    return said[-1] if said else ""


def unreturned(gone, base=None):
    """(the requests of `gone` by members not returning, what to say where
    that could not be told) for take_lsrs: build_lsrs.unreturned_of, the
    decision build_lsrs makes, on the roster lsr_roster finds. Nothing is set
    aside where it cannot be read, so the guard counts every request gone,
    as it did before."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gr-lsr-roster-") as tmp:
        site, untold = lsr_roster(base, Path(tmp))
        if site is None:
            return [], untold
        try:
            import build_lsrs
            aside, why = build_lsrs.unreturned_of(gone, site)
        except Exception as e:      # noqa: BLE001 -- a guard's helper never stops the night
            return [], f"{type(e).__name__}: {e}"
    return aside, ("" if aside else why)


def lsr_roster(base, into, timeout=60):
    """(a folder holding the site's roster files, what to say where there is
    none) for unreturned: site/ where it holds legislators.json -- the
    laptop, and any machine that built -- else LSR_ROSTER and LSR_ROSTER_MAY
    as `base` serves them, read into `into`: last night's, on GitHub's
    machine, whose site/ starts empty when this runs. LSR_ROSTER must each
    read as JSON; LSR_ROSTER_MAY are left out where production answers 404,
    as after 2 December, when the members-elect files retire."""
    if (Path("site") / "legislators.json").is_file():
        return Path("site"), ""
    if not base:
        return None, "no site/legislators.json here, and no site to read it from"
    for name in LSR_ROSTER + LSR_ROSTER_MAY:
        req = urllib.request.Request(f"{base.rstrip('/')}/{name}", headers={
            "User-Agent": "granite-record-selfcheck/1.0", "Cache-Control": "no-cache"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404 and name in LSR_ROSTER_MAY:
                continue
            return None, f"{base} answered {e.code} for {name}"
        except Exception as e:      # noqa: BLE001 -- unreadable is "could not be told"
            if name in LSR_ROSTER_MAY:
                continue
            return None, f"{name} from {base} could not be read ({type(e).__name__})"
        (into / name).write_bytes(body)
    return into, ""


def lsr_sponsors(rows, top=3):
    """'Joseph Barton 21, Victoria Sullivan 6, Tim McGough 6 and 25 others':
    the sponsors of `rows` as the list names them, the most requests first,
    for take_lsrs's line."""
    by = {}
    for r in rows:
        name = str(r.get("sponsor") or "").strip() or "no sponsor named"
        by[name] = by.get(name, 0) + 1
    ranked = sorted(by.items(), key=lambda x: (-x[1], x[0]))
    more = len(ranked) - top
    return (", ".join(f"{n} {k}" for n, k in ranked[:top])
            + (f" and {more} other{'s' if more != 1 else ''}" if more > 0 else ""))


def billed_lsrs(docket=Path("Docket.txt")):
    """{"2027-0001", ...}: each request number the installed docket files a
    bill under -- its session year and LSR, columns 0 and 1, the LSR as a
    request's number writes it, four digits -- for take_lsrs. Empty where no
    docket is installed."""
    out = set()
    try:
        with open(docket, encoding="utf-8-sig", errors="replace") as fh:
            for ln in fh:
                f = ln.split("|")
                if len(f) > 3 and f[0].strip().isdigit() and f[1].strip().isdigit() and f[3].strip():
                    out.add(f"{f[0].strip()}-{int(f[1]):04d}")
    except OSError:
        pass
    return out


def take_documents(v=None):
    """The General Court's list of its calendars and journals into
    archive/queue.csv, whole or not at all, and a line saying what happened:
    "installed, ...", "not taken: ..." or "not asked for: ...".

    fetch_calendar_archive.py --listing reads the two index pages -- four
    requests, under the lock this night holds -- and writes the queue with
    what is new added, and what each page listed, into the scratch folder.
    Both replace the installed copies only if the fetch exited 0 and its own
    judge() finds the list whole: every list read, none empty or sharply
    shorter than the page listed when it was last installed, every document
    on file still there at its own address, and each new address the General
    Court's own. The fetch runs here, in the working folder, so that a
    refusal it meets is recorded in the refusal record every other fetch
    reads.

    NOT ASKED AFTER A FETCH THAT DID NOT FINISH. The bill requests are asked
    of the same address a moment before this (EXITS). fetch_lsrs ends on 1,
    with no refusal recorded, when a connection is dropped or reset -- which
    its own docstring calls this address's way of refusing -- and the only
    thing between it and this step was the refusal record. So where that
    fetch did not complete, for whatever reason, the list waits for
    tomorrow: the lane's rule for a chain.

    SHORT THE SAME WAY, NIGHT AFTER NIGHT. `v` is the night's verdict, which
    carries documents_short from the night before: which documents a list
    came back without, as a digest, and for how many nights running. A list
    that is short and has nothing else wrong with it is counted there, and
    on night LIST_SAME_NIGHTS it is taken as the page's own.

    Every sentence this returns is this project's own -- counts and the
    lists' names -- because a warning is shown on the run's public page.
    """
    v = v if isinstance(v, dict) else {}
    SCRATCH.mkdir(exist_ok=True)
    new, listed = SCRATCH / DOCS.name, SCRATCH / DOCS_LISTED.name
    for f in (new, listed):
        f.unlink(missing_ok=True)
    try:
        import fetch_calendar_archive as CA
        # A DOCUMENT KEPT UNDER ITS SOURCE NAME, PUT UNDER THE ARCHIVE'S (25
        # November 2026): "HC 1.pdf", the 2027 session's first House Calendar,
        # which no reader of the calendars took for one. Before the list is
        # read, so the list is judged against the queue it is handed.
        renamed, unrenamed = CA.renumber(DOCS)
        for old, new_ in renamed:
            say(f"  the list of calendars and journals: {old} put under the archive's name, {new_}")
        for old in unrenamed:
            say(f"  the list of calendars and journals: {old} left under its own name: the "
                "archive's name for it is another document's", echo=False)
        was = CA.read_rows(DOCS)
    except Exception as e:                                      # noqa: BLE001
        say(f"  the list of calendars and journals not taken: {type(e).__name__}: {e}",
            echo=False)
        return "not taken: the night's own step for it failed; the list installed stays"
    kept = f"the earlier {len(was):,} kept" if was else "none on file"
    if EXITS.get("fetch_lsrs.py"):
        why = ("next session's bill requests were asked of the same address a moment "
               f"before and did not complete (exit {EXITS['fetch_lsrs.py']}), so nothing "
               "more is asked of it tonight")
        say(f"  the list of calendars and journals not asked for: {why}")
        return f"not asked for: {why}; {kept}"
    rc = run(["fetch_calendar_archive.py", "--listing", "--out", str(new)],
             "the calendars and journals the General Court lists")
    EXITS["fetch_calendar_archive.py"] = rc
    why, got, rec, settled = "", [], None, 0
    if rc == 2 and refusal.MARK.exists():
        # Only with the record on file: a script's own usage error ends on
        # 2 as well, and that is not the General Court saying no.
        why = drop_said()
    elif rc != 0:
        # The listing says why it stopped, in its own words (its Stop), and
        # only words of that kind are passed on: the run's page is public.
        said = (load_json(listed) or {}).get("stopped") if listed.exists() else None
        why = (f"the listing stopped: {said}"
               if isinstance(said, str) and re.fullmatch(r"[A-Za-z0-9 ,.:;'()/-]{1,200}", said)
               else f"the fetch did not complete (exit {rc})")
    else:
        try:
            got, rec, last = CA.read_rows(new), load_json(listed), load_json(DOCS_LISTED)
            if not got or not isinstance(rec, dict):
                why = "the fetch wrote no list"
            else:
                why = CA.judge(was, got, rec, last)
                short = CA.shortfall(was, rec, last)
                if why and short and not CA.judge(was, got, rec, last, shorter=True):
                    # Short, and nothing else wrong with it: which documents,
                    # and for how many nights running.
                    same = hashlib.sha256(json.dumps(sorted(
                        [list(k), sorted(gone)] for k, gone, _, _ in short)).encode()
                    ).hexdigest()[:16]
                    seen = v.get("documents_short")
                    seen = seen if isinstance(seen, dict) else {}
                    n = seen.get("nights")
                    nights = (n if isinstance(n, int) and seen.get("same") == same else 0) + 1
                    if nights >= LIST_SAME_NIGHTS:
                        why, settled = "", nights
                    else:
                        v["documents_short"] = {"same": same, "nights": nights}
                        why += (f" (night {nights} of the {LIST_SAME_NIGHTS} running after "
                                "which the same answer is taken as the page's own)")
        except Exception as e:                                  # noqa: BLE001
            say(f"  {type(e).__name__}: {e}", echo=False)
            why = "what the fetch wrote could not be read"
    if not why:
        try:
            DOCS.parent.mkdir(parents=True, exist_ok=True)
            os.replace(new, DOCS)
            os.replace(listed, DOCS_LISTED)
        except OSError as e:
            say(f"  {type(e).__name__}: {e}", echo=False)
            why = "the list could not be put in place"
    for f in (new, listed):
        f.unlink(missing_ok=True)
    if why:
        say(f"  the list of calendars and journals not taken: {why}")
        return f"not taken: {why}; {kept}"
    v.pop("documents_short", None)
    what = f"installed, {len(got):,} documents (was {len(was):,}): {CA.news(was, got)}"
    if settled:
        what += (f"; a list that came back short the same way {settled} nights running "
                 "is taken as the page's own")
    for name in CA.unanswered(rec):
        what += (f"; {name} was not answered, with none on file for it: taken as none "
                 "posted yet")
    say(f"  the list of calendars and journals: {what}")
    return what


def _text_beside(r):
    """Whether the text of a row's document is beside its PDF, and not empty."""
    try:
        return Path(r["path"]).with_suffix(".txt").stat().st_size > 0
    except (OSError, KeyError, TypeError):
        return False


def _docs_said(rows):
    """'House Calendar 2, Senate Journal 1': rows counted by list, in the
    lists' own order."""
    import fetch_calendar_archive as CA
    from collections import Counter
    by = Counter((r.get("chamber"), r.get("kind")) for r in rows)
    return ", ".join(f"{CA.SAID[k]} {by[k]}" for k in CA.SOURCES if by.get(k))


def take_document_files(dry_run=False):
    """The calendars and journals the night's list names and this disk does
    not hold, fetched; their text read; and the readers of that text which
    ask nobody run again where it changed (THE CALENDARS AND JOURNALS
    THEMSELVES). A record for the verdict's "document_files":

      wanted   how many waited, not on this disk, before the fetch
      fetched  how many arrived tonight
      remain   how many still wait
      said     the line on the run's page, in this project's own words
      warn     what the page warns of, or "" for nothing
      read     each reader run again: what take_json said of its file

    NOT ASKED AFTER A LIST THAT WAS NOT READ. The list's own fetch asks the
    same address a moment before (EXITS): where it did not complete, or was
    not asked for, nothing more is asked tonight -- the lane's rule for a
    chain, and the list's own warning already says why. Nor where this
    machine has no pdftotext: a document fetched and not read is a request
    for nothing, and every reader of these texts was written against that
    program's columns.
    """
    import fetch_calendar_archive as CA
    import extract_calendar_text as ET
    out = {"wanted": 0, "fetched": 0, "remain": 0, "said": "", "warn": "", "read": {}}

    def done(said, warn=False):
        out["said"] = said
        out["warn"] = said if warn else ""
        say(f"  the calendars and journals themselves: {said}")
        return out

    listing = EXITS.get("fetch_calendar_archive.py")
    if listing != 0:
        return done("not asked for: the list of them was not read tonight"
                    + (f" (exit {listing}), so nothing more is asked of the address"
                       if listing is not None else ""))
    try:
        want = [r for r in CA.load_queue() if r.get("state") == "wanted" and not CA.on_disk(r)]
    except Exception as e:                                      # noqa: BLE001
        say(f"  {type(e).__name__}: {e}", echo=False)
        return done("not asked for: the night's list of them could not be read", warn=True)
    out["wanted"] = out["remain"] = len(want)
    if not want:
        return done("none waits: every one the list names is on this disk or not to be had")
    if not ET.pdftotext():
        return done(f"not asked for: {len(want)} wait, and this machine has no pdftotext to "
                    "read them with", warn=True)
    most = DOCS_DRY_MOST if dry_run else DOCS_MOST
    rc = run(["fetch_calendar_archive.py", "--night", "--budget", str(most)],
             "the calendars and journals themselves, from the General Court")
    EXITS["fetch_calendar_archive.py --night"] = rc
    try:
        after = {CA._key(r): r for r in CA.load_queue()}
    except Exception as e:                                      # noqa: BLE001
        say(f"  {type(e).__name__}: {e}", echo=False)
        after = {}

    def now(r):
        return after.get(CA._key(r)) or r
    got = [r for r in want if now(r).get("state") == "held" and Path(r["path"]).exists()]
    remain = [r for r in want if now(r).get("state") == "wanted" and not CA.on_disk(now(r))]
    gone = [r for r in want if now(r).get("state") == "gone"]
    failed = [r for r in want if now(r).get("state") in ("wanted", "failed")
              and int(now(r).get("attempts") or 0) > int(r.get("attempts") or 0)]
    out.update(fetched=len(got), remain=len(remain))
    said = f"{len(got)} fetched" + (f" ({_docs_said(got)})" if got else "")
    if dry_run:
        said += f", at most {most} on a dry run, whose fetches are not kept"
    said += f"; {len(remain)} still to fetch"
    warn = ""
    if rc == 2 and refusal.MARK.exists():
        warn = drop_said(len(got))
    elif rc != 0:
        warn = f"the fetch stopped after {len(got)} (exit {rc}): it is asked again tomorrow"
    elif failed:
        warn = (f"{len(failed)} could not be fetched tonight ({_docs_said(failed)}); a document "
                "is asked for three times before it is left")
    elif not got and len(remain) == len(want):
        # A fetch that says it finished, with nothing fetched and nothing
        # failed, did nothing: that is not a quiet night.
        warn = f"none of the {len(want)} waiting was fetched, though the fetch says it finished"
    if gone:
        said += f"; {len(gone)} listed and not served ({_docs_said(gone)})"
    texted = []
    if got:
        run(["extract_calendar_text.py", "--layout-only"],
            "the text of the calendars and journals fetched tonight")
        texted = [r for r in got if _text_beside(r)]
        untexted = len(got) - len(texted)
        if untexted:
            said += f"; the text of {untexted} could not be read"
            warn = warn or (f"the text of {untexted} fetched tonight could not be read, so no "
                            "page reads them")
    # The readers, each where what it reads changed tonight.
    years = sorted({r["year"] for r in texted if (r["chamber"], r["kind"]) == ("H", "calendar")})
    calendars = any(r["kind"] == "calendar" for r in texted)
    readers = [(f"the House committees' reports in the calendars of {y}, read again",
                ["fetch_committee_reports.py", "--offline", "--text", "--year", y],
                "committee_reports.json", _bills_in, True) for y in years]
    if years:
        readers.append(("the amendments the House calendars print, read again",
                        ["extract_amendments.py", "--text"], "amendments.json", len, True))
    if calendars:
        readers.append(("the meetings the calendars announce, read again",
                        ["calendar_meetings.py"], "meetings.json", len, False))
    for label, args, path, count, seed in readers:
        key = path + (f" {args[-1]}" if path == "committee_reports.json" else "")
        out["read"][key], _rc = take_json(label, args, path, count, seed=seed)
    taken = [k for k, w in out["read"].items() if str(w).startswith("installed")]
    if taken:
        said += "; read again: " + ", ".join(taken)
    left = [k for k, w in out["read"].items() if not str(w).startswith("installed")]
    if left:
        said += "; not read again: " + ", ".join(left)
        warn = warn or (f"{', '.join(left)} not read again from what arrived tonight: "
                        + str(out["read"][left[0]]))
    out["said"] = (warn + "; " + said) if warn else said
    out["warn"] = out["said"] if warn else ""
    say(f"  the calendars and journals themselves: {out['said']}")
    return out


def take_lsr_texts(dry_run=False):
    """The texts next session's bill requests link that this disk does not
    hold, fetched and read (NEXT SESSION'S BILL REQUESTS' TEXTS). A record for
    the verdict's "lsr_texts", as take_document_files' is: wanted, fetched,
    remain, said, warn.

    NOT ASKED AFTER A REQUEST TONIGHT THAT DID NOT COMPLETE. The list, the
    calendars' listing and their drain ask the same address before this
    (EXITS); where any of them did not complete, or the list was not asked
    for, nothing more is asked tonight, and that step's own warning says why.
    Nor where this machine has no pdftotext: a text fetched and not read is a
    request for nothing."""
    import fetch_lsrs as FL
    import extract_calendar_text as ET
    out = {"wanted": 0, "fetched": 0, "remain": 0, "said": "", "warn": ""}

    def done(said, warn=False):
        out["said"], out["warn"] = said, (said if warn else "")
        say(f"  {KIND_LSR_TEXTS}{said}")
        return out

    if EXITS.get("fetch_lsrs.py") != 0:
        return done("not asked for: the request list was not read tonight")
    stopped = [f"{k} (exit {rc})" for k, rc in EXITS.items() if rc]
    if stopped:
        return done(f"not asked for: {stopped[0]} did not complete tonight, so nothing more is "
                    "asked of the address")
    try:
        want = FL.texts_wanted()
    except Exception as e:                                      # noqa: BLE001
        say(f"  {type(e).__name__}: {e}", echo=False)
        return done("not asked for: the request list or its record of texts could not be read",
                    warn=True)
    out["wanted"] = out["remain"] = len(want)
    if not want:
        linked = sum(1 for r in FL.load_rows() if r.get("text_pdf"))
        return done(f"none waits: every one of the {linked} the list links is on this disk"
                    if linked else "none waits: the list links no request's text yet")
    if not ET.pdftotext():
        return done(f"not asked for: {len(want)} wait, and this machine has no pdftotext to read "
                    "them with", warn=True)
    most = LSR_TEXTS_DRY_MOST if dry_run else LSR_TEXTS_ONCE.get(
        datetime.now().strftime("%Y-%m-%d"), LSR_TEXTS_MOST)
    was = FL.load_state()
    tried = {n: int((was.get(n) or {}).get("attempts") or 0)
             if (was.get(n) or {}).get("url") == u else 0 for n, u in want}
    rc = run(["fetch_lsrs.py", "--texts", "--night", "--budget", str(most)],
             "next session's bill requests' texts, from the General Court")
    EXITS["fetch_lsrs.py --texts"] = rc
    run(["fetch_lsrs.py", "--read-texts"], "the text of the bill requests fetched tonight")
    try:
        state, after = FL.load_state(), FL.texts_wanted()
    except Exception as e:                                      # noqa: BLE001
        say(f"  {type(e).__name__}: {e}", echo=False)
        state, after = {}, want
    now = {n: state.get(n) or {} for n, _u in want}
    got = [n for n, u in want if now[n].get("state") == "held" and now[n].get("url") == u]
    unread = [n for n in got if now[n].get("text") == "none" or not (FL.TEXTS / f"{n}.txt").is_file()]
    gone = [n for n, _u in want if now[n].get("state") == "gone"]
    failed = [n for n, _u in want if now[n].get("state") in ("wanted", "failed")
              and int(now[n].get("attempts") or 0) > tried[n]]
    out.update(fetched=len(got), remain=len(after))
    said = (f"{len(got)} fetched" + (f", at most {most} on a dry run, whose fetches are not kept"
                                     if dry_run else "") + f"; {len(after)} still to fetch")
    warn = ""
    if rc == 2 and refusal.MARK.exists():
        warn = drop_said(len(got))
    elif rc != 0:
        warn = f"the fetch stopped after {len(got)} (exit {rc}): it is asked again tomorrow"
    elif failed:
        warn = (f"{len(failed)} could not be fetched tonight ({', '.join(failed[:4])}); a text "
                "is asked for three times before it is left")
    elif not got and not gone:
        warn = f"none of the {len(want)} waiting was fetched, though the fetch says it finished"
    if gone:
        said += f"; {len(gone)} linked and not served ({', '.join(gone[:4])})"
    if unread:
        said += f"; the text of {len(unread)} could not be read"
        warn = warn or (f"the text of {len(unread)} fetched tonight could not be read "
                        f"({', '.join(unread[:4])}), so no page shows it")
    out["said"] = (warn + "; " + said) if warn else said
    out["warn"] = out["said"] if warn else ""
    say(f"  {KIND_LSR_TEXTS}{out['said']}")
    return out


def take_views(views, label, shrink=SWAP_SHRINK, not_again=False, together=False):
    """The study committees' views from the database, whole or not at all.

    fetch_archive_db.py writes straight over db/<view>.psv and exits 0 even
    when a view fails, so it is run in a scratch folder, and each view replaces
    the installed copy only if the query succeeded, the file holds exactly the
    rows the query counted, and it is not more than `shrink` smaller than what
    it replaces (any fall, on the New term run; never empty, but as below).
    The views' entries in db/_manifest.json follow them in; the calendar
    reads the meetings' date from there. {view: what happened}.

    together, for the current term's views (TERM_VIEWS, whose block says
    why): all of `views` go in or none does, the fall is judged against the
    installed copy's rows of the same term, and a set of a later term than the
    installed files' waits for the New term run (take_together, term_set).
    And a view that came back with no rows may go in with them, where its
    query succeeded, its file is empty and the fetch finished: term_set takes
    it only for a term its installed copy holds none of (TAKEN_EMPTY).

    Not asked at all while a hold on the host stands (STUDY_HELD), or, with
    not_again, on a night the database was asked for the day's files and did
    not give them (STUDY_NOT_AGAIN).
    """
    import probe_db
    held = probe_db.hold_standing()
    if held or not_again:
        # No more queries of that host, from anything, while its hold stands;
        # and none the same night it failed the day's files, hold or no hold.
        say("  not asked: " + (probe_db.hold_sentence(held) if held else
                               "the database did not give the day's files earlier tonight"),
            echo=False)
        out = {v: STUDY_HELD if held else STUDY_NOT_AGAIN for v in views}
        for v, what in out.items():
            say(f"  {v}: {what}")
        return out
    scratch = SCRATCH / "views"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    rc = run(["fetch_archive_db.py", "--refetch"] + [x for v in views for x in ("--only", v)],
             label, cwd=scratch)
    man = load_json(scratch / "db" / "_manifest.json") or {}
    installed_man = load_json(Path("db") / "_manifest.json") or {}
    # THE COLUMNS AS WELL AS THE ROWS. The dump has no header row: every
    # reader maps a line by db/_columns.json's order, which is not swapped in
    # with the view, so a view whose columns came back in another order or
    # number would be read with the wrong names. Refused, as a short one is.
    cols_new = load_json(scratch / "db" / "_columns.json") or {}
    cols_old = load_json(Path("db") / "_columns.json") or {}
    took, out, ready = False, {}, []
    for v in views:
        new, old = scratch / "db" / f"{v}.psv", Path("db") / f"{v}.psv"
        entry = man.get(v) or {}
        # NONE, AS AN ANSWER (TERM_VIEWS's block, 16 October 2026). Only for
        # the views taken together, where term_set can tell a turned set from
        # a failed one; and only where the query's own count is a plain 0, it
        # recorded no error, and the fetch finished: a run cut short leaves a
        # view unasked or half written, and "none" read from that is a guess.
        # The file is held to that count below, as every view's is.
        none = (together and type(entry.get("rows")) is int and entry["rows"] == 0
                and not entry.get("error") and new.exists() and rc == 0)
        if not none and (entry.get("error") or not new.exists() or not entry.get("rows")):
            out[v] = ("not taken: " + str(entry.get("error") or f"nothing came back (exit {rc})"))[:240]
            continue
        if cols_old.get(v) and cols_new.get(v) != cols_old.get(v):
            out[v] = "not taken: its columns are not the ones db/_columns.json reads it by"
            continue
        rows = count_lines(new)
        if rows != entry["rows"]:
            out[v] = (f"not taken: the file holds {rows:,} lines and the query "
                      f"counted {entry['rows']:,}")
            continue
        # count_lines counts line ends, and a file of bytes with none in them
        # counts 0: the query's none is an empty file and nothing else.
        if none and new.stat().st_size:
            out[v] = "not taken: the query counted no rows and the file is not empty"
            continue
        was = count_lines(old) if old.exists() else 0
        if together:
            ready.append((v, new, old, entry, rows, was))
            continue
        if was and rows < was * (1 - shrink):
            out[v] = f"not taken: {rows:,} rows against {was:,} installed"
            continue
        old.parent.mkdir(exist_ok=True)
        os.replace(new, old)
        installed_man[v] = entry
        took = True
        out[v] = f"installed, {rows:,} rows (was {was:,})"
    if together and ready:
        for v, entry in take_together(views, ready, out, cols_new, cols_old, shrink,
                                      scratch / "was"):
            installed_man[v] = entry
            took = True
    if took:
        write_json(Path("db") / "_manifest.json", installed_man)
    shutil.rmtree(scratch, ignore_errors=True)
    out = {v: out[v] for v in views if v in out}
    for v, what in out.items():
        say(f"  {v}: {what}")
    return out


# THE TERM A ROW IS OF, for the views taken together (TERM_VIEWS). Legislation
# says it in its session year and CandH_Reports in its release date, the
# columns freeze_term.VIEW_YEAR names. LegislationText says it only in
# SessionID, an internal number: 6 on all 6,825 rows of 8 September, and 6 on
# every row of DocumentVersion as well, stamped from 2015 to 2024 -- so whether
# it moves when the term turns is not known, and a rule resting on it would
# refuse the new term's printings for good if it does not. A printing states
# its own session under its heading instead ("2025 SESSION  25-0215" in the
# dump's Text column, which keeps a line break as a space). Measured on the
# dump of 8 September: 4,802 of the 6,825 rows state it, within the first 335
# characters; the 2,023 that do not are the Office of Legislative Services'
# amendment releases (2,009) and the housekeeping and memorial resolutions,
# whose printings carry no heading. The only other year before the word that
# the first 2,000 characters of any row hold, "the Rules of the 2024 session"
# and "the 2026 session of the general court", is in lower case, and the
# pattern does not read it.
PRINTED_SESSION = re.compile(r"(?<![\w-])(20\d\d)\s+SESSION\b")
PRINTED_WITHIN = 2000


def view_terms(path, columns, view):
    """{term: rows} of a dumped view, by the term each row says it is of (the
    block above), and under "" the rows that say none or are not as wide as
    the view."""
    import freeze_term as FT
    import proceedings as P
    text = columns.index("Text") if view == "LegislationText" and "Text" in columns else None
    out = {}
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for line in fh:
            if not line.strip():
                continue
            f = line.rstrip("\r\n").split("|")
            if view == "LegislationText":
                m = (PRINTED_SESSION.search(f[text][:PRINTED_WITHIN])
                     if text is not None and len(f) == len(columns) else None)
                year = m.group(1) if m else ""
            else:
                year = FT.row_part(f, columns, view)
            t = P.term_of(year) if re.fullmatch(r"\d{4}", year) else ""
            out[t] = out.get(t, 0) + 1
    return out


def by_term(rows, fold):
    """view_terms' count, with the rows that say no term counted as `fold`'s:
    within one term, the whole view, as it was weighed before."""
    out = {t: n for t, n in rows.items() if t}
    if rows.get(""):
        out[fold] = out.get(fold, 0) + rows[""]
    return out


def term_set(views, fresh, have, shrink, session=""):
    """{view: why it is not taken}, of the term's views judged as one record of
    one term; {} where every one may go in. `fresh` and `have` are each view's
    view_terms, tonight's and the installed copy's ({} where there is none);
    the first of `views` is the record the others are filed against, and
    `session` the term of the installed day files (proceedings.session_term),
    or "" where none says.

    A text or a report of a term the first does not hold refuses the set
    whole: it would be filed under another term's bill. So does a first that
    holds a later term than `session` and none of it: the views turn after the
    New term run, not before (TERM_VIEWS's block). Otherwise each view's rows
    of every term the first holds are weighed against the installed copy's
    rows of that term, as fetch_reports_db.shrunk weighs its file: a view that
    has turned, whose new term the installed copy holds none of, is not
    refused for being smaller than the old one.

    A view after the first that holds no row at all ({} in `fresh`) is taken
    only where the installed copy holds no row of any term the first holds:
    the set has turned, and its term has none yet. Where the installed copy
    holds rows of one, the view is refused, and the set with it (TERM_VIEWS's
    block). The first is never taken empty."""
    first = views[0]
    # THE FIRST IS NEVER TAKEN EMPTY (16 October 2026): it is what says which
    # term the set is, and with no row of it nothing does.
    if not fresh[first]:
        return {v: f"not taken: {first} came back with no rows, and it is the record the others "
                   "are filed against" for v in views}
    stated = {v: {t for t in fresh[v] if t} for v in views}
    stray = [(v, sorted(stated[v] - stated[first])) for v in views[1:]
             if stated[v] - stated[first]]
    # SHORT, BECAUSE THE PAGE CUTS AT 300 (16 October 2026). term_warned puts
    # each of these after a sentence of its own and cuts the whole at 300
    # characters, and the run's page is public: the first wording of this one,
    # which explained the id, was cut off mid-word there. Views that stray to
    # the same terms are named together for the same reason.
    if stray:
        alike = {}
        for v, t in stray:
            alike.setdefault(", ".join(t), []).append(v)
        said = "; ".join(f"{' and '.join(vs)} hold{'s' if len(vs) == 1 else ''} rows of {t}"
                         for t, vs in alike.items())
        return {v: f"not taken: {said}, and {first} none; they are one term's record"
                for v in views}
    terms = stated[first]
    if not terms:
        return {v: f"not taken: no row of {first} says which term it is of" for v in views}
    if session and session not in terms and max(terms) > session:
        return {v: (f"not taken: {first} holds {max(terms)} and none of {session}, the installed "
                    "files' term; the views turn after the New term run") for v in views}
    out = {}
    for v in views:
        # THE ROWS THAT SAY NO TERM go with the term both copies hold, where
        # they hold one (16 October 2026, the review). Counted with the fresh
        # view's newest instead, one printing of 2027 in LegislationText,
        # beside a Legislation holding both terms, moved the 2,023 of its
        # 6,825 rows that say no term off 2025-2026 tonight and not in the
        # installed copy: 4,802 weighed against 6,825, 25 rows short of a
        # refusal that would have misstated the installed count. Where the
        # copies share no term the view has turned, and each side's go with
        # its own newest, as before.
        mine, kept = stated[v], {t for t in have[v] if t}
        both = mine & kept
        now = by_term(fresh[v], max(both or mine or terms))
        was = by_term(have[v], max(both or kept or terms))
        if not fresh[v]:
            # EMPTY: A NEW TERM'S, OR A FAILURE (16 October 2026). The installed
            # copy's rows that say no term are counted with its own newest, or
            # with the set's where it states none, as the fall below counts
            # them: an installed copy that cannot say which term its rows are
            # of is not one that holds none of this term's.
            held = [(t, was[t]) for t in sorted(terms) if was.get(t)]
            if held:
                out[v] = (f"not taken: it came back with no rows, and the installed copy holds "
                          f"{held[-1][1]:,} of {held[-1][0]}; an empty view of the term it holds "
                          "is a failure, not a new term")
            continue
        for t in sorted(terms):
            if was.get(t) and now.get(t, 0) < was[t] * (1 - shrink):
                out[v] = f"not taken: {now.get(t, 0):,} rows of {t} against {was[t]:,} installed"
                break
    return out


def keep_aside(path, aside):
    """A second name for `path` in the folder `aside`: a hard link where the
    disk allows one, which costs nothing, and otherwise a copy."""
    dest = aside / path.name
    try:
        os.link(path, dest)
    except OSError:
        shutil.copy2(path, dest)
    return dest


def swap_together(pairs, aside):
    """Each new file of `pairs` [(new, installed)] in place of its installed
    copy, all or none: a second name for each installed copy is kept in
    `aside` first, and put back over any already replaced if a move fails.
    None, or what failed, for the log.

    KEPT, NOT MOVED (16 October 2026, the review). The first version moved the
    installed copies into `aside` and then the new ones in, so a night killed
    between the two left db/<view>.psv missing, and the next take_views begins
    by deleting the scratch folder `aside` is in. Now every installed copy is
    where it was until the new one replaces it in a single os.replace, and
    `aside` holds only spare names."""
    aside.mkdir(parents=True, exist_ok=True)
    kept, placed = {}, []
    try:
        for _new, old in pairs:
            if old.exists():
                kept[old] = keep_aside(old, aside)
        for new, old in pairs:
            old.parent.mkdir(parents=True, exist_ok=True)
            os.replace(new, old)
            placed.append(old)
        return None
    except OSError as e:
        failed = f"{type(e).__name__}: {e}"
    try:
        for old in placed:
            if old in kept:
                os.replace(kept[old], old)
            else:
                old.unlink()
    except OSError as e:
        return f"{failed}; and putting the installed copies back failed: {type(e).__name__}: {e}"
    return failed


def take_together(views, ready, out, cols_new, cols_old, shrink, aside):
    """take_views' `together`: the views of `ready` -- each that came back
    whole, or empty as its query counted, as (view, new, old, entry, rows,
    was) -- in place if every one of `views` came back and term_set refuses
    none, and otherwise none of them. Says in `out` what became of each, an
    empty one put in as TAKEN_EMPTY; [(view, entry)] of those put in."""
    import proceedings as P
    came = [r[0] for r in ready]
    held = [v for v in views if v not in came]
    fresh, have = {}, {}
    if not held:
        cols = {v: cols_new.get(v) or cols_old.get(v) or [] for v in came}
        fresh = {v: view_terms(new, cols[v], v) for v, new, *_ in ready}
        have = {v: view_terms(old, cols[v], v) if old.exists() else {} for v, _n, old, *_ in ready}
        why = term_set(views, fresh, have, shrink, session=P.session_term())
        out.update(why)
        held = [v for v in views if v in why]
    if held:
        for v in came:
            out.setdefault(v, f"not taken: {' and '.join(held)} "
                              f"{'was' if len(held) == 1 else 'were'} not, and the term's "
                              "views go in together or not at all")
        return []
    failed = swap_together([(new, old) for _v, new, old, *_ in ready], aside)
    if failed:
        say(f"  {failed}", echo=False)
        back = "putting the installed copies back failed" not in failed
        for v in came:
            out[v] = ("not taken: the views could not be put in place together"
                      + ("" if back else ", and the installed copies were not all put back"))
        return []
    turned = ", ".join(sorted(t for t in fresh[views[0]] if t))
    for v, _n, _o, entry, rows, was in ready:
        newest = max((t for t in fresh[v] if t), default="")
        mine = {t for t in have[v] if t}
        if not fresh[v]:
            out[v] = (f"{TAKEN_EMPTY} (was {was:,}): {turned} has none yet, and the copy it "
                      "replaced held none of it")
            continue
        out[v] = f"installed, {rows:,} rows (was {was:,})" + (
            f": it holds {newest}, of which the copy it replaced held none"
            if newest and mine and newest not in mine else "")
    return [(v, entry) for v, _n, _o, entry, *_ in ready]


def take_json(label, args, installed, count, seed=False, shrink=SWAP_SHRINK):
    """One fetch that writes one JSON file, whole or not at all.

    The fetch writes into the scratch folder (--out); the result replaces
    `installed` only if the fetch exited 0, the file parses, count() finds
    something in it, and it is not more than `shrink` smaller than the copy it
    replaces. seed copies the installed file in first, for a fetch that merges
    into what is already there. (what happened, exit status of the fetch)
    """
    def n(d):
        try:
            return count(d) if d is not None else 0
        except (TypeError, AttributeError):
            return 0

    installed = Path(installed)
    SCRATCH.mkdir(exist_ok=True)
    new = SCRATCH / installed.name
    new.unlink(missing_ok=True)
    if seed and installed.exists():
        shutil.copyfile(installed, new)
    rc = run(args + ["--out", str(new)], label)
    got = load_json(new) if new.exists() else None
    was = n(load_json(installed)) if installed.exists() else 0
    if rc != 0 or got is None:
        what = f"not taken: the fetch exited {rc}" + ("" if got is not None else ", no file")
    elif not n(got):
        what = "not taken: it came back empty"
    elif was and n(got) < was * (1 - shrink):
        what = f"not taken: {n(got):,} against {was:,} installed"
    else:
        installed.parent.mkdir(parents=True, exist_ok=True)
        os.replace(new, installed)
        what = f"installed, {n(got):,} (was {was:,})"
    new.unlink(missing_ok=True)
    say(f"  {installed}: {what}")
    return what, rc


def _bills_in(d):
    """The bills of every term a term-keyed file holds: what take_json weighs
    a fetch of one by."""
    return sum(len(v) for v in d.values() if isinstance(v, (dict, list))) if isinstance(d, dict) \
        else 0


def take_term_data(not_again=False):
    """The current term's views and files from the database (TERM_VIEWS,
    TERM_FILES), each whole or not at all, and the views all three or none:
    {piece: what happened}. Each file's fetch merges into the copy at its
    --out, so the installed copy is seeded in first, and the archived terms it
    holds stay."""
    import probe_db
    say("\n--- the current term's data, from the General Court's database ---")
    out = dict(take_views(TERM_VIEWS, "the current term's bills, texts and hearing reports, from "
                                      "the database", not_again=not_again, together=True))
    held = probe_db.hold_standing()
    for label, script, path in TERM_FILES:
        if held or not_again:
            out[path] = STUDY_HELD if held else STUDY_NOT_AGAIN
            say(f"  {path}: {out[path]}")
            continue
        out[path], _rc = take_json(label, [script], path, _bills_in, seed=True)
    return out


def term_warned(v):
    """[(kind, sentence)] for each piece of the current term's data not taken
    tonight, of a kind that never holds the night (KIND_TERM_DATA). One that
    was not asked for -- a hold on the host, or the day's files already failed
    there tonight -- says so as well: the copy the night went out with is an
    older one either way.

    And one taken with no rows (TAKEN_EMPTY), as the empty view of a new term
    it is: the night went out with no row of it, and the run's page says so in
    as many words rather than leave an "installed" to stand for it (16
    October 2026). Its kind is its own, and like the rest it never holds."""
    got = v.get("term_data") if isinstance(v.get("term_data"), dict) else {}
    out = []
    for piece, what in got.items():
        what = str(what)
        if what.startswith(TAKEN_EMPTY):
            out.append((KIND_TERM_DATA + f"{piece} taken with no rows",
                        f"the current term's {piece} came back from the General Court's database "
                        f"with no rows, and were taken as the empty view of a new term: {what}"
                        [:300]))
        elif not what.startswith("installed"):
            out.append((KIND_TERM_DATA + str(piece), f"the current term's {piece} were not taken "
                        "from the General Court's database tonight, and the site went out with "
                        f"the copy it had: {what}"[:300]))
    return out


def captions_compared(work="work", markers="candidate_segments.json"):
    """(compared, recordings): the late-caption check, as the build makes it.

    build_site_v2.withhold_late_captions withholds every time read off a
    caption track that stops well short of its recording -- 156 of them on
    18 recordings when CLOUD_MOVE.md measured it -- and it can only do that by
    reading where each track stops. A recording with no caption file is not
    compared, its times go out as they are, and the build prints one line.
    The same recordings, the same question, asked here so that the night can
    refuse to send a build to production that left them unchecked, rather
    than print a line about it. caption_span.last_cue reads the caption file
    itself; the laptop's summary of them (caption_spans.json, being written
    elsewhere) is what will let GitHub's machine pass this, and it has to be
    read there, through out_of_step, for this to see it.
    """
    import caption_span
    vids = set()
    w = Path(work)
    if w.is_dir():
        vids |= {f.stem for f in w.glob("*.json")}
        vids |= {d.name for d in w.iterdir() if d.is_dir() and (d / "segments.json").exists()}
    marks = load_json(markers) or {}
    vids |= {k for k in marks if not str(k).startswith("_")}
    if not vids:
        return 0, 0
    _late, compared, _undated = caption_span.out_of_step(vids, work)
    return compared, len(vids)


def tracked_changes():
    """(code, data): tracked files that differ from the commit, by kind.

    The day's files snapshot_gencourt.py installs are left out: installing
    them is the night's job, and two of them are tracked.
    """
    import snapshot_gencourt
    ours = set(snapshot_gencourt.FILES) | {name for _, name in snapshot_gencourt.EXTRA}
    try:
        r = child.run(["git", "status", "--porcelain", "--untracked-files=no"],
                      capture_output=True)
    except OSError as e:
        return [f"(git would not run: {e})"], []
    if r.returncode != 0:
        return [f"(git status exit {r.returncode})"], []
    code, data = [], []
    for ln in (r.stdout or "").splitlines():
        p = ln[3:].strip().strip('"').split(" -> ")[-1]
        if not p or p in ours:
            continue
        is_code = p.lower().endswith(CODE_SUFFIXES) or p.startswith(("functions/", ".github/"))
        (code if is_code else data).append(p)
    return code, data


def live_fingerprint(base, timeout=180):
    """fingerprint() of what `base` serves now, or None if it could not be read.

    The same files, so the two compare: equal means production already
    serves this build, and there is nothing to approve. meta.json first,
    because the rest are the files the served meta.json names (fingerprinted).

    And, beside the fingerprint, into SERVED for the gate: each bill list it
    read, by its path, as bytes, or None where production answered 404
    ("files"); "whole" once every file was read, so that a list production's
    meta.json does not name is known to be one production does not have; and
    the commit production's build.json names (served_commit), asked for last
    and only once the fingerprint was read whole.
    """
    SERVED.clear()
    files = SERVED["files"] = {}
    h = hashlib.sha256()
    names, meta = ["meta.json"], None
    while names:
        name = names.pop(0)
        req = urllib.request.Request(f"{base.rstrip('/')}/{name}", headers={
            "User-Agent": "granite-record-selfcheck/1.0", "Cache-Control": "no-cache"})
        body, found = b"", True
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                h.update(body)
        except urllib.error.HTTPError as e:
            if e.code != 404:           # a 404 is passed over, as fingerprint()
                return None             # passes over a missing file
            found = False
        except Exception:               # noqa: BLE001 -- unreadable is "may differ"
            return None
        if name.startswith("idx/"):
            files[name] = body if found else None
        if meta is None:
            meta = _meta_of(body) if body else {}
            names = fingerprinted(meta)[1:]
    SERVED["whole"] = True
    record = served_record(base, timeout)
    SERVED["commit"] = commit_in(record)
    # Production's tree hash (TREE_KEY), of the whole site where the
    # fingerprint is of five kinds of file. Present in SERVED even where it is
    # None, which says "read, and not there": a build published before the
    # hash existed.
    SERVED["tree"] = tree_in(record)
    return h.hexdigest()[:16]


def served_record(base, timeout=60):
    """The dict `base`'s build.json holds, or None: where it cannot be read or
    is not JSON (a web page wearing its name)."""
    req = urllib.request.Request(f"{base.rstrip('/')}/{BUILD_RECORD}", headers={
        "User-Agent": "granite-record-selfcheck/1.0", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read(BUILD_RECORD_MOST))
    except Exception:                   # noqa: BLE001 -- unreadable is "not known"
        return None
    return d if isinstance(d, dict) else None


def commit_in(record):
    c = record.get("commit") if isinstance(record, dict) else None
    return c if isinstance(c, str) and COMMIT.fullmatch(c) else None


def tree_in(record):
    t = record.get(TREE_KEY) if isinstance(record, dict) else None
    return t if isinstance(t, str) and TREE.fullmatch(t) else None


def served_commit(base, timeout=60):
    """The commit `base`'s build.json names, or None: where it cannot be read,
    is not JSON (a web page wearing its name), or names no commit -- a build
    published before 6 October 2026, or from the laptop."""
    return commit_in(served_record(base, timeout))


def review_line(v, dry_run):
    """The gate's one line on the run's page, for a verdict that carries a
    review; "" for one that does not (a night that did not build). Each
    reason is a sentence of this file's own, from its own counts and the
    project's public commit ids: the page is public."""
    r = v.get("review") if isinstance(v.get("review"), dict) else None
    if not r:
        return ""
    if not v.get("publishable"):
        return REVIEW_NOT_FOR
    lines = REVIEW_DRY if dry_run else REVIEW_LINES_ON if gate_on() else REVIEW_LINES
    if r.get("needed"):
        return lines[1].format(why="; ".join(str(x) for x in r.get("why") or []))
    return lines[0]


def gate_on():
    """Whether the workflow says it routes the publish job by the gate
    (GATE_ENV); anything but "on" is shadow."""
    return os.environ.get(GATE_ENV) == GATE_ON


def code_differs(sha, served):
    """True where tonight's commit and the one production's build names are
    both known and differ, False where both are known and the same, and None
    where either is not known."""
    if not COMMIT.fullmatch(str(sha or "")) or not COMMIT.fullmatch(str(served or "")):
        return None
    return sha != served


# A RELEASE PROVEN BY ITS DRY RUN (15 October 2026, the person's decision:
# "It should clear if the dry run came back clean"). The first night after a
# release waits for a person (REVIEW_RELEASE), so a merge was approved twice:
# once as the release and again as its first night. Where the newest dry
# run's verdict (DRY_VERDICT, which state-down brings) is of exactly tonight's
# commit, built and CLEAN, and closed within DRY_PROVEN_HOURS, that one reason
# is let go and the verdict says by which run (release_proven). Only the
# newest dry run's verdict is kept, so a release is proven this way only when
# nothing else was dry-run between it and tonight; otherwise the night waits,
# as before. Never a New term run, and never the reasons that a commit is not
# known: only "tonight's code is not production's". Since 15 October a dry
# run is not clean when a check of its build failed (BUILT_CHECKS), so a
# release that breaks one is never proven.
DRY_PROVEN_HOURS = 48


def proven_by_dry_run(sha, now=None):
    """{"run_id", "closed"} of the dry run that proves tonight's commit (the
    newest dry run's verdict, of this commit, built and CLEAN, closed within
    DRY_PROVEN_HOURS), or None."""
    d = load_json(DRY_VERDICT)
    if not isinstance(d, dict) or not COMMIT.fullmatch(str(sha or "")):
        return None
    if d.get("sha") != sha or not d.get("clean") or not d.get("built") \
            or not (d.get("asked") or {}).get("dry_run"):
        return None
    try:
        closed = datetime.fromisoformat(str(d.get("closed") or d.get("finished") or ""))
    except ValueError:
        return None
    from datetime import timedelta
    if not timedelta(0) <= (now or datetime.now()) - closed <= timedelta(hours=DRY_PROVEN_HOURS):
        return None
    return {"run_id": str(d.get("run_id") or ""), "closed": closed.isoformat(timespec="seconds")}


def release_reasons(sha, served):
    """The gate's second reason, as a list: [] on a night whose code is the
    code of the build production serves; one sentence where it is not, or
    where either commit is not known."""
    if not COMMIT.fullmatch(str(sha or "")):
        return [REVIEW_SHA_UNKNOWN]
    if not COMMIT.fullmatch(str(served or "")):
        return [REVIEW_LIVE_UNKNOWN]
    if code_differs(sha, served):
        return [REVIEW_RELEASE.format(tonight=sha[:12], served=served[:12])]
    return []


def bill_rows(raw):
    """{bill: its row as canonical JSON} of a bill list's bytes, the bill by
    its id and year (a term's two sessions may share a number); {} for none.
    A key that repeats keeps every row, in order."""
    rows = json.loads(raw) if raw else []
    if not isinstance(rows, list):
        raise ValueError("a bill list that is not a list")
    out = {}
    for r in rows:
        s = json.dumps(r, sort_keys=True, ensure_ascii=False)
        k = f"{r.get('id')}|{r.get('year')}" if isinstance(r, dict) and r.get("id") else s
        while k in out:
            k += "+"
        out[k] = s
    return out


def size_reasons(site, served, differs):
    """(reasons, measured): the gate's third reason, a night that changed far
    more than a data night does, from tonight's bill lists and production's
    copies (served["files"]). `measured` is recorded on every night: the
    current term, its bills, how many of their rows changed against
    production's, the finished terms whose lists differ, and the lists that
    could not be read. The reasons are given only where `differs` is not True
    (code_differs): a release waits anyway, and rewrites what it likes. A
    release a dry run has proven does not wait, so judge() passes False for it
    and it is measured like a data night."""
    site = Path(site)
    mp = site / "meta.json"
    meta = _meta_of(mp.read_bytes()) if mp.exists() else {}
    terms = sorted({n[len("idx/"):-len(".json")] for n in SR.bill_index_files(meta)
                    if SR.TERM_FILE.fullmatch(n[len("idx/"):-len(".json")])})
    if not terms:
        raise ValueError("tonight's meta.json names no term")
    files = served.get("files") if isinstance(served.get("files"), dict) else {}

    def theirs(t):
        # Production's copy: bytes, None where it has none, or "unread".
        name = f"idx/{t}.json"
        if name in files:
            return files[name]
        return None if served.get("whole") else "unread"
    unread, differ = [], []
    for t in terms[:-1]:
        got = theirs(t)
        if got == "unread":
            unread.append(t)
        elif got != (site / "idx" / f"{t}.json").read_bytes():
            differ.append(t)
    newest, n, of = terms[-1], None, None
    got = theirs(newest)
    if got == "unread":
        unread.append(newest)
    else:
        mine, prod = bill_rows((site / "idx" / f"{newest}.json").read_bytes()), bill_rows(got)
        n, of = sum(1 for k in mine.keys() | prod.keys() if mine.get(k) != prod.get(k)), len(mine)
    measured = {"term": newest, "bills": of, "rows_changed": n, "finished_differ": differ,
                "unread": unread}
    if differs:
        return [], measured
    why = []
    if unread:
        why.append(REVIEW_UNREAD.format(terms=", ".join(unread)))
    if differ:
        why.append(REVIEW_FINISHED.format(terms=", ".join(differ)))
    if n is not None and n > REVIEW_ROWS_MOST:
        why.append(REVIEW_ROWS.format(n=n, of=of, term=newest, most=REVIEW_ROWS_MOST))
    return why, measured


def kind_of(said):
    """A warning's words as a kind: without anything in brackets (an exit
    status, a count), what comes before its first ";" (where the sentences
    here put what was kept), with every number as "#", the singular and plural
    of a count made one. 'not taken: the fetch did not complete (exit 1); the
    earlier 3 kept' and '... (exit 2); none on file' are one kind.

    The brackets go first: a database lookup note puts a ";" inside its
    brackets when both directions differ ('SubjectCodes.txt differs from the
    database's Subject (3 rows only in the database; 2 rows only in the
    installed file): ...', dayfiles_from_db.lookup_notes), and cut there
    first, the same difference was another kind as it grew from one side to
    both or shrank back."""
    s = str(said)
    while True:                         # innermost first, so nested ones go too
        t = re.sub(r"\([^()]*\)", " ", s)
        if t == s:
            break
        s = t
    s = s.split(";")[0]
    s = re.sub(r"\d[\d,.]*", "#", s.lower())
    s = re.sub(r"# (\w+?)s\b", r"# \1", s)
    for many, one in ((" are ", " is "), (" have ", " has "), (" their ", " its "),
                      (" were ", " was ")):
        s = s.replace(many, one)
    return re.sub(r"\s+", " ", s).strip(" .:,")


def fallback_kind(kind):
    """Whether a kind of warning is one of the database fallback's
    (KINDS_FALLBACK), which never holds a night."""
    return str(kind).startswith(KINDS_FALLBACK)


def built_checks():
    """Run the checks of tonight's build (BUILT_CHECKS) and say what they
    found: {"ran", "code", "passed", "skipped", "hold", "warn"}, the last two
    the names of the failed checks of each tier. "ran" is False where
    preflight wrote no list it could read -- which holds the night, since
    what the checks would have found is not known."""
    if BUILT_CHECKS.exists():
        BUILT_CHECKS.unlink()
    code = run(["preflight.py", "--built"], "the checks of tonight's build")
    rows = load_json(BUILT_CHECKS)
    if not isinstance(rows, list) or not rows:
        return {"ran": False, "code": code}
    bad = [r for r in rows if isinstance(r, dict) and r.get("status") in ("FAIL", "ERROR")]
    out = {"ran": True, "code": code,
           "passed": sum(1 for r in rows if isinstance(r, dict) and r.get("status") == "ok"),
           "skipped": sum(1 for r in rows if isinstance(r, dict) and r.get("status") == "skip"),
           "hold": [str(r.get("name")) for r in bad if r.get("tier") != "warn"],
           "warn": [str(r.get("name")) for r in bad if r.get("tier") == "warn"]}
    say(f"\n  the checks of tonight's build: {out['passed']} passed, {out['skipped']} skipped, "
        f"{len(out['hold'])} failed that hold the night, {len(out['warn'])} that warn")
    return out


def _names_said(names):
    names = [str(n) for n in names]
    return "; ".join(names[:BUILT_NAMES_SAID]) + (
        f" and {len(names) - BUILT_NAMES_SAID} more" if len(names) > BUILT_NAMES_SAID else "")


def built_failed(b):
    """The failed checks of tonight's build, both tiers, or a sentence for
    checks that did not run; [] for none, or for a night that ran none
    (no build, or no record of them)."""
    if not isinstance(b, dict):
        return []
    if not b.get("ran"):
        return ["the checks of tonight's build did not run, so what they would have found is "
                "not known"]
    return list(b.get("hold") or []) + list(b.get("warn") or [])


def built_problems(b):
    """A dry run's reason it was not clean, from the checks of its build:
    any failure, of either tier."""
    failed = built_failed(b)
    if not failed:
        return []
    if isinstance(b, dict) and not b.get("ran"):
        return failed
    return ["checks of the built site failed: " + _names_said(failed)]


def built_review(b):
    """The gate's reason to wait for a person, from the checks of tonight's
    build: a failed check of the site itself, or checks that did not run."""
    if not isinstance(b, dict):
        return []
    if not b.get("ran"):
        return [REVIEW_BUILT.format(names="the checks did not run")]
    if b.get("hold"):
        return [REVIEW_BUILT.format(names=_names_said(b["hold"]))]
    return []


def built_warned(b):
    """[(kind, sentence)] for each failed check of tonight's build against the
    record, a kind that never holds the night (KIND_BUILT_WARN)."""
    if not isinstance(b, dict):
        return []
    return [(KIND_BUILT_WARN + str(n), f"a check of the built site against the record failed, "
             f"and the night went ahead: {n}") for n in b.get("warn") or []]


def built_alert(b):
    """The night's alert for the checks of tonight's build: the failed checks
    of the site itself, which hold the night, or checks that did not run; ""
    for none. A failed check against the record is built_warn_alert's."""
    if not isinstance(b, dict) or not built_failed(b):
        return ""
    if not b.get("ran"):
        return "The checks of tonight's build did not run, so the night waits for approval."
    if b.get("hold"):
        return "Checks of tonight's built site failed -- held for approval: " + _names_said(b["hold"]) + "."
    return ""


def built_warn_alert(b):
    """The standing warning for the checks of tonight's build against the
    record, the reminders among them, which warn and never hold; "" for
    none."""
    if not isinstance(b, dict) or not b.get("ran") or not b.get("warn"):
        return ""
    return ("Checks of tonight's built site against the record failed -- published all the same: "
            + _names_said(b["warn"]) + ".")


def warning_reasons(warned, served, recent=()):
    """The gate's fourth reason, one for each kind of warning tonight that
    the build production serves did not carry, nor a night published in the
    last KINDS_RECENT_DAYS: `warned` is [(kind, sentence)] (warned()),
    `served` that build's kinds, or None where they are not known, and
    `recent` the kinds of the recent published nights (recent_kinds()). A
    kind of the database fallback's is never one (KINDS_FALLBACK). Each
    quotes tonight's own sentence, cut short, which the run's page carries in
    full as a warning already."""
    said_as = REVIEW_WARNING if served is not None else REVIEW_WARNING_UNKNOWN
    seen, out = set(served or []) | set(recent or ()), []
    for kind, said in warned:
        # Nor a failed check of the built site against the record (BUILT_CHECKS),
        # nor a piece of the current term's data not taken (KIND_TERM_DATA),
        # nor a part of the record that has stopped moving (KIND_NOT_MOVING),
        # nor what the night depends on going wrong (KIND_HEALTH, THE NIGHT'S
        # OWN HEALTH): each warns and never holds.
        if kind in seen or fallback_kind(kind) or str(kind).startswith((KIND_BUILT_WARN,
                                                                       KIND_TERM_DATA,
                                                                       KIND_NOT_MOVING,
                                                                       KIND_HEALTH)):
            continue
        seen.add(kind)
        said = str(said)
        if len(said) > REVIEW_WARNING_SAID:
            said = said[:REVIEW_WARNING_SAID - 3].rstrip(" ,;:") + "..."
        out.append(said_as.format(said=said))
    return out


def served_kinds(live, served, sendable):
    """{"fingerprint", "kinds"} of the build production serves, by `live`, its
    fingerprint tonight (WARNING KINDS): `sendable`, the newest build a night
    sent for production, where production serves that now; `served`, what it
    served when last read, where it serves that still; and None where it
    serves a build neither names, whose kinds no verdict here holds. `live`
    None -- production not read -- leaves `served` as it was. The build's day
    goes with it where its record names one (RECENT PUBLISHED NIGHTS)."""
    def kinds_of(d):
        ok = isinstance(d, dict) and isinstance(d.get("kinds"), list) and d.get("fingerprint")
        if not ok:
            return None
        out = {"fingerprint": d["fingerprint"], "kinds": [str(k) for k in d["kinds"]]}
        if day_of(d.get("day")):
            out["day"] = day_of(d["day"]).isoformat()
        return out
    if live is None:
        return kinds_of(served)
    for d in (sendable, served):
        d = kinds_of(d)
        if d and d["fingerprint"] == live:
            return d
    return None


def day_of(s):
    """A night's day, "YYYY-MM-DD", as a date; None for anything else."""
    s = str(s or "")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def recent_kinds(record, day):
    """The kinds a "published_kinds" `record` has seen on a published night
    within KINDS_RECENT_DAYS before `day`, tonight's: a set, empty where there
    is no record. A day after tonight's is not counted."""
    today = day_of(day)
    if not today or not isinstance(record, dict):
        return set()
    return {str(k) for k, d in record.items()
            if day_of(d) and 0 <= (today - day_of(d)).days <= KINDS_RECENT_DAYS}


def published_kinds(record, served, day):
    """Tonight's "published_kinds" (RECENT PUBLISHED NIGHTS): `record`, the
    night before's {kind: day}, with the kinds of `served` -- the build
    production serves, as served_kinds() told it -- at that build's own day,
    the later day kept where a kind has two, and every kind not seen within
    KINDS_RECENT_DAYS before `day` let go, so it stays small. A served build
    whose day is not known adds nothing."""
    out = {}
    if isinstance(record, dict):
        out = {str(k): day_of(d) for k, d in record.items() if day_of(d)}
    when = day_of(served.get("day")) if isinstance(served, dict) else None
    if when and isinstance(served.get("kinds"), list):
        for k in served["kinds"]:
            if str(k) not in out or out[str(k)] < when:
                out[str(k)] = when
    out = {k: d.isoformat() for k, d in out.items()}
    keep = recent_kinds(out, day)
    return {k: out[k] for k in sorted(keep)}


def stamp_commit(site, sha):
    """Tonight's commit into site/build.json, which build_all wrote: what a
    later night reads back from production (served_commit). Only a full commit
    id, and only into a build.json that is there and reads as one; True when
    written. A build.json left without it is a commit a later night does not
    know, and waits for."""
    p = Path(site) / BUILD_RECORD
    if not COMMIT.fullmatch(str(sha or "")):
        return False
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(d, dict):
        return False
    d["commit"] = sha
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")
    return True


# THE WHOLE SITE, NOT FIVE KINDS OF FILE (the bug hunt of 11 November 2026, #2).
# The fingerprint above is of meta.json, the bill lists, home.json and
# legislators.json, so a night whose only change was a hearing posted a month
# ahead, a committee's members, a session day or an election page read as
# "already serves this build: there is nothing to publish" and published
# nothing. TREE_KEY is a hash over every file the build wrote, each by its
# path and the sha256 of its bytes, written into build.json (which carries the
# time and is left out) and read back from production beside its commit.
#
# NOT HASHED AS THEY ARE: the build's own day, which is printed on every page
# (38,013 of 54,975 files between two September builds), is replaced by a
# placeholder in text files before they are hashed; and the files that carry a
# time of day or are the build's own account of itself -- TREE_LEFT_OUT, and
# every feed, which is a bill's history already hashed in the bill lists --
# are not in it. A residue this misses makes a night publish when it need not,
# which is the safe way to be wrong; a production that has no hash (a build
# from before this) is published over once.
TREE_KEY = "tree"
TREE = re.compile(r"[0-9a-f]{16}")
TREE_LEFT_OUT = {"build.json", "changes/current.json", "data/manifest.json",
                 "calendar/documents.json"}
TREE_LEFT_OUT_UNDER = ("feed/",)
TREE_DAY = b"\x00BUILD-DAY\x00"


def tree_day_forms(days):
    """The strings the build's day is written as: ISO, and the citation forms
    the page prints (shell.cite_day, cite_day_full), for each day given."""
    forms = set()
    for day in days:
        try:
            d = date.fromisoformat(str(day)[:10])
        except ValueError:
            continue
        forms.add(d.isoformat())
        try:
            import shell
            short = shell.cite_day(d)
            forms.update((short, shell.cite_day_full(short)))
        except Exception:               # noqa: BLE001 -- the ISO form alone still works
            pass
    return sorted(forms, key=len, reverse=True)


def tree_hash(site, days, walk=None):
    """Sixteen hex of every file in `site`, by path and content with the build
    day taken out of the text (TREE_KEY), or None where there is no file.
    With `walk`, a SiteWalk of `site` made with the same days, from what it
    read (ONE READ OF THE BUILT SITE): the same hash."""
    if walk is not None and walk.forms == tree_day_forms(days):
        return walk.tree()
    site = Path(site)
    forms = [f.encode("utf-8") for f in tree_day_forms(days)]
    h, n = hashlib.sha256(), 0
    for p in sorted(site.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(site).as_posix()
        if rel in TREE_LEFT_OUT or rel.startswith(TREE_LEFT_OUT_UNDER):
            continue
        body = p.read_bytes()
        if b"\x00" not in body[:4096]:  # text, not an image or a font
            for f in forms:
                body = body.replace(f, TREE_DAY)
        h.update(rel.encode("utf-8") + b"\x00" + hashlib.sha256(body).digest())
        n += 1
    return h.hexdigest()[:16] if n else None


# ONE READ OF THE BUILT SITE (19 November 2026; the refactor's B10, its build
# inventory's F8). After the build the night walked the whole site four times
# to count it (census), read every file for the tree hash (stamp_tree), and
# read every file again for the list of every file with its sha256
# (site_manifest): 58,444 files, about 2 GB, twice over. SiteWalk walks it
# once and reads each file once, keeping each file's sha256, size and time
# and its digest for the tree, and the census, the tree hash and the list are
# made from that. The same numbers, hash and list, byte for byte: the walk is
# in the order each made its own, and the day comes out of the text as
# tree_hash takes it out. The list is made last, after build.json has had the
# commit and the tree written into it, so it looks again at every file's size
# and time (a stat, not a read) and reads again build.json and anything
# written, added or changed since the walk; a file gone since is not listed.
class SiteWalk:
    def __init__(self, site, days=()):
        self.site = Path(site)
        self.forms = tree_day_forms(days)
        forms = [f.encode("utf-8") for f in self.forms]
        # Every path under the site, files and folders, as the census's globs
        # see them; and each file's (sha256 hex, size, mtime_ns, tree digest
        # or None where the tree leaves it out), in the order rglob sorts.
        self.rels, self.files = [], {}
        for p in sorted(self.site.rglob("*")):
            rel = p.relative_to(self.site)
            self.rels.append(rel)
            if not p.is_file():
                continue
            body = p.read_bytes()
            st = p.stat()
            raw = hashlib.sha256(body)
            name = rel.as_posix()
            tree = None
            if not (name in TREE_LEFT_OUT or name.startswith(TREE_LEFT_OUT_UNDER)):
                tree = raw.digest()
                if b"\x00" not in body[:4096] and any(f in body for f in forms):
                    for f in forms:
                        body = body.replace(f, TREE_DAY)
                    tree = hashlib.sha256(body).digest()
            self.files[name] = (raw.hexdigest(), st.st_size, st.st_mtime_ns, tree)

    def count(self, *patterns):
        """How many paths, files or folders, match any of `patterns` (relative
        to the site), as Path.glob and rglob match them on this machine."""
        return sum(1 for r in self.rels if any(r.full_match(x) for x in patterns))

    def tree(self):
        """tree_hash's sixteen hex, from the walk; None where no file is in it."""
        h, n = hashlib.sha256(), 0
        for name, (_sha, _size, _mtime, tree) in self.files.items():
            if tree is not None:
                h.update(name.encode("utf-8") + b"\x00" + tree)
                n += 1
        return h.hexdigest()[:16] if n else None

    def rows(self):
        """site_manifest's rows, (path, sha256 hex, size), sorted: what the walk
        read for every file whose size and time are as they were, read again
        for build.json and for anything else written since."""
        rows = []
        for p in self.site.rglob("*"):
            if p.is_file():
                name = p.relative_to(self.site).as_posix()
                st = p.stat()
                kept = self.files.get(name)
                if kept and name != BUILD_RECORD and kept[1:3] == (st.st_size, st.st_mtime_ns):
                    rows.append((name, kept[0], st.st_size))
                    continue
                h = hashlib.sha256()
                with p.open("rb") as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b""):
                        h.update(chunk)
                rows.append((name, h.hexdigest(), p.stat().st_size))
        rows.sort()
        return rows


def stamp_tree(site, days, walk=None):
    """tree_hash into site/build.json beside the commit; the hash, or None
    where it could not be written (then production's copy names none and the
    next night publishes over it). With `walk`, from what it read."""
    p = Path(site) / BUILD_RECORD
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        t = tree_hash(site, days, walk)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not t:
        return None
    d[TREE_KEY] = t
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")
    return t


def serves_this_build(live, fp, live_commit, sha, live_tree, tree, tree_read=True):
    """Whether production already serves tonight's build: the same data
    (fingerprint), the same code (commit; one production does not name leaves
    the fingerprint to answer), and the same pages (tree) -- where tonight has
    a hash and the read of production's build.json was made, a production that
    names none or another is not the same."""
    if not (live == fp and live_commit in (None, sha)):
        return False
    return not (tree and tree_read and live_tree != tree)


def site_manifest(site, out, walk=None):
    """Every file in site/ with its sha256 and size, sorted: the file-for-file
    comparison CLOUD_MOVE.md asks of the first dry runs, and the record of what
    a night built. The files it lists. With `walk`, a SiteWalk of `site`, from
    what it read where a file is as it was (ONE READ OF THE BUILT SITE)."""
    if walk is not None:
        rows = walk.rows()
    else:
        rows = []
        for p in site.rglob("*"):
            if p.is_file():
                h = hashlib.sha256()
                with p.open("rb") as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b""):
                        h.update(chunk)
                rows.append((p.relative_to(site).as_posix(), h.hexdigest(), p.stat().st_size))
        rows.sort()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(f"{d}  {s}  {r}\n" for r, d, s in rows), encoding="utf-8",
                   newline="\n")
    return len(rows)


# THE NIGHT'S BUILD, KEPT FOR THE WEEKLY'S COLD BUILD (16 November 2026, the
# owner's word: "a weekly cold build compared with the night's before any
# caching"; the refactor's stage 0, B12). Two steps keep answers in
# .build_cache (src/lib/build_cache.py), each under a hash of its inputs and
# its code, so that a cache makes a build faster and never different -- and
# nothing on GitHub's machine checked that it never did. So a real night that
# built keeps the sha256 of every file of its site in NIGHT_SITE, a state file
# (cloud_kit.json), never a dry run's or a New term run's; and the weekly job,
# before its own fetches, sets aside the folder the night left (cold_aside),
# and after them builds it again there, with no .build_cache and the night's
# day stated (cold_build), and compares the two file for file (cold_compare),
# less the files that carry a time of day or are the build's account of itself
# (TREE_LEFT_OUT and TREE_LEFT_OUT_UNDER, which the night's own tree hash
# leaves out too), the changes files, written against the first-seen ledger
# the night moved on (COLD_LEFT_OUT_UNDER), and the data API's files that carry
# the build's moment or are written against its own ledger (COLD_LEFT_OUT,
# COLD_LEFT_OUT_UNDER). A difference is a warning in the
# weekly's verdict, naming the first files that differ, for the morning triage;
# it holds no night, and the weekly's own fetches are as they were. The night itself
# states no day: its pages are published, and a stated moment is read as UTC
# too (build_date.utcnow), which would move the times it publishes.
NIGHT_SITE = Path("archive/night-site.json.gz")
COLD_RECORD = Path("logs/cold-build.json")
# The weekly's record of the bucket's size by prefix (cloud.BUCKET_RECORD,
# THE BUCKET'S SIZE, BY PREFIX), which --close folds into the week's verdict.
BUCKET_RECORD = Path("logs/bucket-size.json")
COLD_NAMED = 8                  # the files a difference names, first by path
# What the aside leaves out, at the folder's top only: the build's cache, which
# is what "cold" means, and the lock. Not site/: the kit brings site/committees.json,
# the one file of the last site a build reads before it rewrites it.
COLD_SKIP_TOP = (".build_cache", ".nightly.lock")


def keep_night_site(rows, out, v, day):
    """NIGHT_SITE from site_manifest()'s file `rows` ("sha256  size  path" a
    line): the night's day, run, commit and start, and every file's sha256,
    gzipped with no time in it. The number of files; OSError or ValueError
    where it cannot be written."""
    files = {}
    for ln in Path(rows).read_text(encoding="utf-8").splitlines():
        sha, _size, rel = ln.split("  ", 2)
        files[rel] = sha
    body = json.dumps({"format": 1, "day": day, "run_id": str(v.get("run_id") or ""),
                       "sha": str(v.get("sha") or ""), "started": v.get("started"),
                       "files": files}, sort_keys=True, separators=(",", ":"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".part")
    tmp.write_bytes(gzip.compress(body.encode("utf-8"), mtime=0))
    os.replace(tmp, out)
    return len(files)


# THE SHADOW KEYS, KEPT FOR THE NEXT NIGHT (16 November 2026, the refactor's build
# design, step S3; the owner's yes to its question 5). After each step the design names
# as cacheable, the build works out the key a cache would give each finished term's part
# of it and the step whole, and compares them with the last real night's
# (src/lib/shadow_keys.py, its THIS and KEPT, which preflight holds these to). A real
# night that built keeps its build's as SHADOW_KEYS, a state file (cloud_kit.json), never
# a dry run's or a New term run's, as NIGHT_SITE is kept; and the verdict carries what the
# build said of them ("shadow_keys", not the gate's shadow) on every night -- a key that
# repeated with another output is named there and in the log, and is not a warning: nothing
# was taken from a cache, so the site is as built, and a new kind of warning would hold the
# night for the gate.
SHADOW_KEYS = Path("archive/shadow-keys.json.gz")
SHADOW_BUILT = Path("logs/shadow-keys.json.gz")


def keep_shadow_keys(built=SHADOW_BUILT, kept=SHADOW_KEYS):
    """The build's shadow keys kept as the night's, whole and renamed into
    place: a sentence for the log."""
    built, kept = Path(built), Path(kept)
    try:
        data = built.read_bytes()
        kept.parent.mkdir(parents=True, exist_ok=True)
        tmp = kept.with_name(kept.name + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, kept)
    except FileNotFoundError:
        return (f"{kept.as_posix()} is left as it was: the build worked out no shadow keys "
                f"({built.as_posix()} is not here)")
    except OSError as e:
        return f"{kept.as_posix()} could not be written: {type(e).__name__}: {e}"
    return f"{kept.as_posix()} keeps tonight's shadow keys for the next night's build to compare with"


def shadow_said(site):
    """What site/build.json says of the shadow keys, for the verdict: the
    night they were compared with, the counts and the mismatches; {} for a
    build that worked out none."""
    rec = load_json(Path(site) / BUILD_RECORD)
    s = rec.get("shadow_keys") if isinstance(rec, dict) else None
    if not isinstance(s, dict):
        return {}
    return {k: s.get(k) for k in ("compared_with", "units", "taken", "rebuilt", "new", "mismatched")}


# ... and the changes files the email sender reads (follow_changes.py), which
# are written against the first-seen ledger: the night moves the ledger on
# itself once its build is accepted (keep_first_seen), so a build after it
# decides what is new against a later one than the night's build did. And the
# data API's change feed (api_records.py), written against archive/api-hashes.json,
# which the night moves on the same way (keep_api_hashes): each night's file
# carries the moment of the build that wrote that night, tonight's own and, for
# a night no accepted build wrote (16 November 2026, before the feed began),
# whichever build writes it.
COLD_LEFT_OUT_UNDER = TREE_LEFT_OUT_UNDER + ("changes/", "api/changes/")
# ... and the data API's two files that carry the build's own moment, as
# data/manifest.json does: api/index.json ("built", api_records' clock in UTC)
# and data/schema.json ("created", the manifest's "generated", the local clock).
# A cold build states the night's day, so both say its midnight; the night's are
# the clock's, moments apart and in two zones, which no stated moment gives back.
# The weekly of 23 November 2026 differed from the night in these four files
# alone. preflight's _cold_build_leaves_out_the_api_moments holds the two lists.
COLD_LEFT_OUT = {"api/index.json", "data/schema.json"}


def cold_left_out(rel):
    """Whether a file of the site is left out of the cold build's comparison:
    one that carries a time of day, is the build's own account of itself, or
    is written against a ledger the night moved on."""
    return rel in TREE_LEFT_OUT or rel in COLD_LEFT_OUT or rel.startswith(COLD_LEFT_OUT_UNDER)


def cold_compare(night, cold):
    """{"compared", "same", "changed", "added", "removed"} of two {path: sha256}
    maps, the night's and the cold build's, less cold_left_out(): counts, and
    each list of paths sorted."""
    a = {k: h for k, h in night.items() if not cold_left_out(k)}
    b = {k: h for k, h in cold.items() if not cold_left_out(k)}
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    return {"compared": len(set(a) | set(b)), "same": len(set(a) & set(b)) - len(changed),
            "changed": changed, "added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b))}


def cold_said(rec):
    """What the cold build came to, as a predicate of "the cold build", for the
    week's results, its warnings and its page: the record's own counts and the
    site's own paths, and nothing a page read."""
    if rec.get("result") == "same":
        return (f"is the same as the night of {rec.get('day')}'s build (run {rec.get('night_run')}): "
                f"all {rec.get('compared', 0):,} files compared"
                + (f"; {rec['note']}" if rec.get("note") else ""))
    if rec.get("result") == "differs":
        named = rec.get("first") or []
        return (f"differs from the night of {rec.get('day')}'s build (run {rec.get('night_run')}) "
                f"in {rec.get('differ', 0):,} of {rec.get('compared', 0):,} files"
                + (f", first {', '.join(named)}" if named else "")
                + "; the week's verdict (cold_build) has the counts"
                + (f"; {rec['note']}" if rec.get("note") else ""))
    how = "failed" if rec.get("result") == "failed" else "was not compared"
    return f"{how}: {rec.get('why') or 'no reason was recorded'}"


def cold_warns(rec):
    """Whether the cold build's record is a warning: a difference on the
    night's own code, or a cold build that did not finish. Not one of other
    code, which is the code's to differ, nor one not compared."""
    return (rec.get("result") == "differs" and not rec.get("note")) or rec.get("result") == "failed"


# ---- the night's own health ---------------------------------------------------
#
# THE NIGHT'S OWN HEALTH (16 November 2026; the refactor's stage 0, its ops
# inventory and do-first list). What the night depends on going wrong while
# the night itself goes well, each said below where it is worked out. Each
# is a warning for the morning triage -- in the verdict's warnings and
# standing warnings, and on the run's page -- of a kind the gate never holds
# a night for (warning_reasons): none is a fault of tonight's build, and a
# site that builds and passes its checks goes out (the person, 6 October 2026).
KIND_HEALTH = "the night's own health: "

# WHO STARTED THE NIGHT. Three things start nightly.yml: the night's timer
# (workers/night-timer/), a Cloudflare cron at 08:17 UTC that ticks the box
# `timer`; GitHub's own schedule at the same minute, the fallback since 23
# October, which stands down when its job "started" finds a run of the timer's
# today; and a person, by hand. The workflow says which in STARTED_BY, and
# "started" when it looked (STARTED_AT) and whether it could read the day's
# runs (STARTED_LOOKED). A scheduled run reaches the night only when it found
# no run of the timer's, so one that does more than TIMER_GRACE minutes after
# the timer's minute is tonight's night because the timer started none -- its
# GitHub token expired or revoked, the Worker down, GitHub refusing it -- and
# until now the only sign was a night five to seven hours late. Within the
# grace GitHub's run may simply have come first: the timer asks three times,
# twenty seconds apart (index.js), and stands down for a scheduled run it sees.
# A re-run of a scheduled night is a person's, and says nothing of the timer.
STARTED_BY_ENV, STARTED_AT_ENV, STARTED_LOOKED_ENV = "STARTED_BY", "STARTED_AT", "STARTED_LOOKED"
STARTED_BY = ("timer", "schedule", "hand")
TIMER_UTC = (8, 17)             # the timer's cron, and the workflow's: "17 8 * * *"
TIMER_GRACE = 15                # minutes
TIMER_README = "workers/night-timer/README.md"
KIND_TIMER = KIND_HEALTH + "the night's timer started no night"


def minutes_said(n):
    """45 -> "45 minutes", 345 -> "5 hours 45 minutes", 60 -> "1 hour"."""
    n = max(0, int(n))
    h, m = divmod(n, 60)
    parts = ([f"{h} hour{'s' if h != 1 else ''}"] if h else []) + \
        ([f"{m} minute{'s' if m != 1 else ''}"] if m or not h else [])
    return " ".join(parts)


def started_by_record(now=None):
    """Who started this run, from the workflow's words (WHO STARTED THE
    NIGHT): {"by": one of STARTED_BY or "unknown", "attempt", "line"}, and for
    a scheduled run "at" (UTC, when its first job looked), "late" (minutes
    after the timer's minute, the latest one at or before it) and "looked"
    (whether the day's runs could be read). "line" is the sentence the log and
    the run's page carry. `now`, an aware UTC moment, stands in where the
    workflow names none."""
    from datetime import timedelta, timezone
    by = github(STARTED_BY_ENV).strip().lower()
    by = by if by in STARTED_BY else "unknown"
    try:
        attempt = max(1, int(github("GITHUB_RUN_ATTEMPT") or 1))
    except ValueError:
        attempt = 1
    rec = {"by": by, "attempt": attempt}
    again = f" (attempt {attempt}, run again by hand)" if attempt > 1 else ""
    if by != "schedule":
        rec["line"] = {"timer": "Started by the night's timer",
                       "hand": "Started by hand",
                       "unknown": "Who started this run is not known: the workflow did not "
                                  "say"}[by] + again + "."
        return rec
    at = _utc_of(github(STARTED_AT_ENV)) if github(STARTED_AT_ENV).endswith("Z") else None
    at = at or now or datetime.now(timezone.utc)
    due = at.replace(hour=TIMER_UTC[0], minute=TIMER_UTC[1], second=0, microsecond=0)
    if due > at:
        due -= timedelta(days=1)
    late = int((at - due).total_seconds() // 60)
    looked = github(STARTED_LOOKED_ENV).strip().lower() != "no"
    rec.update(at=at.strftime("%Y-%m-%dT%H:%M:%SZ"), late=late, looked=looked)
    when, due_at = f"{at:%H:%M} UTC", f"{TIMER_UTC[0]:02d}:{TIMER_UTC[1]:02d}"
    if late <= TIMER_GRACE:
        rec["line"] = (f"Started by GitHub's own schedule at {when}, on time, before any run of "
                       f"the night's timer{again}.")
    elif looked:
        rec["line"] = (f"Started by GitHub's own schedule at {when}, {minutes_said(late)} after "
                       f"the night's timer was due at {due_at}: the timer had started no night "
                       f"today{again}.")
    else:
        rec["line"] = (f"Started by GitHub's own schedule at {when}, {minutes_said(late)} after "
                       f"the night's timer was due at {due_at}; today's runs could not be read, "
                       f"so whether the timer had started one is not known{again}.")
    return rec


def started_by_warned(rec):
    """[(kind, sentence)]: the warning for a night GitHub's schedule started
    late because the night's timer started none (WHO STARTED THE NIGHT); []
    for every other start, a re-run among them, and for no record."""
    if not isinstance(rec, dict) or rec.get("by") != "schedule" or int(rec.get("attempt") or 1) > 1:
        return []
    late = rec.get("late")
    if not isinstance(late, int) or late <= TIMER_GRACE:
        return []
    when = f"{str(rec.get('at') or '')[11:16]} UTC"
    if rec.get("looked", True):
        said = (f"The night's timer started no night today, so GitHub's own schedule started this "
                f"one at {when}, {minutes_said(late)} late: the timer's GitHub token may have "
                f"expired or been revoked. {TIMER_README} says how to make a new one.")
    else:
        said = (f"GitHub's own schedule started this night at {when}, {minutes_said(late)} after "
                "the night's timer was due, and could not read today's runs to see whether the "
                'timer had started one. If the Actions page shows no run "by the timer" today, '
                f"its GitHub token may have expired or been revoked: {TIMER_README} says how to "
                "make a new one.")
    return [(KIND_TIMER, said)]


# KNOWN EXPIRIES (the refactor's stage 0, ops item 7). Tokens, a certificate,
# the domain and a card each run out or renew on a day nothing read. The
# person keeps the days in a private file, state/expiries.json in the bucket,
# which state-down brings to EXPIRIES with the other state files (cloud_kit.json
# "state"), and the night says each one EXPIRY_DAYS ahead, and every night after
# until the file carries its next day. The format, one object:
#
#   {"format": 1,
#    "expiries": [{"name": "the deploy token (CLOUDFLARE_API_TOKEN)",
#                  "date": "2027-09-25",
#                  "do": "make a new Pages: Edit token and put it in the three GitHub environments",
#                  "renews": false,
#                  "guess": false}, ...]}
#
#   name    what runs out, as the person calls it (required)
#   date    the day it runs out or renews, YYYY-MM-DD; null where no day is
#           recorded, which the night lists and never warns of (required key)
#   do      what to do about it, one short sentence (required)
#   renews  true where it renews itself (the certificate, the domain from the
#           card): the night says to check that it did (default false)
#   guess   true where the date is a guess, which the night says (default false)
#
# Any other key is kept for the person and not read. THE LIST IS PRIVATE: it
# stays out of the public repository, and the run's page and GitHub's log are
# public too, so they carry only how many days are due; each one, with what to
# do, is in the verdict's standing warnings and the night's own log, both in
# the private bucket. No file is one quiet line, never a failure; a file that
# will not read, or an entry that will not, is a warning.
EXPIRIES = Path("archive/expiries.json")
EXPIRIES_FORMAT = 1
EXPIRY_DAYS = 30
KIND_EXPIRY = KIND_HEALTH + "a renewal or expiry due on the private list"
KIND_EXPIRY_UNREAD = KIND_HEALTH + "the private list of renewals unreadable"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def day_said(d):
    """date(2027, 1, 4) -> "4 January 2027"."""
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _days(n):
    return f"{n} day{'s' if n != 1 else ''}"


def expiries_record(today, path=None):
    """What the private list of renewals says tonight (KNOWN EXPIRIES):
    {"read": "missing" | "unreadable" | "read", "line": a sentence the public
    page may carry, and for a list read "dated", "undated" (names), "due" (one
    {"name", "date", "days", "said"} each, inside EXPIRY_DAYS or past, soonest
    first), "next" (the soonest not due) and "problems" (entries that will not
    read)}; for one that will not read, "why". `today` is a date."""
    path = EXPIRIES if path is None else Path(path)
    if not path.is_file():
        return {"read": "missing",
                "line": f"No list of renewal dates came down with the state files ({path.as_posix()}), "
                        "so none was checked tonight."}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return {"read": "unreadable", "why": f"{type(e).__name__}: {str(e)[:120]}"}
    if not isinstance(raw, dict) or not isinstance(raw.get("expiries"), list):
        return {"read": "unreadable", "why": 'it is not an object with a list "expiries"'}
    if raw.get("format", EXPIRIES_FORMAT) != EXPIRIES_FORMAT:
        return {"read": "unreadable",
                "why": f"its format is {raw.get('format')!r}, and this reads {EXPIRIES_FORMAT}"}
    dated, undated, problems = [], [], []
    for i, e in enumerate(raw["expiries"], 1):
        name = e.get("name") if isinstance(e, dict) else None
        do = e.get("do") if isinstance(e, dict) else None
        if not (isinstance(name, str) and name.strip() and isinstance(do, str) and do.strip()):
            problems.append(f"entry {i} has no name or no what-to-do")
            continue
        if any(not isinstance(e.get(k, False), bool) for k in ("renews", "guess")):
            problems.append(f"entry {i}: renews and guess are true or false")
            continue
        if "date" not in e:
            problems.append(f"entry {i} has no date (null where none is recorded)")
            continue
        if e["date"] is None:
            undated.append(name.strip())
            continue
        s = str(e["date"])
        try:
            when = date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else None
        except ValueError:
            when = None
        if when is None:
            problems.append(f"entry {i}: its date {s[:20]!r} is not a day written YYYY-MM-DD")
            continue
        dated.append((when, name.strip(), do.strip().rstrip("."), bool(e.get("renews")),
                      bool(e.get("guess"))))
    dated.sort()
    due, nxt = [], None
    for when, name, do, renews, guess in dated:
        n = (when - today).days
        if n > EXPIRY_DAYS:
            nxt = nxt or {"name": name, "date": when.isoformat(), "days": n}
            continue
        g = " (a guess: the date is not recorded)" if guess else ""
        on = day_said(when)
        if renews and n >= 0:
            said = (f"{name[:1].upper()}{name[1:]} renews itself on {on}, in {_days(n)}{g}: check "
                    f"that it does ({do}), then put its next date in expiries.json.")
        elif renews:
            said = (f"{name[:1].upper()}{name[1:]} was due to renew itself on {on}, {_days(-n)} "
                    f"ago{g}: check that it did ({do}), and put its next date in expiries.json.")
        elif n > 0:
            said = f"{name[:1].upper()}{name[1:]} runs out on {on}, in {_days(n)}{g}: {do}."
        elif n == 0:
            said = f"{name[:1].upper()}{name[1:]} runs out today, {on}{g}: {do}."
        else:
            said = (f"{name[:1].upper()}{name[1:]} ran out on {on}, {_days(-n)} ago{g}: {do}. "
                    "Then put its new date in expiries.json.")
        due.append({"name": name, "date": when.isoformat(), "days": n, "said": said})
    k = len(dated) + len(undated)
    line = (f"Renewal dates: {k} on the private list, "
            + (f"{len(due)} due within {EXPIRY_DAYS} days or past" if due else
               f"none due within {EXPIRY_DAYS} days") + ".")
    return {"read": "read", "line": line, "dated": len(dated), "undated": undated,
            "due": due, "next": nxt, "problems": problems}


def expiries_warned(rec, private=False):
    """[(kind, sentence)] for the private list of renewals (KNOWN EXPIRIES):
    one for a list that will not read; then, where `private`, each date due
    and each entry that will not read, in full -- the verdict's standing
    warnings, in the private bucket -- and otherwise one line counting them,
    for the night's warnings, which the public page carries. [] for none."""
    if not isinstance(rec, dict) or rec.get("read") == "missing":
        return []
    if rec.get("read") == "unreadable":
        return [(KIND_EXPIRY_UNREAD,
                 f"The private list of renewal dates ({EXPIRIES.as_posix()}) would not read "
                 f"({rec.get('why') or 'no reason given'}), so no date on it was checked tonight: "
                 "mend it and put it back in the bucket's state/expiries.json.")]
    due, bad = list(rec.get("due") or []), list(rec.get("problems") or [])
    if private:
        return ([(KIND_EXPIRY, str(d.get("said"))) for d in due]
                + [(KIND_EXPIRY_UNREAD, f"The private list of renewal dates: {p}, so it was "
                    "not checked; mend it in the bucket's state/expiries.json.") for p in bad])
    out = []
    if due:
        out.append((KIND_EXPIRY,
                    f"{len(due)} date{'s' if len(due) != 1 else ''} on the private list of "
                    f"renewals {'is' if len(due) == 1 else 'are'} due within {EXPIRY_DAYS} days "
                    "or past: the night's verdict says which, and what to do, in its standing "
                    "warnings."))
    if bad:
        out.append((KIND_EXPIRY_UNREAD,
                    f"{len(bad)} entr{'y' if len(bad) == 1 else 'ies'} of the private list of "
                    "renewals would not read and were not checked: the night's verdict says "
                    "which."))
    return out


# ONE LINE PER SOURCE (the refactor's stage 0, its do-first list; stage0-data's
# list of what the night takes). Every source the night asks, or reads as the
# kit brings it, gets one line in the verdict ("sources", sources_record) and
# on the run's page and in the log: what it brought tonight, or that it was
# not asked; when it last brought something new; and what stood in for it,
# where something did. The verdict's own lines for each source are kept as
# they were: this section is beside them, worked out from them.
#
# WHEN IT LAST BROUGHT SOMETHING NEW. A file the night installs is new tonight
# where its bytes differ from the copy kit-down brought (KIT_DOWN records each
# file's sha256); otherwise it last changed on the day the kit's manifest gives
# it, since kit-up sends back only a file whose bytes changed and a dry run
# sends back none of these (kit_changed). Two sources date themselves, and
# that date is used, because their limits below are measured on it: the study
# committees' meetings by the time each row was entered, the recordings by
# when YouTube published each. The list of calendars and journals is new on a
# night it gains documents (its own sentence counts them), and otherwise
# carries the day of the last night it did, which is near each document's own
# date, the date its limit is measured on: the list, rewritten on every night
# that reads it, is new by its bytes every night, and a fixture's or an old
# list's document dates say nothing of when the night last read a new one. A
# source with no date of any kind carries the last night's too (the database
# standing in for the export), and one with none on record yet says so.
#
# WHEN ONE THAT SHOULD CHANGE HAS NOT. Out of session the export can be quiet
# for weeks, and a warning on what is normal is noise the person learns to
# ignore, so a source warns only past the longest stillness the record shows
# for the season tonight is in, measured as STILL_DAYS was (each gap given to
# the season of the day it ended, March and April 2020 set aside), on this
# disk on 16 November 2026:
#
#   the study committees' meetings   113 days in the session (7 February to 30
#                                    May 2024), 27 in the interim (13 June to 10
#                                    July 2024), over each row's entry time,
#                                    2024-2026 (the column begins in 2024)
#   the calendars and journals list  8 in the session (13 to 21 June 2024, and
#                                    twice in June 2018), 14 in the interim (28
#                                    June to 12 July 2019), over each document's
#                                    own date, 2015-2026
#   the recordings' index            17 in the session (24 December 2021 to 10
#                                    January 2022), 51 in the interim (30 June
#                                    to 20 August 2021), over YouTube's
#                                    published_at, House and Senate, 2020-2026
#   the current term's data          STILL_DAYS, against the docket: the same
#                                    bills, so it warns only where the docket
#                                    moved on for longer than it ever stands
#                                    still and this did not move at all, as
#                                    the laptop's share does
#
# The rest warn as they did, or not at all: the export by the docket standing
# still (docket_still); the database for the day's files at DB_NIGHTS_MOST
# nights in a row; the captions inbox by inbox_silent; the laptop's share by
# laptop_share_behind; a document the night could not fetch by its own step;
# the statutes change on the days new laws take effect; next session's bill
# requests come in a season this disk keeps no dates of; and production is
# read for the gate, which says when it could not be.
#
# THE DECLARATION'S (the refactor's stage 3, step 2, 16 November 2026). The
# limits above, what each line calls its source and the order the lines come
# in are the state's declaration's (src/sources/nh.json, read by
# src/lib/sources.py), which preflight holds to these figures and to what the
# night takes (_night_sources, _sources_declared). Read once, here: a
# declaration that will not read leaves both empty, and sources_record says
# why in the night's log, as for any line about the sources, and stops
# nothing else.
def _sources():
    import sources
    return sources


try:
    SOURCE_STILL = _sources().still_own()
    SOURCE_NAMES = _sources().names()
except Exception:                                               # noqa: BLE001
    SOURCE_STILL, SOURCE_NAMES = {}, ()
KIND_SOURCE_STILL = KIND_HEALTH + "a source standing still: "
STUDY_TABLE = Path("db/StatStudMeetings.psv")
STUDY_ENTERED = re.compile(r"\|(\d{2})/(\d{2})/(\d{4}) \d{2}:\d{2}:\d{2}[ \t]*$", re.M)
RECORDINGS = ("collected/videos/videos_*.csv", "videos_*_livestreams.csv")
STATUTE_FILE = "db/NH_RSA.psv"
DOCUMENT_TEXT = ("calendars/", "calendars_senate/", "journals/", "journals_senate/")
LIST_GREW = re.compile(r"installed, ([\d,]+) documents \(was ([\d,]+)\)")


def _sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def kit_changed(paths, today, record=KIT_DOWN):
    """(the day the newest of `paths` last changed, or None; whether one did
    tonight), by WHEN IT LAST BROUGHT SOMETHING NEW: tonight where a file's
    bytes differ from kit-down's copy, else the day the kit's manifest gives
    it. A path kit-down's record does not hold says nothing: a file git
    keeps, or one the kit has not carried yet."""
    rec = load_json(record)
    files = rec.get("files") if isinstance(rec, dict) else None
    if not isinstance(files, dict):
        return None, False
    newest, tonight = None, False
    for p in paths:
        e = files.get(p)
        if not (isinstance(e, list) and len(e) >= 3):
            continue
        try:
            st = Path(p).stat()
            moved = (st.st_size, st.st_mtime_ns) != (e[0], e[2]) and _sha256_of(p) != e[1]
        except OSError:
            continue
        if moved:
            tonight = True
        elif isinstance(e[2], int) and e[2] > 0:
            d = datetime.fromtimestamp(e[2] / 1e9).date()
            newest = d if newest is None or d > newest else newest
    return (today if tonight else newest), tonight


def kit_newest_under(prefixes, record=KIT_DOWN):
    """The newest day the kit's manifest gives a file under any of `prefixes`, or None."""
    rec = load_json(record)
    files = rec.get("files") if isinstance(rec, dict) else None
    best = max((e[2] for p, e in (files or {}).items() if str(p).startswith(prefixes)
                and isinstance(e, list) and len(e) >= 3 and isinstance(e[2], int)), default=0)
    return datetime.fromtimestamp(best / 1e9).date() if best > 0 else None


def study_newest(path=STUDY_TABLE):
    """The newest day a row of the study committees' meetings was entered (the
    table's last column), or None."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    best = None
    for m in STUDY_ENTERED.finditer(text):
        try:
            d = date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            continue
        best = d if best is None or d > best else best
    return best


def list_grew(said):
    """Whether take_documents' sentence says tonight's list of calendars and
    journals gained documents: "installed, N documents (was M)" with N > M."""
    m = LIST_GREW.match(str(said or ""))
    return bool(m) and int(m.group(1).replace(",", "")) > int(m.group(2).replace(",", ""))


def recordings_newest(globs=RECORDINGS):
    """The newest day YouTube published a recording the index holds, or None."""
    import csv
    best = None
    for g in globs:
        for f in sorted(Path(".").glob(g)):
            try:
                with open(f, encoding="utf-8", errors="replace", newline="") as fh:
                    for r in csv.DictReader(fh):
                        p = str(r.get("published_at") or "")[:10]
                        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p):
                            d = date.fromisoformat(p)
                            best = d if best is None or d > best else best
            except (OSError, ValueError):
                continue
    return best


def _installed_rows(said):
    """The count an "installed, N rows (was M)" sentence installed, or None."""
    m = re.match(r"installed, ([\d,]+)", str(said or ""))
    return int(m.group(1).replace(",", "")) if m else None


def _pieces_said(pieces):
    """{piece: sentence} as "all 3 installed" or "2 of 3 installed", and the
    pieces the installed copy stood in for."""
    pieces = pieces if isinstance(pieces, dict) else {}
    kept = [k for k, r in pieces.items() if not str(r).startswith("installed")]
    n = len(pieces)
    return (f"all {n} installed" if not kept else f"{n - len(kept)} of {n} installed"), kept


# WHAT BECAME OF A PIECE TONIGHT, AS A PROGRAM READS IT (the refactor's stage
# 3, step 2, 16 November 2026: each line's "outcome", one of the declaration's
# words -- installed, kept, refused, held, deferred, not_asked, failed,
# by_hand, read). Read off the sentence each take already says, as the line
# itself is: the takes are not changed before the New term run. A sentence
# that does not say it installed is a hold, a night that chose not to ask,
# a refusal, a failure where the night's own words say the fetch or a step of
# it did not finish (or the database's own error is passed on), and
# otherwise a fetch that came back and was judged and kept out ("kept"), as
# every other "not taken" sentence of take_views, take_json, take_lsrs and
# take_documents is: rows against rows, columns changed, a set of another
# term, the list's own judge. preflight holds each sentence the takes say to
# its outcome (_night_sources_declared).
OUTCOME_FAILED = ("did not complete", "exited", "nothing came back", "could not", "failed",
                  "stopped", "wrote no", "timed out", "rror", "ODBC")
OUTCOME_DB_DAY = {"held": "held", "guard": "kept", "shrink": "kept"}
INSTALLED_COUNTS = re.compile(r"installed, (no rows|[\d,]+)[^(]*(?:\(was ([\d,]+)\))?")


def source_outcome(said):
    """The outcome a take's sentence says (WHAT BECAME OF A PIECE TONIGHT)."""
    s = str(said or "")
    if s.startswith("installed"):
        return "installed"
    if s == STUDY_HELD:
        return "held"
    if s == STUDY_NOT_AGAIN or s.startswith("not asked"):
        return "not_asked"
    if s.startswith("deferred"):
        return "deferred"
    if s == "refused" or "refused a request" in s:
        return "refused"
    if s.startswith("not taken") and not any(w in s for w in OUTCOME_FAILED):
        return "kept"
    return "failed"


def _parts_outcome(parts):
    """A line of several parts: installed where every part was, else the
    first part's outcome that was not; not_asked where it has none."""
    got = [source_outcome(r) for r in (parts or {}).values()]
    return next((o for o in got if o != "installed"), "installed") if got else "not_asked"


def _installed_counts(said):
    """(rows, rows before) an "installed, N ... (was M)" sentence states --
    "installed, no rows (was M)" is none -- else (None, None)."""
    m = INSTALLED_COUNTS.match(str(said or ""))
    if not m:
        return None, None
    rows = 0 if m.group(1) == "no rows" else int(m.group(1).replace(",", ""))
    return rows, (int(m.group(2).replace(",", "")) if m.group(2) else None)


def sources_record(v, today, fetched=True, prev=None, kit=KIT_DOWN, decl=None):
    """ONE LINE PER SOURCE: [{"source", "name", "asked", "brought", "new",
    "fallback", "line"}], each with "still" ({"days", "limit", "season"}, and
    for the term's data "docket") where it should change (WHEN ONE THAT SHOULD
    CHANGE HAS NOT). `v` is tonight's verdict as finish() has it, `today` a
    date, `prev` the last night's list, whose "new" stands in where a source
    has no date of its own tonight. A night that did not fetch is not told
    that anything stood still, as WHEN THE RECORD STOPS MOVING is not.

    THE DECLARATION'S OUTPUT (the refactor's stage 3, step 2, 16 November
    2026). The lines come in the order the state's declaration gives them
    (`decl`, src/sources/nh.json by default), under its names and with its
    limits, and each carries, besides its words, what a program reads:
    "pieces", "owner" and "cadence", the declaration's; "outcome" (WHAT
    BECAME OF A PIECE TONIGHT); "rows" and "rows_before" where the line
    counts what it installed; and "changed", whether it brought something
    new tonight ("last new tonight"). What each line says is worked out
    here as it was: a line the declaration gives and this does not say, or
    one this says and the declaration does not give, is a ValueError, which
    finish() puts in the log as it does any line about the sources."""
    import snapshot_gencourt as SG
    SRC = _sources()
    decl = decl if decl is not None else SRC.declared()
    was = {r.get("source"): r for r in prev or [] if isinstance(r, dict)}
    season = still_season(today)
    lines = {}

    def add(key, asked, brought, new=None, fallback="", still=None, outcome="", counts=(None, None)):
        lines[key] = (asked, brought, new, fallback, still, outcome, counts)

    def limit(key, season):
        return SRC.still_of(key, decl)[season]

    def still_of(key, newest):
        if newest is None or not fetched:
            return None
        return {"days": (today - newest).days, "limit": limit(key, season),
                "season": season, "newest": newest.isoformat()}

    # The export, and the database standing in for it.
    day_files = list(SG.FILES) + [n for _u, n in SG.EXTRA]
    new, _ = kit_changed(day_files, today, kit)
    asked = bool(v.get("tried"))
    fetch = str(v.get("fetch") or "not asked")
    add("export", asked,
        f"the {len(day_files)} files, whole" if fetch == "installed" else
        fetch[:140] if asked or fetch.startswith("deferred") else "not asked tonight", new,
        "the General Court's database stood in" if from_db(v) else
        "nothing installed: the files already here stood in" if asked and fetch != "installed" else "",
        outcome="installed" if fetch == "installed" else "refused" if fetch == "refused" else
        "deferred" if fetch.startswith("deferred") else "not_asked" if not asked else
        "kept" if fetch.startswith(("smaller", "turned", "roster")) else "failed")
    df = v.get("day_files") if isinstance(v.get("day_files"), dict) else None
    if from_db(v):
        add("db_day", True, f"stood in for the export, night {int(v.get('db_nights') or 1)} in a row",
            today, outcome="installed")
    elif df is not None:
        add("db_day", True, f"asked, and installed nothing: {str(df.get('why') or 'no reason given')[:120]}",
            outcome=OUTCOME_DB_DAY.get(str(df.get("why_code") or ""), "failed"))
    else:
        add("db_day", False, "not needed tonight" if fetch == "installed" else "not asked tonight",
            outcome="not_asked")
    # The database's pieces.
    sm = v.get("study_meetings") if isinstance(v.get("study_meetings"), dict) else {}
    said, kept = _pieces_said(sm)
    rows = [f"{_installed_rows(sm.get(k)):,} {what}" for k, what in
            (("StatStudMeetings", "meetings"), ("StatStudDetails", "committees' details"))
            if _installed_rows(sm.get(k)) is not None]
    newest = study_newest()
    add("study", bool(sm), (", ".join(rows) or said) if sm else "not asked tonight", newest,
        f"the installed copy stood in for {_and(kept)}" if kept else "", still_of("study", newest),
        _parts_outcome(sm), _installed_counts(sm.get("StatStudMeetings")))
    td = v.get("term_data") if isinstance(v.get("term_data"), dict) else {}
    said, kept = _pieces_said(td)
    files = [f"db/{x}.psv" for x in TERM_VIEWS] + [f for _l, _s, f in TERM_FILES]
    new, _ = kit_changed(files, today, kit)
    docket = docket_newest(DOCKET, today)
    term_still = None
    if fetched and new is not None and docket is not None:
        term_still = {"days": (docket - new).days, "limit": limit("term", still_season(docket)),
                      "season": still_season(docket), "docket": docket.isoformat()}
    bills = _installed_rows(td.get("Legislation"))
    add("term", bool(td), (said + (f", {bills:,} bills" if bills is not None else "")) if td else
        "not asked tonight", new,
        f"the installed copy stood in for {_and(kept)}" if kept else "", term_still,
        _parts_outcome(td), _installed_counts(td.get("Legislation")))
    st = v.get("statutes") if isinstance(v.get("statutes"), dict) else None
    new, _ = kit_changed([STATUTE_FILE], today, kit)
    add("statutes", bool(st), "; ".join(f"{k} {r}" for k, r in st.items())[:140] if st else
        "not asked tonight: taken on 1 to 3 January and 1 to 3 July, and by the weekly job", new,
        outcome=_parts_outcome(st), counts=_installed_counts((st or {}).get(STATUTE_VIEWS[0])))
    # The web pages.
    lsrs = v.get("lsrs")
    new, _ = kit_changed([LSRS.as_posix()], today, kit)
    add("lsrs", bool(lsrs), str(lsrs)[:140] if lsrs else "not asked tonight", new,
        "yesterday's list stood in" if lsrs and not str(lsrs).startswith("installed") else "",
        outcome=source_outcome(lsrs) if lsrs else "not_asked", counts=_installed_counts(lsrs))
    docs = v.get("documents")
    taken = str(docs or "").startswith("installed")
    newest = today if list_grew(docs) else day_of((was.get("documents") or {}).get("new"))
    add("documents", bool(docs), str(docs)[:140] if docs else "not asked tonight", newest,
        "the list already here stood in" if docs and not taken else "",
        still_of("documents", newest) if taken else None,
        source_outcome(docs) if docs else "not_asked", _installed_counts(docs))
    dfs = v.get("document_files") if isinstance(v.get("document_files"), dict) else None
    got = int((dfs or {}).get("fetched") or 0)
    warn, said = str((dfs or {}).get("warn") or ""), str((dfs or {}).get("said") or "")
    add("document_files", dfs is not None,
        (f"{got} of the {int(dfs.get('wanted') or 0)} not on this disk fetched"
         + (f", {int(dfs.get('remain') or 0)} left for later nights" if dfs.get("remain") else ""))
        if dfs is not None else "not asked tonight",
        today if got else kit_newest_under(DOCUMENT_TEXT, kit),
        outcome="not_asked" if dfs is None or said.startswith("not asked") and not warn else
        "refused" if "refused a request" in warn else "installed" if got else
        "failed" if warn else "not_asked")
    # YouTube, and what the laptop sends through the bucket.
    caps = v.get("captions") if isinstance(v.get("captions"), dict) else {}
    ran = str(caps.get("step") or "").startswith("tonight")
    asked_yt = {k: n for k, n in (caps.get("asked") or {}).items() if k != "from the inbox"}
    newest = recordings_newest()
    add("recordings", ran, (", ".join(f"{n} {k}" for k, n in asked_yt.items()) or "nothing new")
        if ran else "not asked tonight", newest,
        "", still_of("recordings", newest), "installed" if ran else "not_asked")
    live = load_json(LIVE_STATE)
    arrived = (live or {}).get("inbox_arrived") if isinstance(live, dict) else None
    came = _utc_of((arrived or {}).get("at")) if isinstance(arrived, dict) else None
    inbox = int((caps.get("asked") or {}).get("from the inbox") or 0)
    add("inbox", ran, (f"{inbox} recording's captions" if inbox == 1 else
                       f"{inbox} recordings' captions") if inbox else
        "nothing tonight" if ran else "not asked tonight",
        today if inbox else (came.astimezone().date() if came else None),
        outcome="installed" if ran else "not_asked")
    moved, path = laptop_share_moved(kit)
    add("laptop", True, "came down in the kit as the laptop last sent it"
        + (f" ({path})" if path else ""), moved, outcome="by_hand")
    # Production, read for the gate.
    served = v.get(KINDS_SERVED) if isinstance(v.get(KINDS_SERVED), dict) else {}
    if v.get("live_fingerprint"):
        commit = str(v.get("live_commit") or "")
        add("production", True, "read" + (f": it serves commit {commit[:8]}" if commit else ""),
            served.get("day"), outcome="read")
    else:
        add("production", bool(v.get("built")), "could not be read" if v.get("built") else
            "not read tonight: nothing was built", outcome="failed" if v.get("built") else "not_asked")
    # In the declaration's order, under its names, with its pieces.
    out = []
    for ln in SRC.lines(decl):
        key = ln["key"]
        if key not in lines:
            raise ValueError(f"the sources' declaration gives a line {key!r} the night does not say")
        asked, brought, new, fallback, still, outcome, (rows, before) = lines.pop(key)
        new = new.isoformat() if isinstance(new, date) else new
        if not new and isinstance(was.get(key), dict):
            new = was[key].get("new")
        if not (isinstance(new, str) and day_of(new)):
            new = None
        name = ln["name"]
        if new == today.isoformat():
            when = "tonight"
        elif new:
            age = (today - date.fromisoformat(new)).days
            when = f"{day_said(date.fromisoformat(new))} ({_days(age)} ago)"
        else:
            when = "not known"
        rec = {"source": key, "name": name, "asked": bool(asked), "brought": brought,
               "new": new, "fallback": fallback,
               "line": f"{name}: {brought}; last new {when}" + (f"; {fallback}" if fallback else "")}
        if still:
            rec["still"] = still
        pieces = SRC.line_pieces(key, decl)
        rec.update(pieces=[p["id"] for p in pieces], owner=pieces[0]["owner"],
                   cadence=pieces[0]["cadence"], outcome=outcome, rows=rows, rows_before=before,
                   changed=new == today.isoformat())
        out.append(rec)
    if lines:
        raise ValueError("the night says lines its sources' declaration does not give: " + ", ".join(lines))
    return out


def sources_warned(recs):
    """[(kind, sentence)]: each source that should change and has stood still
    longer than the record shows for the season (WHEN ONE THAT SHOULD CHANGE
    HAS NOT); [] for none."""
    out = []
    for r in recs if isinstance(recs, list) else []:
        s = r.get("still") if isinstance(r, dict) else None
        if not isinstance(s, dict) or not isinstance(s.get("days"), int) or \
                not isinstance(s.get("limit"), int) or s["days"] <= s["limit"]:
            continue
        key, n, limit, said = r.get("source"), s["days"], s["limit"], STILL_SAID.get(s.get("season"), "")
        at, was_new = day_of(s.get("newest") or s.get("docket")), day_of(r.get("new"))
        if at is None or (key == "term" and was_new is None):
            continue
        at = day_said(at)
        if key == "study":
            text = (f"The study committees' meetings have shown nothing new for {n} days, the newest "
                    f"row entered on {at}; {said} the record shows {limit} days at most. If the "
                    "General Court's own study committee schedule lists newer meetings, the database "
                    "copy the night takes has stopped, which is their IT office's to start again.")
        elif key == "documents":
            text = (f"The General Court's list of calendars and journals has gained no document since "
                    f"the night of {at}, {n} days; {said} the record shows {limit} days at most "
                    "between documents. If their calendars and journals page lists newer ones, the "
                    "night's reading of it has stopped: the night's log says what it was answered.")
        elif key == "recordings":
            text = (f"No new recording has reached the index for {n} days, the newest published on "
                    f"{at}; {said} the record shows {limit} days at most. If the House and Senate "
                    "channels show newer ones, the night's livestream step has stopped finding them: "
                    "its key and the night's log say why.")
        else:
            text = (f"The current term's bills, texts and reports from the General Court's database "
                    f"last changed on {day_said(was_new)}, and the docket has "
                    f"moved on since, to {at}: {n} days, longer than the record itself ever stands "
                    f"still {said} ({limit} days). Their database copy may have stopped updating, "
                    "which is the General Court's IT office's to start again.")
        out.append((KIND_SOURCE_STILL + str(key), text))
    return out


# WHAT THE NIGHT DOES NOT ASK (the refactor's stage 3, step 3, 16 November
# 2026). The lines above speak of what the night asks. What it reads as others
# left it -- the weekly job's pieces, the laptop's and a person's -- had no
# line, and stood still unseen: the weekly of 16 November stopped at its
# preflight and took nothing, and no night said so. Each such piece of the
# state's declaration (sources.not_asked: but those whose files stay on the
# laptop, which no night can see) has a line in the verdict
# ("sources_not_asked") and the night's log: how it comes, and when it last
# changed, by the declaration's reader of it (the kit's day, the file's own
# date, or its last commit where the checkout's history is whole); and where
# the declaration gives it a limit, its age against it:
#
#   the weekly's pieces   days since the weekly last took each whole -- the
#                         day of the weekly's verdict (WEEKLY_VERDICT) that
#                         installed it, else last night's line's -- against
#                         twice the weekly cadence; and where no take is on
#                         record yet, the weeklies that did not take it,
#                         carried night to night, two of them running being
#                         that much. Not the kit's day: the kit records a
#                         change, and an unchanged roster taken every Sunday
#                         keeps the day it last changed, weeks ago
#   the laptop's share    how far each file's last change is behind the
#                         docket's newest line, against STILL_DAYS for the
#                         season of that line: laptop_share_behind's measure,
#                         file by file; on a night that warning stands for
#                         the share, it speaks for them all
#   the rest              no limit yet: a source kept by hand gets one with
#                         its refresh date (the sources design's step 6)
#
# The run's page gives the lines with a limit, and counts the rest. Past its
# limit a piece warns, of a kind the gate never holds a night for
# (KIND_SOURCE_STILL), and never on a night that did not fetch.
NOT_ASKED_WHO = {"weekly": "the weekly job", "laptop": "the laptop", "person": "by hand"}
NOT_ASKED_MISSED_KEPT = 8       # the weeklies that did not take a piece, carried at most
_SHALLOW = {}


def commit_day(paths):
    """The day of the last commit that changed any of `paths` (paths, and
    globs git reads as pathspecs), or None: where git will not say, or the
    checkout's history is not whole -- a shallow clone dates every file by
    its one commit."""
    try:
        if "shallow" not in _SHALLOW:
            r = child.run(["git", "rev-parse", "--is-shallow-repository"], capture_output=True)
            _SHALLOW["shallow"] = r.returncode != 0 or (r.stdout or "").strip() != "false"
        if _SHALLOW["shallow"]:
            return None
        r = child.run(["git", "log", "-1", "--format=%cs", "--"] + [str(p) for p in paths],
                      capture_output=True)
    except OSError:
        return None
    return day_of((r.stdout or "").strip()) if r.returncode == 0 else None


def _when_said(d, today):
    """"tonight", "4 January 2027 (12 days ago)", or "not known"."""
    if d is None:
        return "not known"
    if d == today:
        return "tonight"
    return f"{day_said(d)} ({_days((today - d).days)} ago)"


def sources_not_asked(v, today, fetched=True, prev=None, kit=KIT_DOWN, weekly=WEEKLY_VERDICT,
                      decl=None, changed=None, docket=DOCKET):
    """WHAT THE NIGHT DOES NOT ASK: [{"source", "name", "owner", "cadence",
    "asked", "outcome", "new", "line", "warns", "limited", "file",
    "fetch"}], one a piece of the declaration (`decl`, the state's by
    default) that the night does not ask, each a weekly's with "taken" and
    "missed", and with "still" ({"days", "limit", "season", "on"}, and
    "taken" or "docket") where its limit was measured tonight. `prev` is the
    last night's list, whose "taken" and "missed" stand where the weekly's
    verdict did not take a piece; `changed` dates a piece by its last
    commit (commit_day by default). `v` is tonight's verdict, of which
    nothing is read: these are what the night does not ask."""
    SRC = _sources()
    decl = decl if decl is not None else SRC.declared()
    changed = changed if changed is not None else commit_day
    was = {r.get("source"): r for r in prev or [] if isinstance(r, dict)}
    rec = load_json(kit)
    files = rec.get("files") if isinstance(rec, dict) else None
    wk = load_json(weekly)
    wk = wk if isinstance(wk, dict) and wk.get("kind") == "weekly" else None
    wday = day_of((wk or {}).get("day"))
    results = (wk or {}).get("results") if isinstance((wk or {}).get("results"), dict) else {}
    newest = docket_newest(docket, today)
    share = set(SRC.line("laptop", decl)["pieces"]) if "laptop" in dict(SRC.names(decl)) else set()
    share_stands = bool(laptop_share_behind(today, kit, docket)) if share else False
    out = []
    for p in SRC.not_asked(decl):
        paths, globs = SRC.files(p)
        new = SRC.last_changed(p, files, changed)
        by_kit = SRC.dated_by(p)["by"] == "kit"
        said = [results[k] for k in p.get("result") or [] if k in results]
        took = wday if wk and said and len(said) == len(p["result"]) and \
            all(str(s).startswith("installed") for s in said) else None
        name, still, warns = p["name"], None, False
        r = {"source": p["id"], "name": name, "owner": p["owner"], "cadence": p["cadence"], "asked": False,
             "outcome": "by_hand", "new": new.isoformat() if new else None}
        if p["owner"] == "weekly":
            mine = was.get(p["id"]) if isinstance(was.get(p["id"]), dict) else {}
            taken = took or day_of(mine.get("taken"))
            missed = [] if took else sorted(
                {x for x in mine.get("missed") or [] if day_of(x)}
                | ({wday.isoformat()} if wk and wday and (taken is None or wday > taken) else set()))
            missed = missed[-NOT_ASKED_MISSED_KEPT:]
            r.update(taken=taken.isoformat() if taken else None, missed=missed)
            r["outcome"] = _parts_outcome({k: results[k] for k in p["result"] if k in results}) \
                if wk else "not_asked"
            how = f"taken {_when_said(taken, today)}" if taken else "not taken on record"
            if fetched and taken and p["still"]:
                season = still_season(today)
                still = {"days": (today - taken).days, "limit": p["still"][season], "season": season,
                         "on": "taken", "taken": taken.isoformat()}
                warns = still["days"] > still["limit"]
                how += f", {'past' if warns else 'within'} its {still['limit']} days"
            elif fetched and len(missed) >= 2:
                warns = True
            if missed:
                how += (f"; not by the weekl{'y' if len(missed) == 1 else 'ies'} of "
                        + _and([day_said(day_of(x)) for x in missed]))
        else:
            how = "in the kit as the laptop last sent it" if by_kit else "in the repository"
            if fetched and new and newest and p["still"] and p["still"]["on"] == "docket":
                season = still_season(newest)
                still = {"days": (newest - new).days, "limit": p["still"][season], "season": season,
                         "on": "docket", "docket": newest.isoformat()}
                warns = still["days"] > still["limit"] and not (p["id"] in share and share_stands)
        shown = f" ({paths[0]})" if len(paths) == 1 and not globs else ""
        r["line"] = (f"{NOT_ASKED_WHO[p['owner']]}: {name}{shown}: {how}; last new {_when_said(new, today)}"
                     + (f"; {still['days']} days behind the docket's newest line, "
                        f"{'past' if still['days'] > still['limit'] else 'within'} its {still['limit']}"
                        if still and still["on"] == "docket" else ""))
        if still:
            r["still"] = still
        r.update(warns=warns, limited=bool(p["still"]), file=(paths + globs)[0] if paths + globs else "",
                 fetch=(p["fetch"] + p["parse"])[0] if p["fetch"] + p["parse"] else "")
        out.append(r)
    return out


def not_asked_warned(recs):
    """[(kind, sentence)]: each piece the night does not ask that has stood
    still past its limit (WHAT THE NIGHT DOES NOT ASK), read off its record
    alone; [] for none."""
    out = []
    for r in recs if isinstance(recs, list) else []:
        if not (isinstance(r, dict) and r.get("warns")):
            continue
        s = r.get("still")
        name = str(r.get("name") or r.get("source"))
        name = name[:1].upper() + name[1:]
        missed = [day_of(x) for x in r.get("missed") or [] if day_of(x)]
        if not (isinstance(s, dict) and isinstance(s.get("days"), int)):
            if r.get("owner") != "weekly" or len(missed) < 2:
                continue
            text = (f"{name} ({r.get('file')}) was not taken by the weekly job on its last "
                    f"{len(missed)} runs ({_and([day_said(d) for d in missed])}), and no take of it is "
                    f"on record since. The weekly's verdict ({WEEKLY_VERDICT.as_posix()}) says why; once "
                    "that has cleared, a run of the weekly on main takes it again.")
        elif s.get("on") == "taken":
            at = day_of(s.get("taken"))
            text = (f"{name} ({r.get('file')}) has not been taken by the weekly job since "
                    f"{day_said(at) if at else 'a day not known'}: {s['days']} days, more than its "
                    f"{s['limit']}, twice the weekly's cadence. The weekly's verdict "
                    f"({WEEKLY_VERDICT.as_posix()}) says why; once that has cleared, a run of the weekly "
                    "on main takes it again.")
        else:
            at, upto = day_of(r.get("new")), day_of(s.get("docket"))
            text = (f"{name} ({r.get('file')}) last changed on {day_said(at) if at else 'a day not known'}, "
                    f"and the General Court's record has moved on since, to "
                    f"{day_said(upto) if upto else 'a later day'}: {s['days']} days, longer than the record "
                    f"itself ever stands still {STILL_SAID.get(s.get('season'), '')} ({s['limit']} days). "
                    f"{r.get('fetch') or 'Its fetch'} on the laptop refreshes it and seed-kit sends it, "
                    "both a person's to start.")
        out.append((KIND_SOURCE_STILL + str(r.get("source")), text))
    return out


def not_asked_page(recs):
    """The run's page's lines of what the night does not ask: those the
    declaration gives a limit, one each, and a count of the rest, whose lines
    are in the verdict and the night's log (WHAT THE NIGHT DOES NOT ASK).
    [] for none."""
    recs = [r for r in recs or [] if isinstance(r, dict) and r.get("line")]
    if not recs:
        return []
    timed = [r for r in recs if r.get("limited")]
    rest = len(recs) - len(timed)
    return (["- what the night does not ask, one line each:"] + [f"  - {r['line']}" for r in timed]
            + ([f"  - and {rest} more, with no limit yet: each a line in the verdict and the night's "
                "log"] if rest else []))


# THE FUNCTIONS AFTER A DEPLOY (the refactor's stage 0, ops section 1.3:
# "Nothing checks the Functions after a deploy"). check_live.py holds what a
# deploy serves to what was built, and a deploy that broke the report box or
# the follow sign-up would have been found by a reader. So once a deploy has
# landed -- the preview's and production's alike, in upload_and_check, which
# both deploy steps run -- functions_probe() asks each Function under
# functions/ once, one a second, by GET alone, which none of them answers by
# writing, sending or reading anything of a reader's: never a POST, never a
# sign-up or a report. Each answer is judged by what a deployed Function says
# to a GET, and, where it reads its binding before it answers, by whether the
# binding is there:
#
#   /api/report              405 "POST only"; its database is read only on a
#                            POST, so a GET cannot show it
#   /api/follow/signup       405 as above, and /bounce; each only where
#                            FOLLOW_DB is bound, a 404 of its own without it
#   /api/follow/confirm      200 and its page; /manage and /unsubscribe the same
#   /api/follow/count        200 and a number: FOLLOW_DB bound, its database answering
#   /api/live/streams        200 and today's file, or its own 404: LIVE shows only
#                            on a day the live Worker has written one, which at
#                            the night's hour it often has not
#   /api/live/votes/<today>  the same
#   /bench                   200 and its page where BENCH_DB is bound (the shared
#                            bench, approved 17 November 2026), its own 404 where
#                            it is not; /api/bench/next, /judge, /undo, /hold,
#                            /links, /asks, /admin, /device, /signin and
#                            /manager 405 as /api/report does, or the same 404
#
# What each environment binds is read from wrangler.toml, which has owned the
# project's configuration since 12 September: production and the previews
# each bind DB, FOLLOW_DB and LIVE, so the same answers are expected of both;
# a binding an environment lacks makes the Functions that need it expected to
# answer their own 404. A path with no Function behind it gets the site's own
# not-found page, in HTML: that is how a Function that did not deploy shows.
# A failure is a warning for the morning -- on the run's page, and for the
# preview in the night's standing warnings -- and never fails the deploy,
# which has landed and stands. Production's is said on the run's page and
# the publish job's log alone: that job's machine sends no state back.
FUNCTION_PROBES = (
    ("/api/report", "", "post"),
    ("/api/follow/signup", "FOLLOW_DB", "post"),
    ("/api/follow/bounce", "FOLLOW_DB", "post"),
    ("/api/follow/confirm", "FOLLOW_DB", "page"),
    ("/api/follow/manage", "FOLLOW_DB", "page"),
    ("/api/follow/unsubscribe", "FOLLOW_DB", "page"),
    ("/api/follow/count", "FOLLOW_DB", "count"),
    ("/api/live/streams", "LIVE", "live"),
    ("/api/live/votes/{day}", "LIVE", "live"),
    ("/api/live/picture/{id}", "LIVE", "live"),
    ("/bench", "BENCH_DB", "page"),
    ("/api/bench/next", "BENCH_DB", "post"),
    ("/api/bench/judge", "BENCH_DB", "post"),
    ("/api/bench/undo", "BENCH_DB", "post"),
    ("/api/bench/hold", "BENCH_DB", "post"),
    ("/api/bench/links", "BENCH_DB", "post"),
    ("/api/bench/asks", "BENCH_DB", "post"),
    ("/api/bench/admin", "BENCH_DB", "post"),
    ("/api/bench/device", "BENCH_DB", "post"),
    ("/api/bench/signin", "BENCH_DB", "post"),
    ("/api/bench/manager", "BENCH_DB", "post"),
)
FUNCTIONS_GAP = 1.0             # seconds between two Functions asked
FUNCTIONS_TIMEOUT = 20
FUNCTIONS_SEEN = {}             # the last probe this process made, for runner_deploy
KIND_FUNCTIONS = KIND_HEALTH + "the site's Functions after a deploy"


def wrangler_bindings(env_name, path="wrangler.toml"):
    """The names of the D1 and R2 bindings wrangler.toml gives `env_name`
    ("production" or "preview"), or None where the file will not read."""
    import tomllib
    try:
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    env = (data.get("env") or {}).get(env_name) or {}
    return {str(b.get("binding")) for k in ("d1_databases", "r2_buckets")
            for b in env.get(k) or [] if isinstance(b, dict)}


def ask_function(url, timeout=FUNCTIONS_TIMEOUT):
    """One GET of `url`, and nothing else: (status or None, content type,
    Allow, the first 4 KB of the body, the error where it could not be asked)."""
    req = urllib.request.Request(url, headers={"User-Agent": "granite-record-selfcheck/1.0",
                                               "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (r.status, r.headers.get("Content-Type") or "", r.headers.get("Allow") or "",
                    r.read(4096).decode("utf-8", "replace"), "")
    except urllib.error.HTTPError as e:
        try:
            body = e.read(4096).decode("utf-8", "replace")
        except Exception:               # noqa: BLE001 -- the status is the answer
            body = ""
        return e.code, e.headers.get("Content-Type") or "", e.headers.get("Allow") or "", body, ""
    except Exception as e:              # noqa: BLE001 -- unreadable is a finding
        return None, "", "", "", f"{type(e).__name__}: {str(e)[:120]}"


def judge_function(kind, bound, status, ctype, allow, body, error=""):
    """(answered as deployed, what it said) for one Function's answer to a
    GET (THE FUNCTIONS AFTER A DEPLOY): `kind` its row's, `bound` whether
    the environment binds what it reads first."""
    plain, html = ctype.startswith("text/plain"), ctype.startswith("text/html")
    own_404 = status == 404 and plain and body.startswith("Not found")
    if error:
        return False, f"could not be asked ({error})"
    if status == 404 and html:
        return False, "the site's own not-found page answered: the Function is not deployed"
    if not bound:
        return (True, "its own 404, as its binding is not configured here") if own_404 else \
            (False, f"answered {status}, where its binding is not configured and a 404 of its own was expected")
    if kind == "post" and status == 405 and "POST" in allow:
        return True, "refuses a GET (405), as it should"
    if kind == "page" and status == 200 and html:
        return True, "answers its page"
    if kind == "count" and status == 200 and re.fullmatch(r"\d+\s*", body or "x"):
        return True, "answers a count: its database is bound and answering"
    if kind == "live" and status == 200 and ctype.startswith("application/json"):
        return True, "answers today's file: its bucket is bound"
    if kind == "live" and own_404:
        return True, ("its own 404: nothing is written for today yet, so whether its bucket is "
                      "bound is not shown")
    if own_404:
        return False, "answered a 404 of its own: its binding is missing from this deployment"
    if status is not None and status >= 500:
        return False, f"answered {status}: what it reads could not be read"
    return False, f"answered {status} ({ctype or 'no type'}), not as a deployed Function does"


def functions_probe(base, env_name, day=None, ask=None, wait=None):
    """Each Function of FUNCTION_PROBES asked once at `base`, GET alone, one
    a second, and judged (THE FUNCTIONS AFTER A DEPLOY): {"base", "env",
    "at", "probes": [{"path", "status", "ok", "said"}], "failed", "line"}.
    `ask` and `wait` stand in for ask_function and the pause in a check."""
    ask, wait = ask or ask_function, wait or time.sleep
    day = day or date.today().isoformat()
    bound = wrangler_bindings(env_name)
    probes = []
    for i, (path, needs, kind) in enumerate(FUNCTION_PROBES):
        if i:
            wait(FUNCTIONS_GAP)
        # An id of the right shape on no list: its answer is a 404 of its own.
        p = path.format(day=day, id="-" * 11)
        status, ctype, allow, body, error = ask(base.rstrip("/") + p)
        ok, said = judge_function(kind, bound is None or not needs or needs in bound,
                                  status, ctype, allow, body, error)
        probes.append({"path": p, "status": status, "ok": ok, "said": said})
    bad = [x for x in probes if not x["ok"]]
    line = (f"The site's {len(probes)} Functions answered as deployed at {base}." if not bad else
            f"{len(bad)} of the site's {len(probes)} Functions did not answer as deployed at {base}: "
            + "; ".join(f"{x['path']} {x['said']}" for x in bad) + ".")
    return {"base": base, "env": env_name, "at": datetime.now().isoformat(timespec="seconds"),
            "probes": probes, "failed": len(bad), "line": line,
            **({} if bound is not None else {"bindings": "wrangler.toml could not be read"})}


def functions_after(base, target):
    """Ask the Functions of the deploy that just landed at `base`, say what
    they answered in the log and on the run's page, and keep it in
    FUNCTIONS_SEEN. Never raises: the deploy has landed and stands."""
    FUNCTIONS_SEEN.clear()
    try:
        fx = functions_probe(base, "production" if target == PRODUCTION_BRANCH else "preview")
    except Exception as e:              # noqa: BLE001 -- a probe never fails a deploy
        say(f"\n  the site's Functions were not asked: {type(e).__name__}: {e}")
        return
    FUNCTIONS_SEEN.update(fx)
    say(f"\n--- the site's Functions at {base} ---")
    for x in fx["probes"]:
        say(f"  {x['path']}: {x['said']}")
    say(f"  {fx['line']}")
    gh_summary([f"- {fx['line']}"])
    if fx["failed"]:
        gh_annotate("warning", "A Function did not answer as deployed",
                    fx["line"][:300] + " The deploy stands.")


def functions_warned(fx, where="the preview"):
    """[(kind, sentence)]: the Functions of a deploy that did not answer as
    deployed (THE FUNCTIONS AFTER A DEPLOY); [] for none, or no probe."""
    if not isinstance(fx, dict) or not fx.get("failed"):
        return []
    bad = [x for x in fx.get("probes") or [] if isinstance(x, dict) and not x.get("ok")]
    return [(KIND_FUNCTIONS,
             f"After the deploy to {where} ({fx.get('base')}), {len(bad)} of the site's Functions "
             "did not answer as deployed: " + "; ".join(f"{x.get('path')} {x.get('said')}" for x in bad)
             + ". The deploy stands; Cloudflare's dashboard (Workers & Pages, graniterecord, the "
             "deployment's Functions and its bindings) shows what is missing.")]


# THE LAPTOP'S BACKUP (16 November 2026; the refactor's stage 0, ops item 6).
# The laptop's backup of everything git does not hold went to the bucket when
# a person ran it, and nothing said how old it was. The state-down step looks
# once -- one HEAD request of state/backup-manifest.json, which every backup
# rewrites -- and leaves what it saw at BACKUP_SEEN (cloud.BACKUP_SEEN, which
# preflight holds to this). A manifest more than BACKUP_DAYS old when it
# looked, counted in days of the calendar, warns, and so does none at all, a
# look that failed or a record that will not read, each in one line with what
# to do and of a kind the gate never holds a night for. The laptop's weekly
# job (src/ops/backup_weekly.py) sends one every Sunday. No record of a look,
# as on a check's fixture or a machine that ran no state-down, says nothing.
BACKUP_SEEN = Path("archive/cloud/backup-seen.json")
BACKUP_DAYS = 14
KIND_BACKUP = KIND_HEALTH + "the laptop's backup more than two weeks old"


def backup_warned(path=None):
    """[(kind, sentence)] for the laptop's backup as the state-down step saw
    it (THE LAPTOP'S BACKUP); [] for one BACKUP_DAYS old or newer, and where
    no look is on record."""
    p = BACKUP_SEEN if path is None else Path(path)
    if not p.is_file():
        return []
    rec = load_json(p)
    run = "on the laptop, run python3 src/ops/cloud.py backup"
    if not isinstance(rec, dict):
        return [(KIND_BACKUP, f"What the state-down step saw of the laptop's backup ({p.as_posix()}) "
                              "would not read, so its age was not checked tonight: if it says so "
                              "again tomorrow, read that step's log.")]
    if rec.get("absent"):
        return [(KIND_BACKUP, "The bucket holds no state/backup-manifest.json, so no backup of the "
                              f"laptop has reached it: {run}.")]
    try:
        seen = datetime.fromtimestamp(float(rec["seen_epoch"])).date()
        written = datetime.fromtimestamp(float(rec["written_epoch"])).date()
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        return [(KIND_BACKUP, "The state-down step could not tell how old the laptop's backup is ("
                              + str(rec.get("error") or "it recorded no date")[:160]
                              + "): if it says so again tomorrow, read that step's log.")]
    days = (seen - written).days
    if days <= BACKUP_DAYS:
        return []
    return [(KIND_BACKUP, f"The laptop's backup is {days} days old (last sent {day_said(written)}), "
                          f"more than {BACKUP_DAYS}: {run}.")]


# A REFUSED YOUTUBE KEY WARNS, AND THE NIGHT GOES OUT (19 November 2026; the
# owner's decision 4 of the refactor's stage 0, reversing the deliberate
# failure of 10 October). The livestream step exits 3 when it is not set up --
# no YOUTUBE_API_KEY, a key the API refuses, or no yt-dlp -- and records why
# in its state's last_run ("not_set_up"), which captions_record carries for
# tonight's run. That was a failed night, so a revoked key stopped the bills
# publishing. Now it is a warning of the night's own health, which never
# holds a night, and --close does not count that step's failure when tonight's
# record says this was why (close_verdict). Nothing new is listed or asked
# for, and the recordings, their rows and the start times already read stay
# as they were: the site keeps the livestream data it had.
KIND_YOUTUBE = KIND_HEALTH + "the livestream step not set up"
YOUTUBE_SECRET = "YOUTUBE_API_KEY"


def youtube_warned(caps):
    """[(kind, sentence)] for tonight's livestream step that was not set up
    (A REFUSED YOUTUBE KEY WARNS), one per reason it gave, in the words a
    person reads over breakfast: what is wrong, then what to do. [] for a
    step that was set up, did not run tonight, or no record."""
    if not isinstance(caps, dict) or not isinstance(caps.get("not_set_up"), list):
        return []
    kept = "so no new recordings were listed tonight, and the site keeps the ones it had"
    out = []
    for why in caps["not_set_up"]:
        why = str(why)
        short = why.split(" -- ")[0].strip()
        if YOUTUBE_SECRET in why and "not set" in why:
            said = (f"The night has no YouTube key (GitHub's {YOUTUBE_SECRET} secret is empty), "
                    f"{kept}: put the night's key back in that secret.")
        elif "key itself was refused" in why:
            said = (f"YouTube refused the night's key ({short}), {kept}: make a new YouTube Data "
                    f"API v3 key in the Google Cloud project and put it in GitHub's "
                    f"{YOUTUBE_SECRET} secret.")
        elif "yt-dlp" in why:
            said = (f"The night's machine has no yt-dlp ({short}), so no captions were asked for "
                    "tonight and the recordings wait as they were: the livestream step's log "
                    "says why its install did not take.")
        else:
            said = (f"YouTube answered the livestream step with {short}, {kept}: the livestream "
                    "step's log says which channel or playlist.")
        out.append((KIND_YOUTUBE, said))
    return out


def health_warned(v, private=False):
    """[(kind, sentence)] of THE NIGHT'S OWN HEALTH that a verdict carries:
    each a kind the gate never holds a night for. Read by Night.warned() for
    the night's warnings, which the public page carries, and by warns_of()
    with `private` for the standing ones, which only the verdict does."""
    return (started_by_warned(v.get("started_by"))
            + expiries_warned(v.get("expiries"), private=private)
            + sources_warned(v.get("sources"))
            + not_asked_warned(v.get("sources_not_asked"))
            + backup_warned()
            + functions_warned((v.get("preview") if isinstance(v.get("preview"), dict) else {})
                               .get("functions"))
            + youtube_warned(v.get("captions")))


class Night:
    """What --runner records about one night, and what it decides from it."""

    def __init__(self, a, started):
        self.a = a
        self.day = f"{started:%Y-%m-%d}"
        self.v = {"kind": "nightly", "day": self.day,
                  "started": started.isoformat(timespec="seconds"),
                  "run_id": github("GITHUB_RUN_ID"), "attempt": github("GITHUB_RUN_ATTEMPT"),
                  "sha": github("GITHUB_SHA"), "on_github": github("GITHUB_ACTIONS") == "true",
                  "asked": {"fetch": not a.no_fetch, "dry_run": a.dry_run,
                            "new_term": a.new_term},
                  "built": False, "publishable": False, "clean": False}
        # Who started the night: the timer, GitHub's schedule or a person
        # (WHO STARTED THE NIGHT), and a warning where the schedule had to.
        self.v["started_by"] = started_by_record()
        # The machine's processor and the fixed probe, before the night's
        # work (THE MACHINE'S PROCESSOR, AND A FIXED PROBE).
        self.v["cpu"] = cpu_record()
        # The private list of renewal dates, as state-down brought it (KNOWN
        # EXPIRIES): each due within EXPIRY_DAYS, or past, warns.
        self.v["expiries"] = expiries_record(started.date())
        # The gate's reasons from the build and from production (THE GATE),
        # filled in by judge; finish() adds the warnings' and writes "review".
        self.review_why = []
        # Where this run's verdict goes: a dry run's is kept apart (DRY_APART).
        # Either way it starts from the last REAL night's, so a dry run is
        # judged as the night would be, and changes nothing that night left.
        self.path = DRY_VERDICT if a.dry_run else VERDICT
        # A run of a branch other than main is a dry run whatever its boxes say
        # (MAIN_REF), and its verdict and its page say which branch it was.
        if not_main():
            self.v["off_main"] = not_main()
        prev = load_json(VERDICT)
        # Last night's lines of its sources (ONE LINE PER SOURCE), whose day
        # stands in where a source has no date of its own tonight.
        self.prev_sources = prev.get("sources") if isinstance(prev, dict) else None
        # ... and of what it does not ask (WHAT THE NIGHT DOES NOT ASK), whose
        # "taken" stands in where the weekly's verdict did not take a piece.
        self.prev_not_asked = prev.get("sources_not_asked") if isinstance(prev, dict) else None
        # What the gate's fourth reason compares with (WARNING KINDS): the
        # kinds of the build production served when last read, and of the
        # newest build a night sent for production, and the kinds of the
        # nights published in the last KINDS_RECENT_DAYS. Carried as they
        # were; judge() reads which production serves tonight and adds its
        # kinds to the last, and finish() makes tonight's build the newest
        # sent where it is one. And the newest real night fit for production
        # (NEWEST_FIT), which finish() makes tonight where it is one.
        for k in (KINDS_SERVED, KINDS_SENDABLE, KINDS_PUBLISHED, NEWEST_FIT):
            if isinstance(prev, dict) and isinstance(prev.get(k), dict):
                self.v[k] = prev[k]
        # How many nights in a row the day's files have come from the
        # database, carried from the night before: a night that installs the
        # export sets it to 0, one that falls back adds one, and a night that
        # takes neither leaves it.
        self.v["db_nights"] = db_nights_of(prev)
        # ... and how many nights the fallback was tried and stopped by its
        # own checks since the installed files last moved: one more for a
        # night they stop, 0 for a night either source installs, and left as
        # it was by a night that asks neither -- with the day of the last one
        # counted, so that a second run on that day adds none.
        self.v["db_stopped"] = db_stopped_of(prev)
        if db_stopped_day_of(prev):
            self.v["db_stopped_day"] = db_stopped_day_of(prev)
        # A list of calendars and journals that came back short, and for how
        # many nights running the same way (take_documents). Carried, so
        # that a night which does not ask leaves the count where it was.
        short = prev.get("documents_short") if isinstance(prev, dict) else None
        if isinstance(short, dict):
            self.v["documents_short"] = short
        # The database pieces not taken, and since when (DB_MISSED): carried,
        # so that a night which does not ask leaves them where they were, and
        # finish() folds tonight's in.
        missed = prev.get(DB_MISSED) if isinstance(prev, dict) else None
        if isinstance(missed, dict):
            self.v[DB_MISSED] = missed
        if a.new_term:
            # What the New term run let through, filled in as it goes. Kept in
            # this night's verdict; what it accepted reaches a later night
            # only once its build is published (judge, runner_deploy).
            self.v["new_term"] = {}
        else:
            # A New term run that built the switch and was never published:
            # said on this night's page if it meets the smaller files again.
            was = unpublished_new_term(prev, load_json(CENSUS))
            if was:
                self.v["new_term_unpublished"] = was

    def intro(self):
        say(f"on GitHub's machine: commit {self.v['sha'][:12] or '(not on GitHub)'}, "
            f"run {self.v['run_id'] or '-'}; "
            + ("taking the day's data" if not self.a.no_fetch else "no fetch")
            + (f"; a dry run: nothing goes to production, and its verdict is kept apart in "
               f"{DRY_VERDICT.as_posix()}" if self.a.dry_run else "")
            + (f"; {NEW_TERM_BOX}: the General Court's smaller files accepted, once"
               if self.a.new_term else ""))
        if self.v.get("off_main"):
            say(f"  {off_main_line(self.v['off_main'])}")
        say(f"  {self.v['started_by']['line']}")
        exp = self.v.get("expiries") or {}
        if exp.get("line"):
            say(f"  {exp['line']}")
        # The private list's own words go to the night's log alone, which is
        # the bucket's (KNOWN EXPIRIES): GitHub's log is public.
        for d in exp.get("due") or []:
            say(f"    - {d['said']}", echo=False)
        if exp.get("next"):
            n = exp["next"]
            say(f"    the next: {n['name']}, {day_said(date.fromisoformat(n['date']))} "
                f"({_days(n['days'])})", echo=False)
        if exp.get("undated"):
            say(f"    no date recorded for: {'; '.join(exp['undated'])}", echo=False)
        say(f"  the refusal record is {refusal.MARK}; python {sys.version.split()[0]}")

    def baseline(self):
        """(census, fingerprint) of the last good build, from CENSUS, or (None, None)."""
        rec = load_json(CENSUS)
        c = rec.get("census") if isinstance(rec, dict) else None
        if not isinstance(c, dict) or any(not isinstance(c.get(k), int)
                                          for k in [g for g, _ in GATES] + ["files"]):
            say(f"\n  no usable {CENSUS}: the gates have nothing to compare "
                "tonight's build with")
            return None, None
        say(f"\n  the gates compare with the build of {rec.get('day', '?')} "
            f"(run {rec.get('run_id') or '?'}), from {CENSUS}")
        return c, rec.get("fingerprint")

    def tree_days(self):
        """The days the build may print, which the tree hash takes out of the
        text (TREE_KEY): the night's own, and the day it started."""
        return {self.day, str(self.v.get("started", ""))[:10]}

    def judge(self, site, before, after, stop, changed, accepted=()):
        """After a build that passed check_site: can it go to production?

        accepted: what the census gates objected to and the New term run let
        through. A New term run writes no census here: its counts ride in the
        verdict and become the baseline when its build has landed on
        production (runner_deploy), so a run that is rejected, left waiting or
        blocked leaves the last good night's counts standing, and the next
        night is gated against those.
        """
        v, a = self.v, self.a
        v.update(build="passed", check_site="passed", built=True, census=after,
                 changed=changed, changes=changes_said(site))
        fp = fingerprint(site)
        v["fingerprint"] = fp
        # Tonight's commit goes out with the build (BUILD_RECORD), before the
        # list of every built file is made and before the preview and the
        # publish job take the site.
        if stamp_commit(site, v["sha"]):
            say(f"\n  {site.as_posix()}/{BUILD_RECORD} names commit {v['sha'][:12]}: a later "
                "night reads it back from production")
        else:
            say(f"\n  {site.as_posix()}/{BUILD_RECORD} names no commit (no full commit id "
                "tonight, or no build.json): a later night will not know this build's code")
        v[TREE_KEY] = stamp_tree(site, self.tree_days(), getattr(self, "walk", None))
        blocking = []
        if before is None:
            v["gates"] = "no baseline"
            blocking.append("there is no census from an earlier night, so the gates had "
                            "nothing to compare with; "
                            + ("a New term run sets no baseline until its build is published, "
                               "so run the nightly once without New term first, with Dry run "
                               "unticked (a dry run sets none)" if a.new_term else
                               "a dry run sets no baseline, so the next real night's counts "
                               "will be it" if a.dry_run else
                               "tonight's counts are the baseline from tomorrow"))
        elif stop:
            v["gates"] = "blocked: " + "; ".join(stop)
            blocking += stop
        elif accepted:
            v["gates"] = "let through for a new term: " + "; ".join(accepted)
        else:
            v["gates"] = "passed"
        if "new_term" in v and before is not None and not stop:
            v["new_term"]["gates"] = ("let through: " + "; ".join(accepted) if accepted
                                      else "nothing the census counts fell")

        compared, of = captions_compared()
        unchecked = of - compared
        v["late_captions"] = {"compared": compared, "recordings": of}
        if unchecked > min(LATE_CAPTION_UNCHECKED, of // 100):
            blocking.append(
                f"the late-caption check compared {compared:,} of the {of:,} recordings "
                f"with published times: {unchecked:,} have no caption file here, nor a "
                "summary of one, so a caption track an hour out of step with its "
                "recording would be published as it is")

        code, data = tracked_changes()
        v["code_changed"], v["data_rewritten"] = code, data
        if code:
            blocking.append("tracked code differs from the commit: " + ", ".join(code[:6]))
        if data:
            say("\n  tracked data files the night rewrote (reported, not a stop): "
                + ", ".join(data[:12]) + (f" and {len(data) - 12} more" if len(data) > 12 else ""))

        SERVED.clear()
        live = live_fingerprint(a.base)
        v["live_fingerprint"] = live
        # The commit production's build names, read with it: None is "not
        # known", and a gate that cannot read it waits. And the bill lists it
        # read, for how much tonight changed against them; let go once used.
        v["live_commit"] = SERVED.get("commit")
        # ALREADY SERVED is the same data AND the same code (10 October 2026).
        # The fingerprint is of the data files alone, so a release that changed
        # only code, run on a day whose night had already published that day's
        # data, read as "nothing to publish": Polish 1's release run, f0d378c
        # live and 13c674b built. A commit production does not name (None)
        # leaves the fingerprint to answer alone, as it did before.
        served = dict(SERVED)
        # ... and the same PAGES (TREE_KEY): the fingerprint is of five kinds
        # of file, and a night that changed only a calendar week, a committee
        # or an election page was "already served".
        v["live_tree"] = served.get("tree")
        already = serves_this_build(live, fp, v["live_commit"], v["sha"], v["live_tree"],
                                    v.get(TREE_KEY), "tree" in served)
        SERVED.clear()
        # ... and which build that is, by its fingerprint, for the kinds of
        # warning it carried (WARNING KINDS): None where they are not known.
        v[KINDS_SERVED] = served_kinds(live, v.get(KINDS_SERVED), v.get(KINDS_SENDABLE))
        # A build production serves was published, so its kinds are a
        # published night's, at its own day (RECENT PUBLISHED NIGHTS).
        v[KINDS_PUBLISHED] = published_kinds(v.get(KINDS_PUBLISHED), v[KINDS_SERVED], self.day)
        if not stop and a.new_term:
            # NOT WRITTEN TONIGHT. Written here, the lower counts were the
            # baseline before anyone had approved the switch, and the next
            # scheduled night passed its gates against them.
            v["new_term"]["kept"] = ("nothing yet: the smaller files, the study views, "
                                     "tonight's counts and the first-seen ledger are kept for "
                                     "later nights once this build is published, and not before")
            say(f"  {CENSUS} is left as it was: a New term run's counts become the baseline "
                "when its build is published")
            say(f"  {FIRST_SEEN.as_posix()} is left as it was: the ledger this build left goes "
                "to the publish job with its site, and is kept when the deploy lands")
            say(f"  {API_HASHES.as_posix()} is left as it was: the hashes this build left go to "
                "the publish job with its site, and are kept when the deploy lands")
        elif not stop and a.dry_run:
            # A DRY RUN IS KEPT APART: its counts are its branch's build's, and
            # the next real night is gated against the last real night's.
            say(f"  {CENSUS} is left as the last real night left it: a dry run sets no baseline")
            say(f"  {FIRST_SEEN.as_posix()} is left as the last real night left it: a dry run "
                "read it and keeps none")
            say(f"  {API_HASHES.as_posix()} is left as the last real night left it: a dry run "
                "read it and keeps none")
        elif not stop:
            write_json(CENSUS, {"census": after, "fingerprint": fp, "day": self.day,
                                "run_id": v["run_id"], "sha": v["sha"]})
            say(f"  tonight's counts are the baseline now: {CENSUS}")
            # ... and what tonight told the email sender is new, beside them,
            # and the data API's hashes its change feed compared with.
            say("  " + keep_first_seen())
            say("  " + keep_api_hashes())
        n = site_manifest(site, Path("logs") / f"site-{self.day}.sha256",
                          getattr(self, "walk", None))
        say(f"  logs/site-{self.day}.sha256 lists all {n:,} files, with their sha256")
        # ... and the same, for the weekly's cold build to compare with (NIGHT_SITE):
        # a real night's, never a dry run's or a New term run's, whose kit is held.
        if not a.dry_run and not a.new_term:
            try:
                kept = keep_night_site(Path("logs") / f"site-{self.day}.sha256", NIGHT_SITE, v,
                                       self.day)
                say(f"  {NIGHT_SITE.as_posix()} keeps them ({kept:,}) for the weekly's cold build")
            except (OSError, ValueError) as e:
                say(f"  {NIGHT_SITE.as_posix()} could not be written, so the weekly's cold build "
                    f"has no night to compare with: {type(e).__name__}: {e}")
        # ... and the build's shadow keys (SHADOW_KEYS), for the next night's build: a real
        # night's alone, as above. What the build said of them is the verdict's on every night.
        v["shadow_keys"] = shadow_said(site)
        if v["shadow_keys"].get("mismatched"):
            say("  SHADOW MISMATCH, nothing taken from any cache: a key repeated last night's with "
                "another output in " + "; ".join(v["shadow_keys"]["mismatched"]))
        if not a.dry_run and not a.new_term:
            say("  " + keep_shadow_keys())

        v["blocking"] = blocking
        # THE GATE'S REASONS from the build and from production, in order:
        # finish() adds the warnings' and writes the verdict's "review".
        if a.new_term:
            self.review_why.append(REVIEW_NEW_TERM)
        released = release_reasons(v["sha"], v["live_commit"])
        proof = (proven_by_dry_run(v["sha"]) if released and not a.dry_run and not a.new_term
                 and code_differs(v["sha"], v["live_commit"]) else None)
        if proof:
            v["release_proven"] = proof
            say(f"\n  tonight's code is a release, proven CLEAN by dry run {proof['run_id']} of "
                f"the same commit ({proof['closed']}): the gate does not hold it for that")
        else:
            self.review_why += released
        # A PROVEN RELEASE IS STILL MEASURED (the review of 16 October 2026).
        # size_reasons passes over a release because a release used to wait
        # anyway; a proven one does not, so it was published with nothing
        # looking at how much it changed -- and the proof is of a dry run's
        # build, not of tonight's data. Only the release reason is let go.
        try:
            why, v["against_production"] = size_reasons(
                site, served, code_differs(v["sha"], v["live_commit"]) and not proof)
        except Exception as e:          # noqa: BLE001 -- the gate never stops a night
            say(f"  the gate could not measure tonight's change: {type(e).__name__}: {e}",
                echo=False)
            why = [REVIEW_FAILED.format(what="how much tonight changed", kind=type(e).__name__)]
        self.review_why += why
        self.review_why += built_review(v.get("built_checks"))
        del served
        # A New term run goes to the publish job even when production already
        # serves this very build: publishing is what lets what it accepted be
        # kept, and without it the next night would refuse the files for ever.
        v["publishable"] = not blocking and (not already or a.new_term)
        say("\n--- production ---")
        if blocking:
            say("\nNOT FOR PRODUCTION TONIGHT: " + " | ".join(blocking))
        elif already and not a.new_term:
            say(f"\n  {a.base} already serves this build: there is nothing to publish")
        elif a.dry_run:
            say("\n  this build could go to production; a dry run sends nothing there")
        elif gate_on():
            say("\n  this build can go to production. The publish job goes through the "
                "\"production\" environment, with no reviewer, if the gate clears it (below), "
                "and through \"production-review\", where there is one, if it does not.")
        else:
            say("\n  this build can go to production. The publish job waits for approval "
                "in the \"production\" environment, where there is a reviewer.")
            if a.new_term:
                say(("  " + a.base + " already serves this build, and it is published again "
                     "all the same: " if already else "  ")
                    + "what this New term run accepted is kept for later nights when that "
                    "deploy has landed, and not before.")

    def problems(self):
        """Why tonight was not clean, by CLOUD_MOVE.md's list; [] when it was."""
        v, why = self.v, []
        if (v.get("new_term") or {}).get("refused"):
            return [f"{NEW_TERM_BOX} was {v['new_term']['refused']}: nothing was done"]
        # Beside the night, the code checks' result is --close's to fold in
        # (CHECKS_JOB); until then they are no reason the night is not clean.
        if v.get("preflight") not in ("passed", PREFLIGHT_BESIDE):
            why.append("preflight " + str(v.get("preflight", "did not run")))
        if not self.a.no_fetch:
            if v.get("fetch") != "installed" and not from_db(v):
                why.append(f"the day's files: {v.get('fetch', 'not taken')}"
                           + ("." + db_tried(v).rstrip(".") if db_tried(v) else ""))
            else:
                # A view left unasked for the SQL host's hold is a warning
                # (warnings(), STUDY_HELD), as is one left unasked on a night
                # the database had already failed the day's files
                # (STUDY_NOT_AGAIN); one asked for and not taken is not.
                bad = [f"{k}: {r}" for k, r in (v.get("study_meetings") or {}).items()
                       if not r.startswith("installed") and r not in STUDY_UNASKED]
                if not v.get("study_meetings"):
                    bad = ["the study committees' meetings were not taken"]
                why += bad
                if v.get("changes_report") != "written":
                    why.append(f"the what-changed report: {v.get('changes_report', 'not run')}")
        if v.get("build") != "passed":
            why.append(f"the build: {v.get('build', 'not run')}")
        elif v.get("check_site") != "passed":
            why.append(f"check_site: {v.get('check_site', 'not run')}")
        else:
            why += [b for b in v.get("blocking", []) if b not in why]
            # A dry run proves a commit: any check of its build that failed,
            # of either tier, and it is not clean (BUILT_CHECKS).
            if self.a.dry_run:
                why += built_problems(v.get("built_checks"))
        return why

    def warnings(self):
        """What the night went ahead without: a list beside the record kept from
        an earlier night. Reported on the run's page and in the verdict, and
        never a reason to hold the night back. (Night.warned, not self.warned:
        a check reads the sentences off a verdict alone.)"""
        return [w for _kind, w in Night.warned(self)]

    def warned(self):
        """warnings(), each with its kind: [(kind, sentence)]. The kind is
        what the gate compares with the kinds of the build production serves
        and of the recent published nights (WARNING KINDS): which check
        warned, and of what, without the numbers -- the same check warning
        again with other counts is the same kind. Most are named here, where
        each sentence is written; the rest are kind_of() their words. The
        database fallback's are named from KINDS_FALLBACK, and never hold."""
        out = []
        if from_db(self.v):
            # First, so that it leads the run's page.
            df, n = self.v["day_files"], int(self.v.get("db_nights") or 0)
            # These kinds, and the two below, never hold a night (KINDS_FALLBACK).
            out.append((KIND_FROM_DB,
                        "the day's files were built from the General Court's database, because "
                        + (DROPPED if str(self.v.get("fetch") or "").startswith("dropped") else
                           "its export came back empty"
                           + on_tries(int(self.v.get("fetch_tries") or 1)))
                        + (f" (night {n} in a row)" if n > 1 else "")))
            out += [(KIND_DB_FILES + kind_of(w), str(w))
                    for w in df.get("warnings") or []]
        elif db_tried(self.v) and self.v.get("fetch") == "installed":
            # The export's files, on a later try, after the database was
            # turned to and installed nothing: the night is the export's and
            # is clean, and its page says what the database did.
            code = self.v["day_files"]["why_code"]
            out.append((KIND_DB_NOTHING + str(code),
                        "the day's files are the export's, which arrived whole on try "
                        f"{int(self.v.get('fetch_tries') or 1)}: it came back empty first, and "
                        "the General Court's database, turned to then, installed nothing ("
                        + DB_WHY[code] + ")"))
        empty = self.v.get("empty_rollcalls")
        if isinstance(empty, dict) and empty.get("files"):
            out.append(("roll-call files empty and taken",
                        f"{' and '.join(empty['files'])} came back empty and were taken as files "
                        f"with no roll call in them yet: {str(empty.get('why') or '')[:150]}"))
        left = self.v.get("left_out")
        if isinstance(left, dict) and left.get("rows"):
            # Rows of a finished term in tonight's files, counted and left out
            # (build_data): a late correction to that term would be one, and
            # whether its freeze should take it is a person's to decide.
            bills = [str(b) for b in left.get("bills") or []]
            out.append(("rows of a finished term left out",
                        f"rows of {', '.join(left.get('terms') or []) or 'a finished term'} in "
                        "tonight's files were left out, the term being built from its freeze: "
                        + ", ".join(f"{k} {v:,}" for k, v in sorted(left["rows"].items()))
                        + (f" ({', '.join(bills[:4])}{' ...' if len(bills) > 4 else ''})"
                           if bills else "")
                        + f"; {LEFT_OUT} lists them"))
        for name, term in (self.v.get("released") or []):
            # A file that turned after the switch, taken because the copy it
            # replaced is a finished term's frozen one (snapshot_gencourt).
            out.append((f"{name} taken over a finished term's frozen copy",
                        f"{name} came back much smaller and was taken: the copy it replaced "
                        f"is {term}'s, frozen byte for byte, and that term is built from the "
                        "frozen copy"))
        if study_held(self.v):
            # Short: the run's page cuts a note off at 300 characters.
            out.append(("the study committees' meetings not asked for: a hold",
                        "the study committees' meetings were not asked for: " + sql_hold_said()))
        elif study_not_again(self.v):
            out.append((KIND_STUDY_NOT_AGAIN,
                        "the study committees' meetings were not asked for: the General Court's "
                        "database did not give the day's files earlier tonight, and it is not "
                        "asked again the same night"))
        # The files the email sender reads (follow_changes.py): none at all, or
        # "new" decided by the record's dates because there was no ledger --
        # the first night, or a lost state. Short: the page cuts at 300.
        changes = self.v.get("changes")
        if isinstance(changes, dict) and not changes.get("written", True):
            out.append(("the email changes files not written",
                        "the build wrote no changes/current.json, so the email sender would "
                        "find no night tonight and wait"))
        elif isinstance(changes, dict) and changes.get("new_by") == "record-date":
            out.append(("the email changes files by the record's dates",
                        "the email changes files went by the record's dates tonight, not "
                        f"first-seen: there was no ledger ({FIRST_SEEN.as_posix()}), so an item "
                        "that arrived late is not sent. The ledger this build left is kept if "
                        "the gates accept it"))
        lsrs = self.v.get("lsrs")
        if lsrs and not str(lsrs).startswith("installed"):
            out.append((dropped_kind("next session's bill requests: " + kind_of(lsrs), lsrs),
                        f"next session's bill requests: {lsrs}"))
        docs = self.v.get("documents")
        if docs and not str(docs).startswith("installed"):
            out.append((dropped_kind("the General Court's list of calendars and journals: "
                                     + kind_of(docs), docs),
                        f"the General Court's list of calendars and journals: {docs}"))
        files = self.v.get("document_files")
        if isinstance(files, dict) and files.get("warn"):
            out.append((dropped_kind(KIND_DOC_FILES + kind_of(files["warn"]), files["warn"]),
                        KIND_DOC_FILES + str(files["warn"])))
        texts = self.v.get("lsr_texts")
        if isinstance(texts, dict) and texts.get("warn"):
            out.append((dropped_kind(KIND_LSR_TEXTS + kind_of(texts["warn"]), texts["warn"]),
                        KIND_LSR_TEXTS + str(texts["warn"])))
        # The recordings waiting for their start times, and why: the night's
        # own caption step since 10 October 2026, so the words name what
        # stopped it rather than a laptop job. The kind is the one this
        # warning has carried since 30 September (KIND_CAPTIONS_WAIT).
        live = load_json(LIVE_STATE)
        n = len(_captions_late(live))
        if n:
            # GitHub's refusal, and the laptop's beside it (LAPTOP_RUN), which
            # is why the words before them are fewer than they were: the run's
            # page cuts a note at 300 characters, and the why says there is no
            # reading yet.
            why = captions_why(live, laptop=laptop_run())
            out.append((KIND_CAPTIONS_WAIT,
                        f"{n} recording{'s' if n != 1 else ''} finished over {CAPTION_WAIT_DAYS} "
                        f"days ago keep{'' if n != 1 else 's'} the schedule's approximate start"
                        + (f": {why}" if why else
                           f", with no start time from {'their' if n != 1 else 'its'} "
                           "captions yet")))
        rec = captions_record(self.v.get("started"), live)
        if rec and str(rec.get("guard") or "").startswith("put back"):
            out.append((KIND_CAPTIONS_PUT_BACK,
                        f"the start times read off {rec['read']} new recording"
                        f"{'s' if rec['read'] != 1 else ''} tonight were not kept, and "
                        "candidate_segments.json and caption_spans.json are as they came "
                        f"down: {rec['guard'][len('put back: '):]}"))
        out += built_warned(self.v.get("built_checks"))
        out += term_warned(self.v)
        # What has stopped moving (WHEN THE RECORD STOPS MOVING), as finish()
        # worked it out into the verdict: of kinds that never hold the night.
        out += not_moving_of(self.v)
        # What the night depends on going wrong (THE NIGHT'S OWN HEALTH), of
        # kinds that never hold the night either.
        out += health_warned(self.v)
        return out

    def alarms(self):
        """What is an error on the run's page and does not stop the night:
        the build still goes out, and somebody has to act."""
        n = int(self.v.get("db_nights") or 0)
        if from_db(self.v) and n >= DB_NIGHTS_MOST:
            return [f"the day's files have come from the General Court's database {n} nights "
                    "in a row: its export came back empty on each of them, the committee list "
                    "and the other lookups are that old, and it is time to tell the General "
                    "Court's IT office"]
        df = self.v.get("day_files") if isinstance(self.v.get("day_files"), dict) else {}
        n = int(self.v.get("db_stopped") or 0)
        if df.get("why_code") == "guard" and n >= DB_STOPPED_MOST:
            return [f"the fallback on the General Court's database has been stopped by the "
                    f"night's own checks on {n} nights since the installed files last moved, "
                    "and the site has not moved in that time: the files it is compared with "
                    f"are the installed ones, {stopped_next(df)}. What stopped it is named "
                    "in the verdict (day_files, stops), and whether that is a wrong file or a "
                    "busy day is a person's to read"]
        return []

    def exit_code(self):
        """0 when the night did what it was asked. A dry run is asked for a build
        and, if it was told to fetch, the day's data; the rest is reported."""
        why = self.problems()
        if self.a.dry_run:
            asked = [w for w in why if not any(w == b for b in self.v.get("blocking", []))]
            return 1 if asked else 0
        return 1 if why else 0

    def finish(self, code):
        v = self.v
        # What the caption step did tonight and what waits (captions_record):
        # in the verdict whatever else happened, and a line on the run's page.
        caps = captions_record(v.get("started"))
        if caps:
            v["captions"] = caps
        # WHEN THE RECORD STOPS MOVING: tonight's database pieces folded into
        # those carried (DB_MISSED), then whatever has stood still for longer
        # than it does, before the warnings are counted, which carry it.
        v[DB_MISSED] = db_missed_of(v.get(DB_MISSED), v, self.day)
        v["not_moving"] = [list(x) for x in not_moving(
            v, self.day, load_json(LIVE_STATE), laptop_run(), fetched=not self.a.no_fetch)]
        # ONE LINE PER SOURCE: what each brought, when it last brought
        # something new, and what stood in; and which has stood still too long.
        # A line about the sources never stops the verdict being written.
        try:
            v["sources"] = sources_record(v, date.fromisoformat(self.day),
                                          fetched=not self.a.no_fetch,
                                          prev=getattr(self, "prev_sources", None))
        except Exception as e:                                  # noqa: BLE001
            v["sources"] = []
            say(f"\n  the sources' lines could not be worked out: {type(e).__name__}: {e}")
        # WHAT THE NIGHT DOES NOT ASK: a line for each piece others take,
        # and which has stood still past its limit; stopping nothing either.
        try:
            v["sources_not_asked"] = sources_not_asked(v, date.fromisoformat(self.day),
                                                       fetched=not self.a.no_fetch,
                                                       prev=getattr(self, "prev_not_asked", None))
        except Exception as e:                                  # noqa: BLE001
            v["sources_not_asked"] = []
            say(f"\n  the lines of what the night does not ask could not be worked out: "
                f"{type(e).__name__}: {e}")
        why = self.problems()
        alarms = self.alarms()
        warned = self.warned()
        v.update(finished=datetime.now().isoformat(timespec="seconds"), exit=code,
                 clean=not why and not alarms and code == 0, not_clean=why + alarms,
                 alarms=alarms, warnings=[w for _kind, w in warned],
                 warning_kinds=sorted({kind for kind, _w in warned}))
        if v.get("built"):
            # THE GATE, for every night that built: whether it would wait for a
            # person, and why. In shadow it decides nothing.
            # An error on the page (alarms) is not among the reasons: it is
            # for the morning triage, and the build goes out with it.
            served = v.get(KINDS_SERVED)
            reasons = list(self.review_why) + warning_reasons(
                warned, served["kinds"] if isinstance(served, dict) else None,
                recent_kinds(v.get(KINDS_PUBLISHED), self.day))
            v["review"] = {"needed": bool(reasons), "why": reasons}
            if v.get("publishable") and not self.a.dry_run and \
                    v.get("fingerprint") != v.get("live_fingerprint"):
                # Sent for production: what production may serve by the next
                # night, and with it these kinds (WARNING KINDS), and its day,
                # which the kinds keep once it is published. Not a build
                # production serves already, which only a New term run sends
                # (judge): told by that fingerprint, its kinds would pass the
                # next night for those of a published night, though the run
                # was never published, and the build production serves is
                # the night's that sent it first.
                v[KINDS_SENDABLE] = {"fingerprint": v.get("fingerprint"),
                                     "kinds": v["warning_kinds"], "day": self.day}
        if self.a.dry_run:
            v["kept_apart"] = DRY_APART
        elif v.get("built") and not v.get("blocking") and code == 0:
            # The newest real night fit for production is tonight's, whether
            # or not production serves it already: an older night waiting for
            # approval is not deployed over it (newer_fit). Only a night that
            # exits 0: one that does not fails its job, and no publish job
            # follows it. The record it replaces is kept beside it, for
            # --close to put back if a later step of the job fails.
            carried = v.get(NEWEST_FIT)
            v[FIT_CARRIED] = carried if isinstance(carried, dict) else None
            # `waits`: whether it waits for a person, in held_for_approval's
            # words, for the nights after it that send nothing to production
            # (approval_alerts).
            v[NEWEST_FIT] = {"run_id": str(v.get("run_id") or ""), "day": self.day,
                             "started": v.get("started"), "fingerprint": v.get("fingerprint"),
                             "waits": held_for_approval(v)}
        write_json(self.path, v)
        say(f"\nverdict: {'CLEAN' if v['clean'] else 'NOT CLEAN'} -> {self.path.as_posix()}")
        if self.a.dry_run:
            say(f"  {DRY_APART}")
        if v.get("off_main"):
            say(f"  {off_main_line(v['off_main'])}")
        for w in why + alarms:
            say(f"  - {w}")
        for w in v["warnings"]:
            say(f"  - warning: {w}")
        line = review_line(v, self.a.dry_run)
        if line:
            say(f"\nthe gate: {line}")
        if v.get("sources"):
            say("\nthe sources, one line each:")
            for r in v["sources"]:
                say(f"  {r['line']}")
        if v.get("sources_not_asked"):
            say("\nwhat the night does not ask, one line each:")
            for r in v["sources_not_asked"]:
                say(f"  {r['line']}")
        # "review" is true wherever the gate did not clear the night, a night
        # that did not build included: the safe side for anything that reads it.
        # "publishable" is false for a dry run whatever its build was (the
        # verdict still says): the step and the job that send a build to
        # production read it, and a branch GitHub's expressions take for main
        # (MAIN IS MAIN_REF EXACTLY) is a dry run's all the same.
        gh_output(built=bool(v.get("built")),
                  publishable=bool(v.get("publishable")) and not self.a.dry_run,
                  clean=bool(v["clean"]), day=self.day,
                  review=bool((v.get("review") or {"needed": True})["needed"]))
        tries = int(v.get("fetch_tries") or 1)
        gh_summary([f"### Nightly {self.day}: {'clean' if v['clean'] else 'not clean'}",
                    f"- built: {'yes' if v.get('built') else 'no'}; for production: "
                    f"{'yes' if v.get('publishable') else 'no'}"]
                   + ([f"- {DRY_APART}"] if self.a.dry_run else [])
                   + ([f"- {off_main_line(v['off_main'])}"] if v.get("off_main") else [])
                   + ([f"- **{v['warnings'][0]}**"] if from_db(v) and v["warnings"] else [])
                   + [f"- **error: {x}**" for x in alarms]
                   # The gate's line, under what leads the page.
                   + ([f"- {line}"] if line else [])
                   # Who started the night (WHO STARTED THE NIGHT), under it,
                   # and how many renewal dates are due (KNOWN EXPIRIES): the
                   # list's own words stay off this public page.
                   + ([f"- {v['started_by']['line']}"]
                      if isinstance(v.get("started_by"), dict) else [])
                   + ([f"- {v['expiries']['line']}"]
                      if isinstance(v.get("expiries"), dict) and v["expiries"].get("line") else [])
                   + ([f"- the day's files arrived whole on try {tries}"]
                      if tries > 1 and v.get("fetch") == "installed" else [])
                   + tried_lines(v)
                   + ([f"- the General Court's data page said{page_try(v)}: {v['data_page_said']}"]
                      if v.get("data_page_said") else [])
                   + [f"- {NEW_TERM_BOX}, {k}: {r}" for k, r in (v.get("new_term") or {}).items()
                      if k != "refused"]
                   + ([f"- {unpublished_note(v).strip()}"] if unpublished_note(v) else [])
                   + ([f"- {captions_line(caps)}"] if caps else [])
                   + ([f"- {KIND_DOC_FILES}{v['document_files']['said']}"]
                      if isinstance(v.get("document_files"), dict)
                      and v["document_files"].get("said") else [])
                   + ([f"- {KIND_LSR_TEXTS}{v['lsr_texts']['said']}"]
                      if isinstance(v.get("lsr_texts"), dict)
                      and v["lsr_texts"].get("said") else [])
                   + [f"- {w}" for w in why[:8]]
                   + [f"- warning: {w}" for w in v["warnings"]]
                   + ((["- the sources, one line each:"] + [f"  - {r['line']}" for r in v["sources"]])
                      if v.get("sources") else [])
                   + not_asked_page(v.get("sources_not_asked")))


def fit_record(v):
    """The newest real night fit for production, as the verdict `v` records it
    (NEWEST_FIT), or None. A verdict written before 7 October 2026 records
    none, and stands for itself: its own night, where that built a site fit
    for production and was not a dry run."""
    if not isinstance(v, dict):
        return None
    if NEWEST_FIT in v:
        r = v[NEWEST_FIT]
        return r if isinstance(r, dict) and str(r.get("run_id") or "") else None
    if v.get("kind") == "nightly" and v.get("built") and not v.get("blocking") and \
            not (v.get("asked") or {}).get("dry_run") and str(v.get("run_id") or ""):
        return {"run_id": str(v["run_id"]), "day": v.get("day"), "started": v.get("started"),
                "fingerprint": v.get("fingerprint")}
    return None


def newer_fit(newest, own):
    """The record of a real night that built a site fit for production after
    the run whose verdict is `own` started, by `newest` -- the last real
    night's verdict -- or None. Not this run, and not one older than it (this
    run's own record never reached the bucket, say). Which is older is told
    by when each started and, started the same second, by GitHub's run ids,
    which grow; where neither tells, the record stands, which keeps
    production as it is: the safe side. A newer night that built the very
    same site stands too: a New term run's deploy also lets what it accepted
    be kept, which no later night's approval should do for it."""
    r = fit_record(newest)
    if not r or str(r.get("run_id")) == str(own.get("run_id") or ""):
        return None
    theirs, mine = str(r.get("started") or ""), str(own.get("started") or "")
    if theirs and mine and theirs != mine:
        return r if theirs > mine else None
    ids = str(r.get("run_id") or ""), str(own.get("run_id") or "")
    if theirs and theirs == mine and all(x.isdigit() for x in ids):
        return r if int(ids[0]) > int(ids[1]) else None
    return r


def runner_deploy(a):
    """--deploy-to preview|production: a run's own build, to one of two places.

    A workflow step of its own, because it alone is given the Pages token.
    The run's own verdict decides. A preview needs a build that passed its
    checks, by the night's verdict, or a dry run's (DRY_VERDICT), whose
    preview goes to its own address (DRY_PREVIEW_BRANCH). Production
    reads only the verdict that came down with the site (RUN_VERDICT, from
    cloud.py site-down): this run's, not a dry run's, sending this build to
    production; the same site as the one judged (by fingerprint); this folder
    on REPO_BRANCH; and no newer real night fit for production since
    (newer_fit), which the last real night's verdict, as state-down brought
    it, records. So a dry run, or a newer night that did not build or was
    kept from production, never makes a waiting night unapprovable, and an
    older night is never deployed over a newer one production should get.
    """
    where = a.deploy_to
    site = Path(a.site)
    rid = github("GITHUB_RUN_ID")
    say(f"\n--- deploy to {where} ---")
    if where == "production" and a.dry_run:
        say("\nNOT DEPLOYED: a dry run sends nothing to production.")
        return 1
    vpath = RUN_VERDICT if where == "production" else DRY_VERDICT if a.dry_run else VERDICT
    v = load_json(vpath) or {}
    if rid and v.get("run_id") != rid:
        say(f"\nNOT DEPLOYED: {vpath.as_posix()} is the verdict of run "
            f"{v.get('run_id') or '(none)'}, not this run ({rid})."
            + (" The site came down without its own night's verdict." if where == "production"
               else ""))
        return 1
    if where == "preview":
        if not v.get("built"):
            say("\nNOT DEPLOYED: tonight's build did not pass its checks.")
            return 1
        # A dry run's to its own address, never the one a waiting night is
        # approved from (DRY_PREVIEW_BRANCH).
        target = DRY_PREVIEW_BRANCH if a.dry_run else PREVIEW_BRANCH
        base = f"https://{target}.{a.project}.pages.dev"
    else:
        if (v.get("asked") or {}).get("dry_run"):
            say("\nNOT DEPLOYED: this run's verdict is a dry run's, and a dry run sends nothing "
                "to production.")
            return 1
        if not v.get("publishable"):
            say("\nNOT DEPLOYED: tonight's verdict does not send this build to production.")
            return 1
        newer = newer_fit(load_json(VERDICT), v)
        if newer:
            said = (f"NOT DEPLOYED: a newer night, run {newer.get('run_id')} of "
                    f"{newer.get('day') or '?'}, has built a site fit for production since this "
                    "one, and this older build is not deployed over it; approve that one. (A dry "
                    "run, or a newer night that did not build or was kept from production, does "
                    "not stop this.)")
            say("\n" + said)
            PUBLISH_QUIET.parent.mkdir(parents=True, exist_ok=True)
            PUBLISH_QUIET.write_text(said + "\n", encoding="utf-8")
            return 1
        if fingerprint(site) != v.get("fingerprint"):
            say("\nNOT DEPLOYED: the site in this folder is not the build tonight's checks "
                "passed (its fingerprint differs).")
            return 1
        branch = current_branch()
        if branch != REPO_BRANCH:
            say(f"\nNOT DEPLOYED: this folder is on branch {branch or '(unknown)'}, not "
                f"{REPO_BRANCH}.")
            return 1
        target, base = PRODUCTION_BRANCH, a.base
    landed = upload_and_check(a, site, target, base)
    if where == "production" and landed and (v.get("asked") or {}).get("new_term") \
            and isinstance(v.get("census"), dict):
        # THE NEW TERM RUN'S COUNTS BECOME THE BASELINE HERE, and nowhere
        # earlier: this build is published, so the next night is gated
        # against it. The workflow's next step moves the files the run
        # accepted into the kit (cloud.py kit-release) and sends this up.
        write_json(CENSUS, {"census": v["census"], "fingerprint": v.get("fingerprint"),
                            "day": v.get("day"), "run_id": v.get("run_id"),
                            "sha": v.get("sha"), "new_term": True,
                            "published": datetime.now().isoformat(timespec="seconds")})
        say(f"\n  {NEW_TERM_BOX}: this build is published, so its counts are the baseline "
            f"now: {CENSUS}")
        # And the first-seen ledger its build left, which site-down brought
        # with the site: the old term's endings and the new term's first
        # items are what the next night reads as told; and the data API's
        # hashes, which came down with it the same way.
        say("  " + keep_first_seen())
        say("  " + keep_api_hashes())
    if where == "preview":
        v["preview"] = {"at": datetime.now().isoformat(timespec="seconds"),
                        "base": base, "landed": landed,
                        **({"functions": dict(FUNCTIONS_SEEN)} if FUNCTIONS_SEEN else {})}
        write_json(vpath, v)
    log = Path("logs") / f"nightly-{v.get('day', '')}.log"
    if log.exists():
        with log.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(LOG) + "\n")
    return 0 if landed else 1


def upload_and_check(a, site, target, base):
    """wrangler to `target`, four attempts, then the live check, retried --
    except where it could not read a file to its end, which looking again
    would not change. A deploy that lands has its Functions asked
    (functions_after), which never changes what this returns."""
    FUNCTIONS_SEEN.clear()
    out = ""
    for attempt in range(1, 5):
        # The pinned wrangler, with the branch named: PREVIEW_BRANCH is a
        # preview to Cloudflare, PRODUCTION_BRANCH is the site.
        r = child.run(["npx", "--yes", WRANGLER, "pages", "deploy", str(site),
                       f"--project-name={a.project}", f"--branch={target}",
                       "--commit-dirty=true"],
                      capture_output=True, shell=(sys.platform == "win32"))
        out = (r.stdout or "") + (r.stderr or "")
        for ln in out.rstrip().splitlines()[-12:]:
            say("  " + ln)
        if r.returncode == 0:
            break
        say(f"  upload attempt {attempt} of 4 failed")
    else:
        say("\nSTOPPED: the deploy failed four times. What was there before is still there.")
        return False
    for i, wait in enumerate(LIVE_WAITS, 1):
        time.sleep(wait)
        rc = run(["check_live.py", "--gate", "--base", base, "--site", str(site)],
                 f"what {base} is serving (look {i} of {len(LIVE_WAITS)})")
        if rc == 0:
            say(f"\nLive at {base}")
            # The site's Functions, asked once each (THE FUNCTIONS AFTER A
            # DEPLOY): said, and kept for runner_deploy, never the answer.
            functions_after(base, target)
            return True
        if rc == LIVE_NOT_CHECKED:
            # Looking again would read the same file and stop at the same byte.
            say(f"\n{LIVE_UNREAD}")
            return False
    say(f"\nDEPLOYED, BUT {base} IS NOT SERVING WHAT WAS BUILT, after "
        f"{sum(LIVE_WAITS)} seconds of looking. A previous version can be restored "
        "from the Deployments tab in Cloudflare.")
    return False


# ALERTS THAT REACH THE PERSON (14 October 2026, Batch C: the site looks after
# itself, so nobody reads the run's page every morning). A failed night already
# reaches them: its Healthchecks ping is /fail, and Healthchecks writes. These
# are the states that leave a night succeeding while something waits for a
# person, which the page said and nobody was told. --close writes them to
# ALERT_FILE, one line each, and the workflow's Healthchecks step sends /fail
# with the file as the ping's body, which Healthchecks puts in its email. It
# writes once when the check goes down and once when it comes back, not every
# night between: a refusal held for three nights is one email, and its "up"
# is the sign that it was cleared. Each line is this file's own sentence and
# none of a server's words. The captions backlog is not among them yet: it
# stands every night while YouTube refuses GitHub's machines, and an alert
# that never clears hides every other (Batch C item 4 adds it with the runner).
#
# A STANDING WARNING NEVER JAMS THE ALARM (18 October 2026,
# private/UNATTENDED_AUDIT_2026-10-18.md, sections 4.3.5 and 4.1). A failed
# check of the built site against the record, and the three reminders that
# fail on a date until a person acts (preflight.REMINDERS), were lines here,
# so from the day one fired -- the Register of Probate's on 2 December 2026 at
# the latest -- the night's check would have stayed down every night, and a
# refusal, a failed night or a held one after it would have sent no new
# email: Healthchecks writes on the change. They went to WARN_FILE then
# (warns_of), which the workflow sent to a check of their own,
# HEALTHCHECKS_WARN_URL; they stay on the run's page and in the verdict, for
# the morning triage, and since 7 November that is all (ONLY A NIGHT WAITING
# FOR APPROVAL IS EMAILED, below). So the night's check goes down only for
# what stops or holds the site.
#
# A NIGHT WAITING FOR APPROVAL IS THE WARNINGS' (the person, 22 October 2026:
# "move the approval alerts to the warnings check"). Every release waits for
# approval by design, and its /fail on the night's check read as a failure
# at 11:02 that morning. So held_for_approval's line went to the warnings'
# check (approval_alerts, since 7 November): the person is still told, and a
# "down" from the
# night's check always means something broke. A failed check of the built
# site, which holds the night for a reason that is a fault, stays here.
#
# What has stopped moving under a night that publishes (WHEN THE RECORD STOPS
# MOVING, 18 October 2026) was WARN_FILE's as well: the record standing still,
# a database piece not taken, the laptop's share or its caption runs behind,
# the captions inbox silent. Each stands until something moves, and none
# stops or holds the site.
#
# ONLY A NIGHT WAITING FOR APPROVAL IS EMAILED (the person, 7 November 2026:
# Healthchecks writes only when something needs them). The warnings' check
# had a /fail for every standing warning, so a failed check of the built
# site against the record that published all the same, or a captions inbox
# gone quiet, emailed "down" as a held night did. Now --close writes
# APPROVAL_FILE (the file WARN_FILE was) with held_for_approval's line alone
# -- a night the gate sends to production-review -- and the workflow pings
# HEALTHCHECKS_WARN_URL /fail with it, and plainly on the next night that is
# not held. The person renames that check "Night waiting for your approval";
# its secret keeps its name. Every other warning stands where it stood
# before it was ever emailed: in the verdict (standing_warnings, warnings)
# and on the run's page, for the morning triage.
ALERT_FILE = Path("logs/alert.txt")
APPROVAL_FILE = Path("logs/alert-approval.txt")


def held_for_approval(v):
    """The alert's sentence for a night the gate holds: one fit for
    production, on a workflow that routes by the gate (gate_on), whose
    verdict says it waits for a person, and that is not a New term run, which
    waits by design for the person who started it; "" otherwise."""
    r = v.get("review") if isinstance(v.get("review"), dict) else None
    asked = v.get("asked") if isinstance(v.get("asked"), dict) else {}
    if not (v.get("publishable") and gate_on() and r and r.get("needed")) or asked.get("new_term"):
        return ""
    why = "; ".join(str(x) for x in r.get("why") or []) or "the gate gave no reason"
    return (f"The night waits for approval, so the live site is not updated until a person "
            f"approves it: {why}. Approve the newest night waiting in production-review; an "
            "older one's site is kept only three days.")


def warns_of(v):
    """What warns and stands until a person acts, kept in the verdict
    (standing_warnings) for the morning triage: a night waiting for
    approval; the checks of tonight's build against the record that failed,
    the reminders among them; each part of the record that has stopped
    moving (WHEN THE RECORD STOPS MOVING), the laptop's record of its caption
    runs missing or old among them; and what the night depends on going
    wrong (THE NIGHT'S OWN HEALTH). [] for none. Only the first is emailed
    (approval_alerts, whose words it is)."""
    said = built_warn_alert(v.get("built_checks"))
    return (approval_alerts(v) + ([said] if said else []) + [s for _kind, s in not_moving_of(v)]
            + [s for _kind, s in health_warned(v, private=True)])


def approval_alerts(v):
    """What the approval check is told (APPROVAL_FILE, ONLY A NIGHT WAITING
    FOR APPROVAL IS EMAILED): held_for_approval's line, and nothing else
    that warns. [] for a night not held, which pings it plainly.

    ONLY TONIGHT'S, WHERE TONIGHT CAN BE APPROVED (the review of 7 November
    2026). A night whose job failed has no publish job, and a night that built
    nothing fit for production sends nothing there; either way the night
    production-review may hold is the newest one fit for production
    (NEWEST_FIT), which --close has put back for a failed job. Tonight's own
    line is said only where tonight is that night. Otherwise that night's
    state stands: still waiting where it waited, so a failed night does not
    clear a hold it cannot replace, and plain where it did not, so a failed
    night is not said to wait."""
    fit = v.get(NEWEST_FIT) if isinstance(v.get(NEWEST_FIT), dict) else None
    if fit is not None and str(fit.get("run_id") or "") == str(v.get("run_id") or ""):
        held = held_for_approval(v)
        return [held] if held else []
    waits = str((fit or {}).get("waits") or "")
    return [waits] if waits else []


def alerts_of(v):
    """What stops or holds the site after tonight, for the night's own
    check (ALERT_FILE), whether or not the night was clean: a refusal from
    the General Court on file, a hold on the SQL host, a check of tonight's
    build that holds the night (BUILT_CHECKS), and a night that was not
    clean, in that order. [] for none. A failed check against the record
    is warns_of's, and a night waiting for approval approval_alerts'."""
    out = []
    if refusal.MARK.exists():
        d = load_json(refusal.MARK)
        at = d.get("at", "an unknown time") if isinstance(d, dict) else "an unknown time"
        twice = isinstance(d, dict) and d.get("kind") == "dropped"
        out.append((f"The General Court's website dropped the connection two nights running, the "
                    f"last at {at}. Every fetch " if twice else
                    f"A refusal from the General Court has been on file since {at}. Every fetch ")
                   + "waits until a person clears it: python3 netcheck.py says what kind it was, "
                   "then python3 src/ops/cloud.py clear-refusal.")
    try:
        import probe_db
        held = probe_db.hold_standing()
    except Exception:   # noqa: BLE001 -- an alert must not stop the verdict
        held = None
    if held:
        out.append("The General Court's database is on hold: " + probe_db.hold_sentence(held) + ".")
    said = built_alert(v.get("built_checks"))
    if said:
        out.append(said)
    if not v.get("clean"):
        out.append("The night was not clean: " + plain_why(v))
    return out


def checks_word(result):
    """A job's result as the verdict keeps it: one of CHECKS_WORDS, lower case;
    "unknown" for nothing, or for anything else."""
    r = " ".join(str(result or "").strip().lower().split())
    return r if r in CHECKS_WORDS else "unknown"


def checks_line(result):
    """The code checks' line on the run's page and in the verdict."""
    r = checks_word(result)
    return (f"the code checks ({CHECKS_JOB}, beside the night) {CHECKS_WORDS[r]}"
            + ("" if r == "success" else ": nothing from this run goes to production"))


def checks_why(rec):
    """plain_why's sentence for a night whose code checks, beside it, did not
    pass: what stopped, and what did not (plain_why adds that nothing was
    published)."""
    r = checks_word((rec or {}).get("result"))
    return (f"The code checks {CHECKS_WORDS[r]}. They run beside the night in a job of their "
            "own, so the night's other steps ran as usual: this page and the verdict say what "
            "it took and built.")


def _ask_github(url, token, timeout=30):
    """One GET of GitHub's API, as JSON."""
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "granite-record-nightly", **({"Authorization": f"Bearer {token}"}
                                                   if token else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def checks_result(wait=CHECKS_WAIT, every=CHECKS_EVERY, ask=None, sleep=None, clock=None):
    """(result, said): what this run's job CHECKS_JOB came to, read off the
    run's own list of jobs (GITHUB_REPOSITORY, GITHUB_RUN_ID; the token in
    GH_TOKEN), looked at every `every` seconds while it runs, for `wait`
    seconds at most. The result is a word of CHECKS_WORDS: the job's
    conclusion once it has finished; "not finished" past the wait; "not in
    this run" where the list names no such job; "unknown" where no list could
    be read. Only GETs of this run's jobs, and it never raises."""
    repo, rid = github("GITHUB_REPOSITORY"), github("GITHUB_RUN_ID")
    if not (repo and rid):
        return "unknown", "GitHub names no run here (GITHUB_REPOSITORY, GITHUB_RUN_ID)"
    url = f"{GITHUB_API}/repos/{repo}/actions/runs/{rid}/jobs?per_page=100"
    token = github("GH_TOKEN")
    ask = ask or (lambda u: _ask_github(u, token))
    sleep, clock = sleep or time.sleep, clock or time.monotonic
    # What the last list that could be read said: None (none read yet),
    # "not in this run" (no such job) or "not finished" (the job still going).
    end, last, state = clock() + wait, "", None
    while True:
        try:
            got = ask(url)
            jobs = got.get("jobs") if isinstance(got, dict) else None
            if not isinstance(jobs, list):
                raise ValueError("no list of jobs")
            mine = [j for j in jobs if isinstance(j, dict) and j.get("name") == CHECKS_JOB]
            if mine and mine[-1].get("status") == "completed":
                j = mine[-1]
                return checks_word(j.get("conclusion")), (
                    f"{CHECKS_JOB}: {j.get('conclusion') or 'no conclusion'}"
                    + (f", finished {j['completed_at']}" if j.get("completed_at") else ""))
            state = "not finished" if mine else "not in this run"
            last = (f"{CHECKS_JOB} is {mine[-1].get('status') or 'in no state'}" if mine
                    else f"this run lists no job named {CHECKS_JOB!r}")
        except Exception as e:                                  # noqa: BLE001
            last = f"this run's jobs could not be read: {type(e).__name__}"
        if clock() >= end:
            return state or "unknown", f"after {wait // 60} minutes, {last}"
        sleep(every)


def checks_step():
    """--checks-result: checks_result() as the step output `result`, for
    --close's --checks, and a line in GitHub's log. Exit 0 whatever it read:
    --close decides what it means."""
    res, said = checks_result()
    print(f"{checks_line(res)} ({said})", flush=True)
    gh_output(result=res)
    return 0


def close_verdict(a):
    """--close: the workflow's own step results, folded into the verdict.

    The last word on a night, run whatever happened before it. If the night
    stopped before nightly.py wrote a verdict -- the kit did not come down, say
    -- the verdict state-down left here is an older night's, and this replaces it
    with one that says so, rather than letting last night's CLEAN stand.

    Exit 1 when any step it is told of failed, so a step allowed to carry on
    past its own failure -- the livestreams -- still fails the night at the end,
    unless tonight's record says only that it was not set up, a missing or
    refused YouTube key among them, which is a warning (youtube_warned).
    A night that was not clean puts plain_why()'s sentence at the top of the
    run's page on GitHub: an error when the job fails, a warning otherwise.
    A dry run's is its own verdict, kept apart (DRY_VERDICT): one that never
    started is said there, and the last real night's stands as it was. A dry
    weekly's likewise (WEEKLY_DRY_VERDICT), and the last real week's stands.
    """
    if a.weekly:
        path, apart = (WEEKLY_DRY_VERDICT, WEEKLY_DRY_APART) if a.dry_run else (WEEKLY_VERDICT, "")
    else:
        path, apart = (DRY_VERDICT, DRY_APART) if a.dry_run else (VERDICT, "")
    v = load_json(path)
    rid = github("GITHUB_RUN_ID")
    steps = {}
    for o in a.outcome:
        k, _, r = o.partition("=")
        steps[k.strip()] = r.strip()
    if not isinstance(v, dict) or v.get("run_id") != rid:
        older = v
        v = {"kind": "weekly" if a.weekly else "nightly", "run_id": rid,
             "sha": github("GITHUB_SHA"), "day": f"{datetime.now():%Y-%m-%d}",
             "clean": False, "built": False, "publishable": False,
             "not_clean": [f"the {'weekly job' if a.weekly else 'night'} stopped before "
                           "nightly.py recorded what it did"]}
        if not a.weekly:
            # A night that took neither source leaves the count of database
            # nights in a row as it was. Left out here, one night that never
            # started set it back to 0 in the middle of an outage, and the
            # error for DB_NIGHTS_MOST of them came that many nights late.
            v["db_nights"] = db_nights_of(older)
            v["db_stopped"] = db_stopped_of(older)
            if db_stopped_day_of(older):
                v["db_stopped_day"] = db_stopped_day_of(older)
            # ... and what the gate compares warnings with (WARNING KINDS): a
            # night that never started sent nothing and read nothing, so the
            # build production served, the newest one sent and the recent
            # published nights' kinds stay as they were, and a build published
            # before this night is known after it.
            # ... and the newest real night fit for production (NEWEST_FIT):
            # one that never started is no newer night, and an older one
            # waiting for approval stays approvable.
            # ... and the database pieces not taken, and since when (DB_MISSED):
            # a night that never started asked nothing, and leaves them.
            for k in (KINDS_SERVED, KINDS_SENDABLE, KINDS_PUBLISHED, NEWEST_FIT, DB_MISSED):
                if isinstance(older, dict) and isinstance(older.get(k), dict):
                    v[k] = older[k]
            # ... and who started it (WHO STARTED THE NIGHT): a night the
            # schedule had to start late is as late when it stops early.
            v["started_by"] = started_by_record()
            # ... and the private list of renewal dates (KNOWN EXPIRIES), which
            # state-down brought before the step that stopped.
            v["expiries"] = expiries_record(date.today())
        if a.dry_run:
            v["asked"] = {"dry_run": True}
            v["kept_apart"] = apart
            if not_main():
                v["off_main"] = not_main()
            gh_summary([f"- {apart}"]
                       + ([f"- {off_main_line(v['off_main'])}"] if v.get("off_main") else []))
    v["steps"] = steps
    failed = [f"{k} ({r})" for k, r in steps.items() if r not in ("success", "skipped", "")]
    # A REFUSED YOUTUBE KEY WARNS, AND THE NIGHT GOES OUT: the livestream
    # step's failure is not counted where tonight's own record says it was not
    # set up (youtube_warned), which the night's warnings already carry. Any
    # other failure of it -- a state it could not read, a step killed at its
    # limit, or a verdict that is not tonight's -- still fails the night.
    if steps.get("livestreams") == "failure" and youtube_warned(v.get("captions")):
        failed = [f for f in failed if not f.startswith("livestreams (")]
        v["livestreams_not_set_up"] = "warned, not failed: " + "; ".join(
            str(x) for x in v["captions"]["not_set_up"])
    # THE CODE CHECKS, FROM THEIR OWN JOB (CHECKS_JOB): what --checks-result
    # read, folded in as a step of the night's job is. Only "success" passes:
    # an empty result, one that was skipped or cancelled, or a step that could
    # not read it, is a failure, so a night is never clean on checks that did
    # not pass. Said on the run's page either way. A night told nothing (the
    # laptop's, which ran them first) keeps what main() recorded.
    told = getattr(a, "checks", None)
    if told is not None and not a.weekly:
        res = checks_word(told)
        v["checks"] = {"job": CHECKS_JOB, "result": res, "said": checks_line(res)}
        v["preflight"] = "passed" if res == "success" else "failed"
        gh_summary([f"- {checks_line(res)}"])
        if res != "success":
            failed.append(f"{CHECKS_JOB} ({res})")
    # THE WEEKLY'S COLD BUILD (NIGHT_SITE): what it came to, from its record,
    # into the week's results, which the morning triage reads, and its
    # warnings where it differs or did not finish (cold_warns). Never into
    # whether the week was clean or its job failed, and it holds no night. A
    # step that left no record is said as one. Told nothing (an older
    # workflow), nothing is said.
    told_cold = getattr(a, "cold", None)
    if a.weekly and told_cold is not None:
        cold = load_json(COLD_RECORD)
        if not isinstance(cold, dict) or str(cold.get("run_id") or "") != str(rid or ""):
            cold = {"result": "failed",
                    "why": f"it left no record (its step: {told_cold or 'no outcome'})"}
        said = cold_said(cold)
        v.setdefault("results", {})["the cold build"] = said
        v["cold_build"] = cold
        if cold_warns(cold):
            v["warnings"] = list(v.get("warnings") or []) + [f"the cold build {said}"]
        gh_summary([f"- the cold build {said}"])
    # THE BUCKET'S SIZE, BY PREFIX (cloud.py bucket-size, the weekly's step
    # before its fetches): into the week's results, which the morning triage
    # reads, with "bucket" the record and its warnings -- a lifecycle rule
    # that is not deleting -- among the week's. Never into whether the week
    # was clean or its job failed. A record of another run, or none, is said
    # with the step's outcome; told nothing (an older workflow), nothing is.
    told_bucket = getattr(a, "bucket", None)
    if a.weekly and told_bucket is not None:
        size = load_json(BUCKET_RECORD)
        if isinstance(size, dict) and str(size.get("run_id") or "") == str(rid or "") \
                and size.get("said"):
            said = str(size["said"])
            v["bucket"] = {k: x for k, x in size.items() if k not in ("before", "said")}
            v["warnings"] = list(v.get("warnings") or []) + [str(w) for w in
                                                             size.get("warnings") or []]
        else:
            said = ("not measured: the bucket-size step left no record this week "
                    f"(its step: {told_bucket or 'no outcome'})")
        v.setdefault("results", {})["the bucket"] = said
        # The run's page is public: the total, not the prefixes.
        gh_summary([f"- the bucket: {said.split(': ', 1)[0]}"])
    if failed:
        v["clean"] = False
        v.setdefault("not_clean", []).append("workflow steps that did not succeed: "
                                             + ", ".join(failed))
        # A FAILED JOB IS NO NEWER NIGHT FIT FOR PRODUCTION (FIT_CARRIED): this
        # step exits 1, the job fails, and no publish job follows it, so the
        # record tonight made of itself gives way to the one it replaced, and
        # a night already waiting for approval stays approvable.
        own = v.get(NEWEST_FIT)
        if not a.weekly and not a.dry_run and isinstance(own, dict) and \
                str(own.get("run_id") or "") == str(rid or v.get("run_id") or ""):
            carried = v.pop(FIT_CARRIED, None)
            v[NEWEST_FIT] = carried if isinstance(carried, dict) else None
    v["closed"] = datetime.now().isoformat(timespec="seconds")
    if not a.weekly and not a.dry_run:
        v["alerts"], v["approval_alerts"] = alerts_of(v), approval_alerts(v)
        # Kept, not emailed (ONLY A NIGHT WAITING FOR APPROVAL IS EMAILED).
        v["standing_warnings"] = warns_of(v)
        # Not `path`, which is the verdict's own and is written below.
        for alert, said in ((ALERT_FILE, v["alerts"]), (APPROVAL_FILE, v["approval_alerts"])):
            alert.parent.mkdir(parents=True, exist_ok=True)
            alert.write_text("".join(x + "\n" for x in said), encoding="utf-8")
    write_json(path, v)
    print(f"{path}: {'CLEAN' if v.get('clean') else 'NOT CLEAN'}"
          + ("" if v.get("clean") else " -- " + "; ".join(v.get("not_clean", [])[:4])))
    alarms = [str(x) for x in (v.get("alarms") or [])]
    if alarms and not failed and list(v.get("not_clean") or []) == alarms:
        # Built, and fit to go out, with something a person has to act on:
        # an error at the top of the run's page, and no failed job, because a
        # failed job publishes nothing.
        gh_annotate("error", "The night was built, with an error to act on",
                    "; ".join(alarms)[:400] + ". The build was not held back for it.")
        gh_summary([f"**Error:** {'; '.join(alarms)}"])
    elif not v.get("clean"):
        why = plain_why(v, a.weekly)
        gh_annotate("error" if failed else "warning",
                    f"Why the {'weekly job' if a.weekly else 'night'} "
                    f"{'failed' if failed else 'was not clean'}", why)
        gh_summary([f"**Why:** {why}"])
    elif v.get("warnings"):
        # Clean, and publishable, but something beside the record was kept
        # from an earlier night: said at the top of the run's page. Every
        # warning is a line nightly.py wrote from its own counts.
        gh_annotate("warning", f"The {'week' if a.weekly else 'night'} was clean, with a warning",
                    "; ".join(str(w) for w in v["warnings"])[:300]
                    + ". Everything else was taken as usual.")
    return 1 if failed else 0


# ---- Sunday night ------------------------------------------------------------

def seats(d):
    return sum(len(x) for x in d.values()) if isinstance(d, dict) else 0


def committee_count(d):
    return sum(len(x) for x in d.values() if isinstance(x, list)) if isinstance(d, dict) else 0


def cold_aside(dest, root="."):
    """--weekly --cold-aside DEST: the folder as the night left it -- the
    checkout, the kit and the state, as kit-down and state-down brought them
    -- copied to DEST before the week's fetches change any of it, less the
    build's cache and the lock (COLD_SKIP_TOP, at the top only). The number of
    files copied."""
    root, dest = Path(root).resolve(), Path(dest)
    if dest.exists():
        shutil.rmtree(dest)

    def skip(folder, names):
        return [x for x in names if Path(folder).resolve() == root and x in COLD_SKIP_TOP]
    shutil.copytree(root, dest, ignore=skip)
    return sum(1 for p in dest.rglob("*") if p.is_file())


def cold_build(dest, record=COLD_RECORD, build=None, now=None):
    """--weekly --cold-build DEST: build the folder cold_aside() set aside,
    with no .build_cache and the night's day stated, and compare its site with
    the night's (NIGHT_SITE, as state-down brought it), file for file. Writes
    `record` here, which --close folds into the week's verdict, and returns
    it. Never raises: a build that fails is its record's "failed".

    Compared only with the night the kit is of: the newest real night's
    verdict (VERDICT) names the run that kept NIGHT_SITE, or the folder holds
    another night's build than the one that built it, and that is said. A
    night of other code than this run's is compared all the same, and its
    differences are the code's: said, and no warning (cold_warns)."""
    dest = Path(dest)
    started = datetime.now()
    rec = {"at": started.isoformat(timespec="seconds"), "run_id": github("GITHUB_RUN_ID"),
           "sha": github("GITHUB_SHA")}

    def done(result, **kv):
        rec.update(result=result, finished=datetime.now().isoformat(timespec="seconds"), **kv)
        write_json(record, rec)
        say(f"\nthe cold build {cold_said(rec)}")
        return rec
    night = None
    try:
        night = json.loads(gzip.decompress((dest / NIGHT_SITE).read_bytes()).decode("utf-8"))
    except (OSError, ValueError, EOFError) as e:
        return done("not compared", why=f"no night's build to compare with ({NIGHT_SITE.as_posix()}: "
                                        f"{type(e).__name__})")
    last = load_json(dest / VERDICT) or {}
    rec.update(day=night.get("day"), night_run=night.get("run_id"), night_sha=night.get("sha"))
    if str(last.get("run_id") or "") != str(night.get("run_id") or ""):
        return done("not compared", why=(f"the newest night, run {last.get('run_id') or '?'}, built "
                                         f"nothing it kept, so the kit is not the one night "
                                         f"{night.get('run_id')}'s build was made from"))
    if not (dest / "build_all.py").exists() or (dest / ".build_cache").exists():
        return done("failed", why="the folder set aside is not a checkout, or keeps the build's cache")
    say("\n--- the cold build ---")
    try:
        day = date.fromisoformat(str(night.get("day"))).isoformat()
    except ValueError:
        return done("not compared", why=f"the night's day {night.get('day')!r} is not a day")
    import build_date
    env = {build_date.ENV: day}
    code = (build or (lambda: run(["build_all.py", "--local", "--no-captions"], "the cold build",
                                  cwd=dest, env=env, root=dest)))()
    if code != 0:
        return done("failed", why=f"build_all.py exited {code} in the folder set aside")
    try:
        cold = {p.relative_to(dest / "site").as_posix(): _sha256_of(p)
                for p in sorted((dest / "site").rglob("*")) if p.is_file()}
    except OSError as e:
        return done("failed", why=f"its site could not be read: {type(e).__name__}")
    got = cold_compare(night.get("files") or {}, cold)
    differ = sorted(got["changed"] + got["added"] + got["removed"])
    kv = {"compared": got["compared"], "same": got["same"], "differ": len(differ),
          "changed": len(got["changed"]), "added": len(got["added"]),
          "removed": len(got["removed"]), "first": differ[:COLD_NAMED],
          "minutes": round((datetime.now() - started).total_seconds() / 60, 1)}
    if night.get("sha") and rec["sha"] and night.get("sha") != rec["sha"]:
        kv["note"] = (f"the night was built from {str(night['sha'])[:12]} and this run is "
                      f"{rec['sha'][:12]}: other code, whose differences are its own")
    return done("same" if not differ else "differs", **kv)


# WHICH FAILED CHECK STOPS THE WEEKLY (22 December 2026; the owner asked that
# the parts of the site stop going down over each other). The weekly ran
# `preflight.py --code` first and took nothing if any one of its 1,470 checks
# failed. Three of the four weeks to 21 December took nothing for a check that
# has nothing to do with a fetch -- a sentence of a how-to guide twice, a
# seating chart's note and the bill requests' members once -- and the rosters,
# the chairs, the members who had left and the statutes stood 22 days old
# through the turn of the term. The night's own rule since 1 November is that
# the code checks run beside it and stop nothing they do not bear on.
#
# So the weekly stops only for a failed check that names something its fetches
# rest on: the refusal record and its lock, the fetchers and the takers it
# runs, the kit and state it brings down, the weekly itself. Any other failure
# goes on its page and in its verdict, by name, and the lists are taken. The
# code is read without its comments (pf_runner._bare_source). A
# preflight that leaves no list of what failed stops it, as before: silence is
# not a pass.
WEEKLY_CHECKS = Path("logs/weekly-code-checks.json")
WEEKLY_RESTS_ON = re.compile(
    r"\brefusal\b|gc_quiet|probe_db|netcheck|fetch_committee_members_db|fetch_members_db"
    r"|fetch_archive_db|fetch_committees|take_json|take_views|--weekly|last-weekly|weekly\.yml"
    r"|\bWEEKLY_|\.weekly\(|kit_up|kit_down|kit-up|kit-down|state_up|state_down|state-up"
    r"|state-down")


def weekly_checks(rc, path=None):
    """(whether the weekly may take anything, what its code checks came to) of
    `preflight.py --code --results`: its exit and the list it left."""
    if rc == 0:
        return True, "passed"
    got = load_json(path or WEEKLY_CHECKS)
    failed = got.get("failed") if isinstance(got, dict) else None
    if not isinstance(failed, list) or not failed:
        return False, "failed, and left no list of which check"
    stops = [f for f in failed if not f.get("source") or WEEKLY_RESTS_ON.search(str(f["source"]))]
    if stops:
        return False, "failed on what the fetches rest on: " + "; ".join(
            str(f.get("name") or f.get("fn")) for f in stops)
    return True, (f"{len(failed)} failed, none that the fetches rest on: "
                  + "; ".join(str(f.get("name") or f.get("fn")) for f in failed))


def weekly(a):
    """--runner --weekly: the Sunday fetches, whole or not at all, and what they changed.

    Four things the build reads and the day's files do not carry, each fetched
    into the scratch folder and swapped in only if it arrived whole and is not
    sharply smaller than what it replaces:

      data/committee_members.json   who sits on each committee (the database)
      former_members.json           members who have left (the database; merged)
      db/StatStudMembers.psv and    the study committees' members, and the bill
      db/vStatStudTemp.psv          that made each (the database)
      committees.json               chairs, vice chairs, aides and rooms (two
                                    pages of gc.nh.gov, under the refusal rule)

    One at a time, a few seconds apart, under the same lock and the same
    refusal record as the night; the database first, the web server last.

    --new-term, the week a term's committee assignments are cleared and made
    again: the rosters, the committee list and the study committees' views are
    taken however much smaller, though never empty, for this one run. The
    members who have left are a merge, which is never smaller, and keep their
    guard. Ticked without the fetch it does nothing, and says so.

    A dry run -- every run of a branch other than main (A WEEKLY OFF MAIN IS
    A DRY RUN TOO, in the docstring) -- fetches and checks as any week, and
    its verdict is WEEKLY_DRY_VERDICT, never WEEKLY_VERDICT; cloud.py sends
    none of what it took back to the kit. A New term week there does nothing,
    and says to run it from main.
    """
    started = datetime.now()
    day = f"{started:%Y-%m-%d}"
    v = {"kind": "weekly", "day": day, "started": started.isoformat(timespec="seconds"),
         "run_id": github("GITHUB_RUN_ID"), "sha": github("GITHUB_SHA"),
         "asked": {"fetch": not a.no_fetch, "new_term": a.new_term, "dry_run": a.dry_run},
         "results": {}, "clean": False}
    if a.dry_run:
        v["kept_apart"] = WEEKLY_DRY_APART
    if not_main():
        v["off_main"] = not_main()
    path = WEEKLY_DRY_VERDICT if a.dry_run else WEEKLY_VERDICT
    shrink = NEW_TERM_SHRINK if a.new_term else SWAP_SHRINK
    code = 1
    lock = Path(".nightly.lock")
    # The weekly has always taken the lock over whatever it found (GitHub's
    # machine starts empty); it still does, but through the same exclusive make.
    lock.unlink(missing_ok=True)
    take_lock(lock, f"{started:%Y-%m-%d %H:%M} pid {os.getpid()} (weekly)")
    say("=" * 74)
    say(f"Granite Record weekly  {started:%Y-%m-%d %H:%M}")
    say("=" * 74)
    say(f"on GitHub's machine: commit {v['sha'][:12] or '(not on GitHub)'}; "
        f"the refusal record is {refusal.MARK}"
        + (f"; a dry run: it keeps nothing it takes, and its verdict is kept apart in "
           f"{WEEKLY_DRY_VERDICT.as_posix()}" if a.dry_run else "")
        + (f"; {NEW_TERM_BOX}: smaller committee lists accepted, once" if a.new_term else ""))
    if v.get("off_main"):
        say(f"  {off_main_line(v['off_main'])}")
    before = {"committee_members": load_json("data/committee_members.json") or {},
              "former_members": load_json("former_members.json") or {},
              "committees": load_json("committees.json") or {},
              "study": {x: count_lines(Path("db") / f"{x}.psv")
                        for x in STUDY_WEEKLY + STATUTE_VIEWS if (Path("db") / f"{x}.psv").exists()}}
    try:
        if a.new_term and (a.dry_run or a.no_fetch):
            # Clean, and having taken nothing, its page used to say the lists
            # "were taken however much smaller". And a dry run keeps nothing it
            # takes -- on a branch other than main, whatever its boxes say --
            # so the switch to a new term's lists is never one (7 October 2026).
            refused = (REFUSED_NOT_MAIN if v.get("off_main") else
                       REFUSED_DRY if a.dry_run else REFUSED_NO_FETCH)
            say("\nSTOPPED: " + WEEKLY_NEW_TERM_REFUSED[refused])
            v["new_term"] = {"refused": refused}
            v["not_clean"] = [f"{NEW_TERM_BOX} was {refused}: nothing was taken"]
            return 1
        WEEKLY_CHECKS.unlink(missing_ok=True)
        may, v["preflight"] = weekly_checks(
            run(["preflight.py", "--code", "--results", WEEKLY_CHECKS.as_posix()], "preflight"))
        if not may:
            say(f"\nSTOPPED: the code checks {v['preflight']}. Nothing fetched.")
            v["not_clean"] = [f"the code checks {v['preflight']}"]
            return 1
        if v["preflight"] != "passed":
            say(f"\nTHE CODE CHECKS: {v['preflight']}. The lists are taken all the same.")
        if a.no_fetch:
            say("\n--- fetch ---\n  skipped: --no-fetch")
            code = 0
            v["clean"] = True
            return 0
        ok, why = gc_quiet()
        if not ok:
            say(f"\nFETCH DEFERRED: {why}")
            v["results"]["all"] = f"deferred: {why}"
            return 1
        res = v["results"]
        with refusal.hold("weekly"):
            res["committee_members"], _ = take_json(
                "who sits on each committee, from the database",
                ["fetch_committee_members_db.py"], "data/committee_members.json", seats,
                shrink=shrink)
            time.sleep(4)
            res["former_members"], _ = take_json(
                "members who have left, from the database",
                ["fetch_members_db.py"], "former_members.json", len, seed=True, shrink=0.0)
            time.sleep(4)
            study = take_views(STUDY_WEEKLY, "the study committees' members and bills, "
                                             "from the database", shrink=shrink)
            res.update({f"study {k}": r for k, r in study.items()})
            time.sleep(4)
            laws = take_views(STATUTE_VIEWS, "the statutes, from the database",
                              shrink=STATUTE_SHRINK)
            res.update({f"statutes {k}": r for k, r in laws.items()})
            time.sleep(4)
            if refusal.MARK.exists():
                res["committees"] = "not asked: a refusal is on file"
            else:
                res["committees"], rc = take_json(
                    "chairs, vice chairs, aides and rooms, from gc.nh.gov",
                    ["fetch_committees.py"], "committees.json", committee_count,
                    shrink=shrink)
                if rc == 2 and web_said_no():
                    say("\nREFUSED while fetching. Recorded; every fetch now waits for a person.")
        carry_on(v)
        report = write_weekly_report(day, before)
        say(f"\n  what changed: {report}")
        bad = [f"{k}: {r}" for k, r in res.items() if not str(r).startswith("installed")]
        v["not_clean"] = bad
        v["clean"] = not bad
        code = 0 if not bad else 1
        return code
    finally:
        lock.unlink(missing_ok=True)
        shutil.rmtree(SCRATCH, ignore_errors=True)
        v.update(finished=datetime.now().isoformat(timespec="seconds"), exit=code)
        write_json(path, v)
        say(f"\nverdict: {'CLEAN' if v.get('clean') else 'NOT CLEAN'} -> {path.as_posix()}")
        if a.dry_run:
            say(f"  {WEEKLY_DRY_APART}")
        gh_output(clean=bool(v.get("clean")), day=day)
        took = sum(1 for r in v["results"].values() if str(r).startswith("installed"))
        refused = (v.get("new_term") or {}).get("refused")
        gh_summary([f"### Weekly {day}: {'clean' if v.get('clean') else 'not clean'}"]
                   + ([f"- {WEEKLY_DRY_APART}"] if a.dry_run else [])
                   + ([f"- {off_main_line(v['off_main'])}"] if v.get("off_main") else [])
                   + ([f"- the code checks: {v['preflight']}"]
                      if v.get("preflight") not in (None, "passed") else [])
                   + ([f"- {NEW_TERM_BOX}: "
                       + WEEKLY_NEW_TERM_REFUSED.get(refused, WEEKLY_NEW_TERM_NO_FETCH)]
                      if refused else
                      [f"- {NEW_TERM_BOX}: for this run only, a committee list could come back "
                       f"any amount smaller, though never empty; {took} of the "
                       f"{len(v['results'])} below were taken"] if a.new_term else [])
                   + [f"- {k}: {r}" for k, r in v["results"].items()])
        say("\n" + "=" * 74)
        say(f"finished {datetime.now():%H:%M}, "
            f"{(datetime.now() - started).seconds // 60} min, exit {code}")
        say(cpu_line(cpu_record()))
        if machine_lows():
            say(f"the machine: {machine_lows()}")
        logs = Path("logs")
        logs.mkdir(exist_ok=True)
        (logs / f"weekly-{day}.log").write_text("\n".join(LOG) + "\n", encoding="utf-8")


def write_weekly_report(day, before):
    """reports/gc-changes-weekly-<day>.md: seats added and ended, members who have
    left, committees' leadership, and the study committees' row counts."""
    lines = [f"# What the weekly refresh changed, {day}", ""]

    old, new = before["committee_members"], load_json("data/committee_members.json") or {}
    lines += ["## Committee seats (data/committee_members.json)", ""]
    seat_lines = []
    for code in sorted(set(old) | set(new)):
        o = {m.get("id"): m for m in old.get(code, []) if isinstance(m, dict)}
        n = {m.get("id"): m for m in new.get(code, []) if isinstance(m, dict)}
        parts = []
        for label, ids in (("added", [i for i in n if i not in o]),
                           ("gone from the table", [i for i in o if i not in n]),
                           ("seat ended", [i for i in n if i in o and o[i].get("seat_active")
                                           and not n[i].get("seat_active")]),
                           ("seat resumed", [i for i in n if i in o and not o[i].get("seat_active")
                                             and n[i].get("seat_active")])):
            if ids:
                src = n if label != "gone from the table" else o
                parts.append(f"{label}: " + ", ".join(
                    f"{src[i].get('name', i)} ({src[i].get('party_code', '?')})" for i in ids))
        if parts:
            seat_lines.append(f"- {code}: " + "; ".join(parts))
    lines += (seat_lines or ["No change."]) + [""]

    old, new = before["former_members"], load_json("former_members.json") or {}
    lines += ["## Members who have left (former_members.json)", ""]
    added = [k for k in new if k not in old]
    lines += ([f"- {k}: {new[k].get('name', '?')} ({new[k].get('party', 'no party given')})"
               for k in sorted(added)] or ["No one newly listed."]) + [""]

    old, new = before["committees"], load_json("committees.json") or {}
    lines += ["## Committees, chairs and rooms (committees.json)", ""]
    c_lines = []
    for ch in sorted(set(old) | set(new)):
        o = {r.get("code"): r for r in old.get(ch, []) if isinstance(r, dict)}
        n = {r.get("code"): r for r in new.get(ch, []) if isinstance(r, dict)}
        for k in sorted(set(o) | set(n), key=str):
            if k not in o:
                c_lines.append(f"- {ch} {n[k].get('name', k)}: new")
            elif k not in n:
                c_lines.append(f"- {ch} {o[k].get('name', k)}: no longer listed")
            else:
                for f in ("chair", "vice_chair", "aide", "location"):
                    if (o[k].get(f) or "") != (n[k].get(f) or ""):
                        c_lines.append(f"- {ch} {n[k].get('name', k)}: {f.replace('_', ' ')} "
                                       f"was {o[k].get(f) or '(none)'}, now {n[k].get(f) or '(none)'}")
    lines += (c_lines or ["No change."]) + [""]

    lines += ["## Study and statutory committees (db/)", ""]
    for x in STUDY_WEEKLY:
        p = Path("db") / f"{x}.psv"
        now = count_lines(p) if p.exists() else 0
        lines.append(f"- {x}: {now:,} rows, was {before['study'].get(x, 0):,}")
    lines += ["", "## The statutes (db/)", ""]
    for x in STATUTE_VIEWS:
        p = Path("db") / f"{x}.psv"
        now = count_lines(p) if p.exists() else 0
        lines.append(f"- {x}: {now:,} sections, was {before['study'].get(x, 0):,}")
    out = REPORTS / f"gc-changes-weekly-{day}.md"
    REPORTS.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    sys.exit(main())
