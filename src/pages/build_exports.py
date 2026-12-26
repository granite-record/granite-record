#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-10.83
"""
The record as CSV, for anyone who wants to work with it rather than read it.

    python3 src/pages/build_exports.py --site site

WHY

Everything this site knows is already published as JSON, and JSON is a fine
answer for a program and a poor one for a person with a spreadsheet and a
question. Somebody building a scorecard, checking a claim about a member's
votes, or teaching a class should not have to learn how the bill index is
shaped or which of nineteen per-term files to fetch first. A CSV opens in
anything.

WHAT IT REFUSES TO DO

It writes no file over the host's limit. Cloudflare Pages rejects anything
past 25 MiB, and the member votes were 437,702 rows and 27.9 MB in one piece --
which would have failed at deploy time, after a five-minute build, with an
error about a file rather than about a decision. So the votes are split by
term, and every table's size is checked against the cap before it is written
rather than after.

It also states row counts and column names in a manifest beside the files, so
a program can discover what is here in one request instead of guessing from
filenames.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import csv
import io
import json
import re
import tokenize

import api_db
import api_records
import ballot_source as BS
import bill_order as BO
import build_date
import past_sponsors as PSP
import shell
import site_read as SR
import text_sponsors as TS
import who_sat as WS
# The month the General Court's YouTube channels begin, as the About page and
# the bill pages say it: one constant, so the three cannot drift apart.
from about_figures import STREAM_START_WORDS
import about_figures

# Cloudflare Pages refuses a file larger than this. Checked before writing,
# because the alternative is finding out during a deploy.
CAP = 25 * 1024 * 1024
SAFE = int(CAP * 0.9)          # leave room; a term grows through a session


def load(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write(out, name, columns, rows, what):
    """One table, with its size checked before it is a deploy's problem."""
    p = out / name
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(columns)
        n = 0
        for r in rows:
            w.writerow(r)
            n += 1
    size = p.stat().st_size
    flag = "  OVER THE 25 MiB CAP" if size > SAFE else ""
    print(f"  {name:<28} {n:>9,} rows  {size / 1e6:>7.1f} MB{flag}")
    return {"file": name, "rows": n, "bytes": size,
            "columns": list(columns), "what": what,
            "over_cap": size > SAFE}


# The columns of bills.csv that are not filled for every term, and are not
# meant to be. Measured rather than asserted: see coverage() below.
SPARSE = ["sponsor", "committee", "topic", "passage"]


def chamber_offered():
    """{(term, bill)} of resolutions the chamber itself offered, from
    resolution_sponsors.py's resolution_bodies.json; set() where it is not
    here. Alice, 9 November 2026: the body is the sponsor, so they count as
    covered in the Sponsor column, as never-referred bills do in Committee."""
    p = Path("resolution_bodies.json")
    if not p.exists():
        return set()
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return set()
    return {(t, b) for t, bs in d.items() for b in bs}


def coverage(out, none_on_record=None, by_chamber=None):
    """How much of each sparse column is actually there, per term.

    A CSV with an empty column reads as a bug unless something says
    otherwise, and somebody writing a scorecard off sponsors would find them
    for 4,085 bills of 33,683 and reasonably conclude the file was broken.

    It is not broken; the General Court's own search gives a title and a
    status for every bill back to 1989 and gives sponsors only for the recent
    terms, and the archived dockets that carry the rest are still being
    fetched one term at a time. Publishing the shape of that is the
    difference between a gap and a defect.
    """
    import csv as _csv
    path = out / "bills.csv"
    if not path.exists():
        return []
    per, totals = {}, {}
    none = unreferred_bills() if none_on_record is None else none_on_record
    body = chamber_offered() if by_chamber is None else by_chamber
    with path.open(encoding="utf-8", newline="") as fh:
        for r in _csv.DictReader(fh):
            term = r.get("term") or ""
            totals[term] = totals.get(term, 0) + 1
            row = per.setdefault(term, dict.fromkeys(SPARSE + ["committee_none", "sponsor_body"], 0))
            for c in SPARSE:
                if (r.get(c) or "").strip():
                    row[c] += 1
            # A blank committee is a gap only where the record does not show
            # the bill never had one.
            if not (r.get("committee") or "").strip() and never_referred(r, none):
                row["committee_none"] += 1
            bill = (r.get("bill") or r.get("id") or "").replace(" ", "").upper()
            if not (r.get("sponsor") or "").strip() and (term, bill) in body:
                row["sponsor_body"] += 1
    return [{"term": term, "bills": totals[term],
             **{c: per[term][c] for c in SPARSE},
             "committee_none": per[term]["committee_none"],
             "sponsor_body": per[term]["sponsor_body"]}
            for term in sorted(totals) if term]


# A status that says the bill was never introduced, so never referred, whatever
# the docket's "To Be Introduced ... and Referred to X" row says of its plan.
NEVER_INTRODUCED = ("not introduced", "withdrawn", "refused introduction")


def unreferred_bills():
    """{(term, bill)} the dockets show were never sent to a committee; set()
    where the dockets are not on this disk (a fixture build, a fork)."""
    try:
        import referrals
        return referrals.unreferred()
    except Exception as e:                          # no docket is not a failure
        print(f"  committee coverage: no docket read ({e}); "
              f"no blank committee is counted as none on record")
        return set()


def never_referred(row, none):
    """Whether a blank-committee row of bills.csv is a bill the record shows
    never had a committee: never introduced, or its docket names no referral."""
    status = (row.get("status") or "").strip().lower()
    return status.startswith(NEVER_INTRODUCED) or \
        ((row.get("term") or "", (row.get("bill") or "").upper()) in none)


def bills(out, site):
    # Every bill's row, from the term files the pages read (site_read). It
    # stops where there is none: this read [] from a missing file and would
    # have written a bills.csv of no bills.
    idx = SR.bill_index_or_stop(site, "build_exports.py")
    # chapter goes last so a reader who counted columns before it existed
    # still finds each one where it was -- and chip after it, for the same
    # reason. chip is a column of its own rather than a new meaning for
    # status: status keeps how the bill stands or ended ("Killed", "Vetoed,
    # override failed"), and chip is the word its card shows
    # (build_site_v2.chip_word, 5 October 2026).
    cols = ["term", "year", "bill", "title", "sponsor", "committee", "topic",
            "status", "outcome", "passage", "roll_calls", "chapter", "chip"]
    rows = ([b.get("term", ""), b.get("year", ""), b.get("id", ""),
             b.get("title", ""), b.get("sponsor", ""),
             "; ".join(b.get("committees") or ([b["committee"]]
                                               if b.get("committee") else [])),
             b.get("topic", ""), b.get("status", ""), b.get("kind", ""),
             # Five characters: where it started and each stop it reached.
             # Documented on the data page rather than left as a code.
             b.get("passage", ""), b.get("nrc", 0), b.get("chapter", ""),
             b.get("chip", "")]
            # By term, then by number as the site lists bills. As text,
            # HB1003 was row 38 of 2025-2026 and HB103 row 67.
            for b in sorted(idx, key=lambda b: (str(b.get("term")),
                                                BO.bill_key(b.get("id")))))
    return write(out, "bills.csv", cols, rows,
                 "Every bill of every term: title, sponsor, committee, "
                 "outcome, how far it got, and the chapter of the laws it "
                 "became. Rows run by term, then by bill in the order the "
                 "site lists them: HB, HR, HCR, CACR, SB, SR, SCR, HJR, SJR, "
                 "then any other kind, each by its number counted as a "
                 "number, so HB 103 comes "
                 "before HB 1003. sponsors.csv and proceedings.csv order "
                 "their bill column the same way.")


def legislators(out, site, person_of=None):
    # THE MEMBERS SITTING NOW (who_sat.sitting_now; the owner, 5 December 2026: "Switch them
    # now"): from the day after Organization Day until the roster turns, as the election left
    # them. id is the table's key, and a new member has none until the General Court numbers
    # them (members_ids): they join the table then.
    legs = members_ids(site)
    # No phone column (22 October 2026): a legislator's number is often their
    # own (build_site_v2, NO TELEPHONE FOR A LEGISLATOR).
    # person last (30 October 2026, the data API's branch 2): the person
    # number people.json joins every one of a member's numbers to, so that a
    # reader who counts columns finds each of the others where it was.
    person_of = person_of or {}
    cols = ["id", "name", "chamber", "party", "district", "county", "email",
            "committees", "bills_sponsored", "recorded_votes", "person"]
    rows = ([m.get("id", ""), m.get("display_full") or m.get("name", ""),
             "Senate" if m.get("chamber") == "S" else "House",
             m.get("party", ""), m.get("district", ""), m.get("county", ""),
             m.get("email", ""),
             "; ".join(m.get("committees") or []),
             m.get("n_sponsored", 0), m.get("n_votes", 0),
             person_of.get(str(m.get("id")), "")]
            for m in sorted(legs, key=lambda m: str(m.get("name"))))
    return write(out, "legislators.csv", cols, rows,
                 "The members sitting now, with district, contact details and "
                 "committee seats; from the day after Organization Day until the "
                 "General Court publishes its new roster, the seats as the "
                 "election left them, a new member here once it numbers them. "
                 "person is one number for the member across "
                 "every number the General Court has given them: their earliest "
                 "PersonID, else their earliest employee number.")


def members_ids(site):
    """The rows of the members sitting now who have a member id (who_sat.sitting_now): the
    roster's every row, and while the seats are as the election left them every member but
    a new one, whom the General Court has not numbered yet; [] where the site has no roster."""
    if not (Path(site) / "legislators.json").exists():
        return []
    return [m for m in WS.sitting_now(site) if str(m.get("id") or "")]


def rollcalls(out):
    rc = load("rollcalls.json", {})
    cols = ["roll_call", "term", "year", "body", "number", "date", "bill",
            "question", "question_plain", "yeas", "nays", "not_voting",
            "passed", "procedural", "threshold_needed", "threshold_rule",
            "outcome_source"]
    rows = []
    for term, bills_ in (rc.items() if isinstance(rc, dict) else []):
        for _b, entries in (bills_.items() if isinstance(bills_, dict) else []):
            for r in (entries if isinstance(entries, list) else [entries]):
                rows.append([
                    f'{r.get("year")}-{r.get("body")}-{r.get("number")}',
                    term, r.get("year", ""), r.get("body", ""),
                    r.get("number", ""), r.get("date", ""), r.get("bill") or "",
                    r.get("question", ""), r.get("question_plain") or "",
                    r.get("yeas", ""), r.get("nays", ""),
                    r.get("not_voting", ""),
                    1 if r.get("passed") else 0,
                    1 if r.get("procedural") else 0,
                    r.get("threshold_needed") or "",
                    r.get("threshold_rule") or "",
                    r.get("outcome_source") or ""])
    rows.sort(key=lambda r: (str(r[2]), str(r[3]), int(r[4] or 0)))
    return write(out, "rollcalls.csv", cols, rows,
                 "Every roll call in the General Court's roll-call files, "
                 "which begin in 1999: the question in the record's words and "
                 "in plain English, the tally, and what it needed to carry "
                 "where that was more than a majority. "
                 "passed is, wherever the record allows, the outcome the "
                 "clerk recorded in the General Court's docket or its House "
                 "or Senate Journal; outcome_source says where it came from: "
                 "docket; docket, "
                 "implied (the docket line implies the outcome rather than "
                 "stating it, as a unanimous tally or an order to third "
                 "reading does); journal; count, where the docket names an "
                 "outcome its own tally does not allow under the threshold "
                 "this site applies, so passed follows the members' votes "
                 "and the vote's page says so; or rule, where the record "
                 "names no outcome and the count decides it.")


