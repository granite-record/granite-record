#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-19.73
"""
A page for every day the House sat.

    python3 src/pages/build_session_pages.py --site site --base https://graniterecord.org
    python3 src/pages/build_session_pages.py --site site --body S,H   # both chambers, as build_all

WHAT IS ON ONE

The day in the order the clerk printed it, which is the order of the journal
pages the actions cite -- the record carries no clock for a floor action, and
the page number is the chamber's own sequence. For each bill, the motions put
to the House in turn: what was moved, who moved it, who spoke on which side,
how it was voted, and what carrying or failing did to the bill.

AND THE DAYS AS DATA. Beside the pages, site/session/<H|S>/<term>.json:
every day of the term with its journal and counts, who presided and who was
excused, the consent calendar, and every bill voted on with each vote in
order and the committee recommendation acted on (day_record, below; the
person's feedback of 9 October 2026, v12-v18 and item 18).

Then the debates the House voted to print in its permanent journal, and last
the remarks made under unanimous consent, which belong to no bill and are part
of the record all the same.

WHO SPOKE IS HOUSE ONLY, AND ON PURPOSE. Across all 491 Senate journal files
"spoke in favor" occurs four times and "spoke against" twice, and every one is
ordinary English inside a speech rather than a marker. The Senate journal does
not record who spoke on which side. A Senate page carries the record and the
senators the journal excused for the day, which is all its journal adds.

THE MOTION IS THE HEADING, NEVER A FOOTNOTE

This is the whole shape of the page and it is not a style choice. "Rep. Ohm
spoke in favor" is not a fact a reader can use: in 320 measured cases the
motion was Inexpedient to Legislate and the member was arguing to KILL the
bill. Of 2,934 anchored attributions 655 -- 22% -- read in plain English as the
exact opposite of the truth. So speakers are never listed under a bill; they
are listed under the motion, with the motion stated above them, and the
sentence that follows says what the vote did.

ONE VOTE RENDERER, NOT TWO

The ring is drawn by app.js's simpleDonut, the same function the bill pages
use, from a payload this file emits. Drawing a second ring in Python that
merely looked like the first is the mistake this repository keeps a check
under. The tally is also written into the page as text, so a reader with no
script gets the count and the outcome and loses only the picture.

A roll call's named ballots are NOT copied here. A day with eleven roll calls
would carry four thousand names, and they are already on each bill's own page,
which this links to.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import collections
import datetime
import json
import re

import bill_order as BO
import build_date
import committee_acts as CA
import components as C
import motions as MO
import names as NM
import narrative as NR
import session_days
import spellings
import state_settings as ST
import terms as TM
import journal_days
import officers
import proceedings
import shell as S
import structured as LD
import vote_passage as VP


CHAMBER = {"H": "House", "S": "Senate"}
# The chamber's page of session days, beside the folder of days
# (build_full_sessions.SLUG): /session/house, not /session/H.
CHAMBER_PAGE = {"H": "house", "S": "senate"}

# The journal is the only source for who spoke, and it starts in 1997. Days
# before that get the record and say plainly that there is no journal for them,
# rather than looking like a day on which nobody spoke.
JOURNAL_FROM = "1997-01-01"


def said_clock(t):
    """"10:00 a.m." as the journal prints it, "10:00 AM" as this site writes a
    time (the person's D6, 8 October 2026, and build_pages.clock's form, the
    no-break space included). Anything else comes back as it came."""
    m = re.fullmatch(r"\s*(\d{1,2}):(\d\d)\s*([ap])\.?\s*m\.?\s*", t or "", re.I)
    if not m or not 1 <= int(m.group(1)) <= 12:
        return t or ""
    return f"{int(m.group(1))}:{m.group(2)}\u00a0{m.group(3).upper()}M"


def words(iso):
    """"Thursday, February 19, 2026": a session day's own title, and the
    directory's, by shell.date_words."""
    return S.date_words(iso, "long")


def load_titles(site):
    """({(term, bill_id): title}, {(term, bill_id): year}) from the term
    indexes the site already built.

    KEYED ON THE TERM, BECAUSE A BILL NUMBER IS NOT A BILL. The numbers start
    again every two years, and these were keyed on the number alone, so
    whichever term's index was read last owned every number: 73,268 of the
    79,508 bill links on the sitting pages went to a bill of another term, and
    the title beside each was that other bill's. The House page for
    9 March 2016 linked HB 1102 to the 2026 bill of that number and printed
    its title. Every action on a sitting day comes from one term's record, and
    carries that term, so the lookup is by the pair.
    """
    titles, years = {}, {}
    idx = site / "idx"
    if idx.exists():
        for f in idx.glob("*.json"):
            try:
                rows = json.loads(f.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                continue
            for b in rows:
                if b.get("id"):
                    key = (b.get("term") or f.stem, b["id"])
                    titles[key] = b.get("title") or ""
                    years[key] = b.get("year")
    return titles, years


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


def _switch(site):
    """The seats as the newest general election left them, members.read_switch's
    answer for `site`: {"term", "leaving", "moved", "returning", ...}, each of
    the three {member id: row}; its "term" None, and the three empty, where the
    site does not switch by date -- before the day after Organization Day, and
    once the roster has turned. Read through that one reader (members.py,
    SEAT_SWITCH), and imported here where it is asked: no other part of this
    module needs members.py."""
    import members as MEM
    return MEM.read_switch(site)


# A word of a name: its letters, so "J.R." is j and r, "Anne-Marie" anne and marie.
_WORD = re.compile(r"[^\W\d_]+")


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

    def __init__(self, site):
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
        # The terms before the roll calls begin and the Manual's seat list of
        # each (_seat_lists), read when a day of those years first asks.
        self._early = None
        served = []
        careers = _careers()
        for f, in (("legislators.json",), ("former.json",)):
            p = site / f
            if not p.exists():
                continue
            try:
                rows = json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                continue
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
                                if c in CHAMBER}
                terms = set(terms) | past.get(ch, set())
                # "Peter Schmidt" where the record holds "Schmidt, Peter E."
                bare = first.split()[0] if first.split() else ""
                self.given.setdefault(slug, [w for w in _WORD.findall(first.lower())
                                             if w not in NM.SUFFIXES])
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
        sw = _switch(site)
        if TM.is_key(sw.get("term")):
            self.switch_term = sw["term"]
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
                if not page or c not in CHAMBER or page["id"] in gone:
                    continue
                self.elected[page["slug"]] = c
                self.won[page["slug"]] = row.get("display_full") or row.get("label") or ""
            names = {slug: (last, first, bare) for _i, slug, _c, last, first, bare, _p in served}
            for slug, c in self.elected.items():
                if c in CHAMBER and slug in names and (slug, c) not in self._filed:
                    self._file(c, slug, *names[slug], set())

    def _file(self, chamber, slug, last, first, bare, terms):
        """File a page under a chamber by its member's surname and full name,
        with the terms the record has them in that chamber."""
        self._filed.add((slug, chamber))
        self.by_last[(chamber, last.lower())].append((slug, terms))
        self.by_full[(chamber, f"{first} {last}".lower())].append((slug, terms))
        if bare and bare != first:
            self.by_full[(chamber, f"{bare} {last}".lower())].append((slug, terms))

    @property
    def roster_term(self):
        """The term the roster describes: the build's day's (current), but
        while the site switches by date, when the roster is still the House
        the election ended, the term before the one it elected."""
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
        bare = re.sub(r"\s*\([^()]*\)\s*$", "", info.get("label") or "")
        bare = re.sub(r"^(?:Former\s+)?(?:Rep|Sen)\.\s+", "", bare).strip()
        return f"{hon} {bare}" if bare else ""

    def slug(self, body, name):
        said = re.sub(r"\s+", " ", (name or "").strip()).strip(".")
        if not said:
            return None
        n = spellings.respell(body, said, self.spellings)
        if n != said:
            self.respelled[(body, said, n)] += 1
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
        got = self.by_ballot(body, n, cand) if len(cand) != 1 else None
        if got:
            return got
        self.unmatched[(body, said)] += 1
        return None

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
        hon = "sen." if body == "S" else "rep."
        parts = (said or "").split()
        want = parts[-1].strip().lower() if parts else ""
        first = parts[0].strip(".").lower() if len(parts) > 1 else ""
        hits = list(sat)
        named = [s for s in sat if first and (self.given.get(s) or [""])[0] == first]
        # who voted in the term as their ballots label them (floor_record's
        # ballots), not the seats shown: a member whose seat of the term no
        # source gives still voted in it. The seats where a run has no ballots.
        for mid, lab in self.voted().items():
            words = re.sub(r"\s*\([^()]*\)\s*$", "", lab or "").split()
            page = self.by_id.get(str(mid)) or self.by_number.get(str(mid)) or {}
            if (len(words) >= 2 and words[0].lower() == hon and words[-1].lower() == want
                    and page.get("slug")):
                hits.append(page["slug"])
                if first and len(words) >= 3 and words[1].strip(".").lower() == first:
                    named.append(page["slug"])
        hits, named = list(dict.fromkeys(hits)), list(dict.fromkeys(named))
        if len(hits) == 1:
            return hits[0]
        return named[0] if len(named) == 1 else None

    def serving(self, cands, body):
        """The slugs of `cands`, a name's pages on file under `body`, whose
        member was serving in it in the day's term (sat). With no term set,
        everyone, as before."""
        return list(dict.fromkeys(s for s, terms in cands
                                  if not self.term or self.sat(s, body, terms)))


def base_bill(bid):
    """HB 1685-FN-LOCAL and HB 1685 are the same bill.

    The journal prints the fiscal and local suffixes and the parsed record does
    not, so a join on the literal string matched almost nothing: 383 speaker
    blocks across 806 days, where there should be thousands. The suffix says
    the bill has a fiscal note, which is true of the bill and not of the day,
    so it is dropped for matching and the record's own id is what the page
    shows.
    """
    return re.split(r"-", (bid or "").upper(), maxsplit=1)[0].strip()


def member_info(body, name, members):
    """The one member `name` can mean that day, as the person chip and the
    person in a sentence take one ({display_full, slug, party}), or None."""
    slug = members.slug(body, name)
    info = (getattr(members, "by_slug", None) or {}).get(slug) if slug else None
    if not info:
        return None
    # The seat held in the day's term (Members.label), where the members
    # know their seats; a stand-in that does not, as its record gives.
    label = members.label(slug, body) if hasattr(members, "label") else info.get("label")
    return {"display_full": label or "", "slug": slug, "party": info.get("party") or ""}


def member_html(body, name, members, esc):
    """A member in a running sentence (D14, the person, 8 October 2026): the
    full label as a link, "Rep. Joe Alexander (R - Hills 29)", where the name
    can mean one member serving the day's term; the journal's own words where
    it cannot (A WRONG LINK IS WORSE THAN NO LINK, Members)."""
    who = member_info(body, name, members)
    if who and who["display_full"]:
        return C.person_link(who)
    return f"<span>{esc(f'Rep. {name}' if body == 'H' else f'Sen. {name}')}</span>"


def members_row(body, names, members, esc):
    """The members of a line, each as the person chip (D14: "the chip
    wherever a person is listed"), or as the journal names them where the
    name is no one member's. One item each in the flex row (.sspoke), so a
    comma never stands between two items on its own (the audit of 2 October
    2026, M20): a chip needs none, and a name left as words keeps its own,
    inside its item, where another name follows it."""
    out = []
    for i, n in enumerate(names):
        who = member_info(body, n, members)
        if who and who["display_full"]:
            out.append(f'<span class="swho1">{C.pchip(who)}</span>')
        else:
            words = esc(f"Rep. {n}" if body == "H" else f"Sen. {n}")
            comma = "," if i + 1 < len(names) else ""
            out.append(f'<span class="swho1"><span>{words}</span>{comma}</span>')
    return " ".join(out)


