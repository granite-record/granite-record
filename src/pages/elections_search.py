#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-26.3
"""
The elections search: every race on file as a card, on /elections/.

    site/elections/index.html           the page: the next election's dates and the search
    site/elections/races.json           the compact cards, every general election and state
                                        primary on file
    site/elections/<YYYY-MM-DD>-cards.json   what each card opens onto, an election a file

Called by build_elections.build, which holds the results, the winners and the
incumbents, and run by nothing else.

THE OWNER'S WORDS (25 December 2026): "the elections format would make more
sense if it were more similar to the bill cards where the key information is
communicated sufficiently in that compact card (Like candidate names, district,
date of election, election margin, etc but you can click to expand for the
detailed stuff like write-ins and the search filter can function similarly to
the bill filter"; the drawing of that day, approved 26 December.

NOTHING HERE DECIDES A RESULT. Each card is made of what the year's page is
made of: the winners are build_members_elect.members_elect's, the margin and its
label election_margin's, the incumbents build_member_elections', the chip's link
build_elections.chip_slug's, and what a card opens onto is the year's page's own
card under its head (build_elections.race_card, detail_only). So a card cannot
say another thing than the page it leads to, and preflight holds the two
together (_elections_search_says_the_page).

WHAT A CARD LEAVES OUT IT LEAVES OUT FOR THE PAGE'S REASON. A winner the owner
holds back is not in the row, and neither is the race's margin; a result not
final says so and names nobody elected. Figures only: no race is called close,
safe or competitive.

THE STATE PRIMARIES (the owner, 26 December 2026: "add the primary election data
for what we have"). Each party's primary is a race of its own, picked as an election
of its own ("2026 Primary"), from collected/primary_<year>.json by the functions a
member's Elections tab draws its primaries with (build_member_elections.primary_cards),
so the two say one thing. Nobody in one is elected: a check there is Nominated. Races
where the file has no vote for anybody of the party are left out, and the page says how many.

WHAT IS NOT ON FILE IS SAID: the years whose files the Secretary of State's
site no longer serves whole carry what is missing (build_elections.
not_on_file_words), and a primary the races whose file the reader refused
(unread_words), which the page prints over the list while that election is picked.

NO LIST OF THE YEARS' OWN PAGES (the owner, 26 December 2026: "remove this section
since it's redundant with the term selector"). Each card opens onto a link to its
year's page, and a reader without scripts, who has no search, is given them all.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import html
import json
import re
from collections import Counter

import build_date
import build_members_elect as BME
import card_search as CS
import components as C
import election_margin as EM
import key_dates as KD
import shell as S
import state_settings as ST

E = C.esc
RACES = "races.json"
# BE, IN WHAT FOLLOWS, IS build_elections, which calls this module and hands itself over: the
# names, margins and cards are the year pages' own functions, and importing them back from the
# module that imports this one would be a circle.
# The marks of a candidate in a row, one bit each: elected, held a seat on election day, a
# named write-in, tied for the last seat. In a primary the first is nominated, and the last a
# candidate the files do not settle (primary_race's None).
WON, INC, WRITE_IN, TIED, UNSETTLED = 1, 2, 4, 8, 16


def plain(s):
    """A builder's HTML words as text: the script escapes what it draws."""
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def share_of(votes, race, unopposed):
    """A candidate's share as the page's card gives it (build_elections.candidate_rows): of
    every vote in a race for one seat or an unopposed one, else of the listed candidates'."""
    counted = sum(c["votes"] for c in race["candidates"])
    if race["seats"] == 1 or unopposed:
        counted += int(race.get("scatter") or 0) + int(race.get("other_votes") or 0)
    return f"{100 * votes / counted:.1f}%" if counted else ""


