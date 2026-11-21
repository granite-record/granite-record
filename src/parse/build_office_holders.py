#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-21.2
"""
Who held the Governor's office, each Executive Council district, the two United States
Senate seats and the two congressional districts, term by term, 1989 to 2026, with party,
into generated/office_holders.json. Nothing reads the file yet: it is the base for the
Governor's and the Council's pages (the entity model's step 7, design of 16 November 2026).

    python3 -I src/parse/build_office_holders.py            # the table and a diff; writes nothing
    python3 -I src/parse/build_office_holders.py --apply    # writes generated/office_holders.json
    ... --manuals DIR                                       # the Manuals' text somewhere else

No network. A person's run, like build_past_roster.py: the file is rewritten whole from the
sources below, never edited and never written from a subset (a run that cannot read every
source refuses), and git keeps it. `-I` because the Manuals' text is a download: it is only
ever read as text, and nothing is imported from beside it.

THE SOURCES, and how each prints the officers (read before a line of this was written):

  1989-2000  The Manual for the General Court, editions of 1989, 1991, 1993, 1995, 1997 and
             1999 (Nos. 51-56; the Internet Archive's OCR text in data/manuals/<year>/). An
             edition is printed at the start of a term, and three places in it name the holders:

    the State Government section, the sitting officers of the term:
                 Governor
                 January 1989 to January 1991, Constitution, Part II
                 Arts. 41,42
                 Judd Gregg, r, Greenfield             (1993 on in capitals: STEPHEN MERRILL, r, ...)
             and
                 EXECUTIVE COUNCILORS
                 January 1989 to January 1991, Constitution, Part II, Art. 60
                 District No. 1 — Raymond S. Burton, r&d, Bath
    the general election's summary, "the full name, residence, party designation and total
             number of votes", "the person ... receiving the largest number of votes" elected:
                 For Governor:
                 Judd Gregg, Greenfield, r    267,064         (1997: "Jeanne Shaheen, d 284. 1 75")
                 For United States Senator:  ...  For Representative in Congress: / First District:
                 For Executive Councilor: / First District:  ...  up to "For State Senator:"
    the page of the congressional delegation, portraits captioned in capitals, sitting as the
             edition was printed (no district, no party):
                 JUDD GREGG / U.S. Senator  ...  CONGRESSIONAL DELEGATION  ...  CHARLES BASS / U.S. Representative
    the list of the United States Senators (name, residence, party from 1993, the years; an
             open end, "1993-", is a senator sitting when the edition went to print; dated notes
             below it). The list of members of the US House prints no district and is not read.
             A Senate row of a term with no Senate race takes the election from the edition that
             printed it (a senator is elected for six years), and its party, where this term's
             printings give none, from an entry of the list whose years cover the term.

             The two Senate seats are told apart by what the editions print: Bob Smith was sworn
             in "following the resignation of Gordon J. Humphrey" (the note in the 1991 edition
             on), so the seat Humphrey held is Smith's, and Warren B. Rudman's, "1980-1993",
             is the one Judd Gregg took in 1993 -- seat "a" and seat "b" here. A seat is chosen
             for six years (the Seventeenth Amendment as the 1999 edition prints it), so every
             election of seat a falls six years after another (1990, 1996 ... 2020, 2026) and so
             does seat b's (1980, 1992, 1998 ... 2016, 2022); the Manuals' own four elections
             agree with that, and a results year that fits neither is refused.

  2001-2016  NOTHING ON THIS DISK: the Manuals of 2001-2015 (Nos. 57-64) are not here, and
             the Secretary of State's results files begin with 2016. These terms are gaps,
             listed in the file with the editions that would fill them; nothing is guessed in.

  2017-2028  The Secretary of State's results of the general elections of 2016 to 2026
             (records/sources/, read by src/parse/parse_sos_offices.py into
             collected/election_offices_<year>.json): the candidate the count elects, with the
             file, sheet and row of the totals. The winners of 2026 are rows marked pending.
             corrections/officials.json (the owner's file, read and never written) names the
             sitting holders; it is a second source of the 2025-2026 rows and of the pending
             ones, and they must agree (preflight holds that).

WHAT A ROW IS. One holder of one seat in one term: the two years after a general election,
keyed as the General Court keys its terms ("1997-1998"); an office's own term begins on its own
day, which a row gives (`from`, `to`) only where a source prints the day. A row says how it is
known (`basis`): "sitting", the edition's State Government section or list of senators names
them at the term's start; "elected", a count elects them to the term; or both. A Senate seat's
election fills three terms, and each is a row. A change in mid-term is a second row of the same
seat and term, dated where a source dates it, and nowhere else.

WHAT IS NEVER GUESSED. A name is taken where two printings agree on the surname (the section and
the summary of one edition, or the same surname printed for the seat in another edition); a name
the OCR left in one printing only, against another, is left empty with the reason. A party is a
single letter one of the row's own printings gives; a printing of two parties ("r&d", elected on
both nominations) gives none, and says so. Every row keeps its sources: the file, the line (or the
sheet and row), the words as printed, and how they were read.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import bisect
import datetime
import difflib
import json
import re

import build_members_elect as BME
import names as NM
import state_settings as ST
import terms as TM

OUT = Path("generated/office_holders.json")
MANUALS = Path("data/manuals")
RESULTS = Path("collected")
# The owner's file of officials, read through its one reader on a day before every successor's,
# so that a winner not yet in office is read as the file's "elect" and the run gives the same
# rows whatever day it is (build_entities.py reads it so too). A source row cites it as this.
OFFICIALS_CITED = "corrections/officials.json, through build_members_elect.read_officials"
FORMAT = 1

# year of the edition -> (its number, the term it is printed at the start of)
EDITIONS = {"1989": ("51", "1989-1990"), "1991": ("52", "1991-1992"), "1993": ("53", "1993-1994"),
            "1995": ("54", "1995-1996"), "1997": ("55", "1997-1998"), "1999": ("56", "1999-2000")}
RESULT_YEARS = (2016, 2018, 2020, 2022, 2024, 2026)
FIRST, LAST = 1989, 2026            # the terms the file answers for: 1989-1990 to 2025-2026
PENDING_TERM = TM.key(LAST + 1)     # the winners of the last election, not yet in office

# The editions that would fill the gap, as the Internet Archive names its copies of UNH
# Library's books (catalogue read 16 November 2026; nothing here asks for them), and the ones
# printed since, which no copy online was found for.
MISSING_EDITIONS = [
    ("57", "2001", "manualforgeneral57newh"), ("58", "2003", "manualforgeneral58newh"),
    ("59", "2005", "manualforgeneral59newh"), ("60", "2007", "manualforgeneral60newh"),
    ("61", "2009", "manualforgeneral61newh"), ("62", "2011", "manualforgeneral2011newh"),
    ("63", "2013", "manualforgeneral2013newh"), ("64", "2015", "manualforgeneral2015newh"),
    ("65", "2017", None), ("66", "2019", None), ("67", "2021", None), ("68", "2023", None),
    ("69", "2025", None)]
MISSING_WHERE = ("UNH's Scholars' Repository, scholars.unh.edu/court/, holds Nos. 1-64 (to 2015) as "
                 "PDFs (no item identifier of each is on this disk); the Internet Archive identifier "
                 "is the copy whose OCR text the editions on disk are. Nos. 65-69 (2017-2025): print "
                 "only, as far as was found; Nos. 67-69 are counted, not read.")

OFFICE_OF = {"governor": "governor", "executive-council": "executive-council",
             "us-house": "us-house", "us-senate": "us-senate"}
SEATS = (["governor"] + [f"executive-council|{n}" for n in range(1, 6)]
         + ["us-senate|a", "us-senate|b", "us-house|1", "us-house|2"])
ORDINAL = {"first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5"}
TERM_YEARS = {"governor": 2, "executive-council": 2, "us-house": 2, "us-senate": 6}
TERM_RULE = {
    "governor": "Const. Pt. 2, Art. 42: the governor is chosen biennially (src/lib/state_settings.json)",
    "executive-council": "Const. Pt. 2, Art. 60: five councilors biennially elected (src/lib/state_settings.json)",
    "us-house": "two years: a congressional district elects at every general election, as the "
                "Manuals' and the Secretary of State's returns of each one show",
    "us-senate": "six years: the Seventeenth Amendment, 'elected by the people thereof, for six "
                 "years', as the 1999 edition prints it"}

# The two Senate seats, by what the editions print (see the docstring). Each claim is read again
# from the text on every run, and the run refuses where it is not there.
SENATE_SEATS = {
    "a": {"holders": ("humphrey", "smith"), "cycle": 1990,
          "why": "the seat Gordon J. Humphrey resigned and Bob Smith was sworn into on 7 December 1990",
          "evidence": ("1991", r"Bob\s+Smith,\s+senator-elect\s+was\s+sworn\s+in\s+as\s+U\.S\.\s+Senator")},
    "b": {"holders": ("rudman", "gregg"), "cycle": 1992,
          "why": "the seat Warren B. Rudman held 1980-1993 and Judd Gregg from 1993, the other seat "
                 "being Smith's throughout",
          "evidence": ("1993", r"Warren\s+B\.\s+Rudman,\s+Nashua,\s+r\s+1980-1993")}}
SIX_YEARS = ("1999", r"by\s+the\s+people\s+thereof,\s+for\s+six\s+years")

# Changes in mid-term or at a term's very end that a source dates: (edition, pattern; the
# pattern's groups are the day's month, day and year). Each is read again on every run.
DATED = [
    {"seat": "us-senate|a", "surname": "smith", "term": "1989-1990", "field": "from", "edition": "1991",
     "pattern": r"Bob\s+Smith,\s+senator-elect\s+was\s+sworn\s+in\s+as\s+U\.S\.\s+Senator\s+by\s+U\.S\.\s+"
                r"Supreme\s+Court\s+Justice\s+David\s+Souter\s+on\s+December\s+(7),\s+(1990)",
     "month": "December", "read": "the day Bob Smith was sworn in as U.S. Senator, following the "
                                  "resignation of Gordon J. Humphrey (the list of senators' note)"},
    {"seat": "governor", "surname": "gregg", "term": "1991-1992", "field": "to", "edition": "1993",
     "pattern": r"Gregg\s+resigned\s+effective\s+January\s+(2),\s+(1993)",
     "month": "January", "read": "the day Judd Gregg's resignation as Governor took effect, so that he "
                                 "could be sworn in as U.S. Senator (the list of chief executives' note)"}]
NOT_DATED = [
    {"seat": "us-senate|a", "surname": "humphrey", "term": "1989-1990", "edition": "1991",
     "pattern": r"Senator\s+Humphrey\s+resigned\s+his\s+seat\s+early",
     "note": "resigned his seat early, before 7 December 1990, so that he could be sworn in as a State "
             "Senator on 5 December 1990; the day of the resignation is not printed"},
    {"seat": "us-house|1", "surname": "smith", "term": "1989-1990", "edition": "1991",
     "pattern": r"Bob\s+Smith,\s+senator-elect\s+was\s+sworn\s+in",
     "note": "sworn in as U.S. Senator on 7 December 1990; the day his House service ended is not printed"}]

HEADER = re.compile(r"^(?:\d[\d ]*\s+)?NEW\s+HAMPSHIRE\s+MANUAL(?:\s+\d[\d ]*)?$|^GENERAL\s+ELECTION(?:\s+[-–]?\s*\d[\d ]*)?$|^\d[\d ]*$")
VOTES = re.compile(r"^(?P<who>.*?[A-Za-z)\.,])\s+(?P<v>\d[\d ,.]*)$")
PARTY_AT_END = re.compile(r"(?:,\s*|\s+)(?P<p>(?:r|d|l|1|lib|ind(?:\s+am)?|i\.\s?[ra]|n\.l)\.?"
                          r"(?:\s*(?:&|and)\s*(?:r|d|l|1|lib))*)\.?\s*$", re.I)
MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"), 1)}


# ------------------------------------------------------------------ small readers

def collapse(s):
    return re.sub(r"\s+", " ", s or "").strip()


def surname(name):
    """The last word of a name that is not Jr., Sr. or a numeral, in lower case and letters only."""
    words = [re.sub(r"[^a-z'-]", "", w.lower()) for w in re.split(r"[\s,]+", name or "")]
    words = [w for w in words if w and w.strip("'-") not in NM.SUFFIXES]
    return words[-1].strip("'-") if words else ""


def votes_of(text):
    """A count as the OCR prints it ("1 19,742", "284. 1 75", "101 ,923") or None where it does not
    read as one: digits in groups of three after the first, a comma or full stop between."""
    t = re.sub(r"\s", "", text or "")
    if re.fullmatch(r"\d{1,3}(?:[,.]\d{3})+|\d{1,6}", t):
        return int(re.sub(r"\D", "", t))
    return None


def party_of(printed):
    """(party, why) of a printed label: the one letter where it names one party, else None and why."""
    p = collapse(printed).lower().replace(" and ", "&").replace(" ", "").rstrip(".")
    if not p:
        return None, "no party printed"
    letters = ST.party_letters(p)
    if letters is None:
        return None, f"the label {printed!r} is not one the party table reads"
    if len(letters) != 1:
        return None, f"printed {printed!r}, the nominations of {len(letters)} parties"
    return letters[0], ""


def day_of(text):
    """ISO day of "November 8, 1988"."""
    m = re.search(r"([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})", text or "")
    if not m or m.group(1).lower() not in MONTHS:
        return None
    return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()


def read_edition(year, root=MANUALS):
    """(path, [lines]) of one edition: exactly one text file in <root>/<year>/."""
    files = sorted((Path(root) / year).glob("*.txt"))
    if len(files) != 1:
        raise SystemExit(f"{Path(root) / year}: expected one .txt file, found {len(files)}; "
                         "nothing is written from part of the editions.")
    return files[0], files[0].read_text(encoding="utf-8", errors="replace").split("\n")


def find(lines, pattern, flags=0):
    """(line number, 1-based, of the first line where `pattern` begins, matched text) across line
    breaks, or (None, None)."""
    key = (id(lines), len(lines))
    if _JOINED.get("key") != key:
        starts, pos = [], 0
        for ln in lines:
            starts.append(pos)
            pos += len(ln) + 1
        _JOINED.update(key=key, text="\n".join(lines) + "\n", starts=starts)
    m = re.search(pattern, _JOINED["text"], flags)
    if not m:
        return None, None
    return bisect.bisect_right(_JOINED["starts"], m.start()), m


_JOINED = {}       # the last edition's text joined, for find()


def source_of(edition, path, line, printed, read):
    return {"source": f"Manual for the General Court, {edition} (No. {EDITIONS[edition][0]})",
            "file": f"data/manuals/{edition}/{Path(path).name}", "line": line,
            "printed": collapse(printed), "read": read}


# ------------------------------------------------------------------ the general election's summary

def candidate(line):
    """(name, party printed, votes) of a line of the summary, or None where it is not one."""
    s = collapse(line)
    m = VOTES.match(s)
    if not m:
        return None
    who, v = m.group("who"), m.group("v")
    write_in = "(write-in)" in who
    who = collapse(who.replace("(write-in)", ""))
    pm = PARTY_AT_END.search(who)
    if not pm and v.startswith("1 "):
        # the OCR's "1" for Libertarian's l, spaced from the count: "Steve Winter, Newbury. 1 1 3,709"
        who, v = who + ", 1", v[2:]
        pm = PARTY_AT_END.search(who)
    party = pm.group("p") if pm else ""
    body = who[:pm.start()] if pm else who
    # The OCR types a full stop for a comma ("Raymond S. Burton. Bath, r"): a full stop after a word
    # of two or more small letters, which ends no initial or abbreviation but "Jr", before a capital.
    body = re.sub(r"(?<=[a-z]{2})(?<!Jr)(?<!Sr)\.\s+(?=[A-Z])", ", ", body)
    parts = [p.strip(" .") for p in re.split(r",", body) if p.strip(" .")]
    if not parts:
        return None
    name = [parts[0]]
    for p in parts[1:]:
        if re.sub(r"[^a-z]", "", p.lower()) in NM.SUFFIXES and len(name) == 1:
            name.append(p + ("." if p.lower() in ("jr", "sr") else ""))
        else:
            break
    return {"name": ", ".join(name), "party_printed": party, "votes": votes_of(v), "votes_printed": v,
            "write_in": write_in}


def read_summary(lines):
    """{race: {"candidates": [...], "total": int|None, "lines": (first, last)}}, the election's day
    and the line it is printed on, of an edition's general election summary: from "The General
    Election was held ..." to "For State Senat...". Races: governor, us-senate, us-house|n,
    executive-council|n."""
    at, m = find(lines, r"The\s+General\s+Election\s+was\s+held\s+([A-Z][a-z]+\s+\d{1,2},\s+\d{4})")
    if at is None:
        raise SystemExit("an edition prints no 'The General Election was held' line")
    day = day_of(m.group(1))
    races, race, kind, unread = {}, None, None, []
    for i in range(at, len(lines)):
        s = collapse(lines[i])
        if not s or HEADER.match(s):
            continue
        h = re.match(r"(?i)^For\s+(.+?):?$", s)
        if h:
            what = h.group(1).lower()
            if what.startswith("state senat"):
                break
            kind = ("governor" if what == "governor" else "us-senate" if what == "united states senator"
                    else "us-house" if what.startswith("representative") and "congress" in what
                    else "executive-council" if what.startswith("executive council") else None)
            race = kind if kind in ("governor", "us-senate") else None
            if race:
                races[race] = {"candidates": [], "total": None, "first": i + 1}
            continue
        d = re.match(r"(?i)^(First|Second|Third|Fourth|Fifth)\s+District:?$", s)
        if d and kind in ("us-house", "executive-council"):
            race = f"{kind}|{ORDINAL[d.group(1).lower()]}"
            races[race] = {"candidates": [], "total": None, "first": i + 1}
            continue
        if race is None:
            continue
        t = re.match(r"(?i)^Total\s+Vote\s+(.+)$", s)
        if t:
            races[race]["total"] = votes_of(t.group(1))
            races[race]["total_line"] = i + 1
            race = None
            continue
        c = candidate(s)
        if c:
            c["line"], c["printed"] = i + 1, s
            races[race]["candidates"].append(c)
        else:
            unread.append((i + 1, s))
    return {"day": day, "day_line": at, "races": races, "unread": unread}


def winner(race):
    """(candidate, how) the summary's count elects, or (None, why)."""
    cands = race["candidates"]
    if not cands:
        return None, "no candidate read"
    if len(cands) == 1:
        return cands[0], "the only candidate printed"
    if any(c["votes"] is None for c in cands):
        return None, "a count the OCR left unreadable: " + "; ".join(c["printed"] for c in cands if c["votes"] is None)
    total, got = race.get("total"), sum(c["votes"] for c in cands)
    top = sorted(cands, key=lambda c: -c["votes"])
    if top[0]["votes"] == top[1]["votes"]:
        return None, "two candidates' counts read equal"
    lead = top[0]["votes"] - top[1]["votes"]
    if total is not None and total != got:
        # Votes the summary prints for no one (scattered write-ins) or a count the OCR misread: the
        # count still elects where the lead is more than all of the difference could undo.
        if lead <= abs(total - got):
            return None, (f"the counts read sum to {got:,}, the printed total is {total:,}, and the lead, "
                          f"{lead:,}, is not more than the difference")
        return top[0], (f"the most votes, {top[0]['votes']:,} of {total:,} printed; the counts read sum to "
                        f"{got:,}, and the lead, {lead:,}, is more than the difference")
    how = (f"the most votes, {top[0]['votes']:,} of {total:,} printed, the counts read adding up to the total"
           if total is not None else f"the most votes, {top[0]['votes']:,}; no total printed")
    return top[0], how


