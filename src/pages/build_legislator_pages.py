#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-04.57
"""
An address for every sitting legislator, and the sitemap entries for them.

    python3 src/pages/build_legislator_pages.py --site site

/legislator/joseph-guthrie-rock-15.html is this site's search page with one
member open -- the same app.js, the same cards, the same roll call table as a
bill's page, drawing site/legislators/<id>.json.

It was once a page rendered here in Python: its own markup, its own
stylesheet, its own vote table, and no site header at all. It looked unlike
every other page on the site because it was written by different code, which is
the same problem the bill pages had and was fixed the same way.

WHAT A MEMBER'S PAGE ANSWERS

Which bills they put their name to, prime and co-sponsored, filterable by term
and outcome; every roll call they are recorded in, filterable by how they voted;
the district they sit for and the towns in it, ward by ward where a city is
split between members. Between a general election and the day after
Organization Day (proceedings.switch_day), a member the election sent back --
sitting or returning -- also has one line
saying so under their name, from site/members_elect.json alone (the person's
decisions of 16 October 2026); nobody else's page says anything about it.
And each new member-elect has a page of their own from site/elect_pages.json
until the General Court numbers them (write_elect_pages): a member's page in
the member-elect's form, built ahead from the same components (elect_body).

Writes site/legislator/<slug>.html and appends them to sitemap.xml. Each page
names the member's feed in its head, on the test build_feeds writes it on.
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

import build_date
import house_seats as HS
import seating
import slugs
import components as C
import member_links as ML
import shell as S
import structured as LD
import members as MEM
import build_members_elect as BME
from build_members_elect import for_pages as members_elect
# A request's own page's Share, which a member-elect's provisional page has too.
from build_request_pages import SHARE
from components import ELECT_KEY, elect_line, term_words, until_attrs
# A town page's slug and address, from the builder that writes them.
from build_town_pages import slug as town_slug, town_path

E = S.E


def person_slug(m):
    """A stable, readable address: "joseph-guthrie-rock-15".

    Name plus seat, because two members share a name often enough to matter --
    Sen. Pat Long and Rep. Patrick Long sit at the same time -- and a bare name
    would give one of them the other's page.
    """
    name = m.get("display_plain") or m.get("name") or ""
    if "," in name:
        last, first = [x.strip() for x in name.split(",", 1)]
        name = f"{first} {last}"
    name = re.sub(r"^(Rep\.|Sen\.)\s*", "", name).strip()
    seat = (m.get("district_label") or "").strip()
    if not seat:
        seat = f"{m.get('chamber','')}-{m.get('district','')}"
    raw = f"{name} {seat}"
    raw = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode()
    return slugs.slug(raw)


def describe(m, rec=None):
    """The sentence a search engine shows under the link. rec is the member's
    own JSON, whose service names each chamber of a page that joins two. A
    former member elected again has theirs said as a member-elect's
    (main sets elect_about while the members-elect file lasts)."""
    if m.get("elect_about"):
        return m["elect_about"]
    # THE SEAT ONCE. display_full already carries it -- "Rep. Aboul Khan (R -
    # Rock 30)" -- and the seat was appended again, so all 406 of these read
    # "(R - Rock 30) Rock 30." in a search result. The places come straight
    # after the name, because they are what a person searching a
    # representative's name is usually checking.
    who = m.get("display_full") or m.get("display") or m.get("name") or ""
    if not (m.get("display_full") or "") and m.get("district_label"):
        who = f"{who} ({m['district_label']})"
    body = "Senate" if m.get("chamber") == "S" else "House of Representatives"
    # Ward 2 before Ward 10, which the roster's own order does not give.
    towns = sorted(m.get("towns") or [],
                   key=lambda t: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", t)])
    # PAST TENSE FOR SOMEBODY WHO NO LONGER SERVES, and no towns: the roster
    # carries none for them, and the town map is today's, so "represents" would
    # be wrong twice over.
    #
    # The years are the record's rather than the career's -- roll calls here
    # begin in 1999, so somebody first sworn in before that appears from the
    # year the evidence starts. List the terms the record covers and leave the
    # wording plain: the case is rare enough that a sentence of hedging costs
    # the reader more than the imprecision does.
    #
    # EACH CHAMBER ITS OWN YEARS, where the page joins two (the deep walk of 6
    # November 2026). A member who sat in both and has left has one page, the
    # later chamber's, with every chamber's votes (build_site_v2.
    # former_movers), and the record's span under the page's chamber read
    # "Sen. Jeb Bradley (R - SD3) served in the New Hampshire Senate, 1999 to
    # 2024" of a senator whose 1999-2002 were in the House. The years are the
    # page's own "Votes on record" line's: member_links.service, years with a
    # roll call in that chamber.
    both = _chambers_served(rec, m)
    if m.get("former") and both:
        lead = f"{who} served in the New Hampshire {both}."
    elif m.get("former"):
        yrs = _served_years(m, rec)
        lead = (f"{who} served in the New Hampshire {body}"
                + (f", {yrs}." if yrs else "."))
    elif towns:
        # "and 1 more" hides a name in the space it takes to say so.
        shown = towns if len(towns) <= 7 else towns[:6]
        more = len(towns) - len(shown)
        places = (", ".join(shown[:-1]) + " and " + shown[-1] if len(shown) > 1 and not more
                  else ", ".join(shown) + (f" and {more} more" if more else ""))
        lead = f"{who} represents {places} in the New Hampshire {body}."
    else:
        lead = f"{who}, New Hampshire {body}."
    text = (f"{lead} Bills sponsored and every recorded roll call vote, from the "
            "General Court's own records.")
    # A clip at a word, not a slice: [:300] would cut a word in half the day a
    # member represented enough towns to reach it.
    return S.clip(text, 300)


def _said_years(spans):
    # "1999 to 2002, 2009 to 2014 and 2017 to 2018": one "and", at the end.
    said = [str(a) if a == b else f"{a} to {b}" for a, b in spans]
    return said[0] if len(said) == 1 else ", ".join(said[:-1]) + " and " + said[-1]


def record_spans(m, rec):
    """The years the record places a member in each chamber (the page's "On Record" line),
    as app.js's `spans` works them out: member_links.record_spans over the member's own
    service, else their attendance terms, with the 1989-1998 terms the General Court's
    sponsor record places them in (`past_terms`) added to the chamber it names. [] where the
    record gives nothing. Without past_terms and a roll-call service this is what the
    page said before."""
    rec, m = rec or {}, m or {}
    past = rec.get("past_terms") or m.get("past_terms") or {}
    att = []
    for t in (rec.get("attendance") or {}):
        a = str(t).split("-")
        if a[0].isdigit():
            att.append([int(a[0]), int(a[1]) if len(a) > 1 and a[1].isdigit() else int(a[0])])
    if not att and past:
        s = m.get("served") or {}
        a, b = str(s.get("first") or "")[-4:], str(s.get("last") or "")[-4:]
        if a.isdigit() and b.isdigit():
            att = [[int(a), int(b)]]
    return ML.record_spans(rec.get("service") or [], att, m.get("chamber") or "", past)


_RECORDS = {}


def member_record(site, m):
    """The member's own file (site/legislators/<id>.json), which the page's "On Record" line
    is worked out from; {} where it is not there."""
    p = Path(site) / "legislators" / f"{m.get('id')}.json"
    try:
        st = p.stat()
        key = (str(p), st.st_mtime_ns, st.st_size)
        if key not in _RECORDS:
            _RECORDS.clear()
            _RECORDS[key] = json.loads(p.read_text(encoding="utf-8"))
        return _RECORDS[key]
    except (OSError, ValueError):
        return {}


def record_years(site, m):
    """The years the member's page puts on its "On Record" line, as
    record_spans works them out -- [{"chamber": "H", "spans": [[1989,
    2000]]}, ...], the 1989-1998 terms included (past_terms) -- so the directory and the
    site search give the years the page does (the owner, 14 November 2026: a directory line
    read "1999-2000" beside a page that said 1989-2000). [] where the record gives nothing."""
    return [c for c in record_spans(m, member_record(site, m))
            if c.get("chamber") in ("H", "S") and c.get("spans")]


def on_record_text(m, rec):
    """"House, 1991–2024 · Senate, 1993–1994": app.js's On Record line as plain text."""
    return " · ".join(
        f"{'Senate' if c['chamber'] == 'S' else 'House'}, "
        + ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in c["spans"])
        for c in record_spans(m, rec))


