#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-22.1
"""
Which seat each representative holds on the House floor, while the General Court's bulk roster
does not say yet.

    import house_seats as HS
    page = HS.in_force()                  # None on any ordinary day
    seat = HS.seat_of(member, page)

THE ROSTER COMES FIRST (22 December 2026). The new House's seats were on the General Court's member
pages while legislators.txt, the file the night takes, still gave 196 of 197 representatives elected
again the seat they had last term, and left 187 of the 400 out. The owner: "Is there any way to
update it temporarily through that and then once the calendar is released it could update like
normal?" So the seats its House members page lists are kept in records/house_seats.json (FILE,
build_house_seats.py), and are read:

  while the roster's seats are last term's    for everyone, and nobody has a seat it does not give;
  once they are the new term's                only for a member the roster gives no seat, and only
                                              a seat the roster gives nobody;
  in another term, or before the day the      never.
  seats are announced (proceedings.ANNOUNCED)

So it gives way by itself, a member at a time, and nobody has to take it out.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import json

import proceedings as P

FILE = "records/house_seats.json"

# How much of the House must have moved for a roster's seats to be the new term's: one in ten of
# the representatives on both rosters. The General Court's file of 16 December 2026, the new
# House's but with the old seats, had moved 1 of its 197; a House seated afresh moves most.
MOVED = 0.1


def floor_seats(folder):
    """{member id: seat} of the representatives legislators.txt in `folder` seats; a seat of "0"
    is none."""
    p, out = Path(folder) / "legislators.txt", {}
    if p.is_file():
        for line in p.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            r = [x.strip() for x in line.split("|")]
            if len(r) > 5 and r[4] == "H" and r[5].strip("0"):
                out[r[0]] = r[5]
    return out


def _day(today):
    if today is None:
        import build_date
        today = build_date.today()
    return str(today)[:10]


def old_seats(today=None, root=Path(".")):
    """The term before, where the roster installed in `root` still gives its seats past the day the
    new term's are announced; "" otherwise. It does while the installed files are that term's, or
    while fewer than MOVED of the representatives on both rosters have moved. With no freeze of the
    term before on disk there is nothing to compare, and the roster stands."""
    day = _day(today)
    term = P.term_on(day)
    if not term or term < min(P.ANNOUNCED) or not P.assignments_begun(day):
        return ""
    before, root = P.term_of_year(int(term[:4]) - 2), Path(root)
    if P.session_term(root) == before:
        return before
    was, now = floor_seats(root / "frozen" / before / "day"), floor_seats(root)
    both = [mid for mid in now if mid in was]
    return before if both and sum(now[m] != was[m] for m in both) < MOVED * len(both) else ""


def in_force(today=None, root=Path("."), file=None):
    """{"all": whether the roster's own seats are to be passed over, "by": {number or page address:
    the page's row}} while the page's list is read, or None."""
    day = _day(today)
    p = Path(file) if file else Path(root) / FILE
    if not p.is_file() or P.assignments_pending("seats", day):
        return None
    doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("term") != P.term_on(day) or not P.assignments_begun(day):
        return None
    rows, everyone = doc.get("members") or [], bool(old_seats(day, root))
    if not everyone:
        now = floor_seats(root)
        rows = [r for r in rows if r["id"] not in now and r["seat"] not in set(now.values())]
    by = {k: r for r in rows for k in (r["id"], r["slug"]) if k}
    return {"all": everyone, "by": by} if by else None


def row_of(m, page):
    """The page's row for a member, by the General Court's number and else by their page here."""
    by = (page or {}).get("by") or {}
    return by.get(str(m.get("id") or "")) or by.get(str(m.get("slug") or "")) or {}


def seat_of(m, page):
    """The floor seat of a member's row `m`: the roster's, unless `page` (in_force's answer) stands
    in for it. "" for a senator."""
    own = str(m.get("seat") or "")
    if not page or str(m.get("chamber") or "")[:1].upper() != "H":
        return own
    given = str(row_of(m, page).get("seat") or "")
    return given if page["all"] else own or given
