#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-16.7
"""
What the shared bench's contributors answered: pulled, screened, summed up,
and -- only on the owner's word -- merged into review/checked.jsonl. And the
owner's own input on her Your input tab, read by the laptop.

    python3 src/checks/bench_pull.py                    # pull and look: nothing merged
    python3 src/checks/bench_pull.py --approve sam      # merge one link's answers (its name or id)
    python3 src/checks/bench_pull.py --approve me       # merge your own answers from your link
    python3 src/checks/bench_pull.py --withdraw b3k9    # take a merged link's lines out of every reader
    python3 src/checks/bench_pull.py --show 123         # one held note's words, for you to read
    python3 src/checks/bench_pull.py --owner-link       # make your own link (its address shown once)
    python3 src/checks/bench_pull.py --preview ...      # the preview's database instead of production's
    python3 src/checks/bench_pull.py --rows FILE ...    # rows from a JSON file in place of the database's
    python3 src/checks/bench_pull.py --asks             # your answers and messages on the Your input tab, to the laptop
    python3 src/checks/bench_pull.py --asks --wrangler  # ... through wrangler instead, when the site cannot answer
    python3 src/checks/bench_pull.py --asks --rows FILE # ... a look at answers in a file: nothing written
    python3 src/checks/bench_pull.py --brief            # the reminder's read: what is new, in a few lines
    python3 src/checks/bench_pull.py --manager-key      # make the manager's key (never shown) and its pack
    python3 src/checks/bench_pull.py --send             # private/admin/'s records, to the dashboard
    python3 src/checks/bench_pull.py --look             # the dashboard's records, as the site holds them
    python3 src/checks/bench_pull.py --reply m12 --status done --text "..."   # on one item of hers

RUN ONLY BY THE OWNER, ON THE LAPTOP. The merge's modes read and write the
bench's database with `wrangler d1 execute` (compile_reports.d1_execute's way,
the same login `publish` uses), and it is the one thing but review.py that
writes the ledger. Her input is read over the site itself, with the manager's
key, and needs no login (WHAT --asks DOES).

WHAT A PULL DOES. Reads every answer not merged yet (judgments 'kept'), with
the link it came through and the item as it was drawn, and passes every note
through compile_reports.screen, the deterministic screen a reader's report
passes: a contributor's note is untrusted, and one the screen holds is not
printed or merged; it is listed, and `--show ID` prints its words for the
owner alone. Prints, link by link, its answers, which way they went, how
often its calibration answers agree with hers, and any clash with an answer
of hers. Keeps the rows, notes encoded, in reports/bench/pull-<db>-<moment>.json
and the summary beside them as .md. Merges nothing.

WHAT --approve DOES. Appends that link's answers to the ledger through
review.record -- each with the moment it was given, "by": "link:<id>" (the
link's id, never its name), or "by": "hand" for the owner's own link,
"via": "bench", the pack it came from, and "bench_id" (<db>/<row>), so a
second --approve appends none twice -- and then marks them merged in the
database, in one SQL file run by wrangler. A held note goes in as no note.
Calibration answers are never merged. Only production's answers are merged:
the preview's are a trial.

WHAT --withdraw DOES. Appends one line, {"kind": "withdraw", "by": "hand",
"link": <id>}: every reader of the ledger (bench_ledger) reads none of that
link's lines from then on, wherever they stand. Nothing is rewritten. Turn
the link off on the Links page as well, if it should answer no more.

WHAT --owner-link DOES. Makes the owner's own link -- the one that opens the
Links tab, whose answers are hers -- turning off any earlier one, and prints
its address once: only its SHA-256 is kept.

WHAT --asks DOES (23 November 2026; over the site since 5 December 2026, the
admin dashboard's D3). Reads her answers on the Your input tab, and her
messages from its Message Claude box, that the laptop has not read, appends
each once to private/asks/answers.jsonl -- made if missing; one line an item,
in the order she gave them, with the entry's title and the words of the button
she chose (the list's format, S/helpers/bench-input/ASKS_FORMAT.md); a message
is a line of the same fields, its id "m" and its number (never an answer's
id), its key and answer "message", its words in the note -- prints them, and
only then marks them read, each only once the file holds its line. A line
already in the file (its database, id, entry and moment, all four) is not
appended twice, so a pull that could not mark them can simply be run again;
an item whose database and id the file holds for another stops the pull
before anything is written, since the database's items were numbered again
and marking it read would keep it from the laptop. A pull that finishes
writes private/asks/last_pull.txt, the moment in UTC to the minute
(2026-12-05T05:58Z), which the reminder at the start of each of the
assistant's turns reads. It never reads or writes review/checked.jsonl: her
input is notes to the manager, not judgments, and never part of the open data.

  Over the site, the default: POST /api/bench/manager (workers/bench/README.md)
  with the manager's key, from private/asks/manager.key (manager-preview.key
  for a preview), in the Authorization header alone -- never in an address or
  a body, and never printed -- to https://graniterecord.org, or the preview
  --preview or --base names. The bench gives what is numbered after the
  file's own cursor and anything not read yet; the pull marks read only what
  was not, and asks again while the bench says there is more. Standard library
  only, and a redirect is not followed: the key goes to the address given and
  nowhere else.

  --wrangler: the database through `wrangler d1 execute`, for when the site
  cannot answer: her answers as before the dashboard (ASKS_PULL, marked
  pulled), then, where the dashboard's tables are loaded, her messages
  (MESSAGES_PULL) and a receipt for each item read, as the site's read writes
  one. --rows reads answers from a file instead, and is a look: nothing
  appended, nothing marked, the statements the pull would send printed.

WHAT --brief DOES. The pull over the site, for the reminder at the start of
each of the assistant's turns: within about five seconds, at most ten short
lines -- what is new, that nothing is, or why it was not read -- never the
key, and always exit 0, whatever happens. last_pull.txt is written when the
read went through. A read still running when its time is up is left: the next
one finishes it, and appends nothing twice.

WHAT --manager-key DOES. Makes the manager's key -- 43 characters of
secrets.token_urlsafe -- and writes it to private/asks/manager.key
(manager-preview.key with --preview), and nowhere else; it is never printed,
and the file is never written over. Its SHA-256 goes into a pack in
reports/bench/packs/<which>/, with the dashboard's tables as
workers/bench/schema.sql makes them (IF NOT EXISTS), every earlier key turned
off, and a line of the activity log; and the .load.sql copy wrangler is given
beside it, for the owner to load.

WHAT --send, --look AND --reply DO. --send sends each of
private/admin/releases.json, roadmap.json and issues.json that is there -- a
JSON list of records, the whole list of its kind (workers/bench/README.md
has their fields) -- fifty to a request, each checked whole by the site and
written only where it changed, then removes every record of the kind the file
does not name. A record refused stops it, naming the file, the record and the
field, with nothing of that kind removed. --look prints the records as the
site holds them. --reply ID sets one item's status (--status progress|done)
and the reply she reads under it (--text): ID an answer's number, or "m" and
a message's.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import base64
import contextlib
import hashlib
import http.client
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

import bench_ledger as BL

DB = {"production": "graniterecord-bench", "preview": "graniterecord-bench-preview"}
SITE = {"production": "https://graniterecord.org",
        "preview": "https://dry-run.graniterecord.pages.dev"}
OUT = Path("reports") / "bench"
LINK_ID = re.compile(r"^[a-z2-9]{6}$")
ID_LETTERS = "abcdefghijkmnpqrstuvwxyz23456789"
QUEUE_OF = {"timestamp": "timing", "older": "timing", "topic": "topic", "tag": "tag"}
SIDE = {"yes": "Yes", "no": "No", "unsure": "Not sure"}
# Which way the owner went on an item, from her verdict.
HERS = {"correct": "yes", "yes": "yes", "partly": "yes", "wrong": "no", "no": "no"}

PULL = ("SELECT j.id, j.kind, j.key, j.link, j.verdict, j.fields, j.note, j.hidden, j.side, j.at, j.calib, "
        "j.state, l.name, l.role, i.shown, i.pack, c.hers FROM judgments j JOIN links l ON l.id = j.link "
        "LEFT JOIN items i ON i.kind = j.kind AND i.key = j.key LEFT JOIN calib c ON c.kind = j.kind "
        "AND c.key = j.key AND j.calib = 1 WHERE j.state = 'kept' ORDER BY j.id LIMIT 20000")
# Her answers on the Your input tab not pulled yet, each with the entry as it was drawn.
ASKS_PULL = ("SELECT x.id, x.key, x.answer, x.note, x.hidden, x.at, a.card FROM ask_answers x "
             "LEFT JOIN asks a ON a.key = x.key WHERE x.pulled = 0 ORDER BY x.id LIMIT 5000")
# Her messages not read yet (the dashboard's tables, 5 December 2026): those with no receipt.
MESSAGES_PULL = ("SELECT m.id, m.note, m.at FROM messages m WHERE NOT EXISTS (SELECT 1 FROM receipts r "
                 "WHERE r.kind = 'message' AND r.ref = m.id) ORDER BY m.id LIMIT 5000")
ASKS_DIR = Path("private") / "asks"
ASKS_OUT = ASKS_DIR / "answers.jsonl"
LAST_PULL = ASKS_DIR / "last_pull.txt"
PULL_LOCK = ASKS_DIR / ".pull.lock"

# THE MANAGER'S KEY (the admin dashboard's D3, 5 December 2026): the address it may go to --
# the site, or a preview of it, and nothing else -- and where the laptop keeps it.
MANAGER_PATH = "/api/bench/manager"
BASE_RULE = re.compile(r"^https://(?:(?:www\.)?graniterecord\.org|[a-z0-9-]+\.graniterecord\.pages\.dev)$")
KEY_FILE = {"production": ASKS_DIR / "manager.key", "preview": ASKS_DIR / "manager-preview.key"}
KEY_RULE = re.compile(r"^[A-Za-z0-9_-]{43}$")
AGENT = "granite-record-bench-reader"
STATUSES = ("progress", "done")
ROUNDS = 10              # inbox reads in one pull, at most (200 of each kind a read)
BRIEF_SECONDS = 4.5      # --brief's whole read, from its first request to its last line
BRIEF_LINES = 10
ADMIN_DIR = Path("private") / "admin"
ADMIN_FILES = {"release": "releases.json", "roadmap": "roadmap.json", "issue": "issues.json"}
PUT_MOST = 50            # records a put (manager.js RECORDS_MOST)
DASH_TABLES = ("manager_keys", "messages", "receipts", "releases", "roadmap", "issues", "activity")
MESSAGE_ID = re.compile(r"^m([1-9][0-9]*)$")
MESSAGE_TITLE = "Message to Claude"
# What a request can fail with before any answer: no network, a refused connection, a timeout.
NETWORK = (OSError, http.client.HTTPException)


def sql_value(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def wrangler(db, sql=None, file=None):
    """One `wrangler d1 execute --remote --json` of a statement (compile_reports.d1_execute,
    with its one retry after a 7403) or of a file; its first result."""
    import compile_reports as CR
    npx = shutil.which("npx")
    if not npx:
        raise SystemExit("npx is not on PATH; wrangler reads the database")
    if sql is not None:
        return CR.d1_execute(npx, db, sql)
    # NO TERMINAL FOR WRANGLER (21 November 2026). The owner ran --owner-link in cmd
    # and it sat until the timeout: wrangler (or npx) asked a question on the
    # captured stdout and waited on her console for an answer she could not see.
    # With stdin closed it runs as it does on GitHub and in an assistant's shell.
    r = subprocess.run([npx, "wrangler", "d1", "execute", db, "--remote", "--json", "--file", str(file)],
                       capture_output=True, text=True, encoding="utf-8", timeout=300,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError("wrangler d1 execute failed: " + CR._said("\n".join(s for s in (r.stdout, r.stderr) if s)))
    return r.stdout


# ---- reading what was pulled -------------------------------------------------------------

def screened(rows):
    """Each row with its note screened (compile_reports.screen): "held" lists the reasons,
    and a held note's words are kept apart from the rest."""
    import compile_reports as CR
    out = []
    for r in rows:
        r = dict(r)
        note = str(r.get("note") or "")
        r["held"] = CR.screen(note, bool(r.get("hidden"))) if note else []
        out.append(r)
    return out