def iso_day(d):
    """A day as YYYY-MM-DD. The roll-call files write the General Court's
    own month/day/year ("1/7/2026"), and every other table here writes ISO
    (the data API's branch 2, 30 October 2026: one shape for every date, the
    column's name and meaning unchanged). Anything not in that shape is
    returned as it is rather than guessed at -- a two-digit year, a day that
    is no day -- and votes() counts and says them, so a column of two shapes
    is never silent."""
    import re
    from datetime import date
    t = str(d or "").strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if not m:
        return t
    try:
        return date(int(m[3]), int(m[1]), int(m[2])).isoformat()
    except ValueError:
        return t


def votes(out, data):
    """Member votes, split by term because one file would exceed the cap."""
    import proceedings as P
    mv = load(Path(data) / "member_votes.json", [])
    cols = ["roll_call", "term", "date", "bill", "question", "member_id",
            "member", "party", "chamber", "vote"]
    by_term = {}
    for v in mv:
        # Organization Day's ballots with the next term's (proceedings.vote_term).
        by_term.setdefault(P.vote_term(v.get("year"), v.get("date")) if v.get("year") else "",
                           []).append(v)
    made = []
    for term in sorted(by_term):
        if not term:
            continue
        rows = ([f'{v.get("year")}-{v.get("body")}-{v.get("vote_number")}',
                 term, iso_day(v.get("date", "")), v.get("bill", ""),
                 v.get("question", ""), v.get("member_id", ""),
                 v.get("name", ""), v.get("party", ""),
                 "Senate" if v.get("body") == "S" else "House",
                 v.get("vote", "")]
                for v in by_term[term])
        made.append(write(
            out, f"votes-{term}.csv", cols, rows,
            f"How every member voted on every roll call of {term}. "
            "Join to rollcalls.csv on roll_call. date is YYYY-MM-DD, as in "
            "every other table here; before October 30, 2026 it was the "
            "General Court's month, day and year."))
    import re
    odd = [v.get("date") for v in mv if v.get("date")
           and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso_day(v.get("date")))]
    if odd:
        print(f"    WARNING: {len(odd):,} ballot date(s) are in no shape iso_day reads and are "
              f"written as they came: {', '.join(sorted(set(map(str, odd)))[:5])}")
    return made


def proceedings_table(out, site, table=None, histories=None):
    """Every proceeding, with the time its bill's page prints.

    THE PAGE'S TIME, NOT THE SCHEDULE. start_seconds was proceedings.csv's
    predicted_offset -- the meeting's called time minus the stream's start --
    and how_placed was the manifest's match method, "single video". So 13,987
    rows told anyone who downloaded them that the schedule was when a bill
    was heard, while the pages print the boundary the chair stated for
    12,751 of them -- the same mix-up the bench caught once, here in the one
    file meant for other people to build on.

    Now start_seconds and end_seconds are the bill page's own station, read
    from the page, and how_placed is the page's word for how it was placed;
    the schedule is kept, named for what it is. A proceeding the page gives
    no time -- none recorded, or captions an hour out of step with their
    recording -- has none here either.

    AND NOT A NOTICE NO BODY SAT FOR (2 October 2026). The table this is read
    from holds what the docket scheduled, and this file is described as every
    proceeding on record: it listed a public hearing of Executive Departments
    and Administration on HB 273 of 2017, a bill the House did not introduce
    and whose own page says no record tells whether that hearing was held,
    and three sittings on HB 1284 and HB 1512 of 2012 set for days after each
    was withdrawn. The bills' pages draw none of the four and their
    committees' pages list none; the rule is theirs (proceedings.sittings),
    asked of the same histories, so the download cannot say what the pages do
    not. `table` and `histories` are proceedings.csv and narratives.json, read
    from disk unless a caller hands them in.
    """
    import proceedings as P
    # NO YOUTUBE METADATA (the owner, 5 November 2026). The recording's
    # title and the stream's scheduled offset are YouTube's own data, which
    # no download carries (docs/design/api/DESIGN.md, Q18, on YouTube's API
    # terms); the id is the link, and the moment in it is this site's.
    cols = ["term", "bill", "body", "kind", "date", "time", "committee",
            "venue", "video_id", "start_seconds",
            "end_seconds", "how_placed", "end_how"]
    # The year folder each bill's page is under. No site is no folders, and
    # then no station either; main() has already stopped in bills() for it.
    folder = {(b.get("term"), b.get("id")): str(b.get("year") or "")
              for b in (SR.bill_index(site) or [])}
    # From the records the bill pages handed on (site_read.handed): what the
    # pages carry, without reading them back.
    stations = SR.handed_by_bill(site, SR.video_years(), fields=("stations",))

    def published(r):
        key = (folder.get((r.get("term"), r.get("bill"))),
               (r.get("bill") or "").upper())
        sts = (stations.get(key) or {}).get("stations") or []
        here = [s for s in sts if s.get("when") == r.get("date")
                and s.get("video_id") == r.get("video_id")]
        want = (r.get("kind") or "").strip().lower()
        if len(here) > 1 and want:
            here = [s for s in here if want in (s.get("what") or "").lower()] or here
        return here[0] if here else {}

    table = P.load() if table is None else table
    if histories is None:
        histories = load("narratives.json", {})
    # SILENCE IS NOT SUCCESS: with no histories every notice is a proceeding.
    if table and not histories:
        raise SystemExit("narratives.json is not there, or holds nothing. "
                         "proceedings.csv leaves out the docket's notices for a "
                         "bill withdrawn or never introduced, which the bill's "
                         "history tells apart from a sitting. Run narrative.py "
                         "--all first.")
    table, notices = P.sittings(table, histories)
    rows, placed = [], 0
    for r in table:
        st = published(r) if r.get("video_id") else {}
        placed += st.get("start") is not None
        rows.append([r.get("term", ""), r.get("bill", ""), r.get("body", ""),
                     r.get("kind", ""), r.get("date", ""), r.get("time", ""),
                     r.get("committee", ""), r.get("venue", ""),
                     r.get("video_id", ""),
                     "" if st.get("start") is None else st["start"],
                     "" if st.get("end") is None else st["end"],
                     st.get("state") or "", st.get("end_from") or ""])
    rows.sort(key=lambda r: (r[4], BO.bill_key(r[1])))
    print(f"  proceedings.csv: {placed:,} rows carry the time their page "
          "prints" + (f"; {len(notices)} docket notice(s) for a bill withdrawn "
                      "before the day or never introduced, or for a day its "
                      "history puts no sitting on, are left out ("
                      + ", ".join(f"{r.get('bill')} {r.get('date')}"
                                  for r in notices[:8])
                      + (", ..." if len(notices) > 8 else "") + ")"
                      if notices else ""))
    return write(out, "proceedings.csv", cols, rows,
                 "Every hearing, executive session and floor debate on "
                 "record, and the recording it is on where there is one. "
                 "start_seconds and end_seconds are the moment in the "
                 "recording the bill's page gives, and how_placed says how it "
                 "was found: stated (the chair said it), floor_stated (opened "
                 "by the clerk's reading of the committee report and closed by "
                 "the chair's announcement of the result), floor_precise (a "
                 "roll call's clock time), located (estimated from the "
                 "captions; the page says approximate), whole_video (the "
                 "recording is the proceeding) and floor_dated (the day's "
                 "floor session, with a start only where the clerk's reading "
                 "of the committee report was found). No moment was found "
                 "for a floor_dated row with no start, nor for three other "
                 "values: approximate, despite its name, is a recording in "
                 "which the moment has not been found yet; consent is a bill "
                 "adopted in a block on a consent calendar and never taken up "
                 "on its own; and an empty how_placed is a proceeding with no "
                 "recording matched to it. "
                 "A meeting the docket gave notice of for a bill that was "
                 "never introduced, or for a day after the bill was "
                 "withdrawn, is not a row: the bill's own page says what the "
                 "docket entered.")


def early_parties(site):
    """{(year folder, BILLID, member id): party} for the sponsors of 1989-1998 that a
    bill's own page draws with a party: build_site_v2.early_party gives one who has a page
    the page's party where every record of them gives that one party (the owner, 15
    November 2026), which data/sponsors.json, read below, does not carry. Read from the
    pages' own records, as the bill pages handed them on (site_read.handed_by_bill), so the
    download says what each page says. {} where there is no site."""
    if not site:
        return {}
    out = {}
    for (year, bid), rec in SR.handed_by_bill(site, years=range(1989, 1999),
                                              fields=("sponsors",)).items():
        for s in rec.get("sponsors") or []:
            if s.get("party") and s.get("member_id"):
                out[(str(year), bid, str(s["member_id"]))] = s["party"]
    return out


