#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-09.8
"""
The built site, read back: one reader of the record inside a page.

Every bill's record used to sit beside its page as site/bills/<year>/<ID>.json
and three tools read it there with a glob. Then the records moved INSIDE the
pages -- one file per bill instead of two, which is what took the site from
73,086 files to 39,501 -- and site/bills/ was left holding the 98 records too
large to inline. The globs still matched. They just matched 98 files instead
of 33,683, and nothing failed:

    IS EVERY SCHEDULED PROCEEDING ON THE SITE  (6,781 in the manifest)
      on the site      290   4%
      absent         6,491   96%

Nothing was absent. 10,310 stations were published and the reader was looking
in the wrong place, and because the answer was a number rather than an error
it read as a catastrophe instead of as a bug. That is this project's oldest
failure -- a tool run against a subset, reporting confidently on the whole --
and the fix for it here is to stop having several readers of one convention.

The convention, which shell.py writes:

    <script type="application/json" id="gr-data">{...}</script>   inlined
    <meta name="gr-data" content="/bills/2025/HB1.json">          kept beside

build_bill_pages.embedded() reads the first of those for its own idempotence
and predates this; it is the writer's own read-back and is left where it is.
Anything that wants to know what the site published should come here.

And every bill's row -- the list the bills page and the search draw from --
is read here too, by bill_index(), from the per-term files the pages fetch
(5 October 2026). The block above it says why, and what its three answers
are.

And the same records, handed on (21 November 2026): build_bill_pages writes
every record it puts in a page into site-records/<term>.jsonl beside site/
as well, and the later steps that want every bill's record -- the committee
pages, the feeds and the downloads -- read that through handed() instead of
reading 33,717 pages back. The block above handed() says what is in it, why
it is outside site/, and when it is refused.
"""

import hashlib
import heapq
import json
import os
import re
from pathlib import Path

INLINE = re.compile(
    r'<script type="application/json" id="gr-data">(.*?)</script>', re.S)
INLINE_OPEN = '<script type="application/json" id="gr-data">'
INLINE_CLOSE = "</script>"
META = re.compile(r'<meta name="gr-data" content="([^"]+)"')


def records(site="site", years=None):
    """(year, BILLID, record) for every bill page that carries one.

    years limits the walk to those directories -- a caller that only cares
    about the terms with recordings reads 2,234 pages instead of 33,683.
    """
    site = Path(site)
    root = site / "bill"
    if not root.is_dir():
        return
    dirs = ([root / str(y) for y in years] if years
            else sorted(d for d in root.iterdir() if d.is_dir()))
    for d in dirs:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.html")):
            rec = _page_record(site, f)
            if rec is not None:
                yield d.name, f.stem.upper(), rec


def _page_record(site, f):
    """The record one bill page carries, inlined or beside it; None if none.

    A page whose record will not parse is worth knowing about, but it is one
    page: the caller counts them rather than having the walk stop on it.
    """
    text = f.read_text(encoding="utf-8", errors="replace")
    # INLINE's own span, found by str.find (16 October 2026, private/
    # BUILD_SPEED.md, F): the first opening tag and the first closing tag
    # after it, which is what the lazy pattern matched -- and a closing tag
    # missing after the first opening tag is missing after any later one.
    # The pattern stepped through every character of a page to get there,
    # twice over every bill page a night reads back. INLINE stays the
    # definition, and preflight holds the two to the same answer.
    i = text.find(INLINE_OPEN)
    j = text.find(INLINE_CLOSE, i + len(INLINE_OPEN)) if i >= 0 else -1
    if j >= 0:
        raw = text[i + len(INLINE_OPEN):j]
    else:
        mm = META.search(text)
        if not mm:
            return None
        side = Path(site) / mm.group(1).lstrip("/")
        if not side.exists():
            return None
        raw = side.read_text(encoding="utf-8")
    try:
        return json.loads(raw)
    except ValueError:
        return None


