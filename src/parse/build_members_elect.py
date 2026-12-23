#!/usr/bin/env python3
# GRANITE_VERSION: 2026-10-16.27
"""
Who November's election sent to the General Court, for the weeks before they sit.

    python3 src/parse/build_members_elect.py                # site/members_elect.json, or none, and why
    python3 src/parse/build_members_elect.py --site site --collected collected

WHAT IT READS. The newest collected/election_<year>.json, which is what the
Secretary of State said about the State Representative and State Senate
races of one general election, in this project's shape (below); the site
data's roster, site/legislators.json and site/former.json; the district
table, site/districts.json; site/meta.json for the newest term the site
describes; site/elect_pages.json, where it is on disk, the new
members-elect's provisional pages (build_elect_pages.py, the step before this
one), for each one's `e`; text_sponsors.json, the sponsors the bills of
1989-1998 print, and generated/manual_seats.json, the Manual's seat lists of
those terms, for the earlier-surname doubt (`u`, earlier_names), each read
where it is on disk and said where it is not; and the person's
corrections/members_elect.json, which it reads and never writes, and which
may be absent.

WHAT IT WRITES. site/members_elect.json, the one file every page draws a
member-elect from, or nothing. Nothing else: the roster files are read and
left byte for byte as the site data wrote them. Every page reads the file
through for_pages(), below, which holds the same window, and through
nothing else.

THE PERSON'S DECISIONS OF 16 OCTOBER 2026, which this holds and does not
reopen:

  1. A MEMBER-ELECT NEVER ENTERS THE ROSTER. A dozen builders read
     site/legislators.json as "who sits now" and the night's census gates
     count it; site/former.json is kept apart from it for the same reason. So
     members-elect have their own file and no other.
  2. THEY RETIRE BY THEMSELVES. The file is written only while the build's
     day (build_date.today()) is after the election and before the day after
     Organization Day -- Organization Day is the first Wednesday of December,
     2 December 2026 (proceedings.organization_day), and they retire on 3
     December (proceedings.switch_day; the owner, 25 November 2026: "wait
     until December 3rd to switch to the new titles since the swearing in
     ceremony happens on the morning of December 2nd") -- and the site's
     newest term (site/meta.json terms[0]) is still the one before theirs. A
     build on or after that day, a build once the New term run has turned
     terms[0] to their term, and a build before the election each delete the
     file and say why. Retiring on 3 December holds even if the General
     Court's files have not turned by then: from that day the members they
     elected are drawn as the election seated them (members.seat_switch),
     and every list of who holds a seat but the committee pages and the
     House seat chart names them, as they sit now, until the files turn
     (who_sat.sitting_now; the owner, 5 December 2026: "Switch them now").
  3. A LINK ONLY ON A CERTAIN MATCH. A stranger's record under a
     member-elect's name is worse than a missing link (member_links.py says
     why, from the two Patrick Longs). A winner is linked to a page only as
     a sitting member in the same seat, as exactly one former member of
     that name whose recorded county is the race's, or -- widened at the
     person's word on 17 October 2026, after the 2024 test -- as the one
     sitting member of exactly that name, who ran for another seat
     (auto_link and moved() say on what); anything less is drawn unlinked
     and printed here for the person to settle in the hand file.
  4. A RACE COUNTS AS FINAL once posted and past its recount deadline, or
     once its recount result is out. The deadline is the person's to enter
     in the hand file ("recount_deadline", the last day a recount may be
     asked for), because it is not in the Secretary of State's results and
     this does not guess it; until the build's day is after it, every race
     is not final but one whose count the results file marks a recount's
     ("recounted"). Past it, the person marks a race whose recount was asked
     for not final in the hand file, until its result is out. A tie for the
     last seat is not final by itself.
  5. STATE REPRESENTATIVE AND STATE SENATOR ONLY. The Governor, the Council
     and Congress are the person's corrections/officials.json, and take
     office in January. Since 23 October 2026 their successors are that
     file's too, each record's "elect", and this module holds the file's one
     reader, read_officials(), which puts a successor in office on its day
     (THE OFFICES THE HAND FILE KEEPS, below); nothing of it reaches
     site/members_elect.json.

THE RESULTS FILE, collected/election_<year>.json -- written by
src/parse/parse_sos_results.py, the reader of the Secretary of State's own
files, run by a person and committed so the diff is the review. It was
written against the 2024 files on 17 October 2026, and
src/parse/score_members_elect.py scores this rule on them;
tests/election_fixture.json is the shape, made up:

    {"_source": [{"file": "records/sources/...", "url": "...",
                  "saved": "2026-11-05", "sha256": "..."}],
     "election": "2026-11-03", "term": "2027-2028",
     "races": {"H|Rockingham|13": {"seats": 2, "floterial": false,
                                   "towns": ["Raymond", "Stratham"],
                                   "candidates": [{"name": "Jodi Nelson",
                                       "party": "r", "votes": 5120,
                                       "write_in": false, "elected": true}],
                                   "scatter": 12},
               "S|24": {...}}}

A race's key is site/districts.json's: "H|<County>|<district>" for the
House, "S|<district>" for the Senate. A name is first name first, as the
Secretary of State prints it. A party is its letters in lower case, joined
by "/" where the candidate was cross-nominated ("r/d"); "" where none was
printed (a write-in). `elected` is true, false, or null where the count does
not decide it: a tie for the last seat. Scatter is counted and never drawn.
A race may carry "recounted": true where its count is a recount's result,
which makes it final before the recount deadline has passed. Each _source's
sha256 is held to the saved file when it is on disk.

THE FILE IT WRITES, site/members_elect.json:

    {"election": "2026-11-03", "takes_office": "2026-12-02", "until": "2026-12-03",
     "term": "2027-2028", "sources": ["https://..."],
     "races": {"S|24": {"seats": 1, "not_final": 0, "held": 0,
                        "elected": [{"n": "Debra Altschiller", "p": "D",
                                     "k": "sitting", "id": "377207",
                                     "s": "debra-altschiller-sd-24",
                                     "own": true}]},
               "H|Rockingham|32": {"seats": 1, "not_final": 0, "held": 0,
                                   "elected": [{"n": "Pat Newell", "p": "R/D",
                                                "k": "new",
                                                "e": "pat-newell-rock-32"}]}, ...}}

`takes_office` is Organization Day, the day the pages print ("Takes office
December 2, 2026."); `until` is the day after, the day every block drawn from
the file retires (data-until) and the step stops writing it. Every race the
district table names is there, the Senate first. `k` is
sitting, former or new; `id` and `s` (the page's slug) are there only on a
link; `own` is true only for a sitting member re-elected to the seat they
hold, the one a saved town's "Your rep" marks (find.js, ytMark); `u` is true
only on a new winner whose surname the bills of 1989-1998 print for the same
chamber and county (the Senate: district), where the record cannot say whether
it is the same person (elect_status). `prior` is only on a new winner whose
earlier service the person confirmed in the hand file, {"terms": ["1993-1994",
...], "seat": "Hillsborough 1"} and nothing else, never the evidence or the
employee number (apply_prior), and makes their status returning; `e` is only
on a new winner with a provisional page, its slug from site/elect_pages.json,
and never `id` or `s`. `not_final` and `held` count seats; `recount` is true
where the hand file says one was requested. A race's seats less its elected
and its not final is the number of seats with no member-elect on file, held
ones among them, and the pages say so. No reason the person gave is in it:
those are private.

THE HAND FILE, corrections/members_elect.json, keyed by the election it
settles so that one election's answers never reach another's:

    {"2026-11-03": {
        "recount_deadline": "2026-11-13",
        "matches":   {"H|Rockingham|13": {"John Smith": "900002",
                                          "Pat Newell": null}},
        "not_final": {"H|Rockingham|8": {"recount": true, "seats": 1,
                                         "why": "private"}},
        "held":      {"S|24": {"Debra Altschiller": "private"}},
        "party":     {"H|Hillsborough|30": {"Jane Doe": "D"}},
        "prior":     {"H|Rockingham|32": {"Pat Newell": "none"},
                      "H|Hillsborough|30": {"Jane Doe": {
                          "terms": ["1993-1994"], "seat": "Hillsborough 1",
                          "evidence": ["private"]}}}}}

`recount_deadline` is the last day a recount may be asked for, as the
Secretary of State gives it; null or absent until the person knows it, and
until then no race is final but a recounted one (rule 4). `matches` names
the member a winner is (a sitting or a former member's id), or null for
"confirmed new"; it is the person's word and is taken over the rule, which
is printed where the two differ. `not_final` marks seats of a race not final
-- all of them where `seats` is not given -- and the winners with the fewest
votes give way to them. `held` keeps a winner off the pages. `party` is the
party a cross-nominated winner filed under, one letter (R, D, I or L), which
is the party drawn in place of the two the results print. `prior` is the
person's word on earlier service the record cannot settle (elect_status):
"none", or {"none": true, "evidence": [...]}, makes the winner new; a record
of the "terms", the "seat" as it was labelled then and the "evidence" (and
the "gc_employee_number", where known) makes them returning. A record's
evidence is required, and only its terms and seat reach the file it writes
(apply_prior).

IT PRINTS, FOR THE PERSON, every winner it could not link with certainty and
why, every new person, and every race whose elected, not final and held do
not add up to its seats -- silence is not success -- and, while the recount
deadline has not passed, that no race is final yet. A results file or a hand
file it cannot read, or a source whose sha256 is not the one the results
name, stops it, having removed any file the last build left, and says why on
stderr, where build_all reads a failed step's reason: a hand file it could
not read might have marked a race not final. So does any error nobody
foresaw.

Nothing here asks the network.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import datetime
import hashlib
import json
import os
import re
import unicodedata
from collections import Counter, defaultdict

import build_date
import entities as EN
import proceedings
from member_links import COUNTIES, SHORT, first_names, same_first, split_name, surname

# The file every page draws from, in site/. Named once, apart from where it
# is written: the hand file has the same name in corrections/, and preflight's
# guard over that folder reads a build_ script's lines for the name.
OUT_NAME = "members_elect.json"
HAND_DEFAULT = Path("corrections") / "members_elect.json"

RESULTS_RE = re.compile(r"^election_(\d{4})\.json$")
# A county is any run of letters, accented ones too: a "Coös" in the district
# table would otherwise be no key, and stop the step on a race it cannot order.
KEY_RE = re.compile(r"^(?:H\|([^\W\d_]+)\|([1-9]\d*)|S\|([1-9]\d*))$")
DAY_RE = re.compile(r"^\d{4}-\d\d-\d\d$")

# A SUFFIX ON ONE SIDE ONLY IS PASSED OVER; TWO THAT DIFFER ARE NOT A MATCH.
# Until 17 October 2026 a suffix on one side alone refused the link, and the
# 2024 test showed what that cost: four members re-elected to their own seats
# were printed with a suffix their record does not carry ("Dick H. Thackston
# III", "James W. Tierney Jr.", "Charles R. Melvin Sr.", "Thomas L. Kaczynski
# Jr."), and all four went to the person, who widened the rule. A father and a
# son who have both sat still part: written each with his own suffix they
# differ, and written without one both answer to the name, and two records
# answering is never a link (suffixes_agree).
SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv)\b\.?", re.I)
# The words that begin a surname of more than one and never end a first name:
# "Charlie St. Clair" is St. Clair, not Clair, and a record of a "Clair,
# Charlie" is somebody else.
PARTICLES = {"van", "von", "de", "del", "della", "der", "di", "da", "du", "des", "la",
             "le", "st", "ste", "saint", "mac", "mc", "o", "ten", "ter", "dos", "das"}

NEW = "no sitting or former member of that name"

# THE EARLIER ELECTIONS (10 November 2026). site/districts.json is the table of
# the districts New Hampshire redistricted to for the election of 2022, and is
# the only table on disk: an election before it was held on the 2012 districts,
# whose table is on no disk here, so its races are what its own results file
# lists (races_in_results). HISTORY_UNTIL is the last election whose results
# print a surname for a House candidate (the 2016-2022 files); those, and only
# those, are matched to a member by the seat they held that term (see
# seat_history and by_history).
DISTRICTS_SINCE = 2022
HISTORY_UNTIL = 2022


class Refused(Exception):
    """An input this cannot use: nothing is written, and the build stops."""


# ---- the election's dates --------------------------------------------------

def general_election(year):
    """The state general election of `year`: the Tuesday after the first
    Monday in November (build_site_v2.election_day says the same)."""
    d = datetime.date(int(year), 11, 2)
    while d.weekday() != 1:
        d += datetime.timedelta(days=1)
    return d


def term_after(year):
    """The term an even year's general election elects: 2026 elects 2027-2028."""
    return f"{int(year) + 1}-{int(year) + 2}"


