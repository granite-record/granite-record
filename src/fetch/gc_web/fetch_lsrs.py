#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-18.21
"""
Next session's bill requests, before any of them is a bill.

    python3 src/fetch/gc_web/fetch_lsrs.py --probe     # what the page offers, saves nothing
    python3 src/fetch/gc_web/fetch_lsrs.py             # fetch the CSV, save it, write lsrs.json
    python3 src/fetch/gc_web/fetch_lsrs.py --parse     # re-read what is saved, no network

WHAT AN LSR IS

A Legislative Service Request is the first step in making a law: a legislator
asks the Office of Legislative Services to draft a bill, and the request is
given a number like 2027-0001. At that point it has a title and a prime
sponsor and nothing else -- no text, no committee, no hearing, no vote. When
drafting finishes and the bill is introduced it becomes an HB or an SB and
this file stops being the best record of it.

241 were on file for 2027 when this was written. They are worth publishing
because they are the earliest public sign of what the next session intends to
take up, and nothing else on this site can answer "what is coming" at all.

NOT EVERY REQUEST BECOMES A BILL. The General Court keeps a separate list of
withdrawn ones, and a request can disappear between two runs of this script.
That is a withdrawal, not a fetch error, and `--parse` keeps a request that
has gone rather than dropping it silently: the record that somebody asked for
a bill is true even after they stopped asking.

IT DISCOVERS THE CSV RATHER THAN GUESSING ITS ADDRESS

The search page offers a "Download CSV File" link. This loads that page, reads
the link out of it, and follows it. It does NOT construct the address.

That is not fastidiousness. This project's address has been blocked by the
General Court's firewall twice, and the first time was for asking for
filenames that did not exist. A guessed URL that 404s is exactly that
behaviour. If the link is not on the page, this says so and stops, which is a
report a person can act on rather than a probe somebody else has to absorb.

Two requests, and a third for the page of every request (below), a pause of
ten seconds before each, the first among them (the Host's pace for this
page, src/lib/hosts.py), and it identifies itself.

GITHUB'S NIGHTLY RUNS IT NOW (30 September 2026). nightly.take_lsrs() runs it
every night, keeps the list whole, and lsrs.json is the night's file in the
kit rather than one committed to git. On a laptop that has stood down it
refuses; --parse, which asks nobody, still works.

THE TEXT, ONCE IT IS PUBLIC (the owner, 17 November 2026: "Once the
co-sponsors and sponsor have signed off, the bill text shows as a PDF on the
lsr search page along with the co-sponsors"). Until then nothing here took
a text: the CSV's four columns -- LSR Number, Bill Type, LSR Title, Sponsors,
as it was saved on 18 September -- carry no link, and the results page, read
only when the CSV could not be had, was read for those four fields alone.
Nobody here has yet seen a request with a text, so where the link will be is
not known [a guess, written down as one]. Two places are read for it, and
neither constructs an address:

  the CSV          a column whose header names a PDF, a text, a link or an
                   address, if the list grows one (parse_csv)
  the results page the page the search page links as "see all Bill
                   Requests" (results_link), one request more a night, read
                   for a link in each request's own row of its table that
                   names a PDF or the text (text_links). A row that names two
                   requests, or two such links, gives none: a text on the
                   wrong request is a wrong fact. Only the General Court's own
                   addresses are taken

The address goes on the request in lsrs.json as "text_pdf". --texts is the
night's drain of them (nightly.take_lsr_texts, on GitHub only): the documents this
disk does not hold, a few a night, as the calendars' drain asks for its
documents -- the refusal check first, the lock, 15 seconds apart with jitter
and as long before the first, one refusal or two dropped connections ending
the run, a document asked for three times before it is left. Each lands at
archive/lsr_text/<request>.html or .pdf, with what was asked and how it ended
in archive/lsr_texts.json. --read-texts, which asks nobody, writes the text of
each beside it (<request>.txt): a page's with bill_page.text_of, the reader of
every other bill's page, and a PDF's with pdftotext -layout, the program the
calendars' texts come from; the kit carries the text and the record, never
the document.

IT IS A WEB PAGE (23 December 2026). The list began to link texts on 10
December, as lsr_search/billText.aspx?id=N&type=3 or 4 -- 3 beside a Senate
bill's request and 4 beside a House one's -- and until two were read the drain
kept a PDF and nothing else: every text it asked for was "not a PDF", and 122
bills whose text was public had none here. --sample saves what one or two
links serve, whole, for a person's eye; the two of 23 December (2027-0089, HB
89, and 2027-0283, SB 18-FN) are the bill as the General Court's word
processor writes it, inside the site's own menus: the same heading, sponsors,
analysis and clauses as a bill's page at bill_status, which bill_page reads.
A page is kept only where it is the text of the request it was asked for
(filed_text): it carries a bill, and prints the request's own number (27-0089).
A text left because it was not a PDF is asked for again.

AND THE CO-SPONSORS (split_sponsors). The Sponsors column is read as a list
the day it becomes one: names parted by semicolons, or by commas where a role
mark shows the list is written that way ("Ellen Read (Prime), Bob Roe"), and
a role before a name as well as after it ("(Prime) Ellen Read", as the
results page prints the prime). Which form the General Court will use is not
known either; preflight's data check says on the night when a name still
reads as a list.

AND THE REQUESTS THE CSV DOES NOT HOLD (the night of 23 November 2026). The
CSV held 908 requests, the newest of 21 November, while the page of every
request (results_link) listed 1,264 the same evening ("LSR's Found: 1264"):
the CSV had stopped growing and the page had not. So the page, which the
night already asked for every request's text link, is read every night now,
and each request it lists that the CSV does not is taken from it
(with_page_rows): the number, the kind, the title and the sponsors, the
prime first and the co-sponsors after, as the page prints them -- "Sponsors:
(Prime) Nancy Murphy , David Watters, Rosemarie Rung" (page_listed). A
request on both keeps the CSV's row, and no CSV row is dropped or changed for
the page. A request taken from the page carries "from_page" in lsrs.json
until the CSV lists it.

The page's rows are used only when they add up: as many requests read as the
page says it lists, each with its kind, a title and a prime sponsor. Where
they do not, or the page is not read, nothing is taken from it, a request
taken from it on an earlier night is kept as it stood rather than marked
withdrawn (merge), and the night's line says so (LISTED: how many the CSV
held, how many the page listed, how many were taken from it). Nobody here has
seen the page's HTML: the reader was written from the owner's printout of the
page [a guess at its markup], and the page's own count is the check on it.

AND THE CO-SPONSORS THE PAGE NAMES (the owner, 24 November 2026: "Yes, take
them"). The CSV's Sponsors column names a request's prime sponsor alone; the
page names its co-sponsors as well -- 95 requests on the owner's printout of
23 November, 2027-0008 Nancy Murphy's with David Watters, Rosemarie Rung and
Wendy Thomas. So a request on both takes the page's co-sponsors, in the
page's order, and nothing else of its row changes (with_page_rows) -- unless
the page names the CSV's own prime sponsor among them, when the two disagree
on who filed it and the CSV's row is kept as it is. A night the page says
nothing of a request -- not read, not usable, or not listing it -- and its
CSV row names no co-sponsor, the request keeps the co-sponsors it had
(merge): not read tonight is not gone. The night's line says how many
requests have co-sponsors from the page, and how many kept theirs.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import build_date
import csv
import html as _html
import io
import json
import os
import re
import hosts
import refusal
import time
import urllib.error
import urllib.parse
import urllib.request

SEARCH = "https://gc.nh.gov/lsr_search/"
UA = {"User-Agent": "granite-record/1.0 (civic transparency project; "
                    "contact@graniterecord.org)"}
RAW_PAGE = Path("archive/lsr_search.html")
RAW_CSV = Path("archive/lsrs.csv")
OUT = Path("lsrs.json")
# The Host's paces (src/lib/hosts.py): the search page's, and the texts' below.
GC = hosts.host("gc_web")
PAUSE = GC.gap("lsr_list")

# THE CSV IS NOT A LINK. It is an ASP.NET postback:
#
#   <a href="javascript:__doPostBack('ctl00$pageBody$lnkCVS','')">Download CSV File</a>
#
# so getting the file means POSTing the form the way the browser does, with
# the control's name in __EVENTTARGET and the page's own hidden state sent
# back with it. That is what a click does; it is not a second address, and it
# is still not a guess -- the target is read out of the page.
CSV_LINK = re.compile(
    r"<a[^>]+__doPostBack\(&#39;([^&]+)&#39;[^>]*>\s*[^<]*\bCSV\b", re.I)
RESULTS = "https://gc.nh.gov/lsr_search/LSR_Results.aspx"
HIDDEN = ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION")

# The rows of the page of every request (page_listed; AND THE REQUESTS THE CSV
# DOES NOT HOLD), as the owner's printout of 23 November 2026 shows one: the
# number, the kind, "Title:" and the title, then "Sponsors: (Prime)" and the
# names. A row begins at a number followed by its kind and "Title:", and runs
# to the next; any kind of two to five capitals, so that HJR and SJR, which
# the page lists, are rows too.
ROW_START = re.compile(r"(?<![\w-])(\d{4}-\d{3,4})\s*([A-Z]{2,5})\s*(?i:title)\s*:")
# "LSR's Found: 1264", the count the page states above its rows.
FOUND = re.compile(r"\bLSR\W{0,2}s\s+found\s*:?\s*(\d[\d,]*)", re.I)
# The words this says tonight's lists in, after which nightly.take_lsrs finds
# them in its output and puts them on the night's line.
LISTED = "tonight's lists: "

# "2027-0001", the shape of a request number, and the session it belongs to.
LSR_NO = re.compile(r"^\s*(\d{4})-(\d{3,4})\s*$")

# THE TEXT, ONCE IT IS PUBLIC (the docstring). Where each PDF and its text are
# kept, the record of what was asked for each, and the drain's pace and budget.
# build_lsrs.REQUEST_TEXTS reads the same folder; preflight holds the two equal.
TEXTS = Path("archive/lsr_text")
TEXT_STATE = Path("archive/lsr_texts.json")
TEXT_PAUSE = GC.gap("lsr_texts")
TEXT_BUDGET = 10
# The General Court's own hosts: a link anywhere else is not taken.
GC_HOSTS = ("gc.nh.gov", "www.gc.nh.gov", "gencourt.state.nh.us", "www.gencourt.state.nh.us")
# A request's number inside a row of the results page, and a link in it.
LSR_IN = re.compile(r"(?<![\d-])(\d{4}-\d{3,4})(?![\d-])")
ANCHOR = re.compile(r"<a\b[^>]*?\bhref\s*=\s*([\"'])(.*?)\1[^>]*>(.*?)</a\s*>", re.I | re.S)
# A link that names the text: "pdf" or "text" in its address (billText.aspx,
# txtFormat=pdf, a .pdf), or "PDF", "Text" or "Bill Text" in its words.
TEXT_ADDRESS = re.compile(r"pdf|text", re.I)
TEXT_WORDS = re.compile(r"\b(?:pdf|bill\s+text|text)\b", re.I)


def gc_url(href, base=SEARCH):
    """An address the page gives, made whole against `base`, where it is the
    General Court's own (GC_HOSTS) over http or https; "" for anything else."""
    href = _html.unescape(str(href or "")).strip()
    if not href or href.lower().startswith(("javascript:", "mailto:", "#")):
        return ""
    url = urllib.parse.urljoin(base, href)
    p = urllib.parse.urlsplit(url)
    return url if p.scheme in ("http", "https") and p.hostname in GC_HOSTS else ""


