#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-23.1
"""
The Videos page's past recordings: the list /live searches, and the section
that searches it (the owner, 23 December 2026: "the Videos page with the Live
Now section should have a way to search or filter for committee videos by
name, by date, etc.").

    site/live/past/<term>.json   every recording of the term, newest first
    the section                  its form, its count and its list, which
                                 live-past.js fills, and without script a link
                                 to each committee's own list of recordings

build_live.py, the page's step, calls write() and puts the section in the
page. It runs after the committees' pages, the study committees', the session
days' and the Calendar's, whose lists this reads.

EVERY RECORDING ON RECORD, AND EACH FROM THE PAGE THAT LISTS IT. A committee's
Videos tab, a study committee's and a chamber's session days already say which
recordings are theirs, on what day and with which bills; the list takes those
from the pages' own files, so a search and the page it leads to cannot
disagree. The recordings no page lists -- a committee of conference's, a study
committee's of a past year, and a title the channel wrote in an older form --
were findable nowhere. They are here under the channel's own title, without
the date it carries, and lead to the recording on YouTube.

WHOSE AN UNLISTED RECORDING IS is read off its title and never weighed. It is
a standing committee's where the title, less the chamber it names, is that
committee's name with nothing after it but what a title says of a meeting
(AFTER: "Executive Session", "Budget Briefing", "Afternoon"); and a study
committee's where the title is the name its page bears, or is word for word
the title of a recording its page lists. Any other is under its title alone:
the words find it, and no committee's choice claims it.

WHAT IS LEFT OUT, and said by the count each run prints: a stream that has not
run yet, and a video with no day on record that no bill's history names -- a
tour of the State House, a memorial -- which is no meeting.

SMALL, AND A TERM AT A TIME. A row is an array, its committee a number into
the file's own list, and a page's address is made in the browser from the
committee's. The newest term is read when the section comes into view, and an
older one only when the search needs it. A file a term, never one a recording:
the deploy has a limit on files.

NO NEW CLAIM ABOUT A TIME: a row's start and length are the recording's own,
as the Videos tabs give them, and where in it a bill was taken up is the
page's it leads to.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import datetime
import html as html_lib
import json
import re
from collections import defaultdict

import i18n
import live_gen as LG
import proceedings
import shell as S

FOLDER = Path("live") / "past"
SCRIPT = "live-past.js"
TERM = re.compile(r"\d{4}-\d{4}")
# The kinds of meeting a row can carry, by its number here, in the order a
# committee's day runs; a session day and a conference say what they are in
# their name.
KINDS = ("public hearing", "hearing", "work session", "subcommittee work session",
         "full committee work session", "executive session", "study committee")
SESSION = {"H": ("House Session", "house"), "S": ("Senate Session", "senate")}
CONFERENCE = "Committees of Conference"
WORD = {"H": "House", "S": "Senate"}

# ---- a title without its date ------------------------------------------------
_MONTH = (r"(?:Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)"
          r"(?:uary|ruary|ch|il|ust|ember|ober)?\.?")
_NUM_DATE = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})(?:[/.-]+(\d{4}|\d{2}))?(?![\d/-])")
_WORD_DATE = re.compile(rf"\b({_MONTH})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(\d{{4}})\b)?", re.I)
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


def bare_title(title):
    """The channel's title without the date in it, which the row says beside it:
    "Senate Finance (02/08/22)" is "Senate Finance", and "House Finance -
    Division I(2/3/25)Afternoon Session" keeps its words either side."""
    s = _WORD_DATE.sub(" ", _NUM_DATE.sub(" ", title or ""))
    s = re.sub(r"\(\s*[-–,]*\s*", "(", s)
    s = re.sub(r"\(\s*\)", " ", s)
    s = re.sub(r"\s*[-–]?\s*\)", ")", s)
    s = re.sub(r"\s+", " ", re.sub(r"\s[-–]\s*[-–]\s", " - ", re.sub(r"\s+", " ", s)))
    if s.count("(") > s.count(")"):
        # A bracket the channel never shut, once its date is out: with words
        # after it, it is shut; with none, it goes.
        s = s.rstrip(" -–,:(") + (")" if not re.search(r"\(\s*$", s) else "")
        s = s if s.count("(") == s.count(")") else s.rstrip(")")
    return quieter(s.strip(" -–,:"))


