#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-08.16
"""
A provisional page for each new member-elect: who they are until the General
Court numbers them.

    python3 src/pages/build_elect_pages.py --site site --collected collected

Alice, 7 November 2026: "create their pages with just their name and
district and fill in information as it comes in". The design is
docs/design/requests-members/DESIGN.md, 3 (on design/api), and her answers
to it: the pages are noindex until the person is numbered (B2), and they
stay past Organization Day until then (B3). And the owner, 16 November 2026:
"members elect should have pages that are labeled as such with whatever
information that is possible to fill out like district and whether they have
filed any LSRs yet" -- so each entry carries the result of the race that
elected them as well, and the source it was read from.

WHAT THIS WRITES

  site/elect_pages.json   {"election", "takes_office", "until", "sources",
                          "pages": [...], "numbered", "moved"} -- takes_office
                          Organization Day, the day the pages print, and
                          until the day after, when the "-elect" goes
                          (proceedings.switch_day) -- one entry in "pages" for each new
                          member-elect with a page: slug, name as the results
                          print it, party, chamber, county, district, race and
                          towns; "result", their race's row as a member's
                          Elections tab has it (build_member_elections.
                          race_row: the election, the race, "won", the votes,
                          the seats, the place and, for one seat, the share,
                          "rc" where the count is a recount's and "rq" where a
                          recount was asked for), with "nf", the seats of the
                          race not final, where there are any; "source", the
                          address of the Secretary of State's results and the
                          day the file the race was read from was saved
                          (race_source); "prior" ({"terms", "seat"}) where
                          the person confirmed their earlier service in the
                          hand file (build_members_elect.apply_prior); and
                          "up", the upcoming elections of the race they filed
                          for, as a member's Elections tab has them
                          (build_member_elections.upcoming), only where a
                          filing is on record for their page
                          (build_member_elections.filings_on_file; none is
                          on disk yet). Nothing
                          else, and no id: a member-elect has none until the
                          General Court assigns one (the owner's rule of 30
                          October 2026, commit 776cbe70).

build_legislator_pages.py draws each page from this; build_members_elect.py
links a new person's chip to it; build_lsrs.py matches their requests by
name; build_request_pages.py takes the chip of a request's sponsor from it
(the slug, the party and the name, where no sitting member has the address);
and build_pages.moved_elect writes the 301s from "moved" into _redirects.
None of them reads the roster to find these pages.

KEPT APART FROM THE ROSTER. The rules of 16 October hold as they are: a
member-elect is never in legislators.json, former.json, places.json or the
census, and this writes none of them. It reads the roster only to keep an
address from being a member's, and to see whether the person has been
numbered. From the day after Organization Day, when they are members, every
list of who holds a seat but the committee pages and the House seat chart
names them from this file, until the General Court numbers them
(who_sat.sitting_now; the owner, 5 December 2026: "Switch them now"): each
town's page and places.json, the map, the directory, the Officials page's
Legislators tab and its counts, and site/sitting.json.

WHO GETS ONE. The winners build_members_elect.members_elect() calls new
("k": "new") in the newest general election's results, by its rules --
final races only, the owner's "matches" and "held" applied -- and nobody
else. It is called here outside the members-elect window on purpose: the
members-elect file and its blocks retire the day after Organization Day, and
these pages do not (B3).

THE ADDRESS is build_site_v2.member_slug of the printed name and the race,
the roster's own function, so most pages keep their address when the person
is numbered. One that is already a sitting or former member's page, or that
two new people share, is not written: the person stays unlinked and this
says so. No suffix is invented.

NUMBERED. From Organization Day, and once the site's newest term is theirs
(site/meta.json, the members-elect step's own sign that the roster is the new
term's), the night the roster carries the person -- exactly one sitting
member of their seat whom the members-elect step's rule for a seat's sitting
member takes their name for (numbered_as) -- no provisional page is written
for them: their regular page is. Where its address is the provisional one,
it simply replaces it. Where it is another -- the General Court's "Roy,
Carryl" for the ballot's "Carryl L. Roy" -- the provisional address goes in
"moved", and build_pages writes a 301 from it to the regular page for as long
as these results are the newest. Before then nobody is numbered: the roster
is still the old term's, and a sitting member of the seat is somebody else.
Who is new is the step's word or the owner's (a null match), so a person the
step comes to call sitting once the roster has them is still followed; and
one the owner matches to their new number by hand is followed too, from the
address their page had to the page of that number.

THE DAY AFTER ORGANIZATION DAY, 3 December 2026 (proceedings.switch_day;
the owner, 25 November 2026: "wait until December 3rd to switch to the new
titles since the swearing in ceremony happens on the morning of December
2nd"), the members-elect file and every block drawn from it retire, as the
owner decided on 16 October for Organization Day itself; these pages do not
(B3). From that day a page says the person is a member, who took office on
Organization Day, rather than a member-elect, and is otherwise as it was --
their race, their requests (build_lsrs still matches them here), the
elections page's link to it -- until the General Court numbers them, when it
gives way as NUMBERED says. NUMBERED keeps Organization Day: it is the day
the roster may first be the new term's, a fact of the roster and no title.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import datetime
import json
import re

import build_date
import build_elections as BE
import build_member_elections as BMEL
import build_members_elect as BME
import proceedings

OUT_NAME = "elect_pages.json"
MOVED = Path("generated/moved_addresses.json")
# A Senate results file names the districts it holds: 2026-ge-state-senate-14-16.xlsx.
SENATE_FILE = re.compile(r"-senate-(\d+)(?:-(\d+))?\.[A-Za-z0-9]+$")


def race_source(key, results):
    """{"url", "saved"}: the address of the Secretary of State's results and
    the day the file race `key` was read from was saved -- the county's House
    file (build_elections.file_of), or the Senate file whose name holds the
    district. Where the files cannot say which is the race's, the newest day
    of those they might be, which is the elections page's own day for its
    sources; {} where the results name no file at all."""
    srcs = [s for s in results.get("_source") or [] if s.get("saved") or s.get("url")]
    names = set(BE.file_of(key, results))
    mine = [s for s in srcs if Path(s.get("file") or "").name in names]
    m = BME.KEY_RE.match(key)
    if m and m.group(3):
        d = int(m.group(3))

        def holds(s):
            g = SENATE_FILE.search(Path(s.get("file") or "").name)
            return bool(g) and int(g.group(1)) <= d <= int(g.group(2) or g.group(1))
        mine = [s for s in mine if holds(s)] or mine
    pick = sorted(mine or srcs, key=lambda s: str(s.get("saved") or ""))
    if not pick:
        return {}
    last = pick[-1]
    return {k: last[k] for k in ("url", "saved") if last.get(k)}


def race_result(results, key, me, name, hand):
    """The row a member's Elections tab would have for winner `name` of race
    `key` (build_member_elections.race_row, drawn as elected), and "nf", the
    race's seats not final, where there are any; None where the results do not
    hold the name."""
    race = (results.get("races") or {}).get(key)
    cand = next((c for c in (race or {}).get("candidates") or []
                 if BE.same_name(c.get("name")) == name), None)
    if cand is None:
        return None
    row = BMEL.race_row(results["election"], key, race, me, cand, True, BE.held_names(hand, key))
    if me.get("not_final"):
        row["nf"] = me["not_final"]
    return row


def suffix_last(name):
    """'William Lawrence, Jr.' -> 'William Lawrence Jr.': a Jr., Sr. or numeral set
    off by a comma belongs at the end of a first-last name. member_slug reads a comma as
    'Last, First', and made 'Jr. William Lawrence' of it (jr-william-lawrence-belk-3,
    7 November 2026). A name that is not first-last with a trailing suffix is left as it is,
    'Lawrence, William' and 'Smith, Jr., John' included."""
    s = " ".join(str(name or "").split())
    m = re.fullmatch(r"([^,]+?)\s*,\s*((?:jr|sr|ii|iii|iv)\b\.?)", s, re.I)
    return f"{m.group(1)} {m.group(2)}" if m else s


def slug_of(name, chamber, county, district, legacy=False):
    """The address the roster would give this person: build_site_v2's own
    member_slug, so the two agree without either guessing. A suffix comes last, as the
    roster's own slugs have it (andrew-christie-jr-rock-22); `legacy` is the address
    before that, which the pages answer with a 301."""
    import build_site_v2 as BS
    abbr = BS.COUNTY_ABBR.get(str(county or "").lower(), county or "")
    return BS.member_slug({"name": name if legacy else suffix_last(name), "chamber": chamber,
                           "county_abbr": abbr, "district": district}, {})


def race_parts(key):
    """("H", "Rockingham", "13") or ("S", "", "24") from a race key."""
    p = key.split("|")
    return (p[0], p[1], p[2]) if p[0] == "H" else (p[0], "", p[1])


def numbered_as(e_name, chamber, county, district, sitting, people=None):
    """The one sitting member this person now is, or None: a member of their
    seat whom the members-elect step's own rule for a seat's sitting member
    takes their name for (build_members_elect.auto_link, its first rule) --
    the same surname, and the same first name, a short form member_links.SHORT
    lists or a first name of four letters or more the other begins with
    (seat_first); the same first name where two members of the seat share the
    surname; a Jr., Sr. or numeral on one side only passed over, two that
    differ no match. So the General Court's "Roy, Carryl" is the ballot's
    "Carryl L. Roy", and "Coker, Matthew" the ballot's "Matt Coker", as the step
    links a re-elected member printed so; "Pete" is not "Peter" (one letter
    more), as it is not there. `people` is BME.People over `sitting`, made
    here where it is not given."""
    d = str(district or "").strip()
    if not d.isdigit():
        return None
    key = f"S|{int(d)}" if chamber == "S" else f"H|{BME.full_county(county)}|{int(d)}"
    people = people or BME.People(sitting, [])
    rd, sfx = BME.readings(e_name)
    surs = {s for s, _f in rd}
    seat = [p for p in people.by_seat.get(key, []) if surs & {s for s, _f in p["readings"]}]
    fits = [p for p in seat if BME.answers(p, rd, BME.first_equal if len(seat) > 1 else BME.seat_first)]
    if len(fits) != 1 or not BME.suffixes_agree(fits[0]["sfx"], sfx):
        return None
    return next((m for m in sitting if str(m.get("id")) == fits[0]["id"]), None)


def initial_spelled(a, b):
    """Whether two given names are one, an initial in the first and spelled out in the other:
    the same middle name of three letters or more after them, and the initial its first letter.

    29 December 2026: the General Court's roster turned "Allen, W. Gordon" into William, with
    Gordon in its middle column, under the same number (build_data.given_name keeps it), and the
    ballot's W. Gordon Allen was given a second page beside the member's own. "J. Alan" is John Alan, and
    never Robert Alan, John A. or John."""
    a, b = (re.findall(r"[a-z']+", BME.fold(x).lower()) for x in (a, b))
    if len(a) < 2 or len(b) < 2 or a[1] != b[1] or len(a[1]) < 3:
        return False
    short, full = sorted((a[0], b[0]), key=len)
    return len(short) == 1 < len(full) and full.startswith(short)


def last_of_the_seat(e_name, key, elected, sitting, numbers, people=None):
    """The one sitting member this winner is by being the only one left, or None.

    THE GENERAL COURT WRITES A NAME NO RULE OF NAMES WOULD TAKE (23 December
    2026, the night its roster held all 424): the ballot's Steve Russell is its
    "Russell, Steven" (one letter more, which numbered_as leaves as Pete and
    Peter are), Sam Hoehn its Samuel, Rory Lovett Sherman its "Lovett, Rory";
    each would have kept a second page, as a member-elect, beside their own. So
    where the roster has exactly as many members for the seat as the race
    elected, and every other winner is one of them by their number or by
    numbered_as, the member left is the winner left. The names must still agree
    in part -- one surname inside the other, and the first three letters of a
    first name, or an initial and the same middle name (initial_spelled) --
    because a winner who never sat is replaced by somebody else."""
    chamber, county, district = race_parts(key)
    d = str(district or "").strip()
    if not d.isdigit():
        return None
    people = people or BME.People(sitting, [])
    at = f"S|{int(d)}" if chamber == "S" else f"H|{BME.full_county(county)}|{int(d)}"
    left = {p["id"]: p for p in people.by_seat.get(at, [])}
    if len(left) != len(elected):
        return None
    for w in elected:
        if w.get("n") == e_name:
            continue
        mid = numbers.get((key, w.get("n"))) or str(w.get("id") or "")
        if mid not in left:
            mid = str((numbered_as(w.get("n"), chamber, county, district, sitting, people)
                       or {}).get("id") or "")
        if left.pop(mid, None) is None:
            return None
    if len(left) != 1:
        return None
    (mid, p), = left.items()
    alike = any(min(len(s), len(ps)) >= 4 and (s in ps or ps in s)
                and ({x[:3] for x in BME.first_names(f)} & {x[:3] for x in BME.first_names(pf)}
                     or initial_spelled(f, pf))
                for s, f in BME.readings(e_name)[0] for ps, pf in p["readings"])
    return next((m for m in sitting if str(m.get("id")) == mid), None) if alike else None


def hand_ids(hand):
    """{(race, name): id} the owner's hand file matches to a member's number."""
    return {(race, name): str(v) for race, names in ((hand or {}).get("matches") or {}).items()
            for name, v in (names or {}).items() if v is not None}


def confirmed_new(hand):
    """{(race, name)} the owner's hand file confirms new (a match of null):
    new by the owner's word whatever the roster comes to say."""
    return {(race, name) for race, names in ((hand or {}).get("matches") or {}).items()
            for name, v in (names or {}).items() if v is None}


