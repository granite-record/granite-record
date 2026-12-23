#!/usr/bin/env python3
# GRANITE_VERSION: 2026-09-18.18
"""
Where every seat on the New Hampshire House floor goes, as a diagram.

    python3 src/pages/seating.py --check      # the layout's own arithmetic
    python3 src/pages/seating.py --svg out.svg

THE NUMBERING IS THE RECORD; THE GEOMETRY IS A DIAGRAM.

A member's seat number is a fact: it is in the General Court's own roster
(field 5 of legislators.txt, and Legislators.seatno in the database), it is
what their licence plate carries, and it decodes as division * 1000 + seat --
3084 is division 3, seat 84.

Where that seat physically sits in Representatives Hall is NOT on this disk.
The Clerk's floor plan is a scanned drawing, not coordinates. What IS on the
plan, and readable, is every row's first and last seat number, and this file
is built from that: the rows, their order, the direction each one runs, and
where the floor has an aisle. It is a schematic of the divisions, not a survey
of the room, and the page says so.

What a reader can rely on: which division a seat is in, which row of it, which
way that row runs, and the seat's number. What they cannot: true distances.

THE ARITHMETIC THAT PROVES THE DECODING

The plan's highest seat in each division is 43, 101, 119, 99 and 43 -- 405
positions. No division has a seat 13. 405 - 5 = 400, which is exactly the
number of seats in the New Hampshire House, the largest state lower chamber in
the country. That agreement is why the decoding can be trusted; --check
asserts it rather than leaving it in a comment.

A sixth "division" holds one seat, 6002, and it is not on the floor at all: it
is the Speaker's chair on the rostrum. It is drawn where the plan draws the
Speaker, and it is a seat like the other 400 rather than a label.

THE CHART IS THE PLAN TURNED HALF A CIRCLE (the person, 7 October 2026: "the
seating chart diagram can be rotated 180 degrees so that the divisions can be
listed in ascending order left to right since descending order is a bit
confusing"). The plan puts the rostrum at the foot and runs the divisions 5,
4, 3, 2, 1 from left to right, and everything below is still read off it in
those terms -- ROWS, the bearings, which way a row runs. Only the last step,
_point, turns each place about the Speaker, so the rostrum is at the top and
the divisions run 1 to 5 from left to right. A turn and not a mirror: every
seat keeps its neighbours and every row its direction round the hall. The
words are not turned with it: the captions are laid on arcs that run left to
right, so they read the right way up.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import html
import math

# The highest seat number in each division, read off the Clerk's plan. On the
# plan the divisions run left to right across the hall as 5, 4, 3, 2, 1; the
# chart is the plan turned half a circle, so on the page they run 1 to 5.
HIGHEST = {1: 43, 2: 101, 3: 119, 4: 99, 5: 43}
PLAN_LEFT_TO_RIGHT = [5, 4, 3, 2, 1]
LEFT_TO_RIGHT = [1, 2, 3, 4, 5]

# Thirteen is skipped in every division. This is not a vacancy and not a gap
# in the data: the seat does not exist, and the row closes up over it.
SKIPPED = 13

SPEAKER_SEAT = 6002

# EVERY ROW, AS THE PLAN LABELS IT: (first seat, last seat) in the order the
# row actually runs across the floor, left to right on the plan (and so right
# to left on the chart, which is the plan turned). Two facts live in each
# pair and a third in the order of the tuple.
#
# WHICH SEATS ARE IN THE ROW. Checked rather than eyed: a division's rows must
# account for exactly the seats that division has, each once. A list that
# merely summed to the right total could repeat one seat while dropping
# another, draw two members in one chair, and look perfectly fine.
#
# WHICH WAY THE ROW RUNS. The numbering snakes. 3001-3007 runs left to right,
# then 3015-3008 runs back the other way, then 3016-3023 turns again. Laying
# every row out ascending put the low number on the same side each time, which
# is neither how the seats are numbered nor what somebody holding a licence
# plate is looking for. The two corner rows of divisions 2 and 4 break the
# alternation; the plan is followed rather than the pattern.
#
# HOW DEEP THE ROW IS: front to back, the front row being nearest the Speaker.
#
# AND WHERE THE FLOOR IS INSIDE A ROW. A row can be a single run of seats,
# ((97, 94),) and so on, or SEVERAL runs with floor between them, written as
# ((97, 94), 3.5, (93, 91)) -- the number being that much floor, measured in
# seat widths.
#
# Divisions 2 and 4 each have one. Their plan labels put 4097-4094 at the far
# outer edge and 4093-4091 well inside it, with clear floor between: one row
# in two pieces, not two rows. Read as two rows it gave those divisions twelve
# where the others have eleven, and stacked the pieces radially -- which is
# what you see when the back of the hall looks wrong. Read as one gapped row
# the seats still come to 98 and 100 exactly, which is the check that settles
# it either way.
ROWS = {
    5: ((1, 4), (9, 5), (10, 17), (25, 18), (26, 34), (41, 35), (42, 43)),
    4: ((1, 6), (14, 7), (15, 22), (31, 23), (32, 41), (52, 42), (53, 64),
        (77, 65), (78, 90), ((97, 94), 3.5, (93, 91)), (98, 99)),
    3: ((1, 7), (15, 8), (16, 23), (32, 24), (33, 42), (53, 43), (54, 64),
        (76, 65), (77, 89), (103, 90), (104, 119)),
    2: ((1, 6), (14, 7), (15, 22), (31, 23), (32, 41), (52, 42), (53, 64),
        (77, 65), (78, 90), ((99, 97), 3.5, (96, 91)), (100, 101)),
    1: ((1, 4), (9, 5), (10, 17), (25, 18), (26, 34), (41, 35), (42, 43)),
}

# A ROW IS NOT ALWAYS CENTRED IN ITS DIVISION. A short row at the back of the
# hall sits where the walls put it, not in the middle of the wedge, and
# centring every one of them was the thing that made the outer rows look
# wrong. Keyed by (division, row index); the value is how far off centre the
# row sits, as a fraction of the room it has spare. Positive is toward the
# left of the plan, which is the higher bearing (and the right of the chart).
#
# THE BACK ROWS HUG THE INNER EDGE -- the side facing the middle of the hall,
# which is the corner the walls cut off. Every one of these was named:
# 5043-5042 and 5041-5035 against the edge nearest division 4; 4099-4098
# against the edge nearest division 3; 2101-2100 likewise; 1041-1035 and
# 1043-1042 against the edge nearest division 2.
#
# They are flush against it, not merely biased toward it, which is what 1.0
# means here. Divisions on the left of the plan take the negative sign and
# those on the right the positive, because the two halves mirror.
ROW_ALIGN = {
    (5, 5): -1.0, (5, 6): -1.0,
    (4, 10): -1.0,
    (2, 10): +1.0,
    (1, 5): +1.0, (1, 6): +1.0,
}

# DIVISIONS 1 AND 5 STAND AGAINST THEIR INNER EDGE, every row of them. Their
# rows run 4, 5, 7, 8, 9, 7, 2 -- growing to nine and then falling back -- so
# no pair of straight edges can bound them and stretching each row to the
# wedge would pull the four-seat front row twice as far apart as the nine-seat
# middle. Lining every row up on the inner side instead gives the block one
# straight edge, the one facing the rest of the hall, and lets the outer side
# step with the row lengths, which is what the wall does.
#
# A lean across the block was tried first and was nearly right, but left the
# inner edge wandering by a degree or so a row, and it fought the back rows,
# which are pinned to that same edge.
INNER = {5: -1.0, 1: +1.0}

# CONCENTRIC ARCS AROUND THE SPEAKER, which is what the plan draws and what a
# hemicycle is. An earlier version made each division a block of straight rows
# on its own bearing: it got the row lengths right, but the rows of
# neighbouring divisions then converged as they approached the rostrum and
# touched. Arcs cannot do that -- a row sits at one radius from the Speaker,
# so two rows of neighbouring divisions stay as far apart at the front as they
# are at the back.
CX, CY = 0.0, 0.0            # the Speaker; the drawing is shifted to fit later
A_LEFT, A_RIGHT = 178.0, 2.0  # the widest bearings the floor reaches
SEAT_R = 8.5                 # drawn radius of one seat
SPACING = SEAT_R * 2.3       # the closest two seats in a row are allowed to be

# ONE ROW SPACING FOR THE WHOLE HALL. Row k of every division is the same
# distance from the Speaker as row k of every other, so the front rows of
# divisions 2, 3 and 4 line up and so do their backs -- they have eleven rows
# each and the plan shows them level.
#
# This used to be a fixed DEPTH divided by each division's row count, which
# meant the two seven-row divisions spread their rows nearly twice as far
# apart as the eleven-row ones. On the plan they are much the same, and
# divisions 1 and 5 are simply shallower blocks: seven rows deep instead of
# eleven, ending before the others do rather than reaching the same wall with
# gaps between them.
STEP = SPACING * 1.3         # row to row, measured outward from the Speaker

# THE AISLES, AND WHY THEY ARE MEASURED AT THE FRONT. Floor between one
# division and the next, held as an angle so the blocks stay apart at every
# depth. The angle is set from a width in the FRONT row, where the radius is
# smallest and an aisle is therefore at its narrowest -- which is exactly
# where the divisions were reported to touch. Size it anywhere else and the
# front is the place it goes wrong.
AISLE_SEATS = 2.4            # aisle width at the front row, in seat widths

# THE CAPTIONS, IN ONE SIZE AND ONE STYLE (the owner, 23 December 2026: "The
# size of the font for the division and speaker labels is quite small and
# inconsistent since some are fully capitalized and others aren't"). The
# stylesheet sets them larger in the drawing's units the narrower the screen
# (app.css, --seatlab), so that they are read on a phone, where the whole
# floor is drawn at under half size: LABEL_MAX is the largest it asks for,
# and the drawing keeps room for a caption of that size.
LABEL_MAX = 38.0             # the largest type a caption is set in
LABEL_WIDE = 5.2             # "Division 1" is this many times its type's size across
LABEL_RISE = 0.72            # and its capitals this much of it tall
MARGIN = 10.0                # clear paper round everything drawn
LABEL_OUT = 20.0             # how far beyond the last row a caption begins
LABEL_UP = LABEL_MAX * LABEL_RISE   # the room the caption takes beyond that
SPEAKER_UP = 18.0            # the baseline of "Speaker", above the Speaker's seat
# DIVISIONS 1 AND 5 ARE NAMED OVER THEIR BLOCKS, on the line "Speaker" is on
# (the same day). They lie nearly flat on either side of the rostrum, so a
# caption past their last row read up one edge of the drawing and down the
# other, and took from every seat the width it stood in.
OVER = (1, 5)


def _point(r, bearing):
    """Where the place at radius r from the Speaker, on this bearing of the
    plan, is drawn.

    TURNED HALF A CIRCLE ABOUT THE SPEAKER. A bearing is measured as the plan
    is drawn -- 0 to the right of the rostrum, 180 to its left, the floor
    above it -- and every place the chart draws comes through here, which
    turns it about the Speaker: the rostrum to the top, the floor below it,
    Division 1 on the left and Division 5 on the right. Every place and no
    word: the captions are laid along arcs, and label_paths runs those left
    to right so the letters stand the right way up.
    """
    return (CX - r * math.cos(bearing), CY + r * math.sin(bearing))


def plate(seat):
    """A seat number the way it is written on a licence plate: 4-017.

    The roster stores it as one integer, 4017, which is division * 1000 +
    seat and reads as four thousand and seventeen. It is not a number in that
    sense: it is division 4, seat 17, and the plate a representative drives
    around with says 4-017. A reader holding one in their head, or looking at
    one in a car park, should not have to do the arithmetic.

    app.js carries the same function for the pages it draws, and preflight
    holds the three together -- it runs all of them on the same seats and
    compares the answers rather than the spelling, which is how the
    disagreement below was found.

    A value with no division in it -- anything under four digits -- is handed
    back as it came. There is no seat 17 without a division, and inventing
    "0-017" for one would be asserting something the roster does not say.
    """
    s = str(seat).strip()
    if not s.isdigit() or len(s) <= 3:
        return s
    return f"{s[:-3]}-{s[-3:]}"


def seats_in(division):
    """Every seat number in a division, in order, with 13 left out."""
    return [n for n in range(1, HIGHEST[division] + 1) if n != SKIPPED]


def all_seats():
    """Every seat number on the floor, as division * 1000 + n."""
    return [d * 1000 + n for d in sorted(HIGHEST) for n in seats_in(d)]


def _run(first, last):
    """One unbroken stretch of seats, in the direction the plan gives it.

    Closed up over seat 13, which does not exist rather than standing empty.
    """
    step = 1 if last >= first else -1
    return [n for n in range(first, last + step, step) if n != SKIPPED]


def _parts(division, k):
    row = ROWS[division][k]
    return row if isinstance(row[0], (tuple, list)) else (row,)


def places(division, k, gap_units=None):
    """Row k as [(offset in seat widths, seat number)], left to right on the plan.

    The offset is what lets a row carry floor inside it: seats advance one
    unit each, a gap advances by however many seat widths it is worth, and
    nothing is drawn there.

    gap_units replaces the nominal floor with that much in total, shared out
    in the proportions written down. It is how a gapped row is widened to
    reach both edges of its division WITHOUT pulling its seats apart: the
    chairs stay at the hall's spacing and the aisle between them takes up the
    slack, which is what an aisle is.
    """
    parts = _parts(division, k)
    nominal = sum(float(x) for x in parts if isinstance(x, (int, float)))
    scale = (gap_units / nominal) if (gap_units is not None and nominal) else 1.0
    out, at = [], 0.0
    for part in parts:
        if isinstance(part, (int, float)):
            at += float(part) * scale
            continue
        for n in _run(*part):
            out.append((at, n))
            at += 1.0
    return out


def _has_gap(division, k):
    return any(isinstance(x, (int, float)) for x in _parts(division, k))


def rows_of(division):
    """The rows of a division, each a list of seat numbers left to right on the plan."""
    return [[n for _, n in places(division, k)]
            for k in range(len(ROWS[division]))]


def _span(division, k):
    """How wide row k is, first seat centre to last, in seat widths."""
    p = places(division, k)
    return (p[-1][0] - p[0][0]) if p else 0.0


def _radii(division, r0):
    """Each row's distance from the Speaker, front to back.

    One ladder for the whole hall: row k is at the same radius in every
    division, so blocks with the same number of rows line up at the front and
    at the back, and a block with fewer rows is simply shallower.
    """
    return [r0 + k * STEP for k in range(len(ROWS[division]))]


def _wedge(division, r0):
    """The angle a division needs, in radians, at this front radius.

    The widest row decides, and it is not always the back row: a front row of
    six seats sitting close to the rostrum can want more angle than thirteen
    seats far behind it.
    """
    rad = _radii(division, r0)
    # Only the rows that reach both edges decide it. The short pair at the
    # back of each division does not: it is placed against a wall rather than
    # spanning the block, so letting it vote would make the wedge narrow
    # enough to crush every row in front of it.
    return max(_span(division, k) * SPACING / rad[k]
               for k in range(len(ROWS[division]))
               if (division, k) not in ROW_ALIGN)


def _aisle(r0):
    return AISLE_SEATS * SPACING / r0


def _total(r0):
    return (sum(_wedge(d, r0) for d in PLAN_LEFT_TO_RIGHT)
            + _aisle(r0) * (len(PLAN_LEFT_TO_RIGHT) - 1))


def _fit():
    """The smallest front radius at which the floor and its aisles fit.

    Solved, not set. Every term shrinks as the radius grows, so there is one
    crossing and a bisection finds it. Widening the fan is not available -- it
    is already most of a half circle -- and shrinking the seats until the
    arithmetic worked would be tuning a number until the picture stopped
    complaining, so the room grows instead.
    """
    span = math.radians(A_LEFT - A_RIGHT)
    lo, hi = 20.0, 8000.0
    for _ in range(90):
        mid = (lo + hi) / 2
        if _total(mid) <= span:
            hi = mid
        else:
            lo = mid
    return hi


def _wedges(r0):
    """{division: (centre bearing, width)} in radians, left to right on the plan."""
    aisle = _aisle(r0)
    out, at = {}, math.radians(A_LEFT)
    for i, d in enumerate(PLAN_LEFT_TO_RIGHT):
        if i:
            at -= aisle
        w = _wedge(d, r0)
        out[d] = (at - w / 2, w)
        at -= w
    return out


def _unshifted():
    """{seat: (x, y)} with the Speaker at the origin, as the chart draws them:
    the plan turned half a circle (_point)."""
    r0 = _fit()
    mids = _wedges(r0)
    pos = {}
    for d in PLAN_LEFT_TO_RIGHT:
        mid, wedge = mids[d]
        rad = _radii(d, r0)
        for k in range(len(ROWS[d])):
            r = rad[k]
            span = _span(d, k)
            align = ROW_ALIGN.get((d, k))
            if align is None and d in INNER:
                align = INNER[d]
            if align is None:
                # THE SEATS ON EACH EDGE MAKE A STRAIGHT LINE. A row reaches
                # both edges of its division, so every row's first seat sits
                # on one bounding line and its last on the other -- and those
                # lines are radial, which is to say straight.
                #
                # That is what decides the spacing, rather than the other way
                # round: the seats of a short row stand a little further apart
                # than those of a long one. Centring every row at one fixed
                # spacing inset the short rows by different amounts and made
                # both edges wander.
                if _has_gap(d, k):
                    # The chairs keep the hall's spacing and the floor between
                    # them widens to reach the edges. Stretching this row like
                    # any other pulled its seats 40% further apart than every
                    # other row in the division, which is not what an aisle
                    # does to the chairs beside it.
                    step = SPACING / r
                    nseat = len(places(d, k))
                    want = wedge / step - (nseat - 1)
                    row_places = places(d, k, gap_units=max(0.0, want))
                    first = mid + wedge / 2
                    for off, seat in row_places:
                        pos[d * 1000 + seat] = _point(r, first - step * off)
                    continue
                step = wedge / span if span else 0.0
                first = mid + wedge / 2
            else:
                # Except rows placed against something rather than spanning
                # the block: the short pair at the back of divisions 2 and 4,
                # and every row of the two sheared divisions.
                step = SPACING / r
                slack = max(0.0, wedge / step - span)
                first = mid + step * (span / 2 + align * slack / 2)
            for off, seat in places(d, k):
                pos[d * 1000 + seat] = _point(r, first - step * off)
    pos[SPEAKER_SEAT] = (CX, CY)
    return pos


def label_tops():
    """{division: x} of the captions set over their blocks (OVER), each in
    the middle of its block's width, from the Speaker's place at 0."""
    pos = _unshifted()
    out = {}
    for d in OVER:
        xs = [x for s, (x, _) in pos.items() if s // 1000 == d]
        out[d] = (min(xs) + max(xs)) / 2
    return out


def label_arcs():
    """{division: (radius, high bearing, low bearing)} for the path of each
    caption that follows its block: every division's but those in OVER.

    A CAPTION FOLLOWS ITS BLOCK. They were flat text on a point, which had two
    faults. The small one is that a straight word over a curved block looks
    stuck on. The large one is that divisions 1 and 5 lie at bearings of 4 and
    176 degrees -- very nearly flat -- so their captions sat further out
    sideways than any seat, and "Division 5" was centred at x=16 in a box
    starting at 0: cut in half, at both ends of the hall, in every render
    since the captions were added.

    On an arc just beyond the last row they hug the block instead. The two at
    the flat ends then ran vertically, as the Clerk's plan prints them, and are
    set over their blocks since 23 December 2026 (OVER).

    The radius is where the caption begins, LABEL_OUT beyond the last row; it
    takes up to LABEL_UP beyond that.
    """
    r0 = _fit()
    mids = _wedges(r0)
    out = {}
    for d in PLAN_LEFT_TO_RIGHT:
        if d in OVER:
            continue
        mid, w = mids[d]
        out[d] = (_radii(d, r0)[-1] + LABEL_OUT, mid + w / 2, mid - w / 2)
    return out


def _label_spread(r):
    """Half the angle the widest caption takes on its arc at radius r."""
    return LABEL_MAX * LABEL_WIDE / 2 / r


def _corners():
    """Every point the drawing has to enclose: the seats, each to its edge,
    and the captions at the largest they are set.

    A caption on an arc is sampled across the letters it has, rather than
    reasoned about: the outermost point of an arc is not always an end of it.
    """
    pts = [(x + ex, y + ey) for x, y in _unshifted().values()
           for ex, ey in ((-SEAT_R, 0), (SEAT_R, 0), (0, -SEAT_R), (0, SEAT_R))]
    for r, hi, lo in label_arcs().values():
        mid, half = (hi + lo) / 2, _label_spread(r)
        for k in range(9):
            pts.append(_point(r + LABEL_UP, mid - half + half * k / 4))
    for x in label_tops().values():
        for side in (-1, 1):
            pts.append((x + side * LABEL_MAX * LABEL_WIDE / 2, CY - SPEAKER_UP - LABEL_UP))
    return pts


def _shift():
    """(dx, dy) that puts the drawing's top-left corner at the margin."""
    pts = _corners()
    return (MARGIN - min(x for x, _ in pts), MARGIN - min(y for _, y in pts))