def one(site, year, bid):
    """One bill's record, by the folder year and the bill id; None if absent.

    For a caller that wants a single bill -- the report compiler shows what a
    page says beside what a reader said about it -- and should not walk a
    year of pages to find it. Same convention, same reading, as records().
    """
    f = Path(site) / "bill" / str(year) / f"{str(bid).lower()}.html"
    return _page_record(site, f) if f.is_file() else None


def stations(site="site", years=None):
    """(year, BILLID, station) for every proceeding the site publishes."""
    for year, bid, rec in records(site, years):
        for s in (rec.get("stations") or []):
            yield year, bid, s


def by_bill(site="site", years=None, fields=None):
    """{(year, BILLID): record}, from one walk, for callers that look bills up.

    The committee pages and the feeds used to open site/bills/<year>/<ID>.json
    one bill at a time, and when the records moved inside the pages those
    files stopped existing for all but the largest few. A missing file read as
    "this bill has nothing", so for two days the committee pages printed no
    time for 9,672 proceedings the bill pages timed, and 5,436 bill pages
    advertised a feed nobody wrote. A lookup keyed the same way as the old
    path, filled from here, cannot drift from the pages again.

    fields keeps only those keys of each record: the feeds need the events
    and sponsors of 9,739 bills, not every ballot of 33,683. The year is the
    folder the page sits in, as a string, and the bill is upper case.
    """
    out = {}
    for year, bid, rec in records(site, years):
        out[(year, bid)] = ({k: rec[k] for k in fields if k in rec}
                            if fields else rec)
    return out


def video_years(default=("2025", "2026")):
    """The years that have recordings, from proceedings.csv's own terms.

    A pair of literals would go stale the first time an earlier term gets
    video, and the terms are already written down.
    """
    try:
        import proceedings as P
        found = sorted({y for r in P.load() if r.get("video_id")
                        for y in str(r.get("term") or "").split("-")
                        if y.isdigit()})
        return found or list(default)
    except Exception:
        return list(default)


# ---- the hand-off of the bill records ------------------------------------------
#
# ONE COPY OF THE RECORDS FOR THE STEPS AFTER THE PAGES (21 November 2026; the
# refactor's B7, reports/refactor/stage0-build.md, F5). build_bill_pages puts
# every bill's record in its page, and the committee pages, the feeds and the
# downloads then read all 33,717 pages back -- 1.5 GB of HTML, five walks a
# night -- to get the records out again. So build_bill_pages, which has each
# record's text in hand as it writes the page, writes it once more, a line a
# bill, into one JSON Lines file a term:
#
#   site-records/<term>.jsonl   {"year": "2025", "bill": "HB1", "term":
#                               "2025-2026", "record": {...}} a line, the
#                               record the page carries; within a file in
#                               the order records() walks the pages: by
#                               year, then by the page's file name
#   site-records/index.json     written last: each term's file, its bills by
#                               year, and the sha256 of every idx/<term>.json
#                               the records were written beside
#
# BESIDE site/, NOT IN IT: everything under site/ is deployed (wrangler pages
# deploy site), and a file there would be on the site and count against
# Cloudflare's file cap. The folder is the site's own name with "-records"
# after it, so a build into another folder has its own (handoff_dir), and
# git, the backup and the night's kit leave it out as they leave out site/.
#
# handed() and handed_by_bill() read it as records() and by_bill() read the
# pages -- the same (year, BILLID, record), in the same order -- and REFUSE IT
# (Stale, raised) rather than answer from a copy that may not be the pages':
#
#   no index.json, and bill pages built   a run stopped short, or pages built
#                                         by code from before the hand-off
#   an idx/<term>.json not as it was      the site data was built again, or
#     when the records were handed off    another term's site is here
#   a bill page newer than index.json     the pages were written again since
#   no bill page of the years it holds    the pages were taken away since
#   a term's file short of its count      a file cut short
#
# No index.json and no bill page at all is a site with no bills drawn: nothing,
# as records() gives nothing there. A preflight check holds the two readers to
# the same answer on the fixture's built site (_bill_handoff_equals_pages).

