/*
 * The mail: one call to Resend, and the five emails this sends -- the
 * confirmation, the "you are following" a confirmation sends, a new link, the
 * daily and the weekly -- each in plain text and in simple HTML; and a sixth,
 * which only the preview sender's test send sends: a test's "nothing new".
 *
 * NO REPLY ADDRESS. Nothing here sets Reply-To, and every email says where to
 * go instead: the report box on a bill's, legislator's or committee's page,
 * or the feedback form. An inbox of replies would hold addresses, which is
 * what the rest of this is built to keep anyone from seeing.
 *
 * EVERY UPDATE CARRIES ITS WAY OUT. A manage link and an unsubscribe link in
 * the body, and the List-Unsubscribe and List-Unsubscribe-Post headers
 * (RFC 8058), which the large mail providers turn into their own one-click
 * button: they POST to the address in the header, which deletes the address
 * and everything it follows at once.
 *
 * NOTHING SAYS "NOW". The site is updated once a day, overnight, and every
 * update says that what it reports is as of then.
 *
 * AN EMAIL LOOKS LIKE THE SITE AND LEADS BACK TO IT. The person, 17 October
 * 2026, reading a daily, a weekly and the welcome email, asked for "a header
 * with the logo with Granite Record horizontal like it is in the site header"
 * and for the bills to have "hyperlinks to their pages on Granite Record". So
 * every email opens with the site's header, and every bill, law, legislator
 * and committee it names is a link to its page (names(), below). The layout is
 * tables and inline styles, which Gmail, Outlook and Apple Mail draw alike.
 */

import { ConfigError } from "./address.js";
import { AMENDMENT_NUM } from "./changes.js";
import { addDays, esc, nhClock, oneLine, parseKey, siteUrl } from "./common.js";
// THE SITE'S COLOURS AND WORDS, FROM THE SITE'S OWN FILES (23 October 2026).
// Every value an email shares with the site -- its inks, a status chip's
// colour, the vote ring's, the testimony forms, a study report's words, the
// mark's file and size -- is in site.gen.js, which src/pages/follow_site.py
// writes from the file the site draws it from. Change it there and run that;
// nothing here types one of them.
import { CHIP_WORDS, FOLLOW_BETA, MARK_FILE, SITE_PALETTE, STATUS_CLASS, STATUS_INK, STUDY_REPORT,
         TESTIFY_FORMS, VOTE_INK } from "./site.gen.js";
export { FOLLOW_BETA, STATUS_CLASS, STATUS_INK, TESTIFY_FORMS, VOTE_INK };

const RESEND = "https://api.resend.com/emails";

// One email to one address. Answers { ok, status } and never anything Resend
// said: its error messages name the address they refused, so the body of an
// error is not read at all.
// RESEND'S RATE LIMIT, MET ONCE AND WAITED OUT (22 October 2026). A 429 is
// Resend saying "not this second": the sender and a sign-up's confirmation
// share one team's limit, and a confirmation refused for it was lost while the
// reader was told it was on its way. So a 429 is waited out -- Resend's own
// retry-after, at most RETRY_WAIT_MOST seconds, or one second -- and the same
// request sent once more, under the same Idempotency-Key, so a retry can never
// send twice. A second 429 is the caller's to handle.
export const RETRY_WAIT_MOST = 5;

function retryWait(res) {
  const s = Number(res.headers?.get?.("retry-after"));
  return Math.min(RETRY_WAIT_MOST, Number.isFinite(s) && s > 0 ? s : 1) * 1000;
}

