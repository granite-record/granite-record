#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-10.29
"""
Each member's Elections tab: the general elections on file in which the member
is recorded, newest first (the owner's design of 10 November 2026,
reports/design-elections-tab.md, approved with its defaults).

    python3 src/pages/build_member_elections.py --site site [--collected collected]
                                                [--report reports/elections_uncertain.md]

WHAT IT DOES. After build_elections.py, it adds an "elections" list to the
member's own file, site/legislators/<id>.json, which app.js draws the tab from
(a member with no row gets no key, and so no tab). Nothing else is written
but the report below. A key it wrote on an earlier run and no longer has a
row for is removed, so a rerun never leaves a stale one. No page, no
sitemap entry and no file is added to the deploy.

WHAT IT READS. The same things build_elections.py reads, and decides nothing
about who won: collected/election_<year>.json; the roster files; the owner's
corrections/members_elect.json (read, never written); and, for each election,
build_elections.decided(), which is build_members_elect.members_elect, the one
rule for who is elected, final or not, and whom a winner is.

THE MATCHING (the owner's approval of 10 November 2026):

  A WIN is the elections page's own: the winner members_elect links to a
  member by id. No second matcher is written here.

  A LOSS carries no person number, and is shown on a member's tab only where
  it is certain: the candidate's name, read first name first
  (build_members_elect.reading_order), is the member's name letter for
  letter, AND the race is a seat the member held in the term before or after
  that election. The roster holds one seat for each member -- a sitting
  member's, for the newest term, and a former member's, for the last term they
  served -- so "held" is that seat, in that term. The owner's
  corrections/members_elect.json "matches" for the race and the printed name
  settles it either way: an id shows the race on that member's tab, null keeps
  it off.

  A MIDDLE INITIAL ON ONE SIDE ONLY (the owner's report of 20 November 2026:
  the 2026 primary prints "Wayne M. Burton", the roster "Burton, Wayne", and
  his Strafford 10 card marked his two colleagues and not him). Where no
  member has the name letter for letter, the bill requests' matcher decides
  whether the two names can be one person (build_lsrs.compatible: the same
  surname, the same first name or a pair its NICKNAMES tables, a middle name
  only where one side has none and the other's is an initial) -- and the rest
  must be certain: the very seat held in the term before or after, the party
  the candidate filed under where both give one, a suffix that agrees, no
  other candidate in the race of the member's surname, and one member only
  (Roster.initial_match). A general's candidates and a primary's are read so;
  a special's are not: THE SPECIAL ELECTIONS, below, sends a middle initial
  to the owner's list, and widening that is hers to say.

  TWO FORMS OF ONE NAME THE OWNER TIED (20 November 2026: "Marty Jack and
  Michael Costable can be linked"). A printed name the owner's
  corrections/name_forms.json gives a form for is read as that form
  (Roster's `forms`, build_lsrs.name_forms, the file the bill requests'
  matcher reads): "Marty Jack" as "Martin Jack", "Michael Costable Jr." as
  "Michael Costable". The rest of the rule is unchanged -- the very seat held
  in the term before or after, one member only -- so the file ties a name,
  never a race.

  A MISPRINTED SURNAME (the owner, 5 December 2026: "Yes, add them", of the
  surnames the State Primary's files print otherwise than the record, 2016's
  Republican Merrimack 24 printing "Leavitte" for Leavitt). A file that
  prints surnames alone misprints a surname, and a surname alone is no whole
  name, so the owner ties it for the races it is printed in: an entry of her
  file with `in`, each "<day> <race key>" (build_lsrs.name_forms), is read in
  that race on that day only, and by the surname rule below -- the seat held,
  the party, no other candidate of the surname, one member only -- as if the
  file had printed the record's surname. The card still prints the file's.

  The same rule reads a race that is not final -- all of them, until the
  recount deadline has passed -- because members_elect draws no winner for
  one, and a winner it does not draw has no link to take. A winner it DOES
  draw and cannot link is left alone: that is its refusal, and a name match
  here must not override it.

  THE SEAT IN EACH TERM (10 November 2026). "The seat the member held" is the
  seat they printed on a bill of that term (text_sponsors.json, through
  build_members_elect.seat_history), with the roster's one seat for the term it
  belongs to, so that a former member of 2016 is matched to the seat they held
  in 2017-2018. A seat of a term on the 2012 districts is no evidence for an
  election held on the 2022 ones (build_members_elect.on_this_map).

  THE 2016-2022 HOUSE FILES PRINT A SURNAME ONLY, so "the same name" cannot be
  asked of them. A loss there is shown only on the weaker match this module
  says so about: the surname, the very seat held in the term before or after,
  the party where both give one, and no other candidate of the surname in the
  race (Roster.surname_match). A win there is linked by the elections page's own
  matching, which for these years is the seat held (by_history). The State
  Primary's files of those years print a surname too, the Senate's as the
  House's, and every race of theirs is marked so (race["surnames"]): a
  primary's candidate there is placed by the same weaker match.

  Never a looser string match. A candidate who could be a member and is not
  certain is not shown; the report names the race, the printed name, the likely
  member and why it is not certain, for the owner to settle in the hand file.

WHAT A ROW SAYS. The race as it was that year (its key: chamber, county and
district, seats, floterial), the result in the elections page's own words, the
member's votes, and -- for a race of one seat -- the share of every vote cast
in it, write-ins included, as the elections page does; a race of more than one
seat gives none, because a voter could choose several. The place among the
candidates. A race whose winner the owner holds back has neither. Where a race
is a recount's, the row says so; the first count is not on file. And "c", the
race's card as the elections page draws it (build_elections.race_card, the
same function), with the member's own row marked, which is what the tab
draws (the owner, 18 November 2026), its margin's label and figures with it
(build_elections.margin_chip, election_margin.py's one rule, 19 November
2026); the fields above stay for a reader of the JSON and for a row with no
card.

THE PRIMARIES (the owner, 19 November 2026). collected/primary_<year>.json
(src/parse/parse_sos_primary_results.py) is read too: a member's candidacy on
their own party's ballot is a row ("st": "primary", "pp": the party), matched
by the same certain rule as a loss above, never by the hand file (its matches
are the general's), and never on another party's ballot: the votes a file
lists for another party's candidates are left off the card and said in its
note. Each leader, as many as the seats, is marked "Nominated" (the owner,
20 November 2026; "Most votes" until then); the label has no letter. A
nominee placed by that rule links to their page, as a general's winner does,
and a candidate who lost links nowhere, as on a general's card
(nominee_links; the owner, 20 November 2026).
A race with no more candidates than seats is a card too, labelled Unopposed.

THE SPECIAL ELECTIONS (the owner, 19 November 2026, "Yes to all 9" of
reports/money-specials-design/specials-and-upcoming.md, A2 and A5).
collected/specials.json (src/parse/parse_sos_specials.py, read from the
Secretary of State's pages) is read too: each special a card ("st":
"special"), and each of its party primaries one ("st": "special-primary",
"pp" the party), by the same race_card and margin. A member is linked only on
the certain rule above, around the term the special fills: the name theirs
letter for letter and the seat theirs in that term or the one before or after
on the same lines (special_window, which says why the winner's rule is no
narrower). A middle initial the
roster does not carry is not the same name: such a winner goes to the
owner's list, never a looser match. Each row carries "cy", the cycle of the
general that elected the term whose seat it fills, and "u", the
Secretary of State's page; a tie's re-run "tie" (the tied year and the House
resolution). Nothing is said of whom a winner replaced: no page says (A5.5).
Nobody on a special's card is marked an incumbent: the mark is a general
election's and a State Primary's.

AN INCUMBENT IS ONE THE ROLL CALLS RECORD IN THE CHAMBER GOING INTO THE ELECTION
(27 November 2026). The asterisk says "Held a seat in the House on election
day", a statement of fact, so it is drawn on the record of who sat and nothing
weaker: the candidate is placed with certainty (member_for), and that member
is recorded in a roll call of the race's chamber on the last day the chamber
took one before the election, in the election's year (RollCalls.sat, from the
members' own files, site/legislators/<id>.json, which hold every recorded vote
with its day). The House's roll calls list every sitting member, voting or not,
so a member who is not on that day's had left.

Until then the mark was drawn where a bill of the term printed a seat for the
member, or the roster held one for that term. That missed a member who sponsored
nothing in the term: Thomas Southworth and Erik Johnson of Strafford 11 in 2024,
Johnson on the roll calls only from 28 March, were two of 78. And it marked
six whom the roll calls do not show sitting on the House's last roll-call day
before the election, who stood again: Ross Berry, whose last roll call of 2024
is 9 May, in Hillsborough 44; Dylan Germana, whose last is 8 January 2026, in
Cheshire 1; Kendall Snow and Fred Doucette, on no roll call of 2018; William
Pearson, whose last of 2016 is 1 June, a fortnight before the House's; and
Robert Forsythe, whose last of 2020 is 1 July.

What the roll calls cannot say is not drawn: a member who left after the
chamber's last roll-call day and before the election is still marked (the
record has no later day), a senator who missed every roll call of the Senate's
last day is not (the Senate's list those voting), and with no member file on
disk nobody is marked, which each builder says aloud.

THE ORDER (the owner, 19 November 2026): strictly newest first, under a
heading for each election cycle (app.js), a cycle's general and then its
primary. A special is under the cycle of the term whose seat it fills, by its
day (A5.4): the March 2026 special under 2024, above that cycle's general,
its primary after it. app.js draws each primary in a left column beside its
general in a right one, a special primary beside its special (the owner, 21
November 2026), and a tab with no primary as one column of cards.

WHERE NO PRIMARY IS SHOWN (the owner, 25 November 2026): a general or a special
with no primary of its own beside it carries "np", what the record shows of that
primary -- the special's page lists none, it is on file and nobody in it is
certainly the member, the reader refused its file, the file holds no such race,
or no file of the year is on disk (with_no_primary, NO_PRIMARY) -- and app.js
draws a box saying so in the primary's column.

UPCOMING ELECTIONS, ONLY FOR A MEMBER WHO HAS FILED (the owner, 19 November
2026: "Upcoming elections doesn't need to be included on members pages unless
they have actually filed to run again in 2028"; the dates themselves are on the
Calendar and the elections page, key_dates.election_dates). "up" in the
member's own file, which app.js draws above the newest cycle: the race the
member filed for, and the next state general election's filing period, primary
and general still ahead, each a day key_dates works out from the text of the
law in force on it (RSA 655:14, 653:8, 653:7) and cites. Written only for a
member with a filing on record in collected/filings_<year>.json
(filings_on_file, which says the file's shape) and a row on the tab. No such
file is on disk: the Secretary of State's filing lists are published from the
filing period (March 2028) and a later step is to read them. Until then no tab
has the card. A new member-elect's provisional page is held to the same
(build_elect_pages).

Nothing here asks the network.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict

import build_date
import build_elections as BE
import build_lsrs as BL
import build_members_elect as BME
import election_margin as EM
import key_dates as KD
import state_settings as ST

# The tab's rows are kept to what the page draws; the rest is in the race's card.
REPORT_DEFAULT = Path("reports") / "elections_uncertain.md"


def nfc_fold(name):
    """A name as compared: reading order, one form of each letter, case
    ignored. Accents are NOT taken off: Choiniere is not Choinière here."""
    return unicodedata.normalize("NFC", BME.reading_order(name)).casefold()


def differs(printed, member):
    """Whether two names build_lsrs.compatible takes as one differ by what
    Roster.initial_match is for -- a middle initial, or a first name's tabled
    short form -- and not by a suffix alone ("Michael Costable Jr." and
    "Costable, Michael": a father and a son can share the rest) or by
    punctuation alone, which stay the letter-for-letter rule's."""
    a, b = BL._parts(BME.reading_order(printed)), BL._parts(BME.reading_order(member))
    return bool(a and b) and (a[0] != b[0] or a[1] != b[1])