def _chambers_served(rec, m=None):
    """"House of Representatives, 1999 to 2002, and Senate, 2009 to 2024": each
    chamber of a page that joins two, in the order it was first sat in, with
    the years it has a recorded roll call (the member's own service, as
    member_links.service writes it: [{"chamber": "H", "spans": [[1999,
    2002]]}, ...]). "" for a page of one chamber, or none on record."""
    svc = [c for c in ((rec or {}).get("service") or [])
           if c.get("chamber") in ("H", "S") and c.get("spans")]
    if (rec or {}).get("past_terms") or (m or {}).get("past_terms"):
        # 1989-1998 terms the sponsor record adds, each to its own chamber.
        svc = [c for c in record_spans(m, rec) if c.get("chamber") in ("H", "S") and c.get("spans")]
    if len({c["chamber"] for c in svc}) < 2:
        return ""
    years = _said_years
    return ", and ".join(
        f"{'Senate' if c['chamber'] == 'S' else 'House of Representatives'}, {years(c['spans'])}"
        for c in svc)


def _served_years(m, rec=None):
    """"2013 to 2026", or "1989 to 1990 and 2003 to 2010": the years of the RECORD
    this site holds for a member, in runs.

    The RECORD, which is not always the service: roll calls here begin in 1999
    and bills in 1989. Without earlier terms it is one span, the first to the
    last day served, and somebody who took their seat in 1985 and left in 2002
    appears from 1999. With them (`past_terms`, the 1989-1998 terms the General
    Court's sponsor record places them in) it is the years of the page's "On
    Record" line (record_spans), in runs: the span since 1999 first to last, or
    each chamber's own where a service list joins two, and a 1989-1998 term
    joined to it, or to another 1990s term, only where the terms run into each
    other. The same member, placed in 1989-1990 by the bills they sponsored,
    appears from 1989; a term the record lacks between a 1990s run and the
    rest is shown as a gap, never bridged. The wording stays plain: the case is
    rare enough that a sentence of hedging costs the reader more than the
    imprecision does. The one place it is still worth avoiding is structured
    data, which asserts a startDate as fact with no prose around it;
    structured.person says so.

    One year where both ends fall in it, because "2026 to 2026" reads as a
    fault rather than as a fact.
    """
    s = m.get("served") or {}
    a, b = str(s.get("first") or "")[-4:], str(s.get("last") or "")[-4:]
    if (rec or {}).get("past_terms") or m.get("past_terms"):
        # THE 1989-1998 TERMS THE SPONSOR RECORD PLACES THEM IN come first, as the
        # page's "On Record" line says them (record_spans).
        # Runs, never one span across a term the record lacks: "1989 to 1990 and 2003 to 2010".
        spans = sorted(sp for c in record_spans(m, rec) for sp in c["spans"])
        runs = []
        for x, y in spans:
            if runs and ML._term(x) <= ML._term(runs[-1][1]) + 2:
                runs[-1][1] = max(runs[-1][1], y)
            else:
                runs.append([x, y])
        if runs:
            return _said_years(runs)
    if not (a.isdigit() and b.isdigit()):
        return ""
    return a if a == b else f"{a} to {b}"


def heading(m):
    """The member's name as their own page heads it, and as its title and
    link card give it: "Former Rep. Michael Gunski (R - Hills 6)" for somebody
    who has left.

    THE WORD JOINS THE HONORIFIC, as the person settled it in September: a
    legislator who has left is written "Former Rep. David Smith", in the name
    itself and never as a chip, badge or pill beside it, on their own page and
    in search results -- and nowhere else, so a roll call, a sponsor list or a
    committee roster names them exactly as it names a sitting member, and
    nothing says why they left. The honorific is the record's own, the office
    they last held under it. A name with no honorific ("Member #377204") is
    left as it is, and the page's line under it keeps saying "Former member".
    """
    who = m.get("display_full") or m.get("display") or m.get("name") or ""
    return f"Former {who}" if m.get("former") and re.match(r"(Rep|Sen)\. ", who) else who


# The honorific in full, as the roster's own title field gives it.
HONORIFIC_FULL = {"Rep.": "Representative", "Sen.": "Senator"}


def head_name(m):
    """The heading at the top of the member's own page: heading() with the
    honorific in full -- "Representative James Spillane (R - Rock 2)",
    "Senator Sharon Carson (R - SD14)", "Former Representative Michael
    Gunski (R - Hills 6)" -- as the person asked on 9 October 2026 ("Member
    pages should list their title along with their name at the top like
    Senator Sharon Carson or Representative James Spillane"). app.js's
    fullTitle draws the page's heading the same way. The page's title and
    link card keep heading()'s short form, as every list does."""
    return re.sub(r"^(Former )?(Rep\.|Sen\.) ",
                  lambda g: f"{g.group(1) or ''}{HONORIFIC_FULL[g.group(2)]} ", heading(m))


# How many of a member's bills and votes the plain page lists: the newest,
# with the count of the rest. The longest-serving members filed over a
# thousand bills and cast tens of thousands of votes; the page app.js draws
# pages through them all, and so does the JSON linked below.
STATIC_BILLS, STATIC_VOTES = 200, 100


def elected_pages(elect):
    """{(id, slug): race key} for each member-elect the members-elect file
    links to a page: a sitting member re-elected, or a former member
    returning. A new person has no page and is not here.

    ONE LINE ON THEIR OWN PAGE, AND ONLY THEIRS (the person's decisions of 16
    October 2026). The file names the id and the page together only on a
    certain match, so the line goes on the page that is both -- never on
    another record of the same name -- and says nothing on any other page:
    a sitting member who is not on the list is not said to be anything."""
    out = {}
    for key, race in ((elect or {}).get("races") or {}).items():
        for e in race.get("elected") or []:
            if e.get("k") in ("sitting", "former") and e.get("id") and e.get("s"):
                out[(str(e["id"]), str(e["s"]))] = key
    return out