def vote_payload(item, mk=""):
    """What simpleDonut needs, and nothing it does not.

    `passed` is the clerk's MA or MF, never whichever number is larger. On
    9 April 2026 the House recorded 186 yeas to 169 nays and the veto was
    SUSTAINED, because an override needs two thirds: the larger number is the
    losing one, and a page that inferred the winner from the tally would get
    every override and every constitutional amendment backwards.
    """
    if not item.counted:
        return None
    need = item.threshold_needed
    # A MOTION TO SUSPEND THE RULES NEEDS TWO THIRDS OF THOSE VOTING (the
    # person, 10 October 2026: a failed suspension drawn 181-121 with its mark
    # at a majority read as though the yes side should have won). Its head
    # says "needs two thirds", and rollcall_outcomes counts it so from the
    # roll call's own question; where neither that question nor the line names
    # the fraction -- "Suspend the Rules for transmittal" -- the mark sat at
    # half. `mk` is the head's own reading of the motion (motions.classify).
    if mk == "suspend_rules" and not item.need and not item.threshold_unknown:
        need = -(-2 * (item.yeas + item.nays) // 3)
    return {"yeas": item.yeas, "nays": item.nays,
            "passed": bool(item.carried),
            # Not always half plus one. The Senate writes "3/5 nec." into the
            # motion for a supermajority, and drawn as a simple majority the
            # ring's threshold mark says a motion cleared a bar it never
            # faced, or missed one it did. Three fifths is of the members in
            # office, which session_days takes from the roll call's ballots;
            # where there are none, the ring draws no mark.
            "threshold_needed": need,
            **({"threshold_unknown": True} if item.threshold_unknown else {}),
            "kind": item.kind}


ROLLCALL_ONLY = ('<p class="swho">The docket has no line for this vote: the '
                 "question is as the General Court&rsquo;s roll-call file words "
                 "it.</p>")


def others_html(others, body, members, esc, payloads, day="", term="", years=None,
                nobill=None, motions=VP.SOURCE):
    """The day's votes on no bill -- the chamber's own rules, a ruling of the
    chair, printing a debate, a member allowed to go on speaking, a
    reprimand -- each as the roll-call file words it, and, where the Journal
    prints it and every gate of journal_motions.py holds, the Journal's own
    words for what was put, cited to its page (the owner, 23 October 2026:
    "it's very hard to find that information on GenCourt since the vote is
    just labeled something like voting whether to approve the committee
    report with no other context"). Then the divisions taken under the same
    headings, which the Journal records and the roll-call file does not.
    No speaker and no debate: who spoke is the record's, on a bill's card.
    `motions` is the journal_motions.json read (session_days.Day.motions),
    None for none."""
    jo = VP.journal_only(body, day, motions) if day else []
    if not others and not jo:
        return ""
    H = ['<p class="note">Votes the '
         f"{CHAMBER[body]} took that day on questions that were on no bill, such "
         "as its own rules, a ruling of the chair or a member&rsquo;s conduct. "
         "Each is headed by the kind of question; &ldquo;In the record&rdquo; is "
         "how the General Court&rsquo;s roll-call file words it, and the quotation "
         "is the Journal&rsquo;s own account, with its page."
         + (f' <a href="session/nobill/{esc(term)}.html">Every vote on no bill in '
            f"{esc(C.term_words(term))}</a>." if term else "") + "</p>"]
    for it in others:
        e = VP.entry(rollcall_id(it.rc), motions) if it.rc is not None else None
        # A ROLL CALL ON NO BILL IS DRAWN AS ONE ON A BILL IS (23 October
        # 2026): its card in nobill/<term>.json (`nobill`, {roll call: index})
        # holds the ballots, so the ring has the parties and the members, where
        # it had the count alone and called itself a division.
        block = vote_html(it, "", body, "", nobill or {}, members, esc, payloads, journal=e,
                          key=f"nobill/{term}" if term else None, motions=motions)
        if e:
            block += journal_extra_html(e, body, members, esc, term, years)
        H.append(block + "</div>")
    for e in jo:
        H.append(journal_only_html(e, body, members, esc, payloads, term, years, motions))
    return "".join(H)


def continue_votes(others, body, day, motions=VP.SOURCE):
    """{(member's surname, subject): (anchor, "failed, 91-82")} -- the day's
    votes on whether a member could go on speaking, each by the unanimous
    consent the Journal's passage ties it to, roll call or division."""
    out = {}
    pairs = [(f"rc-{rollcall_id(it.rc)}", VP.entry(rollcall_id(it.rc), motions))
             for it in others if it.rc is not None]
    pairs += [(f"jv-{re.sub(r'[^\w-]', '', e.get('key') or '')}", e)
              for e in VP.journal_only(body, day, motions)]
    for anchor, e in pairs:
        if not e or e.get("kind") != "member_continue" or not e.get("member"):
            continue
        did = "carried" if e.get("passed") else "failed"
        count = (f", {e['yeas']}–{e['nays']}" if e.get("yeas") is not None else "")
        out.setdefault(e["member"].split()[-1].lower(), []).append(
            ((e.get("about") or "").lower(), anchor, f"the motion {did}{count}"))
    return out


def continue_vote_for(cont, name, about):
    """(anchor, words) of the vote on this member's consent: the one whose
    subject is this one, or the member's only such vote that day."""
    cands = cont.get((name or "").split()[-1].lower() if name else "", [])
    hit = [c for c in cands if c[0] and c[0] == (about or "").lower()]
    if len(hit) == 1:
        return hit[0][1:]
    return cands[0][1:] if len(cands) == 1 else None


def journal_extra_html(e, body, members, esc, term="", years=None):
    """Under a vote on no bill: the member or the bill the Journal's passage
    is about, each only where it is one record, and the passage itself."""
    out = []
    who = e.get("member") or ""
    if who:
        named = member_html(body, who, members, esc)
        if e.get("kind") in ("reprimand", "privileges"):
            out.append(f'<p class="dvby">The member it concerned: {named}.</p>')
        elif e.get("kind") == "member_continue":
            out.append(f'<p class="dvby">The member speaking: {named}.</p>')
    if e.get("bill") and len(e.get("bills") or []) == 1:
        href = bill_href(term or e.get("term") or "", e["bill"], years or {})
        num = re.sub(r"^([A-Z]+)(\d)", r"\1 \2", e["bill"])
        named = f'<a href="{esc(href)}">{esc(num)}</a>' if href else esc(num)
        out.append(f'<p class="dvby">The bill it named: {named}.</p>')
    out.append(VP.passage_html(e, esc))
    # The committee's report the vote was on, whole, folded ("View the report").
    out.append(VP.report_html(e, esc))
    return "".join(out)


def journal_only_html(e, body, members, esc, payloads, term="", years=None,
                      motions=VP.SOURCE):
    """A vote the Journal records and the roll-call file does not: a division,
    with the count and no member's vote, or a voice vote, with neither."""
    head = esc(VP.title(e, motions))
    if e.get("line"):
        head += f'<span class="nbl">{esc(e["line"])}</span>'
    carried = e.get("passed")
    chip = C.vote_chip(None, carried, "", {}) if carried is not None else ""
    if e.get("how") == "division":
        tally = f' <b>{e["yeas"]}–{e["nays"]}</b> on a division'
        note = VP.DIVISION_NOTE
    elif e.get("how") == "without objection":
        tally, note = " without objection", VP.WO_NOTE
    else:
        tally, note = " on a voice vote", VP.VOICE_NOTE
    ring = ""
    if e.get("how") == "division" and e.get("yeas") is not None:
        i = len(payloads)
        payloads.append({"yeas": e["yeas"], "nays": e["nays"], "passed": bool(carried),
                         "threshold_needed": None, "kind": "DV"})
        ring = f'<div class="svote" data-vote="{i}"></div>'
    key = re.sub(r"[^\w-]", "", e.get("key") or "")
    return (f'<div class="dvote nbvote nbonly" id="jv-{esc(key)}">'
            f'<p class="dvh">{head}</p><p class="dvr">{chip}{tally}</p>'
            f'<p class="rcrec">{esc(note)}</p>{ring}'
            + journal_extra_html(e, body, members, esc, term, years) + "</div>")


def runs(items):
    """Consecutive actions on the same bill, grouped.

    A bill that comes up once in the day is one card. HB 1756 on 7 March 2018
    took four motions in a row -- an ITL that failed, a motion to table that
    failed, an Ought to Pass that carried and a reconsideration that failed --
    and those are one passage of the day's business, not four. They are
    consecutive in the journal because the House disposed of the bill before
    moving on, so grouping runs rather than bills keeps the day's order intact
    while still showing the bill once.
    """
    out = []
    for it in items:
        # The same number from two terms is two bills: the House organization
        # day of 1 December 2004 took up HR 1 of 2003-2004 and HR 1 of
        # 2005-2006.
        if out and out[-1][0] == it.bill and out[-1][1][0].term == it.term:
            out[-1][1].append(it)
        else:
            out.append((it.bill, [it]))
    return out


def speech_groups(items):
    """{id(item): group} -- what a bill's speeches are shared out over:
    every motion the bill had that day, however many runs (above) they fall
    in. The journal gives a speech to a bill and a day, never to a run.

    Shared out run by run, a bill that two runs split had two "one motion"
    days, and each claimed every speech: HB 1633's tabling and its removal
    from the table on 13 June 2024 fell either side of another bill's roll
    call, and SB 101's amendment 1451h of 23 April 2026 sat on page 37 with
    SB 586 between it and the bill's other motions, so it took every speech
    the bill had and named Rep. Peternel on both sides of it."""
    return {id(it): (it.term, it.bill) for it in items}


def ambiguous_tallies(items):
    """The counts more than one of these motions is known by. A speech the
    journal ties to such a count is tied to neither: HB 1's reconsideration
    and its final adoption of 26 June 2025 were both 185-180, and each was
    given the other's speakers."""
    seen = collections.Counter(t for it in items
                               for t in (getattr(it, "tallies", None) or
                                         ({(it.yeas, it.nays)} if it.counted else set())))
    return frozenset(t for t, n in seen.items() if n > 1)


# The kinds of motion a speaker's own "moved ..." and the record's action are
# compared by, the more particular first: "Nonconcur" before "concur", and a
# reconsideration of a concurrence is a reconsideration. A motion neither side
# names one of is never called different.
MOTION_KINDS = [
    ("reconsider", r"reconsider"), ("nonconcur", r"non-?\s*concur"),
    ("concur", r"\bconcur"), ("recommit", r"\bre-?\s*commit|\bre-?\s*refer"),
    ("table", r"\btable\b"), ("itl", r"inexpedient|\bITL\b"),
    ("study", r"interim\s+study"), ("otp", r"ought\s+to\s+pass|\bOTP"),
    # Acceding to a request for a committee of conference, or refusing to, is
    # that motion, not the committee's report: "House Refuses to Accede to
    # Senate Request for C of C (Rep Bates)" (SB 193, 8 June 2011) read as a
    # conference motion and Rep. Bates's own "moved that the House refuse to
    # accede" as another, and his speech, tied by the count, went unnamed.
    ("accede", r"\baccede"),
    ("conference", r"committee\s+of\s+conference|\bC\s*of\s*C\b|conf\s+comm"),
    ("postpone", r"indefinitely\s+postpone"), ("vacate", r"\bvacate"),
]


def _motion_kind(text):
    for kind, pat in MOTION_KINDS:
        if re.search(pat, text or "", re.I):
            return kind
    return None


def _same_motion(moved, action):
    """False only where both name a kind of motion and the kinds differ."""
    a, b = _motion_kind(moved), _motion_kind(action)
    return not (a and b and a != b)


# The same kinds, and two more the House moves in the middle of a debate on
# something else: to postpone to a day certain and to make a special order.
# Only for asking whether a motion was made after a speech (made_after): the
# comparisons above keep the list they were measured with.
# And to divide the question: "Rep. Vaillancourt moved that Section 2 be
# divided" after eight members had spoken on HB 375's amendment (3 May
# 2001), and the roll call that followed, 20-338, was on dividing it.
MOTION_KINDS_SINCE = MOTION_KINDS + [
    ("postpone to a day", r"\bpostpone\b"),
    ("special order", r"\bspec(?:ial)?\.?\s+order"),
    ("divide", r"\bdivid(?:e|ed|ing)\b|\bdiv\s*\?"),
]


def _kind_since(text):
    for kind, pat in MOTION_KINDS_SINCE:
        if re.search(pat, text or "", re.I):
            return kind
    return None


# What a motion moved in the journal's long form asks for comes last: "moved
# that the request for concurrence with amendment on HB 374, relative to ...,
# be laid on the table" is a motion to table, and read from its first words
# it was one about concurring. A motion in any other form is read whole, in
# the kinds' order: what follows "reconsider" is the action to be
# reconsidered ("... whereby the House adopted the committee report of
# Inexpedient to Legislate on HR 30"), and a reconsideration is that kind
# first.
MOVED_TO_BE = re.compile(
    r"\bbe\s+((?:laid|tabled|indefinitely|postponed|made\s+a\s+special|re-?\s*committed|"
    r"re-?\s*referred|referred)\b.*)$", re.I | re.S)


def _moved_kind(moved):
    """The kind of one motion the journal records as moved (`moved_since`)."""
    m = MOVED_TO_BE.search(moved or "")
    return _kind_since(m.group(1) if m else moved)


def made_after(a, item):
    """True where the journal shows a motion of this item's kind being moved
    AFTER the speech and before the vote the speech precedes
    (journal_days.MOVED_SINCE, the attribution's `moved_since`).

    Then the vote is on that later motion and the speech was on whatever
    stood before it, so the count ties the speech to nothing. "Rep. Arndt
    moved that the House concur and spoke in favor", then "Rep. Rice moved
    that the request for concurrence ... be laid on the table", then YEAS 62
    NAYS 273: HB 374's page of 9 June 1999 had Rep. Arndt speaking for laying
    the bill on the table. While a lost motion carried no count in the
    1999-2006 docket there was nothing for such a speech to be tied to; once
    "Lay on the Table, ML RC(62-273)" was read with its count, sixteen tabling
    motions of those years and a postponement and a special order each took
    the speeches made before them. The rule is the journal's and holds for
    every year: measured on 1 October 2026 it moves 490 names on 163
    bill-days of 1997-2026, 36 of them in 1999-2006, from a motion to "also
    spoke". On 7 January 2026 the page had Rep. Mark Pearson speaking against
    his own motion to postpone HB 349 indefinitely.

    A motion of another kind made between the two does not untie the
    speech: on HR 20 of 2000 the House debated the report, refused to table
    it on a division, and then voted 162-179 on the report, and those who
    spoke on the report are tied to that vote as they were."""
    kind = _kind_since(item.action)
    return bool(kind) and any(_moved_kind(m) == kind
                              for m in a.get("moved_since") or ())


def several_on_line(item):
    """True where the item is a line the 1999-2006 reader joined back
    together from rows that, read one by one, were several floor actions,
    and which still tells one (session_days.Item.joined): a line the reader
    could split into its motions again is several items and carries no mark.
    Each row was a motion on this page before they were joined; the line
    tells the last one carried, so it is not the one motion of the day that
    ONE MOTION MEANS NO AMBIGUITY in speakers_for assumes."""
    return (getattr(item, "joined", 0) or 0) > 1


def journal_count(a):
    """The count the journal ties a speech to: the division or later roll
    call that decided its question (journal_days' `decided`), none where a
    voice vote decided it or another question was put first (`untied`), and
    otherwise the roll call printed after it; None where there is none."""
    d = a.get("decided") or {}
    if d.get("count"):
        return tuple(d["count"])
    if d.get("words") or d.get("untied"):
        return None
    return tuple(a["tally"]) if a.get("tally") else None


def untied(a):
    """Did the journal put another question between this speech and the
    next decision (journal_days' walk)? Then no motion claims it."""
    return bool((a.get("decided") or {}).get("untied"))


def clerk_counts(attrs, items):
    """The attributions, each tied by a roll call the journal prints one vote
    off the ballots tied instead by that roll call's own count.

    THE JOURNAL'S HEADER IS THE CLERK'S COUNT, AND IT CAN BE ONE OFF. SB 197's
    report of 6 June 2007 is roll call 140 of the year, 227-122 on the
    ballots; House Journal 18 prints "YEAS 227 NAYS 121" over it, and the
    four members who spoke before it -- Reps. Hunt, Martin, DeStefano and
    McLeod -- were tied to a count no motion of the day is known by and named
    nowhere. Only a roll call the journal itself prints after the speech
    (`tally`, or a later roll call journal_days' walk read to), and only
    where exactly one motion of the bill that day, a roll call, is known by a
    count within one vote a side of it: before the roll-call file the
    docket's count is the one the clerk's is compared with (HB 1520's
    adoption of 18 June 1998, 145-133 in the docket and 145-134 in the
    journal)."""
    mine = collections.defaultdict(list)
    for it in items:
        mine[base_bill(it.bill)].append(it)
    out = []
    for a in attrs:
        d = a.get("decided") or {}
        t = journal_count(a)
        its = mine.get(base_bill(a.get("bill")), [])
        if t is None or (d and not d.get("roll_call")) or \
                any(t in _known(it) for it in its):
            out.append(a)
            continue
        near = [(it, x) for it in its for x in sorted(_known(it)) if _near(t, x, 1)]
        if len({id(it) for it, _x in near}) == 1 and near[0][0].kind == "RC":
            x = tuple(near[0][1])
            a = dict(a, decided=dict(d, count=x)) if d else dict(a, tally=x)
        out.append(a)
    return out


def _near(a, b, by):
    return abs(a[0] - b[0]) <= by and abs(a[1] - b[1]) <= by


def _known(item):
    """Every count the motion is known by (session_days.Item.tallies)."""
    want = getattr(item, "tallies", None)
    if want is None:
        want = {(item.yeas, item.nays)} if item.counted else set()
    return want


# A question decided by voice on an amendment is the amendment's: "Floor
# amendment (0786h) failed." The report it amended -- "Ought to Pass with
# Amendment", which names one -- and a concurrence are not.
AMENDMENT = re.compile(r"\bamendment\b", re.I)
NOT_AMENDMENT = re.compile(r"\breport\b|ought\s+to\s+pass|\bOTP\b|concur", re.I)


VOICE_LOST = re.compile(r"\b(?:failed|lost|defeated)\b", re.I)
VOICE_CARRIED = re.compile(r"\b(?:adopted|prevailed|carried|passed)\b", re.I)


def on_amendment(words):
    return bool(AMENDMENT.search(words or "")) and not NOT_AMENDMENT.search(words or "")


def claims(a, item, sole=False, ambiguous=frozenset()):
    """Does this motion claim one attribution of its bill? speakers_for says
    when; the page's "also spoke" list asks the same question of every
    motion (unplaced). `ambiguous` is the counts more than one of the bill's
    motions that day is known by (ambiguous_tallies)."""
    # A SPEECH ANOTHER QUESTION CAME BETWEEN IS NO MOTION'S. The journal put a
    # motion, an amendment or an appeal after it and decided that first; the
    # speech fell through to the next roll call and named Rep. Rowe on HB
    # 1670's floor amendment of 15 February 2012, whose committee amendment he
    # had spoken for. journal_days reads what comes between (walk).
    if untied(a):
        return False
    # A motion moved after the speech, where the speech is tied to the roll
    # call after it: journal_days' walk reads it where it decides first.
    if not a.get("decided") and made_after(a, item):
        return False
    # Any count the motion is known by: where the page draws the ballots'
    # count the journal prints the clerk's, and the speech is tied by that.
    want = _known(item)
    t = journal_count(a)
    tied = bool(want) and t is not None and t in want and t not in ambiguous
    # THE JOURNAL'S COUNT IS NOT OVERRULED BY THERE BEING ONE MOTION. A speech
    # the journal ties to another count was on another question, and the one
    # motion the record holds for the bill that day did not take it: on
    # 21 May 2026 Reps. Corcoran, Simpson and McFarlane spoke before the roll
    # call of 288-54 on a report censuring Rep. Corcoran, which the journal
    # prints after HB 1194 under no bill heading of its own, and the page had
    # them speaking on HB 1194's nonconcurrence, decided by voice.
    if t is not None and not tied:
        return False
    # Nor is a question decided by voice: a motion that was counted did not
    # decide it, and one on an amendment is the amendment's.
    d = a.get("decided") or {}
    words = d.get("words")
    if words and (item.counted or ((on_amendment(words) or d.get("amendment"))
                                   and not on_amendment(item.action))):
        return False
    # Nor one the voice vote decided the other way: "Rep. Daniels spoke
    # against the Majority report. The report failed." (HB 1417, 5 March
    # 1998) was on the report, not on the Ought to Pass with Amendment he then
    # moved and the House adopted, the one motion the record holds that day.
    if words and item.carried is not None:
        lost = bool(VOICE_LOST.search(words))
        if lost == bool(item.carried) and (lost or VOICE_CARRIED.search(words)):
            return False
    if sole and not _same_motion(a.get("inline_motion"), item.action):
        return False
    if sole and several_on_line(item):
        k = _motion_kind(a.get("inline_motion"))
        return tied or bool(k and k == _motion_kind(item.action))
    return bool(sole or tied)


def unplaced(attrs, bill, items, ambiguous=frozenset(), known=None):
    """The names of the bill's speakers no motion of the day claims, sorted.

    BY THE SPEECH, NOT BY THE MOTION. This was every speech each motion did
    not claim, motion by motion, so a speech one motion claimed was listed
    again as unplaced because the motion beside it did not claim it too: HB
    1348 of 2002 named all five of its credited speakers a second time under
    "the record does not say which of the day's motions", 633 bill-days of
    1997-2026 did the same, and telling a line's questions one by one made it
    677. A member who spoke twice, once on a motion the record ties and once
    not, is still named in both places, which is what happened.

    NOT A SPEECH THE JOURNAL TIES TO A VOTE NONE OF THE BILL'S MOTIONS IS.
    Its question is one the page does not draw under the bill, and the
    journal can print such a question inside a bill's stretch without being
    the bill's: Reps. Steven Smith and Paige Beauchemin spoke on the motion to
    reprimand her, carried on a division of 264-89 after the recess that
    followed HB 1584's roll call on 12 February 2026 and under no bill heading
    of its own, and were the page's "also spoke" for HB 1584. Such a speech is
    named nowhere, which is less than the journal says
    and nothing it contradicts. `known` is every count the bill's motions that
    day are known by, the vote of a recess and of the roll-call file among
    them; by default, `items`'."""
    sole = len(items) == 1
    if known is None:
        known = set().union(*(_known(it) for it in items)) if items else set()
    out = set()
    for a in attrs:
        if base_bill(a.get("bill")) != base_bill(bill):
            continue
        t = journal_count(a)
        if t is not None and t not in known:
            continue
        if not any(claims(a, it, sole, ambiguous) for it in items):
            out.update(n for n in a["names"] if n)
    for it in items:
        mine = {"for": [], "against": []}
        for a in attrs:
            if base_bill(a.get("bill")) == base_bill(bill) and \
                    claims(a, it, sole, ambiguous):
                mine[a["side"]] += a["names"]
        out |= two_sided(mine)
    return sorted(out)


def speakers_for(attrs, bill, item, sole=False, ambiguous=frozenset()):
    """The attributions belonging to this motion, split by side.

    An attribution is claimed by a motion only when the journal put a vote
    between it and the next bill AND that vote's tally is this motion's. That
    is the one tie strong enough to publish: it does not depend on where the
    question line sits relative to the speech, which moved between eras --
    speeches precede the question line 338 times to 66 in 1997-2000 and follow
    it 1,427 to 148 by 2021-2026.

    Everything else is returned as unplaced, and the page says only that they
    spoke during the bill, which is true.
    """
    mine = {"for": [], "against": []}
    rest = {"for": [], "against": []}
    for a in attrs:
        if base_bill(a.get("bill")) != base_bill(bill):
            continue
        side = a["side"]
        # ONE MOTION MEANS NO AMBIGUITY. Where the House put a single motion on
        # a bill that day there is nothing for a speech to belong to but that
        # motion, so the tally is not needed to claim it. Most bills are like
        # this, and requiring the tally threw away every speech on a bill
        # decided by voice -- which is the commonest way the House decides.
        # UNLESS THE JOURNAL NAMES ANOTHER. "Rep. Mock moved Re-commit to
        # Committee and spoke in favor" is a speech on recommittal, and the
        # 14 April 1999 page put it under HB 605's Inexpedient to Legislate,
        # the one motion the record holds that day. Where the motion the
        # speaker moved and the record's are plainly different motions, the
        # speaker is named as having spoken during the bill and no more.
        # UNLESS THE LINE PUT SEVERAL. A joined line whose rows were several
        # floor actions and which still tells one (several_on_line) is one
        # motion on the page and several on the floor, so a speech is claimed
        # only on evidence: its vote's tally is this motion's, or the speaker
        # moved this kind of motion. A speech on CACR 21 of 1999's passage,
        # which failed 224-109 short of three fifths, would otherwise be
        # credited to the tabling that followed it on the same line.
        # AND NEVER A MOTION MADE AFTER THE SPEECH, whether it is the one
        # motion of the day or its count is the vote's (made_after).
        # All of it is decided in claims(), which the page's "also spoke"
        # list asks of every motion too.
        # A member who spoke twice on the motion is named once: HB 317's
        # report of 4 June 2026 read "Spoke for the motion Rep. Berry, Rep.
        # Berry, Rep. Berry, Rep. Berry".
        to = (mine if claims(a, item, sole, ambiguous) else rest)[side]
        for n in a["names"]:
            if n not in to:
                to.append(n)
    # NEVER ON BOTH SIDES OF ONE MOTION. A member the journal has speaking in
    # favor and against on the one day a bill had one motion spoke on two
    # questions -- an amendment and the report -- and which side of this
    # motion they took the record does not say: 153 motions of 1997-2026
    # named someone on both sides, Rep. Daniels on HB 666's Inexpedient to
    # Legislate of 5 March 1997 among them. Such a member spoke during the
    # bill (unplaced), and no more.
    both = two_sided(mine)
    for side in ("for", "against"):
        rest[side] += [n for n in mine[side] if n in both and n not in rest[side]]
        mine[side] = [n for n in mine[side] if n not in both]
    return mine, rest


def two_sided(mine):
    return set(mine["for"]) & set(mine["against"])


def bill_href(term, bid, years):
    """The page of THIS term's bill of that number, or None.

    None where the term's index does not hold the bill, and the caller then
    prints the number without a link. A WRONG LINK IS WORSE THAN NO LINK: the
    old fallback, /bills#HB1, opened whichever HB 1 the bill list shows first,
    which is the current term's.
    """
    yr = years.get((term, bid))
    return f"bill/{yr}/{bid.lower()}.html" if yr else None


def bill_link(term, bid, text, years, esc, cls=""):
    """The bill's number, linked to its own term's page where there is one."""
    href = bill_href(term, bid, years)
    c = f' class="{cls}"' if cls else ""
    if href:
        return f'<a{c} href="{esc(href)}">{esc(text)}</a>'
    return f"<span{c}>{esc(text)}</span>"


def opening_html(narrative, body, members, esc):
    """How the day began, in one sentence.

    THE PRAYER IS NOT QUOTED AND THE CHAPLAIN IS NOT NAMED. The journal prints
    the prayer in full and it is pastoral rather than parliamentary: the one on
    6 March 2025 asks the House to pray for "Rep. Grossman's son, Oscar" and
    for a named widow mourning her named husband. None of those people is a
    public official or party to any business before the House, and this site
    exists to make the record findable, which is exactly what would make
    republishing them different in kind from their sitting in a PDF.

    So the page records THAT a prayer was offered. The member who led the
    Pledge is named, because a legislator acting in the chamber is the record.
    """
    o = narrative.get("opening") or {}
    if not o:
        return ""
    bits = []
    if o.get("assembled"):
        bits.append(f"The {CHAMBER[body]} assembled at {esc(said_clock(o['assembled']))}")
    say = []
    if o.get("prayer"):
        say.append("a prayer was offered")
    if o.get("pledge"):
        say.append(member_html(body, o["pledge"], members, esc)
                   + " led the Pledge of Allegiance")
    line = ". ".join(bits)
    if say:
        # The first letter up and nothing else: str.capitalize() lowers the
        # rest, and printed "rep. frederick andrews (r - hills 34) led the
        # pledge of allegiance" on 16 days (found 5 November 2026, by the chip
        # check once it read the names in sentences).
        first = ", and ".join(say)
        line = (first[:1].upper() + first[1:]) if not line else line + ", " + " and ".join(say)
    return f"<p>{line}.</p>"


def absences_html(narrative, body, members, esc):
    """Who the chamber excused. WHO, and not why.

    The journal records a ground for each leave -- illness, important
    business, illness in the family -- and this published it until
    19 September, when the person asked for names only. The reason is health
    information about a named person, and while the journal prints it, this
    site's business is making the record findable, which is what makes
    repeating it here different in kind from its sitting in a PDF. That a
    member was excused is the parliamentary fact; why is not.

    The groups are still read from the journal, because that is how the lines
    parse, and then flattened into one list.

    THE NOTE SAYS WHAT THE JOURNAL SAYS AND NO MORE. It said these members
    "were not in the chamber", which the ballots contradict on 244 member-days
    from 1999 to 2026: on 11 March 2026 Rep. Cornell, on leave for the day, is
    recorded excused on roll calls 133 to 172 and voting on 173 to 188. The
    two records also disagree the other way: Rep. William Dolan, on leave on
    7 January 2026, is recorded "not excused" on all 31 roll calls that day.

    THE SENATE NAMES ITS OWN, from the opening of each sitting
    (journal_days.read_senate_day), and only those excused for the day, by
    the person's decision of 24 September 2026. The same caution holds there:
    of 103 senators so named on a day with roll calls, 2003 to 2026, 102 are
    recorded excused on every one of them, and Senator Carson, excused as
    the Senate opened on 7 May 2026, voted on all seven that afternoon.
    """
    rows = narrative.get("absences") or []
    if not rows:
        return ""
    names, seen = [], set()
    for r in rows:
        for nm in r["names"]:
            k = nm.lower()
            if k not in seen:
                seen.add(k)
                names.append(nm)
    if not names:
        return ""
    n = len(names)
    if body == "S":
        who = f'{n} senator{"" if n == 1 else "s"} as excused by the Senate'
        one = "A senator excused for the day may still have voted on part of it"
    else:
        who = (f'{n} member{"" if n == 1 else "s"} as having leave of the '
               f"{CHAMBER[body]}")
        one = "A member on leave may still have voted on part of the day"
    # FOLDED, WITH EACH PARTY'S COUNT ON THE FOLD (the person, 9 October
    # 2026, v16: "a compact dropdown like the consent calendar's, closed by
    # default, with the count of members excused from each party shown").
    # The parties are the members' own records' (excused_on, the day's data);
    # a name that is no one member's is counted in the total and in no party.
    by_party = collections.Counter()
    for nm in names:
        mi = member_info(body, nm, members)
        if mi and mi["party"]:
            by_party[mi["party"]] += 1
    word = "senator" if body == "S" else "member"
    counts = "".join(C.chip(f"{PARTY_WORD.get(k, k)} {v}", f"sfn pt-{k}")
                     for k, v in sorted(by_party.items(), key=lambda x: (-x[1], x[0])))
    return ('<details class="sfold sexcused"><summary><span class="sflab">Show the '
            f'{n} {word}{"" if n == 1 else "s"} excused</span><span class="sfcounts">{counts}</span>'
            '<span class="cmcaret" aria-hidden="true"></span></summary>'
            f'<p class="note">The journal records {who} for the day, that is, '
            f"permission to be away. {one}, and the roll call record does not "
            "always agree with the journal about who was excused.</p>"
            '<p class="sspoke sabs">'
            + members_row(body, names, members, esc)
            + "</p></details>")


# What a motion carrying did to a bill, in one word, for a list of seventy.
# A RE-REFERRAL IS NOT INTERIM STUDY (8 October 2026). "re-refer" and
# "rerefer" sat in the interim study row, so every Senate consent calendar's
# "Rereferred to Committee, MA, VV" (SB 18 of 2015, on the calendar of 12
# February 2015) was listed under "Sent to interim study": 160 entries on the
# Senate's sitting pages, 32 of them this term, every one a bill the Senate
# had sent back to the committee that reported it. The bill's own How it got
# here says "Sent back to committee" (build_site_v2._j_words, a recommittal),
# and so does this list now. A re-referral whose words name interim study is
# interim study, and the study row is read first.
# IN TITLE CASE WHERE THEY ARE MADE (the component plan's C8): the words the
# person approved for the consent calendar's groups (votes.json, row 33:
# Passed, Killed, Sent to Interim Study, Sent Back to Committee, Adopted).
SHORT = (
    # "inex" for the clerk's own spellings ("Inexepdient", "Legistlate"), and
    # Ought Not to Pass, which kills a bill as Inexpedient to Legislate does.
    (("inex", "indefinitely postpone", "ought not to pass"), "Killed", "Kept Alive"),
    (("ought to pass",), "Passed", "Not Passed"),
    # The Senate's "Refer to Interim Study" too (26 March 2026: three bills
    # listed under the record's words, in no chip's colour).
    (("refer for interim study", "refer to interim study", "re-refer for interim study",
      "re-refer to interim study", "rerefer for interim study", "rerefer to interim study"),
     "Sent to Interim Study",
     "Not Sent to Interim Study"),
    (("re-refer", "rerefer"), "Sent Back to Committee", "Not Sent Back to Committee"),
    (("adopt", "ought to adopt"), "Adopted", "Not Adopted"),
    (("interim study",), "Sent to Interim Study", "Not Sent to Interim Study"),
)
# Each group's count on the fold in its status chip's colours (v19, the
# person, 9 October 2026); a group the motion's failure made takes none.
# The groups are the approved words' (votes.json's consent groups, in their
# order), each in the class the bill search gives what it did: passed, died,
# interim study, still moving, a resolution adopted.
_CAT, _KIND = C.WORDBOOK["chips"]["category"], C.WORDBOOK["chips"]["kind"]
CONSENT_CLASS = dict(zip(C.WORDBOOK["votes"]["consent"]["groups"],
                         (_CAT["Passed"], _CAT["Died"], _CAT["Interim Study"],
                          _CAT["In Progress"], _KIND["adopted"])))
# A party's word under the day's counts, by its letter: the state's one table of parties.
PARTY_WORD = ST.party_words("name")


def short_outcome(item):
    a = (item.action or "").strip().lower()
    for starts, yes, no in SHORT:
        if a.startswith(starts):
            if item.carried is None:
                return yes.rstrip("ed") + "ed?" if False else "Considered"
            return yes if item.carried else no
    return (item.action or "Considered").strip()


# THE BILL'S OWN LINE CAN SAY IT CAME OFF. journal_days.taken_off counts a
# removal the journal prints outside the consent segment only for a bill the
# record has on that day's list, and the record's list is the bills whose
# floor action that day is a consent item. HB 605 of 1999 was one while its
# 14 April line was read a row at a time, wrongly, as the report to kill it
# adopted; read whole the line is "ITL Report adopted; Consent Cal
# reconsidered, Rep Mock MA VV; Removed from Consent Cal, req Rep Mock;
# Recommitted to committee, Rep Mock MA VV", its action is the recommittal,
# and the page's note that HB 605 was taken off the list -- true, and printed
# in the journal -- went with the mistake. A floor line with a clause of its
# own saying the bill was removed from the consent calendar puts the bill on
# that day's list as surely as a consent item does. A clause of its own: "Special
# Order to after the bills removed from the Consent Calendar" names other
# bills. Measured on 1 October 2026 this is HB 605 and nothing else: the
# 1989 lines that open "REMOVED FROM CC" are older than the journals on
# disk, and HB 1563 of 2012's removal is printed inside the segment.
CAME_OFF_IN_LINE = re.compile(
    r"(?:^|;)\s*removed\s+from\s+(?:the\s+)?(?:consent|cons\b|cons\.|CC\b)", re.I)


def came_off_in_line(item):
    return bool(CAME_OFF_IN_LINE.search(getattr(item, "raw", "") or ""))


def calendar_vote(cons):
    """[(kind words, yeas, nays, carried)] -- the counted votes a consent
    calendar was taken on, each once.

    The calendar is one motion, and where the chamber counted it -- the
    Senate by roll call through 2021, 23 to 1 on 22 April 2021; the House
    on a division, 282 to 9, on 25 March 2014 -- that one vote is every
    consent bill's tally (session_days._one_counted_vote). It is said once,
    on the list, and counted once in the opening."""
    out = []
    for i in cons:
        if i.kind in ("RC", "DV") and i.counted:
            k = (i.kind_words, i.yeas, i.nays, i.carried)
            if k not in out:
                out.append(k)
    return out


def and_list(xs):
    """"a", "a and b", "a, b, and c": the person's sentence for the bills
    removed from the consent calendar (item 18, its serial comma kept)."""
    xs = list(xs)
    if len(xs) < 3:
        return " and ".join(xs)
    return ", ".join(xs[:-1]) + ", and " + xs[-1]


def consent_html(cons, removed, titles, years, esc, calendar=(), rows=None, term="",
                 told=frozenset()):
    """The bills the chamber disposed of together, folded (the person's
    feedback of 9 October 2026, item 18: "consent-calendar bills hidden in a
    dropdown by default, with each category's count shown"; v19, the counts
    in the status chips' colours). The motion in the approved vote words and
    what it did; the bills taken off it, in the person's sentence ("HB 652-FN,
    HB 1028, HB 1572-FN, and HB 1602-FN were removed from the consent
    calendar."), each told in its place in the day; then the fold, each
    outcome's bills as rows under its heading, which says the outcome, so a
    row carries no chip of its own. Rows, not cards: each consent bill has
    nothing of its own to say that day (the prototype's question 6).

    A consent calendar is one motion covering dozens of bills that nobody
    asked to debate -- 75 of the 121 things the House did on 6 March 2025 --
    so they belong in a list, by outcome. Any member may pull a bill off the
    list, and the journal names the bill. THE NOTE SAYS IT CAME OFF AND NO
    MORE: the record does not say such bills were "debated separately", and
    often contradicts it (HB 189, 389, 527, 549 and 679 of 13 March 2013 were
    special-ordered to the next session that day)."""
    if not cons:
        return ""
    rows = rows or {}
    groups = {}
    for i in cons:
        groups.setdefault(short_outcome(i), []).append(i)
    n = len({(i.term, i.bill) for i in cons})
    done = [i.carried for i in cons if i.carried is not None]
    carried = (True if any(done) else False) if done else None
    tally = "".join(f' <b>{yeas}\u2013{nays}</b> on a {esc(kind)}'
                    for kind, yeas, nays, _c in calendar)
    out = ['<div class="dvote dconsent">'
           f'<p class="dvh">{C.vote_head("consent")}</p>'
           f'<p class="dvr">{C.vote_chip("consent", carried)}{tally}</p>']
    if removed:
        named = []
        # A bill the index does not hold is named as the journal named it,
        # with its suffixes: "HB 605-FN", as the person's sentence has them.
        said = {}
        for x in removed:
            said.setdefault(str(x).split("-")[0].upper(), str(x).upper())
        for b in sorted(said, key=BO.bill_key):
            row = rows.get((term, b)) or {}
            num = row.get("n") or re.sub(r"^([A-Z]+)(\d)", r"\1 \2", said[b])
            href = bill_href(term, b, years)
            named.append(C.bill_mention(num, href) if href else esc(num))
        # "Each is told below" only where each is: a bill taken off the
        # calendar and special-ordered to another day is not (HB 189, 389,
        # 527, 549 and 679 of 13 March 2013).
        below = all(b in told for b in {str(x).split("-")[0].upper() for x in removed})
        out.append(f'<p class="dremoved">{and_list(named)} '
                   f'{"was" if len(named) == 1 else "were"} removed from the consent '
                   "calendar." + (" Each is told below, in its place in the day." if below
                                  and len(named) > 1 else " It is told below, in its place in "
                                  "the day." if below else "") + "</p>")
    counts = "".join(C.chip(f"{label} {len({(i.term, i.bill) for i in groups[label]})}",
                            "sfn " + CONSENT_CLASS.get(label, ""))
                     for label in sorted(groups, key=lambda g: (-len(groups[g]), g)))
    out.append('<details class="sfold sconsent"><summary><span class="sflab">Show the '
               f'{n} bill{"" if n == 1 else "s"}</span><span class="sfcounts">{counts}</span>'
               '<span class="cmcaret" aria-hidden="true"></span></summary>')
    for label in sorted(groups, key=lambda g: (-len(groups[g]), g)):
        # By number as bills.html lists them; as text, SB 16 followed SB 133.
        items = sorted(groups[label], key=lambda x: BO.bill_key(x.bill))
        out.append(f'<div class="scons"><h3 class="sch">{esc(label)} <span>{len(items)}</span></h3>')
        for i in items:
            row = rows.get((i.term, i.bill)) or {}
            num = row.get("n") or re.sub(r"^([A-Z]+)(\d)", r"\1 \2", i.bill)
            href = bill_href(i.term, i.bill, years)
            ti = titles.get((i.term, i.bill)) or ""
            # A bill the term's index does not hold has no page to link to
            # (A WRONG LINK IS WORSE THAN NO LINK): its number as words.
            out.append(C.bill_row({"n": num, "href": href, "year": "", "title": ti}) if href else
                       f'<div class="brow"><span class="brnum">{esc(num)}</span>'
                       f'<span class="brtitle">{esc(ti)}</span></div>')
        out.append("</div>")
    out.append("</details></div>")
    return "".join(out)


def day_parts(day, narrative):
    """(removed, seq_items, cons): the bills the journal says came off the
    day's consent calendar (journal_days.taken_off), and the day split into
    its sequence and its consent list (Day.split). render() draws the page
    from these and day_record() writes the term file from them: one reading
    of the day for both."""
    removed = journal_days.taken_off(
        narrative, {i.bill for i in day.items if i.consent or came_off_in_line(i)})
    seq_items, cons = day.split(removed)
    return removed, seq_items, cons


def hms(x):
    """Seconds as app.js writes a moment in a recording: "01:02:03"."""
    x = max(0, int(x or 0))
    return f"{x // 3600:02d}:{x % 3600 // 60:02d}:{x % 60:02d}"


def presiding_html(people, body, members, esc):
    """WHO PRESIDED DURING THE DAY, IN ONE GENERAL LINE (the person, 9 October
    2026, v18: "no detail of who presided over which bills; a general line
    naming the members who presided over the chamber during the day (they
    switch back and forth)"). Each as the person in a sentence (D14), with
    the office the record names them to that day and no other -- a member in
    the chair with no office is named without one, the same rule in every
    term (the person, 10 October 2026). "" where the record names nobody."""
    if not people:
        return ""
    named = []
    for x in people:
        who = C.person_link({"display_full": x.get("label") or "", "slug": x.get("slug") or ""})
        named.append(who + (f", {esc(x['office'])}" if x.get("office") else ""))
    line = (", and ".join(named) if len(named) == 2 and any(x.get("office") for x in people)
            else " and ".join(named) if len(named) < 3 else and_list(named))
    return f'<p class="spres">Presiding over the {CHAMBER[body]} during the day: {line}.</p>'


REC_TERM = ("OTP", "OTPA", "ITL", "IS")


def rec_said(words, code, esc):
    """A recommendation in the site's words with the record's abbreviation,
    marked for its popover, where it is one of the four a reader meets
    everywhere (app.js recSaid)."""
    return esc(words or "") + (f" ({C.term_mark(code, code)})" if code in REC_TERM else "")


def recommendation_html(r, body, term, codes, esc):
    """The committee recommendation the chamber acted on that day (the
    person, 9 October 2026, v15: "each bill's card shows the committee's
    recommendation"), from the bill's own docket (recommendation_on): the
    committee, linked to its page, what it recommended and by what vote,
    and the minority's."""
    if not r:
        return ""
    cmte = r.get("committee") or ""
    who = C.cmte_link(f"{CHAMBER[body]} {cmte}", term, codes) if cmte else "The committee"
    tally = (f", {r['yeas']}\u2013{r['nays']}" if r.get("yeas") is not None
             and r.get("nays") is not None else "")
    amd = f" with amendment {esc(r['amendment'])}" if r.get("amendment") else ""
    minority = (f"; a minority, {rec_said(r['minority'], r.get('minority_code'), esc)}"
                if r.get("minority") else "")
    return (f'<p class="drec">{who} recommended {rec_said(r.get("recommendation"), r.get("code"), esc)}'
            f"{amd}{tally}{minority}.</p>")


def day_players(body, date, vids, esc):
    """ONE PLAYER PER LIVESTREAM (the person, 9 October 2026, item 6: "so
    timestamps tie to that meeting and several clips can be opened at
    once"), for the recordings the day's bills were taken up in, each moved
    only by the times on its own bills' cards. None for the consent calendar
    (v3).

    WITHOUT A LINE SAYING SO (the owner, 24 October 2026: "You can remove the
    sentence below the video player: 'the times on the cards move this
    player'"). The times on the cards still move it (moment_html)."""
    out = []
    for vid in vids:
        pid = f"s{date.replace('-', '')}_{re.sub(r'[^\w-]', '', vid)}"
        title = f"Recording of the {CHAMBER[body]}, {words(date)}"
        out.append(f'<div class="player" data-player="{esc(pid)}">'
                   f'<button type="button" class="pstub" data-title="{esc(title)}" '
                   f'data-embed="{esc(vid)}|0|{esc(pid)}"><span>{C.icon("play")}</span>'
                   "<span>Play the recording</span></button>"
                   f'<div class="pbar"><span class="pwho"><b>The {CHAMBER[body]}</b> &middot; '
                   f"{esc(words(date))} &middot; Session Day</span>"
                   f'<a href="https://www.youtube.com/watch?v={esc(vid)}" target="_blank" '
                   'rel="noopener">On YouTube</a></div></div>')
    return "".join(out)


def moment_html(m, date, esc, did=""):
    """A bill's moment in the day's recording: the time its own Hearings tab
    opens the player at, and the vote it ends on (build_site_v2.floor_moment),
    as buttons that move the day's player for that recording. `did` is what
    the chamber did to the bill that day (did_chip), after them."""
    pid = f"s{date.replace('-', '')}_{re.sub(r'[^\w-]', '', m['v'])}"
    out = (f'<button type="button" class="jump" data-seek="{esc(pid)}|{int(m["from"])}" '
           f'aria-label="Play from {hms(m["from"])}">{C.icon("play")}{hms(m["from"])}</button>')
    if m.get("end") is not None and m["end"] > m["from"]:
        word = "the vote" if m.get("s") == "floor_precise" else "ends"
        out += (f'<button type="button" class="jump" data-seek="{esc(pid)}|{int(m["end"])}">'
                f"{hms(m['end'])} {word}</button>")
    if did:
        out += f'<span class="mdid">{did}</span>'
    return f'<span class="mjumps">{out}</span>'


def did_chip(items, bill, body):
    """WHAT THE CHAMBER DID TO THE BILL ON THIS DAY, beside its moment (the
    owner, 8 November 2026): the chip of the vote that says what the day did
    to it (deciding, which the day's index reads too) and the vote as
    counted, "(202\u2013169)", the shape the home page's Latest activity
    gives a committee's report (build_pages.did_html). Only `items`, the
    day's own votes: never another day's. "" where the day recorded no
    vote with an outcome (a voice vote carries no tally, so none is shown)."""
    got = deciding(items, bill, body)
    if got is None:
        return ""
    it, _k, chp = got
    if it.counted and it.yeas is not None and it.nays is not None and chp.endswith("</span>"):
        chp = (chp[:-len("</span>")]
               + f' <span class="latvote">({it.yeas}\u2013{it.nays})</span></span>')
    return chp


def motion_chip(it, bill, body):
    """(the record's words for the motion, motions.classify's reading of
    them, the chip saying what the vote did): one vote's chip as its card
    draws it. vote_html draws the card's from this, and the day's index
    (day_outcome) says each bill's outcome from it, so the two cannot
    disagree. The chip is "" where the record names no motion, and
    components.vote_chip's "" where the outcome is not on record."""
    words_ = (it.action or "").strip()
    k = MO.classify(words_, bill, body, C.WORDBOOK["votes"]["motions"])
    chp = C.vote_chip(k["mk"], it.carried, bill, k["mf"]) if words_ else ""
    return words_, k, chp


# THE DAY'S INDEX (the owner, 24 October 2026: "On session day pages, it
# would be nice to have some sort of index on the left side below the video
# for each action and bill so you can more quickly look for the bill you're
# trying to find. It could be something brief for each bill like just the
# number and the vote outcome of whether it passed or not along with other
# section titles like how the day began, excused for the day, unanimous
# consent, and so on. The header above the embedded video player 'The Day in
# Order' should also remain on the sidebar as you scroll down.")
#
# A BILL'S LINE SAYS WHAT ITS CARD SAYS, SHORTER. The word is the one after
# the colon of a vote chip on the card ("Motion Passed: Bill Killed" is
# "Killed"), with the measure's noun dropped from its front because the
# number beside it already says which kind of measure it is; a chip with
# nothing after the colon is said whole ("Motion Failed"). Never the
# motion's own "Passed": a motion to kill the bill that carried is a bill
# killed, and "HB 1 Passed" would say the opposite of what happened to it
# (the reason the motion is the heading of every vote on the card, above).
#
# WHICH OF THE CARD'S VOTES. The day's last vote that decided something
# about the bill and carried: the Ought to Pass that followed a failed
# Inexpedient to Legislate, the tabling, the bill passed with changes after
# its amendment was adopted. Not the motions about the debate or an
# amendment (ASIDE), and not a reconsideration that failed, which left the
# vote before it standing: 655 cards of the build of 24 October 2026 end on
# one, and "Earlier Vote Stands" would have been their bills' line. Where
# nothing carried, the last failed vote that says what its failing did
# ("Veto Sustained", "Stays on the Table"); then the last vote of any kind,
# which is "Earlier Vote Stands" where that is all the day did; and no word
# at all where the card has no vote with an outcome on record. Measured on
# that build: 51,819 lines on 1,595 days, every one a word of its card's.
ASIDE = frozenset({
    "table_amendment", "table_motion", "committee_amendment", "floor_amendment",
    "amendment", "enrolled_amendment", "suspend_rules", "previous_question",
    "limit_debate", "divide", "part", "uphold_ruling", "member_continue",
    "print_debate", "reprimand", "unnamed", "waive_referral"})


def chip_text(chp):
    """A chip's words, out of its markup:
    chip_text(C.vote_chip("itl", True, "HB1")) -> "Motion Passed: Bill Killed"."""
    return _unescape(re.sub(r"<[^>]+>", "", chp or "")).strip()


def outcome_word(chp, bill, carried):
    """(word, classes) for a bill's line in the day's index, from one vote
    chip as its card draws it (motion_chip). The word is the chip's after
    its colon, the measure's noun dropped from its front; the colour the
    one the page already gives that word -- the consent calendar's groups
    (Passed, Killed, Sent to Interim Study, Sent Back to Committee, Adopted)
    and a bill's own six (Tabled, Withdrawn, Became Law ...) -- and
    otherwise the vote chip's own, green where the motion passed and red
    where it failed."""
    said = chip_text(chp)
    if not said:
        return "", ""
    word = said.split(": ", 1)[1] if ": " in said else said
    prefix = re.match(r"[A-Z]+", str(bill or "").upper())
    noun = next((n for n, ps in C.WORDBOOK["votes"]["nouns"].items()
                 if prefix and prefix.group(0) in ps), "")
    if noun and word.startswith(noun + " "):
        word = word[len(noun) + 1:]
    cls = (CONSENT_CLASS.get(word) or C.WORDBOOK["chips"]["chip"].get(word)
           or ("pass" if carried else "fail"))
    return word, cls


def deciding(items, bill, body):
    """(item, motions.classify's reading, chip) of the vote that says what
    `items` did to the bill, read as above (ASIDE): the last that decided
    something and carried, else the last failed one whose chip says what
    its failing did, else the last with an outcome; None where none has an
    outcome on record. The day's index reads it over all of a bill's cards
    (day_outcome), a card's closing line over that card's (card_meaning)."""
    votes = []
    for it in items:
        _w, k, chp = motion_chip(it, bill, body)
        if chp:
            votes.append((it, k, chp))
    fate = [v for v in votes if (v[1].get("mk") or "") not in ASIDE]
    carried = [v for v in fate if v[0].carried]
    stood = [v for v in fate if not v[0].carried and (v[1].get("mk") or "") != "reconsider"
             and ": " in chip_text(v[2])]
    return (carried or stood or votes or [None])[-1]


def day_outcome(items, bill, body):
    """(word, classes, the chip it is said from) for a bill's line in the
    day's index: every vote it had that day, across every card it has,
    read as above (ASIDE). ("", "", "") where none has an outcome on
    record."""
    got = deciding(items, bill, body)
    if got is None:
        return "", "", ""
    word, cls = outcome_word(got[2], bill, got[0].carried)
    return word, cls, got[2]


def card_anchor(bill, used):
    """A card's id on the page, for the day's index and for a link from
    anywhere: "HB1601", the bill as the card's data-id and the bill search's
    "#HB1601" name it; "HB1601-2" for its second card that day (HB 1633 was
    tabled and taken off the table either side of another bill's roll call
    on 13 June 2024), and so on. `used` is the ids already given on the
    page, and takes this one."""
    base = re.sub(r"[^A-Z0-9]", "", str(bill or "").upper()) or "BILL"
    a, n = base, 1
    while a in used:
        n += 1
        a = f"{base}-{n}"
    used.add(a)
    return a


def anchored(card, anchor, at=""):
    """A card as components.bill_card drew it, with its id on the page (and
    data-at, a later card's pointer to the bill's first) after its classes,
    so it still opens as every card does."""
    head, sep, rest = card.partition(' data-id="')
    assert sep and head.startswith("<article ") and ">" not in head, (
        f"a card that is not an article with its bill in data-id: {card[:60]}")
    return f'{head} id="{anchor}"{at}{sep}{rest}'


# Where render() writes the day's index once every section is known, and how
# it reads a section's id and heading off what components.section wrote.
DAY_INDEX = "<!--day-index-->"
SECTION_HEAD = re.compile(r'<section class="w4" id="([^"]+)"><h2 class="w4h">([^<]*)</h2>')


def _unescape(s):
    import html as _html
    return _html.unescape(s)


def here(body, date, anchor):
    """A link to a place on a session day's own page, by the page's address:
    every page carries <base href="/">, so a bare "#HB1601" would go to the
    home page. "session/H/2026-03-11.html#HB1601", which shell.clean_links
    writes as the address the host serves the page at."""
    return f"session/{body}/{date}.html#{anchor}"


def day_index(parts, bills, esc, body="H", date=""):
    """THE DAY'S INDEX, under the player (the owner, 24 October 2026; see
    ASIDE, above): a nav landmark holding a fold, "On this page", of the
    page's sections in their order, each a link to its heading, and under
    the Day in Order one line a bill, in the day's order -- its number and
    its outcome, a link to its card. `parts` is [(id, heading)], `bills`
    [(card id, number, word, classes)], one a bill however many cards it
    has; `body` and `date` name the page the links are on (here). Shut as
    written: app.js opens it beside the cards on a wide screen, and on a
    phone it stays one line above them until it is asked for (.dayidx)."""
    lines = []
    for sid, head in parts:
        sub = ""
        if sid == "order" and bills:
            sub = '<ol class="dibills">' + "".join(
                f'<li><a href="{esc(here(body, date, a))}"><span class="dinum" translate="no">'
                f'{esc(n)}</span>' + (" " + C.chip(w, "dichip " + c) if w else "") + "</a></li>"
                for a, n, w, c in bills) + "</ol>"
        lines.append(f'<li><a href="{esc(here(body, date, sid))}">{esc(head)}</a>{sub}</li>')
    n = len(bills)
    count = f'<span class="dicount">{n} bill{"" if n == 1 else "s"}</span>' if n else ""
    return ('<nav class="dayidx" id="dayidx" aria-label="On this page">'
            '<details class="difold"><summary><span class="dilab">On this page</span>'
            f'{count}<span class="dinow" aria-hidden="true"></span>'
            '<span class="cmcaret" aria-hidden="true"></span></summary>'
            f'<ol class="dilist">{"".join(lines)}</ol></details></nav>')


# WHO SPOKE, AND WHICH VOTE THEY URGED (the owner, 24 October 2026: "One
# thing that may help for clarity is identifying which speaker supported the
# yes vote and which supported the no vote, rather than solely saying they
# spoke for or against the motion"). The journal records a member as speaking
# in favor of the question before the House or against it, and that question
# is the head straight above the names (THE MOTION IS THE HEADING), so a
# member for it asked the House to vote yes on that head, and a member
# against it to vote no: on an Inexpedient to Legislate, yes is to kill the
# bill. The journal's own terms stay first, so the label still says what the
# record says; the vote each side asked for follows, in words a reader cannot
# take the wrong way round.
SPOKE = {"for": "Spoke for the motion, urging a yes vote",
         "against": "Spoke against the motion, urging a no vote"}

# THE MOVER WHO WAS THE ONLY SPEAKER, IN ONE LINE (the audit of 25 October
# 2026, S2): "Moved by Rep. John Hunt (R - Ches 14), who spoke for it, urging
# a yes vote." The card said "Moved by Rep. John Hunt (R - Ches 14)." and
# then, under "Spoke for the motion, urging a yes vote", the same member
# again -- on 21 May 2026 for nine bills in a row. Only where the mover is
# the one member named on the motion, on its side; any other speaker keeps
# the rows and their labels (SPOKE), the mover among them.
MOVER_SPOKE = "who spoke for it, urging a yes vote"


def mover_alone(it, mine, body, members):
    """Whether the motion's mover is the one member who spoke on it, and for
    it: `mine` is speakers_for's {"for": [...], "against": [...]}. One member
    by the roster where the names resolve (Members.slug: the docket's "Rep.
    Hunt" and the journal's "J. Hunt" are one member where the roster takes
    both to one slug), and by the same words where neither does; a name only
    one of them resolves is not taken for the other."""
    if not it.mover or mine["against"] or len(mine["for"]) != 1:
        return False
    a = re.sub(r"^(?:Rep|Sen)\.\s+", "", it.mover).strip()
    b = re.sub(r"^(?:Rep|Sen)\.\s+", "", mine["for"][0]).strip()
    sa, sb = members.slug(body, a), members.slug(body, b)
    if sa or sb:
        return sa == sb
    return a.lower() == b.lower()


# THE CLERK'S WORDS, AND ONLY WHERE THEY SAY MORE (the owner, 24 October
# 2026: "I'm not sure what this section on the session page means, whether
# that's the original phrasing or something else: 'In the record: House
# Concurs with Senate Amendment 2026-1622s' but currently it's somewhat
# redundant or in the wrong place"). It is the original phrasing: the
# record's own words for the motion, which motions.classify keeps wherever
# they differ from the approved head by more than case and an amendment
# number (mrec), and which the card printed under every such head -- 28,724
# times on the build of 24 October 2026, most of them the head's own motion
# in the clerk's spelling: "Concur" under "Concur with the Amendment", "Laid
# on Table" under "Lay on the Table", "Accedes to House Request for Committee
# of Conference" under "Accede to the Request for a Committee of Conference".
#
# On a bill's card they are now kept only where a word of them says what
# nothing else on the vote does -- a day ("Special Order to 03/11/1993"), a
# purpose ("Suspend Rules for hearing"), what was reconsidered ("Reconsider
# ITL"), a step the head does not name ("Vacated from Committee and Laid on
# Table"), a member the card does not name as the mover -- and they go at the
# foot of the motion, under its ring, labelled as whose words they are. The
# words are compared with everything the vote's block says (clerk_adds), so
# the rule is one rule and not a list of the clerk's phrasings. On that
# build it keeps 13,422 of the 28,724 lines: most of them a day or a place
# in the calendar a special order set (2,776), a rule suspended and what for
# (1,363), an amendment's number in a form the head's number does not read
# ("Ought to Pass with Amendment 1718s, NT"), and a member the card does not
# name. The votes on no bill keep their "In the record" line as it was:
# there it is the only place the roll-call file's question is given, and the
# section's note says what it is.
CLERK_LABEL = "In the clerk&rsquo;s words:"
# One word, however the clerk spelled it: "Laid" is lay, "Req" request,
# "Conf Comm" a committee of conference; "Take from Table" is the motion the
# head calls "Remove from the Table (Take the bill back up)".
_CLERK_SAME = {
    "laid": "lay", "tabled": "table", "concurred": "concur", "acceded": "accede",
    "referred": "refer", "rereferred": "rerefer", "recommitted": "recommit",
    "requested": "request", "req": "request", "reqs": "request", "am": "amendment",
    "amend": "amendment", "amended": "amendment", "amdt": "amendment", "amd": "amendment",
    "comm": "committee", "cmte": "committee", "conf": "conference",
    "reconsideration": "reconsider", "reconsidered": "reconsider",
    "suspension": "suspend", "suspended": "suspend", "susp": "suspend",
    "introduction": "introduce", "introduced": "introduce", "ordered": "order",
    "take": "remove", "taken": "remove", "removed": "remove", "adopted": "adopt",
    "adoption": "adopt", "passed": "pass", "passage": "pass", "vacated": "vacate",
    "postponed": "postpone", "overridden": "override", "printed": "print",
    "upheld": "uphold", "divided": "divide", "division": "divide", "withdrawn": "withdraw"}
# Words that carry nothing of their own here: the little words, the members'
# titles, and the chambers' names -- the page names its chamber, and a
# concurrence's gloss already says whose changes it accepts.
_CLERK_FILL = frozenset(
    "a an and as at be by for from in into is it its of on or that the this to with "
    "motion moved moves move rep reps sen sens representative representatives senator "
    "senators house senate".split())
# What a motion's own name implies and its head leaves unsaid: a
# nonconcurrence is with the other chamber's amendment, an interim study is
# a referral, and a refusal to accede refuses a request for a conference.
_CLERK_IMPLIED = {"nonconcur_conference": {"amendment"}, "is": {"refer"},
                  "refuse_accede": {"request", "committee", "conference"}}
# How the vote was taken, which the count's line says.
_CLERK_KIND = {"RC": {"rc", "roll", "call"}, "DV": {"dv", "div", "divide"},
               "VV": {"vv", "voice"}}


def _clerk_words(s):
    """The words of `s` that say something, each in one form (_CLERK_SAME)."""
    s = (s or "").lower()
    s = re.sub(r"\bw/\s*", " with ", s)
    s = re.sub(r"\bc\s*of\s*c\b|\bcofc\b", " committee conference ", s)
    s = re.sub(r"\bnon[\s-]*concur", "nonconcur", s)
    s = re.sub(r"\bre[\s-]*refer", "rerefer", s)
    s = re.sub(r"\bre[\s-]*commit", "recommit", s)
    out = set()
    for w in re.findall(r"[a-z0-9]+", s):
        w = _CLERK_SAME.get(w, w)
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = _CLERK_SAME.get(w[:-1], w[:-1])
        if w not in _CLERK_FILL:
            out.add(w)
    return out


def clerk_adds(it, bill, k, head, amds=()):
    """Whether the clerk's words for a vote (k["mrec"]) say anything its
    block does not already (CLERK_LABEL): a word left once the head and its
    gloss, the amendment numbers beside it, the bill's own number, the
    member the block names as the mover, how the vote was taken, and what
    the motion's name implies are taken out of them.

        "House Concurs with Senate Amendment 2026-1622s" under "Concur with
        the Amendment (Accept the other chamber's changes) 2026-1622s"  -> False
        "Special Order to 03/11/1993" under "Special Order (Take the bill
        up at a set time)"                                              -> True
    """
    words = AMENDMENT_NUMBER.sub(" ", k.get("mrec") or "")
    said = _clerk_words(_unescape(re.sub(r"<[^>]+>", " ", head or "")))
    spaced = re.sub(r"^([A-Z]+)(\d)", r"\1 \2", bill or "")
    said |= _clerk_words(f"{bill} {spaced} fn local")
    for a in amds or ():
        said |= _clerk_words(a)
    if it.mover:
        said |= _clerk_words(it.mover)
    if getattr(it, "wo", False):
        said |= {"without", "objection"}
    said |= _CLERK_KIND.get(it.kind, set()) | _CLERK_IMPLIED.get(k.get("mk") or "", set())
    return bool(_clerk_words(words) - said)


# THE CLOSING LINE (the owner, 24 October 2026: "There should be a line at
# the bottom of every bill card on session day pages that explains all of the
# votes that were held and what that means for the bill, similar to what is
# in the narrative summary tab for bills, but isolated to the specific actions
# from that day").
#
# ONE SENTENCE A VOTE, IN THE HISTORY'S OWN WORDS. A bill's How It Got Here is
# narrative.py's: a sentence for each row of its docket (describe), and where
# that sentence reads a motion it reads it by narrative.RECOMMENDATION -- Ought
# to Pass is "voted to pass it", Inexpedient to Legislate "voted to kill it",
# a failed one "rejected a motion to kill it" -- with the count as "on a roll
# call 187–152" (narrative.VOTE_KIND). The card says each of its votes in
# those words, from those tables, so the card and the history cannot tell one
# vote two ways; an amendment and a veto are said as the history's sentences
# for them say one. The day is the page's, so it is not repeated; nor is the
# mover of a vote the card draws, whom its block names. The amendments the
# day voted by voice or division, which no card draws, are said too -- they
# are among "all of the votes that were held" -- with the history's "offered
# by" (card_rows, row_said). preflight holds the line to the history on days
# made from rows of the record (_session_closing_line); on the build of 24
# October 2026, 41,264 of the 41,675 readings the bills' histories make of a
# floor vote on a day with a card were said by its card in the same words,
# and the rest were of votes no card draws (the consent calendar's) or of a
# motion the card's head reads more closely than the history's opening words
# do ("Lay Amendment on Table").
#
# WHERE THE HISTORY ONLY QUOTES THE CLERK, THE CARD READS THE MOTION. describe()
# reads a motion only by how its words open, and quotes the rest: "the House
# adopted “House Concurs with Senate Amendment 2026-1718s”", "failed “Remove
# from Table”", "adopted “Lay HB1061 on Table”". The card has read those
# already (motions.classify, its head), so a concurrence is said in the
# history's own words for one (NARRATIVE_KEY: "agree to the other chamber's
# changes"), a tabling in its words for a tabling, and a motion the history
# has no words for in the plain words of its head's gloss (VOTE_SAID). A
# motion no row of the vote words names -- the older days' shorthand, "Conf
# Comm Report", "OT3rdg" -- is quoted as the history quotes it, and a question
# the record does not name is said to be one: nothing is made up for either.
#
# THEN WHAT IT MEANS, AND ONLY WHAT THE RECORD SETTLES (card_meaning). The
# vote that decided the card (deciding, the day's index's reading), and what
# that vote does by the chambers' own rules: a bill its own chamber passes
# goes to the other; one the second chamber changes goes back to the first;
# one both have passed alike goes to the Governor -- or a CACR to the voters,
# by the stops of its own rail -- and a passage the chamber follows with a
# referral to a second committee goes there first (second_committee). Held to
# what each bill's own history did next, on the build of 24 October 2026 the
# sentence was so on 26,462 of the 26,505 cards that say where a bill went:
# of the other 43, the chamber reconsidered or recalled the vote on a later
# day on 23, the record holds nothing later at all on 14 (concurrent
# resolutions the Senate never took up, most of them), and on 6 a step the
# docket never entered came between (HB 1665 of 2022's referral to Finance)
# or the Senate set the bill aside before its third reading. preflight's
# days made here hold the rules. Where the history has a note for the
# motion (narrative.NUANCE: a tabling, an interim study) the note is the
# meaning. Whatever turns on what the other chamber does later is said as the
# condition it is ("If the Senate agrees, ..."), or not at all: a
# nonconcurrence, a kill, a re-referral, a special order are their own
# sentence and nothing more.
#
# EACH SENTENCE IS ONE TEMPLATE WITH ITS PLACES NAMED (CLOSING), and each
# phrase that fills a place comes from a table of its own, so the Spanish
# session days, when there are some, can say them through i18n.say() with
# the English beside each key ("session.close.voted", ...), as every other
# translated sentence is said; nothing is pieced together from another
# sentence's words.
# The tables are src/pages/words/closing.json's (5 November 2026), which the
# browser reads too, so the live session page says a day's votes in these
# same words: sentences, who, after, left, narrative_key, vote_said and
# nuance_of.
CLOSING = C.WORDBOOK["closing"]["sentences"]
# The places' words that are themselves a choice of words. An amendment no
# report of the chamber names is one offered on the floor, as the history
# calls it (narrative.whose_amendment: "any other is one offered on the
# floor"), whatever the row's own word.
CLOSING_WHO = C.WORDBOOK["closing"]["who"]
CLOSING_AFTER = C.WORDBOOK["closing"]["after"]
CLOSING_LEFT = C.WORDBOOK["closing"]["left"]

# The history's own verb for a motion, by the card's reading of it: the row
# of narrative.RECOMMENDATION that names the same motion. A key that is not
# here has no words in the history but a quotation, and is said by VOTE_SAID.
NARRATIVE_KEY = C.WORDBOOK["closing"]["narrative_key"]
# A motion the history has no words for, said in the plain words of its
# head's gloss (votes.json), as the history says a motion: "voted to ...",
# "rejected a motion to ...". {committee} is the committee the motion names.
VOTE_SAID = C.WORDBOOK["closing"]["vote_said"]
OTHER = {"H": "S", "S": "H"}
# What the history's two notes say (narrative.NUANCE), by the motion.
NUANCE_OF = C.WORDBOOK["closing"]["nuance_of"]
# The motions that pass a bill in a chamber; the card's chip says "Bill
# Passed" for each.
PASSES = frozenset({"otp", "otpa", "third_reading", "final_passage", "order_third_reading"})
# Measures one chamber decides alone.
ONE_CHAMBER = re.compile(r"^(?:HR|SR|SSHR|HA|HCO|HBI)\d", re.I)


def _say(key, **vals):
    """CLOSING[key] with its places filled (i18n.fill's rule, in English)."""
    s = CLOSING[key]
    for k, v in vals.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def said_how(it):
    """How a vote was taken, as the history says it: " on a roll call
    187–152", " on a division vote 181–148", " on a voice vote", or
    " without objection" where the Journal says so (vote_html)."""
    if getattr(it, "wo", False):
        return " without objection"
    vk = (NR.VOTE_KIND.get(it.kind) or (None,))[0]
    if not vk:
        return ""
    return f" on a {vk}" + (f" {it.yeas}–{it.nays}" if it.counted else "")


def vote_said(it, bill, body, left="", events=(), third=True):
    """One vote of a card as its closing line says it (THE CLOSING LINE).
    `left` is narrative.passage_left_pending's word for the day where the
    chamber tabled the bill with its passage pending; `events` the bill's
    history, which says whose an amendment is (whose); `third` false where
    the card draws the third reading as a vote of its own."""
    words_, k, _chp = motion_chip(it, bill, body)
    mk = k.get("mk") or ""
    chamber = CHAMBER[body]
    how = said_how(it)
    done = {True: "adopted", False: "rejected", None: "open"}[it.carried]
    if it.veto:
        tally = f" {it.yeas}–{it.nays}" if it.counted else ""
        vk = (NR.VOTE_KIND.get(it.kind) or (None,))[0]
        on = f" on a {vk}" if vk else ""
        key = {True: "overridden", False: "sustained", None: "override_open"}[it.carried]
        return _say(key, chamber=chamber, tally=tally, how=on)
    if not words_ or mk == "unnamed":
        return _say("unnamed_" + done, chamber=chamber, how=how)
    if mk in CLOSING_WHO or mk == "enrolled_amendment":
        amds = amendment_numbers(words_)
        num = f" ({', '.join(amds)})" if amds else ""
        if mk == "enrolled_amendment" and it.carried:
            return _say("enrolled", num=num, how=how)
        who = CLOSING_WHO.get(mk) or "An enrolled bill amendment"
        if mk in ("amendment", "floor_amendment") and len(amds) == 1:
            who = WHOSE_SAID.get(whose(amds[0], body, events), who)
        return _say("amd_" + done, who=who, num=num, how=how, by="")
    if left and it.carried and mk in ("otp", "otpa", "otp_finance", "otpa_finance"):
        return _say("pending", chamber=chamber, how=how, left=CLOSING_LEFT.get(left, ""),
                    amended=" with an amendment" if mk.startswith("otpa") else "")
    verb = NR.RECOMMENDATION.get(NARRATIVE_KEY.get(mk, ""))
    if not verb:
        fill = k.get("mf") or {}
        said = VOTE_SAID.get(f"{mk}_to" if mk == "vacate_referral" and fill.get("Committee")
                             else mk)
        verb = said.replace("{committee}", fill.get("Committee", "")) if said else None
    if not verb and not mk:
        # Words no row of the vote words names, which the history reads by
        # how they open, as describe() reads every floor row: "Adopt" on a
        # bill (HB 413, 2 March 1989), "Ought to Pass" on an HBI.
        low = NR.split_mover(words_)[0].lower()
        verb = next((v for r, v in NR.RECOMMENDATION.items() if low.startswith(r)), None)
    if not verb:
        return _say("quoted_" + done, chamber=chamber, words=words_, how=how)
    needed = needed_words(it)
    if needed:
        return _say("rejected_short", chamber=chamber, verb=verb, how=how, needed=needed)
    key = {True: "voted", False: "rejected", None: "open"}[it.carried]
    # The Senate's line that orders the bill to its third reading as it
    # passes it ("Ought to Pass: MA, VV; OT3rdg"), as the history tells the
    # line (narrative.OT_RDG), where the card draws no third reading of its
    # own.
    if third and it.carried is not None and NR.OT_RDG.search(it.raw or ""):
        key += "_third"
    return _say(key, chamber=chamber, verb=verb, how=how)


def whose(num, body, events):
    """"committee" or "minority" where one of the bill's own reports in
    `body` names amendment `num`, else None: the history's reading of whose
    amendment a bare or a floor amendment row moves (narrative.
    whose_amendment), from the same rows and with its own functions, so the
    card calls an amendment what the history calls it."""
    mine = NR.amend_keys(num)[:1]
    if not mine:
        return None
    for e in events or ():
        if (e.get("type") == "report" and not e.get("cancelled")
                and (e.get("body") or "").strip().upper() == body
                and any(NR.same_amendment(k, mine[0]) for k in NR.amend_keys(e.get("raw")))):
            return "minority" if NR.report_side(e.get("side")) == "Minority" else "committee"
    return None


WHOSE_SAID = {"committee": "The committee's amendment",
              "minority": "The committee minority's amendment"}


def needed_words(it):
    """"three-fifths" or "two-thirds" where a motion failed with more yeas
    than nays because it needed that much, as its ring's threshold says
    (Item.fifths, Item.need); "" otherwise. A CACR's 181–156 is no
    majority's failure, and a reader who sees only the count would think
    it carried."""
    if it.carried is not False or not it.counted or it.yeas <= it.nays:
        return ""
    if it.fifths:
        return "three-fifths"
    tot = it.yeas + it.nays
    if it.need and it.need == -(-tot * 2 // 3):
        return "two-thirds"
    if it.need and it.need == -(-tot * 3 // 5):
        return "three-fifths"
    return ""


def row_said(e, body, events=()):
    """An amendment the day voted by voice or division, which no card draws
    (amendments_on_sittings), in the history's sentence for one: whose it
    was (the docket's own word, or whose), its number, who offered it, and
    how it went."""
    v = amendment_vote(e)
    if v is None:
        return ""
    kind = (e.get("amend_kind") or "").strip().lower()
    num = (e.get("amendment") or "").strip()
    if kind in ("amendment", "floor amendment", "flam") and num:
        kind = {"committee": "committee amendment",
                "minority": "minority amendment"}.get(whose(num, body, events), kind)
    num = f" ({num})" if num else ""
    vk = (NR.VOTE_KIND.get((e.get("vote_kind") or "").strip().upper().rstrip(".").replace(
        "DIV", "DV")) or (None,))[0]
    how = (f" on a {vk}" if vk else "") + (f" {v['yeas']}–{v['nays']}"
                                          if vk and "yeas" in v else "")
    # A vote on part of it says how that part went (session_days.
    # amendment_carried says nothing of the whole for one).
    result = (session_days.ADOPTED.get((e.get("motion") or "").strip().upper())
              if e.get("part") else session_days.amendment_carried(e))
    done = {True: "adopted", False: "rejected", None: "open"}[result]
    if "enrolled" in kind:
        return _say("enrolled", num=num, how=how) if done == "adopted" else ""
    # In the history's own order of asking (narrative.describe).
    who = ("The committee's amendment" if "committee" in kind
           else "The committee minority's amendment" if kind == "minority amendment"
           else "A floor amendment")
    if e.get("part"):
        of = "the floor amendment" if who == "A floor amendment" else who[0].lower() + who[1:]
        who = ("The rest of " if e.get("part") == "rest" else "Part of ") + of
    mover = NR.MOVER_VERB.sub("", (e.get("mover") or "").strip())
    by = f", offered by {mover}," if mover else ""
    return _say("amd_" + done, who=who, num=num, by=by, how=how)


def changed_here(events, body, date, entry):
    """"conference" where the bill's history has a committee of conference
    by `date`; "changed" where the chamber changed the bill's text since it
    came to it (AMENDED_ROW): an amendment of its own adopted -- not an
    enrolled bill's correction -- by the bill's history or among the day's
    votes (`entry`, day_record's, which holds the amendments voted by voice
    or division that no card draws); else ""."""
    live = [e for e in events or () if not e.get("cancelled")
            and (e.get("date") or "")[:10] <= date]
    if any(CONFERENCE_ROW.search(e.get("raw") or "") and e.get("type") != "hearing"
           for e in live):
        return "conference"
    came = max(((e.get("date") or "")[:10] for e in live
                if e.get("type") == "introduced" and (e.get("body") or "").upper() == body),
               default="")
    for e in live:
        if (e.get("body") or "").upper() != body or (e.get("date") or "")[:10] < came:
            continue
        if e.get("type") == "amendment":
            if ("enrolled" not in (e.get("amend_kind") or "").lower()
                    and session_days.amendment_carried(e)):
                return "changed"
        elif e.get("type") in ("floor", "other") and any(
                AMENDED_ROW.search(c) and not FAILED_CLAUSE.search(c)
                and not re.search(r"\benroll", c, re.I)
                for c in (e.get("raw") or "").split(";")):
            return "changed"
    if any(v.get("amendment_kind") and v.get("result") == "adopted"
           and "enrolled" not in v["amendment_kind"].lower()
           for v in (entry or {}).get("votes") or ()):
        return "changed"
    return ""


# A PASSAGE THAT SENDS THE BILL TO A SECOND COMMITTEE IS NOT THE LAST WORD OF
# ITS CHAMBER: "PASSED/ADOPTED; REF TO APPROP" (SB 105, 13 April 1989), "PASSED
# & REFERRED TO APPROPRIATIONS VV" (HB 295, 23 February 1989), "Ought to Pass:
# MA, VV; Refer to Finance Rule 4-5" and the House's own row, "Referred to
# Finance 02/19/2026". The card's chip says "Bill Passed" for each, as the
# vote words' row 1 does; the closing line says where the bill went, since the
# chamber votes on it again once that committee reports (the vote words' row
# 1a). Read clause by clause, so a motion to refer it that failed -- "REPS
# WHEELER & BURLING MOVED TO SUSP RULES TO REF TO FINANCE, ML RC(174-181)" (HB
# 211, 18 March 1997) -- refers nothing, and a referral the chamber waived is
# none either (SECOND_COMMITTEE and WAIVED, which day_record reads, know
# Finance and Ways and Means only; Appropriations was the House's second
# committee into the 1990s).
SECOND_REF = re.compile(r"\bref(?:er(?:red|s)?)?\.?\s+(?:it\s+)?(?:on\s+)?(?:to\s+)?(?:the\s+)?"
                        r"(?:house\s+|senate\s+)?(?P<c>[A-Za-z][^;(]*)", re.I)
SECOND_NAMED = re.compile(r"^(?:(?P<a>approp)|(?P<f>fin)|(?P<w>ways\s*(?:and|&)\s*means|w\s*&\s*m)"
                          r")\w*", re.I)
FAILED_CLAUSE = re.compile(r"\b(?:ML|MF|AF|AL|failed|fails|lost)\b", re.I)


def _days_between(a, b):
    """Days from ISO day `a` to ISO day `b`; a great many where either is
    not one."""
    try:
        return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days
    except ValueError:
        return 10 ** 6


def second_committee(items, events, body, date):
    """"Finance", "Ways and Means" or "Appropriations" where the chamber sent
    the bill on to that committee the day of these votes, "another" where
    it sent it to a committee the record names in its shorthand ("PASSED
    WITH AM AND REF TO EXEC DEPTS & ADMIN", HB 1313 of 25 January 1990, "...
    REF TO ED&A", HB 357 of 4 January 1996), else "" (SECOND_REF). The
    House's own row can be entered the next day ("Referred to Finance", HB
    215, the day after its passage of 18 February 2015): a referral row of
    the chamber's before anything else happens to the bill is the same
    referral. A referral reconsidered the same day is none ("SEN BLAISDELL
    MOVED TO RECONSIDER REF TO FIN, MA VV; 3RD READING MA VV", SB 708, 15
    February 1994)."""
    days = {date} | {it.entered for it in items if it.entered}
    raws = [it.raw for it in items if it.carried]
    mine = sorted((e for e in events or () if not e.get("cancelled")),
                  key=lambda e: (e.get("date") or "")[:10])
    for e in mine:
        d = (e.get("date") or "")[:10]
        if (e.get("body") or "").strip().upper() == body and e.get("type") in (
                "rereferred", "floor", "other") and (d in days or NR.row_day(e.get("raw"), "") in days):
            raws.append(e.get("raw") or "")
    last = max(days)
    after = [e for e in mine if (e.get("date") or "")[:10] > last]
    if after and (after[0].get("body") or "").strip().upper() == body \
            and after[0].get("type") == "rereferred" \
            and _days_between(last, (after[0].get("date") or "")[:10]) <= 7:
        raws.append(after[0].get("raw") or "")
    for raw in raws:
        if WAIVED.search(raw or "") or any(
                re.search(r"reconsider\w*\s+(?:the\s+)?ref", c, re.I) and not FAILED_CLAUSE.search(c)
                for c in (raw or "").split(";")):
            return ""
    for raw in raws:
        for clause in (raw or "").split(";"):
            m = SECOND_REF.search(clause)
            if not m or FAILED_CLAUSE.search(clause) \
                    or re.search(r"interim\s+study|\bstudy\b|reconsider", clause, re.I):
                continue
            n = SECOND_NAMED.match(m.group("c").strip())
            if n:
                return ("Appropriations" if n.group("a") else
                        "Finance" if n.group("f") else "Ways and Means")
            return "another"
    return ""


# A CHAMBER THAT CHANGED THE BILL SENDS IT BACK. The second chamber's
# passage goes to the Governor only where that chamber changed nothing since
# the bill came to it: no amendment of its own adopted (its rows, or a
# floor line's clause -- "COMM AM, AA VV; PASSED W/AM & REF TO APPROP", SB 152
# of 20 April 1989, which the House passed again on 9 May after
# Appropriations, and the Senate concurred), no passage "with amendment".
AMENDED_ROW = re.compile(r"\b(?:pass\w*|ought\s+to\s+pass|otp)\W*(?:adopted\W*)?(?:with|w/)\s*am"
                         r"|\bOTP\s*/\s*AM?\b|\bOTPA\b"
                         r"|\bam(?:end\w*)?\b[^;]{0,60}?\b(?:AA|adopted)\b", re.I)
# And a committee of conference settles the text itself: once the bill's
# history has one, a passage's meaning is the conference report's to say.
CONFERENCE_ROW = re.compile(r"\bconf(?:erence)?\b|\bc\s*of\s*c\b", re.I)


def card_meaning(items, bill, body, row, entry, events=(), date=""):
    """What the card's votes mean for the bill, in one sentence, or "" where
    the record does not settle it (THE CLOSING LINE)."""
    got = deciding(items, bill, body)
    if got is None:
        return ""
    it, k, _chp = got
    mk = k.get("mk") or ""
    chamber, other = CHAMBER[body], CHAMBER[OTHER[body]]
    if it.veto:
        if it.carried is None:
            return ""
        if it.law or it.overturned:
            said = session_days._consequence(it.action, it.carried, it.law, it.overturned)
            return (said[:1].upper() + said[1:] + ".") if said else ""
        if not it.carried:
            return _say("no_law")
        return _say("override_too", other=other) if mk == "override_first" else ""
    if not it.carried:
        return _say("stays_tabled") if mk == "untable" else ""
    if it.plain:
        # Nothing is said of what this motion did to the bill (Item.plain):
        # a roll call's question in the file's words, a passage left pending.
        return ""
    origin = (row.get("passage") or "")[:1] or (bill or "")[:1].upper()
    stops = [str(s[0] if isinstance(s, (list, tuple)) else (s or {}).get("stop", ""))[:1]
             for s in row.get("rail") or ()]
    after = next((CLOSING_AFTER[s] for s in stops if s in CLOSING_AFTER), "")
    two = not ONE_CHAMBER.match(bill or "") and origin in CHAMBER
    if mk in PASSES or mk in ("otp_finance", "otpa_finance"):
        committee = second_committee(items, events, body, date) or (
            (k.get("mf") or {}).get("Committee") if mk.endswith("_finance") else "")
        if committee == "another":
            return _say("second_other", chamber=chamber)
        if committee:
            return _say("second", chamber=chamber, committee=committee)
        if mk.endswith("_finance"):
            return ""
    if mk in PASSES:
        # A PASSAGE AFTER A TABLING THE CARD NEVER UNDOES is not one the
        # record settles: HB 50 was laid on the table 206-170 on 22 March
        # 2023 and its Ought to Pass with Amendment is entered after it, and
        # the bill died on the table.
        on_table = False
        for x in items:
            if x is it:
                break
            xk = motion_chip(x, bill, body)[1].get("mk")
            if x.carried and xk in ("table", "untable"):
                on_table = xk == "table"
        if not two or on_table:
            return ""
        if body == origin:
            return _say("to_other", other=other)
        was = changed_here(events, body, date, entry)
        if was == "conference":
            return ""
        if mk == "otpa" or was == "changed" or any(
                x.carried and motion_chip(x, bill, body)[1].get("mk") == "otpa" for x in items):
            return _say("back", origin=CHAMBER[origin], chamber=chamber)
        return _say("agreed", after=after) if after else _say("agreed_only")
    if mk == "concur" and two:
        return _say("agreed", after=after) if after else _say("agreed_only")
    if mk in ("nonconcur_conference", "request_conference"):
        return _say("conference_asked", other=other)
    if mk == "accede":
        return _say("conference_on")
    if mk == "conference_report" and two and after:
        return _say("conference_report", after=after)
    if mk == "untable":
        return _say("back_before", chamber=chamber)
    if mk in NUANCE_OF:
        return NR.NUANCE[NUANCE_OF[mk]]
    return ""


def card_rows(items, every, rows, bill, body):
    """The day's amendment rows ([(seq, event)], amendments_on_sittings)
    that fall among one card's votes: each goes before the first of the
    bill's votes of the day (`every`, in the day's order) its docket enters
    after it, as bill_votes places it, and so to the card that vote is on;
    one entered after them all, to the bill's last card. A row whose
    amendment the card already draws as a vote is not said twice."""
    mine = {id(x) for x in items}
    drawn = set()
    for it in items:
        if (motion_chip(it, bill, body)[1].get("mk") or "") in CLOSING_WHO:
            drawn.update(amendment_numbers(it.action))
    out = []
    for seq, e in sorted(rows or (), key=lambda x: x[0]):
        nxt = next((x for x in every if x.seq > seq), None)
        here = id(nxt) in mine if nxt is not None else bool(every) and id(every[-1]) in mine
        if here and (e.get("amendment") or "").strip() not in drawn:
            out.append((seq, e))
    return out


def closing_html(items, bill, body, row, entry, esc, events=(), date="", rows=()):
    """The card's closing line: each of its votes as the bill's history says
    one, then what they mean for the bill (THE CLOSING LINE). `rows` are the
    day's amendments the card does not draw that fall among its votes
    ([(seq, event)], card_rows): "all of the votes that were held", in the
    owner's words, are these too, each before the first of the card's votes
    its docket enters after it, as the day's data puts them (bill_votes).
    "" for a card with no vote."""
    held = NR.passage_left_pending(
        [((e.get("body") or "").strip().upper(),
          NR.row_day(e.get("raw"), (e.get("date") or "")[:10]), e.get("raw") or "")
         for e in events or () if not e.get("cancelled")])
    order = [(it.seq, it) for it in items]
    for seq, e in sorted(rows or (), key=lambda x: x[0]):
        at = next((i for i, (s, _x) in enumerate(order) if s > seq), len(order))
        order.insert(at, (seq, e))
    third = not any(motion_chip(x, bill, body)[1].get("mk") in ("order_third_reading",
                                                                 "third_reading")
                    for x in items)
    said = []
    for _s, it in order:
        if isinstance(it, dict):
            s = row_said(it, body, events)
        else:
            day = NR.row_day(it.raw, it.entered or date)
            s = vote_said(it, bill, body, left=held.get((body, day), "") if it.plain else "",
                          events=events, third=third)
        if s and s in said:
            # THE SAME WORDS FOR A SECOND VOTE ARE A SECOND VOTE, said "again"
            # as the history says one (narrative.told_again): the Senate that
            # tabled a bill, took it off and tabled it again that day.
            lead = f"The {CHAMBER[body]} "
            s = (s.replace(lead, lead + "again ", 1) if s.startswith(lead)
                 else NR.AGAIN_AMENDMENT.sub(r" was \1 again", s, count=1))
        if s:
            said.append(s)
    if not said:
        return ""
    mean = card_meaning(items, bill, body, row or {}, entry or {}, events, date)
    return (f'<p class="dsum"><span class="dsumlab">In short</span>'
            f'{esc(" ".join(said + ([mean] if mean else [])))}</p>')


def vote_html(it, bill, body, year, cards, members, esc, payloads, journal=None, key=None,
              spoke="", notes="", mover_spoke=False, motions=VP.SOURCE):
    """One motion of the day on a bill, in the approved vote words (the
    person, 8 October 2026): the motion's own name with only OTP, OTPA, ITL
    and IS abbreviated and a plain gloss; the chip saying what the vote did,
    coloured by its outcome; the count and how it was taken; who moved it,
    as the person in a sentence; the record's own words where they differ.
    A counted vote leaves its slot for the ring, which app.js draws -- for a
    roll call with its card on the bill's Votes tab, the Votes tab's own
    display, whose party rows show the members (v2: no new link) -- and the
    count stands in the HTML without it.

    ON A BILL'S CARD, IN THE ORDER THE OWNER ASKED FOR (24 October 2026:
    "spoke for the motion and spoke against the motion should show above the
    vote chart as well, but below the motion"): the head, the chip and the
    count, who moved it, then who spoke on each side (`spoke`, markup the
    caller made), then the ring, then the notes about the vote (`notes`),
    and last, small, the clerk's own words for the motion where they say
    something the head does not (clerk_adds). The returned block is left
    open, as it always was, for the caller to close. A vote on no bill, with
    the Journal's passage (`journal`) or without, keeps its own order and
    its "In the record" line under the count, as they were.

    `journal` is a vote on no bill's entry in journal_motions.json, where the
    Journal's words for it are shown (vote_passage): its head is then the
    motion the parser named, or the kind of question in the site's words
    (vote_passage.title), with the one-line summary under it where there is
    one, and the roll-call file's own words stay, always, as "In the record".

    An appeal of a ruling on a bill is headed "Uphold the Ruling of the
    Chair", with what the chair ruled under it where the Journal says (the
    owner, 23 October 2026: no "Back the presiding officer"). `motions` is
    the journal_motions.json both are read from (session_days.Day.motions),
    None for none."""
    words_, k, chp = motion_chip(it, bill, body)
    head = (C.vote_head(k["mk"], words_, k["mf"]) if words_
            else "On a question the record does not name")
    if journal:
        head = esc(VP.title(journal, motions) or "") or head
        if journal.get("line"):
            head += f'<span class="nbl">{esc(journal["line"])}</span>'
    elif k.get("mk") == "uphold_ruling":
        rul = getattr(it, "ruling", "") or (VP.ruling(rollcall_id(it.rc), motions)
                                            if it.rc else "")
        if rul:
            head += f'<span class="nbl">{esc(rul)}</span>'
    amds = amendment_numbers(words_)
    amd = f' <span class="ramd">{esc(", ".join(amds))}</span>' if amds else ""
    tally = f" <b>{it.yeas}\u2013{it.nays}</b>" if it.counted else ""
    how = f" on a {esc(it.kind_words)}" if it.kind_words else ""
    # BY THE JOURNAL'S OWN WORDS (the owner, 23 October 2026): a motion the
    # Journal says was carried "without objection" says so, not "voice vote".
    if getattr(it, "wo", False):
        how = " without objection"
    moved = ""
    if it.mover:
        nm = it.mover.replace("Rep. ", "").replace("Sen. ", "")
        # `mover_spoke`: the mover was the one member who spoke on it, for
        # it (mover_alone), and the caller has drawn no row of speakers.
        moved = (f'<p class="dvby">Moved by {member_html(body, nm, members, esc)}'
                 + (f", {MOVER_SPOKE}" if mover_spoke else "") + ".</p>")
    # A VOTE ON NO BILL, the Journal's passage beside it or not, keeps its
    # record line and its order as they were (CLERK_LABEL).
    on_none = bool(journal) or not bill
    if on_none:
        rec = (f'<p class="rcrec">In the record: {esc(k["mrec"])}</p>'
               if k.get("mrec") and words_ else "")
        if journal and words_ and not rec:
            rec = f'<p class="rcrec">In the record: {esc(words_)}</p>'
    else:
        rec = (f'<p class="rcrec">{CLERK_LABEL} {esc(k["mrec"])}</p>'
               if k.get("mrec") and words_ and clerk_adds(it, bill, k, head, amds) else "")
    ring = ""
    pl = vote_payload(it, k["mk"] if words_ else "")
    if pl:
        i = len(payloads)
        payloads.append(pl)
        rid = rollcall_id(it.rc)
        card = cards.get(rid) if rid else None
        # `key`: a record other than the bill's -- a term's roll calls on no
        # bill, "nobill/2025-2026" -- whose card `cards` names.
        where = key or (f"{year}/{bill}" if year else "")
        full = (f' data-bill="{esc(where)}" data-card="{card}"'
                if card is not None and where and it.kind == "RC" else "")
        ring = f'<div class="svote" data-vote="{i}"{full}></div>'
    # data-motion: the record's own words for the motion, which the head
    # says in the approved words, kept for whatever reads the page by them.
    # A roll call's own anchor, "#rc-2026-H-290", for a vote on no bill: the
    # member Votes tab and the per-term list link straight to it.
    rid = rollcall_id(it.rc) if not bill else None
    anchor = f' id="rc-{esc(rid)}"' if rid else ""
    top = (f'<div class="dvote{" nbvote" if journal else ""}"{anchor} data-motion="{esc(words_)}">'
           f'<p class="dvh">{head}{amd}</p>'
           f'<p class="dvr">{chp}{tally}{how}</p>{moved}')
    if on_none:
        return top + rec + ring + spoke + notes
    return top + spoke + ring + notes + rec


def render(day, narrative, titles, years, members, esc, chair=None, rec=None, ctx=None):
    """The day, as HTML: W4 sections (the component plan's C7) -- How the Day
    Began, Excused for the Day, On the Consent Calendar, The Day in Order,
    and what belongs to no bill -- each bill the chamber took up one by one
    as its CARD (the person's feedback of 9 October 2026, item 1 and v15),
    saying what happened to it that day: its rail, then the committee's
    recommendation and every vote in order, and last a line saying what the
    day's votes did and meant (the owner, 24 October 2026: closing_html).
    `rec` is the day as data (day_record), `ctx` what the run read once: the
    bills' index rows, meta.json's committee codes, each floor station's
    moment, and each bill's history and the sitting's amendment rows, which
    the closing lines read. `chair` heads a printed debate's turns in the
    chair (_debate_html)."""
    rec = rec or {}
    ctx = ctx or {}
    rows = ctx.get("rows") or {}
    codes = ctx.get("codes") or {}
    moments = ctx.get("moments") or {}
    cards_of = ctx.get("cards") or {}
    S_ = []
    body = day.body
    attrs = narrative.get("attributions") or []
    debates = {base_bill(d.get("bill")): d
               for d in (narrative.get("debates") or []) if d.get("bill")}
    payloads = []
    # THE DAY'S OWN JOURNAL MOTIONS (session_days.Day.motions): the file
    # beside the record load() read, none for a day made by hand -- never the
    # working folder's, which a check's day once drew (29 October 2026).
    motions = getattr(day, "motions", None)
    removed, seq_items, cons = day_parts(day, narrative)
    attrs = clerk_counts(attrs, [it for it in seq_items if not it.entered
                                 and getattr(it, "added", "") != "rollcall"])
    term = (day.items[0].term if day.items else "") or getattr(members, "term", "")

    # (id, heading) of each section, in the page's order, for the day's
    # index (day_index), which is written once they are all known. Read off
    # each section as components.section wrote it, so the index names a
    # section in the words its heading has.
    parts = []

    def add(sec):
        m = SECTION_HEAD.match(sec)
        assert m, f"a section the day's index cannot name: {sec[:80]}"
        parts.append((m.group(1), _unescape(m.group(2))))
        S_.append(sec)

    began = opening_html(narrative, body, members, esc) + presiding_html(
        rec.get("presiding"), body, members, esc)
    if began:
        add(C.section("How the Day Began", began, "began"))
    exc = absences_html(narrative, body, members, esc)
    if exc:
        add(C.section("Excused for the Day", exc, "excused"))
    cc = consent_html(cons, removed, titles, years, esc, calendar=calendar_vote(cons),
                      rows=rows, term=term, told={it.bill.upper() for it in seq_items})
    if cc:
        add(C.section("On the Consent Calendar", cc, "consent"))

    recs = {(b.get("term"), b.get("bill")): b for b in rec.get("bills") or []}
    groups = speech_groups(seq_items)
    shared_out = collections.defaultdict(list)
    known = collections.defaultdict(set)
    for it in seq_items:
        known[groups[id(it)]] |= _known(it)
        if not it.entered and getattr(it, "added", "") != "rollcall":
            shared_out[groups[id(it)]].append(it)
    unsure = {g: ambiguous_tallies(its) for g, its in shared_out.items()}
    told, drawn, said_rec = set(), set(), set()
    cards, vids = [], []
    # Each bill's line in the day's index: its first card's id, its number,
    # and every vote it had that day, whichever card they are on.
    used = {"order", "began", "excused", "consent", "nobill", "printed", "consent-uc"}
    lines = {}
    # Each bill's votes of the day in order, and the amendments the day voted
    # by voice or division, for the cards' closing lines (card_rows).
    of_bill = collections.defaultdict(list)
    for it in seq_items:
        of_bill[(it.term, it.bill)].append(it)
    amd_rows = (ctx.get("amendments") or {}).get(day.date) or {}
    for bill, items in runs(seq_items):
        term_ = items[0].term
        href = bill_href(term_, bill, years)
        row = rows.get((term_, bill)) or {}
        year = row.get("year") or years.get((term_, bill)) or ""
        num = row.get("n") or re.sub(r"^([A-Z]+)(\d)", r"\1 \2", bill)
        own = [it for it in items if not it.entered
               and getattr(it, "added", "") != "rollcall"]
        line = []
        # The committee's recommendation, once a bill a day.
        if (term_, bill) not in said_rec:
            said_rec.add((term_, bill))
            line.append(recommendation_html((recs.get((term_, bill)) or {}).get("recommendation"),
                                            body, term_, codes, esc))
        # Its moment in the day's recording, as its own Hearings tab gives it.
        mm = [m for m in (moments.get(term_) or {}).get(bill, [])
              if m.get("d") == day.date and m.get("b") == body]
        if mm and own:
            line.append(moment_html(mm[0], day.date, esc, did_chip(own, bill, body)))
            if mm[0]["v"] not in vids:
                vids.append(mm[0]["v"])
        cards_here = (cards_of.get(term_) or {}).get(bill) or {}
        for it in items:
            spoke, notes, alone = "", "", False
            # BUSINESS DONE IN RECESS is on the sitting the journal prints it
            # with (session_days.recess_sitting), and the bill's own history
            # keeps the day the docket entered it. Said here, so the two dates
            # read as one fact rather than as a contradiction.
            if it.entered:
                where = ("Done in the recess of this session day" if it.recess
                         else "Printed in the journal with this session day")
                notes += (f'<p class="swho">{where}, and entered in the docket on '
                          f"{esc(words(it.entered))}, the date the bill&rsquo;s own history "
                          "gives it.</p>")
            elif getattr(it, "added", "") == "rollcall":
                # NO DEBATE AND NO SPEAKER FOR A VOTE THE DOCKET DOES NOT STATE.
                notes += ROLLCALL_ONLY
            else:
                # WHO SPOKE, UNDER THE MOTION THEY SPOKE ON and above its ring
                # (vote_html), each side saying which vote it urged (SPOKE).
                # Which motion a speech belongs to is speakers_for's to decide.
                grp = groups[id(it)]
                mine, _rest = speakers_for(attrs, bill, it,
                                           sole=(len(shared_out[grp]) == 1),
                                           ambiguous=unsure.get(grp, frozenset()))
                # The mover as the one speaker is said in the mover's line.
                alone = mover_alone(it, mine, body, members)
                for side in ("for", "against"):
                    who = mine[side]
                    if who and not alone:
                        spoke += (f'<p class="sspoke"><span class="slab">{SPOKE[side]}</span>'
                                  + members_row(body, who, members, esc) + "</p>")
            if (getattr(it, "shared", 0) or 0) > 1:
                notes += (f'<p class="swho">One {esc(it.kind_words or "vote")} on {it.shared} '
                          "bills: the same vote is drawn under each of them, and counted "
                          "once.</p>")
            line.append(vote_html(it, bill, body, year, cards_here, members, esc, payloads,
                                  spoke=spoke, notes=notes, mover_spoke=alone,
                                  motions=motions) + "</div>")
        # NAMED, BUT NOT TAKEN A SIDE FOR: the record does not tie the speech
        # to one of the day's motions, so no side is shown.
        grp = groups[id(items[0])]
        if own and grp not in told:
            told.add(grp)
            names = unplaced(attrs, bill, shared_out[grp],
                             unsure.get(grp, frozenset()), known=known[grp])
            if names:
                line.append('<p class="sspoke sother"><span class="slab">Also spoke during '
                            "this bill</span>" + members_row(body, names, members, esc)
                            + '<span class="snote">the record does not say which of the '
                              "day's motions</span></p>")
        # The debate the House voted to keep, under the bill it belongs to,
        # ONCE (HB 396 held the floor twice on one day).
        d = debates.get(base_bill(bill))
        if d and d["speeches"] and own and id(d) not in drawn:
            drawn.add(id(d))
            line.append(_debate_html(d, body, members, esc, chair=chair))
        # THE CLOSING LINE, last on the card (closing_html): what this card's
        # votes did and what that means for the bill.
        line.append(closing_html(
            items, bill, body, row, recs.get((term_, bill)) or {}, esc,
            events=(((ctx.get("data") or {}).get(term_) or {}).get(bill) or {}).get("events"),
            date=day.date,
            rows=card_rows(items, of_bill[(term_, bill)], amd_rows.get((term_, bill)),
                           bill, body)))
        chip_w = row.get("chip") or ""
        topic = "" if (row.get("topic") == "Miscellaneous"
                       and row.get("topic_by") == "granite record") else (row.get("topic") or "")
        sponsor = ({"display_full": row.get("sponsor_label"), "slug": row.get("sponsor_slug") or "",
                    "party": row.get("sponsor_party") or ""} if row.get("sponsor_label") else None)
        # THE CARD'S OWN ID, which the day's index links and a reader can
        # share ("#HB1601"); a bill's later card that day names its first in
        # data-at, so the index marks the bill's one line while it is read.
        anchor = card_anchor(bill, used)
        line_ = lines.setdefault((term_, bill), {"a": anchor, "bill": bill, "year": year,
                                                 "items": []})
        line_["items"] += items
        at = f' data-at="{esc(line_["a"])}"' if line_["a"] != anchor else ""
        # THE RAIL ABOVE THE VOTES (the owner, 24 October 2026: "The rail on
        # the session day pages should show above the votes as it would on a
        # bill page or card"). A card elsewhere has a line of a few words, so
        # its rail sits under the byline; a session day's line is the day's
        # every vote, and the rail, drawn after it, fell to the foot of the
        # card. components.bill_card draws its `notes` between the byline and
        # the line, so the rail is handed in there and its own place, after
        # the line, is left empty: the card is the same card, the rail is the
        # same rail, and nothing else that draws a card changes.
        cards.append(anchored(C.bill_card({
            "id": bill, "href": href or "", "n": num, "year": year,
            "word": C.card_word(chip_w, row.get("passage")) if chip_w else "",
            "cls": (C.WORDBOOK["chips"]["chip"].get(chip_w)
                    or C.WORDBOOK["chips"].get("by_status", {}).get(row.get("status") or "")
                    or C.WORDBOOK["chips"]["kind"].get(row.get("kind") or "", "")),
            "title": titles.get((term_, bill)) or row.get("title") or "",
            "byline": C.bill_byline(sponsor, row.get("committees") or [], topic, term_, codes),
            "notes": C.rail_html(row.get("rail") or [], chip_w == "Died"),
            "line": "".join(line), "rail": "",
            "open": None}), anchor, at))
    if seq_items:
        heading = "The Day in Order" if day.ordered else f"What the {CHAMBER[body]} Did That Day"
        note = ("" if day.ordered else
                '<p class="note">The record does not say what order these came in: the '
                "journal page is cited on only a few of them, so they are listed by bill.</p>")
        play = day_players(body, day.date, vids, esc)
        parts.append(("order", heading))
        # THE SIDEBAR (the owner, 24 October 2026): the heading, the day's
        # player and the day's index in one column held in view beside the
        # cards on a wide screen; the index is written in at DAY_INDEX once
        # every section after this one is known.
        S_.append(f'<section class="w4 wday" id="order"><div class="wside">'
                  f'<h2 class="w4h">{esc(heading)}</h2>'
                  + (f'<div class="w4m">{play}</div>' if play else "")
                  + DAY_INDEX + "</div>"
                  + f'<div class="w4b">{note}<div class="cards">{"".join(cards)}</div></div></section>')

    oth = others_html(getattr(day, "others", ()), body, members, esc, payloads,
                      day=day.date, term=term, years=years,
                      nobill=((ctx or {}).get("nobill") or {}).get(term) or {},
                      motions=motions)
    if oth:
        add(C.section("Votes on No Bill", oth, "nobill"))
    # Debates whose bill is not among the day's actions, or is there only for
    # what was done in the sitting's recess.
    seen = {base_bill(b) for b, its in runs(seq_items)
            if any(not it.entered for it in its)}
    loose = [d for k, d in debates.items() if k and k not in seen and d["speeches"]]
    if loose:
        add(C.section("Also Printed in the Permanent Journal",
                      "".join(_debate_html(d, body, members, esc, head=True, chair=chair)
                              for d in loose), "printed"))
    uc = narrative.get("unanimous_consent") or []
    if uc:
        H = ['<p class="note">These belong to no bill. The House gives a member leave to '
             "address it, and what they said is part of the permanent record.</p>"
             '<ul class="suc">']
        # A MEMBER'S CONSENT AND THE VOTE ON IT, JOINED (23 October 2026):
        # where an objection ended a member's unanimous consent, the House
        # voted on whether they could go on, and the Journal ties the two.
        cont = continue_votes(getattr(day, "others", ()), body, day.date, motions)
        for x in uc:
            about = x["about"]
            vote = continue_vote_for(cont, x["name"], about)
            H.append("<li>" + member_html(body, x["name"], members, esc)
                     + (f", on {esc(about)}." if about and
                        about != "addressed the House" else " addressed the House.")
                     + (f' An objection was made, and the House voted on whether the member '
                        f'could go on: <a href="{esc(here(body, day.date, vote[0]))}">'
                        f'{esc(vote[1])}</a>.' if vote else "")
                     + "</li>")
        H.append("</ul>")
        add(C.section("Under Unanimous Consent", "".join(H), "consent-uc"))
    page = '<div class="w4s">' + "".join(S_) + "</div>"
    if seq_items:
        # One line a bill, in the order its first card stands in; the year
        # beside a number only where two terms' bills of that number were
        # both taken up that day (HR 1 of 2003-2004 and of 2005-2006, on 1
        # December 2004).
        def short(b):
            return re.sub(r"^([A-Z]+)(\d)", r"\1 \2", b)
        twice = collections.Counter(x["bill"] for x in lines.values())
        bills = []
        for x in lines.values():
            word, cls, _chp = day_outcome(x["items"], x["bill"], body)
            num = short(x["bill"]) + (f" ({x['year']})" if twice[x["bill"]] > 1
                                      and x["year"] else "")
            bills.append((x["a"], num, word, cls))
        page = page.replace(DAY_INDEX, day_index(parts, bills, esc, body, day.date), 1)
    return page, payloads


# A DEBATE'S OPENING, AS IT STANDS UNDER THE SHUT FOLD (the R2 polish batch,
# 30 October 2026). Once the sentences stood where a reader sees them, every
# debate of 14 May 2026 opened "Thank you, Mr. Speaker.…": the split took
# "Mr." for the end of a sentence, and the courtesy for the opening. A title
# does not end a sentence, and thanks to the chair are not what the member
# said, so the two sentences after them are the opening; a speech of thanks
# alone keeps them.
_TITLE_END = "".join(rf"(?<!\b{t}\.)" for w in ("Mr", "Mrs", "Ms", "Dr", "Rep", "Sen", "St", "No", "Gov", "Jr")
                     for t in (w, w.upper()))
_SENTENCE_END = re.compile(rf"(?<=[.!?]){_TITLE_END}\s+")
_COURTESY = re.compile(r"(?i)^(?:thank you|thanks)(?: very much| so much)?,? (?:mr\.?|madam|mister) "
                       r"(?:deputy )?speaker[.!]$")


def debate_opening(text):
    """The first two sentences of a speech, after any thanks to the chair,
    cut at 420 characters."""
    said = _SENTENCE_END.split(text.strip())
    while len(said) > 1 and _COURTESY.match(said[0]):
        said = said[1:]
    return " ".join(said[:2])[:420]


def _debate_html(d, body, members, esc, head=False, chair=None):
    """A printed debate: the opening, and the rest behind a disclosure.

    They run long -- 5,507 speeches across 298 debates -- so the page shows
    enough to know what it is and opens on request.

    THE CHAIR BY THE OFFICE THEY HELD THAT DAY (the person, 9 October 2026:
    "he is the deputy speaker and sometimes fills in for Sherman Packard").
    The journal heads whoever is in the chair "Speaker", so the Deputy
    Speaker was printed "Speaker Steven Smith". `chair` is
    officers.chair_label for the day: the Speaker's heading stands, and
    anyone else in the chair is "Deputy Speaker Steven Smith" where the
    record gives them the office and "Rep. Kofalt, in the chair" where it
    does not. Without it the headings are printed as the journal has them.
    """
    sp = d["speeches"]
    # THE CHAIR IS NOT A SPEAKER IN THE DEBATE. "Speaker Chandler: The question
    # before the House is the adoption of the majority committee report. The
    # Chair recognizes the member from Hampton" is the chair running the
    # debate, not taking part in it, and counting those turns reported a
    # thirteen-speech debate where five members spoke. The lines are still
    # shown -- they are what ties one speech to the next -- but the count is
    # of the people who argued.
    CHAIR = ("speaker", "deputy speaker", "madam speaker", "mister speaker",
             "president", "madam president", "mister president")
    # NOT `members`: that name is the index of people-to-pages this function
    # is handed, and shadowing it made every speaker link raise.
    spoke = [x for x in sp if not x[0].lower().startswith(CHAIR)]
    first = (spoke or sp)[0][1]
    opener = debate_opening(first)
    n = len(spoke)
    title = ""
    if head and d.get("bill"):
        title = f'<b>{esc(re.sub(r"^([A-Z]+)(\\d)", r"\\1 \\2", d["bill"]))}</b> '
    out = ['<details class="sdebate"><summary>',
           f'<span class="sdlab">{title}Debate printed in the permanent '
           f'journal</span>',
           f'<span class="sdn">{n} speech{"" if n == 1 else "es"}</span>',
           '<span class="caret"></span></summary>',
           '<div class="sdbody">']
    for who, said in sp:
        nm = re.sub(r"^(Rep(?:resentative)?\.?|Speaker|Deputy Speaker)\s+",
                    "", who).strip()
        said_by = chair(who) if chair else who
        link = (f"<span>{esc(said_by)}</span>" if said_by != who
                else member_html(body, nm, members, esc)
                if not who.lower().startswith("speaker")
                else f"<span>{esc(who)}</span>")
        out.append(f'<p class="sdsp">{link}<span class="sdtx">{esc(said)}</span></p>')
    # THE OPENING SENTENCES AFTER THE FOLD, so they stand while it is shut,
    # as app.css meant them to; inside it they showed only once it was open,
    # which app.css then hid (the R2 polish batch, 30 October 2026).
    tail = "" if re.search(r"[.!?][\"'”’)]*$", opener) else "…"
    out.append("</div></details>" + (f'<p class="sdopen">{esc(opener)}{tail}</p>' if opener.strip() else ""))
    return "".join(out)


def sittings(days=None, today=None):
    """(built, later): the (body, date) of every sitting a page is written
    for, and of those after today, which get none. Both sorted.

    A SITTING CANNOT BE AFTER THE BUILD. The Senate enters floor rows up to
    ten days before the sitting they belong to, and a mistyped month put a
    House sitting a month ahead of veto day; neither is a day to publish.

    ONE RULE, ASKED BY EVERYTHING THAT LINKS A SITTING. This step runs after
    the home page and the directory's lists are written, so on a machine that
    starts empty neither can read the pages off the disk: build_pages.py and
    build_indexes.py ask this instead, and link the days it says are built.
    """
    days = session_days.load() if days is None else days
    today = today or build_date.today().isoformat()
    return (sorted(k for k in days if k[1] <= today),
            sorted(k for k in days if k[1] > today))


# THE WAY UP. A sitting's page led to the sittings either side of it, to the
# bills and to the members, and to nothing above itself: no list of sittings
# and not its week on the Calendar, though that is the tab it is marked
# under (the audit of 2 October 2026, B3). The list is build_indexes.py's,
# one per chamber, with a heading for each year.
DAYS_LIST = {"H": "directory/sessions-house.html",
             "S": "directory/sessions-senate.html"}


def calendar_weeks(site):
    """{"2026-W21": "May 18–22, 2026", ...}: the weeks build_calendar.py will
    write a page for, each by the name its page gives it, which the pager's
    middle link says ("The Week of May 18–22, 2026").

    Asked of the calendar's own functions and not read off the disk: that
    step runs after this one, so on a machine that starts empty there is no
    week to find yet. The calendar starts in 2025; a sitting before its
    first week has no week to lead up to, and leads to the list alone.
    Nothing here if the calendar's rows cannot be read: the list still stands.
    """
    import contextlib
    import io
    try:
        import build_calendar as BC
        with contextlib.redirect_stdout(io.StringIO()):
            return BC.week_labels(site)
    except Exception as e:   # an addition: the page stands without it
        print(f"  WARNING: the calendar's weeks could not be read ({e!r}); "
              "no sitting links its week")
        return {}


def week_of(date):
    """"2026-W08": the ISO week a sitting's date falls in, as the Calendar
    keys its weeks."""
    y, m, d = (int(x) for x in date.split("-"))
    iso = datetime.date(y, m, d).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def pager(body, date, prev_, next_, weeks):
    """[link]: a session day's pager, as the Calendar's (build_calendar.
    pager_html) is drawn. IN TITLE CASE (the person, 9 October 2026:
    "Session day should be Session Day"): Previous Session Day on the left
    and Next Session Day on the right, each with the day it leads to under
    it, and between them the day's week on the Calendar by its name, where
    the Calendar has that week. It said "The session day before" and "The
    session day after"."""
    nav = []
    if prev_:
        nav.append(f'<a class="wkprev" href="{S.canon(f"session/{body}/{prev_}.html")}">'
                   '<span class="wkpw">&lsaquo; Previous Session Day</span>'
                   f'<span class="wkpd">{S.E(words(prev_))}</span></a>')
    wk = week_of(date)
    if wk in weeks:
        nav.append(f'<a class="wkhere" href="{S.canon(f"calendar/{wk}.html")}">'
                   f"The Week of {S.E(weeks[wk])}</a>")
    if next_:
        nav.append(f'<a class="wknext" href="{S.canon(f"session/{body}/{next_}.html")}">'
                   '<span class="wkpw">Next Session Day &rsaquo;</span>'
                   f'<span class="wkpd">{S.E(words(next_))}</span></a>')
    return nav


def rollcall_days(days, keys, body):
    """({roll call: day}, [roll call]) for chamber `body`, keyed as
    rollcalls_index.json keys a roll call ("2021-H-1"): each roll call of the
    roll-call file that the page of a day in `keys` counts among its roll
    calls (Day.votes, the count the page's head gives) ON ANOTHER DAY THAN
    THE FILE DATES IT, with that day; and each one of the file that no page
    counts as a roll call -- a quorum call, one dated on a day the chamber is
    not recorded as sitting (days.left), one the docket calls a division.

    WHAT THE VOTES PAGE ASKS OF A SESSION DAY (the review of 14 November
    2026). The file dates the House's 13 roll calls of 11 June 2020 on the
    12th, and those of 24 and 25 February 2021 alike on the 26th, so the
    day's "Search this day's roll calls" found none of them, and the Senate's
    quorum calls of 2021 one too many. build_votes.py carries the two lists
    into its rows (`s`), and /votes?day= is the day's roll calls as this page
    counts them."""
    def key(r):
        return "-".join(str(x) for x in session_days.rollcall_key(r))
    counted, on_file = {}, set()
    for k in keys:
        day = days[k]
        for v, items in day.votes("RC").items():
            if v[0] == "rc":
                counted.setdefault(key(items[0].rc), (k[1], str(items[0].rc.get("date") or "")))
        for i in list(day.items) + list(day.others):
            if i.rc is not None:
                on_file.add(key(i.rc))
    on_file |= {key(r) for r, _why in getattr(days, "left", ()) if r.get("body") == body}
    moved = {k: d for k, (d, filed) in sorted(counted.items()) if d != filed}
    return moved, sorted(on_file - set(counted))


def write_days_index(site, body, dates, rollcalls=None, moved=None, none=None):
    """site/session/days.json: {"H": [dates], "S": [dates], "rc": {"H":
    {roll call: date}, "S": {...}}, "at": {"H": {roll call: date}, ...},
    "none": {"H": [roll call], ...}}, this chamber's list and roll calls
    replaced and the other's kept; "at" and "none" (rollcall_days) only where
    they are handed, as the build hands them.

    WHAT app.js ASKS BEFORE IT LINKS A DATE. A roll call on a bill and a row
    of a member's votes name a day and a chamber, and the sitting's page is
    session/<H|S>/<date> -- where there is one. This is the list of the ones
    there are, written by the step that writes them, so a date is linked only
    to a page that was built. Each run writes one chamber; the other's list
    is the other run's, and is left as it was.

    AND WHICH ROLL CALLS A PAGE DRAWS UNDER THEIR OWN ID (the preview check
    of 25 October 2026): `rollcalls`, {"2025-H-1": "2025-01-08"}, each
    "rc-<key>" a page carries (rollcall_ids) and the day of that page. A
    member's Votes tab linked "#rc-<key>" for every vote on no bill the
    Journal describes, and the page draws some of those on a bill's card,
    with no such id, or on another day than the roll-call file's: 2022-H-4
    and -5, under HB 50 on 5 January 2022, opened that day at its top.
    """
    f = site / "session" / "days.json"
    try:
        had = json.loads(f.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        had = {}
    if not isinstance(had, dict):
        had = {}

    def kept(name, kind):
        v = had.get(name) if isinstance(had.get(name), dict) else {}
        return {k: x for k, x in v.items() if k in CHAMBER and isinstance(x, kind)}
    rc, at, nowhere = kept("rc", dict), kept("at", dict), kept("none", list)
    out = {k: v for k, v in had.items() if k in CHAMBER and isinstance(v, list)}
    out[body] = sorted(dates)
    rc[body] = dict(sorted((rollcalls or {}).items()))
    out["rc"] = rc
    if moved is not None:
        at[body] = dict(sorted(moved.items()))
    if none is not None:
        nowhere[body] = sorted(none)
    if at:
        out["at"] = at
    if nowhere:
        out["none"] = nowhere
    f.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True),
                 encoding="utf-8")
    return f


# The id a page gives a roll call it draws on no bill (vote_html), read back
# off the page as it was drawn, so the list says what the page carries.
RC_ID = re.compile(r' id="rc-(\d{4}-[HS]-\d+)"')


def rollcall_ids(html):
    """["2025-H-1", ...]: each roll call `html` carries an "rc-<key>" id for."""
    return RC_ID.findall(html or "")


# ------------------------------------------------------- the day as data --
#
# THE CHAMBER'S SESSION DAYS AS DATA, ONE FILE A TERM: site/session/<H|S>/
# <term>.json, written beside the day's pages by the run that writes them.
# What the next pages of a session day are drawn from, decided here once
# rather than by each page (the component plan's C4, approved 9 October
# 2026), out of the same model of the day this step draws its page from:
#
#   every day the chamber sat that term, with its journal and its counts,
#     for the House and Senate full sessions at the top of the Committees
#     page, a reader going through them as a committee page shows its
#     meetings (the person, 9 October 2026, v12 and v13);
#   each day's members excused, counted by party (v16); the members who
#     presided over the chamber that day, as a list and not bill by bill
#     (v18: "a general line naming the members who presided ... they switch
#     back and forth"); and the consent calendar's outcomes with the bills
#     each took, and the bills taken off it (item 18);
#   and every bill the chamber voted on that day, with every vote on it
#     that day in order -- the motion, its amendment numbers, the result,
#     the count, and the roll call's id and the place of its card on the
#     bill's Votes tab, so that the vote display the Votes tab draws is the
#     one used (v2) -- and the committee recommendation the floor acted on
#     (v15).
#
# THE AMENDMENTS ARE THE DOCKET'S, NOT ONLY THE ROLL CALLS. The sitting model
# draws a floor motion and every roll call on record, an amendment's among
# them, and no amendment voted by voice or division: the House's day of
# 19 February 2026 draws none, where its bills' dockets record nineteen,
# three of them divisions (HB 1811-FN's committee amendment failed 166-171,
# HB 1775's adopted 178-145, HB 1492's adopted 315-25 -- the second-round
# prototype's finding, 9 October 2026). They are read here from each bill's
# own rows and put among its motions where the docket enters them. The
# day's `counts` stay the page's own -- the motions it draws, each counted
# vote once -- and `amendment_votes` counts what the bills' entries add, so
# the two can be told apart and added up.

# What the site data step knows of the floor that only the ballots and the
# bills' Votes tabs say: who presided over each roll call, and where each
# roll call's card is on its bill's Votes tab (build_site_v2.
# write_floor_record). Not published: everything a page needs of it is in
# the files below.
FLOOR_RECORD = Path("data") / "floor_record.json"
TERM_FILE = re.compile(r"\d{4}-\d{4}")
HOW = {"RC": "roll call", "DV": "division", "VV": "voice vote"}
# Every form of a party the state's one table of parties knows, lower case, to its letter;
# each form begins with its letter, so a form it does not know falls back to the same answer.
PARTY_LETTER = ST.party_lookup()


def party_letter(p):
    """"Republican" (the sitting roster) and "R" (a former member's) alike."""
    s = (p or "").strip()
    return PARTY_LETTER.get(s.lower(), s[:1].upper())


def rollcall_id(rc):
    """"2026-H-95": the roll-call file's own name for a roll call, the key of
    rollcalls_index.json and the roll_call column of data/rollcalls.csv."""
    return f"{rc.get('year')}-{rc.get('body')}-{rc.get('number')}" if rc else None


def floor_record(path=FLOOR_RECORD):
    """{"presiding": {roll call: [[member id, label], ...]}, "cards": {term:
    {bill: {roll call: card}}}}; empty where the site data step wrote none,
    and said, because every day would then name nobody presiding."""
    try:
        got = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print(f"  WARNING: {path} is not here or will not read: no day names who "
              "presided, and no roll call names its card on its bill's Votes tab")
        got = {}
    return {"presiding": got.get("presiding") or {}, "cards": got.get("cards") or {},
            "moments": got.get("moments") or {}, "seats": got.get("seats") or {},
            "ballots": got.get("ballots") or {}, "nobill": got.get("nobill") or {}}


def load_rows(site):
    """{(term, bill): the bill's index row}, from the term indexes."""
    out = {}
    for f in sorted((Path(site) / "idx").glob("*.json")):
        try:
            rows = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        for b in rows if isinstance(rows, list) else ():
            if b.get("id"):
                out[(b.get("term") or f.stem, b["id"])] = b
    return out


def load_codes(site):
    """meta.json's committee codes: a committee's name to its page."""
    try:
        return json.loads((Path(site) / "meta.json").read_text(encoding="utf-8")).get(
            "committee_codes") or {}
    except (OSError, ValueError):
        return {}


def published_officers(site):
    """site/officers.json's tenures (build_site_v2.build_officers), or []."""
    try:
        return json.loads((Path(site) / "officers.json").read_text(
            encoding="utf-8")).get("officers") or []
    except (OSError, ValueError):
        print("  WARNING: site/officers.json is not here: no one presiding is "
              "named by their office")
        return []


def load_numbers(site):
    """{(term, bill): "HB 1705-FN"}: each bill's number as its card prints
    it, suffix kept, from the term indexes load_titles reads."""
    out = {}
    for f in sorted((Path(site) / "idx").glob("*.json")):
        try:
            rows = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        for b in rows if isinstance(rows, list) else ():
            if b.get("id") and b.get("n"):
                out[(b.get("term") or f.stem, b["id"])] = b["n"]
    return out


AMENDMENT_NUMBER = re.compile(r"\b(\d{4}-\d{3,4}[a-z]?)\b|\{(\d{3,4})\}|#\s*(\d{3,4}[a-z]?)\b(?!-)")


def amendment_numbers(text):
    """Every amendment a motion's words name, in order: "2026-0531h", the
    1999-2006 clerk's "{1066}", "#0026h". Not the year of "# 2026-1709s"
    on its own."""
    out = []
    for m in AMENDMENT_NUMBER.finditer(text or ""):
        x = next(g for g in m.groups() if g)
        if x not in out:
            out.append(x)
    return out


def item_vote(it, cards):
    """One motion of the day, as data. `result` is the clerk's -- MA, or MF
    and ML -- never the larger number (vote_payload); `did` is what carrying
    or failing did to the bill, where session_days can say; `card` the
    place of the roll call's card on the bill's Votes tab (`cards`)."""
    v = {"motion": it.action or "",
         "result": None if it.carried is None else ("adopted" if it.carried else "failed")}
    amds = amendment_numbers(it.action)
    if amds:
        v["amendments"] = amds
    if it.mover:
        v["mover"] = it.mover
    if HOW.get(it.kind):
        v["how"] = HOW[it.kind]
    if it.counted:
        v["yeas"], v["nays"] = it.yeas, it.nays
        v["threshold_needed"] = it.threshold_needed
        if it.threshold_unknown:
            v["threshold_unknown"] = True
    rid = rollcall_id(it.rc)
    if rid:
        v["rollcall"] = rid
        if rid in cards:
            v["card"] = cards[rid]
    if (getattr(it, "shared", 0) or 0) > 1:
        v["shared"] = it.shared
    if it.consent:
        v["consent"] = True
    if it.entered:
        v["entered"] = it.entered
        if it.recess:
            v["recess"] = True
    if getattr(it, "added", "") == "rollcall":
        v["docket"] = False
    did = None if it.plain else session_days._consequence(it.action, it.carried, it.law,
                                                           it.overturned)
    if did:
        v["did"] = did
    return v


def amendment_vote(e):
    """An amendment its own docket row says was voted by voice or division,
    as data, worded as the bill's Votes tab words one (build_site_v2.
    bill_rollcalls) with the docket's own kind beside it ("Minority
    Amendment", "Enrolled Bill Amendment"); None where the row records no
    vote. A roll call on an amendment is the sitting model's already."""
    k = (e.get("amend_kind") or "").lower()
    result = session_days.amendment_carried(e)
    y, n = e.get("yeas"), e.get("nays")
    counted = str(y or "").strip().isdigit() and str(n or "").strip().isdigit()
    if result is None and not counted:
        return None
    vk = (e.get("vote_kind") or "").strip().upper().rstrip(".")
    vk = "DV" if vk in ("DV", "DIV") else vk
    v = {"motion": ("Adopt Floor Amendment" if "floor" in k
                    else "Adopt Committee Amendment" if "committee" in k
                    else "Adopt Amendment"),
         "result": None if result is None else ("adopted" if result else "failed"),
         "amendment_kind": (e.get("amend_kind") or "").strip()}
    num = (e.get("amendment") or "").strip()
    if num:
        v["amendments"] = [num]
    if (e.get("mover") or "").strip():
        v["mover"] = e["mover"].strip()
    if HOW.get(vk):
        v["how"] = HOW[vk]
    if counted:
        v["yeas"], v["nays"] = int(y), int(n)
        v["threshold_needed"] = (int(y) + int(n)) // 2 + 1
    if e.get("part"):
        v["part"] = e["part"]
    return v


def amendments_on_sittings(days, data, body):
    """({sitting: {(term, bill): [(seq, event)]}}, [rows no sitting holds]):
    each amendment row of the chamber not voted by roll call, on the sitting
    it belongs to -- the one the sitting model put the bill's floor rows of
    that docket day on (a row done in the recess of an earlier sitting
    takes its amendments with it), else its own day where the chamber sat
    then, else the sitting the row says it was done in the recess of.
    `seq` is its place in its bill's docket in the model's terms (Item.seq,
    session_days.load's `base`), so it sorts among the bill's motions."""
    moved = {}
    for (b, date), d in days.items():
        if b == body:
            for it in d.items:
                moved[(it.term, it.bill, it.entered or date)] = date
    base = getattr(days, "base", None) or {}
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    lost = []
    for term, bills in data.items():
        for bill, rec in bills.items():
            if (term, bill) not in base:
                continue
            for n, e in enumerate(rec.get("events") or []):
                if (e.get("type") != "amendment" or e.get("cancelled")
                        or (e.get("body") or "").strip().upper() != body
                        or (e.get("vote_kind") or "").strip().upper() == "RC"):
                    continue
                day = (e.get("date") or "")[:10]
                at = moved.get((term, bill, day))
                if at is None and (body, day) in days:
                    at = day
                if at is None:
                    rs = session_days.recess_sitting(e)
                    at = rs if rs and (body, rs) in days else None
                if at is None:
                    lost.append((term, bill, day))
                    continue
                out[at][(term, bill)].append((base[(term, bill)] + n, e))
    return out, lost


def bill_votes(items, amendments, cards):
    """A bill's votes of the day in order: its motions as the day draws
    them, and each amendment row before the first motion its docket enters
    after it."""
    votes = [(it.seq, item_vote(it, cards)) for it in items]
    for seq, e in sorted(amendments, key=lambda x: x[0]):
        v = amendment_vote(e)
        if v is None:
            continue
        at = next((i for i, (s, _v) in enumerate(votes) if s > seq), len(votes))
        votes.insert(at, (seq, v))
    return [v for _s, v in votes]


# A motion that disposes of a committee's report: the chamber passing,
# killing, studying or re-referring the bill on it. A tabling, a special
# order or a reconsideration leaves the report before the chamber.
DISPOSES = re.compile(r"^\s*(?:ought\s+to\s+pass|inexpedient|indefinitely\s+postpone|"
                      r"(?:re-?)?refer(?:red)?\s+(?:for|to)\s+interim\s+study|"
                      r"interim\s+study|re-?\s*refer|recommit)", re.I)


def recommendation_on(acts, body, date, floor):
    """The committee recommendation the chamber acted on that day: the
    latest report of the chamber's committees (committee_acts.acts) the
    docket enters on or before the day, where no sitting since that entry
    disposed of the bill on it (`floor`: the bill's [(sitting, Item)] in
    this chamber). None where there is none: HB 1525 of 2026's report is
    entered on 22 February, three days after the House killed the bill (the
    second-round prototype's finding 3, 9 October 2026), and a concurrence
    months after the chamber passed a bill is no vote on its committee's
    report."""
    reps = [a for a in acts if a["act"] == "report" and a["body"] == body
            and a["entered"] <= date]
    if not reps:
        return None
    r = reps[-1]
    if any(r["entered"] <= s < date and it.carried
           and (it.consent or DISPOSES.match(it.action or "")) for s, it in floor):
        return None
    return {k: v for k, v in CA.public(r).items() if k != "act"}


# THE SECOND COMMITTEE, as the docket refers a bill on to it: the House's own
# row ("Referred to Finance 02/19/2026", 1989-2006's "RE-REFERRED TO WAYS AND
# MEANS"), and the Senate's clause in the line of the vote that passed it
# ("Ought to Pass: MA, VV; Refer to Finance Rule 4-5; 05/07/2026", the older
# "PASSED/ADOPTED WITH AM, REF TO FINANCE (RULE #24)"). Not a referral for
# interim study, and not a motion to refer that is itself the question.
SECOND_COMMITTEE = re.compile(r"\bre-?\s*ref(?:er(?:red)?)?\.?\s+to\s+(?:the\s+)?"
                              r"(?P<c>finance|ways\s+and\s+means|w\s*&\s*m)\b"
                              r"|\bref(?:er(?:red)?)?\.?\s+to\s+(?:the\s+)?"
                              r"(?P<d>finance|ways\s+and\s+means|w\s*&\s*m)\b", re.I)
WAIVED = re.compile(r"\breferral\s+waived|\bwaived\s+(?:second\s+committee\s+)?referral", re.I)


def referral_on(events, body, docket_days):
    """{"referred": "Finance"} where the docket refers the bill on to Finance
    or Ways and Means on one of `docket_days`, and {"referral_waived": True}
    where it says that referral was waived (House Rule 47(f)): the vote
    words' row 1a, "Motion Passed: Sent to Finance", turns on it, and is
    "not the 93 bill-days whose docket says the referral was waived"."""
    out = {}
    for e in events or ():
        if e.get("cancelled") or (e.get("body") or "").strip().upper() != body \
                or (e.get("date") or "")[:10] not in docket_days:
            continue
        raw = e.get("raw") or ""
        m = SECOND_COMMITTEE.search(raw)
        if m and not re.search(r"interim\s+study", raw, re.I) and (
                e.get("type") == "rereferred"
                or (e.get("type") == "floor" and m.start() > 0
                    and session_days.CARRIED.get((e.get("motion") or "").strip().upper()))):
            c = (m.group("c") or m.group("d")).lower()
            out["referred"] = "Finance" if c.startswith("fin") else "Ways and Means"
        if WAIVED.search(raw):
            out["referral_waived"] = True
    return out


# A turn the House Journal gives the chair in a printed debate: "Speaker
# Packard:", "Speaker Steven Smith:", "Deputy Speaker Steven Smith:".
CHAIR_TURN = re.compile(r"^(?:Deputy\s+Speaker|Speaker\s+Pro\s+Tem(?:pore)?|Speaker)\s+"
                        r"(?P<n>(?!Pro\s+Tem)\S.*)$")


def office_on(offices, body, date, mid):
    """The office officers.json gives member `mid` of `body` on the day, or
    "": the record's, never inferred from who presided."""
    for t in offices:
        if (t.get("b") == body and str(t.get("id")) == str(mid)
                and t.get("from", "") <= date < t.get("to", "")):
            return t.get("office") or ""
    return ""


def presiding_on(day, narrative, presided, members, offices):
    """The members who presided over the chamber that day, from the record:
    each that a roll call's "Presiding" ballot names, with how many roll
    calls (`roll_calls`), in the order they first took the chair; then each
    the journal heads a turn in the chair of a printed debate with
    ("Speaker Steven Smith:") who is on no such ballot (`journal`). Each
    with the office officers.json gives them that day, or none -- a member
    in the chair. The Senate records its President presiding on few ballots
    (attendance_context), so most Senate days name nobody: the record does
    not say, and this does not guess."""
    out, seen = [], {}
    rcs = {}
    for it in list(day.items) + list(day.others):
        rid = rollcall_id(it.rc)
        if rid and rid not in rcs:
            rcs[rid] = int(it.rc.get("number") or 0)
    for rid in sorted(rcs, key=lambda r: (rcs[r], r)):
        for mid, label in presided.get(rid) or ():
            if mid not in seen:
                who = members.by_id.get(mid) or {}
                seen[mid] = {"id": mid, "slug": who.get("slug") or "",
                             "label": label or who.get("label") or "",
                             "party": who.get("party") or "", "roll_calls": 0}
                off = office_on(offices, day.body, day.date, mid)
                if off:
                    seen[mid]["office"] = off
                out.append(seen[mid])
            seen[mid]["roll_calls"] += 1
    by_slug = {x["slug"]: x for x in out if x["slug"]}
    for d in narrative.get("debates") or ():
        for who, _said in d.get("speeches") or ():
            m = CHAIR_TURN.match(who or "")
            slug = members.slug(day.body, m.group("n")) if m else None
            if not slug:
                continue
            if slug in by_slug:
                by_slug[slug]["journal"] = True
                continue
            info = members.by_slug.get(slug) or {}
            x = {"id": info.get("id") or "", "slug": slug,
                 "label": (members.label(slug, day.body) if hasattr(members, "label")
                           else info.get("label")) or "",
                 "party": info.get("party") or "", "roll_calls": 0, "journal": True}
            off = office_on(offices, day.body, day.date, x["id"])
            if off:
                x["office"] = off
            by_slug[slug] = x
            out.append(x)
    return out


def excused_on(narrative, body, members):
    """The members the journal excused for the day, counted by party: each
    name read as the member serving that term it can only mean (Members),
    with the party their record gives; `unmatched` the names that are no one
    member's. The names absences_html lists, once each. None where the
    journal excused nobody, or is not on disk for the day."""
    names, seen = [], set()
    for r in narrative.get("absences") or ():
        for nm in r.get("names") or ():
            if nm.lower() not in seen:
                seen.add(nm.lower())
                names.append(nm)
    if not names:
        return None
    parties, unmatched = collections.Counter(), 0
    for nm in names:
        slug = members.slug(body, nm)
        p = (members.by_slug.get(slug) or {}).get("party") if slug else ""
        if p:
            parties[p] += 1
        else:
            unmatched += 1
    return {"total": len(names), "by_party": dict(sorted(parties.items())),
            "unmatched": unmatched}


def consent_on(cons, removed):
    """The consent calendar as data: its outcomes, each with the bills it
    took, in consent_html's words and order; the bills taken off it; and
    its counted vote where the chamber counted it. None where there was no
    calendar."""
    if not cons and not removed:
        return None
    groups = collections.Counter(short_outcome(i) for i in cons)
    return {"bills": len({(i.term, i.bill) for i in cons}),
            "outcomes": [{"outcome": k, "bills": groups[k]} for k in sorted(groups)],
            "removed": sorted({str(b).split("-")[0].upper() for b in removed},
                              key=BO.bill_key),
            "votes": [{"how": kind, "yeas": y, "nays": n,
                       "result": None if c is None else ("adopted" if c else "failed")}
                      for kind, y, n, c in calendar_vote(cons)]}


def _n(n, word, many=None):
    return f"{n:,} {word if n == 1 else (many or word + 's')}"


def _list(xs):
    xs = [x for x in xs if x]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1] if xs else ""


def day_summary(rec, body):
    """WHAT THE CHAMBER DID THAT DAY, IN GENERAL (the person, 10 October 2026:
    the chamber's page lists each day "with the recording embedded and a
    brief summary of what the house did that day but don't display the bill
    numbers, just the general information"): how many bills it took up and
    how it voted, its consent calendar by outcome, who presided and how many
    were excused. Every figure is the day record's own; no bill is named."""
    ch = CHAMBER[body]
    c = rec.get("counts") or {}
    out = []
    took = c.get("bills") or 0
    how = _list([_n(c["roll_calls"], "roll call") if c.get("roll_calls") else "",
                 _n(c["divisions"], "division vote") if c.get("divisions") else "",
                 _n(c["voice_votes"], "voice vote") if c.get("voice_votes") else ""])
    if took:
        out.append(f"The {ch} took up {_n(took, 'bill')}" + (f", with {how}." if how else "."))
    cons = rec.get("consent") or {}
    if cons.get("bills"):
        parts = _list([f"{o['bills']:,} {str(o['outcome']).lower()}"
                       for o in cons.get("outcomes") or [] if o.get("bills")])
        off = len(cons.get("removed") or [])
        out.append(f"Its consent calendar held {_n(cons['bills'], 'bill')}"
                   + (f": {parts}" if parts else "")
                   + (f"; {_n(off, 'bill was', 'bills were')} taken off it" if off else "") + ".")
    chair = [x for x in rec.get("presiding") or [] if x.get("label")]
    if chair:
        out.append(_list([x["label"] for x in chair]) + " presided.")
    ex = (rec.get("excused") or {}).get("total") or 0
    if ex:
        out.append(f"{_n(ex, 'member was', 'members were')} excused for the day.")
    return " ".join(out)


def day_videos(day, moments):
    """The recordings of the day, in the order its bills were taken up: each
    livestream a bill's moment of that day is in (the same the day's page
    draws a player for, day_players)."""
    vids = []
    for it in day.items:
        for m in (moments.get(it.term) or {}).get(it.bill, []):
            if m.get("d") == day.date and m.get("b") == day.body and m.get("v") \
                    and m["v"] not in vids:
                vids.append(m["v"])
    return vids


def day_record(day, narrative, jurl, ctx):
    """One sitting as data, for its chamber's term file. `ctx` carries what
    the run read once: members, numbers, years, amendments (by sitting),
    cards, presided, offices, acts (by bill), floor (by bill), data."""
    removed, seq_items, cons = day_parts(day, narrative)
    off = {str(b).split("-")[0].upper() for b in removed}
    seq_keys = [(it.term, it.bill) for it in seq_items]
    cons_keys = {(i.term, i.bill) for i in cons}
    order = list(dict.fromkeys(seq_keys + sorted(cons_keys - set(seq_keys),
                                                 key=lambda k: (BO.bill_key(k[1]), k[0]))))
    amds = ctx["amendments"].get(day.date) or {}
    order += sorted((k for k in amds if k not in set(order)),
                    key=lambda k: (BO.bill_key(k[1]), k[0]))
    added = collections.Counter()
    bills = []
    for term, bill in order:
        items = [it for it in day.items if (it.term, it.bill) == (term, bill)]
        votes = bill_votes(items, amds.get((term, bill), ()),
                           ctx["cards"].get(term, {}).get(bill, {}))
        for v in votes:
            if "amendment_kind" in v:
                added[v.get("how") or "not stated"] += 1
        if not votes:
            continue
        entry = {"bill": bill, "term": term, "year": ctx["years"].get((term, bill)) or "",
                 "n": ctx["numbers"].get((term, bill)) or re.sub(r"^([A-Z]+)(\d)", r"\1 \2", bill),
                 "consent": (term, bill) in cons_keys and (term, bill) not in set(seq_keys)}
        if bill.upper() in off:
            entry["removed"] = True
        if not items:
            entry["amendments_only"] = True
        entry["votes"] = votes
        rec = recommendation_on(ctx["acts"](term, bill), day.body, day.date,
                                ctx["floor"].get((term, bill), ()))
        if rec:
            entry["recommendation"] = rec
        entry.update(referral_on(((ctx["data"].get(term) or {}).get(bill) or {}).get("events"),
                                 day.body, {it.entered or day.date for it in items} or {day.date}))
        bills.append(entry)
    k = day.counts()
    rec = {"date": day.date, "journal": day.journal or "", "journal_url": jurl or "",
            "ordered": bool(day.ordered),
            "counts": {"bills": len(day.bills), "actions": len(day.items),
                       "roll_calls": k.get("roll call", 0), "divisions": k.get("division", 0),
                       "voice_votes": k.get("voice vote", 0),
                       "debates": len(narrative.get("debates") or [])},
            "amendment_votes": {"divisions": added["division"],
                                "voice_votes": added["voice vote"],
                                "not_stated": added["not stated"]},
            "presiding": presiding_on(day, narrative, ctx["presided"], ctx["members"],
                                      ctx["offices"]),
            "excused": excused_on(narrative, day.body, ctx["members"]),
            "consent": consent_on(cons, removed),
            "bills": bills}
    # The chamber's page draws the day from these two (build_full_sessions):
    # what it did in general, and its recordings.
    rec["summary"] = day_summary(rec, day.body)
    # ITS RECORDINGS: those a bill's moment of the day is in, and where no
    # moment names one -- every day before 2025, whose floor debates have no
    # moments, and a few since -- the recording the chamber's own channel
    # titles as that day's session, "House Session (03/06/2026)" (the Videos
    # tab, 26 October 2026: the chamber's folds said "No recording of this day
    # is on file" on 108 days the channel has). The chamber's page plays them
    # in the day's fold and lists them on its Videos tab, from these two
    # lists, which hold the same recordings in the same order.
    vids = day_videos(day, ctx.get("moments") or {}) \
        or list((ctx.get("session_videos") or {}).get((day.body, day.date)) or [])
    if vids:
        facts = ctx.get("facts") or {}
        rec["videos"] = vids
        rec["recordings"] = [{"id": v, **{k: (facts.get(v) or {})[k] for k in ("began", "seconds")
                                          if (facts.get(v) or {}).get(k)}} for v in vids]
    return rec


def session_videos(facts):
    """{(chamber, date): [video_id, ...]} of the recordings each chamber's
    channel titles as a day's session ("Senate Session (01/07/2026)", parsed
    "Session"), that have streamed, in the order they began."""
    out = collections.defaultdict(list)
    for vid, v in sorted(facts.items(), key=lambda kv: (kv[1].get("began") or "", kv[0])):
        if v.get("parsed_committee") == "Session" and v.get("streamed") and v.get("date") \
                and v.get("chamber") in ("H", "S"):
            out[(v["chamber"], v["date"])].append(vid)
    return out


TERM_ABOUT = (
    "One chamber's session days of one term, oldest first, each as its own page draws it "
    "(session/<H|S>/<date>.html), from the docket, the journals and the roll calls. counts: "
    "the page's own count of the bills taken up, the motions it draws and each counted vote "
    "once; amendment_votes: the amendments voted by voice or division that the bills' "
    "entries add from their dockets. presiding: who a roll call's Presiding ballot or a "
    "journal's turn in the chair names, with the office the record gives them that day. "
    "excused: the journal's names counted by the party of the member each can only mean. "
    "consent: the calendar's outcomes, the bills taken off it and its counted vote. bills: "
    "every bill voted on that day, each vote in order (rollcall is the roll-call file's id; "
    "card is the vote's place on the bill's Votes tab), and the committee recommendation "
    "the chamber acted on. videos: the day's recordings, those a bill's moment of the day is "
    "in or else the one the chamber's YouTube channel titles as the day's session; "
    "recordings: the same, with when each began (began, Eastern) and how long it ran "
    "(seconds), where the channel's index says.")


def write_term_records(site, body, records):
    """site/session/<body>/<term>.json for each term in `records`, and none
    left for a term this run holds no day of. Written only for the whole
    chamber: a run cut short by --limit writes none."""
    folder = Path(site) / "session" / body
    wrote = set()
    for term in sorted(records):
        f = folder / f"{term}.json"
        f.write_text(json.dumps({"_about": TERM_ABOUT, "body": body, "term": term,
                                 "days": sorted(records[term], key=lambda d: d["date"])},
                                separators=(",", ":")), encoding="utf-8")
        wrote.add(f.name)
    for f in sorted(folder.glob("*.json")):
        if TERM_FILE.fullmatch(f.stem) and f.name not in wrote:
            f.unlink()
    return sorted(wrote)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="site")
    ap.add_argument("--base", default="https://graniterecord.org")
    ap.add_argument("--body", default="H",
                    help="H or S, or S,H for both, in that order, from one load. "
                         "A Senate page carries the record and who was excused: "
                         "its journal records no speakers")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--prune", action="store_true",
                    help=f"remove more than {PRUNE_CEILING} pages of sittings "
                         "the record no longer holds; without it a larger "
                         "removal is refused")
    a = ap.parse_args()
    site, base = Path(a.site), a.base.rstrip("/")
    bodies = [b.strip().upper() for b in a.body.split(",")]
    if not all(b in CHAMBER for b in bodies) or len(set(bodies)) != len(bodies):
        ap.error(f"--body {a.body!r}: H, S, or both as S,H, each chamber once")

    # BOTH CHAMBERS FROM ONE LOAD (16 October 2026, private/BUILD_SPEED.md,
    # D). build_all ran this script once a chamber, the Senate and then the
    # House, and each run spent about a minute in session_days.load() reading
    # the same narratives.json, roll calls and journals, to draw half of what
    # it read. Now one run loads them once and draws the chambers in the order
    # given. chamber() is what each run did after its load, unchanged, so it
    # still reads afresh everything it read: days.json and the sitemap, which
    # both chambers write, are read after the Senate has written them, as the
    # House's own process read them. The sittings are only read -- neither
    # chamber changes a Day or an Item -- and the scratch build of 16 October,
    # both chambers the old way and this way under two hash seeds, was the
    # same site byte for byte.
    days = session_days.load()
    for body in bodies:
        chamber(a, site, base, body, days)
    return 0