HANDOFF_INDEX = "index.json"
HANDOFF_FORMAT = 1


class Stale(Exception):
    """The hand-off of the bill records is missing or is not of these pages.
    The message says which, and what to run."""


def handoff_dir(site="site"):
    """The hand-off's folder: beside the site, under its name with "-records"
    after it (site -> site-records)."""
    s = Path(os.path.abspath(site))
    return s.parent / f"{s.name}-records"


def _page_name(bid):
    """A bill's page file name, as build_bill_pages names it."""
    return f"{str(bid).lower()}.html"


_SHAS = {}


def _index_shas(site):
    """{term: sha256 of site/idx/<term>.json} for every term file there. Each
    file's hash is kept for its path, size and time, because the downloads
    ask once a term."""
    idx = Path(site) / "idx"
    if not idx.is_dir():
        return {}
    out = {}
    for f in sorted(idx.glob("*.json")):
        if not TERM_FILE.fullmatch(f.stem):
            continue
        st = f.stat()
        key = (os.path.abspath(f), st.st_size, st.st_mtime_ns)
        if key not in _SHAS:
            _SHAS[key] = hashlib.sha256(f.read_bytes()).hexdigest()
        out[f.stem] = _SHAS[key]
    return out


class HandOff:
    """The writer: build_bill_pages hands it each record as it writes the
    page (add), then close(). index.json is taken away first and written last,
    so a run stopped half way leaves no hand-off at all, never half of one.

    A term's lines are kept until the next term's begin (build_bill_pages
    goes a term at a time) and written sorted; a term met again is sorted
    again when the hand-off closes."""

    def __init__(self, site="site"):
        self.site = Path(site)
        self.dir = handoff_dir(site)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / HANDOFF_INDEX).unlink(missing_ok=True)
        for p in self.dir.glob("*.part"):
            p.unlink()
        self.terms, self.pages = {}, set()
        self.term, self.buf, self.flushed, self.unsorted = None, [], set(), set()

    def _part(self, term):
        return self.dir / f"{term}.jsonl.part"

    def add(self, term, year, bid, raw):
        """One bill: its term, its folder year, its id, and the record's JSON
        text exactly as its page carries it."""
        term, year = str(term), str(year)
        page = _page_name(bid)
        if (year, page) in self.pages:
            raise ValueError(f"two records for one page, bill/{year}/{page}")
        self.pages.add((year, page))
        raw = raw.strip()
        if "\n" in raw or "\r" in raw:
            raw = json.dumps(json.loads(raw))
        line = (f'{{"year": {json.dumps(year)}, "bill": {json.dumps(page[:-5].upper())}, '
                f'"term": {json.dumps(term)}, "record": {raw}}}\n')
        if term != self.term:
            self._flush()
            self.term = term
        self.buf.append(((year, page), line))
        t = self.terms.setdefault(term, {"file": f"{term}.jsonl", "bills": 0, "years": {}})
        t["bills"] += 1
        t["years"][year] = t["years"].get(year, 0) + 1

    def _flush(self):
        if self.term is None or not self.buf:
            return
        if self.term in self.flushed:
            self.unsorted.add(self.term)
        self.buf.sort(key=lambda x: x[0])
        with open(self._part(self.term), "a", encoding="utf-8", newline="\n") as f:
            f.writelines(line for _key, line in self.buf)
        self.flushed.add(self.term)
        self.buf = []

    def close(self):
        """The term files in place and index.json written; the index's dict."""
        self._flush()
        for term in self.unsorted:
            part = self._part(term)
            lines = part.read_text(encoding="utf-8").split("\n")[:-1]
            keyed = []
            for ln in lines:
                d = json.loads(ln)
                keyed.append(((d["year"], _page_name(d["bill"])), ln + "\n"))
            keyed.sort(key=lambda x: x[0])
            with open(part, "w", encoding="utf-8", newline="\n") as f:
                f.writelines(ln for _key, ln in keyed)
        for old in self.dir.glob("*.jsonl"):
            if old.stem not in self.terms:
                old.unlink()
        for term in self.terms:
            os.replace(self._part(term), self.dir / f"{term}.jsonl")
        doc = {"format": HANDOFF_FORMAT,
               "bills": sum(t["bills"] for t in self.terms.values()),
               "terms": {t: self.terms[t] for t in sorted(self.terms)},
               "index": _index_shas(self.site)}
        tmp = self.dir / (HANDOFF_INDEX + ".part")
        tmp.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, self.dir / HANDOFF_INDEX)
        return doc


