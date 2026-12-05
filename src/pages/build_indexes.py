#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-13.42
"""
The whole record as plain lists: every bill of every term, every sitting
legislator, every town -- each a link a person or a crawler can follow.

    python3 src/pages/build_indexes.py --site site --base https://graniterecord.org

WHY

The site has 33,683 bill pages, 406 legislator pages and 320 town pages, and
almost nothing linked to them without JavaScript:

  - the bill list is drawn by app.js from idx/<term>.json, so bills.html ships
    an empty <div id="results">. A bill page was reachable from the sitemap,
    four homepage links, and nothing else. Bill pages link no other bill.
  - /legislators draws its results after a reader types. The page held zero
    links to a legislator's page.
  - the town pages had no index at all, and no static inbound link.

A search engine finds a page by following links to it; a sitemap tells it the
page exists and not that anything thinks it matters. A reader with JavaScript
off, or a screen reader user who wants a list rather than a search box, had no
way to walk the record either. So:

    /directory                    the hub: every list below
    /directory/bills-2025-2026    one per term, every bill with its title and status
    /directory/legislators        every sitting member, by chamber, surname first: the
                                  members sitting now (who_sat.sitting_now)
    /directory/towns              every town and ward page, by county

Built from the same files the pages are (idx/<term>.json, legislators.json,
towns.json, the town pages on disk), through shell.page(), so each has the
site's own head, title, canonical address and chrome, and nothing drawn by
script. Appended to sitemap.xml the way every other builder does.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import html as _h
import json
import re
from collections import defaultdict
from urllib.parse import quote_plus

import bill_order as BO
import build_date
import build_legislator_pages as BLP
import slugs
import guides as G
import members as MEM
import officials_tabs as OT
import shell as S
import structured as LD
import who_sat as WS
from build_members_elect import read_officials

# THE KINDS RUN IN THE SITE'S ORDER, bill_order's: House bills, House
# resolutions, House concurrent resolutions, CACRs, then the Senate's, then the
# joint resolutions, and any other kind after those, alphabetically. This page
# kept an order of its own (HB, SB, CACR, HCR, ...) after bills.html, the
# committee and member lists and the downloads had all come to share one, so a
# reader moving from the bill search to the directory found the Senate's bills
# in second place here and fifth everywhere else. Asked for on 24 September.
KIND_NAME = {"HB": "House bills", "SB": "Senate bills", "CACR": "Constitutional amendments",
             "HCR": "House concurrent resolutions", "SCR": "Senate concurrent resolutions",
             "HJR": "House joint resolutions", "SJR": "Senate joint resolutions",
             "HR": "House resolutions", "SR": "Senate resolutions", "PET": "Petitions",
             "LSR": "Requests"}


def kind_of(bid):
    m = re.match(r"([A-Z]+)(\d+)", bid)
    return (m.group(1), int(m.group(2))) if m else (bid, 0)


def write(site, base, path, title, description, heading, lead, body, urls, nav="directory.html",
          changed=None):
    html = S.page(S.template(site), path=path, base=base, title=title, description=description,
                  og_title=heading, globals={"GR_STATIC": True}, noscript="",
                  skip_label="Skip to the list", sr_title="", og_type="website",
                  # The template marks Bills as the page you are on. A list of bills
                  # is under Bills and a list of legislators under Legislators; the
                  # hub and the towns are under neither, and name themselves.
                  nav_current=nav, changed=changed,
                  jsonld=LD.listing(heading, description, base, S.canon(path)))
    html = html.replace('<div id="results"></div>',
                        f'<div id="results"><div class="clist dirlist"><h1>{S.E(heading)}</h1>'
                        f'<p class="src">{lead}</p>{body}</div></div>', 1)
    assert '<div class="clist dirlist">' in html, f"{path}: the template has no results slot"
    out = site / path.lstrip("/")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(S.clean_links(html), encoding="utf-8")
    urls.append(base + S.canon(path))


def requests_label(site):
    """{term: label} for the term that holds requests and not bills.

    build_lsrs.py writes idx/2027-requests.json beside the terms and names it
    in meta.json's "requests": the term's key and "2027 Bill Requests", which
    is what the bill search's term picker calls it. Read from there, so the
    lists and the picker call it one thing.
    """
    mj = site / "meta.json"
    try:
        req = json.loads(mj.read_text(encoding="utf-8")).get("requests") or {}
    except (ValueError, OSError):
        req = {}
    return {req["term"]: req.get("label") or req["term"]} if req.get("term") else {}


def href_of(to):
    """The link for a target request_target gave: the page, without .html, and
    a query ("bills?term=...") kept after it."""
    path, q, query = to.partition("?")
    return S.canon(path + ".html") + q + query


def request_target(r):
    """Where a row of the list links, without the .html: a bill's own page; a
    request's "moved_to" or else its "address"; "" for a request that has
    neither."""
    if not r.get("lsr"):
        return f"bill/{r.get('year')}/{r['id'].lower()}"
    return str(r.get("moved_to") or r.get("address") or "")


def bills_page(site, base, term, rows, urls, label=""):
    """One term's list. `label` is given for the term of requests.

    A REQUEST LINKS ITS OWN PAGE, NEVER bill/<year>/lsr... Every row was once
    written as a link to bill/<year>/<id>, and build_bill_pages.py builds no
    page for a request: the 241 links on /directory/bills-2027-requests all
    answered 404 (the audit of 2 October 2026). Since 8 November every request
    has a page of its own (build_request_pages.py), so a row marked `lsr` links
    its "moved_to" or else its "address". "moved_to" is where the address
    forwards: the bill's page once the request is a bill or, once filing is
    complete (build_lsrs.retire), the sponsor's page or the requests' search.
    A row with neither stays its number as text. The lead says no more than
    where the requests can be searched: the rows' links speak for themselves.
    """
    groups = defaultdict(list)
    for r in rows:
        groups[kind_of(r["id"])[0]].append(r)
    order = ([k for k in BO.KIND_ORDER if k in groups]
             + sorted(k for k in groups if k not in BO.KIND_ORDER))
    body = []
    for k in order:
        items = sorted(groups[k], key=lambda r: BO.bill_key(r["id"]))
        body.append(f'<h2 id="{S.E(k.lower())}">{S.E(KIND_NAME.get(k, k))} '
                    f'<span class="dircount">{len(items):,}</span></h2><ul class="dirbills">')
        for r in items:
            num = S.E(r.get("n") or r["id"])
            to = request_target(r)
            if to:
                num = f'<a href="{S.E(href_of(to))}">{num}</a>'
            # THE CHIP'S WORD, as the bill list's card says it
            # (build_site_v2.chip_word): Died, not how it died, which is on
            # the bill's own page. A request has no chip, and its status --
            # "Filed as a request" -- is the word.
            word = r.get("chip") or r.get("status") or ""
            status = f' <span class="dirstatus">{S.E(word)}</span>' if word else ""
            body.append(f'<li>{num} '
                        f'{S.E((r.get("title") or "").strip())}{status}</li>')
        body.append("</ul>")
    jump = " &middot; ".join(f'<a href="{S.canon("/directory/bills-" + term + ".html")}#{k.lower()}">'
                             f'{S.E(KIND_NAME.get(k, k))}</a>' for k in order)
    if label:
        write(site, base, f"/directory/bills-{term}.html",
              f"{label} | Granite Record",
              f"All {len(rows):,} requests for bills filed so far for the next session of "
              "the New Hampshire General Court, by request number, with each one's title.",
              label,
              f"{len(rows):,} requests, by number. "
              f'<a href="{S.E(S.canon("bills.html") + "?term=" + quote_plus(term))}">'
              "The bill search</a> lists them with their sponsors.",
              "".join(body), urls, nav="bills.html")
        return len(rows)
    write(site, base, f"/directory/bills-{term}.html",
          f"Every bill of the {S.term_words(term)} term | Granite Record",
          f"All {len(rows):,} bills and resolutions of the {S.term_words(term)} New Hampshire General Court "
          "term, by number, with each one's title and where it ended.",
          f"Every bill of {S.term_words(term)}",
          f"{len(rows):,} bills and resolutions, by number. {jump}",
          # The list says where each ended, so it is as new as the newest
          # action on any of them.
          "".join(body), urls, nav="bills.html",
          changed=max((str(r.get("last_action") or "")[:10] for r in rows), default=None))
    return len(rows)


def legislators_page(site, base, legs, urls, former=0):
    by = {"H": [], "S": []}
    for m in legs:
        by.get(m.get("chamber"), by["H"]).append(m)
    body = []
    for ch, name in (("S", "Senate"), ("H", "House of Representatives")):
        people = sorted(by[ch], key=lambda m: (m.get("name") or "").lower())   # "Abbas, Daryl"
        body.append(f'<h2 id="{ch.lower()}">{name} <span class="dircount">{len(people)}</span></h2>'
                    '<ul class="dirpeople">')
        for m in people:
            href = S.canon(f"legislator/{m['slug']}.html")
            where = (f"District {m.get('district')}" if ch == "S"
                     else f"{m.get('county') or ''} {m.get('district') or ''}".strip())
            body.append(f'<li><a href="{S.E(href)}">{S.E(m.get("display_plain") or m.get("label") or m.get("name"))}</a>'
                        f' <span class="dirstatus">{S.E(m.get("party") or "")}, {S.E(where)}</span></li>')
        body.append("</ul>")
    write(site, base, "/directory/legislators.html",
          "Every sitting legislator | Granite Record",
          f"All {len(legs)} sitting members of the New Hampshire House and Senate, with party "
          "and district, each linked to their votes and sponsored bills.",
          "Every sitting legislator",
          f"{len(by['S'])} senators and {len(by['H'])} representatives, by surname. "
          f'<a href="{S.canon("officials.html")}">Search by town or name</a> instead'
          + (f', or see <a href="{S.canon("directory/former-legislators.html")}">former '
             "legislators</a>." if former else "."),
          "".join(body), urls, nav="officials.html")
    return len(legs)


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
    build_legislator_pages.record_spans works them out -- [{"chamber": "H", "spans": [[1989,
    2000]]}, ...], the 1989-1998 terms included (past_terms) -- so the directory and the
    site search give the years the page does (the owner, 14 November 2026: a directory line
    read "1999-2000" beside a page that said 1989-2000). [] where the record gives nothing."""
    return [c for c in BLP.record_spans(m, member_record(site, m))
            if c.get("chamber") in ("H", "S") and c.get("spans")]