def term_before(term):
    """"2027-2028" -> "2025-2026"."""
    a = int(str(term)[:4])
    return f"{a - 2}-{a - 1}"


def dates_why(today, election, until):
    """Why no member-elect is shown on `today`, by the calendar alone, or ""
    between the day after the election and Organization Day itself. `until`
    is the day they retire, the day after Organization Day
    (proceedings.switch_day): the night of Organization Day still shows them,
    since it publishes before they are sworn in that morning."""
    if today <= election:
        return (f"the build's day, {today}, is not after the election of {election}: a build "
                "before the results shows none")
    if today >= until:
        return (f"the build's day, {today}, is on or after {until}, the day after Organization "
                "Day, when the site switches to the members they elected: they retire that day")
    return ""


def until_of(doc):
    """The day a members-elect file's members-elect retire, as a date: its
    "until", which the step writes from proceedings.switch_day, the day after
    Organization Day; for a file that names none (one written before 25
    November 2026, or made by hand for a test), the day after its
    "takes_office", which is the same day. None where neither is a day."""
    for k, after in (("until", 0), ("takes_office", 1)):
        raw = str((doc or {}).get(k) or "")[:10]
        if DAY_RE.match(raw):
            try:
                return datetime.date.fromisoformat(raw) + datetime.timedelta(days=after)
            except ValueError:
                return None
    return None


def term_why(newest, term):
    """Why no member-elect is shown while the site's newest term is
    `newest`, or "" while it is the one before theirs."""
    if newest == term_before(term):
        return ""
    return (f"the site's newest term is {newest or 'not on file'}, not {term_before(term)}: "
            + ("the term is theirs now, and the roster says who sits" if newest == term
               else "the site is not the one this election's members-elect follow"))


def window(today, election, until, newest, term):
    """Why no member-elect is shown, or "" while they are: after the
    election, before `until` (the day after Organization Day), and while the
    site's newest term is the one before theirs (rule 2)."""
    return dates_why(today, election, until) or term_why(newest, term)


# ---- names -----------------------------------------------------------------

def fold(s):
    """A name with its accents taken off the letters, so that "Choinière" on
    one side and "Choiniere" on the other read as one name."""
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")


def readings(raw):
    """([(surname, first name as written), ...], suffixes): each way a name
    can be read, the surname as member_links.surname's letters.

    "Nelson, Jodi" says where its surname is, and has one reading. "Jodi
    Nelson", as a ballot prints a name, does not, and a surname can be more
    than one word -- "Rebecca Perkins Kwoka", "Matt Sabourin dit Choinière",
    both sitting -- so every split is a reading: Kwoka with Rebecca Perkins,
    and Perkins Kwoka with Rebecca. A split that would end a first name of
    more than one word on a particle is not one ("Charlie St. Clair" is St.
    Clair). Each reading
    still has to be a member's whole surname and fitting first name to
    match, and more than one member matching is never a link. A nickname in
    quotes is read as the roster writes one, in brackets: "Robert \"Bob\"
    Smith" is Robert (Bob)."""
    s = re.sub(r'"([^"]+)"', r"(\1)", fold(raw))
    sfx = frozenset(m.lower() for m in SUFFIX.findall(s))
    s = SUFFIX.sub("", s)
    s = re.sub(r"\s*,(?:\s*,)+", ",", s)
    s = " ".join(s.split()).strip(" ,")
    if "," in s:
        last, first = split_name(s)
        return ([(surname(last), first)] if surname(last) else []), sfx
    words = s.split()
    # A first name of one word is a first name, particle or not: Mac
    # Kittredge, a former member, is Mac.
    out = [(surname(" ".join(words[i:])), " ".join(words[:i])) for i in range(1, len(words))
           if i == 1 or re.sub(r"[^a-z]", "", words[i - 1].lower()) not in PARTICLES]
    if len(words) == 1:
        out.append((surname(words[0]), ""))
    return [(sur, first) for sur, first in out if sur], sfx


def answers(p, rd, test=same_first):
    """Does member `p` answer to a name read as `rd`: a reading's surname
    theirs, and its first name theirs by `test` -- first_equal, known_first,
    or member_links.same_first, the loosest, which also takes a bare prefix?"""
    return any(ps == s and test(f, pf) for s, f in rd for ps, pf in p["readings"])


def first_equal(a, b):
    """The same first name, letter for letter, in some form either gives
    ("Robert (Bob)" gives both): the rule for a former member, and where two
    members of one seat share a surname."""
    return bool(first_names(a) & first_names(b))


def known_first(a, b):
    """The same first name, or a short form member_links.SHORT lists for it
    (Bob and Robert, Sue and Susan): the rule for the seat's one sitting
    member of that surname.

    NEVER A BARE PREFIX (the review of 16 October 2026). same_first also
    takes any three letters that begin the other name, which is right for
    rejoining one member's two records of votes and wrong for a ballot: on
    the real roster it took "Joelle Alexander" to Rep. Joe Alexander's page
    and "Pat Cote" to Patricia Cote's. Pat may be Patrick or Patricia, so a
    name that fits only that way goes to the person."""
    xa, xb = first_names(a), first_names(b)
    return bool(xa & xb) or any(SHORT.get(x) == y or SHORT.get(y) == x for x in xa for y in xb)


def seat_first(a, b):
    """known_first, or a first name of four letters or more that the other
    begins with and runs on from by two letters or more: the rule for the
    seat's one sitting member of that surname, and for nobody else.

    Widened at the person's word on 17 October 2026, after the 2024 test.
    Three members re-elected to their own seats were printed under the start
    of the first name their record gives ("Chris Herbert" for Christopher,
    "Greg Hill" for Gregory, "Doug Thomas" for Douglas), which no list of
    short forms will ever hold whole. Four letters and never three, because
    three is Joe and Joelle, Pat and Patricia: the pages the review of 16
    October found a bare prefix taking. And two letters more, not one,
    because a name with one letter added is most often another person's name
    -- Louis and Louise, Paul and Paula, Robert and Roberta -- and that
    review held Louis Andrus off Rep. Louise Andrus's page."""
    if known_first(a, b):
        return True
    for x in first_names(a):
        for y in first_names(b):
            short, full = sorted((x, y), key=len)
            if len(short) >= 4 and len(full) >= len(short) + 2 and full.startswith(short):
                return True
    return False


def suffixes_agree(a, b):
    """No suffix on one side, or the same on both (the SUFFIX rule above):
    "Dick H. Thackston III" and "Thackston, Dick" agree; "John Smith Jr."
    and "Smith, Sr., John" do not."""
    return not a or not b or a == b


def reading_order(raw):
    """A name as the pages draw it, first name first: "Nelson, Jodi" is
    "Jodi Nelson", and "Smith, Jr., John" is "John Smith Jr."; a name
    already that way round is left as it is."""
    s = " ".join(str(raw or "").split())
    parts = [p.strip() for p in s.split(",") if p.strip()]
    sfx = [p for p in parts if SUFFIX.fullmatch(p)]
    rest = [p for p in parts if not SUFFIX.fullmatch(p)]
    if "," in s and len(rest) == 2:
        return " ".join([rest[1], rest[0]] + sfx)
    return s


def party_letters(raw):
    """"r" -> "R", "r/d" -> "R/D": a cross-nominated candidate keeps both."""
    return "/".join(p.strip().upper() for p in str(raw or "").split("/") if p.strip())


# ---- the races the district table names ------------------------------------

def number(x):
    """A district or a count of seats as a whole number above nought, or None:
    13, "13" and " 013 " are 13."""
    s = str(x if x is not None else "").strip()
    return int(s) if s.isdecimal() and s.isascii() and int(s) > 0 else None


def races_on_file(districts):
    """{race key: {"seats", "floterial", "towns", "counties"}} from
    site/districts.json, which keys a race as the results do. A town with
    wards is listed by ward, "Manchester Ward 6", as the roster lists it."""
    out, clash = {}, []
    for town in sorted(districts or {}):
        wards = districts[town] or {}
        for ward in sorted(wards, key=lambda w: (len(str(w)), str(w))):
            d = wards[ward] or {}
            place = town if str(ward) in ("", "0") else f"{town} Ward {ward}"
            counties = {h.get("county") for h in d.get("house") or [] if h.get("county")}
            for h in d.get("house") or []:
                n, seats = number(h.get("district")), number(h.get("seats"))
                key = f"H|{h.get('county')}|{n}"
                # A district the table cannot name is said and left out,
                # never a crash: a crash would stop the build on a table a
                # page could still draw.
                if n is None or seats is None or not KEY_RE.match(key):
                    clash.append(f"{place} names a House district that is no race: county "
                                 f"{h.get('county')!r}, district {h.get('district')!r}, seats "
                                 f"{h.get('seats')!r}")
                    continue
                r = out.setdefault(key, {"seats": seats,
                                         "floterial": bool(h.get("floterial")),
                                         "towns": [], "counties": {h.get("county")}})
                if r["seats"] != seats:
                    clash.append(f"{key} is {r['seats']} seats in one town and "
                                 f"{seats} in {place}")
                r["towns"].append(place)
            if d.get("senate") and number(d["senate"]) is None:
                clash.append(f"{place} names a Senate district that is no number: "
                             f"{d['senate']!r}")
            elif d.get("senate"):
                key = f"S|{number(d['senate'])}"
                r = out.setdefault(key, {"seats": 1, "floterial": False, "towns": [],
                                         "counties": set()})
                r["towns"].append(place)
                r["counties"] |= counties
    return out, clash


def races_in_results(results):
    """The races of an election with no district table, from its own results
    file, shaped as races_on_file: seats and towns as the file gave them,
    whether it floats as the reader read it from the towns, and the county of
    a House race (a Senate district's counties are not in the file)."""
    out = {}
    for key, r in (results.get("races") or {}).items():
        m = KEY_RE.match(str(key))
        if not m:
            continue
        out[key] = {"seats": r.get("seats"), "floterial": bool(r.get("floterial")),
                    "towns": list(r.get("towns") or []),
                    "counties": {m.group(1)} if m.group(1) else set()}
    return out


def on_this_map(term, election_year):
    """Whether `term` was sat on the districts the election of `election_year`
    was held on. New Hampshire redistricted for 2022: a seat printed as
    "Hillsborough 5" for 2021-2022 or before is not the district that is
    Hillsborough 5 in the election of 2022 and after, so a seat held in one is
    no evidence of a seat in the other."""
    return (int(str(term)[:4]) > DISTRICTS_SINCE) == (int(election_year) >= DISTRICTS_SINCE)


def races_for(results, districts):
    """(races, clash): the races of the election `results` is of, from the
    district table where the election was held on its districts (DISTRICTS_SINCE
    and after), from the results file's own races before."""
    if int(str(results.get("election") or "0000")[:4]) < DISTRICTS_SINCE:
        return races_in_results(results), []
    return races_on_file(districts)


def race_order(key):
    """The Senate first by number, then the House by county and number."""
    m = KEY_RE.match(key)
    return (0, "", int(m.group(3))) if m.group(3) else (1, m.group(1), int(m.group(2)))


