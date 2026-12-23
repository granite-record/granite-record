#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-22.2
"""
Live Now as it looks on a real day, with every stream of that day live at once.

    python3 src/checks/live_sample.py                      10 February 2026, 10:20 AM
    python3 src/checks/live_sample.py --day 2026-03-12 --at 11:30     a session day
    python3 src/checks/live_sample.py --one                the day's first stream alone

/live is empty on every evening and every day off, so nobody saw it with a
stream on it before the first day of a session. This serves the built site
from this disk on the loopback address, with the page drawn again for a past
day: that day's own calendar, and that day's own recordings from
collected/videos/ told as live where the hour given falls inside them. The
page's clock is set to that hour. On a session day the roll calls taken by
then, from the site's own record, stand in for the vote feed.

It writes nothing and asks nobody anything. Pressing Watch opens that day's
recording on YouTube, as it would the live stream; until then nothing comes
from YouTube, except with --pictures, which sends the browser to YouTube for
each still that the live site would serve from its own address
(functions/api/live/picture/).
"""
import argparse
# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import csv                                                      # noqa: E402
import datetime                                                 # noqa: E402
import http.server                                              # noqa: E402
import json                                                     # noqa: E402
import mimetypes                                                # noqa: E402
import re                                                       # noqa: E402
import urllib.parse                                             # noqa: E402

ROOT = _paths.ROOT

import build_live as BL                                         # noqa: E402
import live_gen as LG                                           # noqa: E402
import proceedings                                              # noqa: E402
import state_settings as ST                                     # noqa: E402


def utc(day, at):
    """The UTC instant of `at` (HH:MM, New Hampshire's clock) on `day`."""
    h, m = (int(x) for x in at.split(":"))
    local = datetime.datetime(day.year, day.month, day.day, h, m)
    offset = ST.utc_offset(local.replace(tzinfo=datetime.timezone.utc))
    return local - datetime.timedelta(hours=offset[0] if isinstance(offset, tuple) else offset)


