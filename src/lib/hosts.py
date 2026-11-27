#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-21.5
"""
One Host per server: the rules a fetcher asks it under, as data.

    import hosts
    GC = hosts.host("gc_web")             # the General Court's web server
    GC.gap("documents")                   # 15.0: seconds between two requests of that use
    GC.wait("documents", a.delay)         # one pause, jittered as the table says, never under the floor
    GC.floor()                            # 10.0: the least seconds between two requests of this host
    GC.pause(a.delay)                     # a script's own pause, raised to the floor
    GC.seconds()                          # argparse's type for --delay: a person's seconds, raised to it
    GC.begin(url, "who", allowed)         # after refusal.check(): this run's flag, and a note ahead
    GC.before(url)                        # before each request: the same, with this run's flag
    why = GC.closed(url)                  # "" or why not, for a fetcher that saves before it stops
    hosts.add_flag(ap)                    # --on-a-session-day, for one run a person decides on

WHERE THE RULES ARE. The state's sources declaration (src/sources/<state>.json,
named by state_settings.json's abbreviation) gives each host its "floor", its
"paces" and its "guards" (the sources design's step 4; the owner's answers to
its questions 7 and 8, 16 November 2026, and her pace of 25 November). This
module reads them and nothing else of the declaration, so a piece declared
wrong never stops a fetch.

  floor   the least seconds between two requests of the host, whatever is
          asked: the owner's rule of 25 November 2026 that every request to
          the General Court's web server waits at least 10 seconds after the
          one before it ("Yes, at least 10"). A row of the table may state
          its own, and one does: the weekly's committee pages, 5. Nothing
          here answers less: wait() and pause() raise what they are handed
          to it, a person's --delay under it is raised and said (seconds()),
          and a table whose row could pause for less -- its gap times the
          low end of its jitter -- is a declaration with a problem
          (problems()), which no fetcher starts under.
  paces   one row a use: the paths it asks, the seconds between two requests
          (gap) and the jitter they are multiplied by (none, or [low, high]
          for random.uniform), and the scripts that take it. The rows were
          the night's and the weekly's paces as the code held them on
          21 November 2026, and one row more, the pause fetch_archive_bills
          had not taken between its two bs2016 requests (15 s, the slowest
          any script took for that path). Since the floor (27 November 2026)
          the export, the requests' page and the calendars' lists wait 10 s
          where they waited 4 and 5, jittered upward only, and the committee
          pages 5 where they waited 2; the rows at 15 s are as they were. A
          script takes its default from its row, and a person may still pass
          --delay for one run, down to the floor and no further.
  guards  a rule that refuses a path at certain times: today one, the owner's
          rule that bill_status/legacy/bs2016/ is not asked on a session day
          -- weekdays from 7 a.m. to 7 p.m. in the state's time zone, from
          10 January to 30 June -- on the laptop and on GitHub alike, unless a
          person passes the guard's flag for that one run (their IT office's
          one standing request, made a rule of the code).

WHAT IT DOES NOT DO. It makes no request: each fetcher keeps its own request
code, its parsing and its outputs (wrap-only). It does not sleep, and it does
not know when a script last asked: wait() and pause() answer seconds, and the
script sleeps them where its own code pauses. The scripts the table does not
name keep their own pace, a number in each (--delay), and hand every pause
through pause(); preflight holds that no script that asks the General Court's
web server sleeps any other way (_host_pace_floor). It does not replace
refusal.check(), which every fetcher still calls straight after its
arguments, nor archive/.lock or GitHub's night window (refusal.py): a Host is
asked after those, before each request.

A CLEAN STOP. before() and stop() print why to stderr and leave by Closed,
a SystemExit with status CLOSED (6): never an exception a fetcher's
`except Exception` swallows and asks on regardless, and never 2, the status
every fetcher and the lane read as the address refusing. A fetcher that keeps
its work in memory saves it first, as it does before its other stops. begin()
stops nothing: an offline mode after refusal.check() asks nobody.

THE CLOCK. Aware UTC: a `now` handed in, or CLOCK (a callable) set by a test
in this process, or GRANITE_HOST_CLOCK_UTC (for a child; preflight sets it for
every check, to a Saturday afternoon outside every guard, so that no check
passes or fails by the day it runs), or the clock. Not refusal's
GRANITE_CLOCK_UTC: a check of GitHub's night window must not move the Host. The state's wall clock is read
by state_settings.utc_offset, which takes the state's hours from
state_settings.json; nothing here names a zone.
"""
import json
import os
import random
import sys
import urllib.parse

import _paths
import state_settings as ST

# The declaration the hosts are read from (src/sources/nh.json here).
FILE = _paths.ROOT / "src" / "sources" / f"{ST.STATE_ABBREVIATION.lower()}.json"

