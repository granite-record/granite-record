#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-07.82
"""
A page's worth of data for every committee.

    python3 src/pages/build_committees.py --site site --data data

WHAT A COMMITTEE PAGE ANSWERS

Bill-first search answers "what happened to HB 1442". This answers "what did
Legislative Administration do on 3 March", which is the question a reporter or
a member of that committee actually asks, and the site could not answer it at
all.

WHERE EACH PART COMES FROM

  identity, leadership, room   committees.json          fetch_committees.py
  clerk, purpose               committee_details.json   fetch_committee_details.py
                               (joined by committee_details.read, which says
                               which file gives which field)
  who sits on it               data/committee_members.json
                                                        fetch_committee_members_db.py
  bills referred               site/idx/<term>.json     the bill index
                               (site_read.bill_index)
  what happened on a day       proceedings.csv          one row per
                                                        (bill, date, kind, recording)
  when in the recording        each bill's stations,    the bill pages'
                               site-records/            records, handed on
                               (site_read.handed)       (build_bill_pages)
  what the committee decided   committee_reports.json, senate_reports.json

The web pages give the chair and the room and not the House rosters; the
database gives both chambers' rosters and no leadership. Neither alone is a
committee page.

THE DAY NARRATIVE

Composed from proceedings.csv rather than written, in the same spirit as the
bill narratives: every clause is a row somebody can check. A day reads

    The Committee on Education met on January 28, 2026 for public hearings on
    HB1123, HB319 and HB722. It also held an executive session on HB1142, and
    recommended that the House find it inexpedient to legislate, 12-2.

and the recommendation half only appears when committee_reports.json has one
for that bill. A committee that met and whose report is not on file gets the
first sentence and nothing more, which is the honest outcome.

WHAT HAPPENED TO EACH BILL AT A MEETING, AND WHAT THE COMMITTEE REPORTED

Each meeting carries `outcomes`, one entry a bill: the kinds of sitting it
had, the online sign-ins at a hearing, and what the committee voted there --
its recommendation with the tally and the minority's, an interim study
report (one not recommending future legislation marked killed), a retention
-- or, where it voted nothing, the day the docket dates its vote. Each bill
of the Bills tab carries `reported`: the committee's acts on it, each dated
by the meeting it was voted at. committee_acts.py says how each is read off
the bill's docket, and why by the docket's vote date (the person's feedback
of 9 October 2026, items 1 and 12, and v8).

Writes site/committees.json and site/committee/<code>.json. It writes no HTML:
the page is app.js with one committee open, the same way a bill's page is.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import collections
import json
import re
import shutil
import types

import proceedings as P
import prior_roster as PR
import bill_order as BO
import build_date
import committee_acts as CA
import committee_details as CD
import committee_names as CN
import components as C
import house_committees as HC
import live_hook
import names
import report_check as RC
import shell as S
import structured as LD
import site_read as SR

# The kinds proceedings.csv records, in the order a committee day runs, with
# the plural the narrative needs.
KIND_ORDER = ["public hearing", "hearing", "executive session",
              "full committee work session", "subcommittee work session",
              "work session", "committee of conference"]
PLURAL = {
    "public hearing": "public hearings",
    "hearing": "hearings",
    "executive session": "executive sessions",
    "full committee work session": "full committee work sessions",
    "subcommittee work session": "subcommittee work sessions",
    "work session": "work sessions",
    "committee of conference": "committees of conference",
}
def fdate(d):
    """"March 3, 2026", in a sentence: shell.date_words."""
    return S.date_words(d or "", "full")


def plain_name(nm):
    """"Thomas, Douglas" as "Douglas Thomas", which is how a committee page
    names its chair. The roster files a person surname-first; the committee
    pages do not, and the two are matched on this."""
    a = (nm or "").split(",")
    return f"{a[1].strip()} {a[0].strip()}" if len(a) > 1 else (nm or "")


def andlist(xs):
    xs = list(xs)
    if not xs:
        return ""
    if len(xs) == 1:
        return xs[0]
    return ", ".join(xs[:-1]) + " and " + xs[-1]


def spaced(bill):
    """HB1123 as "HB 1123", the way the site writes a bill number."""
    m = re.match(r"^([A-Z]+)\s*(\d+.*)$", (bill or "").upper())
    return f"{m.group(1)} {m.group(2)}" if m else (bill or "")


def recommendation(reports, term, bill, committee=""):
    """What THIS committee recommended, and the vote, if it is on file.

    The committee name is not optional. A bill is reported by a House
    committee and then, if it passes, by a Senate one; several bills are also
    re-referred and reported twice by different committees of the same
    chamber. Taking the first report on file gave a committee another
    committee's recommendation -- 8 executive sessions of the current term,
    including one where a House committee was credited with a decision made
    across the building.

    Where no report on file is this committee's, nothing is said. A sitting
    day with a hearing and no attributable report is the ordinary case, and
    silence is the honest form of it.
    """
    want = (committee or "").strip().lower()
    for rec in (reports.get(term, {}) or {}).get(bill, []) or []:
        maj = (rec.get("majority_recommendation") or "").strip()
        if not maj:
            continue
        if want:
            said = [(r.get("committee") or "").strip().lower()
                    for r in rec.get("reports") or []]
            if said and want not in said:
                continue
        vote = ""
        for r in rec.get("reports") or []:
            if (r.get("side") or "").lower().startswith(("majority", "committee")):
                y, n = r.get("vote_yeas"), r.get("vote_nays")
                if y is not None and n is not None:
                    vote = f"{y}–{n}"
                break
        return maj.lower(), (rec.get("minority_recommendation") or "").strip().lower(), vote
    return "", "", ""


def meeting_kinds(kinds):
    """The kinds of sitting a bill had at one meeting, in the order a
    committee day runs (KIND_ORDER), whatever order its rows came in."""
    return [k for k in KIND_ORDER if k in kinds] + [k for k in kinds if k not in KIND_ORDER]


def is_ahead(date):
    """Whether a committee day is still to come on the day the site is built:
    scheduled, not met."""
    return str(date or "")[:10] > build_date.today().isoformat()


def narrate(name, chamber, date, items, reports):
    """One committee day, in sentences, from the rows themselves."""
    by_kind = collections.defaultdict(list)
    for it in items:
        by_kind[it["kind"]].append(it)
    kinds = [k for k in KIND_ORDER if k in by_kind] + \
            [k for k in by_kind if k not in KIND_ORDER]
    if not kinds:
        return ""

    # A name that says "Committee" itself is not "the Committee on" it
    # (components.cmte_title, 16 October 2026).
    who = f"The {C.cmte_title(name)}" if not name.lower().startswith("committee") \
        else name
    out = []
    first = kinds[0]
    bills = andlist(spaced(i["n"] or i["bill"]) for i in by_kind[first])
    many = len(by_kind[first]) > 1
    noun = PLURAL[first] if many and first in PLURAL else first
    # "met on April 30, 2026 for public hearing on SB 624-FN" -- the singular
    # needs its article. 248 sitting days of the current term read that way,
    # which is the site speaking in its own voice and getting it wrong.
    art = "" if many else ("an " if noun[:1] in "aeiou" else "a ")
    # A day still to come is scheduled, not met. The docket carries sittings
    # ahead of time -- a committee's executive session booked for the end of
    # the month -- and the page said the committee "met" on a day seventeen
    # days off.
    ahead = is_ahead(date)
    met, held = (("is scheduled to meet", "It is also scheduled to hold") if ahead
                 else ("met", "It also held"))
    out.append(f"{who} {met} on {fdate(date)} for {art}{noun} on {bills}.")

    for k in kinds[1:]:
        bs = andlist(spaced(i["n"] or i["bill"]) for i in by_kind[k])
        noun = PLURAL[k] if len(by_kind[k]) > 1 and k in PLURAL else k
        out.append(f"{held} {'an' if noun[0] in 'aeiou' else 'a'} "
                   f"{noun} on {bs}." if len(by_kind[k]) == 1
                   else f"{held} {noun} on {bs}.")

    # What it decided, where a report says so. Only executive sessions produce
    # a recommendation, and only some of those have a report on file yet.
    #
    # NOT FOR A SITTING THAT HAS NOT HAPPENED. `ahead` was worked out above and
    # used only to choose the verb, so a committee page read "is scheduled to
    # meet on September 30, 2026 ... On HB 1292-FN it recommended refer for
    # interim study, 17-1" -- a tally under a meeting seventeen days off.
    #
    # The vote itself is real and stays where it belongs. A bill voted on in
    # one executive session can have a SECOND booked months later -- for the
    # interim study the report itself asks for -- and committee_reports.json
    # carries no date, so recommendation() cannot tell the two sittings apart
    # and attached the first vote to both. Suppressing it on the future one
    # leaves it on the page of the meeting it was taken at.
    #
    # 23 recommendations across 4 committee pages were being narrated this way.
    said = []
    for it in ([] if ahead else by_kind.get("executive session", [])):
        maj, minor, vote = recommendation(reports, it["term"], it["bill"], name)
        if not maj:
            continue
        body = "House" if chamber == "H" else "Senate"
        bit = (f"On {spaced(it['n'] or it['bill'])} it recommended that the "
               f"{body} find it {maj}" if maj.startswith("inexpedient")
               else f"On {spaced(it['n'] or it['bill'])} it recommended "
                    f"{maj}")
        if vote:
            bit += f", {vote}"
        if minor and minor != maj:
            bit += f", with a minority recommending {minor}"
        said.append(bit + ".")
    out += said
    return " ".join(out)


# A committee of conference is named for one bill whenever the chambers
# disagree, every session. It is on no list of standing committees and it has
# not gone anywhere, so it is never filed as archived.
NEVER_ARCHIVED = {"committee of conference"}


def its_own_sitting(r):
    """Is this proceedings row a sitting of the committee it names?

    NOT A COMMITTEE OF CONFERENCE. A conference is the two chambers'
    conferees on one bill, meeting jointly under House Rule 50, and not a
    sitting of either chamber's standing committee -- the rule
    build_pages.meeting_key already keeps on the Calendar, where SB 14's
    conference drawn as a sitting of Senate Judiciary was the mistake it
    records. A conference row carries a committee because a docket row for
    the bill carried the committee it was referred to: the Senate's notice
    names none -- "Committee of Conference Meeting: 06/16/2025, 12:00 pm,
    Room 100, SH" -- and the House's names none either. Filed under that
    name, this page said "The Committee on Finance met on June 12, 2025 for
    committees of conference on HB 1 and HB 2", of a day House Finance did
    not sit, and reading the House's notices (docket_parser) would have added
    50 such days to 16 House committees in 2025-2026 alone. Before them, 1,031
    conference rows were filed so, and 627 of the committee-days they made
    held nothing else -- counted by chamber and name rather than by page, so
    the pages' own count may differ by a renamed committee or two. The
    conference stays on the bill's page and on the Calendar, where it is its
    own card.
    """
    return bool((r.get("committee") or "").strip() and r.get("date")
                and (r.get("kind") or "").strip().lower() != "committee of conference")


# A NOTICE IS NOT A SITTING ON THE BILL (1 October 2026). proceedings.csv
# reads the docket's notices -- "Public Hearing: 1/12/2012 10:30 AM LOB 207",
# entered on 15 December -- and a notice is entered before the day. HB 1284 of
# 2012 was withdrawn on 4 January, never introduced, and Education's page said
# the committee met on January 12, 2012 for a public hearing on it and on the
# 24th for an executive session; HB 273 of 2017, which the House never
# introduced, stood among the bills Executive Departments and Administration
# heard on 10 January 2017. The rule is proceedings.notice_only, asked of each
# bill's own history (narratives.json) through proceedings.sittings: the rule
# build_site_v2 asks for the bill's stations, so this page and the bill's
# agree by it, and the download and the Learn pages' count with them.
#
# IT WAS FIRST TAKEN FROM WHAT THE BILL'S PAGE DID NOT DRAW (a_sitting_on_it):
# a row with no station on its day was a notice. That left off any row a page
# happened not to draw, held only by a count, and a lookup that missed kept
# every row and said nothing. A row is left off for what its bill's history
# says, and the two guards below hold each direction.
#
# How many rows may be left off before the build stops. FOUR OF 95,422 on 1
# October 2026: HB 1284 of 2012's two, the hearing of the 12th on HB 1512 of
# 2012 (introduced, and withdrawn on the 4th) and HB 273 of 2017's. A ceiling
# well above that lets a few more such bills through and stops the build on a
# count of another kind.
#
# 425 ON 6 OCTOBER 2026, when a meeting a later row of the docket cancelled or
# moved stopped being told as held (narrative.overtaken): HB 114 of 2013's
# hearing of 15 January, cancelled the next morning, and some 420 more of
# 1989-2023, against the six before. Still a few hundred of 95,422; a history
# that read whole terms as withdrawn would leave off tens of thousands.
NOTICE_CEILING = 1000


def notice_guard(notices, ceiling=NOTICE_CEILING):
    """What to stop the build with when more of proceedings.csv's rows are
    left off the committees' days than `ceiling`, or "". A history that
    marked whole terms withdrawn or never introduced would take every sitting
    on their bills off every committee's page, and exit 0."""
    if len(notices) <= ceiling:
        return ""
    return (f"{len(notices):,} rows of proceedings.csv are notices its bill's history "
            "does not tell as a meeting held (withdrawn before the day, never introduced, "
            "or cancelled or moved by a later row), past the "
            f"ceiling of {ceiling} (NOTICE_CEILING): " + ", ".join(notices[:6])
            + ". These are meant to be the docket's notices of meetings that did "
            "not sit. Read what narratives.json says of these bills "
            "before raising the ceiling: left off, they take the committees' "
            "sitting days with them.")


