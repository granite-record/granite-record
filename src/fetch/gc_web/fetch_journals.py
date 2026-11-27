#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-04.14
"""
Find the journal and calendar PDFs so docket citations become links.

Keys carry the year: "HJ 7 2026" as well as "HJ 7". The same journal number
comes round every session, so a key without a year makes 2025's HJ 7 and
2026's HJ 7 the same entry, and adding a second session would quietly
repoint one year's citations at the other's documents. The bare key is
written too, so nothing that already depends on it breaks.

    python3 src/fetch/gc_web/fetch_journals.py --year 2026

Almost every docket action ends in a citation: "HJ 7 P. 55", "SC 11", "HC 10".
Those name the House or Senate Journal, or the Calendar, and the page within it
-- the official record of that action. We parse them today only to strip them
out, which throws away the best provenance in the whole dataset.

    Ought to Pass with Amendment 2026-0503h: MA VV 03/11/2026  HJ 7  P. 55
                                                               ^^^^^^^^^^^
                                          the authoritative source for that line

Journals are published per session day and numbered in order, so the same trick
that found the calendars works here: walk the session dates, try the next
journal number at each, keep what returns a PDF. Session dates come from the
roll call file, which records one per sitting.

Writes journals.json: {"HJ 7": "https://...", "SC 11": "https://...", ...}
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import json
import re
import hosts
import refusal
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

# The General Court's web server: its guards (src/lib/hosts.py, the declaration's).
GC = hosts.host("gc_web")

UA = {"User-Agent": "granite-record/1.0 (civic transparency project; "
                    "contact@graniterecord.org)"}

# Real examples, both chambers:
#   /house/calendars_journals/Journals/2026/HJ 07 March 11, 2026.PDF
#   /senate/calendars_journals/Journals/2026/SJ 11 May 7, 2026.PDF
#   /senate/calendars_journals/Calendars/2026/No 11 March 19 2026.PDF
BASE = "https://gc.nh.gov/{chamber}/calendars_journals/"


# Read the list; do not guess at the filenames.
#
# gc.nh.gov/{chamber}/calendars_journals is the same page the calendars come
# from, with a first dropdown that switches between Calendars and Journals. Its
# document options carry the FILENAME as their value and the number and date as
# their label, for every year back to 1997.
#
# This replaces a search that guessed: eight filename spellings per journal,
# multiplied by a window of candidate numbers per sitting, against a name that
# has to have the right date in it. That is hundreds of requests for files that
# mostly do not exist, which is the shape the General Court's firewall read as
# an attack when the calendar fetcher did the same thing -- and it blocked the
# address for it.
#
# Three requests now: load the page, switch to Journals, switch the year.
SEL_YEAR = "ctl00$pageBody$ddlYears"
SEL_KIND = "ctl00$pageBody$ddlCalJourn"
SEL_DOC = "ctl00$pageBody$ddlDoc"

SELECT_RE = re.compile(r"<select\b[^>]*\bname=[\"'](?P<name>[^\"']+)[\"'][^>]*>"
                       r"(?P<body>.*?)</select>", re.S | re.I)
OPTION_RE = re.compile(r"<option\b(?P<attrs>[^>]*)>(?P<text>.*?)</option>", re.S | re.I)
HIDDEN_RE = re.compile(r"<input\b[^>]*type=[\"']hidden[\"'][^>]*>", re.I)
ATTR_RE = re.compile(r"([\w:-]+)\s*=\s*[\"']([^\"']*)[\"']")
# "HJ 11 April 29, 2026", "No 7 February 13 2026", "J 4 January 8 2026"
DOCNUM_RE = re.compile(r"\b(?:No|[HS]?J)\s*(\d+[A-Za-z]?)\b", re.I)
# The one viewer.aspx link on the page names the real directory for the
# current selection. The House writes it lowercase, 'calendars\\2026\\';
# the Senate writes 'Calendars\\2026\\'. Building that from the chamber
# name guesses at a path, which is the thing this file exists not to do.
VIEWER_RE = re.compile(r"viewer\.aspx\?fileName=([^\"'&<>\s][^\"'<>]*)", re.I)
WS_J = re.compile(r"\s+")


def _attrs(s):
    return {k.lower(): v for k, v in ATTR_RE.findall(s or "")}


def _hidden(page):
    out = {}
    for m in HIDDEN_RE.finditer(page):
        a = _attrs(m.group(0))
        if a.get("name"):
            out[a["name"]] = a.get("value", "")
    return out


def _options(page, name):
    for m in SELECT_RE.finditer(page):
        if m.group("name") == name:
            return [(_attrs(o.group("attrs")).get("value", ""),
                     WS_J.sub(" ", re.sub(r"<[^>]+>", "", o.group("text"))).strip())
                    for o in OPTION_RE.finditer(m.group("body"))]
    return []


class Refused(Exception):
    """The General Court refused a request. It is on file (refusal.note) by the
    time this is raised, and nothing more is asked."""


def journal_urls(chamber, letter, year, delay=10.0):
    """{number: url} for one chamber's journals in one year, from the index."""
    index = BASE.format(chamber=chamber)

    def fetch(data=None):
        req = urllib.request.Request(
            index, data=data,
            headers=dict(UA, **({"Content-Type":
                                 "application/x-www-form-urlencoded"} if data
                                else {})))
        # A REFUSAL IS RECORDED (7 October 2026), the one reading every
        # fetcher shares. A 403 on the House list was printed, and the Senate's
        # was asked for next; the block page served as a 200 read as a year
        # with no journals.
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                page = r.read().decode("utf-8", errors="replace")
        except Exception as e:
            if refusal.classify(e) == "refused":
                refusal.note("fetch_journals", f"{type(e).__name__}: {e} on {index}")
                raise Refused(f"{type(e).__name__}: {e}") from None
            raise
        if refusal.classify(body=page) == "refused":
            refusal.note("fetch_journals", f"the firewall's block page, with a 200, on {index}")
            raise Refused("the firewall's block page, with a 200")
        return page

    print(f"  reading the {chamber} journal list for {year}")
    page = fetch()
    years = [v for v, _ in _options(page, SEL_YEAR)]
    if years and str(year) not in years:
        print(f"    {year} is not offered; the page lists {years[0]} back to "
              f"{years[-1]}")
        return {}

    # The House offers Calendar/Journal; the Senate offers
    # SenateCalendar/SenateJournal. Posting a value the select does not carry
    # fails ASP.NET event validation, which comes back as HTTP 500 -- exactly
    # what the Senate returned once while the House worked.
    kinds = _options(page, SEL_KIND)
    kind = next((v for v, _ in kinds if "journal" in (v or "").lower()),
                next((v for v, lbl in kinds if "journal" in (lbl or "").lower()),
                     "Journal"))
    if kind != "Journal":
        print(f"    this page calls journals {kind!r}")

    # Journals, and the right year. One post does both.
    fields = _hidden(page)
    fields[SEL_KIND] = kind
    fields[SEL_YEAR] = str(year)
    fields["__EVENTTARGET"] = SEL_KIND
    fields["__EVENTARGUMENT"] = ""
    time.sleep(GC.pause(delay))
    page = fetch(urllib.parse.urlencode(fields).encode())
    docs = _options(page, SEL_DOC)

    # Switching two dropdowns at once can leave the year behind, so if the
    # labels do not name the year asked for, ask again for the year alone.
    if docs and not any(str(year) in lbl for _, lbl in docs):
        fields = _hidden(page)
        fields[SEL_KIND] = kind
        fields[SEL_YEAR] = str(year)
        fields["__EVENTTARGET"] = SEL_YEAR
        fields["__EVENTARGUMENT"] = ""
        time.sleep(GC.pause(delay))
        page = fetch(urllib.parse.urlencode(fields).encode())
        docs = _options(page, SEL_DOC)

    # The directory as the page itself writes it, taken from its viewer link
    # rather than assembled from the chamber name. The House says
    # 'journals\\2026\\' and the Senate 'Journals\\2026\\', and a wrong case here
    # is a link that 404s for every journal in the year.
    prefix = f"journals\\{year}\\"
    vm = VIEWER_RE.search(page)
    if vm:
        raw = urllib.parse.unquote(vm.group(1))
        cut = raw.rfind('\\')
        if cut >= 0 and str(year) in raw[:cut + 1]:
            prefix = raw[:cut + 1]
    if prefix.lower() != f"journals\\{year}\\".lower():
        print(f"    directory is {prefix!r}")

    out = {}
    for value, label in docs:
        if not value or str(year) not in label:
            continue
        m = DOCNUM_RE.search(label) or DOCNUM_RE.search(value)
        if not m:
            continue
        key = m.group(1)
        out[int(key) if key.isdigit() else key] = (
            index + "viewer.aspx?fileName="
            + urllib.parse.quote(prefix + value))
    nums = [k for k in out if isinstance(k, int)]
    print(f"    {len(out)} journals listed"
          + (f", numbered {min(nums)} to {max(nums)}" if nums else ""))
    if not out:
        print("    Nothing in the list. Send the output of "
              "probe_calendars.py, which reads the same page.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", required=True)
    ap.add_argument("--out", default="journals.json")
    ap.add_argument("--delay", type=GC.seconds(), default=10.0,
                    help="seconds between requests (default 10; never under the Host's "
                         f"floor, {GC.floor():g})")
    a = ap.parse_args()
    refusal.check("The journals fetch")
    GC.begin(BASE, "The journals fetch")

    found = {}
    if Path(a.out).exists():
        found = json.loads(Path(a.out).read_text(encoding="utf-8"))
        print(f"{len(found)} already known in {a.out}")

    failed, counts = [], {}
    refused, drops = False, 0
    asked = False
    for body, chamber, letter in (("H", "house", "H"), ("S", "senate", "S")):
        if asked:
            # The Senate's list is on the server the House's was just asked
            # of: its first request waits like any other (27 November 2026;
            # it left the moment the House's list was read, or had failed).
            time.sleep(GC.pause(a.delay))
        asked = True
        try:
            urls = journal_urls(chamber, letter, a.year, a.delay)
        except Refused as e:
            print(f"  {chamber}: REFUSED: {e}. Nothing more is asked, and refusal.py "
                  "now holds one for 24 hours;\n  python3 netcheck.py says what kind "
                  "it is without making it worse.")
            failed.append(chamber)
            refused = True
            break
        except Exception as e:
            print(f"  {chamber}: could not read the list: "
                  f"{type(e).__name__}: {e}")
            failed.append(chamber)
            # A second dropped connection is a refusal, as it is to every
            # fetcher (refusal.classify).
            drops += refusal.classify(e) == "dropped"
            if drops >= 2:
                refusal.note("fetch_journals", f"two dropped connections, the last "
                                               f"{type(e).__name__}: {e}")
                print("  Two dropped connections: a refusal. Nothing more is asked, "
                      "and refusal.py now holds one.")
                refused = True
                break
            continue
        counts[chamber] = len(urls)
        for num, url in sorted(urls.items(), key=lambda x: str(x[0])):
            # Keyed with the year as well as the number, because the same
            # journal number comes round every session and one key for both
            # would repoint a 2025 citation at a 2026 document.
            found[f"{letter}J {num} {a.year}"] = url
            found.setdefault(f"{letter}J {num}", url)

    Path(a.out).write_text(json.dumps(found, indent=2, sort_keys=True),
                           encoding="utf-8")
    print()
    print(f"{len(found)} journal links -> {a.out}")
    for chamber, n in counts.items():
        print(f"  {chamber}: {n} listed for {a.year}")
    print("build_site_v2.py reads this and turns 'HJ 7 P. 55' in a docket line")
    print("into a link to that journal, which is the official record of the")
    print("action being described.")

    # A chamber that could not be read leaves this file looking finished. The
    # count above is the whole file, not the whole year, so one chamber missing
    # is invisible in it -- a Senate 500 left every Senate journal on its
    # bare key while the House gained year-keyed ones, and the
    # closing line still said 46 links. Say so, and exit non-zero.
    if failed:
        print()
        print(f"INCOMPLETE: {', '.join(failed)} could not be read, so {a.out}")
        print(f"holds nothing new for that chamber in {a.year} and the total")
        print("above is not the whole of it. This merges, so re-running when")
        print("the server answers loses nothing already fetched.")
        raise SystemExit(2 if refused else 1)


if __name__ == "__main__":
    main()