def sponsors(out, data, person_of=None, site=None):
    sp = load(Path(data) / "sponsors.json", {})
    # AND THE SAME PARTY, BEFORE 1999 (15 November 2026): a row of 1989-1998 whose
    # sponsor's party the bill's page gives (early_parties) carries it here; a row
    # the page gives none keeps none, and no later row takes anything from a page.
    early = early_parties(site)
    # The same merge build_site_v2 makes, or the download would name nobody for
    # the bills whose pages name their sponsors from the bill's own text.
    #
    # AND THE SAME SEAT. build_site_v2 also dates a database sponsor's seat from
    # the bill's own printed line (TS.seat_into), because the database files
    # six senators of 2023-2024 under chamber H; this skipped that step, so
    # sponsors.csv listed Donna Soucy, Jeb Bradley and four more as House
    # members on 878 rows of 443 bills whose pages say Senate -- beside a page
    # that promises a download and a page cannot disagree. The current term is
    # left alone exactly as build_site_v2 leaves it: its roster is
    # contemporaneous.
    #
    # NOT ALL OF THEM. The six sit in the House on 913 rows of that term, and
    # seat_into can date 878. The other 35, on 15 bills, have no printed seat
    # it can use, and their pages say House too: 26 on six resolutions with no
    # saved text (SCR 1, SR 9, SR 10, SR 11, HCR 7, HCR 11); Donna Soucy on
    # eight Senate bills whose text prints her beside Rep. Timothy Soucy, a
    # pair seat_into will not split; and Carrie Gendreau on SB 118, whose
    # saved text does not print her. Still wrong, on the page and here alike,
    # until those lists came from the sponsor record below.
    #
    # AND THE SAME 2023-2024. build_site_v2 gives that term the General Court's own
    # sponsor record (past_sponsors.py), held to a bill's printed line where the two
    # disagree (past_sponsors.listed: the owner's rule of 22 December 2026); the download
    # takes the same lists, in the same order, before the seats are dated. A row of it
    # sits in the chamber the bill prints, then the one its member voted in that term,
    # and the status page's only after both, so the six are senators here on those rows:
    # 34 of the 35 above from the start, and Gendreau on SB 118 since that bill took the
    # record's row, whom its page does not print, the record lists, and who voted in the
    # Senate that term.
    if isinstance(sp, dict):
        TS.merge_into(sp)
        PSP.merge_into(sp)
        bills_ = load(Path(data) / "bills.json", {})
        TS.seat_into(sp, current=max(bills_) if bills_ else None)
    person_of = person_of or {}
    # A NUMBERED REQUEST IS NOT A ROW UNTIL THE DOCKET HOLDS IT (16 December 2026).
    # On the first New term run the General Court's sponsor file named the sponsors
    # of HB 51-66 of 2027-2028 -- requests given a number and not yet introduced, so
    # on no term file and in no row of bills.csv -- and schema.json's key from
    # sponsors.csv to bills.csv broke on their 46 rows, which stopped the build. A
    # request becomes a bill's row, and its page a bill's, when it is introduced
    # (the owner, 8 November 2026). So a bill of the sitting term, or of a newer
    # one, that no term file lists is left out here and said; a bill of any older
    # term is kept, and the key still stops the build on it, as it should. With no
    # site built, nothing is left out.
    listed, newest = set(), None
    if site:
        for b in SR.bill_index(site) or []:
            listed.add((str(b.get("term", "")), str(b.get("id", ""))))
        newest = max((t for t, _ in listed), default=None)
    unlisted = {}
    cols = ["term", "bill", "member_id", "member", "party", "chamber",
            "prime", "role", "source", "person"]
    rows = []
    for term, bills_ in (sp.items() if isinstance(sp, dict) else []):
        for bill, people in (bills_.items() if isinstance(bills_, dict) else []):
            if newest and str(term) >= newest and (str(term), str(bill)) not in listed:
                unlisted[(str(term), str(bill))] = len(people) if isinstance(people, list) else 0
                continue
            for m in (people if isinstance(people, list) else []):
                party = m.get("party", "")
                if not party and str(term)[:4] < "1999" and early:
                    mid = str(m.get("member_id") or "")
                    party = next((early[k] for k in ((str(term)[:4], bill, mid), (str(term)[5:9], bill, mid))
                                  if mid and k in early), "")
                rows.append([term, bill, m.get("member_id", ""),
                             m.get("label") or m.get("name", ""),
                             party, m.get("chamber", ""),
                             1 if m.get("prime") else 0, m.get("role", ""),
                             m.get("source") or "sponsor file",
                             person_of.get(str(m.get("member_id") or ""), "")])
    if unlisted:
        named = sorted(unlisted, key=lambda k: (k[0], BO.bill_key(k[1])))
        print(f"  sponsors.csv: {sum(unlisted.values()):,} row(s) of {len(unlisted):,} bill(s) "
              f"of the sitting term no term file lists, left out: "
              + ", ".join(f"{t} {b}" for t, b in named[:8])
              + (f" and {len(named) - 8:,} more" if len(named) > 8 else "")
              + ". Requests with a number the docket does not hold yet; their rows come "
              "once it does")
    rows.sort(key=lambda r: (r[0], BO.bill_key(r[1]), -r[6]))
    return write(out, "sponsors.csv", cols, rows,
                 "Who put their name to which bill, and who was prime. "
                 "Sponsoring is not voting and is not counted as one. source "
                 "says where each name was read: the General Court's sponsor "
                 "file or its bill status page for the current term; its "
                 "sponsor record for 2023\u20132024, in the record's own order, "
                 "held to the bill's printed sponsor line where the two disagree "
                 "(a sponsor only the record lists is given where that member has "
                 "a recorded vote in that term, and one only the bill prints is "
                 "kept, as bill text, unless the record marks the sponsor "
                 "withdrawn); or the sponsor line printed on "
                 "the bill's text (for 1989–1998 the name is the General "
                 "Court's full name where the bill's own sponsor record settles "
                 "who the printed name is, and the name as printed where it does "
                 "not), "
                 "where the first name is taken as prime -- every term before "
                 "2023; or, on a bill of a term before 2023 that no other "
                 "source names a sponsor for, the General Court's sponsor "
                 "record again, which gives a chamber and no district, marks "
                 "the prime itself on all but four resolutions (where the "
                 "first name is taken as prime) and in 1999\u20132000 leaves "
                 "co-sponsors off some bills that print them, so a list "
                 "filled from it in that term may be short; or the House Journal, for the bills "
                 "none of the General Court's lists carry, where the first "
                 "name in its list of bills introduced "
                 "is taken as prime. member_id is empty where this site has not matched "
                 "the name to a member: a sponsor read off a bill's text of "
                 "1989–1998 whom the bill's own sponsor record does not place on "
                 "someone who later cast a roll call, and a few of later years; a "
                 "sponsor from the sponsor record carries "
                 "the id its number votes under where any roll call was cast "
                 "under it, in any term. person is one number for the member "
                 "across every number the General Court has given them, their "
                 "earliest PersonID, else their earliest employee number; empty "
                 "where member_id is.")


# How the tables join, said once here rather than guessed at by everyone
# who downloads them. Keyed by file so the page and the manifest agree.
JOINS = {
    "votes-": "roll_call joins rollcalls.csv; bill + term joins bills.csv; "
              "member_id joins legislators.csv for a sitting member, and a "
              "former member has no row there.",
    "rollcalls.csv": "roll_call is year-body-number and is the key the vote "
                     "files use. bill + term joins bills.csv.",
    "sponsors.csv": "bill + term joins bills.csv; member_id joins "
                    "legislators.csv for a sitting member, and a former "
                    "member has no row there.",
    "proceedings.csv": "bill + term joins bills.csv. video_id is a YouTube id.",
    "legislators.csv": "id is member_id in the vote and sponsor files. Only "
                       "the members sitting now are here, each once the "
                       "General Court has numbered them.",
    "bills.csv": "bill + term is the key every other table refers to. A bill "
                 "number alone is not a key: HB100 names a different bill in "
                 "every biennium.",
}


def _pct(n, of):
    if not of:
        return "&mdash;"
    if n == 0:
        return '<span class="c0">none</span>'
    if n >= of:
        return '<span class="c1">all</span>'
    return f'<span class="cp">{100 * n / of:.0f}%</span>'


# The five families build_feeds writes, in the order a reader would want
# them: the two whole-site feeds, then the three that follow one thing.
FEEDS = (
    ("feed/all.xml", "", "Every action on every bill, newest first."),
    ("feed/hearings.xml", "",
     "Hearings, work sessions and executive sessions as they are scheduled."),
    ("feed/bill/&lt;year&gt;/&lt;number&gt;.xml", "feed/bill",
     "One bill. Written for a bill still moving; a bill that concludes gets a "
     "last item saying how it ended, and then the feed retires."),
    ("feed/legislator/&lt;name&gt;.xml", "feed/legislator",
     "One member: what they sponsored and how they voted."),
    ("feed/committee/&lt;code&gt;.xml", "feed/committee",
     "One committee: what it met on and what it reported."),
    ("feed/topic/&lt;subject&gt;.xml", "feed/topic",
     "One subject, across every bill filed under it."),
)


def feeds(site):
    """What is actually on disk, counted rather than described.

    COUNTED, BECAUSE THIS PAGE HAS NO OTHER KIND OF NUMBER ON IT. Everything
    else here is counted from the tables it describes, and a hand-typed feed
    count would be the one figure that could drift -- which is the failure
    about_figures.py exists to prevent on the About page.

    Nothing raises on an empty family. The fixture preflight builds is four
    bills, so feed/topic and feed/committee can legitimately be empty there,
    and a builder that refuses to finish over that is a check failing on the
    fixture rather than on the code. all.xml is the guard instead: it is
    build_feeds' declared product, so its absence is a real failure and the
    caller sees an empty section rather than a wrong one.
    """
    if not (site / "feed" / "all.xml").exists():
        return ""
    rows = []
    for addr, folder, what in FEEDS:
        n = len(list((site / folder).rglob("*.xml"))) if folder else 1
        if not n:
            continue
        rows.append(
            f'<li><code>{addr}</code>'
            + (f' <span class="dlmeta">{n:,}</span>' if folder else "")
            + f'<br>{what}</li>')
    if not rows:
        return ""
    total = len(list((site / "feed").rglob("*.xml")))
    # A part of For Developers since the polish pass of 9 October 2026, under
    # a heading of the section's own rank.
    # Not "Following a bill takes no ... email address" once following by
    # email is open (17 October 2026): a feed still takes neither.
    lead = ("A feed takes no account and no email address" if shell.follow_live()
            else "Following a bill takes no account and no email address")
    return f"""<h3 class="dph3">Feeds</h3>
    <p>{lead}:
      every feed below is a fixed address, rebuilt whenever the site is.
      {total:,} of them are published.</p>
    <ul class="feeds">{"".join(rows)}</ul>"""


# A line that may open a check's decorator; _checks_in decides whether it does.
_CHECK_LINE = re.compile(r"(?m)^@\s*check\s*\(")


def _checks_in(text):
    """How many checks the module `text` registers: each `@check(` that
    opens a decorator at the start of a line, read as Python's tokens, so
    that the same characters inside a string or a comment are not one."""
    n, last = 0, []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in (tokenize.NL, tokenize.COMMENT):
            continue
        last = (last + [tok])[-3:]
        if len(last) == 3 and last[0].type == tokenize.OP and last[0].string == "@" \
                and last[0].start[1] == 0 and last[1].type == tokenize.NAME \
                and last[1].string == "check" and last[2].string == "(":
            n += 1
    return n


def checks_counted(root=None):
    """How many checks a run of preflight registers, counted off the code
    rather than by running it: every `@check(` decorating a definition at
    the top of a module (_checks_in), in every code file of the repository
    that has one, so that the count follows the checks into whichever files
    hold them. preflight holds it to its run's own registry
    (_data_page_counts_the_registry)."""
    n = 0
    for f in _paths.code_files("*.py", root=root):
        text = f.read_text(encoding="utf-8", errors="replace")
        if _CHECK_LINE.search(text):
            n += _checks_in(text)
    return n


def repo_facts(root=None):
    """What a clone of this repository gets, read from this one (`root`, the
    repository by default): how many files carry a version stamp
    (inventory.registry) and how many checks a run of preflight registers
    (checks_counted).

    OFF THE REPOSITORY'S ROOT, NOT OFF THE WORKING DIRECTORY. preflight runs
    every builder with its cwd set to a temporary fixture tree, so Path(".")
    here would count that tree's files and find none of these -- a figure of
    zero, stated with the confidence of something counted. _paths.ROOT is the
    repository whichever directory the build was started from, and wherever
    this script sits; it was __file__'s folder while every script was at the
    root, which a move under src/ would have turned into src/pages/ and a
    sentence dropped from data.html without a word.

    THE CHECKS A RUN REGISTERS, NOT THE TEXT "@check(" (16 November 2026, the
    refactor's stage 1). The count was of those characters in preflight.py:
    1279 at 62df0ce9 for the 1273 checks a run registered, four of the six
    over inside the piece parser's test string and two in its words, and the
    split of preflight.py into a package would have made it the count of
    what stayed in the file, or none, and the sentence gone without a word.

    Every value is counted or absent. Where a file cannot be read the fact is
    left out rather than guessed at, because a wrong number that looks
    defended is worse than no number.
    """
    root = Path(root).resolve() if root is not None else _paths.ROOT
    out = {}
    try:
        import inventory
        out["stamped"] = len(inventory.registry(root))
    except Exception as e:                                      # noqa: BLE001
        print(f"  WARNING repo_facts: the stamped files could not be counted "
              f"({type(e).__name__}: {e})", file=sys.stderr)
    try:
        out["checks"] = checks_counted(root)
    except Exception as e:                                      # noqa: BLE001
        print(f"  WARNING repo_facts: the checks could not be counted "
              f"({type(e).__name__}: {e})", file=sys.stderr)
    if out.get("checks") == 0:
        print("  WARNING repo_facts: no code file registers a check, so data.html says "
              "nothing of them", file=sys.stderr)
    return out


