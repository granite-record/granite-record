#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-16.3
"""
The state's sources, as its declaration names them: src/sources/<state>.json.

    import sources as SRC
    SRC.declared()                  # the declaration, read once and checked
    SRC.lines()                     # the night's lines of its sources, in order
    SRC.names()                     # ((key, name), ...): nightly.SOURCE_NAMES
    SRC.still_own()                 # {key: {"session": n, "interim": m}}: nightly.SOURCE_STILL
    SRC.piece("gc_sql.term_views")  # one piece
    SRC.pieces(owner="weekly")      # the pieces one taker takes
    SRC.files(piece)                # (paths, globs)
    SRC.not_asked()                 # the pieces the night does not ask
    SRC.last_changed(piece, kit)    # when one last changed, by its declared reader

WHY A DECLARATION (the refactor's stage 3, step 1, 16 November 2026). What the
night, the weekly job, the laptop and a person take was written in a dozen
places -- nightly.py's constants and the arguments of its take_* calls,
cloud_kit.json, the fetchers under src/fetch/, the night's lines of its
sources -- and no one place said which pieces there are. The declaration is
that place, one file a state (the owner's answer to the sources design's
question 10), and its "_about" says what each of its keys means. It is data,
so a fork for another state writes its own: the file is named by
state_settings.json's abbreviation.

WHAT HOLDS IT. preflight's _sources_declared holds it to what the code does:
every kit entry is a piece's or a thing made, every script under src/fetch/
is named by a piece or listed as a tool, every piece the night and the weekly
take is the one their code takes, with today's judge rules, and its lines are
the night's. nightly.sources_record writes the night's lines from it.

problems() says what is wrong with a declaration's shape, and declared()
refuses one that has anything wrong with it. not_asked() names the pieces
the night does not ask, and last_changed() reads when one last changed, by
the reader the declaration gives it (nightly.sources_not_asked, the stage's
step 3). Nothing here asks the network or writes anything; it reads the
declaration, and for last_changed() the piece's own file.
"""
import json

import _paths
import state_settings as ST

# The state's declaration, named by its abbreviation (src/sources/nh.json).
FILE = _paths.ROOT / "src" / "sources" / f"{ST.STATE_ABBREVIATION.lower()}.json"

# The words the declaration is written in ("_about" in the file says what each means).
OWNERS = ("night", "weekly", "laptop", "person")
CADENCES = ("nightly", "weekly", "fallback", "dates", "by_hand")
WHOLE = ("all", "each")
COUNTS = ("bytes", "rows", "requests", "documents", "bills", "items", "seats", "committees")
STILL_ON = ("own", "record", "docket", "taken")
DATED_BY = {"kit": (), "key": ("key",), "path": ("path",), "field": ("field",),
            "column": ("column",), "lines": ("field",), "commit": ()}
FORMATS = ("text", "psv", "json", "jsonl", "csv", "html", "mixed", "none")
TOPS = ("list", "object", "term_keyed")
TOP_KEYS = ("_about", "state", "hosts", "lines", "pieces", "made", "tools")
PIECE_KEYS = {"id", "host", "name", "owner", "cadence", "paths", "globs", "fetch", "parse", "judge",
              "still", "schema", "dated", "laptop_only", "stands_in_for", "nights", "result"}
PIECE_NEEDS = ("id", "host", "name", "owner", "cadence", "fetch", "parse", "judge", "still", "schema")
JUDGE_KEYS = {"whole", "count", "shrink", "shrink_new_term", "seed", "term_keyed", "columns",
              "min_bytes", "may_be_empty", "gone_most", "gone_floor", "same_nights", "most", "dry_most"}
SCHEMA_KEYS = {"format", "split", "widths", "columns", "term_of", "header", "top", "made_by"}

_READ = {}


def declared(path=None):
    """The declaration at `path` (FILE by default), read once a run. ValueError
    where it will not read or problems() finds anything wrong with it."""
    p = FILE if path is None else path
    key = str(p)
    if key not in _READ:
        try:
            d = json.loads(open(p, encoding="utf-8").read())
        except (OSError, ValueError) as e:
            raise ValueError(f"the sources' declaration {p} will not read: {e}") from None
        wrong = problems(d)
        if wrong:
            raise ValueError(f"the sources' declaration {p} is not right: " + "; ".join(wrong[:6]))
        _READ[key] = d
    return _READ[key]