class Roster:
    """The sitting and former members, read for the one question: who is this
    printed name in this race. `terms` is the site's terms, newest first.
    `rolls` is the roll calls' record of who sat (RollCalls; roll_calls(site)),
    which incumbents() reads: without it nobody is marked an incumbent."""

    def __init__(self, sitting, former, terms, history=None, forms=None, rolls=None, frozen=None):
        """`frozen` is frozen_rosters(): {term: rows} of a term before the newest whose own
        roster is frozen, each row's seat held in that term by the member of its id."""
        self.members, self.by_name = {}, defaultdict(list)
        self.rolls = rolls if rolls is not None else RollCalls()
        # {folded printed form: the form the owner tied it to} (build_lsrs.name_forms).
        self.forms = dict(forms or {})
        # {(term, seat)} each member held: the roster's one seat for the term it
        # is the seat of, and every seat the member printed on a bill of a term
        # (BME.seat_history), which is how a former member of an older term, and a
        # sitting member's earlier seats, are matched to the seat they held then.
        seats = (history or {}).get("seats") or {}
        self.surnames = defaultdict(list)
        newest = terms[0] if terms else None
        for kind, rows in (("sitting", sitting), ("former", former)):
            for m in rows or []:
                served = (m.get("served") or {}).get("terms") or []
                held_in = newest if kind == "sitting" else (served[-1] if served else None)
                p = {"id": str(m.get("id")), "slug": m.get("slug") or "", "kind": kind,
                     "name": m.get("name") or "", "seat": BME.seat_of(m),
                     "term": held_in, "label": m.get("display_full") or m.get("name") or ""}
                if not p["id"] or p["id"] in self.members:
                    continue
                p["held"] = {(t, k) for t, ks in (seats.get(p["id"]) or {}).items() for k in ks}
                for other in m.get("member_ids") or []:
                    p["held"] |= {(t, k) for t, ks in (seats.get(str(other)) or {}).items()
                                  for k in ks}
                if p["seat"] and p["term"]:
                    p["held"].add((p["term"], p["seat"]))
                # AND THE SEAT A FROZEN ROSTER GIVES THEM IN ITS TERM (19 December 2026). After
                # the turn the sitting roster's one seat is the new term's, so a member re-elected
                # to another seat held only that one: on the build of 2027-2028 Alice Wade, Straf
                # 15 in 2025-2026 and Straf 21 now, lost her 2024 primary card, which the seat of
                # 2025-2026 matched while that roster was the sitting one. The term before's
                # roster is its freeze (prior_roster), the record of who held what then.
                for t, rows_ in (frozen or {}).items():
                    k = BME.seat_of((rows_ or {}).get(p["id"]) or {})
                    if k:
                        p["held"].add((t, k))
                p["readings"], p["sfx"] = BME.readings(p["name"])
                p["party"] = str(m.get("party") or "")[:1].upper()
                self.members[p["id"]] = p
                self.by_name[nfc_fold(p["name"])].append(p)
                for sur in {x for x, _f in p["readings"]}:
                    self.surnames[sur].append(p)

    def surname_match(self, name, key, window, race, party, printed=None):
        """([members], why not) for a candidate the results print as a surname
        (race["surnames"]: a general's House race of 2016-2022, and a State
        Primary's House or Senate race of those years). The weaker kind of match,
        said so in the report: the surname, the very seat held in the term
        before or after the election, the party the candidate filed under
        where both give one, and no other candidate of the surname in the race.
        One member only is a match. `printed` is the name as the race prints
        it where `name` is the owner's form of it (certain), so that the
        candidate is not taken for their own namesake."""
        rd, sfx = BME.surname_readings(name)
        if len(str(name).split()) > 1:
            rd = rd + BME.readings(name)[0]
        held = [p for p in self.members.values() if any((t, key) in p["held"] for t in window)]
        fits = BME.by_name(held, [(s, f) for s, f in rd], sfx)
        letters = {x for x in str(party or "").upper().replace("/", "")}
        fits = [p for p in fits if not p["party"] or not letters or p["party"] in letters]
        sur = {s for s, _f in rd}
        twins = [c for c in (race or {}).get("candidates") or []
                 if c["name"] != (printed or name)
                 and sur & {s for s, _f in BME.surname_readings(c["name"])[0]}]
        if twins and fits:
            return [], "another candidate of that surname is in the race"
        if len(fits) == 1:
            return fits, ""
        if len(fits) > 1:
            return [], "more than one member of that surname held the seat"
        return [], ""

    def surname_near(self, name, key):
        """The members who share a surname-only candidate's surname and have
        sat in the race's county (or, for the Senate, any), as labels with ids,
        for the report; never a link."""
        rd, _sfx = BME.surname_readings(name)
        m = BME.KEY_RE.match(key)
        county = m.group(1) if m else None
        found = []
        for sur in {s for s, _f in rd}:
            for p in self.surnames.get(sur, []):
                if county and not any(k.startswith(f"H|{county}|") for _t, k in p["held"]) \
                        and p["seat"] and not p["seat"].startswith(f"H|{county}|"):
                    continue
                found.append(f"{p['label']} [{p['id']}]")
        return ", ".join(sorted(set(found)))

    def initial_match(self, name, key, window, race, party):
        """([members], why not) for a printed name no member has letter for
        letter: one member who held the race's very seat in `window`, whose
        name build_lsrs.compatible says can be the printed one (a middle
        initial on one side only, or a NICKNAMES pair; never a bare prefix),
        with a suffix that agrees, of the party the candidate filed under
        where both give one, and no other candidate in the race of their
        surname. Anything less is nobody."""
        printed = BME.reading_order(name)
        _rd, sfx = BME.readings(name)
        held = [p for p in self.members.values() if any((t, key) in p["held"] for t in window)]
        fits = [p for p in held if BL.compatible(printed, BME.reading_order(p["name"]))[0]
                and BME.suffixes_agree(p["sfx"], sfx) and differs(printed, p["name"])]
        letters = set(BME.party_letters(party).replace("/", ""))
        fits = [p for p in fits if not p["party"] or not letters or p["party"] in letters]
        if len(fits) > 1:
            return [], "more than one member whose name fits held the seat"
        if not fits:
            return [], ""
        sur = {s for s, _f in fits[0]["readings"]}
        if any(c["name"] != name and sur & {s for s, _f in BME.readings(c["name"])[0]}
               for c in (race or {}).get("candidates") or []):
            return [], (f"{fits[0]['label']} [{fits[0]['id']}] fits but for a middle initial or a short "
                        "form, and another candidate of that surname is in the race")
        return fits, ""

    def certain(self, name, key, election, race=None, party="", window=None, initials=False):
        """([members], why not): the members a printed name in race `key` is,
        by the strict rule. One member only is a match. `window`, the terms a
        seat held counts in, is the general election's (the term before and
        the term after) unless given: a special's is its own (special_window).
        `initials`: where no member has the name letter for letter, a middle
        initial on one side only may still be certain (initial_match) -- a
        general's and a primary's candidates, never a special's."""
        year = int(election[:4])
        after = BME.term_after(year)
        # The term before is on the old districts for the election of 2022: no
        # evidence of a seat in the new map (BME.on_this_map).
        given = window is not None
        if not given:
            window = {t for t in (BME.term_before(after), after) if BME.on_this_map(t, year)}
        # A form the owner tied for this race, on this day, is read as that one first -- a
        # surname-only file's misprint (A MISPRINTED SURNAME) -- and on a race of whole names
        # a form she tied everywhere (TWO FORMS OF ONE NAME).
        scoped = self.forms.get((election, key, BL._fold(name)))
        if (race or {}).get("surnames"):
            return self.surname_match(scoped or name, key, window, race, party, printed=name)
        name = scoped or self.forms.get(BL._fold(name), name)
        same = self.by_name.get(nfc_fold(name), [])
        fits = [p for p in same if any((t, key) in p["held"] for t in window)]
        if len(fits) == 1:
            return fits, ""
        if len(fits) > 1:
            return [], "more than one member of that name held the seat"
        if not same:
            return self.initial_match(name, key, window, race, party) if initials else ([], "")
        why = []
        for p in same:
            if key not in {k for _t, k in p["held"]}:
                why.append(f"{p['label']} [{p['id']}] has {BME.race_words(p['seat']) if p['seat'] else 'no seat'} "
                           f"on record, not {BME.race_words(key)}")
            else:
                terms = sorted(t for t, k in p["held"] if k == key)
                why.append(f"{p['label']} [{p['id']}] held {BME.race_words(key)} in {', '.join(terms) or 'a term not on record'}, "
                           + (f"not {' or '.join(sorted(window))}" if given else
                              f"not the term before or after {election[:4]}"))
        return [], "; ".join(why)