def chamber(a, site, base, body, days):
    """One chamber's pages, its days.json list, its term files and its
    sitemap entries, from the sittings load() gave -- what a run of this
    script with that --body did after its load."""
    today = build_date.today().isoformat()
    built, later = sittings(days, today)
    ahead = [k for k in later if k[0] == body]
    mine = [k for k in built if k[0] == body]
    if ahead:
        print(f"  {len(ahead)} {CHAMBER[body]} day(s) after today not built: "
              + ", ".join(k[1] for k in ahead))
    # SILENCE IS NOT SUCCESS: no days is a Calendar linking at nothing, and a
    # build that said so by printing a zero.
    assert mine, f"no {CHAMBER.get(body, body)} sitting days in narratives.json"
    # A ROLL CALL ON NO PAGE IS SAID, with why: the night a roll call arrives
    # before the docket's rows for its sitting shows here, not only in the
    # data check that holds each to a named reason.
    left = [(r, why) for r, why in days.left if r.get("body") == body]
    if left:
        why = collections.Counter(w.split(",")[0] for _r, w in left)
        print(f"  {len(left)} {CHAMBER[body]} roll call(s) on record drawn on no "
              "sitting page, the latest of " + max(r["date"] for r, _w in left)
              + ": " + "; ".join(f"{n} {w}" for w, n in sorted(why.items())))

    titles, years = load_titles(site)
    members = Members(site)
    # WHO HELD THE CHAIR'S OFFICES, read from the journals and calendars on
    # disk (officers.py), for the headings of the turns the chair takes in
    # a printed debate. The House's alone: the Senate's pages print none.
    tenures = officers.load()[0] if body == "H" else []
    # THE CHAMBER'S DAYS AS DATA, a file a term (write_term_records), from
    # what this run reads once: the bills' histories, for each bill's
    # amendments, reports and referrals; what the site data step wrote of the
    # ballots (floor_record); the officers' tenures; the bills' numbers.
    data = json.loads(Path(session_days.NARRATIVES).read_text(encoding="utf-8"))
    amendments, unplaced_amendments = amendments_on_sittings(days, data, body)
    fr = floor_record()
    # Each member by the seat they held in the day's term (Members.label).
    members.seats = fr.get("seats") or {}
    members.ballots = fr.get("ballots") or {}
    _today = build_date.today().isoformat()
    members.current = proceedings.vote_term(_today[:4], _today)
    if not members.seats:
        print("  WARNING: the floor record names no member's seat by term: every chip "
              "outside the current term is drawn without a seat, and a sitting member is "
              "matched outside the roster's term only where careers.json has them")
    elif not members.ballots:
        # NOT SILENT: a floor record from before 5 November 2026 carries no
        # ballots, and by_ballot then links among the seats shown, which no
        # longer hold every member who voted in a term
        print("  WARNING: the floor record names who held a seat but not who voted in each "
              "term (ballots): a name no roster matches is linked among the seats instead")
    floor = collections.defaultdict(list)
    for (b_, d_), day_ in days.items():
        if b_ == body:
            for it in day_.items:
                floor[(it.term, it.bill)].append((d_, it))
    acts_cache = {}

    def acts_of(term, bill):
        if (term, bill) not in acts_cache:
            acts_cache[(term, bill)] = CA.acts(
                ((data.get(term) or {}).get(bill) or {}).get("events"))
        return acts_cache[(term, bill)]
    retitled = collections.Counter()
    out_dir = site / "session" / body
    out_dir.mkdir(parents=True, exist_ok=True)

    urls, wrote, with_narr, linked, unlinked = [], 0, 0, 0, 0
    records = collections.defaultdict(list)
    drawn = {}                   # roll call -> the day whose page gives it "rc-<key>"
    ctx = {"members": members, "numbers": load_numbers(site), "years": years,
           "amendments": amendments, "cards": fr["cards"], "presided": fr["presiding"],
           "offices": published_officers(site), "acts": acts_of, "floor": floor,
           "data": data, "moments": fr.get("moments") or {}, "nobill": fr.get("nobill") or {}}
    # Each recording's start and length, and the channel's session recordings
    # by day, for the term file's `videos` and `recordings` (day_record).
    # SILENCE IS NOT SUCCESS: the index is in git (collected/videos/), so moments
    # that name recordings beside an index that reads as nothing is a broken
    # checkout, and every day before 2025 would lose its recording unsaid.
    ctx["facts"] = proceedings.video_facts()
    ctx["session_videos"] = session_videos(ctx["facts"])
    if ctx["moments"] and not ctx["facts"]:
        raise SystemExit(
            f"the floor record names recordings and the video index ({proceedings.VIDEO_DIR.as_posix()}"
            "/videos_*.csv, and the night's videos_*.csv beside it) reads as empty: the index is in "
            "git, so this checkout is missing it, and the chamber's days would lose their recordings.")
    # WHAT THE PAGE'S CARDS ARE DRAWN FROM (the record pages' bill cards,
    # 10 October 2026): each bill's index row, for its chip, byline and rail;
    # meta.json's committee codes, for a committee's link; and each floor
    # station's moment, for the time its card plays the day's recording at.
    draw = {"rows": load_rows(site), "codes": load_codes(site),
            "moments": fr.get("moments") or {}, "cards": fr["cards"],
            "nobill": fr.get("nobill") or {},
            # Each bill's history, and the amendments each sitting voted by
            # voice or division, for its card's closing line (closing_html).
            "data": data, "amendments": amendments}
    excused = 0
    order = mine[: a.limit] if a.limit else mine
    weeks = calendar_weeks(site)
    import queue_links as B2  # not build_site_v2: see queue_links.py
    journal_keys, jlinked = B2.journal_keys_from_queue(), 0
    for n, key in enumerate(order):
        day = days[key]
        date = day.date
        # Names are matched among the members serving this day's term
        # (Members: ONLY THE MEMBERS WHO SERVED THAT TERM COUNT).
        members.term = proceedings.vote_term(str(date)[:4], str(date))
        # THE SENATE JOURNAL IS READ FOR ONE THING: WHO WAS EXCUSED. Across
        # all 491 Senate files there are no UNANIMOUS CONSENT sections, no
        # REMARKS, no PERSONAL PRIVILEGE, and "spoke in favor" appears in three
        # files as ordinary English inside a speech. The Senate journal does
        # not record who spoke on which side, so there is nothing of that to
        # parse and the page says so instead of showing an empty section. It
        # does name the senators excused for the day, as each sitting opens,
        # and read_senate_day returns those in the shape the House's come in.
        blank = {"attributions": [], "debates": [], "unanimous_consent": []}
        if body == "S":
            narrative = journal_days.read_senate_day(date)
        elif date < JOURNAL_FROM:
            narrative = blank
        else:
            narrative = journal_days.read_day(date)
        if narrative.get("attributions") or narrative.get("debates"):
            with_narr += 1
        if any(r.get("names") for r in narrative.get("absences") or []):
            excused += 1

        for at in (narrative.get("attributions") or []):
            for nm in at["names"]:
                if members.slug(body, nm):
                    linked += 1
                else:
                    unlinked += 1
        def chair(who, _date=date):
            got = officers.chair_label(who, _date, tenures)
            if got != who:
                retitled[next((t for t in ("Deputy Speaker", "Speaker Pro Tempore")
                               if got.startswith(t)), "a member in the chair")] += 1
            return got
        # THE JOURNAL ITSELF, where the record holds its address: by the
        # number this day's rows cite and never by the date alone (see
        # build_site_v2.journal_url), so a page is linked to its own journal
        # or to none.
        jurl = B2.journal_url(date, day.journal, journal_keys) if day.journal else ""
        if jurl:
            jlinked += 1
        rec = day_record(day, narrative, jurl, ctx)
        records[members.term].append(rec)
        block, payloads = render(day, narrative, titles, years, members, S.E,
                                 chair=chair if tenures else None, rec=rec, ctx=draw)
        for rid in rollcall_ids(block):
            drawn.setdefault(rid, str(date))
        label = f"The {CHAMBER[body]}, {words(date)}"
        lead = _lead(day, narrative, date, body)
        prev_ = order[n - 1][1] if n > 0 else ""
        next_ = order[n + 1][1] if n + 1 < len(order) else ""
        nav = pager(body, date, prev_, next_, weeks)

        # From the root, with its slash: the canonical link, the citation and
        # the sitemap are the domain joined to this.
        path = f"/session/{body}/{date}.html"
        html = S.page(S.template(site), path=path, base=base,
                      title=f"{label} | Granite Record",
                      description=(f"What the New Hampshire {CHAMBER[body]} did on "
                                   f"{words(date)}: every bill, motion and vote, "
                                   "in the order the journal records them."),
                      og_title=label, globals={"GR_STATIC": True, "GR_REPORT": f"session:{body}/{date}"},
                      noscript="",
                      skip_label="Skip to the session day", sr_title="",
                      # CALENDAR, WHERE ITS TRAIL BEGINS: session days are in
                      # the Calendar's row (the header rows the owner approved
                      # on 7 and 20 November 2026), so the header and the trail
                      # say Calendar, where they said Committees from 10 October.
                      og_type="article", nav_current="calendar.html",
                      jsonld=LD.listing(label, lead, base, S.canon(path)), cite=False)
        payload = json.dumps(payloads, separators=(",", ":"))
        head = day_head(day, narrative, rec, jurl=jurl, label=label, path=path, base=base)
        full = ('<div id="results"><div class="wkpage sesspage">'
                + head
                + f'<nav class="wknav" aria-label="Other session days">{"".join(nav)}</nav>'
                + block
                + f'<nav class="wknav wkfoot" aria-label="Other session days">{"".join(nav)}</nav>'
                + f'<script type="application/json" id="sessvotes">{payload}</script>'
                "</div></div>")
        html = html.replace('<div id="results"></div>', full, 1)
        assert 'class="wkpage sesspage"' in html, f"{path}: no results slot"
        (site / path.lstrip("/")).write_text(S.clean_links(html), encoding="utf-8")
        urls.append(base + S.canon(path))
        wrote += 1

    # A run cut short by --limit leaves every page it did not build, and the
    # list of the pages there are: it names the whole chamber or it is not
    # written.
    if not a.limit:
        prune(out_dir, {k[1] for k in mine}, a.prune)
        moved, nowhere = rollcall_days(days, mine, body)
        write_days_index(site, body, [k[1] for k in mine], drawn, moved, nowhere)
        print(f"  {len(moved):,} {CHAMBER[body]} roll call(s) counted on another session day "
              f"than the roll-call file dates them, {len(nowhere):,} counted on none "
              "(session/days.json's at and none, for the votes page)")
        # SILENCE IS NOT SUCCESS: a day drawn and not written as data would
        # be a day missing from the chamber's list with nothing to say so.
        n_rec = sum(len(v) for v in records.values())
        assert n_rec == wrote, f"{wrote} days drawn and {n_rec} written as data"
        terms_written = write_term_records(site, body, records)
        bill_days = sum(len(d["bills"]) for v in records.values() for d in v)
        added = sum(sum(d["amendment_votes"].values()) for v in records.values() for d in v)
        print(f"  {len(terms_written)} term file(s) -> site/session/{body}/<term>.json: "
              f"{n_rec:,} days, {bill_days:,} bills voted on a day, {added:,} amendment "
              "votes the pages do not draw; "
              f"{sum(1 for v in records.values() for d in v if d['presiding']):,} days name "
              f"who presided, {sum(1 for v in records.values() for d in v if d['excused']):,}"
              f" count the excused by party; {len(unplaced_amendments):,} amendment row(s) "
              "on no sitting")
        # Their recordings, said (day_record): by a bill's moment, or by the
        # channel's own title for the day's session.
        days_ = [d for v in records.values() for d in v]
        by_title = sum(1 for d in days_ if d.get("videos")
                       and not day_videos(days[(body, d["date"])], ctx["moments"]))
        print(f"  {sum(1 for d in days_ if d.get('videos')):,} of {len(days_):,} days with a "
              f"recording: {by_title:,} of them by the channel's title for the day's session")

    # This chamber's days only, and all of them unless --limit cut the run
    # short: a limited run takes out only entries that were never an address.
    added, dropped = S.sitemap_merge(site, base, urls, f"/session/{body}",
                                     whole=not a.limit)
    if added or dropped:
        print(f"  sitemap.xml: {added} added, {dropped} no longer written taken out")

    print(f"  {wrote:,} {CHAMBER[body]} sitting days -> site/session/{body}/")
    print(f"    {jlinked:,} link their journal PDF ({len(journal_keys):,} journals "
          "from 2025 in archive/queue.csv)")
    print(f"    {with_narr:,} carry a journal narrative "
          f"(the journal starts {JOURNAL_FROM[:4]})")
    # Printed so that none at all, which is what a moved journal folder or a
    # changed opening looks like, cannot pass as a quiet chamber.
    print(f"    {excused:,} name the members the journal excused for the day")
    if body == "H":
        # The chair by the office held that day: none at all, with the
        # journals here, is the patterns no longer reading them.
        print(f"    {sum(retitled.values()):,} turn(s) in the chair the journal heads "
              "\"Speaker\" given to someone not the Speaker that day: "
              + (", ".join(f"{n:,} {k}" for k, n in sorted(retitled.items())) or "none")
              + f" ({len(tenures)} officers' tenures read)")
    named = linked + unlinked
    if named:
        # A WRONG LINK IS WORSE THAN NO LINK, so this number is meant to be
        # short of 100% -- a surname shared by two members of the same chamber
        # is left as text. It is printed so that a drop to nothing, which is
        # what a broken index looks like, cannot pass as normal.
        print(f"    {linked:,} of {named:,} speaker mentions resolved to a "
              f"member page ({100.0 * linked / named:.0f}%)")
    # THE NAMES LEFT AS WORDS, the most often first, so one that should have
    # linked -- a member the rosters and the term's ballots both miss -- is
    # named in the night's log rather than found on a page.
    if members.unmatched:
        top = members.unmatched.most_common(12)
        print(f"    {len(members.unmatched):,} name(s) left as words; the most often: "
              + ", ".join(f"{b} {n} ({c})" for (b, n), c in top))
    # A person's spelling that put nothing right is said, not passed over:
    # the record may have been corrected, or the key mistyped.
    used = {(b, s.lower()) for b, s, _n in members.respelled}
    for b, s, n in sorted(members.respelled):
        print(f"    spellings: {b} {s} read as {n} ({members.respelled[(b, s, n)]})")
    # This chamber's only: each chamber is drawn by a run of its own, and the
    # Senate's never meets a House name ("met on no session day: H poloszaj"
    # in the dry run of e82bd06, beside the House run's "read as Ploszaj (2)").
    idle = sorted(k for k in members.spellings if k not in used and k[0] == body)
    if idle:
        print(f"    spellings: {len(idle)} named in member_corrections.json and met on no "
              "session day: " + ", ".join(f"{b} {s}" for b, s in idle))


