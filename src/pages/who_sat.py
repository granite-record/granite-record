#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-29.13
"""
Whom the record has in a chamber in a term, and the one member a name can mean.

    import who_sat as WS
    m = WS.Members(site)               # the members' rows the site data step wrote
    m.on_record(floor_record, today)   # the floor record's ballots and seats, and the day
    m.term = "2015-2016"               # the term a name is asked in
    m.slug("H", "Patrick Long")        # a session day's name -> a member's page, or None
    m.mover("H", "P. Long")            # a docket's mover -> (page, surname), or None
    WS.load("data/who_sat")            # for a step before the site data's: a lookup a term,
                                       # .of("2015-2016"), over build_who_sat.py's record
    WS.sitting_now(site)               # the members sitting now, as every list of who holds
                                       # a seat draws them (WHO SITS NOW)
    WS.sitting_ids(site)               # their member ids, of those the General Court has
                                       # numbered: whom people.json and the model say sit

ONE RULE, TWO READERS (29 November 2026). A session day links the members its
journal names (build_session_pages, since 27 November 2026), and a bill's
history spells out the mover of a floor motion (narrative.expand_mover). Both
ask this whom the record has in that chamber in that term. Until then the
histories spelled out every term's movers from the roster of the day, so
"Rep. Butler" of 2013-2020 was Rep. Billie Butler, whose record begins in
2025, and not Rep. Edward Butler, who sat then. The rule is the session
pages' as it stood, moved here whole; what it reads a member as having sat
by is the class's own account (Members). Of the histories' movers a member
on the run's roster is spelled out by the given names it holds and one who
has since left by the name their own page prints (page_name), where that
keeps the link the bill page gives the docket's words (other_given), and the
rest are left as the docket wrote them.

WHAT IT READS. site/legislators.json and site/former.json, the members' rows
build_site_v2 writes; site/seat_switch.json while the site switches by date
(read_switch), and then the new members' provisional pages
(site/elect_pages.json, build_elect_pages's: new_members), which the lists of
who sits now read (sitting_now) and which it writes for the pages' scripts
(site/sitting.json: write_sitting); generated/careers.json, each number's
chambers term by term; the floor record's ballots and seats
(data/floor_record.json, the same step's); and, for a day before 1999, the
Manual's seat lists (generated/manual_seats.json, through past_roster). The
session pages run after the site data step and read what it has just written.
The histories run before it (build_site_v2 reads them), so build_who_sat.py
works the same rows and ballots out first, by that step's own functions over
the same inputs, and writes what is read of them here, a file a term
(data/who_sat/<term>.json: load).
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import collections
import json
import re

import build_date
import house_seats as HS
import names as NM
import proceedings
import spellings
import state_settings as ST
import terms as TM


# The chambers a member is filed under, by the letter the record gives them.
CHAMBERS = ("H", "S")

# Every form of a party the state's one table of parties knows, lower case, to its letter;
# each form begins with its letter, so a form it does not know falls back to the same answer.
PARTY_LETTER = ST.party_lookup()


def party_letter(p):
    """"Republican" (the sitting roster) and "R" (a former member's) alike."""
    s = (p or "").strip()
    return PARTY_LETTER.get(s.lower(), s[:1].upper())


def _careers():
    """generated/careers.json, {member id: {"by_term": {term: {"chambers"}}}},
    or {} where it is not here. The roster numbers a member by PersonID
    (legislators.json: Abbas is 10607) and careers.json by employee number
    (218760, 408908), so each record is keyed by its person_id as well as by
    each of its employee numbers: keyed by employee number alone, the dry run
    of 3b43bf7 matched no one and still left Rosenwald and Abbas as words."""
    # NOT SILENT (the review of 6 November 2026): without it a member who
    # changed chamber counts in one chamber only, and the other chamber's
    # days go to a namesake, as on the 44 days of dry run 181.
    p = Path("generated/careers.json")
    if not p.is_file():
        print(f"  WARNING: {p} is not here: a member who changed chamber is matched on session "
              "days in one chamber only")
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"  WARNING: {p} will not read ({e}): a member who changed chamber is matched on "
              "session days in one chamber only")
        return {}
    out = {}
    for k, v in raw.items():
        for i in [k, v.get("person_id")] + list(v.get("employee_nos") or []):
            if not i:
                continue
            out.setdefault(str(i), v)
    return out


def _chamber_terms(careers, ids):
    """{chamber: {terms}} a member sat in, from careers.json's records
    (_careers) under each of `ids`, the numbers one page stands for. A member
    who moved between the chambers is one record there where the register of
    person numbers joins their numbers, and a record under each where it does
    not yet (build_careers.py, since 27 November 2026; until then the file
    joined on a name, and left most movers as two records: the deep walk of
    6 November 2026). So every number is asked, and a record reached by two
    numbers counts once."""
    out, seen = collections.defaultdict(set), set()
    for i in ids:
        rec = careers.get(str(i))
        if not rec or id(rec) in seen:
            continue
        seen.add(id(rec))
        for t, x in (rec.get("by_term") or {}).items():
            for c in x.get("chambers") or []:
                if c in ("H", "S"):
                    out[c].add(t)
    return dict(out)


# THE SEATS AS THE ELECTION LEFT THEM, from the day after Organization Day until the
# roster turns: site/seat_switch.json, which members.build_legislators writes and
# build_legislator_pages, the search (build_indexes), the requests (build_lsrs,
# build_request_pages), Members and the lists of who sits now (sitting_now), below, read
# through read_switch and nothing else.
# members.py's until 29 November 2026, which imports both back: a bill's history reads
# it too (Members), from narrative.py, which may not import members.py, since
# members.py's own imports reach narrative.py (parts, plain_action).
SEAT_SWITCH = "seat_switch.json"