def rank_of(race, cand, held):
    """(place, of) among the candidates the page shows: 1 + those with more votes."""
    shown = [c for c in race["candidates"] if BE.same_name(c["name"]) not in held]
    return 1 + sum(1 for c in shown if c["votes"] > cand["votes"]), len(shown)


def result_of(cand, me, drawn, race):
    """won | lost | tie | open, in the elections page's meaning: Elected only
    where members_elect draws the winner; a tie only where the record shows one
    (election_margin.tied: the race's seat count, and its count at the last seat
    shared), as the race's card says it; a race with any seat not final reads
    Result not final for the rest. A candidate the results leave unmarked
    ("elected": null) in a race that is no tie -- none is in a House or Senate
    file -- is not said to have lost: the record cannot say, so Result not
    final."""
    if cand["name"] in EM.tied(race):
        return "tie"
    if cand.get("elected") is True:
        return "won" if drawn else "open"
    return "open" if me.get("not_final") or cand.get("elected") is None else "lost"


def race_row(election, key, race, me, cand, drawn, held):
    """One row of the Elections tab, for candidate `cand` of race `key`: the
    race as it was that year, the result in the elections page's own words
    (result_of; `drawn` is whether members_elect draws them as a winner), the
    votes, the seats, and -- where no winner of the race is held back
    (`held`) -- the place among the candidates shown and, for a race of one
    seat, the share of every vote cast. `me` is members_elect's answer for
    the race. A member's tab draws it (app.js electionRow), and so does a new
    member-elect's provisional page (build_elect_pages)."""
    seats = race["seats"]
    row = {"d": election, "k": key, "a": BE.race_id(key), "r": result_of(cand, me, drawn, race),
           "v": cand["votes"], "s": seats}
    if race.get("floterial"):
        row["fl"] = 1
    if race.get("recounted"):
        row["rc"] = 1
    if me.get("recount"):
        row["rq"] = 1
    if not held:
        row["pl"], row["of"] = rank_of(race, cand, held)
        counted = sum(x["votes"] for x in race["candidates"]) + int(race.get("scatter") or 0)
        if seats == 1 and counted:
            row["sh"] = round(100 * cand["votes"] / counted, 1)
    return row


def election_rows(election, results, races_me, hand, roster, people):
    """({member id: [row, ...]}, [report line, ...]) for one election. Each
    row carries "c", the race's card as the elections page draws it
    (build_elections.race_card, the one function), the member's row marked."""
    rows, report = defaultdict(list), []
    matches = hand.get("matches") or {}
    tnotes = BE.totals_notes(results)
    for key in sorted(results["races"], key=BME.race_order):
        race, me = results["races"][key], races_me.get(key)
        if me is None:
            continue
        held = BE.held_names(hand, key)
        drawn = {e["n"]: e for e in me.get("elected") or []}
        said = matches.get(key) or {}
        for c in race["candidates"]:
            if BE.same_name(c["name"]) in held:
                continue
            won = drawn.get(BE.same_name(c["name"])) if c.get("elected") is True else None
            member = None
            if won is not None:
                # A drawn winner: the elections page's link, or none.
                member = roster.members.get(str(won["id"])) if won.get("id") else None
                if member is None and c["name"] not in said:
                    continue
            if member is None and c["name"] in said:
                v = said[c["name"]]
                if v is None:
                    continue
                member = roster.members.get(str(v))
                if member is None:
                    report.append((election, key, c["name"], "",
                                   f"the hand file names {v}, who is no sitting or former member"))
                    continue
            if member is None:
                got, why = roster.certain(c["name"], key, election, race, c.get("party"), initials=True)
                if got:
                    member = got[0]
                else:
                    near = (roster.surname_near(c["name"], key) if race.get("surnames")
                            else near_members(c["name"], key, people))
                    if near or why:
                        report.append((election, key, c["name"], near,
                                       why or "no member of exactly that name; the name fits "
                                              "only loosely"))
                    continue
            row = race_row(election, key, race, me, c, won is not None, held)
            inc = incumbents(key, race, election, roster, drawn, said) - held
            row["c"] = BE.race_card(key, race, me, results, tnotes, election, hand,
                                    mine=BE.same_name(c["name"]), anchor=False, inc=inc)
            if inc:
                row["inc"] = key[0]
            # The ballot the member ran on, for the box where no primary is shown (no_primary);
            # build() takes it off before the row is written.
            row["_pa"] = str(c.get("party") or "")
            rows[member["id"]].append(row)
    return rows, report


