#!/usr/bin/env python3
# GRANITE_VERSION: 2026-11-23.1
"""Bills the topic model left Miscellaneous, placed where their tags and its own first choice agree.

    python3 src/parse/topic_tags.py --apply                   # the topic step: the model, then this pass
    python3 src/parse/topic_tags.py --score                   # what it is worth, held out; writes nothing
    python3 src/parse/topic_tags.py --score --requests        # the same for a bill request's title tags
    python3 src/parse/topic_tags.py --bill 2015-2016 HB315    # what decided one bill

THE OWNER, 23 November 2026: "a light pass on improving the matching of bills and LSRs currently
labeled as miscellaneous to existing topics to improve search results." Existing topics only, and
only Miscellaneous moves: a topic the General Court gave, or one the model gave, is never changed
here (topic_model.apply stops a pass that changes one, and writes nothing).

WHO IS MISCELLANEOUS, on the record of 19 November 2026: 2,370 bills, every one the topic model's
answer below its floor and none the General Court's. 1,951 carry an older subject code of the
General Court's that data/subjects.json has no name for (official_topics.unnamed), 347 are
constitutional amendments it filed under CACR, which the site retired on 18 November 2026, and 72
have no code at all. 1,701 of them carry a tag (corrections/tags.json).

THE RULE, ONE SENTENCE. A bill the model declined takes the model's own first choice where every
tag it carries that LEANS leans to that topic, and at least one does; a tag leans where at least
MIN_SHARE (70%) of the at least MIN_BILLS (10) bills that carry it, among the bills the General
Court coded that the model ALSO declined, are filed under one topic.

LEARNED, NOT WRITTEN. Nothing here says which tag goes with which topic: that is read off the
General Court's own codes, through the names the model answers in (topic_model.remap_gold), as
topics.py's rule asks ("learning the words from the authority's own labelling ... the evidence is
theirs"). The two signals are the ones the record already has: the tags, as evidence of a topic,
and the model's near-misses, its first choice below its floor.

IN REGIME. A tag's lean is learned from the coded bills the model declined, not from every coded
bill, because a tag leans differently among the bills a title and a text do not settle: "courts
and judges" is Courts and Procedure for 67% of its 807 coded bills and for 82% of the 444 the model
declined; "prescription drugs" 45% and 72% Occupational Regulation.

WHAT IT IS WORTH, measured with each test bill's own term left out of the evidence (--score), in
the site's categories (topic_vocabulary.vocabulary_of of the answer, against the same of the
General Court's code), on the 6,342 archived bills the General Court coded and the model declined:

    this rule                                      550 of 613 right   89.7%   9.7% of them placed
      scored on 1989-1990, 1993-1994, ... (every other term)   253 of 292   86.6%
      scored on 1991-1992, 1995-1996, ...                      297 of 321   92.5%
    the model at its own floor, the archive's coded bills    14,625 of 17,654   82.8%
    the model below its floor, its first choice alone         2,630 of 6,342     41.5%

The published model's 82.8% (81.5% with text and 75.1% without on its own held-out half,
topic_model's docstring) is under the owner's floor of 85% (BAR), so 85% is the bar; apply()
measures the rule this way on every run and places nothing where it falls under the bar or under
the model's own precision, or rests on fewer than MIN_MEASURED placements. 70% is the lowest lean
at which both sets of terms clear it.

MEASURED AND NOT ON, so they are not tried again (same test bills, same leaving out; --score prints
the first four):

    agreement as here, at a lean of 60%                 84.6% of 13.7%; 83.4% on the first set
    agreement as here, at a lean of 80%                 87.5%, but 5.6% placed: half as many
    the tags alone, in regime, a lean of 70%            80.9% of 20.6%
    two tags or more alone, in regime, 70%              86.8%, but 2.6% placed: six bills move
    the tags alone, a lean over every coded bill        76.7% at 80% (5.8% placed), 69.1% at 70%
    agreement with a lean over every coded bill         84.2% at 60%, 81.8% at 70%
    the decision's own precision (a tag and a first
      choice together, in regime)                       at most 85.7% (84.0% on the first set)
    a naive product of the tags' odds                   at most 75.9%

WHAT IT MOVES on that record: 41 of the 2,370 -- Housing 18, Occupational Regulation 6, Banking
and Finance 5, Transportation and Highways 4, Courts and Procedure 3, and Elections, Taxes - State,
Gambling, Insurance and Crimes and Criminal Procedure one each; 28 House bills, 7 Senate bills,
5 constitutional amendments and a joint resolution, all of 1989 to 2020. Little, and honestly so:
669 of the 2,370 carry no tag, 1,453 carry none that leans, 201 lean away from the model's first
choice.

A BILL REQUEST'S TITLE TAGS PLACE NONE (--score --requests; request_topics.py's docstring).

THE TAGS ARE THE RULES' OWN ANSWER (tag_rules.tag_bill), read with no topic, so none is dropped for
repeating one, and capped at nothing: the tags a bill carries whatever topic it is given. Each
bill's answer is kept in the build's cache (build_cache.py, .build_cache/topic_tags.json.gz) by the
registry's bytes, the bill's term, number, title and text, and the code that reads them, since the
rules take about 20 ms a bill: some 8,700 bills, three minutes cold on the laptop (the step four
minutes, against one warm), and a night on which neither the registry nor a bill moved works out
none.

`why` is the file's flat list of short strings, as the model's is: "tagged Landlord and tenant",
"the model's first choice". `margin` is left as the model wrote it, its confidence in that first
choice, and `source` and the site's topic_by are the model's, as every answer of this site's is.

No network, and no file written but topics_assigned.json (through topic_model.apply) and the cache.
"""