# The statuses build_site_v2 gives a bill that was never introduced: its
# NEVER_INTRODUCED, and preflight holds the two alike.
NEVER_INTRODUCED = {"Refused introduction", "Withdrawn prior to introduction",
                    "Proposed for the special session", "Not introduced"}


def untaken_guard(filed):
    """What to stop the build with when a row filed under a committee's day is
    for a bill the site's index says was never introduced, or "".

    THE OTHER DIRECTION, and the silent one. With narratives.json of another
    build, or holding no history for the bill, no row of it is a notice:
    every row is filed, HB 273 of 2017 is back among the bills Executive
    Departments and Administration heard on 10 January 2017, and the build
    exits 0. The index is the second witness -- its status is build_site_v2's
    word for the same history -- and no committee sat on a bill that was
    never introduced. `filed` is [(the row, the bill's row of the index)]."""
    bad = [f"{r.get('bill')} of {r.get('term')} ({r.get('kind')} {r.get('date')}, "
           f"{meta.get('status')})" for r, meta in filed
           if (meta or {}).get("status") in NEVER_INTRODUCED]
    if not bad:
        return ""
    return (f"{len(bad)} row(s) of proceedings.csv are filed under a committee's day "
            "for a bill the bill index (site/idx) says was never introduced: "
            + ", ".join(bad[:6]) + ". No committee sat on such a bill. Its history "
            "in narratives.json does not say what the index says, so the two are "
            "of different builds or the history is missing: run narrative.py "
            "--all and build_site_v2.py again, then this.")


def years(span):
    """["1989-1990", ..., "2023-2024"] -> "1989 to 2024"."""
    first, last = span[0][:4], span[-1][-4:]
    return first if first == last else f"{first} to {last}"


def runs(terms):
    """["1997-1998", "2009-2010"] -> "1997 to 1998 and 2009 to 2010": years()
    of each unbroken run, so a name a committee carried twice is not said to
    have been carried through the terms between."""
    out, cur = [], []
    for t in sorted(terms):
        if cur and t[:4] != str(int(cur[-1][-4:]) + 1):
            out.append(cur)
            cur = []
        cur.append(t)
    if cur:
        out.append(cur)
    return andlist(years(r) for r in out)


def name_on_the_day(page_name, said):
    """The committee's name as the day's own rows give it.

    `said` is a Counter of the names the day's rows carry. A page is headed
    with the name the committee has now, or last had, and its record reaches
    back past a rename: H26's hearings of 1995 were Corrections and Criminal
    Justice's, and "The Committee on Criminal Justice and Public Safety met on
    March 2, 1995" puts a name on a sitting that the committee did not carry
    for two more years. The page's own spelling is kept wherever the two are
    the same name.
    """
    if not said:
        return page_name
    top = said.most_common(1)[0][0]
    return page_name if CN._norm(top) == CN._norm(page_name) else top


def former_names(page_name, by_name):
    """[{"name", "years"}], oldest first, for every name other than the
    page's own that the committee's bills and sitting days carry. `by_name`
    is {name: set of terms}. What the page and the listing label a committee
    with when a reader arrives by a name it no longer has."""
    out = []
    for nm, terms in by_name.items():
        if not terms or CN._norm(nm) == CN._norm(page_name):
            continue
        out.append((min(terms), nm, {"name": nm, "years": runs(terms)}))
    return [x for _, _, x in sorted(out, key=lambda r: (r[0], r[1]))]


def shared_pages(shared, span_of, index):
    """{page: (code, [{"page", "name", "years", "when"}])} for every page
    written for a code the General Court gave more than one committee.

    `shared` is committee_names.shared(); `span_of` is {page: the sorted
    terms of its bills and sitting days}; `index` is the rows of
    committees.json, whose names are the pages' own. Another page is named
    only where it was written, since a page with no record is nowhere to
    send a reader. "when" says whether the other's record comes "later" or
    "earlier" than this one's, which is what the page's sentence turns on,
    and is "" should the two ever overlap."""
    name = {c["code"]: c["name"] for c in index}
    out = {}
    for page, (code, others) in shared.items():
        mine = span_of.get(page) or []
        if page not in name or not mine:
            continue
        them = []
        for o in others:
            span = span_of.get(o) or []
            if o not in name or not span:
                continue
            them.append({"page": o, "name": name[o], "years": runs(span),
                         "when": ("later" if span[0] > mine[-1] else
                                  "earlier" if span[-1] < mine[0] else "")})
        if them:
            out[page] = (code, them)
    return out


def listing_groups(index, listed, current_term):
    """The committees page's three lists, from what the record can say.

    ARCHIVED IS TWO FACTS, NOT A GUESS. A committee goes to the bottom of the
    page when the General Court's own list of committees today does not
    include it AND everything this record holds for it -- bills referred,
    sitting days -- ends before the term now sitting. That is H05 Education,
    1,530 bills from 1989 to 2024, and the special committees of a term.
    "Disbanded" is not claimed: the records show when a committee stops
    appearing, not whether it was renamed, divided, merged or ended.

    Not on the list is not enough alone. The roster table holds special
    committees -- Commissions, the Family Division, DCYF -- that are on no
    list and have no record at all, and whose members are mostly sitting
    legislators; its "sitting" flag is about the legislator, not the seat, so
    nothing here can say those have ended. They go with the other committees
    that have no record, under a heading that makes no claim either way.

    `index` rows carry "span", the sorted terms of their bills and sitting
    days; `listed` is the codes the General Court's page names. Returns
    (live, idle, archived).
    """
    live, idle, archived = [], [], []
    for c in index:
        span = c.get("span") or []
        if not span:
            idle.append(c)
        elif (c["code"] in listed or c["name"].strip().lower() in NEVER_ARCHIVED
              or span[-1] >= current_term):
            live.append(c)
        else:
            archived.append(c)
    return live, idle, archived


def committee_card(c, dated=False):
    """One committee on the committees index: its name, and what the record
    holds for it -- its years where `dated`, its earlier names, its chair,
    members, and the bills and sessions of every term, said to be so."""
    bits = []
    if dated and c.get("span"):
        bits.append(runs(c["span"]))
    # The earlier name on the card too, so a reader scanning this page for
    # "Corrections and Criminal Justice" finds where it went.
    if c.get("formerly"):
        # "Formerly", as the search says it (17 October 2026).
        bits.append("Formerly " + S.E("; ".join(c["formerly"])))
    # THE TERM BEFORE'S OFFICERS AND MEMBERS, SAID SO (9 December 2026): while a committee's page
    # lists them under roster_note, its card names the term, so "Chaired by" is not read as today's.
    then = f"In {C.term_words(c['roster_of'])}, " if c.get("roster_of") else ""
    if c["chair"]:
        bits.append(f"{then}{'c' if then else 'C'}haired by {S.E(c['chair'])}")
        then = ""
    if c["n_members"]:
        bits.append(f"{then}{c['n_members']} member"
                    + ("" if c["n_members"] == 1 else "s"))
    counts = []
    if c["n_bills"]:
        counts.append(f"{c['n_bills']:,} bill"
                      + ("" if c["n_bills"] == 1 else "s"))
    if c["n_sessions"]:
        counts.append(f"{c['n_sessions']:,} meeting"
                      + ("" if c["n_sessions"] == 1 else "s"))
    # EVERY TERM'S, AND SAID SO (the survey of 7 October 2026, C10).
    # Beside today's chair and members, "1,257 bills · 577 sessions" read
    # as this term's, and Election Law's page says 144 this term. A card
    # already dated by its years says it there.
    if counts and not dated and c.get("span"):
        counts = [" and ".join(counts) + f" since {c['span'][0][:4]}"]
    bits += counts
    return (f'<a class="ccard" href="committee/{S.E(c["code"])}.html">'
            f'<span class="cc-n">{S.E(c["name"])}</span>'
            f'<span class="cc-m">{" &middot; ".join(bits)}</span></a>')


def feed_link(code, name):
    """The head's link to a committee's feed, written once so it can be taken out
    again exactly as it was put in."""
    return (f'<link rel="alternate" type="application/rss+xml" '
            f'title="{S.E(name)} committee updates" href="/feed/committee/{S.E(code)}.xml">')


def bills_in_order(by_term):
    """A committee's referred bills, per term, by number as bills.html lists
    them. Sorted on the id's text this put HB1003 before HB101 on the page:
    the Bills tab shows this file's order and has no sort control.

    The terms newest first, as meta.json names them. They were in whatever
    order index.json held its rows -- 2025-2026, 2023-2024 and then 1989-1990
    upward, the order build_data met the dockets in -- which the page never
    showed (recordTerms sorts them) and the file should not depend on."""
    return {t: sorted(by_term[t], key=lambda b: BO.bill_key(b["id"]))
            for t in sorted(by_term, key=lambda t: str(t or ""), reverse=True)}