# A DAY THAT STOPPED EXISTING KEEPS ITS PAGE unless this removes it. This step
# owns site/session/<body>/ and writes a page per sitting; a sitting that a
# corrected date moved away from -- "The House, Saturday 19 September 2026" --
# would otherwise stay on disk, stay deployed and stay linkable from the
# calendar, which reads the pages off the disk.
#
# AND A WRITER RUN ON A SUBSET DESTROYS THE REST, in reverse: a narratives.json
# that held only some terms would take every other term's pages with it. So
# more than PRUNE_CEILING removals at once is refused -- nothing is removed and
# the step fails -- unless --prune says the person meant it. The first run
# after the corrections of 24 September 2026 removes 8 House pages and 5
# Senate ones.
PRUNE_CEILING = 25


def prune(out_dir, keep, allowed=False):
    """Remove the pages in out_dir whose date is not in `keep`. Returns the
    dates removed; refuses (SystemExit) past the ceiling without `allowed`."""
    stale = sorted(f for f in out_dir.glob("*.html")
                   if re.fullmatch(r"\d{4}-\d\d-\d\d", f.stem)
                   and f.stem not in keep)
    if len(stale) > PRUNE_CEILING and not allowed:
        raise SystemExit(
            f"REFUSED: {len(stale)} pages in {out_dir} are for sittings "
            f"narratives.json does not hold ({', '.join(f.stem for f in stale[:6])}"
            f"{', ...' if len(stale) > 6 else ''}). More than {PRUNE_CEILING} "
            "at once looks like a narratives.json missing whole terms, not a "
            "corrected date; nothing was removed. Rebuild the narratives, or "
            "pass --prune if these sittings really are gone.")
    for f in stale:
        f.unlink()
    if stale:
        print(f"  {len(stale)} page(s) removed for sittings the record no "
              f"longer holds: {', '.join(f.stem for f in stale)}")
    return [f.stem for f in stale]


