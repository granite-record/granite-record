#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-23.1
"""
The House's committees as a House Calendar prints them, for the days its bulk files do not.

    python3 src/parse/build_house_committees.py CALENDAR.pdf --taken 2026-12-23 --term 2027-2028 \
        --title "House Calendar No. 5, December 24, 2026" --calendar-key "HC 5 2027"
    python3 src/parse/build_house_committees.py CALENDAR.pdf ... --check   # read and compare, write nothing

CALENDAR.pdf is the calendar whose HOUSE STANDING COMMITTEES section lists every committee, its
chair, its vice chair and its members by party. This asks nobody anything. Writes
records/house_committees.json, which src/lib/house_committees.py reads and lets go of once
Members.txt, the file the night takes, has the assignments.

READ BY WHERE THE WORDS STAND (House Calendar 5 of 24 December 2026). The page is two columns under
a heading in the middle, and its text taken plain runs a committee's heading into the list of the
committee before. So a line is a committee's name where it is bold and centred, and a name belongs
to the column it stands in, under the party that column is headed with.

WHO EACH ONE IS. The calendar's own SEATING ASSIGNMENTS come first: "Umiker, Rick 2-025" is whoever
the roster has in seat 2025, so "Rick Umiker" on a committee is that member. A name the seating
list writes otherwise ("Michael Fitzell", there "Fitzell, Mike") is the one representative of that
surname whose first name has the same first letter or is its long form (Bob and Robert). MISPRINTS
holds what is neither, each with why. A name that is nobody, or could be two, stops it: nobody is
put on a committee by a guess.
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

import house_committees as HC
from member_links import SHORT

# A name the calendar prints that no member has: what it is, and how that is known.
MISPRINTS = {
    "Christine Parhsall": ("Christine Parshall", "two letters turned: its own seating list has Parshall, Christine"),
    "Rory Sherman": ("Rory Lovett", "elected as Rory Lovett Sherman (Cheshire 18), on the roster as Lovett, Rory"),
    "Lawrence Brown": ("Larry Brown", "its own seating list has one Brown of that first letter who is not Lisa: "
                                      "Brown, Larry"),
    "James Coriaty": ("Lucas Coriaty", "Lucas J. Coriaty, the one Coriaty in the House"),
}
OFFICE = re.compile(r",\s*(Vice Chair|Chair)\b")
SEAT = re.compile(r"([^\W\d][^\d]*?,\s[^\d]*?)\s+(\d)-(\d{3})(?!\d)")


def words(s):
    s = unicodedata.normalize("NFKD", s.replace("\u2019", "'").replace("-", " ")).encode("ascii", "ignore")
    return re.sub(r"[^a-z ]", "", s.decode().lower()).split()


def lines(page):
    """[(top, [word, ...])] of a page, the words of one line left to right."""
    out = []
    for w in sorted(page.extract_words(extra_attrs=["fontname"], x_tolerance=1.5),
                    key=lambda w: (round(w["top"]), w["x0"])):
        if out and w["top"] - out[-1][0] <= 2:
            out[-1][1].append(w)
        else:
            out.append((w["top"], [w]))
    return [(t, sorted(ws, key=lambda w: w["x0"])) for t, ws in out]


def read_pdf(path):
    """({name: seat}, [{"name", "D": [...], "R": [...], "I": [...]}, ...], the footnote's words)."""
    import pdfplumber
    seats, coms, on, foot, col = {}, [], False, "", {}
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            mid = page.width / 2
            for _t, ws in lines(page):
                full = " ".join(w["text"] for w in ws)
                if not on:
                    seats.update({m.group(1).strip(): m.group(2) + m.group(3) for m in SEAT.finditer(full)})
                    on = "HOUSE STANDING COMMITTEES" in full
                    continue
                if "HOUSE RECORD" in full:
                    continue
                if full.startswith("* -"):
                    return seats, coms, full[3:].strip(" -")
                bold = all("Bold" in w["fontname"] for w in ws)
                if bold and abs((ws[0]["x0"] + ws[-1]["x1"]) / 2 - mid) < 8 and ws[0]["x0"] > 100:
                    coms.append({"name": full, "D": [], "R": [], "I": []})
                    col = {}
                    continue
                for side in (0, 1):
                    s = " ".join(w["text"] for w in ws if (w["x0"] >= mid * 0.9) == bool(side))
                    if s in ("Democrats", "Republicans", "Independent", "Independents"):
                        col[side] = s[0]
                    elif s:
                        coms[-1][col[side]].append(s)
    raise SystemExit("the calendar's committees do not end in the note they end in: read it by eye")


def roster(folder):
    """{id: row} of the representatives legislators.txt in `folder` holds."""
    out = {}
    for line in (Path(folder) / "legislators.txt").read_text(encoding="utf-8-sig", errors="replace").splitlines():
        r = [x.strip() for x in line.split("|")]
        if len(r) > 8 and r[4] == "H":
            out[r[0]] = {"id": r[0], "last": r[1], "first": r[2], "seat": r[5], "party": r[8][:1].upper()}
    return out


def who(name, party, members, seated):
    """The one member a printed name is, or None (the module's WHO EACH ONE IS)."""
    name = MISPRINTS.get(name, (name,))[0]
    got = seated.get(" ".join(sorted(words(name))))
    if got:
        return members[got]
    w = words(name)
    fits = [m for m in members.values() if set(words(m["last"])) <= set(w)
            and (w[0][:1] in {x[:1] for x in words(m["first"])}
                 or {SHORT.get(w[0]), w[0]} & {y for x in words(m["first"]) for y in (x, SHORT.get(x))} - {None})]
    if len(fits) > 1:
        fits = [m for m in fits if m["party"] == party and w[0][:3] == (words(m["first"]) or [""])[0][:3]]
    return fits[0] if len(fits) == 1 else None


def read(path, folder):
    """([committee, ...], [what does not read], {name: seat})."""
    seats, coms, foot = read_pdf(path)
    members = roster(folder)
    at = {m["seat"]: i for i, m in members.items() if m["seat"].strip("0")}
    seated, wrong = {}, []
    for n, s in seats.items():
        m = members.get(at.get(s, ""))
        if not m:
            wrong.append(f"seat {s}, {n}: nobody on the roster has it")
        else:
            seated[" ".join(sorted(words(n)))] = m["id"]
    out = []
    for c in coms:
        name = c["name"].title() if c["name"].isupper() else c["name"]
        rows = []
        for party in "DRI":
            for s in c[party]:
                office = OFFICE.search(s)
                printed = OFFICE.sub("", s).replace("*", "").strip()
                m = who(printed, party, members, seated)
                if not m:
                    wrong.append(f"{name}: {s!r} is nobody, or more than one")
                    continue
                rows.append({"id": m["id"], "name": printed, **({"role": office.group(1)} if office else {}),
                             **({"note": foot} if "*" in s else {}),
                             **({"listed": party} if party != m["party"] else {})})
        ids = [r["id"] for r in rows]
        if len(set(ids)) != len(ids):
            wrong.append(f"{name}: one member twice")
        if [r.get("role") for r in rows].count("Chair") != 1:
            wrong.append(f"{name}: not one chair")
        out.append({"name": name, "members": rows})
    return out, wrong, seats


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("calendar")
    ap.add_argument("--taken", required=True, help="the day it was published, YYYY-MM-DD")
    ap.add_argument("--term", required=True)
    ap.add_argument("--title", required=True, help="how a page cites it: House Calendar No. 5, 24 December 2026")
    ap.add_argument("--calendar-key", required=True, help="its key in calendars.json: \"HC 5 2027\"")
    ap.add_argument("--roster", default=".", help="the folder of legislators.txt")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    got, wrong, seats = read(a.calendar, a.roster)
    n = len({m["id"] for c in got for m in c["members"]})
    print(f"{len(got)} committees, {sum(len(c['members']) for c in got)} places, {n} members; "
          f"{len(seats)} seats in its seating list")
    for c in got:
        print(f"  {c['name']}: {len(c['members'])}, " + ", ".join(
            f"{m['role']} {m['name']}" for m in c["members"] if m.get("role")))
    for w in wrong:
        print(f"  NOT READ: {w}")
    if wrong or not got:
        raise SystemExit("nothing written")
    if a.check:
        return 0
    doc = {"about": "The House's standing committees as a House Calendar prints them: each member's General "
                    "Court number and the name it prints. Read until Members.txt has the assignments "
                    "(src/lib/house_committees.py). Written by src/parse/build_house_committees.py.",
           "term": a.term, "taken": a.taken, "source": {"title": a.title, "calendar": a.calendar_key}, "committees": got}
    out = Path(HC.FILE)
    tmp = out.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(out)
    print(f"-> {out.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