# THE CEILING ON COMMITTEE NAMES THAT REACH NO PAGE. A hearing whose
# committee's name matches nothing in data/committees.json is on no committee
# page, and this used to print six of them and exit 0. On 10 September that
# was 15 names; by 24 September, once every older term's manifest had
# arrived, it was 656 -- and House Executive Departments and Administration
# showed no sitting day at all for 1999-2004 -- with nothing in any log to
# say when it happened. committee_names.official brought it to 112: the
# committees of their day that no page existed for (House Commerce of
# 1997-2008, the Senate's Public Affairs and Insurance ...) and a handful of
# fragments the docket parser leaves. committee_names.CODES then gave the 17
# of those whose General Court code is on this disk pages of their own, and
# it was 95 the next day: House Appropriations, the Senate's Transportation
# and Interstate Cooperation, its Internal Affairs after 1992, and the rest
# whose code no page here gives. The bill-status pages fetched on 25
# September took it to 73, and the person's two decisions of that day, which
# placed the Senate's Internal Affairs after 1992 and its Development,
# Recreation and Environment of 1989-1990, to 71. A ceiling above 112 lets a
# new special committee or two through and stops the build on the next jump.
UNMATCHED_CEILING = 150

# The statutory and study committees' pages, build_study_committees.py's, in
# the sitemap form shell.sitemap_merge reads (18 October 2026); and the slot
# on /committees that step fills with their folded section.
STUDY_PAGES = ("/committee/ss*",)
STUDY_SLOT = "<!-- statstud --><!-- /statstud -->"


def unmatched_guard(unmatched, ceiling=UNMATCHED_CEILING):
    """The message to stop the build with, or "" when the count is in bounds.

    `unmatched` is {"H Exec Depts and Admin": rows}, as main counts it.
    """
    if len(unmatched) <= ceiling:
        return ""
    top = "; ".join(f"{nm!r} on {n:,} rows" for nm, n in unmatched.most_common(8))
    return (f"{len(unmatched)} committee names in proceedings.csv match no "
            f"committee page, over the ceiling of {ceiling} this file states "
            f"(UNMATCHED_CEILING). The hearings under them are on no committee "
            f"page. The most common: {top}. If they are a committee's shorthand "
            "or a new spelling, committee_names.py is where it is settled and "
            "build_proceedings.py writes it; if proceedings.csv predates that, "
            "rebuild it. If they are real committees with no page, raise the "
            "ceiling and say why beside it.")


def load(p, default):
    f = Path(p)
    if not f.exists():
        return default
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return default


# County code to the abbreviation a district is written with. Taken from the
# roster rather than repeated here, so it cannot drift from it.
CABBR = {}


def load_county_abbr(legislators):
    for r in (legislators.values() if isinstance(legislators, dict)
              else legislators):
        if isinstance(r, dict) and r.get("county_code") and r.get("county_abbr"):
            CABBR.setdefault(str(r["county_code"]).zfill(2), r["county_abbr"])


# H29 is "No Committee Assignment" -- the code the General Court files a
# bill under when it has no committee. It is not a committee and must not
# have a page; it had one, with two bills on it and no way in, because the
# index only lists a chamber it can name and H29 has none.
NOT_A_COMMITTEE = {"no committee assignment"}


def committee_name(code, lead, codes):
    """The name a committee's page goes by: the listing's (who_sits' lead),
    else data/committees.json's (codes), else ""."""
    return ((lead.get(code) or {}).get("name")
            or (codes.get(code) or {}).get("name") or "")


def presentable(name):
    """Whether a committee of this name gets a page. A code with no name does
    not: five of them -- H13, H14, H39, H40, H41 -- are in the database's
    CommitteeMembers and in no other source, with no name, no bills and no
    sitting day, and had pages titled "The House Committee on H13". Nor does
    H29 (NOT_A_COMMITTEE)."""
    return bool(name) and name.strip().lower() not in NOT_A_COMMITTEE


def who_sits(site, data):
    """What this step reads to say who sits on each committee today, and the
    helpers it reads it with, as one namespace: the listing with its details
    joined in (web), the seat table (seats), the committees' codes with the
    retired ones added (codes, retired), the roster (legs), the name-to-code
    map and its helpers (by_name, bare, code_of), the listing by code (lead)
    and on_it_today(seat, code).

    ONE PLACE, FOR TWO READERS (10 October 2026). main() builds the pages
    from it, and with_roster() counts the committees it gives a member, for
    the home page's Committees card -- which build_pages writes four steps
    before main() runs, so it cannot read main()'s committees.json, and on a
    build into an empty site (GitHub's nightly) there was none to read.
    Nothing here is a later step's: the files are the fetchers', and
    site/legislators.json is the site data's, which runs first."""
    # committees.json with committee_details.json joined in. Two files since
    # 26 September, because GitHub's weekly job swaps committees.json in whole
    # from the listing pages, which carry no clerk and no purpose: read alone,
    # its first Sunday would have taken both off every page. A missing details
    # file is a warning and a page without them, not a stopped build; one that
    # is there and will not read stops it, saying what to do.
    web = CD.read("committees.json", "committee_details.json")
    seats = load(data / "committee_members.json", {})
    codes = load(data / "committees.json", {})
    # THE COMMITTEES THE GENERAL COURT HAS RETIRED. Its committee table holds
    # the codes it uses now; the codes its own bill-status pages file older
    # bills under -- H33, 1995-2008's Commerce; S18, the Senate's Economic
    # Development and then Energy and Economic Development -- are in
    # committee_names.CODES with their witnesses, and each gets a page here
    # under the name it last carried. Nothing in data/committees.json is
    # replaced: H26 and H47 are in CODES for an older name of theirs, and
    # they keep the name they have today. The keys are pages rather than
    # codes: a code the General Court gave two committees is a page for each
    # (committee_names.GAPS), so S03 is Appropriations' and S03-1989 the
    # Senate's Development, Recreation and Environment of 1989-1990.
    retired = {c: nm for c, nm in CN.retired().items() if c not in codes}
    for c, nm in retired.items():
        codes[c] = {"code": c, "name": nm}
    legs = {str(m.get("id")): m for m in load(site / "legislators.json", [])}
    # THE TERM BEFORE'S MEMBERS UNTIL THE NEW TERM'S ARE ANNOUNCED (proceedings.ANNOUNCED, the
    # owner's of 2 December 2026). While the installed files are still that term's, today's rows
    # are its own; once they hold the new House, its freeze is (prior_roster), and each seat is
    # made from that roster's own rows below and from nothing else -- the database's table
    # holds the new term's turn, not the term the page names.
    # EACH CHAMBER ON ITS OWN DAY (23 December 2026: the House's were out in its Calendar 5, the
    # Senate's were not): `prior` is {"H": the term its pages still show, or "", "S": the same}.
    # The House waits too while the installed roster is last term's (house_committees.short_roster).
    prior = P.committees_pending()
    cal = HC.of_term()
    if cal and HC.short_roster(set(legs), cal):
        prior["H"], cal = P.term_of_year(int(cal["term"][:4]) - 2), None
    for ch in "HS":
        turned = PR.rows(prior[ch], site) if prior[ch] else None
        if turned:
            legs = {**{i: m for i, m in legs.items() if _ch(m) != ch},
                    **{i: m for i, m in turned.items() if _ch(m) == ch}}
            seats = {c: rows for c, rows in seats.items() if c[:1].upper() != ch}

    # (chamber, name) -> code. NOT name alone: both chambers have a
    # Judiciary, a Finance and a Ways and Means, so a name-only map silently
    # gave one chamber's committee the other's roster and sitting days -- the
    # same confusion as a bill number across two terms, in a different file.
    #
    # The code carries the chamber: H05 is a House committee, S30 a Senate
    # one, and that is the only place the chamber is stated for a House
    # committee, whose page does not say.
    #
    # A retired code is not in this map. It is reached only through
    # committee_names.CODES, for the names and terms that file there, so
    # 2017-2018's Election Law and Internal Affairs is still S50's while
    # 2007-2008's, the retired S33, is S33's.
    by_name = {}
    for code, rec in codes.items():
        nm = (rec.get("name") or "").strip()
        ch = code[:1].upper() if code else ""
        if nm and ch in ("H", "S") and code not in retired:
            by_name[(ch, CN._norm(nm))] = code

    def bare(name, chamber):
        """(chamber, name) with the chamber taken off the front of the name
        where the search index put it there: "Senate Judiciary"."""
        nm = (name or "").strip()
        ch = (chamber or "").strip().upper()[:1]
        for pre, c in (("house ", "H"), ("senate ", "S")):
            if nm.lower().startswith(pre):
                return c, nm[len(pre):]
        return ch, nm

    def code_of(name, chamber, term=""):
        """The committee a name means, in the chamber that named it and the
        term it was named in.

        The term matters because a name has not always meant one committee:
        committee_names.page_code asks CODES first, where the General Court's
        own filing says a name meant a different code in an earlier term, and
        today's list after. The web file and the roster name committees as
        they are now and pass no term.
        """
        # The search index writes "Senate Judiciary" and "House Finance";
        # proceedings.csv writes the bare name and carries the chamber in its
        # own column. Both forms end up here.
        ch, nm = bare(name, chamber)
        if not nm:
            return None
        return CN.page_code(nm, ch, term, by_name)
    # The web file carries the chamber and the leadership.
    lead = {}
    for chamber, rows in (web.items() if isinstance(web, dict) else []):
        for c in rows:
            code = code_of(c.get("name"), chamber)
            if code:
                lead[code] = {**c, "chamber": chamber}

    # ---- who is on each committee TODAY ------------------------------------
    # THE SEAT TABLE IS EVERY SEAT EVER HELD, NOT TODAY'S ROSTER. The
    # database's CommitteeMembers keeps a seat after its term: Senate Finance
    # listed 24 members, 9 of them still in the Senate, where the Senate's own
    # roster names 8 on it, and Senate Judiciary 11 sitting where it names 5.
    # Staff reading the site found wrong rosters. So a seat is current only
    # where the member's own roster entry -- data/legislators.json, from the
    # General Court's daily Members file -- lists this committee. The House's
    # Finance divisions are Finance.
    #
    # AN EMPTY LIST IS AN ANSWER, NOT A SILENCE, and reading it as a silence is
    # what put Joe Barton on Legislative Administration after he had left it.
    # A sitting member whose roster named no committee used to keep every seat
    # the table still held for them, on the reasoning that there was no better
    # source. There is: the empty list itself. build_data sets committees only
    # after matching the member in the General Court's daily Members file, so
    # [] means "matched, and the file names none" -- 32 of the 406 sitting
    # members are in that state and every one of them is a positive statement.
    # A MISSING key would be a silence and still falls back; a present and
    # empty one no longer does.
    #
    # It published 14 seats across 12 committees for 13 people. All 14 carry
    # ActiveMember = 0 in the database's own dump and none appears on the
    # committee's own web roster, so both other sources independently condemn
    # every one; the cell "the roster names this committee AND ActiveMember=0"
    # is empty across all 473 published seats, so the two signals never
    # disagree.
    assigned = {}
    for mid, lg in legs.items():
        names_ = lg.get("committees")
        if names_ is None:
            continue
        ch = (lg.get("chamber") or "")[:1].upper()
        assigned[mid] = {code_of(re.sub(r"\s+-\s+Division\s+[IVX]+$", "", nm), ch)
                         for nm in names_} - {None}
    senate_list_turned(prior, lead, legs, assigned, codes, retired)
    # AND A MEMBER THE SEAT TABLE HAS NO ROW FOR YET (25 November 2026, for
    # Organization Day). The table is the database's, taken on Sundays, and a
    # member the General Court numbers at the turn has no row in it for weeks
    # while the daily roster already names their committees: their own page
    # listed a committee whose page left them out. A committee the roster
    # names for a member with no row of that committee at all takes a seat
    # made from the roster's own row, which on_it_today then holds to the
    # same tests. None is made today: every assignment the roster names has
    # a row (0 of 374 members' on 25 November 2026). A row the table holds,
    # retired or not, is left to decide as before.
    # AND ONE THE TABLE RETIRED AT THE TURN, of a member the calendar puts on it again
    # (house_committees): the table's "not active" is of the term before, so its row is dropped
    # and the seat is made from the roster's own.
    again = {(i, code_of(nm, "H")) for i, on in HC.places(cal).items() for nm in on}
    # The Senate's the same, from its members' own rows, once its assignments are announced.
    if P.assignments_begun(build_date.today()) and not prior["S"]:
        again |= {(i, c) for i, on in assigned.items() if _ch(legs.get(i)) == "S" for c in on}
    if again:
        seats = {code: [s for s in rows or [] if s.get("seat_active") is not False
                        or (str(s.get("id")), code) not in again] for code, rows in seats.items()}
    held = {(str(s.get("id")), code) for code, rows in seats.items() for s in rows or []}
    for mid in sorted(assigned):
        lg = legs.get(mid) or {}
        for code in sorted(assigned[mid]):
            if (mid, code) in held:
                continue
            seats.setdefault(code, []).append({
                "id": mid, "name": lg.get("name") or "", "chamber": lg.get("chamber") or "",
                "party": lg.get("party") or "", "party_code": lg.get("party_code") or "",
                "district": lg.get("district") or "", "sitting": True, "from_roster": True})

    def on_it_today(seat, code):
        # "sitting" is Legislators.Active on the PERSON, not on the seat: it
        # says they are still in the building, not that they are still on this
        # committee. The roster, refreshed daily, is what says the second.
        if not seat.get("sitting") or code not in lead or str(seat.get("id")) not in legs:
            return False
        # AND THE SEAT'S OWN FLAG, where the data carries it. seat_active is
        # CommitteeMembers.ActiveMember, which the fetcher did not ask for
        # until 20 September, so it is absent from every record written before
        # then and this line does nothing until the next pull. It is here
        # because it is the source's own answer to exactly this question, and
        # because a seat the database has retired should not need a second
        # source to be dropped.
        if seat.get("seat_active") is False:
            return False
        mine = assigned.get(str(seat.get("id")))
        return True if mine is None else code in mine
    # The officers named for the new term before its members (named_officers): such a committee
    # has no members until the assignments are announced, here and in with_roster's count.
    named = {c: v for c, v in named_officers(prior["H"] or prior["S"], code_of).items()
             if prior.get(c[:1].upper())}
    # The calendar's chairs, until the web list's are the new term's (house_committees.web_turned).
    chairs = {str(v.get("name") or ""): str(v.get("chair") or "") for c, v in lead.items()
              if c[:1].upper() == "H"}
    officers = {} if not cal or HC.web_turned(cal, chairs) else calendar_officers(cal, legs, code_of)
    unled = senate_officers_turned(prior, lead, legs)
    return types.SimpleNamespace(web=web, seats=seats, codes=codes, retired=retired,
                                 legs=legs, by_name=by_name, bare=bare, code_of=code_of,
                                 lead=lead, on_it_today=on_it_today, prior=prior, named=named,
                                 officers=officers, senate_unled=unled)