export async function sendMail(env, { to, subject, text, html, headers }, idempotencyKey) {
  const from = String(env.MAIL_FROM || "").trim();
  if (!env.RESEND_API_KEY || !from) throw new ConfigError();
  const ask = () => fetch(RESEND, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${env.RESEND_API_KEY}`,
      "Content-Type": "application/json",
      ...(idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {}),
    },
    body: JSON.stringify({ from, to: [to], subject, text, html,
                           ...(headers ? { headers } : {}) }),
  });
  let res = await ask();
  if (res.status === 429) {
    try { await res.body?.cancel(); } catch { /* nothing to read */ }
    await new Promise(r => setTimeout(r, retryWait(res)));
    res = await ask();
  }
  try { await res.body?.cancel(); } catch { /* nothing to read */ }
  return { ok: res.ok, status: res.status };
}

// ---- addresses of the private pages -------------------------------------------------
// The token goes after "#": a browser does not send that part to the server,
// so it is in no request address and no log. The one exception is the
// List-Unsubscribe header, which RFC 8058 has the mail provider POST to with a
// fixed body, so its token must be in the address -- and so it is in the
// request log of every request made to that address (wrangler tail, Workers
// Logs). It is the unsubscribe token, good for nothing but deleting the
// address; it opens no page that shows what is followed. A POST of the
// one-click body spends it, by deleting the address; a GET of it (a client
// that opens it in a browser) only shows the button, and the token stays
// current until the reader asks for a new link.
//
// Every email to one reader carries the same two links (address.js linksFor),
// until the reader asks for a new one.
export const manageLink = (origin, t) => `${origin}/api/follow/manage#t=${t}`;
export const unsubscribeLink = (origin, u) => `${origin}/api/follow/unsubscribe#u=${u}`;
export const confirmLink = (origin, t) => `${origin}/api/follow/confirm#t=${t}`;

export function listHeaders(origin, unsub) {
  return {
    "List-Unsubscribe": `<${origin}/api/follow/unsubscribe?u=${unsub}>`,
    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
  };
}

// ---- words ----------------------------------------------------------------------
const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
  "August", "September", "October", "November", "December"];
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

// A date as every page of the site writes one. The language sweep of 17
// October 2026 found the emails saying "Saturday 17 October 2026" where the
// site says "Saturday, October 17, 2026". These are components.js's dateWords
// in its "full" and "long" forms, and dayDate its "day" form; a Worker cannot
// load that browser script, so tests/follow/mail.test.js loads both and holds
// them to one answer.
export function longDate(day, weekday = false) {
  const [y, m, d] = String(day).split("-").map(Number);
  const s = `${MONTHS[m - 1]} ${d}, ${y}`;
  return weekday ? `${DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]}, ${s}` : s;
}

// The short forms (22 October 2026), components.js's "short" and default:
// "Oct 15" within the email's own year, "Sep 16, 2025" outside it. An
// entry's date stands in a narrow column of its own, so it is said short.
export function shortDate(day, year = "") {
  const [y, m, d] = String(day).split("-").map(Number);
  const s = `${MONTHS[m - 1].slice(0, 3)} ${d}`;
  return String(y) === String(year).slice(0, 4) ? s : `${s}, ${y}`;
}

// A BILL'S STATUS AS THE SITE'S CHIP (22 October 2026): its frame -- 3px
// corners, a 1px edge and a 3px bar -- on the white ground, the word in the
// palette's ink, which mail clients' dark modes leave readable (the palette
// test holds every email to both).
//
// THE BAR IN THE STATUS'S OWN COLOUR (the person, 22 October 2026: "similar
// elements to what's on the bill pages with ... color coded indicators").
// The site colours a chip by its word (chips.json "chip": Became Law green,
// Died red, Interim Study orange, ...; anything else is a bill still moving,
// blue); the email colours the bar alone, in the site's light-theme inks
// (app.css --st-*), and keeps the word dark, so the colour adds to the word
// and is never the only thing that says it. Both tables, STATUS_CLASS and
// STATUS_INK, are site.gen.js's, read from those two files.
export const statusInk = words => STATUS_INK[STATUS_CLASS[String(words || "").trim()] || "active"];
function statusChip(words) {
  return `<span style="display:inline-block;padding:0 8px;border:1px solid ${RULE};` +
    `border-left:4px solid ${statusInk(words)};border-radius:3px;color:${INK};` +
    `font-size:14px;line-height:1.6;font-weight:600">${esc(chipWord(words))}</span>`;
}

// THE SITE'S CHIP WORDS (the email pass, 29 October 2026: "the status words
// should match the site's chip words"). A bill card's chip says "In
// Committee" or "To the Governor" where the record says "In committee" or
// "Passed, awaiting the governor" (chips.json "short", components.card_word);
// "Now" said the record's words. This is card_word with no passage, as
// components.js's cardWord is, and its Title Case as titleWords; the words it
// reads are site.gen.js's CHIP_WORDS, from chips.json and meeting_kinds.json.
// The colour stays the record's word's (statusInk), as the site's does.
const TW_DASHES = ["-", "–", "—"];
function titleWords(s) {
  const t = s == null ? "" : String(s), shout = !/[a-z]/.test(t), words = t.split(" ");
  return words.map((w, i) => {
    if (CHIP_WORDS.capitals.includes(w.toUpperCase())) return w.toUpperCase();
    if (/[0-9]/.test(w) || (!shout && /^[^a-z]*[A-Z][^a-z]*[A-Z][^a-z]*$/.test(w))) return w;
    const low = w.toLowerCase();
    return i && !TW_DASHES.includes(words[i - 1]) && CHIP_WORDS.small.includes(low) ? low
      : low.replace(/^([^A-Za-z]*)([a-z])/, (m, a, b) => a + b.toUpperCase());
  }).join(" ");
}
export function chipWord(words) {
  const s = words == null ? "" : String(words).trim();
  if (Object.prototype.hasOwnProperty.call(CHIP_WORDS.short, s)) return CHIP_WORDS.short[s];
  const pre = CHIP_WORDS.short_prefix.find(x => s.startsWith(x[0]));
  return pre ? pre[1] : titleWords(s);
}

// A TALLY KEPT WHOLE (the email pass: "14–" at the end of one line and "0"
// at the start of the next). Every count of the form 14–0 or 201-163 in the
// words of an email's HTML is held on one line; nothing inside a tag is
// touched, so no address or attribute changes.
const TALLY = /\b\d{1,4} ?[–-] ?\d{1,4}\b/g;
export const keepWhole = html => String(html).replace(/>([^<]+)</g, (m, t) =>
  ">" + t.replace(TALLY, x => `<span style="white-space:nowrap">${x}</span>`) + "<");

export function dayDate(day) {
  const [y, m, d] = String(day).split("-").map(Number);
  return `${DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]}, ${MONTHS[m - 1]} ${d}`;
}

export function clockTime(hhmm) {
  if (!/^\d{2}:\d{2}$/.test(hhmm || "")) return "";
  let h = Number(hhmm.slice(0, 2));
  const ap = h < 12 ? "a.m." : "p.m.";
  h = h % 12 || 12;
  return `${h}:${hhmm.slice(3)} ${ap}`;
}

// A TIME AS THE SITE WRITES ONE, components.js's clock: "11:20 AM", the space
// a no-break one. The testimony block says what the site's Testify pane
// says (26 October 2026), and the pane says its time so; the rest of an
// email keeps its own "11:20 a.m.". mail.test.js loads components.js and
// holds the two to one answer.
export function siteClock(hhmm) {
  const m = /^(\d{1,2}):(\d\d)/.exec(String(hhmm || ""));
  if (!m || +m[1] > 23) return String(hhmm || "");
  const h = +m[1];
  return `${h % 12 || 12}:${m[2]}\u00a0${h < 12 ? "AM" : "PM"}`;
}

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const cap = s => String(s).charAt(0).toUpperCase() + String(s).slice(1);

// A list as the site writes one. The language sweep of 17 October 2026 found
// the week ahead running "For HB 1004 and HB 1024 and ...". The site's
// narratives write "HB 1767-FN, HB 303-FN and SB 416", with no comma before
// "and", so this does too; past `most`, the rest are counted.
export function andList(parts, most = 5) {
  const all = parts.length > most
    ? [...parts.slice(0, most - 1), `${parts.length - most + 1} more you follow`] : [...parts];
  return all.length < 2 ? all.join("") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`;
}

// How current an email is, in a reader's words. This said "up to last night's
// build", which is how the code sees the night and not how a reader does (the
// language sweep, 17 October 2026).
export const UPDATED = "Granite Record updates overnight, so this covers the record as of " +
  "this morning.";

// Where to report a mistake, naming only pages that have the button. The
// footer sent every reader to "Report a problem with this page" on "the
// record's page", and a law's or a topic's page has no such button: a bill's,
// a legislator's and a committee's do, as the Learn pages say (the language
// sweep, 17 October 2026).
const NO_REPLY = "This address takes no replies. If something here looks wrong, use " +
  "“Report a problem” on the bill's, legislator's or committee's page";

// EMAIL FOLLOWING IS IN BETA UNTIL THE WEBINAR (the person, 26 October
// 2026: "Email following can maybe have a disclosure that email following is
// in beta testing right now until the webinar so folks know that even though
// it's live, things may be changing day by day"). One line in every email
// this sends, plain and HTML, and the site's Follow by email pane says the
// same: both are site.gen.js's FOLLOW_BETA, from follow_beta.json. It stops
// by itself on FOLLOW_BETA.until, the day after the webinar of 10 November,
// by New Hampshire's date -- the email's own day where it has one (a daily's
// or weekly's), and otherwise the day it is sent, in Concord.
export function betaNote(day) {
  const d = /^\d{4}-\d{2}-\d{2}$/.test(String(day || "")) ? String(day) : nhClock(new Date()).date;
  return d < FOLLOW_BETA.until ? FOLLOW_BETA.note : "";
}

// ---- the frame of every email --------------------------------------------------------
// The site's palette, light, on a white ground that every block declares
// for itself (17 October 2026). The colours are app.css's ink, ink-2, rule
// and pine (site.gen.js's SITE_PALETTE); the white is the email's own, since
// the site's surfaces are tinted and an email's ground is white. The head
// declares the email light-only, which Apple Mail and Outlook honour by
// drawing it as written; Gmail's apps and Outlook.com may
// invert it all the same, and because every colour here is dark ink on white
// an inverted email is light ink on dark: no text is light, none sits on an
// image, and no colour is the only thing that says something. mail.test.js
// holds every text colour to 4.5:1 on white.
export const PALETTE = { ...SITE_PALETTE, white: "#FFFFFF" };
const { ink: INK, ink2: INK2, rule: RULE, pine: PINE, white: WHITE } = PALETTE;
const SERIF = "Georgia,'Times New Roman',serif";
const BRAND = "'Source Serif 4',Georgia,'Times New Roman',serif";
const P = "margin:0 0 12px";

// The site's header in an email. The logo mark beside the name, as the site
// header sets them (the person, 17 October 2026). The mark is a PNG, since
// Gmail shows no SVG; its width and height are fixed, so with images blocked
// its box keeps its size and the name beside it, which is text, still reads.
//
// READABLE, AND IN DARK MODE TOO (the person, 22 October 2026: "scale the
// logo better ... so it's more readable and verify accessibility"). It was
// the site's own mark.png at 26x44: smaller than the site's 33x56, and a
// mask -- black ink on nothing -- which a mail app's dark mode darkens the
// ground behind and so hides. mail-mark.png is the same drawing at the
// site's size, in the emails' ink, on a white tile with rounded corners
// (build_brand.mail_mark, 4px around the 33x56 drawing): unseen on a white
// email, a small white card on a dark one.
//
// ONE LINK, ONE NAME. The drawing is decoration beside the name, so its alt
// is empty and it is not a link: it used to be both, and a screen reader
// read "Granite Record logo, link" and then "Granite Record, link", two
// stops to the same page. The name is the link.
//
// The file and its size are build_brand.py's, which draws it (site.gen.js's
// MARK_FILE); the empty alt is the email's.
export const MARK = { ...MARK_FILE, alt: "" };
function masthead(origin) {
  const home = esc(siteUrl(origin, "/"));
  return `<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>` +
    `<td valign="middle" style="padding:0 8px 0 0">` +
    `<img src="${esc(siteUrl(origin, MARK.path))}" width="${MARK.width}" height="${MARK.height}" ` +
    `alt="${esc(MARK.alt)}" style="display:block;border:0;outline:none;width:${MARK.width}px;` +
    `height:${MARK.height}px"></td>` +
    `<td valign="middle" style="font-family:${BRAND};font-size:22px;line-height:1.1;font-weight:600;` +
    `color:${INK}"><a href="${home}" style="color:${INK};text-decoration:none">Granite Record</a>` +
    `</td></tr></table>`;
}

// One email's HTML: the header, then an optional dateline, then `inner`.
// `preheader` is the line an inbox shows beside the subject, hidden in the
// email itself; without it an inbox would show the header's own words.
// `title` is the email's subject: the page's title is what a screen reader
// announces when the email opens in a browser or a web client's own window.
function frame(origin, inner, { dateline = "", preheader = "", title = "" } = {}) {
  return "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">" +
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">" +
    "<meta name=\"color-scheme\" content=\"light\"><meta name=\"supported-color-schemes\" content=\"light\">" +
    `<title>${esc(title || "Granite Record")}</title></head>` +
    `<body style="margin:0;padding:0;background:${WHITE};color:${INK}" bgcolor="${WHITE}">` +
    (preheader ? `<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;` +
      `line-height:1px">${esc(oneLine(preheader, 140))}</div>` : "") +
    `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ` +
    `bgcolor="${WHITE}" style="background:${WHITE}"><tr><td align="center" style="padding:0 16px">` +
    // Outlook on Windows reads no max-width: a fixed table for it alone.
    "<!--[if mso]><table role=\"presentation\" width=\"600\" cellpadding=\"0\" cellspacing=\"0\" " +
    "border=\"0\"><tr><td><![endif]-->" +
    `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ` +
    `style="width:100%;max-width:600px">` +
    `<tr><td bgcolor="${WHITE}" style="background:${WHITE};padding:24px 0 14px;border-bottom:1px solid ${RULE}">` +
    masthead(origin) + "</td></tr>" +
    `<tr><td bgcolor="${WHITE}" style="background:${WHITE};padding:20px 0 28px;font-family:${SERIF};` +
    `font-size:16px;line-height:1.5;color:${INK}">` +
    // The day is the update's one heading of its own, so a screen reader's
    // list of headings starts with it, above the sections' h2s; it looks as
    // it did.
    (dateline ? `<h1 style="margin:0 0 16px;font-family:${SERIF};font-size:14px;line-height:1.5;` +
      `font-weight:400;color:${INK2}">${esc(dateline)}</h1>` : "") +
    inner + "</td></tr></table>" +
    "<!--[if mso]></td></tr></table><![endif]-->" +
    "</td></tr></table></body></html>";
}
const a = (href, label) =>
  `<a href="${esc(href)}" style="color:${PINE};text-decoration:underline">${esc(label)}</a>`;

// nightly: whether the email reports anything, and so needs saying how
// current it is. An email that reports nothing (the one a confirmation
// sends) leaves it out rather than say "this email reports". day: the
// email's own New Hampshire day, for the beta line (betaNote).
function footer(origin, feedbackUrl, manage, unsub, gone, nightly = true, day = "") {
  const fb = feedbackUrl ? siteOrForm(feedbackUrl) : "";
  const small = `${P};font-size:14px;color:${INK2}`;
  const beta = betaNote(day);
  const lines = [...(beta ? [beta, ""] : []), ...(nightly ? [UPDATED, ""] : [])];
  const html = [`<hr style="border:0;border-top:1px solid ${RULE};margin:28px 0 16px">`,
    ...(beta ? [`<p style="${small}">${esc(beta)}</p>`] : []),
    ...(nightly ? [`<p style="${small}">${esc(UPDATED)}</p>`] : [])];
  if (gone) {
    const s = "That was the last thing you followed, so your address has been deleted " +
      "from our database with it. To follow something again, use Follow on its page.";
    lines.push(s, "");
    html.push(`<p style="${small}">${esc(s)}</p>`);
  } else {
    lines.push("Change what you follow, how often, or pause:",
      manageLink(origin, manage), "",
      "Unsubscribe, deleting your address and everything you follow from our database at once:",
      unsubscribeLink(origin, unsub), "");
    html.push(`<p style="${P};font-size:14px">${a(manageLink(origin, manage),
      "Change what you follow, how often, or pause")}</p>`,
      `<p style="${P};font-size:14px;color:${INK2}">${a(unsubscribeLink(origin, unsub),
        "Unsubscribe")} — deletes your address and everything you follow from our ` +
        `database, at once.</p>`);
  }
  lines.push(NO_REPLY + (fb ? `, or the feedback form: ${fb}` : ".") );
  html.push(`<p style="${small}">${esc(NO_REPLY)}` +
    (fb ? `, or ${a(fb, "the feedback form")}.` : ".") + "</p>");
  return { text: lines.join("\n"), html: html.join("") };
}

// The feedback form is a configured address; it is used only if it is a
// plain https address.
function siteOrForm(u) {
  try { const x = new URL(u); return x.protocol === "https:" ? x.href : ""; } catch { return ""; }
}

// ---- every name a link to its page --------------------------------------------------
// The names an email can link, by what the site calls them: current.json's
// label for every bill still moving, every legislator, committee, law and
// topic, with the short forms a line of the record uses beside it -- a bill
// without its "-FN", a committee without its "Committee", a law as "RSA 91-A".
// The sender reads current.json once a run and hands this to every email.
const SUFFIX = /(?:-[A-Z]{1,3})+$/;
export function pageNames(current) {
  const out = new Map();
  for (const [key, m] of current?.followable || []) {
    const k = parseKey(key);
    if (k && m?.url) addName(out, k.kind, k.ref, m.label, m.url);
  }
  return out;
}
function addName(map, kind, ref, label, url) {
  const put = n => { if (n && url && !map.has(n)) map.set(n, url); };
  put(label);
  if (kind === "bill") put(String(label).replace(SUFFIX, ""));
  if (kind === "committee") put(String(label).replace(/\s+Committee$/, ""));
  if (kind === "law" && ref) put(`RSA ${ref}`);
}

// The names one email knows besides: each followed record by its label, and
// each item's bill by the page the item carries -- so a bill that has since
// concluded, and is no longer in current.json, still links where it is named.
function namesIn(base, sections) {
  const own = new Map();
  for (const s of sections) {
    if (s.url) addName(own, s.kind, s.ref, s.label, s.url);
    for (const it of [...(s.items || []), ...(s.votes || [])]) {
      if (!/^\/bill\//.test(it.url || "")) continue;
      const lead = /^(.+?) — /.exec(said(it) || "");
      if (lead) addName(own, "bill", "", lead[1], it.url);
      if (it.vote?.bill) addName(own, "bill", "", it.vote.bill, it.url);
    }
  }
  return n => own.get(n) ?? (base ? base.get(n) : undefined);
}

// A bill or a law named in a line of text, wherever it stands in it.
const NAMED = /\b(?:(?:HB|SB|HR|SR|HCR|SCR|HJR|SJR|CACR|HA|HCO|HBI|PET|SSHB|SSSB|SSHR|SSHCR) \d{1,4}(?:-[A-Z]{1,3})*|RSA \d{1,3}(?:-[A-Z]{1,2})?)(?![\w-])/g;

// A line of plain text as HTML, escaped, with every bill and law it names
// that the email can find a page for made a link to that page -- and the
// name a line opens with, "House Example Committee — ...", as a whole.
function linkNames(origin, text, find) {
  const t = String(text ?? "");
  const lead = /^(.+?) — /.exec(t);
  if (lead && !lead[1].match(NAMED) && find(lead[1]))
    return a(siteUrl(origin, find(lead[1])), lead[1]) + linkNames(origin, t.slice(lead[1].length), find);
  let out = "", at = 0;
  for (const m of t.matchAll(NAMED)) {
    const url = find(m[0]) || find(m[0].replace(SUFFIX, ""));
    if (!url) continue;
    out += esc(t.slice(at, m.index)) + a(siteUrl(origin, url), m[0]);
    at = m.index + m[0].length;
  }
  return out + esc(t.slice(at));
}

// A whole name -- a committee, a legislator -- as a link where the email
// knows its page, and as the names in it otherwise.
function linkWhole(origin, name, find) {
  const url = find(name) || find(String(name).replace(/\s+Committee$/, ""));
  return url ? a(siteUrl(origin, url), name) : linkNames(origin, name, find);
}

// ---- the confirmation ------------------------------------------------------------------
// An email's one action, as the site's pine button: a table cell, which
// Outlook draws, around the link (the confirmation's Confirm, the new link's
// own, 22 October 2026).
function button(href, words, margin = "20px 0") {
  return `<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:${margin}">` +
    `<tr><td bgcolor="${PINE}" style="background:${PINE};border-radius:4px">` +
    `<a href="${esc(href)}" style="display:inline-block;padding:10px 18px;font-family:${SERIF};` +
    `font-size:16px;color:${WHITE};text-decoration:none;border-radius:4px">${esc(words)}</a></td></tr></table>`;
}

// THE FRAME, THE BUTTON AND A PARAGRAPH'S STYLE, LENT (5 December 2026): the
// bench's two emails -- the owner's device sign-in, workers/bench/device.js
// signInEmail, and the notice of a passkey she added (6 December 2026),
// workers/bench/passkey.js passkeyEmail -- look as these emails look, so they
// are drawn with these and not a copy of them. Nothing else here is lent, and
// no email of the follows changes for them.
export { button as mailButton, frame as mailFrame, P as MAIL_P };

// today: New Hampshire's day, for the beta line; the day it is sent where
// none is given (betaNote).
export function confirmationEmail({ origin, label, title, token, today = "" }) {
  const what = oneLine(label, 120) + (title ? ` — ${oneLine(title, 160)}` : "");
  const link = confirmLink(origin, token);
  const subject = oneLine(`Confirm: email updates on ${oneLine(label, 80)}`, 120);
  const beta = betaNote(today);
  const text = [
    "Someone asked graniterecord.org to send this address email updates on:",
    "", `  ${what}`, "",
    "Nothing is sent unless you confirm. To confirm, open this link and press Confirm:",
    "", link, "",
    "If it was not you, ignore this email. The request, and this address with it, " +
    "is deleted within 48 hours without being used.", "",
    ...(beta ? [beta, ""] : []),
    "Granite Record is a public record of the New Hampshire General Court. " +
    "This address takes no replies.",
  ].join("\n");
  const html = frame(origin,
    `<p style="${P}">Someone asked graniterecord.org to send this address email updates on:</p>` +
    `<p style="${P};padding-left:12px;border-left:3px solid ${RULE}">${esc(what)}</p>` +
    `<p style="${P}">Nothing is sent unless you confirm.</p>` + button(link, "Confirm") +
    `<p style="${P};font-size:14px;color:${INK2}">If it was not you, ignore this email. The ` +
    `request, and this address with it, is deleted within 48 hours without being used.</p>` +
    (beta ? `<p style="${P};font-size:14px;color:${INK2}">${esc(beta)}</p>` : "") +
    `<p style="${P};font-size:14px;color:${INK2}">Granite Record is a public record of the ` +
    `New Hampshire General Court. This address takes no replies.</p>`,
    { preheader: "Nothing is sent unless you confirm.", title: subject });
  return { subject, text, html };
}

// ---- you are following ------------------------------------------------------------------
// THE EMAIL A CONFIRMATION SENDS (the person's test of 16 October 2026: once
// the confirmation link was spent, "I don't have a way to get back to the
// manage page yet without another email update or signing myself up to
// follow another subject"). The manage link is the one at the foot of every
// email, and until the first update no email carried it. So a confirmation
// that adds a record sends this, at once: what is now followed, how often it
// comes, and the manage and unsubscribe links every other email carries, with
// the one-click headers.
//
// What a record is called in a sentence: a bill, a law or a legislator by its
// label; a committee, whose label is "House Education Committee", with "the";
// a topic as a topic, since "Housing" alone could be anything.
export function followName(kind, label) {
  const l = oneLine(label, 120);
  if (kind === "committee") return /^(House|Senate|Joint)\b/.test(l) ? `the ${l}` : l;
  if (kind === "topic") return `the topic ${l}`;
  return l;
}

// How often, in the manage page's words for it (manage.js, "How often").
const OFTEN = {
  daily: ["Updates come daily", "about 8:00 a.m. New Hampshire time, and only on days when something is new"],
  weekly: ["Updates come weekly", "on Saturday about 8:00 a.m., with the week ahead and then the week's news"],
};

// kind, label, title and url: the record, as current.json has it. total: how
// many records the address follows now, this one included. kept: the reader
// was subscribed already and the sign-up box asked for the other frequency
// (confirm.js), so theirs stands. pausedUntil: the subscriber's own, "" for
// none. newcomer: this confirmation made the subscriber. Only a newcomer is
// told to keep the email "until your first update arrives": a reader who
// subscribed weeks ago has had updates, each with the link, and that
// sentence would be wrong for them.
//
// HOW MANY, IN A READER'S WORDS (the language sweep, 17 October 2026): "You
// follow 2 records" was the database's noun. A reader follows bills, laws,
// legislators, committees and topics, and "things" covers them all.
export function welcomeEmail({ origin, kind, label, title, url, frequency, kept = false,
                               pausedUntil = "", total = 1, newcomer = true, manage, unsub,
                               feedbackUrl, today = "" }) {
  const subject = oneLine(`You're following ${followName(kind, label)}`, 150);
  const what = oneLine(label, 120) + (title ? ` — ${oneLine(title, 160)}` : "");
  const page = url ? siteUrl(origin, url) : "";
  const [often, when] = OFTEN[frequency === "weekly" ? "weekly" : "daily"];
  const how = `${often}${kept ? ", as before" : ""}: ${when}.` +
    (kept ? " Signing up again does not change how often." : "");
  const paused = !pausedUntil ? "" : pausedUntil === "9999-12-31"
    ? "Your updates are paused until you turn them back on."
    : `Your updates are paused through ${longDate(pausedUntil)}.`;
  const count = total > 1 ? `You now follow ${plural(total, "thing", "things")} in all.` : "";
  // A bill request has no news of its own until it is drafted (22 October 2026).
  const req = kind === "lsr" ? "A bill request has no news of its own until it is drafted. You will " +
    "get one email when it becomes a bill, and from then on you will follow the bill itself." : "";
  const keep = newcomer
    ? "Keep this email until your first update arrives: the link below opens your " +
      "page for email updates, where you can change what you follow and how often, and " +
      "every update carries the same link."
    : "The link below opens your page for email updates, where you can change what you " +
      "follow and how often. Every update carries the same link.";
  const f = footer(origin, feedbackUrl, manage, unsub, false, false, today);
  const text = ["You are now following:", "", `  ${what}`, ...(page ? [`  ${page}`] : []), "",
    ...(count ? [count, ""] : []), ...(req ? [req, ""] : []), how, ...(paused ? ["", paused] : []), "", keep, "",
    "----", f.text].join("\n");
  const html = frame(origin,
    `<p style="${P}">You are now following:</p>` +
    `<p style="${P};padding-left:12px;border-left:3px solid ${RULE}">` +
    (page ? a(page, oneLine(label, 120)) : esc(oneLine(label, 120))) +
    (title ? ` — ${esc(oneLine(title, 160))}` : "") + "</p>" +
    (count ? `<p style="${P}">${esc(count)}</p>` : "") +
    (req ? `<p style="${P}">${esc(req)}</p>` : "") +
    `<p style="${P}">${esc(how)}</p>` +
    (paused ? `<p style="${P}">${esc(paused)}</p>` : "") +
    `<p style="${P}">${esc(keep)}</p>` + f.html, { preheader: how, title: subject });
  return { subject, text, html, headers: listHeaders(origin, unsub) };
}

// ---- a new link -----------------------------------------------------------------------
export function newLinkEmail({ origin, manage, unsub, feedbackUrl, today = "" }) {
  const subject = "Your new link for Granite Record email updates";
  const head = "You asked for a new private link. Every link in earlier emails from " +
    "Granite Record has stopped working, their unsubscribe links included.";
  const f = footer(origin, feedbackUrl, manage, unsub, false, false, today);
  return {
    subject,
    text: [head, "", "Your new link, to change what you follow or how often:",
      manageLink(origin, manage), "", "----", f.text].join("\n"),
    html: frame(origin, `<p style="${P}">${esc(head)}</p>` +
      `<p style="${P}">Your new link, to change what you follow or how often:</p>` +
      button(manageLink(origin, manage), "Open your page") + f.html, { preheader: head, title: subject }),
    headers: listHeaders(origin, unsub),
  };
}

// ---- a roll call, drawn ---------------------------------------------------------------------
// THE VOTE AS THE BILL PAGE DRAWS IT (the person, 22 October 2026: bill
// emails should have "similar elements to what's on the bill pages with the
// vote diagrams"). The page's ring is SVG, which Gmail does not show, so the
// email draws the same two sides as a bar of table cells in the ring's own
// inks (app.css --yes and --no, light theme: site.gen.js's VOTE_INK),
// with Yes and No and their counts under its ends as the ring labels its
// own, and says the rest in words: whether it passed, what the yes side
// needed, and each party's side. The bar is a picture of the words beside it,
// so a screen reader is told the words and not the bar (aria-hidden).
const PARTY_WORDS = { R: ["Republican", "Republicans"], D: ["Democrat", "Democrats"],
  I: ["Independent", "Independents"], L: ["Libertarian", "Libertarians"],
  X: ["member whose party is not on file", "members whose party is not on file"] };
export function voteWords(r) {
  const head = `${r.passed ? "Passed" : "Failed"}` +
    (r.need ? ` (${r.need} needed${r.rule ? `, ${r.rule}` : ""})` : "") + ".";
  const side = (i, word) => {
    const ps = (r.parties || []).filter(p => p[i]).sort((a, b) => b[i] - a[i]);
    return ps.length ? `${word}: ${ps.map(p => `${p[i]} ${(PARTY_WORDS[p[0]] || [p[0], p[0]])[p[i] === 1 ? 0 : 1]}`)
      .join(", ")}.` : "";
  };
  return { head, parties: [side(1, "Yes"), side(2, "No")].filter(Boolean).join(" ") };
}
function voteBar(r) {
  const total = r.yeas + r.nays;
  let y = Math.round(100 * r.yeas / total);
  if (r.yeas && !y) y = 1;
  if (r.nays && y === 100) y = 99;
  const thin = "line-height:10px;mso-line-height-rule:exactly";
  const cell = (w, ink) => `<td width="${w}%" bgcolor="${ink}" style="width:${w}%;height:10px;${thin};` +
    `background:${ink}">&nbsp;</td>`;
  const w = voteWords(r);
  const html = `<table role="presentation" aria-hidden="true" width="100%" cellpadding="0" cellspacing="0" ` +
      `border="0" style="width:100%;max-width:360px;margin:8px 0 2px"><tr>` +
      (r.yeas ? cell(y, VOTE_INK.yes) : "") +
      (r.yeas && r.nays ? `<td width="2" style="width:2px;${thin}">&nbsp;</td>` : "") +
      (r.nays ? cell(100 - y, VOTE_INK.no) : "") + "</tr></table>" +
    `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ` +
      `style="width:100%;max-width:360px;font-size:14px;color:${INK2}"><tr>` +
      `<td align="left" style="padding:0">Yes ${r.yeas}</td>` +
      `<td align="right" style="padding:0">No ${r.nays}</td></tr></table>` +
    `<p style="margin:2px 0 0;font-size:14px;color:${INK2}"><b style="color:${INK}">${esc(w.head)}</b>` +
      (w.parties ? ` ${esc(w.parties)}` : "") + "</p>";
  return { html, text: `Yes ${r.yeas}, No ${r.nays}. ${w.head}${w.parties ? ` ${w.parties}` : ""}` };
}

// ---- testifying on a bill -----------------------------------------------------------------
// THE SITE'S TESTIFY BUTTON, IN THE EMAIL (the person, 26 October 2026:
// "Emails should stay in sync with how the site displays the testify
// button"). The block says what a bill's button and its live pane say
// (app.js testifyButton), in their order and their words: the button's
// "Testify until Feb 3"; the hearing, "The public hearing on HB 1560-FN is
// scheduled for Tuesday, February 3 at 11:20 AM in Granite Place 234", and on
// a proposed amendment "on a proposed non-germane amendment (2026-0422h) to
// HB 1560-FN", its number a link that opens it on the bill's Bill Text tab
// (the person, the same day: "the amendment number should link to open it on
// the bill text tab"); "Public testimony is open until midnight the day of
// the hearing."; a rule; "To submit online testimony, choose the hearing
// date, committee, and bill number as shown below."; Submit Online
// Testimony, the chamber's form (site.gen.js's TESTIFY_FORMS, from app.js);
// and the three things to choose on it, a line each -- the date in full,
// the committee as the pane names it, the bill. The day as the site writes
// days (components.js's dateWords: dayDate, longDate, shortDate), the time
// as it writes times (siteClock), and the room, the committee and the
// amendment as the build hands them over, read from the bill's record by
// the pane's own rules (follow_changes.bill_upcoming).
// The block said it in words of its own until then -- "HB 1's public hearing
// is tomorrow ... Anyone may sign in online ... In practice the sign-in stays
// open until midnight ... On the form, choose ..." -- which the pane said
// too until the person's words of 26 October replaced them there. preflight's
// _testify_email_in_sync draws the pane and this block for the same records
// and fails where they say different things.
export const TESTIFY_SAID = {
  midnight: "Public testimony is open until midnight the day of the hearing.",
  choose: "To submit online testimony, choose the hearing date, committee, and bill number as shown below.",
  go: "Submit Online Testimony",
};

// sender.testifyFor's { chamber, date, time, committee, venue, amendment,
// amendment_num }, for the bill labelled `label` whose page is `page`
// ("/bill/2026/hb1560"): the button's words, the hearing, the form and the
// values; and the amendment's number with the address that opens it, where
// the build says the Bill Text tab can (amendment_num).
export function testifyWords(t, label, page = "") {
  const url = TESTIFY_FORMS[t.chamber][1];
  const time = t.time ? siteClock(t.time) : "";
  const bill = label || "this bill";
  const when = ` is scheduled for ${dayDate(t.date)}` + (time ? ` at ${time}` : "") +
    (t.venue ? ` in ${t.venue}` : "") + ".";
  const hearing = `The public hearing on ${t.amendment ? `${t.amendment} to ` : ""}${bill}${when}`;
  const num = t.amendment && AMENDMENT_NUM.test(t.amendment_num || "") &&
    t.amendment.includes(`(${t.amendment_num})`) && page ? t.amendment_num : "";
  return { button: `Testify until ${shortDate(t.date, t.date)}`, hearing, midnight: TESTIFY_SAID.midnight,
           choose: TESTIFY_SAID.choose, go: TESTIFY_SAID.go, url,
           values: [longDate(t.date, true), t.committee, label].filter(Boolean),
           amendment: t.amendment || "", bill, when, num, opens: num ? `${page}/text` : "" };
}

// Words with an amendment's "(2026-0422h)" in them, as HTML, the number a
// link to the bill's Bill Text tab at that amendment, open (app.js
// amendmentHref; the tab reads "#amendment-2026-0422h").
const amendmentHref = (origin, w) => siteUrl(origin, w.opens) + `#amendment-${w.num}`;
function amendmentLinked(origin, words, w) {
  if (!w.num) return esc(words);
  return esc(words).replace(`(${esc(w.num)})`, `(${a(amendmentHref(origin, w), w.num)})`);
}
// THE AMENDMENT'S ADDRESS IN THE PLAIN TEXT TOO (the review of 26 October
// 2026). The person asked that "the amendment number should link to open it
// on the bill text tab", and the plain text, which some readers and some
// screen readers are given in place of the HTML, printed "(2026-0422h)" with
// no address while it gave one for Submit Online Testimony. A line of its
// own after the block, so the pane's sentence stays word for word:
// "Amendment 2026-0422h: https://graniterecord.org/bill/2026/hb1560/text#amendment-2026-0422h".
const amendmentLine = (origin, w) => w.num ? `Amendment ${w.num}: ${amendmentHref(origin, w)}` : "";

// A bill an email names is a link to its page (names(), the person's of 17
// October 2026), in the testimony block too; the words are the pane's.
const billLinked = (origin, label, page) => page ? a(siteUrl(origin, page), label) : esc(label);

// The three things to choose on the form, a line each, set apart as the
// pane sets them on its wash: here a box with the site's rule for its edge,
// the words in the ink, bold. `html` holds each line as HTML already.
function testifyValues(html) {
  return `<table role="presentation" cellpadding="0" cellspacing="0" border="0" ` +
    `style="margin:0;border:1px solid ${RULE};border-radius:4px"><tr><td style="padding:8px 12px;` +
    `font-size:15px;line-height:1.6;font-weight:600;color:${INK}">` +
    html.join("<br>") + "</td></tr></table>";
}

// The night's own news of a hearing set is any hearing's line: "public
// hearing", "hearing", or "public hearing on non-germane amendment
// 2026-0422h" (plain_action.meeting). sender.testifyFor reads it to know the
// night a hearing is set, and the bill's list below the block (setsHearing).
export const HEARING_SET = /^(public )?hearing\b/i;
// THE HEARING TOLD ONCE (the review of 26 October 2026). The night a hearing
// is set -- or set so late that the next morning is its eve -- the block says
// it in the pane's words, and the line that set it said it again under it, in
// the email's other clock: "... at 11:20 AM in Granite Place 234" in the
// block, "Hearing on non-germane amendment 2026-0422h set for Tuesday,
// February 3, 11:20 a.m., Granite Place 234" beneath. That line is left out
// of the bill's list where the block is drawn: a hearing's line, of the
// block's day, at its hour where both have one, that set it. A line that
// moved it, put it off or recessed it stays, since what changed is news the
// block does not carry; and the subject and the preheader keep it, as they
// carry no block.
const setsHearing = (it, t) => !!it.meeting && HEARING_SET.test(it.meeting.what || "") &&
  it.meeting.date === t.date && !it.meeting.state &&
  (!it.meeting.time || !t.time || it.meeting.time === t.time);

// find: the email's names (namesIn), so the committee to choose links to its
// page as every committee an email names does.
function testifyBlock(origin, t, label, page, find = () => undefined) {
  const w = testifyWords(t, label, page);
  const bill = label ? billLinked(origin, label, page) : esc(w.bill);
  return {
    text: [`  ${w.button}`, `  ${w.hearing} ${w.midnight}`, `  ${w.choose}`, `  ${w.go}: ${w.url}`,
           ...w.values.map(v => `    ${v}`), ...(w.num ? [`  ${amendmentLine(origin, w)}`] : [])],
    html: `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ` +
      `style="margin:6px 0 12px;border:1px solid ${RULE};border-left:4px solid ${PINE};border-radius:4px">` +
      `<tr><td bgcolor="${WHITE}" style="background:${WHITE};padding:12px 14px;font-size:15px;line-height:1.45">` +
      `<p style="margin:0 0 6px;font-weight:600;font-size:16px">${esc(w.button)}</p>` +
      `<p style="margin:0">The public hearing on ` +
      (w.amendment ? `${amendmentLinked(origin, w.amendment, w)} to ` : "") + bill + esc(w.when) +
      ` ${esc(w.midnight)}</p>` +
      `<hr style="border:0;border-top:1px solid ${RULE};margin:12px 0">` +
      `<p style="margin:0">${esc(w.choose)}</p>` +
      button(w.url, w.go, "10px 0") +
      testifyValues([esc(longDate(t.date, true)), ...(t.committee ? [linkWhole(origin, t.committee, find)] : []),
                     ...(label ? [bill] : [])]) + "</td></tr></table>",
  };
}

// ---- the daily and the weekly ------------------------------------------------------------
// sections: what sender.collect returns, one per followed record with
// something to say. Every value in them came from the changes file and is
// escaped here.
//
// THE INTERIM STUDY REPORT, SAID ONE WAY (the language sweep, 17 October
// 2026). One email said it three ways: a fixed sentence, the clerk's line
// after it, and the sentence again at a glance and in the subject, where
// neither named the bill. It is now plain_action.py's words for the same
// report, which every other line of an email already uses, with the bill's
// name in front wherever it stands alone. Since 23 October 2026 those words
// are src/pages/words/study_report.json's, which the site's pages draw from
// too, and which reach the Worker as site.gen.js's STUDY_REPORT.
const STUDY = {
  true: `${STUDY_REPORT.head}: ${STUDY_REPORT.said.rec}`,
  false: `${STUDY_REPORT.head}: ${STUDY_REPORT.said.not}`,
  null: `${STUDY_REPORT.head}: ${STUDY_REPORT.said.without}`,
};
// ... with the committee's vote where the clerk's line gives one, as
// plain_action.py says it (", 8–0"), so the bill's line and a law's or a
// topic's line for the same report read alike (22 October 2026).
export const studyWords = study => {
  const v = /\bVote\s+(\d+)\s*-\s*(\d+)/i.exec(String(study?.summary || ""));
  return (STUDY[String(study?.recommends ?? null)] || STUDY.null) + (v ? `, ${v[1]}\u2013${v[2]}` : "");
};

// What ending a follow means, said to the reader. It said "a record that
// has finished has nothing more to report" (the language sweep, 17 October
// 2026: "record" is the database's word).
const ENDED_TAIL = "There will be no more updates on it, so it has been taken off what you " +
  "follow. Its full history stays on its page.";
// ... and a bill request drafted into a bill (22 October 2026), whose follow
// moves onto the bill rather than ending.
const MOVED_TAIL = "You now follow the bill in its place, and will hear of it as it moves.";
// ... and, once the site has the text, a link to it (the owner, 17 November
// 2026: "maybe include a link that says View the text that shows the granite
// record tab once we've imported the text"): the ending's "url".
const VIEW_TEXT = "View the text";
// ... and a legislator who sits on under another number (16 November 2026):
// a representative elected to the Senate is given a new one, and their
// follow moves there. The build's sentence says where they sit now
// (follow_changes.ending); this says what became of the follow.
const MEMBER_MOVED_TAIL = "Your follow has moved with them, so you will keep hearing of their " +
  "votes and bills.";

function weekLine(w) {
  if (!w) return "";
  if (!w.votes && !w.exec) return "No roll call votes or executive sessions this week.";
  const parts = [];
  if (w.votes) parts.push(plural(w.votes, "roll call vote", "roll call votes"));
  if (w.exec) parts.push(plural(w.exec, "executive session", "executive sessions"));
  return `This week: ${parts.join(" and ")}.`;
}

// THE ORDER A DIGEST IS IN (the design the person approved, 11 October
// 2026; the email pass, 29 October 2026): one line of counts, then -- in the
// weekly -- the week ahead, then each kind of record under its own heading,
// the most pressing record of each kind first. "At a glance", which led
// until 29 October, repeated the sections' first lines and is gone.
// AN ITEM IN PLAIN WORDS (the person's choice of 14 October 2026): the
// build's plain sentence where it has one (CHANGES_FORMAT.md, "plain"), the
// clerk's line where it does not. A newly recorded old event says so, and a
// meeting still to come says it is scheduled, so neither reads as the
// morning's news.
const LATE_DAYS = 14;        // older than this when first seen: "Newly recorded"
const LATE_SHOWN = 3;        // newly recorded entries listed a record, the rest counted
const said = it => it.plain || it.summary;
export const late = it => !!it.seen && it.date < addDays(String(it.seen).slice(0, 10), -LATE_DAYS);
// beside: whether the entry's own date is printed beside these words, as it
// is in a record's list and is not in the subject or the preheader.
function itemWords(it, date, beside = true) {
  if (it.meeting) {
    const w = meetingLine(it, beside);
    return late(it) ? `Newly recorded: ${w}` : w;
  }
  if (it.date > date) return `Scheduled: ${said(it)}`;
  const w = dateOnce(said(it), it.date);
  return late(it) ? `Newly recorded: ${w}` : w;
}

// A MEETING SET, IN PLAIN WORDS (the person, 17 October 2026: "emails can use
// plain words for hearing entries"). An entry printed the clerk's "Public
// Hearing: 10/14/2026 10:00 am LOB 305" under October 6, the day the notice
// was posted, and a reader had to work out which date was the hearing's. The
// build hands over what the line says (plain_action.meeting, the room in
// place()'s words) and this says it with the email's own dates: "Hearing set
// for Wednesday, October 14, 10:00 a.m., Legislative Office Building 305". A
// meeting the clerk marked rescheduled, recessed, cancelled or moved says so
// in the same way. The meeting's day is said once, as every entry's is: where
// it is the entry's own date, printed beside, the hour says when; the
// subject and the preheader have no date beside them, so they always say it.
const SET = {
  "": (k, when) => `${k} set for ${when}`,
  rescheduled: (k, when) => `${k} rescheduled for ${when}`,
  "time changed": (k, when) => `${k} moved to ${when}`,
  "room changed": (k, when) => `${k} moved to ${when}`,
  cancelled: (k, when) => `${k} cancelled: it was set for ${when}`,
  recessed: (k, when) => `${k} recessed: it was set for ${when}`,
};
export function meetingWords(m, day = "") {
  const kind = cap(String(m.what).replace(/^public hearing\b/, "hearing"));
  const time = clockTime(m.time);
  const when = [m.date === day && time ? "" : dayDate(m.date), time, m.venue].filter(Boolean).join(", ");
  return (SET[m.state || ""] || SET[""])(kind, when);
}
// The name the line opens with, "HB 9903-FN — ", stays in front of the words.
function meetingLine(it, beside) {
  const lead = /^(.+?) — /.exec(said(it) || "");
  return (lead ? `${lead[1]} — ` : "") + meetingWords(it.meeting, beside ? it.date : "");
}

// A DAY SAID ONCE (the language sweep, 17 October 2026). Every entry is
// shown after its date, and a line of the record that repeats it --
// "Executive Session: 10/06/2026 1:00 pm LOB 305", or a committee's "House
// Example Committee — October 5, 2026" -- printed the day twice, once in the
// clerk's numbers. The repeat comes out where it is that same day; a meeting
// scheduled for another day keeps its date, which is the news.
export function dateOnce(words, day) {
  const [y, m, d] = String(day).split("-");
  const forms = [`${m}/${d}/${y}`, `${MONTHS[Number(m) - 1]} ${Number(d)}, ${y}`,
                 `${Number(d)} ${MONTHS[Number(m) - 1]} ${y}`];
  let w = String(words ?? "");
  for (const f of forms) {
    const q = f.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");
    w = w.replace(new RegExp(`\\s+[\\u2014\\u2013-]\\s+${q}$`), "")
      .replace(new RegExp(`(:\\s*)${q},?\\s*`), "$1");
  }
  return w.trim();
}

// EACH ITEM ONCE AN EMAIL, under the most particular record it is followed
// by: a bill's executive session is news on the bill, and was printed again
// under the law it amends and the topic it is filed under. GROUPS' order is
// that order.
export function onceEach(sections) {
  const seen = new Set(), out = [];
  for (const [kind] of GROUPS) {
    for (const s of sections.filter(x => x.kind === kind)) {
      const items = s.items.filter(it => !seen.has(it.guid));
      for (const it of s.items) seen.add(it.guid);
      // A bill's study report is its own line, not an item: a law or topic
      // the same bill reaches carried it again (22 October 2026).
      if (s.study?.guid) seen.add(s.study.guid);
      const dropped = s.items.length - items.length;
      if (!items.length && dropped && !(s.votes || []).length && !s.study && !s.ended &&
          !(s.upcoming || []).length && !s.more && !s.testify) continue;
      out.push(dropped ? { ...s, items } : s);
    }
  }
  return out;
}

// PLAIN HEADINGS (the person, 17 October 2026: "This header is phrased a bit
// confusing: 'Bills: the week that was'"). Each kind of record under what it
// is, and the weekly's meetings still to come under "Coming up".
const GROUPS = [["bill", "Bills you follow"], ["lsr", "Bill requests you follow"],
                ["law", "Laws you follow"],
                ["member", "Legislators you follow"], ["committee", "Committees you follow"],
                ["topic", "Topics you follow"]];
const AHEAD = "Coming up";
// What one and several of each are called in the line of counts.
const KIND_WORDS = { bill: ["bill", "bills"], lsr: ["bill request", "bill requests"],
  law: ["law", "laws"], member: ["legislator", "legislators"],
  committee: ["committee", "committees"], topic: ["topic", "topics"] };

// What most deserves the preheader, and a single update's subject, best first:
// how a record ended, then a roll call, a study's report, a meeting
// scheduled, an executive session, a committee report, any other milestone.
const RANK = { vote: 1, study: 2, scheduled: 3, exec: 4, report: 5 };
export function headlines(sections, date = "", skipAhead = false) {
  const out = [];
  for (const s of sections) {
    if (s.ended && !s.ended.fallback && s.ended.summary) out.push([0, s.ended.summary]);
    if (s.study) out.push([2, `${s.label} — ${studyWords(s.study)}`]);
    // The day before a hearing and the day of it, the testimony leads: it
    // is the one thing in the email with a deadline.
    if (s.testify?.phase === "day") out.push([0.5, `Public hearing today on ${s.label}: testify online`]);
    if (s.testify?.phase === "eve") out.push([1.5, `Public hearing tomorrow on ${s.label}: testify online`]);
    for (const it of s.items) {
      if (!it.milestone || late(it)) continue;
      // What is still to come is the week ahead's in a weekly that has one.
      if (date && it.date > date && skipAhead) continue;
      out.push([RANK[it.kind] || 6, date || it.meeting ? itemWords(it, date, false) : said(it)]);
    }
  }
  const seen = new Set();
  return out.sort((a, b) => a[0] - b[0])
    .map(([, t]) => oneLine(t, 140).replace(/\.$/, ""))
    .filter(t => !seen.has(t) && seen.add(t));
}

// Whether a record has an update of its own, as `count` counts them.
const hasNews = s => !!(s.items.length || (s.votes || []).length || s.more || s.study || s.ended);

// How a record's own lines open with its name: its label, and for a bill its
// number however the label writes it -- "HB 9902", "HB 9902-FN", or "HB 9902
// (2026)", the label a bill gone from the list is given (common.js
// fallbackLabel) -- so the one that ended loses its name like the rest.
function ownName(s) {
  const q = t => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const alts = [q(s.label)];
  const n = s.kind === "bill" && /^\d{4}\/([A-Z]+)0*(\d+)$/.exec(String(s.ref || ""));
  if (n) alts.push(`${n[1]} ${n[2]}(?:-[A-Z]+)*(?: \\(\\d{4}\\))?`);
  return new RegExp(`^(?:${alts.join("|")}) — `);
}

// Which record the subject names first: a hearing today or tomorrow to
// testify at, then how a record ended, a hearing just set that testimony is
// open for, a study's report, a roll call, then its best milestone by RANK;
// a record with none of those last.
function sectionRank(s) {
  if (s.testify?.phase === "day") return 0;
  if (s.testify?.phase === "eve") return 0.5;
  if (s.ended && !s.ended.fallback) return 1;
  if (s.testify?.phase === "open") return 1.5;
  if (s.study) return 2;
  if ((s.votes || []).length) return 3;
  return Math.min(9, ...s.items.filter(it => it.milestone && !late(it)).map(it => (RANK[it.kind] || 6) + 3));
}

// The week ahead, from every section's upcoming: one row a meeting, with
// every followed record it concerns.
// A hearing on a proposed amendment is a row of its own (26 October 2026),
// and beside each record the meeting concerns, the chamber whose online
// sign-in takes testimony for it, where its Testify button counts the
// hearing (the row's "form"; a committee's own row carries none).
// A committee's row names the bill its amendment is to ("... (2026-0422h) to
// HB 1560-FN", follow_changes.committee_row), and a bill's own row does not,
// its section naming the bill: the same meeting all the same, one row for a
// reader who follows both, in the bill's words with "For HB 1560-FN".
function weekAhead(sections) {
  const rows = new Map();
  for (const s of sections) {
    for (const u of s.upcoming || []) {
      const on = u.amendment && s.kind === "bill" ? `${u.amendment} to ${s.label}` : u.amendment || "";
      const k = [u.date, u.time, u.what, u.committee, u.venue, on].join("|");
      if (!rows.has(k)) rows.set(k, { ...u, labels: [], urls: [], forms: [], amendment_num: "", page: "" });
      const r = rows.get(k);
      if (!r.labels.includes(s.label)) { r.labels.push(s.label); r.urls.push(s.url); r.forms.push(u.form || ""); }
      if (!r.amendment_num && u.amendment_num && s.url) { r.amendment_num = u.amendment_num; r.page = s.url; }
    }
  }
  return [...rows.values()].sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time));
}

