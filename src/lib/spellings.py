#!/usr/bin/env python3
# GRANITE_VERSION: 2026-10-10.2
"""
A member's name as the record misspells it, and the name it means.

The person, 10 October 2026: "Rep. Poloszaj" on HB 1689's session day is
Representative Tom Ploszaj, misspelled in the General Court's own record.
No matcher could link it -- there is no Poloszaj -- and none should guess:
a name one letter from a member's is often another member's. So the
spelling is a person's correction, in the "spellings" section of
corrections/member_corrections.json, keyed "H|Poloszaj" (the chamber, then
the name as the record writes it) with "means" the surname as the roster
spells it:

    "spellings": {
      "H|Poloszaj": {"means": "Ploszaj", "seen": "...", "why": "..."}
    }

The page keeps the record's words; only the name looked up changes, and it
is then matched by every rule an ordinary name is (one member of the
chamber, serving that term). This module only reads that file.

AND A NAME A MEMBER NO LONGER GOES BY (renamed, 22 December 2026). Where the
owner confirmed two numbers as one person (same_person) and gave the earlier
one the name the person has now (members), the record of the time still
prints the other. It is looked up as theirs, and the page writes the name
they have. The name it was is read from the generated former_members.json,
which git does not hold: no tracked file, no published file and no log line
is to print it.
"""

import json
import re
from pathlib import Path

import _paths

PATH = _paths.ROOT / "corrections" / "member_corrections.json"
FORMER = Path("former_members.json")


def spoken(name):
    """"Last, First" as it is said: "First Last"."""
    last, comma, first = (name or "").partition(",")
    return f"{first.strip()} {last.strip()}".strip() if comma else (name or "").strip()


def _read(path):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def renamed(path=None, former=None):
    """[{"id", "chamber", "was", "now", "row"}]: each number of a pair the owner confirmed
    whose name they put right, with the name the generated file (`former`) gives it, as
    "Last, First", and that file's row. A name put right on anybody else is not here: that
    one was another person's."""
    doc, rows = _read(path or PATH), _read(former or FORMER)
    fixed, out = doc.get("members") or {}, []
    for e in doc.get("same_person") or []:
        if not isinstance(e, dict) or not re.match(r"\d{4}-\d{2}-\d{2}", str(e.get("confirmed") or "")):
            continue
        for slot, ch in (("house", "H"), ("house_later", "H"), ("senate", "S")):
            mid = str(e.get(slot) or "")
            fix, row = fixed.get(mid), rows.get(mid)
            now = (fix.get("name") or "") if isinstance(fix, dict) else ""
            was = (row.get("name") or "") if isinstance(row, dict) else ""
            if now and was and spoken(was).lower() != spoken(now).lower():
                out.append({"id": mid, "chamber": ch, "was": was, "now": now, "row": row})
    return out


def load(path=None, former=None):
    """{(chamber, name lower): means} from the file's "spellings" section, and
    the names of `renamed` with it; {} where there is none."""
    doc = _read(path or PATH)
    out = {(r["chamber"], spoken(r["was"]).lower()): spoken(r["now"])
           for r in renamed(path, former)}
    for key, v in ((doc or {}).get("spellings") or {}).items():
        if key.startswith("_") or "|" not in key or not isinstance(v, dict):
            continue
        ch, said = key.split("|", 1)
        means = str(v.get("means") or "").strip()
        if means and said.strip():
            out[(ch.strip().upper()[:1], said.strip().lower())] = means
    return out


def respell(body, name, table):
    """`name` with a misspelled word the table names put right, for looking
    the member up: "Poloszaj" -> "Ploszaj", "Tom Poloszaj" -> "Tom Ploszaj".
    Whole words only, and the whole name first."""
    if not table or not name:
        return name
    ch = (body or "").strip().upper()[:1]
    whole = table.get((ch, name.strip().lower()))
    if whole:
        return whole
    return re.sub(r"[\w'’-]+", lambda m: table.get((ch, m.group(0).lower()), m.group(0)), name)