def _year_dirs(root, years=None):
    if not root.is_dir():
        return []
    if years is not None:
        return [root / str(y) for y in years if (root / str(y)).is_dir()]
    return sorted(d for d in root.iterdir() if d.is_dir())


def _newest_page(root, years=None):
    """(mtime in ns, path) of the newest bill page in those year folders, or None."""
    best = None
    for d in _year_dirs(root, years):
        with os.scandir(d) as it:
            for e in it:
                if e.name.endswith(".html") and e.is_file():
                    m = e.stat().st_mtime_ns
                    if best is None or m > best[0]:
                        best = (m, e.path)
    return best


def handoff_index(site="site", years=None):
    """The hand-off's index.json, checked against these pages (the block
    above); None where there is neither a hand-off nor a bill page. Raises
    Stale where the hand-off is missing beside bill pages, or is not theirs.
    `years` limits the check of the pages' times to those year folders."""
    d, root = handoff_dir(site), Path(site) / "bill"
    m = d / HANDOFF_INDEX
    if not m.is_file():
        if _newest_page(root) is not None:
            raise Stale(f"{root} has bill pages and {d} no hand-off of their records "
                        f"({HANDOFF_INDEX} is not there): run build_bill_pages.py, which "
                        "writes both")
        return None
    try:
        doc = json.loads(m.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Stale(f"{m} will not read ({e}): run build_bill_pages.py") from None
    if not isinstance(doc, dict) or doc.get("format") != HANDOFF_FORMAT \
            or not isinstance(doc.get("terms"), dict):
        raise Stale(f"{m} is not a hand-off this code reads: run build_bill_pages.py")
    now, was = _index_shas(site), doc.get("index") or {}
    if now != was:
        moved = sorted(t for t in set(now) | set(was) if now.get(t) != was.get(t))
        raise Stale(f"the bill index has changed since {d} was written ({', '.join(moved[:3])}"
                    f"{' ...' if len(moved) > 3 else ''}): it is another build's records; "
                    "run build_bill_pages.py")
    newest = _newest_page(root, years)
    held = sum(n for info in doc["terms"].values() for y, n in (info.get("years") or {}).items()
               if years is None or y in {str(x) for x in years})
    if newest is None and held:
        raise Stale(f"{m} holds {held:,} records and {root} no bill page of them: the pages "
                    "were taken away since; build them again (build_bill_pages.py)")
    if newest is not None and newest[0] > m.stat().st_mtime_ns:
        raise Stale(f"{newest[1]} is newer than {m}: the pages were written again since "
                    "their records were handed off; run build_bill_pages.py")
    for t, info in doc["terms"].items():
        if not (d / info.get("file", "")).is_file():
            raise Stale(f"{m} names {t} and {d / str(info.get('file'))} is not there: "
                        "run build_bill_pages.py")
    return doc


def _term_lines(d, term, info, want, fields):
    """((year, page name), BILLID, record) for one term's file, in its order;
    Stale at the end if it holds fewer or more lines than its count."""
    n = 0
    with open(d / info["file"], encoding="utf-8", newline="\n") as f:
        for ln in f:
            if not ln.strip():
                continue
            n += 1
            try:
                row = json.loads(ln)
            except ValueError:
                raise Stale(f"{d / info['file']} line {n} will not read: "
                            "run build_bill_pages.py") from None
            if row.get("term") != term:
                raise Stale(f"{d / info['file']} line {n} is of {row.get('term')!r}, not {term}")
            year = row["year"]
            if want is not None and year not in want:
                continue
            rec = row["record"]
            if fields:
                rec = {k: rec[k] for k in fields if k in rec}
            yield (year, _page_name(row["bill"])), row["bill"], rec
    if n != info.get("bills"):
        raise Stale(f"{d / info['file']} holds {n:,} records and its index says "
                    f"{info.get('bills')!r}: a file cut short; run build_bill_pages.py")


def handed(site="site", years=None, fields=None):
    """(year, BILLID, record) for every bill, from the hand-off: what
    records(site, years) reads from the pages, in the same order. `fields`
    keeps only those keys of each record, as by_bill's does. Stale, raised,
    where the hand-off is missing or not these pages' (the block above)."""
    want = None if years is None else [str(y) for y in years]
    doc = handoff_index(site, want)
    if doc is None:
        return
    d = handoff_dir(site)
    streams = [_term_lines(d, t, info, None if want is None else set(want), fields)
               for t, info in sorted(doc["terms"].items())
               if want is None or set(info.get("years") or {}) & set(want)]
    if want is None or want == sorted(want):
        rows = heapq.merge(*streams, key=lambda x: x[0])
    else:
        at = {y: i for i, y in reversed(list(enumerate(want)))}
        rows = sorted((r for s in streams for r in s), key=lambda x: (at[x[0][0]], x[0][1]))
    for (year, _page), bid, rec in rows:
        yield year, bid, rec


def handed_by_bill(site="site", years=None, fields=None):
    """{(year, BILLID): record}, from the hand-off: by_bill's answer without
    reading a page."""
    return {(year, bid): rec for year, bid, rec in handed(site, years, fields)}


# ---- the bill index ------------------------------------------------------------
#
# ONE READER OF EVERY BILL'S ROW (5 October 2026). Every bill's row -- title,
# sponsor, committee, topic, status, passage -- is published one term to a
# file, site/idx/<term>.json, and site/meta.json names the terms. Those are
# what every page fetches. The build's own readers read site/index.json
# instead: the same rows joined into one file that no page fetched, 23.7 MB
# on 2 October -- nine tenths of the 25 MiB Cloudflare Pages takes in one
# file -- and a term's worth bigger with every field added to a row. They read
# the term files now, here, and the answer keeps apart three things a missing
# file used to blur:
#
#   no site built yet   None: there is no site/meta.json. GitHub's machine
#                       starts with site/ empty, and the callers that treat
#                       that as normal -- handoff, the nightly's census,
#                       preflight's data checks -- say so and go on.
#   broken              Broken, raised: meta.json will not read or names no
#                       term; a term it names has no file, or an empty or
#                       unreadable one; a row sits in another term's file;
#                       idx/ holds a term meta.json does not name, or term
#                       files and no meta.json at all. Each is a site whose
#                       pages would offer a different list of bills from the
#                       one it describes.
#   whole               every row: the terms in meta.json's order, which is
#                       newest first, and each term's rows in its file's order.
#
# The next session's bill requests (idx/<year>-requests.json, which meta.json
# names under "requests") are not bills, and are not in it.

TERM_FILE = re.compile(r"\d{4}-\d{4}")


class Broken(Exception):
    """The bill index is on disk and does not hold together. The message says
    which file, and how."""


def bill_index_files(meta):
    """The index files a meta.json names, as paths under the site: each term
    in its order, then the bill requests where it names them. For a caller
    that wants the bytes rather than the rows -- the nightly's fingerprint,
    of a built site and of what production serves."""
    meta = meta if isinstance(meta, dict) else {}
    terms = meta.get("terms") if isinstance(meta.get("terms"), list) else []
    names = [f"idx/{t}.json" for t in terms
             if isinstance(t, str) and TERM_FILE.fullmatch(t)]
    req = meta.get("requests")
    if isinstance(req, dict) and isinstance(req.get("term"), str) and req["term"]:
        names.append(f"idx/{req['term']}.json")
    return names


def bill_index(site="site"):
    """Every bill row the site publishes; None where no site is built.

    Raises Broken where the index is there and does not hold together. The
    block above says what each answer means.
    """
    site = Path(site)
    mp, idx = site / "meta.json", site / "idx"
    if not mp.exists():
        stray = (sorted(f.name for f in idx.glob("*.json") if TERM_FILE.fullmatch(f.stem))
                 if idx.is_dir() else [])
        if stray:
            raise Broken(f"{idx} holds {len(stray)} term file(s) ({', '.join(stray[:3])}) "
                         f"and there is no {mp} to say which are the site's")
        return None
    try:
        meta = json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Broken(f"{mp} will not read: {e}") from None
    terms = meta.get("terms") if isinstance(meta, dict) else None
    if not isinstance(terms, list) or not terms:
        raise Broken(f"{mp} names no terms, so no bill can be read")
    odd = [t for t in terms if not (isinstance(t, str) and TERM_FILE.fullmatch(t))]
    if odd:
        raise Broken(f"{mp} names {odd[:3]} among its terms, and a term is two years")
    rows = []
    for t in terms:
        f = idx / f"{t}.json"
        if not f.exists():
            raise Broken(f"{mp} names {t} and {f} is not there")
        try:
            part = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Broken(f"{f} will not read: {e}") from None
        if not isinstance(part, list) or not part:
            raise Broken(f"{f} holds no bills")
        other = [r for r in part if not isinstance(r, dict) or r.get("term") != t]
        if other:
            o = other[0] if isinstance(other[0], dict) else {}
            raise Broken(f"{f} holds {len(other):,} row(s) that are not of {t}, the "
                         f"first {o.get('id')!r} of {o.get('term')!r}")
        rows.extend(part)
    stray = sorted(f.stem for f in idx.glob("*.json")
                   if TERM_FILE.fullmatch(f.stem) and f.stem not in terms)
    if stray:
        raise Broken(f"{idx} holds {', '.join(stray[:3])}, which {mp} does not name: "
                     "a term no page offers, or one an earlier build left behind")
    return rows


def figures_term(rows):
    """The term the Learn pages' figures describe: the newest term at most
    half of whose bills are still moving and with at least half as many bills
    as the term before it, else the newest there is.

    A TERM IS DESCRIBED ONCE IT HAS A STORY (17 October 2026). The pages took
    the newest term in the index, the term the bill search opens on, and
    their figures are a term's whole story -- "The 2025-2026 term filed ...
    bills ... were killed ... were signed into law", the closest votes, each
    committee's record. The day the first bill of 2027 is introduced the
    newest term is a few dozen bills with nothing decided, and every one of
    those sentences would have told it. A term is described once most of its
    bills have been decided, which is the first year's session ending, and
    until then the term before it is, by name, as it was.

    AND ONCE IT HAS ENOUGH OF ONE (the review of 17 October 2026): a 2027
    term of one bill, already decided, is "at most half still moving" too. So
    a term is described only once it holds at least half as many bills as
    the term before it.
    """
    by = {}
    for r in rows or ():
        t = r.get("term") or ""
        if TERM_FILE.fullmatch(t):
            n = by.setdefault(t, [0, 0])
            n[0] += 1
            n[1] += r.get("kind") == "active"
    terms = sorted(by)
    for i in range(len(terms) - 1, -1, -1):
        t = terms[i]
        big = i == 0 or by[t][0] * 2 >= by[terms[i - 1]][0]
        if big and by[t][1] * 2 <= by[t][0]:
            return t
    return max(by, default="")


def bill_index_or_stop(site="site", who=""):
    """bill_index(), for a builder that cannot go on without every bill:
    the rows, or SystemExit saying what is missing and what to run. A builder
    that read an empty list here would write pages, counts and downloads of
    no bills and exit 0."""
    try:
        rows = bill_index(site)
    except Broken as e:
        raise SystemExit(f"{who or 'this step'}: the bill index is broken: {e}") from None
    if rows is None:
        raise SystemExit(f"{who or 'this step'}: no bill index in {site} (no meta.json). "
                         "Run build_site_v2.py first -- every bill comes from it.")
    return rows