SHARE = ('<button type="button" class="pshare" data-share>' + C.icon("share") + "Share</button>"
         '<span class="sharestate" role="status" aria-live="polite"></span>')


def day_head(day, narrative, rec, jurl, label, path, base):
    """THE SESSION DAY'S HEAD (the record head of the component plan, C6;
    the second-round prototype, approved): the trail, the day as its title,
    one line of what the chamber did, the facts -- its journal, when it
    assembled, the votes taken, the debates printed -- and the actions, Cite
    this page and Share. Who presided is the day's one line about it."""
    body, date = day.body, day.date
    removed, seq_items, cons = day_parts(day, narrative)
    seq_n = len({(it.term, it.bill) for it in seq_items})
    cons_n = len({(i.term, i.bill) for i in cons})
    n = len(day.bills)
    tail = ", in the order told below" if day.ordered else ", listed below by bill"
    ch = CHAMBER[body]
    if cons_n and seq_n:
        line = (f"The {ch} took up {n:,} bill{'' if n == 1 else 's'}: {cons_n:,} together on "
                f"the consent calendar, then {seq_n:,} one by one{tail}.")
    elif cons_n:
        line = (f"The {ch} took up {cons_n:,} bill{'' if cons_n == 1 else 's'}, together on the "
                "consent calendar.")
    elif seq_n:
        line = f"The {ch} took up {seq_n:,} bill{'' if seq_n == 1 else 's'}{tail}."
    else:
        line = f"The {ch} took no recorded vote on a bill that day."
    facts = []
    if day.journal:
        jword = re.sub(r"^HJ\b", "House Journal", re.sub(r"^SJ\b", "Senate Journal", day.journal))
        facts.append(["Journal", (f'<a class="jpdf out" href="{S.E(jurl)}" target="_blank" '
                                  f'rel="noopener">{S.E(jword)}</a>' if jurl else S.E(jword)),
                      f"PDF, as the {ch} printed it" if jurl else ""])
    o = narrative.get("opening") or {}
    if o.get("assembled"):
        facts.append(["Assembled", S.E(said_clock(o["assembled"]))])
    # WHO PRESIDED IS SAID ONCE, in the day's one general line under How
    # the Day Began (presiding_html; v18). The head named them again as chips
    # among its facts, a screen apart (the look of 10 October 2026).
    k = day.counts()
    counted = [f"{k[name]:,} {name}{'' if k[name] == 1 else 's'}"
               for name in ("roll call", "division") if k.get(name)]
    if counted or k.get("voice vote"):
        vv = k.get("voice vote", 0)
        facts.append(["Votes Taken", S.E(", ".join(counted) or f"{vv:,} voice vote{'' if vv == 1 else 's'}"),
                      S.E(f"{vv:,} voice vote{'' if vv == 1 else 's'}") if counted and vv else ""])
    # THE VOTES PAGE, FOR THE DAY'S ROLL CALLS (the owner, 12 November 2026),
    # BY THE SESSION DAY AND NOT BY THE FILE'S DATE (the review of 14 November
    # 2026): the roll-call file dates some of a day's roll calls a day or more
    # later, and a search of this day's date found none of the House's 13 of
    # 11 June 2020. /votes?day= finds the roll calls this page counts
    # (rollcall_days), and the link is drawn only where the page counts one
    # the roll-call file holds: a roll call the docket alone states is not on
    # the votes page.
    if any(v[0] == "rc" for v in day.votes("RC")):
        facts.append(["Roll Calls", f'<a href="votes?day={S.E(date)}&amp;body={S.E(body)}">'
                                    "Search this day&rsquo;s roll calls</a>"])
    dn = len(narrative.get("debates") or [])
    if dn:
        facts.append(["Debates Printed", f"{dn:,}", "in the permanent journal"])
    cite = S.cite_block(path, f"{label} | Granite Record", base, S.cited(str(day.date)))
    assert cite.endswith("</div>"), "the citation block no longer ends its row"
    note = ""
    if body == "S":
        note = ('<p class="rnote">The Senate journal does not record who spoke for or against '
                "a motion, so this is the vote record without the debate.</p>")
    elif date < JOURNAL_FROM:
        note = ('<p class="rnote">The journal is on record from 1997, so this day carries the '
                "vote record without the debate.</p>")
    # THE TRAIL LEADS UP TO THE CHAMBER'S PAGE OF SESSION DAYS (build_full_
    # sessions, 10 October 2026), at the day's term, where it led to the
    # directory's list at its year (2 October 2026: a sitting's page led
    # nowhere above itself); and the line's chamber is the same link.
    term = proceedings.vote_term(date[:4], date)
    days = f"{S.canon(f'session/{CHAMBER_PAGE[body]}.html')}?term={term}#day-{date}"
    line = S.E(line).replace(f"The {ch} ", f'The <a href="{S.E(days)}">{ch}</a> ', 1)
    return C.record_head({"trail": [["Calendar", "calendar.html"], [f"{ch} Session Days", days],
                                    ["Session Day", ""]],
                          "title": S.E(label), "line": line, "facts": facts,
                          "actions": cite[:-len("</div>")] + SHARE + "</div>",
                          "kind": "day"}) + note


def _lead(day, narrative, date, body="H"):
    n = len(day.items)
    b = len(day.bills)
    # Each vote once, the day's votes on no bill among them (session_days
    # Day.votes): the count of roll calls the page draws.
    k = day.counts()
    bits = [f"{n} action{'' if n == 1 else 's'} on {b} bill{'' if b == 1 else 's'}"] \
        if n else []
    if k:
        bits.append(", ".join(f"{v} {name}{'' if v == 1 else 's'}"
                              for name, v in sorted(k.items())))
    d = len(narrative.get("debates") or [])
    if d:
        bits.append(f"{d} debate{'' if d == 1 else 's'} printed in the "
                    "permanent journal")
    if body == "S":
        bits.append("The Senate journal does not record who spoke for or "
                    "against a motion, so this is the vote record without "
                    "the debate")
    elif date < JOURNAL_FROM:
        bits.append("The journal is on record from 1997, so this day carries "
                    "the vote record without the debate")
    return ". ".join(bits) + "."


if __name__ == "__main__":
    raise SystemExit(main())
