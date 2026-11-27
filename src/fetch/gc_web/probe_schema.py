#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-04.7
"""
Work out the shape of an NH data file without guessing.

I have been wrong twice about what a column means in these files: the docket's
first field is an LSR year rather than a session year, and the roll call
tally columns mean different things in the House and Senate. Guessing produces
confidently wrong output, which is worse than no output. So: run this, paste me
what it prints, and I will write the parser against the real thing.

    python3 src/fetch/gc_web/probe_schema.py --dir .
    python3 src/fetch/gc_web/probe_schema.py --file legislators.txt

Downloads the files it does not find locally. Standard library only.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import re
import time
import urllib.request
from collections import Counter

import hosts
import refusal

# The General Court's web server: its guards (src/lib/hosts.py, the declaration's).
GC = hosts.host("gc_web")

BASE = "https://gc.nh.gov/dynamicdatadump/"

WANTED = ["legislators.txt", "LsrSponsors.txt", "SubjectCodes.txt", "Committees.txt",
          "HouseDistricts.txt", "Counties.txt", "GeneralCodes.txt",
          "BodyStatusCodes.txt", "RollCallHistory.txt", "LSRs.txt"]

DATE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}")
BILL = re.compile(r"^(HB|SB|CACR|HR|SR|HCR|SCR|HJR)\s?\d+$", re.I)


def guess(vals):
    """Name the likely role of a column from its values."""
    vals = [v for v in vals if v != ""]
    if not vals:
        return "always empty"
    u = len(set(vals))
    tags = []
    if all(DATE.match(v) for v in vals):
        tags.append("date/time")
    elif all(re.fullmatch(r"-?\d+", v) for v in vals):
        lo, hi = min(int(v) for v in vals), max(int(v) for v in vals)
        tags.append(f"integer {lo}..{hi}")
        if 1900 < lo and hi < 2100:
            tags.append("maybe a year")
    if all(BILL.match(v) for v in vals):
        tags.append("bill number")
    if all(v in ("H", "S") for v in vals):
        tags.append("chamber H/S")
    if all(v.upper() in ("R", "D", "I", "L", "U") for v in vals):
        tags.append("maybe party")
    if u == 1:
        tags.append(f"constant {vals[0]!r}")
    elif u == len(vals):
        tags.append("unique (likely a key)")
    elif u <= 12:
        tags.append(f"{u} distinct: " + ", ".join(sorted(set(vals))[:8]))
    lens = [len(v) for v in vals]
    tags.append(f"len {min(lens)}-{max(lens)}")
    return "; ".join(tags)


def probe(path, sample=400):
    print("\n" + "=" * 72)
    print(path.name)
    print("=" * 72)

    raw = path.read_bytes()
    print(f"size: {len(raw):,} bytes")

    text = raw.decode("utf-8-sig", errors="replace")
    lines = [l for l in text.splitlines() if l.strip()]
    print(f"lines: {len(lines):,}")
    if not lines:
        return

    delim = "|" if lines[0].count("|") else ("\t" if lines[0].count("\t") else ",")
    print(f"delimiter: {delim!r}")

    widths = Counter(l.count(delim) + 1 for l in lines)
    print(f"field counts: {dict(widths.most_common(5))}")
    ncols = widths.most_common(1)[0][0]

    rows = [l.split(delim) for l in lines[:sample] if l.count(delim) + 1 == ncols]

    # Header row?
    first = rows[0]
    looks_header = all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_ ]*", c.strip() or "x")
                       for c in first) and not any(DATE.match(c) for c in first)
    if looks_header:
        print(f"first row looks like a HEADER: {first}")
        rows = rows[1:]

    print(f"\n{'col':>4}  {'sample value':<38} inferred")
    print("-" * 72)
    for i in range(ncols):
        vals = [r[i].strip() for r in rows]
        shown = next((v for v in vals if v), "")
        if len(shown) > 36:
            shown = shown[:33] + "..."
        print(f"{i:>4}  {shown:<38} {guess(vals)}")

    print("\nfirst 3 rows verbatim:")
    for l in lines[:3]:
        print("  " + (l if len(l) < 200 else l[:197] + "..."))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--file")
    ap.add_argument("--no-download", action="store_true")
    a = ap.parse_args()
    # It downloads from gc.nh.gov/dynamicdatadump/ whatever it does not find
    # here, so a standing refusal, and GitHub's night on a stood-down laptop,
    # stop it -- unless --no-download says it will ask nobody.
    if not a.no_download:
        refusal.check("The schema probe")
        GC.begin(BASE, "The schema probe")

    d = Path(a.dir)
    targets = [Path(a.file)] if a.file else [d / n for n in WANTED]

    dropped = asked = 0
    for t in targets:
        if not t.exists():
            if a.no_download:
                print(f"missing: {t.name}")
                continue
            # One file after another from one server: each but the first waits
            # the Host's floor (27 November 2026; there was no pause at all).
            if asked:
                time.sleep(GC.floor())
            asked += 1
            try:
                print(f"downloading {t.name}...", file=sys.stderr)
                urllib.request.urlretrieve(BASE + t.name, t)
            except Exception as e:
                print(f"\ncould not fetch {t.name}: {e}")
                # A REFUSAL IS RECORDED AND ENDS THE PROBE (7 October 2026):
                # one, or the second dropped connection, as every fetcher
                # reads them. This went on to ask for the next file.
                kind = refusal.classify(e)
                dropped += kind == "dropped"
                if kind == "refused" or dropped >= 2:
                    refusal.note("probe_schema", f"{type(e).__name__}: {e} on {t.name}")
                    print("\nREFUSED. Stopping, and refusal.py now holds one for 24 hours;"
                          "\npython3 netcheck.py says what kind it is without making it "
                          "worse.")
                    sys.exit(2)
                continue
            # The block page served as a 200 is a refusal too, and is not a
            # data file: it is taken off rather than read as one.
            with open(t, encoding="utf-8", errors="replace") as fh:
                head = fh.read(4000)
            if refusal.classify(body=head) == "refused":
                t.unlink()
                refusal.note("probe_schema", f"the firewall's block page, with a 200, on {t.name}")
                print(f"\nREFUSED: the block page, served as {t.name}. Stopping, and "
                      "refusal.py now holds one for 24 hours.")
                sys.exit(2)
        try:
            probe(t)
        except Exception as e:
            print(f"\nfailed to read {t.name}: {e}")

    print("\n" + "=" * 72)
    print("Paste this whole output back and I will write the parsers against it.")
    print("The ones that matter most: legislators.txt and HouseDistricts.txt for")
    print("the town lookup, LsrSponsors.txt for sponsor search, SubjectCodes.txt")
    print("for topic browse, and RollCallHistory.txt for how each member voted.")


if __name__ == "__main__":
    main()