def repo_sentence(facts):
    """data.html's sentence of what a clone gets, from repo_facts(): both
    counts, or "" where either is missing."""
    if not (facts.get("stamped") and facts.get("checks")):
        return ""
    # "against them" read as though the checks only covered the stamped
    # files. They cover the whole repository, and the stamps are one of
    # the things they check.
    return (f'{facts["stamped"]} files carry a version stamp the build '
            f'refuses to let drift, and {facts["checks"]} checks run over the '
            'whole of it with no network and nothing fetched. ')


def ballot_words(path=Path("corrections/ballot_results.json")):
    """What the data page says ballot_results.json holds, and whose count it
    is, from the file's own rows: each row's source names whose its figures
    are (ballot_source.py). None where the file is not here, and the page
    then says only that each row names its source.

    The page said "from Ballotpedia's list of New Hampshire ballot measures"
    in words of its own, and on 7 October 2026 the person made the Secretary
    of State the source of every amendment the voters have decided, keeping
    Ballotpedia for the one still to come and its figures on each row as a
    cross-check; written from the rows, the sentence follows the file."""
    from collections import Counter
    try:
        rows = json.loads(Path(path).read_text(encoding="utf-8"))["rows"]
    except Exception:
        return None
    done = [r for r in rows if r.get("yes") is not None]
    to_come = [r for r in rows if r.get("yes") is None]
    n_ = lambda k, one, many: f"{one if k == 1 else many}"
    out = ""
    if done:
        whose = Counter(BS.whose(r) for r in done)
        each = (f"each of the {len(done)} the voters have decided" if len(done) > 1
                else "the one the voters have decided")
        if len(whose) == 1:
            out = (f"{next(iter(whose))} count of the statewide Yes and No votes on {each}, "
                   "with where it is printed and the day it was read")
        else:
            out = (f"the statewide Yes and No votes on {each}, with where each count is "
                   "printed and the day it was read: "
                   + ", ".join(f"{w} for {k}" for w, k in whose.most_common()))
        # BESIDE EACH ONLY WHERE EACH HAS ONE. A row the voters decide after
        # 7 October 2026 takes the Secretary of State's count with no
        # Ballotpedia figures beside it (preflight's _ballot_corrected_counts
        # asks for none), and "beside each" would then be wrong of it.
        also = Counter(BS.whose(r["ballotpedia"]) for r in done
                       if isinstance(r.get("ballotpedia"), dict))
        if also:
            out += (", and " + " and ".join(
                f"{w} figures beside "
                + (n_(len(done), "it", "each") if k == len(done) else f"{k} of them")
                for w, k in also.most_common()) + " as a cross-check")
    if to_come:
        whose = Counter(BS.whose(r) for r in to_come)
        out += ("; for " + ("the one still to go to the voters" if len(to_come) == 1
                            else f"the {len(to_come)} still to go to the voters")
                + ", " + " and ".join(whose) + " listing of the question")
    return out or None


# MOVED HERE FROM THE ABOUT PAGE, WORD FOR WORD (the person's About text of
# 9 October 2026, private/design/ABOUT_FINAL_2026-10-09.md). About now says
# these things in a line each and links here: "How the record is built" to
# HOW_BUILT, which was About's "What is taken from the record and what is
# generated" and "How much of this is timed, and how well", and "Privacy in
# detail" to PRIVACY, which was its "What this site knows about you". The
# figures are about_figures' and are filled as About's were, so a sentence
# that loses its number stops the build rather than publishing a hole.
#
# IN THE POLISH DESIGN (the Data page's polish pass, 9 October 2026), each is
# the body of a section of its own (DATA_SECTIONS gives the heading): the two
# parts of How the Record Is Built under their old headings in Title Case, the
# long second one in a closed fold, and Privacy in Detail open, because About
# sends a reader straight to it and a statement of what is collected is not a
# thing to keep behind a click. The paragraph on related bills is the
# person's own wording, approved 12 October 2026.
HOW_BUILT = """
<h3 class="dph3">What Is Taken from the Record and What Is Generated</h3>
<p>Dates, sponsors, vote tallies, committee assignments and hearing times are taken
directly from the official record. Committee reports are reproduced as filed, in the
committee's own words.</p>
<p>Plain-language summaries of a bill's progress are generated from those records by
software, not written by hand. Most timestamps are not estimates: they are the
moment the chair or the clerk opened the item, found by matching what they said
against the recording's captions. The player opens two seconds before that, which
is enough not to clip the first word. Where no boundary was heard, the site either
shows a start marked <i>approximate</i> or links the recording with no time at
all &#8212; it does not guess.</p>
<p>Related bills are found by comparing the text of bills and their amendments. A bill
is listed only where most of its language is shared, and an amendment only where the
docket records what became of it, so a real connection can be missed but a weak one is
not shown.</p>
<details class="dpfold">
<summary><span>How Much of This Is Timed, and How Well</span></summary>
<p>The record here holds [[stations]] occasions on which a bill was taken up
&#8212; hearings, executive sessions, work sessions and floor debates &#8212;
across [[station_bills]] bills. What the site can say about each one depends
almost entirely on whether there is a recording of it to link.</p>
<p>For [[no_recording]] of them, there is no recording to offer. The recordings
this site links are on the General Court's YouTube channels, which begin in
[[stream_start]]; [[prestream]] of these meetings happened before that, which
is [[prestream_pct]] of the whole record, and the other [[unmatched]] are
meetings since then that no recording has been matched to. Most carry the
date, the committee and the room, and nothing to play.</p>
<p>[[recorded]] have a recording. On [[placed]] of them &#8212;
[[placed_pct]] &#8212; the page opens the recording at the moment the bill
was taken up. On the other [[recording_only]] it links the recording and says
plainly that the moment has not been established, rather than guessing one. A
further [[consent]] were decided on a consent calendar: the committee's report
adopted in a block, never read out and never debated, so there is no moment in
the recording to find.</p>
<p>Where the moment is claimed, it usually comes from someone saying so. Most
of these are the chair or the clerk opening the item, matched against the
recording's captions; some are a roll call's own clock time from the General
Court's record, which involves no speech recognition at all; the rest are
inferred from where the bill is discussed, and those are the ones marked
<i>approximate</i>. Only that word separates an inferred start from a quoted
one.</p>
<p>The timing is checked against [[marked]] proceedings that a person timed by
watching the recording, across [[marked_videos]] recordings. Of these it places
[[marked_placed]]: the median is out by [[median]], and [[within_minute]] of
[[marked_placed]] are within a minute. [[over_ten]] are more than ten minutes
out &#8212; the worst by [[worst]] &#8212; and that is not imprecision but a
proceeding placed somewhere else, which is a different fault and is being
worked through. The remaining [[marked_unplaced]] carry no time at all rather
than a guessed one. Opening each recording at its scheduled time
instead &#8212; the obvious method, and the one this replaced &#8212; would be
out by [[schedule_median]] at the median. Last measured [[measured]].</p>
<p>Speech recognition is worst at exactly the things that matter most — names,
numbers and organizations. Check the recording before quoting anything.</p>
</details>
"""

# TWO PARAGRAPHS FOR WHAT CAME AFTER IT (the person, 25 October 2026: "I
# approve the privacy text update"). The address box in Your town (find.js,
# 24 October) and the Spanish pages' box for a mistake in the translation
# (components.js, 24 October) each send something somewhere, and this section
# said neither. Each says what find.js and report.js do: the street's first
# two letters to this site and the address from the browser to the Census
# Bureau, which this site never receives; and a report of the kind
# "translation", stored and deleted with the others. The translation is put
# among the reports so the count of things a reader sends stays true.
PRIVACY = """
<p>Page views are counted: how many there are, and which pages. That is
Cloudflare Web Analytics, which runs on the pages this site is served from.
It sets no cookies, it does not follow anyone between sites, and it does not
build a profile of a reader &mdash; what comes back is a count per page, with
the country, browser and referrer of the visit in aggregate. Nobody here can
tell one reader from another, and nothing about what you read is stored
against you.</p>
<p>Nothing else is collected. __NO_ACCOUNTS__ The feeds need no subscription, so nothing knows who takes
them. Search runs in your own browser against files this site serves. When a
search takes you to a results page &mdash; the bill search, the record search
or the legislator list &mdash; your words travel in that page&rsquo;s address.
This site&rsquo;s server receives them, as it receives any address, and the
page-view count may record that address like any other. The typefaces come
from Google Fonts, so Google sees a request for them when a page opens. Video
is embedded from
YouTube&rsquo;s no-cookie address, which still means YouTube sees a request
when a player is opened &mdash; a player only loads if you press play.</p>
<p>The <i>Your town</i> panel can find your town or ward from a street
address. While you type one, it asks this site for its list of New Hampshire
streets that begin with the street&rsquo;s first two letters and matches the
rest in your browser, so this site sees only those two letters. When you press
<i>Look up</i> or choose a suggested address, your browser sends the address to
the US Census Bureau&rsquo;s address lookup: the Census Bureau sees it, and
this site does not. Only the town or ward it finds is saved, and only in your
browser.</p>
<p>__FEEDBACK_OPENS__, through the form
linked in the footer. That is a Google form, and what you put in it goes to
Google and to us.</p>
<p>__REPORT_OPENS__, from the button marked <i>Report a problem</i> on
bill, committee, legislator, session-day and study committee pages. A report holds the page and
the record it is about, the tab that was open, the kind of problem chosen from
a list, what you wrote, the time it arrived and which build of the site you
were reading. Nothing in it identifies you &mdash; no IP address, no cookie, no
email address &mdash; which is also why we cannot reply to one. It is read only
to check the page against the official record and fix what is wrong, and it is
deleted after a week. The database's own automatic backups keep a copy for at
most 30 days. What stays is a count of how many reports each month had, by the
kind of page and the kind of problem, with none of what you wrote and not which
page it was.</p>
<p>A page in Spanish takes one more kind of report, of a mistake in its
translation, from <i lang="es">¿Ve un error de traducción? Avísenos</i> at the
foot of the page or from the button that appears when you select some of its
words. It holds the page&rsquo;s address, what you wrote and, unless you untick
them, the words you had selected, with the time it arrived and which build of
the site you were reading. As with any other report, nothing in it identifies
you; it is read only to correct the translation, and it is deleted after a
week.</p>
__EMAIL__"""