def elected_info(elect):
    """{(id, slug): {"key", "k", "p"}} for the same members as elected_pages,
    with the file's own word for who they are (`k`: "sitting" or "former")
    and the party letter the results print."""
    out = {}
    for key, race in ((elect or {}).get("races") or {}).items():
        for e in race.get("elected") or []:
            if e.get("k") in ("sitting", "former") and e.get("id") and e.get("s"):
                out[(str(e["id"]), str(e["s"]))] = {"key": key, "k": e["k"], "p": e.get("p") or ""}
    return out


def elect_where(key):
    """'Hillsborough 16' for the House, 'Senate District 8' for the Senate,
    from a race key ('H|Hillsborough|16', 'S|8'): elect_district's words for
    a race, as the provisional pages say them."""
    m = ELECT_KEY.fullmatch(str(key or ""))
    if not m:
        return ""
    return f"Senate District {m.group(3)}" if m.group(3) else f"{m.group(1)} {m.group(2)}"


def elect_mode(m, info):
    """How a member the election sent back is drawn on their own page, from the
    file's word and the record the page is for:

      "returning"  a former member elected again (the file says `former`, and
                   the record being drawn is former.json's): the page is the
                   member-elect's, in the form of a new member-elect's, with
                   their earlier service kept below it;
      "chamber"    a sitting member elected to the other chamber (Rep. for
                   Hills 30, elected Senator): headed as that chamber's
                   member-elect, "Senator-elect James Creighton (R)" (the
                   owner, 17 November 2026: 'link the new member pages as
                   Sen. "Elect" Laura Telerski for the title but connect it
                   to their house record as well'), the page their record,
                   the seat they hold now and its towns on the line, with
                   the election shown beside it;
      ""           anyone else, the re-elected: the page as it was, with the
                   one line.

    All of it exists only while the members-elect file does, which ends the
    day after they take office (build_members_elect.for_pages, until_of)."""
    if not info:
        return ""
    if info["k"] == "former" and m.get("former"):
        return "returning"
    if info["k"] == "sitting" and not m.get("former") \
            and str(m.get("chamber") or "")[:1].upper() != info["key"].split("|")[0]:
        return "chamber"
    return ""


def elect_member_name(m):
    """'Benjamin Baroody' from the record's own label ('Rep. Benjamin Baroody'),
    with no honorific: the name as the provisional pages head a member-elect."""
    plain = str(m.get("display_plain") or m.get("display_full") or "").split(" (")[0]
    return re.sub(r"^(Rep|Sen)\. ", "", plain).strip()


def elect_title(chamber):
    """A member-elect's title, by the chamber they were elected to: "Rep.-elect"
    for the House, "Sen.-elect" for the Senate -- the words the
    Officials page's Members-Elect tab gives them (officials_tabs.elect_chip,
    the owner's walk of dry run 8, 8 November 2026), which the owner asked
    for in the search as well on 16 November 2026: 'use their title as Rep.
    "Elect" Heather Denier instead of just their first name'. The search's
    rows carry it (build_indexes.elect_rows), and the head of their own page
    spells it out (elect_heading). Ends with the members-elect, on the day
    they take office."""
    import i18n
    return (i18n.say("en", "elect.title_sen", "Sen.-elect") if chamber == "S"
            else i18n.say("en", "elect.title_rep", "Rep.-elect"))


def elect_heading(title, name, party=""):
    """The heading at the top of a member-elect's own page: their title with
    the honorific in full, as head_name spells a member's ("Representative
    James Spillane"), then the name and the party -- "Representative-elect
    Heather Deiner (D)" for `title` "Rep.-elect" (elect_title), and from
    the day after they take office a member's, "Representative Heather Deiner (D)"
    for "Rep.". It was the name and party alone, "Heather Deiner (D)", until
    the owner asked for the title on 16 November 2026. app.js's
    renderMemberHead heads a returning member-elect's page the same way,
    from GR_ELECT's title (fullTitle)."""
    full = re.sub(r"^(Rep\.|Sen\.)", lambda g: HONORIFIC_FULL[g.group(1)], str(title or ""))
    return " ".join(x for x in (full, str(name or "")) if x) + (f" ({party})" if party else "")


def elect_back(m, info):
    """What a member-elect's own page is told besides the line, or None where
    it is drawn as before: {"mode", "name", "party", "where", "head",
    "title"}. `where` is the sentence a provisional page says ("Member-elect
    of the New Hampshire House of Representatives, Hillsborough 16."), `head`
    the page's title ("Benjamin Baroody (D), member-elect"), and `title` the
    one they are headed with, by the chamber they were elected to
    (elect_title)."""
    mode = elect_mode(m, info)
    if not mode:
        return None
    name = elect_member_name(m)
    return {"mode": mode, "name": name, "party": info["p"],
            "where": f"Member-elect of the {CHAMBER_WORDS[info['key'].split('|')[0]]}, "
                     f"{elect_where(info['key'])}.",
            "head": f"{name} ({info['p']}), member-elect" if info["p"] else f"{name}, member-elect",
            "title": elect_title(info["key"].split("|")[0])}


def town_pages(site):
    """{slug: address} of every town page build_town_pages writes: one for
    each town and ward site/districts.json holds."""
    f = site / "districts.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    return {town_slug(t, w): town_path(t, w) for t, wards in d.items() for w in wards}


def towns_linked(towns, pages):
    """{town: address} for each of a member's towns that has a page (the
    audit of 25 October 2026, S6). The roster writes a ward "Concord Ward
    3", which is its page's slug in words; a place it spells otherwise than
    the district maps ("Atk. & Gilmanton Academy Gt") has no page by that
    name, and is left as words rather than linked to a page that is not
    there."""
    return {t: pages[town_slug(t, "0")] for t in towns if town_slug(t, "0") in pages}


CHAMBER_WORDS = {"H": "New Hampshire House of Representatives", "S": "New Hampshire Senate"}
# Not indexed until the General Court numbers the person and the page is
# their regular one (Alice, B2, 7 November 2026).
ELECT_ROBOTS = '<meta name="robots" content="noindex,follow">'


def elect_district(p):
    """'Sullivan 7' for the House, 'Senate District 2' for the Senate."""
    return (f"Senate District {p['district']}" if p.get("chamber") == "S"
            else f"{p.get('county')} {p.get('district')}")


def join_and(items):
    """"A, B and C", as app.js's joinList joins a member's towns."""
    items = list(items)
    return f"{', '.join(items[:-1])} and {items[-1]}" if len(items) > 1 else "".join(items)


