#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-23.1
"""
The House's rules and the Senate's, each a tab of the Laws page.

    import rules_tab as RT
    RT.tabs(CR.load(), con, cites)    # [(panel id, tab's name, the panel's HTML)]

Asks nobody and reads nothing: build_rsa.py hands it collected/chamber_rules.json
(parse_chamber_rules.load()), the Constitution, and a function that finds the
statutes a passage cites.

THE OWNER'S ASK, 23 December 2026: "can you add the house and senate rules to
the laws page as tabs alongside the constitution and statutes?" So the tabs are
Statutes (RSA), Constitution, House Rules, Senate Rules.

EACH TAB IS LAID OUT AS THE CONSTITUTION'S IS (constitution_tab.py), with the
statute pages' own parts: the rules in a sidebar, each a section with its own
anchor (/laws#house-rule-31, /laws#senate-rule-3-17) and a link to itself,
under its part's heading. What the rules have and an article has not is an
item with a mark, "(a)", drawn hanging from it, and a table.

THE TEXT IS THE CHAMBER'S OWN, whole and as printed, slips and all. The words
that are this site's are the lead over it, and they say only what the document
prints of itself: whose rules, which years, which day. WHERE THE YEARS ARE NOT
THE SITTING HOUSE'S OR SENATE'S, THE LEAD SAYS SO FIRST: the House's document
on 23 December 2026 is the 2025-2026 House's, three weeks after the next one
took office.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import html
import re

import build_date
import components as C
import parse_chamber_rules as CR
import parse_constitution as PC
import proceedings

E = html.escape
PATH = "/laws"
# The panel's id, which is its address (/laws#house-rules), its chamber in
# chamber_rules.json, and the tab's name.
TABS = (("house-rules", "house", "House Rules"), ("senate-rules", "senate", "Senate Rules"))
# What a chamber's rules cover, from the headings of its own document.
COVERS = {
    "house": "the Speaker's duties, debate and voting, what each committee does, how a bill moves, "
             "the deadlines, and how committees meet",
    "senate": "the Senate President's duties, debate and voting, how a bill moves, what the committees do, "
              "and the deadlines",
}
FULL = {"house": "House of Representatives", "senate": "Senate"}
# A table the document prints where nothing in the rule over it speaks of it.
PRINTED_HERE = {"senate-rule-2-3": "The Senate&rsquo;s document prints this table here, after Rule 2-3. "
                                   f'The rest of the motions are in <a href="{PATH}#senate-table-1">Table I</a>.'}


def dashed(years):
    return years.replace("-", "\u2013")


def sitting(day=None):
    """The two years of the General Court sitting on `day`: "2027-2028" from
    Organization Day of 2026, the first Wednesday of December."""
    day = day or build_date.today()
    first = day.year if day.year % 2 else day.year - 1
    seated = proceedings.organization_day(day.year)
    if seated and day >= seated:
        first = day.year + 1
    return f"{first}-{first + 1}"


# ----------------------------------------------------------------- the links --
RULE_CITE = re.compile(r"\b(?:(House|Senate) )?Rules? (\d{1,3}(?:-\d{1,2})?)\b")
CON_CITE = re.compile(r"\b(?:Part|Pt\.) (First|Second|II|I|2|1),? (?:Article|Art\.) (\d{1,3}(?:-[a-z])?)\b")
_PART = {"first": 1, "i": 1, "1": 1, "second": 2, "ii": 2, "2": 2}


class Links:
    """What a passage of a chamber's rules cites, each a link: another rule, an
    article of the Constitution, a section of a statute. Only what this site
    holds is linked, and the words stay as printed."""

    def __init__(self, rules, con=None, statutes=None):
        self.rules = {c: {r["key"]: r["anchor"] for _, _, r in CR.rules(rec)} for c, rec in rules.items()}
        self.articles = {(p, a["key"]) for p, a in PC.articles(con)} if con else set()
        self.statutes = statutes or (lambda text: [])

    def html(self, text, chamber, own=""):
        found = [(st, en, to) for st, en, to in self.statutes(text)]
        for m in RULE_CITE.finditer(text):
            to = self.rules.get((m.group(1) or chamber).lower(), {}).get(m.group(2))
            if to and to != own:
                found.append((m.start(), m.end(), f"{PATH}#{to}"))
        for m in CON_CITE.finditer(text):
            p, key = _PART[m.group(1).lower()], m.group(2)
            if (p, key) in self.articles:
                found.append((m.start(), m.end(), PC.href(p, key)))
        out, pos = [], 0
        for st, en, to in sorted(found):
            if st < pos:
                continue
            out += [E(text[pos:st]), f'<a href="{E(to)}">{E(text[st:en])}</a>']
            pos = en
        return "".join(out) + E(text[pos:])


# ------------------------------------------------------------------ a rule --
def name(rule):
    """ "Rule 31", "Table I"; "" for the House's Definitions, which has no number."""
    k = rule["key"]
    return f"Rule {k}" if k[0].isdigit() else "" if k == "Definitions" else k