def _plain(rel):
    """Whether `rel` is a plain relative /-path, as cloud_kit.json writes one."""
    return (isinstance(rel, str) and rel and "\\" not in rel and not rel.startswith("/")
            and ":" not in rel and all(s not in ("", ".", "..") for s in rel.split("/")))


def _scripts(xs):
    return isinstance(xs, list) and all(isinstance(x, str) and x.endswith(".py") and "/" not in x
                                        for x in xs)


def problems(d):
    """What is wrong with the shape of declaration `d`, as sentences; [] for
    nothing. Not whether it is true of the code: preflight holds that."""
    if not isinstance(d, dict):
        return ["it is not an object"]
    out = [f"it has no {k!r}" for k in TOP_KEYS if k not in d]
    out += [f"it has a key {k!r} the declaration does not use" for k in d if k not in TOP_KEYS]
    if out:
        return out
    hosts = d["hosts"] if isinstance(d["hosts"], dict) else {}
    for h, v in hosts.items():
        if not (isinstance(v, dict) and isinstance(v.get("what"), str) and isinstance(v.get("rule"), str)):
            out.append(f"host {h} does not say what it is and its rule")
    # Its paces and guards, as src/lib/hosts.py reads them (the stage's step 4).
    import hosts as _hosts
    out += _hosts.problems(hosts)
    ids = {}
    for p in d["pieces"] if isinstance(d["pieces"], list) else []:
        pid = p.get("id") if isinstance(p, dict) else None
        if not isinstance(pid, str) or not pid:
            out.append(f"a piece has no id: {str(p)[:80]}")
            continue
        if pid in ids:
            out.append(f"two pieces are {pid}")
        ids[pid] = p
        out += [f"{pid}: {w}" for w in _piece_problems(p, hosts)]
    for pid, p in ids.items():
        if p.get("stands_in_for") is not None and p["stands_in_for"] not in ids:
            out.append(f"{pid} stands in for {p['stands_in_for']}, which is no piece")
    keys, named = set(), {}
    for ln in d["lines"] if isinstance(d["lines"], list) else []:
        k = ln.get("key") if isinstance(ln, dict) else None
        if not (isinstance(k, str) and isinstance(ln.get("name"), str) and isinstance(ln.get("pieces"), list)
                and ln["pieces"]):
            out.append(f"a line does not give its key, its name and its pieces: {str(ln)[:80]}")
            continue
        if k in keys:
            out.append(f"two lines are {k}")
        keys.add(k)
        for pid in ln["pieces"]:
            if pid not in ids:
                out.append(f"line {k} names {pid}, which is no piece")
            elif pid in named:
                out.append(f"{pid} is in two lines, {named[pid]} and {k}")
            named.setdefault(pid, k)
    for m in d["made"] if isinstance(d["made"], list) else []:
        if not (isinstance(m, dict) and isinstance(m.get("what"), str) and m.get("owner") in ("night", "laptop")
                and _scripts(m.get("by")) and m.get("by")):
            out.append(f"a thing made does not say what it is, whose, and what makes it: {str(m)[:80]}")
            continue
        out += [f"made {m['what']!r}: {w}" for w in _files_problems(m)]
    for t in d["tools"] if isinstance(d["tools"], list) else []:
        if not (isinstance(t, dict) and _scripts(t.get("scripts")) and t.get("scripts")
                and isinstance(t.get("why"), str) and t["why"]):
            out.append(f"a tool does not name its scripts and why: {str(t)[:80]}")
    return out


def _files_problems(x):
    out = []
    for k in ("paths", "globs"):
        v = x.get(k, [])
        if not isinstance(v, list) or not all(_plain(r) for r in v):
            out.append(f"its {k} are not plain relative paths")
    return out