def elect_ord(n):
    """"1st", "2nd", "3rd", "11th": app.js's electionOrd, in English."""
    t = n % 100
    return f"{n}{'th' if 11 <= t <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def election_row_html(r):
    """One row of a member's Elections tab as app.js's electionRow draws it --
    the election day linked to its race's card on the elections page, the race
    (electionRace), the result in the elections page's words (electionResult)
    and the votes, with the share for a race of one seat -- from the row
    build_member_elections.race_row writes."""
    k = str(r.get("k") or "").split("|")
    senate = k[0] == "S"
    where = f"District {C.esc(k[1])}" if senate else f"{C.esc(k[1])} {C.esc(k[2] if len(k) > 2 else '')}"
    seats = "1 seat" if r.get("s") == 1 else f"{C.esc(r.get('s'))} seats"
    race = (f"{'Senate' if senate else 'House'}, {where}"
            f' <span class="dim">({seats}{", floterial" if r.get("fl") else ""})</span>')
    word = {"won": "Elected", "lost": "Not elected", "tie": "Tied for the last seat"}.get(
        r.get("r"), "Result not final")
    place = f", {elect_ord(r['pl'])} of {r['of']}" if r.get("pl") and r.get("of") else ""
    result = (C.esc(word) + C.esc(place)
              + (" &mdash; a recount was requested" if r.get("r") == "open" and r.get("rq") else "")
              + (' <span class="dim">Recounted</span>' if r.get("rc") else ""))
    share = f' <span class="dim">({r["sh"]:.1f}%)</span>' if r.get("sh") is not None else ""
    href = f"/elections/{r.get('d')}-general#{r.get('a')}"
    return (f'<tr>\n    <td class="d" data-l="Election"><a href="{C.esc(href)}">'
            f'{C.esc(C.date_words(r.get("d")))}</a></td>\n'
            f'    <td class="b" data-l="Race">{race}</td>\n'
            f'    <td class="v" data-l="Result">{result}</td>\n'
            f'    <td class="o" data-l="Votes">{r.get("v", 0):,}{share}</td></tr>')


def request_card(r):
    """A bill request as its card on a member's page (app.js lsrCardHtml) --
    components.bill_card with the request's word as its chip, the title, the
    sponsor's chip, the kind and the topic, and its rail -- drawn whole, for a
    page built ahead, as a session day's cards are: its number goes to the
    request's own page, or to the bill it became, where the rest is."""
    ch = C.WORDBOOK["chips"]
    word = r.get("chip") or r.get("status") or ""
    cls = (ch["chip"].get(word) or ch.get("by_status", {}).get(r.get("status") or "")
           or (ch.get("request", {}).get(word) if r.get("lsr") else "")
           or ch["kind"].get(r.get("kind") or "") or "")
    who = r.get("sponsor_label") or r.get("sponsor") or ""
    party = r.get("sponsor_party") or (re.search(r"\(([A-Z])\b", who) or [None, ""])[1]
    topic = "" if (r.get("topic") == "Miscellaneous"
                   and r.get("topic_by") in ("granite record", "title")) else (r.get("topic") or "")
    kind = " · ".join(x for x in (r.get("body_label"), topic) if x)
    card = C.bill_card({
        "id": r.get("id"), "href": "", "n": r.get("n"), "year": "", "word": word, "cls": cls,
        "title": r.get("title"),
        "byline": C.bill_byline({"display_full": who, "party": party, "slug": r.get("sponsor_slug") or ""}
                                if who else None, [], kind, "", {}),
        "rail": C.rail_html(r.get("rail") or []), "open": None, "body": None, "card": "lsr"})
    num = f'<span class="cnum" translate="no">{C.esc(r.get("n"))}</span>'
    to = r.get("moved_to") or r.get("address")
    return card.replace(num, f'<span class="cnum" translate="no"><a href="{C.esc(to)}">{C.esc(r.get("n"))}</a></span>'
                        if to else num, 1)


def elect_requests_pane(reqs, req_meta, co=()):
    """The requests tab: the member page's own words for a term of requests
    (app.js renderMemberRequests) and their cards -- `reqs`, the ones they
    filed, then `co`, the ones that name them a co-sponsor, counted in their
    Co-sponsored tab's words (the owner, 1 December 2026: "Yes, co-sponsors
    too"); where the requests' list names none of their own, that none is
    filed yet (the owner, 16 November 2026: "whether they have filed any LSRs
    yet"), above any they co-sponsor."""
    year = C.esc((req_meta or {}).get("year") or "")
    # Alice's two sentences, as the bill search says them, and how many are theirs.
    # "Not bills yet" only of a list none of which is filed (app.js requestsNote).
    lead = ("Requests become bills as they are filed." if any(r.get("filed") and not r.get("withdrawn")
                                                              for r in [*reqs, *(co or [])])
            else "Requests, not bills yet.")
    note = (f'<p class="src lsrnote"><b>{lead}</b> Each one, called an LSR '
            "(Legislative Service Request), is a member&rsquo;s request to have a bill drafted: "
            "a title and its sponsors, nothing more, until it is filed as a numbered "
            f"{year} bill. Some are withdrawn first. ")

    def counted(rows, said):
        left = sum(1 for r in rows if r.get("withdrawn"))
        return (said + (f", {left:,} of them withdrawn" if left else "") + ".</p>"
                '<div class="cards">' + "".join(request_card(r) for r in rows) + "</div>")
    out = (note + counted(reqs, f"{len(reqs):,} filed for {year}") if reqs
           else f'<p class="src">No bill requests filed for {year} yet.</p>')
    if co:
        out += ('<p class="src">' if reqs else note) + counted(co, f"{len(co):,} co-sponsored for {year}")
    return out


UP_NAMES = {"filing": "Filing period for the primary", "primary": "State primary",
            "general": "General election"}


def upcoming_html(u):
    """A seat's upcoming elections as a member's Elections tab draws them
    (app.js electionUpcoming), from build_member_elections.upcoming's "up":
    the heading, and a card naming the seat (electionRace's words) with each
    day, the election and its law. "" where there is none."""
    if not u or not u.get("e"):
        return ""
    k = str(u.get("k") or "").split("|")
    senate = k[0] == "S"
    where = f"District {C.esc(k[1])}" if senate else f"{C.esc(k[1])} {C.esc(k[2] if len(k) > 2 else '')}"
    seats = "1 seat" if u.get("s") == 1 else f"{C.esc(u.get('s'))} seats"
    race = (f"{'Senate' if senate else 'House'}, {where}"
            f' <span class="dim">({seats}{", floterial" if u.get("fl") else ""})</span>')
    rows = []
    for e in u["e"]:
        law = (f'<a href="{C.esc(e["href"])}">RSA {C.esc(e["sec"])}</a>' if e.get("href")
               else f"RSA {C.esc(e['sec'])}")
        if e.get("act") and e.get("from"):
            law = f"{law}, as amended by {C.esc(e['act'])}, from {C.esc(C.date_words(e['from'], 'full'))}"
        day = C.date_span(e["d"], e["u"], "medium") if e.get("u") else C.date_words(e["d"])
        rows.append(f'<li><span class="er-up-d">{C.esc(day)}</span>\n      '
                    f'<span class="er-up-w">{C.esc(UP_NAMES.get(e["w"], e["w"]))}</span> '
                    f'<span class="er-up-law">{law}</span></li>')
    return ('<h3 class="er-cycle">Upcoming elections</h3><div class="er-cards er-stack">'
            f'<article class="er-race er-up"><div class="er-hd"><h4>{race}</h4></div>'
            f'<ul class="er-up-rows">{"".join(rows)}</ul></article></div>')


