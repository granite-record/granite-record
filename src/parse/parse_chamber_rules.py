#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-23.1
"""
The rules of the House and of the Senate, read into collected/chamber_rules.json
from the PDF each chamber publishes.

    python3 src/parse/parse_chamber_rules.py           # collected/chamber_rules.json
    python3 src/parse/parse_chamber_rules.py --check   # compare again; write nothing

    import parse_chamber_rules as CR
    CR.load()                      # the file, or None where there is none
    CR.rules(CR.load()["house"])   # [(part, division, rule)] in the document's order

WHAT IT READS. records/sources/chamber_rules/: the two PDFs as the person saved
them, and INDEX.json, which says where each came from, the day it was saved and
its sha256. The addresses are kept there and not here, because this asks nobody.
Both chambers' rules are read whole; Mason's Manual, which the House's name as
their guide where they are silent, is only ever cited.

WHAT IT WRITES, a chamber at a time: what the document prints of its own title
and dates, its parts, their divisions and their rules in order, and each rule's
number, title and text in blocks -- a paragraph, an item with its mark ("(a)")
and how deep it stands, or a table. The text is as printed, slips and all.

THE SHAPE OF EACH DOCUMENT, read on 23 December 2026 before this was written:

  House. A list of contents, then rules 1 to 66 and 100 to 111 under headings
  in bold capitals, centred. A rule starts at the first indent with its number
  and its title UNDERLINED, which is how the title's end is known: titles hold
  colons, semicolons and full stops. Rule 66 is the deadlines, a day and what
  is due on it in two columns. After Rule 111, Definitions, which has no
  number.

  Senate. A list of contents, then rules numbered by part ("3-17") under "PART
  THREE", the part's name, and a division in small capitals. A rule starts at
  the margin in bold, its number and title, then " - " and its text. Table I,
  the motions, stands on two pages of its own between rules 2-15 and 2-16, and
  a small table of one motion between 2-3 and 2-4. A page's number is at its
  foot.

NOTHING IS LOST, AND THAT IS CHECKED (`words_differ`): the words of the parsed
rules are counted against the words of the PDF as a second reader, PDFium, gives
them -- not pdfplumber, which this reads with -- and each block is looked for in
that text as one unbroken run; one word more, fewer or out of place stops the
write. So does a rule number the document's own list of contents
names and the text does not hold, or the other way round, or one out of order.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import collections
import datetime
import hashlib
import json
import re

import slugs

SOURCES = _paths.ROOT / "records" / "sources" / "chamber_rules"
OUT = _paths.ROOT / "collected" / "chamber_rules.json"
CHAMBERS = ("house", "senate")

# A mark at the head of an item: "(a)", "(3)", "11.".
MARK = re.compile(r"^(\([a-z]\)|\(\d{1,2}\)|\d{1,2}\.)\s+(?=\S)")
HOUSE_RULE = re.compile(r"^(\d{1,3})\.\s")
SENATE_RULE = re.compile(r"^(\d-\d{1,2})\s+(.*)$")
PART = re.compile(r"^PART (ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|TEN)$")
PART_NO = {w: i + 1 for i, w in enumerate("ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN".split())}
DAY = re.compile(r"^((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day, [A-Z][a-z]+ \d{1,2}, \d{4})(?:\s+(.*))?$")
SMALL = frozenset("a an and as at by for from in of on or the to with".split())
WORD = re.compile(r"[^\W_]+")


def cased(printed):
    """A heading printed in capitals, as the site writes a heading:
    "COMMITTEES AND THEIR DUTIES" -> "Committees and Their Duties"."""
    out = []
    for i, w in enumerate(printed.lower().split()):
        out.append(w if i and w in SMALL else re.sub(r"[a-z]", lambda m: m.group(0).upper(), w, count=1))
    return re.sub(r"(?<=[a-z])-([a-z])", lambda m: "-" + m.group(1).upper(), " ".join(out))


# ---------------------------------------------------------------- the lines --
def _lines(page):
    """The page's lines, top to bottom: {"text", "x0", "x1", "y", "bold", "under"}.

    A line's text is its own characters in order, with a space where the page
    leaves a gap no character fills (a tab). "under" is how many of its
    characters, from the first, are underlined, a mark or a number before them
    set aside."""
    bars = [r for r in page.rects if r["bottom"] - r["top"] < 1.2 and r["x1"] - r["x0"] > 3]
    # A raised letter ("1st-year") stands above its line's own foot: it joins
    # the line it is printed in once the lines of full-sized letters are known.
    usual = collections.Counter(round(c["size"]) for c in page.chars).most_common(1)[0][0] if page.chars else 0
    rows, raised = [], []
    for c in sorted(page.chars, key=lambda c: (c["bottom"], c["x0"])):
        if c["size"] < usual * 0.72:
            raised.append(c)
            continue
        for row in reversed(rows[-6:]):
            if abs(row[0]["bottom"] - c["bottom"]) < 3:
                row.append(c)
                break
        else:
            rows.append([c])
    for c in raised:
        near = [r for r in rows if r[0]["top"] - 3 <= c["bottom"] <= r[0]["bottom"] + 1]
        if near:
            min(near, key=lambda r: abs(r[0]["bottom"] - c["bottom"])).append(c)
        else:
            rows.append([c])
    out = []
    for row in rows:
        foot = row[0]["bottom"]
        row.sort(key=lambda c: c["x0"])
        text, flags, last = "", [], None
        for c in row:
            ch = " " if c["text"].isspace() else c["text"]
            if text and c["x0"] - last > 2.0 and ch != " " and not text.endswith(" "):
                text += " "
                flags.append(False)
            if ch == " " and (not text or text.endswith(" ")):
                last = c["x1"] if last is None else max(last, c["x1"])
                continue
            mid = (c["x0"] + c["x1"]) / 2
            on = any(b["x0"] - 1 <= mid <= b["x1"] + 1 and -1.5 <= b["top"] - foot <= 1.5 for b in bars)
            text += ch
            flags += [on] * len(ch)
            last = c["x1"]
        if not text.strip():
            continue
        solid = [c for c in row if not c["text"].isspace()]
        out.append({"text": text.rstrip(), "flags": flags[:len(text.rstrip())], "x0": solid[0]["x0"],
                    "x1": solid[-1]["x1"], "y": foot, "bold": "Bold" in solid[0]["fontname"]})
    return sorted(out, key=lambda ln: ln["y"])


def _cell(page, box):
    """A table cell's words, its lines joined."""
    x0, top, x1, bottom = box
    got = _lines(page.filter(lambda o: o.get("object_type") != "char" or (
        x0 <= (o["x0"] + o["x1"]) / 2 <= x1 and top <= (o["top"] + o["bottom"]) / 2 <= bottom)))
    return " ".join(ln["text"] for ln in got).strip()