def race_row(BE, e, key, race, me, election, hand, inc):
    """One race's compact card. `e` is its election's place in the file's list."""
    held = BE.held_names(hand, key)
    m = BE.margin_of(key, race, election, hand)
    won = {w["n"]: w for w in me.get("elected") or []}
    unopposed = bool(m and m["status"] == "unopposed")
    level = EM.tied(race)
    k = BME.KEY_RE.match(key)
    row = {"e": e, "i": BE.race_id(key), "o": "S" if k.group(3) else "H", "n": k.group(3) or k.group(2),
           "t": ("State " if k.group(3) else "") + BE.race_name(key, race),
           "w": race.get("towns") or [], "k": race["seats"], "x": []}
    if k.group(1):
        row["c"] = k.group(1)
    if m:
        lead = m["label"].split("+")[0] if m["status"] == "contested" else ""
        row.update(m=EM.words(m), b=EM.band(m), s=m["status"])
        if lead in ("R", "D", "I"):
            row["mp"] = lead
        if m["status"] in ("contested", "tie"):
            row["p"], row["g"] = m["points"] or 0, m["gap"]
    if race.get("recounted"):
        row["rc"] = 1
    if me.get("not_final"):
        row["nf"] = 1
        if me.get("recount"):
            row["rq"] = 1
    if held:
        row["h"] = 1
    said = plain(BE.status_lines(me)) if me else ""
    if said:
        row["st"] = said
    shown = [c for c in race["candidates"] if BE.same_name(c["name"]) not in held]
    for c in sorted(shown, key=lambda c: (-c["votes"], c["name"])):
        name = BE.same_name(c["name"])
        flags = ((WON if name in won else 0) | (INC if name in inc else 0)
                 | (WRITE_IN if c.get("write_in") else 0)
                 | (TIED if c["name"] in level and name not in won else 0))
        row["x"].append([c["name"], BE.letters(c["party"]), c["votes"],
                         "" if held else share_of(c["votes"], race, unopposed), flags,
                         BE.chip_slug(won.get(name))])
    return row


def primary_row(BE, e, ballot, key, race, day, inc, links):
    """One party's primary for a race, as its compact card: race_row's shape with "pp", the
    ballot. Its margin has no letter (election_margin), and it says a nominee is not settled
    where the files leave one so: a tie, unnamed write-ins enough to displace the last, or a
    write-in who is not on November's ballot for the party (primary_race). A tie the file's
    footnote settles says that a tie-breaker did."""
    m = BE.margin_of(key, race, day, None, ballot)
    unopposed = m["status"] == "unopposed"
    k = BME.KEY_RE.match(key)
    row = {"e": e, "i": f"{BE.race_id(key)}-{ballot.lower()}", "o": "S" if k.group(3) else "H", "pp": ballot,
           "n": k.group(3) or k.group(2), "t": ("State " if k.group(3) else "") + BE.race_name(key, race),
           "w": race.get("towns") or [], "k": race["seats"], "x": [], "m": EM.words(m), "b": EM.band(m), "s": m["status"]}
    if k.group(1):
        row["c"] = k.group(1)
    if m["status"] in ("contested", "tie"):
        row["p"], row["g"] = m["points"] or 0, m["gap"]
    if race.get("recounted"):
        row["rc"] = 1
    if any(c.get("nominated") is None for c in race["candidates"]):
        row["st"] = ("Tied for the last nomination" if m["status"] == "tie" else
                     "Not every nominee is settled by the file" if race["seats"] > 1 else
                     "The nominee is not settled by the file")
    elif m["status"] == "tie":
        # The reader marks one of two level candidates only on the file's own footnote
        # (parse_sos_primary_results.tie_breaker): "Tied" beside a check says why.
        row["st"] = "Tied for the last nomination, settled by a tie-breaker" if race["seats"] > 1 else \
            "Tied, settled by a tie-breaker"
    for c in sorted(race["candidates"], key=lambda c: (-c["votes"], c["name"])):
        name = BE.same_name(c["name"])
        flags = ((WON if c.get("nominated") is True else UNSETTLED if c.get("nominated") is None else 0)
                 | (INC if name in inc else 0) | (WRITE_IN if c.get("write_in") else 0))
        row["x"].append([c["name"], BE.letters(c["party"]), c["votes"], share_of(c["votes"], race, unopposed),
                         flags, links.get(name, "")])
    return row


def primary_rows(BE, e, day, doc, found):
    """(a primary's compact cards, {id: what each opens onto}); `found` is
    build_member_elections.primary_cards'."""
    out, cards = [], {}
    for ballot, key, race, inc, links in found:
        row = primary_row(BE, e, ballot, key, race, day, inc, links)
        out.append(row)
        body = BE.race_card(key, race, {}, doc, {}, day, {}, anchor=False, primary=ballot, inc=inc,
                            links=links, detail_only=True)
        cards[row["i"]] = S.clean_links(body + BE.inc_key(body))
    return out, cards