def _ch(m):
    return str((m or {}).get("chamber") or "")[:1].upper()


def senate_list_turned(prior, lead, legs, assigned, codes, retired, today=None):
    """The Senate's committees of today, once the new term's assignments are announced, as its
    members' own rows name them (23 December 2026), until the weekly web list does: a committee
    they name and the list does not yet is one of today's (Housing and Childcare, six senators),
    and one the list still has and none of them is on is of the term before (Children and Family
    Law). Only where most of the Senate's rows name a committee: a file without them says nothing."""
    if prior.get("S") or not P.assignments_begun(today or build_date.today()):
        return
    here = [assigned.get(i) or set() for i, m in legs.items() if _ch(m) == "S"]
    if sum(bool(on) for on in here) * 2 <= max(len(here), 23):
        return
    on = {c for mine in here for c in mine}
    new = sorted(c for c in on if c not in lead and c in codes and c not in retired)
    old = sorted(c for c in lead if c[:1].upper() == "S" and c not in on)
    for c in new:
        lead[c] = {"name": codes[c].get("name") or "", "chamber": "S"}
    for c in old:
        del lead[c]
    if new or old:
        name = lambda c: codes.get(c, {}).get("name") or c                          # noqa: E731
        print(f"  committees: the Senate's members name {', '.join(map(name, new)) or 'none'} beyond the "
              f"web list, and nobody sits on {', '.join(map(name, old)) or 'none'} of it")


def senate_officers_turned(prior, lead, legs, today=None):
    """No officer of a Senate committee, once the new term's assignments are announced, until the
    weekly web list names the new term's: every chair it gives sits in the Senate today. It named
    2025-2026's until then, six of them senators who had left, and Members.txt names no chair.
    Whether it left them out, which the page's note says (senate_note)."""
    if prior.get("S") or not P.assignments_begun(today or build_date.today()):
        return False
    here = {plain_name(m.get("name") or "") for m in legs.values() if _ch(m) == "S"}
    mine = {c: v for c, v in lead.items() if c[:1].upper() == "S"}
    chairs = [str(v.get("chair") or "").strip() for v in mine.values() if str(v.get("chair") or "").strip()]
    if chairs and all(n in here for n in chairs):
        return False
    for c, v in mine.items():
        lead[c] = {**v, "chair": "", "vice_chair": "", "clerk": ""}
    if chairs:
        print(f"  committees: the Senate's chairs are left out: the web list still names "
              f"{sum(n not in here for n in chairs)} who no longer sit in the Senate")
    return True


def senate_note(today=None):
    """Over a Senate committee's members while their list is the General Court's member file's and
    nobody has named its chairs: where it is from, as a House committee's note says of its own."""
    return (f"Committee assignments for the {C.term_words(_day_term(today))} term, from the General "
            "Court's list of members, which does not name the chairs.")


def calendar_officers(cal, legs, code_of):
    """{code: {"offices": [(role, name as this page prints a member), ...], "note", "source"}} for
    the House's committees, from the calendar that announced them (house_committees), with the
    divisions' chairs the Speaker named (NAMED). A member it marks as not yet sworn is said."""
    out = {}
    extra = named_officers(cal["term"], code_of)
    for c in cal["committees"]:
        code = code_of(c["name"], "H")
        if not code:
            print(f"  WARNING: {HC.FILE}: {c['name']!r} names no committee this site has; left out")
            continue
        name_of = lambda i: plain_name((legs.get(str(i)) or {}).get("name") or "")
        offices = [(m["role"], name_of(m["id"])) for role in ("Chair", "Vice Chair")
                   for m in c["members"] if m.get("role") == role]
        offices += [(o["role"], name_of(o["member_id"])) for o in (extra.get(code) or {}).get("officers") or []
                    if o["role"] not in ("Chair", "Vice Chair")]
        wait = [(legs.get(str(m["id"])) or {}).get("display_plain") or m["name"]
                for m in c["members"] if m.get("note") == "pending swearing in"]
        out[code] = {"offices": [(r, n) for r, n in offices if n],
                     "note": f"Committee assignments for the {C.term_words(cal['term'])} term, as the House "
                             "announced them." + (f" {' and '.join(wait)} {'was' if len(wait) == 1 else 'were'} "
                                                  "then waiting to be sworn in." if wait else ""),
                     "source": {"title": cal["source"]["title"], "url": calendar_url(cal["source"])}}
    return out


def calendar_url(source, path=Path("calendars.json")):
    """The address of the calendar a source names ("calendar": "HC 5 2027"), from the list the night
    keeps of them; "" until it is there, and the source is then its title alone."""
    try:
        return str(json.loads(path.read_text(encoding="utf-8")).get(source.get("calendar") or "") or "")
    except (OSError, ValueError):
        return ""


def _day_term(today=None):
    import datetime as _dt
    day = today or build_date.today()
    return P.term_on(day.isoformat() if isinstance(day, _dt.date) else str(day))


def roster_note(prior, today=None, chamber=""):
    """The note over a committee's members while the new term's are not announced (the owner's
    wording, approved 2 December 2026), or "" where nothing is pending. A Senate committee's says
    that its officers are the term before's too (the owner, 9 December 2026: the Senate's chairs
    are "still to be named"); a House committee whose officers the Speaker has named has
    named_note's instead, and no members."""
    if not prior:
        return ""
    term = _day_term(today)
    if chamber == "S":
        return (f"The Senate's committee chairs and assignments for the {C.term_words(term)} term have "
                f"not been announced yet. Until they are, this page lists the committee's members and "
                f"officers in {C.term_words(prior)}. "
                "Bills are referred to committees in late December or early January.")
    return (f"Committee assignments for the {C.term_words(term)} term have not been made yet. "
            f"Until they are, this page lists the committee's members in {C.term_words(prior)}. "
            "Bills are referred to committees in late December or early January.")


# THE OFFICERS NAMED BEFORE THE ASSIGNMENTS (the owner, 9 December 2026). The Speaker named the
# House's committee chairs and vice chairs for 2027-2028 on 7 December, a fortnight before the
# members; the pages still said "chaired by" the chairs of 2025-2026. Asked how a page should show
# them: "Chairs only, new members will be assigned in a couple weeks". So a committee named in
# this file shows the named officers and no members while its term's assignments are pending.
NAMED = Path("corrections/committee_officers.json")


def named_officers(prior, code_of, today=None, path=NAMED):
    """{code: {"officers": [{role, member_id, name}], "by", "on", "title", "url"}} for the
    committees corrections/committee_officers.json names for the day's term, while that term's
    assignments are pending (`prior`, the term the site still shows); {} otherwise, and where the
    file is not there. A committee or an officer that does not read is said, in a WARNING line,
    and left out rather than half shown."""
    if not prior:
        return {}
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as e:
        print(f"  WARNING: {path} does not read ({e}): no committee shows named officers")
        return {}
    out = {}
    for chamber, block in ((doc.get(_day_term(today)) or {}).items()):
        src = block.get("source") or {}
        for name, c in (block.get("committees") or {}).items():
            code = code_of(name, chamber)
            offs = [o for o in (c or {}).get("officers") or []
                    if isinstance(o, dict) and o.get("role") and o.get("name")
                    and str(o.get("member_id") or "").isdigit()]
            if not code or not offs or len(offs) != len((c or {}).get("officers") or []):
                print(f"  WARNING: {path}: {chamber} {name!r} " + (
                    "names no committee this site has" if not code
                    else "has an officer without a role, a name or a member number") + "; left out")
                continue
            out[code] = {"officers": [{"role": o["role"], "member_id": str(o["member_id"]),
                                       "name": o["name"]} for o in offs],
                         "by": block.get("named_by") or "", "on": block.get("named_on") or "",
                         "title": src.get("title") or "", "url": src.get("url") or ""}
    return out


def named_note(named, today=None):
    """The note over a committee whose officers were named before its members: who named them,
    for which term, on which day; and that the members are still to be assigned."""
    roles = "chair and vice chair" + (", and those of its divisions,"
                                      if any(o["role"].startswith("Division") for o in named["officers"])
                                      else "")
    return (f"{named['by']} named this committee's {roles} for the {C.term_words(_day_term(today))} "
            f"term on {C.date_words(named['on'], 'full')}. Its members have not been assigned yet.")