def _row_cells(page, table):
    """Each row's cells as boxes. Table I rules its rows and not its columns:
    there a row is one box, and the columns are where the rule over the table
    breaks, a piece to a column."""
    if any(len(r.cells) > 1 for r in table.rows):
        return [r.cells for r in table.rows]
    top = table.bbox[1]
    cols = sorted({(r["x0"], r["x1"]) for r in page.rects
                   if r["x1"] - r["x0"] > 20 and r["bottom"] - r["top"] < 1.2 and abs(r["top"] - top) < 1})
    return [[(x0, r.bbox[1], x1, r.bbox[3]) for x0, x1 in cols] for r in table.rows]


def _tables(page, lines):
    """[(y, {"caption", "head", "rows"})] for the page's ruled tables, and the
    lines that are not in one. Each has the words over it as its caption and
    "Motion / Debatable / Amendable / Notes" as its head, which the Senate's
    document prints inside the first table's rules and over the others'."""
    out, used = [], set()
    for t in page.find_tables():
        x0, top, x1, bottom = t.bbox
        rows = [[_cell(page, c) if c else "" for c in cells] for cells in _row_cells(page, t)]
        rows = [r for r in rows if any(r)]
        if not rows or len(rows[0]) < 2:
            continue
        inside = [i for i, ln in enumerate(lines) if top <= ln["y"] - 3 <= bottom]
        above = [i for i, ln in enumerate(lines) if ln["y"] - 3 < top and i not in used]
        head = None
        if rows[0][0] == "Motion":
            head = rows.pop(0)
        elif above and lines[above[-1]]["text"].startswith("Motion "):
            head = lines[above[-1]]["text"].split()
            inside.append(above.pop())
        caption = ""
        if head and above:
            caption = lines[above[-1]]["text"]
            inside.append(above.pop())
        used.update(inside)
        out.append((min(lines[i]["y"] for i in inside), {"caption": caption, "head": head or [], "rows": rows}))
    return out, [ln for i, ln in enumerate(lines) if i not in used]