def layout():
    """{seat number: (x, y)} for all 400 floor seats, plus the Speaker."""
    dx, dy = _shift()
    return {s: (x + dx, y + dy) for s, (x, y) in _unshifted().items()}


def extent():
    """(width, height) the drawing needs, with its margins."""
    dx, dy = _shift()
    pts = _corners()
    return (max(x for x, _ in pts) + dx + MARGIN,
            max(y for _, y in pts) + dy + MARGIN)


def label_paths():
    """{division: "M x y A r r 0 0 0 x2 y2"} -- the shifted arc each caption runs on.

    LEFT TO RIGHT ACROSS THE CHART, SO THE LETTERS STAND UP. A letter on a
    path stands on the path's left-hand side as it runs, so a path run left
    to right carries its word the right way up. On the plan that was high
    bearing to low, over the top of a curve bowing upward, with the letters on
    the outside of it. Turned, it is low bearing to high, along the bottom of
    a curve bowing downward -- swept the other way, the last flag 0 where it
    was 1. The path is where the caption begins, and svg() drops the letters
    LABEL_RISE of their own size below it, so the gap between the last row and
    the tops of the letters is the same at every size they are set in.
    """
    dx, dy = _shift()
    out = {}
    for d, (r, hi, lo) in label_arcs().items():
        x1, y1 = _point(r, lo)
        x2, y2 = _point(r, hi)
        out[d] = (f"M {x1 + dx:.1f} {y1 + dy:.1f} A {r:.1f} {r:.1f} 0 0 0 "
                  f"{x2 + dx:.1f} {y2 + dy:.1f}")
    return out


