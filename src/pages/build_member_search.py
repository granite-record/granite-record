#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-26.1
"""
All Members: everyone with a member's page, searched by name, term, chamber, party, county or
seat, on /directory/members.

    site/directory/members.html    the page (card_search.py's search)
    site/directory/members.json    its cards: each member's terms, with the seat held in each

Called by build_indexes.main, beside the plain list of former members it does not replace, and
run by nothing else.

THE OWNER'S WORDS (25 December 2026): "improving the way that former members are listed like
allowing people to filter by term, year, or a specific seat to see who had held it historically.
Alphabetically or by most recent term served, labeling whether members are former or still
standing members"; the drawing of that day, approved 26 December.

A SEAT IS SAID WHERE A SOURCE ON HAND SAYS IT FOR THAT TERM, AND NOWHERE ELSE. A former member's
page carries one seat, their last, and a district's number is another place after a redrawing, so
the last seat is never printed beside an earlier term. In order:
  - the term in session, of a member serving now: the roster's own (legislators.json);
  - 1999 on: the seat the General Court's documents print for that member that term, which the
    votes are labelled with (data/floor_record.json, `seats`);
  - 1989-1998: the Manual for the General Court's (data/member_seats.json, sponsors.manual_seats'
    certain matches, written by build_site_v2);
  - 2017 on, where those are silent: the seat they won in the general election before that term,
    from the Secretary of State's results (build_member_elections' rows).
A term with none of these reads "Not on record". Where two sources name two seats for one term
the first in this order stands and the step says so.

THE YEARS ARE THE PAGE'S. A member's terms are those of the years their own page's "On Record"
line gives (build_legislator_pages.record_years), and the term in session for a member serving now.

WHO IS NOT HERE IS SAID. A member's page exists for everyone with a recorded vote since 1999 and
for those serving now, so a term before 1999 lists only the members who also served later. The
page says so while such a term, or a seat, is what is asked for.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import json
import re
from collections import Counter

import build_legislator_pages as BLP
import card_search as CS
import members as MEM
import state_settings as ST
import terms as TM
import who_sat as WS

ADDRESS = "/directory/members"
DATA = "directory/members.json"
FLOOR = Path("data/floor_record.json")
MANUAL = Path("data/member_seats.json")
# The first term a member's page is made from the roll calls of: earlier terms are only of
# members who also served later.
WHOLE_FROM = "1999-2000"
LABEL = re.compile(r"\((?:[^()]*?) - ([^()]*)\)\s*$")


def load(p, empty):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else empty


def seat_of_label(label):
    """("S", "SD10") or ("H", "Merr 12") of the seat a full label ends with, or None."""
    m = LABEL.search(str(label or ""))
    seat = (m.group(1) if m else "").strip()
    return (("S" if re.match(r"SD ?\d", seat) else "H"), seat) if re.search(r"\d", seat) else None


def seat_words(chamber, county, number):
    """A seat as every label here prints it: "SD10", "Merr 12"."""
    return f"SD{number}" if chamber == "S" else f"{ST.COUNTY_ABBR.get(county, county)} {number}"


def won_seats(rec):
    """{term: (chamber, seat)} of the general elections the member's own file says they won."""
    out = {}
    for r in rec.get("elections") or []:
        if r.get("r") != "won" or r.get("st"):
            continue
        ch, *rest = str(r.get("k") or "").split("|")
        y = int(str(r["d"])[:4]) + 1
        if ch in ("H", "S") and rest:
            out[f"{y}-{y + 1}"] = (ch, seat_words(ch, rest[0] if ch == "H" else "", rest[-1]))
    return out


def terms_of(spans, every):
    """The terms, newest first, that a chamber's years on record fall in."""
    return [t for t in every if any(a <= int(t[5:]) and int(t[:4]) <= b for a, b in spans)]


def member_row(m, rec, years, now, every, floor, manual, said):
    """One member's card. `now` is the term in session for a member serving now, else ""."""
    ids = [str(x) for x in dict.fromkeys([m["id"], *(m.get("member_ids") or [])]) if x]
    held = {}                                            # (term, chamber) -> [(source, seat)]
    for t in every:
        for i in ids:
            got = seat_of_label((floor.get(t) or {}).get(i))
            if got:
                held.setdefault((t, got[0]), []).append(("record", got[1]))
            if i in manual and t in manual[i]:
                ch, label = manual[i][t]
                held.setdefault((t, ch), []).append(("manual", label))
    for t, (ch, label) in won_seats(rec).items():
        held.setdefault((t, ch), []).append(("won", label))
    if now:
        held.setdefault((now, m["chamber"]), []).insert(0, ("roster", m.get("district_label") or ""))
    at = {(t, c["chamber"]) for c in years for t in terms_of(c["spans"], every)}
    if now:
        at.add((now, m["chamber"]))
    terms = []
    for t, ch in sorted(at, key=lambda k: (k[0], k[1] == m["chamber"]), reverse=True):
        seats = [s for _w, s in held.get((t, ch)) or [] if s]
        if len(set(seats)) > 1:
            said.append(f"{m.get('display_plain')}, {t}: {', '.join(f'{s} ({w})' for w, s in held[(t, ch)])}")
        terms.append([every.index(t), ch, seats[0] if seats else ""])
    return {"u": m["slug"], "n": m.get("display_plain") or m.get("name") or "", "s": m.get("sort") or "",
            "p": str(m.get("party") or "")[:1].upper() or "X", "t": terms,
            "y": [[c["chamber"], c["spans"]] for c in years],
            "v": m.get("n_votes") or 0, "b": m.get("n_sponsored") or 0, **({} if now else {"f": 1})}