# ------------------------------------------------------- lines into a rule --
def _join(a, b):
    """Two lines of one paragraph. A line ending on a hyphen ends inside a
    compound ("two-" / "thirds", "co-" / "sponsors"): no word of either
    document is broken at a line's end, so the hyphen is kept and no space is
    put after it."""
    if not a:
        return b
    return a + b if re.search(r"\w-$", a) else a + " " + b


class _Rule:
    """A rule being read: blocks of text, each opened by a mark, an indent, a
    gap or a line that ended short with its sentence over."""

    def __init__(self, key, title, anchor):
        self.rec = {"key": key, "anchor": anchor, "title": title, "blocks": []}
        self.marks = []          # the kinds of mark open here, outermost first
        self.last = None

    def line(self, ln, text, left, right, step):
        m = MARK.match(text) if ln["x0"] > left + 8 else None
        new = not self.rec["blocks"] or m or "rows" in self.rec["blocks"][-1]
        if not new and self.last:
            prev = self.last
            gap = ln["y"] - prev["y"]
            ended = re.search(r"[.:;]$", prev["text"])
            new = ((gap > step * 1.45 and ended)
                   or (ln["x0"] > left + 8 and abs(ln["x0"] - self.at) > 4 and ended)
                   or (ended and prev["x1"] < right - 60 and abs(ln["x0"] - left) < 4 and text[:1].isupper())
                   or (ended and re.fullmatch(r"[A-Z][a-z]+:", text)))       # Rule 41's "Exceptions:"
        if new:
            block = {"text": ""}
            self.at = ln["x0"]
            if m:
                kind = re.sub(r"[a-z]", "a", re.sub(r"\d+", "1", m.group(1)))
                if kind in self.marks:
                    del self.marks[self.marks.index(kind) + 1:]
                else:
                    self.marks.append(kind)
                block = {"mark": m.group(1), "level": len(self.marks), "text": ""}
                text = text[m.end():]
                at = m.end() if m.end() < len(ln["text"]) else 0
                self.at = ln["x0"] + (ln["x1"] - ln["x0"]) * at / max(1, len(ln["text"]))
            self.rec["blocks"].append(block)
        elif not m and self.rec["blocks"][-1].get("mark") and ln["x0"] > left + 8:
            self.at = ln["x0"]       # a hanging item: its later lines stand here
        b = self.rec["blocks"][-1]
        b["text"] = _join(b["text"], text)
        self.last = ln


def _title(text, flags):
    """(title, the rest) of a line of a House rule whose title is underlined;
    the rest is None where the title runs to the line's end."""
    n = 0
    for i, on in enumerate(flags):
        if on:
            n = i + 1
        elif text[i].isalnum() or text[i] in "(\"\u201c":
            break
    return text[:n].strip(), text[n:].strip()