def _piece_problems(p, hosts):
    out = [f"it lacks {k!r}" for k in PIECE_NEEDS if k not in p]
    out += [f"it has a key {k!r} a piece does not use" for k in p if k not in PIECE_KEYS]
    if out:
        return out
    if p["host"] not in hosts:
        out.append(f"its host {p['host']} is not declared")
    if p["id"].split(".")[0] != p["host"]:
        out.append(f"its id does not begin with its host, {p['host']}")
    if not (isinstance(p["name"], str) and p["name"]):
        out.append("it has no name")
    if p["owner"] not in OWNERS:
        out.append(f"its owner {p['owner']!r} is not one of {', '.join(OWNERS)}")
    if p["cadence"] not in CADENCES:
        out.append(f"its cadence {p['cadence']!r} is not one of {', '.join(CADENCES)}")
    out += _files_problems(p)
    if not (p.get("paths") or p.get("globs")) and p["host"] != "site":
        out.append("it names no file")
    for k in ("fetch", "parse"):
        if not _scripts(p[k]):
            out.append(f"its {k} is not a list of scripts by their bare names")
    j = p["judge"]
    if j is not None:
        if not isinstance(j, dict) or set(j) - JUDGE_KEYS:
            out.append(f"its judge has keys the declaration does not use: {sorted(set(j or {}) - JUDGE_KEYS)}")
        else:
            if "whole" in j and j["whole"] not in WHOLE:
                out.append(f"its judge's whole is {j['whole']!r}")
            if "count" in j and j["count"] not in COUNTS:
                out.append(f"its judge counts {j['count']!r}")
            for k in ("shrink", "shrink_new_term", "gone_most"):
                if k in j and not (isinstance(j[k], (int, float)) and not isinstance(j[k], bool)
                                   and 0 <= j[k] <= 1):
                    out.append(f"its judge's {k} is not a fraction")
            for k in ("seed", "term_keyed"):
                if k in j and not isinstance(j[k], bool):
                    out.append(f"its judge's {k} is not true or false")
    s = p["still"]
    if s is not None and not (isinstance(s, dict) and set(s) == {"session", "interim", "on"}
                              and all(isinstance(s[k], int) and not isinstance(s[k], bool) and s[k] > 0
                                      for k in ("session", "interim"))
                              and s["on"] in STILL_ON):
        out.append(f"its still is not days for the session and the interim and what they count: {s}")
    dt = p.get("dated")
    if dt is not None and not (isinstance(dt, dict) and dt.get("by") in DATED_BY
                               and all(k in dt for k in DATED_BY[dt["by"]])):
        out.append(f"its dated is not one of the readers ({', '.join(DATED_BY)}): {dt}")
    sc = p["schema"]
    if not (isinstance(sc, dict) and sc.get("format") in FORMATS and not set(sc) - SCHEMA_KEYS):
        out.append(f"its schema is not a format ({', '.join(FORMATS)}) with the keys a schema uses")
    elif "top" in sc and sc["top"] not in TOPS:
        out.append(f"its schema's top is {sc['top']!r}")
    if "laptop_only" in p and p["laptop_only"] is not True:
        out.append("its laptop_only is not true")
    if "nights" in p and not (isinstance(p["nights"], list) and p["nights"] and all(
            isinstance(x, list) and len(x) == 2 and 1 <= x[0] <= 12 and 1 <= x[1] <= 31 for x in p["nights"])):
        out.append("its nights are not (month, day)s")
    if "result" in p and not (p["owner"] == "weekly" and isinstance(p["result"], list) and p["result"]
                              and all(isinstance(x, str) for x in p["result"])):
        out.append("its result is not the weekly verdict's keys for a weekly piece")
    if p["owner"] == "weekly" and "result" not in p:
        out.append("a weekly piece says under which keys the weekly's verdict gives its outcome (result)")
    return out


def lines(d=None):
    """The night's lines of its sources, in the order they are given."""
    return list((d or declared())["lines"])


def names(d=None):
    """((key, name), ...) of the night's lines: nightly.SOURCE_NAMES."""
    return tuple((ln["key"], ln["name"]) for ln in lines(d))


def pieces(d=None, owner=None):
    """Every piece, in the declaration's order; one taker's, given `owner`."""
    return [p for p in (d or declared())["pieces"] if owner is None or p["owner"] == owner]


def piece(pid, d=None):
    """The piece whose id is `pid`. KeyError where there is none."""
    for p in pieces(d):
        if p["id"] == pid:
            return p
    raise KeyError(f"no piece {pid} is declared")


def line(key, d=None):
    """The night's line `key`. KeyError where there is none."""
    for ln in lines(d):
        if ln["key"] == key:
            return ln
    raise KeyError(f"no line {key} is declared")


def line_of(pid, d=None):
    """The key of the night's line that speaks of piece `pid`, or None."""
    return next((ln["key"] for ln in lines(d) if pid in ln["pieces"]), None)


def line_pieces(key, d=None):
    """The pieces the night's line `key` speaks of, in its order."""
    return [piece(pid, d) for pid in line(key, d)["pieces"]]


def still_of(key, d=None):
    """The still its pieces declare for the night's line `key`, where they all
    declare the same one; None where none declares one. ValueError where
    they disagree: a line has one limit."""
    got = {json.dumps(p["still"], sort_keys=True) for p in line_pieces(key, d)}
    if len(got) > 1:
        raise ValueError(f"the pieces of line {key} declare different stills: {sorted(got)}")
    return json.loads(got.pop()) if got else None