def span_said(spans):
    """"1989–2000" or "2009–2014, 2017–2018": the page's way of writing a chamber's spans."""
    return ", ".join(str(a) if a == b else f"{a}\u2013{b}" for a, b in spans)


def chamber_years(m, seat, svc=None):
    """["SD3", "Senate 2009–2024", "House 1999–2002"]: the page's seat, then
    each chamber with the years it has a roll call there, the page's own
    chamber first, for a former member whose one page joins two (former.json's
    service, member_links.service). None for a page of one chamber, whose seat
    and span are said as before.

    THE LAST SEAT IS NOT THE WHOLE CAREER (the deep walk of 6 November 2026):
    "Sen. Jeb Bradley R, SD3, 1999–2024" read as Senate District 3 from
    1999, where he sat in the House until 2002. And the seat stands alone,
    not beside the years: it is the last term's, and the maps of 2002 and
    2012 renumbered the seats of the years before (that day's review)."""
    svc = [c for c in (svc if svc is not None else (m.get("service") or []))
           if c.get("chamber") in ("H", "S") and c.get("spans")]
    if len({c["chamber"] for c in svc}) < 2:
        return None
    def yrs(c):
        return span_said(c["spans"])
    svc.sort(key=lambda c: c["chamber"] != m.get("chamber"))
    return ([seat] if seat else []) + [
        f"{'Senate' if c['chamber'] == 'S' else 'House'} {yrs(c)}" for c in svc]