# --------------------------------------------------------------- the House --
def _house(pages):
    title, dated, contents, parts = "", "", [], []
    rule = part = None
    body = False
    for lines, _ in pages:
        for ln in lines:
            t = ln["text"]
            if not title:
                title = t
                continue
            if not dated:
                dated = t
                continue
            centred = ln["bold"] and t == t.upper() and ln["x0"] > 150 and re.search(r"[A-Z]", t)
            body = body or bool(centred)
            if not body:
                m = HOUSE_RULE.match(t)
                if m:
                    contents.append(m.group(1))
                continue
            if re.fullmatch(r"[*\s]+", t):
                continue             # the row of stars before Definitions
            if t == "RESOLUTIONS" and part["printed"] == ["DEFINITIONS"]:
                rule = _Rule("Definitions", cased(t), "house-definitions-resolutions")
                part["divisions"][0]["rules"].append(rule.rec)
                continue
            if centred:
                part = {"name": cased(t), "printed": [t], "slug": "house-" + re.sub(r"^house-", "", slugs.slug(t.lower())),
                        "divisions": [{"name": "", "rules": []}]}
                parts.append(part)
                rule = None
                continue
            m = HOUSE_RULE.match(t)
            # A rule starts indented (Rule 21 further than the rest), with the
            # number the contents give next and its title underlined: "23."
            # alone at the margin is the end of "as provided in Rule 23.", and
            # Rule 58's items are numbered too, with nothing underlined.
            due = next(iter(contents[sum(len(p["divisions"][0]["rules"]) for p in parts):]), "")
            if m and 80 < ln["x0"] < 120 and m.group(1) == due and any(ln["flags"]):
                rest, flags = t[m.end():], ln["flags"][m.end():]
                lead = len(rest) - len(rest.lstrip())
                name, rest = _title(rest[lead:], flags[lead:])
                rule = _Rule(m.group(1), name, "house-rule-" + m.group(1))
                rule.open = not rest
                part["divisions"][0]["rules"].append(rule.rec)
                if rest:
                    rule.line(ln, _after_title(rest), 72, 540, 18)
                rule.last = ln
                continue
            if rule is None:
                raise ValueError(f"House: a line under no rule: {t!r}")
            if getattr(rule, "open", False) and ln["flags"] and ln["flags"][0]:
                name, rest = _title(t, ln["flags"])      # the title's second line
                rule.rec["title"] = _join(rule.rec["title"], name)
                rule.open = not rest
                if rest:
                    rule.line(ln, _after_title(rest), 72, 540, 18)
                rule.last = ln
                continue
            rule.open = False
            if rule.rec["key"] == "66" and _deadline(rule.rec, ln):
                continue
            rule.line(ln, t, 72, 540, 18)
    for p in parts:
        for d in p["divisions"]:
            for r in d["rules"]:
                r["title"] = r["title"].rstrip(".")
                r["blocks"] = [b for b in r["blocks"] if b.get("text", "x") not in ("", ".")]
    y = re.match(r"(\d{4})\s*\S\s*(\d{4})\b", title)
    d = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})$", dated)
    return {"title": title, "dated": dated, "years": f"{y.group(1)}-{y.group(2)}",
            "as_of": datetime.datetime.strptime(d.group(1), "%B %d, %Y").date().isoformat(),
            "contents": contents, "parts": parts}


def _after_title(rest):
    """What follows a House rule's title: the full stop that ends the title,
    printed after its underline, is the title's and not the text's."""
    return re.sub(r"^\.\s*", "", rest)


def _deadline(rec, ln):
    """Whether the line is one of Rule 66's deadlines, which are kept as a
    table: the day, and what is due on it, an entry to a line. "First Year
    Session Deadlines" is a table's caption. An entry's second line begins in
    small letters ("budget bills")."""
    t, tables = ln["text"], [b for b in rec["blocks"] if "rows" in b]
    if re.fullmatch(r"(First|Second) Year Session Deadlines", t):
        rec["blocks"].append({"caption": t, "head": ["Date", "Deadline"], "rows": []})
        return True
    if not tables:
        return False
    rows = tables[-1]["rows"]
    m = DAY.match(t)
    if m:
        rows.append([m.group(1), [m.group(2)] if m.group(2) else []])
    elif t[:1].islower():
        rows[-1][1][-1] = _join(rows[-1][1][-1], t)
    else:
        rows[-1][1].append(t)
    return True