# The bootstrap: _paths.py, found above this file, puts every code folder on the import path.
import sys
from pathlib import Path
sys.path += [str(p) for p in Path(__file__).resolve().parents if (p / "_paths.py").is_file()][:1]
import _paths  # noqa: E402,F401

import argparse
import collections
import inspect
import json
import time

import topic_model as TM
import tag_rules as TR

base = TM.base
MISC = TM.MISC

# THE RULE'S TWO BARS (the docstring): a tag leans where at least MIN_SHARE of the at least MIN_BILLS
# coded bills the model declined that carry it are filed under one topic.
MIN_SHARE = 0.7
MIN_BILLS = 10
# THE PRECISION A PLACEMENT MUST HAVE, held out (the owner's brief, 23 November 2026: at least what the
# model achieves at its own floor, and never below 85%), and the fewest held-out placements that
# measure it.
BAR = 0.85
MIN_MEASURED = 100
# The build's cache of each bill's tags (build_cache.py).
CACHE_NAME = "topic_tags"


# ------------------------------------------------------------------- the tags

def raw_tags(rules, term, bid, title, text):
    """{tag id: the evidence that attached it} for one bill: the rules' own answer (tag_rules), read
    with no topic and capped at nothing."""
    eb = TR.engine_bill(term, bid, title, text, "")
    return {tid: v["why"] for tid, v in TR.tag_bill(rules, eb, topic="")["tags"].items()}


# raw_tags as this file writes it, read once: part of the cache's key (signature).
_RAW_TAGS = inspect.getsource(raw_tags)


def signature():
    """The code a kept answer was worked out by: tag_rules and what it imports (build_cache.signature)
    and raw_tags as written here -- not the whole of this file, whose other imports (official_topics
    and the eleven modules it reads) have nothing to do with a bill's tags."""
    import build_cache as BC
    return BC.digest(BC.signature("tag_rules.py"), _RAW_TAGS)


def bill_tags(rows, doc, folder=None, save=True):
    """{(term, bill): raw_tags} for rows [(term, bill, title, text)], `doc` in_force()'s. Each answer is
    kept in the build's cache by the registry's bytes, the bill's term, number, title and text and
    signature(); `folder` is the cache's (None: the build's own), and save=False keeps nothing."""
    import build_cache as BC
    sig = signature()
    kept = BC.load(CACHE_NAME, sig, folder)
    rules = TR.compile_registry(doc["tags"])
    used, out = {}, {}
    for term, bid, title, text in rows:
        key = BC.digest(sig, doc["digest"], term, bid, title or "", text or "")
        got = kept.get(key)
        if not isinstance(got, dict):
            got = raw_tags(rules, term, bid, title, text)
        used[key] = got
        out[(term, bid)] = got
    if save:
        BC.save(CACHE_NAME, sig, used, folder)
    return out


