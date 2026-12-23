// GRANITE_VERSION: 2026-10-30.23
/* LIVE NOW, IN THE BROWSER (the live layer's design, sections 1.4, 2.6 and
   4.1). Loaded by /live after components.js, whose clock(), esc() and tr()
   it draws with, so a time reads "10:02 AM" as every page's does and every
   string is one the Spanish catalogue can carry.

   THE PAGE NEVER WAITS ON IT. The night writes /live with today's meetings
   already in it (the Calendar's own cards), both channels' links and a
   <noscript> line. This script adds what was live when the Worker last
   looked, from /api/live/streams, and the day's votes on a session card,
   from /api/live/votes/<date>. With no script, no data or no binding, the
   page is the night's and says so.

   WORDING STATES WHAT WAS CHECKED, NEVER A FACT ABOUT THE WORLD: "No stream
   found right now (checked 2:14 PM)", "Live status has not been checked since
   10:42 AM". The strings "not streaming" and "nothing is live" appear nowhere
   (tests/live/page.test.js holds that).

   THE PURE PART (L.*) takes a file and a moment and gives words or HTML;
   tests run it in node. THE PAGE PART (L.start) fetches, polls once a
   minute while the tab is visible (Page Visibility), with If-None-Match, and
   updates each stream's card in place by its video id, so a player someone
   opened keeps playing.

   A stream's title is matched to a meeting as section 1.2 says: its stem
   (stem(), the Worker's own, held equal by preflight) against the meeting's
   `match` list in the night's schedule. A session stream is one whose stem
   begins "house session" or "senate session". */