def still_own(d=None):
    """{key: {"session": n, "interim": m}}: the night's lines whose pieces
    date themselves (still "own", measured from the record's history), as
    nightly.SOURCE_STILL holds them."""
    out = {}
    for ln in lines(d):
        s = still_of(ln["key"], d)
        if s and s["on"] == "own":
            out[ln["key"]] = {"session": s["session"], "interim": s["interim"]}
    return out


def files(p):
    """(paths, globs) a piece or a thing made names."""
    return list(p.get("paths") or []), list(p.get("globs") or [])


def not_asked(d=None):
    """The pieces the night does not ask -- the weekly's, the laptop's and a
    person's -- but those whose files stay on the laptop, which no night can
    see: each gets a line of its own (nightly.sources_not_asked)."""
    return [p for p in pieces(d) if p["owner"] != "night" and not p.get("laptop_only")]


def dated_by(p):
    """How piece `p`'s last change is read: its "dated", else the kit's day."""
    return p.get("dated") or {"by": "kit"}


def _glob_rx(pat):
    """A glob over /-paths as cloud_kit.json writes them: * and ? within a
    folder, ** across any number of them (cloud.glob_re's rule)."""
    import re
    out, i = ["^"], 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out.append("(?:[^/]*/)*")
            i += 3
        elif pat.startswith("**", i):
            out.append(".*")
            i += 2
        else:
            out.append("[^/]*" if pat[i] == "*" else "[^/]" if pat[i] == "?" else re.escape(pat[i]))
            i += 1
    return re.compile("".join(out) + "$")


def _day(s):
    """The date a value names, as "YYYY-MM-DD" or the start of an ISO time; None for anything else."""
    from datetime import date
    s = str(s or "")[:10]
    try:
        return date.fromisoformat(s) if len(s) == 10 else None
    except ValueError:
        return None


def _newest(days):
    days = [x for x in days if x is not None]
    return max(days) if days else None


def last_changed(p, kit_files=None, commit_day=None, root="."):
    """The day piece `p` last changed, a date, by its reader (dated_by): the
    newest day kit-down's record (`kit_files`, {path: [size, sha256,
    mtime_ns]}) gives one of its files; a date in its file, read under
    `root` -- a top-level key, a path of keys and indexes, the newest of a
    field over its records, of a CSV column, or of a field over JSON lines;
    or the day of the last commit that changed it, from `commit_day`, a
    callable the caller gives (paths and globs -> a date or None). None
    where it cannot be told: no record, no file, no such date."""
    import csv
    from datetime import datetime
    from pathlib import Path
    how = dated_by(p)
    paths, globs = files(p)
    if how["by"] == "kit":
        if not isinstance(kit_files, dict):
            return None
        rxs = [(g.split("*")[0].split("?")[0], _glob_rx(g)) for g in globs]
        ns = [e[2] for rel, e in kit_files.items()
              if (rel in paths or any(rel.startswith(pre) and rx.match(rel) for pre, rx in rxs))
              and isinstance(e, list) and len(e) >= 3 and isinstance(e[2], int) and e[2] > 0]
        return datetime.fromtimestamp(max(ns) / 1e9).date() if ns else None
    if how["by"] == "commit":
        return commit_day(paths + globs) if callable(commit_day) else None
    f = Path(root) / paths[0] if paths else None
    try:
        if how["by"] == "column":
            with open(f, encoding="utf-8", newline="") as fh:
                return _newest(_day(r.get(how["column"])) for r in csv.DictReader(fh))
        text = f.read_text(encoding="utf-8")
    except (OSError, TypeError, ValueError):
        return None
    try:
        if how["by"] == "lines":
            return _newest(_day((json.loads(ln) or {}).get(how["field"])) for ln in text.splitlines()
                           if ln.strip().startswith("{"))
        d = json.loads(text)
    except (ValueError, AttributeError):
        return None
    if how["by"] == "key":
        return _day(d.get(how["key"])) if isinstance(d, dict) else None
    if how["by"] == "path":
        for k in how["path"]:
            try:
                d = d[k]
            except (KeyError, IndexError, TypeError):
                return None
        return _day(d)
    rows = d.values() if isinstance(d, dict) else d if isinstance(d, list) else []
    return _newest(_day(r.get(how["field"])) for r in rows if isinstance(r, dict))