def race_words(key):
    """"H|Rockingham|13" -> "Rockingham 13"; "S|24" -> "Senate district 24"."""
    m = KEY_RE.match(key)
    return f"Senate district {m.group(3)}" if m.group(3) else f"{m.group(1)} {m.group(2)}"


# ---- the results file ------------------------------------------------------

def newest_results(collected):
    """The newest collected/election_<year>.json, or None."""
    found = [(int(m.group(1)), p) for p in Path(collected).glob("election_*.json")
             if (m := RESULTS_RE.match(p.name)) and p.is_file()]
    return max(found)[1] if found else None


def read_results(path):
    """The results file, its election and term checked against each other
    and its races against the shape above. Refused when it cannot be used."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{path} will not read as JSON: {e}")
    if not isinstance(doc, dict):
        raise Refused(f"{path} is not an object")
    election = str(doc.get("election") or "")
    if not DAY_RE.match(election):
        raise Refused(f"{path} names no election day (\"election\": \"YYYY-MM-DD\")")
    year = int(election[:4])
    if year % 2 or general_election(year).isoformat() != election:
        raise Refused(f"{path}'s election, {election}, is not a state general election: that is "
                      f"{general_election(year - year % 2)} in its even year")
    if doc.get("term") != term_after(year):
        raise Refused(f"{path} says its winners serve {doc.get('term')!r}; the election of "
                      f"{election} elects {term_after(year)}")
    races = doc.get("races")
    if not isinstance(races, dict) or not races:
        raise Refused(f"{path} holds no races")
    bad = []
    for key, r in races.items():
        if not KEY_RE.match(str(key)):
            bad.append(f"{key!r} is not a race's key (H|<County>|<n> or S|<n>)")
            continue
        if not isinstance(r, dict) or not isinstance(r.get("seats"), int) or r["seats"] < 1:
            bad.append(f"{key} has no number of seats")
            continue
        cands = r.get("candidates")
        if not isinstance(cands, list):
            bad.append(f"{key} has no list of candidates")
            continue
        for c in cands:
            if not isinstance(c, dict) or not str(c.get("name") or "").strip():
                bad.append(f"{key} has a candidate with no name")
            elif "elected" not in c or c["elected"] not in (True, False, None):
                bad.append(f"{key}'s {c.get('name')} is neither elected, nor not, nor tied "
                           "(\"elected\": true, false or null)")
            elif not isinstance(c.get("votes"), int):
                bad.append(f"{key}'s {c.get('name')} has no count of votes")
        if not isinstance(r.get("recounted", False), bool):
            bad.append(f"{key}'s \"recounted\" is neither true nor false")
    if bad:
        raise Refused(f"{path}: " + "; ".join(bad[:6]) + (" ..." if len(bad) > 6 else ""))
    sources = doc.get("_source") or []
    if not isinstance(sources, list) or not sources:
        raise Refused(f"{path} names no _source: what the Secretary of State published, saved")
    return doc


def sources_hold(doc, root, notes):
    """Each _source's sha256 against the saved file, where it is on disk.
    A file changed since the reader ran is refused: the results would no
    longer be what it says."""
    for s in doc.get("_source") or []:
        f = Path(root) / str(s.get("file") or "")
        if not s.get("file") or not f.is_file():
            notes.append(f"the source {s.get('file')!r} is not on disk here, so its sha256 was "
                         "not checked")
            continue
        got = hashlib.sha256(f.read_bytes()).hexdigest()
        if got != s.get("sha256"):
            raise Refused(f"{s.get('file')} is not the file the results were read from: its "
                          f"sha256 is {got}, the results say {s.get('sha256')}. Run the reader "
                          "again over it")


def read_hand(path, election):
    """(the person's entries for this election, a note): {"matches",
    "not_final", "held", "party", "prior"}, each a dict, empty where the file
    or the election is absent, and "recount_deadline", a day or None; the
    note says which is absent, and is "" where neither is."""
    empty = {"matches": {}, "not_final": {}, "held": {}, "party": {}, "prior": {}}
    p = Path(path)
    if not p.is_file():
        return dict(empty, recount_deadline=None), f"no {p.as_posix()}: nothing settled by hand"
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{p.as_posix()} will not read as JSON ({e}); it may mark a race not "
                      "final, so nothing is drawn until it reads")
    mine = doc.get(election) if isinstance(doc, dict) else None
    if mine is None:
        return dict(empty, recount_deadline=None), f"{p.as_posix()} settles nothing for {election}"
    shape = (f"{p.as_posix()}'s \"{election}\" is not {{\"recount_deadline\": \"YYYY-MM-DD\" or "
             "null, \"matches\": {race: {name: id or null}}, \"not_final\": {race: {\"seats\": "
             "n, \"recount\": true, \"why\": \"...\"}}, \"held\": {race: {name: \"why\"}}, "
             "\"party\": {race: {name: \"R\"}}, \"prior\": {race: {name: \"none\" or {\"none\": true, \"evidence\": [...]} or {\"terms\": "
             "[\"1993-1994\"], \"seat\": \"Hillsborough 1\", \"evidence\": [...]}}}}")
    if not isinstance(mine, dict) or any(not isinstance(mine.get(k) or {}, dict) for k in empty):
        raise Refused(shape)
    got = {k: mine.get(k) or {} for k in empty}
    # A DEADLINE THAT IS NO DAY, OR NOT AFTER THE ELECTION, IS REFUSED rather
    # than read as none: read as none it would hold every race back, and read
    # as a day it would let them all through, and either is a guess.
    deadline = mine.get("recount_deadline")
    if deadline is not None:
        try:
            ok = DAY_RE.match(str(deadline)) and \
                datetime.date.fromisoformat(deadline).isoformat() > election
        except (TypeError, ValueError):
            ok = False
        if not ok:
            raise Refused(f"{p.as_posix()}'s \"{election}\" -> \"recount_deadline\" is "
                          f"{deadline!r}: a day after the election (\"YYYY-MM-DD\"), or null "
                          "until it is known")
    got["recount_deadline"] = deadline
    # EVERY ENTRY IS READ OR REFUSED, never passed over. A not-final mark the
    # step could not read and went on without would put a race's winners on
    # the pages that the person had held back.
    bad = []
    for key, v in got["matches"].items():
        if not isinstance(v, dict) or any(x is not None and not isinstance(x, (str, int))
                                          for x in v.values()):
            bad.append(f"matches[{key!r}]")
    for key, v in got["not_final"].items():
        if not isinstance(v, dict) or ("seats" in v and not (
                isinstance(v["seats"], int) and v["seats"] >= 1)) or \
                not isinstance(v.get("recount", False), bool):
            bad.append(f"not_final[{key!r}]")
    for key, v in got["held"].items():
        if not isinstance(v, dict):
            bad.append(f"held[{key!r}]")
    for key, v in got["party"].items():
        if not isinstance(v, dict) or any(not re.fullmatch(r"[RDIL]", str(x)) for x in v.values()):
            bad.append(f"party[{key!r}]")
    # PRIOR SERVICE, SETTLED BY HAND (13 November 2026): "none" -- the doubt
    # is cleared, the member-elect is New -- or a record of what the person
    # confirmed: terms, the seat as it was labelled then, and the evidence
    # (which must be there, and is never published).
    for key, v in got["prior"].items():
        if not isinstance(v, dict):
            bad.append(f"prior[{key!r}]")
            continue
        for name, x in v.items():
            if x == "none":
                continue
            # "none" with its reason: {"none": true, "evidence": [...]}.
            if isinstance(x, dict) and "none" in x:
                if x.get("none") is not True or not isinstance(x.get("evidence"), list) \
                        or not x["evidence"] or set(x) - {"none", "evidence"}:
                    bad.append(f"prior[{key!r}][{name!r}]")
                continue
            ok = (isinstance(x, dict) and isinstance(x.get("terms"), list) and x["terms"]
                  and all(re.fullmatch(r"\d{4}-\d{4}", str(t)) for t in x["terms"])
                  and isinstance(x.get("seat"), str) and x["seat"].strip()
                  and isinstance(x.get("evidence"), list) and x["evidence"]
                  and isinstance(x.get("gc_employee_number", ""), (str, int)))
            if not ok:
                bad.append(f"prior[{key!r}][{name!r}]")
    if bad:
        raise Refused(shape + "; these are not: " + ", ".join(bad))
    return got, ""


# ---- who a winner is -------------------------------------------------------

def full_county(raw):
    """A county as the district table names it. The roster files write it
    both ways -- on 16 October 2026, 953 of former.json's 1,785 rows said
    "Hills", "Rock", "Straf" where the rest said Hillsborough -- and
    member_links.COUNTIES knows both."""
    s = str(raw or "").strip()
    return COUNTIES.get(re.sub(r"[^a-z]", "", s.lower()), s)


def seat_of(m):
    """A roster row's race key, or None where its seat is not one."""
    ch, dist = (m.get("chamber") or "")[:1].upper(), str(m.get("district") or "").strip()
    if not dist.isdigit():
        return None
    if ch == "S":
        return f"S|{int(dist)}"
    if ch == "H" and m.get("county"):
        return f"H|{full_county(m['county'])}|{int(dist)}"
    return None


def seat_history(sponsors):
    """{member id: {term: [race key, ...]}}: the seats each member printed as
    their own on the bills of each term, from text_sponsors.json
    ({term: {bill: [{"member_id", "chamber", "county", "district", ...}]}}),
    which carries the seat a sponsor held in the term the bill was filed. The
    roster holds one seat per member, the last; this is the seat each term,
    and a member who sponsored nothing in a term has none for it. A member
    whose seat is printed two ways in one term has both.

    READ FROM THE MODEL'S TENURES (18 November 2026, the refactor's model
    design, step 5): the seats are entities.printed_tenures', the tenures of
    the seats a term's bills print that build_entities puts in the model, each
    a member's seat as printed; this keeps a member's, as a race key."""
    out = defaultdict(lambda: defaultdict(set))
    for t in EN.printed_tenures(sponsors, SPONSORS_DEFAULT.as_posix()):
        mid, line = t.get("member_id") or "", t["sponsor_line"]
        d = number(line["district"])
        ch = str(line["chamber"])[:1].upper()
        if not mid or d is None:
            continue
        if ch == "S":
            out[mid][t["term"]].add(f"S|{d}")
        elif ch == "H" and line["county"]:
            out[mid][t["term"]].add(f"H|{full_county(line['county'])}|{d}")
    return {m: {t: sorted(ks) for t, ks in terms.items()} for m, terms in out.items()}


SPONSORS_DEFAULT = Path("text_sponsors.json")
PAST_SPONSORS_DEFAULT = Path("past_sponsors.json")
CAREERS_DEFAULT = Path("generated") / "careers.json"


def served_terms(past, careers):
    """{member id: [term, ...]}: the terms each member has a recorded roll-call
    vote in, from generated/careers.json (a person's terms, under every
    employee number they have held) joined to the member by the bill
    sponsors file (past_sponsors.json), which gives a sponsor's member id and
    employee number together. A member the two do not join has none."""
    terms_of = {}
    for rec in (careers or {}).values():
        for e in rec.get("employee_nos") or []:
            terms_of[str(e)] = set(rec.get("terms") or [])
    out = defaultdict(set)
    for bills in (past or {}).values():
        for row in (bills or {}).values():
            for sp in (row or {}).get("sponsors") or []:
                mid, emp = str(sp.get("member_id") or ""), str(sp.get("employee") or "")
                if mid and emp in terms_of:
                    out[mid] |= terms_of[emp]
    return {m: sorted(t) for m, t in out.items()}