def iso(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def streams(day, now, folder, one=False):
    """The Worker's streams file (workers/live/README.md) for `day` at `now`."""
    out, seen = [], set()
    for f in proceedings.video_indexes(folder):
        chamber = "H" if "_house_" in f.name else "S"
        with f.open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                m = re.search(r"(\d\d?)/(\d\d?)/(\d{4})", r.get("title") or "")
                if not m or r["video_id"] in seen or \
                        (int(m[3]), int(m[1]), int(m[2])) != (day.year, day.month, day.day):
                    continue
                seen.add(r["video_id"])
                start, end = r.get("actual_start_utc") or "", r.get("actual_end_utc") or ""
                if not start:
                    continue
                status = "upcoming" if start > iso(now) else "ended" if end and end < iso(now) else "live"
                out.append({"video": r["video_id"], "chamber": chamber, "title": r["title"], "status": status,
                            "scheduled": start, "started": None if status == "upcoming" else start,
                            "ended": end if status == "ended" else None, "embeddable": True})
    if one:
        live = [s for s in out if s["status"] == "live"]
        out = live[:1] + [s for s in out if s["status"] != "live"]
    return {"kind": "live.streams", "day": day.isoformat(), "checked": iso(now),
            "next_check": iso(now + datetime.timedelta(minutes=2)),
            "status": {"ok": True, "problem": None, "since": None}, "streams": out}


def votes(site, day, now):
    """A votes file in the live feed's shape, of the roll calls of `day` the
    site's own record holds: numbered in order and spread over the sitting,
    since the record's own clock is the House's alone."""
    term, rcs = BL.term_of(day.year), []
    f = Path(site) / "votes" / f"{term}.json"
    words = json.loads((ROOT / "src/pages/words/votes.json").read_text(encoding="utf-8"))["motions"]
    rolls = json.loads(f.read_text(encoding="utf-8")).get("rolls") or [] if f.exists() else []
    for body in "HS":
        mine = [r for r in rolls if r.get("d") == day.isoformat() and r.get("c") == body]
        for i, r in enumerate(mine):
            taken = utc(day, "10:05") + datetime.timedelta(minutes=6 * i)
            if taken > now:
                break
            bill = str(r.get("b") or "").split("/")[-1].upper().replace(" ", "")
            m = re.match(r"([A-Z]+)(\d+)$", bill)
            rcs.append({"id": r["id"], "seq": i + 1, "body": body, "taken": iso(taken),
                        "bill": f"{term}/{bill}" if m else None,
                        "bill_as_recorded": f"{m[1]} {m[2]}" if m else None,
                        "question": (words.get(r.get("mk") or "") or {}).get("motion") or r.get("q") or "", "yeas": r.get("y"), "nays": r.get("n"),
                        "docket": None, "ballots_complete": False})
    return {"kind": "live.votes", "day": day.isoformat(), "read_at": iso(now),
            "next_read_by": iso(now + datetime.timedelta(minutes=2)),
            "status": {"ok": True, "state": "reading", "problem": None, "since": None}, "rollcalls": rcs}


def handler(site, page, day, now, streams_file, votes_file, pictures=False):
    fresh = {"/live.js": "src/pages/live.js", "/live.css": "src/pages/live.css",
             "/app.js": "src/pages/app.js"}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def answer(self, body, kind, status=200):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            if path in ("/", "/live", "/live.html"):
                return self.answer(page, "text/html; charset=utf-8")
            if path == "/api/live/streams":
                return self.answer(json.dumps(streams_file).encode(), "application/json")
            if path.startswith("/api/live/votes/"):
                got = votes_file["rollcalls"] and path.endswith(day.isoformat())
                return self.answer(json.dumps(votes_file).encode() if got else b"{}", "application/json",
                                   200 if got else 404)
            m = re.fullmatch(r"/api/live/picture/([\w-]{11})", path)
            if m and not pictures:
                return self.answer(b"not found", "text/plain", 404)
            if m:
                self.send_response(302)
                self.send_header("Location", f"https://i.ytimg.com/vi/{m[1]}/mqdefault.jpg")
                self.end_headers()
                return None
            f = ROOT / fresh[path] if path in fresh else (Path(site) / path.lstrip("/"))
            if not f.suffix and not f.is_file():
                f = f.with_suffix(".html")
            inside = f.resolve().is_relative_to(Path(site).resolve()) or path in fresh
            if not (inside and f.is_file()):
                return self.answer(b"not found", "text/plain", 404)
            return self.answer(f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--site", default="site")
    ap.add_argument("--videos", default=".", help="the folder whose video indexes are read (proceedings.video_indexes)")
    ap.add_argument("--day", default="2026-02-10")
    ap.add_argument("--at", default="10:20", help="New Hampshire's clock, HH:MM")
    ap.add_argument("--one", action="store_true", help="one live stream alone")
    ap.add_argument("--pictures", action="store_true", help="YouTube's still of each recording")
    ap.add_argument("--port", type=int, default=8793)
    a = ap.parse_args()
    day = datetime.date.fromisoformat(a.day)
    now = utc(day, a.at)
    sched = BL.schedule(Path(a.site), day)
    html = BL.page_html(a.site, f"http://localhost:{a.port}", sched, day)
    # The page's clock, before any script of it runs: that day's hour, going on.
    clock = ("<script>(function(){var d=" + str(int(now.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000))
             + ",s=Date.now(),n=Date.now.bind(Date);Date.now=function(){return d+n()-s;};})();</script>")
    html = html.replace("<head>", "<head>" + clock, 1)
    assert clock in html, "the page has no head to set the clock in"
    st, vs = streams(day, now, a.videos, a.one), votes(a.site, day, now)
    n = sum(1 for s in st["streams"] if s["status"] == "live")
    if not n:
        print(f"no recording of {day} was live at {a.at}: choose another --day or --at", file=sys.stderr)
        return 1
    print(f"Live Now as of {day} {a.at}: {n} live, {len(st['streams']) - n} earlier or later, "
          f"{len(vs['rollcalls'])} roll calls. http://localhost:{a.port}/live", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", a.port),
                                    handler(a.site, html.encode("utf-8"), day, now, st, vs,
                                            a.pictures)).serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