# WHAT THE DATA PAGE SAYS OF EMAIL, BEFORE AND AFTER IT GOES LIVE (the
# person's wording, 11 October 2026). shell.follow_live() decides; the first
# is the text of 9 October, unchanged.
PRIVACY_FOLLOW = {
    False: {"__NO_ACCOUNTS__": "There are no accounts, no email addresses and\nno advertising.",
            "__FEEDBACK_OPENS__": "One thing a reader sends deliberately is feedback",
            "__REPORT_OPENS__": "The other is a report",
            "__EMAIL__": ""},
    True: {"__NO_ACCOUNTS__": "There are no accounts and no advertising.",
           "__FEEDBACK_OPENS__": "Readers send three things deliberately. The first is feedback",
           "__REPORT_OPENS__": "The second is a report",
           "__EMAIL__": """<p><b>Email updates.</b> If you sign up for email updates, we keep your email
address and the list of what you follow, and use them only to send those updates.
Both are stored encrypted. Every email has a link to change what you follow and a
link to unsubscribe. Unsubscribing deletes your address and your list right away,
and an address we can't deliver to is deleted the same way. If you never confirm a
sign-up, it's deleted after two days. Our emails don't track whether you open them
or which links you click.</p>
<p>The site runs on Cloudflare, which also keeps short-term backups of the database,
and the emails are sent through a mail service, Resend. Both keep their own copies
for a limited time before deleting them. To keep automated programs from signing up
addresses that aren't theirs, the sign-up form uses a check from Cloudflare that
works out you're a person, usually without asking you to do anything.</p>
"""},
}


def privacy_text(live=None):
    out = PRIVACY
    for k, v in PRIVACY_FOLLOW[shell.follow_live() if live is None else bool(live)].items():
        out = out.replace(k, v)
    return out


# THE PAGE'S SECTIONS, in order: what the head's "On this page" lists and what
# the page draws, from one list so the two cannot disagree. Every heading in
# Title Case, as the polish design has them (the kit's rules and the component
# plan's C7, 9 October 2026). The ids are the addresses About links: #how-built
# and #privacy.
DATA_SECTIONS = (
    ("downloads", "Downloads"),
    ("coverage", "What&rsquo;s Covered"),
    ("before", "Before You Start"),
    ("using", "Using It"),
    ("how-built", "How the Record Is Built"),
    ("privacy", "Privacy in Detail"),
    ("developers", "For Developers"),
    ("lists", "The Whole Record, as Lists"),
)


def _first_sentence(what):
    """A table's description as the Downloads table gives it: the first
    sentence in the row, and the rest, if there is any, in the row's fold.
    Every description here opens with one sentence saying what the file
    holds, with no ". " inside it."""
    i = what.find(". ")
    return (what, "") if i < 0 else (what[:i + 1], what[i + 2:].strip())