def with_roster(site="site", data="data"):
    """How many committees this step gives a member today: the entries of its
    committees.json whose n_members is more than 0, counted as main() fills
    them -- every seat on a committee that gets a page, kept where
    on_it_today keeps it -- without the bills, the meetings or the pages,
    which only main() needs. build_pages asks it for the home page's
    Committees card (build_pages.committees_with_roster), and preflight's
    _home_counts_rosters_cold holds the two to the same number on a build
    into an empty site."""
    R = who_sits(Path(site), Path(data))
    return sum(1 for code, held in R.seats.items()
               if presentable(committee_name(code, R.lead, R.codes)) and code not in R.named
               and any(R.on_it_today(m, code) for m in held or []))


def page_codes(site="site", data="data"):
    """{(chamber, lower-cased name): code} for the committees this step gives a
    page and the General Court lists today (who_sits' listing and seat
    table), with the chamber as main() takes it -- for build_pages' Coming Up
    cards, which link a meeting's committee to its page and are written four
    steps before main(). A committee of the past is not in Coming Up, so the
    listing is the whole of what it needs (10 October 2026: a build into an
    empty site linked none of them, where the kit's copy of last night's
    committees.json did not reach)."""
    R = who_sits(Path(site), Path(data))
    out = {}
    for code in sorted(set(R.lead) | set(R.seats)):
        name = committee_name(code, R.lead, R.codes)
        if not presentable(name):
            continue
        chamber = ((R.lead.get(code) or {}).get("chamber")
                   or (R.seats.get(code) or [{}])[0].get("chamber")
                   or (code[:1].upper() if code[:1].upper() in "HS" else ""))
        out.setdefault((str(chamber).strip().upper(), name.strip().lower()), code)
    return out



# How much of a committee's record the plain page lists: its newest term's
# bills, and its latest meetings.
STATIC_MEETINGS = 30


def static_record(code, name, chamber_word, rec, sessions):
    """A committee's page as plain HTML: who sits on it, what it is for, the
    bills referred to it in its latest term and its latest meetings."""
    E = S.E
    out = ['<div class="static-rec" id="static-rec">', f"<h1>{E(name)}</h1>",
           f"<p>The {E(C.cmte_title(name, chamber_word))}"
           # A chair of the term before, under the note that says so, is told with
           # the term: "chaired by Ruth Ward" named a senator who has left.
           + (f", chaired by {E(rec['chair'])}"
              + (f" in {E(C.term_words(rec['roster_of']))}" if rec.get("roster_of") else "")
              if rec.get("chair") else "") + ".</p>"]
    if rec.get("purpose"):
        out.append(f"<p>{E(rec['purpose']['text'])}</p>")
    mem = rec.get("members") or []
    if mem:
        out.append("<h2>Members</h2><ul>" + "".join(
            "<li>" + (f'<a href="legislator/{E(x["slug"])}">{E(x.get("label") or x.get("name") or "")}</a>'
                      if x.get("slug") else E(x.get("label") or x.get("name") or ""))
            + (f" ({E(x['role'])})" if x.get("role") and x.get("role") != "Member" else "")
            + "</li>" for x in mem) + "</ul>")
    terms = sorted((t for t in (rec.get("bills") or {}) if t), reverse=True)
    if terms:
        t0, rows = terms[0], rec["bills"][terms[0]]
        # As app.js's renderCommitteeBills says it: a bill only filed is not referred yet.
        ahead = sum(1 for b in rows if b.get("status") == "Filed")
        said = ("Referred" if not ahead else "to Be Referred" if ahead == len(rows)
                else "Referred or to Be Referred")
        out.append(f"<h2>Bills {said}, {E(C.term_words(t0))}</h2><ul>" + "".join(
            f'<li><a href="bill/{E(str(b.get("year")))}/{E(str(b.get("id", "")).lower())}">'
            f'{E(b.get("n") or b.get("id") or "")}</a>'
            + (f": {E(b['title'])}" if b.get("title") else "")
            + (f" ({E(b['status'])})" if b.get("status") else "") + "</li>"
            for b in rows if b.get("year") and b.get("id")) + "</ul>")
        older = sum(len(rec["bills"][t]) for t in terms[1:])
        if older:
            out.append(f"<p>And {older:,} bills in {len(terms) - 1} earlier "
                       f"term{'s' if len(terms) > 2 else ''}.</p>")
    ss = sorted((x for x in sessions or [] if x.get("date")), key=lambda x: x["date"], reverse=True)
    if ss:
        out.append("<h2>Recent Meetings</h2><ul>" + "".join(
            f"<li>{E(x.get('narrative') or x['date'])}</li>" for x in ss[:STATIC_MEETINGS]) + "</ul>")
    links = [f'<a href="/committee/{E(code)}.json">This page&rsquo;s data as JSON</a>']
    if rec.get("url"):
        links.append(f'<a href="{E(rec["url"])}" rel="noopener">This committee on the General Court&rsquo;s site</a>')
    out.append("<h2>Sources</h2><ul>" + "".join(f"<li>{x}</li>" for x in links) + "</ul></div>")
    return "".join(out)


# THE VIDEOS TAB'S LIST (the owner, 26 October 2026: "Committee pages should
# have a videos tab that essentially compiles the youtube playlist of that
# committee's meetings in a structured table with the date, list of bills,
# and other pertinent information"). A page's `recordings`, newest first, are
# every recording one of its own bill rows names (the video_id on an item),
# and every recording in the video index that NO row of proceedings.csv
# carries, that has streamed, and whose own title names this committee in the
# channel's chamber, read through code_of with the term of its day. The
# House's "Finance Division I/II/III" is House Finance's, and any recording
# whose own title names a division is marked with it. Nothing is weighed or guessed: a title in the older form
# ("Education 1/26/21") names no committee the index could parse, so it stays
# off unless a bill row places it. The Senate's docket lists hearings only,
# so its committees' executive sessions are on their channel and on no row:
# Senate Finance's of April and May 2026 are listed this way, with no bill.
# Each entry is {"id", "date", "term"} and "began" ("13:13"), "seconds" and
# "label" ("Division II") where the recording says them. The bills, their
# kinds and their moments are the page's own items, which it holds already,
# so an entry carries none: about ninety bytes a recording, in the file the
# page loads already, and no file of its own.
# The division's numeral as the channel's titles write it: I, II or III, and
# twice otherwise -- "Finance - Division 1" and "Finance Division l", a
# lower-case L -- which fell to code_of under the whole name, found no page,
# and left House Finance's list (the review of 29 October 2026). A run of
# I's or l's is counted, as "ll" for II would be; a figure is its numeral.
DIVISION = re.compile(r"^Finance\s*-?\s*Division\s+([Il]{1,3}|[1-3])(?:\s*,.*)?$")


def division_label(numeral):
    """"Division II" for "II", "ll" or "2"."""
    return "Division " + ("I" * int(numeral) if numeral.isdigit() else "I" * len(numeral))


def committee_recordings(days, carried, facts, code_of, pages):
    """({code: [entry, ...] newest first}, Counter of how each was found:
    by_bills, by_titles, no_page). `days` is {code: {(term, date): [items]}},
    `carried` every video_id on any row of proceedings.csv, `facts`
    proceedings.video_facts(), `code_of` who_sits' and `pages` the codes that
    get a page."""
    out = collections.defaultdict(dict)
    # A recording any page's items name is that page's, and no title adds it
    # to another.
    carried = set(carried) | {it.get("video_id") for by_day in days.values()
                              for items in by_day.values() for it in items} - {"", None}

    def entry(vid, date, term):
        v = facts.get(vid) or {}
        # The division its own title names, whether a bill row or the title
        # placed it: House Finance's division days stream one recording a
        # division, the tied ones among them ("Finance - Division I", 4 May
        # 2026, seven bills).
        m = DIVISION.match(v.get("parsed_committee") or "") if v.get("chamber") == "H" else None
        label = division_label(m.group(1)) if m else ""
        return {"id": vid, "date": date, "term": term,
                **({"began": v["began"]} if v.get("began") else {}),
                **({"seconds": v["seconds"]} if v.get("seconds") else {}),
                **({"label": label} if label else {})}
    for code, by_day in days.items():
        if code not in pages:
            continue
        for (term, date), items in sorted(by_day.items(), key=lambda kv: kv[0][1] or ""):
            for it in items:
                vid = it.get("video_id") or ""
                if vid and vid not in out[code]:
                    out[code][vid] = entry(vid, date, term)
    found = collections.Counter(by_bills=sum(len(v) for v in out.values()))
    for vid, v in sorted(facts.items()):
        name = v.get("parsed_committee") or ""
        if vid in carried or not v.get("streamed") or not v.get("date") or not name \
                or name == "Session":
            continue
        m = DIVISION.match(name) if v.get("chamber") == "H" else None
        term = P.term_on(v["date"])
        code = code_of("Finance" if m else name, v.get("chamber"), term)
        if code not in pages:
            found["no_page"] += 1
            continue
        out[code][vid] = entry(vid, v["date"], term)
        found["by_titles"] += 1
    return ({code: sorted(recs.values(), key=lambda r: (r["date"], r.get("began") or "", r["id"]),
                          reverse=True)
             for code, recs in out.items() if recs}, found)

def archived_and_shared_said(out, index, span_of, archived):
    """Each archived committee's record and page told so after the fact (the years
    of its runs, and no feed named), and each page of a number the General Court
    gave two committees given the other's code and years (shared_pages).
    A step of main, lifted out of it as it stood (20 November 2026)."""
    # The committee's own page says so as well. A reader who arrives at
    # /committee/H05 from a search never sees this listing, and the page drew
    # Education with 22 members as if it sat today. Written into the JSON the
    # page draws, after the fact, because which committees are archived is
    # only known once every committee's record has been read.
    for c in archived:
        f = out / f"{c['code']}.json"
        rec = json.loads(f.read_text(encoding="utf-8"))
        # By run, not first to last: H47, the House's special committee on
        # public employee pensions, sat in 2011-2012 and again in 2015-2016,
        # and "2011 to 2016" said it sat through the two years between.
        rec["archived"] = {"years": runs(c["span"])}
        f.write_text(json.dumps(rec), encoding="utf-8")
        # And its page stops naming a feed: shell.committee_followable, which
        # build_feeds asks too, says an archived committee has none.
        h = out / f"{c['code']}.html"
        if h.exists():
            h.write_text(h.read_text(encoding="utf-8").replace(
                "\n" + feed_link(c["code"], c["name"]), ""), encoding="utf-8")
    # A NUMBER THE GENERAL COURT GAVE TWO COMMITTEES. Its own records file the
    # Senate's Development, Recreation and Environment of 1989-1990 under S03,
    # the code they later gave the Senate's Appropriations, and the person
    # decided on 25 September 2026 that the two are different committees,
    # listed separately (committee_names.GAPS). So each has its own page, and
    # each page says plainly that it shares the number and names the other,
    # with the other's years: a reader who knows the code, or who came from a
    # bill-status page printing APPROPRIATIONS over a 1989 bill, is told they
    # are two committees rather than left to guess. Written after the fact,
    # like `archived`, because the years are the other page's record.
    for page, (gc, others) in shared_pages(CN.shared(), span_of, index).items():
        f = out / f"{page}.json"
        rec = json.loads(f.read_text(encoding="utf-8"))
        rec["same_code"] = {"code": gc, "others": others}
        f.write_text(json.dumps(rec), encoding="utf-8")


