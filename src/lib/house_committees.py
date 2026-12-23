#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-23.1
"""
Who sits on each House committee, while the General Court's bulk files do not say yet.

    import house_committees as HC
    cal = HC.in_force(root)               # None on any ordinary day
    names = HC.committees_of("11286", cal)

A NEW HOUSE'S ASSIGNMENTS ARE PRINTED FIRST IN A HOUSE CALENDAR (House Calendar 5 of 24 December
2026, which the owner sent on the 23rd). Members.txt, the file the night takes, gave a committee to
53 of the 402 representatives that day: the officers, and the members of Rules. So the calendar's
lists are kept in records/house_committees.json (FILE, build_house_committees.py), and are read:

  from the day the committees are announced   in their own term and no other;
  (proceedings.ANNOUNCED)
  once the roster holds the new House         HELD of the members they name: on last term's roster
                                              half of each committee would be missing, unsaid;
  until Members.txt has the assignments       HELD of the members they name given a committee
                                              there. From then on it is the word, a day at a time.

THE CHAIRS TOO, AND FOR LONGER. committees.json, the General Court's web list, is taken weekly and
named the chairs of 2025-2026 all through December. So `officers` gives the calendar's until that
list names, for most of these committees, the chair the calendar does (web_turned): a chair changed
later in the term is then the web list's to say.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import json

import proceedings as P

FILE = "records/house_committees.json"
HELD = 0.9


def of_term(today=None, file=FILE):
    """The file's document where it is of the day's term and its day has come, or None."""
    if today is None:
        import build_date
        today = build_date.today()
    day, p = str(today)[:10], Path(file)
    if not p.is_file() or P.assignments_pending("committees", day) or not P.assignments_begun(day):
        return None
    doc = json.loads(p.read_text(encoding="utf-8"))
    return doc if doc.get("term") == P.term_on(day) else None


def places(doc):
    """{member id: [committee name, ...]}, in the calendar's order."""
    out = {}
    for c in (doc or {}).get("committees") or []:
        for m in c["members"]:
            out.setdefault(str(m["id"]), []).append(c["name"])
    return out


def short_roster(ids, doc):
    """Whether a roster of the numbers `ids` is short of the House the calendar assigns."""
    on = places(doc)
    return bool(on) and sum(i in ids for i in on) < HELD * len(on)


def in_force(legs, today=None, file=FILE):
    """{member id: [committee, ...]} while the calendar is read for `legs` ({id: row}, the roster
    with Members.txt's committees), or None."""
    doc = of_term(today, file)
    if not doc or short_roster({str(i) for i in legs}, doc):
        return None
    on = places(doc)
    given = sum(bool((legs.get(i) or {}).get("committees")) for i in on)
    return None if given >= HELD * len(on) else on


def web_turned(doc, chairs):
    """Whether the web list's `chairs` ({committee name: chair}) are the new term's: the calendar's
    surname for more than half the committees both name."""
    both = [(m["name"], chairs[c["name"]]) for c in doc["committees"] for m in c["members"]
            if m.get("role") == "Chair" and chairs.get(c["name"])]
    return bool(both) and sum(a.split()[-1] == b.split()[-1] for a, b in both) * 2 > len(both)