def data_page(site, out, tables, base, cov=()):
    """The downloads, described for somebody who has not read the code.

    THE POLISH DESIGN (9 October 2026, the person: "a polish pass on the data
    page ... it's fairly outdated at this point in terms of formatting"). An
    article head that gives the answer first and folds "On this page" into
    itself; then sections in the W4 layout, each heading in a margin beside
    its text above 60em and over it below (the component plan's C7, the kit's
    .k-sec): the downloads as one compact table, the per-term vote files one
    row of it with a grid of terms; what each term's columns cover; the notes
    for a first use; and the developers' material. A long note is a closed
    fold, so the page reads short and keeps every word it had.

    Every number on it is counted here as before: the rows and bytes of each
    table, their sums, the coverage table, the feeds, the repository's stamps
    and checks, and HOW_BUILT's figures."""
    try:
        import shell as S
        import components as C
    except ImportError:
        print("  (shell.py not here, so no data.html)")
        return
    tmpl = S.template(site)
    E = lambda s: (str(s).replace("&", "&amp;").replace("<", "&lt;")
                   .replace(">", "&gt;"))
    mb = lambda b: f"{b / 1e6:.1f}&nbsp;MB"

    def join_of(name):
        return next((v for k, v in JOINS.items() if name.startswith(k) or name == k), "")

    def more(name, rest, columns):
        """A row's fold: the rest of its description, how it joins, and its
        columns."""
        join = join_of(name)
        return (f'<details class="dpmore"><summary><span>More about '
                f'<code>{E(name)}</code></span></summary>'
                + (f'<p>{E(rest)}</p>' if rest else "")
                + (f'<p class="dpjoin">{E(join)}</p>' if join else "")
                + f'<p class="dpcols"><b>Columns</b> {", ".join(E(c) for c in columns)}</p>'
                + '</details>')

    # A TABLE THAT IS A LIST ON A PHONE. Below 45em app.css lays each row out
    # as a block -- the file and its download link, what it holds, its rows
    # and size -- and the roles keep it a table to a screen reader, which a
    # change of display alone would not.
    def dl_row(tb):
        lead, rest = _first_sentence(tb["what"])
        f = E(tb["file"])
        return (f'<tr role="row"><th scope="row" role="rowheader"><code>{f}</code></th>'
                f'<td role="cell" class="dpw"><p class="dpwhat">{E(lead)}</p>'
                f'{more(tb["file"], rest, tb["columns"])}</td>'
                f'<td role="cell" class="n dpr">{tb["rows"]:,}<span class="dpu"> rows</span></td>'
                f'<td role="cell" class="n dps">{mb(tb["bytes"])}</td>'
                f'<td role="cell" class="dpg"><a class="dpget" href="data/{f}" download>'
                f'Download<span class="sr"> {f}</span></a></td></tr>')

    # THE VOTES, ONE ROW. A file a term since 1999 is fourteen rows saying the
    # same sentence with a different term in it; they are one row here, whose
    # counts are the sums, and a grid of the terms under it, each its own
    # download with its own rows and size.
    votes = [t for t in tables if t["file"].startswith("votes-")]
    others = [t for t in tables if not t["file"].startswith("votes-")]
    vote_rows = ""
    if votes:
        term = lambda t: t["file"][len("votes-"):-len(".csv")]
        lead, rest = _first_sentence(votes[0]["what"])
        lead = lead.replace(term(votes[0]), "each term")
        grid = "".join(
            # A space between the parts, so the link's name reads as words and
            # not "1999-2000118,968" where its spans are drawn as blocks.
            f'<li><a href="data/{E(t["file"])}" download><span class="dpt">'
            f'{E(C.term_words(term(t)))}</span> <span class="dpm">{t["rows"]:,} rows &middot; '
            f'{mb(t["bytes"])}</span> <span class="sr">{E(t["file"])}</span></a></li>'
            for t in votes)
        vote_rows = (
            f'<tr role="row" class="dpgroup"><th scope="row" role="rowheader">Votes by Term'
            f'<code>votes-&lt;term&gt;.csv</code></th>'
            f'<td role="cell" class="dpw"><p class="dpwhat">{E(lead)} One file a term, '
            f'{len(votes)} in all, from {E(C.term_words(term(votes[0])))} to '
            f'{E(C.term_words(term(votes[-1])))}.</p>'
            f'{more("votes-<term>.csv", rest, votes[0]["columns"])}</td>'
            f'<td role="cell" class="n dpr">{sum(t["rows"] for t in votes):,}'
            f'<span class="dpu"> rows</span></td>'
            f'<td role="cell" class="n dps">{mb(sum(t["bytes"] for t in votes))}</td>'
            f'<td role="cell" class="dpg"><span class="dpeach">Each term below</span></td></tr>'
            f'<tr role="row" class="dpterms"><td role="cell" colspan="5">'
            f'<ul class="dptermgrid" aria-label="Votes by term">{grid}</ul></td></tr>')

    cov_rows = "".join(
        f'''<tr><th scope="row">{E(C.term_words(c["term"]))}</th><td class="n">{c["bills"]:,}</td>
        <td>{_pct(c["sponsor"] + c.get("sponsor_body", 0), c["bills"])}</td>
        <td>{_pct(c["committee"] + c.get("committee_none", 0), c["bills"])}</td>
        <td>{_pct(c["topic"], c["bills"])}</td>
        <td>{_pct(c["passage"], c["bills"])}</td></tr>''' for c in cov)

    # Whose the voters' counts are, from ballot_results.json's own rows.
    _bw = ballot_words()
    _bw = E(_bw).replace("'", "&#39;") if _bw else (
        "the statewide Yes and No votes on each, from the source each row "
        "names, with the day they were read")
    # About's account of how the record is built, with its figures counted as
    # About's were; fill() stops the build on one it cannot count.
    how_built = about_figures.fill(HOW_BUILT, about_figures.figures(site=site),
                                   page="data.html")
    _rf = repo_sentence(repo_facts())

    # BEFORE YOU START: the first note open, because it is the one mistake
    # every user of these files can make; each of the others a closed fold,
    # its lead words in the summary and the whole paragraph, lead and all,
    # inside it.
    notes = [
        ('The <code>status</code>, <code>outcome</code> and <code>chip</code> columns',
         """<b>The <code>status</code>, <code>outcome</code> and
      <code>chip</code> columns</b> in bills.csv say where a bill stands in
      three ways. <code>status</code> is how it stands or how it ended, in
      full: <i>Killed</i>, <i>Died on the table</i>, <i>Vetoed, override
      failed</i>, <i>In committee</i>. <code>outcome</code> is the kind of
      that status: <code>active</code> for a bill still moving,
      <code>law</code>, <code>done</code>, <code>veto</code>,
      <code>study</code> for interim study, and <code>adopted</code> for a
      resolution adopted or a constitutional amendment both chambers passed.
      <code>chip</code> is the word the bill&#39;s card and the bill
      search&#39;s Status filter show: Became Law, Died, Interim Study,
      Tabled, Vetoed or Withdrawn. Tabled is a bill on the table while its
      session still has days to sit, and Vetoed a veto whose override vote
      is still to come; once the session has ended either is Died, and a
      veto both chambers overrode is Became Law. A bill still moving has its
      stage there instead, and an adopted resolution, a constitutional
      amendment&#39;s ballot, a bill only proposed for a special session, one
      the House did not introduce and one awaiting the governor have their
      own words. Each row of <code>/idx/&lt;term&gt;.json</code> and of a
      committee&#39;s file carries the same
      word as <code>chip</code>, beside its <code>status</code>.
      <code>chip</code> is the last column, so every column before it is
      where it was before it was added."""),
        ('The <code>passage</code> column',
         """<b>The <code>passage</code> column</b> in bills.csv is
      where the bill started, <code>H</code> or <code>S</code>, then one
      character per stop in the order it travelled: the chamber it started
      in, the other chamber, the Governor and the statute book.
      <code>p</code> passed, <code>x</code> stopped there, <code>h</code> is
      there now, <code>-</code> has not reached it. So a Senate bill reads
      Senate first. A House or Senate resolution, which only its own chamber
      adopts, has three characters rather than five; a concurrent or joint
      resolution goes to both chambers and has five. The column is empty
      where the docket does not record enough of the bill&#39;s journey to
      draw it, or records one its outcome contradicts."""),
        ('The <code>rail</code> field',
         """<b>The <code>rail</code> field</b> of a row of
      <code>/idx/&lt;term&gt;.json</code> is the rail the bill&#39;s card
      draws: one entry a stop, in the order the bill travelled, each the
      stop&#39;s letter &mdash; <code>I</code> introduced, <code>H</code>,
      <code>S</code>, <code>G</code> the Governor, <code>L</code> the statute
      book, <code>V</code> the voters &mdash; with its mark as in
      <code>passage</code>, except that a chamber where the bill was held for
      interim study is <code>s</code> where <code>passage</code> has
      <code>x</code>, and one where it lies on the table while the session
      still sits is <code>t</code> where <code>passage</code> has
      <code>h</code>; then the day and a word or two of how it went
      where there are any. The card draws the day under each stop; the words
      are what its rail says to a reader who hears the page. It is not in
      bills.csv."""),
        ("A constitutional amendment&#39;s ballot",
         """<b>A constitutional amendment&#39;s ballot.</b> What the
      voters made of an amendment both chambers sent them is the
      docket&#39;s word where it records one, and otherwise
      <code>ballot_results.json</code>&#39;s, a file in the repository that
      no script writes: """ + _bw + """. An amendment needs two thirds of the votes cast on it,
      so the <code>status</code> says ratified or not ratified by that
      measure and not by a majority, and a bill&#39;s own page shows the two
      counts beside it."""),
        ('The <code>chapter</code> column',
         """<b>The <code>chapter</code> column</b> is the chapter of
      that year's session laws the bill became: the bill&#39;s status page
      where the General Court gives one, and otherwise the docket&#39;s law
      line &mdash; &ldquo;1, special session&rdquo; for a special session's
      own numbering. It is empty for a bill that did not become law, and for
      a few laws whose chapter this site could not take from the docket: it
      gives none, gives one number to two bills in a year &mdash; one of them
      a typing error the docket cannot say which &mdash; or writes it in a
      form not yet read."""),
        ('A blank cell is usually an answer',
         """<b>A blank cell is usually an answer.</b> In
      proceedings.csv a sitting with no <code>start_seconds</code> has no
      moment in a recording to point at. Most have no recording to link at
      all, and nearly all of those are older than the General Court&#39;s
      YouTube channels, which begin in """ + STREAM_START_WORDS + """; a bill passed on a consent
      calendar was adopted in a block and never taken up on its own; the rest
      have a recording in which the moment has not been found yet, and
      <code>how_placed</code> says which. In bills.csv,
      <code>roll_calls</code> counts the roll calls on the bill itself, where
      each member&#39;s vote is recorded by name, and leaves out procedural
      ones such as suspending the rules. It counts from the General
      Court&#39;s roll-call files, which begin in 1999, so a bill from before
      then has none here, even where the docket gives a roll call&#39;s tally
      and the printed journals name who voted. A later bill with none was
      decided by a voice or division vote, which records no individual
      member, or has no floor vote on record."""),
    ]
    folded = "".join(
        f'\n    <details class="dpfold"><summary><span>{lead}</span></summary>'
        f'<p>{text}</p></details>' for lead, text in notes)

    sections = {
        "downloads": f'''<p>These are built from the same files the pages are drawn
      from, by the same run, so a download and a page cannot disagree. They
      are rebuilt whenever the site is. Every file is CSV, UTF-8, with a header
      row.</p>''',

        "coverage": f'''<p>Every bill back to 1989 has a title, a status and an
      outcome. The other columns are filled wherever this site has read them
      from the record, and the table below counts how far that reaches in
      each term. An empty cell has one of three reasons. The record may leave
      it empty: a rules or memorial resolution names no sponsor, and a
      resolution that neither chamber referred has no committee, and the
      Committee column counts such a bill, and one that was never
      introduced, as covered, where its docket shows it was never sent to
      one (<code>committee_none</code> in the manifest says how many), and
      the Sponsor column counts a resolution the chamber itself offered
      (&ldquo;Offered by the House of Representatives&rdquo;) as covered
      (<code>sponsor_body</code>). The
      document that would fill it may not be here, or may be here in a
      version that does not name it &mdash; mostly the text of older
      resolutions and petitions, which is where sponsors before 2023 are
      read from, and a few budget bills and bills of 1993–1994 whose saved
      page is not the bill as introduced. Or the record gives it and this
      site does not read it from there yet, as with some committee referrals
      the docket records.</p>
    <!-- The box scrolls sideways on a phone (the table is 420px in 336), so
         there it can be reached and panned with a keyboard: app.js makes a
         box so marked a Tab stop while its content is wider than it is, and
         only then (scrollStops). Each heading says it heads a column and
         each term that it heads its row. -->
    <div class="covwrap" data-scrollstop="1" role="region"
      aria-label="How much of each column is filled, by term"><table class="cov">
      <thead><tr><th scope="col">Term</th><th scope="col">Bills</th>
        <th scope="col">Sponsor</th><th scope="col">Committee</th>
        <th scope="col">Topic</th><th scope="col">Passage</th></tr></thead>
      <tbody>{cov_rows}</tbody></table></div>''',

        "before": f'''<p><b>A bill number is not a key.</b> HB100 names a different bill in every
      biennium, so every table carries a <code>term</code> and
      the pair <code>bill</code>&nbsp;+&nbsp;<code>term</code> is what joins
      them. Getting this wrong silently merges two centuries of different
      bills, which is a mistake this project has made and fixed.</p>{folded}''',

        "using": '''<p>The record itself is the State of New Hampshire&#39;s and is
      public. This site adds the parsing, the joining and the plain-English
      summaries. Use it for whatever you like; a link back to
      graniterecord.org helps somebody check your working, which is the point
      of publishing the whole thing rather than a chart of it.</p>
    <p class="dpnote">Found something that looks wrong? The page for that bill
      links the General Court&#39;s own record so the two can be compared, and
      its <i>Report a problem</i> button tells us.</p>''',

        "how-built": how_built,
        "privacy": privacy_text(),

        "developers": f'''<h3 class="dph3">The Data API</h3>
    <p><a href="api.html">The Data API</a> is the whole record as files a
      program can read: every bill&#39;s full history, one term to a file;
      one SQLite database with every table here and the committee reports and
      their reasoning; and people.json, which joins every number the General
      Court uses for a person. Each file is described column by column in
      <a href="data/schema.json">data/schema.json</a>. No key and no account:
      they are plain files, rebuilt every night.</p>
    <h3 class="dph3">The Manifest</h3>
    <p><a href="data/manifest.json">data/manifest.json</a> lists
      every table with its rows, byte size and column names, so a script can
      discover what is here in one request instead of guessing from
      filenames. The site&#39;s own JSON is served from this origin too and is
      open to cross-origin requests: <code>idx/&lt;term&gt;.json</code>, each
      term&#39;s bills as the bill list and the search read them, which the
      manifest lists with their addresses and sizes;
      <a href="legislators.json">legislators.json</a>; and
      <a href="rollcalls_index.json">rollcalls_index.json</a>. Every
      term&#39;s file together is every bill. One file of all of them,
      index.json, was retired on October 5, 2026, when it had grown to nine
      tenths of the largest file this site&#39;s host will serve; the same
      bills are bills.csv above, in one table.</p>
    {feeds(site)}
    <h3 class="dph3">Read the Code</h3>
    <p>Every script that fetches, parses and builds this site is public, so a
      figure here can be traced to the line that produced it.</p>
    <p><a class="out" href="https://github.com/granite-record/granite-record"
      target="_blank" rel="noopener">granite-record on GitHub</a> &mdash; MIT
      licensed. The logo and icons are not in it: they are used under license
      from their owners.</p>
    <dl class="repo">
      <dt>What a clone gets</dt>
      <dd>{_rf}The roll-call history as the General Court published it, and
        the handful of files a person made by hand &mdash; the timings taken
        with a stopwatch, the corrections, the offices filled in from official
        sources, the voters&#39; counts on the constitutional amendments.</dd>
      <dt>What it does not</dt>
      <dd>The rest of the record &mdash; the dockets, the database dump, the saved
        bill pages, the calendars and the journals &mdash; which is the
        General Court&#39;s and changes as it does; the caption files this site
        reads timestamps out of, about 20 GB, and the audio of a few dozen
        recordings transcribed here, about 15 GB; and the built site, which
        one run regenerates. All of it can be fetched or built again, and a
        repository carrying it would be unusable.</dd>
      <dt>Rebuilding it</dt>
      <dd>A fresh clone has almost nothing to build from; the README says how
        to fetch the record, and how gently. With the record on disk,
        <code>python3 build_all.py --local</code> builds the whole site and
        asks the General Court for nothing. <code>python3 preflight.py</code>
        runs the checks, and most of them need no record at all.</dd>
    </dl>''',

        "lists": '''<p>Every bill, legislator, committee and town as a plain link: no
      JavaScript, no search box, nothing to load. It is the version of this
      site that works anywhere, and it is what a crawler follows.</p>
    <p><a class="dpgo" href="directory.html">Open the directory</a></p>''',
    }
    # THE DOWNLOADS TABLE TAKES THE SECTION'S WHOLE WIDTH, under its heading
    # and its sentence rather than in the column of prose beside the
    # heading: five columns in a hundred characters' width left what each
    # file holds a column of three words a line.
    wide = {"downloads": f'''<div class="dptablewrap dpwide"><table class="dpdl" role="table">
      <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">File</th>
        <th scope="col" role="columnheader">What it holds</th>
        <th scope="col" role="columnheader" class="n">Rows</th>
        <th scope="col" role="columnheader" class="n">Size</th>
        <th scope="col" role="columnheader"><span class="sr">Download</span></th></tr></thead>
      <tbody role="rowgroup">{"".join(dl_row(t) for t in others)}{vote_rows}</tbody></table></div>'''}
    # THIS PAGE'S OWN ADDRESS, NOT A BARE "#" (23 October 2026). The page
    # carries <base href="/">, so href="#downloads" resolved to the home page
    # and every "On this page" link left the Data page. clean_links turns
    # /data.html#downloads into the address the host serves, /data#downloads.
    onp = "".join(f'<li><a href="/data.html#{sid}">{title}</a></li>' for sid, title in DATA_SECTIONS)
    secs = "".join(
        f'''
  <section class="dpsec" id="{sid}" aria-labelledby="{sid}-h">
    <h2 class="dpsech" id="{sid}-h">{title}</h2>
    <div class="dpsecb">{sections[sid]}</div>{wide.get(sid, "")}
  </section>''' for sid, title in DATA_SECTIONS)
    body = f'''<div class="datapage">
  <header class="dphead">
    <h1>The Data</h1>
    <p class="dplead">The bills, roll calls, member votes, sponsors, hearings
      and sitting legislators behind this site are free to download as
      spreadsheets, built from the General Court&#39;s own records:
      {sum(t["rows"] for t in tables):,} rows across {len(tables)} tables, as
      CSV. The code that builds them is public under the MIT License.</p>
    <details class="dponp"><summary>On this page</summary>
      <nav class="dponpb" aria-label="On this page"><ol>{onp}</ol></nav></details>
  </header>{secs}
</div>'''

    page = S.page(tmpl, path="/data.html", base=base,
                  title="The data | Granite Record",
                  og_title="The data",
                  description=("Every New Hampshire bill since 1989, every "
                               "roll call since 1999, and the sponsors and "
                               "hearings on record, as CSV files anyone can "
                               "download."),
                  globals={"GR_STATIC": True}, noscript="",
                  skip_label="Skip to the tables",
                  # NOT the empty string. shell.page only strips the
                  # template's own aria-current inside "if nav_current",
                  # so a page that passes nothing keeps bills.html's --
                  # and this page told every screen reader it was Bills.
                  sr_title="", nav_current="data.html")
    page = page.replace('<div id="results"></div>',
                        f'<div id="results">{body}</div>', 1)
    (site / "data.html").write_text(shell.clean_links(page), encoding="utf-8")
    print(f"  {'data.html':<28} the same tables, described")