# --------------------------------------------------------------- the evidence

def label_of(rec, bid, term, current, codes, names):
    """The topic the General Court filed a bill under, in the names the model answers in (space B,
    topic_model.remap_gold), or "": the record's own subject in the current term, the official code's
    name in an archived one (official_topics, as the site's build reads it), and "" for none, for a code
    with no name and for a name the site retired (CACR, Regular Meeting)."""
    import official_topics as OT
    name = rec.get("subject") or ""
    if not name and term != current:
        name = names.get(OT.official_of(rec, bid, codes)) or ""
    if not name or name in TM.RETIRED:
        return ""
    g = TM.remap_gold(name, {**rec, "bill": rec.get("bill") or bid})
    return "" if g in TM.RETIRED else g


def learn(examples):
    """{tag: Counter(topic)} from [(tags, topic)]."""
    ev = collections.defaultdict(collections.Counter)
    for tags, topic in examples:
        for t in tags:
            ev[t][topic] += 1
    return ev


def lean(ev, tag):
    """(the topic most of a tag's bills are filed under, the share they are, how many bills): (None,
    0.0, 0) for a tag no bill taught."""
    c = ev.get(tag)
    if not c:
        return None, 0.0, 0
    n = sum(c.values())
    top, k = max(c.items(), key=lambda kv: (kv[1], kv[0]))
    return top, k / n, n


def leaning(tags, ev, share=MIN_SHARE, bills=MIN_BILLS):
    """[(tag, topic, share, n)] for each of `tags` that leans: at least `share` of the at least `bills`
    bills that taught it are filed under one topic."""
    out = []
    for t in tags:
        top, sh, n = lean(ev, t)
        if top is not None and n >= bills and sh >= share:
            out.append((t, top, sh, n))
    return out


def decide(tags, first, ev, share=MIN_SHARE, bills=MIN_BILLS):
    """(topic, the tags that lean) for a bill the model declined whose first choice was `first`: `first`
    where every tag of `tags` that leans leans to it and one does, and "" otherwise."""
    got = leaning(tags, ev, share, bills)
    if not first or not got or any(x[1] != first for x in got):
        return "", got
    return first, got


def held_out(examples, firsts, site_of, share=MIN_SHARE, bills=MIN_BILLS, alone=0, terms=None):
    """(right, placed, of how many) for the rule over `examples` [(term, key, tags, label)], the coded
    bills the model declined, each decided on the evidence of the OTHER terms' bills alone and scored
    in the site's categories: site_of(key, name). `firsts` is {key: the model's first choice}. `alone`,
    for two of the rules measured and not on: the topic the leaning tags agree on, with no first
    choice, where at least `alone` of them lean. `terms`, where given, are the only terms scored; the
    evidence is still every other term's."""
    own = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for term, _k, tags, label in examples:
        for t in tags:
            own[term][t][label] += 1
    total = collections.defaultdict(collections.Counter)
    for by_tag in own.values():
        for t, c in by_tag.items():
            total[t].update(c)
    right = placed = scored = 0
    for term, key, tags, label in examples:
        if terms is not None and term not in terms:
            continue
        scored += 1
        ev = {}
        for t in tags:
            c = total[t].copy()
            c.subtract(own[term].get(t, {}))
            ev[t] = +c
        topic, leans = decide(tags, firsts.get(key), ev, share, bills)
        if alone:
            tops = {x[1] for x in leans}
            topic = next(iter(tops)) if len(tops) == 1 and len(leans) >= alone else ""
        if topic:
            placed += 1
            right += site_of(key, topic) == site_of(key, label)
    return right, placed, scored


