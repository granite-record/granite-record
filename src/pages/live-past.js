// GRANITE_VERSION: 2026-12-23.1
/* THE VIDEOS PAGE'S PAST RECORDINGS (the owner, 23 December 2026: "a way to
   search or filter for committee videos by name, by date, etc."). live_past.py
   writes the section and the files this reads, live/past/<term>.json, a file
   a term; /live alone loads it.

   THE NEWEST TERM FIRST, AN OLDER ONE ONLY WHEN IT IS NEEDED. Nothing is read
   until the section comes near the window. Then the terms are read from the
   newest back, one at a time, for as long as the rows found do not fill the
   list: a search the newest term answers never reads the rest, and one it
   does not goes on by itself. Past that, "Look further back" beside the count,
   and under the last row, reads the term before.

   THE COUNT SAYS WHAT WAS READ: every recording found where every term the
   dates allow has been read, and else those found since the day the reading
   has reached.

   THE ADDRESS IS THE SEARCH: ?q=&body=&committee=&from=&to=, the names the
   votes page uses, so a link gives what is on the screen. Each choice is an
   entry of its own, and what is typed is one entry however many letters it
   takes, so Back undoes a step at a time.

   A ROW LEADS TO THE RECORDING on the page that plays it -- a committee's
   Videos tab, with the bills and their moments, or a chamber's session days
   -- and to the meeting's own page where the site has one. A recording no
   page lists leads to YouTube, under the channel's own title.

   THE PURE PART (P.*) takes rows and a state and gives rows, words or HTML;
   preflight runs it in node (_past_recordings_search). THE PAGE PART (start)
   draws it. */