def former_page(site, base, urls):
    """Every former member with a page of their own (the SEO review of 12
    October 2026: 77 of their pages had no link to them from anywhere, and 83
    more one). Named as the record names them -- "Former" is said on a
    member's own page and in search results and nowhere else -- under a
    heading that says what the list is; each with their chamber, seat and the
    years the record holds them.

    AND, FROM THE DAY AFTER ORGANIZATION DAY UNTIL THE ROSTER TURNS, THE MEMBERS
    NOT RETURNING (members.read_switch's "leaving"), each by the former
    member's row the roster's turn will give them, and not the former members
    elected again ("returning"), members from that day -- so the list on the
    night the roster turns is the list it already was."""
    fm = site / "former.json"
    switch = MEM.read_switch(site)
    people = [m for m in [*(json.loads(fm.read_text(encoding="utf-8")) if fm.exists() else []),
                          *switch["leaving"].values()]
              if m.get("slug") and (site / "legislator" / f"{m['slug']}.html").exists()
              and str(m.get("id") or "") not in switch["returning"]]
    if not people:
        return 0
    # A PERSON WHO SAT IN BOTH IS UNDER EACH (the deep walk of dry run 183, 7
    # November 2026). Since the joins one page holds both chambers, and the
    # page was listed under its own chamber alone: Ned Gordon, Senate
    # 1999-2002, was not in the Senate list, and the counts said 89 former
    # senators and 1,662 former representatives where the record has 97 and
    # 1,688. Each chamber's list is everyone with years in it (service).
    by = {"H": [], "S": []}
    joined = 0
    for m in people:
        m["_years"] = record_years(site, m)
        chs = sorted({c.get("chamber") for c in (m["_years"] or m.get("service") or [])
                      if c.get("chamber") in ("H", "S") and c.get("spans")})
        joined += len(chs) > 1
        for ch in (chs if len(chs) > 1 else [m.get("chamber")]):
            by.get(ch, by["H"]).append(m)
    body = []
    for ch, name in (("S", "Senate"), ("H", "House of Representatives")):
        rows = sorted(by[ch], key=lambda m: (m.get("name") or "").lower())
        if not rows:
            continue
        body.append(f'<h2 id="{ch.lower()}">{name} <span class="dircount">{len(rows)}</span></h2>'
                    '<ul class="dirpeople">')
        for m in rows:
            terms = (m.get("served") or {}).get("terms") or []
            span = f"{terms[0].split('-')[0]}\u2013{terms[-1].split('-')[1]}" if terms else ""
            if len(m["_years"]) == 1:
                span = span_said(m["_years"][0]["spans"])   # the page's own, 1989-1998 included
            seat = m.get("district_label") or ""
            both = chamber_years(m, seat, m["_years"] or None)
            said = (", ".join(x for x in (m.get("party") or "", " \u00b7 ".join(both)) if x) if both
                    else ", ".join(x for x in (m.get("party") or "", seat, span) if x))
            # Under the other chamber, with that chamber's title -- "Rep. Jeb
            # Bradley" in the House list -- and its years first. The party and
            # the seat are the page's, its own chamber's: "Sen. Leo Fraser R,
            # Merr 37" read as a Senate seat he never held, and Michael Downing
            # sat in the House as a Democrat (the review of 7 November 2026).
            # No source gives either for the other chamber, so neither is said.
            nm = m.get("display_plain") or m.get("name") or ""
            if both and ch != m.get("chamber"):
                nm = re.sub(r"^(?:Sen|Rep)\. ", "Rep. " if ch == "H" else "Sen. ", nm)
                said = " \u00b7 ".join(reversed(chamber_years(m, "", m["_years"] or None)))
            body.append(f'<li><a href="{S.E(S.canon("legislator/" + m["slug"] + ".html"))}">'
                        f'{S.E(nm)}</a> <span class="dirstatus">'
                        f'{S.E(said)}</span></li>')
        body.append("</ul>")
    write(site, base, "/directory/former-legislators.html",
          "Former legislators | Granite Record",
          f"{len(people):,} former members of the New Hampshire House and Senate on record, "
          "with party, seat and years, each linked to their votes and sponsored bills.",
          "Former legislators",
          f"{len(by['S'])} former senator{'' if len(by['S']) == 1 else 's'} and {len(by['H']):,} "
          f"former representative{'' if len(by['H']) == 1 else 's'} on "
          "record, by surname."
          + (f" The {joined} who sat in both chambers are under each." if joined > 1 else
             " The one who sat in both chambers is under each." if joined else ""),
          "".join(body), urls, nav="officials.html")
    return len(people)


def towns_page(site, base, towns, urls):
    pages = {p.stem for p in (site / "town").glob("*.html")}
    by_county = defaultdict(list)
    seen = set()
    for town, seats in sorted(towns.items()):
        county = (seats[0].get("county") if seats else "") or "Other"
        wards = sorted({s.get("ward") or "0" for s in seats}, key=lambda w: int(w) if w.isdigit() else 0)
        base_slug = slugs.slug(town)
        links = []
        for w in wards:
            slug = f"{base_slug}-ward-{w}" if w and w != "0" else base_slug
            if slug in pages and slug not in seen:
                seen.add(slug)
                label = town if w in ("", "0") else f"Ward {w}"
                links.append(f'<a href="{S.E(S.canon("town/" + slug + ".html"))}">{S.E(label)}</a>')
        if links:
            by_county[county].append(links[0] if len(links) == 1 else
                                     f'{S.E(town)}: ' + ", ".join(links))
    body = []
    for county in sorted(by_county):
        body.append(f'<h2>{S.E(county)} County <span class="dircount">{len(by_county[county])}</span></h2>'
                    '<ul class="dirtowns">' + "".join(f"<li>{x}</li>" for x in by_county[county]) + "</ul>")
    missing = sorted(pages - seen)
    if missing:
        body.append('<h2>Other</h2><ul class="dirtowns">' + "".join(
            f'<li><a href="{S.E(S.canon("town/" + s + ".html"))}">{S.E(s.replace("-", " ").title())}</a></li>'
            for s in missing) + "</ul>")
    write(site, base, "/directory/towns.html",
          "Every town and ward | Granite Record",
          "Every New Hampshire town, city and ward, by county, each linked to the "
          "legislators who represent it.",
          "Every town and ward",
          f"{len(pages)} pages, by county: who represents each place, with contact details.",
          "".join(body), urls)
    return len(pages)