# WRITTEN IN CAPITALS, READ IN SMALL LETTERS: the Senate's channel wrote its
# study committees' titles so in 2020 and 2021 ("COMMISSION TO STUDY TELEHEALTH
# SERVICES"). The words and their spelling are the channel's; only the case is
# changed, and a word that is letters stays them.
LETTERS = set("PFAS PTSD LTC NH HB SB COC JLCAR DCYF IDD ABD COVID LOB SH".split())
SMALL = set("a an and as at by for from in into of on or the to with".split())


def quieter(title):
    ws = title.split(" ")
    loud = [w for w in ws if len(re.sub(r"[^A-Za-z]", "", w)) > 3 and w.isupper() and w.strip(",()") not in LETTERS]
    if len(loud) < 3:
        return title
    def one(i, w):
        if not w.isupper() or re.sub(r"[^A-Z]", "", w) in LETTERS:
            return w
        if i and w.lower() in SMALL:
            return w.lower()
        return re.sub(r"[A-Z]+", lambda m: m.group(0).capitalize(), w)
    return " ".join(one(i, w) for i, w in enumerate(ws))


def title_day(title):
    """The day a title writes, as YYYY-MM-DD, or "": "Election Law (5/5/21 full
    download from Zoom)", "Coos County- Oct. 7, 2021". Only a whole date."""
    for m in _NUM_DATE.finditer(title or ""):
        if m.group(3):
            mo, d, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                return datetime.date(y + 2000 if y < 100 else y, mo, d).isoformat()
            except ValueError:
                continue
    for m in _WORD_DATE.finditer(title or ""):
        if m.group(3):
            try:
                return datetime.date(int(m.group(3)), _MONTHS.index(m.group(1)[:3].lower()) + 1,
                                     int(m.group(2))).isoformat()
            except ValueError:
                continue
    return ""


# ---- whose an unlisted recording is --------------------------------------------
# What a title may say after a committee's name and still be that committee's
# meeting: each a word of a title on the two channels (23 December 2026).
AFTER = set("""committee committees session sessions exec executive meeting meetings work public
hearing hearings budget briefing briefings orientation afternoon morning continued remote regular
full pt part livestream community input revenue estimates economic agency presentations presentation
deliberations subcommittee lob sh gp room division i ii iii download downloaded video from zoom am pm
and joint w audio for hb sb hcr cacr fn l a local""".split())
# "9:30am", "302", "HB1387".
NUMBER = re.compile(r"(?:hb|sb|hcr|cacr)?\d+(?:[ap]m)?")


def words_of(s):
    """A title or a name as its words: small letters, "&" as "and", no marks."""
    return re.findall(r"[a-z0-9]+", (s or "").lower().replace("&", " and ").replace("’", "'").replace("'", ""))


def chamber_said(words):
    """("H"|"S"|"", the words after it): the chamber a title names first."""
    w = words[1:] if words[:1] == ["nh"] and words[1:2] in (["house"], ["senate"]) else words
    if w[:2] == ["remote", "meeting"]:
        w = words = w[3:] if w[2:3] == ["of"] else w[2:]
    if w[:1] in (["house"], ["senate"]):
        return w[0][0].upper(), w[1:]
    return "", words


def named_by(words, names):
    """The committee a title's words are, or None: the longest name in `names`
    ({its words: committee}) the title begins with, where all that follows is
    AFTER's, a number, or the committee it sat jointly with."""
    if words[:2] == ["committee", "on"]:
        words = words[2:]
    for n in range(len(words), 0, -1):
        got = names.get(tuple(words[:n]))
        if got is None:
            continue
        rest = words[n:]
        if rest[:1] == ["with"] or rest[:2] == ["joint", "with"] \
                or all(w in AFTER or NUMBER.fullmatch(w) for w in rest):
            return got
        return None
    return None


# ---- the pages' own lists --------------------------------------------------------
def _text(html):
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", "", html)).split())