# -------------------------------------------------------------- the Senate --
def _senate(pages):
    head, contents, parts = [], [], []
    rule = part = None
    body = False
    for lines, tables in pages:
        events = [(ln["y"], "line", ln) for ln in lines] + [(y, "table", t) for y, t in tables]
        for _y, kind, ln in sorted(events, key=lambda e: e[0]):
            if kind == "table":
                rule.rec["blocks"].append(ln)
                continue
            t = ln["text"]
            if len(head) < 3:
                head.append(t)
                continue
            m = SENATE_RULE.match(t)
            if not body:
                # The text begins where a part's heading comes round again.
                if PART.match(t) and t == "PART ONE" and contents:
                    body = True
                else:
                    if m:
                        contents.append(m.group(1))
                    continue
            if PART.match(t):
                part = {"name": "", "printed": [t], "slug": f"senate-part-{PART_NO[t.split()[1]]}", "divisions": []}
                parts.append(part)
                rule = None
                continue
            if ln["bold"] and len(part["printed"]) == 1 and t == t.upper():
                part["printed"].append(t)
                part["name"] = f"{cased(part['printed'][0])}: {cased(t)}"
                continue
            if t == t.upper() and ln["x0"] > 150 and re.fullmatch(r"[A-Z][A-Z \-]+", t):
                part["divisions"].append({"name": cased(t), "slug": f"{part['slug']}-{slugs.slug(t.lower())}",
                                          "rules": []})
                rule = None
                continue
            if not part["divisions"]:
                part["divisions"].append({"name": "", "rules": []})
            if ln["bold"] and re.match(r"Table I\b", t):
                rule = _Rule("Table I", t.split(" - ", 1)[1], "senate-table-1")
                part["divisions"][-1]["rules"].append(rule.rec)
                continue
            if m and ln["bold"] and ln["x0"] < 80:
                # "2-13 Reconsideration Restrictions - No vote ..."; 7-1's title
                # alone ends in a full stop.
                name, sep, rest = m.group(2).partition(" - ")
                if not sep:
                    name, _, rest = m.group(2).partition(". ")
                rule = _Rule(m.group(1), name.strip().rstrip("."), "senate-rule-" + m.group(1))
                part["divisions"][-1]["rules"].append(rule.rec)
                rule.line(ln, rest.strip(), 72, 540, 13.3)
                continue
            if rule is None:
                raise ValueError(f"Senate: a line under no rule: {t!r}")
            rule.line(ln, t, 72, 540, 13.3)
    d = datetime.datetime.strptime(head[2], "%m/%d/%Y").date()
    return {"title": head[0], "dated": head[2], "years": head[1], "as_of": d.isoformat(),
            "contents": contents, "parts": parts}


# ------------------------------------------------------------- the reading --
def _pages(path):
    """[(lines, tables)] a page, a page's number at its foot left out."""
    import pdfplumber
    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            lines = _lines(page)
            if lines and re.fullmatch(r"\d{1,2}", lines[-1]["text"]) and lines[-1]["x0"] > page.width * 0.8:
                lines.pop()
            tables, rest = _tables(page, lines)
            out.append((rest, tables))
    return out


def rules(chamber):
    """[(part, division, rule)] in the document's order."""
    return [(p, d, r) for p in (chamber or {}).get("parts", []) for d in p["divisions"] for r in d["rules"]]


def numbered(chamber):
    """The rule numbers in the text, in order: not Definitions or Table I."""
    return [r["key"] for _, _, r in rules(chamber) if r["key"][0].isdigit()]


def rule_words(rule):
    """Every word of a rule as parsed: its number, title, marks and text."""
    out = [rule["key"] if rule["key"] != "Definitions" else "", rule["title"]]
    for b in rule["blocks"]:
        out += [b.get("mark", ""), b.get("text", ""), b.get("caption", "")]
        if "rows" in b:
            out += [] if b["head"] == ["Date", "Deadline"] else b["head"]
            for row in b["rows"]:
                for cell in row:
                    out += cell if isinstance(cell, list) else [cell]
    return out


def _count(texts):
    return collections.Counter(w.lower() for t in texts for w in WORD.findall(t))


def body_text(path, chamber):
    """The document's text, its contents and its pages' numbers left out, as
    PDFium reads it: a second reader, sharing no code with the one the rules
    were read with."""
    import pypdfium2
    doc = pypdfium2.PdfDocument(path)
    texts = []
    for i in range(len(doc)):
        page = doc[i]
        words = page.get_textpage()
        t = words.get_text_range()
        words.close()
        page.close()
        t = t.replace("\ufffe", "-").replace("\u00ad", "-")
        rows = [r.strip() for r in t.replace("\r", "\n").split("\n") if r.strip()]
        if chamber == "senate" and rows and rows[-1] == str(i + 1):
            rows.pop()
        elif chamber == "senate" and str(i + 1) in rows:
            rows.remove(str(i + 1))
        texts.append("\n".join(rows))
    doc.close()
    text = "\n".join(texts)
    if chamber == "house":
        # The contents end where the first heading of the text stands.
        text = text[text.index("DUTIES OF THE SPEAKER", text.index("DEFINITIONS")):]
    else:
        text = text[[m.start() for m in re.finditer(r"PART\s+ONE", text)][1]:]
    return text