def _closest(pos):
    """The distance between the two nearest seats anywhere on the floor.

    Compared within a grid of cells rather than every seat against every
    other: 400 seats is 79,800 pairs, which is fine once and wasteful inside a
    search that runs it ninety times.
    """
    cell = SPACING * 1.6
    grid = {}
    for seat, (x, y) in pos.items():
        grid.setdefault((int(x // cell), int(y // cell)), []).append((x, y))
    best = float("inf")
    for (gx, gy), here in grid.items():
        near = [q for ex in (-1, 0, 1) for ey in (-1, 0, 1)
                for q in grid.get((gx + ex, gy + ey), ())]
        for (x1, y1) in here:
            for (x2, y2) in near:
                if x1 == x2 and y1 == y2:
                    continue
                best = min(best, math.hypot(x1 - x2, y1 - y2))
    return best


def _front_aisles():
    """The floor between neighbouring divisions' FRONT rows, in drawing units.

    Measured between the actual end seats rather than inferred from the angle,
    because the angle is the thing under test.
    """
    r0 = _fit()
    mids = _wedges(r0)
    pos = _unshifted()
    ends = {}
    for d in PLAN_LEFT_TO_RIGHT:
        row = rows_of(d)[0]
        ends[d] = [pos[d * 1000 + row[0]], pos[d * 1000 + row[-1]]]
    return [math.hypot(ends[a][1][0] - ends[b][0][0], ends[a][1][1] - ends[b][0][1])
            for a, b in zip(PLAN_LEFT_TO_RIGHT, PLAN_LEFT_TO_RIGHT[1:])]


def check():
    """The arithmetic that says the seat numbering was decoded correctly."""
    positions = sum(HIGHEST.values())
    floor = sum(len(seats_in(d)) for d in HIGHEST)
    print(f"highest seat per division: {HIGHEST}")
    print(f"  numbered positions 1..N across five divisions : {positions}")
    print(f"  less the seat 13 no division has              : -{len(HIGHEST)}")
    print(f"  seats on the floor                            : {floor}")
    assert positions - len(HIGHEST) == floor
    assert floor == 400, f"the House has 400 seats, this lays out {floor}"
    print("  the New Hampshire House has                   : 400  OK")

    # THE ROWS ACCOUNT FOR THE SEATS, EACH ONCE. This is what makes ROWS a
    # reading of the plan rather than an impression of it. A row list that
    # merely summed correctly could repeat one seat while dropping another,
    # and would draw two members in one chair without looking wrong.
    for d in sorted(HIGHEST):
        got = [n for row in rows_of(d) for n in row]
        assert len(got) == len(set(got)), f"division {d} repeats a seat"
        assert sorted(got) == seats_in(d), (
            f"division {d}: its rows do not account for its seats exactly once")
    print("  every division's rows account for its seats    : OK")

    pos = layout()
    assert len(pos) == floor + 1, f"{len(pos)} placed, wanted {floor} + the Speaker"
    assert SPEAKER_SEAT in pos

    # No two seats on top of each other. An overlap in a diagram of who sits
    # where does not read as a rendering fault, it hides one member behind
    # another. Checked across divisions as well as within them, because the
    # place two blocks come closest is between them and near the front.
    near = _closest({s: p for s, p in pos.items() if s != SPEAKER_SEAT})
    w, h = extent()
    print(f"  seats placed                                  : {len(pos) - 1} + Speaker")
    print(f"  closest two seats                             : {near:.1f} "
          f"(a seat is {SEAT_R * 2:.0f} across)")
    print(f"  drawing                                       : {w:.0f} x {h:.0f}")
    assert near >= SEAT_R * 2, f"two seats are {near:.1f} apart and would overlap"

    # THE AISLES ARE STILL AISLES AT THE FRONT, which is where they are
    # narrowest and where they were reported to close up.
    aisles = _front_aisles()
    print(f"  aisles at the front row                       : "
          + ", ".join(f"{a:.0f}" for a in aisles))
    assert min(aisles) >= SEAT_R * 2.6, (
        f"two divisions come within {min(aisles):.1f} at the front, which reads "
        "as the blocks touching")

    # NOTHING IS DRAWN OUTSIDE THE BOX. The division captions were sized out
    # of the picture for several days: the viewBox was measured from the seats
    # alone, and the two captions at the flat ends of the hall sit further out
    # sideways than any seat does, so "Division 5" was centred at x=16 in a
    # box starting at 0. It looked like a rendering quirk and was arithmetic.
    dx, dy = _shift()
    sx, sy = pos[SPEAKER_SEAT]
    ends = {}
    for d, (r, hi, lo) in label_arcs().items():
        mid, half = (hi + lo) / 2, _label_spread(r)
        assert half * 2 <= hi - lo, f"division {d}'s caption is longer than its block is wide"
        ends[d] = [_point(r + up, mid + side * half) for up in (0, LABEL_UP) for side in (-1, 0, 1)]
    for d, x in label_tops().items():
        ends[d] = [(x + side * LABEL_MAX * LABEL_WIDE / 2, CY - SPEAKER_UP - LABEL_UP) for side in (-1, 1)]
    for d, pts in ends.items():
        for x, y in pts:
            assert 0 <= x + dx <= w and 0 <= y + dy <= h, (
                f"division {d}'s caption leaves the drawing at ({x + dx:.0f}, {y + dy:.0f}) "
                f"in a {w:.0f} by {h:.0f} box")
    assert sorted(ends) == [1, 2, 3, 4, 5], f"captions for divisions {sorted(ends)}"
    assert sy - SPEAKER_UP - LABEL_UP >= 0, "the word \"Speaker\" is cut off at the top"
    # On the top line the three words stay apart at their largest; "Speaker"
    # is shorter than "Division 1", whose width is taken for it.
    gap = min(abs(x) for x in label_tops().values()) - LABEL_MAX * LABEL_WIDE
    assert gap > SEAT_R, f"\"Speaker\" and a division's name are {gap:.0f} apart on the top line"
    # And no seat of a block named over its rows comes up into its name.
    top = min(y for s, (_x, y) in pos.items() if s // 1000 in OVER) - SEAT_R
    assert top - (sy - SPEAKER_UP) >= 4, "a division's name touches the seats under it"
    print(f"  captions inside the drawing                   : {len(ends)} + Speaker")

    # DRAWN TURNED: the rostrum at the top and the divisions 1 to 5 from left
    # to right (the person, 7 October 2026), each caption's arc run left to
    # right so its word stands the right way up. Blocks overlap sideways --
    # Division 2 reaches further left than Division 1's front rows -- so the
    # order is of where each block's seats are on average.
    assert all(sy < y for s, (x, y) in pos.items() if s != SPEAKER_SEAT), (
        "a seat is drawn above the Speaker, so the rostrum is not at the top")
    across = [sum(x for s, (x, _) in pos.items() if s // 1000 == d) / len(seats_in(d))
              for d in LEFT_TO_RIGHT]
    assert LEFT_TO_RIGHT == [1, 2, 3, 4, 5] and across == sorted(across), (
        f"the divisions do not run 1 to 5 from left to right: {across}")
    for d, path in label_paths().items():
        n = [float(v) for v in path.replace("M", " ").replace("A", " ").split()]
        assert n[0] < n[-2] and n[6] == 0, (
            f"division {d}'s caption runs right to left or over the top of its "
            f"arc, so its word is upside down: {path}")
    print("  the rostrum at the top, divisions 1 to 5      : left to right, captions upright")

    # Every seated member openable from the chart, the Speaker included -- the
    # rostrum was once drawn as furniture and skipped over.
    who = {s: {"name": f"Member {s}", "slug": f"m{s}", "party_code": "R"}
           for s in all_seats() + [SPEAKER_SEAT]}
    drawn = svg(who)
    assert drawn.count("data-slug=") == len(who), (
        f"{drawn.count('data-slug=')} of {len(who)} seated members are openable")
    print(f"  seats a reader can open                       : {len(who)}")
    print("")
    print("OK")
    return 0


def svg(by_seat=None, title=None, lang="en", unlisted=False):
    """The chart. by_seat maps a seat number to a dict with name/party/slug.

    Every seat is drawn whether or not somebody holds it, because an empty
    chair is a fact about the House worth showing. A seat with a member
    carries the data attributes the page's script reads; a vacant one says so
    and is not a link -- or, while `unlisted` (sitting members whose seats the
    roster does not give yet), says that no name is on file for it.

    A GROUP OF BUTTONS, AND ONE STOP FOR THE TAB KEY. The chart was
    role="img" holding 382 buttons, each its own Tab stop: an image has no
    children a screen reader is promised, and a keyboard met 382 stops
    between the chart's controls and the list under it (the audit of
    2 October 2026, M22). It is a labelled group now. Every seat is written
    out of the Tab order; the page's script (build_pages.SEATING_JS) makes one
    of them the stop and moves among them with the arrow keys. With no script
    the chart takes no stop at all, and the list under it has every member.
    """
    # IN ANOTHER LANGUAGE (the Officials page in Spanish, 25 October 2026):
    # every word the chart says is the page's language's; English as it was.
    import i18n as I
    if title is None:
        title = I.say(lang, "seat.title", "New Hampshire House seating")
    by_seat = by_seat or {}
    pos = layout()
    paths = label_paths()
    w, h = extent()
    out = [f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="seatmap" role="group" '
           f'aria-label="{I.say(lang, "seat.label", "{title}: 400 seats in five divisions", title=title)}">',
           f"<title>{title}</title>"]

    # The captions of the middle divisions ride an arc just outside each block,
    # so they curve with it; the two at the flat ends of the hall are named
    # over their blocks, on the line "Speaker" is on (OVER).
    out.append("<defs>")
    for d in paths:
        out.append(f'<path id="divarc{d}" d="{paths[d]}" fill="none"/>')
    out.append("</defs>")
    dx, _dy = _shift()
    tops = label_tops()
    line = pos[SPEAKER_SEAT][1] - SPEAKER_UP
    for d in LEFT_TO_RIGHT:
        words = I.say(lang, "seat.division", "Division {d}", d=d)
        if d in tops:
            out.append(f'<text class="seatlabel" x="{tops[d] + dx:.0f}" y="{line:.0f}" '
                       f'text-anchor="middle">{words}</text>')
        else:
            out.append(f'<text class="seatlabel"><textPath href="#divarc{d}" '
                       f'startOffset="50%" text-anchor="middle"><tspan dy="{LABEL_RISE}em">'
                       f'{words}</tspan></textPath></text>')

    for seat in all_seats():
        x, y = pos[seat]
        m = by_seat.get(seat)
        d, n = divmod(seat, 1000)
        cls = "seat" + ("" if m else " vacant")
        party = (m or {}).get("party_code") or ""
        attrs = f'data-seat="{seat}" data-div="{d}" data-n="{n}"'
        if m:
            attrs += (f' data-slug="{m.get("slug", "")}"'
                      f' data-name="{m.get("name", "")}" tabindex="-1" role="button"'
                      + "".join(f' data-{k}="{html.escape(str(m[k]))}"' for k in ("party", "dist")
                                if m.get(k)))
        label = (I.say(lang, "seat.who", "{name} — seat {plate}", name=m.get("name"),
                       plate=plate(seat)) if m
                 else I.say(lang, "seat.unlisted", "No name on file — seat {plate}", plate=plate(seat))
                 if unlisted
                 else I.say(lang, "seat.vacant", "Vacant — seat {plate}", plate=plate(seat)))
        out.append(
            f'<circle class="{cls} p-{party}" cx="{x:.1f}" cy="{y:.1f}" '
            f'r="{SEAT_R}" {attrs}><title>{label}</title></circle>')

    # THE SPEAKER IS A MEMBER, NOT FURNITURE. This was a grey box with the
    # word "Speaker" in it that the loop then skipped, so the one
    # representative whose chair is on the rostrum -- 382 hold a seat and this
    # was the 382nd -- was on the chart as a label and could not be opened
    # from it. A seat like the others now, drawn where the plan draws the
    # rostrum, with the word on the far side of it from the floor: beneath it
    # on the plan, and above it on the chart, which is the plan turned.
    sx, sy = pos[SPEAKER_SEAT]
    sp = by_seat.get(SPEAKER_SEAT)
    at = ""
    if sp:
        at = (f' data-seat="{SPEAKER_SEAT}" data-div="6" data-n="2"'
              f' data-slug="{sp.get("slug", "")}" data-name="{sp.get("name", "")}"'
              f' tabindex="-1" role="button"'
              + "".join(f' data-{k}="{html.escape(str(sp[k]))}"' for k in ("party", "dist")
                        if sp.get(k)))
    inner = (I.say(lang, "seat.speaker_who", "{name} — Speaker, on the rostrum", name=sp["name"])
             if sp else I.say(lang, "seat.speaker_chair", "The Speaker’s chair"))
    out.append(
        f'<g class="rostrumgrp"{at}>'
        f'<circle class="seat rostrum p-{(sp or {}).get("party_code", "")}'
        f'{"" if sp else " vacant"}" cx="{sx:.1f}" cy="{sy:.1f}" r="{SEAT_R}"></circle>'
        f'<text class="seatlabel" x="{sx:.0f}" y="{line:.0f}" '
        f'text-anchor="middle">{I.say(lang, "seat.speaker", "Speaker")}</text>'
        f'<title>{inner}</title></g>')
    out.append("</svg>")
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="assert the layout's arithmetic and that nothing overlaps")
    ap.add_argument("--svg", help="write the empty chart to a file, to look at")
    a = ap.parse_args()
    if a.svg:
        from pathlib import Path
        Path(a.svg).write_text(
            '<!doctype html><meta charset="utf-8">'
            '<style>body{background:#111514;margin:0}'
            '.seatmap{width:100%;height:auto}'
            '.seat{fill:#2b4a3f;stroke:#8fb3a6;stroke-width:1}'
            '.seat.vacant{fill:none;stroke:#555;stroke-dasharray:2 2}'
            '.seatlabel{fill:#ccc;font:15px sans-serif}'
            '</style>' + svg(), encoding="utf-8")
        print(f"wrote {a.svg}")
        return 0
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