def results_link(html, base=SEARCH):
    """The address of the page of every request, as the search page links it
    ("Click here to see all Bill Requests": LSR_Results.aspx, no query), or
    None where the page offers none -- then it is not asked for."""
    for _q, href, _label in ANCHOR.findall(html or ""):
        url = gc_url(href, base)
        p = urllib.parse.urlsplit(url)
        if url and not p.query and p.path.lower().endswith("/lsr_results.aspx"):
            return url
    return None


def text_links(html, base=RESULTS):
    """({request: the address of its text}, [requests whose row gave two]).

    The results page is read a row of its table at a time (</tr>), because
    nobody has seen where a text's link will sit [a guess]: a row naming one
    request, and one link in it that names a PDF or the text (TEXT_WORDS, in
    its address or its words), gives that request its link. A row naming two
    requests gives none, and a row with two such links is listed, not read.
    A page with no table rows gives nothing."""
    out, twice = {}, []
    for row in re.split(r"</tr\s*>", html or "", flags=re.I):
        # From the row's own opening tag: what stands between rows is no row's.
        start = row.lower().rfind("<tr")
        if start < 0:
            continue
        row = row[start:]
        nums = set(LSR_IN.findall(re.sub(r"<[^>]+>", " ", row)))
        if len(nums) != 1:
            continue
        num = nums.pop()
        links = set()
        for _q, href, label in ANCHOR.findall(row):
            url = gc_url(href, base)
            p = urllib.parse.urlsplit(url)
            words = _html.unescape(re.sub(r"<[^>]+>", " ", label))
            if url and (TEXT_ADDRESS.search(urllib.parse.unquote(f"{p.path}?{p.query}"))
                        or TEXT_WORDS.search(words)):
                links.add(url)
        if len(links) == 1:
            out[num] = links.pop()
        elif links:
            twice.append(num)
    return out, sorted(twice)