# The status a fetcher leaves by when a guard refuses it (not 2, a refusal; not
# 3, a lock or a run of failures; not 4, the stand-down's).
CLOSED = 6

# Tests: a callable returning an aware UTC datetime, used before the clock.
CLOCK = None
CLOCK_ENV = "GRANITE_HOST_CLOCK_UTC"

_READ = {}


class Closed(SystemExit):
    """A guard refused the next request: a clean stop, status CLOSED."""


def _now(now=None):
    from datetime import datetime, timezone
    if now is None and CLOCK is not None:
        now = CLOCK()
    if now is None:
        raw = os.environ.get(CLOCK_ENV, "").strip()
        if raw:
            try:
                now = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                now = None
    if now is None:
        return datetime.now(timezone.utc)
    return now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now.astimezone(timezone.utc)


def local(now=None):
    """(the state's wall-clock time, its zone's short name) at `now`."""
    from datetime import timedelta
    t = _now(now)
    hours, zone = ST.utc_offset(t)
    return (t + timedelta(hours=hours)).replace(tzinfo=None), zone


def _clock(t):
    h = t.hour % 12 or 12
    return f"{h}:{t.minute:02d} " + ("a.m." if t.hour < 12 else "p.m.")


def declared_hosts(path=None):
    """The declaration's "hosts", read once a run (raw: only the hosts are read)."""
    p = path or FILE
    if p not in _READ:
        _READ[p] = json.loads(p.read_text(encoding="utf-8"))["hosts"]
    return _READ[p]


def _is_seconds(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def problems(hosts_):
    """What is wrong with the floor, the paces and the guards of a
    declaration's hosts, as sentences; [] for nothing. sources.problems()
    reports these too."""
    out = []
    for name, h in (hosts_ or {}).items():
        if not isinstance(h, dict):
            continue
        floor = h.get("floor")
        if floor is not None and not _is_seconds(floor):
            out.append(f"host {name}: its floor is not seconds: {floor!r}")
            floor = None
        elif floor is None and h.get("paces"):
            out.append(f"host {name}: it has paces and states no floor, the least seconds "
                       "between two of its requests")
        uses = set()
        for r in h.get("paces") or []:
            u = r.get("use") if isinstance(r, dict) else None
            if not isinstance(u, str) or not u:
                out.append(f"host {name}: a pace has no use: {str(r)[:80]}")
                continue
            if u in uses:
                out.append(f"host {name}: two paces are {u}")
            uses.add(u)
            g, j = r.get("gap"), r.get("jitter", "missing")
            jittered = j is None or (isinstance(j, list) and len(j) == 2 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool) for x in j) and 0 < j[0] <= j[1])
            if not _is_seconds(g):
                out.append(f"host {name}: pace {u}'s gap is not seconds: {g!r}")
            if not jittered:
                out.append(f"host {name}: pace {u}'s jitter is not none or [low, high]: {j!r}")
            # Its own floor, where it states one (the committee pages), else the
            # host's; and no pause of the row under it: the gap at the low end
            # of its jitter.
            own = r.get("floor", floor)
            if "floor" in r and not _is_seconds(own):
                out.append(f"host {name}: pace {u}'s floor is not seconds: {own!r}")
            elif _is_seconds(g) and jittered and own is not None and g * (j[0] if j else 1) < own:
                out.append(f"host {name}: pace {u} could pause {g * (j[0] if j else 1):g} s, under "
                           f"its floor of {own:g} s")
            if not (isinstance(r.get("paths"), list) and all(isinstance(x, str) for x in r["paths"])
                    and (r["paths"] or r.get("where"))):
                out.append(f"host {name}: pace {u} names neither its paths nor where it asks")
            if not (isinstance(r.get("by"), list) and r["by"] and all(
                    isinstance(x, str) and x.endswith(".py") and "/" not in x for x in r["by"])):
                out.append(f"host {name}: pace {u} does not name the scripts that take it")
        for gd in h.get("guards") or []:
            gid = gd.get("id") if isinstance(gd, dict) else None
            ref = (gd or {}).get("refuse") if isinstance(gd, dict) else None
            ok = isinstance(gid, str) and gid and isinstance(gd.get("paths"), list) and gd["paths"] \
                and isinstance(gd.get("why"), str) and gd["why"] and isinstance(gd.get("flag"), str) \
                and gd["flag"].startswith("--") and isinstance(ref, dict)
            if ok:
                wd, fr, un, se = (ref.get("weekdays"), ref.get("from"), ref.get("until"), ref.get("season"))
                ok = (isinstance(wd, list) and wd and all(isinstance(x, int) and 0 <= x <= 6 for x in wd)
                      and all(isinstance(x, list) and len(x) == 2 and 0 <= x[0] <= 24 and 0 <= x[1] < 60
                              for x in (fr, un)) and fr < un
                      and isinstance(se, list) and len(se) == 2 and all(
                          isinstance(x, list) and len(x) == 2 and 1 <= x[0] <= 12 and 1 <= x[1] <= 31
                          for x in se))
            if not ok:
                out.append(f"host {name}: a guard does not give its id, paths, why, flag and the "
                           f"weekdays, hours and season it refuses: {str(gd)[:80]}")
    return out