def ledger_ids(lines):
    """The bench_id of every line already merged."""
    return {d.get("bench_id") for d in lines if d.get("bench_id")}


def mine_by_item(lines):
    """{(kind, key): "yes" | "no"}: which way the owner went on each item she judged."""
    out = {}
    for (kind, key), entries in BL.by_item(lines).items():
        e = entries[-1]
        if BL.who(e) == "hand" and e.get("verdict") in HERS:
            out[(kind, key)] = HERS[e["verdict"]]
    return out


def summary(rows, lines):
    """{link id: {...}}: per link, its name and role, answers, which way they went, calibration
    agreement, clashes with the owner's own judgments, and held notes."""
    hers = mine_by_item(lines)
    per = {}
    for r in rows:
        s = per.setdefault(r["link"], {"name": r.get("name") or "", "role": r.get("role") or "",
                                       "answers": 0, "sides": Counter(), "asked": 0, "agree": 0,
                                       "clash": [], "held": [], "queues": Counter()})
        if r.get("calib"):
            if r.get("side") in ("yes", "no") and r.get("hers"):
                s["asked"] += 1
                s["agree"] += r["side"] == r["hers"]
            continue
        s["answers"] += 1
        s["sides"][r.get("side")] += 1
        s["queues"][QUEUE_OF.get(r.get("kind"), "?")] += 1
        h = hers.get((r.get("kind"), r.get("key")))
        if h and r.get("side") in ("yes", "no") and h != r["side"]:
            s["clash"].append((r, h))
        if r.get("held"):
            s["held"].append(r)
    return per


def report(per, db, rows_file):
    """The summary, as lines: for the screen and for the .md beside the rows."""
    out = [f"# The shared bench: answers not merged yet, {db}", ""]
    if not per:
        return out + ["Nothing waits to be merged."]
    for link, s in sorted(per.items(), key=lambda kv: (kv[1]["role"] == "owner", kv[1]["name"].lower())):
        who = "you (your link)" if s["role"] == "owner" else f"{s['name']} ({link})"
        sides = ", ".join(f"{n} {SIDE.get(k, k)}" for k, n in sorted(s["sides"].items(), key=lambda kv: -kv[1]))
        out.append(f"- {who}: {s['answers']} answer(s) not merged" + (f" ({sides})" if sides else ""))
        if s["queues"]:
            out.append("  " + ", ".join(f"{n} {q}" for q, n in sorted(s["queues"].items())))
        if s["role"] != "owner":
            out.append(f"  agrees with yours on {s['agree']} of {s['asked']} calibration item(s)" if s["asked"]
                       else "  no calibration answer yet")
        for r, h in s["clash"][:12]:
            out.append(f"  clashes with yours: {r['kind']} {r['key']} -- you said {SIDE[h]}, "
                       f"they said {SIDE[r['side']]}")
        for r in s["held"]:
            out.append(f"  note held, not shown (bench_pull.py --show {r['id']}): " + "; ".join(r["held"]))
    out += ["", f"The rows: {rows_file}", "",
            "To merge one link's answers into review/checked.jsonl:",
            "  python3 src/checks/bench_pull.py --approve <name or id>"]
    return out