def refused(why):
    """Record a refusal and stop with status 2, as every fetcher of the
    General Court does (refusal.note)."""
    refusal.note("fetch_lsrs", why)
    print(f"  REFUSED: {why}. refusal.py now holds the lane; netcheck.py says what "
          "kind of refusal it was.")
    sys.exit(2)


def get(url, timeout=60):
    """One request, identified, with a refusal classified rather than guessed.

    AND THE BLOCK PAGE (7 October 2026). The firewall serves its page with a
    200, which this returned as the search page: "nothing on that page offers
    a CSV", and no refusal on file for the next fetch to read. Read as
    refusal.classify reads it, and a refusal ends the run with status 2 where
    it ended with 1."""
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body, enc = r.read(), r.headers.get_content_charset() or "utf-8"
    except Exception as e:                              # noqa: BLE001
        if refusal.classify(e) == "refused":
            refused(f"{type(e).__name__}: {e} from {url}")
        sys.exit(f"  {type(e).__name__}: {e} from {url}")
    if refusal.classify(body=body[:4000].decode(enc, "replace")) == "refused":
        refused(f"the firewall's block page, served as 200, from {url}")
    return body, enc


def find_csv(html):
    """The postback target that offers the CSV, or None with nothing assumed."""
    m = CSV_LINK.search(html)
    return m.group(1) if m else None


def hidden_fields(html):
    """The form state ASP.NET requires back with any postback."""
    out = {}
    for f in HIDDEN:
        m = re.search(r'id="' + f + r'"[^>]*value="([^"]*)"', html)
        if m:
            out[f] = html_unescape(m.group(1))
    return out


def html_unescape(s):
    import html as _h
    return _h.unescape(s)


def post(url, fields, timeout=90):
    """The form, submitted the way the page's own button submits it."""
    data = urllib.parse.urlencode(fields).encode("ascii")
    req = urllib.request.Request(url, data=data, headers={
        **UA, "Content-Type": "application/x-www-form-urlencoded",
        "Referer": url})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            got = (r.read(), r.headers.get_content_charset() or "utf-8",
                   r.headers.get("Content-Type", ""),
                   r.headers.get("Content-Disposition", ""))
    except Exception as e:                              # noqa: BLE001
        if refusal.classify(e) == "refused":
            refused(f"{type(e).__name__}: {e} posting to {url}")
        sys.exit(f"  {type(e).__name__}: {e} posting to {url}")
    # The block page answering the postback was read as "the postback did not
    # return a file", and the results page asked for next (get's note).
    if refusal.classify(body=got[0][:4000].decode(got[1], "replace")) == "refused":
        refused(f"the firewall's block page, served as 200, posting to {url}")
    return got