def elect_elections_pane(p, doc):
    """The Elections tab: the race that elected them, as a member's Elections
    tab draws a race (election_row_html), the seats of the race still not
    final where there are any, in the members-elect block's words, and the
    source -- the Secretary of State's results, the day the race's file was
    saved, and the elections page the row links to; and above the race, the
    seat's upcoming elections (upcoming_html, from "up"). "" where the list
    carries no result (a page written before it did)."""
    r = p.get("result")
    if not r:
        return ""
    out = ['<p class="src">The election that sent them to the General Court, as the Secretary of '
           "State counted it. A share is of every vote cast in the race, write-ins included; a "
           "race for more than one seat gives none, because a voter could choose several.</p>",
           # Their seat's next elections, above the race, as on a member's tab.
           upcoming_html(p.get("up")),
           '<table class="votes vfull"><thead><tr><th>Election</th>\n      <th>Race</th>'
           "<th>Result</th>\n      <th>Votes</th></tr></thead>\n      <tbody>"
           + election_row_html(r) + "</tbody></table>"]
    nf = int(r.get("nf") or 0)
    if nf:
        # Their own seat is final: the winners with the fewest votes give way to
        # the seats not final (build_members_elect), and this person is drawn.
        out.append('<p class="elnf"><b>Result not final</b> for the last '
                   + ("" if nf == 1 else f"{nf} ") + f"of the district&rsquo;s {C.esc(r.get('s'))} seats"
                   + (" &mdash; a recount was requested" if r.get("rq") else "") + ".</p>")
    src = p.get("source") or {}
    files = (f'<a href="{C.esc(src["url"])}" rel="noopener">results file</a>' if src.get("url")
             else "results file")
    year = str(doc.get("election") or r.get("d") or "")[:4]
    out.append('<p class="src">Source: the New Hampshire Secretary of State&rsquo;s official '
               f"results, read from its {files}"
               + (f" saved {C.esc(C.date_words(src['saved'], 'full'))}" if src.get("saved") else "")
               + f', and shown on the elections pages: <a href="/elections/{C.esc(r.get("d"))}-general">'
               f"{C.esc(year)} general election</a>. The row links to its race there.</p>")
    return "".join(out)


def elect_body(p, doc, reqs, req_meta, places, today, path="", base="", co=()):
    """A new member-elect's provisional page (build_elect_pages.py), in the
    member page's own parts and words (the owner, 16 November 2026: "labeled
    as such with whatever information that is possible to fill out like
    district and whether they have filed any LSRs yet"):

      the record's head, as a returning member-elect's own page is headed
        (app.js renderMemberHead): the trail ending "Member-elect", their
        name as the ballot prints it, titled (elect_heading: "Representative-elect
        Heather Deiner"), with the party it prints, the bar in
        that party's ink, the line saying what they were elected to and the
        towns of the district, each to its page, and the earlier service the
        person confirmed, where there is any; Cite this page and Share;
      the election's line, "Elected ... Takes office ...", and that their
        seat, committees and record are added as the General Court
        publishes them;
      the record's tab strip, its panes built ahead (as a request's own
        page has them): their requests for the next session, as a member's
        page lists them, or that none is filed yet, and then `co`, the ones
        that name them a co-sponsor, the tab counting both; and the race that
        elected them, as a member's Elections tab draws it, with any seats
        still not final and the source and its day.

    No contact detail, no votes, no seat and no committees: none is
    published for them until the General Court numbers them, when this
    becomes their regular page. From the day after they take office (the
    file's "until", the day after Organization Day: build_elect_pages, THE
    DAY AFTER ORGANIZATION DAY) the trail says Representative or Senator,
    the line a member of the chamber, and the election's line that they took
    office on Organization Day. `path` is the page's own,
    /legislator/<slug>.html where none is given, and `base` the site's
    address."""
    gone = BME.until_of(doc)
    took = bool(gone) and today >= gone.isoformat()
    path = path or f"/legislator/{p['slug']}.html"
    base = base or "https://graniterecord.org"
    ch = p.get("chamber")
    party = p.get("party") or ""
    code = party if len(party) == 1 else "X"
    # THEIR TITLE, A MEMBER'S FROM THE DAY THEY TAKE OFFICE (elect_heading).
    name = C.esc(elect_heading(("Sen." if ch == "S" else "Rep.") if took else elect_title(ch),
                               p["name"], party))
    towns = p.get("towns") or []
    places = places or {}
    where = (f"{'Member' if took else 'Member-elect'} of the "
             f"{CHAMBER_WORDS.get(ch, 'General Court')}, {elect_district(p)}")
    # The line a member's page has: the seat, then its towns, each to its page,
    # each dot held to the words before it.
    line = "&nbsp;&middot; ".join(x for x in (
        C.esc(where), join_and(f'<a href="{C.esc(places[t])}">{C.esc(t)}</a>' if t in places else C.esc(t)
                           for t in towns)) if x)
    facts = []
    # Earlier service the person confirmed by hand (hand "prior"): the seat as
    # it was labelled then and its terms, with no link, since no page of a
    # member is theirs. Each term as a reader sees one, "1993–1994" (term_words):
    # the hand file's keys keep the hyphen.
    pr = p.get("prior")
    if pr:
        facts.append(["Earlier service", C.esc(pr.get("seat") or "") + ", "
                      + ", ".join(C.esc(term_words(t)) for t in pr.get("terms") or [])])
    # Their seat in Representatives Hall, as a member's page names it, once the General Court's
    # members page gives one (house_seats.py) and they have taken office.
    seat = HS.seat_of({"chamber": ch, "slug": p.get("slug")}, HS.in_force()) if took else ""
    if seat:
        facts.append(["Seat", C.esc(seating.plate(seat))])
    cite = S.cite_block(path, f"{p['name']}" + (f" ({party})" if party else "")
                        + ("" if took else ", member-elect") + " | Granite Record", base, S.cited())
    assert cite.endswith("</div>"), "the citation block no longer ends its row"
    head = C.record_head({
        "trail": [["Officials", "officials"],
                  ["Member-elect" if not took else "Senator" if ch == "S" else "Representative", ""]],
        "title": name, "line": line, "facts": facts,
        "actions": cite[:-len("</div>")] + SHARE + "</div>", "kind": f"member rh-p{code}"})
    day = C.esc(C.date_words(doc["takes_office"], "full"))
    elected = (f'<p class="elline">Elected {C.esc(C.date_words(doc["election"], "full"))}. '
               + (f"Took office {day}." if took else f"Takes office {day}.") + "</p>"
               + f'<p class="src">Their {"" if seat else "seat, "}committees and record are added '
               "here as the General Court publishes them.</p>")
    panes = []
    if (req_meta or {}).get("term"):
        panes.append(("requests", (req_meta or {}).get("label") or "Bill Requests",
                      len(reqs) + len(co), elect_requests_pane(reqs, req_meta, co)))
    race = elect_elections_pane(p, doc)
    if race:
        panes.append(("elections", "Elections", 1, race))
    rid = "elect"
    # The strip carries the page's own address (app.js's ssTabs writes it as a tab is turned to):
    # the clean one the host serves, as a request's own page's strip has it.
    tabs = (C.record_tabs(rid, [[k, word, n] for k, word, n, _b in panes], panes[0][0], S.canon(path))
            + "".join(f'<div class="pane sspane" role="tabpanel" id="pane_{rid}_{k}" '
                      f'aria-labelledby="tab_{rid}_{k}" tabindex="0" data-t="{k}"'
                      f'{" data-on" if i == 0 else ""}><h2 class="ssph">{C.esc(word)}</h2>{b}</div>'
                      for i, (k, word, _n, b) in enumerate(panes))) if panes else ""
    return head + elected + tabs