def encode(rows):
    """The rows as kept on disk: every note encoded, as compile_reports keeps a reader's words,
    so that a search of reports/ does not surface them."""
    out = []
    for r in rows:
        r = dict(r)
        r["note"] = base64.b64encode(str(r.get("note") or "").encode("utf-8")).decode("ascii")
        r["note_encoded"] = True
        out.append(r)
    return out


def decode(rows):
    out = []
    for r in rows:
        r = dict(r)
        if r.pop("note_encoded", False):
            r["note"] = base64.b64decode(r.get("note") or "").decode("utf-8")
        out.append(r)
    return out


# ---- merging -------------------------------------------------------------------------------

def local_moment(at):
    """A moment as the ledger keeps one (review.record): the laptop's own clock, to the second."""
    d = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    return d.astimezone().strftime("%Y-%m-%dT%H:%M:%S")


def entries(rows, which, lines):
    """The ledger lines one link's rows become, in the order they were given, leaving out
    calibration answers and any row already merged: (lines, ids)."""
    done = ledger_ids(lines)
    out, ids = [], []
    for r in sorted(rows, key=lambda x: x["id"]):
        if r.get("calib"):
            continue
        bid = f"{which}/{r['id']}"
        if bid in done:
            continue
        try:
            fields = json.loads(r.get("fields") or "{}")
        except ValueError:
            fields = {}
        try:
            shown = json.loads(r.get("shown") or "{}")
        except ValueError:
            shown = {}
        e = {"kind": r["kind"], "key": r["key"], "verdict": r["verdict"],
             "note": "" if r.get("held") else str(r.get("note") or ""),
             "by": "hand" if r.get("role") == "owner" else f"link:{r['link']}"}
        if fields:
            e["fields"] = fields
        e.update({"shown": shown, "at": local_moment(r["at"]), "via": "bench", "pack": r.get("pack") or "",
                  "bench_id": bid})
        out.append(e)
        ids.append(r["id"])
    return out, ids


def merge_sql(ids, merged, lines):
    """The statements that follow a merge: the answers marked merged; each queue's judged
    count raised by what the ledger gained; and every item the owner judged on the laptop
    marked elsewhere, so no one is asked it."""
    out = []
    for i in range(0, len(ids), 400):
        out.append("UPDATE judgments SET state = 'merged' WHERE state = 'kept' AND id IN ("
                   + ", ".join(str(int(x)) for x in ids[i:i + 400]) + ");")
    gained = Counter(QUEUE_OF.get(e["kind"]) for e in merged)
    for queue, n in sorted((q, n) for q, n in gained.items() if q):
        out.append(f"UPDATE queues SET judged = judged + {int(n)} WHERE queue = {sql_value(queue)};")
    for d in lines:
        if BL.who(d) == "hand" and d.get("via") != "bench" and d.get("kind") in QUEUE_OF:
            out.append(f"UPDATE items SET state = 'elsewhere', held_by = NULL, held_until = NULL WHERE "
                       f"kind = {sql_value(d['kind'])} AND key = {sql_value(d.get('key'))} AND state = 'open';")
    return "\n".join(out) + "\n"


def owner_link_sql(today):
    """(sql, token, id): the owner's own link, any earlier one turned off."""
    token = secrets.token_urlsafe(32)
    lid = "".join(secrets.choice(ID_LETTERS) for _ in range(6))
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    sql = ("UPDATE links SET state = 'off' WHERE role = 'owner';\n"
           "INSERT INTO links (id, name, token_hash, role, queues, state, made_on, daily_cap) VALUES ("
           f"{sql_value(lid)}, 'You', {sql_value(digest)}, 'owner', '[\"timing\",\"topic\",\"tag\"]', 'active', "
           f"{sql_value(today)}, NULL);\n")
    return sql, token, lid


def find_link(rows, name):
    """The link id `name` means: an id, or a name (any case); "me" is the owner's own."""
    links = {r["link"]: (r.get("name") or "", r.get("role")) for r in rows}
    if name.lower() == "me":
        hits = [k for k, (_n, role) in links.items() if role == "owner"]
    elif name in links:
        hits = [name]
    else:
        hits = [k for k, (n, _r) in links.items() if n.lower() == name.lower()]
    if len(hits) != 1:
        raise SystemExit(f"no one link with answers waiting is called {name!r}: "
                         + (", ".join(f"{n} ({k})" for k, (n, _r) in sorted(links.items())) or "none waits"))
    return hits[0]


# ---- her answers on the Your input tab -----------------------------------------------------

def asks_lines(rows, db):
    """The lines her answers become in answers.jsonl, in the order she gave them: the list's
    format's line, the entry's title and the words of the button she chose among them."""
    out = []
    for r in sorted(rows, key=lambda x: int(x["id"])):
        try:
            card = json.loads(r.get("card") or "{}")
        except ValueError:
            card = {}
        offered = card.get("answers") if isinstance(card, dict) and isinstance(card.get("answers"), dict) else {}
        title = card.get("title") if isinstance(card, dict) else None
        out.append({"id": int(r["id"]), "key": str(r["key"]), "title": str(title or r["key"]),
                    "answer": str(r["answer"]), "words": str(offered.get(r["answer"]) or SIDE.get(r["answer"], r["answer"])),
                    "note": str(r.get("note") or ""), "at": str(r["at"]), "db": db})
    return out


def message_lines(rows, db):
    """The lines her messages become in answers.jsonl, beside her answers and in their fields:
    the id "m" and the message's number, which no answer's id can be; the key and the answer
    "message"; her words in the note."""
    return [{"id": f"m{int(r['id'])}", "key": "message", "title": MESSAGE_TITLE, "answer": "message",
             "words": "Message", "note": str(r.get("note") or ""), "at": str(r["at"]), "db": db}
            for r in sorted(rows, key=lambda x: int(x["id"]))]


def is_message(d):
    return isinstance(d.get("id"), str) and MESSAGE_ID.match(d["id"]) is not None


def held_answers(path=None):
    """{(db, id): {(key, at)}}: the answers answers.jsonl holds, by their database and id, each
    with its entry's key and the moment she gave it; a line that does not read is passed over,
    a torn one ending inside a character among them."""
    path = Path(path) if path else ASKS_OUT
    have = {}
    if path.exists():
        for line in path.read_bytes().decode("utf-8", errors="replace").splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                have.setdefault((d.get("db"), d.get("id")), set()).add((d.get("key"), d.get("at")))
    return have


def in_file(d, have):
    """Whether answers.jsonl holds this answer: its database, id, key and moment, all four."""
    return (d["key"], d["at"]) in have.get((d["db"], d["id"]), ())


def clashes(lines, have):
    """The lines whose database and id the file holds for another answer (another key or
    moment): the database's answers numbered again, as a database made again numbers them."""
    return [d for d in lines if (d["db"], d["id"]) in have and not in_file(d, have)]