def committees_listing(a, site, live, past, archived, _card):
    """committees.html: the sitting committees in two columns, House and Senate,
    each headed by its chamber's slot; the study committees' slot; those with
    nothing on record; and the former committees, most recent first.
    A step of main, lifted out of it as it stood (20 November 2026)."""
    body = []
    # THE TWO CHAMBERS SIDE BY SIDE. 25 House committees and 14 Senate ones
    # in one column put the Senate below a screen and a half of scrolling,
    # for a reader who very likely came looking for one of the 14. They are
    # two independent lists and nothing is served by stacking them.
    #
    # The columns are a grid on the container rather than a width on each
    # section, so they collapse to one on a narrow screen without either
    # column knowing about the other.
    cols = []
    for ch, word in (("H", "House"), ("S", "Senate")):
        rows_ = [c for c in live if c["chamber"] == ch]
        # THE CHAMBER ITSELF FIRST (the person, 9 and 10 October 2026): its
        # session days as a card like its committees', at the top of its
        # column. build_full_sessions.py fills the slot after the session
        # pages, whose term files it reads, are written -- so the column is
        # drawn for both chambers, with or without a committee sitting
        # today, because this step cannot know on an empty site whether the
        # chamber's card will fill it.
        # Each column is named in its address (#house, #senate), the header
        # row's House and Senate (chrome.ROWS).
        cols.append(f"<section id=\"{word.lower()}\"><h2>{word}</h2><div class=\"ccards\">"
                    + f"<!-- chamber:{ch} --><!-- /chamber:{ch} -->"
                    + "".join(_card(c) for c in
                              sorted(rows_, key=lambda x: x["name"]))
                    + "</div></section>")
    if cols:
        body.append('<div class="ctwo">' + "".join(cols) + "</div>")
    # THE STATUTORY AND STUDY COMMITTEES (18 October 2026), folded under the
    # chambers' own: build_study_committees.py, a later step, fills this slot
    # between its two marks, as build_full_sessions fills the chambers' cards.
    body.append(STUDY_SLOT)
    if past:
        # NOT "no longer meeting". House Rules is here with the Speaker as
        # its chair and nine members; so is a special committee with a chair
        # named on the General Court's own page today. What the site knows is
        # that no bill was referred and no sitting day is on record -- which
        # is a statement about this record, and true. Whether the committee
        # meets is not something these files can say.
        # No committee is named as an example here: which ones land in this
        # list changes as bills are referred.
        # .fill: the note takes the width the cards under it take (F9).
        body.append('<h2>No bills or meetings on record</h2>'
                    '<p class="src fill">These committees have a roster, and in '
                    "some cases a chair, but no bill has been referred to them "
                    "and no meeting of theirs is on record here."
                    '</p><div class="ccards">'
                    + "".join(_card(c) for c in
                              sorted(past, key=lambda x: x["name"]))
                    + "</div>")
    if archived:
        # At the bottom, in the same two columns, most recent first. The
        # chamber labels are h2 like the columns above: the stylesheet styles
        # `.clist h2` and nothing else, and an h3 drew at 18.7px over 14px
        # labels. By the outline they belong under this section's heading; an
        # h3 rule in app.css is the visuals session's to add, then these follow.
        cols = []
        for ch, word in (("H", "House"), ("S", "Senate")):
            rows_ = sorted((c for c in archived if c["chamber"] == ch),
                           key=lambda x: (x["span"][-1], x["name"]), reverse=True)
            if rows_:
                cols.append(f"<section><h2>{word}</h2><div class=\"ccards\">"
                            + "".join(_card(c, dated=True) for c in rows_)
                            + "</div></section>")
        # "Former committees", as the search groups them and as each one's own
        # page says (the person, 16 October 2026). The paragraph this
        # replaced explained what the records cannot say -- renamed, divided,
        # merged or ended -- and readers found that confusing.
        body.append('<h2 id="archived">Former committees</h2>'
                    '<p class="src fill">Committees that no longer meet, with the '
                    "years of their record.</p>"
                    '<div class="ctwo">' + "".join(cols) + "</div>")

    page_html = S.page(
        S.template(site), path="/committees.html", base=a.base,
        title="Committees | Granite Record",
        og_title="New Hampshire General Court committees",
        og_image="og-committee.png", og_alt="Granite Record: committees and hearings",
        description=("Every committee of the New Hampshire General Court: who "
                     "sits on it, the bills referred to it, and what it did on "
                     "each day it met."),
        globals={"GR_STATIC": True}, og_type="website",
        jsonld=LD.listing("New Hampshire General Court committees",
                          "Every committee of the New Hampshire General Court.",
                          a.base, S.canon("/committees.html")),
        noscript="", skip_label="Skip to the committees",
                  # No Cite on a hub (D23, 8 October 2026).
                  nav_current="committees.html", sr_title="", cite=False)
    # A plain listing rather than an app view: there is nothing to filter and
    # 56 links do not need JavaScript to draw.
    page_html = page_html.replace(
        '<div id="results"></div>',
        f'<div id="results"><div class="clist"><h1>Committees</h1>'
        # What the page holds, in a reader's words (the person, 16 October
        # 2026). The line this replaced set committees against bill search
        # ("These answer what a committee did on a day") and read as a riddle.
        '<p class="src">Every committee of the House and the Senate: who sits '
        'on it, what it does, and the bills and meetings on its record.</p>'
        + "".join(body) + "</div></div>", 1)
    (site / "committees.html").write_text(S.clean_links(page_html), encoding="utf-8")
    print("committees.html written")