(function (root) {
"use strict";
var L = {};
// components.js's own helpers, by their global names (esc is a top-level
// const there, shared between the page's scripts but not on window).
/* global chip, clock, esc, tr, billMention */
var C = { clock: function (t, l) { return clock(t, l); }, esc: function (v) { return esc(v); },
          chip: function (w, c) { return chip(w, c); },
          tr: function (k, en, vals) { return tr(k, en, vals); } };
var LANG = (root && root.GR_LANG) || "en";
var MINUTE = 60000;

// ---- titles: the Worker's stem() (workers/live/youtube.js), word for word --
var DATE_TAIL = /\(\s*[0-9]{1,2}\/[0-9]{1,2}\/[0-9]{2,4}[\s\S]*$/;
L.stem = function (title) {
  var t = String(title || "").replace(DATE_TAIL, "").toLowerCase().replace(/&/g, " and ");
  return (t.match(/[a-z0-9]+/g) || []).join(" ");
};
L.SESSION = { H: /^house session\b/, S: /^senate session\b/ };
L.sessionOf = function (title) {
  var s = L.stem(title);
  for (var c in L.SESSION) if (L.SESSION[c].test(s)) return c;
  return null;
};
// Without its date: the title the page shows for a stream it cannot match.
L.bareTitle = function (title) {
  return String(title || "").replace(DATE_TAIL, "").replace(/\s+$/, "");
};

// ---- New Hampshire's clock --------------------------------------------------
var NH = null;
function nhParts(t) {
  if (!NH) NH = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hourCycle: "h23",
    year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
  var p = {};
  NH.formatToParts(new Date(t)).forEach(function (x) { p[x.type] = x.value; });
  return { date: p.year + "-" + p.month + "-" + p.day, hh: String(Number(p.hour) % 24).padStart(2, "0"), mm: p.minute };
}
L.nhDate = function (t) { return nhParts(t).date; };
// The reader's session day: New Hampshire's date, except that before 06:00 it
// is the day before, so a sitting that ran late stays on until the night's
// record has it (section 4.2). Live Now's session card keys on it too.
L.EARLY_HOURS = 6;
L.readerDay = function (t) {
  var p = nhParts(t);
  if (Number(p.hh) >= L.EARLY_HOURS) return p.date;
  return new Date(Date.parse(p.date + "T12:00:00Z") - 86400000).toISOString().slice(0, 10);
};
// "Thursday, January 7": a date as words, in the page's language.
L.dayWords = function (iso) {
  try {
    return new Date(iso + "T12:00:00Z").toLocaleDateString(LANG === "es" ? "es" : "en-US",
      { weekday: "long", month: "long", day: "numeric", timeZone: "UTC" });
  } catch (e) { return iso; }
};
// An ISO moment as the site prints a time: "10:02 AM", New Hampshire's.
L.timeOf = function (iso) {
  var t = Date.parse(iso || "");
  if (!isFinite(t)) return "";
  var p = nhParts(t);
  return C.clock(p.hh + ":" + p.mm, LANG);
};

// ---- the streams file: what the page says of it (section 1.4) -------------
// {kind, sentence}: kind is fresh, stale, off or unavailable.
L.streamsStatus = function (file, now, http) {
  if (http === 404) return { kind: "unavailable", sentence: C.tr("live.unavailable", "Live status is not available") };
  if (file && file.status && file.status.problem === "off") {
    return { kind: "off", sentence: C.tr("live.off", "Live status is turned off") };
  }
  var today = L.nhDate(now);
  var fresh = file && file.status && file.status.ok && file.day === today && file.next_check
    && +now <= Date.parse(file.next_check) + 5 * MINUTE;
  if (!fresh) {
    var at = file && file.checked ? L.timeOf(file.checked) : "";
    return { kind: "stale", sentence: at
      ? C.tr("live.stale", "Live status has not been checked since {time}", { time: at })
      : C.tr("live.stale_never", "Live status has not been checked yet today") };
  }
  var live = (file.streams || []).some(function (s) { return s.status === "live"; });
  var when = L.timeOf(file.checked);
  return { kind: "fresh", sentence: live
    ? C.tr("live.checked", "Checked {time}", { time: when })
    : C.tr("live.none_found", "No stream found right now (checked {time})", { time: when }) };
};

// ---- matching a stream to today's meetings (section 1.2) -------------------
// The schedule is the night's live/schedule.json: {days: {date: [row]}}, each
// row {id, chamber, kind, name, href, card, match: [stems]}.
//
// THE LONGEST NAME WINS (22 December 2026): "Senate Education Finance" begins
// with "Senate Education" too, and took that committee's calendar on a day
// both met. And a conference's title names its bills, one or several, spaced
// as the channel likes ("HB221", "HB 1099, HB 1807"): every meeting whose bill
// it names is that stream's (L.covers), the first of them its calendar.
L.covers = function (stream, rows) {
  var s = L.stem(stream.title), session = L.sessionOf(stream.title), best = 0, out = [];
  var bills = /^committee of conference\b/.test(s)
    ? s.replace(/\b([a-z]{2,4}) (\d+)\b/g, "$1$2").split(" ") : null;
  (rows || []).forEach(function (r) {
    if (r.chamber && stream.chamber && r.chamber.indexOf(stream.chamber) < 0) return;
    if (session) { if (r.kind === "floor" && r.chamber === session) out.push(r); return; }
    var m = r.match || [];
    if (bills) {
      if (r.kind === "conference" && m.some(function (x) { return bills.indexOf(x.split(" ").pop()) >= 0; })) out.push(r);
      return;
    }
    m.forEach(function (x) {
      if (!x || !(s === x || s.indexOf(x + " ") === 0) || x.length < best) return;
      if (x.length > best) { best = x.length; out = []; }
      if (out.indexOf(r) < 0) out.push(r);
    });
  });
  return out;
};
L.match = function (stream, rows) { return L.covers(stream, rows)[0] || null; };

// ---- the cards ----------------------------------------------------------------
function stub(s, name) {
  return '<div class="player lv-player" data-player="lv-' + C.esc(s.video) + '">'
    + '<button type="button" class="pstub" data-title="' + C.esc(name) + '" data-embed="'
    + C.esc(s.video) + '|0|lv-' + C.esc(s.video) + '"><span aria-hidden="true">&#9654;</span><span>'
    + C.esc(C.tr("live.play", "Play the live stream")) + "</span></button></div>";
}
function youtube(s) {
  return '<a class="lv-yt" href="https://www.youtube.com/watch?v=' + encodeURIComponent(s.video) + '" rel="noopener">'
    + C.esc(C.tr("live.on_youtube", "On YouTube")) + "</a>";
}
L.name = function (s, row) { return row ? row.name : L.bareTitle(s.title); };

// One live stream's card, minus its player: the parts that change. The
// player box is drawn once and kept (L.start).
L.cardParts = function (s, row) {
  var since = s.started ? C.tr("live.since", "Live since {time}", { time: L.timeOf(s.started) }) : "";
  return {
    head: '<h2 class="lv-name">' + (row && row.href ? '<a href="' + C.esc(row.href) + '">' + C.esc(L.name(s, row)) + "</a>"
      : C.esc(L.name(s, row))) + "</h2>" + (since ? '<p class="lv-since">' + C.esc(since) + "</p>" : ""),
    foot: youtube(s) + (row && row.card ? '<div class="lv-agenda">' + row.card + "</div>" : ""),
  };
};

// What the page draws from one streams file: live cards in order, and the
// three lists. {live: [{video, row, name, parts}], scheduled, nostream,
// earlier: [html], status}.
L.view = function (file, schedule, now, http) {
  var today = L.nhDate(now);
  var rows = (schedule && schedule.days && schedule.days[today]) || [];
  var status = L.streamsStatus(file, now, http);
  var out = { live: [], scheduled: [], nostream: [], earlier: [], status: status };
  var seen = {};
  var usable = file && file.day === today && status.kind !== "unavailable";
  (usable ? file.streams || [] : []).forEach(function (s) {
    var all = L.covers(s, rows), row = all[0] || null;
    all.forEach(function (r) { seen[r.id] = true; });
    if (s.status === "live" && status.kind === "fresh") {
      out.live.push({ video: s.video, row: row, name: L.name(s, row), parts: L.cardParts(s, row),
                      stream: s, embeddable: s.embeddable !== false });
    } else if (s.status === "upcoming") {
      out.scheduled.push([s.scheduled || "", '<li>' + C.esc(L.name(s, row)) + " &middot; "
        + C.esc(C.tr("live.at", "scheduled for {time}", { time: L.timeOf(s.scheduled) })) + "</li>"]);
    } else if (s.status === "ended" || (s.status === "live" && status.kind !== "fresh")) {
      out.earlier.push('<li>' + C.esc(L.name(s, row)) + " &middot; " + youtube(s) + "</li>");
    }
  });
  out.scheduled = out.scheduled.sort(function (x, y) { return x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0; })
    .map(function (x) { return x[1]; });
  // Today's meetings with no stream found, as the Calendar draws them; only
  // from a fresh look (otherwise the night's list stands, unjudged).
  if (status.kind === "fresh") rows.forEach(function (r) {
    if (!seen[r.id]) out.nostream.push('<li class="lv-meet">' + (r.card || C.esc(r.name)) + "</li>");
  });
  out.live.sort(function (a, b) { return a.name < b.name ? -1 : a.name > b.name ? 1 : 0; });
  return out;
};

// ---- the votes file (section 2.6) ---------------------------------------------
var ENDS = function () {
  return C.tr("votes.ends", "Every vote reaches this page with tomorrow morning's record.");
};
// The sentence under a chamber's votes. `body` is H or S.
L.votesSentence = function (file, now, body, http, day) {
  // `day`, where the page shows a day before New Hampshire's today (the today
  // page before 06:00): its sentences name the day, and its record is this
  // morning's, not tomorrow's.
  var past = day && day !== L.nhDate(now);
  var tail = " " + (past ? C.tr("votes.ends_morning", "Every vote reaches this page with this morning's record.") : ENDS());
  // A 404 is a day with no file; a fetch that failed says nothing about the
  // day, and is said as such.
  if (http === 404 || (!file && http === undefined)) {
    return (past ? C.tr("votes.none_day", "No roll calls read on {day}.", { day: L.dayWords(day) })
                 : C.tr("votes.none_today", "No roll calls read today.")) + tail;
  }
  if (!file) return C.tr("votes.unfetched", "The live votes could not be fetched at {time}; this page asks again.",
                         { time: L.timeOf(new Date(+now).toISOString()) }) + tail;
  var st = file.status || {};
  var last = file.read_at ? L.timeOf(file.read_at) : "";
  var since = st.since ? L.timeOf(st.since) : "";
  var overdue = file.next_read_by && +now > Date.parse(file.next_read_by) + 5 * MINUTE;
  var mine = (file.rollcalls || []).filter(function (r) { return r.body === body; }).length;
  var words = {
    connect: C.tr("votes.connect", "Votes last read at {time}; the General Court's database could not be reached since.", { time: last }),
    login: C.tr("votes.login", "Votes last read at {time}; the database has refused the published login since.", { time: last }),
    encrypt: C.tr("votes.encrypt", "Live votes are off: the database asks for an encrypted connection this site's reader cannot make."),
    query: C.tr("votes.query", "Votes last read at {time}; a query has failed since.", { time: last }),
    budget: C.tr("votes.budget", "Live votes reached today's limit on queries and stop until tomorrow."),
    off: C.tr("votes.off", "Live votes were turned off by this site at {time}.", { time: since }),
    day_over: C.tr("votes.day_over", "Reading stopped for the day at {time}.", { time: since }),
  };
  var say;
  if (st.problem && words[st.problem]) say = words[st.problem];
  else if (st.problem || overdue || !last) say = C.tr("votes.not_read", "Not read since {time}.", { time: last || "—" });
  else if (!mine) {
    say = C.tr("votes.none_yet", "No roll calls read yet today (read at {time}).", { time: last });
    if (body === "S") say += " " + C.tr("votes.senate_after", "The Senate enters its roll calls after it rises.");
  } else say = C.tr("votes.read", "Read from the General Court's database at {time}.", { time: last });
  return say + tail;
};

// A roll call's bill's own page, or null. A bill's page is under the year
// it was introduced, not the year it is voted on: a 2025 bill carried over
// and voted in 2026 is /bill/2025/hb1. `bills` is the night's
// {term: {year: [id]}} (build_live.bill_years), read from the term's own
// index; a bill it does not hold gets no link, since a wrong link is worse
// than none.
L.billHref = function (r, bills) {
  // `bill` is the term and the bill as the record reads the field (merge.js
  // billNumber), null for a vote on no bill; bill_as_recorded is the words.
  var parts = String((r && r.bill) || "").split("/");
  var term = parts[0];
  var id = String(parts[1] || "").replace(/\s+/g, "").toUpperCase();
  var years = bills && Object.prototype.hasOwnProperty.call(bills, term) ? bills[term] : null;
  if (!id || !years) return null;
  for (var y in years) {
    if (Object.prototype.hasOwnProperty.call(years, y) && (years[y] || []).indexOf(id) >= 0) {
      return "/bill/" + y + "/" + id.toLowerCase();
    }
  }
  return null;
};

// Whether a roll call's motion carried, as a source says it, or null: the
// record's own `passed` (the night's file), else the clerk's docket outcome
// (DOCKET_OUTCOME's words). Never worked out from the tally: an override
// needs two thirds, and the larger number can be the losing one.
L.passedOf = function (r) {
  if (r && typeof r.passed === "boolean") return r.passed;
  var o = r && r.docket && r.docket.outcome;
  if (/ Adopted$/.test(o || "")) return true;
  if (/ (Failed|Lost)$/.test(o || "")) return false;
  return null;
};

// The roll call's ring, drawn by app.js's simpleDonut (the session pages' one
// vote renderer), or "" where app.js is not loaded or no source says which
// side prevailed: the ring marks a winner, and the page never guesses one.
L.ring = function (r, i) {
  // The record's rows only. A ring says what was needed as well as who
  // prevailed (its mark, and its label read aloud), and a live row's
  // threshold is not on record: an override needs two thirds, and the
  // docket says only adopted or failed. A live row is its tally as text.
  if (!r || typeof r.passed !== "boolean" || typeof root.simpleDonut !== "function") return "";
  try {
    return root.simpleDonut({ yeas: Number(r.yeas) || 0, nays: Number(r.nays) || 0, passed: r.passed,
                              threshold_needed: r.threshold_needed || null }, "live", i, "Roll call");
  } catch (e) { return ""; }
};

// THE OVERLAY'S RULE (design section 4.3): union by roll-call id, the
// record winning. The live roll calls of `body` whose id the record lacks,
// newest first. Once the record has an id, its live copy is not drawn.
L.overlay = function (record, live, body) {
  var have = {};
  ((record && record.rollcalls) || []).forEach(function (r) { have[r.id] = true; });
  return ((live && live.rollcalls) || []).filter(function (r) { return r.body === body && !have[r.id]; })
    .sort(function (a, b) { return b.seq - a.seq; });
};

// One chamber's roll calls, newest first, as list items. opts.rings draws
// each one's ring; opts.provisional marks each "provisional · read at" the
// file's read_at; opts.rollcalls replaces the file's list.
L.votesItems = function (file, body, bills, opts) {
  opts = opts || {};
  var rcs = (opts.rollcalls || ((file && file.rollcalls) || []).filter(function (r) { return r.body === body; }))
    .slice().sort(function (a, b) { return b.seq - a.seq; });
  var read = file && file.read_at ? L.timeOf(file.read_at) : "";
  return rcs.map(function (r, i) {
    var when = r.taken ? L.timeOf(r.taken) : r.saved ? C.tr("votes.saved_at", "saved at {time}", { time: L.timeOf(r.saved) }) : "";
    // The site's own mention of a bill (components.billMention), linked
    // only where the term's index places it (L.billHref).
    var href = L.billHref(r, bills);
    var bill = !r.bill_as_recorded ? ""
      : href ? billMention(r.bill_as_recorded, href)
      : '<span class="bmention" translate="no">' + C.esc(r.bill_as_recorded) + "</span>";
    var outcome = r.docket && r.docket.outcome
      ? C.tr("votes.outcome", "{outcome}, clerk's docket", { outcome: r.docket.outcome })
      : C.tr("votes.no_outcome", "outcome not yet in the docket");
    var names = r.ballots_complete ? C.tr("votes.names_in", "names: in") : C.tr("votes.names_follow", "names follow");
    return '<li class="lv-rc" data-id="' + C.esc(r.id) + '">'
      + (when ? '<span class="lv-when">' + C.esc(when) + "</span> " : "") + bill + " "
      + '<span class="lv-q">' + C.esc(r.question || "") + "</span> "
      + '<span class="lv-tally">' + (Number(r.yeas) || 0) + "&ndash;" + (Number(r.nays) || 0) + "</span> "
      // The record's own rows say neither: the docket line and the names are
      // the live file's to wait for, and the record's ring says who prevailed.
      + (opts.record ? "" : '<span class="lv-outcome">' + C.esc(outcome) + "</span> "
         + '<span class="lv-names">' + C.esc(names) + "</span>")
      + (opts.provisional ? '<span class="lv-prov">' + C.esc(read
          ? C.tr("votes.provisional_at", "provisional · read at {time}", { time: read })
          : C.tr("votes.provisional", "provisional")) + "</span>" : "")
      + (r.note ? '<span class="lv-note">' + C.esc(r.note) + "</span>" : "")
      + (opts.rings ? L.ring(r, (opts.at || 0) + i) : "") + "</li>";
  });
};

// ---- the votes file, polled (section 4.1) --------------------------------------
// Every 30 seconds while the file's next_read_by is within 10 minutes of now
// (a reader is at work), otherwise every 2 minutes; never while hidden.
L.VOTES_FAST_MS = 30000;
L.VOTES_SLOW_MS = 120000;
// Whether the reader has finished with the day: the file says so (day_over),
// reading is switched off, or it names no next read. Then nothing more is
// asked of that day's file.
L.votesDone = function (file) {
  if (!file) return false;
  var st = (file.status && file.status.state) || "";
  return st === "day_over" || st === "off" || !file.next_read_by;
};
L.votesEvery = function (file, now) {
  if (L.votesDone(file)) return 0;
  var by = Date.parse((file && file.next_read_by) || "");
  return isFinite(by) && Math.abs(by - now) <= 10 * MINUTE ? L.VOTES_FAST_MS : L.VOTES_SLOW_MS;
};

// A poller for one JSON address with If-None-Match. o: {fetch, doc, url(),
// every(file, http) -> ms (0 stops), onFile(file, http)}. A 404 is a file not there
// (yet, or no binding): onFile hears it, and every() decides whether to ask
// again. Returns {poll, stop, first}.
L.poller = function (o) {
  var etag = null, file = null, timer = null, stopped = false, url = null, last = null;
  function poll() {
    if (stopped) return Promise.resolve();
    var u = o.url();
    if (u !== url) { url = u; etag = null; file = null; }
    var headers = etag ? { "If-None-Match": etag } : {};
    // Called bare, never as o.fetch(): the browser's fetch throws "Illegal
    // invocation" when its `this` is not the window.
    var get = o.fetch;
    return Promise.resolve(get(u, { headers: headers })).then(function (r) {
      if (r.status === 304) return r.status;
      if (r.status === 404) { file = null; etag = null; return 404; }
      if (!r.ok) return r.status;
      etag = r.headers.get("ETag");
      return r.json().then(function (j) { file = j; return 200; });
    }).catch(function () { return 0; }).then(function (http) {
      last = http;
      if (u === url && !stopped) return o.onFile(file, http);
    });
  }
  function next() {
    clearTimeout(timer);
    var ms = stopped || o.doc.hidden ? 0 : o.every(file, last);
    if (ms) timer = setTimeout(function () { poll().then(next); }, ms);
  }
  // Back to a visible tab: asked at once, unless every() has said it is done
  // (0) with the file in hand -- a finished day is not asked again.
  o.doc.addEventListener("visibilitychange", function () {
    if (o.doc.hidden) clearTimeout(timer);
    else if (!stopped && (!file || o.every(file))) poll().then(next);
  });
  var first = poll().then(next);
  // resume(): ask again now and carry on, for a page that has turned to a new
  // day since every() said it was done.
  return { poll: poll, first: first, resume: function () { return stopped ? Promise.resolve() : poll().then(next); },
           stop: function () { stopped = true; clearTimeout(timer); } };
};

var CHAMBER = { H: "House", S: "Senate" };

// Live Now's session card for one chamber (section 4.1): the list, the
// section 2.6 sentence, the provisional line, and the chamber's dated page.
L.sessionCard = function (file, body, now, http, bills) {
  // Tallies as text: section 4.1.
  var items = L.votesItems(file, body, bills);
  // Before 06:00 the card is the day before's sitting (L.readerDay), and
  // says so by its date.
  var day = L.readerDay(now), past = day !== L.nhDate(now), words = { day: L.dayWords(day) };
  var head = past
    ? (body === "S" ? C.tr("votes.head_senate_day", "Senate roll calls of {day}", words)
                    : C.tr("votes.head_house_day", "House roll calls of {day}", words))
    : (body === "S" ? C.tr("votes.head_senate", "Senate roll calls today") : C.tr("votes.head_house", "House roll calls today"));
  // The day's one page, at its dated address (/session/<B>/today was
  // retired on 30 October 2026).
  var link = past
    ? (body === "S" ? C.tr("votes.day_senate", "The Senate on {day}", words)
                    : C.tr("votes.day_house", "The House on {day}", words))
    : (body === "S" ? C.tr("votes.today_senate", "The Senate today") : C.tr("votes.today_house", "The House today"));
  return '<section class="lv-session" data-body="' + body + '">'
    + '<h2 class="lv-name">' + C.esc(head) + "</h2>"
    + (items.length ? '<ol class="lv-votes">' + items.join("") + "</ol>" : "")
    + '<p class="lv-status">' + C.esc(L.votesSentence(file, now, body, http, day)) + "</p>"
    + (items.length ? '<p class="lv-provisional">' + C.esc(C.tr("votes.provisional_line",
        "Provisional: the night's record replaces this tomorrow morning; excusals settle days later.")) + "</p>" : "")
    + (body === "S" && items.length ? '<p class="lv-provisional">' + C.esc(C.tr("votes.senate_line",
        "Senate names follow once the Senate enters them, usually that afternoon or the next day.")) + "</p>" : "")
    + '<p class="lv-more"><a href="/session/' + body + "/" + day + '">' + C.esc(link) + "</a></p></section>";
};

// The chambers with a session card today: those the night's schedule has a
// floor row for, and any the file already holds roll calls of.
L.sessionBodies = function (schedule, file, today) {
  var out = [];
  ((schedule && schedule.days && schedule.days[today]) || []).forEach(function (r) {
    if (r.kind === "floor") String(r.chamber || "").split("").forEach(function (c) {
      if (CHAMBER[c] && out.indexOf(c) < 0) out.push(c);
    });
  });
  ((file && file.rollcalls) || []).forEach(function (r) { if (CHAMBER[r.body] && out.indexOf(r.body) < 0) out.push(r.body); });
  return out.sort();
};

// ---- the wall: every live stream at once (22 December 2026) ----------------------
// The owner: "a youtube-esque video player with thumbnails of all the live
// videos you can tune into side by side or put one in focus or fullscreen".
// Each stream is a tile: its picture, what the meeting is, its name and when
// it began. Any number play at once; the one last played or put in focus has
// the sound, and the rest go on muted. In focus one tile takes the width with
// its calendar beside it, and the others stand in a row beneath, still playing.
//
// A FRAME IS NEVER MOVED: a moved iframe loads again and loses its place, so
// focus is a class and the order is CSS's. NOTHING COMES FROM YOUTUBE BEFORE A
// PRESS: the picture is asked of this site (functions/api/live/picture/), and
// where it has none the meeting's name stands on a plate.
L.PICTURE_URL = "/api/live/picture/";
L.LABEL_NONE = function () { return C.tr("live.not_on_calendar", "Not on today's calendar"); };
L.labels = function (row) {
  var ls = row ? row.labels || [] : [[L.LABEL_NONE(), "k-other"]];
  return ls.length ? '<p class="lv-kinds">' + ls.map(function (x) {
    return C.chip(x[0], "calkind " + x[1]);
  }).join("") + "</p>" : "";
};
function command(f, func) {
  try { f.contentWindow.postMessage(JSON.stringify({ event: "command", func: func, args: [] }), "*"); } catch (e) { /* a frame not ready */ }
}
// The sound to one tile's frame and off the others'. Asked again a moment
// later, as a frame just made hears nothing until its player has loaded.
L.soundTo = function (doc, video) {
  var set = function () {
    Array.prototype.slice.call(doc.querySelectorAll("iframe[id^='yt_lv-']")).forEach(function (f) {
      command(f, f.id === "yt_lv-" + video ? "unMute" : "mute");
    });
  };
  set(); setTimeout(set, 1200); setTimeout(set, 3000);
  Array.prototype.slice.call(doc.querySelectorAll(".lv-tile")).forEach(function (t) {
    var on = t.getAttribute("data-video") === video, b = t.querySelector(".lv-sound");
    t.classList.toggle("lv-heard", on);
    if (b) b.setAttribute("aria-pressed", on ? "true" : "false");
  });
};
function plate(c) {
  var s = c.stream || {}, m = /^(House|Senate) (.+)$/.exec(c.name) || [];
  var words = '<span class="lv-plate" aria-hidden="true"><span class="lv-plate-ch">'
    + C.esc(m[1] || CHAMBER[s.chamber] || "") + '</span><span class="lv-plate-n">' + C.esc(m[2] || c.name) + "</span></span>";
  var pic = '<img class="lv-pic" src="' + L.PICTURE_URL + encodeURIComponent(c.video) + '" alt="" loading="lazy">';
  var badge = '<span class="lv-badge" aria-hidden="true">' + C.esc(C.tr("live.badge", "Live")) + "</span>";
  if (!c.embeddable) {
    // Its owner does not let it play on another site: a link, and no player.
    return '<a class="lv-still lv-out" href="https://www.youtube.com/watch?v=' + encodeURIComponent(c.video) + '" rel="noopener">'
      + words + pic + badge + '<span class="lv-go">' + C.esc(C.tr("live.only_youtube", "Watch on YouTube")) + "</span></a>";
  }
  return '<div class="player lv-player" data-player="lv-' + C.esc(c.video) + '">'
    + '<button type="button" class="pstub lv-still" data-cc="1" data-title="' + C.esc(C.tr("live.frame", "Live stream of {name}", { name: c.name }))
    + '" data-embed="' + C.esc(c.video) + "|0|lv-" + C.esc(c.video) + '">'
    + '<span class="lv-go"><span aria-hidden="true">&#9654;</span> ' + C.esc(C.tr("live.watch", "Watch"))
    + '<span class="sr"> ' + C.esc(c.name) + "</span></span>" + words + pic + badge + "</button></div>";
}
// A tile's calendar, without what the tile says above it: the card's own
// name and kinds go, and the fold says what it is.
L.wallFoot = function (c) {
  return c.parts.foot.replace(/^<a class="lv-yt"[^>]*>[^<]*<\/a>/, "")
    .replace(/<span class="calcmte">[^<]*<\/span>/, '<span class="calcmte">' + C.esc(C.tr("live.calendar", "Today's calendar")) + "</span>")
    .replace(/<span class="[^"]*\bcalkind\b[^>]*>[^<]*<\/span>(?=[^]*?<\/summary>)/g, "");
};
function tools(c) {
  return '<p class="lv-tools"><button type="button" class="lv-focus" aria-pressed="false">' + C.esc(C.tr("live.focus", "Focus")) + "</button>"
    + (c.embeddable ? '<button type="button" class="lv-sound" aria-pressed="false">' + C.esc(C.tr("live.sound", "Sound")) + "</button>" : "")
    + '<button type="button" class="lv-full">' + C.esc(C.tr("live.full", "Full screen")) + "</button>" + youtube({ video: c.video }) + "</p>";
}
// Put `video` in focus, or none (null): every tile is side by side.
L.focusOn = function (doc, box, video) {
  var some = false;
  Array.prototype.slice.call(box.querySelectorAll(".lv-tile")).forEach(function (t) {
    var on = t.getAttribute("data-video") === video, b = t.querySelector(".lv-focus"), d = t.querySelector(".lv-agenda details");
    some = some || on;
    t.classList.toggle("lv-on", on);
    if (b) {
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.textContent = on ? C.tr("live.unfocus", "Side by side") : C.tr("live.focus", "Focus");
    }
    if (d) d.open = on;
  });
  box.classList.toggle("lv-focused", some);
  box.setAttribute("data-focus", some ? video : "");
};
L.drawWall = function (doc, box, live) {
  var keep = {}, before = box.getAttribute("data-focus") || "";
  live.forEach(function (c) {
    keep[c.video] = true;
    var t = box.querySelector('[data-video="' + c.video + '"]');
    if (!t) {
      t = doc.createElement("article");
      t.className = "lv-tile";
      t.setAttribute("data-video", c.video);
      t.innerHTML = '<div class="lv-screen">' + plate(c) + '</div><div class="lv-about"><div class="lv-head"></div>'
        + tools(c) + '</div><div class="lv-foot"></div>';
      box.appendChild(t);
      var pic = t.querySelector(".lv-pic");
      if (pic && pic.addEventListener) pic.addEventListener("error", function () { this.remove(); });
    }
    var head = t.querySelector(".lv-head"), foot = t.querySelector(".lv-foot"), html = L.labels(c.row) + c.parts.head;
    // Only words that changed are written again: a fold the reader opened in
    // the calendar stays open from one minute's look to the next.
    if (head && head._was !== html) { head.innerHTML = head._was = html; }
    var agenda = L.wallFoot(c);
    if (foot && foot._was !== agenda) { foot.innerHTML = foot._was = agenda; }
  });
  Array.prototype.slice.call(box.querySelectorAll("[data-video]")).forEach(function (t) {
    if (!keep[t.getAttribute("data-video")]) t.remove();
  });
  box.setAttribute("data-n", String(live.length));
  // One stream alone is in focus: its calendar is beside it from the start.
  var one = live.length === 1 ? live[0].video : keep[before] ? before : null;
  if (one !== before || live.length !== box._n) L.focusOn(doc, box, one);
  box._n = live.length;
};
L.wallPresses = function (doc, box) {
  if (box._presses || !box.addEventListener) return;
  box._presses = true;
  var can = doc.fullscreenEnabled || doc.webkitFullscreenEnabled;
  if (!can) box.classList.add("lv-nofull");
  box.addEventListener("click", function (e) {
    var at = e.target && e.target.closest && e.target.closest(".lv-tile");
    if (!at) return;
    var video = at.getAttribute("data-video");
    if (e.target.closest("[data-embed]")) {
      at.classList.add("lv-playing");
      // After app.js's handler has built the frame.
      setTimeout(function () { L.soundTo(doc, video); }, 0);
    } else if (e.target.closest(".lv-focus")) {
      var on = box.getAttribute("data-focus") === video;
      L.focusOn(doc, box, on ? null : video);
      if (!on && at.classList.contains("lv-playing")) L.soundTo(doc, video);
      if (!on && at.scrollIntoView) at.scrollIntoView({ block: "nearest" });
    } else if (e.target.closest(".lv-sound")) {
      L.soundTo(doc, at.classList.contains("lv-heard") ? "" : video);
    } else if (e.target.closest(".lv-full")) {
      if (doc.fullscreenElement) doc.exitFullscreen();
      else (at.requestFullscreen || at.webkitRequestFullscreen).call(at);
    }
  });
};

// THE LATEST VOTE, on the sitting's own tile (the owner's words for it: "most
// recent motion, Table HB 1477 relative to... (185 YES, 149 NO)"). The bill's
// title is the one on the day's calendar beside it; a bill not on it has none.
L.latestVote = function (file, row, bills) {
  var body = row && row.kind === "floor" ? row.chamber : "";
  var r = ((file && file.rollcalls) || []).filter(function (x) { return x.body === body; })
    .sort(function (a, b) { return b.seq - a.seq; })[0];
  if (!body || !r) return "";
  var id = String(r.bill_as_recorded || "").replace(/\s+/g, "").toUpperCase();
  var title = "", one, re = /<a class="cbn"[^>]*>([^<]*)<\/a><span class="cbt">([^<]*)<\/span>/g;
  while (id && !title && (one = re.exec(row.card || ""))) {
    if (one[1].replace(/\s+/g, "").toUpperCase() === id) title = one[2].replace(/\.$/, "");
  }
  var href = L.billHref(r, bills);
  // The motion in the site's own words where its question is read
  // ("Lay on the Table"), and otherwise as the clerk wrote it.
  var mk = L.motionOf(r, body).mk, W = typeof WORDBOOK !== "undefined" && WORDBOOK.votes ? WORDBOOK.votes.motions || {} : {};
  var motion = mk && Object.prototype.hasOwnProperty.call(W, mk) ? W[mk].motion : r.question || "";
  return '<p class="lv-latest"><span class="lv-latest-h">' + C.esc(C.tr("live.latest", "Latest roll call"))
    + (r.taken ? ", " + C.esc(L.timeOf(r.taken)) : "") + "</span> <strong>" + C.esc(motion) + ":</strong> "
    + (href ? billMention(r.bill_as_recorded, href) : C.esc(r.bill_as_recorded || ""))
    + (title ? ", " + title : "")
    + ' <span class="lv-tally">(' + (Number(r.yeas) || 0) + " " + C.esc(C.tr("live.yes", "Yes")) + ", "
    + (Number(r.nays) || 0) + " " + C.esc(C.tr("live.no", "No")) + ")</span>"
    + (r.docket && r.docket.outcome ? ". " + C.esc(r.docket.outcome) + "." : "") + "</p>";
};

// ---- the page --------------------------------------------------------------------
// Poll once a minute while visible; at once on returning; never while hidden.
L.POLL_MS = 60000;

// Stream cards in `box`, keyed by video: an existing card keeps its player
// (an opened iframe keeps playing); only its words change. A card whose
// stream is no longer live goes. `live`: [{video, name, parts}].
L.drawCards = function (doc, box, live) {
  var keep = {};
  live.forEach(function (c) {
    keep[c.video] = true;
    var card = box.querySelector('[data-video="' + c.video + '"]');
    if (!card) {
      card = doc.createElement("article");
      card.className = "lv-card";
      card.setAttribute("data-video", c.video);
      card.innerHTML = '<div class="lv-head"></div>' + stub({ video: c.video }, c.name) + '<div class="lv-foot"></div>';
      box.appendChild(card);
    }
    var head = card.querySelector(".lv-head"), foot = card.querySelector(".lv-foot");
    if (head) head.innerHTML = c.parts.head;
    if (foot) foot.innerHTML = c.parts.foot;
  });
  Array.prototype.slice.call(box.querySelectorAll("[data-video]")).forEach(function (card) {
    if (!keep[card.getAttribute("data-video")]) card.remove();
  });
};

L.start = function (doc, opts) {
  opts = opts || {};
  var fetchImpl = opts.fetch || root.fetch;
  var now = opts.now || function () { return Date.now(); };
  var box = doc.getElementById("live-now-streams");
  if (!box) return null;
  var scheduleEl = doc.getElementById("live-schedule");
  var schedule = {};
  try { schedule = JSON.parse((scheduleEl && scheduleEl.textContent) || "{}"); } catch (e) { schedule = {}; }
  var etag = null, file = null, http = null, timer = null, stopped = false, onDraw = null, votesFile = null;

  function draw() {
    if (onDraw) onDraw();
    var v = L.view(file, schedule, now(), http);
    var statusEl = doc.getElementById("live-now-status");
    if (statusEl) statusEl.textContent = v.status.sentence
      + (v.live.length ? ". " + C.tr("live.cc", "Captions come from YouTube, where a stream has them: CC on the player turns them on and off.") : "");
    v.live.forEach(function (c) {
      var said = L.latestVote(votesFile, c.row, schedule.bills);
      if (said) c.parts.head += said;
    });
    L.drawWall(doc, box, v.live);
    L.wallPresses(doc, box);
    // With a fresh look, the night's list of today's meetings gives way to the
    // ones no stream was found for; otherwise it stands as the night wrote it.
    var fresh = v.status.kind === "fresh";
    var today = doc.getElementById("live-now-today"), calH = doc.getElementById("live-now-cal-h");
    if (today) today.hidden = fresh;
    if (calH) calH.hidden = fresh && !v.nostream.length;     // every meeting found: nothing to head
    if (calH) calH.textContent = fresh
      ? C.tr("live.nostream_h", "On today's calendar, no stream found (checked {time})",
             { time: L.timeOf(file && file.checked) })
      : C.tr("live.cal_h", "On today's calendar");
    [["live-now-scheduled", v.scheduled], ["live-now-nostream", v.nostream], ["live-now-earlier", v.earlier]]
      .forEach(function (x) {
        var el = doc.getElementById(x[0]);
        if (el) { el.innerHTML = x[1].join(""); el.hidden = !x[1].length; }
        // An empty list shows no heading (the site's rule).
        var h = doc.getElementById(x[0] + "-h");
        if (h) h.hidden = !x[1].length;
      });
  }

  function poll() {
    if (stopped) return Promise.resolve();
    var headers = etag ? { "If-None-Match": etag } : {};
    return Promise.resolve(fetchImpl("/api/live/streams", { headers: headers })).then(function (r) {
      http = r.status;
      if (r.status === 304) return null;
      if (r.status === 404) { stopped = true; file = null; return null; }   // no binding: say so, ask no more
      if (!r.ok) return null;
      etag = r.headers.get("ETag");
      return r.json().then(function (j) { file = j; });
    }).catch(function () { http = 0; }).then(draw);
  }

  function schedule_() {
    clearTimeout(timer);
    if (!stopped && !doc.hidden) timer = setTimeout(function () { poll().then(schedule_); }, L.POLL_MS);
  }
  doc.addEventListener("visibilitychange", function () {
    if (doc.hidden) clearTimeout(timer);
    else poll().then(schedule_);
  });
  var first = poll().then(schedule_);
  // The session card: asked for only on a day the night's schedule has a
  // sitting on (no request on any other day).
  // Keyed on the reader's session day (L.readerDay), as the dated page it
  // links to is: a sitting past midnight keeps its card until 06:00. Checked
  // again on every streams poll, so a page left open overnight finds the next
  // morning's sitting.
  var votesBox = doc.getElementById("live-now-votes");
  // Started, and stopped, from each streams answer: never before the first
  // (a 404 there is no binding, and nothing more is asked), and not on a day
  // with no sitting, so a page left open asks nothing until the next one.
  function sessionVotes() {
    var sitting = votesBox && L.sessionBodies(schedule, null, L.readerDay(now())).length;
    if (stopped || !sitting) {
      if (out.votes) { out.votes.stop(); out.votes = null; }
      if (votesBox && !stopped) { votesBox.innerHTML = ""; votesBox.hidden = true; }
      return;
    }
    // A new reader's day (06:00): the last day's poller, finished or not, goes,
    // and a fresh one asks for the new day.
    if (out.votes && out.votesDay !== L.readerDay(now())) { out.votes.stop(); out.votes = null; }
    if (out.votes) return;
    out.votesDay = L.readerDay(now());
    out.votes = L.poller({ fetch: fetchImpl, doc: doc,
      url: function () { return "/api/live/votes/" + L.readerDay(now()); },
      every: function (f) { return L.votesEvery(f, now()); },
      onFile: function (f, code) {
        var newer = JSON.stringify(f && f.rollcalls) !== JSON.stringify(votesFile && votesFile.rollcalls);
        votesFile = f;
        var bodies = L.sessionBodies(schedule, f, L.readerDay(now()));
        votesBox.innerHTML = bodies.map(function (b) { return L.sessionCard(f, b, now(), code, schedule.bills); }).join("");
        votesBox.hidden = !bodies.length;
        if (newer && file) { onDraw = null; draw(); onDraw = sessionVotes; }     // the tile's latest vote
      } });
  }
  var out = { poll: poll, draw: draw, first: first, votes: null,
              stop: function () { stopped = true; clearTimeout(timer); if (out.votes) out.votes.stop(); } };
  onDraw = sessionVotes;
  return out;
};

// ---- the session-day pages (sections 4.2 and 4.3) --------------------------------
L.daysBetween = function (a, b) {
  return Math.round((Date.parse(b + "T12:00:00Z") - Date.parse(a + "T12:00:00Z")) / 86400000);
};

function getJSON(fetchImpl, url) {
  return Promise.resolve(fetchImpl(url, { headers: {} })).then(function (r) {
    return r && r.ok ? r.json() : null;
  }).catch(function () { return null; });
}

// ---- the morning page: the day's dated address, filled as votes are read --------
/* global voteHead, voteChip, billCard */
// One roll call as the session page's vote block (build_session_pages
// .vote_html's .dvote): its question with components' voteHead, the
// outcome chip with voteChip where the clerk's docket gives one, and the
// count. No time and no names on the day (the owner, 30 October 2026).
L.voteBlock = function (r, body) {
  var passed = L.passedOf(r);
  var bill = String(r.bill || "").split("/")[1] || "";
  // The motion read as the session page reads it (motion_chip:
  // motions.classify against votes.json's rows), so the head and the chip are
  // the record's words for the same vote: "Ought to Pass (OTP, ...)" and
  // "Motion Passed: Bill Passed", not the clerk's bare "OTP".
  var k = L.motionOf(r, body);
  var words = String(r.question || "").trim();
  var head = typeof voteHead === "function" ? voteHead(k.mk, words, k.mf) : C.esc(words);
  var rec = k.mrec && words
    ? '<p class="rcrec">' + C.esc(C.tr("votes.in_record", "In the record:")) + " " + C.esc(k.mrec) + "</p>" : "";
  var res = passed === null
    ? '<span class="lv-outcome">' + C.esc(C.tr("votes.no_outcome", "outcome not yet in the docket")) + "</span>"
    : (typeof voteChip === "function" ? voteChip(k.mk, passed, bill, k.mf) : "");
  return '<div class="dvote" data-rc="' + C.esc(r.id) + '"><p class="dvh">' + head + "</p>"
    + '<p class="dvr">' + res + " <b>" + (Number(r.yeas) || 0) + "&ndash;" + (Number(r.nays) || 0) + "</b> "
    + C.esc(C.tr("votes.on_roll_call", "on a roll call")) + "</p>" + rec + "</div>";
};

// ---- IN SHORT: the day's votes said as the session page says them -------------
// build_session_pages.closing_html and vote_said, for what a live roll call
// carries: its question, its count, the outcome a source gives (the record's
// passed, else the clerk's docket), and the threshold it needed. The words are
// closing.json's (WORDBOOK.closing) and narrative.py's, which the night writes
// into the page (#live-words). What the day cannot know -- the bill's history,
// a passage left pending, what the votes mean for the bill -- is not said:
// the votes' own sentences and nothing more (the manager's rule, 30 October
// 2026). preflight's _in_short_twin runs this and vote_said over every roll
// call on disk and fails on one sentence that differs.
function motionsOf() {
  return root.GRMotions || (typeof module === "object" && typeof require === "function" ? require("./motions.js") : null);
}
L.motionOf = function (r, body) {
  var M = motionsOf(), bill = String(r.bill || "").split("/")[1] || "";
  var rows = typeof WORDBOOK !== "undefined" ? WORDBOOK.votes.motions : undefined;
  return M ? M.classify(r.question || "", bill, body, rows) : { mk: "", mf: {} };
};
var MOVER_RE = /\s*\((?:Rep|Sen)\.[^)]+\)\s*$/;
var LEAD_MOVER_RE = /^Sen\.\s+(?:[A-Z][\w'’.\-]*\s+){1,3}?(?=(?:Moved?|Accedes|Refused|Waived)\b)/i;
var MOVED_RE = /^Moved?\s+(?:to\s+)?/i;
var AMENDMENT_NUMBER = /\b(\d{4}-\d{3,4}[a-z]?)\b|\{(\d{3,4})\}|#\s*(\d{3,4}[a-z]?)\b(?!-)/g;
var AGAIN_AMENDMENT = / was (adopted|rejected|withdrawn|offered|proposed)\b/;
// narrative.split_mover's motion: the words without the mover.
L.splitMover = function (action) {
  var a = String(action || "").trim();
  if (MOVER_RE.test(a)) return a.replace(MOVER_RE, "").trim();
  var m = LEAD_MOVER_RE.exec(a);
  if (m) { var rest = a.slice(m[0].length).trim(); return rest.replace(MOVED_RE, "").trim() || rest; }
  return a;
};
L.amendmentNumbers = function (text) {
  var out = [], m;
  AMENDMENT_NUMBER.lastIndex = 0;
  while ((m = AMENDMENT_NUMBER.exec(String(text || "")))) {
    var x = m[1] || m[2] || m[3];
    if (out.indexOf(x) < 0) out.push(x);
  }
  return out;
};
function say(W, key, vals) {
  var s = W.closing.sentences[key];
  Object.keys(vals).forEach(function (k) { s = s.split("{" + k + "}").join(String(vals[k])); });
  return s;
}
// needed_words: "three-fifths" or "two-thirds" where a motion failed with more
// yeas than nays because it needed that much. A live roll call carries no
// threshold (the Worker never works one out), so a motion votes.json says
// needs two thirds is given the night record's: two thirds of those voting,
// rounded up (L.twoThirds). Without it, "rejected a motion to suspend its
// rules on a roll call 220-150" read as a contradiction (the reader review,
// 6 November 2026).
L.twoThirds = function (mk, r) {
  var rows = typeof WORDBOOK !== "undefined" ? WORDBOOK.votes.motions : {};
  var row = Object.prototype.hasOwnProperty.call(rows, mk) ? rows[mk] : null;
  var y = Number(r.yeas), n = Number(r.nays);
  return row && /\btwo thirds\b/.test(row.gloss || "") && isFinite(y) && isFinite(n) ? Math.ceil((y + n) * 2 / 3) : null;
};
function neededWords(r, carried, mk) {
  var y = Number(r.yeas), n = Number(r.nays), need = r.threshold_needed || L.twoThirds(mk, r);
  if (carried !== false || !isFinite(y) || !isFinite(n) || y <= n) return "";
  var tot = y + n;
  if (need && need === Math.ceil(tot * 2 / 3)) return "two-thirds";
  if (need && need === Math.ceil(tot * 3 / 5)) return "three-fifths";
  return "";
}
// vote_said for one live roll call. W: {closing: WORDBOOK.closing,
// recommendation: [[opening, verb], ...] (narrative.RECOMMENDATION, in its
// order), roll_call: narrative.VOTE_KIND's words for a roll call}.
L.voteSaid = function (r, body, W) {
  var k = L.motionOf(r, body), mk = k.mk || "";
  var words = String(r.question || "").trim();
  var carried = L.passedOf(r);
  var chamber = body === "S" ? "Senate" : "House";
  var counted = r.yeas != null && r.nays != null;
  var how = " on a " + W.roll_call + (counted ? " " + r.yeas + "–" + r.nays : "");
  var done = carried === true ? "adopted" : carried === false ? "rejected" : "open";
  var CL = W.closing, own = function (o, x) { return Object.prototype.hasOwnProperty.call(o, x); };
  // A vote on the Governor's veto, said as the night's page says one: its
  // docket row makes the record's vote a veto (session_days, it.veto), and
  // the live question is the same vote ("Veto Override", "VETO MESSAGE -
  // Roll Call Required"), read as override_first or override_second.
  if (mk.indexOf("override") === 0) {
    var key0 = carried === true ? "overridden" : carried === false ? "sustained" : "override_open";
    return say(W, key0, { chamber: chamber, tally: counted ? " " + r.yeas + "–" + r.nays : "",
                          how: " on a " + W.roll_call });
  }
  if (!words || mk === "unnamed") return say(W, "unnamed_" + done, { chamber: chamber, how: how });
  if (own(CL.who, mk) || mk === "enrolled_amendment") {
    var amds = L.amendmentNumbers(words), num = amds.length ? " (" + amds.join(", ") + ")" : "";
    if (mk === "enrolled_amendment" && carried) return say(W, "enrolled", { num: num, how: how });
    var who = (own(CL.who, mk) && CL.who[mk]) || "An enrolled bill amendment";
    return say(W, "amd_" + done, { who: who, num: num, how: how, by: "" });
  }
  var rec = {};
  W.recommendation.forEach(function (p) { rec[p[0]] = p[1]; });
  var nk = own(CL.narrative_key, mk) ? CL.narrative_key[mk] : "";
  var verb = own(rec, nk) ? rec[nk] : null;
  if (!verb) {
    var fill = k.mf || {};
    var sk = mk === "vacate_referral" && fill.Committee ? mk + "_to" : mk;
    var said = own(CL.vote_said, sk) ? CL.vote_said[sk] : null;
    verb = said ? said.split("{committee}").join(fill.Committee || "") : null;
  }
  if (!verb && !mk) {
    var low = L.splitMover(words).toLowerCase();
    var hit = W.recommendation.filter(function (p) { return low.indexOf(p[0]) === 0; })[0];
    verb = hit ? hit[1] : null;
  }
  if (!verb) return say(W, "quoted_" + done, { chamber: chamber, words: words, how: how });
  var needed = neededWords(r, carried, mk);
  if (needed) return say(W, "rejected_short", { chamber: chamber, verb: verb, how: how, needed: needed });
  var key = carried === true ? "voted" : carried === false ? "rejected" : "open";
  return say(W, key, { chamber: chamber, verb: verb, how: how });
};
// closing_html: each vote's sentence in the day's order, a second vote in the
// same words said "again"; "" with no vote.
L.inShort = function (rcs, body, W) {
  var chamber = body === "S" ? "Senate" : "House", lead = "The " + chamber + " ", said = [];
  (rcs || []).forEach(function (r) {
    var s = L.voteSaid(r, body, W);
    if (s && said.indexOf(s) >= 0) {
      s = s.indexOf(lead) === 0 ? lead + "again " + s.slice(lead.length) : s.replace(AGAIN_AMENDMENT, " was $1 again");
    }
    if (s) said.push(s);
  });
  if (!said.length) return "";
  // A space after the label: shown as a block, it runs into the sentence
  // for a screen reader and a copy without one ("In shortThe House ...").
  return '<p class="dsum"><span class="dsumlab">' + C.esc(C.tr("votes.in_short", "In short")) + "</span> "
    + C.esc(said.join(" ")) + "</p>";
};
// The day's roll calls of `body`, by bill, each bill's in the day's order:
// {bills: [[id, [rc]]] in the order each bill was first voted on, nobill: [rc]}.
L.byBill = function (rollcalls, body) {
  var rcs = (rollcalls || []).filter(function (r) { return r.body === body; })
    .slice().sort(function (a, b) { return a.seq - b.seq; });
  var order = [], by = {}, nobill = [];
  rcs.forEach(function (r) {
    var id = String(r.bill || "").split("/")[1] || "";
    if (!id) { nobill.push(r); return; }
    if (!by[id]) { by[id] = []; order.push(id); }
    by[id].push(r);
  });
  return { bills: order.map(function (id) { return [id, by[id]]; }), nobill: nobill };
};

// The morning page (build_live_session.write_morning): #live-day, and the
// day's cards in #lv-cards, each with its .lv-rcs place. Polls only while
// the page's day is the reader's (L.readerDay), and stops when the day is
// finished (L.votesDone).
L.startDay = function (doc, opts) {
  opts = opts || {};
  var fetchImpl = opts.fetch || root.fetch;
  var now = opts.now || function () { return Date.now(); };
  var el = doc.getElementById("live-day");
  if (!el) return null;
  var day = el.getAttribute("data-day") || "", body = el.getAttribute("data-body") === "S" ? "S" : "H";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return null;
  var bills = {};
  try { bills = JSON.parse((doc.getElementById("live-bills") || {}).textContent || "{}"); } catch (e) { bills = {}; }
  // The words In short says the votes in: narrative.py's, which the night
  // wrote into the page, and closing.json's, which components.js carries.
  var W = null;
  try {
    var pw = JSON.parse((doc.getElementById("live-words") || {}).textContent || "null");
    if (pw && typeof WORDBOOK !== "undefined" && WORDBOOK.closing) W = { closing: WORDBOOK.closing,
      recommendation: pw.recommendation, roll_call: pw.roll_call };
  } catch (e) { W = null; }
  function block(r) { return L.voteBlock(r, body); }
  var box = doc.getElementById("lv-cards"), nob = doc.getElementById("lv-nobill"), nobSec = doc.getElementById("nobill");
  var places = {};                                 // bill id -> its .lv-rcs
  Array.prototype.slice.call((box && box.querySelectorAll && box.querySelectorAll(".lv-rcs")) || []).forEach(function (x) {
    places[x.getAttribute("data-bill")] = x;
  });
  // A bill voted on that is not on the calendar: its card, appended in the
  // order its first vote arrives.
  function placeFor(id, r) {
    if (places[id]) return places[id];
    if (!box || typeof billCard !== "function") return null;
    var wrap = doc.createElement("div");
    wrap.className = "lv-added";
    wrap.innerHTML = billCard({ id: id, href: L.billHref(r, bills) || "", n: id.replace(/^([A-Z]+)(\d)/, "$1 $2"),
                                title: "", open: null,
                                line: '<p class="lv-offcal">' + C.esc(C.tr("votes.off_calendar",
                                        "Voted on today; not on the day's calendar.")) + "</p>"
                                      + '<div class="lv-rcs" data-bill="' + C.esc(id) + '"></div>' });
    box.appendChild(wrap);
    var none = doc.getElementById("lv-none");
    if (none) none.hidden = true;
    places[id] = wrap.querySelector(".lv-rcs");
    return places[id];
  }
  function draw(f, code) {
    var g = L.byBill(f && f.rollcalls, body);
    g.bills.forEach(function (x) {
      var place = placeFor(x[0], x[1][0]);
      // The votes, then In short. The night's pending line was in this
      // place, and the first vote replaces it.
      if (place) place.innerHTML = x[1].map(block).join("") + (W ? L.inShort(x[1], body, W) : "");
    });
    // THE DAY OVER, A BILL STILL PENDING HAD NO ROLL CALL: decided by voice,
    // by division or on the consent calendar, or not reached. Its pending
    // line would say "Pending" all evening (the reader review, 6 November
    // 2026), so it says what the page knows instead.
    if (L.votesDone(f)) {
      var voted = {};
      g.bills.forEach(function (x) { voted[x[0]] = true; });
      Object.keys(places).forEach(function (id) {
        var p = places[id];
        if (!voted[id] && p && /lv-pending/.test(p.innerHTML || "")) {
          p.innerHTML = '<p class="lv-pending">' + C.esc(C.tr("votes.no_roll_call",
            "No roll call on this bill was read today. The night's record will say what happened to it.")) + "</p>";
        }
      });
    }
    if (nob) nob.innerHTML = g.nobill.map(block).join("");
    if (nobSec) nobSec.hidden = !g.nobill.length;
    var say = doc.getElementById("live-day-status");
    if (say) say.textContent = L.votesSentence(f, now(), body, code, day);
  }
  var votes = L.poller({ fetch: fetchImpl, doc: doc,
    url: function () { return "/api/live/votes/" + day; },
    // On the day, at the day's pace; before it (a page the night wrote at
    // 04:17, opened before 06:00) every two minutes, so a tab left open finds
    // the day's votes (the reader review, 5 November 2026); after it, never.
    every: function (f) {
      var r = L.readerDay(now());
      return r === day ? L.votesEvery(f, now()) : r < day ? L.VOTES_SLOW_MS : 0;
    },
    onFile: function (f, code) { draw(f, code); } });
  return { votes: votes, first: votes.first, stop: function () { votes.stop(); } };
};

// The dated session-day page's overlay (section 4.3): the night's hook,
// <div id="live-votes" data-day="2027-01-07" data-body="H" hidden>. For a
// page within the last 14 days, the live roll calls the record lacks are
// drawn, marked provisional; the page polls only while its date is today in
// New Hampshire, and older pages ask nothing. With no record file to compare
// against, nothing is drawn: a roll call the page already shows must never
// appear twice.
L.OVERLAY_DAYS = 14;
L.startOverlay = function (doc, opts) {
  opts = opts || {};
  var fetchImpl = opts.fetch || root.fetch;
  var now = opts.now || function () { return Date.now(); };
  var el = doc.getElementById("live-votes");
  if (!el) return null;
  var d = el.getAttribute("data-day") || "", body = el.getAttribute("data-body") === "S" ? "S" : "H";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return null;
  var age = L.daysBetween(d, L.nhDate(now()));
  if (!(age >= 0 && age <= L.OVERLAY_DAYS)) return null;
  var out = { votes: null, stop: function () { if (out.votes) out.votes.stop(); } };
  out.first = getJSON(fetchImpl, "/session/" + body + "/" + d + ".json").then(function (record) {
    if (!record || record.date !== d) return;
    out.votes = L.poller({ fetch: fetchImpl, doc: doc,
      url: function () { return "/api/live/votes/" + d; },
      every: function (f) { return L.nhDate(now()) === d ? L.votesEvery(f, now()) : 0; },
      onFile: function (f) {
        var rows = L.overlay(record, f, body);
        el.innerHTML = rows.length
          ? "<h2>" + C.esc(C.tr("votes.overlay_head", "Read during the day")) + "</h2>"
            + '<p class="lv-status">' + C.esc(C.tr("votes.overlay_why",
              "These roll calls were read from the General Court's database and are not in the night's record yet. The record replaces them.")) + "</p>"
            + '<ol class="lv-votes">' + L.votesItems(f, body, undefined, { rollcalls: rows, rings: true, provisional: true }).join("") + "</ol>"
          : "";
        el.hidden = !rows.length;
      } });
    return out.votes.first;
  });
  return out;
};

// ---- a committee's page: its live stream at the top (section 1.6) ----------------
// Whether `t` is in the Worker's day window (live_gen.WINDOW, which the hook
// carries): weekdays, New Hampshire hours [from, to).
L.inWindow = function (t, win) {
  var p = nhParts(t), h = Number(p.hh);
  var wd = new Date(p.date + "T12:00:00Z").getUTCDay();      // 0 Sunday, 6 Saturday
  return wd >= 1 && wd <= 5 && h >= win.from && h < win.to;
};
// Whether a stream is this committee's: its title stem equals one of the
// committee's stems, or begins with one and a space; it does not so match a
// longer committee's name (`not`, live_hook.longer: the Senate's Education
// never takes Education Finance's stream); its chamber is the committee's
// (where the committee has one); and it is no session stream.
L.isCommittees = function (s, match, chamber, not) {
  if (!s || L.sessionOf(s.title)) return false;
  if (chamber && s.chamber && s.chamber !== chamber) return false;
  var st = L.stem(s.title);
  var hit = function (m) { return m && (st === m || st.indexOf(m + " ") === 0); };
  return (match || []).some(hit) && !(not || []).some(hit);
};
L.SOON_MS = 15 * MINUTE;
// What the committee's card list is from one streams file: [{video, kind:
// "live" | "soon", at}], newest first. A file more than 5 minutes past its
// next_check, or for another day, says nothing (null): the page then makes
// no claim of its own.
L.committeeStreams = function (file, now, match, chamber, not) {
  if (!file || !file.status || !file.status.ok || file.day !== L.nhDate(now) || !file.next_check
      || +now > Date.parse(file.next_check) + 5 * MINUTE) return null;
  var out = [];
  (file.streams || []).forEach(function (s) {
    if (!L.isCommittees(s, match, chamber, not)) return;
    if (s.status === "live") out.push({ video: s.video, kind: "live", at: s.started || s.scheduled || "" });
    else if (s.status === "upcoming" && s.scheduled && Date.parse(s.scheduled) - now <= L.SOON_MS
             && Date.parse(s.scheduled) >= +now - L.SOON_MS) {
      out.push({ video: s.video, kind: "soon", at: s.scheduled });
    }
  });
  return out.sort(function (a, b) { return a.at < b.at ? 1 : a.at > b.at ? -1 : 0; });
};
function liveTitle(name) { return C.tr("committee.live_title", "Live stream of {name}", { name: name }); }

// The page part. The hook is the night's (live_hook.py); `opts` as L.start's.
L.startCommittee = function (doc, opts) {
  opts = opts || {};
  var fetchImpl = opts.fetch || root.fetch;
  var now = opts.now || function () { return Date.now(); };
  var el = doc.getElementById("live-now");
  if (!el) return null;
  var match = [], not = [], win = { from: 7, to: 20 };
  try { match = JSON.parse(el.getAttribute("data-match") || "[]"); } catch (e) { match = []; }
  try { not = JSON.parse(el.getAttribute("data-not") || "[]"); } catch (e) { not = []; }
  try { win = JSON.parse(el.getAttribute("data-window") || "") || win; } catch (e) { /* the default */ }
  var chamber = el.getAttribute("data-chamber") || "", name = el.getAttribute("data-name") || "";
  var code = el.getAttribute("data-committee") || "";
  // A neutral name for the region: it says nothing of whether anything is live.
  if (el.setAttribute) el.setAttribute("aria-label", liveTitle(name));
  var etag = null, file = null, timer = null, stopped = false, carrying = false, agenda = null, agendaDay = null;
  var cards = {};                                   // video -> {card, kind, at}

  function playing(card) { return !!(card && card.querySelector && card.querySelector("iframe")); }
  function head(c) {
    var t = c.kind === "soon"
      ? C.tr("committee.scheduled", "Scheduled to stream at {time}", { time: L.timeOf(c.at) })
      : C.tr("committee.live_now", "Live now");
    var since = c.kind === "live" && c.at ? C.tr("live.since", "Live since {time}", { time: L.timeOf(c.at) }) : "";
    // Not a heading: the card sits above the page's own <h1>. The section is
    // named for a screen reader instead (aria-label, below).
    return '<p class="lv-name">' + C.esc(t) + "</p>" + (since ? '<p class="lv-since">' + C.esc(since) + "</p>" : "");
  }
  function ended(card, at) {
    var h = card.querySelector(".lv-head");
    if (h) h.innerHTML = '<p class="lv-name">' + C.esc(C.tr("committee.ended", "Ended at {time}", { time: L.timeOf(at) }))
      + '</p><p class="lv-since">' + C.esc(C.tr("committee.ended_note",
        "The recording reaches this page's Videos tab after the next nightly update.")) + "</p>";
    card.setAttribute("data-ended", "1");
  }
  // Today's calendar card for this committee, from the night's schedule:
  // asked for while a card is shown, until it has been read once that day
  // (a failed read is asked again on the next answer).
  function withAgenda() {
    var today = L.nhDate(now());
    if (agendaDay === today) return Promise.resolve();
    var get = fetchImpl;
    return Promise.resolve(get("/live/schedule.json", { headers: {} })).then(function (r) {
      if (!r || !r.ok) return;
      return r.json().then(function (s) {
        var rows = (s && s.days && s.days[today]) || [];
        var row = rows.filter(function (x) { return x.href === "/committee/" + code && x.card; })[0];
        agenda = row ? row.card : null;
        agendaDay = today;
      });
    }).catch(function () { /* asked again next time */ });
  }
  // When the stream ended, by YouTube's own clock where the file has it.
  function endedAt(video) {
    var s = ((file && file.streams) || []).filter(function (x) { return x.video === video; })[0];
    return (s && s.ended) || new Date(+now()).toISOString();
  }
  // `list` null: the answer is stale or failed, and says nothing. A card
  // being watched keeps its player, and its words go (nothing is claimed);
  // any other card goes.
  function draw(list) {
    var keep = {}, unknown = list === null;
    (list || []).forEach(function (c) {
      keep[c.video] = true;
      var have = cards[c.video];
      if (!have) {
        var card = doc.createElement("article");
        card.className = "lv-card";
        card.setAttribute("data-video", c.video);
        card.innerHTML = '<div class="lv-head"></div>'
          + (c.kind === "live" ? stub({ video: c.video }, liveTitle(name)) : "") + '<div class="lv-foot"></div>';
        // NEWEST FIRST, without moving a card already there (a moved frame
        // reloads): before the first card that started earlier.
        var before = null;
        Object.keys(cards).forEach(function (v) {
          var o = cards[v];
          if (o.at < c.at && (!before || o.at > cards[before].at)) before = v;
        });
        if (before && el.insertBefore) el.insertBefore(card, cards[before].card);
        else el.appendChild(card);
        have = cards[c.video] = { card: card, kind: c.kind, at: c.at };
      } else if (have.kind === "soon" && c.kind === "live") {
        // It started: the card gains its stub, in place.
        have.card.innerHTML = '<div class="lv-head"></div>' + stub({ video: c.video }, liveTitle(name)) + '<div class="lv-foot"></div>';
        have.kind = "live";
      }
      if (have.card.getAttribute("data-ended")) return;
      var h = have.card.querySelector(".lv-head"), f = have.card.querySelector(".lv-foot");
      if (h) h.innerHTML = head(c);
      if (f) f.innerHTML = youtube({ video: c.video }) + (agenda ? '<div class="lv-agenda">' + agenda + "</div>" : "");
    });
    Object.keys(cards).forEach(function (v) {
      if (keep[v]) return;
      var c = cards[v];
      if (c.kind === "live" && playing(c.card)) {
        if (unknown) {
          if (!c.card.getAttribute("data-ended")) {
            var h = c.card.querySelector(".lv-head");
            if (h) h.innerHTML = "";
          }
        } else if (!c.card.getAttribute("data-ended")) ended(c.card, endedAt(v));
      } else {
        c.card.remove();
        delete cards[v];
      }
    });
    el.hidden = !Object.keys(cards).length;
    strip();
  }
  // THE VIDEOS TAB'S BAR (PATCHES.md 4's hook, <div class="lv-strip" hidden>
  // in its sticky strip): one line while a stream of this committee is live
  // and its card has scrolled out of view, with a button back to it. The
  // card itself is never sticky. app.js draws the strip, and draws it again,
  // so the bar is looked up each time and its button heard on the document.
  // Without the hook, nothing.
  var outOfView = false;
  function strip() {
    var bar = doc.querySelector ? doc.querySelector(".lv-strip") : null;
    if (!bar) return;
    var live = Object.keys(cards).filter(function (v) { return cards[v].kind === "live" && !cards[v].card.getAttribute("data-ended"); });
    var watching = live.some(function (v) { return playing(cards[v].card); });
    if (!live.length || !outOfView) { bar.hidden = true; return; }
    bar.innerHTML = '<span class="lv-strip-t">' + C.esc(watching ? C.tr("committee.playing", "Playing live")
        : C.tr("committee.is_live", "{name} is live now", { name: name })) + "</span> "
      + '<button type="button" class="lv-strip-go">' + C.esc(C.tr("committee.watch", "Watch")) + "</button>";
    bar.hidden = false;
  }
  doc.addEventListener("click", function (e) {
    if (e.target && e.target.closest && e.target.closest(".lv-strip-go") && el.scrollIntoView) el.scrollIntoView({ block: "start" });
  });
  if (root.IntersectionObserver) {
    new root.IntersectionObserver(function (entries) {
      outOfView = !entries[entries.length - 1].isIntersecting;
      strip();
    }).observe(el);
  }
  // A failed answer keeps the last file: whether it still says anything is
  // committeeStreams's to judge, by next_check (a blip is not an end).
  function poll() {
    if (stopped) return Promise.resolve();
    var headers = etag ? { "If-None-Match": etag } : {};
    var get = fetchImpl;
    return Promise.resolve(get("/api/live/streams", { headers: headers })).then(function (r) {
      if (r.status === 304) return r.status;
      if (r.status === 404) { stopped = true; file = null; return 404; }
      if (!r.ok) return r.status;
      etag = r.headers.get("ETag");
      return r.json().then(function (j) { file = j; return 200; });
    }).catch(function () { return 0; }).then(function (code) {
      if (code === 404) { draw(null); el.hidden = true; return; }     // no binding: hidden, and ask no more
      var list = L.committeeStreams(file, now(), match, chamber, not);
      carrying = !!(list && list.some(function (c) { return c.kind === "live"; }));
      if (!list) { draw(null); return; }                              // stale: nothing claimed
      return (list.length ? withAgenda() : Promise.resolve()).then(function () { draw(list); });
    });
  }
  // Inside the window, or while a stream shown is still live: a request a
  // minute while the tab is visible. Otherwise none; the clock is looked at
  // once a minute, which asks nobody anything.
  function due() { return !stopped && (L.inWindow(now(), win) || carrying); }
  function tick() {
    clearTimeout(timer);
    if (stopped) return;
    timer = setTimeout(function () { (due() && !doc.hidden ? poll() : Promise.resolve()).then(tick); }, L.POLL_MS);
  }
  doc.addEventListener("visibilitychange", function () {
    if (doc.hidden) clearTimeout(timer);
    else if (due()) poll().then(tick);
    else tick();
  });
  var first = (due() && !doc.hidden ? poll() : Promise.resolve()).then(tick);
  return { poll: poll, first: first, stop: function () { stopped = true; clearTimeout(timer); } };
};

// ONE PLAYS AT A TIME (section 1.6). When a player starts anywhere on the
// page -- the live card's or the Videos tab's, built by app.js's one
// delegated handler from a press on [data-embed] -- every other frame on the
// page is paused with YouTube's pauseVideo (the frames carry enablejsapi=1).
L.pauseOthers = function (doc, keepId) {
  Array.prototype.slice.call(doc.querySelectorAll("iframe[id^='yt_']")).forEach(function (f) {
    if (f.id === keepId) return;
    try { f.contentWindow.postMessage(JSON.stringify({ event: "command", func: "pauseVideo", args: [] }), "*"); } catch (e) { /* a frame not ready */ }
  });
};
L.onePlayer = function (doc) {
  doc.addEventListener("click", function (e) {
    var stubEl = e.target && e.target.closest && e.target.closest("[data-embed]");
    if (!stubEl) return;
    var pid = String(stubEl.getAttribute("data-embed") || "").split("|")[2];
    // After app.js's handler has built the frame.
    setTimeout(function () { L.pauseOthers(doc, "yt_" + pid); }, 0);
  });
};

if (typeof module === "object" && module.exports) module.exports = L;
else root.GRLive = L;
if (root && root.document && root.document.getElementById) {
  if (root.document.getElementById("live-now-streams")) L.start(root.document);
  if (root.document.getElementById("live-day")) L.startDay(root.document);
  if (root.document.getElementById("live-votes")) L.startOverlay(root.document);
  if (root.document.getElementById("live-now")) {
    L.startCommittee(root.document);
    L.onePlayer(root.document);
  }
}
})(typeof window !== "undefined" ? window : globalThis);