// A BALLOT IN THE SITE'S WORDS (the language sweep, 17 October 2026: an
// email read "On OTPA: voted Not Voting/Excused"). A yes or a no is "voted
// yes"; the codes that are neither take app.js's names for them (its OTHER
// table), since a member who was not there did not "vote" anything. The build
// sends the contract's short words (CHANGES_FORMAT.md, "vote"); the roll
// call's own codes, which a build before this sent cut to twenty characters,
// are read as well.
//
// ONLY A YES OR A NO IS "VOTED" ANYTHING (the review of 17 October 2026). A
// code this does not know was printed after "voted", so the older terms'
// "No vote recorded" (567 ballots) read "voted no vote recorded". It has its
// own words now, and any other code is told as what the record calls it.
const BALLOT = { yes: "voted yes", yea: "voted yes", no: "voted no", nay: "voted no",
  excused: "excused absence", "not voting/excused": "excused absence",
  "not voting": "absent, not excused", "not voting/not excused": "absent, not excused",
  presiding: "presiding", "no vote recorded": "no vote recorded" };
export function ballotWords(ballot) {
  const said = oneLine(ballot ?? "", 40);
  const b = said.toLowerCase();
  const k = b.startsWith("not voting/not") ? "not voting/not excused"
    : b.startsWith("not voting/exc") ? "not voting/excused" : b;
  return BALLOT[k] || (said ? `recorded as “${said}”` : "no vote recorded");
}
// One ballot beside its roll call: "voted yes; the motion passed, 201-163".
function ballotLine(v) {
  const out = v.result ? `; the motion ${v.result}${v.tally ? `, ${v.tally}` : ""}`
    : (v.tally ? `; ${v.tally}` : "");
  return `${ballotWords(v.ballot)}${out}`;
}