def took_line(took):
    """A former member elected again's line on their own page from the day
    after Organization Day until the roster turns (members.seat_switched's
    "took", {"election", "day"}): "Elected November 3, 2026. Took office
    December 2, 2026.", the words a new member's provisional page says that
    day (elect_body), or "" where `took` names no days. app.js's
    renderMemberHead draws the same line from their own file's "took"."""
    e, d = str((took or {}).get("election") or ""), str((took or {}).get("day") or "")
    if not (C.UNTIL_DAY.fullmatch(e) and C.UNTIL_DAY.fullmatch(d)):
        return ""
    return (f'<p class="elline">Elected {C.esc(C.date_words(e, "full"))}. '
            f'Took office {C.esc(C.date_words(d, "full"))}.</p>')


def write_elect_pages(site, out, t, base, written_slugs, pages_of_towns, today):
    """Each new member-elect's provisional page, from site/elect_pages.json:
    noindex and out of the sitemap until numbered (B2). A slug a member's page
    was written at this run is not overwritten. Returns how many."""
    f = site / "elect_pages.json"
    if not f.is_file():
        return 0
    doc = json.loads(f.read_text(encoding="utf-8"))
    meta = json.loads((site / "meta.json").read_text(encoding="utf-8")) \
        if (site / "meta.json").is_file() else {}
    req_meta = meta.get("requests") or {}
    rows = []
    if req_meta.get("term") and (site / "idx" / f"{req_meta['term']}.json").is_file():
        rows = json.loads((site / "idx" / f"{req_meta['term']}.json").read_text(encoding="utf-8"))
    n = 0
    for p in doc.get("pages") or []:
        slug = p["slug"]
        if slug in written_slugs:
            continue
        path = f"/legislator/{slug}.html"
        reqs = [r for r in rows if r.get("sponsor_slug") == slug]
        # And the ones naming them a co-sponsor, as their Co-sponsored tab
        # finds them (app.js memberRequests), one of their own not twice.
        co = [r for r in rows if r.get("sponsor_slug") != slug
              and any(c.get("slug") == slug for c in r.get("cosponsors") or [])]
        places = towns_linked(p.get("towns") or [], pages_of_towns)
        who = f"{p['name']}" + (f" ({p['party']})" if p.get("party") else "")
        gone = BME.until_of(doc)
        if not gone or today < gone.isoformat():
            who += ", member-elect"
        # The citation is in the head's actions, as a request's own page has it
        # (elect_body), so the page writes none above the head.
        page = S.page(t, path=path, base=base, title=f"{who} | Granite Record",
                      og_title=who, og_image="og-legislator.png",
                      og_alt="Granite Record: legislators and their voting records",
                      description=(f"{p['name']}, elected to the {CHAMBER_WORDS.get(p.get('chamber'), 'General Court')} "
                                   f"for {elect_district(p)} on {S.date_words(doc['election'], 'full')}."),
                      globals={"GR_STATIC": True}, noscript="", cite=False,
                      skip_label="Skip to this member-elect", nav_current="officials.html",
                      nav_item="members-elect", sr_title="")
        body = elect_body(p, doc, reqs, req_meta, places, today, path, base, co)
        page = page.replace('<div id="results"></div>', f'<div id="results">{body}</div>', 1)
        page = page.replace('<link rel="canonical"', ELECT_ROBOTS + '\n<link rel="canonical"', 1)
        assert ELECT_ROBOTS in page, f"{path}: the template has no canonical link to put noindex before"
        (out / f"{slug}.html").write_text(S.clean_links(page), encoding="utf-8")
        n += 1
    return n


def last_vote_day(rec):
    """The ISO day of the member's latest recorded vote, from their own JSON
    (its "d" is M/D/YYYY), or None where they have none: the day their page's
    record last changed, for the citation's date (shell.cited)."""
    best = ""
    for x in (rec or {}).get("votes") or []:
        d = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", str(x.get("d") or ""))
        if d:
            best = max(best, f"{d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}")
    return best or None


