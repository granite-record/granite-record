#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-05.114
"""
Run the whole pipeline in the right order.

    python3 build_all.py                    # everything, the video index too
                                            #   when secrets.json holds a key
    python3 build_all.py --local            # no network at all, rebuild from files
    python3 build_all.py --dry-run          # print the plan and stop
    python3 build_all.py --local --cold     # read no cache: every step works out
                                            #   everything afresh (the New term
                                            #   run's build; build_cache.py)
    python3 build_all.py --local --no-record  # record nothing of what each step
                                            #   reads and writes (build_io.py), to
                                            #   show the record changes nothing
    python3 build_all.py --front-end        # a change to app.css, components.js,
                                            #   app.js or find.js alone, into the site
                                            #   the last full build made, in seconds
                                            #   (front_end.py)

The video index is the one step here that needs a credential, and it reads it
out of secrets.json like everything else that needs one. `publish YOURKEY`
still works -- that argument is what tells publish.bat to do a full rebuild
rather than a local one -- but the key itself is no longer carried on a
command line, and --key is accepted and ignored.

The order is not obvious and getting it wrong has caused real bugs: narratives
must exist before the site build reads them, districts before the data build
checks them, and build_data runs TWICE -- once to produce the roster that
resolve_members needs, then again to pick up the names and titles it found.
The second run is skipped when no network step ran between the two (--local,
and every night on GitHub's machine): build_data reads nothing it writes, so
with nothing fetched in between it would write the same files again.

Nothing here is clever. It runs the steps, stops at the first genuine failure,
skips steps whose inputs are missing rather than crashing on them, and writes a
record of what ran to site/build.json so the site can say how fresh it is.

THE BUILD'S ONE TERM (16 November 2026, the refactor's build design, step
S1). The term the build is of is worked out once, as the plan is made, from
the installed files (terms.decide), and handed to every step as
GRANITE_TERM (settle_term); site/build.json records it beside the term the
build's day falls in and the newest the bill index holds (term_record). A
term the environment states and the files contradict stops the build before
its first step; the three readings parting is said, as the turn where it is
the turn, and never stops one.

WHAT EACH STEP READ AND WROTE (16 November 2026, the refactor's build design,
step S2). Every step is handed a folder of its own in GRANITE_BUILD_IO, and
each of its processes records there what it read, wrote, removed, listed,
looked for, connected to and started, and whether it asked the day and which
GRANITE_ and GITHUB_ settings it read (build_io.py). After the step the
records are joined; after the build the whole of it goes to
logs/build-io.json.gz, and site/build.json's "io" carries the counts, the
log's sha256 and what the record says against the plan: a declared need not
read, a declared output not written, a file read before a later step writes
it, and a file two steps write -- each a line of the log, none a stop.
--no-record records nothing, for the build that shows the record changes
nothing.

THE SHADOW KEYS (16 November 2026, the refactor's build design, step S3).
After each step the design names as cacheable (shadow_keys.STEPS), the key a
cache would give each finished term's part of it, and the step whole, is
worked out from the step's record with a hash of what it made
(shadow_keys.py says of what). This build's go to logs/shadow-keys.json.gz;
the last real night's, which the night keeps (archive/shadow-keys.json.gz),
are compared with them, and the output and site/build.json's "shadow_keys"
say which units would have been taken from a cache, which rebuilt and why,
and any key that repeated with another output. Nothing is taken from any
cache; --no-record works out no key.

Transcription is excluded by default: it is per-video and slow even with
captions. Run transcribe_and_align.py separately, then rebuild.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import build_cache
import build_date
import build_inputs
import build_io
import shadow_keys
import proceedings
import terms
import child
from datetime import datetime


BUILD_LOCK = Path(".build.lock")
# A build touches its lock every half minute. A lock older than this belonged
# to a build that was killed, and is taken rather than obeyed -- otherwise one
# interrupted build stops every later one until somebody deletes a file.
STALE_AFTER = 180

# OUTPUTS A BUILD READS BEFORE IT REWRITES THEM (25 September 2026), with what
# must be on disk for each to matter and what goes wrong without it. On the
# laptop each is simply the last build's copy. The nightly's machine starts
# empty and is given them in its kit (cloud.py, cloud_kit.json), and a missing
# one does not stop any step: text_sponsors.json absent, build_data labels
# 174,588 ballots with the seat today's roster holds and exits 0. So where the
# kit is in use a missing one stops the build before its first step, and
# elsewhere it is named and the build goes on -- which is how the very first
# build on a machine could ever happen at all. preflight holds this list and
# the kit's to each other.
CARRIED = [
    ("text_sponsors.json", "legislation",
     "build_data.py labels each ballot with the seat that term's bills print, "
     "from this, before text_sponsors.py rewrites it; without it 174,588 "
     "ballots take the seat today's roster holds"),
    ("archive_text.json", "legislation",
     "topic_model.py reads it before archive_text.py rewrites it"),
    ("narratives.json", "Docket.txt",
     "narrative.py and narrate_archive.py merge into it rather than rebuild it"),
    ("verification_manifest.csv", "Docket.txt",
     "build_manifest.py carries the hand-marked times forward from it"),
    ("proceedings.csv", "verification_manifest.csv",
     "build_proceedings.py refuses to lose a fifth of it; without it that "
     "guard compares with nothing"),
    ("candidate_segments.json", "work",
     "the boundaries chairs stated, read off captions that are not all here"),
    ("caption_spans.json", "work",
     "where each recording's captions stop; without it no time read off "
     "captions can be checked for a track that runs an hour late"),
]

# Written by cloud.py kit-down: this folder was filled from the kit, so the
# kit's contract holds -- every carried output must have arrived.
KIT_RECORD = Path("archive/cloud/kit-down.json")


def kit_build():
    """Whether this is a build from the nightly's kit rather than the laptop's
    own disk: cloud.py kit-down filled the folder, or GitHub's runner is
    running it (GITHUB_ACTIONS is set on every one of its machines)."""
    return KIT_RECORD.exists() or os.environ.get("GITHUB_ACTIONS") == "true"


def carried_problems():
    """(strict, missing, unreadable): the carried outputs that are not here
    and ought to be, [(path, why)], and the JSON ones that are here and will
    not parse, [(path, error)].

    Unreadable is worse than missing, and stops a build anywhere. The step
    that reads one treats it as empty and writes back only what it made:
    segment_markers, reading a few recordings on the nightly's machine, would
    leave candidate_segments.json holding those few and nothing any earlier
    reading found. Parsing all five takes about three seconds.
    """
    strict = kit_build()
    missing = [(p, why) for p, source, why in CARRIED
               if not Path(p).exists() and (strict or Path(source).exists())]
    unreadable = []
    for p, _, _ in CARRIED:
        if p.endswith(".json") and Path(p).exists():
            try:
                with open(p, encoding="utf-8") as fh:
                    json.load(fh)
            except (ValueError, OSError) as e:
                unreadable.append((p, str(e)[:120]))
    return strict, missing, unreadable


def captions_elsewhere(work="work"):
    """Why the caption files are not all on this machine, or "".

    segment_markers.py reads every caption file there is, merges what it reads
    into candidate_segments.json recording by recording, and writes
    caption_spans.json from the same files. The kit carries both to the
    nightly's machine -- the night's own files since 10 October 2026 -- which
    holds none of the 20 GB of captions: only, some nights, the few that
    livestreams.py fetched, which `livestreams.py --markers` reads on its own,
    behind the timestamp probe's guard. There this step would read nothing
    and still rewrite both, and CLAUDE.md wants no timestamp to move without
    being scored first. So where most of the caption files are missing it
    does not run, and the log says why.
    """
    import caption_span
    spans = caption_span.load_summary()
    w = Path(work)
    if spans:
        listed = {v: e.get("files") or {} for v, e in spans.items()
                  if isinstance(e, dict) and e.get("files")}
        here = sum(1 for v, files in listed.items()
                   if any((w / v / n).exists() for n in files))
        # Half, not all: the laptop that deleted a few caption files still
        # holds the captions; the nightly's machine holds none of them, or
        # only the night's newest few.
        if here < len(listed) / 2:
            return (f"{caption_span.SUMMARY} lists {len(listed):,} recordings "
                    f"with caption files and {here:,} of them are on this "
                    "machine; the chair's boundaries stay as the kit brought them "
                    "in candidate_segments.json")
        return ""
    if not w.is_dir():
        return ""
    from segment_markers import WORK_FILES
    if any((d / n).exists() for d in w.iterdir() if d.is_dir() for n in WORK_FILES):
        return ""
    return (f"no caption file under {work}/ at all; the chair's boundaries stay "
            "as the kit brought them in candidate_segments.json")


class building:
    """One build at a time. `with building(): ...`

    TWO BUILDS AT ONCE DESTROYED narratives.json ON 12 SEPTEMBER. One was
    started, its log file did not appear within a few seconds, it was assumed
    not to have started, and a second was launched. Both ran. Both wrote
    narratives.json, and the file ended as a complete JSON document with more
    data after it -- "JSONDecodeError: Extra data: line 309112" -- with seven
    of its nineteen terms gone. Nothing was published; it was caught because
    the floor-index step reads that file and failed on it.

    The fetch lane has had a lock since the address blocked this project a
    second time, for exactly this reason, and the build had none. Every step
    here writes a derived file that another step reads, so two builds are two
    writers on all of them at once.

    The lock keeps a pid for a person to read, and its own freshness is what
    decides whether it is live: a build that is killed leaves the file behind,
    and a rule that trusts the file alone would block every later build until
    somebody worked out what it was.
    """

    def __enter__(self):
        if BUILD_LOCK.exists():
            age = time.time() - BUILD_LOCK.stat().st_mtime
            held = BUILD_LOCK.read_text(encoding="utf-8", errors="replace").strip()
            if age < STALE_AFTER:
                print(f"\n{BUILD_LOCK} is held (pid {held or '?'}) and was "
                      f"touched {age:.0f}s ago: another build is running, and "
                      f"this will not be a second one.\n\n"
                      f"Two builds at once is what emptied seven terms out of "
                      f"narratives.json once. Wait for it, or -- if nothing is "
                      f"really running -- delete {BUILD_LOCK}.\n",
                      file=sys.stderr)
                sys.exit(3)
            print(f"  {BUILD_LOCK} (pid {held or '?'}) has not been touched "
                  f"for {age / 60:.0f} minutes; that build is gone, taking it")
        BUILD_LOCK.write_text(str(os.getpid()), encoding="utf-8")
        self._stop = threading.Event()

        def beat():
            while not self._stop.wait(30):
                try:
                    os.utime(BUILD_LOCK, None)
                except OSError:
                    pass
        threading.Thread(target=beat, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        try:
            BUILD_LOCK.unlink()
        except OSError:
            pass
        return False


class Step:
    def __init__(self, name, args, needs=(), produces=(), network=False,
                 optional=False, note="", superseded=False, captions=False,
                 kit_required=False, again=False, sometimes=()):
        self.name, self.args = name, args
        # A SECOND RUN OF A SCRIPT THAT HAS ALREADY RUN, there to pick up what
        # the network steps between the two brought down. Where none of them
        # ran it has nothing to pick up, and it is not run (second_run_idle).
        self.again = again
        # OUTPUTS THAT HONESTLY MAY NOT BE THERE after a good run (output_problems):
        # a page set the step removes where there is nothing to show, such as
        # the members-elect outside the weeks between an election and
        # Organization Day. Named one by one so the rest are still held.
        self.sometimes = {str(Path(p)) for p in sometimes}
        # A STEP THE NIGHTLY MAY NOT SKIP. Where the build is the kit's
        # (kit_build), a missing input fails this step and stops the build,
        # as a missing carried output does, rather than skipping it: the
        # skip is a warning nobody reads, and the site then publishes without
        # what the step makes. Elsewhere it is skipped and named, so a first
        # build on a bare machine can still happen.
        self.kit_required = kit_required
        self.needs = [Path(n) for n in needs]
        self.produces = [Path(p) for p in produces]
        self.network, self.optional, self.note = network, optional, note
        # Kept for the case a newer step does not cover, but not run
        # in a normal build. Two writers for one number is how the
        # clustering path came to announce "segments are back on
        # mention density" after the marker path had already found
        # the chair saying it.
        self.superseded = superseded
        # Reads the caption files under work/, which only the laptop holds:
        # 20 GB that GitHub's machine is never given. --no-captions skips it.
        self.captions = captions

    def missing(self):
        return [str(n) for n in self.needs if not n.exists()]


def session_roster():
    """The roster the session's histories are told with: data/legislators.json,
    the sitting one -- or, once Organization Day has seated the next House
    before the files show the next term, the session's own term's frozen
    roster, which build_data writes to data/frozen/<term>/legislators.json
    (freeze_term.own_roster_terms). On a copy with the next House installed,
    170 of 2025-2026's histories gave a departed member's motion as initials,
    "Rep. N. Germana" (the review of 5 October 2026). Read off the installed
    files when the plan is made, which is after the night has installed them.

    IT SAYS HOW A MOVER'S NAME IS SPELLED OUT, AND NOT WHO A MOVER CAN BE (29
    November 2026): narrative.py spells out only the one member of the name
    the record has in that chamber in the term (who_sat, over the record
    build_who_sat.py makes), so neither this roster's members nor the
    members-elect the site draws from the day after Organization Day are a
    mover of a term they did not sit in. In those weeks the rows still
    describe the House the election ended, and a member-elect sits in no term
    before the one they were elected to (who_sat.Members.sat)."""
    try:
        import freeze_term
        import proceedings
        sess = proceedings.session_term(".")
        if sess and sess in freeze_term.own_roster_terms("."):
            return f"data/frozen/{sess}/legislators.json"
    except Exception:                                           # noqa: BLE001
        pass
    return "data/legislators.json"


def settle_term(dry_run=False):
    """The build's one term, decided once, as the plan is made: the term the
    installed files are of (terms.decide, the files the turn guard reads,
    which nothing later in the build can change), set as GRANITE_TERM for
    every step this process starts; "" where no session file names a year,
    and then none is set. A term the environment already states must be that
    one: a stated term the files contradict would have the steps that ask
    terms.sitting() build one term and the rest another, so it stops the
    build before its first step (a dry run says it would)."""
    decided = terms.decide(".")
    said = terms.stated()
    if said is not None and said != decided:
        why = (f"{terms.ENV}={said} is stated and the installed files say "
               f"{decided or 'no term'}: a build is of the term its files are of. Unset "
               f"{terms.ENV}; build_all.py sets it for every step itself.")
        if not dry_run:
            raise SystemExit(f"\nSTOPPED: {why}")
        print(f"  WOULD STOP: {why}")
    if decided:
        os.environ[terms.ENV] = decided
    else:
        os.environ.pop(terms.ENV, None)
    return decided


def index_terms(site="site"):
    """The terms the bill index names, oldest first: site/meta.json's
    "terms" that are keys; [] where there is none to read."""
    try:
        meta = json.loads((Path(site) / "meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    named = meta.get("terms") if isinstance(meta, dict) else None
    return sorted({t for t in named or [] if terms.is_key(t)})


def frozen_manifests(root="."):
    """{term: a sha256 of the session freeze's manifest and the views', together}
    of every frozen term: term_record's "frozen", and a shadow key's
    (shadow_keys.py) for its own term."""
    import freeze_term as FT
    root = Path(root)
    frozen = {}
    views = root / FT.VIEWS_DIR
    named = set(FT.frozen_terms(root)) | {
        p.name for p in (views.iterdir() if views.is_dir() else [])
        if terms.is_key(p.name) and (p / FT.MANIFEST).is_file()}
    for t in sorted(named):
        frozen[t] = build_cache.files_digest([root / FT.FROZEN / t / FT.MANIFEST,
                                              views / t / FT.MANIFEST])
    return frozen


def term_record(sitting, site="site", root="."):
    """What site/build.json says of the term (terms.py, THE SITTING TERM):
    the one this build handed every step (sitting); the term the build's day
    falls in (by_date) and the newest the bill index holds (index_newest),
    the other two ways the code has read it; how many of the index's terms
    are older than the sitting one (finished, null where there is none); and
    each frozen term's manifests, by a sha256 of the session freeze's and the
    views' together (frozen). Where the three readings part, "said" puts it
    in words (terms.differences), and nothing stops."""
    by_date = terms.key_on(build_date.today().isoformat())
    index = index_terms(site)
    newest = index[-1] if index else ""
    frozen = frozen_manifests(root)
    rec = {"sitting": sitting, "by_date": by_date, "index_newest": newest,
           "finished": sum(1 for t in index if t < sitting) if sitting else None,
           "frozen": frozen}
    said = terms.differences(sitting, by_date, newest)
    if said:
        rec["said"] = said
    return rec


def plan(a):
    # The committed indexes in collected/videos/ and the night's livestreams
    # at the root, by file name (proceedings.video_indexes).
    vids = [p.as_posix() for p in proceedings.video_indexes()]

    def manifest_videos():
        """Every index covering the session, both chambers.

        This used to hand over a single House file, which is why no Senate
        hearing has ever had a timestamp: the manifest had no Senate
        proceedings in it to match. Pass both and the chambers covered follow
        from the data rather than from the code.
        """
        # Every index, not just the ones whose filename carries the session
        # year. A term runs across two calendar years -- a 2025 bill is heard,
        # amended and voted through 2026 -- so filtering to "2026" threw away
        # every 2025 hearing and halved the manifest. build_manifest.py already
        # limits proceedings to dates its videos cover, which is the correct
        # place for that decision because it uses the dates rather than the
        # filenames.
        return vids or ["videos_house.csv"]
    return [
        Step("archive the bulk files",
             ["snapshot_gencourt.py", "--dir", a.archive],
             network=True, optional=True,
             note="cannot be done retroactively; run it daily"),

        Step("parse district files",
             ["parse_districts.py", "--dir", "records/districts",
              "--towns", "site/towns.json", "--out", "site/districts.json"],
             needs=["records/districts/house.txt"], produces=["site/districts.json"],
             note="house.txt carries the floterial districts HouseDistricts.txt omits"),

        Step("roll call tallies and thresholds",
             ["rollcall_parser.py", "--file", "RollCallSummary.txt", "--all",
              "--out", "rollcalls.json"],
             needs=["RollCallSummary.txt", "Docket.txt"], produces=["rollcalls.json"],
             note="what each vote decided is the clerk's: rollcall_outcomes.py "
                  "reads every Docket*.txt for the recorded outcome, and the "
                  "House and Senate Journals for a vote no docket line names"),

        # BEFORE build_data, which adds what this finds to the record. Nine
        # House bills of 2025-2026 were withdrawn early under House Rule
        # 39(e) and are in none of the General Court's current-term files;
        # the House Journal prints each one's introduction and withdrawal.
        # It refuses, and stops the build, rather than write nothing from a
        # year whose lists it can no longer read (journal_bills.py says why).
        # NOT SKIPPED ON THE NIGHTLY'S MACHINE. journal_bills.json is not in
        # git and not in the kit, so without journals/ build_data would add
        # nothing, say so in the middle of its output, and the nine bills
        # would leave the site with every step reporting success.
        Step("bills the House withdrew, from its journals",
             ["journal_bills.py"],
             needs=["journals"], produces=["journal_bills.json"],
             kit_required=True,
             note="the House Journal's introduction lists and its withdrawals, "
                  "2025 on, for bills the session files do not carry"),

        # The sponsors of memorial and honoring resolutions, where the House
        # Journal prints who offered one ("Offered by: Representatives ...").
        # Most print "Offered by the House of Representatives" and give
        # nothing. BEFORE build_data, which takes the file for a resolution
        # that has no sponsor from any other source. Not in git and not in the
        # kit, so the nightly's machine makes it from the journals the kit
        # brings, as it does journal_bills.json, and stops without them.
        Step("resolutions' sponsors, from the journals",
             ["resolution_sponsors.py"],
             needs=["journals"], produces=["resolution_sponsors.json", "resolution_bodies.json"],
             kit_required=True,
             note="the House Journal's own 'offered by' line on a memorial or "
                  "honoring resolution that names a member; a body names nobody"),

        # A FINISHED TERM, FROM ITS FROZEN INPUTS (5 October 2026). Once the
        # General Court's files turn to the next term they hold none of the
        # last, so each frozen term older than the session's is built from
        # its own day files and database views (freeze_term.py) into
        # data/frozen/<term>/, and the pass below takes it from there whole.
        # BEFORE it, because it refuses to run without a finished term's
        # build; after the journals, which this reads too. Until the files
        # turn it builds nothing and says so: a term frozen early waits.
        Step("a finished term, rebuilt from its frozen inputs",
             ["build_data.py", "--dir", ".", "--out", "data", "--frozen-terms"],
             needs=["Docket.txt"],
             note="about a minute a term, and nothing until the session's files have "
                  "moved past a frozen term"),

        Step("build data (first pass)",
             ["build_data.py", "--dir", ".", "--out", "data"],
             needs=["Docket.txt", "legislators.txt"], produces=["data/bills.json"],
             note="produces the roster that resolve_members needs"),

        Step("name members missing from the roster",
             ["resolve_members.py", "--data", "data", "--session", a.session,
              "--max-requests", "60"],
             needs=["data/legislators.json"], network=True, optional=True),

        Step("titles and sponsors for bills the session files omit",
             ["fetch_bill_status.py", "--data", "data"],
             needs=["data/bills.json"], network=True, optional=True,
             note="the status page carries both as labelled fields; slow, "
                  "seconds per bill, and cached afterwards"),

        Step("fill the blanks in bill status from the database",
             ["fetch_status_db.py"],
             needs=["bill_status.json"], network=True, optional=True,
             note="AFTER the step above, never before: that one rebuilds "
                  "bill_status.json from the pages and this one fills what "
                  "the pages left empty -- 577 general statuses, 311 House, "
                  "121 Senate, 188 committee codes. One SELECT, on the SQL "
                  "host, not gc.nh.gov"),

        # NOT RUN WHERE NOTHING WAS FETCHED BETWEEN THE PASSES (1 October
        # 2026): again=True. It cost 22 to 48 seconds of every --local build,
        # which is every night on GitHub's machine, to write the same eleven
        # files twice. Measured before it was skipped, on a real --local
        # build: a sha256 of every file under data/ after each pass, and the
        # two lists were identical; and from an empty output folder, twice,
        # the same again. build_data reads the day's files, the saved status
        # and roster files and site/districts.json, and nothing it writes.
        # The steps between the passes are all network steps, so when any of
        # them has started this runs, as it always did.
        Step("build data (second pass)",
             ["build_data.py", "--dir", ".", "--out", "data"],
             needs=["Docket.txt"], produces=["data/bills.json"], again=True,
             note="picks up the names and titles the two steps above found"),

        # AFTER build_data, whose data/bills.json says which bills a term has,
        # and BEFORE every reader of bill_text.json: the topics, archive_text,
        # the related bills, the statutes, the search and the site. No network:
        # the dump the night takes every night (nightly.TERM_VIEWS), or the
        # laptop's own. It adds nothing while the web fetch is whole; it is
        # there for the bills printed since, which in January is the new term.
        Step("the text of bills the web fetch has not read, from the database",
             ["bill_text_from_db.py"],
             needs=["data/bills.json", "db/Legislation.psv", "db/LegislationText.psv",
                    "db/_columns.json"],
             note="each bill's current printing, read with the parser "
                  "fetch_bill_text uses (bill_page), for the bills bill_text.json "
                  "has no web record of; marked \"source\": \"database\", and a "
                  "web record is never touched. And for a bill neither has yet, "
                  "the text its request was filed with, where the night has read "
                  "it (archive/lsr_text/)"),

        # AFTER build_data, because it reads data/bills.json, and before
        # build_site_v2, which merges its answers in. Regenerated every run
        # rather than kept, so a term the General Court labels later simply
        # stops being guessed at: topic_model.py never answers for a bill that
        # already has a topic.
        #
        # topic_model.py rather than topics.py: it is the second model, it
        # imports the first rather than replacing it, and it writes the same
        # file key for key. topics.py stays runnable and stays what preflight
        # tests.
        Step("a topic for the bills the General Court gave none",
             ["topic_model.py", "--apply", "--space", "B"],
             needs=["data/bills.json"], produces=["topics_assigned.json"],
             note="learns from the 2,221 bills of 2025-2026 that carry the "
                  "General Court's own topic and answers for the other "
                  "29,449, or says Miscellaneous where it cannot; in the "
                  "site's own vocabulary -- five thin categories folded, "
                  "Housing and Study added"),

        # AFTER build_data, for the same reason as topics: it reads
        # data/sponsors.json to leave alone every bill the database already
        # names sponsors for, and build_site_v2 merges its answer in. Every run,
        # so each night's pages from the lane reach the next build.
        Step("sponsors named on each bill's saved text",
             ["text_sponsors.py", "--apply"],
             needs=["data/bills.json", "data/member_votes.json", "legislation"],
             produces=["text_sponsors.json"],
             note="the sponsor line of the pages fetch_legislation.py saves, "
                  "matched to members who cast a roll call that term; no "
                  "network, and never over a sponsor the database names. "
                  "Where db/past/ is here it also reads the General Court's "
                  "sponsor record, straight from the dump, to place a senator "
                  "printed as Rep. and to name a bill whose line names nobody"),

        # AFTER text_sponsors: a bill of another past term is given the record's
        # list to fill with only where the text_sponsors.json this step's
        # predecessor wrote names nobody for it. A 2023-2024 bill takes the
        # record's list, held to its printed line where the two disagree
        # (past_sponsors.listed, the owner's rule of 22 December 2026), and
        # from that file only the row of a sponsor the bill prints and the
        # record has no row for.
        # BEFORE build_site_v2 and build_exports, which both call
        # past_sponsors.merge_into so the page and the download agree. No
        # network: the dump fetch_past_db.py made, the legislators table, the
        # ballots and roster build_data wrote, and the saved pages. Every input is
        # declared, so a machine short of one skips the step and 2023-2024 keeps
        # its status page -- and build_site_v2 says so -- rather than publishing
        # the record unlinked or unchecked.
        Step("2023-2024's sponsors from the General Court's own record",
             ["past_sponsors.py", "--apply"],
             needs=["data/bills.json", "data/member_votes.json",
                    "data/legislators.json", "legislation",
                    "db/past/PastSponsors.psv", "db/past/PastLegislation.psv",
                    "db/past/_manifest.json", "db/Legislators.psv",
                    "db/_columns.json", "past_members.json"],
             produces=["past_sponsors.json"],
             note="PastSponsors joined by each bill's stored LSR and its employee "
                  "numbers mapped to the site's members; for 2023-2024 only, the "
                  "list each bill publishes, checked against its printed sponsor "
                  "line (--check prints every bill where they disagree)"),

        # AFTER text_sponsors, which walks the same saved pages, and BEFORE
        # build_site_v2, which imports this module (build_site_v2.py:36) and
        # calls AT.merge_into to fold archive_text.json in under
        # bill_text.json. While it was missing from this list, the text of
        # every archived bill reached the site only when somebody remembered
        # the command by hand, and the gap widened every hour the lane kept
        # fetching.
        #
        # No network -- it reads what fetch_legislation.py has already saved --
        # so --local runs it too, which is the point of putting it here: a
        # rebuild from files on disk should pick up the pages the last fetch
        # brought down, not wait for the next one.
        Step("the text of every archived bill, off the pages on disk",
             ["archive_text.py", "--apply"],
             needs=["data/bills.json", "legislation"],
             produces=["archive_text.json"],
             note="bill_text.json covers 2025-2026 and nothing else, so every "
                  "older term drew a Bill Text tab with nothing in it; merged "
                  "UNDER bill_text.json, never over it. Where db/past/ holds the "
                  "text view, the 23 pages of 2018 that print an earlier version "
                  "as the one adopted by both bodies show the General Court's "
                  "own instead (archive_text.FINAL_FROM_DB); the kit does not "
                  "carry the view, so GitHub's build keeps the pages"),

        # WHOM THE RECORD HAS IN EACH CHAMBER IN EACH TERM (30 November 2026):
        # a motion's mover is spelled out only to the one member of the name
        # the record has in that chamber in the bill's term, by the session
        # pages' rule (who_sat). The members' rows and the ballots that say who
        # that is are the site data step's, which comes later and reads the
        # histories, so this works the same rows out first by that step's own
        # functions, a file a term: after build_data, whose ballots it reads,
        # and after the sponsors the bills' text prints, which say the seat of
        # some who have left. Read as the last build left them, the nightly's
        # machine, whose site/ starts empty, would spell out nobody.
        Step("whom the record has in each chamber, for the histories",
             ["build_who_sat.py"],
             needs=["data/bills.json", "data/legislators.json", "data/member_votes.json"],
             produces=["data/who_sat"],
             note="data/who_sat/<term>.json: the members who sat in either chamber "
                  "in the term and its ballots, so a finished term's is the same "
                  "from one night to the next"),

        # Not needing data/who_sat: without it every history is still told,
        # each mover as the docket typed it, and the run says so.
        Step("plain-language bill histories",
             ["narrative.py", "--docket", "Docket.txt", "--all",
              "--out", "narratives.json", "--members", session_roster(),
              "--who-sat", "data/who_sat"],
             needs=["Docket.txt"], produces=["narratives.json"],
             note="runs AFTER build_data so the roster exists: it turns "
                  "\"a motion by Rep. N. Germana\" into the member's full name "
                  "where the record has exactly one member of the name in that "
                  "chamber in that term, one who has left by the name on their page. "
                  "build_data.py does not read narratives.json, so nothing before "
                  "this point needs it"),

        # The governor's reasons, out of the calendars already on disk. No
        # network: fetch_committee_reports.py brought those PDFs down for the
        # committee reports and they carry the veto messages too. Skipped
        # where there is no calendars/ folder, so a checkout without it builds
        # exactly as before.
        #
        # NOT SKIPPED ON THE NIGHTLY'S MACHINE (6 October 2026).
        # veto_messages.json was tracked until then, so a night whose
        # calendars did not arrive still had the committed copy to build
        # from. It is not in git now -- this step writes it on every build,
        # and with no earlier copy writes the same 261 messages -- so without
        # calendars/ the site data and the civics pages would build with no
        # veto message at all and every step would report success. Where the
        # build is the kit's, a missing calendars/ stops it instead.
        Step("the governor's veto messages",
             ["extract_vetoes.py"],
             needs=["calendars"],
             produces=["veto_messages.json"],
             kit_required=True,
             note="34 of the current term's 34 House vetoes; the Senate's are "
                  "in the Senate calendars, which this project does not fetch"),

        # The chapter each bill became, from the line in its docket that
        # records the signature. Every term's docket is on disk; before this
        # a chapter was on the page for 2023-2026 only.
        Step("the chapter of the session laws each bill became",
             ["extract_chapters.py"],
             needs=["data/bills.json"],
             produces=["chapters.json"],
             note="11,812 bills across all 19 terms; 18 withheld where the "
                  "docket gives one number to two bills"),

        # The statutes (RSA_PAGE.md, src/parse/rsa.py): what each bill says
        # it changes and cites, each section's history of change from its
        # source note, and what each section cites. After the chapters, which
        # turn a source note's session law into the bill it was. Every page's
        # header links the Laws, so where the build is the kit's a missing
        # db/NH_RSA.psv stops it (kit_required); the weekly refreshes the
        # table (nightly.STATUTE_VIEWS). Elsewhere it is skipped and named.
        Step("the statutes, and the bills that change them",
             ["rsa.py"],
             needs=["db/NH_RSA.psv", "chapters.json"],
             produces=["rsa_citations.json"],
             kit_required=True,
             note="on 8 September 2026's table: 90.6% of the clause reader's claims "
                  "for enacted bills confirmed by a source note, 84.5% of the notes found"),

        # THE CONSTITUTION'S ARTICLES (11 November 2026): the CACRs aimed at
        # each, and the bills and statutes that cite it. Standard library only,
        # no network; the Laws page's Constitution tab reads it. Where there is
        # no bill text it says so and writes nothing, and the tab has no fold.
        Step("the Constitution's articles, and the amendments proposed to them",
             ["constitution_citations.py"],
             needs=["collected/constitution.json"],
             produces=["constitution_citations.json"],
             note="every CACR aimed at an article, and what cites it"),

        # An archived term's docket, and the histories built from it. Both
        # are skipped when the file is not there, so a checkout without the
        # archive builds exactly as before.
        #
        # narrative.py MERGES, and has to: it is run twice here, once per
        # docket, and the second run would otherwise replace the first term's
        # 2,233 bills with the other's 1,996 and build clean.
        # EVERY ARCHIVED TERM WHOSE DOCKET IS ON DISK, not just the one that
        # was narrated by hand. narrative.py merges, and has to: run per
        # docket, each term's bills are added to narratives.json rather than
        # replacing the last term's. This step once named Docket_2023-2024.txt
        # alone, so a rebuild from a clean narratives.json produced two terms
        # out of nineteen.
        Step("plain-language histories for every archived term",
             ["narrate_archive.py", "--who-sat", "data/who_sat"],
             needs=["data/legislators.json"],
             produces=["narratives.json"],
             note="18 terms, 1989-2024: the database's own dockets for "
                  "1989-2014 and the fetched ones for 2015-2024. The older "
                  "vocabulary is read by docket_vocab.py. A mover is spelled out "
                  "only where the record has them in that chamber in that term, "
                  "as the session's histories are (who_sat)"),

        Step("committee membership and leadership",
             ["fetch_committees.py"],
             produces=["committees.json"],
             network=True, optional=True,
             note="both chambers, two requests; the only source on this site "
                  "for who chairs what"),

        Step("who sits on each committee",
             ["fetch_committee_members_db.py"],
             produces=["data/committee_members.json"], network=True,
             optional=True,
             note="the database has both chambers' rosters; the web pages "
                  "have the Senate's only"),

        Step("committee majority and minority reports",
             ["fetch_committee_reports.py", "--year", a.session],
             network=True, optional=True,
             note="calendars are cached; discovery only needs running once a session"),

        # THE ONLY SOURCE OF SIGN-IN COUNTS since 5 October 2026: the scraped
        # page's step (fetch_testimony.py, testimony.json, a request per bill
        # to gc.nh.gov) is retired, at the person's word, once it was shown
        # that every count the site showed came from this one -- and
        # testimony_from_db.py rebuilds it from the dump, frozen terms too.
        Step("how many signed in for and against, per hearing",
             ["fetch_testimony_db.py"],
             produces=["testimony_db.json"],
             network=True, optional=True,
             note="the SQL host, not gc.nh.gov. Counts only -- the sign-in "
                  "sheet's names, towns and written testimony are not asked "
                  "for. 2,019 bills against the scraped page's 565"),

        Step("the Senate's committee reports, with their reasoning",
             ["fetch_reports_db.py"],
             produces=["senate_reports.json"],
             network=True, optional=True,
             note="the General Court's SQL host, not gc.nh.gov; 1,446 reports "
                  "in one SELECT, 1,096 of them explaining the vote"),

        # --summary was passed here and fetch_journals.py has never defined it,
        # so argparse rejected the call and this step has never run in a build.
        # Every "HJ 7 P. 55" link on the site is as old as the last time
        # somebody ran the script by hand.
        Step("journal links for docket citations",
             ["fetch_journals.py", "--year", a.session],
             produces=["journals.json"],
             network=True, optional=True,
             note="turns 'HJ 7 P. 55' into a link to the official record; "
                  "merges, so a chamber that fails loses nothing already "
                  "fetched"),

        # NO --key HERE, and that is the whole of the fix. A key on a command
        # line is visible to every process on the machine and lands in shell
        # history -- keys.py sets out why -- and fetch_channel_index.py reads
        # secrets.json whenever the flag is absent. Passing it was also what
        # made this step vanish: main() used the presence of --key to decide
        # whether to run the step at all, so the secrets.json path README
        # documents could never reach the pipeline, whatever was in the file.
        Step("video index",
             ["fetch_channel_index.py", "--chamber", "house",
              "--start", f"{a.session}-01-01", "--end", f"{a.session}-12-31"],
             network=True, optional=True,
             note="needs the YouTube key in secrets.json; skipped, and says "
                  "so, without one"),

        Step("match docket proceedings to recordings",
             ["build_manifest.py", "--videos"] + manifest_videos(),
             needs=["Docket.txt"], optional=True),

        Step("floor debate index",
             ["build_floor_index.py", "--videos"] + (vids or ["videos_house.csv"])
             + ["--summary", "RollCallSummary.txt", "--narratives", "narratives.json"],
             needs=["RollCallSummary.txt"], produces=["floor_index.json"],
             optional=True),

        # One table from the two sources, for everything downstream. Sits
        # right after both producers so it can never be older than either.
        Step("one proceedings table",
             ["build_proceedings.py"],
             needs=["verification_manifest.csv"], produces=["proceedings.csv"],
             note="merges the manifest and the floor index into one file with "
                  "one shape; refuses to shrink by a fifth without "
                  "--allow-shrink, because a table that shrinks lost a "
                  "source"),

        Step("boundaries the chair stated",
             ["segment_markers.py", "--all", "--data", "data", "--quiet"],
             needs=["proceedings.csv", "work"], produces=["candidate_segments.json"],
             optional=True, captions=True,
             note="reads every caption file and finds where each proceeding "
                  "was opened and closed; cached per recording, so a rerun "
                  "with nothing new takes seconds"),

        # THE NIGHT'S NEW LIVESTREAMS, WHEREVER THEIR CAPTIONS ARE. The step
        # above reads every caption file on the machine, and on GitHub's
        # machine -- which holds a night's few, not the laptop's 20 GB -- it
        # does not run. livestreams.py --since-state fetched these recordings'
        # captions before this build began, and this reads them and nothing
        # else, through segment_markers, which merges, and puts where their
        # captions stop into caption_spans.json: every other recording keeps
        # the answer it had. Both files are the night's in the kit since 10
        # October 2026, and this keeps nothing the timestamp probe scores
        # worse (livestreams.py, THE GUARD): it puts both back, says so in
        # the state for the night's verdict, and exits 0. On the laptop the
        # step above has read them already, and this finds them in its
        # cache. Asks nobody anything.
        Step("boundaries the chair stated on the night's new livestreams",
             ["livestreams.py", "--markers"],
             needs=["archive/livestreams.json", "proceedings.csv",
                    "data/bills.json"],
             produces=["candidate_segments.json"], optional=True,
             note="segment_markers over the recordings livestreams.py "
                  "captioned and still holds, and no others, scored against "
                  "the hand-timed proceedings before anything is kept"),

        # apply_markers.py patches segments.json, which the clustering path
        # produced. segment_markers.py above supersedes it: candidate_segments
        # .json is read directly by build_site_v2 and a stated boundary there
        # replaces the clustered one outright. Running both means two writers
        # for one number, and the older one printing "segments are back on
        # mention density" after the newer one has already found the chair
        # saying it.
        #
        # Left in, off by default, because it is the fallback for recordings
        # segment_markers finds nothing on -- but it no longer runs unasked.
        Step("adopt boundaries the chair stated (superseded)",
             ["apply_markers.py", "--workdir", "work",
              "--manifest", "verification_manifest.csv", "--apply"],
             needs=["verification_manifest.csv", "work"], optional=True,
             superseded=True,
             note="the older clustering path; segment_markers.py above does "
                  "this better and build_site_v2 reads it directly. Pass "
                  "--with-superseded to run it anyway"),

        Step("the bill-version vocabulary, out of the dump already on disk",
             ["document_versions_from_db.py"],
             needs=["db/DocumentVersion.psv"],
             produces=["db/document_versions.json"],
             note="asks nobody anything -- it reshapes the dumped view. Here "
                  "because the file it writes was a declared need of the next "
                  "step with no generator anywhere, which a fresh clone could "
                  "not satisfy: db/ is gitignored and this was the one file in "
                  "it that no run could rebuild"),

        Step("every version of a bill, and what each amendment changed",
             ["build_bill_versions.py", "--site", "site"],
             needs=["db/LegislationText.psv", "db/document_versions.json"],
             produces=["data/bill_versions.json"],
             note="BEFORE site data, because it writes the manifest that "
                  "tells each bill's record how many versions it has -- "
                  "without which the page would draw a Versions tab on all "
                  "2,234 bills and put a 404 behind the 1,085 that have one"),

        Step("each amendment's number and each statute a bill's texts cite, into the version indexes",
             ["build_version_links.py", "--site", "site"],
             needs=["data/bill_versions.json"],
             note="asks nobody anything -- it reads the texts the step above "
                  "wrote and merges two fields into each index. A step of its "
                  "own because build_bill_versions keeps what it compared "
                  "under a hash of its code, which a line added there would "
                  "have thrown away"),

        Step("the Senate's hearing reports: who testified and what they said",
             ["senate_hearing_reports.py"],
             needs=["db/CandH_Reports.psv"],
             produces=["senate_hearing_reports.json"],
             optional=True,
             note="asks nobody anything -- it reads the dumped CandH_Reports "
                  "table. BEFORE site data, which puts each report on the "
                  "bill's Senate public hearing. Refuses to write when the "
                  "dump holds none or most fail to read"),

        # BEFORE site data and the committee pages, which both apply what it
        # writes. The House Calendar is the only source of the House's
        # reasoning, and it printed HB 197's report under 2021 HB 365's
        # heading; this compares every House report with the one the
        # committee filed and says where the two disagree about the bill.
        #
        # The dumps are NOT among its needs. Named here, a machine without
        # PastCommitteeReports -- GitHub's, until the kit carries it --
        # skipped the whole step, and with it the two tests that need no
        # dump: a report's own opening words, and the term's other calendar
        # reports. report_check compares the filed copies wherever they are,
        # and says so where they are not.
        Step("House committee reports checked against the ones the committees filed",
             ["report_check.py", "--apply"],
             needs=["committee_reports.json", "data/bills.json"],
             produces=["report_corrections.json"],
             optional=True,
             note="asks nobody anything -- it reads the dumped "
                  "PastCommitteeReports and CandH_Reports where they are "
                  "here, and the calendars' own reports. A report the "
                  "calendar printed under another bill takes the text its "
                  "committee filed, or none, and the page says which"),

        # Related bills (RELATED_BILLS.md, src/parse/related_bills.py): which
        # bills and amendments share their proposed language, and what the
        # docket says became of each amendment. After the bill versions,
        # whose amendment texts it reads, and the histories, whose dockets
        # give the fates. The site data reads it for each bill's Related tab
        # (build_site_v2.add_related), only what related_bills.shown lets
        # through. Skipped, and named, without the statute table, because
        # without it quoted law reads as shared language; a night that skips
        # it draws no Related tab anywhere.
        Step("related bills: shared language, and where it went",
             ["related_bills.py"],
             needs=["db/NH_RSA.psv", "chapters.json", "narratives.json"],
             produces=["related_bills.json"],
             kit_required=True,
             note="on 8 September 2026's table: 5,194 pairs of bills sharing most "
                  "of their language, 2,829 amendment relations, 461 bills inside a "
                  "law; about two minutes and 1.5 GB"),

        # WHAT A VOTE ON NO BILL WAS ABOUT, from the Journals (23 October
        # 2026): the passage above each such roll call's tally, at the place
        # rollcall_outcomes paired it with, and the divisions only the
        # Journal records. BEFORE the site data, whose shared roll-call index
        # carries each one's short description, and the session pages and
        # the per-term list, which show the Journal's words; AFTER build_data,
        # whose data/bills.json says which bill a passage names. Kit-required:
        # the Journals are in the kit, and a night that skipped this would
        # publish every such vote with the roll-call file's three words
        # again, every step reporting success. It stops the build where a
        # year whose Journals are here yields nothing (journal_motions.py).
        # And since the owner's review of that day: the committee's report a
        # vote was on, whole, and the motions on one bill's own debate --
        # the previous question, limiting debate, dividing the question --
        # which the site data and the session days draw under that bill.
        Step("what the Journals say each vote on no bill was about",
             ["journal_motions.py"],
             needs=["rollcalls.json", "journals", "journals_senate"],
             produces=["journal_motions.json"], kit_required=True,
             note="verbatim, cited to the page, and held back wherever the "
                  "Journal's tally, date, question or outcome does not agree with "
                  "the roll call"),

        # WHAT EACH COMMITTEE SAID OF THE BILLS IT HELD FOR INTERIM STUDY (the
        # owner, 29 October 2026): the INTERIM STUDY STATEMENTS of one House
        # Calendar every second autumn, read off the calendars' text on disk,
        # for each bill's Reports tab. BEFORE the site data, which shows each
        # beside the committee's reports and holds back any the docket's own
        # Interim Study Report line disagrees with. Kit-required: the
        # calendars are in the kit, and a night that skipped it would take
        # every statement off the tab while reporting success.
        Step("what each committee said of its interim study bills",
             ["interim_statements.py"],
             needs=["calendars"],
             produces=["interim_statements.json"], kit_required=True,
             note="1,202 statements in fourteen calendars, 1998 to 2024, on 29 "
                  "October 2026's kit"),

        Step("site data",
             ["build_site_v2.py", "--data", "data", "--out", "site",
              "--segments", "work"],
             needs=["data/bills.json"],
             produces=["site/meta.json", "site/idx", "data/floor_record.json", "data/member_seats.json"]),

        # MEMBERS-ELECT, STRAIGHT AFTER THE SITE DATA AND BEFORE EVERY PAGE
        # (the person's decisions of 16 October 2026). It reads what the site
        # data has just written -- site/legislators.json and site/former.json,
        # which it matches each winner against and never writes, and
        # site/meta.json, whose newest term is half of whether they are shown
        # -- and nothing any later step writes. And it writes the one file the
        # pages draw a member-elect from: build_pages' Officials tab, the
        # legislator pages, the town pages and places.json, and the district
        # map all come after it, so none of them can draw last night's file.
        # It runs every night, with or without results: outside the weeks
        # between the election and Organization Day it removes the file and
        # says why, so a file is never left to outlive its day.
        # THE NEW MEMBERS-ELECT'S PROVISIONAL PAGES' LIST (Alice, 7 November
        # 2026), before the members-elect step, which links a new person's
        # chip to their page, and before build_lsrs, which matches their
        # requests by name. Every night, inside the members-elect window and
        # after it: the pages stay until the General Court numbers the person.
        Step("provisional pages for new members-elect",
             ["build_elect_pages.py", "--site", "site"],
             needs=["site/legislators.json", "site/former.json", "site/districts.json"],
             produces=["site/elect_pages.json"], sometimes=["site/elect_pages.json"],
             note="each new member-elect's name, party, district and towns, from the "
                  "results and the owner's matches; no id until the General Court "
                  "assigns one, and kept apart from the roster"),

        Step("members-elect, until they take office",
             ["build_members_elect.py", "--site", "site"],
             needs=["site/meta.json", "site/legislators.json", "site/former.json",
                    "site/districts.json"],
             produces=["site/members_elect.json"], sometimes=["site/members_elect.json"],
             note="who November's election sent to the General Court, from the "
                  "Secretary of State's results in collected/election_<year>.json, "
                  "each linked to a page only where the match is certain; written "
                  "only after the election and before Organization Day, and "
                  "removed otherwise"),

        # AFTER THE SITE DATA, because what it reads is the site's own word for
        # which bills were vetoed. It was the end of the step that writes the
        # messages, which must come before the site data that puts them on the
        # pages -- so it read the LAST build's index, and on GitHub's machine,
        # where site/ starts empty, nothing at all, and said nothing.
        Step("the vetoed bills whose message is not here",
             ["extract_vetoes.py", "--gaps"],
             needs=["site/meta.json", "veto_messages.json"],
             note="writes nothing: the vetoed bills of each term with no "
                  "message on disk, and why"),

        # AFTER "site data" AND BEFORE build_indexes: it reads the meta.json
        # build_site_v2 writes and merges one key into it, so running it first
        # would have its key overwritten and the option would silently not be
        # there. build_lsrs asserts meta.json exists rather than trusting this
        # ordering to stay put.
        Step("next session's bill requests",
             ["build_lsrs.py", "--site", "site"],
             # meta.json, which it reads and merges its key into. build_lsrs.py
             # asserts on it as well, which is the guard that matters -- a
             # missing key would otherwise show only as the picker quietly
             # lacking an option. It writes site/idx/<year>-requests.json, the
             # year the requests' own (18 October 2026), so no one file is named.
             needs=["site/meta.json", "data/bills.json", "bill_text.json"], produces=["site/idx"],
             note="what the next session will be about, months before a bill "
                  "of it exists: title and prime sponsor and nothing else, "
                  "which is all an LSR has"),

        # AFTER THE BILL REQUESTS, which write the last of site/idx's files:
        # this writes one search index for every index it finds there, and a
        # term added to site/idx after it ran would have none. It reads the
        # bills' text, which the kit carries, so GitHub's build may not skip
        # it: a site published without these files still searches, by title,
        # and nothing on it would say what was missing.
        Step("what each bill's own analysis and text are about, for the search",
             ["build_search_index.py", "--idx", "site/idx", "--out", "site/sidx"],
             needs=["site/idx", "bill_text.json", "archive_text.json", "src/pages/app.js"],
             produces=["site/sidx/manifest.json"], kit_required=True,
             note="one file per term, fetched only when somebody searches: "
                  "the words each bill's analysis and text are about, so a "
                  "search finds a bill whose title does not say what it is; "
                  "and words.json, every word the bills use, which is what "
                  "lets a misspelt search be offered its word. "
                  "archive_text.json is the terms before this one: the step "
                  "stops, and writes nothing, if a term's texts are gone"),

        Step("home, legislators, towns, explainer, about",
             ["build_pages.py", "--out", "site"],
             needs=["site/legislators.json"], produces=["site/index.html"]),

        Step("a static page for every bill",
             ["build_bill_pages.py", "--site", "site", "--base", a.base],
             needs=["site/meta.json"],
             produces=["site/sitemap.xml", "site-records/index.json"],
             note="what makes bills findable in a search engine"),

        Step("a static page for every sitting legislator",
             ["build_legislator_pages.py", "--site", "site", "--base", a.base],
             needs=["site/legislators.json"],
             produces=["site/legislator"],
             note="what makes a member's voting record findable by name"),

        # A PAGE FOR EACH BILL REQUEST (Alice, 8 November 2026), after the
        # requests' list (build_lsrs), the roster and the members-elect pages
        # the chip reads; build_pages has already written the 301s for the
        # requests that moved, from the same list.
        Step("a page for every bill request of the next session",
             ["build_request_pages.py", "--site", "site", "--base", a.base],
             needs=["site/meta.json", "bill_text.json"],
             produces=["site/request"], sometimes=["site/request"],
             note="a request's own address to share; noindex, and forwarding to its bill "
                  "once it is introduced"),

        Step("a page for every committee",
             ["build_committees.py", "--site", "site", "--data", "data",
              "--base", a.base],
             needs=["site/meta.json", "site/legislators.json"],
             produces=["site/committees.json"],
             note="what a committee did on a day, which bill-first search "
                  "cannot answer"),

        Step("how New Hampshire works",
             ["build_civics.py", "--site", "site", "--base", a.base],
             needs=["site/meta.json"],
             produces=["site/resources.html"],
             note="the Learn pages and the Resources hub they hang off; needs "
                  "no network, and it owns resources.html and learn/"),

        # The statutes as pages (RSA_PAGE.md; build_rsa.py): /laws and a page a
        # chapter, each section with its history of change, the bills now
        # proposing to change it and its references both ways. After the site
        # data, whose bill index says which bills are still moving.
        Step("the statutes: a page a chapter, and their search",
             ["build_rsa.py", "--site", "site", "--base", a.base],
             needs=["db/NH_RSA.psv", "rsa_citations.json", "site/meta.json"],
             produces=["site/laws.html"],
             kit_required=True,
             note="1,786 chapter pages and /laws, about 105 MB; search files about 3.5 MB, "
                  "fetched only on a first search"),

        # THE STATUTORY AND STUDY COMMITTEES, a page each (18 October 2026;
        # build_study_committees.py says why). After the committees, whose
        # page it adds its section to, and after the Laws pages, whose
        # headings name each committee's statute; before the lists and the
        # search, which read its study_committees.json, and the Calendar,
        # whose cards lead to its pages. The database copy is the kit's, so
        # the night may not skip it.
        Step("a page for every statutory and study committee",
             ["build_study_committees.py", "--site", "site", "--base", a.base],
             needs=["db/StatStudDetails.psv", "db/StatStudMembers.psv",
                    "db/StatStudMeetings.psv", "site/legislators.json", "site/committees.json"],
             produces=["site/study_committees.json"], kit_required=True,
             note="every one the General Court lists as active: what each does, its report, "
                  "who sits on it and its meetings, each with its recording where one is "
                  "matched; public members as the record describes their seats"),

        # AND THE MEMBERS' OWN FILES (site/legislators/, 27 November 2026). A
        # town's Elections tab marks an incumbent by the roll calls those files
        # hold (build_member_elections.roll_calls), as the elections step and
        # the members' Elections tabs do. With none on disk no asterisk is
        # drawn and only a WARNING says so, so each of the three names them.
        Step("a page per town and ward",
             ["build_town_pages.py", "--site", "site", "--base", a.base],
             needs=["site/districts.json", "site/legislators.json", "site/legislators"],
             produces=["site/town"],
             note="who represents the people who live there -- state "
                  "representatives and senator from the roster, and the "
                  "executive council, US House and Senate districts that were "
                  "in districts.json all along and had never been shown"),

        # THE ADDRESS BOX'S SUGGESTIONS (the person, 24 October 2026: "a
        # dropdown of matching addresses around New Hampshire as you're
        # typing with the zip codes"), beside the Your town panel's other
        # file, places.json. Reads collected/nh_streets.json, which git
        # carries, so GitHub's machine has it; it is not in needs, because a
        # build without it is a site whose box suggests nothing and works as
        # before, and the step says so itself and removes any earlier files.
        Step("the address box's street suggestions",
             ["build_addr_index.py", "--site", "site"],
             produces=["site/addr"],
             note="New Hampshire's streets by town and ZIP code, from the Census "
                  "Bureau's TIGER/Line files, in about 350 small files named by a "
                  "street's first two letters, fetched as a reader types"),

        # AFTER the town pages, which will mount the map (Polish 3), and after
        # the district files and the roster it reads. Its geometry is
        # generated/district_geometry.json, which a person builds from the
        # GIS zips on the laptop and commits, so GitHub's machine has it from
        # git; kit_required, so a night that cannot write the map's data
        # stops rather than publishing pages that fetch a file nobody wrote.
        Step("the district map's data, script and stylesheet",
             ["build_district_map.py", "--site", "site"],
             needs=["generated/district_geometry.json", "site/districts.json",
                    "site/legislators.json"],
             produces=["site/district_map.json"], kit_required=True,
             note="the boundaries, every town and ward and its districts, and "
                  "who sits for each district with the party it is filled "
                  "with, in one file the map draws; and map.js and map.css "
                  "beside it"),

        # THE ELECTIONS PAGES (the owner's word of 7 November 2026: official
        # results only, from the Secretary of State's files). After the
        # district map, whose data each election's map starts from; it
        # decides who is elected through build_members_elect.members_elect,
        # the members-elect step's own rule, and asks no network. It reads the
        # members' own files (site/legislators/) for who sat going into each
        # election: the incumbent's asterisk (27 November 2026).
        Step("elections: each general election's official results",
             ["build_elections.py", "--site", "site", "--base", a.base],
             needs=["site/district_map.json", "site/districts.json",
                    "site/legislators.json", "site/former.json", "site/legislators"],
             produces=["site/elections/index.html"], sometimes=["site/elections/index.html"],
             note="one page per general election in collected/election_<year>.json: "
                  "every State Senate and State House race with every candidate's "
                  "votes, Elected only once final by the members-elect rule; and "
                  "/elections/, the search of every race, the state primaries' too "
                  "(elections_search.py)"),

        # EACH MEMBER'S ELECTIONS TAB (the owner's design of 10 November
        # 2026). After the elections step, whose winners and race cards it
        # links to, and after the members' own files (build_site_v2) it adds
        # one list to; before anything that reads them as they are shipped.
        Step("elections on each member's page",
             ["build_member_elections.py", "--site", "site"],
             needs=["site/elections/index.html", "site/legislators.json",
                    "site/former.json", "site/districts.json", "site/legislators"],
             produces=["site/legislators"],
             note="the general elections each member is recorded in, from the "
                  "elections step's own winners and, for a loss, only an exact name "
                  "and a seat held the term before or after; the rest are listed in "
                  "reports/elections_uncertain.md for the owner"),

        Step("the whole record, as lists",
             ["build_indexes.py", "--site", "site", "--base", a.base],
             needs=["site/idx", "site/legislators.json", "site/towns.json", "site/town",
                    "data/floor_record.json", "data/member_seats.json"],
             produces=["site/directory.html", "site/directory/members.html", "site/directory/members.json"],
             note="every bill of every term, every legislator and every town as plain "
                  "links: the bill list and the legislator search are drawn by "
                  "script, so without these a page was reachable from the sitemap "
                  "and almost nothing else; and the search of all members, by term "
                  "and by seat (build_member_search.py), after the members' "
                  "elections, which say seats the documents do not"),

        # AFTER the legislator pages, because a speaker's name becomes a link
        # only if site/legislators.json and site/former.json are on disk to
        # resolve it against, and BEFORE the calendar, whose floor cards link
        # to these pages.
        #
        # BOTH CHAMBERS IN ONE STEP, THE SENATE FIRST (16 October 2026,
        # private/BUILD_SPEED.md, D). They were two steps, a chamber each, and
        # each spent about a minute in session_days.load() reading the same
        # sittings; one run loads them once and draws the Senate and then the
        # House, each as its own run did, so days.json and the sitemap, which
        # both write to, come out as the two runs left them, byte for byte.
        Step("a page for every day the Senate and the House sat",
             ["build_session_pages.py", "--site", "site", "--base", a.base,
              "--body", "S,H"],
             needs=["narratives.json", "site/legislators.json"],
             produces=["site/session/S", "site/session/H"],
             note="the Senate's days and then the House's, from one load of "
                  "the sittings. A House day in the order the journal prints "
                  "it: every bill, the motions put to it, who spoke on which "
                  "side, how it was voted and what that did to the bill. A "
                  "Senate day is the record and the senators the journal "
                  "excused: the Senate journal carries no unanimous consent, "
                  "no remarks and no speaker attributions at all, so a Senate "
                  "page says so rather than showing an empty section"),

        # A PAGE A TERM OF THE VOTES NOT ON A BILL (23 October 2026): AFTER
        # the session days, whose anchors each row links ("#rc-2026-H-290"),
        # and BEFORE the chambers' pages, which link the latest term's list
        # where it has been written. Reads journal_motions.json for what the
        # Journal says each was about.
        Step("a page a term of the votes not on a bill",
             ["build_nobill_votes.py", "--site", "site", "--base", a.base],
             needs=["rollcalls.json", "site/session/H"],
             produces=["site/session/nobill"],
             note="rules suspensions, appeals of the chair, members allowed to go on, "
                  "and misc votes, each with the kind of question and a link to the "
                  "Journal's words on its day, and to the committee's report where the "
                  "vote was on one"),

        # EVERY ROLL CALL SINCE 1999, A FILE A TERM (the data stage of the votes
        # search, 12 November 2026): rows and one-character ballots, for a page
        # that does not exist yet. Reads rollcalls.json and, one ballot at a
        # time, data/member_votes.json; asks nobody anything.
        Step("a file a term of every roll call, with its close-vote count and ballots",
             ["build_votes.py", "--site", "site"],
             needs=["rollcalls.json", "data/member_votes.json"],
             produces=["site/votes"],
             note="votes/<term>.json: a row a roll call, both chambers and the votes on no "
                  "bill, with the counted tally, the stated one where it differs, and how "
                  "many voters would have had to switch to change the outcome; "
                  "votes/ballots-<term>.json: a letter a member for each roll call"),

        # THE VOTES PAGE (12 November 2026): /votes, which searches those files.
        # The page is its heading and a lead; app.js draws the rest. After the
        # files it reads, and writes its own sitemap entry.
        Step("the votes page",
             ["build_votes_page.py", "--site", "site", "--base", a.base],
             needs=["site/votes"],
             produces=["site/votes.html"],
             note="/votes: every roll call from 1999, searched by the bill search's own matcher, "
                  "with filters for term, chamber, date, result, margin, kind and member"),

        # THE HOUSE AND SENATE AS COMMITTEES OF THE WHOLE (the person, 9 and
        # 10 October 2026): a card at the top of each column of /committees
        # and a page for each chamber's session days, after both chambers'
        # session pages, whose term files it reads. build_committees writes
        # the page with an empty slot in each column, and this fills it.
        Step("the House's and the Senate's session days, as committees",
             ["build_full_sessions.py", "--site", "site", "--base", a.base],
             needs=["site/committees.json", "site/session/S", "site/session/H"],
             produces=["site/session/house.html", "site/session/senate.html"],
             note="a card for each chamber at the top of its column of "
                  "/committees, and its page of session days, term by term"),

        # AFTER the committees, whose codes turn a committee name on a card
        # into a link to its page, and after the sitemap exists so the weeks
        # can be appended to it the way every other builder appends.
        Step("a page for every week of the General Court",
             ["build_calendar.py", "--site", "site", "--base", a.base],
             needs=["site/committees.json", "proceedings.csv"],
             produces=["site/calendar.html"],
             note="the hearings, work and executive sessions and floor "
                  "sittings of one week, on one page, with the weeks either "
                  "side a link away -- and sitting days listed at all, which "
                  "nothing else on the site does because every listing is "
                  "keyed on a committee and the floor has none"),

        # LIVE NOW (the live layer's PATCHES.md 1, applied for the 11
        # November train): /live from the Calendar's own cards, so after
        # the week pages. It asks no network; live.js, in the reader's
        # browser, adds what is streaming.
        Step("Live Now: /live and its schedule, from the Calendar's own cards",
             ["build_live.py", "--site", "site", "--base", a.base],
             needs=["site/calendar.html", "proceedings.csv"],
             produces=["site/live.html", "site/live/schedule.json", "site/live.js", "site/live.css", "site/live-past.js"],
             note="today's meetings and the next four weekdays', each with the Calendar's card; "
                  "live.js adds what is streaming; under them, the past recordings and their search"),

        # THE FEEDS ARE WRITTEN BEFORE THE PAGE THAT DOCUMENTS THEM.
        # This pair used to run the other way round, and the consequence was
        # not a crash: site/data.html simply contained the word "feed" zero
        # times, because at the moment it was written there were no feed files
        # on disk to count. 704 of them, across five families, published and
        # undocumented. The two steps share nothing -- build_feeds names
        # data.html, the manifest and exports zero times; build_exports names
        # feed zero times; neither mentions the sitemap -- so the order is
        # free, and this is the order that lets the page tell the truth.
        # --allow-prune is the New term night's (nightly.py --new-term), when
        # the last term's moving bills stop being current and more than a
        # quarter of a feed folder can rightly go at once. Never otherwise.
        # And the changes files the email sender reads (follow_changes.py),
        # from the same items; the night's verdict says when there are none.
        Step("RSS feeds",
             ["build_feeds.py", "--site", "site", "--base", a.base]
             + (["--allow-prune"] if getattr(a, "allow_prune", False) else []),
             needs=["site/meta.json"],
             produces=["site/feed/all.xml", "site/changes/current.json"],
             note="following a bill without an account, an email address or a "
                  "list that could leak"),

        Step("bulk downloads",
             ["build_exports.py", "--site", "site", "--base", a.base],
             needs=["site/meta.json", "site/feed/all.xml"],
             produces=["site/data/manifest.json", "site/data.html"],
             note="the same record as CSV, for anybody who would rather work "
                  "with it than read it, and the page that describes both the "
                  "tables and the feeds. It runs in the pipeline rather than "
                  "by hand because an export nobody rebuilds is worse than "
                  "no export: it looks current and is not"),

        # THE MODEL OF PEOPLE, OFFICES, TERMS, DISTRICTS AND ELECTIONS (the owner's yes of
        # 16 November 2026 to the design's question 1; src/lib/entities.py). Last, because it
        # reads what the steps above have just written -- the district table, the site data's
        # roster and officers, the members-elect, and site/data/people.json, which the bulk
        # downloads write; and, to resolve every district they print by its district table,
        # the town search and the district map's data -- with the hand files and
        # generated/careers.json, and it writes
        # data/entities/ and nothing else: never site/, so nothing of it is published. Nothing
        # reads it yet; preflight holds that each of today's files is a view of it. Optional,
        # because no page waits on it -- though check_site still fails a night on any failed
        # step, which is why the step stops only where a file it needs is missing or will not
        # read, and says the rest (build_entities.build), and the model's check of the built
        # site fails on what it says is wrong.
        Step("people, offices, terms, districts and elections, as one model",
             ["build_entities.py", "--out", "data/entities"],
             needs=["site/data/manifest.json", "site/meta.json", "site/districts.json",
                    "generated/careers.json"],
             produces=["data/entities/manifest.json"], optional=True,
             note="every person, office, district, place, term, tenure, contest and candidacy "
                  "the files on disk describe, a file a kind, about 2.2 MB; read by nothing "
                  "yet, and never published"),
    ]


# What a second run that was not needed says, on its own line of the build
# and in site/build.json. Its status there is NOT_NEEDED and not "skipped":
# check_site.py warns of every skipped step, and this one is skipped on
# purpose on every local build.
NOT_NEEDED = "not needed"
IDLE = ("no network step between this and the script's last run, so there is "
        "nothing new for it to pick up")


def second_run_idle(steps, i, started=None):
    """Whether steps[i], a second run of its script (again=True), has
    nothing to pick up: no network step between it and the last run of the
    same script.

    `started` is the indexes of the steps the build has actually started.
    Given it, this is the build's own answer: a network step that was
    skipped for a missing input fetched nothing. Without it, it is the
    plan's (--dry-run): a network step listed between them counts.
    """
    s = steps[i]
    if not s.again:
        return False
    last = next((j for j in range(i - 1, -1, -1) if steps[j].args[0] == s.args[0]), None)
    if last is None or (started is not None and last not in started):
        return False        # no first run to have done the work: run it
    return not any(steps[j].network and (started is None or j in started)
                   for j in range(last + 1, i))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", help="accepted so `publish YOURKEY` keeps "
                                  "working, and ignored: the video index "
                                  "reads the key from secrets.json")
    ap.add_argument("--session", default=str(build_date.today().year))
    ap.add_argument("--base", default="https://graniterecord.org")
    ap.add_argument("--archive", default="nh-archive")
    ap.add_argument("--with-superseded", action="store_true",
                    help="also run steps a newer one has replaced")
    ap.add_argument("--local", action="store_true",
                    help="skip every step that touches the network")
    ap.add_argument("--no-captions", action="store_true",
                    help="skip the steps that read caption files, on a machine "
                         "that holds none (GitHub's)")
    ap.add_argument("--allow-prune", action="store_true",
                    help="let build_feeds remove more than a quarter of a feed folder: "
                         "the New term night's, and only that one")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--cold", action="store_true",
                    help="read no cache: every step works everything out afresh, and what it "
                         "works out is still kept for the next build (build_cache.py). The "
                         "New term run's build")
    ap.add_argument("--keep-going", action="store_true",
                    help="carry on past a failed required step")
    ap.add_argument("--no-record", action="store_true",
                    help="record nothing of what each step reads and writes (build_io.py): the "
                         "build that shows the record changes nothing it builds")
    ap.add_argument("--front-end", action="store_true",
                    help="put a change to app.css, components.js, app.js or find.js into the site the "
                         "last full build made, in seconds; refuses, and says why, when "
                         "anything else has moved since that build (front_end.py)")
    a = ap.parse_args()
    # THE FAST PATH (decision D24, 9 October 2026): no step of the plan runs
    # unless front_end.py says which and why. It holds the build's lock
    # itself. Started as a script, as a step is, so that nothing it imports
    # is imported by the build.
    if a.front_end:
        sys.exit(child.run([sys.executable, _paths.script("front_end.py")]
                           + (["--dry-run"] if a.dry_run else [])).returncode)

    # THE BUILD'S ONE TERM, decided here, as the plan is made (settle_term),
    # and a cold build's word to every step (build_cache.cold).
    a.term = settle_term(a.dry_run)
    if a.cold:
        os.environ[build_cache.COLD] = "1"
    steps = plan(a)
    if a.local:
        steps = [s for s in steps if not s.network]
    # ONE WORKER FOR THE GENERAL COURT, and it may be the lane. While
    # archive/.lock is held -- watchers/gc_lane.py fetching the archive for
    # days -- or a refusal is on file, a full build's network steps would be
    # a second fetcher asking the same address, which is how it was blocked
    # the second time: `publish YOURKEY` beside the lane. They are skipped,
    # and said so. The YouTube video index is another host and still runs.
    gc_busy = [w for w, p in (("archive/.lock is held (the General Court "
                               "lane, or another fetch)", "archive/.lock"),
                              ("archive/refused.json is on file",
                               "archive/refused.json")) if Path(p).exists()]
    if gc_busy and any(s.network for s in steps):
        held = [s for s in steps if s.network
                and "fetch_channel_index.py" not in s.args[0]]
        steps = [s for s in steps if s not in held]
        print(f"  {'; '.join(gc_busy)}: skipping {len(held)} step(s) that "
              f"would ask the General Court -- " + ", ".join(s.name for s in held))
    # THE CHAIR'S BOUNDARIES ARE READ WHERE THE CAPTIONS ARE, and the log says
    # when they are not here: see captions_elsewhere.
    marker = [s for s in steps if "segment_markers.py" in s.args[0]]
    if marker:
        why = captions_elsewhere()
        if why:
            steps = [s for s in steps if s not in marker]
            print(f"  skipping '{marker[0].name}': {why}")
    # AND WHAT THE LAST BUILD LEFT, which this one reads before rewriting it.
    strict, missing, unreadable = carried_problems()
    for p, why in missing:
        print(f"  {'MISSING' if strict else 'WARNING'}: no {p} here -- {why}")
    for p, err in unreadable:
        print(f"  UNREADABLE: {p} will not parse ({err}); the step that reads it "
              "would take it for empty and write back only what it made")
    if (strict and missing) or unreadable:
        print(f"\n{'WOULD STOP' if a.dry_run else 'STOPPED'}: "
              + (f"this folder is built from the nightly's kit ({KIT_RECORD} is "
                 f"here, or GITHUB_ACTIONS is set) and {len(missing)} of the "
                 "outputs a build reads before it rewrites them did not arrive. "
                 "cloud_kit.json lists them and the laptop's `cloud.py seed-kit` "
                 "sends them. " if strict and missing else "")
              + (f"{len(unreadable)} carried output(s) will not parse; restore "
                 "them from the bucket's kit/ or replaced/. " if unreadable else "")
              + "Built without them the site changes and nothing fails.")
        if not a.dry_run:
            sys.exit(1)
    # A STEP THAT CANNOT RUN SAYS SO. This one used to disappear without a
    # word -- `if not a.key: steps = [s for s in steps if
    # "fetch_channel_index.py" not in s.args[0]]`, no print -- four lines
    # under the branch above, which names every step it holds. A build on a
    # machine with a perfectly good secrets.json therefore dropped the video
    # index and reported nothing wrong, and the plan printed by --dry-run did
    # not list it either, so there was nowhere to notice it from.
    #
    # The key is no longer a step argument, so what decides now is the file
    # the key actually lives in.
    if a.key:
        print("  --key was given and is ignored: a key on a command line is "
              "visible to every process on the machine (see keys.py), so the "
              "video index reads secrets.json. Put the key there.")
    vid = [s for s in steps if "fetch_channel_index.py" in s.args[0]]
    if vid and not Path("secrets.json").exists():
        steps = [s for s in steps if s not in vid]
        print("  no secrets.json: skipping the video index -- the one step "
              "here that needs the YouTube key. Copy secrets.example.json to "
              "secrets.json and fill it in.")
    if not a.with_superseded:
        dropped = [s for s in steps if s.superseded]
        steps = [s for s in steps if not s.superseded]
        for s in dropped:
            print(f"  skipping '{s.name}' -- a newer step covers it. "
                  "--with-superseded runs it anyway.")
    # GITHUB'S MACHINE HAS NO CAPTION FILES, and a step that reads them there
    # does not fail -- it finds nothing, which is worse. segment_markers keys
    # its cache on each caption file's size and date, so with none it would
    # work out every recording again from whatever else it could find, and
    # published timestamps would change without the comparison against
    # review/ground_truth.csv that CLAUDE.md requires first. So the step is skipped,
    # by name, and candidate_segments.json is the kit's -- the night's own file,
    # which livestreams.py --markers adds the night's new recordings to.
    if a.no_captions:
        dropped = [s for s in steps if s.captions]
        steps = [s for s in steps if not s.captions]
        for s in dropped:
            print(f"  skipping '{s.name}' -- --no-captions: this machine holds "
                  "no caption files, so what it made last on the laptop stands")

    print(f"{len(steps)} steps, session {a.session}")
    print(f"the term: {a.term}, read off the installed files and handed to every step as "
          f"{terms.ENV}" if a.term else
          "the term: none, as no session file here names a year; no step is handed one")
    if build_cache.cold():
        print("cold: no step reads the build's cache; what each works out is kept for the next")
    print()
    if a.dry_run:
        strict = kit_build()
        for i, s in enumerate(steps, 1):
            miss = s.missing()
            try:
                _paths.script(s.args[0])
                lost = ""
            except LookupError as e:
                lost = str(e)
            flag = (f"WOULD FAIL: {lost}" if lost else
                    (("would fail, the kit's build may not skip it: missing "
                      if strict and s.kit_required else "SKIP, missing ")
                     + ", ".join(miss)) if miss else
                    f"{NOT_NEEDED}: {IDLE}" if second_run_idle(steps, i - 1) else "run")
            print(f"{i:>2}. {s.name}")
            print(f"    python3 {' '.join(s.args)}")
            print(f"    {flag}" + (f"  ({s.note})" if s.note else ""))
        return

    # NOTHING BELOW THIS LINE MAY RUN TWICE AT ONCE. --dry-run returns above
    # and never reaches here, so listing the plan while a build runs is fine.
    with building():
        # WHAT THIS BUILD IS BUILT FROM (build_inputs.py), for the fast path
        # (`--front-end`), which may build on site/ only while nothing it was
        # built from has moved. The last build's record goes first: from here
        # on site/ is not what it describes. _run_steps stops the process
        # where the build fails, so a record is written only of one that ended
        # well. Taken where the build is the laptop's; GitHub's machine has
        # no use for one.
        keep = not kit_build()
        if keep:
            build_inputs.forget()
            before = build_inputs.state()
            commit, dirty = build_inputs.git_head()
        _run_steps(steps, a)
        if keep and Path("site").exists():
            record_build(before, a, commit, dirty)


def record_build(before, a, commit, dirty):
    """build_inputs.record, with what this build was asked to do, and what
    the fast path reads of the code the build reads in part (front_end.py
    --facts, asked of the script as a step would be)."""
    r = child.run([sys.executable, _paths.script("front_end.py"), "--facts"],
                  capture_output=True, text=True)
    try:
        facts = json.loads(r.stdout) if r.returncode == 0 else None
    except ValueError:
        facts = None
    stated = build_date.stated()
    return build_inputs.record(before, {
        "session": a.session, "base": a.base, "archive": a.archive,
        "local": a.local, "no_captions": a.no_captions,
        "with_superseded": a.with_superseded,
        "date_stated": build_date.today().isoformat() if stated else None,
        "date_env": os.environ.get(build_date.ENV) if stated else None,
        "hashseed": os.environ.get("PYTHONHASHSEED")},
        facts, site=Path("site"), commit=commit, dirty=dirty)


# A STEP THAT EXITS ZERO HAVING MADE NOTHING. Five separate times a build
# finished green and published less than it should (CLAUDE.md, "Silence is not
# success"). Every step declares what it produces=, and until this a declared
# output was only ever used to order the plan. After a step that exits zero:
#   - a declared output that is missing, a file of zero bytes, or a folder with
#     no file in it FAILS the step (a skipped optional step: a warning);
#   - one that is "{}", "[]" or "null", or has shrunk to under half of what it
#     was before the step (of at least SHRUNK_FROM bytes, or files for a folder),
#     is WARNED of in the log and in site/build.json -- a rebuilt file may
#     honestly be small, and a person decides, so it does not stop a night.
SHRUNK_FROM = 2048
SHRUNK_FILES = 20


def _measure(p):
    """(size in bytes, or file count for a folder; None where it is not there)"""
    p = Path(p)
    if p.is_dir():
        return sum(1 for f in p.rglob("*") if f.is_file())
    if p.is_file():
        return p.stat().st_size
    return None


def _before_outputs(step):
    return {str(p): _measure(p) for p in step.produces}


def output_problems(step, before):
    """(failures, warnings), each a list of sentences, for a step that exited
    zero. `before` is what _before_outputs saw ahead of it."""
    bad, warn = [], []
    for p in step.produces:
        now, was = _measure(p), before.get(str(p))
        if now in (None, 0) and str(p) in step.sometimes:
            continue
        if now is None:
            bad.append(f"{p} was not made")
        elif now == 0:
            bad.append(f"{p} is " + ("a folder with no file in it" if Path(p).is_dir()
                                      else "empty (0 bytes)"))
        else:
            if Path(p).is_file() and now < 64:
                try:
                    txt = Path(p).read_text(encoding="utf-8", errors="replace").strip()
                except OSError:
                    txt = "x"
                if txt in ("", "{}", "[]", "null"):
                    warn.append(f"{p} holds only {txt or 'nothing'!r}")
            floor = SHRUNK_FILES if Path(p).is_dir() else SHRUNK_FROM
            if was is not None and was >= floor and now < was / 2:
                unit = "files" if Path(p).is_dir() else "bytes"
                warn.append(f"{p} shrank from {was:,} to {now:,} {unit}")
    if step.optional and bad:
        warn, bad = bad + warn, []
    return bad, warn


# WHAT EACH STEP READ AND WROTE, KEPT AND SAID (build_io.py). The log carries
# every step's whole record; site/build.json, which every deployment serves
# and the night reads a megabyte of at most, carries the counts, the log's
# sha256 and up to IO_KEPT of the warnings; the build's output prints IO_SAID.
IO_KEPT = 20
IO_SAID = 12


def io_record(steps, results, records, a, io_secs=0.0):
    """The build's record of reads and writes: build_io.LOG written, each
    result given its step's counts, and the digest for site/build.json."""
    t = time.time()
    by_name = {s.name: s for s in steps}
    status = {r["step"]: r["status"] for r in results}
    ran = [(name, [str(n).replace("\\", "/") for n in by_name[name].needs],
            [str(p).replace("\\", "/") for p in by_name[name].produces],
            {p.replace("\\", "/") for p in by_name[name].sometimes}, rec)
           for name, rec in records.items() if status.get(name) == "ok"]
    said = build_io.findings(ran, carried=[p for p, _, _ in CARRIED])
    for r in results:
        if r["step"] in records:
            r["io"] = build_io.counts(records[r["step"]])
    doc = {"format": build_io.FORMAT, "day": build_date.today().isoformat(),
           "term": getattr(a, "term", "") or "",
           "steps": [{"step": name, "status": status.get(name), "script": by_name[name].args[0],
                      "args": by_name[name].args[1:],
                      "needs": [str(n).replace("\\", "/") for n in by_name[name].needs],
                      "produces": [str(p).replace("\\", "/") for p in by_name[name].produces],
                      "record": rec} for name, rec in records.items()],
           "writers": build_io.shared_writers([(n, rec) for n, _ne, _pr, _so, rec in ran]),
           "warnings": said}
    sha, size = build_io.write_log(doc)
    return {"file": build_io.LOG.as_posix(), "sha256": sha, "bytes": size,
            "steps": len(records), "processes": sum(rec["processes"] for rec in records.values()),
            "seconds": round(io_secs + time.time() - t, 1), "warned": len(said),
            "warnings": said[:IO_KEPT]}


