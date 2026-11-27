#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-09.7
"""
One record per person, across every term they served.

    python3 src/parse/build_careers.py            # writes generated/careers.json
    python3 src/parse/build_careers.py --check    # report only, writes nothing
    python3 src/parse/build_careers.py --db DIR   # the database dump, where it is not ./db

No network. Reads db/Legislators.psv, db/RollCallHistory.psv and
db/RollCallSummary.psv (the day each roll call was taken), all on this disk,
and generated/person_numbers.json, the register of person numbers, which git
keeps.

WHY A PERSON IS NOT AN EMPLOYEE NUMBER

The roll call record keys every ballot to an EmployeeNumber, and it is stable
-- no number in the roster carries two names. But a PERSON can carry two
numbers: 54 of the people with a recorded vote do. Reading the pairs shows
why, and it is not what you would guess:

    Cindy Rosenwald    376622  2005-2018 (House)   209106  2019-2026 (Senate)
    Daryl Abbas        408908  2019-2022 (House)   218760  2023-2026 (Senate)

Every one is a member moving between the House and the Senate. The General
Court issues a new number and the old one stops. Treated as two people, a
member's record breaks in half at the moment they were promoted, which is
exactly the point somebody looking them up cares about.

WHICH NUMBERS ARE ONE PERSON: THE REGISTER SAYS, AND A NAME NEVER DOES

Two numbers are one person here only where the register of person numbers
(generated/person_numbers.json; src/lib/people.py says how it is kept) gives
both to one person. It is the join the member pages take for a member who has
left (members.former_movers) and the one the data API publishes
(/data/people.json), so this file cannot say something else about who is one
person. A person's run issued every pair in it, and each came one of three
ways: src/parse/member_links.py's six rules joined a sitting member's earlier
number in the other chamber (20 pairs); the owner confirmed the pair (30:
corrections/member_corrections.json, same_person; preflight holds that every
confirmed pair is one person in the register); or, for four members who had
left both chambers before the register was first issued on 30 October 2026
(Shannon Chandley, Harold French, Erin Hennessey and Martha Hennessey), this
file's own rule of that day had joined them on the name, and the register
took the pair under people.py's rule that two numbers of one chamber are two
people. Those four are the register's now, and are read from it like the
rest; they are the only joins here that began as a name.

UNTIL 27 NOVEMBER 2026 THIS FILE JOINED ON A NAME, and was wrong both ways.
Its rule was the same first and last name in the roster and no year in which
both numbers voted. Set beside the register on that day:

  two people joined    376696 and 409256, both "Patrick Long", both in the
                       House. The first is Sen. Pat Long's own House service,
                       Hillsborough 23, 2007-2024 (the owner, 17 September
                       2026; member_links.py tells it); the second is a
                       first-term representative of Hillsborough 26. The
                       record took the later number's PersonID, so the
                       senator's eighteen House years stood under the
                       freshman's and the senator's own page had no House
                       term here: a House session day of those years that
                       printed a bare "Long" linked the freshman (30 days on
                       the site of that day). And 376746 and 408749, both
                       "Mark Pearson": Rockingham 4, a Democrat, in 2007-2008,
                       and Rockingham 34, a Republican, from 2017 -- two
                       numbers in one chamber, where a member who comes back
                       is given their old number back (member_links.py,
                       rule 1), and which no record makes one person.
  one person split     37 the member pages join and the name could not: 35
                       with a number the roster does not name at all (the
                       owner's thirty, and the House years of Sens. Avard,
                       Birdsell, Carson, Reardon and Watters), and two whose
                       first name the roster writes two ways (Pat and Patrick
                       Long, Bill and William Gannon).

WHAT IT DOES WHERE THE RECORD CANNOT SAY WHO A NUMBER IS

A number the register does not hold -- a member's new number after a chamber
change, until `python3 src/ops/person_numbers.py --issue` adds it -- stands
alone: one record, joined to no one. It is never joined to a number of the
same name, across a gap or across the chambers; the run says how many such
numbers there are and names every one that shares a name with another, for a
person to settle in the register. It also lists each name the roster gives to
numbers of more than one person, so that what a name would have joined is on
the page.

ONE THING THE REGISTER JOINS AND THIS FILE DOES NOT: two numbers of one person
that voted in the same term stay two records, and the run names them. A
term's entry here is one list of chambers and one of numbers, so it could not
say which number sat in which chamber, and the readers that ask a number its
chamber (src/lib/people.py, src/parse/build_entities.py) would give each
number both. One person on 27 November 2026: David Boutin, 375968 in the
House until February 2010 and 209079 in the Senate from March.

WHAT THIS CANNOT DO, AND SAYS SO

The database's Legislators view names nobody whose service ended before 2015.
Of the 2,211 numbers that have cast a recorded vote since 1999, 1,075 are
named there and 1,136 are not. A record takes its name, party, chamber and
PersonID from the roster's row for the number that voted last, and has none
where the roster does not name that number: it is marked unnamed rather than
named on a guess, though the register may still join it to another.

AND NO DISTRICT IS CARRIED BACKWARDS. The roster holds one district per
number: the last one. New Hampshire redistricts every ten years, so a member's
2005 district is very often not their 2015 one, and printing today's beside an
old vote states something the record does not. A term gets a district here
only where the source gives one FOR THAT TERM, which today means none of them.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

from terms import term_of_year as term_of  # noqa: E402,F401

import argparse
import collections
import json

import member_links as ML
import people as PE
import proceedings as P

DB = Path("db")
OUT = Path("generated/careers.json")
REGISTER = Path("generated/person_numbers.json")


def columns(db=None):
    return json.loads((Path(db or DB) / "_columns.json").read_text(encoding="utf-8"))


def rows(name, cols, db=None):
    n = len(cols)
    with (Path(db or DB) / f"{name}.psv").open(encoding="utf-8") as fh:
        for line in fh:
            f = line.rstrip("\n").split("|")
            if len(f) >= n:
                yield f


def register_people(path):
    """({employee number: the person the register gives it to}, how many people it holds), or
    (None, 0) where there is no register at `path`. Read through the register's own reader
    (people.load_register), which stops on one that will not read or is not well formed. An
    entry replaced by another holds no numbers and gives none."""
    reg = PE.load_register(path)
    if reg is None:
        return None, 0
    holder = {}
    for e in reg.get("people") or []:
        if e.get("replaced_by"):
            continue
        for n in e.get("numbers") or []:
            holder[str(n)] = str(e["person"])
    return holder, sum(1 for e in reg.get("people") or [] if not e.get("replaced_by"))


def join(years, holder):
    """(groups, kept_apart, unregistered): the voting numbers `years` ({number: {year}}) as
    people. A group is the numbers the register (`holder`, register_people's) gives one person;
    a number it does not hold is a group of its own, and is listed in `unregistered`. Numbers
    of one person that voted in the same term are not put in one group, since a term's entry
    could not say which sat in which chamber: `kept_apart` is [(person, [group, ...])] for
    each such person. A name is read nowhere here."""
    by_person, groups, unregistered = collections.defaultdict(list), [], []
    for emp in sorted(years):
        person = (holder or {}).get(emp)
        if person is None:
            unregistered.append(emp)
            groups.append([emp])
        else:
            by_person[person].append(emp)
    kept_apart = []
    for person in sorted(by_person, key=PE.person_key):
        emps = sorted(by_person[person], key=lambda e: (min(years[e]), e))
        terms = {e: {term_of(y) for y in years[e]} for e in emps}
        buckets = []
        for e in emps:
            for b in buckets:
                if not any(terms[e] & terms[x] for x in b):
                    b.append(e)
                    break
            else:
                buckets.append([e])
        groups.extend(buckets)
        if len(buckets) > 1:
            kept_apart.append((person, buckets))
    return groups, kept_apart, unregistered


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="report and write nothing")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--db", default=str(DB),
                    help="the folder of the database dump (default: db)")
    ap.add_argument("--register", default=REGISTER.as_posix(),
                    help="the register of person numbers (default: generated/person_numbers.json)")
    a = ap.parse_args()
    register = Path(a.register).as_posix()

    C = columns(a.db)
    lc, rc, sc = C["Legislators"], C["RollCallHistory"], C["RollCallSummary"]

    # ---- the day each roll call was taken --------------------------------
    # A BALLOT CARRIES NO DATE, AND ITS SESSION YEAR IS NOT ITS TERM (7 October
    # 2026). Organization Day -- 2 December 2026 next -- is the next General
    # Court's (proceedings.vote_term), and a roll call of that day filed under
    # 2026 would have put every member of the next House in 2025-2026. The
    # roll call's own VoteDate decides, as it does everywhere else a term is
    # asked of a vote. A ballot is that vote's by (year, chamber, number), so
    # the key must name one vote: were December's numbered from 1 again under
    # 2026, (2026, H, 1) would be January's call of the roll and December's
    # first vote at once, and its ballots could not say which. That stops the
    # build, naming the keys, rather than filing them under either.
    taken, clash = {}, {}
    iy_s, ib_s, iv_s, id_s = (sc.index("SessionYear"), sc.index("LegislativeBody"),
                              sc.index("VoteSequenceNumber"), sc.index("VoteDate"))
    for f in rows("RollCallSummary", sc, a.db):
        k = (f[iy_s].strip(), f[ib_s].strip(), f[iv_s].strip())
        d = f[id_s].strip()
        if k in taken and P.vote_term(k[0], taken[k]) != P.vote_term(k[0], d):
            clash.setdefault(k, {taken[k]}).add(d)
        taken.setdefault(k, d)
    if clash:
        raise SystemExit(
            f"{len(clash)} roll call key(s) name votes of two terms, so their ballots "
            "cannot say which they are: " + "; ".join(
                f"{y} {b} {n} ({', '.join(sorted(ds))})" for (y, b, n), ds in sorted(clash.items())[:6])
            + ". Join the ballots by something that tells them apart before building careers.json.")

    # ---- who each number is, where the roster knows ----------------------
    who = {}
    for f in rows("Legislators", lc, a.db):
        emp = f[lc.index("Employeeno")].strip()
        if not emp:
            continue
        who[emp] = {
            "first": f[lc.index("FirstName")].strip(),
            "last": f[lc.index("LastName")].strip(),
            "party": f[lc.index("party")].strip(),
            "chamber": f[lc.index("LegislativeBody")].strip(),
            "county_code": f[lc.index("countycode")].strip(),
            "person_id": f[lc.index("PersonID")].strip(),
        }

    # ---- what each number did, from the ballots --------------------------
    years = collections.defaultdict(set)
    votes = collections.Counter()
    chambers = collections.defaultdict(set)
    ie, iy, ib, iv = (rc.index("EmployeeNumber"), rc.index("SessionYear"),
                      rc.index("LegislativeBody"), rc.index("VoteSequenceNumber"))
    for f in rows("RollCallHistory", rc, a.db):
        emp = f[ie].strip()
        if not emp:
            continue
        # The year of the term the vote belongs to: its session year, or the
        # next term's first where it was taken on or after Organization Day.
        year = f[iy].strip()
        t = P.vote_term(year, taken.get((year, f[ib].strip(), f[iv].strip()), ""))
        years[emp].add(int(year) if t == term_of(year) else int(t[:4]))
        votes[emp] += 1
        b = f[ib].strip()
        if b:
            chambers[emp].add(b)

    # ---- group numbers into people ---------------------------------------
    # AS THE REGISTER SAYS, AND NEVER ON A NAME (the docstring, 27 November
    # 2026): the roster's names are read below to name a record and to list
    # what a name would have joined, and for nothing else.
    holder, registered = register_people(a.register)
    groups, kept_apart, unregistered = join(years, holder)

    # ---- one record per person -------------------------------------------
    out, record_of = {}, {}
    for emps in groups:
        # The number that voted last leads: its roster row names the record.
        emps = sorted(emps, key=lambda e: (-max(years[e]), min(years[e]), e))
        lead = who.get(emps[0]) or {}
        allyears = sorted({y for e in emps for y in years[e]})
        terms = sorted({term_of(y) for y in allyears})
        per_term = {}
        for e in emps:
            for y in sorted(years[e]):
                t = term_of(y)
                per_term.setdefault(t, {"chambers": set(), "employee_nos": set()})
                per_term[t]["chambers"] |= chambers.get(e, set())
                per_term[t]["employee_nos"].add(e)
        gaps = [terms[i] for i in range(len(terms) - 1)
                if int(terms[i + 1][:4]) - int(terms[i][:4]) > 2]
        key = emps[0]
        for e in emps:
            record_of[e] = key
        out[key] = {
            "employee_nos": sorted(emps),
            "named": bool(lead.get("last")),
            "first": lead.get("first", ""),
            "last": lead.get("last", ""),
            "party": lead.get("party", ""),
            "chamber_last": lead.get("chamber", ""),
            "person_id": lead.get("person_id", ""),
            "terms": terms,
            "first_term": terms[0] if terms else "",
            "last_term": terms[-1] if terms else "",
            "returned_after_a_gap": bool(gaps),
            "votes": sum(votes[e] for e in emps),
            "by_term": {t: {"chambers": sorted(v["chambers"]),
                            "employee_nos": sorted(v["employee_nos"])}
                        for t, v in sorted(per_term.items())},
            # No district: the roster holds only the last one, and New
            # Hampshire redistricts every ten years.
            "district_by_term": {},
        }

    def service(e):
        """A number as the run names it: "376696 (H 2007-2024)"."""
        ch = "/".join(sorted(chambers.get(e) or [])) or "no chamber"
        lo, hi = min(years[e]), max(years[e])
        return f"{e} ({ch} {lo}-{hi})" if lo != hi else f"{e} ({ch} {lo})"

    def roster_name(e):
        r = who.get(e) or {}
        return f'{r.get("first", "")} {r.get("last", "")}'.strip()

    named = sum(1 for v in out.values() if v["named"])
    multi = sum(1 for v in out.values() if len(v["employee_nos"]) > 1)
    merged = sum(len(v["employee_nos"]) - 1 for v in out.values())
    ret = sum(1 for v in out.values() if v["returned_after_a_gap"])
    both = sum(1 for v in out.values()
               if len({c for x in v["by_term"].values() for c in x["chambers"]}) > 1)
    # A person the register joins and this file keeps as two records is one person still.
    extra = sum(len(buckets) - 1 for _person, buckets in kept_apart)
    print(f"{len(years):,} employee numbers -> {len(out):,} records for {len(out) - extra:,} "
          f"people ({merged:,} numbers joined to another of the same person)")
    print(f"  {multi:,} records hold more than one number, each as the register of person "
          f"numbers joins them ({register}"
          + (f", {registered:,} people" if holder is not None else ": not here")
          + "); none is joined on a name")
    print(f"  {named:,} named by the roster, {len(out) - named:,} not "
          "(their service ended before 2015)")
    print(f"  {both:,} served in both chambers")
    print(f"  {ret:,} left and came back after a gap")

    # ---- what the record could not say, said (silence is not success) ----
    if holder is None:
        print(f"  WARNING: {register} is not here, so no number is joined to another: "
              f"every one of the {len(years):,} stands alone")
    # A number the register does not hold, and every other number of its name.
    sharing = []
    for e in unregistered if holder is not None else []:
        r = who.get(e) or {}
        if not r.get("last"):
            continue
        like = sorted(x for x, o in who.items()
                      if x != e and x in years and o.get("last")
                      and ML.surname(o["last"]) == ML.surname(r["last"])
                      and ML.same_first(o.get("first", ""), r.get("first", "")))
        if like:
            sharing.append((e, like))
    if holder is not None:
        print(f"  {len(unregistered):,} number(s) the register does not hold: each stands alone, "
              "joined to no one")
        if sharing:
            print(f"  {len(sharing):,} of those number(s) share a name with another: a name joins "
                  "nothing, so each waits for a person to settle it in the register "
                  "(src/ops/person_numbers.py):")
        for e, like in sharing:
            print(f"     {roster_name(e)}, {service(e)}: also "
                  + "; ".join(f"{roster_name(x)}, {service(x)}" for x in like))
    if kept_apart:
        print(f"  {len(kept_apart):,} person(s) the register joins left as more than one record, "
              "two of their numbers having voted in one term (a term's entry could not say "
              "which number sat in which chamber):")
        for person, buckets in kept_apart:
            flat = sorted((e for b in buckets for e in b), key=lambda e: (-max(years[e]), e))
            name = next((roster_name(e) for e in flat if roster_name(e)), "")
            seen = collections.Counter(t for e in flat for t in {term_of(y) for y in years[e]})
            print(f"     person {person}" + (f", {name}" if name else "") + ": "
                  + " | ".join(" + ".join(service(e) for e in b) for b in buckets)
                  + "; more than one in " + ", ".join(sorted(t for t, n in seen.items() if n > 1)))
    # Every name the roster gives to numbers of more than one person: by the person the
    # register gives a number to, so that one person kept as two records is not two people.
    whose = {e: (holder or {}).get(e) or f"alone {e}" for e in years}
    by_name = collections.defaultdict(list)
    for e in sorted(years):
        r = who.get(e)
        if r and r["last"]:
            by_name[(r["first"].lower(), r["last"].lower())].append(e)
    apart = sorted((nm, es) for nm, es in by_name.items() if len({whose[e] for e in es}) > 1)
    print(f"  {len(apart):,} name(s) the roster gives to numbers of more than one person, "
          "each kept apart" + (":" if apart else ""))
    for nm, es in apart:
        by_rec = collections.defaultdict(list)
        for e in es:
            by_rec[record_of[e]].append(e)
        print(f"     {roster_name(es[0])}: " + " | ".join(
            " + ".join(service(e) for e in sorted(out[k]["employee_nos"],
                                                   key=lambda e: (min(years[e]), e)))
            for k in sorted(by_rec, key=lambda k: (min(min(years[e]) for e in by_rec[k]), k))))

    # Silence is not success.
    if not out:
        raise SystemExit("No careers were built. Check db/ is populated.")
    if a.check:
        print("\n  --check: nothing written.")
        return 0
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True),
                           encoding="utf-8")
    print(f"\n-> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
