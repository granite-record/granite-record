#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-26.1
"""
One search of cards with the bill search's filters, for the pages that are lists.

    import card_search as CS
    CS.controls("elections", action="/elections/", hint=..., toggle=..., data=..., noscript=...)
    CS.styled(html)          # the page with card-search.css and card-search.js
    CS.ship(site)            # copies both beside the site's files

THE BILL SEARCH'S STYLE ON EVERY SEARCH (the owner, 25 December 2026: "I think
the bill filter style is what we should generally go with for the sites search
functions in terms of filtering, other than the general search"). Two pages use
it: Elections (elections_search.py: a card a race) and All Members
(build_member_search.py: a card a person). What differs between them is one
description in src/pages/card-search.js (CS.elections, CS.members): the filters,
the orders and how a card is drawn. Everything a reader works is the same code.

THE MARKUP IS THE BILL SEARCH'S, in its classes, laid out as the Votes page is
(.vtop, .vlay): the picker beside the box and its Return key, the Sort with the
count beside it, the filters' column beside the list, and the Filter button that
opens it on a narrow screen. The groups and their boxes are drawn by the bill
search's own functions (fgroupFrame, fcheck, app.js), which this script calls.

EVERY FILTER IS IN THE ADDRESS, so a link reproduces what is on the screen; and
without scripts none of it shows (app.css, html:not(.js)): the page's own links
say where the same record is.

Asks nobody anything.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import shutil

import components as C
import strip_js as SJ

E = C.esc
SCRIPT, STYLE = "card-search.js", "card-search.css"


def controls(kind, *, action, hint, toggle, data, label, picker, noscript):
    """The search's own markup: `kind` names the page's description in card-search.js, `data` the
    file its rows are in, `label` what is searched, for a screen reader, `picker` what the select
    beside the box picks ("Election"), `action` the page's own address, `hint` the box's placeholder and `toggle` the Filter
    button's words. card-search.js fills the picker, the orders, the filters and the list."""
    return (
        f'<div class="cs" id="cs" data-kind="{E(kind)}" data-file="{E(data)}">'
        f'<div class="vtop" id="csctl" role="search" aria-label="{E(label)}">'
        f'<form class="qline" id="csform" action="{E(action)}"><label for="csyear" class="sr">{E(picker)}</label>'
        f'<select id="csyear"></select><label for="csq" class="sr">{E(label)}</label>'
        f'<div class="qbox"><input id="csq" name="q" type="search" spellcheck="false" autocomplete="off" disabled '
        f'placeholder="{E(hint)}"><button id="csgo" type="submit" disabled title="Search" '
        'aria-label="Search">&#8629;</button></div></form>'
        '<div class="qhint"><label for="cssort" class="sr">Sort order</label><select id="cssort"></select>'
        '<span id="cscount" role="status" aria-live="polite" aria-atomic="true">Loading&hellip;</span></div></div>'
        '<div class="vlay" id="cslay">'
        '<button class="ftoggle" id="cstoggle" type="button" aria-expanded="false" aria-controls="csfacets">'
        f'<span>{E(toggle)}</span><span class="badge" hidden></span><span class="chev">&#9656;</span></button>'
        '<aside class="facets" id="csfacets" aria-label="Filters"></aside>'
        '<div class="vmain"><div id="csbar"></div><div id="cslist"></div></div></div>'
        f'<noscript><p class="note">{noscript}</p></noscript></div>')


def styled(html):
    """The page with this search's stylesheet after the site's own and its script after app.js."""
    assert html.count("</head>") == 1 and html.count("</body>") == 1, "a page with one head and one body"
    html = html.replace("</head>", f'<link rel="stylesheet" href="/{STYLE}">\n</head>', 1)
    return html.replace("</body>", f'<script src="/{SCRIPT}" defer></script>\n</body>', 1)


def ship(site):
    """Both files beside the site's: the script without its comments (strip_js), as every script is."""
    site = Path(site)
    text = _paths.locate(f"src/pages/{SCRIPT}").read_text(encoding="utf-8")
    (site / SCRIPT).write_text(SJ.published(SCRIPT, text), encoding="utf-8", newline="\n")
    shutil.copyfile(_paths.locate(f"src/pages/{STYLE}"), site / STYLE)
