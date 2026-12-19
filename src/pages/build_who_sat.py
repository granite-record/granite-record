#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-30.2
"""
Whom the record has in each chamber in each term, for the bills' histories.

    python3 src/pages/build_who_sat.py      # data/who_sat/<term>.json, a file a term

A motion's mover is spelled out in a bill's history only to the one member of
the name the record has in that chamber in the bill's term
(narrative.expand_mover, who_sat.Members). Who that is, is read off the
members' rows and the ballots the site data step writes
(site/legislators.json, site/former.json, data/floor_record.json) -- and the
histories are told before that step, which reads them.

SO THE SAME ROWS ARE WORKED OUT HERE FIRST (30 November 2026), by the site
data step's own functions over the same inputs: the sitting members joined to
the numbers they also voted under, the former members with the terms they
served, the labels their pages carry, and who voted in each term as their
ballots label them. Read instead as the last build left them, they would be
missing from every machine that starts empty, the nightly's among them, and a
build would hang on the one before it.

A FILE A TERM: the members who sat in either chamber in the term -- who_sat's
own rule, asked of every page -- and the term's ballots, and nothing of any
other term. So a finished term's file is the same from one night to the next,
and the archived histories of a finished term are told from the same record
until something about that term changes.

BEFORE 1999 a sitting member's terms are the Manual for the General Court's
seats alone (sponsors.manual_seats). Their page counts a term their bills show
as well, which only the site data step knows; a member who sat in those years
by their bills alone is spelled out in no history of them, and the docket's
words stand.

What the functions say as they work is the site data step's to say, a little
later in the same build, and is not said twice.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import collections
import contextlib
import io
import json
import os

import build_date
import build_site_v2 as B
import members as M
import parse_districts as PDIST
import sponsors as SP
import state_settings as ST
import terms as TM
import who_sat as WS

OUT = "data/who_sat"
# What who_sat.Members reads of a member's row.
FIELDS = ("id", "slug", "name", "chamber", "display_full", "member_ids")


def kept(row, **more):
    """One member's row as far as who_sat.Members reads it."""
    return {**{k: row[k] for k in FIELDS if row.get(k)}, **more}


def record(data, districts):
    """{"sitting": [row], "former": [row], "ballots": {term: {number: label}}, "switch": the
    seats as the election left them, or {}}: what site/legislators.json, site/former.json,
    data/floor_record.json and site/seat_switch.json say of who sat, worked out by the
    functions the site data step writes them with, from `data`'s files and the districts."""
    D = Path(data)
    a = argparse.Namespace(districts=districts)
    with contextlib.redirect_stdout(io.StringIO()):
        bills = B.load(D / "bills.json", {})
        legs, _sort, _name = B.sitting_roster(D)
        votes = collections.defaultdict(list)
        for v in B.load(D / "member_votes.json", []):
            votes[v["member_id"]].append(v)
        links = B.sitting_members_joined(a, legs, votes)
        former, _register = B.former_members(legs, votes, links, bills)
        lines = PDIST.table(".", ST.SETTINGS)
        former = B.former_labels(former, votes, lines)
        ballots = {}
        M.term_seats(votes, ballots=ballots, lines=lines)
        early, _left = SP.manual_seats({**legs, **former}, links, {}, votes)
        switched = B.seats_as_elected(a, legs, former, links, bills, B.frozen_term_rosters(D),
                                      votes, lines)
        sitting, gone = M.site_rows(legs, former, links)
        moved = M.site_rows(switched.get("members") or {}, None, links)[0]
    leaving = {str(i) for i in switched.get("leaving") or ()}
    back = {str(i) for i in switched.get("returning") or ()}
    switch = {"day": switched["day"], "term": switched["term"],
              "turned": bool(switched.get("turned")),
              "leaving": [kept(r) for r in moved if r["id"] in leaving],
              "moved": [kept(r) for r in moved if r["id"] not in leaving | back],
              "returning": [kept(r) for r in moved if r["id"] in back]} if moved else {}
    return {
        "sitting": [kept(r, **({"past_terms": early[r["id"]]} if early.get(r["id"]) else {}))
                    for r in sitting],
        "former": [kept(r, served={"terms": (r.get("served") or {}).get("terms") or []})
                   for r in gone],
        "ballots": ballots, "switch": switch}


def by_term(rec, today):
    """{term: its record}, for every term the record has anyone in: the rows of the members who
    sat in either chamber in the term, by who_sat's own rule, and of everyone whose ballots the
    term holds, and the term's ballots; with the switch, in the term the election elected and in
    the one it ended."""
    m = WS.Members(record=rec)
    m.on_record(rec, today)
    switch = rec.get("switch") or {}
    # the terms the switch bears on: in no other does the roster or the election seat anybody
    swung = {m.switch_term, m.roster_term} if m.switch_term else set()
    on_file = {t for pages in m.by_last.values() for _slug, terms in pages for t in terms}
    out = {}
    for term in sorted(t for t in {*on_file, *rec["ballots"], m.roster_term, m.switch_term}
                       if TM.is_key(t)):
        m.term = term
        here = {slug for (body, _last), pages in m.by_last.items() for slug, terms in pages
                if m.sat(slug, body, terms)}
        here |= {m.by_number[i]["slug"] for i in rec["ballots"].get(term) or () if i in m.by_number}
        out[term] = {
            "term": term,
            **{k: sorted((r for r in rec[k] if r.get("slug") in here), key=lambda r: r["slug"])
               for k in ("sitting", "former")},
            "ballots": {term: rec["ballots"].get(term) or {}},
            **({"switch": switch} if switch and term in swung else {})}
    return out


def write(terms, folder):
    """`terms` (by_term's) as <folder>/<term>.json, each put in place whole, and no other
    term's file left there by an earlier build."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for term, doc in terms.items():
        part = folder / f"{term}.json.part"
        part.write_text(json.dumps(doc, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        os.replace(part, folder / f"{term}.json")
    for p in folder.glob("*.json"):
        if p.stem not in terms:
            p.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--districts", default="site/districts.json")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    rec = record(a.data, a.districts)
    terms = by_term(rec, build_date.today().isoformat())
    write(terms, a.out)
    print(f"who sat in each chamber: {len(rec['sitting']):,} sitting and {len(rec['former']):,} former "
          f"members, {len(terms)} terms, {min(terms, default='')} to {max(terms, default='')}"
          + (f"; the seats as elected for {rec['switch']['term']}" if rec["switch"] else "")
          + f" -> {a.out}/")
    # SILENCE IS NOT SUCCESS: with no ballot, or no member, every history would keep the docket's
    # words for every mover, and that looks like a docket of surnames.
    if not rec["ballots"] or not rec["sitting"]:
        print(f"  WARNING: {len(rec['ballots'])} terms' ballots and {len(rec['sitting'])} sitting members: "
              "no mover is spelled out in a history of a term nobody is on record in")


if __name__ == "__main__":
    main()