def sessions_pages(site, base, urls):
    """/directory/sessions-house and /directory/sessions-senate: every day a
    chamber sat, by year, each linked to its page. Returns {body: how many}.

    A PAST SITTING COULD BE REACHED ONLY FROM THE SITTING NEXT TO IT. Of the
    791 House and 772 Senate days with a page, 32 and 30 had a link from
    anything but another sitting, all from a 2025-2026 week of the Calendar
    (the audit of 2 October 2026, B3): a day in 2019 was hundreds of presses
    of "The sitting before" away, the header search does not hold them, and
    this directory listed bills, members, towns and committees. The sitemap
    named all 1,563, so a search engine found them and a reader did not.

    THE DAYS build_session_pages.py WRITES, asked of it (sittings) and not
    read off the disk: that step runs after this one, so on a machine that
    starts empty there is nothing there yet. Newest first, as the terms are.
    What each day's line says is the sitting page's own opening count.

    No narratives.json, no lists, and it says so: the sitting pages are built
    from that file and their step stops without it, so a list here would
    link pages nothing is going to write.
    """
    import session_days
    if not Path(session_days.NARRATIVES).exists():
        print(f"  no {session_days.NARRATIVES} here, so no lists of session "
              "days: there are no session day pages to list")
        return {}
    import build_session_pages as BSP
    days = session_days.load()
    built, _later = BSP.sittings(days)
    out = {}
    for ch in ("H", "S"):
        mine = [k for k in built if k[0] == ch]
        if not mine:
            continue
        name = BSP.CHAMBER[ch]
        by_year = defaultdict(list)
        for k in mine:
            by_year[k[1][:4]].append(k)
        years = sorted(by_year, reverse=True)
        body = []
        for y in years:
            body.append(f'<h2 id="y{y}">{y} <span class="dircount">{len(by_year[y])}</span></h2>'
                        '<ul class="dirdays">')
            for k in sorted(by_year[y], reverse=True):
                day = days[k]
                n, b = len(day.items), len(day.bills)
                body.append(
                    f'<li><a href="{S.E(S.canon(f"session/{ch}/{k[1]}.html"))}">'
                    f'{S.E(BSP.words(k[1]))}</a> <span class="dirstatus">'
                    f'{n:,} action{"" if n == 1 else "s"} on {b:,} bill{"" if b == 1 else "s"}'
                    '</span></li>')
            body.append("</ul>")
        path = "/" + BSP.DAYS_LIST[ch]
        jump = " &middot; ".join(f'<a href="{S.canon(path)}#y{y}">{y}</a>' for y in years)
        write(site, base, path,
              f"Every {name} session day | Granite Record",
              f"All {len(mine):,} days the New Hampshire {name} sat on the record, "
              f"{years[-1]} to {years[0]}, each linked to what it did that day.",
              f"Every {name} session day",
              f"{len(mine):,} days the {name} sat, newest first, each with what it did "
              f"to bills that day. {jump}",
              "".join(body), urls, nav="calendar.html")
        out[ch] = len(mine)
    return out


# THE OFFICIALS PAGE'S TABS IN THE SEARCH, ONE ROW EACH (the audit of 25
# October 2026, M3: the Governor, the US Senators and the councilors were not
# found). Each is its tab's name, a line saying what it holds, its address on
# /officials, and the offices it draws as the words it is asked for by; the
# names of the people on it are added from the file the page is built from
# (officials_rows). Offices and names only: a department's name would put the
# Executive Branch above the bills for "health" or "education", and the bare
# "House" and "Senate" the federal tab above every search for the state's.
OFFICIAL_TABS = (
    ("federal", "Federal Delegation", "Officials · New Hampshire's US Senators and Representatives",
     "Congress Congressional US Senator US Senators US Representative US Representatives"),
    ("executive", "Executive Branch", "Officials · The Governor, the Executive Council and the "
     "department heads",
     "Governor Executive Council Councilor Councilors Councillor Secretary of State "
     "State Treasurer Attorney General Department Heads Commissioner Commissioners"),
    ("judicial", "Judicial Branch", "Officials · The justices of the Supreme Court and the "
     "Superior Court", "Supreme Court Superior Court Circuit Court Courts Justice Justices "
     "Judge Judges"),
    ("counties", "County Officials", "Officials · Each county's commissioners, sheriff, county "
     "attorney, treasurer and registers",
     "County Commissioner County Commissioners Sheriff Sheriffs County Attorney Treasurer "
     "Register of Deeds Register of Probate"),
)


def officials_rows(off):
    """find.json's four rows for the Officials page's tabs of officials, from
    `off`, corrections/officials.json as build_members_elect.read_officials
    gives it on the build's day -- the people each tab draws (officials_tabs)
    -- with each person's name among its words, so "ayotte" finds the
    Executive Branch and "shaheen" the Federal Delegation. A tab the file
    names nobody on is left out, as the page leaves out its panel."""
    def at(d, *keys):
        """d[k1][k2]..., {} where any step is missing."""
        for k in keys:
            d = d.get(k) if isinstance(d, dict) else None
        return d or {}

    def names(recs):
        return [str(r.get("name") or "").strip() for r in recs
                if isinstance(r, dict) and str(r.get("name") or "").strip()]
    people = {
        "federal": names(list(at(off, "us_senate").get("seats") or [])
                         + list(at(off, "us_house", "districts").values())),
        "executive": names([off.get("governor")] + list(at(off, "council", "districts").values())
                           + [off.get(k) for k in ("secretary_of_state", "treasurer",
                                                   "attorney_general")]
                           + list(at(off, "department_heads").get("departments") or [])),
        "judicial": names(list(at(off, "judicial", "supreme_court").get("justices") or [])
                          + list(at(off, "judicial", "superior_court").get("justices") or [])),
        "counties": names([r for c in at(off, "county", "counties").values()
                           for r in list(at(c, "commissioners").values())
                           + [at(c, k) for k, _t in OT.COUNTY_OFFICES]]),
    }
    # A county's name is a word of its tab too ("hillsborough sheriff").
    counties = names(at(off, "county", "counties").values())
    return [["page", name, what, S.canon("officials.html") + "#" + tab,
             " · ".join([words, *(counties if tab == "counties" else []), *people[tab]])]
            for tab, name, what, words in OFFICIAL_TABS if people[tab]]


# A member-elect's title as a reader may type it, among the words of their
# row: "rep-elect deiner" and "member-elect" find the row that prints "Rep.-elect
# Heather Deiner" as surely as "rep elect deiner" does.
ELECT_WORDS = {"H": "member-elect rep-elect representative-elect",
               "S": "member-elect sen-elect senator-elect"}


def elect_line(chamber, tag, party):
    """A member-elect's line, in the shape a sitting member's has: "House ·
    Hills 25 · Democrat" -- the chamber, the seat and the party in words, or
    a cross-nomination's letters as the results print them ("R/D")."""
    return " · ".join(x for x in ("Senate" if chamber == "S" else "House", tag,
                                  OT.PARTY_OF.get(party, party)) if x)