def member_for(c, key, race, election, drawn, said, roster):
    """The member candidate `c` of race `key` is, or None: the elections page's
    own link for a drawn winner, the owner's hand-file match, else the certain
    rule (Roster.certain) -- the order election_rows takes, with nothing
    reported. `drawn` is {name: members_elect's winner}, `said` the hand file's
    matches for the race."""
    won = drawn.get(BE.same_name(c["name"])) if c.get("elected") is True else None
    if won is not None and won.get("id"):
        return roster.members.get(str(won["id"]))
    if won is not None and c["name"] not in said:
        return None  # a winner the elections page draws and does not link: its refusal stands
    if c["name"] in said:
        return roster.members.get(str(said[c["name"]])) if said[c["name"]] is not None else None
    got, _why = roster.certain(c["name"], key, election, race, c.get("party"), initials=True)
    return got[0] if len(got) == 1 else None


def _day_of(mdy):
    """"6/4/2026" -> "2026-06-04", or "" where it is not such a day."""
    try:
        m, d, y = (int(x) for x in str(mdy).split("/"))
        return f"{y:04d}-{m:02d}-{d:02d}"
    except ValueError:
        return ""


# The members' own files, under the site folder: site/legislators/<id>.json.
ROLL_FILES = "legislators"


class RollCalls:
    """Who the roll calls record in each chamber, day by day: {member id:
    {"H" or "S": the days the member is recorded in a roll call of it}}, and
    from those the days each chamber took one. It answers one question, sat():
    whether a member is on the chamber's roll call the last day it took one
    before an election (AN INCUMBENT IS ONE THE ROLL CALLS RECORD, above)."""

    def __init__(self, days=None, unread=0):
        self.member = {str(m): {c: frozenset(ds) for c, ds in by.items()}
                       for m, by in (days or {}).items()}
        took = defaultdict(set)
        for by in self.member.values():
            for c, ds in by.items():
                took[c] |= ds
        self.chamber = {c: sorted(ds) for c, ds in took.items()}
        # The member files that would not read, for the builders' warning.
        self.unread = unread

    def __bool__(self):
        return any(self.chamber.values())

    def last_day(self, chamber, day):
        """The last day `chamber` took a roll call before `day` (ISO), in
        `day`'s own year, or "" where it took none: the day an election's
        incumbents are read on."""
        before = [d for d in self.chamber.get(chamber) or [] if d < day]
        return before[-1] if before and before[-1][:4] == day[:4] else ""

    def sat(self, member_id, chamber, day):
        """Whether the member is recorded in a roll call of `chamber` on
        last_day(chamber, day)."""
        last = self.last_day(chamber, day)
        return bool(last) and last in self.member.get(str(member_id), {}).get(chamber, ())


_ROLLS = {}


def roll_calls(site):
    """RollCalls of the members' own files under `site`, each read once a run:
    site/legislators/<id>.json holds every vote the member is recorded on
    (build_site_v2: "votes", each with "d", its day as the roll calls print it,
    and "k", the roll call's key, "2024-H-286", whose middle is the chamber),
    the absences with the votes. A file that will not read is counted (unread)
    and gives its member no day; no folder gives nobody one."""
    folder = Path(site) / ROLL_FILES
    where = str(folder.resolve())
    if where not in _ROLLS:
        days, unread = {}, 0
        for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                unread += 1
                continue
            mine = defaultdict(set)
            for v in (doc.get("votes") if isinstance(doc, dict) else None) or []:
                day = _day_of((v or {}).get("d"))
                parts = str((v or {}).get("k") or "").split("-")
                if day and len(parts) == 3 and parts[1] in ("H", "S"):
                    mine[parts[1]].add(day)
            if mine:
                days[f.stem] = mine
        _ROLLS[where] = RollCalls(days, unread)
    return _ROLLS[where]


def rolls_warning(rolls, site):
    """What a builder says aloud where the roll calls cannot be read, or "":
    with none on disk no candidate is marked an incumbent, and a build that
    drew no asterisk would otherwise look like one with no incumbents."""
    where = (Path(site) / ROLL_FILES).as_posix()
    if not rolls:
        return (f"no member file with a recorded vote under {where}/, so no candidate is marked an "
                "incumbent on any race card")
    if rolls.unread:
        return (f"{rolls.unread} member file(s) under {where}/ would not read, so the roll calls of "
                "those members mark nobody an incumbent")
    return ""


def held_on(member, chamber, day, rolls):
    """Whether `member` held a seat of `chamber` ("H" or "S") on `day`, an
    election's or a primary's, as the roll calls record it: on the chamber's
    roll call the last day it took one before `day`, in `day`'s year
    (RollCalls.sat). Not a seat a bill of the term printed, nor the roster's:
    those say a term, and a member who left in it and stood again was marked."""
    return rolls.sat(member["id"], chamber, day)


def incumbents(key, race, election, roster, drawn=None, said=None):
    """The candidates of race `key` (same_name) who held a seat in its chamber
    on election day (the owner, 19 November 2026: marked on the card, since 25
    November by an asterisk in the name's chip, build_elections.inc_mark), each
    by a certain match only (member_for) and by the roll calls (held_on, with
    the roster's RollCalls); a wrong mark is worse than none, so a candidate
    the rule cannot place, or the roll calls do not show sitting, is not
    marked."""
    chamber = key.split("|", 1)[0]
    out = set()
    for c in race["candidates"]:
        m = member_for(c, key, race, election, drawn or {}, said or {}, roster)
        if m and held_on(m, chamber, election, roster.rolls):
            out.add(BE.same_name(c["name"]))
    return frozenset(out)


PRIMARY_RE = "primary_*.json"


def primaries_on_file(collected):
    """[(primary day, document)] of every collected/primary_<year>.json
    (src/parse/parse_sos_primary_results.py), oldest first."""
    out = []
    for p in sorted(Path(collected).glob(PRIMARY_RE)):
        doc = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and doc.get("election") and isinstance(doc.get("races"), dict):
            out.append((doc["election"], doc))
    return out


# A write-in the file names with the party in the name's own cell: "Matthew Poulin, r".
PARTY_TAIL = re.compile(r",\s*([rdl])$", re.I)


def printed(c):
    """A primary's candidate with the name as a card prints it: the party a write-in's name
    ends with is their party, and a comma the file leaves after a name is none of it ("Jane
    Alden,", 2020 Belknap 4)."""
    name, party = str(c["name"]), c.get("party") or ""
    m = None if party else PARTY_TAIL.search(name)
    if m:
        name, party = name[:m.start()], m.group(1).lower()
    name = name.strip(" ,")
    return c if (name, party) == (c["name"], c.get("party") or "") else dict(c, name=name, party=party)


def one_letter_off(a, b):
    """The same word, or one of six letters or more with a single letter added, dropped or
    changed: "lamoreaux" and "lamoureaux"."""
    if a == b:
        return True
    a, b = sorted((a, b), key=len)
    if len(a) < 6 or len(b) - len(a) > 1:
        return False
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), len(a))
    return a[i + (len(a) == len(b)):] == b[i + 1:]


def on_ballot(name, general, ballot, loose=False):
    """The one candidate of the general election's race `general` who is on its ballot for the
    party `ballot` ("R", or "R/D" of both) under this surname, and this first name where both
    files print one; None where there is none, or more than one. `loose` takes a surname one
    letter off, as the two files of one year spell some."""
    mine, found = BME.readings(name)[0], []
    for g in (general or {}).get("candidates") or []:
        if ballot.upper() in BE.letters(g["party"]).split("/") and any(
                (s == t or loose and one_letter_off(s, t)) and (not f or not h or BME.same_first(f, h))
                for s, f in mine for t, h in BME.readings(g["name"])[0]):
            found.append(g)
    same = [g for g in found if BE.same_name(g["name"]) == BE.same_name(name)]
    found = same or found
    return found[0] if len(found) == 1 else None