def why_for(leans, doc):
    """The `why` of a placement: each tag that leans by its name, and the model's first choice."""
    reg = doc["tags"]
    return [f"tagged {(reg.get(t) or {}).get('name') or t}" for t, *_ in leans] + \
        ["the model's first choice"]


# ------------------------------------------------------------------- the pass

def sort_answers(out, bills, codes, subjects):
    """({key: the General Court's topic} for the answered bills it coded; [key] for the Miscellaneous
    answers of the bills it did not, which the site shows Miscellaneous), keys (term, bill). A
    Miscellaneous answer the site's vocabulary files elsewhere -- a housing, study or cannabis title
    (topic_vocabulary.vocabulary_of) -- is not Miscellaneous on the site, and not here."""
    import official_topics as OT
    import topic_vocabulary as TV
    names = OT.names_of(subjects)
    current = max(bills) if bills else ""
    labels, todo = {}, []
    for term, got in out.items():
        for bid, row in got.items():
            rec = bills[term][bid]
            lab = label_of(rec, bid, term, current, codes, names)
            if lab:
                labels[(term, bid)] = lab
            elif row["subject"] == MISC and TV.vocabulary_of(MISC, rec, bid, term) == MISC:
                todo.append((term, bid))
    return labels, todo


def measured(out, firsts, bills, labels, tags):
    """(the rule's (right, placed, of), the model's (right, placed)), both on the bills the General Court
    coded, in the site's categories: the rule held out on the ones the model declined, the model at its
    own floor on the ones it placed."""
    import topic_vocabulary as TV

    def site_of(key, name):
        t, b = key
        return TV.vocabulary_of(name, bills[t][b], b, t)
    declined = [k for k in labels if out[k[0]][k[1]]["subject"] == MISC]
    rule = held_out([(k[0], k, tags.get(k) or {}, labels[k]) for k in declined], firsts, site_of)
    placed = [k for k in labels if out[k[0]][k[1]]["subject"] != MISC]
    model = (sum(1 for k in placed if site_of(k, out[k[0]][k[1]]["subject"]) == site_of(k, labels[k])),
             len(placed))
    return rule, model


def place(out, firsts, bills, texts, doc, codes, subjects, folder=None, say=print):
    """The pass topic_model.apply calls once every term has its answers (its `after`): each Miscellaneous
    answer of a bill the General Court did not code takes the model's first choice where decide() says
    so, on the evidence of the coded bills the model declined -- and only where the rule, measured on
    those bills as --score measures it, clears the bar. Returns {term: how many it placed}."""
    import topic_vocabulary as TV
    labels, todo = sort_answers(out, bills, codes, subjects)
    declined = [k for k in labels if out[k[0]][k[1]]["subject"] == MISC]
    if not declined or not todo:
        say(f"  the tags' pass: {len(declined):,} coded bills the model declined to learn from and "
            f"{len(todo):,} Miscellaneous to place, so none placed")
        return {}
    keys = declined + todo
    tags = bill_tags([(t, b, bills[t][b].get("title"), texts.get(t, {}).get(b, "")) for t, b in keys],
                     doc, folder)
    (right, n_placed, n), (m_right, m_placed) = measured(out, firsts, bills, labels, tags)
    model_p = m_right / m_placed if m_placed else 0.0
    bar = max(BAR, model_p)
    rule_p = right / n_placed if n_placed else 0.0
    said = (f"held out {right:,} of {n_placed:,} right ({100 * rule_p:.1f}%) on the {n:,} coded bills the "
            f"model declined; the model at its floor {100 * model_p:.1f}%; the bar {100 * bar:.1f}%")
    if n_placed < MIN_MEASURED or rule_p < bar:
        say(f"  the tags' pass placed nothing: {said}. The model's answers stand; "
            "python3 src/parse/topic_tags.py --score says why")
        return {}
    ev = learn((tags[k], labels[k]) for k in declined)
    code_of = base.codes()
    moved = collections.Counter()
    by_topic = collections.Counter()
    for k in todo:
        topic, leans = decide(tags.get(k) or {}, firsts.get(k), ev)
        if not topic:
            continue
        site = TV.vocabulary_of(topic, bills[k[0]][k[1]], k[1], k[0])
        if not site or site == MISC:
            continue
        out[k[0]][k[1]].update(subject=topic, why=why_for(leans, doc),
                               subject_code=TM.ADDED_CODES.get(topic) or code_of.get(topic) or TM.MISC_CODE)
        moved[k[0]] += 1
        by_topic[site] += 1
    say(f"  the tags' pass placed {sum(moved.values()):,} of {len(todo):,} Miscellaneous bills where their "
        f"tags and the model's first choice agree ({said})"
        + (": " + ", ".join(f"{t} {c}" for t, c in by_topic.most_common()) if by_topic else ""))
    return dict(moved)