def shadow_record(shadow, results, failed=()):
    """This build's shadow keys, of the named steps that ran well, written to
    shadow_keys.THIS and compared with the last real night's (shadow_keys.KEPT):
    (the digest for site/build.json, the lines the build prints)."""
    t = time.time()
    ok = {r["step"] for r in results if r["status"] == "ok"}
    for name in [n for n in shadow.steps if n not in ok]:
        del shadow.steps[name]
    doc = shadow.document(run=os.environ.get("GITHUB_RUN_ID", ""),
                          commit=os.environ.get("GITHUB_SHA", ""))
    size = shadow_keys.write(doc)
    cmp = shadow_keys.compare(doc, shadow_keys.read())
    said = shadow_keys.said(cmp) + [f"shadow keys: not worked out for {f}" for f in failed]
    digest = shadow_keys.digest(cmp, size, shadow.seconds + time.time() - t)
    if failed:
        digest["failed"] = list(failed)[:5]
    return digest, said


def _run_steps(steps, a):
    # A STATED DAY IS SAID, AND RECORDED. build_date.py lets a build be given
    # the day to say it was made on, so that two builds can be compared file
    # for file. Such a build cites a day that may not be today, so it says so
    # here, where the person running it is looking, and in build.json below.
    if build_date.stated():
        print(f"NOTE: {build_date.ENV} is set, so every page of this build says it "
              f"was built on {build_date.today().isoformat()}. That is for comparing "
              "two builds, not for publishing one.\n")
    results, failed = [], None
    started = set()         # the steps that were run, by their place in the plan
    # WHAT EACH STEP READ AND WROTE (build_io.py): a folder a step, outside the
    # working folder, that its processes write their records to, joined into
    # `records` once the step is done; --no-record makes none.
    io_root = (None if getattr(a, "no_record", False)
               else Path(tempfile.mkdtemp(prefix="gr-build-io-")))
    records, io_secs = {}, 0.0
    # THE SHADOW KEYS (shadow_keys.py): each step the design names as cacheable,
    # keyed from its record as it finishes. Nothing is taken from any cache.
    shadow = (shadow_keys.Keys(getattr(a, "term", "") or "", frozen_manifests(),
                               build_date.today().isoformat())
              if io_root is not None else None)
    shadow_failed = []
    t0 = time.time()
    for i, s in enumerate(steps, 1):
        miss = s.missing()
        if miss and s.kit_required and kit_build():
            why = (f"missing {', '.join(miss)}, and on the kit's build this step may "
                   "not be skipped: cloud_kit.json must bring it")
            print(f"[{i}/{len(steps)}] {s.name} — FAILED, {why}")
            results.append({"step": s.name, "status": "failed", "missing": miss,
                            "error": why})
            failed = s.name
            if not a.keep_going:
                break
            continue
        if miss:
            print(f"[{i}/{len(steps)}] {s.name} — SKIPPED, missing {', '.join(miss)}")
            results.append({"step": s.name, "status": "skipped",
                            "missing": miss})
            continue
        if second_run_idle(steps, i - 1, started):
            print(f"[{i}/{len(steps)}] {s.name} — {NOT_NEEDED}: {IDLE}")
            results.append({"step": s.name, "status": NOT_NEEDED, "reason": IDLE})
            continue
        print(f"[{i}/{len(steps)}] {s.name}", flush=True)
        st = time.time()
        started.add(i - 1)
        outputs_before = _before_outputs(s)
        # THE STEP'S SCRIPT IS FOUND BY ITS BARE NAME (_paths.script), in
        # whichever code folder holds it, so the plan's names -- and the
        # dry-run's -- stay the same when a file moves under src/. One that
        # cannot be found, or is found twice, fails its step in those words.
        io_dir = None
        if io_root is not None:
            io_dir = io_root / f"{i:02d}"
            io_dir.mkdir()
            # A keyed step's processes keep the bytes of what they read and then changed,
            # but of what an earlier keyed step wrote and the shadow knows already.
            if shadow is not None and shadow_keys.kind(s.args):
                (io_dir / build_io.KEYED).write_text(json.dumps(shadow.known_paths()),
                                                     encoding="utf-8")
        try:
            cmd = [sys.executable, _paths.script(s.args[0])] + s.args[1:]
        except LookupError as e:
            r = subprocess.CompletedProcess(s.args, 1, "", str(e))
        else:
            r = child.run(cmd, capture_output=True, text=True,
                          **({"env": {build_io.ENV: str(io_dir)}} if io_dir else {}))
        secs = round(time.time() - st, 1)
        if io_dir is not None:
            # The record observes: one that cannot be joined is said, and stops nothing.
            t_io = time.time()
            try:
                records[s.name] = build_io.merge(io_dir, ".")
            except Exception as e:                              # noqa: BLE001
                print(f"      the record of what it read and wrote could not be joined: "
                      f"{type(e).__name__}: {e}")
            shutil.rmtree(io_dir, ignore_errors=True)
            io_secs += time.time() - t_io
            # ... and its shadow keys, now, before a later step changes what it read; or,
            # for a step that is not keyed, what it wrote over what a keyed one made.
            if shadow is not None and s.name in records:
                try:
                    if r.returncode == 0 and shadow_keys.kind(s.args):
                        shadow.step(s.name, s.args, records[s.name])
                    else:
                        shadow.saw(records[s.name])
                except Exception as e:                          # noqa: BLE001
                    shadow_failed.append(f"'{s.name}': {type(e).__name__}: {e}")
                    shadow.saw(records[s.name])
        bad, warn = output_problems(s, outputs_before) if r.returncode == 0 else ([], [])
        if bad:
            why = "exited 0 but " + "; ".join(bad)
            print(f"      FAILED after {secs}s: {why}")
            results.append({"step": s.name, "status": "failed", "seconds": secs,
                            "error": why})
            failed = s.name
            if not a.keep_going:
                break
            continue
        if r.returncode == 0:
            tail = [l for l in r.stdout.strip().splitlines() if l.strip()][-3:]
            for l in tail:
                print(f"      {l}")
            print(f"      done in {secs}s")
            for w in warn:
                print(f"      WARNING {w}")
            results.append({"step": s.name, "status": "ok", "seconds": secs,
                            **({"warnings": warn} if warn else {})})
        else:
            print(f"      FAILED after {secs}s")
            print("      " + (r.stderr.strip().splitlines() or ["no error text"])[-1])
            results.append({"step": s.name, "status": "failed", "seconds": secs,
                            "error": r.stderr.strip()[-800:]})
            if s.optional:
                print("      this step is optional; carrying on")
                continue
            failed = s.name
            if not a.keep_going:
                break

    total = round(time.time() - t0, 1)
    site = Path("site")
    # THE TERM THE BUILD WAS OF, beside what its day and its bill index say
    # (term_record): read after the steps, from what they made.
    term = term_record(getattr(a, "term", "") or "", site)
    # ... and what each step read and wrote, against what the plan says, which
    # stops nothing: a record that cannot be kept is said in build.json.
    io = None
    if io_root is not None:
        try:
            io = io_record(steps, results, records, a, io_secs)
        except Exception as e:                                  # noqa: BLE001
            io = {"file": None, "failed": f"{type(e).__name__}: {e}", "warned": 0,
                  "warnings": [], "steps": len(records), "processes": 0, "seconds": 0}
        shutil.rmtree(io_root, ignore_errors=True)
    # ... and what a cache would have done with tonight's keys, which stops nothing either.
    shade, shade_said = None, []
    if shadow is not None:
        try:
            shade, shade_said = shadow_record(shadow, results, shadow_failed)
        except Exception as e:                                  # noqa: BLE001
            shade = {"file": None, "failed": f"{type(e).__name__}: {e}"}
            shade_said = [f"shadow keys: none kept: {shade['failed']}"]
    if site.exists():
        site.mkdir(exist_ok=True)
        (site / "build.json").write_text(json.dumps({
            "finished": datetime.now().isoformat(timespec="seconds"),
            "session": a.session, "seconds": total,
            "ok": failed is None, "steps": results, "term": term,
            # What the steps read and wrote (io_record); none with --no-record.
            **({"io": io} if io is not None else {}),
            # What a cache would have done (shadow_record); none with --no-record.
            **({"shadow_keys": shade} if shade is not None else {}),
            # Only for a build that read no cache, as below.
            **({"cold": True} if build_cache.cold() else {}),
            # Only where the day was stated, so an ordinary build's record is
            # as it always was. "finished" stays the clock's: it is when this
            # run ended, which a stated day does not change.
            **({"date_stated": build_date.today().isoformat()}
               if build_date.stated() else {})}, indent=2), encoding="utf-8")

    print(f"\n{'-' * 58}")
    ok = sum(1 for r in results if r["status"] == "ok")
    sk = sum(1 for r in results if r["status"] == "skipped")
    fl = sum(1 for r in results if r["status"] == "failed")
    print(f"{ok} ran, {sk} skipped, {fl} failed, {total}s total")
    for line in term.get("said") or []:
        print(f"the term: {line}")
    if io is not None and io.get("failed"):
        print(f"the record of what each step read and wrote was not kept: {io['failed']}")
    elif io is not None:
        print(f"the record of what each step read and wrote: {io['file']}, {io['steps']} steps, "
              f"{io['processes']} processes, {io['seconds']}s"
              + (f"; {io['warned']} thing(s) it says against the plan:" if io["warned"] else ""))
        for w in io["warnings"][:IO_SAID]:
            print(f"  the record: {w}")
        if io["warned"] > IO_SAID:
            print(f"  and {io['warned'] - IO_SAID} more: python3 src/lib/build_io.py lists them")
    for line in shade_said:
        print(line)
    warned = [r for r in results if r.get("warnings")]
    if warned:
        print(f"{len(warned)} step(s) finished with a warning about their output: "
              + ", ".join(r["step"] for r in warned))
    if failed:
        print(f"\nStopped at: {failed}")
        print("Fix that and rerun. Steps before it are cached or idempotent, so a "
              "rerun is cheap.")
        sys.exit(1)
    if sk:
        print("\nSkipped steps were missing an input file. That is expected on a "
              "first run or with --local; check the list above if something you "
              "wanted is not on the site.")
    print("\nsite/build.json records what ran, and the site reads it to say how "
          "fresh the data is.")


if __name__ == "__main__":
    main()