def history_gaps(path=SPONSORS_DEFAULT, past=PAST_SPONSORS_DEFAULT, careers=CAREERS_DEFAULT):
    """["<file> is missing" or "<file> is empty", ...]: which of the three inputs
    of the seat history (bill sponsors, past sponsors, careers) are not there.
    SILENCE IS NOT SUCCESS: without them the 2016-2022 winners and losses are
    linked by nothing, and the pages would still build."""
    out = []
    for q in (path, past, careers):
        q = Path(q)
        if not q.is_file():
            out.append(f"{q.as_posix()} is missing")
            continue
        try:
            empty = not json.loads(q.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            empty = True
        if empty:
            out.append(f"{q.as_posix()} is empty")
    return out


def gap_line(gaps, n, what):
    """The loud line for missing inputs: which files, and how many `what` could
    not be linked for want of them; "" where none is missing."""
    if not gaps:
        return ""
    return (f"WARNING {'; '.join(gaps)}: {n} {what} of the elections up to {HISTORY_UNTIL} "
            "could not be linked to a member by the seat held")


def load_history(path=SPONSORS_DEFAULT, past=PAST_SPONSORS_DEFAULT, careers=CAREERS_DEFAULT):
    """{"seats": seat_history, "served": served_terms} from the bill sponsors
    file at `path`, or None where it is not on disk (an election before 2024
    then links no surname-only winner, and the callers say so). `served` is
    empty where past_sponsors.json or careers.json is not on disk, which turns
    off the second rule of by_history. Refused where a file will not read."""
    def read(q):
        q = Path(q)
        if not q.is_file():
            return None
        try:
            return json.loads(q.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Refused(f"{q.as_posix()} will not read as JSON: {e}")
    sponsors = read(path)
    if sponsors is None:
        return None
    return {"seats": seat_history(sponsors), "served": served_terms(read(past), read(careers))}


# ---- who each member-elect is: the status the page lists and filters by ----
#
# THE STATUS (Alice, 12 November 2026: "search ... and sort by returning (for
# members who served in a prior term that was not the immediate prior term),
# incumbent, new, and new chamber"). One word for each member-elect, worked
# out from the record and nothing else, by member id and never by a name:
#
#   incumbent  serving now in the chamber they were elected to
#   chamber    their most recent service was in the other chamber: sitting
#              there now, or last sat there (a former member's row names the
#              chamber of their last vote)
#   returning  served before and is not serving now: in an earlier term, or
#              in the term now ending until they left it partway through,
#              because their service was not continuous (the owner, 12
#              November 2026, of a representative who resigned mid-term and
#              was elected again: "it wasn't a continuous period"). While the
#              page shows anyone the site's newest term is the term now
#              ending (window), so a member who sits until it ends is still
#              on the roster and is the one kind of incumbent there is
#   new        no member of the record is them
#   unsure     the record cannot say: PRIOR SERVICE NOT ON RECORD. Two cases.
#              A former member with no term on file for them; and a new
#              person whose surname is printed on bills of 1989-1998 from the
#              same chamber and county (Senate: district), a time before the
#              roll calls (1999) and when bills printed a surname and no
#              member number, so the record cannot say whether it is them.
#              That is a doubt and not a claim: none of these is called
#              returning.
#
# The last case is the only reading of a name here, and it only ever raises
# that doubt; it links no one.
STATUSES = ("returning", "incumbent", "chamber", "new", "unsure")
EARLIER_UNTIL = 1999  # roll calls begin: bills before it carry no member numbers


def elect_status(e, key, row):
    """One of STATUSES for member-elect `e` of race `key`, or "" where the rows
    cannot say (a linked member the rows do not hold, a kind the file does not
    use). `row` is the roster's or former.json's row for e["id"]: its chamber,
    and for a former member served.terms. A new person is "unsure" where
    e["u"] -- the earlier-surname doubt earlier_service() raises -- says so."""
    k = e.get("k")
    if k == "new":
        # Earlier service the person confirmed by hand (apply_prior): returning,
        # with no member page, since there is none.
        if e.get("prior"):
            return "returning"
        return "unsure" if e.get("u") else "new"
    if k not in ("sitting", "former") or not row:
        return ""
    sat = str(row.get("chamber") or "")[:1].upper()
    if sat not in ("H", "S"):
        return ""
    if sat != ("S" if str(key).startswith("S|") else "H"):
        return "chamber"
    if k == "sitting":
        return "incumbent"
    # Not serving now, whichever term they left: returning, where a term of
    # theirs is on file to say they served at all.
    return "returning" if (row.get("served") or {}).get("terms") else "unsure"


MANUAL_SEATS_DEFAULT = Path("generated") / "manual_seats.json"


def manual_names(manual, until=EARLIER_UNTIL):
    """{term: {(surname, chamber, county or district): {first names}}} for each
    term that begins before `until`, from generated/manual_seats.json: the
    Manual for the General Court's returns of the general election, who was
    ELECTED to each House seat (by county) and Senate seat (by district) at
    the start of the term. A term marked measuring_only is left out, and so
    is a row that was not elected. The Manual shows who sat at the start of
    a term and not a seat that changed hands later in it (its own
    mid_term_changes_not_shown), which is why the sponsors are read beside it."""
    out = {}
    for term, t in ((manual or {}).get("terms") or {}).items():
        if not str(term)[:4].isdigit() or int(str(term)[:4]) >= until or t.get("measuring_only"):
            continue
        got = out.setdefault(term, {})
        for ch, rows in (("H", t.get("house")), ("S", t.get("senate"))):
            for r in rows or []:
                if r.get("status") != "elected":
                    continue
                where = (str(number(r.get("district")) or "") if ch == "S"
                         else full_county(r.get("county")).lower())
                if not where:
                    continue
                for s, f in readings(r.get("name"))[0]:
                    got.setdefault((s, ch, where), set()).add(f)
    return out


def earlier_names(sponsors, until=EARLIER_UNTIL, manual=None):
    """{(surname, chamber, county or district): {first names printed or placed}}
    for the bills of every term that begins before `until`, from
    text_sponsors.json ({term: {bill: [{"name", "chamber", "county", "district",
    ...}]}}): the House by county, the Senate by district.

    THE FIRST NAMES (13 November 2026). Since past_roster.py a sponsor the
    General Court's own record for the bill settles is "Karen McRae", not
    "McRae", so the set holds her first name; one it does not is a surname
    alone (set member "") or an initial ("F. Riley" gives "F."). earlier_service
    reads them: a winner whose first name cannot be any of them has no doubt.

    THE MANUALS' ROSTERS (`manual`, the file's JSON; 13 November 2026). In a
    term where the Manual names the elected members of a surname and county,
    a bill that prints that surname alone is theirs: the "" is replaced by
    the first names the Manual gives, so Zoe Hill of Grafton, where every
    Hill of Grafton in 1989-1998 was Richard, has no doubt. A member of the
    Manual who sponsored nothing is in the set too, and the same full name
    in the same county is still the doubt, never a link. Where the Manual has
    nobody of the surname in a term, a surname alone stays "" (a member who
    took the seat after the term began is not in it).

    A row with a member number is left out -- it is a member the record already
    names."""
    per = {}
    for term, bills in (sponsors or {}).items():
        if not str(term)[:4].isdigit() or int(str(term)[:4]) >= until:
            continue
        out = per.setdefault(term, {})
        for rows in (bills or {}).values():
            for sp in rows or []:
                if sp.get("member_id"):
                    continue
                ch = str(sp.get("chamber") or "")[:1].upper()
                where = (str(number(sp.get("district")) or "") if ch == "S"
                         else full_county(sp.get("county")).lower())
                rd, _sfx = readings(sp.get("name"))
                if ch in ("H", "S") and where:
                    for s, f in rd:
                        out.setdefault((s, ch, where), set()).add(f)
    for term, men in manual_names(manual, until).items():
        got = per.setdefault(term, {})
        for key, firsts in men.items():
            have = got.setdefault(key, set())
            have.discard("")
            have |= firsts
    merged = {}
    for got in per.values():
        for key, firsts in got.items():
            merged.setdefault(key, set()).update(firsts)
    return merged


def may_be_same(a, b):
    """Could first names `a` and `b` be one person's? True where either is empty
    (a surname alone says nothing), where an initial begins the other, and
    where they are the same name, a short form of it or one a prefix of the
    other (member_links.same_first, seat_first): the doubt is kept for every
    way of agreeing and cleared only by names that plainly differ -- Denise
    and Frank. A same first name is still the doubt: namesakes, and father
    and son, exist."""
    if not (a or "").strip() or not (b or "").strip():
        return True
    def initial(x):
        m = re.fullmatch(r"\s*([A-Za-z])\.?\s*", x or "")
        return m.group(1).lower() if m else ""
    ia, ib = initial(a), initial(b)
    if ia or ib:
        other = first_names(b if ia else a)
        mine = ia or ib
        return any(x.startswith(mine) for x in other) or (ia and ib and ia == ib)
    return same_first(a, b) or seat_first(a, b)


def earlier_service(races, earlier):
    """How many new winners got the doubt: sets "u" on each "k": "new" entry
    whose surname is in `earlier` for its race's chamber and county (or
    district) AND whose first name could be one printed or placed there
    (may_be_same). It names no one and links no one."""
    n = 0
    for key, race in races.items():
        m = KEY_RE.match(key)
        ch, where = ("S", m.group(3)) if m.group(3) else ("H", m.group(1).lower())
        for e in race.get("elected") or []:
            e.pop("u", None)
            if e.get("k") == "new" and any(
                    any(may_be_same(f, pf) for pf in earlier[(s, ch, where)])
                    for s, f in readings(e.get("n"))[0] if (s, ch, where) in earlier):
                e["u"] = True
                n += 1
    return n


def apply_prior(races, prior):
    """The person's word on earlier service (hand["prior"], read_hand), applied
    to the "k": "new" winners it names by race and name as the results print
    it: "none" takes off the doubt ("u"), so the status is New; a confirmed
    record sets "prior" -- {"terms", "seat"} and nothing else, never the
    evidence or an employee number -- and takes off the doubt, so the status is
    Returning and the page (which has none of a member's) says what it was.
    Returns the (race, name) pairs it found no new winner for."""
    lost = []
    for key, names in (prior or {}).items():
        mine = {e.get("n"): e for e in ((races.get(key) or {}).get("elected") or [])
                if e.get("k") == "new"}
        for name, x in names.items():
            e = mine.get(name)
            if e is None:
                lost.append((key, name))
                continue
            e.pop("u", None)
            e.pop("prior", None)
            if x != "none" and not x.get("none"):
                e["prior"] = {"terms": list(x["terms"]), "seat": x["seat"].strip()}
    return lost


def surname_readings(raw):
    """([(surname, first name or initial), ...], suffixes) of a name the
    results print as a surname, "Ploszaj", "Joseph Jr." or "Moffett, H.": the
    whole of it is the surname unless a comma gives a first name or initial
    after it. (readings() would take "St. Clair" for a Clair named St.)"""
    s = re.sub(r'"([^"]+)"', r"(\1)", fold(raw))
    sfx = frozenset(m.lower() for m in SUFFIX.findall(s))
    s = SUFFIX.sub("", s)
    s = re.sub(r"\s*,(?:\s*,)+", ",", s)
    s = " ".join(s.split()).strip(" ,")
    if "," in s:
        last, first = split_name(s)
        return ([(surname(last), first)] if surname(last) else []), sfx
    return ([(surname(s), "")] if surname(s) else []), sfx


def by_history(key, name, people, surnames):
    """(the member, "") where exactly one member of the seat `key` that the
    election's term gives answers to `name` -- the same surname, and a first
    name or initial that fits where the results print one -- or (None, why not),
    or (None, "") where nobody held the seat under that name, which leaves it
    to the other rules. THE SEAT IS THE EVIDENCE the surname-only files lack:
    a candidate printed as a surname alone is a member only by having held the
    very seat the election was for, under that surname, and not by the surname
    alone.

    TWO RULES, the first and then the second. 1. A member who printed the seat
    on a bill of the term the election elects: they sat in it. 2. Where nobody
    did (a member who sponsored nothing that term has no seat for it), the
    members who printed the seat in the term before and have a recorded
    roll-call vote in the term the election elects (careers.json): the member
    re-elected to it. A member who retired, and a relative of the same name
    elected, has no vote in the later term, so is not taken."""
    rd, sfx = surname_readings(name) if surnames else readings(name)
    if surnames and len(str(name).split()) > 1:
        # Two shared a surname in the race ("Amanda Bouldin"), so the file gave
        # a first name too; or the surname is of two words ("St. Clair").
        rd = rd + readings(name)[0]
    fits = []
    for held in (people.holding.get(key, []), [p for p in people.before.get(key, [])
                                               if people.term in people.served.get(p["id"], ())]):
        fits = by_name(held, rd, sfx)
        if fits:
            break
    if len(fits) == 1:
        return fits[0], ""
    if len(fits) > 1:
        return None, (f"{len(fits)} members held {race_words(key)} under that name: "
                      + ", ".join(who(p) for p in fits))
    return None, ""


def by_name(held, rd, sfx):
    """The members of `held` who answer to the readings `rd` of a name, by
    surname and first name or initial, and a suffix that agrees."""
    fits = []
    for p in held:
        for s, f in rd:
            for ps, pf in p["readings"]:
                if ps != s:
                    continue
                if not f:
                    ok = True
                elif re.fullmatch(r"[a-z]\.?", f.lower()):
                    ok = any(x.startswith(f.lower()[0]) for x in first_names(pf))
                else:
                    ok = first_equal(f, pf) or seat_first(f, pf)
                if ok and suffixes_agree(p["sfx"], sfx) and p not in fits:
                    fits.append(p)
    return fits


class People:
    """The sitting and former members, read for matching: by seat and by
    surname, each row with its name's readings; and the election's ballot,
    every candidate of every race, winning or not, by surname (ballot_of)."""

    def __init__(self, sitting, former, ballot=(), history=None, term=None):
        self.by_id, self.by_seat = {}, defaultdict(list)
        # {race key: [members who held it in `term`]}, from seat_history.
        self.holding, self.before = defaultdict(list), defaultdict(list)
        self.term, self.served = term, {}
        self.by_sur = {"sitting": defaultdict(list), "former": defaultdict(list)}
        # The ballot is read for one rule, moved(): a sitting member who ran
        # for another seat links only where no other candidate answers to
        # their name. Without it that rule cannot be certain, and refuses.
        self.ballot, self.on_ballot = defaultdict(list), set()
        for key, name in ballot or ():
            self.on_ballot.add((key, name))
            rd, _sfx = readings(name)
            for sur in {s for s, _f in rd}:
                self.ballot[sur].append((key, name, rd))
        for kind, rows in (("sitting", sitting), ("former", former)):
            for m in rows or []:
                rd, sfx = readings(m.get("name"))
                p = {"kind": kind, "id": str(m.get("id")), "slug": m.get("slug") or "",
                     "readings": rd, "sfx": sfx, "county": full_county(m.get("county")),
                     "seat": seat_of(m), "label": m.get("display_full") or m.get("name") or "",
                     "last_term": ((m.get("served") or {}).get("terms") or [None])[-1]}
                self.by_id.setdefault(p["id"], p)
                # A sitting member's earlier numbers (a House number kept after a
                # move to the Senate) are the same person's.
                for other in m.get("member_ids") or []:
                    self.by_id.setdefault(str(other), p)
                for sur in {s for s, _f in rd}:
                    self.by_sur[kind][sur].append(p)
                if kind == "sitting" and p["seat"]:
                    self.by_seat[p["seat"]].append(p)
        before = term_before(term) if term and on_this_map(term_before(term),
                                                           int(term[:4]) - 1) else None
        # A former member's one seat on the roster is the seat of the last term
        # they served: it is a seat held in that term, whether or not they
        # sponsored a bill in it (a member who resigned in the first months).
        for p in self.by_id.values():
            last = p.get("last_term")
            if p["kind"] == "former" and p["seat"] and last == term \
                    and p not in self.holding[p["seat"]]:
                self.holding[p["seat"]].append(p)
        for mid, terms in ((history or {}).get("seats") or {}).items():
            p = self.by_id.get(str(mid))
            for k in (terms or {}).get(term, []):
                if p and p not in self.holding[k]:
                    self.holding[k].append(p)
            for k in (terms or {}).get(before, []):
                if p and p not in self.before[k]:
                    self.before[k].append(p)
        # A member's service under every number they have held, by their own id.
        self.served = defaultdict(set)
        for mid, t in ((history or {}).get("served") or {}).items():
            p = self.by_id.get(str(mid))
            if p:
                self.served[p["id"]] |= set(t)
        self.history = history is not None

    def named(self, kind, rd):
        """The sitting or former members a name read as `rd` might be, by
        surname alone, each once."""
        out = {}
        for s, _f in rd:
            for p in self.by_sur[kind].get(s, []):
                out.setdefault(p["id"], p)
        return list(out.values())

    def rivals(self, p, but):
        """The candidates on the ballot but `but` (race, name) who answer to
        member `p`'s name even loosely (member_links.same_first), each once."""
        out = {}
        for s, _f in p["readings"]:
            for key, name, rd in self.ballot.get(s, []):
                if (key, name) != but and answers(p, rd):
                    out.setdefault((key, name), None)
        return list(out)


def ballot_of(results):
    """[(race, name), ...]: every candidate the results file names, in every
    race, winning or not, for People's ballot."""
    return [(key, str(c.get("name"))) for key, r in (results.get("races") or {}).items()
            for c in (r or {}).get("candidates") or [] if str(c.get("name") or "").strip()]


def who(p):
    return f"{p['label']} [{p['id']}]"


def auto_link(key, name, people, races, surnames=False):
    """(the member a winner is, "") on a certain match, or (None, why not).

    1. Sitting, same seat: the same surname and the same first name, or a
       short form member_links.SHORT lists for it, or a first name of four
       letters or more the other begins with (seat_first) -- and, where two
       members of the seat share the surname (Hillsborough 1's two
       Mannions), the same first name.
    2. Former, returning: no sitting member of that name anywhere, and
       exactly one former record that answers to the name even loosely, whose
       first name is the same (first_equal) and whose recorded county is the
       race's (for the Senate, a county of its towns). "The same name and
       county" is the person's rule (16 October 2026), and the plan's rule 2
       says the same first name: Bob is not certainly that Robert, and Don
       was Donna Sytek.
    3. Sitting, another seat: the one sitting member of exactly that name,
       moved from the House, and no other candidate who answers to it
       (moved(), widened at the person's word on 17 October 2026).
    In each, a Jr., Sr. or numeral on one side only is passed over, and two
    that differ are no match (suffixes_agree; 17 October 2026).
    Never linked by rule: a first name that fits only by three letters, or
    by one letter more (Pat, Patricia; Louis, Louise); a sitting member of
    that name in another seat by a short form, or as a senator; a former
    member with no county; and a changed surname, which reads as a new
    person. Where the rule refuses, the test that refuses is the loose one,
    same_first: what might be somebody else is enough to send a name to the
    person."""
    if people.history:
        # An election before 2024: the seat the member held that term (by_history).
        p, why = by_history(key, name, people, surnames)
        if p or why:
            return p, why
        if surnames:
            return None, ("a surname the results print alone, and no member of it held "
                          f"{race_words(key)} that term")
    rd, sfx = readings(name)
    if not rd:
        return None, "no surname could be read from the name"
    surs = {s for s, _f in rd}
    seat = [p for p in people.by_seat.get(key, [])
            if surs & {s for s, _f in p["readings"]}]
    fits = [p for p in seat if answers(p, rd, first_equal if len(seat) > 1 else seat_first)]
    if len(fits) > 1:
        return None, (f"{len(fits)} sitting members of {race_words(key)} answer to that name: "
                      + ", ".join(who(p) for p in fits))
    if fits:
        p = fits[0]
        if not suffixes_agree(p["sfx"], sfx):
            return None, (f"a Jr. or Sr. on each side, and not the same one: {who(p)} sits for "
                          f"{race_words(key)}")
        return p, ""
    near = [p for p in seat if answers(p, rd)]
    if near and len(seat) > 1:
        return None, (f"{len(seat)} sitting members of {race_words(key)} share the surname, and "
                      "the name fits only by a short form: " + ", ".join(who(p) for p in near))
    if near:
        return None, ("the first name fits only as the start of the sitting member's, by three "
                      "letters or one letter more, which may be somebody else's (Pat is Patrick "
                      f"or Patricia, Louis is not Louise): {who(near[0])} sits for "
                      f"{race_words(key)}")
    elsewhere = [p for p in people.named("sitting", rd) if p["seat"] != key and answers(p, rd)]
    if elsewhere:
        return moved(key, name, rd, sfx, elsewhere, people)
    former = [p for p in people.named("former", rd) if answers(p, rd)]
    if not former:
        return None, NEW
    loose = [p for p in former if not answers(p, rd, first_equal)]
    if len(former) > 1:
        return None, (f"{len(former)} former members of that name"
                      + (f", {len(loose)} of them by a short form or the start of the first name"
                         if loose else "") + ": "
                      + ", ".join(f"{who(p)} ({p['county'] or 'no county'})" for p in former))
    p = former[0]
    if loose:
        return None, ("the one former member who might be this winner has the first name only by "
                      f"a short form or as the start of it, which is not the same name: {who(p)}")
    if not p["county"]:
        return None, f"the one former member of that name has no county on record: {who(p)}"
    if p["county"] not in races[key]["counties"]:
        return None, (f"the one former member of that name sat in {p['county']}, not in "
                      f"{race_words(key)}'s county: {who(p)}")
    if not suffixes_agree(p["sfx"], sfx):
        return None, f"a Jr. or Sr. on each side, and not the same one: {who(p)}"
    return p, ""


def moved(key, name, rd, sfx, elsewhere, people):
    """(the sitting member, "") where a winner of race `key` is the one
    sitting member of exactly their name, who ran for another seat; or
    (None, why not). `elsewhere` is every sitting member of another seat who
    answers to the name even loosely.

    WIDENED AT THE PERSON'S WORD ON 17 OCTOBER 2026. Until then a sitting
    member of the name in another seat sent the winner to the person every
    time, and in 2024 that was eleven members who had moved. Ten link now --
    three representatives elected to the Senate, and seven to another House
    district of their own county -- on every one of these, and the eleventh,
    "Pat Long" for Rep. Patrick Long, does not, by the second:

      - exactly one sitting member, anywhere, answers to the name even
        loosely, by a short form or the start of the first name, and no
        former member does, as rule 2 asks of a former member that no
        sitting one answer: a former namesake might be the winner, coming
        back, while the sitting one retired;
      - their first name and surname are the winner's letter for letter
        (first_equal: "Richard R. Brown" is Richard, the initial no part of
        it), and a suffix agrees (suffixes_agree);
      - the move is from the House, either to another House district of the
        member's own county, or to the Senate, whose districts may cross a
        county line, so that there the name and its being the only one
        decide. A senator elected to another seat is the person's to settle;
      - and no other candidate on the ballot, in any race, winning or not,
        answers to that member's name even loosely. In 2024 Rep. Patrick
        Long ran for Senate 20 as "Pat Long" while a first-term Patrick N.
        Long won Hillsborough 26, in the county Rep. Long sat for: the exact
        name was the stranger's, and only the ballot shows there were two.
        So where the ballot was not given, the rule cannot know, and does
        not link."""
    if len(elsewhere) > 1:
        return None, ("two or more sitting members of that name hold other seats: "
                      + ", ".join(who(p) for p in elsewhere))
    p = elsewhere[0]
    there = p["seat"] or ""
    namesakes = [f for f in people.named("former", rd) if answers(f, rd)]
    if namesakes:
        return None, ("a sitting member of that name holds another seat, and a former member "
                      f"answers to it too: {who(p)}; "
                      + ", ".join(f"{who(f)} ({f['county'] or 'no county'})" for f in namesakes))
    if not answers(p, rd, first_equal):
        return None, ("a sitting member of that name holds another seat, and the first name is "
                      f"theirs only by a short form or its start: {who(p)}")
    if not suffixes_agree(p["sfx"], sfx):
        return None, (f"a sitting member of that name holds another seat, with a Jr. or Sr. not "
                      f"the winner's: {who(p)}")
    if not there:
        return None, f"a sitting member of that name has no seat on record: {who(p)}"
    if not there.startswith("H|"):
        return None, ("a sitting senator of that name, elected to another seat, which is the "
                      f"person's to settle: {who(p)}")
    county = KEY_RE.match(key).group(1)
    if county and county != there.split("|")[1]:
        return None, (f"a sitting member of that name sits for {race_words(there)}, in another "
                      f"county than {race_words(key)}: {who(p)}")
    if (key, name) not in people.on_ballot:
        return None, ("a sitting member of that name holds another seat, and the ballot was not "
                      f"read to show they are the one candidate of it: {who(p)}")
    rivals = people.rivals(p, (key, name))
    if rivals:
        return None, ("another candidate on the ballot answers to the name of the sitting member "
                      f"this might be, {who(p)}: "
                      + ", ".join(f"{n} ({race_words(k)})" for k, n in rivals))
    return p, ""


# ---- the races, decided ----------------------------------------------------

def recount_open(today, deadline, election):
    """Why no race is final yet on `today` but a recounted one, or "" once
    `today` is past the hand file's recount deadline (rule 4)."""
    if not deadline:
        return (f"no recount deadline is entered for the election of {election} "
                "(\"recount_deadline\" in the hand file), so no race is final but a recounted "
                "one, and every other is drawn as not final until it is")
    if str(today) <= str(deadline):
        return (f"the recount deadline, {deadline}, has not passed on {today}: no race is final "
                "but a recounted one, and every other is drawn as not final until it has")
    return ""


def members_elect(results, sitting, former, districts, hand, today, settled=False,
                  history=None):
    """(races, report): what site/members_elect.json says of each race, and
    what the person is to read, on the build's day `today`. Pure: nothing is
    read or written here.

    `settled` is an election from an earlier term than the latest on file
    (the owner's word of 10 November 2026: long settled). Its races are final
    by rule, as though its recount deadline had passed: a race the results
    mark recounted still says so ("recounted"), and the hand file's not_final
    and held marks still apply. The latest election is judged as ever, by the
    hand file's recount_deadline (rule 4). `history` is seat_history's answer,
    given for an election up to HISTORY_UNTIL, whose House candidates the
    results print as surnames."""
    on_file, clash = races_for(results, districts)
    day = str(results.get("election") or "")[:4]
    election_year = int(day) if day.isdigit() else 0
    term = term_after(election_year) if election_year else None
    people = People(sitting, former, ballot_of(results),
                    history if 0 < election_year <= HISTORY_UNTIL else None, term)
    pending = "" if settled else recount_open(today, hand.get("recount_deadline"),
                                              results.get("election"))
    report = {"unlinked": [], "new": [], "short": [], "notes": list(clash), "pending": pending}
    races_in = results.get("races") or {}
    for key in sorted(set(races_in) - set(on_file), key=race_order):
        report["notes"].append(f"{key} is in the results and in no district on file: not drawn")
    for kind in ("matches", "not_final", "held", "party", "prior"):
        for key in sorted(set(hand.get(kind) or {}) - set(races_in)):
            report["notes"].append(f"the hand file's {kind} names {key}, which the results "
                                   "do not hold")
    out, claims = {}, defaultdict(list)
    for key in sorted(on_file, key=race_order):
        seats = on_file[key]["seats"]
        r = races_in.get(key)
        row = {"seats": seats, "elected": [], "not_final": 0, "held": 0}
        out[key] = row
        if r is None:
            continue
        if r.get("seats") != seats:
            report["notes"].append(f"{key}: the results say {r.get('seats')} seat(s), the "
                                   f"district table {seats}")
        towns = sorted(r.get("towns") or [])
        if towns and towns != sorted(on_file[key]["towns"]):
            report["notes"].append(f"{key}: the results list {', '.join(towns)}; the district "
                                   f"table {', '.join(sorted(on_file[key]['towns']))}")
        cands = r.get("candidates") or []
        won = sorted((c for c in cands if c.get("elected") is True),
                     key=lambda c: (-c["votes"], c["name"]))
        tied = any(c.get("elected") is None for c in cands)
        if len(won) > seats:
            # More winners than seats is a reading gone wrong, not a result:
            # nobody is drawn, and the seats say no member-elect is on file.
            report["notes"].append(f"{key}: {len(won)} winners for {seats} seat(s); none drawn")
            won, tied = [], False
        not_final = seats - len(won) if tied else 0
        if not_final:
            report["notes"].append(f"{key}: the count ties for {not_final} seat(s), which are "
                                   "not final until a recount says who won")
        mine = hand["held"].get(key) or {}
        held = [c for c in won if c["name"] in mine]
        won = [c for c in won if c["name"] not in mine]
        for name in sorted(set(mine) - {c["name"] for c in held}):
            report["notes"].append(f"{key}: the hand file holds {name}, who is not a winner here")
        nf = hand["not_final"].get(key)
        if nf is not None:
            not_final = max(not_final, min(nf.get("seats") or seats, seats - len(held)))
            if nf.get("recount"):
                row["recount"] = True
        # BEFORE THE RECOUNT DEADLINE NO RACE IS FINAL but one the results
        # mark recounted (the person's rule, 16 October 2026): a winner drawn
        # the day after the count, before anyone could ask for a recount,
        # would be drawn as final when the rule says it is not.
        if pending and r.get("recounted") is not True:
            not_final = seats - len(held)
        drawn = max(0, seats - len(held) - not_final)
        row["not_final"], row["held"] = not_final, len(held)
        named = hand["matches"].get(key) or {}
        for name in sorted(set(named) - {c["name"] for c in cands if c.get("elected") is True}):
            report["notes"].append(f"{key}: the hand file matches {name}, who is not a "
                                   "winner here")
        # EVERY WINNER IS MATCHED, DRAWN OR NOT, so that a name the rule
        # cannot settle is put to the person while its race is still not
        # final, and is settled by the day it is drawn.
        # THE PARTY A WINNER FILED UNDER (the owner, 8 November 2026). A
        # cross-nominated winner is printed with both nominations ("i&d"),
        # which is not the party they filed under: William F. Fessenden filed
        # as a Democrat and Kevin M. Major as a Republican. The hand file's
        # "party" says so, and is the party drawn.
        filed = (hand.get("party") or {}).get(key) or {}
        for name in sorted(set(filed) - {c["name"] for c in cands if c.get("elected") is True}):
            report["notes"].append(f"{key}: the hand file gives a party to {name}, who is not "
                                   "a winner here")
        for i, c in enumerate(won):
            entry = {"n": reading_order(c["name"]), "p": party_letters(c.get("party"))}
            if c["name"] in filed:
                if filed[c["name"]] not in entry["p"].split("/"):
                    report["notes"].append(f"{key}: the hand file gives {c['name']} the party "
                                           f"{filed[c['name']]}, which the results do not print "
                                           f"for them ({entry['p'] or 'none'})")
                entry["p"] = filed[c["name"]]
            rule, why = auto_link(key, c["name"], people, on_file, bool(r.get("surnames")))
            if c["name"] in named:
                v = named[c["name"]]
                p = people.by_id.get(str(v)) if v is not None else None
                if v is not None and p is None:
                    report["unlinked"].append((key, c["name"], f"the hand file names {v}, "
                                               "who is no sitting or former member"))
                elif (p or {}).get("id") != (rule or {}).get("id") and rule:
                    report["notes"].append(f"{key}: the hand file takes {c['name']} to be "
                                           f"{who(p) if p else 'new'}; the rule had {who(rule)}")
            else:
                p = rule
                if not p:
                    report["new" if why == NEW else "unlinked"].append((key, c["name"], why))
            if i >= drawn:
                continue
            entry["k"] = p["kind"] if p else "new"
            if p:
                entry["id"], entry["s"] = p["id"], p["slug"]
                # RE-ELECTED TO THE SEAT THEY HOLD (the owner, 7 November
                # 2026): the one member-elect a saved town's "Your rep" may
                # mark. A sitting member elected to another seat -- Jim
                # Creighton, Hillsborough 30, to the Senate's district 8 --
                # is not that seat's rep yet, and is not marked there.
                if p["kind"] == "sitting" and p["seat"] == key:
                    entry["own"] = True
                claims[p["id"]].append((key, c["name"], entry))
            row["elected"].append(entry)
        if len(row["elected"]) + row["not_final"] + row["held"] != seats:
            report["short"].append((key, seats, len(row["elected"]), row["not_final"],
                                    row["held"], True))
    # ONE PERSON, ONE SEAT. Two winners taken to one member are neither linked.
    for mid, hits in claims.items():
        if len(hits) > 1:
            for key, name, entry in hits:
                entry["k"] = "new"
                entry.pop("id", None)
                entry.pop("s", None)
                entry.pop("own", None)
                report["unlinked"].append((key, name, f"{len(hits)} winners were taken to "
                                           f"{who(people.by_id[mid])}"))
    for key in sorted(set(on_file) - set(races_in), key=race_order):
        report["short"].append((key, on_file[key]["seats"], 0, 0, 0, False))
    report["short"].sort(key=lambda x: race_order(x[0]))
    return out, report


# ---- the seats as the election left them -----------------------------------
#
# WHO HOLDS EACH SEAT FROM THE DAY AFTER ORGANIZATION DAY, BEFORE THE GENERAL
# COURT'S ROSTER SAYS SO (the owner, 25 November 2026: "I would say wait until
# December 3rd to switch to the new titles since the swearing in ceremony
# happens on the morning of December 2nd", answering whether departing members
# should read "Former Rep." and moved members show their new seat). The
# General Court's roster turns when it publishes the new House, which may be
# days after the members are sworn in; until then legislators.json is still
# the House of 2025-2026, and is left so -- the night's census counts it, and
# the committee pages and the House seat chart read it under their notes; every
# other list of who holds a seat names the members sitting now, this switch's
# rows and the new members' provisional pages (who_sat.sitting_now; the owner,
# 5 December 2026: "Switch them now"). What switches by date is each
# sitting member's own identity: a member not returning is drawn as a former
# member (their own page, the search, the Former members list), and one
# elected to another seat, or to the other chamber, with the seat they were
# elected to, exactly as the roster's turn will draw them (members.
# seat_switched, which build_site_v2 hands build_legislators).

def seat_changes(races, sitting):
    """{"leaving": {member id: their own seat's race key}, "moved": {member
    id: the race key they won}, "returning": {former member's id: the race key
    they won}}: what the election did to each sitting member, and which former
    members it sent back, by identity -- the races as members_elect() draws
    them, their "id" -- never by name.

    THE SAME RULE AS THE REQUESTS' (build_lsrs.not_returning, the owner's of 12
    November 2026). A sitting member is LEAVING where no race's winners name
    them and their own seat's race is decided (nothing not final, nothing
    held): lost, retired or ran for another office, which the record does not
    say and the rule does not need. One MOVED is among the winners of a race
    that is not their own seat's -- another district of their chamber, or the
    other chamber. Re-elected to their own seat, or in a race not decided, or
    in none the file lists: as they are. And a FORMER MEMBER ELECTED AGAIN --
    a winner the step or the owner linked to a former member's record (the
    race's "former", and its "id": the page their record is on) -- is
    RETURNING, at the seat they won (the manager's word of 25 November 2026,
    under the owner's "switch to the new titles" on 3 December: 28 of them at
    the election of 3 November 2026)."""
    won, back = {}, {}
    for key, race in (races or {}).items():
        for e in (race or {}).get("elected") or []:
            if e.get("k") == "sitting" and e.get("id"):
                won.setdefault(str(e["id"]), key)
            elif e.get("k") == "former" and e.get("id"):
                back.setdefault(str(e["id"]), key)
    leaving, moved = {}, {}
    for m in sitting or []:
        mid, seat = str(m.get("id") or ""), seat_of(m)
        if not mid:
            continue
        if mid in won:
            if seat and won[mid] != seat:
                moved[mid] = won[mid]
            continue
        race = (races or {}).get(seat) if seat else None
        if race is None or race.get("not_final") or race.get("held"):
            continue
        leaving[mid] = seat
    return {"leaving": leaving, "moved": moved, "returning": back}


def seat_switch(sitting, former, districts, collected="collected", hand_path=None, today=None,
                newest=None, roster_terms=()):
    """The seats as the newest general election left them, on `today` (the
    build's day by default), or None where the site does not switch:

      {"day": "2026-12-03", "election": "2026-11-03", "term": "2027-2028",
       "took": "2026-12-02", the day they took office (Organization Day),
       "leaving": {id: race key},
       "moved": {id: {"key": the race they won, "towns": its towns}},
       "returning": {former member's id: {"key", "towns", "party": the
                     letter the ballot printed for them}}}

    SWITCHED from the day after Organization Day (proceedings.switch_day),
    while the roster is still the House the election ended: the term the
    election ended is not among `roster_terms` (freeze_term.own_roster_terms:
    the roster installed has turned from its frozen one). From the roster's
    turn the roster itself says who sits, and nothing here moves anybody:
    while it is short of a race's winners the switch only adds the winners
    it does not hold yet (below, 19 December 2026), and then there is none.
    `newest`, the site's newest term, is the one before the election's or the
    election's own: the New term run that turns it may come before the
    General Court's roster turns, and the switch holds until the roster does,
    so no night between flips anybody back. None too before the day, for a
    site of another election's terms, and with no results on file.

    `sitting` and `former` are the roster's rows in the site's shape (an id, a
    name, a chamber, a county, a district, a slug and display_full: members.
    site_rows), matched by members_elect() under the members-elect step's own
    rules, the person's hand file applied (read_hand); `districts` is
    site/districts.json. A hand file that will not read refuses (Refused), as
    the members-elect step does: nothing is decided from it."""
    path = newest_results(collected)
    if path is None:
        return None
    results = read_results(path)
    election = datetime.date.fromisoformat(results["election"])
    term = str(results.get("term") or "")
    day = proceedings.switch_day(election.year)
    today = _day(today)
    if day is None or today < day or not term or newest not in (term_before(term), term):
        return None
    turned = term_before(term) in set(roster_terms or ())
    hand, _note = read_hand(Path(hand_path or HAND_DEFAULT), results["election"])
    races, _report = members_elect(results, sitting, former, districts, hand, today.isoformat())
    got = seat_changes(races, sitting)
    # AFTER THE ROSTER TURNS, UNTIL IT HOLDS EVERY SEAT (19 December 2026). The
    # General Court's first roster of 2027-2028 held 213 of the House's 400:
    # the members it had finished entering. The 174 new members it had not
    # (their provisional pages, build_elect_pages) fell out of every count, and
    # 13 members elected again who already had a number -- a former member
    # back, or a sitting one at another seat -- were drawn as former members on
    # their own pages. So the switch holds past the turn while some race's
    # winners outnumber the roster's members of its seat, and only to add:
    # nobody the roster holds is moved or sent away (it is the General Court's
    # word on who sits), and a winner with a number it does not hold yet sits
    # at the seat they won, as a former member elected again does before the
    # turn. Once the roster holds every winner, there is no switch.
    # And never past a seat's count: a winner goes only where the roster holds
    # fewer of the seat than the race elected. Where the two name different
    # numbers for one seat -- as they did for Merrimack 11 in December 2026,
    # where one member had two numbers and the hand file named the earlier --
    # the roster's is the one that sits, and the winner left out is said.
    if turned:
        held = Counter(seat_of(m) for m in sitting or [])
        short = [k for k, r in races.items()
                 if r and len(r.get("elected") or []) > held.get(k, 0)]
        if not short:
            return None
        back, more = {}, Counter()
        for mid, key in sorted(got["returning"].items()):
            if held.get(key, 0) + more[key] < len((races.get(key) or {}).get("elected") or []):
                back[mid] = key
                more[key] += 1
            else:
                print(f"  the seats as the election left them: {mid}, elected to {key}, is not "
                      "seated -- the roster already fills that seat, and the roster is the "
                      "General Court's word on who sits")
        got = {"leaving": {}, "moved": {}, "returning": back}
    on_file, _clash = races_on_file(districts)
    party = {str(e["id"]): str(e.get("p") or "") for r in races.values()
             for e in (r or {}).get("elected") or [] if e.get("k") == "former" and e.get("id")}
    took = proceedings.organization_day(election.year)
    return {"day": day.isoformat(), "election": results["election"], "term": term,
            "took": took.isoformat() if took else "",
            # The roster is already the term's own (above): every reader of the switch that
            # takes the roster for the term the election ended reads this first.
            "turned": turned,
            "leaving": got["leaving"],
            "moved": {mid: {"key": key, "towns": sorted((on_file.get(key) or {}).get("towns") or [])}
                      for mid, key in got["moved"].items()},
            "returning": {mid: {"key": key, "party": party.get(mid, ""),
                                "towns": sorted((on_file.get(key) or {}).get("towns") or [])}
                          for mid, key in got["returning"].items()}}


# ---- what the pages read ---------------------------------------------------

def for_pages(site):
    """site/members_elect.json as every page draws it, or None where there
    is nothing to draw.

    ONE READER, BESIDE THE ONE WRITER (the pages' pass, 16 October 2026).
    The town pages and places.json, the Officials page's tab, the legislator
    pages and the district map each draw a member-elect from this and from
    nothing else -- never from the roster -- so that no two of them can come
    to read the file differently, and none of them names the file itself.

    THE PAGES HOLD THE WINDOW TOO. The step removes the file outside the
    weeks between the election and the day after Organization Day, and
    check_site refuses one left on the night. But a page builder is also run
    on its own, by a person, on a site the step has not touched since: a file
    written on 2 December and a town page built from it on the 3rd would put
    members-elect in the page the day they retire, hidden by until_attrs and
    still there. So a file outside the window, by the step's own rule
    (window()), is not drawn, and the builder says why. The doc returned
    carries "until", the day they retire (until_of), whatever file it was
    read from, and every page reads that day from it.

    A FILE THAT WILL NOT READ STOPS THE BUILDER. The step writes it whole, so
    one that does not parse, or names no days or no races, is a fault to
    look at -- silence is not success -- and not a block to leave out."""
    p = Path(site) / OUT_NAME
    if not p.is_file():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        election = datetime.date.fromisoformat(doc["election"])
        datetime.date.fromisoformat(doc["takes_office"])
        until = until_of(doc)
        if until is None:
            raise ValueError(f"its until, {doc.get('until')!r}, is no day")
        term, races = str(doc["term"]), doc["races"]
        bad = [k for k, r in races.items()
               if not KEY_RE.match(k) or not isinstance(r, dict)
               or not isinstance(r.get("elected"), list) or not isinstance(r.get("seats"), int)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise SystemExit(f"{p.as_posix()} will not read as the members-elect ({type(e).__name__}: "
                         f"{e}): build_members_elect.py writes it whole, so this is a fault to look "
                         "at, not a block to leave out")
    if bad:
        raise SystemExit(f"{p.as_posix()} holds {len(bad)} race(s) not in the shape the step "
                         f"writes, {', '.join(map(repr, bad[:4]))}: a fault to look at, not a block "
                         "to leave out")
    try:
        meta = json.loads((Path(site) / "meta.json").read_text(encoding="utf-8"))
        terms = meta.get("terms") if isinstance(meta, dict) else None
    except (OSError, ValueError):
        terms = None
    newest = terms[0] if isinstance(terms, list) and terms else None
    why = window(build_date.today(), election, until, newest, term)
    if why:
        print(f"  members-elect: {p.as_posix()} is not drawn -- {why}")
        return None
    n = sum(len(r["elected"]) for r in races.values())
    doc["until"] = until.isoformat()
    print(f"  members-elect: drawn from {p.as_posix()}, {len(races)} races, {n} elected, "
          f"until {doc['until']}")
    return doc


# ---- the offices the hand file keeps ---------------------------------------
#
# THE OFFICES THE HAND FILE KEEPS, AND WHO HOLDS EACH ON THE BUILD'S DAY (the
# person's approval of 23 October 2026). corrections/officials.json is the
# person's file of the offices no General Court file names: the Governor and
# the Council, Congress, the Secretary of State, the Treasurer, the Attorney
# General, the department heads, the judges and the county officers. Their
# holders change at an election, or when the legislature chooses in
# December, and take office weeks later: Congress on 3 January (the
# Twentieth Amendment); the Governor and the Council in January, though the
# Constitution on this disk (Part Second, Articles 42 and 60) fixes only the
# day their votes are laid before the House and Senate, the first Wednesday
# after the first Tuesday, and no day for the oath. So the day is never
# worked out here: a record carries its successor under "elect" with the day
# they take office, the person's to enter, and from that day every page
# draws the successor as the holder. The file is edited once, when the
# result is certified, and nobody has to touch it on the day.
#
# ONE READER. The Officials page's tabs (build_pages), the town pages and
# places.json (build_town_pages), the district map (build_district_map) and
# the officers' hand entries (officers) all read the file through
# read_officials() and through nothing else, so no two pages can differ
# about who holds an office; preflight reads the code for it.

OFFICIALS = Path("corrections") / "officials.json"
# What a record says of the office, and keeps when a successor takes it. Its
# other plain fields -- the name, the party, the ways to reach them, where and
# when they were read -- are the holder's, and leave with them.
OFFICE_FIELDS = frozenset({"office", "scope", "about", "district", "title", "department"})


def _day(today):
    """`today` as a date: the build's day where it is None."""
    if today is None:
        return build_date.today()
    if isinstance(today, datetime.datetime):
        return today.date()
    if isinstance(today, datetime.date):
        return today
    return datetime.date.fromisoformat(str(today)[:10])


def _takes_office(e, where, what):
    """The day successor `e`, at `where` in the file `what`, takes office;
    SystemExit where it names nobody or no day."""
    if not isinstance(e, dict) or not str(e.get("name") or "").strip():
        raise SystemExit(f"{what}: the successor at {where} (\"elect\") names nobody. A "
                         "successor is an object with a holder's fields, a name first, and "
                         "takes_office (corrections/README.md)")
    if "elect" in e:
        raise SystemExit(f"{what}: the successor at {where}, {e['name']}, has a successor of "
                         "its own; give the record one at a time")
    raw = str(e.get("takes_office") or "")
    try:
        if DAY_RE.match(raw):
            return datetime.date.fromisoformat(raw)
    except ValueError:
        pass
    raise SystemExit(f"{what}: the successor at {where}, {e['name']}, takes office on "
                     + (repr(raw) if raw else "no day") + ": write takes_office as YYYY-MM-DD, "
                     "the day they take the office. No page is built on a guess at it")


def officials_on(doc, today=None, what=OFFICIALS.as_posix()):
    """The hand file's `doc` as it stands on `today` (the build's day by
    default): each record whose successor's day has come is the successor's.

    A RECORD'S SUCCESSOR is an object under its "elect": the fields a holder
    of that record has -- name, party, phone, phone_dc, email, official_url,
    contact_url, source, read, as the record uses them -- and takes_office,
    the day they take the office, "YYYY-MM-DD":

        "2": {"name": "A. Holder", "party": "R", "official_url": "https://...",
              "elect": {"name": "B. Successor", "party": "D",
                        "official_url": "https://...", "source": "https://...",
                        "read": "2026-11-20", "takes_office": "2027-01-07"}}

    Before that day the record is the file's, "elect" and all, and the
    Officials page's tabs say under the holder who takes the office and when
    (officials_tabs.successor). From it the record is the successor's own
    fields over what the record says of the office (OFFICE_FIELDS) and
    whatever it holds inside it; nothing of the predecessor's is carried
    over, not a phone and not an address, so a successor names every way to
    reach them, the office's own address included where the record gives
    one. A successor whose day has passed is simply the holder. Any record
    in the file may carry one.

    A successor with no name, a successor of its own, or a takes_office that
    is no day stops the builder that reads it (SystemExit): the file would
    say somebody takes an office and not who or when, and a page that
    guessed would put a name against an office on the wrong day. `doc` is
    not changed."""
    day = _day(today)

    def walk(x, where):
        if isinstance(x, list):
            return [walk(v, f"{where}[{i}]") for i, v in enumerate(x)]
        if not isinstance(x, dict):
            return x
        out = {k: walk(v, f"{where}.{k}" if where else str(k)) for k, v in x.items()
               if k != "elect"}
        if "elect" not in x:
            return out
        e = x["elect"]
        if day < _takes_office(e, where or "the top", what):
            return {**out, "elect": dict(e)}
        kept = {k: v for k, v in out.items() if k in OFFICE_FIELDS or isinstance(v, (dict, list))}
        return {**kept, **{k: v for k, v in e.items() if k != "takes_office"}}
    return walk(doc, "")


def read_officials(path=None, today=None, root=None):
    """corrections/officials.json (or `path`), as every page draws it on
    `today`: read, and officials_on() applied. THE ONE READER (above). A
    file that is not there or will not parse raises as reading it always
    did (OSError, ValueError), for the caller to decide; a successor that
    will not read stops it (officials_on). `root` reads the file of another
    tree, as the model's build does (build_entities.py, which reads it on a
    day before every successor's, so as to hold each one)."""
    p = Path(path) if path else (Path(root) / OFFICIALS if root is not None else OFFICIALS)
    return officials_on(json.loads(p.read_text(encoding="utf-8")), today, p.as_posix())


# THE FILE READ AGAIN AFTER AN ELECTION (the person's approval of 23 October
# 2026). "_checked" is the day a person last read the Governor, the Council
# and Congress against their own pages. After a general election the names
# may be stale and nothing else says so, so from a week after the vote a
# _checked dated before that week was out is a reminder -- preflight's
# _officials_rechecked, one of its REMINDERS, which on the night warns and
# never holds the site. The week is the approval's: nothing is asked of the
# person while the count is coming in, and a reading in it is not the one
# asked for.
RECHECK_AFTER = datetime.timedelta(days=7)


def last_general_election(today):
    """The latest general election before `today`, a date."""
    year = today.year - today.year % 2
    held = general_election(year)
    return held if held < today else general_election(year - 2)


def recheck_due(checked, today=None):
    """What the person is to do about the hand file's _checked (`checked`),
    or "" while nothing is due: from a week after the latest general
    election, a _checked dated before that week was out (RECHECK_AFTER), or
    none, or no day, is due a reading of the offices again; one after today
    is no reading at all."""
    day = _day(today)
    held = last_general_election(day)
    due = held + RECHECK_AFTER
    if day < due:
        return ""
    raw = str(checked or "").strip()
    try:
        when = datetime.date.fromisoformat(raw) if DAY_RE.match(raw) else None
    except ValueError:
        when = None
    if when is not None and when > day:
        return (f"{OFFICIALS.as_posix()}'s _checked is {raw}, after today: it records a "
                "reading that happened, not one planned")
    if when is not None and when >= due:
        return ""
    words = lambda d: f"{d:%B} {d.day}, {d.year}"      # noqa: E731
    return (f"the officials in {OFFICIALS.as_posix()} have not been rechecked since the general "
            f"election of {words(held)}: "
            + (f"_checked is {raw!r}" if raw else "it has no _checked")
            + f", and a reading counts from {words(due)}, a week after the vote. Read each "
            "office's page again, give "
            "each seat that changes hands its successor under \"elect\" with the day they take "
            "office (corrections/README.md says how), and set _checked to the day of that "
            "reading")


# ---- the step --------------------------------------------------------------

def remove_stale(site, why):
    """No file, and a line that says why: the pages then draw nobody."""
    dest = Path(site) / OUT_NAME
    gone = dest.exists()
    if gone:
        dest.unlink()
    print(f"members-elect: none shown -- {why}"
          + (f". Removed the {dest.as_posix()} an earlier build left." if gone else "."))


def load_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{what} ({Path(path).as_posix()}) will not read: {e}")


def say_report(report, hand_path, election):
    for title, rows in (("NOT LINKED -- settle each in " + hand_path.as_posix() + f" under "
                         f"\"{election}\" -> \"matches\" (an id, or null for a new member):",
                         report["unlinked"]),
                        ("NEW -- no sitting or former member of that name; confirm each "
                         "with null in \"matches\", or name who they are:", report["new"])):
        if rows:
            print(f"\n{title}")
            for key, name, why in rows:
                print(f"  {key:<20} {name}: {why}")
    if report["short"]:
        print("\nDO NOT ADD UP -- elected, not final and held against the seats:")
        for key, seats, n, nf, held, present in report["short"]:
            print(f"  {key:<20} {seats} seat(s): {n} elected, {nf} not final, {held} held"
                  + ("" if present else " -- not in the results"))
    if report["notes"]:
        print("\nNOTES:")
        for n in report["notes"]:
            print(f"  {n}")


def decide(a, site, hand_path):
    """(the results file, what it says, the file to write, the report), or
    None where no member-elect is shown, the reason said. Refused where an
    input cannot be used."""
    path = newest_results(a.collected)
    if path is None:
        remove_stale(site, f"no election results in {Path(a.collected).as_posix()}/ "
                           "(election_<year>.json)")
        return None
    results = read_results(path)
    election = datetime.date.fromisoformat(results["election"])
    takes_office = proceedings.organization_day(election.year)
    # They take office on Organization Day, which the pages print; they retire
    # the day after, the day the site switches to them (proceedings.switch_day).
    until = proceedings.switch_day(election.year)
    today = build_date.today()
    why = dates_why(today, election, until)
    if not why:
        meta = load_json(site / "meta.json", "the site's meta.json, which names its terms")
        terms = meta.get("terms") if isinstance(meta, dict) else None
        why = term_why(terms[0] if isinstance(terms, list) and terms else None,
                       results["term"])
    if why:
        remove_stale(site, f"{path.as_posix()}: {why}")
        return None
    notes = []
    sources_hold(results, ".", notes)
    hand, hand_note = read_hand(hand_path, results["election"])
    sitting = load_json(site / "legislators.json", "the sitting roster")
    former = load_json(site / "former.json", "the former members")
    districts = load_json(site / "districts.json", "the district table")
    races, report = members_elect(results, sitting, former, districts, hand, today.isoformat())
    report["notes"][:0] = notes + ([hand_note] if hand_note else [])
    # THE EARLIER-SURNAME DOUBT (12 November 2026): which new winners the
    # status calls "prior service not on record" (elect_status). It needs the
    # bills of 1989-1998; without that file nobody gets the doubt, and the
    # step says so.
    sp = Path(SPONSORS_DEFAULT)
    if sp.is_file():
        try:
            # The Manuals' complete rosters beside the sponsors, where on disk.
            mp = Path(MANUAL_SEATS_DEFAULT)
            manual = json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else None
            if manual is None:
                report["notes"].append(f"{mp.as_posix()} is not on disk: the doubt is read from "
                                       "the bills alone")
            earlier = earlier_names(json.loads(sp.read_text(encoding="utf-8")), manual=manual)
        except (OSError, ValueError) as e:
            raise Refused(f"{sp.as_posix()} will not read as JSON: {e}")
        report["unsure"] = earlier_service(races, earlier)
    else:
        report["unsure"] = None
        report["notes"].append(f"{sp.as_posix()} is not on disk: no new member-elect is checked "
                               "against the surnames of the bills of 1989-1998, so none is "
                               "marked \"prior service not on record\"")
    # WHAT THE PERSON SETTLED ABOUT EARLIER SERVICE, after the doubt: "none" or
    # a confirmed record (apply_prior).
    for key, name in apply_prior(races, hand.get("prior")):
        report["notes"].append(f"the hand file's prior names {name} in {key}, who is not a new "
                               "member-elect there: nothing applied")
    if report.get("unsure") is not None:
        report["unsure"] = sum(1 for r in races.values() for e in r.get("elected") or []
                               if e.get("u"))
    # A NEW PERSON'S PROVISIONAL PAGE (Alice, 7 November 2026): "e", its slug,
    # from build_elect_pages.py's list, so the Officials tab and the town
    # pages link them to it. Never "id" or "s": they have no id, and those
    # stay the roster's (the rule of 16 October).
    ep = site / "elect_pages.json"
    if ep.exists():
        own = {(p.get("race"), p.get("name")): p.get("slug")
               for p in (load_json(ep, "the new members-elect's pages") or {}).get("pages") or []}
        for key, race in races.items():
            for e in race.get("elected") or []:
                if e.get("k") == "new" and own.get((key, e.get("n"))):
                    e["e"] = own[(key, e.get("n"))]
    doc = {"election": results["election"], "takes_office": takes_office.isoformat(),
           "until": until.isoformat(), "term": results["term"],
           "sources": [s.get("url") for s in results.get("_source") or [] if s.get("url")],
           "races": races}
    # NO ADDRESS IS SAID (23 October 2026): parse_sos_results wrote no url
    # until it took --url, and a file with none publishes no address for the
    # results and an Officials tab citing the count unlinked, with nothing
    # to say so.
    if not doc["sources"]:
        report["notes"].append(f"{path.as_posix()} names no address for the results (each "
                               "_source's url): the file names none, and the Officials tab cites "
                               "the Secretary of State's count unlinked. Run "
                               "src/parse/parse_sos_results.py again with --url")
    return path, results, doc, report


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--site", default="site")
    ap.add_argument("--collected", default="collected")
    ap.add_argument("--hand", default=str(HAND_DEFAULT))
    a = ap.parse_args()
    site, hand_path = Path(a.site), Path(a.hand)
    # A REFUSAL IS SAID ON STDERR (the review of 16 October 2026): build_all
    # prints a failed step's last line of stderr and keeps its stderr in
    # build.json, so a refusal said only on stdout stopped the night with "no
    # error text". And whatever stops the step, foreseen or not, first
    # removes the file the last build left: a step that cannot decide must
    # not leave last night's members-elect on the pages.
    dest = site / OUT_NAME
    try:
        got = decide(a, site, hand_path)
        if got is None:
            return 0
        path, results, doc, report = got
        tmp = dest.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                       encoding="utf-8")
        os.replace(tmp, dest)
    except Refused as e:
        remove_stale(site, "nothing could be decided")
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    except Exception:
        remove_stale(site, "the step failed before it could write")
        raise
    races = doc["races"]
    say_report(report, hand_path, results["election"])
    # The summary comes last, where build_all's tail of a step that passed
    # shows it.
    seats = sum(r["seats"] for r in races.values())
    elected = [e for r in races.values() for e in r["elected"]]
    kinds = Counter(e["k"] for e in elected)
    print(f"\nmembers-elect: {path.as_posix()}, the general election of {results['election']} "
          f"for {results['term']}")
    print(f"  {len(races)} races, {seats} seats: {len(elected)} elected ({kinds['sitting']} "
          f"sitting, {kinds['former']} returning, {kinds['new']} drawn unlinked), "
          f"{sum(r['not_final'] for r in races.values())} not final, "
          f"{sum(r['held'] for r in races.values())} held")
    if report.get("unsure"):
        print(f"  {report['unsure']} new members-elect share a surname, chamber and county with "
              "a sponsor of 1989-1998: shown as prior service not on record, never as returning")
    if report["pending"]:
        print(f"  NOT FINAL YET: {report['pending']}")
    print(f"  wrote {dest.as_posix()}; it is shown until {doc['until']}, the day after "
          f"Organization Day ({doc['takes_office']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