# ------------------------------------------------------------------ the State Government section

def read_sitting(lines, term):
    """{seat: (name, party printed, line, printed, period)} of the Governor and the Executive
    Council as the edition's State Government section names them, for the term it is printed at."""
    first, last = TM.years(term)
    out = {}
    # The Governor's span as printed is the holder's so far: "January 1993 to January 1997" in the
    # 1995 edition, Stephen Merrill's two terms. It must end with this term.
    pat = (rf"January\s+(\d{{4}})\s+to\s+January\s+{last + 1},\s+Constitution,\s+Part\s+II\s*\n\s*"
           r"Arts\.\s+41\s*(?:,|&)\s*42\s*\n(?:\s*\n)*([^\n]+)")
    at, m = find(lines, pat)
    if at is not None and int(m.group(1)) <= first:
        line = at + m.group(0).count("\n")
        g = re.match(r"^(?P<name>.+?),\s*(?P<p>[rd](?:\s*&\s*[rd])*)[,.]\s*(?P<town>.+)$", collapse(m.group(2)))
        if g:
            out["governor"] = (g.group("name"), g.group("p"), line, m.group(2),
                               f"January {m.group(1)} to January {last + 1}")
    pat = rf"EXECUTIVE\s+COUNCILORS\s*\n(?:\s*\n)*\s*January\s+{first}\s+to\s+January\s+{last + 1},\s+Constitution,\s+Part\s+II,\s+Art\.\s+60"
    at, m = find(lines, pat)
    if at is not None:
        for i in range(at, min(at + 20, len(lines))):
            d = re.match(r"^District\s+No\.\s+([1-5])\s*[-—–]+\s*(.+)$", collapse(lines[i]))
            if not d:
                continue
            parts = [p.strip() for p in d.group(2).split(",")]
            # "r. Auburn": the OCR's full stop for a comma after a party
            parts = [q for p in parts for q in (re.split(r"(?<=^[rd])\.\s+", p) if re.match(r"^[rd]\.\s", p) else [p])]
            party = next((p for p in parts[1:] if re.fullmatch(r"[rd](?:&[rd])*", p)), "")
            name = [parts[0]] + [p for p in parts[1:2] if re.sub(r"[^a-z]", "", p.lower()) in NM.SUFFIXES]
            out[f"executive-council|{d.group(1)}"] = (", ".join(name), party, i + 1, lines[i],
                                                       f"January {first} to January {last + 1}")
    return out