def elect_rows(site, rows, people):
    """find.json's rows for the members-elect, and the addresses of the
    former members' rows they stand in for: ([row, ...], {address, ...}).

    THE OWNER, 16 NOVEMBER 2026: "Add members elect to the header and
    homepage search and use their title as Rep. "Elect" Heather Denier
    instead of just their first name." The search found members and former
    members only, so a new member-elect was "No matching results." and a
    former member elected again was "Former Rep." Each member-elect whose
    page is not a sitting member's gets a row of the kind "elect", named
    with the title the Officials page's Members-Elect tab gives them (build_
    legislator_pages.elect_title) and the seat of the race that elected them,
    as a member's row is named -- "Rep.-elect Heather Deiner (D - Hills
    25)" -- its line a member's, "House · Hills 25 · Democrat", and found
    as a member's is, by the words of the name, the seat and the county:

      a NEW member-elect, from their provisional page's own file
        (site/elect_pages.json, build_elect_pages.py), leading to that page.
        From the day after they take office the page says they are a member, by
        the build's day (build_legislator_pages.elect_body), and so does the
        row: a member's, "Rep. Heather Deiner (D - Hills 25)", until the
        General Court numbers them and their page gives way to their own;
      a FORMER MEMBER ELECTED AGAIN, from the members-elect file through its
        one reader (build_members_elect.for_pages), which ends the day after
        they take office: leading to their own page, whose head is the
        member-elect's while the file lasts, named as that head names them
        (elect_member_name), the name the results print among its words.
        It stands in for their "Former Rep." row and carries it whole, as
        r[6], with the day after they take office as r[5] (the file's "until",
        the day after Organization Day): from that day the page
        goes back to the former member's form by the reader's clock as well
        as the build's (app.js renderMemberHead), and so does the row
        (find.js, findNow).

      a SITTING MEMBER ELECTED TO THE OTHER CHAMBER (the owner, 17 November
        2026: 'link the new member pages as Sen. "Elect" Laura Telerski for
        the title but connect it to their house record as well'), from the
        same file: "Sen.-elect Laura Telerski (D - SD13)", leading to the
        page of the record they sit under now, which their page heads the
        same way while the file lasts. It stands in for their member's row
        and carries it whole, with the day after they take office, as a former
        member's does, the words of the seat they hold now among its own,
        until the General Court numbers them in the chamber they were
        elected to.

    A sitting member re-elected, or elected to another seat of their own
    chamber, keeps their own row and title: they are a member there. A
    member-elect with no page of their own has no row, there being nowhere
    to lead. `rows` are the rows so far, whose former and sitting members'
    rows are found by address; `people` is former.json by the same address.
    The addresses returned are of the rows stood in for, of either kind."""
    import build_members_elect as BME
    from build_site_v2 import HONORIFIC, district_tag
    today = build_date.today().isoformat()

    def order(key):
        try:
            return BME.race_order(key)
        except (AttributeError, TypeError):
            return (2, "", 0)

    def seat(party, tag):
        both = " - ".join(x for x in (party, tag) if x)
        return f" ({both})" if both else ""
    out = []
    f = Path(site) / "elect_pages.json"
    try:
        doc = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except ValueError:
        doc = {}
    # FROM THE DAY AFTER THEY TAKE OFFICE (the file's "until", the day after
    # Organization Day: BME.until_of; the owner, 25 November 2026), as their
    # page says it: the night of Organization Day still calls them members-elect.
    gone = BME.until_of(doc)
    took = bool(gone) and today >= gone.isoformat()
    for p in doc.get("pages") or []:
        if not (p.get("slug") and p.get("name")):
            continue
        ch = "S" if p.get("chamber") == "S" else "H"
        tag = district_tag(ch, p.get("district"), county=p.get("county"))
        party = str(p.get("party") or "")
        out.append((order(p.get("race")), [
            "legislator" if took else "elect",
            f"{HONORIFIC[ch] if took else BLP.elect_title(ch)} {p['name']}{seat(party, tag)}",
            elect_line(ch, tag, party), S.canon(f"legislator/{p['slug']}.html"),
            " ".join(x for x in ((p.get("county") or "") if ch == "H" else "",
                                 "" if took else ELECT_WORDS[ch]) if x)]))
    elect, taken = BME.for_pages(site), set()
    was = {r[3]: r for r in rows if r and r[0] == "former"}
    sat = {r[3]: r for r in rows if r and r[0] == "legislator"}
    for key, race in sorted(((elect or {}).get("races") or {}).items(), key=lambda kv: order(kv[0])):
        m = BME.KEY_RE.match(key)
        ch = "S" if m.group(3) else "H"
        tag = district_tag(ch, m.group(3) or m.group(2), county=m.group(1))
        for e in race.get("elected") or []:
            addr = S.canon(f"legislator/{e.get('s')}.html")
            own = sat.get(addr)
            # Elected to the other chamber: their row's line names the chamber
            # they sit in now ("House · Hills 11 · Democrat").
            if e.get("k") == "sitting" and e.get("id") and e.get("s") and own \
                    and own[2].split(" · ")[0] != ("Senate" if ch == "S" else "House"):
                party = str(e.get("p") or "")
                name = BLP.elect_member_name({"display_full": own[1]}) or str(e.get("n") or "")
                now = " ".join(own[2].split(" · ")[1:2])
                out.append((order(key), [
                    "elect", f"{BLP.elect_title(ch)} {name}{seat(party, tag)}",
                    elect_line(ch, tag, party), addr,
                    " ".join(x for x in (str(e.get("n") or ""), own[4], now, ELECT_WORDS[ch]) if x),
                    elect["until"], own]))
                taken.add(addr)
                continue
            if e.get("k") != "former" or not (e.get("id") and e.get("s")) or addr not in was:
                continue
            party = str(e.get("p") or "")
            name = BLP.elect_member_name(people.get(addr) or {}) or str(e.get("n") or "")
            out.append((order(key), [
                "elect", f"{BLP.elect_title(ch)} {name}{seat(party, tag)}",
                elect_line(ch, tag, party), addr,
                " ".join(x for x in (str(e.get("n") or ""), m.group(1) or "", was[addr][4],
                                     ELECT_WORDS[ch]) if x),
                elect["until"], was[addr]]))
            taken.add(addr)
    out.sort(key=lambda x: x[0])
    return [r for _o, r in out], taken