def cursor(db, path=None):
    """{answer, message}: the highest answer id, and the highest message's number, that
    answers.jsonl holds for `db` -- how far the laptop has read. The bench gives what is
    numbered after it, and anything not read yet whatever its number."""
    a = m = 0
    for d, i in held_answers(path):
        if d != db:
            continue
        if isinstance(i, int) and not isinstance(i, bool):
            a = max(a, i)
        elif isinstance(i, str) and MESSAGE_ID.match(i):
            m = max(m, int(i[1:]))
    return {"answer": a, "message": m}


def ends_torn(path):
    """Whether the file's last line has no line break after it: a write cut off mid-line."""
    try:
        with open(path, "rb") as fh:
            if not fh.seek(0, 2):
                return False
            fh.seek(-1, 2)
            return fh.read(1) != b"\n"
    except FileNotFoundError:
        return False


def append_asks(lines, path=None):
    """Each of `lines` the file does not hold yet (in_file) appended in order, the file made
    where it is not; the lines appended. A TORN LAST LINE (a pull killed, or a disk full,
    mid-line) is ended first, so the next answer starts a line of its own: glued to the
    fragment, it would read as no answer at all."""
    path = Path(path) if path else ASKS_OUT
    have = held_answers(path)
    new = [d for d in lines if not in_file(d, have)]
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        torn = ends_torn(path)
        with path.open("a", encoding="utf-8", newline="\n") as fh:
            if torn:
                fh.write("\n")
            for d in new:
                fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    return new


def mark_sql(ids):
    """The statements that mark answers pulled, 400 ids to one."""
    ids = sorted(int(x) for x in ids)
    return ["UPDATE ask_answers SET pulled = 1 WHERE pulled = 0 AND id IN ("
            + ", ".join(str(x) for x in ids[i:i + 400]) + ");" for i in range(0, len(ids), 400)]


def iso_now(now=None):
    """A moment as the bench keeps one (store.js iso): UTC, to the millisecond."""
    now = now or datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def read_sql(answers, messages, at):
    """The statements that record items read through wrangler as the site's read records them
    (admin.js markRead): a receipt at `at` for each that has none, 400 to a statement, and one
    line of the activity log, the manager's, saying how many."""
    out = []
    for kind, table, ids in (("answer", "ask_answers", answers), ("message", "messages", messages)):
        ids = sorted(int(x) for x in ids)
        for i in range(0, len(ids), 400):
            out.append(f"INSERT OR IGNORE INTO receipts (kind, ref, read_at) SELECT '{kind}', id, {sql_value(at)} "
                       f"FROM {table} WHERE id IN (" + ", ".join(str(x) for x in ids[i:i + 400]) + ");")
    if out:
        out.append("INSERT INTO activity (at, actor, what, ref, n) VALUES "
                   f"({sql_value(at)}, 'manager', 'read', '', {len(answers) + len(messages)});")
    return out


def said(d):
    """An item as the pull prints it: an answer's entry title and her button's words, or a
    message; when; her note."""
    when = local_moment(d['at']).replace('T', ' ')[:16]
    out = [f"- {d['title']} ({when})" if is_message(d) else f"- {d['title']}: {d['words']} ({when})"]
    return out + [f"    {line}" for line in d["note"].splitlines()]