def pages(results, sitting, former, districts, hand, today, takes_office, moved=None,
          roster_term=None, filed=None, numbered=None):
    """(the pages, what to say, {old address: new address} for a person the
    roster has numbered at another address). `roster_term` is the site's
    newest term (site/meta.json): nobody is numbered until it is the
    results' own; None leaves it to the day alone. A dict `numbered` is given
    {(race key, name): the member} for each new winner the roster now numbers:
    the pages that draw this election link them by it (build_elections.
    provisional), the owner's null match saying only who they are not.

    NEW is the step's own word ("k": "new") or the owner's (a null match):
    once the roster carries a person, the step's rule may call them sitting,
    and their provisional address must still go somewhere. NUMBERED only from
    Organization Day: before it the roster is the old term's, and a sitting
    member of the same name and district is somebody else (a parent, say),
    whom the owner has already told apart."""
    races, _report = BME.members_elect(results, sitting, former, districts, hand, today)
    # Earlier service the person confirmed (hand "prior"): the page says what
    # it was. The doubt itself is the members-elect step's, not read here.
    BME.apply_prior(races, (hand or {}).get("prior"))
    on_file, _ = BME.races_on_file(districts)
    sure = confirmed_new(hand)
    # The next elections of the race they have filed for, and only then (the owner, 19
    # November 2026): `filed` is {page slug: race key}, build_member_elections.filings_on_file's.
    filed = filed or {}
    # Numbered only once the roster is the new term's (the members-elect step's
    # own sign, site/meta.json's newest term), and from Organization Day.
    turned = roster_term is None or roster_term == results.get("term")
    people = BME.People(sitting, [])
    by_id = {str(m.get("id")): m for m in [*sitting, *former] if m.get("id")}
    numbers = hand_ids(hand)
    # A member's page, and an old address that already answers with a 301
    # (generated/moved_addresses.json), are both taken.
    taken = {m.get("slug") for m in [*sitting, *former] if m.get("slug")}
    taken |= {a.rsplit("/", 1)[-1] for a in (moved or {})}
    out, said, moves, seen, legacy = [], [], {}, {}, {}
    for key in sorted(races, key=BME.race_order):
        for e in races[key].get("elected") or []:
            if e.get("k") != "new" and (key, e.get("n")) not in sure:
                # NUMBERED BY THE OWNER'S HAND (a match to a number, once the
                # General Court has given one): the address their provisional
                # page had answers with a 301 to the page of that number, once
                # they are numbered (as below), where the two differ and the
                # address is nobody else's.
                mid = numbers.get((key, e.get("n")))
                if mid and today >= takes_office and turned and by_id.get(mid, {}).get("slug"):
                    chamber, county, district = race_parts(key)
                    old = slug_of(e.get("n"), chamber, county, district)
                    to = by_id[mid]["slug"]
                    if old != to and old not in taken:
                        moves[f"/legislator/{old}"] = f"/legislator/{to}"
                continue
            chamber, county, district = race_parts(key)
            slug = slug_of(e.get("n"), chamber, county, district)
            # The address this page was first published at, with a suffix set first
            # (jr-william-lawrence-belk-3): it answers with a 301 to wherever the person is.
            old = slug_of(e.get("n"), chamber, county, district, legacy=True)
            now = ((numbered_as(e.get("n"), chamber, county, district, sitting, people)
                    or last_of_the_seat(e.get("n"), key, races[key].get("elected") or [], sitting,
                                        numbers, people))
                   if today >= takes_office and turned else None)
            if old != slug:
                legacy[f"/legislator/{old}"] = (f"/legislator/{now['slug']}"
                                                if now and now.get("slug") else
                                                f"/legislator/{slug}")
            if now:
                if numbered is not None:
                    numbered[(key, e.get("n"))] = now
                # Their regular page now. At the same address it simply
                # replaces this one; at another, this address answers with a
                # 301 to it (build_pages writes them from "moved").
                if now.get("slug") and now.get("slug") != slug:
                    moves[f"/legislator/{slug}"] = f"/legislator/{now['slug']}"
                continue
            if slug in taken:
                said.append(f"{e.get('n')} ({key}): /legislator/{slug} is a member's page; "
                            "left unlinked for a person to settle")
                continue
            seen.setdefault(slug, []).append(e.get("n"))
            # THE RACE THAT ELECTED THEM, AND WHERE IT WAS READ (the owner, 16
            # November 2026: the page says whatever the record can fill in).
            result = race_result(results, key, races[key], e.get("n"), hand or {})
            source = race_source(key, results)
            up = BMEL.upcoming(filed[slug], on_file, today) if slug in filed else None
            out.append({"slug": slug, "name": e.get("n"), "party": e.get("p") or "",
                        "chamber": chamber, "county": county, "district": district, "race": key,
                        "towns": sorted((on_file.get(key) or {}).get("towns") or []),
                        **({"result": result} if result else {}),
                        **({"source": source} if source else {}),
                        **({"prior": e["prior"]} if e.get("prior") else {}),
                        **({"up": up} if up else {})})
    twice = {s for s, who in seen.items() if len(who) > 1}
    if twice:
        said += [f"{', '.join(seen[s])}: two new members-elect would share /legislator/{s}; "
                 "neither is given a page" for s in sorted(twice)]
        out = [p for p in out if p["slug"] not in twice]
    # The old suffix-first addresses, for the people who have a page now or a regular one.
    here = {f"/legislator/{p['slug']}" for p in out} | set(moves.values())
    moves.update({old: new for old, new in legacy.items()
                  if old not in moves and (new in here or new.rsplit("/", 1)[-1] in taken)})
    return out, said, moves


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--site", default="site")
    ap.add_argument("--collected", default="collected")
    ap.add_argument("--hand", default=str(BME.HAND_DEFAULT))
    a = ap.parse_args()
    site = Path(a.site)
    dest = site / OUT_NAME
    path = BME.newest_results(a.collected)
    today = build_date.today()
    if path is None:
        dest.unlink(missing_ok=True)
        print(f"  elect pages: none -- no election results in {a.collected}/")
        return 0
    results = BME.read_results(path)
    election = datetime.date.fromisoformat(results["election"])
    if today <= election:
        dest.unlink(missing_ok=True)
        print(f"  elect pages: none -- {path.as_posix()} is of an election not yet held")
        return 0
    hand, _note = BME.read_hand(Path(a.hand), results["election"])
    sitting = BME.load_json(site / "legislators.json", "the sitting roster")
    former = BME.load_json(site / "former.json", "the former members") \
        if (site / "former.json").exists() else []
    districts = BME.load_json(site / "districts.json", "the district table")
    moved = json.loads(MOVED.read_text(encoding="utf-8")) if MOVED.is_file() else {}
    takes_office = proceedings.organization_day(election.year)
    # The site's newest term: nobody is numbered until it is the results' own.
    meta = BME.load_json(site / "meta.json", "the site's meta.json, which names its terms") \
        if (site / "meta.json").exists() else {}
    terms = meta.get("terms") if isinstance(meta, dict) else None
    # Who has filed for the next general's primary: none on disk yet (filings_on_file).
    nxt = BMEL.next_general(today.isoformat())
    try:
        filed = BMEL.filings_on_file(a.collected, nxt.year)["slug"] if nxt else {}
    except BME.Refused as e:
        print(f"  elect pages: REFUSED: {e}", file=sys.stderr)
        return 1
    numbered = {}
    got, said, moves = pages(results, sitting, former, districts, hand,
                             today.isoformat(), takes_office.isoformat(), moved,
                             roster_term=(terms or [None])[0] if isinstance(terms, list) else None,
                             filed=filed, numbered=numbered)
    doc = {"election": results["election"], "takes_office": takes_office.isoformat(),
           # The day the "-elect" goes from their pages, chips and rows: the day
           # after Organization Day (proceedings.switch_day).
           "until": proceedings.switch_day(election.year).isoformat(),
           "sources": [s.get("url") for s in results.get("_source") or [] if s.get("url")],
           "pages": got,
           # The new winners the General Court has numbered, and whom each is: their
           # provisional page is gone, and the election's own pages and their Elections
           # tab find them here (build_elections.provisional).
           "numbered": [{"race": k, "name": n, "id": str(m["id"]), "slug": m["slug"]}
                        for (k, n), m in sorted(numbered.items()) if m.get("slug")],
           # A provisional address the roster numbered its person at another:
           # build_pages writes a 301 for each, as long as these results are
           # the newest. For good, a person can record it in
           # generated/moved_addresses.json.
           "moved": dict(sorted(moves.items()))}
    tmp = dest.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(dest)
    print(f"  elect pages: {len(got)} new members-elect given a provisional page, "
          f"{len(doc['numbered'])} numbered by the General Court -> {dest.as_posix()}")
    for s in said:
        print(f"    {s}")
    for old, new in doc["moved"].items():
        print(f"    numbered at another address: {old} answers with a 301 to {new}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
