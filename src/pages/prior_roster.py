#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-02.2
"""
The term before's members, as the site draws them, while the new term's committee
assignments and House seats are not yet announced (proceedings.assignments_pending).

    import prior_roster as PR; rows = PR.rows("2025-2026", site=Path("site"))

Until the General Court turns its roster, the files installed ARE the term before's, and the
pages read them as always: rows() answers None. Once they hold the new House, the term before's
roster is its freeze (frozen/<term>/day/, freeze_term.py): its legislators.txt for each member's
seat, and its Members.txt for their committees, read by build_data.read_roster as the installed
ones are. Each member is joined to their row on the site -- site/legislators.json, or
site/former.json for one who has left -- for the names and the page the site gives them.
"""

import json
from pathlib import Path

import build_data as BD
import house_seats as HS
import proceedings as P

FIELDS = ("slug", "display_full", "display_plain", "county", "email")


def _site_rows(site):
    out = {}
    for name in ("former.json", "legislators.json"):
        p = Path(site) / name
        try:
            rows = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else []
        except ValueError:
            rows = []
        for r in rows if isinstance(rows, list) else []:
            if isinstance(r, dict) and r.get("id") is not None:
                out[str(r["id"])] = r
    return out


def seats_pending(today=None, root=Path(".")):
    """The term whose House seats the site still shows, or "": proceedings.assignments_pending's
    answer by the day; and past the day it gives, the term before still, while the roster
    installed in `root` gives last term's seats and the General Court's members page is not read
    in its place (house_seats.old_seats, in_force).

    THE DAY SAYS THEY ARE ASSIGNED, NOT THAT THE FILE HAS THEM (22 December 2026): drawn on the
    day alone, 196 of the 197 representatives elected again would each have been given last
    term's seat under the new term's name."""
    return (P.assignments_pending("seats", today)
            or ("" if HS.in_force(today, root) else HS.old_seats(today, root)))


def rows(term, site=Path("site"), root=Path(".")):
    """{member id: row} of `term`'s members from its frozen roster, each with its own id, name,
    chamber, party, party_code, district, seat and committees, and the site's own fields
    (FIELDS); None where the installed files in `root` are still `term`'s, or no freeze of it is
    on disk."""
    root = Path(root)
    if not term or P.session_term(root) == term:
        return None
    day = root / "frozen" / term / "day"
    if not (day / "legislators.txt").is_file():
        return None
    counties = {r[0]: {"name": r[1], "abbr": r[2].rstrip(".")} for r in BD.rows(day / "Counties.txt", 3)}
    roster = BD.read_roster(day, counties)
    on_site = _site_rows(site)
    out = {}
    for mid, m in roster.items():
        mine = on_site.get(str(mid)) or {}
        out[str(mid)] = {"id": str(mid), "name": m.get("name") or "", "chamber": m.get("chamber") or "",
                         "party": m.get("party") or "", "party_code": m.get("party_code") or "",
                         "district": m.get("district") or "", "county_code": m.get("county_code") or "",
                         "seat": m.get("seat") or "", "committees": list(m.get("committees") or []),
                         **{k: mine.get(k) or ("" if k != "county" else m.get("county") or "")
                            for k in FIELDS}}
    return out