def primary_race(race, general=None):
    """A primary's race as its card draws it: the candidates on that party's
    ballot -- of its party, or of none the file prints -- and, as
    "other_votes", the votes for candidates of another party, which the file
    lists (a few written in, 2026's Republican Strafford 21 printing three
    Democrats with 3 to 5 votes; a 0 for 2024's Democratic Strafford 15's
    Republican) and which are no campaign on this ballot.

    HELD TO THE GENERAL ELECTION'S BALLOT (26 December 2026). `general` is that
    year's general election's race, read from other files of the Secretary of
    State's. The files mark no nominee; the reader marks the most votes, as many
    as the seats, and that is right of a candidate of the ballot's own party:
    of 4,493 such, 2016 to 2026, all but 59 are on November's ballot for the
    party by surname, and those are spelt another way there or left the race.
    It is not a nomination of somebody with a few write-ins. So a candidate the
    file prints of no party, or of another, is Nominated only where November's
    ballot has them for this party, and is otherwise not settled (None). One of
    another party whom it does have is on the card, with the party that ballot
    gives, and "cross" where that is both parties' (a Republican the Democrats
    nominated too): 2022's Republican Cheshire 15 prints Schmitt, its first with 955
    votes, as a Democrat, and without that row its two seats read as unopposed.
    With no `general` given, the count alone is taken."""
    ballot = str(race.get("party") or "").lower()
    keep, gone = [], []
    for c in map(printed, race["candidates"]):
        party = str(c.get("party") or "").lower()
        held = (c.get("nominated") is True and general is not None and party != ballot
                and on_ballot(c["name"], general, ballot, loose=True))
        if party == ballot:
            keep.append(c)
        elif party:
            cross = held and str(held["party"]).lower() != ballot
            (keep if held else gone).append(dict(c, party=held["party"], cross=bool(cross)) if held else c)
        else:
            unsure = c.get("nominated") is True and general is not None and not held
            keep.append(dict(c, nominated=None) if unsure else c)
    out = dict(race, candidates=keep)
    if gone:
        out["other_votes"], out["other_rows"] = sum(c["votes"] for c in gone), len(gone)
    return out


def primary_races(doc, generals=None):
    """[(ballot, race key, the race as its card draws it)] of the State House and State Senate
    primaries of one document, in the pages' order, each race's ballots by their letter.
    `generals`, {race key: race} of that year's general election, holds each to November's
    ballot (primary_race): a race it does not have confirms nobody."""
    out = []
    for key, race in doc["races"].items():
        party, gkey = key.split("|", 1)
        if BME.KEY_RE.match(gkey):
            g = None if generals is None else generals.get(gkey) or {"candidates": []}
            out.append((party.upper(), gkey, primary_race(race, g)))
    return sorted(out, key=lambda r: (BME.race_order(r[1]), r[0]))


def primary_people(ballot, gkey, race, day, roster, numbered=None):
    """{the name printed: ([the member], or [], why it is nobody)} for a primary's race
    (primary_rows says the rule)."""
    found = {}
    for c in race["candidates"]:
        party = str(c.get("party") or "").upper()
        got, why = roster.certain(c["name"], gkey, day, race, c.get("party"), initials=True)
        if got and not party and got[0]["party"] != ballot:
            got, why = [], f"printed with no party on the {ballot} ballot; the member is not of it"
        m = (numbered or {}).get((gkey, BE.same_name(c["name"])))
        if not got and m and c.get("nominated") is True and m["party"] == ballot:
            got, why = [m], ""
        found[c["name"]] = (got, why)
    return found


def primary_cards(day, doc, roster, generals, winners):
    """[(ballot, race key, race, {its incumbents}, {same_name: a nominee's page})] of one
    primary for the elections search (elections_search.py): primary_races with a vote for somebody
    of the ballot (2016's Democratic Cheshire 11 gives its one name, O'Day, none, and November's
    ballot has O'Day for the other party). A nominee links as a member's tab links one (nominee_links), and to the page
    the general election's card links its winner to, where November's ballot has the nominee for
    this party under the same surname: `winners` is {race key: {same_name: page}}."""
    out = []
    for ballot, gkey, race in primary_races(doc, generals):
        if not any(c["votes"] for c in race["candidates"]):
            continue
        found = primary_people(ballot, gkey, race, day, roster)
        links = nominee_links(race, {n: g[0] if g else None for n, (g, _w) in found.items()})
        alone = Counter(s for c in race["candidates"] for s in {s for s, _f in BME.readings(c["name"])[0]})
        for c in race["candidates"]:
            n = BE.same_name(c["name"])
            g = c.get("nominated") is True and n not in links and on_ballot(c["name"], generals.get(gkey), ballot)
            if g and all(alone[s] == 1 for s, _f in BME.readings(c["name"])[0]):
                page = (winners.get(gkey) or {}).get(BE.same_name(g["name"]))
                if page:
                    links[n] = page
        out.append((ballot, gkey, race, incumbents(gkey, race, day, roster), links))
    return out


def primary_rows(day, doc, roster, numbered=None, generals=None):
    """({member id: [row, ...]}, [report line, ...]) for one primary day: a
    member's candidacy on their own party's ballot, by the general cards' own
    certain rule (Roster.certain: the whole name, or it but for a middle
    initial, and a seat held the term before or after; the stricter surname
    rule where the file prints surnames),
    never on another party's ballot. A candidate the file prints with no party
    is the member only where the member is of the ballot's party. `numbered` is
    {(race key, name): member} for the new winners of that year's general the
    General Court has numbered: the nominee this ballot prints under the same
    name for the same race is that winner, however the roster writes them. Each row is
    the general's shape with "st": "primary" and "pp", the ballot's party, and
    "c", the race's card (build_elections.race_card with primary=). `generals` as
    primary_races has it."""
    rows, report = defaultdict(list), []
    for ballot, gkey, race in primary_races(doc, generals):
        found = primary_people(ballot, gkey, race, day, roster, numbered)
        links = nominee_links(race, {n: g[0] if g else None for n, (g, _w) in found.items()})
        for c in race["candidates"]:
            got, why = found[c["name"]]
            if c.get("cross"):
                continue            # their own party's ballot is the member's row
            if not got:
                if why:
                    report.append((day, f"{ballot} primary {gkey}", c["name"],
                                   roster.surname_near(c["name"], gkey) if race.get("surnames") else "", why))
                continue
            member = got[0]
            row = {"d": day, "st": "primary", "pp": ballot, "k": gkey, "a": BE.race_id(gkey),
                   "r": "most" if c.get("nominated") is True else "not", "v": c["votes"],
                   "s": race["seats"]}
            if race.get("floterial"):
                row["fl"] = 1
            inc = incumbents(gkey, race, day, roster)
            row["c"] = BE.race_card(gkey, race, {}, doc, {}, day, {}, mine=BE.same_name(c["name"]),
                                    anchor=False, primary=ballot, inc=inc, links=links)
            if inc:
                row["inc"] = gkey[0]
            rows[member["id"]].append(row)
    return rows, report


def nominee_links(race, matched):
    """{same_name: the member's page} for a primary's card: each nominee
    ("nominated": true) whom `matched` ({printed name: member or None}, the
    certain rule's answer for each candidate) places, as a general's card
    links the winner members_elect places (the owner, 20 November 2026: a
    sitting member's chip on a primary's card was not a link). A candidate
    who was not nominated links nowhere, as a general's loser does not."""
    return {BE.same_name(c["name"]): m["slug"] for c in race["candidates"]
            for m in [matched.get(c["name"])] if m and m.get("slug") and c.get("nominated") is True}


def near_members(name, key, people):
    """The members a printed name might be, for the report only: the same
    surname and a first name that fits even loosely, in the race's county (or
    any, for the Senate). A list of labels with ids; never a link."""
    rd, _sfx = BME.readings(name)
    found = []
    m = BME.KEY_RE.match(key)
    county = m.group(1) if m else None
    for kind in ("sitting", "former"):
        for p in people.named(kind, rd):
            if not BME.answers(p, rd):
                continue
            if county and p["county"] and p["county"] != county and p["seat"] != key:
                continue
            found.append(f"{p['label']} [{p['id']}]")
    return ", ".join(sorted(set(found)))


def next_general(today):
    """The next state general election on or after `today` (ISO), by RSA
    653:7, or None (key_dates.next_general)."""
    return KD.next_general(today)


FILINGS = "filings_{year}.json"


