#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-22.1
"""
The House's seats as the General Court's own members page lists them, for the weeks its bulk
roster does not.

    python3 src/parse/build_house_seats.py PAGE.html --taken 2026-12-22 --term 2027-2028
    python3 src/parse/build_house_seats.py PAGE.html ... --check     # read and compare, write nothing

PAGE.html is the House members page as served, saved whole by fetch_members.py --house-page (one
request). This asks nobody anything. Writes records/house_seats.json, which
src/lib/house_seats.py reads and lets go of once the roster has the seats.

WHAT THE PAGE HOLDS (22 December 2026). Two lists: "Select a Member", each option a name under the
member's number, and "Select a Seat", each option a seat under the number of who holds it. On that
day the first named 401 and the second gave 405 rows for 400 seats: five seats were listed twice,
once under a number the member list does not hold. Only a number the member list holds is read. One
name of the 401 had no seat, and is not among the winners of 2026: left out.

WHO EACH ONE IS, ON THIS SITE. By number where the site has the number; else by name, against the
members of the House sitting now (site/sitting.json, or legislators.json), each to one and only
one: the same words, or the page's words all among the site's ("Lovett, Rory" is Rory Lovett
Sherman), or the same surname with one first name the start of the other (Steve and Steven). A
seated member of the page's whom that does not settle stops it, and so does a sitting member with
no seat: a name is never put on a seat by a guess.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import html
import json
import re
import unicodedata

import house_seats as HS
import names as NM
import seating

SELECT = r'<select\b[^>]*\bid="[^"]*{name}"[^>]*>(.*?)</select>'
OPTION = re.compile(r'<option\b[^>]*?\bvalue="(\d+)"[^>]*>(.*?)</option>', re.S | re.I)


def options(page, name):
    """[(number, words)] of the list whose id ends in `name`; the prompt, whose value is empty,
    is not one."""
    m = re.search(SELECT.format(name=name), page, re.S | re.I)
    if not m:
        raise SystemExit(f"the page has no list {name}: its markup has changed; nothing written")
    return [(v, " ".join(html.unescape(x).split())) for v, x in OPTION.findall(m.group(1))]


def read_page(page):
    """{number: (name, seat)}: every member the page's member list names, with the seat the seat
    list gives them, "" where it gives none. A seat two of them hold, or one the chamber does not
    have, stops it."""
    people = dict(options(page, "ddlReps"))
    held, floor = {}, set(seating.all_seats()) | {seating.SPEAKER_SEAT}
    for num, seat in options(page, "ddlSeats"):
        if num not in people:
            continue
        if not seat.isdigit() or int(seat) not in floor:
            raise SystemExit(f"the page seats {people[num]} at {seat!r}, no seat of the House's; "
                             "nothing written")
        if seat in held or num in held.values():
            raise SystemExit(f"the page gives seat {seat} or member {num} twice; nothing written")
        held[seat] = num
    at = {num: seat for seat, num in held.items()}
    return {num: (name, at.get(num, "")) for num, name in people.items()}


def words(name):
    """(surname, first name, every word) of "Last, First M., Jr.", folded: no accents, marks,
    initials or suffix."""
    def fold(s):
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
        return [w for w in re.sub(r"[^a-z ]", "", s.replace("-", " ")).split()
                if len(w) > 1 and w not in NM.SUFFIXES]
    last, _, rest = str(name or "").partition(",")
    last, rest = fold(last), fold(rest)
    return " ".join(last), (rest or [""])[0], frozenset(last + rest)


# How a name on the page and one on the site may be the same person's, surest first (`words`).
SAME = (lambda a, b: a[2] == b[2],
        lambda a, b: a[2] < b[2] and len(a[2]) > 1,
        lambda a, b: a[0] == b[0] and a[1] and b[1] and (a[1].startswith(b[1]) or b[1].startswith(a[1])))


def match(page, members):
    """({number: the site's row}, [what is not settled]): the module's docstring says how."""
    by_id = {str(m.get("id") or ""): m for m in members if m.get("id")}
    got = {num: by_id[num] for num in page if num in by_id}
    taken = {id(m) for m in got.values()}
    for same in SAME:
        left = [(num, words(name)) for num, (name, seat) in page.items() if num not in got and seat]
        free = [(m, words(m.get("name"))) for m in members if id(m) not in taken]
        pairs = [(num, m) for num, a in left for m, b in free if same(a, b)]
        for num, m in pairs:
            if sum(n == num for n, _ in pairs) == 1 and sum(x is m for _, x in pairs) == 1:
                got[num] = m
                taken.add(id(m))
    seated = {id(m) for num, m in got.items() if page[num][1]}
    said = [f"{name} ({num}), seat {seat}: no one sitting member of this site"
            for num, (name, seat) in page.items() if seat and num not in got]
    said += [f"{m.get('name')} ({m.get('slug')}): no seat on the page" for m in members
             if id(m) not in seated]
    return got, said


def main():
    ap = argparse.ArgumentParser(description="The House's seats, off its members page.")
    ap.add_argument("page")
    ap.add_argument("--taken", required=True, help="the day the page was taken, YYYY-MM-DD")
    ap.add_argument("--term", required=True, help="the term it seats, as 2027-2028")
    ap.add_argument("--sitting", help="the site's members sitting now (default site/sitting.json)")
    ap.add_argument("--check", action="store_true", help="say what would be written; write nothing")
    a = ap.parse_args()
    page = read_page(Path(a.page).read_text(encoding="utf-8"))
    src = Path(a.sitting or ("site/sitting.json" if Path("site/sitting.json").is_file()
                             else "site/legislators.json"))
    doc = json.loads(src.read_text(encoding="utf-8"))
    members = [m for m in (doc["members"] if isinstance(doc, dict) else doc)
               if m.get("chamber") == "H"]
    got, said = match(page, members)
    print(f"{len(page)} members on the page, {sum(bool(s) for _, s in page.values())} with a seat; "
          f"{len(members)} of the House sitting now in {src.as_posix()}; {len(got)} joined, "
          f"{sum(str(m.get('id') or '') == n for n, m in got.items())} by number")
    unseated = [f"{name} ({num})" for num, (name, seat) in page.items() if not seat]
    if unseated:
        print("  named by the page with no seat, left out: " + ", ".join(unseated))
    if said:
        print("NOT WRITTEN: " + "\n  ".join([f"{len(said)} not settled", *said[:20]]))
        return 1
    rows = [{"id": num, "name": page[num][0], "seat": page[num][1], "slug": m.get("slug") or "",
             "party": str(m.get("party_code") or m.get("party") or "")[:1], "county": m.get("county") or "",
             "district": str(m.get("district") or "")}
            for num, m in got.items() if page[num][1]]
    if a.check:
        return 0
    out = Path(HS.FILE)
    head = {"about": "The House's seats as the General Court's House members page lists them: each "
                     "member's number there, the name it prints, the seat, and this site's page for "
                     "them. Read until the bulk roster has the seats (src/lib/house_seats.py). "
                     "Written by src/parse/build_house_seats.py.",
            "term": a.term, "taken": a.taken}
    body = ",\n".join("  " + json.dumps(r, ensure_ascii=False)
                      for r in sorted(rows, key=lambda r: int(r["seat"])))
    out.write_text(json.dumps(head, ensure_ascii=False, indent=1)[:-2]
                   + ',\n "members": [\n' + body + "\n ]\n}\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} seats -> {out.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
