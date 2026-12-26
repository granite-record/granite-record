/*
 * The bench's one page, /bench, answered by functions/bench.js: no file in
 * site/, no link from any page, not in the sitemap, noindex. Its address is
 * /bench#<token>; the token never leaves the browser but in the body of the
 * page's own requests. It is taken out of the address bar as soon as the page
 * reads it -- YouTube's player API sends the page's whole address to YouTube
 * -- and kept on the device (localStorage, "gr.bench"; the owner, 21 November
 * 2026: "Make it remember the link on each device"), so a bookmark of /bench,
 * a new tab or a reload opens it again. A token in the address always wins and
 * replaces the kept one. The device forgets it when the bench answers it 404 (a
 * link turned off, or a wrong one) and when "Forget this link on this
 * device" is pressed, for a shared computer. With no link on the device the
 * page asks the bench all the same, with none, so her device signed in opens
 * her dashboard by its cookie alone (below).
 *
 * WHAT IT IS (the design of 17 November 2026 and its mockups): one item, and
 * only its evidence. A timing: the bill, the proceeding, the day, and the
 * recording, cued 8 seconds before the site's time in YouTube's player (the
 * youtube-nocookie player the bill pages use), with -10 s / Play from <the
 * site's time> / +10 s under it; two steps, the start and then the end, where
 * a No asks for the real moment, marked off the player's own clock. A topic
 * or a tag: the bill's title and the drafters' analysis. One question, put so
 * that Yes means the site is right, and NO ANSWER CHOSEN IN ADVANCE. Three
 * large answers where a thumb rests -- No left, Not sure, Yes right -- the
 * arrow keys on a keyboard, and a swipe across the card (never on the
 * player, and only one more across than down). "Saved: Yes -- Undo" for six
 * seconds (Z). A thin bar for the group being worked on, this sitting's
 * answers a lighter part of it; when a group is full the next one simply
 * follows: no score, no streak, no screen between groups. Under the item,
 * how far along each queue is. The owner's link adds the Links tab, and her
 * Your input tab (23 November 2026): what waits on her word, from the list the
 * manager keeps, grouped by section with the number waiting beside the tab's
 * name; an entry opened shows what it is, where to look, the question, her
 * answers in the entry's own words and a note, and Save; Back (or Escape, or
 * the browser's own Back: an entry opened is a step in its history) returns
 * to the list. A contributor's page is as it was: no tab, and no word
 * of the list in anything the bench tells it.
 *
 * HER LINK OPENS THE ADMIN DASHBOARD (the owner, 5 December 2026; the design
 * of that day, ADMIN_DASHBOARD.md, approved): six tabs -- Home, Your input,
 * Updates, Roadmap, Visitors (the owner, 26 December 2026: "Could the visitor
 * analytics be moved to its own tab") and Site -- in a bar along the foot of a phone's screen and
 * a rail down the left of a computer's, where Home is a grid; and a menu at the
 * top right holding Judging (the bench's queues, as they were), Links (with
 * the manager's key and its switch), Devices (below) and Activity. The page lands on Home, the
 * first time it asks the bench. Your input gains a Message Claude box at its
 * top, filters, and each answer's and message's trail: sent, read by Claude
 * and when, in progress or done, and the reply. What the watch Worker measures
 * (workers/watch/, the design's D5) -- up or down, the build published, the
 * nights, uptime, the health checks, visits -- is drawn once it has measured
 * it: a 90 days' line of visits and a strip of each check's down periods, each
 * with its titles and its words beside it. Until then, and for what nothing
 * measures, it says "not measured yet", and never shows a number in its place.
 * Times are the state's clock's (ZONE). A contributor's
 * link opens the judging bench alone, as before: no tab, no menu, and nothing
 * of the dashboard asked for.
 *
 * HER DEVICE, SIGNED IN (the design's D6, 5 December 2026; a passkey or a code,
 * 6 December): her link opens her dashboard only on a device signed in
 * (workers/bench/device.js), and a device signed in opens it with no link at
 * all. A device not signed in that holds her link is shown "Confirm this
 * device", which asks the bench to email a one-time link to her admin address,
 * and, where the browser has passkeys, "Sign in with a passkey" beside it. That
 * link opens this page at /bench#confirm=<token>: read and taken out of the
 * address as a link's token is, kept in this page alone and never stored, and
 * sent by one button, "Sign in this device", and by nothing else, so a mail
 * scanner that opens the address spends nothing. A device with no link and not
 * signed in is told the page needs a link and, quietly under it, "Signing in to
 * your dashboard?", with "Sign in with a passkey" (where the browser has them)
 * and "Sign in with a code" (functions/api/bench/signin.js); after a code, where
 * the browser can make a passkey with the device's own lock, "Add a passkey for
 * this device" is offered once. Without the ADMIN_EMAIL secret the page says so,
 * naming no address, and opens nothing of hers. The menu's Devices lists her
 * devices signed in, with Sign out; Sign in another device, which shows a code
 * and the minutes it has left; her passkeys, with Remove and Add a passkey; and
 * Sign out everywhere. The device's cookie is the bench's own (HttpOnly): this
 * script never reads or writes a cookie, and a passkey's prompt is the
 * browser's own.
 *
 * Light and dark in the site's palette (site.gen.js PAGE_PALETTE, read from
 * app.css), and the site's three faces. Every value written into the page
 * goes through esc(); the card's words are the pack's, and are escaped all the
 * same. Nothing in it names a state: a card carries its own words.
 */

import { pageResponse } from "./common.js";
import { PAGE_PALETTE, TIMEZONE } from "../follow/site.gen.js";