def filings_on_file(collected, year):
    """{"person": {member id: race key}, "slug": {provisional page slug: race
    key}}: who has filed for `year`'s state primary, from
    collected/filings_<year>.json; both empty where there is no such file.

    THE FILE IS A LATER STEP'S, AND NONE IS ON DISK (19 November 2026). It is
    to be read from the Secretary of State's own lists of the filing period --
    "Cumulative Filings", "Declarations of Intent" and "Withdrawals", PDFs on
    the year's Election Details page -- each saved by a person with its
    address, day and sha256, read whole or refused, as the results are. This
    reads the shape that step is to write, and nothing else:

        {"election": "2028-11-07", "primary": "2028-06-13",
         "_source": [{"file": "records/sources/...pdf", "url": "...",
                      "saved": "2028-03-11", "sha256": "..."}],
         "filings": [{"race": "H|Strafford|21", "office": "State Representative",
                      "name": "Alice Wade", "party": "d", "filed": "2028-03-06",
                      "kind": "declaration of candidacy", "withdrew": "",
                      "person": "11286"}]}

    "race" is the race key the results use; "person" a member's id, or "slug"
    a new member's provisional page, written only on a certain match (the
    elections tab's rule); "withdrew" the day of a withdrawal, which takes the
    filing off. A campaign-finance registration is never a filing. A file this
    cannot read is refused (BME.Refused), never read in part."""
    out = {"person": {}, "slug": {}}
    p = Path(collected) / FILINGS.format(year=year)
    if not p.is_file():
        return out
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        rows = doc["filings"]
        assert isinstance(rows, list)
    except (ValueError, KeyError, TypeError, AssertionError) as e:
        raise BME.Refused(f"{p.as_posix()} is no list of filings ({type(e).__name__}): "
                          "no member's tab is given upcoming elections from it") from e
    for f in rows:
        race = str((f or {}).get("race") or "")
        if not BME.KEY_RE.match(race) or f.get("withdrew"):
            continue
        if f.get("person"):
            out["person"][str(f["person"])] = race
        elif f.get("slug"):
            out["slug"][str(f["slug"])] = race
    return out


def upcoming(key, races, today):
    """The next state elections for seat `key` after `today` (ISO): {"k" the
    seat, "s" its seats, "fl" 1 for a floterial, "e": [{"w" filing, primary or
    general, "d" its day, "u" a period's last day, "sec" the RSA section, "act"
    and "from" for a text an act put in force from a day, "href" its Laws page
    where the build has it}, ...]}, soonest first, only those not yet past.
    None where the seat is not in `races` (BME.races_on_file) or nothing is
    ahead."""
    race = (races or {}).get(key)
    g = next_general(today)
    if not race or g is None:
        return None
    out = []
    for w, sec in (("filing", "655:14"), ("primary", "653:8"), ("general", "653:7")):
        got = KD.in_force(sec, g.year)
        if got is None or (w == "filing" and KD.state_primary(g.year) is None):
            continue
        first, last, law = got
        if last.isoformat() < today:
            continue
        e = {"w": w, "d": first.isoformat()}
        if last != first:
            e["u"] = last.isoformat()
        e["sec"] = sec
        if law.act and law.since:
            e["act"], e["from"] = law.act, law.since
        href = KD.law_href(sec)
        if href:
            e["href"] = href
        out.append(e)
    if not out:
        return None
    up = {"k": key, "s": race["seats"]}
    if race.get("floterial"):
        up["fl"] = 1
    up["e"] = out
    return up


def upcoming_for(by_member, collected, districts, today):
    """{member id: upcoming()} of each member with a row on the tab (`by_member`)
    who has filed for the next general's primary (filings_on_file), for the
    race filed for. {} with no filing list: no card without a filing."""
    g = next_general(today)
    if g is None:
        return {}
    races, _clash = BME.races_on_file(districts)
    out = {}
    for mid, key in filings_on_file(collected, g.year)["person"].items():
        got = upcoming(key, races, today) if mid in by_member else None
        if got:
            out[mid] = got
    return out


def cycle_of(row):
    """The election cycle a row is drawn under on the tab (app.js groups by it):
    a general's or a primary's own year. A special election and its primary
    carry the cycle of the term whose seat it fills ("cy"), and so sit among
    that cycle's rows by their day."""
    return row.get("cy") or row["d"][:4]


SPECIALS = "specials.json"


def specials_on_file(collected):
    """[(special, [its candidacies], [(primary, [its candidacies]), ...], the
    Secretary of State's page)] of collected/specials.json
    (src/parse/parse_sos_specials.py), oldest first; [] where it is not there."""
    p = Path(collected) / SPECIALS
    if not p.is_file():
        return []
    doc = json.loads(p.read_text(encoding="utf-8"))
    pages = {s["file"]: s.get("address") or "" for s in doc.get("_source") or []}
    cands = defaultdict(list)
    for x in doc.get("candidacy") or []:
        cands[x["contest"]].append(x)
    contests = doc.get("contest") or []
    out = []
    for c in sorted((c for c in contests if c.get("stage") == "special"), key=lambda c: c["contest"]):
        prims = [(q, cands[q["contest"]]) for q in contests if q.get("for") == c["contest"]]
        out.append((c, cands[c["contest"]], sorted(prims, key=lambda q: q[0]["contest"]),
                    pages.get(c.get("source"), "")))
    return out


def special_race(contest, cands, general):
    """A special's race, or its primary's, as race_card draws one: its candidacies
    as a results file's candidates (most votes first), one seat, the district's
    towns and floterial from the race of the general that elected the term
    (`general`), "recounted" where its votes are a recount's. A primary's leader
    is "nominated", as the State Primary reader marks one: the most votes, alone;
    a tie at the top settles nothing (null)."""
    out = [{"name": x["printed"], "party": x.get("party") or "", "votes": x["votes"],
            "write_in": bool(x.get("write_in"))} for x in cands]
    out.sort(key=lambda c: (-c["votes"], c["name"]))
    if contest["stage"] == "primary":
        top = max((c["votes"] for c in out), default=0)
        lead = [c for c in out if c["votes"] == top and top > 0]
        for c in out:
            c["nominated"] = (True if len(lead) == 1 else None) if any(c is x for x in lead) else False
    else:
        won = {x["printed"] for x in cands if x.get("elected")}
        for c in out:
            c["elected"] = c["name"] in won
    race = {"seats": contest["seats"], "floterial": bool((general or {}).get("floterial")),
            "towns": list((general or {}).get("towns") or []), "scatter": 0, "candidates": out}
    if contest.get("recounted"):
        race["recounted"] = True
    return race


def special_window(term, cycle):
    """The terms in which a seat held is evidence for a candidate of a special in
    `term`: that term and the one before and after, each on the lines the term
    was elected on (BME.on_this_map) -- the general's rule (a seat held the term
    before or after), around the term the special fills. The winner too: the
    design's "the seat in that term" alone links few, because a member sworn in
    mid-term often prints no seat on a bill of that term (David Fracht, sworn in
    on 6 September 2023, has Grafton 16 on record for 2025-2026 only), and the
    same name letter for letter in the same district on the same lines a term
    later is the evidence a general election's loss is shown on."""
    a = int(term[:4])
    return {t for t in (BME.term_before(term), term, f"{a + 2}-{a + 3}") if BME.on_this_map(t, cycle)}