def inputs():
    """(the registry in force, the official codes, data/subjects.json), each or what is missing said."""
    import official_topics as OT
    doc = TR.in_force()
    codes = OT.read_codes() if doc else {}
    subjects = json.loads(base.SUBJECTS.read_text(encoding="utf-8")) if base.SUBJECTS.exists() else {}
    if not doc:
        return None, codes, subjects, "no tag registry in force (corrections/tags.json)"
    if not codes:
        return doc, codes, subjects, "no official codes on this machine (db/past), so nothing to learn from"
    return doc, codes, subjects, ""


def apply(folder=None):
    """The topic step: topic_model's answers in the site's vocabulary (--apply --space B), then the pass."""
    doc, codes, subjects, missing = inputs()
    if missing:
        print(f"  {missing}: no Miscellaneous bill is placed by its tags")
        return TM.apply("B")
    return TM.apply("B", after=lambda out, firsts, bills, texts: place(
        out, firsts, bills, texts, doc, codes, subjects, folder))


# ------------------------------------------------------------------ the measuring

class _Answered(Exception):
    """Raised by the pass score() hands topic_model.apply, so that it writes nothing."""


def answered():
    """(out, firsts, bills, texts) as topic_model.apply has them when the pass is called: every answer of
    the published model, and nothing written."""
    got = {}

    def grab(out, firsts, bills, texts):
        got.update(out=out, firsts=firsts, bills=bills, texts=texts)
        raise _Answered
    try:
        TM.apply("B", after=grab)
    except _Answered:
        pass
    return got["out"], got["firsts"], got["bills"], got["texts"]


def score():
    """The docstring's table, from the record on disk: the model at its floor and below it, the rule held
    out and on each of the two sets of terms, the rules measured beside it and not on, and what it moves."""
    import topic_vocabulary as TV
    doc, codes, subjects, missing = inputs()
    if missing:
        sys.exit(f"{missing}: nothing to measure.")
    t0 = time.time()
    out, firsts, bills, texts = answered()
    labels, todo = sort_answers(out, bills, codes, subjects)
    declined = [k for k in labels if out[k[0]][k[1]]["subject"] == MISC]
    tags = bill_tags([(t, b, bills[t][b].get("title"), texts.get(t, {}).get(b, "")) for t, b in declined + todo],
                     doc, save=False)
    _rule, (m_right, m_placed) = measured(out, firsts, bills, labels, tags)

    def site_of(key, name):
        t, b = key
        return TV.vocabulary_of(name, bills[t][b], b, t)
    print(f"{len(declined):,} bills the General Court coded and the model declined, {len(todo):,} Miscellaneous it "
          "did not code. Each scored with its own term left out of the evidence, in the site's categories.\n")
    print(f"  the model at its own floor, on the {m_placed:,} coded bills it placed: {m_right:,} right "
          f"({100 * m_right / max(1, m_placed):.1f}%)")
    fr = sum(1 for k in declined if firsts.get(k) and site_of(k, firsts[k]) == site_of(k, labels[k]))
    print(f"  its first choice below the floor: {fr:,} of {len(declined):,} right ({100 * fr / max(1, len(declined)):.1f}%)")
    print(f"\n  {'the rule':58}{'right':>16}{'placed':>9}")
    ex = [(k[0], k, tags.get(k) or {}, labels[k]) for k in declined]
    terms = sorted({k[0] for k in declined})

    def line(label, **kw):
        r, p, m = held_out(ex, firsts, site_of, **kw)
        print(f"  {label:58}{r:>6,} of {p:<6,}{100 * r / max(1, p):5.1f}%{100 * p / max(1, m):7.1f}%")
    line(f"this: a lean of {MIN_SHARE:.0%} of {MIN_BILLS} and the first choice")
    for h in (0, 1):
        line(f"  scored on the terms from {terms[h]}, every other one", terms=set(terms[h::2]))
    line("not on: a lean of 60%", share=0.6)
    line("not on: a lean of 80%", share=0.8)
    line("not on: the tags alone, a lean of 70%", alone=1)
    line("not on: two tags or more alone, a lean of 70%", alone=2)
    ev = learn((tags[k], labels[k]) for k in declined)
    got = collections.Counter()
    for k in todo:
        topic, _l = decide(tags.get(k) or {}, firsts.get(k), ev)
        if topic:
            got[site_of(k, topic)] += 1
    print(f"\n  it moves {sum(got.values()):,} of the {len(todo):,}: " + ", ".join(f"{t} {c}" for t, c in got.most_common()))
    print(f"  {time.time() - t0:.0f}s")
    return 0