def committee_sitemap_said(a, site, out, index, urls, written, skipped):
    """Refuses a run that wrote no committee page; merges the committee pages into
    sitemap.xml (shell.sitemap_merge, the study committees' left to their step);
    and says what was written.
    A step of main, lifted out of it as it stood (20 November 2026)."""
    assert written, ("no committee page was written. That means no committee "
                     "name in proceedings.csv matched data/committees.json, "
                     "which is a parse problem rather than an empty session.")
    # sitemap.xml is written by build_bill_pages.py, which runs first, and
    # this adds to it rather than replacing it. THROUGH shell.sitemap_merge,
    # AS THE OTHER BUILDERS ADD THEIRS (the sitemap audit, 16 October 2026):
    # the test here was whether an address appeared anywhere in the file's
    # text, which takes /committee/S03 as listed wherever /committee/S03-1989
    # is, and nothing ever took out a committee this run no longer writes.
    # Every committee's page is written on every run, so this run owns
    # /committee whole; committees.html is a standing page and is not under it.
    # EXCEPT THE STATUTORY AND STUDY COMMITTEES' PAGES (18 October 2026),
    # /committee/ss<CommitteeID>, which build_study_committees.py writes after
    # this step and owns: run alone, this would otherwise take them out.
    added, dropped = S.sitemap_merge(site, a.base, urls, spare=STUDY_PAGES, owns="/committee")
    if added or dropped:
        print(f"sitemap.xml: {added} added, {dropped} no longer written taken out")

    print(f"{written} committees -> {out}/")
    if skipped:
        print(f"  {len(skipped)} code(s) skipped as not a nameable committee: "
              + ", ".join(skipped))
    print(f"  {sum(i['n_members'] for i in index):,} seats, "
          f"{sum(i['n_bills'] for i in index):,} bill referrals, "
          f"{sum(i['n_sessions'] for i in index):,} sitting days")
    lead_n = sum(1 for i in index if i["chair"])
    print(f"  {lead_n} of {written} have a chair on file")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="site")
    ap.add_argument("--data", default="data")
    ap.add_argument("--base", default="https://graniterecord.org")
    a = ap.parse_args()
    site, data = Path(a.site), Path(a.data)

    # Every bill's row, from the term files the pages read; it stops, saying
    # why, where there is no site or the files do not hold together -- the
    # bills a committee heard come from it.
    idx = SR.bill_index_or_stop(site, "build_committees.py")
    # Who sits on each committee today, and what each is called: who_sits,
    # which with_roster reads too, for the home page's count.
    R = who_sits(site, data)
    seats, codes, retired, legs = R.seats, R.codes, R.retired, R.legs
    bare, code_of, lead, on_it_today = R.bare, R.code_of, R.lead, R.on_it_today
    for ch, words in (("H", "House"), ("S", "Senate")):
        if R.prior[ch]:
            print(f"  committees: the {words}'s members of {R.prior[ch]}, under a note, until the new "
                  "term's are announced (proceedings.ANNOUNCED)")
    if R.officers:
        print(f"  committees: {len(R.officers)} of the House's as its calendar announced them ({HC.FILE})")
    if R.named:
        print(f"  committees: {len(R.named)} show the officers named for the new term and no members "
              f"({NAMED})")
    # Each named officer's page: the roster's row, or former.json's for a member returning after
    # a time away (Reps. Goley and Egan, 2027-2028), whose number is the one they served under.
    rows_by_id = PR._site_rows(site) if R.named else {}
    # Both files, CONCATENATED per bill rather than one shadowing the other.
    # setdefault kept only the first: a bill reported by a House committee and
    # then by a Senate one -- which is most bills that pass a chamber -- lost
    # the Senate's report entirely, so a Senate committee narrating its own
    # executive session had nothing of its own to quote and quoted the House's.
    reports = {}
    # The House Calendar's printings, less the reports report_check.py found
    # printed under another bill: a record it drops is not this bill's, and a
    # committee day would otherwise narrate another bill's recommendation.
    house = load("committee_reports.json", {})
    RC.apply(house, load("report_corrections.json", {}))
    for src in (house, load("senate_reports.json", {})):
        for t, byb in src.items():
            for b, v in byb.items():
                reports.setdefault(t, {}).setdefault(b, []).extend(
                    v if isinstance(v, list) else [v])
    load_county_abbr(legs)

    # ---- what each committee heard, day by day --------------------------
    days = collections.defaultdict(lambda: collections.defaultdict(list))
    bill_meta = {(b.get("term"), b.get("id")): b for b in idx}

    # Every bill's stations, read from the pages themselves. This used to open
    # site/bills/<year>/<ID>.json one bill at a time, and since the records
    # moved inside the pages that file exists only for the few too large to
    # inline -- so for two days a missing file read as "no station", and these
    # pages printed no time for 9,672 proceedings their bill pages timed.
    # FROM THE RECORDS THE BILL PAGES HANDED ON (21 November 2026), the same
    # records as the pages carry, without reading 33,717 pages back; refused,
    # and the step stopped, where they are not these pages' (site_read.Stale).
    _stations = SR.handed_by_bill(site, fields=("stations",))

    def station_of(year, bill, date, kind):
        """The bill page's own station for this proceeding, or None.

        One source for a proceeding's start, because two sources disagreed by
        four hours and neither page said which was which.
        """
        rec = _stations.get((str(year or ""), (bill or "").upper())) or {}
        want = (kind or "").strip().lower()
        for st in (rec.get("stations") or []):
            if st.get("when") != date:
                continue
            if want and want not in (st.get("what") or "").strip().lower():
                continue
            return st
        return None
    unmatched = collections.Counter()
    # The names each committee's record carries, as it carried them: the
    # day's own name for its narrative, and every name for the page's head.
    day_said = collections.defaultdict(lambda: collections.defaultdict(
        collections.Counter))
    names_at = collections.defaultdict(lambda: collections.defaultdict(set))
    # The rows a committee sat for, and the docket's bare notices left off
    # (proceedings.notice_only), by each bill's own history. SILENCE IS NOT
    # SUCCESS: with no histories here every notice would be filed as a
    # sitting and nothing would say so.
    rows, histories = P.load(), load("narratives.json", {})
    # Every recording a row of the table names, the floor's included: the
    # Videos tab adds by its title only a recording no row carries (THE
    # VIDEOS TAB'S LIST).
    carried = {(r.get("video_id") or "").strip() for r in rows} - {""}
    if rows and not histories:
        raise SystemExit("narratives.json is not there, or holds nothing. A docket "
                         "notice for a bill withdrawn or never introduced is told "
                         "apart from a sitting by the bill's history, and without it "
                         "every notice would be filed as a day the committee sat. "
                         "Run python3 src/parse/narrative.py --all first.")
    rows, left_off = P.sittings(rows, histories)
    # WHAT EACH COMMITTEE DID TO EACH BILL, read off its docket while the
    # histories are here (committee_acts.acts): its reports, each with the day
    # the docket dates the vote, its interim study reports and its retentions.
    # A meeting's `outcomes` and a Bills tab row's `reported` are made of them.
    acts_of = {(t, b): CA.acts(rec.get("events")) for t, byb in histories.items()
               for b, rec in byb.items()}
    del histories
    notices = [f"{r.get('bill')} {r.get('kind')} {r.get('date')}"
               for r in left_off if its_own_sitting(r)]
    # Every row filed, with its bill's row of the index (untaken_guard).
    filed = []
    for r in rows:
        if not its_own_sitting(r):
            continue
        meta = bill_meta.get((r.get("term"), r.get("bill"))) or {}
        filed.append((r, meta))
        cname = (r.get("committee") or "").strip()
        code = code_of(cname, r.get("body"), r.get("term"))
        if not code:
            unmatched[f"{r.get('body') or '?'} {cname}"] += 1
            continue
        day_said[code][(r.get("term"), r.get("date"))][cname] += 1
        if r.get("term"):
            names_at[code][cname].add(r["term"])
        st = station_of(meta.get("year", ""), r.get("bill"), r.get("date"),
                        r.get("kind"))
        days[code][(r.get("term"), r.get("date"))].append({
            "bill": r.get("bill"), "n": meta.get("n") or spaced(r.get("bill")),
            "title": meta.get("title", ""), "year": meta.get("year", ""),
            "term": r.get("term"), "kind": r.get("kind"),
            "video_id": (st or {}).get("video_id") or r.get("video_id") or "",
            # From the bill's own station, so the two pages agree by
            # construction. None where the bill has no station for that day:
            # no time is true, and the schedule guess was out by hours.
            "start": (st or {}).get("start"),
            "end": (st or {}).get("end"),
            # What the bill page says about how the start was arrived at, so
            # this page can say the same thing rather than imply certainty.
            "state": (st or {}).get("state") or "",
            # And where that start is an inference -- a weak marker's
            # (build_site_v2.weak_marker) -- that too, so the line here says
            # "approximate" where the bill page does. Absent otherwise.
            **({"inferred": True} if st and st.get("start") is not None
               and st.get("start_stated") is False
               and st.get("state") in ("stated", "floor_stated") else {}),
            "time": r.get("time") or "", "venue": r.get("venue") or "",
        })
    # Before a page is written: past the ceiling these are not the few
    # notices, and a row filed for a bill that was never introduced is one
    # the rule did not see.
    stop = notice_guard(notices) or untaken_guard(filed)
    if stop:
        raise SystemExit(stop)

    # ---- what happened to each bill at each meeting ---------------------
    # Each bill's meetings, across committees, (date, code, kinds): whose a
    # retention or an interim study report is (committee_acts.owners), and
    # which of a committee's meetings the docket dates its vote to.
    met_on = collections.defaultdict(list)
    for code_, by_day in days.items():
        for (term_, date_), items_ in by_day.items():
            kinds_ = collections.defaultdict(list)
            for it in items_:
                if it["kind"] not in kinds_[it["bill"]]:
                    kinds_[it["bill"]].append(it["kind"])
            for bill_, ks in kinds_.items():
                met_on[(term_, bill_)].append((date_, code_, meeting_kinds(ks)))
    for v in met_on.values():
        v.sort()
    owners_of = {}

    def owners(term, bill):
        """Whose each of the bill's acts is, worked out once a bill."""
        k = (term, bill)
        if k not in owners_of:
            owners_of[k] = CA.owners(acts_of.get(k, []), met_on.get(k, []),
                                     lambda nm, body: code_of(nm, body, term))
        return owners_of[k]

    def mine_of(code, term, bill):
        return {d: ks for d, c, ks in met_on.get((term, bill), []) if c == code}

    def reported_row(code, term, bill):
        """{"reported": [...]}: this committee's acts on the bill, for its
        Bills tab (committee_acts.reported), each with the meeting the
        docket dates it to; {} where it recorded none."""
        got = CA.reported(code, acts_of.get((term, bill), []), owners(term, bill),
                          mine_of(code, term, bill))
        return {"reported": got} if got else {}

    def meeting_outcomes(code, term, date, items):
        """What happened to each bill at one meeting (committee_acts.outcome),
        in the order the meeting took them up: the kinds of sitting it had,
        the online sign-ins where the bill's own page has them for this
        hearing (its station's, matched on the date, so that the two pages
        agree), and what the committee voted there or, where it voted
        nothing, the day the docket dates its vote."""
        order, kinds = [], collections.defaultdict(list)
        for it in items:
            if it["bill"] not in kinds:
                order.append(it["bill"])
            if it["kind"] not in kinds[it["bill"]]:
                kinds[it["bill"]].append(it["kind"])
        out = []
        for b in order:
            ks = meeting_kinds(kinds[b])
            year = next((it["year"] for it in items if it["bill"] == b), "")
            signed = next(((station_of(year, b, date, k) or {}).get("testimony")
                           for k in ks if k in CA.HEARD
                           and (station_of(year, b, date, k) or {}).get("testimony")),
                          None)
            out.append({"bill": b, **CA.outcome(code, date, ks, acts_of.get((term, b), []),
                                                owners(term, b), mine_of(code, term, b),
                                                signed, is_ahead(date))})
            told[out[-1]["outcome"]] += 1
        return out
    told = collections.Counter()

    # ---- bills referred, per term ---------------------------------------
    referred = collections.defaultdict(lambda: collections.defaultdict(list))
    for b in idx:
        for nm in (b.get("committees") or ([b.get("committee")]
                                           if b.get("committee") else [])):
            # The chamber is in the name here -- "Senate Judiciary" -- so
            # code_of takes it from the prefix.
            code = code_of(nm, "", b.get("term"))
            if code:
                if b.get("term"):
                    names_at[code][bare(nm, "")[1]].add(b["term"])
                referred[code][b.get("term")].append({
                    "id": b.get("id"), "n": b.get("n"), "year": b.get("year"),
                    "title": b.get("title", ""), "status": b.get("status", ""),
                    "kind": b.get("kind", ""), "term": b.get("term"),
                    # The word the bill's card shows (build_site_v2.chip_word),
                    # for a card drawn from this row rather than the index's.
                    "chip": b.get("chip", ""),
                    # What this committee reported on it, dated by the meeting
                    # it was voted at (committee_acts.reported): the Bills
                    # tab's card says it (the person, 9 October 2026, item 1).
                    **reported_row(code, b.get("term"), b.get("id")),
                })

    out = site / "committee"
    out.mkdir(parents=True, exist_ok=True)
    t = S.template(site)
    index, written, urls, skipped = [], 0, [], []
    span_of = {}

    codes_ = sorted(set(list(seats) + list(referred) + list(days)))
    # THE VIDEOS TAB'S LIST. SILENCE IS NOT SUCCESS: the index is in git
    # (collected/videos/), so a table naming recordings beside an index that
    # reads as nothing is a broken checkout, and every page would lose its
    # Videos tab with nothing to say why.
    facts = P.video_facts()
    if carried and not facts:
        raise SystemExit(
            f"proceedings.csv names {len(carried):,} recordings and the video index "
            f"({P.VIDEO_DIR.as_posix()}/videos_*.csv, and the night's videos_*.csv beside "
            "it) reads as empty: the index is in git, so this checkout is missing it, and no "
            "committee page would list its recordings.")
    recordings, vfound = committee_recordings(
        days, carried, facts, code_of,
        {c for c in codes_ if presentable(committee_name(c, lead, codes))})

    # The code carries the chamber where nothing else states it.
    def chamber_of(code):
        return (lead.get(code, {}).get("chamber")
                or (seats.get(code) or [{}])[0].get("chamber")
                or (code[:1].upper() if code[:1].upper() in "HS" else ""))

    # THE LIVE HOOK (workers/live/PATCHES.md 11, applied for the 11 November
    # train): a sitting committee's page carries live_hook's hidden section,
    # which live.js fills while one of its meetings streams. Its stems are
    # read once a run (past), and every committee this run writes a page for
    # is passed to each (others), so a committee whose name another's extends
    # never takes that one's stream: the Senate's Education never takes
    # Education Finance's. A retired committee has none: it never streams
    # again, and S33 and S50 share a name, which would light both pages.
    live_past = live_hook.past()
    live_all = [(chamber_of(c).strip().upper(), committee_name(c, lead, codes)) for c in codes_
                if c not in retired and presentable(committee_name(c, lead, codes))]
    # AND THE TWO FILES THE HOOK LOADS, beside the pages that load them:
    # build_live copies the same two later in a full build, and a build
    # without it (a fast path, a partial run, preflight's fixture) left
    # every committee page linking a script and a stylesheet not there.
    for f in ("live.js", "live.css"):
        shutil.copyfile(_paths.locate(f"src/pages/{f}"), site / f)

    for code in codes_:
        info = lead.get(code, {})
        name = committee_name(code, lead, codes)
        # A code with no name, or H29's, is not a committee this site can
        # present (presentable says which).
        if not presentable(name):
            skipped.append(f"{code}" + (f" ({name})" if name else " (unnamed)"))
            continue
        chamber = chamber_of(code)
        named = R.named.get(code)
        members = []
        for m in seats.get(code, []):
            if named or not on_it_today(m, code):
                continue
            lg = legs.get(m["id"]) or {}
            # A MEMBER WHO HAS LEFT IS NAMED LIKE ONE WHO HAS NOT. The roster
            # holds the 406 sitting members, and a committee's record reaches
            # back past them -- so 173 seats across 85 people fell through to
            # the source's own spelling and read "Soucy, Donna" beside
            # "Sen. Sharon Carson (R - SD14)". Everything the name needs is on
            # the seat already: chamber, party and district.
            members.append({**m,
                            "slug": lg.get("slug", ""),
                            "label": lg.get("display_full") or names.legislator({
                                "name": m.get("name"),
                                "chamber": m.get("chamber"),
                                "party_code": m.get("party_code"),
                                "district": m.get("district"),
                                "county_abbr": CABBR.get(
                                    str(m.get("county_code") or "").zfill(2), ""),
                            }) or m["name"],
                            "county": lg.get("county", ""),
                            # Baked in rather than joined on the page: a
                            # committee page loads its own 67 KB of JSON and
                            # not the 335 KB roster, so a client-side join
                            # would cost every reader the whole roster to
                            # write one email. 622 of the 625 sitting seats
                            # have an address on file; a member who has left
                            # has none, and gets none here.
                            "email": lg.get("email", "")})
        # Leadership comes from the web pages, which name a person rather than
        # an id, so it is matched on the name the roster prints.
        cal = R.officers.get(code)
        if cal:
            who_ = dict((r, n) for r, n in reversed(cal["offices"]))
            info = {**info, "chair": who_.get("Chair", ""), "vice_chair": who_.get("Vice Chair", ""), "clerk": ""}
        offices = cal["offices"] if cal else [("Chair", (info.get("chair") or "").strip()),
                                              ("Vice Chair", (info.get("vice_chair") or "").strip()),
                                              ("Clerk", (info.get("clerk") or "").strip())]
        for m in members:
            m["role"] = next((role for role, nm in offices
                              if nm and nm == plain_name(m["name"])), "Member")
        # The officers as their own list, in the order a committee names them,
        # each carrying the slug of the member's own page.
        #
        # An officer the roster does not contain is still named. The two come
        # from different places -- the roster from the database, the officers
        # from the committee's web page -- and one being short of the other is
        # a reason to link less, not to say less.
        officers = []
        for role, nm in offices:
            if not nm:
                continue
            seat = next((x for x in members if plain_name(x["name"]) == nm), None)
            officers.append({"role": role, "name": nm,
                             "slug": (seat or {}).get("slug", ""),
                             "label": (seat or {}).get("label") or nm})
        # The officers named for the new term, in their stead (named_officers), each joined to
        # their page by the General Court's number; the clerk of the term before goes with them.
        if named:
            officers = [{"role": o["role"], "name": o["name"],
                         "slug": (rows_by_id.get(o["member_id"]) or {}).get("slug", ""),
                         "label": (rows_by_id.get(o["member_id"]) or {}).get("display_full")
                         or o["name"]} for o in named["officers"]]
            offices = [(o["role"], o["name"]) for o in named["officers"]]
            info = {**info, "chair": next((n for r, n in offices if r == "Chair"), ""),
                    "vice_chair": next((n for r, n in offices if r == "Vice Chair"), ""), "clerk": ""}

        sessions = []
        for (term, date), items in sorted(days.get(code, {}).items(),
                                          key=lambda kv: (kv[0][1] or ""),
                                          reverse=True):
            items.sort(key=lambda i: (i["start"] if i["start"] is not None
                                      else 1e9))
            # Under the name the committee had that day, which on H26's page
            # of 1995 is Corrections and Criminal Justice.
            said = name_on_the_day(name, day_said[code].get((term, date)))
            sessions.append({
                "date": date, "term": term,
                "video_id": next((i["video_id"] for i in items
                                  if i["video_id"]), ""),
                "narrative": narrate(said, chamber, date, items, reports),
                "items": items,
                # A DAY STILL TO COME IS NOT A DAY IT MET (the survey of 7
                # October 2026). The docket books sittings ahead of time, and
                # Commerce's Sessions tab said "56 days this committee met in
                # 2025-2026" over a 14 October 2026 still to come. The day is
                # listed, told as scheduled (narrate), and counted apart.
                **({"ahead": True} if is_ahead(date) else {}),
                # WHAT HAPPENED TO EACH BILL AT THIS MEETING (the person,
                # 9 October 2026, item 12: "make clearer what changed on each
                # bill at that meeting, if anything did"), one entry a bill in
                # the order of `items` (meeting_outcomes, committee_acts).
                "outcomes": meeting_outcomes(code, term, date, items),
            })
        met_days = sum(1 for s in sessions if not s.get("ahead"))

        # THE NAMES IT CARRIED BEFORE, with the years each covers on this
        # record. A reader who followed "Corrections and Criminal Justice" off
        # a 1995 bill lands on a page headed Criminal Justice and Public
        # Safety, and this is what tells them it is the same committee. Only
        # committee_names.CODES puts a second name on a page.
        formerly = former_names(name, names_at.get(code, {}))
        rec = {
            "code": code, "name": name, "chamber": chamber,
            **({"names": formerly} if formerly else {}),
            **({"roster_of": R.prior[chamber], "roster_note": roster_note(R.prior[chamber], chamber=chamber)}
               if R.prior.get(chamber) and members else {}),
            **({"roster_note": cal["note"], "named_source": cal["source"]} if cal and members else {}),
            **({"roster_note": senate_note()} if chamber == "S" and members and R.senate_unled else {}),
            **({"roster_note": named_note(named), "named_source": {"title": named["title"],
                                                                  "url": named["url"]}}
               if named else {}),
            "chair": info.get("chair", ""), "vice_chair": info.get("vice_chair", ""),
            "clerk": info.get("clerk", ""), "officers": officers,
            "aide": info.get("aide", ""),
            "researcher": info.get("researcher", ""),
            # The House listing calls it "location" and the Senate's says
            # nothing, so a key named "room" was read and written empty for
            # every one of the 27 House committees that had a room on file.
            "room": info.get("room") or info.get("location") or "",
            "phone": info.get("phone", ""), "url": info.get("url", ""),
            # {"rule": "House Rule 31", "text": "It shall be the duty of..."}
            # or None. What a committee is FOR is the one thing a reader who
            # does not already know the General Court cannot work out from a
            # list of bills.
            "purpose": info.get("purpose") or None,
            "members": members,
            "bills": bills_in_order(referred.get(code, {})),
            "sessions": sessions,
            # Its recordings, newest first, for the Videos tab (THE VIDEOS
            # TAB'S LIST); absent where it has none, and then the page has no
            # such tab.
            **({"recordings": recordings[code]} if recordings.get(code) else {}),
        }
        (out / f"{code}.json").write_text(json.dumps(rec), encoding="utf-8")

        # The page, which is bills.html with this committee open. Same shell
        # as a bill's and a member's, from shell.py, so the three cannot drift.
        chamber_word = "Senate" if chamber == "S" else "House"
        # A retired committee has no seats to count, and "0 members" in the
        # line a search result shows would read as a committee nobody sits on
        # today rather than one that no longer sits.
        # NOR A ROSTER THE RECORD DOES NOT HAVE (the SEO review of 12 October
        # 2026): fourteen sitting committees with no members on file -- House
        # Education among them -- were described as having 0 members. No
        # count is given where there are none to count.
        towns = (f"{len(rec['members'])} members, "
                 if code not in retired and rec.get("members") else "")
        span_of[code] = sorted({t for t in rec["bills"] if t}
                               | {s["term"] for s in sessions if s.get("term")})
        # And its years beside its name, in the tab and the search result: a
        # retired code can share its name with a later committee -- S33 and
        # S50 are both Election Law and Internal Affairs -- and the years are
        # what tells the two apart before the page is open.
        when = (f" ({runs(span_of[code])})"
                if code in retired and span_of[code] else "")
        desc = (f"The {C.cmte_title(name, chamber_word)}{when}. "
                f"{towns}{sum(len(v) for v in rec['bills'].values()):,} bills "
                f"referred and {met_days:,} meetings, each with what "
                "was taken up and when. From the New Hampshire General Court's "
                "own records.")
        # THE COMMITTEE'S RECORD IN THE PAGE ITSELF, for a reader with no
        # JavaScript (the SEO review of 12 October 2026; shell.page's static),
        # where a <noscript> line said the page needs JavaScript.
        nos = static_record(code, name, chamber_word, rec, sessions)
        path = f"/committee/{code}.html"
        html = S.page(
            t, path=path, base=a.base,
            title=f"{name}{when} — {chamber_word} committee | Granite Record",
            og_title=f"{name}{when} — New Hampshire {chamber_word}",
            og_image="og-committee.png", og_alt="Granite Record: committees and hearings",
            description=desc,
            # The citation's date: its latest meeting that has been held
            # (a day booked ahead is not one), the day its record last moved.
            changed=max((str(s.get("date") or "")[:10] for s in sessions
                         if not s.get("ahead")), default=None),
            # The committee's feed, named in its head the way a bill's and a
            # member's are, so the Follow control finds it there. Taken out
            # again below for a committee found to be archived, which is
            # only known once every committee has been read.
            alternate=feed_link(code, name) if S.committee_followable(rec) else "",
            jsonld=LD.committee(code, name, a.base, S.canon(path)),
            globals={"GR_COMMITTEE": code, "GR_STANDALONE": True},
            static=nos, skip_label="Skip to this committee",
                  # Without this the template's own marker stays on Bills,
                  # and every committee page told a screen reader it was
                  # Bills. shell.page only moves the marker when told where.
                  nav_current="committees.html",
                  # The page draws the committee's own <h1>; the template's
                  # hidden "New Hampshire bills" one went first until now.
                  sr_title="")
        # The chamber is "H" or "S" exactly: the hook's stems and its
        # chamber guard both read it.
        live_ch = chamber.strip().upper()
        if code not in retired and live_ch in ("H", "S"):
            html = live_hook.place(html, code=code, chamber=live_ch, name=name,
                                   history=live_past, others=live_all)
        (out / f"{code}.html").write_text(S.clean_links(html), encoding="utf-8")
        urls.append(a.base + S.canon(path))
        written += 1
        index.append({
            "code": code, "name": name, "chamber": chamber,
            "chair": rec["chair"], "n_members": len(members),
            **({"roster_of": rec["roster_of"]} if rec.get("roster_of") else {}),
            "n_bills": sum(len(v) for v in rec["bills"].values()),
            "n_sessions": met_days,
            "terms": sorted(rec["bills"]),
            **({"formerly": [n["name"] for n in formerly]} if formerly else {}),
        })

    (site / "committees.json").write_text(json.dumps(index), encoding="utf-8")

    # The way in. Committee pages were built, sitemapped and unreachable: no
    # link to one existed anywhere on the site.
    _card = committee_card

    rows = [{**c, "span": span_of.get(c["code"], [])} for c in index]
    current_term = max((s[-1] for s in span_of.values() if s), default="")
    live, past, archived = listing_groups(rows, set(lead), current_term)
    archived_and_shared_said(out, index, span_of, archived)
    committees_listing(a, site, live, past, archived, _card)

    committee_sitemap_said(a, site, out, index, urls, written, skipped)
    # The Videos tab's lists, said (SILENCE IS NOT SUCCESS).
    print(f"  {sum(len(v) for v in recordings.values()):,} recordings on {len(recordings)} "
          f"committee pages: {vfound['by_bills']:,} by their bills, {vfound['by_titles']:,} by "
          f"their titles; {vfound['no_page']:,} named for no page")
    # WHAT HAPPENED AT EACH MEETING, said (committee_acts): nothing voted at
    # any meeting would be the docket's vote dates no longer read, and every
    # bill would read as heard and nothing more.
    unowned = sum(1 for k, own in owners_of.items() for a, o in zip(acts_of.get(k, []), own)
                  if o is None and a["act"] == "report")
    print(f"  at the meetings: {told['voted']:,} bills voted on, {told['heard']:,} heard, "
          f"{told['no vote']:,} with no vote dated that day, {told['worked']:,} worked on, "
          f"{told['scheduled']:,} still to come; {unowned:,} committee report(s) name a "
          "committee no page here holds")
    if sum(told.values()) and not told["voted"]:
        print("  WARNING: no meeting records a vote: committee_acts no longer reads the "
              "docket's report rows")
    if unmatched:
        print(f"  {len(unmatched)} committee name(s) in proceedings.csv match "
              f"no committee page, today's or a retired one's (the ceiling is "
              f"{UNMATCHED_CEILING}):")
        for nm, n in unmatched.most_common(6):
            print(f"    {nm!r} on {n:,} rows")
    empty = [i["code"] for i in index if not i["n_sessions"]]
    if empty:
        print(f"  {len(empty)} committee(s) have no sitting day on record: "
              + ", ".join(empty[:8]))
    if notices:
        print(f"  {len(notices)} docket notice(s) left off the committees' days, each "
              "for a bill its history tells as withdrawn before the day or never "
              "introduced, or for a day its history puts no sitting on: "
              + ", ".join(notices[:8])
              + (", ..." if len(notices) > 8 else ""))
    # SILENCE IS NOT SUCCESS: the pages are written, and the build stops here
    # if the names that reach none of them have grown past the ceiling.
    stop = unmatched_guard(unmatched)
    if stop:
        raise SystemExit(stop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