// names: pageNames(current), the sender's once a run; without it an email
// links what its own sections name.
export function digestEmail({ origin, frequency, date, sections: given, manage, unsub,
                              feedbackUrl, gone = false, names = null }) {
  const weekly = frequency === "weekly";
  const sections = onceEach(given);
  const find = namesIn(names, sections);
  const link = t => linkNames(origin, t, find);
  const count = sections.reduce((n, s) => n + s.items.length + (s.votes || []).length + s.more +
    (s.study ? 1 : 0) + (s.ended ? 1 : 0), 0);
  const ahead = weekly ? weekAhead(sections) : [];
  const tops = headlines(sections, date, ahead.length > 0);
  // A SHORT SUBJECT (the email pass, 29 October 2026: a subject that was a
  // study report's whole sentence, its tally and "and 4 more updates" was
  // too long to read in an inbox). How many updates, and the records
  // they are on, the most pressing first, two by name and the rest counted:
  // "5 updates: HB 1004, HB 1024 and 3 more". A hearing today or tomorrow on
  // a bill the reader can testify on still leads, since it has a deadline.
  // What the top news is goes in the preheader, the line an inbox shows
  // after the subject.
  const urgent = sections.find(s => s.testify?.phase === "day") ||
    sections.find(s => s.testify?.phase === "eve");
  // Only a record with an update is named or counted: one that is in the
  // email for a hearing coming up and nothing else adds no update (the
  // review of 29 October 2026: "3 updates on 4 bills"). "On" before the
  // names, so that "and 3 more" reads as three more records, not updates.
  const news = sections.filter(hasNews);
  const ranked = [...news].sort((x, y) => sectionRank(x) - sectionRank(y));
  const named = n => {
    const ls = ranked.map(s => s.label);
    return ls.length <= n + 1 ? andList(ls) : `${ls.slice(0, n).join(", ")} and ${ls.length - n} more`;
  };
  const updates = plural(count, "update", "updates");
  const meetings = plural(ahead.length, "meeting", "meetings");
  // One update with words of its own is said in them: the subject is short
  // already, and it is the news ("HB 9901 — Became law unsigned").
  const one = count === 1 && tops.length === 1 ? tops[0] : "";
  const subject = oneLine(weekly
    ? (ahead.length ? `Your week: ${meetings} coming up${count ? ` and ${updates} on ${named(2)}` : ""}`
        : one ? `Your week: ${one}` : count ? `Your week: ${updates} on ${named(2)}`
          : `Your week to ${longDate(date, true)}`)
    : one && !urgent ? one
    : urgent
      ? `Public hearing ${urgent.testify.phase === "day" ? "today" : "tomorrow"} on ${urgent.label}: ` +
        `testify online${count ? `, and ${updates}` : ""}`
      : count ? `${updates} on ${named(2)}` : `${updates} on what you follow`, 150);
  // NO OPENING SENTENCE, ONLY THE DAY (the person, 17 October 2026: "This
  // sentence is unnecessary: 'What changed on the record you follow, as of
  // last night's build.'"). The footer says how current the email is.
  const dateline = `${weekly ? "Weekly" : "Daily"} update — ${longDate(date, true)}`;
  const text = [dateline, ""];
  let html = "";

  // ONE LINE OF COUNTS, NOT "AT A GLANCE" (the email pass, 29 October 2026:
  // "each bill appears twice"). The glance repeated, word for word, the
  // first lines of the sections under it; the email now says once how much
  // there is and on what, and each update is told once, under its record.
  const kinds = GROUPS.map(([k]) => [KIND_WORDS[k], news.filter(s => s.kind === k).length])
    .filter(([, n]) => n).map(([w, n]) => plural(n, w[0], w[1]));
  const tally = [ahead.length ? `${meetings} coming up` : "",
    count ? `${updates} on ${andList(kinds, 9)}` : ""].filter(Boolean).join(", and ");
  if (tally) {
    text.push(`${tally}.`, "");
    html += `<p style="margin:0 0 4px;font-size:15px;color:${INK2}">${esc(cap(tally))}.</p>`;
  }

  const heading = h => {
    text.push(h.toUpperCase(), "");
    html += `<h2 style="margin:28px 0 6px;padding-top:16px;border-top:1px solid ${RULE};` +
      `font-family:${BRAND};font-size:20px;line-height:1.25;font-weight:600;color:${INK}">${esc(h)}</h2>`;
  };
  const same = (x, y) => String(x).replace(/\s+Committee$/, "") === String(y).replace(/\s+Committee$/, "");

  if (ahead.length) {
    heading(AHEAD);
    html += `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">`;
    for (const r of ahead) {
      const when = [dayDate(r.date), clockTime(r.time)].filter(Boolean).join(", ");
      // A hearing on a proposed amendment says so, its number a link to it
      // on the Bill Text tab, as the Testify pane says it (26 October 2026).
      const what = cap(r.what) + (r.amendment ? ` on ${r.amendment}` : "");
      const opens = r.amendment && AMENDMENT_NUM.test(r.amendment_num) && r.page
        ? { num: r.amendment_num, opens: `${r.page}/text` } : { num: "" };
      // The committee that will sit is named once, where it sits, and not
      // again among what the reader follows that the meeting concerns.
      const others = r.labels.map((l, i) => [l, r.urls[i]]).filter(([l]) => !(r.committee && same(l, r.committee)));
      text.push(`  ${when}: ${what}${r.committee ? `, ${r.committee}` : ""}${r.venue ? `, ${r.venue}` : ""}.` +
        (others.length ? ` For ${andList(others.map(([l]) => l))}.` : ""));
      // A HEARING A FOLLOWED BILL'S TESTIFY COUNTS (26 October 2026): how to
      // submit testimony, in the pane's words and order, as the daily's
      // block says it -- when it closes, what to choose, the form, and the
      // three values, the bills the reader follows as one "or" the other.
      const takes = r.date >= date ? r.labels.map((l, i) => [l, r.forms[i], r.urls[i]])
        .filter(([, f]) => TESTIFY_FORMS[f]) : [];
      const form = takes.length ? TESTIFY_FORMS[takes[0][1]] : null;
      const or = parts => andList(parts).replace(/ and ([^,]+)$/, " or $1");
      const values = form ? [longDate(r.date, true), r.committee, or(takes.map(([l]) => l))].filter(Boolean) : [];
      const valuesHtml = form ? [esc(longDate(r.date, true)),
        ...(r.committee ? [linkWhole(origin, r.committee, find)] : []),
        or(takes.map(([l, , u]) => billLinked(origin, l, u)))] : [];
      if (form) text.push(`    ${TESTIFY_SAID.midnight} ${TESTIFY_SAID.choose}`,
        `    ${TESTIFY_SAID.go}: ${form[1]}`, ...values.map(v => `      ${v}`));
      if (opens.num) text.push(`    ${amendmentLine(origin, opens)}`);
      html += `<tr><td style="padding:8px 0;border-bottom:1px solid ${RULE};font-size:15px">` +
        `<span style="color:${INK2}">${esc(when)}</span><br><b>${amendmentLinked(origin, what, opens)}</b>` +
        (r.committee ? `, ${linkWhole(origin, r.committee, find)}` : "") +
        (r.venue ? `, ${esc(r.venue)}` : "") +
        (others.length ? `<br><span style="font-size:14px;color:${INK2}">For ` +
          andList(others.map(([l, u]) => u ? a(siteUrl(origin, u), l) : linkWhole(origin, l, find))) +
          "</span>" : "") +
        (form ? `<p style="margin:8px 0 0">${esc(TESTIFY_SAID.midnight)} ${esc(TESTIFY_SAID.choose)}</p>` +
          button(form[1], TESTIFY_SAID.go, "8px 0") + testifyValues(valuesHtml) : "") + "</td></tr>";
    }
    html += "</table>";
    text.push("");
  }

  for (const [kind, name] of GROUPS) {
    // The most pressing record of its kind first (sectionRank), so a hearing
    // today, an ending or a testimony deadline is not fifth in its list.
    const mine = sections.filter(s => s.kind === kind).sort((x, y) => sectionRank(x) - sectionRank(y));
    if (!mine.length) continue;
    if (weekly && ahead.length && !mine.some(s => s.items.length || (s.votes || []).length ||
        s.study || s.ended || s.week)) continue;
    heading(name);
    for (const s of mine) {
      // No page known: the name alone, not a link to the front page.
      const url = s.url ? siteUrl(origin, s.url) : "";
      text.push(s.title ? `${s.label} — ${s.title}` : s.label, ...(url ? [url] : []));
      html += `<h3 style="margin:18px 0 2px;font-size:17px;line-height:1.3;font-weight:600">` +
        `${url ? a(url, s.label) : esc(s.label)}</h3>`;
      if (s.title) html += `<p style="margin:0 0 6px;color:${INK2};font-size:14px">${esc(s.title)}</p>`;
      if (s.now) {
        text.push(`  Now: ${chipWord(s.now)}`);
        html += `<p style="margin:2px 0 6px;font-size:14px;color:${INK2}">Now ${statusChip(s.now)}</p>`;
      }
      // HOW IT ENDED, FIRST (the review of 29 October 2026): with no list at
      // the top any more, an ending said after a record's rows was the last
      // thing in its section; it is the news, so it leads.
      if (s.ended) {
        const how = s.ended.summary || `${s.label} has concluded.`;
        // A request drafted into a bill, or a legislator under a new number:
        // the follow has moved, not ended.
        const tail = !s.ended.becomes ? ENDED_TAIL
          : s.kind === "member" ? MEMBER_MOVED_TAIL : MOVED_TAIL;
        text.push(`  ${how} ${tail}`);
        html += `<p style="margin:0 0 8px"><b>${link(how)}</b> ${esc(tail)}</p>`;
        if (s.ended.url) {
          const to = siteUrl(origin, s.ended.url);
          text.push(`  ${VIEW_TEXT}: ${to}`);
          html += `<p style="margin:0 0 8px">${a(to, VIEW_TEXT)}</p>`;
        }
      }
      // The weekly's is in its week ahead, beside the hearing.
      const block = !!s.testify && !!TESTIFY_FORMS[s.testify.chamber] && !(weekly && ahead.length);
      if (block) {
        const b = testifyBlock(origin, s.testify, s.label, s.url, find);
        text.push(...b.text);
        html += b.html;
      }
      if ((s.votes || []).length) {
        text.push(`  Roll calls (${s.votes.length}):`);
        html += `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ` +
          `style="margin:2px 0 10px;font-size:15px;line-height:1.45">`;
        for (const it of s.votes) {
          const v = it.vote;
          const on = v.motion ? `On ${v.motion}: ` : "";
          text.push(`  ${longDate(it.date)}  ${v.bill || ""}${v.title ? ` (${oneLine(v.title, 90)})` : ""}` +
            ` — ${on}${ballotLine(v)}`);
          // A ROW AS EVERY OTHER ENTRY IS (the email pass, 29 October 2026):
          // its date in the column of dates, the bill and the ballot beside it.
          html += `<tr><td valign="top" width="64" style="width:64px;padding:5px 8px 5px 0;` +
            `color:${INK2};font-size:14px;white-space:nowrap">${esc(shortDate(it.date, date))}</td>` +
            `<td valign="top" style="padding:5px 0 5px 10px;border-left:3px solid ${PINE}">` +
            (v.bill ? (it.url ? a(siteUrl(origin, it.url), v.bill) : link(v.bill)) : "") +
            (v.title ? ` <span style="color:${INK2}">${esc(oneLine(v.title, 140))}</span>` : "") +
            `<br>${esc(on)}<b>${esc(ballotLine(v))}</b></td></tr>`;
        }
        html += "</table>";
      }
      // What is still to come is the week ahead's, in the weekly; and of
      // the old events newly recorded, the first few, the rest counted. The
      // study's report leads, with its date, as any milestone would.
      // And the line that set the hearing the block tells is not told again
      // (setsHearing).
      const told = it => block && setsHearing(it, s.testify);
      const fresh = s.items.filter(it => !late(it) && !(weekly && ahead.length && it.date > date) && !told(it));
      const old = s.items.filter(it => late(it) && !told(it));
      // NOT THE RECORD'S OWN NAME AGAIN (the email pass, 29 October 2026):
      // under "HB 1080-FN" every line began "HB 1080-FN — ". A line under
      // its own record starts with what happened; a topic's or a law's
      // lines, which are of other bills, keep the bill they are about.
      const mine = ownName(s);
      const own = w => {
        const m = /^((?:Newly recorded|Scheduled): )?(.*)$/.exec(w);
        const hit = mine.exec(m[2]);
        return hit ? (m[1] || "") + cap(m[2].slice(hit[0].length)) : w;
      };
      const shown = [...fresh, ...old.slice(0, LATE_SHOWN)]
        .map(it => ({ date: it.date, words: own(itemWords(it, date)), bold: it.milestone && !late(it),
                      rc: it.rollcall || null }));
      if (s.study) shown.unshift({ date: s.study.date || date, bold: true,
                                   words: cap(studyWords(s.study)) });
      const earlier = old.length - Math.min(old.length, LATE_SHOWN);
      // AN ENTRY IS A ROW (22 October 2026): its short date in a column of
      // its own, so the words start at one edge on a phone rather than
      // after "October 15, 2026 —" wrapped; and what matters most -- a
      // decision, a meeting set -- marked by the site's pine rule beside it
      // rather than set in bold, which made a topic's whole list bold.
      if (shown.length) {
        html += `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ` +
          `style="margin:2px 0 10px;font-size:15px;line-height:1.45">`;
        for (const row of shown) {
          text.push(`  ${longDate(row.date)}  ${row.words}`);
          const bar = row.rc ? voteBar(row.rc) : null;
          if (bar) text.push(`      ${bar.text}`);
          html += `<tr><td valign="top" width="64" style="width:64px;padding:5px 8px 5px 0;` +
            `color:${INK2};font-size:14px;white-space:nowrap">${esc(shortDate(row.date, date))}</td>` +
            `<td valign="top" style="padding:5px 0 5px 10px;border-left:3px solid ` +
            `${row.bold ? PINE : WHITE}">${link(row.words)}${bar ? bar.html : ""}</td></tr>`;
        }
        html += "</table>";
      }
      const lines = [s.more ? `…and ${s.more} more on its page.` : "",
        earlier ? `…and ${plural(earlier, "earlier entry", "earlier entries")} newly on the record, on its page.` : "",
        weekLine(s.week)].filter(Boolean);
      for (const l of lines) {
        text.push(`  ${l}`);
        html += `<p style="margin:0 0 8px">${esc(l)}</p>`;
      }
      if (!ahead.length) {
        for (const u of s.upcoming || []) {
          const where = [u.committee, u.venue].filter(Boolean);
          const when = [longDate(u.date, true), clockTime(u.time)].filter(Boolean).join(", ");
          text.push(`  Coming up: ${when}: ${cap(u.what)}${where.length ? `, ${where.join(", ")}` : ""}.`);
          html += `<p style="margin:0 0 8px">Coming up: ${esc(when)}: ${esc(cap(u.what))}` +
            (u.committee ? `, ${linkWhole(origin, u.committee, find)}` : "") +
            (u.venue ? `, ${esc(u.venue)}` : "") + ".</p>";
        }
      }
      text.push("");
    }
  }
  const f = footer(origin, feedbackUrl, manage, unsub, gone, true, date);
  text.push("----", f.text);
  return {
    subject,
    text: text.join("\n"),
    html: frame(origin, keepWhole(html) + f.html, { dateline, title: subject,
      preheader: tops.find(t => !subject.includes(t)) || tally || dateline }),
    headers: gone ? undefined : listHeaders(origin, unsub),
  };
}