def read_switch(site):
    """{"leaving": {id: row}, "moved": {id: row}, "returning": {id: row}, "day",
    "term"} from site/seat_switch.json (SEAT_SWITCH), the rows as
    build_legislators wrote them -- a leaving member's as former.json would have
    it, a moved member's and a returning one's as legislators.json will -- or
    each {} where there is no file: before the day after Organization Day, and
    once the roster has turned. A file that will not read stops the reader:
    the step writes it whole."""
    p = Path(site) / SEAT_SWITCH
    if not p.is_file():
        return switch_rows({})
    try:
        return switch_rows(json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise SystemExit(f"{p.as_posix()} will not read ({type(e).__name__}: {e}): "
                         "build_site_v2 writes it whole, so this is a fault to look at")


def switch_rows(doc):
    """read_switch's answer of a switch's document, {"leaving", "moved", "returning": [row],
    "day", "term", "election"}: the three by member id. Each empty, and the term and the
    election None, for {}."""
    return {**{k: {str(r["id"]): r for r in doc.get(k) or []}
               for k in ("leaving", "moved", "returning")},
            "day": doc.get("day"), "term": doc.get("term"), "election": doc.get("election"),
            "turned": bool(doc.get("turned"))}


def _switch(site):
    """The seats as the newest general election left them, read_switch's
    answer for `site`: {"term", "leaving", "moved", "returning", ...}, each of
    the three {member id: row}; its "term" None, and the three empty, where the
    site does not switch by date -- before the day after Organization Day, and
    once the roster has turned. Read through that one reader, which
    members.py imports back under its own name."""
    return read_switch(site)


# WHO SITS NOW (5 December 2026; the owner's answer to "Who sits: town pages and lists still
# show the 2025-2026 members": "Switch them now"). From the day after Organization Day until the
# roster turns, every list of who holds a seat names the members sitting now, as the members'
# own pages and the search already did: each town's page and places.json (build_town_pages),
# the district map (build_district_map), the directory (build_indexes), the Officials page's
# Legislators tab, its overview's counts and the county conventions (build_pages), the Votes
# page's member picker, legislators.csv and people.json's "sitting" (build_exports), the
# Learn pages' counts of the members seated, vacant and with an email (build_civics), and the
# people model's "sits_now" (build_entities), of which people.json's is a view. Each reads them
# here (sitting_now, or sitting_ids for their ids) and nowhere else: the roster as the switch
# leaves it, and each new member from their provisional page. site/legislators.json stays the
# General Court's roster, which the night's census counts; and the committee pages and the
# House seat chart stay on it under their notes (the owner's answers of 2 December). Outside
# those weeks the lists are the roster's rows, as they are.
ELECT_PAGES = "elect_pages.json"
# The same members for the two scripts that draw them in a reader's browser -- the Legislators
# tab's By county view and search box (build_pages.legfind.js) and the Votes page's member
# picker (app.js) -- with the members not returning beside them (write_sitting). Written only
# while the site switches, and named by the page that reads it (its data-members), so that
# outside those weeks the scripts read legislators.json as before and no page asks for a file
# that is not there.
SITTING = "sitting.json"
# The roster's word for a party a ballot prints as a letter: "D" is "Democrat".
PARTY_WORDS = ST.party_words("name")


def roster_name(printed):
    """A name as the results print it, given names first, the way the roster writes one,
    surname first: "Bob McLean" is "McLean, Bob", "Paula Mahon d'Entremont" "d'Entremont, Paula
    Mahon", "William Lawrence, Jr." "Lawrence, William, Jr." -- the last word the surname, a Jr.
    or the like (without_suffix) kept at the end. For a surname of two words, which a ballot
    does not mark, it is a guess ("Charlene Bangs Pedersen" is "Pedersen, Charlene Bangs"): it
    orders a list and is shown nowhere, every label being the name as printed (page_row)."""
    s = " ".join(str(printed or "").split())
    bare = without_suffix(s)
    words, sfx = bare.split(), s[len(bare):].strip(" ,")
    if len(words) < 2:
        return s
    return f"{words[-1]}, {' '.join(words[:-1])}" + (f", {sfx}" if sfx else "")


def page_row(p, election="", took=""):
    """A new member's row, from their provisional page's entry in site/elect_pages.json (`p`),
    in the roster's shape as far as the record goes: the page's address, the chamber, county,
    district and towns; the party as the ballot printed it, in the roster's word where it is
    one party ("D" is "Democrat") and as printed where it is more ("I/D"), whose chip is then
    the neutral one (party_code "X", as the members-elect blocks draw a cross-nomination); and
    the labels the search gives them (build_indexes.elect_rows), the name as printed: "Rep. Bob
    McLean (D - Belk 6)". No id, email or committee: none is published until the General Court's
    roster has them, nor a floor seat but by its members page (new_members, house_seats). "took"
    is the election and the day they took office
    (`election`, `took`: the file's own), as a returning member's row has it."""
    ch = "S" if p.get("chamber") == "S" else "H"
    hon = "Sen." if ch == "S" else "Rep."
    name = " ".join(str(p.get("name") or "").split())
    party = str(p.get("party") or "").strip()
    county = str(p.get("county") or "").strip() if ch == "H" else ""
    district = str(p.get("district") or "").strip()
    # The seat as a label writes it ("Belk 6", "SD2"): parts.district_tag's rule over the
    # state's county table, written here because parts.py's imports come back round to this
    # module (narrative.py), and an import of it would tie the builders into one cycle.
    # preflight holds the two to one answer (_who_sits_now).
    abbr = ST.COUNTY_ABBR_LOWER.get(county.lower(), "")
    d = (district.lstrip("0") or district) if district.isdigit() else district
    tag = "" if not d else f"SD{d}" if ch == "S" else f"{abbr} {d}" if abbr else ""
    seat = " - ".join(x for x in (party, tag) if x)
    full = f"{hon} {name}" + (f" ({seat})" if seat else "")
    return {"id": "", "slug": p["slug"], "name": roster_name(name), "chamber": ch,
            "party": PARTY_WORDS.get(party, party), "party_code": party if len(party) == 1 else "X",
            "county": county, "county_abbr": abbr,
            "district": district, "label": full, "display_plain": f"{hon} {name}",
            "display": f"{hon} {name}" + (f" ({party})" if party else ""), "display_full": full,
            "district_label": tag, "sort": roster_name(name).lower(),
            "towns": list(p.get("towns") or []), "email": "", "committees": [],
            "title": "Senator" if ch == "S" else "Representative", "seat": "", "url": None,
            "took": {"election": election, "day": took, "key": p.get("race") or ""}}


def seated(legs, switch, pages=()):
    """The members sitting now, as every list of who holds a seat draws them (WHO SITS NOW):
    the roster's rows (`legs`, site/legislators.json's) as the switch (`switch`, read_switch's
    answer) leaves them -- not a member who is not returning; one elected to another seat, or
    to the other chamber, at the seat they won, by the switch's own row; a former member
    elected again at the seat they won, by its row -- and each new member (`pages`, page_row's
    rows), one whose page is already among them left out. In the roster's order, by its name
    ("McLean, Bob"). Where the switch holds nobody -- before the day after Organization Day, and
    once the roster has turned -- the roster's rows themselves, as they are."""
    if not TM.is_key(switch.get("term")):
        return list(legs)
    gone, moved, back = (switch.get(k) or {} for k in ("leaving", "moved", "returning"))
    rows = [moved.get(str(m.get("id") or ""), m) for m in legs
            if str(m.get("id") or "") not in gone]
    have = {str(m.get("id") or "") for m in rows}
    rows += [r for i, r in back.items() if str(i) not in have and str(i) not in gone]
    pages_on = {m.get("slug") for m in rows}
    rows += [r for r in pages if r.get("slug") and r["slug"] not in pages_on]
    return sorted(rows, key=lambda m: str(m.get("name") or ""))


def new_members(site, switch):
    """page_row's rows for the provisional pages in site/elect_pages.json (ELECT_PAGES) of the
    election `switch` (read_switch's answer) was made by. None, which is said, where the file
    is not here or is another election's: every list would then be short of the new members.
    A file that will not read stops the reader, as read_switch's does: its step writes it
    whole."""
    p = Path(site) / ELECT_PAGES
    if not p.is_file():
        print(f"  WARNING: {p.as_posix()} is not here: the lists of who sits name no new member")
        return []
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        if str(doc.get("election") or "") != str(switch.get("election") or ""):
            print(f"  WARNING: {p.as_posix()} is the {doc.get('election')} election's and the seats "
                  f"switch by the {switch.get('election')} election's: the lists of who sits name no "
                  "new member")
            return []
        page = HS.in_force()
        rows = [page_row(x, doc.get("election") or "", doc.get("takes_office") or "")
                for x in doc.get("pages") or [] if x.get("slug") and x.get("name")]
        return [dict(r, seat=HS.seat_of(r, page)) for r in rows]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise SystemExit(f"{p.as_posix()} will not read ({type(e).__name__}: {e}): "
                         "build_elect_pages writes it whole, so this is a fault to look at")


def sitting_now(site):
    """seated's answer over the site's own files: site/legislators.json, the switch
    (read_switch) and, while it switches, the new members' provisional pages (new_members).
    The roster's rows, as they are, where the site does not switch by date."""
    site = Path(site)
    legs = json.loads((site / "legislators.json").read_text(encoding="utf-8"))
    legs = list(legs.values()) if isinstance(legs, dict) else legs
    sw = read_switch(site)
    if not TM.is_key(sw.get("term")):
        return legs
    return seated(legs, sw, new_members(site, sw))


def sitting_ids(site):
    """The member ids of the members sitting now, sitting_now's rows that have one: seated's over
    site/legislators.json and the switch (read_switch), which are the roster's own ids where the
    site does not switch by date. A new member has none until the General Court numbers them, so
    their provisional pages are not read. Empty where the site has no roster. Whether a person
    sits now, in people.json (build_exports.people_join) and in the people model
    (build_entities), is read here."""
    site = Path(site)
    if not (site / "legislators.json").is_file():
        return set()
    legs = json.loads((site / "legislators.json").read_text(encoding="utf-8"))
    legs = list(legs.values()) if isinstance(legs, dict) else legs
    return {str(m.get("id")) for m in seated(legs, read_switch(site)) if str(m.get("id") or "")}


def write_sitting(site):
    """site/sitting.json (SITTING) while the site switches by date: {"day", "term", "members":
    sitting_now's rows, "left": the rows of the members not returning, as read_switch has them},
    which the Legislators tab's and the Votes page's scripts read where their page names it; and
    no file at any other time, one a night before left taken out, since site/ is never emptied.
    Returns the file's name where it is written, and "" where it is not."""
    site = Path(site)
    p = site / SITTING
    sw = read_switch(site)
    if not TM.is_key(sw.get("term")):
        if p.exists():
            p.unlink()
            print(f"  {p.as_posix()}: removed -- the site no longer switches by date")
        return ""
    rows = sitting_now(site)
    p.write_text(json.dumps({"day": sw.get("day"), "term": sw.get("term"), "members": rows,
                             "left": list((sw.get("leaving") or {}).values())},
                            separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    return SITTING


# The two files of members' rows the site data step writes, and the list of a term's record
# (build_who_sat.py) that holds the rows of each.
ROW_FILES = (("legislators.json", "sitting"), ("former.json", "former"))


def _rows(site, record):
    """[(the file's name, its rows)], sitting members first: the two files in `site`, one that
    is not there or will not read left out; or, where a term's record is given, its two
    lists."""
    if record is not None:
        return [(f, record.get(k) or []) for f, k in ROW_FILES]
    out = []
    for f, _k in ROW_FILES:
        p = Path(site) / f
        if not p.exists():
            continue
        try:
            out.append((f, json.loads(p.read_text(encoding="utf-8"))))
        except (ValueError, OSError):
            continue
    return out


# A word of a name: its letters, so "J.R." is j and r, "Anne-Marie" anne and marie.
_WORD = re.compile(r"[^\W\d_]+")
# A Jr. or the like at the end of a name as it is printed (names.SUFFIXES).
_SUFFIX_END = re.compile(r",?\s+(?:" + "|".join(sorted(NM.SUFFIXES, key=lambda s: (-len(s), s)))
                         + r")\.?$", re.I)


def without_suffix(name):
    """A name as it is printed, without a Jr. or the like at its end: "Alexander Jr." is
    "Alexander", as the bill page reads a mover (sponsors.MOVER_SUFFIX). The docket prints it
    for members whose row and ballots carry none: Rep. Joe Alexander."""
    return _SUFFIX_END.sub("", name or "")


def bare_name(label):
    """A member's label with neither its honorific nor the seat in brackets at its end: "Former
    Rep. Edward Butler (D - Carr 7)" is "Edward Butler"."""
    bare = re.sub(r"\s*\([^()]*\)\s*$", "", label or "")
    return re.sub(r"^(?:Former\s+)?(?:Rep|Sen)\.\s+", "", bare).strip()


def _seat_lists():
    """(terms, {(term, chamber): {surname's last word: [name, ...]}}): the terms
    before the roll calls begin, 1989 to 1998 (past_roster.PRE_TERMS), and
    who the Manual for the General Court seats in each chamber at the start
    of each (generated/manual_seats.json, through past_roster's own reader),
    each name as its words, lower-cased, a Jr. or Sr. dropped. Those lists
    are the only record on this disk of everyone who sat in those years; a
    seat that changed hands in mid-term is not in them. No lists where the
    file is not here, which is said. Imported where it is asked, as _switch
    is."""
    import past_roster as PR
    table = PR.seat_table()
    out = {}
    if table is None:
        print(f"  WARNING: {PR.SEAT_TABLE.as_posix()} is not here: on a session day before 1999 a "
              "surname is given to the one member on file without knowing who else sat")
    for term in PR.PRE_TERMS:
        for ch, r in PR._manual_rows(table, term):
            words = [w for w in _WORD.findall(str(r.get("name") or "").lower())
                     if w not in NM.SUFFIXES]
            if len(words) > 1:
                out.setdefault((term, ch), {}).setdefault(words[-1], []).append(words)
    return frozenset(PR.PRE_TERMS), out


def seat_of(held, numbers, body):
    """The seat `held` ({member number: label}, one term's) gives the first of
    `numbers` that has one in the day's chamber -- a House day names the
    House seat -- and none where only the other chamber's is known. Sen.
    David Boutin moved from the House to the Senate in 2010: the term's
    bills print no Senate seat for him, and a Senate day of April 2010 once
    named him "Rep. David Boutin (R - Merr 9)", his House seat of that term
    (the lens of 5 November 2026). He is "Sen. David Boutin" there now."""
    hon = "Sen." if body == "S" else "Rep."
    got = [held[i] for i in dict.fromkeys(numbers) if i and held.get(i)]
    return next((x for x in got if x.startswith(hon + " ")), "")


class Members:
    """Names to pages, and only where the name can mean one person.

    A WRONG LINK IS WORSE THAN NO LINK. 304 surnames are shared by more than
    one person across the 2,191 with pages, so a surname alone is matched only
    where the chamber has exactly one. The journal solves this itself when it
    matters -- it prints the first name when two sitting members share a
    surname -- so "Peter Schmidt" resolves where "Schmidt" cannot, which is
    the convention this follows rather than a rule invented here.

    ONLY THE MEMBERS WHO SERVED THAT TERM COUNT (the person, 9 October 2026,
    of the House's 19 August 2026 excused list). Gary Daniels, Ron Dunn,
    Kimberly Rice and Len Turcotte were left unlinked because a former member
    who left years ago shares each surname -- Eric Daniels, J. Timothy Dunn,
    three former Rices, Alan and Alisson Turcotte -- and nobody who had left
    could have been excused that day. A member counts in a chamber only in
    the terms the record has them in it (sat). Two members serving the same
    term with one surname still leave the name unlinked, as before. `term` is
    set for each day before it is drawn.

    A SITTING MEMBER DOES NOT COUNT IN EVERY TERM (27 November 2026). Until
    then anyone on today's roster counted in their chamber on every day there
    is. Rep. Patrick Long of Hillsborough 26, whose first vote is of 8
    January 2025, was the one "Patrick Long" the House pages knew, and took
    that name on nine session days from 6 February 2013 to 30 June 2020,
    where it is the Rep. Patrick Long who sat in the House from 2007 to 2024,
    now Sen. Pat Long, who led the Pledge of Allegiance on the first of them.
    And any first-term member took a bare surname in the years before they
    sat, wherever no one else of the name was on file: "Rep. Rice" of 1998
    went to Rep. Kimberly Rice, who has no ballot before the term of
    2015-2016. A member is serving in a chamber in a term (sat) where:

      the record has them there   a ballot of the term cast in that chamber
          under one of the numbers their page stands for (the floor record's
          ballots, written by the same build from every roll call);
          careers.json's terms by chamber; a former member's own served
          terms; and, for a sitting member, the terms before the roll calls
          begin in 1999 that the sponsor record or the Manual for the General
          Court seats them in (the row's past_terms);
      or the roster seats them    a sitting member in their own chamber, in
          the roster's own term and in no other (roster_term): a member
          seated with no ballot yet, by a special election or on Organization
          Day, is there by the roster alone;
      or the election did         from the day after Organization Day until
          the roster turns (members.read_switch) the roster is still the
          House the election ended, so it speaks for that term; in the term
          the election elected a member counts as the election left them
          (elected): not one who is not returning, a member elected to the
          other chamber there and not where they sat, a former member elected
          again where they won. A new member has no page until the General
          Court numbers them, and no name is theirs. One the election moved
          or sent back is named there by the seat they won (label, won).

    A member who moved chamber within a term counts in both that term, each by
    the ballots under its own number; a former member who came back after a
    gap counts in the terms they sat and not in the gap.

    AND ONE PAGE OF A SURNAME IS NOT ALWAYS ITS ONLY MEMBER. From 1999
    everyone who has cast a recorded vote has a page, and two who share a
    surname are two pages: the name links neither, unless it is one's name in
    full, on their row or on their ballots of the term (by_ballot). Before
    1999 most members have no page, and the surname is given to the one page
    there is only where the Manual's seat list of the term and the first name
    printed leave nobody else it could mean (theirs).
    """

    def __init__(self, site=None, record=None):
        """Over the members' rows the site data step wrote in `site`, or over one term's
        record of them (`record`, a file build_who_sat.py wrote)."""
        self.by_last = collections.defaultdict(list)
        # A FULL NAME IS NOT ALWAYS ONE PERSON EITHER: the sitting Mark Pearson
        # (Rock 34) and the Mark Pearson of 2007-2008 (Rock 4) share one, and
        # the former member, loaded second, took every "Rep. Mark Pearson" on
        # 38 House session days, 2026's among them -- a wrong link. Full names
        # are matched among the members serving the term, as surnames are.
        self.by_full = collections.defaultdict(list)
        self.term = ""
        # THE SEAT HELD AT THE TIME (labels-use-the-seat-held-at-the-time):
        # {term: {member id: label}}, the seat the term's bills print, else
        # the ballots' in the member's last term (floor_record's seats,
        # build_site_v2.term_seats), and the term of the build's day
        # (current). Set by main(); label() reads them. And who voted in each
        # term as their ballots label them (floor_record's ballots), which
        # sat() reads for who was there and by_ballot links a name among.
        self.seats, self.current, self.ballots = {}, "", {}
        # THE SEATS AS THE ELECTION LEFT THEM, while the site switches by date
        # (_switch): the term the election elected, {page: chamber} for each
        # member it seats in that term, and {page: label} at the seat won for
        # each it moved or sent back. "" and {} at any other time.
        self.switch_term, self.elected, self.won = "", {}, {}
        # And whether the roster had already turned when the switch was made
        # (build_members_elect.seat_switch's "turned", 19 December 2026): then
        # the roster is the switch's own term's, and only adds to it.
        self.switch_turned = False
        # The names left as words, (chamber, name) -> times, said at the end
        # of the run so a name that should have linked can be found.
        self.unmatched = collections.Counter()
        # A NAME THE RECORD MISSPELLS ("Rep. Poloszaj" for Rep. Tom Ploszaj,
        # HB 1689), put right by a person in member_corrections.json's
        # spellings (spellings.py) and looked up as the roster spells it.
        self.spellings = spellings.load()
        self.respelled = collections.Counter()
        # Each member by their id and by their page, with the party and the
        # label their record gives: a session day's term file counts the
        # excused by party and names who presided (day_record).
        self.by_id, self.by_slug = {}, {}
        # Every number a page stands for (its row's member_ids): a mover's
        # page is kept under the later chamber's number, and the ballots of
        # the earlier terms are filed under the earlier one.
        self.by_number = {}
        # Which (page, chamber) are on file, so that none is filed twice.
        self._filed = set()
        # Each page's member's given names as their row holds them, in words
        # ("Wallner, Mary Jane": mary, jane; "Hoell, J.R.": j, r; a Jr. is none:
        # "Christie, Andrew, Jr." is andrew, "Barnes, Jr., John" john), for a
        # name printed with a first name or an initial (fits, by_ballot).
        self.given = {}
        # And each page's member as the page's links read a name in full: the
        # first given name of their row and the surname ("Cushing, Robert
        # Renny": robert cushing), for page_name.
        self.read_as = {}
        # The terms before the roll calls begin and the Manual's seat list of
        # each (_seat_lists), read when a day of those years first asks.
        self._early = None
        served = []
        careers = _careers()
        for f, rows in _rows(site, record):
            for r in rows:
                slug, name = r.get("slug"), (r.get("name") or "")
                ch = (r.get("chamber") or "").strip().upper()
                if slug:
                    info = {"id": str(r.get("id") or ""), "slug": slug,
                            "label": r.get("display_full") or r.get("label") or "",
                            "party": party_letter(r.get("party") or r.get("party_code")),
                            "sitting": f == "legislators.json", "chamber": ch}
                    info["ids"] = ([str(x) for x in r.get("member_ids") or [] if x]
                                   or [info["id"]])
                    self.by_slug.setdefault(slug, info)
                    if info["id"]:
                        self.by_id.setdefault(info["id"], info)
                    for x in info["ids"]:
                        if x:
                            self.by_number.setdefault(x, info)
                if not slug or "," not in name:
                    continue
                last, first = (x.strip() for x in name.split(",", 1))
                # EVERY NUMBER THE PAGE STANDS FOR (the deep walk of 6
                # November 2026). A former member who sat in both chambers has
                # one page, under one chamber, and its served.terms are both
                # chambers' years: filed by those under its own chamber alone,
                # Frederick King's House years of 2003-2008 counted nowhere in
                # the House, and every "Rep. King" of them went to Seth King, a
                # sitting member, the only King left (Levesque, Bradley and
                # Fraser the same, 44 days). Its own chamber counts its own
                # terms, and the other chamber its, from careers.json read
                # under each of its numbers (_chamber_terms, below).
                ids = list(dict.fromkeys([str(r.get("id") or ""),
                                          *[str(x) for x in r.get("member_ids") or [] if x]]))
                past = {}
                if f == "former.json":
                    terms = set((r.get("served") or {}).get("terms") or [])
                    if len(ids) > 1:
                        terms = _chamber_terms(careers, ids).get(ch) or terms
                else:
                    # A SITTING MEMBER'S OWN CHAMBER, BY THE RECORD (27 November
                    # 2026): the terms careers.json gives them in it, where
                    # this was every term there is. The roster's own term and
                    # the term's ballots are sat()'s to add, asked on the day.
                    terms = _chamber_terms(careers, ids).get(ch) or set()
                    # AND BEFORE THE ROLL CALLS BEGIN, the 1989-1998 terms the
                    # sponsor record or the Manual seats them in, by chamber,
                    # as their own page's On Record line gives them (the row's
                    # past_terms): a sitting member was matched on every day
                    # of those years, and is now only in these. A FORMER
                    # MEMBER IS MATCHED ON NO DAY BEFORE 1999, as before: most
                    # of each House of those years has no page at all (three
                    # of the four Smiths of 1993-1994), so to look a name up
                    # among the few who have one would be to guess.
                    if isinstance(r.get("past_terms"), dict):
                        past = {c: set(ts or ()) for c, ts in r["past_terms"].items()
                                if c in CHAMBERS}
                terms = set(terms) | past.get(ch, set())
                # "Peter Schmidt" where the record holds "Schmidt, Peter E."
                bare = first.split()[0] if first.split() else ""
                self.given.setdefault(slug, [w for w in _WORD.findall(first.lower())
                                             if w not in NM.SUFFIXES])
                self.read_as.setdefault(slug, f"{bare} {last}".lower())
                self._file(ch, slug, last, first, bare, terms)
                served.append((ids, slug, ch, last, first, bare, past))
        # THE OTHER CHAMBER, IN THE TERMS THEY SAT IN IT (the dry run of
        # e82bd06: "H Rosenwald (177)", "H Abbas (149)" and "H McConkey (58)"
        # among the House speakers left as words). A member is filed under the
        # chamber of their own row, so Sen. Cindy Rosenwald's fourteen House
        # years were matched against no one. careers.json says which chamber
        # each member sat in, term by term; a member is filed under each other
        # chamber for those terms only, so the term rule above still decides.
        # Under every number the page stands for, not its own alone.
        for ids, slug, ch, last, first, bare, past in served:
            other = {c: set(t) for c, t in _chamber_terms(careers, ids).items() if c != ch}
            for c, ts in past.items():
                if c != ch:
                    other.setdefault(c, set()).update(ts)
            for c, terms in other.items():
                self._file(c, slug, last, first, bare, terms)
        # AND THE ELECTION'S WINNERS, IN THE TERM IT ELECTED, while the site
        # switches by date (the class's words): {page: chamber}, each on file
        # under that chamber too, with no term of the record's -- a
        # representative elected senator is no senator of any term before.
        sw = _switch(site) if record is None else switch_rows(record.get("switch") or {})
        if TM.is_key(sw.get("term")):
            self.switch_term = sw["term"]
            self.switch_turned = bool(sw.get("turned"))
            gone = sw.get("leaving") or {}
            for slug, info in self.by_slug.items():
                if info["sitting"] and info["id"] not in gone:
                    self.elected[slug] = info["chamber"]
            # One it moved, or a former member it sent back: at the seat they
            # won, by the switch's own row (members.seat_switched), which is
            # theirs as the roster will have it.
            for mid, row in [*(sw.get("moved") or {}).items(),
                             *(sw.get("returning") or {}).items()]:
                page = self.by_id.get(str(mid))
                c = str(row.get("chamber") or "").strip().upper()
                if not page or c not in CHAMBERS or page["id"] in gone:
                    continue
                self.elected[page["slug"]] = c
                self.won[page["slug"]] = row.get("display_full") or row.get("label") or ""
            names = {slug: (last, first, bare) for _i, slug, _c, last, first, bare, _p in served}
            for slug, c in self.elected.items():
                if c in CHAMBERS and slug in names and (slug, c) not in self._filed:
                    self._file(c, slug, *names[slug], set())

    def _file(self, chamber, slug, last, first, bare, terms):
        """File a page under a chamber by its member's surname and full name,
        with the terms the record has them in that chamber."""
        self._filed.add((slug, chamber))
        self.by_last[(chamber, last.lower())].append((slug, terms))
        self.by_full[(chamber, f"{first} {last}".lower())].append((slug, terms))
        if bare and bare != first:
            self.by_full[(chamber, f"{bare} {last}".lower())].append((slug, terms))

    # A name without a Jr. or the like at its end (without_suffix), for a history.
    bare = staticmethod(without_suffix)

    def of(self, term):
        """This lookup, asked of `term` (Terms.of hands the histories each term's own)."""
        self.term = term
        return self

    @property
    def roster_term(self):
        """The term the roster describes: the build's day's (current), but
        while the site switches by date, when the roster is still the House
        the election ended, the term before the one it elected; and the term
        it elected where the switch was made after the roster turned
        (switch_turned), when it only adds the winners the roster lacks."""
        if self.switch_term and self.switch_turned:
            return self.switch_term
        return TM.previous_key(self.switch_term) if self.switch_term else self.current

    def voted(self):
        """{member number: label}: everyone whose ballots the floor record
        holds for the day's term, as their ballots label them (its ballots;
        its seats where a run has none). {} for a term it has no roll call
        of: every term before 1999."""
        return (self.ballots or self.seats).get(self.term) or {}

    @property
    def early(self):
        """_seat_lists' answer, read once."""
        if self._early is None:
            self._early = _seat_lists()
        return self._early

    def theirs(self, slug, body, surname, first=""):
        """Whether a name printed as `surname`, after `first` where it has a
        first name or an initial, can be given to `slug`, the one page of
        that surname on file whose member sat in the day's term.

        FROM 1999 ON, ALWAYS -- in any term the floor record has ballots of:
        everyone who has cast a recorded vote has a page, so one page of a
        surname whose member sat is the surname's only member, and a first
        name that is not their row's is a short form or a second name ("Tony
        Pellegrino" for Anthony, the one Pellegrino of 2013-2014).

        BEFORE THE ROLL CALLS BEGIN (27 November 2026) the pages on file say
        no such thing: most of each House of those years has no page, and the
        clerk printed a first name or an initial because two members shared
        the surname. There:
          a first name or initial must be able to be the member's own (fits):
            "B. Packard" of 1991 is Bonnie Packard and not Sherman, "George
            Katsakiores" not Phyllis, "Edwin Smith" not Marjorie;
          and the Manual's seat list of the term (early) must hold nobody
            else of the surname the words could mean: anybody else at all for
            a bare surname -- three Smiths sat in the House of 1997-1998, and
            "Smith" is none of them -- and for a name with a first name,
            anybody else it fits. A line of the list is the member's own
            where its first name begins as theirs does."""
        if not self.term or self.voted():
            return True
        terms, lists = self.early
        if self.term not in terms:
            return True
        if first and not self.fits(slug, first):
            return False
        tail = _WORD.findall((surname or "").lower())
        own = (self.given.get(slug) or [""])[0]
        f = (_WORD.findall(first.lower()) or [""])[0]
        for words in (lists.get((self.term, body)) or {}).get(tail[-1] if tail else "") or ():
            given = words[:-len(tail)]
            if words[-len(tail):] != tail or not given:
                continue
            if own and (given[0].startswith(own) or own.startswith(given[0])):
                continue
            if not f or any(g.startswith(f) or f.startswith(g) for g in given):
                return False
        return True

    def fits(self, slug, first):
        """Whether `first`, the first name or the initial a name was printed
        with, can be the page's member's own: one of their given names
        begins as it does, or it begins as one of them does -- "J." and
        "John" for John Sytek, "Pat" for Patrick; not "D." for John, nor
        "Edwin" for Marjorie."""
        f = (_WORD.findall((first or "").lower()) or [""])[0]
        return bool(f) and any(g.startswith(f) or f.startswith(g)
                               for g in self.given.get(slug) or ())

    def sat(self, slug, body, terms=()):
        """Whether the member of page `slug` was serving in `body` in the
        day's term (the class's words say on what): `terms` is what the page
        is filed with under that chamber, the record's terms that do not
        change with the day."""
        if self.term in terms:
            return True
        info = self.by_slug.get(slug) or {}
        # A BALLOT OF THE TERM, CAST IN THIS CHAMBER, under any number the page
        # stands for (floor_record's ballots; its seats where a run has none,
        # as by_ballot reads them): careers.json is rebuilt by a person's run
        # and the floor record every night, so a term since the last rebuild
        # is here and not there.
        hon = ("Sen." if body == "S" else "Rep.") + " "
        voted = self.voted()
        if any(str(voted.get(i) or "").startswith(hon) for i in info.get("ids") or ()):
            return True
        # THE ROSTER, IN ITS OWN TERM AND NO OTHER; and the election, in the
        # term it elected, while the roster is still the one before.
        if info.get("sitting") and info.get("chamber") == body and self.term == self.roster_term:
            return True
        return bool(self.switch_term) and self.term == self.switch_term \
            and self.elected.get(slug) == body

    def label(self, slug, body):
        """The member as the day's term names them (the person, 16 September
        2026: "show them as a rep when they were a rep"): the seat of the term
        (seats, build_site_v2.term_seats); in the term the roster describes, a
        sitting member's roster label; anywhere else the name alone, with the
        day's chamber's honorific -- no seat rather than a seat they may not
        have held. While the site switches by date, a member the election
        moved or sent back is named in the term it elected by the seat they
        won (won, the switch's own row): the roster's label is the seat they
        left, and on a Senate day a representative's. A member renumbered or
        moved between terms is named on an old day by the old seat. A member
        who moved between chambers has a
        number for each (Sen. Shannon Chandley's page is 9404, her House
        ballots 568): the seat is looked up under every number the page
        stands for, its own first, the day's chamber's seat before another
        (seat_of)."""
        info = self.by_slug.get(slug) or {}
        got = seat_of(self.seats.get(self.term) or {},
                      [info.get("id") or "", *(info.get("ids") or [])], body)
        if got:
            return got
        hon = "Sen." if body == "S" else "Rep."
        if self.switch_term and self.term == self.switch_term and slug in self.won:
            if self.won[slug].startswith(hon + " "):
                return self.won[slug]
        elif info.get("sitting") and self.term and self.term == self.current:
            return info.get("label") or ""
        bare = bare_name(info.get("label"))
        return f"{hon} {bare}" if bare else ""

    def page_name(self, slug):
        """The name the site prints on that member's own page, alone, for a mover to be spelled
        out by: their page's label with neither its honorific nor its seat ("Former Rep. Edward
        Butler (D - Carr 7)" is "Edward Butler"), or "" where the label gives no name, or a
        number in place of one ("Member #377204"). Their honorific on a motion is the docket's,
        of the time, and not the page's, of the last office they held.

        AND "" WHERE IT IS NOT ONE GIVEN NAME AND THE SURNAME (30 November 2026), by their row.
        That is a name in full as the bill page's links read one (sponsors.mover_member), and a
        session day's links read no Jr. (slug); the docket's bare surname they both read. Spelled
        out, Sen. John Barnes Jr., Rep. John E. Tholl Jr., Rep. Robert Renny Cushing, Rep.
        Robert H. Rowe and Rep. Mary Beth Walz lost the link on 119 motions, and a session day
        read "Moved by Rep. Andrew Christie Jr..": the docket's words stand for the six."""
        name = bare_name((self.by_slug.get(slug) or {}).get("label"))
        return name if name and name.lower() == self.read_as.get(slug) else ""

    def slug(self, body, name):
        """The page of the one member `name` can mean in `body` in the day's term, or None, the
        name then counted as left as words. As it is printed and, where that is no one's and it
        ends in a Jr. or the like, without it (30 November 2026): "Rep. Alexander Jr.", the one
        Alexander of the House, was plain words on 57 session days' lines and a link on the
        bill's own page. Where two of the surname sat it is still neither's."""
        said = re.sub(r"\s+", " ", (name or "").strip()).strip(".")
        if not said:
            return None
        n = spellings.respell(body, said, self.spellings)
        if n != said:
            self.respelled[(body, said, n)] += 1
        got = self._page_of(body, n)
        if not got and without_suffix(n) != n:
            got = self._page_of(body, without_suffix(n))
        if not got:
            self.unmatched[(body, said)] += 1
        return got

    def _page_of(self, body, n):
        """slug's answer for one reading of a name, `n`."""
        full = self.serving(self.by_full.get((body, n.lower()), []), body)
        if len(full) == 1:
            return full[0]
        if full:
            return None
        # A surname of two words is the whole name: the Senate Journal's
        # "Senator Fuller Clark" and "Senator Perkins Kwoka", whose last word
        # alone is someone else's surname or no one's.
        # The one page of the surname whose member sat -- and, before the
        # roll calls begin, only where the name can be theirs and nobody
        # else's the Manual seats (theirs).
        cand = self.serving(self.by_last.get((body, n.lower()), []), body)
        if len(cand) == 1 and self.theirs(cand[0], body, n):
            return cand[0]
        parts = n.split()
        if len(parts) > 1:
            cand = self.serving(self.by_last.get((body, parts[-1].lower()), []), body)
            if len(cand) == 1 and self.theirs(cand[0], body, parts[-1], parts[0]):
                return cand[0]
        # THE TERM'S OWN BALLOTS, LAST: a name the rosters leave unmatched is
        # matched among the members whose own ballots of the term give them a
        # seat (seats), by surname, where exactly one of them in the chamber
        # has it. Someone who voted in the term was there; one who left during
        # it, or whose roster row spells the name otherwise, is still one
        # person on the ballots. (Written for "Rep. Poloszaj" on HB 1689,
        # which turned out to be the record's misspelling of Ploszaj: that is
        # the spellings above, not this.) The pages of the surname whose
        # members sat (cand) are counted with them, and one page that was
        # refused above is not asked again.
        return self.by_ballot(body, n, cand) if len(cand) != 1 else None

    def by_ballot(self, body, said, sat=()):
        """The page of the one member of the chamber whose own ballots of the
        day's term name them as `said`, a surname or a name in full, or None.

        AMONG THE VOTERS AND THE PAGES OF THE SURNAME WHOSE MEMBERS SAT (`sat`,
        27 November 2026). The floor record's ballots do not hold every
        member who sat -- Rep. Edith Hogan's are not in them -- and a label
        that ends in "Jr." is read as no surname at all, so "one voter of the
        surname" was one of two: "Rep. Hogan" of 2011 went to Rep. Timothy
        Hogan, and "Andrew Christie" on eight days of 2015-2016 to Rep. Rick
        Christie, the other Christie of that House. Two who sat are two,
        whichever of them the ballots hold; the name in full is one's where
        its first name is the one on their ballots or on their row.

        BY THE SURNAME, where one who voted that term bears it. AND BY THE
        FIRST NAME TOO WHERE TWO DO (27 November 2026): the Journal prints a
        first name when two members share a surname, and the term's ballots
        hold each voter's name in full. Patrick Long and Douglas Long both
        voted in the House of 2015-2016 and of 2017-2018; the roster names the
        first of them "Pat", so "Patrick Long" is no name of his page's, and
        it is the name his ballots of those terms carry. Only where exactly
        one voter of the surname has that first name; never a guess between
        two."""
        parts = (said or "").split()
        want = parts[-1].strip().lower() if parts else ""
        first = parts[0].strip(".").lower() if len(parts) > 1 else ""
        hits = list(sat)
        named = [s for s in sat if first and (self.given.get(s) or [""])[0] == first]
        for slug, words in self.voters(body):
            if words[-1].lower() == want:
                hits.append(slug)
                if first and len(words) >= 2 and words[0].strip(".").lower() == first:
                    named.append(slug)
        hits, named = list(dict.fromkeys(hits)), list(dict.fromkeys(named))
        if len(hits) == 1:
            return hits[0]
        return named[0] if len(named) == 1 else None

    def voters(self, body):
        """(page, words) for each member who voted in `body` in the day's term
        and has a page: who voted in the term as their ballots label them
        (floor_record's ballots), not the seats shown -- a member whose seat of
        the term no source gives still voted in it; the seats where a run has
        no ballots (voted). `words` are the name the ballots label them by,
        the honorific and the seat left off: ["Patrick", "Long"]. by_ballot
        and mover read the term's voters here."""
        hon = "sen." if body == "S" else "rep."
        for mid, lab in self.voted().items():
            words = re.sub(r"\s*\([^()]*\)\s*$", "", lab or "").split()
            page = self.by_id.get(str(mid)) or self.by_number.get(str(mid)) or {}
            if len(words) >= 2 and words[0].lower() == hon and page.get("slug"):
                yield page["slug"], words[1:]

    def other_given(self, slug, body):
        """Whether the day's term's own ballots label the member of page `slug`
        in `body` by another given name than their row does: Sen. Pat Long's
        House ballots of 2007-2024 are Patrick Long's, and Sen. Bill Gannon's
        of 2015-2016 William Gannon's. False where the term holds no ballot of
        theirs in that chamber, as in every term before 1999. A bill page
        links a full name by the term's ballots (sponsors.mover_member), so a
        history asks this before it spells one out (narrative.expand_mover)."""
        said = {(_WORD.findall(w[0].lower()) or [""])[0] for s, w in self.voters(body) if s == slug}
        return bool(said) and (self.given.get(slug) or [""])[0] not in said

    def serving(self, cands, body):
        """The slugs of `cands`, a name's pages on file under `body`, whose
        member was serving in it in the day's term (sat). With no term set,
        everyone, as before."""
        return list(dict.fromkeys(s for s, terms in cands
                                  if not self.term or self.sat(s, body, terms)))

    def mover(self, body, said):
        """(page, surname) for the one member the record has in `body` in the
        day's term whom a docket's mover can mean -- the words the clerk typed
        after the honorific, "Butler", "P. Long", "Fuller Clark" -- or None:
        where the record has nobody there of the name, or more than one.

        OF THE SURNAME, AND OF THE INITIAL OR THE FIRST NAME WHERE THE CLERK
        TYPED ONE (narrative.expand_mover, since it was written: "Rep. N.
        Germana" is the one Germana of the House whose given name begins with
        N). The words are read as slug() reads a name: whole, as a surname of
        two words ("Fuller Clark"), and else the last of them, with the first
        a given name or its initial that must be the member's own (fits); a
        Jr. or the like at their end is no word of either ("Alexander Jr."). The
        member is looked for among everyone the record has there that term:
        the pages of the surname whose members sat (serving) and the term's
        own voters of it (voters), counted together as by_ballot counts them,
        so two who sat are two whichever of them one source holds. Before the
        roll calls begin the one page must also be the only member of the
        Manual's seat list of the term the words can mean (theirs). So a
        mover is never a member who did not sit in that chamber that term,
        and never one of two. `surname` is the reading's, respelled where the
        record misspells it (spellings). With no term set, nobody."""
        said = re.sub(r"\s+", " ", (said or "").strip()).strip(".")
        if not said or not self.term:
            return None
        n = spellings.respell(body, said, self.spellings)
        readings = []
        for x in dict.fromkeys((n, without_suffix(n))):
            words = x.split()
            readings.append((x, ""))
            if len(words) > 1 and words[-1].lower().strip(".") not in NM.SUFFIXES:
                readings.append((words[-1], words[0]))
        for surname, first in readings:
            tail = surname.lower().split()
            pages = self.serving(self.by_last.get((body, surname.lower()), []), body)
            pages += [s for s, w in self.voters(body) if [x.lower() for x in w[-len(tail):]] == tail]
            pages = list(dict.fromkeys(pages))
            if first:
                pages = [s for s in pages if self.fits(s, first)]
            if not pages:
                continue
            if len(pages) == 1 and self.theirs(pages[0], body, surname, first):
                return pages[0], surname
            return None
        return None

    def on_record(self, floor, today):
        """The floor record's seats and ballots (`floor`, its JSON as read)
        and the term of the build's day, `today` (an ISO date): what
        build_session_pages.chamber sets once the lookup is made, and
        build_who_sat.py and Terms, from a term's record, for a history."""
        self.seats = floor.get("seats") or {}
        self.ballots = floor.get("ballots") or {}
        self.current = proceedings.vote_term(today[:4], today)


class Terms:
    """The lookup a session day's names are matched by, a term at a time, over the record
    build_who_sat.py wrote in `folder`: of(term) is Members over <term>.json, with the term of
    the build's day (`today`, build_date's by default), made the first time the term is asked;
    None for a term the record has no file of. A term's file holds the members who sat in it
    and its ballots, and nothing of any other term, so a finished term's is the same from one
    night to the next."""

    def __init__(self, folder, today=None):
        self.folder, self.day = Path(folder), today or build_date.today().isoformat()
        self._made = {}

    def of(self, term):
        if term not in self._made:
            p, m = self.folder / f"{term}.json", None
            if TM.is_key(term) and p.is_file():
                # written whole by a step of the same build: one that will not read stops it
                doc = json.loads(p.read_text(encoding="utf-8"))
                m = Members(record=doc)
                m.on_record(doc, self.day)
                m.term = term
            self._made[term] = m
        return self._made[term]


def load(folder, today=None):
    """Terms over the record of who sat in `folder` (data/who_sat, build_who_sat.py's), for the
    bills' histories; None where it holds no term's file."""
    if not any(TM.is_key(p.stem) for p in Path(folder).glob("*.json")):
        return None
    return Terms(folder, today)