def static_record(m, rec, elected="", places=None, back=None, until=""):
    """THE MEMBER'S RECORD IN THE PAGE ITSELF, for a reader with no
    JavaScript (the SEO review of 12 October 2026; shell.page's static).
    It replaced a <noscript> line saying the page needs JavaScript. m is the
    roster's row, rec the member's own JSON (legislators/<id>.json), which
    the page app.js draws reads too. `elected` is the member-elect's line
    (components.elect_line) where the member is one, under the heading,
    which is left as it is until they take office. `places` is towns_linked's
    {town: address}, each town in it a link to its page. `back` is
    elect_back's, for a former member elected again or a member elected to the
    other chamber: the first is headed as a new member-elect's page is, its
    earlier seat kept below; the second is headed as that chamber's
    member-elect (17 November 2026), its record below as it was, and says
    the election beside it. `until` is components.until_attrs for the day they
    take office, which a fact drawn only while the members-elect file lasts
    carries beside data-elect."""
    rec = rec or {}
    yrs = _served_years(m, rec) if m.get("former") else ""
    titled = heading(m).startswith("Former ")
    back = back or {}
    returning = back.get("mode") == "returning"
    if returning:
        # Word for word the new member-elect's page (elect_body): the name,
        # titled (elect_heading), and party, "Member-elect of the ...,
        # district.", the election's line.
        out = ['<div class="static-rec" id="static-rec">',
               f"<h1>{E(elect_heading(back.get('title'), back['name'], back.get('party')))}</h1>",
               f"<p>{E(back['where'])}</p>"]
        if elected:
            out.append(elected)
        out.append(f"<p>Earlier seat: {E(m.get('display_full') or m.get('display') or '')}</p>")
        elected = ""
    elif back.get("mode") == "chamber":
        # Headed as the other chamber's member-elect, the seat held now said
        # beside it, as app.js's renderMemberHead draws the page (its line).
        out = ['<div class="static-rec" id="static-rec">',
               f"<h1>{E(elect_heading(back.get('title'), back['name'], back.get('party')))}</h1>",
               f"<p>{E(back['where'])}</p>",
               f"<p>Serving now: {E(m.get('display_full') or m.get('display') or '')}</p>"]
    else:
        out = ['<div class="static-rec" id="static-rec">', f"<h1>{E(head_name(m))}</h1>"]
    # Not on a returning member-elect's page: "not a current directory entry"
    # contradicts its heading, and comes back with the former-member form. The
    # years it carried are the On record fact below there.
    if m.get("former") and not returning:
        out.append(f"<p>{E('On record ' + yrs + '. ') if yrs else ''}This page is their "
                   "record in the New Hampshire General Court; it is not a current "
                   "directory entry.</p>" if titled else
                   "<p>Former member of the New Hampshire General Court"
                   f"{E(', ' + yrs) if yrs else ''}. This page is their record; it is "
                   "not a current directory entry.</p>")
    if elected:
        out.append(elected)
    facts = []
    towns = m.get("towns") or []
    if towns and not m.get("former"):
        places = places or {}
        facts.append("<b>Represents:</b> " + ", ".join(
            f'<a href="{E(places[t])}">{E(t)}</a>' if t in places else E(t) for t in towns))
    if m.get("committees") and not m.get("former"):
        facts.append(f"<b>Committees:</b> {E(', '.join(m['committees']))}")
    # THE YEARS ON RECORD, where the sponsor record puts them in terms before the roll calls
    # begin: the line app.js draws ("On Record"), said the same way. A former member's
    # sentence above carries it -- except on a returning member-elect's page, which leaves
    # the sentence out while app.js still draws the line: there it is this fact, for every
    # returning member, with the years of their service where the record gives no span, as
    # app.js falls back to them. Without it the 25 returning pages, Benjamin Baroody's among
    # them, gave no years at all (the review before the release of 16 November 2026).
    # AND IT IS THE MEMBERS-ELECT FILE'S (data-elect, retiring with the file): without the
    # file the page is the former member's, whose sentence carries the years, and every page
    # must be that page once what carries data-elect is taken out (_elect_pages_never_sitting).
    elect_fact = ""
    if returning:
        said = on_record_text(m, rec) or yrs
        if said:
            elect_fact = "<b>On record:</b> " + E(said)
    elif (rec.get("past_terms") or m.get("past_terms")) and not m.get("former"):
        facts.append("<b>On record:</b> " + E(on_record_text(m, rec)))
    c = rec.get("counts") or {}
    if c:
        facts.append("<b>Recorded roll call votes:</b> " + E(", ".join(
            f"{k} {v:,}" for k, v in c.items() if isinstance(v, int))))
    if rec.get("n_sponsored"):
        facts.append(f"<b>Bills sponsored:</b> {rec['n_sponsored']:,}"
                     + (f", {rec['n_prime']:,} as prime sponsor" if rec.get("n_prime") else ""))
    # The members-elect file's fact first, as app.js draws it, the list itself the file's
    # where it holds nothing else.
    if facts:
        out.append('<ul class="sx-facts">'
                   + (f"<li data-elect{until}>{elect_fact}</li>" if elect_fact else "")
                   + "".join(f"<li>{x}</li>" for x in facts) + "</ul>")
    elif elect_fact:
        out.append(f'<ul class="sx-facts" data-elect{until}><li>{elect_fact}</li></ul>')
    sp = sorted(rec.get("sponsored") or [], key=lambda x: (str(x.get("year") or ""),
                                                            str(x.get("bill") or "")), reverse=True)
    if sp:
        out.append("<h2>Bills Sponsored</h2><ul>" + "".join(
            f'<li><a href="bill/{E(str(x.get("year")))}/{E(str(x.get("bill", "")).lower())}">'
            f'{E(x.get("n") or x.get("bill") or "")} ({E(str(x.get("year")))})</a>'
            + (f": {E(x['title'])}" if x.get("title") else "")
            + (" (prime sponsor)" if x.get("prime") else "") + "</li>"
            for x in sp[:STATIC_BILLS] if x.get("year") and x.get("bill")) + "</ul>"
            + (f"<p>And {len(sp) - STATIC_BILLS:,} earlier bills.</p>" if len(sp) > STATIC_BILLS else ""))
    vs = rec.get("votes") or []
    if vs:
        def vote(x):
            on = (f'<a href="bill/{E(str(x["y"]))}/{E(str(x["b"]).lower())}">{E(x["b"])}</a>'
                  if x.get("b") and x.get("y") else E(x.get("b") or ""))
            # "8/19/2026" as the site writes a date: "August 19, 2026".
            d = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", x.get("d") or "")
            iso = (f"{d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}" if d
                   else (x.get("d") or "")[:10])
            try:
                when = S.date_words(iso, "full")
            except (ValueError, TypeError):
                when = x.get("d") or ""
            return (f"{E(when)}: {on}{', ' if on else ''}{E(x.get('q') or '')}"
                    f" &mdash; {E(x.get('v') or '')}")
        out.append("<h2>Recent Votes</h2><ul>"
                   + "".join(f"<li>{vote(x)}</li>" for x in vs[:STATIC_VOTES]) + "</ul>"
                   + (f"<p>And {len(vs) - STATIC_VOTES:,} earlier votes.</p>"
                      if len(vs) > STATIC_VOTES else ""))
    links = [f'<a href="/legislators/{E(str(m.get("id", "")))}.json">This page&rsquo;s data as JSON</a>']
    if m.get("url"):
        links.append(f'<a href="{E(m["url"])}" rel="noopener">This member on the General Court&rsquo;s site</a>')
    out.append("<h2>Sources</h2><ul>" + "".join(f"<li>{x}</li>" for x in links) + "</ul>")
    out.append("</div>")
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="site")
    ap.add_argument("--base", default="https://graniterecord.org")
    a = ap.parse_args()
    site = Path(a.site)
    legs = json.loads((site / "legislators.json").read_text(encoding="utf-8"))
    # AND THE MEMBERS WHO LEFT MID-TERM. build_site_v2.former_roster writes
    # them to their own file rather than into the roster, because a dozen
    # builders read the roster to mean "who serves now". They get a page by
    # the same code as everyone else -- same shell, same slug, same JSON --
    # so a reader who follows a sponsor's name from a bill they filed this
    # term arrives at their voting record instead of at plain text.
    former = json.loads((site / "former.json").read_text(encoding="utf-8")) \
        if (site / "former.json").exists() else []
    out = site / "legislator"
    out.mkdir(parents=True, exist_ok=True)
    t = S.template(site)
    # The members-elect, while there are any, by the page each is linked to.
    elect = members_elect(site)
    elected = elected_pages(elect)
    info = elected_info(elect)
    today = build_date.today().isoformat()
    n_elected = 0
    pages = town_pages(site)

    def own(m):
        """The member's own JSON, which app.js draws their page from."""
        f = site / "legislators" / f"{m.get('id')}.json"
        try:
            return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        except ValueError:
            return {}

    # THE SEATS AS THE ELECTION LEFT THEM (members.seat_switched), from the day
    # after Organization Day until the roster turns: a member not returning is
    # drawn from their former member's row, "Former Representative ...", and
    # one elected to another seat from their row at it -- each at the address
    # their page has, and with the file build_site_v2 wrote for them so.
    # AND A FORMER MEMBER ELECTED AGAIN (the switch's "returning"), a member from
    # that day: drawn from their row at the seat they won in place of the former
    # member's, at the address their page has, with the day they took office.
    switch = MEM.read_switch(site)
    now = {**switch["leaving"], **switch["moved"]}
    back_now = switch["returning"]
    urls, written, n_former = [], 0, 0
    for m in [*legs, *former]:
        m = (back_now.get(str(m.get("id") or ""), m) if m.get("former")
             else now.get(str(m.get("id") or ""), m))
        slug = m.get("slug") or person_slug(m)
        path = f"/legislator/{slug}.html"
        # "Former Rep. ..." for a member who has left: heading() says why.
        who = heading(m)
        mid = str(m.get("id") or "")
        # Their own JSON, read once: the static record draws from it, and the
        # description names each chamber of a joined page from its service.
        rec = own(m)
        # THE MEMBER'S FEED, WHERE ONE IS WRITTEN: their recorded votes and the
        # bills they sponsored. build_feeds once wrote one for each of the 406
        # and no page named any, so the only way to one was
        # already knowing its address. A feed reader given this page finds it
        # here, as it finds a bill's. build_feeds runs after this step, so
        # there is no file to look for: shell.member_followable is the test
        # both use. Titled as the feed titles itself.
        named = m.get("display") or m.get("name") or f"Member #{mid}"
        # Not a former member elected again's until the roster seats them: build_feeds
        # writes the roster's members' feeds, and theirs is written from the night it does.
        feed = (f'<link rel="alternate" type="application/rss+xml" '
                f'title="{E(named)} — Granite Record" '
                f'href="/feed/legislator/{E(mid)}.xml">'
                if S.member_followable(m) and mid not in back_now else "")
        # A MEMBER-ELECT'S ONE LINE (16 October 2026), in the plain page and,
        # through GR_ELECT, in the page app.js draws (renderMemberHead), which
        # draws it only for this id: a reader who goes on from here to another
        # member within the page is not shown this member's line there.
        race = elected.get((mid, slug))
        n_elected += race is not None
        back = elect_back(m, info.get((mid, slug)))
        returning = bool(back) and back["mode"] == "returning"
        # A returning member's page is a member-elect's, in the form of a new
        # one's (elect_body): its line has no "for <district>", the sentence
        # above it says the seat. Everyone else's keeps the line as it was.
        line = (elect_line(None if returning else race, elect["election"],
                           elect["takes_office"], today, elect["until"]) if race else "")
        # A FORMER MEMBER ELECTED AGAIN, FROM THE DAY AFTER ORGANIZATION DAY: the day they
        # took office, under the heading their record has at the seat they won (took_line).
        if mid in back_now and not line:
            line = took_line(m.get("took") or rec.get("took"))
        # "until", the day after Organization Day, is when app.js stops drawing
        # the member-elect's head and line by the reader's clock; takes_office
        # is the day the line prints.
        also = ({"GR_ELECT": {"id": mid, "key": race, "election": elect["election"],
                              "takes_office": elect["takes_office"], "until": elect["until"],
                              **({k: back[k] for k in ("mode", "name", "party", "where", "title")}
                                 if back else {})}} if race else {})
        if returning:
            who = back["head"]
            ch = info[(mid, slug)]["key"].split("|")[0]
            # describe() says it of this page, as a provisional page's is said.
            m = dict(m, elect_about=f"{back['name']}, elected to the {CHAMBER_WORDS[ch]} for "
                     f"{elect_where(race)} on {S.date_words(elect['election'], 'full')}.")
        # Their towns' pages, for the line app.js draws under the name and
        # the static record alike; a former member's page names no towns.
        places = {} if m.get("former") else towns_linked(m.get("towns") or [], pages)
        if places:
            also["GR_TOWNS"] = places
        (out / f"{slug}.html").write_text(S.clean_links(S.page(
            t, path=path, base=a.base,
            title=f"{who} | Granite Record",
            # The member's name and seat and nothing after it: "-- New Hampshire
            # General Court" in a link card read as the General Court's own page.
            og_title=who, og_image="og-legislator.png",
            og_alt="Granite Record: legislators and their voting records",
            description=describe(m, rec), alternate=feed,
            changed=last_vote_day(rec),
            # Name, office, chamber, party, district. Not email or telephone:
            # structured.py says why.
            jsonld=LD.person(m, a.base, S.canon(path)),
            # GR_FORMER tells app.js to say, on this page and nowhere else,
            # that the member no longer serves -- and to leave out the contact
            # details, which belonged to the office. It says nothing about why
            # they left, and nothing anywhere else on the site marks them:
            # in a roll call or a sponsor list they are named exactly as a
            # sitting member is.
            globals={"GR_MEMBER": str(m.get("id", "")), "GR_STANDALONE": True,
                     **({"GR_FORMER": True} if m.get("former") else {}), **also},
            static=static_record(m, rec, line, places, back,
                                 until=until_attrs(elect["until"], today) if race else ""),
            skip_label="Skip to this member",
            # Without this the template's marker stays on Bills, and all 406
            # member pages told a screen reader they were Bills.
            nav_current="officials.html",
            # And the template's hidden "New Hampshire bills" <h1> went, as
            # the first heading, before the member's own -- which the page
            # draws (and its noscript carries), so the hidden one is removed
            # rather than renamed: two headings saying one name is worse.
            sr_title="")),
            encoding="utf-8")
        urls.append(a.base + S.canon(path))
        written += 1
        n_former += bool(m.get("former"))

    assert written or not legs, (
        "no legislator page was written, and legislators.json holds "
        f"{len(legs)}. That is a run that failed, not a roster that emptied.")
    # THE NEW MEMBERS-ELECT'S PROVISIONAL PAGES (build_elect_pages.py), after
    # every member's: noindex and left out of `urls`, so not in the sitemap,
    # until the person is numbered (Alice, B2).
    n_elect = write_elect_pages(site, out, t, a.base,
                                {(m.get("slug") or person_slug(m)) for m in [*legs, *former]},
                                pages, today)
    if n_elect:
        print(f"  {n_elect} provisional pages for new members-elect (noindex, not in the sitemap)")
    # SILENCE IS NOT SUCCESS: a members-elect file that links members to
    # pages, and pages none of which took the line, is a mismatch to see.
    if elected:
        print(f"  members-elect: the line on {n_elected} of the {len(elected)} pages the file "
              "links a member-elect to")
        if n_elected < len(elected):
            missing = sorted(f"{i} ({s})" for i, s in elected
                             if not any(str(m.get("id") or "") == i
                                        and (m.get("slug") or person_slug(m)) == s
                                        for m in [*legs, *former]))
            print("  members-elect: no page here for " + ", ".join(missing[:8]))

    # sitemap.xml is written by build_bill_pages.py, which runs first, and
    # this adds to it rather than replacing it. THROUGH shell.sitemap_merge,
    # AS THE OTHER BUILDERS ADD THEIRS (the sitemap audit, 16 October 2026):
    # the test here was whether an address appeared anywhere in the file's
    # text, which takes /legislator/x as listed wherever /legislator/x-y is,
    # and nothing ever took out the page of a member this run no longer
    # writes. Every member's page is written on every run, current and
    # former alike, so this run owns /legislator whole.
    added, dropped = S.sitemap_merge(site, a.base, urls, "/legislator")
    if added or dropped:
        print(f"sitemap.xml: {added} added, {dropped} no longer written taken out")

    total = sum(p.stat().st_size for p in out.glob("*.html"))
    print(f"{written} legislator pages -> {out}/  ({total/1e6:.1f} MB)"
          + (f"; {n_former} of them members who left mid-term, whose votes and "
             "sponsorships were plain text before" if n_former else ""))
    print("\nEach page is bills.html with one member open, drawn by app.js "
          "from the\nsame JSON the search page reads. Somebody searching a "
          "member's name finds\ntheir voting record, and it is the same record "
          "the rest of the site draws.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