def find_index(site, legs, towns):
    """site/find.json: everything the header search can answer instantly.

    One box that finds a legislator, a committee, a town or a page, so that
    "Litchfield" offers the town and Rep. Melissa Litchfield together. Bills
    are NOT in it -- 33,683 rows is a megabyte and a half, and the bill search
    already exists -- so the box hands anything it does not recognise to that
    search, which is one page load away.

    Small on purpose: 406 members, the committees, every town and ward, and the
    fixed pages. The box fetches it once, the first time somebody opens it.

    Each row is [kind, name, detail, address, extra search words]. A list rather
    than an object per row because this file is fetched by a phone: the keys
    would be a third of it. A former member's row carries a sixth: the year
    they last sat, which is how the box orders them among themselves. A
    committee no longer on the General Court's list carries the same sixth,
    the year it last sat, and a seventh, the years its page gives. A
    member-elect's row is of the kind "elect" (elect_rows), and a former
    member elected again carries two more: the day after they take office
    (the day after Organization Day), and the row they had as a former
    member, which is theirs again from that day.
    A how-to guide's row carries a sixth: its task and the words that ask how
    to do it (guides.asked_words), which find.js reads to put the guide above
    the bills for a search that asks how (findAsks).

    FORMER MEMBERS AND SUBJECTS ARE IN IT, asked for on 18 September in these
    words: "Search bar should also list former legislators in the results, but
    prioritize to the most recent bills and current legislators before listing
    former ones", and "typing things like education should list both education
    policy and education funding as well as the committees". Measured before
    it was done, because 1,785 more rows is not free: the file goes from 91 KB
    to 331 KB, and from 17 KB to 58 KB over the wire, which is what a reader
    pays. Once, when they first open the box, and never on a page load.
    """
    rows = []
    # THE SEATS AS THE ELECTION LEFT THEM (members.read_switch), from the day
    # after Organization Day until the roster turns: a member not returning has
    # the former member's row below, "Former Rep. ...", in place of this one,
    # and one elected to another seat this row at the seat they won; and a
    # former member elected again a member's row, at the seat they won, in place
    # of their former member's row below.
    switch = MEM.read_switch(site)
    for m in [*legs, *switch["returning"].values()]:
        if str(m.get("id") or "") in switch["leaving"]:
            continue
        m = switch["moved"].get(str(m.get("id") or ""), m)
        where = m.get("district_label") or m.get("county") or ""
        rows.append(["legislator", m.get("display_full") or m.get("name") or "",
                     " · ".join(x for x in (
                         "Senate" if m.get("chamber") == "S" else "House",
                         where, m.get("party") or "") if x),
                     S.canon(f"legislator/{m.get('slug')}.html"),
                     " ".join(str(x) for x in (m.get("last"), m.get("first"),
                                               m.get("county"), m.get("email"))
                              if x)])
    # Where the members-elect go, after the sitting members (elect_rows).
    seated = len(rows)
    cm = site / "committees.json"
    for c in (json.loads(cm.read_text(encoding="utf-8")) if cm.exists() else []):
        if not c.get("code"):
            continue
        # A name the committee carried before is a word to find it by: a
        # reader typing "Corrections and Criminal Justice" off a 1995 bill is
        # looking for H26.
        row = ["committee", c.get("name") or c["code"],
               ("Senate" if str(c.get("chamber", "")).upper().startswith("S")
                else "House") + " committee",
               S.canon(f"committee/{c['code']}.html"),
               " ".join(x for x in [c.get("chair") or "",
                                    *(c.get("formerly") or [])] if x)]
        # A COMMITTEE THAT NO LONGER SITS SAYS SO, AND WAITS ITS TURN (the
        # person, 16 October 2026: "There should be some indicator of former
        # committees that are no longer meeting like the special committee on
        # housing that turned into the standing committee ... so those aren't
        # prioritized in the search results"). build_committees decides it --
        # off the General Court's list today and its record ending before the
        # term now sitting -- and writes the years into the committee's own
        # JSON, which it builds before this step; a retired committee's row
        # carries the year it last sat, as a former member's does (the box
        # orders by it), and the years its page gives.
        cf = site / "committee" / f"{c['code']}.json"
        try:
            gone = (json.loads(cf.read_text(encoding="utf-8")).get("archived") or {}) \
                if cf.exists() else {}
        except ValueError:
            gone = {}
        years = str(gone.get("years") or "")
        last = [int(y) for y in re.findall(r"\b(?:19|20)\d\d\b", years)]
        if last:
            row += [max(last), years]
        # ITS EARLIER NAMES, AS A LIST (the person, 16 October 2026: "A
        # committee should say formerly if it's an old name"). They are in the
        # search words above already, which is how "housing" finds Criminal
        # Justice and Public Safety, once State Institutions and Housing; the
        # list is what lets the row say so when an old name is what matched.
        if c.get("formerly"):
            row += [None] * (7 - len(row)) + [list(c["formerly"])]
        rows.append(row)
    # THE STATUTORY AND STUDY COMMITTEES (18 October 2026), each its own kind
    # -- the General Court's class, "statutory" or "study" -- with its kind from
    # its name and the year it was set up as its line, read off the list
    # build_study_committees writes before this step. find.js ranks them after
    # the standing committees (_fstudy), as the person asked on 17 October.
    sc = site / "study_committees.json"
    for c in (json.loads(sc.read_text(encoding="utf-8")) if sc.exists() else []):
        rows.append([c["class"], c["name"],
                     c["kind"] + (f", set up in {c['year']}" if c.get("year") else ""),
                     S.canon(str(c["page"]).lstrip("/")),
                     "statutory" if c["class"] == "statutory" else "study"])
    pages = {p.stem for p in (site / "town").glob("*.html")}
    for town, seats in sorted(towns.items()):
        county = (seats[0].get("county") if seats else "") or ""
        stem = slugs.slug(town)
        wards = sorted({s.get("ward") or "0" for s in seats},
                       key=lambda w: int(w) if str(w).isdigit() else 0)
        where = (county + " County" if county else "") or "New Hampshire"
        # A CITY, ONCE, ABOVE ITS WARDS (the audit of 25 October 2026, M4:
        # "Concord" listed ten rows each called a Town, Concord, Ward 1 to
        # Concord, Ward 10). A city has no page of its own, only its wards',
        # so its one row opens the Officials page's town finder on it, which
        # lists its wards; each ward's row is a Ward.
        warded = [w for w in wards if w not in ("", "0") and f"{stem}-ward-{w}" in pages]
        if stem not in pages and len(warded) > 1:
            rows.append(["town", town, f"{len(warded)} wards · {where}",
                         S.canon("officials.html") + "?town=" + quote_plus(town), county])
        for w in wards:
            slug = f"{stem}-ward-{w}" if w and w != "0" else stem
            if slug not in pages:
                continue
            rows.append(["town" if w in ("", "0") else "ward",
                         town if w in ("", "0") else f"{town}, Ward {w}",
                         where, S.canon(f"town/{slug}.html"), county])
    # The people who appear in the record and hold no seat now. Named the way
    # the person asked for on 18 September -- "Former Rep. David Smith" rather
    # than "Rep. David Smith" with "former" in a box beside it -- and never
    # flagged beyond that word: a member who has left is listed like any
    # other, just later.
    fm = site / "former.json"
    people = {}
    for m in [*(json.loads(fm.read_text(encoding="utf-8")) if fm.exists() else []),
              *switch["leaving"].values()]:
        if not m.get("slug") or str(m.get("id") or "") in switch["returning"]:
            continue
        people[S.canon(f"legislator/{m['slug']}.html")] = m
        terms = (m.get("served") or {}).get("terms") or []
        span = f"{terms[0].split('-')[0]}–{terms[-1].split('-')[1]}" if terms else ""
        years = record_years(site, m)
        if len(years) == 1:
            span = span_said(years[0]["spans"])     # the page's own, 1989-1998 included
        last = re.search(r"(\d{4})", (m.get("served") or {}).get("last") or "")
        # Each chamber its own years where the page joins two (chamber_years),
        # in the shape of a one-chamber row -- its chamber, its seat, its
        # years -- with the other chamber's after: "Senate · SD3 · 2009–2024 ·
        # House 1999–2002". The site search groups former members by the word
        # their line starts with, and a joined row starting "SD3" fell out of
        # Former Senators and Former Representatives both (the review of 7
        # November 2026).
        both = chamber_years(m, "", years or None)
        own = "Senate" if m.get("chamber") == "S" else "House"
        rows.append(["former",
                     "Former " + (m.get("display_plain") or m.get("name") or ""),
                     " · ".join(x for x in ((own, m.get("district_label") or "",
                                             both[0].split(" ", 1)[1], *both[1:]) if both else (
                         own, m.get("district_label") or "", span)) if x),
                     S.canon(f"legislator/{m['slug']}.html"),
                     " ".join(str(x) for x in (m.get("county_abbr"), m.get("party"))
                              if x),
                     int(last.group(1)) if last else 0])
    # THE MEMBERS-ELECT (elect_rows), after the sitting members: a former
    # member elected again, and a sitting member elected to the other
    # chamber, in place of their row above, which their own row carries for
    # the day after they take office.
    elect, taken = elect_rows(site, rows, people)
    rows = ([r for r in rows[:seated] if not (r[0] == "legislator" and r[3] in taken)] + elect
            + [r for r in rows[seated:] if not (r[0] == "former" and r[3] in taken)])
    # The subjects the bill search facets by, so that typing one arrives at
    # the bills rather than at nothing. meta.json is where the bill search
    # reads them from, so there is one list and it cannot drift.
    mj = site / "meta.json"
    for t in (json.loads(mj.read_text(encoding="utf-8")).get("topics") or []
              if mj.exists() else []):
        rows.append(["topic", t, "Bills on this subject",
                     S.canon("bills.html") + "?topic=" + quote_plus(t), ""])
    # THE HOW-TO GUIDES AND THE LEARN PAGES (the person, 12 October 2026:
    # "add them to the search system so you could search for them site
    # wide"). Read off the pages build_civics wrote, by their own title and
    # description, so a guide is findable the night it is published and a
    # draft -- which says so on its face -- never is.
    for kind, folder in (("guide", "guides"), ("learn", "learn")):
        for p in sorted((site / folder).glob("*.html")):
            if p.stem in ("index", "404"):
                continue
            html_ = p.read_text(encoding="utf-8", errors="replace")
            if 'class="g-draft"' in html_:
                continue
            t = re.search(r'<meta property="og:title" content="([^"]*)"', html_)
            dsc = re.search(r'<meta name="description" content="([^"]*)"', html_)
            if not t:
                continue
            name = re.sub(r"\s*\|\s*Granite Record$", "", _h.unescape(t.group(1)))
            # A GUIDE IS FOUND BY ITS TASK TOO (the person, 17 October 2026:
            # "the how to guides should be incorporated into the search in
            # some fashion"): its fifth field is the task in a reader's words
            # and the plain words it declares (guides.search_words), which
            # find.js reads as part of its name.
            words = G.search_words(p.stem) if kind == "guide" else ""
            # AND THE WORDS THAT ASK HOW TO DO IT (the owner, 17 November
            # 2026): its sixth field, guides.asked_words.
            asks = G.asked_words(p.stem) if kind == "guide" else ""
            rows.append([kind, name, _h.unescape(dsc.group(1)) if dsc else "",
                         S.canon(f"{folder}/{p.name}"), words] + ([asks] if asks else []))
    # A PAGE'S WORDS, after its line: what a reader types for it, read as
    # part of its name (find.js, _fnamed), so that these lead the bills. The
    # Officials page is what a reader asking for their own member types (the
    # audit of 25 October 2026, M3: "my senator" and "who is my state rep"
    # found nothing, and "my rep" members whose names begin "My"); the Laws
    # and the Calendar, in the header, were not in the search at all.
    for name, path, what, words in (
            ("Bill search", "bills.html", "Every bill since 1989", ""),
            ("Officials", "officials.html", "Who represents your town, and the sitting roster",
             "my senator · my representative · my rep · state rep · who is my"),
            ("Laws", "laws.html", "New Hampshire's statutes, the RSAs, chapter by chapter",
             "RSA statutes"),
            ("Calendar", "calendar.html", "Hearings and sessions, day by day", ""),
            ("Committees", "committees.html", "Every committee and what it did", ""),
            # The chambers' session days, beside the committees as on their
            # page (build_full_sessions.py, 10 October 2026).
            ("House Session Days", "session/house.html", "Every day the whole House sat, term by term", ""),
            ("Senate Session Days", "session/senate.html", "Every day the whole Senate sat, term by term", ""),
            ("Resources", "resources.html", "How New Hampshire's government works", ""),
            ("The data, as tables", "data.html", "Every table as CSV", ""),
            ("The Data API", "api.html", "The whole record as files a program can read",
             "api · developers · json · database · sqlite · bulk download"),
            ("The whole record, as lists", "directory.html", "Plain lists of every page", ""),
            ("About this site", "about.html", "How it is made, and by whom", "")):
        rows.append(["page", name, what, S.canon(path), words])
    # The tabs of officials, from the file the Officials page reads, through
    # its one reader; without the file, none (the page draws no such tab).
    try:
        rows += officials_rows(read_officials())
    except (OSError, ValueError):
        pass
    (site / "find.json").write_text(json.dumps(rows, separators=(",", ":")),
                                    encoding="utf-8")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="site")
    ap.add_argument("--base", default="https://graniterecord.org")
    a = ap.parse_args()
    site, base = Path(a.site), a.base.rstrip("/")
    urls = []

    terms = sorted((p.stem for p in (site / "idx").glob("*.json")), reverse=True)
    counts, linked, nolink = {}, 0, {}
    named = requests_label(site)
    for term in terms:
        rows = json.loads((site / "idx" / f"{term}.json").read_text(encoding="utf-8"))
        rows = rows if isinstance(rows, list) else rows.get("bills", [])
        counts[term] = bills_page(site, base, term, rows, urls, label=named.get(term, ""))
        linked += sum(1 for r in rows if request_target(r))
        nolink[term] = sum(1 for r in rows if not request_target(r))
    n_terms = len([t for t in terms if t not in named])
    legs = json.loads((site / "legislators.json").read_text(encoding="utf-8"))
    assert all(m.get("slug") for m in legs), "a legislator has no slug in legislators.json"
    n_former = former_page(site, base, urls)
    # THE MEMBERS SITTING NOW (who_sat.sitting_now; the owner, 5 December 2026: "Switch them
    # now"): from the day after Organization Day until the roster turns, as the election left
    # them, the new members among them, as former_page and the search already have them.
    n_leg = legislators_page(site, base, WS.sitting_now(site), urls, former=n_former)
    towns = json.loads((site / "towns.json").read_text(encoding="utf-8"))
    n_town = towns_page(site, base, towns, urls)
    n_days = sessions_pages(site, base, urls)
    found = find_index(site, legs, towns)
    print(f"  find.json: {len(found):,} rows for the header search "
          f"({(site / 'find.json').stat().st_size / 1024:.0f} KB)")

    hub = ['<h2>Bills, by term</h2><ul class="dirterms">']
    hub += [f'<li><a href="{S.canon("directory/bills-" + t + ".html")}">'
            f'{S.E(S.term_words(named.get(t, t)))}</a> '
            f'<span class="dircount">{counts[t]:,}</span></li>' for t in terms]
    hub += ["</ul>", '<h2>People and places</h2><ul class="dirterms">',
            f'<li><a href="{S.canon("directory/legislators.html")}">Every sitting legislator</a> '
            f'<span class="dircount">{n_leg}</span></li>',
            (f'<li><a href="{S.canon("directory/former-legislators.html")}">Former legislators</a> '
             f'<span class="dircount">{n_former:,}</span></li>' if n_former else ""),
            f'<li><a href="{S.canon("directory/towns.html")}">Every town and ward</a> '
            f'<span class="dircount">{n_town}</span></li>',
            f'<li><a href="{S.canon("committees.html")}">Every committee</a></li>',
            f'<li><a href="{S.canon("session/house.html")}">House Session Days</a> and '
            f'<a href="{S.canon("session/senate.html")}">Senate Session Days</a></li>',
            f'<li><a href="{S.canon("resources.html")}">Resources</a></li>',
            f'<li><a href="{S.canon("data.html")}">The data, as tables</a></li>',
            f'<li><a href="{S.canon("api.html")}">The Data API</a></li></ul>']
    if n_days:
        import build_session_pages as BSP
        # The Senate and the House under their own names, the Senate first,
        # as the list of sitting legislators has them.
        hub += ['<h2>Session days</h2><ul class="dirterms">']
        hub += [f'<li><a href="{S.canon(BSP.DAYS_LIST[ch])}">Every {BSP.CHAMBER[ch]} '
                f'session day</a> <span class="dircount">{n_days[ch]:,}</span></li>'
                for ch in ("S", "H") if ch in n_days]
        hub += ["</ul>"]
    write(site, base, "/directory.html", "The Whole Record, as Lists | Granite Record",
          # The terms of bills: the requests are a list here and not a term,
          # and counted as one this said "all 20 terms" of a record of 19.
          f"Every bill of all {n_terms} terms from 1989, every sitting legislator and every "
          "town in New Hampshire, as plain lists of links.",
          "The Whole Record, as Lists",
          "The same record the search draws, as plain lists: nothing to type, "
          "nothing that needs JavaScript.", "".join(hub), urls)

    # THROUGH shell.sitemap_merge, AS THE OTHER BUILDERS ADD THEIRS (the
    # sitemap audit, 16 October 2026): the test here was whether an address
    # appeared anywhere in the file's text, which takes an address as listed
    # wherever a longer one starting with it is, and nothing ever took out a
    # list this run no longer writes -- the session days' two, which it
    # leaves unwritten where narratives.json is not here. Every list is
    # written on every run, so this run owns /directory whole.
    added, dropped = S.sitemap_merge(site, base, urls, "/directory")
    if added or dropped:
        print(f"  sitemap.xml: {added} added, {dropped} no longer written taken out")
    links = linked + n_leg + n_town + sum(n_days.values())
    print(f"{len(urls)} directory pages -> {site / 'directory'}, {links:,} links to record pages")
    print(f"  {n_terms} terms of bills, {n_leg} legislators, {n_town} towns and wards"
          + (f", {n_days.get('H', 0):,} House and {n_days.get('S', 0):,} Senate "
             "session days" if n_days else "")
          + "".join(f"; {nolink[t]:,} of the {label} listed without a link, with no page "
                    "to link" for t, label in named.items() if nolink.get(t)))
    empty = [t for t, n in counts.items() if not n]
    assert not empty, f"a term index listed no bills: {empty}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