def in_session(site):
    """The term the members serving now sit in: the switch's while the site switches by date
    (members.read_switch), else the build's one term (terms.sitting), else the newest term the
    site's own list of them names."""
    got = MEM.read_switch(site).get("term") or TM.sitting() or max(
        load(Path(site) / "meta.json", {}).get("terms") or [""])
    assert TM.is_key(got), f"no term in session for {site}"
    return got


def people(site):
    """(the members serving now, the former): build_indexes.former_page's two lists."""
    switch = MEM.read_switch(site)
    has = lambda m: m.get("slug") and (site / "legislator" / f"{m['slug']}.html").is_file()  # noqa: E731
    now = [m for m in WS.sitting_now(site) if has(m)]
    former = [m for m in [*load(site / "former.json", []), *switch["leaving"].values()]
              if has(m) and str(m.get("id") or "") not in switch["returning"]]
    return now, former


def rows(site, floor_file=FLOOR, manual_file=MANUAL):
    """(the terms newest first, the members' cards by surname, [what two sources differ on])."""
    site = Path(site)
    now, former = people(site)
    floor = (load(floor_file, {}).get("seats") or {})
    manual = (load(manual_file, {}).get("seats") or {})
    session = in_session(site)
    years = {id(m): BLP.record_years(site, m) for m in now + former}
    first = TM.term_of_year(min((a for ys in years.values() for c in ys for a, _b in c["spans"]),
                                default=session[:4]))
    every = [session]
    while every[-1] > first:
        every.append(TM.previous_key(every[-1]))
    said, out = [], []
    for who, term in ((now, session), (former, "")):
        for m in who:
            out.append(member_row(m, BLP.member_record(site, m), years[id(m)], term, every, floor, manual, said))
    out.sort(key=lambda r: (r["s"], r["u"]))
    assert all(r["t"] for r in out), [r["n"] for r in out if not r["t"]][:5]
    return every, out, said


def write(site, base, urls, page):
    """The page and its data. `page` is build_indexes.write, which draws every page of the
    directory and calls this. Returns the number of members listed."""
    site = Path(site)
    every, got, said = rows(site)
    if not got:
        return 0
    (site / DATA).parent.mkdir(parents=True, exist_ok=True)
    (site / DATA).write_text(json.dumps(
        {"terms": every, "whole": WHOLE_FROM, "abbr": ST.COUNTY_ABBR, "lines": lines(), "members": got},
        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    first = every[-1][:4]
    left = (', and <a href="directory/former-legislators">former legislators</a>'
            if (site / "directory" / "former-legislators.html").is_file() else "")
    page(site, base, ADDRESS + ".html", "All members | Granite Record",
             f"Search {len(got):,} current and former members of the New Hampshire House and Senate by name, "
             "term, party, county or seat.", "All Members",
             "Everyone with a recorded vote in the House or Senate since 1999, and everyone serving now, "
             f"with their terms back to {first}. Pick a seat to see who has held it.",
             CS.controls("members", action=ADDRESS, hint="Name, or a seat such as Merr 12",
                         toggle="Filter by chamber, party or seat", data=DATA,
                         label="Search the members by name or seat", picker="Term",
                         noscript='This search needs JavaScript. Without it, see <a href="directory/legislators">every '
                                  f"sitting legislator</a>{left}, by surname."),
             urls, nav="officials.html", dress=CS.styled)
    blank = Counter(every[t] for r in got for t, _c, s in r["t"] if not s)
    n = sum(len(r["t"]) for r in got)
    print(f"  directory/members.json: {len(got):,} members, {n:,} terms, {n - sum(blank.values()):,} with the seat; "
          f"{sum(blank.values())} not on record")
    for s in said:
        print(f"  directory/members.json: WARNING two seats on record for {s}")
    return len(got)


def lines():
    """[[the first term's year, the words]], newest first: which district lines a term's seats
    are on. The eras on file are entities.eras' (the lines of 2022 and of 2012); a term before
    them is on lines this record does not hold, and no year is given them."""
    import entities as EN
    eras = sorted(((int(first[:4]), str(e)) for e, first in EN.eras().items()), reverse=True)
    return [[y, e] for y, e in eras] + [[0, ""]]