def _table(b, said):
    """A table with its roles written out: on a phone its rows are drawn as
    blocks (app.css), and a browser drops a table's own roles when they are."""
    cell = lambda c: "<br>".join(said(x) for x in c) if isinstance(c, list) else said(c)
    empty = lambda c: "" if c else ' class="rl-none"'
    head = "".join(f'<th role="columnheader" scope="col">{E(h)}</th>' for h in b["head"])
    rows = "".join('<tr role="row">' + "".join(
        (f'<th role="rowheader" scope="row">{cell(c)}</th>' if i == 0 else
         f'<td role="cell"{empty(c)} data-h="{E(b["head"][i])}">{cell(c)}</td>')
        for i, c in enumerate(row)) + "</tr>" for row in b["rows"])
    return (f'<table class="rl-t rl-t{len(b["head"])}" role="table"><caption>{E(b["caption"])}</caption>'
            f'<thead role="rowgroup"><tr role="row">{head}</tr></thead>'
            f'<tbody role="rowgroup">{rows}</tbody></table>')


def _rule(chamber, rule, level, links):
    """One rule as a statute section is drawn: its number linking to itself,
    its title, and its text a paragraph, an item or a table at a time."""
    said = lambda t: links.html(t, chamber, rule["anchor"])
    body = []
    for b in rule["blocks"]:
        if "rows" in b:
            body.append(_table(b, said))
        elif b.get("mark"):
            body.append(f'<p class="rl-i rl-{min(b.get("level", 1), 3)}"><span class="rl-m">{E(b["mark"])}</span> '
                        f'{said(b["text"])}</p>')
        else:
            body.append(f"<p>{said(b['text'])}</p>")
    n = name(rule)
    here = f'{PATH}#{rule["anchor"]}'
    title = E(rule["title"])
    # Definitions has no number, so its title is the link to itself.
    head = f'<a href="{E(here)}">{E(n)}</a> {title}' if n else f'<a href="{E(here)}">{title}</a>'
    note = PRINTED_HERE.get(rule["anchor"])
    return (f'<section class="rs-sec rl-rule" id="{E(rule["anchor"])}"><h{level} class="rs-h">{head}</h{level}>'
            f'<div class="rs-text" translate="no">{"".join(body)}</div>'
            + (f'<p class="rs-note">{note}</p>' if note else "") + "</section>")


# ----------------------------------------------------------------- the panel --
def _toc(rec):
    """The sidebar's list: each part and division a line of its own, then its rules."""
    items = []
    for part in rec["parts"]:
        items.append(f'<li class="cn-tg">{E(part["name"])}</li>')
        for d in part["divisions"]:
            if d["name"]:
                items.append(f'<li class="cn-td">{E(d["name"])}</li>')
            for r in d["rules"]:
                n = name(r)
                items.append(f'<li><a href="{E(PATH)}#{E(r["anchor"])}">' + (f"<b>{E(n)}</b> " if n else "")
                             + f'{E(r["title"])}</a></li>')
    who = rec["chamber"]
    return (f'<nav class="rs-side" aria-label="Rules of the {who}"><details class="rs-sidebox" open>'
            f'<summary><span class="rs-sumw">{who} Rules: {len(CR.numbered(rec))} rules</span>'
            f'<span class="rs-now" aria-hidden="true"></span></summary>'
            f'<ol>{"".join(items)}</ol></details></nav>')


def lead(chamber, rec, today=None):
    """Whose rules these are and of which years, said before anything else
    where they are not the sitting chamber's; then where the text is from."""
    who, years, now = rec["chamber"], rec["years"], sitting(today)
    if years < now:
        first = (f"<b>These are the {E(dashed(years))} {who}&rsquo;s rules.</b> The {E(dashed(now))} "
                 f"{who}&rsquo;s own rules are not on this page yet. These cover {E(COVERS[chamber])}.")
    else:
        first = (f"The rules the New Hampshire {FULL[chamber]} runs by in {E(dashed(years))}: "
                 f"{E(COVERS[chamber])}.")
    title = rec["title"] if not rec["title"].isupper() else CR.cased(rec["title"])
    # "As of December 17, 2025" as the House prints it; the Senate prints 12/02/2026.
    dated = (rec["dated"][0].lower() + rec["dated"][1:] if rec["dated"][:1].isalpha()
             else f'dated {C.date_words(rec["as_of"], "full")}')
    return (f'<p class="l-lead cn-lead">{first}</p>'
            f'<p class="cn-src">The full text, from the {who}&rsquo;s own document, '
            f'<a href="{E(rec["address"])}" rel="noopener">{E(title)} (PDF)</a>, {E(dated)}. '
            f'Copied on {E(C.date_words(rec["saved"], "full"))}.</p>')


def panel(chamber, rec, links, today=None):
    """A chamber's tab: the lead, then the sidebar and the rules, each part
    under its heading and each division under its own."""
    body = []
    for part in rec["parts"]:
        body.append(f'<h3 class="cn-part" id="{E(part["slug"])}">{E(part["name"])}</h3>')
        for d in part["divisions"]:
            if d["name"]:
                body.append(f'<h4 class="rs-sub" id="{E(d["slug"])}">{E(d["name"])}</h4>')
            body += [_rule(chamber, r, 5 if d["name"] else 4, links) for r in d["rules"]]
    return (lead(chamber, rec, today) + f'<div class="rs-chap cn-chap">{_toc(rec)}'
            f'<div class="rs-art">{"".join(body)}</div></div>')


def tabs(rules, con=None, statutes=None, today=None):
    """[(panel id, name, HTML)] for each chamber the file holds; [] without it."""
    have = {c: rules[c] for _, c, _ in TABS if (rules or {}).get(c)}
    links = Links(have, con, statutes)
    return [(pid, words, panel(c, have[c], links, today)) for pid, c, words in TABS if c in have]