// ---- a test with nothing to show ------------------------------------------------------------
// THE PREVIEW SENDER'S TEST SEND (sender.js, A TEST SEND; the person, 23
// October 2026) builds a daily or a weekly over the last nights on request.
// Where nothing a reader follows had news in them, a real update would not go
// at all; the test sends this rather than nothing, so that silence is never
// taken for a test that did not run. The sender puts "[Test] " before the
// subject, as before every test's.
export function nothingNewEmail({ origin, frequency, date, nights, manage, unsub, feedbackUrl }) {
  const weekly = frequency === "weekly";
  const which = weekly ? "weekly" : "daily";
  const n = Math.max(1, Number(nights) || 1);
  const span = n === 1 ? longDate(date) : `${longDate(addDays(date, -(n - 1)))} to ${longDate(date)}`;
  const subject = `Nothing new for your ${which} update ` +
    (n === 1 ? `on ${longDate(date)}` : `in the last ${n} nights`);
  const head = `Nothing you follow had news on the record ${n === 1 ? "on" : "from"} ${span}, ` +
    `so a real ${which} update would not have been sent.`;
  const tail = "This one was sent because a test was asked for. Nothing about your updates has changed.";
  const dateline = `${weekly ? "Weekly" : "Daily"} update — ${longDate(date, true)}`;
  const f = footer(origin, feedbackUrl, manage, unsub, false, true, date);
  return {
    subject,
    text: [dateline, "", head, "", tail, "", "----", f.text].join("\n"),
    html: frame(origin, `<p style="${P}">${esc(head)}</p><p style="${P}">${esc(tail)}</p>` + f.html,
      { dateline, preheader: head, title: subject }),
    headers: listHeaders(origin, unsub),
  };
}