def bill_indexes(site, origin):
    """The bill index the site publishes, one JSON file per term, for the
    manifest: each term, its address, its bills and its bytes, newest term
    first -- the order meta.json names them in, and site_read reads them in.

    THE MANIFEST NAMES THEM because it is where a program starts (the data
    page says so, and the host lets another site read it), and the files are
    the site's own JSON rather than a table here: every bill's row, as the
    bills page and the search read it. One request finds every term's file
    and how big it is."""
    rows = SR.bill_index_or_stop(site, "build_exports.py")
    counts = {}
    for r in rows:
        counts[r["term"]] = counts.get(r["term"], 0) + 1
    return {
        "what": "Every bill's row as the site's own bill list and search read "
                "it -- title, sponsor, committees, topic, status, passage -- "
                "as JSON, one file per term, newest term first. Together they "
                "are every bill of every term; bills.csv is the same bills as "
                "one table.",
        "terms": [{"term": t, "url": f"{origin}/idx/{t}.json", "bills": n,
                   "bytes": (Path(site) / "idx" / f"{t}.json").stat().st_size}
                  for t, n in counts.items()],
    }


# What a hearing in a bill's record carries that the bill files leave out.
#   reports    the Senate's hearing reports: the members of the public who
#              testified, by name, and what each said. A bill's page shows
#              them one bill at a time; a file of every bill is a list of
#              private people's positions, which is the owner's call
#              (docs/design/api/DESIGN.md, Q21).
#   title      the YouTube video's own title, and
#   predicted  the meeting's called time less the stream's start, which
#              YouTube's API reports: YouTube's metadata, which the owner
#              asked to keep out, and
#   watch      a YouTube watch link, which waits on her answer about
#              YouTube's terms (Q18). video_id stays, as proceedings.csv
#              already publishes it.
API_LEAVES_OUT = ("reports", "title", "predicted", "watch")


def api_record(rec):
    """A bill's record as the bill files publish it: the page's own, less
    what API_LEAVES_OUT names on each of its hearings (stations)."""
    st = rec.get("stations")
    if not st:
        return rec
    return {**rec, "stations": [{k: v for k, v in s.items() if k not in API_LEAVES_OUT}
                                if isinstance(s, dict) else s for s in st]}