def words_differ(path, chamber, rec):
    """{"lost": {word: how many}, "added": {...}, "broken": [rule and words]}
    between the PDF's text and the rules as parsed: all empty when nothing was
    lost, made up or put out of order. The parts' and divisions' headings are
    counted as printed. "broken" is a block of text that is not one unbroken
    run of the PDF's own letters and figures."""
    text = body_text(path, chamber)
    want, run = _count([text]), "".join(WORD.findall(text)).lower()
    texts = [h for p in rec["parts"] for h in p["printed"]]
    texts += [d["name"] for p in rec["parts"] for d in p["divisions"]]
    for _, _, r in rules(rec):
        texts += rule_words(r)
    got = _count(texts)
    broken = [f"{r['key']}: {b['text'][:50]}" for _, _, r in rules(rec) for b in r["blocks"]
              if b.get("text") and "".join(WORD.findall(b["text"])).lower() not in run]
    return {"lost": dict(want - got), "added": dict(got - want), "broken": broken, "words": sum(want.values())}


def problems(rec, name):
    """What is wrong with a chamber's rules as parsed: a number the document's
    contents name and the text does not hold, one held twice or out of order,
    an address two rules share, a rule with no text."""
    out = []
    want, got = rec["contents"], numbered(rec)
    if want != got:
        out.append(f"{name}: the contents list {len(want)} rules and the text holds {len(got)}: "
                   f"{[k for k in want if k not in got]} not in the text, {[k for k in got if k not in want]} "
                   "not in the contents" + ("" if set(want) ^ set(got) else ", and the order differs"))
    anchors = collections.Counter(r["anchor"] for _, _, r in rules(rec))
    anchors.update(p["slug"] for p in rec["parts"])
    anchors.update(d["slug"] for p in rec["parts"] for d in p["divisions"] if d["name"])
    out += [f"{name}: the address {a} is used {n} times" for a, n in anchors.items() if n > 1]
    out += [f"{name}: Rule {r['key']} has no text" for _, _, r in rules(rec) if not r["blocks"]]
    out += [f"{name}: Rule {r['key']} has no title" for _, _, r in rules(rec) if not r["title"]]
    return out


def parse(src=SOURCES):
    """Both chambers' rules as collected/chamber_rules.json holds them."""
    index = json.loads((Path(src) / "INDEX.json").read_text(encoding="utf-8"))
    out = {"_source": {"saved": max(index[c]["saved"] for c in CHAMBERS)}}
    for c in CHAMBERS:
        row = index[c]
        path = Path(src) / row["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"{row['file']} is not the file INDEX.json describes: its sha256 differs")
        rec = {"house": _house, "senate": _senate}[c](_pages(path))
        out[c] = {"chamber": c.title(), "file": row["file"], "address": row["address"],
                  "saved": row["saved"], **rec}
    return out


def written(got):
    """`got` as the file holds it."""
    return json.dumps(got, ensure_ascii=False, indent=1) + "\n"


def load(path=OUT):
    """collected/chamber_rules.json, or None where there is none."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--check", action="store_true", help="compare with the committed file; write nothing")
    a = ap.parse_args()
    got = parse()
    bad = []
    for c in CHAMBERS:
        rec = got[c]
        diff = words_differ(SOURCES / rec["file"], c, rec)
        bad += problems(rec, rec["chamber"])
        if diff["lost"] or diff["added"] or diff["broken"]:
            bad.append(f"{rec['chamber']}: words lost {diff['lost']}, words added {diff['added']}, "
                       f"out of order {diff['broken']}")
        print(f"parse_chamber_rules: the {rec['chamber']}'s rules of {rec['years']} ({rec['dated']}): "
              f"{len(numbered(rec))} rules in {len(rec['parts'])} parts, {diff['words']:,} words, "
              f"{sum(diff['lost'].values())} lost and {sum(diff['added'].values())} added")
    for b in bad:
        print(f"  {b}")
    text = written(got)
    if a.check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("parse_chamber_rules: " + ("the committed file is what the PDFs give"
                                         if same else f"{OUT.name} differs from what the PDFs give"))
        return 0 if same and not bad else 1
    if bad:
        print("parse_chamber_rules: nothing written")
        return 1
    OUT.write_text(text, encoding="utf-8")
    print(f"parse_chamber_rules: wrote {OUT.relative_to(_paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