def score_requests():
    """A bill request's title tags, measured as request_topics.score measures its model: title only, held
    out, in the site's categories. Every bill the General Court coded is given the request model's
    decision with its own term left out (for the current term, its own half, topics.split_half); a tag's
    lean is learned from the coded bills that decision DECLINES, of the other terms, as for bills; and a
    declined bill takes the topic its title tags lean to where every tag that leans agrees, with or
    without the request model's first choice beside it."""
    import official_topics as OT
    import request_topics as RT
    import topic_vocabulary as TV
    import topics
    doc, codes, subjects, missing = inputs()
    if missing:
        sys.exit(f"{missing}: nothing to measure.")
    t0 = time.time()
    bills = base.load()
    cur = base.LABELLED_TERM
    arch = {t: {b: dict(r) for b, r in recs.items()} for t, recs in bills.items() if t != cur}
    OT.adopt({**arch, cur: {}}, subjects, current=cur, codes=codes)
    coded = [(cur, b, r.get("title") or "", r["subject"]) for b, r in base.labelled(bills)]
    coded += [(t, b, r.get("title") or "", r["subject"]) for t in sorted(arch) for b, r in sorted(arch[t].items())
              if r.get("subject") and r.get("subject_source") == "general court"]
    coded = [x for x in coded if x[3] != "CACR"]

    def site(name, title, bid=""):
        return TV.vocabulary_of(name, {"title": title, "subject": name, "bill": bid}, "")
    # Every coded title teaches the model, as request_topics.train_on's; those whose name the site
    # files somewhere (gold) are scored.
    rows = [{"term": t, "bill": b, "title": ti, "gc": g, "gold": site(g, ti, b),
             "fold": t if t != cur else f"{t}/{topics.split_half(b)}"} for t, b, ti, g in coded]
    rules = TR.compile_registry(doc["tags"])
    for r in rows:
        r["tags"] = [tid for tid, rule in rules.items() if "T" in rule.fire({"title": r["title"]})[0]]
        r["label"] = TM.remap_gold(r["gc"], {"title": r["title"], "bill": r["bill"]})

    def trained(rs):
        return topics.train([(r["bill"], {"title": r["title"], "subject": r["gc"]}) for r in rs])

    def decision(model, title):
        if TM.is_study(title) or TM.is_housing(title):
            return "rule", None
        rec = {"title": title, "subject": "", "bill": ""}
        if not any(w in model["vocab"] for w in topics.tokens(rec)):
            return "misc", None
        gold, _m, _s = topics.classify(model, rec, RT.THRESHOLD)
        return ("misc" if gold == MISC else "model"), topics.rank(model, rec)[0][0]
    for f in sorted({r["fold"] for r in rows}):
        if f.startswith(cur):
            other = f"{cur}/{1 - int(f[-1])}"
            tr = [r for r in rows if r["fold"] == other] * RT.CURRENT_WEIGHT + [r for r in rows if r["term"] != cur]
        else:
            tr = [r for r in rows if r["term"] == cur] * RT.CURRENT_WEIGHT + [r for r in rows if r["term"] not in (cur, f)]
        model = trained(tr)
        for r in rows:
            if r["fold"] == f:
                r["how"], r["first"] = decision(model, r["title"])
    scored = [r for r in rows if r["gold"]]
    placed = [r for r in scored if r["how"] == "model"]
    hard = [r for r in scored if r["how"] == "misc"]
    pr = sum(1 for r in placed if site(r["first"], r["title"]) == r["gold"])
    print(f"{len(scored):,} coded titles; the request model, each held out, places {len(placed):,} and "
          f"{pr:,} right ({100 * pr / max(1, len(placed)):.1f}%); it declines {len(hard):,}, "
          f"{sum(1 for r in hard if r['tags']):,} of them with a title tag.\n")
    own = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for r in hard:
        for t in r["tags"]:
            if r["label"] not in TM.RETIRED:
                own[r["term"]][t][r["label"]] += 1
    total = collections.defaultdict(collections.Counter)
    for by_tag in own.values():
        for t, c in by_tag.items():
            total[t].update(c)
    terms = sorted({r["term"] for r in rows})

    def rule(r, share, first, ev):
        tops = {x[1] for x in leaning(r["tags"], ev, share, MIN_BILLS)}
        if len(tops) != 1:
            return ""
        t = tops.pop()
        if first and (not r["first"] or site(t, r["title"]) != site(r["first"], r["title"])):
            return ""
        return t
    print(f"  {'a title tag rule, held out':48}{'right':>16}{'placed':>9}   by set of terms")
    for share, first in ((0.7, True), (0.8, True), (0.9, True), (0.7, False), (0.9, False)):
        res = collections.defaultdict(lambda: [0, 0])
        for r in hard:
            ev = {}
            for t in r["tags"]:
                c = total[t].copy()
                c.subtract(own[r["term"]].get(t, {}))
                ev[t] = +c
            t = rule(r, share, first, ev)
            if t:
                h = terms.index(r["term"]) % 2
                res[h][0] += 1
                res[h][1] += site(t, r["title"]) == r["gold"]
        p, k = res[0][0] + res[1][0], res[0][1] + res[1][1]
        print(f"  {f'a lean of {share:.0%}' + (', and the first choice' if first else ', alone'):48}{k:>6,} of {p:<6,}"
              f"{100 * k / max(1, p):5.1f}%{100 * p / max(1, len(hard)):7.1f}%   "
              + "; ".join(f"{res[h][1]}/{res[h][0]}" for h in (0, 1)))
    full = trained([r for r in rows if r["term"] == cur] * RT.CURRENT_WEIGHT + [r for r in rows if r["term"] != cur])
    for p in sorted(Path("site/idx").glob("*-requests.json")) if Path("site/idx").is_dir() else ():
        reqs = [q for q in json.loads(p.read_text(encoding="utf-8")) if q.get("topic") == MISC]
        moved = collections.Counter()
        for q in reqs:
            how, first = decision(full, q.get("title") or "")
            r = {"title": q.get("title") or "", "first": first,
                 "tags": [tid for tid, rl in rules.items() if "T" in rl.fire({"title": q.get("title") or ""})[0]]}
            t = rule(r, 0.9, True, total) if how == "misc" else ""
            if t:
                moved[site(t, r["title"])] += 1
        print(f"\n  {p}: {len(reqs)} Miscellaneous; a lean of 90% and the first choice would move "
              f"{sum(moved.values())}" + (": " + ", ".join(f"{t} {c}" for t, c in moved.most_common()) if moved else ""))
    print(f"  {time.time() - t0:.0f}s")
    return 0