(function (root) {
"use strict";
/* global clock, dateWords, termWords, esc, tr, icon, chip, kindChips, vwJoin, vwLength, billNumbers, need */
var C = {
  esc: function (v) { return esc(v); }, tr: function (k, en, vals) { return tr(k, en, vals); },
  day: function (iso) { return dateWords(iso, "medium", LANG); }, clock: function (t) { return clock(t, LANG); },
  length: function (s) { return vwLength(s); }, join: function (parts) { return vwJoin(parts); },
  term: function (t) { return termWords(t); }, icon: function (n) { return icon(n); },
  kinds: function (ks) { return kindChips(ks); }, chip: function (w) { return chip(w, "calkind k-other"); },
  numbers: function (q) { return billNumbers(q); }, get: function (f) { return need(f); }
};
var LANG = (root && root.GR_LANG) || "en";
var P = { PAGE: 25 };
var LISTED = 1, MET = 2, HOUSE = 4, SENATE = 8;
var FIELDS = ["q", "body", "committee", "from", "to"];
var MONTHS = "january february march april may june july august september october november december".split(" ");
// Words of a search that say no more than that a meeting was recorded.
var IDLE = {};
"a an and at by for from in of on or the to with committee committees meeting meetings video videos recording recordings"
  .split(" ").forEach(function (w) { IDLE[w] = 1; });

// ---- the state, and the address it is
P.blank = function () { return { q: "", body: "", committee: "", from: "", to: "" }; };
function day(v) { return /^(19|20)\d\d-\d\d-\d\d$/.test(v || "") ? v : ""; }
/* `known` is {committee's key: its chamber}: one the page does not know is no
   filter, and a committee decides the chamber where an address names both and
   they do not agree. */
P.read = function (search, known) {
  var u = new URLSearchParams(search || ""), st = P.blank();
  st.q = (u.get("q") || "").trim();
  st.body = { H: "H", S: "S", J: "J" }[u.get("body")] || "";
  var c = u.get("committee") || "";
  if (Object.prototype.hasOwnProperty.call(known || {}, c)) st.committee = c;
  if (st.committee && st.body && known[c] !== st.body) st.body = "";
  st.from = day(u.get("from")); st.to = day(u.get("to"));
  return st;
};
P.write = function (st) {
  var u = new URLSearchParams();
  FIELDS.forEach(function (k) { var v = String(st[k] || "").trim(); if (v) u.set(k, v); });
  return u.toString();
};
P.set = function (st) { return FIELDS.some(function (k) { return !!st[k]; }); };

// ---- a term's file as rows
P.rows = function (file) {
  var who = (file.who || []).map(function (w) { return { key: w[0], name: w[1], ch: w[2], how: w[3], path: w[4] }; });
  return (file.recordings || []).map(function (r) {
    var f = r[7] || 0, w = r[4] == null || r[4] < 0 ? null : who[r[4]];
    // A row cut short at its end had no committee, no flag, no bill to say.
    return { id: r[0], date: r[1] || "", began: r[2] || "", seconds: r[3] || 0, who: w || null,
             kinds: (r[5] || []).map(function (k) { return file.kinds[k]; }),
             bills: r[6] ? r[6].split(" ") : [], listed: !!(f & LISTED), met: !!(f & MET),
             ch: w ? w.ch : f & HOUSE ? "H" : f & SENATE ? "S" : "J",
             words: r[8] || "", years: r[9] || [], term: file.term };
  });
};

// ---- the words
P.norm = function (s) {
  return String(s == null ? "" : s).toLowerCase().replace(/&/g, " and ").replace(/['’]/g, "")
    .replace(/[^a-z0-9áéíóúñü]+/g, " ").trim();
};
/* What a reader typed: the bill numbers in it, a day written 5/12/2026, a
   chamber's sessions ("house session", which is not every House committee's
   executive session), and the words that are left. "HB 1042", "house bill
   1042" and "finance hb2". */
P.query = function (q) {
  var s = String(q || "").trim(), out = { bills: [], day: "", floor: "", words: [] };
  if (!s) return out;
  var whole = C.numbers(s);
  if (whole && whole.length) { out.bills = whole; out.any = true; return out; }
  s = s.replace(/\b(\d{1,2})\/(\d{1,2})\/(\d{4}|\d{2})\b/, function (_m, m, d, y) {
    out.day = (y.length === 2 ? "20" + y : y) + "-" + ("0" + m).slice(-2) + "-" + ("0" + d).slice(-2);
    return " ";
  }).replace(/\b(cacr|hcr|scr|hjr|sjr|hb|sb|hr|sr)\s*0*(\d+)\b/gi, function (_m, k, n) {
    out.bills.push(k.toUpperCase() + n);
    return " ";
  }).replace(/\b(house|senate|floor)\s+(?:floor\s+)?sessions?\b/i, function (_m, w) {
    out.floor = { h: "H", s: "S", f: "HS" }[w.charAt(0).toLowerCase()];
    return " ";
  });
  out.words = P.norm(s).split(" ").filter(function (w) { return w && !IDLE[w]; });
  return out;
};
// A row's own words, once: its committee's name and the letters it is known
// by ("HHS", "EDA"), its title or its division, its kinds of meeting, its day.
P.hay = function (r) {
  if (!r.hay) {
    var name = P.norm(r.who ? r.who.name : ""), d = r.date.split("-");
    var letters = name.split(" ").filter(function (w) { return w && !IDLE[w] && w !== "house" && w !== "senate"; })
      .map(function (w) { return w.charAt(0); }).join("");
    r.hay = [name, letters, r.who && r.who.how === "d" ? "floor" : "", P.norm(r.words), P.norm(r.kinds.join(" "))]
      .concat(d[2] ? [MONTHS[+d[1] - 1], String(+d[2]), d[0]] : []).join(" ").split(" ");
  }
  return r.hay;
};
// Every word is the start of one of the row's; a number is the whole of one.
P.said = function (r, words) {
  var hay = P.hay(r);
  return words.every(function (w) {
    var whole = /^\d+$/.test(w);
    return hay.some(function (h) { return whole ? h === w : h.indexOf(w) === 0; });
  });
};
P.pass = function (r, st, qy) {
  if (st.body && r.ch !== st.body) return false;
  if (st.committee && !(r.who && r.who.key === st.committee)) return false;
  if ((st.from || st.to || qy.day) && !r.date) return false;
  if (st.from && r.date < st.from || st.to && r.date > st.to) return false;
  if (qy.day && r.date !== qy.day) return false;
  if (qy.floor && !(r.who && r.who.how === "d" && qy.floor.indexOf(r.ch) >= 0)) return false;
  if (qy.bills.length) {
    var has = function (b) { return r.bills.indexOf(b) >= 0; };
    if (!(qy.any ? qy.bills.some(has) : qy.bills.every(has))) return false;
  }
  return P.said(r, qy.words);
};

// ---- which terms, and what has been found
// The terms a search can be answered by, newest first: those with a recording
// in the days asked for. `terms` is the page's index, [term, how many, the
// first day, the last].
P.scope = function (terms, st, qy) {
  var from = qy.day || st.from, to = qy.day || st.to;
  return terms.filter(function (t) {
    return (!from || t[3] && t[3] >= from) && (!to || t[2] && t[2] <= to);
  });
};
/* What the files read so far give: the rows, the next term to read or "",
   whether that term is to be read now -- to fill `want` rows, or because the
   reader asked for the first `deep` terms -- and the first day the reading
   has reached. The terms are taken in order and never past one that has not
   been read, so a row is never put in above one already shown. */
P.find = function (terms, files, st, want, deep) {
  var qy = P.query(st.q), scope = P.scope(terms, st, qy), rows = [], since = "", next = "";
  for (var i = 0; i < scope.length; i++) {
    var f = files[scope[i][0]];
    if (!f) { next = scope[i][0]; break; }
    rows = rows.concat(f.filter(function (r) { return P.pass(r, st, qy); }));
    since = scope[i][2] || since;
  }
  return { rows: rows, next: next, read: i, needed: !!next && (rows.length < want || i < (deep || 0)), since: since, qy: qy };
};
P.count = function (found, st, terms) {
  var n = found.rows.length, num = function (x) { return x.toLocaleString("en-US"); };
  if (!P.set(st))
    return C.tr("live.past_all", "{n} recordings, newest first",
      { n: num(terms.reduce(function (a, t) { return a + t[1]; }, 0)) });
  if (!n && !found.next) {
    var first = terms.reduce(function (a, t) { return t[2] && (!a || t[2] < a) ? t[2] : a; }, "");
    var to = found.qy.day || st.to;
    return C.tr("live.past_none", "No recording matches.") + (to && first && to < first
      ? " " + C.tr("live.past_begin", "The recordings begin on {day}.", { day: C.day(first) }) : "");
  }
  if (found.next)
    return n === 1 ? C.tr("live.past_one_since", "1 recording found since {day}", { day: C.day(found.since) })
      : C.tr("live.past_n_since", "{n} recordings found since {day}", { n: num(n), day: C.day(found.since) });
  return n === 1 ? C.tr("live.past_one", "1 recording found")
    : C.tr("live.past_n", "{n} recordings found", { n: num(n) });
};
P.back = function (found) {
  return found.next ? C.tr("live.past_back", "Look further back, in {term}", { term: C.term(found.next) }) : "";
};
// The button under the list: more of what was found, then the term before.
P.more = function (found, shown) {
  var left = found.rows.length - shown;
  return left > 0 ? C.tr("live.past_more", "Show {n} more", { n: Math.min(P.PAGE, left) }) : P.back(found);
};

// ---- one row
P.href = function (r) {
  if (!r.listed || !r.who) return "https://www.youtube.com/watch?v=" + encodeURIComponent(r.id);
  return r.who.path + "/videos" + (r.who.how === "d" ? "?term=" + r.term : "") + "#v-" + r.id;
};
P.meeting = function (r) {
  if (!r.met || !r.who || !r.date) return "";
  return r.who.how === "d" ? "/session/" + r.who.ch + "/" + r.date
    : r.who.path + (r.who.how === "c" ? "/sessions" : "") + "#day-" + r.date;
};
// The committee's name where it is known, with the channel's title under it
// where that says more; a conference and an unknown body are their title.
P.name = function (r) {
  if (!r.who || !r.who.how) return { name: r.words || (r.who ? r.who.name : ""), more: "" };
  if (r.listed) return { name: r.who.name, more: "", label: r.words };
  var bare = function (s) { return P.norm(s).replace(/^(house|senate) /, "").replace(/ committee$/, ""); };
  return { name: r.who.name, more: bare(r.words) === bare(r.who.name) ? "" : r.words };
};
P.bills = function (r, asked) {
  var all = r.bills.map(function (b, i) { return { id: b, year: r.years[i] || 0 }; });
  // The bill that was asked for, before the first of the rest.
  all.sort(function (a, b) { return (asked.indexOf(b.id) >= 0) - (asked.indexOf(a.id) >= 0); });
  var words = all.slice(0, 3).map(function (b) {
    var n = C.esc(b.id.replace(/^([A-Z]+)(\d)/, "$1 $2"));
    return b.year ? '<a href="/bill/' + b.year + "/" + C.esc(b.id.toLowerCase()) + '">' + n + "</a>" : n;
  });
  if (!words.length) return "";
  return words.join(", ") + (all.length > 3
    ? " " + C.esc(C.tr("live.past_bills_more", "and {n} more", { n: all.length - 3 })) : "");
};
P.row = function (r, asked) {
  var e = C.esc, nm = P.name(r), when = r.date ? C.day(r.date) : C.tr("live.past_undated", "Date not on record");
  var out = !r.listed || !r.who, meet = P.meeting(r), bills = P.bills(r, asked || []);
  var chips = (r.kinds.length ? C.kinds(r.kinds) : "") + (nm.label ? C.chip(nm.label) : "");
  var times = [r.began ? C.clock(r.began) : "", r.seconds ? C.length(r.seconds) : ""].filter(Boolean).map(e);
  return '<li class="lvp-row"><p class="lvp-d"><b>' + e(when) + "</b>"
    + (times.length ? ' <span class="lvp-t">' + C.join(times) + "</span>" : "") + "</p>"
    + '<div class="lvp-m"><p class="lvp-n"><a href="' + e(P.href(r)) + '"'
    + (out ? ' class="out" target="_blank" rel="noopener"' : "") + ">" + C.icon("play") + '<span translate="no">' + e(nm.name)
    + '</span><span class="sr">, ' + e(C.tr("live.past_of", "recording of {day}", { day: when })) + "</span></a></p>"
    + (nm.more ? '<p class="lvp-s" translate="no">' + e(nm.more) + "</p>" : "")
    + (chips || bills ? '<p class="lvp-b">' + chips + (chips && bills ? " " : "") + (bills ? "<span>" + bills + "</span>" : "") + "</p>" : "")
    + "</div>"
    + (meet ? '<p class="lvp-go"><a href="' + e(meet) + '">' + e(r.who.how === "d" ? C.tr("live.past_day", "The session day")
        : C.tr("live.past_meeting", "The meeting")) + '<span class="sr">, ' + e(nm.name + ", " + when) + "</span></a></p>" : "")
    + "</li>";
};

// ---- the page
P.start = function (doc, win) {
  var $ = function (id) { return doc.getElementById(id); };
  var form = $("lvp-form"), list = $("lvp-list"), data = $("lvp-index");
  if (!form || !list || !data) return;
  var terms = JSON.parse(data.textContent).terms, files = {}, asked = {}, failed = "";
  var pick = $("lvp-committee"), known = {}, near = false, focusAt = -1, timer = 0;
  var opts = [].slice.call(pick.options).filter(function (o) { return !!o.value; });
  opts.forEach(function (o) { known[o.value] = o.getAttribute("data-ch"); });
  var st = P.read(win.location.search, known);
  var held = function () { return (win.history.state && win.history.state.lvp) || {}; };
  var shown = Math.max(P.PAGE, +held().shown || 0), deep = +held().deep || 0;

  function put() {
    FIELDS.forEach(function (k) {
      var n = $("lvp-" + k);
      // What is being typed is the reader's until they leave the box.
      if (n && n.value !== st[k] && !(k === "q" && doc.activeElement === n && n.value.trim() === st.q)) n.value = st[k];
    });
    // Only the chamber's committees can be chosen while a chamber is.
    opts.forEach(function (o) { o.disabled = o.hidden = !!st.body && known[o.value] !== st.body; });
    [].forEach.call(pick.querySelectorAll("optgroup"), function (g) {
      g.hidden = [].every.call(g.children, function (o) { return o.hidden; });
    });
    $("lvp-clear").hidden = !P.set(st);
  }
  function read(term) {
    if (asked[term]) return;
    asked[term] = 1;
    C.get("live/past/" + term + ".json").then(function (f) { files[term] = P.rows(f); failed = ""; draw(); },
      function () { asked[term] = 0; failed = term; draw(); });
  }
  function draw() {
    var found = P.find(terms, files, st, shown, deep), say = $("lvp-count"), more = $("lvp-more"), back = $("lvp-back");
    put();
    if (!near) { say.textContent = P.set(st) ? "" : P.count(found, st, terms); return; }
    var broke = found.needed && failed === found.next, waiting = found.needed && !broke, rows = found.rows.slice(0, shown);
    if (waiting) read(found.next);
    list.innerHTML = rows.map(function (r) { return P.row(r, found.qy.bills); }).join("");
    say.textContent = broke ? C.tr("live.past_failed", "The list of recordings could not be read.")
      : waiting && (P.set(st) || !rows.length) ? C.tr("live.past_reading", "Reading the list…") : P.count(found, st, terms);
    var word = broke ? C.tr("live.past_again", "Try again") : waiting ? "" : P.more(found, shown);
    more.innerHTML = word ? '<button type="button" class="lvp-next">' + C.esc(word) + "</button>" : "";
    // Beside the count, while there are more found than are shown: a reader
    // after a year long past is not made to page down to it.
    back.hidden = broke || waiting || !P.set(st) || !found.next || found.rows.length <= shown;
    if (!back.hidden) back.textContent = P.back(found);
    // Show more puts the keyboard on the first row it brought.
    if (focusAt >= 0 && !waiting) {
      var li = list.children[focusAt], a = li && li.querySelector("a");
      if (a) a.focus({ preventScroll: false });
      focusAt = -1;
    }
  }
  function mark(typed) { return { lvp: { shown: shown, deep: deep, typed: !!typed } }; }
  function keep() {
    try { win.history.replaceState(mark(held().typed), "", win.location.href); } catch (_e) { /* the search stands */ }
  }
  /* The address. `typed` is a change made a letter or a digit at a time: the
     first is an entry, and those after it are written over it. */
  function address(typed) {
    var qs = P.write(st);
    if (qs === win.location.search.replace(/^\?/, "")) return;
    var how = typed && held().typed ? "replaceState" : "pushState";
    try { win.history[how](mark(typed), "", win.location.pathname + (qs ? "?" + qs : "")); }
    catch (_e) { /* an address that cannot be written leaves the search as it is */ }
  }
  function change(k, v, typed) {
    if (st[k] === v) return;
    st[k] = v; shown = P.PAGE; deep = 0; near = true;
    if (k === "body" && v && st.committee && known[st.committee] !== v) st.committee = "";
    address(typed); draw();
  }
  function wake() { if (!near) { near = true; draw(); } }

  form.addEventListener("submit", function (e) {
    e.preventDefault(); win.clearTimeout(timer);
    change("q", $("lvp-q").value.trim(), true);
  });
  $("lvp-q").addEventListener("input", function () {
    win.clearTimeout(timer);
    timer = win.setTimeout(function () { change("q", $("lvp-q").value.trim(), true); }, 200);
  });
  ["body", "committee"].forEach(function (k) {
    $("lvp-" + k).addEventListener("change", function () { change(k, $("lvp-" + k).value, false); });
  });
  ["from", "to"].forEach(function (k) {
    $("lvp-" + k).addEventListener("change", function () {
      // A year half typed is a day of the year 202: no filter yet.
      var v = $("lvp-" + k).value;
      if (!v || day(v)) change(k, v, true);
    });
  });
  $("lvp-clear").addEventListener("click", function () {
    st = P.blank(); shown = P.PAGE; deep = 0; address(false); draw(); $("lvp-q").focus();
  });
  $("lvp-more").addEventListener("click", function (e) {
    if (!e.target.closest || !e.target.closest("button")) return;
    if (failed) { failed = ""; draw(); $("lvp-count").focus(); return; }
    focusAt = list.children.length; shown = focusAt + P.PAGE;
    keep(); draw();
  });
  $("lvp-back").addEventListener("click", function () {
    deep = P.find(terms, files, st, 0).read + 1;
    keep(); draw(); $("lvp-count").focus();
  });
  win.addEventListener("popstate", function () {
    st = P.read(win.location.search, known); shown = Math.max(P.PAGE, +held().shown || 0);
    deep = +held().deep || 0; draw();
  });

  form.hidden = false;
  draw();
  if (P.set(st)) {
    // An address that names a search opens on it, and not on today's meetings;
    // a page come back to is where the reader left it.
    wake();
    if (!win.history.state && !win.scrollY) $("live-now-past").scrollIntoView();
  } else if (typeof win.IntersectionObserver === "function") {
    var io = new win.IntersectionObserver(function (es) {
      if (es.some(function (x) { return x.isIntersecting; })) { io.disconnect(); wake(); }
    }, { rootMargin: "600px" });
    io.observe($("live-now-past"));
  } else wake();
};

root.GRPAST = P;
P.words = C;
if (root.document && root.document.getElementById && root.document.getElementById("live-now-past")) P.start(root.document, root);
})(typeof window !== "undefined" ? window : globalThis);