class Host:
    """One server's rules: its names, its floor, its paces and its guards."""

    def __init__(self, name, spec):
        self.name = name
        self.spec = spec
        self.names = tuple(n.lower() for n in spec.get("names") or ())
        # The least seconds between two of its requests; 0 for a host that
        # declares none (only the General Court's web server does).
        self.least = float(spec.get("floor") or 0.0)
        self.paces = {r["use"]: r for r in spec.get("paces") or []}
        self.guards = list(spec.get("guards") or [])
        # This run's: whether a person passed the guards' flag, and who is asking
        # (begin sets both; before() reads them).
        self.allowed, self.who = False, ""

    # ---- paces ----------------------------------------------------------
    def row(self, use):
        """The pace table's row for `use`. KeyError where there is none."""
        if use not in self.paces:
            raise KeyError(f"{self.name} has no pace for {use!r}")
        return self.paces[use]

    def gap(self, use):
        """Seconds between two requests of `use`, before jitter."""
        return float(self.row(use)["gap"])

    def jitter(self, use):
        """(low, high) the gap is multiplied by, or None for a steady gap."""
        j = self.row(use).get("jitter")
        return tuple(j) if j else None

    def floor(self, use=None):
        """The least seconds between two requests: the host's floor, or the
        row's own where `use` names a row that states one (the weekly's
        committee pages)."""
        if use is not None:
            own = self.row(use).get("floor")
            if own is not None:
                return float(own)
        return self.least

    def wait(self, use, gap=None):
        """The seconds of one pause of `use`: `gap` (a person's --delay, or the
        table's) times random.uniform(low, high) where the row jitters, and
        never under the floor, whatever `gap` is. The caller sleeps, with its
        own clock, so a test's clock stays its own."""
        g = self.gap(use) if gap is None else gap
        j = self.jitter(use)
        return max(self.floor(use), g * random.uniform(*j) if j else g)

    def pause(self, seconds, use=None):
        """The seconds of one pause a script chose for itself -- its own
        --delay, a backoff after a failure, a governor's delay, a jitter of
        its own -- raised to the floor (the host's, or the row's own where
        `use` names one). For the scripts that keep their own pace: the
        number stays theirs, and it is never under the rule. The caller
        sleeps, as for wait()."""
        return max(self.floor(use), float(seconds))

    def seconds(self, use=None):
        """argparse's `type` for a pause flag (--delay): the seconds a person
        asks for, raised to the floor -- and said, once, on stderr -- where
        they ask for less, so that what a run prints of its pace and what it
        multiplies for a backoff are the seconds it waits. A flag that lets
        a person choose a pause never goes below the rule."""
        least, what = self.floor(use), self.spec.get("what") or self.name

        def seconds(text):
            s = float(text)
            if not s >= least:
                print(f"\nNote: a pause of {s:g} s is under the floor of {least:g} s between two "
                      f"requests to {what}: this run waits {least:g} s.\n",
                      file=sys.stderr, flush=True)
                return least
            return s
        return seconds

    # ---- guards ---------------------------------------------------------
    def path_of(self, url):
        """The path of `url` on this host, lower case, without the leading
        slash; a bare path is taken as one; None for another host's address."""
        u = urllib.parse.urlsplit(str(url))
        if u.scheme or u.netloc:
            if (u.hostname or "").lower() not in self.names:
                return None
            return u.path.lstrip("/").lower()
        return str(url).lstrip("/").lower()

    def guard_of(self, url):
        """The guard whose paths `url` falls under, or None."""
        path = self.path_of(url)
        if path is None:
            return None
        for gd in self.guards:
            if any(path.startswith(p.lower()) for p in gd["paths"]):
                return gd
        return None

    def closed(self, url, allowed=None, now=None):
        """Why `url` may not be asked now, or "" where it may. `allowed` is the
        guard's flag, passed by a person for this one run (this run's, as
        begin() was told, where it is not given)."""
        if allowed is None:
            allowed = self.allowed
        gd = self.guard_of(url)
        if gd is None:
            return ""
        t, zone = local(now)
        r = gd["refuse"]
        (m0, d0), (m1, d1) = r["season"]
        in_season = (m0, d0) <= (t.month, t.day) <= (m1, d1)
        in_hours = tuple(r["from"]) <= (t.hour, t.minute) < tuple(r["until"])
        if not (in_season and t.weekday() in r["weekdays"] and in_hours):
            return ""
        if allowed:
            return ""
        return (f"{gd['paths'][0]} is not asked on a session day: {gd['why']}. It is "
                f"{t:%A} {t.day} {t:%B} {t.year}, {_clock(t)} {zone} ({ST.TIMEZONE}); "
                f"a session day is {self.said(gd)}. Start it again after "
                f"{_clock(t.replace(hour=r['until'][0] % 24, minute=r['until'][1]))}, or on a weekend, "
                f"or pass {gd['flag']} for this one run if a person has decided to.")

    def reopens(self, url, now=None):
        """When `url` may next be asked without the flag, as an aware UTC
        time: `now` where no guard refuses it now, else the end of the
        guard's hours today (7:00 p.m. there), which is never refused."""
        from datetime import timedelta, timezone
        t0 = _now(now)
        if not self.closed(url, False, t0):
            return t0
        h, m = self.guard_of(url)["refuse"]["until"]
        t, _zone = local(t0)
        end = t.replace(hour=h % 24, minute=m, second=0, microsecond=0)
        return (end - timedelta(hours=ST.utc_offset(t0)[0])).replace(tzinfo=timezone.utc)

    def reopens_said(self, url, now=None):
        """reopens() in the state's words: "7:00 p.m. EST, Monday 15 February 2027"."""
        t, zone = local(self.reopens(url, now))
        return f"{_clock(t)} {zone}, {t:%A} {t.day} {t:%B} {t.year}"

    @staticmethod
    def said(gd):
        """A guard's refusal in words: "a weekday from 7:00 a.m. to 7:00 p.m., 10 January to 30 June"."""
        from datetime import datetime
        r = gd["refuse"]
        days = "a weekday" if sorted(r["weekdays"]) == [0, 1, 2, 3, 4] else "one of the days " + ", ".join(
            "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()[d] for d in r["weekdays"])
        f, u = (datetime(2000, 1, 1, h % 24, m) for h, m in (r["from"], r["until"]))
        (m0, d0), (m1, d1) = r["season"]
        months = "January February March April May June July August September October November December".split()
        return f"{days} from {_clock(f)} to {_clock(u)}, {d0} {months[m0 - 1]} to {d1} {months[m1 - 1]}"

    def stop(self, why, who=""):
        """Say why, and leave by Closed: a clean stop, never mid-request."""
        print(f"\n{who or 'This fetch'} stops before its next request. {why}\n",
              file=sys.stderr, flush=True)
        raise Closed(CLOSED)

    def before(self, url, who="", now=None):
        """Immediately before a request of `url`: a clean stop where a guard
        says no now (a run that began outside a guard's hours stops at the
        first request inside them), with this run's flag."""
        why = self.closed(url, None, now)
        if why:
            self.stop(why, who or self.who)

    def begin(self, url, who="", allowed=False, now=None):
        """A run begins, straight after refusal.check(): remember who is
        asking and whether a person passed the guards' flag for this run, and
        say ahead what a guard will do -- that its first request of `url`
        stops it now, or that the flag lets it ask inside the guard's hours.
        It stops nothing itself: a fetcher's offline modes (--reparse,
        --inspect, --file) come after refusal.check() in some, and ask
        nobody, so the stop is before() or closed() at the request."""
        self.allowed, self.who = bool(allowed), who
        why = self.closed(url, allowed, now)
        if why:
            print(f"\nNote: {who or 'this fetch'} stops at its first request of {self.guard_of(url)['paths'][0]}"
                  f" now. {why}\n", file=sys.stderr, flush=True)
        if allowed and self.closed(url, False, now):
            gd = self.guard_of(url)
            print(f"\nNote: {who or 'this fetch'} asks {gd['paths'][0]} on a session day, as a person "
                  f"passed {gd['flag']} for this run.\n", file=sys.stderr, flush=True)


_HOSTS = {}


def host(name, path=None):
    """The Host the declaration names `name` (gc_web, gc_sql, ...): one a
    process, so every module of a run shares its flag."""
    key = (name, path or FILE)
    if key in _HOSTS:
        return _HOSTS[key]
    hs = declared_hosts(path)
    if name not in hs:
        raise KeyError(f"no host {name} is declared in {(path or FILE).name}")
    bad = problems({name: hs[name]})
    if bad:
        raise ValueError(f"{(path or FILE).name}: " + "; ".join(bad))
    _HOSTS[key] = Host(name, hs[name])
    return _HOSTS[key]


def add_flag(ap, name="gc_web"):
    """The guards' flags on an argparse parser, each for one run a person
    decides on (--on-a-session-day: dest on_a_session_day)."""
    for gd in host(name).guards:
        ap.add_argument(gd["flag"], action="store_true",
                        help=f"ask {gd['paths'][0]} on a session day as well ({Host.said(gd)}): "
                             "for this one run, which a person has decided on")
    return ap