def read_senators(lines):
    """[(name, party printed, (first year, last year or None), line, printed)] of the recent entries
    (1975 on) of the edition's list of United States Senators. The years "1993-", with nothing after
    the hyphen but a mark, are a senator sitting when the edition was printed (last year None);
    "1979-90J" ended in 1990; an entry whose years do not read so ("19904") is left out."""
    at, _ = find(lines, r"UNITED\s+STATES\s+SENATORS\s+FROM\s+NEW\s+HAMPSHIRE")
    end, _ = find(lines, r"MEMBERS\s+OF\s+CONTINENTAL\s+CONGRESS")
    out = []
    for i in range(at, end or len(lines)):
        s = collapse(lines[i])
        m = re.match(r"^(?P<name>[A-Z][A-Za-z. ]+?(?:,\s*Jr\.)?),\s*(?P<town>[A-Z][A-Za-z ]+?)"
                     r"(?:[,.]\s*(?P<p>[rd]))?\s+(?P<y>1\s?9\s?[789]\s?\d.*)$", s)
        if not m:
            continue
        y = re.sub(r"\s", "", m.group("y"))
        closed = re.fullmatch(r"(19\d\d)-(\d{2}|\d{4})\D*", y)
        if closed:
            a, b = int(closed.group(1)), closed.group(2)
            years = (a, int(b) if len(b) == 4 else (a // 100) * 100 + int(b))
        elif re.fullmatch(r"(19\d\d)-\D*", y):
            years = (int(y[:4]), None)
        else:
            continue
        out.append((m.group("name"), m.group("p") or "", years, i + 1, s))
    return out


def read_delegation(lines):
    """[(name, title, line, printed)] of the edition's page of its congressional delegation, the
    portraits' captions in capitals ("JUDD GREGG" over "U.S. Senator"), around the words
    CONGRESSIONAL DELEGATION: the members sitting as the edition was printed, without district
    or party."""
    at, _ = find(lines, r"CONGRESSIONAL\s*\n[^\n]{0,12}DELEGATION")
    if at is None:
        return []
    out = []
    for i in range(max(0, at - 14), min(len(lines) - 1, at + 14)):
        s = collapse(lines[i])
        if not re.fullmatch(r"[A-Z][A-Z. ]+[A-Z]", s) or s in ("CONGRESSIONAL", "DELEGATION"):
            continue
        nxt = next((collapse(t) for t in lines[i + 1:i + 4] if collapse(t)), "")
        t = re.fullmatch(r"U\.S\.\s+(Senator|Congressman|Representative)", nxt)
        if t:
            out.append((s, "us-senate" if t.group(1) == "Senator" else "us-house", i + 1, f"{s} / {nxt}"))
    return out


def same_letters(caps, name):
    """A caption in capitals ("BILLZELIFF", the OCR's) ends with the surname of `name`."""
    return bool(surname(name)) and re.sub(r"[^a-z]", "", caps.lower()).endswith(re.sub(r"[^a-z]", "", surname(name)))


# ------------------------------------------------------------------ the seats

def senate_seat_of_year(year):
    """The Senate seat an election in `year` fills: six years after one of its own (SENATE_SEATS)."""
    for seat, s in SENATE_SEATS.items():
        if (year - s["cycle"]) % 6 == 0:
            return f"us-senate|{seat}"
    return None


def senate_seat_or_stop(year):
    """senate_seat_of_year, refusing a year that fits neither seat: a special election would need a
    source naming its seat."""
    seat = senate_seat_of_year(year)
    if seat is None:
        raise SystemExit(f"a United States Senate election in {year} fits neither seat's six-year cycle; "
                         "a special election would need a source naming its seat")
    return seat


def senate_seat_of_name(name):
    s = surname(name)
    for seat, row in SENATE_SEATS.items():
        if s in row["holders"]:
            return f"us-senate|{seat}"
    return None


def terms_of(office, year):
    """The terms an election of `year` fills."""
    return [TM.key(year + 1 + 2 * k) for k in range(TERM_YEARS[office] // 2)]


# ------------------------------------------------------------------ building

def manual_rows(editions):
    """The rows of 1989-2000, from {year: (path, lines)}."""
    rows = []
    for ed, rx in (SENATE_SEATS["a"]["evidence"], SENATE_SEATS["b"]["evidence"], SIX_YEARS):
        if find(editions[ed][1], rx)[0] is None:
            raise SystemExit(f"the {ed} edition no longer prints what the Senate seats rest on ({rx!r})")
    summaries = {ed: read_summary(lines) for ed, (path, lines) in editions.items()}
    senators = {ed: read_senators(lines) for ed, (path, lines) in editions.items()}
    for ed, (path, lines) in editions.items():
        no, term = EDITIONS[ed]
        first, _last = TM.years(term)
        summ = summaries[ed]
        sitting = read_sitting(lines, term)
        delegation = read_delegation(lines)
        election_year = int(summ["day"][:4])
        for seat in SEATS:
            office = seat.split("|")[0]
            district = seat.split("|")[1] if "|" in seat and office != "us-senate" else None
            row = {"seat": seat, "office": office, "district": district, "term": term,
                   "sources": [], "notes": []}
            forms = []
            # the State Government section: the Governor and the Council
            sit = sitting.get(seat)
            if sit:
                row["sources"].append(source_of(ed, path, sit[2], sit[3],
                                                f"the State Government section's sitting "
                                                f"{'Governor' if office == 'governor' else 'Executive Council'}, "
                                                f"{sit[4]}"))
                forms.append(("sitting", sit[0], sit[1]))
            # the summary of this edition's election, or for a Senate seat an earlier one's
            elected, at_ed, how = None, ed, ""
            race = summ["races"].get("us-senate" if office == "us-senate" else seat)
            if office == "us-senate" and race is not None and senate_seat_or_stop(election_year) != seat:
                race = None
            if race is not None:
                elected, how = winner(race)
                if not elected:
                    row["notes"].append(f"the {election_year} summary elects no one here: {how}")
            elif office == "us-senate":
                for ed2, summ2 in sorted(summaries.items()):
                    y2, r2 = int(summ2["day"][:4]), summ2["races"].get("us-senate")
                    if r2 and y2 < election_year and senate_seat_of_year(y2) == seat \
                            and term in terms_of("us-senate", y2):
                        w2, how2 = winner(r2)
                        if w2:
                            elected, at_ed = w2, ed2
                            how = (f"{how2}; a senator is elected for six years ({SIX_YEARS[0]} edition), "
                                   f"{terms_of('us-senate', y2)[0][:4]} to {terms_of('us-senate', y2)[-1][5:]}")
            if elected:
                day = summaries[at_ed]["day"]
                row["sources"].append(source_of(at_ed, editions[at_ed][0], elected["line"], elected["printed"],
                                                f"the {day[:4]} general election's summary: {how}"))
                row.update(election=day, votes=elected["votes"])
                forms.append(("elected", elected["name"], elected["party_printed"]))
            # the delegation's page: the members sitting as the edition was printed
            if office in ("us-senate", "us-house"):
                for name, kind, line, printed in delegation:
                    if kind != office:
                        continue
                    if (office == "us-senate" and senate_seat_of_name(name) == seat) or \
                            (office == "us-house" and elected and same_letters(name, elected["name"])):
                        row["sources"].append(source_of(ed, path, line, printed,
                                                        "the page of the congressional delegation: sitting "
                                                        "as the edition was printed (no district, no party)"))
                        forms.append(("sitting", name, ""))
            # the list of senators: sitting at print (an open end), and the party its entries print
            if office == "us-senate":
                for name, p, years, line, printed in senators[ed]:
                    if years[1] is None and senate_seat_of_name(name) == seat:
                        row["sources"].append(source_of(ed, path, line, printed,
                                                        "the list of United States Senators: the years end "
                                                        "open, a senator sitting as the edition was printed"))
                        forms.append(("sitting", name, p))
                if not any(f[2] for f in forms):
                    for ed2 in sorted(senators):
                        hit = [(n, p, y, ln, pr) for n, p, y, ln, pr in senators[ed2] if p and
                               senate_seat_of_name(n) == seat and y[0] <= first and (y[1] is None or y[1] >= first)
                               and any(surname(n) == surname(f[1]) for f in forms)]
                        if hit:
                            n, p, y, ln, pr = hit[0]
                            row["sources"].append(source_of(ed2, editions[ed2][0], ln, pr,
                                                            f"the list of United States Senators: the years "
                                                            f"{y[0]}-{y[1] or ''} cover this term, and the party"))
                            forms.append(("list", n, p))
                            break
            row["_forms"] = forms
            row["basis"] = [b for b in ("sitting", "elected") if any(f[0] == b for f in forms)]
            if not forms:
                row["notes"].append("no source of this edition names the holder")
            rows.append(row)
    settle_names(rows)
    for r in rows:
        r.pop("_forms", None)
    dated(rows, editions)
    return tidy(rows), summaries


def settle_names(rows):
    """A row's name and party from its printings (see the docstring)."""
    support = {}
    for r in rows:
        for _k, name, _p in r["_forms"]:
            support.setdefault((r["seat"], surname(name)), set()).add(r["term"])
    for r in rows:
        forms = r["_forms"]
        if not forms:
            r["name"], r["name_why_empty"], r["party"], r["party_printed"] = None, "no source names a holder", None, ""
            continue
        sur = {surname(f[1]) for f in forms}
        if len(sur) == 1:
            pick = next((f for f in forms if f[0] == "sitting" and not f[1].isupper()), None) \
                or next((f for f in forms if f[0] == "elected"), None) or forms[0]
            if pick[1].isupper():
                r["name"], r["name_why_empty"] = None, "printed in capitals only"
            else:
                r["name"] = pick[1]
            if len(forms) == 1 and len(support[(r["seat"], surname(pick[1]))]) < 2:
                r["notes"].append("the name is printed in one place this term and in no other term of the seat")
        else:
            strong = [f for f in forms if len(support[(r["seat"], surname(f[1]))]) >= 2]
            weak = [f for f in forms if f not in strong]
            if strong and len({surname(f[1]) for f in strong}) == 1 and all(
                    len(support[(r["seat"], surname(f[1]))]) == 1 for f in weak):
                pick = next((f for f in strong if not f[1].isupper()), strong[0])
                r["name"] = pick[1]
                r["notes"] += [f"the {f[0]} printing reads {f[1]!r}, a surname printed for the seat in no other "
                               f"term (the OCR's): the {pick[0]} printing's, printed in others, is taken" for f in weak]
            else:
                r["name"], r["name_why_empty"] = None, ("the printings differ: " + "; ".join(
                    f"{k} {n!r}" for k, n, _p in forms))
        r["name_forms"] = sorted({f[1] for f in forms if f[1] != r.get("name")})
        if not r["name_forms"]:
            del r["name_forms"]
        # party: one letter from the row's own printings, all that name one party agreeing
        single = {}
        printed = []
        for k, _n, p in forms:
            if not p:
                continue
            printed.append(p)
            letter, _why = party_of(p)
            if letter:
                single.setdefault(letter, []).append(k)
        r["party_printed"] = " / ".join(dict.fromkeys(printed))
        if len(single) == 1:
            r["party"] = next(iter(single))
        elif len(single) > 1:
            r["party"], r["party_why_empty"] = None, f"the printings name different parties: {r['party_printed']}"
        else:
            r["party"] = None
            r["party_why_empty"] = (party_of(printed[0])[1] if printed else "no printing of this term gives a party")


def dated(rows, editions):
    """The dated changes (DATED) and the undated notes (NOT_DATED), each read from its edition."""
    for d in DATED:
        path, lines = editions[d["edition"]]
        at, m = find(lines, d["pattern"])
        if at is None:
            raise SystemExit(f"the {d['edition']} edition no longer prints {d['pattern']!r}")
        day = datetime.date(int(m.group(2)), MONTHS[d["month"].lower()], int(m.group(1))).isoformat()
        src = source_of(d["edition"], path, at, m.group(0), d["read"])
        same = [r for r in rows if r["seat"] == d["seat"] and r["term"] == d["term"]]
        mine = [r for r in same if r.get("name") and surname(r["name"]) == d["surname"]]
        if mine:
            mine[0][d["field"]] = day
            mine[0]["sources"].append(src)
        elif d["field"] == "from":
            # a holder who took the seat in mid-term: a second row of the seat and term
            later = next(r for r in rows if r["seat"] == d["seat"] and r.get("name")
                         and surname(r["name"]) == d["surname"] and r["term"] > d["term"])
            rows.append({"seat": d["seat"], "office": later["office"], "district": later["district"],
                         "term": d["term"], "name": later["name"], "party": later["party"],
                         "party_printed": later["party_printed"], "basis": ["sitting"], "from": day,
                         "sources": [src], "notes": [f"name and party as the {later['term']} row reads them"]})
        else:
            raise SystemExit(f"{d['seat']} {d['term']}: no row of {d['surname']} to date")
    for d in NOT_DATED:
        path, lines = editions[d["edition"]]
        at, m = find(lines, d["pattern"])
        if at is None:
            raise SystemExit(f"the {d['edition']} edition no longer prints {d['pattern']!r}")
        for r in rows:
            if r["seat"] == d["seat"] and r["term"] == d["term"] and r.get("name") and surname(r["name"]) == d["surname"]:
                r["notes"].append(f"{d['note']} ({d['edition']} edition, line {at})")


def result_rows(results, officials):
    """The rows of 2017-2028 from {year: collected/election_offices_<year>.json}."""
    rows, absent = [], []
    for year, doc in sorted(results.items()):
        by_file = {Path(s["file"]).name: s for s in doc.get("_source") or []}
        for key, race in doc["races"].items():
            office = key.split("|")[0]
            if office not in OFFICE_OF:
                continue
            seat = senate_seat_or_stop(year) if office == "us-senate" else key
            district = key.split("|")[1] if "|" in key else None
            won = [c for c in race["candidates"] if c.get("elected")]
            printed = race["printed"][0]
            what, counts, fname, sheet, rown = printed
            src = {"source": "the Secretary of State's results of the general election of " + doc["election"],
                   "file": "records/sources/" + fname, "sheet": sheet, "row": rown,
                   "printed": f"{what}: " + ", ".join(f"{c} {n:,}" for c, n in zip(race["columns"], counts)),
                   "read": f"the most votes in the count, as src/parse/parse_sos_offices.py reads it into "
                           f"collected/election_offices_{year}.json ({race.get('count_from')})"}
            if fname in by_file:
                src["sha256"] = by_file[fname]["sha256"]
            for term in terms_of(office, year):
                # the pending term holds the last election's winners only: a senator elected
                # earlier is sitting in it, and nothing past the last term is this file's
                if term > PENDING_TERM or (term == PENDING_TERM and year != LAST):
                    continue
                row = {"seat": seat, "office": office, "district": district, "term": term,
                       "basis": ["elected"], "election": doc["election"], "contest": race["contest"],
                       "sources": [dict(src)], "notes": []}
                if len(won) != 1:
                    row.update(name=None, name_why_empty="the count elects no one alone (a tie, or none read)",
                               party=None, party_printed="")
                else:
                    w = won[0]
                    row.update(name=w["name"], party=party_of(w["party"])[0], party_printed=w["party"],
                               votes=w["votes"])
                    if row["party"] is None:
                        row["party_why_empty"] = party_of(w["party"])[1]
                if office == "us-senate":
                    row["notes"].append(f"elected for six years, {terms_of(office, year)[0][:4]} to "
                                        f"{terms_of(office, year)[-1][5:]} ({TERM_RULE['us-senate']}); the seat "
                                        f"is {seat[-1]}, whose elections fall every sixth year from "
                                        f"{SENATE_SEATS[seat[-1]]['cycle']}")
                if term == PENDING_TERM:
                    row["pending"] = True
                rows.append(row)
        for missing in doc.get("_not_on_file") or []:
            absent.append((year, missing))
    agree_with_officials(rows, officials)
    return tidy(rows), absent


def tidy(rows):
    """A row with no notes carries no "notes" key."""
    for r in rows:
        if not r.get("notes"):
            r.pop("notes", None)
    return rows


def officials_says(officials):
    """{(seat or "us-senate", term): [(name, party, where, takes_office)]} of the owner's file: the
    sitting holders (the last term) and the winners of the last election (the pending term)."""
    out = {}
    sit, nxt = TM.key(LAST - 1), PENDING_TERM

    def add(seat, rec, where):
        if not rec or not rec.get("name"):
            return
        out.setdefault((seat, sit), []).append((rec["name"], rec.get("party"), where, None))
        for kind in ("elect", "reelected"):
            e = rec.get(kind)
            if e and e.get("name"):
                out.setdefault((seat, nxt), []).append((e["name"], e.get("party"), f"{where}.{kind}",
                                                         e.get("takes_office")))
    add("governor", officials.get("governor"), "governor")
    for n, rec in sorted(((officials.get("council") or {}).get("districts") or {}).items()):
        add(f"executive-council|{n}", rec, f"council.districts.{n}")
    for n, rec in sorted(((officials.get("us_house") or {}).get("districts") or {}).items()):
        add(f"us-house|{n}", rec, f"us_house.districts.{n}")
    for i, rec in enumerate((officials.get("us_senate") or {}).get("seats") or []):
        add("us-senate", rec, f"us_senate.seats.{i}")
    return out


def agree_with_officials(rows, officials):
    """Each row of the last term and the pending one gains the owner's file as a second source
    where it names the same surname and party; a row it does not name, or names otherwise, is left
    as the results have it and listed (preflight's check fails on the list)."""
    says = officials_says(officials)
    for r in rows:
        if r["term"] not in (TM.key(LAST - 1), PENDING_TERM) or not r.get("name"):
            continue
        key = ("us-senate" if r["office"] == "us-senate" else r["seat"], r["term"])
        for name, party, where, takes in says.get(key, []):
            if surname(name) == surname(r["name"]) and (party or "").upper() == (r["party"] or ""):
                src = {"source": "the owner's file of officials", "file": OFFICIALS_CITED,
                       "key": where, "printed": f"{name}, {party}",
                       "read": ("the sitting holder the owner's file names" if r["term"] != PENDING_TERM
                                else "the winner the owner's file names, not yet in office")}
                r["sources"].append(src)
                if name != r["name"]:
                    r.setdefault("name_forms", []).append(name)
                if takes and r["term"] == PENDING_TERM:
                    r["from"] = takes
                    src["read"] += f", taking office on {takes} as the file says"
                break


def disagreements(rows, officials):
    """What the sources say differently: a sitting holder or winner of the owner's file no row
    carries, and a row of the last terms the file does not name."""
    out = []
    says = officials_says(officials)
    for (seat, term), names in sorted(says.items()):
        have = [r for r in rows if r["term"] == term and (r["seat"] == seat or (seat == "us-senate"
                                                                                and r["office"] == "us-senate"))]
        for name, party, where, _t in names:
            if not any(r.get("name") and surname(r["name"]) == surname(name) and r.get("party") == (party or "").upper()
                       for r in have):
                out.append({"seat": seat, "term": term, "officials_json": f"{where}: {name}, {party}",
                            "rows": [f"{r['seat']}: {r.get('name')}, {r.get('party')}" for r in have]})
    for r in rows:
        if r["term"] in (TM.key(LAST - 1), PENDING_TERM) and r.get("name") and not any(
                s.get("file") == OFFICIALS_CITED for s in r["sources"]):
            out.append({"seat": r["seat"], "term": r["term"], "row": f"{r['name']}, {r.get('party')}",
                        "officials_json": "names no one of that surname and party here"})
    return out


def gaps(rows, absent):
    """{seat: [(term, why)]} of every term 1989-1990 to the last with no row for the seat."""
    have = {(r["seat"], r["term"]) for r in rows if r.get("name")}
    empty = {(r["seat"], r["term"]): r.get("name_why_empty") for r in rows if not r.get("name")}
    out = []
    for seat in SEATS:
        office = seat.split("|")[0]
        missing = []
        for y in range(FIRST, LAST + 1, 2):
            term = TM.key(y)
            if (seat, term) in have:
                continue
            if (seat, term) in empty:
                why = f"a row with no name: {empty[(seat, term)]}"
            elif y <= 2000:
                why = "no edition names a holder"
            elif y <= 2015:
                why = "no Manual of these years is on this disk (Nos. 57-64), and the results files begin with 2016"
            else:
                filling = [e for e in range(y - TERM_YEARS[office] + 1, y, 2) if e % 2 == 0
                           and term in terms_of(office, e)
                           and (office != "us-senate" or senate_seat_of_year(e) == seat)]
                e = filling[0] if filling else y - 1
                # the reader's own words for what it did not find ("Representative in Congress,
                # district 1"), those of this seat only
                words = {"governor": r"Governor", "us-senate": r"Senator",
                         "us-house": rf"Congress, district {seat[-1]}\b",
                         "executive-council": rf"Council\w*,? (?:district )?{seat[-1]}\b"}[office]
                said = [m for yr, m in absent if yr == e and re.search(words, m)]
                why = (f"elected at the {e} general election, before the results files on disk (2016 on)"
                       if e < 2016 else
                       f"the {e} results for this seat are not on disk ({'; '.join(said)})" if said else
                       f"the {e} results name no winner here")
            missing.append({"term": term, "why": why})
        if missing:
            out.append({"seat": seat, "terms": missing, "count": len(missing)})
    return out


def sort_key(r):
    return (SEATS.index(r["seat"]), r["term"], r.get("from") or "")


def build(editions, results, officials):
    """The document, from {edition: (path, lines)}, {year: results doc} and the owner's file."""
    if sorted(editions) != sorted(EDITIONS):
        raise SystemExit(f"the editions read are {sorted(editions)}, not {sorted(EDITIONS)}: nothing is "
                         "written from part of them")
    if sorted(results) != list(RESULT_YEARS):
        raise SystemExit(f"the results read are {sorted(results)}, not {list(RESULT_YEARS)}")
    mrows, _summ = manual_rows(editions)
    rrows, absent = result_rows(results, officials)
    rows = sorted(mrows + rrows, key=sort_key)
    doc = {
        "format": FORMAT,
        "_about": [
            "Who held the Governor's office, each Executive Council district, the two United States Senate "
            "seats and the two congressional districts, term by term, with party. Written whole by "
            "src/parse/build_office_holders.py --apply, a person's run; read by nothing yet.",
            "A term is the two years after a general election, keyed as the General Court keys its terms; an "
            "office's own term begins on its own day, which a row gives (from, to) only where a source prints "
            "it. basis says how the row is known: sitting (the edition names the holder at the term's start), "
            "elected (a count elects them to it), or both. A change in mid-term is a second row of the seat "
            "and term, dated where a source dates it.",
            "1989-2000: the Manual for the General Court, editions of 1989 to 1999. 2001-2016: nothing on this "
            "disk (gaps). 2017-2026: the Secretary of State's results, and corrections/officials.json for the "
            "sitting holders. pending: the winners of 2026, not yet in office.",
            "A name is one two printings agree on; a party is one letter a row's own printings give. Where the "
            "OCR is garbled or the printings differ, the field is empty and says why. Every row carries its "
            "sources, each with the words as printed and how they were read."],
        "seats": [{"seat": s, "office": s.split("|")[0],
                   "district": s.split("|")[1] if "|" in s and not s.startswith("us-senate") else None,
                   "term_years": TERM_YEARS[s.split("|")[0]], "term_rule": TERM_RULE[s.split("|")[0]],
                   **({"why": SENATE_SEATS[s[-1]]["why"],
                       "elected_every_six_years_from": SENATE_SEATS[s[-1]]["cycle"]}
                      if s.startswith("us-senate") else {}),
                   **({"note": "a district keeps its number through redistricting; the towns in it are not "
                               "this file's"} if s.startswith(("executive-council", "us-house")) else {})}
                  for s in SEATS],
        "editions_read": {ed: {"number": no, "term": term, "file": f"data/manuals/{ed}/{Path(editions[ed][0]).name}"}
                          for ed, (no, term) in EDITIONS.items()},
        "results_read": [f"collected/election_offices_{y}.json" for y in RESULT_YEARS],
        "editions_missing": {"where": MISSING_WHERE,
                             "editions": [{"number": no, "year": yr, "term": TM.key(int(yr)),
                                           "internet_archive": ia} for no, yr, ia in MISSING_EDITIONS]},
        "tenures": rows,
        "gaps": gaps(rows, absent),
        "disagreements": disagreements(rows, officials),
    }
    doc["counts"] = counts(doc)
    return doc


def counts(doc):
    rows = doc["tenures"]
    by_office, by_source, named = {}, {}, 0
    for r in rows:
        by_office[r["office"]] = by_office.get(r["office"], 0) + 1
        kinds = sorted({"manual" if s["file"].startswith("data/manuals") else
                        "results" if s["file"].startswith("records/sources") else
                        "owner's file" if s["file"] == OFFICIALS_CITED else s["file"]
                        for s in r["sources"]})
        k = "+".join(kinds)
        by_source[k] = by_source.get(k, 0) + 1
        named += bool(r.get("name"))
    return {"rows": len(rows), "named": named, "pending": sum(1 for r in rows if r.get("pending")),
            "by_office": dict(sorted(by_office.items())), "by_source": dict(sorted(by_source.items())),
            "gap_terms": sum(g["count"] for g in doc["gaps"])}


# ------------------------------------------------------------------ checks the file is held to

def overlaps(rows):
    """[(seat, term, why)] where one seat's rows of a term cannot all be true: more than one with no
    day, or days out of order."""
    out = []
    by = {}
    for r in rows:
        by.setdefault((r["seat"], r["term"]), []).append(r)
    for (seat, term), rs in sorted(by.items()):
        if len(rs) < 2:
            continue
        rs = sorted(rs, key=lambda r: r.get("from") or "")
        if sum(1 for r in rs if not r.get("from")) > 1:
            out.append((seat, term, "two rows with no day they began"))
            continue
        for a, b in zip(rs, rs[1:]):
            if a.get("to") and b.get("from") and a["to"] > b["from"]:
                out.append((seat, term, f"{a.get('name')} to {a['to']}, after {b.get('name')} from {b['from']}"))
            if a.get("from") and b.get("from") and a["from"] == b["from"]:
                out.append((seat, term, "two rows from the same day"))
    return out


def unsourced(rows):
    """Rows with no source, or a source lacking its file, its place, the words or how they were read."""
    bad = []
    for r in rows:
        if not r.get("sources"):
            bad.append((r["seat"], r["term"], "no source"))
        for s in r.get("sources") or []:
            where = s.get("line") or (s.get("sheet") is not None and s.get("row")) or s.get("key")
            if not (s.get("file") and where and s.get("printed") and s.get("read")):
                bad.append((r["seat"], r["term"], f"a source lacks its file, place, words or reading: {s}"))
    return bad


# ------------------------------------------------------------------ the run

def load_inputs(manuals=MANUALS):
    editions = {ed: read_edition(ed, manuals) for ed in EDITIONS}
    results = {}
    for y in RESULT_YEARS:
        p = RESULTS / f"election_offices_{y}.json"
        if not p.exists():
            raise SystemExit(f"{p} is not here; nothing is written from part of the results")
        results[y] = json.loads(p.read_text(encoding="utf-8"))
    return editions, results, read_hand()


def read_hand():
    """The owner's file of officials, as its one reader gives it on a day before every successor's."""
    return BME.read_officials(today=datetime.date.min)


def dump(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="write " + OUT.as_posix())
    ap.add_argument("--manuals", default=str(MANUALS), help="the folder of the Manuals' text (data/manuals)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    doc = build(*load_inputs(Path(a.manuals)))
    c = doc["counts"]
    print(f"{c['rows']} rows ({c['named']} named, {c['pending']} pending), {c['gap_terms']} seat-terms with no row")
    print("by office: " + ", ".join(f"{k} {v}" for k, v in c["by_office"].items()))
    print("by source: " + ", ".join(f"{k} {v}" for k, v in c["by_source"].items()))
    print(f"{'seat':<22}" + "".join(f"{TM.key(y)[2:4]:>3}" for y in range(FIRST, LAST + 2, 2)))
    for seat in SEATS:
        cells = ""
        for y in range(FIRST, LAST + 2, 2):
            rs = [r for r in doc["tenures"] if r["seat"] == seat and r["term"] == TM.key(y)]
            cells += f"{('?' if any(not r.get('name') for r in rs) else str(len(rs))) if rs else '.':>3}"
        print(f"{seat:<22}{cells}")
    for d in doc["disagreements"]:
        print("DISAGREES: " + json.dumps(d, ensure_ascii=False))
    bad = overlaps(doc["tenures"]) + unsourced(doc["tenures"])
    for b in bad:
        print("REFUSED: " + " ".join(map(str, b)))
    if bad:
        sys.exit("the table breaks its own rules; nothing is written")
    new = dump(doc)
    old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), OUT.as_posix() + " (on disk)",
                                     OUT.as_posix() + " (this run)", lineterm="", n=1))
    print(f"\n{len(diff)} lines of diff against {OUT.as_posix()}" if diff else f"\nno change to {OUT.as_posix()}")
    if not a.apply:
        for ln in diff[:200]:
            print(ln)
        if len(diff) > 200:
            print(f"... and {len(diff) - 200} more lines")
    if a.apply:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(new, encoding="utf-8")
        print(f"written {OUT.as_posix()}")


if __name__ == "__main__":
    main()