export function nonce() {
  let s = "";
  for (const x of crypto.getRandomValues(new Uint8Array(16))) s += String.fromCharCode(x);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

// The bench's own tokens beside the site's: the recording's film, this
// sitting's lighter part of the bar, the site's time on the player, a
// paused link's amber, and the second rule. And the dashboard's green, for a
// word that says something is done, live or fixed, and only with that word:
// the site's own green for a bill that became law (app.css --st-law).
const OWN = {
  light: { "rule-2": "#B2B7BD", film: "#111416", "film-ink": "#C8CFD1", mine: "#7DB0A8", mark: "#E0B84C",
           amber: "#7A5A00", "amber-soft": "#FBF2D9", ok: "#1E5B3C", "ok-soft": "#E3EFE7" },
  dark: { "rule-2": "#525C5D", film: "#000000", "film-ink": "#C8CFD1", mine: "#C4E4DF", mark: "#E0B84C",
          amber: "#E9C46A", "amber-soft": "#3A3016", ok: "#7FCB9C", "ok-soft": "#1C3A28" },
};
const tokens = theme => Object.entries({ ...PAGE_PALETTE[theme], ...OWN[theme] })
  .map(([k, v]) => `--${k}:${v};`).join("");

const STYLE = `
:root{${tokens("light")}
--sans:"Public Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
--serif:"Source Serif 4",Georgia,serif;--brand:"Playfair Display",Georgia,serif;--r-in:3px;--r-out:6px}
@media (prefers-color-scheme:dark){:root{${tokens("dark")}}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--sans)}
button,select,input{font:inherit;color:inherit}
button{cursor:pointer}
[hidden]{display:none!important}
:focus-visible{outline:2px solid var(--pine);outline-offset:2px}
.top{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--rule)}
.top .in{max-width:760px;margin:0 auto;padding:10px 16px 9px}
.row1{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:40px}
.brand{font:600 18px/1.1 var(--brand);white-space:nowrap}
.brand span{font:500 13px/1 var(--sans);color:var(--ink-2);margin-left:6px;letter-spacing:.02em}
.kind{font:500 14px/1.2 var(--sans);border:1px solid var(--edge);border-radius:var(--r-in);background:var(--surface);
padding:6px 8px;min-height:36px;max-width:52vw}
.chooser{margin-top:8px}
.track{height:6px;background:var(--wash);border-radius:999px;overflow:hidden;display:flex;margin-top:10px}
.track i{display:block;height:100%}
.track .done{background:var(--pine)}
.track .mine{background:var(--mine);transition:width .25s ease}
.plabel{display:flex;justify-content:space-between;gap:10px;margin-top:6px;font:500 13px/1.3 var(--sans);color:var(--ink-2)}
.plabel b{color:var(--ink);font-weight:600}
.plabel .you::before{content:"";display:inline-block;width:8px;height:8px;border-radius:2px;background:var(--mine);
margin-right:5px;vertical-align:0}
main{max-width:760px;margin:0 auto;padding:14px 16px 150px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:var(--r-out);padding:16px 16px 18px;
touch-action:pan-y;transition:transform .18s ease,opacity .18s ease}
.card.out-r{transform:translateX(40%);opacity:0}
.card.out-l{transform:translateX(-40%);opacity:0}
.head{font:600 13px/1.35 var(--sans);color:var(--ink-2);margin:0 0 4px;letter-spacing:.01em}
.title{font:600 19px/1.35 var(--serif);margin:0 0 12px}
.label{font:600 12px/1 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2);margin:16px 0 7px}
.prose{font:400 17px/1.6 var(--serif);margin:0;white-space:pre-line}
.claimline{margin:16px 0 0;font:400 16px/1.45 var(--sans)}
.claimline b{font-variant-numeric:tabular-nums}
.def{margin:6px 0 0;color:var(--ink-2);font:400 15px/1.45 var(--sans)}
.q{font:600 21px/1.3 var(--serif);margin:18px 0 0}
.q .claim{color:var(--pine);font-weight:600;text-decoration:underline;text-decoration-thickness:2px;
text-underline-offset:4px;text-decoration-color:var(--mine)}
.meta{font:500 13px/1.35 var(--sans);color:var(--ink-2);margin:0 0 6px}
.billtitle{font:400 15px/1.4 var(--sans);color:var(--ink-2);margin:0 0 12px;display:-webkit-box;-webkit-line-clamp:2;
-webkit-box-orient:vertical;overflow:hidden}
.player{position:relative;aspect-ratio:16/9;background:var(--film);border-radius:var(--r-out);overflow:hidden;margin:2px 0 10px}
.player iframe,.player>div{position:absolute;inset:0;width:100%;height:100%;border:0}
.ctl{display:grid;grid-template-columns:64px 1fr 64px;gap:8px}
.ctl button{min-height:44px;border:1px solid var(--edge);border-radius:var(--r-in);background:var(--surface);
font:600 15px/1.1 var(--sans);font-variant-numeric:tabular-nums}
.ctl .play{background:var(--pine-soft);color:var(--pine);border-color:var(--pine)}
.steps{display:flex;gap:6px;align-items:center;margin:16px 0 0;font:600 12px/1 var(--sans);letter-spacing:.06em;
text-transform:uppercase;color:var(--ink-2)}
.steps i{display:inline-block;width:22px;height:4px;border-radius:2px;background:var(--wash)}
.steps i.on{background:var(--pine)}
.notebtn{margin:14px 0 0;padding:0;border:0;background:none;color:var(--pine);font:600 14px var(--sans);
text-decoration:underline;text-underline-offset:3px}
.notebox{margin:12px 0 0}
.notebox input,.better select{width:100%;min-height:44px;padding:8px 10px;border:1px solid var(--edge);
border-radius:var(--r-in);background:var(--surface);font-size:16px}
.notebox small,.better small{display:block;margin-top:5px;color:var(--ink-2);font-size:13px}
.better{margin:16px 0 0;padding:14px;border:1px dashed var(--rule-2);border-radius:var(--r-out)}
.better .label{margin-top:0}
.answers{position:fixed;left:0;right:0;bottom:0;z-index:6;background:var(--paper);border-top:1px solid var(--rule);
padding:10px 16px calc(10px + env(safe-area-inset-bottom))}
.answers .row{max-width:728px;margin:0 auto;display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
.answers .row.two{grid-template-columns:1fr 1.6fr}
.ans{min-height:58px;border-radius:var(--r-out);font:600 17px/1.1 var(--sans);border:1.5px solid var(--edge);
background:var(--surface);display:flex;align-items:center;justify-content:center;gap:8px;padding:0 8px;white-space:nowrap}
@media (max-width:389px){.ans{font-size:16px;gap:5px;padding:0 4px}.answers .row{gap:8px}}
.ans svg{width:18px;height:18px;flex:none}
.ans.no{border-color:var(--brick);color:var(--brick)}
.ans.yes,.ans.markit{background:var(--pine);border-color:var(--pine);color:var(--on-pine)}
.ans.markit{font-variant-numeric:tabular-nums}
.ans:disabled{opacity:.55;cursor:default}
.keys{max-width:760px;margin:8px auto 0;font:500 12px/1 var(--sans);color:var(--ink-2);display:none;
justify-content:center;gap:16px;flex-wrap:wrap}
@media (hover:hover) and (pointer:fine){.keys{display:flex}}
kbd{font:600 11px/1 var(--sans);border:1px solid var(--rule-2);border-bottom-width:2px;border-radius:3px;padding:2px 5px;
background:var(--surface);color:var(--ink);margin-right:3px}
.toast{position:fixed;left:50%;transform:translateX(-50%);bottom:94px;z-index:7;background:var(--ink);color:var(--paper);
border-radius:var(--r-out);padding:10px 14px;font:500 14px/1.2 var(--sans);display:flex;gap:16px;align-items:center;
box-shadow:0 6px 18px rgba(0,0,0,.25);white-space:nowrap;max-width:calc(100vw - 32px)}
.toast button{background:none;border:0;color:inherit;font:700 14px var(--sans);text-decoration:underline;
text-underline-offset:3px;padding:4px 0}
.far{margin:22px 0 0}
.far h2{font:600 12px/1 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2);margin:0 0 10px}
.far ul{list-style:none;margin:0;padding:0}
.far li{display:grid;grid-template-columns:7rem 1fr 6.5rem;gap:10px;align-items:center;padding:6px 0;font:500 14px/1.2 var(--sans)}
.far li .tr{height:5px;background:var(--wash);border-radius:999px;overflow:hidden}
.far li .tr i{display:block;height:100%;background:var(--pine);min-width:2px}
.far li span:last-child{text-align:right;color:var(--ink-2);font-size:13px;font-variant-numeric:tabular-nums}
.small{color:var(--ink-2);font-size:13px;line-height:1.45;margin:14px 0 0}
.empty{padding:28px 18px}
.empty h1{font:600 24px/1.25 var(--serif);margin:0 0 8px}
.lede{color:var(--ink-2);margin:0 0 16px;font-size:15px}
h1.page{font:600 28px/1.2 var(--serif);margin:4px 0 4px}
.box{background:var(--surface);border:1px solid var(--rule);border-radius:var(--r-out);padding:14px 16px;margin:0 0 12px}
.new{display:grid;gap:10px}
.new input[type=text]{width:100%;min-height:44px;padding:8px 10px;border:1px solid var(--edge);border-radius:var(--r-in);
background:var(--surface);font-size:16px}
.checks{display:flex;flex-wrap:wrap;gap:8px}
.checks label{display:flex;align-items:center;gap:6px;border:1px solid var(--edge);border-radius:var(--r-in);padding:7px 10px;
font:500 14px/1.2 var(--sans);background:var(--surface)}
.checks input{accent-color:var(--pine);width:16px;height:16px;margin:0}
.btn{min-height:42px;padding:0 14px;border-radius:var(--r-in);border:1px solid var(--edge);background:var(--surface);
font:600 14px/1 var(--sans)}
.btn.primary{background:var(--pine);border-color:var(--pine);color:var(--on-pine)}
.btn.warn{color:var(--brick);border-color:var(--brick)}
.made{border:1px solid var(--pine);background:var(--pine-soft)}
.made p{margin:0 0 8px}
.url{font:500 14px/1.4 ui-monospace,"Cascadia Mono",Consolas,monospace;word-break:break-all;background:var(--surface);
border:1px solid var(--rule-2);border-radius:var(--r-in);padding:8px 10px;margin:0 0 10px}
.acts{display:flex;gap:8px;flex-wrap:wrap}
.link{padding:0}
.link .who{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:14px 16px 0}
.link .who b{font:600 19px/1.25 var(--serif)}
.state{font:600 12px/1 var(--sans);letter-spacing:.05em;text-transform:uppercase;padding:4px 7px;border-radius:var(--r-in);
white-space:nowrap}
.state.active{background:var(--pine-soft);color:var(--pine)}
.state.paused{background:var(--amber-soft);color:var(--amber)}
.state.owner,.state.off{background:var(--wash);color:var(--ink-2)}
.link .meta{padding:4px 16px 0;font-size:14px;margin:0}
.nums{display:grid;grid-template-columns:repeat(3,1fr);margin:12px 0 0;border-top:1px solid var(--rule)}
.nums div{padding:10px 16px;border-left:1px solid var(--rule)}
.nums div:first-child{border-left:0}
.nums b{display:block;font:600 18px/1.2 var(--sans);font-variant-numeric:tabular-nums}
.nums span{font-size:12.5px;color:var(--ink-2);line-height:1.3;display:block}
.link .acts{padding:12px 16px 14px;border-top:1px solid var(--rule)}
.said{list-style:none;margin:0;padding:0 16px;border-top:1px solid var(--rule)}
.said li{display:grid;grid-template-columns:1fr auto;gap:4px 10px;padding:10px 0;border-bottom:1px solid var(--rule);font-size:14.5px}
.said li:last-child{border-bottom:0}
.said .what{font-weight:600}
.said .how{color:var(--ink-2);grid-column:1}
.said .v{font:600 13px/1 var(--sans);padding:4px 7px;border-radius:var(--r-in);align-self:start;justify-self:end}
.v.yes{background:var(--pine-soft);color:var(--pine)}.v.no{background:var(--brick-soft);color:var(--brick)}
.v.unsure{background:var(--wash);color:var(--ink-2)}
.said .one{grid-column:2;justify-self:end;background:none;border:0;color:var(--pine);font:600 13px var(--sans);
text-decoration:underline;padding:0}
.merge{border-left:4px solid var(--pine);background:var(--pine-soft);padding:12px 14px;border-radius:var(--r-in);margin:16px 0 0;
font-size:15px}
.forget{margin:24px 0 0}
.forget button{min-height:44px;padding:0;border:0;background:none;color:var(--ink-2);font:500 14px/1.2 var(--sans);
text-decoration:underline;text-underline-offset:3px}
.merge code{font:500 13px/1.4 ui-monospace,"Cascadia Mono",Consolas,monospace;display:block;margin-top:6px;word-break:break-all}
@media (prefers-reduced-motion:reduce){.card,.track .mine{transition:none}}
textarea{font:inherit;color:inherit}
.asks{margin:18px 0 0}
.asks h2{font:600 12px/1.3 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2);margin:0 0 8px}
.asks ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.ask{display:block;width:100%;min-height:56px;text-align:left;background:var(--surface);border:1px solid var(--rule);
border-radius:var(--r-out);padding:12px 14px}
.ask b{display:block;font:600 17px/1.35 var(--serif);color:var(--ink)}
.ask .st{display:block;margin-top:4px;font:500 13px/1.3 var(--sans);color:var(--ink-2)}
.ask.wait{border-left:4px solid var(--amber);padding-left:11px}
.ask.wait .st{color:var(--amber);font-weight:700;letter-spacing:.05em;text-transform:uppercase;font-size:12px}
.ask.done{background:transparent}
.ask.done b{font-weight:400;color:var(--ink-2)}
.back{min-height:44px;padding:0;border:0;background:none;color:var(--pine);font:600 15px/1.2 var(--sans);
text-decoration:underline;text-underline-offset:3px}
.entry{margin:4px 0 0}
.entry h2{font:600 23px/1.3 var(--serif);margin:0 0 6px}
.entry h2:focus{outline:none}
.entry .was{margin:0 0 12px;font:500 14px/1.35 var(--sans);color:var(--ink-2)}
.entry .what p{font:400 17px/1.6 var(--serif);margin:0 0 12px;white-space:pre-line;overflow-wrap:anywhere}
.where{list-style:none;margin:0;padding:0}
.where li{margin:0 0 6px;font:500 15px/1.45 var(--sans);overflow-wrap:anywhere}
.where a{color:var(--pine);font-weight:600;text-underline-offset:3px}
.where .plain{color:var(--ink-2)}
.picks{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:10px;margin:14px 0 0}
.pick{min-height:58px;border-radius:var(--r-out);border:1.5px solid var(--edge);background:var(--surface);
font:600 16px/1.2 var(--sans);padding:8px 10px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px}
.pick small{font:700 11px/1 var(--sans);letter-spacing:.07em;text-transform:uppercase;color:var(--pine)}
.pick[aria-pressed="true"]{background:var(--pine);border-color:var(--pine);color:var(--on-pine)}
.pick[aria-pressed="true"] small{color:var(--on-pine)}
.notelabel{display:block;margin:18px 0 6px;font:600 14px/1.3 var(--sans)}
.notelabel span{font-weight:500;color:var(--ink-2)}
#asknote{display:block;width:100%;min-height:120px;padding:10px;border:1px solid var(--edge);border-radius:var(--r-in);
background:var(--surface);font:16px/1.5 var(--sans);resize:vertical}
#msgnote{display:block;width:100%;min-height:84px;padding:10px;border:1px solid var(--edge);border-radius:var(--r-in);
background:var(--surface);font:16px/1.5 var(--sans);resize:vertical}
@media (prefers-color-scheme:dark){#asknote,#msgnote{color-scheme:dark}}
.count{display:block;min-height:18px;margin-top:4px;color:var(--ink-2);font-size:13px;text-align:right}
.saverow{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;margin:10px 0 0}
.saverow .btn{min-height:48px;padding:0 20px;font-size:16px}
.askmsg{color:var(--brick);font:600 14px/1.3 var(--sans)}
.top .row1 .menubtn{margin-left:auto}
.menubtn{min-height:42px;padding:0 12px;border:1px solid var(--edge);border-radius:var(--r-in);background:var(--surface);
font:600 14px/1 var(--sans);display:flex;align-items:center;gap:7px}
.menubtn svg{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round}
.menubtn[aria-expanded="true"]{border-color:var(--pine);color:var(--pine)}
.menu{position:absolute;right:16px;top:calc(100% + 4px);z-index:12;background:var(--surface);border:1px solid var(--rule);
border-radius:var(--r-out);box-shadow:0 8px 22px rgba(0,0,0,.2);padding:6px;display:grid;min-width:210px}
.menu button{min-height:46px;text-align:left;padding:0 12px;border:0;background:none;border-radius:var(--r-in);
font:600 15px/1.2 var(--sans);color:var(--ink)}
.menu button[aria-current]{color:var(--pine);background:var(--pine-soft)}
.tabs{position:fixed;left:0;right:0;bottom:0;z-index:9;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));
background:var(--surface);border-top:1px solid var(--rule);padding-bottom:env(safe-area-inset-bottom)}
.tabs button{min-height:58px;border:0;background:none;color:var(--ink-2);font:600 11.5px/1.15 var(--sans);display:flex;
flex-direction:column;align-items:center;justify-content:center;gap:4px;padding:6px 2px}
.tabs .ic{position:relative;display:inline-flex}
.tabs svg{width:22px;height:22px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.tabs button[aria-current]{color:var(--pine)}
.tabs .n{position:absolute;top:-7px;left:15px;min-width:20px;padding:2px 5px;border-radius:999px;background:var(--amber-soft);
color:var(--amber);font:700 11.5px/14px var(--sans);text-align:center;font-variant-numeric:tabular-nums}
main.own{max-width:1080px;padding-bottom:96px}
main.own.judging{padding-bottom:220px}
.answers.own{bottom:calc(58px + env(safe-area-inset-bottom))}
.toast.own{bottom:calc(74px + env(safe-area-inset-bottom))}
.toast.own.judging{bottom:calc(152px + env(safe-area-inset-bottom))}
.tabs .railbrand{display:none}
@media (min-width:900px){
.tabs{top:0;bottom:0;right:auto;width:212px;display:flex;flex-direction:column;gap:2px;padding:10px 10px 16px;
border-top:0;border-right:1px solid var(--rule);z-index:6}
.tabs .railbrand{display:block;margin:0;padding:14px 14px 22px;font:600 18px/1.1 var(--brand);white-space:nowrap}
.tabs .railbrand span{font:500 13px/1 var(--sans);color:var(--ink-2);margin-left:6px;letter-spacing:.02em}
.tabs button{flex-direction:row;justify-content:flex-start;gap:12px;min-height:46px;padding:0 14px;font-size:15px;
border-radius:var(--r-in);flex:none}
.tabs button[aria-current]{background:var(--pine-soft)}
.top.own .in{max-width:none;margin:0 0 0 212px;padding:10px 28px 9px}
.top.own .brand{display:none}
main.own{margin:0 0 0 212px;padding:22px 28px 60px}
main.own.judging{padding-bottom:150px}
.answers.own{left:212px;bottom:0}
.toast.own,.toast.own.judging{left:calc(50% + 106px);bottom:94px}}
.grid{display:grid;gap:12px;align-items:start}
@media (min-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (min-width:1260px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}.tile.two{grid-column:span 2}}
.tile{background:var(--surface);border:1px solid var(--rule);border-radius:var(--r-out);padding:14px 16px;min-width:0}
.tile.wide{grid-column:1/-1}
.tile h2{font:600 19px/1.3 var(--serif);margin:0 0 10px}
.big{font:600 32px/1.1 var(--serif);margin:0 0 8px;font-variant-numeric:tabular-nums}
.big small{font:500 15px/1.2 var(--sans);color:var(--ink-2);margin-left:6px}
.rows{margin:0;display:grid;gap:7px}
.rows>div{display:flex;justify-content:space-between;align-items:baseline;gap:14px;font-size:15px}
.rows dt{color:var(--ink-2)}
.rows dd{margin:0;text-align:right;font-weight:600;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.none{color:var(--ink-2);font-style:italic;font-weight:500}
.flag{display:inline-block;font:600 12px/1 var(--sans);letter-spacing:.03em;padding:4px 7px;border-radius:var(--r-in);
white-space:nowrap;background:var(--wash);color:var(--ink-2);vertical-align:2px}
.flag.amber{background:var(--amber-soft);color:var(--amber)}
.flag.ok{background:var(--ok-soft);color:var(--ok)}
.flag.bad{background:var(--brick-soft);color:var(--brick)}
.rows dd small{display:block;margin-top:2px;font:500 13px/1.3 var(--sans);color:var(--ink-2)}
.delta{margin:0 0 4px}
.spark{display:block;width:100%;max-width:520px;height:auto;margin:8px 0 0;overflow:visible}
.spark .base{stroke:var(--rule);stroke-width:1}
.spark path{fill:none;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke}
.spark .all{stroke:var(--edge);stroke-width:1.5}
.spark .week{stroke:var(--pine);stroke-width:2}
.spark .end{fill:var(--pine);stroke:var(--surface);stroke-width:2}
.spark .base,.spark path,.spark .end{pointer-events:none}
.spark .hit{fill:transparent}
.spark .hit:hover{fill:var(--wash)}
.axis{display:flex;justify-content:space-between;max-width:520px;margin:2px 0 0;font:500 12px/1.3 var(--sans);color:var(--ink-2)}
#visitorsbody .spark,#visitorsbody .axis{max-width:none}
.tv{margin:8px 0 0}
.tv summary{cursor:pointer;min-height:36px;font:600 14px/2.4 var(--sans);color:var(--pine)}
.tv table{border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
.tv th,.tv td{padding:4px 16px 4px 0;text-align:right;border-bottom:1px solid var(--rule)}
.tv th{font:600 13px/1.3 var(--sans);color:var(--ink-2)}
.tv th:first-child,.tv td:first-child{text-align:left}
.reads{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:6px 34px;margin:10px 0 0}
.reads h3{margin:8px 0 2px;font:600 15px/1.4 var(--sans)}
.reads table{width:100%}
.reads th{white-space:nowrap}
.reads th:last-child,.reads td:last-child{padding-right:0}
.reads td{overflow-wrap:anywhere}
.reads td+td{white-space:nowrap}
.reads a{color:var(--pine)}
.hc{list-style:none;margin:0;padding:0;display:grid;gap:16px}
.hc .small{margin:6px 0 0}
.strip{display:block;width:100%;height:10px;margin:8px 0 0}
.strip .track{fill:var(--rule)}
.strip .down{fill:var(--brick)}
.nights{list-style:none;margin:0;padding:0}
.nights li{padding:9px 0;border-bottom:1px solid var(--rule);font-size:14.5px}
.nights .at{margin-left:8px;color:var(--ink-2);font:500 13px/1.4 var(--sans);font-variant-numeric:tabular-nums}
.nights li>span:last-child{display:block;margin-top:4px;overflow-wrap:anywhere}
.nights small{color:var(--ink-2)}
.tops{margin:0;padding-left:22px;display:grid;gap:6px}
.tops button,.goask{padding:0;border:0;background:none;text-align:left;color:var(--pine);font:600 15px/1.4 var(--sans);
text-decoration:underline;text-underline-offset:3px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0}
.chip{min-height:38px;padding:0 13px;border:1px solid var(--edge);border-radius:999px;background:var(--surface);
font:600 13.5px/1 var(--sans);color:var(--ink-2)}
.chip[aria-pressed="true"]{border-color:var(--pine);background:var(--pine-soft);color:var(--pine)}
.trail{display:block;margin-top:6px;font:500 13px/1.45 var(--sans);color:var(--ink-2)}
.reply{display:block;margin-top:8px;padding:8px 10px;border-left:3px solid var(--rule-2);background:var(--wash);
border-radius:var(--r-in);font:400 15px/1.5 var(--serif);color:var(--ink);white-space:pre-line;overflow-wrap:anywhere}
.ask .reply{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.msgbox{margin:16px 0 0}
.msgbox h2{font:600 19px/1.3 var(--serif);margin:0 0 8px}
.claude{margin:12px 0 0;font:500 14px/1.4 var(--sans);color:var(--ink-2)}
.msgs{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.msg{background:var(--surface);border:1px solid var(--rule);border-radius:var(--r-out);padding:12px 14px}
.msg>p{margin:0;font:400 16px/1.55 var(--serif);white-space:pre-line;overflow-wrap:anywhere}
.rec{background:var(--surface);border:1px solid var(--rule);border-radius:var(--r-out);padding:14px 16px;margin:0 0 12px}
.rec.waiting{border-left:4px solid var(--amber);padding-left:13px}
.rec h2,.rec h3{font:600 19px/1.3 var(--serif);margin:0 0 6px}
.rec .when{margin:0 0 4px;font:600 13px/1.3 var(--sans);color:var(--ink-2)}
.lines{margin:0 0 10px;padding-left:20px}
.recrow h3 a{color:var(--pine)}
.tile>.small+.rec{margin-top:14px}
.rwords{margin:8px 0 0;padding:2px 0 2px 12px;border-left:3px solid var(--rule);white-space:pre-line;overflow-wrap:anywhere}
.lines li{margin:0 0 5px;overflow-wrap:anywhere}
.rec details{margin:8px 0 0}
.rec summary{cursor:pointer;min-height:36px;font:600 14px/2.4 var(--sans);color:var(--pine)}
.rec dl{margin:6px 0 0}
.rec dt{margin:10px 0 2px;font:600 13px/1.3 var(--sans);color:var(--ink-2)}
.rec dd{margin:0;white-space:pre-line;overflow-wrap:anywhere}
.lane{margin:22px 0 0}
.lane>h2{font:600 22px/1.25 var(--serif);margin:0 0 10px}
.lane ul{list-style:none;margin:0;padding:0}
.recrow{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.acts2{list-style:none;margin:0;padding:0}
.acts2 li{display:grid;grid-template-columns:minmax(0,11rem) 1fr;gap:4px 14px;padding:10px 0;border-bottom:1px solid var(--rule);
font-size:15px}
.acts2 .at{color:var(--ink-2);font:500 13.5px/1.5 var(--sans);font-variant-numeric:tabular-nums}
@media (max-width:560px){.acts2 li{grid-template-columns:1fr}}
.keyrow{padding:10px 0 0;border-top:1px solid var(--rule);margin-top:10px}
.keyrow:first-of-type{border-top:0;margin-top:0;padding-top:0}
.keyrow .who{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.trailbox{margin:0 0 12px}
.quiet{margin:26px 0 0;padding:16px 0 0;border-top:1px solid var(--rule)}
.quiet h2{font:600 15px/1.3 var(--sans);color:var(--ink-2);margin:0 0 10px}
.quiet .btn,.empty .btn{margin:0 6px 6px 0}
.codein input{display:block;width:12ch;min-height:44px;margin:8px 0 10px;padding:6px 10px;border:1px solid var(--edge);
border-radius:var(--r-in);background:var(--surface);font:600 22px/1 var(--sans);letter-spacing:.12em;font-variant-numeric:tabular-nums}
.sub{margin:22px 0 0}
.sub h2{font:600 19px/1.3 var(--serif);margin:0 0 6px}
.code{font:600 34px/1.2 var(--sans);letter-spacing:.08em;font-variant-numeric:tabular-nums;margin:8px 0 0}
`;

const FONTS = `<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=Playfair+Display:wght@600&display=swap" rel="stylesheet">`;

// The words the page itself says. A card's words are the pack's.
const NEEDS_LINK = "This page needs a link";
const NEEDS_WORDS = "Open the private link you were sent once on this device, and this page will remember it.";
const FORGET = "Forget this link on this device";
const FORGET_ASK = "Forget this link on this device? To open the bench here again, you will need the link.";
const KEPT = "Your answers are kept with this link, and nothing else about you is. Answers and notes become " +
  "part of Granite Record’s open data, with no name on them.";
// Hers, since the admin sign-in: what is kept of her devices and her passkeys besides.
const KEPT_OWNER = "Your answers are kept with this link, and of each device you sign in, its browser and system " +
  "and when it signed in and was last used, and of each passkey you add, its id and public key, the browser and " +
  "system it was added on, and when it was added and last used; nothing else about you is. Answers and notes become " +
  "part of Granite Record’s open data, with no name on them.";
// HER DEVICE, NOT SIGNED IN (the admin sign-in): what the page says, and its buttons.
const SIGNIN_TITLE = "This device is not signed in";
const SIGNIN_WORDS = "Your dashboard opens only on a device you have signed in. Press Confirm this device, and a " +
  "one-time link goes to your admin address. Open it on this device, in this browser, within 15 minutes, and the " +
  "device stays signed in for 30 days.";
const SIGNIN_BUTTON = "Confirm this device";
const SETUP_TITLE = "Device sign-in is not set up";
const SETUP_WORDS = "Your dashboard opens only on a device you have signed in, and signing one in needs the " +
  "ADMIN_EMAIL secret on the Pages project. Until it is set, nothing of your dashboard opens.";
// HER TWO WAYS IN WITHOUT A LINK (6 December 2026): a passkey, or a code from a device of hers
// signed in. Quietly, under what a page with no link says; and the passkey beside Confirm this
// device, where her link is on a device not signed in.
const QUIET_TITLE = "Signing in to your dashboard?";
// Why no button for the email stands here: the owner was locked out on 22 December 2026, with no
// device signed in and no passkey, and this page did not say that the email needs the link.
const EMAIL_WORDS = "To sign in by email, open your private link here first. The button to send the email is on the page it opens.";
const PASSKEY_BUTTON = "Sign in with a passkey";
const CODE_BUTTON = "Sign in with a code";
const CODE_WORDS = "On a device already signed in, open Devices in the menu and press Sign in another device. Type " +
  "the code it shows here.";
// After a code signs this device in, where its browser can make a passkey with the device's own
// lock: offered once.
const OFFER_TITLE = "Signed in";
const OFFER_WORDS = "This device is signed in for 30 days. Add a passkey for it, and it signs in again by itself, " +
  "with its screen lock, a fingerprint or your face, and no code.";
const OFFER_BUTTON = "Add a passkey for this device";
// The page a one-time link opens: one button, and nothing asked of the bench before it is pressed.
const CONFIRM_TITLE = "Sign in this device?";
const CONFIRM_WORDS = "You asked to open your dashboard on this device. Press Sign in to finish. The link works " +
  "once, within 15 minutes of when it was sent, and only in the browser that asked for it.";
const CONFIRM_BUTTON = "Sign in";
const CONFIRM_ELSEWHERE = "A sign-in link works only in the browser that asked for it, which holds your link. Open " +
  "it there, on the device where you pressed Confirm this device.";
// The Devices menu: what it is, the questions asked before signing out or removing a passkey, and
// what its code and its passkeys are.
const DEVICES_LEDE = "Each device your dashboard is signed in on: its browser and system, when it signed in and " +
  "was last used. A device stays signed in for 30 days.";
const OUT_SELF_ASK = "Sign out this device? Your dashboard opens here again only once you sign it in again.";
const OUTALL_ASK = "Sign out every device, this one too? Each opens your dashboard again only once you sign it in " +
  "again. Codes not yet used stop working; your passkeys stay until you remove them.";
const CODE_LEDE = "A code to type on another device, under Sign in with a code. It works once, within 10 minutes.";
const PASSKEYS_LEDE = "A passkey signs a device in by itself, with no link or code, until you remove it. Adding one " +
  "sends a notice to your admin address.";
const PASSKEY_REMOVE_ASK = "Remove this passkey? It signs no device in again. Devices it signed in stay signed in " +
  "until you sign them out.";
// The owner's Your input tab: one line at its top, what it is and that her notes stay hers.
const INPUT_LEDE = "Things waiting on your word, one at a time, and a box for anything else. Only you see your " +
  "answers, notes and messages here; Claude reads them on the laptop, and they never become part of Granite " +
  "Record’s open data.";
// What the dashboard says of what nothing measures yet: what the watch Worker has not measured
// (workers/watch/), and what nothing measures at all.
const UNMEASURED = "Not measured yet";

// THE ADDRESSES AN ENTRY MAY SEND HER TO (the list's format, ASKS_FORMAT.md): https on
// graniterecord.org, a preview of it (a subdomain of graniterecord.pages.dev) or claude.ai,
// and nothing else: no other scheme or host, no user:password@, no port. The pack refuses a
// list with any other (bench_pack.py LINK_RULE, its twin, held to this by _bench_asks_pack),
// and the page draws one that reached the database anyway as its words alone, never a link.
export const LINK_RULE = String.raw`^https://(?:graniterecord\.org|(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+graniterecord\.pages\.dev|claude\.ai)(?:/[A-Za-z0-9\-._~/?=&%+#:!$,;*()@]*)?$`;

// THE PAGE'S SCRIPT, in one function under the answer's nonce. String.raw, so
// the page receives its backslashes as written.
//
// The card has three parts: #head (what is being judged), #player (YouTube's
// player and the bench's own controls, made once and kept between items, so
// a new recording is cued rather than loaded again) and #body (the step, the
// question, a better answer, the note). The answers are #answers, pinned to
// the foot of the screen.
export const SCRIPT = String.raw`(function(){
"use strict";
// THE TOKEN LEAVES THE ADDRESS AT ONCE. YouTube's player API sends the page's whole
// address to YouTube when it makes the player (its forigin), and the address held the
// token after "#" (seen on 17 November 2026). So it is read, taken out of the address
// bar before anything else runs, and kept on this device (localStorage), so /bench
// alone opens it again here; nowhere else, and never sent but in a request's body. A
// token in the address replaces the kept one; one a tab kept before (sessionStorage,
// until 21 November 2026) moves to the device. A one-time sign-in link's token (#confirm=,
// the admin sign-in) leaves the address the same way, is kept in this page alone (C), and
// is sent only by the button that signs this device in.
var H=location.hash||"",C="",T="";if(/^#confirm=/.test(H))C=H.slice(9);else T=H.replace(/^#(t=)?/,"");
if(location.hash){try{history.replaceState(null,"",location.pathname+location.search);}catch(e){}}
var KEY="gr.bench",was="";try{was=sessionStorage.getItem("bench")||"";}catch(e){}
try{if(!T)T=localStorage.getItem(KEY)||was;if(T)localStorage.setItem(KEY,T);if(was)sessionStorage.removeItem("bench");}catch(e){if(!T)T=was;}
// The device forgets the link: when the bench answers it 404, and when asked to.
function forget(){T="";try{localStorage.removeItem(KEY);}catch(e){}try{sessionStorage.removeItem("bench");}catch(e){}
var f=document.getElementById("forget");if(f)f.hidden=true;}
var $=function(id){return document.getElementById(id);};
var E={"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"};
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return E[c];});}
function hms(x){x=Math.max(0,Math.round(Number(x)||0));var h=Math.floor(x/3600),m=Math.floor(x%3600/60),s=x%60;
return (h?h+":"+(m<10?"0":"")+m:m)+":"+(s<10?"0":"")+s;}
function num(n){return Number(n||0).toLocaleString("en-US");}
var MONTHS=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
function day(d){var m=/^(\d{4})-(\d\d)-(\d\d)/.exec(d||"");return m?(+m[3])+" "+MONTHS[+m[2]-1]:"";}
// THE DAY OF A MOMENT, as the state's own clock has it (src/lib/state_settings.json "timezone"):
// her answers are kept by their moment in UTC (store.js iso()), so an evening's answer is
// already the next day by its first ten characters.
var ZONE=${JSON.stringify(TIMEZONE)};
function zoneDay(t){var d=new Date(t),p={};if(!t||isNaN(d))return "";
try{new Intl.DateTimeFormat("en-US",{timeZone:ZONE,month:"numeric",day:"numeric"}).formatToParts(d)
.forEach(function(x){p[x.type]=x.value;});}catch(e){return day(t);}return p.day&&p.month?p.day+" "+MONTHS[p.month-1]:day(t);}
// A moment with its time, on the state's clock: "Fri 4 Dec, 12:21 pm".
function when(t){var d=new Date(t),p={};if(!t||isNaN(d))return "";
try{new Intl.DateTimeFormat("en-US",{timeZone:ZONE,weekday:"short",month:"numeric",day:"numeric",hour:"numeric",
minute:"2-digit",hour12:true}).formatToParts(d).forEach(function(x){p[x.type]=x.value;});}catch(e){return zoneDay(t);}
return p.weekday+" "+p.day+" "+MONTHS[p.month-1]+", "+p.hour+":"+p.minute+" "+String(p.dayPeriod||"").toLowerCase();}
// How long ago, by the bench's clock where it said what time it was (S.skew).
function ago(t){var s=(Date.now()+S.skew-new Date(t).getTime())/1000;if(!t||isNaN(s))return "";if(s<90)return "just now";
var m=Math.round(s/60);if(m<90)return m+" min ago";var h=Math.round(m/60);if(h<36)return h+" hours ago";
return Math.round(h/24)+" days ago";}
var MONTHS_LONG=["January","February","March","April","May","June","July","August","September","October","November","December"];
function monthName(m){var x=/^(\d{4})-(\d\d)$/.exec(m||"");return x?MONTHS_LONG[+x[2]-1]+" "+x[1]:"";}
var ICON={no:'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
yes:'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
unsure:'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7.2 7.4a2.9 2.9 0 1 1 4.1 2.6c-.8.4-1.3 1-1.3 1.9v.4" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"/><circle cx="10" cy="15.6" r="1.25" fill="currentColor"/></svg>',
mark:'<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="10" cy="10" r="2.6" fill="currentColor"/></svg>'};
var SAID={yes:"Yes",no:"No",unsure:"Not sure"};
// What the page holds: the last view the bench gave; the item shown, the
// step it is on and the answers given to its steps; the mode (ask, mark,
// better); whether the note is open; this sitting's answers by group.
var S={view:null,queue:"mix",item:null,step:0,steps:[],mode:"ask",note:false,you:{},busy:false,
tab:"judge",links:null,made:null,open:{},label:"",saved:null,toastT:0,
asks:null,ask:null,pick:"",drafts:{},
land:true,menu:false,admin:{},failed:{},skew:0,filter:"",msgs:[],allmsgs:false,claude:null,keys:null,goto:"",
devs:null,signin:"",devsaid:"",pks:false,code:null};
// The dashboard's panes: her six tabs, and the menu's four (judge is the bench itself).
var BAR=["home","input","updates","roadmap","visitors","site"],MENU=["judge","links","devices","activity"],
PANES=BAR.concat(["links","devices","activity"]),ADMIN=["home","updates","roadmap","visitors","site","activity"];
var TOAST_MS=6000,HOLD_EVERY=120000,LEAD=8,SWIPE=80,NOTE_MOST=2000,NOTE_NEAR=300,TOKEN=/^[A-Za-z0-9_-]{43}$/;
// HER PASSKEYS (6 December 2026): whether this browser has WebAuthn at all; where it has not,
// no passkey button is drawn. A challenge, and what the browser signs or makes, travel as base64url.
var PK=!!(window.PublicKeyCredential&&navigator.credentials&&navigator.credentials.get&&navigator.credentials.create);
function bin(s){s=String(s||"").replace(/-/g,"+").replace(/_/g,"/");while(s.length%4)s+="=";
var b=atob(s),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u;}
function b64(x){var u=new Uint8Array(x),s="";for(var i=0;i<u.length;i++)s+=String.fromCharCode(u[i]);
return btoa(s).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");}

// Every request: the link's token in the body where this device holds one, and the device's
// cookie, which the browser alone holds and sends -- so her device signed in needs no link at all.
// HER LINK ON A DEVICE NOT SIGNED IN (401 "device"), or a bench without the ADMIN_EMAIL secret
// (503 "setup"): what asked is left unanswered, and the sign-in drawn. post() is the request
// alone, for the sign-in's own route, which takes no link and whose answers are its own to say.
function post(path,b){return fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b),
credentials:"same-origin",cache:"no-store"}).then(function(r){return r.text().then(function(x){
var d=null;try{d=JSON.parse(x);}catch(e){}return {status:r.status,data:d};});},function(){return {status:0,data:null};});}
function api(path,body){var b=T?{t:T}:{};for(var k in body)if(Object.prototype.hasOwnProperty.call(body,k))b[k]=body[k];
return post(path,b).then(function(r){return gated(r)?new Promise(function(){}):r;});}
function gated(r){var w=r.data&&r.data.why;if(!(r.status===401&&w==="device")&&!(r.status===503&&w==="setup"))return false;
signIn(w);return true;}

// ---- the recording: YouTube's player API, the youtube-nocookie player -------
var YTP=null,ytReady=false,ytWant=null,ytAsked=false,ytVideo="";
function ytLoad(){if(ytAsked)return;ytAsked=true;window.onYouTubeIframeAPIReady=function(){
YTP=new YT.Player("yt",{host:"https://www.youtube-nocookie.com",videoId:ytWant.id,
playerVars:{start:ytWant.start,rel:0,playsinline:1,origin:location.origin},
events:{onReady:function(){ytReady=true;ytVideo=ytWant.id;}}});};
var s=document.createElement("script");s.src="https://www.youtube.com/iframe_api";document.head.appendChild(s);}
// The recording CUED 8 seconds before the site's time, the moment and what leads
// to it, and never played until asked: cueVideoById plays nothing (a seekTo on a
// recording not yet started would).
function cue(id,at){var start=Math.max(0,Math.floor(at-LEAD));ytWant={id:id,start:start};
if(!ytAsked)return ytLoad();if(!ytReady)return;YTP.cueVideoById({videoId:id,startSeconds:start});ytVideo=id;}
function now(){return ytReady&&YTP.getCurrentTime?YTP.getCurrentTime():null;}
function play(at){if(!ytReady)return;YTP.seekTo(Math.max(0,at),true);YTP.playVideo();}
function nudge(d){var t=now();if(t===null)return;YTP.seekTo(Math.max(0,t+d),true);}
function quiet(){if(ytReady&&YTP.pauseVideo)YTP.pauseVideo();}

// ---- drawing -----------------------------------------------------------------
function step(){var c=S.item&&S.item.card;return c&&c.type==="moment"?c.steps[S.step]:null;}
function words(s,at,bold){var t=esc(hms(at));return esc(s||"").replace("{t}",bold?"<b>"+t+"</b>":t);}
function drawTop(){var v=S.view||{},owner=v.role==="owner",judging=S.tab==="judge";
$("tabs").hidden=!owner;$("top").className="top"+(owner?" own":"");
// Her link's dashboard: the six tabs, the menu, and room kept at the foot for the bar.
$("main").className=owner?"own"+(judging?" judging":""):"";$("answers").className="answers"+(owner?" own":"");
$("toast").className="toast"+(owner?" own"+(judging?" judging":""):"");$("menubtn").hidden=!owner;
$("brandword").textContent=owner?"Admin":"Bench";if(!owner&&S.menu)menu(false);
// What is kept: hers names her devices besides.
$("kept").textContent=owner?"${KEPT_OWNER}":"${KEPT}";
BAR.concat(MENU).forEach(function(t){var b=$(t+"tab");b.toggleAttribute("aria-current",S.tab===t);
if(S.tab===t)b.setAttribute("aria-current","page");});
// The owner's Your input tab: how many entries wait on her word, beside its name.
var w=owner?Number(v.asks)||0:0;$("inputn").textContent=w?num(w):"";$("inputn").hidden=!w;
$("inputtab").setAttribute("aria-label",w?"Your input, "+num(w)+" waiting":"Your input");
var qs=v.queues||[],k=$("kind");
k.innerHTML=qs.map(function(q){return '<option value="'+esc(q.queue)+'">'+esc(q.label)+"</option>";}).join("")+
(qs.length>1?'<option value="mix">A mix of all '+(qs.length===3?"three":qs.length===2?"two":"of them")+"</option>":"");
k.value=S.queue;k.hidden=!qs.length||!judging;
(owner?$("kindrow"):$("kindtop")).appendChild(k);$("kindrow").hidden=!owner||!judging;
var p=v.progress;$("track").hidden=$("plabel").hidden=!judging||!p;if(!p)return;
var you=S.you[p.label]||0,goal=Math.max(1,p.goal);
$("pdone").style.width=(Math.max(0,p.done-you)/goal*100)+"%";$("pmine").style.width=(Math.min(you,p.done)/goal*100)+"%";
$("pgroup").innerHTML=esc(p.label)+": <b>"+num(p.done)+" of "+num(p.goal)+"</b>";
$("pyou").textContent="you "+you;$("pyou").hidden=!you;}
function drawFar(){var f=(S.view&&S.view.far)||[];$("far").hidden=!f.length;
$("farlist").innerHTML=f.map(function(q){var w=q.pool?Math.min(100,q.judged/q.pool*100):0;
return "<li><span>"+esc(q.label)+'</span><span class="tr"><i style="width:'+w.toFixed(2)+'%"></i></span><span>'+
num(q.judged)+" of "+num(q.pool)+"</span></li>";}).join("");}
// A page that only says something: no link, a link paused, nothing waiting, the day's answers given;
// and her device's sign-in, whose button and line (more) are the page's own markup.
function message(title,text,retry,more){quiet();$("player").hidden=true;$("head").innerHTML="";$("card").className="card empty";
$("body").innerHTML="<h1>"+esc(title)+'</h1><p class="prose">'+esc(text)+"</p>"+(more||"")+
(retry?'<p><button type="button" class="btn" data-do="retry">Try again</button></p>':"");$("answers").innerHTML="";}
function draw(){drawTop();drawFar();var judging=S.tab==="judge";$("judge").hidden=!judging;
PANES.forEach(function(p){$(p).hidden=S.tab!==p;});$("answers").hidden=!judging;
if(!judging){$("toast").hidden=true;if(ADMIN.indexOf(S.tab)>=0)drawPane(S.tab);return quiet();}
var v=S.view;if(!v)return;
if(v.state==="paused")return message("This link is paused","Nothing is asked of it for now. The person who sent it can turn it back on, and it will work again then.");
var it=S.item;if(!it)return message("Nothing waiting right now","Every item this link can be given has an answer. Thank you. New ones are added from time to time; this link keeps working.");
var c=it.card,head="",body="";$("card").className="card";
if(c.type==="moment"){var st=step(),two=c.steps.length>1;$("player").hidden=false;
head='<p class="title">'+esc(c.head)+'</p><p class="meta">'+esc(c.meta)+'</p><p class="billtitle">'+esc(c.title)+"</p>";
$("ctl").innerHTML='<button type="button" data-do="back" aria-label="Back ten seconds">&minus;10 s</button>'+
'<button type="button" class="play" data-do="play">&#9654;&nbsp; Play from '+esc(hms(st.at))+"</button>"+
'<button type="button" data-do="fwd" aria-label="Forward ten seconds">+10 s</button>';
body=(two?'<p class="steps"><i class="on"></i><i class="'+(S.step?"on":"")+'"></i>&nbsp;'+(S.step+1)+" of 2 &middot; "+esc(st.label)+"</p>":"")+
(S.mode==="mark"?'<p class="claimline">'+words(st.find,st.at,true)+"</p>":'<p class="q">'+words(st.q,st.at,false)+"</p>");}
else{quiet();$("player").hidden=true;
head='<p class="head">'+esc(c.head)+'</p><p class="title">'+esc(c.title)+"</p>"+
(c.body?'<p class="label">'+esc(c.label)+'</p><p class="prose">'+esc(c.body)+"</p>":"");
body='<p class="q">'+esc(c.q).replace("{claim}",'<b class="claim">'+esc(c.claim)+"</b>")+"</p>"+(c.def?'<p class="def">'+esc(c.def)+"</p>":"");
if(S.mode==="better"){var o=((v.queues||[]).filter(function(q){return q.queue===it.queue;})[0]||{}).options||[];
body+='<div class="better"><p class="label">'+esc(c.better.label)+'</p><select id="better" aria-label="'+esc(c.better.label)+'">'+
'<option value="">'+esc(c.better.none)+"</option>"+o.map(function(x){return '<option value="'+esc(x)+'">'+esc(x)+"</option>";}).join("")+
"</select><small>"+esc(c.better.from)+"</small></div>";}}
var kept=S.note&&$("note")?$("note").value:"";
body+=S.note?'<div class="notebox"><input type="text" id="note" maxlength="280" aria-label="A note" autocomplete="off">'+
"<small>Optional, one line. Kept with your answer.</small></div>":(S.mode==="mark"?"":'<button type="button" class="notebtn" data-do="note">Add a note</button>');
$("head").innerHTML=head;$("body").innerHTML=body;if(S.note)$("note").value=kept;drawAnswers();}
function drawAnswers(){var a,it=S.item,st=step();
if(S.mode==="mark"){var t=now();a='<div class="row two"><button class="ans" type="button" data-a="lost">'+esc(st.lost)+"</button>"+
'<button class="ans markit" type="button" data-a="mark" id="markit">'+ICON.mark+" "+esc(st.mark)+" "+(t===null?"":esc(hms(t)))+"</button></div>";}
else if(S.mode==="better"){a='<div class="row two"><button class="ans" type="button" data-a="back">Back</button>'+
'<button class="ans yes" type="button" data-a="saveno">Save the No</button></div>';}
else{a='<div class="row"><button class="ans no" type="button" data-a="no" aria-keyshortcuts="ArrowLeft">'+ICON.no+" No</button>"+
'<button class="ans" type="button" data-a="unsure" aria-keyshortcuts="ArrowDown">'+ICON.unsure+" Not sure</button>"+
'<button class="ans yes" type="button" data-a="yes" aria-keyshortcuts="ArrowRight">'+ICON.yes+" Yes</button></div>"+
'<div class="keys"><span><kbd>&larr;</kbd>No</span><span><kbd>&darr;</kbd>Not sure</span><span><kbd>&rarr;</kbd>Yes</span>'+
"<span><kbd>Z</kbd>Undo</span><span><kbd>N</kbd>Note</span>"+(st?"<span><kbd>Space</kbd>Play</span><span><kbd>J</kbd><kbd>L</kbd>10 s</span>":"")+"</div>";}
$("answers").innerHTML=a;}
// The mark button reads the player's own clock, four times a second.
setInterval(function(){if(S.mode!=="mark")return;var b=$("markit"),t=now(),st=step();
if(b&&st)b.innerHTML=ICON.mark+" "+esc(st.mark)+" "+(t===null?"":esc(hms(t)));},250);

// ---- the bench's answers -------------------------------------------------------
// The recording is cued on the Judging view alone, so her dashboard asks nothing of YouTube.
function show(v){S.view=v;var it=(v.items||[])[0]||null;S.item=it;S.step=0;S.steps=[];S.mode="ask";S.note=false;
if(it&&it.card.type==="moment"&&S.tab==="judge")cue(it.card.player.id,it.card.steps[0].at);
S.label=v.progress?v.progress.label:"";draw();}
// HER LINK LANDS ON HOME, the first time the page asks the bench; a contributor's on the bench.
// WITH NO LINK ON THIS DEVICE the bench is asked all the same, with none: her device signed in
// opens her dashboard by its cookie alone, and any other is told the page needs a link. A
// one-time sign-in link opened (C) shows its one button first, and asks the bench nothing.
function start(){if(C)return confirmView();var had=TOKEN.test(T);if(T&&!had)forget();$("forget").hidden=!had;
api("/api/bench/next",{queue:S.queue}).then(function(r){if(r.status===404)return had?lost():needs();
if(!r.data||r.status>=500)return message("The bench cannot be reached just now","Nothing was lost. Try again in a minute.",true);
S.queue=r.data.queue||"mix";var land=S.land&&r.data.role==="owner";S.land=false;
if(land){S.tab="home";show(r.data);return admin("home");}show(r.data);});}
// A link the bench does not know (404: turned off, or wrong), which the device then forgets, so a
// dead link does not linger; and the bench asked once more without one, for a device signed in.
function lost(){forget();start();}
function needs(){S.view=null;S.item=null;S.tab="judge";S.links=null;S.made=null;S.open={};
S.asks=null;S.ask=null;S.pick="";S.drafts={};S.admin={};S.failed={};S.msgs=[];S.claude=null;S.keys=null;S.goto="";
S.devs=null;S.signin="";S.pks=false;S.code=null;
drawTop();$("far").hidden=true;
$("judge").hidden=false;PANES.forEach(function(p){$(p).hidden=true;});$("answers").hidden=false;$("toast").hidden=true;
message("${NEEDS_LINK}","${NEEDS_WORDS}",false,waysIn());}
// NO LINK HERE: quietly, under what the page says, her two ways in without one -- a passkey, where
// this browser has them, and a code from a device of hers signed in, whose box opens on asking.
function waysIn(){return '<section class="quiet" aria-labelledby="quiettitle"><h2 id="quiettitle">${QUIET_TITLE}</h2><p>'+
(PK?'<button type="button" class="btn" data-do="pkin">${PASSKEY_BUTTON}</button>':"")+
'<button type="button" class="btn" data-do="codeopen">${CODE_BUTTON}</button></p>'+
'<p class="small">${EMAIL_WORDS}</p>'+
'<div class="codein" id="codewrap" hidden><p class="small">${CODE_WORDS}</p><input type="text" id="codein" '+
'inputmode="numeric" autocomplete="one-time-code" maxlength="12" spellcheck="false" aria-label="The code">'+
'<button type="button" class="btn primary" data-do="codesend">Sign in</button></div>'+
'<p class="small" id="devsay" role="status"></p></section>';}
// HER LINK ON A DEVICE NOT SIGNED IN: nothing of hers is drawn, the link stays on the device, and
// one button asks for a one-time link by email (what the bench said of the last one, kept), with
// a passkey beside it where this browser has them; a bench without the ADMIN_EMAIL secret says so,
// naming no address, and Try again asks afresh. Signed in, her dashboard lands on Home. A device
// with no link, signed out, is told the page needs a link, and her two ways in.
function signIn(why){S.busy=false;needs();if(why==="device"&&!T)return;S.signin=why;S.land=true;$("forget").hidden=!T;
if(why==="setup")return message("${SETUP_TITLE}","${SETUP_WORDS}",true);
message("${SIGNIN_TITLE}","${SIGNIN_WORDS}",false,'<p><button type="button" class="btn primary" data-do="devask">${SIGNIN_BUTTON}</button>'+
(PK?'<button type="button" class="btn" data-do="pkin">${PASSKEY_BUTTON}</button>':"")+'</p>'+
'<p class="small" id="devsay" role="status"></p>');$("devsay").textContent=S.devsaid;}
function devAsk(){if(S.busy||S.signin!=="device")return;S.busy=true;$("devsay").textContent="Sending…";
api("/api/bench/device",{action:"ask"}).then(function(r){S.busy=false;if(r.status===404)return lost();var d=r.data||{};
S.devsaid=r.status===200&&d.sent?"Sent. Open the link in the email on this device, in this browser, within 15 minutes.":
r.status===429?"Not sent: "+(d.why==="day"?"ten links have been asked for in the last day.":"three links have been asked for in the last hour.")+
(d.next?" Ask again after "+when(d.next)+".":""):
d.why==="mail"?"Not sent: the email could not be sent. Try again in a few minutes.":
d.why==="unready"?"Not sent: device sign-in is not ready yet, since the bench’s tables for it are not loaded.":
"Not sent: the bench could not be reached. Try again.";var s=$("devsay");if(s)s.textContent=S.devsaid;});}
// THE PAGE A ONE-TIME LINK OPENS (#confirm=): its one button, and nothing sent before it is pressed,
// so a mail scanner or a preview that opens the address spends nothing. Only the browser that
// asked holds her link (T) and the cookie the one-time link is bound to.
function confirmView(){if(!TOKEN.test(C)){C="";return message("This sign-in link is not whole",
"Open the link in the email again, or ask for a new one on the device you want to sign in.",true);}
if(!TOKEN.test(T)){C="";return message("Open it where you asked","${CONFIRM_ELSEWHERE}");}
$("forget").hidden=false;S.signin="confirm";
message("${CONFIRM_TITLE}","${CONFIRM_WORDS}",false,'<p><button type="button" class="btn primary" data-do="devconfirm">${CONFIRM_BUTTON}</button></p>'+
'<p class="small" id="devsay" role="status"></p>');}
var REFUSED={used:"This link has been used: each one works once. If this device is not signed in, ask for a new one.",
expired:"This link has expired: each one works for 15 minutes. Ask for a new one on this device.",
elsewhere:"${CONFIRM_ELSEWHERE}",
unknown:"This link is not one the bench sent, or Sign out everywhere voided it. Ask for a new one on this device.",
unready:"Device sign-in is not ready yet, since the bench’s tables for it are not loaded."};
function devConfirm(){if(S.busy||!C||S.signin!=="confirm")return;S.busy=true;$("devsay").textContent="Signing in…";
api("/api/bench/device",{action:"confirm",c:C}).then(function(r){S.busy=false;if(r.status===404){C="";return lost();}
var w=r.data&&r.data.why;
if(r.status===200&&r.data&&r.data.signed){C="";S.signin="";S.devsaid="";S.land=true;return start();}
if(r.status===409&&Object.prototype.hasOwnProperty.call(REFUSED,w)){C="";S.signin="";return message("Not signed in",REFUSED[w],true);}
$("devsay").textContent="Not signed in: the bench could not be reached. Try again.";});}
// SIGNING IN WITH A PASSKEY OR A CODE (functions/api/bench/signin.js), which take no link: what
// the bench or the browser said, in one line under the buttons, which stay. A passkey: a
// challenge from the bench, the browser's own prompt (the screen lock, a fingerprint or a face),
// and what it signed sent back; nothing of it kept in the page.
function say(id,t){if(id==="devsay")S.devsaid=t;var s=$(id);if(s)s.textContent=t;}
var PKSAID={none:"No passkey is set up for your dashboard yet. Sign in another way, then add one in Devices.",
passkey:"Not signed in: the bench did not accept that passkey. Try again, or sign in another way.",
code:"Not signed in: that code is wrong, used, or past its 10 minutes. Make a new one and try again.",
cancel:"Not signed in: the passkey prompt was closed or timed out.",
fail:"Not signed in: this browser could not use a passkey here.",
setup:"Not signed in: device sign-in is not set up, since the ADMIN_EMAIL secret is not set.",
unready:"Not signed in: this way in is not ready yet, since the bench’s tables for it are not loaded.",
net:"Not signed in: the bench could not be reached. Try again."};
function pkIn(){if(S.busy||!PK)return;S.busy=true;say("devsay","Waiting for your passkey…");
post("/api/bench/signin",{action:"options"}).then(function(r){var o=r.data&&r.data.options;
if(r.status!==200||!o)throw {said:ownOf(PKSAID,r.data&&r.data.why)||PKSAID.net};
return navigator.credentials.get({publicKey:{challenge:bin(o.challenge),rpId:o.rpId,timeout:o.timeout,
userVerification:o.userVerification,allowCredentials:[]}});})
.then(function(c){var x=c.response;return post("/api/bench/signin",{action:"passkey",id:b64(c.rawId),
clientData:b64(x.clientDataJSON),authData:b64(x.authenticatorData),sig:b64(x.signature),
userHandle:x.userHandle&&x.userHandle.byteLength?b64(x.userHandle):null});})
.then(function(r){S.busy=false;if(r.status===200&&r.data&&r.data.signed)return signedIn("passkey");
say("devsay",ownOf(PKSAID,r.data&&r.data.why)||PKSAID.net);})
.catch(function(e){S.busy=false;say("devsay",e&&e.said?e.said:e&&e.name==="NotAllowedError"?PKSAID.cancel:PKSAID.fail);});}
function codeOpen(){var w=$("codewrap");if(w)w.hidden=false;var i=$("codein");if(i&&i.focus)i.focus();}
function codeSend(){if(S.busy)return;var i=$("codein"),v=String(i&&i.value||"").replace(/[\s-]/g,"");
if(!/^\d{8}$/.test(v))return say("devsay","A code is eight digits.");S.busy=true;say("devsay","Signing in…");
post("/api/bench/signin",{action:"code",code:v}).then(function(r){S.busy=false;
if(r.status===200&&r.data&&r.data.signed){if(i)i.value="";return signedIn("code");}
var w=r.data&&r.data.why;say("devsay",w==="bad"?"A code is eight digits.":w==="code"||w==="setup"||w==="unready"?PKSAID[w]:PKSAID.net);});}
// SIGNED IN by either: her dashboard, asked afresh. After a code, where this browser can make a
// passkey with the device's own lock, one is offered first, once.
function signedIn(how){S.signin="";S.devsaid="";S.land=true;var P=window.PublicKeyCredential;
if(how!=="code"||!PK||!P.isUserVerifyingPlatformAuthenticatorAvailable)return start();
P.isUserVerifyingPlatformAuthenticatorAvailable().then(function(y){if(y)return offer();start();},function(){start();});}
function offer(){S.signin="offer";message("${OFFER_TITLE}","${OFFER_WORDS}",false,
'<p><button type="button" class="btn primary" data-do="pkadd">${OFFER_BUTTON}</button><button type="button" class="btn" '+
'data-do="pknot">Not now</button></p><p class="small" id="devsay" role="status"></p>');}
// ADDING A PASSKEY on her device signed in (functions/api/bench/device.js): a challenge bound to
// this device, the browser's prompt to make one, and what it made sent back. The bench emails her
// admin address before it keeps one. From Devices, the list drawn again; from the offer, Home.
var ADDSAID={passkey:"Not added: the bench did not accept what this browser made. Try again.",
mail:"Not added: the notice to your admin address could not be sent. Try again in a few minutes.",
unready:"Not added: passkeys are not ready yet, since the bench’s tables for them are not loaded.",
cancel:"Not added: the passkey prompt was closed or timed out.",
known:"Not added: a passkey of yours is on this device already.",
fail:"Not added: this browser could not make a passkey here.",
net:"Not added: the bench could not be reached. Try again."};
function pkAdd(){if(S.busy||!PK)return;var at=S.tab==="devices"?"pksay":"devsay";S.busy=true;say(at,"Waiting for your passkey…");
api("/api/bench/device",{action:"passkey.options"}).then(function(r){var o=r.data&&r.data.options;if(r.status===404)throw {lost:true};
if(r.status!==200||!o)throw {said:ownOf(ADDSAID,r.data&&r.data.why)||ADDSAID.net};
return navigator.credentials.create({publicKey:{challenge:bin(o.challenge),rp:o.rp,
user:{id:bin(o.user.id),name:o.user.name,displayName:o.user.displayName},pubKeyCredParams:o.pubKeyCredParams,
timeout:o.timeout,attestation:o.attestation,authenticatorSelection:o.authenticatorSelection,
excludeCredentials:(o.excludeCredentials||[]).map(function(x){return {type:x.type,id:bin(x.id)};})}});})
.then(function(c){return api("/api/bench/device",{action:"passkey.add",id:b64(c.rawId),
clientData:b64(c.response.clientDataJSON),attestation:b64(c.response.attestationObject)});})
.then(function(r){S.busy=false;if(r.status===404)return lost();var d=r.data||{};
if(r.status===200&&d.added){if(at==="devsay")return start();if(Array.isArray(d.passkeys))S.pks=d.passkeys;drawDevices();
return say("pksay","Added. A notice went to your admin address.");}
say(at,r.status===429?"Not added: "+(d.why==="day"?"ten passkeys have been added in the last day.":
"five passkeys have been added in the last hour.")+(d.next?" Add another after "+when(d.next)+".":""):
ownOf(ADDSAID,d.why)||ADDSAID.net);})
.catch(function(e){S.busy=false;if(e&&e.lost)return lost();say(at,e&&e.said?e.said:e&&e.name==="NotAllowedError"?
ADDSAID.cancel:e&&e.name==="InvalidStateError"?ADDSAID.known:ADDSAID.fail);});}
function toast(said,undo){$("toastwords").textContent=said;$("undo").hidden=!undo;$("toast").hidden=false;
clearTimeout(S.toastT);S.toastT=setTimeout(function(){$("toast").hidden=true;},TOAST_MS);}
// AN ANSWER IS SENT ONLY WHEN IT IS GIVEN. Nothing is chosen in advance.
function send(answer,side){if(S.busy)return;S.busy=true;var it=S.item,label=S.label,
note=S.note&&$("note")?$("note").value:"",card=$("card");card.classList.add(side==="no"?"out-l":"out-r");
var go=function(tries){api("/api/bench/judge",{queue:S.queue,ref:it.ref,answer:answer,note:note}).then(function(r){
if(r.status===429&&r.data&&r.data.why==="fast"&&tries<2)return setTimeout(function(){go(tries+1);},1100);
S.busy=false;card.classList.remove("out-l","out-r");
if(r.status===404)return lost();
if(r.status===200){if(label)S.you[label]=(S.you[label]||0)+1;S.saved={label:label};toast("Saved: "+SAID[side],true);return show(r.data);}
if(r.data&&r.data.why==="full"){S.view=r.data;S.item=null;drawTop();return message("That is all for today","Thank you. This link works again tomorrow.");}
if(r.data&&r.data.items){toast(r.data.why==="paused"?"Not saved: this link is paused.":r.status===409?"Not saved: that one had been let go. Here is the next.":"Not saved.",false);return show(r.data);}
toast("Not saved: the bench could not be reached. Try again.",false);draw();});};
go(0);}
function undo(){if(S.busy||$("toast").hidden||$("undo").hidden)return;S.busy=true;$("toast").hidden=true;
api("/api/bench/undo",{queue:S.queue}).then(function(r){S.busy=false;if(r.status===404)return lost();
if(!r.data)return toast("Not undone: the bench could not be reached.",false);
if(r.data.undone&&S.saved&&S.you[S.saved.label])S.you[S.saved.label]--;S.saved=null;show(r.data);});}
function answer(what){var it=S.item;if(!it||S.busy||S.tab!=="judge")return;var c=it.card;
if(what==="back"){S.mode="ask";return draw();}
if(c.type==="moment"){if(S.mode==="ask"&&what==="no"){S.mode="mark";return draw();}
var got=what==="mark"?{answer:"no",mark:now()}:what==="lost"?{answer:"no"}:{answer:what};if(got.mark===null)return;
S.steps[S.step]=got;S.mode="ask";
if(S.step+1<c.steps.length){S.step++;cue(c.player.id,step().at);return draw();}
var sides=S.steps.map(function(x){return x.answer;});
return send({steps:S.steps},sides.indexOf("no")>=0?"no":sides.indexOf("unsure")>=0?"unsure":"yes");}
if(what==="no"&&c.better&&S.mode==="ask"){S.mode="better";return draw();}
if(what==="saveno"){var b=$("better")?$("better").value:"";return send(b?{answer:"no",better:b}:{answer:"no"},"no");}
if(S.mode==="ask")send({answer:what},what);}
function openNote(){S.note=true;draw();var n=$("note");if(n)n.focus();}

document.addEventListener("click",function(e){var t=e.target.closest?e.target.closest("[data-a],[data-do],#undo,[data-tab],[data-link],[data-ask],[data-pick],[data-filter],[data-goask],[data-dev]"):null;
if(!t){if(S.menu&&!(e.target.closest&&e.target.closest("#menu")))menu(false);return;}
if(t.id==="undo")return undo();if(t.dataset.a)return answer(t.dataset.a);
if(t.dataset.tab)return tab(t.dataset.tab);if(t.dataset.link)return linkAct(t.dataset.link,t.dataset.id,t.dataset.answer);
if(t.dataset.ask)return askOpen(t.dataset.ask);if(t.dataset.pick)return askPick(t.dataset.pick);
if(t.dataset.filter!==undefined)return filterTo(t.dataset.filter);if(t.dataset.goask)return goAsk(t.dataset.goask);
if(t.dataset.dev)return devAct(t.dataset.dev,t.dataset.id);
var d=t.dataset.do,st=step();if(d==="retry")return start();if(d==="devask")return devAsk();if(d==="devconfirm")return devConfirm();
if(d==="pkin")return pkIn();if(d==="codeopen")return codeOpen();if(d==="codesend")return codeSend();
if(d==="pkadd")return pkAdd();if(d==="pknot")return start();
if(d==="menu")return menu(!S.menu);if(d==="msgsend")return msgSend();
if(d==="adminretry")return S.tab==="devices"?devices({action:"list"}):admin(S.tab);
if(d==="older")return older();if(d==="allmsgs"){S.allmsgs=!S.allmsgs;return drawMsgs();}
if(d==="askback")return leave();if(d==="asksave")return askSave();if(d==="askretry")return asksList();
if(d==="forget"){if(!confirm("${FORGET_ASK}"))return;forget();return needs();}if(d==="note")return openNote();
if(d==="play"&&st)return play(st.at);if(d==="back")return nudge(-10);if(d==="fwd")return nudge(10);});
$("kind").addEventListener("change",function(){S.queue=this.value;start();});
document.addEventListener("keydown",function(e){
// The code's box: Enter signs in with it, and no key does anything else there.
if(e.target&&e.target.id==="codein"){if(e.key==="Enter"){e.preventDefault();codeSend();}return;}
// The menu open: Escape closes it, and no other key does anything else first.
if(S.menu&&e.key==="Escape"){e.preventDefault();menu(false);var mb=$("menubtn");if(mb.focus)mb.focus();return;}
// On her Your input tab no key judges anything: Escape is Back, from the note box too.
if(S.tab==="input"){if(e.key==="Escape"&&S.ask){e.preventDefault();leave();}return;}
if(e.target.matches&&e.target.matches("input,select,textarea")){if(e.key==="Escape"){if(S.mode==="better")answer("back");else if(S.note){S.note=false;draw();}}return;}
if(e.ctrlKey||e.metaKey||e.altKey||S.tab!=="judge"||!S.item)return;var k=e.key,st=step(),hit=true;
if(k==="ArrowRight")answer(S.mode==="mark"?"mark":S.mode==="better"?"saveno":"yes");
else if(k==="ArrowLeft")answer(S.mode==="mark"?"lost":S.mode==="better"?"back":"no");
else if(k==="ArrowDown"&&S.mode==="ask")answer("unsure");
else if(k==="Escape"&&S.mode!=="ask")answer("back");
else if(k==="z"||k==="Z")undo();
else if((k==="n"||k==="N")&&S.mode!=="mark")openNote();
else if(st&&k===" ")play(st.at);else if(st&&(k==="j"||k==="J"))nudge(-10);else if(st&&(k==="l"||k==="L"))nudge(10);
else hit=false;if(hit)e.preventDefault();});
// A SWIPE, on the card only and never on the player: across, far enough, and
// more across than down, so reading and scrolling never answers anything.
var sx=null,sy=null;
$("card").addEventListener("touchstart",function(e){if(S.mode!=="ask"||(e.target.closest&&e.target.closest("#player,input,select,button"))){sx=null;return;}
sx=e.touches[0].clientX;sy=e.touches[0].clientY;},{passive:true});
$("card").addEventListener("touchend",function(e){if(sx===null)return;var dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;sx=null;
if(Math.abs(dx)>SWIPE&&Math.abs(dx)>2*Math.abs(dy))answer(dx>0?"yes":"no");},{passive:true});
// The open page keeps what it holds: every two minutes, and when it is looked at again -- on the
// bench itself, so what her link holds is let go while she is on her dashboard's other tabs.
setInterval(function(){if(S.item&&S.tab==="judge"&&!document.hidden)api("/api/bench/hold",{});},HOLD_EVERY);
// And her list is read again when she comes back to it (an entry open aside, which the list
// would be drawn over), so a list loaded since, or an entry withdrawn, is the one she sees; the
// dashboard's other tabs too.
document.addEventListener("visibilitychange",function(){if(document.hidden)return;if(S.item&&S.tab==="judge")api("/api/bench/hold",{});
if(S.tab==="input"&&!S.ask&&S.view&&S.view.role==="owner")asksList();
if(ADMIN.indexOf(S.tab)>=0&&S.view&&S.view.role==="owner")admin(S.tab);
if(S.tab==="devices"&&S.view&&S.view.role==="owner")devices({action:"list"});
// Back on a page asking her to confirm this device: signed in since, from the email's link in
// another tab, it opens her dashboard.
if(S.signin==="device"&&!S.busy)start();});
// Another link opened in this tab changes only what follows "#", which loads nothing: read it afresh.
window.addEventListener("hashchange",function(){if(location.hash)location.reload();});

// ---- her dashboard: the tabs and the menu ------------------------------------------
// Six tabs (BAR) and the menu's four (MENU): Judging (the bench, as it was), Links, Devices and
// Activity.
function tab(t){if(BAR.concat(MENU).indexOf(t)<0)return;
// A contributor's page has no dashboard to go to, and never asks for one.
if(t!=="judge"&&!(S.view&&S.view.role==="owner"))return;menu(false);
var open=S.tab==="input"&&S.ask;if(open)askKeep();var was=S.tab;S.tab=t;if(t==="input")S.ask=null;if(open)histBack();
if(was!==t&&window.scrollTo)window.scrollTo(0,0);
if(t==="links")return links({action:"list"});
if(t==="devices"){draw();return devices({action:"list"});}
if(t==="input"){drawInput();draw();return asksList();}
// Judging asks the bench afresh: what her link held lapsed while she was elsewhere.
if(t==="judge"){draw();return was==="judge"?null:start();}
draw();return admin(t);}
function menu(open){S.menu=!!open&&!!(S.view&&S.view.role==="owner");$("menu").hidden=!S.menu;
$("menubtn").setAttribute("aria-expanded",S.menu?"true":"false");}
// What a tab of hers reads (functions/api/bench/admin.js), drawn as it comes; what it read last
// is drawn meanwhile. "Show older" adds the Activity log's next page to what is drawn.
function admin(what,before){var body={action:what};if(before)body.before=before;
return api("/api/bench/admin",body).then(function(r){if(r.status===404)return lost();
if(r.status!==200||!r.data){S.failed[what]=true;return drawPane(what);}S.failed[what]=false;
if(r.data.now){var n=Date.parse(r.data.now);if(!isNaN(n))S.skew=n-Date.now();}
if(what==="activity"&&before&&S.admin.activity){var A=S.admin.activity;A.rows=A.rows.concat(r.data.rows||[]);A.more=!!r.data.more;}
else S.admin[what]=r.data;
if(what==="home"&&S.view&&r.data.waiting!==undefined){S.view.asks=r.data.waiting;drawTop();}drawPane(what);});}
function older(){var A=S.admin.activity;if(A&&A.rows&&A.rows.length)admin("activity",A.rows[A.rows.length-1].id);}
function drawPane(what){var f={home:drawHome,updates:drawUpdates,roadmap:drawRoadmap,visitors:drawVisitors,site:drawSite,activity:drawActivity}[what];
if(f)f();}
function paneWait(what){return S.failed[what]?'<p class="lede">This cannot be read just now. Try again in a minute.</p>'+
'<p><button type="button" class="btn" data-do="adminretry">Try again</button></p>':'<p class="lede">Reading&hellip;</p>';}
// A row of a list of facts: its words, and its value (already drawn: escaped where it is text).
function row(label,v){return "<div><dt>"+esc(label)+"</dt><dd>"+v+"</dd></div>";}
function none(){return '<span class="none">${UNMEASURED}</span>';}
// A status as a word, and its colour only beside that word: amber for what waits or is
// watched, green for what is done, live or fixed; the rest plain.
var STATUS={planned:"Planned",designing:"Designing",building:"Building",testing:"Testing",waiting:"Waiting on you",live:"Live"};
var FLAG={road:{waiting:["amber","Waiting on you"],live:["ok","Live"]},
issue:{watching:["amber","Watching"],progress:["amber","Fix in progress"],fixed:["ok","Fixed"]},
trail:{progress:["amber","In progress"],done:["ok","Done"]}};
function flagOf(kind,s){var f=(FLAG[kind]||{})[s],w=f?f[1]:kind==="road"?STATUS[s]||s:s;
return '<span class="flag'+(f?" "+f[0]:"")+'">'+esc(w)+"</span>";}
function follows(f){return f?num(f.count)+(f.week?" ("+num(f.week)+" this week)":""):'<span class="none">Not readable here</span>';}
function goAsk(key){S.goto=key;tab("input");}

// ---- what the watch measured (workers/watch/; the design's D5) ----------------------------
// Each part says "not measured yet" until the watch has written one, never a number in its
// place. A look older than STALE is not what the site is doing now, and says so.
var STALE=20*60*1000,DAYMS=864e5;
function clockNow(){return Date.now()+S.skew;}
function isUp(s){return s>=200&&s<400;}
function secs(ms){if(ms==null||isNaN(ms))return "";return ms<1000?Math.round(ms)+" ms":(Math.round(ms/100)/10)+" s";}
function dayNo(d){var m=/^(\d{4})-(\d\d)-(\d\d)/.exec(d||"");return m?Math.round(Date.UTC(+m[1],+m[2]-1,+m[3])/DAYMS):NaN;}
function isoDay(n){return new Date(n*DAYMS).toISOString().slice(0,10);}
function dur(a,b){var s=(new Date(b)-new Date(a))/1000;if(!(s>=0))return "";var m=Math.round(s/60);
if(m<1)return "under a minute";return m<60?m+" min":Math.floor(m/60)+" h"+(m%60?" "+m%60+" min":"");}
function ownOf(o,k){return Object.prototype.hasOwnProperty.call(o,k)?o[k]:null;}
function flagIn(f,w){return '<span class="flag'+(f?" "+f:"")+'">'+esc(w)+"</span>";}
// Home's Up or down: the last look at the home page, how long it took and when.
function upDown(L){if(!L)return none();var t=new Date(L.at).getTime();
if(isNaN(t)||clockNow()-t>STALE)return flagIn("amber","No look since")+" <small>"+esc(when(L.at))+"</small>";
return (isUp(L.home_status)?flagIn("ok","Up")+" <small>"+esc(secs(L.home_ms)):flagIn("bad","Down")+" <small>"+
(L.home_status?"it answered "+esc(L.home_status):"no answer"))+", "+esc(ago(L.at))+"</small>";}
// The build published: since when the watch has seen it (or before the watch began), and its commit.
function published(P){if(!P)return none();return (P.since?esc(when(P.since)):"Before the watch began")+
(P.commit?" <small>"+esc(String(P.commit).slice(0,7))+"</small>":"");}
// A run of the nightly: its outcome in one word, its colour only beside that word.
var RAN={success:["ok","Succeeded"],failure:["bad","Failed"],timed_out:["bad","Timed out"],
startup_failure:["bad","Failed to start"],cancelled:["","Cancelled"],skipped:["","Skipped"],neutral:["","Neutral"],
stale:["","Stale"],in_progress:["amber","Running"],queued:["amber","Queued"],requested:["amber","Queued"],
pending:["amber","Queued"],waiting:["amber","Waiting for approval"],action_required:["amber","Needs action"]};
function ran(n){var k=n.conclusion||n.status,f=ownOf(RAN,k)||["",k||"Unknown"];return flagIn(f[0],f[1]);}
function lastNight(N){var n=N&&N.main;if(!n)return none();
return ran(n)+" <small>"+esc(when(n.started_at))+(n.status==="completed"?", "+esc(dur(n.started_at,n.updated_at)):"")+"</small>";}
// Visits a day: the 7 days' average, against the 7 before where all seven were counted.
function delta(V){if(!V.before)return "";var p=Math.round((V.avg-V.before)/V.before*100);
return (p>0?"Up "+p+"% on":p<0?"Down "+(-p)+"% on":"Level with")+" the 7 days before ("+num(V.before)+" a day)";}
function upTo(V){return (V.days<7?"over "+V.days+(V.days===1?" day":" days"):"7-day average")+" to "+day(V.through);}
// THE 90 DAYS' LINE: visits a day, the earlier days in the edge's grey, the last seven in pine,
// the last day a dot ringed in the tile's surface. A day not counted is a gap, never a nought.
// Each day is a column with its own title, lit under the pointer; and the days are a table too.
function spark(D,through){var L=(D||[]).filter(function(d){return d.visits!=null;});if(L.length<2)return "";
var W=300,H=56,P=5,last=dayNo(through),first=last-89,wk=last-6,max=1,all="",week="",hits="",prev=null,end=null;
L.forEach(function(d){if(d.visits>max)max=d.visits;});
function X(n){return P+(n-first)/89*(W-2*P);}function Y(v){return H-P-v/max*(H-2*P);}
L.forEach(function(d){var n=dayNo(d.day);if(!(n>=first&&n<=last))return;var x=X(n).toFixed(1),y=Y(d.visits).toFixed(1),
on=prev!==null&&n-prev===1;all+=(on?"L":"M")+x+" "+y;if(n>=wk)week+=(on&&prev>=wk?"L":"M")+x+" "+y;prev=n;end=[x,y];
hits+='<rect class="hit" x="'+(X(n)-W/180).toFixed(1)+'" y="0" width="'+(W/90).toFixed(1)+'" height="'+H+'"><title>'+
esc(day(d.day)+": "+num(d.visits)+" visits, "+num(d.views)+" page views")+"</title></rect>";});
return '<svg class="spark" viewBox="0 0 '+W+" "+H+'" role="img" aria-label="'+esc("Visits a day, the 90 days to "+day(through))+
'"><line class="base" x1="0" x2="'+W+'" y1="'+(H-P)+'" y2="'+(H-P)+'"/>'+hits+'<path class="all" d="'+all+'"/>'+
(week?'<path class="week" d="'+week+'"/>':"")+(end?'<circle class="end" cx="'+end[0]+'" cy="'+end[1]+'" r="4"/>':"")+"</svg>"+
'<p class="axis"><span>'+esc(day(isoDay(first)))+"</span><span>"+esc(day(through))+"</span></p>";}
function daysTable(D){var L=(D||[]).filter(function(d){return d.visits!=null;}).reverse();if(!L.length)return "";
return '<details class="tv"><summary>Each day</summary><table><thead><tr><th scope="col">Day</th><th scope="col">Visits</th>'+
'<th scope="col">Page views</th></tr></thead><tbody>'+L.map(function(d){return "<tr><td>"+esc(day(d.day))+"</td><td>"+
esc(num(d.visits))+"</td><td>"+esc(num(d.views))+"</td></tr>";}).join("")+"</tbody></table></details>";}
function visitsTile(W,F){var V=W&&W.visits,f=F?'<dl class="rows">'+row("People following bills",F)+"</dl>"+
'<p><button type="button" class="goask" data-tab="visitors">Every visitor number</button></p>':"";
if(!V)return '<h2>Visits a day</h2><p class="none">${UNMEASURED}</p><p class="small">The 7-day average and its 90-day line come from Cloudflare’s count of visits once the watch Worker runs.</p>'+f;
var d=delta(V);return '<h2>Visits a day</h2><p class="big">'+esc(num(V.avg))+"<small>"+esc(upTo(V))+"</small></p>"+
(d?'<p class="small delta">'+esc(d)+"</p>":"")+spark(W.days,V.through)+daysTable(W.days)+f;}
// UPTIME: the share of the watch's looks that found the home page up, floored, so that 100% is
// said only where every look found it up.
function pct(up,n){if(!n)return "";var p=Math.floor(up/n*10000)/100;return (p===100?"100":p.toFixed(2))+"%";}
function looks(x){return x&&x.looks?esc(pct(x.up,x.looks))+" <small>of "+esc(num(x.looks))+" looks</small>":none();}
function uptimeTile(U){if(!U)return '<h2>Uptime</h2><p class="none">${UNMEASURED}</p><p class="small">The last 30 and 90 days, from a check of the site every five minutes, once the watch Worker runs.</p>';
var began=U.first&&clockNow()-new Date(U.first).getTime()<90*DAYMS;
return '<h2>Uptime</h2><dl class="rows">'+row("Last 30 days",looks(U.d30))+row("Last 90 days",looks(U.d90))+
row("Last found down",U.down?esc(when(U.down.at))+" <small>"+(U.down.status?"it answered "+esc(U.down.status):"no answer")+
"</small>":"None")+"</dl>"+(began?'<p class="small">The watch began '+esc(when(U.first))+": the days before it are not counted.</p>":"");}
// THE HEALTH CHECKS: each one's state now in a word, its 90 days as a strip -- a track, and
// each down period a brick mark at least two pixels wide with its own title -- and in words.
var HC={up:["ok","Up"],down:["bad","Down"],grace:["amber","Late"],paused:["","Paused"],"new":["","New"],started:["","Running"]};
function hcFlag(s){var f=ownOf(HC,s)||["","Unknown"];return flagIn(f[0],f[1]);}
function period(P){P=P||[];if(!P.length)return "Not down in 90 days";var l=P[P.length-1];
if(!l[1])return "Down since "+when(l[0]);
return (P.length===1?"Down once in 90 days: ":"Down "+P.length+" times in 90 days; the last ")+when(l[0])+", for "+dur(l[0],l[1]);}
function strip(c,from,to){var a=new Date(from).getTime(),b=new Date(to).getTime(),W=900,span=b-a;if(!(span>0))return "";
var m=(c.down||[]).map(function(p){var s=Math.max(a,new Date(p[0]).getTime()),e=p[1]?Math.min(b,new Date(p[1]).getTime()):b;
if(isNaN(s)||isNaN(e)||e<s)return "";var x=(s-a)/span*W,w=Math.max(5,(e-s)/span*W);if(x+w>W)x=W-w;
return '<rect class="down" x="'+x.toFixed(1)+'" y="0" width="'+w.toFixed(1)+'" height="10"><title>'+
esc("Down "+when(p[0])+(p[1]?" to "+when(p[1]):", and still"))+"</title></rect>";}).join("");
return '<svg class="strip" viewBox="0 0 '+W+' 10" preserveAspectRatio="none" role="img" aria-label="'+esc(period(c.down))+
'"><rect class="track" x="0" y="0" width="'+W+'" height="10"/>'+m+"</svg>";}
function checksTile(K,from,to){if(!K)return '<h2>Health checks</h2><p class="none">${UNMEASURED}</p><p class="small">Each check’s state now and its down periods over 90 days, from Healthchecks, once the watch Worker runs.</p>';
return '<h2>Health checks</h2><ul class="hc">'+K.map(function(c){return '<li><div class="recrow"><b>'+esc(c.label)+"</b>"+
hcFlag(c.status)+"</div>"+strip(c,from,to)+'<p class="small">'+esc(period(c.down))+(c.last_ping?" &middot; last ping "+
esc(ago(c.last_ping)):"")+"</p></li>";}).join("")+'</ul><p class="small">Read from Healthchecks '+esc(ago(K[0].read_at))+
"; each strip runs from "+esc(zoneDay(from))+" to now.</p>";}
// THE NIGHTS: the last runs of the nightly on GitHub, newest first, and 30 days' outcomes.
function nightsTile(N){if(!N)return '<h2>Nights</h2><p class="none">${UNMEASURED}</p><p class="small">The nightly’s runs on GitHub, once the watch Worker reads them.</p>';
var c=N.d30||{},o=0;Object.keys(c).forEach(function(k){if(k!=="success"&&k!=="failure")o+=Number(c[k])||0;});
return '<h2>Nights</h2><ul class="nights">'+(N.last||[]).map(function(n){return "<li>"+ran(n)+'<span class="at">'+
esc(when(n.started_at))+(n.status==="completed"?", "+esc(dur(n.started_at,n.updated_at)):"")+"</span><span>"+esc(n.title)+
" <small>"+esc(n.branch)+"</small></span></li>";}).join("")+'</ul><p class="small">'+esc("In 30 days: "+num(c.success||0)+
" succeeded, "+num(c.failure||0)+" failed"+(o?", "+num(o)+" other":"")+".")+"</p>";}
// How many follow bills, against 30 days before.
function trend(T){if(!T)return none();var d=T.now-T.then;
return esc((d>0?"Up "+num(d):d<0?"Down "+num(-d):"Level")+" since "+day(T.since));}
function numbersTile(X){return '<h2>Numbers</h2><dl class="rows">'+
row("Reader reports",reportsIn(X.reports))+row("Files deployed, of the 100,000 allowed",none())+"</dl>";}
// VISITORS' NUMBERS: the 7 days' averages, the busiest of the 90 days, and who follows bills.
function visitorsTile(X){var W=X.watch,V=W&&W.visits,by=V?" <small>"+esc(upTo(V))+"</small>":"",top=null;
((W&&W.days)||[]).forEach(function(d){if(d.visits!=null&&(!top||d.visits>top.visits))top=d;});
return '<h2>In numbers</h2><dl class="rows">'+row("Visits a day",V?esc(num(V.avg))+by:none())+
row("Page views a day",V?esc(num(V.views))+by:none())+
row("Pages viewed a visit",V&&V.avg?esc((V.views/V.avg).toFixed(1))+by:none())+
row("Busiest day in 90",top?esc(day(top.day))+" <small>"+esc(num(top.visits)+" visits")+"</small>":none())+
row("People following bills",follows(X.followers))+row("Change in 30 days",trend(W&&W.follow30))+"</dl>";}
// BY WEEK: the counted days in sevens, back from the last one counted, so that the first row is the
// 7 days the average is of. A week with a day not counted says how many are; one with none is left out.
var WEEKS=12;
function weeksTile(W){var D=((W&&W.days)||[]).filter(function(d){return d.visits!=null;}),V=W&&W.visits;
if(!V||!D.length)return '<h2>By week</h2><p class="none">${UNMEASURED}</p>';
var last=dayNo(V.through),by={};D.forEach(function(d){var k=Math.floor((last-dayNo(d.day))/7);if(!(k>=0&&k<WEEKS))return;
var w=by[k]=by[k]||{n:0,visits:0,views:0};w.n++;w.visits+=d.visits;w.views+=d.views||0;});
return '<h2>By week</h2><div class="tv"><table><thead><tr><th scope="col">7 days to</th><th scope="col">Visits</th>'+
'<th scope="col">Page views</th></tr></thead><tbody>'+Object.keys(by).map(Number).sort(function(a,b){return a-b;}).map(function(k){
var w=by[k];return "<tr><td>"+esc(day(isoDay(last-7*k)))+(w.n<7?" <small>"+esc(w.n+" of 7 days counted")+"</small>":"")+"</td><td>"+
esc(num(w.visits))+"</td><td>"+esc(num(w.views))+"</td></tr>";}).join("")+"</tbody></table></div>";}
// READERS: where they came from, and the pages and bills most viewed, the last 7 and 30 days
// counted. Totals alone, as the watch keeps them.
function readsTable(title,first,L,link){return '<div class="tv"><h3>'+esc(title)+"</h3>"+(L&&L.length?
'<table><thead><tr><th scope="col">'+esc(first)+'</th><th scope="col">7 days</th><th scope="col">30 days</th></tr></thead><tbody>'+
L.map(function(r){var p=link?r.path||r.name:"",t=r.name==="/"?"Home page":r.name;
return "<tr><td>"+(p?'<a href="'+esc("https://graniterecord.org"+p)+'" target="_blank" rel="noopener noreferrer">'+esc(t)+"</a>":esc(t))+
"</td><td>"+esc(num(r.n7))+"</td><td>"+esc(num(r.n30))+"</td></tr>";}).join("")+"</tbody></table>":
'<p class="none">None counted yet</p>')+"</div>";}
function readsTile(R){if(!R)return '<h2>Readers</h2><p class="none">${UNMEASURED}</p><p class="small">Where readers come from, and the pages and bills most viewed, once the watch Worker counts them each morning.</p>';
return '<h2>Readers</h2><p class="small">'+esc("Totals to "+day(R.through)+(R.days<30?", from "+R.days+(R.days===1?" day":" days")+" counted so far":"")+
". Nobody is followed from one page to the next.")+"</p>"+'<div class="reads">'+readsTable("Where visits came from","Source",R.sources,false)+
readsTable("Most-viewed pages","Page",R.pages,true)+readsTable("Most-viewed bills","Bill",R.bills,true)+"</div>";}
// THE WATCH ITSELF: its last look, and when each of its reads last ran, or why it did not.
var TASKS=[["checks","Health checks, hourly"],["nights","Nights, hourly"],["visits","Visits, each morning"],["reads","Sources and pages, each morning"],
["followers","Followers, daily"],["prune","Old rows cleared, daily"]];
function taskWords(s){s=String(s||"");var m=/^flips-unread (\d+)$/.exec(s),h=/^http-(\d+)$/.exec(s);
return s==="no-key"?"its key is not set":s==="no-token"?"its token is not set":
s==="key-not-read-only"?"the key can change checks: it needs a read-only one":
m?m[1]+(m[1]==="1"?" check’s history":" checks’ history")+" not read":s==="query-refused"?"Cloudflare refused the query":
s==="bad-id"?"an account or site id is not one":s==="unreadable"?"its answer could not be read":
s==="http-0"?"no answer":h?"refused ("+h[1]+")":"it failed";}
function watchTile(W){if(!W||!(W.tasks||W.look))return '<h2>The watch</h2><p class="none">Not running yet</p><p class="small">The watch Worker looks at the site every five minutes once it is deployed; its README lists what it needs.</p>';
var T=W.tasks||{};return '<h2>The watch</h2><dl class="rows">'+row("Last look",W.look?esc(ago(W.look.at)):none())+
TASKS.map(function(t){var x=ownOf(T,t[0]);return row(t[1],!x?'<span class="none">Not yet</span>':x.ok?esc(ago(x.at)):
flagIn("amber","Not read")+" <small>"+esc(taskWords(x.said))+(x.ok_at?"; last read "+esc(ago(x.ok_at)):"")+"</small>");}).join("")+"</dl>";}

// HOME: one screen. What nothing measures yet says so.
function drawHome(){var H=S.admin.home,b=$("homebody");if(!H){b.innerHTML=paneWait("home");return;}
var cl=H.claude,top=H.top||[],iss=H.issues||[],rel=H.release,wr=H.waiting_release,W=H.watch||null,h="";
h+='<section class="tile"><h2>The site</h2><dl class="rows">'+row("Up or down",upDown(W&&W.look))+
row("Last published",published(W&&W.published))+row("Bills last refreshed",none())+row("Last night",lastNight(W&&W.nights))+
row("Next night starts",esc(when(H.night)))+row("Reader reports",reportsIn(H.reports))+"</dl>"+'<p class="small">'+(W&&W.look?
"Up or down and the last publish come from the watch’s look at the site every five minutes; the bills’ refresh is not measured yet.":
"Up or down, the last publish and the bills’ refresh come from a check of the site every five minutes, which is not running yet.")+
"</p></section>";
h+='<section class="tile"><h2>Needs you</h2>'+(H.waiting===null||H.waiting===undefined?'<p class="none">Your list is not loaded yet.</p>':
'<p class="big">'+num(H.waiting)+"<small>waiting</small></p>"+(top.length?'<ol class="tops">'+top.map(function(x){
return '<li><button type="button" data-goask="'+esc(x.key)+'">'+esc(x.title)+"</button></li>";}).join("")+"</ol>":""))+"</section>";
h+='<section class="tile"><h2>Claude</h2>'+(!cl?'<p class="none">Nothing is read through the dashboard yet: its tables are not loaded.</p>':
'<dl class="rows">'+row("Last read your input",cl.read_at?esc(when(cl.read_at))+" ("+esc(ago(cl.read_at))+")":'<span class="none">Not yet</span>')+
row("Last looked for it",cl.checked_at?esc(ago(cl.checked_at)):'<span class="none">Not yet</span>')+
row("Your items in progress",num(cl.progress))+row("Done",num(cl.done)+(cl.done_week?" ("+num(cl.done_week)+" this week)":""))+"</dl>"+
(cl.key==="active"?"":'<p class="small">'+(cl.key==="paused"?"Claude’s key is paused: nothing is read until you resume it on Links.":
cl.key==="off"?"Claude’s key is turned off: nothing is read until a new one is made.":
"Claude has no key yet: a read is recorded here once one is made.")+"</p>"))+"</section>";
h+='<section class="tile">'+visitsTile(W,follows(H.followers))+"</section>";
h+='<section class="tile"><h2>Open issues</h2>'+(iss.length?'<ul class="lines">'+iss.map(function(x){
return "<li>"+esc(x.title)+" "+flagOf("issue",x.status)+"</li>";}).join("")+"</ul>":'<p class="none">None recorded</p>')+
'<p><button type="button" class="goask" data-tab="site">The site’s issues</button></p></section>';
h+='<section class="tile"><h2>Latest update</h2>'+(rel?"<p>"+esc(rel.title)+'</p><p class="small">'+esc(when(rel.live_at))+"</p>":
'<p class="none">None recorded yet</p>')+(wr?'<p class="small"><span class="flag amber">Waiting for your word</span> '+esc(wr.title)+"</p>":"")+
'<p><button type="button" class="goask" data-tab="updates">Every update</button></p></section>';
b.innerHTML=h;}

// UPDATES: each release, a batch waiting for her word first, with its preview.
function lines(label,L){if(!Array.isArray(L)||!L.length)return "";return (label?'<p class="label">'+esc(label)+"</p>":"")+
'<ul class="lines">'+L.map(function(s){return "<li>"+esc(s)+"</li>";}).join("")+"</ul>";}
function drawUpdates(){var U=S.admin.updates,b=$("updatesbody");if(!U){b.innerHTML=paneWait("updates");return;}
var R=U.releases||[];if(!R.length){b.innerHTML='<p class="prose">No updates are recorded here yet.</p>';return;}
b.innerHTML=R.map(function(x){var wait=x.state==="waiting",P=Array.isArray(x.pages)?x.pages:[];
return '<article class="rec'+(wait?" waiting":"")+'"><p class="when">'+(wait?'<span class="flag amber">Waiting for your word</span>':
esc(when(x.live_at)))+"</p><h2>"+esc(x.title)+"</h2>"+(wait&&linkOk(x.preview)?'<ul class="where"><li><a href="'+esc(x.preview)+
'" target="_blank" rel="noopener noreferrer">The preview</a></li></ul>':"")+lines("For readers",x.readers)+
(P.length?'<p class="label">Pages to compare</p><ul class="where">'+P.map(function(g){g=g||{};
return "<li>"+(linkOk(g.url)?'<a href="'+esc(g.url)+'" target="_blank" rel="noopener noreferrer">'+esc(g.label)+"</a>":
'<span class="plain">'+esc(g.label)+"</span>")+"</li>";}).join("")+"</ul>":"")+
(Array.isArray(x.behind)&&x.behind.length?"<details><summary>Behind the scenes</summary>"+lines("",x.behind)+"</details>":"")+
(x.note?'<p class="small">'+esc(x.note)+"</p>":"")+"</article>";}).join("");}

// ROADMAP: Now, Next, Later, and ideas parked at the foot; an aim that slipped says so and why.
var LANES=[["now","Now"],["next","Next"],["later","Later"],["parked","Ideas parked"]];
function drawRoadmap(){var M=S.admin.roadmap,b=$("roadmapbody");if(!M){b.innerHTML=paneWait("roadmap");return;}
var I=M.items||[],K=M.asks||{};if(!I.length){b.innerHTML='<p class="prose">No roadmap items are recorded here yet.</p>';return;}
b.innerHTML=LANES.map(function(L){var mine=I.filter(function(x){return x.lane===L[0];});if(!mine.length)return "";
return '<section class="lane"><h2>'+esc(L[1])+"</h2><ul>"+mine.map(function(x){var on=Array.isArray(x.waits_on)?x.waits_on:[];
return '<li class="rec"><div class="recrow"><h3>'+esc(x.title)+"</h3>"+flagOf("road",x.status)+"</div>"+
(x.aim?'<p class="small">Aim: '+esc(monthName(x.aim))+"</p>":"")+
(x.was_aim?'<p class="small"><span class="flag amber">Slipped</span> from '+esc(monthName(x.was_aim))+": "+esc(x.slip_why)+"</p>":"")+
(on.length?'<p class="small">Waits on: '+on.map(function(key){var q=K[key];
return q&&q.open?'<button type="button" class="goask" data-goask="'+esc(key)+'">'+esc(q.title)+"</button>"+(q.answered?" (answered)":""):
esc(q?q.title:key)+(q?" (withdrawn)":"");}).join(", ")+"</p>":"")+
(x.note?'<p class="small">'+esc(x.note)+"</p>":"")+"</li>";}).join("")+"</ul></section>";}).join("");}

// SITE: uptime, the health checks and the nights, as the watch measured them; the numbers; the
// watch's own reads; and every issue.
function issueHtml(x){var fixed=x.status==="fixed",C=Array.isArray(x.checks)?x.checks:[];
return '<article class="rec"><div class="recrow"><h3>'+esc(x.title)+"</h3>"+flagOf("issue",x.status)+"</div>"+
'<p class="small">'+esc(when(x.began_at))+(x.ended_at?" to "+esc(when(x.ended_at)):"")+"</p><dl>"+
(x.saw?"<dt>What readers saw</dt><dd>"+esc(x.saw)+"</dd>":"")+(x.why?"<dt>Why</dt><dd>"+esc(x.why)+"</dd>":"")+
(x.back?"<dt>"+(fixed?"How it came back":"How it is coming back")+"</dt><dd>"+esc(x.back)+"</dd>":"")+
(x.check_added?"<dt>The check added so it cannot happen again</dt><dd>"+esc(x.check_added)+"</dd>":"")+"</dl>"+
(C.length?'<p class="small">Explains the down periods of: '+C.map(function(s){return esc(s);}).join(", ")+"</p>":"")+"</article>";}
// READERS' REPORTS, as they were sent: what is wrong by the report box's own list, the page, and
// the reader's words, which are text and never a link. Then what they have been about, most
// first, counted by month: the count that stays when a report is deleted.
var WRONG={date:"A date",status:"The status",sponsor:"A sponsor",vote:"A vote or its count",hearing:"A hearing, its day or its time",
committee:"A committee",text:"The bill text or an amendment",link:"A link",chapter:"The chapter of law",veto:"A veto message",topic:"The topic",
fiscal:"The fiscal note",other:"Something else",translation:"A translation"},KINDS={bill:"Bills",member:"Legislators",committee:"Committees",
session:"Session days",study:"Study committees",translation:"Pages in Spanish",town:"Towns",request:"Bill requests"};
function reportsIn(R){return R&&R.n?num(R.n.d7)+" this week, "+num(R.n.d30)+" in 30 days":none();}
function pageOf(x){var m=/^bill:(\d{4})\/([A-Z]+)(\d+)$/.exec(x.record||"");return m?m[2]+" "+m[3]+" ("+m[1]+")":x.url||x.record;}
function tally(title,first,L,names){return '<div class="tv"><h3>'+esc(title)+'</h3><table><thead><tr><th scope="col">'+esc(first)+
'</th><th scope="col">This month</th><th scope="col">Last month</th><th scope="col">In all</th></tr></thead><tbody>'+L.map(function(x){
return "<tr><td>"+esc(names[x.k]||x.k)+"</td><td>"+num(x.now)+"</td><td>"+num(x.last)+"</td><td>"+num(x.total)+"</td></tr>";}).join("")+
"</tbody></table></div>";}
function subjects(B){if(!B)return "";var m=/^(\d{4})-(\d\d)$/.exec(B.since||"");
return '<p class="label">By subject</p>'+(m?'<p class="small">Counted since '+esc(MONTHS[+m[2]-1]+" "+m[1])+
". These counts stay when a report is deleted, and hold no page and none of the words.</p>"+'<div class="reads">'+
tally("What was wrong","Subject",B.fields||[],WRONG)+tally("Where","Page",B.kinds||[],KINDS)+"</div>":
'<p class="none">Counting begins with the next report</p>');}
function reportsTile(R){if(!R)return "<h2>Reader reports</h2>"+'<p class="none">Not readable here</p>';
var L=R.rows||[],n=R.n;return "<h2>Reader reports</h2>"+'<p class="small">What readers sent with the Report a problem button, in their words and not checked. '+
"Each is deleted after a week, as the About page promises. "+(n.first?num(n.total)+" since "+esc(day(n.first))+", tests included: "+num(n.d7)+
" in the last 7 days, "+num(n.d30)+" in 30.":"None has been counted yet.")+"</p>"+(L.length?L.map(function(x){
return '<article class="rec"><div class="recrow"><h3>'+(/^\/[A-Za-z0-9\/-]+$/.test(x.url||"")?'<a href="'+esc(x.url)+
'" target="_blank" rel="noopener noreferrer">'+esc(pageOf(x))+"</a>":esc(pageOf(x)))+"</h3>"+'<span class="flag">'+esc(WRONG[x.field]||x.field)+
"</span></div>"+'<p class="small">'+esc(when(x.at))+(x.tab?", from the "+esc(x.tab)+" tab":"")+"</p>"+'<p class="rwords">'+esc(x.note)+"</p>"+
(x.hidden?'<p class="small">Characters that do not show were taken out of it.</p>':"")+"</article>";}).join(""):
'<p class="none">None waiting</p>')+subjects(R.by);}
// VISITORS: how many come, by day and by week, where from, and what they read. Totals alone.
function drawVisitors(){var X=S.admin.visitors,b=$("visitorsbody");if(!X){b.innerHTML=paneWait("visitors");return;}
var W=X.watch||null;b.innerHTML='<section class="tile wide">'+visitsTile(W)+"</section>"+'<section class="tile">'+visitorsTile(X)+"</section>"+
'<section class="tile two">'+weeksTile(W)+"</section>"+'<section class="tile wide">'+readsTile(W&&W.reads)+"</section>";}
function drawSite(){var X=S.admin.site,b=$("sitebody");if(!X){b.innerHTML=paneWait("site");return;}
var I=X.issues||[],W=X.watch||null;
b.innerHTML='<section class="tile">'+uptimeTile(W&&W.uptime)+"</section>"+
'<section class="tile">'+checksTile(W&&W.checks,W&&W.from,W&&W.to)+"</section>"+
'<section class="tile">'+nightsTile(W&&W.nights&&W.nights.last?W.nights:null)+"</section>"+
'<section class="tile">'+numbersTile(X)+"</section>"+'<section class="tile">'+watchTile(W)+"</section>"+
'<section class="tile wide">'+reportsTile(X.reports)+"</section>"+
'<section class="tile wide"><h2>Issues</h2>'+(I.length?I.map(issueHtml).join(""):'<p class="none">None recorded yet</p>')+"</section>";}

// ACTIVITY: every change, hers and Claude's, newest first: what and which, never the words.
var DID={answer:"answered",message:"sent a message","link.make":"made a link","link.pause":"paused the link of",
"link.resume":"resumed the link of","link.off":"turned off the link of","link.takeback":"took back answers of",
"link.takeone":"took back an answer of","key.pause":"paused Claude’s key","key.resume":"resumed Claude’s key",
"key.off":"turned off Claude’s key","key.made":"made a new key",read:"read your input","put.release":"wrote the update",
"put.roadmap":"wrote the roadmap item","put.issue":"wrote the issue","prune.release":"took down the update",
"prune.roadmap":"took down the roadmap item","prune.issue":"took down the issue",
// Her devices: which one by its browser and system (admin.js deviceLabels), never an address.
"device.ask":"asked for a sign-in link for","device.in":"signed in","device.out":"signed out",
"device.outall":"signed out every device",
// Since 6 December 2026: a device signed in by a passkey or by a code (the way said after its
// name, VIA), a code made, and a passkey added or removed, named by where it was added.
"device.passkey":"signed in","device.code":"signed in","code.make":"made a sign-in code",
"passkey.add":"added a passkey on","passkey.remove":"removed the passkey added on"};
var VIA={"device.passkey":" with a passkey","device.code":" with a code"};
function drawActivity(){var A=S.admin.activity,b=$("activitybody");if(!A){b.innerHTML=paneWait("activity");return;}
if(A.ready===false){b.innerHTML='<p class="prose">The log begins once the dashboard’s tables are loaded.</p>';return;}
var R=A.rows||[];if(!R.length){b.innerHTML='<p class="prose">Nothing yet.</p>';return;}
b.innerHTML='<ul class="acts2">'+R.map(function(x){var w=String(x.what||""),ref=String(x.ref||""),
did=w==="reply"?(ref.indexOf("answer")===0?"replied to your answer":"replied to your message"):DID[w]||w,
name=x.label||(/^(link|key|put|prune)\./.test(w)?ref:""),
more=(w==="read"&&x.n?" ("+num(x.n)+(x.n===1?" item)":" items)"):(w==="link.takeback"||w==="device.outall")&&x.n?" ("+num(x.n)+")":"")+
(ownOf(VIA,w)||"");
return '<li><span class="at">'+esc(when(x.at))+"</span><span><b>"+(x.actor==="manager"?"Claude":"You")+"</b> "+esc(did)+
(name?" &ldquo;"+esc(name)+"&rdquo;":"")+more+"</span></li>";}).join("")+"</ul>"+
(A.more?'<p><button type="button" class="btn" data-do="older">Show older</button></p>':"");}

// ---- the owner's Links tab ---------------------------------------------------------
function links(body){return api("/api/bench/links",body).then(function(r){if(r.status===404){lost();return r;}
if(!r.data){$("linksbody").innerHTML='<p class="lede">The links cannot be read just now. Try again in a minute.</p>';draw();return r;}
if(r.data.links)S.links=r.data.links;if(r.data.keys)S.keys=r.data.keys;if(r.data.made)S.made=r.data.made;
if(r.data.answers)S.open[body.id]=r.data.answers;drawLinks();draw();return r;});}
function queueName(q){var v=((S.view&&S.view.queues)||[]).filter(function(x){return x.queue===q;})[0];return v?v.label:q;}
// Claude's key: its state and days, and her switch. Never the key, which nothing here holds.
function keysHtml(){var K=S.keys||[];
return '<section class="box" aria-labelledby="keystitle"><p class="label" id="keystitle">Claude’s key</p>'+(K.length?K.map(function(y){
var st=String(y.state||"");return '<div class="keyrow"><div class="who"><b>Key '+esc(y.id)+'</b><span class="state '+esc(st)+'">'+
esc({active:"Active",paused:"Paused",off:"Off"}[st]||st)+"</span></div>"+'<p class="meta">Made '+esc(day(y.made_on))+
(y.checked_at?" &middot; last looked for your input "+esc(when(y.checked_at)):"")+"</p>"+(st==="off"?"":
'<div class="acts"><button class="btn" type="button" data-link="'+(st==="paused"?"keyresume":"keypause")+'" data-id="'+esc(y.id)+'">'+
(st==="paused"?"Resume":"Pause")+'</button><button class="btn warn" type="button" data-link="keyoff" data-id="'+esc(y.id)+
'">Turn off</button></div>')+"</div>";}).join("")+
'<p class="small">With it Claude reads your answers and messages, and writes the updates, the roadmap and the issues you see here. '+
"It cannot answer an entry, make or change a link, send an email or approve anything. Paused, it reads nothing until you "+
"resume it; turned off, it is off for good.</p>":'<p class="small">Claude has no key yet. One is made on the laptop, and only its '+
"fingerprint is kept here.</p>")+"</section>";}
function drawLinks(){var L=S.links||[],h=keysHtml(),qs=(S.view&&S.view.queues)||[],waiting=0,first="";
h+='<section class="box new" aria-label="A new link"><p class="label">A new link</p>'+
'<input type="text" id="newname" maxlength="60" placeholder="A name only you will see, such as Sam" aria-label="Name">'+
'<div class="checks" role="group" aria-label="What this link may judge">'+qs.map(function(q){
return '<label><input type="checkbox" name="newq" value="'+esc(q.queue)+'" checked> '+esc(q.label)+"</label>";}).join("")+"</div>"+
'<div><button class="btn primary" type="button" data-link="make">Make the link</button></div></section>';
if(S.made){var url=location.origin+"/bench#"+S.made.token;
h+='<section class="box made" aria-label="The new link"><p><b>Text this to '+esc(S.made.name||"them")+".</b> It is shown once; this page keeps only a fingerprint of it.</p>"+
'<p class="url">'+esc(url)+'</p><div class="acts">'+(navigator.share?'<button class="btn primary" type="button" data-link="share">Share&hellip;</button>':"")+
'<button class="btn" type="button" data-link="copy">Copy</button></div></section>';}
L.forEach(function(l){var own=l.role==="owner",list=S.open[l.id];if(!own){waiting+=l.unmerged;if(l.unmerged&&!first)first=l.name;}
var st=own?'<span class="state owner">Your link</span>':'<span class="state '+esc(l.state)+'">'+esc({active:"Active",paused:"Paused",off:"Off"}[l.state]||l.state)+"</span>";
h+='<section class="box link" aria-label="'+esc(own?"You":l.name)+'"><div class="who"><b>'+esc(own?"You":l.name)+"</b>"+st+"</div>"+
'<p class="meta">'+(own?"Every kind &middot; your answers are final and are never asked again":esc(l.queues.map(queueName).join(", "))+
" &middot; made "+esc(day(l.made_on))+(l.last_on?" &middot; last used "+esc(day(l.last_on)):""))+"</p>"+
'<div class="nums"><div><b>'+num(l.answers)+"</b><span>answers</span></div><div><b>"+num(l.unmerged)+"</b><span>not merged yet</span></div>"+
"<div><b>"+(own||!l.asked?"&mdash;":num(l.agree)+" of "+num(l.asked))+"</b><span>"+(own?"the measure the others are held to":"agree with yours")+"</span></div></div>";
if(list){h+='<ul class="said">'+(list.length?list.map(function(a){var f=a.fields||{},bits=[];
if(f.better_topic)bits.push("Better topic: "+esc(f.better_topic));if(f.observed_start)bits.push("Start marked "+esc(f.observed_start));
if(f.observed_end)bits.push("End marked "+esc(f.observed_end));if(a.note)bits.push("&ldquo;"+esc(a.note)+"&rdquo;");if(a.state==="merged")bits.push("merged");
return '<li><span class="what">'+esc(a.head)+(a.what?" &middot; "+esc(a.what):"")+'</span><span class="v '+esc(a.side)+'">'+esc(SAID[a.side]||a.side)+"</span>"+
'<span class="how">'+(bits.join(" &middot; ")||"&nbsp;")+"</span>"+(a.state==="kept"&&!a.calib&&!own?'<button class="one" type="button" data-link="takeone" data-id="'+esc(l.id)+'" data-answer="'+esc(a.id)+'">Take back</button>':"")+"</li>";}).join(""):"<li>No answers yet.</li>")+"</ul>";}
h+='<div class="acts"><button class="btn" type="button" data-link="see" data-id="'+esc(l.id)+'">'+(list?"Hide answers":"See answers")+"</button>";
if(!own&&l.state!=="off"){h+='<button class="btn" type="button" data-link="'+(l.state==="paused"?"resume":"pause")+'" data-id="'+esc(l.id)+'">'+(l.state==="paused"?"Resume":"Pause")+"</button>";
if(l.unmerged)h+='<button class="btn warn" type="button" data-link="takeback" data-id="'+esc(l.id)+'">Take back the '+num(l.unmerged)+"</button>";
h+='<button class="btn warn" type="button" data-link="off" data-id="'+esc(l.id)+'">Turn off</button>';}
h+="</div></section>";});
var who=/\s/.test(first)?'"'+first+'"':first||"sam";
h+='<p class="merge"><b>'+num(waiting)+" answer"+(waiting===1?" waits":"s wait")+" for your merge.</b> On the laptop, at the <code>cmd</code> prompt, to look first and then approve:"+
"<code>python3 src/checks/bench_pull.py</code><code>python3 src/checks/bench_pull.py --approve "+esc(who)+"</code></p>";
$("linksbody").innerHTML=h;}
function linkAct(what,id,answerId){var l=(S.links||[]).filter(function(x){return x.id===id;})[0];
if(what==="make"){var name=$("newname").value.trim(),qs=[].slice.call(document.querySelectorAll("input[name=newq]:checked")).map(function(x){return x.value;});
if(!name||!qs.length)return $("newname").focus();return links({action:"make",name:name,queues:qs}).then(function(r){if(r&&r.data&&r.data.made){S.made.name=name;drawLinks();}});}
if(what==="copy"&&S.made){if(navigator.clipboard)navigator.clipboard.writeText(location.origin+"/bench#"+S.made.token);return;}
if(what==="share"&&S.made&&navigator.share){navigator.share({title:"Granite Record Bench",url:location.origin+"/bench#"+S.made.token}).catch(function(){});return;}
if(what==="see"){if(S.open[id]){delete S.open[id];return drawLinks();}return links({action:"answers",id:id});}
if(what==="takeback"&&l&&!confirm("Take back "+l.name+"’s "+l.unmerged+" answers not merged yet? Their items are asked again."))return;
if(what==="off"&&l&&!confirm("Turn off "+l.name+"’s link? It stops working for good; its answers stay for your merge."))return;
if(what==="keyoff"&&!confirm("Turn off Claude’s key? It stops working for good; a new one is made on the laptop."))return;
if(what==="takeone"){delete S.open[id];return links({action:"takeone",id:id,answer:Number(answerId)}).then(function(){return links({action:"answers",id:id});});}
S.made=null;links({action:what,id:id});}

// ---- her Devices (the menu) ------------------------------------------------------------
// The devices her dashboard is signed in on (workers/bench/device.js): each by its browser's and
// system's family, when it signed in and was last used, and Sign out; then Sign in another device,
// which makes a code; then her passkeys (workers/bench/passkey.js), each with Remove, and Add a
// passkey; Sign out everywhere at the foot. No address is kept, and none is drawn. This device
// signed out draws the sign-in at once.
function devices(body){if(!S.devs&&body.action==="list")$("devicesbody").innerHTML=paneWait("devices");
return api("/api/bench/device",body).then(function(r){if(r.status===404)return lost();
if(r.status===200&&r.data&&r.data.self){S.devsaid="";return signIn("device");}
var d=r.data||{};if(Array.isArray(d.devices)||Array.isArray(d.passkeys)){if(Array.isArray(d.devices))S.devs=d.devices;
if(d.passkeys!==undefined)S.pks=d.passkeys;S.failed.devices=false;}else S.failed.devices=true;
if(S.tab==="devices")drawDevices();});}
function drawDevices(){var D=S.devs,b=$("devicesbody");if(!D){b.innerHTML=paneWait("devices");return;}
b.innerHTML=(D.length?D.map(function(v){return '<article class="rec"><div class="recrow"><h3>'+esc(v.label)+"</h3>"+
(v.this?'<span class="flag">This device</span>':"")+'</div><p class="small">Signed in '+esc(when(v.signed_in_at))+
" &middot; last used "+esc(ago(v.last_at))+" &middot; signed in until "+esc(when(v.expires_at))+"</p>"+
'<div class="acts"><button class="btn warn" type="button" data-dev="out" data-id="'+esc(v.id)+'">Sign out</button></div></article>';}).join(""):
'<p class="prose">No device is signed in.</p>')+codeHtml()+pkHtml()+
(D.length?'<p><button class="btn warn" type="button" data-dev="outall">Sign out everywhere</button></p>':"")+
(S.failed.devices?'<p class="askmsg" role="status">Not changed: the bench could not be reached. Try again.</p>':"");}
// SIGN IN ANOTHER DEVICE: a code made here (device.js makeCode), shown once, as two fours, with the
// time it has left, and Done, which only stops showing it.
function codeHtml(){var c=S.code;return '<section class="sub" aria-labelledby="codetitle"><h2 id="codetitle">Sign in another device</h2>'+
(c?'<p class="code">'+esc(c.code.slice(0,4)+" "+c.code.slice(4))+'</p><p class="small" id="codeleft">'+esc(codeLeft(c))+"</p>"+
'<p><button class="btn" type="button" data-dev="codedone">Done</button></p>':'<p class="small">${CODE_LEDE}</p>'+
'<p><button class="btn" type="button" data-dev="code">Sign in another device</button></p>')+
'<p class="small" id="codesay" role="status"></p></section>';}
function codeLeft(c){var s=Math.max(0,Math.ceil((c.until-Date.now())/1000));
return s?"Type it on the other device within "+Math.floor(s/60)+":"+(s%60<10?"0":"")+s%60+". It works once.":
"This code has run out. Make another if you need one.";}
// The code's time left, each second, while Devices shows it.
setInterval(function(){var c=S.code,e=$("codeleft");if(c&&S.tab==="devices"&&e)e.textContent=codeLeft(c);},1000);
function codeMake(){if(S.busy)return;S.busy=true;say("codesay","Making a code…");
api("/api/bench/device",{action:"code"}).then(function(r){S.busy=false;if(r.status===404)return lost();var d=r.data||{};
if(r.status===200&&/^\d{8}$/.test(String(d.code||""))){var span=Date.parse(d.expires)-Date.parse(d.now);
S.code={code:String(d.code),until:Date.now()+(span>0?span:600000)};return drawDevices();}
say("codesay",r.status===429?"Not made: "+(d.why==="day"?"twenty codes have been made in the last day.":
"five codes have been made in the last hour.")+(d.next?" Make another after "+when(d.next)+".":""):
d.why==="unready"?"Not made: codes are not ready yet, since the bench’s tables for them are not loaded.":
"Not made: the bench could not be reached. Try again.");});}
// HER PASSKEYS: each by the browser and system it was added on, when it was added and last used,
// and Remove; Add a passkey where this browser can make one. None drawn until the bench has said.
function pkHtml(){var P=S.pks;if(P===false)return "";
return '<section class="sub" aria-labelledby="pktitle"><h2 id="pktitle">Passkeys</h2>'+(Array.isArray(P)?
'<p class="small">${PASSKEYS_LEDE}</p>'+P.map(function(k){return '<article class="rec"><div class="recrow"><h3>'+esc(k.label)+
'</h3></div><p class="small">Added '+esc(when(k.added_at))+" &middot; "+(k.last_at?"last used "+esc(ago(k.last_at)):"not used yet")+
'</p><div class="acts"><button class="btn warn" type="button" data-dev="pkremove" data-id="'+esc(k.id)+'">Remove</button></div></article>';}).join("")+
(PK?'<p><button class="btn" type="button" data-dev="pkadd">Add a passkey</button></p>':'<p class="small">This browser cannot make a passkey.</p>'):
'<p class="small">Passkeys are not ready yet, since the bench’s tables for them are not loaded.</p>')+
'<p class="small" id="pksay" role="status"></p></section>';}
function devAct(what,id){var v=(S.devs||[]).filter(function(x){return x.id===id;})[0];
if(what==="out"&&v){if(v.this&&!confirm("${OUT_SELF_ASK}"))return;return devices({action:"out",id:id});}
if(what==="outall"){if(!confirm("${OUTALL_ASK}"))return;return devices({action:"outall"});}
if(what==="code")return codeMake();if(what==="codedone"){S.code=null;return drawDevices();}
if(what==="pkadd")return pkAdd();
if(what==="pkremove"){if(!confirm("${PASSKEY_REMOVE_ASK}"))return;return devices({action:"passkey.remove",id:id});}}

// ---- the owner's Your input tab ------------------------------------------------------
// What waits on her word, from the list the manager keeps: a list grouped by section, and
// one entry at a time, with her answer (the entry's own words) and a note. Her latest is
// shown; saving again adds another. A draft she leaves by Back is kept in this page alone.
var LINK=new RegExp(${JSON.stringify(LINK_RULE)});
function linkOk(u){return typeof u==="string"&&LINK.test(u);}
function askOf(key){return (S.asks||[]).filter(function(k){return k.key===key;})[0]||null;}
function picksOf(c){var a=c&&c.answers&&typeof c.answers==="object"?c.answers:{};
return Object.keys(a).filter(function(x){return x==="yes"||x==="no"||x==="unsure";});}
function wordsOf(c,x){var a=(c&&c.answers)||{};return typeof a[x]==="string"&&a[x]?a[x]:SAID[x]||String(x||"");}
function rowId(key){return "row-"+key;}
// A row's state, as text (drawn through esc()): "Waiting", or her latest answer's day and words;
// an entry offering one answer alone ("Save the note") is just "Answered" and the day, since
// that button's words say what it does, not what she said.
function stateOf(k){var a=k.answer;if(!a)return "Waiting";var when=zoneDay(a.at);
return "Answered "+when+(picksOf(k.card).length===1?"":": "+wordsOf(k.card,a.answer));}
// A choice or a note she left by Back, Escape or a tab and has not saved: kept in this page alone
// (S.drafts), so a reload or a closed tab loses it, and its row says so. A one-answer entry not
// answered yet holds nothing of hers until she types a note.
function held(k){var d=S.drafts[k.key];return !!d&&(picksOf(k.card).length>1||!!k.answer||!!d.note);}
function paras(s){return String(s==null?"":s).split(/\n[ \t]*\n/).map(function(p){return p.trim();}).filter(Boolean)
.map(function(p){return "<p>"+esc(p)+"</p>";}).join("");}
// What the list, her messages and the line about Claude are drawn from: the bench's answer.
function asksGot(d){S.asks=Array.isArray(d.asks)?d.asks:[];if(S.view)S.view.asks=d.waiting;
if(Array.isArray(d.messages))S.msgs=d.messages;if(d.claude!==undefined)S.claude=d.claude;}
// Read again; an entry Home's "Needs you" named (S.goto) is opened once the list is in.
function asksList(){if(S.asks===null)$("inputbody").innerHTML='<p class="lede">Reading the list&hellip;</p>';
return api("/api/bench/asks",{action:"list"}).then(function(r){if(r.status===404)return lost();var g=S.goto;S.goto="";
if(r.status===200&&r.data&&Array.isArray(r.data.asks)){asksGot(r.data);
if(S.tab==="input"&&!S.ask){if(g&&askOf(g))askOpen(g);else drawInput();}return draw();}
if(S.asks===null)$("inputbody").innerHTML='<p class="lede">The list cannot be read just now. Try again in a minute.</p>'+
'<p><button type="button" class="btn" data-do="askretry">Try again</button></p>';draw();});}
// THE TRAIL of an answer or a message (admin.js trailOf): sent, read by Claude and when (an answer
// read before the receipts were kept says only that it was, since when is not known), in
// progress or done, and Claude's reply under it. Text: every part through esc().
function trailHtml(t,sent){var p=[];if(sent)p.push("Sent "+esc(when(sent)));
if(t){p.push(t.read_at?"Read by Claude "+esc(when(t.read_at)):t.pulled?"Read by Claude":"Not read by Claude yet");
if(t.status)p.push(flagOf("trail",t.status));}
return (p.length?'<span class="trail">'+p.join(" &middot; ")+"</span>":"")+(t&&t.reply?'<span class="reply">'+esc(t.reply)+"</span>":"");}
// The filters: every entry, those waiting on her, those answered and not done, and those done.
var FILTERS=[["","All"],["wait","Waiting on you"],["answered","Answered"],["done","Done"]];
function doneOf(k){return !!(k.answer&&k.answer.trail&&k.answer.trail.status==="done");}
function passes(k,f){return !f||(f==="wait"?!k.answer:f==="done"?doneOf(k):!!k.answer&&!doneOf(k));}
function filterTo(f){if(!FILTERS.some(function(x){return x[0]===f;}))return;S.filter=f;drawInput();}
function chipsHtml(){var n=0;(S.asks||[]).forEach(function(k){if(!k.answer)n++;});
return FILTERS.map(function(x){return '<button type="button" class="chip" data-filter="'+x[0]+'" aria-pressed="'+
(S.filter===x[0]?"true":"false")+'">'+esc(x[1])+(x[0]==="wait"?" &middot; "+num(n):"")+"</button>";}).join("");}
// When Claude last read her input, from the receipts; nothing before the dashboard's tables.
function drawClaude(){var c=S.claude,b=$("claudeline");b.hidden=!c;if(!c)return;
b.textContent=c.read_at?"Claude last read your input "+when(c.read_at)+" ("+ago(c.read_at)+").":"Claude has not read your input here yet.";}
// HER MESSAGES, newest first, each with its trail: the three newest, and the rest when asked.
function drawMsgs(){var M=S.msgs||[],b=$("msgs");if(!M.length){b.innerHTML="";return;}var L=S.allmsgs?M:M.slice(0,3);
b.innerHTML='<h3 class="label">Your messages</h3><ul class="msgs">'+L.map(function(m){
return '<li class="msg"><p>'+esc(m.note)+"</p>"+trailHtml(m.trail,m.at)+"</li>";}).join("")+"</ul>"+
(M.length>3?'<p><button type="button" class="goask" data-do="allmsgs">'+(S.allmsgs?"Only the newest three":"All "+num(M.length)+" of your messages")+"</button></p>":"");}
function drawInput(){$("inputhead").hidden=false;drawClaude();drawMsgs();if(S.asks===null)return;
var L=S.asks,h="",open=false,sec="",shown=0;$("chips").innerHTML=L.length?chipsHtml():"";
if(!L.length)h='<p class="prose">Nothing is waiting on your word just now.</p>';
L.forEach(function(k){if(!passes(k,S.filter))return;shown++;var c=k.card||{};if(!open||c.section!==sec){if(open)h+="</ul></section>";open=true;sec=c.section;
h+='<section class="asks"><h2>'+esc(c.section)+"</h2><ul>";}
h+='<li><button type="button" class="ask '+(k.answer?"done":"wait")+'" id="'+esc(rowId(k.key))+'" data-ask="'+esc(k.key)+'"><b>'+
esc(c.title)+'</b><span class="st">'+esc(stateOf(k))+(held(k)?" &middot; not saved yet":"")+"</span>"+
(k.answer?trailHtml(k.answer.trail,""):"")+"</button></li>";});
if(open)h+="</ul></section>";if(L.length&&!shown)h='<p class="prose">None of them, just now.</p>';$("inputbody").innerHTML=h;}
function drawEntry(){var k=askOf(S.ask);if(!k){S.ask=null;histBack();return drawInput();}$("inputhead").hidden=true;
var c=k.card||{},a=k.answer,x=picksOf(c),one=x.length===1,d=S.drafts[k.key],where=Array.isArray(c.where)?c.where:[];
var what=paras(c.what);S.pick=one?x[0]:d?d.pick:a&&x.indexOf(a.answer)>=0?a.answer:"";
$("inputbody").innerHTML='<p><button type="button" class="back" data-do="askback">&larr; Back to the list</button></p>'+
'<article class="entry" aria-labelledby="asktitle"><p class="label">'+esc(c.section)+'</p><h2 id="asktitle" tabindex="-1">'+
esc(c.title)+"</h2>"+(a?'<p class="was">'+esc(stateOf(k))+"</p>":"")+(a&&a.trail?'<p class="trailbox">'+trailHtml(a.trail,"")+"</p>":"")+
'<div class="what">'+what+"</div>"+
(where.length?'<p class="label">Where to look</p><ul class="where">'+where.map(function(w){w=w||{};
return "<li>"+(linkOk(w.url)?'<a href="'+esc(w.url)+'" target="_blank" rel="noopener noreferrer">'+esc(w.label)+"</a>":
'<span class="plain">'+esc(w.label)+"</span>")+"</li>";}).join("")+"</ul>":"")+
'<p class="q">'+esc(c.question)+"</p>"+
(one?"":'<div class="picks" role="group" aria-label="Your answer">'+x.map(function(y,i){
return '<button type="button" class="pick" id="pick'+i+'" data-pick="'+esc(y)+'" aria-pressed="'+(S.pick===y?"true":"false")+'">'+
esc(wordsOf(c,y))+(c.recommended===y?"<small>Recommended</small>":"")+"</button>";}).join("")+"</div>")+
'<label class="notelabel" for="asknote">Your note <span>(optional)</span></label>'+
'<textarea id="asknote" rows="5" maxlength="'+NOTE_MOST+'" aria-describedby="askcount"></textarea>'+
'<small class="count" id="askcount" aria-live="polite"></small>'+
'<div class="saverow"><button type="button" class="btn primary" data-do="asksave">'+(one?esc(wordsOf(c,x[0])):"Save")+"</button>"+
'<span class="askmsg" id="askmsg" role="status"></span></div></article>';
$("asknote").value=d?d.note:a?a.note||"":"";askCount();}
function askOpen(key){if(!askOf(key))return;S.ask=key;histStep(key);drawEntry();if(window.scrollTo)window.scrollTo(0,0);$("asktitle").focus();}
// AN ENTRY OPENED IS A STEP IN THE BROWSER'S HISTORY, so that a phone's Back gesture, the
// browser's Back and a mouse's back button return to the list, as the page's Back and Escape
// do, rather than leaving the bench and what she typed. Leaving the entry any other way (the
// page's Back, Escape, a save, a tab) draws what follows at once and takes the step back too,
// and the popstate that follows finds nothing open.
function stepped(){try{return !!(history.state&&history.state.ask);}catch(e){return false;}}
function histStep(key){try{history.pushState({ask:key},"");}catch(e){}}
function histBack(){if(stepped())history.back();}
function leave(){var was=stepped();askBack();if(was)history.back();}
window.addEventListener("popstate",function(){if(S.tab==="input"&&S.ask)askBack();});
// What she has chosen and typed, kept while the page is open, unless it is what she saved.
function askKeep(){var n=$("asknote"),k=askOf(S.ask);if(!k||!n)return;var a=k.answer;
if(a?a.answer===S.pick&&(a.note||"")===n.value:!S.pick&&!n.value){delete S.drafts[k.key];return;}
S.drafts[k.key]={pick:S.pick,note:n.value};}
function askBack(){var key=S.ask;if(!key)return;askKeep();S.ask=null;drawInput();var r=$(rowId(key));if(r&&r.focus)r.focus();}
function askPick(y){var k=askOf(S.ask);if(!k)return;var x=picksOf(k.card);if(x.indexOf(y)<0)return;S.pick=y;
x.forEach(function(z,i){$("pick"+i).setAttribute("aria-pressed",z===y?"true":"false");});$("askmsg").textContent="";askKeep();}
// The quiet count under a note box, near the end of its 2,000 characters.
function charsLeft(n,c){if(!n||!c)return;var left=NOTE_MOST-String(n.value||"").length;
c.textContent=left>NOTE_NEAR?"":left>1?num(left)+" characters left":left===1?"1 character left":"No characters left";}
function askCount(){charsLeft($("asknote"),$("askcount"));}
function msgCount(){charsLeft($("msgnote"),$("msgcount"));}
// HER MESSAGE TO CLAUDE: anything that is not an answer to an entry, kept as she wrote it, and
// in the box still if it is not sent.
function msgSend(){if(S.busy)return;var n=$("msgnote"),note=String(n.value||"");
if(!note.trim()){$("msgsay").textContent="Write something first.";if(n.focus)n.focus();return;}
if(note.length>NOTE_MOST){$("msgsay").textContent="Not sent: a message is 2,000 characters at most.";return;}
S.busy=true;$("msgsay").textContent="";
var go=function(tries){api("/api/bench/asks",{action:"message",note:note}).then(function(r){
if(r.status===429&&r.data&&r.data.why==="fast"&&tries<2)return setTimeout(function(){go(tries+1);},1100);
S.busy=false;if(r.status===404)return lost();if(r.data&&Array.isArray(r.data.asks))asksGot(r.data);
if(r.status===200){n.value="";msgCount();if(!S.ask)drawInput();draw();return toast("Sent.",false);}
$("msgsay").textContent=r.data&&r.data.why==="long"?"Not sent: a message is 2,000 characters at most.":
r.data&&r.data.why==="unready"?"Not sent: the dashboard is not ready for messages yet. Your message is still here to copy.":
r.status===429?"Not sent. Try again in a moment.":"Not sent: the bench could not be reached. Try again.";});};go(0);}
function askSave(){var k=askOf(S.ask);if(!k||S.busy)return;var c=k.card||{},x=picksOf(c),pick=x.length===1?x[0]:S.pick,
n=$("asknote"),note=n?String(n.value||""):"";
if(!pick||x.indexOf(pick)<0){$("askmsg").textContent="Choose an answer first.";if(x.length)$("pick0").focus();return;}
if(note.length>NOTE_MOST){$("askmsg").textContent="Not saved: a note is 2,000 characters at most.";return;}
S.busy=true;$("askmsg").textContent="";
var go=function(tries){api("/api/bench/asks",{action:"answer",key:k.key,answer:pick,note:note}).then(function(r){
if(r.status===429&&r.data&&r.data.why==="fast"&&tries<2)return setTimeout(function(){go(tries+1);},1100);
S.busy=false;if(r.status===404)return lost();if(r.data&&Array.isArray(r.data.asks))asksGot(r.data);
if(r.status===200){delete S.drafts[k.key];S.ask=null;histBack();drawInput();draw();toast(x.length===1?"Saved.":"Saved: "+wordsOf(c,pick),false);
var row=$(rowId(k.key));if(row&&row.focus)row.focus();return;}
// WITHDRAWN WHILE IT WAS OPEN: she stays in the entry, and what she typed with her, to copy.
if(r.status===409){drawTop();$("askmsg").textContent="Not saved: this one is no longer on the list. Your note is still here to copy.";return;}
// CHANGED WHILE IT WAS OPEN, so the answer she chose is not one it offers now: drawn again from
// the list the bench sent back, her note kept, for her to choose again.
if(r.data&&r.data.why==="bad"){drawTop();drawEntry();var p0=$("pick0");if(p0&&p0.focus)p0.focus();
$("askmsg").textContent="Not saved: this entry changed while it was open. Choose again.";return;}
$("askmsg").textContent=r.data&&r.data.why==="long"?"Not saved: a note is 2,000 characters at most.":
r.status===429?"Not saved. Try again in a moment.":"Not saved: the bench could not be reached. Try again.";});};go(0);}
document.addEventListener("input",function(e){if(e.target&&e.target.id==="asknote"){askKeep();askCount();}
if(e.target&&e.target.id==="msgnote")msgCount();});
start();})();`;

// HER SIX TABS, each with its icon (the mock-up she saw on 5 December 2026): a bar along the foot
// of a phone's screen, a rail down the left of a computer's. Your input carries how many entries
// wait on her word, which the script writes. And the menu's button, at the top right.
const ICONS = {
  home: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
  input: '<path d="M4 5h16v11H8l-4 4z"/>',
  updates: '<path d="M6 3h9l4 4v14H6z"/><path d="M9 12h7M9 16h7M9 8h3"/>',
  roadmap: '<path d="M4 6h10M4 12h16M4 18h7"/><circle cx="17" cy="6" r="2"/><circle cx="14" cy="18" r="2"/>',
  visitors: '<path d="M3 20h18M6 20v-7M12 20V5M18 20v-10"/>',
  site: '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
};
const TABS = [["home", "Home"], ["input", "Your input"], ["updates", "Updates"], ["roadmap", "Roadmap"],
  ["visitors", "Visitors"], ["site", "Site"]]
  .map(([t, words]) => `<button type="button" id="${t}tab" data-tab="${t}"><span class="ic">` +
       `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[t]}</svg>` +
       (t === "input" ? '<span class="n" id="inputn" aria-hidden="true" hidden></span>' : "") +
       `</span><span>${words}</span></button>`).join("\n");
const MENU_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';

export function benchPage() {
  const n = nonce();
  const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<title>Bench &mdash; Granite Record</title>
${FONTS}
<style>${STYLE}</style></head>
<body>
<header class="top" id="top"><div class="in">
<div class="row1"><div class="brand">Granite Record<span id="brandword">Bench</span></div>
<div id="kindtop"><select class="kind" id="kind" aria-label="What to judge" hidden></select></div>
<button type="button" class="menubtn" id="menubtn" data-do="menu" aria-expanded="false" aria-controls="menu" hidden>${MENU_ICON}Menu</button></div>
<div id="kindrow" class="chooser" hidden></div>
<div class="track" id="track" aria-hidden="true" hidden><i class="done" id="pdone"></i><i class="mine" id="pmine"></i></div>
<div class="plabel" id="plabel" hidden><span id="pgroup"></span><span class="you" id="pyou" hidden></span></div>
</div>
<nav class="menu" id="menu" aria-label="More" hidden><button type="button" id="judgetab" data-tab="judge">Judging</button>
<button type="button" id="linkstab" data-tab="links">Links</button>
<button type="button" id="devicestab" data-tab="devices">Devices</button>
<button type="button" id="activitytab" data-tab="activity">Activity</button></nav></header>
<nav class="tabs" id="tabs" aria-label="Dashboard" hidden><p class="railbrand">Granite Record<span>Admin</span></p>
${TABS}</nav>
<main id="main">
<div id="judge">
<article class="card" id="card" aria-live="polite"><div id="head"></div>
<div id="player" hidden><div class="player"><div id="yt"></div></div><div class="ctl" id="ctl"></div></div>
<div id="body"></div></article>
<section class="far" id="far" aria-label="How far along" hidden><h2>How far along</h2><ul id="farlist"></ul>
<p class="small" id="kept">${KEPT}</p></section>
</div>
<div id="home" hidden><h1 class="page">Home</h1><div class="grid" id="homebody"></div></div>
<div id="input" hidden><div id="inputhead"><h1 class="page">Your input</h1>
<p class="lede">${INPUT_LEDE}</p><p class="claude" id="claudeline" hidden></p>
<section class="msgbox" aria-labelledby="msgtitle"><h2 id="msgtitle">Message Claude</h2>
<textarea id="msgnote" rows="3" maxlength="2000" aria-labelledby="msgtitle" aria-describedby="msgcount"></textarea>
<small class="count" id="msgcount" aria-live="polite"></small>
<div class="saverow"><button type="button" class="btn primary" data-do="msgsend">Send</button><span class="askmsg" id="msgsay" role="status"></span></div>
<div id="msgs"></div></section>
<div class="chips" id="chips" role="group" aria-label="Which entries to show"></div></div>
<div id="inputbody"></div></div>
<div id="updates" hidden><h1 class="page">Updates</h1>
<p class="lede">Each release, newest first; one waiting for your word comes first, with its preview.</p>
<div id="updatesbody"></div></div>
<div id="roadmap" hidden><h1 class="page">Roadmap</h1>
<p class="lede">What is being worked on now, next and later, and the ideas parked at the foot.</p>
<div id="roadmapbody"></div></div>
<div id="visitors" hidden><h1 class="page">Visitors</h1>
<p class="lede">How many people come, where from and what they read. Totals only: nobody is followed.</p>
<div class="grid" id="visitorsbody"></div></div>
<div id="site" hidden><h1 class="page">Site</h1><div class="grid" id="sitebody"></div></div>
<div id="links" hidden><h1 class="page">Links</h1>
<p class="lede">One link for each person you invite. Only this page, opened with your own link, shows them.</p>
<div id="linksbody"></div></div>
<div id="devices" hidden><h1 class="page">Devices</h1>
<p class="lede">${DEVICES_LEDE}</p>
<div id="devicesbody"></div></div>
<div id="activity" hidden><h1 class="page">Activity</h1>
<p class="lede">Every change here, yours and Claude’s, newest first: what it was and which, never the words.</p>
<div id="activitybody"></div></div>
<p class="forget" id="forget" hidden><button type="button" data-do="forget">${FORGET}</button></p>
<noscript><p class="lede">This page needs JavaScript. Your link keeps its key after the &ldquo;#&rdquo; in its address,
which your browser sends to no server, and a few lines of script on this page read it from there.</p></noscript>
</main>
<div class="toast" id="toast" hidden role="status"><span id="toastwords"></span><button type="button" id="undo">Undo</button></div>
<footer class="answers" id="answers"></footer>
<script nonce="${n}">${SCRIPT}</script>
</body></html>`;
  return pageResponse(200, html, n);
}