def special_rows(specials, generals, roster, people=None):
    """({member id: [row, ...]}, [report line, ...]) of the special elections
    (specials_on_file), each candidate linked by the certain rule in the term
    the special fills (special_window) and nowhere else. `generals` is {term:
    collected/election_<year>.json} of the generals on file, which give each
    district's towns and the tie a re-run follows."""
    rows, report = defaultdict(list), []
    for sp, cands, prims, page in specials:
        term, key = sp["term"], (sp.get("keys") or {}).get("results")
        cycle = int(term[:4]) - 1
        if not key or not BME.KEY_RE.match(key):
            continue
        general = ((generals.get(term) or {}).get("races") or {}).get(key)
        extra = {"cy": str(cycle)}
        if page:
            extra["u"] = page
        tie = {}
        cause = sp.get("cause") or {}
        if cause.get("kind") == "tie" and cause.get("of") and cause.get("resolution"):
            tie = {"y": cause["of"][:4], "hr": cause["resolution"].rsplit(" ", 1)[-1]}

        def link(c, day, race, where):
            got, why = roster.certain(c["name"], key, day, race, c.get("party"),
                                      window=special_window(term, cycle))
            if got:
                return got[0]
            near = near_members(c["name"], key, people) if people else ""
            if near or why:
                report.append((day, where, c["name"], near,
                               why or "no member of exactly that name; the name fits only loosely"))
            return None

        race = special_race(sp, cands, general)
        winner = next((c for c in race["candidates"] if c.get("elected")), None)
        found = {c["name"]: link(c, sp["election"], race, key) for c in race["candidates"]}
        me = {"seats": race["seats"], "elected": []}
        if winner is not None:
            e = {"n": BE.same_name(winner["name"])}
            m = found.get(winner["name"])
            if m:
                e.update(id=m["id"], s=m["slug"])
            me["elected"].append(e)
        for c in race["candidates"]:
            m = found.get(c["name"])
            if m is None:
                continue
            row = race_row(sp["election"], key, race, me, c, c is winner, frozenset())
            row.update(st="special", **extra)
            if tie:
                row["tie"] = tie
            row["c"] = BE.race_card(key, race, me, {}, {}, sp["election"], {}, mine=BE.same_name(c["name"]),
                                    anchor=False)
            # The ballot, and the parties whose special primaries the page lists (no_primary).
            row["_pa"] = str(c.get("party") or "")
            row["_sp"] = sorted({str(pc.get("party") or "").upper() for pc, _c in prims})
            rows[m["id"]].append(row)
        for pc, pcands in prims:
            ballot = str(pc.get("party") or "").upper()
            prace = special_race(pc, pcands, general)
            placed = {c["name"]: link(c, pc["election"], prace, f"{ballot} special primary {key}")
                      for c in prace["candidates"]}
            links = nominee_links(prace, placed)
            for c in prace["candidates"]:
                m = placed[c["name"]]
                if m is None:
                    continue
                row = {"d": pc["election"], "st": "special-primary", "pp": ballot, "k": key,
                       "a": BE.race_id(key), "r": "most" if c.get("nominated") is True else "not",
                       "v": c["votes"], "s": prace["seats"]}
                if prace.get("floterial"):
                    row["fl"] = 1
                row.update(extra)
                row["c"] = BE.race_card(key, prace, {}, {}, {}, pc["election"], {}, mine=BE.same_name(c["name"]),
                                        anchor=False, primary=ballot, links=links)
                rows[m["id"]].append(row)
    return rows, report


def sort_rows(rows):
    """Strictly newest first (the owner, 19 November 2026): a cycle's general,
    then its primary; within one election, the Senate before the House. (app.js
    pairs them: electionPairs.)"""
    return sorted(rows, key=lambda r: (cycle_of(r), r["d"], r["k"].startswith("S|")), reverse=True)


# THE BOX WHERE NO PRIMARY IS SHOWN (the owner on the bench, 25 November 2026: "I'd rather
# say that we should have a box on the left side where the primary box would usually go that
# specifically explains that there was no primary since otherwise it's a bit confusing"). A
# general or a special on the tab with no primary of its own beside it carries "np", what
# the record shows of that primary, and app.js draws the box from it in the primary's
# column. Only what the record says, never a reason it does not give ("w"):
#   special    the Secretary of State's page of the special lists no primary, or none of the
#              member's party ("other": it lists another party's)
#   unmatched  the primary of the member's ballot for the race is on file, and no candidate in
#              it is certainly the member (the certain rule, Roster.certain; or two races of
#              one day, which the clash rule shows in none)
#   unread     the State Primary reader refused the race, or the file that holds it (its
#              "_refused"), so it is not on file
#   none       the year's primary file is on disk and holds no such race, and no refusal
#              names one
#   nofile     no State Primary file for the year is on disk
# "pp" is the member's ballot where it is one party's, "pd" the primary's day where the
# file gives it. A row whose ballot the results print as no party has no box: which
# primary it would be is not on record.
NO_PRIMARY = ("special", "unmatched", "unread", "none", "nofile")


# A State Primary file names its party by the party's adjective ("2016-sp-belknap-house-
# democratic.xls"): the state's one party table's words for it (state_settings.party_words).
BALLOT_WORDS = {w.lower(): x for x, w in ST.party_words("adjective").items()}


def refused_holds(ref, ballot, key):
    """Whether a refusal of the State Primary reader (an entry of a primary file's
    "_refused") names the race of `ballot` ("D") for `key` ("H|Coos|7"), or a whole file
    that holds it: that party's House file of the race's county, or its Senate file whose
    districts take the race in. A file's name is read by its words -- its party, "house"
    and its county, or "state", "senate" and its first and last district -- as the reader
    names the files it reads (parse_sos_primary_results.HOUSE_FILE and SENATE_FILE; no page
    step imports the reader, _primaries_read_by_nothing, and _election_no_primary holds the
    two readings to one answer). A name read no other way, the reader's misspelt ones among
    them (its FILE_TYPOS), names no race: its box then says no result is on file."""
    if ref.get("race"):
        return ref["race"] == f"{ballot}|{key}"
    words = re.split(r"[-_.]", str(ref.get("file") or "").lower())
    if next((BALLOT_WORDS[w] for w in words if w in BALLOT_WORDS), None) != ballot:
        return False
    chamber, place = key.split("|")[:2]
    if "house" in words:
        return chamber == "H" and place.lower() in words
    if "state" in words and "senate" in words:
        ends = [int(w) for w in words[words.index("senate") + 1:] if w.isdigit()]
        return chamber == "S" and bool(ends) and ends[0] <= int(place) <= ends[min(1, len(ends) - 1)]
    return False


def no_primary(row, prims):
    """The "np" of a general's or a special's row with no primary beside it (NO_PRIMARY, above),
    or None where the ballot it ran on is no party's. `prims` is {year: (primary day,
    document)} of primaries_on_file. The row's "_pa" is the ballot, "_sp" a special's listed
    primaries' parties."""
    ballots = [b for b in str(row.get("_pa") or "").upper().split("/") if b]
    if not ballots:
        return None
    out = {"pp": ballots[0]} if len(ballots) == 1 else {}
    if row.get("st") == "special":
        listed = row.get("_sp") or []
        if any(b in listed for b in ballots):
            out["w"] = "unmatched"
        else:
            out["w"] = "special"
            if listed:
                out["other"] = 1
        return out
    got = prims.get(row["d"][:4])
    if got is None:
        return {"w": "nofile", **out}
    day, doc = got
    out["pd"] = day
    if any(f"{b}|{row['k']}" in doc["races"] for b in ballots):
        out["w"] = "unmatched"
    elif any(refused_holds(r, b, row["k"]) for r in doc.get("_refused") or [] for b in ballots):
        out["w"] = "unread"
    else:
        out["w"] = "none"
    return out


def with_no_primary(by_member, prims):
    """Give each general's or special's row that no primary of its own sits beside on the
    tab -- one of the member's own, of its kind, race and cycle, as app.js electionPairs
    pairs them -- its "np" (no_primary); and take the rows' private "_pa" and "_sp" off."""
    for rows in by_member.values():
        for r in rows:
            if r.get("st") in ("primary", "special-primary"):
                continue
            want = "special-primary" if r.get("st") == "special" else "primary"
            mate = any(x.get("st") == want and x["k"] == r["k"] and cycle_of(x) == cycle_of(r) for x in rows)
            np = None if mate else no_primary(r, prims)
            if np:
                r["np"] = np
        for r in rows:
            r.pop("_pa", None)
            r.pop("_sp", None)
    return by_member


def frozen_rosters(site, terms, root=Path(".")):
    """{term: {member id: row}} of the term before the site's newest (`terms`, newest first)
    where its own roster is frozen and the installed files are the newer term's
    (prior_roster.rows); {} before the turn, or with no freeze on disk."""
    if not isinstance(terms, list) or len(terms) < 2:
        return {}
    import prior_roster as PR
    rows = PR.rows(terms[1], Path(site), root)
    return {terms[1]: rows} if rows else {}