def listed(items):
    """"a", "a and b", "a, b and c"."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def primary_missing(doc, generals):
    """[(ballot, race key)] of the races a primary's document does not have: each district of
    that year's general or primary files, for each party whose files were read or refused."""
    have = {tuple(k.split("|", 1)) for k in doc["races"] if BME.KEY_RE.match(k.split("|", 1)[1])}
    parties = {b for b, _k in have}
    keys = {k for _b, k in have} | {k for k in generals if BME.KEY_RE.match(k)}
    return sorted(((b, k) for b in parties for k in keys if (b, k) not in have),
                  key=lambda x: (x[0], BME.race_order(x[1])))


def unread_words(missing, keys):
    """The races `missing` in words: "the Republican State Senate races and the Democratic race
    in Rockingham District 5". A chamber is named whole where every district of it is missing."""
    senate = {k for k in keys if k.startswith("S|")}
    said = []
    for b in sorted({b for b, _k in missing}):
        party = ST.party_words("adjective").get(b, b)
        mine = [k for x, k in missing if x == b]
        if senate and senate <= set(mine):
            said.append(f"the {party} State Senate races")
            mine = [k for k in mine if k not in senate]
        where = [("Senate District " + k.split("|")[1]) if k.startswith("S|")
                 else "{1} District {2}".format(*k.split("|")) for k in mine]
        if where:
            said.append(f"the {party} race{'s' if len(where) > 1 else ''} in {listed(where)}")
    return listed(said) if said else ""


def primary_year(BE, day, doc, generals, shown):
    """What the page needs of a primary beside its races: its day, its lines, and in "notes" what
    of it is not in the list and why."""
    keys = {k.split("|", 1)[1] for k in doc["races"] if BME.KEY_RE.match(k.split("|", 1)[1])} | set(generals)
    unread = unread_words(primary_missing(doc, generals), keys)
    have = {(b, k) for b, k, *_x in shown}
    left = Counter(b for b, k in (x.split("|", 1) for x in doc["races"]) if BME.KEY_RE.match(k) and (b, k) not in have)
    notes = ["The Secretary of State\u2019s files do not mark who was nominated. The check here is for the "
             "candidates with the most votes, as many as the race has seats."]
    if unread:
        notes.append(f"Not shown: {unread}. The Secretary of State\u2019s results file for {'it' if len(primary_missing(doc, generals)) == 1 else 'them'} "
                     "could not be read with certainty.")
    if left:
        words = listed([f"{n:,} {ST.party_words('adjective').get(b, b)}" for b, n in sorted(left.items())])
        n = sum(left.values())
        notes.append(f"Also left out: {words} race{'s' if n != 1 else ''} where the file has no vote for a candidate of that party.")
    surnames = any(doc["races"][f"{b}|{k}"].get("surnames") for b, k in have)
    return {"d": day, "pr": 1, **({"surnames": 1} if surnames else {}), "l": "2022" if BE.mapped(day) else "2012", "notes": notes}


def question_row(BE, e, c):
    """A ballot question's compact card: yes, no, and what was decided where the statewide
    count decides it."""
    yes, no = c["yes"], c["no"]
    row = {"e": e, "i": "q-" + str(BE.question_number(c.get("label"))), "o": "Q",
           "t": plain(BE.question_title(c)), "k": 0, "w": [],
           "x": [["Yes", "", yes, f"{100 * yes / (yes + no):.1f}%", 0, ""],
                 ["No", "", no, f"{100 * no / (yes + no):.1f}%", 0, ""]]}
    if c["kind"] != "local_cap":
        row["m"] = plain(BE.question_decision(c)[0])
    return row


