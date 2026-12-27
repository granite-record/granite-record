# Granite Record — Architecture

How the code and the data work: where the record comes from, how it becomes
one table and then one site, what each part guarantees, and the rough edges
that are known. It explains why things are shaped the way they are, so that a
change can keep the shape.

Where a number here disagrees with `STATE.md`, which
`python3 src/ops/handoff.py` writes, `STATE.md` is generated and this is not. The history of how the code
got here -- the plans, the measurements taken along the way, and the order
the work was done in -- is kept privately rather than in this repository.

---

## Where the code lives

The repository root holds only what something outside the repository runs by
name: the pipeline (`build_all.py`), the night (`nightly.py`), the checks
(`preflight.py`), the refusal tools (`refusal.py`, `netcheck.py`) and the
deploy (`publish.bat`); beside
them `_paths.py`, the config and the documents, and, untracked, the day's
files as the night installs them and what the build writes. The tools that
keep the site running rather than build it are in `src/ops/`, run by their
path: the kit (`cloud.py`), the livestream index (`livestreams.py`), the pull
of reader reports (`compile_reports.py`) and a working session's first and
third commands (`inventory.py`, `handoff.py`). The data git keeps is in five
folders, each with a README saying what it holds and who writes it:
`corrections/` (what a person corrects or adds by hand, which no script
writes), `review/` (a person's checks: the stopwatch times and the bench),
`records/` (official lists and documents as published: the past sessions'
roll calls, the district lists, the Secretary of State's documents),
`collected/` (what was gathered from outside sources: the channels' video
indexes, the towns' clerks and officials) and `generated/` (what is computed
ahead of time: careers, places, the topic model's settings, the timestamp
scores, the district map's geometry). Everything else is under `src/`, one
folder per job: the front end (`bills.html`, `components.js`, `app.js`,
`find.js`, `app.css`, a bill's print sheet, `print.js` and `print.css`, and
the district map's `map.js` and `map.css`) is in
`src/pages/` beside the builders that read it. `app.css` is the one
stylesheet: every page links it, the record pages and the five
`build_pages.py` writes alike, so where a rule sits in it decides only the
cascade, and the copy published in `site/` is the file without its comments.
So is every script's (since 23 October 2026: `src/pages/strip_js.py`, which
reads the script rather than guessing at it, refuses what only the grammar
could settle, and publishes a script it refuses as it is): the comments in
`src/pages/` are the documentation, and a phone is sent only the code --
`app.js` 82 KB over the wire rather than 189. `preflight` runs every node
harness that loads a page's script on the published copy as well as on the
source, and holds the two to the same result.
A builder's own script -- a page's filter, a tab strip, the theme and
language scripts in every page's head -- is a file in `inline/` beside the
builder (since 20 November 2026, when the builders' strings moved out: all
but two Spanish patches and the head of `site/billmatch.js`, each kept with
its reason in preflight's `_INLINE_KEPT`), so a JavaScript tool and the
search for dead code can read it. The builder has it
through `inline_js.script()`, which fills a hole written `__NAME__` and
refuses one left empty or a value with no hole, and writes it into its page
exactly as the Python string did; the folder is not a code folder, nothing
copies it into `site/`, and each file is read by its own builder alone.
`app.js` itself is written from its parts in `src/pages/app/` (since
20 November 2026): its first line, the version stamp, then the files there
joined in the order of their names (`NNN-what.js`), cut where its own
headers already divided it and at each `BILLMATCH` region, so that the
joined file is the one it was, byte for byte. It stays in the repository,
written by `src/pages/app_parts.py`, and everything that reads it -- the
build, the fast path, the search index, the checks and their node
harnesses -- reads the joined file and never a part; preflight's
`_app_js_is_its_parts` holds the two equal, and `src/pages/app_parts.py --split`
carries an edit merged into `app.js` back into its parts. The parts carry
no stamp, so a part changed is `app.js` changed, and are no input of a
build (`build_inputs.NOT_INPUTS`).
The rules for those five pages alone are scoped to them with
`:where(body.pg)`; a record page's rule that would redraw them is scoped
away with `:where(body:not(.pg))` (the note at the top of `app.css`). The
frame of every page -- the header and its nav, the footer, the head's icons,
fonts and theme script -- is `chrome.py`'s: `bills.html` carries a
`<!-- CHROME:... -->` slot for each part, which `shell.template()` fills,
and `build_pages.shell()` asks for the same four, so the nav is edited in
one place (and its second row and the footer's map in one table,
`chrome.ROWS`). The `dom_stub.js` that `preflight` loads the front end against
is in `tests/`. `src/README.md` has the tree and the rule
for where a new file goes, and each folder's own README says what it holds:

    src/fetch/gc_web/    asks gc.nh.gov's web server
    src/fetch/gc_db/     asks the General Court's SQL host
    src/fetch/youtube/   asks YouTube
    src/fetch/other/     asks anyone else
    src/parse/           decides the record from what is already on disk
    src/towns/           towns, districts, counties and their officials
    src/hearings/        proceedings, their recordings, timestamps and the scorer
    src/pages/           writes what a reader gets in site/
      words/             the words the pages say, as JSON: the chips, the kinds
                         of meeting, the votes, the glossary, what an interim
                         study report said (data, not code)
    src/checks/          looks at something and reports
    src/lib/             the few modules every stage shares
    src/ops/             keeps the site running: the bucket, the livestreams,
                         the reader reports, a session's first commands

**The network boundary is a folder.** A fetcher sits in the folder of whose
server it asks, because that is what decides what can go wrong, and
`preflight` holds the line from what each file does rather than from its
name: a `refusal.check()` outside `fetch/gc_web/`, the SQL host outside
`fetch/gc_db/`, yt-dlp outside `fetch/youtube/`, or a request from any folder
under `src/` outside `fetch/` -- `checks/` asking graniterecord.org is the one
exception -- fails it. So `parse/`, `towns/`, `hearings/`, `pages/` and `lib/`
ask nobody anything and are free to run. The entry points that do ask stay
outside `fetch/`: `nightly.py` and `netcheck.py` at the root, and
`livestreams.py` and `cloud.py` in `src/ops/`, the night's livestream step
being the one script outside `fetch/youtube/` allowed to ask YouTube. Every
script that carries a gc.nh.gov address, wherever it sits, is held to
`refusal.check()` but `netcheck.py`, which is what a person runs to diagnose
a refusal.

**Names are bare and unique.** Every import and every launch is by bare name:
`_paths.py` puts each code folder on the import path, and whatever starts a
script as a process -- `build_all.py`'s steps, `nightly.py`, the lane --
finds it through `_paths.script`. So a file can move between
folders without anything that names it changing. A command a person types
gives the path from the root --
`python3 src/hearings/probe_alignment.py --truth` -- and `preflight` fails a
tracked command that names a script under `src/` without its folder, which
typed from the root answers "can't open file".

**`build_site_v2.py` comes apart by subsystem** (the refactor's finding 4,
20 November 2026), a subsystem a commit and the built site the same bytes
after each: the passage rail and the journey are `journey.py`, a bill's
status (the status vocabulary, `classify`, `closing_stage`, `next_step`) is
`status.py`, a proceeding as a station on the page and the caption times
withheld before one is drawn are `stations.py`, a member -- how one is named
(`member_labels`, a member's page address), the roll calls and the floor as
a member's record reads them, former members, attendance and the legislator
pages' files (`build_legislators`) -- is `members.py`, what the two chambers
did with each other's version is `conferences.py`, a bill's amendments and
its text (`bill_amendments`, `bill_text_block`) are `amendments.py`, the
rail's endings -- a bill the session's end killed with no vote, on the table
or in interim study (`table_death`, `study_ending`) -- are `endings.py`,
what a bill's committees reported and who spoke at its hearings
(`committee_reports`, `attach_hearing_reports`) is `hearing_reports.py`, the
members a bill's record names -- its sponsors with the Manual's seats and
parties, each ballot's voter, a motion's mover, a report's author
(`bill_sponsor_list`, `vote_member`) -- are `sponsors.py`, a bill's topic as
the index files it (`unify_vocabulary`) is `bill_topics.py`, what a bill's
text says it changes (`bill_amends`, `constitution_targets`) is
`bill_statutes.py`, a bill's roll calls as its Votes tab draws them and the
card of a roll call on no bill (`bill_rollcalls`, `write_nobill_cards`) are
`bill_votes.py`, a constitutional amendment's ballot (`load_ballots`,
`ballot_card`, `cacr_to_the_voters`) is `cacr_ballots.py`, the database's
status codes where the status page states nothing (`db_statuses`,
`fill_status_from_db`) are `db_status.py`, what a bill's page cites and
lists of its record (`_cite`, `bill_documents`, `journal_story`,
`record_notes`) is `documents.py`, a bill's docket lines and the stages its
history tells (`docket_lines`, `stages_told`, `settled_step`, `chapter_of`)
are `docket_told.py`, what became of a bill and where that answer came from
(`bill_disposition`, `ended_with_the_term`, `journey_disagrees`) is
`disposition.py`, where the session is (`session_over_in`, `build_status`)
is `session_status.py`, what `main` adds to the bills' pages after the loop
-- a standing note, the related bills, the same number in other terms, the
tags (`add_related`, `site_tagging`) -- is `related.py`, and what they share
with the rest of it -- what a bill of each kind has to clear, a bill's
letters, the chip's six words, the docket line, a cited volume's address --
is `parts.py`'s. A module split out of `build_site_v2` never imports it back
(`_import_cycles_cut`), and `build_site_v2` imports every moved name back
where it was, so `build_site_v2.journey` and the rest still answer for every
caller; `preflight`'s `_site_*` checks after `_import_cycles_cut` hold each
move whole and not undone. `build_bills` and `main` stay in `build_site_v2`,
with the pieces of a bill's index row (`bill_index_row`, `chip_word`) and
the steps the two are made of, each a block of its body lifted out as it
stood and called where it was (20 November 2026): `build_bills`' setup
(`sponsor_pool`, `members_who_left`, `early_sponsor_parties`), its loop's
(`status_record`, `journey_told`, `rail_drawn`, `stations_drawn`,
`record_events` and the rest) and its reports (`say_statuses` to
`say_hearing_reports`); `main`'s loading, a file or a family of files a
step (`bills_with_topics` to `ballots_by_bill_and_member`); and, on 23
November 2026, the record a bill's page reads, its dict joined from eleven
named parts in its own order (`record_history` to `record_tags`), and the
rest of `main`: the members' records (`sitting_members_joined` to
`term_seats_and_voters`), the index's files (`write_index_files`), the home
page's data (`write_home`, made of `home_actions` to
`home_latest_sessions`), `meta.json` (`write_meta`) and its closing lines
(`say_site_data`).

## How it runs

The site is built and published by a night on GitHub's machines and fed by
the maintainer's laptop, and the two meet in a private Cloudflare R2 bucket
rather than on either machine. `nightly.py`'s docstring is the long version
of the first four parts below, `cloud.py`'s of the morning and the kit, and
`src/ops/livestreams.py`'s of the captions.

**The night, on GitHub.** `.github/workflows/nightly.yml` runs every night at
08:17 UTC on an empty Windows machine, from the commit of the branch it was
started on -- `main` on a schedule. The start is the night timer's
(`workers/night-timer/`, a Cloudflare Worker that dispatches the workflow at
08:17 UTC, since 23 October 2026, because GitHub's scheduler had begun
starting the night hours late); GitHub's own cron stays as the fallback, and
`workers/night-timer/README.md` says how its token is made and renewed. The
verdict says who started each night (`started_by`: the timer, the schedule or
a person, from the workflow's `STARTED_BY` and its job `started`), and since 16
November 2026 a night the schedule started more than 15 minutes after 08:17 --
which it reaches only when it found no run of the timer's -- warns that the
timer's token may have expired, naming that README (`nightly.started_by_warned`,
of a kind the gate never holds a night for). Its first job brings the small state
files and the kit down from R2 (`cloud.py state-down`, `cloud.py kit-down`),
looks for new livestreams (`src/ops/livestreams.py --since-state`), and runs
`nightly.py --runner`: the day's bulk files from gc.nh.gov, asked only when no
refusal is on file; since 16 November 2026, after its list of calendars and
journals, those documents the kit does not hold, 25 a night at most, their
text, and the House committees' reports, the amendments and the meetings read
off it again where it changed (`nightly.take_document_files`), each House
Calendar under the archive's name, `HC001` -- one the list gave as "HC 1", as
it gave the 2027 session's first calendar, is put under it before the list is
read (`fetch_calendar_archive.renumber`, 25 November 2026), while the Senate's
calendars and the journals keep a source name as they always have; since 17
November 2026, after those, the bill requests' texts the request list links and
the kit does not hold, 60 a night at most, and their text
(`nightly.take_lsr_texts`); the rebuild,
`build_all.py --local --no-captions`, since
that machine holds no caption files; and the gates -- `preflight.py --code`
(since 16 November 2026 a job of its own beside the night, `checks`, from the
same commit: nothing waits for it, the publish job needs it to have passed,
and the night reads its result at the end, `nightly.py --checks-result`, and
its verdict is clean only where it passed),
`src/checks/check_site.py`, a census of the build against the last good
build's counts (`archive/census.json`), and a ceiling of 95,000 files
(`FILE_CEILING`) that nothing lifts. The census, the tree hash and the list of
every file with its sha256 are made from one walk of the built site, which
reads each file once (`nightly.SiteWalk`, since 19 November 2026). A build that passes goes to a preview
address and, when the night judged it fit for production, to the bucket as
one archive for the second job; what the night changed goes back to the kit
(`cloud.py kit-up`); and the night's verdict -- what it did,
whether it was clean, its warnings and its errors -- is written to
`archive/last-night.json` and kept in the bucket as `state/last-night.json`.
A dry run's verdict is kept apart, in `archive/last-dry-run.json`
(`state/last-dry-run.json`): it leaves the night's verdict, the census and
the gate's records as the last real night left them, and its kit-up and
state-up send back only what it fetched -- the archive's copy of each file
the export served that night, sent only where its bytes are the sha256 its
name says, and a refusal or a hold -- with its own verdict and its logs, the
logs under `logs/<date>/dry-run/`, so nothing its branch's code made or
chose is read by `main`'s next night: not the day's files it installed, and
not the archive's index or day records, which `main`'s next night appends to. The workflow's `DRY_RUN` says so to
every step, and `nightly.py` and `cloud.py` read it themselves. A dry run's
preview goes to its own address, `dry-run.graniterecord.pages.dev`, and never
to `nightly.graniterecord.pages.dev`, where a night waiting for approval is
looked at before it is approved.
Every run of a branch other than `main`, the nightly's or the weekly's, is a
dry run whatever its boxes say (since 7 October 2026): `DRY_RUN` reads the
ref and `nightly.py` and `cloud.py` read `GITHUB_REF` themselves -- comparing
it with `refs/heads/main` exactly, so that a run naming no ref, or a branch
named `Main`, which GitHub's case-blind expressions take for main, is a dry
run too, sends nothing to production and pings nothing -- its title
says "not main", the publish job runs only for `main`, a New term run there
is refused, a dry weekly keeps its verdict apart in
`archive/last-dry-weekly.json` and sends back none of the lists it took, and
no dry run pings Healthchecks, whose check watches only the scheduled night,
a real run by hand of `main` and a real week that failed. Every dry run of
either workflow waits behind any other in a group of the workflows' own
level, `dry-runs`, before its job joins `gc-night`, because GitHub keeps one
waiting run per group and a second dry run queued there cancelled a
scheduled night waiting behind the first.
The rebuild also writes `/changes/`, what the email sender reads
(`src/pages/follow_changes.py`, from the feeds' own items), deciding what is
new by a first-seen ledger: `build_feeds.py` reads `archive/first-seen.json`
and leaves its own beside it, and the night keeps that only where it writes
the census -- a build the gates accept, or a New term run's once its deploy
has landed, for which `site-up` carries it with the site -- so a stopped
night, a dry run -- every run off `main` among them -- or a rejected switch
changes nothing the next night reads.
With no ledger it goes by the record's own dates for that night, and the
verdict says so.
The ledger also keeps, while the members-elect file is drawn, the seat each
followed member was elected to other than their own, because the General
Court gives a member who changes chamber a new number: the night the roster
turns, `build_feeds.continuations` finds them in that seat and their follow
moves to the new key, with an ending that says where they sit, rather than
telling their followers they left.
That night their page is one page as well: `member_links.links` joins the
earlier number to a sitting member who has no vote yet where it voted in the
newest term, and every address a member's page had in a term whose roster is
frozen answers with a 301 to the page their record is on now
(`members.turned_addresses`, a sitting member's in their row of
`legislators.json`, a former member's in theirs). A member the daily roster
seats on a committee is on that committee's page before the Sunday seat table
has a row for them (`build_committees.who_sits`).
The second job deploys to production. It sits behind one of two GitHub
environments, which the release gate below chooses between: `production`,
which has no reviewer, for a night the gate clears, and `production-review`,
which waits for a person's approval, for every other. And
`nightly.py --deploy-to production` deploys a run's own build by that night's
own verdict, which `cloud.py site-up` sends with the site and `site-down`
brings back: a dry run's verdict, a site whose fingerprint is not the one
judged, or a checkout not on `main` is refused, and so is an older night once
a newer one has built a site fit for production and finished its job
(`newest_fit`). A dry run, or a newer night that built nothing for
production or whose job failed, can no longer make a night waiting for
approval unapprovable. The weekly workflow, `weekly.yml`, runs on Sunday
night: the committee rosters, the members who have left and the study
committees, each fetch whole or not at all. It publishes nothing; Monday's
night builds what it took. Since 16 November 2026 it also builds the site
again from the folder as the last night left it, set aside before its own
fetches, with no build cache and that night's day stated, and compares every
file with that night's build, whose sha256 list the night keeps as a state
file (`archive/night-site.json.gz`, `nightly.NIGHT_SITE`; never a dry run's or
a New term run's), less the files that carry a time (`api/index.json` and
`data/schema.json` too) and the changes files (`api/changes/` too): a
difference is a warning in the week's verdict, naming the first files, and
holds no night. Since 19 November 2026 it also measures the private bucket,
read only, by top-level prefix (`cloud.py bucket-size`): files, bytes, the
oldest file and the change since last week go into the week's results, and a
prefix a lifecycle rule should empty (`nights/`, `logs/`, `replaced/`) that
holds a file older than the rule keeps is a warning.

**The current term's data, from the database** (since 16 October 2026). After
the day's files and the study committees, a night that fetches takes from the
same SQL host the current term's bills, their texts and versions and the
Senate's hearing reports (`TERM_VIEWS`, swapped in by `take_views`), and the
Senate's committee reports, the hearings' sign-ins and what the status pages
left blank (`TERM_FILES`, each fetch seeded with the installed copy so that
the archived terms it holds stay). Until then these came from the laptop alone,
as it last fetched them. Each is taken whole or not at all; one not taken is a
warning the gate never holds a night for, and the site goes out with the copy
it had. They are the night's files in the kit. Not on a New term run, whose
term turns under them; the freeze keeps the finished term's. The three views
go in together or not at all, each weighed against the installed copy's rows
of its own term, and a set of a newer term waits for the New term run. After
it, a view that comes back with no rows -- the new term's committee reports,
of which there are none until January -- is taken as the empty view it is,
where its query succeeded and the installed copy holds none of the term, and
the run's page says so (`TAKEN_EMPTY`); an empty view of the term the
installed copy holds is still refused, and holds the other two. The texts reach
the bill pages too: `bill_text_from_db.py` fills `bill_text.json` from them for
any bill the web fetch has not read (section 10).

**When the export comes back empty.** The General Court's export has come back
empty on whole nights. When it does and nothing else is wrong, the night
turns at once to the SQL host the General Court publishes credentials for:
`src/fetch/gc_db/fetch_day_db.py` asks six views and five lookups,
`src/parse/dayfiles_from_db.py` rebuilds the seven day files that change and
guards them against the installed ones, and they go in through
`snapshot_gencourt.install()`, shrink rule and all -- every one of them or
none. Since 24 December 2026 a dropped connection takes the same way: the night
asks the website nothing more, builds from the database, moves the record to
`archive/dropped.json` (`refusal.set_aside()`), and the next night asks the
website again. A second before the website has answered is a refusal.
None of it happens with a refusal on file, with a hold on the SQL host
(`archive/sql-held.json`), without installed files to take the years and the
row order from, or on a New term run. When the database cannot be used the
export is asked once more, half an hour later. The verdict says where the
installed files came from (`files_from`, `day_files`), a warning leads the
run's page, and seven such nights in a row (`DB_NIGHTS_MOST`) is an error
there, though the build still goes out.

**The term turnover.** The General Court's files describe the current term
only, so before they turn over, the finished term's inputs are frozen:
`src/lib/freeze_term.py --views` copies the database's views of the term into
`db/term/<term>/` -- the three the night takes (Legislation, LegislationText,
CandH_Reports) of one dump its manifest dates, the laptop's insurance views
of whichever dump they are, each view's dump time in the manifest -- and
`--session` the day files as installed into `frozen/<term>/`, with the
term's docket and manifest under the archived terms' names (`Docket_<term>.txt`,
`verification_manifest_<term>.csv`) and its roll calls in
`records/rollcalls/`. After the turn,
`python3 src/parse/build_data.py --frozen-terms` builds that term
from them every night, so a correction still reaches it. An ordinary night
refuses files that name a newer term than the installed ones, whatever their
size (`snapshot_gencourt.judge`). Only the *New term* run takes them: a box
on the nightly and the weekly, ticked by hand and never on a schedule, never
a dry run, and refused until the term it would leave is frozen as installed
(`freeze_term.ready`). For that run alone the smaller files are installed, the
feeds may be pruned (`build_all.py --allow-prune`) and the census lets the
feeds fall, and nothing it accepted is kept until its build is published: what
it changed waits in the bucket under `nights/<run>/kit/`
(`cloud.py kit-up --hold`), and its counts become the baseline only when the production deploy
has landed, when `cloud.py kit-release` moves the files into the kit. Until
then the next scheduled night meets the smaller files again, refuses them,
and says why. Item 3 under *What is structurally wrong* says how a frozen
term is read.

**The release gate.** Every night that builds records in its verdict whether
it may go to production without a person (`review`: `needed` and `why`), and
the run's page says in one line what the gate decided. It holds a New term
run; the first night after a release, unless the newest dry run was of that
very commit and came back CLEAN within two days (`proven_by_dry_run`; the
verdict says by which run, `release_proven`), so a release proven on `dev`
and fast-forwarded to `main` is approved once rather than twice; a night that changed far more than a
data night does -- a finished term's bill list rewritten, or more than
`REVIEW_ROWS_MOST` of the current term's rows; and a night with a kind of
warning that neither the build production serves nor a night published in the
last fourteen days carried. The day's files coming from the database, and an
error on the run's page, hold nothing: both stay on the page and in the
verdict for the morning. The workflow's `REVIEW_GATE` is `on`: a night the
gate clears deploys through `production`, with no reviewer, and a night it
holds, a night with no verdict and every New term run through
`production-review`, which keeps one. From 6 October 2026 it ran as `shadow`,
when every night waited for approval in `production` and the gate decided
nothing but its line on the page. `preflight` holds the workflow's setting and
its environment line together, so going back to `shadow` is both at once.

**What reaches the person.** With no one approving each night, Healthchecks
checks are how a problem is heard of, and none is pinged by a dry run. The
night's check is pinged at the end of every real night, as `/fail` when the
night failed -- and also when `nightly.py --close` wrote anything to
`logs/alert.txt` (`ALERT_FILE`, from `alerts_of()`): a refusal from the General
Court on file, a hold on the SQL host, a check of tonight's build that holds
the night, or a night that was not clean, one sentence each, sent as the ping's body so that
Healthchecks puts it in its email. Healthchecks writes when a check goes down
and again when it comes back, not every night between, so a refusal held for
three nights is one email and its recovery is the sign it was cleared. That
is also why a warning that stands is kept off this check (18 October 2026): a
failed check of the built site against the record, a reminder that fails
on a date until a person acts, and since 22 October a night the gate holds
for approval (with the gate's reasons, which GitHub otherwise tells only the
reviewer; `held_for_approval()`), went to a check of their own,
`HEALTHCHECKS_WARN_URL`. Since 7 November 2026 that check is told one thing,
a night the gate sends to `production-review` (`logs/alert-approval.txt`,
`APPROVAL_FILE`, from `approval_alerts()`) -- `/fail` with the file as the
body while one waits, a plain ping on the next night that does not; a night
whose job failed, or that built nothing fit for production, says the state of
the newest night that did (`newest_fit`'s `waits`) -- and the
person renames it "Night waiting for your approval". Every other warning
stays on the run's page and in the verdict (`standing_warnings`, from
`warns_of()`) for the morning triage, and emails nobody.
Before, a reminder firing on 2 December would have held the night's check
down, and no failure after it would have sent a new email. The publish check
(`HEALTHCHECKS_PUBLISH_URL`) is pinged only once production has been
deployed, so it goes quiet -- and Healthchecks writes -- when the live site
has stood still longer than its period allows: a held night nobody approved,
or deploys refused for a newer night, while every night pings on time. And a
publish job that failed pings that check's `/fail` at once, with the run's
address as the body, rather than leaving it to go quiet for two days -- except
for the one refusal that is no failure, an older night approved after a newer
one has built, which `nightly.py` says in `logs/publish-quiet.txt`
(`PUBLISH_QUIET`) and the step reads. The captions backlog is not an alert yet: it stands every night while YouTube
refuses GitHub's machines, and an alert that never clears hides every other.

**When the record stops moving** (18 October 2026). A night can build and
publish on time over a record that has stopped, and the footer's "Data
rebuilt" date stays fresh over it. So the verdict's standing warnings carry
one sentence each saying what stopped, since when and what usually starts it
again (emailed by the warnings' check until 7 November 2026, and since then
by nothing), and the verdict keeps them as `not_moving` beside a warning of a kind
the gate never holds for: the newest line of the installed `Docket.txt` older
than any night of its season on record (7 days from 10 January to 30 June, 42
from 1 July to 9 January, measured on the export's dockets of 2015 to 2026,
the turn of the term included -- the finished term's last line, of about 1
November, to Organization Day's, 42 days in 2016 -- and the pandemic's
suspension of March and April 2020 left out; `preflight` holds the figures to
the finished terms on disk); a piece of the database's views
not taken on a second night running; the laptop's share of the record --
bill text for the search, the committees' schedule and the older links to
calendars and journals (the calendars' and journals' text and what is read
off it are the night's since 16 November 2026) --
standing still while the record moved on for longer than that season's
figure; nothing arriving in the captions inbox for three days while
recordings wait; and the laptop's own record of its caption runs, which each
`--to-inbox` run adds to the bucket under `inbox/laptop/`, missing or two
evenings old. That record also puts the laptop's latest refusal by YouTube,
and its hold, in the verdict beside GitHub's machine's.

**One line per source** (16 November 2026). Every source the night takes --
the General Court's export, its database standing in for it, the database's
study committees' meetings, current term's data and statutes, its web pages'
bill requests and calendars and journals, YouTube, the captions inbox, the
laptop's share in the kit, and production, read for the gate -- has one line
in the verdict (`sources`), the night's log and the run's page: what it
brought tonight or that it was not asked, when it last brought something
new, and what stood in, where something did (`nightly.sources_record`). New
tonight is a file whose bytes differ from the copy kit-down brought; else
the day the kit's manifest gives it, since kit-up sends back only a changed
file; two sources date themselves -- the study meetings by each row's entry
time, the recordings by YouTube's `published_at` -- and the list of calendars
and journals is new on a night it gains documents, the day carried in the
verdict until the next. Those three warn only past the longest stillness the
record shows for the season (`SOURCE_STILL`: 113 and 27 days, 17 and 51, and
8 and 14 over each document's own date, session and interim, measured on
this disk as `STILL_DAYS` was), the current term's data where the docket moved on for
longer than `STILL_DAYS` and it did not move at all, and none on a night that
did not fetch; the rest are left to the warnings that already watch them.
Each is of a kind the gate never holds a night for. The lines are the
declaration's output (below): they come in its order, under its names and
with its limits, word for word as before, and each carries for a program
the declaration's pieces, owner and cadence, and tonight's `outcome`
(installed, kept, refused, held, deferred, not_asked, failed, by_hand or
read, read off the sentence each take says, since the takes do not change
before the New term run), `rows` and `rows_before` where the line counts
what it installed, and `changed`, whether it brought something new tonight.

**What the night does not ask** (16 November 2026). The weekly of that day
stopped at its preflight and took nothing, and no night said so: the lines
spoke only of what the night asks. Now every piece the declaration gives to
the weekly job, the laptop or a person -- but those whose files stay on the
laptop, which no night can see -- has a line in the verdict
(`sources_not_asked`) and the night's log (`nightly.sources_not_asked`):
how it comes, and when it last changed by the declaration's reader of it
(the kit's day, the file's own date, or its last commit where the
checkout's history is whole). Two kinds have a limit, and the run's page
gives their lines and counts the rest: the weekly's pieces, against twice
the weekly cadence since the weekly's verdict last installed each -- not
the kit's day, which records a change, and an unchanged roster taken every
Sunday keeps the day it last changed -- or, with no take on record yet, two
weeklies running that did not take it; and each file of the laptop's
share, how far its last change is behind the docket's newest line, against
`STILL_DAYS`, except on a night the share's own warning stands for them
all. Past its limit a piece warns, of a kind the gate never holds a night
for, and never on a night that did not fetch; a source kept by hand gets a
limit with its refresh date, the sources design's step 6.

**The sources, declared** (16 November 2026). Every piece of the record the
night, the weekly job, the laptop and a person take is named once, in
`src/sources/nh.json` -- one file a state, named by `state_settings.json`'s
abbreviation and read by `src/lib/sources.py` -- with its host, its files as
`cloud_kit.json` writes them, who takes it and how often, its judge rules as
values (whole or each, what it is weighed by, the fall refused, seeded,
judged by term), how long it may stand still and what the days count, and
its shape; the kit's entries that no source gives are its things made, and
the fetchers that take no piece its tools. `preflight`'s `_sources_declared`
holds it to the code both ways: every kit entry declared on the same side of
the kit; every script under `src/fetch/` taking a piece, making a thing or a
tool; every take of `nightly.py` and the night's workflow -- each
`take_views` and `take_json` read where it is called, with its shrink, its
count and whether it is seeded -- one piece of the night's or the weekly's
with those rules, and every such piece taken; the night's lines and their
limits; and the files of `corrections/` and `review/`. The rules are still
the code's: the declaration says them, and the check fails the day the two
part.

**The Host** (21 November 2026; the sources design's step 4, the owner's
answers 7 and 8). What the declaration's hosts give as data,
`src/lib/hosts.py` reads: for gc.nh.gov its names, its floor (the pace,
below), a pace table -- one row a use, with its paths, its seconds and its
jitter, the night's and the weekly's, which `snapshot_gencourt`,
`fetch_lsrs`, `fetch_calendar_archive` and `fetch_committees` take as their
defaults (the export 10 s, the requests' page 10 s and their texts 15 s, the
calendars' lists 10 s and their documents 15 s, the committee lists 5 s;
until 27 November 2026 the code's of the 21st: 4, 5, 15, 5, 15 and 2), and
one row more, the 15 s `fetch_archive_bills` pauses between its two bs2016
requests, where it had none -- and its guards. The one guard is the owner's rule that
`bill_status/legacy/bs2016/` is not asked on a session day: a weekday from
7 a.m. to 7 p.m. in the state's time zone (`state_settings.utc_offset`),
10 January to 30 June, on the laptop and on GitHub alike, unless a person
passes `--on-a-session-day` for one run. Every script that asks gc.nh.gov
calls `GC.begin()` on the line after `refusal.check()` (the run's flag, and
a note ahead; it stops nothing, so an offline mode still runs), and those that
ask bs2016 ask `GC.before()` (or `GC.closed()`, saving first) before each
request: a refusal is a clean stop, status `hosts.CLOSED` (6), said in one
sentence, never mid-request. The Host makes no request; each fetcher keeps
its own request code and parsing. The laptop's other scripts keep their
own pace, a number in each (`--delay`), and `_host_routes` lists them: on
21 November they disagreed on one path's (bs2016 at 0, 0.6, 1, 2 and 15 s;
the calendars at 0.7, 2, 3 and 20 s), and moving them onto the table is a
later step. `_host_session_days`, `_host_paces` and `_host_routes`
(pf_sources.py) hold the rule on a fake clock and a fake transport, the
table to the owner's pace, and every fetcher to the Host; preflight judges
the Host at a Saturday's hour (`GRANITE_HOST_CLOCK_UTC`), so no check
passes or fails by the day it runs.

**The pace** (27 November 2026; the owner's answer of 25 November, "Yes, at
least 10"). Every request to the General Court's web server waits at least
10 seconds after the one before it. The one exception is the weekly's two
committee lists, 5, where they waited 2 ("maybe some can be as low as 5
seconds"); a pace that was already 10 or more is as it was. The number is
the host's `floor` in the declaration (and a `floor` of its own on the
committee lists' row), and the Host holds it wherever seconds pass through
it: `wait()`, a row's pause, and `pause()`, a script's own, never answer
less, whatever they are handed; `seconds()`, the type every `--delay` is
read by, raises what a person passes under it and says so, so a lane line
written with `--delay 5` runs, and prints, 10; and a table whose row could
pause under its floor -- its gap at the low end of its jitter, which is why
a row at the floor jitters upward only -- is a declaration no fetcher
starts under. A script that keeps its own pace kept its number where it
was at 10 or more and has 10 where it had less (bill text 0.6, the
journals' lists 0.7, the status, member, session and roll-call pages 1,
each committee's own page 1.5, the House calendars' list and the archive
probe 2, the schedule 8, `netcheck` 3), sleeps only seconds the Host has
floored, the retries after a failure among them, and pauses where one
request followed another with none: the calendars after their list, one
chamber's list after the other's, a GET after a HEAD that was refused, a
form reloaded after a post that failed, a probe's requests in a row. Two
checks hold it. `_host_pace_floor` reads the table and
every script found by the address it asks, as the refusal check finds
them and `netcheck.py` with them, so a fetcher written tomorrow is held
without being listed: no sleep whose seconds are not the Host's or a
number at or over the floor, no `--delay` the Host does not read, no
script that asks and never pauses. `_host_pace_driven` runs each script's
`main()` on a fake transport and a clock that waits for nothing, down its
retries and from one item to the next, and adds up the seconds slept
between two requests. The join between two scripts in one run is held
where the night has one: each of its steps after the export -- the bill
requests' page, the listing, the documents and the requests' texts --
waits as long before its first request, since none can know what asked
before it. Nothing holds a join the code does not make itself: two
scripts a person starts one after the other, or `build_all`'s network
steps in a row. The Host answers seconds; it does not know when the
server was last asked.

**The checks of the night's own build.** `preflight.py --code` runs beside the
night (before it fetched or built, until 16 November 2026), never on a built
site, so a check that reads a built site skips there, and
the data checks never ran on GitHub's machine at all -- which is how the
report box dropped readers' reports from nearly every legislator page for
four days in October 2026 with no night to say so. After `check_site`, the
night runs `preflight.py --built`: the code checks that read a built site,
again, and every data check but the dozen that need the laptop
(`NOT_ON_THE_NIGHT` in `src/checks/suite/pf_runner.py`, each with its reason; a data check
added later runs on the night unless it is put there). Each check carries a
tier, and what a failure does follows it: on a dry run any failure makes it
not clean, so a release that breaks one is never proven; on a real night a
failed check of the site itself is a reason for the gate to wait for
approval, while a failed check against the official record -- one that reads
the journals, calendars, dockets or the database dump -- or a date reminder
is a warning of a kind that never holds, because a slip or a change in the
record must not stop the site. Each kind reaches the person on its own
Healthchecks check: a failed check of the site holds the night, and the held
night is a line in the night's alert; a failed check against the record is a
line in the warnings'. A run that left no list of what it checked holds the
night.

**Which build is live.** After every deploy, preview or production,
`src/checks/check_live.py --gate` asks the address deployed to for a handful
of files and holds each to the build: the home page and the bills page, the
stylesheet served as CSS, `meta.json` naming the build's terms, the newest
term's index, the feed. Those show a sound build is served, and yesterday's
would pass them all, so it also reads the served `/build.json`, which every
build writes with the moment it finished and the night with its commit: one
naming another build, or none, is a deploy that did not land, and the night
looks again a few times before it says so. And since 16 November 2026, once a
deploy has landed, each Function under `functions/` is asked once, by GET
alone and one a second, never a POST, a sign-up or a report
(`nightly.functions_probe`, from `upload_and_check`, which both deploy steps
run): the report box and the follow sign-up and bounce refuse a GET (405),
confirm, manage and unsubscribe answer their pages, the count answers a
number, and the two live Functions answer the day's file or their own 404. A
follow Function answers 404 without `FOLLOW_DB`, and the count reads its
database, so those show the binding too; what each environment binds is read
from `wrangler.toml`, where production and the previews bind the same three.
A path with no Function gets the site's own not-found page. A failure is a
warning on the run's page and, for the preview, in the night's standing
warnings (`preview.functions` in its verdict); it never fails the deploy.

**The morning triage.** On the maintainer's laptop,
`cloud.py pull --changes-only` brings down what the triage reads and nothing else: the
refusal record, the night's and the week's verdicts (into `archive/cloud/`,
where a verdict from before yesterday is called stale) and the change lists
`src/checks/gc_changes.py` wrote (`reports/gc-changes-<day>.md`). A full
`cloud.py pull` also brings back the night's kit files and logs, and never
`site/`. Reader reports are not pulled on GitHub's machine:
`compile_reports.py`, run on the laptop, reads them from the D1 database
`functions/api/report.js` writes them to, screens every one without a model, and writes the triage file read in the
morning, holding back the words of any report the screen stops. Every pull
ends with the laptop's own records of its backup, below.

**The laptop's backup** (16 November 2026). `cloud.py backup` sends everything
in the working folder that git does not hold to the bucket's `backup/`, with
`state/backup-manifest.json` naming each file's size, sha256 and date. Before
it, from the repository that holds `secrets.json`, it copies what it could not
otherwise reach into `archive/backup-extras/`: a `git bundle --all` (the local
commits and tags no push has sent), Claude Code's memory of the project, the
`granite-*` scheduled tasks' instructions and the "Granite Record" Task
Scheduler entries, each read for a credential's shape first
(`cloud.gather_extras`). `cloud.py restore DEST` brings the backup back into
an empty folder outside the working folder, each file checked against the
manifest as `kit-down` checks the kit, and `restore --sample N` does the same
for N files chosen across it, in a folder it then deletes, recording how it
went in `archive/cloud/restore-sample.json`; neither writes to the bucket. The
laptop's weekly job, `src/ops/backup_weekly.py` under Task Scheduler
(`src/ops/README.md` says how it is registered), runs the backup and, every
four weeks, a sample of 50; each records itself in `archive/cloud/`, and every
`pull` prints both records, a failure as FAILED and an old one as STALE, for
the morning triage. On GitHub, `state-down` looks once at the manifest's date
-- one HEAD request -- and the night's verdict warns when the backup is more
than 14 days old (`nightly.backup_warned`, of a kind the gate never holds a
night for), which catches a week the job never ran.

*Its own bucket and key* (designed, not built). `backup/` sits in the night's
bucket, and the night's key, a repository secret every workflow can reach,
can delete it. The owner approved a bucket of its own with a key only the
laptop holds. When she has made them -- a private bucket (say
`granite-record-laptop-backup`) and an R2 token with Object Read & Write on
that bucket alone -- this is what changes:

- `secrets.json` gains `R2_BACKUP_ACCESS_KEY_ID`, `R2_BACKUP_SECRET_ACCESS_KEY`
  and `R2_BACKUP_BUCKET` beside the R2 names it holds (the account is the
  same `R2_ACCOUNT_ID`), and `secrets.example.json` shows them.
- `src/lib/keys.py` gains `r2_backup()`, reading those from `secrets.json`
  only, never the environment, so that no workflow can be handed the key;
  `cloud.py` opens that bucket for `backup` and `restore` alone (beside
  `open_bucket` and `open_to_read`), with the same layout inside it --
  `backup/`, `state/backup-manifest.json`, `replaced/<day>/backup/` -- so
  `send`, `write_manifest`, `restore_into` and the checks of them stand as
  they are.
- The night can no longer see that manifest, and must not be given a key
  that can. So after each backup the laptop also puts a small receipt in the
  night's bucket with its own key there, `state/backup-receipt.json` (when,
  how many files, how many bytes), and `state-down`'s one HEAD
  (`cloud.backup_seen`) looks at that instead; the warning does not change.
- The move is 44 GB from one bucket to the other. Whether R2 copies between
  two buckets on its own side (CopyObject, with a key that reads one and
  writes the other) is not tried here; sending again from the laptop works
  either way and takes about as long as the first backup did. Once
  `restore --sample` against the new bucket has passed, a person removes
  `backup/` from the old one, and the night's key can then delete nothing of
  the laptop's.

**The captions, in the night.** Before the build, the night's livestream step
(`src/ops/livestreams.py --since-state`) lists the House and Senate channels'
new recordings with the YouTube Data API and asks YouTube for their captions
through yt-dlp, with Node as its JavaScript runtime: whatever is waiting, up
to twenty recordings, one at a time and a minute or two apart, within a time
limit of its own. A refusal stops the asking for that run and holds the
night's machine for twelve hours, doubling with each refusal in a row to a
week; it is recorded in the livestream state, never asked again in the same
run, and is not a failure -- the night publishes. Nor, since 19 November
2026, is a missing or refused YouTube key (or no yt-dlp): the step exits 3
and records why, nothing new is listed, the recordings and their rows stay as
they were, and the night publishes with a warning of what to fix
(`nightly.youtube_warned`). Inside the build,
`src/ops/livestreams.py --markers` reads the captioned recordings into
`candidate_segments.json` and `caption_spans.json`, which have been the
night's files in the kit since 10 October 2026, and keeps nothing unless the
entries it did not read are unchanged and
`src/hearings/probe_alignment.py --truth --candidate candidate_segments.json`
places as many hand-timed proceedings with a median no worse; otherwise it
puts both files back as they came down, and the night warns. Until a
recording's captions are read it is on its bill's page with a start taken
from the schedule, marked approximate, and the night's verdict says how many
wait and why -- since 26 September 2026, chiefly YouTube's bot check, which
it answers GitHub's machines with. The laptop's evening job that captioned
what the night could not (`laptop_evening.py`, since deleted) was
switched off on 8 October 2026; `src/ops/livestreams.py --catch-up` remains
for a person to ask YouTube from the laptop by hand, and sends nothing.

**The kit.** `cloud_kit.json` lists everything the build reads that git does
not hold -- the day files, the saved bill pages, the database dump, the
frozen terms, the caption results, the logo and the icons -- and `cloud.py`
moves it: `kit-down` onto an empty machine, `kit-up` with what a night
changed, `seed-kit` from the laptop. Each file has one owner, the night or
the laptop, and neither sends over the other's copy. Nothing in the bucket is
overwritten or deleted outright: the old copy goes to `replaced/<date>/`,
which the bucket keeps for 30 days. Every file is checked against its size
and sha256 on the way down, and the list's `never` entries -- secrets, and
what readers typed -- are applied to every command. The small state the night
must remember (`refused.json`, `census.json`, `first-seen.json`, the verdicts)
lives under `state/`, so a refusal the night meets outlives its machine and
stops the laptop's fetches too.

**Renewal dates** (16 November 2026). One state file is the person's, not the
night's: `state/expiries.json`, the private list of each token, certificate,
domain and card that runs out or renews on a day, which `state-down` brings to
`archive/expiries.json` with the rest and no machine writes. It is never in
the repository. Its format is `{"format": 1, "expiries": [...]}`, each entry an
object of `name` (what runs out, as the person calls it; required), `date`
(`YYYY-MM-DD`, or `null` where no day is recorded, which the night lists and
never warns of; required), `do` (what to do about it, one short sentence;
required), `renews` (true where it renews itself, as the certificate does;
default false) and `guess` (true where the date is a guess; default false);
any other key is the person's and not read. Each dated entry warns from 30
days before its day, and every night after until the file carries its next
day (`nightly.expiries_record`, `EXPIRY_DAYS`): in full, with what to do, in
the verdict's standing warnings and the night's own log, both in the private
bucket; the run's page and GitHub's log, which are public, say only how many
are due. No file is one quiet line on the page; a file or an entry that will
not read is a warning. The warnings are of a kind the gate never holds a night
for.

**The build's cache (23 October 2026).** Two steps keep what they worked out
in `.build_cache/` (`src/lib/build_cache.py`), and the kit carries it as the
night's own: the bill versions' comparisons of one printing with the next,
nearly all of which are the same night to night, and the presiding officers'
mentions, read out of every journal by both the site data and the session
pages. Each answer is kept under a sha256 of everything it was worked out
from and of the code that worked it out -- the module and every module of
this project it imports, tokenised with the comments out, as section 9 below
learned -- so a change to either is a cache that no longer answers. A cache
that is missing, unreadable or another code's is no cache, and the site
built warm, cold and without it is the same byte for byte; the weekly's cold
build (above) holds GitHub's nights to that. Since 16 November 2026 the
downloads' packed files are kept there too (`build_cache.Packed`): each
term's `bills-<term>.jsonl.gz` and `bill-texts-<term>.jsonl.gz` and the
database's xz, each under a sha256 of the bytes it packs and of the packer
(its settings, the module's code, the zlib it runs against and a fixed text
packed by it), and read back only while the file is still its own sha256 --
on the laptop's record 25 s of gzip and a minute of xz, of which a night
that moved only the sitting term repacks one term.

---

## What is sound

**The data comes from bulk files.** Docket, roll calls, sponsors, members: one
download each, covering a whole session. That is why nineteen terms of bill
histories and fourteen of votes -- roll calls begin in 1999 -- are a shelf of
bulk files rather than a hundred thousand requests, and why the core of the
site has never been what provoked the General Court's firewall. The per-bill
fetches are the exception, and they are the ones that got the address blocked:
bill text, testimony, and the dockets of 2016-2024, which were in no bulk file
and no database table until the `Past*` views described below, and had to be
asked for one bill at a time --
`docket_pages/` holds 8,607 of them, 1,072 of those 2016.

**The narrative is rule-based and inspectable.** Every sentence on the site can
be traced to a docket line and a rule in `narrative.py`. When the Clerk says a
sentence is wrong, there is a specific rule to fix, and the fix applies to every
bill that shares the shape. A model would give neither.

**Ground truth exists and is wired to a scorer.** 35 proceedings a person timed
by hand, and `python3 src/hearings/probe_alignment.py --truth --candidate` scores any method against
them in a second. Nothing about timestamps should ever again be tuned without
that number moving in the right direction. It is the single most valuable
artefact in the repository, and it lives in `review/ground_truth.csv`, which no
generator writes, after being lost twice as columns of a file that rebuilds
overwrote.

**The site is static.** Files on a CDN, nothing to go down at two in the
morning, and two things that run, neither of which a page waits on to draw
itself: the write-only Function behind the "report a problem" box,
`functions/api/report.js`, and email following, whose endpoints are under
`functions/api/follow/` and whose sender is a Worker of its own,
`workers/follow/`, both on one D1 database. That constraint
is also what forces the file cap under item 4 below, but it is the right
constraint.

**`preflight.py` builds the whole site on a fixture.** Most of its checks exist
because of a specific failure; it has caught stamp mismatches three times and a
dead-zone error once. Run it for the current count -- a number written here
would be wrong within a day, and was. The checks are modules of
`src/checks/suite/` by area, which `preflight.py` imports;
the registry, the runner and the helpers they share -- the fixture among
them -- are modules of `src/checks/suite/`, whose README says which holds
what. A run of every check of a kind also records, for each check, the files
it read and the functions it ran (`logs/check-map-<kind>.json.gz`), which
`src/checks/map_replay.py` reads against past commits; it chooses nothing yet.

**A person can overrule a generator, in files the generators cannot touch.**
The files that are a person's are in `corrections/` and `review/`, which
`preflight.py`'s `HANDMADE` reads; among them are `review/ground_truth.csv`,
`review/checked.jsonl`, `corrections/bill_notes.json`,
`corrections/officials.json` and `corrections/member_corrections.json`. The last
exists because a generated NAME can be
wrong and nothing downstream can tell -- `resolve_members.py` deduces who a
member id is by intersecting a saved roll call page with the ids that voted,
and one of its 676 deductions put the wrong person's name on 4,250 ballots.
The file it writes is regenerated on every run and is not tracked, so the
correction had nowhere to live that survived a build. Corrections carry their
evidence beside them, `build_data.py` applies them last over every generated
name source, and preflight fails if any generator opens the file for writing.

---

## Three things about the pipeline that are easy to get wrong

Each learned by getting it wrong.

**The record travels inside the bill's page, so `build_bill_pages.py` must run
after `build_site_v2.py`.** All but a few hundred of the 33,683 records are
embedded in the page rather than fetched; only those over `INLINE_CAP`
(100 KB, in `src/pages/build_bill_pages.py`) keep a file, and the step prints the split
when it runs. The split moves with the data, so read it off the run rather
than off this line. So rebuilding the
site alone leaves every bill page carrying the record as it was, and the change
you just made is in `site/bills/<year>/<id>.json` where nothing reads it. The
symptom is a page that looks stale while the JSON beside it looks right.

The steps after it read the records it handed on, not the pages. It writes
each record it puts in a page into `site-records/<term>.jsonl` too, beside
`site/` rather than in it so that it is never deployed, and the committee
pages, the feeds and the downloads read that through `site_read.handed`: the
records `site_read.records` reads from the pages, in the same order, which
preflight holds on the fixture's built site (`_bill_handoff_equals_pages`).
It is refused (`site_read.Stale`) where it is not those pages' own -- none
beside the pages, the bill index built again since, a page newer than it --
so running one of those steps over pages an older build wrote stops and says
to run `build_bill_pages.py`.

**`build_bill_pages.py` owns `sitemap.xml`, so running it alone truncates the
sitemap.** It writes the file rather than appending to it, and the legislator,
committee and town pages are added by steps that come later. Running it on its
own to pick up one change dropped every `/legislator/` page from the sitemap,
which preflight caught. **Use `build_all.py --local`** unless there is a reason
not to; the step order is the point of it.

**A relative `href` on any page built through `shell.py` resolves against the
site root, because `bills.html` carries `<base href="/">`.** That is not a
quirk to remember -- 462 links shipped broken through it, live from the 12th
of September until the 16th. preflight now resolves every internal link a
generator writes, honouring `<base>`, so a new generator cannot repeat it.

---

## One proceedings table

`proceedings.csv` is the one table of proceedings for every term -- hearings,
executive sessions, work sessions, committees of conference and floor
debates. Item 1 under *What is structurally wrong* below says why there is one
table; this section says how it is built.

**All nineteen terms have a manifest**, 1989-1990 to 2025-2026. 2017-2018
landed as hearings without video, as did every term before it, because the
House streamed nothing until May 2020. 2019-2020 straddles that date:
hearings across the whole term, with video on its rows from the 14th of May
2020 onwards.
Run `python3 src/ops/handoff.py` for the row and recording counts.

**A row is what the docket scheduled, which is not always a sitting.** The
docket enters a meeting's notice ahead of the day, and a few bills never
reached theirs: withdrawn first, never introduced by the House at all, or
taken from the committee by the chamber before the day; and one notice states
a day before its bill existed (the history's `no_sitting`).
`proceedings.notice_only` says which rows those are, from the bill's own
history in `narratives.json`, and `proceedings.sittings` parts the table by
it. Everything that says a committee sat reads through that one rule -- a
bill's stations, its committee's days, the download `data/proceedings.csv`
and the Learn pages' count of hearings -- and the table itself keeps the row,
because the notice is on the docket. `build_committees.py` prints the rows it
leaves off, and stops if a row is filed for a bill the index says was never
introduced.

### Where the proceedings come from

`docket_parser.parse_proceedings` takes a docket and returns structured
proceedings -- bill, body, kind, scheduled date, scheduled time, venue,
committee -- and it does not care which term's docket it is given.

For the older terms the docket comes from the SQL host's bulk dump: `db/`
carries the Docket view,
`docket_from_db.py` turns a slice of it into the shape `narrative.py` already
reads, and **fifteen `Docket_db_*.txt` files are on disk**, from
`Docket_db_1989-1990.txt` through `Docket_db_2015-2016.txt`, plus
`Docket_db_2015.txt`. Every one of those terms
has been through `build_manifest.py`.
For 2016-2024 the Docket view held part of 2016 and nothing after it, so
`fetch_archive_docket.py` wrote `Docket_<term>.txt` in `Docket.txt`'s own
shape from the legacy web page, one bill at a time. 2015-2016 is built from
that fetched file -- 1,787 bills, the database's 905 kept as its seed and the
rest fetched -- and not from its 905-bill database copy, which gave truncated
histories.

**The calendars stay the second source, and the only one for what a docket
does not carry.** All 1,580 House calendar PDFs for 1997-2026 are on disk
with text extracted, 100%. `python3 src/hearings/calendar_meetings.py --check` reads the
(bill, day) pairs out of them at no cost -- 61,767 across 2,107 committees on
10 September, 61,543 across 1,058 on the 17th after committee-name variants
were merged, so run it rather than quoting either. Senate calendars: 1,604
PDFs, 984 with text.

### What a term's recordings need: one number per video, from YouTube

`build_manifest.py` needs `start_eastern` -- when the stream actually began --
because the schedule offset is the scheduled time minus that. It reads it from
the video indexes, `collected/videos/videos_*.csv` and the night's
`videos_*_livestreams.csv` at the root (`proceedings.video_indexes`).
`collected/videos/channel_index_full.json` carries `id`, `published` and
`title` and nothing else, and `published` is not the start: a 09/09/2026
meeting is published the evening before.

`fetch_channel_index.py` pulls `actualStartTime` from `liveStreamingDetails`,
**fifty ids per call**. It needs a
YouTube Data API v3 key. That is the whole gate, it is against YouTube rather
than the General Court, and it takes minutes.

### One manifest per term

**`build_manifest.py` needs no `--term` flag, and no change at all.** It takes
`--docket` and `--out`, the docket carries the term, and that is the whole of
term-awareness. Proved rather than argued:

    python3 src/hearings/build_manifest.py --videos "collected/videos/videos_*.csv" \
        --docket Docket_2023-2024.txt --out verification_manifest_2023-2024.csv

    Wrote verification_manifest_2023-2024.csv: 7,019 rows
    5,604 rows have a direct watch link

**And the cross-term hazard is not real.** The worry was that a 2023 bill
could take a 2025 recording on a same-day, same-committee coincidence. It
cannot: the matcher filters proceedings to dates that have videos, and a date
carries its year, so `2023-03-07` cannot match a video from `2025-03-07`.
Measured on those 7,019 rows: **0 matched to a video outside 2023-2024, and 0
whose video date differs from the scheduled date.**

`build_manifest.py` refuses to write an archived term's docket to plain
`verification_manifest.csv`, which is the current term's, so each term keeps a
file of its own.

### Built whole, from every manifest

**`build_proceedings.py` must not get `--term` merge semantics.** It would
make a writer that runs on one term and rewrites a file holding all of them,
which is precisely the failure this project has had four times -- the
manifest lost the 35
hand-marked times exactly that way twice, `build_all.py` halved it a third
time with a narrower video set, and `segment_markers --transcript X` once
discarded 842 recordings' results. A per-term shrink guard is a guard against
a hazard that does not need to exist.

Build the table whole instead. One manifest per term on disk, and
`build_proceedings.py` reads all of them every time. No writer ever runs on a
subset, the existing shrink guard keeps working unchanged, and there is no
merge logic to get wrong.

> **One half of this was wrong, and the code now says so.** Reading every
> manifest stops a *writer* running on a subset; it does not stop a *rebuild*
> silently running with a manifest missing. Dropping one term's manifest loses
> its rows while keeping most of the table, which sails through a whole-table
> guard that only refuses a fifth. `build_proceedings.py` carries both now: the
> whole-table guard in `main()` and a per-(term, source) row count in
> `shrunk_groups()`, each released only by `--allow-shrink`, and
> `preflight._proceedings_term_shrink` holds them there. So the per-term guard
> arrived after all -- on the read, which is the safe half, not on the write.

### The naming contract

`build_manifest.py` once downloaded `Docket.txt` from gc.nh.gov when `--docket`
was omitted and the file was absent:

    if not Path(docket_path).exists():
        print("Downloading Docket.txt (this is a few MB)...")
        urllib.request.urlretrieve(DOCKET_URL, docket_path)

It was a `build_*` script making an unguarded network call to the address that
has blocked this one twice. The whole permission rule rests on the naming
contract -- `fetch_*` touches the network and is asked about first, everything
else is free to run -- and this broke it silently. It never fired here
because `Docket.txt` was on disk; it would have fired in a clean checkout,
which is the state a refactor is most likely to create.
It now prints the fetch command and exits.

The contract has exceptions. `probe_archive_shape.py`, `probe_calendars.py`,
`probe_schema.py`, `resolve_members.py`, `snapshot_gencourt.py` and
`check_civics_links.py` ask the General Court too, and sit beside its
fetchers in `src/fetch/gc_web/` (`probe_archive.py` and
`probe_legacy.py` did, and were retired on 6 October 2026), and
each calls `refusal.check()` before its first request;
`preflight._every_fetcher_checks_refusal` finds every script that
asks, whatever its name, and fails one that does not check; and
`preflight._every_fetcher_notes_refusal` fails one that checks and never
records a refusal it meets with `refusal.note()`. `netcheck.py`
asks gc.nh.gov and skips the check on purpose, because it is what a person
runs to diagnose a refusal. `probe_db.py` queries the General Court's SQL
host, the one the `fetch_*_db.py` scripts read, and sits with them in
`src/fetch/gc_db/`.

Since the move into `src/` the contract no longer rests on a name alone: a
script that asks a server sits under `src/fetch/`, in the folder of whose
server it asks, and `preflight` fails a request made from anywhere else
under `src/` (*Where the code lives*, above).

### Downstream

**Stations are already term-keyed.** `build_site_v2.py` builds
`procs[(r["term"], r["bill"])]` and `floor[(r["term"], r["bill"])]` and
reads them the same way. The "stations leak across terms" bug was fixed: with
one term in the table it was latent, and a second term would have made it
live on every page.

### Checking a change

    python3 preflight.py
    python3 src/hearings/probe_alignment.py --truth
    python3 src/hearings/probe_alignment.py --truth --no-bench
    python3 src/checks/check_site.py

Those four commands are the check on a change of this kind.

## The bench and its ledger (17 November 2026)

`review/checked.jsonl` is the record of what a person judged, append-only,
and every reader reads it through `src/lib/bench_ledger.py`: a line is the
owner's (`"by": "hand"`) or a contributor's (`"by": "link:<id>"`, merged by
her from the shared bench), her line counts over a contributor's whatever
the order, and a withdrawal (`{"kind": "withdraw", "link": <id>}`) takes a
link's lines out of every reader. The bench's report, the tag gates and
the timestamp scorer print the pools apart wherever a contributor's line
counts:

    python3 src/checks/review.py --report
    python3 src/hearings/probe_alignment.py --truth
    python3 src/hearings/probe_alignment.py --truth --hand-only

the last scoring without the contributors' marks. Two scripts write the
ledger, and preflight holds there are no more: `src/checks/review.py`, the
laptop's bench, which chooses no answer for anyone, and
`src/checks/bench_pull.py`, the merge.

The shared bench (approved 17 November 2026) puts the questions whose
evidence fits a phone in front of people the owner invites: hearing
timings, placed topics and tags, one item at a time, from
`/bench#<token>`. It is off until its own D1 database is bound as `BENCH_DB`
in `wrangler.toml` -- every route answers 404 without it -- and it is a
Function's answer, never a file in `site/`, linked from nowhere.

    bench_pack.py  --SQL-->  BENCH_DB  <--  functions/bench.js, functions/api/bench/
    (pools, ledger)          (items, links,     (workers/bench/: schema, store,
                              judgments)          view, page)
    bench_pull.py  <--wrangler--  BENCH_DB      --approve -->  review/checked.jsonl

A pack (`bench_pack.py`) is a seeded draw from `review.py`'s own pools that
leaves out every key the ledger or an earlier pack holds, with the owner's
own judgments for calibration (one item in 25 a contributor is given), and
is served after every pack loaded before it (`--queues` and `--groups-of`
choose what it draws). An
item is claimed by one statement and held ten minutes, renewed while the
page is open; an answer is kept in the ledger's words with its item marked
judged in one batch; the page is told an item's opaque reference, queue and
card, never its key. Nothing reaches the ledger but through the merge,
run by the owner on the laptop after every note has passed
`compile_reports.screen`:

    python3 src/checks/bench_pull.py
    python3 src/checks/bench_pull.py --approve <name or id>

The owner's link has a tab of its own, Your input (23 November 2026): the
list of what waits on her word, which the manager keeps in
`private/asks/asks.json` and the pack loads into two tables apart from the
judgments; her answers come back to `private/asks/answers.jsonl`, never to
the ledger:

    python3 src/checks/bench_pack.py --asks private/asks/asks.json --only-asks
    python3 src/checks/bench_pull.py --asks

Since 5 December 2026 her link opens an admin dashboard (Home, Your input,
Updates, Roadmap and Site, with Judging, Links and Activity in a menu), and
a contributor's still opens the bench alone. The pull above reads her
answers, and her messages, over the site with the manager's key
(`/api/bench/manager`, a key in a header, kept as its hash), with no
wrangler and no login, and marks each read, so her page shows when it was
read and what became of it; `--wrangler` keeps the old read as a fallback,
`--brief` is the reminder's few-line read, and `--send` writes the
dashboard's releases, roadmap and issues from files in `private/admin/`.
Its Home and Site tabs also show what the watch measured: `workers/watch/`,
a Worker with no address whose cron, every five minutes, loads the home page
and `/build.json`, every hour reads Healthchecks' checks and the nightly's
runs on GitHub, and every morning the day before's visits and page views and
the follower count, and writes them to the bench's database, where
`watchView` (`workers/bench/admin.js`) reads them. What it has not measured
yet, or does not measure, the dashboard says is not measured.
`workers/watch/README.md` has its secrets and the deploy.

Her dashboard opens only on a device she has signed in (the design's D6, 5
December 2026), and since 6 December a device signed in opens it with no link
at all. A device signs in one of three ways: by her link and a one-time link
emailed to the `ADMIN_EMAIL` secret (`workers/bench/device.js`); by one of her
passkeys, WebAuthn checked by hand with no package (`workers/bench/passkey.js`,
through `/api/bench/signin`), each one added sent to that address as a notice
before it is kept; or by an eight-digit code a device already signed in made,
good once for ten minutes. Every route her link uses asks for the device
straight after the link is found -- the token's where one is sent, else the
owner link the device's cookie is bound to (`linkOf`) -- and the sign-in route
finds no link but her one active owner link. A passkey's challenge is stamped
with an HMAC rather than kept, and spent by a row written in the batch that
signs the device in, so nothing a device not signed in sends writes a row
before a signature or a code checks.

`workers/bench/README.md` has the routes, the limits and the commands.

## Topics as tags, switched off until the registry is in force (17 November 2026)

A bill keeps its one topic and may carry several tags, each a subject the
registry names, defines and gives a rule for (`reports/topics-as-tags-design-2026-11.md`;
the engine is `src/parse/tag_rules.py`). The registry is the owner's file,
`corrections/tags.json`, and her copying an approved list there is the
switch: `tag_rules.in_force()` reads that file under the folder the build
runs in and nothing else -- never the committed fixture, never
`GRANITE_TAGS` -- and a registry `validate()` finds a problem with stops the
build. Without it `build_site_v2.site_tagging()` answers `{}` and the site
is the site built before tags, byte for byte. With it, every bill is read
by the engine as it stands (its title, its text, the topic the site's
vocabulary gave it), each answer kept in `.build_cache/bill_tags.json.gz`
by its inputs, the registry's bytes and the engine's code, since the rules
take about 13 ms a bill (seven minutes over the record cold); then

- the bill's record (`bills/<year>/<id>.json`) carries `tags`, each
  `{id, name, why}` in the registry's order, `why` the evidence that
  attached it (`"T:mental health"`), which no page prints;
- its index row carries `tags` as places in meta.json's list;
- `meta.json` gains `tags`, the tags some bill carries, each
  `{id, name, group, definition}` in the registry's own words and no
  others, and `tag_words`, what a reader may type and where it leads
  (`"tag:ID"`, or `"topic:Name"` for a topic of the site), from the
  registry's names, asks and synonyms (`tag_rules.site_meta`);
- the no-script record ends with "Related searches", each tag to the bill
  search on All Terms with it ticked.

A bill shows at most ten tags, its best-matched (`tag_rules.MAX_TAGS`, the
owner's cap of 17 November 2026). `site_tags` applies it (`best_tags`), so
the record, the index row and meta.json above all take the same tags:
a person's word on the bench first, then a phrase in the title, then the
analysis, then a provision the bill writes, a chapter with one of its words,
a chapter alone, and a duty last; between two of a kind, the one more kinds
of evidence attach, then the one the bill names more often (its words in the
title and the analysis, and the duties the text gives its office), then the
registry's order. A tag is weighed on the bill alone, and what is kept
stays in the registry's order. `tag_bill` caps nothing, so the bench and the
counts read the rules' whole answer.

What draws them is written in `app.js`, `find.js` and `app.css` between a
line holding `TAGS:BEGIN` and the next holding `TAGS:END`, each region whole
lines added beside the code it extends, and `build_pages.front_end`
publishes those regions only where the site's `meta.json` lists a tag
(`site_has_tags`, `without_tags`; `published_js` and `bill_matcher_js` cut
them by default). The source runs as it stands -- `preflight`'s node
harnesses run it -- and with no tags what the regions add does nothing.

Tags are a search tool, not a label (the owner, 17 November 2026, in place
of the design's 5.1 and 5.2): no card, list or record head shows one. A
bill's own page lists them as "Related searches", each to `/bills` on All
Terms with that tag ticked, by the registry's name with its definition on
the hover: at the page's foot, below the tabs, or at the end of the History
tab, as `TAGS_PLACE` in `app.js` says (`tagFoot`, `tagHistory`) -- the
owner's choice. The bill search has a Tags group after Topic, closed until
opened, whose box finds a tag by its name or by a word that leads to it,
which is never shown; the Topic box finds a topic the same way ("weed",
Cannabis). `?tag=` ticks a tag by its id; two are either, a tag and a topic
both.

The search reads a tag's words, built in and never displayed: where the
whole search is a tag's name or one of the words that lead to it
(`meta.json`'s `tag_words`), the tag's bills -- or the topic's, for a word
whose subject is a topic -- are listed after every bill whose title, or
whose analysis or text, has the reader's own word (`tagGroups`, `fitAlone`);
a whole search that is such a phrase ("attorney general", "gravel tax") is
read as that phrase, and one word of a longer search leads nowhere.
`preflight`'s `_search_cases_real` asks `tests/search_cases.json` of the
search as a site with tags publishes it. A card says nothing of a tag that
listed it, and the line under the box no word that led there. The offers
add "All bills tagged ...". `find.js` hands the same words to the header
search's matcher (`billmatch.js`, `setTagWords`), so its counts are
`/bills`'s. `CONCEPTS` is untouched: it maps a word to the bills' wording,
which a tag does not replace until the measure in the tags report says so.

## The bill search, and what it reads

One matcher, in `app.js` between its `BILLMATCH` marks, each region a part
of its own (`src/pages/app/NNN-billmatch-*.js`). `/bills` runs it
there; `build_pages.py` cuts the marked lines into `site/billmatch.js`, which
`find.js` loads for the header's search box and for `/search`. So the three
count the same bills, and a change to the marked lines changes all three.

It reads, for each bill, in the order it lists them:

1. **the title** and the committees' names, from `site/idx/<term>.json` --
   the word itself before a longer word it begins. Never a sponsor's name
   (17 October 2026): a name finds the legislator on `/search` and in the
   header, their bills are the Sponsor filter's, and `/bills` offers that
   filter in one line when a name typed lists nothing;
2. **the topic** the bill is filed under, for a single typed word that is the
   topic's name, and only where the topic names one subject. In a search of
   several words a topic stands for one of them only when it is that word
   and nothing else and the title has the rest;
3. **the drafters' analysis and the bill's text**, from
   `site/sidx/<term>.json`, which `build_search_index.py` writes: for each
   word, the bills it is central to and how central, 1 to 9; and, for each
   bill, which pairs of those words stand next to each other. The page
   fetches that file only when somebody searches, per term;
4. **a table of public words** (`CONCEPTS`), for what a reader types that no
   bill says -- "lgbtq", "weed", "bathroom bill" -- each standing for wording
   the bills do use. A phrase of the table is looked for in all of the
   above; a single word of it in titles and analyses, and in the body of a
   text only under an entry's `with` rule.

Twelve things in it are easy to undo by accident.

*A single word the table supplies is not read in the body of a text.* A
phrase ("risk protection order") is specific and a single word is not: read
in texts, "gun control" listed a speed enforcement fund for its radar guns
and "illegal immigrants" five bills on alien insurers. The word the reader
typed is still read there.

*A search that lists nothing is offered a word, never read as one.*
`site/sidx/words.json`, which the same build writes, is every word of five
letters or more that any bill of any term uses, with the names of members and
towns. A typed word that lists nothing and is in that file is a real word no
bill of the term is about, and nothing is offered for it; one that is not in
it is offered as the word of the bills it sounds like ("medicade", Medicaid),
as a "Did you mean" that the reader chooses. The file is fetched only when a
search has listed nothing. For one day the page read such a word again by
itself, with no such file: it showed 98 investment bills for "incest" under
"no bill says incest", which three bills do. The record's own slips are left
out of the file -- a word one bill uses that is a common word with a letter
dropped, added or swapped inside it ("goverment") -- so that a reader who
makes the same slip is offered the word; never a changed letter, which is
what "incest" and "invest" differ by. A dropped or added letter needs the
common word to be a hundred bills'; two letters swapped need ten ("flouride",
beside the 42 bills that say fluoride), because a swap is almost never
another word and a dropped letter often is (carving, caring).

A search of several words that lists nothing says which of them list bills
on their own, and, for three words or more, which searches with one word left
out do; each is a button, and none is drawn in the search's place. In the
header's panel the offered word is a button too, and its click stops at the
panel: left to reach the document it shut the panel, and on a page `app.js`
draws it listed bills over the page.

*The word typed, in another form, is still the word typed.* What the table
supplies is listed after everything that has the reader's own word, which is
right for wording that names another thing ("landlord", for "eviction") and
wrong for a term that is the word itself: its letters written out ("dwi" and
"driving while intoxicated", "dmv" and the division of motor vehicles), which
counts as the word in a title; or the word with another ending ("eviction"
and "evict"), which counts as a longer word in a title does. Only among the
terms of the entry the word is an ask of.

*In a text, a longer word is read from six letters.* A word that is the
whole search also finds a longer word it begins. In a title that holds from
any length, lower down, as the person ruled ("bail" and the bailiffs). In an
analysis or a text it holds from six letters: below that the longer word is
mostly another word (fee and feet, plan and plant, "bail" and a bill on
cloud-stored files that says "bailment"), and from six it is mostly the same
one (municipal, municipality). The card says which word it was listed for.

*A search is read to its twelfth word, and a bill is asked once.* Every word
typed is a part every bill is asked for, so a pasted paragraph is read to
`MAXWORDS` words that carry a subject and the page says so; what a part
found in a bill is kept on the part (`recall`) for the list, the filters'
counts, the order and the cards; the box draws when the typing pauses; and
what a search that lists nothing is offered is counted after the page has
said so, one search at a time. Before that, 200 pasted words stopped the
page for 17 seconds and every letter on All terms for half a second.
`preflight` counts the searches one drawing runs and how often a bill is
asked, rather than timing a machine.

*What "about" means is decided at build time.* A word a text uses once is
nearly always a passing mention, so the build keeps a word for a bill when the
analysis has it, or the text uses it twice and leans on it. The exception is
kept at weight 0 and counts only under a table entry's `with` rule (a second
thing the bill must also say): four vetoed bills say "lavatory" once, beside
"biological sex", and that is all that marks them as what the public calls the
bathroom bills.

*Two words found apart are not a bill.* In a search of several words, a
plain word found only in a bill's analysis or text counts only where it
stands beside another word of the search there -- next to it, either way
round, with only words that carry no subject between ("custody of
children"); and words joined by "and" or "or" share what stands beside them
("meals and rooms tax" is the meals tax). Before that each word could be
found in a different place, and
"medical debt" listed the consolidation of the health and education
facilities authority, "small claims" a tariff credit for small businesses and
"eminent domain" the right to hunt and fish. The index keeps each pair as
five letters of a hash, under `"b"`, because spelt out they were more than
the rest of the file; the docstring of `build_search_index.py` has the
numbers. Not asked of the table's own wording, nor where every other part of
the search is the table's and the title has it ("public records request",
for a bill titled for the right-to-know law). The same rule covers the other
guesses: a longer word in the title and a committee's name each count beside
words the title has, and never the two together.

*A repeat is not a second mention.* "The text uses it twice" is counted in
sentences that say different things: a constitutional amendment printed as
the amendment and again as the ballot question, or one sentence amended into
two sections, is one mention, and so is a word used twice in one sentence. A
section's heading counts each time, because it names the statute being
amended. `distinct()` in `build_search_index.py` is the rule.

*The same letters are one word however they are spaced.* A title is also
read with its hyphens taken out and with each two neighbouring words run
together, and two plain words typed together are also read as one: "ezpass",
"ez pass" and "e-zpass" find "E-Z Pass", and "reassessment" finds
"re-assessment".

*A bill is listed for its own words.* A table term finds a bill because the
bill's title, analysis or text has it; a card listed that way says which
("text says: lavatory"). The table never lists a bill for what it is said to
do.

*Two programs read the same words.* `stem()`, `wordKeys()`, `altRx()` and
`pairCode()` in `app.js` have twins in `build_search_index.py`, and the build
reads the tables' phrases and the words a search skips out of `app.js` with a
regular expression. `preflight` runs both over the same words, pairs and
texts and fails when they differ; without that check a word is filed under
one key, looked up under another, and nothing fails.

*A typed word is not a property of an object.* The tables a typed word is
looked up in are made with no prototype, and a list out of a fetched file is
checked to be a list. "constructor" is a word, and on a plain object it was
a function: the search stopped with a TypeError and drew nothing.

*The build stops before it writes.* `build_search_index.py` makes every
file in memory and replaces nothing in `site/sidx` unless the texts were
there: a term before the newest with text for fewer than half its bills, the
newest with none where it had some, or a vocabulary under 25,000 words stops
the run with `site/sidx` as it was. `check_site.py`, which the nightly runs,
reads `sidx/manifest.json` against `idx/` and refuses a site whose search
index is missing or has an earlier term without text.

`tests/search_cases.json` holds real searches against real bills, with
`tests/search_index.json` cut from the real index for them;
`python3 src/pages/build_search_index.py --fixture tests/search_cases.json` refreshes
both from the record. Its `across` list is searches held to bills of other
terms, which only the built site can answer. `matchScore()` is the one place
a bill's score is added up, for `/bills`, the header, `/search` and those
cases.

## The bill index, one file per term

Every bill's row -- title, sponsor, committees, topic, status, passage -- is
published one term to a file, `site/idx/<term>.json`, and `site/meta.json`
names the terms, newest first. Those are what the bills page, the header's
search, `/search` and every record page fetch. The build reads the same files
through one reader, `site_read.bill_index(site)`, which answers in three ways:
`None` where no site is built (there is no `meta.json`: GitHub's machine starts
with `site/` empty); `site_read.Broken` where the files do not hold together (a
term named with no file, an empty or unreadable one, a row in another term's
file, a term file `meta.json` does not name); and otherwise every row, newest
term first. A builder that cannot go on without every bill asks
`bill_index_or_stop`, which turns both of the first two into a stop that says
what to run: four of the old readers read a missing file as no bills and went
on. The nightly's census counts it, its fingerprint hashes the files
`meta.json` names, and `check_site` refuses a site whose index does not hold
together. `build_site_v2.py` deletes a term's file it did not write this time,
which an earlier build on the laptop's never-emptied `site/` could leave and
the reader would refuse. Once a deploy is up, `python3 src/checks/check_live.py --gate` reads the
served `meta.json` and the newest term's file: a `meta.json` naming no term or
other terms than the build's, or a term file empty, not JSON or a web page in
its place, fails it as a deploy that did not land; a file too large for it to
read fails it as not checked, with an exit of its own (`NOT_CHECKED`) that the
nightly reports as such rather than as a deploy that did not land.

`/index.json`, the same rows joined into one file, was retired on 5 October
2026. No page read it; six build steps did, and it had reached 23.7 MB --
90.5% of the 25 MiB Cloudflare Pages takes in one file -- growing about a
megabyte with every field added to a row. Each term's file is 1.0 to 1.3 MB,
so the limit no longer depends on how many terms there are. For programs,
`data/manifest.json` lists the term files with their addresses, bills and
sizes, and `data/bills.csv` is every bill in one table. `build_site_v2.py`
deletes a leftover `site/index.json`, because `site/` is never emptied and
`publish` would otherwise go on deploying a frozen copy, and `check_site`
refuses one.

The order a builder writes in is its own to state, not the order the rows
arrive in. The sitemap lists the newest term's bills first, and a committee's
file its terms newest first, sorted where they are written; within a term the
sitemap keeps the order of the term's file, which the reader keeps. Until 5
October both followed `index.json`'s order, which was `data/bills.json`'s:
2025-2026, 2023-2024, then 1989-1990 upward.

The governor's veto messages are read before the site data, which puts each
on its bill's page, so the report of the vetoed bills with no message is a
step of its own after it (`python3 src/parse/extract_vetoes.py --gaps`): at the end of the
writing run it read the previous build's index, and on GitHub's machine
nothing at all.

## Sitting days, built 19 September

A page for every day the House sat, at `/session/H/<date>`, and for every day
the Senate sat, at `/session/S/<date>`.

**The record and the colour come from different places, and that is the whole
design.** `narratives.json` already holds 79,096 floor events across all
nineteen terms, each carrying the bill, the motion, who moved it, whether it
carried, how it was voted and the journal page it is printed on.
`session_days.py` reads them and contains no parser. Only what the record
cannot hold -- who spoke, and the text of a printed debate -- is parsed out of
the journal, by `journal_days.py`. A page that loses the journal entirely is
still true, and every page before 1997 does lose it, because the journal
starts in 1997.

**Why not parse the journal for the record too.** It was measured before it was
attempted. Forty candidate patterns were put to adversarial verification
against the 1,064 journal files and **thirty-six were refuted** -- the
constructs are real, but they wrap across lines, their eras are wrong, and the
regexes over-match. One proposed day-boundary pattern matched 1,076 lines of
which 561 were day starts. The lesson that survived is that every pattern must
be matched on JOINED text, never on lines.

**The ordering is the journal page.** A floor action carries no clock, so there
is no time to sort by. The `HJ 6 P. 31` citation is the chamber's own sequence
and it orders a day exactly: 247 actions on 5 March 2026 across pages 2 to 140.

**The motion is the heading.** Of 2,934 anchored attributions, 655 -- 22% --
read in plain English as the opposite of the truth, because 320 members "spoke
in favor" of an Inexpedient to Legislate motion, which is an argument to kill
the bill. So a speaker is never listed under a bill, only under a motion, and
987 attributions that cannot be tied to one motion are named without a side.

**Which side prevailed is the clerk's MA or MF, never the larger number.** On
9 April 2026 the House recorded 186 yeas to 169 nays and the veto was
sustained, an override needing two thirds. Inferring the winner from the tally
gets every override and every constitutional amendment backwards.

**Every roll call on record is drawn, and counted once (2 October 2026).**
The pages were first made of the docket rows typed as floor motions and
nothing else, and a roll call on an amendment, a committee of conference
report, a motion worded without "MA", a veto row spelled "Overriden", or a
second question on one 1999-2006 line was on no page: 1,552 of the House's
5,577 roll calls and 1,431 of the Senate's 3,988, with the opening's count
wrong on 697 pages. `session_days._roll_calls` now takes `rollcalls.json`
as the list. Each roll call is paired with its docket tally the way
`rollcall_outcomes` pairs it for its outcome, and drawn on the floor motion
that is that vote (the ballots' count, the record's outcome), on a motion of
its own worded and dated from the row or clause that states it, under its bill
worded as the roll-call file words it where no docket row does, or among the
day's "Votes on no bill" -- rules, rulings of the chair, printing a debate --
which the page builds from the roll-call file alone. A roll call the file
dates on a day the chamber did not sit (the House's of 24 and 25 February 2021
are all dated the 26th) goes on the sitting the docket and the journal put
it on. Before 1999 the docket is the only record, and its roll calls are drawn
from its own words. The opening counts votes, not motions: one motion entered
on 35 bills' dockets is one roll call, and so is a consent calendar. What no
sitting draws is a named list with its reason (a quorum call, a date no sitting
holds), and `preflight` holds every roll call and every page's count to that.

**And held to the journal the build did not make.** A review of that change
found one vote drawn twice on ten pages, a vote on two pages, a division drawn
as a roll call and speeches moved onto motions they were not made on -- all
invisible to a check that compared the pages with the model that made them.
So the chamber's journal on disk is read for what it prints (`_journal_day`:
the House's YEAS-NAYS and divisions from 1997, the Senate's "Yeas: n - Nays: n"
from 2003, and the measures each sitting names), and it decides four things.
Where the docket and the roll-call file date a vote on different days, it is
drawn on the one whose journal prints its count (SB 319's roll calls of 15 May
2014 were on a 16 May page of a day the House did not sit; three such pages are
gone). Where the docket says division and the journal prints a division, it
stays one, whatever the roll-call file holds (HB 299, 20 February 2025). Where
a page would count more votes of one count than the journal prints, a count only
the docket states beside a roll call on record is a copy and is taken off its
motion (HB 461's "MA RC 289-48" of 22 January 2014 is HB 597's), and a copied
row on a bill the day's journal never names is not drawn (HB 1559's special
order of 12 March 2026 is HB 1708's). And business the docket marks as done in
recess carries no roll call: a recess takes none. Without the journal the
record still finds each vote's motion: an uncounted motion owns the clause of
its line that names it, a count the reader missed is read off the motion's own
line, several roll calls of one count are told apart by what their questions
name (the consent calendar, the bill, the member), a roll call filed under the
wrong bill goes to the one docket row that states it (SB 287's conference report
of 26 June 2025, filed under HB 287; since 26 October 2026 a person who has read
the Journal can put such a roll call under its bill for the bill's page and the
members' Votes tabs too, in `corrections/rollcall_corrections.json`, which
`rollcall_parser.roll_call_bill` reads), and the file's own bill is drawn even where
the docket holds no row for it (HB 476). A speech goes to a motion only by the
journal's count, never by being the one motion of a run, and never to two
motions of one count or to both sides of one; a name is said once.
`preflight` now holds every page to each roll call once, the House journal's
own count on every day it is on disk (nineteen days named, each for its reason)
and the speaker lists of every built page.

**And to what the journal prints after each speech (3 October 2026).** A
second review read 1,127 speakers on 35 House pages against their journals and
found 76 on a motion the journal contradicts: on another bill, on a censure or
a reprimand, on a rules suspension, or on an amendment's failure set down as a
speech on the report. A speech is now read where it stands -- it was found
again by its first forty characters, which is the first sentence that begins
the same way -- in a text whose running heads leave the line break they sat in,
since a bill heading that opened a page was glued to the line before and its
speeches read as the previous bill's (`journal_days.clean(lines=True)`, used
for the speeches only). A speech is closed by what the journal prints first
after it: a roll call, a division, or a question carried or lost by voice
("Floor amendment (0786h) failed."), unless a motion was moved in between,
which is then that motion's (`decided`). A motion claims a speech only where
that is its own decision: the one motion a bill had that day no longer takes a
speech the journal ties to another count, and a speech tied to a vote none of
the bill's motions is -- a reprimand, a censure, an amendment's division the
page does not draw -- is named nowhere, which is less than the journal says and
nothing it contradicts. The same review found the docket's division counts
copied and mistyped as its roll calls are. A division the docket alone states
loses its count where the House Journal prints a count within three of it after
the bill's own heading and not the count itself, or prints the count fewer
times than the docket states it, after the heading of another bill whose row
states it; a motion with no heading of its own (a reconsideration, a tabling)
is printed under whichever came before, so a division is never taken off for
that alone. One division entered on many bills counts once where the journal
prints it fewer times than it is entered. And a vote is drawn as the question
its own clause names: a veto override's result is read from its result words,
never from "override"; a count before 1999 belongs to the clause that holds it,
not the line's final disposition (HB 386's "OTP/AM ML RC(45-241); ITL REPORT
ADOPTED" of 3 January 1996); and a Senate amendment row's roll call on third
reading or re-referral, and a motion to divide, are drawn as those questions.

**And to what comes between a speech and its decision (3 October 2026).** A
third review read every name the second pass put on a motion. A speech whose
question was decided after another motion was moved fell through to the next
roll call in the bill: Rep. Rowe spoke for HB 1670's committee amendment on 15
February 2012, a Call of the House was moved, the amendment carried 177-99 on
a division, and the page named him on the floor amendment lost 96-179 next.
`journal_days` now walks forward from each speech (`walk`): a Call of the House
is read through; the previous question, or a motion to limit debate or print
remarks, is read through with the decision printed straight after it where
that is plainly its own; a motion to table, postpone, make a special order,
recommit, refer or divide is read past where the journal shows it failing,
withdrawn or ruled out of order (HR 20's report of 23 March 2000, debated, a
tabling lost, then 162-179 on the report); and anything else put first -- a
motion, an amendment offered, an appeal of the chair -- ties the speech to
nothing (`untied`), and its speaker is named as having spoken during the
bill. A bare "Adopted." straight after an amendment is offered is the
amendment's, not the report's, and a voice verdict the other way from the
motion ("The report failed." before an adopted Ought to Pass with Amendment)
is another question's. A conference report's own heading
("COMMITTEE OF CONFERENCE REPORT ON SB 449") opens its bill's stretch, and a
resolution offered from the floor ends the bill before it. A speaker's name is
one member's: "moved ..., spoke in favor" is read, and a name no longer runs
back over a committee statement's right-aligned signature. The clerk's count a
roll call is printed under can be one vote off its ballots or the docket's
count, and still ties the speeches before it (`build_session_pages.clerk_counts`).
A division whose docket count the journal prints within three under the bill's
own heading is drawn with the journal's count rather than with none; one the
journal prints nowhere, for a bill it names that day, loses its count; a
docket-only count that contradicts its own outcome (a tabling "adopted" 154 to
167) is drawn with neither; and a consent calendar's count is the one the
journal prints. A carried override is said to have overridden the veto in that
chamber, never to have made the bill law. `preflight`'s data check
`_every_speaker_where_the_journal_decides` holds every counted motion on a House
page to the journal by a walk written apart from `journal_days`', in both
directions: each name on a motion spoke on its question, and each speech the
journal decides with its count is named.

**What the Senate's pages leave out, and why.** Who spoke. Across all 491
Senate journal files "spoke in favor" occurs four times and "spoke against"
twice, and every one is ordinary English inside a speech rather than a marker
-- the Senate journal does not record who spoke on which side. The Senate's
RECORD is in `session_days`, so a Senate page carries bills, motions and
votes without a debate section.

**Numbers.** `python3 src/parse/journal_days.py --coverage` prints what the journal
parse finds, corpus-wide.

**A defect this uncovered.** The calendar was calling committee meetings the
floor. A row with no committee was labelled "House floor" or "Senate floor",
and only about half of the committee-less rows in `proceedings.csv` are floor
debate; the rest are hearings, work sessions and committees of
conference whose committee the docket did not record. Fixed in
`build_calendar.floor_name`.

**How a sitting day is reached, since 2 October.** Until then a past sitting
had a link only from the sitting next to it: 62 of 1,563 had one from
anything else. Three things lead to one now, and each asks the same question
first, which is whether the page was built.

- *The date of a vote.* A roll call on a bill and a row of a member's votes
  name the day and the chamber, and `app.js` draws the date as a link
  (`sittingLink`). It asks `site/session/days.json`, the list of the pages
  `build_session_pages.py` wrote, written by that step a chamber at a time
  with the other chamber's list kept. A date not on the list stays text.
  The same file's `rc` names, for each chamber, the roll calls a page draws
  under their own id, `#rc-<key>`, and the day of that page, read off the
  pages as they were written (`rollcall_ids`). A page gives that id only to a
  roll call it draws on no bill, and may draw one the roll-call file files
  under no bill on a bill's card instead, so a member's Votes tab links
  `#rc-<key>` only where `rc` names it (since 25 October 2026); a vote filed
  under a rule's code ("HRULE64") gets no `#HRULE64`, which no card is.
  Its `at` and `none` (since 14 November 2026, `rollcall_days`) name each
  roll call a page counts on another day than the roll-call file dates it,
  with that day -- the House's 13 of 11 June 2020 are dated the 12th -- and
  each the file holds that no page counts as a roll call. `build_votes.py`
  carries them into the votes rows (`s`), so a day's "Search this day's roll
  calls", `/votes?day=<date>&body=<H|S>`, lists the roll calls its page
  counts, and the votes page links each such row's date to that day.
- *The directory.* `/directory/sessions-house` and `/directory/sessions-senate`
  list every day by year (`build_indexes.sessions_pages`).
- *The line up.* Each sitting leads to its chamber's list, and to its week on
  the Calendar where the calendar has that week; its pager names that week
  between Previous Session Day and Next Session Day, as the Calendar does
  ("The Week of February 16–20, 2026").

The home page, the lists and that line are written **before** the pages and
the weeks they link, so on a machine that starts empty none of them can read
the disk. `build_session_pages.sittings()` is the one rule for which days get
a page, and `build_calendar.week_labels()` is the calendar's own reading of
which weeks do and what each is called (Monday to Friday, or to a Saturday or
Sunday that holds a meeting); the earlier steps ask those.

## Keeping the keyboard's place

A navigation and accessibility audit on 2 October measured the built site in
a browser with real key presses. What it changed in how the code works:

**A redraw gives focus back.** `app.js` draws by replacing markup, and the
control that had focus is replaced with it. `render()`, `renderPage()` and
`renderFacets()` -- and the votes page's `votesFacets()`, which draws its
filters with the bill search's own groups (`fgroupFrame`, `fcheck`) since
25 November 2026 -- each take the key of the focused control before they draw
(`focusKey`: its id; or its tag and data attributes, inside its card; or its
tag and classes; and its place among what that matches) and focus the control
with that key after (`refocus`), but only if the redraw took focus away. A
new control inside those three needs nothing, provided it has an id or a data
attribute that says what it is. "Show more" is deliberately given no key: its
own handlers put focus on the first card, or the first vote, it brought,
because the redraw replaces the whole list and the browser's own starting
point is then the top of it.

**The address, and what going back means.** `app.js` writes the address in
four places (`tabAddress`, `focusBill`, `unfocus`, `addressSearch`) and each
calls `addressed()`, which keeps two things true: the skip link names the
document as it is addressed now, and `STOOD` holds the address without its
fragment. `popstate` needs the second. A link to a place on the page, which
the skip link is, fires `popstate` with no state, and so does going back from
a bill to the list; where only the fragment moved, or the address is still a
bill's own (`BILL_PATH`), nothing is redrawn. A bill's own page never leaves
for `/bills` because of one. "Back to bill search" goes back in history only
where this entry is the one `focusBill` pushed over the list (its state says
so) or, on a bill's own page, where the referrer is this site's `/bills`;
where the address itself opened the bill in the search (`/bills#2025/HB2`) it
draws the list in place. A search run from a bill's own page goes to
`/bills?q=`, with `term=` where the picker beside the box names a term that
is not the newest.

**The header's menu and search** (`find.js`) put focus inside when they open
and close when focus goes somewhere else in the page; focus that goes nowhere
(the window losing it) closes nothing. The search panel has one
`role="status"` line, written by `findSay` from the markup `findDraw` has just
drawn. A search that asks how -- a question, or a guide's own task words
(`guides.ASKED`, the sixth field of a guide's row in `find.json`) -- lists
its guides above the bills (`findAsks`); one that names a subject keeps the
bills first. Return in its box, and in the home page's, opens the row
`findClear` finds certain -- this term's bill for its number, a request or a
statute by its number, the only answer, a person, a town or a page by its
whole name, the one guide a how-to search finds, the one member of a seat --
which the panel marks (`data-go`) and the status line names, and `/search`
for anything else; the arrows move the focus through the rows (`findArrow`).

**A ring is drawn inside a control that fills a clipping box** (a card's
header, Play, a filter group's head), and **a text box's edge is `--edge`**.
`preflight` holds both, and holds `--ink-2` on the Calendar's week band to
4.5:1, computed from the tokens.

**Every chip is one chip** (9 October 2026): a bill's status, a meeting's
kind, a vote's result, a party's letter, the sign-ins, the finder's kind and
a version of the text are `chip()` in `components.py` and `components.js`,
drawn once in `app.css` in the person chip's frame -- 3px
corners, a 1px `--edge`, a 3px bar in the chip's own ink -- at 14px, or 16px
in a head, with a family's class to colour it. Its words are in Title Case,
a record's capitals through `title_words`, which keeps the record's own
abbreviations (`chips.json`'s `capitals`: HB 143, not Hb 143). `preflight` fails a chip written
by hand and a rule that gives one a corner, an edge, a case or a size of its
own. `chips.json`'s `by_status` colours a status whose kind would colour it
wrongly: a CACR the voters did not ratify keeps the kind its passage is read
by and is drawn as Died is.

**On a phone a control is 44px**, in one block placed after the rules it has
to outrank; a person's chip is its link to the edges. The line above a Learn
article's heading and a sitting's is the exception: there is no 44px between
the row of "Cite this page" and the heading, so the link stays the size of
its words and what can be pressed is laid over it (`::after`), 35px. **On
paper the page is the light theme**: one `@media print` block writes the
light palette again under the dark palette's two selectors, and `preflight`
fails if the two stop matching. What that block leaves off is a control and
never the record: a recording's box prints, with Play set as the line of text
that carries its time. And a ground that carries white marks is asked for
(`print-color-adjust:exact`): `preflight` reads every rule that sets type in
white and fails if one is neither left off the sheet nor on that list.

**A box that scrolls sideways** is marked `data-scrollstop` and `app.js`
(`scrollStops`) makes it a Tab stop only while its content is wider than it
is. **The seat map** listens for focus on the box round the chart, not on the
`<svg>`: Chrome makes an `<svg>` that listens for focus a Tab stop.

**The header's tab strip** is centred on the bar from 1100px, the width from
which it clears the wordmark; below that it sits between its neighbours. The
brand's side padding changes at the same width, and `preflight` holds the two
numbers together.

**The header's rows and the footer's map are one table** (the owner's navigation
option A, "Section rows", 20 November 2026). `chrome.ROWS` lists each section's own
pages, and two things draw it: `chrome.row` the second row under the six tabs, on
any page that belongs to a section (its own `<nav>`, named for the section, the page
a reader is on `aria-current="page"`), which on a phone is a strip under the bar that
scrolls sideways; and `chrome.site_map` the footer's map on every page, which folds
by section on a phone (`find.js`, `smapMount`). The row draws every item; the
footer's map leaves out the ones the table marks for it, `chrome.FOOTER_LEAVES_OUT`
-- All members (Former members until 26 December 2026), which the owner took out of the footer on 25 November 2026
because Officials' column ran so much longer than the others -- and that is all the
two may differ in (`_footer_map_one_table`). The phone's menu is the six sections
alone and the site's settings (the owner, 4 December 2026: the menu had held every
section with all its pages since 20 November, "it makes it very cluttered"), so a
section's pages are reached on a phone from its strip and the footer's map, and
All members from the Officials strip and page. `chrome.locate` says
which section and item a page's address is in, and `shell.page` draws the whole
header again for each record page from it. An item whose page a build may not write
-- the bill requests, the members-elect, the elections, the
calendars and journals, and Live now while `build_live.LINKED` is off -- is drawn
only while it is written (`chrome.row_facts`, `COMES_AND_GOES`), so no page of a run
links a page the run did not write. The bill requests are left out too on the days
the bill search opens on them (`chrome.requests_first`, app.js's `requestsFirst` for
the build's day), when a request's page is Search bills'. On a page in another
language the map marks a link to an English-only page "(en inglés)"; the row does
not. The in-page
tabs of Laws, Officials and Resources are the row: their strips stay in the page,
hidden, because their script opens a panel from an address, and `find.js`'s
`rowMount` keeps the row's mark on the panel that is open. A new page joins a
section by a line in `ROWS` and its words in `row_words` (and `lang/es.json`).

**Choosing a town leads to the town's own page** (the owner, 25 November 2026).
The header's town button, in Settings, and the Officials overview's "Find your
town" box are `find.js`'s (`ytMount`, `ytFindMount`). A town chosen in either is
remembered in the browser (`gr-town`: its slug and nothing else) and its page
opened, at the address `places.json` gives it (`ytGo`). With a town remembered
the button leads straight to that page, and "Change your town", under it, opens
the picker, which keeps the town or forgets it. The picker is the header's panel:
the box, its list, the address lookup. From 21 November until that word it also
listed a remembered town's officials over the page ("My Town"); those are on the
town's page. The picker opens from where the reader pressed: the header's rows,
and a guide's own box. From the overview's box nothing opens over the page (27
November 2026): its Change turns the box back into its field, focused, and the
field left empty is the town's name again; a name that fits more than one place
("Concord") stays in the field with those places in its list, under one line
that asks the reader to choose one; and an address that asks for a town is the
field's too (`?town=` fills it, `#my-town` puts the cursor in it where no town is
remembered). A town chosen from a guide's or a Learn page's own box fills that
box and leaves the reader on the page. A town's page is in English only, so both
languages lead to the same address. `_town_leads_to_its_page` and
`_town_finder_words` hold it.

## What is structurally wrong

Ranked by what it has actually cost, not by how it looks on paper.

### 1. Floor and committee data live in two different worlds

> **Fixed 5 September — this is the failure the fix was built for, and it is
> kept because it is the best argument in this document for one table.**
> `proceedings.csv` is that table: `build_proceedings.py` produces it from
> every `verification_manifest*.csv` and the floor index, `proceedings.py`
> reads it, and floor debates sit in it as `kind = floor debate`. Nothing may
> add a sixth reader of the old two files. Read below in the past tense.

`verification_manifest.csv` holds committee proceedings, one row each.
`floor_index.json` holds floor debates, keyed by bill with the recording inside.
Different producers (`build_manifest.py`, `build_floor_index.py`), different
shapes, different keys, and every tool that reads one has to be taught the
other separately.

**Five times in one day** a tool silently excluded the floor: `--suggest` could
not list floor recordings, `--transcript` could not read them, `fetch_captions`
refused them, `segment_markers` skipped them after the clerk's script had been
added specifically for them, and `build_site_v2` ignored their markers after
the markers had been wired in for committees. Each presented as a different
bug. Each was the same bug.

**Fix: one proceedings table.** One row per (bill, date, kind, recording),
whether it is a hearing, an executive session or a floor debate, produced by
one step, read by everything. Floor debates get `kind = floor debate` and the
roll-call clock fields where they exist. The split was an accident of build
order, not a design.

### 2. Tools that write complete files, run on subsets

> **The rule is in force.** `build_proceedings.py` reads every
> `verification_manifest*.csv` on every run, so no writer here sees a subset;
> it refuses a table a fifth smaller than the last (in `main()`) and separately
> refuses a rebuild that loses a fifth of any (term, source) holding at least
> 100 rows (`shrunk_groups()`), both released only by `--allow-shrink`. The
> hand-made files live in `corrections/` and `review/`, where no generator
> writes, and `preflight` fails if a `build_*` or `fetch_*` script opens one
> for writing or writes into either folder.
> Kept because the rule is only as good as the next writer somebody adds.

`build_manifest.py` overwrote the manifest twice, taking the hand-marked times
with it. `python3 src/hearings/segment_markers.py --transcript X` wrote a candidate file containing
only X and discarded 842 recordings' results. `build_all.py` re-ran the manifest
build with a narrower video set and halved it. In every case the tool did
exactly what it was asked and nothing warned.

The pattern: a script whose output is "the file", invoked in a way that covers
part of the input. The fix applied each time was to merge rather than replace,
and to carry forward what was already there. That should be the default for
every writer of a derived file, not a patch applied after each loss.

**Fix: writers merge; a full rebuild is an explicit flag.** And anything a
person produced by hand -- the 35 marks -- lives in its own file that no
generator ever writes.

### 3. Bill numbers repeat every two years, and nothing knows it

**Converted one file at a time.** What is worth keeping is why each mattered
and what the conversions turned up.

`rollcalls.json` is `{term: {bill: [votes]}}` and two `preflight` checks hold
it there: one builds the fixture with the same bill number in two terms and
fails if their votes merge, the other fails the build outright if it is handed
the old flat shape rather than reading it and finding nothing. The member-vote
key gained its year at the same time, because vote sequence numbers restart
each session and "H-112" named two different roll calls the moment 2025 arrived
beside 2026 -- 2025's HB324 and 2026's CACR10.

`narratives.json` mattered most for reach: status, stages, events, the dating
of every committee report, the floor index and the amendment numbers all read
through it. It refuses the flat shape rather than producing 2,234 bills with no
history in them.

`build_feeds.py` was the largest single place a bill number still stood in for
a bill: 2,233 of the site's 8,045 files. A bill with no filing year collapsed
`feed/bill/<year>/<id>.xml` to `feed/bill/<id>.xml`, which the next term's bill
of the same number would land on top of. It now gets no feed and is named in
the output.

`committee_reports.json` and `senate_reports.json` show what the constraint
really is. Neither could change shape without being rebuilt in the same commit,
and both could be: the Senate's come from the database, and
`fetch_committee_reports` gained `--offline`, which re-reads the 82 calendars
already on disk and makes no request. Output-neutral across all 2,234 bills.

`data/bills.json` sits at the very top of the pipeline -- the loop in
`build_bills` runs over it, so a bare bill number there put two terms' bills
under one key -- and converting it turned up the bug the whole exercise exists
to prevent: `yearOf(id)` in `bills.html` searched the entire index for the
first row with that number, so opening the 2023 HB1 fetched the 2026 one's
record and showed it under the 2023 heading.

`bill_text.json` and `bill_status.json` closed the gate. Both were held back
because their writers need the network and reshaping one without regenerating
it leaves the site unbuildable. That turned out to be the wrong way round: the
writers could be taught the term first and the files migrated in place, with
the readers tolerating either shape, so no fetch was needed at all. The whole
site rebuilt byte-identical.

The general shape is now in `proceedings.py`, so the next file to convert is
half a dozen lines rather than a judgement call each time:

- `per_term(data, term, current)` reads one term and tolerates the flat shape,
  handing an archived term **nothing** out of a file that has not been
  converted -- the wrong term's sponsors being worse than none.
- `in_term(data, current_term)` is its counterpart for a writer, so a run over
  one term keeps every other. This is the failure that cost the manifest its
  hand-marked times twice, and `--reparse` is where it hides: rebuilding from
  a cache that holds one term's pages must not delete the terms it cannot
  rebuild.

`preflight` holds both directions: an archived bill must read its own term's
status and text, and must not read the current term's. A lookup that ignores
the term passes the first half by accident, which is why the check asserts the
second.

`data/sponsors.json` is what makes a search for a prime sponsor work before
2025: 1,865 of the 1,996 bills of 2023-2024 carry one. An archived term's
sponsors come from that term's slice of `bill_status.json`, which is why this
had to wait for that file.

The first attempt at the split was the bug the keying exists to prevent, which
is worth keeping written down. It built a bill -> term map from
`data/bills.json` and divided the flat dict with it -- but a bill number is in
more than one term, so every repeated number took whichever term the loop
reached last. 1,849 of 2,220 bills' sponsors landed under 2023-2024, read out
of the 2025-2026 files, and **the site still built byte-identical**, because
`build_site_v2` then found nothing for the current term and drew no sponsors
rather than wrong ones. Silence again. `preflight` now asserts that the term
whose own files were read has sponsors on more than 75% of its bills.

**`testimony.json` is retired** (5 October 2026), with `fetch_testimony`'s
step: all 565 of its bills were in `testimony_db.json`, so no page ever showed
one of its counts, and `testimony_from_db.py` rebuilds the database's 2,019
bills of 2025-2026 from the dump, every count and hearing equal -- and after
the turn from the term's freeze. Read by number for the current term, it would
have given 2027's bills 2025-2026's sign-ins.

**When a term ends.** The General Court's files are the current term's, so at
the turn they stop holding the last one. `freeze_term.py` keeps its inputs --
the day files as installed in `frozen/<term>/`, the database's views in
`db/term/<term>/`, `Docket_<term>.txt` and `verification_manifest_<term>.csv`,
the roll calls in `records/rollcalls/` -- and `python3 src/parse/build_data.py --frozen-terms` builds the
term from them every night once the session's files are the next term's,
whole, marked archived. Rows of a finished term that turn up in new files are
counted and left out, never merged, in every reader that would otherwise
replace or skip a whole term; `snapshot_gencourt` refuses files that name a
newer term whatever their size, and only the New term run takes them, once the
term it leaves is frozen as installed. `proceedings.session_term()` is the one
answer to which term the session's files describe, read from the same six
files the guard reads. `tests/rehearse_turn.py` runs the turn's nights on a
copy.

**Organization Day can come first.** The General Court's roster may show the
next House nights before its files show the next term, and `LsrsOnly.txt` lists
sitting members only. So a roster that is not the term's own goes in only once
the term's roster is frozen (`snapshot_gencourt.roster_moved`, and the
database night's `roster_frozen`), and from then until the switch the term's
members and sponsor files are the freeze's (`freeze_term.own_roster_terms`):
`build_data` reads its sponsors from the frozen `LsrsOnly.txt` and
`LsrSponsors.txt` and names them from the frozen roster, a continuing member's
ballots keep the party and seat of that roster -- and a ballot of any older
term the party and seat of the nearest frozen roster after it, so the turn
moves no finished term's ballots (`build_data.ballot_member`) --
`narrative.py` tells its
histories with it (`build_all.session_roster`) -- which names it spells a
motion's mover by, and not who a mover can be, which is the record's (below)
-- and `build_site_v2` labels the
term's sponsors from it -- a member now in the Senate under a new id reads as
the Representative they were -- for a finished term as for the session's.
`freeze_term --session` refuses a roster whose members sponsored and voted
nothing in the term, and keeps the freeze's roster over one that has turned.
And the new term's first bills, numbered in December before `LsrsOnly.txt` and
`LsrSponsors.txt` carry their year, take their request's prime sponsor and
co-sponsors from `lsrs.json` where no sponsor file or status page names any
(`build_data.sponsors_from_requests`, 17 November 2026): each the one member of
the term's roster of that name, else the name as the list prints it.
The rows of a finished term a night's files still carry go on the run's page
(`data/left_out.json`). The New term run lets only the feeds fall, and asks for
a freeze only while the installed files are in the last session of their term,
so a term's second January passes as a new session year.

**The seats change hands on the site the day after Organization Day, by date**
(25 November 2026; the owner: "wait until December 3rd to switch to the new
titles since the swearing in ceremony happens on the morning of December
2nd"). From `proceedings.switch_day` -- 3 December 2026, worked out from
`organization_day` -- until the roster turns, `build_site_v2` asks
`build_members_elect.seat_switch` what the newest election did to each sitting
member, by the members-elect step's own matching and the requests' own rule
(`seat_changes`: not among any race's winners, their own race decided; or among
another race's winners), and `members.seat_switched` draws each so as the
roster's turn will: a member not returning gets their former member's file
(`former_roster`, `date_former_seats`, `last_term_labels`), so their page reads
"Former Representative ...", their search row "Former Rep. ...", and they are in
Former members; one elected to another district or to the Senate is drawn at
the seat they won; and a former member elected again (`seat_changes`'
"returning", the 28 of 3 November 2026) is a member from that day, their record
at the seat they won under the party the ballot printed, "Representative ..." on
their page with the day they took office, a member's row in the search and in
the requests (the record's name, not the ballot's), off Former members, their
earlier service kept, and no email, committee, floor seat or feed until the
General Court publishes them. Their rows go to `site/seat_switch.json`, which
`build_legislator_pages`, `build_indexes` and the requests (`build_lsrs`,
`build_request_pages`) read through `members.read_switch`; `legislators.json`
and `former.json` stay the roster's and the record's, so the census counts the
old roster until it turns, the committee pages and the House seat chart stay on
it under their notes (the owner, 2 December 2026), and bills, roll calls and
committee rosters name each member as they sat. **Every other list of who holds
a seat names the members sitting now** (the owner, 5 December 2026: "Switch
them now"), through one reader, `who_sat.sitting_now`: the roster as the switch
leaves it -- a member not returning out, one moved at the seat they won, a
former member elected again in -- and each new member from their provisional
page (`site/elect_pages.json`, `who_sat.page_row`: the name as printed, the
party the ballot printed, no id, email or committee). Each town's page and
`places.json` (`build_town_pages`), the district map (`build_district_map`),
the directory (`build_indexes`), the Officials page's Legislators tab, its
overview's counts and each county's convention (`build_pages`, which counts them
again by `build_site_v2.build_composition`'s own rule, `composition_now`),
`legislators.csv` (its members with an id) and `people.json`'s `sitting`
(`build_exports`, by their ids, `who_sat.sitting_ids`), and the Learn pages'
counts of the members seated, vacant and with an email
(`build_civics.members_now`). The people model reads the same
ids into each person's `sits_now`, so that `people.json` stays its view, and
reads `places.json`'s members at the seat each one's label names, in the era of
the term they sit in (`build_entities.printed_districts`): a member elected to
the other chamber keeps a page address made for their old seat. The two lists a reader's
browser draws -- the Legislators
tab's By county view and search box, and the Votes page's member picker --
read the same members from `site/sitting.json` (`who_sat.write_sitting`, with
the members not returning beside them as `left`), which `build_pages` writes
only in those weeks and each page names in its `data-members`; outside them
the file is removed, no page names it, and every list is the roster's rows,
as before. `src/checks/check_site.py` refuses a site whose `sitting.json` is
missing or not whole while `site/seat_switch.json` switches the seats, or is
still there when it does not (`sitting_file`). A page keeps its address until
the turn, when `members.turned_addresses` moves it with a 301 -- a former member
elected again's too, from the address of their former member's page
(`former_rows_had`), since no frozen roster holds them. None is written
before the day, or once the roster has turned, which says the same itself. The
Speaker of 2025-2026, Sherman Packard, is among those not returning: from 3
December his page is a former member's and names no office, so none names the
Speaker until the roster seats the next one in the chair, and the night's
`_speaker_page_built` allows exactly that while `site/seat_switch.json` says so.

**A name on a session day goes only to a member the record has in that chamber
in that day's term** (`who_sat.Members.sat`, 27 November 2026; until
then a sitting member counted in every term, and the House's 6 February 2013
named a member first seated in 2025). **A bill's history spells a motion's mover
out by the same rule**, asked of the same lookup (`narrative.expand_mover`,
`who_sat.Members.mover`, 29 November 2026; until then every archived term was
told with today's roster, and 2013-2020's Rep. Butler read "Rep. Billie Butler",
whose record begins in 2025): the one member of the surname, and of the initial where
the clerk typed one, that the record has in that chamber in the bill's term,
spelled out from the roster the run is given, or by the name their own page prints
where they have since left, and the docket's words where it has nobody or more than
one. The histories are told before the site data step, which
reads them, so `build_who_sat.py` works that step's members' rows and ballots out
first, by its own functions over the same inputs, and writes what the lookup reads
of them a file a term (`data/who_sat/<term>.json`, `who_sat.load`): the members
who sat in the term and its ballots, so a finished term's file stays as it is. A
run without it spells out nobody and says so. A mover is not spelled out where it
would cost the bill page's link, which is by the term's ballots
(`sponsors.mover_member`): where they hold another given name than the member's
row, a surname the clerk typed alone stands ("Rep. Long" of 2019, whose ballots
are Patrick Long's and whose row is Sen. Pat Long's), and a member who has left is
spelled out only where their page prints one given name and the surname
(`Members.page_name`: not "John Barnes Jr."). The record is a ballot of the
term cast in that chamber (the floor record's), `careers.json`'s terms or a former
member's own, and a sitting member's terms before 1999 (`past_terms`); the
roster speaks for its own term alone, which is how a member seated with no
ballot yet is named. The session pages read `site/seat_switch.json` too,
through the same reader: in those weeks the roster's term is the one the
election ended, and a day of the term it elected -- Organization Day's -- names
its winners, not a member who left, one elected to the other chamber there and
at the seat won, a former member elected again where they won. Two members of
one surname link neither unless the name in full is one's own, on their row or
their ballots of the term. Before 1999, where most members have no page, a
surname goes to the one page of it only where the first name printed can be
that member's and the Manual's seat list of the term
(`generated/manual_seats.json`) holds nobody else it could mean; a former
member is matched on no day of those years.

**Fix, for what is left: `(term, bill)` everywhere.**
`probe_archive.py` and `setup_archive.py`, both since deleted, sketched this;
the per-term files took a different road, `{term: {bill: ...}}` inside each
file. The year-keyed journal and calendar citations were part of the same
job.

### 4. The deployment has a file cap

> **Resolved.** The plan is Pro, so the cap is 100,000. And an archived
> bill is one file rather than two: its record travels inside its own page,
> except for those over 100 KB which keep a file the page points at. A
> current-term bill costs more: its text versions sit under `versions/`, and
> one still moving has a feed. `STATE.md`, which `python3 src/ops/handoff.py` writes,
> has the current count, and the nightly's gate line prints it on every run.

**The site is on Cloudflare's Pro plan**, which raises the limit from
20,000 files to 100,000. Two things to know, and the second is the trap: it
needs the environment variable `PAGES_WRANGLER_MAJOR_VERSION=4` set in the
Pages project, and it is the Pro *zone* plan, not Workers Paid -- several
people have reported the 20,000 limit still enforced after upgrading the
latter.

`check_site.py` warns once the site passes 90,000 files, and the nightly will
not deploy past 95,000. Run `python3 src/checks/check_site.py` for the count rather than
quoting one.

### 5. Long functions where declaration order is load-bearing

**One of the three is gone rather than split.** `build_bill_pages.py` was 909
lines rendering every bill a second time in Python, beside `app.js` rendering
the same bill from the same JSON in the browser. It renders no bill
now: a bill's page is `bills.html` with one bill open, and what
those lines do is the shell, the no-JavaScript fallback, `sitemap.xml`, and the
decision whether a record travels inside its page or keeps a file. That is why
a bill reached from a legislator page used to look unlike the one you had been
reading, and why a fix to one view never reached the other.

The audit before deleting it is the part worth keeping. `app.js` read neither
`d.notes` nor `d.facts`, so the swap would have silently removed the
explanatory notes from **2,065 of 4,230 bills** and the "On the record" status
table from **all 4,230**. Both are in `renderSummary` now. A refactor that
deletes a renderer has to be preceded by an inventory of what only that
renderer drew, and reading the two files side by side is not enough -- the
notes were invisible because nothing in `app.js` mentions the word.

> **Both halves of this are done.** `renderDetail` is in `app.js` now and
> calls one function per tab -- `renderSummary`, `renderVotes` and
> `renderHearings` among them; the Bill Text tab reaches `renderBillText`
> through `billTextSection` -- and `station_for_proceeding` and
> `station_for_floor` are top-level functions in `build_site_v2.py`. Kept as
> written because the failure it describes is the one the splits were done to
> stop.

`renderDetail` in `bills.html` was 472 lines and one function, with 26 `const`
declarations. Three times in a day a template literal read one of them before
its line ran, and the page died with the data already in hand. A lint that skips
template literals cannot see it; the runtime check only caught it once
extended to the focused view, which is the branch where two of the three lived.

`build_site_v2.py` was 1,672 lines and its `main()` built every station,
document, sponsor and amendment for every bill in one pass. The floor-marker
bug in item 1 happened because the committee-station code and the floor-station
code were 90 lines apart in the same function and only one of them was changed.

**Fix: one function per tab.** `renderVotes(d)`, `renderHearings(d)`,
`renderBillText(d)`. Each small enough that order is obvious, each testable
alone. The same for `build_site_v2`: `station_for_proceeding()`,
`station_for_floor()`, called from a loop.

### 6. Every text-matcher reports the window's start as the match's time

Five times: titles 45 seconds early; an opening logged at the previous bill's
closing; phrases collected from twenty seconds before the words they described;
a 40-word chunk spanning a ten-minute silence. Each was a separate function
that built its own window and returned its own start.

**Fix: one primitive.** `find_in_transcript(words, pattern) -> [(time, match)]`
that joins the words once, searches once, and maps character offsets back to
word times. `segment_markers.find_markers` does this correctly now; nothing
else uses it.

### 7. Silence is indistinguishable from failure

A fixed progress interval of 200 on a 20-row run; a print with no newline;
output captured until a step finished; Whisper killed at 15 minutes and looking
like a hang; a build that finished normally while publishing a site with no
committee hearings. Five separate instances, each fixed separately.

**Fix: one progress helper** (`Ticker` in `fetch_bill_text.py` is the good
version), and a rule that a build step which produces a smaller output than
last time stops rather than continues. `nightly.py` has the sanity gate;
`build_site_v2` did not have it for the manifest.

### 8. The parsers have no tests

> **Done.** `tests/test_markers.py` holds the phrasings that were read out of
> real recordings -- `MUST_MATCH` and `MUST_NOT_MATCH`, which
> `python3 tests/test_markers.py` counts when it runs -- and `preflight`
> runs it. Kept because the reason it was needed is the reason it must be
> maintained.

Every fix was verified by a fixture written in a heredoc and thrown away.
`OPEN_RE` has been through nine revisions and the phrasings it must match are
scattered across those heredocs. When someone
changes it in six months, the only way to know what broke is to re-run the
whole marker pass and score it.

**Fix: a `tests/` directory** with the real phrasings as cases, grouped by
where each was found: the seven read by hand, the seven from `--gaps`, the
thirteen from `--phrases`, the five floor forms, the five things that must not
match. Twenty lines each. That is the 32 and 5 the file was first committed
with. `preflight` runs them.

### 9. The cache keys on patterns, not on logic

> **Done.** `segment_markers.pattern_signature()` hashes the whole tokenised
> module, comments stripped, and its docstring quotes this section back.

`segment_markers` cached per recording, keyed on a hash of the regexes. Change
a regex and everything re-runs; change the dedupe rule, the window size or the
bill-matching threshold and nothing does. That is the second such trap in one
file. A hash of the whole module's source is crude and correct.

### 10. Per-bill fetching does not scale and has already caused harm

Bill text is 2,234 requests a term, at four seconds each. The address has been
blocked twice -- once for probing, once for two fetches at once.
Fifteen terms of text is thirty-seven hours of continuous requests for a
document that is one link away and better in its original form.

**Fix: fetch text for the current term only, and only bills whose docket has
moved since last time.** `narratives.json` knows the last action date. A
nightly becomes fifty requests, not two thousand. Old terms get a link.
That was overtaken: old terms carry their own text in `archive_text.json`,
which `archive_text.py` builds with no network from the pages saved under
`legislation/<year>/` and, for some 2018 bills, from `PastLegislationText`.

**Better fix, found 6 September: the General Court's own SQL host has all of
it.** `LegislationText` holds the full text of every version of every bill --
"Introduced", "As Amended by the House", "Version adopted by both bodies",
"CHAPTERED FINAL VERSION" -- as HTML, in one query. `Legislation` holds the 48
columns behind the bill status page, statuses with their dates included.
`sponsors` holds them on the roster's own PersonID rather than the web member
id the scrape returns. That is 2,234 requests to the server that blocked this
address twice, replaced by one SELECT to a service published for public use.

Two things done this way already: 2025's roll calls, which the General Court
publishes for the current session only and which the site therefore did not
have at all (197 bills gained a recorded vote), and the Senate's committee
reports (1,254 bills, 1,096 with the committee's reasoning, where the site had
been showing a bare docket line).

**The database carries the bill-text link too, measured 17 September.**
`text_pdf` is built from the `id` and `sy` of the legacy bill-text URL, and
those two are `Legislation.legislationID` and `sessionyear` -- columns of the
table `fetch_status_db.py` already queries, though not yet in its SELECT.
Across all 2,234 bills of the current term the scraped `text_id` equals
`legislationID` and `text_year` equals `sessionyear`, none differing and none
absent. The equality is not circular: `fetch_status_db.py` leaves all three
fields out of what it fills, and `fetch_bill_status.py` reads them out of the
page's own link.

**Before the database has it, from the bill's request (23 December 2026).**
A bill's text is public weeks before the session opens, linked from the
request list; the night keeps it in `archive/lsr_text/` and
`bill_text_from_db.fill_requests` gives it to the numbered bill that request
became, marked `"source": "request"`: under the web's record and the
database's, never over them, and never where its heading names another bill.

**The text itself, from the database (16 October 2026).**
`src/parse/bill_text_from_db.py` reads each bill's current printing out of
`LegislationText` -- the chaptered text, else the version adopted by both
bodies, else the latest amended printing, else the introduced one; never an
`OLS Release` row, which is an amendment and not a printing -- with
`bill_page.parse_text`, the parser `fetch_bill_text.py` reads the web pages
with. The parser moved out of the fetcher for this, line for line, so the two
share it without the reader importing anything that asks the network; it gives
the same record as before for all 2,234 saved pages and all 6,825 printings.
Over the 2,234 bills both hold, the chosen printing is the web page's version
for every one, and the record is the web's for 2,192; the other 42 have the
same words and lose a line break the dump turned into a space. It adds a
record only for a bill `bill_text.json` has no web record of, marked
`"source": "database"` with the printing's `printed` stamp, refreshes its own
records each run, and never touches a web record. So a bill printed since the
last web fetch -- in January, the whole new term -- has its text after the
next night, with no request to `bs2016`. A web record the database has since
printed past is left as it is: whether the newer printing should replace it is
a decision, and `--check` counts them.

`LegislationText.LegislationTextID` is a different id space -- HB1442 is
`legislationID` 1937 and has seven `LegislationTextID`s, 23441 among them --
and the legacy URL uses `legislationID`: 1937, not 23441.

---

## What the database actually covers, measured 6 September

What the database covers is not what the table names suggest. Asking
for `MIN(SessionYear)` on `docket` says 1989 and asking for `MAX` says 2026,
and both are true with an eight-year hole between them.

| table | years | rows |
|---|---|---|
| `docket` | 1989-2015 complete, **2016 partial** (190 bills against a normal ~900), **2017-2024 absent**, 2025-2026 complete | 317,811 |
| `rollcallsummary` / `rollcallhistory` | **1999-2026, no gaps** | 9,565 / 2,303,047 |
| `Legislation`, `sponsors` | **2025-2026 only** | 2,234 / 13,326 |
| `CandH_Reports` | 2025-2026 | 5,597 |
| `LegislationText` | 2025-2026, every version of every bill as HTML | — |

So:

- **Roll calls are the easy half.** 13 terms back to 1999, one query a year,
  in the download's own format. Proven: 2025 took three seconds.
- **The docket is available for 1989-2015** and is the bill's whole history.

The General Court's IT office has since added six views of past sessions,
first read here on 26 September 2026, and `fetch_past_db.py` has put them in
`db/past/`. `PastLegislation`, `PastSponsors`, `PastDocket` and
`PastLegislationText` hold rows for every session year from 1989 to 2024, so
the years the `docket` table lacks, and the titles and sponsors `Legislation`
and `sponsors` keep for the current term alone, are on this disk for past
terms too. `PastCommitteeReports` and `PastAmendments` begin in 2016.
`past_sponsors.py` matches `PastSponsors` to bills by LSR, `archive_text.py`
reads `PastLegislationText`, and
`python3 src/fetch/gc_db/fetch_past_db.py --list` says what is here.

Which source names a bill's sponsors depends on its term
(`build_site_v2.sponsors_merged`, which `build_exports.sponsors` repeats so
that the download agrees with the page). The sitting term's are the General
Court's sponsor files, which list the sponsors who have signed off, and its
bill status page for a bill those do not cover. The bills of 2023-2024 take
the list `PastSponsors` holds for them (`past_sponsors.MERGED`): its live
rows, the prime it marks first, the rest in its own sequence. Where a bill's
printed sponsor line disagrees, the record is held to the line
(`past_sponsors.listed`: the rule the owner chose on 22 December 2026 in
place of the record exactly as it stands; until then such a bill was
published as its page prints it). A sponsor
only the record lists is given only where that person cast a ballot in the
term, the test the sitting term's build makes of a member the roster does not
hold (`build_data.sponsors_from_files`); one who cast none is left out, and
the build says each such name in one line. A sponsor only the bill prints is
left off where the record marks that person withdrawn, and kept as the line
prints the name where the record has no row for it. The printed line also
gives each sponsor it names their seat (`text_sponsors.seat_into`). The
verdict on each bill is kept, and
`python3 src/parse/past_sponsors.py --check` names every bill whose page
prints other people than the record lists: 20 of that term's 1,938 saved
pages, measured on 27 November 2026, when one more, HB 110, printed the
record's people in another order. On those 20 the rule leaves out 15 names of
ten members of the 2021-2022 House under whose numbers no ballot was cast in
2023-2024, lists five of members who sat, leaves off three the record marks
withdrawn, and keeps one, on 2023 HB 10. Every term before 2023 keeps the
sponsor line printed on each bill's own text (`text_sponsors.py`) and takes
the record's list only for a bill nothing else names a sponsor for
(`past_sponsors.filled`); whether another term takes the record's list over
its print is a question of its own.

---

## What a year's page actually carries, measured 7 September

`probe_archive_shape.py` takes a couple of bills per session year, fetches each
one's status page once into `archive_samples/`, and reports what
`fetch_bill_status.parse()` -- the parser the real fetch uses -- gets out of
it. Eighty requests, and it settles what a year's page carries.

- **`Bill_status.aspx` serves a 1989 bill**, in the same shape as a 2026 one:
  title, LSR, body, both chamber statuses, committee, dates, chapter and the
  local-government flag. The archive is reachable.
- **Sponsors are the exception, and they are the finding that matters.** 8 of
  8 bills sampled from 1989 carry none; 1992 and 1995 carry one each across
  seven and six bills. They become reliable only in the mid-2000s. The
  database's `PastSponsors` view does go back, to 1989, as the section above
  says.
- **Every year links its bill text; only the address and the label change.**
  All 80 pages sampled, 1989 to 2026, carry a plain `<a href>` to it. The
  older form is `/legislation/<year>/HB0169.html`, labelled "Bill Text" up to
  2012 and "[HTML]" and "[PDF]" for the three years after, which is why
  grepping for the words "Bill Text" finds nothing there; 2016 onwards use
  `billText.aspx?id=`. Nothing here is an ASP.NET postback: `__doPostBack`
  occurs zero times in the 81 saved files, and "Bill Docket" is an ordinary
  anchor as far back as 1989. `TEXT_ID` in `fetch_bill_status.py` matches
  `billText.aspx?` and looks for nothing else, so to that parser the older
  form reads as absent. That older form is the address
  `fetch_legislation.py` builds.

Two cautions about the method, both learned the hard way. The first version
matched its own regexes and reported that no year carries sponsors, *including
2026* -- an hour after the same parser had pulled sponsors off 1,865 of the
1,996 bills of 2023-2024. A confident, tabulated, wrong answer. And two bills
a year cannot tell "the field does not exist" from "this bill never reached
the Senate", so the year-to-year flicker in that table is sample noise; the
sponsor question only became an answer when four years were widened to seven
or eight bills each.

---

## Members the record cannot name

Three members of the 2023-2024 House cast 1,470 votes and have **no row in the
General Court's `legislators` table**, so no SELECT names them. The roll call
files identify a voter by Employeeno and the roster's PersonID is joined in on
it; that join comes back empty, and until 7 September `build_data` wrote all
three with a blank id, putting three people's votes in one row of the grid.

`resolve_members.py` deduces a name where the database cannot: the roll call
page gives the NAMES who voted a certain way, the history file gives the IDS,
and removing everyone already identified leaves two sets that must be the same
people. It named one of the three. The other two over-constrain to nothing,
because the page and the history disagree by a few members on each roll call.

The general fixes matter more than the two members: it reads an archived
year's roll call files, it no longer skips a blank PersonID, and "already
known" now includes the **676** members in
`former_members.json` rather than the sitting roster alone. (A comment in
`resolve_members.py` still says 675.)

**A separate limitation, not yet fixed.** The site stores **one party per
person, not per term**, and applies it to every vote they ever cast. A member
who changed party is shown under their current one on votes from when they sat
with the other. Zero members show two party letters anywhere in the record, and
that is the symptom rather than the reassurance. The General Court's
`legislators` table has a single party column too, so this needs a per-term
source that has not been found.

## The chair's officers, read from the journals (9 October 2026)

No General Court file this site reads says who is Speaker, Deputy Speaker,
Speaker Pro Tempore or President of the Senate: the roster's title field says
"Representative" or "Senator", and a roll call records its presiding officer
as a ballot, "Presiding". The journals and calendars on disk do say, and
`src/parse/officers.py` reads them: each chamber's election of its Speaker or
President, the House Journal naming its Deputy Speaker or Speaker Pro Tempore
(a speech's heading, a note of who is in the chair, who called the House to
order), and the House Calendar's notices ("Rep. Steve Smith of Charlestown
has been reappointed as Deputy Speaker", HC 2 of 9 December 2022). Its
docstring says how long each office is taken to be held and where the record
leaves that open; `corrections/officials.json`'s `legislative_officers`, a
person's, can give the days it does not, and nothing writes it.

Three things read it. `build_site_v2.build_officers` writes `/officers.json`,
every tenure with the member it names, and gives `member_office` the officers
sitting today -- the Speaker is the one the record names today, and the member in seat 6002
only where it names none (Organization Day 2026: the House elected Rep. Alexis Simpson while
the roster still seated Rep. Sherman Packard there). The party leaders are offices too, from a
person's entry alone. `app.js` names
the office beside a presiding ballot from that file (`presidingOffice`).
`build_session_pages` heads the chair's turns in a printed debate by
`officers.chair_label`: the House Journal heads whoever is in the chair
"Speaker", and printed as it stood the Deputy Speaker was "Speaker Steven
Smith" on 33 sittings of 2021-2026. `python3 src/parse/officers.py --date
2025-05-08` says who held what on a day and where each comes from.

---

## Veto messages

**The two chambers print a veto message differently**, which cost four
readings of the artefact. The House prints the full text in its calendar; the
Senate mostly prints "PENDING VETO MESSAGES: SENATE BILLS: 268" and carries
the text only in the veto-session editions. Between two governors and two
chambers there are four signature shapes, and nine of Ayotte's Senate messages
state no date anywhere -- so the page shows none for those rather than
borrowing the docket's, which is the day the veto reached the chamber and not
the day it was signed.

## Comparing two builds

A change that is meant to leave the site alone is proved by building it before
and after and comparing a sha256 of every file. The day a build is made is in
the pages that have no record day of their own (requests and lists with no
actions, about 586 files) -- it is the date a citation falls back on for a
reader without JavaScript; every other page falls back on the day its record
last changed (`shell.cited`) -- and in the sitemap, the feeds, `home.json` and
the downloads' manifest, and a dozen builders ask what today is to decide what
is still to come. So two builds made on different days differ in those pages
and in the ones whose record moved, not in every page. The nightly's tree hash
(`tree_hash`/`serves_this_build` in `nightly.py`) relies on this.

`GRANITE_BUILD_DATE=2026-10-02` states the day instead, or
`2026-10-02T01:22:13` the moment, for every builder: `build_date.py` is the
one place the build's day is read, and `preflight` fails a script on the
build's path that asks the clock for itself. It is for comparing builds, not
for publishing one -- `build_all.py` says when the day is stated and records
it in `site/build.json`, whose own `finished` and step times stay the clock's
and are left out of the comparison. Without the variable nothing changes.

**The build's one term** (16 November 2026). A term's key, "2025-2026", is
made, read and printed by `src/lib/terms.py` from the state's settings
(`state_settings.json`, "term": "key" and "label"), and must sort in time
order as text. `build_all.py` works out once, as it makes its plan, which
term the build is of -- off the installed files (`terms.decide`: the newest
session year the six General Court files name, which the turn guard keeps
from changing during a build) -- and hands it to every step as
`GRANITE_TERM`; `terms.sitting()` is that answer, and a step run alone works
its own out once a process. `site/build.json` records it (`"term"`) beside
the term the build's day falls in and the newest term of the bill index;
around the turn they part, and the log and the record say so in words
without stopping the build, while a stated term the files contradict stops
it before its first step. The code that reads the sitting term for itself
(`proceedings.session_term`'s callers, the bill index's newest, the patterns
of the key's shape) moves onto `terms.py` after the switch to 2027-2028.
`build_all.py --cold` is a build that reads no cache (`build_cache.cold`):
`nightly.py --new-term` builds so, and what it works out is still kept.

**What each step reads and writes** (16 November 2026). A step's `needs=`
and `produces=` are written by hand; what it really reads and writes is
recorded while it runs (`src/lib/build_io.py`). `build_all.py` hands each
step a folder in `GRANITE_BUILD_IO`, and `_paths.py`, every script's first
import, starts a recorder in each process that has one -- the script, every
script of ours it starts, a pool's workers -- through Python's audit hook
(opens, listings, renames, removals, databases, processes started), wrapped
existence checks (`os.stat`, `os.path.exists` and the rest, which
`Path.exists` calls), `os.environ`'s reads of `GRANITE_` and `GITHUB_`
settings, and an audit event `build_date.py` raises for each reading of the
day. Each process writes its record as it exits; `build_all.py` joins a
step's after it runs, writes the whole build's to `logs/build-io.json.gz`,
and puts its counts, the log's sha256 and what it says against the plan in
`site/build.json`'s `"io"`: a declared need not read, a declared output not
written (the copy there is an earlier build's), a file read before a later
step writes it, and a file two steps write. It observes only -- it is in no
step's signature, and `--no-record` builds without it, which is how the site
is shown the same with it and without.

**What a cache would have done** (16 November 2026). No step's output is
taken from a cache until a week of real nights shows the keys hold (the
owner's yes to the build design's question 5). After each step the design
names as cacheable (`src/lib/shadow_keys.py`, `STEPS`: the frozen-term pass,
the archived histories, the Journal motions, the report check, the chapters,
the roll calls, the search index, and the site data, bill pages and session
days as the page bundles), `build_all.py` works out from its record the key a
cache would give each finished term's part of it and the step whole -- its
code (`build_cache.signature` of its script and of the scripts it ran, with
`requirements.txt`), the settings file, the term and the sitting term, the
term's frozen manifests, every input it read (a `{term: ...}` file by its
term's part), the day where it read it, the settings it read -- and a hash of
what it made. A path's term is read off its shape (`term_of`), which is a
guess the week tests. They go to `logs/shadow-keys.json.gz`; the night keeps
a real night's as `archive/shadow-keys.json.gz`, a state file a dry run never
sends; and every build compares its own with the night's, saying in its
output and `site/build.json`'s `"shadow_keys"` which units would have been
taken from a cache, which rebuilt and why, and any key that repeated with
another output -- which the night's verdict names too (`"shadow_keys"`), as a
note and not a warning, since the site is as built.

**What a build was built from** (9 October 2026). A build that ends well
records, in `logs/last-build.json` (`src/lib/build_inputs.py`), its commit,
every file git sees with a sha256 of its bytes, every other file under the
folder with its size and time of writing (the folders that are no input --
`logs/`, `tests/`, `reports/`, the worktrees, Markdown -- left out, which
preflight holds against the code on the build's path), which of those the
build itself wrote, and what it was asked to do. A build that begins removes
the record; one that fails writes none; none is written on GitHub's machine.
Two things read it:

- the fast path, `build_all.py --front-end` (`src/pages/front_end.py`), which
  puts a change to `app.css`, `components.js`, `app.js` or `find.js` into
  the site that build made, through `build_pages.front_end` -- the function
  the build's own step calls -- and only while nothing else in the record has
  moved. `bills.html` is the template of every page and is refused.
  `preflight.py` and the modules of `src/checks/suite/` are read by the
  build only for data.html's two counts, and
  app.js also for the search's tables (`front_end.facts`): where one of
  those moved, the step that makes it runs again;
- `src/checks/site_manifest.py`, which keeps a build's sha256 manifest under
  its commit, day, options and data, proves it deterministic when the same
  build is recorded under a second `PYTHONHASHSEED`, and compares a later
  build with it -- so a baseline is built once per commit, not once per step.

### The fast path on GitHub: the quick preview (11 November 2026)

`build_all.py --front-end` needs a `site/` and a `logs/last-build.json` that
GitHub's machine, which starts empty, never has. The quick preview
(`.github/workflows/preview.yml`, run by hand; `src/ops/quick_preview.py`)
supplies the baseline from the one place a night's site is kept: a real
night's publish step sends it with `cloud.py site-up` to
`nights/<run>/site.tar.gz`, with `site.json` beside it, and the bucket's
lifecycle rule deletes `nights/` three days on. A dry run sends none, so the
baseline is the newest *real* night whose own verdict was fit for production
(`cloud.py site-down --latest`, read only). Its `site/build.json` names the
commit it was built from (`nightly.stamp_commit`).

The steps, in the workflow's order: `site-down --latest`; `quick_preview.py
plan`, which takes `git diff --name-status` between that commit's tree and the
checkout's and answers with `judge()`: the files of `front_end.fast_files()`
(`app.css`, `app.js`, `components.js`, `find.js`, `print.js`, `print.css`),
modified, with `app.js`'s search tables unchanged (`front_end.search_tables_digest`
of the base's text and the checkout's), are applied; paths no build step reads
(`build_inputs.NOT_INPUTS`, Markdown) are ignored and said; every other path is
refused by name with a reason (data, `bills.html`, `chrome.py`, words, scripts,
`preflight.py`, `functions/`, an added or removed browser file); `apply`, which
calls `build_pages.front_end` over the unpacked site -- the function the full
build's step and the laptop's `--front-end` call -- with the header mark taken
from whether the archive holds it (`site/mark.png`), not from `assets/`, which a
clone lacks; `check`, which runs `check_site.py` and `preflight.py --built` and
writes `logs/quick-preview-verdict.json`; `deploy`, which sends the folder to the
Pages alias `quick` (`QUICK_BRANCH`) with the pinned wrangler and the same look
at what that address serves as the night's preview takes (`check_live.py
--gate`). The deployed site carries `quick-preview.json` and `quick-preview.html`
saying it is a front-end preview over the night of a stated day.

What it never writes: the night's verdict, the census, the gate records, the
kit, the state or `nights/` (the job holds the bucket's keys in the one step
that reads, and `DRY_RUN` is true throughout), and nothing it does asks the
General Court. Its group is `quick-preview`, not `gc-night`. The Pages token
is in the deploy step only, which preflight's workflow rules now allow for this
one script. The preview shows the night's data under the new files: a change
that needs a new data shape is refused by rule and takes a full dry run, which
is correct. `preflight`'s `_quick_preview` holds the decision (each forbidden
kind, git's reading, the stale and commit-less archives), `site-down --latest`
on a folder bucket, the equality of `apply` with `build_pages.py` on the
fixture, and the workflow's shape. A workflow started by hand must exist on
`main` to be listed in the Actions tab, so the first run follows the first
merge of this to `main`.

## The statutes and related bills (11 October 2026)

Two parse steps and one page step, all asking nobody, all skipped and named
on a machine without `db/NH_RSA.psv` (the General Court's statute table, an
optional laptop file in the kit until the person sends it).

- **`src/parse/rsa.py`** reads the table once and is the one reader of statute
  citations: lists and ranges that drop "RSA", four-digit article sections,
  resolution against the table, a bill's own instruction clauses (with the
  new sections, new chapters and reenacted chapters it writes), and each
  section's source note joined to `chapters.json` for the bill each session
  law was. It writes `rsa_citations.json` (`bills`, `enacted`, `statute`,
  `asof`). Scored against the source notes, which it did not write: 90.6% of
  its section claims for enacted bills confirmed, 84.5% of the notes found
  (`_rsa_reader` fails if either falls). The site's older readers in
  `build_site_v2` and `topic_model` still stand beside it; moving them onto
  it is its own change, checked byte for byte.
- **`src/parse/related_bills.py`** finds bills and amendments sharing their
  proposed language (five-word shingles, quoted law masked by the statute
  text and `chapters.json`) and reads each amendment's fate from its bill's
  docket. It writes `related_bills.json`, keyed `{term: {bill}}`. A bill's
  page shows only what `related_bills.shown` passes -- a relation at the
  line, and an amendment only with a fate the docket records -- after the
  357 pairs judged on 11 October 2026 (`tests/related_judged_2026-10-11.json`;
  `_related_judged` holds the rules to it). `build_site_v2.add_related` runs
  after the bill loop, once every bill's number and status is known, and
  puts `related` into each bill's own record; `app.js` draws it as the
  History tab (`data-t` 7; it was labelled Related until 8 November 2026 and
  its address is still `/related`), each row the sentence
  `related_bills.sentence` writes, the same function the bench reads. Every
  bill has the tab, with or without related rows, and an amendment's row is
  chipped by what became of the amendment.
- **`src/pages/build_rsa.py`** writes `/laws`, a page a chapter
  (`/laws/91-a#s4`), and the landing page's search files
  (`site/laws/chapters.json`, `headings.json`, `words.json`). The landing is
  laid out as the bill search is: filters at the side (status, a topic taken
  from the bills that changed each chapter, title), the titles and their
  chapters in the middle, each title naming its chapters before it opens,
  and a chosen section's text on the right. A chapter is labelled "Chapter
  71: The Tax Commission"; a repealed one says so in a banner, with the law
  that repealed it in words, and the nine redesignated in 2024 say Moved and
  link to where they went. Each section carries a Pending tag for the
  sitting term's moving bills that name it, its history from the source
  note, the other bills that proposed changes (not those already in its
  history), and its references both ways; the chapter's sections are a
  sidebar, a bar held at the top of a phone's screen.
  Two traps, each with a check: every page carries `<base href="/">`, so a
  link on a statute page is never a bare `#s4` (it opened the home page);
  and RSA 404's page is `laws/404/index.html`, because the host serves a
  folder's `404.html` for every address in it that has no page.
  The header calls them Laws, beside Bills (the person, 11 October 2026),
  and each page says when the table was taken.

The table is the night's: the weekly takes `NH_RSA` from the General Court's
database each Sunday (`nightly.STATUTE_VIEWS`), the SQL host and not the web
server, and `take_views` swaps it in only whole, with the columns
`db/_columns.json` reads it by and no more than 5% fewer sections. The kit
carries it as required, and the three statute steps are `kit_required`, so a
night without it stops rather than publish a header linking pages it did
not build.

Bill pages link into them: `build_site_v2.rsa_url` gives `/laws/...` where the
table holds the address (the chapter's page for a section it lacks, nothing
for a chapter it lacks), each index row carries `rsa` for the bill search's
Laws Changed (RSA) filter -- which offers the chapters the term's bills
change by number or by name, the names from `laws/chapters.json`, fetched
once the group is opened, and their sections by heading, from
`laws/headings.json`, fetched once a colon is typed (app.js `rsaGroup`); the
bill requests carry no `rsa`, having no text, and get no box -- and an
enacted bill's record carries `changed`, the sections its law wrote.

## The how-to guides (12 October 2026)

`src/pages/guides.py` holds the Resources hub's how-to guides as data, the
way `civics.py` holds the Learn pages: each guide's summary, its diagram (an
HTML list, read aloud as text), its numbered steps with a button to the
official page each needs and the sections of law each rests on, and every
statement it makes as a claim beside the one source that supports it.
`build_civics.build_guides` writes `/guides/<slug>` only when every claim is
checked, every outside address is one `guide_sources.py` reads, and every
Laws page it links exists; otherwise it says why in the log, removes an old
copy, and the hub says there are no guides. `--drafts` draws the rest,
marked, for a person to read, and is never the night's. A check older than
`guides.STALE_DAYS` puts a notice above the guide. Statute claims are checked
against the table on disk; agency claims against the pages
`src/fetch/other/guide_sources.py` saves on the laptop, because the state's
web host refuses data centres. `_guides_gate` holds it, and refuses a dollar
or percentage figure in a guide.

The four legislature guides of 17 October 2026 add three more kinds of
claim. A `record()` claim names a General Court document on this disk -- a
calendar, a journal, a bill, a table of the database, or a chamber's own
guidance saved in `records/sources/` (a PDF is read with pdfplumber) -- and
the words of it that state the claim, which `claim_faults` finds there. An
`ours()` claim rests on a page of this site the guide links. An `observed()`
claim is the editor's first-hand account of how hearings and session days
run: it carries the label `guides.OBSERVED`, the guide must name that source
under Where This Comes From and say "in practice" to its readers, and it may
never state a fee, a deadline of law or a number of seats. The General
Court's two online sign-in forms a guide links are `civics.py`'s
(`guides.GENERAL_COURT_LINKS`), never `guide_sources.py`'s, because that
script makes requests and never asks the General Court.

## Members-elect (16 October 2026)

Between a general election and Organization Day the site can say who was
elected, from one file: `site/members_elect.json`, which
`src/parse/build_members_elect.py` writes straight after the site data and
before every page. It never touches `legislators.json` or `former.json`,
which a dozen builders and the night's census read as who sits now. It reads
the newest `collected/election_<year>.json` -- the Secretary of State's State
Representative and State Senate results in this project's shape, keyed as
`site/districts.json` keys a race (`H|Rockingham|13`, `S|24`); its docstring
gives the shape, and `tests/election_fixture.json` is a made-up one -- and the
person's `corrections/members_elect.json`, which settles names, marks a race
not final, holds a winner off the pages and, under `party`, gives the party a
cross-nominated winner filed under (the results print both nominations).

Four rules, the person's. The file is written only while the build's day is
after the election and before the day after Organization Day
(`proceedings.switch_day`, 3 December 2026: the owner, 25 November 2026, "wait
until December 3rd to switch to the new titles since the swearing in ceremony
happens on the morning of December 2nd" -- Organization Day's night publishes
before they are sworn in) and `site/meta.json`'s newest term is the one before
theirs; otherwise the step removes it and says why, so they retire on their
own, and `src/checks/check_site.py` refuses a file still there on its `until`.
The file names both days: `takes_office`, Organization Day, which the pages
print, and `until`, the day after, which every block retires on
(`build_members_elect.until_of` reads it, or the day after `takes_office` in a
file that names none). A winner is
linked to a page only as the seat's sitting member (the same first name, a
short form `member_links.SHORT` lists, or -- widened by the person on 17
October 2026 -- a first name of four letters or more the other runs on from by
two or more, Chris for Christopher), as the one former member of the same name
whose county is the race's, or, widened the same day, as the one sitting member
of exactly that name who moved from the House to another district of their
county or to the Senate, where no other candidate on the ballot answers to
them; a Jr. or Sr. on one side only is passed over. A first name that fits
only by three letters or one more (Pat, Patricia; Louis, Louise) never links,
and anything less than certain is drawn unlinked and printed for the person.
A race is final once its results are
posted and the recount deadline has passed -- the person enters the deadline
in the hand file, and until the build's day is past it every race is drawn
not final -- or once the results mark it recounted. And whatever the pages
draw of them carries `data-until`, which `components.until_attrs` writes and
the browser's behaviour in `components.js` hides by the reader's own clock
from that day on, with a rule in `app.css` that no page's own
style can outrank.

The pages read the file through one function beside its writer,
`build_members_elect.for_pages`, which holds the same window -- so a file a
build left behind is not drawn by a page builder run on its own on 2
December -- and stops on a file that will not read. They draw with four
components, `elect_now`, `elect_race`, `elect_block` and `elect_line`, in
`components.py` and `components.js` alike, every element carrying
`data-elect`: under each district's race on a town page's Representatives
tab and its Senate card, with "Serving now" over the sitting members; in
`places.json`, as `elect` (the races) and `e` on each place (its own race
keys), which no page's script draws any more -- `find.js` drew them in the My
Town card and then in the header's town panel, until the owner's word of 25
November 2026 that choosing a town lead to the town's own page, which draws
the same races itself; they stay in the file as `DATA.md` publishes them, and
`build_entities` reads each race's district from them; as the Officials page's
Members-Elect tab, laid out as the Legislators tab is (the Senate and then
the House, by last name or by county), each member-elect the person chip with
one word beside it -- Returning, Incumbent, New chamber, New or Prior service
not on record, the status `build_members_elect.elect_status` gives (below) --
and each chamber's totals at the top (the chambers as they sit are the
Overview's, since 24 November 2026), and on the Officials overview, whose Legislature
leads with the incoming chambers until the day they sit; as one
line on the page of each member the file links, which `app.js` draws from
`GR_ELECT` only for that member (a former member elected again is re-headed
there too, below); and in the district map's panel, from
`district_map.json`'s `elect`, the fill still the sitting members'. With no
file every page is the page it was, byte for byte. preflight's
`_elect_pages_never_sitting`, `_elect_pages_link_own` and `_elect_pages_retire`
hold the person's three rules on the fixture's election built with the file
and without.

The results file is written by `src/parse/parse_sos_results.py` from the
Secretary of State's spreadsheets, saved by a person in `records/sources/`:
a county's House file, a sheet with each district's header, a row per town
and a Totals row, and the Senate file, a sheet for one to three districts.
It refuses a header, place or seat count it does not recognise, holds every
column to the file's own Totals and every race to the district table's
seats and towns, and reads which districts float from the file's own towns,
because the printed "FL" mark was wrong four times in 2024, flagging the mark
rather than refusing it. The files mark no winner, so a race's top counts win
and a tie for the last seat is null; a write-in the file does not name who
may have won is refused, and a county's file saved again under a higher
upload number, as after a recount, is read in place of the earlier. In 2026
the Secretary of State replaced three county files in place under their own
names instead, so a person saves the new copy as `<name>_1.xlsx` beside the
original and the reader takes the higher number; whatever else the new copy
changes it takes as printed, held to the file's own Totals, and the commit
says each figure. A recount shows in four layouts, and the reader refuses any
other: a `RECOUNT` column beside a count, a second whole district headed
`RECOUNT FIGURES`, a `Recount` row under a block's one town, and a row of
`RECOUNT <name>` cells directly under that one town with one row of figures
under it (`recount_under_town`), accepted only where each cell names the
candidate above it in that column.
A House race whose column does not add up to the file's Totals is refused
alone (`Disagrees`, the owner's rule that a slip in the record never takes
the rest down), as is whatever else settling the one district refuses -- a
candidate twice, a block whose towns are not the district's (`race_alone`);
what is the file's own, its title, county, day or a district twice, still
refuses the file. `read_house` leaves the race out where its caller passes a list
for it, the race goes to `_refused` and a REFUSED line, and the file's other
races are read, a refused base district's towns still telling the floterial
over it. Which figure is right is never guessed. A Totals row under a
district's later block may sum the column over all its blocks (2026
Hillsborough R: `=SUM(L7,L9)`); `Block.across` holds it to the whole
district only where the cell's own formula names exactly those rows and the
figure is their sum.
The other offices' results are read by `src/parse/parse_sos_offices.py`
into `collected/election_offices_<year>.json`, one file a year beside the
House reader's, and one page step reads them: a town page's Elections tab
(`src/pages/town_elections.py`; preflight's `_offices_read_by_town_tab_only`
holds that nothing else does). For Governor and United States Senator it reads
the summary of the counties and each county's block of towns -- one workbook
in 2016-2024, a summary file and ten county files in 2026 -- matching a
county's columns to the summary's by name and party, because the county
blocks of 2016-2022 print a surname and 2022's US Senator prints them in
another order. A race's count is the summary's Totals, and the reader
refuses a race that any other printed figure would give to someone else.
Every Totals row against the places under it, every county's row in the
summary against its block's Totals and every race against its places' sum
are tied out into `collected/election_offices_tieout.json`, each
disagreement with its file, sheet and row and none corrected: in 2026 the
summary files disagree with the county files in fifteen cells of the two
races. For Representative in Congress and Executive Councilor a sheet is one
district (2016-2024's Council workbook holds five; 2026 has a file a
district), a file must hold the districts its name says, and a race's count
is its places' sum, as the House reader's is. A county's offices are printed
side by side under a row of labels, and a label opens a race that runs to
the next; a commissioner district's race is the places that print a count
under it, a district marked "No Election" is listed and read as no race,
Strafford's at-large commissioners of 2016-2022 have three seats, which the
files do not print and the law does (`AT_LARGE`: RSA 662:4 as Laws of 2012,
17:1 and Laws of 2022, 4:1 reenacted it, until Laws of 2023, 177 drew
districts for 2024; the owner, 5 December 2026), so the three most votes are
elected and the State Primary's nominees marked, each file saying the law
(`_offices_at_large_seats`; `_offices_at_large_law` holds its words to the
saved acts under `legislation/`); an at-large race the law on hand gives no
number for keeps its count with no winner marked; and a race the reader
cannot settle is refused alone and listed in `_refused`.
`_offices_read_again` holds the committed files to the saved ones.
The State Primary's State Representative and State Senate races, 2016 to
2026, are read by `src/parse/parse_sos_primary_results.py` into
`collected/primary_<year>.json`, each party's primary its own race (keys
`D|H|Belknap|1`, `R|S|9`), which a member's Elections tab draws
(`build_member_elections.primaries_on_file`, every `primary_*.json`). The layout is the general's, read by the
House reader's own rules: `read_house`, `Block` and `district` take a
primary's day as a date carrying the party (`Primary`, the day RSA 653:8 in
force on it gives, by `src/lib/election_law.py`), whose titles must
name the primary and that party, and a primary's block reads an empty cell
under a candidate as none, because the files name every candidate any place
wrote in, of every party, and print a count only where a vote came. The
files mark no nominee: the most votes, as many as the seats and none with
none, are `"nominated": true`; a tie, or a place the unnamed write-ins could
have taken, is null and said, unless the file's own footnote says who won the
tie-breaker, who is then nominated and the others on the tied count not, and
said (`tie_breaker`, the owner, 5 December 2026: 2018's Republican Merrimack
23 and 2022's Republican Carroll 1); places no named candidate won are `"open"`.
Each race is held to the same year's general election, its seats and towns
(`collected/election_<year>.json`), and a file or race it cannot read is
listed in `_refused` with where, the rest of the year written; a district
the reader cannot settle -- a column that does not add up to its Totals, a
candidate twice with a count under each name -- is refused alone, as the
general's is, its file's other races read. The House files of 2016, 2018 and
2022 have layouts of their own, which `read_house` reads for a State Primary
alone (27 November 2026, when eleven county files were refused whole on
them): a district's header again, naming nobody, on the row under its later
candidates' names, whose counts, where it carries any, are the district's
for no place the file names (`UNPLACED`: added to the district's count,
never to its towns, and refused where the block's Totals print another
sum); a star on a candidate and the footnote it marks, which is said and
kept in the district's `footnotes` (`Block.footnotes`), where the year's
reader finds the tie-breaker's winner it names (`tie_breaker`, above);
a footnote where a place's name belongs, read as the district's one town's
row; "(wi)" for a named write-in; and a name a second time over a column
with no count, read past. `_primary_house_layouts` holds each on its
file's own rows, and that a general election's file is read by none of
them; `_primary_house_files_read` holds the committed figures. A count in a
column no header of its block names is nobody's by the file
(`Block.stray_counts`, a State Primary's alone): said in `_notes` and not
read, and where a candidate of the ballot's own party has no count in that
row the race is refused alone, since the count may be theirs -- 2020's
Democratic Cheshire 8, where Fenton's 729 stands one column from his name
and the document gave him none (`_primary_stray_counts`).
Every race of 2016-2022 is marked `"surnames"`, the Senate's as
the House's: the primary's files of those years print a surname for each
candidate, where the general's Senate files print the whole name, and the tab
places such a race by the surname rule (`Roster.surname_match`). A surname a
file misprints (2016's Republican Merrimack 24 prints "Leavitte" for Leavitt)
is read as the record's only where the owner's `corrections/name_forms.json`
ties it for that race: an entry with `in`, each `"<day> <race key>"`, the
seat keyed as a general's results key it (`"2016-09-13 H|Merrimack|24"`, for
every party's ballot that day), holds in that race on that day and nowhere
else, a surname alone being nobody's whole name, and the surname rule then
asks the seat, the party and the rest as ever (`build_lsrs.name_forms`,
`Roster.certain`; the owner, 5 December 2026). The card still prints the
file's spelling.
The primaries for Governor, United States Senator, Congress, the Council and
the county offices are read by `src/parse/parse_sos_primary_offices.py` into
the same file (keys `R|governor`, `D|us-house|1`, `R|sheriff|Belknap`), which
the House and Senate reader writes, so that one writer writes a year whole.
It is the other offices' reader's rules given the primary's day:
`parse_sos_offices`'s `Block` reads a primary's empty cell as none,
`settle_statewide` and `settle_block` take the primary's rule and its contest
word (`primary-r`) from that day (`contest_kind`), `district_blocks` and
`read_county` take a primary's titles and files, and a summary's Totals that
print nothing under a candidate no county wrote in are its counties' rows.
2018's primary files print the day at the end of the State's title
(`state_title`), and a primary's sheet that prints no day under titles that
name the primary is read as the primary's, and said. A file that disagrees
with itself is recorded in the year's `_disagreements`, never corrected.
`_primary_read_again` holds the committed files to the saved ones.
The special elections for State Representative (19 of them, October 2019 to
March 2026; the owner's "Yes to all 9" of 19 November 2026) have no
spreadsheet: each is a Secretary of State page, saved by a person as text in
`records/sources/specials/` with its address, day and sha256 in
`_manifest.json`. The pages print candidates' home addresses, so the folder is
excluded from git and exists on the laptop only. `src/parse/parse_sos_specials.py`
reads them into `collected/specials.json`, which is committed and is what the
build reads: each special a contest of stage `special` and each party's primary
for it a `primary` with `for` naming the special, in `src/lib/entities.py`'s
shapes, with names, parties, votes (a recount's, the first count beside it),
WINNER, the primary, special, recount and sworn-in days, and the district as the
model's id in the era of the term it fills (`house:2012:...` for a term to
2021-2022, `house:2022:...` after). Six wordings of the counts are read; any
bracket or word it does not know refuses that special alone; each is tied out
against itself (one WINNER with the most votes, a primary's leader its party's
candidate, the sworn-in member the winner) and its district held to the general
that elected the term. `cause` is written only where a record states it: the
Strafford 8 re-run of 21 February 2023 under House Resolution 6, after the 2022
general's 970-970 tie. No address is kept (`_specials_no_addresses`), and
`_specials_read_again` reads the pages again where they are on disk.
`src/parse/score_members_elect.py` replays the rule on 2024 as of Election
Day -- sitting and former members from the roll calls before it, each at the
seat its term's bills printed -- and holds every link to the 2025-2026 roll
calls; preflight's `_elect_2024_read_again` and `_elect_2024_scored` run them
where the files are on disk.

### The winners' statuses, search and pages (November 2026)

A winner has one status, `build_members_elect.elect_status`, worked out from
the member id and the roster's or `former.json`'s row and never from a name:
incumbent (serving in the chamber now), returning (not serving now, whichever
term they left), new chamber, new, or "prior service not on record". Only the
last reads a name: a new winner whose surname the bills of 1989-1998 print for
the same chamber and county, a time when bills printed a surname and no member
number (`earlier_service`). It raises a doubt and links no one, and clears it
where no first name printed or placed there could be the winner's
(`may_be_same`), reading the first names the bills print, the General Court's
own placing of them (below) and the Manual's rosters in
`generated/manual_seats.json`. What remains is the person's, in
`corrections/members_elect.json`'s `prior` (`apply_prior`): `"none"` makes the
winner New; a record of terms and a seat makes them Returning, with the
provisional page saying what it was and no member page linked. Evidence is
required and never published. The Officials tab draws the status as the chip's
one word, counts each kind, and carries a search box and filters by status,
party and chamber. Each item carries what it is matched by
(`officials_tabs.elect_attrs`): the ballot's name and the linked member's
name as their record gives it, the district's words and the towns, accents
folded, a name or town with an apostrophe both without it and with it read as
a space, and "loc." and "pur." as location and purchase. The tab's own script,
`officials_tabs.ELECT_FILTER_JS`, styled in `app.css`, folds what is typed the
same way, reads an initial's full stop as nothing, and drops a pasted chip's
quotes, parentheses and "Elect" and, where two words or more are typed, a
lone letter that is the item's party or a pair of party letters ("r/d"); it
needs every word in the item, a word under five letters at the start of a
word. Rep, sen and their long forms are left out of a name, and before a
number name the chamber ("sen 8" is Senate District 8, "rep 8" a House
district 8), as they do two words back, before "district" or a county word
("sen district 8"). A number is a district's: after a word that begins a
county's name, "senate" or "sd" it is that district's number ("merr 5" is
Merrimack 5 and not 15), alone or after "district" any district's, and
"<county> district N" takes the three together; after "ward" it is a town's
ward, and "<town> ward N" takes the three together; after any other word it
is a district's number or that town's ward. A county word or "ward" that the
word typed before it makes into a full name, or a county word it makes into a
two-word town ("sugar hill 5"), names nothing: the number is read as after
any other word, and before "district" as after "district" alone. A county
word alone keeps the county's reading ("merrimack 5" is the county's district,
not the town's). Without the script it is the plain lists.

Every new winner has a provisional page: `src/pages/build_elect_pages.py`
writes `site/elect_pages.json` and `build_legislator_pages.py` draws the
pages, which are noindex until the General Court numbers the person and
outlive Organization Day. The Officials tab links each one, reading the same
`e` entry the town pages read, and so does the elections page, on the race's
card and its map (`build_elections.with_pages`). Since 16 November 2026 the
page is a member's in the member-elect's form, built ahead in Python from
the components the member page draws with: the head a returning
member-elect's page has (the trail ending Member-elect, the name and party
the results print under their title spelled out, "Representative-elect
Heather Deiner (D)" -- `build_legislator_pages.elect_heading`, and `GR_ELECT`'s
title in `app.js` -- since the owner asked for it on 16 November 2026), the
district's towns, the election's line, a tab of
their requests as a member's page lists them, then the ones naming them a
co-sponsor (or that none is filed yet), and
a tab of the race as the Elections tab draws it (`build_member_elections.race_row`),
with any seats not final and the day the race's results file was saved.
From the day after Organization Day it says they took office (on Organization
Day), and it gives way to their
regular page when the General Court numbers them. Only a former member elected again is
re-headed: their own page is headed as a new member-elect's is, the
member-elect of the new seat, with the earlier seat kept below. A sitting
member elected to the other chamber is headed as that chamber's member-elect,
"Senator-elect Laura Telerski (D)" (the owner, 17 November 2026: 'link the
new member pages as Sen. "Elect" Laura Telerski for the title but connect it to
their house record as well'), on the page of the record they sit under now,
the seat they hold named by its office on the line ("Representative for
Hillsborough District 11"), with the member-elect sentence beside it
(`build_legislator_pages.elect_mode`, whose word `app.js` reads from
`GR_ELECT`). Both end on the day they take office, by the build's day and the
reader's clock.

**The two searches of cards** (26 December 2026), `/elections/` and
`/directory/members`, are one script, `card-search.js`, over one JSON file each:
a box, the bill search's filters (`app.js`'s own `fgroupFrame` and `fcheck`,
each option counted with the other filters on), a sort, and compact cards that
open. The list runs on as its end is scrolled to, twenty-five cards at a time, and
Back finds it where it was left. Everything a reader picks is in the address. `card_search.py` draws the
controls both pages carry. `/elections/races.json` (`elections_search.py`, with
`build_elections`' own functions) has a row a race -- the names, votes, shares,
marks and margin its year's page prints -- and what a card opens onto is that
page's own card, kept in `/elections/<day>-cards.json` and asked for on the
first opening of that election's; `_elections_search_built` compares the two card by
card. Each party's state primary is a race there too, from
`collected/primary_<year>.json` by the functions a member's Elections tab draws
its primaries with (`build_member_elections.primary_cards`), and has no page of
its own. The files mark no nominee: the reader takes the most votes, as many as
the seats, and that stands for a candidate of the ballot's own party; anyone the
file prints of another party, or of none, is Nominated only where November's
ballot, a separate record, has them for the party (`primary_race`). A race whose
file could not be read, or has no vote for anybody of the party, is not shown and is counted
on the page (`primary_year`). `/directory/members.json` (`build_member_search.py`) has every member with
a page and the seat they held in each term, from the first source on hand that
gives it: the General Court's printed records of that term
(`data/floor_record.json`), the Manual's for 1989-1998
(`data/member_seats.json`), then a general election they won
(`site/legislators/<id>.json`). A term no source gives a seat for says "Seat not
on record"; the last seat is never put in its place. A seat picked lists its
holders by the district lines each sat under, since a number moves when the lines
do; before 1999 the list has only members who also served later, and says so.

A race's margin is one function's, `src/pages/election_margin.py` (the
elections display design of 19 November 2026): the two-way lead of the last
winner over the first out, in points to one decimal, labelled with the last
winner's printed letters ("R+1.3", "R+0.7 over R" where both share a party,
Unopposed, Tied, none with no seat count; a primary's with no letter). The
elections page draws it at the top right of each race's card in the one chip,
with the winner, the gap in votes and the votes that would have changed it under
the rows ("Marc Tremblay won by 5 votes. 3 voters choosing the other way would
have changed the result."; the points are the label's alone, the owner, 25
November 2026; the last winner is `election_margin.ordered`'s at the seat count),
and so does a member's Elections tab, whose cards are the page's own; each card
on the page carries `data-band`, `data-points` and `data-gap`, which the House
and Senate tabs' margin buttons, with their counts, and Order read
(`build_elections.MARGIN_JS`, which also runs the House's town box); the
overview's Smallest Margins is that order's first eight. A race whose winner the
owner holds back shows no margin. A card says "Tied for the last seat" after a
name only where the race is a tie by that rule (`election_margin.tied`: a seat
count, and the count at the last seat shared): the elections page's and the
tab's rows (`build_elections.candidate_rows`), a town page's
(`town_elections.cand_rows`) and a tab row's result
(`build_member_elections.result_of`) all ask it, and none reads a results file's
`"elected": null`, which the other offices' reader also writes where a file
prints no number of seats and the law on hand gives none (such a card marks no
winner and says no tie; `_tie_only_on_record`, `_town_tie_only_on_record`).
Strafford's commissioners at large of 2016-2022 were that until the law's three
seats were read in; their town cards now check the three elected
(`_town_at_large_commissioners_checked`). preflight holds the rule on made-up races
(`_margin_rule`), every race on file against a second hand and the design's
measure (`_margins_on_file`), the page and its script in node
(`_elections_margins_page`) and a built site's pages against the data
(`_elections_margins_built`).

A member's Elections tab also lists their State Primary candidacies
(`build_member_elections.primary_rows`, from `collected/primary_<year>.json`),
on their own party's ballot only and by the same certain rule as a loss; the
card is `race_card`'s with `primary=` the ballot's party: each leader, as many
as the seats, Nominated (the owner, 20 November 2026), and linked to their page
where the certain rule places a member (`nominee_links`), as a general's winner
is and a candidate who lost is not; the label with no letter, the votes the file
lists for another party's candidates left off and said in the note. The certain
rule, for a general's candidates and a primary's, also takes a name printed with
a middle initial the roster lacks, or the other way round, where the rest is
certain (`Roster.initial_match`, which reuses the bill requests'
`build_lsrs.compatible`): the seat held, the party, no other candidate of the
surname, one member; a special's candidates keep the letter-for-letter rule. The tab
has a heading for each election cycle, strictly newest first: a cycle's general,
then its primary (`sort_rows`, `cycle_of`). Under it `app.js` draws two columns
(`electionPairs`; the owner, 21 November 2026): each primary on the left beside its
general of the same race on the right, a special primary beside its special, and a
card with no partner in its own column, the other cell empty; one column on a phone,
the primary first. A general or a special with no primary beside it keeps the two
columns (the owner, 25 November 2026): its row carries `np`, what the record shows
of that primary (`build_member_elections.with_no_primary`, `NO_PRIMARY`: the
special's page lists none, it is on file and nobody in it is certainly the member,
the State Primary reader refused its file or race, the file holds no such race, or
no file of the year is on disk), and `app.js` draws a box saying so in the
primary's cell (`electionNoPrimary`). A tab with neither a primary nor a box is one
column of cards. Each card opens
with its kind in a label of its own (`electionKind`; the owner, 25 November 2026),
General election, the party's primary, Special election or Special primary, a
primary's in another colour than a general's, then its day: a general's linked to
its race on the elections page, a State Primary's to nothing (no page of the
primaries is on this site, and the primary files carry no address of the
Secretary of State's). A special election
and its party primaries (`special_rows`, from `collected/specials.json`) carry
in `cy` the cycle of the general that elected the term whose seat they fill, so
the March 2026 special sits under 2024 above that cycle's general; each is
headed "Special election" or "Special primary", its day linked to the Secretary of
State's page of the special, and a
candidate is linked by the certain rule around that term (`special_window`: the
term, or the one before or after on the same lines). An uncontested race is a card too,
labelled Unopposed (19 November 2026). On an Unopposed card, here and on the
elections pages, the scattered write-ins are a row of their own ("Write-ins")
and every share is of all the votes cast with them. So they are on a contested
card for one seat, whose shares were always of every vote cast, so that its
rows add up to every vote cast (the owner, 1 December 2026), and on a town
page's card for one seat (`town_elections.cand_rows`); a card for more than one
seat, or one whose winner is held back, keeps them in its note.

Every race card, on the elections pages and the tab, marks with an asterisk
inside the name's chip, after the party ("Loren Selig (D)*",
`build_elections.inc_mark`; the owner, 25 November 2026, in place of the Incumbent
chip of 21 November), and "* Incumbent" at the foot of every list of cards that
shows one (`inc_key`, and the tab's own note in the page's language), a candidate
who held a seat in the race's chamber on election day
(`build_member_elections.incumbents`):
the member is found as the tab finds one (the page's own link for a winner, the
owner's hand-file match, else `Roster.certain`), and is on a roll call of that
chamber the last day it took one before the election, in the election's year
(`RollCalls.sat`; `roll_calls` reads the day of every recorded vote from the
members' own files, `site/legislators/<id>.json`, once a run; 27 November 2026).
The House's roll calls list every sitting member, voting or not, so the mark is
the record of who sat: a member who sponsored no bill that term has it (Thomas
Southworth and Erik Johnson on 2024's Strafford 11, whom a seat printed on a
bill, the rule until then, missed), and one who left and stood again has not
(Ross Berry in 2024, Dylan Germana in 2026, whom it marked). A candidate the
rule cannot place is not marked, and with no member file on disk nobody is,
which the three builders say (`rolls_warning`).
A race's winners, or a primary's nominees, are marked by one check mark in a
column of its own at the start of each row (`build_elections.mark`; the owner,
25 November 2026, in place of the Elected and Nominated chips: draft E of the
mock), Elected or Nominated hidden in it and in its title; the elections page's
lead and the tab's opening sentence say what it means where a card draws one.
The asterisk's title says what it means; on a member's tab `app.js` says its word
and title in the page's language (`electionIncumbent`), the mark's
(`electionMarks`), and every other word the
card writes -- its chips (Tied for the last seat, the margin's Unopposed, Tied and
"over"), its heading and seats, a write-in, the line under the rows and its notes
-- through `electionWords` (the owner, 21 November 2026: "Spanish pages can have
those terms translated"), which finds each by its English, the catalog's, where
`race_card` writes it. The card itself is written in English; an English page's
is the card. preflight's `_election_card_spanish` builds cards that between them
write every word a card can and holds that no English is left on a Spanish one.

A town or ward page has an Elections tab (the owner, 19 November 2026;
`src/pages/town_elections.py`, called once by `build_town_pages.main`): a card
for each year, newest first; in it the general, then each special election,
newest first. A general's races are the town's own count
of every race on its ballot -- the House and Senate from
`collected/election_town_rows_<year>.csv` (the rows the race's count is made of),
Governor, US Senate, Congress, the Council and the county offices from the place
rows of `collected/election_offices_<year>.json` (a recount's column where one is
printed) -- in the ballot's order, a floterial after the town's own district.
The card is the elections page's, in the owner's decisions of 25 November 2026,
which are the site's: the elections page's check mark, in a column of its own,
marks the race's outcome -- `members_elect`'s for the House and Senate, as the
elections page decides it, the offices file's most votes for the rest, shown
only once the election's results are final -- and a special primary's nominee;
a House or Senate incumbent (`build_member_elections.incumbents`, as the
elections page marks them) has the asterisk inside the name's chip, with
"* Incumbent" under each list that shows one; and the margin's sentence names
the winner. The sentence is the whole race's: on a general's card, whose rows are
the town's own count, it opens "The whole race:", and the margin's label, which
beside the town's rows would read as the town's lead, is not drawn; only the House
and Senate have one, as on the elections page. A special carries no town's count on file,
so it shows the district's, says so, and is folded under its heading. The State
Primary is left off (the owner, 19 November 2026: a town shows only its own
counts): `collected/primary_<year>.json` holds no town's count, and the primaries
come back when a reader keeps their per-town rows. A printed place is read to the district table's town by the reader's
spelling, "Ward"/"Wd"/" - Ward", or the unincorporated places' short forms
(`Places.place_of`); a ward page shows the elections of 2022 on, the lines its
districts are drawn on (the elections design's decision 13). A chip links to a
member's page only where that member's own Elections tab carries the same race at
the same count (`member_links`), a winner's where the elections page links it.
The tab adds no file: it is part of each town page. preflight holds the counts
against the files (`_town_elections_counts`), the reading of every printed place
(`_town_elections_places`), the order, the marks and the links
(`_town_elections_order_and_marks`), and the card's mark, asterisk and sentence
(`_town_election_cards`). Municipal contests would be one more kind of
election entry when a source is found; none is drawn until then.

The next state general election's dates -- its primary's filing period, the
primary and the general, those still ahead -- are on every week of the Calendar,
below its schedule (since 25 November 2026, in the place the Calendars and
Journals left), and at the top of the elections page
(`key_dates.election_dates` and `election_dates_html`; the owner, 19 November
2026). Each is a day `key_dates.in_force` (`src/lib/election_law.py`'s, which the primary
reader dates a primary by too) works out from the words of the RSA text
in force on it (RSA 655:14 and 653:8 as 2026, 44 amends them from 1 January 2028;
RSA 653:7), cited to its section and act as the key dates are. The filing period is
a key date of the kind `election`, so the status box's next deadline, which is the
legislature's, never names it.

A member's Elections tab shows the same dates above its newest cycle only for a
member who has filed for the next primary (`build_member_elections.upcoming_for`,
the member file's `up`, for the race filed for): the filing must be on record in
`collected/filings_<year>.json`, whose shape `filings_on_file` gives and which a
later step is to read from the Secretary of State's filing lists. None is on disk,
so today no tab has it; a new member-elect's provisional page is held to the same
(`build_elect_pages`, `build_legislator_pages.upcoming_html`).

The search finds them too (the owner, 16 November 2026). `build_indexes.elect_rows`
gives `find.json` a row of the kind `elect` for each new member-elect with a
provisional page and each former member elected again, named with the
Members-Elect tab's title and the seat they were elected to -- "Rep.-elect
Heather Deiner (D - Hills 25)" -- and leading to their own page. `find.js`
finds and ranks it as a member's row, by the words of the name, the seat and
the county, in the header's box and the home page's alike, and `/search` lists
it under Senators-Elect or Representatives-Elect. A sitting member re-elected,
or elected within their own chamber, keeps their own row. A former member
elected again stands in for their "Former Rep." row, and a sitting member
elected to the other chamber, "Sen.-elect Laura Telerski (D - SD13)" leading
to her House page, for their member's row, the seat they hold among its words:
the row stood in for is carried and is theirs again on the day they take
office, by the reader's clock as well as the build's (`find.js`, `findNow`);
a new member's row becomes a member's from that day with their page, by the
build's day.

## Sponsors before 1999 (13 November 2026)

The bills of 1989-1998 print a sponsor as a surname, sometimes an initial, and
a seat, and the named roll calls this site reads begin in 1999, so a surname
of those years cannot be placed on a person by the votes.
`src/parse/past_roster.py` places it by the General
Court's own sponsor record instead: each bill's stored LSR leads to its sponsor
rows, those to employee numbers, and those to a name in `past_members.json`. A
printed sponsor is placed only where that bill's own rows settle it; a
misprint, an unsettled surname and an unnamed number stay as printed, and the
record keeps the employee number in its own field, with no party, linking a
member only where a later roll call was cast under the number. A line two
numbers fit is told apart by `settle`, and only by the term's own seat list,
`generated/manual_seats.json`, which `src/parse/build_manual_seats.py` reads
from the Manual for the General Court (six editions, 1989 to 1999) and which
holds each row with its edition, its line and its text as printed; where no
one is certain nothing is chosen. `src/parse/past_roll.py` reads the House's
call of the roll as a second source, placing a name on a number only where
exactly one of the term's sponsors fits it, and `src/parse/build_past_roster.py`
writes `generated/past_roster.json`, one row for each person, term and
chamber. The bill index marks a prime sponsor so placed (`sponsor_person`) and
the Sponsor filter keys them on their full name; a row still as printed keeps
the surname and seat. A sponsor placed on a person with a page, by the bill's
own rows or by the record filling a bill, is drawn with the party that page
gives where every record of the person gives that one party
(`build_site_v2.early_party`, the owner's decisions of 15 November 2026): the
labels and chips of their bills of 1999-2026, which `build_bills` draws
before its loop reaches 1989; their ballots; the legislators table's party
(`generated/careers.json`); and the party the general election's returns
print for them in each 1989-1998 term's Manual (`manual_parties`, through
`past_roster.term_seat`), where the line names one party: a line of two
nominations ("d&r") names none. Where any of these gives another party, a
bill takes the party its own term's Manual gives the person, where that line
names one, and none for a term of two nominations or a term the Manual does
not seat them in. Without the Manual's seat list, the one record here of a
party in those years, no 1989-1998 sponsor is given one. The label, the bill
index's `sponsor_party` and the bill's Sponsors list carry it, and
`sponsors.csv` takes it from each bill's page (`build_exports.early_parties`);
the seat is still the one the bill printed, the sponsor files keep the row's
own empty party, and a person with no page keeps no party and no link. The
build says how many people took their page's party and, for everyone the
record shows in more than one, which party each term's bills took and on how
many (`early_party_said`). Granite Record's own ids, `gr-` and a serial,
are for a person the record names and the General Court gives no number
(`src/lib/gr_ids.py`, `generated/gr_ids.json`, issued by
`src/ops/gr_register.py`): kept in a field of their own (`granite_id`), never
in `gc_employee_number`, and never renumbered. preflight holds the two kinds of
identifier apart and the register to growth.

A member's page says the years the record places them in on its "On Record"
line. Before 1999 the named roll calls give none, and two sources do.
`member_links.earlier_terms` takes, by chamber, the 1989-1998 term of every
bill the General Court's sponsor record puts on the member: a printed sponsor
`past_roster.py` placed, in the chamber the bill printed, and a row the record
supplies itself (`past_sponsors.filled`), in the chamber that term's Manual
seats them in where it names that one person without doubt
(`build_site_v2.sponsor_record_chambers`, through `past_roster.term_seat`),
else the row's own, which before 1999 is the member's last. And a term their
bills do not show counts too, in the Manual's chamber, where that term's
Manual seats one of the member's own General Court numbers without doubt
(`build_site_v2.manual_seats`, through `past_roster.term_seat`). A doubtful
seat counts for nothing, and so does one that may be another person's: a full
name another number of the General Court's list shares, a House seat in a
county the member's record never names, a chamber their record has nowhere,
or a term whose bills of theirs print the other chamber. The two together are
published as `past_terms` ({chamber: [term, ...]}) on the member's row of
`legislators.json` or `former.json` and in their own file, which carries the
Manual's terms alone beside them as `manual_terms`, and
`member_links.record_spans` adds each to its chamber's years. The years since
1999 are the terms the member's attendance is counted in, those that run into
each other joined and a term with no roll call shown as a gap (each chamber's
own spans, gaps shown, where the page joins two), and a 1989-1998 term joins
them, or another 1990s term, only where the terms run into each other: a term
the record lacks, before 1999 or after, is shown as a gap, never bridged. `app.js` works the line out the
same way, and `build_legislator_pages.record_spans` says it on the plain page
and in the page's description. The build says how many of the record's
member-terms the Manual seated, and how many rows it seats in another chamber
than their own, whose bill pages still name the row's
(`build_site_v2.sponsor_record_said`); how many pages took how many terms from
it, and how many seats it left out of each kind (`manual_said`); or that no
Manual's seat list was read. So the line's terms before 1999 are the ones the
page's TERM picker offers, with the Manual's (`manual_terms`) added, and
preflight's `_on_record_terms_built` holds every member's file in a built site
to that, on the night's `preflight.py --built`.

## Next session's bill requests (November 2026)

`src/pages/build_lsrs.py` makes the requests term the bill search opens, from
the day after the general election until the requests' bills are introduced
in January (`app.js` `requestsFirst`; since 17 November 2026 not when the new
term's first bills are published, in December: `meta.requests`'
`introduced_in_session` counts the requests introduced on a day of their own
year, which Organization Day's resolutions are not). A
request has a title and a prime sponsor, so the search finds it by the
sponsor's name (prime or co-sponsor; sitting, member-elect or former) and the
Sponsor filter lists each with their party, where the roster or the results
give one. Until the day they take office a member-elect's label, and so the
request's card and the chip on its page, carries their title, "Rep.-elect"
or "Sen.-elect" (`elect_title`, `elect_window`; hyphenated everywhere since
the owner's word of 20 November 2026, the traditional form, where from
16 November the word Elect stood in quotation marks), and from that day the
title of the office they hold, "Rep." or "Sen." (`office_title`,
`took_office`): the "-elect" goes and the title stays, a sitting member
elected to the other chamber drawn as that chamber's member and never under
the House seat they left; the Sponsor filter lists them by name. A prime sponsor is found by every name the site prints for them:
where the card's label or the page it links to gives the name in other words
than the list does, as the search reads words (accents and apostrophes left
out, a full stop no difference, a hyphen a break) -- "Lee C. Nyquist", the
results' spelling, for "Lee Nyquist"; "James Creighton", his page's, for "Jim
Creighton" -- the row carries those spellings as `sponsor_names`
(`with_sponsor_names`), and the search and the Sponsor filter's box, which
reads a typed name by the search's own rule, read them beside `sponsor`
(`app.js`, `sponsorNames`). A sponsor the roster misses is
matched to a winner of the latest general election in the request's own
chamber, and only where certain: a middle initial, a short nickname pair
(`NICKNAMES`), a race under recount, a member changing chambers, and the name
the winner's own member record is under where the owner or the step linked
the winner to it ("Jeffrey Goley" for the ballot's "Jeff Goley"). Two winners
of one name, a tie and the other chamber stay as typed. A constitutional
amendment request, which either chamber may file, is matched by the whole name
alone, where one sitting member, member-elect or winner has it and nobody else. A request whose sponsor is not returning is dropped and its address
forwards to the requests' list, matched by member and never by name: by the
members-elect file's races while it is drawn, by the same races worked out
again from the day after Organization Day, when it retires, while the roster is still the
old term's (`election_races`), and once the roster is the new term's -- by
`site/meta.json`'s newest term, or by the installed roster turned from its
frozen one (`freeze_term.own_roster_terms`) -- by the
roster itself, each member of the old term not on it (`departed`), whom a
request's sponsor is matched to as a sitting member is and drawn by name and
party, never the seat they left; and from the day after Organization Day until
then, the members the build already draws as not returning
(`members.read_switch`), drawn the same way. The night takes the list whole or not at
all (`nightly.take_lsrs`): it keeps the earlier list where the fetch failed,
wrote nothing, or would newly withdraw more than a tenth of the standing
requests (and more than five), a request the docket files as a bill not
counted; and since 20 November 2026 nor is one this step would drop as its
sponsor's not returning (`build_lsrs.unreturned_of`, the same decision, on
`site/`'s roster where the machine has one and otherwise the one production
serves), which the night's line names with its sponsors and which is still
marked withdrawn. A
request's topic comes from its title alone (`src/parse/request_topics.py`: the
topic classifier with the committee left out, learned from every term's official
code with the current term's counted three times, and Miscellaneous below its
threshold, which the Topic filter lists and a card or a request's page does not
print, as for an archived bill's). The model answers in the General Court's own
names and `topic_vocabulary.vocabulary_of` files a request where it files a bill:
the two topics the site splits in two (`topic_model.SPLITS`, 17 November 2026 --
Crimes and Criminal Procedure or Corrections, Real Estate or Personal Property),
which a bill's statutes and title decide, a request's title decides alone; and
Cannabis (`topic_model.cannabis_topic`, 17 November 2026), which a bill's or a
request's title decides whatever name the model or the General Court gave it,
but a constitutional amendment's or a study's.
A request filed as a bill has its bill's topic instead, the General Court's own
code, and its bill's tags (`request_topics.from_bills`, 23 December 2026), from
the site's index of the term, so a guess lasts only until the bill is numbered.
Until then it has the tags its title alone gives by the registry's title rules
(`request_topics.title_tags`, 24 December 2026), which its text later adds to.

The list the night fetches is the General Court's CSV and, after it, each
request the page of every request lists and the CSV does not
(`fetch_lsrs.with_page_rows`; on the night of 23 November 2026 the CSV held
908 and the page listed 1,264). A request on both keeps the CSV's row; one
taken from the page carries `from_page` in `lsrs.json` until the CSV lists it.
The page's rows are used only when as many are read as the page says it lists
(`fetch_lsrs.page_listed`), and on a night they are not, nothing is taken from
it and the ones taken before are kept as they stood, not withdrawn. The night's
line says how many the CSV held, how many the page listed and how many were
taken from it (`nightly.lsrs_listed`).

The CSV names a request's prime sponsor alone, and the page its co-sponsors
too (95 requests on the owner's printout of 23 November 2026; her word of 24
November, "Yes, take them"): a request on both takes the page's co-sponsors,
in the page's order, and nothing else of its row, unless the page names the
CSV's prime sponsor among them. On a night the page says nothing of a request
-- not read, not usable, or not listing it -- it keeps the co-sponsors it had
(`fetch_lsrs.merge`), and the night's line says how many have co-sponsors from
the page. `build_lsrs.rows_from` matches each co-sponsor by the prime
sponsor's rules with no chamber assumed (`co_match`: the whole name, nobody
else of it, in either chamber; else the prime sponsor's rules in the one
chamber that finds the name), since a request is co-sponsored from both
chambers: on the printout 58 of the 345 names were of the other chamber, and
all 345 matched a member's page. A name that matches nobody is kept as
printed.

Each request has a page of its own at its row's `address`, `/request/<number>`
(`src/pages/build_request_pages.py`), until the row carries a `moved_to` --
the bill's page once that bill is introduced or, from the day filing for
the session is complete (`build_lsrs.retire`), its prime sponsor's page, or the
requests' search where the sponsor has none and it was never filed; a withdrawn
request keeps its page -- and the address forwards there. A request stays a
request until it is introduced (the owner, 17 November 2026: requests "do not
become bills until the first session in January when they are introduced"):
filed as a numbered bill it keeps its page and its card, which say the bill
it was filed as ("Filed As", the row's `introduced` and `bill_at`), its page's
Follow now the bill's, where its follow has moved; it reads Introduced, its
rail's last stop reached and dated, and forwards, once the bill's own rail in
the bill search's rows dates its Introduced stop on or before the build's day
(`build_lsrs.introduced_days`: the day the bill's introduction row states,
which a docket's "To Be Introduced" plan does not give). The requests' list in the directory
links each row's number to its `moved_to`, else its `address`
(`build_indexes.request_target`). On a request's page a sitting member keeps
the roster's chip, with the seat they hold, and a new member-elect the chip of
their provisional page; anyone else the row names, a former member elected
again among them, is drawn from the row's own label and party and linked to
their page (`build_request_pages.person_chip`), since their old seat is
someone else's now. A request with co-sponsors opens its Summary, on its page
and its card, with its sponsors as a bill's Summary opens with its own (`app.js`
`renderSponsors`; `build_request_pages.sponsors_section`, the same markup): the
prime sponsor first and labelled, each chamber under its heading where they
are of both, the count under the chips; neither has a Sponsors tab, as a bill
has none since 19 November 2026. A member's Co-sponsored tab in the requests'
term lists the requests that name them (`app.js` `renderMemberRequests`), and
a member the requests name only as a co-sponsor is offered that term too (the
owner, 1 December 2026: "Yes, co-sponsors too"): `meta.requests` carries
`co_by_slug` beside `by_slug` (`build_lsrs.named_counts`), `recordTerms` reads
either, and such a member's page, arriving at its own address in that term,
opens on their Co-sponsored tab (`landingTab`). A new member-elect's
provisional page lists the ones naming them after their own
(`build_legislator_pages.elect_requests_pane`).

A request's card is a bill card drawn from its row (`app.js`, `lsrCardHtml`),
and its page a bill page's head (`build_request_pages.head`). Both draw the
row's own three stops, `rail` (`build_lsrs.rail_stops`: Requested, Filed,
Introduced), with the bill's rail component. The bill it was filed as has the
same three stops on its own page and card until the day it is introduced
(`build_site_v2.filed_rail`), and the chambers' stops from then. Filed is reached once the
request's bill exists, and carries the day the bill was made one where the
bill's record gives it: `made_bill`, the General Court's database's
`Legislation.DateLSRBill` as a day, which the night's `fetch_status_db.py`
reads into `bill_status.json`, `build_data.fill_from_status` puts on the
bill's own term's record in `data/bills.json`, and `build_lsrs.filed_days`
reads off the bill `became_bills` names (the owner's approval of 15 November
2026, as the day the text was published). A bill with no such day leaves
Filed reached and undated, and so does a request whose text the list links
before any bill of it is on file. Requested carries none, since neither the
list nor the General Court's public database gives the day a request was made. Next session's bills reach
`data/bills.json` only once the New term run has turned the installed files,
so no request is Filed by its bill before then, though one whose text the list
links is Filed by that.
The card has no Follow: a request is followed from its page, after Cite, as a
bill is, and from the night it is filed as a bill the page's Follow is the
bill's, where the follow has moved. The email that tells the follower so says
it "has been drafted and filed as HB 45" (`follow_changes.ending`) and, where
the site has read the text, links "View the text" to the page's Bill Text tab
(the ending's `url`, `build_request_pages.text_address`: the page's address
with its pane, which the page's script opens). The page's number marks LSR for the site's term popover
(`components.term_mark`, glossary.json's entry), the mechanism a bill number's
FN uses.

Under its head a request's page hangs a bill page's tab strip, the record's
one (`components.record_tabs`, `recordTabs` in the browser, with which a bill's
page and card and a request's card draw theirs): Summary and Bill Text on
every request, then Sponsors and History where it has them. Its Summary ends
with About Requests, what a request is (`build_request_pages.explain`), and an
opened card's Summary says the same in the same words (`app.js` `lsrAbout`), so
that a card visibly opens. Its Bill Text tab, second and keyed 6 as a bill's,
is on every request's page and card (the owner, 17 November 2026), and until
the text is read its count is "(0)" -- the text "0", which the strip draws
where the number 0 draws nothing (`build_request_pages.text_count`) -- and it
says what the row says of the text (`build_request_pages.text_note`, `app.js`
`lsrTextNote`): not public yet while the request is drafted,
and public once it is filed as a numbered bill; or withdrawn before it was
filed; and, filed, that its text is public and is added once this site has
read it, with the General Court's own copy linked. The night fetches each text the
request list links, a web page (a PDF too, if one is linked), kept where it
prints that request's number, and reads it with `bill_page`, as every bill's page
(`python3 src/fetch/gc_web/fetch_lsrs.py --texts` and `--read-texts`;
`nightly.take_lsr_texts`) into
`archive/lsr_text/`, which the kit carries; from then the tab, its count
"(1)", holds what was read, said to be
read by machine, and that copy linked (`build_lsrs.request_text`, the one reader;
`build_request_pages.text_pane`, `app.js` `lsrTextPane`, which fetches the
text from the request's file in the data API, `api/requests/<year>/<number>.json`,
whose `text` and `text_pdf` the rows file leaves out). The page is built with
every pane on it, so it reads with no script: the strip is hidden and each pane
stands under its own heading.

## Town websites and staff (November 2026)

A town's website comes from two directories that are not told when a town
moves. `corrections/town_websites.json`, the person's hand file, names the
current address, and `src/towns/town_websites.py` is its one reader: for a town
named there the fetcher asks that address and no other, the parsers read that
site's saved pages for it, and the town page links it and not the directories'.
An entry may carry the town's select board, used in place of NHDOT's even where
the town's page fails the current-and-whole rule (lending no directory
contact), and its contact e-mail. A CivicPlus "Contact Us" block is read card
by card (`parse_town_sites.contact_cards`: the name, then the title; the
office's own card and anyone "Vacant" skipped). For a town named in the hand
file, and only for one, the staff list on the page its board is read from
replaces NHDOT's staff rows on its page, where that page does not date itself
before the March 2026 town meeting (`town_boards.build`; drawn by
`build_town_pages.officials_sections`), saying the page and the day. Tried on
every town whose board page had a staff list, it put the few names a card
gives in place of NHDOT's rows on 25 town pages and lost NHDOT's phone
numbers, e-mail addresses, road agents and public works directors; for a town
that has moved, NHDOT's rows name the old administrator (`town_boards.py` says
so where it decides).

## The run's own files (13 November 2026)

GitHub names a run's page, its step outputs and what a step leaves for the next
(`GITHUB_STEP_SUMMARY`, `GITHUB_OUTPUT`, `GITHUB_ENV`, `GITHUB_PATH`,
`GITHUB_STATE`), and the night runs preflight inside one of its steps, so a
fixture that drove a writer without a file of its own wrote onto the real
run. preflight's `_not_the_runs` takes these out of the checks' environment
before any check runs (`RUNNER_FILES`), and `_preflight_writes_no_run_page`
shows the writers reach them when named and nothing when not.

## The patch notes (13 November 2026)

A night started by hand has a Notes box, and its step "The patch notes"
(`nightly.yml`, run only on a night started by hand: not on a scheduled night,
nor on one the night's timer starts, which ticks `timer`) writes them to the
run's page with the commits merged since the live site's own, taken from its
`build.json`, first parent only, each subject with its `&`, `<` and `>`
escaped, and a link to every change. The box reaches the step in an
environment entry and never into script text, and the step never fails the
night; `_workflows_patch_notes` holds both. CONTRIBUTING.md says how to use it.

## By the Numbers (13 November 2026)

`src/pages/learn_numbers.py` makes each chart's margins from its labels'
measured width rather than a fixed figure, and a number table fills its column
with heads that wrap between words only. The flow diagram's minimum width and
the tables' scroll cue apply on a phone only, and so does a table's sticky
first column, on every figures table but the flow diagram's (`.l-twin`), whose
first column is wider than a phone's box; the page's print rules stop
clipping. A scatter chart sets each committee it names beside its point, or,
where the name fits neither side, on a free line above or below it, never
across its own point; committees tied on a rate are drawn in name order, and
of two named at one rate the right-hand one is labelled first, so a chart
comes out the same on every build. preflight holds the label extents and the
CSS rules.

## The other offices' successors (23 October 2026)

The Governor, the Council, Congress and the rest of `corrections/officials.json`
are the person's, and their successors are too: any record may carry one
under `elect`, with the day they take office, and from that day, by the
build's own day, every page draws the successor as the holder, so nobody edits
the file on the day (`corrections/README.md` gives the shape). Every reader of
the file -- the Officials page, the town pages and `places.json`, the district
map and `officers.py` -- reads it through one function,
`build_members_elect.read_officials`, so no two pages can differ about who
holds an office; preflight's `_officials_one_reader` reads the code for it,
and `_officials_successor` holds the switch on a made-up file. Until that day
the Officials overview draws a successor under the holder as "<office>-elect;
takes office <day>", and a holder whose `reelected` names them as re-elected,
from one reading of the record, `officials_overview.office_facts`. A town's
page says the same of the Council, the US House, the US Senate and the
Governor, on its Representatives tab: `build_town_pages.office_block` asks the
overview's own function, `officials_overview.office_next`, and sets "Re-elected
<day>" under the holder and the overview's own row under them, which carries
`data-until` and is gone on the day the successor takes office, as the
overview's is (27 November 2026; `_town_page_says_who_is_next` holds the page
to the overview). (The header's town panel said it too, from a fourth item on
each office in `places.json`, from 21 November 2026 until choosing a town came
to lead to the town's own page, the owner's word of 25 November; the panel is
the town picker alone now, and `places.json`'s offices are the Council's and
the US House's as they were, `build_town_pages.district_offices`.) The day is never
worked out: nothing on this disk states it for every office. From a week after
a general election, a `_checked` dated before that week was out is one of
preflight's reminders, `_officials_rechecked`. The home page's old "Who holds
office" block, from `corrections/status/officials.txt`, a second copy of the
Governor and the Council that was never filled in, was retired the same day.

## One model of people, offices, terms, districts and elections (16 November 2026)

The build's last step, `src/parse/build_entities.py`, writes `data/entities/`
(the build's data folder, never `site/`: nothing of it is published): a file a
kind of record -- people, offices, districts, places, terms, tenures, contests
and candidacies -- the layouts of the two files whose arrangement is in no
record (the officials' hand file, the members-elect's list of result
addresses), and a manifest of what it read, each file's sha256, what it could
not give back and where the files disagree. It reads `site/data/people.json`,
`generated/careers.json`, the roster, `corrections/officials.json` (through
its one reader, `read_officials`, on a day before every successor's, so that
it holds each one), `site/officers.json`, `site/members_elect.json` where it is on disk,
`site/seat_switch.json` where it is on disk (who sits now, by `who_sat`'s one
rule: each person's `sits_now`, of which `people.json`'s `sitting` is the view;
a person's, since the new term's seats are no record of the model until the
roster turns, while a tenure's `sitting` stays the roster's seat),
`records/districts/` and, only to compare, the Secretary of State's county
roster. The shapes, the rules a model holds to and the views that give the
files back are `src/lib/entities.py`'s, and name nothing of New Hampshire:
its offices with their articles of the Constitution, the House's multi-seat
and floterial districts and the eras of districts are values in
`src/lib/state_settings.json`.

Nothing reads it yet (the design's phase A, approved 16 November 2026).
preflight holds that each of those files is a view of it, byte for byte but
for the line ends a machine writes: on the built site
(`_entities_give_back_today`, which also fails a model built from files that
have changed since), and in a bare clone on the tracked files and a made-up
tree (`_entities_give_back_the_tracked_files`, `_entities_round_trip`), so
that a reader moved onto it later cannot change the site. careers.json's
ballot counts are the one thing it does not give back: they are the roll
calls'. A person's id is the General Court's number where it gives one, a
`gr-` id only where the register issued one for that very place
(`python3 src/ops/gr_register.py --offices`, a person's run, which offers none to a holder the
model links, by the rule or by the owner, and holds back a name two places share), and none for
a member-elect until the General Court numbers
them; a date only where a record states one; a holder of a hand-file office
is linked to a person by the file's own `member` entry, by the owner's hand
file of links or by the rule below, never by a name alone.
Party and seat are a tenure's, and a primary's: two parties' primaries for one
office on one day are two contests, so a primary contest carries its party as
printed with its letters, and its id says it in the stage's word
(`2024-09-10.primary-r.us-house.1`, as the State Primary readers id their races;
`entities.contest_id`'s `party`); a general names none (19 November 2026,
`_entity_primary_party`). A party is kept as its file prints it and read,
into the letters it stands for (`parties`: "R/D" is R and D), by the one table
of parties in `src/lib/state_settings.json` ("parties": each party's letter,
the site's words for it, every form the files print it in, and the colours
`app.css` draws it in); a form the table does not know is listed in the
manifest, never guessed. The copies of that table in the code -- 26 on 16
November, in Python, the pages' scripts, the follow emails, the translations
and the stylesheets -- move onto it a reader at a time: a reader that has reads
the table's own view of it (`state_settings.party_words`, `party_lookup`, and
for the three first-letter rules `party_initials`, the letters the table has a
word for; `_party_readers_read_the_table` lists them), and `_party_copies_agree`
holds each copy still in the code to it, listing the four places they differ
today (the elections' bar and the emails give X other words and the elections'
bar another ink). A district is one id with its era
in it (`house:2022:belknap-8`), and its record carries every spelling the files
use as a key -- the results' `H|Belknap|8`, the map's `BE8`, the roster's
`Belk 8`, the General Court's county code with the number `01-8` (the settings'
`county_numbers`, Counties.txt's), a page address's `belk-8` -- beside its name
and its id's own part, so that any of them, as a file prints it (`Belk. 8`,
`Carr 07`), resolves in an era to the one id (`entities.district_index`). The
table is built once, by `entities.district_table`, from the lists of each era,
and both its writers read it: the model, and `site/districts.json`, which
`parse_districts.combine` writes as the table's view of the newest era
(`entities.view_districts`; `_districts_json_is_the_tables_view` holds it to
what the lists read plainly gave, byte for byte). The
step reads every district the files the site prints districts from spell
(`build_entities.PRINTED`: the rosters, the members-elect, the town table and
search, the district map, each election's results, the bills' sponsors), each
in the era of the term it is printed for -- the town search's members, who sit
now, at the seat their label names, of the kind its own form says
(`entities.label_kinds`: `SD8` is the Senate's), in the era of the term they
sit in, and never at their page's address, which a member elected to another
seat keeps until the roster turns -- and its manifest's `districts` says
what resolves to nothing and where a file and the table disagree (seats, the
floterial mark, a place, a race's towns, one record naming two districts); a
seat of a term whose districts the table does not hold is counted, never read
as today's of that number. The table has two eras (the settings'
`district_eras`): today's, from `records/districts/*.txt`, filling the terms
from 2023-2024; and the 2012 lines, filling 2013-2014 to 2021-2022, of which no
table is on file, so its House and Senate districts are as the 2016, 2018 and
2020 results lay them out (`parse_districts.results_lists`; they agree in all
three years, and the era is left out, and said, where one does not), a place
those files print otherwise read under the lists' name (the era's `printed`).
`_district_era_2012` holds the era to the three files race by race. A former
member's one district is read in their last term's era where that is today's
or every term they served is of it. On the files of 19 November: 24,554
spellings in 14 files, 21,026 resolved, 3,528 of a term whose districts the
table does not hold, none unresolved and no disagreement
(`_districts_printed_today`). Where the hand file and the county roster name
different holders of one seat -- on 16 November the Hillsborough sheriff and
the Strafford commissioner of district 1, each a vacancy filled since the
roster's day -- the seat has two tenures, and the manifest lists the
difference. Measured on the files of 7 November: 10,084 records, about 2.2 MB,
built in under half a second, the same bytes under two hash seeds.

The seat a member held in a term is a tenure too, where the term's bills print
it (18 November 2026, the design's step 5). careers.json gives no district for
any term, and the roster only today's, so the model reads `text_sponsors.json`'s
sponsor lines (`entities.printed_tenures`): one tenure a member, seat and term,
or a seat and term where a line was placed on no one, holding the seat as the
lines print it and every name they print it under, with the person by member id
and, in an era of districts on file, the district (`_entities_printed_seats`).
On the files of 18 November: 6,151 such tenures, 5,050 of them a member's,
every one of 2023-2024 resolved to its district; the model's files grow from
2.3 to 3.8 MB, and every file still comes back.

Its first readers (the design's phase B, one a commit, each proven to leave the
site byte for byte as it was) read these tenures through `entities`, from the
file the model is built from, because the step that writes `data/entities/`
runs last: `build_members_elect.seat_history`, the seats a member-elect's
history is matched against (`_seat_history_reads_the_model`), and
`build_site_v2.printed_record`, `term_seats`' first source for the seat of the
term a session day names a member by (`_printed_record_reads_the_model`).
`term_seats`' second source, a member's ballots in their last term, is not a
tenure of the model and stays where it is. A seat from either source is named
only where it is a district of the lines the term sat on (the district table,
`seat_of_the_lines`; 2013-2014 on), else the member is named alone: Carlos E.
Gonzalez's 2015-2016 days named the Hills 48 of 2001-2002
(`_term_seats_of_the_terms_lines`, and `_term_seats_built_of_their_lines` on
the built `data/floor_record.json`).
`_entities_step_in_the_plan` lets the readers it lists (`SEAT_READERS`) import
the shapes' module, and nothing names the folder.

The step stops only where a file it needs is missing or will not read:
`check_site` fails a night on any step that failed, optional or not, and no page
reads the model. What it cannot place or hold -- a member who moved chamber within
a term under two numbers careers.json joins, where neither number holds another
term alone to say which chamber was its own, a roster id no person holds, a
chair's office the settings do not list, a successor in a place of the hand file
no rule knows -- it says on its log and in the manifest, and keeps where it can;
a rule the model breaks goes into the manifest's problems, and
`_entities_give_back_today` fails the night's check on it, which holds the night
for a person.

### The officials, linked to the record (16 November 2026)

A holder of an office the legislature does not fill is often a person of its
record: a former representative who became a county commissioner, a senator
who went to Congress. The model links them where it is certain, by the rule of
`src/parse/office_links.py` (the design study "officials-links" and the owner's
answers of 16 November 2026): exactly one person of the whole record answers to
the name, by the same first name -- the record's people, the 526 members of
1989-1998 with no page and the members-elect not yet numbered all count, so a
namesake anywhere refuses the link; no Jr. or Sr. on one side only; no two
middle initials that differ (a missing one blocks nothing, and an agreeing one
is for checking only, never evidence, and never shown); one more agreement, the
town of residence, the office's area or the same single party; nothing that
differs; no seat in a term the office was held that the state's
`seat_incompatible` setting forbids (New Hampshire's is Pt. 2, Art. 95); and an
official file, never NHPR's results, which the model does not read. The rule
names nothing of the state. `build_entities.py` is New Hampshire's side of it:
the pool of people and what the files say of each (`link_pool`: every
spelling, the member table's middle names and the city of an address that is
not the State House's, the Manual's returns of 1989-1999, the parties,
counties and terms), the holders and their areas on the map of the term held
(`link_holders`), and the owner's hand file of links,
`corrections/officials_links.json`, read when it is there (`read_owner_links`)
and said when it is not, whose word is taken over the rule's. A link is the
tenure's `person` and its `link`, which says by whom and, for the rule, each
piece of evidence in words; a member of 1989-1998 with no page is a person of
the model under the General Court's number, in no view of today's files, so a
link to one is kept until their page exists. What the rule cannot settle is
the owner's list, in the manifest's `links` and printed by
`python3 src/parse/build_entities.py --check --links`: a short form (Joe for
Joseph, Chris for Christopher), two people answering, a difference, a lone Jr.,
a seat the office forbids, too little evidence, two middle initials. Without
every file of the pool nobody is linked by the rule, and the step says so. Town
offices are not linked: the model holds none, and the owner's answer is none
until a town page shows them.

A short form the owner confirms gives the person that form of their name
(`name_forms` on the person, with the entry that confirmed it), and
`entities.view_names` gives what the search index and the pages will take from
it: the name shown, `Joseph "Joe" Pitre`, and the words that find them by every
form. Nothing reads it yet. On the files of 16 November: 180 holders, 24 linked
by the rule and one by the hand file's `member` entry, 10 on the owner's list;
2.0 seconds to build the model with them.

preflight holds the rule to fixtures that stand for good (`_entity_link_rule`:
the two Patrick Longs of Manchester never join, nor Benjamin S. and Benjamin T.
Bartlett, nor Tom and Thomas Stewart, nor Rich and Richard Green; Joseph D.
Kenney, councilor for District 1, links to Rep. and Sen. Joseph D. Kenney of
Wakefield), runs the step with and without the owner's file on a made-up tree
(`_entity_links_on_a_tree`), checks the setting against Art. 95's words
(`_entity_seat_rule_setting`), and on the night works every link out again on
that day's files (`_entity_links_hold`): it fails when the person is no longer
the only one who answers, when a piece of evidence reads otherwise, when a seat
the office forbids is on the record, when the owner's file says the holder is
someone else or no one, and when the holder's file is not an official one.

### Who held the statewide and federal seats, 1989-2026 (21 November 2026)

`generated/office_holders.json` says who held the Governor's office, each
Executive Council district, the two United States Senate seats and the two
congressional districts in each term, with party; `src/parse/build_office_holders.py`
writes it whole, by a person's run (`--apply`; without it, the table and a
diff), and nothing reads it yet: it is the base for the Governor's and the
Council's pages. A row is one holder of one seat in one term, with `basis`
(sitting, elected, or both), its sources (file and line, or sheet and row, the
words as printed, how they were read), and a day only where a source prints one.

1989-2000 come from the six Manuals on disk, read side by side: the State
Government section's sitting Governor and Council, the general election's
summary (the most votes, held to the printed total, or elected where the lead is
more than the votes the summary gives no one), the page of the congressional
delegation, and the list of senators. The two Senate seats are told apart by
what the editions print (Smith sworn in on Humphrey's resignation; Rudman's
1980-1993 and Gregg's 1993 on), and an election's seat by its six-year cycle.
A name is one two printings agree on; the OCR's garbles give way to the form
printed in other terms; a party printed for two nominations gives none. 2017-2026
come from the Secretary of State's results (`collected/election_offices_<year>.json`)
with `corrections/officials.json` as the second source of the sitting holders,
and the winners of 2026 as pending rows. 2001-2016 are gaps (no Manual of those
years on disk; the results begin with 2016), listed in the file with the editions
that would fill them, as are 2019-2020's first congressional district (no 2018
results for it) and the Senate seat elected in 2014.

preflight holds the readers to lines the Manuals print (`_office_holders_readers`),
the committed file to its rules with each fault planted (`_office_holders_file`:
every row sourced, no seat held twice at once, the rows of 2017 on rebuilt from
the results and the owner's file, which must agree), and, where the Manuals'
text is on the disk, the file to a rebuild byte for byte (`_office_holders_rebuilt`).

## The data API's records, a file each (16 November 2026)

`src/pages/api_records.py`, which `build_exports.py` calls once its CSVs and
bill files are written, publishes `site/api/`: a file of rows for each term's
bills (`/api/bills/<term>/index.json`) and roll calls
(`/api/rollcalls/<term>.json`), and a file a record for the sitting term's
bills and roll calls, for everyone `people.json` holds, for the bill requests
the site lists and for every chapter of the statutes, with `/api/index.json`
saying what each file holds. A bill's file is its row, every stable field of
the record its page carries -- handed over by `bill_files` in the pass that
writes the bill files -- and the text of every version its Bill Text tab
shows, from the same files the tab reads (the versions
`build_bill_versions.py` writes, else the record's own printing); every
term's texts are also in `/data/bill-texts-<term>.jsonl.gz`, a line a bill,
beside the bill files, which stay as they were. A bill whose text the site
does not hold says so (`text_on_file`), and none is fetched. A chapter's file
carries each section's heading, its text a paragraph a line and its source
note as the chapter's page shows them, read through `build_rsa` from the same
table, with the day the table was taken, the latest year of laws it holds and
the official page, and the session laws that changed each section with the
bill each was and the day it took effect (`build_rsa.note_days`).

Every file says `"format": 1` and holds only the fields
`api_schema.API_RESOURCES` marks stable, which `schema.json` carries under
`x-api-records`; a file that would carry another stops the step. The roll
calls, ballots, seats and sponsorships are read back out of the CSVs just
written, so a file cannot disagree with a download. The sitting term is the
newest term the bill index holds and the requests' year is `meta.json`'s, so
the turn to 2027-2028 moves the files a record to the new term's bills by
itself, and the folder is the step's alone: a file it did not write tonight is
taken away. On the record of 7 November with the live list of requests,
measured: 7,558 files under `/api/` and 19 text files under `/data/`, so the
deploy stays near 66,000 of the 100,000 Cloudflare Pages takes; a file for
every bill of every term would not fit. `/api/live/`, `/api/report` and
`/api/follow/` stay the Functions'; `_headers` lets another origin read the
records' folders one by one and none of the Functions'.

The change feed, `/api/changes/<date>.json`, lists for each of the last
eight nights the records whose promised fields changed and those gone, by a
hash of each record's file: a bill's for every term, so a correction to an
old bill is listed; a roll call's row, and its ballots while its term sits,
so the turn of a term lists nothing for losing them; a chapter's less the
day its text was taken. The hashes travel as the first-seen ledger does: the
build reads `archive/api-hashes.json` and leaves `archive/api-hashes.next.json`,
and the night keeps it only where it writes the census -- a build the gates
accept, or a New term run's once its deploy has landed, for which `site-up`
carries it with the site -- and a dry run never sends it (`cloud.DRY_NEVER`).
A second build of one date lists what the first did and what changed since;
with no hashes a night lists nothing, never every record, and the build says
so.

## The bill index's sponsors

A row's `sponsor` is the prime sponsor and `cosp` the co-sponsors, by the
same `person_name` spelling (only where a bill has any). The bill search's
Sponsor filter matches either, and with a sponsor chosen lists their own
bills, then the bills they co-sponsored (`_sponsor_prime_first`).

In a term the filter lists the term's members to choose from (app.js
`spPicker`, the owner, 19 November 2026): the House and then the Senate,
each by surname, each member as their chip with the count of their bills,
which is the count of the list the filter then gives. Who they are is
`site/sponsors/<term>.json`, which `sponsor_roster.py` writes for
`build_site_v2`: `build_bills` fills it (`people`) with everyone each term's
rows name, keyed as the rows key them (`sp_key` is app.js's `spKey`), and
for the term the sitting roster describes `add_sitting` adds every sitting
member and every member who served in it and has left (marked `f`, drawn
"Former Rep."), with their district's towns for the box to find them by.
The page fetches the file the first time the group is open in a term; until
then, or with none, it lists the people the term's rows name
(`_sponsor_roster_file`, `_sponsor_picker_lists_the_term`).

Every filter in use is also a pill above the results (app.js
`filterBarHtml`, the owner, 19 November 2026), each with an × that takes
that one off, and Clear all for two or more; the address follows, through
`render` and `addressList` as for any filter. A filter kept into a term it
matches nothing in stays and is drawn dashed, and where filters that each
list something list nothing together, each whose removal alone would list
bills again is outlined with that count on its hover. `FBAR_PLACE`
"facets" puts the bar at the top of the panel instead
(`_filters_in_use_bar`).

## Known rough edges

Each is described where it belongs; this is the list in one place.

- `build_bills` is the longest function in `build_site_v2.py`, 326 lines on
  23 November 2026 (1,028 before its steps were lifted out, 500 on 20
  November), and `main` is 120 (847, then 544). What is left of
  `build_bills` is its parameters' documentation, the counters and lookups
  its loop reads, each with the comment that says why, and the loop's
  sequence of named steps, where the checks read four things in its own
  body: `own`, the `live` its index row is given, the `term_over` of its
  disposition and the pools `mover_pool` is handed. Item 5 says why length
  is a hazard there.
- The long functions outside `build_site_v2.py` had their steps lifted
  out the same way on 20 November 2026 (lines before and after):
  `build_data.main` 1,569 and 430, `narrative.build` 1,270 and 179,
  `build_pages.main` 854 and 52, `build_feeds.main` 845 and 626,
  `build_committees.main` 677 and 520. What is left of `build_data.main`
  is the order two checks read off its source (the database's measures,
  the journals', the flags and whole titles, then `bills.json`), the two
  fills that bind a name only where their file exists, and the frozen
  term's run; of `narrative.build`, the record's own dict, field by field;
  of the feeds' and committees' `main`, the parts that share twenty-odd
  names of the function's state, where a lift would be a function of 20
  to 30 parameters and the next cut is a design one. The story's loop in
  `narrative.story_of_events` is one statement of 374 lines, and
  `narrative.describe` (579) a dispatch whose every branch returns, so
  neither can be cut by a lift. `build_pages.officials_pages` (534) is
  mostly the Officials page's own nested functions, which a lift would
  have to hand back as closures.
- Five tools carry `--manifest default="verification_manifest.csv"`:
  `align_all`, `apply_markers`, `probe_alignment`, `transcribe_and_align`,
  `verify_batch`. Each opens whatever `--manifest` names, so run with no
  flag they open that exact file: real coupling rather than a stale pointer
  (`score_alignment` was retired on 6 October 2026, and
  `fetch_testimony`, which declared the flag and never read it, on
  7 October). `ground_truth.py` is another reader, falling
  back to the literal name when the flag is absent, and `preflight` opens it
  too. `build_proceedings.py` is the one that has moved -- it globs every
  `verification_manifest*.csv` rather than naming one -- and its own docstring
  says the intermediate goes away once every reader has followed. These
  defaults are the readers that have not.
- **`python3 src/hearings/build_manifest.py --keep-marks` is not vestigial; its help text is.** Every manifest this
  writes carries `observed_start` and `observed_end` -- all nineteen on disk
  have both columns, and `verification_manifest.csv` has 35 rows filled, put
  there from `review/ground_truth.csv`, which outranks anything in an old manifest
  (in `build_manifest.main`). The other eighteen carry the columns empty,
  because every mark names a current-term video. A flagless rebuild also falls
  back to the file it is about to overwrite, which is what makes forgetting the
  flag harmless, so what the flag is actually for is reading marks out of some
  *other* file. The help still says they "are lost on every rebuild" without
  it; that is the sentence to fix.
- Item 6's primitive was never written -- `find_in_transcript` appears nowhere
  but in the paragraph proposing it, so every other matcher still builds its
  own window.
- The site stores one party per person, not per term, and a comment in
  `resolve_members.py` still says 675; both are under *Members the record
  cannot name*.

## What scales

The things that scale already: the marker method (per recording, cached, one
second at the median), the bulk-file pipeline, the narrative rules. The things
that do not: per-bill text fetches, and any tool that assumes one term.

---

## A note on method

Most of what worked here came from one habit: read the artefact before
modelling it, and measure against something you did not generate. The marker
parser scored one second because every phrasing in it was read out of a real
transcript and it was scored against hand-marked times before it touched the
site. The clustering model it replaced was built before anyone read a
transcript, and its tolerances were asserted before anything measured them --
`probe_alignment.py` scored it at 1m 27s on 5 September, four days before the
site went live. They turned out to be honest, but that was luck.

The mistakes that repeated -- the floor split, the window-start time, the
silent overwrite -- repeated because the same shape of code was written in
several places rather than once. Consolidation is not tidiness here. It is the
difference between a bug fixed five times and a bug fixed once.