def bill_files(out, site, collect=None, cache=False):
    """Every bill's full record, one gzipped JSON Lines file a term:
    bills-<term>.jsonl.gz (the data API's branch 3; docs/design/api/DESIGN.md,
    2.4). Each line is the record the bill's own page carries, as the bill
    pages handed it on (site_read.handed), with "key" put first,
    "2025-2026/HB1442": a bill number is a key only with its term. Lines run
    in the order bills.csv lists them (bill_order). Returns their rows for the manifest's "files".
    collect(term, record), where given, is handed every record on the way,
    so that the database's tables read the same records in the same pass.

    A TERM AT A TIME. All nineteen terms' records are about 900 MB of JSON
    opened; holding them at once is gigabytes on the nightly's machine. Each
    term is read from its own file of the hand-off, written, and let go.

    THE BYTES ARE THE SAME FOR THE SAME RECORDS. The gzip header names no
    file and no time (mtime 0), so a night that changed nothing writes the
    file it wrote before, and the manifest's sha256 says so. And the build's
    own run (`cache`, its folder) takes a term's file from .build_cache where
    the same lines were packed before (build_cache.Packed), rather than pack
    them again: a finished term's file is the same every night, and packing
    the nineteen was 18 s of the step on the laptop (16 November 2026).

    EVERY BILL OR NONE. Each term is written under a temporary name and
    checked against its bill index; only when every term holds every bill do
    the files take their names. A page no index names is left out and said.
    Otherwise the build stops with the counts and none is published
    (CLAUDE.md, a writer run on a subset)."""
    import hashlib
    import re as _re
    import build_cache as BC
    site = Path(site)
    packs = BC.Packed("bill_files", "gzip-9", cache)
    idx = SR.bill_index_or_stop(site, "build_exports.py")
    term_of, years_of, want = {}, {}, {}
    for b in idx:
        t = str(b.get("term") or "")
        if _re.fullmatch(r"\d{4}-\d{4}", t) and b.get("year"):
            term_of[(str(b["year"]), str(b["id"]).upper())] = t
            years_of.setdefault(t, set()).add(str(b["year"]))
            want[t] = want.get(t, 0) + 1
    pages = [(d.name, f.stem.upper()) for d in sorted((site / "bill").glob("*")) if d.is_dir()
             for f in d.glob("*.html")]
    # NO PAGES AT ALL is a site built without them (a fixture, or a build
    # stopped short), said and not written; SOME PAGES is a subset, refused.
    if not pages:
        print(f"  {'bills-<term>.jsonl.gz':<28} not written: no bill pages in {site}/bill/")
        return []
    stray = sorted(f"{y}/{b}" for y, b in pages if (y, b) not in term_of)
    rows, short, parts = [], {}, []
    for term in sorted(want, reverse=True):
        recs = [r for y, b, r in SR.handed(site, years=sorted(years_of[term]))
                if term_of.get((y, b)) == term]
        if len(recs) != want[term]:
            short[term] = (len(recs), want[term])
            continue
        recs.sort(key=lambda r: BO.bill_key(r.get("id")))
        if collect:
            for r in recs:
                collect(term, r)
        # A LINE AT A TIME into the gzip stream, gzip -9 with no name and no
        # time (build_cache.gzip_bytes): the same bytes as one write, since
        # deflate does not depend on how its input is cut. The lines are held
        # for the term, so that a term packed before is taken whole (packs).
        name = f"bills-{term}.jsonl.gz"
        part = out / (name + ".part")
        lines = [(json.dumps({"key": f'{term}/{r["id"]}',
                              **{k: v for k, v in api_record(r).items() if k != "key"}},
                             ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
                 for r in recs]
        opened = sum(len(x) for x in lines)
        part.write_bytes(packs.pack(lines))
        del lines
        parts.append((part, out / name))
        size = part.stat().st_size
        rows.append({"path": f"/data/{name}", "kind": "bills", "term": term,
                     "rows": len(recs), "bytes": size,
                     "sha256": hashlib.sha256(part.read_bytes()).hexdigest(),
                     "encoding": "gzip", "media_type": "application/x-ndjson"})
        flag = "  OVER THE 25 MiB CAP" if size > SAFE else ""
        print(f"  {name:<28} {len(recs):>9,} bills {size / 1e6:>7.1f} MB "
              f"({opened / 1e6:,.1f} MB opened){flag}")
        del recs
    # A PAGE NO INDEX NAMES is no bill of any term: a page left in a laptop's
    # site/ by a bill that has since moved or gone (build_bill_pages writes
    # pages and removes none). It is left out, and said, with what to do.
    if stray:
        print(f"    WARNING: {len(stray)} bill page(s) no term's index names, left out of the "
              f"bill files: {', '.join(stray[:5])}. A page left from an earlier build; "
              "delete it, or build site/ afresh.")
    if short:
        for part, _ in parts:
            part.unlink(missing_ok=True)
        raise SystemExit(
            "The bill files would not hold every bill, so none is written: "
            + "; ".join(f"{t} has {got:,} records of {n:,}" for t, (got, n) in sorted(short.items())))
    for part, final in parts:
        part.replace(final)
    # Every term written: what was packed or taken is what is kept.
    if cache is not False:
        packs.keep()
        print(f"    bill files: {packs.said()}")
    return rows


def api_index(manifest, out, tables, collector):
    """The data API's index, in the manifest a program already reads first
    (DESIGN.md, 2.1 and 2.2): every file in "files", the CSVs included, each
    with its sha256 so a mirror fetches only what moved; schema.json, the
    description of every column and field, written beside them; and what
    the API is ("api"), today's live votes ("live") and every General Court
    source the record is read from ("sources"). A CSV column that schema.json
    does not describe stops the build: nothing is published unexplained."""
    import hashlib
    import api_schema as AS
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    # A column YouTube's metadata would come back in (video_title,
    # scheduled_seconds) is described nowhere, so it stops the build here.
    api =[f for f in manifest["files"] if not f.get("skipped")]
    db = next((f for f in api if f.get("kind") == "database"), None)
    db_columns = db.pop("columns", None) if db else None
    people_csv = out / "people.csv"
    people_columns = []
    if any(f["path"].endswith("/people.csv") for f in api):
        with people_csv.open(encoding="utf-8", newline="") as fh:
            people_columns = next(csv.reader(fh), [])
    bad = AS.undescribed_columns(tables, people_columns, db_columns)
    if bad:
        raise SystemExit("These columns are not described in api_schema.py, and a column "
                         "is not published unexplained: "
                         + ", ".join(f"{f}:{c}" for f, c in bad))
    broken = AS.broken_keys(out, tables)
    if broken:
        raise SystemExit("schema.json would declare keys tonight's files break, and a tool "
                         "that checks them would refuse the files: "
                         + "; ".join(f"{f} {c}: {why}" for f, c, why in broken))
    # Every file with its checksum, kind and type, people.json and
    # people.csv included, so a mirror can tell what moved.
    for f in api:
        p = out / f["path"].rsplit("/", 1)[-1]
        if not f.get("sha256") and p.exists():
            f["sha256"] = sha(p)
        if f["path"].endswith("/people.json"):
            f.setdefault("kind", "people")
            f.setdefault("media_type", "application/json")
        elif f["path"].endswith("/people.csv"):
            f.setdefault("kind", "people")
            f.setdefault("media_type", "text/csv")
    csvs = [{**t, "sha256": sha(out / t["file"])} for t in tables]
    built = manifest["generated"]
    pkg = AS.package(csvs, api, manifest["base"], built, sorted(collector.keys),
                     sorted(collector.station_keys), db_columns, people_columns)
    (out / "schema.json").write_text(json.dumps(pkg, indent=1, ensure_ascii=False) + "\n",
                                     encoding="utf-8")
    undoc = [f["name"] for r in pkg["resources"] for f in (r.get("schema") or {}).get("fields", [])
             if f.get("x-stability") == "undocumented"]
    print(f"  {'schema.json':<28} {len(pkg['resources']):>9,} files described"
          + (f"; the bill records carry {len(undoc)} field(s) not yet described: "
             + ", ".join(undoc) if undoc else ""))
    manifest["files"] = (
        [{"path": f"/data/{t['file']}", "kind": "table", "rows": t["rows"], "bytes": t["bytes"],
          "sha256": t["sha256"], "media_type": "text/csv"} for t in csvs]
        + manifest["files"]
        + [{"path": "/data/schema.json", "kind": "schema", "bytes": (out / "schema.json").stat().st_size,
            "sha256": sha(out / "schema.json"), "media_type": "application/json"}])
    manifest["api"] = {
        "format": AS.FORMAT, "status": "beta", "stable_from": "2027-02-01",
        "docs": "https://graniterecord.org/api", "schema": "https://graniterecord.org/data/schema.json",
        # A beta change is announced here a week before it is made (Q11).
        "notices": [],
    }
    manifest["live"] = {"votes": "https://graniterecord.org/api/live/votes/{date}"}
    manifest["sources"] = [{"source": s_, "lands": w} for s_, w in AS.SOURCES]


def database_file(out, collector, joined, cache=False):
    """The data API's database (api_db.py): every table above and the
    record's committee reports, in one SQLite file in xz. Returns its row
    for the manifest's "files", or none where it is not written -- and then
    it is not listed, and a file an earlier build left is taken away, so the
    manifest never names a file that is not tonight's. Says each table's
    rows; stops on a table that must hold rows and holds none, and warns of
    one that may be empty. `cache`, the build's own run's: the xz of a
    database whose bytes were packed before is taken from .build_cache
    (api_db.write)."""
    path = out / api_db.NAME
    why = ("no bill records were read" if not collector.bills else
           "no people join (no db/Legislators.psv or generated/careers.json here)"
           if joined is None else None)
    if why:
        path.unlink(missing_ok=True)
        print(f"  {api_db.NAME:<28} not written: {why}")
        return []
    row = api_db.write(out, collector, joined[0], cache=cache)
    must = ("bills", "rollcalls", "votes", "vote_values", "sponsors", "legislators",
            "proceedings", "people", "person_numbers", "committee_reports")
    empty = [t for t in must if not row["counts"].get(t)]
    if empty:
        path.unlink(missing_ok=True)
        raise SystemExit(f"The database's {', '.join(empty)} came out empty; not publishing it.")
    flag = "  OVER THE 25 MiB CAP" if row["bytes"] > SAFE else ""
    print(f"  {api_db.NAME:<28} {row['rows']:>9,} rows  {row['bytes'] / 1e6:>7.1f} MB "
          f"({row['opened_bytes'] / 1e6:,.1f} MB opened){flag}")
    print("    " + ", ".join(f"{t} {n:,}" for t, n in row["counts"].items()))
    for t in ("docket_reports", "interim_study", "testimony", "meetings"):
        if not row["counts"].get(t):
            print(f"    WARNING: the database's {t} is empty"
                  + (": meetings.json is not here" if t == "meetings" else ""))
    return [row]


def people_join(site, data, db="db", careers="generated/careers.json",
                register="generated/person_numbers.json"):
    """Every number the General Court uses for a person, joined to one person
    number (src/lib/people.py says how, and src/ops/person_numbers.py issues
    the numbers): (people, report), or None where the inputs are not on this
    disk -- a clone without the database dump builds everything else, and
    people_files says so."""
    import people as PE
    if PE.emp_to_pid(db) is None or not Path(careers).exists():
        return None
    # The register strictly: one that is there and does not read, or is not
    # well formed, stops the build (PE.load_register), because without it the
    # register would quietly stop winning.
    reg = PE.load_register(register)
    # Each person's "sitting" is whether they sit now (who_sat.sitting_ids, the ids of
    # legislators.csv's members), from the day after Organization Day as the election left the
    # seats; the people model reads the same ids (build_entities), and its view is this file.
    people, rep = PE.build(site, data, db, load(careers, {}), reg,
                           PE.load_links("generated/person_links.json"),
                           sitting=WS.sitting_ids(site))
    if not people:
        raise SystemExit("people.json would hold nobody: the join found no one. "
                         "Not writing an empty file.")
    if rep["missing_issued"]:
        raise SystemExit(f"{len(rep['missing_issued'])} issued person(s) would vanish from "
                         "people.json, their numbers gone from tonight's record: "
                         + ", ".join(rep["missing_issued"][:10])
                         + ". A published number does not disappear; the build stops.")
    bad = PE.check_unique(people)
    if bad:
        raise SystemExit("people.json would hold a number twice, so it is not written: "
                         + "; ".join(bad[:5]))
    return people, rep


def person_map(joined):
    """member_id -> person, for the person column of the tables keyed by
    member_id. Empty where there is no join, and the column is empty."""
    return {mid: p["person"] for p in (joined or ((), None))[0]
            for mid in p.get("member_ids") or ()}


def people_files(out, joined, db="db", careers="generated/careers.json",
                 register="generated/person_numbers.json"):
    """people.json and people.csv, from people_join's answer. Returns their
    rows for the manifest's "files"."""
    import people as PE
    if joined is None:
        print(f"  {'people.json':<28} not written: no {db}/Legislators.psv or {careers} here")
        return []
    people, rep = joined
    rows = PE.write(people, out)
    prov, ruled = len(rep["provisional"]), len(rep["by_rule"])
    print(f"  {'people.json':<28} {len(people):>9,} people  "
          f"{rows[0]['bytes'] / 1e6:>7.1f} MB"
          + (f"  ({ruled:,} numbered by the rule and not in {register} yet)" if ruled else "")
          + (f"  ({prov:,} provisional: no General Court number)" if prov else ""))
    for c in rep["clashes"]:
        print(f"    WARNING: held back, its number {c['person']} is someone else's: "
              f"{', '.join(c['numbers'])}")
    print(f"  {'people.csv':<28} {rows[1]['rows']:>9,} rows  {rows[1]['bytes'] / 1e6:>7.1f} MB")
    for c in rep["careers_not_joined"]:
        print(f"    not joined, for a person: {c['name']} {', '.join(c['numbers'])}")
    for g in rep.get("one_chamber") or []:
        print(f"    WARNING: the joins put two numbers of one chamber in one person, "
              f"{g['same_chamber']}; not issued until a person looks")
    for d in rep["register_disagrees"]:
        print(f"    WARNING: the register disagrees with tonight's join: {d}")
    unplaced = [u["number"] for u in rep["unissued_numbers"] if not u.get("person")]
    if unplaced:
        print(f"    WARNING: {len(unplaced)} number(s) between two issued people, not "
              f"published until a person places them: {', '.join(unplaced[:10])}")
    if rep["unknown_ids"]:
        print(f"    {len(rep['unknown_ids'])} site id(s) stand for no employee number or "
              f"PersonID the roster knows: {', '.join(rep['unknown_ids'][:10])}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="site")
    ap.add_argument("--data", default="data")
    ap.add_argument("--base", default="https://graniterecord.org")
    a = ap.parse_args()
    site = Path(a.site)
    out = site / "data"
    out.mkdir(parents=True, exist_ok=True)

    print("Bulk downloads:")
    joined = people_join(site, a.data)
    person_of = person_map(joined)
    tables = [bills(out, site), legislators(out, site, person_of), rollcalls(out),
              proceedings_table(out, site), sponsors(out, a.data, person_of, site)]
    tables += votes(out, a.data)

    over = [t for t in tables if t["over_cap"]]
    # THE DATA HAS TO CARRY ITS OWN PROVENANCE. Somebody who downloads a few
    # million rows and comes back to them in a year has only this file to say
    # whose record it is, when it was true, and what they may do with it. The
    # repository's LICENSE says all of that and does not travel with a CSV.
    #
    # "source" used to name THIS site, which reads as a claim of origin over
    # the state's own record. It is "site" now, and "upstream" names where the
    # record actually comes from.
    manifest = {
        "what": "Granite Record bulk downloads. Public record of the New "
                "Hampshire General Court, rebuilt from the General Court's "
                "own published sources.",
        "base": "https://graniterecord.org/data/",
        "site": "https://graniterecord.org",
        "upstream": "https://gc.nh.gov",
        "generated": build_date.now().replace(microsecond=0).isoformat(),
        # One wording for every download (api_db.RIGHTS, the owner's).
        "rights": api_db.RIGHTS,
        "caveat": "An empty cell has one of three reasons: the record leaves "
                  "it empty (a document that names no sponsor, a resolution "
                  "never referred to a committee, a sitting with no "
                  "recording); the document that would fill it has not been "
                  "collected, or not in a version that names it; or the "
                  "record gives it and this site does not read it, or match "
                  "it to a member, yet. coverage says how much of each "
                  "column of bills.csv is filled per term.",
        "tables": [{k: v for k, v in t.items() if k != "over_cap"}
                   for t in tables],
    }
    manifest["bill_indexes"] = bill_indexes(site, manifest["site"])
    # THE PUBLIC DATA API'S FILES (docs/design/api/DESIGN.md; the owner's OK
    # of 30 October 2026). Built unlinked until the announcement: listed here,
    # under a key of their own, and not on the data page, so that nothing a
    # reader sees today moves while they are built.
    collector = api_db.Collector()
    # THE PACKED FILES OF THE BUILD'S OWN RUN are kept in .build_cache, each
    # by the bytes it packs (build_cache.Packed): the bill files, the bill
    # texts and the database, taken whole where those bytes were packed before.
    import build_cache as BC
    # THE API'S RECORDS, A FILE EACH (api_records.py; the owner's word of 16
    # November 2026): the sitting term's bills, and every term's bill texts
    # (bill-texts-<term>.jsonl.gz), from the records the bill files read in
    # the same pass; the rest from the CSVs above, written once they are.
    records = api_records.Records(SR.bill_index_or_stop(site, "build_exports.py"), site,
                                  cache=BC.CACHE)
    manifest["files"] = people_files(out, joined) + bill_files(
        out, site, collect=lambda term, r: (collector.add(term, r), records.add_bill(term, r)),
        cache=BC.CACHE)
    manifest["files"] += records.text_files(out)
    manifest["files"] += database_file(out, collector, joined, cache=BC.CACHE)
    api_index(manifest, out, tables, collector)
    manifest["api"]["records"], said = api_records.write(
        site, out, records, people=joined[0] if joined else None, person_of=person_of, base=a.base)
    print("\n".join(said))
    over += [{"file": f["path"].rsplit("/", 1)[-1], "bytes": f["bytes"]}
             for f in manifest["files"] if f["bytes"] > SAFE]
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=1), encoding="utf-8")
    total = sum(t["bytes"] for t in tables)
    print(f"  {'manifest.json':<28} {len(tables):>9,} tables "
          f"{total / 1e6:>7.1f} MB in all")
    if over:
        raise SystemExit(
            "\nThese are past what Cloudflare Pages will take (25 MiB) and "
            "the deploy\nwould fail on them:\n  "
            + "\n  ".join(f'{t["file"]} at {t["bytes"] / 1e6:.1f} MB'
                          for t in over)
            + "\nSplit them before publishing.")
    cov = coverage(out)
    manifest["coverage"] = {
        "what": "How much of each column of bills.csv is filled, per term. "
                "An empty cell is a field the bill's own record leaves empty, "
                "one this site has not collected, or one the record gives "
                "that this site does not read yet; the data page gives "
                "examples of each.",
        "columns": SPARSE, "by_term": cov,
        "sponsor_body": "Resolutions the chamber itself offered (\"Offered by "
                        "the House of Representatives\"), which name no member; "
                        "the data page's Sponsor figure counts them as covered.",
        "committee_none": "Bills with no committee whose record shows they "
                          "never had one (a resolution never referred, a "
                          "bill never introduced); each term's count is "
                          "beside it, and the data page's Committee figure "
                          "adds it to the committee count.",
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=1), encoding="utf-8")
    data_page(site, out, tables, a.base, cov)
    import api_page
    api_page.write(site, manifest, a.base)
    print("\nEvery table names its rows and columns in manifest.json, so a "
          "program can\nfind what is here in one request.")


if __name__ == "__main__":
    main()
