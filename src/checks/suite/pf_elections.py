#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-16.75
"""
preflight's checks of members-elect and election results.

Moved out of preflight.py as they stood, with the comments above each (the
refactor's stage 1, step 5); a run takes them by area, module by module. This module
uses pf_core, pf_fixture, pf_harness, pf_runner, pf_shared and itself, and
another area's module only for a check of it that one of these reads.
"""

import html
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import _paths

from pf_core import (RecordFinding, _in_suite, _parsed, _run, _source, _suite_files, check)
from pf_harness import (_app_js, _with_components)
from pf_runner import (REMINDERS)
from pf_shared import (_ELECT_DEADLINE, _ELECT_FORMER, _ELECT_HAND, _ELECT_IN, _ELECT_PAGES,
                       _ELECT_TAG, _elect_absent, _elect_blocks, _elect_built, _elect_fixture,
                       _elect_pages, _elect_part, _elect_run, _officials_now)


@check("build", "a new member-elect gets a provisional page, noindex and with no id, at the roster's "
                "own address, and nobody else does; their requests are theirs only where certain")
def _elect_provisional():
    """Alice, 7 November 2026: pages for new members-elect now, "with just
    their name and district", no member id until the General Court assigns
    one, noindex until then (B2), kept past Organization Day (B3). The design
    is docs/design/requests-members/DESIGN.md, 3. What build_members_elect
    decides about each winner is its own and held by its own checks, so it is
    stood in for here by races of each kind."""
    import tempfile
    import build_elect_pages as EP
    import build_members_elect as BME
    import build_legislator_pages as LP
    import build_lsrs as L
    races = {
        "H|Rockingham|13": {"seats": 2, "elected": [
            {"n": "Jane Doe", "p": "D", "k": "new"},
            {"n": "Jodi Nelson", "p": "R", "k": "sitting", "id": "377001", "s": "jodi-nelson-rock-13"}]},
        "S|24": {"seats": 1, "elected": [{"n": "Pat Moore", "p": "R", "k": "new"}]},
        "H|Belknap|2": {"seats": 1, "elected": [{"n": "Lee Park", "p": "R", "k": "new"}]},
    }
    sitting = [{"id": "377001", "name": "Nelson, Jodi", "chamber": "H", "county": "Rockingham",
                "district": "13", "slug": "jodi-nelson-rock-13"},
               # Somebody already at the address Pat Moore's page would take.
               {"id": "377009", "name": "Moore, Patricia", "chamber": "S", "district": "24",
                "slug": "pat-moore-sd-24"}]
    districts = {"Hampton": {"0": {"house": [{"county": "Rockingham", "district": 13, "seats": 2}],
                                   "senate": 24}},
                 "Gilford": {"0": {"house": [{"county": "Belknap", "district": 2, "seats": 1}],
                                   "senate": 7}}}
    real = BME.members_elect
    BME.members_elect = lambda *a, **k: (races, {})
    day = "2026-12-02"
    try:
        got, said, moves = EP.pages({}, sitting, [], districts, {}, "2026-11-08", day, {})
        slugs = [p["slug"] for p in got]
        assert slugs == ["lee-park-belk-2", "jane-doe-rock-13"] and not moves, (
            f"provisional pages for {slugs}: one for each new person, none for a sitting member, "
            "and none at a member's address")
        assert not any("id" in p for p in got), "a provisional page carries an id"
        assert any("pat-moore-sd-24" in s for s in said), f"the address clash is not said: {said}"
        assert got[1]["towns"] == ["Hampton"], f"Jane Doe's towns read {got[1]['towns']}"
        # An old address that already answers with a 301 is taken too.
        got_m, _, _ = EP.pages({}, sitting, [], districts, {}, "2026-11-08", day,
                               {"/legislator/lee-park-belk-2": "377050"})
        assert "lee-park-belk-2" not in [p["slug"] for p in got_m], (
            "a provisional page is given an address that already answers with a 301")
        jane = {"id": "377100", "name": "Doe, Jane", "chamber": "H", "county": "Rockingham",
                "district": "13", "slug": "jane-doe-rock-13"}
        # Before Organization Day nobody is numbered: a sitting member of the
        # name and district is somebody else, whom the owner told apart (at
        # another address; at the same one it is a clash, said above).
        got0, _, m0 = EP.pages({}, sitting + [dict(jane, slug="jane-q-doe-rock-13")], [],
                               districts, {}, "2026-11-20", day, {})
        assert "jane-doe-rock-13" in [p["slug"] for p in got0] and not m0, (
            "before Organization Day a new member-elect lost their page to a sitting namesake")
        # Numbered at the same address: their regular page replaces it.
        got2, _, m2 = EP.pages({}, sitting + [jane], [], districts, {}, "2026-12-10", day, {})
        assert "jane-doe-rock-13" not in [p["slug"] for p in got2] and not m2, (
            "a member-elect the roster now carries at the same address still has a provisional page")
        # Numbered at another address: the provisional one answers with a 301.
        other = dict(jane, slug="jane-q-doe-rock-13")
        _, _, m3 = EP.pages({}, sitting + [other], [], districts, {}, "2026-12-10", day, {})
        assert m3 == {"/legislator/jane-doe-rock-13": "/legislator/jane-q-doe-rock-13"}, m3
        # And when the step comes to call them sitting, the owner's null match
        # still says they were new: still followed to their new address.
        races["H|Rockingham|13"]["elected"][0] = {"n": "Jane Doe", "p": "D", "k": "sitting",
                                                  "id": "377100", "s": "jane-q-doe-rock-13"}
        hand = {"matches": {"H|Rockingham|13": {"Jane Doe": None}}}
        _, _, m4 = EP.pages({}, sitting + [other], [], districts, hand, "2026-12-10", day, {})
        assert m4 == m3, f"a new person the step now calls sitting is not followed: {m4}"
        races["H|Rockingham|13"]["elected"][0] = {"n": "Jane Doe", "p": "D", "k": "new"}
    finally:
        BME.members_elect = real
    import build_pages as BPG
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "elect_pages.json").write_text(json.dumps({"moved": m3}), encoding="utf-8")
        red = BPG.redirects_file(d)
        assert "/legislator/jane-doe-rock-13 /legislator/jane-q-doe-rock-13 301\n" in red \
            and red.index("jane-doe-rock-13") < red.index("/legislator/:who/"), (
            "_redirects has no 301, ahead of the tab rewrites, for a provisional address moved")

    with tempfile.TemporaryDirectory() as d:
        site = Path(d)
        (site / "legislator").mkdir()
        (site / "idx").mkdir()
        doc = {"election": "2026-11-03", "takes_office": "2026-12-02", "sources": [],
               "pages": got}
        (site / "elect_pages.json").write_text(json.dumps(doc), encoding="utf-8")
        (site / "legislators.json").write_text(json.dumps(sitting), encoding="utf-8")
        (site / "meta.json").write_text(json.dumps({"requests": {
            "term": "2027-requests", "label": "2027 Bill Requests"}}), encoding="utf-8")
        # Requests matched by name only where certain: Jane Doe's House bill
        # is hers, a Senate request of the same name is not; and Lee Park's
        # constitutional amendment, which either chamber may file, is his,
        # since nobody else, sitting, elected or a winner, has his name (the
        # owner, 17 November 2026; _request_sponsor_cacr_and_record).
        who = L.roster(site)
        park = next(p["slug"] for p in got if p.get("name") == "Lee Park")
        rows, _ = L.rows_from([
            {"lsr": "2027-0010", "title": "relative to tides.", "sponsor": "Jane Doe", "body": "HB"},
            {"lsr": "2027-0011", "title": "relative to dunes.", "sponsor": "Jane Doe", "body": "SB"},
            {"lsr": "2027-0012", "title": "relative to lakes.", "sponsor": "Lee Park", "body": "CACR"},
            {"lsr": "2027-0013", "title": "relative to roads.", "sponsor": "Jodi Nelson", "body": "HB",
             "cosponsors": ["Jane Doe"]}],
            who, year=2027)
        by = {r["n"]: r["sponsor_slug"] for r in rows}
        assert by == {"LSR 2027-0010": "jane-doe-rock-13", "LSR 2027-0011": "",
                      "LSR 2027-0012": park, "LSR 2027-0013": "jodi-nelson-rock-13"}, (
            f"the requests are matched {by}")
        # And Jane Doe co-sponsors Jodi Nelson's (the owner, 1 December 2026: "Yes,
        # co-sponsors too"; _elect_page_cosponsored_requests holds how it is listed).
        assert [c.get("slug") for c in rows[3].get("cosponsors") or []] == ["jane-doe-rock-13"], (
            f"Jodi Nelson's request names its co-sponsor {rows[3].get('cosponsors')}")
        (site / "idx" / "2027-requests.json").write_text(json.dumps(rows), encoding="utf-8")
        # The template every page is drawn from, as the build has it in site/.
        (site / "bills.html").write_text(_source("src/pages/bills.html"),
                                         encoding="utf-8")
        import shell
        try:
            n = LP.write_elect_pages(site, site / "legislator", shell.template(site), "https://x",
                                     {"jodi-nelson-rock-13"}, {}, "2026-12-03")
        except Exception as e:
            raise AssertionError(f"write_elect_pages: {type(e).__name__}: {e}")
        page = (site / "legislator" / "jane-doe-rock-13.html").read_text(encoding="utf-8")
        assert n == 2 and '<meta name="robots" content="noindex,follow">' in page, (
            "a provisional page is written without noindex")
        # Seen with script on: app.css hides a .static-rec under html.js
        # unless it is .shown, and the page was drawn blank so (the
        # screenshots of 8 November 2026). Since 16 November 2026 the page is
        # a member's head and tabs written into #results itself, which no
        # stylesheet rule hides (_elect_page_member_form holds what it says).
        assert '<div id="results"><header class="rhead rh-member rh-p' in page \
            and 'class="static-rec' not in page, (
            "a provisional page's record is not the head written into #results, which shows "
            "with script and without")
        assert "Took office December 2, 2026." in page and "LSR 2027-0010" in page \
            and "LSR 2027-0011" not in page and "GR_MEMBER" not in page, (
            "a provisional page after Organization Day does not say they took office, list their "
            "own request, or keeps a member id")
        assert -1 < page.find("LSR 2027-0010") < page.find("1 co-sponsored for") < page.find("LSR 2027-0013"), (
            "a provisional page does not list the request naming them a co-sponsor after their own")
        park_page = (site / "legislator" / f"{park}.html").read_text(encoding="utf-8")
        assert "LSR 2027-0012" in park_page and "LSR 2027-0013" not in park_page \
            and "co-sponsored" not in park_page, (
            "a provisional page lists a request that does not name them")
    return "ok", ("new people alone get a page, at the roster's address, never at a member's; "
                  "numbered at the same address the page gives way, at another only with a 301; "
                  "noindex, no id, their requests matched by name and chamber, and the ones naming "
                  "them a co-sponsor after their own")


@check("build", "a member-elect whose name ends Jr., Sr. or a numeral is addressed with the suffix last, "
                "as the roster addresses a sitting one, and the first address answers with a 301")
def _elect_suffix_address():
    """Found 14 November 2026: two provisional addresses, jr-william-lawrence-belk-3 and
    jr-kevin-m-nugent-belk-4, live since 7 November. build_elect_pages.slug_of passed "William
    Lawrence, Jr." to member_slug, whose comma rule reads "Last, First", so the suffix came
    first. A sitting member's is andrew-christie-jr-rock-22. The suffix is moved to the end
    before member_slug; the first address answers with a 301 to the new one (and to the regular
    page once the roster numbers them); numbered_as passes over a suffix only one side has and
    does not match two that differ, as the members-elect matching (suffixes_agree) does."""
    import tempfile
    import build_elect_pages as EP
    import build_members_elect as BME
    import build_pages as BPG
    assert EP.suffix_last("William Lawrence, Jr.") == "William Lawrence Jr." and \
        EP.suffix_last("Kevin M. Nugent, III") == "Kevin M. Nugent III" and \
        EP.suffix_last("Lawrence, William") == "Lawrence, William" and \
        EP.suffix_last("Smith, Jr., John") == "Smith, Jr., John" and \
        EP.suffix_last("Jodi Nelson") == "Jodi Nelson", "suffix_last moves more or less than a trailing suffix"
    races = {
        "H|Belknap|3": {"seats": 1, "elected": [{"n": "William Lawrence, Jr.", "p": "R", "k": "new"}]},
        "H|Belknap|4": {"seats": 1, "elected": [{"n": "Kevin M. Nugent, Jr.", "p": "R", "k": "new"}]}}
    districts = {"Gilford": {"0": {"house": [{"county": "Belknap", "district": 3, "seats": 1},
                                             {"county": "Belknap", "district": 4, "seats": 1}],
                                   "senate": 7}}}
    real = BME.members_elect
    BME.members_elect = lambda *a, **k: (races, {})
    day = "2026-12-02"
    try:
        got, _said, moves = EP.pages({}, [], [], districts, {}, "2026-11-08", day, {})
        slugs = sorted(p["slug"] for p in got)
        assert slugs == ["kevin-m-nugent-jr-belk-4", "william-lawrence-jr-belk-3"], (
            f"a member-elect's suffix is not last in their address: {slugs}")
        assert moves == {"/legislator/jr-kevin-m-nugent-belk-4": "/legislator/kevin-m-nugent-jr-belk-4",
                         "/legislator/jr-william-lawrence-belk-3":
                         "/legislator/william-lawrence-jr-belk-3"}, (
            f"the first addresses do not answer with a 301 to the new ones: {moves}")
        # Numbered after Organization Day, the roster's own spelling (suffix on one side only):
        # the first address goes to the regular page, which is where the person is.
        reg = {"id": "377500", "name": "Lawrence, William", "chamber": "H", "county": "Belknap",
               "district": "3", "slug": "william-lawrence-belk-3"}
        _g, _s, m2 = EP.pages({}, [reg], [], districts, {}, "2026-12-10", day, {})
        assert m2.get("/legislator/jr-william-lawrence-belk-3") == "/legislator/william-lawrence-belk-3" \
            and m2.get("/legislator/william-lawrence-jr-belk-3") == "/legislator/william-lawrence-belk-3", (
            f"a Jr. whom the roster numbers without the suffix is not found: {m2}")
        # Two suffixes that differ are not a match.
        sr = dict(reg, name="Lawrence, William, Sr.")
        assert EP.numbered_as("William Lawrence, Jr.", "H", "Belknap", "3", [sr]) is None
        assert EP.numbered_as("William Lawrence, Jr.", "H", "Belknap", "3",
                              [dict(reg, name="Lawrence, William, Jr.")]) is not None
        assert EP.numbered_as("William Lawrence", "H", "Belknap", "3",
                              [dict(reg, name="Lawrence, William, Jr.")]) is not None
        assert EP.numbered_as("William Lawrence, Jr.", "H", "Belknap", "3", [reg]) is not None
        assert EP.numbered_as("Jodi Nelson", "H", "Belknap", "3", [reg]) is None
    finally:
        BME.members_elect = real
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "elect_pages.json").write_text(json.dumps({"moved": moves}), encoding="utf-8")
        red = BPG.redirects_file(d)
        assert "/legislator/jr-william-lawrence-belk-3 /legislator/william-lawrence-jr-belk-3 301\n" in red \
            and red.index("jr-william-lawrence-belk-3") < red.index("/legislator/:who/"), (
            "_redirects has no 301 for a member-elect's first address")
    return "ok", ("a member-elect's Jr. goes last in their address (william-lawrence-jr-belk-3); the "
                  "first address answers with a 301 to it, or to the regular page once numbered; "
                  "a suffix only one side has is passed over, two that differ do not match")


@check("build", "a provisional page gives way when the General Court numbers its person, by the members-elect "
                "step's own rule for a seat's sitting member, only once the site's newest term is theirs; "
                "and a number the owner gives by hand keeps the 301")
def _elect_numbered_by_seat_rule():
    """The task of 16 November 2026: an address "that redirects or gives way when the General
    Court numbers them". numbered_as asked for a name that folded to the roster's letter for letter,
    and on the live roster of 16 November 2026 the ballot's name for 71 of 206 re-elected members
    did not (55 by a middle initial alone: "David H. Watters", "Watters, David"), so a third of the
    new members would have kept a second page beside their regular one. Held:

    - numbered_as is the step's rule for a seat's sitting member (build_members_elect.auto_link's
      first): "Roy, Carryl" is "Carryl L. Roy", "Coker, Matthew" is "Matt Coker"; "Pete" is not
      "Peter"; of two members of one seat sharing a surname only the same first name; another seat's
      member never;
    - nobody is numbered until the site's newest term is the results' own, the roster then being
      the new term's (on 2 December with the old roster the page stays); with no term given, the
      day alone decides, as before;
    - numbered at another address, the provisional one answers with a 301 to the regular page;
    - a winner whose name the rule leaves is the one member left of a seat whose others are known
      (last_of_the_seat), where the names agree in part;
    - a winner the owner matches by hand to their new number keeps that 301 too, once numbered,
      where the two addresses differ and the old one is nobody else's."""
    import build_elect_pages as EP
    import build_members_elect as BME
    roy = {"id": "380001", "name": "Roy, Carryl", "chamber": "S", "county": "", "district": "12",
           "slug": "carryl-roy-sd-12"}
    coker = {"id": "380002", "name": "Coker, Matthew", "chamber": "H", "county": "Hillsborough",
             "district": "5", "slug": "matthew-coker-hills-5"}
    pete = dict(coker, id="380003", name="Morency, Pete", slug="pete-morency-hills-5")
    haley = {"id": "380004", "name": "Carreau, Haley", "chamber": "H", "county": "Rockingham",
             "district": "13", "slug": "haley-carreau-rock-13"}
    jamie = dict(haley, id="380005", name="Carreau, Jamie", slug="jamie-carreau-rock-13")
    sitting = [roy, coker, pete, haley, jamie]
    for args, want in ((("Carryl L. Roy", "S", "", "12"), "380001"),
                       (("Matt Coker", "H", "Hillsborough", "5"), "380002"),
                       (("Peter Morency", "H", "Hillsborough", "5"), None),
                       (("Haley Carreau", "H", "Rockingham", "13"), "380004"),
                       (("Hal Carreau", "H", "Rockingham", "13"), None),
                       (("Carryl L. Roy", "S", "", "13"), None)):
        got = (EP.numbered_as(*args, sitting) or {}).get("id")
        assert got == want, f"numbered_as{args} is {got}, not {want}"
    # THE LAST OF THE SEAT (23 December 2026): two elected and two sitting for Cheshire 18, one
    # of them known by name, so the other is the other -- never where the seat is short or over,
    # a second winner is unknown too, or the names share nothing.
    ches = [{"id": i, "name": n, "chamber": "H", "county": "Cheshire", "district": "18", "slug": s}
            for i, n, s in (("1", "Davis, Allen", "allen-davis-ches-18"),
                            ("2", "Lovett, Rory", "rory-lovett-ches-18"))]
    other = dict(ches[1], id="3", name="Stone, Rory", slug="rory-stone-ches-18")
    won = [{"n": "Allen Davis", "k": "new"}, {"n": "Rory Lovett Sherman", "k": "new"}]
    key = "H|Cheshire|18"
    for who, elected, roster, want in (
            ("Rory Lovett Sherman", won, ches, "2"),
            ("Rory Lovett Sherman", won, ches[1:], None),
            ("Rory Lovett Sherman", won, [*ches, other], None),
            ("Rory Lovett Sherman", won, [ches[0], other], None),
            ("Rory Lovett Sherman", [{"n": "Al Dav"}, won[1]], ches, None)):
        got = (EP.last_of_the_seat(who, key, elected, roster, {}) or {}).get("id")
        assert got == want, (f"the last of the seat among {[m['name'] for m in roster]} for "
                             f"{[w['n'] for w in elected]} is {got}, not {want}")
    # AN INITIAL SPELLED OUT (29 December 2026): the General Court's roster turned "Allen, W.
    # Gordon" into William Gordon Allen, under one number, and he was given a second page.
    for a, b, want in (("W. Gordon", "William Gordon", True), ("William Gordon", "W Gordon", True),
                       ("W. Gordon", "Robert Gordon", False), ("W. Gordon", "William", False),
                       ("W. Gordon", "William G.", False), ("W.", "William", False),
                       ("W. G.", "William G.", False), ("Will Gordon", "William Gordon", False)):
        assert EP.initial_spelled(a, b) is want, f"initial_spelled({a!r}, {b!r}) is not {want}"
    gordon = {"id": "4", "name": "Allen, William Gordon", "chamber": "H", "county": "Hillsborough",
              "district": "30", "slug": "william-gordon-allen-hills-30"}
    for m, want in ((gordon, "4"), (dict(gordon, name="Allen, Robert Gordon"), None),
                    (dict(gordon, name="Stone, William Gordon"), None)):
        got = (EP.last_of_the_seat("W. Gordon Allen", "H|Hillsborough|30",
                                   [{"n": "W. Gordon Allen", "k": "new"}], [m], {}) or {}).get("id")
        assert got == want, f"W. Gordon Allen, the last of the seat of {m['name']}, is {got}, not {want}"
    results = {"election": "2026-11-03", "term": "2027-2028", "races": {}}
    districts = {"Nashua Ward 1": {"0": {"house": [], "senate": 12}}}
    new = {"S|12": {"seats": 1, "not_final": 0, "held": 0,
                    "elected": [{"n": "Carryl L. Roy", "p": "D", "k": "new"}]}}
    null = {"matches": {"S|12": {"Carryl L. Roy": None}}}
    moved = {"/legislator/carryl-l-roy-sd-12": "/legislator/carryl-roy-sd-12"}
    real = BME.members_elect
    try:
        BME.members_elect = lambda *a, **k: (json.loads(json.dumps(new)), {})
        runs = {label: EP.pages(results, [roy], [], districts, null, day, "2026-12-02", {},
                                roster_term=term)
                for label, day, term in (("old roster", "2026-12-10", "2025-2026"),
                                         ("new roster", "2026-12-10", "2027-2028"),
                                         ("no term", "2026-12-10", None),
                                         ("before the day", "2026-11-20", "2027-2028"))}
        # The owner's number, given by hand once the General Court has given one.
        by_hand = {"matches": {"S|12": {"Carryl L. Roy": "380001"}}}
        BME.members_elect = lambda *a, **k: ({"S|12": {"seats": 1, "not_final": 0, "held": 0, "elected": [
            {"n": "Carryl L. Roy", "p": "D", "k": "sitting", "id": "380001", "s": "carryl-roy-sd-12"}]}}, {})
        hand_new = EP.pages(results, [roy], [], districts, by_hand, "2026-12-10", "2026-12-02", {},
                            roster_term="2027-2028")
        hand_old = EP.pages(results, [roy], [], districts, by_hand, "2026-12-10", "2026-12-02", {},
                            roster_term="2025-2026")
    finally:
        BME.members_elect = real
    slugs = {k: [p["slug"] for p in v[0]] for k, v in runs.items()}
    assert slugs["old roster"] == ["carryl-l-roy-sd-12"] and not runs["old roster"][2], (
        f"numbered while the roster is still the old term's: {slugs['old roster']}, {runs['old roster'][2]}")
    assert slugs["before the day"] == ["carryl-l-roy-sd-12"] and not runs["before the day"][2], (
        "numbered before Organization Day")
    for k in ("new roster", "no term"):
        assert slugs[k] == [] and runs[k][2] == moved, (
            f"with {k}, Carryl L. Roy is not numbered as Roy, Carryl at carryl-roy-sd-12: {slugs[k]}, "
            f"{runs[k][2]}")
    assert hand_new[2] == moved and not hand_new[0], (
        f"a number the owner gave by hand loses the 301 from the provisional address: {hand_new[2]}")
    assert not hand_old[2], f"a number given by hand moves an address before the roster is new: {hand_old[2]}"
    return "ok", ("numbered by the step's own seat rule (a middle initial, a short form, the start of a "
                  "first name; not one letter more, not a namesake's first name), only once the newest "
                  "term is theirs; the provisional address answers with a 301, by the rule and by the "
                  "owner's hand alike")



# A NEW MEMBER-ELECT'S PAGE, FILLED IN (the owner, 16 November 2026: "members elect should have
# pages that are labeled as such with whatever information that is possible to fill out like
# district and whether they have filed any LSRs yet"). A made-up race of each kind the checks below
# need: a House race of four seats with one not final and a recount asked for, two of its winners
# new; a Senate race of one seat, recounted; and the results files they were read from.
_ME_URL = "https://www.sos.nh.gov/2026-general-election-results"
_ME_RESULTS = {"election": "2026-11-03", "term": "2027-2028", "_source": [
    {"file": "records/sources/2026-ge-house-belknap.xlsx", "url": _ME_URL, "saved": "2026-11-05"},
    {"file": "records/sources/2026-ge-house-carroll_1.xlsx", "url": _ME_URL, "saved": "2026-11-13"},
    {"file": "records/sources/2026-ge-state-senate-14-16.xlsx", "url": _ME_URL, "saved": "2026-11-07"},
    {"file": "records/sources/2026-ge-state-senate-17-18.xlsx", "url": _ME_URL, "saved": "2026-11-12"}],
    "races": {
        "H|Belknap|6": {"seats": 4, "floterial": False, "towns": ["Gilford"], "scatter": 3, "candidates": [
            {"name": "Ann Ames", "party": "d", "votes": 3492, "write_in": False, "elected": True},
            {"name": "Bob McLean", "party": "d", "votes": 3436, "write_in": False, "elected": True},
            {"name": "Cy Dow", "party": "r", "votes": 3353, "write_in": False, "elected": True},
            {"name": "Di Eck", "party": "d", "votes": 3283, "write_in": False, "elected": True},
            {"name": "Ed Fay", "party": "r", "votes": 3259, "write_in": False, "elected": False}]},
        "S|15": {"seats": 1, "floterial": False, "towns": ["Concord"], "scatter": 10, "recounted": True,
                 "candidates": [
                     {"name": "Gil Hart", "party": "d", "votes": 9000, "write_in": False, "elected": True},
                     {"name": "Hal Ito", "party": "r", "votes": 6990, "write_in": False, "elected": False}]}}}
# What build_members_elect.members_elect decides of them, stood in for: its own checks hold it.
_ME_RACES = {
    "H|Belknap|6": {"seats": 4, "not_final": 1, "held": 0, "recount": True, "elected": [
        {"n": "Ann Ames", "p": "D", "k": "sitting", "id": "377001", "s": "ann-ames-belk-6", "own": True},
        {"n": "Bob McLean", "p": "D", "k": "new"}, {"n": "Cy Dow", "p": "R", "k": "new"}]},
    "S|15": {"seats": 1, "not_final": 0, "held": 0, "elected": [{"n": "Gil Hart", "p": "D", "k": "new"}]}}
_ME_DISTRICTS = {"Gilford": {"0": {"house": [{"county": "Belknap", "district": 6, "seats": 4}],
                                   "senate": 7}},
                 "Concord": {"0": {"house": [], "senate": 15}}}


@check("build", "a new member-elect's provisional entry carries the race that elected them as a member's "
                "Elections tab has it, the race's seats not final, and the day its own results file was "
                "saved -- the county's House file, or the Senate file that holds the district")
def _elect_pages_result():
    """build_elect_pages.pages gives each page "result", build_member_elections.race_row -- the
    row a member's Elections tab is drawn from -- for the winner as drawn, with "nf", the seats of
    the race not final, where there are any; and "source", the results' address and the day the
    file the race was read from was saved: the county's House file, or the Senate file whose name
    holds the district (2026-ge-state-senate-14-16.xlsx holds 15), not the newest Senate file."""
    import build_elect_pages as EP
    import build_members_elect as BME
    real = BME.members_elect
    BME.members_elect = lambda *a, **k: (json.loads(json.dumps(_ME_RACES)), {})
    try:
        got, _said, _moves = EP.pages(_ME_RESULTS, [], [], _ME_DISTRICTS, {}, "2026-11-20",
                                      "2026-12-02", {})
    finally:
        BME.members_elect = real
    by = {p["slug"]: p for p in got}
    assert set(by) == {"bob-mclean-belk-6", "cy-dow-belk-6", "gil-hart-sd-15"}, (
        f"provisional pages for {sorted(by)}: the three new winners wanted")
    house = {"d": "2026-11-03", "k": "H|Belknap|6", "a": "r-h-belknap-6", "r": "won", "s": 4,
             "rq": 1, "of": 5, "nf": 1}
    want = {"bob-mclean-belk-6": dict(house, v=3436, pl=2), "cy-dow-belk-6": dict(house, v=3353, pl=3),
            # 9,000 of the 15,990 votes and 10 scattered: 56.2 per cent.
            "gil-hart-sd-15": {"d": "2026-11-03", "k": "S|15", "a": "r-s-15", "r": "won", "v": 9000,
                               "s": 1, "rc": 1, "pl": 1, "of": 2, "sh": 56.2}}
    for slug, row in want.items():
        assert by[slug].get("result") == row, (
            f"{slug}'s result is {by[slug].get('result')}, not the race's row {row}")
    saved = {s: (p.get("source") or {}).get("saved") for s, p in by.items()}
    assert saved == {"bob-mclean-belk-6": "2026-11-05", "cy-dow-belk-6": "2026-11-05",
                     "gil-hart-sd-15": "2026-11-07"}, (
        f"the race's own file's day is not the one given: {saved} (Senate District 15 is in the "
        "file of 14 to 16, saved 7 November; the newest Senate file, 17 to 18, was saved the 12th)")
    assert all((p.get("source") or {}).get("url") == _ME_URL for p in got), (
        "a page's source names no address for the results")
    assert not any("id" in p for p in got), "a provisional entry carries an id"
    # And where the results do not hold the person, nothing is made up.
    assert EP.race_result(_ME_RESULTS, "H|Belknap|6", _ME_RACES["H|Belknap|6"], "Nobody Here", {}) is None
    return "ok", ("each new member-elect's entry has the race's row as a member's Elections tab has it "
                  "(2nd of 5, 3,436 votes, a recount asked for and 1 seat not final; a recounted Senate "
                  "seat won with 56.2%) and the day of the race's own file, the Senate's by the "
                  "districts its name holds")


@check("build", "a new member-elect's provisional page is a member's page in the member-elect's form: the "
                "head a returning member-elect's is given, the district's towns, the election's line, "
                "their requests as a member's page lists them or that none is filed yet, the race as "
                "the Elections tab draws it with its seats not final and the source's day; a member "
                "who took office from that day", needs=("build_legislator_pages",))
def _elect_page_member_form(LP):
    """The owner, 16 November 2026: pages "labeled as such with whatever information that is
    possible to fill out like district and whether they have filed any LSRs yet", in the site's own
    components and words. build_legislator_pages.elect_body is held to:

    - the record's head (components.record_head) with the trail ending Member-elect, the name and
      party as the results print them under the member-elect's title spelled out ("Representative-elect
      Bob McLean (D)": the owner, 16 November 2026, "use their title as Rep. "Elect"
      Heather Denier instead of just their first name") and the bar in that party's ink -- the head app.js's
      renderMemberHead gives a returning member-elect, compared in node where it is here; the line
      saying what they were elected to and the district's towns, each to its page; the earlier
      service the owner confirmed; Cite this page and Share; no contact detail and no member id;
    - the election's line, and that their seat and record are added as the General Court
      publishes them;
    - the tabs: their requests as a member's page lists them (app.js lsrCardHtml's card, compared
      in node, its number to the request's own page), or "No bill requests filed for 2027 yet.";
      and the race as a member's Elections tab draws it (app.js electionRow, compared in node),
      the seats not final with "a recount was requested", and the source with its day;
    - from the day they take office: Representative or Senator in the trail, a member of the
      chamber, "Took office"."""
    path, base = "/legislator/bob-mclean-belk-6.html", "https://graniterecord.org"
    p = {"slug": "bob-mclean-belk-6", "name": "Bob McLean", "party": "D", "chamber": "H",
         "county": "Belknap", "district": "6", "race": "H|Belknap|6",
         "towns": ["Gilford", "Gilmanton", "Laconia Ward 2"],
         "result": {"d": "2026-11-03", "k": "H|Belknap|6", "a": "r-h-belknap-6", "r": "won", "v": 3436,
                    "s": 4, "rq": 1, "pl": 2, "of": 8, "nf": 1},
         "source": {"url": _ME_URL, "saved": "2026-11-05"}}
    doc = {"election": "2026-11-03", "takes_office": "2026-12-02"}
    meta = {"term": "2027-requests", "label": "2027 Bill Requests", "year": 2027}
    rail = [{"stop": "Requested", "mark": "p", "say": "made"}, {"stop": "Filed", "mark": "-", "say": "not yet"},
            {"stop": "Introduced", "mark": "-", "say": "not yet"}]
    row = {"id": "LSR20270090", "n": "LSR 2027-0090", "year": 2027, "title": "naming a section of Route 3.",
           "sponsor": "Bob McLean", "sponsor_label": "Bob McLean (D)", "sponsor_slug": p["slug"],
           "sponsor_party": "D", "body": "HB", "body_label": "House bill request", "committee": "",
           "committees": [], "topic": "Transportation", "topic_by": "title", "kind": "",
           "status": "Requested", "status_stated": True, "withdrawn": False, "term": "2027-requests",
           "carried": False, "passage": "", "last_action": "", "nrc": 0, "votedays": [], "lsr": True,
           "address": "request/2027-0090", "rail": rail}
    gone = dict(row, id="LSR20270091", n="LSR 2027-0091", status="Withdrawn", withdrawn=True,
                address="request/2027-0091", topic="Miscellaneous")
    places = {"Gilford": "/town/gilford", "Laconia Ward 2": "/town/laconia-ward-2"}
    before = LP.elect_body(p, doc, [row, gone], meta, places, "2026-11-20", path, base)
    none = LP.elect_body(p, doc, [], meta, places, "2026-11-20", path, base)
    after = LP.elect_body(p, doc, [], meta, places, "2026-12-03", path, base)
    sen = dict(p, slug="gil-hart-sd-15", name="Gil Hart", party="R/D", chamber="S", county="",
               district="15", race="S|15", towns=["Concord"], source={"url": _ME_URL, "saved": "2026-11-07"},
               result={"d": "2026-11-03", "k": "S|15", "a": "r-s-15", "r": "won", "v": 9000, "s": 1, "rc": 1,
                       "pl": 1, "of": 2, "sh": 56.2},
               prior={"terms": ["1993-1994", "1995-1996"], "seat": "Hillsborough 1"})
    senate = LP.elect_body(sen, doc, [], meta, {}, "2026-11-20", "/legislator/gil-hart-sd-15.html", base)
    trail = ('<nav class="rtrail" aria-label="Where this page is"><ol><li><a href="officials">Officials</a>'
             '</li><li aria-current="page">{}</li></ol></nav>')
    bad = []
    for what, ok in (
            ("the head is a member's, in the party's ink", '<header class="rhead rh-member rh-pD">' in before),
            ("the trail ends Member-elect", trail.format("Member-elect") in before),
            ("the heading is the member-elect's title and the name and party the results print",
             '<h1 class="rh1">Representative-elect Bob McLean (D)</h1>' in before),
            ("the line says what they were elected to, and the district's towns, each to its page",
             '<p class="rline">Member-elect of the New Hampshire House of Representatives, Belknap 6'
             '&nbsp;&middot; <a href="/town/gilford">Gilford</a>, Gilmanton and '
             '<a href="/town/laconia-ward-2">Laconia Ward 2</a></p>' in before),
            ("Cite this page and Share are in the head's actions",
             re.search(r'<div class="racts"><div class="pageacts" id="pageacts"><details class="pcite">'
                       r'.*?Cite this page.*?data-share', before, re.S) is not None),
            ("the election's line", '<p class="elline">Elected November 3, 2026. Takes office December 2, '
                                    '2026.</p>' in before),
            ("the seat and record are said to come as the General Court publishes them",
             "Their seat, committees and record are added here as the General Court publishes them."
             in before),
            ("the requests' tab, counted, and the Elections tab",
             '<button class="tab" role="tab" id="tab_elect_requests" aria-controls="pane_elect_requests" '
             'aria-selected="true" data-t="requests" data-sstab="">2027 Bill Requests<span class="tn">'
             '<span class="tnp"> (</span>2<span class="tnp">)</span></span></button>' in before
             and 'id="tab_elect_elections"' in before
             and 'data-base="/legislator/bob-mclean-belk-6"' in before),
            ("the requests in the member page's words, the withdrawn counted",
             "2 filed for 2027, 1 of them withdrawn.</p>" in before
             and "<b>Requests, not bills yet.</b>" in before),
            ("a request's number goes to its own page",
             '<span class="cnum" translate="no"><a href="request/2027-0090">LSR 2027-0090</a></span>' in before),
            ("none filed is said", '<p class="src">No bill requests filed for 2027 yet.</p>' in none
             and 'class="card' not in none and "Requests, not bills yet" not in none),
            ("the race as the Elections tab draws it",
             '<td class="v" data-l="Result">Elected, 2nd of 8</td>' in before
             and '<td class="o" data-l="Votes">3,436</td>' in before
             and '<a href="/elections/2026-11-03-general#r-h-belknap-6">Nov 3, 2026</a>' in before),
            ("the race's seats not final, and the recount",
             '<p class="elnf"><b>Result not final</b> for the last of the district&rsquo;s 4 seats &mdash; '
             'a recount was requested.</p>' in before),
            ("the source, its address and its day",
             f'read from its <a href="{_ME_URL}" rel="noopener">results file</a> saved November 5, 2026'
             in before),
            ("no contact detail and no member id",
             not any(w in before for w in ("mailto:", "<dt>Email", "GR_MEMBER", "legislators/"))),
            ("from the day they take office, a member who took office",
             trail.format("Representative") in after
             and '<h1 class="rh1">Representative Bob McLean (D)</h1>' in after
             and "Member of the New Hampshire House of Representatives, Belknap 6" in after
             and "Took office December 2, 2026." in after
             and "Member-elect" not in after and "Takes office" not in after),
            ("a Senate member-elect's line, and a cross-nomination on the neutral bar",
             '<header class="rhead rh-member rh-pX">' in senate and '<h1 class="rh1">Senator-elect Gil Hart (R/D)</h1>' in senate
             and "Member-elect of the New Hampshire Senate, Senate District 15&nbsp;&middot; Concord" in senate),
            ("a race of one seat gives the share, a recount's count says so",
             "Elected, 1st of 2 <span class=\"dim\">Recounted</span>" in senate
             and '9,000 <span class="dim">(56.2%)</span>' in senate
             and "Result not final" not in senate and "saved November 7, 2026" in senate),
            ("the earlier service the owner confirmed",
             "<dt>Earlier service</dt><dd>Hillsborough 1, 1993–1994, 1995–1996</dd>" in senate)):
        if not ok:
            bad.append(what)
    # THE MEMBER PAGE'S OWN PARTS, where node is here: the row app.js's electionRow draws, the card
    # lsrCardHtml draws (shut, its title the button that opens it, which a page built ahead draws
    # whole), and the head renderMemberHead gives a returning member-elect of the same race.
    ret = {"id": "900009", "name": "McLean, Bob", "chamber": "H", "former": True, "party": "D",
           "display_plain": "Rep. Bob McLean", "display_full": "Rep. Bob McLean (D - Belk 2)",
           "display": "Rep. Bob McLean (D)", "county": "Belknap", "district": "2",
           "slug": "bob-mclean-belk-2", "served": {"terms": ["2017-2018"]}, "attendance": {"2017-2018": {"days": 1}}}
    ge = {"id": "900009", "key": "H|Belknap|6", "election": "2026-11-03", "takes_office": "2999-01-01",
          "until": "2999-01-02",
          "mode": "returning", "name": "Bob McLean", "party": "D", "title": "Rep.-elect",
          "where": "Member-elect of the New Hampshire House of Representatives, Belknap 6."}
    rows = [p["result"], sen["result"], dict(p["result"], r="open", fl=1, pl=None, of=None),
            {"d": "2024-11-05", "k": "H|Coos|7", "a": "r-h-coos-7", "r": "lost", "v": 12, "s": 2, "pl": 11, "of": 12}]
    js = ("[" + ", ".join(f"scope.electionRow({json.dumps(r)})" for r in rows)
          + f", scope.lsrCardHtml({json.dumps(row)}, ''), scope.lsrCardHtml({json.dumps(gone)}, ''), "
          f"(window.GR_ELECT={json.dumps(ge)}, scope.renderMemberHead({json.dumps(ret)}))]")
    got = _app_js(js, names=("electionRow", "lsrCardHtml", "renderMemberHead"))
    if got is not None:
        flat = lambda s: re.sub(r"\s+", " ", s).strip()
        for r, js_row in zip(rows, got[:4]):
            if flat(LP.election_row_html(r)) != flat(js_row):
                bad.append(f"the race's row is not electionRow's: {LP.election_row_html(r)!r} != {js_row!r}")
        for r, card in zip((row, gone), got[4:6]):
            shut = re.sub(r'<button type="button" class="ctitle" aria-expanded="false" translate="no">'
                          r'(.*?)</button>', r'<div class="ctitle" translate="no">\1</div>', card, flags=re.S)
            shut = re.sub(r'<div class="cbody" hidden>.*</div></article>$', "</article>", shut, flags=re.S)
            if LP.request_card(r) != shut:
                bad.append(f"the request's card is not lsrCardHtml's: {LP.request_card(r)!r} != {shut!r}")
        part = lambda h: tuple((m.group(0) if m else None) for m in (
            re.search(r'<header class="[^"]*">', h), re.search(r'<nav class="rtrail".*?</nav>', h, re.S),
            re.search(r'<div class="rtop">.*?</div>', h, re.S)))
        if part(before) != part(got[6]):
            bad.append(f"the head is not the one renderMemberHead gives a returning member-elect: "
                       f"{part(before)} != {part(got[6])}")
    assert not bad, "; ".join(bad)
    return "ok", ("the page is a member's in the member-elect's form: the head, the towns, the "
                  "election's line, the requests or that none is filed yet, the race with its seats not "
                  "final and the source's day, and a member who took office from the day"
                  + (", its row, cards and head the ones app.js draws" if got is not None
                     else " (node not here: the comparisons with app.js not made)"))


@check("build", "a new member-elect's provisional page lists the requests naming them a co-sponsor after "
                "their own, counted in the Co-sponsored tab's words, the tab counting both; one who only "
                "co-sponsors is told none is filed yet above them", needs=("build_legislator_pages",))
def _elect_page_cosponsored_requests(LP):
    """The owner, 1 December 2026 ("Should a member who only co-sponsors requests see them on
    their page?": "Yes, co-sponsors too"). A new member-elect's provisional page has one tab of
    requests, which listed only the ones they filed: on the live list of 5 December 2026, 24
    provisional pages are of members the requests name as co-sponsors, 13 of whom file none and
    were told "No bill requests filed for 2027 yet." alone. build_legislator_pages.elect_body is
    held, with `co`, the requests naming them (write_elect_pages finds them as app.js
    memberRequests does; _elect_provisional holds that):

      one who files and co-sponsors: their own under the note and their count as before, then
        "1 co-sponsored for 2027." and that card, the tab counting 3;
      one who only co-sponsors: "No bill requests filed for 2027 yet.", then the note and
        "1 co-sponsored for 2027." and the card, the tab counting 1;
      none of either: the page as it was;
      and the note with the co-sponsored count is, word for word, the one their Co-sponsored tab
        says on a member's page (app.js renderMemberRequests, in node where it is here)."""
    path, base = "/legislator/bob-mclean-belk-6.html", "https://graniterecord.org"
    p = {"slug": "bob-mclean-belk-6", "name": "Bob McLean", "party": "D", "chamber": "H",
         "county": "Belknap", "district": "6", "race": "H|Belknap|6", "towns": ["Gilford"],
         "result": {"d": "2026-11-03", "k": "H|Belknap|6", "a": "r-h-belknap-6", "r": "won", "v": 3436,
                    "s": 4, "pl": 2, "of": 8},
         "source": {"url": _ME_URL, "saved": "2026-11-05"}}
    doc = {"election": "2026-11-03", "takes_office": "2026-12-02"}
    meta = {"term": "2027-requests", "label": "2027 Bill Requests", "year": 2027}
    row = {"id": "LSR20270090", "n": "LSR 2027-0090", "year": 2027, "title": "naming a section of Route 3.",
           "sponsor": "Bob McLean", "sponsor_label": "Bob McLean (D)", "sponsor_slug": p["slug"],
           "sponsor_party": "D", "body": "HB", "body_label": "House bill request", "committee": "",
           "committees": [], "topic": "Transportation", "topic_by": "title", "kind": "",
           "status": "Requested", "withdrawn": False, "term": "2027-requests", "lsr": True,
           "votedays": [], "last_action": "", "address": "request/2027-0090", "rail": []}
    gone = dict(row, id="LSR20270091", n="LSR 2027-0091", status="Withdrawn", withdrawn=True,
                address="request/2027-0091")
    cosp = dict(row, id="LSR20270120", n="LSR 2027-0120", title="relative to ferries.", sponsor="Ann Ames",
                sponsor_label="Rep. Ann Ames (R)", sponsor_slug="ann-ames-belk-6", sponsor_party="R",
                address="request/2027-0120",
                cosponsors=[{"label": "Bob McLean (D)", "slug": p["slug"], "name": "Bob McLean"}])
    body = lambda own, co: LP.elect_body(p, doc, own, meta, {}, "2026-11-20", path, base, co)
    both, only, neither = body([row, gone], [cosp]), body([], [cosp]), body([], [])
    count = lambda n: (f'aria-selected="true" data-t="requests" data-sstab="">2027 Bill Requests<span class="tn">'
                       f'<span class="tnp"> (</span>{n}<span class="tnp">)</span></span></button>')
    note = '<p class="src lsrnote"><b>Requests, not bills yet.</b>'
    card = lambda n: f'<a href="request/2027-{n}">LSR 2027-{n}</a>'
    at = lambda h, *xs: [h.find(x) for x in xs]
    bad = []
    for what, ok in (
            ("one who files and co-sponsors: their own, then the one naming them, the tab counting 3",
             count(3) in both and "2 filed for 2027, 1 of them withdrawn.</p>" in both
             and '<p class="src">1 co-sponsored for 2027.</p>' in both
             and -1 < at(both, card("0090"))[0] < at(both, card("0091"))[0]
             < at(both, "1 co-sponsored for 2027.")[0] < at(both, card("0120"))[0]
             and both.count(note) == 1 and "No bill requests filed" not in both),
            ("one who only co-sponsors: none filed yet, then the note, the count and the card, the tab "
             "counting 1",
             count(1) in only and '<p class="src">No bill requests filed for 2027 yet.</p>' + note in only
             and "Some are withdrawn first. 1 co-sponsored for 2027.</p>" in only and card("0120") in only
             and "filed for 2027," not in only),
            ("none of either: none filed yet, the requests' tab uncounted, no note",
             '<p class="src">No bill requests filed for 2027 yet.</p>' in neither and note not in neither
             and "co-sponsored" not in neither
             and 'data-t="requests" data-sstab="">2027 Bill Requests</button>' in neither)):
        if not ok:
            bad.append(what)
    req = dict(meta, n=1, withdrawn=0)
    js = ("(() => { scope.setMeta({requests: " + json.dumps(req) + "}); scope.IDX.length = 0; "
          "scope.IDX.push(" + json.dumps(cosp) + "); scope.LOADED.add('2027-requests'); "
          "return scope.renderMemberRequests({slug: " + json.dumps(p["slug"]) + "}, false); })()")
    got = _app_js(js, names=("renderMemberRequests", "IDX", "LOADED", "setMeta: x => (META = x)"))
    if got is not None:
        plain = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()
        said = lambda h: plain((re.search(r'<p class="src lsrnote">.*?</p>', h, re.S) or [""])[0])
        if not said(got) or said(only) != said(got):
            bad.append(f"the provisional page's count is not the Co-sponsored tab's: {said(only)!r} != "
                       f"{said(got)!r}")
    assert not bad, "; ".join(bad)
    return "ok", ("a member-elect who files and co-sponsors is listed their own, then '1 co-sponsored "
                  "for 2027.' and its card, the tab counting 3; one who only co-sponsors is told none is "
                  "filed yet above it, the tab counting 1; one with neither as before"
                  + (", the words the Co-sponsored tab's" if got is not None
                     else " (node not here: the words not compared with app.js)"))


@check("build", "the elections page links a new winner to their provisional page, on the race's card and "
                "the election's map, only for the election the list is of; a member as before, and a "
                "namesake in another race to none", needs=("build_elections", "build_members_elect"))
def _elections_page_provisional(BE, BME):
    """The owner, 16 November 2026: member-elect pages, linked wherever a member-elect's name is
    printed. The elections page drew every new winner unlinked (Kurt Webber of Senate District 2,
    and 169 others, on 16 November), where the Officials tab and the town pages link them. Held:
    provisional() reads site/elect_pages.json under its own election; with_pages gives a new
    winner of that election and race their page's "e" and nobody else -- not a sitting member,
    not a new winner of the same name in another race; chip_slug links a member by id as before,
    a new winner to "e", anyone else to nothing; and on the fixture's election, build_elections.py
    links Pat Newell, new, on his race's card and the map's file, once a list names his page, and
    not where the list is another election's."""
    with tempfile.TemporaryDirectory() as d:
        site = Path(d)
        assert BE.provisional(site) == {}, "with no list, provisional reads one"
        (site / "elect_pages.json").write_text("{", encoding="utf-8")
        assert BE.provisional(site) == {}, "a list that will not read is read"
        (site / "elect_pages.json").write_text(json.dumps({"election": "2026-11-03", "pages": [
            {"slug": "bob-mclean-belk-6", "name": "Bob McLean", "race": "H|Belknap|6"}]}), encoding="utf-8")
        pages = BE.provisional(site)
    assert pages == {"2026-11-03": {("H|Belknap|6", "Bob McLean"): "bob-mclean-belk-6"}}, pages
    races = json.loads(json.dumps(_ME_RACES))
    races["H|Belknap|7"] = {"seats": 1, "not_final": 0, "held": 0, "elected": [
        {"n": "Bob McLean", "p": "R", "k": "new"}]}
    BE.with_pages(races, pages.get("2026-11-03"))
    six = {e["n"]: e for e in races["H|Belknap|6"]["elected"]}
    rows6 = BE.candidate_rows(_ME_RESULTS["races"]["H|Belknap|6"], six)
    rows7 = BE.candidate_rows({"seats": 1, "candidates": [
        {"name": "Bob McLean", "party": "r", "votes": 900, "write_in": False, "elected": True}]},
        {e["n"]: e for e in races["H|Belknap|7"]["elected"]})
    links6 = re.findall(r'href="legislator/([^"]+)"', rows6)
    assert links6 == ["ann-ames-belk-6", "bob-mclean-belk-6"], (
        f"Belknap 6's card links {links6}: the sitting member and the new winner with a page wanted, "
        "and not Cy Dow, who has none")
    assert "href=" not in rows7, "a new winner of the same name in another race is linked to a page"
    base_map = {"layers": {"base": {"f": {"BE6": 1, "BE7": 1}}, "float": {"f": {}},
                           "senate": {"f": {"15": 1}}}}
    who = BE.map_doc(base_map, races, {})["who"]
    assert [x.get("s") for x in who["base|BE6"]] == ["ann-ames-belk-6", "bob-mclean-belk-6", None] \
        and [x.get("s") for x in who["base|BE7"]] == [None], (
        f"the map's people link {who['base|BE6']} and {who['base|BE7']}")
    assert BE.chip_slug({"n": "Odd", "k": "sitting", "e": "x"}) == "" \
        and BE.chip_slug({"n": "Odd", "k": "former", "id": "1", "s": "odd-rock-1"}) == "odd-rock-1", (
        "chip_slug links a member to a provisional page, or a former member to none")
    # THE BUILD, on the fixture's election: Pat Newell, new, linked once a list names his page.
    if _elect_absent():
        return "skip", "not here: " + ", ".join(_elect_absent())
    root = Path(tempfile.mkdtemp(prefix="el_prov_"))
    try:
        site = _elect_fixture(root)
        if not (site / "district_map.json").exists():
            return "skip", "the fixture's build wrote no district_map.json"
        (root / "corrections").mkdir(exist_ok=True)
        (root / "corrections" / "members_elect.json").write_text(json.dumps(_ELECT_HAND), encoding="utf-8")
        got = {}
        for election in ("2026-11-03", "2024-11-05"):
            (site / "elect_pages.json").write_text(json.dumps({"election": election, "pages": [
                {"slug": "pat-newell-rock-32", "name": "Pat Newell", "race": "H|Rockingham|32"}]}),
                encoding="utf-8")
            r = _run([sys.executable, _paths.script("build_elections.py"), "--site", "site"], cwd=root,
                     capture_output=True, text=True, timeout=120, env={"GRANITE_BUILD_DATE": _ELECT_IN})
            assert r.returncode == 0, f"build_elections.py failed: {r.stderr[-600:]}"
            html = (site / "elections" / "2026-11-03-general.html").read_text(encoding="utf-8")
            card = re.search(r'id="' + re.escape(BE.race_id("H|Rockingham|32")) + r'".*?</article>', html, re.S)
            mp = json.loads((site / "elections" / "2026-11-03-map.json").read_text(encoding="utf-8"))
            got[election] = ('href="legislator/pat-newell-rock-32"' in (card.group(0) if card else ""),
                             [x.get("s") for v in mp["who"].values() for x in v if x["n"].startswith("Pat Newell")])
        assert got["2026-11-03"] == (True, ["pat-newell-rock-32"]), (
            f"with the list of his election, Pat Newell's card and map say {got['2026-11-03']}")
        assert got["2024-11-05"] == (False, [None]), (
            f"with a list of another election, Pat Newell is linked: {got['2024-11-05']}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("a new winner with a page is linked on the race's card and the map, a member as "
                  "before, a namesake in another race and a winner with no page not at all; on the "
                  "fixture, Pat Newell is linked by his election's list and not by another's")


@check("build", "members-elect: earlier service is settled by hand in the person's file (\"none\", or "
                "a confirmed record), and the Manuals' rosters clear a doubt a surname alone raises "
                "without ever linking anyone", needs=("build_members_elect",))
def _elect_prior_service(BME):
    """The owner, 13 November 2026 (Zoe Hill, W. Gordon Allen, Tom Stewart).

    - earlier_names reads the Manuals' elected members beside the sponsors: a
      surname printed alone in a term the Manual names the surname's members in
      takes their first names, so a winner of a different first name has no
      doubt; the same full name in the same county is still the doubt; a term
      the Manual marks measuring_only, a row not elected and a surname the
      Manual lacks in the term change nothing;
    - read_hand reads "prior" and refuses an entry that is not "none" or a
      record with terms, a seat and evidence;
    - apply_prior: "none" takes off the doubt (New); a record makes the status
      Returning and carries terms and seat and nothing else (no evidence, no
      employee number), and a name that is no new winner is said."""
    bad = []
    sp = {"1993-1994": {"HB1": [{"name": "Hill", "chamber": "H", "county": "Grafton"},
                                {"name": "Lowe", "chamber": "H", "county": "Grafton"}]}}
    man = {"terms": {
        "1993-1994": {"house": [
            {"county": "Grafton", "district": "1", "name": "Richard L. Hill", "status": "elected"},
            {"county": "Grafton", "district": "2", "name": "Zed Lowe", "status": "lost"},
            {"county": "Grafton", "district": "3", "name": "Anna Pierce", "status": "elected"}],
            "senate": [{"district": "5", "name": "Jon Sloan", "status": "elected"}]},
        "1999-2000": {"measuring_only": True, "house": [
            {"county": "Grafton", "district": "1", "name": "Zoe Hill", "status": "elected"}]}}}
    races = {"H|Grafton|15": {"elected": [{"n": "Zoe Hill", "k": "new"}, {"n": "Rick Hill", "k": "new"},
                                           {"n": "Richard Hill", "k": "new"},
                                           {"n": "Pat Lowe", "k": "new"}, {"n": "Ann Pierce", "k": "new"},
                                           {"n": "Anna Pierce", "k": "new"}]},
             "S|5": {"elected": [{"n": "Jo Sloan", "k": "new"}, {"n": "Jon Sloan", "k": "new"}]}}
    only = BME.earlier_names(sp)
    both = BME.earlier_names(sp, manual=man)
    import copy
    r1, r2 = copy.deepcopy(races), copy.deepcopy(races)
    BME.earlier_service(r1, only)
    BME.earlier_service(r2, both)
    flag = lambda rs: sorted(e["n"] for r in rs.values() for e in r["elected"] if e.get("u"))
    if flag(r1) != ["Pat Lowe", "Richard Hill", "Rick Hill", "Zoe Hill"]:
        bad.append(f"from the bills alone {flag(r1)}: every Hill and Lowe (a surname alone) wanted")
    # Hill: Richard L. is the Manual's -> Zoe cleared, Rick (short form of Richard) and Richard stay;
    # Lowe: the Manual's Lowe lost, so the surname alone stays a doubt; Pierce and Sloan: the
    # Manual's full names are the doubt, a different first name is not.
    if flag(r2) != ["Ann Pierce", "Anna Pierce", "Jon Sloan", "Pat Lowe", "Richard Hill", "Rick Hill"]:
        bad.append(f"with the Manuals {flag(r2)}")
    if ("hill", "H", "grafton") in BME.earlier_names({}, manual={"terms": {
            "1999-2000": man["terms"]["1999-2000"]}}):
        bad.append("a term marked measuring_only is read")
    # The person's file.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "members_elect.json"
        ok = {"2026-11-03": {"prior": {
            "H|Hillsborough|30": {"W. Gordon Allen": {
                "gc_employee_number": "375802", "terms": ["1993-1994", "1995-1996"],
                "seat": "Hillsborough 1", "evidence": ["the Manuals"]}},
            "H|Hillsborough|41": {"Tom Stewart": {"none": True, "evidence": ["not Thomas R. Stewart"]}},
            "H|Grafton|15": {"Zoe Hill": "none"}}}}
        f.write_text(json.dumps(ok), encoding="utf-8")
        hand, _ = BME.read_hand(f, "2026-11-03")
        if set(hand["prior"]) != {"H|Hillsborough|30", "H|Hillsborough|41", "H|Grafton|15"}:
            bad.append(f"read_hand reads prior {hand['prior']}")
        for worse in ({"X": {"Y": {"none": True}}}, {"X": {"Y": {"none": True, "evidence": []}}},
                      {"X": {"Y": {"none": False, "evidence": ["e"]}}},
                      {"X": {"Y": {"terms": ["1993"], "seat": "a", "evidence": ["e"]}}},
                      {"X": {"Y": {"terms": ["1993-1994"], "seat": "a"}}},
                      {"X": {"Y": "maybe"}}, {"X": "none"}):
            f.write_text(json.dumps({"2026-11-03": {"prior": worse}}), encoding="utf-8")
            try:
                BME.read_hand(f, "2026-11-03")
                bad.append(f"read_hand accepts prior {worse}")
            except BME.Refused:
                pass
    rs = {"H|Hillsborough|30": {"elected": [{"n": "W. Gordon Allen", "k": "new", "u": True}]},
          "H|Hillsborough|41": {"elected": [{"n": "Tom Stewart", "k": "new", "u": True}]},
          "H|Grafton|15": {"elected": [{"n": "Zoe Hill", "k": "new", "u": True}]}}
    lost = BME.apply_prior(rs, dict(hand["prior"], **{"H|Nowhere|1": {"Nobody": "none"}}))
    st = {e["n"]: BME.elect_status(e, k, None) for k, r in rs.items() for e in r["elected"]}
    if st != {"W. Gordon Allen": "returning", "Tom Stewart": "new", "Zoe Hill": "new"}:
        bad.append(f"statuses after the person's entries: {st}")
    allen = rs["H|Hillsborough|30"]["elected"][0]
    if allen.get("prior") != {"terms": ["1993-1994", "1995-1996"], "seat": "Hillsborough 1"} \
            or "id" in allen or "s" in allen or "u" in allen or "evidence" in json.dumps(rs) \
            or "375802" in json.dumps(rs):
        bad.append(f"the record carried to the file is {allen}")
    if lost != [("H|Nowhere|1", "Nobody")]:
        bad.append(f"a name that is no new winner is not said: {lost}")
    assert not bad, "; ".join(bad)
    return "ok", ("the Manuals clear a surname alone only for a different first name and never "
                  "link; \"none\" gives New, a confirmed record Returning with terms and seat only")


# A made-up hand file for _officials_successor: every holder and successor
# here is invented. The Governor and a councillor change hands on 7 January,
# a House seat and a Senate seat on 3 January, another councillor is
# re-elected, and a county commissioner and a sheriff change hands too.
_SUCCESSOR_DAY = "2027-01-07"
_SUCCESSOR_FILE = {
    "_checked": "2026-11-20",
    "governor": {"office": "Governor of New Hampshire", "scope": "statewide",
                 "about": ["Signs or vetoes legislation."], "name": "Ann Before", "party": "R",
                 "phone": "(603) 555-0101", "email": "ann@gov.example.org",
                 "official_url": "https://gov.example.org/",
                 "contact_url": "https://gov.example.org/contact-ann",
                 "source": "https://gov.example.org/",
                 "elect": {"name": "Bea After", "party": "D", "official_url": "https://gov.example.org/",
                           "source": "https://sos.example.org/results", "read": "2026-11-20",
                           "takes_office": _SUCCESSOR_DAY}},
    "council": {"office": "Executive Council", "scope": "district", "about": ["Five councilors."],
                "official_url": "https://council.example.org/",
                "source": "https://council.example.org/",
                "districts": {
                    "1": {"name": "Cal Before", "party": "R", "phone": "(603) 555-0104",
                          "official_url": "https://council.example.org/district-1",
                          "elect": {"name": "Dee After", "party": "D",
                                    "official_url": "https://council.example.org/district-1",
                                    "source": "https://sos.example.org/results",
                                    "takes_office": _SUCCESSOR_DAY}},
                    "2": {"name": "Eve Again", "party": "D", "phone": "",
                          "official_url": "https://council.example.org/district-2",
                          "elect": {"name": "Eve Again", "party": "D",
                                    "official_url": "https://council.example.org/district-2",
                                    "source": "https://sos.example.org/results",
                                    "takes_office": _SUCCESSOR_DAY}}}},
    "us_house": {"office": "United States House of Representatives", "scope": "district",
                 "about": ["Two members."], "official_url": "https://house.example.org/",
                 "source": "https://house.example.org/",
                 "districts": {"1": {"name": "Fay Before", "party": "D", "phone": "(603) 555-0102",
                                     "phone_dc": "(202) 555-0102",
                                     "official_url": "https://fay.house.example.org",
                                     "elect": {"name": "Gus After", "party": "R",
                                               "official_url": "https://gus.house.example.org",
                                               "source": "https://sos.example.org/results",
                                               "takes_office": "2027-01-03"}}}},
    "us_senate": {"office": "United States Senate", "scope": "statewide",
                  "about": ["Two senators."], "official_url": "https://senate.example.org/",
                  "source": "https://senate.example.org/",
                  "seats": [{"name": "Hal Stays", "party": "D", "phone": "(603) 555-0105"},
                            {"name": "Ida Before", "party": "D", "phone": "(603) 555-0103",
                             "official_url": "https://ida.senate.example.org",
                             "elect": {"name": "Jo After", "party": "R",
                                       "source": "https://sos.example.org/results",
                                       "takes_office": "2027-01-03"}}]},
    "county": {"office": "County Officers", "scope": "county", "about": ["Ten counties."],
               "counties": {"Belknap": {
                   "name": "Belknap County", "official_url": "",
                   "commissioners": {"1": {
                       "name": "Kit Before", "office": "County Commissioner, District 1",
                       "district": "1", "party": "R", "phone": "(603) 555-0106", "source": "a roster",
                       "elect": {"name": "Lu After", "party": "D", "source": "the next roster",
                                 "takes_office": _SUCCESSOR_DAY}}},
                   "sheriff": {"name": "Mo Before", "office": "Sheriff", "phone": "",
                               "source": "a roster",
                               "elect": {"name": "Ned After", "party": "R",
                                         "source": "the next roster",
                                         "takes_office": _SUCCESSOR_DAY}}}}},
}


@check("frontend", "a successor in corrections/officials.json is the holder from the day they take "
                   "office and not before, on every page that draws the office",
       needs=("build_members_elect", "officials_tabs", "build_town_pages", "build_district_map"))
def _officials_successor(BME, OT, BT, BDM):
    """The person's approval of 23 October 2026: a record of the hand file
    may name its successor under "elect", with the day they take office, and
    from that day, by the build's own day, every page draws them as the
    holder, so nobody has to edit the file on the day.

    On a made-up file (_SUCCESSOR_FILE) in a folder of its own, read as the
    pages read it (build_members_elect.read_officials): the day before, each
    record is the file's, its successor beside it, and the Officials page's
    tabs say under the holder who takes the office and when -- the party
    only where the holder's is drawn, nothing beside a holder re-elected,
    and data-until, for a page read on the day (a town page names the
    successor under the holder too, in the Officials overview's own row,
    gone on the same day: 27 November 2026); each record by its own day,
    so Congress turns on 3 January and the Governor later; from the day,
    the successor is the holder on the Executive Branch, Federal Delegation
    and County Officials tabs, on a town page's Representatives tab and in
    the district map's seats, with nothing of the predecessor's carried over
    and what the record says of the office kept; and the file is not
    written. A successor with no name, no day, or a successor of its own
    stops the reader, before its day too. And the real file's successors
    still to take office, where it names any, each name the page they were
    read from, and an official_url where their record has one."""
    import datetime as _dt
    import html as _html
    import build_date
    root = Path(tempfile.mkdtemp(prefix="gr-officials-"))
    try:
        f = root / "officials.json"
        f.write_text(json.dumps(_SUCCESSOR_FILE), encoding="utf-8")
        raw = f.read_bytes()
        # The day before Congress turns, the day before the Governor does,
        # the Governor's day, and long after.
        before, mid = _officials_now(f, "2027-01-02"), _officials_now(f, "2027-01-06")
        on, after = _officials_now(f, _SUCCESSOR_DAY), _officials_now(f, _dt.date(2027, 6, 1))
        assert f.read_bytes() == raw, "reading the hand file changed it"
        assert _officials_now(f) == _officials_now(f, build_date.today()), (
            "the reader's day is not the build's")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    snap = json.dumps(_SUCCESSOR_FILE, sort_keys=True)
    BME.officials_on(_SUCCESSOR_FILE, _SUCCESSOR_DAY)
    assert json.dumps(_SUCCESSOR_FILE, sort_keys=True) == snap, "officials_on changed the file it read"

    # The records, by the day.
    g = before["governor"]
    assert g["name"] == "Ann Before" and g["elect"]["name"] == "Bea After", (
        f"the day before, the Governor is {g.get('name')!r}")
    assert mid["us_house"]["districts"]["1"]["name"] == "Gus After" and \
        mid["us_senate"]["seats"][1]["name"] == "Jo After" and mid["governor"]["name"] == "Ann Before", (
            "each record does not turn on its own day: Congress on 3 January, the Governor on 7")
    assert before["us_house"]["districts"]["1"]["name"] == "Fay Before", (
        "the day before Congress turns, its successor is already the holder")
    want = {"office": "Governor of New Hampshire", "scope": "statewide",
            "about": ["Signs or vetoes legislation."], "name": "Bea After", "party": "D",
            "official_url": "https://gov.example.org/", "source": "https://sos.example.org/results",
            "read": "2026-11-20"}
    assert on["governor"] == want, (
        f"on the day the Governor's record is {on['governor']}, not the successor's own fields "
        "over the office's")
    assert after == on, "a successor whose day has passed is not simply the holder"
    c1, c2 = on["council"]["districts"]["1"], on["council"]["districts"]["2"]
    assert c1["name"] == "Dee After" and "phone" not in c1 and "elect" not in c1, c1
    assert c2["name"] == "Eve Again" and "elect" not in c2, c2
    h = on["us_house"]["districts"]["1"]
    assert (h["name"], h["official_url"]) == ("Gus After", "https://gus.house.example.org") \
        and "phone" not in h and "phone_dc" not in h, f"the predecessor's ways to reach them carried over: {h}"
    s = on["us_senate"]["seats"]
    assert s[0]["name"] == "Hal Stays" and s[1] == {"name": "Jo After", "party": "R",
                                                    "source": "https://sos.example.org/results"}, s
    k = on["county"]["counties"]["Belknap"]
    assert (k["commissioners"]["1"]["name"], k["commissioners"]["1"]["office"],
            k["commissioners"]["1"]["district"]) == ("Lu After", "County Commissioner, District 1", "1"), (
        "a commissioner's successor did not keep the office's own fields")

    # The Officials page's tabs.
    line = '<span class="ofseat" data-until="{d}">{n} takes office {w}.</span>'
    ex_b, ex_o = OT.executive(mid), OT.executive(on)
    assert "Gus After (R) takes office" not in OT.federal(mid), (
        "a successor already in office is still said to take it")
    for n, d, w in (("Bea After (D)", _SUCCESSOR_DAY, "January 7, 2027"),
                    ("Dee After (D)", _SUCCESSOR_DAY, "January 7, 2027")):
        assert line.format(n=n, d=d, w=w) in ex_b, f"the day before, Executive Branch does not say {n} takes office"
    assert "Ann Before" in ex_b and "Eve Again (D) takes office" not in ex_b, (
        "the holder is not drawn, or a holder re-elected is said to take office again")
    assert "Bea After" in ex_o and "Ann Before" not in ex_o and "takes office" not in ex_o and \
        "Cal Before" not in ex_o, "on the day, Executive Branch still draws a predecessor or a successor's line"
    fed_b, fed_o = OT.federal(before), OT.federal(on)
    assert line.format(n="Gus After (R)", d="2027-01-03", w="January 3, 2027") in fed_b and \
        line.format(n="Jo After (R)", d="2027-01-03", w="January 3, 2027") in fed_b, (
            "the day before, Federal Delegation does not say who takes the seats")
    assert "Gus After" in fed_o and "Fay Before" not in fed_o and "555-0102" not in fed_o and \
        "Ida Before" not in fed_o, "on the day, Federal Delegation still draws a predecessor"
    co_b, co_o = OT.county(before, [], "2027-01-02"), OT.county(on, [], _SUCCESSOR_DAY)
    assert line.format(n="Lu After (D)", d=_SUCCESSOR_DAY, w="January 7, 2027") in co_b and \
        line.format(n="Ned After", d=_SUCCESSOR_DAY, w="January 7, 2027") in co_b, (
            "the county's successors are not said, or a sheriff's carries a party")
    assert '<span class="mchip p-X" translate="no">Ned After</span>' in co_o and "Mo Before" not in co_o, (
        "on the day the sheriff is not the successor, on the neutral chip")

    # A town page's Representatives tab, and the district map's seats. The
    # day before, the holder is the holder and the successor is named only in
    # the row under them, the Officials overview's own with the day it goes
    # (build_town_pages.office_block, 27 November 2026; held to the overview by
    # _town_page_says_who_is_next); on the day the successor is the holder
    # and no such row is left.
    dist = {"council": 1, "congress": 1, "house": []}
    tp_b, tp_o = ("".join(BT.representatives_sections(dist, [], d)) for d in (before, on))
    next_row = re.compile(r'<li class="ovnext" data-until="(\d{4}-\d\d-\d\d)">(.*?)</li>', re.S)
    held_b = next_row.sub("", tp_b)
    to_come = {re.sub(r"<[^>]+>", "", inner).split(" (")[0]: day for day, inner in next_row.findall(tp_b)}
    assert to_come == {"Bea After": _SUCCESSOR_DAY, "Dee After": _SUCCESSOR_DAY, "Gus After": "2027-01-03",
                       "Jo After": "2027-01-03"}, (
        f"the day before, a town page names the successors to come, each gone on their own day, as {to_come}")
    for old, new in (("Ann Before", "Bea After"), ("Cal Before", "Dee After"),
                     ("Fay Before", "Gus After"), ("Ida Before", "Jo After")):
        assert _html.escape(old) in held_b and new not in held_b, (
            f"the day before, a town page lacks {old}, or draws {new} as the holder")
        assert _html.escape(new) in tp_o and old not in tp_o, f"on the day, a town page lacks {new}"
    assert not next_row.search(tp_o) and "takes office" not in tp_o, (
        "on the day, a town page still says a successor is to take office")
    for d, ec, cd in ((before, ("Cal Before", "R"), ("Fay Before", "D")),
                      (on, ("Dee After", "D"), ("Gus After", "R"))):
        w = BDM.who_sits([], d, {})
        got = ((w["exec|1"][0]["n"], w["exec|1"][0]["p"]), (w["cong|1"][0]["n"], w["cong|1"][0]["p"]))
        assert got == (ec, cd), f"the map's seats are {got}, not {(ec, cd)}"

    # A successor that will not read stops the reader, before its day too.
    for bad, said in (({"party": "D", "takes_office": _SUCCESSOR_DAY}, "names nobody"),
                      ("Bea After", "names nobody"),
                      ({"name": "X"}, "no day"), ({"name": "X", "takes_office": "2027-1-7"}, "YYYY-MM-DD"),
                      ({"name": "X", "takes_office": "2027-02-30"}, "YYYY-MM-DD"),
                      ({"name": "X", "takes_office": _SUCCESSOR_DAY,
                        "elect": {"name": "Y", "takes_office": "2029-01-04"}}, "of its own")):
        try:
            BME.officials_on({"governor": {"name": "Ann Before", "elect": bad}}, "2026-12-01")
        except SystemExit as e:
            assert said in str(e) and "governor" in str(e), f"{bad!r} stops the reader saying {e}"
        else:
            raise AssertionError(f"a successor {bad!r} does not stop the reader")

    # The real file's successors still to come each name their page, and
    # an address where their record has one: nothing of the holder's is
    # carried over, so one left out would be missing from the day they
    # take office, and this says so before it.
    pending = []

    def walk(x, where):
        if isinstance(x, dict):
            if isinstance(x.get("elect"), dict):
                pending.append((where, x, x["elect"]))
            for key, v in x.items():
                walk(v, f"{where}.{key}" if where else key)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{where}[{i}]")
    walk(_officials_now(), "")
    unsourced = [w for w, _r, e in pending if not str(e.get("source") or "").strip()]
    assert not unsourced, ("corrections/officials.json names a successor without the page it was "
                           "read from: " + ", ".join(unsourced))
    unaddressed = [w for w, r, e in pending if str(r.get("official_url") or "").strip()
                   and not str(e.get("official_url") or "").strip()]
    assert not unaddressed, ("corrections/officials.json names a successor with no official_url "
                             "where the holder's record has one, and none is carried over: "
                             + ", ".join(unaddressed))
    return "ok", ("on a made-up file, each successor the holder from their own day and not the "
                  "day before, on the Officials tabs, a town page and the map, with nothing of the "
                  "predecessor's carried over; one line before the day; a successor with no name or "
                  f"day refused; the real file names {len(pending)} successor(s) to come, each "
                  "with its source and address")


@check("frontend", "an empty seat in corrections/officials.json is drawn Vacant, with its day, its source "
                   "and who takes it next, in English and Spanish, until its successor's day",
       needs=("build_members_elect", "officials_tabs"))
def _officials_vacant_seat(BME, OT):
    """The owner's word through the manager session, 5 November 2026: a
    Strafford County commissioner resigned mid-term, and a record with no
    name drew nothing, so the county showed two commissioners and said
    nothing of the third. A record whose name is empty and which says
    "vacant", with its day and its source, is a dashed Vacant chip with the
    seat, "Vacant since <day>.", the source and the successor's line --
    the party where the office is drawn with one, none for a sheriff. A
    record with no name and no "vacant" still draws nothing, as before. A
    vacancy with no source, or no day, stops the build. From the successor's
    day (build_members_elect.officials_on) they are the holder and nothing
    says vacant. And every vacancy the real file names draws."""
    import datetime as _dt
    import html as _html
    src = "https://www.co.example.nh.us/notice"
    seat2 = {"name": "", "office": "County Commissioner, District 2", "district": "2", "party": "",
             "vacant": {"since": "2026-10-30", "source": src, "read": "2026-11-06"},
             "elect": {"name": "Bea After", "party": "D", "source": "https://sos.example.org/results",
                       "takes_office": "2027-01-06"}}
    doc = {"county": {"counties": {"Strafford": {
        "name": "Strafford County",
        "commissioners": {"1": {"name": "Ann Holder", "office": "County Commissioner, District 1",
                                "district": "1", "party": "R"},
                          "2": seat2,
                          "3": {"name": "", "office": "County Commissioner, District 3", "district": "3"}},
        "sheriff": {"name": "", "office": "Sheriff",
                    "vacant": {"since": "2026-10-01", "source": src, "read": "2026-11-06"},
                    "elect": {"name": "Cy After", "party": "R", "source": "https://sos.example.org/results",
                              "takes_office": "2027-01-06"}}}}}}
    snap = json.dumps(doc, sort_keys=True)

    def tab(d, lang="en"):
        return OT.county(d, [], _dt.date(2026, 11, 20), lang)

    def plain(h):
        return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()
    bad = []
    en = tab(BME.officials_on(doc, "2026-11-20"))
    rows = re.findall(r'<li class="ofwho ofvac">(.*?)</li></ul>(.*?)</li>', en, re.S)
    if len(rows) != 2:
        bad.append(f"two vacancies draw {len(rows)} Vacant rows")
    t = plain(en)
    for want in ("Vacant Commissioner, District 2 Vacant since October 30, 2026.",
                 "Source: co.example.nh.us", "Bea After (D) takes office January 6, 2027.",
                 "Vacant Sheriff Vacant since October 1, 2026.", "Cy After takes office January 6, 2027."):
        if want not in t:
            bad.append(f"the County Officials tab does not say {want!r}")
    if "Cy After (R)" in t:
        bad.append("a sheriff's successor is drawn with a party")
    if "District 3" in t:
        bad.append("a record with no name and no vacancy draws a row")
    if 'class="ofvacant"' not in en or "Ann Holder" not in t:
        bad.append("the Vacant box, or the holder beside it, is missing")
    if re.search(r'class="mchip[^"]*"[^>]*>(?:Vacant|Vacante)<', en):
        bad.append("an empty seat is drawn as a person's chip")
    es = plain(tab(BME.officials_on(doc, "2026-11-20"), "es"))
    if "Vacante desde el 30 de octubre de 2026." not in es or "Vacante" not in es:
        bad.append("the Spanish tab does not say Vacante desde el 30 de octubre de 2026.")
    on = plain(tab(BME.officials_on(doc, "2027-01-06")))
    if "Vacant" in on or "Bea After" not in on or "Cy After" not in on:
        bad.append("on the successors' day the seats still say Vacant, or the successors are not the holders")
    for broken, said in (({"since": "2026-10-30"}, "no source"), ({"source": src}, "YYYY-MM-DD"),
                         ({"since": "2026-02-30", "source": src}, "YYYY-MM-DD")):
        try:
            OT.vacant({"name": "", "office": "Sheriff", "vacant": broken})
        except SystemExit as e:
            if said not in str(e):
                bad.append(f"a vacancy {broken!r} stops the build saying {e}")
        else:
            bad.append(f"a vacancy {broken!r} does not stop the build")
    if json.dumps(doc, sort_keys=True) != snap:
        bad.append("drawing the tab changed the file it read")
    css = _source("src/pages/app.css")
    if not re.search(r"\.ofvacant\{[^}]*border:1px dashed", css):
        bad.append("the Vacant box is not dashed")
    # The real file's vacancies, if it names any, each draw.
    real, n = _officials_now(), 0
    for c in ((real.get("county") or {}).get("counties") or {}).values():
        for r in [*((c or {}).get("commissioners") or {}).values(),
                  *[(c or {}).get(k) or {} for k, _t in OT.COUNTY_OFFICES]]:
            if isinstance((r or {}).get("vacant"), dict) and not (r.get("name") or "").strip():
                n += 1
                try:
                    OT.vacant(r)
                except SystemExit as e:
                    bad.append(str(e))
    assert not bad, "; ".join(bad[:6])
    return "ok", ("on a made-up county, an empty seat drawn Vacant with its day, source and successor, "
                  "a sheriff's successor with no party, in English and Spanish, the holder on the "
                  f"successor's day, a vacancy with no source or day refused; the real file names {n}")


@check("frontend", "the County tab's source line names the term its roster is of, and the election "
                   "its seats go to, from the roster's own record: 2025-2026 and 3 November 2026 "
                   "today, 2027-2028 and 7 November 2028 once the next roster is read",
       needs=("officials_tabs",))
def _county_roster_term(OT):
    """The owner, 25 November 2026: "any references that list 2025-2026 as the current
    term". The County tab's line under the roster read "the Secretary of State's county
    roster for 2025-2026" and "Most of these seats were on the ballot on November 3, 2026",
    both typed, and the person reads the next roster in after the election: the line would
    have named the old term and the old ballot over the new names. Both are the roster's
    own now (officials_tabs.roster_term, roster_election): the term in its saved file's
    name or its source, else the term its date falls in."""
    import datetime as _dt
    real = (_officials_now().get("county") or {})
    now = {"source_file": "records/sources/sos-county-roster-2025-2026.pdf", "as_of": "2024-12-05",
           "read": "2026-10-09"}
    nxt = {"source_file": "records/sources/sos-county-roster-2027-2028.pdf", "as_of": "2026-12-09",
           "read": "2026-12-12"}
    assert (OT.roster_term(now), OT.roster_election(now)) == ("2025&ndash;2026", _dt.date(2026, 11, 3)) \
        and (OT.roster_term(nxt), OT.roster_election(nxt)) == ("2027&ndash;2028", _dt.date(2028, 11, 7)), (
        OT.roster_term(now), OT.roster_term(nxt))
    assert OT.roster_term({"as_of": "2026-12-09"}) == "2027&ndash;2028" and \
        OT.roster_term({"source": "COUNTY ROSTER 2025-2026", "as_of": "2026-12-09"}) == "2025&ndash;2026", (
        "a roster's term from its source, else its day")

    def line(co, day):
        doc = {"county": {**co, "counties": {"Belknap": {"name": "Belknap County", "commissioners": {
            "1": {"name": "Ann Holder", "office": "County Commissioner, District 1", "district": "1",
                  "party": "R"}}}}}}
        h = OT.county(doc, [], day)
        m = re.search(r'<p class="ofsrcs">(.*?)</p>', h, re.S)
        return m.group(1) if m else ""
    was = line(now, _dt.date(2026, 11, 25))
    assert "county roster for 2025&ndash;2026, dated December 5, 2024" in was and \
        "were on the ballot on November 3, 2026" in was, was
    later = line(nxt, _dt.date(2027, 1, 20))
    assert "county roster for 2027&ndash;2028, dated December 9, 2026" in later and \
        "are on the ballot on November 7, 2028" in later and "2025" not in later, later
    if real.get("as_of"):
        assert OT.roster_term(real) == "2025&ndash;2026", (
            f"the real roster's term reads {OT.roster_term(real)!r}: its file is "
            f"{real.get('source_file')!r}")
    return "ok", ("the line names 2025-2026 and November 3, 2026 for today's roster, 2027-2028 and "
                  "November 7, 2028 for the next one's file, a roster's term from its source or its "
                  "day; the real record's is 2025-2026")


@check("files", "corrections/officials.json has one reader, build_members_elect.read_officials, "
                "and nothing reads the retired corrections/status/officials.txt",
       needs=("build_members_elect", "build_pages", "build_site_v2"))
def _officials_one_reader(BME, BP, B):
    """The person's approval of 23 October 2026. Every page that names who
    holds an office of the hand file reads the file through one function,
    build_members_elect.read_officials, which puts a successor in office on
    their day -- so no page can show a holder another page has replaced.
    Read off the code of every code folder, preflight aside (it lays the
    file out in its fixtures, and reads it through _officials_now): no
    string but read_officials' own module's names the file as a path, and
    none takes that module's OFFICIALS or officials_on to read it another
    way; and the Officials page, the town pages, the district map and the
    officers' hand entries each call read_officials.

    AND THE SECOND COPY IS GONE. corrections/status/officials.txt held the
    Governor and the Council a second time, for a home page block that never
    drew because the file was never filled in; the person retired it the same
    day. It is not there, no code or kit list names it, build_site_v2 takes
    no --officials and writes no Council or Governor into home.json's
    composition, and the home page's script draws neither."""
    import ast
    import inspect
    import types
    path_name = re.compile(r"^(?:corrections[/\\])?officials\.json$")
    retired = "officials" + ".txt"
    named, other_way, txt = [], [], []
    calls, imported = {}, set()
    for f in _paths.code_files("*.py"):
        if _in_suite(f):
            continue
        tree = _parsed(f)
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and n.body and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str)}
        mine = f.name == "build_members_elect.py"
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
                if path_name.match(n.value.strip()) and not mine:
                    named.append(f"{f.name}:{n.lineno}")
                if retired in n.value:
                    txt.append(f"{f.name}:{n.lineno}")
            elif not mine and isinstance(n, ast.ImportFrom) and n.module == "build_members_elect":
                if any(a.name in ("OFFICIALS", "officials_on") for a in n.names):
                    other_way.append(f"{f.name}:{n.lineno}")
                if any(a.name == "read_officials" for a in n.names):
                    imported.add(f.name)
            elif not mine and isinstance(n, ast.Attribute) and n.attr in ("OFFICIALS", "officials_on"):
                other_way.append(f"{f.name}:{n.lineno}")
            elif isinstance(n, ast.Call) and (getattr(n.func, "id", None) == "read_officials"
                                              or getattr(n.func, "attr", None) == "read_officials"):
                calls[f.name] = calls.get(f.name, 0) + 1
    assert not named, ("corrections/officials.json is named as a path outside its one reader, "
                       "build_members_elect.read_officials: " + ", ".join(named))
    assert not other_way, ("the hand file is read around read_officials, through its module's "
                           "OFFICIALS or officials_on: " + ", ".join(other_way))
    readers = ("build_pages.py", "build_town_pages.py", "build_district_map.py", "officers.py")
    # Called, and the module's own: src/towns/build_places.py has a
    # read_officials of its own, for the towns' officials.
    missing = [r for r in readers if not calls.get(r) or r not in imported]
    assert not missing, f"these no longer read the hand file through read_officials: {missing}"
    own = "\n".join(_source(f) for f in _suite_files())
    assert ('Path("corrections/' + 'officials.json").read_text') not in own, (
        "preflight reads the hand file itself, where a page reads it through read_officials")
    # The retired file.
    assert not Path("corrections/status/" + retired).exists(), (
        f"corrections/status/{retired} is back: the person retired it on 23 October 2026")
    assert not txt, f"code names the retired corrections/status/{retired}: " + ", ".join(txt)
    for f in ("cloud_kit.json", "build_all.py", "nightly.py"):
        if Path(f).exists():
            assert retired not in Path(f).read_text(encoding="utf-8"), f"{f} names {retired}"
    assert '"--officials"' not in inspect.getsource(B.parse_args), (
        "build_site_v2 still takes --officials")
    comp, _vac = B.build_composition(types.SimpleNamespace(districts=str(Path(
        tempfile.gettempdir()) / "gr-no-such-districts.json")), {})
    assert set(comp) == {"H", "S", "vacancies"}, (
        f"home.json's composition carries {sorted(set(comp) - {'H', 'S', 'vacancies'})} besides the chambers")
    for gone in ("C.council", "C.governor", 'getElementById("composition")', "Who holds office</h2>"):
        assert gone not in BP.HOME_JS, f"the home page's script still draws {gone!r}"
    assert 'id="composition"' not in _source(BP.__file__), (
        "the home page still writes the composition block's empty box")
    return "ok", (f"{len(readers)} readers of the hand file, each through read_officials, and no "
                  f"other path to it; corrections/status/{retired} gone, named nowhere, and the "
                  "home page's Council and Governor with it")


@check("files", "the officials are due a reading a week after each general election, and the "
                "reminder says so on those days and on no others",
       needs=("build_members_elect", "legislative_year"))
def _officials_recheck_rule(BME, LY):
    """The person's approval of 23 October 2026: after a general election
    the hand file's names may be a term out of date and nothing else says
    so. build_members_elect.recheck_due is the rule _officials_rechecked
    holds the real file to, as one of the REMINDERS that warn on the night
    and never hold it: quiet until a week after the vote (RECHECK_AFTER);
    from then, due while _checked is dated before that week was out, is no
    day, or is after today -- a date to come is a way to silence it early.
    Run on fixed days here, the code half, so a rule that could never fire
    fails now rather than passing quietly through the day it was written
    for; the general election by its rule, the Tuesday after the first
    Monday of November in an even year."""
    import datetime as _dt
    D = _dt.date
    assert BME.last_general_election(D(2026, 11, 4)) == D(2026, 11, 3) and \
        BME.last_general_election(D(2026, 11, 3)) == D(2024, 11, 5), (
            "the last general election before 4 November 2026 is not the 3rd, or before the 3rd "
            "not 5 November 2024")
    # One rule in two modules, which must not part: the schedule page's
    # (legislative_year, a page builder) and this one's, in src/parse/,
    # which a page builder may import and not the other way round.
    parted = [y for y in range(2024, 2052, 2) if BME.general_election(y) != LY.general_election(y)]
    assert not parted, f"build_members_elect and legislative_year date the general election of {parted} apart"
    e28 = BME.general_election(2028)
    for day, checked, due in (
            (D(2026, 10, 23), "2026-09-09", False),       # the 2024 vote's week long past
            (D(2026, 10, 23), "2024-11-11", True),        # read in 2024's week of the count
            (D(2026, 11, 3), "2026-09-09", False),        # election day
            (D(2026, 11, 9), "2026-09-09", False),        # the count's week: nothing asked
            (D(2026, 11, 10), "2026-09-09", True),        # a week on: due
            (D(2026, 11, 10), "2026-11-10", False),       # read that day
            (D(2026, 11, 12), "2026-11-05", True),        # read in the count's week
            (D(2026, 11, 12), "2026-11-11", False),
            (D(2027, 6, 1), "2026-11-10", False),
            (D(2027, 6, 1), "2026-09-09", True),
            (D(2026, 11, 12), "2026-11-20", True),        # a date to come
            (D(2026, 11, 12), "soon", True), (D(2026, 11, 12), "", True),
            (D(2026, 11, 12), None, True),
            (e28 + _dt.timedelta(days=6), "2026-11-10", False),
            (e28 + _dt.timedelta(days=7), "2026-11-10", True)):
        said = BME.recheck_due(checked, day)
        assert bool(said) == due, (f"on {day} with _checked {checked!r} the reminder "
                                   + (f"fires ({said[:90]})" if said else "stays quiet")
                                   + (", and should not" if said else ", and should fire"))
    said = BME.recheck_due("2026-09-09", D(2026, 11, 10))
    assert "November 3, 2026" in said and "November 10, 2026" in said and '"elect"' in said, said
    assert "after today" in BME.recheck_due("2026-11-20", D(2026, 11, 12))
    assert "_officials_rechecked" in REMINDERS, (
        "_officials_rechecked is not among the REMINDERS, which warn on the night and never hold it")
    return "ok", ("quiet until a week after each general election, then due until _checked is "
                  "on or after that day; a date to come or no date is due too")


@check("data", "the officials in corrections/officials.json are read again once a general "
               "election has had a week", needs=("build_members_elect",))
def _officials_rechecked(BME):
    """A REMINDER, the register of probate paragraph's kind
    (_probate_after_the_vote), on the rule _officials_recheck_rule holds:
    from a week after a general election, the hand file's _checked must be a
    day on or after that week's end. A data check and one of the REMINDERS:
    on the night it warns, on its own Healthchecks check, and never holds
    the site, because a list to read again is no reason to stop it; and on
    the laptop it is read by the first session after it fires."""
    import build_date
    checked = _officials_now().get("_checked")
    today = build_date.today()
    said = BME.recheck_due(checked, today)
    assert not said, said
    year = today.year - today.year % 2
    nxt = next(BME.general_election(y) + BME.RECHECK_AFTER for y in (year, year + 2)
               if BME.general_election(y) + BME.RECHECK_AFTER > today)
    return "ok", (f"_checked is {checked}; this fails from {nxt}, a week after the next general "
                  "election, until the offices are read again")


@check("build", "the elections page shows every count as the results file has it, Elected only "
       "where the members-elect rule says a seat is final, a link only where that rule links, "
       "no private reason, no word of a projection, and a printed total the towns contradict "
       "said so", needs=("build_elections", "build_members_elect"))
def _elections_page(BE, BME):
    """src/pages/build_elections.py (the owner's word of 7 November 2026:
    official results only). On a copy of the fixture with its made-up
    election (tests/election_fixture.json: a tie, a write-in winner, a
    cross-nomination, a recount asked for, a held winner) and the person's
    file the members-elect checks use:

    - every candidate's count on the page is the results file's, race by race;
    - "Elected" marks exactly the winners build_members_elect.members_elect
      returns, on the build's day -- none before the recount deadline, the
      tie's two never, Danville's not while its recount is asked for (which
      reads "Result not final -- a recount was requested"), the held winner
      never;
    - a candidate links to a member page only where that function gave an
      id and a slug;
    - the person's private reasons are nowhere in what was written;
    - no projection, call or "leading" is on the page;
    - the pages are in the sitemap;
    - and a Totals note of the reader's (Grafton 9, 2026) puts the printed
      total and the towns' sum on its race's card."""
    if _elect_absent():
        return "skip", "not here: " + ", ".join(_elect_absent())
    root = Path(tempfile.mkdtemp(prefix="el_"))
    try:
        site = _elect_fixture(root)
        res = json.loads((root / "collected" / "election_2026.json").read_text(encoding="utf-8"))
        (root / "corrections").mkdir(exist_ok=True)
        hand_p = root / "corrections" / "members_elect.json"
        legs = json.loads((site / "legislators.json").read_text(encoding="utf-8"))
        former = json.loads((site / "former.json").read_text(encoding="utf-8"))
        dist = json.loads((site / "districts.json").read_text(encoding="utf-8"))
        if not (site / "district_map.json").exists():
            return "skip", "the fixture's build wrote no district_map.json"
        for day, hand in ((_ELECT_IN, _ELECT_HAND), ("2026-11-10", _ELECT_HAND)):
            hand_p.write_text(json.dumps(hand), encoding="utf-8")
            r = _run([sys.executable, _paths.script("build_elections.py"), "--site", "site"],
                     cwd=root, capture_output=True, text=True, timeout=120,
                     env={"GRANITE_BUILD_DATE": day})
            assert r.returncode == 0, f"build_elections.py failed on {day}: {r.stderr[-600:]}"
            page = site / "elections" / "2026-11-03-general.html"
            assert page.exists() and (site / "elections" / "index.html").exists() and \
                (site / "elections" / "2026-11-03-map.json").exists(), (
                    f"build_elections wrote {sorted(p.name for p in (site / 'elections').glob('*'))}")
            html = page.read_text(encoding="utf-8")
            want, _rep = BME.members_elect(res, legs, former, dist,
                                           BME.read_hand(hand_p, "2026-11-03")[0], day)
            for key, race in res["races"].items():
                m = re.search(r'<article class="er-race" id="' + re.escape(BE.race_id(key))
                              + r'".*?</article>', html, re.S)
                assert m, f"{day}: no card for {key}"
                card = m.group(0)
                rows = re.findall(r'<li class="er-row">(.*?)</li>', card, re.S)
                got = {}
                for row in rows:
                    name = re.sub(r"<[^>]+>", "", row.split('<span class="er-n">')[0])
                    name = re.sub(r"\s*\([A-Z/]*\)\s*|\s*\*\s*|\s*Incumbent\s*|\s*write-in\s*|\s*Elected\s*|\s*Tied for the last seat\s*",
                                  " ", name).strip()
                    n = int(re.search(r'<span class="er-n">([\d,]+)', row).group(1).replace(",", ""))
                    # Elected is the check mark in the row's first cell (25 November 2026).
                    got[name] = (n, '<span class="er-ckc"><span class="er-ck" title="Elected">' in row,
                                 re.search(r'href="legislator/([^"]+?)(?:\.html)?"', row))
                held = set((hand["2026-11-03"].get("held") or {}).get(key) or {})
                assert {k: v[0] for k, v in got.items()} == {c["name"]: c["votes"] for c in race["candidates"]
                                                             if c["name"] not in held}, (
                    f"{day}, {key}: the page's counts {got} are not the results file's, less any held winner")
                elected = {e["n"]: e for e in want[key]["elected"]}
                assert {BME.reading_order(k) for k, v in got.items() if v[1]} == set(elected), (
                    f"{day}, {key}: Elected on {sorted(k for k, v in got.items() if v[1])}; the "
                    f"members-elect rule says {sorted(elected)}")
                for k, v in got.items():
                    e = elected.get(BME.reading_order(k))
                    should = e["s"] if e and e.get("id") and e.get("s") else None
                    assert (v[2].group(1) if v[2] else None) == should, (
                        f"{day}, {key}: {k} links to {v[2] and v[2].group(1)}; the rule says {should}")
            if day == "2026-11-10":
                assert 'class="er-ck"' not in html and "marks each candidate elected" not in html, (
                    "before the recount deadline a race reads Elected though none was recounted")
            else:
                dan = re.search(r'id="' + BE.race_id("H|Rockingham|8") + r'".*?</article>', html, re.S).group(0)
                assert "Result not final" in dan and "a recount was requested" in dan, (
                    "Danville's race, its recount asked for, does not say so")
                # A held winner's name and count are not drawn anywhere: they would say who won.
                for p in (site / "elections").iterdir():
                    assert "Sam Wright" not in p.read_text(encoding="utf-8"), (
                        f"the held winner is named on {p.name}")
                # The tie: both marked so, no seat to either, and Closest Races says tied.
                tie = re.search(r'id="' + BE.race_id("S|23") + r'".*?</article>', html, re.S).group(0)
                assert tie.count("Tied for the last seat") == 2 and 'class="er-ck"' not in tie, (
                    "Senate 23's tie is not drawn as a tie")
                assert "tied for the last seat" in html, "Closest Races does not say Senate 23 is tied"
                # A cross-nominated winner fills the map with both parties, never one.
                mp = json.loads((site / "elections" / "2026-11-03-map.json").read_text(encoding="utf-8"))
                assert mp["fill"]["float"].get("RO32") == "RD", (
                    f"Pat Newell (r/d) fills Rockingham 32 as {mp['fill']['float'].get('RO32')!r}")
                # Each chamber's bar adds up to its seats.
                for name, keys in (("Senate", [k for k in res["races"] if k.startswith("S|")]),
                                   ("House", [k for k in res["races"] if k.startswith("H|")])):
                    lab = re.search(r'aria-label="State ' + name + r': ([^"]*)"', html).group(1)
                    total = sum(int(x) for x in re.findall(r"(\d+) ", lab))
                    assert total == sum(want[k]["seats"] for k in keys), (
                        f"the State {name} bar says {lab!r}, which is not its {sum(want[k]['seats'] for k in keys)} seats")
            for w in ("PRIVATE-NOT-FINAL", "PRIVATE-HELD"):
                assert all(w not in p.read_text(encoding="utf-8") for p in (site / "elections").iterdir()), (
                    f"a private reason, {w}, reached the elections pages")
            # The search of every race says what this page does, card for card.
            _search_is_the_page(BE, site / "elections", {"2026-11-03": html}, res["races"])
            low = re.sub(r"<[^>]+>", " ", html).lower()
            for w in ("projected", "projection", "leading", "too close to call", "race call", "unofficial"):
                assert w not in low, f"the official page says {w!r}"
        sm = (site / "sitemap.xml").read_text(encoding="utf-8")
        assert "/elections/2026-11-03-general" in sm and "/elections/" in sm, (
            "the elections pages are not in the sitemap, and check_site would refuse them")
        # The reader's note of a printed total that leaves out a town.
        note = ("2026-ge-house-grafton.xlsx, sheet 'rgrafrep', row 50: the file's Totals cell is "
                "=SUM(B47:B48), which leaves out Orange; read as the towns add up: Ella V. Barrett's "
                "column, 1,240, where the Totals say 1,152")
        fake = {"_notes": [note], "_source": [{"file": "records/sources/2026-ge-house-grafton.xlsx"}]}
        race = {"seats": 1, "towns": ["Orange"], "candidates": [
            {"name": "Ella V. Barrett", "party": "d", "votes": 1240, "write_in": False, "elected": True}]}
        card = BE.race_card("H|Grafton|9", race, {"seats": 1, "elected": [], "not_final": 1},
                            fake, BE.totals_notes(fake), "2026-11-03")
        assert "prints 1,152" in card and "add up to 1,240" in card and "leaves out Orange" in card, (
            f"Grafton 9's printed total and the towns' sum are not both on its card: {card}")
        return "ok", (f"{len(res['races'])} races on 20 and 10 November: counts the file's, Elected the "
                      "rule's, the tie, the recount, the held winner unseen, a cross-nomination striped, "
                      "the bars adding up, Grafton 9's total said")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _search_is_the_page(BE, folder, pages, races=None):
    """/elections/'s cards against the years' pages, `pages` {day: its HTML}: for every race on a
    page, races.json has one row with the page's name for it, its margin's label, and the page's
    own candidates -- each with the votes, the share, the Elected and the Incumbent mark and the
    link the page gives them -- and what the card opens onto is the page's card, word for word.
    Returns (races, candidates) compared. `races`: the results file's, where the caller has it,
    which must all be there."""
    doc = json.loads((folder / "races.json").read_text(encoding="utf-8"))
    rows = {(doc["years"][r["e"]]["d"], r["i"]): r for r in doc["races"]}
    assert len(rows) == len(doc["races"]), "races.json has two rows of one race"
    # A state primary has no page of its own: _primary_search_is_the_files holds those.
    days = [y["d"] for y in doc["years"] if not y.get("pr")]
    assert sorted(days) == sorted(pages), f"races.json is of {days}; the pages are {sorted(pages)}"
    n = people = 0
    for day, page in pages.items():
        cards = json.loads((folder / f"{day}-cards.json").read_text(encoding="utf-8"))
        assert not re.search(r'href="[^"]*\.html', "".join(cards.values())), f"{day}: a card links a page's .html"
        # The page's first card of each race: Closest Races may draw a second of some.
        seen = {}
        for m in re.finditer(r'<article class="er-race" id="(r-[a-z0-9-]+)"[^>]*>(.*?)</article>', page, re.S):
            seen.setdefault(m.group(1), m.group(2))
        assert races is None or set(seen) == {BE.race_id(k) for k in races}, f"{day}: the page's races are not the file's"
        assert {i for d, i in rows if d == day and i.startswith("r-")} == set(seen), (
            f"{day}: the search's races are not the page's")
        assert {i for d, i in rows if d == day} == set(cards), f"{day}: a card opens onto nothing"
        for i, card in seen.items():
            r = rows[(day, i)]
            head, rest = card.split('<ul class="er-rows er-ckcol">', 1)
            words = lambda h: html.unescape(re.sub(r"<[^>]+>", "", h)).strip()          # noqa: E731
            name = words(re.search(r"<h[34]>(.*?)</h[34]>", head).group(1))
            assert r["t"] in (name, "State " + name), f"{day} {i}: {r['t']!r}, the page {name!r}"
            chip = re.search(r'<span class="chip er-mg[^"]*">(.*?)</span>', head)
            assert r.get("m", "") == (words(chip.group(1)) if chip else ""), (
                f"{day} {i}: the margin {r.get('m')!r}, the page's {chip and chip.group(1)!r}")
            want = []
            for li in re.findall(r'<li class="er-row[^"]*">(.*?)</li>', rest.split("</ul>", 1)[0], re.S):
                who, count = li.split('<span class="er-n">', 1)
                if 'class="mchip' not in who:
                    continue                                 # the scattered write-ins' row
                link = re.search(r'href="legislator/([^"]+)"', who)
                tag = re.search(r'<span class="mtag">\(([^)]*)\)', who)
                nm = re.search(r'<span class="mchip[^>]*>(?:<a [^>]*>)?([^<]*)', who).group(1).strip()
                share = re.search(r"&middot; ([\d.]+%)", count)
                want.append([html.unescape(nm), tag.group(1) if tag else "",
                             int(re.match(r"[\d,]+", count).group(0).replace(",", "")),
                             share.group(1) if share else "", 'title="Elected"' in who, 'class="er-inc"' in who,
                             'class="er-wi"' in who, "Tied for the last seat" in who, link.group(1) if link else ""])
            got = [[c[0], c[1], c[2], c[3], bool(c[4] & 1), bool(c[4] & 2), bool(c[4] & 4), bool(c[4] & 8), c[5]]
                   for c in r["x"]]
            assert got == want, f"{day} {i}: the search's candidates {got}, the page's {want}"
            assert cards[i].startswith('<ul class="er-rows er-ckcol">' + rest), (
                f"{day} {i}: the card opens onto {cards[i][:300]!r}, not the page's own {rest[:300]!r}")
            n, people = n + 1, people + len(got)
    return n, people


@check("data", "on the built site every card of the elections search says what its year's page says: the "
               "race, the margin, and each candidate's votes, share, marks and link, and it opens onto the "
               "page's own card", needs=("build_elections",))
def _elections_search_built(BE):
    """/elections/ (elections_search.py, the owner's approval of 26 December 2026) against
    site/elections/<day>-general.html, where a build has written both (_search_is_the_page)."""
    folder = Path("site/elections")
    if not (folder / "races.json").is_file():
        return "skip", "no site/elections/races.json here: no build has drawn the elections search"
    pages = {p.name[:10]: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*-general.html"))}
    n, people = _search_is_the_page(BE, folder, pages)
    return "ok", (f"{n:,} races of {len(pages)} elections, {people:,} candidates: names, votes, shares, marks, "
                  "links and margins the page's, and each card opens onto the page's own")


def _primary_votes(rows):
    """{(name, votes)} of a race's candidates, a name without a comma left after it or a party
    in its cell, which a card prints as the party (build_member_elections.printed)."""
    return {(re.sub(r",\s*[rdl]$", "", c["name"]).strip(" ,"), c["votes"]) for c in rows}


@check("build", "a State Primary's candidate is Nominated by the count where they are of the ballot's own "
                "party, and otherwise only where November's ballot has them for it",
       needs=("build_member_elections",))
def _primaries_held_to_november(BMEL):
    """build_member_elections.primary_race with the general election's race (26 December 2026).
    The files mark no nominee and the reader marks the most votes, so a few write-ins for
    somebody of another party, or of none, read as a nomination. On planted races:

    - the ballot's own candidates keep the file's mark, on November's ballot or not;
    - a write-in the file gives no party is Nominated where November has them for this party,
      and not settled where it does not; "Name, r" in one cell is the name and the party;
    - another party's candidate is on the card only where November has them for this party, with
      the party it gives, and "cross" where that is both; the rest are the other party's votes;
    - a surname of six letters or more one letter off is one name; a shorter one (Roe, Rae) is
      not, nor is another first name.

    And over every committed primary: nobody is Nominated whom the file prints of another party,
    or of none, unless November's ballot has them for the party."""
    def cand(name, party, votes, won, write_in=False):
        return {"name": name, "party": party, "votes": votes, "write_in": write_in, "nominated": won}
    race = {"party": "r", "seats": 6, "towns": ["Alpha"], "scatter": 0, "candidates": [
        cand("Ann Ash,", "r", 900, True), cand("Bo Lamoreaux", "d", 700, True), cand("Cy Fox", "d", 60, True),
        cand("Di Roy, r", "", 50, True, True), cand("Ed Lee", "", 40, True, True), cand("Flo Orr", "", 30, True, True),
        cand("Gil Poe", "d", 5, True), cand("Hal Low", "r", 4, False), cand("Jo Roe", "d", 3, True)]}
    general = {"candidates": [{"name": n, "party": p, "votes": 1} for n, p in (
        ("Bo Lamoureaux", "r"), ("Cy Fox", "d/r"), ("Ed Lee", "r"), ("Fay Orr", "r"), ("Gil Poe", "d"), ("Jo Rae", "r"))]}
    got = BMEL.primary_race(race, general)
    say = [(c["name"], c["party"], c["nominated"], bool(c.get("cross"))) for c in got["candidates"]]
    want = [("Ann Ash", "r", True, False), ("Bo Lamoreaux", "r", True, False), ("Cy Fox", "d/r", True, True),
            ("Di Roy", "r", True, False), ("Ed Lee", "", True, False), ("Flo Orr", "", None, False), ("Hal Low", "r", False, False)]
    assert say == want, f"the planted primary reads {say}, not {want}"
    assert got["other_votes"] == 8, f"the other party's votes are {got['other_votes']}, not Gil Poe's 5 and Jo Roe's 3"
    alone = [c["nominated"] for c in BMEL.primary_race(race)["candidates"]]
    assert alone == [True, True, True, True, False], f"with no general given the count alone is not taken: {alone}"
    held = own = 0
    for day, doc in BMEL.primaries_on_file(Path("collected")):
        p = Path("collected") / f"election_{day[:4]}.json"
        generals = json.loads(p.read_text(encoding="utf-8"))["races"] if p.is_file() else {}
        for ballot, key, race in BMEL.primary_races(doc, generals):
            file = {c["name"].split(",")[0].strip(): c for c in doc["races"][f"{ballot}|{key}"]["candidates"]}
            for c in race["candidates"]:
                if c["nominated"] is not True:
                    continue
                if str(file[c["name"].split(",")[0].strip()].get("party") or "").upper() == ballot or c["party"].upper() == ballot and c["write_in"]:
                    own += 1
                    continue
                assert BMEL.on_ballot(c["name"], generals.get(key), ballot, loose=True), (
                    f"{day} {ballot} {key}: {c['name']} is Nominated, of another party in the file and not on "
                    "November's ballot for this one")
                held += 1
    return "ok", (f"{len(want)} planted candidates; {own:,} nominees of their ballot's own party on file, and {held} "
                  "others November's ballot has for it")


@check("data", "on the built site every state primary's card in the elections search has the results file's "
               "candidates and votes, and every race of the file is there or said to be left out",
       needs=("build_member_elections", "elections_search", "election_margin"))
def _primary_search_is_the_files(BMEL, ES, EM):
    """site/elections/races.json (elections_search.primary_rows, the owner, 26 December 2026:
    "add the primary election data for what we have") against collected/primary_<year>.json:
    each card's names and votes are the file's own; a check only on a candidate the count puts in
    the seats, never more of them than seats but for a race the file says is open; the margin is
    election_margin's, with no party's letter; a race with no vote for anybody of the party is counted in
    the notes, a race the reader refused is named there, and no other is missing. Where one of two
    level candidates is nominated the file's footnote says a tie-breaker chose, and so does the card
    (2018's Merrimack 23 and 2022's Carroll 1, both Republican)."""
    p = Path("site/elections/races.json")
    docs = {day: doc for day, doc in BMEL.primaries_on_file(Path("collected"))}
    if not p.is_file():
        return "skip", "no site/elections/races.json here: no build has drawn the elections search"
    data = json.loads(p.read_text(encoding="utf-8"))
    years = {y["d"]: (e, y) for e, y in enumerate(data["years"]) if y.get("pr")}
    assert sorted(years) == sorted(docs), f"the primaries to pick are {sorted(years)}; on file, {sorted(docs)}"
    n = people = ties = 0
    for day, doc in docs.items():
        e, y = years[day]
        general = json.loads((Path("collected") / f"election_{day[:4]}.json").read_text(encoding="utf-8"))["races"]
        rows = {r["i"]: r for r in data["races"] if r["e"] == e}
        cards = json.loads((p.parent / f"{day}-cards.json").read_text(encoding="utf-8"))
        assert set(cards) == set(rows), f"{day}: a card opens onto nothing"
        left = Counter()
        for ballot, key, race in BMEL.primary_races(doc, general):
            i = f"{BMEL.BE.race_id(key)}-{ballot.lower()}"
            if not any(c["votes"] for c in race["candidates"]):
                left[ballot] += 1
                assert i not in rows, f"{day} {i}: a card with no vote for anybody of the party"
                continue
            r, file = rows.pop(i), _primary_votes(doc["races"][f"{ballot}|{key}"]["candidates"])
            shown = {(c[0], c[2]) for c in r["x"]}
            assert shown <= file and len(shown) == len(race["candidates"]) and r["k"] == race["seats"], (
                f"{day} {i}: the card's candidates {sorted(shown - file)} are not the file's")
            won = {c[0] for c in r["x"] if c[4] & ES.WON}
            assert won == {c["name"] for c in race["candidates"] if c["nominated"] is True} and len(won) <= r["k"], (
                f"{day} {i}: nominated on the card, {sorted(won)}, for {r['k']} seats")
            assert all((c[4] & ES.WON) == 0 or cards[i].count('title="Nominated in this primary"') == len(won) for c in r["x"]), (
                f"{day} {i}: the card opened marks others")
            # Two level, one of them nominated: only by the file's own footnote, and the card says so.
            level = {c["votes"] for c in race["candidates"] if c["nominated"] is True} & {
                c["votes"] for c in race["candidates"] if c["nominated"] is not True}
            footnote = any(f"{ballot}|{key}:" in t and re.search(r"tie[- ]?breaker", t) for t in doc.get("_notes") or [])
            settled = "settled by a tie-breaker" in r.get("st", "")
            assert settled == bool(level) and (footnote or not settled), (
                f"{day} {i}: level at {sorted(level)}, the file's footnote on a tie-breaker {footnote}, the card {r.get('st')!r}")
            ties += settled
            assert not re.match(r"[RDL]\+", r["m"]) and 'title="Elected"' not in cards[i], f"{day} {i}: {r['m']}"
            n, people = n + 1, people + len(shown)
        assert not rows, f"{day}: cards of no race on file: {sorted(rows)[:4]}"
        said = " ".join(y["notes"])
        for ballot, k in left.items():
            word = ES.ST.party_words("adjective")[ballot]
            assert re.search(rf"\b{k} {word}\b", said), f"{day}: {k} {word} races left out are not said: {said}"
        for ballot, key in ES.primary_missing(doc, general):
            chamber = key.startswith("S|")
            word = ES.ST.party_words("adjective")[ballot]
            name = "State Senate" if chamber and f"the {word} State Senate races" in said else \
                "Senate District " + key.split("|")[1] if chamber else "{1} District {2}".format(*key.split("|"))
            assert name in said and word in said, f"{day}: {ballot} {key} is neither shown nor said: {said}"
    return "ok", (f"{n:,} races of {len(docs)} state primaries, {people:,} candidates with the files' votes; {ties} ties "
                  "a tie-breaker settled say so; every race not shown is said")


_CARD_SEARCH_JS = r"""
require("./stub.js");
const fs = require("fs"), fx = JSON.parse(fs.readFileSync("./fx.json", "utf8")), HEARD = {}, wrote = [];
globalThis.addEventListener = (t, f) => { (HEARD[t] = HEARD[t] || []).push(f); };
history.replaceState = (a, b, u) => { wrote.push(String(u)); };
// A LIST THAT RUNS ON: its last line, there while it is drawn, and what is laid before it.
const byId = document.getElementById.bind(document), list = byId("cslist"), LINE = /<p class="more" id="csend">.*?<\/p>/s;
const line = f => { list.innerHTML = list.innerHTML.replace(LINE, f); };
const end = {contains: () => false, insertAdjacentHTML: (w, h) => line(m => w === "beforebegin" ? h + m : m + h),
  remove: () => line(() => ""), set innerHTML(v){ line(() => '<p class="more" id="csend">' + v + "</p>"); }};
document.getElementById = id => id === "csend" ? (LINE.test(list.innerHTML) ? end : null) : byId(id);
const $ = id => document.getElementById(id), root = $("cs"), out = {cases: {}, asked: []};
root.getAttribute = k => ({"data-kind": fx.kind, "data-file": "data.json"})[k] || null;
globalThis.fetch = async u => { out.asked.push(String(u));
  return {ok: true, status: 200, json: async () => /-cards\.json/.test(String(u)) ? fx.cards : JSON.parse(JSON.stringify(fx.data))}; };
let seen = null, watched = 0;
globalThis.IntersectionObserver = class { constructor(f){ this.f = f; } observe(){ watched++; seen = this.f; } disconnect(){ seen = null; } };
const settle = async () => { for (let i = 0; i < 30; i++) await null; };
(async () => {
  try { (0, eval)(fs.readFileSync("./page.js", "utf8")); }
  catch (e) { console.log("LOAD " + e.constructor.name + ": " + e.message); process.exit(1); }
  await settle();
  const look = () => ({count: $("cscount").textContent, side: $("csfacets").innerHTML, list: $("cslist").innerHTML,
    bar: $("csbar").innerHTML, pick: $("csyear").innerHTML, sorts: $("cssort").innerHTML, sort: $("cssort").value, box: $("csq").value});
  for (const q of fx.cases) {
    location.search = q; wrote.length = 0;
    (HEARD.popstate || []).forEach(f => f({}));
    out.cases[q] = Object.assign(look(), {wrote: wrote[wrote.length - 1] || null});
  }
  if (fx.scroll != null) {
    location.search = fx.scroll; (HEARD.popstate || []).forEach(f => f({}));
    out.scrolled = [look()];
    for (let i = 0; i < 9 && seen; i++) { const f = seen; f([{isIntersecting: false}]); f([{isIntersecting: true}]); out.scrolled.push(look()); }
    location.search = fx.scroll; (HEARD.popstate || []).forEach(f => f({}));
    root.fire("click", {detail: 1, target: {closest: s => s === "[data-csmore]" ? {} : null}});
    out.pressed = look();
  }
  // THE CONTROLS HEARD: a box ticked, the words typed and entered, a card opened.
  location.search = ""; (HEARD.popstate || []).forEach(f => f({}));
  const hear = (t, ev) => root.fire(t, ev), attr = o => ({getAttribute: k => (k in o ? o[k] : null)});
  hear("change", {target: Object.assign(attr({"data-cf": fx.tick[0]}), {value: fx.tick[1], checked: true, id: ""})});
  out.ticked = Object.assign(look(), {wrote: wrote[wrote.length - 1]});
  hear("click", {detail: 1, target: {closest: s => s === "[data-csclear]" ? {} : null}});
  out.cleared = look();
  $("csq").value = fx.type;
  hear("input", {target: Object.assign(attr({}), {id: "csq"})});
  out.typed = Object.assign(look(), {wrote: wrote[wrote.length - 1]});
  const card = attr({"data-csopen": fx.open});
  hear("click", {detail: 1, target: {closest: s => s === "[data-csopen]" ? card : null}});
  await settle();
  location.search = "?q=" + encodeURIComponent(fx.type); (HEARD.popstate || []).forEach(f => f({}));
  out.opened = look();
  process.stdout.write("\n@@" + JSON.stringify(out));
})().catch(e => { console.log("RUN " + e.stack); process.exit(1); });
"""


def _card_search(kind, data, cases, tick, typed, opened, cards=None, scroll=None):
    """card-search.js in node after app.js, as /elections/ and /directory/members load it, over `data`:
    what each address in `cases` draws, the controls heard, and with `scroll`, an address, its list
    as its end is reached again and again. None where node is not here."""
    if not shutil.which("node"):
        return None
    root = Path(tempfile.mkdtemp(prefix="gr-cards-"))
    try:
        (root / "page.js").write_text(_with_components(_source("src/pages/app.js")) + "\n;"
                                      + _source("src/pages/card-search.js"), encoding="utf-8")
        (root / "stub.js").write_text(_source("tests/dom_stub.js"), encoding="utf-8")
        (root / "fx.json").write_text(json.dumps({"kind": kind, "data": data, "cases": cases, "tick": tick,
                                                  "type": typed, "open": opened, "cards": cards or {}, "scroll": scroll}), encoding="utf-8")
        (root / "go.js").write_text(_CARD_SEARCH_JS, encoding="utf-8")
        r = _run(["node", "go.js"], cwd=root, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0 and "@@" in (r.stdout or ""), (
            "card-search.js did not run under node: " + (r.stderr or r.stdout or "").strip()[:700])
        return json.loads(r.stdout.rsplit("@@", 1)[1])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _cards_named(drawn):
    """The cards of a list as card-search.js drew it, by their ids, in order."""
    return re.findall(r'<article class="card[^>]* data-id="([^"]+)"', drawn["list"])


def _side_words(drawn):
    """{group: {value: the words its box is under}} of the side, tags dropped."""
    out = {}
    for g, v, w in re.findall(r'data-cf="(\w+)" value="([^"]*)"[^>]*>\s*<span>(.*?)</span>\s*<span class="c">', drawn["side"], re.S):
        out.setdefault(g, {})[v] = re.sub(r"<[^>]+>", "", w).strip()
    return out


def _side_counts(drawn, group):
    """{value: count} of one group of the side."""
    return {v: int(c.replace(",", "")) for v, c in re.findall(
        r'data-cf="' + group + r'" value="([^"]*)"[^>]*>.*?<span class="c">([\d,]+)</span>', drawn["side"], re.S)}


# Five races and a question of two elections: a seat won, one of two seats, one tied, one of older lines.
_ES_FIX = {
    "years": [{"d": "2026-11-03", "u": "elections/2026-11-03-general", "l": "2022"},
              {"d": "2020-11-03", "u": "elections/2020-11-03-general", "l": "2012", "surnames": 1,
               "gone": "the State Senate results"},
              {"d": "2026-09-08", "pr": 1, "l": "2022", "notes": ["How <nominees> are read.", "Not shown: Bow."]}],
    "abbr": {"Merrimack": "Merr", "Strafford": "Straf"},
    "races": [
        {"e": 0, "i": "r-s-4", "o": "S", "n": "4", "t": "State Senate District 4", "k": 1, "s": "contested",
         "w": ["Dover Ward 1", "Dover Ward 21"], "m": "D+10.0", "mp": "D", "b": "10-20", "p": 10.0, "g": 100,
         "x": [["Ann O'Neil", "D", 550, "55.0%", 3, "ann-oneil-sd-4"], ["Bo Lee", "R", 450, "45.0%", 0, ""]]},
        {"e": 0, "i": "r-h-strafford-21", "o": "H", "n": "21", "c": "Strafford", "t": "Strafford District 21", "k": 2,
         "s": "contested", "w": ["Dover Ward 1", "Dover Ward 2", "Lee"], "m": "R+0.5", "mp": "R", "b": "u5", "p": 0.5, "g": 1,
         "x": [["Cy <Wade>", "D", 900, "36.0%", 1, "cy-wade-straf-21"], ["Di Fox", "R", 801, "32.0%", 1, ""],
               ["Ed Roy", "D", 800, "32.0%", 2, ""], ["Flo Hill", "", 3, "0.1%", 4, ""]]},
        {"e": 0, "i": "r-h-merrimack-2", "o": "H", "n": "2", "c": "Merrimack", "t": "Merrimack District 2", "k": 1,
         "s": "tie", "w": ["Bow"], "m": "Tied", "b": "u5", "p": 0, "g": 0, "nf": 1, "st": "Result not final",
         "x": [["Gil Ash", "R", 70, "50.0%", 8, ""], ["Hal Orr", "D", 70, "50.0%", 10, ""]]},
        {"e": 0, "i": "q-1", "o": "Q", "t": "Question No. 1 (CACR 13)", "k": 0, "w": [], "m": "Not ratified",
         "x": [["Yes", "", 60, "60.0%", 0, ""], ["No", "", 40, "40.0%", 0, ""]]},
        {"e": 1, "i": "r-h-strafford-21", "o": "H", "n": "21", "c": "Strafford", "t": "Strafford District 21", "k": 1,
         "s": "unopposed", "w": ["Dover Ward 6"], "m": "Unopposed", "b": "unopposed",
         "x": [["Oneil", "D", 500, "99.0%", 1, "ann-oneil-sd-4"]]},
        {"e": 1, "i": "r-h-merrimack-21", "o": "H", "n": "21", "c": "Merrimack", "t": "Merrimack District 21", "k": 1,
         "s": "contested", "w": ["Bow", "Hooksett", "Dunbarton", "Allenstown", "Epsom"], "m": "R+2.0", "mp": "R",
         "b": "u5", "p": 2.0, "g": 20, "rc": 1,
         "x": [["Ivy", "R", 510, "51.0%", 1, ""], ["Joy", "D", 490, "49.0%", 0, ""],
               ["Kit Low", "", 9, "0.9%", 6, ""], ["Lou May", "", 2, "0.2%", 4, ""]]},
        {"e": 2, "i": "r-h-strafford-21-d", "o": "H", "pp": "D", "n": "21", "c": "Strafford", "t": "Strafford District 21",
         "k": 2, "s": "contested", "w": ["Dover Ward 1", "Dover Ward 2", "Lee"], "m": "+0.5", "b": "u5", "p": 0.5, "g": 3,
         "x": [["Cy Wade", "D", 90, "45.0%", 3, "cy-wade-straf-21"], ["Ed Roy", "D", 57, "28.0%", 1, ""],
               ["Mo Poe", "D", 54, "27.0%", 2, ""]]},
        {"e": 2, "i": "r-h-merrimack-2-r", "o": "H", "pp": "R", "n": "2", "c": "Merrimack", "t": "Merrimack District 2",
         "k": 1, "s": "tie", "w": ["Bow"], "m": "Tied", "b": "u5", "p": 0, "g": 0, "st": "Tied for the last nomination",
         "x": [["Gil Ash", "R", 7, "50.0%", 18, ""], ["Ned Orr", "R", 7, "50.0%", 16, ""]]}]}


@check("frontend", "the elections search finds a typed seat, candidate or town and nothing else, counts each "
                   "filter with the others on, keeps it all in the address, and says a race is decided only "
                   "where it is")
def _elections_search_works():
    """card-search.js (KINDS.elections, the owner's approval of 26 December 2026) over five planted
    races and a question. Held:

    - A SEAT TYPED is that seat: "Straf 21", "strafford 21" and "SD 4" each one race of 2026, and
      "Dover 2" the ward, never Dover Ward 21; an apostrophe or its lack finds one name; a winner is
      found by their full name in a year whose files print surnames only, through the member's page
      they link to; a race of another election the words find is offered, never dropped unsaid;
    - THE FILTERS as the bill search's (fgroupFrame, fcheck), each counted with the others on, in
      the address and out of it when cleared, and drawn again from the address alone;
    - "Not elected" only where every seat is decided; a tie or a result not final names nobody
      elected, is under no incumbents' filter, and says its own words; the votes and the names are
      the file's, escaped; a number of older lines says so beside today's;
    - what of a year is not on file, or in surnames only, is said while the year is in the list;
    - a card opened draws the builder's own card, and the district's other elections."""
    straf, sen, merr = "2026-11-03.r-h-strafford-21", "2026-11-03.r-s-4", "2026-11-03.r-h-merrimack-2"
    old, bow = "2020-11-03.r-h-strafford-21", "2020-11-03.r-h-merrimack-21"
    prim, tied = "2026-09-08.r-h-strafford-21-d", "2026-09-08.r-h-merrimack-2-r"
    find = {"?q=Straf+21": [straf], "?q=strafford%2021": [straf], "?q=Strafford+District+21": [straf],
            "?q=SD+4": [sen], "?q=senate+4": [sen], "?q=dover+2": [straf], "?q=dover+ward+1": [sen, straf],
            "?q=oneil": [sen], "?q=O%27Neil": [sen], "?q=lee": [sen, straf], "?q=ann+oneil&election=all": [sen, old],
            "?q=cacr": ["2026-11-03.q-1"], "?q=strafford": [straf], "?q=bow+straf": [], "?q=dover+3": [],
            "?election=all&q=straf+21": [straf, old, prim], "?election=2020": [old, bow],
            "?election=2026-primary": [prim, tied], "?election=2026-primary&q=straf+21": [prim], "?election=2026-primary&q=republican": [tied],
            "?election=all&type=D": [prim], "?election=all&type=general&q=bow": [merr, bow], "?election=2026-primary&incumbent=lost": [prim],
            "?election=2026-primary&incumbent=renamed": [prim], "?election=2026-primary&incumbent=none": [],
            "?election=all&q=merrimack+21": [bow], "?election=2020&incumbent=lost": [bow], "?election=2020&incumbent=none": [old]}
    cases = ["", "?election=all", "?office=house", "?office=house&margin=u5", "?incumbent=lost", "?incumbent=none", "?sort=close", "?sort=wide",
             "?office=nonsense&election=1812&sort=x", "?q=%3Cimg+src%3Dx%3E", *find]
    got = _card_search("elections", _ES_FIX, cases, ["office", "senate"], "straf 21", straf,
                       {"r-h-strafford-21": '<ul class="er-rows er-ckcol">THE PAGE\u2019S CARD</ul>'})
    if got is None:
        return "skip", "node is not installed"
    c, bad = got["cases"], []
    for q, want in find.items():
        if _cards_named(c[q]) != want:
            bad.append(f"{q} finds {_cards_named(c[q])}, not {want}")
    if "races and 1 ballot question in the 2026 general election" not in c[""]["count"] or \
            _cards_named(c[""]) != [sen, straf, merr, "2026-11-03.q-1"]:
        bad.append(f"the page opens on {c['']['count']!r}, {_cards_named(c[''])}")
    if "finds 2 in other elections" not in c["?q=Straf+21"]["list"]:
        bad.append("a district's race of 2020 and its primary are not offered beside 2026's")
    # Every word of the side and of the pickers, which name a party, a result and a chamber.
    words = {"office": {"senate": "State Senate", "house": "State House", "question": "Ballot question"},
             "margin": {"u5": "Under 5 points", "5-10": "5 to 10 points", "10-20": "10 to 20 points",
                        "20": "20 points or more", "unopposed": "Unopposed"},
             "party": {"R": "Republican", "D": "Democrat"},
             "incumbent": {"won": "Re-elected", "lost": "Lost"},
             "county": {"Merrimack": "Merrimack", "Strafford": "Strafford"}}
    if _side_words(c["?office=house"]) != words:
        bad.append(f"the filters read {_side_words(c['?office=house'])}")
    if re.findall(r'<option value="([^"]*)"[^>]*>([^<]*)<', c[""]["pick"]) != [
            ("2026", "2026 General"), ("2020", "2020 General"), ("2026-primary", "2026 Primary"), ("all", "All Elections")]:
        bad.append(f"the elections to pick are {c['']['pick']}")
    f = c["?office=house&margin=u5"]
    if _cards_named(f) != [straf, merr] or _side_counts(f, "office") != {"senate": 0, "house": 2, "question": 0} or \
            _side_counts(f, "margin") != {"u5": 2, "5-10": 0, "10-20": 0, "20": 0, "unopposed": 0} or \
            f["bar"].count('class="pill fpill"') != 2 or "2 races of 4 in the 2026 general election" != f["count"]:
        bad.append(f"House and under 5 points: {f['count']!r}, {_cards_named(f)}, {_side_counts(f, 'office')}")
    if _cards_named(c["?incumbent=lost"]) != [straf] or _cards_named(c["?incumbent=none"]) != []:
        bad.append(f"incumbents: lost {_cards_named(c['?incumbent=lost'])}, none {_cards_named(c['?incumbent=none'])}")
    if _cards_named(c["?sort=close"])[:3] != [merr, straf, sen] or _cards_named(c["?sort=wide"])[:3] != [sen, straf, merr]:
        bad.append(f"by margin: {_cards_named(c['?sort=close'])}, {_cards_named(c['?sort=wide'])}")
    if _cards_named(c["?office=nonsense&election=1812&sort=x"]) != _cards_named(c[""]):
        bad.append("an address of nothing on file is not read as the page's own")
    if "<img" in c["?q=%3Cimg+src%3Dx%3E"]["list"] or "<Wade>" in c[""]["list"] or "Cy &lt;Wade&gt;" not in c[""]["list"]:
        bad.append("typed words or a name reach the page unescaped")
    card = {i: re.search(re.escape(f'data-id="{i}"') + r".*?</article>", c["?election=all&q=straf+21"]["list"]
                         if i == old else c["?election=2020"]["list"] if i == bow else c[""]["list"], re.S).group(0)
            for i in (straf, sen, merr, old, bow, "2026-11-03.q-1")}
    if card[straf].count("cs-h") != 2 or "Last seat won by 1 vote<" not in card[straf] or "Flo Hill" in card[straf] or \
            card[straf].count('title="Elected"') != 2 or \
            [re.findall(r"cs-who.*?>([A-Z][a-z]+ [^<]*?) ?<", x) for x in re.split("Not elected", card[straf])] != [
                ["Cy &lt;Wade&gt;", "Di Fox"], ["Ed Roy"]] or \
            [w for w in re.findall(r'<p class="cs-h">(.*?)</p>', card[straf])] != ["Elected", "Not elected"] or "Dover Ward 1, Dover Ward 2, Lee \u00b7 2 seats" not in card[straf]:
        bad.append(f"the race for two seats: {card[straf][:900]}")
    if "Won by 100 votes" not in card[sen] or "Not elected" in card[sen] or '<b>550</b>' not in card[sen] or \
            'href="legislator/ann-oneil-sd-4"' not in card[sen] or card[sen].count('class="er-inc"') != 1:
        bad.append(f"the race for one seat: {card[sen][:900]}")
    if 'title="Elected"' in card[merr] or "Not elected" in card[merr] or "Result not final" not in card[merr] or \
            card[merr].count(">Tied<") != 3:
        bad.append(f"the tie: {card[merr][:900]}")
    if "Won by 20 votes" not in card[bow] or "Recounted" not in card[bow] or "Kit Low" not in card[bow] or \
            "Lou May" in card[bow] or "Bow, Hooksett, Dunbarton and 2 more \u00b7 1 seat" not in card[bow] or \
            "Recounted" in card[sen] or "write-in" not in card[bow] or "District lines" in card[bow]:
        bad.append(f"a recounted race, a member running as a write-in: {card[bow][:1200]}")
    q1 = card["2026-11-03.q-1"]
    if "Statewide" not in q1 or "seat" in q1 or "Elected" in q1 or "votes<" in q1 or "Counties and what it needed" not in q1:
        bad.append(f"the ballot question: {q1[:900]}")
    if re.findall(r'<option value="(\w+)"[^>]*>([^<]*)<', c[""]["sorts"]) != [
            ("best", "Best match"), ("district", "District order"), ("close", "Smallest margin first"),
            ("wide", "Largest margin first")]:
        bad.append(f"the sorts to pick are {c['']['sorts']}")
    if "District lines of 2012" not in card[old] or "District lines" in card[straf]:
        bad.append("a number of older lines is not marked beside today's")
    if "Not on file for 2020: the State Senate results" not in c["?election=2020"]["list"] or \
            "The State House files of 2020 print most candidates\u2019 surnames only" not in c["?election=2020"]["list"] or \
            "Not on file" in c[""]["list"]:
        bad.append("what is not on file for 2020 is not said with 2020's races, or is said with 2026's")
    # A STATE PRIMARY: nominated, never elected; which party's, on every card and in the side; the
    # file's notes folded over the list; nobody marked in a tie; no party's letter in its margin.
    p, both = c["?election=2026-primary"], c["?election=all"]
    pc = {i: re.search(re.escape(f'data-id="{i}"') + r".*?</article>", p["list"], re.S).group(0) for i in (prim, tied)}
    if p["count"] != "2 races in the 2026 state primary" or both["count"] != \
            "7 races and 1 ballot question in 2 general elections and 1 state primary":
        bad.append(f"the primary's count: {p['count']!r}; every election's: {both['count']!r}")
    if ">Democratic primary</span>Sep 8, 2026" not in pc[prim] or pc[prim].count('title="Nominated"') != 2 or "lected" in p["list"] or \
            re.findall(r'<p class="cs-h">(.*?)</p>', pc[prim]) != ["Nominated", "Not nominated"] or \
            "Last nomination won by 3 votes" not in pc[prim] or ">Republican primary<" not in pc[tied]:
        bad.append(f"a primary for two seats: {pc[prim][:1200]}")
    if 'title="Nominated"' in pc[tied] or "Not nominated" in pc[tied] or "Tied for the last nomination" not in pc[tied] or \
            "last seat" in pc[tied]:
        bad.append(f"a primary tied: {pc[tied][:900]}")
    side = _side_words(p)
    if side.get("type") != {"D": "Democratic primary", "R": "Republican primary"} or "party" in side or "type" in _side_words(c[""]) or \
            side["incumbent"] != {"renamed": "Nominated again", "lost": "Lost"} or "question" in side["office"] or \
            _side_words(both)["type"] != {"general": "General election", "D": "Democratic primary", "R": "Republican primary"}:
        bad.append(f"a primary's filters read {side}; the general's {_side_words(c[''])}")
    if '<summary>Not every 2026 race is shown' not in p["list"] or "How &lt;nominees&gt; are read." not in p["list"] or \
            "Not shown: Bow." in both["list"] or "pick a primary" not in both["list"] or "cs-fold" in c[""]["list"]:
        bad.append("what of a primary is not shown is not said over its races, or is said with another election's")
    if ">General election</span>Nov 3, 2026" not in both["list"] or "er-kind" in c[""]["list"]:
        bad.append("among every election a card does not say which kind it is")
    t = got["ticked"]
    if _cards_named(t) != [sen] or not str(t["wrote"]).endswith("?office=senate") or \
            not re.search(r'data-cf="office" value="senate" checked', t["side"]) or _cards_named(got["cleared"]) != _cards_named(c[""]):
        bad.append(f"a box ticked: {_cards_named(t)}, {t['wrote']}")
    if _cards_named(got["typed"]) != [straf] or not str(got["typed"]["wrote"]).endswith("?q=straf+21"):
        bad.append(f"words typed: {_cards_named(got['typed'])}, {got['typed']['wrote']}")
    o = got["opened"]["list"]
    if 'href="elections/?election=2026-primary&amp;q=Strafford%20District%2021">2026 Democratic primary</a> Cy Wade, Ed Roy \u00b7 +0.5' not in o:
        bad.append(f"a card opened does not lead to the district's primaries: {o[-900:]}")
    if "THE PAGE\u2019S CARD" not in o or 'aria-expanded="true"' not in o or \
            'href="elections/2020-11-03-general#r-h-strafford-21">2020</a> Oneil (D) \u00b7 Unopposed' not in o or \
            "On the district lines drawn in 2012" not in o or "merrimack-21" in o or got["asked"].count(got["asked"][-1]) != 1:
        bad.append(f"a card opened: {o[-1500:]}")
    assert not bad, "; ".join(bad[:5])
    return "ok", (f"{len(find)} searches, the filters counted together and kept in the address, a tie and a result "
                  "not final naming nobody, 2020's gaps said, a card opened on the page's own")


# Three members: one serving now who sat before, one of both chambers, one with a term no source seats.
_MS_FIX = {
    "terms": ["2027-2028", "2025-2026", "2023-2024", "2021-2022", "2011-2012", "1997-1998"], "whole": "1999-2000",
    "abbr": {"Merrimack": "Merr", "Strafford": "Straf"}, "lines": [[2023, "2022"], [2013, "2012"], [0, ""]],
    "members": [
        {"u": "ann-ash-merr-12", "n": "Rep. Ann Ash", "s": "ash, ann", "p": "D", "v": 1200, "b": 1,
         "t": [[0, "H", "Merr 12"], [1, "H", "Merr 12"], [3, "H", "Merr 2"]], "y": [["H", [[2021, 2022], [2025, 2026]]]]},
        {"u": "bo-ashe-sd-4", "n": "Sen. Bo Ashe", "s": "ashe, bo", "p": "R", "v": 9, "b": 2, "f": 1,
         "t": [[4, "S", "SD4"], [5, "H", "Merr 12"]], "y": [["H", [[1997, 1998]]], ["S", [[2011, 2012]]]]},
        {"u": "cy-ann-straf-1", "n": "Rep. Cy Ann", "s": "ann, cy", "p": "R", "v": 5, "b": 0, "f": 1,
         "t": [[2, "H", ""], [3, "H", "Merr 12"]], "y": [["H", [[2021, 2024]]]]}]}


@check("frontend", "the search of all members lists a seat's holders newest first under the district lines each sat "
                   "on, a seat only where one is on record, and says who is not there")
def _member_search_works():
    """card-search.js (KINDS.members, the owner's approval of 26 December 2026) over three planted
    members. Held: a seat typed or ticked lists everyone on record at it, under the lines of each
    term, newest first, with the years they held it and not their last seat; a term picked lists
    who sat in it, each at that term's seat, "Seat not on record" where no source gives it; the
    chambers apart, a member of both under each; "Former" on a member not serving now, "since" for
    one who is; a surname before a first name; and before 1999, or for a seat, that the list is not
    everyone."""
    ann, bo, cy = "ann-ash-merr-12", "bo-ashe-sd-4", "cy-ann-straf-1"
    find = {"": [bo, ann, bo, cy], "?q=merr+12": [ann, cy, bo], "?seat=Merr+12": [ann, cy, bo], "?q=Merr+12&term=2021-2022": [cy],
            "?q=SD4": [bo], "?q=ash": [bo, ann, bo], "?q=ann": [cy, ann], "?term=2023-2024": [cy], "?status=now": [ann],
            "?chamber=H&party=R": [bo, cy], "?county=Merrimack&term=2011-2012": [], "?sort=recent": [bo, ann, cy, bo]}
    got = _card_search("members", _MS_FIX, list(find) + ["?term=1997-1998", "?term=2011-2012"], ["status", "now"], "ann ash", ann)
    if got is None:
        return "skip", "node is not installed"
    c, bad = got["cases"], []
    for q, want in find.items():
        if _cards_named(c[q]) != want:
            bad.append(f"{q!r} lists {_cards_named(c[q])}, not {want}")
    heads = lambda q: re.findall(r'<h2 class="cs-g">(.*?) <span>', c[q]["list"])           # noqa: E731
    if heads("?q=merr+12") != ["Merr 12, district lines of 2022", "Merr 12, district lines of 2012",
                               "Merr 12, district lines before 2012"] or heads("?seat=Merr+12") != heads("?q=merr+12"):
        bad.append(f"Merr 12's holders are under {heads('?q=merr+12')}")
    seats = lambda q: re.findall(r'<span class="cs-seat">(.*?)</span>', c[q]["list"])           # noqa: E731
    if seats("?q=merr+12") != ["2025\u20132028", "2021\u20132022", "1997\u20131998"]:
        bad.append(f"the years at Merr 12 are {seats('?q=merr+12')}")
    if seats("?term=2023-2024") != ["Seat not on record"] or seats("") != ["Last seat SD4", "Merr 12", "Last seat SD4"]:
        bad.append(f"the seats: {seats('?term=2023-2024')}, {seats('')}")
    page = c[""]["list"]
    if _side_words(c["?status=now"]) != {
            "status": {"now": "Serving now", "former": "Former"}, "chamber": {"S": "Senate", "H": "House"},
            "party": {"R": "Republican", "D": "Democrat"}, "county": {"Merrimack": "Merrimack"},
            "seat": {"Merr 12": "Merr 12", "Merr 2": "Merr 2"}}:
        bad.append(f"the filters read {_side_words(c['?status=now'])}")
    if "<span>Party (latest on record)</span>" not in c["?term=2011-2012"]["side"]:
        bad.append("an earlier term's members are counted by party with no word that it is their latest")
    if heads("") != ["Senate", "House of Representatives"] or "Former Sen. Bo Ashe" not in page or "Former Rep. Ann" in page or \
            "House 2021\u20132022 and since 2025" not in page or "House 1997\u20131998 \u00b7 Senate 2011\u20132012" not in page:
        bad.append(f"the list as it opens: {re.sub('<[^>]+>', ' ', page)[:700]}")
    if c[""]["count"] != "3 members on record since 1997" or c["?term=2023-2024"]["count"] != "1 member in the 2023\u20132024 term":
        bad.append(f"the counts: {c['']['count']!r}, {c['?term=2023-2024']['count']!r}")
    if "earlier holders are not all here" not in c["?q=merr+12"]["list"] or "cs-note" in page or \
            "not everyone who sat in the term" not in c["?term=1997-1998"]["list"]:
        bad.append("who is not in the list is not said, or is said where nobody is missing")
    o = got["opened"]["list"]
    if "<td>2025\u20132026</td><td>House</td><td>Merr 12</td><td>2022</td>" not in o or "1,200 recorded votes and 1 sponsored bill." not in o:
        bad.append(f"a member's card opened: {o[-900:]}")
    assert not bad, "; ".join(bad[:5])
    return "ok", f"{len(find)} searches; Merr 12's three holders under three sets of lines, each with the years there"


@check("frontend", "a member's terms in the search of all members carry the seat a source on hand gives for that "
                   "term, in the order the sources stand, and \"\" where none does",
       needs=("build_member_search",))
def _member_search_seats(BMS):
    """build_member_search.member_row on planted records: the documents' seat over the general
    election's, the Manual's for 1989-1998, the roster's for the term in session, a joined page's
    second number, never the last seat beside an earlier term, and two sources that differ said."""
    every = ["2027-2028", "2025-2026", "2023-2024", "2021-2022", "1997-1998"]
    floor = {"2023-2024": {"7": "Rep. Ann Doe (D - Merr 9)"}, "2021-2022": {"8": "Sen. Ann Doe (D - SD10)", "7": "Rep. Ann Doe (D)"}}
    m = {"id": "7", "member_ids": ["7", "8"], "chamber": "H", "slug": "ann-doe-merr-3", "display_plain": "Rep. Ann Doe",
         "sort": "doe, ann", "party": "Democrat", "district_label": "Merr 3", "n_votes": 4}
    rec = {"elections": [{"d": "2024-11-05", "k": "H|Merrimack|3", "r": "won"}, {"d": "2022-11-08", "k": "H|Merrimack|8", "r": "won"},
                         {"d": "2020-11-03", "k": "H|Merrimack|30", "r": "lost"}, {"d": "2024-06-04", "k": "S|4", "r": "won", "st": "primary"}]}
    years = [{"chamber": "H", "spans": [[1997, 1998], [2023, 2026]]}, {"chamber": "S", "spans": [[2021, 2022]]}]
    said = []
    row = BMS.member_row(m, rec, years, "2027-2028", every, floor, {"7": {"1997-1998": ["H", "Merr 21"]}}, said)
    want = [[0, "H", "Merr 3"], [1, "H", "Merr 3"], [2, "H", "Merr 9"], [3, "S", "SD10"], [4, "H", "Merr 21"]]
    assert row["t"] == want and "f" not in row, f"the terms {row['t']}, not {want}"
    assert len(said) == 1 and "2023-2024" in said[0] and "Merr 9 (record), Merr 8 (won)" in said[0], said
    gone = BMS.member_row(m, {}, years, "", every, {}, {}, [])
    assert gone["f"] == 1 and [s for _t, _c, s in gone["t"]] == ["", "", "", ""], (
        f"with no source for a term a former member's seats read {gone['t']}")
    return "ok", "four sources in their order, a second number read, a primary and a loss not, no seat guessed"


@check("frontend", "a search's list of cards runs on as its end is reached, twenty-five at a time, counted by its "
                   "group, each card once and in order, and the button under it does the same")
def _card_list_runs_on():
    """card-search.js over sixty planted members, thirty of the Senate (the owner, 26 December 2026:
    "remove the show all 24 senators and show more ... and instead have it extend on scrolling down
    like the bill search does"). Held: twenty-five cards first and twenty-five more each time the
    line after the last comes into sight, never while it is not; both chambers' headings once, each
    over its first card; the line counts the group it has reached; at the end no line is left and
    nothing watches; the button lays the same next cards; nothing on the page offers to show all."""
    data = {**_MS_FIX, "members": [
        {"u": f"m{i:02}", "n": f"Rep. Al B{i:02}", "s": f"b{i:02}, al", "p": "D", "v": 1, "b": 0,
         "t": [[0, "S", f"SD{i + 1}"] if i < 30 else [0, "H", "Merr 12"]], "y": [["S" if i < 30 else "H", [[2025, 2026]]]]}
        for i in range(60)]}
    got = _card_search("members", data, [""], ["status", "now"], "al", "m00", scroll="")
    if got is None:
        return "skip", "node is not installed"
    want, lists = [f"m{i:02}" for i in range(60)], [_cards_named(x) for x in got["scrolled"]]
    assert lists == [want[:25], want[:50], want], f"the list as its end is reached: {[len(x) for x in lists]} cards"
    said = [re.findall(r'id="csend">(.*?) \u2014', x["list"]) for x in got["scrolled"]]
    assert said == [["Showing 25 of 30 in the Senate"], ["Showing 20 of 30 in the House of Representatives"], []], (
        f"the line under the list: {said}")
    heads = [re.findall(r'<h2 class="cs-g">(.*?) <span>(\d+)</span></h2><article class="card[^>]* data-id="(\w+)"', x["list"])
             for x in got["scrolled"]]
    both = [("Senate", "30", "m00"), ("House of Representatives", "30", "m30")]
    assert heads == [both[:1], both, both], f"the headings: {heads}"
    assert _cards_named(got["pressed"]) == want[:50], "the button under the list does not lay the next cards"
    assert not any("how all" in x["list"] for x in got["scrolled"]), "the list still offers to show all of a group"
    # At the page's foot the browser holds the footer in sight, and the whole list would load.
    assert re.search(r"body\{overflow-anchor:none\}", _source("src/pages/card-search.css")), (
        "the foot of the page is held in sight as cards come in above it")
    return "ok", "60 members, 25 at a time, two headings, counted by chamber; the button the same"


@check("data", "every member with a page is in the search of all members, with their page's years, and every seat "
               "it gives a term is the one the record names", needs=("build_member_search", "build_legislator_pages"))
def _member_search_built(BMS, BLP):
    """site/directory/members.json, where a build has written it: a card for every sitting and former
    member's page and no other; each seat of a 1999-or-later term the floor record names, for that
    member, that term and that chamber, is on the card as it is printed there; and the terms are
    those of the page's own "On Record" years, with the term in session for a member serving now."""
    p = Path("site") / BMS.DATA
    if not (p.is_file() and BMS.FLOOR.is_file()):
        return "skip", "no site/directory/members.json here: no build has drawn the search of all members"
    doc = json.loads(p.read_text(encoding="utf-8"))
    rows, every = {r["u"]: r for r in doc["members"]}, doc["terms"]
    now, former = BMS.people(Path("site"))
    slugs = [m["slug"] for m in now + former]
    assert sorted(slugs) == sorted(rows) and len(set(slugs)) == len(slugs), "the cards are not the members' pages, one each"
    assert {m["slug"] for m in former} == {u for u, r in rows.items() if r.get("f")}, "Former is on the wrong members"
    floor, n, bad = json.loads(BMS.FLOOR.read_text(encoding="utf-8")).get("seats") or {}, 0, []
    of = {str(i): m["slug"] for m in now + former for i in [m["id"], *(m.get("member_ids") or [])]}
    session = BMS.in_session(Path("site"))
    for t, seats in floor.items():
        for i, label in seats.items():
            seat = BMS.seat_of_label(label)
            if not seat or i not in of or t == session or t not in every:
                continue
            got = [s for k, ch, s in rows[of[i]]["t"] if every[k] == t and ch == seat[0]]
            n += 1
            if got != [seat[1]]:
                bad.append(f"{label} of {t}: the card has {got}")
    for m in now + former:
        want = {(t, c["chamber"]) for c in BLP.record_years(Path("site"), m) for t in BMS.terms_of(c["spans"], every)}
        want |= {(session, m["chamber"])} if not rows[m["slug"]].get("f") else set()
        if {(every[k], ch) for k, ch, _s in rows[m["slug"]]["t"]} != want:
            bad.append(f"{m['slug']}: the terms are not the page's years")
    assert not bad, f"{len(bad)}: " + "; ".join(bad[:5])
    return "ok", f"{len(rows):,} members ({len(now)} serving now); {n:,} seats the record's own, and every member's terms their page's"


def _seats_not_won(cards, every, abbr, results):
    """(the seats a member won, [the seats shown that they did not win while they won another]), of the
    search's cards against {term: the results' races}. A race not on file says nothing; nor does a
    member who won none (a special election's), or whose surname's race is another member's: shown with
    it (in 2020 "Boyd" of Merrimack 24 was not the Bill Boyd of 2021's special), or one of two."""
    letters = lambda s: re.sub("[^a-z ]", "", unicodedata.normalize("NFKD", str(s)).lower().replace("-", " ")).split()
    n, bad = 0, []
    won, by_name = defaultdict(dict), defaultdict(lambda: defaultdict(list))
    for t, races in results.items():
        for key, race in races.items():
            k = key.split("|")
            seat = f"SD{k[1]}" if k[0] == "S" else f"{abbr[k[1]]} {k[2]}"
            top = sorted(race["candidates"], key=lambda c: -c["votes"])
            least = top[min(race["seats"], len(top)) - 1]["votes"] if top else 0
            won[t][seat] = []
            for c in top:
                words = [w for w in letters(c["name"].split(",")[0] if "," in c["name"] else c["name"])
                         if w not in ("jr", "sr", "ii", "iii", "iv")]
                if words and c["votes"] >= least:
                    won[t][seat].append(words[-1])
                    by_name[t][words[-1]].append((seat, words[0][:1] if len(words) > 1 else ""))
    surname = lambda m: (letters(m["s"].split(",")[0]) or [""])[-1]
    shown = {(every[k], seat, surname(m)) for m in cards for k, _ch, seat in m["t"]}
    for m in cards:
        last, first = surname(m), (letters((m["s"].split(",") + [""])[1]) or [""])[0][:1]
        for k, _ch, seat in m["t"]:
            t = every[k]
            if seat not in won.get(t, {}):
                continue
            if last in won[t][seat]:
                n += 1
                continue
            theirs = [s for s, f in by_name[t].get(last, []) if (not f or f == first) and (t, s, last) not in shown]
            if len(theirs) == 1:
                bad.append(f"{m['n']}, {t}: shown at {seat}, won {theirs[0]}")
    return n, bad


@check("data", "every seat a member is shown with since 2017 is one they won, wherever the state's results have them "
               "winning a race of that term", needs=("build_member_search",))
def _seats_shown_were_won(BMS):
    """site/directory/members.json against collected/election_<year>.json (_seats_not_won). The General
    Court's Legislators table gives a member who has left the seat they last ran for, won or not; the
    site says the seat their term's bills print, and that table's only where no bill of the term
    does. On 28 December 2026 2,405 seats agreed and one did not, wrong so for months: John Klose,
    who won Merrimack 21 three times, read Merrimack 14, a seat drawn after they left. Against
    the record, so on the night it warns (RECORD_CHECKS): the answer is an entry of
    corrections/member_corrections.json, with the race."""
    race = lambda seats, *cands: {"seats": seats, "candidates": [{"name": n, "votes": v} for n, v in cands]}
    card = lambda n, s, seat: {"n": n, "s": s, "t": [[0, "H", seat]]}
    made = {"2021-2022": {"H|Merrimack|21": race(2, ("Birch", 90), ("Ash", 80), ("Cedar", 10)),
                          "H|Merrimack|14": race(1, ("Dan Elm", 70)), "S|5": race(1, ("Eve Fir", 60)),
                          "H|Merrimack|3": race(1, ("Gus Gum", 50)), "H|Merrimack|4": race(1, ("Hal Gum", 50))}}
    n, bad = _seats_not_won([card("Ann Ash", "ash, ann", "Merr 14"), card("Bo Birch", "birch, bo", "Merr 21"),
                             card("Ida Fir", "fir, ida", "Merr 14"), card("Cy Cedar", "cedar, cy", "Merr 14"),
                             card("Jo Gum", "gum, jo", "Merr 14"), card("Kit Elm", "elm, kit", "Merr 99"),
                             card("Lu Birch", "birch, lu", "Merr 3")],
                            ["2021-2022"], {"Merrimack": "Merr"}, made)
    assert (n, bad) == (1, ["Ann Ash, 2021-2022: shown at Merr 14, won Merr 21"]), (
        f"the made-up seats: {n} won, {bad}")
    p = Path("site") / BMS.DATA
    files = {int(f.stem[-4:]): f for f in Path("collected").glob("election_[0-9][0-9][0-9][0-9].json")}
    if not p.is_file() or not files:
        return "skip", "the made-up seats are read right; no built search of all members, or no results, here"
    doc = json.loads(p.read_text(encoding="utf-8"))
    results = {f"{y + 1}-{y + 2}": json.loads(f.read_text(encoding="utf-8"))["races"] for y, f in sorted(files.items())}
    n, bad = _seats_not_won(doc["members"], doc["terms"], doc["abbr"], results)
    assert n > 1000, f"only {n} seats were matched with a race won, so nothing was compared"
    if bad:
        raise RecordFinding(f"{len(bad)} seat(s) shown that the member did not win: " + "; ".join(bad[:6]))
    return "ok", f"{n:,} seats of {len(results)} terms are ones the member won"


@check("build", "the elections page lists no Notes on the Files: the reader's notes stay in the collected "
                "file, and a printed total that leaves out a town is still said on its race's card",
       needs=("build_elections", "build_members_elect"))
def _elections_no_file_notes(BE, BME):
    """The owner, 24 November 2026: "You can remove the Notes on the Files
    section for the elections page which details minutia of spreadsheet data
    that readers don't need to know." build_elections.page_body over a
    made-up election whose results carry two of the reader's notes -- a
    printed total that leaves out a town (TOTALS_NOTE) and one of another
    kind -- draws no "Notes on the Files", no list of notes and not the
    other note's words, and still puts the printed total beside the towns'
    sum on the race's card; and app.css styles no .er-notes. The notes stay
    in collected/election_<year>.json, which no builder writes."""
    other = ("2018-ge-house-belknap.xls, sheet 'belknap', row 7: a candidate is listed twice; the "
             "second row is the one read")
    total = ("2018-ge-house-belknap.xls, sheet 'belknap', row 9: the file's Totals cell is =SUM(B5:B7), "
             "which leaves out Alpha; read as the towns add up: Gray's column, 150, where the Totals say 120")
    assert BE.TOTALS_NOTE.match(total) and not BE.TOTALS_NOTE.match(other), "the made-up notes are not one of each"
    cands = [{"name": "Gray", "party": "r", "votes": 150, "write_in": False, "elected": True},
             {"name": "Hale", "party": "d", "votes": 100, "write_in": False, "elected": False}]
    res = {"election": "2018-11-06", "term": "2019-2020", "_notes": [other, total],
           "_source": [{"file": "records/sources/2018-ge-house-belknap.xls"}],
           "races": {"H|Belknap|1": {"seats": 1, "floterial": False, "towns": ["Alpha"], "scatter": 0,
                                     "candidates": cands}}}
    hand = {"matches": {}, "not_final": {}, "held": {}, "party": {}, "recount_deadline": None}
    decided, rep = BME.members_elect(res, [], [], None, hand, "2026-11-10", settled=True)
    body = BE.page_body("2018-11-06", res, decided, rep, hand, Path("site"), [], True)
    assert "Notes on the Files" not in body and "er-notes" not in body and "listed twice" not in body, (
        "the elections page still lists the reader's notes on the files")
    assert "prints 120 as Gray" in body and "add up to 150" in body and "leaves out Alpha" in body, (
        "the race's card no longer says its printed total leaves out a town")
    assert not re.search(r"\.er-notes\b", _source("src/pages/app.css")), "app.css still styles .er-notes"
    return "ok", ("no Notes on the Files on an election whose results carry a note of each kind; the "
                  "printed total that leaves out a town still said on its card; app.css styles no .er-notes")


# THE MARGIN, DEFINED ONCE (the elections display design of 19 November 2026, section 2,
# approved in full that day; src/pages/election_margin.py). The rule on made-up races, every
# status and every form of label, and then every race on file worked out again here, by a
# second hand, and held to the design's own measure.

def _mg_race(seats, *cands, scatter=0):
    """A made-up race: each candidate (name, party, votes[, write_in])."""
    return {"seats": seats, "scatter": scatter, "candidates": [
        {"name": c[0], "party": c[1], "votes": c[2], "write_in": bool(c[3:] and c[3]), "elected": None}
        for c in cands]}


@check("build", "the margin is one rule: the two-way lead of the last winner over the first out, to "
       "one decimal rounded half up, labelled with the last winner's printed letters, \"over\" a party "
       "only where both are of it, Unopposed, Tied, none with no seat count, and a primary's with no "
       "letter", needs=("election_margin", "entities"))
def _margin_rule(EM, EN):
    """reports/elections2-design/proposal.md section 2, decisions 1-7. Each status and label
    form on a made-up race whose answer is worked out by hand here: Cheshire 9 of 2024 (one seat,
    1,524 to 1,485: R+1.3, 20 votes to change it) and Cheshire 10 (two seats, the last winner and
    the first out both Republicans: R+0.7 over R, 17), a cross-nomination (I/D+4.0), the half
    that rounds up (R+0.1, not R+0.0), an edge (4.96 is labelled 5.0 and is in 5 to 10), a named
    write-in first out (the margin stands), two of two parties tied for the first place out (no
    "over"), Unopposed with scattered write-ins, Tied, no seat count, a primary (+9.7, no letter,
    no "over"), and the ids: the results file's own, else the model's."""
    cid = "2024-11-05.general.house.cheshire-9"
    m = EM.margin(_mg_race(1, ("Daniel Adams Eaton", "d", 1485), ("Rich Nalevanko", "r", 1524)), cid)
    assert (m["status"], m["gap"], m["points"], m["label"], m["over"], EM.words(m), EM.flip(m),
            EM.band(m)) == ("contested", 39, 1.3, "R+1.3", None, "R+1.3", 20, "u5"), f"Cheshire 9: {m}"
    assert (m["last"], m["first_out"]) == (cid + ".rich-nalevanko-r", cid + ".daniel-adams-eaton-d"), (
        f"Cheshire 9's ids: {m['last']}, {m['first_out']}")
    assert set(m) == {"status", "last", "first_out", "gap", "points", "label", "over"}, sorted(m)
    m = EM.margin(_mg_race(2, ("Barry Faulkner", "d", 2250), ("Sly Karasinski", "r", 2220),
                           ("Daniel LeClair", "r", 2187), ("Alan Gross", "d", 1921)), "c")
    assert (m["gap"], m["label"], m["over"], EM.words(m), EM.flip(m), m["last"]) == (
        33, "R+0.7", "R", "R+0.7 over R", 17, "c.sly-karasinski-r"), f"Cheshire 10: {m}"
    m = EM.margin(_mg_race(1, ("A", "i/d", 520), ("B", "d", 480)), "c")
    assert (m["label"], m["over"]) == ("I/D+4.0", None), f"a cross-nomination: {m}"
    m = EM.margin(_mg_race(1, ("A", "r", 2001), ("B", "d", 1999)), "c")
    assert m["label"] == "R+0.1" and m["points"] == 0.1, f"0.05 exactly rounds half up: {m}"
    m = EM.margin(_mg_race(1, ("A", "d", 26240), ("B", "r", 23760)), "c")
    assert (m["label"], EM.band(m)) == ("D+5.0", "5-10"), f"4.96 is labelled 5.0 and banded so: {m}"
    m = EM.margin(_mg_race(1, ("A", "r", 900), ("Kathy DesRoches", "", 100, True)), "c")
    assert (m["status"], m["label"], m["first_out"]) == ("contested", "R+80.0", "c.kathy-desroches"), (
        f"a named write-in first out keeps the margin: {m}")
    m = EM.margin(_mg_race(3, ("A", "d", 1788), ("B", "d", 1751), ("C", "r", 1603), ("D", "r", 1542),
                           ("E", "d", 1542), ("F", "r", 1460)), "c")
    assert (m["gap"], m["over"]) == (61, None), f"two of two parties tied for the first out: {m}"
    m = EM.margin(_mg_race(3, ("A", "d", 1788), ("B", "d", 1751), ("C", "r", 1603), ("D", "r", 1542),
                           ("E", "r", 1542)), "c")
    assert m["over"] == "R", f"two Republicans tied for the first out: {m}"
    for seats, cands in ((1, [("Dylan Germana", "d", 1639)]), (2, [("A", "r", 9), ("B", "d", 8)]),
                         (1, [])):
        m = EM.margin(_mg_race(seats, *cands, scatter=12), "c")
        assert (m["status"], m["label"], m["points"], m["gap"], m["first_out"], EM.band(m),
                EM.flip(m)) == ("unopposed", "Unopposed", None, None, None, "unopposed", None), (
            f"{len(cands)} candidate(s) for {seats} seat(s), 12 scattered: {m}")
    m = EM.margin(_mg_race(2, ("A", "r", 50), ("B", "d", 40), ("C", "r", 40)), "c")
    assert (m["status"], m["label"], m["gap"], m["points"], EM.band(m), EM.flip(m)) == (
        "tie", "Tied", 0, None, "u5", None), f"a tie for the last seat: {m}"
    for seats in (None, 0):
        m = EM.margin(_mg_race(seats, ("A", "r", 50), ("B", "d", 40)), "c")
        assert (m["status"], m["label"], EM.words(m), EM.band(m)) == ("no_seats", None, "", ""), (
            f"seats {seats!r}: {m}")
    pid = EM.results_contest("2024-09-10", "D|S|1", "primary")
    assert pid == "2024-09-10.primary-d.senate.1", f"a primary's contest: {pid}"
    m = EM.margin(_mg_race(1, ("A", "d", 5485), ("B", "d", 4515)), pid, primary=True)
    assert (m["label"], m["over"], EM.words(m)) == ("+9.7", None, "+9.7"), f"a primary: {m}"
    for word in ("nominat", "close", "safe", "competitive"):
        assert all(word not in str(v).lower() for v in m.values()), f"a margin says {word!r}"
    office = {"seats": 1, "candidates": [
        {"name": "Kelly Ayotte", "party": "r", "votes": 436122, "id": "x.kelly-ayotte-r"},
        {"name": "Joyce Craig", "party": "d", "votes": 360149, "id": "x.joyce-craig-d"}]}
    m = EM.margin(office, "ignored")
    assert (m["last"], m["first_out"], m["label"]) == ("x.kelly-ayotte-r", "x.joyce-craig-d", "R+9.5"), (
        f"an office's file gives its own ids: {m}")
    assert EM.results_contest("2024-11-05", "H|Cheshire|9") == EN.contest_id(
        "2024-11-05", "general", "house", "cheshire-9") and EM.results_contest(
        "2024-11-05", "S|5") == "2024-11-05.general.senate.5", "the House and Senate contests' ids"
    keys = [EM.order_key(EM.margin(r, "c")) for r in (
        _mg_race(1, ("A", "r", 5)), _mg_race(1, ("A", "r", 60), ("B", "d", 40)),
        _mg_race(1, ("A", "r", 51), ("B", "d", 49)), _mg_race(1, ("A", "r", 5), ("B", "d", 5)),
        _mg_race(None, ("A", "r", 5)))]
    assert sorted(range(5), key=lambda i: keys[i]) == [3, 2, 1, 0, 4], (
        f"smallest margin first is the tie, then by points, then the unopposed, then no seat count: {keys}")
    return "ok", ("R+1.3 and its 20, R+0.7 over R and its 17, I/D+4.0, R+0.1 half up, 5.0 in 5 to 10, "
                  "a write-in first out, a tie for first out of two parties, Unopposed thrice, Tied, "
                  "no seat count twice, a primary's +9.7, the ids and the order, each as worked by hand")


@check("build", "a tie for the last seat is said only where the record shows one -- a seat count, and the "
       "count at the last seat shared -- by election_margin.tied, which every card and row asks: a race "
       "the results leave unmarked with no seat count (Strafford's commissioners of 2016-2022 as their files "
       "print them) says none, "
       "nor does an unmarked race that is not level, and 2022's Strafford 8, 970 to 970, keeps it",
       needs=("election_margin", "build_elections", "build_member_elections"))
def _tie_only_on_record(EM, BE, BMEL):
    """The owner's report of 27 November 2026, from the live site: Strafford County Commissioner
    cards of 2016-2022 on town pages said "Tied for the last seat" of every candidate, where
    nobody tied. The offices' results print no number of seats for those four races, so the
    reader kept the count and marked no one elected -- every "elected" null, which is also how
    a results file writes a tie -- and each card read the null. (Since 5 December 2026 the law
    gives them three seats, parse_sos_offices.AT_LARGE, and the files mark their winners;
    a race with no seat count stays a case the rule must hold.) Held here, with the real figures:

    - election_margin.tied: the 2022 commissioners (six candidates, no seat count) and the 2018
      (five) name nobody; 2022's Strafford 8, Walker and Grassie at 970 each for one seat, names
      both; of two seats with 50, 40 and 40 the two at 40 and not the winner; an unmarked race
      that is not level, an unopposed one and a contested one name nobody; and two level where
      the results mark one elected (a special election's page names its winner) name nobody;
    - a race card (build_elections.race_card, the elections page's and a member's tab's): the
      tie's two chips and no check mark; no chip on an unmarked race that is not level;
    - a row's result (build_member_elections.result_of): "tie" for the tie, and for an unmarked
      candidate in a race that is no tie neither "tie" nor "lost";
    - on the files, where collected/ has them: in every House, Senate and other office's race
      with a seat count, the candidates the results leave unmarked are exactly those tied() names,
      so no card of the elections pages moved; and every race with no seat count is unmarked
      throughout and names nobody. (_town_tie_only_on_record holds a town page's card.)"""
    def race(seats, *cands):
        return {"seats": seats, "floterial": False, "towns": ["Alpha"], "scatter": 0, "candidates": [
            {"name": n, "party": p, "votes": v, "write_in": False, "elected": e} for n, p, v, e in cands]}
    comm22 = race(None, ("Cullen", "r", 20710, None), ("Otterson", "r", 19533, None), ("DeLemus", "r", 21183, None),
                  ("Rollo", "d", 28832, None), ("Maglaras", "d", 29970, None), ("Watson", "d", 28569, None))
    comm18 = race(None, ("Lachance", "r", 20571, None), ("Mayberry", "r", 19254, None),
                  ("Maglaras", "d/r", 43543, None), ("Rollo", "d", 26730, None), ("Watson", "d", 26384, None))
    str8 = race(1, ("Walker", "r", 970, None), ("Grassie", "d", 970, None))
    unmarked = race(1, ("Ann Up", "d", 60, None), ("Bo Down", "r", 40, None))
    got = {
        "the 2022 commissioners": EM.tied(comm22), "the 2018 commissioners": EM.tied(comm18),
        "Strafford 8": EM.tied(str8),
        "two seats": EM.tied(race(2, ("A", "r", 50, True), ("B", "d", 40, None), ("C", "r", 40, None))),
        "unmarked, not level": EM.tied(unmarked),
        "unopposed": EM.tied(race(3, ("A", "d", 9, None), ("B", "d", 9, None), ("C", "d", 9, None))),
        "contested": EM.tied(race(1, ("A", "d", 9, True), ("B", "r", 8, False))),
        "level, one marked elected": EM.tied(race(1, ("A", "d", 9, True), ("B", "r", 9, False)))}
    want = dict.fromkeys(got, frozenset())
    want.update({"Strafford 8": {"Walker", "Grassie"}, "two seats": {"B", "C"}})
    assert got == want, f"election_margin.tied: {got}"

    def card(key, r):
        return BE.race_card(key, r, {"seats": r["seats"], "elected": []}, {}, {}, "2022-11-08", anchor=False)
    chip = '<span class="chip">Tied for the last seat</span>'
    tie = card("H|Strafford|8", str8)
    assert tie.count(chip) == 2 and 'class="er-ck"' not in tie and '<span class="chip er-mg">Tied</span>' in tie, (
        f"Strafford 8's tie is not drawn as one: {tie}")
    plain = card("H|Strafford|9", unmarked)
    assert "Tied" not in plain and 'class="er-ck"' not in plain, (
        f"a race the results leave unmarked, 60 to 40, is drawn as a tie: {plain}")
    me = {"seats": 1, "elected": [], "not_final": 0}
    rows = {name: BMEL.race_row("2022-11-08", key, r, me, c, False, frozenset())["r"]
            for key, r in (("H|Strafford|8", str8), ("H|Strafford|9", unmarked))
            for c in r["candidates"] for name in [c["name"]]}
    assert rows == {"Walker": "tie", "Grassie": "tie", "Ann Up": "open", "Bo Down": "open"}, (
        f"a row's result, the tie's and an unmarked race's that is none: {rows}")
    files = sorted(p for p in (_paths.ROOT / "collected").glob("election_*.json")
                   if re.fullmatch(r"election_(?:offices_)?\d{4}\.json", p.name))
    ties, bare, n = [], [], 0
    for p in files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        for key, r in doc["races"].items():
            n += 1
            nulls = {c["name"] for c in r["candidates"] if c.get("elected") is None}
            named = EM.tied(r)
            if isinstance(r.get("seats"), int):
                assert named == nulls, (
                    f"{p.name} {key}: the results leave {sorted(nulls)} unmarked and the rule ties {sorted(named)}")
                if named:
                    ties.append(f"{doc['election'][:4]} {key}")
            else:
                assert not named and nulls == {c["name"] for c in r["candidates"]}, (
                    f"{p.name} {key}: no seat count, and tied() names {sorted(named)} or a candidate is marked")
                bare.append(f"{doc['election'][:4]} {key}")
    said = ("the commissioners of 2022 and 2018 name nobody and Strafford 8's 970 to 970 both; two seats, an "
            "unmarked race not level, an unopposed one and a marked winner each as worked; the card's two chips "
            "and none; the row's tie and Result not final")
    if not files:
        return "ok", said + "; no results in this checkout to hold the rule to"
    if any(p.name == "election_2022.json" for p in files):
        assert "2022 H|Strafford|8" in ties, f"the ties on file are {ties}, without 2022's Strafford 8"
    return "ok", said + (f"; on file {n:,} races: {len(ties)} tie(s) ({', '.join(ties) or 'none'}), each the "
                         f"results' own unmarked candidates, and {len(bare)} with no seat count "
                         f"({', '.join(bare) or 'none'}), which name nobody")


# The design's own measure of the 1,765 general races on file for 2016-2026 (proposal.md
# section 2), banded on the unrounded points; the page bands on the label's one decimal.
_MG_DESIGN = {"under 1": 109, "1-5": 334, "5-10": 298, "10-20": 380, "20 or more": 313,
              "unopposed": 326, "tie": 1, "no_seats": 4}
# What has moved since the design measured, and why. Strafford's four commissioner races at large
# (2016-2022), the design's four "no_seats", carry the law's three seats since 5 December 2026
# (parse_sos_offices.AT_LARGE): 2016 and 2020, three for three, are unopposed, and 2018 (Watson
# 26,384 to Lachance 20,571, 12.4 points) and 2022 (Watson 28,569 to DeLemus 21,183, 14.8) are 10-20.
_MG_SINCE = {"no_seats": -4, "unopposed": 2, "10-20": 2}


@check("data", "every race on file has the margin worked out again by a second hand from "
       "collected/election_<year>.json and election_offices_<year>.json, and 2016-2026 come to the "
       "design's measured distribution", needs=("election_margin",))
def _margins_on_file(EM):
    """Each House, Senate and other office's general race of every collected file, its margin
    worked out here without election_margin (exact fractions, half up), held to EM.margin's: the
    status, gap, points, label and "over". Then 2016-2026, banded on the unrounded points as the
    design measured them, are its 1,765 races exactly (_MG_DESIGN), with what has moved since
    and why (_MG_SINCE); and the page's bands, on the
    label, differ from those only by a race within a twentieth of a point below an edge."""
    from fractions import Fraction
    files = sorted(Path("collected").glob("election_*.json"))
    files = [p for p in files if re.fullmatch(r"election_(?:offices_)?\d{4}\.json", p.name)]
    if not files:
        return "skip", "no collected/election_<year>.json here (a bare clone without the results)"
    raw, page, moved, n = {}, {}, [], 0
    for p in files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        year = int(re.search(r"\d{4}", p.name).group(0))
        for key, race in doc["races"].items():
            n += 1
            got = EM.margin(race, race.get("contest") or EM.results_contest(doc["election"], key))
            seats, cs = race.get("seats"), sorted(race["candidates"], key=lambda c: -c["votes"])
            if not isinstance(seats, int) or seats < 1:
                want = ("no_seats", None, None, None, None)
            elif len(cs) <= seats:
                want = ("unopposed", None, None, "Unopposed", None)
            elif cs[seats - 1]["votes"] == cs[seats]["votes"]:
                want = ("tie", 0, None, "Tied", None)
            else:
                a, b = cs[seats - 1], cs[seats]
                exact = Fraction(100 * (a["votes"] - b["votes"]), a["votes"] + b["votes"])
                t = int(exact * 10 + Fraction(1, 2))
                pa = (a.get("party") or "").upper()
                outs = {(c.get("party") or "").upper() for c in cs[seats:] if c["votes"] == b["votes"]}
                want = ("contested", a["votes"] - b["votes"], t / 10, f"{pa}+{t // 10}.{t % 10}",
                        pa if pa and outs == {pa} else None)
            assert (got["status"], got["gap"], got["points"], got["label"], got["over"]) == want, (
                f"{p.name} {key}: election_margin says {got}, worked again {want}")
            if not 2016 <= year <= 2026:
                continue
            if want[0] == "contested":
                cut = [x for x in (1, 5, 10, 20) if exact < x]
                bucket = {1: "under 1", 5: "1-5", 10: "5-10", 20: "10-20"}[cut[0]] if cut else "20 or more"
                pb = EM.band(got)
                if pb != {"under 1": "u5", "1-5": "u5", "5-10": "5-10", "10-20": "10-20",
                          "20 or more": "20"}[bucket]:
                    assert any(x - Fraction(1, 20) <= exact < x for x in (5, 10, 20)), (
                        f"{p.name} {key}: {exact * 1.0:.3f} points is banded {pb!r}, and is near no edge")
                    moved.append(f"{year} {key}")
            else:
                bucket = want[0]
            raw[bucket] = raw.get(bucket, 0) + 1
            page[EM.band(got) or "none"] = page.get(EM.band(got) or "none", 0) + 1
    if not all((Path("collected") / f"election_{y}.json").is_file() for y in range(2016, 2027, 2)):
        return "ok", f"{n} races worked out again alike; 2016-2026 not all here, so not held to the design"
    want = {k: _MG_DESIGN.get(k, 0) + _MG_SINCE.get(k, 0) for k in {**_MG_DESIGN, **_MG_SINCE}}
    want = {k: v for k, v in want.items() if v}
    assert raw == want, (
        f"2016-2026 measure {raw}, not the design's {_MG_DESIGN} with what has moved since "
        f"({_MG_SINCE}): a results file changed, or the rule did; read which before changing "
        "_MG_SINCE, and say why beside it")
    return "ok", (f"{n} races worked out again alike; 2016-2026 are the design's {sum(raw.values())} "
                  f"exactly, with the moves since ({_MG_SINCE}); the page's bands "
                  f"{dict(sorted(page.items()))}, {len(moved)} moved up an edge by the label's rounding")


def _mg_tree(html):
    """A page's markup as a tree node can rebuild ([tag, attrs, children]; a text is a string),
    its scripts left out: what _MG_NODE drives the page's own script on."""
    from html.parser import HTMLParser
    void = {"input", "br", "img", "link", "meta", "hr", "source", "wbr"}

    class P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.root = ["#root", {}, []]
            self.stack, self.skip = [self.root], 0

        def handle_starttag(self, tag, attrs):
            if tag == "script":
                self.skip += 1
                return
            n = [tag, {k: (v if v is not None else "") for k, v in attrs}, []]
            self.stack[-1][2].append(n)
            if tag not in void:
                self.stack.append(n)

        def handle_endtag(self, tag):
            if tag == "script":
                self.skip -= 1
                return
            if tag not in void and len(self.stack) > 1 and self.stack[-1][0] == tag:
                self.stack.pop()

        def handle_data(self, d):
            if not self.skip and d:
                self.stack[-1][2].append(d)
    p = P()
    p.feed(html)
    return p.root


# The elections page's markup rebuilt in node, just deep enough for its margin script: elements
# with their attributes, children and parents, the hidden attribute, a select's and an input's
# value, listeners, and querySelector(All) of the compound and descendant selectors the script
# uses. Each pane's buttons are pressed in turn, the order chosen, a town typed, and what is
# shown read back.
_MG_NODE = r"""
const ids = {};
function sel1(s) { const m = /^([a-z0-9]+)?((?:[.#][\w-]+|\[[^\]]+\])*)$/.exec(s); if (!m) throw new Error("selector " + s);
  const parts = m[2].match(/[.#][\w-]+|\[[^\]]+\]/g) || [];
  return x => x.tag && (!m[1] || x.tag === m[1]) && parts.every(p => {
    if (p[0] === ".") return (" " + (x.attrs.class || "") + " ").includes(" " + p.slice(1) + " ");
    if (p[0] === "#") return x.attrs.id === p.slice(1);
    const a = /^\[([\w-]+)(?:=["']?([^"'\]]*)["']?)?\]$/.exec(p);
    return a[2] === undefined ? a[1] in x.attrs : x.attrs[a[1]] === a[2]; }); }
function matcher(sel) { const chain = sel.trim().split(/\s+/).map(sel1);
  return x => { if (!chain[chain.length - 1](x)) return false; let i = chain.length - 2, y = x.parentNode;
    while (i >= 0 && y) { if (chain[i](y)) i--; y = y.parentNode; } return i < 0; }; }
function node(t) {
  if (typeof t === "string") return {text: t, parentNode: null};
  const n = {tag: t[0], attrs: Object.assign({}, t[1]), children: [], parentNode: null, on: {},
    getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    appendChild(c) { if (c.parentNode) c.parentNode.children = c.parentNode.children.filter(z => z !== c);
      c.parentNode = this; this.children.push(c); return c; },
    addEventListener(k, f) { (this.on[k] = this.on[k] || []).push(f); },
    fire(k) { (this.on[k] || []).forEach(f => f({target: this, preventDefault() {}})); },
    querySelectorAll(s) { const m = matcher(s), out = [];
      const walk = y => (y.children || []).forEach(c => { if (c.tag && m(c)) out.push(c); if (c.tag) walk(c); });
      walk(this); return out; },
    querySelector(s) { return this.querySelectorAll(s)[0] || null; },
    get nextElementSibling() { const k = this.parentNode ? this.parentNode.children.filter(c => c.tag) : [];
      return k[k.indexOf(this) + 1] || null; },
    get id() { return this.attrs.id || ""; },
    get hidden() { return "hidden" in this.attrs; },
    set hidden(v) { if (v) this.attrs.hidden = ""; else delete this.attrs.hidden; }};
  Object.defineProperty(n, "textContent", {get() { return n.children.map(c => c.tag ? c.textContent : c.text).join(""); },
    set(v) { n.children = [{text: String(v), parentNode: n}]; }});
  if (n.tag === "select") { const o = (t[2] || []).filter(c => typeof c !== "string" && c[0] === "option");
    n.value = (o.find(c => "selected" in c[1]) || o[0] || [0, {value: ""}])[1].value; }
  if (n.tag === "input") n.value = n.attrs.value || "";
  if (n.attrs.id) ids[n.attrs.id] = n;
  (t[2] || []).forEach(c => n.appendChild(node(c)));
  return n;
}
const root = node(TREE);
global.document = {getElementById: k => ids[k] || null, querySelectorAll: s => root.querySelectorAll(s),
  querySelector: s => root.querySelector(s)};
new Function(SCRIPT)();
const out = {panes: {}};
for (const f of root.querySelectorAll(".er-filt")) {
  const pane = ids[f.getAttribute("data-pane")], cards = pane.querySelectorAll(".er-race");
  const shown = () => cards.filter(c => !c.hidden && !c.parentNode.hidden).map(c => c.attrs.id);
  const say = () => f.querySelector(".er-count").textContent;
  const p = out.panes[pane.attrs.id] = {unhidden: !f.hidden, all: shown(), buttons: []};
  for (const b of f.querySelectorAll("button[data-band]")) {
    b.fire("click");
    p.buttons.push({band: b.attrs["data-band"], said: +b.querySelector(".er-c").textContent.replace(/,/g, ""),
      shown: shown(), bands: shown().map(i => ids[i].attrs["data-band"]), say: say(),
      pressed: f.querySelectorAll("button[data-band]").filter(x => x.attrs["aria-pressed"] === "true").length,
      me: b.attrs["aria-pressed"]});
  }
  f.querySelector("button[data-band]").fire("click");
  const s = f.querySelector("select"), flat = pane.querySelector(".er-flat");
  const inflat = () => flat.children.filter(c => c.tag).map(c => c.attrs.id);
  s.value = "small"; s.fire("change");
  p.small = inflat(); p.small_heads = pane.querySelectorAll(".er-county").filter(h => !h.hidden).length;
  p.small_shown = shown();
  s.value = "large"; s.fire("change"); p.large = inflat();
  s.value = "district"; s.fire("change");
  p.district = cards.map(c => [c.attrs.id, c.parentNode.attrs.class]); p.back = shown();
  p.district_heads = pane.querySelectorAll(".er-county").filter(h => !h.hidden).length;
  const q = pane.querySelector(".er-find input");
  if (q) { q.value = "alton"; q.fire("input"); p.alton = shown(); p.alton_say = say();
    p.alton_heads = pane.querySelectorAll(".er-county").filter(h => !h.hidden).length;
    q.value = ""; q.fire("input"); }
}
const link = root.querySelectorAll("a[data-order]").find(a => a.attrs["data-pane"] === "house");
link.fire("click"); out.link = root.querySelectorAll(".er-flat").map(x => x.hidden);
console.log(JSON.stringify(out));
"""


def _mg_results():
    """A made-up election, every band and status in it: a tie and an under-5 in the Senate; in
    the House, two counties with under 5, 5 to 10, 10 to 20, 20 or more, unopposed, a same-party
    last seat, a held winner and a named write-in first out."""
    def race(seats, towns, *cands, scatter=0):
        return {"seats": seats, "floterial": False, "towns": list(towns), "scatter": scatter,
                "candidates": [{"name": n, "party": p, "votes": v, "write_in": bool(w[:1] and w[0]),
                                "elected": None} for n, p, v, *w in cands]}
    races = {
        "S|1": race(1, ["Alton"], ("Ann Ames", "r", 500), ("Bo Bell", "d", 500)),
        "S|2": race(1, ["Barnstead"], ("Cy Cole", "d", 5150), ("Di Dunn", "r", 4850)),
        "H|Belknap|1": race(1, ["Alton"], ("Ed Eaton", "r", 1524), ("Fay Fox", "d", 1485)),
        "H|Belknap|2": race(2, ["Barnstead", "Gilmanton"], ("Gus Gale", "d", 2250), ("Hal Hart", "r", 2220),
                            ("Ike Ives", "r", 2187), ("Jo Jay", "d", 1921)),
        "H|Belknap|3": race(1, ["Alton"], ("Kit Kaye", "d", 1639), scatter=12),
        "H|Belknap|4": race(1, ["Belmont"], ("Lu Lane", "r", 600), ("Mo Moss", "d", 400)),
        "H|Carroll|1": race(1, ["Albany"], ("Ned Nye", "d", 560), ("Ola Orr", "r", 440)),
        "H|Carroll|2": race(1, ["Bartlett"], ("Pam Park", "r", 860), ("Quin Quay", "d", 140)),
        "H|Carroll|3": race(1, ["Conway"], ("Ray Roe", "r", 540), ("Sue Sims", "d", 460)),
        "H|Carroll|4": race(1, ["Eaton"], ("Ty Tate", "d", 900), ("Una Urn", "", 100, True)),
    }
    for k, r in races.items():
        best = sorted(r["candidates"], key=lambda c: -c["votes"])
        for i, c in enumerate(best):
            c["elected"] = None if k == "S|1" else i < r["seats"]
    return {"election": "2026-11-03", "term": "2027-2028", "races": races,
            "_source": [{"file": "made-up.xlsx", "saved": "2026-11-05"}], "_notes": []}


@check("build", "the elections page carries each race's margin: the label at the top right of every card in "
       "the party chip's shape, the gap and the votes that would change it, the margin buttons each "
       "showing as many races as it counts in node, the order smallest margin first, and the button "
       "counts the data's own bands", needs=("build_elections", "election_margin"))
def _elections_margins_page(BE, EM):
    """The elections display design of 19 November 2026, asks 2 and 3, on a made-up election
    (_mg_results) drawn by build_elections.page_body itself:

    - each card's chip says election_margin's words (R+1.3, R+0.7 over R, Unopposed, Tied), in
      the party chip's family where the party has one, at the top right (.er-hd beside the
      name), and carries data-band, data-points and data-gap; a held winner's race has none;
    - the figures under the rows: "Ed Eaton won by 39 votes. 20 voters ..." for one seat,
      "Hal Hart won the last seat by 33 votes. 17 votes moved ..." for more, and before the
      result is final the gap alone, the points the label's alone (25 November 2026);
    - each pane's buttons count its races by band, as the data's own bands come to (the
      results' races less the held one), Any all of them;
    - in node, the page's own script (MARGIN_JS) on the page's own markup: each button shows
      exactly the races it counts and presses itself alone; Smallest margin first lists every
      race of the pane in election_margin's order (the tie first, the unopposed and the held
      last) with the county heads hidden, Largest the contested the other way, By district puts
      each back in its county; the town box narrows with the count said; the overview's link
      opens the House in that order;
    - the overview's Smallest Margins is that order's first eight, each with its label;
    - no word of "close", "safe" or "competitive" in what a reader reads; the member tab's card
      (anchor=False) carries the label and no filter data."""
    res = _mg_results()
    races = res["races"]
    hand = {"held": {"H|Belknap|4": {"Lu Lane": "held"}}}
    me = {k: {"seats": r["seats"], "elected": [], "not_final": 0} for k, r in races.items()}
    body = BE.page_body(res["election"], res, me, {}, hand, "site", [], settled=True)
    want = {k: (None if k == "H|Belknap|4" else
                EM.margin(r, EM.results_contest(res["election"], k))) for k, r in races.items()}
    for k, m in want.items():
        card = re.search(r'<article class="er-race" id="' + re.escape(BE.race_id(k)) + r'"[^>]*>.*?</article>',
                         body, re.S).group(0)
        attrs = dict(re.findall(r'(data-band|data-points|data-gap)="([^"]*)"', card.split(">", 1)[0]))
        chip = re.search(r'<div class="er-hd"><(h[34])>[^<]*</\1>(<span class="chip er-mg([^"]*)">([^<]*)</span>)?'
                         r"</div>", card)
        assert chip, f"{k}: no head with the name and the label at its right: {card[:300]}"
        if m is None:
            assert not chip.group(2) and attrs == {"data-band": "", "data-points": "", "data-gap": ""} \
                and " won by " not in card and "votes moved" not in card, (
                    f"{k}, its winner held: the margin says who won: {card[:400]}")
            continue
        p = m["label"].split("+")[0] if m["status"] == "contested" else ""
        assert chip.group(4) == EM.words(m) and chip.group(3) == (f" pt-{p}" if p in ("R", "D", "I") else ""), (
            f"{k}: the chip says {chip.group(4)!r} ({chip.group(3)!r}), the rule {EM.words(m)!r}")
        assert attrs == {"data-band": EM.band(m), "data-gap": "" if m["gap"] is None else str(m["gap"]),
                         "data-points": f"{m['points']:.1f}" if m["points"] is not None else
                         ("0" if m["status"] == "tie" else "")}, f"{k}: the card's data {attrs}, the margin {m}"
    one = re.search(r'id="r-h-belknap-1".*?</article>', body, re.S).group(0)
    two = re.search(r'id="r-h-belknap-2".*?</article>', body, re.S).group(0)
    assert ('<p class="er-out">Ed Eaton won by <b>39 votes</b>. 20 voters choosing the other way would '
            "have changed the result.</p>") in one, f"Belknap 1's figures: {one[-400:]}"
    assert ('<p class="er-out">Hal Hart won the last seat by <b>33 votes</b>. 17 votes moved from the last '
            "winner to the first out would have changed the result.</p>") in two and "R+0.7 over R" in two, (
        f"Belknap 2's figures: {two[-400:]}")
    early = BE.race_card("H|Belknap|1", races["H|Belknap|1"], {"seats": 1, "elected": [], "not_final": 1},
                         res, {}, res["election"])
    assert "The gap between the first two is <b>39 votes</b>.</p>" in early \
        and "would have changed" not in early and "Ed Eaton won" not in early, (
            f"a race not final says what would have changed it, or who won: {early}")
    tab = BE.race_card("H|Belknap|1", races["H|Belknap|1"], me["H|Belknap|1"], res, {}, res["election"],
                       mine=BE.same_name("Ed Eaton"), anchor=False)
    assert tab.startswith('<article class="er-race"><div class="er-hd"><h3>Belknap District 1</h3>'
                          '<span class="chip er-mg pt-R">R+1.3</span></div>') and "data-band" not in tab, (
        f"the member tab's card: {tab[:200]}")
    # The buttons' counts are the data's own bands.
    panes = {"senate": [k for k in races if k.startswith("S|")], "house": [k for k in races if k.startswith("H|")]}
    for pane, keys in panes.items():
        f = re.search(r'<div class="er-filt bfilt" id="er-mf-' + pane + r'".*?</select></label>', body, re.S).group(0)
        said = dict(re.findall(r'data-band="([^"]*)" aria-pressed="[a-z]+">[^<]*<span class="er-c">([\d,]+)</span>', f))
        data = {b: sum(1 for k in keys if want[k] and EM.band(want[k]) == b) for b, _w in EM.BANDS}
        assert {b: int(n) for b, n in said.items()} == dict(data, **{"": len(keys)}), (
            f"the {pane} buttons count {said}; the data's bands are {data} of {len(keys)}")
    order = sorted([k for k in races if want[k] and want[k]["status"] in ("contested", "tie")],
                   key=lambda k: (EM.order_key(want[k]), k.startswith("H|"), k))
    listed = re.findall(r'<li><a href="[^"]*#(r-[a-z0-9-]+)">[^<]*</a><span class="chip er-mg[^"]*">([^<]*)</span>',
                        body.split("Smallest Margins", 1)[1].split("</ol>", 1)[0])
    assert [i for i, _w in listed] == [BE.race_id(k) for k in order][:8] and \
        [w for _i, w in listed] == [EM.words(want[k]) for k in order][:8], (
            f"Smallest Margins lists {listed}; the order is {order[:8]}")
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", body, flags=re.S)).lower()
    for w in ("close", "safe", "competitive"):
        assert not re.search(r"\b" + w, text), f"the page says {w!r}"
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        return "ok", "labels, figures, data and counts held in Python; node is not here for the script"
    from pf_harness import _node_file
    script = BE.MARGIN_JS.split(">", 1)[1].rsplit("</script>", 1)[0]
    prog = f"const SCRIPT = {json.dumps(script)};\nconst TREE = {json.dumps(_mg_tree(body))};\n" + _MG_NODE
    r = _node_file(node, prog, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, "the page's margin script stopped: " + (r.stderr or "").strip()[-400:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    for pane, keys in panes.items():
        p = out["panes"][pane]
        ids = [BE.race_id(k) for k in sorted(keys, key=BE.BME.race_order)]
        assert p["unhidden"] and sorted(p["all"]) == sorted(ids), f"{pane}: the filter or a card is hidden at first"
        for b in p["buttons"]:
            assert b["said"] == len(b["shown"]) and b["me"] == "true" and b["pressed"] == 1, (
                f"{pane}, the {b['band'] or 'Any'} button counts {b['said']} and shows {b['shown']}")
            assert not b["band"] or set(b["bands"]) <= {b["band"]}, f"{pane}, {b['band']}: shows {b['bands']}"
            assert b["say"] == ("" if not b["band"] else f"{b['said']} of {len(keys)} races"), (
                f"{pane}, {b['band'] or 'Any'}: the count line says {b['say']!r}")
        small = [BE.race_id(k) for k in sorted(keys, key=lambda k: (
            EM.order_key(want[k]) if want[k] else (2, 0, 0), BE.BME.race_order(k)))]
        assert p["small"] == small and p["small_heads"] == 0 and sorted(p["small_shown"]) == sorted(ids), (
            f"{pane}, smallest margin first: {p['small']}, the rule {small}, {p['small_heads']} county heads shown")
        contested = [i for i in p["large"] if any(BE.race_id(k) == i and want[k] and want[k]["status"] == "contested"
                                                  for k in keys)]
        pts = [float(re.search(r'id="' + i + r'"[^>]*data-points="([\d.]+)"', body).group(1)) for i in contested]
        assert pts == sorted(pts, reverse=True) and len(p["large"]) == len(keys), (
            f"{pane}, largest margin first: {p['large']}")
        assert p["back"] == ids or sorted(p["back"]) == sorted(ids), f"{pane}: By district shows {p['back']}"
        assert [c for c, cls in p["district"] if "er-flat" in cls] == [] and p["district_heads"] == (
            2 if pane == "house" else 0), f"{pane}: By district left {p['district']}"
        if pane == "house":
            alton = sorted(BE.race_id(k) for k in keys if "Alton" in races[k]["towns"])
            assert sorted(p["alton"]) == alton and p["alton_say"].startswith(f"{len(alton)} of {len(keys)} races with a town") \
                and p["alton_heads"] == 1, f"the town box: {p['alton']}, {p['alton_say']!r}, {p['alton_heads']} heads"
    assert out["link"] == [True, False], f"the overview's link does not open the House smallest first: {out['link']}"
    return "ok", (f"{len(races)} made-up races: every label and its family, the figures for one seat, for "
                  "two and before the result is final, the held winner's race without them, each "
                  "button's count the data's band and the races it shows in node, smallest and largest "
                  "first, back by district, the town box, the overview's eight and its link")


@check("build", "a race card's sentence under the rows names the winner and gives no points -- \"Marc Tremblay "
       "won by 5 votes. 3 voters choosing the other way would have changed the result.\" -- on the elections "
       "pages and a member's tab, in one vote and in more, for the last seat of several, a race not final "
       "and a primary naming nobody, a tie and a held winner with none, and in Spanish on the tab",
       needs=("build_elections", "election_margin"))
def _election_margin_sentence(BE, EM):
    """The owner on the bench, 25 November 2026: "This phrasing can also be modified: 'Won by 5
    votes, 0.3 points. 3 voters choosing the other way would have changed the result.' to 'Marc
    Tremblay won by 5 votes. 3 voters choosing the other way would have changed the result.'"
    build_elections.margin_line names the last winner, election_margin.ordered at the seat count
    -- the candidate the margin is of -- and leaves the points to the label at the card's top right.
    On made-up races drawn by race_card, as the elections pages and the tab both draw them: her
    own figures (1,001 to 996: 5 votes, 0.3 points, 3 voters); one vote (1 voter) and two (2
    voters); two seats, the second named and not the first, in 33 votes and in one ("1 vote
    moved"); a name with an apostrophe as the chip prints it; a race not final, which names
    nobody and says the gap alone; a primary of one place and of three, the most votes by how
    many; a tie and a held winner, which have no sentence. No sentence under the rows says
    "points" while the label still does. The elections page carries the same sentence, and in
    node a member's tab says it in Spanish (lang/es.json, as the build ships it) and in English
    as it came."""
    def race(seats, *cands, **kw):
        return {"seats": seats, "floterial": False, "towns": ["Alpha"], "scatter": 0, "candidates": [
            {"name": n, "party": p, "votes": v, "write_in": False, "elected": e} for n, p, v, e in cands], **kw}

    def card(key, r, primary="", final=True, hand=None):
        won = [c["name"] for c in r["candidates"] if c["elected"]]
        me = {"seats": r["seats"], "elected": [] if not final else [{"n": BE.same_name(n)} for n in won],
              "not_final": 0 if final else 1}
        return BE.race_card(key, r, me, {}, {}, "2026-11-03", hand, anchor=False, primary=primary)

    def out(c):
        return re.findall(r'<p class="er-out">(.*?)</p>', c)
    marc = race(1, ("Marc Tremblay", "r", 1001, True), ("Ann Ober", "d", 996, False))
    cards = {
        "marc": card("H|Belknap|5", marc),
        "one": card("S|7", race(1, ("Al Ash", "d", 500, True), ("Bo Bly", "r", 499, False))),
        "two": card("S|8", race(1, ("Cy Cole", "d", 502, True), ("Di Dunn", "r", 500, False))),
        "last": card("H|Belknap|2", race(2, ("Gus Gale", "d", 2250, True), ("Hal Hart", "r", 2220, True),
                                         ("Ike Ives", "r", 2187, False), ("Jo Jay", "d", 1921, False))),
        "last1": card("H|Belknap|3", race(2, ("Kit Kaye", "d", 900, True), ("Lu Lane", "r", 801, True),
                                          ("Mo Moss", "d", 800, False))),
        "apos": card("S|20", race(1, ("Lou D'Allesandro", "d", 1000, True), ("Ray Roe", "r", 900, False))),
        "early": card("H|Belknap|5", marc, final=False),
        "tie": card("S|9", race(1, ("Ned Nye", "d", 700, None), ("Oz Orr", "r", 700, None))),
        "held": card("H|Belknap|5", marc, hand={"held": {"H|Belknap|5": {"Marc Tremblay": "x"}}}),
        "p1": card("H|Belknap|6", race(1, ("Pam Park", "r", 400, False), ("Quin Quay", "r", 300, False)),
                   primary="R"),
        "p3": card("H|Belknap|7", race(3, ("Ru Ray", "d", 900, False), ("Sy Sims", "d", 800, False),
                                       ("Ty Tate", "d", 700, False), ("Una Urn", "d", 650, False)), primary="D"),
    }
    m = EM.margin(marc, EM.results_contest("2026-11-03", "H|Belknap|5"))
    assert (m["gap"], m["points"], EM.flip(m)) == (5, 0.3, 3), f"her figures are not the rule's: {m}"
    want = {
        "marc": ["Marc Tremblay won by <b>5 votes</b>. 3 voters choosing the other way would have changed the result."],
        "one": ["Al Ash won by <b>1 vote</b>. 1 voter choosing the other way would have changed the result."],
        "two": ["Cy Cole won by <b>2 votes</b>. 2 voters choosing the other way would have changed the result."],
        "last": ["Hal Hart won the last seat by <b>33 votes</b>. 17 votes moved from the last winner to the first "
                 "out would have changed the result."],
        "last1": ["Lu Lane won the last seat by <b>1 vote</b>. 1 vote moved from the last winner to the first out "
                  "would have changed the result."],
        "apos": [BE.E("Lou D'Allesandro") + " won by <b>100 votes</b>. 51 voters choosing the other way would have "
                 "changed the result."],
        "early": ["The gap between the first two is <b>5 votes</b>."],
        "tie": [], "held": [],
        "p1": ["Most votes by <b>100 votes</b>."],
        "p3": ["The last of the 3 places with the most votes by <b>50 votes</b>."]}
    for k, w in want.items():
        assert out(cards[k]) == w, f"{k}: the sentence under the rows says {out(cards[k])}, not {w}"
    chip = re.search(r'translate="no">([^<]+?) <span class="mtag">', cards["apos"]).group(1)
    assert out(cards["apos"])[0].startswith(chip + " won by "), (
        f"the sentence does not name the winner as the chip prints them: {chip!r}, {out(cards['apos'])}")
    for k, c in cards.items():
        assert not any("point" in s for s in out(c)), f"{k}: a sentence under the rows still gives points: {out(c)}"
    assert '<span class="chip er-mg pt-R">R+0.3</span>' in cards["marc"] and '<span class="chip er-mg">+3.7</span>' in \
        cards["p3"] and '<span class="chip er-mg">Tied</span>' in cards["tie"], "a label no longer carries the points"
    # The elections page draws the same sentence: its card is race_card's own.
    res = {"election": "2026-11-03", "term": "2027-2028", "races": {"H|Belknap|5": marc},
           "_source": [{"file": "made-up.xlsx", "saved": "2026-11-05"}], "_notes": []}
    body = BE.page_body("2026-11-03", res, {"H|Belknap|5": {"seats": 1, "elected": [{"n": "Marc Tremblay"}],
                                                           "not_final": 0}}, {}, {}, "site", [], settled=True)
    assert want["marc"][0] in body and "Won by" not in body, "the elections page does not say who won"
    # The tab, in node: the same card in English as it came, and in Spanish.
    import i18n
    es = i18n.catalog("es")["strings"]
    keys = ("race.out_won", "race.out_won_one", "race.out_last", "race.out_last_one", "race.gap", "race.gap_one",
            "race.out_gap_first", "race.out_most", "race.out_most_n")
    words = {k: es[k]["es"] for k in keys}
    rows = [{"d": "2026-11-03", "k": "H|Belknap|5", "a": "r", "r": "won", "v": 1, "s": 1, "c": cards[k]}
            for k in ("marc", "one", "last", "last1", "apos", "early", "p3")]
    got = _app_js("(()=>{const cs=" + json.dumps(rows) + ";const en=cs.map(x=>scope.electionCard(x));"
                  "window.GR_WORDS=" + json.dumps(words, ensure_ascii=False) + ";window.GR_LANG='es';"
                  "const es=cs.map(x=>scope.electionCard(x));delete window.GR_WORDS;delete window.GR_LANG;"
                  "return [en,es];})()", names=("electionCard",))
    if got is None:
        return "ok", "the sentences held in Python; node, app.js or the stub is not here for the tab"
    en, sp = got
    for r, e in zip(rows, en):
        assert out(e) == out(r["c"]), f"the English tab changed the sentence: {out(e)}"
    said = [out(s) for s in sp]
    assert said[:5] == [
        ["Marc Tremblay ganó por <b>5 votos</b>. 3 votantes que hubieran elegido lo contrario habrían cambiado el "
         "resultado."],
        ["Al Ash ganó por <b>1 voto</b>. 1 votante que hubiera elegido lo contrario habría cambiado el resultado."],
        ["Hal Hart ganó el último escaño por <b>33 votos</b>. 17 votos pasados del último ganador al primero que "
         "quedó fuera habrían cambiado el resultado."],
        ["Lu Lane ganó el último escaño por <b>1 voto</b>. 1 voto pasado del último ganador al primero que quedó "
         "fuera habría cambiado el resultado."],
        [out(cards["apos"])[0].split(" won by ")[0] + " ganó por <b>100 votos</b>. 51 votantes que hubieran "
         "elegido lo contrario habrían cambiado el resultado."]], f"the Spanish tab's sentences: {said[:5]}"
    assert said[5] == ["La diferencia entre los dos primeros es de <b>5 votos</b>."] and said[6] == [
        "El último de los 3 puestos con más votos, por <b>50 votos</b>."], f"the Spanish tab's others: {said[5:]}"
    return "ok", ("her figures read \"Marc Tremblay won by 5 votes. 3 voters ...\"; one vote, two, the last of two "
                  "seats named in 33 and in one, an apostrophe, not final, a primary of one and three, a tie and a "
                  "held winner right, no points under the rows, the elections page the same, the tab in Spanish")


@check("data", "on the built elections pages every card's margin is election_margin's of the results "
       "file's race, and each House and Senate button counts the data's own races of its band",
       needs=("build_elections", "election_margin", "build_members_elect"))
def _elections_margins_built(BE, EM, BME):
    """site/elections/<day>-general.html, where a build has written them, held to
    collected/election_<year>.json: each card's data-points, data-band and label are the margin
    of its race, none where the owner holds a winner back (corrections/members_elect.json), and
    each pane's buttons count its races by band as the file's own races come to."""
    pages = sorted(Path("site/elections").glob("*-general.html"))
    if not pages:
        return "skip", "no site/elections/<day>-general.html here: no build has drawn the elections pages"
    files = {doc["election"]: doc for _e, _p, doc in BE.elections_on_file("collected")}
    said, total = [], {}
    for page in pages:
        day = page.name[:10]
        doc = files.get(day)
        assert doc, f"{page.name} has no results file in collected/"
        hand = BME.read_hand(BME.HAND_DEFAULT, day)[0]
        html = page.read_text(encoding="utf-8")
        bands = {}
        for k, race in doc["races"].items():
            m = BE.margin_of(k, race, day, hand)
            head = re.search(r'<article class="er-race" id="' + re.escape(BE.race_id(k)) + r'"[^>]*>', html)
            assert head, f"{page.name}: no card for {k}"
            got = dict(re.findall(r'(data-band|data-points)="([^"]*)"', head.group(0)))
            pts = "" if not m else f"{m['points']:.1f}" if m["status"] == "contested" else "0" if m["status"] == "tie" else ""
            assert got == {"data-band": EM.band(m), "data-points": pts}, f"{page.name} {k}: {got}, the margin {m}"
            pane = "senate" if k.startswith("S|") else "house"
            bands.setdefault(pane, {}).setdefault(EM.band(m), 0)
            bands[pane][EM.band(m)] += 1
        for pane, b in bands.items():
            f = re.search(r'id="er-mf-' + pane + r'".*?</select>', html, re.S)
            assert f, f"{page.name}: no margin filter on the {pane} tab"
            counts = {k: int(v.replace(",", "")) for k, v in re.findall(
                r'data-band="([^"]*)" aria-pressed="[a-z]+">[^<]*<span class="er-c">([\d,]+)</span>', f.group(0))}
            want = {x: b.get(x, 0) for x, _w in EM.BANDS}
            want[""] = sum(b.values())
            assert counts == want, f"{page.name} {pane}: the buttons count {counts}; the file's races {want}"
            for x in want:
                total[x] = total.get(x, 0) + want[x]
        said.append(day[:4])
    return "ok", (f"{len(pages)} pages ({', '.join(said)}), every card and button the data's; the House "
                  "and Senate buttons together: " + ", ".join(
                      f"{w} {total.get(x, 0):,}" for x, w in [("", "Any")] + list(EM.BANDS)))


def _row_shares(card):
    """{name: share} of a race card's rows, the share as printed ("" for none); the scattered
    write-ins' own row (er-wirow) under the word it prints, "Write-ins"."""
    out = {}
    for cls, row in re.findall(r'<li class="(er-row[^"]*)">(.*?)</li>', card, re.S):
        if "er-wirow" in cls.split():
            name = re.search(r'<span class="er-who">([^<]*)</span>', row).group(1)
        else:
            name = re.search(r'class="mchip[^"]*"[^>]*>(?:<a[^>]*>)?([^<]+?)\s*<span class="mtag">', row).group(1)
        sh = re.search(r'<span class="er-n">[\d,]+ <span>&middot; ([\d.]+)%</span>', row)
        out[name] = sh.group(1) if sh else ""
    return out


@check("build", "a race card gives every candidate a share: of every vote cast in a race for one seat, as "
       "before, and of all the votes cast for the candidates listed in a race for more, its note saying so",
       needs=("build_elections",))
def _election_shares(BE):
    """The owner, 19 November 2026 ("share of all votes"), on the cards the elections pages and a
    member's Elections tab both draw (race_card). Strafford 21 of 2026, three seats, 41 scattered:
    Alice Wade's 8,807 of the listed 29,275 is 30.1% (of 29,316 with the scattered it would be 30.0%),
    Joseph D. Morganella's 3,852 is 13.2%, and the note says the shares are of the votes cast for the
    candidates listed; Strafford 15 of 2024, one seat, 2 scattered, keeps the share of every vote:
    2,047 of 2,918, 70.2%, and Keith Mistretta's 869 29.8%, its 2 write-ins a row of their own at
    0.1% (the owner, 1 December 2026: "Keep every vote cast"; _election_one_seat_writeins holds
    the row); a race of two seats with a winner held back gives no share at all; the tab's intro
    says the same in both languages."""
    def race(seats, scatter, *cands):
        return {"seats": seats, "scatter": scatter, "towns": ["Dover Ward 1"], "candidates": [
            {"name": n, "party": p, "votes": v, "write_in": False, "elected": e} for n, p, v, e in cands]}
    s21 = race(3, 41, ("Seth Miller", "d", 8468, True), ("Geoff Smith", "d", 8148, True),
               ("Alice Wade", "d", 8807, True), ("Joseph D. Morganella", "r", 3852, False))
    card = BE.race_card("H|Strafford|21", s21, {"seats": 3, "elected": [], "not_final": 0}, {}, {}, "2026-11-03")
    assert _row_shares(card) == {"Alice Wade": "30.1", "Seth Miller": "28.9", "Geoff Smith": "27.8",
                                 "Joseph D. Morganella": "13.2"}, f"Strafford 21's shares: {_row_shares(card)}"
    assert ("Each voter could choose up to 3, so a share is of all the votes cast for the candidates listed"
            in card and "no share" not in card), f"Strafford 21's note: {card[-400:]}"
    s15 = race(1, 2, ("Alice Wade", "d", 2047, True), ("Keith Mistretta", "r", 869, False))
    card = BE.race_card("H|Strafford|15", s15, {"seats": 1, "elected": [], "not_final": 0}, {}, {}, "2024-11-05")
    assert _row_shares(card) == {"Alice Wade": "70.2", "Keith Mistretta": "29.8", "Write-ins": "0.1"} and \
        "could choose" not in card, f"Strafford 15's shares: {_row_shares(card)}"
    big = BE.race_card("S|9", race(1, 100, ("Ann", "r", 500, True), ("Bo", "d", 400, False)),
                       {"seats": 1, "elected": [], "not_final": 0}, {}, {}, "2026-11-03")
    assert _row_shares(big) == {"Ann": "50.0", "Bo": "40.0", "Write-ins": "10.0"}, (
        f"one seat, 100 scattered: the share is not of every vote cast: {_row_shares(big)}")
    held =BE.race_card("H|Strafford|21", s21, {"seats": 3, "elected": [], "not_final": 0}, {}, {}, "2026-11-03",
                        {"held": {"H|Strafford|21": {"Geoff Smith": "x"}}})
    assert set(_row_shares(held).values()) == {""}, f"a held winner's race gives shares: {_row_shares(held)}"
    js = _source(Path("src/pages/app.js"))
    es = json.loads(_source(Path("src/pages/lang/es.json")))
    intro = es["strings"]["race.intro"] if "strings" in es else es["race.intro"]
    assert "of all the votes cast for the candidates listed" in intro["en"] and intro["en"] in js \
        and "gives none" not in js and "candidatos de la lista" in intro["es"], (
            "the tab's intro does not say what a share in a race of several seats is of")
    return "ok", ("Strafford 21's 30.1% of the votes for the candidates listed, Strafford 15's 70.2% of "
                  "every vote, no share beside a held winner, the note and the intro in both languages")


@check("build", "an unopposed race's card shows its scattered write-ins as a row of their own, every share of "
       "all the votes cast with them, still labelled Unopposed; a contested card for more than one seat "
       "keeps them in its note", needs=("build_elections",))
def _election_unopposed_writeins(BE):
    """The owner, 19 November 2026 ("Unopposed races like that can still show write-ins
    separately"), on the real counts of 2024's Cheshire 1 (Dylan Germana 1,639, 12 scattered:
    99.3% and Write-ins 0.7%) and Grafton 12 (four seats, four candidates, 19 scattered), a
    named write-in standing alone (marked write-in, beside the Write-ins row), and a contested race
    for two seats (its scattered votes still the note's; a contested race for one seat draws them as
    a row since 1 December 2026, which _election_one_seat_writeins holds)."""
    def race(seats, scatter, *cands):
        return {"seats": seats, "scatter": scatter, "towns": ["Keene Ward 1"], "candidates": [
            {"name": n, "party": p, "votes": v, "write_in": bool(w), "elected": True} for n, p, v, *w in cands]}

    def rows(card):
        return [(re.sub(r"<[^>]+>", "", re.search(r'<span class="er-who">(.*?)</span><span class="er-n">', r, re.S)
                        .group(1)).strip(), re.search(r'<span class="er-n">([\d,]+) <span>&middot; ([\d.]+)%', r).groups())
                for r in re.findall(r'<li class="er-row[^"]*">(.*?)</li>', card, re.S)]
    me = {"seats": 1, "elected": [], "not_final": 0}
    card = BE.race_card("H|Cheshire|1", race(1, 12, ("Dylan Germana", "d", 1639)), me, {}, {}, "2024-11-05")
    assert rows(card) == [("Dylan Germana (D)", ("1,639", "99.3")), ("Write-ins", ("12", "0.7"))], (
        f"Cheshire 1's rows: {rows(card)}")
    assert '<span class="chip er-mg">Unopposed</span>' in card and "scattered write-in" not in card \
        and "a share is of all the votes cast, the write-ins included" in card, f"Cheshire 1's card: {card}"
    g = BE.race_card("H|Grafton|12", race(4, 19, ("A", "d", 3000), ("B", "d", 2900), ("C", "d", 2800), ("D", "d", 2281)),
                     dict(me, seats=4), {}, {}, "2024-11-05")
    assert rows(g)[-1] == ("Write-ins", ("19", "0.2")) and rows(g)[0][1] == ("3,000", "27.3") and \
        "could choose up to 4." in g, f"Grafton 12's rows: {rows(g)}"
    big = BE.race_card("H|Grafton|13", race(2, 1000, ("A", "d", 600), ("B", "d", 400)), dict(me, seats=2), {}, {},
                       "2024-11-05")
    assert [r[1][1] for r in rows(big)] == ["30.0", "20.0", "50.0"], (
        f"two seats unopposed, 1,000 written in: the shares are not of every vote: {rows(big)}")
    w = BE.race_card("H|Rockingham|7", race(1, 41, ("Sam Wright", "", 212, True)), me, {}, {}, "2026-11-03")
    assert [r[0] for r in rows(w)] == ["Sam Wright write-in", "Write-ins"] and "Unopposed" in w, (
        f"a named write-in standing alone: {rows(w)}")
    c = BE.race_card("H|Cheshire|16", race(2, 7, ("Ann Ames", "r", 1524), ("Bo Bell", "d", 1485), ("Cy Cole", "d", 1400)),
                     dict(me, seats=2), {}, {}, "2024-11-05")
    assert "Write-ins" not in c and "7 scattered write-in votes are not shown." in c and "Unopposed" not in c, (
        f"a contested card for two seats: {c[-300:]}")
    return "ok", ("Cheshire 1: Dylan Germana 99.3%, Write-ins 12 (0.7%), Unopposed; Grafton 12's four and its "
                  "19; a named write-in alone; a contested card for two seats' write-ins still in its note")


@check("build", "a race for one seat shows its scattered write-ins as a row of their own under the candidates, "
       "so that its rows add up to every vote cast, on the elections page's and a member's card and on a "
       "town page's; a race for more seats, or one whose winner is held back, keeps them in the note",
       needs=("build_elections", "town_elections"))
def _election_one_seat_writeins(BE, TE):
    """The owner, 1 December 2026, on "Race cards: scattered write-ins in a one-seat race's
    share": "Keep every vote cast", and "Write ins can be grouped together so that the total
    numbers match up with the actual voting record". A share in a race for one seat was already
    of every vote cast, the write-ins included, but the write-ins were only a note under the card
    (Strafford 15 of 2024: "2 scattered write-in votes are not shown."), so the rows did not add
    up to the total. Held on build_elections.race_card (the elections pages and a member's
    Elections tab) and town_elections.race_card (a town page's tab):

      2024's Strafford 15 as collected/election_2024.json has it (Alice Wade 2,047, Keith
        Mistretta 869, 2 scattered): a third row, "Write-ins", 2 at 0.1%, last, with no mark, its
        rows adding up to 2,918, every vote cast; no note of write-ins not shown; its margin
        still D+40.4, and the sentence under it;
      a made-up primary's card for one seat (a member's tab), with a candidate of another
        party: the write-ins a row, the other party's votes still said in the note;
      a race for three seats: no row, its write-ins in the note, as the owner chose on 19 November;
      a race for one seat whose winner is held back: no row and no share, the write-ins in the note;
      a made-up race for one seat whose 100 write-ins outnumber its candidates' 30 and 20: each
        bar scaled to the most votes of a row shown, the write-ins' among them;
      a town page's card for one seat, the town's 900, 100 and 4 scattered: the row, the rows
        adding up to 1,004, and its bars scaled as the elections page's; for two seats, with a
        winner held back, or with no seat count (a race at large that neither its file nor the
        law on hand numbers): no row."""
    def race(seats, scatter, *cands):
        return {"seats": seats, "scatter": scatter, "towns": ["Keene Ward 1"], "candidates": [
            {"name": n, "party": p, "votes": v, "write_in": False, "elected": e} for n, p, v, e in cands]}

    def rows(card):
        """[(the name or "Write-ins", votes, share, its mark cell, its class)] in order."""
        out = []
        for cls, li in re.findall(r'<li class="(er-row[^"]*)">(.*?)</li>', card, re.S):
            who = re.search(r'<span class="er-who">(.*?)</span><span class="er-n">', li, re.S).group(1)
            n = re.search(r'<span class="er-n">([\d,]+)(?: <span>&middot; ([\d.]+)%</span>)?</span>', li)
            cell = re.match(r'<span class="er-ckc">(.*?)</span>', li, re.S)
            out.append((re.sub(r"\s*\([A-Z]\)\s*$", "", re.sub(r"<[^>]+>", "", who)).strip(),
                        int(n.group(1).replace(",", "")), n.group(2) or "", cell.group(1) if cell else None, cls))
        return out
    me = {"seats": 1, "elected": [], "not_final": 0}
    bad = []
    s15 = race(1, 2, ("Alice Wade", "d", 2047, True), ("Keith Mistretta", "r", 869, False))
    c15 = BE.race_card("H|Strafford|15", s15, me, {}, {}, "2024-11-05")
    r15 = rows(c15)
    if [(w, v, s) for w, v, s, _c, _k in r15] != [("Alice Wade", 2047, "70.2"), ("Keith Mistretta", 869, "29.8"),
                                                  ("Write-ins", 2, "0.1")] \
            or r15[-1][3] != "" or "er-wirow" not in r15[-1][4].split() or sum(r[1] for r in r15) != 2918:
        bad.append(f"Strafford 15's rows: {[r[:4] for r in r15]}")
    if "scattered write-in" in c15 or ">D+40.4</span>" not in c15 or "Alice Wade won by <b>1,178 votes</b>" not in c15:
        bad.append(f"Strafford 15's note or margin: {c15[-400:]}")
    prim = dict(race(1, 20, ("Ann Ames", "r", 500, None), ("Bo Bell", "r", 300, None)), other_votes=5, other_rows=1)
    prim["candidates"][0]["nominated"] = True
    pc = BE.race_card("S|9", prim, {}, {"election": "2026-09-08", "races": {}}, {}, "2026-09-08", {},
                      anchor=False, primary="R")
    rp = rows(pc)
    if [(w, v, s) for w, v, s, _c, _k in rp] != [("Ann Ames", 500, "60.6"), ("Bo Bell", 300, "36.4"),
                                                 ("Write-ins", 20, "2.4")] \
            or "1 candidate of another party, with 5 votes, is not shown." not in pc or "scattered write-in" in pc:
        bad.append(f"a primary's card for one seat: {[r[:3] for r in rp]}; {pc[-300:]}")
    s21 = race(3, 41, ("Seth Miller", "d", 8468, True), ("Geoff Smith", "d", 8148, True),
               ("Alice Wade", "d", 8807, True), ("Joseph D. Morganella", "r", 3852, False))
    many = BE.race_card("H|Strafford|21", s21, dict(me, seats=3), {}, {}, "2026-11-03")
    if "Write-ins" in many or "41 scattered write-in votes are not shown." not in many:
        bad.append(f"a race for three seats: {[r[:3] for r in rows(many)]}; {many[-300:]}")
    held = BE.race_card("H|Strafford|15", s15, me, {}, {}, "2024-11-05",
                        {"held": {"H|Strafford|15": {"Alice Wade": "x"}}})
    if [(w, s) for w, _v, s, _c, _k in rows(held)] != [("Keith Mistretta", "")] \
            or "2 scattered write-in votes are not shown." not in held or "not shown here yet" not in held:
        bad.append(f"a race for one seat with its winner held back: {rows(held)}; {held[-300:]}")
    # Each bar is scaled to the most votes of a row shown, the write-ins' among them.
    bars = lambda card: re.findall(r'<span class="er-b" aria-hidden="true"><i class="er-\w+" style="width:([\d.]+)%"', card)
    odd = BE.race_card("H|Coos|1", race(1, 100, ("Ann Ames", "r", 30, False), ("Bo Bell", "d", 20, False)),
                       me, {}, {}, "2024-11-05")
    if bars(odd) != ["30.0", "20.0", "100.0"]:
        bad.append(f"a race for one seat whose write-ins are the most votes draws its bars at {bars(odd)}")

    def town(seats, scatter, cands, held_=False):
        return TE.race_card({"key": "H|Grafton|12", "name": "State House, Grafton 12", "seats": seats,
                             "cands": [{"name": n, "party": p, "votes": v, "won": w} for n, p, v, w in cands],
                             "scatter": scatter, "unopposed": False, "held": held_, "margin": None,
                             "winner": "", "href": "", "not_final": False})
    t1 = rows(town(1, 4, [("Ann Lead", "d", 900, False), ("Bo Win", "r", 100, True)]))
    if [(w, v, s) for w, v, s, _c, _k in t1] != [("Ann Lead", 900, "89.6"), ("Bo Win", 100, "10.0"),
                                                 ("Write-ins", 4, "0.4")] \
            or t1[-1][3] != "" or sum(r[1] for r in t1) != 1004:
        bad.append(f"a town page's card for one seat: {[r[:4] for r in t1]}")
    t_odd = bars(town(1, 100, [("Ann Ames", "r", 30, False), ("Bo Bell", "d", 20, False)]))
    if t_odd != ["30.0", "20.0", "100.0"]:
        bad.append(f"a town page's card for one seat whose write-ins are the most votes draws its bars at {t_odd}")
    for what, card in (("two seats", town(2, 4, [("Cy One", "d", 500, True), ("Di Two", "d", 450, True),
                                                 ("Ed Out", "r", 470, False)])),
                       ("a winner held back", town(1, 4, [("Ida Lost", "r", 70, False)], True)),
                       ("no seat count", town(None, 4, [("Cullen", "r", 1978, None), ("Rollo", "d", 2232, None)]))):
        if "Write-ins" in card or "er-wirow" in card:
            bad.append(f"a town page's card with {what} draws the write-ins' row: {[r[:3] for r in rows(card)]}")
    assert not bad, "; ".join(bad)
    return "ok", ("Strafford 15's third row 'Write-ins' 2 (0.1%), unmarked and last, its rows adding up to 2,918 "
                  "and no note of write-ins not shown; a primary's one seat the same, its other party still in "
                  "the note; three seats and a held winner keep the note; the bars scaled with the row among them; "
                  "a town page's one-seat card adds up to 1,004 with its row, and none for two seats, a held "
                  "winner or no seat count")


# A MEMBER'S ELECTIONS TAB (the owner's design of 10 November 2026; src/pages/
# build_member_elections.py). A small made-up roster and two made-up elections,
# so that every rule is held without a built site.

def _mel_member(mid, last, first, chamber, county, district, kind="sitting", terms=None):
    """A roster row in the shape build_site_v2 writes legislators.json and
    former.json, as much of it as the matching reads."""
    abbr = county[:4]
    row = {"id": mid, "name": f"{last}, {first}", "chamber": chamber, "county": county,
           "county_abbr": abbr, "district": district, "party": "R", "slug": f"{first}-{last}".lower(),
           "display_full": f"Rep. {first} {last} (R - {abbr} {district})"}
    if kind == "former":
        row.update({"former": True, "served": {"first": "1/4/2023", "last": "11/6/2024",
                                               "terms": terms or ["2023-2024"]}})
    return row


def _mel_world():
    """(sitting, former, districts, results 2024, results 2026) of the made-up
    court: Rockingham 1 to 4 (3 with two seats) and Senate 5 and 6."""
    def dist(h, sen):
        return {"0": {"house": [{"county": "Rockingham", "district": h[0], "floterial": False,
                                 "seats": h[1]}], "senate": sen}}
    districts = {"Alpha": dist((1, 1), 5), "Beta": dist((2, 1), 5), "Gamma": dist((3, 2), 6),
                 "Delta": dist((4, 1), 6)}
    sitting = [_mel_member("1001", "Hart", "Ann", "H", "Rockingham", "1"),
               _mel_member("1002", "Moss", "Dee", "H", "Rockingham", "2"),
               _mel_member("1003", "Ives", "Fay", "H", "Rockingham", "3"),
               _mel_member("1004", "Beck", "Ida", "S", "Rockingham", "5"),
               _mel_member("1005", "None", "Zed", "H", "Rockingham", "4"),
               _mel_member("1006", "Kay", "Joe", "S", "Rockingham", "6"),
               _mel_member("1007", "Pike", "Nan", "H", "Rockingham", "4")]
    former = [_mel_member("2001", "Lowe", "Bob", "H", "Rockingham", "1", "former"),
              _mel_member("2002", "Ford", "Ed", "H", "Rockingham", "2", "former", ["2025-2026"]),
              _mel_member("2003", "Young", "Carl", "H", "Rockingham", "4", "former"),
              _mel_member("2004", "Old", "Olly", "H", "Rockingham", "1", "former", ["2001-2002"])]

    def cand(name, votes, elected, party="r", wi=False):
        return {"name": name, "party": party, "votes": votes, "write_in": wi, "elected": elected}

    def race(seats, towns, cands, scatter=0, **more):
        return {"seats": seats, "floterial": False, "towns": towns, "candidates": cands,
                "scatter": scatter, **more}
    r24 = {"election": "2024-11-05", "term": "2025-2026", "races": {
        "H|Rockingham|1": race(1, ["Alpha"], [cand("Ann Hart", 2000, True), cand("Bob Lowe", 1500, False),
                                              cand("Carl Young", 100, False), cand("Olly Old", 50, False)], 10),
        "H|Rockingham|3": race(2, ["Gamma"], [cand("Fay Ives", 3000, True), cand("Ida Beck", 2900, True),
                                              cand("Hal Orr", 800, False)]),
        "H|Rockingham|4": race(1, ["Delta"], [cand("Nan Pike", 700, True), cand("Quin Zane", 650, False)],
                               recounted=True)}}
    r26 = {"election": "2026-11-03", "term": "2027-2028", "races": {
        "H|Rockingham|2": race(1, ["Beta"], [cand("Dee Moss", 3000, True), cand("Ed Ford", 2900, False)]),
        "S|5": race(1, ["Alpha", "Beta"], [cand("Ida Beck", 9000, True), cand("Rob Cole", 8000, False)]),
        "S|6": race(1, ["Gamma", "Delta"], [cand("Joe Kay", 5000, None), cand("Kim Lu", 5000, None)])}}
    return sitting, former, districts, r24, r26


# The made-up court's roll calls: both chambers took one on these days, and a member is on
# each of a year's unless said otherwise. The last before a general election is 10 October 2024
# and 19 August 2026; before a State Primary of September, 13 June 2024 and 19 August 2026.
_MEL_DAYS = {"2024": ("2024-01-10", "2024-06-13", "2024-10-10"),
             "2026": ("2026-01-07", "2026-06-04", "2026-08-19")}


def _mel_rolls(BMEL, house=(), senate=(), **own):
    """RollCalls of the made-up court: each id of `house` and `senate` recorded in that
    chamber on every day of _MEL_DAYS, and `own` ({"m<id>": {chamber: [days]}}) a member's
    own days in place of those -- one who left, one who came in a later year."""
    days = {str(m): {"H": [d for ds in _MEL_DAYS.values() for d in ds]} for m in house}
    days.update({str(m): {"S": [d for ds in _MEL_DAYS.values() for d in ds]} for m in senate})
    days.update({k[1:]: v for k, v in own.items()})
    return BMEL.RollCalls(days)


@check("build", "a member's Elections tab: a win by the elections page's own matching, a loss only on "
       "the same name and a seat held the term before or after, every other candidate left off and "
       "listed, a race not final or tied said so, the owner's matches settling either way, one row "
       "to an election, no tab for a member with no race, and both chambers on one tab",
       needs=("build_member_elections", "build_members_elect", "build_elections"))
def _member_elections_rows(BMEL, BME, BE):
    sitting, former, districts, r24, r26 = _mel_world()
    roster = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"])
    got = {}
    reports = []
    for res, today, hand in (
            (r24, "2026-11-10", {"matches": {"H|Rockingham|3": {"Ida Beck": "1004"}}, "not_final": {},
                                 "held": {}, "party": {}, "recount_deadline": "2024-11-13"}),
            (r26, "2026-11-10", {"matches": {}, "not_final": {"H|Rockingham|2": {"recount": True}},
                                 "held": {}, "party": {}, "recount_deadline": "2026-11-06"})):
        races_me, _rep = BME.members_elect(res, sitting, former, districts, hand, today)
        people = BME.People(sitting, former, BME.ballot_of(res))
        rows, rep = BMEL.election_rows(res["election"], res, races_me, hand, roster, people)
        for mid, rs in rows.items():
            got.setdefault(mid, []).extend(rs)
        reports += rep
    def one(mid, day):
        return next(r for r in got[mid] if r["d"] == day)
    # A win: the elections page's matching; the share of every vote cast, scatter in it.
    a = one("1001", "2024-11-05")
    assert (a["r"], a["v"], a["pl"], a["of"], a["sh"], a["a"], a["k"]) == (
        "won", 2000, 1, 4, 54.6, BE.race_id("H|Rockingham|1"), "H|Rockingham|1"), f"a win: {a}"
    # A loss matched with certainty: the same name, the seat held in 2023-2024.
    b = one("2001", "2024-11-05")
    assert (b["r"], b["pl"], b["sh"]) == ("lost", 2, 41.0), f"a certain loss: {b}"
    # A loss left off, and why: another district, and a seat held too long ago.
    assert "2003" not in got and "2004" not in got, "a loss with no certain match was shown"
    why = {(d, n): (near, w) for d, k, n, near, w in reports}
    assert "Rockingham 4" in why[("2024-11-05", "Carl Young")][1] and "2003" in why[("2024-11-05", "Carl Young")][0], (
        f"the report does not say Carl Young has another seat: {why.get(('2024-11-05', 'Carl Young'))}")
    assert "2001-2002" in why[("2024-11-05", "Olly Old")][1], "the report does not say Olly Old's seat is too old"
    assert ("2024-11-05", "Hal Orr") not in why and ("2024-11-05", "Quin Zane") not in why, (
        "a candidate nobody could be was listed for the owner")
    # A race of two seats gives no share; the owner's match for Ida Beck's House race shows it.
    f = one("1003", "2024-11-05")
    assert (f["r"], f["pl"], f["of"], "sh" in f) == ("won", 1, 3, False), f"a two-seat race: {f}"
    i24 = one("1004", "2024-11-05")
    assert i24["k"] == "H|Rockingham|3" and i24["r"] == "won", f"the owner's match was not taken: {i24}"
    # A senator with a House race: both chambers on one tab, newest first once sorted.
    i26 = one("1004", "2026-11-03")
    assert i26["k"] == "S|5" and i26["r"] == "won", f"the senator's Senate race: {i26}"
    srt = BMEL.sort_rows(got["1004"])
    assert [r["k"] for r in srt] == ["S|5", "H|Rockingham|3"], f"the order: {[r['k'] for r in srt]}"
    # Not final, with a recount asked for: the member, the loser the rule is certain of, both open.
    d = one("1002", "2026-11-03")
    e = one("2002", "2026-11-03")
    assert (d["r"], d.get("rq"), e["r"], e.get("rq")) == ("open", 1, "open", 1), f"not final: {d} {e}"
    # A recounted race says so.
    p = one("1007", "2024-11-05")
    assert p["r"] == "won" and p.get("rc") == 1, f"a recounted race: {p}"
    # A tie: the member is shown, as tied.
    k = one("1006", "2026-11-03")
    assert k["r"] == "tie", f"a tie: {k}"
    # A member with no race on file has no row, so no tab; the others have a row each election.
    assert "1005" not in got, "a member with no race got a row"
    for mid, rs in got.items():
        assert len({r["d"] for r in rs}) == len(rs), f"{mid} has two rows in one election"
    # The owner's null keeps a certain loss off; her id shows an uncertain one.
    hand = {"matches": {"H|Rockingham|1": {"Bob Lowe": None, "Carl Young": "2003"}}, "not_final": {},
            "held": {}, "party": {}, "recount_deadline": "2024-11-13"}
    races_me, _rep = BME.members_elect(r24, sitting, former, districts, hand, "2026-11-10")
    rows, _rep2 = BMEL.election_rows("2024-11-05", r24, races_me, hand, roster,
                                     BME.People(sitting, former, BME.ballot_of(r24)))
    assert "2001" not in rows and rows["2003"][0]["r"] == "lost", (
        "the owner's matches did not settle a loss either way")
    # A held winner is on no row and takes no share from the rest.
    hand = {"matches": {}, "not_final": {}, "held": {"H|Rockingham|1": {"Ann Hart": "private"}},
            "party": {}, "recount_deadline": "2024-11-13"}
    races_me, _rep = BME.members_elect(r24, sitting, former, districts, hand, "2026-11-10")
    rows, _rep2 = BMEL.election_rows("2024-11-05", r24, races_me, hand, roster,
                                     BME.People(sitting, former, BME.ballot_of(r24)))
    assert "1001" not in rows and all("sh" not in r and "pl" not in r for r in rows["2001"]), (
        "a race with a held winner gave a share or a place")
    return "ok", (f"{sum(len(v) for v in got.values())} rows for {len(got)} members: a win, a certain "
                  "loss, two left off and listed, not final, a recount, a tie, both chambers, no "
                  "tab for a member with no race")


@check("build", "a member's Elections tab draws each race as the elections page's own card "
       "(build_elections.race_card, not a copy), headed by the election's day linked to the race, "
       "the member's row alone marked, a race not final with a recount asked for still saying so",
       needs=("build_member_elections", "build_members_elect", "build_elections"))
def _member_elections_cards(BMEL, BME, BE):
    """The owner, 18 November 2026: the tab "replacing it with the same chart layout"
    the elections pages draw. Ida Beck (1004) has two races, the 2026 Senate race not
    final with a recount asked for; each row's card is race_card's own with the
    member's row marked er-me, and app.js draws the cards, not the table."""
    sitting, former, districts, r24, r26 = _mel_world()
    roster = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"])
    got = {}
    for res, hand in (
            (r24, {"matches": {"H|Rockingham|3": {"Ida Beck": "1004"}}, "not_final": {},
                   "held": {}, "party": {}, "recount_deadline": "2024-11-13"}),
            (r26, {"matches": {}, "not_final": {"S|5": {"recount": True}},
                   "held": {}, "party": {}, "recount_deadline": "2026-11-06"})):
        races_me, _rep = BME.members_elect(res, sitting, former, districts, hand, "2026-11-10")
        rows, _rep2 = BMEL.election_rows(res["election"], res, races_me, hand, roster,
                                         BME.People(sitting, former, BME.ballot_of(res)))
        for mid, rs in rows.items():
            for r in rs:
                want = BE.race_card(r["k"], res["races"][r["k"]], races_me[r["k"]], res,
                                    BE.totals_notes(res), res["election"], hand,
                                    mine=BE.same_name(roster.members[mid]["name"]), anchor=False,
                                    inc=BMEL.incumbents(r["k"], res["races"][r["k"]], res["election"], roster,
                                                        {e["n"]: e for e in races_me[r["k"]]["elected"]},
                                                        hand["matches"].get(r["k"]) or {}))
                assert r.get("c") == want, f"{mid} {r['d']}: the tab's card is not race_card's"
                got.setdefault(mid, []).append(r)
    assert got, "no member has a row on the made-up court"
    for mid, rs in got.items():
        for r in rs:
            marked = re.findall(r'<li class="er-row er-me">(.*?)</li>', r["c"])
            assert len(marked) == 1 and BE.same_name(roster.members[mid]["name"]) in marked[0], (
                f"{mid} {r['d']}: {len(marked)} rows marked, not the member's own one")
            assert r["c"].startswith('<article class="er-race">'), (
                f"{mid}: the tab's card keeps the elections page's anchor")
    beck = BMEL.sort_rows(got["1004"])
    assert [(r["d"], r["k"]) for r in beck] == [("2026-11-03", "S|5"), ("2024-11-05", "H|Rockingham|3")], (
        f"Ida Beck's two races: {[(r['d'], r['k']) for r in beck]}")
    assert "Result not final" in beck[0]["c"] and "a recount was requested" in beck[0]["c"] \
        and "Result not final" not in beck[1]["c"], "the card of a race not final lost its recount line"
    # The elections page's own card is as it was: anchored, no row marked.
    page = BE.race_card("S|5", r26["races"]["S|5"], {}, r26, {}, "2026-11-03")
    assert page.startswith('<article class="er-race" id="r-s-5" data-towns="alpha | beta" data-band=') \
        and not re.search(r"\ber-me(?![\w-])", page), f"the elections page's card changed: {page[:120]}"
    # app.js draws the cards, newest first, each headed by its day linked to the race.
    html = _app_js("scope.renderMemberElections(" + json.dumps({"elections": beck}) + ")",
                   names=("renderMemberElections",))
    if html is None:
        return "skip", "node, app.js or the stub is not here (the cards were proven in Python)"
    heads = re.findall(r'<article class="er-race"><p class="er-when"><span class="er-kind er-kind-g">General election'
                       r'</span> <a href="([^"]+)">', html)
    assert heads == ["/elections/2026-11-03-general#r-s-5",
                     "/elections/2024-11-05-general#r-h-rockingham-3"], f"the cards' heads: {heads}"
    assert '<div class="er-cards er-stack">' in html and "<table" not in html and len(re.findall(r"\ber-me(?![\w-])", html)) == 2 \
        and "a recount was requested" in html, (f"the tab is not the two cards, each with its row marked: cards={'<div class=\"er-cards\">' in html} table={'<table' in html} marks={len(re.findall(r'er-me(?![\w-])', html))} recount={'a recount was requested' in html}")
    for want in ("The general elections on file in which this member is recorded",
                 "appears only where the name and the district match", "Secretary of State"):
        assert want in html, f"the tab lost its note: {want!r}"
    return "ok", (f"{sum(len(v) for v in got.values())} cards for {len(got)} members, each race_card's "
                  "own with the member's row alone marked; Ida Beck's two drawn newest first under "
                  "their days, the recount line kept, both notes kept, no table")


@check("build", "a member's Elections tab shows their primaries on their own party's ballot by the general "
       "cards' certain rule, the leaders marked Nominated, the label with no letter, another "
       "party's candidates left off and said, each primary before its year's general",
       needs=("build_member_elections", "build_elections"))
def _member_elections_primaries(BMEL, BE):
    """The owner, 19 November 2026, on the made-up court of _mel_world and a made-up State
    Primary of 8 September 2026: Dee Moss (sitting, Rockingham 2) and Ed Ford (who held it in
    2025-2026) each get the Republican primary's card, Moss marked Nominated, the label +14.3,
    the Democrat written in on that ballot left off and said; Ann Hart (R), with 3 votes on the
    Democratic ballot, gets nothing and nobody else's card names her; Fay Ives, printed with no
    party on the Democratic ballot, is not hers (she is R) and goes to the owner's list. The rows
    sort newest first, a year's general and then its primary; app.js heads a primary with its ballot and day,
    links it nowhere, and says where the primaries come from."""
    sitting, former, _d, _r24, _r26 = _mel_world()
    roster = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"])

    def cand(name, party, votes, most):
        return {"name": name, "party": party, "votes": votes, "write_in": False, "nominated": most}
    doc = {"election": "2026-09-08", "general": "2026-11-03", "races": {
        "R|H|Rockingham|2": {"party": "r", "seats": 1, "floterial": False, "towns": ["Beta"], "scatter": 2,
                             "candidates": [cand("Dee Moss", "r", 400, True), cand("Ed Ford", "r", 300, False),
                                            cand("Dan Dunn", "d", 5, False)]},
        "D|H|Rockingham|1": {"party": "d", "seats": 1, "floterial": False, "towns": ["Alpha"], "scatter": 0,
                             "candidates": [cand("Kim Dee", "d", 300, True), cand("Ann Hart", "r", 3, False)]},
        "D|H|Rockingham|3": {"party": "d", "seats": 2, "floterial": False, "towns": ["Gamma"], "scatter": 0,
                             "candidates": [cand("Lu Ray", "d", 500, True), cand("Fay Ives", "", 20, True)]}}}
    rows, report = BMEL.primary_rows("2026-09-08", doc, roster)
    assert sorted(rows) == ["1002", "2002"], f"the primary rows are for {sorted(rows)}, not Moss and Ford"
    moss, ford = rows["1002"][0], rows["2002"][0]
    assert (moss["st"], moss["pp"], moss["k"], moss["r"], moss["v"]) == ("primary", "R", "H|Rockingham|2",
                                                                         "most", 400), f"Moss's row: {moss}"
    assert (ford["r"], ford["v"]) == ("not", 300), f"Ford's row: {ford}"
    card = moss["c"]
    assert '<span class="chip er-mg">+14.3</span>' in card and 'Dee Moss <span class="mtag">(R)</span>' in card \
        and card.count('<span class="er-ck" title="Nominated in this primary">') == 1 and "Elected" not in card \
        and ">Nominated</span>" not in card.replace('class="sr">Nominated</span>', ""), f"Moss's card: {card}"
    assert "Dan Dunn" not in card and "1 candidate of another party, with 5 votes, is not shown." in card, (
        f"the Democrat written in on the Republican ballot: {card[-300:]}")
    assert "Most votes by <b>100 votes</b>.</p>" in card and "would have changed" not in card, (
        f"the figures of a primary: {card}")
    low = re.sub(r"<[^>]+>", " ", " ".join(r["c"] for rs in rows.values() for r in rs)).lower()
    assert low.count("nominat") == low.count(" nominated ") == 2 and "won by" not in low \
        and "most votes " not in low.replace("most votes by", ""), (
        "a primary's card says nominated other than on its nominee's chip, or won, or Most votes")
    assert any(x[2] == "Fay Ives" and "not of it" in x[4] for x in report), f"Fay Ives is not listed: {report}"
    order = BMEL.sort_rows([{"d": "2024-11-05", "k": "H|A|1"}, {"d": "2026-09-08", "k": "H|A|1", "st": "primary"},
                            {"d": "2024-09-10", "k": "H|A|1", "st": "primary"}, {"d": "2026-11-03", "k": "S|5"}])
    assert [r["d"] for r in order] == ["2026-11-03", "2026-09-08", "2024-11-05", "2024-09-10"], (
        f"the order: {[r['d'] for r in order]}")
    html = _app_js("scope.renderMemberElections(" + json.dumps({"elections": [moss]}) + ")",
                   names=("renderMemberElections",))
    if html is None:
        return "ok", "the rows and cards held in Python; node, app.js or the stub is not here for the tab"
    assert '<p class="er-when"><span class="er-kind er-kind-p">Republican primary</span> ' in html \
        and "/elections/2026-09-08" not in html and "<a " not in re.search(r'<p class="er-when">.*?</p>', html).group(0), (
        f"the primary's head: {html[:600]}")
    assert "marks a candidate elected, or, in a primary, nominated." in html and "State Primary results files: 2026" in html \
        and "shown on the elections pages" not in html, f"the tab's notes for a primary: {html[-700:]}"
    return "ok", ("Moss and Ford on the Republican ballot, Moss Nominated at +14.3, the written-in Democrat "
                  "left off and said, Hart on the other ballot and Ives with no party not shown, a "
                  "year's general and then its primary, the tab's head and notes")


@check("build", "a primary's card marks each candidate who takes one of its seats Nominated, never Most votes, "
       "on a member's Elections tab and a town tab alike; a general's winners stay Elected",
       needs=("build_elections", "town_elections"))
def _primary_nominees_say_nominated(BE, TE):
    """The owner, 20 November 2026, from the live site: Hillsborough 10's Democratic primary of
    2026, three seats, tagged each of its three nominees "Most votes"; she chose "Nominated".
    On a made-up primary of that shape (three seats, four candidates, three marked "nominated"
    by the reader): its card (build_elections.race_card with primary=) says Nominated on the
    three and on nobody else, and Most votes on no chip; the same race as a general, its three
    winners drawn, says Elected three times and Nominated never; and a town tab's special
    primary (town_elections.race_card, its one leader "most") says Nominated."""
    def cand(name, votes, nominated):
        return {"name": name, "party": "d", "votes": votes, "write_in": False, "nominated": nominated}
    race = {"party": "d", "seats": 3, "floterial": False, "towns": ["Alpha"], "scatter": 0,
            "candidates": [cand("Ana Hill", 900, True), cand("Kit Lane", 800, True),
                           cand("Mo Jay", 700, True), cand("Ty Last", 100, False)]}
    doc = {"election": "2026-09-08", "general": "2026-11-03", "races": {"D|H|Rockingham|9": race}}
    card = BE.race_card("H|Rockingham|9", race, {}, doc, {}, "2026-09-08", {}, anchor=False, primary="D")
    # Since 25 November 2026 the word is the check mark's (build_elections.mark), its own
    # column's, hidden in it and in its title: _election_check_marks holds the mark itself.
    chips = re.findall(r'<li class="er-row[^"]*">.*?</li>', card, re.S)
    marked = [re.search(r'translate="no">(?:<a [^>]*>)?([^<]+)', r).group(1).strip() for r in chips
              if '<span class="er-ck" title="Nominated in this primary">' in r and 'class="sr">Nominated<' in r]
    assert marked == ["Ana Hill", "Kit Lane", "Mo Jay"], f"the primary's Nominated marks: {marked}"
    assert "Most votes</span>" not in card and "Elected" not in card, (
        f"a primary's card still says Most votes, or Elected: {card}")
    general = dict(race, candidates=[dict(c, elected=c["nominated"]) for c in race["candidates"]])
    me = {"seats": 3, "elected": [{"n": c["name"]} for c in general["candidates"] if c["elected"]]}
    gcard = BE.race_card("H|Rockingham|9", general, me, {"election": "2026-11-03", "races": {}}, {},
                         "2026-11-03", anchor=False)
    assert gcard.count('<span class="er-ck" title="Elected">') == 3 and "Nominated" not in gcard, (
        f"a general's card: {gcard}")
    town = TE.race_card({"key": "H|Rockingham|9", "name": "State House, Rockingham 9", "seats": 1, "href": "",
                         "scatter": 0, "unopposed": False,
                         "cands": [{"name": "Ana Hill", "party": "d", "votes": 9, "most": True, "slug": ""},
                                   {"name": "Ty Last", "party": "d", "votes": 1, "most": False, "slug": ""}]},
                        primary=True)
    # A town tab's card takes the same mark since 25 November 2026 (_town_election_cards).
    assert (town.count('<span class="er-ck" title="Nominated in this primary">') == 1
            and town.count('<span class="sr">Nominated</span>') == 1 and "Most votes" not in town
            and '<span class="chip">Nominated</span>' not in town), f"a town tab's special primary: {town}"
    return "ok", ("a three-seat primary's three nominees Nominated and nobody Most votes; the same race as a "
                  "general, Elected three times; a town tab's special primary, its leader Nominated")


@check("build", "a race card marks its winners, or a primary's nominees, with one check mark in a column of its "
       "own at the start of each row -- Elected or Nominated hidden in it and in its title, in Spanish on a "
       "Spanish tab -- in place of the chips; the opening sentence of the elections page and the tab says "
       "what it means, where a card draws one", needs=("build_elections",))
def _election_check_marks(BE):
    """The owner on the bench, 25 November 2026: "Check marks in place of the Elected and
    Nominated chips: Yes, check marks"; "one mark for both Elected and Nominated: One mark";
    "in their own column, or after the name: Own column (E)" -- draft E of the mock, which
    says what the mark means in the opening sentence and in no note under the cards. On
    made-up races drawn by build_elections.race_card:

    - a general of two seats and three candidates, unopposed write-ins on a race of one: each
      row opens with a cell of its own (.er-ckc, before the name's), the two winners' holding
      the one mark, titled Elected with Elected hidden in it, every other row's cell empty,
      the write-ins' row too; no chip says Elected or Nominated; the list is .er-ckcol;
    - a primary of three seats: its three nominees marked, titled "Nominated in this
      primary", Nominated hidden; nothing marked Elected;
    - a race not final and a tie: no mark, the tie's chip kept;
    - app.css: the row's three columns, the first a fixed width, the bar under the second
      and third; the mark in the ink, its drawing in the text's own colour (currentColor),
      which forced colours keep;
    - the elections page's lead says "A check ... marks each candidate elected." where a
      card carries a mark, with the card's own drawing, and not where none does;
    - the tab in node: the intro says a check marks a candidate elected, or, in a primary,
      nominated -- elected alone where no primary is on the tab, nothing where no card has
      a mark -- with the cards' own drawing; on a Spanish page the mark's word and title
      and the sentence are the catalog's Spanish, and an English page's cards are as they
      came."""
    def race(seats, *cands, scatter=0):
        rows = [dict({"name": c[0], "party": c[1], "votes": c[2], "write_in": False, "elected": c[3]},
                     **(c[4] if len(c) > 4 else {})) for c in cands]
        return {"seats": seats, "floterial": False, "towns": ["Alpha"], "scatter": scatter, "candidates": rows}

    def card(key, r, elected=(), primary="", not_final=0):
        me = {"seats": r["seats"], "elected": [{"n": BE.same_name(n)} for n in elected], "not_final": not_final}
        return BE.race_card(key, r, me, {}, {}, "2026-11-03", anchor=False, primary=primary)

    def cells(c):
        """[(the row's first cell, the name in its chip, or Write-ins)] in order."""
        out = []
        for li in re.findall(r'<li class="er-row[^"]*">(.*?)</li>', c, re.S):
            m = re.match(r'<span class="er-ckc">(.*?)</span><span class="er-who">', li, re.S)
            assert m, f"a row does not open with its mark's own cell: {li[:160]}"
            who = re.search(r'translate="no">(?:<a [^>]*>)?([^<]+?) <span class="mtag">', li)
            out.append((m.group(1), who.group(1) if who else "Write-ins"))
        return out
    elected = ('<span class="er-ck" title="Elected">' + BE.CHECK_SVG + '<span class="sr">Elected</span></span>')
    nominated = ('<span class="er-ck" title="Nominated in this primary">' + BE.CHECK_SVG
                 + '<span class="sr">Nominated</span></span>')
    gen = card("H|Belknap|2", race(2, ("Gus Gale", "d", 2250, True), ("Hal Hart", "r", 2220, True),
                                   ("Ike Ives", "r", 2187, False)), elected=("Gus Gale", "Hal Hart"))
    assert cells(gen) == [(elected, "Gus Gale"), (elected, "Hal Hart"), ("", "Ike Ives")], f"the general: {cells(gen)}"
    assert '<ul class="er-rows er-ckcol">' in gen and "chip\">Elected" not in gen and "Nominated" not in gen, gen
    alone = card("H|Belknap|3", race(1, ("Kit Kaye", "d", 1639, True), scatter=12), elected=("Kit Kaye",))
    assert cells(alone) == [(elected, "Kit Kaye"), ("", "Write-ins")], f"an unopposed race and its write-ins: {cells(alone)}"
    prim = card("H|Belknap|4", race(3, ("Ana Hill", "d", 900, False, {"nominated": True}),
                                    ("Kit Lane", "d", 800, False, {"nominated": True}),
                                    ("Mo Jay", "d", 700, False, {"nominated": True}),
                                    ("Ty Last", "d", 100, False, {"nominated": False})), primary="D")
    assert cells(prim) == [(nominated, "Ana Hill"), (nominated, "Kit Lane"), (nominated, "Mo Jay"), ("", "Ty Last")], (
        f"the primary: {cells(prim)}")
    assert "Elected" not in prim and "chip\">Nominated" not in prim, prim
    early = card("H|Belknap|2", race(1, ("Lu Lane", "r", 400, True), ("Mo Moss", "d", 380, False)), not_final=1)
    tie = card("S|9", race(1, ("Ned Nye", "d", 700, None), ("Oz Orr", "r", 700, None)))
    assert 'class="er-ck"' not in early + tie and tie.count('<span class="chip">Tied for the last seat</span>') == 2, (
        f"a race not final or a tie is marked: {early} {tie}")
    for c in (gen, alone, prim, early, tie):
        assert not re.search(r'<span class="chip">(Elected|Nominated)</span>', c), f"a chip is left: {c}"
    # The stylesheet: the column, the bar under it, the mark in the ink.
    css = _source(Path("src/pages/app.css")).replace(" ", "")
    col = re.search(r"\.er-rows\.er-ckcol\.er-row\{([^}]*)\}", css)
    assert col and re.search(r"grid-template-columns:\d+(?:\.\d+)?rem\S*minmax\(0,1fr\)auto", col.group(1)), (
        f"app.css draws no column for the mark: {col and col.group(1)}")
    assert re.search(r"\.er-rows\.er-ckcol\.er-b\{grid-column:2/-1\}", css), "the bar does not run under the name and count"
    mk = re.search(r"\.er-ck\{([^}]*)\}", css)
    svg = re.search(r"\.er-cksvg\{([^}]*)\}", css)
    assert mk and "color:var(--ink)" in mk.group(1) and svg and "stroke:currentColor" in svg.group(1) \
        and "fill:none" in svg.group(1), f"the mark is not drawn in the ink: {mk and mk.group(1)} {svg and svg.group(1)}"
    # The elections page says what the mark means where it draws one.
    res = {"election": "2026-11-03", "term": "2027-2028",
           "races": {"H|Belknap|2": race(1, ("Lu Lane", "r", 400, True), ("Mo Moss", "d", 380, False))},
           "_source": [{"file": "made-up.xlsx", "saved": "2026-11-05"}], "_notes": []}
    final = BE.page_body("2026-11-03", res, {"H|Belknap|2": {"seats": 1, "elected": [{"n": "Lu Lane"}],
                                                            "not_final": 0}}, {}, {}, "site", [], settled=True)
    lead = re.search(r'<p class="lead">(.*?)</p>', final, re.S).group(1)
    assert lead.endswith(" A check " + BE.CHECK_SVG + " marks each candidate elected."), f"the page's lead: {lead}"
    open_ = BE.page_body("2026-11-03", res, {"H|Belknap|2": {"seats": 1, "elected": [], "not_final": 1}}, {}, {},
                         "site", [], settled=False)
    assert "marks each candidate elected" not in open_ and 'class="er-ck"' not in open_, "a page with no mark explains one"
    # The tab, in node.
    import i18n
    es = i18n.catalog("es")["strings"]
    keys = ("race.won", "race.nominated", "race.nominated_t", "race.intro_check", "race.intro_check_p")
    words = {k: es[k]["es"] for k in keys}
    g = {"d": "2026-11-03", "k": "H|Belknap|2", "a": "r", "r": "won", "v": 1, "s": 2, "c": gen}
    p = {"d": "2026-09-08", "k": "H|Belknap|4", "a": "r", "r": "most", "v": 1, "s": 3, "c": prim, "st": "primary",
         "pp": "D"}
    e = {"d": "2026-11-03", "k": "H|Belknap|2", "a": "r", "r": "open", "v": 1, "s": 1, "c": early}
    got = _app_js("(()=>{const t=x=>scope.renderMemberElections({elections:x});"
                  "const en=[t(" + json.dumps([g, p]) + "),t(" + json.dumps([g]) + "),t(" + json.dumps([e]) + ")];"
                  "window.GR_WORDS=" + json.dumps(words, ensure_ascii=False) + ";window.GR_LANG='es';"
                  "const es=t(" + json.dumps([g, p]) + ");delete window.GR_WORDS;delete window.GR_LANG;"
                  "return [en,es];})()", names=("renderMemberElections",))
    if got is None:
        return "ok", "the marks, the stylesheet and the page held in Python; node, app.js or the stub is not here"
    (both, only, none), sp = got
    intro = lambda h: re.search(r'<p class="src">(.*?)</p>', h, re.S).group(1)
    assert intro(both).endswith(" A check " + BE.CHECK_SVG + " marks a candidate elected, or, in a primary, "
                                "nominated.") and intro(only).endswith(" A check " + BE.CHECK_SVG
                                                                      + " marks a candidate elected."), (
        f"the tab's opening sentence: {intro(both)[-200:]} / {intro(only)[-120:]}")
    assert "A check" not in intro(none), f"a tab with no mark explains one: {intro(none)}"
    assert gen[gen.index(">") + 1:] in both and prim[prim.index(">") + 1:] in both, "the English tab changed a card"
    want_g = f'<span class="er-ck" title="{words["race.won"]}">{BE.CHECK_SVG}<span class="sr">{words["race.won"]}</span>'
    want_p = (f'<span class="er-ck" title="{words["race.nominated_t"]}">{BE.CHECK_SVG}<span class="sr">'
              f'{words["race.nominated"]}</span>')
    assert sp.count(want_g) == 2 and sp.count(want_p) == 3 and 'title="Elected"' not in sp \
        and "Nominated" not in sp, f"the Spanish tab's marks: {sp[:1500]}"
    assert words["race.intro_check_p"].replace("{mark}", BE.CHECK_SVG) in sp, "the Spanish tab's opening sentence"
    return "ok", ("a general's two winners and a primary's three nominees marked in their own first cell, titled and "
                  "hidden Elected or Nominated, every other cell empty, no chip left, a race not final and a tie "
                  "unmarked; the column, the bar and the ink in app.css; the page's lead and the tab's intro say "
                  "what it means only where it is drawn; the tab's marks and sentence in Spanish")


@check("build", "a primary's card links each nominee who is a member to their page, by the certain rule, as a "
       "general's card links its winners; a candidate who lost links nowhere on either",
       needs=("build_member_elections", "build_elections"))
def _primary_nominees_link(BMEL, BE):
    """The owner, 20 November 2026, from the live site: on a primary's card a sitting member's chip
    was a plain name, where a general's card links its winners to their pages. A general links a
    winner members_elect places (chip_slug) and never a loser, an incumbent who lost included; a
    primary's card now does the same with its nominees (nominee_links: "nominated": true and
    placed by the certain rule). On a made-up court (Wayne Burton, Loren Selig and Cy Out,
    Democrats sitting for Rockingham 9), a two-seat primary: "Wayne M. Burton" and Loren Selig,
    nominated, link to their pages on every card of the race; Cy Out, a member who lost, and Ann
    Nu, nobody's, do not; the same three as a general, Burton and Selig elected: the winners link
    and Cy Out, marked an incumbent, does not. (A special primary's nominee: Bea Zane in
    _member_elections_specials.)"""
    def dem(*a):
        return dict(_mel_member(*a), party="D")
    sitting = [dem("3001", "Burton", "Wayne", "H", "Rockingham", "9"), dem("3002", "Selig", "Loren", "H", "Rockingham", "9"),
               dem("3004", "Out", "Cy", "H", "Rockingham", "9")]
    roster = BMEL.Roster(sitting, [], ["2025-2026", "2023-2024"], rolls=_mel_rolls(BMEL, house=("3001", "3002", "3004")))

    def cand(name, votes, nominated):
        return {"name": name, "party": "d", "votes": votes, "write_in": False, "nominated": nominated}
    race = {"party": "d", "seats": 2, "floterial": False, "towns": ["Alpha"], "scatter": 0,
            "candidates": [cand("Wayne M. Burton", 900, True), cand("Loren Selig", 800, True),
                           cand("Cy Out", 100, False), cand("Ann Nu", 50, False)]}
    doc = {"election": "2026-09-08", "general": "2026-11-03", "races": {"D|H|Rockingham|9": race}}
    rows, _rep = BMEL.primary_rows("2026-09-08", doc, roster)
    assert sorted(rows) == ["3001", "3002", "3004"], f"the primary's rows: {sorted(rows)}"

    def linked(card):
        return re.findall(r'<a href="legislator/([^"]+)">', card)
    for mid in ("3001", "3002", "3004"):
        card = rows[mid][0]["c"]
        assert linked(card) == ["wayne-burton", "loren-selig"], f"{mid}'s card links {linked(card)}"
        assert '<span class="mchip p-D" translate="no"><a href="legislator/wayne-burton">Wayne M. Burton' in card, (
            "a nominee's chip is not the general's chip with its link")
        # Unlinked: the name straight inside the chip, no link round it (an incumbent's asterisk
        # follows the party inside the chip since 25 November 2026).
        assert 'translate="no">Cy Out <span class="mtag">(D)</span>' in card, "the member who lost is linked"
    general = dict(race, candidates=[dict(c, elected=c["nominated"]) for c in race["candidates"]])
    me = {"seats": 2, "elected": [{"n": "Wayne M. Burton", "id": "3001", "s": "wayne-burton"},
                                  {"n": "Loren Selig", "id": "3002", "s": "loren-selig"}]}
    inc = BMEL.incumbents("H|Rockingham|9", general, "2026-11-03", roster, {e["n"]: e for e in me["elected"]})
    gcard = BE.race_card("H|Rockingham|9", general, me, {"election": "2026-11-03", "races": {}}, {}, "2026-11-03",
                         anchor=False, inc=inc)
    assert linked(gcard) == ["wayne-burton", "loren-selig"] and "Cy Out" in inc, (
        f"a general's card links {linked(gcard)}, marks {sorted(inc)}")
    return "ok", ("a primary's two nominees linked on every card of the race, the member who lost and a "
                  "stranger not; a general's the same: its winners linked, its incumbent who lost not")


@check("build", "a member's Elections tab has a heading for each election cycle, strictly newest first: a "
       "cycle's general, then its primary; a tab with no primary is one column of race cards",
       needs=("build_member_elections",))
def _member_elections_cycles(BMEL):
    """The owner, 19 November 2026 (twice: the order was corrected the same day). Three rows given
    in a muddle -- 2024's primary, 2026's general, 2024's general -- are sorted by sort_rows and
    drawn by app.js: a heading "2026" over 2026's general, a heading "2024" over 2024's primary
    and general (side by side since 21 November 2026: _member_elections_pairs). The same tab
    without its primary is a stacked list under each heading, and app.css draws a stacked list
    in one column at every width (.er-cards.er-stack, which no later rule or media query
    undoes)."""
    def row(d, k, st=None):
        r = {"d": d, "k": k, "a": "r-" + d, "r": "won", "v": 1, "s": 1,
             "c": f'<article class="er-race"><div class="er-hd"><h3>{d}</h3></div></article>'}
        if st:
            r.update(st=st, pp="D")
        return r
    rows = BMEL.sort_rows([row("2024-09-10", "H|Strafford|15", "primary"), row("2026-11-03", "H|Strafford|21"),
                           row("2024-11-05", "H|Strafford|15")])
    assert [r["d"] for r in rows] == ["2026-11-03", "2024-11-05", "2024-09-10"], f"the order: {[r['d'] for r in rows]}"
    html = _app_js("scope.renderMemberElections(" + json.dumps({"elections": rows}) + ")",
                   names=("renderMemberElections",))
    css = _source(Path("src/pages/app.css"))
    rules = re.findall(r"([^{}]*\.er-stack[^{}]*)\{([^}]*)\}", css)
    assert rules and all("grid-template-columns:minmax(0,1fr)" in body.replace(" ", "") for _s, body in rules
                         if "grid-template-columns" in body) and any(
        "grid-template-columns" in b for _s, b in rules), f"app.css's stacked list: {rules}"
    for m in re.finditer(r"@media[^{]*\{", css):
        depth, i = 1, m.end()
        while depth and i < len(css):
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        assert ".er-stack" not in css[m.end():i], f"a media query changes the stacked list: {m.group(0)}"
    if html is None:
        return "ok", "the order and the one column held; node, app.js or the stub is not here for the tab"
    got = re.findall(r'<h3 class="er-cycle">(\d{4})</h3><div class="er-cards er-pairs">(.*?)</div>(?=<h3|<p|\s)', html, re.S)
    assert [(y, re.findall(r"<h3>([\d-]+)</h3>", body)) for y, body in got] == [
        ("2026", ["2026-11-03"]), ("2024", ["2024-09-10", "2024-11-05"])], f"the cycles: {got}"
    one = _app_js("scope.renderMemberElections(" + json.dumps({"elections": [r for r in rows if not r.get("st")]})
                  + ")", names=("renderMemberElections",))
    got = re.findall(r'<h3 class="er-cycle">(\d{4})</h3><div class="er-cards er-stack">(.*?)</div>(?=<h3|<p|\s)', one, re.S)
    assert [(y, re.findall(r"<h3>([\d-]+)</h3>", body)) for y, body in got] == [
        ("2026", ["2026-11-03"]), ("2024", ["2024-11-05"])], f"the cycles with no primary: {got}"
    assert one.count('class="er-cards"') == 0 and one.count("er-stack") == 2 and "er-pairs" not in one, (
        "a tab with no primary is not stacked")
    return "ok", ("2026's general under 2026; 2024's primary and general under 2024; with no primary, each "
                  "cycle a stacked list, one column at every width")


@check("build", "a member's Elections tab draws each primary in the left column beside its general in the right, "
       "a special primary beside its special, a cycle with one of the two keeping it in its own column; one "
       "column on a phone, the primary first; a tab with no primary one column the full width",
       needs=("build_member_elections",))
def _member_elections_pairs(BMEL):
    """The owner, 21 November 2026: "group the primary and the general election in two columns
    side by side so that the left is the primary and the right is the general", and, of a cycle
    with only one of the two, "Keep the columns aligned down the page." Made-up rows, sorted by
    sort_rows and drawn by app.js: 2026's general alone (its primary not on file); under 2024
    the special of March 2026 and its special primary, then 2024's general and its primary; 2022's
    primary alone (lost) and a primary of another race the same year, which pairs with nothing.
    Each cycle is one grid of cells read two by two: primary, general. A cell with no card is an
    empty er-gap. app.css draws the grid in two columns, and in one on a phone with the empty
    cells hidden, so the primary stands first. A tab with no primary is the one column it was."""
    def row(d, k, st=None, cy=None, pp="D"):
        r = {"d": d, "k": k, "a": "r-" + d, "r": "won", "v": 1, "s": 1,
             "c": f'<article class="er-race"><div class="er-hd"><h3>{d} {k}</h3></div></article>'}
        if st:
            r.update(st=st, pp=pp)
        if cy:
            r["cy"] = cy
        return r
    rows = BMEL.sort_rows([
        row("2024-09-10", "H|Strafford|15", "primary"), row("2026-11-03", "H|Strafford|21"),
        row("2024-11-05", "H|Strafford|15"), row("2026-03-10", "H|Carroll|7", "special", "2024"),
        row("2026-01-20", "H|Carroll|7", "special-primary", "2024"), row("2022-09-13", "H|Strafford|15", "primary"),
        row("2022-11-08", "H|Strafford|9"), row("2020-09-08", "H|Strafford|15", "primary")])
    html = _app_js("scope.renderMemberElections(" + json.dumps({"elections": rows}) + ")",
                   names=("renderMemberElections",))
    css = _source(Path("src/pages/app.css"))
    two = re.findall(r"(?<![\w-])\.er-cards\.er-pairs\{([^}]*)\}", css)
    assert two and "grid-template-columns:repeat(2,minmax(0,1fr))" in two[0].replace(" ", ""), (
        f"app.css draws no two columns for a pair: {two}")
    phone = re.search(r"@media \(max-width:45em\)\{\.er-cards\.er-pairs\{grid-template-columns:minmax\(0,1fr\)\}"
                      r"\.er-gap\{display:none\}\}", css.replace(" {", "{"))
    assert phone, "app.css does not draw a pair in one column on a phone, its empty cells hidden"
    if html is None:
        return "ok", "app.css's two columns and the phone's one held; node, app.js or the stub is not here for the tab"
    blocks = re.findall(r'<h3 class="er-cycle">(\d{4})</h3><div class="er-cards er-pairs">(.*?)</div>(?=<h3 class|\s*<p)',
                        html, re.S)

    def cells(body):
        return [m.group(1) or "-" for m in re.finditer(
            r'<article class="er-race">(?:<p class="er-when">.*?</p>)?<div class="er-hd"><h3>([^<]+)</h3>|'
            r'<div class="er-gap" aria-hidden="true">', body)]
    got = [(y, cells(b)) for y, b in blocks]
    want = [("2026", ["-", "2026-11-03 H|Strafford|21"]),
            ("2024", ["2026-01-20 H|Carroll|7", "2026-03-10 H|Carroll|7",
                      "2024-09-10 H|Strafford|15", "2024-11-05 H|Strafford|15"]),
            ("2022", ["-", "2022-11-08 H|Strafford|9", "2022-09-13 H|Strafford|15", "-"]),
            ("2020", ["2020-09-08 H|Strafford|15", "-"])]
    assert got == want, f"the pairs, primary then general, cycle by cycle: {got}"
    assert "er-stack" not in html and len(blocks) == 4, "a tab with a primary is still one column somewhere"
    plain = [r for r in rows if not r.get("st", "").endswith("primary")]
    one = _app_js("scope.renderMemberElections(" + json.dumps({"elections": plain}) + ")",
                  names=("renderMemberElections",))
    assert "er-pairs" not in one and "er-gap" not in one and one.count('<div class="er-cards er-stack">') == 3, (
        f"a tab with no primary is not one column the full width: {one[:400]}")
    return "ok", ("primary left and general right in every pair, a special primary beside its special, a lone "
                  "general or primary in its own column with the other cell empty, a primary of another race "
                  "unpaired; two columns, one on a phone with the empty cells hidden; no primary, one column")


@check("build", "each card on a member's Elections tab is headed by its kind in a label of its own -- General "
       "election, the party's primary, Special election, Special primary -- a primary's in another colour than "
       "a general's, then its day, linked to the election's page where one is on hand: a general's to its race on "
       "the elections page, a special's and its primary's both to the Secretary of State's page of the special, "
       "a State Primary's nowhere", needs=("build_member_elections",))
def _election_card_heads(BMEL):
    """The owner on the bench, 25 November 2026: "it would be good to make the primary and general
    labels more obvious. Also sometimes the general election has a link but the primary doesn't."
    Why the primary had none: a general's card linked its day to its race on the elections page,
    and nothing else did -- no page of the State Primaries is on this site, and the primary files
    on hand (collected/primary_<year>.json, each _source's "url" null) carry no address of the
    Secretary of State's results page; a special and its primary had the Secretary of State's page
    of the special ("u", the page that gives both) and linked it only in the source line. Now, on
    made-up rows drawn by app.js renderMemberElections in node: each card's head opens with its
    kind (electionKind), General election and Special election in the general's colour
    (er-kind-g), the Democratic and the Republican primary and a special primary in the
    primary's (er-kind-p); the general's day links to /elections/<day>-general#<race>, a
    special's and its special primary's to "u", a special with no "u" and a State Primary
    nowhere; app.css draws the kind in the label role (the label size, capitals, spaced), with
    a bar, in two colours that differ; and on a Spanish page each kind is the catalog's
    Spanish."""
    def row(d, k, st=None, **more):
        r = {"d": d, "k": k, "a": "r-" + k.replace("|", "-").lower(), "r": "won", "v": 1, "s": 1,
             "c": f'<article class="er-race"><div class="er-hd"><h3>{d}</h3></div></article>'}
        if st:
            r["st"] = st
        r.update(more)
        return r
    rows = BMEL.sort_rows([
        row("2026-11-03", "H|Coos|7"), row("2026-09-08", "H|Coos|7", "primary", pp="D"),
        row("2026-03-10", "H|Carroll|7", "special", cy="2024", u="https://example.org/sp/a"),
        row("2026-01-20", "H|Carroll|7", "special-primary", pp="D", cy="2024", u="https://example.org/sp/a"),
        row("2024-11-05", "H|Coos|5"), row("2024-09-10", "H|Coos|5", "primary", pp="R"),
        row("2023-05-16", "H|Hillsborough|3", "special", cy="2022")])
    import i18n
    es = i18n.catalog("es")["strings"]
    keys = ("cal.kd.general_election", "race.primary_d", "race.primary_r", "race.special", "race.special_primary_d")
    words = {k: es[k]["es"] for k in keys}
    got = _app_js("(()=>{const m={elections:" + json.dumps(rows) + "};const en=scope.renderMemberElections(m);"
                  "window.GR_WORDS=" + json.dumps(words, ensure_ascii=False) + ";window.GR_LANG='es';"
                  "const es=scope.renderMemberElections(m);delete window.GR_WORDS;delete window.GR_LANG;"
                  "return [en,es];})()", names=("renderMemberElections",))
    css = _source(Path("src/pages/app.css")).replace(" ", "")
    kind = re.search(r"(?<![\w-])\.er-kind\{([^}]*)\}", css)
    g, p = re.search(r"\.er-kind-g\{color:([^;}]+)", css), re.search(r"\.er-kind-p\{color:([^;}]+)", css)
    assert kind and "var(--t-label)" in kind.group(1) and "text-transform:uppercase" in kind.group(1) \
        and "letter-spacing" in kind.group(1) and "border-left:3pxsolidcurrentColor" in kind.group(1), (
            f"app.css does not draw the kind in the label role, with a bar: {kind and kind.group(1)}")
    assert g and p and g.group(1) != p.group(1), f"a primary's label is a general's colour: {g and g.group(1)}"
    if got is None:
        return "ok", "app.css's label held; node, app.js or the stub is not here for the tab"
    en, sp = got
    heads = re.findall(r'<p class="er-when"><span class="er-kind (er-kind-[gp])">([^<]+)</span> (.*?)</p>', en)
    found = [(c, w) for c, w, _day in heads]
    links = [re.findall(r'<a href="([^"]+)">', day) for _c, _w, day in heads]
    assert found == [
        ("er-kind-p", "Democratic primary"), ("er-kind-g", "General election"),
        ("er-kind-p", "Special primary (Democratic)"), ("er-kind-g", "Special election"),
        ("er-kind-p", "Republican primary"), ("er-kind-g", "General election"),
        ("er-kind-g", "Special election")], f"the cards' kinds, primary then general cycle by cycle: {found}"
    assert links == [[], ["/elections/2026-11-03-general#r-h-coos-7"], ["https://example.org/sp/a"],
                     ["https://example.org/sp/a"], [], ["/elections/2024-11-05-general#r-h-coos-5"], []], (
        f"the days' links: {links}")
    sheads = re.findall(r'<span class="er-kind er-kind-[gp]">([^<]+)</span>', sp)
    assert sheads == [words["race.primary_d"], words["cal.kd.general_election"], words["race.special_primary_d"],
                      words["race.special"], words["race.primary_r"], words["cal.kd.general_election"],
                      words["race.special"]], f"the Spanish tab's kinds: {sheads}"
    return "ok", ("each card headed by its kind, a primary's label in its own colour, the label role in app.css; a "
                  "general's day linked to its race, a special's and its primary's to the Secretary of State's page, "
                  "a State Primary's and a special with no page linked nowhere; the kinds in Spanish")


@check("build", "a member's Elections tab shows a special election and its primary under the cycle of the "
       "term whose seat it filled, by date, strictly newest first -- the March 2026 special under 2024, "
       "above that cycle's general -- headed Special election and Special primary, by the same cards, "
       "margin and certain rule, and links to no elections page of the site",
       needs=("build_member_elections",))
def _member_elections_specials(BMEL):
    """The owner, 19 November 2026 ("Yes to all 9" of reports/money-specials-design/
    specials-and-upcoming.md, A2, A5.4 and A5.5), on a made-up court and a made-up
    collected/specials.json in the reader's shapes: Bea Zane (sitting, Carroll 7) won the special
    of 10 March 2026 (2,207 to 2,042; Ned Old, who held the seat in 2015-2016 only, 30, is
    nobody's: too far from the term) after the Democratic special primary of 20 January; Max
    Teller (a former member, Coos 5) is printed "Max D. Teller" on the Coos 5 special, which is
    not his name letter for letter, so it is on nobody's tab and goes to the owner's list; a
    candidate printed as the roster's Bea Zane in another district gets nothing.

    Zane's rows: the special (st special, cy 2024, Elected, D+3.9, the margin's rule) and its
    primary (st special-primary, Nominated, Unopposed); sorted with her 2026 general, 2024
    general and 2024 primary, the order is 2026's general, then under 2024 the special, its
    primary, the 2024 general and its primary. app.js draws headings 2026 and 2024 in that order,
    heads the cards "Special election" and "Special primary (Democratic)", each day linked to the
    Secretary of State's page of the special and to no elections page of this site, says a tie's
    re-run, and names the Secretary of State's page in its sources.
    Nothing on a card says whom the winner replaced."""
    sitting = [_mel_member("5001", "Zane", "Bea", "H", "Carroll", "7")]
    former = [_mel_member("5002", "Teller", "Max", "H", "Coos", "5", "former", ["2025-2026"]),
              _mel_member("5003", "Old", "Ned", "H", "Carroll", "7", "former", ["2015-2016"])]
    roster = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"])
    sp = "2026-03-10.special.house.carroll-7"
    pr = "2026-01-20.primary-d.house.carroll-7"
    c5 = "2025-11-04.special.house.coos-5"

    def x(contest, name, party, votes, **more):
        return dict({"candidacy": f"{contest}.{name.lower().replace(' ', '-')}", "contest": contest,
                     "printed": name, "party": party, "votes": votes, "person": None, "source": "m"}, **more)
    doc = {"_source": [{"file": "records/sources/specials/a.txt", "address": "https://example.org/sp/a"},
                       {"file": "records/sources/specials/b.txt", "address": "https://example.org/sp/b"}],
           "contest": [
               {"contest": c5, "election": "2025-11-04", "stage": "special", "office": "house",
                "district": "house:2022:coos-5", "seats": 1, "term": "2025-2026", "recounted": "2025-11-10",
                "keys": {"results": "H|Coos|5"}, "source": "records/sources/specials/b.txt"},
               {"contest": sp, "election": "2026-03-10", "stage": "special", "office": "house",
                "district": "house:2022:carroll-7", "seats": 1, "term": "2025-2026",
                "cause": {"kind": "tie", "resolution": "House Resolution 6", "of": "2024-11-05.general.house.carroll-7"},
                "keys": {"results": "H|Carroll|7"}, "source": "records/sources/specials/a.txt"},
               {"contest": pr, "election": "2026-01-20", "stage": "primary", "party": "d", "office": "house",
                "district": "house:2022:carroll-7", "seats": 1, "term": "2025-2026", "for": sp,
                "keys": {"results": "H|Carroll|7"}, "source": "records/sources/specials/a.txt"}],
           "candidacy": [x(c5, "Max D. Teller", "r", 878, elected=True, first_count=878),
                         x(c5, "Bea Zane", "d", 873, elected=False, first_count=864),
                         x(sp, "Bea Zane", "d", 2207, elected=True), x(sp, "Dee Bloom", "r", 2042, elected=False),
                         x(sp, "Ned Old", "r", 30, elected=False),
                         x(pr, "Bea Zane", "d", 615)]}
    generals = {"2025-2026": {"races": {
        "H|Carroll|7": {"seats": 1, "floterial": True, "towns": ["Lambda", "Mu"], "candidates": []},
        "H|Coos|5": {"seats": 2, "floterial": False, "towns": ["Kappa"], "candidates": []}}}}
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / BMEL.SPECIALS).write_text(json.dumps(doc), encoding="utf-8")
        specials = BMEL.specials_on_file(d)
    rows, report = BMEL.special_rows(specials, generals, roster, BMEL.BME.People(sitting, former, ()))
    assert sorted(rows) == ["5001"], f"the special rows are for {sorted(rows)}, not Zane alone"
    got = {(r["d"], r["st"]): r for r in rows["5001"]}
    s, p = got.get(("2026-03-10", "special")), got.get(("2026-01-20", "special-primary"))
    assert s and p and len(rows["5001"]) == 2, f"Zane's special rows: {sorted(got)}"
    assert (s["cy"], s["r"], s["v"], s["k"], s.get("fl"), s.get("u"), s.get("tie")) == (
        "2024", "won", 2207, "H|Carroll|7", 1, "https://example.org/sp/a", {"y": "2024", "hr": "6"}), f"the special's row: {s}"
    assert '<span class="chip er-mg pt-D">D+3.9</span>' in s["c"] and "Elected" in s["c"] and "1 seat" in s["c"] \
        and "Lambda, Mu" in s["c"] and 'class="er-row er-me"' in s["c"], f"the special's card: {s['c']}"
    assert (p["cy"], p["pp"], p["r"], p["v"]) == ("2024", "D", "most", 615) and "Unopposed" in p["c"] \
        and '<span class="er-ck" title="Nominated in this primary">' in p["c"] and "Most votes" not in p["c"] \
        and "Elected" not in p["c"], f"the special primary's row: {p}"
    assert '<span class="er-ck" title="Elected">' in s["c"], f"the special's winner is not marked Elected: {s['c']}"
    # Her chip links on the special's card (the winner) and, since 20 November 2026, on its
    # primary's (the nominee, nominee_links), as a general's card links its winners.
    assert 'href="legislator/bea-zane"' in s["c"] and 'href="legislator/bea-zane"' in p["c"], (
        f"Zane's chip on the special primary's card is not a link: {p['c']}")
    assert "5003" not in rows and any(r[2] == "Ned Old" and "2015-2016" in r[4] for r in report), (
        f"Ned Old, who held Carroll 7 in 2015-2016 only, is linked or not listed: {report}")
    assert "5002" not in rows and any(r[2] == "Max D. Teller" for r in report), (
        f"Max D. Teller, not his name letter for letter, is not listed for the owner: {report}")
    assert any(r[2] == "Bea Zane" and "not Coos 5" in r[4] for r in report), (
        f"Zane's name in Coos 5, a seat she never held, is not listed with why: {report}")
    order = BMEL.sort_rows(rows["5001"] + [
        {"d": "2026-11-03", "k": "H|Carroll|7", "a": "r", "r": "won", "v": 1, "s": 1, "c": "<article></article>"},
        {"d": "2024-11-05", "k": "H|Carroll|7", "a": "r", "r": "lost", "v": 1, "s": 1, "c": "<article></article>"},
        {"d": "2024-09-10", "k": "H|Carroll|7", "a": "r", "st": "primary", "pp": "D", "r": "most", "v": 1, "s": 1,
         "c": "<article></article>"}])
    assert [r["d"] for r in order] == ["2026-11-03", "2026-03-10", "2026-01-20", "2024-11-05", "2024-09-10"], (
        f"the order: {[r['d'] for r in order]}")
    html = _app_js("scope.renderMemberElections(" + json.dumps({"elections": order}) + ")",
                   names=("renderMemberElections",))
    if html is None:
        return "ok", "the rows, cards and order held in Python; node, app.js or the stub is not here for the tab"
    heads = re.findall(r'<h3 class="er-cycle">([^<]+)</h3>', html)
    assert heads == ["2026", "2024"], f"the tab's headings: {heads}"
    under = html.split('<h3 class="er-cycle">2024</h3>', 1)
    assert ">Special election</span>" in under[1] and ">Special election</span>" not in under[0], (
        "the March 2026 special is not under the 2024 heading")
    # In the page's order: the special primary in the left column beside its special
    # (the owner, 21 November 2026; _member_elections_pairs). Since 25 November 2026 each is
    # headed by its kind's label, and both days link to the Secretary of State's page of the
    # special, the one page that gives the two (_election_card_heads).
    when = re.findall(r'<p class="er-when">(.*?)</p>', html)
    said = [re.sub(r"<[^>]+>", "", w) for w in when]
    assert said[2].startswith("Special election ") and "held after the 2024 tie (House Resolution 6)" in said[2] \
        and said[1].startswith("Special primary (Democratic) ") \
        and all('<a href="https://example.org/sp/a">' in when[i] for i in (1, 2)), f"the specials' heads: {when}"
    assert "/elections/2026-03-10" not in html and "/elections/2026-01-20" not in html, "a special links an elections page"
    assert '<a href="https://example.org/sp/a">special election of ' in html and "A special election is shown" in html, (
        f"the tab's notes for a special: {html[-900:]}")
    flat = re.sub(r"<[^>]+>", " ", html).lower()
    assert not re.search(r"\b(replac|vacan|resign|predecessor)", flat), "the tab says whom a winner replaced"
    return "ok", ("Zane's special (Elected, D+3.9) and its primary (Nominated, Unopposed) under 2024, above that "
                  "cycle's general, 2026's general first; Max D. Teller listed for the owner, not linked; headed "
                  "Special election and Special primary, the tie's re-run said, no elections-page link, the "
                  "Secretary of State's page cited, nothing of whom a winner replaced")


def _reader_holds(ref, ballot, key):
    """The State Primary reader's own reading of a refusal (a primary file's "_refused"
    entry): the race it names, or the races of the file it names by the reader's
    HOUSE_FILE, SENATE_FILE and FILE_TYPOS -- the second hand build_member_elections
    .refused_holds is held to (it may not import the reader: _primaries_read_by_nothing)."""
    import parse_sos_primary_results as PSP
    if ref.get("race"):
        return ref["race"] == f"{ballot}|{key}"
    name = str(ref.get("file") or "")
    county, party = PSP.FILE_TYPOS.get(name, (None, None))
    m = PSP.HOUSE_FILE.match(name)
    if m and not county:
        county, party = m.group("a") or m.group("b"), m.group("party")
    if county:
        return key.startswith("H|") and key.split("|")[1].lower() == county and PSP.PARTIES[party].upper() == ballot
    m = PSP.SENATE_FILE.match(name)
    if m:
        a, b = int(m.group("a")), int(m.group("b") or m.group("a"))
        return key.startswith("S|") and a <= int(key.split("|")[1]) <= b \
            and PSP.PARTIES[m.group("party")].upper() == ballot
    return False


def _np_world():
    """(rows, prims): a made-up member's tab rows, each with the private ballot ("_pa") and a
    special's listed primaries ("_sp") build_member_elections writes, and a made-up 2026 State
    Primary file with the races and refusals the rows' boxes are worked out from."""
    def g(d, k, pa, **more):
        return dict({"d": d, "k": k, "a": "r", "r": "won", "v": 1, "s": 1, "c": "<article></article>", "_pa": pa},
                    **more)
    doc = {"election": "2026-09-08", "races": {"D|H|Coos|7": {"candidates": []}, "R|H|Merrimack|1": {"candidates": []}},
           "_refused": [{"file": "2026-sp-house-belknap-republican.xlsx", "why": "made up"},
                        {"file": "2026-sp-house-strafford-democratic.xlsx", "race": "D|H|Strafford|3", "why": "made up"},
                        {"file": "2026-sp-state-senate-1-12-democratic.xlsx", "why": "made up"}]}
    rows = [g("2026-11-03", "H|Coos|7", "d"),                        # on file, nobody certainly her: unmatched
            g("2026-11-03", "H|Belknap|1", "r"),                     # the county's Republican file refused: unread
            g("2026-11-03", "H|Belknap|2", "d"),                     # that refusal is the Republicans': none
            g("2026-11-03", "H|Strafford|3", "d"),                   # the race refused: unread
            g("2026-11-03", "S|5", "d"),                             # the Senate file for 1 to 12 refused: unread
            g("2026-11-03", "S|20", "d"),                            # outside it: none
            g("2026-11-03", "H|Merrimack|1", "r"),                   # its primary beside it: no box
            g("2026-09-08", "H|Merrimack|1", "", st="primary", pp="R"),
            g("2026-11-03", "H|Grafton|1", "r/d"),                   # two ballots, neither on file: none, no pp
            g("2026-11-03", "H|Grafton|2", ""),                      # no party printed: no box
            g("2024-11-05", "H|Coos|5", "d"),                        # no 2024 primary file: nofile
            g("2025-11-04", "H|Coos|5", "d", st="special", cy="2024", _sp=[]),        # none listed: special
            g("2026-03-10", "H|Carroll|7", "d", st="special", cy="2024", _sp=["R"]),  # another's only: special, other
            g("2026-06-02", "H|Carroll|8", "d", st="special", cy="2024", _sp=["D"]),  # hers listed: unmatched
            g("2023-05-16", "H|Grafton|9", "d", st="special", cy="2022", _sp=[]),
            g("2023-03-01", "H|Grafton|9", "", st="primary", pp="D", cy="2022")]   # a State Primary is no mate
    return rows, {"2026": ("2026-09-08", doc)}


@check("build", "where a member's Elections tab has a general or a special with no primary beside it, the "
       "primary's cell holds a box saying what the record shows of that primary -- a special's page listing "
       "none, on file with nobody certainly the member, its file refused, no such race, no file of the year -- "
       "and never a reason the record does not give; the two columns kept; in Spanish too",
       needs=("build_member_elections",))
def _election_no_primary(BMEL):
    """The owner on the bench, 25 November 2026: "I'd rather say that we should have a box on the
    left side where the primary box would usually go that specifically explains that there was no
    primary since otherwise it's a bit confusing." build_member_elections.with_no_primary gives a
    general's or a special's row with no primary of its own beside it -- of its kind, race and
    cycle, as app.js pairs them -- an "np" from the record alone (NO_PRIMARY), and takes the rows'
    private ballot off; app.js electionNoPrimary draws it. On _np_world's rows and file:

    - "unmatched" where the member's ballot's race is on file (Coos 7, the Cascadden case of 25
      November: her 2026 Democratic write-in is printed "Corrine Cascadden"); "unread" where the
      reader refused the race, the county's file of that party, or the Senate file whose districts
      take it in; "none" where neither, the other party's refusal not counting; "nofile" for a
      year with no file; a special "special" where its page lists no primary, with "other" where
      it lists another party's only, and "unmatched" where it lists the member's; the primary's
      day and the ballot carried, a cross-nomination's both ballots asked and no single one
      named; no box beside a general with its primary, nor for a ballot printed as no party; a
      State Primary is no special's mate; no row keeps "_pa" or "_sp";
    - the tab in node: two columns, each box in the primary's cell headed by its ballot and day
      with the sentence its kind says, the other cells as before; a tab whose only left cells
      are boxes is two columns too; and on a Spanish page every box's words are the catalog's;
    - app.css draws the box (.er-nop) with a dashed edge and no race card's ground."""
    rows, prims = _np_world()
    BMEL.with_no_primary({"m": rows}, prims)
    got = {(r["d"], r["k"], r.get("st") or "general"): r.get("np") for r in rows}
    want = {
        ("2026-11-03", "H|Coos|7", "general"): {"pp": "D", "pd": "2026-09-08", "w": "unmatched"},
        ("2026-11-03", "H|Belknap|1", "general"): {"pp": "R", "pd": "2026-09-08", "w": "unread"},
        ("2026-11-03", "H|Belknap|2", "general"): {"pp": "D", "pd": "2026-09-08", "w": "none"},
        ("2026-11-03", "H|Strafford|3", "general"): {"pp": "D", "pd": "2026-09-08", "w": "unread"},
        ("2026-11-03", "S|5", "general"): {"pp": "D", "pd": "2026-09-08", "w": "unread"},
        ("2026-11-03", "S|20", "general"): {"pp": "D", "pd": "2026-09-08", "w": "none"},
        ("2026-11-03", "H|Merrimack|1", "general"): None,
        ("2026-09-08", "H|Merrimack|1", "primary"): None,
        ("2026-11-03", "H|Grafton|1", "general"): {"pd": "2026-09-08", "w": "none"},
        ("2026-11-03", "H|Grafton|2", "general"): None,
        ("2024-11-05", "H|Coos|5", "general"): {"pp": "D", "w": "nofile"},
        ("2025-11-04", "H|Coos|5", "special"): {"pp": "D", "w": "special"},
        ("2026-03-10", "H|Carroll|7", "special"): {"pp": "D", "w": "special", "other": 1},
        ("2026-06-02", "H|Carroll|8", "special"): {"pp": "D", "w": "unmatched"},
        ("2023-05-16", "H|Grafton|9", "special"): {"pp": "D", "w": "special"},
        ("2023-03-01", "H|Grafton|9", "primary"): None}
    assert got == want, "the boxes: " + "; ".join(f"{k}: {got.get(k)} not {v}" for k, v in want.items() if got.get(k) != v)
    assert not any("_pa" in r or "_sp" in r for r in rows), "a row keeps the private ballot"
    assert set(BMEL.NO_PRIMARY) == {v["w"] for v in want.values() if v}, "a kind of box is not held here"
    # A refused file's name, read by its words in the page step, is the reader's own reading
    # of it (_reader_holds) on both House layouts, Senate files of a range and of one district,
    # and files of other offices; a name only the reader's typo table reads names no race.
    import parse_sos_primary_results as PSP
    names = ["2016-sp-belknap-house-democratic.xls", "2018-sp-house-merrimack-republican_0.xls",
             "2026-sp-house-strafford-democratic.xlsx", "2018-sp-state-senate-1-24-libertarian_0.xls",
             "2026-sp-state-senate-13-24-republican.xlsx", "2026-sp-state-senate-5-democratic.xlsx",
             "2020-sp-united-states-senate-democratic.xls", "2016-sp-belknap-county-republican.xls",
             "2022-sp-executive-council-1-5-republican-_0.xls", "2026-sp-us-senator-belknap-republican.xlsx",
             "2016-sp-governor-republican.xls"]
    keys = ["H|Belknap|1", "H|Merrimack|30", "H|Strafford|3", "H|Sullivan|1", "S|1", "S|5", "S|12", "S|13", "S|24"]
    differ = [(n, b, k) for n in names for b in "DRL" for k in keys
              if BMEL.refused_holds({"file": n}, b, k) != _reader_holds({"file": n}, b, k)]
    # Eleven races in all: a House file's one, Senate 1-24's five, 13-24's two and 5's one.
    held = sum(_reader_holds({"file": n}, b, k) for n in names for b in "DRL" for k in keys)
    assert not differ and held == 11, (
        f"the page step reads a refused file's name otherwise than the reader: {differ[:6]}; {held} races held")
    assert not any(BMEL.refused_holds({"file": n}, b, k) for n in PSP.FILE_TYPOS for b in "DRL" for k in keys), (
        "a name only the reader's typo table reads was read as a race")
    # The tab, in node.
    import i18n
    es = i18n.catalog("es")["strings"]
    keys = ("race.np_special", "race.np_special_p", "race.np_unmatched", "race.np_unread", "race.np_none",
            "race.np_nofile", "race.primary_d", "race.primary_r", "race.special_primary_d", "cal.kd.state_primary")
    words = {k: es[k]["es"] for k in keys}
    card = lambda r: dict(r, c=f'<article class="er-race"><div class="er-hd"><h3>{r["d"]} {r["k"]}</h3></div></article>')
    tab = [card(r) for r in BMEL.sort_rows(rows)]
    only = [card(r) for r in rows if r["k"] == "H|Coos|7"]
    got = _app_js("(()=>{const t=x=>scope.renderMemberElections({elections:x});const en=[t(" + json.dumps(tab) + "),t("
                  + json.dumps(only) + ")];window.GR_WORDS=" + json.dumps(words, ensure_ascii=False)
                  + ";window.GR_LANG='es';const es=t(" + json.dumps(tab) + ");delete window.GR_WORDS;"
                  "delete window.GR_LANG;return [en,es];})()", names=("renderMemberElections",))
    css = _source(Path("src/pages/app.css")).replace(" ", "")
    box = re.search(r"(?<![\w-])\.er-nop\{([^}]*)\}", css)
    assert box and "border:1pxdashed" in box.group(1) and "background" not in box.group(1), (
        f"app.css does not draw the box as no race card: {box and box.group(1)}")
    if got is None:
        return "ok", "the boxes and app.css held in Python; node, app.js or the stub is not here for the tab"
    (en, one), sp = got

    def cells(html):
        out = []
        for m in re.finditer(r'<article class="er-race">(?:<p class="er-when">.*?</p>)?<div class="er-hd"><h3>([^<]+)'
                             r'</h3>|<div class="er-gap" aria-hidden="true"></div>|<div class="er-nop"><p class="er-when">'
                             r'(.*?)</p><p class="er-nopw">(.*?)</p></div>', html):
            out.append(m.group(1) if m.group(1) else "-" if m.group(0).startswith('<div class="er-gap"')
                       else ("box", re.sub(r"<[^>]+>", "", m.group(2)), m.group(3)))
        return out
    S = "The Secretary of State&rsquo;s page of this special election lists no primary"
    unread = "Not shown: the Secretary of State&rsquo;s results file for it could not be read."
    none = "No result for this district is on file."
    # 2026's cells in the tab's order (sort_rows: the Senate first within a day), primary then general.
    want_cells = [
        ("box", "Democratic primary Sep 8, 2026", unread), "2026-11-03 S|5",
        ("box", "Democratic primary Sep 8, 2026", none), "2026-11-03 S|20",
        ("box", "Democratic primary Sep 8, 2026", "Not shown: the results are on file, but no candidate in them is "
                "certainly this member."), "2026-11-03 H|Coos|7",
        ("box", "Republican primary Sep 8, 2026", unread), "2026-11-03 H|Belknap|1",
        ("box", "Democratic primary Sep 8, 2026", none), "2026-11-03 H|Belknap|2",
        ("box", "Democratic primary Sep 8, 2026", unread), "2026-11-03 H|Strafford|3",
        "2026-09-08 H|Merrimack|1", "2026-11-03 H|Merrimack|1",
        ("box", "State primary Sep 8, 2026", none), "2026-11-03 H|Grafton|1",
        "-", "2026-11-03 H|Grafton|2"]
    got_cells = cells(en)
    # Every cell of 2026, then 2024's (the specials and the 2024 general) and 2022's.
    assert got_cells[:len(want_cells)] == want_cells, f"2026's cells: {got_cells[:len(want_cells)]}"
    rest = got_cells[len(want_cells):]
    assert rest == [
        ("box", "Special primary (Democratic)", "Not shown: the results are on file, but no candidate in them is "
                "certainly this member."), "2026-06-02 H|Carroll|8",
        ("box", "Special primary (Democratic)", S + " of this party."), "2026-03-10 H|Carroll|7",
        ("box", "Special primary (Democratic)", S + "."), "2025-11-04 H|Coos|5",
        ("box", "Democratic primary", "No State Primary results for this year are on file."), "2024-11-05 H|Coos|5",
        ("box", "Special primary (Democratic)", S + "."), "2023-05-16 H|Grafton|9",
        "2023-03-01 H|Grafton|9", "-"], f"the specials' and 2024's cells: {rest}"
    assert '<div class="er-cards er-pairs">' in one and "er-stack" not in one and cells(one)[0][0] == "box", (
        f"a tab whose only left cell is a box is not two columns: {one[:500]}")
    for k in keys[:6]:
        assert words[k] in sp, f"the Spanish tab does not say {k}: {words[k]!r}"
    boxes = re.findall(r'<div class="er-nop"><p class="er-when">(.*?)</p><p class="er-nopw">(.*?)</p>', sp)
    assert len(boxes) == 12 and not any(re.search(r"Not shown|on file|could not be read|lists no|primary\b", h + w)
                                        for h, w in boxes), f"English is left in a Spanish box: {boxes}"
    return "ok", ("each kind of box worked out from the record alone and drawn in the primary's cell -- a special's "
                  "page listing none or another party's, on file with nobody certain, refused by race, county file "
                  "or Senate file, no such race, no file of the year -- none beside a primary, a ballot of no party "
                  "or a State Primary for a special; two columns kept; the boxes in Spanish; app.css's dashed box")


@check("data", "on today's roster and results, every box where no primary is shown says what the files say of "
       "that primary, worked out again by a second hand, counted by kind",
       needs=("build_member_elections", "build_members_elect"))
def _election_no_primary_on_file(BMEL, BME):
    """The owner's box of 25 November 2026 (_election_no_primary), on a built site's roster and
    collected/: build_member_elections.build's rows, and for each "np" the files read again here
    -- "unmatched" only where collected/primary_<year>.json holds the race on the member's ballot,
    "unread" only where it does not and its "_refused" names the race or a file of that party
    and place, "none" where neither, "nofile" only for a year with no file, a special's only
    where collected/specials.json lists no primary of the member's party for it (or lists it,
    for "unmatched") -- and every general or special without a primary beside it has a box but
    one whose ballot is printed as no party. Corinne Cascadden's 2026 general (Coos 7) is named
    in the answer where it is on the tab, the case that asked for the box: her Democratic
    write-in is printed "Corrine Cascadden"."""
    site = Path("site")
    need = [site / n for n in ("legislators.json", "former.json", "districts.json", "meta.json")]
    if not all(p.is_file() for p in need):
        return "skip", "not here: " + ", ".join(p.as_posix() for p in need if not p.is_file())
    import build_date
    by_member, _report, _e = BMEL.build(site, "collected", BME.HAND_DEFAULT, build_date.today().isoformat())
    prims = {d[:4]: doc for d, doc in BMEL.primaries_on_file("collected")}
    sp = {(s["election"], (s.get("keys") or {}).get("results")): {str(q.get("party") or "").upper() for q, _c in ps}
          for s, _c, ps, _u in BMEL.specials_on_file("collected")}
    kinds, bare, said = {}, 0, ""
    for mid, rows in by_member.items():
        for r in rows:
            assert "_pa" not in r and "_sp" not in r, f"{mid} {r['d']}: a row keeps the private ballot"
            np = r.get("np")
            if r.get("st") in ("primary", "special-primary"):
                assert not np, f"{mid} {r['d']}: a primary has a box"
                continue
            want = "special-primary" if r.get("st") == "special" else "primary"
            mate = any(x.get("st") == want and x["k"] == r["k"] and BMEL.cycle_of(x) == BMEL.cycle_of(r) for x in rows)
            assert not (mate and np), f"{mid} {r['d']} {r['k']}: a box beside its own primary"
            if mate:
                continue
            if not np:
                bare += 1
                continue
            w, pp = np["w"], np.get("pp")
            kinds[w] = kinds.get(w, 0) + 1
            if not pp:
                # A cross-nomination: each of its ballots asked (_election_no_primary holds it).
                continue
            if r.get("st") == "special":
                listed = sp.get((r["d"], r["k"]), set())
                assert (w == "unmatched") == (pp in listed) and w in ("special", "unmatched") \
                    and bool(np.get("other")) == (w == "special" and bool(listed)), f"{mid} {r['d']}: {np}, listed {listed}"
                continue
            doc = prims.get(r["d"][:4])
            if doc is None:
                assert w == "nofile", f"{mid} {r['d']}: no file and {np}"
                continue
            assert np.get("pd") == doc["election"], f"{mid} {r['d']}: the primary's day {np.get('pd')}"
            on = pp and f"{pp}|{r['k']}" in doc["races"]
            if w == "unmatched":
                assert on, f"{mid} {r['d']} {r['k']}: unmatched, and no {pp} race on file"
            elif w in ("unread", "none"):
                assert not on and pp, f"{mid} {r['d']} {r['k']}: {w}, and the race is on file"
                # The reader's own reading of its refusals is the second hand (_reader_holds).
                held = any(_reader_holds(x, pp, r["k"]) for x in doc.get("_refused") or [])
                assert held == (w == "unread"), f"{mid} {r['d']} {r['k']}: {w}, the refusals say {held}"
            else:
                raise AssertionError(f"{mid} {r['d']} {r['k']}: {np}")
            if mid == "9754" and r["d"] == "2026-11-03":
                said = f"; Cascadden's 2026 Coos 7: {w}"
    return "ok", ("boxes by kind: " + ", ".join(f"{k} {n:,}" for k, n in sorted(kinds.items()))
                  + f"; {bare} with no box (a ballot of no party){said}")


@check("build", "a member's Elections tab shows upcoming elections only for a member with a filing on record "
       "for the next general's primary -- none today, no filing list being on disk -- and then the race "
       "filed for, its filing period, primary and general, each the day its law gives with its section",
       needs=("build_member_elections", "build_elect_pages", "build_legislator_pages"))
def _member_elections_upcoming(BMEL, EP, LP):
    """The owner, 19 November 2026, changing the rule of the same morning: "Upcoming elections
    doesn't need to be included on members pages unless they have actually filed to run again in
    2028" (the dates are on the Calendar and the elections page). Held on a made-up court:

    - the gate (upcoming_for, filings_on_file): with no collected/filings_<year>.json, no member
      has the card, however many rows; with one, only a member with rows the file names as filed
      for the 2028 primary, for the race filed for -- not one who withdrew, not one with no row,
      not a filing of another year's file; a file that is no list of filings is refused;
    - the days (upcoming): for 2028, 3-10 March (RSA 655:14 as 2026, 44:4 amends it), 13 June (RSA
      653:8 as 2026, 44:1 amends it) and 7 November (RSA 653:7), soonest first; on 1 July 2028 the
      general alone; on 1 October 2026, 2026's general alone (its filing and primary past);
    - the file (write_member_files): "up" only beside a member's rows, and taken away when gone;
    - the tab (app.js renderMemberElections, in node): with "up", "Upcoming elections" above the
      newest cycle's heading, the race in the tab's words, the three days and their law, nothing of
      who runs; no heading at all without it;
    - a new member-elect (build_elect_pages.pages): "up" only where a filing names their page, and
      their page's Elections tab then draws it as app.js does (build_legislator_pages.upcoming_html,
      compared in node); none without one."""
    bad = []
    races = {"H|Strafford|21": {"seats": 3, "floterial": True}, "H|Strafford|15": {"seats": 2},
             "S|5": {"seats": 1}}
    districts = {"Dover": {"1": {"house": [{"county": "Strafford", "district": 21, "seats": 3,
                                            "floterial": True}], "senate": 5}},
                 "Rochester": {"0": {"house": [{"county": "Strafford", "district": 15, "seats": 2}]}}}
    rows_of = {"1": [{"d": "2026-11-03"}], "2": [{"d": "2026-11-03"}], "4": [{"d": "2026-11-03"}]}
    with tempfile.TemporaryDirectory() as col:
        got = BMEL.upcoming_for(rows_of, col, districts, "2026-11-19")
        if got:
            bad.append(f"with no filing list on disk, members {sorted(got)} have upcoming elections")
        filings = {"election": "2028-11-07", "filings": [
            {"race": "H|Strafford|21", "name": "Alice Wade", "person": "1", "filed": "2028-03-06"},
            {"race": "S|5", "name": "Bo Beck", "person": "2", "filed": "2028-03-03", "withdrew": "2028-03-20"},
            {"race": "H|Strafford|15", "name": "Cy Cole", "person": "3", "filed": "2028-03-07"},
            {"race": "nowhere", "name": "Di Dunn", "person": "4"},
            {"race": "H|Strafford|15", "name": "Ed Eck", "slug": "ed-eck-straf-15"}]}
        (Path(col) / "filings_2030.json").write_text(json.dumps(
            {"filings": [{"race": "S|5", "person": "4"}]}), encoding="utf-8")
        if BMEL.upcoming_for(rows_of, col, districts, "2026-11-19"):
            bad.append("a filing for 2030 gives a member 2028's upcoming elections")
        (Path(col) / "filings_2028.json").write_text(json.dumps(filings), encoding="utf-8")
        got = BMEL.upcoming_for(rows_of, col, districts, "2026-11-19")
        if {m: u["k"] for m, u in got.items()} != {"1": "H|Strafford|21"}:
            bad.append(f"with a filing list, the cards are {({m: u['k'] for m, u in got.items()})}: Wade's "
                       "Strafford 21 alone wanted (Beck withdrew, Cole has no row, Dunn names no race)")
        if BMEL.filings_on_file(col, 2028)["slug"] != {"ed-eck-straf-15": "H|Strafford|15"}:
            bad.append("a filing naming a provisional page is not read as one")
        (Path(col) / "filings_2028.json").write_text('{"filings": "none"}', encoding="utf-8")
        try:
            BMEL.filings_on_file(col, 2028)
            bad.append("a filing list that is no list is read rather than refused")
        except BMEL.BME.Refused:
            pass
    up = BMEL.upcoming("H|Strafford|21", races, "2026-11-19")
    want = {"k": "H|Strafford|21", "s": 3, "fl": 1, "e": [
        {"w": "filing", "d": "2028-03-03", "u": "2028-03-10", "sec": "655:14", "act": "2026, 44:4",
         "from": "2028-01-01"},
        {"w": "primary", "d": "2028-06-13", "sec": "653:8", "act": "2026, 44:1", "from": "2028-01-01"},
        {"w": "general", "d": "2028-11-07", "sec": "653:7"}]}
    plain = dict(up or {}, e=[{k: v for k, v in e.items() if k != "href"} for e in (up or {}).get("e") or []])
    if plain != want:
        bad.append(f"Strafford 21's upcoming elections on 19 November 2026: {up}, not {want}")
    for today, days in (("2028-07-01", ["2028-11-07"]), ("2026-10-01", ["2026-11-03"])):
        got = [e["d"] for e in (BMEL.upcoming("S|5", races, today) or {}).get("e") or []]
        if got != days:
            bad.append(f"on {today} the days ahead are {got}, not {days}")
    if BMEL.upcoming("H|Nowhere|9", races, "2026-11-19") is not None:
        bad.append("a seat not in the district table has upcoming elections")
    # The member's file: "up" beside rows only, and none left once they go.
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d) / "legislators"
        folder.mkdir()
        for mid in ("1", "2", "3"):
            (folder / f"{mid}.json").write_text(json.dumps({"id": mid}), encoding="utf-8")
        row = {"d": "2026-11-03", "k": "H|Strafford|21", "a": "r-h-strafford-21", "r": "won", "v": 1, "s": 3}
        BMEL.write_member_files(d, {"1": [row]}, {"1": up, "3": up})
        docs = {m: json.loads((folder / f"{m}.json").read_text(encoding="utf-8")) for m in ("1", "2", "3")}
        if docs["1"].get("up") != up or "up" in docs["2"] or "up" in docs["3"]:
            bad.append("the files: 'up' is to stand beside a member's rows and nowhere else: "
                       + str({m: "up" in v for m, v in docs.items()}))
        BMEL.write_member_files(d, {"1": [row]}, {})
        if "up" in json.loads((folder / "1.json").read_text(encoding="utf-8")):
            bad.append("a rerun with no upcoming elections left 'up' in the member's file")
    # A new member-elect's entry carries the upcoming elections only where a filing names their page.
    real = EP.BME.members_elect
    EP.BME.members_elect = lambda *a, **k: (json.loads(json.dumps(_ME_RACES)), {})
    try:
        bare_pages, _s, _m = EP.pages(_ME_RESULTS, [], [], _ME_DISTRICTS, {}, "2026-11-20", "2026-12-02", {})
        pages, _said, _moves = EP.pages(_ME_RESULTS, [], [], _ME_DISTRICTS, {}, "2026-11-20", "2026-12-02", {},
                                        filed={"gil-hart-sd-15": "S|15"})
    finally:
        EP.BME.members_elect = real
    if any(p.get("up") for p in bare_pages):
        bad.append("a new member-elect with no filing on record has upcoming elections")
    by = {p["slug"]: p for p in pages}
    if any(p.get("up") for s_, p in by.items() if s_ != "gil-hart-sd-15"):
        bad.append("a new member-elect no filing names has upcoming elections")
    gil = (by.get("gil-hart-sd-15") or {}).get("up") or {}
    if gil.get("k") != "S|15" or [e["d"] for e in gil.get("e") or []] != ["2028-03-03", "2028-06-13", "2028-11-07"]:
        bad.append(f"a filed new member-elect's upcoming elections: {gil}")
    pane = LP.elect_elections_pane(by.get("gil-hart-sd-15") or {}, {"election": "2026-11-03"})
    if pane.find("Upcoming elections") < 0 or pane.find("Upcoming elections") > pane.find("<table"):
        bad.append("a filed new member-elect's Elections tab does not open on the upcoming elections")
    unfiled = {p["slug"]: p for p in bare_pages}.get("gil-hart-sd-15") or {}
    if "Upcoming elections" in LP.elect_elections_pane(unfiled, {"election": "2026-11-03"}):
        bad.append("an unfiled new member-elect's Elections tab shows upcoming elections")
    # The tab, in node.
    card = '<article class="er-race"><div class="er-hd"><h3>Strafford District 21</h3></div></article>'
    rows = [dict(row, c=card)]
    js = (f"[scope.renderMemberElections({json.dumps({'elections': rows, 'up': up})}), "
          f"scope.renderMemberElections({json.dumps({'elections': rows})}), "
          f"scope.electionUpcoming({json.dumps(gil)})]")
    out = _app_js(js, names=("renderMemberElections", "electionUpcoming"))
    said = "node, app.js or the stub is not here for the tab"
    if out is not None:
        tab, bare, js_gil = out
        flat = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()  # noqa: E731
        heads = re.findall(r'<h3 class="er-cycle">([^<]+)</h3>', tab)
        if heads != ["Upcoming elections", "2026"]:
            bad.append(f"the tab's headings are {heads}: Upcoming elections above 2026 wanted")
        for words in ("House, Strafford 21 (3 seats, floterial)", "Mar 3–10, 2028 Filing period for the primary",
                      "RSA 655:14, as amended by 2026, 44:4, from January 1, 2028",
                      "Jun 13, 2028 State primary RSA 653:8, as amended by 2026, 44:1, from January 1, 2028",
                      "Nov 7, 2028 General election RSA 653:7"):
            if words not in flat(tab):
                bad.append(f"the tab does not say {words!r}: {flat(tab)[:400]}")
        block = tab.split("Upcoming elections</h3>", 1)[-1].split('<h3 class="er-cycle">2026', 1)[0]
        if re.search(r"(?i)\b(running|run|runs|has filed|filed|candidates?)\b", flat(block)):
            bad.append("the upcoming elections say something of who runs")
        if "Upcoming" in bare:
            bad.append("a member with no upcoming elections is given the heading")
        if re.sub(r"\s+", " ", LP.upcoming_html(gil)) != re.sub(r"\s+", " ", js_gil):
            bad.append(f"the member-elect page's upcoming elections are not app.js's: "
                       f"{LP.upcoming_html(gil)!r} != {js_gil!r}")
        said = "the tab draws them above 2026, and a member-elect's page as app.js does"
    assert not bad, "; ".join(bad[:6])
    return "ok", ("no card without a filing on record (none on disk, a withdrawal, another year's list, a "
                  "member with no row, a new member-elect no filing names); with one, the race filed for: "
                  "3-10 March, 13 June and 7 November 2028 with their law, only those ahead; 'up' only "
                  "beside rows; a broken list refused; " + said)


def _wade_turned(site):
    """Does the built site's sitting roster seat Alice Wade (11286) at Straf 21, the seat she won in
    2026 -- the roster of 2027-2028, from the turn on?"""
    p = Path(site) / "legislators.json"
    if not p.is_file():
        return False
    me = next((m for m in json.loads(p.read_text(encoding="utf-8")) if str(m.get("id")) == "11286"), {})
    return str(me.get("district") or "") == "21" and "straf" in str(me.get("county") or "").lower()


@check("data", "on today's roster and results, Alice Wade's tab reads 2026's general (and its primary once the "
       "term has turned), 2024's general, 2024's primary, and every uncontested race a member ran in is a card, "
       "counted by kind",
       needs=("build_member_elections", "build_members_elect"))
def _member_elections_order_on_file(BMEL, BME):
    """The owner's own case of 19 November 2026, on a built site's roster (site/legislators.json,
    former.json, districts.json, meta.json) and collected/: build_member_elections.build's rows for
    Wade (11286) in that order, and the cards labelled Unopposed (no more candidates than seats)
    counted for the generals and the primaries."""
    site = Path("site")
    need = [site / n for n in ("legislators.json", "former.json", "districts.json", "meta.json")]
    if not all(p.is_file() for p in need):
        return "skip", "not here: " + ", ".join(p.as_posix() for p in need if not p.is_file())
    import build_date
    by_member, _report, _e = BMEL.build(site, "collected", BME.HAND_DEFAULT, build_date.today().isoformat())
    wade = [(r["d"], r.get("st") or "general", r["k"]) for r in by_member.get("11286") or []]
    # AND HER 2026 PRIMARY ONCE THE ROSTER SEATS HER AT STRAF 21 (19 December 2026). Primaries she
    # ran in are on the tab, uncontested ones too (the owner, 19 November 2026); her 2026 one is
    # matched by the seat, which the sitting roster gives her from the turn on. And the 2024 one
    # stays: the term before's frozen roster holds her Straf 15 (BMEL.frozen_rosters).
    turned = _wade_turned(site)
    want = [("2026-11-03", "general", "H|Strafford|21"), ("2026-09-08", "primary", "H|Strafford|21"),
            ("2024-11-05", "general", "H|Strafford|15"), ("2024-09-10", "primary", "H|Strafford|15")]
    if not turned:
        want = [w for w in want if w[:2] != ("2026-09-08", "primary")]
    assert wade == want, f"Wade's tab{' (the term turned)' if turned else ''}: {wade}"
    # By kind, whatever kinds the tab draws: general and primary, and since the
    # specials (19 November 2026) "special" and "special-primary" too.
    un = {"general": 0, "primary": 0}
    for rows in by_member.values():
        for r in rows:
            if '<span class="chip er-mg">Unopposed</span>' in r.get("c", ""):
                k = r.get("st") or "general"
                un[k] = un.get(k, 0) + 1
    rows = sum(len(v) for v in by_member.values())
    return "ok", (f"Wade's {len(wade)} cards in the owner's order; {rows} cards for {len(by_member)} members, of them "
                  "Unopposed: " + ", ".join(f"{n} {k}" for k, n in un.items()))


@check("data", "on today's roster and primary files, Alice Wade's 2024 Democratic primary in Strafford 15 is "
       "on her tab, Nominated at +42.1 with Keith Mistretta's 0 left off, and her written-in votes on "
       "2026's Republican ballot are not", needs=("build_member_elections", "build_members_elect"))
def _member_primaries_on_file(BMEL, BME):
    """The owner's own cases of 19 November 2026, on site/legislators.json and site/former.json (a
    build's) and collected/primary_2024.json and primary_2026.json, matched without the bills'
    seat history, which only the 2016-2022 surnames need."""
    site = Path("site")
    need = [site / "legislators.json", site / "former.json", site / "meta.json",
            Path("collected/primary_2024.json"), Path("collected/primary_2026.json")]
    if not all(p.is_file() for p in need):
        return "skip", "not here: " + ", ".join(p.as_posix() for p in need if not p.is_file())
    meta = json.loads((site / "meta.json").read_text(encoding="utf-8"))
    roster = BMEL.Roster(json.loads(need[0].read_text(encoding="utf-8")),
                         json.loads(need[1].read_text(encoding="utf-8")), meta.get("terms") or [],
                         frozen=BMEL.frozen_rosters(site, meta.get("terms") or []))
    if "11286" not in roster.members:
        return "skip", "Alice Wade (11286) is not on this roster"
    got, n = [], 0
    for day, doc in BMEL.primaries_on_file("collected"):
        if day[:4] not in ("2024", "2026"):
            continue
        rows, _rep = BMEL.primary_rows(day, doc, roster)
        n += sum(len(v) for v in rows.values())
        got += rows.get("11286", [])
    # Her 2026 Democratic one too once the roster seats her at Straf 21 (_member_elections_order_on_file).
    turned = _wade_turned(site)
    want = [("2024-09-10", "D", "H|Strafford|15", "most", 405)]
    if turned:
        want.append(("2026-09-08", "D", "H|Strafford|21", "most", 3636))
    assert sorted((r["d"], r["pp"], r["k"], r["r"], r["v"]) for r in got) == want, (
        f"Wade's primaries{' (the term turned)' if turned else ''}: {[(r['d'], r['pp'], r['k']) for r in got]}")
    card = next(r for r in got if r["d"] == "2024-09-10")["c"]
    assert '<span class="chip er-mg">+42.1</span>' in card and "Lucas Veitch" in card and ">Nominated<" in card \
        and "Keith Mistretta" not in card and "1 candidate of another party, with 0 votes, is not shown." in card, (
            f"Wade's 2024 primary card: {card}")
    return "ok", f"Wade's {len(got)} primar{'y' if len(got) == 1 else 'ies'} of 2024 and 2026 as the owner described them; {n} primary rows in those two years"


@check("build", "a race card marks with an asterisk in the name's chip each candidate the roll calls record in the "
       "race's chamber on its last roll-call day before the election, on a certain match only -- never one who "
       "left before it, sat in the other chamber or came later, and nobody where no roll call is on disk -- its "
       "title saying what it means, and the list it is in says \"* Incumbent\" at its foot",
       needs=("build_member_elections", "build_elections", "build_members_elect"))
def _election_incumbents(BMEL, BE, BME):
    """The owner, 19 November 2026 (the mark), and 27 November (who gets it: Thomas Southworth and
    Erik Johnson had none on 2024's Strafford 11, having sponsored no bill that term, and Ross Berry
    and Dylan Germana had one in races they entered after leaving the House). The asterisk says
    "Held a seat in the House on election day", so it is drawn on the roll calls' own record:
    the member is on the chamber's roll call the last day it took one before the election, in the
    election's year (build_member_elections.RollCalls.sat). On the made-up court of _mel_world and
    its roll calls (_mel_rolls):

    2026's Senate 5: Ida Beck, on the Senate's roll calls, is marked and Rob Cole, nobody's, is not.
    2024's Rockingham 1: Bob Lowe, on the House's through 10 October 2024, is marked; Ann Hart, on
    them only from 2026 (a newcomer in 2024), is not; nor Olly Old, on none. Rockingham 2: Gil Gone,
    whose last roll call of 2024 is 13 June, is not marked in November -- he had left -- and is
    marked on the State Primary of 10 September, when 13 June was the House's last; Sy Soon, a
    sitting member who sponsored nothing and is on the roll calls, is marked (no bill's seat is
    asked). A Representative who wins a Senate seat is not marked there, and the senator she beat
    is; a namesake of a member in another district is no match. And with no roll call on disk --
    the roster's seats and all -- nobody is marked, which the builders say aloud (rolls_warning).

    RollCalls itself: the last day before a day is of that day's year or none; roll_calls(site)
    reads "d" and "k" of each member file's votes, counts a file that will not read, and is empty
    for a site with no member files. The card draws the asterisk in the name's chip with its
    words in its title (the owner, 25 November 2026, in place of the Incumbent chip of 21
    November); the page's House tab says "* Incumbent" under Rockingham's list once, and the
    member's tab under each cycle's list that shows one (_election_incumbent_asterisk holds the
    mark itself)."""
    sitting, former, districts, r24, r26 = _mel_world()
    sitting = sitting + [_mel_member("1008", "Soon", "Sy", "H", "Rockingham", "2")]
    former = former + [_mel_member("2005", "Gone", "Gil", "H", "Rockingham", "2", "former")]
    rolls = _mel_rolls(BMEL, house=("1002", "1003", "1007", "1008", "2001"), senate=("1004", "1006"),
                       m1001={"H": list(_MEL_DAYS["2026"])},
                       m2005={"H": ["2024-01-10", "2024-06-13"]})
    assert (rolls.last_day("H", "2024-11-05"), rolls.last_day("H", "2024-09-10"), rolls.last_day("S", "2026-11-03"),
            rolls.last_day("H", "2025-11-04"), rolls.last_day("H", "2024-01-10")) == (
        "2024-10-10", "2024-06-13", "2026-08-19", "", ""), "the chamber's last roll-call day before a day, in its year"
    assert rolls.sat("2001", "H", "2024-11-05") and not rolls.sat("2005", "H", "2024-11-05") \
        and rolls.sat("2005", "H", "2024-09-10") and not rolls.sat("1001", "H", "2024-11-05") \
        and not rolls.sat("1004", "H", "2026-11-03") and not rolls.sat("9999", "H", "2024-11-05"), "RollCalls.sat"
    roster = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"], rolls=rolls)

    def c(name, votes, party="r"):
        return {"name": name, "party": party, "votes": votes, "write_in": False, "elected": None}
    h2 = {"seats": 1, "candidates": [c("Gil Gone", 10), c("Sy Soon", 9), c("Dee Moss", 8)]}
    races = {
        "S|5 2026": ("S|5", r26["races"]["S|5"], "2026-11-03", {}),
        "H1 2024": ("H|Rockingham|1", r24["races"]["H|Rockingham|1"], "2024-11-05", {}),
        "H2 2024": ("H|Rockingham|2", h2, "2024-11-05", {}),
        "H2 2024's primary": ("H|Rockingham|2", h2, "2024-09-10", {}),
        # Fay Ives, a sitting Representative, wins the Senate seat: the page links her, and she is on
        # no roll call of the Senate.
        "S|6 2026": ("S|6", {"seats": 1, "candidates": [dict(c("Fay Ives", 10), elected=True), c("Joe Kay", 9)]},
                     "2026-11-03", {"Fay Ives": {"n": "Fay Ives", "id": "1003"}}),
        "H4 2026": ("H|Rockingham|4", {"seats": 1, "candidates": [c("Dee Moss", 10), c("Nan Pike", 9)]},
                    "2026-11-03", {})}
    got = {k: BMEL.incumbents(key, race, day, roster, drawn) for k, (key, race, day, drawn) in races.items()}
    want = {"S|5 2026": {"Ida Beck"}, "H1 2024": {"Bob Lowe"}, "H2 2024": {"Sy Soon", "Dee Moss"},
            "H2 2024's primary": {"Gil Gone", "Sy Soon", "Dee Moss"}, "S|6 2026": {"Joe Kay"}, "H4 2026": {"Nan Pike"}}
    assert got == want, f"the incumbents: {got}"
    bare = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"])
    none = {k: BMEL.incumbents(key, race, day, bare, drawn) for k, (key, race, day, drawn) in races.items()}
    assert not any(none.values()) and not bare.rolls and BMEL.rolls_warning(bare.rolls, "site"), (
        f"with no roll call on disk somebody is marked, or nothing is said: {none}")
    assert BMEL.rolls_warning(rolls, "site") == "", "a warning with the roll calls there"
    tmp = Path(tempfile.mkdtemp(prefix="rolls_"))
    try:
        folder = tmp / "legislators"
        folder.mkdir()
        (folder / "7.json").write_text(json.dumps({"id": "7", "votes": [
            {"d": "10/10/2024", "k": "2024-H-286", "v": "Yea"}, {"d": "6/13/2024", "k": "2024-H-200", "v": "Nay"},
            {"d": "1/8/2025", "k": "2025-S-3", "v": "Not Voting/Excused"}, {"d": "", "k": "2025-S-4"},
            {"d": "1/9/2025", "k": "no key"}]}), encoding="utf-8")
        (folder / "8.json").write_text(json.dumps({"id": "8", "votes": [{"d": "6/13/2024", "k": "2024-H-200"}]}),
                                       encoding="utf-8")
        (folder / "9.json").write_text("{not json", encoding="utf-8")
        read = BMEL.roll_calls(tmp)
        assert {m: {ch: sorted(ds) for ch, ds in by.items()} for m, by in read.member.items()} == {
            "7": {"H": ["2024-06-13", "2024-10-10"], "S": ["2025-01-08"]}, "8": {"H": ["2024-06-13"]}} \
            and read.unread == 1 and "1 member file(s)" in BMEL.rolls_warning(read, tmp), (
            f"roll_calls read {read.member}, {read.unread} unread")
        assert read.sat("7", "H", "2024-11-05") and not read.sat("8", "H", "2024-11-05") \
            and read.sat("8", "H", "2024-09-10") and BMEL.roll_calls(tmp) is read, "the files' roll calls, read once"
        empty = BMEL.roll_calls(tmp / "nowhere")
        assert not empty and "no member file" in BMEL.rolls_warning(empty, tmp / "nowhere"), "a site with no member files"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    card = BE.race_card("S|5", r26["races"]["S|5"], {}, r26, {}, "2026-11-03", inc=got["S|5 2026"])
    star = ('<span class="er-inc" translate="yes" title="Held a seat in the {} on election day."><span '
            'aria-hidden="true">*</span><span class="sr">Incumbent</span></span>')
    assert ('Ida Beck <span class="mtag">(R)</span>' + star.format("Senate") + "</span>") in card \
        and card.count('class="er-inc"') == 1 and "er-incb" not in card, f"the Senate card: {card}"
    body = BE.page_body(r24["election"], r24, {k: {"seats": r["seats"], "elected": [], "not_final": 0}
                                               for k, r in r24["races"].items()}, {}, {}, "site", [], True,
                        {"H|Rockingham|1": got["H1 2024"]})
    house = body.split('id="house"', 1)[1]
    assert house.count(star.format("House")) == 1 and house.count('<p class="er-key">* Incumbent</p>') == 1 \
        and house.count('<p class="er-key" hidden>* Incumbent</p>') == 1, (
        "the House tab does not mark Bob Lowe once, or does not say what the mark is under its list")
    plain = BE.page_body(r24["election"], r24, {k: {"seats": r["seats"], "elected": [], "not_final": 0}
                                                for k, r in r24["races"].items()}, {}, {}, "site", [], True)
    plain = re.sub(r"<script.*?</script>", "", plain, flags=re.S)
    assert "er-inc" not in plain and "Incumbent" not in plain, "a page with nobody marked marks somebody"
    html = _app_js("scope.renderMemberElections(" + json.dumps({"elections": [
        {"d": "2026-11-03", "k": "S|5", "a": "r-s-5", "r": "won", "v": 9000, "s": 1, "c": card, "inc": "S"},
        {"d": "2024-11-05", "k": "H|Rockingham|1", "a": "r-h-rockingham-1", "r": "lost", "v": 1500, "s": 1,
         "c": card, "inc": "H"}]}) + ")", names=("renderMemberElections",))
    if html is None:
        return "ok", "the marks held in Python; node, app.js or the stub is not here for the tab"
    assert html.count(star.format("Senate")) == 1 and html.count(star.format("House")) == 1 \
        and html.count('<p class="er-tabkey">* Incumbent</p>') == 2, (
        f"the tab's asterisks, each its race's chamber's, and a note under each cycle: {html[-900:]}")
    return "ok", ("by the roll calls: Beck, Lowe and Soon (who sponsored nothing) marked; Hart (a newcomer), Old, "
                  "Gone after his last roll call of June but on September's primary, a namesake and a "
                  "Representative in a Senate race not; nobody with no roll call on disk, said aloud; the member "
                  "files read once; the asterisk in the name's chip with its title, the page's note under "
                  "Rockingham's list, the tab's by its race's chamber")


@check("build", "an incumbent is marked by an asterisk inside the name's chip, after the party, on the candidates "
       "`inc` names and nobody else, and every list of cards that shows one -- each county's and the Senate's "
       "on the elections page, kept in step by its script, and each cycle's on a member's tab -- says "
       "\"* Incumbent\" at its foot, \"* Titular\" in Spanish; no Incumbent chip is left",
       needs=("build_elections",))
def _election_incumbent_asterisk(BE):
    """The owner on the bench, 25 November 2026: "the asterisk can just have a disclaimer at the
    bottom that says * = incumbent since that's a pretty standard format and just move the asterisk
    within the name chip so it reads more cleanly like 'Loren Selig (D) *' or 'Loren Selig (D)*'"
    -- in place of the Incumbent chip of 21 November. Held:

    - a made-up Senate race of three, Ida Beck (elected, her chip a link) and Rob Cole marked and
      Al New not: each marked chip ends with the asterisk, inside the chip after the party (after
      the link's end where the name links), its title one sentence, "Incumbent" hidden in it for
      a screen reader, the chip reading "Ida Beck (R)*"; no Incumbent chip; the same race with
      nobody marked has no asterisk;
    - the elections page: on a made-up House of three counties, two with a marked card, each of
      those two lists has "* Incumbent" under it and the third none; the Senate's list has it;
      the Order's list (.er-flat) has its note, hidden until the list is shown; a page with
      nobody marked has no note;
    - the page's script in node (_MG_NODE's DOM): in district order the marked counties' notes
      shown and the flat list's hidden; a margin button that leaves no marked card in a county
      hides its note; ordered by margin, every county's note hidden and the flat list's shown;
    - app.css: the asterisk no chip of its own, the note styled, the Incumbent chip's rule gone;
    - a member's tab in node: "* Incumbent" under each cycle's list that shows one and under no
      other, and on a Spanish page the asterisk's title, its hidden word and the note in the
      catalog's Spanish ("* Titular"), an English page's card as it came."""
    def cand(name, votes, elected):
        return {"name": name, "party": "r", "votes": votes, "write_in": False, "elected": elected}
    race = {"seats": 1, "floterial": False, "towns": ["Alpha"], "scatter": 0,
            "candidates": [cand("Ida Beck", 900, True), cand("Rob Cole", 800, False), cand("Al New", 10, False)]}
    me = {"seats": 1, "elected": [{"n": "Ida Beck", "id": "1004", "s": "ida-beck"}]}
    doc = {"election": "2026-11-03", "races": {"S|5": race}}
    card = BE.race_card("S|5", race, me, doc, {}, "2026-11-03", anchor=False, inc=frozenset({"Ida Beck", "Rob Cole"}))
    star = ('<span class="er-inc" translate="yes" title="Held a seat in the Senate on election day."><span '
            'aria-hidden="true">*</span><span class="sr">Incumbent</span></span>')
    chips = re.findall(r'<span class="mchip [^"]*" translate="no">.*?</span>(?=</span><span class="er-n">| <span )',
                       card)
    assert chips == [
        '<span class="mchip p-R" translate="no"><a href="legislator/ida-beck">Ida Beck <span class="mtag">(R)</span></a>'
        + star + "</span>",
        '<span class="mchip p-R" translate="no">Rob Cole <span class="mtag">(R)</span>' + star + "</span>",
        '<span class="mchip p-R" translate="no">Al New <span class="mtag">(R)</span></span>'], (
        f"the asterisk is not inside the chip after the party, for Beck and Cole alone: {chips}")
    seen = [re.sub(r'<span class="sr">[^<]*</span>|<[^>]+>', "", c) for c in chips]
    assert seen == ["Ida Beck (R)*", "Rob Cole (R)*", "Al New (R)"], f"the chips read {seen}"
    assert "er-incb" not in card and "Incumbent</span>" not in card.replace('class="sr">Incumbent</span>', ""), (
        f"an Incumbent chip is left: {card}")
    bare = BE.race_card("S|5", race, me, doc, {}, "2026-11-03", anchor=False)
    assert 'class="er-inc"' not in bare and "*" not in re.sub(r"<[^>]+>", "", bare), "a card with nobody marked marks somebody"
    # The elections page: a note under each list that shows one, and none under another.
    def r1(town, a, b):
        return {"seats": 1, "floterial": False, "towns": [town], "scatter": 0, "candidates": [
            {"name": n, "party": p, "votes": v, "write_in": False, "elected": i == 0}
            for i, (n, p, v) in enumerate((a, b))]}
    res = {"election": "2026-11-03", "term": "2027-2028", "_notes": [],
           "_source": [{"file": "made-up.xlsx", "saved": "2026-11-05"}], "races": {
               "S|1": r1("Alton", ("Ann Ames", "r", 600), ("Bo Bell", "d", 400)),
               "H|Belknap|1": r1("Alton", ("Cy Cole", "d", 500), ("Di Dunn", "r", 480)),
               "H|Belknap|2": r1("Barnstead", ("Ed Eaton", "r", 900), ("Fay Fox", "d", 100)),
               "H|Carroll|1": r1("Albany", ("Gus Gale", "r", 520), ("Hal Hart", "d", 500)),
               "H|Cheshire|1": r1("Keene", ("Ike Ives", "d", 700), ("Jo Jay", "r", 300))}}
    inc = {"S|1": frozenset({"Ann Ames"}), "H|Belknap|1": frozenset({"Cy Cole"}), "H|Carroll|1": frozenset({"Hal Hart"})}
    decided = {k: {"seats": 1, "elected": [], "not_final": 0} for k in res["races"]}
    body = BE.page_body("2026-11-03", res, decided, {}, {}, "site", [], True, inc)
    note, hid = '<p class="er-key">* Incumbent</p>', '<p class="er-key" hidden>* Incumbent</p>'
    house, senate = body.split('id="house"', 1)[1], body.split('id="senate"', 1)[1].split('id="house"', 1)[0]
    after = {c: house.split(f'id="er-{c}"', 1)[1].split('<h3 class="er-county"', 1)[0]
             for c in ("belknap", "carroll", "cheshire")}
    assert [note in after[c] for c in ("belknap", "carroll", "cheshire")] == [True, True, False] \
        and house.count(note) == 2 and house.count(hid) == 1, (
        f"the House's notes: {[(c, note in t) for c, t in after.items()]}, {house.count(note)} shown, "
        f"{house.count(hid)} hidden")
    assert senate.count(note) == 1 and senate.count(hid) == 1, f"the Senate's notes: {senate[-600:]}"
    plain = re.sub(r"<script.*?</script>", "", BE.page_body("2026-11-03", res, decided, {}, {}, "site", [], True),
                   flags=re.S)
    assert "er-key" not in plain and "er-inc" not in plain, "a page with nobody marked has a note"
    # The stylesheet.
    css = _source(Path("src/pages/app.css"))
    assert not re.search(r"\ber-incb\b", css), "app.css still draws the Incumbent chip"
    inc_rule = re.search(r"(?<![\w-])\.er-inc\{([^}]*)\}", css)
    assert inc_rule and not re.search(r"(?<![-\w])(border|background|padding|border-radius)\s*:", inc_rule.group(1)), (
        f"the asterisk has a chip's shape of its own: {inc_rule and inc_rule.group(1)}")
    assert re.search(r"\.er-key,\.er-tabkey\{[^}]*font-size", css) and re.search(r"\.er-key\[hidden\]\{display:none\}", css), (
        "app.css does not style the note, or shows it hidden")
    tab, be = _source(Path("src/pages/app/160-elections-tab.js")), _source(Path("src/pages/build_elections.py"))
    for where, txt in (("160-elections-tab.js", tab), ("build_elections.py", be)):
        assert "er-incb" not in txt and "inc_chip" not in txt, f"{where} still draws the Incumbent chip"
    node = shutil.which("node") or shutil.which("node.exe")
    if node:
        from pf_harness import _node_file
        script = BE.MARGIN_JS.split(">", 1)[1].rsplit("</script>", 1)[0]
        drive = r"""
const notes = p => root.querySelectorAll("#" + p + " .er-key").map(k => [k.previousElementSibling ?
  (k.previousElementSibling.attrs.class || "") : "", !k.hidden]);
const pick = (p, band) => { const f = ids["er-mf-" + p]; f.querySelectorAll("button[data-band]")
  .find(b => b.attrs["data-band"] === band).fire("click"); };
const order = (p, v) => { const s = ids["er-mo-" + p]; s.value = v; s.fire("change"); };
const out = {};
pick("house", ""); order("house", "district"); out.district = notes("house");
pick("house", "20"); out.band = notes("house");
pick("house", ""); order("house", "small"); out.flat = notes("house");
order("senate", "small"); out.senate_flat = notes("senate");
console.log(JSON.stringify(out));
"""
        stub = _MG_NODE.split("const out = {panes: {}};", 1)[0].replace(
            "get nextElementSibling() {",
            "get previousElementSibling() { const k = this.parentNode ? this.parentNode.children.filter(c => c.tag) : [];"
            " return k[k.indexOf(this) - 1] || null; },\n    get nextElementSibling() {", 1)
        prog = f"const SCRIPT = {json.dumps(script)};\nconst TREE = {json.dumps(_mg_tree(body))};\n" + stub + drive
        r = _node_file(node, prog, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, "the page's script stopped: " + (r.stderr or "").strip()[-400:]
        out = json.loads(r.stdout.strip().splitlines()[-1])
        assert out["district"] == [["er-cards", True], ["er-cards", True], ["er-cards er-flat", False]], (
            f"by district, the notes shown: {out['district']}")
        # 20 or more shows Belknap 2 (80 points) and Cheshire 1 (40), neither marked: no note is left shown.
        assert out["band"] == [["er-cards", False], ["er-cards", False], ["er-cards er-flat", False]], (
            f"a band with no marked card shown keeps a note: {out['band']}")
        assert out["flat"] == [["er-cards", False], ["er-cards", False], ["er-cards er-flat", True]] \
            and out["senate_flat"] == [["er-cards", False], ["er-cards er-flat", True]], (
                f"ordered by margin, the notes: {out['flat']} {out['senate_flat']}")
    # The tab, in node: a note under each cycle's list that shows one, in the page's language.
    import i18n
    es = i18n.catalog("es")["strings"]
    words = {k: es[k]["es"] for k in ("race.incumbent", "race.incumbent_h", "race.incumbent_s")}
    assert words["race.incumbent"] == "Titular", f"Incumbent is {words['race.incumbent']!r} in Spanish, not Titular"
    rows = [{"d": "2026-11-03", "k": "S|5", "a": "r-s-5", "r": "won", "v": 900, "s": 1, "c": card, "inc": "S"},
            {"d": "2024-11-05", "k": "S|5", "a": "r-s-5", "r": "won", "v": 900, "s": 1, "c": bare}]
    got = _app_js("(()=>{const m={elections:" + json.dumps(rows) + "};"
                  "const en=scope.renderMemberElections(m);window.GR_WORDS=" + json.dumps(words, ensure_ascii=False)
                  + ";const es=scope.renderMemberElections(m);delete window.GR_WORDS;return [en,es];})()",
                  names=("renderMemberElections",))
    if got is None:
        return "ok", "the card, the page and app.css held; node, app.js or the stub is not here for the tab"
    en, sp = got
    cycles = lambda h: [(y, "er-tabkey" in t) for y, t in re.findall(
        r'<h3 class="er-cycle">(\d{4})</h3>(.*?)(?=<h3 class="er-cycle">|<p class="src">)', h, re.S)]
    assert cycles(en) == [("2026", True), ("2024", False)] and en.count('<p class="er-tabkey">* Incumbent</p>') == 1 \
        and card[card.index(">") + 1:] in en, f"the English tab's notes: {cycles(en)}"
    sstar = (f'<span class="er-inc" translate="yes" title="{words["race.incumbent_s"]}"><span aria-hidden="true">*'
             f'</span><span class="sr">{words["race.incumbent"]}</span></span>')
    assert sp.count(sstar) == 2 and f'<p class="er-tabkey">* {words["race.incumbent"]}</p>' in sp \
        and "Incumbent" not in sp and "Held a seat" not in sp, f"the Spanish tab: {sp[:1200]}"
    return "ok", ("Beck (linked) and Cole marked \"(R)*\" inside the chip, New and a card with nobody not; the page's "
                  "note under Belknap's, Carroll's and the Senate's lists and not Cheshire's, the Order's hidden till "
                  "it is shown, kept in step by the script in node; app.css's asterisk and note; the tab's note under "
                  f"the one cycle that shows one, and \"* {words['race.incumbent']}\" in Spanish")


def _race_cards_every_word(BE):
    """[(key, card)]: build_elections.race_card over made-up races that between them
    write every word a card can -- each chip, a floterial's, a Senate's and a House
    district's name, the seats one and many, Unopposed and Recounted under the name, a
    write-in and the write-ins' row, each line under the rows (won and the last seat,
    each in one vote and in more, the gap not final at one seat and at the last, a
    primary's most votes at one place and more), a result not final with a recount, no
    member-elect for one seat and for more, a file's total that is not its towns', and
    each footnote (unopposed, of one seat and of more, many seats, a winner held back,
    scattered write-ins one and more, candidates of another party in their four forms), and
    each line on a primary's nominee the count does not settle."""
    def c(name, votes, elected=False, party="r", write_in=False, nominated=None):
        r = {"name": name, "party": party, "votes": votes, "write_in": write_in, "elected": elected}
        if nominated is not None:
            r["nominated"] = nominated
        return r

    def race(seats, cands, towns=("Alpha",), **kw):
        return {"seats": seats, "floterial": False, "towns": list(towns), "scatter": 0,
                "candidates": cands, **kw}
    day = "2026-11-03"
    src = {"_source": [{"file": "x/2026-house-merrimack.xlsx"}, {"file": "x/2026-state-senate.xlsx"}]}
    won = lambda *ns: {"elected": [{"n": BE.same_name(n)} for n in ns]}
    cards = []

    def card(key, r, me, tnotes=None, hand=None, primary="", **kw):
        cards.append((key, BE.race_card(key, r, {"seats": r["seats"], **me}, src, tnotes or {}, day, hand,
                                        anchor=False, primary=primary, **kw)))
    card("H|Merrimack|4", race(3, [c("Ann Ash", 3000, True), c("Bob Birch", 2900, True), c("Cy Cedar", 2800, True),
                                   c("Di Dogwood", 2700, write_in=True)], ("Alpha", "Beta"),
                               floterial=True, scatter=12),
         won("Ann Ash", "Bob Birch", "Cy Cedar"),
         tnotes={("2026-house-merrimack.xlsx", "Ann Ash"): ("3,000", "3,010", "Gamma")})
    card("S|5", race(1, [c("Eve Elm", 101, True), c("Fay Fir", 100)], scatter=1), won("Eve Elm"),
         inc=frozenset({BE.same_name("Eve Elm")}))
    card("S|6", race(1, [c("Gus Gum", 300, True, "d"), c("Hal Holly", 100)], scatter=3), won("Gus Gum"))
    card("H|Merrimack|5", race(2, [c("Ike Ivy", 500, True), c("Jo Juniper", 498, True), c("Kit Kapok", 497)]),
         won("Ike Ivy", "Jo Juniper"))
    card("H|Merrimack|6", race(1, [c("Lu Larch", 400), c("Mo Maple", 380)]), {"elected": [], "not_final": 1,
                                                                            "recount": True})
    card("H|Merrimack|7", race(2, [c("Ned Nut", 400, True), c("Oz Oak", 380), c("Pat Pine", 300)]),
         {"elected": [{"n": BE.same_name("Ned Nut")}], "not_final": 1})
    card("H|Merrimack|8", race(2, [c("Quin Quince", 400), c("Ray Rowan", 380), c("Sal Sumac", 300)]),
         {"elected": []})
    card("H|Merrimack|9", race(1, [c("Tim Teak", 400), c("Uma Upas", 380)]), {"elected": []})
    card("H|Merrimack|10", race(2, [c("Val Vine", 900, True), c("Wes Willow", 850, True)], scatter=40),
         won("Val Vine", "Wes Willow"))
    card("H|Merrimack|11", race(1, [c("Xi Yew", 900, True)], scatter=5), won("Xi Yew"))
    card("H|Merrimack|12", race(1, [c("Yo Yucca", 500, None), c("Zed Zelkova", 500, None)]), {"elected": []})
    card("H|Merrimack|13", race(1, [c("Al Alder", 700, True), c("Bo Beech", 600)], recounted=True), won("Al Alder"))
    card("H|Merrimack|14", race(1, [c("Cal Cork", 700, True), c("Dot Date", 600)]), won("Cal Cork"),
         hand={"held": {"H|Merrimack|14": ["Cal Cork"]}})
    card("H|Merrimack|15", race(1, [c("Ed Ebony", 700, True)]), won("Ed Ebony"),
         hand={"held": {"H|Merrimack|15": ["Ed Ebony"]}})
    for key, seats, rows, votes in (("H|Merrimack|16", 1, 1, 50), ("H|Merrimack|17", 2, 2, 1),
                                    ("H|Merrimack|18", 1, 1, 1), ("H|Merrimack|19", 2, 3, 99)):
        cands = [c("Fe Fig", 300, nominated=True), c("Gil Ginkgo", 250, nominated=seats > 1),
                 c("Hu Hazel", 100, nominated=False)]
        card(key, race(seats, cands, other_votes=votes, other_rows=rows), {}, primary="R")
    # what a primary's card says of a nominee the count does not settle (build_elections.nominee_words)
    for key, seats, flags, level in (("H|Merrimack|20", 1, (True, False), True), ("H|Merrimack|21", 2, (True, True, False), True),
                                     ("H|Merrimack|22", 2, (True, None, None), True), ("H|Merrimack|23", 2, (True, None, None), False),
                                     ("H|Merrimack|24", 1, (None, None), False)):
        votes = [300, 200, 200] if len(flags) == 3 else [200, 200]
        cands = [c(n, v if level or not i else v - 9 * i, nominated=True) for i, (n, v) in
                 enumerate(zip(("Fe Fig", "Gil Ginkgo", "Hu Hazel"), votes))]
        for x, y in zip(cands, flags):
            x["nominated"] = y
        card(key, race(seats, cands), {}, primary="R")
    return cards


# English that must not be left on a card a Spanish page draws: each chip's, footnote's
# and line's words (names and towns of _race_cards_every_word are chosen to hold none).
_CARD_ENGLISH = re.compile(r"\b(Elected|Nominated|Unopposed|Tied|Recounted|Result not final|recount|"
                           r"write-ins?|Write-ins|seats?|votes?|voters?|points|[Ww]on by|won the|Most votes|gap|"
                           r"Each voter|scattered|candidates?|another party|not shown|Senate|District|"
                           r"floterial|No member-elect|Secretary of State|over|places|winner|tie-breaker|"
                           r"nominees?|nomination|settled)\b")


@check("frontend", "a race card on a Spanish page says every chip and note in Spanish -- Elected, "
       "Nominated, the margin's Unopposed and Tied, the seats, the lines and the footnotes -- and an "
       "English page's card is the card", needs=("build_elections",))
def _election_card_spanish(BE):
    """The owner, 21 November 2026: "Spanish pages can have those terms translated." The
    race card is written in English by build_elections.race_card, for the elections pages
    and a member's Elections tab alike; on the tab app.js's electionWords says each of its
    words in the page's language through tr() and es.json -- as electionIncumbent had said
    Incumbent ("Titular") alone -- matched where the card writes it.

    Over _race_cards_every_word's cards, which between them write every word a card can,
    drawn by renderMemberElections in node: in English the tab carries each card as it
    came, byte for byte; on a Spanish page (window.GR_WORDS, the catalog's Spanish, as
    the build ships it) no English word of a chip, a heading, the line under it, a row,
    a line under the rows, a note or a footnote is left in any card's text
    (_CARD_ENGLISH), Elected, Nominated and the margin's Unopposed are the catalog's
    words in a chip, and Incumbent stays "Titular". Every key the tab asks for is in the
    catalog, its English the tab's. Fails if the card writes a word the tab cannot
    translate, or a translation is missing from the catalog."""
    import html as _h
    import i18n
    cards = _race_cards_every_word(BE)
    es = i18n.catalog("es")["strings"]
    tab = _source("src/pages/app/160-elections-tab.js")
    asked = i18n.tr_calls(tab)
    lost = [(k, en) for k, en in asked if (es.get(k) or {}).get("en") != en or not (es.get(k) or {}).get("es")]
    assert not lost, f"the tab asks for words the catalog has not in that English, or not in Spanish: {lost}"
    words = {k: es[k]["es"] for k, _en in asked}
    rows = [{"d": "2026-11-03", "k": k, "a": "r", "r": "won", "v": 1, "s": 1, "c": cd} for k, cd in cards]
    got = _app_js("(()=>{const m={elections:" + json.dumps(rows) + "};"
                  "const cards=r=>r.map(x=>scope.electionCard(x));"
                  "const en=cards(m.elections);window.GR_WORDS=" + json.dumps(words, ensure_ascii=False) + ";"
                  "window.GR_LANG='es';const es=cards(m.elections);delete window.GR_WORDS;delete window.GR_LANG;"
                  "return [en,es];})()", names=("electionCard",))
    if got is None:
        return "skip", "node, app.js or the stub is not here"
    en, sp = got
    for (key, card), e in zip(cards, en):
        assert card[card.index(">") + 1:] in e, f"the English tab changed {key}'s card"
    # A tied primary with a check beside one of the two says why, on the tab as in the search
    # (28 December 2026: a member's 2022 card read "Tied" over their own check).
    said = {key: (re.findall(r'<p class="elnf"><b>([^<]*)</b></p>', card) or [""])[0] for key, card in cards}
    want = {"H|Merrimack|20": "Tied, settled by a tie-breaker",
            "H|Merrimack|21": "Tied for the last nomination, settled by a tie-breaker",
            "H|Merrimack|22": "Tied for the last nomination", "H|Merrimack|23": "Not every nominee is settled by the file",
            "H|Merrimack|24": "The nominee is not settled by the file", "H|Merrimack|16": "", "H|Merrimack|17": ""}
    assert {k: said[k] for k in want} == want, f"a primary's nominees: {said}"
    left = {}
    for (key, card), s in zip(cards, sp):
        text = " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", s.split('<p class="er-when">', 1)[0]
                                                      + s.split("</p>", 1)[1])).split())
        for title in re.findall(r'title="([^"]*)"', s):
            text += " " + _h.unescape(title)
        bad = sorted(set(_CARD_ENGLISH.findall(text)))
        if bad:
            left[key] = (bad, text[:300])
    assert not left, f"English left on a Spanish card: {left}"
    joined = "".join(sp)
    for k in ("race.unopposed", "race.mg_tied"):
        assert re.search(r'<span class="chip[^"]*"[^>]*>' + re.escape(es[k]["es"]) + "</span>", joined), (
            f"no chip says {k} as {es[k]['es']!r}")
    # An incumbent's asterisk since 25 November 2026: its hidden word and its title (electionIncumbent).
    assert re.search(r'<span class="er-inc" translate="yes" title="' + re.escape(es["race.incumbent_s"]["es"])
                     + r'"><span aria-hidden="true">\*</span><span class="sr">' + re.escape(es["race.incumbent"]["es"])
                     + "</span>", joined), "no asterisk says Incumbent and its title in Spanish"
    # Elected and Nominated are the check mark's words since 25 November 2026 (electionMarks).
    for word, title in (("race.won", "race.won"), ("race.nominated", "race.nominated_t")):
        assert re.search(r'<span class="er-ck" title="' + re.escape(es[title]["es"]) + r'"><svg[^>]*>.*?</svg>'
                         r'<span class="sr">' + re.escape(es[word]["es"]) + "</span>", joined), (
            f"no check mark says {word} as {es[word]['es']!r}, titled {es[title]['es']!r}")
    assert es["race.incumbent"]["es"] == "Titular", "Incumbent is no longer Titular"
    return "ok", (f"{len(cards)} cards writing every word a card can: the English tab draws each as it came; "
                  f"the Spanish leaves no English chip, heading, line or footnote, and {len(asked)} words "
                  "the tab asks for are all in the catalog")


@check("build", "a candidate printed with a middle initial the roster lacks is the member only where the rest is "
       "certain -- the seat held, the party, no rival of the surname, one member; never on a special's card -- "
       "and is then marked Incumbent and shown on their tab like any other",
       needs=("build_member_elections", "build_lsrs"))
def _election_middle_initial(BMEL, BL):
    """The owner, 20 November 2026, from the live site: Strafford 10's Democratic primary of 2026
    marked Loren Selig and Timothy Horrigan as incumbents and not Wayne M. Burton, a sitting member
    the roster names "Burton, Wayne": the letter-for-letter match missed him. Roster.initial_match
    takes the bill requests' rule (build_lsrs.compatible) and holds the rest certain. On a made-up
    court (Wayne Burton and Loren Selig, Democrats sitting for Rockingham 9): "Wayne M. Burton" is
    marked and has his primary row; and he is nobody where another candidate of the surname is in
    the race, where he filed under another party, in a seat he never held, printed "Wayne Q. Burton"
    against a member "Burton, Wayne R." (two initials that differ), "Way Burton" (a bare prefix),
    "Loren Selig Jr." (a suffix alone). A special's card keeps the letter-for-letter rule: Max D.
    Teller in _member_elections_specials."""
    def dem(*a):
        return dict(_mel_member(*a), party="D")
    sitting = [dem("3001", "Burton", "Wayne", "H", "Rockingham", "9"), dem("3002", "Selig", "Loren", "H", "Rockingham", "9"),
               dem("3003", "Hale", "Jo R.", "H", "Rockingham", "9")]
    roster = BMEL.Roster(sitting, [], ["2025-2026", "2023-2024"], rolls=_mel_rolls(BMEL, house=("3001", "3002", "3003")))

    def cand(name, votes, party="d", nominated=True):
        return {"name": name, "party": party, "votes": votes, "write_in": False, "nominated": nominated}

    def primary(*cands, seats=3):
        return {"party": "d", "seats": seats, "floterial": False, "towns": ["Alpha"], "scatter": 0,
                "candidates": list(cands)}
    race = primary(cand("Wayne M. Burton", 900), cand("Loren Selig", 800), cand("Ann Nu", 700),
                   cand("Ty Last", 10, nominated=False))
    inc = BMEL.incumbents("H|Rockingham|9", race, "2026-09-08", roster)
    assert inc == {"Wayne M. Burton", "Loren Selig"}, f"the incumbents of the primary: {set(inc)}"
    doc = {"election": "2026-09-08", "general": "2026-11-03", "races": {"D|H|Rockingham|9": race}}
    rows, _rep = BMEL.primary_rows("2026-09-08", doc, roster)
    assert sorted(rows) == ["3001", "3002"] and rows["3001"][0]["v"] == 900, f"the primary's rows: {dict(rows)}"
    assert rows["3001"][0]["c"].count('class="er-inc"') == 2, "Burton's card does not mark both incumbents"

    def who(name, key="H|Rockingham|9", party="d", others=()):
        r = primary(cand(name, 900, party), *[cand(o, 5) for o in others])
        got, why = roster.certain(name, key, "2026-09-08", r, party, initials=True)
        return [p["id"] for p in got], why
    assert who("Wayne M. Burton") == (["3001"], ""), who("Wayne M. Burton")
    ids, why = who("Wayne M. Burton", others=("Mary Burton",))
    assert ids == [] and "another candidate of that surname" in why, (ids, why)
    assert who("Wayne M. Burton", party="r")[0] == [], "another party's candidate was taken for a Democrat"
    assert who("Wayne M. Burton", key="H|Rockingham|8")[0] == [], "a seat he never held"
    assert who("Jo Q. Hale")[0] == [], "two middle initials that differ were taken as one person"
    assert who("Jo Hale")[0] == ["3003"], "a middle initial on the roster's side only is the same rule"
    assert who("Way Burton")[0] == [], "a bare prefix of a first name was taken"
    assert who("Loren Selig Jr.")[0] == [], "a suffix alone was taken as a middle initial"
    assert who("Wayne Burton")[0] == ["3001"] and who("Wayne Burton", others=("Mary Burton",))[0] == ["3001"], (
        "the letter-for-letter rule changed")
    assert not BMEL.differs("Loren Selig Jr.", "Selig, Loren") and BMEL.differs("Wayne M. Burton", "Burton, Wayne"), (
        "differs: a suffix alone is not a middle initial")
    assert BL.compatible("Wayne M. Burton", "Wayne Burton")[0], "the requests' rule moved"
    return "ok", ("Wayne M. Burton marked and on his tab beside Selig; nobody with a rival Burton, another "
                  "party, another seat, differing initials, a bare prefix or a suffix alone")


@check("build", "a printed name the owner's name forms tie to another is matched as that one on the election "
       "cards -- the seat held and one member still required -- and the three builders that make a roster "
       "pass the forms",
       needs=("build_member_elections", "build_lsrs"))
def _election_name_forms(BMEL, BL):
    """The owner, 20 November 2026: "Marty Jack and Michael Constable can be linked" -- Hillsborough
    10's "Marty Jack" (member "Jack, Martin") and Carroll 8's "Michael Costable Jr." (member
    "Costable, Michael"), which the middle-initial rule rightly leaves apart (a short form not in
    the table; a suffix alone). corrections/name_forms.json is where she ties two forms, and the
    bill requests' matcher already reads it (build_lsrs.name_forms); Roster's `forms` reads the same.
    On a made-up court: with the forms, "Marty Jack" is member 733 in the seat he held and nobody in
    a seat he never held, and "Michael Costable Jr." is 8389 in Carroll 8; without them, both are
    nobody, as before. And build_member_elections.build, build_elections and town_elections each
    hand BL.name_forms() to the Roster they make, so no card reads a name the others do not."""
    sitting = [dict(_mel_member("733", "Jack", "Martin", "H", "Hillsborough", "10"), party="D")]
    former = [_mel_member("8389", "Costable", "Michael", "H", "Carroll", "8", kind="former")]
    forms = {BL._fold("Marty Jack"): "Martin Jack", BL._fold("Michael Costable Jr."): "Michael Costable"}
    tied = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"], forms=forms)
    plain = BMEL.Roster(sitting, former, ["2025-2026", "2023-2024"])

    def who(roster, name, key, party, election="2026-09-08"):
        race = {"party": party, "seats": 3, "floterial": False, "towns": ["Alpha"], "scatter": 0,
                "candidates": [{"name": name, "party": party, "votes": 9, "write_in": False, "nominated": True}]}
        return [m["id"] for m in roster.certain(name, key, election, race, party, initials=True)[0]]
    assert who(tied, "Marty Jack", "H|Hillsborough|10", "d") == ["733"], "a tied form was not matched"
    assert who(tied, "Marty Jack", "H|Hillsborough|11", "d") == [], "a tied form was matched in a seat never held"
    assert who(tied, "Michael Costable Jr.", "H|Carroll|8", "r", "2024-09-10") == ["8389"], "the suffix form"
    assert who(plain, "Marty Jack", "H|Hillsborough|10", "d") == [] and \
        who(plain, "Michael Costable Jr.", "H|Carroll|8", "r", "2024-09-10") == [], "no forms, yet matched"
    assert who(tied, "Martin Jack", "H|Hillsborough|10", "d") == ["733"], "the letter-for-letter rule moved"
    for rel in ("src/pages/build_member_elections.py", "src/pages/build_elections.py", "src/pages/town_elections.py"):
        text = _source(rel)
        made = re.findall(r"Roster\((?:[^()]|\([^()]*\))*\)", text)
        assert made and all("name_forms()" in m for m in made), f"{rel} makes a Roster without the name forms: {made}"
    return "ok", ("Marty Jack is Martin Jack (733) in Hillsborough 10 and nobody in 11; Michael Costable Jr. is "
                  "8389 in Carroll 8; neither without the forms; all three builders pass them")


@check("build", "a surname the State's surname-only files misprint is read as the record's only in the race and "
       "on the day the owner's name forms name (`in`), by the surname rule -- the seat, the party, no namesake, "
       "one member -- and nowhere else; a surname alone with no race, or a race named amiss, stops the build; "
       "each such entry of hers names a race on file that prints its form",
       needs=("build_member_elections", "build_lsrs"))
def _election_surname_forms(BMEL, BL):
    """The owner, 5 December 2026, "Yes, add them", of the surnames the State Primary's files print
    otherwise than the record: 2016's Republican Merrimack 24 prints "Leavitte" (717, nominated) for
    John Leavitt, who won the seat that November, and the tab placed nobody. Those files print a
    surname alone, which the whole-name forms of _election_name_forms cannot tie, so an entry of
    corrections/name_forms.json may name its races, `in`: ["<day> <race key>"], and holds there only
    (build_lsrs.name_forms keys it (day, race key, folded form); Roster.certain reads it). The form
    ties a name and never a seat: on the record of 5 December 2026 it would place nobody, since no
    seat of John Leavitt's is on record for 2015-2016 or 2017-2018 (he printed none on a bill), and
    the made-up court below gives him one.

    The loader: such an entry is keyed by its race, never by its form alone, so no bill request's
    sponsor is matched by it; a surname alone with no `in`, a day that is no day, a primary's key
    with its party ("R|H|Merrimack|24"), an empty `in`, and an `in` that is a string or a mapping
    and not a list each stop the build. On a made-up court: "Leavitte" is nobody without the form and John Leavitt (4401) with it;
    nobody on the general's day, or in Merrimack 20, where a Mary Leavitt held the seat; nobody where
    the race prints a Leavitt too; "Leavitt, X", a misprinted initial, is Jane Leavitt (4403) by its
    form and not taken for her own namesake; a whole name tied for one race holds there and not on
    another day. primary_rows puts the race on 4401's tab, its card printing the file's "Leavitte",
    marked and linked to his page. And each entry of the owner's file that names a race names one on
    file (collected/primary_<year>.json or election_<year>.json of that day) printing its form, so an
    entry that ties nothing fails here instead of doing nothing."""
    tmp = Path(tempfile.mkdtemp(prefix="gr-surname-forms-"))
    word = {"said": "Yes, add them", "by": "the owner", "on": "2026-12-05", "evidence": "made up"}

    def read(*entries):
        (tmp / "f.json").write_text(json.dumps({"forms": [dict(word, **e) for e in entries]}), encoding="utf-8")
        return BL.name_forms(tmp / "f.json")

    def stops(entry):
        try:
            read(entry)
        except AssertionError:
            return True
        return False
    lv = {"form": "Leavitte", "is": "Leavitt"}
    try:
        forms = read(dict(lv, **{"in": ["2016-09-13 H|Merrimack|24"]}),
                     {"form": "Leavitt, X", "is": "Leavitt, J", "in": ["2016-09-13 H|Merrimack|22"]},
                     {"form": "Marty Jack", "is": "Martin Jack", "in": ["2024-09-10 H|Hillsborough|10"]})
        bad = {"a surname alone with no race": lv,
               "a day that is no day": dict(lv, **{"in": ["2016-13-09 H|Merrimack|24"]}),
               "a primary's key with its party": dict(lv, **{"in": ["2016-09-13 R|H|Merrimack|24"]}),
               "an empty in": dict(lv, **{"in": []}),
               "an in that is not a list": dict(lv, **{"in": "2016-09-13 H|Merrimack|24"}),
               "an in that is a mapping": dict(lv, **{"in": {"2016-09-13 H|Merrimack|24": True}})}
        read_anyway = [why for why, e in bad.items() if not stops(e)]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert forms == {("2016-09-13", "H|Merrimack|24", "leavitte"): "Leavitt",
                     ("2016-09-13", "H|Merrimack|22", "leavittx"): "Leavitt, J",
                     ("2024-09-10", "H|Hillsborough|10", "martyjack"): "Martin Jack"}, (
        f"the entries for named races are not keyed by their race alone: {forms}")
    assert not read_anyway, f"read, where it should stop the build: {read_anyway}"

    leavitts = [_mel_member("4401", "Leavitt", "John", "H", "Merrimack", "24"),
                _mel_member("4402", "Leavitt", "Mary", "H", "Merrimack", "20"),
                _mel_member("4403", "Leavitt", "Jane", "H", "Merrimack", "22")]
    court = BMEL.Roster(leavitts, [], ["2017-2018", "2015-2016"], forms=forms)
    plain = BMEL.Roster(leavitts, [], ["2017-2018", "2015-2016"])

    def race(*names, surnames=True):
        out = {"party": "r", "seats": 2, "floterial": False, "towns": ["Alpha"], "scatter": 0,
               "candidates": [{"name": n, "party": "r", "votes": v, "write_in": False, "nominated": i < 2}
                              for i, (n, v) in enumerate(names)]}
        return dict(out, surnames=True) if surnames else out

    def who(roster, name, key, day, r):
        return [m["id"] for m in roster.certain(name, key, day, r, "r", initials=True)[0]]
    m24 = race(("Kotowski", 850), ("Leavitte", 717), ("Winterton", 171))
    assert who(plain, "Leavitte", "H|Merrimack|24", "2016-09-13", m24) == [], "a misprint matched with no form"
    assert who(court, "Leavitte", "H|Merrimack|24", "2016-09-13", m24) == ["4401"], "the form for the race was not read"
    assert who(court, "Leavitte", "H|Merrimack|24", "2016-11-08", m24) == [], "the form held on another day"
    assert who(court, "Leavitte", "H|Merrimack|20", "2016-09-13", m24) == [], (
        "the form held in another race, where another Leavitt held the seat")
    twin = race(("Kotowski", 850), ("Leavitte", 717), ("Leavitt", 171))
    assert who(court, "Leavitte", "H|Merrimack|24", "2016-09-13", twin) == [], (
        "matched where the race prints a Leavitt too")
    m22 = race(("Kotowski", 850), ("Leavitt, X", 717), ("Winterton", 171))
    assert who(plain, "Leavitt, X", "H|Merrimack|22", "2016-09-13", m22) == [] and \
        who(court, "Leavitt, X", "H|Merrimack|22", "2016-09-13", m22) == ["4403"], (
        "a misprinted initial: nobody without its form, and the candidate taken for her own namesake with it")
    jack = BMEL.Roster([dict(_mel_member("733", "Jack", "Martin", "H", "Hillsborough", "10"), party="D")], [],
                       ["2025-2026", "2023-2024"], forms=forms)
    h10 = race(("Marty Jack", 900), ("Roe", 800), ("Doe", 100), surnames=False)
    assert [m["id"] for m in jack.certain("Marty Jack", "H|Hillsborough|10", "2024-09-10", h10, "d",
                                          initials=True)[0]] == ["733"] and \
        jack.certain("Marty Jack", "H|Hillsborough|10", "2026-09-08", h10, "d", initials=True)[0] == [], (
        "a whole name tied for one race: matched otherwise than there, on that day")
    doc = {"election": "2016-09-13", "general": "2016-11-08", "races": {"R|H|Merrimack|24": m24}}
    rows, _rep = BMEL.primary_rows("2016-09-13", doc, court)
    got = [(r["k"], r["r"], r["v"]) for r in rows.get("4401", [])]
    assert got == [("H|Merrimack|24", "most", 717)], f"John Leavitt's tab: {got}"
    card = rows["4401"][0]["c"]
    me = re.findall(r'<li class="er-row er-me">(.*?)</li>', card)
    assert len(me) == 1 and "Leavitte" in me[0] and 'href="legislator/john-leavitt"' in me[0] \
        and not re.search(r"Leavitt(?!e)", card), f"the card's row for the misprint: {me}"

    real = sorted(k for k in BL.name_forms() if isinstance(k, tuple))
    if not real:
        return "ok", ("Leavitte is John Leavitt only in 2016's Merrimack 24 primary, by its form, and nobody "
                      "without it, on the general's day, in another seat or beside a Leavitt; a misprinted "
                      "initial is not its own namesake; a whole name holds in its race; the tab and card hold; "
                      "six ill-made entries stop the build; the owner's file ties no surname for a race yet")
    printed = {}
    for p in sorted(Path("collected").glob("primary_*.json")) + sorted(Path("collected").glob("election_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for k, r in (d.get("races") or {}).items():
            g = k if k[:2] in ("H|", "S|") else k.split("|", 1)[-1]
            printed.setdefault((d.get("election"), g), set()).update(
                BL._fold(c.get("name")) for c in r.get("candidates") or [])
    idle = [k for k in real if k[2] not in printed.get(k[:2], ())]
    assert not idle, f"corrections/name_forms.json names a race on file that prints no such name: {idle}"
    return "ok", ("Leavitte is John Leavitt only in 2016's Merrimack 24 primary, by its form, and nobody without "
                  "it, on the general's day, in another seat or beside a Leavitt; a misprinted initial is not its "
                  "own namesake; a whole name holds in its race; the tab and card hold; six ill-made entries stop "
                  f"the build; the owner's file ties {len(real)} name(s) for a race, each printed there: "
                  + "; ".join(f"{d} {k} {f}" for d, k, f in real))


@check("data", "on today's roster, results and roll calls, the incumbents' marks fall where the record says: "
       "Alice Wade not in 2024, when she was first elected, and marked in 2026; Southworth and Johnson marked "
       "on 2024's Strafford 11; Berry and Germana, who had left, not; the marks counted by year",
       needs=("build_member_elections", "build_members_elect", "build_elections"))
def _election_incumbents_on_file(BMEL, BME, BE):
    """The owner's own cases on a built site's roster (site/legislators.json, former.json, meta.json),
    its members' files (site/legislators/<id>.json: the roll calls, build_member_elections.roll_calls)
    and collected/election_<year>.json. 19 November 2026: Wade (11286) first won Strafford 15 in 2024
    and is not marked there, and is marked in Strafford 21 in 2026. 27 November 2026: on 2024's
    Strafford 11, Thomas Southworth (918) and Erik Johnson (11134) are marked beside Janet Wall --
    neither sponsored a bill in 2023-2024, Johnson on the roll calls from 28 March 2024, and both are
    on the House's last roll call day before the election, 10 October; Ross Berry (9919), whose last
    roll call of 2024 is 9 May, is not marked on Hillsborough 44, nor Dylan Germana (11166), whose
    last is 8 January 2026, on 2026's Cheshire 1. Each is held where the roster and the race have
    the person."""
    site = Path("site")
    need = [site / "legislators.json", site / "former.json", site / "meta.json", site / "districts.json"]
    if not all(p.is_file() for p in need):
        return "skip", "not here: " + ", ".join(p.as_posix() for p in need if not p.is_file())
    import build_date
    sitting, former, meta, districts = (json.loads(p.read_text(encoding="utf-8")) for p in need)
    history = BME.load_history(BME.SPONSORS_DEFAULT)
    rolls = BMEL.roll_calls(site)
    if not rolls:
        return "skip", "not here: a member file with a recorded vote under site/legislators/"
    roster = BMEL.Roster(sitting, former, meta.get("terms") or [], history, rolls=rolls)
    if "11286" not in roster.members:
        return "skip", "Alice Wade (11286) is not on this roster"
    cases = {("2024", "H|Strafford|15", "11286"): False, ("2026", "H|Strafford|21", "11286"): True,
             ("2024", "H|Strafford|11", "918"): True, ("2024", "H|Strafford|11", "11134"): True,
             ("2024", "H|Hillsborough|44", "9919"): False, ("2026", "H|Cheshire|1", "11166"): False}
    by_year, seen = {}, {}
    items = BE.elections_on_file("collected")
    for election, _p, doc in items:
        # The page's own way: the winners members_elect links, then the hand file, then the rule.
        races_me, _rep, hand = BE.decided(doc, sitting, former, districts, BME.HAND_DEFAULT,
                                          build_date.today().isoformat(), BE.settled_in(items, election), history)
        n = 0
        for k, race in doc["races"].items():
            drawn = {e["n"]: e for e in (races_me.get(k) or {}).get("elected") or []}
            said = (hand.get("matches") or {}).get(k) or {}
            inc = BMEL.incumbents(k, race, election, roster, drawn, said)
            n += len(inc)
            for (year, key, mid), _want in cases.items():
                if year == election[:4] and key == k:
                    for c in race["candidates"]:
                        m = BMEL.member_for(c, k, race, election, drawn, said, roster)
                        if m and m["id"] == mid:
                            seen[(year, key, mid)] = BE.same_name(c["name"]) in inc
        by_year[election[:4]] = n
    assert {k: seen.get(k) for k in cases if k[2] == "11286"} == {k: v for k, v in cases.items() if k[2] == "11286"}, (
        f"Wade's marks: {seen}")
    wrong = {k: v for k, v in seen.items() if v != cases[k]}
    assert not wrong, (f"marked against the roll calls, or not marked with them: {wrong} "
                       f"(the House's last roll call day before 2024's election: {rolls.last_day('H', '2024-11-05')})")
    return "ok", ("Wade unmarked in 2024 and marked in 2026; " + ", ".join(
        f"{roster.members[mid]['name'].split(',')[0]} {'marked' if v else 'unmarked'} on {y}'s {BME.race_words(k)}"
        for (y, k, mid), v in sorted(seen.items()) if mid != "11286") + "; marks by year: "
                  + ", ".join(f"{y} {n}" for y, n in sorted(by_year.items())))


# THE ELECTIONS BEFORE 2024 (10 November 2026; branch dec/results-2016-2022). The
# Secretary of State's files for 2016-2022 print a surname for a House
# candidate, "Scatter" for the write-ins nobody named, no day, a Recount row
# or a BLC column for a recount; 2016 has no Strafford House file and no State
# Senate; and the 2012 districts' table is on no disk, so 2016-2020 are held
# to none. These checks hold that on made-up files, which need no saved ones.

def _legacy_book(path, rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    wb.save(path)


@check("build", "the results reader reads the 2016-2022 layout (a surname for a candidate, Scatter, a "
                "Recount row, a named w-in, a mistyped District, a results page with a cell holding two "
                "rows), holds an election with no district table to none and says so, and lists a county "
                "and the Senate that are not on file instead of filling them",
       needs=("parse_sos_results",))
def _elect_older_layout(PSR):
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return "skip", "openpyxl is not installed"
    root = Path(tempfile.mkdtemp(prefix="gr-sos-old-"))
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        title = ["State of New Hampshire - 2018 General Election"]
        _legacy_book(d / "2018-ge-house-belknap.xlsx", [
            title, ["State Representatives - BELKNAP County"], [],
            ["District No. 1 (1)", "Gray, r", "Hale ,d", "Scatter"],
            ["Alpha", 100, 90, 1], ["Beta", 50, 70, None], ["TOTALS", 150, 160, 1], [],
            ["Distict No. 2 (1)", "Cole, r", "Dunn, d", "Scatter"],
            ["Gamma", 300, 301, 2], ["Recount", 303, 301]])
        _legacy_book(d / "2018-ge-house-carroll.xlsx", [
            title, ["State Representative - CARROLL County"], [],
            ["District No. 1 (1)", "Eve, r", "Fox w-in", "Scatter"], ["Delta", 10, 3, 0]])
        try:
            PSR.read_all(root, 2018, None)
            raise AssertionError("a year with eight counties not on file was read without partial")
        except PSR.Refused as e:
            assert "no 2018 House results" in str(e), f"refused, but not for the counties: {e}"
        doc = PSR.read_all(root, 2018, None, partial=True)
        races = doc["races"]
        assert sorted(races) == ["H|Belknap|1", "H|Belknap|2", "H|Carroll|1"], f"races: {sorted(races)}"
        b1, b2, c1 = races["H|Belknap|1"], races["H|Belknap|2"], races["H|Carroll|1"]
        assert b1["surnames"] and b1["seats"] == 1 and b1["towns"] == ["Alpha", "Beta"], f"belknap 1: {b1}"
        assert [(c["name"], c["votes"], c["elected"]) for c in b1["candidates"]] == [
            ("Gray", 150, False), ("Hale", 160, True)], f"belknap 1's count: {b1['candidates']}"
        assert b1["scatter"] == 1, f"a blank Scatter cell was not read as none: {b1['scatter']}"
        assert b2.get("recounted") and [(c["name"], c["votes"], c["elected"]) for c in b2["candidates"]] == [
            ("Cole", 303, True), ("Dunn", 301, False)], f"the Recount row was not the count: {b2}"
        assert any("one letter off District" in n for n in doc["_notes"]), "the mistyped District was not said"
        fox = next(c for c in c1["candidates"] if c["name"] == "Fox")
        assert fox["write_in"] and fox["votes"] == 3 and fox["party"] == "", f"a named w-in: {fox}"
        assert doc["_notes"][0].startswith("The districts of 2018 are the 2012 districts"), (
            "an election held to no district table did not say so first")
        assert doc["_not_on_file"] == {"counties": [c.title() for c in PSR.COUNTIES
                                                    if c not in ("belknap", "carroll")],
                                       "senate": True}, f"not on file: {doc['_not_on_file']}"
        assert any(n.startswith("Not on file: the State Senate") for n in doc["_notes"]), (
            "the missing Senate was not in the notes")
        # The text goes round again as the committed file does.
        assert json.loads(PSR.dumps(doc))["_not_on_file"] == doc["_not_on_file"], "dumps dropped what is not on file"
        # A results page whose cell holds two rows is two rows (2018 Strafford).
        html = root / "page.html"
        html.write_text("<table><tr><td><p>TOTALS</p><p>District No. 19 (1)FL</p></td>"
                        "<td><p>2,215</p><p>Coleman, r</p></td><td><p>&nbsp;</p></td></tr>"
                        "<tr><td colspan=3><p>State of New Hampshire - 2018 General Election</p></td></tr></table>"
                        "<table><tr><td><p>State of New Hampshire - 2018 General Election</p></td></tr>"
                        "<tr><td><p>Dover</p></td><td><p>1,000</p></td></tr></table>", encoding="utf-8")
        got = PSR.html_sheets(html)
        assert got[0][1][:2] == [["TOTALS", 2215, None], ["District No. 19 (1)FL", "Coleman, r", None]], (
            f"a fused cell was not split: {got[0][1][:2]}")
        assert got[1][1] == [["Dover", 1000]], f"the second table's repeated title was kept: {got[1][1]}"
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("surnames, Scatter, a Recount row, a w-in and a mistyped District read; no table said; "
                  "eight counties and the Senate listed as not on file; a fused page cell split")


@check("build", "an election before the latest on file is final by rule, a recount in its results still "
                "saying so, a tie still not final and the owner's marks still holding; the latest "
                "election is judged as ever, by the recount deadline",
       needs=("build_members_elect", "build_elections"))
def _elect_settled_rule(BME, BE):
    def race(seats, cands, **more):
        return {"seats": seats, "floterial": False, "towns": ["Alpha"], "scatter": 0, "surnames": True,
                "candidates": [{"name": n, "party": "r", "votes": v, "write_in": False, "elected": e}
                               for n, v, e in cands], **more}
    res = {"election": "2018-11-06", "term": "2019-2020", "races": {
        "H|Belknap|1": race(1, [("Gray", 150, True), ("Hale", 100, False)]),
        "H|Belknap|2": race(1, [("Cole", 303, True), ("Dunn", 301, False)], recounted=True),
        "H|Belknap|3": race(1, [("Ives", 10, None), ("Jay", 10, None)]),
        "H|Belknap|4": race(1, [("Kay", 9, True), ("Lee", 5, False)])}}
    empty = {"matches": {}, "not_final": {"H|Belknap|4": {"recount": True}}, "held": {}, "party": {},
             "recount_deadline": None}
    nf = lambda races: {k: (len(v["elected"]), v["not_final"], v.get("recount")) for k, v in races.items()}
    open_, _r = BME.members_elect(res, [], [], None, empty, "2026-11-10")
    assert nf(open_) == {"H|Belknap|1": (0, 1, None), "H|Belknap|2": (1, 0, None),
                         "H|Belknap|3": (0, 1, None), "H|Belknap|4": (0, 1, True)}, (
        f"with no deadline and not settled, only the recounted race is final: {nf(open_)}")
    shut, rep = BME.members_elect(res, [], [], None, empty, "2026-11-10", settled=True)
    assert nf(shut) == {"H|Belknap|1": (1, 0, None), "H|Belknap|2": (1, 0, None),
                        "H|Belknap|3": (0, 1, None), "H|Belknap|4": (0, 1, True)}, (
        f"settled: every race final but the tie and the owner's mark: {nf(shut)}")
    assert rep["pending"] == "" and open_ and BME.recount_open("2026-11-10", None, "2018-11-06"), (
        "settled still says a recount deadline is pending")
    assert BE.settled_in([("2018-11-06", 0, 0), ("2020-11-03", 0, 0)], "2018-11-06") and \
        not BE.settled_in([("2018-11-06", 0, 0), ("2020-11-03", 0, 0)], "2020-11-03"), (
        "settled_in is not 'before the latest on file'")
    assert BE.mapped("2022-11-08") and BE.mapped("2026-11-03") and not BE.mapped("2020-11-03"), (
        "an election held on the 2012 districts was given a map")
    assert BME.on_this_map("2021-2022", 2020) and not BME.on_this_map("2021-2022", 2022) and \
        BME.on_this_map("2023-2024", 2022) and BME.on_this_map("2023-2024", 2024), (
        "a seat in a term on the old districts counted for an election on the new")
    # The page of such an election: no map, what is not on file said, no deadline spoken of.
    res["_not_on_file"] = {"counties": ["Strafford"], "senate": True}
    body = BE.page_body("2018-11-06", res, shut, rep, empty, Path("site"), [], True)
    assert "ermap" not in body and "There is no map here" not in body and "no map here" in body, (
        "an election on the 2012 districts was drawn a map, or not told why it has none")
    assert "Strafford County" in body and "the State Senate results" in body and \
        "some not on file" in body, "what is not on file is not said on the page"
    assert "long past" in body and "Result not final" in body and "No deadline" not in body, (
        "the settled election's page speaks of a recount deadline, or hides its tie")
    assert "State Senate</h4>" not in body and "Senate</button>" not in body, "a Senate tab with no races"
    return "ok", ("settled: a race final unless tied or held by the owner; unsettled: only a recounted "
                  "race; no map for 2012's districts, what is not on file said; no seat carried "
                  "across 2022")


@check("build", "a winner printed as a surname is linked by the seat held in the term the election elected "
                "(or, where nobody printed it, the term before and a vote in the term after), a loss only "
                "by the surname, the seat, the party and no twin in the race, never across the 2022 "
                "redistricting",
       needs=("build_member_elections", "build_members_elect"))
def _member_elections_surnames(BMEL, BME):
    sponsors = {
        "2021-2022": {"HB1": [{"member_id": "3001", "chamber": "H", "county": "Rockingham", "district": "1"},
                              {"member_id": "3002", "chamber": "H", "county": "Rockingham", "district": "2"}]},
        "2019-2020": {"HB9": [{"member_id": "3003", "chamber": "H", "county": "Rockingham", "district": "1"},
                              {"member_id": "3005", "chamber": "H", "county": "Rockingham", "district": "2"},
                              {"member_id": "3007", "chamber": "H", "county": "Rockingham", "district": "5"},
                              {"member_id": "3008", "chamber": "H", "county": "Rockingham", "district": "4"}]}}
    hist = BME.seat_history(sponsors)
    assert hist["3001"] == {"2021-2022": ["H|Rockingham|1"]}, f"seat_history: {hist['3001']}"
    history = {"seats": hist, "served": {"3008": ["2021-2022"]}}
    former = [_mel_member("3001", "Hart", "Ann", "H", "Rockingham", "1", "former", ["2021-2022"]),
              _mel_member("3002", "Moss", "Dee", "H", "Rockingham", "2", "former", ["2021-2022"]),
              _mel_member("3003", "Lowe", "Bob", "H", "Rockingham", "1", "former", ["2019-2020"]),
              _mel_member("3005", "Pike", "Nan", "H", "Rockingham", "2", "former", ["2019-2020"]),
              _mel_member("3007", "Kay", "Joe", "H", "Rockingham", "5", "former", ["2019-2020"]),
              _mel_member("3008", "Ward", "Sam", "H", "Rockingham", "4", "former", ["2021-2022"])]
    def race(cands):
        return {"seats": 1, "floterial": False, "towns": ["Alpha"], "scatter": 0, "surnames": True,
                "candidates": [{"name": n, "party": p, "votes": v, "write_in": False, "elected": e}
                               for n, p, v, e in cands]}
    res = {"election": "2020-11-03", "term": "2021-2022", "races": {
        "H|Rockingham|1": race([("Hart", "r", 500, True), ("Lowe", "d", 400, False)]),
        "H|Rockingham|2": race([("Moss", "r", 500, True), ("Pike", "r", 400, False)]),
        "H|Rockingham|4": race([("Ward", "r", 500, True), ("Zed", "d", 400, False)])}}
    hand = {"matches": {}, "not_final": {}, "held": {}, "party": {}, "recount_deadline": None}
    races, _rep = BME.members_elect(res, [], former, None, hand, "2026-11-10", True, history)
    ids = {k: [e.get("id") for e in v["elected"]] for k, v in races.items()}
    assert ids == {"H|Rockingham|1": ["3001"], "H|Rockingham|2": ["3002"], "H|Rockingham|4": ["3008"]}, (
        f"the winners were not linked by the seat held: {ids}")
    # A winner with no history, and a member whose last term is another, is not linked by surname alone.
    far = [_mel_member("3001", "Hart", "Ann", "H", "Rockingham", "1", "former", ["2019-2020"])]
    races, _rep = BME.members_elect(res, [], far, None, hand, "2026-11-10", True,
                                    {"seats": {}, "served": {}})
    assert all(not e.get("id") for v in races.values() for e in v["elected"]), (
        "a surname alone linked a winner to a member who held no such seat")
    roster = BMEL.Roster([], former, ["2025-2026"], history)
    people = BME.People([], former, BME.ballot_of(res))
    races, _rep = BME.members_elect(res, [], former, None, hand, "2026-11-10", True, history)
    rows, rep = BMEL.election_rows("2020-11-03", res, races, hand, roster, people)
    assert rows["3001"][0]["r"] == "won" and rows["3005"][0]["r"] == "lost", (
        f"Pike held Rockingham 2 the term before and filed under the party: {rows.get('3005')}")
    assert "3003" not in rows, "Lowe, a Democrat, was matched to Bob Lowe, a Republican"
    assert "3007" not in rows, "a member of another seat was matched by surname"
    # The twin in the race: a second candidate of the surname leaves the loss to the owner.
    res["races"]["H|Rockingham|2"]["candidates"].append(
        {"name": "Pike Jr.", "party": "r", "votes": 5, "write_in": False, "elected": False})
    rows, rep = BMEL.election_rows("2020-11-03", res, races, hand, roster, people)
    assert "3005" not in rows, "a loss was matched with a second candidate of the surname in the race"
    # 2022: the term before was on the old districts, so its seat is no evidence.
    res22 = {"election": "2022-11-08", "term": "2023-2024", "races": {
        "H|Rockingham|5": race([("Moss", "r", 500, True), ("Kay", "r", 400, False)])}}
    races22, _rep = BME.members_elect(res22, [], former, None, hand, "2026-11-10", True, history)
    rows, rep = BMEL.election_rows("2022-11-08", res22, races22, hand, roster, people)
    assert "3007" not in rows, "a seat held on the 2012 districts was matched to a race of 2022's"
    return "ok", ("winners linked by the seat held, a loss by surname, seat and party, a twin, a missing "
                  "history and the 2022 redistricting each leaving it to the owner")


@check("build", "the elections steps say so loudly when the seat history's inputs (text_sponsors.json, "
                "past_sponsors.json, generated/careers.json) are missing or empty, naming each file and "
                "the rows they could not link, and say nothing when all are there",
       needs=("build_members_elect",))
def _elect_history_gaps(BME):
    root = Path(tempfile.mkdtemp(prefix="gr-hist-"))
    try:
        paths = [root / "text_sponsors.json", root / "past_sponsors.json", root / "careers.json"]
        gaps = BME.history_gaps(*paths)
        assert len(gaps) == 3 and all("is missing" in g for g in gaps), f"missing files not named: {gaps}"
        line = BME.gap_line(gaps, 7, "winner(s)")
        assert line.startswith("WARNING") and "text_sponsors.json is missing" in line and \
            "careers.json is missing" in line and " 7 winner(s)" in line, f"the line: {line}"
        for p in paths:
            p.write_text("{}", encoding="utf-8")
        assert all("is empty" in g for g in BME.history_gaps(*paths)), "empty files passed quietly"
        for p in paths:
            p.write_text('{"a": 1}', encoding="utf-8")
        assert BME.history_gaps(*paths) == [] and BME.gap_line([], 3, "winner(s)") == "", (
            "files that are there were reported")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", "missing and empty inputs named with the count unlinked; present ones silent"


@check("build", "a member's Elections tab is drawn in the member's own file from the built elections "
       "page: each row's link is a real race on a built elections page, only a member with a row has "
       "the key, and a rerun leaves nothing stale",
       needs=("build_member_elections", "build_members_elect", "build_elections"))
def _member_elections_built(BMEL, BME, BE):
    if _elect_absent():
        return "skip", "not here: " + ", ".join(_elect_absent())
    root = Path(tempfile.mkdtemp(prefix="mel_"))
    try:
        site = _elect_fixture(root)
        if not (site / "district_map.json").exists() or not (site / "legislators").is_dir():
            return "skip", "the fixture's build wrote no district_map.json or legislators/"
        (root / "corrections").mkdir(exist_ok=True)
        (root / "corrections" / "members_elect.json").write_text(json.dumps(_ELECT_HAND), encoding="utf-8")
        # The three former members the fixture adds have no file of their own.
        for m in _ELECT_FORMER:
            (site / "legislators" / f"{m['id']}.json").write_text(json.dumps({"id": m["id"]}), encoding="utf-8")
        env = {"GRANITE_BUILD_DATE": _ELECT_IN}
        for script in ("build_elections.py", "build_member_elections.py"):
            r = _run([sys.executable, _paths.script(script), "--site", "site"] + (
                ["--report", "reports/elections_uncertain.md"] if script == "build_member_elections.py" else []),
                cwd=root, capture_output=True, text=True, timeout=300, env=env)
            assert r.returncode == 0, f"{script} failed: {(r.stderr or r.stdout)[-600:]}"
        page = (site / "elections" / "2026-11-03-general.html").read_text(encoding="utf-8")
        ids = set(re.findall(r'<article class="er-race" id="([^"]+)"', page))
        withkey = {}
        for f in (site / "legislators").glob("*.json"):
            doc = json.loads(f.read_text(encoding="utf-8"))
            if doc.get("elections"):
                withkey[f.stem] = doc["elections"]
        assert withkey, "no member's file has an elections list on the fixture"
        for mid, rows in withkey.items():
            assert [r["d"] for r in rows] == sorted((r["d"] for r in rows), reverse=True), (
                f"{mid}: not newest first")
            for r in rows:
                assert r["a"] in ids and r["a"] == BE.race_id(r["k"]), (
                    f"{mid}: {r['a']} is no race card on the built {r['d']} page")
                assert (site / "elections" / f"{r['d']}-general.html").exists(), (
                    f"{mid}: {r['d']} has no built elections page")
        # Jodi Nelson sat for Rockingham 13 and was re-elected; the fixture's own sitting member.
        won = {mid for mid, rows in withkey.items() if any(r["r"] == "won" for r in rows)}
        assert won, "no member won a race on the fixture"
        written = (root / "reports" / "elections_uncertain.md")
        assert written.exists(), "the owner's list of uncertain races was not written"
        # A rerun is the same; and with no results there is no key anywhere.
        before = {f.stem: f.read_bytes() for f in (site / "legislators").glob("*.json")}
        r = _run([sys.executable, _paths.script("build_member_elections.py"), "--site", "site"],
                 cwd=root, capture_output=True, text=True, timeout=300, env=env)
        assert r.returncode == 0 and before == {f.stem: f.read_bytes() for f in (site / "legislators").glob("*.json")}, (
            "a rerun changed the members' files")
        (root / "collected" / "election_2026.json").unlink()
        r = _run([sys.executable, _paths.script("build_member_elections.py"), "--site", "site"],
                 cwd=root, capture_output=True, text=True, timeout=300, env=env)
        assert r.returncode == 0, f"with no results: {(r.stderr or r.stdout)[-400:]}"
        assert not any("elections" in json.loads(f.read_text(encoding="utf-8"))
                       for f in (site / "legislators").glob("*.json")), (
            "a member's file kept an elections list after the results were gone")
        return "ok", (f"{len(withkey)} members' files on the fixture, every link a race card on the "
                      "built page, newest first, a rerun the same, none left once the results go")
    finally:
        shutil.rmtree(root, ignore_errors=True)


@check("build", "election week's helper drafts from what the steps print, proposes only what the "
       "step could not be sure of, places the recount schedule's races, reads a statewide count "
       "only, waits and finishes as it should, asks nobody and writes only logs/",
       needs=("election_week", "build_members_elect"))
def _election_week_helper(EW, BME):
    """src/ops/election_week.py (29 October 2026): the routine work around
    saving the Secretary of State's files, which stays a person's. Its
    drafts are read off build_members_elect.say_report's own printing, so a
    change to that printing that the drafter no longer reads fails here, not
    on election night. And the review's cases: a NOT LINKED line proposes
    its one member only where the step could not be sure of a first name,
    never a rival or another county's; the recount schedule's phrasings --
    "Rockingham 13", "29F", "SD 9", "Districts 12 and 13", a withdrawn one,
    a time -- are placed, or listed, never dropped; a sheet of county blocks
    gives no statewide count without a statewide row; check waits, finishes,
    runs once more for a new upload, and does not finish on a step that
    showed nobody; and it asks nobody and writes only logs/."""
    import contextlib
    import io
    report = {"unlinked": [("H|Coos|5", "Peter Morency",
                            "the first name fits only as the start of the sitting member's, by "
                            "three letters or one letter more: Rep. Pete Morency (R - Coos 5) "
                            "[8401] sits for Coos 5"),
                           ("H|Hillsborough|12", "Pat Long",
                            "another candidate on the ballot answers to the name of the sitting "
                            "member: Rep. Patrick Long [123]: rivals"),
                           ("H|Merrimack|9", "Pat Smith", "two members: Rep. A [1]; Rep. B [2]")],
              "new": [("H|Hillsborough|10", "Marty Jack", BME.NEW)],
              "short": [("H|Coos|5", 1, 0, 0, 0, True)], "notes": ["a note"], "pending": ""}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        BME.say_report(report, Path("corrections/members_elect.json"), "2026-11-03")
    rows = EW.step_rows(buf.getvalue())
    assert [len(rows[k]) for k in ("NOT LINKED", "NEW", "DO NOT ADD UP", "NOTES")] == [3, 1, 1, 1], (
        f"the drafter no longer reads build_members_elect's report: {rows}")
    roster = [("733", "Jack, Martin", "H", "Hillsborough", "10", "sitting"),
              ("9", "Jack, Other", "H", "Coos", "1", "sitting")]
    d = EW.draft_matches(rows, "2026-11-03", roster)
    m, ev = d["2026-11-03"]["matches"], d["_evidence"]
    assert m == {"H|Coos|5": {"Peter Morency": "8401"}, "H|Hillsborough|12": {"Pat Long": None},
                 "H|Merrimack|9": {"Pat Smith": None}, "H|Hillsborough|10": {"Marty Jack": None}}, (
        f"the drafted matches (a rival's id is never proposed): {m}")
    assert "Martin Jack [733]" in ev["H|Hillsborough|10"]["Marty Jack"] and \
        "Other" not in ev["H|Hillsborough|10"]["Marty Jack"], (
        f"a NEW name's same-surname member of its county is not named to check: {ev}")
    races = {k: {} for k in ("H|Hillsborough|12", "H|Hillsborough|13", "H|Hillsborough|40",
                             "H|Rockingham|13", "H|Merrimack|29", "H|Strafford|18", "S|24", "S|9")}
    sched = ("9:00 AM State Representative, Hillsborough County District 12 (Hudson)\n"
             "1:00 PM Hillsborough County, District No. 40 - State Representatives\n"
             "9:00 AM State Senate District 24\nRockingham 13 (Raymond, Stratham)\n"
             "Merrimack 29F\nSD 9\nHillsborough County Districts 12 and 13\n"
             "Hillsborough County District 12, 2 seats\nStrafford 18 recount WITHDRAWN\n"
             "2:00 PM Grafton Dist. 99\nTuesday, November 10\n")
    draft, unplaced = EW.draft_recounts(sched, races, "2026-11-09", "2026-11-06", "2026-11-03")
    assert sorted(draft["2026-11-03"]["not_final"]) == sorted(k for k in races if k != "H|Strafford|18") \
        and draft["2026-11-03"]["recount_deadline"] == "2026-11-06" and \
        unplaced == ["Strafford 18 recount WITHDRAWN", "2:00 PM Grafton Dist. 99"], (
            f"the recount draft: {sorted(draft['2026-11-03']['not_final'])} {unplaced}")
    root = Path(tempfile.mkdtemp(prefix="ew_"))
    here = Path.cwd()
    try:
        import openpyxl
    except ImportError:
        openpyxl = None
    try:
        if openpyxl is not None:
            def book(name, rows):
                wb = openpyxl.Workbook()
                ws = wb.active
                for r in rows:
                    ws.append(r)
                wb.save(root / name)
                return root / name
            head = [["Question No. 1"], [], ["Town", "Yes", "No", "Blank", "Overvotes"],
                    ["Concord", 9000, 3000, 800, 2]]
            c = EW.question_count(book("one.xlsx", head + [["TOTALS", 14000, 5500, 1200, 3]]))
            assert (c["yes"], c["no"], c["blank"], c["over"]) == (14000, 5500, 1200, 3), c
            row = EW.draft_cacr(c, "https://www.sos.nh.gov/x", "CACR13", "2026-11-05")
            assert row["two_thirds"]["ratified"] and row["row"]["yes"] == 14000, row
            blocks = [["Question No. 1"]]
            for county, (y, n) in (("Belknap", (10, 5)), ("Sullivan", (7, 3))):
                blocks += [[county + " County"], ["Town", "Yes", "No"], ["A", y, n], ["Totals", y, n]]
            for name, rows_, want in (("blocks.xlsx", blocks, None),
                                      ("state.xlsx", blocks + [["State Totals", 17, 8]], (17, 8))):
                try:
                    got = EW.question_count(book(name, rows_))
                    got = (got["yes"], got["no"])
                except SystemExit:
                    got = None
                assert got == want, f"{name}: a county's total read as the state's, or none: {got}"
        # check(), its steps stubbed: waits, finishes, runs again for a new
        # upload, and does not finish on a step that showed nobody.
        src = root / "records" / "sources"
        src.mkdir(parents=True)
        os.chdir(root)
        names = [f"2026-ge-house-{c}.xlsx" for c in EW.PSR.COUNTIES]
        for n in names[:-1]:
            (src / n).write_bytes(n.encode())
        (src / "2026-ge-constitutional-question.xlsx").write_bytes(b"q")
        asked, said = [], {"step": "members-elect: x\n  wrote site/members_elect.json"}
        was = EW.run
        EW.run = lambda args: (asked.append(Path(str(args[0])).name),
                               (0, said["step"] if "members" in str(args[0]) else "wrote x"))[1]
        try:
            assert EW.check("2026", "https://x") == 0 and not asked, "it ran a step on 10 of 11"
            (src / names[-1]).write_bytes(b"z")
            (src / "2026-ge-state-senate-district-1-24.xlsx").write_bytes(b"s")
            part = src / "2026-ge-house-coos (1).xlsx.crdownload"
            part.write_bytes(b"")
            assert not EW.status("2026")[1], "it went on with a download still in progress"
            part.unlink()
            EW.check("2026", "https://x")
            assert asked == ["parse_sos_results.py", "build_members_elect.py"], (
                f"all eleven and a question's file saved, it ran {asked}")
            EW.check("2026", "https://x")
            assert len(asked) == 2, "done, it ran the steps again"
            (src / f"2026-ge-house-{EW.PSR.COUNTIES[0]}_1.xlsx").write_bytes(b"recount")
            said["step"] = "members-elect: none shown -- the day is not the window's"
            assert EW.check("2026", "https://x") == 1 and len(asked) == 4, (
                "a later upload did not run the steps, or a step that showed nobody was done")
            EW.check("2026", "https://x")
            assert len(asked) == 6, "a step that showed nobody was taken for done"
            assert "showed nobody" in (root / "logs" / "election_week.md").read_text(encoding="utf-8")
        finally:
            EW.run = was
    finally:
        os.chdir(here)
        shutil.rmtree(root, ignore_errors=True)
    code = Path(_paths.script("election_week.py")).read_text(encoding="utf-8")
    assert not re.search(r"urlopen|urllib\.request|requests\.|http\.client|socket", code), (
        "election_week.py asks the network")
    logs = set(re.findall(r'^([A-Z_]+) = LOGS / "[^"]+"', code, re.M))
    written = set(re.findall(r"(\w+)\.write_(?:text|bytes)\(", code))
    assert len(logs) >= 6 and written <= logs and "open(" not in code.replace("pdfplumber.open(", ""), (
        f"election_week.py writes something not in logs/: {sorted(written - logs)}")
    return "ok", ("drafts read off say_report, a rival never proposed, the schedule's phrasings "
                  "placed or listed, a statewide count only, check's states, logs/ only")


@check("build", "members-elect: \"Your rep\" tags only a member re-elected to the seat they hold "
                "-- the file's own, the item both renderers mark elown, and find.js's rule that "
                "turns the tag off on every other link in a block",
       needs=("build_members_elect",))
def _elect_own_seat(BME):
    """The owner, 7 November 2026, on the walk of dry run 4: with a town saved
    in the header, find.js's ytMark tags every link to one of its members'
    pages "Your rep" or "Your senator", and a members-elect block is links
    to pages. Derry's Rockingham 13 tagged Charles Foote alone of its eight
    winners, which is right; Antrim's State Senate district 8 tagged Jim
    Creighton "Your rep", a representative of Hillsborough 30 elected to the
    Senate, which is not. Her rule: keep the tag on a member re-elected to
    their own seat; take it off where the person is elected to another
    seat, and off anyone not now holding that seat; the same on the
    Members-Elect tab and the map, which draw the same block.

    On the fixture's election, `own` is on Jodi Nelson (Rockingham 13) and
    Debra Altschiller (Senate 24) alone, each re-elected to the seat they
    hold, and not on a sitting member the person's file takes to be the
    winner of another seat, nor on a former member or anyone new. Both
    renderers mark such a winner's item elown, and only where it is linked
    (tests/components_cases.json, held to one answer by _components_agree).
    And ytMark turns the tag off on every link in a block but an elown
    item's, after the rules that set it."""
    absent = _elect_absent()
    if absent:
        return "skip", "not here: " + ", ".join(absent)
    root = Path(tempfile.mkdtemp(prefix="gr-elect-own-"))
    try:
        site = _elect_fixture(root)
        # A sitting member of another seat, Hillsborough 30, added to this
        # copy of the fixture's roster, whom the person's file says won
        # Rockingham 32: elected to another seat, as Creighton was.
        lp = site / "legislators.json"
        sitting = json.loads(lp.read_text(encoding="utf-8"))
        other = _elect_rep("990017", "Creighton", "James", "Hillsborough", 30)
        lp.write_text(json.dumps(sitting + [other]), encoding="utf-8")
        assert BME.seat_of(other) == "H|Hillsborough|30"
        hand = {"2026-11-03": {"recount_deadline": _ELECT_DEADLINE,
                               "matches": {"H|Rockingham|32": {"Pat Newell": str(other["id"])}}}}
        code, out, doc = _elect_run(root, _ELECT_IN, hand=hand)
        assert code == 0 and doc, f"the step wrote no file on {_ELECT_IN}: {out[-300:]}"
        own = sorted((k, e["n"]) for k, r in doc["races"].items() for e in r["elected"]
                     if "own" in e)
        assert own == [("H|Rockingham|13", "Jodi Nelson"), ("S|24", "Debra Altschiller")], (
            f"'own' is on {own}: it is for a sitting member re-elected to the seat they hold, "
            "and only them")
        moved = [e for e in doc["races"]["H|Rockingham|32"]["elected"] if e["n"] == "Pat Newell"]
        assert moved and moved[0]["k"] == "sitting" and moved[0].get("id") == str(other["id"]) \
            and "own" not in moved[0], (
            f"a sitting member elected to another seat is drawn as {moved}: linked, and not own")
        assert all(e.get("own") is True for r in doc["races"].values() for e in r["elected"]
                   if "own" in e), "'own' is written as something other than true"
    finally:
        shutil.rmtree(root, ignore_errors=True)
    import components as C
    foote = {"n": "Charles Foote", "p": "R", "k": "sitting", "id": "10691",
             "s": "charles-foote-rock-13", "own": True}
    creighton = {"n": "Jim Creighton", "p": "R", "k": "sitting", "id": "9917",
                 "s": "james-creighton-hills-30"}
    html = C.elect_race({"seats": 2, "elected": [foote, creighton]})
    assert re.findall(r'<li class="elown"><span class="mchip p-R" translate="no"><a href="'
                      r'legislator/([a-z0-9-]+)"', html) == ["charles-foote-rock-13"] \
        and html.count("elown") == 1, f"the block marks {html!r}: only Foote's item is elown"
    assert "elown" not in C.elect_race({"seats": 1, "elected": [dict(foote, s="")]}), (
        "an item with no link is marked elown")
    fj = _source("src/pages/find.js")
    mark = re.search(r"function ytMark\(p\)\{(.*?)\n\}", fj, re.S)
    off = '".ellist > li:not(.elown) a::after{content:none !important}"'
    # The Members-Elect tab's lists by name and by county (the owner's walk
    # of 7 November 2026): the same chips, in a party's column or a county's
    # grid, the list .elroll and its items li or div.
    off_roll = '".elroll > :not(.elown) a::after{content:none !important}"'
    assert mark and off in mark.group(1) and off_roll in mark.group(1), (
        "ytMark does not turn the tag off on the members-elect lists' other links")
    # The rules reach every place the winners are drawn: each link sits in an
    # item of a list they key on -- elect_race's own, round each race's chips
    # on the town page's block and the map's panel, and the Officials tab's
    # two views, which have no .elect round them (the review of 7 November
    # 2026; By district went on the walk of 8 November) -- and the item is
    # elown for Foote, re-elected to his own seat, and for nobody else, in
    # every view.
    import officials_tabs as OT
    elect = {"election": "2026-11-03", "takes_office": "2026-12-02", "races": {
        "S|8": {"seats": 1, "not_final": 0, "held": 0, "elected": [creighton]},
        "H|Rockingham|13": {"seats": 2, "not_final": 0, "held": 0, "elected": [foote]}}}
    for where, page, n in (("the Officials tab", OT.members_elect(elect, "2026-11-20"), 4),
                           ("a town page's block", C.elect_block(
                               [["", elect["races"]["S|8"]], ["", elect["races"]["H|Rockingham|13"]]],
                               "2026-11-03", "2026-12-02", "2026-11-20"), 2)):
        marks = _elect_marks(page)
        outside = [s for s, lst, _o in marks if lst is None]
        if len(marks) != n or outside:
            raise AssertionError(f"on {where}, {len(outside)} of {len(marks)} winners' links (of {n} "
                                 f"drawn) are outside a list ytMark's rules reach: {outside}")
        wrong = [(s, lst, o) for s, lst, o in marks if o != (s == foote["s"])]
        if wrong:
            raise AssertionError(f"on {where}, an item is elown where it should not be, or not "
                                 f"where it should: {wrong}")
    body = mark.group(1)
    for rule in (off, off_roll):
        assert body.index(rule) > body.index('tr("yt.your_rep","Your rep")') \
            and body.index(rule) > body.index('tr("yt.your_senator","Your senator")'), (
            "ytMark's rule taking the tag off comes before the rules that set it")
    return "ok", ("own on Nelson and Altschiller alone, not on a sitting member elected to "
                  "another seat; the renderers mark only a linked own winner elown, in a town "
                  "page's block and in each of the Officials tab's two views; ytMark takes the "
                  "tag off every other link in a block or a list")


def _elect_marks(page):
    """Each member's link in `page`, as (slug, the list it is in, whether its
    item is elown): the list the link's nearest ancestor of class ellist or
    elroll, and the item that list's child the link is inside -- the two
    things ytMark's rules key on. The list is None for a link in neither."""
    from html.parser import HTMLParser
    out = []

    class Walk(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stack = []

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            href = str(a.get("href") or "")
            if tag == "a" and href.startswith("legislator/"):
                cls = [set(str(c or "").split()) for _t, c in self.stack]
                at = next((i for i in range(len(cls) - 1, -1, -1) if cls[i] & {"ellist", "elroll"}),
                          None)
                slug = href[len("legislator/"):].removesuffix(".html")
                out.append((slug, None, None) if at is None or at + 1 >= len(cls) else
                           (slug, " ".join(sorted(cls[at] & {"ellist", "elroll"})),
                            "elown" in cls[at + 1]))
            if tag not in ("br", "hr", "img", "input", "link", "meta", "wbr"):
                self.stack.append((tag, a.get("class")))

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break
    Walk().feed(page)
    return out


@check("build", "members-elect: each winner's status -- incumbent, returning, new chamber, new, and "
                "prior service not on record -- is worked out from the record by member id, "
                "never from a name", needs=("build_members_elect",))
def _elect_status(BME):
    """The owner's four words of 12 November 2026 and the fifth for where the
    record cannot say, on rows built here: INCUMBENT serving now in the
    chamber; RETURNING served before and is not serving now (an earlier
    term, or the term now ending left partway through, as a member who
    resigned mid-term and was elected again); NEW CHAMBER most recent service the
    other chamber, sitting or last; NEW nobody; UNSURE a former member with no
    term on file, or a new person whose surname the bills before 1999 print
    for the same chamber and county (the Senate: district). A person is
    found by the row of their id; a row of the same name under another id is
    nobody's, and a sponsor with a member number is already named."""
    bad = []
    rows = {"1": {"chamber": "H"}, "2": {"chamber": "S"},
            "3": {"chamber": "H", "served": {"terms": ["2019-2020", "2023-2024"]}},
            "4": {"chamber": "H", "served": {"terms": ["2025-2026"]}},
            "5": {"chamber": "H", "served": {"terms": []}},
            "6": {"chamber": "S", "served": {"terms": ["2013-2014"]}},
            "7": {"chamber": "H", "served": {"terms": ["2023-2024"]}, "name": "Burt, Ann"},
            "8": {"chamber": "S", "name": "Burt, Ann"}}
    H, S = "H|Coos|1", "S|8"
    want = [  # (the entry, its race, the row's id, the status)
        ({"k": "sitting", "id": "1"}, H, "incumbent"),
        ({"k": "sitting", "id": "1"}, S, "chamber"),
        ({"k": "sitting", "id": "2"}, H, "chamber"),
        ({"k": "sitting", "id": "2"}, S, "incumbent"),
        ({"k": "former", "id": "3"}, H, "returning"),
        ({"k": "former", "id": "3"}, S, "chamber"),
        ({"k": "former", "id": "4"}, H, "returning"),  # left the term now ending partway
        ({"k": "former", "id": "5"}, H, "unsure"),
        ({"k": "former", "id": "6"}, H, "chamber"),
        ({"k": "former", "id": "6"}, S, "returning"),
        ({"k": "new"}, H, "new"),
        ({"k": "new", "u": True}, H, "unsure"),
        ({"k": "sitting", "id": "99"}, H, ""),     # no row: no word, no guess
        ({"k": "former", "id": "99"}, H, ""),
        ({"k": "sitting"}, H, ""),
        ({"k": "returning", "id": "1"}, H, ""),    # a kind the file does not use
    ]
    for e, key, st in want:
        got = BME.elect_status(e, key, rows.get(str(e.get("id"))) if e.get("id") else None)
        if got != st:
            bad.append(f"{e} in {key}: {got!r}, not {st!r}")
    # By id and never by name: two rows of one name, and the entry's id picks the row.
    a = BME.elect_status({"k": "former", "id": "7"}, H, rows["7"])
    b = BME.elect_status({"k": "sitting", "id": "8"}, H, rows["8"])
    if (a, b) != ("returning", "chamber"):
        bad.append(f"two Ann Burts by their ids are {(a, b)}")
    if set(BME.STATUSES) != {"returning", "incumbent", "chamber", "new", "unsure"}:
        bad.append(f"the statuses are {BME.STATUSES}")
    # The doubt: a surname, a chamber and a county (a Senate district), on a bill before 1999
    # that names no member.
    sp = {"1993-1994": {"HB1": [{"name": "Smith", "chamber": "H", "county": "Coos", "district": "2"},
                                {"name": "Jones", "chamber": "S", "county": "", "district": "5"},
                                {"name": "Brown", "chamber": "H", "county": "Coos", "member_id": "77"}]},
          "2001-2002": {"HB2": [{"name": "Green", "chamber": "H", "county": "Coos"}]}}
    got = BME.earlier_names(sp)
    if set(got) != {("smith", "H", "coos"), ("jones", "S", "5")}:
        bad.append(f"the earlier surnames are {sorted(got)}: not Smith of Coos and Jones of Senate "
                   "5 only (Brown names a member, Green is of 2001)")
    races = {"H|Coos|2": {"elected": [{"n": "Pat Smith", "k": "new"}, {"n": "Cy Green", "k": "new"},
                                      {"n": "Bo Brown", "k": "new"},
                                      {"n": "Dee Smith", "k": "former", "id": "3"}]},
             "H|Grafton|3": {"elected": [{"n": "Al Smith", "k": "new"}]},
             "S|5": {"elected": [{"n": "Ann Jones", "k": "new"}]},
             "S|6": {"elected": [{"n": "Jo Jones", "k": "new"}]}}
    n = BME.earlier_service(races, got)
    flagged = sorted(e["n"] for r in races.values() for e in r["elected"] if e.get("u"))
    if n != 2 or flagged != ["Ann Jones", "Pat Smith"]:
        bad.append(f"{n} flagged, {flagged}: only Pat Smith (Coos) and Ann Jones (Senate 5), "
                   "and no member the record names")
    # THE FIRST NAMES (13 November 2026). A sponsor the General Court's record placed on a
    # person is "Frank Allen"; one printed with an initial is "F. Riley"; one with a surname
    # alone says nothing. A winner whose first name plainly differs from every one printed or
    # placed at that surname and county has no doubt; the same first name, a short form, an
    # initial that begins it, or no first name on the old row is still the doubt.
    sp2 = {"1993-1994": {"HB1": [{"name": "Frank Allen", "chamber": "H", "county": "Coos"},
                                 {"name": "Mary Allen", "chamber": "H", "county": "Coos"},
                                 {"name": "F. Riley", "chamber": "H", "county": "Coos"},
                                 {"name": "Robert Hale", "chamber": "H", "county": "Coos"},
                                 {"name": "Pierce", "chamber": "H", "county": "Coos"}]}}
    got2 = BME.earlier_names(sp2)
    if got2.get(("allen", "H", "coos")) != {"Frank", "Mary"} or got2.get(("pierce", "H", "coos")) != {""}:
        bad.append(f"the first names kept are {got2}")
    races2 = {"H|Coos|3": {"elected": [
        {"n": "Denise Allen", "k": "new"},        # not Frank, not Mary: cleared
        {"n": "Frank Allen", "k": "new"},         # the same first name: the doubt stays
        {"n": "Fran Allen", "k": "new"},          # a prefix of Frank: stays
        {"n": "Dee Riley", "k": "new"},           # D against the initial F.: cleared
        {"n": "Fred Riley", "k": "new"},          # F.: stays
        {"n": "Bob Hale", "k": "new"},            # a short form of Robert: stays
        {"n": "Ann Pierce", "k": "new"},          # the old row has no first name: stays
        {"n": "Sam Lowe", "k": "new"}]}}          # a surname nobody printed: no doubt
    n2 = BME.earlier_service(races2, got2)
    flagged2 = sorted(e["n"] for e in races2["H|Coos|3"]["elected"] if e.get("u"))
    if flagged2 != ["Ann Pierce", "Bob Hale", "Fran Allen", "Frank Allen", "Fred Riley"] or n2 != 5:
        bad.append(f"{n2} flagged by first names, {flagged2}")
    assert not bad, "\n  ".join(bad)
    return "ok", ("five statuses by the row of the id, the doubt by surname, chamber and county, "
                  "cleared only by a first name that plainly differs")


@check("build", "members-elect: what the rule cannot be certain of goes to the person, never "
                "to a page", needs=("build_members_elect",))
def _elect_rule(BME):
    """The failure cases of the matching rule (private/MEMBERS_ELECT_PLAN.md),
    each sent to the report and never linked: a sitting member of that name in
    another seat where the ballot was not read; a Jr. and a Sr. on the two
    sides; a former member with no county, or of another county; two of a
    surname in one seat, where the first names must be equal and a short
    form does not do; a surname of two words read as one ("St. Clair" is not
    "Clair"); a first name that fits only as the start of the other's by
    three letters or by one letter more (Joelle for Joe, Pat for Patricia,
    Louis for Louise), in the seat or out of it; a former member who fits
    only by a short form (Bob for Robert: the person's rule says the same
    name, 16 October 2026); two former records that answer to one name; and
    two winners taken to one member. And what is certain links: the seat's
    member under a short form member_links.SHORT lists, the name either way
    round, a suffix on both sides or -- since the person's widening of 17
    October 2026 -- on one side only, a former representative elected to a
    Senate district in the county he sat for. _elect_widened holds the
    widenings on the 2024 names."""
    sitting = [
        {"id": "s1", "name": "Nelson, Jodi", "chamber": "H", "county": "Rockingham",
         "district": "13", "slug": "jodi-nelson-rock-13"},
        {"id": "s2", "name": "Mannion, William", "chamber": "H", "county": "Hillsborough",
         "district": "1", "slug": "william-mannion-hills-1"},
        {"id": "s3", "name": "Mannion, Dennis", "chamber": "H", "county": "Hillsborough",
         "district": "1", "slug": "dennis-mannion-hills-1"},
        {"id": "s4", "name": "Perkins Kwoka, Rebecca", "chamber": "S", "county": "Rockingham",
         "district": "24", "slug": "rebecca-perkins-kwoka-sd-24"},
        {"id": "s5", "name": "Sabourin dit Choinière, Matt", "chamber": "H",
         "county": "Hillsborough", "district": "1", "slug": "matt-sabourin-hills-1"},
        # Two the review of 16 October 2026 found taking a stranger's first
        # name by its first letters: Rep. Joe Alexander, Rep. Louise Andrus.
        {"id": "s6", "name": "Alexander, Joe", "chamber": "H", "county": "Coos",
         "district": "1", "slug": "joe-alexander-coos-1"},
        {"id": "s7", "name": "Andrus, Louise", "chamber": "H", "county": "Belknap",
         "district": "5", "slug": "louise-andrus-belk-5"}]
    former = [
        # As former.json writes 953 of its counties: the abbreviation.
        {"id": "f6", "name": "Kittredge, Mac", "chamber": "H", "county": "Belk",
         "district": "2", "slug": "mac-kittredge-belk-2"},
        {"id": "f1", "name": "Clegg, Robert", "chamber": "H", "county": "Rockingham",
         "district": "3", "slug": "robert-clegg-rock-3"},
        {"id": "f2", "name": "Roberge, Sheila", "chamber": "S", "county": "", "district": "9",
         "slug": "sheila-roberge-sd-9"},
        {"id": "f3", "name": "Barnes, Jr., John", "chamber": "H", "county": "Rockingham",
         "district": "8", "slug": "john-barnes-rock-8"},
        {"id": "f4", "name": "Clair, Charlie", "chamber": "H", "county": "Rockingham",
         "district": "9", "slug": "charlie-clair-rock-9"},
        {"id": "f5", "name": "St. Clair, Charlie", "chamber": "H", "county": "Belknap",
         "district": "5", "slug": "charlie-st-clair-belk-5"},
        # Patricia Cote and Donna Sytek, whose pages "Pat Cote" and "Don
        # Sytek" reached by the first three letters (the review of 16
        # October 2026); and one person's two records under two spellings,
        # as member_links.py tells of the Longs, which no rule may choose
        # between.
        {"id": "f7", "name": "Cote, Patricia", "chamber": "H", "county": "Rock",
         "district": "9", "slug": "patricia-cote-rock-9"},
        {"id": "f8", "name": "Sytek, Donna", "chamber": "H", "county": "Rockingham",
         "district": "4", "slug": "donna-sytek-rock-4"},
        {"id": "f9", "name": "Long, Pat", "chamber": "S", "county": "Hillsborough",
         "district": "20", "slug": "pat-long-sd-20"},
        {"id": "f10", "name": "Long, Patrick", "chamber": "H", "county": "Hills",
         "district": "23", "slug": "patrick-long-hills-23"}]

    def town(county, n, senate):
        return {"0": {"senate": senate, "house": [
            {"county": county, "district": n, "floterial": False, "seats": 2}]}}
    districts = {"Raymond": town("Rockingham", 13, 24), "Bedford": town("Hillsborough", 1, 9),
                 "Berlin": town("Coos", 1, 1), "Laconia": town("Belknap", 5, 7)}
    races, clash = BME.races_on_file(districts)
    assert not clash and sorted(races) == sorted(
        ["H|Rockingham|13", "H|Hillsborough|1", "H|Coos|1", "H|Belknap|5", "S|24", "S|9",
         "S|1", "S|7"]), f"the races on file read as {sorted(races)} {clash}"
    people = BME.People(sitting, former)
    cases = [
        ("H|Rockingham|13", "Jodi Nelson", "s1", ""),
        ("H|Rockingham|13", "Nelson, Jodi", "s1", ""),
        # A suffix on one side only is passed over (17 October 2026), and a
        # move to another seat links only where the ballot was read.
        ("H|Rockingham|13", "Jodi Nelson Jr.", "s1", ""),
        ("S|24", "Jodi Nelson", None, "the ballot was not read"),
        ("H|Hillsborough|1", "William Mannion", "s2", ""),
        ("H|Hillsborough|1", "Dennis Mannion", "s3", ""),
        ("H|Hillsborough|1", "Bill Mannion", None, "only by a short form"),
        ("H|Coos|1", "Joe Alexander", "s6", ""),
        ("H|Coos|1", "Joseph Alexander", "s6", ""),
        ("H|Coos|1", "Joelle Alexander", None, "only as the start"),
        ("H|Belknap|5", "Louise Andrus", "s7", ""),
        ("H|Belknap|5", "Louis Andrus", None, "only as the start"),
        ("H|Rockingham|13", "Bob Clegg", None, "only by a short form"),
        ("H|Rockingham|13", "Pat Cote", None, "only by a short form"),
        ("H|Rockingham|13", "Patricia Cote", "f7", ""),
        ("H|Rockingham|13", "Don Sytek", None, "only by a short form"),
        ("H|Rockingham|13", "Donna Sytek", "f8", ""),
        ("H|Hillsborough|1", "Patrick Long", None, "2 former members of that name, 1 of them"),
        ("S|24", "Robert Clegg", "f1", ""),
        ("H|Coos|1", "Robert Clegg", None, "sat in Rockingham"),
        ("S|9", "Sheila Roberge", None, "no county on record"),
        ("H|Rockingham|13", "John Barnes", "f3", ""),
        ("H|Rockingham|13", "John Barnes Jr.", "f3", ""),
        ("H|Rockingham|13", "John Barnes Sr.", None, "Jr. or Sr. on each side"),
        ("H|Rockingham|13", "Charlie St. Clair", None, "sat in Belknap"),
        ("H|Belknap|5", "Charlie St. Clair", "f5", ""),
        ("S|24", "Rebecca Perkins Kwoka", "s4", ""),
        ("H|Hillsborough|1", "Matt Sabourin dit Choiniere", "s5", ""),
        ("H|Belknap|5", "Mac Kittredge", "f6", ""),
        ("H|Rockingham|13", "Pat Newell", None, BME.NEW),
    ]
    bad = []
    for key, name, mid, why in cases:
        p, said = BME.auto_link(key, name, people, races)
        if (p or {}).get("id") != mid or (why and why not in said):
            bad.append(f"{name} in {key}: {(p or {}).get('id')} ({said!r}), not {mid} ({why!r})")
    # Two winners taken to one member: neither is linked, and both are named.
    results = {"races": {"H|Rockingham|13": {"seats": 2, "candidates": [
        {"name": "Jodi Nelson", "party": "r", "votes": 9, "elected": True},
        {"name": "J. Nelson", "party": "r", "votes": 8, "elected": True}]}}}
    hand = {"matches": {"H|Rockingham|13": {"J. Nelson": "s1"}}, "not_final": {}, "held": {},
            "recount_deadline": _ELECT_DEADLINE}
    got, report = BME.members_elect(results, sitting, former, districts, hand, _ELECT_IN)
    drawn = got["H|Rockingham|13"]["elected"]
    if any("id" in e or e["k"] != "new" for e in drawn) or \
            sorted(n for _k, n, _w in report["unlinked"]) != ["J. Nelson", "Jodi Nelson"]:
        bad.append(f"two winners taken to one member: drawn {drawn}, named {report['unlinked']}")
    assert not bad, f"{len(bad)} of the rule's cases: " + "; ".join(bad)
    return "ok", (f"{len(cases)} names, each linked only where certain and otherwise put to the "
                  "person with why; two winners taken to one member, neither linked")


def _elect_rep(mid, sur, first, county, n, chamber="H"):
    """A sitting member's roster row, as much of it as the rule reads."""
    return {"id": mid, "name": f"{sur}, {first}", "chamber": chamber, "county": county,
            "district": str(n), "slug": f"{first}-{sur}-{n}".lower()}


@check("build", "members-elect: the person's three widenings of 17 October 2026 link the 2024 "
                "winners they were made for, and still not Joelle for Joe, Louis for Louise, Pat "
                "Long, Patrick N. Long or a move the ballot does not settle",
       needs=("build_members_elect",))
def _elect_widened(BME):
    """The 2024 test (score_members_elect) left 24 winners the record knew
    for the person, and on 17 October 2026 the person widened the rule for
    three kinds of them. Each case here is a real 2024 winner with the
    sitting member's real id and seat as of that Election Day, so undoing a
    widening fails on the names it was made for:

      1. a Jr., Sr. or numeral on one side only is passed over: Thackston
         III, Tierney Jr., Melvin Sr., Kaczynski Jr., each re-elected to
         their own seat;
      2. for the seat's own sitting member, a first name of four letters or
         more that the other runs on from by two or more: Chris Herbert,
         Greg Hill, Doug Thomas -- and never three letters (Joelle Alexander
         is not Rep. Joe Alexander) or one letter more (Louis Andrus is not
         Rep. Louise Andrus), and never for a member of another seat;
      3. a sitting member who ran for another seat, on the exact name, the
         one sitting member of it, from the House to another district of
         their own county or to the Senate, with no other candidate on the
         ballot answering to them: three senators-elect and seven
         representatives-elect. Not Pat Long, elected senator, whose record
         says Patrick; not the first-term Patrick N. Long, because "Pat Long"
         was on the same ballot; not a move to another county, a senator's
         move, or a name a former member answers to as well.

    Joelle Alexander, Louis Andrus, the senator (a stand-in id), the former
    namesake and the moves to another county or seat are made up; the rest
    are the 2024 ballot's. Two different suffixes, one on each side, are
    _elect_rule's John Barnes Sr."""
    sitting = [
        _elect_rep("6938", "Thackston", "Dick", "Cheshire", 12),
        _elect_rep("8023", "Tierney", "James", "Coos", 1),
        _elect_rep("8419", "Melvin", "Charles", "Rockingham", 20),
        _elect_rep("915", "Kaczynski", "Thomas", "Strafford", 5),
        _elect_rep("856", "Herbert", "Christopher", "Hillsborough", 24),
        _elect_rep("943", "Hill", "Gregory", "Merrimack", 2),
        _elect_rep("907", "Thomas", "Douglas", "Rockingham", 16),
        _elect_rep("9165", "Alexander", "Joe", "Hillsborough", 29),
        _elect_rep("9920", "Andrus", "Louise", "Merrimack", 5),
        _elect_rep("10614", "Rochefort", "David", "Grafton", 1),
        _elect_rep("488", "McConkey", "Mark", "Carroll", 8),
        _elect_rep("5686", "McGough", "Tim", "Hillsborough", 12),
        _elect_rep("10577", "Brown", "Richard", "Carroll", 3),
        _elect_rep("10748", "Germana", "Nicholas", "Cheshire", 1),
        _elect_rep("10620", "Sellers", "John", "Grafton", 18),
        _elect_rep("9134", "Wilhelm", "Matthew", "Hillsborough", 40),
        _elect_rep("10666", "Corcoran", "Travis", "Hillsborough", 44),
        _elect_rep("502", "Boehm", "Ralph", "Hillsborough", 14),
        _elect_rep("9919", "Berry", "Ross", "Hillsborough", 39),
        _elect_rep("540", "Long", "Patrick", "Hillsborough", 23),
        _elect_rep("s24", "Altschiller", "Debra", "Rockingham", 24, chamber="S")]
    linked = [
        # 1. A suffix on one side only.
        ("H|Cheshire|12", "Dick H. Thackston III", "6938"),
        ("H|Coos|1", "James W. Tierney Jr.", "8023"),
        ("H|Rockingham|20", "Charles R. Melvin Sr.", "8419"),
        ("H|Strafford|5", "Thomas L. Kaczynski Jr.", "915"),
        # 2. The start of the first name, four letters or more, own seat.
        ("H|Hillsborough|24", "Chris Herbert", "856"),
        ("H|Merrimack|2", "Greg Hill", "943"),
        ("H|Rockingham|16", "Doug Thomas", "907"),
        ("H|Hillsborough|29", "Joe Alexander", "9165"),
        ("H|Merrimack|5", "Louise Andrus", "9920"),
        # 3. A move from the House, on the exact name.
        ("S|1", "David Rochefort", "10614"),
        ("S|3", "Mark McConkey", "488"),
        ("S|11", "Tim McGough", "5686"),
        ("H|Carroll|8", "Richard R. Brown", "10577"),
        ("H|Cheshire|15", "Nicholas Germana", "10748"),
        ("H|Grafton|10", "John Sellers", "10620"),
        ("H|Hillsborough|21", "Matthew B. Wilhelm", "9134"),
        ("H|Hillsborough|28", "Travis Corcoran", "10666"),
        ("H|Hillsborough|38", "Ralph G. Boehm", "502"),
        ("H|Hillsborough|44", "Ross Berry", "9919")]
    # The ballot: those winners, the two Longs, and Dylan Germana, elected in
    # Cheshire 1 the day Rep. Nicholas Germana moved out of it -- a surname
    # on the ballot twice, which is not a rival where the first names part.
    ballot = [(k, n) for k, n, _m in linked] + [
        ("S|20", "Pat Long"), ("H|Hillsborough|26", "Patrick N. Long"),
        ("H|Cheshire|1", "Dylan Germana")]
    refused = [
        ("H|Hillsborough|29", "Joelle Alexander", "only as the start"),
        ("H|Merrimack|5", "Louis Andrus", "only as the start"),
        ("H|Hillsborough|5", "Chris Herbert", "by a short form or its start"),
        ("S|20", "Pat Long", "by a short form or its start"),
        ("H|Hillsborough|26", "Patrick N. Long", "another candidate on the ballot answers"),
        ("H|Rockingham|5", "Ross Berry", "in another county"),
        ("H|Rockingham|20", "Debra Altschiller", "a sitting senator")]
    keys = {k for k, *_x in linked + refused}
    races = {k: {"counties": {k.split("|")[1]} if k.startswith("H|") else set()} for k in keys}
    people = BME.People(sitting, [], ballot)
    bad = []
    for key, name, mid in linked:
        p, why = BME.auto_link(key, name, people, races)
        if (p or {}).get("id") != mid:
            bad.append(f"{name} in {key} is not linked to {mid}: {why}")
    for key, name, said in refused:
        p, why = BME.auto_link(key, name, people, races)
        if p or said not in why:
            bad.append(f"{name} in {key}: {(p or {}).get('id')} ({why!r}), not refused for "
                       f"{said!r}")
    # A former member who answers to the name as well: the move is then the
    # person's to settle, as a returning namesake might be the winner.
    namesake = [{"id": "f1", "name": "Sellers, John", "chamber": "H", "county": "Grafton",
                 "district": "9", "slug": "john-sellers-graf-9"}]
    p, why = BME.auto_link("H|Grafton|10", "John Sellers",
                           BME.People(sitting, namesake, ballot), races)
    if p or "a former member answers to it too" not in why:
        bad.append(f"John Sellers with a former namesake: {(p or {}).get('id')} ({why!r})")
    assert not bad, f"{len(bad)} of the widened rule's cases: " + "; ".join(bad)
    return "ok", (f"{len(linked)} real 2024 winners linked by the widened rule; {len(refused) + 1} "
                  "kept for the person, Joelle Alexander, Louis Andrus and both Longs among them")


# THE 2024 ELECTION, READ AND SCORED (17 October 2026). The plan said to
# measure the matching rule on 2024 first, against something this project
# did not make, and the person saved the Secretary of State's 2024 results in
# records/sources/ to make that possible. Two checks, each run only where
# what it reads is on disk: the files read again must be the committed
# collected/election_2024.json, and the rule, run as of that Election Day,
# must link no winner to anyone but the person who took the seat. On 17
# October 2026: 424 winners, 293 linked and every one right, none wrong, 131
# left for the person -- 106 new, 24 the record knew, 1 who never sat. The
# same day the person widened the rule for three kinds of the 24
# (_elect_widened), and it links 310, still none wrong: 114 left, 7 of them
# the record knew.

@check("build", "the ballot questions: every card's rule is its kind's, the county files sum to the "
                "totals shown, 2022's Question No. 2 and 2026's are the Secretary of State's counts, "
                "no card says a school district adopted or failed anything, and the flip numbers are "
                "the least number of voters",
       needs=("build_elections", "parse_sos_questions"))
def _ballot_questions(BE, PSQ):
    """The ballot-question cards (stage 0 of the elections work, 11 November
    2026). Held to collected/ballot_questions.json and
    corrections/ballot_results.json, both tracked; where the spreadsheets are
    on disk, the file is read again from them."""
    qp, bp = Path("collected/ballot_questions.json"), Path("corrections/ballot_results.json")
    if not qp.exists() or not bp.exists():
        return "skip", "not here: collected/ballot_questions.json or corrections/ballot_results.json"
    doc = json.loads(qp.read_text(encoding="utf-8"))
    els = doc["elections"]
    # the committed file is what the saved spreadsheets say, where they are here
    if all((Path("records/sources") / s["file"]).exists() for s in doc["_source"]):
        r = _run([sys.executable, _paths.script("parse_sos_questions.py"), "--check"],
                 capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, f"parse_sos_questions --check: {(r.stdout or '') + (r.stderr or '')}"
    # every county adds up to the statewide figure, except the one the page says disagrees
    for day, qs in els.items():
        for q in qs:
            yes = sum(v[0] for v in q["counties"].values())
            no = sum(v[1] for v in q["counties"].values())
            assert len(q["counties"]) == 10, f"{day} {q['label']}: {len(q['counties'])} counties"
            if q.get("county_sum"):
                assert q["county_sum"] == [yes, no], f"{day} {q['label']}: county_sum is not the counties'"
                assert [yes, no] != [q["yes"], q["no"]]
            else:
                assert (yes, no) == (q["yes"], q["no"]), (
                    f"{day} {q['label']}: the counties add up to {yes}, {no}, the total says "
                    f"{q['yes']}, {q['no']}")
    q22 = {q["number"]: q for q in els["2022-11-08"]}
    assert (q22[2]["yes"], q22[2]["no"], q22[2]["kind"]) == (178339, 347838, "convention"), q22[2]
    q26 = {q["number"]: q for q in els["2026-11-03"]}
    assert (q26[2]["yes"], q26[2]["no"], q26[2]["kind"], q26[2].get("measure")) == (
        356374, 249144, "local_cap", "HB 1300"), q26[2]
    assert q26[2]["counties"]["Belknap"] == [18946, 10690] and q26[2]["counties"]["Sullivan"] == [10575, 7912]
    # the CACR rows the corrections file holds agree with the spreadsheets, but for the one
    # place the Secretary of State's own files disagree (2026, read from its summary)
    rows = json.loads(bp.read_text(encoding="utf-8"))["rows"]
    for day, qs in els.items():
        for q in qs:
            if q["kind"] != "cacr":
                continue
            mine = [r for r in rows if r["election"] == day and r["label"] == q["label"]]
            assert len(mine) == 1 and (mine[0]["yes"], mine[0]["no"]) == (q["yes"], q["no"]), (
                f"{day} {q['label']}: corrections/ballot_results.json and the spreadsheet differ")
    # the rule on each card comes from its kind
    banned = re.compile(r"\b(adopted|failed|passed|ratified|rejected|approved)\b", re.I)
    for day in els:
        cards = BE.question_cards(day, bp, qp)
        assert len(cards) == len(els[day]), f"{day}: {len(cards)} cards for {len(els[day])} questions"
        for c in cards:
            html_ = BE.ballot_block([c], Path("nowhere"), {})
            text = re.sub(r"<[^>]+>", " ", html_)
            rule = BE.question_rule(c)
            if c["kind"] == "cacr":
                assert "two thirds" in rule and "Article 100)" in rule, rule
                assert "3/5" not in text and "majority" not in re.sub(r"\s+", " ", rule)
                assert "Ratified" in text or "Not ratified" in text
            elif c["kind"] == "convention":
                assert "majority of the qualified voters" in rule and "Article 100(b)" in rule, rule
                assert "two thirds" not in text and "3/5" not in text, text
                assert "Approved" in text or "Not approved" in text
            else:
                assert "3/5 majority of the voters voting in the municipalities and wards" in rule, rule
                assert "RSA 32:5-i" in rule and "two thirds" not in text, text
                assert not banned.search(text.replace("approve the question", "")), (
                    f"a local tax cap card names an outcome: {banned.search(text).group(0)}")
                assert "decides nothing" in text and "voter would have" not in text \
                    and "voters would have" not in text, text
            if c["kind"] != "local_cap":
                assert "would have had to vote the other way" in text, text
    # the least number of voters that changes the result, by counting
    two = BE.two_thirds
    maj = lambda y, n: y > n
    for y, n in [(0, 5), (5, 0), (7, 3), (2, 1), (3, 3), (4, 2), (9, 4), (13, 7), (30, 61), (66, 33), (67, 33), (10, 11)]:
        want = 0
        while two(y, n) == two(*((y - want, n + want) if two(y, n) else (y + want, n - want))):
            want += 1
            if want > y + n:
                break
        assert BE.flip_two_thirds(y, n) == want, (y, n, BE.flip_two_thirds(y, n), want)
        want = 0
        while maj(y, n) == maj(*((y - want, n + want) if maj(y, n) else (y + want, n - want))):
            want += 1
            if want > y + n:
                break
        assert BE.flip_majority(y, n) == want, (y, n, BE.flip_majority(y, n), want)
    assert (BE.flip_two_thirds(329157, 194291), BE.flip_two_thirds(365359, 198791),
            BE.flip_two_thirds(452307, 237221), BE.flip_majority(178339, 347838)) == (
        19809, 10741, 7379, 84750)
    return "ok", ("ballot questions: " + ", ".join(f"{d}: {len(q)}" for d, q in els.items()))


@check("build", "members-elect: the results reader refuses a write-in winner the file does not "
                "name, and reads a county's later upload in place of the earlier",
       needs=("parse_sos_results",))
def _elect_reader_decisions(PSR):
    """The person's decisions of 17 October 2026 about parse_sos_results,
    held without the saved files. A write-in winner the file does not name
    is refused, not guessed: the scattered write-ins reaching the last
    seat's votes is refused, one short of it is read, and a race whose file
    counts none is read (and flagged by read_all, which _elect_2024_read_again
    holds on Hillsborough 12). A recount's re-download replaces the county's
    file: of a county's two uploads the later by the Secretary of State's
    number is read and the earlier named, the unnumbered first of all; two
    under one number are refused. (The third decision, that a printed
    floterial mark the towns contradict is flagged and decides nothing, is
    held on the four 2024 files that print one wrong, by
    _elect_2024_read_again's comparison of _notes.)"""
    cands = [{"name": "Ann Ames", "party": "r", "votes": 100, "write_in": False},
             {"name": "Bo Bell", "party": "d", "votes": 90, "write_in": False}]
    try:
        PSR.elect(cands, 1, "a race", scatter=100)
        raise AssertionError("scattered write-ins as many as the winner's 100 votes were read, "
                             "where an unnamed write-in may have won")
    except PSR.Refused as e:
        assert "may have won" in str(e), f"refused, but not for the write-ins: {e}"
    for scatter in (99, None):
        got = PSR.elect(cands, 1, "a race", scatter=scatter)
        assert [c["elected"] for c in got] == [True, False], (
            f"with scatter {scatter} the count does not elect Ann Ames: {got}")
    root = Path(tempfile.mkdtemp(prefix="gr-sos-files-"))
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        names = [f"2024-ge-house-{c}_0.xls" for c in PSR.COUNTIES if c not in ("belknap",
                                                                                   "hillsborough")]
        names += ["2024-ge-house-belknap.xls", "2024-ge-house-belknap_0.xlsx",
                  "2024-ge-house-hillsborough_7.xls", "2024-ge-house-hillsborough_8.xls",
                  "2024-ge-state-senate-district-1-24_4.xls"]
        for n in names:
            (d / n).write_bytes(b"")
        got = PSR.source_files(root, 2024)
        assert got["house"]["hillsborough"].name == "2024-ge-house-hillsborough_8.xls" and \
            got["house"]["belknap"].name == "2024-ge-house-belknap_0.xlsx", (
            f"the later uploads are not the ones read: {got['house']}")
        pairs = sorted((a.name, b.name) for a, b in got["replaced"])
        assert pairs == [("2024-ge-house-belknap.xls", "2024-ge-house-belknap_0.xlsx"),
                         ("2024-ge-house-hillsborough_7.xls", "2024-ge-house-hillsborough_8.xls")], (
            f"the files replaced are said as {pairs}")
        (d / "2024-ge-house-hillsborough_8.xlsx").write_bytes(b"")
        try:
            PSR.source_files(root, 2024)
            raise AssertionError("two Hillsborough files under one number, _8, were read")
        except PSR.Refused as e:
            assert "under one number" in str(e), f"refused, but not for the number: {e}"
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("write-ins the file does not name, as many as the last seat's votes, refused; "
                  "a county's later upload read in place of its earlier, two under one number "
                  "refused")


@check("build", "members-elect: the results reader reads the recount printed as the district again, each "
                "candidate headed RECOUNT (2026 Belknap 6, Cheshire 18, Grafton 1), as the district's recount, "
                "and refuses one whose names or parties are not the first count's",
       needs=("parse_sos_results",))
def _elect_reader_recount_as_the_district_again(PSR):
    """The fourth recount layout (24 November 2026), held on a fixture of the
    Secretary of State's updated Belknap file: the district's header and counts,
    then "District No. 6 (2)" again with every candidate's header "RECOUNT
    <name>, <party>" and "RECOUNT Write-Ins", the recount's town rows and
    Totals. The recount's figures decide the seats, the word never becomes part
    of a name, and a recount whose names or parties are not the first count's,
    or a second plain header, is refused as before."""
    import datetime as dt
    head = [["State of New Hampshire - 2026 STATE GENERAL ELECTION"],
            ["State Representatives - BELKNAP COUNTY"], ["November 03, 2026"]]
    N = None
    first = [["District No. 6 (2)", "Ann Ames, d", "Bo Bell, d", "Cy Cole, r", N, "Write-Ins"],
             ["Gilford", 100, 90, 95, N, 1], ["Gilmanton", 50, 61, 52, N, 0],
             ["Totals", 150, 151, 147, N, 1]]

    def again(names=("Ann Ames, d", "Bo Bell, d", "Cy Cole, r"), word="RECOUNT    "):
        return [["District No. 6 (2)"] + [f"{word}{n}" for n in names] + [N, f"{word}Write-Ins"],
                ["Gilford", 100, 90, 98, N, 1], ["Gilmanton", 50, 59, 55, N, 2],
                ["Totals", 150, 149, 153, N, 3]]

    def read(rows):
        was = PSR.sheets
        PSR.sheets = lambda p: [("s", rows)]
        try:
            return PSR.read_house(Path("2026-ge-house-belknap_2.xlsx"), "belknap", dt.date(2026, 11, 3))
        finally:
            PSR.sheets = was

    seats, flo, d = read(head + first + again())[6]
    got = {c["name"]: (c["votes"], c["elected"]) for c in d["candidates"]}
    # The first count elects Bo Bell (151) and Ann Ames (150); the recount, Cy Cole (153) and Ann.
    assert got == {"Ann Ames": (150, True), "Bo Bell": (149, False), "Cy Cole": (153, True)}, (
        f"the recount's figures decide the seats: {got}")
    assert d["recounted"] is True, d
    assert not any("RECOUNT" in c["name"].upper() for c in d["candidates"]), d["candidates"]

    def refused(why, rows, *words):
        try:
            read(rows)
        except PSR.Refused as e:
            assert all(w in str(e) for w in words), f"{why}: refused, but not for it: {e}"
            return
        raise AssertionError(f"{why}: read, where it must be refused")
    refused("the district's plain header twice", head + first + again(word=""), "twice")
    refused("a recount naming another candidate",
            head + first + again(names=("Ann Ames, d", "Bo Bell, d", "Di Dunn, r")))
    refused("a recount giving a candidate another party",
            head + first + again(names=("Ann Ames, d", "Bo Bell, r", "Cy Cole, r")))
    assert PSR.recount_headed(["District No. 6 (4)", "RECOUNT    Allan Frank, d", "RECOUNT Write-Ins"])
    assert not PSR.recount_headed(["District No. 36 (2)", "Michael Pellerito, d", "RECOUNT", "Write-Ins"]), (
        "a RECOUNT column beside each count is the other layout")
    assert not PSR.recount_headed(["District No. 6 (4)", "RECOUNT", "RECOUNT"]), "a bare RECOUNT names nobody"
    assert PSR.unrecount("RECOUNT      Bob McLean, d") == "Bob McLean, d"
    return "ok", ("the district printed again with each candidate headed RECOUNT is its recount: the "
                  "recount's figures decide, no name carries the word, and another name or party is refused")


@check("build", "members-elect: the results reader reads the recount laid out as a row of "
                "RECOUNT <name> cells and a row of figures (2026 Rockingham 25), never as "
                "candidates, and refuses what it cannot tie to the candidate above",
       needs=("parse_sos_results",))
def _elect_reader_recount_under_town(PSR):
    """The third recount layout, held on a fixture of the file's shape
    (13 November 2026): a first header of four candidates and Write-Ins, the
    town's counts, a row of "RECOUNT <name, party>" with the spacing the file
    has, the recount's figures; then a continuation header with no Write-Ins
    label, the town's counts with the write-ins, a row of RECOUNT names with a
    bare RECOUNT over the write-ins, and the figures. The recounts are read, a
    candidate is never named RECOUNT, the first count stays beside them, and
    each way the layout can fail to tie is refused with its row."""
    import datetime as dt
    head = [["State of New Hampshire - 2026 STATE GENERAL ELECTION"],
            ["State Representatives - ROCKINGHAM County"], ["November 03, 2026"]]
    N = None

    def sheet(**over):
        rows = {
            "h1": ["District No. 25 (3)", "Ann Ames, d", "Bo Bell, d", "Cy Cole, r", "Di Dunn, r",
                   N, "Write-Ins"],
            "t1": ["Salem", 10, 20, 30, 40, N, N],
            "r1": [N, "RECOUNT  Ann Ames, d", "RECOUNT Bo Bell, d", "RECOUNT    Cy Cole, r",
                   "RECOUNT  Di Dunn, r", N, N],
            "f1": [N, 11, 21, 31, 41, N, N],
            "h2": [N, "Ed Eld, r", "Flo Fox, r", N, N, N, N],
            "t2": ["Salem", 50, 60, N, N, N, 7],
            "r2": [N, "RECOUNT Ed Eld, r", "RECOUNT   Flo Fox, r", N, N, N, "RECOUNT"],
            "f2": [N, 51, 61, N, N, N, 5]}
        rows.update(over)
        return head + list(rows.values())

    def read(rows):
        was = PSR.sheets
        PSR.sheets = lambda p: [("s", rows)]
        try:
            return PSR.read_house(Path("2026-ge-house-rockingham_1.xlsx"), "rockingham",
                                  dt.date(2026, 11, 3))
        finally:
            PSR.sheets = was

    seats, flo, d = read(sheet())[25]
    assert seats == 3, seats
    got = {c["name"]: (c["votes"], c["elected"]) for c in d["candidates"]}
    assert got == {"Ann Ames": (11, False), "Bo Bell": (21, False), "Cy Cole": (31, False),
                   "Di Dunn": (41, True), "Ed Eld": (51, True), "Flo Fox": (61, True)}, got
    assert d["recounted"] is True and d["scatter"] == 5 and d["towns"] == ["Salem"], d
    assert not any("RECOUNT" in c["name"].upper() for c in d["candidates"]), d["candidates"]
    firsts = {r["candidate"]: r["votes"] for r in d["town_rows"]
              if r["count_kind"] == "first" and r["row_kind"] == "candidate"}
    assert firsts["Ann Ames"] == 10 and firsts["Flo Fox"] == 60, firsts
    assert not any(r["in_race_count"] for r in d["town_rows"] if r["count_kind"] == "first"
                   and r["row_kind"] == "candidate"), "a first count is counted in the race"

    def refused(why, rows, *words):
        try:
            read(rows)
        except PSR.Refused as e:
            assert all(w in str(e) for w in words), f"{why}: refused, but not for it: {e}"
            return
        raise AssertionError(f"{why}: read, where it must be refused")
    r1 = sheet()[3 + 2]
    refused("a name that is not the candidate above it",
            sheet(r1=[N, "RECOUNT Bo Bell, d", "RECOUNT Ann Ames, d", "RECOUNT Cy Cole, r",
                      "RECOUNT Di Dunn, r", N, N]), "not the candidate above", "row 6")
    refused("a party that is not the candidate's",
            sheet(r1=[N, "RECOUNT Ann Ames, r"] + r1[2:]), "not the candidate above")
    refused("a name in a column that does not line up",
            sheet(r1=[N, N, "RECOUNT Ann Ames, d", "RECOUNT Bo Bell, d", "RECOUNT Cy Cole, r",
                      "RECOUNT Di Dunn, r", N]), "row 6")
    refused("a bare RECOUNT over a candidate's column",
            sheet(r1=[N, "RECOUNT", "RECOUNT Bo Bell, d", "RECOUNT Cy Cole, r",
                      "RECOUNT Di Dunn, r", N, N]), "bare RECOUNT")
    refused("a candidate with no recount cell",
            sheet(r1=[N, "RECOUNT Ann Ames, d", "RECOUNT Bo Bell, d", "RECOUNT Cy Cole, r", N, N,
                      N]), "no RECOUNT cell")
    refused("a bare RECOUNT over a column the header named nothing in",
            sheet(r2=[N, "RECOUNT Ed Eld, r", "RECOUNT Flo Fox, r", "RECOUNT", N, N,
                      "RECOUNT"]), "names no candidate or count")
    refused("no row of figures", sheet()[:3 + 3], "row 6", "no row of figures")
    refused("a blank row where the figures belong", sheet(f1=[N] * 7), "no row of figures")
    refused("a figure missing", sheet(f1=[N, 11, 21, N, 41, N, N]), "no figure in column 4")
    refused("a figure under no RECOUNT cell", sheet(f1=[N, 11, 21, 31, 41, 9, N]),
            "under no RECOUNT cell")
    refused("a figures row naming another town", sheet(f1=["Hampton", 11, 21, 31, 41, N, N]),
            "Hampton")
    refused("a bare RECOUNT with no figure under it", sheet(f2=[N, 51, 61, N, N, N, N]),
            "bare RECOUNT")
    refused("a text figure", sheet(f1=[N, 11, 21, "31", 41, N, N]), "where a count belongs")
    two = sheet()
    two.insert(3 + 2, ["Hampton", 1, 2, 3, 4, N, N])
    refused("a block of more than one town", two, "does not sit directly under the one town")
    apart = sheet()
    apart.insert(3 + 2, [N] * 7)
    refused("a RECOUNT row that is not directly under the town row", apart,
            "does not sit directly under the one town")

    # THE COUNT'S OWN LABEL (17 November 2026; 2026 Rockingham 13, Derry): the
    # first block's write-ins recounted under a cell "RECOUNT Write-Ins", and no
    # write-ins after it. Read as that column's recount; another count's label
    # over it, or the label over a candidate's column, is refused.
    named = dict(t1=["Salem", 10, 20, 30, 40, N, 3],
                 r1=[N, "RECOUNT  Ann Ames, d", "RECOUNT Bo Bell, d", "RECOUNT    Cy Cole, r",
                     "RECOUNT  Di Dunn, r", N, "RECOUNT Write-Ins"],
                 f1=[N, 11, 21, 31, 41, N, 4],
                 t2=["Salem", 50, 60, N, N, N, N], r2=[N, "RECOUNT Ed Eld, r", "RECOUNT   Flo Fox, r",
                                                      N, N, N, N],
                 f2=[N, 51, 61, N, N, N, N])
    seats, flo, d = read(sheet(**named))[25]
    got = {c["name"]: c["votes"] for c in d["candidates"]}
    assert got == {"Ann Ames": 11, "Bo Bell": 21, "Cy Cole": 31, "Di Dunn": 41, "Ed Eld": 51,
                   "Flo Fox": 61}, got
    assert d["recounted"] is True and d["scatter"] == 4, d
    assert not any("WRITE" in c["name"].upper() for c in d["candidates"]), d["candidates"]
    refused("another count's label over the write-ins",
            sheet(**dict(named, r1=named["r1"][:6] + ["RECOUNT Undervotes"])),
            "not a candidate's column", "row 6")
    refused("the write-ins label over a candidate's column",
            sheet(**dict(named, r1=[N, "RECOUNT Write-Ins"] + named["r1"][2:])), "row 6")
    return "ok", ("a row of RECOUNT names and a row of figures read as the recount of the "
                  "candidates above, never as new candidates; a RECOUNT naming the write-ins "
                  "read only over the write-ins; each way to mis-tie it refused")


@check("build", "members-elect: the Senate is read whole (2024's one file) or in parts (2026's "
                "fifteen, named for their districts), each part's later upload in place of its "
                "earlier; a gap, an overlap or a file holding other than its name is refused",
       needs=("parse_sos_results", "election_week"))
def _elect_senate_parts(PSR, EW):
    """THE SENATE IN PARTS (5 November 2026). The Secretary of State published
    2024's Senate results as one file, -district-1-24, and 2026's as fifteen:
    -1 to -9, -10-11, -12-13, -14-16, -17-18, -19-21 and -22-24. The reader
    takes either; election_week counts the Senate as one of its eleven files
    only once every district is held. Names and merges only: the files are
    empty here, and read_senate is not asked."""
    split = [f"2026-ge-state-senate-{n}.xlsx" for n in range(1, 10)] + [
        f"2026-ge-state-senate-{s}.xlsx" for s in ("10-11", "12-13", "14-16", "17-18", "19-21",
                                                    "22-24")]
    spans = [PSR.senate_span(n) for n in split]
    assert spans[0] == (1, 1) and spans[11] == (14, 16) and \
        PSR.senate_span("2024-ge-state-senate-district-1-24_4.xls") == (1, 24) and \
        PSR.senate_span("2026-ge-state-senate-14-16_2.xlsx") == (14, 16), (
        f"the names are not read for their districts: {spans[:2]}, {spans[11]}")
    for no in ("2026-ge-state-senate.xlsx", "2026-ge-state-senate-1-.xlsx",
               "2026-ge-us-senator-summary.xlsx", "2026-ge-executive-council-1.xlsx"):
        assert PSR.senate_span(no) is None, f"{no} was read as a State Senate file"
    root = Path(tempfile.mkdtemp(prefix="gr-sos-senate-"))
    was = os.getcwd()
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        for n in [f"2026-ge-house-{c}.xlsx" for c in PSR.COUNTIES] + split + [
                "2026-ge-state-senate-14-16_1.xlsx", "2026-ge-us-senator-summary.xlsx"]:
            (d / n).write_bytes(b"")
        got = PSR.source_files(root, 2026)
        names = [p.name for p in got["senate"]]
        assert len(names) == 15 and "2026-ge-state-senate-14-16_1.xlsx" in names and \
            "2026-ge-state-senate-14-16.xlsx" not in names, f"the parts read are {names}"
        assert [(a.name, b.name) for a, b in got["replaced"]] == [
            ("2026-ge-state-senate-14-16.xlsx", "2026-ge-state-senate-14-16_1.xlsx")], (
            f"the part replaced is said as {got['replaced']}")
        os.chdir(root)
        lines, complete, latest = EW.status("2026")
        assert lines[0].startswith("11 of 11") and \
            "2026-ge-state-senate-14-16_1.xlsx" in {p.name for p in latest}, (
            f"election_week with every part saved: {lines[:2]}")
        for name, why in (("2026-ge-state-senate-15.xlsx", "more than one saved file"),
                          ("2026-ge-state-senate-district-1-24.xlsx", "more than one saved file")):
            (d / name).write_bytes(b"")
            try:
                PSR.source_files(root, 2026)
                raise AssertionError(f"{name} beside the fifteen parts was read")
            except PSR.Refused as e:
                assert why in str(e), f"{name}: refused, but not for the overlap: {e}"
            (d / name).unlink()
        for p in d.glob("2026-ge-state-senate-14-16*"):
            p.unlink()
        try:
            PSR.source_files(root, 2026)
            raise AssertionError("the Senate was read without districts 14 to 16")
        except PSR.Refused as e:
            assert "district(s) 14, 15, 16" in str(e), f"refused, but not for the gap: {e}"
        lines, complete, _latest = EW.status("2026")
        assert lines[0].startswith("10 of 11") and not complete and \
            any("not saved yet for district(s) 14, 15, 16" in x for x in lines), (
            f"election_week with a part missing: {lines}")
    finally:
        os.chdir(was)
        shutil.rmtree(root, ignore_errors=True)
    rec = {"candidates": []}
    merged = PSR.senate_merged([("2026-ge-state-senate-1.xlsx", {1: rec}),
                                ("2026-ge-state-senate-14-16.xlsx", {14: rec, 15: rec, 16: rec})])
    assert sorted(merged) == [1, 14, 15, 16], f"merged {sorted(merged)}"
    for read, why in (([("2026-ge-state-senate-14-16.xlsx", {14: rec, 16: rec})], "its name says"),
                      ([("2026-ge-state-senate-14-16.xlsx", {14: rec, 15: rec, 16: rec, 17: rec})],
                       "its name says"),
                      ([("2026-ge-state-senate-1.xlsx", {1: rec}),
                        ("2026-ge-state-senate-1_2.xlsx", {1: rec})], "in both")):
        try:
            PSR.senate_merged(read)
            raise AssertionError(f"{[n for n, _ in read]} merged")
        except PSR.Refused as e:
            assert why in str(e), f"refused, but not as it should be: {e}"
    return "ok", ("2024's one Senate file and 2026's fifteen parts read for their districts, a "
                  "part's later upload in place of its earlier; an overlap, a gap and a file "
                  "holding other than its name refused, and election_week counts the Senate "
                  "once every district is saved")


@check("build", "members-elect: what the 2026 files write differently from 2024's is read, "
                "each odd cell flagged and nothing looser taken -- the day in words, a write-in "
                "named before its word, a Totals formula that leaves out a town, N/A for "
                "write-ins, a named write-in's empty cell, a place spelt whole or shortened",
       needs=("parse_sos_results",))
def _elect_2026_layout(PSR):
    """THE 2026 FILES, AS READ ON 5 NOVEMBER 2026. Each rule here was met in
    the Secretary of State's own 2026 files (src/parse/parse_sos_results.py
    names where), and each is held to its narrow case: the near miss beside
    it is still refused. No file is opened; Block is fed rows, and a formula
    as an .xlsx would give it."""
    import datetime
    day = datetime.date(2026, 11, 3)
    for v in ("November 03, 2026", "NOVEMBER 03, 2026", "November 3, 2026"):
        assert PSR.as_day(v) == day, f"{v!r} read as {PSR.as_day(v)}"
    for v in ("Nov 03, 2026", "3 November 2026", "November 03 2026", "11/03/2026", "Novembr 03, 2026"):
        assert PSR.as_day(v) is None, f"{v!r} was read as a day: {PSR.as_day(v)}"
    for v, name in (("WRITE-IN   Kathy DesRoches", "Kathy DesRoches"),
                    ("Amanda Allen       WRITE-IN", "Amanda Allen"),
                    ("Desiree McLaughlin                  WRITE-IN", "Desiree McLaughlin")):
        m = PSR.WRITE_IN.match(v)
        assert m and (m.group("name") or m.group("after")).strip() == name, f"{v!r}: {m}"
    for v in ("Write-Ins", "Amanda Allen", "Amanda WRITE-IN Allen"):
        assert not PSR.WRITE_IN.match(v), f"{v!r} was read as a named write-in"
    assert PSR.place_key("Thompson & Meserve's Purchase") == \
        PSR.place_key("Thompson & Mes's Purchase"), "the Purchase spelt whole is not the table's"
    assert PSR.one_place("Thompson & Meserve's", "Thompson & Mes's Purchase") and \
        PSR.one_place("Newfield", "Newfields") and not PSR.one_place("Thompson", "Thompson & "
                                                                     "Mes's Purchase") and \
        not PSR.one_place("Meserve's Purchase", "Thompson & Mes's Purchase"), (
        "a place shortened by more than its last word, or from the front, was taken")

    fake = Path(tempfile.gettempdir()) / "gr-sos-formulas-not-a-file.xlsx"
    key = str(fake.resolve())

    def block(rows, totals, ents, formula=None):
        PSR._FORMULAS[key] = {("s", totals[0], c): f for c, f in (formula or {}).items()}
        b = PSR.Block(ents, "the block", source=(fake, "s"))
        b.rows = [(t, r, f"f, sheet 's', row {n}") for n, t, r in rows]
        b.totals = (totals[1], f"f, sheet 's', row {totals[0]}") if totals else None
        return b

    cand = [{"name": "Ella", "party": "d", "write_in": False, "col": 1, "recount": None},
            {"name": "Brad", "party": "r", "write_in": False, "col": 2, "recount": None}]
    towns = [(47, "Canaan", ["Canaan", 1077, 653]), (48, "Dorchester", ["Dorchester", 75, 105]),
             (49, "Orange", ["Orange", 88, 63])]
    try:
        b = block(towns, (50, ["Totals", 1152, 821]), cand, {1: "=SUM(B47:B48)", 2: "=SUM(C47:C49)"})
        out = b.read(None)
        assert sum(v[0][0] for v in out.values()) == 1240 and len(b.notes) == 1 and \
            "leaves out Orange" in b.notes[0], f"the short Totals formula: {b.notes}"
        for formula, totals, why in (({1: "=SUM(B47:B49)"}, 1152, "covers every town"),
                                     ({1: "=SUM(C47:C48)"}, 1152, "another column"),
                                     ({1: "=SUM(B46:B48)"}, 1152, "a row that is no town"),
                                     ({1: "=SUM(B47:B48)"}, 1150, "not the towns it names"),
                                     ({}, 1152, "no formula, as an .xls")):
            try:
                block(towns, (50, ["Totals", totals, 821]), cand, formula).read(None)
                raise AssertionError(f"a Totals of {totals} with {formula} ({why}) was read")
            except PSR.Refused as e:
                assert "adds up to 1,240" in str(e), f"{why}: refused, but not as it should be: {e}"
        meta = cand + [{"meta": "scatter", "col": 3, "recount": None}]
        b = block([(29, "Merrimack", ["Merrimack", 6318, 6543, "N/A"])], None, meta)
        out = b.read(None)
        assert out["Merrimack"][2][0] is None and "N/A" in b.notes[0], f"N/A for write-ins: {out}"
        try:
            block([(29, "Merrimack", ["Merrimack", "N/A", 6543, 0])], None, meta).read(None)
            raise AssertionError("a candidate's N/A was read")
        except PSR.Refused as e:
            assert "where a count belongs" in str(e), f"a candidate's N/A: {e}"
        wi = cand + [{"name": "Desiree McLaughlin", "party": "", "write_in": True, "col": 3,
                      "recount": None}]
        wards = [(9, "Franklin Ward 1", ["Franklin Ward 1", 505, 418, None]),
                 (10, "Franklin Ward 2", ["Franklin Ward 2", 491, 433, 46]),
                 (11, "Franklin Ward 3", ["Franklin Ward 3", 575, 504, 45])]
        b = block(wards, (12, ["Totals", 1571, 1355, 91]), wi)
        out = b.read(None)
        assert out["Franklin Ward 1"][2][0] == 0 and any("empty cell" in n for n in b.notes), (
            f"the named write-in's empty cell the Totals account for: {out}")
        for totals, why in ((["Totals", 1571, 1355, None], "no Totals for the column"),
                            (["Totals", 1571, 1355, 92], "Totals that do not add up")):
            try:
                block(wards, (12, totals), wi).read(None)
                raise AssertionError(f"a named write-in's empty cell was read with {why}")
            except PSR.Refused as e:
                assert "empty" in str(e) or "adds up" in str(e), f"{why}: {e}"
        try:
            block([(9, "Franklin Ward 1", ["Franklin Ward 1", 505, 418, None])], None, wi).read(None)
            raise AssertionError("a one-town district's empty write-in cell was read")
        except PSR.Refused as e:
            assert "no Totals row accounts for it" in str(e), f"one town: {e}"
    finally:
        PSR._FORMULAS.pop(key, None)
    return "ok", ("the day in words, a write-in named either side of its word, a Totals formula "
                  "short of one town, N/A for write-ins, a named write-in's empty cell the Totals "
                  "account for, and a place spelt whole or shortened by its last word, read and "
                  "flagged; each near miss refused")


@check("build", "members-elect: the results page's address reaches /members_elect.json -- the "
                "reader writes --url into each _source, refuses one that is not https, and the "
                "step says so when the results name no address",
       needs=("parse_sos_results",))
def _elect_results_address(PSR):
    """README's The data says /members_elect.json carries "the address of
    the Secretary of State's results it was read from", and the Officials
    tab links "the Secretary of State's count" to it. build_members_elect
    takes it from each _source's url, and parse_sos_results wrote None there
    every time: the rehearsal of election week on 23 October 2026, the 2024
    count shifted to 2026, wrote a file whose "sources" was [], and the tab's
    link could never be drawn. The reader takes --url now. Held here: the
    _source entry carries the address given, and None without one; the
    reader refuses an address that is not https before it reads a file; and
    on the fixture's election the step writes the address into "sources",
    and with none says under NOTES that the file names no address."""
    absent = _elect_absent()
    if absent:
        return "skip", "not here: " + ", ".join(absent)
    url = "https://www.sos.nh.gov/2026-general-election-results"
    root = Path(tempfile.mkdtemp(prefix="gr-elect-url-"))
    try:
        f = root / "records" / "sources" / "2026-ge-house-belknap.xls"
        f.parent.mkdir(parents=True)
        f.write_bytes(b"stand-in")
        got = PSR.described(f, root, "2026-11-05", url)
        assert got["url"] == url and got["file"] == "records/sources/2026-ge-house-belknap.xls", (
            f"the reader's _source entry, given --url, is {got}")
        assert PSR.described(f, root, "2026-11-05")["url"] is None, (
            "the reader's _source entry names an address it was not given")
        r = _run([sys.executable, _paths.script("parse_sos_results.py"), "--year", "2026",
                  "--url", "http://www.sos.nh.gov/", "--districts", str(root / "none.json")],
                 cwd=root, capture_output=True, text=True, timeout=120)
        said = (r.stderr or "").strip().splitlines()
        assert r.returncode != 0 and said and "is not an https address" in said[-1], (
            "the reader takes an http address for the results: " + " / ".join(said[-2:]))
        assert not (root / "collected").exists(), "the reader wrote a file on a refused --url"
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = Path(tempfile.mkdtemp(prefix="gr-elect-url-step-"))
    try:
        _elect_fixture(root)
        results = root / "collected" / "election_2026.json"
        r = json.loads(results.read_text(encoding="utf-8"))
        for s in r["_source"]:
            s["url"] = url
        results.write_text(json.dumps(r), encoding="utf-8")
        code, out, doc = _elect_run(root, _ELECT_IN, hand=_ELECT_HAND)
        assert code == 0 and doc and doc["sources"] == [url], (
            f"with the address in _source the file's sources are {doc and doc['sources']}")
        assert "names no address" not in out, "the step says no address is named when one is"
        for s in r["_source"]:
            s["url"] = None
        results.write_text(json.dumps(r), encoding="utf-8")
        code, out, doc = _elect_run(root, _ELECT_IN, hand=_ELECT_HAND)
        assert code == 0 and doc and doc["sources"] == [], (
            f"with no address the file's sources are {doc and doc['sources']}")
        assert "names no address" in _elect_part(out, "NOTES"), (
            "the step is silent about results that name no address: " + out[-300:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("--url written into each _source, an http address refused before any file is "
                  "read; the address in /members_elect.json's sources, and its absence said")


@check("data", "members-elect: the Secretary of State's 2024 results, read again, are "
               "collected/election_2024.json -- every column at the file's own Totals, every "
               "race at the district table's seats and towns", needs=("parse_sos_results",))
def _elect_2024_read_again(PSR):
    """parse_sos_results reads the saved spreadsheets and refuses a layout it
    does not recognise; this holds what it reads today to what was
    committed, so that a saved file changed since, or a reader changed in a
    way that reads them differently, is caught before a page draws it. And
    every race elects exactly its seats, which is the count the results
    file is for."""
    committed, table = Path("collected/election_2024.json"), Path("site/districts.json")
    missing = [p.as_posix() for p in (committed, table) if not p.exists()]
    if missing:
        return "skip", ("not here: " + ", ".join(missing)
                        + " -- the results are held to a built site's district table")
    try:
        doc = PSR.read_all(".", 2024, json.loads(table.read_text(encoding="utf-8")))
    except PSR.Unreadable as e:
        return "skip", str(e)
    except PSR.Refused as e:
        if not any(Path("records/sources").glob("2024-ge-*")):
            return "skip", "the 2024 results files are not in records/sources/"
        raise AssertionError(f"the reader refuses the saved 2024 files: {e}")
    diff = PSR.differences(doc, json.loads(committed.read_text(encoding="utf-8")))
    assert not diff, (f"collected/election_2024.json is not what the saved files say "
                      f"({len(diff)}): " + "; ".join(diff[:6]))
    short = [k for k, r in doc["races"].items()
             if sum(c["elected"] is True for c in r["candidates"]) != r["seats"]]
    assert not short, f"races whose winners are not their seats: {short[:6]}"
    return "ok", PSR.summary(doc) + f" {len(doc.get('_notes') or [])} flagged in _notes."


@check("build", "election town rows: the tie-out holds a column to the file's Totals, a race to its "
                "candidates' towns and its places to its towns, and the tables read back as written",
       needs=("election_town_rows",))
def _town_rows_tie_out_logic(ETR):
    """The tie-out is the check on the readers, so it is held to the cases it
    exists for: a consistent pair of tables passes, and each of a Totals row
    that disagrees with its towns, a race total that is not its towns' sum
    and a place the race does not name is reported, with its file and row.
    The tables are written to text and read back without a change."""
    def row(place, cand, votes, kind="candidate", at=5):
        cid = f"k.{cand}"
        return {"row_id": f"{cid}@{place}.first", "contest_id": "k", "candidate_id": cid,
                "count_kind": "first", "block_header_row": 4, "district_key": "H|X|1",
                "place": place, "place_district_table": place, "candidate": cand, "party": "d",
                "row_kind": kind, "in_race_count": True, "votes": votes, "source_file": "f.xls",
                "source_row": at, "source_sha256": "0" * 64}
    rows = [row("A", "Ann", 10), row("B", "Ann", 5, at=6),
            row("A", "scatter", 1, "write_ins_scattered"),
            row("B", "scatter", 2, "write_ins_scattered", 6)]
    totals = [{"contest_id": "k", "candidate_id": "k.Ann", "count_kind": "first",
               "block_header_row": 4, "district_key": "H|X|1", "candidate": "Ann",
               "row_kind": "candidate", "blc_adjusted": False, "printed_total": 15,
               "source_file": "f.xls", "source_sheet": "s", "source_row": 7}]
    races = {"H|X|1": {"seats": 1, "towns": ["A", "B"], "scatter": 3,
                       "candidates": [{"name": "Ann", "party": "d", "votes": 15}]}}
    table = {"H|X|1": {"seats": 1, "towns": ["A", "B"]}}
    ok = ETR.tie_out(rows, totals, races, table)
    assert not ok["disagreements"], ok["disagreements"]
    assert ok["checks"]["a column's towns sum to the file's Totals"]["held"] == 1, ok["checks"]
    bad = ETR.tie_out(rows, [dict(totals[0], printed_total=14)], races, None)
    assert [d["check"] for d in bad["disagreements"]] == [
        "a column's towns sum to the file's Totals"], bad["disagreements"]
    assert "row 7" in bad["disagreements"][0]["where"], bad["disagreements"]
    moved = ETR.tie_out(rows, totals, {"H|X|1": dict(races["H|X|1"], towns=["A"], candidates=[
        {"name": "Ann", "party": "d", "votes": 16}])}, table)
    assert {d["check"] for d in moved["disagreements"]} == {
        "a candidate's towns sum to the race's total", "a race's places are its towns"}, (
        moved["disagreements"])
    off = ETR.tie_out(rows, totals, races, {"H|X|1": {"seats": 1, "towns": ["A", "C"]}})
    assert [d["check"] for d in off["disagreements"]] == [
        "a race's places are the district table's"], off["disagreements"]
    back = ETR.from_csv(ETR.to_csv(rows, ["row_id", "in_race_count", "votes", "source_row"]))
    assert [r["votes"] for r in back] == [10, 5, 1, 2] and back[0]["in_race_count"] is True
    assert ETR.slug("Wendy Chase") == "wendy-chase" and ETR.slug("Kathy DesRoches") == "kathy-desroches"
    return "ok", "a Totals row, a race total and a place that disagree are each reported with their row"


@check("data", "election town rows: collected/election_town_rows_<year>.csv is what the saved "
               "files say, and collected/election_tieout.json is what they tie out to -- every "
               "disagreement the files have with themselves recorded, none corrected",
       needs=("parse_sos_results", "election_town_rows"))
def _town_rows_read_again(PSR, ETR):
    """Stage 1 of the elections plan (12 November 2026): the Secretary of
    State's town and ward rows, kept beside the race totals. Two halves. The
    committed tables, tied out against the committed results files and the
    printed Totals, give what collected/election_tieout.json records -- so a
    table edited by hand, or a disagreement that appears or goes, is a change
    to read, not a silent one. And where the saved files are on disk (and the
    district table, for 2022 on), reading them again writes the same tables."""
    years = (2016, 2018, 2020, 2022, 2024, 2026)
    recorded = json.loads(ETR.TIEOUT.read_text(encoding="utf-8"))
    table = Path("site/districts.json")
    districts = json.loads(table.read_text(encoding="utf-8")) if table.is_file() else None
    held_to_table = "a race's places are the district table's"
    lines, again = [], []
    for y in years:
        paths = (ETR.town_path(y), ETR.totals_path(y), Path(f"collected/election_{y}.json"))
        gone = [p.as_posix() for p in paths if not p.is_file()]
        assert not gone, f"not committed: {', '.join(gone)}"
        rows = ETR.from_csv(paths[0].read_text(encoding="utf-8"))
        totals = ETR.from_csv(paths[1].read_text(encoding="utf-8"))
        races = json.loads(paths[2].read_text(encoding="utf-8"))["races"]
        now = ETR.tie_out(rows, totals, races, None)
        want = recorded.get(str(y))
        assert want is not None, f"collected/election_tieout.json says nothing of {y}"
        now["checks"].pop(held_to_table, None)
        said = {k: v for k, v in want["checks"].items() if k != held_to_table}
        assert (now["checks"], now["disagreements"], now["kinds"]) == (
            said, want["disagreements"], want["kinds"]), (
            f"{y}: the committed tables tie out to something other than "
            "collected/election_tieout.json records")
        assert (len(rows), len(totals)) == (want["town_rows"], want["printed_totals"]), y
        assert not want["checks"].get(held_to_table, {}).get("disagree"), (
            f"{y}: a race whose places are not the district table's")
        lines.append(f"{y}: {len(rows):,} rows, {len(want['disagreements'])} disagreement(s)")
        if sorted(Path("records/sources").glob(f"{y}-*")) and (
                y < PSR.TABLE_SINCE or districts is not None):
            try:
                doc = PSR.read_all(".", y, districts if y >= PSR.TABLE_SINCE else None,
                                   partial=True)
            except PSR.Unreadable as e:
                return "skip", str(e)
            r2, t2 = ETR.tables(doc, PSR.BME.general_election(y))
            assert ETR.to_csv(r2, ETR.TOWN_COLUMNS) == paths[0].read_text(encoding="utf-8"), (
                f"{y}: collected/{paths[0].name} is not what the saved files say")
            assert ETR.to_csv(t2, ETR.TOTAL_COLUMNS) == paths[1].read_text(encoding="utf-8"), (
                f"{y}: collected/{paths[1].name} is not what the saved files say")
            again.append(y)
    return "ok", ("; ".join(lines) + ("; read again from the saved files: "
                                      + ", ".join(map(str, again)) if again else
                                      "; the saved files or the district table are not here, so "
                                      "only the committed tables were tied out"))


# THE OTHER OFFICES' RESULTS (17 November 2026; the model's step 6, the
# elections plan's stages 4 and 5): src/parse/parse_sos_offices.py reads the
# Secretary of State's Governor and US Senator files into
# collected/election_offices_<year>.json, and nothing on the site reads them
# yet. These checks hold the reader to made-up files, the committed files to
# the saved ones, and the pages to not reading them.

def _offices_book(path, rows, sheet="Sheet"):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    for r in rows:
        ws.append(r)
    wb.save(path)


def _offices_statewide_world(root, summary_fix=None, county_fix=None, drop=None):
    """A made-up 2026 Governor: a summary file and ten county files, each
    county two towns, Bob Baker ahead. `summary_fix(rows)` and
    `county_fix(county, rows)` change the rows before they are saved;
    `drop` leaves a county's file out."""
    import state_settings as ST
    src = Path(root) / "records" / "sources"
    src.mkdir(parents=True, exist_ok=True)
    title = [[None, "State of New Hampshire - General Election"], ["NOVEMBER 03, 2026", "Governor"]]
    summary = title + [["Summary By Counties", "Ann Able, d", "Bob Baker, r", None, "Write-Ins"]]
    totals = [0, 0, 0]
    for n, c in enumerate(ST.COUNTIES):
        towns = [[f"{c} Town A", 10 + n, 20 + n, None, 1], [f"{c} Town B", 5, 6, None, 0]]
        # Sullivan prints its candidates the other way round, and by surname.
        head = ([f"{c.upper()} COUNTY", "Baker, r", "Able, d", "Write-Ins"] if c == "Sullivan"
                else [f"{c.upper()} COUNTY", "Ann Able, d", "Bob Baker, r", None, "Write-Ins"])
        if c == "Sullivan":
            towns = [[t[0], t[2], t[1], t[4]] for t in towns]
        sums = [sum(t[k] or 0 for t in towns) for k in range(1, len(head))]
        rows = title + [head] + towns + [["TOTALS", *sums]]
        if county_fix:
            rows = county_fix(c, rows)
        a, b, w = (sums[1], sums[0], sums[2]) if c == "Sullivan" else (sums[0], sums[1], sums[3])
        summary.append([c, a, b, None, w])
        totals = [totals[0] + a, totals[1] + b, totals[2] + w]
        if c != drop:
            _offices_book(src / f"2026-ge-governor-{c.lower()}.xlsx", rows, f"{c.lower()} gov")
    summary.append(["TOTALS", totals[0], totals[1], 0, totals[2]])
    if summary_fix:
        summary = summary_fix(summary)
    _offices_book(src / "2026-ge-governor-summary.xlsx", summary, "summary gov")


@check("build", "other offices' results: the statewide reader matches a county's columns to the "
                "summary's by name and party, records every Totals and county row that disagrees "
                "with the places under it, and refuses what it cannot read",
       needs=("parse_sos_offices",))
def _offices_statewide_logic(PSO):
    """The reader of the Governor's and US Senator's files, on made-up 2026
    files (a summary and ten county files; the 2016-2024 workbook is the same
    blocks in one file). Consistent files tie out with nothing recorded, a
    county printing its columns in another order and by surname is matched to
    the summary's; a county's row in the summary that is not its file's
    Totals, and a Totals row that is not its towns' sum, are each recorded
    with the file and row; a missing county, a column that matches no
    candidate, and towns that would elect another candidate are refused."""
    with tempfile.TemporaryDirectory() as tmp:
        _offices_statewide_world(tmp)
        doc = PSO.read_year(tmp, 2026)
        race = doc["races"]["governor"]
        assert [(c["name"], c["elected"]) for c in race["candidates"]] == [
            ("Ann Able", False), ("Bob Baker", True)], race["candidates"]
        assert len(race["places"]) == 20 and race["count_from"] == "the summary's Totals", race
        sull = [p for p in race["places"] if p[0] == "Sullivan"][0]
        assert sull[2] == [10 + 9, 20 + 9, 1], f"Sullivan's columns not matched by name: {sull}"
        tied = PSO.tie_out(PSO.plain(doc))
        assert not tied["disagreements"], tied["disagreements"]
        assert tied["checks"]["a county's row in the summary is its block's Totals"]["held"] == 30
        assert "United States Senator" in doc.get("_not_on_file", []), doc.get("_not_on_file")

    def off_by(rows, row, col, n):
        rows[row][col] += n
        return rows
    with tempfile.TemporaryDirectory() as tmp:
        # Belknap's row in the summary (row 4) prints one vote more for Ann Able,
        # and its TOTALS one more too, so the summary still adds up.
        _offices_statewide_world(tmp, summary_fix=lambda r: off_by(off_by(r, 3, 1, 1), 13, 1, 1))
        tied = PSO.tie_out(PSO.plain(PSO.read_year(tmp, 2026)))
        checks = sorted({d["check"] for d in tied["disagreements"]})
        assert checks == ["a county's row in the summary is its block's Totals",
                          "a race's count is its places' sum"], tied["disagreements"]
        assert "2026-ge-governor-summary.xlsx, sheet 'summary gov', row 4" in \
            tied["disagreements"][0]["where"], tied["disagreements"][0]
    with tempfile.TemporaryDirectory() as tmp:
        # Coos's TOTALS (row 6 of its file) print one write-in more than its towns.
        _offices_statewide_world(tmp, county_fix=lambda c, r: off_by(r, 5, 4, 1)
                                 if c == "Coos" else r)
        tied = PSO.tie_out(PSO.plain(PSO.read_year(tmp, 2026)))
        sums = [d for d in tied["disagreements"]
                if d["check"] == "a column's places sum to the file's Totals"]
        assert len(sums) == 1 and "2026-ge-governor-coos.xlsx, sheet 'coos gov', row 6" in \
            sums[0]["where"], tied["disagreements"]
    refused = {}
    for name, kw in {
            "no county": {"drop": "Grafton"},
            "unknown column": {"county_fix": lambda c, r: [r[0], r[1], [r[2][0], "Ann Able, d",
                                                                        "Carl Cole, r", None,
                                                                        "Write-Ins"], *r[3:]]
                               if c == "Merrimack" else r},
            "another winner": {"county_fix": lambda c, r: off_by(off_by(r, 3, 1, 900), 5, 1, 900)
                               if c == "Hillsborough" else r}}.items():
        with tempfile.TemporaryDirectory() as tmp:
            _offices_statewide_world(tmp, **kw)
            try:
                PSO.read_year(tmp, 2026)
            except PSO.Refused as e:
                refused[name] = str(e)
    assert set(refused) == {"no county", "unknown column", "another winner"}, refused
    assert "Grafton" in refused["no county"], refused
    assert "Carl Cole" in refused["unknown column"] and "2026-ge-governor-merrimack.xlsx" in \
        refused["unknown column"], refused
    assert "elects someone other" in refused["another winner"], refused
    assert PSO.ends_with("Colin Van Ostern", "Van Ostern") and PSO.ends_with(
        "Raymond C. Peeples Jr.", "Peeples") and not PSO.ends_with("Ann Able", "Ble")
    assert PSO.parties_agree("lib", "l") and not PSO.parties_agree("d", "r")
    return "ok", ("ten county files matched to the summary (one by surname, in another order); a "
                  "county row and a Totals row that disagree each recorded with their file and "
                  "row; a missing county, an unknown column and another winner refused")


def _offices_council_book(path, fix=None):
    """A made-up 2020 Executive Council workbook: a sheet a district, Ann
    Able ahead in each; `fix(n, rows)` changes a district's rows."""
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for n in range(1, 6):
        towns = [[f"Town {n}A", 30 + n, 20, 1], [f"Town {n}B", 10, 5, 0]]
        rows = [["State of New Hampshire - General Election"],
                [f"Executive Council - District No. {n}"],
                ["November 3, 2020", "Ann Able, r", "Bob Baker, d", "Scatter"],
                *towns, ["Totals", *[sum(t[k] for t in towns) for k in (1, 2, 3)]]]
        if fix:
            rows = fix(n, rows)
        ws = wb.create_sheet(f"council {n}")
        for r in rows:
            ws.append(r)
    wb.save(path)


@check("build", "other offices' results: the district reader reads Congress and the Council a "
                "district a sheet, holds a file to the districts its name says, records a Totals "
                "row its towns do not make, reads a recount's column, and refuses the rest",
       needs=("parse_sos_offices",))
def _offices_district_logic(PSO):
    """The reader of the Representative in Congress's and Executive
    Councilor's files, on made-up ones: 2020's one Council workbook of five
    sheets, and 2026's one file a district. A race's count is its towns' sum;
    a Totals row that disagrees is recorded with its row, and refused where
    the printed figure would elect someone else; a recount's column is the
    count read; a workbook that holds other districts than its name says, a
    sheet of another election's day and a count in a column no header names
    are refused; a district with no file is listed as not on file."""
    src = lambda tmp: Path(tmp) / "records" / "sources"  # noqa: E731

    def doc_of(fix=None, name="2020-executive-council-district-1-5.xlsx"):
        with tempfile.TemporaryDirectory() as tmp:
            src(tmp).mkdir(parents=True)
            _offices_council_book(src(tmp) / name, fix)
            return PSO.read_year(tmp, 2020)
    doc = doc_of()
    keys = [k for k in doc["races"]]
    assert keys == [f"executive-council|{n}" for n in range(1, 6)], keys
    r1 = doc["races"]["executive-council|1"]
    assert [(c["name"], c["votes"], c["elected"]) for c in r1["candidates"]] == [
        ("Ann Able", 41, True), ("Bob Baker", 25, False)] and r1["scatter"] == 1, r1
    assert r1["contest"] == "2020-11-03.general.executive-council.1", r1["contest"]
    assert not PSO.tie_out(PSO.plain(doc))["disagreements"]
    assert "Representative in Congress" in doc["_not_on_file"], doc["_not_on_file"]

    def bump(district, col, by):
        def fix(n, rows):
            if n == district:
                rows[-1][col] += by
            return rows
        return fix
    tied = PSO.tie_out(PSO.plain(doc_of(bump(3, 2, 1))))
    assert [d["check"] for d in tied["disagreements"]] == [
        "a column's places sum to the file's Totals"], tied["disagreements"]
    assert "sheet 'council 3', row 6" in tied["disagreements"][0]["where"], tied
    refused = {}

    def recount(n, rows):
        if n == 2:
            rows[2] = rows[2][:2] + ["RECOUNT"] + rows[2][2:]
            for r in rows[3:-1]:
                r.insert(2, r[1] - 1)
            rows[-1].insert(2, rows[-1][1] - 2)
        return rows
    r2 = doc_of(recount)["races"]["executive-council|2"]
    assert r2.get("recounted") and r2["candidates"][0]["votes"] == 42 - 2, r2
    assert r2["columns"][:2] == ["Ann Able, r", "Ann Able, r (recount)"], r2["columns"]
    for name, kw in {
            "another winner": {"fix": bump(4, 2, 40)},
            "another district": {"fix": lambda n, r: [r[0], ["Executive Council - District "
                                                             "No. 4"], *r[2:]] if n == 5 else r},
            "another day": {"fix": lambda n, r: [r[0], r[1], ["November 8, 2016", *r[2][1:]],
                                                 *r[3:]] if n == 1 else r},
            "stray count": {"fix": lambda n, r: [*r[:3], r[3] + [None, 7], *r[4:]]
                            if n == 1 else r}}.items():
        try:
            doc_of(**kw)
        except PSO.Refused as e:
            refused[name] = str(e)
    assert set(refused) == {"another winner", "another district", "another day",
                            "stray count"}, refused
    assert "elect different people" in refused["another winner"], refused
    assert "district 4 twice" in refused["another district"], refused
    assert "2016-11-08" in refused["another day"], refused
    assert "which no header names" in refused["stray count"], refused
    with tempfile.TemporaryDirectory() as tmp:
        src(tmp).mkdir(parents=True)
        _offices_book(src(tmp) / "2026-ge-congressional-district-2.xlsx", [
            ["State of New Hampshire - General Election"], ["Congressional District 2"],
            ["NOVEMBER 03, 2026", "Ann Able, d", "Bob Baker, r", None, "Write-Ins"],
            ["Acworth", 5, 4, None, 0], ["Albany", 3, 1, None, 1], ["TOTALS", 8, 5, 0, 1]])
        doc = PSO.read_year(tmp, 2026)
    assert list(doc["races"]) == ["us-house|2"], list(doc["races"])
    assert "Representative in Congress, district 1" in doc["_not_on_file"], doc["_not_on_file"]
    assert doc["races"]["us-house|2"]["candidates"][0]["elected"] is True
    return "ok", ("five districts read from one workbook and one from its own file; a Totals row "
                  "that disagrees recorded with its row, a recount's column read, another winner, "
                  "a district twice, another day and a stray count refused, a district with no "
                  "file listed")


def _offices_county_book(path, fix1=None, fix2=None, county="BELKNAP"):
    """A made-up 2026 county offices file: a sheet of Sheriff, Attorney and
    commissioners at large side by side, and a sheet of commissioner
    districts under their banner, district 3 marked No Election. `fix1` and
    `fix2` change each sheet's rows."""
    import openpyxl
    title = [[None, "State of New Hampshire - 2026 STATE GENERAL ELECTION"],
             [None, f"{county} County Offices"]]
    one = title + [
        ["NOVEMBER 03, 2026", "SHERIFF", None, "ATTORNEY", None, None, "County Commissioners"],
        [None, "Ann Able, r&d", "Write-Ins", "Bob Baker, d", "Carl Cole, r", "Write-Ins",
         "Gus Gray, d", "Hal Hart, d", "Write-Ins"],
        ["Town A", 50, 1, 30, 20, 0, 40, 35, 1], ["Town B", 40, 0, 25, 22, 1, 30, 33, 0],
        ["Town C", 20, 2, 9, 12, 0, 15, 14, 0],
        ["TOTALS", 110, 3, 64, 54, 1, 85, 82, 1]]
    two = title + [
        [None, "County Commissioners"],
        ["NOVEMBER 03, 2026", "District 1", None, None, "District 2", None, "District 3"],
        [None, "Dan Dee, r", "Eve Eck, d", "Write-Ins", "Fay Fox, r", "Write-Ins", "No Election"],
        ["Town A", 30, 25, 0, None, None, None], ["Town B", None, None, None, 41, 2, None],
        ["Town C", 18, 20, 1, None, None, None], ["TOTALS", 48, 45, 1, 41, 2, 0]]
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows, fix in (("Sheriff Attorney", one, fix1), ("Commissioner", two, fix2)):
        ws = wb.create_sheet(name)
        for r in (fix(rows) if fix else rows):
            ws.append(r)
    wb.save(path)


@check("build", "other offices' results: the county reader splits a sheet of offices side by "
                "side into races by their labels, reads a commissioner district's own towns, "
                "lists a district marked No Election, keeps an at-large race's count with no "
                "winner, and refuses a race it cannot settle alone",
       needs=("parse_sos_offices",))
def _offices_county_logic(PSO):
    """The reader of the county offices, on a made-up 2026 file. Offices
    printed side by side are one race each, by the label over their columns;
    a commissioner district's race is the towns that print a count under it;
    a district marked No Election is listed and read as no race; the
    commissioners of an at-large race keep their count and no one is marked
    elected, the file printing no number of seats and the law on hand
    (AT_LARGE, _offices_at_large_seats) giving none for Belknap. A Totals cell that
    disagrees is recorded with its row; a race the reader cannot settle --
    a write-in the file does not name who may have won, a place's empty cell
    the Totals leave room for -- is refused alone and listed; a No Election
    mark among a race's candidates, and a sheet titled for another county,
    refuse the file."""
    src = lambda tmp: Path(tmp) / "records" / "sources"  # noqa: E731

    def doc_of(**kw):
        with tempfile.TemporaryDirectory() as tmp:
            src(tmp).mkdir(parents=True)
            _offices_county_book(src(tmp) / "2026-ge-county-offices-belknap.xlsx", **kw)
            return PSO.read_year(tmp, 2026)
    doc = doc_of()
    races = doc["races"]
    assert sorted(races) == ["county-attorney|Belknap", "county-commissioner|Belknap",
                             "county-commissioner|Belknap|1", "county-commissioner|Belknap|2",
                             "sheriff|Belknap"], sorted(races)
    assert [(c["name"], c["party"], c["votes"], c["elected"])
            for c in races["county-attorney|Belknap"]["candidates"]] == [
        ("Bob Baker", "d", 64, True), ("Carl Cole", "r", 54, False)], races["county-attorney|Belknap"]
    d1 = races["county-commissioner|Belknap|1"]
    assert [p[1] for p in d1["places"]] == ["Town A", "Town C"] and d1["seats"] == 1, d1
    assert d1["contest"] == "2026-11-03.general.county-commissioner.belknap-1", d1["contest"]
    assert [p[1] for p in races["county-commissioner|Belknap|2"]["places"]] == ["Town B"]
    large = races["county-commissioner|Belknap"]
    assert large["seats"] is None and all(c["elected"] is None for c in large["candidates"]), large
    assert doc.get("_no_election") == [{"race": "county-commissioner|Belknap|3", "where": (
        "2026-ge-county-offices-belknap.xlsx, sheet 'Commissioner', row 5"),
        "says": "No Election"}], doc.get("_no_election")
    assert "the county offices of Carroll, Cheshire, Coos, Grafton, Hillsborough, Merrimack, "\
        "Rockingham, Strafford, Sullivan" in doc["_not_on_file"], doc["_not_on_file"]
    assert not PSO.tie_out(PSO.plain(doc))["disagreements"]

    def cell(sheet_row, col, value):
        def fix(rows):
            rows = [list(r) for r in rows]
            rows[sheet_row][col] = value
            return rows
        return fix
    tied = PSO.tie_out(PSO.plain(doc_of(fix2=cell(8, 1, 49))))
    assert [d["where"] for d in tied["disagreements"]] == [
        "2026-ge-county-offices-belknap.xlsx, sheet 'Commissioner', row 9"], tied["disagreements"]
    alone = doc_of(fix1=cell(4, 2, 120))
    assert [r["race"] for r in alone.get("_refused", [])] == ["sheriff|Belknap"] and \
        "write-ins the file does not name" in alone["_refused"][0]["why"], alone.get("_refused")
    assert "county-attorney|Belknap" in alone["races"], "a refused race took its neighbours"
    room = doc_of(fix1=cell(5, 4, None))
    assert [r["race"] for r in room.get("_refused", [])] == ["county-attorney|Belknap"] and \
        "short of the Totals" in room["_refused"][0]["why"], room.get("_refused")
    refused = {}
    for name, kw in {"mark among candidates": {"fix2": cell(4, 2, "No Election")},
                     "another county": {"county": "CARROLL"}}.items():
        try:
            doc_of(**kw)
        except PSO.Refused as e:
            refused[name] = str(e)
    assert set(refused) == {"mark among candidates", "another county"}, refused
    assert "No Election" in refused["mark among candidates"], refused
    assert "CARROLL County Offices" in refused["another county"], refused
    quiet = doc_of(fix2=cell(4, 6, None))
    assert quiet["_no_election"][0]["says"] == "no candidate and no count", quiet["_no_election"]
    # A lone 0 under a district the place is not in (2016's Rockingham, Hampton).
    lone = doc_of(fix2=cell(6, 1, 0))
    assert [p[1] for p in lone["races"]["county-commissioner|Belknap|1"]["places"]] == [
        "Town A", "Town C"], lone["races"]["county-commissioner|Belknap|1"]["places"]
    assert any("Town B prints only a 0" in n for n in lone["_notes"]), lone["_notes"]
    return "ok", ("offices side by side split by their labels, a district's own towns read, No "
                  "Election listed, an at-large race left unmarked, a Totals cell recorded, two "
                  "races refused alone and a mark among candidates and another county refused")


# Strafford's commissioners at large as the committed files read them with the law's three seats:
# {year: [(name, party, votes, elected or nominated)]}, the general's, then each party's primary.
_AT_LARGE_GENERAL = {
    2016: [("Lessard", "d", 51940, True), ("Watson", "d", 51892, True), ("Maglaras", "d", 49810, True)],
    2018: [("Maglaras", "d/r", 43543, True), ("Rollo", "d", 26730, True), ("Watson", "d", 26384, True),
           ("Lachance", "r", 20571, False), ("Mayberry", "r", 19254, False)],
    2020: [("Rollo", "d/r", 58342, True), ("Watson", "d/r", 58336, True), ("Maglaras", "d/r", 57767, True)],
    2022: [("Maglaras", "d", 29970, True), ("Rollo", "d", 28832, True), ("Watson", "d", 28569, True),
           ("DeLemus", "r", 21183, False), ("Cullen", "r", 20710, False), ("Otterson", "r", 19533, False)]}
_AT_LARGE_PRIMARY = {
    (2018, "D"): [("Rollo", "d", 9567, True), ("Maglaras", "d", 9029, True), ("Watson", "d", 8749, True)],
    (2018, "L"): [("Maglaras", "d", 0, False), ("Rollo", "d", 0, False), ("Watson", "d", 0, False)],
    (2020, "D"): [("Rollo", "d", 11324, True), ("Maglaras", "d", 10806, True), ("Watson", "d", 10468, True)],
    (2020, "R"): [("Watson", "d", 417, True), ("Maglaras", "d", 97, True), ("Rollo", "d", 38, True),
                  ("Cintavey", "", 30, False)],
    (2022, "R"): [("DeLemus", "r", 6097, True), ("Cullen", "r", 5842, True), ("Otterson", "r", 5615, True),
                  ("Maglaras", "d", 27, False), ("Watson", "d", 20, False), ("Rollo", "d", 17, False)]}


@check("build", "other offices' results: Strafford's commissioners elected at large in 2016-2022 have "
                "the law's three seats (parse_sos_offices.AT_LARGE), so the results mark the three "
                "the count elects and the primaries the three each party nominates, and say the law; "
                "any other county or year at large has no seat count",
       needs=("parse_sos_offices",))
def _offices_at_large_seats(PSO):
    """The owner, 5 December 2026, on the cards that marked no winner ("Yes, find the source"):
    the results files print no number of seats for Strafford's commissioners of 2016-2022, and
    the law gives three -- RSA 662:4 as Laws of 2012, 17:1 and Laws of 2022, 4:1 reenacted it,
    until Laws of 2023, 177 drew districts for the 2024 general election. Held:

    - at_large: Strafford three, with the law's words, at every general and primary of
      2012-2022; none for 2010, 2024 or 2026, nor for Belknap, whose at-large race (made up,
      _offices_county_logic) the law on hand gives no number for;
    - the committed results (collected/election_offices_<year>.json), each year's Strafford
      race at large: seats 3, every candidate's count and mark as _AT_LARGE_GENERAL has them
      (the three most votes elected, the rest not, none unsettled), and the note naming the
      law in place of the one that said there was no number; 2024 and 2026 by district, a
      seat each, and no race at large;
    - the committed primaries (collected/primary_<year>.json) the same of _AT_LARGE_PRIMARY:
      2018's Democrats nominate Rollo, Maglaras and Watson and its Libertarians nobody, three
      places open to 7 unnamed write-ins; 2020's Democrats the same three, and its Republicans
      the same three written in (417, 97, 38) over Cintavey's 30; 2022's Republicans DeLemus,
      Cullen and Otterson over the three Democrats written in.
    _offices_read_again and _primary_read_again hold those files to what the readers write from
    the saved files, and _offices_at_large_law the law's words to the saved acts."""
    import parse_sos_primary_results as PR
    got = {y: PSO.at_large("Strafford", y) for y in (2010, 2012, 2016, 2018, 2020, 2022, 2024, 2026)}
    assert all(got[y][0] == 3 and got[y][1].startswith("RSA 662:4, \"Except for Strafford county where "
                                                       "3 county commissioners shall be elected at large\"")
               for y in (2012, 2016, 2018, 2020, 2022)), f"Strafford at large: {got}"
    assert all(got[y] == (None, None) for y in (2010, 2024, 2026)), f"Strafford outside 2012-2022: {got}"
    assert PSO.at_large("Belknap", 2018) == (None, None), PSO.at_large("Belknap", 2018)

    def rows(race, mark):
        return sorted(((c["name"], c["party"], c["votes"], c[mark]) for c in race["candidates"]),
                      key=lambda c: (-c[2], c[0]))
    law = "county-commissioner|Strafford elects 3 at large, a number the file does not print: RSA 662:4"
    old = "county-commissioner|Strafford elects more than one at large and the file prints no number"
    said, held = [], 0
    for y in (2016, 2018, 2020, 2022, 2024, 2026):
        path = PSO.out_path(y)
        if not path.is_file():
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        held += 1
        notes = doc.get("_notes") or []
        mine = {k: r for k, r in doc["races"].items() if k.startswith("county-commissioner|Strafford")}
        if y >= 2024:
            assert sorted(mine) == [f"county-commissioner|Strafford|{d}" for d in (1, 2, 3)] and all(
                r["seats"] == 1 for r in mine.values()), f"{y}'s Strafford commissioners: {sorted(mine)}"
            continue
        race = doc["races"].get("county-commissioner|Strafford")
        assert race is not None and sorted(mine) == ["county-commissioner|Strafford"], (
            f"{y}: Strafford's commissioners at large are not one race: {sorted(mine)}")
        assert race["seats"] == 3 and rows(race, "elected") == _AT_LARGE_GENERAL[y], (
            f"{y}'s Strafford commissioners at large: seats {race['seats']}, {rows(race, 'elected')}")
        assert sum(law in n for n in notes) == 1 and not any(old in n for n in notes), (
            f"{y}: the law is not said once in place of the note of no number: "
            f"{[n for n in notes if 'Strafford elects' in n]}")
        said.append(f"{y} " + ", ".join(n for n, _p, _v, e in _AT_LARGE_GENERAL[y] if e))
    for (y, party), want in _AT_LARGE_PRIMARY.items():
        path = PR.out_path(y)
        if not path.is_file():
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        race = doc["races"].get(f"{party}|county-commissioner|Strafford")
        assert race is not None and race["seats"] == 3 and rows(race, "nominated") == want, (
            f"{y}'s {party} primary for Strafford's commissioners: {race and (race['seats'], rows(race, 'nominated'))}")
        assert race.get("open") == (3 if (y, party) == (2018, "L") else None), (
            f"{y} {party}: places left open {race.get('open')}")
        word = {"D": "democratic", "R": "republican", "L": "libertarian"}[party]
        notes = doc.get("_notes") or []
        assert any(n.startswith(f"{y}-sp-strafford-county-{word}") and law in n for n in notes) and not any(
            old in n for n in notes), f"{y} {party}: the law is not said, or the note of no number is still there"
        held += 1
    assert held, "no committed results or primaries to hold"
    return "ok", ("Strafford three at large with the law's words in 2012-2022 and none in 2010, 2024 or "
                  "2026 or for Belknap; elected on file: " + "; ".join(said)
                  + "; the primaries' nominees of 2018, 2020 and 2022 as the count gives three places, "
                    "the Libertarians' three left open in 2018; the law said in place of no number")


def _act_text(path):
    """A saved act's words (legislation/<year>/<bill>.html): its styles and tags out, entities
    read, every run of white space one space."""
    import html as _html
    t = Path(path).read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"(?s)<style.*?</style>", " ", t)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", t)))


@check("data", "other offices' results: the law AT_LARGE gives Strafford's commissioners their three "
               "seats by is what the General Court's saved acts print, word for word",
       needs=("parse_sos_offices",))
def _offices_at_large_law(PSO):
    """parse_sos_offices.AT_LARGE quotes the acts that give Strafford's commissioners at large
    three seats: RSA 662:4 as Laws of 2012, 17:1 (HB 1717) and Laws of 2022, 4:1 (HB 54)
    reenacted it, and Laws of 2023, 177 (HB 75), which struck it and drew districts for the
    2024 general election. Each act's final version is saved under legislation/<year>/ (in the
    kit, not in git: src/fetch/gc_web/fetch_legislation.py fetched them); every phrase the
    table quotes from it is in it, its chapter and its effective day included, and the
    words the law note says are in the 2012 and 2022 acts."""
    pages = {p: words for law in PSO.AT_LARGE.values() for p, words in law["pages"].items()}
    gone = [p for p in pages if not (_paths.ROOT / p).is_file()]
    if gone:
        return "skip", f"not here: {', '.join(gone)} (the General Court's saved acts, in the kit, not in git)"
    missing, n = [], 0
    for p, words in pages.items():
        text = _act_text(_paths.ROOT / p)
        for w in words:
            n += 1
            if w not in text:
                missing.append(f"{p}: {w!r}")
    assert not missing, "the saved acts do not print: " + "; ".join(missing)
    quoted = re.search(r'"([^"]+)"', PSO.AT_LARGE["Strafford"]["law"]).group(1)
    assert all(quoted in _act_text(_paths.ROOT / p) for p in ("legislation/2012/HB1717.html",
                                                            "legislation/2022/HB0054.html")), (
        f"the law note's words {quoted!r} are not in both reenactments")
    return "ok", (f"{n} phrases in {len(pages)} saved acts, each printed there: chapter 17 of 2012 and chapter 4 "
                  "of 2022 reenacting RSA 662:4's \"Except for Strafford county where 3 county commissioners shall "
                  "be elected at large\", and chapter 177 of 2023 striking it for 2024")


@check("data", "other offices' results: collected/election_offices_<year>.json is what the saved "
               "files say, and collected/election_offices_tieout.json is what it ties out to -- "
               "every disagreement the files have with themselves recorded, none corrected",
       needs=("parse_sos_offices",))
def _offices_read_again(PSO):
    """The committed files, tied out again from what they hold, give what
    the tie-out file records, so a file edited by hand or a disagreement that
    appears or goes is a change to read, not a silent one. And where every
    file a year's _source names is on disk, reading them again writes the
    same document (the registry of downloads' page and day aside: it is on
    the person's computer, not in a checkout)."""
    recorded = json.loads(PSO.TIEOUT.read_text(encoding="utf-8"))
    lines, again = [], []
    for y in PSO.YEARS:
        path = PSO.out_path(y)
        assert path.is_file(), f"not committed: {path.as_posix()}"
        doc = json.loads(path.read_text(encoding="utf-8"))
        assert PSO.tie_out(doc) == recorded.get(str(y)), (
            f"{y}: {path.as_posix()} ties out to something other than "
            f"{PSO.TIEOUT.as_posix()} records")
        for key, race in doc["races"].items():
            won = sum(c["elected"] is True for c in race["candidates"])
            assert race["seats"] is None or won == race["seats"] or any(
                c["elected"] is None for c in race["candidates"]), (
                f"{y} {key}: {won} elected for {race['seats']} seat(s)")
        lines.append(f"{y}: {len(doc['races'])} races, "
                     f"{len(recorded[str(y)]['disagreements'])} disagreement(s)")
        if all(Path(s["file"]).is_file() for s in doc["_source"]):
            try:
                now = PSO.plain(PSO.read_year(".", y))
            except PSO.PSR.Unreadable as e:
                return "skip", str(e)
            assert PSO.same_but_days(now, doc), (
                f"{y}: {path.as_posix()} is not what the saved files say: run "
                "python3 src/parse/parse_sos_offices.py --all --check")
            again.append(y)
    return "ok", ("; ".join(lines) + ("; read again from the saved files: "
                                      + ", ".join(map(str, again)) if again else
                                      "; the saved files are not here, so only the committed "
                                      "files were tied out"))


@check("files", "other offices' results: one page step reads collected/election_offices_*.json "
                "-- a town page's Elections tab (town_elections.py) -- and nothing else reads them "
                "or the reader that writes them; the reader's own words say what reads the file",
       needs=("parse_sos_offices",))
def _offices_read_by_town_tab_only(PSO):
    """The model's step 6 was readers only (reports/refactor/design-model-
    2026-11-16.md, section 3): the pages come later, each its own change. The
    first is a town page's Elections tab (the owner, 19 November 2026), which
    reads the files and never the reader. Read off every code file of the
    code folders and the site's scripts, the suite aside: no Python file but
    town_elections.py names the files in a string, none imports
    parse_sos_offices, and no script names them; the reader's own files are
    the only others that do. And the reader's _about, which every file
    carries, no longer says nothing reads it. The State Primary's reader of the same offices
    (parse_sos_primary_offices) reads with its rules, a reader too, and no
    page: _primaries_read_by_nothing holds that nothing reads it."""
    import ast
    own = {Path(PSO.__file__).resolve(),
           (_paths.ROOT / "src" / "parse" / "parse_sos_primary_offices.py").resolve()}
    # The model's step 7 (21 November 2026): the office holders' person's run reads the
    # Governor's, the Council's and the delegation's winners from the files, and no page reads
    # what it writes (_office_holders_file holds its rows to them).
    own.add((_paths.ROOT / "src" / "parse" / "build_office_holders.py").resolve())
    tab = (_paths.ROOT / "src" / "pages" / "town_elections.py").resolve()
    hits, tab_reads = [], False
    for f in _paths.code_files("*.py"):
        # Resolved once a file: resolving it again for every node of its tree
        # was 1.4 million calls to Windows and nearly all of a four-minute check.
        where = f.resolve()
        if _in_suite(f) or where in own:
            continue
        is_tab = where == tab
        for n in ast.walk(_parsed(f)):
            if is_tab and isinstance(n, ast.Constant) and isinstance(n.value, str):
                # The tab's own words and its file name, OFFICES; the name is how it reads them.
                tab_reads = tab_reads or n.value.startswith("election_offices_")
                continue
            if isinstance(n, ast.Import) and any(a.name == "parse_sos_offices" for a in n.names):
                hits.append(f"{f.name}:{n.lineno} imports parse_sos_offices")
            elif isinstance(n, ast.ImportFrom) and n.module == "parse_sos_offices":
                hits.append(f"{f.name}:{n.lineno} imports from parse_sos_offices")
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and (
                    "election_offices" in n.value or "parse_sos_offices" in n.value):
                hits.append(f"{f.name}:{n.lineno} names {n.value[:60]!r}")
    # versions.json is the stamps' list, written by inventory.py and ignored by git.
    scripts = [f for pat in ("*.js", "*.json", "*.yml") for f in _paths.code_files(pat)
               if f.name != "versions.json"]
    for f in scripts:
        text = _source(f, errors="replace")
        if "election_offices" in text or "parse_sos_offices" in text:
            hits.append(f"{f.name} names them")
    assert not hits, "something reads the other offices' results: " + "; ".join(hits[:8])
    assert tab_reads, "town_elections.py no longer names collected/election_offices_*: say what reads them"
    assert "Nothing on the site reads this file yet" not in _source(Path(PSO.__file__)), "parse_sos_offices.py's _about still says nothing on the site reads the file"
    return "ok", (f"no code file but the reader and town_elections.py names collected/election_offices_* "
                  f"and none imports parse_sos_offices ({len(scripts)} scripts and every Python file "
                  "read); the reader's _about names what reads the file")


@check("build", "State Primary results: the House and Senate reader reads each party's primary as its "
                "own race -- an empty cell under a candidate is none, a Totals row's empty cell no "
                "figure, the nominees the most votes as many as the seats, a tie or what the unnamed "
                "write-ins could take left unsettled -- holds each race to the year's general "
                "election, and lists a file it cannot read instead of guessing",
       needs=("parse_sos_primary_results",))
def _primary_reader_reads(P):
    """parse_sos_primary_results (19 November 2026: every official's whole
    election record, primaries included) on a fixture of two parties' House
    files, one refused, and a 2018-style Senate sheet read alone."""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return "skip", "openpyxl is not installed"
    import datetime
    PSR = P.PSR
    # The rule, alone: the most votes as many as the seats, none with no votes,
    # a tie for the last place null, and a nominee the unnamed write-ins could
    # displace null.
    marks = [c["nominated"] for c in P.nominate(
        [{"name": "a", "votes": 9}, {"name": "b", "votes": 5}, {"name": "c", "votes": 5},
         {"name": "d", "votes": 0}], 2, "x", 0)]
    assert marks == [True, None, None, False], f"a tie for the last of two places: {marks}"
    marks = [c["nominated"] for c in P.nominate(
        [{"name": "a", "votes": 9}, {"name": "b", "votes": 4}], 2, "x", 3)]
    assert marks == [True, True], f"3 unnamed votes cannot displace 4 or 9: {marks}"
    marks = [c["nominated"] for c in P.nominate(
        [{"name": "a", "votes": 9}, {"name": "b", "votes": 4}], 2, "x", 8)]
    assert marks == [True, None], f"8 unnamed votes could take the place 4 holds, not 9's: {marks}"
    marks = [c["nominated"] for c in P.nominate([{"name": "a", "votes": 4}], 1, "x", 4)]
    assert marks == [None], f"4 unnamed votes could displace a nominee of 4: {marks}"
    root = Path(tempfile.mkdtemp(prefix="gr-sos-primary-"))
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        (root / "collected").mkdir()
        (root / "collected" / "election_2024.json").write_text(json.dumps({"races": {
            "H|Belknap|1": {"seats": 1, "floterial": False, "towns": ["Alpha", "Beta"]},
            "H|Belknap|2": {"seats": 2, "floterial": True, "towns": ["Gamma"]}}}), encoding="utf-8")
        day = datetime.date(2024, 9, 10)

        def book(name, county_line, rows, title="State of New Hampshire - 2024 Primary Election"):
            _legacy_book(d / name, [[title], [county_line], [day], *rows])
        book("2024-sp-house-belknap-democratic.xlsx",
             "State Representatives - BELKNAP County - Democratic", [
                 ["District No. 1 (1)", "Ann Ash, d", "Bo Birch, d", "Cy Cole, r", "Write-Ins",
                  "Overvotes", "Undervotes"],
                 ["Alpha", 100, 90, None, 1, 0, 5], ["Betta", 50, 40, 2, 0, 0, 3],
                 ["Totals", 150, 130, None, 1, 0, 8],
                 ["District No. 2 (2)", "Di Dunn, d", "Ed Eve, r", "WRITE-IN Flo Fay", "Write-Ins",
                  "Overvotes", "Undervotes"],
                 ["Gamma", 40, 30, 30, 3, 0, 1]])
        book("2024-sp-house-belknap-republican_1.xlsx",
             "State Representatives - BELKNAP County - Republican", [
                 ["District No. 1 (1)", "Ann Ash, d", "Gil Gray, r", "Write-Ins", "Overvotes",
                  "Undervotes"],
                 ["Alpha", 2, None, 5, 0, 1], ["Beta", None, None, 0, 0, 1],
                 ["Totals", 2, None, 5, 0, 2],
                 ["District No. 2 (2)", "Ed Eve, r", "Write-Ins", "Overvotes", "Undervotes"],
                 ["Gamma", None, 4, 0, 1]])
        # An earlier upload of the same name, replaced by the later (_1).
        shutil.copy(d / "2024-sp-house-belknap-republican_1.xlsx",
                    d / "2024-sp-house-belknap-republican_0.xlsx")
        book("2024-sp-house-carroll-democratic.xlsx",
             "State Representatives - CARROLL County - Democratic",
             [["District No. 1 (1)", "Hy Hale, d"], ["Delta", 3]],
             title="State of New Hampshire - 2024 General Election")
        doc = P.read_year(root, 2024)
        races = doc["races"]
        assert sorted(races) == ["D|H|Belknap|1", "D|H|Belknap|2", "R|H|Belknap|1",
                                 "R|H|Belknap|2"], f"races: {sorted(races)}"

        def got(k):
            return [(c["name"], c["party"], c["votes"], c["nominated"]) for c in races[k]["candidates"]]
        d1 = races["D|H|Belknap|1"]
        assert d1["towns"] == ["Alpha", "Beta"] and d1["party"] == "d", f"D 1's towns: {d1}"
        assert got("D|H|Belknap|1") == [("Ann Ash", "d", 150, True), ("Bo Birch", "d", 130, False),
                                        ("Cy Cole", "r", 2, False)], f"D 1: {got('D|H|Belknap|1')}"
        assert d1["printed_totals"] == 5, (
            f"the Totals row held {d1['printed_totals']} figures, not the five it prints")
        assert got("D|H|Belknap|2") == [("Di Dunn", "d", 40, True), ("Ed Eve", "r", 30, None),
                                        ("Flo Fay", "", 30, None)], f"D 2: {got('D|H|Belknap|2')}"
        assert races["D|H|Belknap|2"]["floterial"] is True, "the general's floterial was not written"
        assert got("R|H|Belknap|1") == [("Ann Ash", "d", 2, None), ("Gil Gray", "r", 0, False)], (
            f"R 1: five unnamed write-ins could have outpolled Ash's two: {got('R|H|Belknap|1')}")
        r2 = races["R|H|Belknap|2"]
        assert r2.get("open") == 2 and got("R|H|Belknap|2") == [("Ed Eve", "r", 0, False)], f"R 2: {r2}"
        notes = doc["_notes"]
        for words in ("'Betta', read as Beta", "empty cell(s) under a candidate, read as none",
                      "replaces 2024-sp-house-belknap-republican_0.xlsx",
                      "whether one of them was nominated is not in the file"):
            assert any(words in n for n in notes), f"not said: {words!r}"
        assert [r["file"] for r in doc["_refused"]] == ["2024-sp-house-carroll-democratic.xlsx"], (
            f"the general's title in a primary file was not refused and listed: {doc.get('_refused')}")
        assert [s["file"] for s in doc["_source"]] == [
            "records/sources/2024-sp-house-belknap-democratic.xlsx",
            "records/sources/2024-sp-house-belknap-republican_1.xlsx"], f"sources: {doc['_source']}"
        assert json.loads(P.dumps(doc))["races"] == races, "dumps did not go round"
        # A race the general election does not hold as the primary has it is refused alone.
        (root / "collected" / "election_2024.json").write_text(json.dumps({"races": {
            "H|Belknap|1": {"seats": 2, "floterial": False, "towns": ["Alpha", "Beta"]},
            "H|Belknap|2": {"seats": 2, "floterial": True, "towns": ["Gamma"]}}}), encoding="utf-8")
        again = P.read_year(root, 2024)
        assert sorted(again["races"]) == ["D|H|Belknap|2", "R|H|Belknap|2"] and sorted(
            r.get("race") for r in again["_refused"] if r.get("race")) == [
            "D|H|Belknap|1", "R|H|Belknap|1"], f"seats unlike the general's: {again.get('_refused')}"
        # A Senate sheet of 2018: a title one letter off, a minus sign for none,
        # and the places nobody voted in named in a note under the Totals.
        _legacy_book(d / "senate.xlsx", [
            ["New Hampshire Primary Election - September 11, 2018"],
            ["State Sente District No. 1 - Democratic"],
            [None, "Ash, d", "Bly, r", "Scatter"], ["Alpha", 10, "−", 1], ["Totals", 10, "−", 1],
            [], ["No votes cast: Beta; Gamma,"], ["Delta"]])
        said = []
        s = P.read_senate(d / "senate.xlsx", P.Primary(2018, "democratic"), True, (1, 1), said)
        assert s[1]["towns"] == ["Alpha"] and s[1]["no_votes"] == ["Beta", "Gamma", "Delta"], (
            f"the note's places: {s[1].get('no_votes')}")
        assert [(c["name"], c["votes"], c["nominated"]) for c in s[1]["candidates"]] == [
            ("Ash", 10, True), ("Bly", 0, False)], f"the Senate count: {s[1]['candidates']}"
        assert any("one letter off" in n for n in said), f"the mistyped title was not said: {said}"
        try:
            P.read_senate(d / "senate.xlsx", P.Primary(2018, "republican"), True, (1, 1), [])
            raise AssertionError("a Democratic district read as the Republican primary's")
        except PSR.Refused as e:
            assert "another party's primary" in str(e), f"refused, but not for the party: {e}"
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("an empty cell none and a Totals' empty cell no figure; nominees, a tie and what the "
                  "unnamed write-ins could take; the general's towns, seats and floterial; a later "
                  "upload, a refused file listed, a race refused alone; a 2018 Senate sheet's note of "
                  "places and its mistyped title")


@check("build", "State Primary results: every race of 2016-2022, the Senate's as the House's, is marked as "
                "printing surnames, as its files do, and a member's Elections tab places a senator's primary "
                "of those years by the surname rule; no race of 2024 on is so marked",
       needs=("parse_sos_primary_results", "build_member_elections"))
def _primary_senate_surnames(P, BMEL):
    """Found on 25 November 2026: the Senate's primary files of 2016-2022 print a surname for each
    candidate ("Watters, d"), as the House's do, but the reader marked only House races "surnames"
    -- the general's Senate files of those years print whole names -- so the tab's certain rule
    asked a whole name of "Watters" and placed nobody: 78 of the tab's boxes said a senator's
    primary was on file and not certainly them. race_record now marks every race of a year to
    2022. Held: a 2018 Senate sheet as the files print it, read by the reader's read_senate, its
    race marked by race_record for 2016-2022 and not for 2024 or 2026; on a made-up court, a
    senator who held Senate 4 is placed on a 2018 Senate primary
    printing "Watters" once it is marked, and on nobody's tab without the mark; and, where the
    committed files are here, every race of collected/primary_2016 to 2022.json is marked and none
    of 2024 or 2026 (re-read from the saved files on 25 November 2026: 168 Senate races newly
    marked and nothing else moved; on the tabs 88 Senate primaries placed, 74 of them in the
    place of the 78 boxes, and no other row changed)."""
    # A 2018 Senate sheet as the files print it, read by the reader's own Senate reader, and
    # its race written by race_record: marked; the same race of 2024 is not.
    root = Path(tempfile.mkdtemp(prefix="gr-sen-surnames-"))
    try:
        _legacy_book(root / "senate.xlsx", [
            ["New Hampshire Primary Election - September 11, 2018"], ["State Senate District No. 4 - Democratic"],
            [None, "Watters, d", "Casey, r", "Scatter"], ["Alpha", 5466, 8, 3], ["Totals", 5466, 8, 3]])
        got = P.read_senate(root / "senate.xlsx", P.Primary(2018, "democratic"), True, (4, 4), [])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    rec = got[4]
    assert [c["name"] for c in rec["candidates"]] == ["Watters", "Casey"], f"the sheet's names: {rec['candidates']}"
    marks = {y: P.race_record("democratic", rec, 1, False, ["Alpha"], y <= P.PSR.LEGACY_UNTIL).get("surnames")
             for y in (2016, 2018, 2022, 2024, 2026)}
    assert marks == {2016: True, 2018: True, 2022: True, 2024: None, 2026: None}, (
        f"a Senate race's surname mark by year: {marks}")
    # A senator's 2018 primary on the tab, marked and not.
    sitting = [dict(_mel_member("4301", "Watters", "David", "S", "Strafford", "4"), party="D")]
    roster = BMEL.Roster(sitting, [], ["2019-2020", "2017-2018"])
    race = {"party": "d", "seats": 1, "floterial": False, "towns": ["Alpha"], "scatter": 0, "surnames": True,
            "candidates": [{"name": "Watters", "party": "d", "votes": 5466, "write_in": False, "nominated": True},
                           {"name": "Casey", "party": "r", "votes": 8, "write_in": False, "nominated": False}]}
    doc = {"election": "2018-09-11", "general": "2018-11-06", "races": {"D|S|4": race}}
    rows, _rep = BMEL.primary_rows("2018-09-11", doc, roster)
    bare = {"election": "2018-09-11", "general": "2018-11-06",
            "races": {"D|S|4": {k: v for k, v in race.items() if k != "surnames"}}}
    rows0, _rep0 = BMEL.primary_rows("2018-09-11", bare, roster)
    assert [(r["k"], r["r"], r["v"]) for r in rows.get("4301", [])] == [("S|4", "most", 5466)] and not rows0, (
        f"the senator's marked primary: {dict(rows)}; unmarked: {dict(rows0)}")
    files = {y: Path(f"collected/primary_{y}.json") for y in (2016, 2018, 2020, 2022, 2024, 2026)}
    if not all(p.is_file() for p in files.values()):
        return "ok", "the mark and the tab held on made-up races; the committed primary files are not here"
    counts = {}
    for y, p in files.items():
        races = json.loads(p.read_text(encoding="utf-8"))["races"]
        sl = [k for k in races if k.split("|")[1] in ("S", "H")]
        marked = [k for k in sl if races[k].get("surnames")]
        assert (marked == sl) if y <= 2022 else not marked, (
            f"{y}: {len(marked)} of {len(sl)} House and Senate races marked surnames")
        counts[y] = sum(1 for k in marked if "|S|" in k)
    return "ok", ("race_record marks every race to 2022 and none after; a senator's 2018 primary placed by the "
                  "surname rule once marked and on nobody's tab without; Senate races marked on file: "
                  + ", ".join(f"{y} {n}" for y, n in counts.items() if y <= 2022))


@check("build", "State Primary results: a primary's day is the one RSA 653:8 in force on it gives -- the "
                "second Tuesday of September for 2016-2026, 13 June 2028 by 2026, 44:1 -- from "
                "src/lib/election_law.py, which the reader imports with no page module, and an odd "
                "year is refused",
       needs=("parse_sos_primary_results",))
def _primary_day_by_law(P):
    """Found on 19 November 2026: Primary hard-coded the second Tuesday of September, which
    would have dated a 2028 primary file (June, by RSA 653:8 as 2026, 44:1 amends it from 1
    January 2028) three months late. It takes the day from election_law.state_primary, the
    rule key_dates and a member's upcoming elections take. Held in a folder with no statute
    table (the law's own copy) and, where db/NH_RSA.psv is on this disk, in this one: every
    year 2016-2026 its file holds is the day it always was, 2028 is 13 June, 2027 is
    refused; and neither the reader nor election_law imports key_dates or i18n (src/parse/
    importing a page module)."""
    import ast
    import datetime
    want = {2016: datetime.date(2016, 9, 13), 2018: datetime.date(2018, 9, 11),
            2020: datetime.date(2020, 9, 8), 2022: datetime.date(2022, 9, 13),
            2024: datetime.date(2024, 9, 10), 2026: datetime.date(2026, 9, 8),
            2028: datetime.date(2028, 6, 13)}
    here, said = os.getcwd(), []
    try:
        with tempfile.TemporaryDirectory() as bare:
            for where in (bare, here):
                if where == here and not (Path(here) / "db" / "NH_RSA.psv").is_file():
                    continue
                os.chdir(where)
                try:
                    got = {y: datetime.date(*P.Primary(y, "democratic").timetuple()[:3]) for y in want}
                    p = P.Primary(2028, "republican")
                    try:
                        P.Primary(2027, "democratic")
                        odd = None
                    except P.Refused as e:
                        odd = str(e)
                finally:
                    # Out of the folder before it goes: Windows keeps a folder that is in use.
                    os.chdir(here)
                assert got == want, f"the primaries' days ({'no table' if where == bare else 'db/NH_RSA.psv'}): {got}"
                assert (p.party, p.contest, p.isoformat()) == ("republican", "primary-r", "2028-06-13"), (
                    f"the 2028 Republican primary: {(p.party, p.contest, p.isoformat())}")
                assert odd is not None, "an odd year was given a state primary"
                assert "653:8" in odd, f"refused, but not for the law: {odd}"
                said.append("no table" if where == bare else "db/NH_RSA.psv")
    finally:
        os.chdir(here)
    for f in (Path(P.__file__), Path(P.EL.__file__)):
        mods = {a.name for n in ast.walk(_parsed(f)) if isinstance(n, ast.Import) for a in n.names} | {
            n.module for n in ast.walk(_parsed(f)) if isinstance(n, ast.ImportFrom)}
        assert not mods & {"key_dates", "i18n"}, f"{f.name} imports a page module: {sorted(mods & {'key_dates', 'i18n'})}"
    return "ok", ("2016-2026 each its second Tuesday of September and 2028 on 13 June, 2027 refused, by "
                  + " and by ".join(said) + "; the reader takes the rule from src/lib/election_law.py, "
                  "importing no page module")


# ---- special elections (the owner's "Yes to all 9" of 19 November 2026) ----------------------
# Made-up pages in each wording the Secretary of State's nineteen pages print, every name and
# every address made up ("1 Example St", ZIP 00000): the real pages print candidates' home
# addresses and are never copied here.
_SP_HEAD = ("Address: https://example.org/special/{n}\nRead: 2026-11-19, made up for a check\n---\n")
_SP_PAGES = {
    # 2019: "Primary Total", "(Election - 880 WINNER)", the sworn-in sentence on the line.
    "2019-10-08-rockingham-9.txt": """State Representative - Rockingham County District No. 9
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Rockingham County District No. 9 (Alphatown)

Primary:  August 20, 2019

Special Election:  October 8, 2019  (If only one person files, the special election will be held on August 20, 2019)

Filings:

Republican - Cy Able, Alphatown (PO Box 1)  00000 (Republican Primary Total 79)

Republican - Al Baker, Alphatown (1 Example St) 00000 (Republican Primary Total 312 - WINNER)  (Election - 880 WINNER) Representative-elect Baker was sworn into office by the Governor and Executive Council on Wednesday, October 23, 2019.

Democratic - Di Cole, Alphatown (1 Example St)  00000 (Democratic Primary Total 138 WINNER) (Election - 806)

ALSO see reports filed on the on-line campaign finance system
""",
    # 2020: "WON PRIMARY" outside the brackets, a party's next candidate on an unmarked line.
    "2020-03-10-merrimack-24.txt": """State Representative - Merrimack District 24 (Betaville)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Merrimack County District No. 24 (Betaville)

Primary:  January 21, 2020

Special Election:  March 10, 2020 Deadline to request a recount is March 11, 2020)

Filings:

Republican - Ed Dunn, Betaville (1 Example St) 00000 (primary vote 341) WON PRIMARY (election vote-961)

                     Fay Earl, Betaville (1 Example St) 00000 (primary vote - 115)

Democratic - Gus Fox, Betaville (1 Example St) 00000 (primary vote - 66) WON PRIMARY (election vote - 1000) WON ELECTION   Representative-elect Fox was sworn into office by the Governor and Executive Council on June 10, 2020

ALSO see reports
""",
    # 2021: no primary; "(WINNER - Election Result 2,531)"; declarations of intent with and
    # without votes.
    "2021-04-13-hillsborough-21.txt": """Hillsborough County District 21 (Gammaburg) (1)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Hillsborough County District No. 21 (Gammaburg)

Special Election: April 13, 2021

FILINGS:

Republican - Hal Gray, Gammaburg (1 Example St) 00000 (WINNER - Election Result 2,531)(Sworn into office by the Governor and Executive Council on April 21, 2021)

Democrat - Ida E.N. Hunt, Gammaburg (1 Example St) 00000 (Election Result 2,144)

Declaration of Intent - Jo Irwin, Gammaburg (1 Example St) 00000

Declaration of Intent - Kit Jones, Gammaburg (1 Example St) 00000 (Election Result 104)

Reporting Requirements: none here
""",
    # 2021: "(Primary 210 votes) (General 1393 votes)"; the sworn-in sentence above the filings.
    "2021-06-08-merrimack-23.txt": """Merrimack County District No. 23 (Deltaford)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Merrimack County District No. 23 (Deltaford)

Primary Election:  The primary election will be held on April 20, 2021.

Special Election: The special election will be held on June 8, 2021.

Rep-elect Lu Moss was sworn into office by the Governor and Executive Council on June 16, 2021.

FILINGS:

Republican - Ned Kerr, Deltaford(1 Example St) 00000 (Primary 210 votes) (General 1393 votes)

Republican - Oz Lamb, Deltaford(1 Example St) 00000  (Primary 74 votes)

Democrat - Lu Moss, Deltaford(1 Example St) 00000 (Primary 350 votes - WINNER)  (General 1912 votes - WINNER)

Reporting Requirements: none here
""",
    # 2021: a dash for the party's next candidate; counts naming no stage.
    "2021-12-07-rockingham-6.txt": """Rockingham County District 6 (Epsilon)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Rockingham County District 6 (Epsilon).

Primary Election: October 19, 2021

Special Election: December 7, 2021

Filings:

Republican - Pat Nash, Epsilon (1 Example St) 00000     (41 votes)

                        - Quin Ott, Epsilon (1 Example St) 00000     (1281 votes - WON PRIMARY)         (2190 votes - WON ELECTION)

Rep. elect Ott was sworn into office by the Governor and Executive Council on December 22, 2021

Democratic - Rae Pike, Epsilon (1 Example St) 00000   (212 votes - WON PRIMARY)(1538 - Election)
""",
    # 2023: a tie's re-run under a House resolution; no primary; the sworn-in day on its own line.
    "2023-02-21-strafford-8.txt": """Strafford County District 8 (Zeta Ward 4) (February 21, 2023)
SPECIAL ELECTION for State Representative from Strafford County District 8 (Zeta Ward 4)

Special Election: February 21, 2023

House Resolution 6

Candidates:

       Republican: Sam Quay, Zeta (1 Example St) 00000  (Election Results 451)

       Democratic: Tom Reed, Zeta (1 Example St) 00000  (Election Results 568 - WINNER)

                            (Sworn into office by the Governor and Executive Council on March 8, 2023)

Sample Ballot
""",
    # 2023: an uncontested special, no primary.
    "2023-08-22-grafton-16.txt": """Grafton County District 16 (Etaville) (August 22, 2023)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Grafton County District 16 (Etaville).

Special Election: August 22, 2023

Candidates:

      Democratic: Uma Shaw, Etaville (PO Box 1) 00000  (General Election votes 495 - WINNER)

Representative elect Shaw was sworn into office by the Governor and Executive Council on September 6, 2023.

Reporting Requirements: none here
""",
    # 2023: party headings; "(245 votes - Primary WINNER)"; a count alone on the next line.
    "2023-09-19-rockingham-1.txt": """Rockingham County Dist. 1 (Theta & Iota) (Sept. 19, 2023)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Rockingham County District 1 (Theta and Iota).

Primary Election: August 1, 2023

Special Election: September 19, 2023

Filings:

  Democratic:

Val Tate, Theta (1 Example St) 00000 (245 votes - Primary WINNER)

                                                                     (General Election votes 1571 - WINNER)

  Republican:

Wes Upton, Iota (1 Example St) 00000 (230 votes - Primary WINNER) (General Election votes 1240)
Xia Vale, Theta (1 Example St) 00000 (184 votes - Primary)

Representative elect Tate was sworn into office by the Governor and Executive Council on October 4, 2023.

Reporting Requirements: none here
""",
    # 2025: a recount.
    "2025-11-04-coos-5.txt": """Coos County District 5 (November 4, 2025)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Coos County District 5 (Kappa)

Primary Election: September 16, 2025

Special Election: November 4, 2025

Filings:

      Democratic:

Yan West, Kappa (1 Example St) 00000   (Primary Votes - 188 WINNER) (General Votes - 864) (Recount Votes - 873)

     Republican:

Zed Xu, Kappa (1 Example St) 00000  (Primary Votes - 10)
Abe D. York, Kappa (1 Example St) 00000   (Primary Votes - 157 WINNER) (General Votes - 878 WINNER) (Recount Votes - 878)

Representative elect York was sworn into office by the Governor and Executive Council on December 3, 2025.

Reporting Requirements: none here

RECOUNT - Monday November 10, 2025

RECOUNT - NO CHANGE IN WINNER
""",
    # 2026: "(Primary Votes - 615 WINNER) (General votes - 2207 WINNER)"; a write-in wins a primary.
    "2026-03-10-carroll-7.txt": """Carroll County District 7 (March 10, 2026)
The Governor and Executive Council approved the Precept to hold a SPECIAL ELECTION for State Representative from Carroll County District 7 (Lambda, Mu)

Primary Election: January 20, 2026

Special Election: March 10, 2026

Filings:

      Democratic:

Bea Zane, Lambda (1 Example St) 00000 (Primary Votes - 615 WINNER) (General votes - 2207 WINNER)

     Republican:

Cal Adams Jr., Ctr. Mu (1 Example St) 00000 (Primary Votes - 223)
Write-In Dee Bloom, Lambda (1 Example St) 00000 (Primary Votes - 771 WINNER) (General votes - 2042)

Representative elect Zane was sworn into office by the Governor and Executive Council on March 25, 2026.

Reporting Requirements: none here
""",
}


def _sp_world(root, pages=None, tamper=None):
    """A folder of saved pages with its manifest, and a collected/ of made-up general results
    holding each page's district (Strafford 8 of 2022 tied), under `root`. `tamper` changes a
    page's bytes after its sha256 is taken."""
    import hashlib
    src, col = Path(root) / "specials", Path(root) / "collected"
    src.mkdir()
    col.mkdir()
    entries = []
    for i, (name, body) in enumerate(sorted((pages or _SP_PAGES).items())):
        raw = (_SP_HEAD.format(n=i) + body).encode("utf-8")
        entries.append({"file": name, "address": f"https://example.org/special/{i}", "read": "2026-11-19",
                        "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "ends_whole": True})
        if tamper and name in tamper:
            raw = tamper[name](raw)
        (src / name).write_bytes(raw)
    (src / "_manifest.json").write_text(json.dumps({"pages": entries}), encoding="utf-8")
    cand = lambda n, v, e: {"name": n, "party": "r", "votes": v, "write_in": False, "elected": e}  # noqa: E731
    race = lambda *c, fl=False: {"seats": 1, "floterial": fl, "towns": ["Town"], "scatter": 0,  # noqa: E731
                                 "candidates": list(c) or [cand("X", 1, True)]}
    gens = {2018: ("2018-11-06", ["H|Rockingham|9", "H|Merrimack|24"]),
            2020: ("2020-11-03", ["H|Hillsborough|21", "H|Merrimack|23", "H|Rockingham|6"]),
            2022: ("2022-11-08", ["H|Grafton|16", "H|Rockingham|1"]),
            2024: ("2024-11-05", ["H|Coos|5", "H|Carroll|7"])}
    for y, (day, keys) in gens.items():
        races = {k: race() for k in keys}
        if y == 2022:
            races["H|Strafford|8"] = race(cand("Q", 970, None), cand("R", 970, None))
        (col / f"election_{y}.json").write_text(json.dumps({"election": day, "term": f"{y + 1}-{y + 2}",
                                                            "races": races}), encoding="utf-8")
    return src, col


@check("build", "special elections: the reader reads every wording the Secretary of State's pages print "
                "-- primary totals, WON PRIMARY, counts naming no stage, declarations of intent with and "
                "without votes, a page with no primary, an uncontested special, a recount, a write-in "
                "winning a primary, a tie's re-run under a House resolution -- into the model's shapes, "
                "with each district the right era's id and no address kept",
       needs=("parse_sos_specials", "entities"))
def _specials_reader_reads(P, EN):
    """The owner, 19 November 2026 ("Yes to all 9" of reports/money-specials-design/
    specials-and-upcoming.md, A2 and A5): src/parse/parse_sos_specials.py on ten made-up pages,
    one of each form the nineteen real pages take (_SP_PAGES), every name and address made up.
    Every page is read, each record holds its kind's shape, and what each says is held: the
    winners, the primaries "for" their special, the sworn-in day where given, the recount's
    count with the first beside it, the write-in, the declaration of intent with votes and no
    party and the one with none in the notes, the tie's cause, the 2012 lines for a term to
    2021-2022 and the 2022 lines after; and nothing of an address -- no street, box, ZIP code
    or town -- is in what it writes."""
    root = Path(tempfile.mkdtemp(prefix="gr-specials-"))
    try:
        src, col = _sp_world(root)
        doc = P.read_all(src, col)
        text = P.dumps(doc)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    assert not doc.get("_refused"), f"made-up pages of every wording were refused: {doc.get('_refused')}"
    c = {x["contest"]: x for x in doc["contest"]}
    v = {(x["contest"], x["printed"]): x for x in doc["candidacy"]}
    sp = sorted(k for k, x in c.items() if x["stage"] == "special")
    assert len(sp) == 10 and len(doc["_source"]) == 10, f"the specials read: {sp}"
    for kind in ("contest", "candidacy"):
        bad = [s for r in doc[kind] for s in EN.shape_problems(r, EN.SHAPES[kind], r[kind])]
        assert not bad, f"a {kind} breaks its shape: {bad[:2]}"

    def won(sid):
        return sorted((x["printed"], x["votes"]) for (k, _n), x in v.items() if k == sid and x.get("elected"))

    def prims(sid):
        return sorted((x["party"], [(y["printed"], y["votes"]) for (k, _n), y in v.items() if k == x["contest"]])
                      for x in c.values() if x.get("for") == sid)
    r9 = "2019-10-08.special.house.rockingham-9"
    assert (c[r9]["district"], c[r9]["term"], c[r9].get("takes_office"), won(r9)) == (
        "house:2012:rockingham-9", "2019-2020", "2019-10-23", [("Al Baker", 880)]), f"2019: {c[r9]}, {won(r9)}"
    assert prims(r9) == [("d", [("Di Cole", 138)]), ("r", [("Al Baker", 312), ("Cy Able", 79)])], prims(r9)
    assert all(c[k]["contest"].split(".")[1] == f"primary-{c[k]['party']}" for k in c if c[k].get("for")), (
        "a special's primary's id does not name its party")
    m24 = "2020-03-10.special.house.merrimack-24"
    assert won(m24) == [("Gus Fox", 1000)] and prims(m24)[1] == ("r", [("Ed Dunn", 341), ("Fay Earl", 115)]), (
        f"WON PRIMARY: {won(m24)}, {prims(m24)}")
    h21 = "2021-04-13.special.house.hillsborough-21"
    kit = v[(h21, "Kit Jones")]
    assert prims(h21) == [] and won(h21) == [("Hal Gray", 2531)] and "party" not in kit and kit["votes"] == 104 \
        and (h21, "Jo Irwin") not in v and any("Jo Irwin" in n for n in doc.get("_notes") or []), (
        f"no primary, and the declarations of intent: {kit}, {doc.get('_notes')}")
    m23 = "2021-06-08.special.house.merrimack-23"
    assert c[m23].get("takes_office") == "2021-06-16" and won(m23) == [("Lu Moss", 1912)], f"2021: {c[m23]}"
    r6 = "2021-12-07.special.house.rockingham-6"
    assert prims(r6) == [("d", [("Rae Pike", 212)]), ("r", [("Quin Ott", 1281), ("Pat Nash", 41)])] \
        and won(r6) == [("Quin Ott", 2190)], f"counts naming no stage: {prims(r6)}, {won(r6)}"
    s8 = "2023-02-21.special.house.strafford-8"
    assert c[s8].get("cause") == {"kind": "tie", "resolution": "House Resolution 6",
                                  "of": "2022-11-08.general.house.strafford-8"} \
        and c[s8]["district"] == "house:2022:strafford-8" and c[s8].get("takes_office") == "2023-03-08", (
        f"the tie's re-run: {c[s8]}")
    assert not [k for k in sp if k != s8 and c[k].get("cause")], "a special with no resolution was given a cause"
    g16 = "2023-08-22.special.house.grafton-16"
    assert [x for (k, _n), x in v.items() if k == g16] == [v[(g16, "Uma Shaw")]] and won(g16) == [("Uma Shaw", 495)], (
        "the uncontested special")
    r1 = "2023-09-19.special.house.rockingham-1"
    assert won(r1) == [("Val Tate", 1571)] and prims(r1)[1] == ("r", [("Wes Upton", 230), ("Xia Vale", 184)]), (
        f"party headings and a count on its own line: {won(r1)}, {prims(r1)}")
    c5 = "2025-11-04.special.house.coos-5"
    assert c[c5].get("recounted") == "2025-11-10" and (v[(c5, "Abe D. York")]["votes"], v[(c5, "Abe D. York")]["first_count"],
                                                        v[(c5, "Yan West")]["votes"], v[(c5, "Yan West")]["first_count"]) == (878, 878, 873, 864), (
        f"the recount: {c[c5]}")
    c7 = "2026-03-10.special.house.carroll-7"
    dee = v[("2026-01-20.primary-r.house.carroll-7", "Dee Bloom")]
    assert dee.get("write_in") is True and dee["votes"] == 771 and v[(c7, "Dee Bloom")].get("party") == "r" \
        and "write_in" not in v[(c7, "Dee Bloom")] and c[c7]["district"] == "house:2022:carroll-7", (
        f"the write-in who won a primary: {dee}")
    assert all(x["person"] is None for x in doc["candidacy"]), "the reader linked a person: the build's to do"
    for kept in ("Example", "PO Box", "00000", "Alphatown", "Betaville", "Ctr. Mu", "Kappa,"):
        assert kept not in text, f"an address or a town of residence is in what the reader writes: {kept!r}"
    return "ok", (f"10 made-up pages, one of each wording: {len(sp)} specials, "
                  f"{sum(1 for x in c.values() if x.get('for'))} primaries for them, "
                  f"{len(doc['candidacy'])} candidacies, every record its shape; the 2012 and 2022 lines, a "
                  "recount, a write-in, two declarations of intent, the tie's cause and no address kept")


@check("build", "special elections: a page the reader cannot read whole -- a bracket or a word it does not "
                "know, a WINNER without the most votes, a saved file whose sha256 is not its manifest's, a "
                "file the manifest does not name -- is refused alone and listed, and no refusal quotes a "
                "candidate's line",
       needs=("parse_sos_specials",))
def _specials_refuse(P):
    """A6 of the design: a special the reader cannot read whole is refused and names what to fix,
    and the others are read. Made up on _SP_PAGES: Merrimack 24 given a bracket of words no
    count uses, Merrimack 23 a WINNER with fewer votes, Rockingham 9's saved bytes changed after
    its sha256 was taken, and a page the manifest leaves out. The seven other pages are read; each
    refusal says why and none carries the page's address or town."""
    pages = dict(_SP_PAGES)
    pages["2020-03-10-merrimack-24.txt"] = pages["2020-03-10-merrimack-24.txt"].replace(
        "(primary vote - 115)", "(primary vote - 115) (see the attached list)")
    pages["2021-06-08-merrimack-23.txt"] = pages["2021-06-08-merrimack-23.txt"].replace(
        "(General 1393 votes)", "(General 2393 votes)")
    root = Path(tempfile.mkdtemp(prefix="gr-specials-"))
    try:
        src, col = _sp_world(root, pages, tamper={"2019-10-08-rockingham-9.txt": lambda b: b.replace(b"880", b"881")})
        (src / "2024-01-23-coos-1.txt").write_text(_SP_HEAD.format(n=99) + "nothing", encoding="utf-8")
        doc = P.read_all(src, col)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    why = {r["file"]: r["why"] for r in doc.get("_refused") or []}
    want = {"2020-03-10-merrimack-24.txt": "bracket", "2021-06-08-merrimack-23.txt": "does not have the most votes",
            "2019-10-08-rockingham-9.txt": "sha256", "2024-01-23-coos-1.txt": "not in the manifest"}
    for f, words in want.items():
        assert words in why.get(f, ""), f"{f} was not refused for {words!r}: {why.get(f)!r}"
    assert set(why) == set(want), f"refused besides: {sorted(set(why) - set(want))}"
    assert len([x for x in doc["contest"] if x["stage"] == "special"]) == 7, "the other pages were not read"
    for w in why.values():
        assert not re.search(r"Example|00000|Betaville|Deltaford|attached", w), f"a refusal quotes the page: {w!r}"
    return "ok", ("a bracket it does not know, a WINNER without the most votes, a changed file and one the "
                  "manifest leaves out each refused alone with why, the seven others read; no refusal quotes a line")


# What an address looks like in the specials file: a ZIP code of the state's (03xxx), a post office
# box, or a number and a street word.
_SP_ADDRESS = re.compile(r"\b03\d{3}\b|\bP\.?\s?O\.?\s+Box\b|\b\d+[A-Z]?\s+(?:[A-Z][\w.']*\s+){1,4}"
                         r"(?:St|Street|Rd|Road|Dr|Drive|Ln|Lane|Way|Ave|Avenue|Pl|Place|Tpke|Turnpike|Ct|"
                         r"Court|Cir|Circle|Hwy|Highway)\b\.?", re.I)


@check("files", "special elections: collected/specials.json, which is committed and which the build reads, "
                "holds no candidate's address -- no ZIP code, post office box or street -- and, where the "
                "saved pages are on this disk, none of the addresses they print",
       needs=("parse_sos_specials",))
def _specials_no_addresses(P):
    """The pages print each candidate's home address (the design, A2): the reader reads past them
    and the committed file must never carry one. A regex over the whole file for the forms an
    address takes (_SP_ADDRESS: a 03xxx ZIP code, a PO box, a number and a street word), and,
    where records/sources/specials/ is on this disk (the laptop; never a bare clone or the
    night), every first bracket of a candidate's line there and every ZIP code after it, looked
    for in the file. The pattern is shown to catch the made-up forms first."""
    for addr in ("PO Box 12", "P.O. Box 4", "12 Example Street", "7 N River Lake Rd", "1 Portwalk Pl.",
                 "Northwood 03261"):
        assert _SP_ADDRESS.search(addr), f"the address pattern misses {addr!r}"
    for fine in ("2,531", "Hillsborough County District 21", "2026-03-10.special.house.carroll-7",
                 "6849a6343c5c98b9af82c107816504b4e16b83bb45364de30ee2b34d09c28ed8"):
        assert not _SP_ADDRESS.search(fine), f"the address pattern takes {fine!r}"
    out = Path("collected") / P.OUT.name
    if not out.is_file():
        return "skip", f"{out.as_posix()} is not here"
    text = _source(out)
    hit = _SP_ADDRESS.search(text)
    assert not hit, f"{out.as_posix()} holds what looks like an address at character {hit.start()}"
    src = P.SOURCE
    if not src.is_dir():
        return "ok", (f"{out.as_posix()}: no ZIP code, PO box or street; the saved pages are not on this "
                      "disk to compare")
    n = 0
    for f in sorted(src.glob("*.txt")):
        for line in f.read_text(encoding="utf-8").split("\n"):
            m = re.search(r"\(([^()]*)\)\s*(\d{5})\b", line)
            if not m:
                continue
            for part in (m.group(1).strip(), m.group(2)):
                n += 1
                assert part not in text, f"{out.as_posix()} holds an address part of {f.name}"
    return "ok", (f"{out.as_posix()}: no ZIP code, PO box or street, and none of the {n} address parts the "
                  f"saved pages print")


@check("data", "special elections: collected/specials.json is what the saved pages say -- the nineteen "
                "specials of October 2019 to March 2026, fifteen with a primary, none refused -- read "
                "again where the pages are on this disk",
       needs=("parse_sos_specials",))
def _specials_read_again(P):
    """Like _primary_read_again: where records/sources/specials/ is on this disk (the laptop
    only: the pages print home addresses and are not in git), read every page again with the
    reader and compare with the committed file; with the folder gone, skip and say so. Holds
    the counts the design measured (A1): 19 specials, 15 of them with a party primary, every
    one for State Representative."""
    out = Path("collected") / P.OUT.name
    if not out.is_file():
        return "skip", f"{out.as_posix()} is not here"
    committed = json.loads(_source(out))
    # The nineteen read and counted here; a special of the new term joins the file and no count.
    sp = [c for c in committed["contest"] if c["stage"] == "special" and c["election"] <= "2026-11-03"]
    with_primary = {c["for"] for c in committed["contest"] if c.get("for") and c["for"][:10] <= "2026-11-03"}
    assert (len(sp), len(with_primary), committed.get("_refused")) == (19, 15, None), (
        f"{len(sp)} specials, {len(with_primary)} with a primary, refused {committed.get('_refused')}")
    assert all(c["office"] == "house" and c["seats"] == 1 for c in sp), "a special that is not one House seat"
    if not (P.SOURCE / P.MANIFEST).is_file():
        return "skip", (f"the committed file holds 19 specials, 15 with a primary; {P.SOURCE.as_posix()} is "
                        "not on this disk (the laptop only), so it is not read again")
    again = json.loads(P.dumps(P.read_all(P.SOURCE, Path("collected"))))
    assert again == committed, f"{out.as_posix()} is not what the saved pages say: run src/parse/parse_sos_specials.py"
    return "ok", "19 specials, 15 with a primary, none refused; read again from the saved pages, as committed"


@check("build", "State Primary and general results: a race whose column does not add up to the "
                "file's Totals is refused alone and listed by race, and the file's other races are "
                "read -- one slip in the record never takes a county with it",
       needs=("parse_sos_primary_results",))
def _results_refuse_one_race(P):
    """ONE RACE THAT DOES NOT ADD UP IS REFUSED ALONE (19 November 2026): the
    2026 Strafford Democratic primary file prints district 2's Totals under
    district 3, and read_house refused the whole file, the county's twenty
    other races with it. Held on made-up files: a 2024 primary House file
    and a 2018 primary Senate sheet each with one district that does not add
    up beside one that does, and a 2018 general whose refused base district
    still makes the floterial over it one."""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return "skip", "openpyxl is not installed"
    import datetime
    PSR = P.PSR
    root = Path(tempfile.mkdtemp(prefix="gr-sos-alone-"))
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        (root / "collected").mkdir()
        (root / "collected" / "election_2024.json").write_text(json.dumps({"races": {
            "H|Belknap|1": {"seats": 1, "floterial": False, "towns": ["Alpha", "Beta"]},
            "H|Belknap|2": {"seats": 1, "floterial": False, "towns": ["Gamma"]},
            "H|Belknap|3": {"seats": 1, "floterial": False, "towns": ["Delta"]}}}),
            encoding="utf-8")
        house = d / "2024-sp-house-belknap-democratic.xlsx"
        _legacy_book(house, [
            ["State of New Hampshire - 2024 Primary Election"],
            ["State Representatives - BELKNAP County - Democratic"], [datetime.date(2024, 9, 10)],
            ["District No. 1 (1)", "Ann Ash, d", "Bo Birch, d", "Write-Ins"],
            ["Alpha", 100, 90, 1], ["Beta", 50, 40, 0], ["Totals", 150, 130, 1],
            # District 2's Totals are another district's: 999 where its one town gives 40.
            ["District No. 2 (1)", "Di Dunn, d", "Write-Ins"],
            ["Gamma", 40, 3], ["Totals", 999, 3],
            ["District No. 3 (1)", "Ed Eve, d", "Write-Ins"], ["Delta", 7, 0]])
        doc = P.read_year(root, 2024)
        assert sorted(doc["races"]) == ["D|H|Belknap|1", "D|H|Belknap|3"], (
            f"the file's other races were not read beside the one that does not add up: "
            f"{sorted(doc['races'])}; refused {doc.get('_refused')}")
        refused = doc.get("_refused") or []
        assert [(r["file"], r.get("race")) for r in refused] == [
            (house.name, "D|H|Belknap|2")] and "Di Dunn's column adds up to 40 and the file's " \
            "Totals say 999" in refused[0]["why"], f"the race was not listed alone, with why: {refused}"
        assert [s["file"] for s in doc["_source"]] == [f"records/sources/{house.name}"], (
            f"the file whose other races were read is not in _source: {doc['_source']}")
        # Any other caller of read_house still meets the refusal whole.
        try:
            PSR.read_house(house, "belknap", P.Primary(2024, "democratic"))
            raise AssertionError("read_house without a list for refused races read past the sum")
        except PSR.Disagrees as e:
            assert "999" in str(e), f"refused, but not for the sum: {e}"
        # A 2018 Senate sheet of two districts, the first's printed Totals
        # naming another winner than its places do.
        senate = d / "2018-sp-state-senate-1-2-democratic.xlsx"
        _legacy_book(senate, [
            ["New Hampshire Primary Election - September 11, 2018"],
            ["State Senate District No. 1 - Democratic"],
            [None, "Ash, d", "Bly, d", "Scatter"], ["Alpha", 10, 8, 1], ["Totals", 5, 8, 1],
            ["State Senate District No. 2 - Democratic"],
            [None, "Cole, d", "Scatter"], ["Beta", 12, 0], ["Totals", 12, 0]])
        alone = []
        got = P.read_senate(senate, P.Primary(2018, "democratic"), True, (1, 2), [], alone)
        assert sorted(got) == [2] and [a["district"] for a in alone] == [1] and \
            "elect different people" in alone[0]["why"], (
                f"the Senate district that does not add up was not refused alone: {sorted(got)}, "
                f"{alone}")
        # The general: Belknap 1 does not add up, and is a base district of
        # Belknap 3, which floats over 1 and 2 by its towns.
        title = ["State of New Hampshire - 2018 General Election"]
        _legacy_book(d / "2018-ge-house-belknap.xlsx", [
            title, ["State Representatives - BELKNAP County"], [],
            ["District No. 1 (1)", "Gray, r", "Hale, d", "Scatter"],
            ["Alpha", 100, 90, 1], ["Totals", 100, 190, 1],
            ["District No. 2 (1)", "Cole, r", "Dunn, d", "Scatter"],
            ["Beta", 30, 31, 0], ["Totals", 30, 31, 0],
            ["District No. 3 (1)", "Eve, r", "Fay, d", "Scatter"],
            ["Alpha", 60, 50, 0], ["Beta", 20, 25, 0], ["Totals", 80, 75, 0]])
        gen = PSR.read_all(root, 2018, None, partial=True)
        assert sorted(gen["races"]) == ["H|Belknap|2", "H|Belknap|3"], (
            f"the general's other races: {sorted(gen['races'])}")
        assert [(r["file"], r["race"]) for r in gen.get("_refused") or []] == [
            ("2018-ge-house-belknap.xlsx", "H|Belknap|1")], f"the general's refusal: {gen.get('_refused')}"
        assert gen["races"]["H|Belknap|3"]["floterial"] is True, (
            "a refused base district's towns no longer made the district over it a floterial")
        again = json.loads(PSR.dumps(gen))
        assert again["_refused"] == gen["_refused"] and "H|Belknap|1" in PSR.summary(gen), (
            "the general's refusal did not go round dumps, or the summary does not name it")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("a primary House district whose Totals say 999 where its town gives 40 refused alone "
                  "and listed by race, its two neighbours read; read_house without the list still "
                  "refuses the file; a 2018 Senate district whose Totals elect another refused beside "
                  "its neighbour; a general's refused base district listed, written round dumps, named "
                  "in the summary, and still making the district over it a floterial")


@check("build", "State Primary and general results: whatever settling one district refuses -- a "
                "candidate twice, a block whose towns are not the district's -- refuses that race "
                "alone, while what is the file's own (a district twice) still refuses the file",
       needs=("parse_sos_primary_results",))
def _results_refuse_race_faults(P):
    """EVERY REFUSAL district() MAKES IS ITS RACE'S (20 November 2026):
    "Hynes twice in one district" took 2016's Rockingham Democratic file
    with it, and "Quevedo twice", "Burns twice" and a block short of
    Gilford three 2022 Democratic files. Held on a made-up 2018 primary
    House file: one district names a candidate twice, each with a count,
    one has a second block short of a town, one is sound; then the same
    file with a district twice, which is the file's fault. (A name a second
    time over a column with no count is read past since 27 November 2026,
    which read Quevedo's and Burns's races: _primary_house_layouts.)"""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return "skip", "openpyxl is not installed"
    PSR = P.PSR
    root = Path(tempfile.mkdtemp(prefix="gr-sos-faults-"))
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        (root / "collected").mkdir()
        (root / "collected" / "election_2018.json").write_text(json.dumps({"races": {
            "H|Belknap|1": {"seats": 1, "floterial": False, "towns": ["Alpha"]},
            "H|Belknap|2": {"seats": 1, "floterial": False, "towns": ["Beta", "Gamma"]},
            "H|Belknap|3": {"seats": 1, "floterial": False, "towns": ["Delta"]}}}),
            encoding="utf-8")
        rows = [["State of New Hampshire - 2018 Primary Election"],
                ["State Representatives - BELKNAP County - Democratic"], [],
                ["District No. 1 (1)", "Ash, d", "Bly, d", "Ash, d", "Scatter"],
                ["Alpha", 10, 8, 3, 1],
                ["District No. 2 (1)", "Cole, d", "Dunn, d", "Scatter"],
                ["Beta", 20, 4, 0], ["Gamma", 30, 6, 0], ["Totals", 50, 10, 0],
                [None, "Eve, r", "Fay, r"], ["Gamma", 1, 2],
                ["District No. 3 (1)", "Gray, d", "Scatter"], ["Delta", 7, 0]]
        house = d / "2018-sp-house-belknap-democratic.xlsx"
        _legacy_book(house, rows)
        doc = P.read_year(root, 2018)
        assert sorted(doc["races"]) == ["D|H|Belknap|3"], (
            f"the sound district was not read beside the two the reader cannot settle: "
            f"{sorted(doc['races'])}; refused {doc.get('_refused')}")
        why = {r.get("race"): r["why"] for r in doc.get("_refused") or [] if r["file"] == house.name}
        assert sorted(why) == ["D|H|Belknap|1", "D|H|Belknap|2"] and \
            "Ash twice in one district" in why["D|H|Belknap|1"] and \
            "are not the district's" in why["D|H|Belknap|2"], f"each race refused alone, with why: {why}"
        # A district twice is the file's own fault: the whole file is refused.
        # (Its seats differ: the 2016-2022 layout reads the same header again,
        # seats and all, as the district's next block.)
        _legacy_book(house, rows + [["District No. 3 (2)", "Hale, d", "Scatter"], ["Delta", 1, 0]])
        again = P.read_year(root, 2018)
        assert not again["races"] and [(r["file"], r.get("race")) for r in again["_refused"]] == [
            (house.name, None)] and "district 3 twice" in again["_refused"][0]["why"], (
            f"a district twice was not the file's refusal: {again.get('_refused')}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    assert not PSR.race_alone(PSR.Unreadable("x")), "a file this machine cannot open read as a race's"
    return "ok", ("a candidate twice and a block short of a town each refused alone, the sound district "
                  "read; a district twice still refuses the file; a file this machine cannot open is "
                  "never a race's")


@check("build", "results readers: a Totals row under a district's later block is held to the whole "
                "district only where its own formula sums that column's rows in every block, and its "
                "figure is their sum -- a figure that merely matches, or any other formula, is refused",
       needs=("parse_sos_results",))
def _results_totals_across_blocks(PSR):
    """Block.across (20 November 2026): the 2026 Hillsborough Republican
    primary file's districts 2, 12 and 13 print a block of Republicans over
    their one town, a block of Democrats written in over it again, and one
    Totals row whose write-ins cell is =SUM(L7,L9). Held on made-up blocks,
    as _elect_2026_layout holds short_sum: the district read with that
    formula, and refused for each near miss."""
    fake = Path(tempfile.gettempdir()) / "gr-sos-across-not-a-file.xlsx"
    key = str(fake.resolve())
    rep = [{"name": "Ann Ames", "party": "r", "write_in": False, "col": 1, "recount": None},
           {"name": "Bo Bell", "party": "r", "write_in": False, "col": 2, "recount": None},
           {"meta": "scatter", "col": 3, "recount": None}]
    dem = [{"name": "Cy Cole", "party": "d", "write_in": False, "col": 1, "recount": None},
           {"name": "Di Dunn", "party": "d", "write_in": False, "col": 2, "recount": None},
           {"meta": "scatter", "col": 3, "recount": None}]

    def district(formula, said=25):
        PSR._FORMULAS[key] = {("s", 10, 3): formula} if formula else {}
        a = PSR.Block([dict(e) for e in rep], "f, sheet 's', row 6", source=(fake, "s"))
        a.rows = [("Bedford", ["Bedford", 100, 90, 25], "f, sheet 's', row 7")]
        b = PSR.Block([dict(e) for e in dem], "f, sheet 's', row 8", source=(fake, "s"))
        b.rows = [("Bedford", ["Bedford", 3, 1, None], "f, sheet 's', row 9")]
        b.totals = (["Totals", 3, 1, said], "f, sheet 's', row 10")
        return PSR.district([a, b], 2, "f, sheet 's', row 6")
    try:
        got = district("=SUM(D7,D9)")
        assert got["scatter"] == 25 and any("=SUM(D7,D9)" in n for n in got["notes"]), (
            f"the Totals summing both blocks: scatter {got['scatter']}, notes {got['notes']}")
        assert [(c["name"], c["votes"], c["elected"]) for c in got["candidates"]] == [
            ("Ann Ames", 100, True), ("Bo Bell", 90, True), ("Cy Cole", 3, False),
            ("Di Dunn", 1, False)], f"the count: {got['candidates']}"
        assert district("=SUM(D7:D7,D9:D9)")["scatter"] == 25, "the same rows as ranges"
        for formula, said, why in (("=SUM(D9)", 25, "the block's own row alone"),
                                   ("=SUM(D7,D8,D9)", 25, "a row that is no town's"),
                                   ("=SUM(C7,C9)", 25, "another column"),
                                   ("=SUM(D7,C9)", 25, "a cell of another column"),
                                   (None, 25, "no formula: a figure that merely matches"),
                                   ("=SUM(D7,D9)", 26, "a figure that is not the rows' sum")):
            try:
                district(formula, said)
                raise AssertionError(f"Totals of {said} with {formula} ({why}) were read")
            except PSR.Disagrees as e:
                assert f"say {said}" in str(e), f"{why}: refused, but not for the sum: {e}"
    finally:
        PSR._FORMULAS.pop(key, None)
    return "ok", ("a Totals row whose write-ins cell is =SUM(D7,D9), cells or ranges, held to both "
                  "blocks; its own row alone, a row no town's, another column, no formula with a "
                  "matching figure, and a figure not the rows' sum each refused")


# THE HOUSE PRIMARY FILES' OWN LAYOUTS (27 November 2026). Eleven county files of 2016, 2018 and
# 2022 were refused whole on their layout, and 225 boxes on members' Elections tabs said the file
# for a primary "could not be read". Each layout is held here on the rows the files themselves
# print, copied cell for cell, so that the reader is tested against what is in them.

def _hp_book(folder, name, county, party, year, rows, kind="Primary"):
    """A House file of the 2016-2022 layout: the two title rows, then `rows`."""
    path = folder / name
    _legacy_book(path, [[f"State of New Hampshire - {year} {kind} Election"],
                        [f"State Representatives - {county.upper()} County"
                         + (f" - {party.title()}" if kind == "Primary" else "")], *rows])
    return path


@check("build", "State Primary results: the House files' own layouts of 2016-2022 are read, each on its "
                "file's own rows -- a district's header again under its names, with counts on its row "
                "held to the Totals; a star on a candidate and the footnote it marks; a footnote where "
                "a place's name belongs; \"(wi)\"; a name a second time over an empty column -- and what "
                "is still not certain is still refused, as is every one of them in a general election's file",
       needs=("parse_sos_primary_results",))
def _primary_house_layouts(P):
    """parse_sos_results.read_house, entities, Block and district, taught for a State Primary's
    House file of the 2016-2022 layout alone. Held, each on rows copied from the saved file:

    - 2016 Belknap 3, Republican (rows 19-36): the later candidates' names, then "District No. 3
      (4)" again on the row under them, with 4, 2 and 2 on it. Read as the district's own counts
      for no place the file names: Huot, Merry and St. Clair 9 each, as the block's Totals print,
      which hold them; the race's towns the six wards and no more. With the 4 made a 5 the column
      no longer adds up to the Totals, and the race is refused alone.
    - 2016 Carroll 2, Republican (rows 10-23): the header again with nothing on its row: it titles
      the names above it.
    - 2016 Merrimack 24, Republican (rows 99-104): the header again with Hooksett's 171 and 7 on it
      and "Hooksett" alone under it, in a district of one town and no Totals.
    - 2018 Merrimack 23, Republican (rows 94-101): "*Brassard, r" and, at the end of Bow's row,
      "*Brassard won tie-breaker": Brassard without the star, the footnote no count and said, and
      Brassard and C. Fox, 366 each for the last of three places, both left unsettled by the
      count; the footnote kept in the district's "footnotes" as the file prints it, for the
      year's reader, which marks the winner it names (tie_breaker; _primary_tie_breaker).
    - 2022 Carroll 1 and 2, Republican (rows 3-16): "DiGregorio, r*" and "Hounsell, r*", 445 each,
      over a footnote on a row of its own, kept the same way; "Gene Chandler (wi)", a named
      write-in with 56.
    - 2022 Rockingham 25, Republican (rows 84-89): the third header's one row of counts begins
      "*correction received from clerk" where Salem's name belongs: read as Salem's, the write-ins
      21. The same in a district of two towns is refused alone: whose row it is is not in the file.
    - 2022 Rockingham 20, Democratic (rows 63-67): "Duncan, d" a second time over an empty column:
      read past, Duncan 432 once. With a count in the second column the race is refused alone.
    - None of it in a general election's file, or for the other readers: the same rows under a
      general's titles are refused, and entities() without house_primary refuses the star and
      "(wi)" as it did."""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return "skip", "openpyxl is not installed"
    import datetime
    PSR = P.PSR
    belknap3 = [
        [],
        ["District No. 3 (4)", "Flanders, r", "McCoole, r", "Spanos, r", "Tilton, r"],
        ["Laconia Wd 1", 250, 195, 222, 248], ["Laconia Wd 2", 152, 117, 135, 160],
        ["Laconia Wd 3", 222, 173, 213, 215], ["Laconia Wd 4", 167, 119, 149, 164],
        ["Laconia Wd 5", 109, 96, 106, 118], ["Laconia Wd 6", 277, 215, 249, 285],
        ["Totals", 1177, 915, 1074, 1190],
        [],
        [None, "Dawson, d", "Felch, d", "Huot, d", "Merry, d", "St. Clair, d", None, "Scatter"],
        ["District No. 3 (4)", None, None, 4, 2, 2],
        ["Laconia Wd 1"], ["Laconia Wd 2", None, 3], ["Laconia Wd 3", 2, None, 1, 4, 2, None, 1],
        ["Laconia Wd 4", None, None, 1, 1, 2, None, 1], ["Laconia Wd 5", 1, None, 1, None, 1, None, 1],
        ["Laconia Wd 6", None, 7, 2, 2, 2],
        ["Totals", 3, 10, 9, 9, 9, None, 3]]
    carroll2 = [
        [],
        ["District No. 2 (3)", "Bacon, Jr., r", "Cuccio, r", "McCarthy, r", "Umberger, r", "Scatter"],
        ["Chatham", 22, 4, 14, 18], ["Conway", 204, 279, 431, 396], ["Eaton", 26, 28, 47, 35],
        ["Hale's Location", 10, 28, 43, 30],
        ["Totals", 262, 339, 535, 479, 0],
        [],
        [None, "Buco, d", "Carney, d", "Frederick, d", "Weiss, d", "White, d", "Scatter"],
        ["District No. 2 (3)"],
        ["Chatham"], ["Conway", 3, None, None, 1, None, 6], ["Eaton"], ["Hale's Location"],
        ["Totals", 3, None, None, 1, None, 6]]
    merrimack24 = [
        [],
        ["District No. 24 (4)", "Bairam, r", "Kotowski, r", "Leavitte, r", "Marple, r", "Walsh, r"],
        ["Hooksett", 364, 850, 717, 693, 777],
        [],
        [None, "Gurung, d", "Rothenberg, d", "Thibeault, d", "Winterton, r", "Scatter"],
        ["District No. 24 (4)", None, None, None, 171, 7],
        ["Hooksett"]]
    merrimack23 = [
        [],
        ["District No. 23 (3)", "*Brassard, r", "C. Fox, r", "Johnson, r", "Kwaitkowski, r", "Martin, r"],
        ["Bow", 254, 280, 506, 246, 491, None, "*Brassard won tie-breaker"],
        ["Dunbarton", 112, 86, 270, 117, 173],
        ["TOTALS", 366, 366, 776, 363, 664],
        [None, "S. Fox, d", "Knapp, d", "Walz, d", "Woods, d", None, "Scatter"],
        ["Bow", 1, None, 7, 5, None, 6], ["Dunbarton", None, None, 2, 1, None, 2],
        ["TOTALS", 1, None, 9, 6, None, 8]]
    carroll22 = [
        ["District No. 1 (3)", "DiGregorio, r*", "Hounsell, r*", "McCarthy, r", "Mosca, r", "Talcott,r", "Umberger, r"],
        ["Conway", 445, 445, 457, 107, 0, 578],
        [None, "Buco, d", "Paige, d", "Woodcock, d", "Scatter"],
        ["Conway", None, None, None, 7],
        ["*A tie breaker was conducted on Sept. 15, 2022. DiGregorio won the nomination."],
        ["District No. 2 (2)", "Gene Chandler (wi)", "McAleer, d", "Burroughs, d", "Scatter"],
        ["Albany", None, None, None, 11], ["Bartlett", 54, None, None, 16], ["Chatham", None, None, None, 8],
        ["Hale's Location", None, None, None, 9], ["Hart's Location", None, None, None, 2],
        ["Jackson", 2, None, None, 7], ["Sandwich", None, None, None, 21],
        ["Totals", 56]]
    salem = [
        ["District No. 25 (9)", "Janigian, r", "Mannion, r", "McDonnell, r", "Sweeney, r", "Sytek, r",
         "Vandecasteele, r", "Ball, r", "David, r"],
        ["Salem*", 2283, 1128, 1337, 1818, 1783, 1226, 2308, 949],
        [None, "Donnelly, r", "Doucette, r", "Erna, r", "Gay, r", "Hopkins, r", "Karibian, d", "Loranger, d", "Misra, d"],
        ["Salem", 1567, 2179, 744, 683, 903],
        [None, "Thibeault, d", "Wright, d", "Davis, d", "Dillingham, d", "Disenhof, d", "Garon, d",
         "Hickernell, d", "Scatter"],
        ["*correction received from clerk", None, None, None, None, None, None, None, 21]]
    newton = [
        ["District No. 20 (3)", "Bartlett, d", "Bishop, d", "Duncan, d", "Harb, r", "Melvin, Sr., r",
         "Summers, r", "Duncan, d", "Scatter"],
        ["Newton", 169, 184, 143, None, 1, None, None, 2], ["Plaistow", 233, 270, 221, 3, 1, 2, None, 2],
        ["South Hampton", 61, 71, 68],
        ["Totals", 463, 525, 432]]
    root = Path(tempfile.mkdtemp(prefix="gr-sos-house-"))
    try:
        def read(name, county, party, year, rows, kind="Primary"):
            """({district: its record}, [what was refused alone], the notes) of the made-up file."""
            path = _hp_book(root, name, county, party, year, rows, kind)
            alone = []
            day = P.Primary(year, party) if kind == "Primary" else PSR.BME.general_election(year)
            got = PSR.read_house(path, county, day, True, alone)
            return ({n: rec for n, (_seats, _flo, rec) in got.items()}, alone,
                    [x for rec in got.values() for x in rec[2]["notes"]])

        def votes(rec, mark="nominated"):
            return {c["name"]: (c["votes"], c[mark]) for c in rec["candidates"]}
        # The header again under its names, with counts on its row, held to the Totals.
        got, alone, notes = read("2016-sp-belknap-house-republican.xlsx", "belknap", "republican", 2016, belknap3)
        d3 = got[3]
        assert not alone and d3["towns"] == [f"Laconia Wd {n}" for n in range(1, 7)], (
            f"Belknap 3's towns {d3['towns']}; refused {alone}")
        assert votes(d3) == {"Flanders": (1177, True), "McCoole": (915, True), "Spanos": (1074, True),
                             "Tilton": (1190, True), "Dawson": (3, False), "Felch": (10, False),
                             "Huot": (9, False), "Merry": (9, False), "St. Clair": (9, False)} \
            and d3["scatter"] == 3 and len(d3["printed_totals"]) == 10, (
            f"Belknap 3: {votes(d3)}, write-ins {d3['scatter']}, {len(d3['printed_totals'])} Totals held")
        assert any("the district's header stands again under its names, with 4, 2, 2" in n for n in notes), notes
        off = [list(r) for r in belknap3]
        off[11][3] = 5
        got, alone, _n = read("2016-sp-belknap-house-republican.xlsx", "belknap", "republican", 2016, off)
        assert 3 not in got and [a["district"] for a in alone] == [3] and "adds up to 10 and the file's Totals say 9" \
            in alone[0]["why"], f"a count on the header's row that the Totals do not hold: {alone}"
        # The header again, nothing on its row.
        got, alone, notes = read("2016-sp-carroll-house-republican.xlsx", "carroll", "republican", 2016, carroll2)
        c2 = votes(got[2])
        assert not alone and (c2["Buco"], c2["Weiss"], c2["Umberger"], got[2]["scatter"]) == (
            (3, False), (1, False), (479, True), 6) and any("read as titling the names above it" in n for n in notes), (
            f"Carroll 2: {c2}; refused {alone}; {notes}")
        # ... and with the one town's counts on it, the town's own row empty, no Totals.
        got, alone, _n = read("2016-sp-merrimack-house-republican.xlsx", "merrimack", "republican", 2016, merrimack24)
        m24 = votes(got[24])
        assert not alone and got[24]["towns"] == ["Hooksett"] and got[24]["scatter"] == 7 and \
            (m24["Winterton"], m24["Kotowski"], m24["Bairam"]) == ((171, False), (850, True), (364, False)), (
            f"Merrimack 24: {m24}, write-ins {got[24]['scatter']}; refused {alone}")
        # A star on a candidate, and its footnote beside a place's counts.
        got, alone, notes = read("2018-sp-house-merrimack-republican_0.xlsx", "merrimack", "republican", 2018, merrimack23)
        m23 = votes(got[23])
        assert not alone and m23 == {"Brassard": (366, None), "C. Fox": (366, None), "Johnson": (776, True),
                                     "Kwaitkowski": (363, False), "Martin": (664, True), "S. Fox": (1, False),
                                     "Knapp": (0, False), "Walz": (9, False), "Woods": (6, False)} \
            and got[23]["scatter"] == 8, f"Merrimack 23: {m23}; refused {alone}"
        assert any("'*Brassard, r', read as the candidate 'Brassard'" in n for n in notes) and any(
            "the file's footnote '*Brassard won tie-breaker' beside Bow's counts" in n for n in notes), notes
        assert got[23]["footnotes"] == ["*Brassard won tie-breaker"], f"Merrimack 23's footnotes: {got[23]['footnotes']}"
        # A star after the party, a footnote on its own row, and "(wi)".
        got, alone, notes = read("2022-sp-house-carroll-republican.xlsx", "carroll", "republican", 2022, carroll22)
        c1, cw = votes(got[1]), {c["name"]: (c["votes"], c["write_in"], c["party"]) for c in got[2]["candidates"]}
        assert not alone and (c1["DiGregorio"], c1["Hounsell"], c1["McCarthy"], c1["Umberger"]) == (
            (445, None), (445, None), (457, True), (578, True)) and got[1]["scatter"] == 7, f"Carroll 1: {c1}; {alone}"
        assert cw["Gene Chandler"] == (56, True, "") and got[2]["scatter"] == 74, f"Carroll 2's write-in: {cw}"
        assert any("DiGregorio won the nomination" in n for n in notes), "the tie-breaker's footnote is not said"
        assert got[1]["footnotes"] == [carroll22[4][0]] and got[2]["footnotes"] == [], (
            f"Carroll's footnotes: 1 {got[1]['footnotes']}, 2 {got[2]['footnotes']}")
        # A footnote where the place's name belongs: the district's one town's row.
        got, alone, notes = read("2022-sp-house-rockingham-republican_4.xlsx", "rockingham", "republican", 2022, salem)
        s25 = votes(got[25])
        assert not alone and got[25]["towns"] == ["Salem"] and got[25]["scatter"] == 21 and \
            (s25["Ball"], s25["Doucette"], s25["Thibeault"]) == ((2308, True), (2179, True), (0, False)), (
            f"Rockingham 25: write-ins {got[25]['scatter']}, {s25}; refused {alone}")
        assert any("stands where the place's name belongs" in n for n in notes), notes
        assert got[25]["footnotes"] == ["*correction received from clerk"], f"Salem's footnotes: {got[25]['footnotes']}"
        two = [list(r) for r in salem]
        two.insert(2, ["Windham", 1, 1, 1, 1, 1, 1, 1, 1])
        two.insert(3, ["Totals", 2284, 1129, 1338, 1819, 1784, 1227, 2309, 950])
        two.insert(6, ["Windham", 1, 1, 1, 1, 1])
        two.insert(7, ["Totals", 1568, 2180, 745, 684, 904])
        got, alone, _n = read("2022-sp-house-rockingham-republican_4.xlsx", "rockingham", "republican", 2022, two)
        assert 25 not in got and [a["district"] for a in alone] == [25] and "names no town, in a district of more than one" \
            in alone[0]["why"], f"a footnote for a place's name in a district of two towns: {alone}"
        # A name a second time over an empty column; with a count in it, refused.
        got, alone, notes = read("2022-sp-house-rockingham-democratic_2.xlsx", "rockingham", "democratic", 2022, newton)
        n20 = votes(got[20])
        assert not alone and (n20["Bartlett"], n20["Bishop"], n20["Duncan"]) == ((463, True), (525, True), (432, True)) \
            and len(got[20]["candidates"]) == 6 and any("Duncan is named a second time" in n for n in notes), (
            f"Rockingham 20: {n20}; refused {alone}; {notes}")
        dup = [list(r) for r in newton]
        dup[1][7] = 4
        got, alone, _n = read("2022-sp-house-rockingham-democratic_2.xlsx", "rockingham", "democratic", 2022, dup)
        assert 20 not in got and "Duncan twice in one district" in alone[0]["why"], (
            f"a second Duncan with a count: {alone}")
        # None of it in a general election's file, nor for the other readers.
        for rows, county, name in ((carroll22, "carroll", "2022-ge-house-carroll.xlsx"),
                                   (belknap3, "belknap", "2016-ge-house-belknap.xlsx"),
                                   (merrimack23, "merrimack", "2018-ge-house-merrimack.xlsx")):
            year = int(name[:4])
            try:
                read(name, county, "", year, rows, kind="General")
                raise AssertionError(f"the general election's reader read {name}, a State Primary's layout")
            except PSR.Refused:
                pass
        for cell in ("DiGregorio, r*", "Gene Chandler (wi)"):
            try:
                PSR.entities([None, cell], 1, "x", True, True)
                raise AssertionError(f"entities() reads {cell!r} for a reader that is not the House primary's")
            except PSR.Refused:
                pass
        e = PSR.entities([None, "Hounsell, r*", "Gene Chandler (wi)"], 1, "x", True, True, True)
        assert [(x["name"], x["party"], x["write_in"]) for x in e] == [("Hounsell", "r", False), ("Gene Chandler", "", True)], e
        try:
            PSR.entities([None, "*Scatter", "Ash, r"], 1, "x", True, True, True)
            raise AssertionError("a starred cell that names no candidate was read")
        except PSR.Refused as err:
            assert "a starred cell that names no candidate" in str(err), err
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("on the files' own rows: Belknap 3's 4, 2 and 2 on the header's row held to its Totals (9, 9, 9) and "
                  "refused where they are not; Carroll 2's header alone; Hooksett's 171 on Merrimack 24's; Brassard's "
                  "star and its footnote beside Bow, he and C. Fox left tied at 366 by the count and the footnote "
                  "kept; DiGregorio and Hounsell at 445, their footnote kept, and "
                  "Gene Chandler (wi); Salem's row under a footnote, refused with two towns; Duncan's empty second "
                  "column, refused with a count; and none of it in a general election's file or the other readers'")


@check("build", "State Primary results: a tie for the last place that the count leaves unsettled is settled where the "
                "file's own footnote says who won the tie-breaker -- that one nominated, the others tied not -- and "
                "anything less settles nothing and is said", needs=("parse_sos_primary_results",))
def _primary_tie_breaker(P):
    """The owner, 5 December 2026, on "Primaries: the file's own tie-breaker notes": "Yes, mark
    them". Two files print who won a tie for the last place, beside counts that leave it tied:
    2018's Republican Merrimack 23 ("*Brassard won tie-breaker"; Brassard and C. Fox, 366 each,
    for the last of three places) and 2022's Republican Carroll 1 ("*A tie breaker was conducted
    on Sept. 15, 2022. DiGregorio won the nomination."; DiGregorio and Hounsell, 445 each).
    parse_sos_primary_results.tie_breaker is held on those two races' candidates as the count
    leaves them (nominate):

      each: the one the footnote names nominated, the other on the tied count not, the rest as
        the count left them, and what was settled said with the footnote's words;
      no footnote, or one that is no tie-breaker's ("*correction received from clerk"): nothing;
      a footnote naming someone not tied (Johnson), or both, or one of three tied for two
        places, or a tied name only inside another word ("MacFox" of Fox): nothing marked, and
        said;
      write-ins nobody named that could have taken the place (nominate's rule): nothing marked,
        and said;
      a race the count settles: nothing, whatever a footnote says.

    The committed documents carry the two races so (_primary_house_files_read), and the reader
    holds them to the saved files (_primary_read_again)."""
    def cands(*rows):
        return [{"name": n, "party": "r", "votes": v, "write_in": False} for n, v in rows]
    m23 = P.nominate(cands(("Brassard", 366), ("C. Fox", 366), ("Johnson", 776), ("Kwaitkowski", 363),
                           ("Martin", 664)), 3, "x", 8)
    c1 = P.nominate(cands(("DiGregorio", 445), ("Hounsell", 445), ("McCarthy", 457), ("Mosca", 107),
                          ("Talcott", 0), ("Umberger", 578)), 3, "x", 7)
    marks = lambda cs: {c["name"]: c["nominated"] for c in cs}
    assert (marks(m23)["Brassard"], marks(m23)["C. Fox"], marks(c1)["DiGregorio"], marks(c1)["Hounsell"]) == (
        None, None, None, None), "the count no longer leaves the two ties unsettled"
    bad = []
    note23 = "*Brassard won tie-breaker"
    note1 = "*A tie breaker was conducted on Sept. 15, 2022. DiGregorio won the nomination."
    got, said = P.tie_breaker(m23, 3, [note23], 8)
    if marks(got) != {"Brassard": True, "C. Fox": False, "Johnson": True, "Kwaitkowski": False, "Martin": True} \
            or said != ("the file's footnote '*Brassard won tie-breaker' names Brassard the winner of the tie "
                        "for the last place, 366 votes each: Brassard nominated, C. Fox not"):
        bad.append(f"Merrimack 23: {marks(got)}; {said!r}")
    got, said = P.tie_breaker(c1, 3, ["*correction received from clerk", note1], 7)
    if marks(got) != {"DiGregorio": True, "Hounsell": False, "McCarthy": True, "Mosca": False, "Talcott": False,
                      "Umberger": True} or "names DiGregorio the winner" not in (said or "") \
            or "Hounsell not" not in said or "correction" in said:
        bad.append(f"Carroll 1: {marks(got)}; {said!r}")
    for what, notes, scatter in (("no footnote", [], 8), ("a footnote of no tie-breaker",
                                                          ["*correction received from clerk"], 8)):
        got, said = P.tie_breaker(m23, 3, notes, scatter)
        if got != m23 or said is not None:
            bad.append(f"{what}: {marks(got)}; {said!r}")
    for what, notes in (("someone not tied", ["*Johnson won tie-breaker"]),
                        ("both", ["*Brassard won tie-breaker", "*C. Fox won tie-breaker"])):
        got, said = P.tie_breaker(m23, 3, notes, 8)
        if got != m23 or "left unsettled" not in (said or ""):
            bad.append(f"a footnote naming {what}: {marks(got)}; {said!r}")
    three = P.nominate(cands(("Ann", 500), ("Bo", 300), ("Cy", 300), ("Di", 300)), 3, "x", 0)
    got, said = P.tie_breaker(three, 3, ["*Bo won tie-breaker"], 0)
    if got != three or "tied for the last 2 place(s)" not in (said or ""):
        bad.append(f"one of three tied for two places: {marks(got)}; {said!r}")
    got, said = P.tie_breaker(m23, 3, [note23], 366)
    if got != m23 or "could have taken the place" not in (said or ""):
        bad.append(f"write-ins that could have taken the place: {marks(got)}; {said!r}")
    plain = P.nominate(cands(("Ann", 500), ("Bo", 400)), 1, "x", 0)
    got, said = P.tie_breaker(plain, 1, ["*Bo won tie-breaker"], 0)
    if got != plain or said is not None:
        bad.append(f"a race the count settles: {marks(got)}; {said!r}")
    pair = P.nominate(cands(("Fox", 300), ("Ross", 300)), 1, "x", 0)
    got, said = P.tie_breaker(pair, 1, ["*MacFox won tie-breaker"], 0)
    if got != pair or "left unsettled" not in (said or ""):
        bad.append(f"a tied name inside another word of the footnote: {marks(got)}; {said!r}")
    assert not bad, "; ".join(bad)
    return "ok", ("Brassard nominated and C. Fox not at 366, DiGregorio and not Hounsell at 445, each said in the "
                  "footnote's words; no footnote, a clerk's correction, someone not tied, both named, one of three "
                  "for two places, a name inside another word, write-ins enough to take it, or a race the count "
                  "settles: nothing marked")


@check("build", "State Primary results: a count in a column no header names is nobody's by the file -- said and "
                "not read -- and refuses its race where a candidate of the ballot's own party has no count in "
                "that row: 2020's Democratic Cheshire 8, where Fenton's 729 sits beside his name, is refused "
                "and no longer reads 0; a stray after the write-ins is passed over, a nought is nothing, and "
                "a general election's file is read as it was",
       needs=("parse_sos_primary_results",))
def _primary_stray_counts(P):
    """A member's page said it (27 November 2026): Sen. Donovan Fenton's Elections tab drew his 2020
    Democratic primary for Cheshire 8 as "Fenton (D) 0", not nominated. The file prints "Fenton, d"
    in the third column of the district's header and Keene Ward 5's 729 in the second, under no
    name, and the reader, reading by the columns, gave him none. parse_sos_results.Block.stray_counts,
    for a State Primary's block, on rows copied from the saved files:

    - 2020 Cheshire 8, Democratic (rows 36-37): refused alone -- "729 in column 2, which no header
      names, in a row with no count for Fenton" -- and the districts beside it read;
    - 2022 Rockingham 4, Democratic (rows 14-15): Raymond's 5 after the Scatter column, every
      Democrat with a count: said, not read, the race as it was (Couture 317, the write-ins 12);
    - 2020 Coos 6, Republican (rows 46, 52, 59 and 62): Shelburne's 2 in a seventh column, the block's
      one candidate a Democrat written in: said, not read;
    - a nought in such a column (2016 Coos, Republican) is no count, and nothing is said;
    - the same rows under a general election's titles are read with no word of it: the rule is a
      State Primary's.
    And on file, where collected/primary_2020.json is here: D|H|Cheshire|8 is refused alone for
    that count and is no race of the document."""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return "skip", "openpyxl is not installed"
    PSR = P.PSR
    keene = [
        [],
        ["District No. 7 (1)", "Von Plinsky, d", "Call, r", None, "Scatter"],
        ["Keene Ward 4", 660, 1, None, 2],
        [],
        ["District No. 8 (1)", None, "Fenton, d", None, "Scatter"],
        ["Keene Ward 5", 729, None, None, 1],
        [],
        ["District No. 9 (2)", "Ames, d", "Ley, d", "Mattson, r", "Plante, r", None, "Scatter"],
        ["Dublin", 286, 237, 1]]
    raymond = [
        ["District No. 4 (3)", "Couture, d", "DiTommaso, d", "Garnham, d", "Cahill, r", "Drago, r", "Pratt, r", "Scatter"],
        ["Raymond", 317, 285, 281, 6, 1, None, 12, 5]]
    coos = [
        [],
        ["District No. 6 (1)", None, "Hatch, d", None, "Scatter"],
        ["Gorham", None, None, None, 4], ["Shelburne", None, 1, None, 1, None, 2],
        ["TOTALS", None, 1, None, 5]]
    nought = [
        [],
        ["District No. 6 (1)", None, "Hatch, d", None, "Scatter"],
        ["Gorham", 0, 2, None, 4], ["Shelburne", 0, 1, None, 1],
        ["TOTALS", 0, 3, None, 5]]
    root = Path(tempfile.mkdtemp(prefix="gr-sos-stray-"))
    try:
        def read(name, county, party, year, rows, kind="Primary"):
            path = _hp_book(root, name, county, party, year, rows, kind)
            alone = []
            day = P.Primary(year, party) if kind == "Primary" else PSR.BME.general_election(year)
            got = PSR.read_house(path, county, day, True, alone)
            return ({n: rec for n, (_seats, _flo, rec) in got.items()}, alone,
                    [x for rec in got.values() for x in rec[2]["notes"]])
        got, alone, _n = read("2020-sp-house-cheshire-democratic.xlsx", "cheshire", "democratic", 2020, keene)
        assert sorted(got) == [7, 9] and [a["district"] for a in alone] == [8] and (
            "729 in column 2, which no header names, in a row with no count for Fenton" in alone[0]["why"]), (
            f"Cheshire 8, Fenton's 729 beside his name: read {sorted(got)}, refused {alone}")
        got, alone, notes = read("2022-sp-house-rockingham-democratic_2.xlsx", "rockingham", "democratic", 2022, raymond)
        r4 = {c["name"]: c["votes"] for c in got[4]["candidates"]}
        assert not alone and (r4["Couture"], r4["Garnham"], r4["Pratt"], got[4]["scatter"]) == (317, 281, 0, 12) and any(
            "5 in column 9, which no header names; not read" in n for n in notes), (
            f"Rockingham 4, a stray after the write-ins: {r4}, {got[4]['scatter']}; refused {alone}; {notes}")
        got, alone, notes = read("2020-sp-house-coos-republican.xlsx", "coos", "republican", 2020, coos)
        assert not alone and got[6]["scatter"] == 5 and any(
            "2 in column 7, which no header names; not read" in n for n in notes), (
            f"Coos 6, a stray where the block's one candidate is another party's: refused {alone}; {notes}")
        got, alone, notes = read("2016-sp-coos-house-republican.xlsx", "coos", "republican", 2016, nought)
        assert not alone and not any("which no header names" in n for n in notes), f"a nought is no count: {alone} {notes}"
        # (A general election's file prints every candidate's count, so Pratt's cell holds one.)
        general = [raymond[0], ["Raymond", 317, 285, 281, 6, 1, 0, 12, 5]]
        got, alone, notes = read("2022-ge-house-rockingham.xlsx", "rockingham", "", 2022, general, kind="General")
        assert not alone and not any("which no header names" in n for n in notes) and \
            {c["name"]: c["votes"] for c in got[4]["candidates"]}["Couture"] == 317, (
            f"a general election's file with a stray: {alone} {notes}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    said = ("Cheshire 8 refused alone for Fenton's 729 and its neighbours read; Raymond's 5 and Shelburne's 2 said and "
            "passed over; a nought nothing; a general election's file as it was")
    path = P.out_path(2020)
    if not path.is_file():
        return "ok", said + f"; {path.as_posix()} is not here"
    doc = json.loads(path.read_text(encoding="utf-8"))
    mine = [r for r in doc.get("_refused") or [] if r.get("race") == "D|H|Cheshire|8"]
    assert "D|H|Cheshire|8" not in doc["races"] and len(mine) == 1 and "729 in column 2" in mine[0]["why"], (
        f"2020's Democratic Cheshire 8 on file: {doc['races'].get('D|H|Cheshire|8')}; refused {mine}")
    return "ok", said + "; on file 2020's Democratic Cheshire 8 is refused alone, and no race"


@check("data", "State Primary results: the eleven House files of 2016, 2018 and 2022 once refused whole on "
               "their layout are read, no race of theirs refused, with the figures their own Totals print; and "
               "2024's Republican Coos 1, whose column and Totals disagree, is still refused alone",
       needs=("parse_sos_primary_results",))
def _primary_house_files_read(P):
    """The committed documents (27 November 2026). Each of the eleven files -- 2016's Belknap and
    Carroll (both parties) and Merrimack Republican, 2018's Merrimack (both) and Rockingham
    Democratic, 2022's Carroll Republican and Rockingham (both) -- and 2018's Belknap Libertarian
    is in its year's _source and in no _refused; the figures the taught layouts gave are the
    files' own (_primary_house_layouts holds the reading on the same rows); and 2024's Republican
    Coos 1 stays refused: Sean C. Durkin's column adds up to 497 where the Totals print 421.
    The two ties for the last place whose file names the tie-breaker's winner are settled so,
    and said (the owner, 5 December 2026; _primary_tie_breaker): 2018's Merrimack 23, Brassard
    nominated and C. Fox not, and 2022's Carroll 1, DiGregorio nominated and Hounsell not.
    _primary_read_again holds each whole document to the saved files."""
    files = {2016: ["2016-sp-belknap-house-democratic.xls", "2016-sp-belknap-house-republican.xls",
                    "2016-sp-carroll-house-democratic.xls", "2016-sp-carroll-house-republican.xls",
                    "2016-sp-merrimack-house-republican.xls"],
             2018: ["2018-sp-house-merrimack-democratic_0.xls", "2018-sp-house-merrimack-republican_0.xls",
                    "2018-sp-house-rockingham-democratic_0.xls", "2018-sp-house-belknap-libertarian_0.xls"],
             2022: ["2022-sp-house-carroll-republican.xls", "2022-sp-house-rockingham-democratic_2.xlsx",
                    "2022-sp-house-rockingham-republican_4.xls"]}
    docs = {}
    for y in (2016, 2018, 2022, 2024):
        path = P.out_path(y)
        if not path.is_file():
            return "skip", f"{path.as_posix()} is not here"
        docs[y] = json.loads(path.read_text(encoding="utf-8"))
    n = {}
    for y, names in files.items():
        read = {Path(s["file"]).name for s in docs[y]["_source"]}
        refused = {r["file"] for r in docs[y].get("_refused") or []}
        for name in names:
            assert name in read and name not in refused, (
                f"{y}: {name} is " + ("refused" if name in refused else "not among the files read"))
        n[y] = sum(1 for k in docs[y]["races"] if "|H|" in k)

    def votes(y, key):
        r = docs[y]["races"][key]
        return {c["name"]: (c["votes"], c["nominated"]) for c in r["candidates"]}, r["scatter"]
    b3, scatter = votes(2016, "R|H|Belknap|3")
    assert (b3["Huot"], b3["Merry"], b3["St. Clair"], b3["Felch"], b3["Dawson"], scatter) == (
        (9, False), (9, False), (9, False), (10, False), (3, False), 3), f"2016 R Belknap 3: {b3}, {scatter}"
    m24, scatter = votes(2016, "R|H|Merrimack|24")
    assert (m24["Winterton"], scatter) == ((171, False), 7), f"2016 R Merrimack 24: {m24}, {scatter}"
    m23, _s = votes(2018, "R|H|Merrimack|23")
    assert (m23["Brassard"], m23["C. Fox"], m23["Johnson"], m23["Martin"]) == (
        (366, True), (366, False), (776, True), (664, True)), f"2018 R Merrimack 23: {m23}"
    assert any(n.endswith("R|H|Merrimack|23: the file's footnote '*Brassard won tie-breaker' names Brassard the "
                          "winner of the tie for the last place, 366 votes each: Brassard nominated, C. Fox not")
               for n in docs[2018].get("_notes") or []), "2018 R Merrimack 23's tie-breaker is not said"
    r4, _s = votes(2018, "D|H|Rockingham|4")
    assert (r4["Herman"], r4["Norman"], r4["Smiley"]) == ((892, True), (596, False), (2, False)), f"2018 D Rockingham 4: {r4}"
    c1, _s = votes(2022, "R|H|Carroll|1")
    assert (c1["DiGregorio"], c1["Hounsell"], c1["Umberger"]) == ((445, True), (445, False), (578, True)), f"2022 R Carroll 1: {c1}"
    assert any("R|H|Carroll|1: the file's footnote" in n and n.endswith("DiGregorio nominated, Hounsell not")
               for n in docs[2022].get("_notes") or []), "2022 R Carroll 1's tie-breaker is not said"
    _c, scatter = votes(2022, "R|H|Rockingham|25")
    assert scatter == 21, f"2022 R Rockingham 25's write-ins: {scatter}"
    west = [c for c in docs[2022]["races"]["D|H|Rockingham|13"]["candidates"] if c["name"] == "Jonathan AZ West"]
    assert west and (west[0]["votes"], west[0]["write_in"]) == (149, True), f"2022 D Rockingham 13: {west}"
    coos = [r for r in docs[2024].get("_refused") or [] if r.get("race") == "R|H|Coos|1"]
    assert len(coos) == 1 and "adds up to 497 and the file's Totals say 421" in coos[0]["why"] \
        and "R|H|Coos|1" not in docs[2024]["races"], f"2024's Republican Coos 1: {coos}"
    return "ok", ("the twelve files read, none refused: " + ", ".join(f"{y} {k} House races" for y, k in sorted(n.items()))
                  + "; Belknap 3's 9, 9 and 9, Hooksett's Winterton 171, Brassard nominated over C. Fox at 366 and "
                    "DiGregorio over Hounsell at 445 by their files' tie-breakers, said, Salem's 21 write-ins, Jonathan "
                    "AZ West (wi) 149; 2024's Republican Coos 1 still refused, 497 against 421")


@check("data", "State Primary results: collected/primary_<year>.json is what the saved files say, "
               "each race's nominees no more than its seats and every unsettled one said",
       needs=("parse_sos_primary_results",))
def _primary_read_again(P):
    """Where every file a year's document read, or refused, is on disk,
    reading them again writes the same document (the days the files were
    saved aside: a checkout does not keep them)."""
    lines, again = [], []
    for y in P.YEARS:
        path = P.out_path(y)
        assert path.is_file(), f"not committed: {path.as_posix()}"
        doc = json.loads(path.read_text(encoding="utf-8"))
        unsettled = 0
        for key, race in doc["races"].items():
            won = sum(c["nominated"] is True for c in race["candidates"])
            # A race at large whose number of seats neither its file nor the law on hand gives
            # has none (parse_sos_offices.AT_LARGE).
            assert race["seats"] is None or won <= race["seats"], (
                f"{y} {key}: {won} nominated for {race['seats']} seat(s)")
            if any(c["nominated"] is None for c in race["candidates"]):
                unsettled += 1
                assert any(f"{key}: " in n and "not settled" in n for n in doc.get("_notes") or []), (
                    f"{y} {key}: a nominee left unsettled and not said")
        lines.append(f"{y}: {len(doc['races'])} races, {unsettled} unsettled, "
                     f"{len(doc.get('_refused') or [])} refused")
        files = [Path(s["file"]) for s in doc["_source"]] + [
            P.SOURCES / r["file"] for r in doc.get("_refused") or []]
        if files and all(f.is_file() for f in files):
            try:
                now = P.read_year(".", y)
            except P.PSR.Unreadable as e:
                return "skip", str(e)
            assert P.same_but_days(now, doc), (
                f"{y}: {path.as_posix()} is not what the saved files say: run "
                "python3 src/parse/parse_sos_primary_results.py --all --check")
            again.append(y)
    return "ok", ("; ".join(lines) + ("; read again from the saved files: " + ", ".join(map(str, again))
                                      if again else "; the saved files are not here, so only the "
                                      "committed files were held to their seats"))


@check("data", "State Primary results: the 2026 Strafford Democratic House file yields its races, the "
               "one whose Totals are another district's refused alone",
       needs=("parse_sos_primary_results",))
def _primary_strafford_2026_d_races(P):
    """The file whose district 3 prints district 2's Totals (row 13's cells
    are =SUM(B7:B8), district 2's rows) once refused the county's twenty
    other Democratic House races with it (19 November 2026). The committed
    document holds those twenty and lists district 3 alone; where the file is
    on disk, reading it gives the same."""
    path = P.out_path(2026)
    if not path.is_file():
        return "skip", f"{path.as_posix()} is not here"
    doc = json.loads(path.read_text(encoding="utf-8"))
    name = "2026-sp-house-strafford-democratic.xlsx"
    mine = sorted((k for k in doc["races"] if k.startswith("D|H|Strafford|")),
                  key=lambda k: int(k.rsplit("|", 1)[1]))
    want = [f"D|H|Strafford|{n}" for n in range(1, 22) if n != 3]
    assert mine == want, f"the committed Strafford Democratic House races: {mine}"
    listed = [r for r in doc.get("_refused") or [] if r["file"] == name]
    assert [r.get("race") for r in listed] == ["D|H|Strafford|3"] and "666" in listed[0]["why"], (
        f"the file's refusal is not district 3's alone: {listed}")
    chouinard = [(c["name"], c["votes"], c["nominated"])
                 for c in doc["races"]["D|H|Strafford|15"]["candidates"]]
    assert chouinard == [("Samuel Chouinard", 799, True)], f"D|H|Strafford|15: {chouinard}"
    src = P.SOURCES / name
    if not src.is_file():
        return "ok", (f"{len(mine)} races committed, district 3 alone refused; {name} is not here "
                      "to read again")
    try:
        alone = []
        got = P.PSR.read_house(src, "strafford", P.Primary(2026, "democratic"), False, alone)
    except P.PSR.Unreadable as e:
        return "skip", str(e)
    assert sorted(got) == [n for n in range(1, 22) if n != 3] and \
        [a["district"] for a in alone] == [3], (
            f"reading {name} again: {sorted(got)} read, {[a['district'] for a in alone]} refused")
    return "ok", (f"{len(mine)} races committed and read again from {name}, district 3 alone refused "
                  "(its Totals say 666 where its towns give Linda R. Adamo 363); Strafford 15 "
                  "Samuel Chouinard 799")


@check("data", "State Primary results: the four files one district's fault once refused whole -- 2016 "
               "Rockingham D, 2022 Belknap, Cheshire and Merrimack D -- yield their other races: 2016's "
               "Rockingham 5 and 2022's Belknap 6 alone refused, and Cheshire's and Merrimack's read whole",
       needs=("parse_sos_primary_results",))
def _primary_race_faults_on_file(P):
    """The committed documents (20 November 2026): each file is read, a race
    district() cannot settle listed in _refused with the fault it met, and the
    others written. Since 27 November 2026 a name a second time over a column
    with no count is read past, so 2022's Cheshire 11 (Quevedo, 224) and
    Merrimack 3 (Burns, 269) are read and their files have no race refused;
    Hynes's second column holds 70, and Belknap 6's second block is short of
    Gilford, and those two races stay refused. _primary_read_again holds the
    documents to the saved files."""
    want = {2016: ("2016-sp-rockingham-house-democratic.xls", "D|H|Rockingham|", 37, 5,
                   "Hynes twice in one district"),
            2022: [("2022-sp-house-belknap-democratic.xls", "D|H|Belknap|", 8, 6,
                    "are not the district's"),
                   ("2022-sp-house-cheshire-democratic.xls", "D|H|Cheshire|", 18, None, ""),
                   ("2022-sp-house-merrimack-democratic_0.xls", "D|H|Merrimack|", 30, None, "")]}
    lines = []
    for y, files in want.items():
        path = P.out_path(y)
        if not path.is_file():
            return "skip", f"{path.as_posix()} is not here"
        doc = json.loads(path.read_text(encoding="utf-8"))
        read = {Path(s["file"]).name for s in doc["_source"]}
        for name, stem, last, bad, why in (files if isinstance(files, list) else [files]):
            got = sorted(int(k[len(stem):]) for k in doc["races"] if k.startswith(stem))
            assert got == [n for n in range(1, last + 1) if n != bad], (
                f"{y} {stem}*: {got}, where 1 to {last}" + (f" but {bad}" if bad else "") + " belong")
            listed = [r for r in doc.get("_refused") or [] if r["file"] == name]
            if bad is None:
                assert not listed and name in read, f"{y} {name}: read whole, and {listed} is refused"
                lines.append(f"{y} {stem}*, all {len(got)} read")
                continue
            assert [r.get("race") for r in listed] == [f"{stem}{bad}"] and why in listed[0]["why"] \
                and name in read, f"{y} {name}: {listed}"
            lines.append(f"{y} {stem}{bad} alone, {len(got)} read")
    q = [(c["name"], c["votes"], c["nominated"]) for c in json.loads(P.out_path(2022).read_text(
        encoding="utf-8"))["races"]["D|H|Cheshire|11"]["candidates"] if c["party"] == "d"]
    assert q == [("Quevedo", 224, True)], f"2022's Democratic Cheshire 11: {q}"
    return "ok", "; ".join(lines) + "; Cheshire 11's Quevedo once, 224"


@check("data", "State Primary results: the 2026 Hillsborough Republican House file yields all 45 "
               "races, districts 2, 12 and 13 held to the Totals row that sums their two blocks",
       needs=("parse_sos_primary_results",))
def _primary_hillsborough_2026_r_races(P):
    """The committed 2026 document (20 November 2026): districts 2, 12 and 13
    of 2026-sp-house-hillsborough-republican.xlsx, whose write-ins Totals
    are =SUM(L7,L9), =SUM(L30,L32) and =SUM(L35,L37) (Block.across), are
    read, with the write-ins those cells print and a note of each; nothing
    of the file is refused. _primary_read_again holds the document to the
    saved file."""
    path = P.out_path(2026)
    if not path.is_file():
        return "skip", f"{path.as_posix()} is not here"
    doc = json.loads(path.read_text(encoding="utf-8"))
    name = "2026-sp-house-hillsborough-republican.xlsx"
    got = sorted(int(k.rsplit("|", 1)[1]) for k in doc["races"]
                 if k.startswith("R|H|Hillsborough|"))
    assert got == list(range(1, 46)), f"R|H|Hillsborough: {got}"
    listed = [r for r in doc.get("_refused") or [] if r["file"] == name]
    assert not listed, f"refused from {name}: {listed}"
    for n, cells, said in ((2, "=SUM(L7,L9)", 25), (12, "=SUM(L30,L32)", 20),
                           (13, "=SUM(L35,L37)", 40)):
        race = doc["races"][f"R|H|Hillsborough|{n}"]
        assert race["scatter"] == said, f"R|H|Hillsborough|{n}'s write-ins: {race['scatter']}"
        assert any(name in t and f"({cells})" in t for t in doc.get("_notes") or []), (
            f"R|H|Hillsborough|{n}: the Totals summing its blocks is not said")
    return "ok", ("R|H|Hillsborough 1 to 45 read, none refused; 2, 12 and 13 held to =SUM(L7,L9), "
                  "=SUM(L30,L32) and =SUM(L35,L37): write-ins 25, 20 and 40, each said")


@check("files", "State Primary results: nothing on the site reads collected/primary_*.json or the "
                "readers that write them yet -- readers only, until the elections display is decided",
       needs=("parse_sos_primary_results",))
def _primaries_read_by_nothing(P):
    """As _offices_read_by_town_tab_only holds for the general's other offices:
    no Python file of the code folders but the primary readers imports them
    or names their files in a string (a docstring that names them is no
    reader), and no script names them."""
    import ast
    own = {Path(P.__file__).resolve(),
           (_paths.ROOT / "src" / "parse" / "parse_sos_primary_offices.py").resolve()}
    mods = ("parse_sos_primary_results", "parse_sos_primary_offices")
    hits = []
    for f in _paths.code_files("*.py"):
        if _in_suite(f) or f.resolve() in own:
            continue
        tree = _parsed(f)
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and n.body and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Constant)}
        for n in ast.walk(tree):
            if id(n) in docs:
                continue
            if isinstance(n, ast.Import) and any(a.name in mods for a in n.names):
                hits.append(f"{f.name}:{n.lineno} imports a primary reader")
            elif isinstance(n, ast.ImportFrom) and n.module in mods:
                hits.append(f"{f.name}:{n.lineno} imports from a primary reader")
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and (
                    "primary_20" in n.value or "primary_<year>" in n.value
                    or any(m in n.value for m in mods)):
                hits.append(f"{f.name}:{n.lineno} names {n.value[:60]!r}")
    scripts = [f for pat in ("*.js", "*.json", "*.yml") for f in _paths.code_files(pat)
               if f.name != "versions.json"]
    for f in scripts:
        text = _source(f, errors="replace")
        if re.search(r"primary_(?:20\d\d|<year>)|parse_sos_primary", text):
            hits.append(f"{f.name} names them")
    assert not hits, "something reads the State Primary results: " + "; ".join(hits[:8])
    return "ok", (f"no code file but the readers names collected/primary_* or imports them "
                  f"({len(scripts)} scripts and every Python file read)")


@check("files", "State Primary results: while a member's Elections tab reads collected/primary_*.json, "
                "neither primary reader's docstring nor ARCHITECTURE.md says nothing on the site reads "
                "them",
       needs=("parse_sos_primary_results", "build_member_elections"))
def _primary_readers_say_who_reads(P, BMEL):
    """The wording went stale once (20 November 2026): both readers and
    ARCHITECTURE.md said nothing on the site read the primary files a day
    after build_member_elections began drawing them. Where that page step
    globs them (PRIMARY_RE), the three must say it, not the opposite."""
    import ast
    assert BMEL.PRIMARY_RE == "primary_*.json", f"build_member_elections reads {BMEL.PRIMARY_RE!r}"
    stale = re.compile(r"nothing on the\s+site\s+reads\s+(?:these files|them)\s+yet", re.I)
    found = []
    for f in (Path(P.__file__), _paths.ROOT / "src" / "parse" / "parse_sos_primary_offices.py"):
        doc = ast.get_docstring(_parsed(f)) or ""
        assert "build_member_elections" in doc, f"{f.name}'s docstring does not say what reads it"
        if stale.search(doc):
            found.append(f.name)
    arch = _source(_paths.ROOT / "ARCHITECTURE.md")
    at = arch.find("are read by `src/parse/parse_sos_primary_results.py`")
    assert at >= 0, "ARCHITECTURE.md no longer describes the primary reader"
    para = arch[at:arch.find("\n\n", at) if arch.find("\n\n", at) > 0 else None]
    if stale.search(para):
        found.append("ARCHITECTURE.md")
    assert "build_member_elections" in para, "ARCHITECTURE.md's primary paragraph names no reader"
    assert not found, f"says nothing on the site reads the primary files: {', '.join(found)}"
    return "ok", ("both readers' docstrings and ARCHITECTURE.md name build_member_elections as what "
                  "reads collected/primary_*.json, and none says nothing does")


@check("build", "State Primary results: the other offices' reader reads each party's primary for "
                "Governor and Senator (the summary and every county's towns), Congress and the "
                "Council, and the county offices, as the general's reader does -- an empty cell "
                "none, a summary's empty Totals its counties' rows, 2018's day at the end of the "
                "State's title, a sheet with no day -- and lists a file of another party refused",
       needs=("parse_sos_primary_offices",))
def _primary_offices_reader_reads(PO):
    """parse_sos_primary_offices on a fixture: a 2024 Republican Governor
    workbook (a summary and ten counties' sheets, one printing no day), a
    2018 Democratic Congress sheet, a 2024 county offices sheet of two races,
    and a Congress file whose title is the other party's."""
    try:
        import openpyxl
    except ImportError:
        return "skip", "openpyxl is not installed"
    import datetime
    PSR, PSO = PO.PSR, PO.PSO
    root = Path(tempfile.mkdtemp(prefix="gr-sos-primary-offices-"))
    try:
        d = root / PSR.SOURCES
        d.mkdir(parents=True)
        day = datetime.date(2024, 9, 10)
        heads = ["Al Ash, r", "Bo Bly, r", "Cy Cole, d", "Write-Ins", "Overvotes", "Undervotes"]
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sum Gov"
        for r in ([None, "State of New Hampshire - Primary Election"], [day, "Governor - Republican"],
                  ["Summary By Counties", *heads],
                  *[[c, 10, 5, 1 if c == "Belknap" else None, 1, 0, 2] for c in PSO.COUNTIES],
                  ["TOTALS", 100, 50, None, 10, 0, 20]):
            ws.append(r)
        for c in PSO.COUNTIES:
            ws = wb.create_sheet(f"{c} Gov")
            cole = 1 if c == "Belknap" else None
            for r in ([None, "State of New Hampshire - Primary Election"],
                      [None if c == "Coos" else day, "Governor - Republican"],
                      [f"{c} County", *heads], [f"{c} Town", 10, 5, cole, 1, 0, 2],
                      ["TOTALS", 10, 5, cole, 1, 0, 2]):
                ws.append(r)
        wb.save(d / "2024-sp-governor-republican_2.xlsx")
        _legacy_book(d / "2024-sp-county-offices-belknap-republican_1.xlsx", [
            ["State of New Hampshire - 2024 Primary Election"], ["Belknap County Offices - Republican"],
            [day, "Sheriff", None, None, None, "Attorney"],
            [None, "Bill Wright, r", "Write-Ins", "Overvotes", "Undervotes", "Keith Cormier, d",
             "Write-Ins", "Overvotes", "Undervotes"],
            ["Alton", 100, 1, 0, 3, None, 5, 0, 90], ["Barnstead", 50, 0, 0, 1, 2, 1, 0, 40],
            ["TOTALS", 150, 1, 0, 4, 2, 6, 0, 130]])
        _legacy_book(d / "2024-sp-congressional-district-2-democratic_4.xlsx", [
            ["State of New Hampshire - Primary Election"], ["Congressional District 2 - Republican"],
            [day, "Ann Ash, d", "Write-Ins"], ["Alpha", 5, 0]])
        _legacy_book(d / "2018-sp-congressional-district-1-democratic_0.xlsx", [
            ["New Hampshire Primary Election - September 11, 2018"],
            ["Congressional District 1 Democratic"],
            # 2018's Congress prints no party after a name; and the minus sign.
            [None, "Di Dunn", "Ed Eve, r", "Scatter"], ["Alpha", 30, "−", 2],
            ["Beta", 20, None, 1], ["Totals", 50, None, 3]])
        races, read, notes, refused, bad = PO.read_year(root, 2024)
        assert sorted(races) == ["R|county-attorney|Belknap", "R|governor", "R|sheriff|Belknap"], (
            f"races: {sorted(races)}")

        def got(r):
            return [(c["name"], c["votes"], c["nominated"]) for c in r["candidates"]]
        gov = races["R|governor"]
        assert got(gov) == [("Al Ash", 100, True), ("Bo Bly", 50, False), ("Cy Cole", 1, False)], (
            f"the Governor: {got(gov)}")
        assert gov["contest"] == "2024-09-10.primary-r.governor.statewide" and gov["party"] == "r", (
            f"the Governor's contest: {gov['contest']}")
        assert gov["printed_totals"] > 0 and not bad, f"tie-out: {gov['printed_totals']}, {bad}"
        for words in ("print no figure for Cy Cole, d; read as its counties' rows, 1",
                      "prints no day; read as the primary of 2024-09-10"):
            assert any(words in n for n in notes), f"not said: {words!r}"
        assert got(races["R|sheriff|Belknap"]) == [("Bill Wright", 150, True)], (
            f"the Sheriff: {got(races['R|sheriff|Belknap'])}")
        att = races["R|county-attorney|Belknap"]
        assert got(att) == [("Keith Cormier", 2, None)] and att["scatter"] == 6, (
            f"two votes against six the file does not name: {got(att)}")
        assert any("R|county-attorney|Belknap: Keith Cormier not settled" in n for n in notes), (
            "the unsettled nominee was not said")
        assert [r["file"] for r in refused] == ["2024-sp-congressional-district-2-democratic_4.xlsx"], (
            f"the other party's title was not refused and listed: {refused}")
        assert [p.name for p in read] == ["2024-sp-governor-republican_2.xlsx",
                                          "2024-sp-county-offices-belknap-republican_1.xlsx"], (
            f"read: {[p.name for p in read]}")
        races, read, notes, refused, bad = PO.read_year(root, 2018)
        assert got(races["D|us-house|1"]) == [("Di Dunn", 50, True), ("Ed Eve", 0, False)], (
            f"2018's Congress: {races}")
        assert races["D|us-house|1"]["contest"] == "2018-09-11.primary-d.us-house.1", (
            races["D|us-house|1"]["contest"])
        assert any("'Di Dunn', whose party the file leaves out" in n for n in notes), (
            "a name with no party was not said")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return "ok", ("a Governor workbook of ten counties tied to its summary, an empty Totals read as the "
                  "counties' rows and a sheet with no day said; 2018's Congress, its day in the State's "
                  "title; two county offices side by side, one left unsettled and said; another party's "
                  "file refused and listed")


@check("data", "members-elect: on the 2024 election, as of its own day, the matching rule links "
               "no winner to anyone but the person who took the seat",
       needs=("score_members_elect",))
def _elect_2024_scored(SME):
    """score_members_elect builds the record as it stood on 5 November 2024
    -- sitting, everyone who voted that year; former, everyone who voted
    before; each at the seat they held then -- runs build_members_elect's
    rule on the 2024 results, and holds every link to the 2025-2026 roll
    calls. A link to anyone but the person who took the seat fails: a
    stranger's record under a member-elect's name is worse than a missing
    link (the person's rule, 16 October 2026). And fewer links than the
    widened rule made fails too -- silence is not success: 310 of 424 on
    17 October 2026, 293 before the person's widening that day, and each of
    the 17 it added by name, so that undoing one of the three fails on the
    winners it was made for. Pat Long and Patrick N. Long, the two the
    widening must not reach, must stay unlinked."""
    miss = SME.absent(".", 2024)
    if miss:
        return "skip", "not here: " + ", ".join(miss)
    s = SME.score(".", 2024)
    wrong = [f"{r['race']} {r['name']} -> {r['link_name']} [{r['link']}], the seat went to "
             f"{r['truth_name']} [{r['truth']}]" for r in s["wrong"]]
    assert not wrong, f"{len(wrong)} winner(s) linked to somebody else: " + "; ".join(wrong[:5])
    # A LINK THE ROLL CALLS CANNOT CONFIRM IS NOT A LINK SHOWN RIGHT (17
    # October 2026): none on 2024, so one appearing is a change to read by
    # hand (python3 src/parse/score_members_elect.py names it).
    unread = [f"{r['race']} {r['name']} -> [{r['link']}]: {r['why_truth']}" for r in s["unverified"]]
    assert not unread, (f"{len(unread)} link(s) the next term's roll calls cannot confirm: "
                        + "; ".join(unread[:5]))
    assert len(s["correct"]) >= 310, (
        f"only {len(s['correct'])} of the 2024 winners link (310 on 17 October 2026, after the "
        "person's widening): the rule links less than it did")
    # THE WIDENING'S 17, BY NAME (17 October 2026): four by a suffix on one
    # side, three by the start of the first name, ten moves from the House.
    right = {(r["race"], r["name"]) for r in s["correct"]}
    widened = [
        ("H|Cheshire|12", "Dick H. Thackston III"), ("H|Coos|1", "James W. Tierney Jr."),
        ("H|Rockingham|20", "Charles R. Melvin Sr."), ("H|Strafford|5", "Thomas L. Kaczynski Jr."),
        ("H|Hillsborough|24", "Chris Herbert"), ("H|Merrimack|2", "Greg Hill"),
        ("H|Rockingham|16", "Doug Thomas"),
        ("S|1", "David Rochefort"), ("S|3", "Mark McConkey"), ("S|11", "Tim McGough"),
        ("H|Carroll|8", "Richard R. Brown"), ("H|Cheshire|15", "Nicholas Germana"),
        ("H|Grafton|10", "John Sellers"), ("H|Hillsborough|21", "Matthew B. Wilhelm"),
        ("H|Hillsborough|28", "Travis Corcoran"), ("H|Hillsborough|38", "Ralph G. Boehm"),
        ("H|Hillsborough|44", "Ross Berry")]
    lost = [f"{n} ({k})" for k, n in widened if (k, n) not in right]
    assert not lost, (f"{len(lost)} of the 17 winners the widening of 17 October 2026 linked are "
                      "not linked rightly now: " + ", ".join(lost))
    longs = [f"{r['name']} -> [{r['link']}]" for k in ("correct", "wrong", "unverified")
             for r in s[k] if r["name"] in ("Pat Long", "Patrick N. Long")]
    assert not longs, ("a Long is linked by the rule, which must leave both to the person (the "
                       "two Patrick Longs of member_links.py): " + "; ".join(longs))
    left = sum(len(s[k]) for k in ("unlinked_known", "unlinked_new", "unlinked_unread"))
    return "ok", (f"{len(s['correct'])} linked, every one to the person who took the seat "
                  f"({s['kinds']['sitting']} sitting, {s['kinds']['former']} returning); "
                  f"{left} left for the person, {len(s['unlinked_known'])} of them people the "
                  "record knew; none wrong")


@check("code", "members-elect's score: after the turn a term's seat is the one the nearest frozen roster "
       "gives, and before it the roster's last as ever", needs=("score_members_elect", "build_data"))
def _elect_score_frozen_seat(SME, build_data):
    """The rehearsal of the turn, 19 November 2026: once the fake 2027 House
    was installed, score_members_elect read a continuing member's 2025-2026
    seat off site/legislators.json, the new House's, and the member it moved
    out of Rockingham 13 was "no member of the next term in that seat has
    the surname" -- a warning on the real night for anyone re-elected to
    another seat. Held on a Record made by hand: B sat for Rockingham 13 in
    2025-2026 (the frozen roster) and sits for Rockingham 10 now; P sat for
    Hillsborough 43, left, and sits for Hillsborough 40 now. With the frozen
    roster their seats in 2025-2026 and 2023-2024 are the ones then; with
    none -- every night before the turn -- the installed roster's, as ever."""
    def record(frozen):
        rec = SME.Record.__new__(SME.Record)
        rec.gone = {"P": {"county": "Hillsborough", "district": "43"}}
        rec.rows = {**rec.gone, "B": {"county": "Rock", "district": "10"},
                    "P": {"county": "Hills", "district": "40"}}
        rec.old, rec.text = {}, {}
        rec.frozen, rec.nearest = frozen, build_data.nearest_roster
        return rec
    froze = [("2025-2026", {"B": {"county": "Rockingham", "district": "13"}})]
    got = {(m, t, bool(f)): record(f).seat(m, t, "H", "2025-2026")
           for f in (froze, []) for m in ("B", "P") for t in ("2025-2026", "2023-2024")}
    want = {("B", "2025-2026", True): ("H", "Rockingham", "13", "the term's frozen roster"),
            ("B", "2023-2024", True): ("H", "Rockingham", "13", "a later seat"),
            ("P", "2025-2026", True): ("H", "Hillsborough", "43", "the roster, the record's last"),
            ("P", "2023-2024", True): ("H", "Hillsborough", "43", "a later seat"),
            ("B", "2025-2026", False): ("H", "Rockingham", "10", "the roster, the record's last"),
            ("B", "2023-2024", False): ("H", "Rockingham", "10", "a later seat"),
            ("P", "2025-2026", False): ("H", "Hillsborough", "40", "the roster, the record's last"),
            ("P", "2023-2024", False): ("H", "Hillsborough", "40", "a later seat")}
    bad = [f"{k}: {got[k]} where {v}" for k, v in want.items() if got[k] != v]
    assert not bad, "a seat read off the wrong roster: " + "; ".join(bad)
    return "ok", ("after the turn B's 2023-2026 seat is Rockingham 13 and P's Hillsborough 43, as they "
                  "sat; with no frozen roster both read the installed roster's, as before")


@check("build", "members-elect on the pages: nothing drawn on 3 December, before the election or "
                "once the term is theirs, even from a file left behind; every element drawn "
                "carries the day it retires", needs=("build_members_elect",))
def _elect_pages_retire(BME):
    """The plan's check 3, for the pages (the person's decisions of 16 October
    2026: a block retires itself; on the day after Organization Day since the
    owner's word of 25 November, 3 December). Every element the fixture's
    pages draw with data-elect carries data-until="2026-12-03" and is not
    hidden on 20 November. The pages hold the step's window themselves
    (build_members_elect.for_pages), so a file a build left behind is not
    drawn by a page builder run on its own: the four builders run on 3
    December over the site with the file still in it draw no data-elect,
    no tab, no "e" or "elect" in places.json, none in the map's file and no
    GR_ELECT, and say why -- and the site they leave is, byte for byte but
    the file itself, the site the same builders leave on that day with no
    file at all. And for_pages, on the same file, gives it to the
    pages on 20 November, 1 December and 2 December (Organization Day, whose
    night publishes before they are sworn in) and not on the election day, in
    October, on 3 December, in January, once site/meta.json's newest term is
    2027-2028, or with no meta.json; a file that will not read stops it."""
    import contextlib
    import io
    absent = _elect_absent()
    if absent:
        return "skip", "not here: " + ", ".join(absent)
    w, o, doc, _said = _elect_built()
    bad = []
    for f in sorted((w / "site").rglob("*.html")):
        t = f.read_text(encoding="utf-8")
        for a, b in _elect_blocks(t):
            head = _ELECT_TAG.match(t, a).group(0)
            if 'data-until="2026-12-03"' not in head or re.search(r"\shidden\b", head):
                bad.append(f"{f.relative_to(w / 'site').as_posix()}: {head[:120]}")
    root = Path(tempfile.mkdtemp(prefix="gr-elect-gone-"))
    bare = Path(tempfile.mkdtemp(prefix="gr-elect-none-"))
    saved = os.environ.get("GRANITE_BUILD_DATE")
    try:
        # THE PROOF THE PERSON ASKED FOR: on 3 December the site built with
        # the last file still in it is the site built with none, byte for
        # byte, but for the file itself -- every page, places.json and the
        # map's file.
        shutil.copytree(w, root, dirs_exist_ok=True)
        shutil.copytree(o, bare, dirs_exist_ok=True)
        site = root / "site"
        said = _elect_pages(root, "2026-12-03")
        _elect_pages(bare, "2026-12-03")
        if said.count("is not drawn -- the build's day, 2026-12-03, is on or after 2026-12-03, "
                      "the day after Organization Day") != len(_ELECT_PAGES):
            bad.append("the builders dated 3 December do not each say why the file is not drawn")
        left = [f.relative_to(site).as_posix() for f in site.rglob("*.html")
                if re.search(r"data-elect|GR_ELECT", f.read_text(encoding="utf-8"))]
        places = json.loads((site / "places.json").read_text(encoding="utf-8"))
        if left or "elect" in places or any("e" in p for p in places["places"]) \
                or "elect" in json.loads((site / "district_map.json").read_text(encoding="utf-8")):
            bad.append(f"drawn on 3 December from a file left behind: {left[:6]}, places.json "
                       f"{'elect' in places}, the map's file")
        mine = {f.relative_to(site).as_posix(): f.read_bytes() for f in site.rglob("*")
                if f.is_file()}
        none = {f.relative_to(bare / "site").as_posix(): f.read_bytes()
                for f in (bare / "site").rglob("*") if f.is_file()}
        differ = sorted(k for k in set(mine) | set(none)
                        if k != "members_elect.json" and mine.get(k) != none.get(k))
        if differ:
            bad.append(f"on 3 December the site built with the last file in it differs from the "
                       f"site built with none: {differ[:6]}")
        meta_p = site / "meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))

        def shown(day, terms=None, no_meta=False):
            os.environ["GRANITE_BUILD_DATE"] = day
            if no_meta:
                meta_p.unlink()
            else:
                meta_p.write_text(json.dumps(dict(meta, terms=terms or meta["terms"])),
                                  encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                got = BME.for_pages(site)
            return got is not None and got["races"] == doc["races"]
        got = {label: shown(*args) for label, args in (
            ("20 November", ("2026-11-20",)), ("1 December", ("2026-12-01",)),
            ("the election day", ("2026-11-03",)), ("October", ("2026-10-16",)),
            ("2 December", ("2026-12-02",)), ("3 December", ("2026-12-03",)),
            ("January", ("2027-01-06",)),
            ("2027-2028 the newest term", ("2026-11-20", ["2027-2028"] + meta["terms"])),
            ("no meta.json", ("2026-11-20", None, True)))}
        want = {k: k in ("20 November", "1 December", "2 December") for k in got}
        if got != want:
            bad.append(f"for_pages draws the file {[k for k, v in got.items() if v]}, wanted on "
                       f"{[k for k, v in want.items() if v]}")
        meta_p.write_text(json.dumps(meta), encoding="utf-8")
        os.environ["GRANITE_BUILD_DATE"] = "2026-11-20"
        (site / "members_elect.json").write_text("{not json", encoding="utf-8")
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                BME.for_pages(site)
            bad.append("a file that will not read is drawn from, or passed over in silence")
        except SystemExit as e:
            if "will not read" not in str(e):
                bad.append(f"a file that will not read stops for_pages saying {e}")
    finally:
        if saved is None:
            os.environ.pop("GRANITE_BUILD_DATE", None)
        else:
            os.environ["GRANITE_BUILD_DATE"] = saved
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(bare, ignore_errors=True)
    assert not bad, "; ".join(bad)
    return "ok", ("every element drawn retires on 3 December; on that day a file left behind is "
                  f"drawn nowhere, each builder says why, and the site's {len(none):,} files are "
                  "the site built with no file, byte for byte; drawn on 20 November, 1 December "
                  "and 2 December, not on the election day, in October, on 3 December, in "
                  "January, once the term is theirs or with no meta.json; a file that will not "
                  "read stops the page")