def page_text(html):
    """The page of every request as text, a line to each piece of it: comments,
    scripts and styles out, a link whose words name a text out (text_links
    reads those; one is no part of a title), and every tag a line break."""
    html = re.sub(r"<!--.*?-->|<(script|style)\b.*?</\1\s*>", " ", html or "", flags=re.I | re.S)
    html = ANCHOR.sub(lambda m: " " if TEXT_WORDS.search(
        _html.unescape(re.sub(r"<[^>]+>", " ", m.group(3)))) else m.group(0), html)
    text = _html.unescape(re.sub(r"<[^>]+>", "\n", html))
    text = re.sub(r"[^\S\n]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def page_sponsors(words):
    """(prime, [co-sponsors]) from what follows "Sponsors:" in a row of the page
    of every request: the role mark and the names parted by commas, each name
    on a line of its own where the page links it -- "(Prime) Nancy Murphy ,
    David Watters, Rosemarie Rung". The list ends at the first line no comma
    joins to it, because what follows is not a name (the page's foot, after
    its last row). A Jr. or a numeral keeps its name, and the names are read
    as split_sponsors reads them: the one marked Prime is the prime, else the
    first."""
    s = re.sub(r"^\s*(\([^()\n]*\))\s*", r"\1 ", (words or "").strip())
    s = re.sub(r",\s*\n\s*", ", ", re.sub(r"\s*\n\s*,", ",", s))
    parts = []
    for bit in (b.strip() for b in s.split("\n", 1)[0].split(",")):
        if parts and re.fullmatch(r"(?:jr|sr|ii|iii|iv)\.?", bit, re.I):
            parts[-1] = f"{parts[-1]} {bit}"
        elif bit:
            parts.append(bit)
    return split_sponsors("; ".join(parts))


def page_listed(html):
    """([rows], why): the requests the page of every request lists, each in
    parse_csv's shape, and "" -- or [] and why they cannot be used.

    Used only when they add up: the page states how many it lists ("LSR's
    Found: 1264", FOUND) and as many are read, each with its kind, a title,
    and a prime sponsor after its "Sponsors:". A request printed twice the same
    way is one request; printed twice differently, the page is not used.
    Nobody here has seen the page's HTML [a guess, written down as one], so a
    page that does not add up is a page misread, never a smaller list.
    """
    text = page_text(html)
    starts = list(ROW_START.finditer(text))
    if not starts:
        return [], "no request could be read off it"
    rows, bad = {}, []
    for i, m in enumerate(starts):
        chunk = text[m.end():starts[i + 1].start() if i + 1 < len(starts) else len(text)]
        num, no = m.group(1), LSR_NO.match(m.group(1))
        part = re.split(r"(?i)\bsponsors\s*:", chunk, maxsplit=1)
        title = " ".join(part[0].split())
        prime, co = page_sponsors(part[1]) if len(part) == 2 else ("", [])
        row = {"lsr": num, "session": int(no.group(1)) if no else 0, "body": m.group(2).upper(),
               "title": title, "sponsor": prime, "cosponsors": co, "withdrawn": False}
        if not (no and title and prime) or rows.setdefault(num, row) != row:
            bad.append(num)
    if bad:
        return [], f"{len(bad)} of its rows could not be read: {', '.join(sorted(set(bad))[:3])}"
    found = FOUND.search(text)
    if not found:
        return [], "it states no count to check its rows against"
    if int(found.group(1).replace(",", "")) != len(rows):
        return [], f"it says {int(found.group(1).replace(',', ''))} and {len(rows)} could be read"
    return list(rows.values()), ""


def _fold(s):
    """A name folded to its letters, as build_lsrs folds one to match it:
    "Nancy Murphy" and "nancy  murphy" are one name."""
    return re.sub(r"[^a-z]", "", str(s or "").lower())


def parse_results_html(html):
    """The results page's requests (page_listed), for when the CSV cannot be
    had; [] where they cannot be used.

    Its rows carry exactly what an LSR has -- number, body, title, prime
    sponsor and co-sponsors -- so nothing is lost by reading them; it is only
    more fragile than a file with headers, which is why it is the fallback and
    not the first choice.
    """
    return page_listed(html)[0]


def with_page_rows(rows, page):
    """(rows, whether the page was used, what to say, the requests it listed)
    -- the CSV's `rows`, and after them each request the page of every
    request lists and the CSV does not (page_listed), marked "from_page" (AND
    THE REQUESTS THE CSV DOES NOT HOLD). `page` is the page's HTML, or None
    where it was not read. No CSV row is dropped, and none is changed for the
    page but in its co-sponsors (AND THE CO-SPONSORS THE PAGE NAMES): a
    request the page lists takes the page's, in its order, unless they name
    the CSV row's own prime sponsor. Where the page's rows cannot be used
    nothing is taken from it, the words say why, and it listed nothing."""
    if page is None:
        return rows, False, f"the CSV held {len(rows)}, the page was not read, none taken from it", set()
    got, why = page_listed(page)
    if why:
        return rows, False, (f"the CSV held {len(rows)}, the page could not be used ({why}), "
                             "none taken from it"), set()
    have = {r["lsr"] for r in rows}
    taken = [dict(r, from_page=True) for r in got if r["lsr"] not in have]
    said = {r["lsr"]: list(r.get("cosponsors") or []) for r in got}
    odd = sorted(r["lsr"] for r in rows if r["lsr"] in said
                 and _fold(r.get("sponsor")) in {_fold(c) for c in said[r["lsr"]]})
    rows = [dict(r, cosponsors=said[r["lsr"]]) if r["lsr"] in said and r["lsr"] not in odd else r
            for r in rows]
    named = sum(1 for r in rows + taken if r["lsr"] in said and r.get("cosponsors"))
    return rows + taken, True, (f"the CSV held {len(rows)}, the page listed {len(got)}, "
                                f"{len(taken)} taken from the page, {named} with co-sponsors from it"
                                + (f" ({len(odd)} naming the CSV's prime sponsor among them left as "
                                   f"the CSV gives them: {', '.join(odd[:3])})" if odd else "")), set(said)


def parse_csv(text):
    """The rows, by header name rather than by column position.

    A column order is not a promise, and this file is somebody else's. Every
    field is matched on a substring of its header so that "LSR #", "LSR
    Number" and "LSRNumber" all land in the same place.
    """
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise SystemExit("  the CSV is empty")
    head = [h.strip().lower() for h in rows[0]]

    def col(*names):
        for i, h in enumerate(head):
            if any(n in h for n in names):
                return i
        return None

    ix = {"lsr": col("lsr", "number", "request"), "body": col("body", "chamber", "type"),
          "title": col("title", "subject"), "sponsor": col("sponsor", "prime", "member")}
    missing = [k for k, v in ix.items() if v is None]
    if missing:
        raise SystemExit(
            f"  the CSV has no column for {', '.join(missing)}.\n"
            f"  Its headers are: {rows[0]}\n"
            "  Match them in parse_csv rather than reading by position.")
    # A LINK TO THE TEXT, if the list grows a column for one (THE TEXT, ONCE
    # IT IS PUBLIC): the first header not read above that names a PDF, a
    # text, a link or an address. Only the General Court's own addresses.
    tcol = next((i for i, h in enumerate(head) if i not in ix.values()
                 and re.search(r"pdf|text|link|url|document", h)), None)

    out = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        def g(k):
            i = ix[k]
            return r[i].strip() if i < len(r) else ""
        num = g("lsr")
        m = LSR_NO.match(num)
        if not m:
            continue
        prime, co = split_sponsors(g("sponsor"))
        link = gc_url(r[tcol].strip(), SEARCH) if tcol is not None and tcol < len(r) else ""
        out.append({"lsr": num, "session": int(m.group(1)),
                    # NOT truncated. The column carries CACR and HCR as well as
                    # HB and HR, and a two-character slice turned those into
                    # "CA" and "HC", which are not kinds of anything.
                    "body": g("body").strip().upper(),
                    "title": " ".join(g("title").split()),
                    "sponsor": prime, "cosponsors": co,
                    **({"text_pdf": link} if link else {}),
                    "withdrawn": False})
    if not out:
        raise SystemExit(
            f"  {len(rows)-1} rows and not one carried a request number of the "
            "shape 2027-0001. That is a format change, not an empty session.")
    return out


ROLE = re.compile(r"\s*\(([^)]*)\)\s*$")
# The role before the name, as the results page prints the prime: "(Prime) Ellen Read".
LEAD_ROLE = re.compile(r"^\s*\(([^)]*)\)\s*")


def split_sponsors(field):
    """"Ellen Read (Prime)" -> ("Ellen Read", []).

    Every request carries exactly one name today, because a request is made by
    one member. The column is named "Sponsors" all the same, so this reads a
    list and separates the one marked Prime from any others rather than
    assuming the singular it currently always is -- co-sponsors appear once a
    bill is drafted, and that is the same column.

    The role marker is dropped from the name: "(Prime)" describes the row, and
    printing it beside every name would put the word on the page 241 times to
    say what the field already means.

    AND THE FORMS NOT SEEN YET (17 November 2026; the docstring's THE
    CO-SPONSORS): a part parted by commas where a role mark is followed by
    one ("Ellen Read (Prime), Bob Roe, Jane Doe"), a Jr. or a numeral set off
    by a comma kept with its name ("Bob Roe Jr."); and the role before the
    name ("(Prime) Ellen Read"). Without a role mark a comma parts nothing:
    "Roe, Bob" is one name.
    """
    prime, co = "", []
    parts = []
    for part in re.split(r"\s*;\s*", (field or "").strip()):
        if not re.search(r"\)\s*,", part):
            parts.append(part)
            continue
        for bit in (b.strip() for b in part.split(",")):
            if parts and bit and re.fullmatch(r"(?:jr|sr|ii|iii|iv)\.?", bit, re.I):
                parts[-1] = f"{parts[-1]} {bit}"
            else:
                parts.append(bit)
    for part in parts:
        if not part:
            continue
        m = ROLE.search(part) or LEAD_ROLE.match(part)
        role = (m.group(1) if m else "").strip().lower()
        name = " ".join(LEAD_ROLE.sub("", ROLE.sub("", part)).split())
        if not name:
            continue
        if "prime" in role and not prime:
            prime = name
        else:
            co.append(name)
    if not prime and co:
        prime, co = co[0], co[1:]
    return prime, co


def merge(new, page_read=True, said=None):
    """New rows over old, and a request that has gone is kept and marked.

    A request vanishing between runs is a withdrawal, which is a fact about
    the record rather than a gap in it. Dropping it would make the site
    quietly disagree with what it said last week.

    Or it is an introduction, which the list alone cannot tell from a
    withdrawal: a request drafted and filed becomes a bill. The flag says only
    that it left the list, and build_lsrs.became_bills reads the bills to say
    which -- a request whose number a bill carries reads "Introduced as HB 45".

    AND A REQUEST TAKEN FROM THE PAGE (AND THE REQUESTS THE CSV DOES NOT
    HOLD). One the CSV lists is the CSV's from then on, and loses its
    "from_page". On a night the page of every request was not read or could
    not be used (`page_read` false), one taken from it before that the CSV
    does not list is kept as it stood: not read tonight is not gone.

    AND ITS CO-SPONSORS (AND THE CO-SPONSORS THE PAGE NAMES). `said` is the
    requests tonight's page listed (with_page_rows), whose co-sponsors are
    the page's word, none included. Any other request whose row tonight
    names no co-sponsor keeps those it had.

    AND THE DAY EACH WAS FIRST SEEN (the owner, 23 December 2026: a request's page should say
    "when the bill title was publicly requested and when the bill was filed with the text
    public"). The list gives neither day, so the night keeps its own from then on: "listed_on",
    the day a request the earlier list did not have was first on it, and "text_on", the day the
    list first linked a text for one that had none. A request that was on the list before this
    was kept carries no day, and with no earlier list to compare against nothing does.
    """
    said = set(said or ())
    today = build_date.today().isoformat()
    old = {}
    if OUT.exists():
        try:
            for r in json.loads(OUT.read_text(encoding="utf-8")):
                old[r["lsr"]] = r
        except (ValueError, OSError, KeyError):
            old = {}
    seen = {r["lsr"] for r in new}
    gone = 0
    for k, r in old.items():
        if k not in seen and not r.get("withdrawn") and (page_read or not r.get("from_page")):
            r["withdrawn"] = True
            gone += 1
    merged = {**old, **{r["lsr"]: {**old.get(r["lsr"], {}), **r} for r in new}}
    for r in new:
        if not r.get("from_page"):
            merged[r["lsr"]].pop("from_page", None)
        had = (old.get(r["lsr"]) or {}).get("cosponsors")
        if had and r["lsr"] not in said and not r.get("cosponsors"):
            merged[r["lsr"]]["cosponsors"] = list(had)
        if old and r["lsr"] not in old:
            merged[r["lsr"]]["listed_on"] = today
        if old and r.get("text_pdf") and not (old.get(r["lsr"]) or {}).get("text_pdf"):
            merged[r["lsr"]]["text_on"] = today
    return [merged[k] for k in sorted(merged)], gone


def co_kept(rows, merged, said):
    """The night's words for the requests that kept the co-sponsors they had
    (merge): "; 3 kept their co-sponsors as they stood", or "" for none."""
    by = {r.get("lsr"): r for r in merged}
    n = sum(1 for r in rows if r["lsr"] not in said and not r.get("cosponsors")
            and (by.get(r["lsr"]) or {}).get("cosponsors"))
    return f"; {n} kept their co-sponsors as they stood" if n else ""


def with_text_links(rows, page):
    """Give each row the link the results page `page` holds for its text
    (text_links), and say how many have one. A row keeps a link it already
    has (the CSV's, or an earlier night's through merge)."""
    links, twice = text_links(page or "")
    for r in rows:
        if r.get("lsr") in links and not r.get("text_pdf"):
            r["text_pdf"] = links[r["lsr"]]
    n = sum(1 for r in rows if r.get("text_pdf"))
    print(f"  {n} of {len(rows)} requests link their text"
          + (f"; {len(twice)} row(s) with two links left unread: {', '.join(twice[:6])}"
             if twice else ""))
    return n


# ---- the texts: the night's drain (THE TEXT, ONCE IT IS PUBLIC) ----------------

def load_rows():
    """lsrs.json's rows, or [] where it is not here or will not read."""
    try:
        rows = json.loads(OUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def load_state():
    """archive/lsr_texts.json: {request: {"url", "state", "attempts", "error",
    "bytes", "fetched", "text"}}, {} where there is none yet."""
    try:
        d = json.loads(TEXT_STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def save_state(state):
    TEXT_STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = TEXT_STATE.with_name(TEXT_STATE.name + ".part")
    tmp.write_text(json.dumps(dict(sorted(state.items())), indent=1), encoding="utf-8")
    os.replace(tmp, TEXT_STATE)


# What the drain said of every text it asked for while it kept only a PDF.
OLD_NOT_PDF = "not a PDF"


def filed_text(blob, num):
    """(text, what is wrong) of a web page served as request `num`'s text: the
    bill's own words, a line each, from the page's <main> and none of its
    menus, or "" and why the page is not that text -- it carries no bill, or
    it does not print the request's number as a bill does ("27-0089")."""
    import bill_page
    page = blob.decode("utf-8", "replace")
    m = re.search(r"<main\b.*?</main\s*>", page, re.I | re.S)
    if not m:
        return "", f"neither a PDF nor a page with a text on it ({len(blob):,} bytes)"
    text = bill_page.text_of(m.group(0))
    rec = bill_page.parse_text(m.group(0), "", num[:4])
    # A title is enough beside the number below: a housekeeping resolution prints no heading of
    # its version (thirteen of 2025-2026's did not).
    if not (rec.get("version") or rec.get("title")) or len(rec["text"]) < 100:
        return "", f"a page with no bill on it ({len(blob):,} bytes)"
    year, n = num.split("-")
    if not re.search(rf"(?<![\d-]){year[2:]}-0*{int(n)}(?![\d-])", text):
        return "", "a bill's page that does not print this request's number"
    return text, ""


def texts_wanted(rows=None, state=None):
    """[(request, address)] the list links a text for and this disk has not
    settled: never asked for, or asked for at another address (a new link is
    a new document), or still to be asked again. A text fetched (held), not
    served (gone) or asked for three times (failed) at the address the list
    gives now is not asked for again. Nor is one the General Court's database
    has given us (24 December 2026: bill_text_from_db.requests_printed), since
    the site shows that copy (build_lsrs.bill_texts)."""
    import bill_text_from_db
    rows = load_rows() if rows is None else rows
    state = load_state() if state is None else state
    printed = bill_text_from_db.requests_printed()
    out = []
    for r in rows:
        num, url = str(r.get("lsr") or ""), str(r.get("text_pdf") or "")
        if not (LSR_NO.match(num) and url) or num in printed:
            continue
        s = state.get(num) or {}
        if (s.get("url") == url and s.get("state") in ("held", "gone", "failed")
                and not str(s.get("error") or "").startswith(OLD_NOT_PDF)):
            continue
        out.append((num, url))
    return sorted(out)


def _fetch(url, timeout=60):
    """One document, identified, its bytes."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def drain_texts(a, held):
    """Up to --budget of texts_wanted(), fetched. 0 done, 1 stopped, 2 refused:
    the calendars' drain's rules (fetch_calendar_archive.drain), so the lane
    and the night read its status as they read that one's."""
    state, stopped = load_state(), ""
    todo = texts_wanted(load_rows(), state)
    n = min(len(todo), a.budget)
    print(f"{len(todo):,} request text(s) wanted, taking {n:,} this run about {a.delay:g}s apart")
    got = fail = run = dropped = odd = 0
    try:
        for i, (num, url) in enumerate(todo[:a.budget], 1):
            if a.night or i > 1:
                # Paced, with jitter; and on the night a pause before the first
                # too, because the night asked this address a moment before.
                time.sleep(GC.wait("lsr_texts", a.delay))
            # Immediately before the request: a refusal another process met, or
            # a lane gone, while this one waited, stops it here.
            if refusal.MARK.exists():
                stopped = "refused"
                print("\narchive/refused.json is on file. Stopping.")
                break
            if not held.still():
                stopped = "the lane"
                print("\nThe lane holding archive/.lock is gone. Stopping.")
                break
            # And the Host's guards: a text the list links on
            # bill_status/legacy/bs2016/ is not asked on a session day.
            shut = GC.closed(url)
            if shut:
                stopped = "a session day"
                print(f"\nStopping before {num}. {shut}")
                break
            s = state.setdefault(num, {})
            if s.get("url") != url or str(s.get("error") or "").startswith(OLD_NOT_PDF):
                s.clear()
                s["url"] = url
            page = False
            try:
                blob = _fetch(url)
                kind = refusal.classify(body=blob[:4000].decode("utf-8", "replace"))
                why = "the firewall's block page, served as 200" if kind else ""
                if not kind and not blob.startswith(b"%PDF"):
                    page, why = True, filed_text(blob, num)[1]
                    kind = "failed" if why else ""
            except Exception as e:                          # noqa: BLE001
                kind, why = refusal.classify(e) or "failed", f"{type(e).__name__}: {e}"
            if kind:
                s["attempts"] = int(s.get("attempts") or 0) + 1
                s["error"] = why[:180]
                fail += 1
                print(f"  [{i}] {num}: {kind}: {s['error'][:80]}", flush=True)
                if kind == "refused":
                    refusal.note("fetch_lsrs", s["error"])
                    stopped = "refused"
                    print("\nRefused. Stopping and not coming back today.\npython3 netcheck.py "
                          "says what kind of refusal it is without making it worse.")
                    break
                if kind == "missing":
                    # Linked by the list and not served: the list is out of date,
                    # and asking again would not change that.
                    s["state"] = "gone"
                    continue
                s["state"] = "failed" if s["attempts"] >= 3 else "wanted"
                # A PAGE OF THE GENERAL COURT'S OWN THAT IS NOT THE TEXT (23
                # December 2026) is the document's trouble and not the server's,
                # which answered as it always does: the next is asked for, where
                # two in a row ended the night's asking. Five in a row is every
                # page changed, and ends it. A page of any other shape -- no
                # <main> on it, which every page of theirs has -- may be
                # somebody's gate, and still counts as a failure, below.
                if page and re.search(rb"<main\b", blob, re.I):
                    run, odd = 0, odd + 1
                    if odd >= 5:
                        stopped = "five unread in a row"
                        print("\nFive pages in a row that are not a request's text. Stopping.")
                        break
                    continue
                run += 1
                if kind == "dropped":
                    dropped += 1
                    if dropped >= 2:
                        refusal.note("fetch_lsrs", s["error"], kind="dropped")
                        stopped = "refused"
                        print("\nTwo dropped connections this run. Stopping and not coming "
                              "back today.")
                        break
                if run >= 2:
                    stopped = "two in a row"
                    print("\nTwo in a row. Stopping.")
                    break
                time.sleep(GC.pause(120 if kind == "dropped" else a.delay * 3))
                continue
            run = odd = 0
            TEXTS.mkdir(parents=True, exist_ok=True)
            doc = TEXTS / f"{num}{'.html' if page else '.pdf'}"
            # A part file, then a rename; and an earlier address's document of
            # the other kind goes, and its text, so --read-texts reads this one.
            tmp = doc.with_name(doc.name + ".part")
            tmp.write_bytes(blob)
            os.replace(tmp, doc)
            doc.with_suffix(".pdf" if page else ".html").unlink(missing_ok=True)
            doc.with_suffix(".txt").unlink(missing_ok=True)
            s.update(state="held", bytes=len(blob), error="",
                     fetched=time.strftime("%Y-%m-%dT%H:%M:%S"))
            s.pop("text", None)
            got += 1
    finally:
        save_state(state)
    print(f"\n{got:,} fetched, {fail} failed")
    if stopped == "refused":
        return 2
    return 1 if stopped else 0


def sample_texts(nums, folder, delay=TEXT_PAUSE):
    """What one or two requests' text links serve, saved whole with its
    headers, for a person's eye: the reader of the texts is written from a
    document and not from a guess at one (23 December 2026: every link asked
    so far had answered something that is not a PDF, and only its size was
    kept). Paced as the drain is, one try each, and the first refusal or
    failure ends it. The drain's record is not touched. 0 done, 1 stopped,
    2 refused."""
    links = {str(r.get("lsr") or ""): str(r.get("text_pdf") or "") for r in load_rows()}
    if not 1 <= len(nums) <= 2 or not all(links.get(n) for n in nums):
        raise SystemExit("  --sample takes one or two requests whose text the list links.")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for i, num in enumerate(nums):
        if i:
            time.sleep(GC.wait("lsr_texts", delay))
        shut = GC.closed(links[num])
        if refusal.MARK.exists() or shut:
            print(f"  Stopping before {num}. {shut or 'archive/refused.json is on file.'}")
            return 1
        try:
            with urllib.request.urlopen(urllib.request.Request(links[num], headers=UA),
                                        timeout=60) as r:
                blob, head = r.read(), str(r.headers)
            kind = refusal.classify(body=blob[:4000].decode("utf-8", "replace"))
            why = "the firewall's block page, served as 200"
        except Exception as e:                              # noqa: BLE001
            blob, kind, why = None, refusal.classify(e) or "failed", f"{type(e).__name__}: {e}"
        if blob is not None:
            (folder / f"{num}.body").write_bytes(blob)
            (folder / f"{num}.headers.txt").write_text(f"{links[num]}\n{head}", encoding="utf-8")
            print(f"  {num}: {len(blob):,} bytes, beginning {blob[:40]!r}", flush=True)
        if kind:
            print(f"  {num}: {kind}: {why[:180]}. Stopping.")
            if kind in ("refused", "dropped"):
                refusal.note("fetch_lsrs", why)
            return 2 if kind == "refused" else 1
    return 0


def read_texts():
    """The text of each document fetched, beside it: a page's by filed_text, a
    PDF's by pdftotext -layout (extract_calendar_text.extract, the calendars'
    own reading). Asks nobody. One that gives no text is recorded so ("text":
    "none"), and is not fetched again for it. Returns how many were read."""
    import extract_calendar_text as ET
    state, n, none = load_state(), 0, []
    for num, s in sorted(state.items()):
        page = TEXTS / f"{num}.html"
        doc = page if page.is_file() else page.with_suffix(".pdf")
        txt = doc.with_suffix(".txt")
        if s.get("state") != "held" or not doc.is_file() or (txt.is_file() and txt.stat().st_size):
            continue
        if doc == page:
            text, why = filed_text(page.read_bytes(), num)
            how = why or "the page"
        else:
            text, how = ET.extract(doc, layout_only=True)
        if text and text.strip():
            tmp = txt.with_name(txt.name + ".part")
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, txt)
            s["text"] = how
            n += 1
        else:
            s["text"] = "none"
            none.append(f"{num} ({how})")
    save_state(state)
    print(f"  the text of {n} request(s) read" + (f"; none in {', '.join(none)}" if none else ""))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true",
                    help="load the search page and report what it offers; save nothing")
    ap.add_argument("--parse", action="store_true",
                    help="re-read the saved CSV; touches no network")
    ap.add_argument("--texts", action="store_true",
                    help="fetch the request texts the list links and this disk does not hold: "
                         "the night's drain (nightly.take_lsr_texts)")
    ap.add_argument("--read-texts", action="store_true",
                    help="the text of each document fetched, beside it; touches no network")
    ap.add_argument("--sample", nargs="+", metavar="REQUEST",
                    help="save what one or two requests' text links serve, whole, to --to, and stop")
    ap.add_argument("--to", metavar="FOLDER", default="archive/lsr_text_samples",
                    help="(--sample) the folder")
    ap.add_argument("--budget", type=int, default=TEXT_BUDGET,
                    help=f"(--texts) texts this run, then stop (default {TEXT_BUDGET})")
    ap.add_argument("--delay", type=GC.seconds("lsr_texts"), default=TEXT_PAUSE,
                    help=f"(--texts) seconds between requests, jittered (default {TEXT_PAUSE:g}; "
                         f"never under the Host's floor, {GC.floor('lsr_texts'):g})")
    ap.add_argument("--night", action="store_true",
                    help="(--texts) the night's: a pause before the first request as well")
    hosts.add_flag(ap)
    a = ap.parse_args()

    # --read-texts asks nobody, as --parse does: before the check.
    if a.read_texts:
        read_texts()
        return 0
    # --parse asks nobody, so neither a refusal nor GitHub's night stops it:
    # the check comes after it, as fetch_legislation.py's does.
    if a.parse:
        if not RAW_CSV.exists():
            raise SystemExit(f"  {RAW_CSV} is not here. Run without --parse first.")
        rows = parse_csv(RAW_CSV.read_text(encoding="utf-8", errors="replace"))
        # And the page of every request saved beside it, where it is
        # (AND THE REQUESTS THE CSV DOES NOT HOLD).
        saved = RAW_PAGE.with_name("lsr_results.html")
        rows, page_read, listed, said = with_page_rows(
            rows, saved.read_text(encoding="utf-8", errors="replace") if saved.is_file() else None)
        merged, gone = merge(rows, page_read, said)
        OUT.write_text(json.dumps(merged, indent=1), encoding="utf-8")
        print(f"{len(rows)} requests parsed -> {OUT}"
              + (f"; {gone} newly marked withdrawn" if gone else ""))
        print(f"  {LISTED}{listed}{co_kept(rows, merged, said)}")
        return 0
    # --sample writes nothing the night keeps, so it is any machine's to run,
    # behind the same refusal check, lane and pace.
    if a.sample:
        refusal.check("The request texts' sample")
        GC.begin(SEARCH, "The request texts' sample", a.on_a_session_day)
        with refusal.hold("a sample of the request texts"):
            return sample_texts(a.sample, a.to, a.delay)
    # One writer per file: the night takes the requests, and lsrs.json reaches
    # this machine from R2.
    refusal.stand_down("The LSR fetch", "GitHub's nightly takes next session's bill "
                       "requests now, and lsrs.json reaches this machine from R2.")
    refusal.check("The LSR fetch")
    GC.begin(SEARCH, "The LSR fetch", a.on_a_session_day)
    if a.texts:
        with refusal.hold("the request texts") as held:
            return drain_texts(a, held)

    print(f"asking {SEARCH} for the page that offers the file")
    # A PAUSE BEFORE THE FIRST REQUEST TOO (27 November 2026), as the listing
    # of calendars and journals waits before its own. The night asks this
    # server for the day's files before it comes here, and on a night its
    # database steps are held or skipped, a moment before. This cannot know
    # what asked before it, so it always waits.
    time.sleep(GC.wait("lsr_list", PAUSE))
    body, enc = get(SEARCH)
    html = body.decode(enc, "replace")
    RAW_PAGE.parent.mkdir(parents=True, exist_ok=True)
    RAW_PAGE.write_text(html, encoding="utf-8")
    target = find_csv(html)
    if not target:
        raise SystemExit(
            "  nothing on that page offers a CSV.\n"
            f"  The page is saved at {RAW_PAGE}; read it and fix CSV_LINK.\n"
            "  Nothing else is asked for -- a guessed address is how this "
            "address was blocked the first time.")
    print(f"  the CSV is a postback to {target}")
    if a.probe:
        print("  --probe: stopping here, nothing downloaded")
        return 0

    fields = hidden_fields(html)
    missing = [f for f in HIDDEN if f not in fields]
    if missing:
        print(f"  WARNING: the form is missing {', '.join(missing)}; "
              "the postback may be refused")
    time.sleep(GC.wait("lsr_list", PAUSE))
    raw, enc2, ctype, disp = post(SEARCH, {**fields, "__EVENTTARGET": target,
                                           "__EVENTARGUMENT": ""})
    body_text = raw.decode(enc2, "replace")
    looks_csv = ("csv" in ctype.lower() or "csv" in disp.lower()
                 or ("," in body_text[:400] and "<html" not in body_text[:400].lower()))
    page = None
    if looks_csv:
        RAW_CSV.write_bytes(raw)
        print(f"  {len(raw):,} bytes of CSV -> {RAW_CSV}")
        rows = parse_csv(body_text)
    else:
        # The postback answered with a page rather than a file. The results
        # page carries the same four fields, so read those instead of asking
        # again in a different way.
        print("  the postback did not return a file; reading the results page")
        time.sleep(GC.wait("lsr_list", PAUSE))
        raw2, enc3 = get(RESULTS)
        RAW_PAGE.with_name("lsr_results.html").write_bytes(raw2)
        page = raw2.decode(enc3, "replace")
        rows, why = page_listed(page)
        if not rows:
            raise SystemExit(
                f"  the results page yielded no requests either ({why}). Both are saved "
                "under archive/; read them before asking again.")
        rows = [dict(r, from_page=True) for r in rows]
        print(f"  {len(rows)} requests read from the results page")
        page_read, said = True, {r["lsr"] for r in rows}
        listed = (f"the CSV was not served, the page listed {len(rows)}, {len(rows)} taken from "
                  f"the page, {sum(1 for r in rows if r.get('cosponsors'))} with co-sponsors from it")
    # THE REQUESTS THE CSV DOES NOT HOLD, AND THE LINKS TO THE TEXTS (THE TEXT,
    # ONCE IT IS PUBLIC): the page the search page links for every request,
    # read every night, one request more, for the requests it lists that the
    # CSV does not and for each request's text link where the CSV gives none.
    # Never a constructed address: where the search page links no such page,
    # none, and nothing is taken from it.
    if page is None:
        addr = results_link(html)
        if addr:
            time.sleep(GC.wait("lsr_list", PAUSE))
            raw3, enc4 = get(addr)
            RAW_PAGE.with_name("lsr_results.html").write_bytes(raw3)
            page = raw3.decode(enc4, "replace")
        else:
            print("  the search page links no page of every request: no text link is read")
        rows, page_read, listed, said = with_page_rows(rows, page)
    with_text_links(rows, page)
    have = {r["lsr"] for r in rows}
    held = 0 if page_read else sum(1 for r in load_rows() if r.get("from_page")
                                   and not r.get("withdrawn") and r.get("lsr") not in have)
    merged, gone = merge(rows, page_read, said)
    print(f"  {LISTED}{listed}"
          + (f"; {held} taken from it before kept as they stood" if held else "")
          + co_kept(rows, merged, said))
    OUT.write_text(json.dumps(merged, indent=1), encoding="utf-8")
    sessions = sorted({r["session"] for r in rows})
    print(f"{len(rows)} requests for {', '.join(str(s) for s in sessions)} -> {OUT}")
    if gone:
        print(f"  {gone} request(s) no longer listed, kept and marked withdrawn")
    print("\nThese are requests, not bills: a title, a prime sponsor and any co-sponsors, "
          "and nothing else\nuntil one is drafted and introduced.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