def explain(term, bid):
    """What decided one bill, as --apply decides it: the General Court's topic, which nothing here
    changes; the model's answer, which neither; or, for a bill the model left Miscellaneous, each tag it
    carries with its lean among the coded bills the model declined, the model's first choice, and what
    the rule makes of them, beside the rule's precision held out and the bar it must clear."""
    import topic_vocabulary as TV
    doc, codes, subjects, missing = inputs()
    if missing:
        sys.exit(f"{missing}: the tags place no bill.")
    out, firsts, bills, texts = answered()
    rec = bills.get(term, {}).get(bid)
    if not rec:
        sys.exit(f"No {bid} in {term}.")
    print(f"{bid} of {term}\n  title      {rec.get('title', '')}")
    labels, todo = sort_answers(out, bills, codes, subjects)
    row = (out.get(term) or {}).get(bid)
    if (term, bid) in labels or row is None:
        lab = labels.get((term, bid)) or rec.get("subject") or ""
        print(f"  filed      {TV.vocabulary_of(lab, rec, bid, term) or lab} by the General Court; "
              "nothing here changes it")
        return 0
    if row["subject"] != MISC:
        print(f"  the model  {row['subject']} ({', '.join(row['why'])}); the tags change only what it leaves "
              "Miscellaneous")
        return 0
    first = firsts.get((term, bid))
    print(f"  the model  Miscellaneous: its first choice {first or '(none)'}, confidence {row['margin']}, "
          "under its floor")
    declined = [k for k in labels if out[k[0]][k[1]]["subject"] == MISC]
    tags = bill_tags([(t, b, bills[t][b].get("title"), texts.get(t, {}).get(b, ""))
                      for t, b in declined + [(term, bid)]], doc, save=False)
    ev = learn((tags[k], labels[k]) for k in declined)
    mine = tags.get((term, bid)) or {}
    if not mine:
        print("  its tags   none")
    for i, (t, why) in enumerate(mine.items()):
        top, sh, n = lean(ev, t)
        name = (doc["tags"].get(t) or {}).get("name") or t
        state = ("leans" if top and n >= MIN_BILLS and sh >= MIN_SHARE else
                 f"does not lean (under {MIN_SHARE:.0%} of {MIN_BILLS})")
        print(f"  {'its tags' if i == 0 else '':10} {name} ({why}): "
              + (f"{sh:.0%} of the {n} coded bills the model declined that carry it are {top}" if top else
                 "no coded bill the model declined carries it") + f" -- {state}")
    topic, leans = decide(mine, first, ev)
    if topic:
        print(f"  this says  {TV.vocabulary_of(topic, rec, bid, term) or topic}: every tag that leans leans "
              "to the model's first choice")
        print(f"  why        {', '.join(why_for(leans, doc))}")
    else:
        print("  this says  Miscellaneous: " + ("no tag leans" if not leans else
                                                "a tag that leans leans away from the model's first choice"))
    (right, n_placed, n), (m_right, m_placed) = measured(out, firsts, bills, labels, tags)
    bar = max(BAR, m_right / m_placed if m_placed else 0.0)
    print(f"  the rule   held out {right:,} of {n_placed:,} right ({100 * right / max(1, n_placed):.1f}%), the bar "
          f"{100 * bar:.1f}%: --apply places " + ("as this says" if n_placed >= MIN_MEASURED
                                                  and right / max(1, n_placed) >= bar else "nothing"))
    return 0


def main():
    ap = argparse.ArgumentParser(description="The topic step: topic_model's answers, then the bills its "
                                             "declined first choice and tags agree on.")
    ap.add_argument("--apply", action="store_true", help="write topics_assigned.json")
    ap.add_argument("--score", action="store_true", help="what the rule is worth, held out; writes nothing")
    ap.add_argument("--requests", action="store_true", help="with --score: a bill request's title tags")
    ap.add_argument("--bill", nargs=2, metavar=("TERM", "BILL"), help="explain one bill's answer")
    a = ap.parse_args()
    if a.bill:
        return explain(a.bill[0], a.bill[1])
    if a.score:
        return score_requests() if a.requests else score()
    if a.apply:
        return apply()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