def stamp_pull(when=None):
    """private/asks/last_pull.txt: when her input was last read, in UTC to the minute
    (2026-12-05T05:58Z) -- what the reminder at the start of each turn reads."""
    LAST_PULL.parent.mkdir(parents=True, exist_ok=True)
    LAST_PULL.write_text((when or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%MZ") + "\n",
                         encoding="utf-8", newline="\n")


class Refused(Exception):
    """What stopped a read or a write of her input or the dashboard's records, in words --
    never the key."""


@contextlib.contextmanager
def pull_lock(stale=60):
    """ONE READ OF HER INPUT AT A TIME on this laptop -- the reminder's, at every turn, beside
    a pull run by hand -- so no line is appended twice by two at once: a second is refused,
    not queued. A lock left by a read cut off lapses after `stale` seconds."""
    PULL_LOCK.parent.mkdir(parents=True, exist_ok=True)
    try:
        if time.time() - PULL_LOCK.stat().st_mtime > stale:
            PULL_LOCK.unlink()
    except OSError:
        pass
    try:
        os.close(os.open(PULL_LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise Refused("another read of your input is running") from None
    try:
        yield
    finally:
        try:
            PULL_LOCK.unlink()
        except OSError:
            pass


def numbered_again(clash, db):
    return (f"{ASKS_OUT.as_posix()} already holds " + ", ".join(f"id {d['id']}" for d in clash[:6])
            + (" and more" if len(clash) > 6 else "") + f" of {db} for other items, so the database's items were "
            "numbered again (was it made again?). Move the file aside and pull again; your input waits in the "
            "database meanwhile")


def pull_asks(a, db):
    """--asks --wrangler, and --asks --rows: her answers not pulled yet, appended to
    private/asks/answers.jsonl once each, printed, and only then marked pulled -- each only
    once the file holds its line, all four of its database, id, key and moment. An answer
    whose database and id the file holds for another answer stops the pull before anything is
    written: the database's answers were numbered again, and marking hers pulled would keep
    them from the laptop. Then, where the dashboard's tables are loaded, her messages not read
    yet in the same way, and a receipt for each item read (wrangler_messages). --rows reads
    answers from a file instead, and is a look: nothing appended, nothing marked, the
    statements the pull would send printed. review/checked.jsonl is never read or written."""
    if a.rows:
        rows = json.loads(Path(a.rows).read_text(encoding="utf-8"))
        rows = rows if isinstance(rows, list) else rows.get("results", [])
        lines = asks_lines(rows, db)
        if not lines:
            print(f"No answer of yours on the Your input tab waits to be pulled from {db}.")
            return 0
        have = held_answers()
        clash = clashes(lines, have)
        new = [d for d in lines if not in_file(d, have)]
        print(f"{len(lines)} answer(s) read from {a.rows}, for {db}; {len(new)} not in {ASKS_OUT.as_posix()} yet"
              + (f", {len(clash)} of them numbered as other answers there are" if clash else "") + ":")
        for d in lines:
            print("\n".join(said(d)))
        print(f"--rows is a look: nothing appended, and nothing marked pulled in {db}. With the database, the "
              "pull would then send:")
        for s in mark_sql({d["id"] for d in lines}):
            print("  " + s)
        return 0
    try:
        with pull_lock():
            code, marked = wrangler_answers(db)
            if code == 0:
                code = wrangler_messages(db, marked)
    except Refused as e:
        print(f"Not read: {e}.")
        return 1
    if code == 0:
        stamp_pull()
    return code


def wrangler_answers(db):
    """Her answers through wrangler, as before the dashboard: (exit code, the ids marked pulled)."""
    rows = wrangler(db, sql=ASKS_PULL)["results"]
    lines = asks_lines(rows, db)
    if not lines:
        print(f"No answer of yours on the Your input tab waits to be pulled from {db}.")
        return 0, []
    have = held_answers()
    clash = clashes(lines, have)
    if clash:
        print(f"Nothing appended and nothing marked pulled in {db}: {ASKS_OUT.as_posix()} already holds "
              + ", ".join(f"id {d['id']}" for d in clash[:6]) + (" and more" if len(clash) > 6 else "")
              + f" of {db} for other answers, so the database's answers were numbered again (was it made "
              "again?). Move the file aside and run --asks again; your answers wait in the database meanwhile.")
        return 1, []
    new = append_asks(lines)
    print(f"{len(lines)} answer(s) of yours on the Your input tab, from {db}; "
          + (f"{len(new)} appended to {ASKS_OUT.as_posix()}" if new else f"each in {ASKS_OUT.as_posix()} already") + ":")
    for d in lines:
        print("\n".join(said(d)))
    have = held_answers()
    ids = {d["id"] for d in lines if in_file(d, have)}
    lost = sorted({d["id"] for d in lines} - ids)
    try:
        for s in mark_sql(ids):
            wrangler(db, sql=s)
    except (RuntimeError, SystemExit, subprocess.SubprocessError) as e:
        print(f"They are in {ASKS_OUT.as_posix()} and NOT yet marked pulled in {db} ({e}). Run --asks again: "
              "it appends none of them twice.")
        return 1, []
    if lost:
        print(f"NOT marked pulled in {db}: {', '.join(f'id {x}' for x in lost)}, which {ASKS_OUT.as_posix()} does "
              "not hold after appending" + (f" (the other {len(ids)} are marked)" if ids else "")
              + ". Run --asks again.")
        return 1, sorted(ids)
    print(f"Marked pulled in {db}.")
    return 0, sorted(ids)


def wrangler_messages(db, answered):
    """Her messages through wrangler (the dashboard's tables, 5 December 2026), appended and
    printed as her answers are, and then a receipt for each item read -- these messages, and
    the answers just marked pulled -- with a line of the activity log, as the site's read
    writes them, so her Home says when Claude last read her input. A database made before the
    dashboard's tables is read as before them: her answers alone, and nothing more asked."""
    try:
        rows = wrangler(db, sql=MESSAGES_PULL)["results"]
    except RuntimeError as e:
        if "no such table" in str(e):
            return 0
        print(f"Your messages were not read from {db} ({e}). Run --asks again.")
        return 1
    except subprocess.SubprocessError as e:
        print(f"Your messages were not read from {db} ({e}). Run --asks again.")
        return 1
    lines = message_lines(rows, db)
    have = held_answers()
    clash = clashes(lines, have)
    if clash:
        print(f"Your messages: nothing appended and nothing marked read in {db}: {numbered_again(clash, db)}.")
        return 1
    if lines:
        new = append_asks(lines)
        print(f"{len(lines)} message(s) of yours, from {db}; "
              + (f"{len(new)} appended to {ASKS_OUT.as_posix()}" if new else f"each in {ASKS_OUT.as_posix()} already")
              + ":")
        for d in lines:
            print("\n".join(said(d)))
    have = held_answers()
    mids = sorted(int(d["id"][1:]) for d in lines if in_file(d, have))
    lost = sorted(d["id"] for d in lines if not in_file(d, have))
    try:
        for s in read_sql(answered, mids, iso_now()):
            wrangler(db, sql=s)
    except (RuntimeError, SystemExit, subprocess.SubprocessError) as e:
        print(f"Not yet marked read on your dashboard in {db} ({e}); everything above is in "
              f"{ASKS_OUT.as_posix()}. Run --asks again: it appends nothing twice.")
        return 1
    if lost:
        print(f"NOT marked read in {db}: {', '.join(lost)}, which {ASKS_OUT.as_posix()} does not hold after "
              "appending. Run --asks again.")
        return 1
    if lines:
        print(f"Marked read in {db}.")
    return 0


# ---- her input over the site: the manager's key ----------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is answered as it came, not followed: urllib would carry the Authorization
    header on to wherever one points, and the key goes to the address given alone."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def opener(*handlers):
    """urllib's opener, with every redirect refused (_NoRedirect)."""
    return urllib.request.build_opener(_NoRedirect(), *handlers)


def send(url, data, headers, timeout, via=None):
    """THE ONE TRANSPORT: `data` POSTed to `url`; (status, the body answered). A redirect, or
    any HTTP error, is its status and body, unfollowed; no network, a refused connection or a
    timeout raise one of NETWORK. preflight stands this in for (pf_bench's _bench_reader)."""
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with (via or opener()).open(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read() or b""
        except NETWORK:
            body = b""
        return e.code, body


def manager_call(base, key, body, timeout=30):
    """One action of the manager's route: (status, the JSON it answered, or {}). The key goes
    in the Authorization header alone: never in the address or the body, and never printed."""
    status, raw = send(base + MANAGER_PATH, json.dumps(body, ensure_ascii=False).encode("utf-8"),
                       {"Content-Type": "application/json", "Accept": "application/json",
                        "Authorization": f"Bearer {key}", "User-Agent": AGENT}, timeout)
    try:
        data = json.loads(raw.decode("utf-8")) if raw else {}
    except ValueError:
        data = {}
    return status, (data if isinstance(data, dict) else {})


def num(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return 0


def refusal(status, data, base):
    """Why the site said no, in words, from its status and its { why }."""
    why = str(data.get("why"))[:60] if isinstance(data, dict) and data.get("why") else ""
    if status == 401:
        return "the site does not know the key (401): has its pack been loaded?"
    if status == 403 and why == "paused":
        return "the key is paused on your Links page (403)"
    if status == 403 and why == "off":
        return "the key is turned off (403): --manager-key makes a new one"
    if status == 403:
        return "refused as a page's request would be (403)"
    if status == 404:
        return f"no bench answers at {base} (404)"
    if status == 429:
        return "the key's writes for today are spent (429)"
    if 300 <= status < 400:
        return f"the site answered a redirect ({status}), which is not followed: the key goes to {base} alone"
    if status in (400, 409):
        return f"refused ({status}{': ' + why if why else ''})"
    if status >= 500:
        return f"the bench could not answer ({status})"
    return f"the site answered {status}"


def unreachable(base, e):
    reason = getattr(e, "reason", None) or e
    return f"could not reach {base or 'the site'} ({str(reason)[:120] or type(reason).__name__})"


def site(a):
    """(base, which): the address the key goes to, and so whose database -- a preview's
    address (https://<name>.graniterecord.pages.dev) is the preview's. Anything else is refused
    before a request is made."""
    base = str(a.base or SITE["preview" if a.preview else "production"]).rstrip("/")
    if not BASE_RULE.match(base):
        raise Refused("--base is the site (https://graniterecord.org) or a preview of it "
                      "(https://<name>.graniterecord.pages.dev), and nothing else: the key goes nowhere else")
    which = "preview" if base.endswith(".graniterecord.pages.dev") else "production"
    if a.preview and which != "preview":
        raise Refused("--preview reads a preview: https://<name>.graniterecord.pages.dev")
    return base, which


def read_key(which):
    """The manager's key, from its file; never printed, never put in an error."""
    path = KEY_FILE[which]
    try:
        key = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raise Refused(f"no key at {path.as_posix()}: --manager-key makes one") from None
    except (OSError, ValueError) as e:
        raise Refused(f"{path.as_posix()} could not be read ({type(e).__name__})") from None
    if not KEY_RULE.match(key):
        raise Refused(f"{path.as_posix()} holds no key")
    return key


def fresh():
    """What a pull did, filled in as it goes, so a refusal part of the way says it too."""
    return {"lines": [], "new": [], "unread": [], "marked": 0, "more": False, "missed": []}


def https_pull(base, key, db, done, timeout=30, rounds=ROUNDS):
    """THE PULL OVER THE SITE (--asks; --brief, one round): her answers and messages the bench
    gives -- numbered after the file's cursor, and any not read yet -- appended to
    answers.jsonl once each, and only then marked read: each only once the file holds its
    line, and only those not read before. Again while the bench says there are more, up to
    `rounds`. `done` (fresh()) is filled as it goes: "lines" read, "new" appended, "unread"
    the items not read before, "marked", "more", and "missed", any not read before that the
    file does not hold after appending (so not marked). Raises Refused, or one of NETWORK."""
    seen = set()
    for _ in range(rounds):
        status, data = manager_call(base, key, {"action": "inbox", "after": cursor(db)}, timeout)
        if status != 200:
            raise Refused(refusal(status, data, base))
        answers, messages = data.get("answers"), data.get("messages")
        try:
            if not all(isinstance(r, dict) for r in answers + messages):
                raise TypeError
            lines = asks_lines(answers, db) + message_lines(messages, db)
        except (KeyError, TypeError, ValueError):
            raise Refused("the bench answered in a shape this does not read") from None
        clash = clashes(lines, held_answers())
        if clash:
            raise Refused(numbered_again(clash, db))
        added = append_asks(lines)
        done["new"] += added
        have = held_answers()
        line_of = {d["id"]: d for d in lines}
        reading = {"answers": [], "messages": []}
        for kind, rows, name in (("answers", answers, lambda r: int(r["id"])),
                                 ("messages", messages, lambda r: f"m{int(r['id'])}")):
            for r in rows:
                d = line_of[name(r)]
                if (db, d["id"]) not in seen:
                    seen.add((db, d["id"]))
                    done["lines"].append(d)
                    if r.get("unread") is True:
                        done["unread"].append(d)
                if r.get("unread") is not True:
                    continue
                if in_file(d, have):
                    reading[kind].append(int(r["id"]))
                elif d["id"] not in done["missed"]:
                    done["missed"].append(d["id"])
        marked = 0
        if reading["answers"] or reading["messages"]:
            status, got = manager_call(base, key, {"action": "read", **reading}, timeout)
            if status != 200:
                raise Refused(refusal(status, got, base))
            m = got.get("marked") if isinstance(got.get("marked"), dict) else {}
            marked = num(m.get("answers")) + num(m.get("messages"))
            done["marked"] += marked
        done["more"] = data.get("more") is True
        if not done["more"] or not (added or marked):
            break
    return done


def pull_over_site(a):
    """--asks, over the site (https_pull), said in full: each item read, what was appended and
    marked, and anything that stopped it with what to do. last_pull.txt written when it all
    went through."""
    done, base = fresh(), None
    try:
        base, which = site(a)
        db = DB[which]
        key = read_key(which)
        with pull_lock():
            https_pull(base, key, db, done)
        trouble = None
    except Refused as e:
        trouble = str(e)
    except NETWORK as e:
        trouble = unreachable(base, e)
    lines, new = done["lines"], done["new"]
    if lines:
        print(f"{len(lines)} item(s) of yours on the Your input tab, from {base}; "
              + (f"{len(new)} appended to {ASKS_OUT.as_posix()}" if new else f"each in {ASKS_OUT.as_posix()} already")
              + ":")
        for d in lines:
            print("\n".join(said(d)))
    if trouble:
        print(("Not finished" if lines else "Not read") + f": {trouble}. "
              + (f"What is above is in {ASKS_OUT.as_posix()}; " if new else "")
              + "run --asks again, which appends nothing twice, or read through wrangler meanwhile: "
                "--asks --wrangler.")
        return 1
    if done["missed"]:
        print(f"NOT marked read: {', '.join(str(x) for x in done['missed'])}, which {ASKS_OUT.as_posix()} does not "
              "hold after appending. Run --asks again.")
        return 1
    if not lines:
        print(f"Nothing new of yours on the Your input tab at {base}.")
    elif done["marked"]:
        print(f"Marked read: {done['marked']}.")
    if done["more"]:
        print("More waits than one pull reads: run --asks again.")
    stamp_pull()
    return 0


# ---- --brief: the reminder's read -----------------------------------------------------------

def clip(s, most):
    s = " ".join(str(s).split())
    return s if len(s) <= most else s[:most - 3].rstrip() + "..."


def brief_item(d):
    if is_message(d):
        return f'- Message: "{clip(d["note"], 110)}"'
    return f"- {clip(d['title'], 70)}: {clip(d['words'], 30)}" + (
        f' -- "{clip(d["note"], 60)}"' if d["note"].strip() else "")


def brief_said(done, trouble=None):
    """At most BRIEF_LINES lines: what is new -- appended now, or not read before -- or that
    nothing is, or why it was not read."""
    appended = {(d["db"], d["id"]) for d in done["new"]}
    news = list(done["new"]) + [d for d in done["unread"] if (d["db"], d["id"]) not in appended]
    if not news:
        return [f"Bench input: not read ({trouble})." if trouble else "Bench input: nothing new."]
    head = (f"Bench input: {len(news)} new, in {ASKS_OUT.as_posix()}"
            + (f"; not all marked read ({trouble})" if trouble else "") + ":")
    tail = ["More waits: bench_pull.py --asks reads the rest."] if done["more"] else []
    room = BRIEF_LINES - 1 - len(tail)
    items = [brief_item(d) for d in news]
    if len(items) > room:
        items = items[:room - 1] + [f"- ...and {len(items) - room + 1} more there."]
    return [head] + items + tail


def brief_lines(a, timeout):
    """--brief's read, one round of https_pull, and its lines. Raises nothing it can foresee."""
    done, base = fresh(), None
    try:
        base, which = site(a)
        key = read_key(which)
        with pull_lock():
            https_pull(base, key, DB[which], done, timeout=timeout, rounds=1)
    except Refused as e:
        return brief_said(done, str(e))
    except NETWORK as e:
        return brief_said(done, unreachable(base, e))
    if done["missed"]:
        return brief_said(done, f"{len(done['missed'])} not in the file after appending")
    stamp_pull()
    return brief_said(done)


def brief(a, seconds=BRIEF_SECONDS):
    """(lines, left): --brief's lines within `seconds`, whatever happens, and whether its read
    was still running then (`left`, to the process's end). Never raises."""
    out, finished = [], threading.Event()

    def work():
        try:
            out.extend(brief_lines(a, max(0.5, seconds - 0.5)))
        except BaseException as e:  # noqa: BLE001 -- the reminder never stops a turn
            out[:] = [f"Bench input: not read ({type(e).__name__})."]
        finally:
            finished.set()

    threading.Thread(target=work, name="bench-brief", daemon=True).start()
    if not finished.wait(seconds):
        return [f"Bench input: not read (no answer within {seconds:g} seconds)."], True
    return (out[:BRIEF_LINES] or ["Bench input: not read."]), False


def brief_main(argv):
    """--brief from its command line to its last line: a few lines, and 0, whatever happens --
    a bad argument, no key, no network, a refusal, a slow site."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            a = parser().parse_args(argv)
        lines, _left = brief(a)
    except BaseException as e:  # noqa: BLE001 -- even a bad argument
        lines = ["Bench input: not read ("
                 + ("an argument --brief does not take" if isinstance(e, SystemExit) else type(e).__name__) + ")."]
    try:
        print("\n".join(lines), flush=True)
    except BaseException:  # noqa: BLE001
        pass
    return 0


# ---- the manager's key, made on the laptop ---------------------------------------------------

def dashboard_schema(path=None):
    """The statements of workers/bench/schema.sql that make the dashboard's tables, as it has
    them (IF NOT EXISTS throughout), so the one wrangler command that loads a key's pack works
    on a database made before them, and changes nothing on one made after."""
    import bench_pack as BP
    text = Path(path or BP.SCHEMA).read_text(encoding="utf-8").replace("\r\n", "\n")
    out = []
    for t in DASH_TABLES:
        m = re.search(rf"^CREATE TABLE IF NOT EXISTS {t} \(.*?\n\);", text, re.S | re.M)
        if not m:
            raise SystemExit(f"workers/bench/schema.sql has no CREATE TABLE IF NOT EXISTS {t}")
        out.append(m.group(0))
        out += re.findall(rf"^CREATE INDEX IF NOT EXISTS \w+ ON {t}\([^)]*\);$", text, re.M)
    return out


def manager_key_sql(key, kid, now):
    """A key's statements: the dashboard's tables made where they are not, every earlier key
    turned off, this one kept as its SHA-256 alone, and a line of the activity log."""
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return dashboard_schema() + [
        "UPDATE manager_keys SET state = 'off' WHERE state != 'off';",
        "INSERT INTO manager_keys (id, key_hash, state, made_on) VALUES ("
        f"{sql_value(kid)}, {sql_value(digest)}, 'active', {sql_value(now.strftime('%Y-%m-%d'))});",
        "INSERT INTO activity (at, actor, what, ref, n) VALUES ("
        f"{sql_value(iso_now(now))}, 'manager', 'key.made', {sql_value(kid)}, 0);",
    ]


def make_manager_key(which, now=None):
    """--manager-key: (id, the key's file, the pack, its load copy). The key is written to its
    file alone -- a file made new, never one written over -- and never printed; the pack, in
    reports/bench/packs/<which>/ beside the others, carries its SHA-256."""
    import bench_pack as BP
    now = now or datetime.now(timezone.utc)
    path = KEY_FILE[which]
    if path.exists():
        raise SystemExit(f"{path.as_posix()} is there already. Move it aside first if a new key is wanted: "
                         "loading the new key's pack turns the old one off.")
    key = secrets.token_urlsafe(32)
    kid = "".join(secrets.choice(ID_LETTERS) for _ in range(6))
    folder = BP.OUT / which
    pack = folder / f"{now.strftime('%Y-%m-%d')}-manager-key-{kid}.sql"
    load = BP.load_path(pack)
    stmts = manager_key_sql(key, kid, now)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8", newline="\n") as fh:
        fh.write(key + "\n")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        head = [f"-- The manager's key {kid} for {DB[which]}, made {iso_now(now)}: its SHA-256 alone. The key is "
                f"in {path.as_posix()} on the laptop, and nowhere else.",
                "-- Loading this makes the dashboard's tables where they are not, turns off every key made before "
                "it, and keeps this one.",
                f"-- Load: npx wrangler d1 execute {DB[which]} --remote --file {load.as_posix()}"]
        pack.write_text("\n".join(head) + "\n\n" + "\n\n".join(stmts) + "\n", encoding="utf-8", newline="\n")
        BP.load_copy(pack)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return kid, path, pack, load


# ---- the dashboard's records, and a reply ------------------------------------------------------

def send_records(base, key):
    """--send: each file of private/admin/ that is there, the whole list of its kind, put
    fifty records to a request and then pruned to the keys it names; a line printed for each
    file. Refused: a file that is not a list of records, or names a key twice (before anything
    is sent), and a record the site refuses (nothing of its kind removed)."""
    plan = []
    for kind, name in ADMIN_FILES.items():
        path = ADMIN_DIR / name
        if not path.is_file():
            continue
        try:
            recs = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Refused(f"{path.as_posix()} does not read as JSON ({type(e).__name__}: {str(e)[:120]})") from None
        if not isinstance(recs, list) or not all(isinstance(r, dict) for r in recs):
            raise Refused(f"{path.as_posix()} is not a list of records")
        keys = [r.get("key") for r in recs]
        twice = next((k for i, k in enumerate(keys) if isinstance(k, str) and k in keys[:i]), None)
        if twice is not None:
            raise Refused(f"{path.as_posix()} names the key {twice!r} twice")
        plan.append((kind, path, recs, keys))
    if not plan:
        print(f"Nothing to send: none of {', '.join(ADMIN_FILES.values())} is in {ADMIN_DIR.as_posix()}.")
        return 0
    for kind, path, recs, keys in plan:
        written, same = [], 0
        for i in range(0, len(recs), PUT_MOST):
            status, data = manager_call(base, key, {"action": "put", "kind": kind, "records": recs[i:i + PUT_MOST]})
            if status == 400 and data.get("why") == "record":
                n = min(max(i + num(data.get("at")), 0), len(recs) - 1)
                raise Refused(f"{path.as_posix()}, record {n + 1} ({str(recs[n].get('key'))[:60]}): "
                              f"{str(data.get('field'))[:160]}. Its records from {i + 1} on were not written, and "
                              f"nothing of {path.name} was removed")
            if status != 200:
                raise Refused(f"{path.as_posix()}: {refusal(status, data, base)}")
            written += [k for k in data.get("written") or [] if isinstance(k, str)]
            same += num(data.get("same"))
        status, data = manager_call(base, key, {"action": "prune", "kind": kind, "keep": keys})
        if status != 200:
            raise Refused(f"{path.as_posix()}: sent, but nothing removed: {refusal(status, data, base)}")
        removed = [k for k in data.get("removed") or [] if isinstance(k, str)]
        print(f"{path.as_posix()}: {len(recs)} record(s); {len(written)} written, {same} unchanged"
              + (f"; removed {len(removed)}: {', '.join(removed)}" if removed else "") + ".")
    return 0


def look_records(base, key):
    """--look: the dashboard's records as the site holds them, as JSON."""
    status, data = manager_call(base, key, {"action": "look"})
    if status != 200:
        raise Refused(refusal(status, data, base))
    print(json.dumps(data, ensure_ascii=False, indent=1))
    return 0


def reply_to(base, key, item, status_word, text):
    """--reply: one item's status and the reply she reads under it, either or both."""
    m = re.fullmatch(r"(m?)([1-9][0-9]{0,15})", str(item or ""))
    if not m:
        raise Refused("--reply names an answer by its number (123) or a message by m and its number (m12)")
    if status_word is None and text is None:
        raise Refused("--reply sets --status, --text, or both")
    kind = "message" if m.group(1) else "answer"
    body = {"action": "reply", "kind": kind, "id": int(m.group(2))}
    if status_word is not None:
        body["status"] = status_word
    if text is not None:
        body["reply"] = text
    status, data = manager_call(base, key, body)
    if status == 409:
        raise Refused(f"the bench holds no {kind} {item}")
    if status == 400 and data.get("why") == "long":
        raise Refused("a reply is 2,000 characters at most")
    if status != 200:
        raise Refused(refusal(status, data, base))
    print(f"Your {kind} {item}: " + "; ".join(
        ([f"marked {'in progress' if status_word == 'progress' else 'done'}"] if status_word else [])
        + (["your reply under it"] if text is not None else [])) + ".")
    return 0


def over_site(a, what):
    """--send, --look and --reply: the address and the key, then `what`; a refusal said, and 1."""
    base = None
    try:
        base, which = site(a)
        return what(base, read_key(which))
    except Refused as e:
        print(f"Not done: {e}.")
        return 1
    except NETWORK as e:
        print(f"Not done: {unreachable(base, e)}.")
        return 1


def parser():
    ap = argparse.ArgumentParser(description="The shared bench's answers: pull, look, and merge on your word; "
                                             "and your own input on the Your input tab, read over the site.")
    ap.add_argument("--preview", action="store_true", help="the preview's database instead of production's")
    ap.add_argument("--approve", metavar="LINK", help="merge this link's answers (its name, its id, or me)")
    ap.add_argument("--withdraw", metavar="ID", help="take a link's merged lines out of every reader")
    ap.add_argument("--show", metavar="ROW", type=int, help="print one held note's words")
    ap.add_argument("--owner-link", action="store_true", help="make your own link; its address is shown once")
    ap.add_argument("--rows", metavar="FILE", help="answers from a JSON file instead of the database "
                                                   "(with --asks, a look: nothing written or marked)")
    ap.add_argument("--asks", action="store_true",
                    help="your answers and messages on the Your input tab: to private/asks/answers.jsonl, then "
                         "marked read")
    ap.add_argument("--wrangler", action="store_true",
                    help="with --asks: read the database through wrangler, when the site cannot answer")
    ap.add_argument("--base", metavar="URL", help="the site the key goes to: https://graniterecord.org (the "
                                                  "default) or a preview, https://<name>.graniterecord.pages.dev")
    ap.add_argument("--brief", action="store_true",
                    help="the reminder's read: what is new in a few lines, within five seconds; exit 0 always")
    ap.add_argument("--manager-key", action="store_true",
                    help="make the manager's key: to private/asks/manager.key, never shown; its hash to a pack")
    ap.add_argument("--send", action="store_true",
                    help="send private/admin/releases.json, roadmap.json and issues.json, each its kind's whole list")
    ap.add_argument("--look", action="store_true", help="print the dashboard's records as the site holds them")
    ap.add_argument("--reply", metavar="ID", help="an answer's number (123) or a message's (m12): with --status "
                                                  "and/or --text")
    ap.add_argument("--status", choices=STATUSES, help="with --reply: progress or done")
    ap.add_argument("--text", metavar="WORDS", help="with --reply: your reply, shown under it on her Your input tab")
    return ap


def main():
    # ANY CHARACTER PRINTS (23 November 2026). A note can hold any character and the Windows
    # console, or a pipe, is cp1252: a note with an emoji in it raised UnicodeEncodeError
    # between appending her answers and marking them pulled, so none was ever marked and every
    # later pull stopped on the same one. compile_reports.main does the same for --show.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if "--brief" in sys.argv[1:]:
        return brief_main(sys.argv[1:])
    a = parser().parse_args()
    which = "preview" if a.preview else "production"
    db = DB[which]
    on_site = [m for m, on in (("--send", a.send), ("--look", a.look), ("--reply", a.reply is not None),
                               ("--manager-key", a.manager_key)) if on]
    merging = a.approve or a.withdraw or a.show is not None or a.owner_link
    if (a.status is not None or a.text is not None) and a.reply is None:
        raise SystemExit("--status and --text go with --reply")
    if a.asks:
        if merging or on_site:
            raise SystemExit("--asks pulls your answers on the Your input tab alone: run the others on their own")
        if a.rows or a.wrangler:
            return pull_asks(a, db)
        return pull_over_site(a)
    if a.wrangler:
        raise SystemExit("--wrangler goes with --asks")
    if on_site:
        if len(on_site) > 1 or merging or a.rows:
            raise SystemExit(f"{on_site[0]} runs on its own")
        if a.manager_key:
            kid, path, pack, load = make_manager_key(which)
            print(f"A new key, {kid}, for {db}: in {path.as_posix()}, and shown nowhere.")
            print(f"Its SHA-256 is in {pack.as_posix()}. Once it is loaded the site knows this key, and every "
                  "key before it is turned off:")
            print(f"  npx wrangler d1 execute {db} --remote --file {load.as_posix()}")
            return 0
        if a.send:
            return over_site(a, send_records)
        if a.look:
            return over_site(a, look_records)
        return over_site(a, lambda base, key: reply_to(base, key, a.reply, a.status, a.text))
    if a.base:
        raise SystemExit("--base goes with --asks, --send, --look or --reply")
    import review

    if a.withdraw:
        if not LINK_ID.match(a.withdraw):
            raise SystemExit(f"{a.withdraw!r} is not a link's id (six letters and digits, as the Links page shows)")
        review.record({"kind": BL.WITHDRAW, "by": "hand", "link": a.withdraw})
        print(f"Withdrawn: no reader of {review.LEDGER.as_posix()} reads link {a.withdraw}'s lines from now on.")
        print("Turn the link off on the Links page too, if it should answer no more.")
        return 0

    if a.owner_link:
        sql, token, lid = owner_link_sql(datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        OUT.mkdir(parents=True, exist_ok=True)
        path = OUT / f"owner-{which}.sql"
        path.write_text(sql, encoding="utf-8", newline="\n")
        wrangler(db, file=path)
        path.unlink()
        print(f"Your link ({lid}) on {db}, shown this once -- keep it; only its fingerprint is kept:")
        print(f"  {SITE[which]}/bench#{token}")
        if which == "preview":
            print("  (any preview address of the site opens it: the token is the preview database's)")
        return 0

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    if a.rows:
        rows = json.loads(Path(a.rows).read_text(encoding="utf-8"))
        rows = decode(rows) if isinstance(rows, list) else rows.get("results", [])
    else:
        rows = wrangler(db, sql=PULL)["results"]
    rows = screened(rows)
    lines = BL.read(review.LEDGER)

    if a.show is not None:
        r = next((x for x in rows if x["id"] == a.show), None)
        if not r:
            raise SystemExit(f"no answer {a.show} waits to be merged")
        print(f"Answer {r['id']} ({r.get('name')}, {r['kind']} {r['key']}): its note, as typed:")
        print(r.get("note") or "(no note)")
        return 0

    per = summary(rows, lines)
    OUT.mkdir(parents=True, exist_ok=True)
    rows_file = OUT / f"pull-{which}-{stamp}.json"
    rows_file.write_text(json.dumps(encode(rows), ensure_ascii=False, indent=0), encoding="utf-8")
    said = report(per, db, rows_file.as_posix())
    (OUT / f"pull-{which}-{stamp}.md").write_text("\n".join(said) + "\n", encoding="utf-8")
    print("\n".join(said))

    if not a.approve:
        return 0
    if which != "production":
        raise SystemExit("\nNothing merged: the preview's answers are a trial, and only production's go "
                         "into the ledger.")
    link = find_link(rows, a.approve)
    merged, ids = entries([r for r in rows if r["link"] == link], which, lines)
    if not merged:
        print(f"\nNothing to merge for {per[link]['name'] or link}: every answer is in the ledger already.")
        return 0
    for e in merged:
        review.record(e)
    path = OUT / f"merge-{which}-{stamp}.sql"
    path.write_text(merge_sql(ids, merged, lines + merged), encoding="utf-8", newline="\n")
    print(f"\nAppended {len(merged)} line(s) to {review.LEDGER.as_posix()}, by "
          f"{'hand' if per[link]['role'] == 'owner' else 'link:' + link}.")
    try:
        wrangler(db, file=path)
    except (RuntimeError, SystemExit, subprocess.SubprocessError) as e:
        print(f"They are in the ledger and NOT yet marked merged in the database ({e}). Run "
              f"`npx wrangler d1 execute {db} --remote --file {path.as_posix()}` to finish; a second "
              "--approve appends none of them twice.")
        return 1
    print(f"Marked merged in {db}.")
    return 0


if __name__ == "__main__":
    if "--brief" in sys.argv[1:]:
        brief_main(sys.argv[1:])
        # THE REMINDER NEVER WAITS: the process ends here, at once and with 0, whatever its
        # read is doing. A line it was appending is ended by the next pull (append_asks), and
        # what it had not marked read is given again.
        os._exit(0)
    raise SystemExit(main())