def rows(BE, e, election, results, races_me, hand, inc, ballots, site):
    """(the election's compact cards, {id: what each opens onto})."""
    out, cards = [], {}
    tnotes, races = BE.totals_notes(results), results["races"]
    for key in sorted(races, key=BME.race_order):
        me = races_me.get(key) or {}
        mine = inc.get(key, frozenset()) - BE.held_names(hand, key)
        row = race_row(BE, e, key, races[key], me, election, hand, mine)
        out.append(row)
        body = BE.race_card(key, races[key], me, results, tnotes, election, hand, inc=mine,
                            anchor=False, detail_only=True)
        cards[row["i"]] = body + BE.inc_key(body)
    for c in ballots:
        if c["yes"] + c["no"] <= 0:
            continue
        row = question_row(BE, e, c)
        out.append(row)
        # The question's own block without the heading the card already carries.
        cards[row["i"]] = re.sub(r"^<div class=\"er-cards\"><article class=\"er-race\"><h3>.*?</h3>|</article></div>$",
                                 "", BE.ballot_block([c], site, results))
    return out, {k: S.clean_links(v) for k, v in cards.items()}


def year_row(BE, election, results):
    """What the page needs of an election beside its races: its day, its own page, whose lines it
    was held on, and what of it is not on file."""
    gone = BE.not_on_file_words(results)
    return {"d": election, "u": BE.page_path(election).strip("/").removesuffix(".html"),
            "l": "2022" if BE.mapped(election) else "2012",
            **({"gone": gone} if gone else {}),
            **({"surnames": 1} if any(r.get("surnames") for r in results["races"].values()) else {})}


def write(BE, into, found, primaries=()):
    """races.json and each election's cards, into the folder the pages are drawn in. `found` is
    [(election, results, races_me, hand, incumbents, ballots, site)], and `primaries`
    [(day, its document, build_member_elections.primary_cards')]; the list is newest first."""
    years, races = [], []
    generals = {f[0][:4]: f[1]["races"] for f in found}
    every = sorted([(f[0], f) for f in found] + [(p[0], p) for p in primaries], key=lambda x: x[0], reverse=True)
    for e, (election, it) in enumerate(every):
        if len(it) == 3:
            got, cards = primary_rows(BE, e, *it)
            years.append(primary_year(BE, *it[:2], generals.get(election[:4], {}), it[2]))
        else:
            _d, results, races_me, hand, inc, ballots, site = it
            got, cards = rows(BE, e, election, results, races_me, hand, inc, ballots, site)
            years.append(year_row(BE, election, results))
        races += got
        (Path(into) / f"{election}-cards.json").write_text(
            json.dumps(cards, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    (Path(into) / RACES).write_text(json.dumps(
        {"years": years, "abbr": ST.COUNTY_ABBR, "races": races}, ensure_ascii=False,
        separators=(",", ":")), encoding="utf-8")
    return races


def next_line(today):
    """The next election's dates (the owner, 19 November 2026: under the page's heading), folded
    to one line that gives the elections' own days: opened, the filing period too, and each with
    its law, as the Calendar has them (key_dates.election_dates_html). "" where none is ahead."""
    dates = KD.election_dates(today)
    if not dates:
        return ""
    said = "; ".join(f"{E(KD.name('en', d))}, {E(C.date_span(d.day, d.until, 'full', 'en') if d.until else C.date_words(d.day, 'full', 'en'))}"
                     for d in dates if not d.until)
    return (f'<details class="cs-next"><summary><b>Next elections:</b> {said}</summary>'
            + KD.election_dates_html(dates, today, "en", "h2", "kdnext") + "</details>")


def body(BE, items, primaries=(), today=None):
    """The page. `items` is [(election, its races)], newest first. The years' own pages are what
    a reader without scripts has."""
    today = today or build_date.today()
    years = " &middot; ".join(f'<a href="{BE.page_path(e).lstrip("/")}">{BE.year_of(e)}</a>' for e, _ in items)
    first = min(BE.year_of(e) for e, _ in items)
    return ('<div class="officials er-page cs-page"><p class="er-crumb"><a href="officials.html">Officials</a>'
            " &rsaquo; Elections</p><h1>Elections</h1>"
            f'<p class="lead">State Senate and State House races in the general elections{" and state primaries" if primaries else ""} '
            f"since {first}, from the Secretary of State&rsquo;s official results.</p>"
            + next_line(today)
            + CS.controls("elections", action="/elections/", hint="Candidate, town or district",
                          toggle="Filter by office, margin or county", data=f"{BE.OUT_DIR}/{RACES}",
                          label="Search the elections by candidate, town or district", picker="Election",
                          noscript="This search needs JavaScript. Without it, each general election&rsquo;s page "
                                   f"lists every race with its votes: {years}.")
            + "</div>")