def build(site, collected, hand_path, today, sponsors=BME.SPONSORS_DEFAULT, up=None):
    """(rows by member id, report lines, elections) for the site folder.
    Given a dict `up`, fills it with the upcoming elections of each member with
    a row who has filed for the next general's primary ({member id:
    upcoming() of the race filed for}; filings_on_file)."""
    site = Path(site)
    sitting = BME.load_json(site / "legislators.json", "the sitting roster")
    former = BME.load_json(site / "former.json", "the former members")
    districts = BME.load_json(site / "districts.json", "the district table")
    meta = BME.load_json(site / "meta.json", "the site's meta.json, which names its terms")
    terms = meta.get("terms") if isinstance(meta, dict) else None
    history = BME.load_history(sponsors)
    roster = Roster(sitting, former, terms if isinstance(terms, list) else [], history,
                    BL.name_forms(), roll_calls(site), frozen=frozen_rosters(site, terms))
    items = BE.elections_on_file(collected)
    by_member, report, numbered = defaultdict(list), [], {}
    pages = BE.provisional(site)
    for election, _p, results in items:
        races_me, _rep, hand = BE.decided(results, sitting, former, districts, hand_path, today,
                                          BE.settled_in(items, election), history)
        # A new winner's chip links to their provisional page, as on the elections page's card.
        BE.with_pages(races_me, pages.get(election))
        numbered[election[:4]] = {(k, n): roster.members[v["id"]]
                                  for (k, n), v in (pages.get(election) or {}).items()
                                  if isinstance(v, dict) and v["id"] in roster.members}
        people = BME.People(sitting, former, BME.ballot_of(results))
        got, rep = election_rows(election, results, races_me, hand, roster, people)
        for mid, rows in got.items():
            by_member[mid] += rows
        report += rep
    # The primaries (the owner, 19 November 2026): each on the member's own party's ballot.
    prims = primaries_on_file(collected)
    races_of = {e[:4]: r["races"] for e, _p, r in items}
    for day, doc in prims:
        got, rep = primary_rows(day, doc, roster, numbered.get(day[:4]), races_of.get(day[:4], {}))
        for mid, rows in got.items():
            by_member[mid] += rows
        report += rep
    # The special elections and their primaries (the owner, 19 November 2026).
    specials = specials_on_file(collected)
    if specials:
        got, rep = special_rows(specials, {r.get("term"): r for _e, _p, r in items}, roster,
                                BME.People(sitting, former, ()))
        for mid, rows in got.items():
            by_member[mid] += rows
        report += rep
    # One row for each member and election. Two in one election would be two
    # races for one person, which a seat count cannot allow: neither is shown.
    clash = []
    for mid, rows in list(by_member.items()):
        seen = defaultdict(list)
        for r in rows:
            seen[r["d"]].append(r)
        for d, rs in seen.items():
            if len(rs) > 1:
                clash.append((d, mid, [r["k"] for r in rs]))
                by_member[mid] = [r for r in by_member[mid] if r["d"] != d]
        if not by_member[mid]:
            del by_member[mid]
    for d, mid, keys in clash:
        p = roster.members.get(mid, {})
        report.append((d, ", ".join(keys), p.get("name", ""), f"{p.get('label', mid)} [{mid}]",
                       "matched to more than one race of one election; shown in none"))
    # Where no primary sits beside a general or a special, what the record shows of it
    # (the owner, 25 November 2026; with_no_primary).
    with_no_primary(by_member, {day[:4]: (day, doc) for day, doc in prims})
    if up is not None:
        up.update(upcoming_for(by_member, collected, districts, today))
    return {mid: sort_rows(rs) for mid, rs in by_member.items()}, report, [i[0] for i in items]


def write_member_files(site, by_member, up=None):
    """Set "elections" in each member's own file, and "up" (upcoming) where
    `up` has the member and the member has a row; remove either from any that
    no longer has one. Returns (files changed, ids with no file)."""
    folder = Path(site) / "legislators"
    changed, missing = 0, []
    for mid in sorted(by_member):
        if not (folder / f"{mid}.json").is_file():
            missing.append(mid)
    for f in sorted(folder.glob("*.json")):
        mid = f.stem
        doc = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(doc, dict):
            continue
        want = by_member.get(mid)
        ahead = (up or {}).get(mid) if want else None
        if doc.get("elections") == want and doc.get("up") == ahead:
            continue
        for k, v in (("elections", want), ("up", ahead)):
            if v:
                doc[k] = v
            else:
                doc.pop(k, None)
        f.write_text(json.dumps(doc), encoding="utf-8")
        changed += 1
    return changed, missing


def report_text(report, elections):
    """The owner's list, as markdown: every candidate who could be a member
    and is not certain."""
    out = ["# Races not shown on a member's Elections tab",
           "",
           "Each is a candidate whose name could be a sitting or former member's and is not "
           "certain by the rule (the same name read first name first, and a seat the member "
           "held in the term before or after the election). To settle one, add the race and "
           "the name exactly as printed to `corrections/members_elect.json` under the "
           "election's day, in `matches`: a member id shows it on that member's tab, null "
           "keeps it off.",
           "",
           f"Elections read: {', '.join(elections) or 'none'}. {len(report)} to settle.",
           "",
           "| Election | Race | Printed name | Likely member | Why not certain |",
           "|---|---|---|---|---|"]
    for d, key, name, near, why in sorted(report, key=lambda x: (x[0], BME.race_order(x[1]) if BME.KEY_RE.match(x[1]) else (9,), x[2])):
        out.append(f"| {d} | {key} | {name} | {near or 'none found'} | {why.replace('|', '/')} |")
    return "\n".join(out) + "\n"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--site", default="site")
    ap.add_argument("--collected", default="collected")
    ap.add_argument("--hand", default=str(BME.HAND_DEFAULT))
    ap.add_argument("--report", default=str(REPORT_DEFAULT))
    ap.add_argument("--sponsors", default=str(BME.SPONSORS_DEFAULT),
                    help="text_sponsors.json, which holds the seat each member printed each term")
    a = ap.parse_args()
    today = build_date.today().isoformat()
    up = {}
    try:
        by_member, report, elections = build(a.site, a.collected, Path(a.hand), today, a.sponsors, up)
    except BME.Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    # Said loudly, not skipped: the older elections are linked by the seat held.
    gaps = BME.history_gaps(a.sponsors, BME.PAST_SPONSORS_DEFAULT, BME.CAREERS_DEFAULT)
    if gaps:
        n = sum(len(r["candidates"]) for _e, _p, doc in BE.elections_on_file(a.collected)
                if int(doc["election"][:4]) <= BME.HISTORY_UNTIL
                for r in doc["races"].values() if r.get("surnames"))
        print("member elections: " + BME.gap_line(gaps, n, "candidate(s)"), file=sys.stderr)
    if not elections:
        # No results on file: no tab anywhere, and none left from an earlier run.
        write_member_files(a.site, {})
        print(f"member elections: no results in {a.collected}/ (election_<year>.json): no tab")
        return 0
    if not by_member:
        print("member elections: FAILED: results are on file and no member has a row, which "
              "no roster explains", file=sys.stderr)
        return 1
    # Said loudly, not skipped: with no roll calls on disk no card marks an incumbent.
    if rolls_warning(roll_calls(a.site), a.site):
        print("member elections: WARNING " + rolls_warning(roll_calls(a.site), a.site), file=sys.stderr)
    changed, missing = write_member_files(a.site, by_member, up)
    if missing:
        # Said, not fatal: one member without a file is no reason to hold the build.
        print(f"member elections: WARNING {len(missing)} member(s) with rows have no "
              f"{a.site}/legislators/<id>.json, so no tab: {', '.join(missing[:8])}", file=sys.stderr)
    wins = sum(1 for rs in by_member.values() for r in rs if r["r"] == "won")
    lost = sum(1 for rs in by_member.values() for r in rs if r["r"] == "lost")
    prim = sum(1 for rs in by_member.values() for r in rs if r.get("st") == "primary")
    spec = sum(1 for rs in by_member.values() for r in rs if r.get("st") in ("special", "special-primary"))
    rows = sum(len(rs) for rs in by_member.values()) - prim - spec
    rp = Path(a.report)
    try:
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(report_text(report, elections), encoding="utf-8")
        said = f"{len(report)} to settle in {rp.as_posix()}"
    except OSError as e:
        said = f"{len(report)} to settle (the report could not be written: {e})"
    wins -= sum(1 for rs in by_member.values() for r in rs if r.get("st") == "special" and r["r"] == "won")
    lost -= sum(1 for rs in by_member.values() for r in rs if r.get("st") == "special" and r["r"] == "lost")
    print(f"member elections: {len(by_member)} members, {rows} rows ({wins} won, {lost} lost, "
          f"{rows - wins - lost} not final or tied), {prim} primary rows and {spec} special-election "
          f"rows; {changed} member files changed; {said}")
    nxt = next_general(today)
    filed = (Path(a.collected) / FILINGS.format(year=nxt.year)) if nxt else None
    print(f"member elections: upcoming elections on {len(up)} members' tabs"
          + (f", for the general election of {nxt.isoformat()}; " if nxt else
             "; RSA 653:7 gives no general election ahead; ")
          + (f"filings from {filed.as_posix()}" if filed and filed.is_file() else
             "no filing list on disk, so no member has filed on record"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