def _json(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


class Gathered:
    """What the pages and the table say: rows (dicts), who (committees by key)."""

    def __init__(self):
        self.rows, self.who = {}, {}

    def add(self, vid, **row):
        self.rows.setdefault(vid, dict(row, id=vid))


def committees(site, G):
    """Every standing committee's recordings, from its page's file, and the
    names an unlisted title can give: {(chamber, term): {the name's words:
    key}}, of the committees that sat in that term -- from the first of a
    committee's record to its last, or on to now where it has not ended -- so a
    title of 2025 is never a committee's that ended in 2008. One name that two
    committees of a chamber bore in one term names neither."""
    names, shared = defaultdict(dict), set()
    terms = {c.get("code"): c.get("terms") or [] for c in _json(Path(site) / "committees.json") or []
             if isinstance(c, dict)}
    every = sorted({t for ts in terms.values() for t in ts})
    for f in sorted((Path(site) / "committee").glob("*.json")):
        d = _json(f)
        if not isinstance(d, dict) or d.get("chamber") not in WORD or not d.get("name"):
            continue
        ch, code, name = d["chamber"], str(d.get("code") or f.stem), d["name"]
        bills, kinds, met = defaultdict(list), defaultdict(set), set()
        for s in d.get("sessions") or []:
            if not s.get("ahead"):
                met.add(s.get("date"))
            for it in s.get("items") or []:
                v = it.get("video_id")
                if v:
                    if it.get("bill") and it["bill"] not in bills[v]:
                        bills[v].append(it["bill"])
                    kinds[v].add((it.get("kind") or "").strip().lower())
        G.who[code] = {"key": code, "name": f"{WORD[ch]} {name}", "chamber": ch, "path": f"/committee/{code}",
                       "former": bool(d.get("archived")), "met": met, "how": "c"}
        for r in d.get("recordings") or []:
            G.add(r["id"], date=r["date"], term=r["term"], began=r.get("began", ""), seconds=r.get("seconds", 0),
                  who=code, listed=True, bills=bills.get(r["id"], []), kinds=kinds.get(r["id"], ()),
                  label=r.get("label", ""))
        # Its name as a title writes it, and without a bracket at its end ("(DCYF)").
        forms = {tuple(words_of(name)), tuple(words_of(re.sub(r"\s*\([^)]*\)\s*$", "", name)))} - {()}
        own = set(terms.get(code) or ()) | {r["term"] for r in d.get("recordings") or []}
        last = max(own, default="") if d.get("archived") else "9"
        for term in own | {t for t in every if own and min(own) <= t <= last}:
            for w in forms:
                if names[(ch, term)].setdefault(w, code) != code:
                    shared.add(((ch, term), w))
    for at, w in shared:
        names[at].pop(w, None)
    return names


def study(site, G, facts):
    """Every study and statutory committee's recordings, from its page, and the
    titles that are theirs: {a title's words: key}, each of one committee."""
    titles, shared = {}, set()

    def title(words, key):
        w = tuple(words)
        if w and titles.setdefault(w, key) != key:
            shared.add(w)
    for f in sorted((Path(site) / "committee").glob("ss*.html")):
        text = f.read_text(encoding="utf-8")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        if not h1:
            continue
        key, name = f.stem, _text(h1.group(1))
        G.who[key] = {"key": key, "name": name, "chamber": "J", "path": f"/committee/{key}", "former": False,
                      "met": set(re.findall(r'id="day-(\d{4}-\d\d-\d\d)"', text)), "how": "s"}
        title(words_of(name), key)
        m = re.search(r'id="gr-videos">(.*?)</script>', text, re.S)
        for r in (json.loads(m.group(1)).get("rows") or []) if m else []:
            G.add(r["id"], date=r["date"], term=proceedings.term_on(r["date"]), began=r.get("began", ""),
                  seconds=r.get("seconds", 0), who=key, listed=True, bills=[], kinds=())
            title(words_of(bare_title((facts.get(r["id"]) or {}).get("title"))), key)
    for w in shared:
        titles.pop(w)
    return titles


def sessions(site, G, table):
    """Each chamber's session days, from its term files. The bills a day's row
    names are those the table ties to its recording, not every bill of the day."""
    for ch, (name, slug) in SESSION.items():
        met = set()
        for f in sorted((Path(site) / "session" / ch).glob("*.json")):
            d = _json(f)
            if not TERM.fullmatch(f.stem) or not isinstance(d, dict):
                continue
            for day in d.get("days") or []:
                met.add(day["date"])
                recs = day.get("recordings") or [{"id": v} for v in day.get("videos") or []]
                for r in recs:
                    G.add(r["id"], date=day["date"], term=f.stem, began=r.get("began", ""),
                          seconds=r.get("seconds", 0), who=f"session-{ch}", listed=True,
                          bills=table.get(r["id"], {}).get("bills", []), kinds=())
        G.who[f"session-{ch}"] = {"key": f"session-{ch}", "name": name, "chamber": ch, "path": f"/session/{slug}",
                                  "former": False, "met": met, "how": "d"}


def tied(rows):
    """{recording: {"bills", "kinds", "term", "conference"}} of the table's rows
    that name one."""
    out = {}
    for r in rows:
        v = r.get("video_id")
        if not v:
            continue
        t = out.setdefault(v, {"bills": [], "kinds": set(), "term": r["term"], "conference": False})
        if r["bill"] and r["bill"] not in t["bills"]:
            t["bills"].append(r["bill"])
        t["kinds"].add(r["kind"])
        t["conference"] |= r["kind"] == "committee of conference"
    return out


def gather(site, rows=None, facts=None):
    """(Gathered, how many of each): every recording, from the pages' lists and
    then, for those no page lists, from the index of the two channels."""
    facts = proceedings.video_facts() if facts is None else facts
    table = tied(proceedings.load() if rows is None else rows)
    G = Gathered()
    names, titles = committees(site, G), study(site, G, facts)
    sessions(site, G, table)
    G.who["conference"] = {"key": "conference", "name": CONFERENCE, "chamber": "J", "path": "", "former": False,
                           "met": set(), "how": ""}
    n = {"listed": len(G.rows), "titled": 0, "placed": 0, "to come": 0, "no meeting": 0}
    for vid, f in sorted(facts.items()):
        if vid in G.rows:
            continue
        if not f.get("streamed"):
            n["to come"] += 1
            continue
        t, title = table.get(vid), f.get("title") or ""
        date = f.get("date") or title_day(title)
        if not date and not t:
            n["no meeting"] += 1
            continue
        term = t["term"] if t and not date else proceedings.term_on(date)
        said = bare_title(title) or title
        ch, w = chamber_said(words_of(said))
        on = f.get("chamber") or ""
        if re.search(LG.SESSION_TITLE.get(on, r"(?!)"), LG.stem(title)):
            who = f"session-{on}"
        elif (t and t["conference"]) or re.match(r"committees? of conference\b", said, re.I):
            who = "conference"
        else:
            who = titles.get(tuple(words_of(said))) or named_by(w, titles) \
                or (named_by(w, names.get((on, term), {})) if ch in ("", on) else None) or ""
        n["titled"] += 1
        n["placed"] += bool(who)
        kinds = {k for k in (t["kinds"] if t else ()) if k in KINDS}
        G.add(vid, date=date, term=term, began=f.get("began", ""), seconds=f.get("seconds", 0), who=who,
              listed=False, bills=t["bills"] if t else [], kinds=kinds, title=said, said=ch)
    return G, n


# ---- the files ---------------------------------------------------------------------
def bill_key(b):
    m = re.match(r"([A-Z]+)(\d+)", b)
    return (m.group(1), int(m.group(2))) if m else (b, 0)


def packed(G, years):
    """{term: the file's content}, the newest recording of each first.

    A row: [id, day, began, seconds, who, kinds, bills, flags, words, years].
    who is its committee's place in the file's `who`, or -1; kinds, places in
    `kinds`; bills, "HB1 HB2". flags adds 1 where the committee's page plays
    it, 2 where the site has a page of the meeting that day, and 4 or 8 where
    the title itself names the House or the Senate and no committee is known.
    words is a listed recording's label ("Division II"), or an unlisted one's
    title. years is each bill's own, for its page's address, on an unlisted
    recording. What is empty at a row's end is left off."""
    out = {}
    for term in sorted({r["term"] for r in G.rows.values()}, reverse=True):
        rows = sorted((r for r in G.rows.values() if r["term"] == term),
                      key=lambda r: (r["date"], r["began"] or "", r["id"]), reverse=True)
        keys = sorted({r["who"] for r in rows if r["who"]}, key=lambda k: G.who[k]["name"].lower())
        at = {k: i for i, k in enumerate(keys)}
        recs = []
        for r in rows:
            w = G.who.get(r["who"]) or {}
            flags = (1 if r["listed"] else 0) | (2 if r["date"] in w.get("met", ()) else 0)
            if not r["who"]:
                flags |= {"H": 4, "S": 8}.get(r["said"], 0)
            bills = sorted(r["bills"], key=bill_key)
            by = years.get(term) or {}
            row = [r["id"], r["date"], r["began"] or "", r["seconds"] or 0, at.get(r["who"], -1),
                   sorted(KINDS.index(k) for k in r["kinds"] if k in KINDS), " ".join(bills), flags,
                   (r.get("label") if r["listed"] else r.get("title")) or "",
                   [by.get(b, 0) for b in bills] if not r["listed"] and bills else 0]
            row[5] = row[5] or 0
            while row and not row[-1]:
                row.pop()
            recs.append(row)
        out[term] = {"term": term, "kinds": list(KINDS),
                     "who": [[G.who[k]["key"], G.who[k]["name"], G.who[k]["chamber"], G.who[k]["how"],
                              G.who[k]["path"]] for k in keys],
                     "recordings": recs}
    return out


def bill_years(site, terms):
    """{term: {bill: the year its page is under}}, from the search's own index."""
    out = {}
    for t in terms:
        out[t] = {str(b["id"]).upper(): b["year"] for b in _json(Path(site) / "idx" / f"{t}.json") or []
                  if isinstance(b, dict) and b.get("id") and b.get("year")}
    return out


def index_of(files):
    """What the page is told before it reads a file: each term's address, how
    many recordings it holds and the days they run from and to."""
    out = []
    for term, f in files.items():
        days = [r[1] for r in f["recordings"] if r[1]]
        out.append([term, len(f["recordings"]), min(days, default=""), max(days, default="")])
    return out


# ---- the section ---------------------------------------------------------------------
def groups(G):
    """[(heading, key's chamber, [(key, name, how many)])] for the Committee
    choice and the list without script: only those with a recording."""
    n = defaultdict(int)
    for r in G.rows.values():
        n[r["who"]] += 1
    def pick(test):
        return sorted(((k, w["name"], n[k]) for k, w in G.who.items() if n.get(k) and test(k, w)),
                      key=lambda x: x[1].lower())
    out = [("Session days", "HS", pick(lambda k, w: w["how"] == "d"))]
    for ch, word in WORD.items():
        out.append((f"{word} committees", ch, pick(lambda k, w: w["how"] == "c" and w["chamber"] == ch and not w["former"])))
    out.append(("Joint and study committees", "J", pick(lambda k, w: w["chamber"] == "J")))
    for ch, word in WORD.items():
        out.append((f"Former {word} committees", ch, pick(lambda k, w: w["how"] == "c" and w["chamber"] == ch and w["former"])))
    return [g for g in out if g[2]]


def section(G, files):
    """The section's HTML. Every control is live-past.js's and hidden until it
    runs; without it, each committee's own list of recordings is linked."""
    E = S.E
    gs = groups(G)
    chamber_of = {k: w["chamber"] for k, w in G.who.items()}
    options = "".join(
        f'<optgroup label="{E(h)}" data-ch="{ch}">'
        + "".join(f'<option value="{E(k)}" data-ch="{chamber_of[k]}">{E(name)}</option>' for k, name, _n in rows)
        + "</optgroup>" for h, ch, rows in gs)
    links = "".join(
        f"<h3>{E(h)}</h3><ul>" + "".join(
            f'<li><a href="{E(G.who[k]["path"])}/videos">{E(name)}</a></li>' if G.who[k]["path"]
            else "" for k, name, _n in rows) + "</ul>"
        for h, _ch, rows in gs if any(G.who[k]["path"] for k, _n, _c in rows))
    index = json.dumps({"terms": index_of(files)}, separators=(",", ":"))
    return (
        '<section class="lvp" id="live-now-past" aria-labelledby="live-now-past-h">'
        f'<h2 id="live-now-past-h">{i18n.say("en", "live.past_h", "Past recordings")}</h2>'
        '<form class="lvp-form" id="lvp-form" action="/live" role="search" '
        f'aria-label="{i18n.say("en", "live.past_search", "Search past recordings")}" hidden>'
        f'<label for="lvp-q" class="sr">{i18n.say("en", "live.past_q", "Committee name or bill number")}</label>'
        '<div class="qbox"><input id="lvp-q" name="q" type="search" spellcheck="false" autocomplete="off" '
        f'placeholder="{i18n.say("en", "live.past_q", "Committee name or bill number")}">'
        f'<button id="lvp-go" type="submit" title="{i18n.say("en", "live.past_go", "Search")}" '
        f'aria-label="{i18n.say("en", "live.past_go", "Search")}">&#8629;</button></div>'
        f'<div class="lvp-by"><div class="cdf"><label for="lvp-body">{i18n.say("en", "live.past_chamber", "Chamber")}</label>'
        f'<select id="lvp-body" name="body"><option value="">{i18n.say("en", "live.past_any", "Any")}</option>'
        '<option value="H">House</option><option value="S">Senate</option>'
        f'<option value="J">{i18n.say("en", "live.past_joint", "Joint and study")}</option></select></div>'
        f'<div class="cdf"><label for="lvp-committee">{i18n.say("en", "live.past_committee", "Committee")}</label>'
        f'<select id="lvp-committee" name="committee"><option value="">{i18n.say("en", "live.past_any", "Any")}</option>'
        f"{options}</select></div>"
        f'<div class="cdf"><label for="lvp-from">{i18n.say("en", "live.past_from", "From")}</label>'
        '<input type="date" id="lvp-from" name="from"></div>'
        f'<div class="cdf"><label for="lvp-to">{i18n.say("en", "live.past_to", "To")}</label>'
        '<input type="date" id="lvp-to" name="to"></div></div></form>'
        '<div class="lvp-said"><p id="lvp-count" role="status" aria-live="polite" tabindex="-1"></p>'
        '<button type="button" class="link" id="lvp-back" hidden></button>'
        f'<button type="button" class="link" id="lvp-clear" hidden>{i18n.say("en", "live.past_clear", "Clear")}</button></div>'
        '<ol id="lvp-list" class="lvp-list"></ol><p id="lvp-more" class="lvp-more"></p>'
        f'<noscript><div class="lvp-all"><p>Searching needs this page\'s script. Each committee\'s recordings are on '
        f"its own page.</p>{links}</div></noscript>"
        f'<script type="application/json" id="lvp-index">{index}</script>'
        f'<script src="{SCRIPT}" defer></script></section>')


def write(site, rows=None, facts=None):
    """Writes the term files and gives the section, or "" on a site with no
    recording at all. Takes out a term's file this run did not write."""
    site = Path(site)
    G, n = gather(site, rows, facts)
    folder = site / FOLDER
    files = packed(G, bill_years(site, {r["term"] for r in G.rows.values() if not r["listed"] and r["bills"]}))
    if not files:
        return ""
    folder.mkdir(parents=True, exist_ok=True)
    for term, f in files.items():
        (folder / f"{term}.json").write_text(json.dumps(f, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for f in folder.glob("*.json"):
        if f.stem not in files:
            f.unlink()
    print(f"live: {len(G.rows):,} past recordings in {len(files)} term files: {n['listed']:,} a page lists, "
          f"{n['titled']:,} by the channel's title ({n['placed']:,} of them a committee's by it); left out, "
          f"{n['to come']} still to come and {n['no meeting']} with no day that no bill names")
    return section(G, files)
