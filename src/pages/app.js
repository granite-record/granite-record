// GRANITE_VERSION: 2026-09-07.403
// esc, dateWords and dateSpan, clock, cmteLink and pchip are components.js's,
// which every page loads before this file (the component plan's C1 and C2),
// and so is WORDBOOK, the words of src/pages/words/ that the build writes into
// it: the chip's classes and the kinds of meeting are read from there (C3).
// What each kind of document actually is, said once rather than in every row.
const DOCWHAT={text:"the bill as it currently stands",
  status:"the General Court's page saying where the bill stands",
  docket:"every recorded action, in the General Court's own words",
  record:"the official record of one action",
  report:"the calendar a committee report was printed in"};
// The status page of a bill whose status this site reads from the House
// Journal instead (status_source): seven bills the House's resolution of
// introduction steps over, on 2 October 2026.
const STATUS_NOT_FROM_PAGE="the General Court's own status page for this bill; "
  +"the status shown here is read from the House Journal instead";
// And of a constitutional amendment the voters have answered: its status page
// stops at the second chamber, so "ratified" or "not ratified" is the docket's
// referendum line or the count on the Votes tab (build_site_v2's
// status_source), not this page's (the review of 5 October 2026).
const statusUpToTheVoters=d=>"the General Court's own status page for this "
  +"amendment, which stops at the second chamber's vote; whether the voters "
  +"ratified it is read from "+(d.status_source==="General Court docket"
    ?"its docket's referendum line":"the count on the Votes tab");

const PARTY_NAME={R:"Republican",D:"Democrat",I:"Independent",L:"Libertarian",
  X:"Party not on file"};
// A roll call's legend keys each row by its party (the owner's walk of the
// release candidate, 30 October 2026: "the roll call vote legend doesn't
// show as blue and red or purple by party; instead it colors them red and
// green by the yes or no vote, like division votes").
const PARTY_COLOR={R:"var(--rep)",D:"var(--dem)",I:"var(--ind)",L:"var(--ind)",
  X:"var(--ink-2)"};
// Where a party sits in a vote's legend and full record: Republicans, then
// Democrats, then anyone else by letter, and within a party yes before no.
// The split inside a caucus is what those two rows are compared for, so they
// have to be adjacent; ordered by size, the Republican no drifted to fourth
// with both Democrat rows between it and the Republican yes.
const PARTY_RANK={R:0,D:1};
const partyRank=p=>(p in PARTY_RANK)?PARTY_RANK[p]:2;
const byParty=(a,b)=>partyRank(a)-partyRank(b)||String(a).localeCompare(String(b));
const yeaFirst=(a,b)=>a===b?0:(a==="Yea"?-1:1);
// A BALLOT IN THE BILL PAGES' WORDS (17 October 2026): a member's own page
// listed "Yea", "Nay" and "Not Voting/Not Excused" where every roll call says
// Yes, No and "Absent, not excused" (OTHER, below). The value filtered on is
// still the record's.
const ballotWord=v=>v==="Yea"?"Yes":v==="Nay"?"No"
  :(OTHER.find(o=>o[0]===v)||[])[1]||v;
// A chip's class by the bill's kind, for a word that is not one of the six.
// It and CHIPCLASS below are words, written once (the component plan's C3,
// 9 October 2026): src/pages/words/chips.json, which components.js carries
// as WORDBOOK and the builders read through components.py.
const KIND=WORDBOOK.chips.kind;
// THE CHIP: six words for where a bill stands, and a still-moving bill's
// stage (the person, 5 October 2026). build_site_v2.chip_word chooses the
// word and the index carries it as `chip`; this only draws it. The status --
// "Killed", "Vetoed, override failed" -- stays on the bill's own view, in On
// the record, the history and the rail. The colour is the word's, so every
// Died is one colour whether the bill was killed or its veto stood; a word
// that is not one of the six -- a stage, an adopted resolution -- takes its
// kind's. "Became law" is wrong for a resolution, which is adopted and is
// not law: its chip is its own word, "Adopted by the House".
// Interim Study and Tabled take their rail marks' inks (the person, 8 October
// 2026): the orange of the "~" and the yellow of the pause (graphite for a
// day). A stage still moving -- "In committee" and the rest, KIND.active --
// is slate blue since the same evening, so Tabled and In committee are two
// colours. Under protanopia the yellow is near the orange, so the chip's
// word and the rail's shape tell them apart.
// The six and their classes are chips.json's "chip", in the person's order.
const CHIPCLASS=WORDBOOK.chips.chip;
const CHIPORDER=Object.keys(CHIPCLASS);
// A request's row has no chip, and its status is its word.
const chipOf=b=>(b&&(b.chip||b.status))||"";
// A status its kind would colour wrongly (chips.json's by_status): a CACR
// the voters did not ratify is "adopted" by kind and drawn as Died.
const BY_STATUS=WORDBOOK.chips.by_status||{};
// A BILL REQUEST'S THREE WORDS (the owner, 13 November 2026), each with its
// class: Requested, Filed, Withdrawn (chips.json's "request"). Their own
// table, so the six and the seven stay a bill's.
const REQCLASS=WORDBOOK.chips.request||{};
const REQCATS=Object.keys(REQCLASS);
const chipCls=b=>CHIPCLASS[chipOf(b)]||BY_STATUS[(b&&b.status)||""]||(b&&b.lsr&&REQCLASS[chipOf(b)])||KIND[b.kind]||"";
// The six first, in their order, then the rest as words.
const chipCmp=(a,b)=>{const x=CHIPORDER.indexOf(a),y=CHIPORDER.indexOf(b);
  return (x<0?CHIPORDER.length:x)-(y<0?CHIPORDER.length:y)
    ||String(a).localeCompare(String(b));};
/* THE STATUS FILTER ASKS A QUESTION THE CHIP DOES NOT. The person, 8 October
   2026: "I'd rather have one In Progress selection to click in the bill
   search sidebar to sort for bills that haven't concluded, separate to those
   that Passed, Died, were sent to Interim Study, or those that are Tabled
   before the end of the session" -- and every bill that became law and every
   resolution that passed is Passed, "since sometimes bills are passed but
   haven't yet become law due to their effective date". The filter offered
   the chip's words one by one, so a reader after the bills still moving
   ticked In committee, Retained in committee, Re-referred to committee,
   Passed one chamber and the rest, and the adopted resolutions were three
   options of their own.
   FILTER ONLY, which is what the person answered the same evening: a card's
   chip keeps its own word (Became Law, Adopted by the House, In committee,
   Tabled), and only the sidebar's Status filter, the Status sort's headings
   and a member's or a committee's Bill status select (billPane) use these.
   Withdrawn and Vetoed are their own: Vetoed only while an override vote is
   still to come, since a veto that stood is already Died. A bill passed and
   awaiting the governor is In Progress, which the person confirmed the same
   evening: the governor has yet to act on it.
   Each is OFFERED ONLY WHERE A BILL IS ONE ("Hide at zero", the person's
   answer of 8 October 2026), in this order whichever are offered; a category
   a reader has chosen stays on offer at none, so it can be undone.
   Read by the chip first and then by its kind (build_site_v2.chip_word), so a
   word this table has never seen -- a stage the General Court names tomorrow
   -- still lands somewhere: preflight walks every row of the nineteen terms
   and fails if one reaches the last line.
   Tables a word from an address is looked up in have no prototype (A WORD
   SOMEBODY TYPES IS NOT A PROPERTY OF AN OBJECT, below).
   The categories, in this order, each with its chip's class, are words:
   chips.json's "category" (WORDBOOK.chips.category; the component plan's C3). */
const STATUSCATS=Object.keys(WORDBOOK.chips.category);
// What is offered: the categories some bill listed is in (`have`), and any a
// reader has chosen (`chosen`, a Set), in STATUSCATS' order.
// A bill request's words (REQCATS) come first, where a request is one: they
// are never a bill's, so a list of bills offers none of them.
const CATORDER=REQCATS.filter(c=>!STATUSCATS.includes(c)).concat(STATUSCATS);
const catsOffered=(have,chosen)=>CATORDER.filter(c=>have.has(c)||chosen.has(c));
// Each in its chip's class, in the sidebar and in a record page's select.
const CATCLASS=Object.assign(Object.create(null),WORDBOOK.chips.category);
Object.assign(CATCLASS,REQCLASS);
// BILLMATCH:BEGIN -- a bill's category, which best match reads to put a bill
// still moving first (sortRows, 16 October 2026); see the note above SYN.
// From here, and not from the filter's lines above it: statusCat needs
// nothing they declare.
// Each word a chip can say that is not a stage, and what it is. Not
// introduced, and the one bill only proposed for the 2006 special session
// (HB 3, whose record says nothing after the proposal), ended there; a
// constitutional amendment the voters turned down died at the ballot, one
// they ratified passed, and one still going to them has not concluded; a bill
// awaiting the governor has not concluded either.
const CAT_OF_CHIP=Object.assign(Object.create(null),{
  "Became Law":"Passed","Died":"Died","Interim Study":"Interim Study",
  "Tabled":"Tabled","Vetoed":"Vetoed","Withdrawn":"Withdrawn",
  "Not introduced":"Died","Proposed for the special session":"Died",
  "Passed both chambers, ratified by the voters":"Passed",
  "Passed both chambers, not ratified by the voters":"Died",
  "Passed, awaiting the governor":"In Progress"});
// The stages a bill goes through, which are its chip while its session sits
// (build_site_v2's BEFORE_CONFERENCE and the re-referral): named here as well
// as caught by their kind below, so that an address naming one finds the
// bills still moving out of session too, when no chip says it.
["In committee","In progress","Retained in committee","Re-referred to committee",
 "Committee report filed","Passed one chamber","In a committee of conference",
 "Conference committee report adopted","One chamber did not concur",
 "One chamber did not concur; a committee of conference was asked for"]
  .forEach(w=>{CAT_OF_CHIP[w]="In Progress";});
// FILED IS A STATUS OF ITS OWN (the owner, 23 December 2026: "requested which
// means we have the LSR title and the prime sponsor but the text has not yet
// been publicly released, filed which means the text has been released, and
// introduced which only happens starting in January on convening day which is
// when we'd switch to say those bills are in progress"). A bill whose
// introduction is ahead is under the word its request stood at (REQ_STATUS),
// so a request and the bill it became are one choice in the filter.
CAT_OF_CHIP.Filed="Filed";
// And by the kind, for every word not above: a stage of a bill still moving
// (In committee, Passed one chamber, ...) is In Progress, a resolution
// adopted (Adopted by the House, by the Senate, by both chambers) Passed.
const CAT_OF_KIND=Object.assign(Object.create(null),{active:"In Progress",
  law:"Passed",adopted:"Passed",study:"Interim Study",done:"Died",veto:"Died"});
// A chip's word as its category, or "" where the word alone does not say:
// the words above, any resolution adopted (Adopted by the House, by the
// Senate, by both chambers) and an amendment still going to the voters,
// whatever November its line names.
//
// AND ONE THAT WENT TO THEM, WHOSE ANSWER IS NOT IN (the release review of 16
// October 2026). From the day after its election the same amendment says
// "went to the voters" (build_site_v2.cacr_to_the_voters) until a person
// types the count into ballot_results.json, and then Ratified or Not
// Ratified. Its kind is adopted, so it fell to CAT_OF_KIND and read Passed:
// CACR 13 would have been filed under Passed on 4 November 2026 whatever two
// thirds of the voters said. Nothing has concluded that the record knows of,
// so it stays where it was the day before.
function catOfChip(c){
  const s=String(c||"");
  if(CAT_OF_CHIP[s])return CAT_OF_CHIP[s];
  if(/^Adopted by /.test(s))return "Passed";
  if(/^Passed both chambers, (?:goes|went) to the voters/.test(s))return "In Progress";
  return "";
}
// A bill request's status words, which are its categories (Requested: no bill
// yet; Filed: its text is public; Introduced: its bill was introduced, and the
// request forwards to it -- the owner's third stage, 17 November 2026;
// Withdrawn). Nothing else is one.
const REQ_STATUS=Object.assign(Object.create(null),{Requested:"Requested",Filed:"Filed",
  Introduced:"Introduced",Withdrawn:"Withdrawn"});
// A request's own word, and "" for a row with no chip that is not a request.
function statusCat(b){
  const c=b&&b.chip;
  if(!c)return (b&&b.lsr&&REQ_STATUS[b.status])||"";
  return catOfChip(c)||CAT_OF_KIND[b.kind]||"In Progress";
}
// BILLMATCH:END
const catCmp=(a,b)=>{const x=CATORDER.indexOf(a),y=CATORDER.indexOf(b);
  return (x<0?CATORDER.length:x)-(y<0?CATORDER.length:y);};
// A category, or a word a chip says, in any case, as the category it is in:
// what ?status= in an address is read through, so an address written with a
// chip's word ("Became Law", "In committee") still finds its bills. A word
// that is neither, and that no bill's chip says (`rows`, the index), is "".
function catOfWord(w,rows){
  const s=String(w||"").trim();
  if(!s)return "";
  const lo=s.toLowerCase();
  const named=CATORDER.find(c=>c.toLowerCase()===lo);
  if(named)return named;
  const word=Object.keys(CAT_OF_CHIP).find(c=>c.toLowerCase()===lo);
  if(word)return CAT_OF_CHIP[word];
  const said=catOfChip(s.charAt(0).toUpperCase()+lo.slice(1));
  if(said)return said;
  const row=(rows||[]).find(b=>String(b.chip||"").toLowerCase()===lo);
  return row?statusCat(row):"";
}
/* WHAT KIND OF MEASURE IT IS, from the letters of its number (the person, 8
   October 2026: "sorting between HB, SB, HR, SR, HCR, SCR, CACR"). Each name
   is the one the measure's own document prints over its text -- "HOUSE BILL
   OF INTENT NO. 1", "HOUSE ADDRESS 1", "HOUSE CONCURRENT ORDER 1",
   "SPECIAL SESSION HOUSE CONCURRENT RESOLUTION 1" -- read off the pages
   saved under legislation/ and the records' dockets. PET is a petition for
   redress of a grievance, as its titles and the database's say; SSHR 1 of
   2008, "2008 Special Session Rules of the House", has no page saved, and the
   docket's "SS" and the House adopting it alone are what name it. A code
   with no name here is shown as its letters. A request is not numbered yet
   and its type is the kind of measure it asks for (`body`). */
const TYPE_NAME=Object.assign(Object.create(null),{
  HB:"House Bill",SB:"Senate Bill",HR:"House Resolution",SR:"Senate Resolution",
  HCR:"House Concurrent Resolution",SCR:"Senate Concurrent Resolution",
  CACR:"Constitutional Amendment Concurrent Resolution",
  HJR:"House Joint Resolution",SJR:"Senate Joint Resolution",
  HBI:"House Bill of Intent",HA:"House Address",HCO:"House Concurrent Order",
  PET:"Petition",SSHB:"Special Session House Bill",SSSB:"Special Session Senate Bill",
  SSHR:"Special Session House Resolution",
  SSHCR:"Special Session House Concurrent Resolution"});
const TYPEORDER=["HB","SB","HR","SR","HCR","SCR","CACR","HJR","SJR",
  "HBI","HA","HCO","PET","SSHB","SSSB","SSHR","SSHCR"];
const typeOf=b=>b&&b.lsr?String(b.body||"").toUpperCase()
  :((/^[A-Za-z]+/.exec(String((b&&b.id)||""))||[""])[0]).toUpperCase();
const typeCmp=(a,b)=>{const x=TYPEORDER.indexOf(a),y=TYPEORDER.indexOf(b);
  return (x<0?TYPEORDER.length:x)-(y<0?TYPEORDER.length:y)||String(a).localeCompare(String(b));};
// WHAT THE BALLOT CODE SAYS, AND NOTHING IT DOES NOT. Each line is attributed
// to the record ("Recorded as ...") because the roll call carries the code and
// no reason. On 42% of the House member-days with an Excused ballot,
// 1999-2026, the member voted on another question that day, and a declared
// conflict of interest is coded Excused too; on 81% of those with a Not
// Excused ballot the member voted that day; and 12 roll calls record two
// members presiding. The old lines claimed a whole day arranged beforehand
// with a reason, a single presiding member who votes only on a tie, and a
// member who walked out to avoid the vote. The labels are the person's to
// change.
// These strings are inserted into the page unescaped: no <, & or ".
const OTHER=[["Presiding","Presiding",
  "Recorded as presiding: in the chair, running the chamber for this vote, so no yes or no is recorded for them. The Speaker, the Senate President or a member filling in for them presides. It is not a missed vote."],
 ["Not Voting/Excused","Excused absence",
  "Recorded as excused from this vote. An excuse can cover a whole day, part of a day or a single vote, so a member excused here may have cast other votes the same day."],
 ["Not Voting/Not Excused","Absent, not excused",
  "Recorded as not voting and not excused. The roll call does not say why, or whether the member was in the chamber."]];

/* THE BILL MATCHER IS SHARED WITH THE HEADER SEARCH. Every line between a
   "BILLMATCH:BEGIN" and the "BILLMATCH:END" after it is copied by
   build_pages.py into site/billmatch.js, which find.js loads on the pages
   that do not run this file -- so the header's "All 30 bills found for
   firearms" is counted by the same code that lists /bills?q=firearms, not by
   a second matcher that drifts from this one. What is inside the markers must
   therefore stand alone: no DOM, no page state, and nothing it names that is
   declared outside a marked region. preflight runs the copy on its own and
   fails if it does not. */
// BILLMATCH:BEGIN
/* Bills are drafted in statutory vocabulary; people search in ordinary words.
   "AN ACT relative to the state minimum hourly rate" will never be found by
   someone typing "minimum wage". These are GROUPS rather than mappings: every
   term in a group matches every other, so nothing is declared the real name for
   anything else. That matters on contested subjects, where deciding that one
   word "means" another is a framing choice rather than a translation. Matching
   is by substring, so a singular form also catches its plural.
   A term is written with spaces, never a hyphen: titles are searched with
   their hyphens read as spaces, so "gender-affirming" sat in this list for
   weeks and could not match one (1 October). */
const SYN=[
  ["gun","firearm","weapon","pistol","rifle"],
  ["school","education","student","teacher","classroom"],
  // Not "revenue": the Department of Revenue Administration is named in bills
  // that levy nothing.
  ["tax","taxation","levy"],
  // Three groups where there was one: "zoning" returned every landlord-tenant
  // bill of the term, 166 of them, because all six words shared a group.
  ["housing","dwelling"],
  // Not "lease" (the state leases buildings) nor "subdivision" (every
  // "political subdivision"): measured, both pulled in bills about neither.
  ["landlord","tenant","eviction","rental housing"],
  ["zoning","land use","planning board"],
  ["childcare","daycare"],
  ["marijuana","cannabis","thc"],
  ["dui","dwi","intoxicated","impaired driving"],
  // Not "insurance": a search for health returned every auto and home policy bill.
  ["healthcare","health care","health","medical"],
  ["police","law enforcement","police officer","peace officer","sheriff"],
  ["veteran","military","national guard","armed forces"],
  ["elderly","senior","older adult","aging"],
  ["vote","voting","election","ballot","absentee","voter"],
  // Broadband is internet ACCESS: with "internet" and "telecommunication" in
  // the group it returned obscenity filters and wiretaps.
  ["broadband","internet service","high speed internet"],
  ["road","highway","transportation","bridge"],
  // "greenhouse gas", not "greenhouse": a cannabis greenhouse came up for "solar".
  ["climate","emission","greenhouse gas","renewable","solar"],
  ["trash","landfill","solid waste","recycling"],
  // Two groups: "opioids" found the prescription drug affordability board.
  // "narcan": three titles say it, and it listed nothing in a term where
  // eight bills are about the drug it is the brand of (2 October).
  ["opioid","fentanyl","narcotic","heroin","overdose","naloxone","narcan","substance use",
   "substance misuse","addiction"],
  ["drug","controlled substance"],
  ["vaccine","vaccination","immunization"],
  ["betting","wagering","gambling","casino"],
  ["abortion","reproductive","pregnancy termination"],
  ["transgender","gender identity","gender affirming"],
  ["immigration","immigrant","noncitizen","alien"],
  ["minimum wage","hourly rate","wage"],
  ["union","collective bargaining"],
  // Two groups: "pfas" found every bill naming water, docks and dams included.
  ["water","groundwater","drinking water"],
  // "perfluorinated" and "polyfluorinated": thirteen titles since 2018 say
  // "perfluorinated chemicals", and a signed law of 2025 on ski wax says
  // "per and polyfluorinated alkyl substances" (2 October).
  ["pfas","perfluoroalkyl","polyfluoroalkyl","perfluorinated","polyfluorinated",
   "forever chemical"],
  // The statutes say "number plate" -- 132 titles since 1989 -- and people
  // say "license plate", which 61 do.
  ["license plate","number plate"],
  // "jail" found nothing: the record says "county correctional facility".
  ["prison","jail","correctional","department of corrections","inmate","incarcerated","incarceration"],
  ["court","judicial","judge","judiciary"],
  ["property tax","assessment","abatement"],
  ["energy","electric","ratepayer"],
  ["mental health","behavioral health","mental illness","psychiatric"],
  ["disability","disabled","accessible","accessibility"],
  ["farm","agriculture","livestock","dairy"],
];
/* A WORD SOMEBODY TYPES IS NOT A PROPERTY OF AN OBJECT. These tables are
   looked up by whatever was typed, and "constructor" is a word: on a plain
   object SYNMAP["constructor"] is a function, the search took it for a group
   of synonyms and stopped with a TypeError, and the page drew nothing (2
   October; so did "__proto__"). Every table a typed word is looked up in is
   made with no prototype, and a list read out of a fetched file is checked
   to be a list before it is read. */
const SYNMAP=Object.create(null);
SYN.forEach(g=>g.forEach(t=>{SYNMAP[t]=g;}));
/* AN APOSTROPHE TYPED ON A PHONE IS A CURLY ONE. "driver's license" found 8
   bills and the same words from an iPhone keyboard found none; "children's"
   9 against none (1 October). The mark is inside the word, so taking marks
   off the ends of words never reached it. The search reads a curly one as a
   straight one, and a straight one in a term matches either in a title --
   119 titles across the nineteen terms are printed with the curly one. */
const rxEsc=t=>t.replace(/[.*+?^${}()|[\]\\]/g,"\\$&").replace(/'/g,"['’]");
// Match at a word boundary, not anywhere in the string. Plain substring search
// makes "gun" hit "begun" and "act" hit "enacted". Matching at the START of a
// word still catches plurals and endings, so "firearm" finds "firearms" and
// "incarcerat" finds "incarcerated".
const RXC=Object.create(null);
function hasTerm(hay, term){
  if(term.includes(" ")&&!term.includes("'")) return hay.includes(term);
  let rx=RXC[term];
  if(!rx){ rx=new RegExp("\\b"+rxEsc(term));
           RXC[term]=rx; }
  return rx.test(hay);
}

function expand(word){
  // The original word is ALWAYS kept. Dropping it silently narrows the search:
  // "care" is a prefix of "child care", so without this a search for "care"
  // would match childcare bills and stop matching "health care" — worse than
  // having no synonyms at all.
  //
  // Partial matches need at least four characters, so "gun" does not fire on
  // "begun" and short words do not drag in whole groups.
  // The word's own entry first. "wage" is in the minimum wage group; taking
  // the longest entry it begins put it in the gambling group, by "wagering",
  // and "minimum wage" returned the minimum age for sports betting.
  if(SYNMAP[word])return [...new Set([word, ...SYNMAP[word]])];
  let best=null;
  for(const t in SYNMAP){
    // Prefix match, not "contains anywhere". "guns" should reach the firearm
    // group; "begun" should not, and it does under a contains test. Only
    // one-word entries: "minimum" is not a way of saying "minimum wage", and
    // reading it as one made every bill saying "wage" twice a match.
    if(t.includes(" "))continue;
    // A longer entry the word begins only for a word of six letters or more:
    // "rates" begins "ratepayer", and "electric rates" found 77 energy bills.
    const hit = word.length>=4 && (word.startsWith(t)||(word.length>=6&&t.startsWith(word)));
    if(hit && (!best||t.length>best.length)) best=t;
  }
  return best ? [...new Set([word, ...SYNMAP[best]])] : [word];
}

/* THE WORDS A QUESTION IS ASKED IN. Measured on 14 September against 36
   everyday searches: every word had to match, so "bills about guns" and "bail
   reform" found nothing, and "public education funding" found 11 bills where
   "education funding" found 95. A plural ("rentals") did not find its singular
   and a hyphen ("short-term") did not find its two words. So: words that carry
   no subject are skipped, unless they are all a search has; a plural is read
   as its singular; hyphens are spaces on both sides. */
const STOP=[
  "a","an","the","of","and","or","for","to","in","on","at","by","about","with",
  "from","regarding","relative","related","relating","concerning","bill","bills",
  "law","laws","act","acts","legislation","nh","hampshire","reform","reforms",
  "committee","committees",
  // A word for an attitude toward a subject, not for the subject (1 October):
  // "hormone therapy ban" found nothing, because no title says "ban" -- they
  // say "prohibiting" -- and nor did "anti trans" or "assault weapons ban".
  "ban","bans","banned","banning","anti"
];
const STOPSET=new Set(STOP);
/* THE WORDS PEOPLE TYPE THAT NO BILL USES. Nobody files a "bathroom bill" or
   writes "weed" or "ICE" into a statute. The person, 1 October: "typing lgbtq
   or trans doesn't show the several bathroom ban bills put forward this past
   session, or the hormone therapy ban" -- "lgbtq" found nothing, and "trans"
   found 162 bills titled transfer, transparency and transportation or heard
   by a Transportation committee.

   THIS TABLE IS THE SMALLER HALF OF THE ANSWER. It was written first, alone,
   and measured on fifteen searches nobody had written an entry for: it
   recovered none of them. A table covers what somebody thought of. The larger
   half is below it (THE BILLS' OWN WORDS): the search now reads each bill's
   topic, the drafters' analysis and the text itself, so a word a bill uses is
   found without anyone having listed it. The table is for the rest -- the
   word a reader types that the bills never use ("lgbtq", "weed", "bathroom
   bill", "drunk driving"), and the phrase that must be read as one thing
   ("income tax" is not every bill with "income" and "tax" in it).

   Each entry is a FINDING AID and nothing more: `ask` is what a person might
   type, `terms` is wording the bills themselves use. It says "a reader who
   types one of these is shown the bills that say one of those". It never
   says what a bill is, whom it helps or which side it is on, and it is never
   printed as a label on a bill. Three rules keep it that way:

   - THE BILL'S OWN WORDS OR NOTHING. A term goes in because bills print it,
     in a title, an analysis or their text, and for no other reason: not who
     sponsored a bill, not what a newspaper called it, not what it would do in
     practice. A bill is listed because ITS OWN title, analysis or text has
     the term. SB 520 of 2026, "relative to breast surgeries for minors", was
     listed under "lgbtq" and "sex change" by its title alone; its text is
     about breast reduction for musculoskeletal pain and never mentions
     gender, and it is not listed now. HB 712, with the same words in its
     title, is: its text says "transgender" and "gender reassignment".
     preflight reads every term against every term's titles and search index
     and fails on one that no bill has ever used.
   - EVERY SIDE'S WORD FOR A SUBJECT, ONE LIST. "gun control" and "gun rights"
     return the same bills; so do "pro life" and "pro choice", "gender
     identity" and "biological sex", "trans rights" and "gender ideology",
     "sex change" and "gender affirming care". preflight holds those pairs to
     identical results: if two ever differ, the table has taken a side.
   - WHAT THE READER SEES IS THE BILL'S WORDING. The words typed are never
     shown back as a description. The line under the search box lists the
     terms the bills were searched for, and a bill listed for a word its
     title does not have says which of its own words put it there ("text
     says: lavatory"), so anyone can see why a bill is in the list and argue
     with the list.

   HOW AN ENTRY IS READ. The longest ask is taken first and what it covers is
   not read again. A word or phrase found here is read WHOLE, never as the
   start of a longer word -- that is what stops "trans" being transfer and
   "adu" being adult -- and it stands for the entry's terms instead of
   anything SYN says about it ("teachers" was every school bill of the term,
   321, through SYN). A plural reaches an entry only if the entry lists it:
   "weeds" is aquatic weeds, and was 23 bills about cannabis while the table
   took the s off for itself. A term matches as itself or with an ending. An
   entry marked `also` is the exception, for a word whose older behaviour the
   person ruled on (25 September) and a check holds: "gun" keeps its SYN
   group and still finds the Gunstock Area Commission lower down, "bail"
   still finds the bailiffs, and the entry's terms are added after them.

   THREE THINGS AN ENTRY MAY SAY BESIDES ITS TERMS, each because a bare list
   of terms listed the wrong bills when it was read against the text:
   - `named`: wording that counts where a bill is named or summarised -- its
     title or its analysis -- and not in the body of its text. "gender
     identity" and "sexual orientation" are printed once each wherever a
     statute lists who may not be discriminated against: in a housing voucher
     bill, a zoning bill, a resolution on bearing arms. A bill whose title or
     analysis says them is about them.
   - `with`: a second list, one of which the bill must also say. The four
     vetoed bills the person meant say "lavatory" once, in the text; so do a
     rent registry and a bill on dwellings over water say "bathroom". A
     lavatory AND biological sex is the eight bills. A bill whose TITLE has
     the reader's own word, or a term the entry also lists as an ask, stands
     without it: "restroom" still lists restroom access for truck drivers.
     With `once` beside it, and only then, a single mention in a bill's text
     counts for either list: that is the bathroom and the sports entries,
     and not voter ID, where it listed every absentee ballot bill that
     mentions photo identification in passing.
   - `not`: a title phrase that takes a bill out of what the terms found.
     "digital assets" is what the statutes call cryptocurrency, and the
     Uniform Fiduciary Access to Digital Assets Act is about a dead person's
     email.
   And one that is not about the text at all:
   - `like`: a word of SYN whose group the ask is read as, in a title, as
     if the reader had typed that word ("cops", like "police").

   WHERE A BILL FOUND THIS WAY IS LISTED: after every bill that has the
   reader's own word, and after a bill that has only a longer word it begins
   (looseness, below). "undocumented" lists the two titles that say so first.

   tests/search_cases.json holds real searches to the real bills they must
   and must not return, each named with its title as the record has it. */
const CONCEPTS=[
  // --- gender identity, sex and sexual orientation ---------------------
  // A bill is in whichever of these its own words put it in, whatever it
  // would do: the amendment protecting the right to marry is listed beside
  // the bill removing gender identity from the statutes.
  // Not "basis of sex" alone: it listed the resolution marking the amendment
  // that gave women the vote. Not "pronoun" alone: the analysis of a bill
  // making the register of deeds chapter gender neutral says it. Not "gender
  // dysphoria": a bill on reproductive care says it twice.
  {ask:["lgbtq","lgbt","lgbtqia","glbt","gay","gays","lesbian",
    "lesbians","queer","bisexual","homosexual","homosexuality","gay rights",
    "lgbtq rights","lgbt rights","lgbtq youth","lgbtq kids","lgbtq students",
    "sexual orientation"],
   terms:["homosexual","transsexual","transgender","biological sex","gender transition",
    "gender affirming","gender reassignment","sex reassignment","puberty blocker",
    "puberty blocking","cross sex hormone","alter a minor's gender","gender designation",
    "facilities on the basis of sex","personal identity ideology","names and pronouns",
    "conversion therapy"],
   named:["gender identity","gender expression","sexual orientation","hormone treatment",
    "same sex","same gender","right to marry","civil union","civil marriage"]},
  // Both sides' words are asks here, and return one list: "gender identity"
  // listed 19 bills and "biological sex" 10 while only the first was one.
  {ask:["trans","transgender","transgendered","transsexual","trans rights",
    "transgender rights","trans people","transgender people","trans kids",
    "transgender kids","trans youth","transgender youth","trans women","trans men",
    "nonbinary","non binary","gender identity","gender expression","gender ideology",
    "biological sex","biological male","biological males","biological female",
    "biological females"],
   terms:["transsexual","transgender","biological sex","gender transition","gender affirming",
    "gender reassignment","sex reassignment","puberty blocker","puberty blocking",
    "cross sex hormone","alter a minor's gender","gender designation",
    "facilities on the basis of sex","personal identity ideology","names and pronouns"],
   named:["gender identity","gender expression","hormone treatment"]},
  // No title says bathroom. The bills say "lavatory facilities or locker
  // rooms" in their text, and for four of the eight nowhere else, once.
  // Not "gender identity" in `with`: a 2021 landlord and tenant omnibus
  // counts bathrooms and lists who may not be discriminated against.
  {ask:["bathroom","bathrooms","restroom","restrooms","lavatory","lavatories",
    "bathroom bill","bathroom bills","bathroom ban","bathroom bans","locker room",
    "locker rooms","single sex spaces","women's spaces"],
   terms:["bathroom","restroom","lavatory","locker room"],
   with:["biological sex","basis of sex","transgender"],once:true},
  // Three entries, so that "hormone therapy" is not answered with the
  // surgery bills nor "top surgery" with the hormone bill; the first is all
  // of it, under every name for it.
  {ask:["gender affirming care","gender affirming","trans healthcare","trans health care",
    "transgender healthcare","transgender health care","transition care",
    "gender transition","medical transition","sex change","sex changes",
    "gender reassignment","sex reassignment"],
   terms:["gender transition","gender affirming","gender reassignment","sex reassignment",
    "alter a minor's gender","puberty blocker","puberty blocking","cross sex hormone"],
   named:["hormone treatment"]},
  {ask:["hormone therapy","hormone treatment","hormone treatments","hormones",
    "hormone blockers","puberty blockers","puberty blocker","cross sex hormones","hrt"],
   terms:["puberty blocker","puberty blocking","cross sex hormone","alter a minor's gender",
    "sex reassignment"],
   named:["hormone treatment","hormone therapy"]},
  {ask:["top surgery","bottom surgery","gender surgery","gender surgeries",
    "gender reassignment surgery","sex change surgery","sex reassignment surgery",
    "transgender surgery"],
   terms:["gender reassignment","sex reassignment","gender transition surgery",
    "alter a minor's gender"]},
  // The text of the classification bills covers athletic or sporting
  // competition and their titles do not say so. Sport alone is every bill
  // about a ski area; sport AND one of these is the subject. A 1991 bill
  // titled "relative to women's sports" is listed for those words and not
  // for "trans sports".
  {ask:["trans sports","trans athletes","transgender athletes","transgender sports",
    "trans kids sports","girls sports","girls athletics","women's sports","womens sports",
    "women's athletics","save women's sports","fairness in women's sports"],
   terms:["sport","athletic","athlete"],
   with:["biological sex","basis of sex","transgender"],once:true},
  // `named`, as in the first entry: a form for recording a fetal death asks
  // whether it was the mother's "first marriage or civil union", and that
  // bill was listed under "gay marriage" while these were plain terms.
  {ask:["gay marriage","same sex marriage","same sex marriages","marriage equality",
    "same sex couples","civil unions","civil union","traditional marriage",
    "defense of marriage","definition of marriage"],
   terms:["one man and one woman","definition of marriage"],
   named:["right to marry","same sex","same gender","civil union","civil marriage"]},

  // --- abortion ---------------------------------------------------------
  {ask:["abortion","abortions","abortion ban","abortion bans","abortion rights",
    "abortion access","abortion pill","abortion pills","abortion law","abortion laws",
    "anti abortion","pro life","pro choice","right to life","reproductive rights",
    "reproductive freedom","reproductive health","roe","roe v wade",
    "late term abortion","late term abortions"],
   terms:["abortion","reproductive","pregnancy termination","terminate a pregnancy",
    "termination of the minor's pregnancy","fetal life protection"]},

  // --- firearms ---------------------------------------------------------
  // `also`: "gun" and "firearm" keep their SYN group, and "gun" still finds
  // Gunstock, lower down. Not "background checks": teachers and child care
  // workers have them too, and it listed eight of those bills first.
  // "concealed carry" is here because no bill says "concealed": the bills
  // it means decide where a firearm may be carried. It lists every bill
  // here, the ones with "carry" in the title first (see fit, below).
  {also:true,
   ask:["gun control","gun laws","gun law","gun rights","gun safety","gun violence",
    "gun reform","gun regulation","gun regulations","gun restrictions","gun ban",
    "gun bans","gun owners","gun ownership","guns","gun","firearms","firearm",
    "second amendment","2nd amendment","2a","right to bear arms","concealed carry",
    "open carry","constitutional carry","gun background checks"],
   terms:["gun","firearm","weapon","pistol","rifle","revolver","handgun","shotgun",
    "ammunition","second amendment","bear arms","risk protection order"]},
  // Its own entry: under the firearms one, "red flag law" listed 33 bills
  // with the two it means at 21st and 33rd.
  {ask:["red flag","red flag law","red flag laws","extreme risk protection order",
    "extreme risk protection orders","erpo"],
   terms:["risk protection order","extreme risk protection"]},

  // --- cannabis ---------------------------------------------------------
  // Not "hemp": it is a different crop in the statutes, and a reader who
  // types it gets the bills that say it.
  {ask:["weed","pot","marijuana","cannabis","legal weed","legalize weed","legalizing weed",
    "legalize marijuana","legalizing marijuana","legalize cannabis","legalizing cannabis",
    "legalize pot","legal pot","marijuana legalization","cannabis legalization",
    "recreational marijuana","recreational cannabis","recreational weed","recreational pot",
    "medical marijuana","medical cannabis","thc"],
   terms:["marijuana","cannabis","thc","alternative treatment center"]},
  // "dispensary" is the public's word for what the statute calls an
  // alternative treatment center. Its own entry: under the cannabis one the
  // five bills it means were scattered through 22.
  {ask:["dispensary","dispensaries","marijuana dispensary","marijuana dispensaries",
    "cannabis dispensary","cannabis dispensaries"],
   terms:["alternative treatment center","dispensary"]},

  // --- schools ----------------------------------------------------------
  // Not "adequacy" alone: it listed the adequacy of electricity generation
  // and of access to mental health care.
  {ask:["public education funding","public school funding","education funding",
    "school funding","funding for public schools","funding for schools","education aid",
    "school aid","adequate education","education adequacy","school finance",
    "school funding formula","fair funding","claremont decision","claremont lawsuit",
    "claremont ruling"],
   terms:["education funding","school funding","adequate education","education adequacy",
    "educational adequacy","adequacy grant","adequacy aid","education trust fund",
    "education grant","school building aid","opportunity budget","education financing",
    "education property tax","fund public education","funding public education",
    "aid to school districts","public school expenses"]},
  // Not "voucher" as a term: housing vouchers are vouchers too, and a landlord
  // bill came up for "school choice". A reader who types "vouchers" still gets
  // every title that says so, as their own word. Not "open enrollment" alone:
  // health insurance has open enrollment periods.
  {ask:["school choice","education freedom account","education freedom accounts",
    "education freedom","education savings account","education savings accounts",
    "school voucher","school vouchers","voucher","vouchers","efa","efas"],
   terms:["education freedom account","education freedom savings account","school choice",
    "education savings account","scholarship organization","open enrollment school",
    "school open enrollment","open enrollment in all school districts",
    "charter school and open enrollment","charter schools and open enrollment","efa"]},
  {ask:["homeschool","homeschooling","homeschooled","home school","home schooling",
    "home schooled","homeschoolers"],
   terms:["home education","home school","home schooled"]},
  {ask:["school lunch","school lunches","school meals","school meal","free lunch",
    "free lunches","free school lunch","free school meals","school breakfast","lunch debt"],
   terms:["school lunch","school meal","school breakfast","free and reduced",
    "reduced price","meals to students","breakfast and lunch","meal program",
    "meal balances"]},
  {ask:["book ban","book bans","banned books","banning books","book banning",
    "school library books","library books","obscene books","explicit books",
    "sexually explicit books","inappropriate books","age appropriate books"],
   terms:["public school materials","harmful sexual materials",
    "obscene material by schools","school library"]},
  // The law people call "divisive concepts" and "the CRT ban" is titled the
  // prohibition on teaching discrimination, and before that the right to
  // freedom from discrimination in public workplaces and education.
  {ask:["critical race theory","crt","divisive concepts","divisive concept",
    "divisive concepts law","banned concepts","anti crt","crt ban"],
   terms:["teaching discrimination","divisive concept","freedom from discrimination"]},
  {ask:["dei","diversity equity and inclusion","diversity equity inclusion",
    "diversity and inclusion","diversity training"],
   terms:["dei","diversity training"]},
  // Two entries. "parental rights" is also what family court calls custody
  // ("parental rights and responsibilities"), and those titles have the
  // reader's own words. But "forced outing" and "parental bill of rights"
  // listed them too, 75 across the terms, through the term "parental
  // rights". Those asks have their own entry, without it.
  {ask:["parental rights","parents rights","parent rights","rights of parents"],
   terms:["parental bill of rights","parental rights","parents' bill of rights",
    "parents bill of rights","rights of parents",
    "disclosure by school district employees to parents"]},
  {ask:["parental bill of rights","parents bill of rights",
    "forced outing","outing students","parental notification in schools"],
   terms:["parental bill of rights","parents' bill of rights","parents bill of rights",
    "disclosure by school district employees to parents"]},
  // "teachers" was every title with school, education or student in it, 321,
  // because SYN groups them. The word stands for itself here.
  {ask:["teacher","teachers","educator","educators"],
   terms:["teacher","educator"]},
  // Phrases, because as two words each found bills about something else:
  // "teacher" and "pay" payments to schools, "sex" and "education" biological
  // sex in athletics.
  {ask:["teacher pay","teacher salary","teacher salaries","teacher wages",
    "teacher compensation","educator pay"],
   terms:["teacher compensation","compensation and benefits of teachers"]},
  {ask:["sex education","sex ed","sexual education","sexuality education",
    "sexual health education"],
   terms:["sex education","sexual education","human sexuality"]},
  // A phrase, because as two words "child" and "care" found foster care.
  {ask:["child care","childcare","day care","daycare"],
   terms:["child care","childcare","day care","daycare"]},

  // --- housing ----------------------------------------------------------
  {ask:["adu","adus","accessory dwelling unit","accessory dwelling units",
    "in law apartment","in law apartments","granny flat","accessory apartment"],
   terms:["accessory dwelling","adu"]},
  {ask:["mobile home","mobile homes","trailer park","trailer parks","manufactured home",
    "manufactured homes","manufactured housing"],
   terms:["manufactured housing","manufactured home","mobile home"]},
  {ask:["rent control","rent stabilization","rent cap","rent caps","rent increase",
    "rent increases","rent hikes","rent prices"],
   terms:["rent control","rent increase","monthly rent","rent charged"]},
  // Not "tenancy" alone: a joint tenancy is how two people own a house.
  {ask:["eviction","evictions","evict","landlord","landlords","tenant","tenants",
    "renters","renter","tenant rights","tenants rights","renters rights"],
   terms:["landlord","tenant","eviction","evict","rental housing","termination of tenancy",
    "terminate a tenancy","residential tenancy","residential tenancies",
    "tenancy protections","residential rental","rental properties","rent payments"]},
  {ask:["homeless","homelessness","unhoused","homeless shelter","homeless shelters"],
   terms:["homeless","homelessness","emergency shelter","young adult shelter"]},
  // Not "land use" alone, as a term: a quarter of the titles that say it are
  // about the land use change tax, which is current use taxation.
  {ask:["zoning","zoning laws","zoning reform","land use","planning board","planning boards"],
   terms:["zoning","zoned","downzoning","planning board","parking requirements",
    "land use board","land use regulation","land use control","land use planning",
    "land use decision","planning and land use","governmental land use"]},
  {ask:["affordable housing","workforce housing","housing affordability"],
   terms:["affordable housing","workforce housing","housing champion"]},
  {ask:["short term rental","short term rentals","vacation rental","vacation rentals","airbnb"],
   terms:["short term rental","vacation rental"]},

  // --- taxes ------------------------------------------------------------
  // A phrase, because as two words it found "low-income" beside "tax".
  {ask:["income tax","income taxes","state income tax","personal income tax"],
   terms:["income tax","tax on personal income","interest and dividends tax"]},
  {ask:["sales tax","sales taxes"],
   terms:["sales tax"]},

  // --- immigration ------------------------------------------------------
  // Not "immigration laws" nor "federal immigration" alone: they listed a
  // 2003 resolution on citizenship for veterans and a 2005 bill on labor
  // statutes.
  {ask:["ice","ice agents","287g","deportation","deportations","deport","sanctuary city",
    "sanctuary cities","sanctuary","sanctuary state","immigration enforcement",
    "immigration and customs enforcement"],
   terms:["immigration enforcement","federal immigration authorities",
    "federal immigration program","federal immigration checkpoint",
    "enforcement of immigration laws","enforcement of federal immigration laws",
    "enforcing federal immigration laws","immigration detention","immigration detainer",
    "immigration authorities","immigration and customs enforcement","civil immigration",
    "sanctuary"]},
  // Not "refugees" as an ask: it turned a search with two exact answers into 22.
  {ask:["immigration","immigrant","immigrants","illegal immigrants","illegal immigrant",
    "illegal immigration","illegal aliens","illegal alien","undocumented",
    "undocumented immigrants","undocumented immigrant","migrants","migrant"],
   terms:["immigration","immigrant","noncitizen","non citizen","alien",
    "undocumented immigrant","unlawfully present","refugee","e verify"]},

  // --- elections --------------------------------------------------------
  // Identification AND voting: "photo identification" alone listed photo
  // cards for food stamps and for people leaving prison.
  {ask:["voter id","voter identification","photo id","voter id law","voter id laws"],
   terms:["voter identification","photo identification","proof of identity",
    "voter identity","identification of voter","photographic means of identification",
    "proof of identification"],
   with:["vote","voter","voting","ballot","election"]},
  // "absentee ballot" was 142 bills, every election bill of the term: both
  // words expanded to the whole voting group. The record's word is "absentee".
  {ask:["mail in voting","mail in ballot","mail in ballots","vote by mail","voting by mail",
    "absentee voting","absentee ballot","absentee ballots","absentee","no excuse absentee",
    "early voting"],
   terms:["absentee","early voting"]},
  // The bills that draw the districts are titled "apportioning ...". Not
  // "apportionment" alone: that is also how cooperative school districts
  // split their costs and how the business profits tax divides income.
  {ask:["redistricting","gerrymandering","gerrymander","district maps","redistricting maps"],
   terms:["redistricting","reapportioning","drawing of district boundaries",
    "apportioning state representative districts","apportioning state senate districts",
    "apportioning congressional districts","apportioning executive council districts",
    "apportioning county commissioner districts","apportioning electoral districts",
    "apportionment of state representative districts"]},
  {ask:["term limits","term limit"],
   terms:["term limit","term limitations"]},

  // --- work -------------------------------------------------------------
  {ask:["minimum wage","tipped wage","tipped minimum wage","raise the wage","living wage"],
   terms:["minimum wage","minimum hourly rate","subminimum wage","tipped employees"]},
  // A phrase, so that it is not read as "right" and "work". The bill that
  // is one says so in its text; its title says "join or contribute to a
  // labor union", and that link is the bill's to make, not this table's.
  {ask:["right to work"],
   terms:["right to work"]},
  {ask:["paid family leave","paid family and medical leave","family leave","paid leave"],
   terms:["family and medical leave","paid family","family leave","paid leave"]},

  // --- roads ------------------------------------------------------------
  // Not "intoxicated" alone: it listed possession of a firearm while intoxicated.
  {ask:["drunk driving","drunk drivers","drunk driver","driving drunk","dwi","dui","duis",
    "driving under the influence"],
   terms:["dwi","driving while intoxicated","intoxicated driver","impaired driver",
    "alcohol concentration","under the influence","ignition interlock"]},
  // An inspection AND a vehicle: "safety inspection" alone listed fire
  // inspections of foster homes and the workers' compensation safety program.
  {ask:["car inspection","car inspections","vehicle inspection","vehicle inspections",
    "inspection sticker","inspection stickers","state inspection","auto inspection",
    "annual inspection"],
   terms:["motor vehicle inspection","vehicle inspection","safety inspection",
    "inspection sticker","inspection station","inspection and registration",
    "emission control test"],
   with:["vehicle","motorcycle","automobile"]},
  {ask:["ev","evs","electric car","electric cars","electric vehicle","electric vehicles",
    "ev charging","ev chargers"],
   terms:["electric vehicle","plug in hybrid","charging station","vehicle charging"]},

  // --- health -----------------------------------------------------------
  // "vaccine" alone is left to SYN, which has it with vaccination and
  // immunization. This is the requirement: without it "vaccine mandate" found
  // nothing, and with every vaccine title it found rabies shots for cats.
  {ask:["vaccine mandate","vaccine mandates","vaccine requirement","vaccine requirements",
    "vaccination requirements","vaccine exemption","vaccine exemptions",
    "mandatory vaccination","mandatory vaccines","school vaccines","vaccine choice"],
   terms:["vaccine mandate","mandatory vaccine","vaccine requirement",
    "vaccination requirement","immunization requirement","immunization is required",
    "requiring certain immunizations","vaccine exemption","exemption from immunization",
    "vaccination status","immunization status","mandate vaccination"]},
  // Not "end of life" alone: it listed the disposal of end of life vehicles.
  {ask:["assisted suicide","physician assisted suicide","medical aid in dying",
    "aid in dying","death with dignity","right to die","euthanasia","end of life"],
   terms:["aid in dying","death with dignity","end of life care","end of life decision",
    "end of life choice"]},
  {ask:["vaping","vape","vapes","e cigarettes","e cigarette","juul"],
   terms:["vape","vaping","e cigarette","electronic cigarette","e liquid"]},

  // --- technology and money ---------------------------------------------
  // "ai" is two letters and reads as nothing else; the bills say it in full.
  {ask:["ai","a.i","artificial intelligence","chatbot","chatbots","deepfake","deepfakes",
    "chatgpt"],
   terms:["artificial intelligence","deepfake","synthetic media"]},
  {ask:["social media","tiktok","instagram","facebook"],
   terms:["social media"]},
  {ask:["crypto","cryptocurrency","cryptocurrencies","bitcoin","blockchain"],
   terms:["blockchain","digital currency","digital currencies","digital asset",
    "stable token","cryptocurrency","bitcoin","virtual currency"],
   not:["access to digital assets"]},
  {ask:["casino","casinos","gambling","slot machines","slot machine","slots","betting"],
   terms:["casino","betting","wagering","gambling","charitable gaming",
    "gaming facilities","games of chance","historic horse racing","video lottery",
    "slot machine","keno"]},
  // Sports only: with gambling in it, "sports betting" returned 26 bills about
  // horse racing and video lottery. "gambling" alone still finds those.
  {ask:["sports betting","sports wagering","sports gambling","sportsbook"],
   terms:["sports betting","sports wagering","sports book"]},

  // --- animals, energy and the climate ------------------------------------
  {ask:["animal cruelty","animal abuse","animal welfare","cruelty to animals"],
   terms:["animal cruelty","animal abuse","abuse of animals","cruelty"]},
  // Not "climate" alone: it listed climate control in school buildings and
  // the culture and climate of schools.
  {ask:["climate change","global warming","climate crisis","climate action"],
   terms:["climate change","climate action","climate damage","climate resilience",
    "climate education","climate protection","climate registry","climate initiative",
    "climate corps","climate and health","climate and conservation",
    "climate and environmental","global warming","greenhouse gas","carbon sequestration",
    "carbon pricing","carbon reduction"]},
  // `also`: whether a reader typing "solar" wants the emissions and renewable
  // portfolio bills SYN groups with it is the person's to decide; until then
  // the word finds what it found, and net metering is added.
  {also:true,
   ask:["solar"],
   terms:["solar","net metering","net energy metering","customer generator"]},
  // Its own entry, without the bare word (2 October): "solar panels" listed
  // a ban on solar radiation modification second, and across the terms a
  // school holiday for the solar eclipse. The word alone still finds those.
  {ask:["solar panels","solar panel","solar power","solar energy","solar array",
    "solar arrays","solar farm","solar farms","rooftop solar","net metering"],
   terms:["solar energy","solar panel","solar array","solar power","solar generation",
    "solar project","photovoltaic","net metering","net energy metering",
    "customer generator"]},

  // --- courts and the record ---------------------------------------------
  // `also`: "bail" still finds the bailiffs, lower down.
  {also:true,
   ask:["bail reform","bail","pretrial release"],
   terms:["bail","pretrial release","pretrial detention","pretrial services"]},
  {ask:["death penalty","capital punishment"],
   terms:["death penalty","capital murder"]},
  {ask:["right to know","public records","open records","freedom of information","foia"],
   terms:["right to know","91 a","public records","governmental records"]},

  // --- ADDED AFTER THE TABLE WAS FIRST MEASURED (1 October) ---------------
  // Everything above was scored on fifteen searches nobody had written an
  // entry for, and recovered none of them. These were then written for those
  // searches, from the titles -- so they proved nothing about the next
  // fifteen. What did was reading the bills' own text, below; the entries
  // that are still here are the ones for a word the bills do not use.
  {ask:["drug prices","drug pricing","drug costs","prescription drug prices",
    "prescription prices","prescription costs","cost of prescriptions","pbm","pbms",
    "pharmacy benefit managers"],
   terms:["prescription drug affordability","drug affordability","drug pricing",
    "pharmacy benefit manager","pharmacy benefits manager"]},
  {ask:["food stamps","food stamp","snap","snap benefits","ebt"],
   terms:["snap","supplemental nutrition","supplemental nutritional","food stamp",
    "electronic benefit transfer","ebt"]},
  {ask:["campaign finance","campaign financing","campaign donations","campaign donation",
    "campaign contributions","political donations","money in politics","dark money",
    "super pac","super pacs"],
   terms:["campaign finance","campaign contribution","campaign expenditure",
    "campaign fund","political committee","political contribution",
    "political expenditure"]},
  {ask:["legislator pay","legislators pay","legislator salary","legislator salaries",
    "legislative pay","legislative salary","lawmaker pay","legislator compensation"],
   terms:["legislative salary","legislative compensation","compensation of the legislature",
    "compensation for members of the general court",
    "compensation of members of the legislature"]},
  {ask:["youth detention","juvenile detention","youth detention center","ydc",
    "sununu center","sununu youth center"],
   terms:["youth development center","youth services center","juvenile detention"]},
  {ask:["pornography","porn","pornographic"],
   terms:["pornographic","pornography","obscenity","obscene material"]},
  {ask:["psychedelics","psychedelic","magic mushrooms","shrooms","psilocybin"],
   terms:["psilocybin","psychedelic"]},
  // Not "vessel" alone: a pressure vessel is a boiler.
  {ask:["boating","boaters","boater","boat registration","boater safety"],
   terms:["boat","watercraft","mooring","vessel registration"]},
  {ask:["ems","emt","emts","paramedic","paramedics"],
   terms:["emergency medical services","emergency medical care provider",
    "emergency medical transport","emergency medical technician","ambulance","paramedic"]},
  {ask:["pension","pensions","state pension","state pensions","public pensions","nhrs"],
   terms:["pension","retirement system"]},
  {ask:["data privacy","online privacy","internet privacy","consumer privacy",
    "personal data","data brokers","data broker"],
   terms:["personal data","personal information","expectation of privacy","data broker",
    "biometric"]},
  {ask:["fluoride","fluoridation"],
   terms:["fluoride","fluoridation"]},
  {ask:["license plate readers","license plate reader","license plate scanners",
    "license plate scanner","plate readers","alpr"],
   terms:["number plate scanning","license plate scanning","license plate reader"]},

  // --- FROM THE REVIEW OF THAT TABLE (1 October): everyday words it still
  // missed that the bills never use. The statutes call the gas tax the road
  // toll, an ATV an OHRV, and nobody under 18 a kid.
  // `named`: in a title or an analysis. Read in the text too, "kids" was
  // 183 bills -- every bill that mentions a child twice.
  {ask:["kids","kid"],
   terms:["children"],named:["child","minor","youth","juvenile"]},
  {ask:["atv","atvs","four wheeler","four wheelers","utv","utvs"],
   terms:["ohrv","off highway recreational vehicle","all terrain vehicle"]},
  {ask:["gas tax","gasoline tax","fuel tax"],
   terms:["road toll","motor fuel tax","gasoline tax"]},
  {ask:["scam","scams","scammers"],
   terms:["fraud","fraudulent","deceptive"]},
  {ask:["jury duty"],
   terms:["juror","jury service","jury duty"]},

  // --- FROM THE REVIEW OF THE TEXT INDEX (1 October): four searches on
  // subjects where a wrong answer costs most. None is from a set the search
  // is measured on. "ghost guns" and "gun free zones" are not here: no bill
  // has said the first, and the second is "safe school zone", which is also
  // pocket knives and discipline statistics.
  // As two words "birth control" was one bill, on reporting fetal deaths to
  // the Centers for Disease Control, and "family planning" multi-family
  // housing with a planning board in its analysis.
  {ask:["birth control","contraception","contraceptive","contraceptives","family planning"],
   terms:["contraception","contraceptive","birth control","family planning"]},
  // "pronoun" alone is the grammar of a statute: the register of deeds
  // chapter made gender neutral, a retirement system's "he or she". A
  // pronoun AND one of these is the subject, and one mention counts, since
  // one is all the 2026 bill has.
  {ask:["pronouns","pronoun","preferred pronouns","preferred pronoun","misgendering",
    "deadnaming"],
   terms:["pronoun"],
   with:["gender identity","gender expression","biological sex","transgender",
    "personal identity ideology"],once:true},
  // No bill says "marker". The bills on what a licence or a birth record
  // says say "designation".
  {ask:["gender marker","gender markers","sex marker","sex markers"],
   terms:["gender designation","sex designation"]},
  // Not in SYN beside "ammunition": a word there is also read as the start
  // of a longer one, and "ammonia" would have listed these.
  {ask:["ammo"],
   terms:["ammunition"]},

  // --- FROM THE SECOND REVIEW (2 October): thirty searches nobody had
  // tuned. Each of these is a word a reader types and the record does not
  // use; the terms are what the bills say instead, read out of their titles.
  // 2009 HB 105 "replaces the term voting machines or devices with
  // electronic ballot counting devices", and every bill since says that.
  {ask:["voting machine","voting machines","vote counting machine","vote counting machines",
    "ballot counting machine","ballot counting machines","ballot counting device",
    "ballot counting devices","ballot machines"],
   terms:["ballot counting device","electronic ballot counting","voting machine"]},
  // Half the bills say one and half the other.
  {ask:["telehealth","telemedicine"],
   terms:["telehealth","telemedicine"]},
  // New Hampshire annuls a record; nobody types that.
  {ask:["expungement","expungements","expunge","expunged","expunging"],
   terms:["expungement","expunge","annul","annulment","annulling","annulled"]},
  {ask:["uber","lyft","rideshare","ridesharing","ride share","ride sharing","ride hailing"],
   terms:["transportation network company","transportation network companies","uber",
    "rideshare"]},
  {ask:["silencer","silencers","suppressor","suppressors"],
   terms:["silencing device","suppressor","silencer"]},
  // `like`: the word is read as SYN reads "police" -- law enforcement, peace
  // officers, sheriffs, in a title -- and whole, which a word in SYN is not:
  // there, "cop" would also be the start of "copy" and "copayment", and
  // every word that begins with it would be read as the police.
  {ask:["cops","cop"],like:"police",
   terms:["police"]},
  {ask:["booze"],
   terms:["alcohol","alcoholic","liquor","beer","wine"]},
  // A phrase, so that it is not "child" and "labor": that listed hard labor
  // as a sentence for assaults on children, first.
  {ask:["child labor","child labour"],
   terms:["youth employment","child labor","employment of minors"]},
  {ask:["tax break","tax breaks"],
   terms:["tax exemption","tax credit","tax relief","tax abatement","tax deferral"]},
  // The two taxes a business pays here. As two words it needed "business"
  // beside "tax", and the bills say "business profits tax".
  {ask:["business tax","business taxes"],
   terms:["business profits tax","business enterprise tax","business tax"]},
  // Read whole: as the start of a word "condo" was also "condoms".
  {ask:["condo","condos"],
   terms:["condominium"]},
  // Its own entry: as an ask of the firearms one it listed criminal
  // threatening and air rifles for hunting game. No bill of 2025-2026 says
  // any of these, and the search then lists none, which is the answer.
  {ask:["assault weapons","assault weapon","assault rifle","assault rifles"],
   terms:["assault weapon","semi automatic","semiautomatic","large capacity ammunition"]},
  // What an agency is called for short. `named` and no terms: a department
  // is named in the text of every bill that gives it something to do, and
  // a bill that names it in its title or its analysis is about it.
  {ask:["dmv"],terms:[],named:["division of motor vehicles"]},
  {ask:["dhhs"],terms:[],named:["department of health and human services"]},
  {ask:["dot"],terms:[],named:["department of transportation"]},
  {ask:["des"],terms:[],named:["department of environmental services"]},
  {ask:["doe"],terms:[],named:["department of education"]},
  {ask:["doj"],terms:[],named:["department of justice"]},
  {ask:["puc"],terms:[],named:["public utilities commission"]},
  // Not the whole name: titles print "division for children, youth, and
  // families" with and without the last comma, and no other division is for
  // children.
  {ask:["dcyf"],terms:[],named:["division for children"]},

  // --- FROM THE THIRD REVIEW (2 October): forty searches written blind.
  // Words the record does not use, for bills it has.
  {ask:["ufo","ufos","uap","uaps"],
   terms:["unidentified anomalous"]},
  // The brands; the bills name the class of drug.
  {ask:["ozempic","wegovy","mounjaro","zepbound"],
   terms:["glp 1"]},
  {ask:["ebike","ebikes","e bike","e bikes","electric bike","electric bikes"],
   terms:["electric bicycle","e bike"]}
];
/* THE MARKS A QUESTION IS ASKED WITH, taken off the ENDS of words and nowhere
   else. Only the comma and the hyphen were being removed, so a reader who
   typed the way people type -- "right to know?" -- got 0 bills where "right
   to know" gets 14, and "school funding." got 0 against 33. The question mark
   rode along on the last word: the phrase test looks for " right to know "
   and saw " right to know? ", and the word test then asked the titles for
   /\bknow\?/, which no bill title contains.
   The ends only, because the middle carries meaning here. "91-a:4" is an RSA
   citation and its colon is part of the number -- titles are searched with
   the hyphen already read as a space, so the query must keep the rest of the
   citation intact. "children's" keeps its apostrophe for the same reason: it
   is inside a word, not around one. And this strips a named list of marks
   rather than "anything that is not a-z0-9", which would have eaten the
   final letter of an accented word.
   The plus sign with them (1 October): "lgbtq+ rights" found 2 bills where
   "lgbtq rights" found 19. And a bracket inside a word goes too: "287(g)"
   found nothing where "287g" found 9. */
const EDGEMARK=/^[.?!;:'"“”‘’()\[\]{}…+]+|[.?!;:'"“”‘’()\[\]{}…+]+$/g;
// What was typed, as the words it is read as: lower case, a curly apostrophe
// straightened, commas and hyphens as spaces, marks off the ends of words.
// The table's asks are read the same way, so one spelling there is enough.
const qnorm=s=>String(s||"").toLowerCase().replace(/[‘’]/g,"'").replace(/[,\-]/g," ")
  .split(/\s+/).map(w=>w.replace(EDGEMARK,"").replace(/(\w)[()]+(?=\w)/g,"$1"))
  .filter(Boolean).join(" ");
// A term, as a title is searched: hyphens are spaces.
const cnorm=s=>String(s).toLowerCase().replace(/-/g," ");
const CWORD=Object.create(null),CPHRASES=[];
CONCEPTS.forEach(c=>{
  c.ask=c.ask.map(qnorm);
  c.terms=c.terms.map(cnorm);
  c.named=(c.named||[]).map(cnorm);
  if(c.with)c.with=c.with.map(cnorm);
  if(c.not)c.not=c.not.map(cnorm);
  // What the entry lists both as a word people type and as wording bills use.
  c.plain=[...c.terms,...c.named].filter(t=>c.ask.includes(t));
  c.ask.forEach(a=>{ if(a.includes(" "))CPHRASES.push([a,c]); else CWORD[a]=c; });
});
/* A SYN ENTRY OF TWO WORDS could never fire when typed: the search was split
   into words before SYN was asked, so "law enforcement" searched
   "enforcement" ("law" carries no subject and is skipped) and listed
   building-code enforcement. Thirty-one entries are like that. Two groups
   are switched on here, the two whose results were read (1 October); the
   others stay off until theirs are -- "health care" as a phrase would widen
   to every title with "health" in it. A phrase SYN no longer lists is
   skipped rather than left to stop the page loading, and preflight fails if
   one of these stops being read as a phrase.

   AND EVERY ENTRY NO TITLE HAS EVER USED (2 October). "forever chemicals"
   listed nothing in any term, with "forever chemical" sitting in the PFAS
   group: read as two words it needs a title that says "forever". An entry
   the titles do use ("solid waste", "drinking water") is found as its two
   words. One they never use -- it is in SYN as the public's word for the
   group -- can only be found as the group, so it is read as a phrase: four
   of them, and preflight fails if SYN gains a fifth that is not listed
   here. */
const SYNPHRASES=["mental health","behavioral health","law enforcement",
  "forever chemical","impaired driving","older adult","high speed internet",
  "license plate","number plate"];
SYNPHRASES.forEach(p=>{ if(SYNMAP[p])CPHRASES.push([p,{syn:SYNMAP[p].map(cnorm)}]); });
CPHRASES.sort((a,b)=>b[0].length-a[0].length);
/* A PLURAL IS READ AS ITS SINGULAR, from four letters: "dogs" found only the
   titles with the plural and missed five that say "dog"; "cars", "bees",
   "kids" and "jobs" found little or nothing (1 October). A four-letter word
   just loses its s -- the -ies rule would make "ties" into "ty". Three are
   kept whole because their singular is a different word.
   build_search_index.py has this function too, in Python: the search index
   files a word under what this returns, and preflight runs both over the
   same words and fails if they ever differ. */
const STEMKEEP=new Set(["news","arms","dues"]);
function stem(w){
  if(w.length<4||/(ss|us|is)$/.test(w)||STEMKEEP.has(w))return w;
  if(w.length===4)return w.endsWith("s")?w.slice(0,-1):w;
  if(/ies$/.test(w))return w.slice(0,-3)+"y";
  if(/(xes|ches|shes|sses)$/.test(w))return w.slice(0,-2);
  return w.endsWith("s")?w.slice(0,-1):w;
}
/* A PHRASE OF THE TABLE, TYPED WITH ANOTHER ENDING. "transgender athletes"
   listed eleven bills and "transgender athlete ban" one: the table has the
   plural, and the singular was read as two words. A phrase is the table's
   when each of its words is, read as its singular -- so one spelling of a
   phrase in the table is enough. A single word is still the table's only as
   the table spells it ("weeds" is the plant). */
CPHRASES.forEach(e=>{e.push(e[0].split(" ").map(stem));});
// Where in `words` the phrase `e` is typed, or -1.
function phraseAt(words,stems,e){
  const want=e[2];
  for(let i=0;i+want.length<=words.length;i++){
    let k=0;
    while(k<want.length&&stems[i+k]===want[k])k++;
    if(k===want.length)return i;
  }
  return -1;
}
/* A PLURAL THAT IS NOT MADE WITH AN S. "knife" found nothing in a term with
   a bill titled about "knives", and "woman" not "women": taking the s off
   never reaches these. Each is read as the other, in a title, as a plural is
   read as its singular. Not life and lives, leaf and leaves, half and halves:
   the plural is also a verb, and "leaf" would list every leave of absence. */
const ODDPLURAL=Object.create(null);
[["knife","knives"],["wife","wives"],["wolf","wolves"],["calf","calves"],
 ["shelf","shelves"],["thief","thieves"],["child","children"],["woman","women"],
 ["tooth","teeth"],["goose","geese"],["mouse","mice"]]
  .forEach(([a,b])=>{ODDPLURAL[a]=b;ODDPLURAL[b]=a;});
// "legalize" did not find "legalizing" or "legalization". A verb in -ize or
// -ise is also read without its final e, as the start of a word. Not -ate,
// which was here too: "appropriate" listed 81 bills making appropriations,
// "educate" 316 about education and "moderate" the town moderators.
const VERBEND=/(ize|ise)$/;
/* THE READER'S WORD IN ANOTHER FORM IS STILL THE READER'S WORD (2 October).
   What the table supplies is listed after everything that has the word
   typed, and that is right for wording that is another thing's name: a
   reader who types "eviction" wants the bills that say so before the ones
   titled for landlords. It was wrong for two kinds of term that are the
   word itself:
   - WRITTEN OUT. "dwi" opened on an insurance bill whose analysis mentions
     a spouse's DWI conviction, above every bill titled "driving while
     intoxicated": the letters in an analysis outranked the words in a
     title. A term whose words begin with the letters typed, in order --
     counted with or without the words a search skips, so that "dmv" is the
     division of motor vehicles and "dot" the department of transportation
     -- is the word typed, in full, and a title that has it has the word.
   - WITH ANOTHER ENDING. "eviction" listed a bill titled "notice to evict"
     tenth, under "title says: landlord", below bills on rent payments. A
     one-word term that begins the word typed, or that the word typed
     begins, from four letters, is a form of it: listed as a longer word in
     a title is (see fitAlone), after the bills that have the word and
     before the rest of what the table found.
   Only among the terms of the entry the word is an ask of, so "trans" is
   still not "transfer". spelt() and kin() say which terms of a group are
   which; they are worked out once, when the search is read. */
const initials=ws=>ws.map(w=>w[0]).join("");
function spelt(word,term){
  if(word.includes(" ")||word.length<2||!term.includes(" "))return false;
  const ws=term.split(/[^a-z0-9]+/).filter(Boolean);
  return initials(ws)===word||initials(ws.filter(w=>!STOPSET.has(w)))===word;
}
const kin=(word,term)=>!word.includes(" ")&&!term.includes(" ")&&word!==term
  &&Math.min(word.length,term.length)>=4&&(word.startsWith(term)||term.startsWith(word));
// For each term a group took from the table, how near the word typed it is:
// 0 written out, 1 another ending. Nothing for the rest.
function nearTerms(g,asked){
  const near=new Map();
  for(let i=g.tab;i<g.alts.length;i++){
    const t=g.alts[i];
    if(asked.some(a=>spelt(a,t)))near.set(t,0);
    else if(asked.some(a=>kin(a,t)))near.set(t,1);
  }
  if(near.size)g.near=near;
}
// One entry of the table as the part of a search it stands for. `own` is
// what the reader typed (and its singular); `tab` is where the entry's terms
// begin and `nam` where its `named` terms do.
function conceptGroup(word,own,c){
  const asked=[...new Set(own)];
  // `like`: SYN's group for that word stands beside the reader's own, and
  // is read where a synonym is read -- in a title.
  own=[...new Set([...asked,...(c.like&&SYNMAP[c.like]||[]).map(cnorm)])];
  const alts=[...new Set([...own,...c.terms])];
  const g={word,alts:alts.concat(c.named.filter(t=>!alts.includes(t))),
    tab:own.length,nam:alts.length,exact:true,asked};
  // The reader's own word, where the entry says it counts only in a title
  // or an analysis: typed "gender identity" is read as the table reads it.
  const on=own.filter(o=>c.named.includes(o));
  if(on.length)g.ownNamed=on;
  if(c.not)g.not=c.not;
  // The words of a typed phrase, for the order of what its entry finds.
  if(word.includes(" "))g.parts=word.split(" ").filter(w=>w.length>2&&!STOPSET.has(w));
  // The reader's word is read in a bill's text only where the entry lists it
  // as the bills' own wording too ("abortion", "restroom"): "trans" in a
  // text is the first half of "trans-portation" broken across a line.
  g.plain=c.plain;
  if(c.with){g.with=c.with;g.once=!!c.once;g.stands=[...new Set([...own,...c.plain])];}
  nearTerms(g,asked);
  return g;
}
// The search as groups, every one required: a concept's phrase is one group of
// its terms, each other word a group of its synonyms. In a group, `alts` is
// everything a bill may say; from index `tab` on they are terms the table
// supplied (looseness lists those after the reader's own word); `exact` says
// the reader's word is read whole, never as the start of a longer one.
/* A SEARCH IS READ TO ITS TWELFTH WORD (2 October). Every word typed is a
   part every bill is asked for, and a part is weighed against the others:
   200 words pasted into the box -- a paragraph of a bill, by accident or to
   find it -- stopped the page for 17 seconds in the term and 220 on All
   terms, and a real Chrome offered to kill it. Nobody types a search of
   thirteen subject words, and a pasted title is found by its first twelve
   as surely as by all thirty: so the words that carry a subject are read up
   to MAXWORDS and the rest are not, and the page says so (`cut`, how many
   words were left unread). The words a search skips are not counted. And a
   word is read to its sixtieth letter: the longest any bill has printed is
   half that, and 20,000 letters with no space between them were matched
   against every title as one word. */
const MAXWORDS=12,MAXLETTERS=60;
function queryGroups(raw){
  const every=qnorm(raw).split(" ").map(w=>w.length>MAXLETTERS?w.slice(0,MAXLETTERS):w);
  let cut=every.length,carry=0;
  for(let i=0;i<every.length;i++)
    if(!STOPSET.has(every[i])&&++carry>MAXWORDS){cut=i;break;}
  let q=" "+every.slice(0,cut).join(" ")+" ";
  const asTyped=q.trim();
  const out=[];
  out.cut=every.length-cut;
  let typed=q.split(" ").filter(Boolean),stems=typed.map(stem);
  for(const e of CPHRASES){
    const p=e[0],c=e[1];
    let as=p;
    if(!q.includes(" "+p+" ")){
      const i=typed.length>=e[2].length?phraseAt(typed,stems,e):-1;
      if(i<0)continue;
      as=typed.slice(i,i+e[2].length).join(" ");
    }
    out.push(c.syn?{word:as,alts:[...new Set([as,p,...c.syn])]}
      :conceptGroup(as,[...new Set([as,p])],c));
    q=q.split(" "+as+" ").join(" ");
    typed=q.split(" ").filter(Boolean);stems=typed.map(stem);
  }
  const words=q.split(" ").filter(Boolean);
  const kept=words.filter(w=>!STOPSET.has(w));
  // The plain word before this one, for two words typed that a title writes
  // as one (WRITTEN AS ONE WORD, OR TWO, below).
  let before=null;
  (kept.length||out.length?kept:words).forEach(w=>{
    // The table's word, whole, and only as the table spells it: "weeds" is
    // not "weed". Its singular is still the reader's own word -- "hormones"
    // lost the title that says "hormone products" without it.
    const one=stem(w),c=CWORD[w];
    if(c&&!c.also){ out.push(conceptGroup(w,[w,one],c)); before=null; return; }
    // A word that is itself an entry is not a plural to take the s off: "pfas".
    const g={word:w,alts:[...new Set([w,...expand(SYNMAP[w]?w:one)].map(cnorm))]};
    const odd=ODDPLURAL[w]||ODDPLURAL[one];
    if(odd){g.odd=odd;if(!g.alts.includes(odd))g.alts.push(odd);}
    if(w.length>=7&&VERBEND.test(w)){g.pre=w.slice(0,-1);g.alts.push(g.pre);}
    if(c){
      g.terms=c.terms;
      g.tab=g.alts.length;g.alts=[...new Set([...g.alts,...c.terms])];
      g.nam=g.alts.length;g.alts=g.alts.concat(c.named.filter(t=>!g.alts.includes(t)));
      nearTerms(g,[w,one]);
    }
    if(before){
      const j=before.word+w;
      (before.joins||(before.joins=[])).push(j);
      g.joins=[j];
    }
    before=c?null:g;
    out.push(g);
  });
  // TAGS:BEGIN
  // A tag's word, or a topic's, the whole search or one part of it (tagGroups).
  tagGroups(out,asTyped);
  // TAGS:END
  // The search as typed, the skipped words still in it: a title that says
  // "medical bills" in those words is the one a reader of them wants first
  // (matchScore, below).
  out.typed=asTyped;
  // What a part of a search may not do alone. `solo`: it is the whole search.
  // `rest`: for a search of several parts, what a title must say for each of
  // the others to be in it -- their own words, not the table's (see fitAlone).
  // `peers`: the other parts themselves, kept where copying or printing a
  // group does not follow them round in a circle.
  if(out.length===1)out[0].solo=true;
  else out.forEach(g=>{
    const others=out.filter(x=>x!==g);
    g.rest=others.map(x=>x.alts.slice(0,x.tab!=null?x.tab:x.alts.length));
    Object.defineProperty(g,"peers",{value:others,enumerable:false});
  });
  return out;
}

/* WHERE A WORD MATCHES, AND HOW. Read against the bills 36 searches returned
   (14 September), the irrelevant ones came from four places:
   - the TOPIC label, a broad bucket: "mental health" returned 80 bills --
     ambulance services, the prescription drug board -- whose only link was a
     topic reading "...Mental Health". See THE BILLS' OWN WORDS, below, for
     how a topic counts now and why that search is still not answered by one.
   - a SPONSOR's name read as the start of a word: "bail" found every bill of a
     member named Bailey. A name matched as a whole word after that, and
     since 17 October 2026 matches nothing (A NAME IS NOT WHAT A BILL IS
     ABOUT, below).
   - a SYNONYM read as the start of a word: "alien" found "parental alienation".
     The reader's own word still matches as a start ("educat" finds education),
     but a word this file supplies matches as itself, or with an ending.
   - no order: the 33 bills titled about school funding sat among 74 that only
     share the Education Funding committee. Best match puts the title first.
   And on 1 October, read against 312 searches, from a fifth:
   - an ENDING on a short word makes another word. "ai" with a d is "aid" and
     "car" with a d is "card": "ai" listed 33 bills about aid and air and none
     about artificial intelligence. A word of one or two letters takes a
     plural s and nothing else; one of three letters a plural, and -ed or
     -ing only where English adds them without doubling the last letter
     ("taxing", "towed" -- not "rating", which is not "rat"). In a phrase it
     is the last word that takes the ending. */
const RXW=Object.create(null);
function altRx(term){
  if(RXW[term])return RXW[term];
  const n=term.length-term.lastIndexOf(" ")-1;
  const ends=n<3?"s?":n===3?(/[wxy]$/.test(term)?"(?:s|es|ed|ing|ings)?":"(?:s|es)?")
    :"(?:s|es|ed|d|ing|ings|er|ers|al)?";
  return RXW[term]=new RegExp("\\b"+rxEsc(term)+ends+"\\b");
}
/* The reader's own word, or its singular: matched as the start of a word.
   Not a word the table owns (`exact`). Not a word of one or two letters:
   nothing "ai" or "ev" began was ever what the reader meant. And not the
   singular of a four-letter plural -- "cars" is "car", not "care" and "card";
   the plural itself, as typed, still is.
   One exception, `short`, set by readShort() below, term by term: in a
   term where the search as typed lists nothing, a word of two letters is
   read as a start after all. "special ed" found 21 bills while "ed" began
   "education", and none once a two-letter word had to be a word. */
const typedAlt=(g,alt,term)=>!g.exact&&(alt.length>2||(!!g.short&&g.short.has(term||"")))
  &&!alt.includes(" ")
  &&(alt===g.word||alt===g.pre||(g.word.length>4&&alt===stem(g.word)));
function inText(hay,g,alt,term){ return typedAlt(g,alt,term)?hasTerm(hay,alt):altRx(alt).test(hay); }

/* THE BILLS' OWN WORDS: THE TOPIC, THE ANALYSIS AND THE TEXT (1 October).
   The person: "I want the system to be smart enough to find what a user is
   likely looking for if they don't know the bill number, so that may also
   include the bill text itself or the topic."

   A title is ten words in statutory vocabulary. Of 499 bills a reader who
   had never seen this file wanted from fifty everyday searches, 268 share no
   word with their own title. What says what a bill is about is the bill:
   - its TOPIC, the heading the General Court files it under (or, for an
     archived term, the one this site's model gave it). It is in the index
     already. A single word the reader typed that is a word of the topic's
     name lists the topic's bills: "housing", "elections", "gambling",
     "insurance". Only a single typed word, never a phrase or a synonym (in a
     search of several words, only as fitAlone() says below), and only a topic
     that names ONE subject: "mental health" would be all 118
     bills filed under Public and Mental Health, ambulances and prescription
     prices among them, which is the 14 September finding above and still
     true; and under Welfare/Medicare/Medicaid a Medicare supplement bill is
     not a Medicaid bill. In "Taxes - Local" the subject is "taxes".
   - its ANALYSIS and its TEXT. Those are 16 MB for one term, so the build
     (build_search_index.py) reduces them to site/sidx/<term>.json: for each
     word, the bills it is central to and how central, 1 to 9. A word used
     once in a forty-page budget is not there; a word in the drafters' own
     summary is. The page fetches that file only when somebody searches, and
     hands it to indexAdd(). Until it arrives, and if it never does, the
     search reads titles as it always did.

   WHAT IS READ THERE. The reader's own word, whole, or its singular, and the
   table's terms. Not a synonym SYN supplied: those were chosen for titles,
   and read in the text "law enforcement" listed a bill on smoking in cars,
   whose text says "police" twice. A weight of 0 is a mention that is not
   central, kept for the table's wording only; it counts under an entry's
   `with` and `once`, and nowhere else.

   A SINGLE WORD THE TABLE SUPPLIED IS READ IN THE ANALYSIS, NOT THE TEXT
   UNDER IT. A phrase of the table is specific ("risk protection order",
   "gender reassignment"); a single word is not. Read in the body of a text,
   "gun control" listed a speed enforcement fund (radar guns), two bills on
   single-use bags and one on Selective Service; "abortion" a ban on
   bisphenol A in baby food ("reproductive toxicants"); "illegal immigrants"
   invasive species and five bills on alien insurers; "landlord" balloons
   released into the air. Measured over the 115 judged searches on 1
   October, a single table word found in a text and nowhere else was never
   a bill a search was judged to want, and was six of the bills judged
   wrong. The drafters' analysis is where a bill says what it is about; the
   text is still read for the word the reader typed, and for a single word
   under an entry's `with`, where a second thing must be there too.

   A LONGER WORD THE READER'S BEGINS ("legaliz" and legalization) is found
   there as it is in a title, but only when the word is the whole search:
   "organ donation" listed political donations to organizations. And only
   for a word of six letters or more (2 October). From four, "bail" listed a
   bill on cloud-stored files whose analysis says "bailment", ninth of nine
   under "in the bill's analysis". Read over the 400 commonest words of the
   term's titles, a short word's longer words are mostly other words -- fee
   and feet, card and cardiac, plan and plant, term and terminal, land and
   landlord, post and postpartum -- and a long word's are mostly the word:
   municipal and municipality, license and licensee, establish and
   establishment, citizen and citizenship. Six is where expand(), above,
   already lets a word reach a longer one ("rates" is not "ratepayer"). In a
   TITLE the start of a longer word still counts from any length, lower
   down, as the person ruled ("bail" and the bailiffs).

   IN A SEARCH OF SEVERAL WORDS each must be found, and a word found
   outside the title must stand beside another word of the search there
   (WORDS THAT STAND TOGETHER, below). Until 2 October each could be found
   in a different place, because the index held words and not where they
   stand. Each such bill is listed after every bill whose title has the
   words.

   The file names a bill by its id and is asked for by the bill's term, so a
   stale file can fail to find a bill and cannot find the wrong one.

   WORDS THAT STAND TOGETHER (2 October). "Each may be found in a different
   place" was the paragraph above this one, and it listed bills that are not
   about what was typed: for "medical debt" the consolidation of the health
   and education facilities authority (its analysis mentions the assumption
   of debts); for "small claims" a tariff tax credit for small businesses,
   whose text says "approved claims"; for "child labor" hard labor as a
   sentence for assaults on children. Six of thirty searches nobody had tuned
   put such a bill in the first ten, and in three it was the first or the
   only one. Before the text was read none of them was listed.

   So in a search of several words, a plain word found only in a bill's
   analysis or text counts only where it STANDS BESIDE another word of the
   search there -- next to it, either way round, with nothing between them
   but words that carry no subject ("custody of children"). The file says
   which pairs of words do: under "b", for each bill, five letters a pair
   (pairCode; build_search_index.py makes them and explains why a pair is a
   code and not two words). The word beside it may be any wording of the
   other part: its synonyms, the table's terms, the first or last word of a
   phrase. Read against every judged search (2 October), every bill that was
   wanted and had been found this way has its words together -- "domestic
   violence", "nursing homes", "town meeting", "child custody
   determination" -- and each of the wrong ones above has them apart.

   Not asked of a word the table owns or supplies (that wording is specific
   already), of a typed phrase, nor beside a two-letter word read as a
   start, which is itself a last resort. Nor where every other part of the
   search is the table's and the TITLE has it: a bill titled for the
   right-to-know law is about public records, and "public records request"
   lists it for the requests its text is about, wherever they stand. That
   is not said of a plain word in a title -- "small" in "small businesses"
   settles nothing about "small claims". And a file from before the pairs
   has none: the search then lists less, and nothing wrong. */
const LONGER_FROM=6;
const SIDX=Object.create(null);
let SIDXGEN=0;
function indexAdd(term,data){
  if(!term||!data||data.v!==1||!Array.isArray(data.ids))return false;
  SIDX[term]={ids:data.ids,w:data.w||{},p:data.p||{},
    b:Array.isArray(data.b)?data.b:[],keys:null,near:null};
  SIDXGEN++;
  return true;
}
// Two words that stand together, as the file keeps them: thirty bits of the
// FNV-1a hash of "first second", in five letters. build_search_index.py's
// pair_code() is this, and preflight runs both over the same pairs.
const CODE64=".BCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function pairCode(first,second){
  const s=first+" "+second;
  let h=0x811c9dc5;
  for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),0x01000193)>>>0;
  h=(h^(h>>>30))&0x3fffffff;
  let out="";
  for(let k=24;k>=0;k-=6)out+=CODE64[(h>>>k)&63];
  return out;
}
// One term's pairs, as {code: the bills that have it}. Made the first time a
// search of several words needs it.
function nearMap(X){
  if(X.near)return X.near;
  const m=new Map();
  X.b.forEach((codes,i)=>{
    if(typeof codes!=="string")return;
    for(let j=0;j+5<=codes.length;j+=5){
      const c=codes.slice(j,j+5),at=m.get(c);
      if(at)at.push(X.ids[i]);else m.set(c,[X.ids[i]]);
    }
  });
  return X.near=m;
}
// The keys a word is filed under: itself, its singular, and itself with the
// endings a title match allows. build_search_index.py's word_keys() is this.
function wordKeys(alt){
  const n=alt.length;
  const ends=n<3?[]:n===3?(/[wxy]$/.test(alt)?["ed","ing"]:[]):["ed","d","ing","er","al"];
  return new Set([alt,stem(alt),...ends.map(e=>alt+e)]);
}
// One list of the file as [how far short, in the analysis, the bill's word,
// found by a term this file supplied] per bill id; the best kept.
function readPosts(X,posts,m,base,step,alt,tab,onlyA,once){
  if(!Array.isArray(posts))return;
  let i=0;
  for(const n of posts){
    i+=Math.floor(n/20);
    const w=n%10,inA=n%20>=10;
    if((onlyA&&!inA)||(!w&&!once))continue;
    const d=base+(9-w)*step,id=X.ids[i],cur=m.get(id);
    if(!cur||d<cur[0])m.set(id,[d,inA,alt,tab]);
  }
}
// What one part of a search finds in one term's analyses and texts.
function textHits(g,term){
  const X=SIDX[term];
  if(!X)return null;
  const memo=g._tx||(g._tx={});
  if(memo[term]&&memo[term].X===X)return memo[term].hits;
  const m=new Map(),once=!!g.once;
  g.alts.forEach((alt,i)=>{
    const tab=(g.tab!=null&&i>=g.tab)||!!(g.terms&&g.terms.includes(alt));
    // The reader's own word: as typed, its singular, and the plural that is
    // not made with an s -- "child" is filed under "children" as "dogs" is
    // under "dog".
    const own=g.exact?(!tab&&g.plain.includes(alt))
      :(typedAlt(g,alt)||alt===g.word||alt===stem(g.word)||alt===g.odd);
    if(!own&&!tab)return;                  // a synonym: titles only
    const base=own?0.6:1.6;
    // In the analysis only: wording the entry marks `named`, and any single
    // word this file supplied, unless the entry asks for a second thing as
    // well (`with`). See WHAT IS READ THERE, above.
    const onlyA=(g.nam!=null&&i>=g.nam)||!!(g.ownNamed&&g.ownNamed.includes(alt))
      ||(tab&&!own&&!g.with&&!alt.includes(" "));
    if(alt.includes(" ")){readPosts(X,X.p[alt],m,base,0.04,alt,!own,onlyA,once);return;}
    const keys=wordKeys(alt);
    for(const k of keys)readPosts(X,X.w[k],m,base,0.04,alt,!own,onlyA,once);
    // A longer word the reader's begins, from six letters (A LONGER WORD THE
    // READER'S BEGINS, above).
    if(g.solo&&typedAlt(g,alt)&&alt.length>=LONGER_FROM)
      for(const k of X.keys||(X.keys=Object.keys(X.w)))
        if(k.length>alt.length&&k.startsWith(alt)&&!keys.has(k))
          readPosts(X,X.w[k],m,1.2,0.03,k,true,false,false);
  });
  memo[term]={X,hits:m};
  return m;
}
// Under `with`: the second thing the bill must say, and where it says it.
function withHit(b,g){
  for(const t of g.with)if(altRx(t).test(b.hayT))return ["title",t];
  const X=b.term&&SIDX[b.term];
  if(!X)return null;
  const memo=g._wx||(g._wx={});
  if(!memo[b.term]||memo[b.term].X!==X){
    const m=new Map();
    for(const t of g.with){
      if(t.includes(" "))readPosts(X,X.p[t],m,0,0,t,true,false,g.once);
      else for(const k of wordKeys(t))readPosts(X,X.w[k],m,0,0,t,true,false,g.once);
    }
    memo[b.term]={X,hits:m};
  }
  const h=memo[b.term].hits.get(b.id);
  return h?[h[1]?"analysis":"text",h[2]]:null;
}
// What the reader typed for one part of a search: the word, its singular, a
// verb without its last letter. Not a synonym, nor a term the table supplied.
const ownAlts=g=>g.alts.filter(alt=>!alt.includes(" ")
  &&(typedAlt(g,alt)||alt===g.word||alt===stem(g.word)));
// The keys the file's pairs are made of, for these words: the word and its
// singular, and the word with an ending where some bill of the term is
// filed under that. A phrase stands beside a word by its first or last word.
function pairKeys(X,alts){
  const out=new Set();
  for(const alt of alts){
    const ws=alt.split(" ");
    for(const w of ws.length>1?[ws[0],ws[ws.length-1]]:ws){
      if(!/^[a-z0-9']+$/.test(w))continue;
      const bare=w.replace(/'s$/,"").replace(/'/g,"");
      out.add(bare);out.add(stem(bare));
      for(const k of wordKeys(bare))if(Array.isArray(X.w[k]))out.add(k);
    }
  }
  out.delete("");
  return out;
}
// The bills of one term in whose analysis or text this part of a search
// stands beside another part of it (WORDS THAT STAND TOGETHER, above).
function besideHits(g,term){
  const X=SIDX[term];
  if(!X)return null;
  const memo=g._bx||(g._bx={});
  if(memo[term]&&memo[term].X===X)return memo[term].hits;
  const beside=new Set(),near=nearMap(X);
  const mine=pairKeys(X,ownAlts(g));
  const theirs=pairKeys(X,g.peers.flatMap(o=>o.alts));
  for(const x of mine)for(const y of theirs){
    if(x===y)continue;
    for(const c of [pairCode(x,y),pairCode(y,x)]){
      const at=near.get(c);
      if(at)for(const id of at)beside.add(id);
    }
  }
  memo[term]={X,hits:beside};
  return beside;
}
/* WRITTEN AS ONE WORD, OR TWO, OR WITH A HYPHEN (2 October). Seven titles
   say "E-Z Pass" and only that spelling found them: "ez pass", "ezpass" and
   "e-zpass" each listed nothing in any term. A hyphen is read as a space on
   both sides, so the title was the three words "e z pass" and no joined
   spelling could match. The same letters are one thing however they are
   spaced -- "nonprofit" and "non-profit", "reassessment" and
   "re-assessment", "day care" and "daycare" -- so a title is also read with
   the hyphens taken out of each word of it, and with each two words of it
   that stand together run into one; and two plain words typed next to each
   other are also read as one. A run of two is read only for a word of five
   letters or more, and never across a word the search skips ("in come" is
   not income). */
function joinedTitle(b){
  if(b.hayJ!==undefined)return b.hayJ;
  const h=[],j=[];
  let prev="";
  for(const raw of String(b.title||"").toLowerCase().split(/[^a-z0-9\-]+/)){
    const w=raw.replace(/^-+|-+$/g,"");
    if(!w){prev="";continue;}
    const one=w.replace(/-/g,"");
    if(one!==w)h.push(one);
    if(prev&&!STOPSET.has(prev)&&!STOPSET.has(one)&&!/^\d+$/.test(prev)&&!/^\d+$/.test(one))j.push(prev+one);
    prev=one;
  }
  return b.hayJ=h.length||j.length?{h:" "+h.join(" ")+" ",j:" "+j.join(" ")+" "}:null;
}
function asOne(b,alt){
  const J=joinedTitle(b);
  return !!J&&(altRx(alt).test(J.h)||(alt.length>=5&&altRx(alt).test(J.j)));
}
// TAGS:BEGIN
/* THE TAGS (topics as tags, stages 3 and 4: reports/topics-as-tags-design-
   2026-11.md, sections 5 and 6), SWITCHED OFF UNTIL THE OWNER APPROVES THE
   LIST. build_site_v2 writes them into meta.json only where her registry,
   corrections/tags.json, is in force, and build_pages publishes this file's
   TAGS regions only then; without them every function here does nothing.
   META.tags is the list, each {id, name, group, definition} in the
   registry's own words, which are the only words a page says of a tag
   (design 6.3), and only on a bill's own page and in the Tags filter (the
   owner, 17 November 2026: no card or list shows one); a bill's index row
   carries its tags as places in that list.
   META.tag_words is what a reader may type and where it leads: "tag:ID", or
   "topic:Name" for a word whose subject is a topic ("weed", the topic
   Cannabis), as tag_rules.synonym_table makes it. setTagWords hands both to
   the matcher: app.js when meta.json arrives, find.js for the header search
   and /search. */
let TAGLIST=[],TAGWORDS=new Map();
// A word as the table is looked up: lower case, letters and digits, one space.
const tagKey=w=>String(w||"").toLowerCase().replace(/['‘’]/g,"").replace(/[^a-z0-9+]+/g," ").trim();
function setTagWords(tags,words){
  TAGLIST=Array.isArray(tags)?tags.filter(t=>t&&t.id&&t.name):[];
  TAGWORDS=new Map();
  if(TAGLIST.length&&words&&typeof words==="object")
    for(const w of Object.keys(words))if(tagKey(w))TAGWORDS.set(tagKey(w),String(words[w]));
}
// A bill's tags, by id, in the registry's order; and a tag by its id.
const tagIdsOf=b=>(b&&Array.isArray(b.tags)?b.tags:[]).map(i=>TAGLIST[i]&&TAGLIST[i].id).filter(Boolean);
const tagOf=id=>TAGLIST.find(t=>t.id===id)||null;
// TAGS:END
// TAGS:BEGIN
// Whether a bill is where a word leads: a tag it carries, or its topic.
function tagLeads(b,to){
  const s=String(to||""),i=s.indexOf(":"),k=s.slice(0,i),v=s.slice(i+1);
  return k==="tag"?tagIdsOf(b).includes(v):k==="topic"?String(b.topic||"")===v:false;
}
/* A TAG'S WORD, OR A TOPIC'S, LISTS ITS BILLS (design 6.1; the owner, 17
   November 2026: tags "may replace the synonym matching system by having
   those sorts of synonyms built in but not displayed"). A part of the
   search that is a tag's name or one of the words that lead to it (the
   registry's asks and synonyms) carries where it leads, `to`, and where it
   is the whole search fitAlone lists that tag's bills, or that topic's,
   after every bill whose title says the reader's word and every bill whose
   analysis or text does ("eviction" lists the bills that say it first;
   measured on tests/search_cases.json, 17 November 2026: at a topic's own
   level, 0.5, a tagged bill came above them). Neither a topic nor a tag is said on a
   card, nor the words that led to one (the owner, 30 November 2026).
   The whole word or phrase only, never the start of one, so a large tag is
   not listed for a few letters; and the whole search only, never one word
   of a longer one, where it listed a bill the words found apart ("college
   students voting", tests/search_cases.json). A whole search of several
   words that is one such phrase ("attorney general", "gravel tax") is read
   as that phrase, one part, where it was a part a word. */
function tagGroups(out,typed){
  if(!TAGLIST.length||!TAGWORDS.size)return;
  const whole=tagKey(typed);
  if(out.length>1&&whole.includes(" ")&&TAGWORDS.has(whole)){
    const w=String(typed).trim();
    out.splice(0,out.length,{word:w,alts:[w]});
  }
  if(out.length===1){const to=TAGWORDS.get(tagKey(out[0].word));if(to)out[0].to=to;}
}
// TAGS:END
// The topic's name as searched: what stands before " - ", and nothing at all
// where that names more than one subject.
const topicHay=b=>{
  if(b.hayP!==undefined)return b.hayP;
  const head=String(b.topic||"").toLowerCase().split(" - ")[0];
  return b.hayP=/[,&\/]| and /.test(head)?"":head.replace(/[^a-z0-9']+/g," ");
};
/* HOW FAR SHORT OF THE WORD ITSELF ONE PART OF A SEARCH FALLS ON ONE BILL
   (the person, 25 September: "have direct word matches be at the top of the
   best match sorting"; and 1 October, the order for what the bill's own
   words add). null where the bill does not have the part at all. Otherwise
   [how far short, why, and under `with` the second thing found]:
     0     a word of the title -- the word itself, with one of altRx's
           endings ("guns", "taxes"), one of its synonyms, or the letters
           typed written out in full ("dwi", driving while intoxicated);
     0.5   a word of the topic the bill is filed under;
     0.6 to 0.96   in the analysis or the text, the most central first;
     1     the title has only a longer word the part begins ("bail" and the
           bailiffs, "gun" and the Gunstock Area Commission), or a term of
           the table that is the word with another ending ("eviction" and
           "evict");
     1.2 to 1.5    the analysis or text has only such a longer word;
     1.45  the bill has both things an entry's `with` asks for;
     1.5   the title has none of the reader's words and has one of the terms
           the table (CONCEPTS) stands them for;
     1.6 to 2      the analysis or text has one of those terms;
           (either, a tenth less for each word of a typed phrase that the
           title has: "concealed carry" lists the titles that say "carry"
           before the rest of the firearms entry;)
     2     only a committee's name has it; 3 where that has a longer word.
   Best match orders by the total before anything else, so a bill whose title
   has every word of the search is never listed below one that has only the
   start of one, and a bill the table found is never listed above either.
   A committee's name counts for less than a longer word in the title: that
   is "Best match puts the title first", above, kept. Counted as direct, the
   committee put the 187 bills of 2025-2026 whose only link to "municipal"
   is a committee named for municipal affairs above the 26 whose titles say
   "municipalities".

   A NAME IS NOT WHAT A BILL IS ABOUT (17 October 2026). The person: "Searching
   a representative's name like alice should not show bills sponsored by alice
   wade on the bill search page or the general search page since there's a
   separate filter for searching by rep." Until that day a word of the prime
   sponsor's name counted as a word of the title, and the notes here had grown
   rules to keep it in its place: "bail" was not Rep. Bailey, "weeds" not Rep.
   Weed, "gay" not Rep. Betty Gay's 36 bills on election officers. Every one of
   those rules existed because a name kept answering searches about subjects.
   Now the sponsor and the co-sponsors are matched by nothing typed in the box:
   the Sponsor filter is where a person's bills are found, /search and the
   header list the person themselves, and /bills offers that filter when the
   name typed lists nothing (sponsorHint, below). A bill whose title, topic,
   analysis or text has the word still lists, whoever filed it. */
function fitAlone(b,g){
  let d=4,why=null;
  const out=g.not&&g.not.some(t=>hasTerm(b.hayT,t));
  for(let i=0;i<g.alts.length;i++){
    const alt=g.alts[i];
    if(g.tab!=null&&i>=g.tab){
      // The word typed, written out or with another ending (g.near), is
      // nearer than the rest of what the table supplied.
      const far=g.near&&g.near.has(alt)?g.near.get(alt):1.5;
      if(!out&&d>far&&altRx(alt).test(b.hayT)){d=far;why=far?["title",alt]:null;}
      continue;
    }
    const own=typedAlt(g,alt)||alt===g.word;
    if(altRx(alt).test(b.hayT)||(own&&!g.exact&&asOne(b,alt))){d=0;why=null;break;}
    if(d>1&&inText(b.hayT,g,alt,b.term)){d=1;why=null;}
    if(d>2&&own&&altRx(alt).test(b.hayC)){d=2;why=null;}
    if(d>3&&own&&inText(b.hayC,g,alt,b.term)){d=3;why=null;}
  }
  // Two words typed that the title writes as one: "day care" and daycare,
  // "e zpass" and E-ZPass.
  if(d>0&&g.joins&&g.joins.some(j=>altRx(j).test(b.hayT)||asOne(b,j))){d=0;why=null;}
  // The topic. For a word that is the whole search, a word of the topic's
  // name. In a search of several words a topic stands for one of them only
  // when it is that word and nothing else, and the title has every other:
  // "property taxes" lists a bill titled about real property and filed
  // under Taxes, but "car insurance" listed seventeen health insurance
  // bills (the topic Insurance, and "care" or "carrier" in the title) and
  // "civil rights" a bill on rights in private roads (the topic Civil
  // Actions).
  if(d>0.5&&!g.exact&&!g.word.includes(" ")&&b.topic){
    const t=topicHay(b);
    if(t&&(altRx(g.word).test(t)||(g.word.length>4&&altRx(stem(g.word)).test(t)))
       &&(g.solo||(g.rest&&!/\S\s+\S/.test(t)
          &&g.rest.every(alts=>alts.some(a=>altRx(a).test(b.hayT)))))){d=0.5;why=["topic"];}
  }
  // TAGS:BEGIN
  // Where a tag's word or a topic's leads (tagGroups), for the whole search
  // only, at 1.1: after a bill whose title has the word or a longer word it
  // begins (1) and one whose analysis or text has the word itself (0.6 to
  // 0.96), and before the rest -- a longer word in a text, the table's
  // terms. The tag's id third, where no word found is: nothing is "found"
  // in it.
  if(d>1.1&&g.solo&&g.to&&tagLeads(b,g.to)){
    d=1.1;why=/^tag:/.test(g.to)?["tag","",g.to.slice(4)]:["topic"];}
  // TAGS:END
  if(d>0.6&&b.term){
    const m=textHits(g,b.term),h=m&&m.get(b.id);
    if(h&&h[0]<d&&!(out&&h[3])){d=h[0];why=[h[1]?"analysis":"text",h[3]?h[2]:""];}
  }
  if(d>=4)return null;
  // A bill the table found whose title has words of the phrase typed is
  // listed before one that has none: "concealed carry" is an ask of the
  // whole firearms entry, and the titles that say "carry" come first of it.
  if(d>=1.5&&d<2&&g.parts){
    let n=0;
    for(const w of g.parts)if(altRx(w).test(b.hayT)||altRx(stem(w)).test(b.hayT))n++;
    d-=Math.min(n,3)*0.1;
  }
  if(g.with&&!g.stands.some(t=>altRx(t).test(b.hayT))){
    const second=withHit(b,g);
    if(!second)return null;
    // Two things the bill says together are worth more than one term in a
    // title: listed just ahead of those.
    return [Math.min(d,1.45),why,second];
  }
  return [d,why];
}
/* IN A SEARCH OF SEVERAL WORDS, TWO WEAK FINDINGS ARE NOT A BILL. A longer
   word in the title is a guess at what the reader meant, and so is a word
   that only the topic, the analysis or the text has. One guess a bill is
   listed for, after the bills that have the words. Both together listed nine
   bills on health carriers for "car insurance" -- "care" or "carrier" in the
   title, "insurance" in the analysis -- and tax dollars donated to
   non-profit organizations for "organ donation". So the start of a longer
   title word does not count beside a word found only outside the title.
   Not for a two-letter word read as a start (readShort): that reading is
   itself the last resort of a search that listed nothing.

   THE SAME OF EVERY GUESS (2 October). A committee's name is a guess too.
   "child labor" listed two bills heard by a Labor committee whose text says
   "child". So neither counts beside a word found only outside the title,
   and the two do not count together, unless both are the committee's name
   ("ways means").
   And a two-letter word read as a start counts beside the reader's own
   words, not beside a synonym this file supplied: "student id" listed
   "identifying certain school district offices" (id, identifying; student,
   school).

   NO NAME, AND NO TITLE BEFORE ONE (17 October 2026). From 2 October a
   sponsor's name was read here too -- "senator carson" as Sen. Sharon
   Carson's bills, "tim lang" as Sen. Timothy Lang's -- with "rep" and
   "senator" read as the sponsor's title. The person asked that a name not
   list bills at all (A NAME IS NOT WHAT A BILL IS ABOUT, above), so that
   reading is gone, and "rep" or "senator" is a word like any other.

   And a plain word found only in the analysis or the text counts only
   where it stands beside another word of the search there: WORDS THAT
   STAND TOGETHER, above. */
// A longer word in the title, or a committee's name.
const weakFit=f=>f[0]>=1&&!f[1];
// The title has this part in the reader's own word, not a synonym of it.
const ownInTitle=(b,o)=>ownAlts(o).some(a=>altRx(a).test(b.hayT)||asOne(b,a))
  ||!!(o.joins&&o.joins.some(j=>altRx(j).test(b.hayT)||asOne(b,j)));
// The title has this part of the search, and the part is the table's.
function tableInTitle(b,o){
  if(!o.exact&&o.tab==null)return false;
  const x=fitAlone(b,o);
  return !!x&&(x[1]?x[1][0]==="title":x[0]===0);
}
/* WHAT A PART OF A SEARCH FOUND IN A BILL IS WORKED OUT ONCE. One drawing of
   /bills asks it six times over -- the list, each of four filters' counts,
   the order: on All
   terms that was five seconds a letter on a phone and over half a second on
   a desktop (2 October), three quarters of it the filters' counts asking
   what the list had just been told. fit() and groupWeight() keep their
   answer for each bill on the group itself, for as long as the group is
   read the same way: until more of the bills' text arrives (indexAdd), or
   readShort() changes how a two-letter word is read. */
function recall(g,slot){
  let m=g[slot];
  if(!m||m.gen!==SIDXGEN)m=g[slot]={gen:SIDXGEN,of:new Map()};
  return m.of;
}
function fit(b,g){
  const of=recall(g,"_f");
  let f=of.get(b);
  if(f===undefined){f=fitNow(b,g);of.set(b,f);}
  return f;
}
function fitNow(b,g){
  let f=fitAlone(b,g);
  const peers=g.peers;
  if(!peers)return f;
  const t=b.term||"";
  if(!f)return null;
  if(weakFit(f)){
    const short=!!(g.short&&g.short.has(t));
    for(const o of peers){
      const x=fitAlone(b,o);
      if(!x)continue;
      if(short){
        if(x[0]===0&&!x[1]&&!o.exact&&!ownInTitle(b,o))return null;
        continue;
      }
      if(x[1]&&x[1][0]!=="title")return null;
      if(weakFit(x)&&!(f[0]>=2&&x[0]>=2))return null;
    }
    return f;
  }
  if(!g.exact&&g.tab==null&&!g.word.includes(" ")&&f[1]&&!f[1][1]
     &&(f[1][0]==="analysis"||f[1][0]==="text")){
    const others=peers;
    if(others.length&&!others.some(o=>o.short&&o.short.has(t))
       &&!others.every(o=>tableInTitle(b,o))){
      const beside=besideHits(g,t);
      if(!beside||!beside.has(b.id))return null;
    }
  }
  return f;
}
// 3 in the title, 1 in a committee's name, 0 not at all; and 2.5 where it is
// the topic, the analysis or the text that has it. The sponsor's name is not
// read (A NAME IS NOT WHAT A BILL IS ABOUT, 17 October 2026). A committee's
// name matches only what the reader typed: a synonym found in a committee's
// name ("energy", for "electric vehicles") put a bill about hunting from a
// vehicle in the results.
function groupWeight(b,g){
  const of=recall(g,"_w");
  let w=of.get(b);
  if(w===undefined){w=weightNow(b,g);of.set(b,w);}
  return w;
}
function weightNow(b,g){
  const f=fit(b,g);
  if(!f)return 0;
  if(f[1])return f[1][0]==="title"?3:2.5;
  let w=0;
  for(const alt of g.alts){
    if(inText(b.hayT,g,alt,b.term))return 3;
    if(!(typedAlt(g,alt)||alt===g.word))continue;
    if(w<1&&inText(b.hayC,g,alt,b.term))w=1;
  }
  return w||2.5;
}
function looseness(b,gs){
  let n=0;
  for(const g of gs){const f=fit(b,g);n+=f?f[0]:3;}
  return n;
}
/* HOW MUCH OF A SEARCH A BILL HAS: what best match orders by after
   looseness. 0 where it lacks a part of it. /bills, the header's panel,
   /search and preflight's cases each added this up for themselves, in four
   copies of one sentence; it is one function now, so that they cannot
   differ.
   Each part by where it was found (groupWeight); half a point more where
   the title has the reader's own word and not only a synonym of it; and two
   more where the title has the words of the search in order -- as they were
   typed, the skipped words still in them. "medical bills" is read as
   "medical", which SYN reads as health too: 183 bills, and the one titled
   "payment and dispute resolution for medical bills" was 57th of them (2
   October). */
function matchScore(b,gs){
  let s=0;
  for(const g of gs){
    const w=groupWeight(b,g);
    if(!w)return 0;
    s+=w+(ownInTitle(b,g)?0.5:0);
  }
  const words=gs.map(g=>g.word).join(" "),typed=gs.typed||"";
  if((gs.length>1&&b.hayT.includes(words))
     ||(typed.includes(" ")&&typed!==words&&b.hayT.includes(typed)))s+=2;
  return s;
}
/* HOW MUCH OF THE TITLE IS THE SEARCH: what best match breaks a tie by,
   after looseness and matchScore (16 October 2026, approved by the person
   that day). For a search of one word every bill whose title has it scores
   the same, and the bill number decided: "housing" opened on HB 465, 530,
   572 and 628 -- a revenue transfer, a program, a landlord's vouchers --
   while "relative to manufactured housing" was eighth, and 42 of the
   term's 138 housing bills shared that first place.
   The share is the title's words that carry a subject (not the words a
   search skips) that some part of the search has, over all of them: a word
   counted as often as the title says it, a synonym counted as matchScore
   counts it in a title, a phrase of the search covering each of its words.
   "manufactured housing" is half the search; "increasing the amount of
   revenue transfered from the real estate transfer tax to the affordable
   housing fund" is one word in eleven.
   A part counts as itself or with an ending (altRx), never as the start of
   a longer word: looseness has already put those below, and read as starts,
   "lang" counted every "language" in a title, and "rep" every "report".
   It reads the title and nothing else, so it cannot read an outcome: over
   fourteen searches the Passed and the Died among the first ten stayed near
   the share of each among everything listed. It was measured beside a
   bill's topic, which names a subject for five of the fourteen searches and
   is blind to the rest, and its latest action, which filled the first
   places with Interim Study, whose study hearings come in the autumn -- one
   outcome ranked above another, which the Status sort's own note forbids. */
// altRx's pattern, to find every place a title says it.
const RXSHARE=Object.create(null);
const shareRx=alt=>RXSHARE[alt]||(RXSHARE[alt]=new RegExp(altRx(alt).source,"g"));
// Worked out once for each bill and each reading of a search, as fit() is:
// /bills sorts again for every page of cards scrolled to and every card
// opened, and on All terms "education" lists 4,042 bills.
function titleShare(b,gs){
  const of=gs._share||(gs._share=new Map());
  let s=of.get(b);
  if(s===undefined){s=shareNow(b,gs);of.set(b,s);}
  return s;
}
function shareNow(b,gs){
  const t=String(b.title||"").toLowerCase().replace(/-/g," ");
  // Each word's start and end: "authority's" is one word, as it is read.
  const at=[];
  for(const m of t.matchAll(/[a-z0-9]+(?:['’][a-z]+)*/g))
    if(!STOPSET.has(m[0]))at.push([m.index,m.index+m[0].length]);
  if(!at.length)return 0;
  const said=new Set();
  for(const g of gs){
    // And two words typed that the title writes as one (WRITTEN AS ONE
    // WORD, OR TWO, OR WITH A HYPHEN).
    for(const a of g.joins?g.alts.concat(g.joins):g.alts)
      if(altRx(a).test(t))for(const m of t.matchAll(shareRx(a))){
        const end=m.index+m[0].length;
        at.forEach((w,i)=>{if(w[0]<end&&m.index<w[1])said.add(i);});
      }
  }
  return said.size/at.length;
}
/* A SEARCH THAT LISTS NOTHING. Two things, and neither changes a search
   that lists a bill.

   A WORD OF TWO LETTERS, AS THE START OF A WORD. "special ed" found 21
   bills while "ed" began "education", and none once a two-letter word had
   to be a word -- which is right for "ai" and "ev", where the table has
   the word, and for a search that finds something. It is decided term by
   term: read over every term at once, "special ed" listed one bill, a 2001
   bill on number plates whose sponsor is an Ed, where this term alone
   listed 29. A wider search must never list less. (A sponsor's name lists
   nothing since 17 October 2026; a word of a title can do the same.)

   A WORD NO BILL HAS EVER USED, OFFERED AS THE WORD IT SOUNDS LIKE.
   "medicade" and "fentynal" find nothing. The page then offers the word of
   the bills being searched that sounds the same -- the same consonants in
   the same order, which is what a misspelling by ear keeps -- or, failing
   that, a word one letter away: "Did you mean medicaid?", with how many
   bills that finds. By sound first: "medicade" is one letter from Medicare
   and two from Medicaid, and it is Medicaid that it sounds like.

   IT IS AN OFFER, AND ONLY FOR A WORD THAT IS NOT ONE. For one day
   (1 October) the search was read again by itself, and the page said "no
   bill says incest: showing invest" over 98 bills about investment -- when
   three bills of the term say incest, in texts that are not about it.
   "white" was read as "with", "bible" as "bill", "syria" as "sharia", a
   former senator's name as "house" (2,052 bills), "salem" as "sale". What
   was missing was any way to know a real word from a misspelt one. So:
   - sidx/words.json (build_search_index.py) is every word of five letters
     or more that any bill of any term uses -- title, analysis, text,
     sponsor or committee -- with the names of members and towns. A word in
     it is a word, and is never offered as another. Nor is the start of
     one: "londo" is somebody typing Londonderry. The page fetches the file
     only when a search has listed nothing, and offers nothing without it;
   - a word is never offered as one the search skips ("with", "bill");
   - nothing is done until the reader chooses. A word the bills have never
     used can still be a word -- Haiti, lynching -- and offering "hate" for
     it is a poor guess; listing the hate crime bills under it unasked would
     be a wrong answer. */
const asSaid=w=>w.replace(/ph/g,"f").replace(/c(?=[eiy])/g,"s").replace(/[ckq]/g,"k").replace(/z/g,"s");
function soundKey(w){
  const s=asSaid(w);
  return (s[0]+s.slice(1).replace(/[aeiouyh']/g,"")).replace(/(.)\1+/g,"$1");
}
// Letters added, dropped, changed or swapped with a neighbour, up to `max`.
function lettersApart(a,b,max){
  if(Math.abs(a.length-b.length)>max)return max+1;
  let p2=null,p1=[];
  for(let j=0;j<=b.length;j++)p1[j]=j;
  for(let i=1;i<=a.length;i++){
    const row=[i];
    let low=i;
    for(let j=1;j<=b.length;j++){
      const c=a[i-1]===b[j-1]?0:1;
      row[j]=Math.min(p1[j]+1,row[j-1]+1,p1[j-1]+c);
      if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])row[j]=Math.min(row[j],p2[j-2]+1);
      if(row[j]<low)low=row[j];
    }
    if(low>max)return max+1;
    p2=p1;p1=row;
  }
  return p1[b.length];
}
// The words the bills being searched can be found by, with how many bills:
// what a title says and what the search index files a bill under. Not a word
// the search skips: "white" is two letters from "with".
let VOCAB=null;
function vocabOf(rows){
  if(VOCAB&&VOCAB.rows===rows&&VOCAB.n===rows.length&&VOCAB.gen===SIDXGEN)return VOCAB.list;
  const words=new Map(),add=(w,n)=>{if(w.length>=4&&/^[a-z]+$/.test(w)&&!STOPSET.has(w))
    words.set(w,(words.get(w)||0)+n);};
  const terms=new Set();
  for(const b of rows){
    terms.add(b.term);
    for(const w of b.hayT.split(/[^a-z]+/))add(w,1);
  }
  for(const t of terms){
    const X=SIDX[t];
    if(X)for(const k in X.w)add(k,X.w[k].length);
  }
  VOCAB={rows,n:rows.length,gen:SIDXGEN,list:words};
  return words;
}
/* HOW CLOSE. Read against 182 real words no bill has used and 36 common
   misspellings (1 October): two letters apart is a misspelling only in a
   long word -- "medicade", "fentynal" -- and in a short one it is another
   word (Haiti and hate, Kenya and keno, Amish and amass). And a word spelt
   by ear keeps how it starts: "lynching" is not "launching", nor "proton"
   "portion". So: the first two letters as they sound; then the same sound
   and one letter apart, or two in a word of eight letters or more; or
   another sound and one letter apart ("pention", "morgage"). That offered
   26 of the 36 their word, and 3 of the 182 another (photon as photo; 6
   over every term, Mormon as Morton among them).
   The second letter may differ where the sound is the same (2 October):
   "tabacco" is tobacco, the same consonants in the same order, and was
   offered nothing because its second letter is a vowel spelt by ear. */
function soundsLike(word,rows){
  const key=soundKey(word),said=asSaid(word),head=said.slice(0,2),most=word.length>=8?2:1;
  let best=null;
  for(const [v,n] of vocabOf(rows)){
    const sv=asSaid(v);
    if(sv[0]!==said[0])continue;
    const same=soundKey(v)===key;
    if(!same&&sv.slice(0,2)!==head)continue;
    const far=lettersApart(word,v,same?most:1);
    if(far>(same?most:1)||!far)continue;
    const score=[same?0:1,far,-n];
    if(!best||score[0]<best[0][0]||(score[0]===best[0][0]&&(score[1]<best[0][1]
      ||(score[1]===best[0][1]&&score[2]<best[0][2]))))best=[score,v];
  }
  return best&&best[1];
}
// A part of a search that is one plain word: not the table's, not a phrase.
const plainWord=g=>!g.exact&&g.tab==null&&!g.word.includes(" ")&&/^[a-z]+$/.test(g.word);
// The groups of a search as they are read against these bills. In each term
// where the search as typed lists nothing, a word of two letters is read as
// the start of a word. The groups handed in are the ones handed back.
function readShort(gs,rows){
  const two=gs.filter(g=>plainWord(g)&&g.word.length<3);
  if(!two.length)return gs;
  // What each part found is kept on it (recall, above), and a part's answer
  // turns on how its neighbours are read.
  const forget=()=>gs.forEach(g=>{g._f=g._w=null;});
  two.forEach(g=>{g.short=null;});
  forget();
  const seen=new Set(),found=new Set();
  for(const b of rows){
    const t=b.term||"";
    seen.add(t);
    if(!found.has(t)&&gs.every(g=>fit(b,g)))found.add(t);
  }
  const none=new Set([...seen].filter(t=>!found.has(t)));
  if(none.size){two.forEach(g=>{g.short=none;});forget();}
  return gs;
}
/* Every word any bill has used, and the names of members and towns: what
   build_search_index.py writes as sidx/words.json. A file of another
   version, or one with no words in it, is refused, and nothing is offered. */
let KNOWN=null;
function wordsAdd(data){
  if(!data||data.v!==1||typeof data.words!=="string"||!data.words)return false;
  KNOWN={set:new Set(data.words.split(" ")),starts:new Map()};
  return true;
}
// A word the bills use, or the start of one.
function knownWord(w){
  if(KNOWN.set.has(w)||KNOWN.set.has(stem(w)))return true;
  if(!KNOWN.starts.has(w)){
    let yes=false;
    for(const k of KNOWN.set)if(k.length>w.length&&k.startsWith(w)){yes=true;break;}
    KNOWN.starts.set(w,yes);
  }
  return KNOWN.starts.get(w);
}
/* For a search that lists nothing among these bills: null where there is
   nothing to offer; {need:true} where there may be and the known words have
   not been handed over (wordsAdd); or {q, read, n} -- the search to offer in
   its place, the [word typed, word offered] pairs, and how many of these
   bills it lists. The whole search is read again, so that "vacine mandate"
   is offered as the phrase "vaccine mandate". Only where every term's text
   has been read: the words a bill can be found by are half in that file. */
function spelling(gs,rows){
  const odd=gs.filter(g=>plainWord(g)&&g.word.length>=5&&!rows.some(b=>fit(b,g)));
  if(!odd.length)return null;
  for(const b of rows)if(!b.term||!SIDX[b.term])return null;
  if(!KNOWN)return {need:true};
  const read=[];
  const words=gs.map(g=>{
    if(!odd.includes(g)||knownWord(g.word))return g.word;
    const v=soundsLike(g.word,rows);
    if(v)read.push([g.word,v]);
    return v||g.word;
  });
  if(!read.length)return null;
  const q=words.join(" "),again=readShort(queryGroups(q),rows);
  let n=0;
  for(const b of rows)if(again.every(g=>fit(b,g)))n++;
  return n?{q,read,n}:null;
}
// BILLMATCH:END
// The most parts a search may have and still be offered with one left out.
const FEWER_MOST=6;
// NOTHING FOUND is still an answer with somewhere to go. A search of several
// parts that no bill has all of says which parts do find bills on their own,
// with how many, as searches to run -- rather than a blank page for a reader
// who does not know a bill number and has no other way in.
/* WHAT IS OFFERED IS COUNTED AFTER THE PAGE HAS SAID "NO BILLS MATCH". Each
   offer is a whole search run over every bill -- a word on its own, the
   search with one word left out, the word a misspelling sounds like -- and
   a search of five words is eleven of them. Counted before anything was
   drawn, 200 words pasted into the box stopped the page for 17 seconds, and
   on All terms an ordinary search that listed nothing held it for one to
   two (2 October). So the sentence is drawn at once and the offers are
   counted one at a time, the page free to answer between them, and written
   under it when the last is in. A search typed meanwhile drops them. */
/* A NAME TYPED IN THE BOX IS OFFERED THE SPONSOR FILTER (17 October 2026).
   Since that day a name lists no bill here (A NAME IS NOT WHAT A BILL IS
   ABOUT), and a reader who typed "alice wade" was most likely after her
   bills: an empty list with nowhere to go would read as though she had filed
   nothing. So when the search lists nothing and every word typed belongs to
   the name of a sponsor or co-sponsor of the bills in view, one line offers
   the Sponsor filter for that person, which is where their bills are listed.
   Never when the words also list a bill: the person asked for the line only
   where nothing else matched.
   A word may be the start of a word of the name ("tim", for Timothy Lang)
   so long as another is a whole word of it, the way a name is typed from
   memory. "rep" or "senator" must agree with the chamber the index gives the
   prime sponsor, and a co-sponsor the index gives no chamber is not ruled
   out by it. The three people with the most bills in view at most: a surname
   that more share is for the filter's own name box to narrow. */
const HINT_TITLE=Object.assign(Object.create(null),
  {rep:"Rep.",reps:"Rep.",representative:"Rep.",sen:"Sen.",senator:"Sen."});
const HINT_MOST=3;
// A name's letters as a search reads them: lower case, accents off, a hyphen
// or a full stop a space, and an apostrophe, straight or curly, left out
// (the owner's test, 6 November 2026): a phone types "O’Connor", and some
// readers "OConnor", for the O'Connor the record names.
const hintWords=s=>String(s||"").normalize("NFD").replace(/[̀-ͯ]/g,"")
  .toLowerCase().replace(/['‘’]/g,"").split(/[^a-z0-9]+/).filter(Boolean);
/* WHAT A SPONSOR IS CALLED, AND WHICH ONE (12 November 2026: "in old sessions
   searching for legislators didn't appear to work correctly or allow you to
   search for former legislators"). The bills of 1989 to 1998 name a sponsor by
   the surname the printed bill gave, sometimes an initial before it ("Allen",
   "F. Riley"), with the seat beside it ("Hills 44") and no roster to look the
   person up in: no first name, no party, no member page. Three different
   Allens were one name, so the Sponsor filter listed one "Allen" with the
   bills of all three, and a full name typed from memory ("frank riley") fitted
   no word of "F. Riley". Now a sponsor with no member page and a seat is that
   name and that seat (spKey), as the General Court's own list tells two
   people of one surname apart, and a typed word fits an initial that starts
   it (nameFits). A sponsor with a member page is still their name alone.
   The seat as the record gave it for that term is what each is listed with
   (sponsorShow), their party beside it where the record gives one. */
const SEAT_RE=/\(([^()]*)\)\s*$/;
function spKey(b){
  const n=b.sponsor||"";
  // A 1989-1998 prime sponsor the General Court's record for the bill names
  // (sponsor_person, past_roster.py): their full name is theirs alone, and the
  // seat is kept only for a row still left as printed.
  if(!n||b.sponsor_slug||b.sponsor_party||b.sponsor_person)return n;
  const m=SEAT_RE.exec(b.sponsor_label||"");
  return m&&/\d/.test(m[1])?`${n} (${m[1]})`:n;
}
// The words typed against the words of one name: each is a whole word of it,
// or the start of a longer one, or the first letter of an initial the name
// has; at least one is a whole word (or an initial's name), so "rep" alone
// or "a" is no one's.
function nameFits(want,parts){
  if(!want.some(w=>parts.includes(w)))return false;
  return want.every(w=>parts.includes(w)
    ||(w.length>2&&parts.some(x=>x.length>w.length&&x.startsWith(w)))
    ||(w.length>2&&parts.some(x=>x.length===1&&w.startsWith(x))));
}
// What was typed, read for a name: the title said ("rep", "senator") and the
// words that are not stop words.
function nameWords(q){
  let title="";
  const want=[];
  for(const w of hintWords(q)){
    if(HINT_TITLE[w])title=HINT_TITLE[w];
    else if(!STOPSET.has(w))want.push(w);
  }
  return {title,want};
}
// Whether the title typed agrees with the one a label begins with: a label
// that names none (a sponsor matched to nobody) agrees with any; a
// member-elect's "Rep.-elect" is Rep.
const titleAgrees=(title,label)=>{
  const t=/^(Rep\.|Sen\.)/.exec(String(label||""));
  return !title||!t||t[1]===title;
};
/* A REQUEST'S SPONSOR BY EVERY NAME THE SITE PRINTS FOR THEM (the pre-release
   review of 13 November 2026). The request list spells a sponsor its own way
   ("Lee Nyquist", "Jim Creighton"); the card prints the election's spelling
   ("Lee C. Nyquist") and the page it links to the member's own ("James
   Creighton"), and a name copied off either found none of their requests.
   build_lsrs writes those other names as `sponsor_names`, and a name typed as
   any one of them is the sponsor's: in the box (requestByName), in the offer
   of the Sponsor filter (sponsorHint) and in that filter's own box
   (sponsorFits). Each name is fitted on its own (namesFit), so a word of one
   and a word of another are not a name; and initials alone are no one's, so
   "c" does not list Lee C. Nyquist's requests. */
const sponsorNames=b=>b.sponsor?[b.sponsor,...(b.sponsor_names||[])]:[];
const namesFit=(want,names)=>want.some(w=>w.length>1)&&names.some(n=>nameFits(want,hintWords(n)));
function sponsorHint(q,rows){
  const {title,want}=nameWords(q);
  if(!want.length)return [];
  const who=new Map();
  for(const b of rows||[]){
    for(const name of b.cosp?[b.sponsor,...b.cosp]:[b.sponsor]){
      if(!name)continue;
      const key=name===b.sponsor?spKey(b):name;
      let p=who.get(key);
      if(!p)who.set(key,p={name:key,n:0,label:"",names:[]});
      p.n++;
      for(const x of name===b.sponsor?sponsorNames(b):[name])if(!p.names.includes(x))p.names.push(x);
      if(name===b.sponsor&&!p.label&&b.sponsor_label){
        p.label=String(b.sponsor_label).replace(/\s*\(.*$/,"");
        // Two people of one surname are told apart by their seat.
        if(key!==name)p.label+=` (${key.slice(name.length+2,-1)})`;
      }
    }
  }
  const out=[];
  for(const p of who.values()){
    if(!namesFit(want,p.names))continue;
    if(!titleAgrees(title,p.label))continue;
    out.push(p);
  }
  // A surname the bills give a co-sponsor with no seat is not offered beside
  // the same surname with one: it is one of them, not a third person.
  const lone=out.filter(p=>!p.label&&out.some(q=>q.name.startsWith(p.name+" (")));
  return out.filter(p=>!lone.includes(p))
    .sort((a,b)=>b.n-a.n||(a.name<b.name?-1:a.name>b.name?1:0)).slice(0,HINT_MOST);
}
// A SPONSOR, AS THE SPONSOR FILTER LISTS THEM: the name as the term's record
// has it, with the seat and the party they held then (the row's own label,
// which build_site_v2 writes from the roster for that term), and on All Terms
// the newest term's that names them. A co-sponsor, whom the record gives only
// as a name, and a name the label does not carry, is the name alone.
const SP_LABELS=Object.create(null);
// And a request sponsor's other names (sponsorNames), by the same key, for the
// Sponsor filter's box.
const SP_NAMES=Object.create(null);
function noteSponsors(term,rows){
  const m=SP_LABELS[term]||(SP_LABELS[term]=Object.create(null));
  const o=SP_NAMES[term]||(SP_NAMES[term]=Object.create(null));
  for(const b of rows){
    if(!b.sponsor||!b.sponsor_label)continue;
    const k=spKey(b);
    // A member-elect's title goes with the rest ("Rep.-elect Colin Mitchell (R)",
    // build_lsrs.elect_title): the filter lists the name.
    if(!(k in m))m[k]=String(b.sponsor_label).replace(/^(Rep\.|Sen\.)(-elect)?\s*/,"");
    if(b.sponsor_names&&!(k in o))o[k]=b.sponsor_names;
  }
}
// The terms the Sponsor filter lists: the one in view, or every term and the
// requests on All Terms.
const spTerms=()=>term===ALL_TERMS?((META&&META.terms)||[]).concat(META&&META.requests?[META.requests.term]:[])
  :[term];
function sponsorShow(v){
  for(const t of spTerms()){const l=SP_LABELS[t]&&SP_LABELS[t][v];if(l)return l;}
  return v;
}
function sponsorAlso(v){
  for(const t of spTerms()){const n=SP_NAMES[t]&&SP_NAMES[t][v];if(n)return n;}
  return [];
}
// A REQUEST'S SPONSOR IS FOUND BY NAME IN THE BOX (the owner, 12 November
// 2026: "you can't search by legislator name"). A bill's is not: since 17
// October a name lists no bill, and the Sponsor filter is where a person's
// bills are found (A NAME IS NOT WHAT A BILL IS ABOUT, above). A request has a
// title and a sponsor and nothing else, so for it the name IS the other thing
// to search by, and is read as sponsorHint reads it: every word typed is a
// word of the prime sponsor's name (any the site prints for them,
// sponsorNames) or a co-sponsor's, or the start of one ("bail" is not Rep.
// Bailey: a single word must be a whole word of the name). A request whose
// title has the words lists as it did, as well.
function requestByName(b,q){
  if(!b.lsr)return false;
  const {title,want}=nameWords(q);
  if(!want.length)return false;
  if(namesFit(want,sponsorNames(b))&&titleAgrees(title,b.sponsor_label))return true;
  // A co-sponsor is given as a name alone, so a title typed cannot rule one out.
  return (b.cosp||[]).some(c=>namesFit(want,[c]));
}
// The Sponsor filter for one person, as an address /bills reads (addressList):
// the term kept, the search left out, since the name typed lists nothing.
function sponsorHref(name){
  const p=new URLSearchParams(),terms=(META&&META.terms)||[];
  if(term&&term!==defaultTerm(META))p.set("term",term);
  p.append("sponsor",name);
  return `${BASE}bills?${p.toString()}`;
}
function sponsorHintLine(list){
  if(!list.length)return "";
  const named=p=>esc(p.label||p.name);
  const a=(p,text)=>`<a class="qsponsor" href="${esc(sponsorHref(p.name))}" data-sponsor="${
    esc(p.name)}">${text}</a>`;
  return list.length===1
    ?`<br><br>Looking for bills sponsored by ${named(list[0])}? ${a(list[0],"Use the sponsor filter")}.`
    :`<br><br>Looking for bills sponsored by ${list.map(p=>a(p,named(p))).join(" or ")}? `
      +"Choose one to use the sponsor filter.";
}
/* A FILTER OFFERED FOR ITS NAME, AS YOU TYPE (the person, 24 October 2026:
   "Searching for a topic in the searchbar in the laws page or the bills page
   should show a dropdown if you type in the name of a filter like 'housing'
   asking if you want to view all bills with the housing topics or all bills
   referred to the housing committee, and clicking it will select that filter
   without you having to manually scroll through all the list of topics").

   WHAT MATCHES. The words typed against each filter's name, word by word,
   letters only, case and accents set aside, a plural as its singular (stem),
   and the words that name no subject -- "and", "of", "bill" (STOPSET) --
   left out on both sides. "House" and "Senate" name a chamber, not a
   subject: typed alone they offer nothing, and typed with a subject they
   must be the committee's own -- "senate education" is not House Education
   Funding. A filter is offered where every word typed is a word of its name,
   the last perhaps only begun, three letters at least ("hous" offers
   Housing: the reader is still typing it); or where every word of its name
   was typed, with others besides ("affordable housing" offers Housing). A
   filter already chosen is not offered again, and a bill number or a statute
   offers nothing. A committee or a tag is offered on a solid match only
   (the owner, 18 November 2026: "only with a solid match so that ordinary
   searches don't accidentally have an unrelated dropdown pop-up"): a word
   begun counts for it only where it begins one word of all the term's
   names, so "trans" offers no committee and no tag by name (filterOffers'
   `only`); and on the bill search no filter is offered that would list no
   bill (billOffers).

   WHAT CHOOSING ONE DOES. What ticking it in the list does -- the list
   narrows, its group opens with the tick in it, the address names it -- and
   the words it stands for leave the box, since the filter now says them:
   "housing" leaves the box empty, "affordable housing" leaves "affordable".
   Return without choosing searches the words as it always has.

   A COMBOBOX, WAI-ARIA's pattern, as find.js's address box is (filterCombo):
   the box says it controls the list and whether it is open; the arrow keys
   move through the offers, aria-activedescendant naming the one they are on;
   Return takes it; Escape shuts the list and only the list; a status line
   says how many there are. Each offer is 44px high. The Laws page offers its
   own filters through these same two functions (build_rsa's LANDING_JS). */
const FO_MOST=8,FO_KIND=4,FO_MIN=3,FO_WAIT=150;
const FO_CHAMBER=new Set(["house","senate"]);
const foWords=s=>String(s||"").normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase()
  .replace(/&/g," and ").split(/[^a-z0-9]+/).filter(w=>w&&!STOPSET.has(w));
// A word typed against a word of a name: the same, the same as a singular,
// or -- the last word typed, nothing after it -- the start of it.
function foWord(t,v,open){
  return t===v||stem(t)===stem(v)||(open&&t.length>=FO_MIN&&v.startsWith(t));
}
// How the words typed fit a name: null, or {how, used}. `how` 0 is the name
// itself, 1 the name begun or a part of it, 2 the name among other words;
// `used` the words typed that it stands for.
function foFit(typed,open,name){
  const vs=foWords(name),subj=vs.filter(v=>!FO_CHAMBER.has(v));
  const ts=typed.filter(t=>!FO_CHAMBER.has(t));
  if(!ts.length||!subj.length)return null;
  if(typed.some(t=>FO_CHAMBER.has(t)&&!vs.includes(t)&&vs.some(v=>FO_CHAMBER.has(v))))return null;
  const last=typed.length-1;
  if(ts.every(t=>subj.some(v=>foWord(t,v,open&&t===typed[last]))))
    return {how:ts.length===subj.length&&subj.every(v=>ts.some(t=>foWord(t,v,false)))?0:1,
            used:typed.map((_,i)=>i)};
  const used=[];
  for(const v of subj){
    const i=typed.findIndex((t,j)=>!used.includes(j)&&foWord(t,v,false));
    if(i<0)return null;
    used.push(i);
  }
  typed.forEach((t,i)=>{if(FO_CHAMBER.has(t)&&vs.includes(t))used.push(i);});
  return {how:2,used};
}
// The filters offered for what is typed, best first: each group a filter's
// key, its values as [value, name, count], and `say(name, value)`, the
// offer's words in HTML. Each offer carries `rest`, the words typed that it
// does not stand for. A group with `only`, a Set of the words of every name
// offered beside it (foVocab), is offered on a solid match only: a word
// still being typed counts as begun only where every word of those names it
// begins is one word, or that word made longer ("envir" is Environment's,
// and Environmental's; "trans" begins Transit, Transfer, Transparency and
// Transportation, so offers none of them).
function filterOffers(q,groups){
  const raw=String(q||""),typed=foWords(raw),open=!/\s$/.test(raw);
  if(raw.trim().length<FO_MIN||!typed.length)return [];
  const out=[],last=typed[typed.length-1];
  const several=only=>{const s=new Set();for(const w of only)if(w.startsWith(last))s.add(stem(w));
    return s.size>1&&!Array.from(s).some(a=>Array.from(s).every(b=>b.startsWith(a)));};
  for(const g of groups){
    const found=[],begun=open&&!(g.only&&several(g.only));
    for(const [v,name,n] of g.values||[]){
      const fit=foFit(typed,begun,name);
      if(fit)found.push({key:g.key,v,name,n,how:fit.how,html:g.say(name,v),
        rest:typed.filter((_,i)=>!fit.used.includes(i)).join(" ")});
    }
    found.sort((a,b)=>a.how-b.how||(b.n||0)-(a.n||0)||(a.name<b.name?-1:a.name>b.name?1:0));
    out.push(...found.slice(0,g.most||FO_KIND));
  }
  return out.slice(0,FO_MOST);
}
// The words of filters' names, [value, name, ...] each, put into `only`:
// filterOffers' reading of what a word half typed may begin. A chamber's
// word names no subject, and is left out as foFit leaves it out.
function foVocab(only,values){
  for(const x of values||[])for(const w of foWords(x[1]))if(!FO_CHAMBER.has(w))only.add(w);
  return only;
}
// The box `inp` and a list under it, made a combobox. `o.offers(text)` gives
// the offers, `o.choose(offer)` takes one; Return is the caller's, which asks
// enter() first: true where an offer the arrows are on was taken.
function filterCombo(inp,o){
  const lid=inp.id+"-offers";
  const list=document.createElement("ul");
  list.id=lid;list.className="qoffers";list.hidden=true;
  list.setAttribute("role","listbox");list.setAttribute("aria-label",o.label||"Filters that match");
  const say=document.createElement("span");
  say.className="sr";say.setAttribute("role","status");
  inp.setAttribute("role","combobox");inp.setAttribute("aria-autocomplete","list");
  inp.setAttribute("aria-expanded","false");inp.setAttribute("aria-controls",lid);
  if(inp.parentNode){inp.parentNode.appendChild(list);inp.parentNode.appendChild(say);}
  let rows=[],act=-1,timer=0;
  const draw=()=>{
    list.innerHTML=rows.map((r,i)=>`<li role="option" class="qoffer" id="${lid}-${i}" data-i="${i}"
      aria-selected="${i===act}"><span>${r.html}</span>${r.n!=null
      ?`<span class="c">${Number(r.n).toLocaleString()}</span>`:""}</li>`).join("");
    list.hidden=!rows.length;
    inp.setAttribute("aria-expanded",rows.length?"true":"false");
    if(act>=0){
      inp.setAttribute("aria-activedescendant",`${lid}-${act}`);
      const on=document.getElementById(`${lid}-${act}`);
      if(on&&on.scrollIntoView)on.scrollIntoView({block:"nearest"});
    }else inp.removeAttribute("aria-activedescendant");
  };
  const shut=()=>{clearTimeout(timer);if(rows.length||act>=0){rows=[];act=-1;draw();}say.textContent="";};
  const update=()=>{
    rows=o.offers(inp.value)||[];act=-1;draw();
    say.textContent=!rows.length?"":rows.length===1
      ?"1 filter matches; the down arrow chooses it."
      :`${rows.length} filters match; the down arrow chooses one.`;
  };
  const choose=i=>{const r=rows[i];if(!r)return;shut();o.choose(r);};
  inp.addEventListener("input",()=>{clearTimeout(timer);timer=setTimeout(update,FO_WAIT);});
  inp.addEventListener("keydown",e=>{
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){
      if(!rows.length)update();
      if(!rows.length)return;
      e.preventDefault();
      act=e.key==="ArrowDown"?(act+1)%rows.length:act<=0?rows.length-1:act-1;
      draw();
    }else if(e.key==="Escape"){
      // The list, and not the page's own Escape, nor the box's clearing.
      if(rows.length){e.preventDefault();e.stopPropagation();shut();}
    }else if(e.key==="Tab")shut();
  });
  inp.addEventListener("blur",shut);
  // Pressing an offer keeps the focus in the box, so the box is not left,
  // and the list shut, before the click lands.
  list.addEventListener("mousedown",e=>e.preventDefault());
  list.addEventListener("click",e=>{
    const li=e.target&&e.target.closest&&e.target.closest("[data-i]");
    if(!li)return;
    e.stopPropagation();choose(+li.getAttribute("data-i"));
  });
  return {list,say,update,shut,rows:()=>rows,active:()=>act,
    enter(){if(rows.length&&act>=0){choose(act);return true;}shut();return false;}};
}
// THE BILL SEARCH'S OFFERS: a Topic, a Committee or a Tag of the bills in
// the term, by name, and a Sponsor by theirs where it is certain
// (sponsorOffer); each with the count it would list -- the filters already
// chosen kept, this one added, and the words it does not stand for searched;
// one that would list none is not offered.
// IN THE TERM AN OFFER LANDS IN (the review of 26 October 2026). With a bill
// open on /bills and the picker turned, the list's term waits for the bill to
// be closed (heldTerm), and taking an offer closes it (takeOffer, unfocus):
// the offers were counted and chosen in the open bill's term and landed in
// the held one -- 2023-2024's HB 104 open, 2025-2026 chosen, "housing" offered
// "Topic Housing 62" and "House Special Committee on Housing 9", and they
// listed 117 bills and none. So they are worked out in the held term, as the
// list they lead to will be; `term` is put back at once, since the open bill
// is still looked up in its own (render).
function billOffers(q){
  if(!IDX.length)return [];
  const t=String(q||"").trim();
  if(billNumbers(t)||RSA_SHAPE.test(t))return [];
  const own=term;
  if(heldTerm!==null)term=heldTerm;
  try{
    const inYear=IDX.filter(inTermOf);
    const vals=k=>{const c={};inYear.forEach(b=>facetVals(b,k).forEach(v=>{
      if(v&&!sel[k].has(v))c[v]=(c[v]||0)+1;}));return Object.keys(c).map(v=>[v,v,c[v]]);};
    const topics=vals("topic"),
      // "House No Committee Assignment" is a filter, and no committee.
      committees=vals("committee").filter(x=>!/\bno committee\b/i.test(x[0]));
    // A committee or a tag on a solid match only (the owner, 18 November
    // 2026), against the words of every name the term offers (filterOffers).
    const only=foVocab(foVocab(new Set(),topics),committees);
    // TAGS:BEGIN
    foVocab(only,vals("tag").map(([v])=>[v,(tagOf(v)||{}).name||v]));
    // TAGS:END
    const offers=filterOffers(q,[
      {key:"topic",values:topics,say:offerTopic},
      {key:"committee",values:committees,say:offerCommittee,only}]);
    // TAGS:BEGIN
    tagOffers(q,offers,vals,only);
    // TAGS:END
    const who=sponsorOffer(q,inYear,vals);
    if(who){offers.unshift(who);offers.splice(FO_MOST);}
    for(const o of offers){
      const was=query;
      query=o.rest;sel[o.key].add(o.v);
      try{o.n=IDX.filter(b=>matches(b)).length;}
      finally{sel[o.key].delete(o.v);query=was;}
    }
    // An offer that would list no bill is not made: "campaign finance" is
    // no offer of the Finance committees, whose bills never say "campaign".
    return offers.filter(o=>o.n>0);
  }finally{term=own;}
}
// AN OFFER'S WORDS, in the page's language (lang/<code>.json's bills.offer_*):
// a topic by its name; a committee by the name the header's search gives it
// (find.js, findName), its chamber first and "Committee" after it where the
// name does not already say it -- "House Housing Committee", "House Special
// Committee on Housing"; a person by the title and name their chip carries.
const offerTopic=v=>tr("bills.offer_topic","All bills with the topic <b>{name}</b>",{name:esc(v)});
const offerCommittee=v=>tr("bills.offer_committee","All bills referred to the <b>{name}</b>",
  {name:esc(/\bcommittee\b/i.test(v)?v:`${v} Committee`)});
/* A LEGISLATOR OFFERED BY NAME (the owner, 18 November 2026: "typing in
   their topic, tag, legislator, or committee, will show a dropdown that says
   'All bills filed by Rep. Alice Wade' the same way it does for 'All bills
   with the topic Housing' and it applies the filter for you when you click
   it ... It should only show with a solid match so that ordinary searches
   don't accidentally have an unrelated dropdown pop-up"). The Sponsor filter
   for one person of the term, offered first, in the words their chip
   carries: the row's sponsor_label without the seat and party ("Rep. Alice
   Wade", "Sen. Sharon Carson"), a member-elect's "Rep.-elect" in the
   page's language as a card says it (CARD_ELECT_TITLE), and a sponsor of
   1989-1998 with no member page by the name and seat the filter tells them
   apart by (spKey). Taken as any offer is (takeOffer): the person ticked,
   the box emptied.
   ONLY A SOLID MATCH. What was typed, read as a name is (hintWords), a
   title before it set aside ("rep", "senator", and "elect"), must be
     - the whole of one of the person's names, an initial being no part of
       it ("lee nyquist" is Lee C. Nyquist), or its first two whole words
       or more ("mary jane" of Mary Jane Smith);
     - or, after a title, whole words that begin or end it: "rep packard",
       "senator carson";
   and no other sponsor of the term whose title agrees may have every word
   typed as a whole word of a name of theirs -- find.js's rule for a person
   by their whole name (findClear, 3). ONE WORD WITH NO TITLE IS NEVER A
   NAME, a first name no more than a surname: "skip", "jack", "rich",
   "carol", "jordan", "moore" and "white" are ordinary searches as often as
   they are names, so "alice" alone offers nothing and "alice wade" offers
   Rep. Alice Wade. Nor is a name shared by several. A word still being
   typed is not yet a whole word: "alice wad" offers nothing. null where
   nothing fits. `rows` the term's bills, `vals` billOffers' reading of a
   filter's values in it: only a person the Sponsor filter lists there is
   offered. */
const FO_NAME_SKIP=new Set(["elect"]);
function sponsorOffer(q,rows,vals){
  // A chip's own words pasted in, "Rep. Alice Wade (D - Hills 22)", are the name.
  const raw=String(q||"").replace(/\s*\([^()]*\)\s*$/,"");
  if(raw.trim().length<FO_MIN)return null;
  const typed=hintWords(raw);
  let title="",lead=0;
  while(lead<typed.length&&(HINT_TITLE[typed[lead]]||FO_NAME_SKIP.has(typed[lead]))){
    title=HINT_TITLE[typed[lead]]||title;lead++;}
  const t=typed.slice(lead);
  if(!t.length||(t.length<2&&!title))return null;
  const can=new Set(vals("sponsor").map(x=>x[0]));
  if(!can.size)return null;
  const who=new Map();
  for(const b of rows){
    if(!b.sponsor)continue;
    const k=spKey(b);
    if(!can.has(k))continue;
    let p=who.get(k);
    if(!p)who.set(k,p={k,names:[],label:"",term:""});
    for(const n of sponsorNames(b))if(!p.names.includes(n))p.names.push(n);
    // On All Terms, the newest term's label (sponsorShow).
    if(b.sponsor_label&&(!p.label||String(b.term||"")>p.term)){
      p.term=String(b.term||"");
      p.label=String(b.sponsor_label).replace(/\s*\(.*$/,"")+(k!==b.sponsor?` (${k.slice(b.sponsor.length+2,-1)})`:"");
    }
  }
  // A co-sponsor, listed where "Include co-sponsored bills" is ticked, by name alone.
  for(const k of can)if(!who.has(k))who.set(k,{k,names:[k],label:"",term:""});
  const same=(a,b)=>a.length===b.length&&a.every((w,i)=>w===b[i]);
  const starts=(n,w)=>w.length<=n.length&&w.every((x,i)=>x===n[i]);
  const ends=(n,w)=>w.length<=n.length&&w.every((x,i)=>x===n[n.length-w.length+i]);
  const fits=p=>p.names.some(name=>{
    const n=hintWords(name),bare=n.filter(w=>w.length>1);
    return [n,bare].some(v=>v.length&&(same(t,v)||(t.length>1&&starts(v,t))
      ||(title&&(starts(v,t)||ends(v,t)))));
  });
  const has=p=>p.names.some(name=>{const n=hintWords(name);return t.every(w=>n.includes(w));});
  const agree=[...who.values()].filter(p=>titleAgrees(title,p.label));
  const found=agree.filter(fits);
  if(found.length!==1||agree.some(p=>p!==found[0]&&has(p)))return null;
  const p=found[0];
  const shown=(p.label||p.k).replace(CARD_ELECT_TITLE,(m,h)=>h==="Sen"
    ?tr("elect.title_sen","Sen.-elect"):tr("elect.title_rep","Rep.-elect"));
  return {key:"sponsor",v:p.k,name:shown,n:0,how:0,rest:"",
    html:tr("bills.offer_sponsor","All bills filed by <b>{name}</b>",{name:esc(shown)})};
}
// TAGS:BEGIN
/* THE TAGS' OFFERS (design 6.1): "All bills tagged Attorney General" for a
   tag whose name the words typed begin, as a topic or a committee is
   offered; and first, where the whole search is a word that leads to a tag
   or a topic ("weed": the topic Cannabis), that one, standing for all of
   it. `offers` is billOffers' list, which this adds to, `vals` its
   reading of a filter's values in the term, and `only` the words of the
   term's names: a tag, like a committee, on a solid match only. */
function tagOffers(q,offers,vals,only){
  if(!TAGLIST.length)return;
  const named=t=>tr("bills.offer_tag","All bills tagged <b>{name}</b>",{name:esc(t)});
  const tv=vals("tag").map(([v,_n,c])=>[v,(tagOf(v)||{}).name||v,c]);
  const byName=filterOffers(q,[{key:"tag",values:tv,say:named,only}]);
  const to=TAGWORDS.get(tagKey(q))||"",at=to.indexOf(":"),k=to.slice(0,at),v=to.slice(at+1);
  const first=[];
  if(k==="tag"&&tv.some(x=>x[0]===v)&&!byName.some(o=>o.v===v))
    first.push({key:"tag",v,name:tagOf(v).name,n:0,how:0,html:named(tagOf(v).name),rest:""});
  if(k==="topic"&&vals("topic").some(x=>x[0]===v)&&!offers.some(o=>o.key==="topic"&&o.v===v))
    first.push({key:"topic",v,name:v,n:0,how:0,html:offerTopic(v),rest:""});
  offers.unshift(...first);
  offers.push(...byName);
  offers.splice(FO_MOST);
}
// TAGS:END
// An offer taken, as ticking it in the list would be. Off the list -- a
// bill's own page, a member's, a committee's -- it is taken where the list
// is: /bills with the filter in its address, which /bills reads.
function takeOffer(o){
  if(PAGE||window.GR_STATIC||window.GR_STANDALONE){
    const p=new URLSearchParams(),newest=((META&&META.terms)||[])[0];
    if(window.GR_STANDALONE&&!PAGE&&term&&newest&&term!==newest)p.set("term",term);
    if(o.rest)p.set("q",o.rest);
    p.append(o.key,o.v);
    location.href=BASE+"bills?"+p.toString();
    return;
  }
  if(focused)unfocus(0);
  query=o.rest;$("#q").value=o.rest;clearTimeout(QDRAW);addressSearch(o.rest);
  sel[o.key].add(o.v);openGroups.add(o.key==="party"?"sponsor":o.key);
  render();
}
let OFFERS={key:null,html:""};
function emptyResult(){
  const gs=query.trim()&&!billNumbers(query)?groupsFor(query.trim()):[];
  // While the bills' text is on its way, "no bills match" is not known yet.
  if(gs.length&&textState()==="loading")
    return `<div class="empty">Reading the bills&rsquo; text&hellip;</div>`;
  const inTerm=IDX.filter(inTermOf);
  // The parts: each group of a search of several, or each word of a phrase
  // that was the whole search ("teacher pay" finds nothing this term).
  const words=gs.length>1?gs.map(g=>g.word)
    :gs.length===1&&gs[0].word.includes(" ")?gs[0].word.split(" ").filter(w=>!STOPSET.has(w)):[];
  const key=[query.trim(),term,inTerm.length,TEXTGEN,WORDS].join("\u0001");
  if(OFFERS.key!==key){
    OFFERS={key,html:""};
    const count=q=>{const g2=readShort(queryGroups(q),inTerm);
      return inTerm.filter(b=>g2.every(g=>groupWeight(b,g)>0)).length;};
    let did="",who="";
    const parts=[],fewer=[];
    const jobs=[];
    // A word no bill has ever used, offered as the word it sounds like -- an
    // offer, and never a list drawn in its place (see A SEARCH THAT LISTS
    // NOTHING, above). Only where the search itself lists nothing in the
    // term: a list a filter emptied is not a spelling.
    // And a sponsor's name, offered the Sponsor filter (sponsorHint), under
    // the same condition. A name in the bills is a word and not a
    // misspelling, so it is offered no other word.
    if(gs.length)jobs.push(()=>{
      if(inTerm.some(b=>gs.every(g=>groupWeight(b,g)>0)))return;
      who=sponsorHintLine(sponsorHint(query.trim(),inTerm));
      if(who)return;
      const sp=spelling(gs,inTerm);
      if(sp&&sp.need)wantWords();
      else if(sp)did=`<br><br>Did you mean <button class="link" data-q="${esc(sp.q)}">${
        esc(sp.q)}</button> (${sp.n.toLocaleString()})?`;
    });
    // A search of three words or more, with one of them left out: "college
    // students voting" lists nothing, because the bill on student
    // identification at the polls never says "college", and "students voting"
    // lists it (2 October). Offered like the words on their own, and never
    // drawn in the search's place. For a search of three to FEWER_MOST
    // parts, and not for a pasted paragraph.
    if(gs.length>2&&gs.length<=FEWER_MOST)gs.forEach((g,i)=>jobs.push(()=>{
      const q=gs.filter((x,j)=>j!==i).map(x=>x.word).join(" "),n=count(q);
      if(n)fewer.push([q,n]);}));
    words.forEach(w=>jobs.push(()=>{const n=count(w);if(n)parts.push([w,n]);}));
    const offer=list=>list.map(([w,n])=>
      `<button class="link" data-q="${esc(w)}">${esc(w)}</button> (${n.toLocaleString()})`)
      .join(" &middot; ");
    const step=()=>{
      if(OFFERS.key!==key)return;
      const job=jobs.shift();
      if(job){job();setTimeout(step,0);return;}
      // A name's own line stands alone: "On their own: senator (6)" beside
      // the offer for Sen. Carson was a list of guesses at a search that is
      // already answered.
      // A word on its own as a sentence (the audit of 25 October 2026, S7):
      // "'2027' alone matches 4 bills", where "On their own: 2027 (4)" left
      // a reader to work out what the number in brackets counted.
      OFFERS.html=who||`${did}${fewer.length?`<br><br>Without one word: ${offer(fewer)}`:""}${
        parts.length?`<br><br>${parts.map(([w,n])=>`&lsquo;<button class="link" data-q="${
          esc(w)}">${esc(w)}</button>&rsquo; alone matches ${n.toLocaleString()} bill${
          n===1?"":"s"}`).join(" &middot; ")}`:""}`;
      const at=document.getElementById("offers");
      if(at)at.innerHTML=OFFERS.html;
    };
    setTimeout(step,0);
  }
  // termPhrase() brings its own preposition ("in the 2025-2026 term",
  // "across all terms"), so the "in the" that used to sit here made the
  // sentence read "No bills match in the in the 2025-2026 term." -- or, with
  // the picker on All terms, "in the across all terms". The two callers at
  // the count line pass it bare and were always right; this one doubled it.
  // WHAT IS LEFT TO TRY, AND ONLY THAT (the second review of 7 November
  // 2026): the not-found page's search of every term landed here, with no
  // filter ticked and All Terms chosen, on "Try removing a filter, or a
  // different term".
  const tries=[Object.keys(sel).some(k=>sel[k].size)?"removing a filter":"",
               term!==ALL_TERMS?"a different term":""].filter(Boolean);
  return `<div class="empty">No bills match${words.length?" all of that":""}
    ${esc(termPhrase())}.${gs.cut?` ${CUTNOTE}.`:""}<span id="offers">${OFFERS.html
    }</span>${requestOffer()}${tries.length?`<br><br>Try ${tries.join(", or ")}.`:""}</div>`;
}
/* A REQUEST'S NUMBER, OFFERED ITS LIST (the audit of 25 October 2026, S5:
   "LSR 2027-0002" pasted into the bill search listed nothing, and next
   session's requests were reached only by the term menu). A search that
   reads as a request's number -- "LSR ...", or the requests' own year and a
   number, "2027-0002" -- is offered their list, by its own name, with the
   search kept. Requests stay out of every term's list and count (inTermOf);
   this is one line where none of the term's bills matched. */
function requestOffer(){
  const R=META&&META.requests;
  if(!R||!R.term||term===R.term)return "";
  const m=/^\s*(?:lsr(?![a-z])|(\d{4})\s*-\s*\d)/i.exec(query);
  if(!m||(m[1]&&m[1]!==reqYear()))return "";
  return `<br><br>Looking for a bill request? <button class="link" data-term="${esc(R.term)}">${
    esc(R.label||reqYear()+" Bill Requests")}</button>.`;
}
// Said wherever a search was longer than is read (queryGroups, MAXWORDS).
const CUTNOTE="Only the first twelve words of a search are read";
/* THE BILLS' OWN TEXT, FETCHED WHEN SOMEBODY SEARCHES. site/sidx/<term>.json
   is what build_search_index.py made of the analyses and texts of one term's
   bills (see THE BILLS' OWN WORDS, above). Nobody who only browses the list
   pays for it: it is asked for the first time a search in words is run on a
   term, once, and the list is drawn again when it arrives. On All terms that
   is every term's file. If one cannot be had, that term's bills are found by
   title and topic as before, and the line under the search box says so --
   silence there would read as "nothing in the text". */
const TEXT={};
let TEXTGEN=0,TEXTDRAW=0;
// A member's Votes tab asks for the same files for the terms its search spans
// (`terms`) and draws itself again with `redraw`: the one loader, not a copy.
function wantText(terms,redraw){
  if(!terms){
    const q=query.trim();
    if(!q||billNumbers(q))return;
    terms=term===ALL_TERMS?((META&&META.terms)||[]):[term];
  }
  for(const t of terms){
    if(!t||TEXT[t])continue;
    TEXT[t]="loading";
    fetch(DATA("sidx/"+encodeURIComponent(t)+".json"))
      .then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status)))
      .then(j=>{TEXT[t]=indexAdd(t,j)?"ready":"failed";})
      .catch(()=>{TEXT[t]="failed";})
      .then(()=>{
        TEXTGEN++;
        // One redraw when the last of them is in, not one for each batch
        // that lands together: on All terms that is nineteen files, and on a
        // phone's connection they came in five batches, each drawing all
        // 33,000 bills again for six seconds (2 October). While more are on
        // their way the list is drawn again only if nothing has arrived for
        // a second and a half, so a connection that stalls still shows what
        // it has.
        clearTimeout(TEXTDRAW);
        TEXTDRAW=setTimeout(redraw||(()=>{if(query.trim())render();}),
          textState(terms)==="loading"?1500:40);
      });
  }
}
// "loading" while any term being searched is still on its way, "failed" if
// one could not be had, "ready" otherwise.
function textState(terms){
  terms=terms||(term===ALL_TERMS?((META&&META.terms)||[]):[term]);
  const st=terms.map(t=>TEXT[t]);
  return st.includes("loading")?"loading":st.includes("failed")?"failed":"ready";
}
/* EVERY WORD THE BILLS USE, FETCHED WHEN A SEARCH LISTS NOTHING.
   sidx/words.json is what tells a misspelt word from a real one that no
   bill of this term is about (spelling(), above). It is about 100 KB over
   the wire, so it is asked for once, the first time a search in words
   comes back empty with a word in it that might be a misspelling, and the
   empty result is drawn again when it arrives. If it cannot be had,
   nothing is offered. */
let WORDS="";
function wantWords(){
  if(WORDS)return;
  WORDS="loading";
  fetch(DATA("sidx/words.json"))
    .then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status)))
    .then(j=>{WORDS=wordsAdd(j)?"ready":"failed";})
    .catch(()=>{WORDS="failed";})
    .then(()=>{if(WORDS==="ready"&&query.trim())render();});
}
/* The search as it is read against the bills in view: the groups of
   queryGroups(), with readShort()'s reading of a two-letter word in a term
   where the search lists nothing ("special ed"). Kept until the search, the
   term or what has been fetched changes. */
let QG_KEY=null,QG=[];
function groupsFor(q){
  const key=[q,term,IDX.length,TEXTGEN].join("\u0001");
  if(key!==QG_KEY){QG_KEY=key;QG=readShort(queryGroups(q),IDX.filter(inTermOf));}
  return QG;
}
/* THE LINE UNDER THE SEARCH BOX says what the search did with the words typed,
   and never why a bill is listed (the owner, 30 November 2026, of a search of
   "marriage equality" whose list gave "one man and one woman" as a bill's
   reason: "those sorts of matches that are sensitive should not be given as
   the reason", and then "drop all reasons"). A bill a search found by a word
   that stands in for the reader's simply comes up: no card says so, and no
   word that stood in for theirs is named. The line says when a long search was
   cut to its first words, while the bills' text is still being read, and when
   it could not be. */
function searchHint(gs){
  const state=textState();
  return [gs.cut?CUTNOTE.toLowerCase():"",
    state==="loading"?"reading the bills\u2019 text\u2026"
      :state==="failed"?"the bills\u2019 text could not be read: titles and topics only":""]
    .filter(Boolean).join("; ");
}
// The search's own words, in order, in the title, is the strongest sign
// there is: matchScore() counts it, for this page, the header and /search.
function scoreOf(b){
  return matchScore(b,groupsFor(query.trim()));
}
const $=s=>document.querySelector(s);

let IDX=[],META={},term=null,query="",sortBy="num",sortChosen=false;
// "All Terms" in the picker: every term's bills in one list. A bill number is
// unique only within a term, so in that list a card is not opened in place --
// two HB 1s would share one card's state -- and goes to its own page instead.
const ALL_TERMS="all";
// The terms' bills and not the requests, which are no term's and not bills:
// All Terms fetches META.terms alone, but a reader who had opened the
// requests first found their 302 rows in it as well -- "34,019 bills across
// all terms", 302 more than there are, once the count was always said (the
// review of 8 October 2026).
const inTermOf=b=>(term===ALL_TERMS&&!b.lsr)||!term||!b.term||b.term===term;
// "in the 2027-requests term" is not English and not what that list is, so
// the picker's own label speaks for it: "among the 2027 bill requests". The
// word "bills" the count puts before this is wrong for them too, which is why
// the count asks noun() rather than hard-coding it. THE YEAR IS THE
// REQUESTS' OWN (18 October 2026): meta.json's requests.year, which
// build_lsrs takes from the newest session the requests name; it said "for
// 2027" in a literal, which 2028's requests would have carried.
const reqYear=()=>META.requests?String(META.requests.year||String(META.requests.term||"").slice(0,4)):"";
const termPhrase=()=>term===ALL_TERMS?"across all terms"
  :(META.requests&&term===META.requests.term)?`for ${reqYear()}`
  :`in the ${termDash(term)} term`;
const termNoun=()=>(META.requests&&term===META.requests.term)
  ?"bill requests":"bills";
// The requests still standing: meta's n less the withdrawn (Alice, B1, 7
// November 2026).
const standingRequests=()=>META.requests
  ?Math.max((+META.requests.n||0)-(+META.requests.withdrawn||0),0):0;
// THE BANNER'S WINDOW: on the newest term, while the requests' session is
// still ahead of it, and while any request stands. 2027's requests are
// offered from 2025-2026, and not from 2027-2028 once that is the newest
// term -- the site is then on the session they were for.
const requestsAhead=()=>{
  const terms=META.terms||[];
  return !!(META.requests&&terms.length&&term===terms[0]
    &&+reqYear()>+String(terms[0]).slice(0,4)&&standingRequests()>0);
};
// A bill number is unique within a two-year term and not beyond it, so
// every address for one carries its filing year: the static page has done
// so from the start, and the detail file and this view do now.
// WITHIN THE SELECTED TERM. HB1 exists in every biennium, and finding the
// first row with that number across the whole index served the 2025 bill's
// history under the 2023 bill's heading -- the card said "filed 2023" and the
// body said "introduced on February 20, 2025".
const yearOf=id=>{const b=IDX.find(x=>x.id===id&&(!term||x.term===term))
                       ||IDX.find(x=>x.id===id);
  return b&&b.year?String(b.year):"";};
// The detail cache is keyed the same way, or switching terms hands back the
// bill of the same number that was looked at first.
const dkey=id=>`${yearOf(id)}/${id}`;

// House bills before Senate bills, then numerically. Bill numbers are strings
// like "HB 1442", so a plain string sort puts HB 1000 before HB 99 and mixes
// the chambers together.
// BILLMATCH:BEGIN -- the order bills sort in; see the note above SYN.
const KINDORDER={HB:0,HR:1,HCR:2,CACR:3,SB:4,SR:5,SCR:6,HJR:7,SJR:8};
function billKey(b){
  const m=/^([A-Z]+)\s*(\d+)/.exec(b.id.toUpperCase())||[];
  return [KINDORDER[m[1]] ?? 99, parseInt(m[2]||"0",10)];
}
// BILLMATCH:END
// The same order for two bare bill numbers. A committee's bills, a member's
// and a calendar slot arrive already listed by the build (bill_order.py is
// this key in Python), and these sort them again so that the page never
// depends on the file having done it: those lists have no sort control, and
// as text HB 1003 came before HB 101.
const billCmp=(a,b)=>{const x=billKey({id:String(a||"")}),y=billKey({id:String(b||"")});
  return x[0]-y[0]||x[1]-y[1];};
// A bill has one status and one subject, but it can pass through two
// committees, so a facet value is a list. Sorting the list alphabetically also
// groups it: every House committee, then every Senate one.
function facetVals(b,k){
  // TAGS:BEGIN
  if(k==="tag")return tagIdsOf(b);
  // TAGS:END
  // The Status filter is the chip's category (statusCat), not its word. Not
  // chipOf: a request has no chip, and its own word -- Requested, Filed,
  // Withdrawn -- is its category (13 November 2026).
  if(k==="status")return [statusCat(b)];
  if(k==="type")return [typeOf(b)];
  if(k==="committee")return b.committees||(b.committee?[b.committee]:[]);
  // A SPONSOR IS THE PRIME SPONSOR, AND A CO-SPONSOR ONLY WHERE THE READER
  // TICKS "Include co-sponsored bills" (Alice, 8 November 2026: "by default it
  // should only be prime sponsored bills"). It had been either, always (the
  // person, 12 October 2026). build_site_v2 writes the co-sponsors' names as
  // `cosp`, spelled as the prime sponsor's is; render() puts a chosen
  // sponsor's own bills first.
  if(k==="sponsor")return withCosp&&b.cosp?[spKey(b),...b.cosp]:[spKey(b)];
  if(k==="party")return [partyOfSponsor(b)];
  return [b[k]];
}
// THE PRIME SPONSOR'S PARTY (Alice, 8 November 2026: "filter by the prime
// sponsor's party"), as the record has it for the bill's own term: the row's
// `sponsor_party` is the party the roster gives that person for that term
// (build_site_v2), not the one they hold today -- save 1989-1998, which have
// no roster of the term: there it is their page's where every record of
// them gives that one party, else the one the bill's term's Manual gives
// them where it names one (build_site_v2.early_party, the owner, 15
// November 2026). The party's name as the
// roll calls' legend says it (PARTY_NAME), and "Party not on file" where the
// bill names no sponsor or the record gives the sponsor none. Every bill is
// in exactly one of them, so the options add up to the list.
const partyOfSponsor=b=>PARTY_NAME[String(b.sponsor_party||"").toUpperCase().slice(0,1)||"X"]||"Other party";
// Republicans, then Democrats, then any other by name, then not on file.
const partyCmp=(a,b)=>{const r=v=>v===PARTY_NAME.R?0:v===PARTY_NAME.D?1:v===PARTY_NAME.X?3:2;
  return r(a)-r(b)||String(a).localeCompare(String(b));};
// Each with its party's colour, as the roll calls' legend keys a party (a
// swatch), where a person's chip would be a name a translator must not touch.
const partyShow=v=>{const code=Object.keys(PARTY_NAME).find(k=>PARTY_NAME[k]===v)||"X";
  return `<span class="sw" style="background:${PARTY_COLOR[code]}"></span><span>${esc(v)}</span>`;};
// Whether the bill's PRIME sponsor is one the Sponsor filter has chosen.
const primeChosen=b=>sel.sponsor.has(spKey(b));

// NEWER TERM FIRST, which changes nothing in a list of one term and orders
// the list on All terms: by number, two bills of one number (HB 1 is in
// every term) run newest first; by best match, each term's bills together,
// the newest term's first, under a heading of their own (render, termHead;
// Alice, 8 November 2026), and inside a term in the best match's order
// (sortRows). Without it those came in whichever order the terms' indexes
// happened to arrive, and /search's list of every term's bills (find.js's
// findBills, which orders them this way) could not be the same list (24
// September).
const newerTerm=(a,b)=>{const x=String(a.term||""),y=String(b.term||"");
  return x<y?1:x>y?-1:0;};
function sortRows(rows){
  const by={
    num:(a,b)=>{const x=billKey(a),y=billKey(b);
                return x[0]-y[0] || x[1]-y[1] || newerTerm(a,b);},
    // HIGH TO LOW (the owner, 16 November 2026: "work ascending or descending
    // with bill numbers"): the kinds in the same order (House bills, then the
    // Senate's, then the rest), the numbers inside each the other way, and in
    // All Terms the newer term's first, as low to high has it.
    numdesc:(a,b)=>{const x=billKey(a),y=billKey(b);
                    return x[0]-y[0] || y[1]-x[1] || newerTerm(a,b);},
    recent:(a,b)=>(b.last_action||"").localeCompare(a.last_action||"")
                  || billKey(a)[1]-billKey(b)[1],
    // THE OTHER WAY IN TIME (Alice, 8 November 2026: "a sort option for
    // the other chronological direction"): the same date as "recent", the
    // oldest first, and the same tie by number. A bill with no action
    // recorded has no date to be old by, and comes last either way, as it
    // does in "recent".
    oldest:(a,b)=>(!a.last_action)-(!b.last_action)
                  || (a.last_action||"").localeCompare(b.last_action||"")
                  || billKey(a)[1]-billKey(b)[1],
    // Bills still moving come first, because those are the ones a reader can
    // still do something about -- turn up, sign in, write to the committee.
    // After that the outcomes group together and run alphabetically inside
    // each group. That is a filing order, not a ranking: a bill dying is an
    // outcome, not a failure, and nothing here puts one outcome above another.
    // A group is a category of the Status filter, in its order (In Progress,
    // Passed, Tabled, Interim Study, Died, Withdrawn, Vetoed: the person, 8
    // October 2026), and inside it the bills run by their chip's word and
    // then by their status, as the groups ran before they were categories:
    // Became Law before Adopted by the House, and the Died listed killed
    // with killed and tabled with tabled.
    status:(a,b)=>catCmp(statusCat(a),statusCat(b))
                  || chipCmp(chipOf(a),chipOf(b))
                  || (a.status||"").localeCompare(b.status||"")
                  || billKey(a)[1]-billKey(b)[1],
  }[sortBy]||(()=>0);
  // BEST MATCH: every word of the search as a word of the title or the
  // sponsor's name before the start of a longer one (looseness), then the
  // most of the search in the title, then the sponsor, then the committee
  // (matchScore). Among bills that match equally well (16 October 2026): a
  // bill still moving first, where its title has the search; then the most
  // of the title that is the search (titleShare); and bill number last.
  // "Still moving" is the one category put above another, for the reason
  // the Status sort gives -- a reader can still do something about it -- and
  // nothing else here reads a bill's status: Passed is not put above Died,
  // nor Died above Interim Study. Only where the title has the search, so
  // that a search by a sponsor's name keeps their bills in number order.
  // ON ALL TERMS, A TERM AT A TIME (Alice, 8 November 2026): the newest
  // term's bills first, in that order, then the term before's, each under
  // its heading (render, termHead). The newer term had been a tie-break, so
  // an older term's bill ran in among the newest's wherever it matched
  // better. In one term it decides nothing.
  if(sortBy==="best"){
    const gs=groupsFor(query.trim());
    const lo=new Map(rows.map(b=>[b,looseness(b,gs)]));
    const sc=new Map(rows.map(b=>[b,scoreOf(b)]));
    const sh=new Map(rows.map(b=>[b,titleShare(b,gs)]));
    const live=b=>sh.get(b)>0&&statusCat(b)==="In Progress"?1:0;
    const num=(a,b)=>{const x=billKey(a),y=billKey(b);return x[0]-y[0]||x[1]-y[1];};
    return rows.slice().sort((a,b)=>newerTerm(a,b)||lo.get(a)-lo.get(b)||sc.get(b)-sc.get(a)
      ||live(b)-live(a)||sh.get(b)-sh.get(a)||num(a,b));
  }
  return rows.slice().sort(by);
}
const sel={committee:new Set(),topic:new Set(),sponsor:new Set(),status:new Set(),
           type:new Set(),voteday:new Set(),rsa:new Set(),party:new Set()};
// TAGS:BEGIN
// The tags ticked, by id: inside the Topic group, under its own key (?tag=).
sel.tag=new Set();
// TAGS:END
// THE STATUTE FILTER (the person, 11 October 2026: the RSA search replaces the
// floor vote day filter). A bill's index row carries `rsa`, the chapters and
// sections its own text says it changes (rsa.py), each section's chapter with
// it; a chapter or a section chosen here (rsaGroup, Laws Changed) keeps the
// bills that change it. RSA_SHAPE reads "RSA 91-A:4", "91-a:4" or "91-A"
// alike, in the address (?rsa=) and in the search box.
let rsaText="";
// THE FILTERS AND THE ORDER AN ADDRESS NAMES, ticked as the list would have
// written them (addressList): read when the page loads, and when Back puts a
// list's own entry back (listFromAddress).
function filtersFromAddress(params){
   // Every topic the address names, as addressList writes each one ticked:
   // reading the first alone lost the rest on every Back once Back read the
   // address (the second review of 7 November 2026), and on a reload before.
   for(const pt of params.getAll("topic"))
     if(pt&&(META.topics||[]).includes(pt)) sel.topic.add(pt);
   // TAGS:BEGIN
   // ...and every tag, by its id (?tag=), ignored where meta.json has no such tag.
   for(const w of params.getAll("tag"))if(w&&tagOf(w))sel.tag.add(w);
   if(sel.tag.size)openGroups.add("tag");
   // TAGS:END
   // ...or with a Status or a Bill Type named, the same way: ?status=Passed,
   // ?type=CACR. A status is read through catOfWord, so an address written
   // with a chip's own word -- ?status=Became%20Law, ?status=In%20committee,
   // what the filter offered before 8 October 2026 -- ticks the category
   // that word is now in. Each may be given more than once; a word that is
   // neither a category nor any bill's chip, or letters that are no kind of
   // measure, is ignored like an unknown topic. One that is, and that this
   // term has none of, stays ticked and is offered at none, so the empty
   // list says why.
   for(const w of params.getAll("status")){
     const c=catOfWord(w,IDX); if(c)sel.status.add(c);}
   for(const w of params.getAll("type")){
     const t=String(w||"").trim().toUpperCase();
     if(t&&(TYPE_NAME[t]||IDX.some(b=>typeOf(b)===t)))sel.type.add(t);}
   // ...or from the home page's Latest activity, which shows five rows and
   // hands the rest over here. The sort has to survive the arrival, so
   // sortChosen is set: without it the first render would helpfully put the
   // list back on bill number and the reader would land on the opposite of
   // what they clicked. An unknown value is ignored rather than accepted,
   // because the picker only offers five.
   // ...and the rest of the filters the list itself writes into its address
   // (addressList): a committee, a prime sponsor, a floor vote day, each as
   // the facet names it. Ticked as given; one this term has none of is
   // offered at none, as a status is.
   withCosp=params.get("cosp")==="1";
   for(const k of ["committee","sponsor","voteday","party"])
     for(const w of params.getAll(k)){const v=String(w||"").trim();if(v)sel[k].add(v);}
   // The party is a choice inside the Sponsor group: it opens with it.
   if(sel.party.size)openGroups.add("sponsor");
   {const r=rsaNorm(params.get("rsa")||"");if(r){sel.rsa.add(r);rsaText=r;}}
   const psort=params.get("sort");
   if(psort&&["best","num","numdesc","recent","oldest","status"].includes(psort)){
     sortBy=psort; sortChosen=true;
     const so=$("#sort"); if(so)so.value=psort;
   }
}
// THE LIST BACK AS ITS OWN ENTRY SAYS IT WAS (the reviews of 7 November
// 2026). Back from a bill puts the list's entry back, and that address is
// the whole of the list as it stood: its words where a search was run, its
// term, every filter ticked and an order chosen (addressList writes them
// all). Taking the words alone drew a list nobody saw -- Back twice, from a
// list of HB 1 in 2023-2024 past the bill to /bills?q=HB+703&term=all, drew
// HB 703 in 2023-2024 and wrote that over the entry. Words typed and never
// run are not in an address; where it names none, the words the list was
// left with are in its entry (entryWords), and are taken from there -- the
// box kept whatever a later list had put in it, and Back twice drew those
// words over the first list (the second review of 7 November 2026).
function listFromAddress(){
  const p=new URLSearchParams(location.search);
  const aq=p.get("q"),st=history.state;
  // An entry whose address names no words and holds none is a list of no
  // words (entryWords keeps them wherever there were any).
  const words=aq!==null?aq:(st&&typeof st.words==="string"?st.words:"");
  query=words;$("#q").value=words;
  const t=wantedTerm(META);
  if(t&&t!==term){term=t;forgetCardState();}
  const ys=$("#year"); if(ys)ys.value=term;
  for(const k of Object.keys(sel))sel[k].clear();
  rsaText="";
  sortChosen=false;sortBy="num";
  const so=$("#sort"); if(so)so.value=sortBy;
  filtersFromAddress(p);
}
const RSA_SHAPE=/^\s*(?:rsa\s*)?(\d{1,3}(?:-[a-z]{1,2})?)(?:\s*:\s*([0-9]{1,4}(?:\.[0-9]{1,2})?(?:-[a-z0-9]{1,4})?))?\s*$/i;
/* A LAW CITED TO ITS PARAGRAPH (the owner's test, 6 November 2026): "RSA
   91-A:4 IV" and "91-A:4, IV" found nothing, while "91-A:4" listed the bills
   that change it. Bills are indexed to the section, so a paragraph after
   one -- IV, "(iv)", "IV(a)", with or without a comma -- is read as the
   section. find.js's findLaw reads it the same way (RSA_PARAGRAPH there). */
const RSA_PARAGRAPH=/^(\s*(?:rsa\s*)?\d{1,3}(?:-[a-z]{1,2})?\s*:\s*[0-9]{1,4}(?:\.[0-9]{1,2})?(?:-[a-z0-9]{1,4})?)\s*(?:,\s*)?(?:\(?[ivxlc]+\)?|\([a-z0-9]{1,4}\))(?:\s*\([a-z0-9]{1,4}\))*\s*$/i;
function rsaNorm(t){const m=RSA_SHAPE.exec(String(t||"").replace(RSA_PARAGRAPH,"$1"));return m?m[1].toUpperCase()+(m[2]?":"+m[2].toLowerCase():""):"";}
function rsaHas(b,want){return (b.rsa||[]).includes(want);}
// The statute a search names, worked out once for the search and not again
// for each bill matches() is asked about (the review of 7 November 2026).
let RSAQ_OF=null,RSAQ="";
function rsaOfQuery(q){if(q!==RSAQ_OF){RSAQ_OF=q;RSAQ=rsaNorm(q);}return RSAQ;}
// A CHAPTER'S ADDRESS, AS build_rsa.chapter_path WRITES IT (the sitemap
// audit, 16 October 2026): RSA 404's page is a folder's index.html, which the
// host serves at the address with a slash and redirects to from the one
// without. LAW_FOLDERS is build_rsa.FOLDER_CHAPTERS, and preflight holds the
// two to each other. Every chapter address this file draws comes from here.
const LAW_FOLDERS=["404"];
function lawPath(ch,sec){const s=String(ch).toLowerCase();
  return "/laws/"+s+(LAW_FOLDERS.includes(s)?"/":"")+(sec?"#s"+sec:"");}
function rsaHref(a){const p=a.split(":");return lawPath(p[0],p[1]);}
// WHETHER THE LISTED TERM'S BILLS SAY WHICH LAWS THEY CHANGE, asked of the
// term on the list (the review of 26 October 2026). Every term's bills do but
// the bill requests', which have no text yet. It was asked once, of whatever
// was loaded first, so a page opened on ?term=2027-requests had no Laws
// Changed filter in any term it was switched to. Kept for each term and for
// what is loaded of it, since a term's rows arrive after it is chosen.
const HAS_RSA={};
function hasRsa(){
  const k=term+" "+IDX.length;
  if(!(k in HAS_RSA))HAS_RSA[k]=IDX.some(b=>b.rsa&&b.rsa.length&&inTermOf(b));
  return HAS_RSA[k];
}
// 5a (the person, 9 October 2026, item 2): STATUS AND BILL TYPE OPEN,
// COMMITTEE CLOSED, at every width -- inside the Filters panel below 960px as
// well, so a reader who opens it sees the categories at once (round two's
// question 8a, as recommended). Both are short and shown whole, and Status
// answers the commonest question; the committee list is the long one.
// STATUS ALONE SINCE 12 OCTOBER 2026 (the person: "Just have the status
// filter open by default rather than status and bill type"). Bill Type is
// folded with the rest, one tap away.
const openGroups=new Set(["status"]);
let sponsorFilter="";
let topicFilter="";
let withCosp=false;
const openCards=new Set(),openTab={},detail={},segSel={},fullOpen=new Set();
// The bills whose How it got here the reader opened past its first six lines.
const jOpen=new Set();

/* A TAB HAS AN ADDRESS, 14 September. /bill/2026/hb1442/votes opens that
   bill's Votes tab, /legislator/<who>/votes a member's, /committee/H05/sessions
   a committee's; choosing a tab puts its address in the bar, so it can be
   shared. The canonical link stays the record's own address and no tab
   address is in the sitemap, so a search engine indexes each record once.
   site/_redirects (build_pages.py, the same slugs) serves the record's page
   at a tab's address. The first tab of each has no slug: its address is the
   record's. */
// "videos" comes BEFORE "hearings" and both map to 2. slugOf takes the first
// key with a matching value, so a tab switched today writes /videos -- the
// tab is Videos again (the owner, 19 November 2026) -- while a link somebody
// already saved or a search engine already indexed still opens on /hearings.
// An address that has been published is a promise; renaming the label is not
// a reason to break it.
// AND /sponsors (the same day): the Sponsors tab became the top of the
// Summary, and its address is kept for the links already made. It names tab
// 4, which a bill no longer draws, so the bill opens on its Summary, where the
// sponsors are (syncCards); a request's card keeps its own Sponsors tab.
const BILL_TABS={text:"6",votes:"1",videos:"2",hearings:"2",
                 reports:"3",sponsors:"4",documents:"5",related:"7"};
const MEMBER_TABS={cosponsored:1,votes:2,elections:3};
// A committee's Videos tab (the owner, 26 October 2026) is "videos", a slug
// a bill's page keeps for its Hearings tab too: TAB_PATH tells a bill's
// address from a committee's, so the two never meet.
// AND "bills" (29 October 2026): a study committee's page lands on its
// Meetings, so its Bills tab is at /committee/ss57/bills, which the
// committee rewrite serves for every committee. A standing committee's
// Bills is still its page's own address, the one this script writes
// (slugOf gives tab 0 no slug), and /bills opens it there too.
const COMMITTEE_TABS={bills:0,sessions:1,videos:2};
const TAB_PATH=/^(\/(?:bill\/\d{4}\/[a-z]{2,5}\d+|legislator\/[^\/]+|committee\/[^\/]+))\/([a-z]+)\/?$/i;
// A slug is one a map names, whatever tab it stands for: Bills is tab 0.
const ownSlug=(map,s)=>Object.prototype.hasOwnProperty.call(map,s);
const isTabSlug=s=>ownSlug(BILL_TABS,s)||ownSlug(MEMBER_TABS,s)||ownSlug(COMMITTEE_TABS,s);
function tabFromPath(){
  const m=TAB_PATH.exec(location.pathname);
  return m&&isTabSlug(m[2].toLowerCase())?m[2].toLowerCase():"";
}
// `hash`: the fragment kept, where the address named a place on the tab it
// asked for -- a day (showDay) or a recording (showVideo).
function tabAddress(slug,hash){
  const m=TAB_PATH.exec(location.pathname);
  const base=m&&isTabSlug(m[2].toLowerCase())?m[1]:location.pathname.replace(/\/$/,"");
  try{history.replaceState(history.state,"",base+(slug?"/"+slug:"")+location.search
    +(hash?location.hash:""));}catch(_){}
  addressed();
}

// THE SKIP LINK MUST POINT AT THIS DOCUMENT, and after a tab is opened it did
// not. shell.py writes it absolute -- href="/bill/2026/hb1442#results" -- and
// it has to: bills.html carries <base href="/">, so a bare "#results" would
// resolve to the home page. But opening the Votes tab rewrites the address to
// /bill/2026/hb1442/votes, and the skip link then names a DIFFERENT document.
// It is the first thing a keyboard reaches on the page, so the reader most
// likely to use it is the one it navigates away from -- and because the
// opening tab is read out of the path, landing back at the canonical address
// throws the tab away rather than merely redrawing it.
// AND ITS SEARCH. Written with the path alone, the link on /bills?q=bathroom
// named /bills -- another document -- and following it loaded the list
// again without the search, the keyboard back in the box (2 October 2026).
function skipHere(){
  const s=document.querySelector("a.skip");
  if(s)s.setAttribute("href",location.pathname+location.search+"#results");
}
// The skip link takes the keyboard with it: find.js, which every page runs.
// The first tab is the record's own address: no slug, though a committee's
// /bills names it too.
const slugOf=(map,v)=>v===0?"":Object.keys(map).find(k=>map[k]===v)||"";
// WHERE THE ADDRESS STOOD, WITHOUT ITS FRAGMENT, when this script last wrote
// it or was last told it had moved. A link to a place on the page -- the skip
// link is one -- adds an entry to history and fires popstate with no state,
// which is also what going back from a bill to the list fires. The two are
// told apart by this: only the fragment moved, or the page did. Everything
// here that writes the address calls addressed(), which also keeps the skip
// link naming this document.
let STOOD=location.pathname+location.search;
function addressed(){
  STOOD=location.pathname+location.search;
  skipHere();
}
try{skipHere();}catch(_){}

// A BILL NUMBER IS NOT UNIQUE ACROSS TERMS, and four of those five are keyed
// on the bare number. HB 100 exists in most terms and is a different bill in
// each, so expanding a few rows and then changing the term left those same
// numbers expanded -- showing the NEW term's bills opened, on the strength of
// what a reader had opened in the old one, with whichever tab the old bill had
// been left on.
//
// detail is the exception and needs no clearing: dkey() keys it on
// `${yearOf(id)}/${id}`, so the cache is already per term and keeping it means
// switching back does not refetch.
//
// This is the same confusion build_data.py guards against on the data side --
// "HB100 of 2023 and HB100 of 2025 have different sponsors, and a flat file
// gives the second to the first without saying so" -- arriving in the browser
// as view state rather than as data.
function forgetCardState(){
  openCards.clear();
  fullOpen.clear();
  jOpen.clear();
  for (const k of Object.keys(openTab)) delete openTab[k];
  for (const k of Object.keys(segSel)) delete segSel[k];
}
// Which bill is filling the screen, and where the reader was standing when
// they opened it. heldTerm is a term the picker chose while it was open,
// taken when it is closed (the picker's change handler, and unfocus) -- or
// the reader's own term, held while a bill opened in its own (focusBill, a
// Back to a bill's entry). heldPicked says which: on Back to a list's entry
// a term the reader chose is taken, and one only held gives way to the term
// the entry names (listFromAddress).
let focused=null,focusY=0,heldTerm=null,heldPicked=false,heldSort=null;
// Bills whose procedural lines the reader has chosen to see.
const showRoutine=new Set();

// Report which file failed and why. The old handler blamed file:// for every
// failure, including a missing or malformed JSON file, which sent people
// looking in entirely the wrong place.
// Anchored to the site root, not to the page.
//
// The same page is served at /bills and /bills.html, and a bills/ folder of
// per-bill data sits alongside it -- so a request for /bills can be redirected
// to /bills/, and a relative "bills/HB1123.json" then resolves to
// /bills/bills/HB1123.json. That is why refreshing while looking at a bill
// gave "Detail unavailable" while the same file loaded from the search page.
const DATA=(f)=>new URL(f, location.origin + "/").href;
// The site's root, so a pushed address is absolute rather than relative to
// whatever folder the current page happens to sit in -- /bill/2026/ is three
// deep and a relative push from there lands in /bill/2026/bill/2026/.
//
// ONE ADDRESS FOR THE BILL SEARCH PAGE, reported by the person on 16 September.
// It was reachable at three: /bills from the header, /bills?q= from the home
// page's Search with an empty box, and /bills.html from the back button on a
// bill. The last is the one a redirect cannot tidy -- history.pushState never
// touches the network, so the .html the host would have redirected stayed in
// the address bar. Three addresses for one page is three entries in a reader's
// history, three things to paste to somebody, and three ways for a link to be
// shared.
//
// The host serves /bills and redirects /bills.html to it, so that is the one.
const BASE="/";
const need=(f)=>fetch(DATA(f)).then(r=>{
  if(!r.ok)throw new Error(`${f} returned ${r.status} ${r.statusText}`);
  return r.json().catch(()=>{throw new Error(`${f} is not valid JSON`);});
});
// A record's own page is served at both /bill/2026/hb1123.html and
// /bill/2026/hb1123. Show the second, so the address bar matches what the
// site links and what a reader would paste. Same document either way, so this
// replaces rather than pushes.
if(/^\/(?:bill|legislator|committee)\/.+\.html$/.test(location.pathname)){
  try{history.replaceState(history.state,"",
    location.pathname.slice(0,-5)+location.search+location.hash);}catch(_){}
  try{addressed();}catch(_){}
}
// WHICH TERM TO LOAD FIRST. A record page names it in its own address --
// /bill/2026/hb1442 -- so a 1995 bill loads the 1995 index and not the
// current one. Anything else starts at the newest, which is what the picker
// opens on.
function wantedTerm(m,now=new Date()){
  const terms=(m.terms&&m.terms.length)?m.terms:[];
  const mm=location.pathname.match(/^\/bill\/(\d{4})\//);
  if(mm){
    const y=+mm[1], t=terms.find(x=>{const a=+String(x).slice(0,4);return y===a||y===a+1;});
    if(t)return t;
  }
  // ...OR THE BILL SEARCH'S ADDRESS NAMES IT: ?term=all, which /search's
  // "All 412 bills that mention bail" opens on since 24 September, when that
  // page began counting every term's bills. A term the picker offers is
  // taken too; anything else is ignored and the search opens as it always
  // has, on the newest.
  if(!mm&&!window.GR_STATIC&&!window.GR_MEMBER&&!window.GR_COMMITTEE){
    const want=new URLSearchParams(location.search).get("term");
    if(want===ALL_TERMS||terms.includes(want)
       ||(m.requests&&want===m.requests.term))return want;
    if(!want&&requestsFirst(m,now))return m.requests.term;
  }
  return terms[0]||"";
}
// THE SEARCH OPENS ON NEXT SESSION'S BILL REQUESTS AFTER THE ELECTION (the
// owner, 11 November 2026): from the day after the general election -- the
// Tuesday after the first Monday in November of the year before the
// requests' own -- until the new term's bills are introduced, with no date to
// keep. THROUGH DECEMBER, NOT TO THE FIRST BILL (the owner, 17 November 2026:
// requests "do not become bills until the first session in January when they
// are introduced and referred to committees"): the new term's first bills are
// in meta.json from Organization Day, numbered as their texts are signed off,
// and until then the rule stopped there; it now holds while the newest term
// is the requests' own and none of them has been introduced on a day of
// their own year (meta.requests.introduced_in_session, build_lsrs; the
// resolutions Organization Day adopts are the December before). Before the
// election the search opens on the current term as it always has. The day is
// Concord's (nhDay), as a deadline's is; the build's day is in what meta.json
// lists (its terms, the requests and how many stand). An address that names a
// term is read first.
function electionDayOf(y){
  const dow=new Date(Date.UTC(y,10,1)).getUTCDay();
  return `${y}-11-${String(2+(8-dow)%7).padStart(2,"0")}`;
}
// The term the search opens on with no address to say: what the address
// leaves out when the term is this one (addressList, sponsorHref).
function defaultTerm(m,now=new Date()){
  return requestsFirst(m,now)?m.requests.term:((m&&m.terms)||[])[0]||"";
}
function requestsFirst(m,now=new Date()){
  const R=m&&m.requests, terms=(m&&m.terms)||[];
  if(!R||!R.term||!terms.length||!((+R.n||0)-(+R.withdrawn||0)>0))return false;
  const ry=+(R.year||String(R.term).slice(0,4)),t0=+String(terms[0]).slice(0,4);
  if(ry<t0||(ry===t0&&(+R.introduced_in_session||0)>0))return false;
  return nhDay(now)>electionDayOf(ry-1);
}
// A term already in IDX is never fetched again. All terms is every one of
// them, which is what the picker's own "All Terms" fetches.
const LOADED=new Set();
// THE TERMS THE SITE PUBLISHES AN INDEX OF (6 November 2026): meta.json's,
// and the bill requests' (idx/<year>-requests.json). A record can name a term
// the site has not built yet -- a committee's meeting the General Court posts
// after Organization Day, before the new term's first night -- and its
// idx/2027-2028.json answered 404, unhandled, on the committee's page and
// every tab. With no terms in meta.json, every term is taken as published.
function published(t){
  const ts=(META&&META.terms)||[];
  return !ts.length||ts.includes(t)||!!(META&&META.requests&&t===META.requests.term);
}
// A TERM ASKED FOR ONCE AT A TIME (the second review of 7 November 2026).
// Nothing is in LOADED until its index has arrived, so a second ask while the
// first was on its way fetched it again, and both landed: the picker turned
// with a bill open, then Back at once, drew every bill of that term twice,
// for the rest of the page's life. An ask on its way is handed to whoever
// asks again; one that fails is forgotten, so the next ask tries again.
const ASKING=new Map();
// WHAT THE LIST WAITS FOR, said where it would be drawn (unfocus, render): a
// term picked with a bill open whose bills are not here yet, after Back.
// Drawn before they came, the list said "Not in the 2019-2020 term" or "0
// bills" of a term that has them (the third review of 7 November 2026).
let WAITING="";
function ensureTerm(t){
  if(t===ALL_TERMS)return Promise.all(((META&&META.terms)||[]).map(ensureTerm));
  if(!t||LOADED.has(t)||!published(t))return Promise.resolve();
  if(ASKING.has(t))return ASKING.get(t);
  const asked=need("idx/"+encodeURIComponent(t)+".json").then(rows=>{
    ASKING.delete(t);
    if(LOADED.has(t))return;
    LOADED.add(t);
    // TWO HAYSTACKS, NOT THREE (17 October 2026): the sponsor's name had one
    // of its own until a name stopped listing bills (A NAME IS NOT WHAT A
    // BILL IS ABOUT, above).
    rows.forEach(b=>{
      const norm=s=>String(s||"").toLowerCase().replace(/-/g," ");
      b.hayT=norm([b.id,b.n,b.title].join(" "));
      b.hayC=norm((b.committees||[b.committee||""]).join(" | "));
    });
    noteSponsors(t,rows);
    IDX=IDX.concat(rows);
  },e=>{ASKING.delete(t);throw e;});
  ASKING.set(t,asked);
  return asked;
}

// WHAT THIS PAGE IS, decided before anything is asked for (the phone audit
// of 25 October 2026). About 3,800 pages carry their whole record in the
// HTML and are built with GR_STATIC -- the towns, the laws, the guides, the
// Calendar, the session days, the directories -- and each downloaded the
// bill index it never reads, 2 MB, with the bill search's controls standing
// on screen until it came ("Loading…", and on a phone "Filter by topic…")
// and then taken down, so the page jumped. Now they ask for nothing, and the
// controls go the moment this script runs (and shell.page writes them shut
// for the moment before it does). A bill's, a member's and a committee's own
// page still needs the index, and takes the list's controls down before
// asking for it too. Every page built from this template that is not a list
// of bills loses the search row; a bill's own page keeps the box --
// GR_STANDALONE is on bill pages too, and there the next bill is a
// plausible next thought rather than a change of subject.
if(window.GR_STATIC||window.GR_STANDALONE){
  if(!window.GR_BILL&&!window.GR_REQUEST)hideBillSearch();
  staticChromeDown();
  // A REQUEST'S OWN PAGE KEEPS THE BOX AS A BILL'S DOES (11 November 2026),
  // and it works the same way: submitSearch takes the words to /bills.
  if(window.GR_REQUEST){const q=$("#q"),go=$("#qgo");if(q)q.disabled=false;if(go)go.disabled=false;}
}
// A law's page can be followed by email (build_rsa's GR_LAW), and only by
// email: the box is drawn only where the sign-up answers, so the live site
// shows no Follow with nothing in it before email goes live.
if(window.GR_STATIC){
  if(window.GR_LAW)followUp()
    .then(ok=>{if(ok)mountFollow("law","",String(window.GR_LAW));}).catch(()=>{});
  // A BILL REQUEST'S OWN PAGE (build_request_pages, 11 November 2026) is
  // followed as its card in the list is (lsrCardHtml): by email alone, the
  // key "lsr:2027-0012", drawn only where the sign-up answers, in the head's
  // action column after Cite. The page names it only for a request that can
  // be followed -- not a withdrawn one -- as GR_FOLLOW, "lsr:2027-0012".
  if(window.GR_FOLLOW)followUp()
    .then(ok=>{if(ok){const k=String(window.GR_FOLLOW),i=k.indexOf(":");
      mountFollow(k.slice(0,i),"",k.slice(i+1));}}).catch(()=>{});
  // REPORT A PROBLEM ON A SESSION DAY AND A STUDY COMMITTEE (the cohesion
  // audit of 30 October 2026, I-8): the page names its record (GR_REPORT,
  // "session:H/2010-03-11", "study:ss1451") and the box goes after the Share
  // the page wrote, as on a bill's. report.js accepts each only from its own
  // address. AFTER THIS SCRIPT HAS RUN: this block runs as the file loads,
  // and reportBox reads REPORT_TO and REPORT_FIELDS, declared further down
  // (a ReferenceError here, found by the screenshots of 30 October 2026).
  if(window.GR_REPORT){
    // A TOWN'S PAGE ("town:concord-ward-4", the owner, 10 November 2026) has
    // the Report box alone: it writes no Share, and none was asked for.
    const rec=String(window.GR_REPORT),at=rec.indexOf(":");
    if(at>0)setTimeout(()=>mountReport(rec.slice(0,at),rec.slice(at+1),
      rec.slice(0,at)!=="town"&&!document.querySelector("#pageacts [data-share]")),0);
  }
}else need("meta.json")
 .then(m=>{
   META=m;
   const first=wantedTerm(m);
   return ensureTerm(first).then(()=>[IDX,m]);})
 .then(([i,m])=>{
   IDX=i;META=m;
   setRequestYear(META.requests?reqYear():"");
   // TAGS:BEGIN
   setTagWords(META.tags,META.tag_words);
   // TAGS:END
   // The haystack is built in ensureTerm, once per term as it arrives.
   const terms=META.terms&&META.terms.length?META.terms
     :[...new Set(IDX.map(b=>b.term).filter(Boolean))].sort().reverse();
   term=wantedTerm(META)||terms[0];
   const ys=$("#year");
   // ALL TERMS, above the current one: the person asked on 14 September for
   // the picker to open on the current term with a way to search every term.
   // BETWEEN ALL TERMS AND THE CURRENT ONE, which is where the person asked
   // for it on 18 September: the 2027 bill requests are not a term the
   // General Court has sat for, so they are not in META.terms and nothing
   // that walks the terms -- the directory, the sitemap, the archive pages --
   // sees them. The picker is the one place they belong, and the current term
   // stays the default "until the bills for next term are fully available".
   // "All Terms", in the Title Case of the terms below it (the person, 8
   // October 2026); a sentence that says "across all terms" stays a sentence.
   // data-short: the words a phone shows (fitPickers).
   ys.innerHTML=`<option value="${ALL_TERMS}">All Terms</option>`
     +(META.requests?`<option value="${esc(META.requests.term)}"${reqYear()
       ?` data-short="${esc(reqYear())} Requests"`:""}>${
       esc(META.requests.label)}</option>`:"")
     +terms.map(t=>`<option value="${t}" data-short="${termDash(t)}">${termDash(t)} Term</option>`).join("");
   fitPickers();
   ys.value=term;
   ys.addEventListener("change",e=>{
     // On a record page there is no list to re-filter, and render() would
     // write one over the record.
     if(PAGE||window.GR_STATIC){location.href=BASE+"bills";return;}
     // ON /bills WITH A BILL OPEN, THE PICKER CHOOSES THE TERM THE LIST WILL
     // BE IN ONCE THE BILL IS CLOSED, AND NOTHING ELSE. (A bill's own page
     // has no picker: staticChromeDown hides it.) Re-rendering here swapped
     // the record under the reader: an open bill is found by its number
     // alone, so changing the term redrew it as the bill with the SAME
     // NUMBER in the new term -- a different bill, about a different subject,
     // at an address still naming the old one. A bill number is only unique
     // within a biennium, which is the whole reason every address on this
     // site carries the year.
     // AND THE OPEN BILL KEEPS ITS OWN TERM UNTIL IT IS CLOSED (the review of
     // 25 October 2026). The term was taken at once, so the next redraw --
     // a tab pressed -- did the swapping instead: 2023-2024's HB 104, the
     // picker turned to 2025-2026, became 2025-2026's HB 104 under the old
     // bill's row, its Cite still /bill/2023/hb104 and a live Testify for the
     // other bill in it. The choice is held (heldTerm) and taken when the
     // bill is closed (unfocus), which a search or an offer taken from the
     // open bill does first; the offers under the box are the held term's
     // meanwhile (billOffers). Its bills are fetched now, so the list is
     // there to draw when the bill is closed.
     if(focused){
       heldTerm=e.target.value;heldPicked=true;
       (heldTerm===ALL_TERMS?terms:[heldTerm]).forEach(ensureTerm);
       return;}
     term=e.target.value;
     forgetCardState();
     // The term's bills may not be here yet. Fetch, then draw -- and say so
     // meanwhile, because a picker that does nothing for a moment reads as
     // broken.
     const want=term===ALL_TERMS?terms:[term];
     const c=$("#count"); if(c&&want.some(x=>!LOADED.has(x)))
       c.textContent=term===ALL_TERMS?"loading every term…":"loading "+term+"…";
     Promise.all(want.map(ensureTerm)).then(render);});
   const so=$("#sort");
   if(so)so.addEventListener("change",e=>{
     if(PAGE||window.GR_STATIC)return;
     // An order chosen with a bill open is the reader's for the list behind
     // it, as the term picker's is (heldSort; the third review of 7 November
     // 2026): Back read the list's address and dropped it.
     if(focused)heldSort=e.target.value;
     sortChosen=true;sortBy=e.target.value;render();});
   $("#q").disabled=false;
   // 63 CHARACTERS IN A 342px BOX. The placeholder overflowed by 212px at
   // 420px wide, so a phone read "Bill number, key phrase, or several nu" --
   // the clause about commas, which is the only place that feature is
   // explained, was the part that fell off the end. Two strings, and the
   // narrow one says what to type rather than everything you may type.
   // THE PERSON'S WORDS SINCE 9 OCTOBER 2026, both of them shorter: "Bill
   // number or key words" in bills.html, and this for the phone's cards.
   // The commas are explained on Using this site.
   if(!window.GR_BILL&&matchMedia("(max-width:45em)").matches)
     $("#q").placeholder="Bill number or a few words";
   // The button next to it does the same job on the focused view, so it waits
   // for the same data.
   $("#qgo").disabled=false;
   // Arriving from the home page search box, with the query in the URL.
   const params=new URLSearchParams(location.search);
   // ...or loaded at a list's own entry that holds words its address does
   // not name (entryWords): a bill reloaded, then Back, loads that entry, and
   // the words typed and not run came back as an empty box (the third review
   // of 7 November 2026). A shared link has no entry, and is its address.
   const held=history.state&&typeof history.state.words==="string"&&!window.GR_STANDALONE
     &&/^\/bills(?:\.html)?\/?$/.test(location.pathname)?history.state.words:null;
   const pre=params.get("q")!==null?params.get("q"):held;
   if(pre){ $("#q").value=pre; query=pre; }
   // ...or from the header search, having clicked a subject. Asked for on 18
   // September: "when you click the topic it brings you to bill search and
   // shows all bills from the current term which match the topic." The term
   // needs no saying -- the current one is what this page opens on -- so the
   // subject is ticked in the Topic facet and the list narrows to it, with
   // the tick showing so a reader can see what narrowed it and untick it.
   // A subject that is not one of the 43 is ignored rather than left
   // selected: a facet nothing matches shows an empty list and no reason.
   filtersFromAddress(params);
   // A RECORD'S OWN PAGE IS NOT THE LIST, decided before anything is drawn.
   // This used to sit after render(), which meant a member's page built the
   // whole 2,234-bill list into #results and then threw it away -- 300KB of
   // DOM nobody saw. The list's controls are already down (WHAT THIS PAGE
   // IS, above): the count read "2,234 of 2,234 bills in the 2025-2026 term"
   // above a single bill, which at 360px was the whole first screen. Focus
   // is not taken either: a reader who opened a member's page did not ask
   // to be put in the search box.
   // A record's own page gets the report box. Only its own page: the record
   // and the address must agree for the report to be accepted, and a card
   // expanded in the search list is not at its own address.
   if(window.GR_BILL)mountReport("bill",String(window.GR_BILL));
   if(window.GR_MEMBER)mountReport("member",String(window.GR_MEMBER));
   if(window.GR_COMMITTEE)mountReport("committee",String(window.GR_COMMITTEE));
   mountFollow(window.GR_BILL?"bill":window.GR_MEMBER?"member":window.GR_COMMITTEE?"committee":"","",
     String(window.GR_BILL||window.GR_MEMBER||window.GR_COMMITTEE||""));
   if(window.GR_MEMBER){openPage("member",String(window.GR_MEMBER));return;}
   if(window.GR_COMMITTEE){openPage("committee",String(window.GR_COMMITTEE));return;}
   // THE BILL SEARCH STARTS IN ITS BOX; A BILL'S OWN PAGE STARTS AT THE TOP.
   // The box took focus on both, so on /bill/2025/hb2 the first Tab press
   // went to the box's button: "Skip to this bill" and the nav were behind
   // the starting point, reached only with Shift+Tab, and a screen reader
   // began in an edit field instead of at the page (the audit of 2 October
   // 2026, S7). On the search page the box is the page.
   if(!window.GR_BILL)$("#q").focus();
   render();
   restorePlace();
   // A bare #HB1442 link from elsewhere opens that bill.
   // Arriving with a bill in the address -- a refresh, a shared link, or the
   // "open it in the searchable view" link on a static page -- opens it the
   // way clicking the arrow would have, rather than merely expanding the card
   // somewhere down a list of two thousand.
   // "#2026/HB1442", and still the bare "#HB1442" that links already in
   // circulation use. The year is what tells two terms' HB1442 apart;
   // without it the first match in the index wins, which is only safe
   // while one term is loaded.
   // A bill's own page at /bill/2026/hb1094 is this same app with one bill
   // open, rather than a second renderer drawing the same JSON in Python. It
   // says which bill in GR_BILL, because it cannot say it in the hash without
   // putting the bill number twice in an address that already names it.
   // A legislator's or a committee's page is this same app with one record
   // open, so it takes over here rather than drawing the bill list first and
   // replacing it. The index is still loaded: a vote names a bill and not its
   // year, and yearOf needs the index to turn one into a link.
   // A bill's own page whose fragment names a place in it, not a bill --
   // /bill/2026/hb1560/text#amendment-2026-0422h (AMENDMENT_HASH, below) --
   // is still that bill's page (26 October 2026).
   const said=decodeURIComponent(location.hash.slice(1));
   const h=said&&!(window.GR_BILL&&(AMENDMENT_HASH.test(said)||VOTE_HASH.test(said)))?said:(window.GR_BILL||"");
   const hm=/^(?:(\d{4})\/)?([A-Z]{2,5}\d+)$/i.exec(h);
   if(hm){
     const id=hm[2].toUpperCase(),hy=hm[1]||"";
     const row=IDX.find(b=>b.id===id&&(!hy||String(b.year)===hy));
     if(row){
       focused=id;
       // A link into another term must switch the term first, or the
       // card it names is filtered out of the list it would be drawn in.
       if(row.term&&term&&row.term!==term){term=row.term;$("#year").value=term;}
     }
     // The tab this bill's own address names.
     if(window.GR_BILL){
       const t=BILL_TABS[tabFromPath()];
       if(t){openTab[id]=t;
         if(t==="6"&&row){amendmentAsked(row,said);needVersions(row);}
         TAB_JUMP=id;}
     // A link to one vote opens the Votes tab, and its card is brought up.
     if(window.GR_BILL&&VOTE_HASH.test(said)){openTab[id]="1";VOTE_JUMP=said;}
     }
     openBill(id);
   }
 }).catch(e=>{
   /* THE ERROR WENT WHERE THE RECORD WAS. One 404 or one dropped connection
      on idx/2025-2026.json put "Could not load the data ... run
      build_site_v2.py" -- instructions for a developer, about a file the
      reader never asked for -- where the record had been. A page built with
      GR_STATIC never asks for it now (WHAT THIS PAGE IS, above), and a
      bill's, a member's or a committee's page, whose record is in its HTML
      too (shell.page's static), shows that record with one plain line
      (plainRecord, the phone audit of 25 October 2026). The bill search,
      which has no record without the index, says so in one plain line with
      the way round it, the Directory; what failed goes to the console, where
      a developer looks (the same audit's follow-up). */
   if(window.GR_STANDALONE)return plainRecord();
   if(typeof console!=="undefined")console.error("bill search: could not load its index", e);
   $("#results").innerHTML=`<div class="empty"><p>The bill search did not load. Reload the
     page to try again, or find a bill in the <a href="/directory">Directory</a>.</p></div>`;
 });

/* HB 0115 IS HOW THE GENERAL COURT WRITES IT. Its own archive addresses a
   bill as HB0115 -- gc.nh.gov/legislation/2017/HB0115.html -- and its PDFs
   and calendars pad the same way, so a padded number is what a reader copying
   from the source has in their clipboard. The header's Search box already
   read it (find.js takes the zeros off before handing the number over); this
   box did not, and "HB 0115" returned nothing while "HB 115" returned the
   bill. The id in the index is unpadded: HB115, across all 33,683 of them,
   not one of which carries a leading zero. The lookahead keeps a digit, so
   even a nonsense "HB000" comes out as a number rather than as "HB". */
// BILLMATCH:BEGIN -- what counts as a bill number; see the note above SYN.
// Asked of every bill in the list, about the same search: the answer for
// the search last asked about is kept. Reading 20,000 pasted letters again
// for each of 2,243 bills, six times a drawing, was two seconds of nothing.
/* A BILL NUMBER AS PEOPLE WRITE IT (the owner, 6 November 2026: test the
   search the way real people search). "H.B. 703", "H. B. 703" and "H.B.703"
   are how a letter, a newspaper or a lawyer's memo writes HB 703, and they
   found nothing; "Senate Bill 11" was read as its words, so it listed HR 11
   and CACR 11, which say "senate", above SB 11. A kind spelled out, or its
   letters with full stops, is read as the kind's letters before the number.
   The longer names first, so "house concurrent resolution" is HCR and not
   "house" and the rest. The ten kinds the General Court names in words; the
   others are written by their letters. */
const NUMBER_WORDS=[
  ["constitutional amendment concurrent resolution","CACR"],
  ["house concurrent resolution","HCR"],["senate concurrent resolution","SCR"],
  ["house joint resolution","HJR"],["senate joint resolution","SJR"],
  ["house resolution","HR"],["senate resolution","SR"],
  ["house bill","HB"],["senate bill","SB"]
].map(([w,k])=>[new RegExp("^"+w.split(" ").join("\\s+")+"\\s*(?:no\\.?\\s*)?(?=\\d)","i"),k]);
function numberForm(p){
  let s=String(p).trim();
  for(const [rx,k] of NUMBER_WORDS)if(rx.test(s)){s=s.replace(rx,k);break;}
  // "H.B.", "H. B." and "H.B": two to five letters, a full stop after each
  // but perhaps the last.
  return s.replace(/^((?:[a-z]\s*\.\s*){1,4}[a-z]\s*\.?\s*)(?=\d)/i,m=>m.replace(/[\s.]/g,""));
}
/* A BILL REQUEST'S NUMBER AS PEOPLE WRITE IT (the owner, 11 November 2026:
   "you also can't search for LSR by number"). A request is "LSR 2027-0002"
   and its id is LSR20270002; people type "2027-0002", "LSR 2027-0002",
   "LSR2027-0002", "LSR 27-0002" and "27-0002". Read as that id, the way a
   bill's number is read as its. The year is the requests' own once it is
   known (setRequestYear): "2026-0002" is no request of this site's, and
   "2026-0002" in the search box is nothing else either. A two-digit year
   takes a four-digit number after it ("27-0002"; "12-5" is not one). "LSR
   0002" is the requests' year and that number. A term's name ("2027-2028",
   "2027-28") is no request. A bare "0002" is a request
   only where the list is the requests' (`bare`, which /bills sets by the
   list on screen): anywhere else it is a number like any other. */
let REQ_YEAR="",REQ_BARE=false;
function setRequestYear(y){REQ_YEAR=String(y||"");NUMBERS_OF=null;}
function requestNumber(p,bare){
  const s=String(p).trim();
  const id=(y,n)=>{
    // "2027-2028" and "2027-28" are the next term's name, not a request.
    if(y.length===4&&(+n===+y+1||(n.length===2&&+n===(+y+1)%100)))return null;
    if(y.length===2)y="20"+y;
    if(REQ_YEAR&&y!==REQ_YEAR)return null;
    return "LSR"+y+String(n).padStart(4,"0");
  };
  let m=/^lsr\s*\.?\s*(\d{4})\s*[-–—\s]\s*(\d{1,4})$/i.exec(s)
     ||/^lsr\s*(\d{2})\s*[-–—\s]\s*(\d{4})$/i.exec(s)
     ||/^(\d{4})\s*[-–—]\s*(\d{1,4})$/.exec(s)
     ||/^(\d{2})\s*[-–—]\s*(\d{4})$/.exec(s)
     ||/^lsr\s*(\d{4})(\d{4})$/i.exec(s);
  if(m)return id(m[1],m[2]);
  m=/^lsr\s*\.?\s*(\d{1,4})$/i.exec(s);
  if(m&&REQ_YEAR&&m[1]!==REQ_YEAR)return id(REQ_YEAR,m[1]);
  // On the requests' list a bare number of one to four digits is a request:
  // "12", "012" and "0012" are LSR 2027-0012 (the owner, 11 November 2026).
  // The year itself, "2027", stays a word.
  if(bare&&REQ_YEAR&&/^\d{1,4}$/.test(s)&&s!==REQ_YEAR)return id(REQ_YEAR,s);
  return null;
}
/* ONLY A KIND THE GENERAL COURT NUMBERS IS A NUMBER (the review of 14 November
   2026). Any two to five letters before digits were read as one, so "covid
   19" was the bill COVID19 and found nothing where "covid-19" found 24 votes,
   and "Rule 64", "Route 101" and "title 5" the same. These are the eighteen
   the site's bills and requests carry, counted off the record (find.js's
   FBILLKIND, with LSR, a request's): HB 23,213; SB 8,618; HR 570; CACR 545;
   HCR 350; LSR 312; SR 147; HJR 117; SCR 68; PET 29; SJR 25; HBI 14; HA 9;
   SSHB 4; SSSB 4; HCO 2; SSHR 1; SSHCR 1. A kind added tomorrow is a word
   until it is added here, and preflight holds the list to the bills'. */
const BILL_KINDS=new Set(["HB","SB","CACR","HCR","SCR","HJR","SJR","HR","SR",
  "PET","HBI","HA","HCO","SSHB","SSSB","SSHR","SSHCR","LSR"]);
let NUMBERS_OF=null,NUMBERS=null,NUMBERS_BARE=false;
function billNumbers(q){
  if(q===NUMBERS_OF&&NUMBERS_BARE===REQ_BARE)return NUMBERS;
  NUMBERS_OF=q;NUMBERS_BARE=REQ_BARE;
  const parts=q.split(",").map(s=>s.trim()).filter(Boolean);
  if(!parts.length)return NUMBERS=null;
  const ids=parts.map(p=>requestNumber(p,REQ_BARE)||numberForm(p).replace(/\s+/g,"").toUpperCase()
                         .replace(/^([A-Z]{2,5})0+(?=\d)/,"$1"));
  return NUMBERS=ids.every(i=>{const m=/^([A-Z]{2,5})\d+$/.exec(i);return !!m&&BILL_KINDS.has(m[1]);})?ids:null;
}
// BILLMATCH:END
// A bill against a search read into groups: every group must match, and any
// of its alternatives will do. /bills (matches, below) and a member's Votes
// tab (voteSearch) both ask it, so the two cannot come to disagree.
const matchesGroups=(b,gs)=>gs.every(g=>groupWeight(b,g)>0);
function matches(b,ignore){
  // A bill number is unique WITHIN a term, so a number search ignores the
  // sidebar filters -- they can only hide the answer. It stays inside the
  // selected term though: once earlier terms are backfilled there really is an
  // HB 84 in each of them, and returning four unrelated bills is its own kind
  // of unhelpful. When nothing matches in this term, the page says whether the
  // number exists in another rather than just showing nothing.
  const ids=billNumbers(query);
  // Among the requests, the number of the bill one was filed as finds it, since
  // its card says it (reqNumber); on All Terms the bill itself is the answer.
  if(ids)return (ids.includes(b.id.toUpperCase())||(!!b.introduced&&isReqTerm(term)
    &&ids.includes(String(b.introduced).replace(/\s+/g,"").toUpperCase())))&&inTermOf(b);

  if(!inTermOf(b))return false;
  for(const k of["committee","topic","sponsor","status","type","party"])
    if(k!==ignore&&sel[k].size&&!facetVals(b,k).some(v=>sel[k].has(v)))return false;
  // TAGS:BEGIN
  // Two tags ticked are either, as two topics are; a tag and a topic are
  // both (Education - General and Mental health), being two keys (design 5.3).
  if(ignore!=="tag"&&sel.tag.size&&!tagIdsOf(b).some(v=>sel.tag.has(v)))return false;
  // TAGS:END
  if(ignore!=="voteday"&&sel.voteday.size&&!(b.votedays||[]).some(d=>sel.voteday.has(d)))return false;
  if(ignore!=="rsa"&&sel.rsa.size&&![...sel.rsa].some(a=>rsaHas(b,a)))return false;
  const q=query.trim(); if(!q)return true;
  // A statute typed in the search box is the statute filter: "RSA 91-A:4"
  // lists the bills that change it, not the bills that print those words.
  const rq=/^\s*rsa\b/i.test(q)&&hasRsa()?rsaOfQuery(q):"";
  if(rq)return rsaHas(b,rq);
  // A request's sponsor is found by name (requestByName); its title, as ever.
  if(b.lsr&&requestByName(b,q))return true;
  // Every group must match, and any of its alternatives will do.
  return matchesGroups(b,groupsFor(q));
}

// `paint`, where given, draws each value as a chip of that class, the one
// chip (components.js), at the size everywhere but a head: the Status
// filter's words look as they do on the cards. The chip wraps here (app.css,
// .fopt .chip): "Passed both chambers, goes to the voters in November 2026"
// ran out of the 250px column on one line and was cut off at "the vote".
// `show`, where given, is what a value reads as, in HTML: the Bill Type
// filter's "HB House Bill" for the value HB.
// 5c (the person, 9 October 2026, item 2): ONCE A SEARCH OR A FILTER NARROWS
// THE LIST, the long lists -- Committee, Topic, Sponsor's found names,
// Floor Vote Day -- put the options with bills first and the greyed zeros
// after them, each part in the list's own order, with a rule above the first
// zero. Unnarrowed, nothing moves. Status and Bill Type keep their fixed
// orders, their zeros in place: both are short and shown whole, and Status's
// order is decided (round two's question 8b, as recommended). NOT 5b: a ticked
// choice keeps its place in its part and does not move to the top.
const ZEROS_LAST=new Set(["committee","topic","sponsor","voteday"]);
function narrowedNow(){
  return !!String(query||"").trim()||Object.values(sel).some(s=>s.size);
}
function zerosLast(key,vals,counts){
  if(!ZEROS_LAST.has(key)||!narrowedNow())return {vals,rule:-1};
  const some=vals.filter(v=>counts[v]),none=vals.filter(v=>!counts[v]);
  return {vals:some.concat(none),rule:some.length&&none.length?some.length:-1};
}
// `extra` is a second choice drawn inside this group after its own options
// (the Sponsor group's prime-sponsor party), `extraN` how many of it are ticked.
// A typed name against a sponsor as the Sponsor filter lists them: the way it
// always was (the letters anywhere in the name), and by word as a name is
// said, which finds "Weyler, Kenneth", "rep weyler" and "kenneth w" as well
// (12 November 2026), a former member's among them. A request's sponsor by any
// name the site prints for them (sponsorNames): "lee c" lists Lee Nyquist,
// whose card says Lee C. Nyquist, and "james" Jim Creighton.
function sponsorFits(v,f){
  return [v,...sponsorAlso(v)].some(n=>sponsorFitsName(n,f));
}
function sponsorFitsName(v,f){
  if(v.toLowerCase().includes(f))return true;
  const {want}=nameWords(f);
  if(!want.length)return false;
  // The search box's own rule (namesFit), so a name typed as its card prints
  // it ("W. Packy Campbell") or with an initial's full stop left off ("lee c
  // nyquist") lists the sponsor here as it lists their requests there.
  if(namesFit(want,[v]))return true;
  const parts=hintWords(v);
  // One of the words must start a word of the name itself: an initial alone
  // ("a" of "A. Merrill") is no reason to list a sponsor for "allen".
  const real=want.filter(w=>parts.some(x=>x.length>1&&x.startsWith(w)));
  return real.length>0&&want.every(w=>real.includes(w)||(w.length>2&&parts.some(x=>x.length===1&&w.startsWith(x))));
}
/* THE SPONSOR FILTER LISTS THE TERM'S MEMBERS (the owner, 19 November 2026:
   "Today you have to know a name to select a sponsor ... Make it a dropdown
   list of the sitting term's State Representatives and Senators that you can
   scroll and type into"). In a term, the Sponsor group lists every member of
   it the record names, the House and then the Senate, each by surname, as the
   member's chip with the number of their bills beside it; the box narrows
   them by any part of a name, a town or a district, and a member ticked is
   listed whatever is typed. All Terms keeps the box alone, a name typed
   listing up to fifteen, since thirty-seven years of members is no list.
   Who they are is site/sponsors/<term>.json (sponsor_roster.py), fetched the
   first time the group is open in that term: the term's sponsors and
   co-sponsors with the seat each held then, and for the term the sitting
   roster describes, every sitting member and every member who has since left,
   whether or not they filed a bill, with their district's towns. Until it
   comes, or where there is none, the list is the people the term's own rows
   name (spPeople), so it is never empty for want of a file.
   THE COUNT IS THE LIST THE FILTER WOULD GIVE (fgroup's counts, the other
   filters and the search applied): prime sponsorships, or with "Include
   co-sponsored bills" ticked, those and the co-sponsorships together, each
   part on its hover. A member at none goes after those with bills in their
   chamber, under the rule the long lists draw (zerosLast), greyed, so the
   members with bills are the top of each list.
   A MEMBER WHO HAS LEFT is listed in their place among the rest, named as a
   search result names them, "Former Rep." (treat-former-members-the-same):
   no badge, no group of their own, nothing about why. Only in the term the
   sitting roster describes; in a finished term every member named is named
   with the seat they held in it. */
const SP_ROSTER=Object.create(null);
function spRosterLoad(t){
  if(!t||t===ALL_TERMS||SP_ROSTER[t]||!published(t)||!((META&&META.terms)||[]).includes(t))return;
  SP_ROSTER[t]="asked";
  need("sponsors/"+encodeURIComponent(t)+".json")
    .then(j=>{SP_ROSTER[t]=j&&Array.isArray(j.members)?j.members:[];},()=>{SP_ROSTER[t]=[];})
    .then(()=>{if(t===term&&openGroups.has("sponsor")&&!facetsShut())renderFacets();});
}
// A name surname first, for the order the list reads in where the file gives
// none: "Bob Lynn Jr." is "lynn, bob".
const spOrder=n=>{const w=String(n||"").split(/\s+/).filter(Boolean);
  while(w.length>1&&/^(jr|sr|ii|iii|iv|v)\.?$/i.test(w[w.length-1]))w.pop();
  return (w.length>1?w[w.length-1]+", "+w.slice(0,-1).join(" "):w.join(" ")).toLowerCase();};
// The chamber a label's honorific names; a member-elect's "Rep.-elect" is Rep.
const spChamber=l=>{const h=String(l||"").split(" ")[0].replace(/-elect$/,"");return h==="Rep."?"H":h==="Sen."?"S":"";};
// Everyone the list offers in this term, once each by the key the filter
// keeps: the file's members, then anyone the term's rows name that it does
// not, then a sponsor ticked elsewhere whom this term names nowhere.
function spPeople(rows){
  const r=SP_ROSTER[term],m=new Map();
  for(const p of Array.isArray(r)?r:[])if(p&&p.k)m.set(p.k,{k:p.k,l:p.l||p.k,c:p.c||"",p:p.p||"",
    o:p.o||spOrder(p.k),t:p.t||[],f:!!p.f});
  // The prime sponsors first, by their own labels: a co-sponsor of one bill
  // who files another is listed by the label that bill gives them.
  for(const b of rows){
    const k=spKey(b);
    if(k&&!m.has(k))m.set(k,{k,l:b.sponsor_label||k,c:spChamber(b.sponsor_label),p:b.sponsor_party||"",
      o:spOrder(b.sponsor||k),t:[],f:false});
  }
  for(const b of rows)
    for(const c of b.cosp||[])if(c&&!m.has(c))m.set(c,{k:c,l:c,c:"",p:"",o:spOrder(c),t:[],f:false});
  for(const k of sel.sponsor)if(!m.has(k))m.set(k,{k,l:sponsorShow(k),c:"",p:"",o:spOrder(k),t:[],f:false});
  return [...m.values()];
}
// What is typed against a member: their name as the box always read it
// (sponsorFits), or a part of their district ("hills 12", "sd22") or of a
// town of it ("bedf").
function spFits(p,f){
  if(sponsorFits(p.k,f))return true;
  const seat=String((SEAT_RE.exec(p.l)||["",""])[1]).split(" - ").pop().toLowerCase();
  return !!seat&&/\d/.test(seat)&&seat.includes(f)||(p.t||[]).some(x=>String(x).toLowerCase().includes(f));
}
const spLabel=p=>p.f&&/^(Rep|Sen)\. /.test(p.l)?"Former "+p.l:p.l;
function spRow(p,counts,prime,chosen,rule){
  const n=counts[p.k]||0,pn=prime[p.k]||0;
  const how=withCosp?` title="${esc(`${pn.toLocaleString()} prime, ${(n-pn).toLocaleString()} co-sponsored`)}"`:"";
  return `<label class="fopt sprow${!n&&!chosen.has(p.k)?" off":""}${rule?" fzero":""}"><input type="checkbox" data-f="sponsor"
        value="${esc(p.k)}" ${chosen.has(p.k)?"checked":""}><span class="spn">${pchip({party_code:p.p,display_full:spLabel(p)})}</span>
        <span class="c"${how}>${n.toLocaleString()}</span></label>`;
}
const SP_CHAMBERS=[["H","House"],["S","Senate"],["","Others these bills name"]];
function spPicker(chosen,counts,f){
  const rows=IDX.filter(inTermOf);
  if(openGroups.has("sponsor"))spRosterLoad(term);
  const prime={};
  rows.filter(b=>matches(b,"sponsor")).forEach(b=>{const k=spKey(b);if(k)prime[k]=(prime[k]||0)+1;});
  const ppl=spPeople(rows).filter(p=>chosen.has(p.k)||!f||spFits(p,f));
  let h="";
  for(const [c,name] of SP_CHAMBERS){
    const of=ppl.filter(p=>c?p.c===c:p.c!=="H"&&p.c!=="S")
      .sort((a,b)=>a.o<b.o?-1:a.o>b.o?1:a.k<b.k?-1:a.k>b.k?1:0);
    if(!of.length)continue;
    const has=p=>counts[p.k]||chosen.has(p.k);
    const some=of.filter(has),none=of.filter(p=>!has(p));
    h+=`<div class="sphead" data-ch="${c||"X"}">${name} <span>${of.length.toLocaleString()} ${of.length===1?"member":"members"}</span></div>`
      +some.map(p=>spRow(p,counts,prime,chosen,false)).join("")
      +none.map((p,i)=>spRow(p,counts,prime,chosen,i===0&&some.length>0)).join("");
  }
  return h||(f?`<p class="fnone">No match</p>`:"");
}
function fgroup(key,label,vals,counts,searchable,paint,show,extra,extraN){
  const chosen=sel[key],open=openGroups.has(key);
  let inner="";
  if(searchable){
    // THE TOPIC FILTER IS THE SPONSOR FILTER'S BOX (12 November 2026, the
    // topics plan, stage 1): the same box, the same typing and the same
    // zeros-last order, narrowing the topic names by what is typed (anywhere
    // in the name, any case). With nothing typed the whole list is shown, as
    // before, not the sponsor list's empty start; a ticked topic stays in the
    // list whatever is typed, so it can be unticked where it is. No synonyms:
    // CONCEPTS maps a public word to bill wording, not to a topic's name.
    const isTopic=key==="topic";
    const picker=!isTopic&&term!==ALL_TERMS;
    const f=(isTopic?topicFilter:sponsorFilter).toLowerCase();
    const pick=isTopic
      ?vals.filter(v=>!f||chosen.has(v)||v.toLowerCase().includes(f))
      :(f?vals.filter(v=>sponsorFits(v,f)).slice(0,15):[]);
    const found=zerosLast(key,pick,counts);
    const shown=found.vals;
    const pills=isTopic?"":[...chosen].map(v=>`<span class="pill">${esc(sponsorShow(v))}<button data-unpick="${esc(v)}">×</button></span>`).join("");
    const box=isTopic
      ?`<input class="sbox" id="tbox" aria-label="Find a topic by name" placeholder="Type a topic…" value="${esc(topicFilter)}" autocomplete="off">`
      :`<input class="sbox" id="sbox" aria-label="${picker?"Find a sponsor by name, town or district":"Find a sponsor by name"}" placeholder="${picker?"Name, town or district…":"Type a name…"}" value="${esc(sponsorFilter)}" autocomplete="off">
      <label class="fcosp"><input type="checkbox" id="cosp" ${withCosp?"checked":""}><span>${termNoun()==="bills"?"Include co-sponsored bills":"Include co-sponsored requests"}</span></label>${extra||""}`;
    inner=`${pills?`<div class="chosen">${pills}</div>`:""}${box}`
      +(picker?spPicker(chosen,counts,f.trim()):shown.map((v,i)=>`<label class="fopt ${!counts[v]&&!(isTopic&&chosen.has(v))?'off':''}${i===found.rule?' fzero':''}"><input type="checkbox" data-f="${key}"
        value="${esc(v)}" ${chosen.has(v)?"checked":""}><span>${esc(isTopic?v:sponsorShow(v))}</span>
        <span class="c">${(counts[v]||0).toLocaleString()}</span></label>`).join("")
        ||((isTopic?topicFilter:sponsorFilter)?`<p class="fnone">No match</p>`:""));
    // TAGS:BEGIN
    if(isTopic)inner=topicLed(inner,f);
    // TAGS:END
  }else{
    const order=zerosLast(key,vals,counts);
    inner=order.vals.map((v,i)=>fcheck("data-f",key,v,chosen.has(v),!counts[v]&&!chosen.has(v),i===order.rule,
      paint?chip(v,paint(v)):show?show(v):esc(v),(counts[v]||0).toLocaleString())).join("");
  }
  // A short list that is the same few words in every term -- the Status
  // filter's categories, the kinds of measure -- is shown whole (.whole):
  // in the box that scrolls, a phone's 210px showed six of the 2025-2026
  // term's seven kinds and none of All Terms' after SCR, CACR among them,
  // with nothing to say the list went on.
  const whole=key==="status"||key==="type";
  return fgroupFrame(key,label,open,chosen.size+(extraN||0),inner,whole);
}
// ONE FILTER GROUP, AS fgroup DRAWS IT, and the votes page draws its own with
// it (votesFacets, 25 November 2026): its head the button that opens and
// shuts it, with how many are chosen in it in a badge, and under it the
// group's body, `inner`, shown whole where `whole` says its list is short.
// `open` is true or false.
function fgroupFrame(key,label,open,n,inner,whole){
  return `<div class="fgroup ${open?'open':''}"><button class="fhead" data-g="${key}"
    aria-expanded="${open}"><span>${label}</span>${n?`<span class="badge">${n}</span>`:""}
    <span class="chev">▸</span></button><div class="fbody${whole?" whole":""}" ${open?"":"hidden"}>${inner}</div></div>`;
}
// ONE OPTION OF A GROUP, AS fgroup DRAWS ITS SHORT LISTS' (Status, Bill Type,
// Committee), and the votes page's boxes with it: the box, ticked where `on`;
// the value's words, in HTML; and how many the list would hold with it,
// greyed where that is none (`off`), with the hairline above the first zero of
// a narrowed long list (`zero`). `attr` is the attribute a page hears the box
// by -- data-f, the bill search's (sel); data-vtick, the votes page's.
function fcheck(attr,key,v,on,off,zero,words,count){
  return `<label class="fopt ${off?'off':''}${zero?' fzero':''}">
      <input type="checkbox" ${attr}="${key}" value="${esc(v)}" ${on?"checked":""}>
      <span>${words}</span>
      <span class="c">${count}</span></label>`;
}

// TAGS:BEGIN
/* THE TAGS FILTER (design 5.3, as the owner's 17 November 2026 note leaves
   it: tags are "a helpful search tool"). A group of its own after Topic,
   closed until opened as the others are: the tags the list's bills carry,
   each by the registry's name with its count and its definition on the
   hover, by name with the zeros last as the topics are, and a box that
   narrows them by name and by the words that lead to each, which it never
   shows ("deepfake" lists Artificial intelligence and data centers). A tag
   ticked is listed whatever is typed, so it can be unticked where it is;
   two ticked are either, and a tag and a topic both (matches). */
let tagFilter="";
function tagGroup(inYear){
  if(!TAGLIST.length)return "";
  const typed=tagKey(tagFilter);
  const ledTo=tagLedTo(typed);
  const carried=new Set(inYear.flatMap(tagIdsOf));
  if(!carried.size&&!sel.tag.size)return "";
  const c={};
  inYear.filter(b=>matches(b,"tag")).forEach(b=>tagIdsOf(b).forEach(v=>{c[v]=(c[v]||0)+1;}));
  const pick=TAGLIST.map(t=>t.id).filter(id=>carried.has(id)||sel.tag.has(id))
    .filter(id=>sel.tag.has(id)||!typed||tagKey(tagOf(id).name).includes(typed)||ledTo.has("tag:"+id))
    .sort((a,b)=>tagOf(a).name.localeCompare(tagOf(b).name));
  const order=zerosLast("topic",pick,c);
  const open=openGroups.has("tag");
  const list=order.vals.map((id,i)=>`<label class="fopt ${!c[id]&&!sel.tag.has(id)?'off':''}${i===order.rule?' fzero':''}"><input type="checkbox" data-f="tag"
        value="${esc(id)}" ${sel.tag.has(id)?"checked":""}><span title="${esc(tagOf(id).definition)}">${esc(tagOf(id).name)}</span>
        <span class="c">${(c[id]||0).toLocaleString()}</span></label>`).join("")||(typed?`<p class="fnone">No match</p>`:"");
  return `<div class="fgroup ${open?'open':''}"><button class="fhead" data-g="tag"
    aria-expanded="${open}"><span>Tags</span>${sel.tag.size?`<span class="badge">${sel.tag.size}</span>`:""}
    <span class="chev">▸</span></button><div class="fbody" ${open?"":"hidden"}>`
    +`<input class="sbox" id="gbox" aria-label="Find a tag" placeholder="Type a subject…" value="${esc(tagFilter)}" autocomplete="off">`
    +`${list}</div></div>`;
}
// Where the words typed lead: each word of the table that is the words
// typed, or that they begin once they are three letters long.
function tagLedTo(typed){
  return new Set(typed?[...TAGWORDS].filter(([w])=>w===typed||(typed.length>2&&w.startsWith(typed)))
    .map(([,to])=>to):[]);
}
/* THE TOPIC BOX FINDS A TOPIC BY A WORD THAT LEADS TO IT (design 5.3): "weed"
   lists Cannabis under Topic, as the search does (tagGroups). `inner` is the
   group's box and topics as fgroup drew them, `f` what is typed in the box;
   each topic a typed word leads to that its name did not list is added, with
   its count, and "No match" goes where one is. */
function topicLed(inner,f){
  if(!TAGLIST.length)return inner;
  const ledTo=tagLedTo(tagKey(f));
  const inYear=IDX.filter(inTermOf);
  const here=new Set(inYear.map(b=>b.topic).filter(Boolean));
  const more=[...ledTo].filter(to=>/^topic:/.test(to)).map(to=>to.slice(6))
    .filter(t=>(here.has(t)||sel.topic.has(t))&&!inner.includes(`value="${esc(t)}"`)).sort();
  if(!more.length)return inner;
  const c={};
  inYear.filter(b=>matches(b,"topic")).forEach(b=>{if(b.topic)c[b.topic]=(c[b.topic]||0)+1;});
  return inner.replace(`<p class="fnone">No match</p>`,"")+more.map(t=>`<label class="fopt ${!c[t]&&!sel.topic.has(t)?'off':''}"><input type="checkbox" data-f="topic"
        value="${esc(t)}" ${sel.topic.has(t)?"checked":""}><span>${esc(t)}</span>
        <span class="c">${(c[t]||0).toLocaleString()}</span></label>`).join("");
}
// TAGS:END
/* THE LAWS CHANGED FILTER (the person, 26 October 2026: "it's a bit unclear
   what the most changed by these bills section means and those don't seem to
   have any particular meaning. It's more of a power user filter for folks who
   know a specific chapter of law they want to search for bills that change
   it, but it should still be easily understandable"). It was headed "RSA
   (Statute)" over ten pills of bare chapter numbers, "RSA 674 79", which said
   nothing to anybody who did not already know chapter 674. Now:

   ITS HEADING SAYS WHAT IT FILTERS BY, "Laws Changed (RSA)": the laws a bill
   changes, said as a bill's own page says it ("Changes this chapter of state
   law (RSA)", the person's words of 17 October 2026) and in the word the
   site's Laws tab is named by, with the letters a reader who knows them looks
   for. Title Case, as every filter's heading is (8 October 2026).

   ITS BOX TAKES A NUMBER OR A NAME. As the reader types, the chapters some
   bill of the list changes are offered -- by number ("91" offers RSA 91-A),
   by a section ("91-A:4", or "91-A:" for each section of it a bill changes),
   or by the words of the chapter's name, or of the name it is known by, or
   of its topic ("right to know" and "governmental records" offer RSA 91-A,
   Access to Governmental Records and Meetings) -- each with how many of the
   bills it would list, the filters already chosen kept. Nothing is filtered
   until one is chosen -- pressed, taken by Return, or a number typed whole
   and the box left: typing "91-A" used to list RSA 9's bills, then RSA
   91's, on the way. A chapter no bill changes is never offered; where what
   was typed finds none a bill changes, one line under the box says so, and
   nothing is chosen that would list no bill. Words name no law there ("No
   bill in the 2025-2026 term changes a law whose name has “students” in
   it."): the law of the whole list they fit best was named, and it was a
   law nobody had asked about. A number names the chapter typed, since that
   is the law asked about ("No bill ... changes RSA 404, Dog Licensing."), as
   it does for a section no bill changes, its chapter offered above it
   ("91-A:99"), and for Return on a number no bill changes ("91", where RSA
   91-A is offered), which chooses nothing and would otherwise seem to do
   nothing at all.

   ONE CHOSEN, ONE LINE NAMES IT: "Bills that change RSA 91-A, Access to
   Governmental Records and Meetings · Read the law · Clear". It was the
   number alone, and "Read the statute", a word the heading no longer uses.

   THE NAMES ARE THE LAWS PAGES' OWN LIST, laws/chapters.json (150 KB),
   fetched once, when the group is opened -- never for a reader who does not
   open it (the phone-speed work of 25 October 2026 keeps /bills light). The
   numbers, the counts and the filter need nothing from it: without it the
   offers are numbers alone and the words find nothing, which the line under
   the box says. A COMBOBOX, as the address box and the bill search's offers
   are (filterCombo): the box says it controls the list and whether it is
   open; the arrow keys move through it, aria-activedescendant naming the one
   they are on; Return takes it; Escape shuts the list and only the list; a
   status line says how many there are. The list is drawn in place as the box
   is typed in, so the box and the status line are not replaced under the
   reader; choosing one draws the page. */
const RSA_MOST=6;
// The Laws pages' own lists, each asked for once, when it is first wanted:
// chapters.json, the chapters' names (150 KB), when the group is opened, and
// headings.json, every section's heading (1.1 MB, 295 KB as sent), only when a
// colon is typed for a chapter's sections. A list that fails stays failed for
// that opening of the group, so it is not asked for again on every letter;
// the next opening asks again (the review of 26 October 2026: one failure kept
// the words off for the rest of the visit, a phone a moment offline among the
// ways to get one).
const RSA_LAWS={data:null,loading:null,failed:false};
const RSA_HEADS={data:null,loading:null,failed:false};
function rsaFetch(o,file,take,then){
  if(o.data||o.failed)return Promise.resolve();
  if(!o.loading)o.loading=fetch(DATA(file))
    .then(r=>{if(!r.ok)throw new Error(file+" returned "+r.status);return r.json();})
    .then(j=>{o.data=take(j);},()=>{o.failed=true;})
    .then(()=>{o.loading=null;if(!PAGE&&openGroups.has("rsa")&&!facetsShut())then();});
  return o.loading;
}
// The names: the group drawn again with them; and where the reader is typing,
// the status line told what they found, as a pause in typing tells it.
function rsaLawsLoad(){
  return rsaFetch(RSA_LAWS,"laws/chapters.json",j=>j&&typeof j==="object"?j:{},
    ()=>{renderFacets();if(RSA_OFF.open)rsaPaint(true);});
}
// The headings, as {"91-A:4": "Minutes and Records Available for Public
// Inspection."}: the offers drawn again with them.
function rsaHeadsLoad(){
  return rsaFetch(RSA_HEADS,"laws/headings.json",j=>{const m={};
    (Array.isArray(j)?j:[]).forEach(x=>{if(Array.isArray(x)&&x[0])m[x[0]]=String(x[1]||"");});return m;},
    ()=>{if(RSA_OFF.open)rsaPaint();});
}
// The next opening of the group asks again for a list that failed.
function rsaReopen(){RSA_LAWS.failed=false;RSA_HEADS.failed=false;}
// A chapter's row of the Laws pages' list, for a chapter or a section of it.
function rsaLaw(a){const c=RSA_LAWS.data&&RSA_LAWS.data[String(a).split(":")[0]];return Array.isArray(c)?c:null;}
// A section's heading as the Laws pages print it, without its full stop; ""
// where it is not here (a section a bill would write anew has none).
function rsaHead(a){const h=RSA_HEADS.data&&RSA_HEADS.data[a];
  return h?String(h).replace(/\s+/g," ").trim().replace(/\.$/,""):"";}
// ", Access to Governmental Records and Meetings" after RSA 91-A; a section
// is "in" it; nothing where the name is not here.
function rsaOf(a){const c=rsaLaw(a);return c&&c[0]?(a.indexOf(":")<0?", ":", in ")+c[0]:"";}
const rsaNamed=a=>`RSA ${a}${rsaOf(a)}`;
// Chapters and sections in the statute's own order: 9, 9-A, 91, 91-A, 91-A:2, 91-A:10.
function rsaCmp(x,y){
  const p=s=>{const m=/^(\d+)(?:-([A-Z]+))?(?::(\d+)?(.*))?$/.exec(s)||[];
    return [+m[1]||0,m[2]||"",m[3]===undefined?-1:+m[3],m[4]||""];};
  const a=p(x),b=p(y);
  for(let i=0;i<4;i++)if(a[i]!==b[i])return a[i]<b[i]?-1:1;
  return 0;
}
// What is typed, read: {num} -- the chapter, and the section after a colon,
// as far as they are typed, "91a" and "91 a" read as 91-A, after "RSA",
// "chapter" or both; `dash` where the chapter is begun, "21-" -- or {words};
// or {odd}, a number no RSA number is shaped like, "1234" or "91-A:4:5",
// with no word of three letters in it, which is told what one looks like
// rather than read as words (the review of 26 October 2026).
function rsaTyped(t){
  t=String(t||"").trim().replace(/^(?:(?:rsa|chapter)(?=[\s.\d]|$)\.?\s*)+/i,"");
  const m=/^(\d{1,3})(-?)([a-z]{0,2})(?::([0-9a-z.\-]*))?$/i.exec(t.replace(/\s+/g,""));
  if(m){
    const ch=m[1]+(m[3]?"-"+m[3].toUpperCase():""),sec=m[4]!==undefined;
    return {num:ch+(sec?":"+m[4].toLowerCase():""),ch,sec,dash:!!m[2]&&!m[3]&&!sec};
  }
  if(/\d/.test(t)&&!/[a-z]{3}/i.test(t))return {odd:t};
  const w=foWords(t);
  return w.length&&t.length>=FO_MIN?{words:w,raw:t}:null;
}
// How well the words typed fit a chapter of the list: 0 its name, 1 the name
// it is known by, 2 its topics; -1 not at all. The last word may be begun.
function rsaFit(ws,open,c){
  const last=ws.length-1,fits=text=>{const vs=foWords(text);
    return ws.every((t,i)=>vs.some(v=>foWord(t,v,open&&i===last)));};
  return fits(c[0]||"")?0:fits((c[0]||"")+" "+(c[4]||[]).join(" "))?1
    :fits((c[0]||"")+" "+(c[4]||[]).join(" ")+" "+(c[5]||[]).join(" "))?2:-1;
}
// The bills each chapter and section would list, the other filters and the
// search kept: worked out when the group is drawn, which every change to them
// does, and read as the box is typed in.
let RSA_N={};
const rsaNarrowed=()=>!!String(query||"").trim()||Object.keys(sel).some(k=>k!=="rsa"&&sel[k].size);
// "No bill in the 2025-2026 term changes RSA 404, Dog Licensing.", or "None
// of these bills changes ..." with another filter or the search on. Said only
// in a term whose bills say which laws they change (rsaGroup): of a bill
// request, which has no text yet, it would be a guess stated as a fact (the
// review of 26 October 2026: "No bill request for 2027 changes RSA 91-A",
// while two of them are plainly about it).
function rsaNone(what){
  return (rsaNarrowed()?"None of these bills changes ":`No bill ${termPhrase()} changes `)+what+".";
}
// A NAME A TITLE'S FIRST CHAPTER IS KNOWN BY IS THE TITLE'S (the review of 26
// October 2026). "criminal code" found RSA 625 alone, Preliminary, by the name
// it is known by -- while bills change chapter after chapter of the Criminal
// Code: RSA 625:1, "This title shall be known as the Criminal Code". So where
// the words fit no law by its own name, and fit best the name a title's first
// chapter is known by, the offers are the six chapters of that title the
// bills change most, the most bills first -- 625 among them only where a bill
// changes it and it is one of those six -- and where the bills change none of
// the title, the line names it: "None of these bills changes the Criminal
// Code." Anywhere else the name is the chapter's own (RSA 406-B is the
// "Uniform Unlicensed Insurers Act"), and so it is where the chapter is its
// title's only one (RSA 624, known as the Revised Statutes Annotated, is all
// of title LXI). In the list of 26 October 2026, 625 is the one chapter this
// applies to. null where it does not apply; else the name the title is known
// by and the offers.
function rsaTitleOf(best){
  const L=RSA_LAWS.data,law=L[best.a],t=law[1];
  if(best.how!==1||!t)return null;
  const of=Object.keys(L).filter(a=>Array.isArray(L[a])&&L[a][1]===t);
  if(of.length<2||of.some(a=>rsaCmp(a,best.a)<0))return null;
  return {name:law[4][0],rows:of.filter(a=>RSA_N[a]).map(a=>({a,n:RSA_N[a]}))
    .sort((x,y)=>y.n-x.n||rsaCmp(x.a,y.a)).slice(0,RSA_MOST)};
}
// The offers for what is typed: {rows:[{a, n}], note, miss}, `note` the line
// that says why there are none, `miss` the one Return says where it finds
// nothing to choose.
function rsaOffers(t){
  const T=rsaTyped(t),c=RSA_N;
  let rows=[];
  if(!T)return {rows,note:"",miss:""};
  if(T.odd)return {rows,note:"RSA numbers look like 91-A or 91-A:4.",miss:""};
  if(T.num){
    // Sections after a colon, and the chapter itself after them, always, so
    // its name is there; else the chapters whose number begins with what is
    // typed -- "21-" with exactly that, 21-J and not 210 (the review of 26
    // October 2026: "1-" offered 189 and 198) -- the one typed first.
    const num=T.num.replace(/:$/,""),pre=T.sec?T.num:T.dash?T.ch+"-":T.ch;
    rows=Object.keys(c).filter(a=>(a.indexOf(":")>=0)===T.sec&&a.startsWith(pre))
      .map(a=>({a,n:c[a]})).sort((x,y)=>(y.a===num)-(x.a===num)||y.n-x.n||rsaCmp(x.a,y.a));
    // A section no bill changes, typed whole: said so over its chapter.
    const unchanged=T.sec&&num!==T.ch&&!rows.length;
    rows=T.sec&&c[T.ch]?rows.slice(0,RSA_MOST-1).concat([{a:T.ch,n:c[T.ch]}]):rows.slice(0,RSA_MOST);
    // "21-", begun, names no chapter: RSA 21 itself may well be changed.
    const none=rsaNone(T.dash?`a law whose number begins “${T.ch}-”`:rsaNamed(num));
    return {rows,note:rows.length&&!unchanged?"":none,miss:T.dash?"":none};
  }
  if(!RSA_LAWS.data)return {rows,miss:"",note:RSA_LAWS.failed
    ?"The laws’ names could not be loaded. Type a chapter’s number, like 91-A."
    :"Looking up the laws’ names…"};
  // A last word begun and not yet three letters is not read until it is:
  // "right to kn" said "No law matches" between "right to" and "right to kno"
  // (found in Chromium on the preview, 26 October 2026). Now it offers what
  // "right" does, a whole word.
  const begun=!/\s$/.test(String(t||""));
  const cut=begun&&T.words.length>1&&T.words[T.words.length-1].length<FO_MIN;
  const ws=cut?T.words.slice(0,-1):T.words,open=begun&&!cut;
  // Every law of the list the words fit: offered where a bill here changes
  // it; and the one they fit best, for a title's name (rsaTitleOf).
  let best=null;
  for(const a of Object.keys(RSA_LAWS.data)){
    const law=RSA_LAWS.data[a],how=Array.isArray(law)?rsaFit(ws,open,law):-1;
    if(how<0)continue;
    if(c[a])rows.push({a,n:c[a],how});
    if(!best||how<best.how)best={a,how};
  }
  const title=best&&rsaTitleOf(best);
  if(title)return {rows:title.rows,miss:"",note:title.rows.length?"":rsaNone("the "+title.name)};
  rows.sort((x,y)=>x.how-y.how||y.n-x.n||rsaCmp(x.a,y.a));
  // None a bill changes: said so, naming no law. The law of the whole list
  // the words fit best was named, and "students" named RSA 110-E, "driving"
  // RSA 287-G, laws nobody had asked about (the review of 26 October 2026).
  return {rows:rows.slice(0,RSA_MOST),miss:"",
    note:rows.length?"":rsaNone(`a law whose name has “${T.raw}” in it`)};
}
// The list and the line under the box as they stand: shut, or what is typed
// offered, the one the arrow keys are on by its number. `miss` is what was
// typed when Return found nothing to choose, until it is typed in again.
const RSA_OFF={open:false,act:"",miss:null};
let RSADRAW=null;
function rsaState(){
  if(!RSA_OFF.open)return {rows:[],note:"",act:-1};
  const r=rsaOffers(rsaText);
  if(!r.note&&RSA_OFF.miss===rsaText)r.note=r.miss;
  return {...r,act:r.rows.findIndex(x=>x.a===RSA_OFF.act)};
}
// Each offer: the number, and under it a chapter's name or a section's
// heading -- a section's chapter is offered with it, named once, rather than
// the same name under every section -- and how many bills at the right. A
// section was its number alone, "RSA 91-A:4 8", the bare numbers the person
// asked to be rid of (the review of 26 October 2026).
function rsaRows(st){
  return st.rows.map((r,i)=>{const law=r.a.indexOf(":")<0&&rsaLaw(r.a);
    const under=law?law[0]||"":r.a.indexOf(":")>=0?rsaHead(r.a):"";
    return `<li role="option" class="qoffer" id="rsaoffers-${i}" data-rsapick="${esc(r.a)}"
    aria-selected="${i===st.act}"><span class="rn"><b>RSA ${esc(r.a)}</b>${under
      ?`<span class="sr">, </span><span class="rt">${esc(under)}</span>`:""}</span>
    <span class="c">${Number(r.n).toLocaleString()}<span class="sr"> ${r.n===1?"bill":"bills"}</span></span></li>`;}).join("");
}
// The list drawn again in place, the box and the status line kept. `say`
// where what is typed changed: the status line says how many, or the line
// under the box. Shut, the status line is emptied with it: it went on saying
// "6 laws match" after Tab had shut the six (the review of 26 October 2026).
function rsaPaint(say){
  const box=document.getElementById("rsabox"),list=document.getElementById("rsaoffers");
  if(!box||!list)return;
  const st=rsaState(),note=document.getElementById("rsanote");
  list.innerHTML=rsaRows(st);list.hidden=!st.rows.length;
  box.setAttribute("aria-expanded",st.rows.length?"true":"false");
  if(st.act>=0){
    box.setAttribute("aria-activedescendant","rsaoffers-"+st.act);
    const on=document.getElementById("rsaoffers-"+st.act);
    if(on&&on.scrollIntoView)on.scrollIntoView({block:"nearest"});
  }else box.removeAttribute("aria-activedescendant");
  if(note){note.textContent=st.note;note.hidden=!st.note;}
  const s=document.getElementById("rsasay");
  if(s&&(say||!RSA_OFF.open))s.textContent=st.note||(!st.rows.length?"":st.rows.length===1
    ?"1 law matches; the down arrow chooses it.":`${st.rows.length} laws match; the down arrow chooses one.`);
}
// Return: the offer the arrow keys are on; else what was typed, where a bill
// changes it -- "540:", its sections not begun, is RSA 540; else, for words,
// the best of the offers.
function rsaEnter(){
  const r=rsaOffers(rsaText),T=rsaTyped(rsaText);
  const on=r.rows.find(x=>x.a===RSA_OFF.act);
  if(on)return on.a;
  if(T&&T.num)return rsaNumber();
  return T&&r.rows.length?r.rows[0].a:"";
}
// The number typed, where a bill here changes it: "91-A", "91-A:4", or
// "540:", its sections not begun, for RSA 540; "" for words, for a number
// begun ("21-") and for one no bill changes ("91").
function rsaNumber(){
  const T=rsaTyped(rsaText);if(!T||!T.num||T.dash)return "";
  const a=T.num.replace(/:$/,"");return RSA_N[a]?a:"";
}
// A law chosen, or "" for Clear, and the list drawn. The focus stays where
// the reader sent it (render keeps it, in the box drawn anew where it was in
// the box), and is put in the box, after its last letter, only `into` it:
// from the keyboard -- Return, or Clear's own button, which is gone once it
// is pressed -- never from a finger or the mouse: on a phone that brought the
// keyboard up over the bills just chosen (the review of 26 October 2026).
// Where there is no box, in the bill requests, Clear takes the group with
// it, and the focus goes to the head of the filter above it, which stays,
// rather than to the page.
function rsaChoose(a,into){
  clearTimeout(RSADRAW);RSA_OFF.open=false;RSA_OFF.act="";RSA_OFF.miss=null;
  sel.rsa.clear();if(a)sel.rsa.add(a);rsaText=a;
  render();
  const b=document.getElementById("rsabox");
  if(b){if(into){b.focus({preventScroll:true});const n=b.value.length;b.setSelectionRange(n,n);}return;}
  const hs=document.querySelectorAll("#facets .fhead"),h=hs[hs.length-1]||$("#year");
  if(h&&h.focus)h.focus({preventScroll:true});
}
function rsaGroup(inYear){
  const open=openGroups.has("rsa"),chosen=sel.rsa.size?[...sel.rsa][0]:"";
  // A TERM WHOSE BILLS SAY NO LAW, the bill requests (the review of 26
  // October 2026): nothing can be offered there or said not to change, so
  // there is no box; a law chosen in another term stays, as a ticked status
  // does, named with a line that says why it lists none, so it can be undone
  // where it was done.
  const told=hasRsa();
  if(!told&&!chosen)return "";
  let inner="";
  // Shut, nothing in it is drawn or counted, and the names are not fetched.
  if(open){
    rsaLawsLoad();
    // The link to read it, where the Laws pages have the chapter: one a bill
    // would write anew (RSA 194-G) has no page there yet.
    const page=!RSA_LAWS.data||rsaLaw(chosen);
    const line=chosen?`<p class="frsa">Bills that change <b>RSA ${esc(chosen)}</b>${esc(rsaOf(chosen))} &middot; `
      +(page?`<a href="${esc(rsaHref(chosen))}">Read the law</a> &middot; `:"")
      +`<button class="link" data-rsapick="">Clear</button></p>`:"";
    if(!told){
      inner=`<p class="fnone">${termNoun()==="bills"?"Which laws these bills change is not known."
        :"A bill request has no text yet, so the laws it would change are not known."}</p>`+line;
    }else{
      const c={};inYear.filter(b=>matches(b,"rsa")).forEach(b=>(b.rsa||[]).forEach(a=>{c[a]=(c[a]||0)+1;}));
      RSA_N=c;
      const st=rsaState();
      // "A few words", as the search box above says, rather than "a name",
      // which under the Sponsor filter's "Type a name…" read as a person's
      // (the review of 26 October 2026). Short enough for the box at 1280,
      // which has 250px for it: "A number like 91-A, or a few words" took
      // 257 and lost its last word; this takes 185 (measured in Chromium).
      inner=`<input class="sbox" id="rsabox" role="combobox" aria-autocomplete="list" aria-controls="rsaoffers"
        aria-expanded="${st.rows.length?"true":"false"}"${st.act>=0?` aria-activedescendant="rsaoffers-${st.act}"`:""}
        aria-label="A law’s RSA number, like 91-A, or a few words from its name" placeholder="Like 91-A, or a few words"
        value="${esc(rsaText)}" autocomplete="off" spellcheck="false">`
        +`<ul class="rsaoffers" id="rsaoffers" role="listbox" aria-label="Laws these bills change"${st.rows.length?"":" hidden"}>${rsaRows(st)}</ul>`
        +`<p class="fnone" id="rsanote"${st.note?"":" hidden"}>${esc(st.note)}</p><span class="sr" id="rsasay" role="status"></span>`
        +line;
    }
  }
  return `<div class="fgroup ${open?'open':''}"><button class="fhead" data-g="rsa"
    aria-expanded="${open}"><span>Laws Changed (RSA)</span>${chosen?`<span class="badge">1</span>`:""}
    <span class="chev">▸</span></button><div class="fbody whole" ${open?"":"hidden"}>${inner}</div></div>`;
}

/* THE FILTERS IN USE, IN ONE PLACE (the owner, 19 November 2026: "selected
   filters should be easily viewable and should have an x mark next to them
   to deselect them ... you have a prime sponsor selected, but you switch to
   a different term or apply a different filter that doesn't overlap and you
   have to scroll through to deselect that specific filter"). Every filter
   ticked is a pill here, the Sponsor group's pill's look, saying which filter
   it is and what, with an × that takes that one off (a button, "Remove
   filter: ..."); "Include co-sponsored bills" is one while a sponsor is
   chosen; two or more and "Clear all" ends the row. Nothing ticked, no bar.
   The address follows, as it follows every filter (render, addressList).
   A FILTER KEPT ACROSS A TERM IS KEPT, AND SAYS SO. A filter that names no
   bill of the term in view -- a sponsor who did not serve then, a tag no bill
   of it carries -- stays (dropping it would change the list unseen) and is
   drawn muted and dashed, its hover and a line under the bar saying it
   matches nothing in this term. And where the filters together list nothing
   though each lists something, each pill whose removal alone would list
   bills again is marked, with how many on its hover, and the line says so.
   WHERE IT GOES: above the results (FBAR_PLACE "results"), where it is in
   view on a phone with the panel shut and beside the count it explains; or,
   "facets", at the top of the filter panel, sticking there as the panel
   scrolls. */
let FBAR_PLACE="results";
// The result's length as render() last drew it, for the bar in the panel.
let FBAR_N=null;
const FBAR_KEYS=[["status","Status"],["type","Bill type"],["committee","Committee"],["topic","Topic"],
  ["tag","Tag"],["sponsor","Sponsor"],["party","Party"],["rsa","Law"],["voteday","Vote day"]];
function fbarShow(k,v){
  if(k==="tag")return (tagOf(v)||{}).name||v;
  if(k==="sponsor")return sponsorShow(v);
  if(k==="type")return TYPE_NAME[v]||v;
  if(k==="rsa")return "RSA "+v;
  return v;
}
// Whether a filter names any bill of the term in view, the others aside.
function fbarHas(k,v,rows){
  if(k==="cosp")return true;
  if(k==="tag")return rows.some(b=>tagIdsOf(b).includes(v));
  if(k==="voteday")return rows.some(b=>(b.votedays||[]).includes(v));
  if(k==="rsa")return rows.some(b=>rsaHas(b,v));
  return rows.some(b=>facetVals(b,k).includes(v));
}
function fbarItems(){
  const out=[];
  for(const [k,name] of FBAR_KEYS)for(const v of sel[k]||[])out.push({k,v,name,show:fbarShow(k,v)});
  if(withCosp&&sel.sponsor.size)out.push({k:"cosp",v:"1",name:"",
    show:termNoun()==="bills"?"Co-sponsored bills included":"Co-sponsored requests included"});
  return out;
}
// How many the list would hold without this one filter.
function fbarWithout(it){
  if(it.k==="cosp"){withCosp=false;const n=IDX.filter(b=>matches(b)).length;withCosp=true;return n;}
  sel[it.k].delete(it.v);
  const n=IDX.filter(b=>matches(b)).length;
  sel[it.k].add(it.v);
  return n;
}
function filterBarHtml(n){
  const items=fbarItems();
  if(!items.length)return "";
  const rows=IDX.filter(inTermOf),noun=termNoun(),where=termPhrase();
  for(const it of items)it.none=!fbarHas(it.k,it.v,rows);
  // Each list something, and together nothing: which one alone is in the way.
  const stuck=n===0&&items.length>1&&!billNumbers(query)&&!items.some(it=>it.none);
  if(stuck)for(const it of items)it.without=fbarWithout(it);
  const said=it=>it.name?`${it.name}: ${it.show}`:it.show;
  const pills=items.map(it=>{
    const tip=it.none?`Matches no ${noun} ${where}`
      :it.without?`Without this, ${it.without.toLocaleString()} ${it.without===1?noun.replace(/s$/,"")+" matches":noun+" match"}`:"";
    return `<span class="pill fpill${it.none?" none":""}${it.without?" fblock":""}"${tip?` title="${esc(tip)}"`:""}>`
      +`<span class="fv">${it.name?`<span class="fk">${esc(it.name)}:</span> `:""}${esc(it.show)}</span>`
      +(tip?`<span class="sr"> (${esc(tip)})</span>`:"")
      +`<button type="button" class="fx" data-unfilter="${esc(it.k)}" data-v="${esc(it.v)}" aria-label="${
        esc("Remove filter: "+said(it))}">×</button></span>`;
  }).join("");
  const note=items.some(it=>it.none)
    ?`A dashed filter matches no ${noun} ${where}.`
    :stuck?(items.some(it=>it.without)?`No ${noun.replace(/s$/,"")} matches all of these together. Removing an outlined one lists some again.`
      :`No ${noun.replace(/s$/,"")} matches all of these together.`):"";
  return `<div class="fbar" role="region" aria-label="Filters in use">${pills}${
    items.length>1?`<button type="button" class="link fclear" data-fclear="1">Clear all</button>`:""}${
    note?`<p class="fbarnote">${esc(note)}</p>`:""}</div>`;
}
// The bar above the results: in #fbar, made before the summary where the
// page has none; hidden on a bill's own view and with nothing ticked.
function drawFilterBar(n){
  const html=n==null||FBAR_PLACE!=="results"?"":filterBarHtml(n);
  let el=document.getElementById("fbar");
  if(!el){
    const main=document.getElementById("main"),sum=document.getElementById("summary");
    if(!html||!main||!sum||!main.insertBefore)return;
    el=document.createElement("div");el.id="fbar";main.insertBefore(el,sum);
  }
  if(el.innerHTML!==html)el.innerHTML=html;
  el.hidden=!html;
}
// A filter taken off from its pill, or all of them; from the keyboard, the
// focus goes to the pill now where it was, or to the search box.
function unfilter(k,v,kbd,at){
  if(k==="cosp")withCosp=false;
  else if(sel[k]){sel[k].delete(v);if(k==="rsa")rsaText="";}
  render();
  if(kbd){const xs=document.querySelectorAll(".fbar .fx");
    const to=xs[Math.min(at||0,xs.length-1)]||$("#q");if(to&&to.focus)to.focus();}
}
function clearFilters(kbd){
  Object.values(sel).forEach(s=>s.clear());withCosp=false;rsaText="";RSA_OFF.open=false;render();
  if(kbd){const q=$("#q");if(q&&q.focus)q.focus();}
}

function renderFacets(){
  const inYear=IDX.filter(inTermOf);
  const cnt=(k,ig)=>{const c={};inYear.filter(b=>matches(b,ig)).forEach(b=>{
    facetVals(b,k).forEach(v=>{if(v)c[v]=(c[v]||0)+1;});});return c;};
  const present=k=>[...new Set(inYear.flatMap(b=>facetVals(b,k)).filter(Boolean))].sort();
  let h="";
  // STATUS AND BILL TYPE FIRST (the person, 10 October 2026): the two that
  // open by default head the list, above Committee, Topic and Sponsor.
  // No "Year Filed" facet. The term picker above the list already chooses
  // the biennium, and splitting one term into its two filing years was a
  // second control for a distinction the card prints on its own. (The
  // <select id="year"> is the TERM picker, despite its id, and stays.)
  // THE CATEGORIES (statusCat, above), each in its own chip's colour and in
  // their one order, and only those a bill of this term is in (all of them
  // on All Terms): the person, 8 October 2026, "Hide at zero". The first
  // five were offered in every term at first, so that the list kept its
  // shape, and an ended term offered In Progress and Tabled at none. A
  // category a reader has ticked stays, at none, wherever they take it --
  // into a term with no bill in it, or into the requests, which have no
  // status yet and are otherwise offered no Status filter at all -- so the
  // empty list can be seen to be its doing and undone where it was done. It
  // offered the chip's words, a stage at a time, and before that four kinds
  // -- In progress, Became law, Killed, Vetoed -- with no way to ask for
  // interim study.
  const cats=catsOffered(new Set(present("status")),sel.status);
  if(cats.length)h+=fgroup("status","Status",cats,
    cnt("status","status"),false,v=>CATCLASS[v]||"");
  // WHAT KIND OF MEASURE (TYPE_NAME), in the person's order (TYPEORDER), each
  // as its letters and its name. A type ticked in another term stays on
  // offer, at none, so it can be unticked where it lists nothing; so does a
  // ticked category above.
  h+=fgroup("type","Bill Type",[...new Set([...present("type"),...sel.type])].sort(typeCmp),
    cnt("type","type"),false,null,
    v=>`<span class="tname"><b class="tcode">${esc(v)}</b>${
      TYPE_NAME[v]?`<span>${esc(TYPE_NAME[v])}</span>`:""}</span>`);
  // A committee or topic ticked in another term stays on offer, at none, so
  // it can be unticked on its own where it lists nothing.
  // NO COMMITTEE FILTER WHERE NO REQUEST HAS A COMMITTEE (the owner, 13
  // November 2026: "Committee should not be one of the search filters until
  // bills are assigned to a certain committee ... it's just blank on the LSRs
  // search"). It is offered the day any request names one, by itself, and a
  // committee ticked elsewhere stays, so it can be unticked.
  {const cm=[...new Set([...present("committee"),...sel.committee])].sort();
   if(termNoun()==="bills"||cm.length)h+=fgroup("committee","Committee",cm,cnt("committee","committee"));}
  // ONE NAME FOR THE GROUP IN EVERY TERM (the owner, 14 November 2026: "remove
  // the topic from title label"). A request's topic is read from its title
  // (request_topics.py), and one it cannot place is Miscellaneous, listed here.
  h+=fgroup("topic","Topic",[...new Set([...present("topic"),...sel.topic])].sort(),cnt("topic","topic"),true);
  // TAGS:BEGIN
  h+=tagGroup(inYear);
  // TAGS:END
  // THE PRIME SPONSOR'S PARTY is a choice inside the Sponsor group it narrows
  // (the owner, 10 November 2026), below the name box and the co-sponsorship
  // box: a short list shown whole, in the legislators' chip shape and colour
  // (.mchip), where a party chosen in another term stays, at none, so it can
  // be unticked.
  const pc=cnt("party","party");
  const pOpts=[...new Set([...present("party"),...sel.party])].sort(partyCmp);
  const partyHtml=`<div class="fsub"><div class="fsubh">Prime sponsor’s party</div>${
    pOpts.map(v=>`<label class="fopt ${!pc[v]&&!sel.party.has(v)?'off':''}"><input type="checkbox" data-f="party" value="${esc(v)}" ${sel.party.has(v)?"checked":""}>
      <span>${partyShow(v)}</span><span class="c">${(pc[v]||0).toLocaleString()}</span></label>`).join("")}</div>`;
  h+=fgroup("sponsor","Sponsor",present("sponsor"),cnt("sponsor","sponsor"),true,null,null,partyHtml,sel.party.size);
  // THE STATUTE, where the Floor Vote Day filter was (the person, 11 October
  // 2026): Laws Changed (RSA) since 26 October, a box that offers the laws
  // these bills change by number or by name (rsaGroup), and the law itself
  // one link away. A vote day an old address names still filters; the group
  // is no longer drawn. Not drawn either in a term whose bills say no law,
  // unless a law is chosen (rsaGroup).
  h+=rsaGroup(inYear);
  if(Object.values(sel).some(s=>s.size))h+=`<button class="link" id="clear" style="margin-top:12px">Clear all filters</button>`;
  // The filters in use, at the panel's top where the bar is put there (FBAR_PLACE).
  if(FBAR_PLACE==="facets"&&FBAR_N!=null)h=filterBarHtml(FBAR_N)+h;
  // Replacing innerHTML resets scrollTop to zero. Capture it first and put it
  // back in the same tick, before anything is painted, or every tick of a
  // checkbox throws the reader back to the top of the list.
  const fx=$("#facets");
  const keep=fx?fx.scrollTop:0;
  const inner=fx?fx.querySelectorAll(".fbody"):[];
  const innerKeep=[...inner].map(el=>el.scrollTop);
  // The checkbox just ticked, or the group head just pressed, is one of the
  // things replaced: focus goes back on its copy once the scroll is restored
  // (focusKey, by repaint).
  const held=focusKey();
  // And the caret in the Laws Changed box, where the laws' names arrive
  // while it is being typed in (rsaLawsLoad).
  const ae=document.activeElement;
  const caret=ae&&ae.id==="rsabox"&&ae.selectionStart!=null?[ae.selectionStart,ae.selectionEnd]:null;
  fx.innerHTML=h;
  fx.scrollTop=keep;
  facetBadge();
  [...fx.querySelectorAll(".fbody")].forEach((el,i)=>{
    if(innerKeep[i]!==undefined)el.scrollTop=innerKeep[i];
  });
  refocus(held);
  const rb=caret&&document.getElementById("rsabox");
  if(rb&&rb===document.activeElement&&rb.setSelectionRange)rb.setSelectionRange(caret[0],caret[1]);
}
// THE COUNT HAS TO BE VISIBLE WITH THE PANEL SHUT. A reader who filtered by
// topic, scrolled, and came back to a closed panel would otherwise have no
// way of knowing why the list is short. Same badge the groups carry.
function facetBadge(){
  const ftb=document.getElementById("ftoggle");
  if(!ftb)return;
  ftb.hidden=false;
  const on=Object.values(sel).reduce((n,s)=>n+s.size,0);
  const bd=ftb.querySelector(".badge");
  if(bd){bd.textContent=on?String(on):"";bd.hidden=!on;}
}
// THE PANEL IS DRAWN ONLY WHERE IT CAN BE SEEN (the phone audit of 25
// October 2026). render() rebuilt it on every letter typed, counting every
// bill of the term once for each group, behind a button nobody had pressed:
// below 60em the panel is shut until its button opens it (app.css, 5d), and
// it is hidden beside one bill and on a page that is not the list. Shut, the
// list redraws its button's badge alone; the button opening it, or a window
// widened past 60em, draws the panel as it stands.
const FACETS_NARROW=typeof matchMedia==="function"?matchMedia("(max-width:59.9375em)"):null;
function facetsShut(){
  const sh=document.querySelector(".shell"), c=sh?sh.classList:null;
  return !c||c.contains("focused")||c.contains("nofacets")
    ||(!!FACETS_NARROW&&FACETS_NARROW.matches&&!c.contains("fopen"));
}
if(FACETS_NARROW&&FACETS_NARROW.addEventListener)
  FACETS_NARROW.addEventListener("change",()=>{if(!facetsShut())renderFacets();});

// THE SIDE THAT PREVAILED, SAID AS WELL AS TICKED (the accessibility sweep
// of 29 October 2026). The tick beside a vote's winning side was read aloud
// as "check mark", or not at all, and nothing else on the row said which
// side had won: the tick is hidden from a screen reader now, and a word the
// eye does not see says it -- "Yes (prevailed)". Every tally's tick is this
// one (simpleDonut, donut's party rows, ballotRing), in the page's language.
function wonMark(){
  return `<span class="won" title="${esc(tr("vote.won_title","this side prevailed"))}" aria-hidden="true">\u2713</span>`
    +`<span class="sr"> ${esc(tr("vote.won_sr","(prevailed)"))}</span>`;
}
function simpleDonut(rc,bid,i,what){
  // A division vote is counted but anonymous. Same ring, same colours, same
  // threshold line as a roll call -- the difference between the two is who is
  // named, not how the count should look. It used to be drawn in a different
  // palette with no threshold at all, which made the same 191 to 158 look like
  // a different kind of vote.
  const y=rc.yeas||0,n=rc.nays||0,tot=(y+n)||1;
  const R=60,C=2*Math.PI*R,GAP=32,gap=C*GAP/360,avail=C-gap-C*1.4/360;  // a hair's break where Yes meets No (ring 1c)
  const won=!!rc.passed;
  const seg=(len,fill,sideWon)=>`<circle r="${R}" cx="86" cy="86" fill="none" stroke="${fill}"
    stroke-width="24" opacity="${sideWon?1:.75}"
    stroke-dasharray="${len} ${C-len}" stroke-dashoffset="${-gap/2}"></circle>`;
  const need=rc.threshold_needed||Math.floor(tot/2)+1;
  const frac=Math.min(1,Math.max(0,need/tot));
  const a=(180+GAP/2+(360-GAP)*frac)*Math.PI/180;
  // No mark where the record says more than a majority was needed and the
  // count it was needed of is not on record -- three fifths of the members in
  // office, on a division, where nobody's ballot was recorded. A majority mark
  // there would be a wrong one.
  // The rule rides on the mark as a roll call's does (17 October 2026): a
  // division on a constitutional amendment now carries three fifths of the
  // members in office, and "237 needed" alone does not say of what.
  const tick=rc.threshold_unknown?"":marker(a,R,need,rc.threshold_rule||"");
  return `<div class="votewrap"><svg class="donut" viewBox="0 0 172 206" width="172" height="206"
    role="img" aria-label="${what||"Division vote"}, ${y} yes to ${n} no, needing ${
      rc.threshold_unknown?"more than a majority":need}${
      rc.threshold_rule?`, ${esc(rc.threshold_rule)}`:""}">
    <g transform="rotate(90 86 86)">${seg(avail*y/tot,"var(--yes)",won)}</g>
    <g transform="translate(172,0) scale(-1,1)"><g transform="rotate(90 86 86)">${seg(avail*n/tot,"var(--no)",!won)}</g></g>
    ${tick}${yn(GAP,R,won)}
    ${score(y,n,won)}</svg>
    <div class="legend">
      <div class="lrow"><span class="sw" style="background:var(--yes)"></span>
        <span>Yes${won?wonMark():""}</span>
        <span class="c">${y}</span></div>
      <div class="lrow"><span class="sw" style="background:var(--no)"></span>
        <span>No${won?"":wonMark()}</span>
        <span class="c">${n}</span></div></div></div>`;
}

/* WHO PRESIDED, BY THE OFFICE THEY HELD THAT DAY (the person, 9 October
   2026: Rep. Steven Smith "is the deputy speaker and sometimes fills in for
   Sherman Packard if he has other business, as does Jim Kofalt occasionally
   as speaker pro temp"). A roll call records its presiding officer as a
   ballot and nothing of their office, so the list under Presiding said
   "Rep. Steven Smith (R)" with nothing to say why it was him. officers.json
   (build_site_v2.build_officers) is who held the chair's offices on which
   days, read from the journals and the calendars, keyed by the sort key the
   ballots carry; it is asked for the first time a presiding ballot is
   drawn. A member the record gives no office that day is listed as before. */
let OFFICERS=null;      // null while unasked, [] while asked or unavailable
function needOfficers(){
  if(OFFICERS)return;
  OFFICERS=[];
  fetch(DATA("officers.json"))
    .then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status)))
    .then(j=>{OFFICERS=(j&&j.officers)||[];repaint();})
    .catch(()=>{});     // the ballots are listed as they were
}
function presidingOffice(rc,m){
  if(!m||m.v!=="Presiding")return "";
  needOfficers();
  const d=String(rc.date||"");
  const o=OFFICERS.find(t=>t.b===rc.body&&t.s===m.s&&t.from<=d&&d<t.to);
  return o?o.office:"";
}
// One member in a roll call's list of names, and under it their office where
// they presided over it: on the same line, "Deputy Speaker of the House"
// broke after "Deputy" in a 250px column.
function ballotCell(rc,m){
  const o=presidingOffice(rc,m);
  return `<div class="m" translate="no">${esc(m.n)}${o?`<span class="p mo" translate="yes">${esc(o)}</span>`:""}</div>`;
}

// THE BALLOTS AGAINST THE COUNT (the owner, 23 October 2026, who saw one
// Republican ballot drawn as a whole ring under a count of 214-119 and took
// the site for broken). The party ring is drawn from the members' ballots,
// and its proportions are only true where those ballots add up to the
// clerk's count. Where they do not, the ring is the count's own (the
// division's ring) and a line says why; BALLOT_SLACK is how far apart the
// two may be and still be drawn by party. None, because none is needed:
// measured that day on all 9,565 roll calls of 1999-2026, every card's Yea
// and Nay ballots add up to its count exactly -- rollcall_parser makes the
// ballots the headline and keeps the 14 summaries that disagree as "stated"
// -- so the count's ring is drawn only for a record that is broken.
const BALLOT_SLACK=0;
const BALLOT_GAP_NOTE=`<p class="note ballotgap">The list of members’
      votes does not add up to the recorded count, so the ring shows the count alone.</p>`;
function ballotsAddUp(rc){
  let y=0,n=0;
  for(const tl of Object.values(rc.tally||{})){y+=tl.Yea||0;n+=tl.Nay||0;}
  return Math.abs(y-(rc.yeas||0))<=BALLOT_SLACK&&Math.abs(n-(rc.nays||0))<=BALLOT_SLACK;
}
function donut(bid,i,rc){
  if(!ballotsAddUp(rc))
    return simpleDonut(rc,bid,i,"Roll call")+BALLOT_GAP_NOTE;
  // Yes on the LEFT in green, no on the RIGHT in red, growing up from a gap at
  // six o'clock. Green for yes and red for no is the chamber's own convention
  // -- the buttons on a member's desk -- so it describes the vote rather than
  // judging it. Nothing here relies on telling the two apart by colour: the
  // Y and N under the ring, the gap and the legend all carry it, which matters
  // because red and green are the pair most readers cannot separate.
  const yes=[],no=[];
  for(const[p,tl]of Object.entries(rc.tally||{})){
    if(tl.Yea)yes.push({key:`${p}-Yea`,p,side:"Yea",n:tl.Yea});
    if(tl.Nay)no.push({key:`${p}-Nay`,p,side:"Nay",n:tl.Nay});
  }
  // Biggest group nearest the gap, smallest nearest the top. The two sides
  // meet at twelve o'clock, so ordering each one this way puts the party that
  // carried it at the base and the members who crossed over adjacent to each
  // other across the meeting point -- which is where you compare them. The
  // old order left one crossover group at the base of one arc and the other at
  // the top of the other, as far apart as the ring allows.
  yes.sort((a,b)=>b.n-a.n);
  no.sort((a,b)=>b.n-a.n);
  const segs=yes.concat(no);
  // The ring keeps the order above -- its geometry puts crossovers adjacent
  // at twelve o'clock. The legend does not follow it: read as a list,
  // R-Yes, R-No, D-Yes, D-No puts each party's split on adjacent rows.
  const rows=segs.slice().sort((a,b)=>byParty(a.p,b.p)||yeaFirst(a.side,b.side));
  const total=segs.reduce((a,s)=>a+s.n,0)||1;
  // A wider gap: at ten degrees the two sides read as one ring with a nick in
  // it. At twenty-five they read as two sides of a question.
  const R=60,C=2*Math.PI*R,GAP=32,gap=C*GAP/360,avail=C-gap-C*1.4/360;  // a hair's break where Yes meets No (ring 1c)
  const key=`${bid}|${i}`,chosen=segSel[key];
  // At rest each side is one unbroken colour, because the first question is
  // whether it passed and a ring cut into party blocks answers a different one
  // before it is asked. The divisions appear when a group is chosen, which is
  // the moment they are what you are looking at.
  const PART=chosen?C*1.4/360:0;
  const arc=(list,fill,sideWon)=>{let off=gap/2;return list.map(s=>{
    const len=Math.max(0,avail*s.n/total-PART),o=-off;off+=len+PART;
    // The losing side sits back a quarter, so which way it went reads before
    // the numbers do. A chosen group overrides that: then the question is who,
    // not which.
    const dim=chosen?(chosen===s.key?1:.28):(sideWon?1:.75);
    return `<circle r="${R}" cx="86" cy="86" fill="none" stroke="${fill}" stroke-width="24"
      stroke-dasharray="${len} ${C-len}" stroke-dashoffset="${o}" opacity="${dim}"
      data-seg="${key}|${s.key}"></circle>`;
    }).join("");};
  // Where the yes side had to reach. rollcall_outcomes works this out per
  // motion, so a veto override marks two thirds of those voting and passing a
  // CACR three fifths of the members in office, which can sit beyond the ring
  // entirely. Without it a chart showing 204 to 116 looks like a comfortable
  // win, and that vote failed. Where the record says a vote needed more than a
  // majority without saying of what (threshold_unknown), no mark is drawn
  // rather than a majority mark that would be wrong; the note says why.
  const voting=(rc.yeas||0)+(rc.nays||0);
  const need=rc.threshold_needed||Math.floor(voting/2)+1;
  const frac=voting?Math.min(1,Math.max(0,need/voting)):0.5;
  const a=(180+GAP/2+(360-GAP)*frac)*Math.PI/180;
  // The ring is 24 wide about radius R (ring 1c), so its edges are at R-12 and R+12. The
  // tick starts flush with the inner edge and runs six past the outer one:
  // grounded on the inside, proud on the outside, so it reads as a mark
  // against the ring rather than a line drawn through it.
  const tick=(voting&&!rc.threshold_unknown)?marker(a,R,need,rc.threshold_rule):"";
  const won=!!rc.passed;
  const circles=`<g transform="rotate(90 86 86)">${arc(yes,"var(--yes)",won)}</g>
    <g transform="translate(172,0) scale(-1,1)"><g transform="rotate(90 86 86)">${arc(no,"var(--no)",!won)}</g></g>`;
  // A check beside every group on the side that prevailed. Which side won is
  // the first thing anyone wants from a vote, and it should not have to be
  // worked out by comparing two numbers against a threshold.
  // THE SWATCH IS THE PARTY'S COLOUR: red, blue and purple, with the side in
  // words beside it (the owner's walk of the release candidate, 30 October
  // 2026). The audit of 25 October (S1) had made it the side's green or
  // salmon, the ring's, so that every row's key read the same as a division
  // vote's; the owner wants the parties told apart at a glance. A division's
  // legend, which has no parties, stays Yes and No.
  const legend=rows.map(s=>{
    const winner=(s.side==="Yea")===won;
    return `<button type="button" class="lrow ${chosen===s.key?'sel':''}" aria-pressed="${chosen===s.key}" data-seg="${key}|${s.key}">
    <span class="sw" style="background:${PARTY_COLOR[s.p]||"var(--ink-2)"}"></span>
    <span>${PARTY_NAME[s.p]||s.p} — ${s.side==="Yea"?"Yes":"No"}${
      winner?wonMark():""}</span>
    <span class="c">${s.n}</span></button>`;}).join("");
  const others=OTHER.map(([st,label])=>({st,label,n:(rc.members||[]).filter(m=>m.v===st).length})).filter(o=>o.n);
  const oTot=others.reduce((a,o)=>a+o.n,0);
  // "DID NOT VOTE", NOT "OTHER ... NOT IN CHART" (17 October 2026): every
  // ballot here is a member who cast no yes or no -- presiding, excused or
  // absent -- which is what the reader needs to know of them.
  const oRows=others.length?`<div class="othergrp"><div class="otherhd">Did not vote — ${oTot}</div>
    ${others.map(o=>`<button type="button" class="lrow ${chosen==="other-"+o.st?'sel':''}" aria-pressed="${chosen==="other-"+o.st}" data-seg="${key}|other-${o.st}">
    <span class="sw sw-o"></span><span>${o.label}</span><span class="c">${o.n}</span></button>`).join("")}</div>`:"";
  let list="";
  if(chosen){
    const grid=a=>`<div class="mgrid">${a.map(m=>ballotCell(rc,m)).join("")}</div>`;
    if(chosen.startsWith("other-")){
      const st=chosen.slice(6),o=OTHER.find(x=>x[0]===st)||[st,st,""];
      const names=(rc.members||[]).filter(m=>m.v===st);
      list=`<div class="mlist"><h3>${o[1]} — ${names.length}</h3>
        <p class="note" style="margin:0 0 9px">${o[2]}</p>${grid(names)}</div>`;
    }else{
      const[p,side]=chosen.split("-");
      const names=(rc.members||[]).filter(m=>m.p===p&&m.v===side);
      list=`<div class="mlist"><h3>${PARTY_NAME[p]||p}s who voted ${side==="Yea"?"yes":"no"} — ${names.length}</h3>${grid(names)}</div>`;
    }
  }
  return `<div class="votewrap"><svg class="donut" viewBox="0 0 172 206" width="172" height="206"
    role="img" aria-label="Votes by party: ${rows.map(s=>`${PARTY_NAME[s.p]||s.p} ${s.side==='Yea'?'yes':'no'} ${s.n}`).join(", ")}. ${
      rc.threshold_unknown?"Needed more than a majority":
      rc.threshold_rule?`Needed ${need}, ${esc(rc.threshold_rule)}`:`Needed ${need} for a majority`}.">
    ${circles}${tick}${yn(GAP,R,won)}
    ${score(rc.yeas,rc.nays,won)}</svg>
    <div class="legend">${legend}${oRows}</div></div>${list}`;
}

// Y and N sit either side of the gap, on the side whose votes they are. The
// winner is bold, which is the same fact the ring shows, said a second way for
// anyone who cannot use the first.
// What the yes side had to reach, as a triangle at the rim pointing in at the
// ring. A dashed line crossing the band read as part of the chart's furniture;
// a mark outside it, aimed at the point it is about, reads as a pointer.
function marker(a,R,need,rule){
  // Tip ON the outer edge, base further out. It used to point from outside to
  // a tip nine pixels INSIDE the band, which read as part of the ring rather
  // than as something aimed at it.
  const tip=R+14, out=R+14+11, half=6.5;
  const px=(r,off)=>[86+r*Math.sin(a+off), 86-r*Math.cos(a+off)];
  const [tx,ty]=px(tip,0);
  const [lx,ly]=px(out,-half/out);
  const [rx,ry]=px(out,half/out);
  return `<polygon points="${tx.toFixed(1)},${ty.toFixed(1)}
    ${lx.toFixed(1)},${ly.toFixed(1)} ${rx.toFixed(1)},${ry.toFixed(1)}"
    fill="var(--ink)"><title>${need} needed${rule?` \u2014 ${esc(rule)}`:""}</title></polygon>`;
}

function yn(GAP,R,won){
  // YES AND NO IN WORDS (the person, 14 October 2026, ring 1c): under the
  // two ends of the ring, set wider apart than the ends themselves so each
  // reads as its side's label, the side that carried in bold. They were a
  // 30px Y and N with the winner underlined.
  // --ink-2 FOR THE LOSING WORD, never a token that does not exist: an
  // unresolved var() in an SVG fill falls back to black without a warning
  // (see the note on --ink-3 in the history of this function).
  const Y=190;
  const at=(x,txt,won)=>`<text x="${x}" y="${Y}" text-anchor="middle" font-size="17"
      font-weight="${won?700:400}" fill="var(--ink${won?"":"-2"})">${txt}</text>`;
  return at(36,"Yes",won)+at(136,"No",!won);
}

// The count in the middle, with the side that prevailed in bold.
//
// PREVAILED, not the larger number. A veto override at 204 to 116 has more
// yeses and still failed, because it needed two thirds; bolding 204 would say
// the yes side won a vote it lost. The threshold tick on the ring shows why,
// and this agrees with it.
function score(y,n,won){
  // The tally in the serif, and under it in small capitals whether the vote
  // carried (ring 1c, 14 October 2026) -- the word, not a bolder number, says
  // which side prevailed, which on a failed override is the smaller one.
  return `<text x="86" y="90" text-anchor="middle" font-size="18" font-weight="600"
    style="font-family:var(--serif)" fill="var(--ink)" font-variant-numeric="tabular-nums">${y}\u2013${n}</text>
    <text x="86" y="109" text-anchor="middle" font-size="13" font-weight="700" letter-spacing="1"
    fill="var(${won?"--st-law":"--st-done"})">${won?"PASSED":"FAILED"}</text>`;
}

function fullRecord(bid,i,rc){
  const k=`${bid}|${i}`;
  if(!fullOpen.has(k))return `<button type="button" class="discl" aria-expanded="false" data-full="${k}">View full voting record →</button>`;
  // Sorted on the surname-first key, not on what is displayed: ordering
  // "Rep. Jodi Nelson (R)" alphabetically groups 400 members by honorific
  // and then by first name.
  const col=(v,p)=>(rc.members||[]).filter(m=>m.v===v&&(p==null||(m.p||"X")===p))
    .sort((a,b)=>(a.s||a.n||"").localeCompare(b.s||b.n||""));
  const grid=a=>`<div class="mgrid">${a.map(m=>ballotCell(rc,m)).join("")}</div>`;
  const sect=([st,label,blurb])=>{const a=col(st);return a.length?`<div class="mlist">
    <h3>${label} — ${a.length}</h3><p class="note" style="margin:0 0 9px">${blurb}</p>${grid(a)}</div>`:"";};
  const y=col("Yea"),n=col("Nay"),tot=(rc.members||[]).length;
  // One pair of columns per party, Republicans first, then Democrats, then
  // anyone else: a party's yea and nay sit side by side, so its split is read
  // across one row rather than hunted for in two lists 400 names long. Headed
  // Yes and No, as the legend above them is: "Republican Yea" under
  // "Republican — Yes" was two words for one side (the audit of 25 October
  // 2026, S1).
  const parties=[...new Set((rc.members||[]).filter(m=>m.v==="Yea"||m.v==="Nay")
    .map(m=>m.p||"X"))].sort(byParty);
  const pair=p=>{const py=col("Yea",p),pn=col("Nay",p),nm=PARTY_NAME[p]||p;
    return `<div class="full"><div><h3>${nm} Yes — ${py.length}</h3>${grid(py)}</div>
    <div><h3>${nm} No — ${pn.length}</h3>${grid(pn)}</div></div>`;};
  return `<button type="button" class="discl" aria-expanded="true" data-full="${k}">Hide full voting record</button>
    ${parties.map(pair).join("")}
    ${OTHER.map(sect).join("")}
    <p class="note" style="margin-top:12px">All ${tot} recorded members accounted for:
      ${y.length} yes, ${n.length} no, ${tot-y.length-n.length} not voting.</p>`;
}

/* ---- the panes -------------------------------------------------------
   One function per tab. This was one 472-line function holding 26 consts
   in a single scope, and three times in one day a template literal read
   one of them before its line ran: a blank card, with the bill's data
   already fetched and sitting in hand.

   These are function DECLARATIONS rather than consts holding arrows.
   Declarations are hoisted and initialised before any of this runs, so
   the order they appear in cannot be got wrong. Order still matters
   inside each one, and each one is now short enough to see it.

   b is the index row, d the fetched detail. rsa is passed in rather than
   rebuilt: it compiles a RegExp from the bill's own statute citations,
   two of these need it, and a parameter says so where scope would not. */

// Pure and identical for every bill, so built once here rather than
// rebuilt inside a map callback that runs for each of 2,234 of them.
// How a vote was taken, title-cased because every place this appears is a
// LABEL beside a date rather than a clause in a sentence: "12 March 2025 ·
// House · Voice Vote". Prose elsewhere still says "decided on a voice vote" in
// lower case, which is correct there and is not this constant.
const AVK={VV:"Voice Vote",DV:"Division Vote",RC:"Roll Call"};
// A committee report's colour, from what was MOVED rather than from who won.
//
// It used to be chosen from `side` alone: Committee and Majority green,
// Minority red. So a unanimous committee recommending a bill be killed got
// the same green as one recommending it pass, and a minority that wanted it
// to pass got the red. 1,248 of 2,637 chips read as the opposite of the
// motion they label -- 556 of them a whole committee's Inexpedient to
// Legislate shown in the colour of approval.
//
// Which side prevailed is already on the row: the Majority/Minority label
// sits to the left of the chip and the committee's vote beside it, so
// nothing is lost by colouring the motion instead.
//
// AN INTERIM STUDY COMMITTEE'S REPORT (the person's walk of the preview, 30
// October 2026): green where it recommends the subject for future
// legislation, red where it does not, and no colour where it makes no
// recommendation -- the clerks' "Without Recomendation" and "No
// Recommendation" among them. First, so that "NOT RECOMMENDED" is read before
// "RECOMMENDED", and before the motions below. As the clerks varied it too
// (src/parse/interim_statements.py): "Not Recommended for Further
// Legislation" (SB 366 of 2010), "Not Recommended for Legislation" (HB 1415
// of 2006).
// A report that states none of the three ("Interim Study Report filed") is
// plain, as one without a recommendation is, and not the orange of the
// motion to study below.
const RECCOLOUR=[[/\b(?:WITHOUT|NO)\s+RECOMM?ENDATION\b/i,""],
                 [/\bNOT\s+RECOMMENDED\b/i,"s-done"],
                 [/\bRECOMMENDED\s+FOR\b/i,"s-law"],
                 [/\bINTERIM\s+STUDY\s+REPORT\b/i,""],
                 [/INEXPEDIENT/i,"s-done"],
                 [/INTERIM\s+STUDY|RE-?REFER/i,"s-study"],
                 [/OUGHT\s+TO\s+PASS/i,"s-law"]];
const recColour=r=>{const m=RECCOLOUR.find(([re])=>re.test(r||""));
  return m?m[1]:"";};
// A committee's recommendation as a chip, with its vote in brackets where the
// record carries one (the owner's walk of dry run 8, 8 November 2026). The
// tally is held whole so that a phone does not break it after the dash.
const recChip=(rec,vote)=>tallyWhole(chip(titleWords(rec)+(vote?` (${vote})`:""),`cstat ${recColour(rec)}`));
// Who signed in for and against the bill at a hearing.
//
// Counts only, deliberately. The General Court's sign-in sheet carries a name,
// a town and often written testimony for each of some 400,000 rows, and almost
// every one is a member of the public who signed a committee's sheet rather
// than a public figure. The number is the civic fact; the person is not this
// site's to republish.
//
// "dated" is the difference between a fact and a number that looks like one:
// with it the count is this hearing's, without it the database had the bill
// but not this date and the figure covers every hearing the bill had.
// ON THE VIDEOS TAB THE COUNTS ARE UNDER A HEADING OF THEIR OWN, below the
// moments (the owner, 19 November 2026), in their chips' colours as the
// docket's lines draw them (signins): support green, oppose red, neutral
// grey. The moments are round play buttons, which tells them apart.
const signinsHeaded=t=>{
  const s=signins(t);
  return s?`<div class="vwsg"><h4 class="vwsh">Public sign-ins</h4><p class="vwsign">${s}</p></div>`:"";
};
const signins=t=>{
  if(!t||!t.total)return "";
  const n=x=>Number(x||0).toLocaleString();
  // Each count is a chip, the one shape (components.js): a neutral ground,
  // and the support or the opposition in its ink and its bar.
  const bit=(v,label,cls)=>v?chip(`${n(v)} ${label}`,`sgn ${cls}`):"";
  return `<span class="tnote">${bit(t.support,"support","for")}${
    bit(t.oppose,"oppose","against")}${bit(t.neutral,"neutral","")} ${
    n(t.total)} signed in${t.dated?"":" across this bill’s hearings"}</span>`;
};
const CHNAME={H:"Representatives",S:"Senators"};
const hms=x=>new Date(x*1000).toISOString().substr(11,8);
// "0:02:00" or "-0:05:00" as the manifest wrote it -- and a plain number of
// seconds, which is what actually arrives now. build_proceedings.py runs the
// manifest string through as_seconds() and build_site_v2 writes the float, so
// String(2646) matched nothing here and every estimate collapsed to zero.
const secs=v=>{if(typeof v==="number")return v;
  const m=/^(-?)(\d+):(\d{2}):(\d{2})$/.exec(String(v||""));
  if(m)return (m[1]?-1:1)*(+m[2]*3600+ +m[3]*60+ +m[4]);
  const n=parseFloat(v); return isFinite(n)?n:0;};
// The bill's own shape: a numbered section opens a block, and everything
// under it belongs to that section. Set as one paragraph it is unreadable,
// and anyone used to the printed version loses their footing entirely.
const SEC=/^\s*(\d{1,3})\s+(?=[A-Z(])/;
// The General Court puts a whole section in one paragraph. The outline a
// reader knows from the printed bill -- I., (a), (b), II.(a), a new RSA
// section number -- exists only in that document's typography, and is gone
// by the time the page is read as text.
//
// So it is rebuilt, and only where the record is unambiguous: a break goes
// in before a marker that OPENS after a full stop or a colon and is followed
// by a capital or an opening quote. "either (a) all new or (b) repealed"
// does not qualify, because what follows is lower case.
//
// This changes the layout and not one word. The text is the General Court's;
// where its lines fall on this page is ours, and could not be otherwise --
// the line breaks were never in the file.
const OUTLINE=/(?<=[.:])\s+(?=(?:[IVXL]{1,5}\.(?:\([a-z]\))?|\([a-z]\)|\d{1,3}:\d+[-\w]*)\s+[A-Z\u201C"])/g;

// Statutes cited in the committee's own words become links. Applied AFTER
// escaping, which is safe because a citation has nothing in it to escape,
// and longest first so "RSA 91-A" cannot eat the front of "RSA 91-A:4".
// One pass, not one pass per citation: replacing in sequence rescans what it
// has already written, so "RSA 91-A" matched inside the anchor just built for
// "RSA 91-A:4". Longest first inside the alternation keeps the longer
// citation winning where both could match.
// THE LINK TAKES THE CITATION'S WHOLE TOKEN. A key is a chapter ("RSA 275")
// and the text may go on past it ("RSA 275:1", or the calendar's "RSA
// 275E:3"); the link was the key alone, and since every link that leaves the
// site carries its mark (D20, 8 October 2026) the mark landed inside the
// citation, "RSA 275↗E:3" (the review of the polish foundation). The rest of
// the token is in the link's words now, and where it points is unchanged.
function makeRsa(d){
  return (s)=>{const m=d.rsa||{},ks=Object.keys(m);
    if(!ks.length)return s;
    const re=new RegExp("("+ks.sort((a,b)=>b.length-a.length)
      .map(k=>k.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")).join("|")+")([\\w:.-]*\\w)?","g");
    // The site's own statute pages open here; only the General Court's, where
    // a night had no statute table, leave the site.
    return s.replace(re,(all,k)=>`<a href="${esc(m[k])}"`
      +(m[k].charAt(0)==="/"?"":` target="_blank" rel="noopener"`)+` class="rsa">${esc(all)}</a>`);};
}

// Quoted from the General Court's own bill status page, in the order that page
// states them. This table lived only in the Python renderer that drew these
// bills a second time; every one of the 4,230 bill files carries a facts
// object, so deleting that renderer without this would have taken the stated
// status off every bill on the site.
//
// Nothing here is worked out. "Local government impact" is the page's Y or N
// written as a word, and that is the whole of the interpretation.
// FACTS and factsTable drew the status page's own fields at the top of the
// Documents tab -- status, date introduced, committee code -- every one of
// which is already on the summary in a sentence. Removed rather than
// hidden, so nothing calls a function that is not there.
const PANE_NOTE={
  // The Videos tab had a paragraph here explaining, once at the top, how
  // every start time below it was arrived at. Each proceeding already says
  // that for itself -- the word "approximate" beside a time that is one, and
  // a line under the player saying what the number is -- so the paragraph was
  // the same thing said twice, above rather than beside the claim it was
  // about.
  // The Reports tab's note ("The recommendation, the vote and the day it was
  // signed come from the docket; the reasoning ... in the committee's own
  // words") came out on 14 October 2026 at the person's ask, for the same
  // reason: each report already names its source under it.
};
const paneNote=(k)=>PANE_NOTE[k]?`<p class="src">${PANE_NOTE[k]}</p>`:"";

// THE OFFICIAL ANALYSIS AND A BILL'S NOTE are sections of renderSummary since
// 10 October 2026. The note is Granite Record's words, not the General
// Court's, and says so under it: HB1 has been the state budget in every term
// since 1993-1994 and its title says only "making appropriations for the
// expenses of certain departments of the state". A long analysis is clamped
// and given a button by clampAnalysis(), which measures rather than guessing
// from a character count.

// WHAT AN ARCHIVED TERM ACTUALLY HAS, which is not the same in all eighteen
// of them. This was one paragraph on one boolean, drawn on 31,449 of the
// site's 33,683 bill pages, and it was wrong in both directions at once.
//
// It understated the recent terms: 2017-2018, 2019-2020 and 2023-2024 have
// full dockets, and the "View docket" block that contradicts the paragraph
// renders seven lines below it in this same function.
//
// It overstated the older ones. "The recorded votes come from the General
// Court's database" was false for fifteen terms; named roll calls exist only
// for 2023-2024 and the current term. "The committee it went to" was false
// for the five terms 1989-1998, which have none.
//
// d.archived is now the term's coverage object rather than true, computed at
// build time from what was fetched. It stays truthy, so nothing that merely
// tests it had to change. The wording is derived from the flags rather than
// from a list of terms, because the fetches are still landing -- 2021-2022's
// docket is being pulled as this is written -- and a hard-coded list would be
// wrong again by the afternoon.
//
// NEVER "DOES NOT EXIST". These are records not yet fetched. The General
// Court has them; this site does not have them yet, and saying otherwise
// would be inventing a fact about somebody else's archive.
function archivedNote(d){
  const a=d&&d.archived;
  if(!a)return "";
  const c=(typeof a==="object")?a:{};
  const P=s=>`<p class="note" style="margin:10px 0 0">${s} The bill's own
    record at the General Court is linked above.</p>`;

  // The first year of the term. The General Court's roll-call files begin in
  // 1999, its online calendars in 1997 and its YouTube channels in May 2020;
  // before those, the copy this site reads does not exist to fetch, and the
  // page must not say it is merely missing.
  const y=parseInt(String(d.term||d.year||"").slice(0,4),10)||0;
  const and=xs=>xs.join(", ").replace(/, ([^,]*)$/," and $1");
  // A TERM'S SPONSORS ARRIVE A BILL AT A TIME, from the text the lane saves, so
  // the term's flag can be false on a bill whose Sponsors tab has names in it.
  // The bill's own list is asked first.
  const hasSp=c.sponsors||(d.sponsors||[]).length>0;

  // WHAT IS MISSING, AND NOTHING ELSE (the audit of 25 October 2026, S4).
  // This note also said where the record's boundaries fall -- the named roll
  // calls in 1999, the House's written reports in 1997 -- and what was here,
  // which the tabs beside it show: 79 words on HB 200 of 1997, whose
  // Summary had just said the House killed it "on a roll call 286-57" while
  // its Votes tab said there were none. Each boundary is said once, where
  // the reader asks: the roll calls' on the Votes tab (renderVotes), the
  // written reports' on each report the Reports tab draws (renderReports),
  // the recordings' at the top of the Hearings tab (renderHearings), the
  // bill's own text on the Bill Text tab (renderBillText). And a boundary is
  // not a gap: the roll calls of a term before 1999 are not listed below as
  // missing, nor the written reports of one before 1997.
  //
  // The !c.docket branch is NOT dead code: it is the state every backfill
  // term passes through, between landing in data/bills.json and having its
  // docket narrated.
  if(!c.docket){
    // WHAT IS HERE, THEN WHAT IS NOT. This branch told every bill of
    // 1999-2016 that "the recorded votes ... have not been fetched yet" --
    // 15,389 pages, each with a Votes tab beside the sentence -- because it
    // never looked at c.votes, and it said nothing of the hearings that
    // 1989-1998 have. It reads every flag now.
    const have=["the title and the status in each chamber"];
    if(c.committee)have.push("the committee it went to");
    if(c.hearings)have.push("its hearings");
    // No comma inside an item: and() turns the last comma into "and", which
    // made this "its roll calls and member by member".
    if(c.votes)have.push("each member's vote on its roll calls");
    if(hasSp)have.push("its sponsors");
    if(c.reports)have.push("the House committee's written report");
    const gaps=["the docket's full history"];
    if(!hasSp)gaps.push("the sponsors");
    if(!c.reports&&y>=1997)gaps.push("the House committees' written reports");
    if(!c.votes&&y>=1999)gaps.push("the roll calls");
    if(!c.hearings)gaps.push("its hearings");
    return P(`This bill is from an earlier term. Here: ${and(have)}. Not on
      this site yet for its term: ${and(gaps)}.`);
  }

  // Has a docket. What is missing beyond it is what the reader needs told,
  // and where nothing is, there is no note. The written reports are the
  // House committees': no archived term has a Senate committee's.
  const gaps=[];
  if(!hasSp)gaps.push("the sponsors");
  if(!c.reports&&y>=1997)gaps.push("the House committees' written reports");
  if(!c.votes&&y>=1999)gaps.push("the roll calls naming individual members");
  if(!c.video&&y>=2019)gaps.push("a recording of any hearing");
  if(!gaps.length)return "";
  return P(`This bill is from an earlier term, and its docket is here: every
    action the General Court recorded, and the committee's recommendation and
    the vote on it. Not on this site yet for its term: ${and(gaps)}.`);
}

// ===================================================== the bill's own facts ==
// THE GENERAL COURT'S OWN FIELDS, AS A TABLE, replacing the CURRENT STATUS
// panel. On a law that panel said the card's chip back word for word, and
// where it did not it concatenated three separate fields into one line --
// "House: PASSED/ADOPTED - Senate: LAID ON TABLE" -- which a reader had to
// unpick. They are three fields, so they are three rows.
//
// Measured on the current term's 847 bills before this was written: every one
// carries a general status, 763 a House status, 526 a Senate status, and the
// two chambers disagree on 321 of them. The per-chamber rows were kept for
// that, and have since given way to How it got here (journeyList), which says
// what each chamber did from the docket on every bill, not the half of them
// whose status page filled the field.
//
// CHAPTER IS NOT AN RSA CHAPTER. Both are called a chapter and they are
// different numberings. `chapter` is the session law: HB 1 of 2025 became
// Chapter 140 of the Laws of 2025. The RSA chapters are the ones the bill
// amends, and HB 1 amends five of them. Two rows, and only the RSA row is
// linked -- every URL there is one already used elsewhere on this page, where
// gc.nh.gov's address for a chaptered law has never been checked and guessing
// it would put a broken link on 305 bills of this term alone.
//
// d.amends, NOT d.rsa. d.rsa is every citation anywhere in the bill, its
// reports and its amendments, which is what makeRsa needs to turn words into
// links and is not a list of what the bill changes: 628 bills cite RSA 91-A
// and 150 amend it, so this row was claiming a bill changed the Right-to-Know
// law where the bill only said "exempt from disclosure under RSA 91-A:5, IV".
// build_site_v2.bill_amends reads the bill's own amending instructions --
// "Amend RSA 91-A:4, IV(a) to read as follows:" -- and 43.5% of the chapter
// claims on this site turned out to be mentions. A bill whose text is not on
// disk carries no `amends` and gets no row, which is the honest answer:
// nothing on file says what it amends.
function rsaChapters(d){
  const seen=new Map();
  for (const [k,u] of Object.entries(d.amends||{})){
    const m=/^RSA\s+([0-9]+(?:-[A-Za-z]+)?)/.exec(k);
    // The link is to the first SECTION of that chapter the bill cites,
    // because that is the address this site has and can stand behind. It
    // lands the reader in the right chapter either way.
    // The site's own page is the chapter's, not the cited section's anchor.
    if(m && !seen.has(m[1])) seen.set(m[1], u.charAt(0)==="/"?u.split("#")[0]:u);
  }
  return [...seen.entries()];
}

// THE JOURNEY AS A LIST: a glyph, the body, what it did in plain words with its
// tally, and the day -- "✓ Senate  Passed with an amendment, 16–8  22 May
// 2025". The glyph carries the state as the rail's does: a check where the
// decision carried the bill on, a cross where it stopped it, a turning arrow
// where it sent it round again (tabled, back to committee, the other
// chamber's amendment refused).
//
// SIX LINES UNTIL ASKED. HB 2 of 2025 went through both chambers, a committee
// of conference and the governor. The first two and the last four are shown
// -- where it began and how it ended -- and the rest are in the list, hidden,
// behind "Show 3 more", which opens them where they are.
//
// NOT A WAY TO THE VOTES TAB. It read "and 3 more on the Votes tab", and of
// the 2,195 bills whose list is capped, 473 hid a line that tab does not
// have: a voice vote has no card there, and HB 396 of 1989's Votes tab reads
// "No roll call votes on this bill." HB 1102 of 2026 hid both chambers'
// voice votes adopting its conference report. The hidden lines are this
// list's own, so this list is where they open.
// AND THE RAIL'S OWN TWO, BARE (the person, 8 October 2026): the line that
// sent the bill to interim study takes the rail's orange "~", and the line
// that laid a bill on the table takes the yellow pause, two bars the
// stylesheet draws (.jl .j-ontable .jg::after) -- while it still lies there,
// and, since the person's answer of the same day ("Show the body it was
// tabled in with the yellow pause, and show the red x mark on the law once it
// died when the session ended"), once it has died there, when a line with
// the cross says so after it. The "~" is drawn rather than typed, so it
// centres at any size, and here before the rail (RAILMARK) takes it too.
//
// AND THE INTERIM STUDY COMMITTEE'S REPORT, ONCE THE SESSION IS OVER (option
// (d), the person, 9 October 2026): its own line, after the cross of the
// bill's death, with a bare arrow (green since 30 October 2026), "f", where the committee
// recommended the subject for future legislation -- advice for a new bill in
// the next term, which the line names and links where the clerk wrote down
// its LSR (s.link) -- and the "~" where it did not. The arrow is drawn, as the
// wave is, and only here: the rail has no stop for it.
// The wave is components.js's since 10 October 2026 (RL_WAVE), where the
// dated rail is drawn in both languages.
const WAVE=RL_WAVE;
const ARROW='<svg class="arrow" viewBox="0 0 12 12" aria-hidden="true" focusable="false">'
  +'<path d="M2 6h7.2M6.4 2.9 9.6 6l-3.2 3.1" fill="none" stroke="currentColor" '
  +'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const JMARK={p:"✓",x:"✕",h:"↺",s:WAVE,t:"",f:ARROW};
// A committee's acts on its meeting's card (actSaid): the interim study
// report it recommended, in the green arrow, and one it did not, killed, in
// the red cross. The arrow is a drawing, so its green is a mark's.
const ACTMARK={rec:ARROW,kill:"\u2715"};
const JCLASS={s:"istudy",t:"ontable",f:"ifuture"};
// A line's words, with the bill it names linked where it names one: the next
// term's bill an interim study report's clerk wrote down (s.link, a bill/
// address on this site). Only the first place the name stands is linked.
// `shown` where the build condensed the line (a law in effect in many stages,
// build_site_v2.law_in_stages); `text` keeps every part for the Laws pages.
function jText(s){
  const t=esc(s.shown||s.text||""), l=s.link;
  if(!l||!l.text||!l.href||!/^bill\/\d{4}\/[a-z0-9]+(?:\.html)?$/.test(l.href))return t;
  const at=t.indexOf(esc(l.text));
  return at<0?t:t.slice(0,at)+billMention(l.text,l.href.replace(/\.html$/,""))+t.slice(at+esc(l.text).length);
}
const JBODY={H:"House",S:"Senate",G:"Governor",L:"Law",V:"Voters"};
const JOURNEY_SHOWN=6;
// A TALLY IS ONE WORD (9 October 2026). A browser may break a line after an
// en dash, and on a phone How it got here set "Passed with an amendment,
// 231–" over "99" and "189–" over "155" (the review of the merge). Held
// whole, the tally takes the next line together. Only a count either side
// of the dash: "355,054–266,883" whole, the comma after it left to break.
const tallyWhole=h=>h.replace(/\d+(?:,\d{3})*–\d+(?:,\d{3})*/g,
  m=>`<span class="tally">${m}</span>`);
// THE MEMBERS THE STORY NAMES, LINKED (the person, 10 October 2026: "movers
// in story text not linked"): each one build_site_v2.story_people could tie
// to one sitting member, as the person in a sentence (personLink), where the
// story names them; any other name stays the words it was. `html` is
// already escaped; the names are matched as escaped, longest first, in one
// pass, so no name is linked inside another's link.
function storyPeople(html,d){
  const ps=((d&&d.story_people)||[]).filter(p=>p&&p.text&&p.slug)
    .sort((a,b)=>b.text.length-a.text.length);
  if(!ps.length)return html;
  const by={};ps.forEach(p=>{by[esc(p.text)]=p;});
  const rx=new RegExp("("+Object.keys(by).map(s=>s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")).join("|")
    +")(?![\\w])","g");
  return html.replace(rx,m=>personLink({display_full:by[m].label,slug:by[m].slug}));
}
// THE VOTE CARDS' ANCHORS, AND A TALLY AS A LINK TO ITS CARD (the owner, 10
// November 2026: "when a bill summary cites a vote like 198-167, it should
// link to the votes tab so you can click it to view that particular vote in
// detail"). Each card of the Votes tab has an id, "vote-<date>-<chamber>-
// <yeas>-<nays>" ("vote-2025-03-12-H-231-99"; a second card of the same four
// takes "-2"; the voters' own "vote-ballot"), and a tally in the Summary that
// names a vote of this bill by DATE, CHAMBER AND COUNTS links to
// /bill/<year>/<bill>/votes#<id>. Never by the count alone, and never where
// two cards fit: the tally stays plain text. A How It Got Here row has its
// own date and chamber; a story sentence is read for the one date and the
// first chamber it names. Only a tally written with an en dash, as the build
// writes them, so a date or an amendment number ("2025-0386h") is never one.
const VOTE_HASH=/^vote-[\w-]+$/;
function voteAnchors(d){
  const seen={};
  return (d.rollcalls||[]).map(rc=>{
    const base=`vote-${rc.date||""}-${rc.body||""}-${rc.yeas==null?"x":rc.yeas}-${rc.nays==null?"x":rc.nays}`;
    seen[base]=(seen[base]||0)+1;
    return seen[base]>1?`${base}-${seen[base]}`:base;
  });
}
const TALLY_RX=/(\d+(?:,\d{3})*)–(\d+(?:,\d{3})*)/g;
function voteLinks(html,b,d,ctx){
  const rcs=(d&&d.rollcalls)||[],bal=d&&d.ballot&&!d.ballot.pending?d.ballot:null;
  if((!rcs.length&&!bal)||!b||!b.year||html.indexOf("–")<0)return html;
  const A=voteAnchors(d),num=s=>+String(s).replace(/,/g,"");
  const href=id=>`bill/${esc(b.year)}/${esc(String(b.id).toLowerCase())}/votes#${id}`;
  const find=(y,n,date,body)=>{
    if(body==="V")return bal&&bal.yes===y&&bal.no===n?"vote-ballot":"";
    const hit=(yy,nn)=>{const m=[];rcs.forEach((rc,i)=>{
      if(rc.body===body&&rc.date===date&&rc.yeas===yy&&rc.nays===nn)m.push(A[i]);});return m;};
    let m=hit(y,n);
    if(!m.length)m=hit(n,y);
    return m.length===1?m[0]:"";
  };
  // The tallies outside any tag or link, linked where `pick` names a card.
  const link=(h,pick)=>{
    let inA=0;
    return h.split(/(<[^>]*>)/).map(p=>{
      if(p.charAt(0)==="<"){
        if(/^<a\b/i.test(p))inA++;else if(/^<\/a\s*>/i.test(p))inA=Math.max(0,inA-1);
        return p;}
      if(inA)return p;
      return p.replace(TALLY_RX,(m,y,n)=>{
        const id=pick(num(y),num(n));
        return id?`<a class="vtl" href="${href(id)}" data-vote="${id}">${m}</a>`:m;});
    }).join("");
  };
  if(ctx)return link(html,(y,n)=>find(y,n,ctx.date,ctx.body));
  // A story: one sentence at a time, split where a sentence ends and not at
  // "Sen. Abbas" or "Rep. Smith".
  const MON="(January|February|March|April|May|June|July|August|September|October|November|December)";
  return html.split(/(?<!\b(?:Sen|Rep|Mr|Mrs|Ms|Dr|St|No|Hon))(?<=[.!?])\s+(?=[A-Z“"])/).map(sn=>{
    if(sn.indexOf("–")<0)return sn;
    const plain=sn.replace(/<[^>]*>/g,"");
    const days=new Set();
    plain.replace(new RegExp(MON+" (\\d{1,2}), (\\d{4})","g"),(m,mo,dd,yy)=>{
      days.add(`${yy}-${String(["January","February","March","April","May","June","July","August",
        "September","October","November","December"].indexOf(mo)+1).padStart(2,"0")}-${String(+dd).padStart(2,"0")}`);return m;});
    const ch=/\b(House|Senate)\b/.exec(plain);
    if(days.size!==1||!ch)return sn;
    const date=[...days][0],body=ch[1]==="House"?"H":"S";
    return link(sn,(y,n)=>find(y,n,date,body));
  }).join(" ");
}
// THE GLOSSARY'S TERMS IN THE SUMMARY'S WORDS (the owner, 10 November 2026:
// "the summary does not appear to have tooltips for things like roll call or
// voice vote"). The first use on the page of each term the glossary holds is
// marked, as termMark does, for the popover components.js draws on it; never
// inside a link (a tally's, a person's, a bill's), and a term only once across
// the Summary's How It Got Here and its story. `seen` is one pass's.
const GLOSS_WORDS=[
  ["ought to pass with amendment","OTPA"],["ought to pass","OTP"],["inexpedient to legislate","ITL"],
  ["interim study","IS"],["voice vote","VV"],["division vote","DV"],["roll call","RC"],
  ["consent calendar","CC"],["regular calendar","RC-calendar"],["committee of conference","Committee of conference"],
  ["ordered to a third reading","OT3rdg"],["laid on the table","Laid on the table"],
  ["indefinitely postponed","Indefinitely postponed"],["floor amendment","Floor amendment"],
  ["minority report","Minority report"],["re-referred","Rerefer"],["public hearing","Public hearing"],
  ["executive session","Executive session"],["work session","Work session"],["prime sponsor","Prime sponsor"],
  ["second committee","Second committee"],["special order","Special order"],["fiscal note","FN"],
  ["carried over","Carried over"],["floterial","Floterial district"],["chaptered","Chaptered"],
  ["tabled","Tabled"],["veto","Veto"],["override","Override"],["enrolled","Enrolled"],
  ["reconsidered","Reconsider"],["concur","Concur"]];
function glossPass(){
  const seen=new Set();
  const G=(typeof WORDBOOK!=="undefined"&&WORDBOOK.glossary)||{};
  const words=GLOSS_WORDS.filter(w=>Object.prototype.hasOwnProperty.call(G,w[1]));
  if(!words.length)return h=>h;
  const key={};words.forEach(w=>{key[w[0]]=w[1];});
  const rx=new RegExp("\\b("+words.map(w=>w[0].replace(/[.*+?^${}()|[\]\\]/g,"\\$&"))
    .sort((a,c)=>c.length-a.length).join("|")+")\\b","gi");
  return html=>{
    let skip=0;
    return String(html).split(/(<[^>]*>)/).map(p=>{
      if(p.charAt(0)==="<"){
        if(/^<(a|button)\b/i.test(p)||/^<span\b[^>]*data-term=/i.test(p))skip++;
        else if(/^<\/(a|button|span)\s*>/i.test(p)&&skip)skip--;
        return p;}
      if(skip)return p;
      return p.replace(rx,m=>{
        const k=key[m.toLowerCase()];
        if(!k||seen.has(k))return m;
        seen.add(k);
        return `<span data-term="${k}">${m}</span>`;});
    }).join("");
  };
}
function journeyList(b,d,gl){
  const st=((d.journey||{}).steps)||[];
  if(!st.length)return "";
  const k=dkey(b.id);
  // Folded only where it hides two rows or more: the fold is a row of its
  // own, so hiding one row for it saved nothing (the owner, 10 November 2026,
  // HB 1 with seven steps).
  const cut=st.length>=JOURNEY_SHOWN+2&&!jOpen.has(k);
  const hide=i=>cut&&i>=2&&i<st.length-(JOURNEY_SHOWN-2);
  const said=s=>{
    // A row's words: a vote's tally linked to its card, by the row's own date
    // and chamber, and a term marked for its popover.
    const h=voteLinks(jText(s),b,d,{date:s.date||"",body:s.body});
    return tallyWhole(gl?gl(h):h);
  };
  const line=(s,i)=>`<li class="j-${esc(JCLASS[s.mark]||s.mark)}${s.rec!==undefined?` jrec-${esc(s.rec||"without")}`:""}"${hide(i)?" hidden":""}><span class="jg"
    aria-hidden="true">${JMARK[s.mark]||""}</span><span class="jb">${
    esc(JBODY[s.body]||s.body)}</span><span class="jt">${said(s)}</span><span
    class="jd">${s.date?esc(dateWords(s.date)):""}</span></li>`;
  const rows=st.map(line);
  if(cut)rows.splice(st.length-(JOURNEY_SHOWN-2),0,
    `<li class="jmore"><button type="button" class="link" data-jmore="${esc(k)}">Show ${
      st.length-JOURNEY_SHOWN} more</button></li>`);
  return `<ul class="jl">${rows.join("")}</ul>`;
}

// THE ON THE RECORD BOX IS GONE (option E, the person, 8 October 2026): its
// facts are in the bill's head (billHead), How It Got Here and the RSA
// chapters are sections of the summary (renderSummary, rsaLine), and "This
// bill on gencourt" is the link on "Source: NH General Court". The head has
// no Introduced and no LSR fact (F14, 7 October 2026): the rail dates the
// introduction, and the LSR number is the drafting office's reference.

// HOW A BILL ENDED WHEN NOTHING WAS VOTED ON IT. Two lines, both from the
// record rather than from the status field, and both about bills whose last
// docket line is not an outcome:
//  - a committee that took a bill for interim study reports on it in the
//    autumn, and that report is the end of the story. The docket prints it;
//    the page said nothing, so "Referred for interim study" stood as the last
//    word for months after the committee had answered.
//  - a term that has run out of session days finishes every bill still
//    pending. The status keeps the record's own word ("Committee report
//    filed", where the chip says Died; since 17 October 2026 a tabling reads
//    "Died on the table");
//    this says why nothing follows it. status/status.txt sets the date.
// Since 9 October 2026 the report is read in every wording the docket has
// used (build_site_v2.interim_report), and says one of three things: the
// committee recommended the subject, did not, or made no recommendation
// ("Without Recomendation", 2024; "No Recommendation", HB 1592 of 2014).
// IN THE WORDS EVERY OTHER PLACE SAYS IT IN (23 October 2026): the phrase is
// WORDBOOK.study_report's (src/pages/words/study_report.json), which How it
// got here, a committee's meeting card, the docket's plain line and the
// emails take too, so that none of them can tell the report differently.
const STUDY_SAID=WORDBOOK.study_report.said;
function endNote(d){
  const s=d.study_report,out=[];
  const k=s&&(s.rec!==undefined?s.rec:s.recommended?"rec":"not");
  const said=s&&(k&&Object.prototype.hasOwnProperty.call(STUDY_SAID,k)?STUDY_SAID[k]
    :"filed its report");
  if(s)out.push(`<p class="note"><b>${esc(WORDBOOK.study_report.head)}${s.date?`, ${
    esc(dateWords(s.date))}`:""}:</b> the committee ${said}${
      s.vote?`, ${esc(s.vote)}`:""}.</p>`);
  // NOT "WHATEVER ITS LAST RECORDED STATUS SAYS" (17 October 2026): that
  // set the page against its own Status line, and since the language sweep
  // a stage the bill died at says so there (build_site_v2.ENDED_AS).
  if(d.session_over)out.push(`<p class="note">The chambers do not sit again
    this term: the last session day was ${esc(dateWords(d.session_over))}, and a
    bill that had not passed both chambers by then went no further.</p>`);
  return out.join("");
}

// THE SUMMARY IN W4 SECTIONS (the component plan's C7 and option E, the
// person, 8 October 2026): each heading in a margin in Title Case, beside
// prose about a hundred characters wide, and the whole tab the summary's --
// the ON THE RECORD box is gone, its facts in the head. The official
// analysis first, its source the bill on GenCourt ("Source: NH General
// Court" links to it) and the RSA chapters the bill amends under it; then
// How It Got Here, the story stage by stage under the headings narrative.py
// writes (C8: in their case where they are made, "House Committee
// (Housing)", "On the House Floor"), how it ended, and the docket.
const RSA_SHOWN=8;
// CHANGED THESE STATUTES (RSA_PAGE.md §7): the sections the statute's own
// source notes credit to the law this bill became, each linked to its anchor
// on the statute's page -- the other end of a section's "How it has changed".
function changedLine(d){
  const a=d.changed||[];
  if(!a.length)return "";
  const link=x=>{const p=x.split(":");return `<a class="rsa" href="${esc(lawPath(p[0],p[1]||""))}">${esc(x)}</a>`;};
  const lead=a.length===1?"Changed RSA":"Changed these statutes:";
  if(a.length<=RSA_SHOWN+2)return `<p class="rsaline">${lead} ${a.map(link).join(", ")}</p>`;
  return `<div class="rsaline">${lead} <span class="rsaset">${a.slice(0,RSA_SHOWN).map(link).join(", ")}</span>`
    +`<details class="rsamore"><summary><span class="shut">Show all ${a.length} sections</span>`
    +`<span class="open">Show fewer</span></summary><span class="rsaset">${
      a.slice(RSA_SHOWN).map(link).join(", ")}</span></details></div>`;
}
// THE ARTICLES OF THE STATE CONSTITUTION A CACR CHANGES (17 October 2026),
// which build_site_v2 reads from the CACR's own resolving clauses: each
// linked to its article on the Laws page's Constitution tab. Said the way the
// RSA line says a bill's chapters, in the present tense of what the measure
// does, whatever became of it. A new article is placed after one that exists,
// and that one is the link.
function constLine(d){
  const a=Array.isArray(d.constitution)?d.constitution:[];
  if(!a.length)return "";
  const link=x=>`<a class="rsa" href="${esc(x.href)}">${esc(x.label)}</a>`;
  const out=[];
  const ch=a.filter(x=>x.verb==="amend"||x.verb==="repeal");
  if(ch.length)out.push(`<p class="rsaline">${ch.length===1?"Changes this article of the state Constitution:"
    :"Changes these articles of the state Constitution:"} ${ch.map(link).join(", ")}</p>`);
  a.filter(x=>x.verb==="insert_after").forEach(x=>out.push(
    `<p class="rsaline">Adds a new article to the state Constitution, after ${link(x)}</p>`));
  a.filter(x=>x.verb==="reenact_part").forEach(x=>out.push(
    `<p class="rsaline">Rewrites ${link(x)} of the state Constitution</p>`));
  return out.join("");
}
function rsaLine(d){
  return rsaLines(d)+constLine(d);
}
function rsaLines(d){
  const ch=rsaChapters(d);
  if(!ch.length)return changedLine(d);
  const link=([n,u])=>`<a class="rsa" href="${esc(u)}"${u.charAt(0)==="/"?"":' target="_blank" rel="noopener"'}>${esc(n)}</a>`;
  // The person's words, approved 17 October 2026, for "Amends RSA chapters".
  const lead=ch.length===1?"Changes this chapter of state law (RSA):"
    :"Changes these chapters of state law (RSA):";
  if(ch.length<=RSA_SHOWN+2)return `<p class="rsaline">${lead} ${ch.map(link).join(", ")}</p>`+changedLine(d);
  return `<div class="rsaline">${lead} <span class="rsaset">${ch.slice(0,RSA_SHOWN).map(link).join(", ")}</span>`
    +`<details class="rsamore"><summary><span class="shut">Show all ${ch.length} chapters</span>`
    +`<span class="open">Show fewer</span></summary><span class="rsaset">${
      ch.slice(RSA_SHOWN).map(link).join(", ")}</span></details></div>`+changedLine(d);
}
const gcSource=d=>d.docket_url?`<a href="${esc(d.docket_url)}" target="_blank" rel="noopener">NH General Court</a>`
  :"NH General Court";
// TESTIFY ON THIS BILL (the person, 22 October 2026: "Bills that are from
// the current year should have the testimony box but greyed out when
// testimony submission is not active, with a line saying that testimony
// submission has either passed or not opened yet"). Each chamber's online
// sign-in takes positions -- the House's written testimony too; the Senate's
// confirmation page says where to send it -- only once a bill's public
// hearing is scheduled (the Senate's guidance, civics.SRC_SENATE_TESTIFY),
// and in practice until midnight at the end of the hearing's day (the
// editor's account, an observed() claim in guides.py; the live pane says it
// plainly, the person's choice of 26 October 2026). Neither form can be
// opened at a bill, so the control links to the form of the chamber whose
// hearing is next.
// A BUTTON IN THE ROW, NOT A BOX ON THE SUMMARY (the person, 25 October
// 2026: "The testify option should also be a button when it's active in the
// same format as the print, share, and follow buttons instead of on the
// summary page, and it will be greyed out when the deadline has passed or
// hasn't yet opened and will tell you which one it is when you click on it
// instead of linking you to the submission page with the instructions. When
// it's active, the testify button could maybe be colored in so it's a more
// clear indicator as to when it's live, and it should say when testimony
// submissions close if it's scheduled."). Follow's form: a <details> whose
// <summary> is the button and whose pane opens under it; mountTestify puts
// it in the row. While a hearing is ahead the button is filled in pine and
// says the hearing's day, "Testify until Jan 13" -- the day the sign-in
// takes positions until, to its midnight -- and the pane says the hearing,
// the chamber's form and what to choose on it, in the person's words of 26
// October 2026 (THE LIVE PANE IN THE PERSON'S WORDS, below).
// Otherwise the button is greyed, and its pane says which it is, passed or
// not opened yet, in the box's sentences, with no form and no steps. Grey
// is a colour and nothing more, so the button's own words tell a screen
// reader that it is not open.
// A bill of an earlier term has no control. The term turns on 1 December of
// an even year, the eve of Organization Day.
const TESTIFY_FORMS={H:["House","https://gc.nh.gov/house/committees/remotetestimony/"],
  S:["Senate","https://gc.nh.gov/remotecommittee/senate.aspx"]};
// NEW HAMPSHIRE'S DAY, NOT THE READER'S (the review of 25 October 2026). The
// button names the hearing's day in Concord, and it was live or shut by the
// reader's own clock: in Los Angeles at 11:30 p.m. on 13 January, 2:30 a.m.
// on the 14th in Concord, SB 406 still read "Testify until Jan 13", and in
// London at 1 a.m. on the 14th, 8 p.m. on the 13th in Concord, it read shut.
// The term turns by Concord's day too. The IANA zone carries the
// daylight-saving rule, as workers/follow's nhClock does; a browser without
// it falls back to its own day.
// TWO CLOCKS, ON PURPOSE (the review of 25 October 2026). A DEADLINE IS
// CONCORD'S: the online sign-in closes at midnight in New Hampshire wherever
// the reader is ("Public testimony is open until midnight the day of the
// hearing", the person's words of 26 October 2026, which name no zone), so
// whether it is still open, the day the button names and which term is
// sitting are asked of New Hampshire's day. A DAY'S NAME IS THE READER'S:
// "today", "tomorrow", "in 3 days", "yesterday" and "this week" are words
// about the calendar of the person reading, so a committee's Upcoming
// (calendarBlock), the home page's Coming up and Latest Activity
// (build_pages HOME_JS) and the Calendar (build_calendar WEEK_JS) read the
// reader's own clock, and each of them points here. Those are not to be
// made one: on Concord's clock a reader in London at 1 a.m. on the 14th
// would be told a hearing on the 14th is "tomorrow"; on the reader's, a
// reader in Los Angeles at 11:30 p.m. on the 13th would be sent to a sign-in
// that closed two and a half hours earlier.
// AND ONE THAT IS NEITHER (the review of 26 October 2026): what retires on a
// day (components.js, data-until) names no day. It hides a member-elect from
// the day they take office, an event in Concord of the same kind as a
// testimony deadline, and it reads the reader's clock by a choice (the
// members-elect, 16 October 2026), not by the rule above; it points here too.
// Whether it should follow Concord's day is that choice's to revisit, and
// nothing here forbids it.
const NH_DAY=(()=>{try{return new Intl.DateTimeFormat("en-US",{timeZone:"America/New_York",
  year:"numeric",month:"2-digit",day:"2-digit"});}catch(e){return null;}})();
function nhDay(now){
  try{
    const p={};
    NH_DAY.formatToParts(now).forEach(x=>{p[x.type]=x.value;});
    if(p.year&&p.month&&p.day)return `${p.year}-${p.month}-${p.day}`;
  }catch(e){}
  return `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,"0")}-${String(now.getDate()).padStart(2,"0")}`;
}
function sittingTerm(now){
  const day=nhDay(now), y=+day.slice(0,4), m=+day.slice(5,7), d=+day.slice(8,10);
  // The new term begins on Organization Day, the first Wednesday of December
  // (proceedings.organization_day), not on 1 December.
  const org=1+(3-new Date(Date.UTC(y,11,1)).getUTCDay()+7)%7;
  const first=y%2?y:((m===12&&d>=org)?y+1:y-1);
  return `${first}-${first+1}`;
}
// WHAT TO CHOOSE ON THE FORM (the person, 22 October 2026, asking the emails
// for "instructions on how to select the bill"): neither form opens at a
// bill, so the pane says what to pick, in the order the Senate's guidance
// gives -- the hearing's day, then the committee, then the bill -- which the
// House's form asks for too. workers/follow/mail.js testifyWords gives the
// emails this pane's words, in its order (the person, 26 October 2026:
// "Emails should stay in sync with how the site displays the testify
// button"), for the hearings follow_changes.bill_upcoming reads from the
// record by these functions' rules; preflight's _testify_email_in_sync holds
// the two to one answer, so a change here is a change there.
// A HEARING'S CHAMBER: the station's own body, and where it names neither
// chamber, the chamber whose word the station uses (EACH CHAMBER'S WORD,
// below: "public hearing" is the House's, "hearing" the Senate's). So every
// hearing has a form, and one still to come is always the live button: with
// the form looked up by body alone, a hearing ahead whose body was neither H
// nor S fell through to the shut button, which could call it the hearing
// that "has passed" (the review of 25 October 2026).
const testifyBody=s=>TESTIFY_FORMS[s.body]?s.body:/^public /i.test(s.what||"")?"H":"S";
// A HEARING ON A PROPOSED AMENDMENT IS A PUBLIC HEARING TOO (the review of 26
// October 2026). The House's docket line "Public Hearing on non-germane
// Amendment # 2026-0422h: 02/03/2026 11:20 am GP234" -- and SB 210 of 2025's
// "Public Hearing on Amendment # 2025-2318h: ..." -- is a public hearing on
// the bill, and the House's online sign-in takes positions for it: 1,904 for
// HB 1560-FN's, 1,820 for CACR 12's. No station stands for it: a bill's
// proceedings are read from its own hearing lines (docket_parser), and this
// is not one. The Senate's, "Hearing: 02/18/2026, Room 103, SH, 09:00 am, on
// proposed non-germane amendment # ...", is a station already. The button
// read the stations alone, so on 47 such hearings of 44 bills of 2025-2026
// it named the wrong last hearing -- CACR 12's "was Mar 9, 2026", where its
// Summary has 1,820 signed in on April 15 -- and HB 1560-FN, heard on 27
// January, would have read "has passed" the week before its second hearing.
// So they are read here from the record's own events: the day a person
// corrected the row to where there is one (date_as_recorded), and otherwise
// the line's own -- SB 210's row was entered on 21 May for the 27th; the time
// and the room from the line; the committee that has the bill on the day
// (testifyHouseCommittee, below). A
// line the docket called off (called_off) is no hearing, and one a House
// station already stands for, that day at that time, is not counted twice.
// The stations are left as they are, since the Hearings tab, the recordings
// and their moments read them: this is Testify's reading alone.
// ONE SITTING WITH TWO DATES IS ONE HEARING (the review of 26 October 2026).
// A Senate committee's hearing report that gives a day the docket has no
// Senate hearing of the bill on stands on a station of its own, dated by
// the report (build_site_v2.report_station: dated_by "report", and
// docket_heard the days the docket does record the bill's Senate hearing
// on). Where the docket records one, the two are a single sitting with two
// dates -- SB 76's, on 14 January 2025 by the docket and on the 30th by its
// report -- and the person chose on 24 September that neither is corrected
// to the other; the bill's Hearings tab says both. Testify read them as two
// hearings, and on 14 bills of the sitting term said "its last public
// hearing was" the report's day. So the docket's own station stands for
// that sitting here, and a report's station counts only where the docket
// has no Senate hearing of the bill at all (HB 183, HB 268-FN, HB 435). And
// it is never the hearing ahead (testifyButton): it has no time and no
// room, and a report is filed after the hearing it reports, so a day it
// gives that is still to come is not one the sign-in is open for.
const AMENDMENT_HEARING=new RegExp("^Public\\s+Hearing\\s+on\\s+(?:Proposed\\s+)?(Non-?\\s?Germane\\s+)?"
  +"(?:Amendment|AM)\\b([^:]*):\\s*(\\d{1,2})/(\\d{1,2})/(\\d{4})\\b\\s*"
  +"(?:(\\d{1,2}):(\\d{2})\\s*([ap])\\.?\\s?m\\b\\.?)?\\s*(.*)$","i");
const reportDated=s=>s.dated_by==="report";
// THE COMMITTEE THAT HAS THE BILL THAT DAY (the review of 26 October 2026).
// A hearing on a proposed amendment is held by the committee the bill is in
// on the day, which is often not the one it was first sent to: HB 71-FN,
// referred to Education Policy and Administration and, once the House had
// passed it, to Finance, whose hearing on 2025-0555h was at 1:00 pm on 17
// March 2025 in LOB 210-211, before Finance's executive session there at
// 1:15; HB 524-FN, referred to Health, Human Services and Elderly Affairs
// and then to Ways and Means, whose hearing on 2025-3021h was at 10:10 on 29
// October 2025 in GP 159, after Ways and Means' executive session there at
// 10:00. The pane named the first referral -- the record's house_committee
// -- and the House's form lists the bill under the committee holding the
// hearing. So, in order:
//  - the committee of a House meeting of the bill that day (an executive
//    session, a work session, a hearing; not the floor, whose station names
//    the chamber): where there are two, the one in the line's room, then the
//    one nearest its time;
//  - otherwise the later of the bill's last House referral on or before the
//    day -- "Referred to Finance 02/06/2025", "Introduced ... and referred
//    to ...", "Vacated and Referred to ...", a row citing the Senate's
//    journal or calendar (SJ, SC) being the Senate's, and "Rereferred to
//    Committee" or to interim study naming no committee -- and the committee
//    of its last House meeting before the day, the referral where both fall
//    on one day, since a committee meets on a bill before the House sends it
//    on;
//  - and only where neither exists, house_committee.
const REFERRED=/\b(?:re-?)?referred\s+to\s+(.+?)\s*(?:[(:;]|\b\d{1,2}\/\d{1,2}\/\d{4}\b|$)/i;
function testifyHouseCommittee(d,when,time,room){
  const flat=v=>String(v||"").replace(/\s+/g,"").toLowerCase();
  const mins=t=>{const m=/^(\d{1,2}):(\d{2})/.exec(String(t||""));return m?+m[1]*60+ +m[2]:null;};
  const meets=(d.stations||[]).filter(s=>s.body==="H"&&s.when
    &&String(s.committee||"").trim()&&!/^(house|senate)$/i.test(String(s.committee).trim()));
  const near=s=>(room&&flat(s.venue)===flat(room)?0:1e5)
    +(mins(s.time)==null||mins(time)==null?5e4:Math.abs(mins(s.time)-mins(time)));
  const that=meets.filter(s=>s.when===when).sort((a,b)=>near(a)-near(b))[0];
  if(that)return String(that.committee).trim();
  const met=meets.filter(s=>s.when<when).sort(testifyOrder).pop();
  let sent=null;
  (d.events||[]).forEach(e=>{
    if(e.called_off||/^S[JC]\b/.test(String(e.cite||"").trim())||!e.date||String(e.date)>when)return;
    const m=REFERRED.exec(String(e.text||"").trim());
    if(!m||/^(committee|interim study)\b/i.test(m[1]))return;
    if(!sent||String(e.date)>=sent.date)sent={date:String(e.date),committee:m[1].trim()};
  });
  if(sent&&(!met||sent.date>=met.when))return sent.committee;
  if(met)return String(met.committee).trim();
  return d.house_committee||"";
}
function testifyHearings(d){
  const heard=(d.stations||[]).filter(s=>/^(public )?hearing$/i.test(s.what||"")&&s.when
    &&!(reportDated(s)&&(s.docket_heard||[]).length));
  (d.events||[]).forEach(e=>{
    const m=AMENDMENT_HEARING.exec(String(e.text||"").trim());
    if(!m||e.called_off)return;
    const when=e.date_as_recorded&&e.date?String(e.date)
      :`${m[5]}-${m[3].padStart(2,"0")}-${m[4].padStart(2,"0")}`;
    const time=m[6]?`${String(+m[6]%12+(/p/i.test(m[8])?12:0)).padStart(2,"0")}:${m[7]}`:"";
    if(heard.some(s=>testifyBody(s)==="H"&&s.when===when&&String(s.time||"")===time))return;
    const room=String(m[9]||"").split(/\s*(?:[([;*]|https?:)/)[0].trim();
    const num=(/(?:\d{4}-)?\d{3,4}[a-z]+/i.exec(m[2])||[""])[0];
    heard.push({what:"public hearing",body:"H",when,time,committee:testifyHouseCommittee(d,when,time,room),
      venue:/^[A-Za-z0-9-][A-Za-z0-9 ,.'&-]{0,79}$/.test(room)?room:"",
      amendment:`a proposed ${m[1]?"non-germane ":""}amendment${num?` (${num})`:""}`,amendment_num:num});
  });
  return heard;
}
// Two hearings on one day are two (HB 1300 of 2026's at 10:00, and its
// hearing on 2026-0093h at 10:15): ordered by the day, then the time.
const testifyOrder=(a,b)=>a.when.localeCompare(b.when)||String(a.time||"").localeCompare(String(b.time||""));
// WHETHER A HEARING CAN STILL COME (the review of 25 October 2026). The
// rail's last mark alone said a bill had ended, and missed 46 of the sitting
// term's 2,243 on the preview of 26 October 2026: HR 17, which died on the
// table unheard (its rail ends in the pause), and HR 48, adopted, whose rail
// is empty, were told testimony
// "opens once a public hearing is scheduled"; CACRs, HCRs and an HR whose
// rails end in a stop not reached were told "It opens again" in another
// chamber after they had died, and an HR has no other chamber. So this asks
// what the site already asks to say a bill has stopped moving, in order:
//  - THE TERM HAS STOPPED SITTING: the record's session_over, the last
//    session day (build_site_v2 writes it on a bill that ran out of days),
//    is before New Hampshire's today. Nothing is scheduled after it.
//  - THE INDEX ROW'S KIND, the row of the record's own term, which
//    mountTestify chooses: "active" is a bill still moving, and every other
//    kind has ended -- became law ("law"), adopted ("adopted"), vetoed
//    ("veto"), held for interim study ("study"), or killed, withdrawn, died
//    on the table or with the session ("done"). build_site_v2's
//    bill_disposition gives it, and turns every "active" of the sitting term
//    to "done" once its session is over. Follow's shell.still_moving reads
//    the same kind, and keeps "study" followable too, since the study
//    committee's report is news; a bill sent to study is not heard again
//    this term, so here "active" alone is still moving.
//  - WHERE NO ROW SAYS, THE RAIL: still moving while a chamber's stop is the
//    ring of a bill there now ("h") and nothing on it is crossed. Not the
//    pause ("t"): it is a bill on the table while the session sits and the
//    chamber whose table a bill died on alike (journey_rail), and HR 17's
//    rail, [Introduced p, House t], is the same either way. A rail with no
//    stops, or none of those, has ended: a record with nothing to say it is
//    moving is not told testimony will open. The record's next_step is the
//    General Court's own words, and is not read for this.
function testifyMoving(d,b,today){
  if(d.session_over&&String(d.session_over)<today)return false;
  if(b&&b.kind)return b.kind==="active";
  const rail=((d.journey||{}).rail)||[];
  return !rail.some(s=>s.mark==="x")
    &&rail.some(s=>(s.stop==="House"||s.stop==="Senate")&&s.mark==="h");
}
// THE LIVE PANE IN THE PERSON'S WORDS (26 October 2026: "The testify button
// explanation is overly wordy. It could read more like: 'The public hearing
// on SB 123 is scheduled for Tuesday, April 2nd at 10:30AM in the
// Legislative Office Building Room 123. Public testimony is open until
// midnight the day of the hearing.' ----- 'To submit online testimony,
// choose the hearing date, committee, and bill number as shown below.'
// Submit Online Testimony (LINK) 'Tuesday, April 2nd, 2026' / 'House Housing
// Committee' / 'SB 123'"). Filled from the record: the day as the site
// writes days, with no ordinal; the time as it writes times (clock); the
// room in the words every room on the site is in (roomWords, S7), with
// "Room" only where those words have it; and a part the record lacks left
// out, never "at undefined". Then a rule; the sentence; the chamber's form
// as a button; and the three things the form asks for, each on a line of
// its own: the hearing's date in full, the committee with its chamber, and
// the bill's number as the index has it.
// THE COMMITTEE AS THE PERSON WROTE IT, "House Housing Committee": the
// chamber, the name the station carries (the name its page has, "House
// Housing", less the chamber), and "Committee". A name that says
// "Committee" itself takes only the chamber -- "House Special Committee on
// Housing", not "... on Housing Committee", as cmteTitle has it -- and one
// that already names its chamber is not given it twice.
const testifyCommittee=(house,c)=>{
  const n=String(c||"").trim();
  if(!n)return "";
  const named=n.toLowerCase().startsWith(house.toLowerCase()+" ")?n:`${house} ${n}`;
  return /\bcommittee\b/i.test(n)?named:`${named} Committee`;
};
function testifyButton(d,b,now=new Date()){
  if(!d||!d.term)return "";
  if(d.term!==sittingTerm(now))return "";
  const today=nhDay(now);
  // EACH CHAMBER'S WORD (the audit of 25 October 2026, M2): the House's
  // hearings are "public hearing" and the Senate's "hearing", and the box
  // read the House's alone -- SB 406 of 2026, heard on 13 January, said
  // testimony had not opened. workers/follow reads both the same way. And a
  // hearing on a proposed amendment (testifyHearings).
  const heard=testifyHearings(d);
  const moving=testifyMoving(d,b,today);
  // A hearing still to come, for a bill that can still be heard: a bill that
  // has stopped moving keeps no hearing ahead, whatever a station says; and
  // never a day a committee's report gives (ONE SITTING WITH TWO DATES, at
  // testifyHearings).
  const next=moving?heard.filter(s=>s.when>=today&&!reportDated(s)).sort(testifyOrder)[0]:null;
  const bill=b&&b.n?String(b.n):"";
  // The words beside the drawing are in a span of their own, as Report's
  // are, so the button's gap does not part them.
  const button=(cls,words)=>`<details class="testify ${cls}"><summary>${icon("testify")}<span>${words}</span></summary>`;
  if(next){
    const body=testifyBody(next);
    const [house,url]=TESTIFY_FORMS[body];
    const room=next.venue?roomWords(next.venue):"";
    // THE COMMITTEE WHERE THE STATION NAMES NONE (the review of 26 October
    // 2026): the pane says to choose the committee "as shown below", and
    // three hearings of 2025 -- HB 154's and HB 382's in the Senate, HR 18's
    // in the House -- showed none, where the record names the committee of
    // the bill's referral in that chamber (house_committee, senate_committee),
    // the name the bill's page gives it -- in the House, the committee that
    // has the bill that day (testifyHouseCommittee), which is house_committee
    // where nothing on the record says it has moved.
    const cmte=testifyCommittee(house,next.committee||(body==="H"
      ?testifyHouseCommittee(d,next.when,next.time,next.venue):d.senate_committee));
    // A hearing on a proposed amendment says so (testifyHearings): the bill
    // has had its own, and this one is on "a proposed non-germane amendment
    // (2026-0422h)", in the words the bill's Summary uses for it.
    // ITS NUMBER OPENS IT (the person, 26 October 2026: "the amendment number
    // should link to open it on the bill text tab"): the Bill Text tab, at
    // that amendment, open (AMENDMENT_HASH). Where the record says the tab
    // has amendments to open (namd); otherwise the number is words alone.
    const num=next.amendment_num||"", yr=d.year||(b&&b.year), bid=d.id||(b&&b.id);
    const amd=!next.amendment?"":num&&d.namd&&yr&&bid&&AMENDMENT_HASH.test("amendment-"+num)
      ?esc(next.amendment).replace(`(${esc(num)})`,
        `(<a href="${esc(amendmentHref(yr,bid,num))}">${esc(num)}</a>)`)
      :esc(next.amendment);
    const on=(amd?amd+" to ":"")+(bill?esc(bill):"this bill");
    return button("tlive",`Testify<span class="tuntil"> until ${esc(dateWords(next.when,"short"))}</span>`)
      +`<div class="testifypane">
      <p>The public hearing on ${on} is scheduled for ${esc(dateWords(next.when,"day"))}${
        next.time?` at ${esc(clock(next.time))}`:""}${room?` in ${esc(room)}`:""}. Public testimony is open
      until midnight the day of the hearing.</p>
      <hr class="trule">
      <p>To submit online testimony, choose the hearing date, committee, and bill number as shown below.</p>
      <p><a class="tgo" href="${esc(url)}" target="_blank" rel="noopener">Submit Online Testimony</a></p>
      <ul class="tvals"><li>${esc(dateWords(next.when,"long"))}</li>${cmte?`<li>${esc(cmte)}</li>`:""}${
        bill?`<li>${esc(bill)}</li>`:""}</ul></div></details>`;
  }
  // Only a hearing whose day has gone is one that has passed.
  const past=heard.filter(s=>s.when<today).sort((a,b)=>testifyOrder(b,a));
  const last=past[0];
  // "IT OPENS AGAIN" ONLY WHERE IT CAN: a bill still moving (testifyMoving),
  // heard by one chamber alone -- CACR 13 of 2026, heard in both, was told it
  // opens again in the other -- whose rail has the other chamber's stop and
  // that chamber has not yet decided it. A resolution of one chamber has no
  // such stop: an HR or an SR is never told of another chamber.
  const rail=((d.journey||{}).rail)||[];
  const bodies=new Set(past.map(testifyBody));
  const other=last&&bodies.size===1
    &&rail.find(s=>s.stop===(testifyBody(last)==="H"?"Senate":"House"));
  const again=moving&&!!other&&/^[ht-]$/.test(other.mark||"");
  // ENDED WITHOUT A HEARING (the review of 25 October 2026): HR 2 of 2025,
  // adopted by the House the day it was introduced, and HB 1786 of 2026,
  // whose hearing was cancelled and which died on the table, were never
  // heard, and the pane told their readers testimony "opens once a public
  // hearing is scheduled", which will not happen. It did not open, and the
  // pane says so. The button stays, greyed, since every bill of the sitting
  // term has one (the person, 22 October 2026: "Bills that are from the
  // current year should have the testimony box but greyed out").
  // CLOSED, IN THE OWNER'S WORDS (6 November 2026): "Online testimony
  // submissions for this bill have closed as of January 13, 2026." -- the
  // last past hearing's day, the month in full -- and, only where it can
  // open again (`again`, unchanged), the plain reason, naming the other
  // chamber: "They may open again if the bill goes to the Senate and the
  // Senate holds its own public hearing." Where it is already there, unheard
  // ("h") or tabled ("t") (the owner, 6 November 2026): "They may open again
  // if the Senate holds its own public hearing."
  const there=other&&("the "+other.stop);
  const arrived=again&&/^[ht]$/.test(other.mark||"");
  const why=last
    ?`Online testimony submissions for this bill have closed as of ${esc(dateWords(last.when,"full"))}.`
      +(!again?"":arrived?` They may open again if ${there} holds its own public hearing.`
        :` They may open again if the bill goes to ${there} and ${there} holds its own public hearing.`)
    :moving?"Online testimony has not opened yet: it opens once a public hearing is scheduled."
    :"Online testimony did not open for this bill: it had no public hearing.";
  const shut=last?", closed":moving?", not open yet":", not open: no hearing was held";
  return button("toff",`Testify<span class="sr">${shut}</span>`)
    +`<div class="testifypane"><p>${why}</p></div></details>`;
}
// IN THE ROW AFTER FOLLOW (25 October 2026), or after Cite where a bill has
// none (a bill whose story has ended has no feed): Follow and Testify are the two ways
// to take part in what the bill does next, and Print, Share and Report a
// problem are about this page. Drawn once the bill's record has come, since
// what it says is the record's, and drawn again only when that changes, so
// a pane the reader opened is not shut under them by the next redraw.
// THE ROW OF THE RECORD'S OWN TERM (the review of 25 October 2026): a bill
// number is unique only within its term, and focusActions found HB 104's row
// with no term, so the 2025-2026 bill opened from the search said "then the
// bill, HB 104", the 2023-2024 bill's label, and the next redraw, with the
// right one, drew the button again and shut the pane. The label is the
// row's of the record's term, as Print takes it, whatever row a caller has.
// THIS IS THE ONE PLACE THAT DECIDES THE ROW (the review of 25 October
// 2026): render() and focusActions hand in what they have, and the row of
// the record's own term is chosen here, its label and its kind (whether the
// bill is still moving, testifyMoving) with it. A caller's row is used only
// where the index has none for that term.
const TESTIFY_DRAWN=new WeakMap();
function mountTestify(b,d){
  const acts=document.getElementById("pageacts");
  if(!acts)return;
  if(b&&d&&d.term)b=IDX.find(x=>x.id===b.id&&x.term===d.term)||b;
  const html=b&&d&&!d._error?testifyButton(d,b):"";
  const had=acts.querySelector(".testifyin");
  if(had&&TESTIFY_DRAWN.get(had)===html)return;
  if(had)had.remove();
  if(!html)return;
  const box=document.createElement("div");
  // The open one stands out on a phone too: a row of its own (app.css).
  box.className=html.includes('class="testify tlive"')?"testifyin tliverow":"testifyin";
  box.innerHTML=html;
  TESTIFY_DRAWN.set(box,html);
  const after=acts.querySelector("#followbox")||acts.querySelector(".pcite");
  acts.insertBefore(box,after&&after.parentNode===acts?after.nextSibling:acts.firstChild);
}
function renderSummary(b,d,rsa){
  const S=[];
  // THE SPONSORS FIRST (the owner, 19 November 2026): what was the Sponsors
  // tab, its chips as they were, above the analysis. A bill with none says so
  // here, unless it is of an earlier term, whose About This Record says it.
  const spn=(d&&d.sponsors||[]).length;
  if(spn||!(d&&d.archived))S.push(section("Sponsors",renderSponsors(b,d||{}),"sponsors"));
  const note=d&&d.bill_note;
  if(note&&note.note)S.push(section(titleWords(note.label||"About this bill"),
    `<div class="anbox billnote"><div class="antext">${esc(note.note)}</div></div>
     <p class="src">Written by Granite Record, not quoted from the General Court. It
     describes what this bill number is for, which its title does not say.</p>`,"about"));
  const an=((d.billtext||{}).analysis||"").trim();
  if(an)S.push(section("Official Legislative Analysis",
    `<div class="anbox" data-an="1"><div class="antext" translate="no">${rsa?rsa(esc(an)):esc(an)}</div></div>
     <p class="src">Source: ${gcSource(d)}</p>${rsaLine(d)}`,"analysis"));
  const gl=glossPass();
  const jl=journeyList(b,d,gl);
  if(jl)S.push(section("How It Got Here",jl+(an?"":`<p class="src">Source: ${gcSource(d)}</p>${rsaLine(d)}`),"journey"));
  else if(!an&&(d.docket_url||rsaChapters(d).length||(d.constitution||[]).length))
    S.push(section("Source",`<p class="src">Source: ${gcSource(d)}</p>${rsaLine(d)}`,"source"));
  // ONE HOW IT ENDED (17 October 2026). The story's own closing stage and
  // the session's end were two sections under the same heading; the notes
  // join the stage where the story has one. And what this site holds of an
  // earlier term is not how the bill ended -- a law read it under that
  // heading -- so it has a section of its own.
  const ending=endNote(d);
  let ended=false;
  if(d.stages&&d.stages.length)d.stages.forEach(st=>{
    const here=!!ending&&st.label==="How It Ended";
    if(here)ended=true;
    S.push(section(st.label||"The Story",
    `<p class="story">${gl(voteLinks(storyPeople(esc(st.text),d),b,d))}</p>${(st.notes||[]).map(n=>`<p class="note">${esc(n)}</p>`).join("")}${here?ending:""}`));});
  else if(d.narrative)S.push(section("The Story",`<p class="story">${gl(voteLinks(storyPeople(esc(d.narrative),d),b,d))}</p>`));
  if(ending&&!ended)S.push(section("How It Ended",ending,"ending"));
  const kept=archivedNote(d);
  if(kept)S.push(section("About This Record",kept,"about-record"));
  // NO RELATED BILLS ON THE SUMMARY (Alice, 9 November 2026): it repeated the
  // History tab, which every bill has now. relatedSaid stays for that tab.
  if((d.events||[]).length)S.push(section("The Docket",`<details class="docket"><summary><span class="caret"></span>Show the docket&rsquo;s ${
      d.events.filter(e=>!e.cancelled).length} lines</summary>
      <p class="note">Every action the General Court recorded, in its own words
        and in the order it recorded them.</p>
      <ul class="tl">${d.events.filter(e=>!e.cancelled).map(e=>`<li>
        <span class="d">${e.date?esc(dateWords(e.date)):""}</span>
        <span class="w"><span translate="no">${esc(e.text||"")}</span>${e.cite?` <span class="cite">${
          e.cite_url?`<a href="${esc(e.cite_url)}" target="_blank"
          rel="noopener">${esc(e.cite)}</a>`:esc(e.cite)}</span>`:""}${
          signins(e.testimony)}${
          /* a date put right by hand: the line above still says the other */
          e.date_note?`<span class="note tldate">${esc(e.date_note)}</span>`:""}${
          /* a row the docket files under the wrong bill, and its twin */
          e.row_note?`<span class="note tldate">${esc(e.row_note)}</span>`:""}</span>
        </li>`).join("")}</ul></details>`,"docket"));
  return `${d._error?`<div class="loaderr"><b>This bill's detail did not
    load.</b><span>${esc(d._error)}</span></div>`:""}${
    (d.notes||[]).map(x=>`<p class="note">${esc(x)}</p>`).join("")}<div class="w4s">${S.join("")}</div>`;
}

// THE DAY A VOTE WAS TAKEN LEADS TO THE DAY. A roll call on a bill and a row
// of a member's votes both name the date and the chamber, and each chamber's
// sitting has a page -- /session/H/2026-05-21 -- that nothing here led to:
// of 1,563 sitting pages, 62 had a link from anything but the sitting beside
// them (the audit of 2 October 2026, B3). The date is the link.
//
// ONLY WHERE THE PAGE WAS BUILT. session/days.json is written by the step
// that writes the pages (build_session_pages.py) and lists them; a date not
// on it stays text, because a vote can be on record for a day the sittings
// do not hold and a link to nothing is worse than no link. Asked for once,
// when the first vote is drawn, and the view is drawn again when it lands.
//
// AND THE ROLL CALLS EACH PAGE DRAWS UNDER THEIR OWN ANCHOR (the preview
// check of 25 October 2026): `rc`, {H: {"2025-H-1": "2025-01-08"}, S: {...}},
// read by the same step off the pages it wrote. A page gives "#rc-<key>" only
// to a roll call it draws on no bill, and it may draw one the roll-call file
// files under no bill on a bill's card instead (the House's 2022-H-4 and -5,
// under HB 50 on 5 January 2022), or on a day other than the file's; a link
// to "#rc-<key>" made without asking opened those days at their top.
let SITDAYS=null;       // null while unasked, {} while asked, {H:Set,S:Set,rc}
function needSittings(){
  if(SITDAYS)return;
  SITDAYS={};
  fetch(DATA("session/days.json"))
    .then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status)))
    .then(j=>{SITDAYS={H:new Set(j.H||[]),S:new Set(j.S||[]),rc:j.rc||{}};repaint();})
    .catch(()=>{});    // the dates stay text, which is what they were
}
// The day whose page draws roll call `k` ("2025-H-1") of chamber `body` under
// its own anchor, "#rc-2025-H-1", or "" where no page does.
function rollcallDay(body,k){
  const m=SITDAYS&&SITDAYS.rc&&SITDAYS.rc[body];
  const d=m&&k&&Object.prototype.hasOwnProperty.call(m,k)?String(m[k]):"";
  return d&&SITDAYS[body]&&SITDAYS[body].has(d)?d:"";
}
// `text` as a link to that chamber's sitting of `iso` (2026-05-21), or as it
// came where the sitting has no page. `text` is already escaped.
//
// AT THE BILL (the audit of 25 October 2026, M1): a vote's date opened the
// day's top, and HB 282 was some 36,700px below it on a phone. `bill` is the
// card's id on the page, as build_session_pages.card_anchor gives it --
// "HB282", the number upper-cased with anything else dropped -- and the
// address carries no ".html", which cost a redirect.
//
// AT THE ROLL CALL, WHERE THE PAGE DRAWS IT ON ITS OWN (the preview check of
// 25 October 2026): `k`, the roll call's key, leads to "#rc-<key>" where
// that day's page draws it under that id (rollcallDay), before the bill's
// card. The caller passes no `bill` for a vote on a rule or a code
// ("HRULE64", "HR", "LATE"): no card has that id, and the House's Rule 64
// vote of 8 January 2025 opened its day at the top.
function sittingLink(body,iso,text,bill,k){
  needSittings();
  const has=SITDAYS&&SITDAYS[body]&&SITDAYS[body].has(String(iso||""));
  const at=k&&has&&rollcallDay(body,k)===String(iso)?"rc-"+String(k)
    : String(bill||"").toUpperCase().replace(/[^A-Z0-9]/g,"");
  return has?`<a href="session/${esc(body)}/${esc(iso)}${at?"#"+esc(at):""}">${text}</a>`:text;
}

// What a voice or a division vote's card says of it, under its head.
const NO_NAMES="No record of how each member voted.";
function renderVotes(b,d){
  // NOTHING ABOVE THE VOTES. This tab opened, in turn, by explaining the roll
  // call file and the presiding officer's tie-breaking vote; then with one
  // line saying that roll calls record individual legislators where voice and
  // division votes do not; then with the bill's own count of how many of its
  // floor votes went unrecorded. All three are gone, and the last two for the
  // same reason: every card below now says what its own vote was. A reader
  // who wants to know how many were unrecorded can count the cards that say
  // so, and each one says it where they are looking.
  //
  // IN ONE LINE (the audit of 25 October 2026, S1). Each such card said it in
  // two sentences -- "Decided on a voice vote. There is no count and no record
  // of how individual members voted", and a division's count but not its
  // members -- under a head that already names the kind of vote, beside a ring
  // that already is the count or with no ring at all. What the head and the
  // ring do not say is the line: "No record of how each member voted."
  //
  // d.vote_note is still built and still published in the record; it is only
  // no longer drawn here. build_site_v2.vote_note_for and narrative.py are
  // untouched, so nothing downstream of them changes and the sentence is one
  // line away if it is wanted back.
  const VOTE_IDS=voteAnchors(d);
  return ((d.rollcalls||[]).length?d.rollcalls.map((rc,i)=>{
    const vk=rc.vote_kind||"RC";
    let body;
    if(vk==="RC"){
      body=donut(b.id,i,rc)+fullRecord(b.id,i,rc);
    }else if(vk==="DV"&&rc.yeas!=null){
      // A division vote is counted but anonymous. Chart the split; there is no
      // member list to show, and saying so is the point.
      body=simpleDonut(rc,b.id,i)+`<p class="note" style="margin-top:11px">${NO_NAMES}</p>`;
    }else if(rc.wo){
      // BY THE JOURNAL'S OWN WORDS (the owner, 23 October 2026): a motion the
      // Journal says was carried "without objection" was put to no vote.
      body=`<p class="note" style="margin-top:6px">Adopted without objection: no member
        objected, so no vote was taken and nobody was counted.</p>`;
    }else{
      body=`<p class="note" style="margin-top:6px">${NO_NAMES}</p>`;
    }
    // THE APPROVED VOTE WORDS (the person, 8 October 2026; votes.json): the
    // motion's own name with only OTP, OTPA, ITL and IS abbreviated and a
    // plain gloss -- "Inexpedient to Legislate (ITL, Kill the bill)" -- and
    // the chip saying what the vote did, coloured by the vote's outcome,
    // "Motion Passed: Bill Killed". The key is the build's (motions.py, rc.mk);
    // a record built before it has none and its question stands as the head.
    // The record's own words go on a small line under the head where they
    // differ from it by more than case and an amendment number (rc.mrec).
    return `<section class="rc" id="${VOTE_IDS[i]}">
      <div class="rchead"><h2 class="rcq">${voteHead(rc.mk,rc.question,rc.mf)}${
        rc.amendment?` <span class="ramd">${esc(rc.amendment)}</span>`:""}</h2>
      <span class="rcd">${sittingLink(rc.body==="H"?"H":"S",rc.date,dateWords(rc.date),b.id)} · ${
        rc.body==="H"?"House":"Senate"}${rc.wo?" · Without Objection":
          AVK[vk]?` · ${termMark(vk,AVK[vk])}`:""}</span>
      ${voteChip(rc.mk||"",rc.passed,b.id,rc.mf)}</div>
      ${rc.ruling?`<p class="rcrul">${esc(rc.ruling)}</p>`:""}
      ${rc.mrec?`<p class="rcrec">In the record: <span translate="no">${esc(rc.mrec)}</span></p>`:""}
      ${rc.mover?`<p class="rcby">Moved by ${rc.mover_m?personLink(rc.mover_m):esc(rc.mover)}</p>`:""}
      ${rc.threshold_note?`<p class="note" style="margin:6px 0 0">${esc(rc.threshold_note)}</p>`:""}
      ${rc.outcome_conflict?`<p class="note" style="margin:6px 0 0">${esc(rc.outcome_conflict)}</p>`:""}
      ${body}</section>`;}).join("")
      // THE VOTES PAGE, from a bill with roll calls on it (the owner, 12
      // November 2026): the same bill number, in its own term. ONLY WHERE
      // THERE IS A ROLL CALL (the review of 14 November 2026): /votes holds
      // roll calls alone, and some 9,400 bills voted only by voice or
      // division were led to a page with none of them. The number bare, as
      // /votes reads one: "HB 2-FN-A-L" is HB 2.
      +(d.rollcalls.some(rc=>(rc.vote_kind||"RC")==="RC")
        ?`<p class="src vlink"><a href="${esc(votesLinkFor("",votesBillWords(b.id),b.term||termOfYear(b.year)))}">Find these votes on the votes page</a></p>`:"")
    // BEFORE 1999 THE TAB SAYS WHY IT IS EMPTY (the audit of 25 October
    // 2026, S4): HB 200 of 1997's Summary said the House killed it "on a roll
    // call 286-57" and this tab "No roll call votes on this bill". The named
    // votes this site reads -- the General Court's roll-call files -- begin
    // with the 1999 session; the docket's tallies are in How It Got Here.
    // Said here, where the question is asked, and no longer in About This
    // Record (archivedNote). "Here", because the votes did not begin then:
    // the printed journals of 1997 name who voted, the Senate's its own.
    :termStartOf(d)&&termStartOf(d)<1999
      ?`<p class="note">Named roll calls here begin in 1999. The tallies the
        docket recorded are in How It Got Here; the printed House and Senate
        Journals name who voted.</p>`
    :`<p class="note">No roll call votes on this bill.</p>`)+ballotCard(d);
}

// THE VOTERS' VOTE ON A CONSTITUTIONAL AMENDMENT (the person, 5 October 2026:
// "an additional vote on those CACRs for the public vote with the 2/3
// indicator"). After the chambers' votes, the statewide one at the general
// election, from d.ballot (build_site_v2.ballot_card, out of the hand-made
// ballot_results.json), and the day of it where it is still to come.
//
// THE SAME RING AS EVERY OTHER COUNTED VOTE, with the mark at two thirds of
// the votes cast -- not at a majority, which is the whole point of it: CACR 6
// of 2024 won 65.6% and was not ratified, and a majority mark would call that
// a win. Whether it was ratified is the build's answer (ratified()), drawn
// here, not worked out again.
//
// THE COUNTS ARE NOT IN THE RING. They run to six figures with their
// separators -- "452,307" -- and the hole in the ring is 92px across: a roll
// call's "309 | 9" fits there and "452,307 | 237,221" does not. The yes share
// goes there instead, and the counts in full go in the legend beside it,
// which drops under the ring on a phone and does not wrap a number.
const thou=n=>Number(n||0).toLocaleString("en-US");
const share=(n,of)=>`${(of?100*n/of:0).toFixed(1)}%`;
function ballotRing(y,n,won){
  const tot=(y+n)||1;
  const R=60,C=2*Math.PI*R,GAP=32,gap=C*GAP/360,avail=C-gap-C*1.4/360;  // a hair's break where Yes meets No (ring 1c)
  const seg=(len,fill,sideWon)=>`<circle r="${R}" cx="86" cy="86" fill="none" stroke="${fill}"
    stroke-width="24" opacity="${sideWon?1:.75}"
    stroke-dasharray="${len} ${C-len}" stroke-dashoffset="${-gap/2}"></circle>`;
  // Two thirds of the way round from the gap: where the yes side had to reach.
  const a=(180+GAP/2+(360-GAP)*2/3)*Math.PI/180;
  const said=`The voters: ${thou(y)} yes to ${thou(n)} no, ${share(y,tot)} yes, `
    +`needing two thirds; ${won?"ratified":"not ratified"}`;
  const check=wonMark();
  return `<div class="votewrap"><svg class="donut" viewBox="0 0 172 206" width="172" height="206"
    role="img" aria-label="${esc(said)}">
    <g transform="rotate(90 86 86)">${seg(avail*y/tot,"var(--yes)",won)}</g>
    <g transform="translate(172,0) scale(-1,1)"><g transform="rotate(90 86 86)">${seg(avail*n/tot,"var(--no)",!won)}</g></g>
    ${marker(a,R,"Two thirds of the votes cast","")}${yn(GAP,R,won)}
    <text x="86" y="89" text-anchor="middle" font-size="18" font-weight="600"
      style="font-family:var(--serif)" fill="var(--ink)" font-variant-numeric="tabular-nums">${share(y,tot)}</text>
    <text x="86" y="107" text-anchor="middle" font-size="14" fill="var(--ink-2)">yes</text></svg>
    <div class="legend">
      <div class="lrow"><span class="sw" style="background:var(--yes)"></span>
        <span>Yes${won?check:""}</span><span class="c">${thou(y)} · ${share(y,tot)}</span></div>
      <div class="lrow"><span class="sw" style="background:var(--no)"></span>
        <span>No${won?"":check}</span><span class="c">${thou(n)} · ${share(n,tot)}</span></div>
    </div></div>`;
}
// The votes the tab draws: the chambers' and, on a CACR, the voters'.
const votesDrawn=d=>(d.rollcalls||[]).length+(d.ballot&&!d.ballot.pending?1:0);
// ONE DATE STYLE IN THE CARD, the head's: "Nov 3, 2026" over "The vote is on
// 3 November 2026" and "read 5 October 2026" was two in four lines (the
// review of 5 October 2026), and the head's is every vote card's above it.
//
// WHOSE COUNT IT IS COMES WITH THE RECORD (v.by, v.cite, v.whose, from the
// row's own source: build_site_v2.ballot_card, ballot_source.py). This said
// "Ballotpedia, List of New Hampshire ballot measures" on every card, and on
// 7 October 2026 the person made the Secretary of State the source of every
// amendment the voters have decided -- "Secretary of State, Manual for the
// General Court 1993, p. 442 (NHPR's scan)" -- keeping Ballotpedia for the
// one still to come. A label in parentheses is the file's description of
// how the source lists it, "(the only question; unnumbered)" as the reading
// of 7 October 2026 wrote it, not its words, and is said in the card's own
// sentence, without quotation marks and with a comma for its semicolon:
// "which lists it as the only question, unnumbered".
function ballotCard(d){
  const v=d.ballot;
  if(!v)return "";
  const head=res=>`<div class="rchead"><h2 class="rcq">The voters</h2>
      <span class="rcd">${esc(dateWords(v.date))} · State general election</span>${res}</div>`;
  const lab=String(v.label||"");
  const listed=/^\(.*\)$/.test(lab)?esc(lab.slice(1,-1).replace(/;\s*/g,", "))
    :`&ldquo;${esc(lab)}&rdquo;`;
  const cited=[v.by,v.cite].filter(Boolean).join(", ")||v.source;
  const src=`<p class="src">Source: <a href="${esc(v.source)}" target="_blank"
      rel="noopener">${esc(cited)}</a>, read
      ${esc(dateWords(v.read))}, which lists it as ${listed}.</p>`;
  // An election to come, and one past whose count is not in the file yet
  // (v.over, build_site_v2.ballot_card): the status says "went to the voters"
  // the day after, and so does this.
  if(v.pending)return `<section class="rc ballot" id="vote-ballot">${head("")}
    <p class="bout">${v.over
      ?`The vote was on ${esc(dateWords(v.date))}; its count is not recorded here yet.`
      :`The vote is on ${esc(dateWords(v.date))}.`}</p>
    <p class="note">This ${v.over?"was":"is"} the statewide public vote, at the general
      election. An amendment to the constitution needs two thirds of the votes cast
      on it.</p>
    ${src}</section>`;
  const y=v.yes,n=v.no,tot=y+n,won=!!v.ratified;
  const word=won?"Ratified":"Not ratified";
  const how=3*y===2*tot?"exactly":won?"more than":"short of";
  return `<section class="rc ballot" id="vote-ballot">${head(chip(won?"Ratified":"Not Ratified",`rcres ${won?"pass":"fail"}`))}
    <p class="bout">${word}: ${share(y,tot)} voted yes, ${how} the two thirds it needed.</p>
    <p class="note">This was the statewide public vote, at the general election. An
      amendment to the constitution needs two thirds of the votes cast on it: the
      mark on the ring.</p>
    ${ballotRing(y,n,won)}
    ${v.docket?`<p class="note">${docketDiffers(v)}</p>`:""}
    ${src}</section>`;
}
// WHICH FIGURE DIFFERS, AND WHOSE THE CARD'S ARE. "The docket records this vote
// as 249,759 to 204,475" under "No 204,457" left a transposition for the reader
// to find and did not say which of the two the card drew (the review of 5
// October 2026). Whose they are is the row's source (v.whose): "the Secretary
// of State's" under CACR 22 of 1998, whose docket says 159,439 against the
// Manual's 169,439.
function docketDiffers(v){
  const [dy,dn]=v.docket;
  const side=(got,ours,word)=>got===ours?"":`${thou(got)} votes ${word}, not ${thou(ours)}`;
  const said=[side(dy,v.yes,"for"),side(dn,v.no,"against")].filter(Boolean).join(", and ");
  return `The General Court&#39;s docket records ${said}. The counts above are
      ${esc(v.whose||"its source's")}, and How it got here gives the docket&#39;s.`;
}

// What a player's frame is titled: "Recording of HB 2 - House Finance Public
// Hearing, Mar 12, 2025". `when` is the record's own date, drawn as every
// other date here is where it is one and as it came where it is not.
function recTitle(what,when){
  const day=/^\d{4}-\d\d-\d\d$/.test(String(when||""))?dateWords(when):String(when||"");
  return `Recording of ${what}${day?`, ${day}`:""}`;
}

// "HB 1123 - House Labor Public Hearing", "HB 1123 - Senate Floor Debate".
// Only the kind is title-cased: a committee's name is the General Court's own
// and "Labor, Industrial And Rehabilitative Services" is not how it spells it.
const CHWORD={H:"House",S:"Senate"};
// The kind through kindTitle, which keeps a small word after the first small
// (the cohesion audit's P-5, 30 October 2026): capitalising every word made a
// 1995 hearing "Committee Of Conference".
// A floor row's "committee" is already the chamber, so it is not repeated.
function hearingWhere(s){
  const cmte=(s.committee||"").trim();
  const ch=CHWORD[s.body]||"";
  return (!cmte||cmte===ch)?ch:(ch?`${ch} ${cmte}`:cmte);
}
function stationTitle(b,s){
  const kind=s.what?kindTitle(s.what):"";
  const where=hearingWhere(s);
  return [b.n||b.id, [where,kind].filter(Boolean).join(" ")]
    .filter(Boolean).join(" - ");
}

// THE SENATE COMMITTEE'S OWN REPORT OF THE HEARING, on the Reports tab among
// the committees' reports (19 November 2026; it was under the hearing's video).
//
// A Senate committee's aide writes up every public hearing: who came, which
// side each took, and what each said. The person decided on 24 September that
// these are shown as the Senate published them, members of the public named,
// with the points the report attributes to each. (The online sign-in system is
// a different source and stays counts-only -- signins() above.) Closed by
// default: the station is about the recording, and a report can run to forty
// speakers.
//
// Nothing here rewords a point. senate_hearing_reports.py splits a report into
// speakers only where every line could be placed with confidence; where it
// could not, a section arrives as `text`, the paragraphs and bullets in the
// order the report has them, and is drawn that way with no name attached to
// anything.
const HR_SIDE={support:"for",oppose:"against",neutral:"neutral"};
function hrPoint(p){
  if(typeof p==="string")return `<li>${esc(p)}</li>`;
  return `<li>${esc(p.t||"")}${(p.sub||[]).length
    ?`<ul>${p.sub.map(hrPoint).join("")}</ul>`:""}</li>`;
}
function hrSpeaker(sp){
  // A legislator the build resolved to a member is drawn with the chip
  // everyone else on the site is drawn with, carrying the report's own words
  // for them; the rest of the line -- "Prime Sponsor", a district -- follows
  // as the report printed it. Everybody else is the report's text.
  let name=esc(sp.who||"");
  const m=sp.member;
  if(m&&m.label&&String(sp.who||"").startsWith(m.label)){
    const rest=String(sp.who).slice(m.label.length).replace(/^[\s,:;]+/,"");
    name=`${pchip(m)}${rest?`<span class="hrrole">${esc(rest)}</span>`:""}`;
  }
  const also=(sp.also||[]).map(a=>`<span class="hrrole">${esc(a)}</span>`).join("");
  const pts=sp.points||[];
  // h4 UNDER THE SECTION'S h3 (19 November 2026): the report is on the
  // Reports tab, under its committee's h2, and the outline keeps to four
  // levels (no h5 on the site).
  return `<section class="hrsp"><h4>${name}${also}</h4>${pts.length
    ?`<ul class="hrpts">${pts.map(hrPoint).join("")}</ul>`
    :`<p class="hrnone">The report lists no points under this name.</p>`}</section>`;
}
function hrPlain(items){
  // The unsplit case: paragraphs as paragraphs, bullets as bullets.
  return items.map(x=>typeof x==="string"?`<p class="hrpara">${esc(x)}</p>`
    :`<ul class="hrpts">${(x.li||[]).map(hrPoint).join("")}</ul>`).join("");
}
// `video` is whether the station drew a recording above the report: fifteen
// Senate hearings with a report have none, and there the page said "the
// recording above is the hearing itself" over "No recording matched".
function hearingReport(r,video){
  if(!r)return "";
  const secs=r.sections||[];
  // The size of it, in the summary, so a reader knows what opening it costs.
  const bySide={};let spoke=0,plain=false;
  secs.forEach(s=>{
    if(s.text){if(s.text.length)plain=true;return;}
    const n=(s.speakers||[]).length;spoke+=n;
    if(HR_SIDE[s.side])bySide[s.side]=(bySide[s.side]||0)+n;
  });
  const sides=["support","oppose","neutral"].filter(k=>bySide[k])
    .map(k=>`${bySide[k]} ${HR_SIDE[k]}`);
  const size=spoke
    ?`${spoke} spoke${sides.length&&Object.values(bySide).reduce((a,b)=>a+b,0)===spoke
      ?`: ${sides.join(", ")}`:""}`
    :(plain?"the committee’s summary of the testimony":"no testimony summarized");
  const cmte=r.committee||"Senate committee";
  const when=r.completed||r.heard;
  const fact=(k,v)=>v?`<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`:"";
  const times=[r.opened&&`opened ${r.opened}`,r.closed&&`closed ${r.closed}`]
    .filter(Boolean).join(", ");
  const pos=(r.positions||[]).filter(p=>p[1]);
  // A committee can hear an amendment on its own after the bill, the same
  // afternoon, and report it separately; the summary says which this is.
  const amd=r.subject?/AMENDMENT\s*#?\s*([0-9A-Za-z-]+)/i.exec(r.subject):null;
  return `<details class="hrep"><summary><span class="caret"></span><span>
    <b>The committee’s hearing report${amd?` on amendment ${esc(amd[1])}`:""}</b>
    · ${esc(size)}</span></summary>
    <div class="hrb">
    ${r.subject?`<p class="hrsrc"><b>Heard:</b> ${esc(r.subject)}</p>`:""}
    <p class="hrsrc">What each person said, as summarized in the ${esc(cmte)}’s
      hearing report${when?` of ${dateWords(when)}`:""}. The report is the committee
      staff’s summary of the hearing, not a transcript${video
        ?"; the recording of the hearing is on the Videos tab":""}.</p>
    <dl class="hrfacts">${fact("Hearing",times?`${dateWords(r.heard)}, ${times}`:dateWords(r.heard))}${
      fact("Members present",r.present)}${fact("Members absent",r.absent)}</dl>
    ${pos.length?`<h3>Who took a position</h3><dl class="hrfacts">${
      pos.map(p=>fact(p[0],p[1])).join("")}</dl>`:""}
    ${secs.map(s=>{
      const body=s.text?hrPlain(s.text)
        :(s.speakers||[]).map(hrSpeaker).join("");
      const empty=!(s.text||[]).length&&!(s.speakers||[]).length;
      return `<h3>${esc(s.label)}</h3>${s.text&&s.text.length
        ?`<p class="hrnote">This section is shown as the report sets it out,
          because the report does not make clear who said which part.</p>`:""}${
        empty?`<p class="hrnone">${esc(s.note||"None.")}</p>`:body}`;}).join("")}
    </div></details>`;
}

// A SITTING WHOSE RECORDING NEVER NAMES ITS BILL (17 October 2026, the
// wording the person approved). segment_markers found the bill nowhere in the
// recording's captions, by number or by title, so there is no moment to mark
// and none is coming; the page says that rather than "ongoing work". It names
// the captions because they are what was read: a chair may have said a number
// the captions lost, and "the recording does not name it" would then be false.
// The note under the card's one button, said once (the owner, 26 October
// 2026): a paragraph under the note said it a second time, at length.
const NOT_NAMED="bill not named in the captions";

// A ROOM AS THE DOCUMENTS TAB SAYS IT (the person, approved 17 October 2026):
// "Legislative Office Building 210-211" for the clerk's "LOB 210-211", with
// plain_action.BUILDINGS' buildings.
//
// THE SAME WORDS AS plain_action.place, AND EVERYWHERE A ROOM IS SHOWN (the
// audit of 25 October 2026, S7): the Calendar, a committee's meetings,
// those ahead and those held, and its Meets In said the clerk's "GP 231"
// and the database's "GP Room 230" where a bill's Hearings tab said
// "Granite Place 232". One rule,
// in the browser and in build_pages' Calendar alike -- the room together
// ("GP231"), the Office Building with a letter too many ("LOBO 202-204"), a
// building alone, "Room 100, SH", the House chamber -- and preflight holds it
// to plain_action.place's own cases. "GP Room 230" is "Granite Place 230",
// the room the docket calls "GP 230", so one room reads one way.
//
// SL IS THE STATE LIBRARY (the person, 26 October 2026: "SL is the state
// library map room"), and a room with a name is said after its building
// whichever side the clerk wrote it: "SL Map Room", "SL Rm Map Room", "Room
// Map Room, SL" and "Map Room, SL" are all "State Library Map Room", where
// Testify, the Hearings tab and a Senate Education meeting said "SL Map
// Room". And "Rm" is "Room": a Senate committee Meets In "SH Rm 100", its
// hearings "State House 100". plain_action.BUILDINGS, _named and
// _PLACE_BLDG, in the same order.
//
// AND THE CLERK'S OLD CODES (the R2 polish batch, 30 October 2026): the
// docket's "RM207,LOB" before 2007, a study committee's "Room 102 LOB" and
// "LOB Rooms 306-308", the Senate's "SH RM 207", turned round to "LOB 207"
// and so worded. plain_action's _ROOM_FIRST and _ROOM_THEN_CODE.
const ROOM_BUILDINGS={LOB:"Legislative Office Building",LOBO:"Legislative Office Building",
  SH:"State House",GP:"Granite Place",SL:"State Library"};
const roomWords=v=>{
  const t=String(v||"").split(/\s+/).filter(Boolean).join(" ");
  if(/^(?:SH,?\s+)?(?:Reps|Representatives)'?\s+Hall(?:,?\s*SH)?$/i.test(t))
    return "Representatives' Hall, State House";
  if(/^(?:LOBO|LOB|SH|GP|SL)$/.test(t))return ROOM_BUILDINGS[t];
  return t.replace(/\b(?:Room\s+)?((?:[A-Z][\w']*\s+)+Room)\s*,\s*(LOBO|LOB|SH|GP|SL)\b/g,
      (m,n,k)=>`${ROOM_BUILDINGS[k]} ${n}`)
    .replace(/\b(LOBO|LOB|SH|GP|SL)\s+(?:Rm\.?\s+|Room\s+)?((?:[A-Z][\w']*\s+)+Room)\b/g,
      (m,k,n)=>`${ROOM_BUILDINGS[k]} ${n}`)
    .replace(/(^|[,;(]\s*)RMs?\.?\s*,?\s*(\d+(?:-?[A-Z])?(?:\s*[-/]\s*\d+(?:-?[A-Z])?)?)\s*[,/]?\s*(LOB|ST\.?\s*HOUSE|STATE\s+HOUSE|SH)\b/gi,
      (m,p,n,k)=>`${p}${k.toUpperCase()==="LOB"?"LOB":"SH"} ${n.replace(/ /g,"")}`)
    .replace(/(^|[,;(]\s*)[Rr]ooms?\s+(\d+(?:-?[A-Z])?(?:\s*[-/]\s*\d+(?:-?[A-Z])?)?)\s+(LOB|SH|GP|SL)\b/g,
      (m,p,n,k)=>`${p}${k} ${n.replace(/ /g,"")}`)
    .replace(/\bRoom\s+(\w[\w .\-]*?)\s*,\s*([A-Z]{2,3})\b/gi,
      (m,r,k)=>`Room ${r.trim()}, ${ROOM_BUILDINGS[k.toUpperCase()]&&k.toUpperCase()!=="LOBO"
        ?ROOM_BUILDINGS[k.toUpperCase()]:k}`)
    .replace(/\b(LOBO|LOB|SH|GP|SL) ?(?:Rooms? |R[Mm][Ss]?\.? ?)?([0-9][0-9A-Za-z\-]*)\b(?!:)/g,
      (m,k,n)=>`${ROOM_BUILDINGS[k]} ${n}`);
};
// WHERE THIS SITE'S RECORDINGS BEGIN, in one sentence for every page that
// says it: a bill's Hearings tab and a Videos view with nothing in a term
// before then. The month is about_figures.STREAM_START_WORDS, and preflight
// holds the two together.
const STREAM_BEGIN_SAID="Recordings here begin in May 2020, with the General Court&rsquo;s YouTube channels.";
// "approximate", the one word an inferred moment carries (CLAUDE.md,
// Timestamps), on a floor card: where the clerk was not heard to open the
// bill -- a weak marker's start, or no start at all and Play opening shortly
// before the vote.
const floorApprox=s=>s.debate_start==null||s.start_stated===false;
// A floor appearance's motions IN THE VOTES TAB'S WORDS (S2): "Ought to Pass
// with Amendment (OTPA, Pass the bill with changes)" for the record's "OTPA",
// by the key build_site_v2.motion_keys read each one with (motions.classify,
// as a roll call's head on the Votes tab), or the record's own words where it
// names no motion the words have. An amendment's number the record's words
// carry goes beside the head, as it does on the Votes tab (.ramd).
function motionsLine(s){
  const said=(s.motions||[]).map((m,i)=>{const k=(s.mks||[])[i]||{};
    const amd=k.mk?(String(m).match(/\b(?:19|20)\d\d-\d{3,4}[a-z]\b/gi)||[]):[];
    return voteHead(k.mk||"",m,k.mf)+(amd.length?` <span class="ramd">${esc(amd.join(", "))}</span>`:"");});
  return said.length?`<div class="pbar" style="border-top:none">
          <span style="color:var(--ink-2)">${said.length===1?"Motion":"Motions"}: ${
            said.join(" · ")}</span></div>`:"";
}
// A SITTING WITH NO RECORDING TO PLAY, drawn as a card of its own: the day, the
// place, the sign-in counts and the committee's hearing report. A sitting the
// docket notes and the page does not draw, a Senate hearing dated by its
// committee's report, several recordings of the day with none chosen, and
// everything before the chambers streamed. The sittings with a recording are
// the view's (hearingView).
function hearingCard(b,s){
  let inner="";
  // A RECORDING OF THAT DAY EXISTS AND WHICH ONE THIS IS WAS NOT ESTABLISHED:
  // the day and the committee are known and the tape is not (317 proceedings,
  // 236 of them House Finance, whose divisions stream apart). Offered in the
  // order the matcher found them; nothing ranks them. One sentence (the
  // owner, 25 October 2026, S2).
  if(s.state==="candidates"&&(s.candidate_ids||[]).length){
    const ids=s.candidate_ids;
    const links=ids.map((v,i)=>`<a href="https://www.youtube.com/watch?v=${
      esc(v)}" target="_blank" rel="noopener">Recording ${i+1}</a>`).join(" · ");
    const n=["","One","Two","Three","Four","Five"][ids.length]||ids.length;
    inner=`<div class="vbox"><p>${n} recordings that day; the record doesn&rsquo;t
      say which covers this bill: ${links}</p></div>`;
  }
  // A HEARING DATED BY THE SENATE COMMITTEE'S OWN REPORT, where the docket has
  // no Senate hearing of the bill that day (build_site_v2.report_station),
  // said as the person decided on 24 September.
  else if(s.dated_by==="report")inner=`<div class="vbox"><p><b>Dated by the
    committee&rsquo;s own report.</b> The docket records no Senate hearing of
    this bill on this day${(s.docket_heard||[]).length?`; it records one on
    ${s.docket_heard.map(x=>esc(dateWords(x,"full"))).join(" and ")}`:""}. This is the date the Senate
    committee&rsquo;s hearing report gives, and the report is on the Reports
    tab as the Senate filed it. No recording is linked to it.</p></div>`;
  // Before the channels the tab's own note says so once (renderHearings).
  else if(s.state==="prestream")inner="";
  else inner=`<div class="vbox"><p>No recording matched to this proceeding.</p></div>`;
  return `<div class="stn pend">
    <div class="w">${esc(dateWords(s.when))}${s.time?" at "+esc(clock(s.time)):""}${s.venue?" · "+esc(roomWords(s.venue)):""}</div>
    <div class="t">${esc(stationTitle(b,s))}</div>${inner}${
      /* The Senate's hearing report is the Reports tab's (19 November 2026). */
      signinsHeaded(s.testimony)}</div>`;
}

// WHERE THE VIEW OPENS A SITTING'S RECORDING, and what to say of the moment
// (the states are build_site_v2.station_for_proceeding's and station_for_floor's).
// `from` is where the player starts, `start` and `end` the bill's own moments
// where there are any, `approx` whether the start is an inference, `note` what
// to say where the moment was not found.
function hearingPlace(s){
  const h={from:0,start:null,end:null,endWord:"ends",approx:false,note:"",said:""};
  const st=s.state;
  if(st==="located"||st==="stated"){
    // Open essentially AT the mark: a boundary is timed to the caption line
    // the words begin in, so two seconds clips no syllable.
    h.from=Math.max(Math.floor(s.start-2),0);
    h.start=s.start;
    h.end=s.end&&s.end>s.start?s.end:null;
    h.approx=!s.start_stated;
  }else if(st==="approximate"){
    // Hearings run late and never early: a few minutes before the time it
    // was set for, as a place to start scrubbing and not a claim.
    h.from=Math.max(secs(s.predicted)-300,0);
    h.note=s.not_named?NOT_NAMED:"exact moment not found";
  }else if(st==="whole_video"){
    h.note="The recording covers this bill only.";
  }else if(st==="consent"){
    // Named nowhere in the recording, so it went through on the consent
    // calendar: what the calendar adopts is the committee's report, whatever
    // it recommends ("decided", not "passed", 3 October 2026).
    h.said=`Decided on the consent calendar, without separate debate, so there is no moment in the
      recording for it. The recording is the whole session.`;
  }else if(st==="floor_precise"||st==="floor_stated"){
    // A roll call closes the item, so its time is the END of the debate; the
    // player opens where the chair took it up, else ten minutes before.
    const ws=s.window_start!=null?Math.max(Math.floor(s.window_start),0):null;
    h.from=s.debate_start!=null?Math.max(Math.floor(s.debate_start),0):Math.max(ws,Math.floor(s.debate_end)-600);
    h.start=s.debate_start!=null?s.debate_start:null;
    h.end=s.debate_end;
    h.endWord=st==="floor_precise"?"vote at":"ends at";
    h.approx=floorApprox(s);
  }else if(st==="floor_dated"){
    h.from=s.debate_start!=null?Math.max(Math.floor(s.debate_start),0):0;
    h.start=s.debate_start!=null?s.debate_start:null;
    h.approx=floorApprox(s);
    if(s.debate_start==null)h.note="exact moment not found";
  }else h.note=s.not_named?NOT_NAMED:"exact moment not found";
  return h;
}
// What was voted at a sitting: a floor sitting's roll calls of its day and
// chamber (the Votes tab's chip, with its count), a committee's report dated
// to its day (the Reports tab's chip, with its count).
function hearingOutcome(b,d,s){
  const out=[];
  if(/^floor/.test(s.state||"")||/floor/i.test(s.what||"")){
    // A floor sitting names its chamber as its "committee" (station_for_floor).
    const ch=s.body||{House:"H",Senate:"S"}[s.committee]||"";
    // Only the motions this sitting is drawn for (its mks), where it names any:
    // the day's other votes on the bill are the Votes tab's.
    const want=(s.mks||[]).map(k=>k&&k.mk).filter(Boolean);
    (d.rollcalls||[]).filter(rc=>rc.date===s.when&&rc.body===ch&&rc.passed!=null
      &&(!want.length||want.indexOf(rc.mk)>=0)).forEach(rc=>{
      const t=tallyOf(rc);
      out.push(voteChip(rc.mk||"",rc.passed,b.id,rc.mf)+(t?` <span class="vwtally">${tallyWhole(t)}</span>`:""));});
  }else{
    (d.reports||[]).filter(r=>r.date===s.when&&r.dated!=="printed"&&(!r.body||!s.body||r.body===s.body)).forEach(r=>{
      const rec=r.majority_recommendation, x=(r.reports||[]).find(e=>e.vote_yeas!=null);
      if(rec)out.push(recChip(rec,x?`${x.vote_yeas}–${x.vote_nays}`:""));});
  }
  return out.join(" ");
}
// A time in the recording as YouTube writes one: 5:43:23, 43:23.
const hmsShort=x=>{const t=Math.max(0,Math.floor(x)),h=Math.floor(t/3600),m=Math.floor(t/60)%60,
  ss=String(t%60).padStart(2,"0");return h?`${h}:${String(m).padStart(2,"0")}:${ss}`:`${m}:${ss}`;};
// One moment as the button that moves the player there. A ROUND PLAY BUTTON,
// NOT A CHIP'S SHAPE (the owner, 19 November 2026): beside the sign-in counts,
// drawn as chips, two bordered boxes with a time in them read as two more
// counts. `word` is what the moment is, for a screen reader ("starts",
// "ends", "vote at"); `shown` a word beside the time, where the time alone
// would not say it (the floor's vote).
const hearingMoment=(pid,t,word,shown)=>`<button type="button" class="jump vwjump" data-seek="${
  esc(pid)}|${Math.max(0,Math.floor(t))}" aria-label="Play from ${hms(t)}, ${word==="vote at"?"the vote"
  :`where it ${esc(word)}`}">${icon("play")}${hmsShort(t)}${shown?` ${esc(shown)}`:""}</button>`;
// The bill's moments in the recording, as one line by the player: "Where this
// bill is in the recording: [5:43:23] to [5:46:00]", and "approximate" once
// where the moment is inferred (CLAUDE.md, Timestamps).
function hearingMoments(h,pid){
  const end=h.end!=null?hearingMoment(pid,h.end,h.endWord,h.endWord==="vote at"?"vote":""):"";
  const start=h.start!=null?hearingMoment(pid,h.start,"starts",""):"";
  if(!start&&!end)return "";
  // One word for the pair: the start's where there is one, else the end's.
  const approx=!!h.approx;
  return `<p class="vwmoms"><span class="vwml">Where this bill is in the recording</span>${
    start}${start&&end?`<span class="vwto">to</span>`:""}${end}${approx?`<i class="approx">approximate</i>`:""}</p>`;
}
// What is under the player for the sitting chosen. EACH FACT ONCE (the owner,
// 19 November 2026): the row chosen in the list already says the day, the
// kind, the committee and the length, so under the player are only what it
// does not -- the bill's moments, first, by the player they move; then the
// time and the room, with the recording on YouTube; what was voted; and who
// signed in, under their own heading. The Senate's hearing report is the
// Reports tab's.
function hearingDetail(b,d,s,h,pid){
  const out=[hearingMoments(h,pid)];
  if(h.note)out.push(`<p class="vwnone">${esc(h.note[0].toUpperCase()+h.note.slice(1))}${/\.$/.test(h.note)?"":"."}</p>`);
  if(h.said)out.push(`<p class="vwnone">${h.said}</p>`);
  if(s.state==="whole_video"&&s.title)out.push(`<p class="vwnone">${esc(s.title)}</p>`);
  const vid=String(s.video_id||""), at=Math.max(0,Math.floor(h.from||0));
  const where=[s.time?esc(clock(s.time)):"",s.venue?esc(roomWords(s.venue)):"",
    vid?`<a href="https://www.youtube.com/watch?v=${esc(vid)}${at?`&t=${at}s`:""}" target="_blank" rel="noopener">On YouTube</a>`:""];
  out.push(`<p class="vwkinds">${vwJoin(where)}</p>`);
  const oc=hearingOutcome(b,d,s);
  if(oc)out.push(`<p class="vwres">${oc}</p>`);
  out.push(motionsLine(s));
  out.push(signinsHeaded(s.testimony));
  return out.join("");
}
// THE TAB IS A COMMITTEE'S VIDEOS TAB, FOR ONE BILL (the owner, 10 November
// 2026: "changing the ways bills are formatted to be more similar to how the
// committee videos tab is formatted ... we'd only have one player and the
// format would be cleaner"). videoView draws it: one player at the top, the
// bill's recordings as its playlist beside it (below it on a phone), in the
// order of the bill's story -- the docket's: a hearing, its executive
// session, the floor -- and under the player, for the one chosen, what the
// bill's own sittings showed one at a time (hearingDetail). Choosing a row
// loads its recording in the player at the bill's moment.
const HEAR_CHOSEN={};
function hearingView(b,d,rec){
  const key=`bill|${dkey(b.id)}`;
  const rows=rec.map(([s,si])=>{
    const h=hearingPlace(s), pid=`h${si}_${String(s.video_id).replace(/[^\w-]/g,"")}`;
    return {id:`h${si}`,video:s.video_id,pid,date:s.when,seconds:s.seconds,from:h.from,
      who:hearingWhere(s)||b.n||b.id,what:stationTitle(b,s),
      kinds:kindChips([s.what]),line:[hearingWhere(s)],
      playText:h.from>0?`Play from ${hmsShort(h.from)}`:"Play the recording",
      detail:()=>hearingDetail(b,d,s,h,pid)};});
  // A row's address is the bill's Videos tab where the page is a bill's;
  // anywhere else (the search list, with the bill open) it is where the reader is.
  const here=location.pathname.replace(/\/+$/,"");
  const path=/^\/bill\/\d{4}\/[a-z0-9]+(?:\/[a-z]+)?$/i.test(here)
    ?`${here.replace(/\/(?:hearings|videos)$/,"")}/videos`:here;
  // NO CAPTION UNDER THE PLAYER (`bare`, the owner, 19 November 2026): it
  // said the committee, the day and the length the chosen row says, and its
  // "On YouTube" is in the line under the player (hearingDetail).
  return videoView({who:b.n||b.id,key,rows,chosen:HEAR_CHOSEN[key]||rows[0].id,bare:true,
    // THE COUNT AND NOTHING MORE (the owner, 19 November 2026).
    heading:`${rows.length.toLocaleString()} recording${rows.length===1?"":"s"}`,
    href:()=>path,pid:r=>r.pid,onChoose:id=>{HEAR_CHOSEN[key]=id;},
    source:"Recordings from the General Court&rsquo;s House and Senate YouTube channels."});
}
function renderHearings(b,d){
  // WHERE THIS SITE'S RECORDINGS BEGIN, ONCE (the audit of 25 October 2026,
  // S4), at the top of the tab. Not where recording began: the House
  // Calendars of 2013-2019 announce hearings streamed live, and none of those
  // is on either YouTube channel, so "no recording exists" and "not
  // livestreamed before 2020" are both claims the record contradicts. The
  // month is about_figures.STREAM_START_WORDS, and preflight holds the two
  // together.
  const all=d.stations||[];
  const pre=all.some(s=>s.state==="prestream")?`<p class="note">${STREAM_BEGIN_SAID}</p>`:"";
  const rec=all.map((s,si)=>[s,si]).filter(x=>x[0].video_id);
  const plain=all.filter(s=>!s.video_id);
  if(all.length){
    return pre+(rec.length?hearingView(b,d,rec):"")
      +(plain.length?`<div class="hplain">${rec.length?`<h3 class="vwh">No recording to play</h3>`:""}${
        plain.map(s=>hearingCard(b,s)).join("")}</div>`:"");
  }
  // A MEETING THE DOCKET NOTICED AND THE PAGE DOES NOT DRAW. HB 273 of 2017's
  // history says "The docket schedules a public hearing for January 10,
  // 2017", of a bill the House did not introduce, and this tab said there
  // were no scheduled proceedings on file. The notice is a line of the docket
  // (e.notice), with its reason beside it.
  return (d.events||[]).some(e=>e.notice)
    ? `<p class="note">The docket gave notice of a meeting on this bill, and
       none is drawn here. The history on the Summary tab says why, and the
       docket there lists the notice.</p>`
    : `<p class="note">No hearing or meeting is on record for this bill.</p>`;
}

// Each calendar entry carries the majority's recommendation and, when the
// committee split, the minority's. The two are different motions and must
// not both show the majority's -- on a divided report that would read as
// though the dissenters agreed.
// Every report the tab draws, counted the same way it draws them. This used
// to count only the written ones, so HB686 read "(4)" above five blocks, and
// the 319 bills whose only report is one the docket recorded showed no count
// at all above a report that was plainly there.
// Stations with a recording, counted the way the tab draws them. A station
// with no video_id draws "No recording matched" and is not a video; on the
// terms before the House streamed every station is one, so those pages
// carry no count rather than "Hearings (0)".
//
// A "candidates" station HAS a recording -- several, in fact. It is the case
// where the committee was recorded that day and which of its recordings this
// sitting is has not been established, so the page names them all and picks
// none. It carries no video_id precisely because nothing was picked, so a
// filter on video_id alone read it as no recording at all and left it out of
// the count: 263 sittings across 239 bill pages, every one of them a tab
// reading one fewer than the tab lists.
const videoCount=d=>(d.stations||[])
  .filter(s=>s.video_id||s.state==="candidates").length;
// AND THE SENATE'S HEARING REPORTS (19 November 2026), which the tab draws
// as its public hearing reports.
const reportCount=d=>(d.reports||[]).reduce((n,r)=>n+((r.reports||[]).length),0)
                     +(d.docket_reports||[]).length+heardReports(d).length;
// THE SENATE COMMITTEES' REPORTS OF THEIR PUBLIC HEARINGS, in the order of the
// bill's sittings: each on the station of the hearing it reports
// (build_site_v2.attach_hearing_reports), with that station.
const heardReports=d=>(d.stations||[]).flatMap(s=>(s.reports||[]).map(r=>({r,s})));

// The first year of a bill's term, or 0 (17 October 2026: a 1995 report
// was told its calendar "has not been read into the site yet", and no
// calendar before 1997 is online to read).
const termStartOf=d=>parseInt(String((d&&(d.term||d.year))||"").slice(0,4),10)||0;
// A REPORT WITH NO REASONING SAYS WHAT IT DOES RECORD (the manager, 29 October
// 2026). "Records the recommendation and the vote" was said of every report
// with no text, and an interim study statement such as HB 1547 of 2010's
// records a recommendation and no vote. The sentence names what the report
// carries: the recommendation, the vote, both or neither.
function reportNoReasons(hasRec,hasVote){
  const what=hasRec&&hasVote?"the recommendation and the vote":hasRec?"the recommendation":hasVote?"the vote":"";
  return what?`This report records ${what}, and gives no reasoning.`:"This report gives no reasoning.";
}
function renderReports(b,d,rsa){
  const recFor=(r,side)=>side==="Minority"
      ? (r.minority_recommendation||"") : (r.majority_recommendation||"");
  // What the chamber did between one report and the next, keyed on the report
  // it comes before. A bill sent back to a committee that has already reported
  // it comes out reported again, and without this the second report reads as
  // an unexplained repeat of the first -- which is what a committee reporting
  // twice looked like on the nine bills it happens to.
  const acts={};
  (d.report_actions||[]).forEach(a=>{(acts[a.before]=acts[a.before]||[]).push(a);});
  const between=key=>(acts[key]||[]).map(a=>
    `<p class="note" style="margin:0 0 16px">Between these reports the docket
      records, on ${esc(dateWords(a.date))}: <em>${esc(a.text)}</em></p>`).join("");
  // The day the committee signed its report, where the docket states it; the
  // day the calendar carrying it was published, where it does not. Saying
  // which is the difference between a fact and a stand-in for one.
  const when=r=>!r.date?"":`<span class="secsub">${esc(dateWords(r.date))}</span>`
      +(r.dated==="printed"?` <span class="repas">as printed</span>`:"");
  const cited=r=>{
    if(!r.cite)return "";
    // The House's source string IS the citation -- "House Calendar 51, 2025".
    // The Senate's reports come from the General Court's database and their
    // source names that, which is not what a reader wants beside a committee's
    // name; the docket's own citation for the same report is.
    // "Senate Calendar 13" beside the House's "House Calendar 14", not "SC
    // 13" (17 October 2026): docLong spells out the docket's shorthand.
    const t=esc(r.body==="S"?docLong(r.cite):(r.source||r.cite));
    // NO LEADING SEPARATOR. It divided the citation from the date when the two
    // shared a line; in the wide layout the date is above it in a column and
    // the dot divides it from nothing.
    return `<span class="repcite">${r.cite_url
      ? `<a href="${esc(r.cite_url)}" rel="noopener">${t}</a>` : t}</span>`;
  };
  // "SENATE JUDICIARY COMMITTEE" -- whose report this is, as the heading
  // rather than as small print beside the date. A bill can be reported by
  // four different committees and the reader needs to know which one is
  // speaking before they read what it said.
  // In Title Case as typed, now that capitals no longer hide the record's own
  // case (the cohesion audit's I-1): each part through titleWords, so a
  // name stored as "JUDICIARY" reads "Judiciary", and "Committee" added only
  // where the name does not carry it ("Joint Committee on Address").
  const repName=(cmte,body)=>{
    const n=[body,cmte].filter(Boolean).map(titleWords).join(" ");
    return /\bcommittee\b/i.test(n)?n:n+" Committee";};
  // EACH REPORT SAYS WHAT IT IS (the owner, 19 November 2026), under its
  // committee and over its date: a public hearing's report or an executive
  // session's, in the chip the Videos tab's rows give those meetings
  // (kindChips' colours). The committee, the chip, the date, the calendar.
  const head=(r,cmte,body)=>`<div class="rephead">
      ${[body,cmte].filter(Boolean).length
        ? `<h2 class="sech">${esc(repName(cmte,body))}</h2>`:""}${repKind("exec")}
      <div class="repmeta">${when(r)}${cited(r)}</div></div>`;

  // ONE REPORT IS ONE ELEMENT, so that it can be laid out as one. The head
  // and its blocks were siblings of the pane, which left the vertical
  // arrangement as the only one available: `.card .pane > *` caps every child
  // at the measure, so on a 1,094px pane the whole tab ran in a 560px column
  // with 534px of nothing beside it, while the Summary tab next to it used
  // the full width. Wrapped, the two halves can sit side by side above
  // 1100px -- what the report IS on the left, what the committee SAID on the
  // right -- and stack back to exactly today's order below it.
  const rep=(h,body)=>`<article class="rep">
    <div class="repside">${h}</div><div class="repbody">${body}</div></article>`;

  const written=(d.reports||[]).map(r=>{
    const divided=!!r.minority_recommendation;
    // The committee's vote is printed at the end of the report body in the
    // calendar, where it reads as a footnote to a paragraph of prose. It
    // belongs beside the label it is a vote on.
    //
    // Where the committee split, the two numbers are the two sides: the count
    // that carried the majority recommendation, and the count that did not.
    // Where one report was filed, neither number belongs to anybody else, so
    // the whole tally sits with it -- 19-0, or 18-1.
    const tally=(r.reports||[]).map(x=>x).find(x=>x.vote_yeas!=null);
    // THE VOTE INSIDE THE CHIP (the owner's walk of dry run 8, 8 November
    // 2026): "Recommended for Future Legislation (10–4)". A report with a
    // recommendation carries its count in the chip; one without keeps the
    // count beside the label, as before.
    const voteOf=e=>{
      if(e.vote_yeas==null&&!tally)return "";
      const y=e.vote_yeas!=null?e.vote_yeas:tally.vote_yeas;
      const nn=e.vote_nays!=null?e.vote_nays:tally.vote_nays;
      return divided?String(e.side==="Minority"?nn:y):`${y}–${nn}`;
    };
    const committeeTally=e=>{
      if(e.vote_yeas==null&&!tally)return "";
      const y=e.vote_yeas!=null?e.vote_yeas:tally.vote_yeas;
      const nn=e.vote_nays!=null?e.vote_nays:tally.vote_nays;
      return `<span class="cvote" title="Committee vote ${y}–${nn}">${voteOf(e)}</span>`;
    };
    const cmte=((r.reports||[])[0]||{}).committee||"";
    const blocks=(r.reports||[]).map(e=>{
      const rec=recFor(r,e.side);
      return `<div class="repblock">
        <div class="repline">
          <span class="secsub">${esc(e.side)}</span>
          ${rec?"":committeeTally(e)}
          ${rec?recChip(rec,voteOf(e)):""}</div>
        <p class="repby">${/* THE WRITER AS THE PERSON'S CHIP where the build
             named one member for certain (build_site_v2.report_author); the
             report's own words where it did not. */
             e.author_m&&e.author_m.slug?pchip(e.author_m):esc(e.author)}</p>
        ${e.amendment?`<p class="note" style="margin:0 0 7px">Amendment ${
          esc(e.amendment)}.</p>`:""}
        ${/* Where the House Calendar printed another bill's report under
             this heading (report_check.py), the page says so: the text
             below is then the committee's filed copy, or there is none. */
          e.note?`<p class="note" style="margin:0 0 7px">${esc(e.note)}</p>`:""}
        ${(e.text||"").trim()
          ? `<p class="srwhy">${rsa(esc(e.text))}</p>`
          // 350 of the Senate's 1,446 reports carry no reasoning at all. That
          // is a fact about the report, not a gap in the site, and saying so
          // is better than an empty space under a heading. Not where a note
          // above has said why there is none: that report did give reasons,
          // and they are not the ones the calendar printed.
          : e.note?"":`<p class="note" style="margin:0">${
             reportNoReasons(!!rec,!!committeeTally(e))}</p>`}
        </div>`;}).join("");
    return {date:r.date,rank:1,html:between(r.date)+rep(head(r,cmte,r.body==="S"?"Senate":"House"),
      (divided?`<p class="note">The committee split. Both reports are printed
        below in the committee's own words.</p>`:"")+blocks)};});

  // Reports the docket records and this site has no written text for. Once the
  // Senate's own reports came out of the General Court's database, 964 of
  // these turned into written blocks above and what is left is the remainder:
  // a House report printed in a calendar not read in yet, or a Senate report
  // the database does not carry.
  const docket=(d.docket_reports||[]).map(r=>{
    const vote=r.vote_yeas!=null&&r.vote_nays!=null&&!r.recommendation
      ? `<span class="cvote" title="Committee vote ${r.vote_yeas}–${r.vote_nays}"
          >${r.vote_yeas}–${r.vote_nays}</span>` : "";
    // The same three-part heading the written reports use -- who, by what vote,
    // for what motion. The Senate files one report and does not label it, and
    // leaving the label out left a bare "3-2" hanging where every block above
    // it reads "MAJORITY 10" or "COMMITTEE 17-0".
    const amd=r.amendment?`<p class="note" style="margin:0 0 7px">Amendment ${
      esc(r.amendment)}${r.new_title?", which also changes the bill’s title":""}.</p>`:"";
    return {date:r.date,rank:1,html:between(r.date)+rep(head(r,r.committee,r.body==="S"?"Senate":"House"),
      `<div class="repline">
        <span class="secsub">${esc(r.side||"Committee")}</span>${vote}
        ${r.recommendation?recChip(r.recommendation,r.vote_yeas!=null&&r.vote_nays!=null?`${r.vote_yeas}–${r.vote_nays}`:""):""}</div>
      ${amd}
      <p class="note" style="margin:var(--sp-5) 0 0">${r.body!=="S"&&termStartOf(d)&&termStartOf(d)<1997
        ? "The written report for this one is not on the site: the General Court’s online calendars, which print the reports, begin in 1997. This is what the docket records of it."
        : "The written report for this one is not on the site; this is what the docket records of it."}</p>`)};});

  // THE SENATE COMMITTEES' REPORTS OF THEIR PUBLIC HEARINGS (moved from the
  // Videos tab, 19 November 2026), each headed as the committee reports are.
  const heard=heardReports(d).map(({r,s})=>({date:r.heard||s.when,rank:0,html:rep(`<div class="rephead">
      <h2 class="sech">${esc(r.committee||"Senate Committee")}</h2>${repKind("hearing")}
      <div class="repmeta"><span class="secsub">${esc(dateWords(r.heard||s.when))}</span></div></div>`,
    hearingReport(r,!!s.video_id))}));
  const none=`<p class="note">No committee report on file. A report is recorded in the docket
      when a committee reports the bill out, and the reasoning behind it is printed
      in the House Calendar or filed with the Senate; neither has happened here yet.</p>`;
  // ONE LIST, OLDEST FIRST, WHATEVER THE KIND (the owner, 19 November 2026,
  // in place of two groups of the same day): a day's public hearing before
  // its executive session, and a report with no date last. The sort is
  // stable, so reports of one kind and one day keep the order they came in.
  const all=heard.concat(written,docket).sort((x,y)=>{
    const a=x.date||"9999",c=y.date||"9999";
    return a<c?-1:a>c?1:x.rank-y.rank;});
  return veto(d)+(all.length?all.map(x=>x.html).join(""):none)+sosArchive(d);
}
// WHAT A REPORT IS, as a chip under its committee: the meeting it comes out of,
// in the colours the Videos tab's rows give that kind of meeting (kindChips,
// meeting_kinds.json's).
const REP_KIND={hearing:["Public Hearing Report","public hearing"],exec:["Executive Session Report","executive session"]};
function repKind(k){
  const [word,meet]=REP_KIND[k], w=MEET_KIND[meet]||[];
  return `<p class="repkind">${chip(word,`calkind ${w[1]||"k-other"}`)}</p>`;
}
// THE COMMITTEES' OWN FILES (the owner, 19 November 2026: "Link now, trimmed
// PDFs later"): the Secretary of State's archive page listing the bill's
// House and Senate committee files, scanned, where build_site_v2 gives one
// (sos_archives.address says when). Once a bill, under the reports, and not
// counted among them. Nothing of it is fetched; the link leaves the site and
// says so, as every such link does.
function sosArchive(d){
  const u=d&&d.sos_archives;
  return u?`<p class="src repsos">The committee files on this bill, scanned, are at the
    <a href="${esc(u)}" target="_blank" rel="noopener">Secretary of State&rsquo;s archive</a>.</p>`:"";
}

// WHY the governor vetoed it, which the docket does not record. Read into the
// House on the day and printed in that day's calendar under a heading of its
// own; the calendar is cited so a reader can check the words against the
// document they came from.
//
// Quoted in full rather than summarised. It is a short written statement
// published by its author, which is a different thing from a caption -- the
// site does not quote those because they garble bill numbers, and a garbled
// quotation with a citation on it is worse than none.
function veto(d){
  const v=d.veto_message;
  if(!v||!(v.text||[]).length)return "";
  const cite=v.source&&v.source.url
    ? `<a href="${esc(v.source.url)}" target="_blank" rel="noopener">${
        esc(v.source.name||"the House calendar")}</a>`
    : esc((v.source||{}).name||"the House calendar");
  return `<section class="vmsg">
    <h2 class="sech">The Governor&rsquo;s Veto Message</h2>
    ${v.text.map(p=>`<p>${esc(p)}</p>`).join("")}
    <p class="vsig">${esc(v.governor||"")}${
      v.date?` <span class="secsub">${esc(dateWords(v.date))}</span>`:""}</p>
    <p class="src">Printed in ${cite}.</p>
  </section>`;
}

// Sponsors, grouped by chamber with the originating one first. A House bill
// co-sponsored by two senators is a House bill, and reading the Reps first is
// reading it in the order it happened. Which chamber that is comes from the
// PRIME SPONSOR'S OWN SEAT, because that is what settles it for a concurrent
// resolution, where the bill number does not.
function renderSponsors(b,d){
  const spAll=d.sponsors||[];
  const spPrime=spAll.find(s=>s.prime)||spAll[0]||{};
  const chOf=s=>String(s.chamber||"").toUpperCase().slice(0,1);
  const origin=chOf(spPrime)||(/^S/i.test(b.id)?"S":"H");
  const CHNAME={H:"Representatives",S:"Senators"};
  // A sponsor's name links to that member's own page. It was the one place a
  // person was named on this site and could not be followed.
  const pill=pchip;
  const spRest=spAll.filter(s=>!["H","S"].includes(chOf(s)));
  // A SECTION OF THE SUMMARY (19 November 2026), so each chamber's names are
  // an h3 under its "Sponsors", and only where the names are of more than
  // one chamber: a House bill's lone "Representatives" said nothing.
  const split=["H","S"].filter(ch=>spAll.some(s=>chOf(s)===ch)).length+(spRest.length?1:0)>1;
  const spBlock=ch=>{const l=spAll.filter(s=>chOf(s)===ch);return l.length
    ?`${split?`<h3 class="spch">${CHNAME[ch]} <span class="sechn">${l.length}</span></h3>`:""}
      <div class="chosen">${l.map(pill).join(" ")}</div>`:"";};
  // A count per party, and nothing said about it. Sorted by party code, so the
  // order is fixed rather than a ranking by size.
  const pc={};
  spAll.forEach(s=>{const k=String(s.party||"").toUpperCase().slice(0,1);
    if(k)pc[k]=(pc[k]||0)+1;});
  const spParty=Object.keys(pc).sort().map(k=>
    `<span title="${esc(PARTY_NAME[k]||k)}">${pc[k]} ${esc(k)}</span>`).join(" \u00b7 ");
  // THE COUNT UNDER THE CHIPS (the owner, 19 November 2026): over them it
  // stood beside the section's heading and read as a second one.
  const sp=spAll.length?`
    ${spBlock(origin)}${spBlock(origin==="S"?"H":"S")}
    ${spRest.length?`${split?`<h3 class="spch">Chamber Not on File <span class="sechn">${spRest.length}</span></h3>`:""}
      <div class="chosen">${spRest.map(pill).join(" ")}</div>`:""}
    <p class="spcount">${spAll.length} Sponsor${spAll.length===1?"":"s"}${
      spParty?` \u00b7 ${spParty}`:""}</p>`:"";
  // WHERE THE NAMES WERE READ. Before 2023 the only list on this site is the
  // sponsor line printed on the bill's own text (text_sponsors.py): the first
  // name there is taken as prime, and a name matched to nobody who cast a roll
  // call that term is shown as it is printed, without a party.
  const fromText=spAll.length&&spAll.every(s=>s.source==="bill text");
  const asPrinted=fromText&&spAll.some(s=>!s.member_id);
  // 1989 TO 1998 THE NOTE SAYS WHERE THE NAMES WERE READ, AND NO MORE (the
  // owner, 14 November 2026: "not necessary to get into that fine of detail
  // and just let the pages speak for themselves"). The General Court's
  // sponsor record for the bill places a name in full where it can
  // (past_roster.py) and one it cannot is shown as printed; no named roll call
  // of those years is on this site, so none is said to be matched to a
  // member who voted that term. The term is tested as renderVotes tests it.
  const early=termStartOf(d)&&termStartOf(d)<1999;
  // A BILL WHOSE PRINTED LINE NAMES NOBODY. 1991 HCR 13 and HR 19 print "INTRODUCED BY:
  // REFERRED TO:" with no name after either, and the page listed a sponsor called
  // REFERRED TO. Their names come from the General Court's own sponsor record instead
  // (text_sponsors.unprinted), and the page says so rather than implying they were read
  // off the bill like every other name of that term.
  const unprinted=spAll.length&&spAll.every(s=>s.unprinted);
  // A BILL ONLY THE HOUSE JOURNAL CARRIES (journal_bills.py): its sponsors are
  // the journal's list of bills introduced, and the first is taken as prime.
  const fromJournal=spAll.length&&spAll.every(s=>s.source==="House Journal");
  // THE STANDING NOTE IS GONE. It read "Prime sponsor in bold. From the
  // General Court sponsor file." with a link to the docket, and all three
  // parts were being said twice. The prime sponsor carries a PRIME label
  // inside its own chip, which says it in the place a reader is looking and
  // survives being read aloud, where bold does neither. Where the names came
  // from is what the whole site is; the sponsor file is the unremarkable
  // case. And the docket link is on the Summary tab already, in the "On the
  // record" panel as "This bill on gencourt", so nothing here was the only
  // way to the source.
  //
  // WHAT IS KEPT IS THE UNUSUAL CASE, and only on the bills it applies to.
  // Before 2023 there is no sponsor file: the names are read off the sponsor
  // line printed on the bill's own text, and one that matches nobody who cast
  // a roll call that term is shown as printed, without a party. That is a
  // caveat about the record rather than a description of the furniture, no
  // card states it, and a reader comparing a pre-2023 roster with a modern
  // one would otherwise have no way to know the two were gathered differently.
  return `${sp||`<p class="note">No sponsors on file.</p>`}${fromText
    ?`<p class="note" style="margin-top:12px">As named on the sponsor line of
        the bill's text, where the first name is the prime sponsor.${asPrinted&&!early
        ?` A name without a party is shown as the text prints it: it could not
          be matched to one member who voted that term.`:""}</p>`:""}${unprinted
    ?`<p class="note" style="margin-top:12px">The bill's own text names no
        sponsor. These are the names the General Court's sponsor record gives
        it.</p>`:""}${fromJournal
    ?`<p class="note" style="margin-top:12px">As named in the House Journal's
        list of bills introduced, where the first name is the prime
        sponsor.</p>`:""}`;
}

// Amendments, in the order the docket took them up. A committee amendment
// is considered before any floor amendment, and where two touch the same
// section the later one governs -- so the sequence carries meaning, and it
// is shown as the record has it rather than grouped or sorted.
// The fiscal note, as the table the bill's own PDF prints. A figure sits
// under a year only where the row has one figure per year; where it has fewer
// the row spans, because which years the second figure covers is not stated
// and putting it under one of them would be inventing an answer.
//
// ON A PHONE, ONE ROW PER LINE, ITS YEARS BENEATH (the person, 7 November
// 2026). The same table, reflowed by app.css below 45em: each row's name on
// a line of its own, and under it its figures, each over a short heading
// (`data-y`, "FY26" for "FY 2026"), since the column heads are not drawn
// there. A row's class says how wide its figures run, which decides how many
// share a line: "fns" (six characters at most, "$0", "$5,000") all of them,
// "fnm" at most two, "fnl" (a sentence) one each; "fnspan" is a row the
// source did not break down by year, its value once. The roles keep it a
// table to a screen reader when its rows are not drawn as table rows, as on
// the Data page (.dpdl).
const FN_SHORT=6, FN_LONG=40;
const fnYear=y=>{const m=/^FY\s*\d{2}(\d{2})$/i.exec(String(y).trim());return m?`FY${m[1]}`:String(y);};
const fnFit=vs=>{const w=Math.max(0,...vs.map(v=>String(v).length));
  return w<=FN_SHORT?"fns":w<=FN_LONG?"fnm":"fnl";};
function fiscalTable(f){
  if(!f)return "";
  const table=t=>{
    if(t.raw)return `<div class="fnraw">${t.caption?`<h4>${esc(t.caption)}</h4>`:""}
      ${t.raw.map(l=>`<p>${esc(l)}</p>`).join("")}</div>`;
    const n=(t.years||[]).length;
    const short=t.years.map(fnYear);
    return `<div class="fnwrap"><table class="fn" role="table">
      ${t.caption?`<caption>${esc(t.caption)}</caption>`:""}
      <thead role="rowgroup"><tr role="row"><th role="columnheader"></th>${t.years.map(y=>
        `<th scope="col" role="columnheader">${esc(y)}</th>`).join("")}</tr></thead>
      <tbody role="rowgroup">${t.rows.map(r=>`<tr role="row" class="${r.span?"fnspan":fnFit(r.values)}"><th scope="row" role="rowheader">${esc(r.label)}</th>${
        r.span
          ? `<td colspan="${n}" role="cell">${esc(r.values.join(" \u00b7 "))}</td>`
          : r.values.map((v,i)=>`<td role="cell" data-y="${esc(short[i]||"")}">${esc(v)}</td>`).join("")
      }</tr>`).join("")}</tbody></table></div>
      ${t.footnote?`<p class="src">${esc(t.footnote)}</p>`:""}`;
  };
  return `<section class="fnsec"><h3 class="amdsec">Fiscal impact</h3>
    ${f.lead?`<p class="fnlead">${esc(f.lead)}</p>`:""}
    ${(f.tables||[]).map(table).join("")}
    <p class="src">Source: NH General Court</p></section>`;
}

// THE BILL TEXT AS A DOCUMENT: the section that sat below the tabs, as a
// function so the Bill Text tab can hold it too. A bill with one printing
// and no amendments has no version history for the tab to show, and its
// text was drawn only below the tabs on the bill's own page -- so in the
// bills list, where no bill is the page's own, the tab opened empty (the
// person, 24 September: "sometimes just doesn't display anything"). Such a
// bill now carries this in its tab, and the block below the tabs is kept
// for bills with a version history only, so no text is drawn twice.
function billTextSection(b,d,rsa){
        // HOW LONG THE DOCUMENT IS, MEASURED, because this block is not in a
        // tab: it sits below whichever one is open and was never hidden. HB 2
        // of 2025 is 478,101 characters of text and 527,359 more across 43
        // amendments, which laid the card out at 222,985px on a desktop and
        // 504,778px on a phone -- three hundred and fifty screens of document
        // under the summary of it. The median bill of the term is 11,511
        // characters and wants no ceremony, so it opens as it always has.
        const bodyLen=((d.billtext||{}).body||"").length;
        const amdLen=(d.amendments||[]).reduce((n,a)=>n+((a&&a.text)||"").length,0);
        const nAmd=(d.amendments||[]).length;
        const LONG=30000;
        const shut=bodyLen+amdLen>LONG;
        const what=nAmd?`the text and ${nAmd} amendment${nAmd===1?"":"s"}`
                       :"the text";
        return `<section class="btsec"><h2 class="sech">Bill Text</h2>
        <p class="btwhat">The bill and its amendments, as the General Court publishes them. The other tabs are this site’s account of the record; this is the document.</p>
        <details class="btdoc"${shut?"":" open"}><summary><span class="shut">Show ${
          what}</span><span class="open">Hide ${what}</span></summary>${
        renderBillText(b,d,rsa)}</details></section>`;}

function renderBillText(b,d,rsa){
  // What the mark says on hover: an amendment's bracket is the amendment's,
  // and the bill's own is the bill's (17 October 2026: the Bill Text said
  // "removed by this amendment" of a bill with no amendment).
  const brackets=(s,why="removed by this amendment")=>s.replace(/\[([^\]]{1,400})\]/g,
    (_,inner)=>`<del class="cut" title="${why}">${inner}</del>`);
  const amds=(d.amendments||[]).map(x=>{
    const who=x.mover||x.proposed_by||"";
    const state=x.adopted===true?"adopted":x.adopted===false?"rejected":"";
    return `<div class="amd">
      <div class="amdhead"><span class="amdn">${esc(`${x.kind||"Amendment"} ${x.num||""}`.trim())}</span>
        ${state?chip(state==="adopted"?"Adopted":"Rejected",
          `cstat ${state==="adopted"?"s-law":"s-done"}`):""}
        <span class="amdd">${x.date?esc(dateWords(x.date)):""}${
          AVK[x.vote_kind]?` \u00b7 ${AVK[x.vote_kind]}`:""}</span></div>
      ${who?`<p class="amdby">${esc(who)}</p>`:""}
      ${(x.targets||[]).length?`<p class="amdt">Changes ${
        x.targets.map(v=>`<span class="tgt">${esc(v)}</span>`).join(" ")}</p>`:""}
      ${(x.supersedes||[]).length?`<p class="amdsup">Later than ${
        x.supersedes.map(s=>`${esc(s.num)} (${s.shared.map(esc).join(", ")})`).join(", ")
        }, so where they change the same thing this one governs.</p>`:""}
      ${x.text
        ? `<details class="amdtext"><summary>Read the amendment</summary>
             <p translate="no">${brackets(rsa(esc(x.text)))}</p>
             <p class="src">Text in ${"["}brackets] is being removed. Text being
               added is underlined in the original, and underlining is lost when
               a PDF is read as text, so additions are not marked here.${
               x.source?` From ${esc(x.source)}.`:""}</p></details>`
        : `<p class="note">The text is not in the calendars this site has read.
             It was moved on the date above and the docket records the outcome.</p>`}
    </div>`;}).join("");

  // AFTER brackets, which it uses. billLines built above brackets threw
  // "Cannot access 'brackets' before initialization" on every bill, so
  // renderDetail never returned and every card sat on "Loading..." with the
  // data already fetched and in hand. Both now live in this one short
  // function, eight lines apart, where the order is visible.
  //
  // The bill as the General Court publishes it. The version label is the most
  // important thing on it: "as introduced" and "as amended by the House" are
  // different laws, and a reader who misses which one they are looking at has
  // misread everything below. SEC and OUTLINE, which shape it, are module
  // constants now: they depend on nothing and were being recompiled per bill.
  const billLines=(txt)=>String(txt||"").split("\n")
    .flatMap(l=>l.split(OUTLINE)).map(raw=>{
    const line=raw.trim();
    if(!line)return "";
    const html=brackets(rsa(esc(line)),"removed from current law by this bill");
    if(/^(?:Be it Enacted|That the following|Whereas\b|RESOLVED\b)/i.test(line))
      return `<p class="enact">${html}</p>`;
    const m=SEC.exec(line);
    if(m)return `<p class="sec"><b>${esc(m[1])}</b> ${html.slice(m[0].length)}</p>`;
    // A subparagraph indents under the section it belongs to; a new RSA
    // section number stands as a heading, which is how it is printed.
    if(/^(?:[IVXL]{1,5}\.|\([a-z]\))/.test(line))return `<p class="sub">${html}</p>`;
    if(/^\d{1,3}:\d+[-\w]*\s+[A-Z]/.test(line))return `<p class="rsahead">${html}</p>`;
    return `<p class="ln">${html}</p>`;
  }).join("");
  const bt=d.billtext;
  // Amendments belong with the text, not beside it. Each one is a step from
  // one version of the bill to the next, so they are shown as the sequence
  // that produced what is on screen rather than as a separate list to be
  // cross-referenced.
  const btBlock=bt?`
    <div class="btver">${chip(bt.version?titleWords(bt.version):"Version Not Stated","btv")}
      ${(bt.in_text||[]).length?`<span class="btamd">includes ${
        bt.in_text.map(a=>esc(a.num)).join(", ")}</span>`:""}</div>
    ${/* The analysis is the first thing on the Summary tab now. It was
           only here, and this block only renders on a focused bill, so a
           card expanded in a list never showed it. */""}
    ${fiscalTable(bt.fiscal)}
    <div class="bttext"><h3>The bill</h3>
      <p class="src">Text in ${"["}brackets] is being removed from current law.
        Text being added is printed in bold italics in the original, and that
        formatting is lost when the page is read as text, so additions are not
        marked here.</p>
      <div class="billbody" translate="no">${billLines(bt.body||"")}</div></div>
    ${amds?`<div class="amdsteps"><h3 class="amdsec">How it got here</h3>
      <p class="note">Each amendment is a step from one version to the next, in
        the order the docket took them up. A committee amendment is considered
        before any floor amendment, and where two change the same section the
        later one governs.</p>${amds}</div>`:""}`
   :(amds?`<p class="note">The text of this bill has not been read into this
       site yet, but the amendments to it have. The Documents tab links to the
       text on the General Court's own site.</p>
       <div class="amdsteps"><h3 class="amdsec">How it got here</h3>${amds}</div>`
     :`<p class="note">The text of this bill has not been read into this site
       yet. The Documents tab links to it on the General Court's own site.</p>`);
  // New Hampshire prints text being REMOVED in square brackets. Text being
  // added is underlined, and underlining does not survive a PDF being read as
  // text -- so deletions can be marked here and additions cannot. That
  // asymmetry is stated rather than left for a reader to discover, because
  // marked deletions invite the assumption that everything unmarked is
  // unchanged, and half of it is new.
  return btBlock;
}

// THE DOCUMENTS TAB, GROUPED (the person's choice A, 14 October 2026): the
// bill's own three links first, then its calendars and its journals, each
// row dated and saying what happened in plain words, the clerk's line under
// them as the citation. The note that opened the tab ("Everything below is
// published by the General Court...") is gone: every row names whose it is.
const DOCSRC={HC:"House Calendar",SC:"Senate Calendar",HJ:"House Journal",SJ:"Senate Journal"};
const docLong=l=>String(l||"").replace(/^(HC|SC|HJ|SJ)\b/,m=>DOCSRC[m]);
const DOCGROUPS=[["bill","The Bill"],["cal","Calendars"],["jour","Journals"],["other","Other Records"]];
function docGroup(x){
  if(x.kind!=="record")return "bill";
  const m=/^(H|S)(C|J)\b/.exec(String(x.label||""));
  return m?(m[2]==="C"?"cal":"jour"):"other";
}
function renderDocuments(b,d){
  const docs=d.documents||[];
  if(!docs.length)return `<p class="note">No official documents on file for this bill yet. The
         bill text and docket links come from the General Court's status page,
         which is fetched separately.</p>`;
  const rows={bill:[],cal:[],jour:[],other:[]};
  docs.forEach(x=>{
    // THE ACTIONS THIS CITATION IS THE RECORD OF. The docket carries the
    // same citation on the event it belongs to, so the two are joined on it
    // -- and a citation covering several actions names all of them, because
    // it is the record of all of them. Where nothing matches, DOCWHAT's
    // sentence stands as it always did.
    // NOT A ROW THAT CALLS A MEETING OFF (e.called_off, 7 October 2026): the
    // docket list shows it with the note that says so, and here, its mark
    // stripped as every line's is, it would read as the notice it cancels.
    const acts=(d.events||[]).filter(e=>e.cite&&e.cite===x.label&&!e.called_off);
    const g=docGroup(x);
    // The day, which the grouped rows show in a column of their own; a key
    // link of the bill's own carries none.
    const of=acts.length?dateWords(acts[0].date):"";
    // Plain words first where the build wrote them, the clerk's line under
    // them as the citation; the line alone where there are none.
    const what=acts.length
      ? `<span class="docacts">${acts.map(e=>e.plain
          ? `<span class="docplain">${esc(e.plain)}</span><span class="docraw" translate="no">${esc(e.text)}</span>`
          : `<span class="docplain">${esc(e.text)}</span>`).join("")}</span>`
      // NOT "the General Court's page saying where the bill stands" where it did
      // not: a bill the House Journal leaves out of those it introduced reads
      // Not introduced here and IN COMMITTEE there.
      : `<span class="${x.kind==="record"?"docacts":"docwhat"}">${x.kind==="status"&&d.status_source==="House Journal"
          ? STATUS_NOT_FROM_PAGE
          : x.kind==="status"&&d.ballot&&!d.ballot.pending
          ? statusUpToTheVoters(d) : (DOCWHAT[x.kind]||"")}</span>`;
    // ONE DOCUMENT ROW, components.doc_row (the plan's step 7).
    rows[g].push(docRow({kind:x.kind,label:x.kind==="record"?docLong(x.label):x.label,
      url:x.url,of,what}));
  });
  return DOCGROUPS.filter(([k])=>rows[k].length).map(([k,h])=>
    `<h2 class="sech docgrp">${h}</h2><ul class="docs docs-${k}">${rows[k].join("")}</ul>`).join("");
}

// The tabs, and one call per pane. Everything this reads is either a
// parameter or the return value of a call made on the line that uses it,
// so there is no declaration here whose order could be got wrong.
// ============================================================== versions ==
//
// WHAT EACH AMENDMENT CHANGED. A bill is reprinted at every stage and the
// changes are usually small -- HB650's first amendment turned one word,
// "unencumbered" into "unobligated" -- which is exactly what nobody finds by
// reading two seven-thousand-character documents side by side.
//
// Three files rather than one, and each fetched only when it is picked: the
// index (median 1.1 KB), a version's text, and one comparison's detail. One
// file held all of it at first and HB2, the budget with 54 versions, came to
// 11.4 MB.
const VERS = {};                       // bill -> the index, once fetched
const VTEXT = {};                      // url -> text, once fetched
const VPICK = {};                      // bill -> which version is showing
const VMODE = {};                      // bill -> "text" or "changes"
// THE TAB OPENS ON THE FULL TEXT (the person, 7 October 2026, F15): the
// current version, whole, as the Court printed it. What changed is one press
// away; it opened on that, which answered a question before the reader had
// read the bill it was about. One default, read by both the pane and what it
// fetches, so the two cannot ask for different views.
const VMODE_FIRST = "text";

function verKey(b){ return `${b.year||yearOf(b.id)}/${b.id}`; }

// IS THERE AN INDEX TO ASK FOR. build_bill_versions writes
// /versions/<year>/<ID>.json for a bill with more than one version or with
// amendments, and for no other -- 1,087 of the 33,030 records that draw a
// Bill Text tab. The tab itself is drawn far more often than that, because a
// bill with one version and no amendments still has TEXT, and that text is in
// the record already.
//
// Without this the pane asked for the index on all 33,030 and printed "The
// versions of this bill could not be loaded. HTTP 404" on the 29,841 where
// there was never going to be one -- in a warning box, above the bill text
// that had loaded fine. Checked against the built site: this predicate is
// true for exactly the bills that have the file, 0 either way.
function hasVersionIndex(d){
  return !!d && (((d.nver || 0) > 1) || !!(d.namd || 0));
}

// WHAT ONE PRINTING DID TO THE NEXT, DRAWN ON THE DOCUMENT rather than beside
// it. The older view excerpts the changed passages with context and elides the
// rest, which answers "what changed" but loses where. This keeps the bill's
// own paragraphs and marks the change in place, so a reader sees the section
// it happened in.
//
// TWO MARKINGS, TWO VIEWS, NEVER OVERLAID. The Full text view shows the
// COURT's marking -- what the bill does to existing law. This shows the
// AMENDMENT's -- what this printing did to the one before it. They are
// different questions about the same words, and drawing both at once would
// make a passage that is added-by-the-bill and removed-by-an-amendment
// unreadable, so this view reads the block's plain text and ignores the
// per-run roles.
// A RULE IS DRAWN AS A RULE (the look of 7 October 2026). The Court's
// documents draw their horizontal rules in characters -- a run of "─", "-",
// "_" or ". . .", 40 to 160 of them -- and with Full text now the first view
// (F15), a phone showed the rule under a bill's sponsors wrapped onto three
// lines. Such a paragraph keeps its characters, which are the document's, and
// stays on one line, cut at the column's edge (app.css, .vrule).
const VRULE=/^[\s\-─_.=]+$/;
const vblkClass=(bl,t)=>`vblk vblk-${esc(bl.k||"ln")}${
  VRULE.test(t)&&t.replace(/\s/g,"").length>=8?" vrule":""}`;

function vmarked(bs,ms,link=x=>x){
  const by={};
  ms.forEach(m=>{(by[m[0]]=by[m[0]]||[]).push(m);});
  const out=[];let skipped=0;
  const gap=()=>{
    if(!skipped)return;
    out.push(`<p class="vgapn">${skipped.toLocaleString()} paragraph${
      skipped===1?"":"s"} unchanged</p>`);
    skipped=0;
  };
  bs.forEach((bl,bi)=>{
    const mine=by[bi];
    if(!mine){if(bl.k!=="head"&&bl.k!=="legend")skipped++;return;}
    gap();
    const t=(bl.runs||[]).map(r=>r[1]).join("");
    // A removal is anchored at the same offset as the insertion that replaces
    // it, so the struck words are drawn first and read as "this became that".
    mine.sort((x,y)=>(x[1]-y[1])||(x[3]==="-"?-1:1));
    let at=0,html="";
    mine.forEach(m=>{
      const s=m[1],e=m[2],op=m[3];
      if(s>=at)html+=link(esc(t.slice(at,s)));
      if(op==="-"){html+=`<del class="vdel">${link(esc(m[4]||""))}</del>`;
        at=Math.max(at,s);}
      else{html+=`<ins class="vins">${link(esc(t.slice(s,e)))}</ins>`;
        at=Math.max(at,e);}
    });
    html+=link(esc(t.slice(at)));
    out.push(`<p class="${vblkClass(bl,t)}">${html}</p>`);
  });
  gap();
  return `<div class="vdoc" tabindex="0" role="region" aria-label="Bill text">${out.join("")}</div>`;
}

// A VERSION'S DAY AS THE RECORD STAMPS IT, "12/11/2025 16:02:08", said the
// way every date on the site is (dateWords, month first): the Bill Text tab
// printed "12/11/2025" under each version and "Amendment of 05/07/2026" until
// the review of the polish foundation (8 October 2026). Anything else is cut
// at its first space, as it was.
function recordDay(s){
  const m=/^(\d{1,2})\/(\d{1,2})\/(\d{4})\b/.exec(String(s||""));
  return m?dateWords(`${m[3]}-${m[1].padStart(2,"0")}-${m[2].padStart(2,"0")}`)
    :String(s||"").split(" ")[0];
}
// WHAT THE DOCKET SAYS OF AN AMENDMENT, set beside it on the Bill Text tab (the
// owner's walk of 8 November 2026: "its number, whether it was only proposed or
// adopted, and whether it came from the committee or from the floor"). The
// record's amendment rows (build_site_v2.bill_amendments) carry it: `kind` is
// the docket line's own word -- Committee Amendment, Floor Amendment, Minority
// Amendment, Enrolled Bill Amendment, or plain Amendment where the line says
// no more -- and `adopted` is true or false only where the line's motion says
// the amendment carried or failed. Where it says neither the row says nothing,
// and a plain "Amendment" gives no origin chip: nothing is guessed. The words
// are the ones renderBillText's amendments already use, in its chips.
const AMD_ORIGIN={"Committee Amendment":"Committee","Floor Amendment":"Floor",
  "Minority Amendment":"Minority","Enrolled Bill Amendment":"Enrolled Bill"};
// "2025-0695h" and "0695h" are one number, as amendmentOwn's matching has it.
const amdSameNo=(a,b)=>{a=String(a||"").toLowerCase();b=String(b||"").toLowerCase();
  return !!a&&!!b&&(a===b||a.endsWith("-"+b)||b.endsWith("-"+a));};
const amdFact=(d,num)=>((d&&d.amendments)||[]).find(x=>amdSameNo(x.num,num))||null;
// THE ORIGIN IS IN THE NAME (Alice, 9 November 2026): "Floor Amendment
// 2025-0695h", not "Amendment 2025-0695h" beside a Floor chip. A docket line
// that says only "Amendment", or no docket line, keeps the plain word.
const amdName=(f,num)=>`${f&&AMD_ORIGIN[f.kind]?f.kind:"Amendment"} ${num}`;
function amdBadges(f){
  if(!f)return "";
  return f.adopted===true?chip("Adopted","cstat s-law"):f.adopted===false?chip("Rejected","cstat s-done"):"";
}
// Who moved it, the day the docket took it up and how it was decided.
function amdWhen(f){
  return [f.mover||f.proposed_by||"",f.date?dateWords(f.date):"",AVK[f.vote_kind]||""]
    .filter(Boolean).map(esc).join(" · ");
}
function renderVersions(b,d){
  const key=verKey(b), ix=VERS[key];
  // Nothing to load, so nothing to say about loading it. The bill's own text
  // is rendered below this pane from the record, which is where it has always
  // come from for these bills; an empty pane leaves that as the whole answer
  // rather than putting a failure notice on top of it.
  if(!hasVersionIndex(d))return "";
  if(!ix)return `<p class="spin">Loading the versions…</p>`;
  if(ix._error)return `<p class="note">The versions of this bill could not be
    loaded. ${esc(ix._error)}</p>`;
  const vs=ix.versions||[], amds=ix.amendments||[];
  // A STATUTE CITED IN A VERSION'S TEXT OR AN AMENDMENT'S LINKS TO ITS LAW'S
  // PAGE, as it does in the bill's own record (makeRsa): the bill's map and
  // the index's, which names every citation in every text of the bill
  // (build_version_links.py). Links alone: a defined term gets no pop-up
  // here, because which chapter's definitions apply to a passage is stated
  // only in the "Amend RSA ..." clause above it, and a pop-up on the wrong
  // chapter's definition would be a false statement of the law.
  const link=makeRsa({rsa:Object.assign({},(d&&d.rsa)||{},ix.rsa||{})});
  // THE CURRENT VERSION BY DEFAULT, which is the last one the record has.
  if(VPICK[key]===undefined)VPICK[key]=vs.length?vs.length-1:0;
  const mode=VMODE[key]||VMODE_FIRST;
  const i=Math.min(VPICK[key],Math.max(0,vs.length-1));

  // A group of toggle buttons, not a tablist: it declared role="tablist" with
  // no role="tab" inside, which a screen reader announces as an empty list of
  // tabs, and no key handler moved through it.
  const vbtn=(v,j)=>`<button class="vbtn${j===i?" sel":""}" data-ver="${esc(key)}|${j}"
      aria-pressed="${j===i?"true":"false"}">${esc(v.title)}<i>${
      esc(recordDay(v.date))}</i></button>`;

  // NO BARS. There used to be a proportional bar between each pair of
  // versions, drawn to the bill at its longest, showing how many words went
  // out and how many came in. Asked for in these terms on 20 September: "I
  // don't think the bars help, I think they're visual clutter that gets in
  // the way of seeing the amendment itself."
  //
  // That is right, and the reason is worth keeping rather than just the
  // instruction. A bar answers "how much changed" with a shape. The question
  // a reader of this tab actually has is "what changed", and since the
  // comparison began drawing itself on the bill's own paragraphs that
  // question is answered by the document one click away. The bar was a
  // summary standing in front of the thing it summarised.
  //
  // WHAT SURVIVES IT, because the bars were carrying two facts and only one
  // was decoration. The exact word counts are still stated -- "+180 -70 words
  // against As Introduced" in the line below -- because those are the record
  // and they were always the honest half. What is gone is the proportion, the
  // scale sentence that had to explain the denominator, and the six-row
  // ordered list that existed to hang them on.
  //
  // So the picker is the row of buttons it used to fall back to, in every
  // case rather than only when a word count was missing.
  const picker=!vs.length?"":
    `<div class="vpick" role="group" aria-label="Versions of this bill's text">${
        vs.map(vbtn).join("")}</div>`;

  // The step that produced the version being shown, if there is one.
  const step=(ix.steps||[]).find(s=>s.to===i);
  const toggle=step?`<div class="vmode">
    <button class="vtog${mode==="changes"?" sel":""}" data-vmode="${esc(key)}|changes">What changed</button>
    <button class="vtog${mode==="text"?" sel":""}" data-vmode="${esc(key)}|text">Full text</button>
    <span class="vcount">+${step.added} \u2212${step.removed} words against
      ${esc((vs[step.from]||{}).title||"the version before")}</span></div>`
    : `<p class="note">This is the first version the record has, so there is
       nothing before it to compare.</p>`;

  let body="";
  if(step&&mode==="changes"){
    const sf=VTEXT[step.runs_url];
    const vb=vs[i]||{};
    const doc=vb.blocks_url?VTEXT[vb.blocks_url]:undefined;
    // THE PAYLOAD IS AN OBJECT NOW, and an array before this shipped. Both are
    // handled because a reader's browser may hold either: the file changed
    // shape and a cached copy of the old one is still a perfectly good diff.
    const rs=sf&&!Array.isArray(sf)?(sf.runs||null):(Array.isArray(sf)?sf:null);
    const mk=sf&&!Array.isArray(sf)?(sf.marks||null):null;
    // MARKS WHEN BOTH HALVES ARE HERE, the excerpt otherwise. The marks are
    // positions in the blocks file, so without the document they point at
    // nothing -- and a version too old to have one still has its runs.
    const onDoc=mk&&mk.length&&Array.isArray(doc)&&doc.length;
    body=sf===undefined?`<p class="spin">Loading what changed…</p>`
      :onDoc?vmarked(doc,mk,link)
      // Still waiting on the document, but the excerpt is already here: draw
      // it rather than a spinner, because it answers the question and the
      // better view can replace it when it arrives.
      :Array.isArray(rs)?`<div class="vdiff">${rs.map(([op,txt])=>
          op==="~"?`<span class="vskip">${esc(txt)} words unchanged</span>`
          :op==="+"?`<ins>${link(esc(txt))}</ins>`
          :op==="-"?`<del>${link(esc(txt))}</del>`
          :`<span>${link(esc(txt))}</span>`).join("")}</div>`
      :`<p class="note">That comparison could not be loaded.</p>`;
  }else{
    // THE BILL AS THE COURT SET IT, with the Court's own marking of what it
    // adds to and removes from existing law. A New Hampshire bill is an edit
    // to the statute -- added matter in bold italics, removed matter in
    // brackets and struck through -- and the plain text column the site used
    // to read had that flattened out of it. The blocks file keeps it.
    //
    // THE BRACKETS STAY VISIBLE and the struck text is struck as well, which
    // is belt and braces on purpose: they are two encodings of one fact in
    // the source, a reader who cannot see the strike still reads the
    // brackets, and printing the Court's own convention is the honest thing
    // to show for a document this page is quoting rather than paraphrasing.
    const vv=vs[i]||{};
    const u=vv.blocks_url||vv.text_url;
    const got=u?VTEXT[u]:null;
    const isBlocks=Array.isArray(got)&&got.length&&got[0]&&got[0].runs;
    body=got===undefined?`<p class="spin">Loading the text…</p>`
      :isBlocks?`<div class="vdoc" tabindex="0" role="region" aria-label="Bill text">${got.map(bl=>
          `<p class="${vblkClass(bl,(bl.runs||[]).map(r=>r[1]).join(""))}">${(bl.runs||[]).map(
            ([role,t])=>role==="add"?`<ins class="vins">${link(esc(t))}</ins>`
              :role==="cut"?`<del class="vdel">${link(esc(t))}</del>`
              :link(esc(t))).join("")}</p>`).join("")}</div>`
      :typeof got==="string"?`<pre class="vtext">${link(esc(got))}</pre>`
      // An empty array is a blocks file that parsed to nothing, which is a
      // different failure from a fetch that did not arrive and says so.
      :Array.isArray(got)?`<p class="note">The text of this version is on
         file but could not be read into paragraphs.</p>`
      :`<p class="note">That text could not be loaded.</p>`;
  }

  // EACH AMENDMENT BY ITS NUMBER, with what the docket records of it: whether
  // it carried or failed, and whether the committee or a member from the floor
  // moved it (amdBadges). The number is the index's (build_version_links.py,
  // read from the amendment's own text), and the docket's row is found by it;
  // an amendment the index has no number for keeps "Amendment of <day>" and
  // no badge, since which docket line it is would be a guess. An amendment the
  // docket moved and the index holds no text for is listed after them, with
  // its facts and a plain statement that its text is not on file.
  const used=new Set();
  // IN THE ORDER THE DOCKET TOOK THEM UP where it names them (the record's
  // rows are in that order, and a committee's amendment is considered before a
  // floor amendment), the rest after, as the index lists them -- by the day
  // each was filed, which is not that order.
  const at=f=>f?(d.amendments||[]).indexOf(f):1e6;
  const rows=amds.map((a,j)=>{
    const f=a.num?amdFact(d,a.num):null;
    if(f)used.add(f);
    const nid=AMENDMENT_FOUND[a.text_url]||a.num||"";
    return {pos:at(f)+(f?0:j/1e4),html:`<li${nid?` id="amendment-${esc(nid)}"`:""}><button class="link"
      data-vamd="${esc(key)}|${j}">${a.num?esc(amdName(f,a.num)):`Amendment of ${esc(recordDay(a.date))}`}</button>
      ${amdBadges(f)}${f&&amdWhen(f)?`<span class="dim">${amdWhen(f)}</span>`:""}
      <span class="dim">${(a.chars||0).toLocaleString()} characters</span>${
      VTEXT[a.text_url]!==undefined
        ? `<pre class="vtext">${link(esc(String(VTEXT[a.text_url])))}</pre>` : ""}</li>`};})
    .sort((x,y)=>x.pos-y.pos).map(x=>x.html);
  const unfiled=((d&&d.amendments)||[]).filter(f=>f&&f.num&&!used.has(f)
    &&!amds.some(a=>a.num&&amdSameNo(a.num,f.num)));
  const orphan=f=>`<li id="amendment-${esc(f.num)}"><span class="amdn">${esc(amdName(f,f.num))}</span>
      ${amdBadges(f)}${amdWhen(f)?`<span class="dim">${amdWhen(f)}</span>`:""}${
      f.text?`<details class="amdtext"><summary>Read the amendment</summary>
        <pre class="vtext">${link(esc(f.text))}</pre></details>`
       :`<p class="note">Its text is not on file here.</p>`}</li>`;
  const amdblock=(amds.length||unfiled.length)?`<h2 class="sech">The Amendments Themselves</h2>
    <p class="note">Each amendment as the General Court published it; these are
    not versions of the bill. Whether it carried and whether the committee or
    the floor moved it are the docket&rsquo;s words, and are left out where the
    docket does not say.</p>
    <ul class="vamds">${rows.join("")}${unfiled.map(orphan).join("")}</ul>`:"";

  return picker+toggle+body+amdblock;
}

// Fetch whatever the current view needs and redraw when it lands. Everything
// already here is used from the cache; nothing is asked for twice.
function needVersions(b){
  // A BILL REQUEST HAS NO VERSIONS FILE: its Bill Text tab is its own
  // (lsrTextPane), and since every request has one (17 November 2026) a
  // press on it asked /versions/<year>/LSR....json, which no build writes.
  if(b&&b.lsr)return;
  const key=verKey(b);
  // The record is the authority, when it has arrived. On a bill's own page it
  // is inline and this is answered before the first paint; reached from the
  // search list it arrives with openBill, and the repaint that follows calls
  // through here again. Either way no request is made for a file that the
  // record says does not exist.
  const rec=detail[dkey(b.id)];
  if(rec && !hasVersionIndex(rec))return;
  if(VERS[key]===undefined){
    VERS[key]=null;
    fetch(DATA(`versions/${key}.json`))
      .then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status)))
      .then(j=>{VERS[key]=j;repaint();wantVersionBody(b);})
      .catch(e=>{VERS[key]={_error:e.message||String(e)};repaint();});
    return;
  }
  if(VERS[key])wantVersionBody(b);
}

function wantVersionBody(b){
  const key=verKey(b), ix=VERS[key];
  if(!ix||ix._error)return;
  const i=VPICK[key]===undefined?(ix.versions||[]).length-1:VPICK[key];
  const mode=VMODE[key]||VMODE_FIRST;
  const step=(ix.steps||[]).find(s=>s.to===i);
  // THE BLOCKS FILE WHERE THERE IS ONE, and the plain text where there is not.
  // build_bill_versions writes blocks_url BESIDE text_url rather than in place
  // of it, so this is the only line that has to know the difference and a
  // version without one behaves exactly as it always did.
  const v=(ix.versions||[])[i]||{};
  // WHAT CHANGED NEEDS TWO FILES NOW. The step file says WHERE the change is
  // and the version's blocks file is the document those positions are in.
  // Both are asked for together; whichever lands second triggers the repaint
  // that draws them, and if the blocks never arrive the step file's runs
  // still render the excerpt view this always had.
  const need=(step&&mode==="changes")
    ? [step.runs_url, v.blocks_url].filter(Boolean)
    : [v.blocks_url||v.text_url];
  need.forEach(url=>{
    if(!url||VTEXT[url]!==undefined)return;
    VTEXT[url]=undefined;
    const json=url.endsWith(".json");
    fetch(DATA(url.replace(/^\//,"")))
      .then(r=>r.ok?(json?r.json():r.text()):Promise.reject(new Error("HTTP "+r.status)))
      // THE WHOLE OBJECT FOR A STEP FILE, where this used to keep x.runs and
      // discard every other key. A step file carrying marks and no runs would
      // have yielded [] under the old line -- an empty comparison, drawn with
      // no error, on all 2,582 steps. Blocks stay an array because that is
      // what they are; a step is an object because it has more than one part.
      //
      // The alternative -- renaming text_url to point at JSON -- would have
      // sent 3,731 plain texts through r.json() and blanked the Full text
      // view, which is the mode a reader lands on when a version has no step
      // before it. text_url still means what it always meant.
      .then(x=>{VTEXT[url]=json?(x.blocks||x):x;repaint();})
      .catch(()=>{VTEXT[url]=null;repaint();});
  });
  seekAmendment(key);
}

// AN AMENDMENT BY ITS NUMBER, FROM THE ADDRESS (the person, 26 October 2026:
// "the amendment number should link to open it on the bill text tab").
// /bill/2026/hb1560/text#amendment-2026-0422h opens HB 1560-FN's Bill Text
// tab with that amendment open and brought into view, as "Amendment of
// January 30, 2026" opens when it is pressed; Testify's pane links its
// number there (testifyButton). The version index lists a bill's amendments
// by their day and length, not their number, and the number is in each one's
// own text, the first thing in it with that shape: "January 30, 2026
// 2026-0422h 05/08 Amendment to HB 1560-FN". So the texts are read in turn
// until the one whose first number is this one, which alone is opened. On
// the preview of 26 October 2026 that found the amendment of every one of
// the 46 hearings on one that the sitting term's records hold. A number none
// of them carries leaves the tab as it always opens.
const AMENDMENT_HASH=/^amendment-((?:\d{4}-)?\d{3,4}[a-z]{1,2})$/i;
const amendmentHref=(year,id,num)=>`bill/${year}/${String(id).toLowerCase()}/text#amendment-${num}`;
// "2026-0422h"; a committee of conference's "2026-2109-CofC" is its own.
const amendmentOwn=t=>{
  const m=/\b(\d{4}-\d{4})(-?[a-z]*)/i.exec(String(t||"").slice(0,1000));
  return m?(m[1]+m[2]).toLowerCase():"";
};
let AMENDMENT_WANT=null;     // {key, num}: the one the address names, until it is looked for
let AMENDMENT_JUMP=null;     // its text's address once found, until it is in view
const AMENDMENT_FOUND={};    // text address -> the number it was found by
function amendmentAsked(b,said){
  const m=AMENDMENT_HASH.exec(String(said||""));
  AMENDMENT_WANT=m?{key:verKey(b),num:m[1].toLowerCase()}:null;
}
async function seekAmendment(key){
  const w=AMENDMENT_WANT, ix=VERS[key];
  if(!w||w.key!==key||!ix||ix._error)return;
  AMENDMENT_WANT=null;
  // The index names each amendment's number (build_version_links.py), so the
  // one asked for is fetched alone; an index that does not is read in turn.
  const named=(ix.amendments||[]).filter(a=>a.num&&amdSameNo(a.num,w.num));
  for(const a of (named.length?named:(ix.amendments||[]))){
    let t=VTEXT[a.text_url];
    if(typeof t!=="string"){
      try{
        const r=await fetch(DATA(a.text_url.replace(/^\//,"")));
        if(!r.ok)continue;
        t=await r.text();
      }catch(_){continue;}
    }
    const own=amendmentOwn(t);
    if(own&&(own===w.num||own.endsWith("-"+w.num))){
      VTEXT[a.text_url]=t;AMENDMENT_FOUND[a.text_url]=w.num;AMENDMENT_JUMP=a.text_url;
      repaint();return;
    }
  }
}
// Brought into view once, when the version's own text above it has come, so
// that text arriving after cannot push it back down the page; and below the
// tab strip, which a bill's own page holds at the top of the window as it
// scrolls: brought to the top, "Amendment of January 30, 2026" and the
// text's first line were under it (the preview, 26 October 2026).
function jumpToAmendment(){
  if(!AMENDMENT_JUMP)return;
  const li=document.getElementById("amendment-"+AMENDMENT_FOUND[AMENDMENT_JUMP]);
  const pane=li&&li.closest(".pane");
  if(!li||!pane||pane.querySelector(".spin"))return;
  AMENDMENT_JUMP=null;
  const card=li.closest(".card"), strip=card&&card.querySelector(".tabs");
  const held=strip&&getComputedStyle(strip).position==="sticky"?strip.getBoundingClientRect().height:0;
  window.scrollTo(0,Math.max(0,li.getBoundingClientRect().top+window.scrollY-held-16));
}
// The same link followed on the Bill Text tab's own address moves only the
// fragment, and the page is not loaded again: the fragment is read then too.
window.addEventListener("hashchange",()=>{
  if(!window.GR_BILL)return;
  let said="";
  try{said=decodeURIComponent(location.hash.slice(1));}catch(_){return;}
  const gm=/^(\d{4})\/([A-Z]{2,5}\d+)$/i.exec(String(window.GR_BILL));
  if(gm&&VOTE_HASH.test(said)){
    const vr=IDX.find(x=>x.id===gm[2].toUpperCase()&&String(x.year)===gm[1]);
    if(vr){openTab[vr.id]="1";VOTE_JUMP=said;repaint();}
    return;
  }
  const row=gm&&AMENDMENT_HASH.test(said)
    ?IDX.find(x=>x.id===gm[2].toUpperCase()&&String(x.year)===gm[1]):null;
  if(!row)return;
  openTab[row.id]="6";amendmentAsked(row,said);needVersions(row);repaint();
});


// A TAB'S COUNT AS A BADGE (the person's choice A, 14 October 2026). The
// words stay "Votes (5)": the brackets are in the text, hidden from sight and
// read aloud, so a screen reader, a copied label and the report box's tab
// name are what they were, and only the look changes.
const tabN=n=>`<span class="tn"><span class="tnp"> (</span>${n}<span class="tnp">)</span></span>`;

function renderDetail(b,d){
  const rsa=makeRsa(d);
  // Below the tabs, outside every pane, and only in the expanded view. The
  // bill text used to be assembled into a const above this template while
  // its own dependencies were declared below it, which threw the moment a
  // bill was focused -- a refresh on a bill page reporting that its detail
  // would not load when the file had arrived fine. It is a call now, made
  // where it is used, so there is nothing left to order wrongly.
  // NOT SINCE 10 OCTOBER 2026: a bill's own page is its head, its tabs and
  // the tab that is open (option E and the approved prototype, where the
  // summary takes the whole tab), and the text is the Bill Text tab's. Drawn
  // under every tab, the whole text ran on below the Summary and the Votes.
  const btsec="";

  // BILL TEXT SITS SECOND, and the data-t numbers are deliberately NOT
  // renumbered. They are the tab's identity: PAGE_TAB holds one, the pane
  // carries the matching one, and a bookmark or a back button restores by it.
  // Renumbering to match the new order would silently repoint every saved
  // tab -- somebody's link to the Votes tab would open Bill Text. So the
  // order here is the DOM order, which is what a reader and the keyboard both
  // follow, and 6 stays 6.
  // A BILL WITH ONE VERSION STILL HAS A TEXT. This asked only whether there
  // was something to DIFF -- more than one version, or an amendment -- so a
  // bill whose text the archive holds and which was never amended offered no
  // tab at all. Sampled over the built pages: 291 of 291 texted bills in 2012,
  // 292 of 292 in 2020, and 159 of 295 in the CURRENT term, which is where it
  // stops being an archive problem.
  //
  // The text was never lost -- the block below the tabs renders it, and that
  // placement is deliberate for the very long documents. What was missing is
  // the tab a reader looks for, so the test is now "is there a text", with the
  // version count still shown only when there is more than one to count.
  const btHas=(d.nver||0)>1||(d.namd||0)||!!(((d.billtext||{}).body||"").trim())
    ||!!(d.amendments||[]).length;
  const btPane=btHas
    ? `<div class="pane" role="tabpanel" id="pane_${b.id}_6" aria-labelledby="tab_${b.id}_6"
        tabindex="0" data-t="6" hidden>${hasVersionIndex(d)?renderVersions(b,d):billTextSection(b,d,makeRsa(d))}</div>`
    : "";

  // RELATED, ONLY WHERE THERE IS SOMETHING TO SHOW (RELATED_BILLS.md §6):
  // build_site_v2.add_related writes d.related only for a bill with a
  // relation the judged sample let through. data-t 7, after the six.
  // THE TAB IS LABELLED HISTORY (the owner's walk of dry run 8, 8 November
  // 2026); its address stays /related. Each bill is counted once.
  const rel=relatedMerge(Array.isArray(d.related)?d.related:[]);
  // EVERY BILL HAS A HISTORY TAB (the owner's walk of dry run 9, 8 November
  // 2026): with no related rows it says so and lists the laws it would change.
  const relPane=true
    ? `<div class="pane" role="tabpanel" id="pane_${b.id}_7" aria-labelledby="tab_${b.id}_7"
        tabindex="0" data-t="7" hidden>${renderRelated(b,rel,d)}</div>`
    : "";

  // THE STRIP IS THE RECORD'S (components.recordTabs, 16 November 2026), the
  // one a request's card and its own page draw too: [key, word, count], in
  // the DOM's order, a count of none drawing no badge.
  return recordTabs(b.id,[["0","Summary",0]].concat(btHas?[["6","Bill Text",d.nver>1?d.nver:0]]:[],[
    // What the pane draws, not the index row's count. b.nrc is the roll
    // calls that are not procedural; the pane draws d.rollcalls, which adds
    // the docket's voice and division votes. The two disagreed on 2,011 of
    // the current term's 2,234 bills -- mostly bills whose only votes were
    // voice votes, which showed "Votes" with nothing beside it and 3
    // sections beneath. And the voters' vote on an amendment they were
    // sent, once cast.
    ["1","Votes",votesDrawn(d)],
    // VIDEOS (the owner, 19 November 2026). It was Hearings from 8 October,
    // when it listed every sitting as a card; since 10 November it is a
    // committee's Videos tab for one bill, a player and its recordings, and
    // the Senate's hearing reports it carried are the Reports tab's. A sitting
    // with no recording still has its entry under the player. The count is
    // the count of recordings, absent on the terms that have none. data-t
    // stays "2": renumbering would repoint every saved link.
    ["2","Videos",videoCount(d)],
    ["3","Reports",reportCount(d)],
    // NO SPONSORS TAB (the owner, 19 November 2026): the sponsors are the top
    // of the Summary, and the strip fits one line at a desktop's width.
    ["5","Documents",(d.documents||[]).length],
    ["7","History",rel.length]]),"0")+`
    <div class="pane" role="tabpanel" id="pane_${b.id}_0" aria-labelledby="tab_${b.id}_0" tabindex="0" data-t="0">${renderSummary(b,d,rsa)}</div>
    ${/* ONLY WHERE THERE IS SOMETHING TO SHOW. 1,149 of 2,234 bills have a
          second version; a tab on the other 1,085 would say "there is one
          version" and fetch a file that is not there. nver comes from the
          manifest build_bill_versions.py writes. */ btPane}
    <div class="pane" role="tabpanel" id="pane_${b.id}_1" aria-labelledby="tab_${b.id}_1" tabindex="0" data-t="1" hidden>${paneNote("votes")}${renderVotes(b,d)}</div>
    <div class="pane" role="tabpanel" id="pane_${b.id}_2" aria-labelledby="tab_${b.id}_2" tabindex="0" data-t="2" hidden>${paneNote("hearings")}${renderHearings(b,d)}</div>
    <div class="pane" role="tabpanel" id="pane_${b.id}_3" aria-labelledby="tab_${b.id}_3" tabindex="0" data-t="3" hidden>${paneNote("reports")}${renderReports(b,d,rsa)}</div>
    <div class="pane" role="tabpanel" id="pane_${b.id}_5" aria-labelledby="tab_${b.id}_5"
      tabindex="0" data-t="5" hidden>${renderDocuments(b,d)}</div>${relPane}${btsec}`;
}

// THE RELATED TAB'S LIST. The specific first (RELATED_BILLS.md §6): where its
// language went or came from, then the same text filed before or after, then
// this term's bills with the same text. Each row is the sentence, with the
// other bill linked where the sentence names it, and that bill's title and
// status under it. The sentence is related_bills.sentence's, the one the
// bench judged, so the page says nothing the sample did not.
const RELATED_HEADS=["Where Its Language Went","Filed Before and After","This Term\u2019s Bills with the Same Text"];
// One relation's sentence, the other bill linked where it names it, and its
// term beside it where that is not this bill's.
function relatedSaid(b,e){
  const id=String(e.o).split("/")[1]||"";
  const other=String(e.o).slice(0,9)!==String(b.term||"");
  const href=`bill/${e.y}/${id.toLowerCase()}`;
  const name=`<a href="${esc(href)}">${esc(e.n)}</a>${other?` (${esc(String(e.o).slice(0,9)).replace("-","&ndash;")})`:""}`;
  return esc(e.s).replace("{b}",name);
}
// EACH BILL ONCE (the owner's walk of dry run 8, 8 November 2026): a bill
// whose text was filed again and whose amendment carried the same language
// stood in two sections. The row for the same text stays where it is and each
// amendment's fact follows it as a second sentence; with no such row, the
// first row stays and the rest follow it. build_site_v2.related_entries gives
// an amendment's row m (its number), f (the docket's fate), fb and fv (the
// chamber and the vote).
function amendmentSaid(e){
  const house={H:"House",S:"Senate"}[e.fb]||"chamber";
  const vote=e.fv?`, ${e.fv}`:"";
  const how={adopted:`, which the ${house} adopted${vote},`,failed:`, which the ${house} rejected${vote},`,
    withdrawn:", which was withdrawn,"}[e.f]||"";
  return {s:`Amendment ${e.m}${how} carried its language into it.`,f:e.f||""};
}
// WHAT BECAME OF THE AMENDMENT, NOT OF THE BILL IT WENT INTO (the owner's walk
// of dry run 9, 8 November 2026): a rejected amendment to a bill that became law
// read as if the language had. The chip is the amendment's fate, in the cards'
// passing, failing and neutral colours; the other bill's own outcome follows
// only where the amendment was adopted.
const AMD_CHIP={adopted:["Amendment Adopted","s-law"],failed:["Amendment Rejected","s-done"],
  withdrawn:["Amendment Withdrawn","s-study"]};
const amdChip=f=>AMD_CHIP[f]?chip(AMD_CHIP[f][0],`cstat ${AMD_CHIP[f][1]}`):"";
function relatedMerge(rel){
  const at=new Map(),out=[];
  for(const e of rel){
    if(!at.has(e.o)){at.set(e.o,out.length);out.push(Object.assign({},e));continue;}
    const i=at.get(e.o),p=out[i];
    if(e.m){
      // An amendment's row joins the row already standing for the bill.
      (p.more=p.more||[]).push(amendmentSaid(e));
    }else if(p.m){
      // The standing row is an amendment's and this one is not: this leads.
      const q=Object.assign({},e,{more:[amendmentSaid(p)].concat(p.more||[])});
      out[i]=q;
    }
  }
  return out;
}
// THE SAME NUMBER IN OTHER TERMS (the owner, 10 November 2026: "the history
// tab should match prior bills for standard ones like HB1, HB2, HB25"). For a
// number corrections/bill_notes.json gives a standing meaning, the build
// (build_site_v2.add_same_number) writes d.same_number: the same number in each
// other term the note is true of, newest first. Each row links to that term's
// bill, with its title and its outcome chip as the History tab's other rows.
function sameNumber(b,d){
  const rows=(d&&d.same_number)||[];
  if(!rows.length)return "";
  const num=esc(b.n||b.id);
  return `<section class="rl-g sn"><h2 class="sech">${num} in other terms</h2><ul class="rl-list">${
    rows.map(r=>{
      const term=esc(String(r.term||"").replace("-","\u2013"));
      const c=r.c?" "+chip(r.c,`cstat ${chipCls({chip:r.c})}`):"";
      return `<li class="rl-row"><p class="rl-s"><a href="bill/${esc(r.y)}/${esc(String(r.id||b.id).toLowerCase())}">${
        esc(r.n||b.id)} of ${term}</a></p><p class="rl-t">${esc(r.t||"")}${c}</p></li>`;}).join("")}</ul></section>`;
}
function renderRelated(b,relRows,d){
  const rel=relatedMerge(relRows);
  const groups=[[],[],[]];
  for(const e of rel)(groups[e.g]||groups[2]).push(e);
  // The outcome in the colour the bill cards give that word (chipCls).
  const row=e=>{
    // A folded amendment's sentence carries its own fate chip, so the row's
    // chip stays the other bill's status; an amendment's row leads with the
    // amendment's chip and adds the bill's only if one was adopted.
    const said=relatedSaid(b,e)+(e.more||[]).map(m=>" "+esc(m.s)+" "+amdChip(m.f)).join("");
    const bill=e.c?chip(e.c,`cstat ${chipCls({chip:e.c})}`):"";
    let chips=bill;
    if(e.m){
      const adopted=e.f==="adopted"||(e.more||[]).some(m=>m.f==="adopted");
      chips=amdChip(e.f)+(adopted&&bill?" "+bill:"");
    }
    return `<li class="rl-row"><p class="rl-s">${said}</p>`
      +`<p class="rl-t">${esc(e.t)}${chips?" "+chips:""}</p></li>`;
  };
  return sameNumber(b,d)+groups.map((g,i)=>g.length
    ?`<section class="rl-g"><h2 class="sech">${RELATED_HEADS[i]}</h2><ul class="rl-list">${g.map(row).join("")}</ul></section>`:"").join("")
    +(rel.length?"":`<p class="story">No other bill was found sharing most of this bill&rsquo;s language.</p>`)
    +`<p class="src">Found by comparing the text of bills and their amendments. A bill is listed
      only where most of its language is shared, and an amendment only where the docket
      records what became of it; a match can be missed.</p>`
    // The chapters it would change, linked to the laws' pages, where each
    // section's bill history is shown (the owner's walk of dry run 9).
    +(rsaChapters(d||{}).length?rsaLines(Object.assign({},d,{changed:[]})):"");
}
// TAGS:BEGIN
// The bill's own page's History tab ends with its tags as searches, where
// TAGS_PLACE says so (tagHistory); a card opened in a list shows none.
renderRelated=(drawn=>function(b,relRows,d){
  const h=drawn(b,relRows,d);
  return TAGS_PLACE==="history"&&focused===b.id?h+tagHistory(b,d):h;
})(renderRelated);
// TAGS:END

// ======================================================= report a problem ==
//
// A box at the foot of a record's own page. It posts to /api/report
// (functions/api/report.js), the one thing on this site that runs.
//
// OUTSIDE #results, deliberately. Every tab click redraws #results, so a box
// inside it would lose whatever the reader had typed the moment they checked
// another tab to see if the problem was there too.
//
// WHAT IT SENDS is only what the page already knows -- the record, its
// address, the open tab, what kind of thing is wrong (from the list), the
// reader's words, the build the page came from, and how long the box was open
// -- plus an empty field no person fills in. Nothing identifies the reader,
// and the box says there is no way to reply.
//
// IF THE SEND FAILS, the reader keeps their words and gets an email link with
// the same facts filled in, so a broken endpoint costs them a click, not a
// retyping. With no JavaScript there is no box, and the footer's address is
// the whole feature, as it was before.
const REPORT_FIELDS=[["date","A date"],["status","The status"],["sponsor","A sponsor"],
  ["vote","A vote or its count"],["hearing","A hearing, its day or its time"],
  ["committee","A committee"],["text","The bill text or an amendment"],["link","A link"],
  ["chapter","The chapter of law"],["veto","A veto message"],["topic","The topic"],
  ["fiscal","The fiscal note"],["other","Something else"]];
const REPORT_TO="contact@graniterecord.org";
// The tabs the pages render. The Function accepts no other value, so a tab
// renamed here and not there sends "", rather than having the report dropped.
// HEARINGS, AS THE TAB IS NAMED (8 October 2026). The bill's third tab was
// renamed from Videos and this list was not, so a report sent from it named
// no tab at all. The Function still takes "Videos" from a page loaded before
// the rename and stores it as "Hearings" (report.js RENAMED_TABS), and a
// committee's "Sessions", the Meetings tab's name before D19, as "Meetings".
// A COMMITTEE'S VIDEOS TAB, AND A STUDY COMMITTEE'S (the walk of 31 October
// 2026): a tab of its own since the Videos section, and missing here, so a
// report from it named no tab. report.js renames "Videos" only on a bill.
const REPORT_TABS=new Set(["Summary","Bill Text","Votes","Hearings","Reports","Sponsors",
  "Documents","Related","History","Prime sponsored","Co-sponsored","Bills","Meetings","Videos",
  "Elections"]);
let reportBuild=null;       // site/build.json's "finished", fetched once, on first open

function reportBox(kind,ref){
  return `<details class="report" data-rkind="${esc(kind)}" data-rref="${esc(ref)}">
  <summary>${icon("report")}<span>Report<span class="rpw"> a problem</span></span></summary>
  <form class="reportform" novalidate>
    <p class="reportwhat">Tell us what is wrong and we will check it against the official record.
    Nothing here identifies you, which also means we cannot reply: for an answer, write to
    <a href="mailto:${REPORT_TO}">${REPORT_TO}</a>.</p>
    <p><label>What is wrong<br><select name="field"><option value="">Choose one</option>${
      REPORT_FIELDS.map(([v,t])=>`<option value="${v}">${t}</option>`).join("")}</select></label></p>
    <p><label>What does the record say instead?<br>
    <textarea name="note" rows="4" maxlength="1000"></textarea></label></p>
    <p style="position:absolute;left:-9999px" aria-hidden="true"><label>Leave this empty
    <input name="website" tabindex="-1" autocomplete="off"></label></p>
    <p><button type="submit">Send</button> <span class="reportstate" role="status" aria-live="polite"></span></p>
  </form></details>`;
}

// SHARE, BESIDE IT (the person, 9 October 2026: "add a share button
// alongside the report button with the same thing in mind"). The browser's
// own share sheet, with the page's title and address, where the browser has
// one; where it has none, or the sheet fails for any reason but the reader
// closing it, the address is copied and the line beside the button says so.
// Nothing is loaded from anywhere and nothing is counted: no share service,
// no tracking parameter on the address.
function shareBox(){
  return `<button type="button" class="pshare" data-share>${icon("share")}Share</button>`+
    `<span class="sharestate" role="status" aria-live="polite"></span>`;
}

// THE ACTIONS ARE ONE STACK IN THE RECORD'S HEAD (the record head of the
// component plan, C6, and the person's option E: "Actions stacked on the
// right on a desktop", in a row below the rail on a phone): Cite this page,
// Follow, Print (a bill's), Share and Report a problem, in that order, each
// the quiet action button. shell.py writes the row (#pageacts) with Cite in
// it; Follow goes in after Cite (mountFollow), and Print, Share and Report a
// problem after Follow, here; a bill of the sitting term has Testify between
// Follow and Print (mountTestify, 25 October 2026). The row is moved into
// the head each time the head is drawn (placeActions) and out of the way
// before the record is drawn
// again (parkActions), so it is one row a page, whatever is open in it or
// typed into it. A page from an older build, with no row, keeps the old
// arrangement below the record.
function printBox(){
  return `<button type="button" class="pshare pprint" data-print>${icon("print")}Print</button>`;
}
// A static page that writes its own Share (a session day's, a study
// committee's) asks for Report a problem alone (`share` false), into the
// same row, after Share, as a bill's has it.
function mountReport(kind,ref,share=true){
  if(document.getElementById("reportbox"))return;
  const res=$("#results");
  const acts=document.getElementById("pageacts");
  if(!res&&!acts)return;
  const div=document.createElement("div");
  div.id="reportbox";
  div.innerHTML=(kind==="bill"&&acts?printBox():"")+(share?shareBox():"")+reportBox(kind,ref);
  if(acts){div.className="inacts";acts.appendChild(div);}
  else res.after(div);
}
// A BILL OPENED FROM THE SEARCH HAS ITS ROW TOO (the person, 10 October
// 2026: "some bill pages are missing the action buttons like print, report,
// and share entirely"). focusBill draws the bill under its own address
// without loading its page, and the row was mounted only on a page that
// loaded as a bill's (GR_BILL), so every bill reached from the list had no
// Cite, Follow, Print, Share or Report. Its own page's row is fetched -- Cite
// as the build wrote it, and the bill's feed -- and the rest mounted into it
// as on that page; the row goes when the list comes back (dropFocusActions).
let focusActs=null;
function dropFocusActions(){
  if(!focusActs)return;
  focusActs=null;
  const a=document.getElementById("pageacts");
  if(a&&a.dataset.focus)a.remove();
}
// KEPT UNDER THE BILL, NOT ITS NUMBER: its year and number, as the record is
// (dkey). Under the number alone, history taken straight from 2025's HB 703
// to 2020's drew 2020's record under 2025's Cite and Report, since the row
// for "HB703" was already up (the review of 6 November 2026).
function focusActions(id){
  const y=yearOf(id), k=`${y}/${id}`;
  if(window.GR_STANDALONE||PAGE||focusActs===k)return;
  dropFocusActions();
  if(!y||document.getElementById("pageacts")||typeof fetch!=="function"||typeof DOMParser==="undefined")return;
  focusActs=k;
  const path=`bill/${y}/${String(id).toLowerCase()}`;
  fetch(`${BASE}${path}`).then(r=>r.ok?r:fetch(`${BASE}${path}.html`)).then(r=>r.ok?r.text():Promise.reject(r.status)).then(html=>{
    if(focusActs!==k||focused!==id||document.getElementById("pageacts"))return;
    const doc=new DOMParser().parseFromString(html,"text/html");
    const acts=doc.getElementById("pageacts");
    if(!acts)return;
    const feed=doc.querySelector('link[rel="alternate"][type="application/rss+xml"]');
    const row=document.importNode(acts,true);
    row.dataset.focus="1";
    // as the page's own script does on load: the day read, and Copy shown
    row.querySelectorAll(".citeday").forEach(x=>{
      x.textContent=x.classList.contains("citefull")?citeDayFull(new Date()):citeDay(new Date());});
    row.querySelectorAll("[data-citecopy]").forEach(x=>{x.hidden=false;});
    const res=$("#results");
    if(!res)return;
    res.before(row);
    mountFollow(feed?"bill":"",feed?feed.getAttribute("href"):"",`${y}/${id}`);
    mountReport("bill",`${y}/${id}`);
    // Testify too, for a bill of the sitting term, as render() draws it on
    // the bill's own page (the person, 25 October 2026). Which row -- HB 104
    // is a bill of every term -- is mountTestify's to decide, by the record's
    // own term, and nobody else's: this hands it the number alone.
    mountTestify({id,n:id},detail[dkey(id)]);
    placeActions();
  }).catch(()=>{if(focusActs===k)focusActs=null;});
}
// The row, out of the record before the record is drawn again, and into the
// head once it is drawn. The template's hidden <h1> gives way to the head's.
// HIDDEN WHILE THE LIST IS DRAWN (`hide`): a bill's own page that goes back
// to the list for a search has no record on it to cite, print, share or
// report, and the row stood over the first card (the look of 10 October 2026).
function parkActions(hide){
  const a=document.getElementById("pageacts"), r=$("#results");
  if(a&&r&&r.contains(a)){r.before(a);a.classList.remove("inhead");}
  if(a)a.hidden=!!hide;
}
function placeActions(){
  const a=document.getElementById("pageacts");
  const slot=document.querySelector("#results .rhead .racts");
  if(a)a.hidden=false;
  if(a&&slot&&a.parentNode!==slot){slot.appendChild(a);a.classList.add("inhead");}
  if(document.querySelector("#results .rh1")){
    const sr=document.querySelector("main > h1.sr");
    if(sr)sr.hidden=true;
  }
}
// PRINT, on a bill's own page: the print sheet (print.js, GRPrint.open),
// fetched the first time it is asked for, with the record this page holds.
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-print]");
  if(!b)return;
  const id=focused||String(window.GR_BILL||"").split("/").pop().toUpperCase();
  const d=detail[dkey(id)];
  if(!d||d._error)return;
  const row=IDX.find(x=>x.id===id&&(!d.term||x.term===d.term))||{id,n:id,chip:""};
  const go=()=>{try{GRPrint.open(d,row,{});}catch(err){b.disabled=false;}};
  if(typeof GRPrint!=="undefined")return go();
  b.disabled=true;
  const sc=document.createElement("script");
  sc.src="/print.js";
  sc.onload=()=>{b.disabled=false;go();};
  sc.onerror=()=>{b.disabled=false;};
  document.head.appendChild(sc);
});

// The address shared is the one in the bar -- a tab's own address where a
// tab is open -- without a fragment, which only scrolls this reader's page;
// but with #v-<id>, which names the recording chosen on a Videos view.
function shareCopy(b,url){
  const st=b.parentNode&&b.parentNode.querySelector(".sharestate");
  const say=t=>{if(st)st.textContent=t;};
  const shown=()=>say(`Copy this address: ${url}`);
  say("");   // emptied first, so a second press is said again
  if(navigator.clipboard&&navigator.clipboard.writeText)
    return navigator.clipboard.writeText(url).then(()=>say("Link copied"),shown);
  shown();
  return Promise.resolve();
}
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-share]");
  if(!b)return;
  const url=/^#v-/.test(location.hash)?location.href:location.href.split("#")[0];
  if(navigator.share){
    navigator.share({title:document.title,url}).catch(err=>{
      if(!err||err.name!=="AbortError")shareCopy(b,url);});
    return;
  }
  shareCopy(b,url);
});

// FOLLOW, WHERE THERE IS SOMETHING TO FOLLOW. A record's page names its feed
// in its head exactly where the build writes one -- a bill still moving, a
// member with a vote or a bill, a committee not archived (shell.py decides
// all three) -- so the control reads that link and asks nothing else. Email
// is offered beside it only where it works (followMail, below).
const FOLLOWS={bill:"each new action, hearing and vote on this bill",
  lsr:"one email when this request is drafted into a bill, and from then on the bill itself",
  member:"this member's newest votes and the bills they put their name to",
  committee:"each day this committee sits, and what it does with each bill",
  law:"each of this term's bills that would change this chapter, as it is filed, heard, voted on and decided"};
// EMAIL, BESIDE RSS (FOLLOW.md; the person's accounts of 11 October 2026).
// The box is drawn only where it can work: the sign-up answers (the
// deployment has the follow database bound, which production does not until
// go-live) and tonight's /changes/current.json lists this record as
// followable. Asked once, when Follow is first opened, so no page pays for
// it on load. The Turnstile widget's site key is public.
const FOLLOW_SITEKEY="0x4AAAAAAFTdC20uymy0Ut8h";
const FOLLOW_SAID={invalid:"That does not look like an email address.",
  check:"The check that you are a person did not finish. Please try again.",
  waiting:"Checking that you are a person…",
  broken:"The check that you are a person could not run on this page",
  "not-followable":"This can no longer be followed by email.",
  busy:"Too many sign-ups today. Please try again tomorrow.",
  // Not "the feed above still is" (16 October 2026): the feed has sat below the
  // email box since 12 October, and a law has no feed at all.
  unavailable:"Email updates are not working right now. Please try again later."};
// How often, in the manage page's own words (manage.js, "How often"), so the
// confirmation says what the reader chose the way the page that changes it
// later will. preflight holds the two to the same words.
const FOLLOW_OFTEN={daily:"About 8:00 a.m. New Hampshire time, only on days when something is new",
  weekly:"Saturday about 8:00 a.m.: the week ahead, then the week's news"};
function mountFollow(kind,feed,ref){
  const link=feed?null:document.querySelector('link[rel="alternate"][type="application/rss+xml"]');
  const res=$("#results");
  // A LAW HAS NO FEED (11 October 2026): its Follow is email alone, and is
  // drawn only once the email box can work there (followMail).
  if(!kind||!res||document.getElementById("followbox"))return;
  // A REQUEST HAS NONE EITHER (its feed starts with its bill).
  if(kind!=="law"&&kind!=="lsr"&&!(feed||link))return;
  const href=feed||(link&&link.getAttribute("href"))||"";
  const div=document.createElement("div");
  div.id="followbox";
  div.className="followrow";
  div.dataset.fkey=kind&&ref?`${kind}:${ref}`:"";
  // BESIDE "CITE THIS PAGE", in the row shell.py writes above the heading,
  // where there is one (every page built since 24 September): one row of
  // quiet controls rather than two stacked. A page from an older build has no
  // row, and Follow makes its own as it always did.
  const acts=document.getElementById("pageacts");
  if(acts)div.className="followin";
  // THE ADDRESS TO COPY, AND NOTHING THAT OPENS THE FEED (the person,
  // 16 October 2026). "Open the feed" sat beside Copy the address, and on a
  // phone it showed the feed's raw XML, which reads as a broken page. A feed
  // is for a feed reader, which wants its address, so the pane gives the
  // address in its box and a button to copy it; a reader whose browser
  // follows feeds finds this one named in the head of the record's own page.
  // Only there: a bill focused in the search list has its feed from the page
  // focusActions fetched, and the search page's head does not name it.
  // RSS IS DRAWN OPEN, AND FOLDED ONLY ONCE EMAIL ARRIVES (the person,
  // 18 October 2026). Email is the default way to follow, so where the
  // email box is drawn the feed moves under "Follow by RSS instead"
  // (followMail). Until then -- and for good on a deployment that cannot take
  // email, which is production until go-live -- the feed is the pane's only
  // content, and folding it would leave a pane with nothing in it but a
  // disclosure to open.
  if(href)div.dataset.feed=href;
  div.innerHTML=`<details class="follow"><summary>${icon("follow")}Follow</summary>
    <div class="followpane"><div class="followmail" hidden></div>${href?`<div class="followrss">${followRss(kind,href,false)}</div>`:""}
    </div></details>`;
  if(acts){const c=acts.querySelector(".pcite");acts.insertBefore(div,c?c.nextSibling:acts.firstChild);}
  else res.before(div);
}
// The feed's part of the pane: open, or folded under a disclosure of its own
// beneath the email box. Folded, its summary already says "by RSS", so the
// sentence starts at the feed reader rather than saying it twice.
function followRss(kind,href,folded){
  const what=esc(FOLLOWS[kind]||"what is new here");
  const body=`<p>${folded?"In":"<b>By RSS</b>, in"} any feed reader: ${what}.</p>
      <p class="feedurl"><input type="text" readonly aria-label="The feed's address"
        value="${esc(new URL(href,location.origin).href)}">
        <button type="button" class="link" data-copyfeed="1">Copy the address</button></p>`;
  return folded?`<details class="followalt"><summary>Follow by RSS instead</summary>
    <div class="followaltbody">${body}</div></details>`:body;
}
// EMAIL FOLLOWING IS IN BETA UNTIL THE WEBINAR (the person, 26 October
// 2026: "Email following can maybe have a disclosure that email following is
// in beta testing right now until the webinar so folks know that even though
// it's live, things may be changing day by day"). One line in the small
// print, src/pages/words/follow_beta.json's, which every email that follows
// sends says too (site.gen.js's FOLLOW_BETA). It retires on its "until", the
// day after the webinar of 10 November, as the home page's webinar box does:
// data-until, which components.js's behaviour judges by the reader's date.
function followBeta(){
  const b=WORDBOOK.follow_beta;
  return b&&b.note?`<p class="panfine followbeta"${untilAttrs(b.until)}>${esc(b.note)}</p>`:"";
}
function followMailForm(key){
  // ONE PANEL WITH CHOOSING YOUR TOWN (the person's choice A, 14 October
  // 2026): a heading, one sentence, one field and its button, and the
  // promises in the small print under them -- the same words as before.
  // DAILY OR WEEKLY BESIDE THE ADDRESS (the person, 16 October 2026), Daily
  // chosen, just before the button: the manage page's own control, in its
  // words and its markup (manage.js, "How often"), so the sign-up and the
  // page that changes it later ask the same question the same way. Before
  // this a sign-up was always daily. A div, not a p, holds the row: a
  // fieldset is not allowed inside a p, and the parser would close the p
  // before it and leave the button outside the row.
  return `<form class="followform" novalidate>
    <p class="panh">Follow by email</p>
    <p class="pansay">Daily or weekly: ${esc(FOLLOWS[key.split(":")[0]]||"what is new here")}.</p>
    <div class="followaddr"><label><span class="sr">Your email address</span>
      <input type="email" name="email" autocomplete="email" maxlength="254" required
        placeholder="you@example.com"></label>
      <fieldset class="followfreq"><legend class="sr">Send me updates</legend>
        <label><input type="radio" name="frequency" value="daily" checked><span>Daily</span></label>
        <label><input type="radio" name="frequency" value="weekly"><span>Weekly</span></label></fieldset>
      <button type="submit" class="followsend">Email me updates</button></div>
    <p class="panfine">Nothing is sent until you confirm. Every email lets you change what you follow or
      unsubscribe.</p>
    ${followBeta()}
    <p style="position:absolute;left:-9999px" aria-hidden="true"><label>Leave this empty
    <input name="website" tabindex="-1" autocomplete="off"></label></p>
    <div class="followcheck"></div>
    <p class="followstate" role="status" aria-live="polite"></p>
  </form>
  <div class="followdone" hidden></div>`;
}
let turnstileLoad=null;
function turnstileReady(){
  if(window.turnstile)return Promise.resolve(window.turnstile);
  if(!turnstileLoad)turnstileLoad=new Promise((ok,no)=>{
    const sc=document.createElement("script");
    sc.src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    sc.async=true;sc.onload=()=>window.turnstile?ok(window.turnstile):no(new Error("turnstile"));
    sc.onerror=()=>{turnstileLoad=null;no(new Error("turnstile"));};
    document.head.appendChild(sc);
  });
  return turnstileLoad;
}
function followMail(box){
  const key=box.dataset.fkey||"", slot=box.querySelector(".followmail");
  if(!key||!slot||box.dataset.mail)return;
  box.dataset.mail="asked";
  Promise.all([followUp(),fetch("/changes/current.json")])
    .then(([up,cur])=>up&&cur.ok?cur.json():null)
    .then(cur=>{
      if(!cur||!cur.followable||!Object.prototype.hasOwnProperty.call(cur.followable,key))return;
      slot.innerHTML=followMailForm(key);
      slot.hidden=false;
      box.dataset.mail="shown";
      // Email drawn, the feed folds under it (mountFollow says why only now).
      const rss=box.querySelector(".followrss");
      if(rss&&box.dataset.feed)rss.innerHTML=followRss(key.split(":")[0],box.dataset.feed,true);
      // The email box arrives after the pane opened, and lengthens it.
      paneInView(box.querySelector(".followpane"));
      followCheck(slot.querySelector(".followcheck"));
    }).catch(()=>{});
}
// THE CHECK IS WAITED FOR (the person's dry run of 12 October 2026, where
// "interaction-only" hid the widget as it ran and a press of the button
// before it had finished sent no token, which the sign-up can only call a
// failed check). The widget now stays in view, the button waits for its token,
// and a widget that cannot run says so with Turnstile's own error code --
// 110200 is a hostname the widget was not given -- instead of sending a form
// that is bound to be refused.
const FOLLOW_TS=new WeakMap();
function followCheck(w){
  if(!w||FOLLOW_TS.has(w))return;
  const st={token:"",err:"",wait:[]};
  FOLLOW_TS.set(w,st);
  const settle=()=>{const q=st.wait;st.wait=[];q.forEach(f=>f());};
  turnstileReady().then(t=>{
    w.dataset.widget=t.render(w,{sitekey:FOLLOW_SITEKEY,size:"flexible",action:"follow",
      "refresh-expired":"auto",
      callback:tok=>{st.token=tok||"";st.err="";settle();},
      "expired-callback":()=>{st.token="";},
      "error-callback":code=>{st.token="";st.err=String(code||"unknown");settle();}});
  }).catch(()=>{st.err="script";settle();});
}
function followToken(w,ms){
  const st=w&&FOLLOW_TS.get(w);
  if(!st)return Promise.resolve({err:"script"});
  if(st.token||st.err)return Promise.resolve({token:st.token,err:st.err});
  return new Promise(ok=>{
    const done=()=>{clearTimeout(tm);ok({token:st.token,err:st.err||(st.token?"":"timeout")});};
    const tm=setTimeout(()=>{st.wait=st.wait.filter(f=>f!==done);done();},ms);
    st.wait.push(done);
  });
}
function followUsed(w){
  const st=w&&FOLLOW_TS.get(w);
  if(st)st.token="";
  if(window.turnstile&&w&&w.dataset.widget)try{window.turnstile.reset(w.dataset.widget);}catch(_){}
}
// A PANE THAT OPENS BELOW THE FOLD IS BROUGHT INTO VIEW (the webinar's phone
// check, 16 October 2026). Follow's and Cite's panes hang under their buttons,
// and on a phone with the action row near the foot of the screen Follow's
// opened at y=842 of 812: the press seemed to do nothing. The window moves
// only as far as shows the pane, and only when some of it is out of sight;
// the button pressed stays where the reader's finger is whenever the pane
// fits below it.
function paneInView(p){
  if(!p||typeof p.getBoundingClientRect!=="function")return;
  (window.requestAnimationFrame||setTimeout)(()=>{
    const r=p.getBoundingClientRect(), h=window.innerHeight||0;
    if(h&&(r.bottom>h||r.top<0))
      p.scrollIntoView({block:r.height>h?"start":"nearest",behavior:"smooth"});
  });
}
document.addEventListener("toggle",e=>{
  const d=e.target;
  if(d.classList&&d.classList.contains("follow")&&d.open){
    const box=d.closest("#followbox,.followbox");
    if(box)followMail(box);
  }
  if(d.open&&d.classList&&(d.classList.contains("follow")||d.classList.contains("pcite")
      ||d.classList.contains("testify")))
    paneInView(d.querySelector(".followpane,.citebody,.testifypane"));
  // The feed opened under the email box lengthens the pane in the same way.
  if(d.open&&d.classList&&d.classList.contains("followalt"))
    paneInView(d.closest(".followpane"));
},true);
// The line under the button: a word of progress, or a refusal drawn as one.
function followSay(st,words,bad){
  if(!st)return;
  st.textContent=words;
  if(st.classList)st.classList.toggle("followerr",!!(bad&&words));
}
// SENDING… ON THE BUTTON, AND ONE REQUEST AT A TIME (the person, 18 October
// 2026). The button is the thing just pressed, so it is where the press is
// seen to have been taken; and a second press or Enter while the first is
// out would ask for a second confirmation email with a token Turnstile has
// already spent, which the sign-up can only refuse. The form's own flag
// holds the line even where the disabled button would not -- Enter in the
// address field submits on its own.
function followBusy(form,btn,on){
  if(on)form.dataset.busy="1";else delete form.dataset.busy;
  if(on)form.setAttribute("aria-busy","true");else form.removeAttribute("aria-busy");
  if(btn){btn.disabled=on;btn.textContent=on?"Sending…":"Email me updates";}
}
// CHECK YOUR EMAIL, IN PLACE OF THE FORM (the person, 18 October 2026: "once
// you click submit for your email, the display doesn't look like much
// happened if anything because only the text below it changes"). A sign-up
// taken is a different pane: a heading that says what to do, the address
// the link went to -- where a mistyped one is caught, since the answer is
// the same for every address -- what to do with the email, and how often
// the reader chose. It stays until they ask to enter an address again. The
// keyboard is put on the heading, so a screen reader says it at once and
// Tab carries on from there. The form is hidden rather than removed, and
// with it the Turnstile widget, which is neither reset nor drawn again: the
// widget starting over as the pane said "on its way" is what made a sign-up
// that went through look as if it had failed.
function followDone(form,email,freq){
  const done=form.parentNode&&form.parentNode.querySelector(".followdone");
  if(!done)return;
  done.innerHTML=`<h2 class="panh" tabindex="-1">Check your email</h2>
    <p class="pansay">A link to confirm is on its way to <b class="followto">${esc(email)}</b>.</p>
    <ol class="followsteps">
      <li>Open the email from Granite Record and use its link to confirm. Nothing is sent until you do.</li>
      <li>It can take a minute or two to arrive. If it has not come, look in your spam or junk folder.</li>
    </ol>
    <p class="followoften">You chose <b>${freq==="weekly"?"Weekly":"Daily"}</b>
      (${esc((FOLLOW_OFTEN[freq]||FOLLOW_OFTEN.daily).replace(/^About\b/,"about"))}).
      Every email has a link to change it.</p>
    <p class="panfine">Wrong address? <button type="button" class="link" data-followagain="1">Enter it again</button></p>`;
  form.hidden=true;
  done.hidden=false;
  const h=done.querySelector(".panh");
  if(h&&h.focus)h.focus();
  paneInView(form.closest(".followpane"));
}
// Sent through the page's one submit listener, the report box's, below.
async function followSubmit(e,form){
  e.preventDefault();
  if(form.dataset.busy)return;
  const box=form.closest("#followbox,.followbox"), st=form.querySelector(".followstate");
  const btn=form.querySelector(".followsend"), w=form.querySelector(".followcheck");
  const [kind,...rest]=(box&&box.dataset.fkey||"").split(":");
  const email=form.elements.email.value.trim();
  if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)){followSay(st,FOLLOW_SAID.invalid,true);return;}
  followBusy(form,btn,true);
  followSay(st,FOLLOW_SAID.waiting,false);
  const {token:pass,err}=await followToken(w,20000);
  if(!pass){
    followSay(st,err&&err!=="timeout"?`${FOLLOW_SAID.broken} (Turnstile ${err}).`:FOLLOW_SAID.check,true);
    followBusy(form,btn,false);return;
  }
  followSay(st,"Sending…",false);
  // The radio that is checked; daily where none is, which is what the
  // sign-up makes of a request that names none.
  const fq=form.querySelector('input[name="frequency"]:checked');
  const freq=fq&&fq.value==="weekly"?"weekly":"daily";
  let said="", took=false;
  try{
    const r=await fetch("/api/follow/signup",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({email,kind,ref:rest.join(":"),frequency:freq,turnstile:pass,
        website:form.elements.website.value})});
    const j=await r.json().catch(()=>({}));
    took=r.status===202;
    if(!took){
      said=FOLLOW_SAID[j.why]||FOLLOW_SAID.unavailable;
      if(j.why==="check"&&Array.isArray(j.codes)&&j.codes.length)
        said=`${said.replace(/\.$/,"")} (Turnstile ${j.codes.map(String).join(", ")}).`;
    }
  }catch(_){said=FOLLOW_SAID.unavailable;}
  followBusy(form,btn,false);
  // The token went with the request either way and is not sent twice.
  const ts=w&&FOLLOW_TS.get(w);
  if(ts)ts.token="";
  if(took){followSay(st,"",false);followDone(form,email,freq);return;}
  // A REFUSAL KEEPS THE ADDRESS AND ASKS FOR A NEW CHECK (18 October 2026).
  // What was typed stays in the box to send again, and only here is the
  // widget reset: the next press needs a token of its own.
  followSay(st,said,true);
  followUsed(w);
}
// ENTER IT AGAIN: the form back as it was, its address kept to correct, and
// a fresh check for the new request -- the one place outside a refusal that
// the widget is reset, since the last token went with the request taken.
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-followagain]");
  if(!b)return;
  const slot=b.closest(".followmail"), form=slot&&slot.querySelector(".followform");
  const done=slot&&slot.querySelector(".followdone");
  if(!form||!done)return;
  done.hidden=true;
  form.hidden=false;
  followSay(form.querySelector(".followstate"),"",false);
  followUsed(form.querySelector(".followcheck"));
  const input=form.elements.email;
  if(input&&input.focus){input.focus();if(input.select)input.select();}
});

document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-copyfeed]");
  if(!b)return;
  const input=b.parentNode.querySelector("input");
  const done=()=>{b.textContent="Copied";setTimeout(()=>{b.textContent="Copy the address";},2000);};
  const pick=()=>{input.focus();input.select();};
  if(navigator.clipboard&&navigator.clipboard.writeText)
    navigator.clipboard.writeText(input.value).then(done,pick);
  else pick();
});

// THE RECORD'S OWN ADDRESS, WHATEVER TAB IS OPEN (30 October 2026). A tab
// writes its name into the address (tabAddress: /bill/2026/hb1/votes,
// /committee/H05/sessions), and report.js takes a report only from the
// record's own address, so a report sent from any tab but the first was
// dropped while the reader was thanked. The tab goes as the payload's tab.
function reportPath(){
  const p=location.pathname.replace(/\.html$/,""),m=TAB_PATH.exec(p);
  return m&&isTabSlug(m[2].toLowerCase())?m[1]:p.replace(/\/$/,"");
}
function reportFallback(form,payload,why){
  const st=form.querySelector(".reportstate");
  const subject=`Problem on ${location.hostname}${payload.url}`;
  const body=`${payload.note}\n\n--\npage: ${location.origin}${payload.url}\n`+
    `record: ${payload.record}\nwhat: ${payload.field}\ntab: ${payload.tab||"-"}\nbuild: ${payload.build||"-"}\n`;
  st.innerHTML=`That did not send (${esc(why)}). Your words are still in the box. `+
    `<a href="mailto:${REPORT_TO}?subject=${encodeURIComponent(subject)}&amp;body=${encodeURIComponent(body)}">Send it by email instead</a>.`;
}

document.addEventListener("toggle",e=>{
  const box=e.target;
  if(!box.classList||!box.classList.contains("report")||!box.open)return;
  const form=box.querySelector(".reportform");
  if(form&&!form.dataset.opened)form.dataset.opened=String(Date.now());
  if(reportBuild===null){
    reportBuild="";
    fetch("/build.json").then(r=>r.ok?r.json():{}).then(d=>{reportBuild=String((d&&d.finished)||"");})
      .catch(()=>{});
  }
},true);

document.addEventListener("submit",async e=>{
  const ff=e.target.closest&&e.target.closest(".followform");
  if(ff)return followSubmit(e,ff);
  const form=e.target.closest&&e.target.closest(".reportform");
  if(!form)return;
  e.preventDefault();
  const box=form.closest(".report"), st=form.querySelector(".reportstate");
  const btn=form.querySelector("button[type=submit]");
  const note=form.elements.note.value.trim();
  if(!form.elements.field.value){st.textContent="Choose what is wrong from the list.";return;}
  if(note.length<3){st.textContent="Say in a few words what is wrong.";return;}
  const tab=document.querySelector('.tabs .tab[aria-selected="true"]');
  // The label without its count, in any locale's way of writing a number.
  const tabLabel=tab?tab.textContent.trim().replace(/\s*\([\d.,\s']+\)\s*$/,""):"";
  const payload={
    record:`${box.dataset.rkind}:${box.dataset.rref}`,
    url:reportPath(),
    tab:REPORT_TABS.has(tabLabel)?tabLabel:"",
    field:form.elements.field.value,
    note,
    build:reportBuild||"",
    elapsed:Date.now()-(+form.dataset.opened||Date.now()),
    website:form.elements.website.value};
  btn.disabled=true;
  st.textContent="Sending…";
  const ctl=new AbortController();
  const timer=setTimeout(()=>ctl.abort(),6000);
  try{
    const r=await fetch("/api/report",{method:"POST",signal:ctl.signal,
      headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    // 503 and 429 are the Function's two answers for a report it accepted and
    // could not keep (functions/api/report.js) -- storage down, and the day's
    // ceiling reached -- so each gets words a reader can use. Where the zone's
    // rate rule in front of the Function answers 429 as well, the same words
    // are as true of it. Any other failure still offers the email address.
    if(!r.ok)throw new Error(r.status===503?"the site could not save it just now":
      r.status===429?"the site is taking no more reports just now":
      `the server answered ${r.status}`);
    form.elements.note.value="";
    st.textContent="Thank you. It will be checked against the record.";
  }catch(err){
    reportFallback(form,payload,err&&err.name==="AbortError"?"no answer in six seconds":
      (err&&err.message)||"no connection");
  }finally{
    clearTimeout(timer);
    btn.disabled=false;
  }
});

// ===================================================== member and committee ==
//
// Two more things a page can be. A bill's page is this app with one bill open;
// a legislator's and a committee's are the same idea, so the cards, the tabs
// and the timestamps are the ones the bill view already draws rather than a
// second set that drifts from them.
//
// Each is told which record it is by a global the shell page sets, for the
// reason GR_BILL exists: the address already names it, and putting it in the
// hash as well would show it twice.

let PAGE = null;          // {kind:"member"|"committee", data:{...}}
let PAGE_TAB = 0;
// home.json's `upcoming`, once, for the committee page's own calendar.
// null while unasked, [] once asked and empty -- the two are not the same
// thing and the page must not say "nothing is scheduled" before it knows.
let UPCOMING = null;

// Redraw whatever is on screen. The bill search and a record page are two
// renderers, and the controls INSIDE an expanded bill card -- the segment
// picker, the routine-lines toggle, the full-text toggle -- are shared by
// both. Those called render() unconditionally, which on a committee's page
// drew four hundred bill cards over the committee.
// Every redraw after something arrives -- the bill text, a version, a member's
// record -- goes through here. Keeping the keyboard's place through it is the
// renderers' own job now (focusKey and refocus, below), so this only chooses
// which of the two to run.
const repaint=()=>{
  // A session day draws its roll calls with the Votes tab's display (below,
  // drawSessionVotes): a party row pressed there redraws them, never the
  // bill list over the day.
  // The votes page (votesDraw, below) draws its list the same way.
  if(window.GR_VOTES){if(typeof votesDraw==="function")votesDraw();}
  else if(PAGE)renderPage();else if(SESSV)drawSessionVotes();else render();
  jumpToTab();
  jumpToAmendment();
  jumpToVote();
};

// A BILL'S ADDRESS THAT NAMES A TAB OPENS AT IT (the webinar pass of 23
// October 2026). /bill/2025/hb282/hearings drew the Hearings tab, chosen,
// 886px down a phone's page, under the summary: the reader saw the summary
// and nothing of what the link was for. Once, when the record has come, the
// tab strip is brought into view if it starts below the top six tenths of the
// window; a reader already scrolling is never moved again.
let TAB_JUMP=null;
// A vote's card, brought into view once it is drawn (voteLinks): below the tab
// strip a bill's page holds at the top, and marked while it is the one asked for.
let VOTE_JUMP=null;
function jumpToVote(){
  if(!VOTE_JUMP)return;
  const el=document.getElementById(VOTE_JUMP);
  const pane=el&&el.closest(".pane");
  if(!el||!pane||pane.hidden)return;
  VOTE_JUMP=null;
  document.querySelectorAll(".rc.rcsel").forEach(x=>x.classList.remove("rcsel"));
  el.classList.add("rcsel");
  const card=el.closest(".card"), strip=card&&card.querySelector(".tabs");
  const held=strip&&getComputedStyle(strip).position==="sticky"?strip.getBoundingClientRect().height:0;
  window.scrollTo(0,Math.max(0,el.getBoundingClientRect().top+window.scrollY-held-16));
}
function jumpToTab(){
  if(!TAB_JUMP||!detail[dkey(TAB_JUMP)])return;
  const card=[...document.querySelectorAll(".card[data-id]")].find(c=>c.dataset.id===TAB_JUMP);
  const strip=card&&card.querySelector(".tabs");
  if(!strip)return;
  TAB_JUMP=null;
  const top=strip.getBoundingClientRect().top;
  if(top>window.innerHeight*0.6&&strip.scrollIntoView)strip.scrollIntoView({block:"start"});
}

// FOCUS SURVIVES EVERY REDRAW. A redraw replaces the element that held focus
// with a copy, and focus fell to <body>. repaint() used to put it back for
// four kinds of control and only on the redraws that went through it; the
// audit of 2 October 2026 (S1) found the rest: a facet's checkbox, a card's
// header, a filter group's head, a legend row, the Term and Status selects of
// a member's or a committee's page, and every tab opened with Enter, Space or
// a click -- the commonest keyboard action on the site, since each tab is its
// own Tab stop. After each, the next Tab press started again from the top of
// the record. Arrowing between tabs had been held since 12 September.
//
// So the three functions that redraw -- render(), renderPage() and
// renderFacets() -- each take the key of the control that has focus before
// they draw and hand focus to the control with that key after. The key is the
// control's own identity as the markup already carries it: its id; or its tag
// and data attributes (data-seg, data-full, data-pf, data-g, data-f with the
// checkbox's value ...), inside its card where it is in one; or, for a
// control with neither, its tag and classes. And its place among the
// controls that key matches, for the few that share one.
//
// "Show more" is left out on purpose: what a reader wants after pressing it
// is the first of the rows it brought, not the next "Show more" a page of
// rows down. Its own handlers put focus there. The browser does not: the
// redraw replaces the whole list, so its starting point is the top of it.
function focusKey(a){
  if(a===undefined)a=document.activeElement;
  if(!a||a===document.body||!a.tagName||!a.closest)return null;
  // Only what a redraw replaces: the list or the record, and the filters.
  if(!a.closest("#results,#facets"))return null;
  const d=a.dataset||{};
  if(d.more!==undefined||d.vmore!==undefined||d.pmore!==undefined)return null;
  let sel;
  if(a.id)sel="#"+CSS.escape(a.id);
  else{
    const card=a.closest(".card[data-id]");
    const within=card&&card!==a?`.card[data-id="${CSS.escape(card.dataset.id)}"] `:"";
    const tag=a.tagName.toLowerCase();
    const keys=Object.keys(d).sort();
    if(keys.length){
      sel=within+tag+keys.map(k=>`[data-${k.replace(/[A-Z]/g,c=>"-"+c.toLowerCase())}="${
        CSS.escape(d[k])}"]`).join("");
      const v=tag==="input"&&a.getAttribute?a.getAttribute("value"):null;
      if(v!==null)sel+=`[value="${CSS.escape(v)}"]`;
    }else{
      const href=tag==="a"&&a.getAttribute?a.getAttribute("href"):null;
      sel=within+tag+[...(a.classList||[])].map(c=>"."+CSS.escape(c)).join("")
        +(href?`[href="${CSS.escape(href)}"]`:"");
    }
  }
  try{return {sel,i:Math.max(0,[...document.querySelectorAll(sel)].indexOf(a))};}
  catch(_){return null;}
}
// Focus, back on the control `key` names -- but only if the redraw took it
// away. Where focus is on something still in the page (the search box while
// the list narrows, or wherever a handler has just put it) it is left there.
function refocus(key){
  if(!key)return;
  const now=document.activeElement;
  if(now&&now!==document.body&&now.isConnected!==false)return;
  let f=null;
  try{f=document.querySelectorAll(key.sel)[key.i]||null;}catch(_){}
  if(f&&f.focus)f.focus({preventScroll:true});
}

// The term a record page is showing. One control for the whole record rather
// than one per tab: a reader looking at 2023-2024 wants that term's bills AND
// that term's sessions, and choosing the term on one tab then finding the
// other back on the current term is the page disagreeing with itself.
const pageTerm=()=>{
  const ts=(PAGE&&PAGE.terms)||[];
  return PAGE&&PAGE.term&&ts.includes(PAGE.term)?PAGE.term:(ts[0]||"");
};
// "2026" -> "2025-2026". A vote records the year it was cast and not the term,
// and the term is what every other list on the page is keyed by.
const termOfYear=y=>{
  const n=parseInt(y,10);
  if(!n)return "";
  return ((META&&META.terms)||[]).find(t=>{
    const [a,b]=String(t).split("-").map(Number);
    return a&&b&&n>=a&&n<=b;})||"";
};

// THE BYLINE UNDER A CARD'S TITLE: sponsor, committees, subject. The middot
// used to be glued to the front of each item rather than set between them, so
// a bill with no sponsor opened with a separator and nothing before it --
// "· House Transportation · Motor Vehicles". That is 22,913 of the 33,683
// bills in site/index.json (counted, and 22,905 of them have a committee or a
// topic to follow the stray mark; the other 8 have neither and were simply
// blank). It is that many because the archive backfill has not reached the
// older terms: every term before 2013-2014 names a sponsor on fewer than
// twenty of its ~1,700 bills, against 14 of 2,234 missing one in 2025-2026.
// Joining the parts that exist says the same thing and cannot open with
// punctuation.
//
// "No Committee Assignment" on 296 cards is the General Court's own wording
// for a bill it never referred, not an empty value: it is a fact about the
// bill and stays.
// Drawn by components.bill_byline (billByline) since 10 October 2026, which
// joins the parts the same way, the sponsor as the person chip (cardHtml).

/* A BILL REQUEST'S CARD, a bill card (lsrCardHtml, below) drawn from the
   request's row alone: a request has a number, a title, a prime sponsor, the
   body it will be filed in and, once they accept, its co-sponsors -- no
   committee, hearing or vote yet, and its text only once filed -- so its card
   opens onto Summary (its sponsors first where it has co-sponsors, as a bill's
   Summary opens), Bill Text (saying where the text stands until the night
   has read it) and History, and its rail has three stops of its own. */
// A BILL REQUEST CAN BE FOLLOWED BY EMAIL (the person, 22 October 2026):
// until it is drafted, when the follow moves onto its bill (build_feeds,
// BILL REQUESTS). Its Follow is on its own page, after Cite, as a bill's is
// on the bill's (mountFollow, GR_REQUEST): the card carries none (the owner,
// 15 November 2026: "removing the follow button on the unexpanded cards", as
// a bill's card has none).
// WHETHER THE FOLLOW PAGES ANSWER, AND NOTHING MORE (5 November 2026). The
// two that ask -- a law's Follow and a record's email box -- want only the
// status, and read none of the count's two bytes; a response
// whose body is never read stays open in the browser until it is collected,
// so a law page and /bills never went quiet (seen by the deck's screenshots:
// network idle never came). Every ask is this one, and lets the body go.
function followUp(){
  return fetch("/api/follow/count",{cache:"no-store"}).then(r=>{
    if(r.body&&r.body.cancel)Promise.resolve().then(()=>r.body.cancel()).catch(()=>{});
    return r.ok;});
}
// A REQUEST'S SPONSORS AS A BILL'S ARE DRAWN (renderSponsors; the owner, 24
// November 2026: "Yes, take them", of the co-sponsors the General Court's
// results page names): the prime sponsor first, labelled Prime, then each
// co-sponsor in the page's order, each a person chip as the byline draws the
// prime (cardSponsor: the row's label, the party read from it, the member's
// page where they have one; a name that matched nobody as typed, with no
// party), and the chamber build_lsrs matched them in, which renderSponsors
// groups them by. build_request_pages.sponsors_section draws the page's.
function lsrSponsors(b){
  const sp=cardSponsor(b);
  return (sp?[Object.assign({},sp,{chamber:b.sponsor_chamber||"",prime:true})]:[]).concat(
    (b.cosponsors||[]).map(c=>Object.assign(cardSponsor({sponsor_label:c.label||c.name||"",
      sponsor_party:c.party||"",sponsor_slug:c.slug||""})||{},{chamber:c.chamber||""})));
}
// The tabs a request has (the numbers are a bill's own, which a tab's
// identity is): Summary; Bill Text, always (the owner, 17 November 2026: "move
// the text about the bill text into a bill text tab and just list it as 0
// until the text is published"), its count 1 once the night has read the text
// and until then the text "0", which recordTabs draws as "(0)" where the
// number 0 draws no count (build_request_pages.text_count); History, where an
// earlier bill has the same title. No Sponsors tab, as a bill has none since
// 19 November 2026: a request's co-sponsors open its Summary (lsrPane).
function lsrTabs(b){
  const hist=b.history||[];
  return [["0","Summary",0],["6","Bill Text",b.text_on_file?1:"0"]].concat(
    hist.length?[["7","History",hist.length]]:[]);
}
// What the Bill Text tab says while the text is not here, by what the row
// says: build_request_pages.text_note's words, the page's.
function lsrTextNote(b){
  if(b.withdrawn)return "<b>Withdrawn.</b> This request was withdrawn before it was filed as a bill, so it has no text.";
  if(b.filed||b.introduced)return "<b>Filed.</b> Its text is public, and is added here once this site has read it."
    +(b.text_pdf?` <a href="${esc(b.text_pdf)}" target="_blank" rel="noopener">The text at the General Court</a>.`:"");
  return `<b>Not public yet.</b> This request is still being drafted into a bill. Its text will be public when it is filed as a numbered ${
    esc(String(b.year||reqYear()))} bill.`;
}
// A REQUEST'S TEXT ON ITS CARD (the owner, 17 November 2026: "View the text
// that shows the granite record tab once we've imported the text"): what the
// night read off the page or PDF the request list links. The row does not carry it --
// a text is long and the list is not -- so the card fetches it once, from the
// request's own file in the data API (api_records: /api/requests/<year>/
// <number>.json, its "text"), when it draws the tab, and fills the tab when it
// comes. The words and the block are the request page's (build_request_pages.
// text_pane). Until the night has read it, the tab says where the text
// stands (lsrTextNote) and asks for nothing.
const LSRTEXT=new Map();
function lsrTextPane(b){
  if(!b.text_on_file)return `<p>${lsrTextNote(b)}</p>`;
  const num=String(b.address||"").split("/").pop(),got=LSRTEXT.get(num);
  const pdf=b.text_pdf?`<p class="src"><a href="${esc(b.text_pdf)}" target="_blank" rel="noopener">The text at the General Court</a></p>`:"";
  const head=`<p class="btwhat">The text as the General Court publishes it, read by machine: the General Court&rsquo;s copy is the document. Text in [brackets] is being removed from current law; text being added is not marked here.</p>`;
  if(typeof got==="string")return head+(got?`<pre class="vtext" translate="no">${esc(got)}</pre>`
    :`<p class="note">The text could not be loaded here.</p>`)+pdf;
  const m=/^(\d{4})-(\d+)$/.exec(num);
  if(!got&&m&&typeof fetch==="function"){
    // Asked for once (true until it comes); the tab drawn again when it does.
    const fill=t=>{LSRTEXT.set(num,t);const p=document.getElementById(`pane_${b.id}_6`);if(p)p.innerHTML=lsrTextPane(b);};
    LSRTEXT.set(num,true);
    fetch(DATA(`api/requests/${m[1]}/${m[2]}.json`)).then(r=>r.ok?r.json():null)
      .then(j=>fill(String((j&&j.text)||""))).catch(()=>fill(""));
  }
  return head+`<p class="src">Loading the text&hellip;</p>`+pdf;
}
// WHAT A REQUEST IS, ON ITS CARD'S SUMMARY (the owner, 17 November 2026:
// "make it so that opening the LSR pages shows the same summary of what LSRs
// are that the full page does since right now it just shows the link to the
// page and almost doesn't look like the card has expanded"): the request
// page's About Requests, in its words (build_request_pages.explain) -- the
// request's year, and what the number's abbreviation stands for from
// meta.requests's abbr -- with no id, since a list opens many cards.
function lsrAbout(b){
  const year=String(b.year||reqYear()),abbr=(META.requests||{}).abbr||{},
    said=Object.entries(abbr).map(([k,v])=>` ${esc(k)} stands for ${esc(v)}.`).join("");
  // One filed as a bill is told so (explain's `filed`, filed_as).
  if(!b.withdrawn&&(b.introduced||b.filed))return section("About Requests",`<p class="lsrnote"><b>Filed as a bill.</b> This began as a member&rsquo;s request to have a bill drafted: a title and its sponsors, nothing more. It has been filed${
    b.introduced?` as ${esc(String(b.introduced))}`:""}, and its text is public.${said}</p>`);
  return section("About Requests",`<p class="lsrnote"><b>Requests, not bills yet.</b> Each is a member&rsquo;s request to have a bill drafted: a title and its sponsors, nothing more, until it is filed as a numbered ${
    esc(year)} bill. Some are withdrawn first.${said}</p>`);
}
function lsrPane(b,t){
  const cos=b.cosponsors||[],hist=b.history||[];
  if(t==="6")return lsrTextPane(b);
  if(t==="7"){
    return `<p class="src">${hist.length===1?"A bill":"Bills"} of an earlier session with this same title:</p>
      <ul class="lsrhist">${hist.map(h=>`<li><a href="bill/${esc(h.year)}/${esc(String(h.id||"").toLowerCase())}">${
        esc(h.n)} <span class="cyear">(${esc(h.year)})</span></a> ${chip(h.word||h.chip,`cstat ${h.cls||""}`,"m")}</li>`).join("")}</ul>`;
  }
  // WHAT THE BYLINE DOES NOT SAY (the owner, 14 November 2026: "just let the
  // pages speak for themselves"): the chip has the status, the byline the kind,
  // the prime sponsor and the topic; what is left is the co-sponsors and the way
  // on to the request's own page. The co-sponsors as a bill's Summary opens
  // with its sponsors (renderSummary, lsrSponsors), with no id: a list opens
  // many cards.
  // And the bill it was filed as, while it is still a request (the owner, 17
  // November 2026: "Drafted and filed as HB123 sounds fine"). Then what a
  // request is, as its own page's Summary says it (lsrAbout).
  // One filed as a bill shows its sponsors with or without co-sponsors, and how it
  // got here, as its page does (build_request_pages.summary; the owner, 23 December 2026).
  const st=(b.steps||[]).length?journeyList(b,{journey:{steps:b.steps}}).replace('class="jl"','class="jl jl-req"'):"";
  return `${cos.length||(st&&(b.sponsor||b.sponsor_label))?section("Sponsors",renderSponsors(b,{sponsors:lsrSponsors(b)})):""}
    ${st?section("How It Got Here",st):""}
    ${b.introduced&&!b.moved_to?`<p><b>Filed As:</b> ${b.bill_at?`<a href="${esc(b.bill_at)}">${esc(b.introduced)}</a>`:esc(b.introduced)}</p>`:""}
    ${lsrAbout(b)}
    ${b.address?`<p><a href="${esc(b.moved_to||b.address)}">${b.moved_to?"Read the bill":"Open the request’s own page"}</a></p>`:""}`;
}
// WHAT A REQUEST'S CARD OPENS ONTO: the bill card's tab strip and panes, from
// the row alone (a request has no record to fetch). The tab chosen is
// openTab's, as a bill's is.
function lsrBody(b){
  const tabs=lsrTabs(b),want=openTab[b.id]||"0",t=tabs.some(x=>x[0]===want)?want:"0";
  const pane=([k])=>`<div class="pane" role="tabpanel" id="pane_${esc(b.id)}_${k}" aria-labelledby="tab_${esc(b.id)}_${k}" tabindex="0" data-t="${k}"${k===t?"":" hidden"}>${lsrPane(b,k)}</div>`;
  // The bill's strip (components.recordTabs): Summary and Bill Text at least
  // (lsrTabs), so always a choice to make.
  return recordTabs(b.id,tabs,t)+tabs.map(pane).join("");
}
// A REQUEST FILED AS A BILL SAYS BOTH NUMBERS until the bill is introduced (the
// owner, 23 December 2026: "something like LSR 2027-0684 (HB 85) ... until bills
// are introduced on January 6th"), as its own page does (build_request_pages.number_of).
const reqNumber=b=>b.n+(b.introduced&&!b.withdrawn&&!b.moved_to?` (${b.introduced})`:"");
// `cls`: a class beside "card lsr" (a paged list's "unshown").
//
// A REQUEST'S CARD IS A BILL'S (the owner, 13 November 2026: "update LSR
// cards to also function similarly to bill cards with tabs and clicking on
// the block should open the expanded view"): components.billCard, the
// sponsor as the person chip, the head pressed to open it where it stands,
// and the tabs above.
function lsrCardHtml(b,cls){
  // THE TOPIC AS A BILL'S CARD PRINTS IT (the owner, 14 November 2026: "remove
  // the topic from title label"): the name alone, and nothing for the
  // Miscellaneous of a request request_topics could not place -- the Topic
  // filter lists it, and a card does not print the site's own (cardTopic).
  // ONE FILED NAMES ITS BILL'S COMMITTEE WHERE A BILL'S CARD DOES (the owner, 25 December 2026:
  // "labeled in the same format it is on previous year's bills"): sponsor, committee, topic. One
  // not filed has none, and says what kind of measure was asked for in its place.
  const to=(b.committees||[]).filter(Boolean);
  const kind=[to.length?"":b.body_label,cardTopic(b)].filter(Boolean).join(" · ");
  // THE RAIL, AS A BILL'S CARD HAS ONE (the owner, 15 November 2026: "adding
  // the rail on the card"): the row's own three stops (build_lsrs.rail_stops),
  // drawn by the bill's rail component, the request's page drawing the same
  // ones; a day where the record gives one. A row with no stops draws none,
  // never a bill's four.
  const st=b.rail||[];
  const n=reqNumber(b);
  const card=billCard({id:b.id,href:"",n,year:"",word:chipOf(b),cls:chipCls(b),title:b.title,
    byline:billByline(cardSponsor(b),to,kind,"",META.committee_codes),rail:st.length?railHtml(st,false):"",
    open:openCards.has(b.id),body:lsrBody(b),card:"lsr"+(cls?" "+esc(cls):"")});
  // ITS OWN PAGE, or where it went (Alice, 8 November 2026): the address
  // build_lsrs gives it, or the bill's page it became. An anchor inside the
  // number, not a.cnum, which opens a bill in place. The number is plain:
  // what LSR stands for is the request's own page's to say, not a tooltip on
  // the card's link (the owner, 14 November 2026).
  const numHtml=b.address
    ?`<span class="cnum" translate="no"><a href="${esc(b.moved_to||b.address)}">${esc(n)}</a></span>`
    :`<span class="cnum" translate="no">${esc(n)}</span>`;
  return card.replace(`<span class="cnum" translate="no">${esc(n)}</span>`,()=>numHtml);
}

// ONE card, drawn by the search list and by both record pages.
//
// A member's page used to draw its own flatter card with no body, so the same
// bill was two different objects depending on which page you reached it from
// and the detail a reader wanted was a page load away. Sharing the markup is
// also the only way the two stay the same as this card changes.
// The four stops a bill passes, and what happened at each. b.passage is
// "HSGL", one character a stop: p passed, h here now, x stopped here, - never
// reached.
//
// Every state has its own SHAPE as well as its own weight -- filled, ringed,
// crossed, empty -- because this is the site's one piece of ornament and it
// would be a poor one if it depended on telling two greens apart. The stops
// are labelled, so it is read rather than decoded.
//
// Nothing here calls an outcome good or bad. A bill dying is an outcome, not
// a failure, so a stop the bill did not get past is crossed in the same ink
// as one it passed, not in red.
// The four stops a bill passes, in the order IT travelled them. b.passage is
// five characters: the chamber it started in, then one a stop -- p passed,
// h here now, x stopped here, - never reached.
//
// A stop carries a green check where the bill got through and a red cross
// where it stopped, so the state is legible without knowing a key. The glyph
// says it and the colour agrees; neither carries it alone.
//
// AND TWO MARKS OF THE RAIL'S OWN (the person, 8 October 2026, from a
// measured sheet of the marks). A chamber that held the bill for interim
// study is "s", an orange disc with a white "~", where it was the red cross
// of a bill killed: the chamber decided, and the bill is parked, not dead.
// A chamber whose table the bill lies on while the session still sits is
// "t", a yellow disc with two white bars, the pause, where it was the ring
// of a bill moving. And a chamber whose table it died on is the pause too,
// where it was the cross (the person, 8 October 2026: "Show the body it was
// tabled in with the yellow pause, and show the red x mark on the law once it
// died when the session ended"): the Law stop keeps the cross, on the day it
// died. build_site_v2.journey_rail gives a stop these, from the bill's chip
// and the line that laid it on the table it died on, and
// How it got here draws the same two bare (JMARK). Each is a filled disc of
// the check's and the cross's weight with a glyph of its own -- check,
// cross, wave, two bars -- so greyscale, where the four discs are within a
// few points of each other's lightness, still tells them apart, and the
// empty ring of a stop not reached is never one of them. The wave is drawn,
// not typed (WAVE, above journeyList), so it centres in the disc at any
// size; the two bars are the stylesheet's (.stop.s-ontable b::after).
const CHNAME2={H:"House",S:"Senate"};
// THE MARKS, THEIR WORDS AND THEIR CLASSES ARE components.js's (RL_MARK,
// RL_SAY, RL_SAY_DIED, RL_SAID, RL_CLASS) since 10 October 2026, where the
// dated rail is drawn for a session day built ahead as for this page
// (components.rail_html): the pause of a bill that died on the table is
// heard as the tabling it was, "Senate: laid on the table, May 7, 2026", and
// its death at Law, "Law: stopped here, August 19, 2026"; a stop never
// reached is "s-o", and the rail's own two marks are classed by what they
// are. This bare rail reads the same tables.
const railCls=m=>`s-${esc((CMP.own(RL_CLASS,m)&&RL_CLASS[m])||m)}`;
// What the rail's own marks refine in b.passage, which has neither: the
// chip says which (build_site_v2.RAIL_MARK_OF_CHIP).
const RAILCHIP={"Interim Study":["x","s"],"Tabled":["h","t"]};
function rail(b){
  const p=b.passage||"";
  if(!CHNAME2[p[0]])return "";
  const other=p[0]==="H"?"S":"H";
  const own=RAILCHIP[chipOf(b)];
  // Only a chamber's stop: the first two of four, the first of a
  // resolution's two (its second is whether it was adopted).
  const n=p.length===3?1:2;
  const st=p.slice(1).split("").map((m,i)=>own&&i<n&&m===own[0]?own[1]:m);
  // A resolution belongs to one chamber and has two stops: that chamber, and
  // whether it was adopted. Four stops drew it against a Senate it was never
  // going to see and a Law it could never become.
  const stops = st.length===2 ? [CHNAME2[p[0]],"Adopted"]
              : st.length===4 ? [CHNAME2[p[0]],CHNAME2[other],"Governor","Law"]
              : null;
  if(!stops)return "";
  const said=stops.map((name,i)=>`${name}: ${(CMP.own(RL_SAY,st[i])&&RL_SAY[st[i]])||"not known"}`)
    .join("; ");
  return `<span class="rail" role="img" aria-label="${esc(said)}"
    title="${esc(said)}">${stops.map((name,i)=>
      `<span class="stop ${railCls(st[i])}"
        ><b>${(CMP.own(RL_MARK,st[i])&&RL_MARK[st[i]])||""}</b><i>${esc(name)}</i></span>`
    ).join("")}</span>`;
}

// THE RAIL, DATED -- on the bill's own page (the person chose it on 24
// September) and, since 5 October 2026, on every card in a list from the
// start: "One rail, always detailed". Under each stop the day of what
// happened there, and nothing else: "Senate / 22 May". The list card drew
// the bare rail above until then, and opening a card swapped one for the
// other, so the rail changed shape as the card opened; now opening it
// changes nothing about the rail. The bare one is left for a row that carries
// no stops (idxRow's stand-in for a bill the index does not hold).
//
// THE DAY ALONE, NOT THE WORDS (the person, 5 October 2026: "only have
// dates for the actions under each of the items since including the
// explanations like voice vote and such just crowds things up"). Each stop
// carried a word or two under its day as well -- "16–8, amended", "voice
// vote", "signed", "Chapter 160", "Nov 2026" -- and on a card in a list, five
// stops of that was a paragraph under every bill. How each chamber decided is
// told where it always was: How it got here, the history, the Votes tab and
// the voters' card. A stop with no day -- the Law stop, a vote the voters have
// still to take, a stop never reached -- has nothing under its name. The
// sentence a screen reader hears keeps its words, since nothing is drawn
// from it.
//
// Its stops follow the bill's route and come from the record's journey
// (build_site_v2.journey_rail): Introduced first; a resolution of one chamber
// has that chamber; a concurrent resolution two chambers and no governor; a
// CACR goes to the Voters, ringed while it waits for them. The marks are the
// index's passage, and the words are the same lines "How it got here" lists --
// one account in three places.
//
// A CARD IN A LIST HAS NO RECORD YET, so the index row carries the stops
// (b.rail, build_site_v2.index_rail): ["Sp","2025-05-22","16–8, amended"],
// the stop's letter and its mark, its day, and the words its sentence says.
// The bill's own page draws the record's rail, which is the same stops on the
// same days by construction (preflight holds the two equal on every bill) and
// carries what each stop says in full, for the sentence a reader hears.
//
// AND THE CARD KEEPS ITS ROW'S RAIL ONCE OPENED (cardHtml). It drew the
// record's as soon as the record came, and what was drawn stayed the same
// while what a screen reader heard changed under it: "Governor: passed,
// signed" became "Governor: signed, 27 June 2025" (the review of 5 October
// 2026). Opening a card changes nothing about its rail, seen or heard; a row
// with no stops is the one card that still waits for the record's.
//
// A stop not reached has no date. EVERY DATE CARRIES ITS YEAR, month first
// (the person, 8 October 2026: some stops carried the year and some did not,
// on the same bill -- "8 Jan 2025 ... 13 Feb ... 7 Jan 2026"). The year is
// its own span, so where the rail is too narrow for "Jan 8, 2025" on one
// line every stop sets its year on a line of its own alike (app.css, .ry),
// rather than one stop wrapping where its neighbours did not.
// The stops: the record's journey where the bill's record is here, else the
// index row's own ["Sp","2025-05-22","16–8, amended"], which
// components.rail_html reads as they are.
function railStops(b,d){
  const own=((d||{}).journey||{}).rail||[];
  return own.length?own:(b.rail||[]);
}
// THE DATED RAIL IS components.rail_html (railHtml) since 10 October 2026,
// moved there unchanged in what it draws and says, so that a session day
// built ahead in Python draws a bill card's rail as this page does. A row
// with no stops still draws the bare rail above.
function datedRail(b,d){
  const st=railStops(b,d);
  if(!st.length)return rail(b);
  return railHtml(st,chipOf(b)==="Died");
}

// THE CARD IS components.bill_card (billCard) since 10 October 2026 (the
// component plan's step 4 and C5, approved 9 October 2026), the same markup
// a session day built ahead in Python draws. Its head is no longer a button
// holding links: the number and year are the link to the bill's own page --
// which in the bill search opens it here, as the corner arrow did, and on a
// member's or a committee's page goes to it -- the title is the button that
// opens the card in place, and the corner arrow is gone, since the number
// says the same. The chip is the card's short word (components.card_word,
// D18: "Retained", "Passed House", "To the Voters"); the bill's own page
// keeps the full wording. "Carried over" is not drawn: the year beside the
// number says it (the person, 8 October 2026). The sponsor is the person
// chip (D14) and the committees mentions of their pages, the subject beside
// them but never the topic model's "Miscellaneous". `line` is what happened
// to the bill at the meeting or on the day a page lists it under.
// A member-elect's title in the page's language (find.js's findElectName): the
// row carries the English, "Rep.-elect Colin Mitchell (R)" (build_lsrs.elect_title).
const CARD_ELECT_TITLE=/^(Rep|Sen)\.-elect(?= )/;
function cardSponsor(b){
  const who=String(b.sponsor_label||b.sponsor||"").replace(CARD_ELECT_TITLE,(m,h)=>h==="Sen"
    ?tr("elect.title_sen","Sen.-elect"):tr("elect.title_rep","Rep.-elect"));
  if(!who)return null;
  const party=b.sponsor_party||(/\(([A-Z])\b/.exec(who)||[])[1]||"";
  return {display_full:who,party,slug:b.sponsor_slug||""};
}
// The site's own Miscellaneous is the topic model's for an archived bill
// ("granite record") and request_topics' for a request ("title").
const cardTopic=b=>(b.topic==="Miscellaneous"&&(b.topic_by==="granite record"||b.topic_by==="title"))?"":(b.topic||"");
// `cls`: a class beside "card" (a paged list's "unshown").
function cardHtml(b,focus,line,cls){
  const open=openCards.has(b.id);
  const y=b.year||(b.term?String(b.term).slice(0,4):"");
  const d=detail[dkey(b.id)];
  const body=focus||open?(d?renderDetail(b,d):`<p class="spin">Loading…</p>`):"";
  // A BILL'S OWN PAGE IS ITS HEAD AND ITS TABS (the record head, C6): the
  // article stays, since the tabs and their panes are found inside it.
  if(focus)return `<article class="card focus rec" data-id="${esc(b.id)}">${billHead(b,d)}`
    +`<div class="cbody">${body}</div></article>`;
  return billCard({id:b.id,href:`bill/${y}/${String(b.id).toLowerCase()}`,n:b.n,year:y,
    word:cardWord(chipOf(b),b.passage),cls:chipCls(b),title:b.title,
    byline:billByline(b._self?null:cardSponsor(b),b.committees||[b.committee],cardTopic(b),b.term,
      META.committee_codes),
    line:line||"",
    rail:datedRail(b,!(b.rail||[]).length?d:undefined),
    open,body,card:cls||""});
}
// TAGS:BEGIN
// The bill's own page, and only it, ends with its tags as searches (tagFoot).
cardHtml=(drawn=>function(b,focus,line,cls){
  const h=drawn(b,focus,line,cls);
  return focus&&TAGS_PLACE==="foot"?h.replace(/<\/article>$/,end=>tagFoot(b,detail[dkey(b.id)])+end):h;
})(cardHtml);
// TAGS:END

// A BILL'S NUMBER, ITS SUFFIXES MARKED FOR THEIR POPOVERS (C9: "FN in a
// bill's title too"): "HB 1083-FN" says what FN is on a tap or a held hover,
// and FN-A-LOCAL each of its parts. The number itself is the record's.
const SUFFIX_TERM={FN:"FN",A:"A",L:"LOCAL",LOCAL:"LOCAL"};
const billNumberTerms=n=>esc(n).replace(/-(FN|A|LOCAL|L)(?=-|$)/g,
  (_m,k)=>"-"+termMark(SUFFIX_TERM[k],k));
// "2025-2026" as a term is written in words: "2025–2026".
// components.js's termWords, under the name this file has always used;
// a declaration, so the term menu can ask for it before this line is reached.
function termDash(t){ return termWords(t||""); }
// A STAGE IS NOT WHERE A DEAD BILL STANDS (the audit of 25 October 2026, S4).
// HB 520 of 2017 showed "Died" over "Status: In committee": once its session
// has ended the chip says Died (build_site_v2.chip_word), and the record keeps
// the stage it stood at, which the build leaves where the record does not
// settle how it ended (ended_with_the_term). The page says that stage as the
// end it was -- in the words the build gives the same end on the bills beside
// it -- and changes nothing in the record. build_bill_pages.static_record
// says it the same way to a reader without scripts.
function statusShown(b){
  const s=String((b&&b.status)||"");
  return chipOf(b)==="Died"&&/^(in committee|committee report filed)$/i.test(s)
    ?"Died when the session ended":s;
}
// THE BILL'S HEAD (option E and the record head, C6): the trail -- Bills,
// the term, the kind of measure -- the number with its year and the full
// chip, the title as its one line, up to six facts (the prime sponsor as the
// person chip, the committees, the subject but never the topic model's
// "Miscellaneous", the chapter of law and when it took effect, and the
// status where it says more than the chip), the rail centred, and the
// actions. What the ON THE RECORD box carried is here, in How It Got Here,
// or under the analysis (the person, 8 October 2026: "Remove the ON THE
// RECORD box").
function billHead(b,d){
  const y=b.year||(b.term?String(b.term).slice(0,4):"");
  const tm=b.term||(d&&d.term)||"";
  const prime=((d&&d.sponsors)||[]).find(x=>x.prime);
  const sp=prime||cardSponsor(b);
  const cmtes=(b.committees||[b.committee]).filter(Boolean);
  const law=((((d||{}).journey||{}).rail)||[]).find(x=>x.stop==="Law"&&x.mark==="p"&&x.date);
  const topic=cardTopic(b)||(d&&!(d.subject==="Miscellaneous"&&d.subject_source==="granite record")
    ?(d.subject||""):"");
  const status=statusShown(b);
  const facts=[];
  if(sp)facts.push(["Prime Sponsor",pchip(Object.assign({},sp,{prime:false,role:""}))]);
  if(cmtes.length)facts.push([cmtes.length>1?"Committees":"Committee",
    cmtes.map(c=>cmteLink(c,tm,META.committee_codes)).join(" &middot; ")]);
  if(topic)facts.push(["Subject",esc(topic)]);
  if(d&&d.chapter)facts.push(["Chapter Law",`Chapter ${esc(d.chapter)}, Laws of ${esc(d.year||y)}`,
    law?`Effective ${esc(dateWords(law.date))}`:""]);
  else if(status&&status.toLowerCase()!==chipOf(b).toLowerCase())facts.push(["Status",esc(status)]);
  // THE TRAIL ENDS ON THIS BILL, AND ITS TERM IS THE SEARCH OPENED ON THAT
  // TERM (the person, 10 October 2026): "Bills > 2025-2026 Term > HB 396-FN",
  // where the term led to the term's directory index -- a page most readers
  // will not use -- and the trail ended on the kind of measure.
  const head=recordHead({trail:[["Bills",`${BASE}bills`],[`${termDash(tm)} Term`,
      tm?`${BASE}bills?term=${encodeURIComponent(tm)}`:""],[b.n||b.id,""]],
    title:billNumberTerms(b.n),year:y,chip:chip(chipOf(b),`cstat ${chipCls(b)}`,"m"),
    line:`<span translate="no">${esc(b.title)}</span>`,
    facts,rail:datedRail(b,d),actions:"",kind:"bill"});
  // "BACK TO SEARCH RESULTS" ABOVE THE TRAIL (backIsSearch and lastSearch,
  // above), where a list is behind the bill; the trail's Bills is the tab's
  // last search, or the search, as a plain link.
  const last=lastSearch(),to=last||`${BASE}bills`;
  const back=showBack()?`<p class="rback"><a href="${esc(to)}" data-back="1">`
    +`<span aria-hidden="true">&lsaquo; </span>Back to search results</a></p>`:"";
  return back+head.replace(`<li><a href="${esc(BASE)}bills">`,`<li><a href="${esc(to)}">`);
}

// TAGS:BEGIN
/* A BILL'S TAGS ON ITS OWN PAGE, AS SEARCHES (the owner, 17 November 2026,
   in place of design 5.1 and 5.2: "I don't want tags to be distracting to the
   layout as additional visual clutter and more of a helpful search tool, so
   maybe they could be listed at the bottom of a page or in a certain section
   tab like history"). No card and no list shows a tag, and the head has no
   row of them. On the bill's own page, each tag is a link to the bill search
   on All Terms with that tag ticked -- the history is the point -- under
   "Related searches", by the registry's name, its definition on the hover,
   in the registry's order. Where is the owner's choice, and TAGS_PLACE says
   it: "foot", a short list at the foot of the page, below the tabs and
   under every one; or "history", a section at the end of the History tab,
   with the bills that share this one's language. Nothing where the bill has
   no tag. */
let TAGS_PLACE="foot";
function tagLinks(b,d){
  const ids=tagIdsOf(b);
  const list=(ids.length?ids:((d&&d.tags)||[]).map(t=>t&&t.id)).map(tagOf).filter(Boolean);
  return list.map(t=>`<li><a href="${esc(BASE)}bills?term=all&amp;tag=${encodeURIComponent(t.id)}" `
    +`title="${esc(t.definition)}">${esc(t.name)}</a></li>`).join("");
}
function tagFoot(b,d){
  const li=tagLinks(b,d);
  return li?`<section class="tagfoot" aria-label="Related searches"><h2 class="tagfh">Related searches</h2>`
    +`<ul class="taglinks">${li}</ul></section>`:"";
}
function tagHistory(b,d){
  const li=tagLinks(b,d);
  return li?`<section class="rl-g tagsec"><h2 class="sech">Related Searches</h2><ul class="taglinks">${li}</ul></section>`:"";
}
// TAGS:END
// The tabs inside an expanded card are set after its HTML is in the document,
// because every tab's pane is written and only one is shown. Both renderers
// have to do it, so neither owns it.
// Which analyses the reader has opened out. Keyed on the bill, so opening
// one and then touching any other control does not shut it again.
const anOpen=new Set();

// THE WHOLE CARD OPENS IT (the person, 10 October 2026: "If you click
// anywhere on a bill card except another link like the title, the sponsor
// chip, or the committee, it should open the bill card"). A press on a list
// card's head that is on none of its own controls -- the number, a chip, a
// committee, a term, the rail's marks -- and is not the end of selecting
// text, is a press on its title: the title button that opens and shuts it,
// which stays the keyboard's way to do the same.
// ONLY A CONTROL INSIDE THE HEAD stops it (the owner's walk of dry run 8,
// 8 November 2026). On a member's or a committee's page the cards sit in a
// tab panel with tabindex="0", and the test for a control looked past the
// head to it, so every press there but the title's did nothing.
function cardBackground(e){
  const h=e.target.closest&&e.target.closest(".card:not(.focus) .chead");
  if(!h||e.button>0)return null;
  const ctl=e.target.closest("a,button,input,select,textarea,label,summary,details,[data-term],[tabindex]");
  if(ctl&&h.contains(ctl))return null;
  const s=window.getSelection&&window.getSelection();
  if(s&&String(s).length)return null;
  return h.querySelector(":scope > button.ctitle");
}

// A box is clamped unless the reader opened it, and gets a button only if it
// actually overflows -- which is a measurement, not a guess: the same 300
// characters are three lines on a desktop and eight on a phone.
// The clamp is 9 lines in app.css (.anbox.clamped); AN_SPARE is how far past it
// a text may run and still be shown whole rather than behind a button.
const AN_SPARE=3;
function clampAnalysis(){
  document.querySelectorAll(".card").forEach(card=>{
    const id=card.dataset.id;
    // EVERY .anbox ON THE CARD, not the first one. querySelector returned the
    // bill note, so on the two bills that have a note AND an analysis the
    // analysis was never clamped and never got a button: HB 2 of 2025 put
    // 13,340px of it -- twenty screens at 1440, thirty-six on a phone -- in
    // front of the table, the story and the docket. The open state is keyed
    // per box for the same reason; one key for the card would have opened
    // both or neither.
    card.querySelectorAll(".anbox").forEach((box,i)=>{
      const text=box.querySelector(".antext");
      if(!text)return;
      const key=id+"#"+i;
      const open=anOpen.has(key);
      box.classList.toggle("clamped",!open);
      let over=text.scrollHeight>text.clientHeight+2;
      // NOT FOR A FEW LINES (14 October 2026, the person's ask): a button
      // that hides two lines costs the reader a click to save them a glance,
      // and many analyses ended just past the clamp. So the box opens in full
      // when no more than AN_SPARE lines are past it.
      if(over&&!open){
        const lh=typeof getComputedStyle==="function"?parseFloat(getComputedStyle(text).lineHeight)||0:0;
        if(lh&&text.scrollHeight-text.clientHeight<=AN_SPARE*lh+2){
          box.classList.remove("clamped");
          over=false;
        }
      }
      let btn=box.querySelector(".anmore");
      if(over||open){
        if(!btn){
          btn=document.createElement("button");
          btn.className="anmore";
          btn.type="button";
          box.insertBefore(btn,box.querySelector(".src"));
        }
        btn.textContent=open?"Show less":"Show more";
        btn.setAttribute("aria-expanded",String(open));
        btn.dataset.an=key;
      }else if(btn){
        btn.remove();
      }
    });
  });
}

function syncCards(ids){
  ids.forEach(id=>{
    const c=document.querySelector(`.card[data-id="${id}"]`);
    let t=openTab[id]||"0";
    if(!c||!detail[dkey(id)])return;
    // A TAB THE BILL DOES NOT DRAW OPENS ITS SUMMARY: a saved /sponsors (the
    // Sponsors tab is the Summary's top since 19 November 2026), or /text on
    // a bill with no text, left every pane hidden under the strip.
    if(!c.querySelector(`.pane[data-t="${t}"]`)){t="0";openTab[id]="0";}
    c.querySelectorAll(".tab").forEach(x=>x.setAttribute("aria-selected",x.dataset.t===t));
    c.querySelectorAll(".pane").forEach(p=>p.hidden=p.dataset.t!==t);
  });
  // After the panes are shown, because a clamped box inside a hidden pane
  // measures zero and would never get its button.
  clampAnalysis();
  // A tab clicked on the strip moves the picker beside it, which is the same
  // state told twice: this runs on the cards whose selection just changed.
  showSelectedTab($("#results"));
}

// A record page names a bill by number, term and title and nothing else. The
// card wants its status, its sponsor and its committees, so the index row is
// looked up rather than reconstructed -- and the TERM is part of the lookup,
// because a bill number names one bill in each biennium.
function idxRow(b){
  const id=String(b.id||b.bill||"").toUpperCase();
  const t=b.term||"";
  return IDX.find(x=>x.id===id&&(!t||x.term===t))
      || (b.year?IDX.find(x=>x.id===id&&String(x.year)===String(b.year)):null)
      || {id,n:b.n||id,title:b.title||"",year:b.year||"",term:t,
          status:b.status||"",kind:b.kind||"",chip:b.chip||"",sponsor:"",committees:[]};
}

// The bills of one tab, as cards, with the outcome filter above them. "Bill
// status", not "Status": on a legislator's page a bare "Status: Died" sits
// under the member's own name and facts, and the word is a bill's.
// THE SEARCH'S CATEGORIES (the person, 8 October 2026, "Same categories"):
// In Progress, Passed, Tabled, Interim Study, Died, Withdrawn and Vetoed, in
// that order, only those a bill of this tab is in, and each option in its
// chip's colours as the sidebar paints it, the select itself too once one
// is chosen. It offered each chip's word -- Became Law, Adopted by the
// House, In committee, Re-referred to committee, each a choice of its own,
// in another order than the search's. A category chosen on one tab stays on
// offer on another with no bill in it (PAGE.status is the page's, not the
// tab's), so the empty list reads as its doing and it can be put back to
// Any where it was chosen; the cards keep their own words.
// THE NOTE UNDER IT SAYS HOW MANY OF THE TAB'S BILLS IT LISTS: `note` is
// given the bills listed and the tab's whole count, and says "24 of 137
// bills referred to this committee", as the search's count says "31 of 2,243
// bills" once something narrows it (billsOf). It was given the bills listed
// alone and said "24 bills referred to this committee in 2025-2026" under
// Passed beside a tab reading "Bills (137)", and "0 bills co-sponsored in
// 2025-2026" under a Withdrawn kept from the Prime sponsored tab beside
// "Co-sponsored (37)" (the review of 8 October 2026): a count of the member's
// or the committee's record that was not true of it.
// EACH CATEGORY WITH ITS COUNT (23 October 2026): "Passed (24)", the tab's
// bills in it, as the search's sidebar gives each its number and the Votes
// tab's select each vote its count; a category chosen elsewhere reads "(0)",
// which says why the list is empty. Any carries none, as the Votes tab's.
// `paged`: the list twenty at a time (PAGED_SHOWN), on a committee's page.
function billPane(rows,note,paged){
  rows=rows.slice().sort((a,b)=>billCmp(a.id,b.id));
  const n=Object.create(null);
  rows.forEach(b=>{const c=statusCat(b);if(c)n[c]=(n[c]||0)+1;});
  const cats=catsOffered(new Set(Object.keys(n)),new Set(PAGE.status?[PAGE.status]:[]));
  const shown=rows.filter(b=>!PAGE.status||statusCat(b)===PAGE.status);
  const on=CATCLASS[PAGE.status]||"";
  const cap=paged?pagedCap("bshow"):shown.length;
  return `<div class="bfilt"><label>Bill status
      <select data-pf="status" aria-controls="pbills"${on?` class="${on}"`:""}><option value="">Any</option>
      ${cats.map(x=>`<option value="${esc(x)}" class="${CATCLASS[x]||""}"${
        x===PAGE.status?" selected":""}>${esc(x)} (${(n[x]||0).toLocaleString()})</option>`).join("")}</select></label></div>
    <p class="src">${note(shown.length,rows.length)}</p>
    <div class="cards" id="pbills">${shown.map((b,i)=>{const out=i>=cap?"unshown":"";
      return b.lsr?lsrCardHtml(b,out):cardHtml(b,false,b._line,out);}).join("")}</div>${
      paged?pagedMore("bshow","pbills",Math.min(cap,shown.length),shown.length):""}`;
}

/* A COMMITTEE'S LONG LISTS, TWENTY AT A TIME (the person, 23 October 2026).
   House Executive Departments and Administration's page was 94,689px tall
   at 375px wide: a full card for each of the 164 bills referred to it in
   2025-2026, the term it opens on, about 560px a card on a phone. Its
   Meetings tab, 46 days folded, was 17,712px. Each now shows the first
   twenty, in the order it already had -- the bills by number, as the search
   lists them; the days newest or oldest first, as the reader chose -- and a
   button under the list brings the next twenty.

   EVERY ONE IS STILL IN THE PAGE, AND ON PAPER. The rest carry .unshown,
   which app.css hides on a screen and nowhere else, so a committee's page
   printed is every bill and every day, as it was; the button and its count
   are left off the sheet. Without script the page is static_record's, which
   lists every bill of the newest term.

   THE KEYBOARD GOES TO THE FIRST ONE IT BROUGHT: the redraw replaces the
   button, and focus on nothing sent the next Tab to the top of the page (the
   Votes tab's Show more, the review of 2 October 2026). A card's first stop
   is its number; a day's, its summary. The button names the list it adds to
   (aria-controls) and carries how many are shown (data-from), which is where
   that first one is.

   A DAY THE ADDRESS NAMES IS ALWAYS SHOWN: the Calendar leads to
   committee/<code>.html#day-<date>, and the list stretches as far
   as that day, on arrival and when the address changes after
   (renderCommitteeSessions, showDay). The status select, the order and the
   term each start the list again at twenty. */
const PAGED_SHOWN=20;
const pagedCap=k=>Math.max(PAGED_SHOWN,(PAGE&&+PAGE[k])||0);
// The button under a paged list: `key` is PAGE's count of it, `box` the id of
// the list, `shown` how many are, `of` how many it has.
function pagedMore(key,box,shown,of){
  const left=of-shown;
  if(left<=0)return "";
  return `<button type="button" class="discl pgmore" data-pmore="${esc(key)}" data-from="${shown}"
    aria-controls="${esc(box)}">Show ${Math.min(PAGED_SHOWN,left).toLocaleString()} more &mdash;
    ${left.toLocaleString()} of ${of.toLocaleString()} not yet shown</button>`;
}
// "137 bills", or "24 of 137 bills" where fewer than all are listed.
const billsOf=(n,of)=>`${n===of?"":`${n.toLocaleString()} of `}${
  of.toLocaleString()} bill${of===1?"":"s"}`;

// The term, above the tabs, because it governs all of them.
function termControl(){
  const ts=(PAGE&&PAGE.terms)||[],t=pageTerm();
  if(ts.length<2)return "";
  return `<div class="bfilt pterm"><label>Term
    <select data-pf="term">${ts.map(x=>
      `<option value="${esc(x)}"${x===t?" selected":""}>${esc(termLabel(x))}</option>`
    ).join("")}</select></label></div>`;
}

/* ONE TAB STRIP, AND ON A PHONE IT SCROLLS (16 September).

   Seven sections -- Summary, Bill Text, Votes, Videos, Reports, Sponsors,
   Documents -- wrapped onto three rows at 360px: 120 pixels of chrome above a
   record somebody had already chosen. A phone-only picker was tried first and
   taken out the same day: the person's steer is that the site should be one
   set of styles rather than several systems stitched together, and a second
   control for the same seven sections is exactly that. So the strip stays the
   strip everywhere and the stylesheet lets it scroll below 720px.

   What that costs is that the last tabs sit off the edge, which is why the
   selected one is scrolled into view here -- after a render and after a click,
   so the strip always shows where you are, with the next tab half in frame to
   say there is more. */
function showSelectedTab(scope){
  (scope||document).querySelectorAll(".tabs").forEach(strip=>{
    if(strip.scrollWidth<=strip.clientWidth+2)return;
    const on=strip.querySelector('.tab[aria-selected="true"]');
    if(!on)return;
    const want=on.offsetLeft-(strip.clientWidth-on.offsetWidth)/2;
    strip.scrollTo({left:Math.max(0,want),behavior:"auto"});
  });
}
// THE TAB THE KEYBOARD IS ON IS IN VIEW. Tabbing along a strip that scrolls
// sideways left the focused tab off its edge: at 360px "Documents (6)" on
// HB 2 of 2025 stood at 322 to 413 in a strip ending at 331, its ring out of
// sight (the review of 2 October 2026). The strip is scrolled the least that
// shows the whole tab and its ring, 8px clear of either edge.
document.addEventListener("focusin",e=>{
  const t=e.target&&e.target.closest&&e.target.closest(".tabs .tab");
  const strip=t&&t.parentElement;
  if(!strip||strip.scrollWidth<=strip.clientWidth+2)return;
  const a=t.getBoundingClientRect(),b=strip.getBoundingClientRect(),pad=8;
  if(a.left<b.left+pad)strip.scrollLeft-=b.left+pad-a.left;
  else if(a.right>b.right-pad)strip.scrollLeft+=a.right-(b.right-pad);
});

// One strip per member or committee page, so the ids are fixed: ptab_<i> for a
// tab and ppane for the panel it controls, which pagePane() writes.
function tabStrip(tabs){
  return `<div class="tabs" role="tablist">${tabs.map((t,i)=>
    `<button class="tab" role="tab" id="ptab_${i}" aria-controls="ppane" data-pt="${i}" aria-selected="${
      i===PAGE_TAB}">${esc(t[0])}${t[1]?tabN(t[1].toLocaleString()):""}</button>`
  ).join("")}</div>`;
}
function pagePane(html){
  return `<div class="pane" role="tabpanel" id="ppane" aria-labelledby="ptab_${PAGE_TAB}" tabindex="0">${html}</div>`;
}

// ONE CHIP FOR A PERSON is components.js's pchip, which every page loads.
const mchip=pchip;

// ---------------------------------------------------------------- member ---
// ONE PERSON, TWO CHAMBERS. A member who moves between the House and the
// Senate is given a new number there, and until 13 September a page showed the
// votes cast under one of them: Sen. Cindy Rosenwald's carried 1,399 of her
// 4,218. The build joins the numbers now (member_links.py says on what
// evidence), and this line says which years are which, so a House vote on a
// senator's page reads as her record rather than as a mistake. Years with a
// recorded roll call, not years in office: that record begins in 1999.
const CHAMBER_SHORT={H:"House",S:"Senate"};
function serviceLine(m){
  const s=m.service||[];
  if(s.length<2)return "";
  // A chamber and its years are one phrase: at 360px "Senate" ended one line
  // and "2019–2026" began the next.
  return `<p class="pserv"><b>Votes on record</b> ${s.map(c=>
    `<span class="svc">${esc(CHAMBER_SHORT[c.chamber]||c.chamber)} ${(c.spans||[]).map(([a,b])=>
      a===b?esc(String(a)):`${esc(String(a))}&ndash;${esc(String(b))}`).join(", ")}</span>`)
    .join(" &middot; ")}</p>`;
}

/* ATTENDANCE, AS THE PERSON DEFINED IT (23-24 September). Two figures, kept
   apart: the days the member's chamber held at least one roll call while they
   held the seat, attended where they voted on any of that day's roll calls;
   and the roll calls held while they sat, against those they voted on.
   build_site_v2.member_attendance counts both per term from the ballots, which
   list every seated member, so an arrival at a special election starts at
   their first roll call and a departure stops at their last.

   A FIGURE ON THIS PAGE AND NOWHERE ELSE: not a column in any list, not a
   rank, and not a colour -- ninety per cent is drawn exactly as a hundred is.
   Presiding is counted as present, as the Votes tab already says it is ("not
   a missed vote"), and so is a declared conflict of interest, a member in the
   room standing aside from one question; each is named where it happened.
   What is missed is not split into excused and not excused: the person chose
   (24 September) that an absence is an absence here, and the Votes tab keeps
   the two labels on each roll call. No note about part days: the person
   asked for none. */
const pctOf=(a,b)=>{
  // Never a rounded 100 beside an absence, nor a rounded 0 beside a vote.
  if(!b||!a)return 0;
  if(a>=b)return 100;
  return Math.max(1,Math.min(99,Math.round(100*a/b)));
};
// "a, b and c", "a or b".
const joinList=(xs,and)=>xs.length>1?`${xs.slice(0,-1).join(", ")} ${and} ${xs[xs.length-1]}`
  :(xs[0]||"");
// `more`: what a caller adds at the end of the block (termGlance's note on
// how bills are counted).
function attendanceBlock(att,t,more){
  const terms=Object.keys(att||{}).sort();
  if(!terms.length)return "";
  const num=n=>Number(n||0).toLocaleString();
  const span=x=>esc(String(x)).replace("-","&ndash;");
  const sum=k=>terms.reduce((s,x)=>s+(Number(att[x][k])||0),0);
  const took=r=>(r.voted||0)+(r.presided||0)+(r.conflict||0);
  // `what` is "in 2025&ndash;2026" under a label that already says days or
  // roll calls, and the noun itself on the line that totals every term.
  const days=(r,what)=>`attended ${num(r.attended)} of ${num(r.days)} ${what} (${
    pctOf(r.attended,r.days)}%)`;
  const calls=(r,what)=>`${joinList([`voted on ${num(r.voted)}`,
      ...(r.presided?[`presided over ${num(r.presided)}`]:[]),
      ...(r.conflict?[`declared a conflict of interest on ${num(r.conflict)}`]:[])],"and")
    } of ${num(r.roll_calls)} ${what} (${pctOf(took(r),r.roll_calls)}%)`;
  const out=[];
  const r=att[t];
  if(r){
    out.push(`<p><b>Days</b> ${days(r,`in ${span(t)}`)} &middot; absent ${
      num(r.days-r.attended)}</p>`);
    out.push(`<p><b>Roll calls</b> ${calls(r,`in ${span(t)}`)} &middot; missed ${
      num((r.roll_calls||0)-took(r))}</p>`);
  }else if(t){
    // A term the member sponsored in and has no ballot for. Before 1999 that
    // is every term, because the record of roll calls starts there.
    out.push(`<p><b>Attendance</b> no roll call is on record for them in ${span(t)}${
      parseInt(t,10)<1999?"; the record of roll calls begins in 1999":""}.</p>`);
  }
  if(terms.length>1){
    const tot={days:sum("days"),attended:sum("attended"),roll_calls:sum("roll_calls"),
               voted:sum("voted"),presided:sum("presided"),conflict:sum("conflict")};
    out.push(`<p><b>All ${terms.length} terms</b> ${days(tot,"days")} &middot; ${
      calls(tot,"roll calls")}</p>`);
  }
  const chs=new Set(terms.flatMap(x=>String(att[x].chambers||"").split("")).filter(Boolean));
  const where=chs.size===1?(chs.has("S")?"the Senate":"the House"):"their chamber";
  const acts=joinList(["voted on",...(sum("presided")?["presided over"]:[]),
    ...(sum("conflict")?["declared a conflict of interest on"]:[])],"or");
  out.push(`<p class="pattnote">A day counts when ${where} held at least one roll
    call while they held the seat, and is attended if they ${acts} any roll call
    that day. Voice votes record no names, so they are not counted.</p>`);
  return `<div class="patt">${out.join("")}${more||""}</div>`;
}

/* "2013 to 2026", from the first and last roll call the member appears in.
   The record's own answer to when somebody served, and the only one it can
   give: the roster carries no dates. One year where both ends fall in it,
   because "2026 to 2026" reads as a fault rather than as a fact. */
function servedYears(m){
  const s=m.served||{};
  const a=String(s.first||"").slice(-4), b=String(s.last||"").slice(-4);
  if(!/^\d{4}$/.test(a)||!/^\d{4}$/.test(b))return "";
  return a===b?a:`${a} to ${b}`;
}

/* THE TITLE IN FULL AT THE TOP OF THE PAGE (the person, 9 October 2026:
   "Member pages should list their title along with their name at the top
   like Senator Sharon Carson or Representative James Spillane"). The
   heading spells out the honorific every list on the site abbreviates --
   "Rep." is Representative and "Sen." Senator, the roster's own title for
   each -- and keeps the party and seat after the name, the one place the
   page gives them. A member who has left is "Former Representative ...":
   the word still joins the honorific. The office a member holds is the line
   under it. build_legislator_pages.head_name writes the page's heading for a
   reader without JavaScript the same way; the page's title, its link card
   and every list keep the short form. */
const HONORIFIC_FULL={"Rep.":"Representative","Sen.":"Senator"};
const fullTitle=who=>String(who||"").replace(/^(Former )?(Rep\.|Sen\.)(-elect)? /,
  (_,f,h,e)=>`${f||""}${HONORIFIC_FULL[h]}${e||""} `);


const memberBills=(m,prime)=>(m.sponsored||[])
  .filter(b=>!!b.prime===prime)
  .filter(b=>!pageTerm()||b.term===pageTerm())
  .map(idxRow);

// NEXT SESSION'S REQUESTS ON A MEMBER'S PAGE (Alice, 7 November 2026): until
// the bills are introduced in January, a member's requests are that term's
// "bills", as build_lsrs matched them (sponsor_slug, one sitting member of the
// name). AND THE ONES THEY CO-SPONSOR (24 November 2026): a request names its
// co-sponsors where the General Court's results page does, so the co-sponsored
// tab lists those naming this member's page among them, as it lists a
// member's co-sponsored bills; until then it said none could be co-sponsored.
const isReqTerm=t=>!!(META.requests&&t&&t===META.requests.term);
const termLabel=t=>isReqTerm(t)?(META.requests.label||`${reqYear()} Bill Requests`):termDash(t);
const memberRequests=(m,prime=true)=>IDX.filter(b=>b.lsr&&isReqTerm(b.term)&&m.slug&&(prime
  ?b.sponsor_slug===m.slug:(b.cosponsors||[]).some(c=>c.slug===m.slug)));
// THE NOTE ABOVE A LIST OF REQUESTS, Alice's two sentences (8 November 2026), one for the bill
// search and a member's tab. "Not bills yet" is said only of a list none of which is filed: from
// December 2026 it stood over requests whose cards read Filed (26 December 2026).
const requestsNote=rows=>rows.some(b=>b.filed&&!b.withdrawn)
  ?tr("bills.requests_note_filed","<b>Requests become bills as they are filed.</b> Each one, called an LSR (Legislative Service Request), is a member&rsquo;s request to have a bill drafted: a title and its sponsors, nothing more, until it is filed as a numbered {year} bill. Some are withdrawn first.",{year:esc(reqYear())})
  :tr("bills.requests_note","<b>Requests, not bills yet.</b> Each one, called an LSR (Legislative Service Request), is a member&rsquo;s request to have a bill drafted: a title and its sponsors, nothing more, until it is filed as a numbered {year} bill. Some are withdrawn first.",{year:esc(reqYear())});
function renderMemberRequests(m,prime){
  // Not "none" before the list has come: the page is drawn before
  // idx/<year>-requests.json is fetched (ensureTerm), and again after.
  if(!LOADED.has(META.requests.term))return `<p class="src">Loading the bill requests&hellip;</p>`;
  const rows=memberRequests(m,prime);
  if(!rows.length)return `<p class="src">${prime?`No bill requests for ${esc(reqYear())}.`
    :tr("req.none_cosponsored","No bill requests co-sponsored for {year}.",{year:esc(reqYear())})}</p>`;
  const left=rows.filter(b=>b.withdrawn).length;
  // The bill search's own note, and then how many are this member's.
  return `<p class="src lsrnote">${requestsNote(rows)}
    ${prime?`${rows.length.toLocaleString()} filed for ${esc(reqYear())}`
    :tr("req.n_cosponsored","{n} co-sponsored for {year}",{n:rows.length.toLocaleString(),year:esc(reqYear())})}${
    left?`, ${left.toLocaleString()} of them withdrawn`:""}.</p>
    <div class="cards" id="pbills">${rows.map(b=>lsrCardHtml(b,"")).join("")}</div>`;
}

// AND IN THE TERM THEY ARE FOR (the owner, 22 December 2026: "LSRs should
// still display on member pages ... at least until the filed version is
// available and it can be transferred over to the corresponding bill number";
// "my page shows blank for 2027 filed bills even though I have 10 pending
// LSRs"). From the night a member's first 2027 bill was filed their page
// opened on 2027-2028, which listed bills alone: "No bills prime sponsored",
// with ten requests waiting under another choice of the Term control. That
// term's tabs now list the requests still standing under its bills. A request
// gives way to its bill when the bill is on this member's own list, and not
// before, so none is listed twice and none is on neither; a withdrawn one is
// on the requests' own term alone.
const reqHome=t=>!!(META.requests&&META.requests.year&&t&&t===termOfYear(META.requests.year));
const hasRequests=m=>{const R=META.requests||{};
  return !!(m&&m.slug&&((R.by_slug||{})[m.slug]||(R.co_by_slug||{})[m.slug]));};
function pendingRequests(m,prime){
  if(!reqHome(pageTerm()))return [];
  const have=new Set((m.sponsored||[]).filter(b=>b.term===pageTerm()).map(b=>String(b.id||b.bill||"").replace(/\s+/g,"")));
  return memberRequests(m,prime).filter(b=>!b.withdrawn
    &&!(b.introduced&&have.has(String(b.introduced).replace(/\s+/g,""))));
}
// The requests' own list is a file of its own, asked for only where the
// member has any and the term is theirs.
const ensurePageTerm=()=>Promise.all([ensureTerm(PAGE.term),
  PAGE.kind==="member"&&reqHome(PAGE.term)&&hasRequests(PAGE.data)?ensureTerm(META.requests.term):null]);
function pendingBlock(m,prime){
  if(!reqHome(pageTerm())||!hasRequests(m))return "";
  if(!LOADED.has(META.requests.term))return `<p class="src">Loading the bill requests&hellip;</p>`;
  const rows=pendingRequests(m,prime);
  if(!rows.length)return "";
  const n=rows.length.toLocaleString();
  return `<h3 class="lsrhead">${n} bill request${rows.length===1?"":"s"} ${prime?"":"co-sponsored, "}not yet ${rows.length===1?"a bill":"bills"}</h3>
    <p class="src lsrnote">Each is listed here until it has a bill number, and then as that bill.</p>
    <div class="cards">${rows.map(b=>lsrCardHtml(b,"")).join("")}</div>`;
}

function renderMemberBills(m, prime){
  if(isReqTerm(pageTerm()))return renderMemberRequests(m,prime);
  const waiting=pendingBlock(m,prime);
  // A member's own bills name no prime sponsor on their cards: it is the
  // member whose page this is, as the approved prototype draws them (10
  // October 2026). A co-sponsored bill's card names its prime sponsor.
  const rows=memberBills(m,prime).map(b=>prime?Object.assign({},b,{_self:true}):b);
  const t=pageTerm();
  if(!rows.length)return `<p class="src">No bills ${prime?"prime sponsored"
    :"co-sponsored"} in the ${esc(termDash(t))} term${waiting?" yet":""}.</p>${waiting}`;
  return billPane(rows,(n,of)=>`${billsOf(n,of)}${
    prime?" prime sponsored":" co-sponsored"} in ${esc(termDash(t))}. Sponsoring a bill is
    putting a name to it, which is not the same as voting for it and is not
    counted as one here.`)+waiting;
}

// THE TERM A VOTE BELONGS TO IS THE ONE IT WAS CAST IN. This read the
// bill's FILING year, which about three votes in every hundred do not have
// -- a call of the roll or a rules suspension is recorded against no bill --
// and a row with no year passed every term's filter. So a procedural vote
// taken in August 2026 was listed among the same member's 2023-2024 votes,
// and counted in that term's total. The roll call's own year is the first
// field of its key. Checked across 55,522 votes: no vote's roll call year
// and bill year fall in different terms, so nothing else moves.
//
// A row with neither is still shown rather than silently dropped.
const voteYear=x=>x.y||String(x.k||"").split("-")[0];
// The chamber a vote was cast in and its day, as a sitting's address names
// them: the key is "2026-H-302" and the date "8/19/2026".
const voteChamber=x=>String(x.k||"").split("-")[1]||"";
const voteIso=x=>{
  const m=/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(String(x.d||""));
  return m?`${m[3]}-${m[1].padStart(2,"0")}-${m[2].padStart(2,"0")}`:"";};
// The term shown, or every term where the reader has asked for them all
// (PAGE.vall; "?term=all" in the address, as /bills names it).
const memberVotes=m=>(m.votes||[]).filter(x=>{
  const y=voteYear(x);
  return PAGE.vall||!pageTerm()||!y||termOfYear(y)===pageTerm();});

// THE VOTES TAB'S SEARCH IS THE BILL SEARCH (the person, 7 November 2026: "a
// bill number or words, with the bill search's own matching"). This tab had a
// matcher of its own, a substring test over the title and the question, which
// found "housing" in a title and missed what /bills lists for it: the
// synonyms, the bills whose analysis or text say it, a bill number's exact
// form. Now a vote is asked of billNumbers, queryGroups, readShort and
// matchesGroups -- the functions /bills, the header and /search ask -- over
// the bill the vote was on, with the bills' text (sidx) fetched by the same
// loader. A vote on no bill is asked about the words the Journal gives it.
const voteNorm=s=>String(s||"").toLowerCase().replace(/-/g," ");
let VG_KEY=null,VG=[];
function voteGroups(q,rows){
  const key=[q,rows.length,TEXTGEN].join("\u0001");
  if(key!==VG_KEY){VG_KEY=key;VG=readShort(queryGroups(q),rows);}
  return VG;
}
// The row a vote is matched as: the bill's index row where this page holds
// it, else what the vote itself says. Null where there is nothing to ask.
function voteSubject(r){
  if(r.b&&r.b.hayT)return r.b;
  const t=r.x.y?termOfYear(r.x.y):termOfYear(voteYear(r.x));
  const title=r.b?r.b.title:[r.rc&&r.rc.w,r.rc&&r.rc.q,r.x.q].filter(Boolean).join(" ");
  const id=String(r.x.b||"").toUpperCase();
  return {id,n:id,title,term:t,hayT:voteNorm([id,id,title].join(" ")),hayC:""};
}
// The address keeps the search: "?q=housing&topic=Health&term=all", beside
// whatever else it carries, so a link reproduces what is on the screen.
function voteAddress(){
  if(!PAGE||PAGE.kind!=="member")return;
  try{
    const u=new URLSearchParams(location.search);
    const set=(k,v)=>{if(v)u.set(k,v);else u.delete(k);};
    set("q",String(PAGE.vq||"").trim());
    set("topic",PAGE.vtopic||"");
    set("term",PAGE.vall?"all":"");
    const qs=u.toString();
    // Only where it changes: a term chosen on a page whose address names
    // nothing of this must not rewrite the address (a recording's hash).
    if(qs!==location.search.replace(/^\?/,""))
      history.replaceState(history.state,"",location.pathname+(qs?"?"+qs:"")+location.hash);
  }catch(_){}
}
function voteAddressRead(){
  const u=new URLSearchParams(location.search);
  PAGE.vq=u.get("q")||"";
  PAGE.vtopic=u.get("topic")||"";
  PAGE.vall=u.get("term")==="all";
}

// WHAT THE VOTE DECIDED, not only how they voted. This tab listed 1,081 rows
// of "HB2026 / Veto Override / Yea" on one member's page: the record's own
// abbreviations and no outcome. The answers are in one shared file, fetched
// the first time this tab is drawn -- the same 1,504 roll calls describe all 406
// members, so a copy inside each member's own file would add over a hundred
// megabytes to the site for facts that are identical in every copy.
//
// The bill's TITLE is not in that file: this page already has the term's bill
// index loaded, because the sponsored tabs are drawn from it, so the title is
// looked up there rather than shipped twice.
let RCX=null, RCX_ERR="";
function needRollcalls(){
  if(RCX)return;
  RCX={};                     // claimed, so a redraw does not fetch it twice
  fetch(DATA("rollcalls_index.json"))
    .then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status)))
    .then(j=>{RCX=j;if(window.GR_VOTES)votesDraw();else renderPage();})
    .catch(e=>{RCX_ERR=e.message||String(e);if(window.GR_VOTES)votesDraw();else renderPage();});
}

// THE PREVAILING SIDE (the person, 23 October 2026: "I'd rather categorize
// votes by whether or not the member voted on the prevailing side of the
// motion since I don't want to label either party as taking a position on a
// bill"). This tab marked each vote "with" or "against" the member's party --
// the side most of that party's members took -- which read as a party's
// position on the bill. The prevailing side is the journals' own term (a
// member who "voted with the prevailing side" may move to reconsider), and it
// is decided by the clerk's recorded outcome, never by the larger number: a
// yes on a motion that carried, or a no on one that failed, so a veto
// override that drew more yeas than nays and missed two thirds counts its
// noes as prevailing. A member absent, excused or presiding took no side, and
// a roll call whose record and ballots disagree (rc.oc) is marked neither way.
function prevailed(x,rc){
  const mine=String(x.v||"");
  if(!rc||rc.oc||(mine!=="Yea"&&mine!=="Nay"))return null;
  return (mine==="Yea")===!!rc.p;
}

// A BILL'S RECORD, FETCHED ONCE, for a page that draws one of its roll calls
// with the Votes tab's own ring: a session day (drawSessionVotes) and a
// member's Votes tab (voteRing). The record is inside the bill's page, or
// beside it for the few too large to inline (gr-data). {key: record|null}.
// `then` is told which record came, so a session day redraws that bill's
// rings and not all forty (drawSessionVotes).
const BILL_RECS={};
function billRecord(key,then){
  if(CMP.own(BILL_RECS,key))return;
  BILL_RECS[key]=null;
  const [yr,id]=key.split("/");
  const url=DATA(`bill/${yr}/${String(id).toLowerCase()}`);
  const got=d=>{BILL_RECS[key]=d;then(key);};
  fetch(url).then(r=>r.ok?r:fetch(url+".html")).then(r=>r.ok?r.text():Promise.reject(new Error("HTTP "+r.status)))
    .then(html=>{
      const doc=new DOMParser().parseFromString(html,"text/html");
      const node=doc.getElementById("gr-data");
      if(node)return got(JSON.parse(node.textContent));
      const ptr=doc.querySelector('meta[name="gr-data"]');
      if(!ptr)return;
      return fetch(DATA(ptr.getAttribute("content").replace(/^\//,"")))
        .then(r=>r.ok?r.json():null).then(d=>{if(d)got(d);});
    }).catch(()=>{});
}

// A TERM'S ROLL CALLS ON NO BILL, FETCHED ONCE: nobill/<term>.json, the cards
// build_site_v2 makes for them with a bill's own code (write_nobill_cards),
// kept in BILL_RECS under "nobill/<term>" beside the bills' records, in the
// same shape ({rollcalls: [card, ...]}).
function nobillRecord(key,then){
  if(CMP.own(BILL_RECS,key))return;
  BILL_RECS[key]=null;
  fetch(DATA(`${key}.json`)).then(r=>r.ok?r.json():null)
    .then(d=>{if(d){BILL_RECS[key]=d;then(key);}}).catch(()=>{});
}

// HOW EVERYONE VOTED, under a member's vote (option A, 23 October 2026: "so
// that someone could view how other members voted on those bills"). Folded,
// one a row; opened, it is the bill page's own ring and party rows (donut),
// which list the members when pressed, drawn from the card the shared index
// names (rc.c): in the bill's record, or for a roll call on no bill in its
// term's nobill/ file (rc.ct). ONE DISPLAY (the person, 23 October 2026:
// "The two displays should not be structured differently from each other"):
// every vote here is a roll call, so every one has its card. Only while the
// card is on its way, or where an older build gave none, is it the ring of
// the counts alone (simpleDonut).
function voteRing(r,i){
  const x=r.x, rc=r.rc;
  if(!rc||rc.y==null||rc.n==null)return "";
  const key=x.k, open=!!(PAGE.vopen&&PAGE.vopen[key]);
  const nb=!x.b&&rc.c!=null&&rc.ct?String(rc.ct):"";
  const bkey=x.b&&x.y?`${x.y}/${String(x.b).toUpperCase()}`:nb?`nobill/${nb}`:"";
  let body="";
  if(open){
    const d=bkey&&rc.c!=null?BILL_RECS[bkey]:null, card=d&&(d.rollcalls||[])[rc.c];
    if(bkey&&rc.c!=null&&!CMP.own(BILL_RECS,bkey))(nb?nobillRecord:billRecord)(bkey,renderPage);
    body=card&&(card.members||[]).length
      ? donut(nb?`NB-${nb}`:String(x.b).toUpperCase(),rc.c,card)
      : simpleDonut({yeas:rc.y,nays:rc.n,passed:!!rc.p,threshold_needed:rc.nd||null},"mv",i);
    if(x.b&&x.y)body+=`<p class="src"><a href="bill/${esc(String(x.y))}/${
      esc(String(x.b).toLowerCase())}/votes">Every vote on ${esc((r.b&&r.b.n)||x.b)}, on its Votes tab</a></p>`;
  }
  return `<tr class="vring"><td colspan="4"><details data-vring="${esc(key)}"${open?" open":""}>
    <summary data-vring-s="${esc(key)}">How everyone voted</summary>${open?`<div class="vringbody">${body}</div>`:""}
    </details></td></tr>`;
}

// How many are drawn before the reader asks for more. The old table stopped
// dead at 600 with a line saying so and no way to see the 481 after it.
const VOTES_SHOWN=200;

// THE VOTES PAGE'S ADDRESS for a member's votes or a bill's (votesAddr, below,
// reads it back): the member's page name, the search as typed, the term.
function votesLinkFor(slug,q,term){
  const u=new URLSearchParams();
  if(slug)u.set("member",slug);
  if(q)u.set("q",q);
  if(term)u.set("term",term);
  const s=u.toString();
  return "votes"+(s?"?"+s:"");
}
function renderMemberVotes(m){
  if(isReqTerm(pageTerm())&&!PAGE.vall)return `<p class="src">No votes: a request is not voted on until
    it is a bill.</p>`;
  const v=memberVotes(m);
  const t=pageTerm();
  if(!v.length)return `<p class="src">No recorded roll call votes in the
    ${esc(termDash(t))} term. Voice and division votes leave no record of individual
    members, so a member can have taken part in many votes and appear in none
    of them.</p>`;
  needRollcalls();

  // Which chamber these were cast in, for a member who has sat in both. A
  // term is one chamber's almost always; where it holds both -- a member who
  // moved in the middle of one -- each row says which.
  const chOf=x=>String(x.k||"").split("-")[1];
  const chs=[...new Set(v.map(chOf))].filter(c=>CHAMBER_SHORT[c]).sort();
  const castIn=(m.service||[]).length>1&&chs.length
    ?` cast in the ${chs.map(c=>CHAMBER_SHORT[c]).join(" and the ")}`:"";

  // Resolved once per row: what the roll call decided, the bill's title from
  // the index this page already holds, and the side the member was on.
  const all=v.map(x=>{
    const rc=(RCX||{})[x.k]||null;
    return {x, rc, side:prevailed(x,rc),
            ch:castIn&&chs.length>1?chOf(x):"",
            b:(x.b&&x.y)?idxRow({id:x.b,year:x.y,term:termOfYear(x.y)}):null};
  });

  // The filters: the member's vote, the side it was on, the bill's topic (the
  // bill search's own list) and words or a bill number (voteSubject, above).
  const q=(PAGE.vfilter||"").toLowerCase(), sd=PAGE.vside||"", tp=PAGE.vtopic||"";
  const find=String(PAGE.vq||"").trim();
  const scope=[...new Set(all.map(r=>r.x.y?termOfYear(r.x.y):termOfYear(voteYear(r.x))).filter(Boolean))];
  // Each term's bills, and for a search in words their text, are fetched the
  // first time they are wanted; the page is drawn again as they arrive.
  const unread=scope.filter(x=>published(x)&&!LOADED.has(x));
  if(unread.length){
    const key=unread.join(",");
    if(PAGE.vasked!==key){PAGE.vasked=key;
      Promise.all(unread.map(ensureTerm)).then(renderPage,renderPage);}
  }
  const ids=find?billNumbers(find):null;
  let gs=null;
  if(find&&!ids){
    gs=voteGroups(find,IDX.filter(b=>scope.includes(b.term)));
    wantText(scope,renderPage);
  }
  const reading=!!find&&!ids&&(unread.length||textState(scope)==="loading");
  const hit=r=>{
    if(!find)return true;
    if(ids)return !!r.x.b&&ids.includes(String(r.x.b).toUpperCase());
    return matchesGroups(voteSubject(r),gs);};
  const rows=all.filter(r=>(!q||String(r.x.v||"").toLowerCase()===q)
    &&(!sd||(r.side!==null&&(sd==="won")===r.side))
    &&(!tp||(r.b&&r.b.topic===tp))&&hit(r));
  const topics={};
  all.forEach(r=>{if(r.b&&r.b.topic)topics[r.b.topic]=(topics[r.b.topic]||0)+1;});
  if(tp&&!topics[tp])topics[tp]=0;
  const tally={};
  v.forEach(x=>{tally[x.v]=(tally[x.v]||0)+1;});
  const sided=all.filter(r=>r.side!==null), won=sided.filter(r=>r.side).length;

  const cap=PAGE.vshow||VOTES_SHOWN;
  const shown=rows.slice(0,cap);
  const left=rows.length-shown.length;

  return `<div class="bfilt"><label>Their vote
      <select data-pf="vfilter"><option value="">Any</option>
      ${Object.keys(tally).sort().map(k=>`<option value="${esc(k.toLowerCase())}"${
        q===k.toLowerCase()?" selected":""}>${esc(ballotWord(k))} (${tally[k]})</option>`).join("")}
      </select></label>${sided.length?`<label>Side
      <select data-pf="vside"><option value="">Any</option>
        <option value="won"${sd==="won"?" selected":""}>Prevailing side (${won.toLocaleString()})</option>
        <option value="lost"${sd==="lost"?" selected":""}>Losing side (${
          (sided.length-won).toLocaleString()})</option>
      </select></label>`:""}${Object.keys(topics).length?`<label>Topic
      <select data-pf="vtopic"><option value="">Any</option>
      ${Object.keys(topics).sort().map(k=>`<option value="${esc(k)}"${
        tp===k?" selected":""}>${esc(k)} (${topics[k].toLocaleString()})</option>`).join("")}
      </select></label>`:""}<label>Search
      <input type="search" data-pf="vq" value="${esc(find)}" placeholder="Bill number or words"
        aria-label="Search the votes by bill number or words"></label></div>
    <p class="src" id="vcount">${rows.length.toLocaleString()} of ${v.length.toLocaleString()}
      recorded votes in ${PAGE.vall?"every term":esc(termDash(t))}${castIn}${
      (PAGE.terms||[]).length>1?` (<button type="button" class="link" data-vall="${
        PAGE.vall?"0":"1"}">${PAGE.vall?`show only ${esc(termDash(t))}`:"search every term"}</button>)`:""}${
      reading?`. Reading the bills&hellip;`:""}, newest first: every roll call this member is
      recorded in, what it was on, and what it decided. The prevailing side is a yes on a
      motion that carried or a no on one that failed; it describes the vote, not the
      member, and nothing here is rated or scored.
      ${m.slug?`<a href="${esc(votesLinkFor(m.slug,find,PAGE.vall?"all":t))}">See these on the votes page</a>.`:""}</p>
    ${RCX_ERR?`<p class="note">What each vote decided could not be loaded, so
      the outcomes and the prevailing side are missing from the rows below.
      The votes themselves are the member's own record and are unaffected.
      <code>${esc(RCX_ERR)}</code></p>`:""}
    ${rows.length?"":`<p class="note" role="status">No recorded vote matches${
      find?` &ldquo;${esc(find)}&rdquo;`:""}${tp?` under the topic ${esc(tp)}`:""} among
      ${PAGE.vall?"every term\u2019s":"this term\u2019s"} ${v.length.toLocaleString()} votes${
      reading?" yet":""}. <button type="button" class="link" data-vclear="1">Clear the
      search and filters</button>.</p>`}
    <table class="votes vfull"${rows.length?"":" hidden"}><thead><tr><th>Date</th>
      <th>The bill and the question</th><th>Their vote</th><th>Result</th>
      </tr></thead><tbody>${shown.map((r,i)=>voteRow(r)+voteRing(r,i)).join("")}
      </tbody></table>
    ${left?`<p class="src"><button type="button" class="link" data-vmore="1"
      >Show ${Math.min(VOTES_SHOWN,left).toLocaleString()} more</button> &mdash;
      ${left.toLocaleString()} of ${rows.length.toLocaleString()} not yet
      shown.</p>`:""}`;
}

// A vote on no bill in a few words (rc.w, build_site_v2.write_rollcall_index
// from journal_motions.json), linked to the roll call's own anchor on its
// sitting's page, "#rc-2026-H-290", where a page draws it under that id.
//
// WHERE THE PAGE SAYS, NOT WHERE rc.w IMPLIES (the preview check of 25
// October 2026): the words come from the Journal and the anchor from the
// session page, which drew 2022-H-4 and -5 on HB 50's card with no rc- id,
// so their links opened 5 January 2022 at its top. rollcallDay asks the
// list the session pages were written with, and gives the day the page
// draws it on, which the file's own date may not be.
function nobillWords(x,rc){
  const b=voteChamber(x), k=String(x.k||""), day=rollcallDay(b,k);
  const w=`<span class="nbw">${esc(rc.w)}</span>`;
  return day?`<a class="nbwa" href="session/${esc(b)}/${esc(day)}#rc-${esc(k)}">${w}</a>`:w;
}

// One row. data-l carries the column's name so the same markup can stack into
// labelled blocks on a phone instead of scrolling sideways, which on a civic
// site reads as "this page was not meant for you".
function voteRow(r){
  const x=r.x, rc=r.rc, b=r.b;
  // THE BILL PAGE'S WORDS FOR THE MOTION (votes.json, components.vote_head):
  // "Inexpedient to Legislate (ITL, Kill the bill)", where the shared index
  // names the motion. Otherwise the plain-English gloss with the record's own
  // word beside it, or the record's word alone: "pass the bill with changes"
  // is what a reader needs, and "OTPA" is what they will see on every other
  // page of the General Court's own site.
  const plain=(rc&&rc.q)||"", raw=x.q||"";
  const named=rc&&rc.mk&&rc.mk!=="unnamed";
  const question=named ? voteHead(rc.mk,raw,rc.mf)
    : plain
    ? `${esc(plain)}${raw&&raw.toLowerCase()!==plain.toLowerCase()
        ?` <span class="dim">(${esc(raw)})</span>`:""}`
    : esc(raw);
  const tallies=rc&&rc.y!=null&&rc.n!=null
    ? ` <i>${rc.y}–${rc.n}</i>`:"";
  // The result as the bill page says it, "Motion Passed: Bill Killed", where
  // the motion is named; "Adopted" or "Failed" where it is not.
  const said=named?voteChip(rc.mk,!!rc.p,x.b||"",rc.mf):"";
  return `<tr>
    <td class="d" data-l="Date">${sittingLink(voteChamber(x),voteIso(x),
      esc(voteIso(x)?dateWords(voteIso(x)):x.d||""),
      // A bill's card only for a bill (`y`, its year): "HRULE64" or "HR" is
      // a rule or a code the roll-call file files a vote under, and no card
      // has it for an id (the preview check of 25 October 2026).
      x.y?x.b:"",x.k)}${
      r.ch?`<span class="vch">${
      esc(CHAMBER_SHORT[r.ch]||r.ch)}</span>`:""}</td>
    <td class="b" data-l="On">${x.b&&x.y
      // A MENTION, components.bill_mention: the number as the link.
      ? billMention((b&&b.n)||x.b,`bill/${String(x.y)}/${String(x.b).toLowerCase()}`)
      // A procedural vote -- a call of the roll, a rules suspension -- is
      // recorded against no bill. It used to render an empty cell wrapped in
      // a link to /bill//.html. WHAT IT WAS ABOUT, where the Journal says
      // (rc.w, 23 October 2026): the session day's own summary or kind of
      // question, linked to the roll call on that day's page, where the
      // Journal's words are quoted with their page. Before the code a vote
      // is filed under, where it has no bill: the House's two votes on Rule
      // 64 of 8 January 2025 said "HRULE64", where the Journal says "Adopt a
      // floor amendment to House Rule 64" (the preview check of 25 October
      // 2026).
      : rc&&rc.w ? nobillWords(x,rc)
      : x.b ? esc(x.b)
      : `<span class="none">no bill</span>`}${
      b&&b.title?`<span class="vt" translate="no">${esc(b.title)}</span>`:""}
      <span class="vq">${question}</span></td>
    <td class="v" data-l="Their vote"><span class="vcast v-${
      esc(String(x.v||"").slice(0,3).toLowerCase())}">${
      /* "Not Voting/Excused" may break after its slash: on a phone at a
         24px text size the half row it has was narrower than the word, which
         ran into the tally beside it (the review of 8 October 2026). */
      esc(ballotWord(x.v||""))}</span>${
      r.side===true?`<i class="pside">On the prevailing side</i>`
      :r.side===false?`<i class="pside lost">On the losing side</i>`:""}</td>
    <td class="o" data-l="Result">${rc
      ? `${said||chip(rc.p?"Adopted":"Failed",rc.p?"pass":"fail")}${
          tallies}${rc.tn?`<i class="thr">${esc(rc.tn)}</i>`:""}${
          rc.oc?`<i class="thr">${esc(rc.oc)}</i>`:""}`
      : `<span class="dim">&mdash;</span>`}</td></tr>`;
}

// ===================================================== POLISH 2: A MEMBER
//
// THE MEMBER'S HEAD (the record head, C6; the person's feedback of 9 October
// 2026, item 10: "Member pages should list their title along with their name
// at the top like Senator Sharon Carson or Representative James Spillane",
// the Senate President indicated as the Speaker is). The trail, the title
// and name in full in the h1 beside a bar in their party's ink, one line --
// the office the record names them to, the party, the seat and its towns --
// the facts (committees, seat, email, phone, the years on record), and the
// actions. A member who has left is "Former Representative ..." and the line
// says the page is their record, not a directory entry; it never says why
// they left.
const PARTY_WORD={R:"Republican",D:"Democrat",I:"Independent",L:"Libertarian"};
const seatName=m=>m.chamber==="S"?(m.district?`Senate District ${m.district}`:"")
  :([m.county,m.district?`District ${m.district}`:""].filter(Boolean).join(" "));
function renderMemberHead(m){
  const former=!!(m.former||window.GR_FORMER);
  const yrs=former?servedYears(m):"";
  const plain=String(m.display_plain||String(m.display_full||m.display||m.name||"")
    .replace(/\s+\([^()]*\)$/,""));
  // A MEMBER THE ELECTION SENT BACK, WHILE THE MEMBERS-ELECT FILE LASTS
  // (the owner, 13 November 2026). build_legislator_pages hands GR_ELECT the
  // member's id, the race, and for two kinds of member the page's form:
  //   returning -- a former member elected again: headed as a new
  //     member-elect's page is ("Benjamin Baroody (D)", "Member-elect of the
  //     New Hampshire House of Representatives, Hillsborough 16.", the
  //     election's line), the earlier seat kept in the facts below;
  //   chamber -- a sitting member elected to the other chamber: headed as
  //     that chamber's member-elect, "Senator-elect Laura Telerski (D)"
  //     (the owner, 17 November 2026: 'link the new member pages as Sen.
  //     "Elect" Laura Telerski for the title but connect it to their house
  //     record as well'), the page their House record, its line the seat
  //     they hold now, named by its office, with the same sentence beside it.
  // Both end the day after they take office, GR_ELECT's "until" (the day
  // after Organization Day, proceedings.switch_day), by the reader's own
  // clock as well as the build's (components.js's untilAttrs): from then on
  // the page is the member's as before.
  const EG=window.GR_ELECT;
  const electLive=!!(EG&&String(EG.id)===String(m.id)&&EG.where&&(()=>{
    const d=new Date(),t=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"
      +String(d.getDate()).padStart(2,"0");
    return t<String(EG.until||"").slice(0,10);})());
  const retPage=electLive&&EG.mode==="returning", chamPage=electLive&&EG.mode==="chamber";
  // TITLED AS A MEMBER-ELECT (the owner, 16 November 2026): GR_ELECT's title,
  // "Rep.-elect", which fullTitle spells out, as build_legislator_pages.
  // elect_heading heads a new member-elect's page.
  const named=(retPage||chamPage)?(EG.title?String(EG.title)+" ":"")+String(EG.name||plain)+(EG.party?` (${EG.party})`:"")
    :former&&/^(Rep|Sen)\. /.test(plain)?"Former "+plain:plain;
  // The party from the record's own label where the file names none: "(R -
  // Rock 16)" is a Republican's. ON A RETURNING MEMBER'S PAGE, THE ELECTION'S
  // (the review before the release of 16 November 2026): the heading is
  // "Maria Perez (D)", the party she was elected under, and its bar was drawn
  // in the Independent ink of her earlier record. The Earlier seat below keeps
  // the record's own label, "(I - Hills 43)".
  const tagp=/\(([A-Z])[A-Za-z]* - [^()]*\)\s*$/.exec(String(m.display_full||m.display||""));
  const egp=retPage?String(EG.party||"").trim().toUpperCase():"";
  const code=/^[A-Z]$/.test(egp)?egp
    :String(m.party_code||m.party||(tagp?tagp[1]:"")).toUpperCase().slice(0,1);
  const towns=m.towns||[];
  // EACH TOWN TO ITS PAGE, WHERE IT HAS ONE (the audit of 25 October 2026,
  // S6): GR_TOWNS is {town: address} from build_legislator_pages.towns_linked,
  // and a place the roster spells otherwise than the district maps stays words.
  const tp=window.GR_TOWNS||{};
  const place=t=>tp[t]?`<a href="${esc(tp[t])}">${esc(t)}</a>`:esc(t);
  // A member elected to the other chamber: the seat they hold now named by its
  // office, as the record they are joined to has it ("Representative for
  // Hillsborough District 11"), since the heading names the other chamber.
  const nowOffice=chamPage?(m.chamber==="S"?"Senator for ":"Representative for "):"";
  const line=(retPage?[esc(EG.where)]:[m.office?`<b>${esc(m.office)}</b>`:"",esc(PARTY_WORD[code]||m.party||""),
    // The seat's number held to its name: "Senate District" over "14" at 768px.
    (seatName(m)?esc(nowOffice):"")+esc(seatName(m)).replace(/ (?=\S+$)/,"&nbsp;"),
    former?"":joinList(towns.map(place),"and"),
    chamPage?esc(EG.where):""])
    .filter(Boolean)
    // Each dot holds to the words before it, so a wrapped line never opens on
    // one (a phone, 10 October 2026: "· Senate District 14").
    .join("&nbsp;&middot; ");
  // The years on record, by chamber: the record's own service where the
  // member sat in both, else the terms their attendance is counted in -- each
  // term its own, those that run into each other joined, and a term with no
  // roll call a gap, never bridged (the owner's rule for the 1990s, applied
  // after 1999 on 15 November 2026; member_links.record_spans is the twin).
  const yrsOf=t=>t.map(x=>String(x).split("-").map(Number)).filter(x=>x[0]);
  const att=yrsOf(Object.keys(m.attendance||{}));
  const runs=(ch,list)=>{const tm=y=>y%2?y:y-1,out=[];
    list.map(x=>[x[0],x[1]||x[0]]).sort((x,y)=>x[0]-y[0]||x[1]-y[1]).forEach(x=>{const l=out[out.length-1];
      if(l&&tm(x[0])<=tm(l[1])+2)l[1]=Math.max(l[1],x[1]);else out.push([x[0],x[1]]);});
    return {chamber:ch,spans:out};};
  const spans0=(m.service||[]).length?m.service
    :att.length?[runs(m.chamber,att)]:[];
  // THE TERMS BEFORE 1999 THE GENERAL COURT'S SPONSOR RECORD PLACES THEM IN
  // (past_terms: {chamber: [term]}; member_links.record_spans is this one's
  // twin), each added to its own chamber, so the line covers every term the TERM
  // picker offers -- and the terms the Manual for the General Court seats them
  // in with no bill that term (the owner, 14 November 2026; build_site_v2.
  // manual_seats), which the picker does not. The years since 1999 are spans0's
  // runs of terms, or each chamber's own spans where a service list joins two.
  // A 1989-1998 term joins it, or another 1990s term, only where the terms run
  // into each other; a term the record lacks between a 1990s run and the rest
  // is shown as a gap, never bridged ("House, 1989–1990, 2003–2010").
  const pastT=m.past_terms||{};
  const spans=(()=>{
    if(!Object.keys(pastT).length)return spans0;
    let base=spans0;
    if(!base.length){
      const sv=m.served||{},a=String(sv.first||"").slice(-4),b=String(sv.last||"").slice(-4);
      if(/^\d{4}$/.test(a)&&/^\d{4}$/.test(b))base=[{chamber:m.chamber,spans:[[+a,+b]]}];
    }
    const tm=y=>y%2?y:y-1;
    const chs=[...new Set([...base.map(c=>c.chamber),...Object.keys(pastT)])];
    return chs.map(ch=>{
      const own=base.filter(c=>c.chamber===ch).flatMap(c=>c.spans||[]).map(x=>[x[0],x[1]]);
      const past=(pastT[ch]||[]).map(t=>{const y=String(t).split("-").map(Number);return [y[0],y[1]||y[0]];});
      let sp=own.concat(past).sort((x,y)=>x[0]-y[0]||x[1]-y[1]);
      const out=[];sp.forEach(x=>{const l=out[out.length-1];
        if(l&&tm(x[0])<=tm(l[1])+2)l[1]=Math.max(l[1],x[1]);else out.push([x[0],x[1]]);});sp=out;
      return {chamber:ch,spans:sp};
    }).sort((x,y)=>x.spans[0][0]-y.spans[0][0]||(x.chamber===m.chamber?0:1)-(y.chamber===m.chamber?0:1));
  })();
  const svc=spans.map(c=>`${esc(CHAMBER_SHORT[c.chamber]||c.chamber)}, ${(c.spans||[])
    .map(([a,b])=>a===b?esc(String(a)):`${esc(String(a))}&ndash;${esc(String(b))}`).join(", ")}`);
  const facts=[];
  if((m.committees||[]).length)facts.push([m.committees.length>1?"Committees":"Committee",
    m.committees.map(c=>cmteLink((m.chamber==="S"?"Senate ":"House ")+c,"",META.committee_codes))
      .join(" &middot; ")]);
  // The seat they held, as the record labelled it at the time.
  if(retPage)facts.push(["Earlier seat",esc(String(m.display_full||m.display||plain))]);
  if(m.seat)facts.push(["Seat",esc(plate(m.seat))]);
  if(!former&&m.email)facts.push(["Email",`<a href="mailto:${esc(m.email)}">${esc(m.email)}</a>`]);
  // No Phone: a legislator's number is not published (build_site_v2, 22 October 2026).
  if(svc.length)facts.push(["On Record",svc.join(" &middot; ")]);
  else if(yrs)facts.push(["On Record",esc(yrs)]);
  // OFFICIALS, where Legislators was (decision 127, 8 October 2026: the
  // Legislators page is the Officials page, and /legislators 301s to it).
  // A MEMBER WHO HAS LEFT, THROUGH THE SEARCH THAT HAS THEM (the audit of 25
  // October 2026, S6: Officials lists only sitting members; the list of former
  // members until 26 December 2026, when All Members took its place).
  // THE LAST STEP IS THE OFFICE ALONE (the owner, 26 October 2026); the heading
  // under the trail still says "Former Representative ...".
  const head=recordHead({trail:[["Officials","officials"],
      ...(former&&!retPage?[["All Members","directory/members"]]:[]),
      [retPage?"Member-elect":m.chamber==="S"?"Senator":"Representative",""]],
    title:esc(fullTitle(named)),line,facts,rail:"",actions:"",kind:`member rh-p${code||"X"}`});
  // Not while the member-elect form shows: it contradicts the heading.
  const note=former&&!retPage?`<p class="rnote">${!/^(Rep|Sen)\. /.test(plain)?`Former member${
    yrs?` &middot; on record ${esc(yrs)}`:""}. `:""}This page is their record in the
    General Court; it is not a current directory entry.</p>`:"";
  // A MEMBER-ELECT'S ONE LINE (the person's decisions of 16 October 2026):
  // "Elected November 3, 2026, for Rockingham district 13. Takes office
  // December 2, 2026.", which build_legislator_pages hands this page in
  // GR_ELECT from site/members_elect.json, and only on the page of the
  // member it names -- so the id is held to the record being drawn, and a
  // reader who goes on to another member here is shown nothing of it.
  // components.js's electLine, handed no day, leaves the retiring to the
  // reader's clock. The heading above is left as it is until they sit.
  const G=window.GR_ELECT;
  // A returning member's is the new member-elect's: no "for <district>", the
  // sentence under their name says the seat.
  const elect=G&&typeof electLine==="function"&&String(G.id)===String(m.id)
    ?electLine(retPage?null:G.key,G.election,G.takes_office,null,G.until):"";
  // A FORMER MEMBER ELECTED AGAIN, FROM THE DAY AFTER ORGANIZATION DAY UNTIL THE
  // ROSTER SEATS THEM (members.seat_switched, the switch's "returning"): their own
  // file is a member's at the seat they won, and its "took" the election and the
  // day they took office, said as a new member's provisional page says it
  // (build_legislator_pages.took_line).
  const tk=m.took||{},iso=/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/;
  const tookLine=!former&&!elect&&iso.test(String(tk.election||""))&&iso.test(String(tk.day||""))
    ?`<p class="elline">Elected ${esc(dateWords(tk.election,"full"))}. Took office ${
      esc(dateWords(tk.day,"full"))}.</p>`:"";
  return head+note+elect+tookLine;
}

// THE TERM AT A GLANCE (the person's feedback of 9 October 2026, item 7:
// "the selected term's attendance, then attendance on roll calls, then the
// number of bills filed and the number passed, in the selected term"; v7:
// "'bills filed' counts every bill filed, prime and co-sponsor together;
// 'bills passed' the same"). The figures are the build's (member_figures,
// term_figures); attendance is as member_attendance has always counted it,
// and how is said in a fold under the figures. A term with no roll call on
// record (before 1999) says so where the attendance would be.
function termGlance(m,t){
  // A term of requests has no days, roll calls or bills passed to show.
  if(isReqTerm(t))return "";
  const f=(m.term_figures||{})[t]||null, a=(m.attendance||{})[t]||null;
  if(!f&&!a)return attendanceBlock(m.attendance,t);
  const num=n=>Number(n||0).toLocaleString();
  const fig=(big,lab,small)=>`<div class="mf"><b>${big}</b><span>${lab}</span>${small?`<small>${small}</small>`:""}</div>`;
  const took=r=>(r.voted||0)+(r.presided||0)+(r.conflict||0);
  const att=a?fig(`${pctOf(a.attended,a.days)}%`,"of session days attended",
      `${num(a.attended)} of ${num(a.days)} days &middot; absent ${num(a.days-a.attended)}`)
    +fig(`${pctOf(took(a),a.roll_calls)}%`,"of roll calls taken part in",
      `${joinList([`Voted on ${num(a.voted)}`,...(a.presided?[`presided over ${num(a.presided)}`]:[]),
        ...(a.conflict?[`declared a conflict on ${num(a.conflict)}`]:[])],"and")} of ${
        num(a.roll_calls)} &middot; missed ${num((a.roll_calls||0)-took(a))}`)
    :`<p class="mfnone">No roll call is on record for them in ${esc(termDash(t))}${
      parseInt(t,10)<1999?"; the record of roll calls begins in 1999":""}.</p>`;
  const bills=f?fig(num(f.bills_filed),`bill${f.bills_filed===1?"":"s"} filed`,
      `${num(f.prime)} as prime sponsor, ${num(f.cosponsored)} co-sponsored`)
    +fig(num(f.bills_passed),"passed",f.bills_filed?`of the ${num(f.bills_filed)} filed${
      f.became_law?` &middot; ${num(f.became_law)} became law`:""}`:""):"";
  // The requests still standing, beside the bills filed (pendingRequests).
  const wp=pendingRequests(m,true).length, wc=pendingRequests(m,false).length;
  const waiting=wp+wc?fig(num(wp+wc),`request${wp+wc===1?"":"s"} not yet ${wp+wc===1?"a bill":"bills"}`,
    `${num(wp)} as prime sponsor, ${num(wc)} co-sponsored`):"";
  // The fold: every term's attendance together, and how each figure is counted.
  const note=`<p class="pattnote">Bills filed counts every bill the member put their
      name to in the term, as prime sponsor or co-sponsor, each once; passed counts those
      of them that became law, were adopted, or were ratified by the voters.</p>`;
  const how=attendanceBlock(m.attendance,"",note)||`<div class="patt">${note}</div>`;
  return `<section class="mfig" aria-labelledby="mfh"><h2 class="mfh" id="mfh">In the ${esc(termDash(t))} Term</h2>
    <div class="mfgrid"><div class="mfgrp"><h3>Attendance</h3><div class="mfrow">${att}</div></div>${
      bills?`<div class="mfgrp"><h3>Bills</h3><div class="mfrow">${bills}${waiting}</div></div>`:""}</div>
    <details class="mfhow"><summary>How this is counted</summary>${how}</details>
  </section>`;
}

// ------------------------------------------------ THE ELECTIONS TAB ---
// The elections on file in which this member is recorded -- general elections,
// State Primaries and special elections -- newest first under a heading for each
// cycle (build_member_elections.py; the owner's design of 10 November 2026 and
// the changes she has asked for since). m.elections is the list the builder wrote,
// one row for each election, and is absent for a member with no race on file, who
// has no tab. Each race is the elections page's own card (build_elections.race_card),
// with the margin's label at its top right and the sentence under its rows
// (election_margin.py, the one rule); a primary stands beside its general, and a
// box says what the record shows where none does. Official figures only: the
// Secretary of State's counts, in the words the elections page uses; nothing is
// called close, safe or competitive.
function electionOrd(n){
  if(window.GR_LANG==="es")return n+".º";
  const t=n%100, s=(t>=11&&t<=13)?"th":({1:"st",2:"nd",3:"rd"})[n%10]||"th";
  return n+s;
}
function electionRace(r){
  const k=String(r.k||"").split("|"), senate=k[0]==="S";
  const where=senate?tr("race.district","District {n}",{n:esc(k[1])})
    :esc(k[1])+" "+esc(k[2]);
  const seats=r.s===1?tr("race.seat_one","{n} seat",{n:1}):tr("race.seat_many","{n} seats",{n:r.s});
  return `${esc(senate?tr("race.senate","Senate"):tr("race.house","House"))}, ${where}`
    +` <span class="dim">(${seats}${r.fl?", "+esc(tr("race.floterial","floterial")):""})</span>`;
}
// The elections page's own words for a result, each asked for in full so the
// translation can be read from the source.
function electionResult(r){
  const word=r.r==="won"?tr("race.won","Elected"):r.r==="lost"?tr("race.lost","Not elected")
    :r.r==="tie"?tr("race.tie","Tied for the last seat")
    :tr("elect.not_final","Result not final");
  const place=r.pl&&r.of?", "+esc(tr("race.place","{ord} of {n}",
    {ord:electionOrd(r.pl),n:r.of})):"";
  return esc(word)+place
    +(r.r==="open"&&r.rq?" "+tr("elect.recount","&mdash; a recount was requested"):"")
    +(r.rc?` <span class="dim">${esc(tr("race.recounted","Recounted"))}</span>`:"");
}
function electionRow(r){
  const href=`/elections/${esc(r.d)}-general#${esc(r.a)}`;
  const share=r.sh!=null?` <span class="dim">(${esc(r.sh.toFixed(1))}%)</span>`:"";
  return `<tr>
    <td class="d" data-l="${esc(tr("race.col_election","Election"))}"><a href="${href}">${
      esc(dateWords(r.d))}</a></td>
    <td class="b" data-l="${esc(tr("race.col_race","Race"))}">${electionRace(r)}</td>
    <td class="v" data-l="${esc(tr("race.col_result","Result"))}">${electionResult(r)}</td>
    <td class="o" data-l="${esc(tr("race.col_votes","Votes"))}">${esc(r.v.toLocaleString())}${share}</td></tr>`;
}
// The strip's entry, or null: a member with no race on file has no tab,
// rather than an empty one.
function memberElectionTab(m){
  const n=(m.elections||[]).length;
  return n?[tr("race.tab","Elections"),n]:null;
}
// A race as its card (the owner, 18 November 2026): "c" is the card the
// elections page draws, written by build_elections.race_card with the
// member's own row marked er-me; headed here by the election's day, linked to
// the race on that page as the row was.
// A primary (the owner, 19 November 2026) is headed by its party's ballot and
// its day. A special election (the owner's "Yes to all 9", the same day) is
// headed "Special election" and its day, a tie's re-run saying so; its primary
// "Special primary" and its party's ballot.
// WHICH ELECTION, AT A GLANCE (the owner on the bench, 25 November 2026: "it would
// be good to make the primary and general labels more obvious"): the kind is a
// label of its own before the day (electionKind), General election, the party's
// primary, Special election or Special primary, a general's and a special's in one
// colour and a primary's in another (app.css .er-kind). THE DAY LINKS TO THE
// ELECTION'S PAGE WHERE ONE IS ON HAND (her words the same day: "sometimes the
// general election has a link but the primary doesn't"): a general's to its race on
// the elections page; a special's and its primary's both to the Secretary of State's
// page of that special, which gives the two ("u"); a State Primary's nowhere, for no
// page of the primaries is on this site and the primary files on hand carry no
// address of the Secretary of State's.
function electionKind(word,primary){
  return `<span class="er-kind ${primary?"er-kind-p":"er-kind-g"}">${esc(word)}</span>`;
}
function electionBallot(r,special){
  return special?(r.pp==="D"?tr("race.special_primary_d","Special primary (Democratic)"):r.pp==="R"
      ?tr("race.special_primary_r","Special primary (Republican)"):tr("race.special_primary","Special primary"))
    :r.pp==="D"?tr("race.primary_d","Democratic primary"):r.pp==="R"?tr("race.primary_r","Republican primary")
    :r.pp==="L"?tr("race.primary_l","Libertarian primary"):tr("cal.kd.state_primary","State primary");
}
// WHERE NO PRIMARY IS SHOWN (the owner on the bench, 25 November 2026: "a box on the left side
// where the primary box would usually go that specifically explains that there was no
// primary"): the primary's cell beside a general or a special with none, headed as a
// primary's card is, by its ballot and its day where the file gives one, and saying what the
// record shows of it from the row's "np" (build_member_elections.with_no_primary) -- never a
// reason the record does not give.
function electionNoPrimary(g){
  const np=g.np||{}, special=g.st==="special";
  const why=np.w==="special"?(np.other
      ?tr("race.np_special_p","The Secretary of State&rsquo;s page of this special election lists no primary of this party.")
      :tr("race.np_special","The Secretary of State&rsquo;s page of this special election lists no primary."))
    :np.w==="unmatched"?tr("race.np_unmatched","Not shown: the results are on file, but no candidate in them is certainly this member.")
    :np.w==="unread"?tr("race.np_unread","Not shown: the Secretary of State&rsquo;s results file for it could not be read.")
    :np.w==="nofile"?tr("race.np_nofile","No State Primary results for this year are on file.")
    :tr("race.np_none","No result for this district is on file.");
  return `<div class="er-nop"><p class="er-when">${electionKind(electionBallot({pp:np.pp},special),true)}${
    np.pd?" "+esc(dateWords(np.pd)):""}</p><p class="er-nopw">${why}</p></div>`;
}
function electionCard(r){
  const href=`/elections/${esc(r.d)}-general#${esc(r.a)}`;
  const tie=r.tie?", "+tr("race.special_tie","held after the {year} tie (House Resolution {n})",
    {year:r.tie.y,n:r.tie.hr}):"";
  const day=u=>u?`<a href="${esc(u)}">${esc(dateWords(r.d))}</a>`:esc(dateWords(r.d));
  const when=r.st==="primary"?`<p class="er-when">${electionKind(electionBallot(r,false),true)} ${day("")}</p>`
    :r.st==="special"?`<p class="er-when">${electionKind(tr("race.special","Special election"),false)} ${day(r.u)}${esc(tie)}</p>`
    :r.st==="special-primary"?`<p class="er-when">${electionKind(electionBallot(r,true),true)} ${day(r.u)}</p>`
    :`<p class="er-when">${electionKind(tr("cal.kd.general_election","General election"),false)} <a href="${href}">${esc(dateWords(r.d))}</a></p>`;
  return electionWords(electionMarks(electionIncumbent(String(r.c),r.k))).replace(/^<article\b[^>]*>/,m=>m+when);
}
// THE CHECK MARK (the owner, 25 November 2026, in place of the Elected and Nominated
// chips; build_elections.mark): one drawing at the start of a row, its word hidden in it
// and in its title, which here are the page's language's -- Elected on a general's card,
// Nominated on a primary's. Matched from the class on, as the chips are (electionWords).
function electionMarks(card){
  if(!window.GR_WORDS)return card;
  const say={Elected:[tr("race.won","Elected"),tr("race.won","Elected")],
    Nominated:[tr("race.nominated","Nominated"),tr("race.nominated_t","Nominated in this primary")]};
  return card.replace(/(class="[^"]*\ber-ck" title=")[^"]*(">[\s\S]*?class="[^"]*\bsr">)([^<]*)/g,
    (m,a,b,w)=>say[w]?a+esc(say[w][1])+b+esc(say[w][0]):m);
}
// The mark as the tab's opening sentence shows it: the drawing of the first card that
// carries one, so the sentence's mark is the cards' own, or "" where no card has one.
function electionMarkDrawing(rows){
  for(const r of rows){const m=/<svg class="[^"]*\ber-cksvg"[\s\S]*?<\/svg>/.exec(String(r.c||""));if(m)return m[0];}
  return "";
}
// THE INCUMBENT'S ASTERISK (the owner on the bench, 25 November 2026: "move the asterisk
// within the name chip so it reads more cleanly like 'Loren Selig (D)*'", with "* =
// incumbent" at the bottom; in place of the Incumbent chip of 21 November):
// build_elections.inc_mark writes it into the name's chip in English; here its title and
// its hidden word are the page's language's, and each cycle's list that shows one has
// the note "* Incumbent" ("* Titular") at its foot (electionIncumbentNote). The race's
// chamber is the first letter of its key, as the card's own is.
function electionIncumbent(card,k){
  const say=String(k||"").startsWith("S|")
    ?tr("race.incumbent_s","Held a seat in the Senate on election day.")
    :tr("race.incumbent_h","Held a seat in the House on election day.");
  return card.replace(/(class="[^"]*\ber-inc" translate="yes" title=")[^"]*(">[\s\S]*?class="[^"]*\bsr">)[^<]*/g,
    (_m,a,b)=>a+esc(say)+b+esc(tr("race.incumbent","Incumbent")));
}
function electionIncumbentNote(rows){
  return rows.some(r=>/class="[^"]*\ber-inc"/.test(String(r.c||"")))
    ?`<p class="er-tabkey">* ${esc(tr("race.incumbent","Incumbent"))}</p>`:"";
}
// THE CARD IN THE PAGE'S LANGUAGE (the owner, 21 November 2026: "Spanish pages can have
// those terms translated"). build_elections.race_card writes the card in English, for the
// elections pages and this tab alike; here every word it writes is said in the page's
// language, through tr() and es.json as the rest of the tab: the chips (Tied for the last
// seat and the margin's Unopposed, Tied and "over"; the incumbent's asterisk is
// electionIncumbent's, the check mark electionMarks'), the race's name and its seats, a
// write-in, the line under the rows, and the notes and footnotes under the card. Each is matched where
// the card writes it -- a chip's whole word, the heading's, an item of the line under the
// heading, a sentence of a paragraph under the rows -- by its English, the catalog's
// English, the {name}s in it standing for what the card put there. In English tr gives
// back the English with the same values, so the card is the card that came.
// The words are written out here as tr() calls, so the build ships them to a page in
// another language and preflight reads every one; electionWordTable is called with a
// function of its own in tr's place to read the English and the keys back.
function electionWordTable(tr){
  return {
    chip:[tr("race.tie","Tied for the last seat"),
      tr("race.unopposed","Unopposed"),tr("race.mg_tied","Tied"),tr("race.mg_over","{label} over {party}"),
      tr("race.recounted","Recounted"),tr("elect.not_final","Result not final")],
    name:[tr("race.card_senate","Senate District {n}"),tr("race.card_house","{county} District {n}"),
      tr("race.card_floterial","{county} District {n} (floterial)")],
    meta:[tr("race.seat_one","{n} seat"),tr("race.seat_many","{n} seats"),tr("race.unopposed","Unopposed"),
      tr("race.recounted","Recounted")],
    row:[tr("race.write_in","write-in"),tr("race.write_ins","Write-ins")],
    line:[tr("race.gap_one","<b>{n} vote</b>"),tr("race.gap","<b>{n} votes</b>"),
      tr("race.out_most","Most votes by {gap}."),
      tr("race.out_most_n","The last of the {seats} places with the most votes by {gap}."),
      tr("race.out_gap_first","The gap between the first two is {gap}."),
      tr("race.out_gap_last","The gap at the last seat is {gap}."),
      tr("race.out_won_one","{name} won by {gap}. {n} voter choosing the other way would have changed the result."),
      tr("race.out_won","{name} won by {gap}. {n} voters choosing the other way would have changed the result."),
      tr("race.out_last_one","{name} won the last seat by {gap}. {n} vote moved from the last winner to the first out would have changed the result."),
      tr("race.out_last","{name} won the last seat by {gap}. {n} votes moved from the last winner to the first out would have changed the result."),
      tr("race.nom_tie_broken","Tied for the last nomination, settled by a tie-breaker"),
      tr("race.nom_tie","Tied for the last nomination"),tr("race.nom_broken","Tied, settled by a tie-breaker"),
      tr("race.nom_some","Not every nominee is settled by the file"),
      tr("race.nom_one","The nominee is not settled by the file"),
      tr("elect.not_final","Result not final"),tr("elect.recount","&mdash; a recount was requested"),
      tr("elect.none_one","No member-elect on file for {n} seat."),tr("elect.none","No member-elect on file for {n} seats."),
      tr("race.note_total","The Secretary of State&rsquo;s file prints {printed} as {name}&rsquo;s total, but its own town counts add up to {sum}, the count shown here: the file&rsquo;s total leaves out {diff}."),
      tr("race.foot_unopp","Unopposed: a share is of all the votes cast, the write-ins included."),
      tr("race.foot_unopp_n","Unopposed: a share is of all the votes cast, the write-ins included; each voter could choose up to {seats}."),
      tr("race.foot_multi","Each voter could choose up to {seats}, so a share is of all the votes cast for the candidates listed; each bar is scaled to the most votes in the race."),
      tr("race.foot_held","A winner of this race is not shown here yet."),
      tr("race.foot_scatter_one","{n} scattered write-in vote is not shown."),
      tr("race.foot_scatter","{n} scattered write-in votes are not shown."),
      tr("race.foot_other_one_v1","{n} candidate of another party, with {votes} vote, is not shown."),
      tr("race.foot_other_one","{n} candidate of another party, with {votes} votes, is not shown."),
      tr("race.foot_other_v1","{n} candidates of another party, with {votes} vote, are not shown."),
      tr("race.foot_other","{n} candidates of another party, with {votes} votes, are not shown.")]};
}
// Each English as a pattern: its words as they are, each {name} a capture -- a number
// where it leads a sentence, so the match starts at the sentence and not before it,
// and a name leading one (the margin's winner, "{name} won by", the owner's words of
// 25 November 2026) held to the paragraph's start, the one place the card writes it --
// longest words first, so "Senate District {n}" is tried before "{county} District {n}".
let ELECTION_WORDS=null;
function electionWordPatterns(){
  if(ELECTION_WORDS)return ELECTION_WORDS;
  const table=electionWordTable((key,en)=>({key,en}));
  const lit=en=>en.replace(/\{[a-z_]+\}/g,"").length;
  const make=(w,whole)=>{
    const names=[];
    const parts=w.en.split(/(\{[a-z_]+\})/);
    const src=parts.map((x,i)=>{
      const m=/^\{([a-z_]+)\}$/.exec(x);
      if(!m)return x.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
      names.push(m[1]);
      if(!whole&&i===1&&parts[0]==="")return m[1]==="name"?"^(.+?)":"([0-9][0-9,]*)";
      return m[1]==="n"?"([0-9][0-9,]*)":"(.+?)";
    }).join("");
    return {key:w.key,en:w.en,names,re:new RegExp(whole?"^"+src+"$":src,whole?"":"g")};
  };
  ELECTION_WORDS={};
  for(const k of Object.keys(table)){
    const whole=k!=="line";
    ELECTION_WORDS[k]=table[k].slice().sort((a,b)=>lit(b.en)-lit(a.en)).map(w=>make(w,whole));
  }
  return ELECTION_WORDS;
}
function electionSay(w,m){
  const v={};w.names.forEach((n,i)=>{v[n]=m[i+1];});
  return tr(w.key,w.en,v);
}
// A whole text in the page's language, or as it came where no English of `kind` is it.
function electionWhole(kind,s){
  for(const w of electionWordPatterns()[kind]){const m=w.re.exec(s);if(m)return electionSay(w,m);}
  return s;
}
// Every sentence of `kind` in a paragraph, in the page's language.
function electionLine(s){
  return electionWordPatterns().line.reduce((t,w)=>t.replace(w.re,(...m)=>electionSay(w,m)),s);
}
function electionWords(card){
  if(!window.GR_WORDS)return card;
  // Matched from the class on, as electionIncumbent matches its asterisk: a pattern holding
  // an opening tag reads to _bills_html as a tag the script leaves open, and one holding
  // the chip's class written out as a chip written by hand (_chips_one_shape).
  return String(card)
    .replace(/(class=")(chip(?: [^"]*)?)(">)([^<]+)/g,(_m,a,c,b,s)=>a+c+b+electionWhole("chip",s))
    .replace(/(class="er-hd"><(h[34])>)([^<]+)/g,(_m,a,_h,s)=>a+electionWhole("name",s))
    .replace(/(class="er-meta">)(.*?)(?=<\/p>)/g,(_m,a,s)=>a+s.split(" &middot; ").map(x=>{
      const bold=/^<b>(.*)<\/b>$/.exec(x);
      return bold?"<b>"+electionWhole("meta",bold[1])+"</b>":electionWhole("meta",x);
    }).join(" &middot; "))
    .replace(/(class="er-wi">)([^<]+)/g,(_m,a,s)=>a+electionWhole("row",s))
    .replace(/(class="er-row er-wirow">(?:<[a-z]+ [^>]*><\/[a-z]+>)?)<(span class="er-who">)([^<]+)/g,
      (_m,a,b,s)=>a+"<"+b+electionWhole("row",s))
    .replace(/(class="(?:er-out|er-note|er-foot|elnf|elnone)">)(.*?)(?=<\/p>)/g,(_m,a,s)=>a+electionLine(s));
}
// UPCOMING ELECTIONS (the owner, 19 November 2026, "Yes to all 9" of the
// specials and upcoming elections design, A3): m.up, the seat the member holds
// in the term the next general election ends and that election's filing
// period, primary and general, each a day key_dates works out from the law in
// force on it, with its section (build_member_elections.upcoming). Above the
// newest cycle, as the newest thing on the tab. Never who is running.
// build_legislator_pages.upcoming_html draws the same for a new member-elect.
function electionUpcomingLaw(e){
  const law=e.href?`<a href="${esc(e.href)}">RSA ${esc(e.sec)}</a>`:`RSA ${esc(e.sec)}`;
  return e.act&&e.from?tr("race.up_amended","{law}, as amended by {act}, from {date}",
    {law:law,act:esc(e.act),date:esc(dateWords(e.from,"full"))}):law;
}
function electionUpcoming(u){
  if(!u||!(u.e||[]).length)return "";
  const name={filing:tr("race.up_filing","Filing period for the primary"),
    primary:tr("cal.kd.state_primary","State primary"),general:tr("cal.kd.general_election","General election")};
  const rows=u.e.map(e=>`<li><span class="er-up-d">${esc(e.u?dateSpan(e.d,e.u,"medium"):dateWords(e.d))}</span>
      <span class="er-up-w">${esc(name[e.w]||e.w)}</span> <span class="er-up-law">${electionUpcomingLaw(e)}</span></li>`).join("");
  return `<h3 class="er-cycle">${esc(tr("race.up_head","Upcoming elections"))}</h3><div class="er-cards er-stack">`
    +`<article class="er-race er-up"><div class="er-hd"><h4>${electionRace(u)}</h4></div>`
    +`<ul class="er-up-rows">${rows}</ul></article></div>`;
}
// A PRIMARY BESIDE ITS GENERAL (the owner, 21 November 2026: "group the primary and the
// general election in two columns side by side so that the left is the primary and the
// right is the general"). A cycle's rows, newest first, as pairs: each general with the
// member's primary of the same race, each special election with its special primary;
// a primary of no general on the tab, or a general of no primary, a pair of one. The
// primary is always the left cell and the general the right, so a pair of one keeps its
// card in its own column ("Keep the columns aligned down the page", her answer the same
// day). On a phone the cells stack, the primary first (app.css, .er-pairs).
function electionPairs(rows){
  const pairs=[];
  for(const r of rows){
    const first=r.st==="primary"||r.st==="special-primary";
    const kin=r.st==="special"||r.st==="special-primary"?"special":"general";
    const mate=first&&pairs.find(p=>p.g&&!p.p&&p.kin===kin&&p.g.k===r.k);
    if(mate)mate.p=r;
    else pairs.push(first?{kin,p:r,g:null}:{kin,p:null,g:r});
  }
  return pairs;
}
function renderMemberElections(m){
  const rows=m.elections||[];
  if(!rows.length)return "";
  const prim=[...new Set(rows.filter(r=>r.st==="primary").map(r=>r.d.slice(0,4)))].join(", ");
  const days=[...new Set(rows.filter(r=>!r.st).map(r=>r.d))];
  // The special elections, each its Secretary of State page.
  const sp=rows.filter(r=>r.st==="special"&&r.u);
  const spsrc=sp.map(r=>`<a href="${esc(r.u)}">${esc(tr("race.special_of","special election of {date}",
    {date:dateWords(r.d)}))}</a>`).join(", ");
  const src=days.map(d=>`<a href="/elections/${esc(d)}-general">${esc(
    tr("race.year","{year} general election",{year:d.slice(0,4)}))}</a>`).join(", ");
  // A row with no card (a file written before the cards) keeps the table.
  const cards=rows.filter(r=>r.c), plain=rows.filter(r=>!r.c);
  // A HEADING FOR EACH ELECTION CYCLE (the owner, 19 November 2026): the rows come
  // newest first (build_member_elections.sort_rows), a cycle's general and then its
  // primary; a special carries its cycle in "cy". Under it each primary beside its
  // general (electionPairs), a cell with no card left empty; a tab with no primary at
  // all is one column the tab's full width, as it was.
  // A general or a special with no primary beside it (its "np", the owner's box of 25
  // November 2026) keeps the two columns too, the box in the primary's cell.
  const cyc=[...new Set(cards.map(r=>r.cy||r.d.slice(0,4)))];
  const two=cards.some(r=>r.st==="primary"||r.st==="special-primary"||r.np);
  const cell=r=>r?electionCard(r):`<div class="er-gap" aria-hidden="true"></div>`;
  const left=p=>!p.p&&p.g&&p.g.np?electionNoPrimary(p.g):cell(p.p);
  const stack=cyc.map(y=>{
    const rs=cards.filter(r=>(r.cy||r.d.slice(0,4))===y);
    return `<h3 class="er-cycle">${esc(y)}</h3>`+(two
      ?`<div class="er-cards er-pairs">${electionPairs(rs).map(p=>left(p)+cell(p.g)).join("")}</div>`
      :`<div class="er-cards er-stack">${rs.map(electionCard).join("")}</div>`)+electionIncumbentNote(rs);
  }).join("");
  // What the check mark means, where a card draws one (the owner, 25 November 2026; draft
  // E of the mock: the opening sentence says it, for a phone and a printed page, which
  // have no title to show), with the cards' own drawing.
  const mk=electionMarkDrawing(cards);
  const anyp=cards.some(r=>r.st==="primary"||r.st==="special-primary");
  const marks=!mk?"":" "+(anyp?tr("race.intro_check_p","A check {mark} marks a candidate elected, or, in a primary, nominated.",{mark:mk})
    :tr("race.intro_check","A check {mark} marks a candidate elected.",{mark:mk}));
  return `<p class="src">${tr("race.intro","The general elections on file in which this member is recorded, newest first, as the Secretary of State counted them. In a race for one seat a share is of every vote cast, write-ins included; in a race for more than one, where each voter could choose several, it is of all the votes cast for the candidates listed.")}${prim?" "+tr("race.intro_primary","A primary is shown on the member&rsquo;s own party&rsquo;s ballot, first, with that year&rsquo;s general election beside it."):""}${sp.length?" "+tr("race.intro_special","A special election is shown under the election cycle of the term whose seat it filled, by its date, with its primary first, beside it."):""}${marks}</p>
    ${electionUpcoming(m.up)}${stack}${plain.length?`
    <table class="votes vfull"><thead><tr><th>${esc(tr("race.col_election","Election"))}</th>
      <th>${esc(tr("race.col_race","Race"))}</th><th>${esc(tr("race.col_result","Result"))}</th>
      <th>${esc(tr("race.col_votes","Votes"))}</th></tr></thead>
      <tbody>${plain.map(electionRow).join("")}</tbody></table>`:""}
    <p class="src">${tr("race.omitted","A race this member lost appears only where the name and the district match the record exactly, or but for a middle initial; any other is left off.")}
      ${days.length?tr("race.source","Source: the New Hampshire Secretary of State&rsquo;s official results, shown on the elections pages: {years}. Each row links to its race there.",{years:src}):""}${prim?" "+tr("race.source_primary","The primaries are from the Secretary of State&rsquo;s State Primary results files: {years}; no page of them is on this site yet.",{years:esc(prim)}):""}${sp.length?" "+tr("race.source_special","The special elections are from the Secretary of State&rsquo;s page of each: {list}.",{list:spsrc}):""}</p>`;
}

function renderMember(m){
  const election=memberElectionTab(m);
  // An address for a tab this member has none of lands on their first.
  if(PAGE_TAB===MEMBER_TABS.elections&&!election){PAGE_TAB=0;tabAddress("");}
  const tabs=[["Prime sponsored",memberBills(m,true).length+pendingRequests(m,true).length],
              ["Co-sponsored",memberBills(m,false).length+pendingRequests(m,false).length],
              ["Votes",memberVotes(m).length]];
  if(election)tabs.push(election);
  const body=[()=>renderMemberBills(m,true),()=>renderMemberBills(m,false),
              ()=>renderMemberVotes(m),()=>renderMemberElections(m)][PAGE_TAB]||(()=>"");
  // The term under the head, because it governs the figures and every tab,
  // and the figures above the tabs, because they are about the member rather
  // than about any one tab. The line saying so is said only beside the
  // picker it is about (the audit of 25 October 2026, S7): a member of one
  // term has none, and the line spoke of a control that was not there. The
  // box stays, for the rule it draws between the head and the figures.
  const picker=termControl();
  return renderMemberHead(m) + `<div class="mterm">${picker}${picker?`<p class="src">The figures,
    bills and votes follow the term.</p>`:""}</div>` + termGlance(m,pageTerm())
    + tabStrip(tabs) + pagePane(body());
}

// ------------------------------------------------------------- committee ---
// Laid out the way the General Court lays out its own committee pages,
// because that is the layout the people who use these pages already know:
// the officers and the staff side by side, then the whole membership, then
// what the chamber's rules say the committee is for.
// WRITING TO A WHOLE COMMITTEE. Every one of these addresses is published
// by the General Court and 404 of them are already on this site's own member
// pages, so nothing is disclosed here that was not already public. They go in
// the To field rather than Bcc: a person writing to a committee should be
// able to see, and say, who they are writing to.
//
// A member who has left the House keeps their seat in the record and has no
// address on file, so they are not in the link and the count says so. The
// largest committee, House Finance, makes a 720-character mailto with 26
// addresses in it -- well inside what a mail client will take.
function emailCommittee(c){
  // Not to the term before's members, shown under a note until the new
  // term's are announced: some have left, and none is known to sit on it now.
  if(c.roster_of)return "";
  const seats=(c.members||[]).filter(m=>m.sitting!==false);
  const with_=seats.filter(m=>m.email);
  if(!with_.length)return "";
  const to=with_.map(m=>m.email).join(",");
  const subject=`${c.name||"Committee"} ${c.chamber==="S"?"(Senate)":"(House)"}`;
  const href=`mailto:${encodeURIComponent(to).replace(/%2C/g,",")}`
    +`?subject=${encodeURIComponent(subject)}`;
  const missing=seats.length-with_.length;
  return `<p class="cmail"><a class="btn" href="${href}">Email the
    ${with_.length} members of this committee</a>${missing?
    `<span class="src"> ${missing} member${missing===1?" has":"s have"} no
     address on file</span>`:""}</p>`;
}

// A NUMBER THE GENERAL COURT GAVE TWO COMMITTEES. Its own records file the
// Senate's Development, Recreation and Environment of 1989-1990 under S03, the
// code they later gave the Senate's Appropriations, and the person decided on
// 25 September 2026 that the two are different committees, listed separately
// (committee_names.GAPS). Each has its own page, and build_committees writes
// `same_code` into both so that each says so plainly and names the other: a
// reader who knows the code, or who came from a bill-status page printing
// APPROPRIATIONS over a 1989 bill, is not left to wonder which is which.
function sameCode(c){
  const s=c.same_code||{};
  const others=(s.others||[]).filter(o=>o.page&&o.name);
  if(!s.code||!others.length)return "";
  const word=c.chamber==="S"?"Senate":"House";
  const them=xs=>joinList(xs.map(o=>`the ${word} Committee on <a href="committee/${
    esc(o.page)}">${esc(o.name)}</a> (${esc(o.years||"")})`),"and");
  const num=`<b>${esc(s.code)}</b>`;
  const later=others.filter(o=>o.when==="later"),
        earlier=others.filter(o=>o.when==="earlier");
  const said=later.length===others.length
    ? `The General Court files this committee under the code ${num} in its own
       records, and later gave the same number to ${them(later)}.`
    : earlier.length===others.length
    ? `The General Court&rsquo;s own records also file an earlier committee under
       the code ${num}: ${them(earlier)}.`
    : `The General Court files this committee under the code ${num} in its own
       records, and gave the same number to ${them(others)} as well.`;
  return `<p class="src">${said} ${others.length===1?"The two are":"They are"}
    different committees, each with its own page here.</p>`;
}


// Each row as the index has it, with what this committee reported on it
// (committee_acts.reported, build_committees), which its card says.
const cmteBills=c=>((c.bills||{})[pageTerm()]||[]).map(r=>
  Object.assign({},idxRow(r),{_line:reportedLine(r.reported)}));
const cmteSessions=c=>(c.sessions||[])
  .filter(s=>!pageTerm()||!s.term||s.term===pageTerm());

function renderCommitteeBills(c){
  const rows=cmteBills(c),t=pageTerm();
  // .fill on the notes that stand in for an empty pane: the width it has (F9).
  if(!rows.length)return `<p class="src fill">No bills were referred to this
    committee in the ${esc(termDash(t))} term.</p>`;
  // A FILED BILL IS NOT REFERRED YET: the docket names its committee beside the day it is to be
  // introduced, and 32 committees' pages said "referred" of them (26 December 2026).
  const ahead=rows.filter(b=>b.status==="Filed").length,
    said=!ahead?"referred":ahead===rows.length?"to be referred":"referred or to be referred";
  return billPane(rows,(n,of)=>`${billsOf(n,of)} ${said} to
    this committee in ${esc(termDash(t))}.`,true);
}

// ============================================ POLISH 2: A COMMITTEE'S MEETINGS
//
// THE MEETINGS TAB (the person's feedback of 9 October 2026: item 1, bill
// CARDS on a committee's page, each saying "what happened to that bill at
// that meeting"; item 12, "make clearer what changed on each bill at that
// meeting, if anything did"; item 6, one player per livestream; item 14, the
// newest meeting open, or the day the address names; v8, an interim study
// report not recommending future legislation, or making no recommendation,
// shown as killed with what the committee voted; v13, sortable oldest or
// newest first). One entry a day, folded: its date, times, how many bills
// and how many voted on, its room and its kinds of meeting; opened, one
// sentence of what changed, a player for each recording of the day, and a
// card for each bill with its line for this meeting. What happened is the
// build's (committee_acts, build_committees: each meeting's `outcomes`);
// this says it.
const nBills=n=>`${n.toLocaleString()} bill${n===1?"":"s"}`;
// A recommendation's code as the record's shorthand, marked for its popover
// (C9), where it is one of the four a reader meets everywhere.
const REC_TERM={OTP:"OTP",OTPA:"OTPA",ITL:"ITL",IS:"IS"};
function recSaid(words,code){
  return `${esc(words||"")}${REC_TERM[code]?` (${termMark(code,code)})`:""}`;
}
const tallyOf=a=>a&&a.yeas!=null&&a.nays!=null?`${a.yeas}\u2013${a.nays}`:"";
// One act of the committee on a bill, as a sentence: a recommendation with
// its tally and the minority's; an interim study report, which recommended
// the subject for future legislation (the green arrow of How it got here)
// or killed the bill (v8: "listed as killed, explaining what the committee
// voted"); a retention. What the report said is in STUDY_SAID's words (the
// bill page's, endNote above), and one whose row states none of the three
// is said to have reported on its study.
// `tail` goes before the sentence's full stop: the day of a vote taken at
// another meeting (reportedLine).
function actSaid(a,who,tail){
  const t=tallyOf(a), end=(tail||"")+".";
  if(a.act==="report"){
    return `<p class="mact">${who} recommended ${recSaid(a.recommendation,a.code)}${
      a.amendment?` with amendment ${esc(a.amendment)}`:""}${t?`, ${t}`:""}${
      a.minority?`; a minority, ${recSaid(a.minority,a.minority_code)}`:""}${end}</p>`;
  }
  if(a.act==="study report"){
    if(a.said==="rec")return `<p class="mact mrec"><span class="mmark" aria-hidden="true">${
      ACTMARK.rec}</span>${who==="The committee"?"The committee's":esc(who)+"'s"} interim study report: ${
      STUDY_SAID.rec}${t?`, ${t}`:""}${end}</p>`;
    const said=a.said&&Object.prototype.hasOwnProperty.call(STUDY_SAID,a.said)?STUDY_SAID[a.said]
      :"reported on its study";
    // "Died", the word the Bills chip and the bill's own page give a bill
    // that ended so, where this said "Killed" (the cohesion audit of 30
    // October 2026, I-11). Without a recommendation, or a report whose row
    // states none, its mark is plain (the person, 30 October 2026: one
    // colour rule, as RECCOLOUR's).
    return `<p class="mact mkill${a.said==="without"||!a.said?" mwithout":""}"><span class="mmark" aria-hidden="true">${ACTMARK.kill}</span><b>Died:</b> ${
      who==="The committee"?"the committee's":esc(who)+"'s"} interim study report ${said}${
      t?`, ${t}`:""}${end}</p>`;
  }
  return `<p class="mact">${who} retained the bill: it stays in the committee into the next year${end}</p>`;
}
// Where the committee voted, when it did not at this meeting: the day, a
// link to that meeting where the docket dates the vote to one.
function votedElsewhere(v,date){
  if(!v||!v.date)return "";
  const day=v.meeting?`<a href="${esc(dayHref(v.meeting))}">${esc(dateWords(v.date))}</a>`
    :esc(dateWords(v.date));
  const before=v.date<date;
  if(!v.meeting&&v.act==="report")
    // Plainer (the cohesion audit's P-8), and still no claim that the
    // committee did not vote here: a Senate report's date is the sitting's
    // that took it up, and an older House row has no vote date at all.
    return `The docket dates the committee's report ${day}, not this meeting.`;
  const what=v.act==="study report"?"voted its interim study report"
    :v.act==="retained"?"retained the bill":"voted";
  return `No vote at this meeting; the committee ${before?"had ":""}${
    v.act==="retained"&&before?"retained the bill":what} on ${day}.`;
}
function signedSaid(g){
  if(!g||!g.total)return "";
  const n=x=>`<b>${Number(x||0).toLocaleString()}</b>`;
  const bits=[`${n(g.for)} signed in support`,`${n(g.against)} in opposition`]
    .concat(g.neutral?[`${n(g.neutral)} neutral`]:[]);
  return `<p class="msign">Online testimony: ${joinList(bits,"and")}.</p>`;
}
// The kinds of meeting a bill had, as the Calendar's chips.
const kindChips=ks=>(ks||[]).map(k=>{
  const w=MEET_KIND[String(k||"").trim().toLowerCase()]||[kindTitle(k),"k-other"];
  return chip(w[0],`calkind ${w[1]||"k-other"}`);}).join("");
// The line on a bill's card for one meeting: its kinds, its time, the moment
// in the recording where each was taken up (the same times and the same
// "approximate" as before; nothing about a timestamp changes), and what
// happened.
// A BILL'S MOMENTS IN ITS RECORDINGS, as the buttons that move a player there:
// one drawing for a meeting's card on the Meetings tab and for the Videos
// tab's list of bills (videoDetail), so the two give the same times and the
// same "approximate" from the same items, and nothing about a timestamp
// changes. `mine` is the bill's items; `pidOf(item)` names the player each
// one moves.
// EACH BUTTON AND ITS "APPROXIMATE" ARE ONE (.mjump, which does not wrap):
// drawn as two items of a row that wraps, the word could start the next line
// on its own, beside the next button. At 390px House Environment and
// Agriculture's HB 1157-FN of 3 February 2026 read "▸ Full Committee Work
// Session 02:43:55" over "approximate ▸ Executive Session 02:46:00", the
// inferred moment plain and the stated one approximate (the review of 29
// October 2026).
function jumpButtons(mine,pidOf){
  return mine.filter(i=>i.start!=null).map(i=>{
    const t=Math.max(0,Math.floor(i.start));
    // A weak marker's start is an inference, as the bill page says.
    const said=/^(stated|floor_stated|floor_precise)$/.test(i.state||"")&&!i.inferred;
    const pid=pidOf(i);
    const kind=mine.length>1?`${(MEET_KIND[String(i.kind||"").toLowerCase()]||[kindTitle(i.kind)])[0]} `:"";
    return `<span class="mjump"><button type="button" class="jump" data-seek="${esc(pid)}|${t}" aria-label="Play ${
      esc(kind||"this bill ")}from ${hms(t)}">${icon("play")}${esc(kind)}${hms(t)}</button>${
      said?"":`<i class="approx">approximate</i>`}</span>`;}).join("");
}
function meetingLine(s,o,items){
  const mine=items.filter(i=>String(i.bill)===String(o.bill));
  const at=mine.map(i=>i.time).filter(Boolean).sort()[0]||"";
  const jumps=jumpButtons(mine,i=>meetingPid(s,i.video_id||s.video_id));
  const who="The committee";
  let what="";
  if(o.outcome==="voted")what=(o.votes||[]).map(a=>actSaid(a,who)).join("");
  else if(o.outcome==="scheduled")what="";
  else{
    const work=(o.kinds||[]).find(k=>/work session/i.test(k));
    what=(o.outcome==="heard"?signedSaid(o.signins):"")
      +(o.outcome==="worked"&&work?`<p class="mact">Taken up in a ${esc(String(work).toLowerCase())}, with no vote.</p>`:"")
      +(votedElsewhere(o.voted,s.date)?`<p class="mwhen">${votedElsewhere(o.voted,s.date)}</p>`
        :(o.outcome==="heard"||o.outcome==="no vote"?`<p class="mwhen">No vote at this meeting.</p>`:""));
  }
  return `<div class="mline"><span class="mkinds">${kindChips(o.kinds)}</span>${
    at?`<span class="mtime">${esc(clock(at))}</span>`:""}${jumps?`<span class="mjumps">${jumps}</span>`:""}</div>${what}`;
}
// A player's id: this day and this recording, so each recording of the day
// is its own player and a time on a card moves only the one it is in.
const meetingPid=(s,vid)=>`m${String(s.date||"").replace(/-/g,"")}_${String(vid||"").replace(/[^\w-]/g,"")}`;
// One player per recording of the day (item 6), in the order they are first
// named. What the recording is called once it plays: this committee, this
// day.
function meetingPlayers(s,items){
  const c=(PAGE&&PAGE.data)||{};
  const who=[c.chamber==="S"?"Senate":c.chamber==="H"?"House":"",c.name||""].filter(Boolean).join(" ")||"Committee";
  const vids=[...new Set(items.map(i=>i.video_id||"").concat(s.video_id||"").filter(Boolean))];
  if(!vids.length){
    if(items.some(i=>i.state==="candidates"))return `<p class="note">This committee was recorded on
      this day, and which of its recordings each meeting belongs to has not been established
      &mdash; a committee can sit in divisions that stream separately. The bill pages link the
      recordings each could be.</p>`;
    return s.ahead?"":`<p class="note">No recording of this day is on file.</p>`;
  }
  return vids.map(vid=>{
    const pid=meetingPid(s,vid);
    const timed=items.filter(i=>(i.video_id||s.video_id)===vid&&i.start!=null);
    const from=timed.length?Math.max(0,Math.floor(Math.min(...timed.map(i=>i.start)))):0;
    const kinds=[...new Set(items.filter(i=>(i.video_id||s.video_id)===vid).map(i=>String(i.kind||"").toLowerCase()))];
    return `<div class="player" data-player="${esc(pid)}">
      <button type="button" class="pstub" data-title="${esc(recTitle(who,s.date))}"
        data-embed="${esc(vid)}|${from}|${esc(pid)}"><span>${icon("play")}</span><span>Play the recording${
          timed.length?` from ${hms(from)}`:""}</span></button>
      <div class="pbar"><span class="pwho"><b>${esc(who)}</b> &middot; ${esc(dateWords(s.date,"long"))}${
        kinds.length?` &middot; ${esc(kinds.join(", "))}`:""}</span>
        <a href="https://www.youtube.com/watch?v=${esc(vid)}&t=${from}s" target="_blank"
          rel="noopener">On YouTube</a>
        <span class="tolnote">${timed.length?"Choose a time on a card to jump the recording there."
          :"Exact moments not found."}</span></div></div>`;}).join("");
}
// What changed at the meeting, in one sentence (item 12): what the committee
// voted, then what the other bills had.
function meetingSentence(s){
  const oc=s.outcomes||[];
  if(!oc.length)return "";
  if(s.ahead)return `The committee is scheduled to take up ${nBills(oc.length)} at this meeting.`;
  const voted=oc.filter(o=>o.outcome==="voted");
  const recs=voted.filter(o=>(o.votes||[]).some(a=>a.act==="report")).length;
  const studies=voted.filter(o=>(o.votes||[]).some(a=>a.act==="study report"));
  const kept=voted.filter(o=>(o.votes||[]).some(a=>a.act==="retained")).length;
  const rec=studies.filter(o=>(o.votes||[]).some(a=>a.act==="study report"&&a.said==="rec")).length;
  const did=[];
  if(recs)did.push(`voted its recommendation on ${nBills(recs)}`);
  if(studies.length)did.push(`voted its interim study report on ${nBills(studies.length)}${
    rec&&rec<studies.length?` (${rec} recommended for future legislation and ${studies.length-rec} not)`
    :rec?", recommending each for future legislation":", recommending none for future legislation"}`);
  if(kept)did.push(`retained ${nBills(kept)}`);
  const n=k=>oc.filter(o=>o.outcome===k).length;
  const had=[];
  if(n("heard"))had.push(`${nBills(n("heard"))} had ${n("heard")===1?"its":"their"} public hearing`);
  if(n("worked"))had.push(`${nBills(n("worked"))} ${n("worked")===1?"was":"were"} taken up in a work session`);
  if(n("no vote"))had.push(`${nBills(n("no vote"))} ${n("no vote")===1?"was":"were"} in executive session with no vote dated to it`);
  const lead=did.length?`At this meeting the committee ${joinList(did,"and")}`:"At this meeting";
  return `${lead}${did.length&&had.length?"; ":" "}${joinList(had,"and")}${had.length&&!did.length?", with no vote":""}.`
    .replace(/ \.$/,".");
}
// How many of the day's bills the committee voted on, for the folded entry.
const votedCount=s=>(s.outcomes||[]).filter(o=>o.outcome==="voted").length;
// `out`: a day past the twenty shown (A COMMITTEE'S LONG LISTS).
function meetingHtml(s,open,out){
  const items=s.items||[];
  const oc=s.outcomes&&s.outcomes.length?s.outcomes
    :[...new Set(items.map(i=>i.bill))].map(b=>({bill:b,kinds:[...new Set(items.filter(i=>i.bill===b).map(i=>i.kind))],outcome:s.ahead?"scheduled":""}));
  const slots=items.map(i=>i.time||"").filter(Boolean).sort();
  const span=!slots.length?"":slots[0]===slots[slots.length-1]?clock(slots[0])
    :`${clock(slots[0])}\u2013${clock(slots[slots.length-1])}`;
  const rooms=[...new Set(items.map(i=>i.venue||"").filter(Boolean))];
  const kinds=[...new Set(oc.flatMap(o=>o.kinds||[]).map(k=>String(k).toLowerCase()))];
  const bars=[...new Set(kinds.map(k=>(MEET_KIND[k]||["","k-other"])[1]||"k-other"))];
  const v=votedCount(s);
  const cards=oc.map(o=>{
    const it=items.find(i=>String(i.bill)===String(o.bill))||{};
    const b=idxRow({id:o.bill,year:it.year,term:it.term||s.term,n:it.n,title:it.title});
    return cardHtml(b,false,meetingLine(s,o,items));}).join("");
  return `<details class="cmeet${s.ahead?" ahead":""}${out?" unshown":""}" id="${esc(dayId(s.date))}"${open?" open":""}>
    <summary><span class="calmix" aria-hidden="true">${bars.map(c=>`<i class="${c}"></i>`).join("")}</span>
      <span class="cmwhen"><b>${esc(dateWords(s.date,"long"))}</b>${span?` <span class="cmtime">${esc(span)}</span>`:""}</span>
      <span class="cmcount">${nBills(oc.length)}${s.ahead?" scheduled":v?` &middot; <b>${v} voted on</b>`:" &middot; no votes"}${
        rooms.length===1?` &middot; ${esc(roomWords(rooms[0]))}`:""}</span>
      <span class="cmkinds">${kindChips(kinds)}</span><span class="cmcaret" aria-hidden="true"></span></summary>
    <div class="cmbody"><p class="cmsaid">${meetingSentence(Object.assign({},s,{outcomes:oc}))}</p>
      <div class="cmlay"><div class="cmplay">${meetingPlayers(s,items)}</div>
      <div class="cards">${cards}</div></div></div></details>`;
}

function renderCommitteeSessions(c){
  const ss=cmteSessions(c),t=pageTerm();
  if(!(c.sessions||[]).length)return `<p class="src fill">No day of this committee is
    on record. Committees that no longer meet keep their page so the bills they
    handled still have somewhere to point.</p>`;
  if(!ss.length)return `<p class="src fill">No day of this committee is on record in
    the ${esc(termDash(t))} term.</p>`;
  // A DAY STILL TO COME IS NOT ONE IT MET (the survey of 7 October 2026):
  // "56 days this committee met" counted 14 October 2026, booked ahead. The
  // build marks such a day `ahead`; it is listed, told as scheduled, and
  // counted apart.
  const met=ss.filter(s=>!s.ahead).length, ahead=ss.length-met;
  const pg=PAGE||{};
  const old=pg.msort==="old";
  const order=ss.slice().sort((a,b)=>old?String(a.date).localeCompare(String(b.date))
    :String(b.date).localeCompare(String(a.date)));
  // Open: the day the address names, or else the newest the committee met.
  const want=decodeURIComponent(location.hash.slice(1)||"");
  const named=order.find(s=>dayId(s.date)===want);
  const newest=ss.filter(s=>!s.ahead).map(s=>s.date).sort().pop();
  const isOpen=s=>(pg.mopen&&CMP.own(pg.mopen,dayId(s.date)))?pg.mopen[dayId(s.date)]
    :(named?s===named:s.date===newest);
  // Twenty, or as far as the day the address names (A COMMITTEE'S LONG LISTS),
  // and kept that far: the next drawing, or a later address naming a day
  // nearer the top, does not take the days back off.
  const cap=Math.max(pagedCap("mshow"),named?order.indexOf(named)+1:0);
  if(PAGE)PAGE.mshow=cap;
  return `<div class="bfilt msort"><label>Order
      <select data-pf="msort" aria-controls="pmeets"><option value="new"${old?"":" selected"}>Newest first</option>
      <option value="old"${old?" selected":""}>Oldest first</option></select></label></div>
    <p class="src"><b>${met.toLocaleString()} meeting${met===1?"":"s"}</b>${t?` in ${esc(termDash(t))}`:""}${
      ahead?`, and ${ahead.toLocaleString()} still to come`:""}, ${old?"the oldest":"the newest"} first.
      One entry a day, each kind of meeting in its color; opened, each bill&rsquo;s card says
      what happened to it at that meeting.</p>
    <div class="cmeets" id="pmeets">${order.map((s,i)=>meetingHtml(s,isOpen(s),i>=cap)).join("")}</div>${
      pagedMore("mshow","pmeets",Math.min(cap,order.length),order.length)}`;
}

// ========================================================== THE VIDEOS VIEW
/* A BODY'S RECORDINGS AS ONE PLAYER AND ITS PLAYLIST (the owner, 26 October
   2026: "Committee pages should have a videos tab that essentially compiles
   the youtube playlist of that committee's meetings in a structured table
   with the date, list of bills, and other pertinent information that can fit
   in a relatively compact table. The embedded player could potentially take
   up most of the tab, and the other videos persist in a scrollable playlist
   on the right side, with the most recent entry in the playlist as the
   default. Same goes for session days, or study committees, commissions,
   etc"). One renderer for every page whose body is livestreamed: a
   committee's Videos tab (renderCommitteeVideos), a chamber's
   (/session/house and /session/senate) and a study or statutory committee's
   Videos tab, the last two drawn from the JSON their pages carry
   (staticVideos).

   o:     {who, what, key, heading, level, rows, chosen, href(id), pid(row), source}
          who is the player's bar ("Senate Finance", "The House"), what the
          same in a sentence ("Recording of the House, ..."), where it
          differs; key the term or the page, so a list drawn again for the
          same keeps its place;
          level the list's heading's, 2 where nothing above it on the page is
          an h2 (a chamber's), or else 3.
   a row: {id, date, began, seconds, kinds (chips' HTML), line (text),
          detail (HTML, or a function that gives it)}

   THE PLAYER IS THE SITE'S STILL. Nothing loads from YouTube -- no
   thumbnail, no frame, no script -- until a person presses Play (the privacy
   page's promise), and the one handler that plays every other recording
   plays this one. It starts at 0: a bill's moment is a button of its own
   (jumpButtons), the Meetings tab's own, so a moment is shown only as the
   record has it -- a stated boundary plain, an inferred one "approximate".

   ONE CAPTION UNDER THE PLAYER (the manager's review of 26 October 2026,
   5): "Senate Finance · May 12, 2026 · 12:58 PM · 1 h 49 min · On YouTube",
   with the outside-link mark app.css gives every link that leaves the
   site. A start or a length the index does not have is left out with its
   separator (the owner's fix S9): never a lone dot, never a dot at the end
   of a line.

   THE LIST IS ROWS OF LINKS, each to its own address (#v-<id>), the chosen
   one aria-current and marked by a bar as well as its colour (review, 7),
   in the document after what plays and what it covers, which is the Tab
   order. Beside the player on a wide screen, as tall as the player and
   scrolling inside.

   ON A PHONE, A PLAYLIST AS YOUTUBE'S IS (the owner, 29 October 2026: "the
   player stays at the top (sticky) while the list of recordings scrolls
   beneath it"). The player and its caption stay at the top of the window,
   under the tab strip that stays there already (.rhead ~ .tabs), and what
   the recording covers and then every recording of the term scroll on the
   page beneath it: the whole list, where it had been the newest twenty and a
   button for the rest, since the list is now what the page scrolls through
   under what plays. House Finance's 106 rows are drawn in a few milliseconds
   (measured 29 October 2026), so nothing is drawn later. Still no box that
   scrolls inside a page that scrolls (review, 6): the page is what scrolls.
   How far down the strip and the player reach is measured (vwStick), so a
   row, a bill or a moment the keyboard moves to is scrolled clear of them
   and never left under the player. */
// The bills under the player, on a phone, the first few and a button for
// the rest (cmteVideoDetail), as YouTube folds a description.
const VW_BILLS=6;
// The view on this page, for choosing a row in it: one a page.
let VVIEW=null;
const VVIEWS={};
// "1 h 49 min", "36 min": a recording's length to the nearest minute, and
// never under one.
function vwLength(s){
  const m=Math.max(1,Math.round((Number(s)||0)/60));
  return m>=60?`${Math.floor(m/60)} h${m%60?` ${m%60} min`:""}`:`${m} min`;
}
/* THE DOT GOES WITH THE PART AFTER IT (the owner's fix S9, as a card's
   byline has it in app.css). Parts (HTML) joined by the middle dot the eye
   reads and the comma a screen reader says: each part after the first is
   drawn with its dot at its head, held to it by a no-break space, so a line
   breaks before a dot and never after one -- at 390px the caption had ended
   "Senate Finance · May 5, 2026 · 1:28 PM ·" over "1 h 15 min", and at 1280
   House Commerce's its length and a dot over "On YouTube". A part that is
   not there is left out with its dot: never a lone one. */
const vwJoin=parts=>parts.filter(Boolean).map((p,i)=>i?`<span class="sr">,</span> <span class="vwi"><span aria-hidden="true">&middot;&nbsp;</span>${p}</span>`:p).join("");
// When it began and how long it ran, each only where the index says it.
const vwWhen=r=>[r.began?clock(r.began):"",r.seconds?vwLength(r.seconds):""].filter(Boolean);
// A row may carry its own `video` (the YouTube id where its own id is a row's),
// `who`, `what`, `from` (the second the player opens at) and `playText`: a
// bill's sittings share recordings and each opens at its own moment.
function vwPlayer(o,r){
  const pid=o.pid(r), day=dateWords(r.date), who=r.who||o.who, what=r.what||o.what||who;
  const vid=r.video||r.id, from=Math.max(0,Math.floor(r.from||0));
  // A date, a time, a length or "On YouTube" is not broken across two lines
  // (.vwcap .vwi): at 390px the link broke between its two words.
  const cap=vwJoin([`<b>${esc(who)}</b>`,...[day,...vwWhen(r)].map(esc),
    `<a href="https://www.youtube.com/watch?v=${esc(vid)}${from?`&t=${from}s`:""}" target="_blank" rel="noopener">On YouTube</a>`]);
  return `<div class="player vwplay" data-player="${esc(pid)}"><button type="button" class="pstub"`
    +` data-title="${esc(recTitle(what,r.date))}" aria-label="${esc(`Play the recording of ${what}, ${day}`)}"`
    +` data-embed="${esc(vid)}|${from}|${esc(pid)}"><span>${icon("play")}</span><span>${esc(r.playText||"Play the recording")}</span></button>`
    // A bill's view (o.bare) draws no caption: its row says it (hearingView).
    +(o.bare?"":`<div class="pbar vwcap"><p>${cap}</p></div>`)+`</div>`;
}
const vwDetail=r=>typeof r.detail==="function"?r.detail():String(r.detail||"");
// A row's second line is text, or its parts, which take the middle dot.
function vwLine(l){
  const t=Array.isArray(l)?vwJoin(l.filter(Boolean).map(esc)):esc(l||"");
  return t?`<span class="vwl">${t}</span>`:"";
}
/* A ROW IS TWO LINES (the review of 29 October 2026, "a relatively compact
   table"): the date, and beside it how many bills ("Oct 14, 2026 · 26
   bills"), with when it began and how long it ran; under them its kinds,
   then its first bills, cut short with an ellipsis where they do not fit. The
   kinds had pushed the bills onto a third line, rows of 90px, and House
   Finance's list showed five of its 106 beside the player at 1280. The count
   is on the first line so that the cut never takes it; every bill is under
   the player once the row is chosen, and the row's whole text is its name to
   a screen reader. */
function vwRow(o,r){
  const when=vwWhen(r), line=vwLine(r.line);
  return `<li><a class="vwrow" href="${esc(o.href(r.id))}" data-vwpick="${
      esc(r.id)}"${r.id===o.chosen?' aria-current="true"':""}><span class="vwd">${
    vwJoin([esc(dateWords(r.date)),r.count?`<span class="vwn">${esc(r.count)}</span>`:""])}</span>${
    when.length?`<span class="vwt"><span class="sr">, </span>${vwJoin(when.map(esc))}</span>`:""}${
    r.kinds||line?`<span class="vwb"><span class="sr">, </span>${r.kinds||""}${r.kinds&&line?" ":""}${
      line}</span>`:""}</a></li>`;
}
function videoView(o){
  const rows=o.rows||[];
  if(!rows.length)return "";
  const on=rows.find(r=>r.id===o.chosen)||rows[0];
  o.chosen=on.id;
  VVIEW=o;
  if(o.key)VVIEWS[o.key]=o;
  // THE SKIP LINK COMES STRAIGHT AFTER THE PLAYER AND ITS CAPTION, before
  // what the recording covers: after it, as it stood, a keyboard passed House
  // Commerce's 37 bills and their moments -- 63 stops -- to reach the link
  // that was to spare them, and again after every row chosen, which puts the
  // keyboard back on Play (the review of 29 October 2026). Play, On YouTube,
  // this, then the detail, then the rows.
  const lv=o.level===2?2:3;
  // THE LIVE STRIP'S PLACE (the live layer's design, approved; the manager,
  // 29 October 2026): the first thing in the band that stays at the top on a
  // phone, empty and hidden, so it is no height at all. The live layer's
  // live.js fills it ("House Finance is live now · Watch") and draws it with
  // its own .lv-strip rules, only on the Videos tab and only once the live
  // card has scrolled away; nothing here writes or styles it.
  return `<div class="vw" data-vwkey="${esc(o.key||"")}"><div class="vwmain"><div class="lv-strip" hidden></div>${vwPlayer(o,on)}`
    +'<p class="vwsay sr" role="status" aria-live="polite"></p>'
    +`<a class="vwskip" href="${esc(location.pathname+location.search)}#vwlist" data-vwskip>Skip to the list of recordings</a></div>`
    +`<div class="vwdet"><div class="vwdetin">${vwDetail(on)}</div></div>`
    +`<div class="vwside"><div class="vwin"><h${lv} class="vwh" id="vwh">${esc(o.heading)}</h${lv}>`
    +`<ol class="vwlist" id="vwlist" aria-labelledby="vwh">${rows.map(r=>vwRow(o,r)).join("")}</ol>`
    +"</div></div>"
    +(o.source?`<p class="src vwsrc">${o.source}</p>`:"")+"</div>";
}
// The chosen row in view INSIDE its list, the least that shows it, and never
// by scrollIntoView, which would move the page as well. A list that does not
// scroll (a phone's) is left alone. A row is measured from the list's top:
// the list is the rows' offsetParent (app.css, .vwlist{position:relative}),
// and where it is not, the list's own offset is taken off.
function vwListShow(a){
  const list=a&&a.closest(".vwlist"), li=a&&a.closest("li");
  if(!list||!li||list.scrollHeight<=list.clientHeight)return;
  const top=li.offsetParent===list?li.offsetTop:li.offsetTop-list.offsetTop, end=top+li.offsetHeight;
  if(top<list.scrollTop)list.scrollTop=top;
  else if(end>list.scrollTop+list.clientHeight)list.scrollTop=end-list.clientHeight;
}
/* CHOOSING A ROW (a plain click, or Return on it; a click with a key held or
   the middle button opens the row's own address in a new tab). Everything
   changes in place -- the row marked, the player, its caption and what is
   under it -- and nothing else is drawn again, so the list keeps its place.
   The address becomes the row's (replaceState: no history entry a row).

   BEFORE ANYONE HAS PRESSED PLAY in this view the still becomes the chosen
   recording's still, nothing is asked of YouTube, and the keyboard goes to
   Play, whose name says what was chosen, so one more Return plays it. ONCE
   A FRAME IS OPEN, the reader has pressed Play here, and choosing a row is
   choosing what plays: the new still is pressed through the one handler,
   which builds the frame, the status line says so, and the keyboard stays on
   the row to choose again. The player is brought into view either way.

   ON A PHONE the player stays at the top already (vwPinned), so it is what
   it covers that is brought into view: chosen before a first press, the page
   goes back up to the recording's bills and their moments, just under the
   player, as YouTube opens a recording's description; once something plays,
   the list stays where it is, the keyboard on the row, to choose again. */
function vwChoose(a){
  const box=a.closest(".vw"), o=(box&&box.dataset&&VVIEWS[box.dataset.vwkey])||VVIEW;
  const r=o&&box&&o.rows.find(x=>x.id===a.dataset.vwpick);
  if(!r)return;
  const playing=!!box.querySelector(".vwplay iframe");
  // THE ROW THAT IS PLAYING, pressed again, goes on playing: a new frame
  // over it would start the recording over from its beginning. It is only
  // brought into view, and the address named it, as a row pressed does --
  // one that had arrived naming a recording not on file still named that.
  if(playing&&r.id===o.chosen){
    try{history.replaceState(history.state,"",o.href(r.id));}catch(_){}
    addressed();
    if(!vwPinned(box))box.querySelector(".vwplay").scrollIntoView({block:"nearest"});
    return;}
  o.chosen=r.id;
  if(o.onChoose)o.onChoose(r.id);
  // Chosen here, so the address it is about to name is not an arrival
  // (showVideo) to be landed on again.
  vwTried=vwLanded=r.id;
  box.querySelectorAll(".vwlist a[aria-current]").forEach(x=>x.removeAttribute("aria-current"));
  a.setAttribute("aria-current","true");
  const old=box.querySelector(".vwplay");
  old.insertAdjacentHTML("beforebegin",vwPlayer(o,r));
  old.remove();
  box.querySelector(".vwdetin").innerHTML=vwDetail(r);
  try{history.replaceState(history.state,"",o.href(r.id));}catch(_){}
  addressed();
  const player=box.querySelector(".vwplay"), stub=player.querySelector(".pstub"),
    say=box.querySelector(".vwsay");
  if(say)say.textContent="";
  if(playing){
    stub.click();
    if(say)say.textContent=`Playing: ${dateWords(r.date)}`;
  }else stub.focus({preventScroll:true});
  if(!vwPinned(box)){player.scrollIntoView({block:"nearest"});return;}
  vwStick();
  const det=box.querySelector(".vwdet");
  if(!playing&&det&&det.getBoundingClientRect().top<vwUnder(box))det.scrollIntoView({block:"start"});
}
/* THE PLAYER THAT STAYS, MEASURED. On a phone the player and its caption
   (.vwmain) stay at the top of the window, under the page's tab strip where
   that strip stays too (.rhead ~ .tabs, 45px at 390px; it can wrap). How far
   down the two reach is written on the view, --vwtop (the strip's foot, where
   the player sticks) and --vwstick (the player's foot), and app.css keeps
   every row, bill and moment that far from the top when it is scrolled to:
   a keyboard moving down the list, or back up it, never has its place under
   the player. Measured again whenever either changes size.

   AND ONLY WHERE IT LEAVES THE LIST ROOM (the review of 29 October 2026,
   1). Stuck at every width below 60em whatever the height, the strip, the
   player and its caption were 517px of a phone held sideways (844 by 390),
   and 548 of a 900 by 600 window, and the list went out of sight under
   them: no row the keyboard reached there was in view. The view is marked
   [data-vwpin], which app.css's sticky rule asks for, only where the three
   take at most VW_PIN_SHARE of the window's height -- 37% of a 390 by 844
   phone, 56% of a small one (375 by 548) with its browser's bars showing,
   46% of a 768 by 1024 tablet (measured on House Finance, 29 October 2026);
   elsewhere the player scrolls with the page, as it did before. The height
   is the document's, which on a phone is the window with the browser's
   bars showing, so the bars folding away as the page scrolls do not pin and
   unpin the player under the reader's thumb. */
const VW_PIN_SHARE=0.6;
const vwPinned=box=>{const m=box&&box.querySelector(".vwmain");
  return !!m&&getComputedStyle(m).position==="sticky";};
// The strip above the view's pane, where it stays at the top of the window.
function vwStrip(box){
  const pane=box.closest("[role=tabpanel]");
  const tab=pane&&document.getElementById(pane.getAttribute("aria-labelledby")||"");
  const strip=tab&&tab.closest("[role=tablist]");
  return strip&&getComputedStyle(strip).position==="sticky"?strip:null;
}
// Where what stays at the top of the window ends: the player's foot while
// it stays, or else the strip's, where the strip stays.
const vwUnder=box=>{
  const m=vwPinned(box)?box.querySelector(".vwmain"):vwStrip(box);
  return m?m.getBoundingClientRect().bottom:0;};
const vwRoom=()=>document.documentElement.clientHeight||window.innerHeight||0;
let VW_SEEN=null, VW_WATCHED=[];
function vwStick(){
  document.querySelectorAll(".vw").forEach(box=>{
    const main=box.querySelector(".vwmain"), strip=vwStrip(box);
    const top=strip?Math.ceil(strip.getBoundingClientRect().height):0;
    const band=top+Math.ceil(main?main.getBoundingClientRect().height:0);
    const pin=!!main&&band<=vwRoom()*VW_PIN_SHARE;
    if(pin)box.setAttribute("data-vwpin","");else box.removeAttribute("data-vwpin");
    box.style.setProperty("--vwtop",`${top}px`);
    // What is under the player is kept clear of its foot where it stays,
    // and of the strip's where it does not.
    box.style.setProperty("--vwstick",`${pin?band:top}px`);
    // Watched for a change of size, and only watched afresh when they are
    // other elements: watching starts with a report, which runs this again.
    const els=[main,strip].filter(Boolean);
    if(typeof ResizeObserver==="undefined"||(els.length===VW_WATCHED.length&&els.every((x,i)=>x===VW_WATCHED[i])))return;
    VW_SEEN=VW_SEEN||new ResizeObserver(()=>vwStick());
    VW_SEEN.disconnect();
    els.forEach(el=>VW_SEEN.observe(el));
    VW_WATCHED=els;
  });
  vwEdge();
}
/* THE STAYING PLAYER'S FOOT (the review of 29 October 2026, 7): rows went
   under the caption with nothing to say the player was a layer over them.
   The view is marked [data-vwstuck], which draws a rule and a shadow at the
   band's foot (app.css), once it has gone up past the strip's foot -- the
   player is then held there over what scrolls -- and not while the player
   rests where it stands, which needs no line under it. Read once a frame
   while the page scrolls. */
function vwEdge(){
  document.querySelectorAll(".vw").forEach(box=>{
    const top=parseFloat(box.style.getPropertyValue("--vwtop"))||0;
    const stuck=box.hasAttribute("data-vwpin")&&vwPinned(box)&&box.getBoundingClientRect().top<top-1;
    if(stuck)box.setAttribute("data-vwstuck","");else box.removeAttribute("data-vwstuck");
  });
}
let vwEdgeAsked=false;
window.addEventListener("scroll",()=>{
  if(vwEdgeAsked)return;
  vwEdgeAsked=true;
  requestAnimationFrame(()=>{vwEdgeAsked=false;vwEdge();});
},{passive:true});
window.addEventListener("resize",()=>vwStick());
// AND WHERE THE BROWSER'S OWN SCROLLING LEAVES IT THERE: the focus, once
// moved, is put clear of the player. Chromium keeps scroll-margin for
// scrollIntoView and not for the Tab key: going back up House Finance's list
// with Shift+Tab at 390px, 31 rows of 40 came to rest under the player with
// app.css's margin alone, and none with this (measured 29 October 2026).
// Where the player does not stay (a wide screen, or a window too short for
// it), what stays is the strip, and the focus is put clear of that.
// And to where the player's foot comes to rest, not where it is: Shift+Tab
// back into a short list from below has the end of the view pushing the
// staying player up, and a scroll up lets it drop back to --vwstick, over
// the row just put clear of it (ss57's 19 rows at 390px, the review of 30
// October 2026).
document.addEventListener("focusin",e=>{
  const t=e.target, box=t&&t.closest&&t.closest(".vw");
  if(!box||t.closest(".vwmain"))return;
  requestAnimationFrame(()=>{
    const under=vwUnder(box), top=t.getBoundingClientRect().top;
    const rest=vwPinned(box)?parseFloat(box.style.getPropertyValue("--vwstick"))||0:0;
    const clear=Math.max(under,rest);
    if(under>0&&top<clear)window.scrollBy(0,top-clear-8);
  });
});
document.addEventListener("click",e=>{
  const t=e.target&&e.target.closest?e.target:null;
  if(!t||e.defaultPrevented)return;
  const pick=t.closest("a[data-vwpick]");
  if(pick){
    if(e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    e.preventDefault();vwChoose(pick);return;}
  // The rest of a recording's bills on a phone, and the keyboard on the
  // first it brought.
  const all=t.closest("[data-vwall]");
  if(all){
    const list=document.getElementById(all.getAttribute("aria-controls"));
    const first=list&&list.querySelector(".vwrest a");
    if(list)list.classList.add("vwopen");
    all.remove();
    if(first)first.focus();
    return;}
  // Past what is under the player, to the row that is chosen.
  const skip=t.closest("a[data-vwskip]");
  if(skip){
    const on=document.querySelector('.vwlist a[aria-current="true"]')||document.querySelector(".vwlist a");
    if(on){e.preventDefault();on.focus();vwListShow(on);}
    return;}
});

// ------------------------------------------------- a committee's Videos tab
// THE TERM'S RECORDINGS, newest first: build_committees' `recordings` (THE
// VIDEOS TAB'S LIST), each a bill row's or one the committee's own title
// names on its channel. Each one's bills, kinds and moments are the page's
// own items that name it, so nothing more is fetched.
const cmteRecordings=c=>(c.recordings||[]).filter(r=>r.term===pageTerm());
// "HB 1042", without the "-FN-LOCAL" the record carries, and on one line.
const vwBill=i=>String(i.n||i.bill||"").replace(/-.*$/,"").replace(/ /g,"\u00a0");
// The kinds of meeting, in the Meetings tab's words and colours (review, 2).
const vwKinds=items=>[...new Set(items.map(i=>String(i.kind||"").trim().toLowerCase()).filter(Boolean))];
// A meeting of this committee on the recording's day, as the Meetings tab
// has it: the address of that day there, which works in a new tab and as a
// copied link.
const vwDayHref=(c,date)=>`/committee/${encodeURIComponent(c.code)}/sessions#${dayId(date)}`;
function cmteVideoRows(c){
  const by=new Map(), met=new Map();
  (c.sessions||[]).forEach(s=>{
    if(!s.ahead)met.set(s.date,s);
    (s.items||[]).forEach(i=>{
      if(!i.video_id)return;
      if(!by.has(i.video_id))by.set(i.video_id,{s,items:[]});
      by.get(i.video_id).items.push(i);
    });
  });
  return cmteRecordings(c).map(r=>{
    const got=by.get(r.id), items=got?got.items:[], day=got?got.s:met.get(r.date)||null;
    // NO BILL TIED TO IT: where the committee's meeting that day is in no
    // other recording, that meeting's kind is the Calendar's for it, and is
    // shown (review, 3); where nothing is known, nothing is.
    const kinds=items.length?vwKinds(items)
      :day&&!(day.items||[]).some(i=>i.video_id)?vwKinds(day.items||[]):[];
    // A space between chips, so their names are not run together when read.
    const chips=kinds.map(k=>kindChips([k])).concat(r.label?[chip(r.label,"calkind k-other")]:[]).join(" ");
    const bills=[...new Set(items.map(vwBill))];
    // The count beside the date, the numbers after the kinds (vwRow), so a
    // line cut short loses numbers and never the count.
    const count=bills.length?nBills(bills.length):"";
    const line=bills.length?`${bills.slice(0,3).join(", ")}${
      bills.length>3?` and ${(bills.length-3).toLocaleString()} more`:""}`:"";
    return {id:r.id,date:r.date,began:r.began,seconds:r.seconds,kinds:chips,count,line,
            detail:()=>cmteVideoDetail(c,r,items,day,chips)};
  });
}
/* WHAT IS UNDER THE PLAYER, the recording's description (the owner, 29
   October 2026: "under the player, list the bills it covers, each with its
   moment button ... that jumps the player there", "the bill number then its
   moment"): its kinds as the Meetings tab's chips and its room; how many
   bills the docket ties to it, and how its times are used, in the Meetings
   tab's own words; then a line a bill in the order the recording reaches
   them -- the number, then its moments, the Meetings tab's own buttons
   (jumpButtons) with "approximate" where a moment is inferred, then its title
   in smaller type under them. It had been the number, then the title, then
   the moments on a line of their own under it: the times, which are what
   the list is for, were the last thing on each bill. A bill with no moment
   is its number and title. Where the docket ties none, that, once and
   plainly (review, 3); and the way to the meeting on the Meetings tab, where
   the committee had one that day. */
// WHAT THE COMMITTEE DID TO A BILL AT THE MEETING A RECORDING IS OF (the
// owner, 8 November 2026): the chip of what it voted that day and the vote as
// counted, beside the bill's moments. Only a vote the docket dates to this
// meeting (outcome "voted", committee_acts.at_meeting), never one of another
// day; a hearing, or a bill the committee did not vote that day, has none.
// The chip is a bill's Reports tab's (recChip), with the tally in it as the
// home page's Latest activity carries it.
function actChip(a){
  const t=tallyOf(a);
  if(a.act==="report")return a.recommendation?recChip(a.recommendation,t):"";
  if(a.act==="study report"){
    // As the home page's chip says it: the report's own words, the head where
    // its row states none of the three.
    const word=Object.prototype.hasOwnProperty.call(STUDY_SAID,a.said||"")&&STUDY_SAID[a.said]||WORDBOOK.study_report.head;
    return tallyWhole(chip(titleWords(word)+(t?` (${t})`:""),
      `cstat ${KIND[a.said==="rec"?"law":a.said==="not"?"done":""]||""}`.trim()));
  }
  return chip("Retained",`cstat ${KIND.active||""}`.trim());
}
function meetingOutcomeChips(day,bill){
  const o=((day&&day.outcomes)||[]).find(x=>String(x.bill)===String(bill));
  return o&&o.outcome==="voted"?(o.votes||[]).map(actChip).filter(Boolean).join(" "):"";
}
function cmteVideoDetail(c,r,items,day,chips){
  const pid=meetingPid({date:r.date},r.id);
  const rooms=[...new Set(items.map(i=>i.venue||"").filter(Boolean))];
  const facts=[chips?`<span class="vwchips">${chips}</span>`:"",rooms.length===1?esc(roomWords(rooms[0])):""].filter(Boolean);
  const out=[facts.length?`<p class="vwkinds">${facts.join(" ")}</p>`:""];
  if(items.length){
    // In the order the recording reaches them, by each bill's first moment;
    // a bill with none after those, in the docket's order.
    const at=b=>Math.min(...items.filter(i=>String(i.bill)===b&&i.start!=null).map(i=>+i.start));
    const order=[...new Set(items.map(i=>String(i.bill)))].map((b,k)=>[b,k,at(b)])
      .sort((x,y)=>(x[2]===y[2]?0:x[2]<y[2]?-1:1)||x[1]-y[1]).map(x=>x[0]);
    const timed=items.some(i=>i.start!=null);
    out.push(`<p class="vwlead">The docket ties ${nBills(order.length)} to this recording.${
      // A recording with no moment marked in it says what a bill's own player
      // says, "(exact moment not found)" (the owner's words of 25 October
      // 2026; the cohesion audit of 30 October, I-11).
      timed?" Choose a time to jump the recording there.":" Exact moments not found."}</p>`);
    // ON A PHONE, THE FIRST FEW AND A BUTTON FOR THE REST, as YouTube folds
    // a description: House Commerce's 26 bills were 2,500px between the
    // player and the playlist at 390px. Every one is in the page, on a wide
    // screen and on paper.
    out.push(`<ol class="vwbills" id="vwbills">${order.map((b,k)=>{
      const mine=items.filter(i=>String(i.bill)===b), it=mine[0];
      const href=it.year?`bill/${esc(it.year)}/${esc(b.toLowerCase())}`:esc(billHref(b));
      const jumps=jumpButtons(mine,()=>pid);
      const did=meetingOutcomeChips(day,b);
      // The number, its moments and its outcome chip on ONE line (.vwmom),
      // the title under them: the chip had wrapped onto a line of its own at
      // the right (the owner, 10 November 2026).
      const mom=(jumps?`<span class="mjumps">${jumps}</span>`:"")+(did?`<span class="vwout">${did}</span>`:"");
      return `<li${k>=VW_BILLS?' class="vwrest"':""}><a class="vwbn" href="${href}">${esc(it.n||b)}</a>${
        mom?`<span class="vwmom">${mom}</span>`:""}${
        it.title?`<span class="vwbt">${esc(it.title)}</span>`:""}</li>`;}).join("")}</ol>${
      order.length>VW_BILLS?`<button type="button" class="discl pgmore vwall" data-vwall="bills" aria-controls="vwbills">Show all ${
        order.length.toLocaleString()} bills</button>`:""}`);
  }else{
    // THE DAY'S BILLS WHOSE RECORDING IS NOT ESTABLISHED: the docket lists
    // them, and which of the day's recordings each is in is not known -- a
    // committee sitting in divisions that stream apart (House Finance), or a
    // day the clock could not tell its recordings apart. Said as the Meetings
    // tab says it of that day (meetingPlayers), where "The docket ties no
    // bill" read as if no bill was before it: House Public Works and
    // Highways' only recording of 5 May 2021, a four-bill public hearing (the
    // review of 29 October 2026; 103 recordings).
    const open=day?[...new Set((day.items||[]).filter(i=>!i.video_id&&i.state==="candidates").map(i=>String(i.bill)))]:[];
    out.push(open.length?`<p class="vwnone">${nBills(open.length)} ${open.length===1?"was":"were"} before the committee that day; which of its recordings ${
      open.length===1?"it is":"each is"} in has not been established.</p>`
      :`<p class="vwnone">The docket ties no bill to this recording.</p>`);
  }
  if(day)out.push(`<p class="src vwlinks"><a href="${esc(vwDayHref(c,day.date))}" data-vwday="${
    esc(day.date)}">${items.length?"What the committee did at this meeting":"This committee&rsquo;s meeting that day"}</a></p>`);
  return out.join("");
}
function renderCommitteeVideos(c){
  const t=pageTerm(), rows=cmteVideoRows(c);
  if(!rows.length)return `<p class="src fill">No recording of this committee from ${
    esc(termDash(t))} is on file.${t&&t<="2019-2020"?" "+STREAM_BEGIN_SAID:""}</p>`;
  const ch=c.chamber==="S"?"Senate":c.chamber==="H"?"House":"";
  const want=PAGE&&PAGE.vid, chosen=rows.some(r=>r.id===want)?want:rows[0].id;
  // What the page asks for is what is drawn: another term's recording, or
  // none, gives way to this term's newest (vwPaneKept reads it).
  if(PAGE)PAGE.vid=chosen;
  return videoView({who:[ch,c.name||""].filter(Boolean).join(" ")||"Committee",key:`${c.code}|${t}`,
    heading:`${rows.length.toLocaleString()} recording${rows.length===1?"":"s"} in ${termDash(t)}`,
    rows,chosen,
    href:id=>`/committee/${encodeURIComponent(c.code)}/videos#v-${id}`,
    pid:r=>meetingPid({date:r.date},r.id),
    onChoose:id=>{if(PAGE)PAGE.vid=id;},
    source:"The recordings are the General Court&rsquo;s own, from its House and Senate YouTube "
      +"channels; which bills each covers is from its docket."});
}
// THE VIDEOS TAB TURNED TO AGAIN shows the recording the reader had chosen
// there (PAGE.vid), and the address names it, as it did when it was chosen:
// it named the tab alone, so Share, a copied link or a reload opened on the
// newest and not on what was shown (the review of 29 October 2026). The
// term's newest, which the tab's own address opens on, is left unnamed; a
// recording of another term is not this term's tab's.
function vwBackTo(){
  if(!PAGE||PAGE.kind!=="committee"||PAGE_TAB!==COMMITTEE_TABS.videos||!PAGE.data||!PAGE.vid)return;
  const rows=cmteRecordings(PAGE.data);
  if(!rows.length||rows[0].id===PAGE.vid||!rows.some(r=>r.id===PAGE.vid))return;
  try{history.replaceState(history.state,"",location.pathname+location.search+"#v-"+PAGE.vid);}catch(_){}
  addressed();
  // Already chosen: not an arrival (showVideo) to be scrolled to.
  vwTried=vwLanded=PAGE.vid;
}
// A meeting's link under the player, pressed: the Meetings tab, opened at
// that day (showDay), with its address in the bar.
// And the head's "Videos tab", pressed: that tab, on the recording it names
// (showVideo), as the address would open it.
document.addEventListener("click",e=>{
  const a=e.target&&e.target.closest&&e.target.closest("a[data-vwday],a[data-vwgo]");
  if(!a||!PAGE||e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  e.preventDefault();
  try{history.replaceState(history.state,"",a.getAttribute("href"));}catch(_){}
  addressed();
  if(a.dataset.vwgo!==undefined){vwTried=vwLanded="";showVideo();return;}
  PAGE_TAB=COMMITTEE_TABS.sessions;
  dayLanded="";
  renderPage();
});

// ------------------------------------- a page that carries its own recordings
/* A STUDY OR STATUTORY COMMITTEE'S VIDEOS TAB (build_study_committees,
   videos_html) and a chamber's (build_full_sessions) carry their rows as
   JSON in the page, under a slot [data-vwview] naming it; this draws the
   view there when the page loads. Without script the slot keeps its one
   line, and each meeting or day keeps its own player. The address can name
   a recording (#v-<id>), which is then the one chosen, and the view is
   brought into view. */
// A study committee's rows: the room and the kind of meeting under the day,
// and under the player the time it was set for where the recording's own
// start is not known, and the way to the meeting on the Meetings tab and on
// the Calendar.
function studyVideoRows(d){
  return (d.rows||[]).map(r=>({id:r.id,date:r.date,began:r.began,seconds:r.seconds,
    line:[r.venue,r.type],
    detail:()=>{
      const facts=[r.venue,r.type,!r.began&&r.time?`Set for ${clock(r.time)}`:""].filter(Boolean);
      const links=[`<a href="${esc(`${d.path}#${r.anchor}`)}" data-ssgo>This meeting</a>`]
        .concat(r.calendar?[`<a href="${esc(r.calendar)}">This meeting on the Calendar</a>`]:[]);
      return (facts.length?`<p class="vwkinds">${vwJoin(facts.map(esc))}</p>`:"")
        +`<p class="src vwlinks">${vwJoin(links)}</p>`;}}));
}
// A CHAMBER'S SESSION DAYS (build_full_sessions, videos_json): a row a
// recording, newest first, its line the day's counts and not its bills (the
// person, 10 October 2026), and under the player what the chamber did that
// day, its full page and its journal, as the day's entry on Session Days says
// them.
const vwPlural=(n,w)=>`${Number(n).toLocaleString()} ${w}${Number(n)===1?"":"s"}`;
const vwJournal=j=>{const m=/^(HJ|SJ)\s*0*(\d+)/.exec(String(j||""));
  return m?`${m[1]==="HJ"?"House":"Senate"} Journal ${m[2]}`:String(j||"");};
function chamberRows(d){
  const rows=[];
  (d.days||[]).slice().sort((a,b)=>String(b.date).localeCompare(String(a.date))).forEach(day=>{
    const c=day.counts||{};
    (day.recordings||(day.videos||[]).map(id=>({id}))).forEach(r=>rows.push({
      id:r.id,date:day.date,began:r.began,seconds:r.seconds,
      line:[c.bills?vwPlural(c.bills,"bill"):"",c.roll_calls?vwPlural(c.roll_calls,"roll call"):""],
      detail:()=>(day.summary?`<p class="cmsaid">${esc(day.summary)}</p>`:"")
        +`<p class="src vwlinks">${vwJoin([`<a class="daylink" href="session/${esc(d.body)}/${esc(day.date)}">The full session day</a>`,
          day.journal_url?`<a href="${esc(day.journal_url)}">${esc(vwJournal(day.journal))} (PDF)</a>`:""])}</p>`}));
  });
  return rows;
}
// The view each kind of page draws from its JSON.
const VW_STATIC={
  // `what`, the committee in a sentence, is the build's (build_study_committees,
  // named): "the Fiscal Committee", and "Administrative Rules", a name that
  // names no body, bare.
  study:d=>{const rows=studyVideoRows(d), n=rows.length;
    return {who:d.who,what:d.what||d.who,key:`ss|${d.key}`,rows,
      heading:`${n.toLocaleString()} recording${n===1?"":"s"}, newest first`,
      href:id=>`${d.path}/videos#v-${id}`,pid:r=>`v${String(r.date).replace(/-/g,"")}_${r.id}`,
      source:"The recordings are the General Court&rsquo;s own, from its House and Senate YouTube channels."};},
  // The chamber's page has its h1 and no h2 above the tab (build_full_sessions,
  // page_head): the list's heading is an h2, where an h3 skipped a level.
  chamber:d=>{const rows=chamberRows(d), n=rows.length, word=d.body==="S"?"Senate":"House";
    const q=d.term&&d.term!==d.latest?`?term=${d.term}`:"";
    return {who:`The ${word}`,what:`the ${word}`,key:`${d.body}|${d.term}`,rows,level:2,
      heading:`${n.toLocaleString()} recording${n===1?"":"s"} in ${termDash(d.term)}`,
      href:id=>`/session/${d.slug}/videos${q}#v-${id}`,pid:r=>`v${String(r.date).replace(/-/g,"")}_${r.id}`,
      empty:`No recording of the ${word}&rsquo;s session days in ${esc(termDash(d.term))} is on file.${
        String(d.term)<="2019-2020"?" "+STREAM_BEGIN_SAID:""}`,
      source:"The recordings are the General Court&rsquo;s own, from its House and Senate YouTube "
        +"channels; what each day did is from its journal."};}};
// Draw one slot from its JSON; `d` in place of the slot's own, for another
// term (chamberVideos). Returns whether the address's recording was chosen.
function vwDraw(slot,d){
  const make=d&&VW_STATIC[d.kind];
  if(!make)return false;
  const o=make(d,slot), want=vwWanted();
  if(o.rows.some(r=>r.id===want)){o.chosen=want;vwTried=vwLanded=want;}
  slot.innerHTML=o.rows.length?videoView(o):`<p class="src fill">${o.empty||""}</p>`;
  vwStick();
  return !!want&&o.chosen===want;
}
function staticVideos(){
  document.querySelectorAll("[data-vwview]").forEach(slot=>{
    const node=document.getElementById(slot.dataset.vwview);
    let d=null;
    try{d=node?JSON.parse(node.textContent):null;}catch(_){d=null;}
    if(!d||!VW_STATIC[d.kind])return;
    if(d.kind==="chamber"){
      VW_CHAMBER=d;chamberStrip(d);
      // Another term the page's script had already fetched before this ran.
      const T=window.GR_CHAMBER_TERM;
      if(T&&T.term&&T.term!==d.term){chamberVideos(T);return;}
    }
    if(vwDraw(slot,d))vwLand(slot);
  });
}
// ARRIVING AT THE RECORDING THE ADDRESS NAMES, once its view is drawn: on a
// chamber's page its tab shown, then its row in view inside the list and the
// view on the page. The same for the term the page carries and for another
// that its script fetched (chamberVideos), whose rows had been chosen and
// left at the top of their list.
function vwLand(slot){
  if(slot.closest(".chpane"))chamberShow(1,true);
  const want=vwWanted();
  vwListShow([...slot.querySelectorAll("a[data-vwpick]")].find(x=>x.dataset.vwpick===want));
  slot.scrollIntoView({block:"start"});
  vwClearStrip(slot);
}
// AND NOT UNDER THE STRIP (the walk of 31 October 2026): brought to the top
// of the window, a study committee's and a chamber's view went 45 to 49px
// under the page's tab strip, which stays there, at every width (measured on
// ss57 and the House at 1280 and 390). The page is moved down by what the
// strip still covers, and no further. A committee's own page too
// (showVideo): .vw's scroll margin is set on a phone only, and S07's view at
// 1280 came to rest clear of the strip only because the page above it grew
// after the scroll (the review of 2 November 2026).
function vwClearStrip(el){
  if(!el||!el.getBoundingClientRect)return;
  const box=el.matches&&el.matches(".vw")?el:(el.querySelector&&el.querySelector(".vw"))||el;
  const strip=box&&box.closest?vwStrip(box):null;
  if(!strip)return;
  const gap=strip.getBoundingClientRect().bottom-el.getBoundingClientRect().top;
  if(gap>0)window.scrollBy(0,-Math.ceil(gap));
}
/* A CHAMBER'S TWO TABS, Session Days | Videos, put above the two panes the
   page carries (build_full_sessions), as a committee's are drawn: the same
   role="tab" buttons, so the arrow keys move along them, each with its
   count. The address names the tab -- /session/house/videos, which the
   site's rewrite serves as the chamber's page -- with the term the page's
   script keeps in it; a day it names (#day-<date>) is on Session Days. */
let VW_CHAMBER=null;
function chamberStrip(d){
  const ctl=document.querySelector(".chamberctl");
  if(!ctl||document.querySelector(".chtabs"))return;
  ctl.insertAdjacentHTML("afterend",`<div class="tabs chtabs" role="tablist">${
    [["Session Days","chdays"],["Videos","chvids"]].map(([w,p],i)=>
      `<button class="tab" role="tab" id="chtab_${i}" aria-controls="${p}" data-chtab="${i}" aria-selected="false">${w}</button>`).join("")}</div>`);
  ["chdays","chvids"].forEach((p,i)=>{const el=document.getElementById(p);
    if(el){el.setAttribute("role","tabpanel");el.setAttribute("aria-labelledby",`chtab_${i}`);el.tabIndex=0;}});
  chamberCounts(d);
  chamberShow(/\/videos\/?$/.test(location.pathname)&&!/^#day-/.test(location.hash)?1:0,false);
}
function chamberCounts(d){
  const n=[(d.days_all||document.querySelectorAll(".chdays > details").length),
           chamberRows(d).length];
  document.querySelectorAll(".chtabs .tab").forEach((t,i)=>{
    const w=i?"Videos":"Session Days";
    t.innerHTML=esc(w)+(n[i]?tabN(Number(n[i]).toLocaleString()):"");});
}
function chamberShow(i,write){
  document.querySelectorAll(".chtabs .tab").forEach((t,k)=>t.setAttribute("aria-selected",String(k===i)));
  const days=document.getElementById("chdays"), vids=document.getElementById("chvids");
  // A RECORDING PLAYING IN THE PANE BEING HIDDEN IS PAUSED, not left playing
  // where nobody can see it or stop it (the review of 29 October 2026; a
  // committee's tabs draw their pane again, which ends it). The frames take
  // YouTube's commands (enablejsapi=1), as a moment's button seeks them, and
  // one paused is where it stopped when its tab is shown again. A frame
  // still loading cannot hear yet, so it is told again once it has loaded,
  // if its pane is still hidden then.
  const hide=i===0?vids:days;
  if(hide&&!hide.hidden)panePause(hide,()=>hide.hidden);
  if(days)days.hidden=i!==0;
  if(vids)vids.hidden=i!==1;
  vwStick();
  if(!write||!VW_CHAMBER)return;
  const path=`/session/${VW_CHAMBER.slug}${i?"/videos":""}`;
  // THE VIDEOS TAB TURNED TO AGAIN names the recording chosen there, as a
  // study committee's does (ssShow): Session Days had taken the #v- off the
  // address, so Share, a copied link or a reload opened on the newest and
  // not on what was shown (the walk of 30 October 2026). An address that
  // already names one keeps it; the newest stays unnamed.
  const named=i&&/^#v-/.test(location.hash), vw=i&&!named&&vids&&vids.querySelector&&vids.querySelector(".vw");
  const back=vw&&VVIEW&&VVIEW.rows&&VVIEW.rows.length&&VVIEW.chosen
    &&VVIEW.chosen!==VVIEW.rows[0].id?VVIEW.chosen:"";
  try{history.replaceState(history.state,"",path+location.search+(named?location.hash:back?`#v-${back}`:""));}catch(_){}
  addressed();
}
document.addEventListener("click",e=>{
  const t=e.target&&e.target.closest&&e.target.closest("[data-chtab]");
  if(t)chamberShow(+t.dataset.chtab,true);
});
// The frames in a pane being hidden, paused (chamberShow, ssShow); `gone()`
// says whether the pane is still hidden when a frame still loading has
// loaded.
function panePause(pane,gone){
  const pause=f=>{try{f.contentWindow.postMessage(JSON.stringify({event:"command",func:"pauseVideo",args:[]}),"*");}catch(_){}};
  pane.querySelectorAll("iframe").forEach(f=>{
    pause(f);
    f.addEventListener("load",()=>{if(gone())pause(f);},{once:true});});
}

/* A STUDY OR STATUTORY COMMITTEE'S TABS (the owner, 29 October 2026: "study
   committees, commissions and boards get the same tab format as standing
   committees: Bills | Meetings | Videos"). build_study_committees writes the
   strip and the panes whole (tabs_html), the strip in a standing committee's
   classes, and the pane it lands on shown from the first paint (html.js);
   this turns to the tab the address names and to the tab pressed. The
   address names the tab as a standing committee's does -- /committee/ss57
   the one it lands on, /committee/ss57/bills, /sessions and /videos the
   others, which the committee rewrite serves -- and a place on one names
   that tab: a meeting
   (#day-<date>, as a Calendar card leads here, or the earlier meetings'
   fold), a recording (#v-<id>), or a pane by its id (#meetings, #videos,
   the sections' addresses before the tabs). A meeting named is opened and
   brought into view. A recording playing in a pane turned from is paused.

   THE PAGE'S OWN ADDRESS OPENS ON ITS MEETINGS (the review of 29 October
   2026, 4): opened on Bills, the State Commission on Aging showed one row,
   HB 621 of 2019, which What It Does names just above, and the Fiscal
   Committee four housekeeping bills, its 165 meetings a click away. The
   strip keeps the owner's order, Bills | Meetings | Videos; the tab the
   page lands on is the one the build writes with no slug (tabs_html,
   landing) -- Meetings wherever the body has met -- and every other tab is
   at its own: /bills, /sessions, /videos. */
const ssTabsOf=strip=>[...strip.querySelectorAll("[data-sstab]")];
const ssPaneOf=t=>document.getElementById(t.getAttribute("aria-controls")||"");
function ssWanted(strip){
  const tabs=ssTabsOf(strip), h=location.hash||"";
  const pane=id=>tabs.find(t=>t.getAttribute("aria-controls")===id);
  const placed=/^#(day-|earlier$)/.test(h)?pane("meetings"):/^#v-/.test(h)?pane("videos"):pane(h.slice(1));
  if(placed)return {tab:placed,placed:true};
  const m=/\/([a-z]+)\/?$/.exec(location.pathname);
  return {tab:(m&&tabs.find(t=>t.dataset.sstab===m[1]))||tabs.find(t=>!t.dataset.sstab)||tabs[0],placed:false};
}
// A meeting brought to the top of the window lands below the strip, which
// stays there (.rhead ~ .tabs): scrolled to the top, Friday, October 23's
// summary was under the strip on the Fiscal Committee's page (the review of
// 29 October 2026, 2). The strip's height is written on the page as
// --ssheld, which app.css keeps above a meeting (scroll-margin-top) -- for
// this script's scrolling and for the browser's own, which lands on the
// address's #day- after this has run and had put the meeting back at 0px.
function ssClear(el,strip){
  const held=strip&&getComputedStyle(strip).position==="sticky"?Math.ceil(strip.getBoundingClientRect().height):0;
  document.documentElement.style.setProperty("--ssheld",`${held}px`);
  el.scrollIntoView({block:"start"});
}
function ssShow(tab,write,keep){
  const strip=tab.closest(".sstabs");
  ssTabsOf(strip).forEach(t=>{
    const on=t===tab, pane=ssPaneOf(t);
    t.setAttribute("aria-selected",String(on));
    if(!pane)return;
    if(!on&&pane.hasAttribute("data-on"))panePause(pane,()=>!pane.hasAttribute("data-on"));
    if(on)pane.setAttribute("data-on","");else pane.removeAttribute("data-on");
  });
  vwStick();
  if(!write)return;
  const slug=tab.dataset.sstab;
  // THE VIDEOS TAB TURNED TO AGAIN names the recording chosen there, as a
  // standing committee's does (vwBackTo): the address had lost its #v-, so
  // Share, a copied link or a reload opened on the newest and not on what
  // was shown (the review of 30 October 2026). The newest stays unnamed.
  const pane=ssPaneOf(tab), vw=pane&&pane.querySelector&&pane.querySelector(".vw");
  const back=!keep&&vw&&VVIEW&&VVIEW.rows&&VVIEW.rows.length&&VVIEW.chosen
    &&VVIEW.chosen!==VVIEW.rows[0].id?VVIEW.chosen:"";
  try{history.replaceState(history.state,"",strip.dataset.base+(slug?`/${slug}`:"")+location.search
    +(keep?location.hash:back?`#v-${back}`:""));}catch(_){}
  // Already chosen: not an arrival (showVideo) to be scrolled to.
  if(back)vwTried=vwLanded=back;
  addressed();
}
// The tab the address names, and the meeting it names opened and in view.
function ssLand(){
  const strip=document.querySelector(".sstabs");
  if(!strip)return;
  const w=ssWanted(strip);
  if(!w.tab)return;
  ssShow(w.tab,w.placed,true);
  let day=null;
  try{day=/^#day-/.test(location.hash)?document.getElementById(decodeURIComponent(location.hash.slice(1))):null;}catch(_){}
  if(!day)return;
  for(let p=day;p;p=p.parentElement)if(p.tagName==="DETAILS")p.open=true;
  ssClear(day,strip);
}
document.addEventListener("click",e=>{
  const t=e.target&&e.target.closest?e.target:null;
  if(!t)return;
  const tab=t.closest("[data-sstab]");
  if(tab){ssShow(tab,true);return;}
  // A meeting on the Meetings tab, from the Videos tab's "This meeting":
  // turned to in place, as a standing committee's is.
  const a=t.closest("a[data-ssgo]");
  if(!a||e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  e.preventDefault();
  try{history.replaceState(history.state,"",a.getAttribute("href"));}catch(_){}
  addressed();
  ssLand();
});
window.addEventListener("hashchange",()=>ssLand());
// Another term, as the page's script fetched it: its Videos tab drawn from
// the same days, and the two counts. A recording the address named is the
// old term's, so the address stops naming it.
function chamberVideos(T){
  if(!VW_CHAMBER)return;
  const slot=document.querySelector("#chvids [data-vwview]");
  if(!slot)return;
  if(/^#v-/.test(location.hash)&&!(T.days||[]).some(x=>(x.videos||[]).includes(vwWanted()))){
    try{history.replaceState(history.state,"",location.pathname+location.search);}catch(_){}
  }
  const d=Object.assign({},VW_CHAMBER,{term:T.term,days:(T.days||[]).filter(x=>(x.videos||[]).length),
    days_all:(T.days||[]).length});
  chamberCounts(d);
  if(vwDraw(slot,d))vwLand(slot);
}

// What the committee reported on a bill, for its card on the Bills tab: each
// act, with the day the docket dates it and a link to that meeting.
function reportedLine(acts){
  if(!(acts||[]).length)return "";
  return acts.map(a=>{
    const day=a.date?(a.meeting?`<a href="${esc(dayHref(a.meeting))}">${esc(dateWords(a.date))}</a>`
      :esc(dateWords(a.date))):"";
    return actSaid(a,"The committee",day?`, ${a.meeting?"at its meeting of":"dated"} ${day}`:"");})
    .join("");
}

// ======================================================= upcoming session ==
// The same block the home page prints, for one committee. It reads
// home.json's `upcoming`, which is where the site publishes what is
// scheduled; a second file carrying the same facts is how a record ends up
// with two answers, and this project has paid for that more than once.
//
// MATCHED BY NAME AND BY BILL, not by name alone. Seven committee names
// belong to both chambers -- Finance, Judiciary, Education, Transportation,
// Ways and Means, Children and Family Law, Executive Departments and
// Administration -- and `upcoming` carries no chamber. So a bare name match
// would put a Senate Finance hearing on House Finance's page. A meeting is
// this committee's only if the name matches AND at least one of its bills is
// in this committee's own bill list. Where nothing matches, nothing is shown:
// omitting a real meeting is recoverable, and attributing one to the wrong
// committee is the kind of error somebody quotes.
function cmteUpcoming(c){
  if(!Array.isArray(UPCOMING)||!UPCOMING.length)return [];
  const name=String(c.name||"").trim().toLowerCase();
  if(!name)return [];
  // KEYED BY TERM AND NUMBER, because a bill number is not a key. CACR 1 is
  // a different bill in every biennium and House Finance carries three of
  // them -- 2001, 2005 and 2019. Collapsing the terms would let a CACR 1 of
  // 2001 vouch for a 2026 meeting about something else entirely, which is
  // the join CLAUDE.md warns about in as many words: the pair is bill+term.
  // Found by a test whose own fixture was wrong, which is the only reason
  // the flaw showed at all.
  const mine=new Set();
  Object.entries(c.bills||{}).forEach(([t,rows])=>(rows||[]).forEach(b=>{
    if(b&&b.id)mine.add(t+"\u0000"+String(b.id).toUpperCase());
  }));
  // AND THE CHAMBER, WHICH THE BILL DOES NOT SETTLE. A bill that crosses is
  // on both chambers' committees' lists -- SB 519 is Senate Judiciary's and
  // House Judiciary's -- so name and bill matched House Judiciary's sitting
  // on it of 30 September 2026 to Senate Judiciary's page too. Replayed over
  // 2025-2026 that put 719 sittings on the other chamber's page, on 384
  // days. home.json's row says whose sitting it is; a row written before it
  // did is left to name and bill, as it was.
  const ch=String(c.chamber||"").trim().toUpperCase();
  return UPCOMING.filter(u=>
    String(u.committee||"").trim().toLowerCase()===name
    && (!ch||!u.body||String(u.body).trim().toUpperCase()===ch)
    && mine.has(String(u.term||"")+"\u0000"+String(u.bill||"").toUpperCase()));
}

// The kinds the General Court's schedule actually uses, in the words a reader
// needs: a public hearing is the one they may speak at, an executive session
// is the one where the committee votes.
// A SEAT AS IT IS WRITTEN ON A PLATE. The roster stores 4017, which is
// division 4 seat 17 and reads as four thousand and seventeen; the plate a
// representative drives around with says 4-017, and that is the form somebody
// looking one up has in their head. The same function is in seating.py and in
// build_pages' chart script; preflight holds the three together.
function plate(s){
  s=String(s==null?"":s);
  return s.length>3 ? s.slice(0,s.length-3)+"-"+s.slice(-3) : s;
}

// THE KINDS OF MEETING: the schedule's word, lower case, to [what a reader
// sees, the class that colours it]. Words, written once (the component plan's
// C3, 9 October 2026): src/pages/words/meeting_kinds.json, which components.js
// carries as WORDBOOK and build_pages draws the home page's calendar with. It
// was a table here and another there, held alike by a check that read both.
const MEET_KIND=WORDBOOK.meeting_kinds.kinds;
// Title case, as build_pages.kind_title: the chips are names, like the
// Calendar's boxes, and a small word after the first stays small.
const KIND_SMALL=new Set(WORDBOOK.meeting_kinds.small);
const kindTitle=k=>String(k||"").split(/\s+/).filter(Boolean)
  .map((w,i)=>(i&&KIND_SMALL.has(w.toLowerCase()))||!/^[a-z]/i.test(w)?w:w.charAt(0).toUpperCase()+w.slice(1))
  .join(" ")||"Meeting";

// THE MARKUP HERE MUST MATCH build_pages.py's calendar_html(). Both emit the
// same component against one set of rules in app.css's SHARED region, and
// preflight fails if the class names drift apart -- which is the only thing
// keeping two renderers of one component honest.
function calendarBlock(rows,heading){
  if(!rows.length)return "";
  const meets=new Map();
  rows.forEach(u=>{
    // NOT THE TIME -- see build_pages.meeting_key, which this has to agree
    // with. The docket gives every BILL its own slot inside a meeting, so a
    // key holding the time made one committee morning into one card per
    // bill: the busiest week of 2026 came out as 356 meetings where it
    // holds 68. The card states the span instead.
    // ONE ENTRY PER COMMITTEE PER DAY -- the same rule as
    // build_pages.meeting_key, which this has to agree with. A
    // committee that holds a hearing and then an executive session
    // has had one day, not two, and the room belongs to the item
    // rather than to the entry: Ways and Means on 30 September is a
    // subcommittee in GP 228 and the full committee in GP 234.
    const k=[u.date||"",u.committee||""].join("\u0000");
    if(!meets.has(k))meets.set(k,[]);
    meets.get(k).push(u);
  });
  // Ordered by when each meeting STARTS, which has left the key.
  const startOf=k=>{
    const s=meets.get(k).map(b=>b.time||"").filter(Boolean).sort();
    return k.split("\u0000")[0]+"\u0000"+(s[0]||"")+"\u0000"+k;
  };
  const keys=[...meets.keys()].sort((a,b)=>startOf(a).localeCompare(startOf(b)));
  const days=new Map();
  keys.forEach(k=>{
    const d=k.split("\u0000")[0];
    if(!days.has(d))days.set(d,[]);
    days.get(d).push(k);
  });
  // The reader's day, on purpose: "today" and "tomorrow" are theirs, where
  // a testimony deadline is Concord's (TWO CLOCKS, ON PURPOSE, at nhDay).
  const today=new Date(); today.setHours(0,0,0,0);
  const when=d=>{
    const dd=new Date(d+"T00:00:00");
    if(isNaN(dd))return [d,""];
    const off=Math.round((dd-today)/86400000);
    const rel=off===0?"today":off===1?"tomorrow":(off>0&&off<14)?`in ${off} days`:"";
    return [dateWords(d,"wkd"),rel];
  };
  const out=[`<section class="cal"><h2>${esc(heading)}</h2>`];
  days.forEach((ks,date)=>{
    const [label,rel]=when(date);
    out.push(`<div class="calday"><h3 class="caldate"><span>${esc(label)}</span>`
      +(rel?`<span class="cdrel">${esc(rel)}</span>`:"")+`</h3>`);
    ks.forEach(k=>{
      const [,cmte]=k.split("\u0000");
      const bills=meets.get(k);
      // First bill to last, which is how the General Court prints a meeting,
      // in the twelve-hour clock the rest of the site's calendars use.
      const slots=bills.map(b=>b.time||"").filter(Boolean).sort();
      const time=!slots.length?""
        :(slots[0]===slots[slots.length-1]?clock(slots[0])
          :clock(slots[0])+"\u2013"+clock(slots[slots.length-1]));
      // The day's items in order, each keeping the time, kind and room
      // it was set for.
      const byslot=new Map();
      bills.slice().sort((a,b)=>((a.time||"~")+(a.what||"")+(a.venue||""))
        .localeCompare((b.time||"~")+(b.what||"")+(b.venue||""))
        ||billCmp(a.bill,b.bill))
        .forEach(b=>{const sk=[b.time||"",b.what||"",b.venue||""].join("\u0000");
          if(!byslot.has(sk))byslot.set(sk,[]);byslot.get(sk).push(b);});
      const kinds=[],rooms=[];
      byslot.forEach((_v,sk)=>{const q=sk.split("\u0000");
        if(kinds.indexOf(q[1])<0)kinds.push(q[1]);
        if(q[2]&&rooms.indexOf(q[2])<0)rooms.push(q[2]);});
      const venue=rooms.length===1?rooms[0]:"";
      const bars=[];
      kinds.forEach(k2=>{const c=(MEET_KIND[String(k2||"").trim().toLowerCase()]||["",""])[1]||"k-other";
        if(bars.indexOf(c)<0)bars.push(c);});
      const kindWord=k2=>MEET_KIND[String(k2||"").trim().toLowerCase()]
        ||[kindTitle(k2),""];
      // EACH BILL ONCE, as build_pages.cal_days counts them. A bill heard
      // and then voted on the same day is two items and one bill, and
      // counting items put "13 bills" over a committee's eight.
      const nb=new Set(bills.map(b=>String(b.bill||"").trim().toUpperCase())
        .filter(Boolean)).size;
      out.push(`<details class="calmeet"><summary>`
        +`<span class="calmix" aria-hidden="true">`
        +bars.map(c=>`<i class="${c}"></i>`).join("")+`</span>`
        +(time?`<span class="caltime">${esc(time)}</span>`:"")
        +`<span class="calcmte">${esc(cmte)}</span>`
        +kinds.map(k2=>{const [w,c]=kindWord(k2);
          return chip(w,`calkind ${c}`);}).join("")
        +`<span class="calcount">${nb} bill${nb===1?"":"s"}</span>`
        +(venue?`<span class="calwhere">${esc(roomWords(venue))}</span>`:"")
        +`<span class="caret"></span></summary>`
        +`<div class="calbody">`);
      const oneSlot=byslot.size===1;
      byslot.forEach((items,sk)=>{
        const q=sk.split("\u0000");
        if(!oneSlot){
          const [w,c]=kindWord(q[1]);
          out.push(`<p class="calslot">`
            +(q[0]?`<span class="caltime">${esc(clock(q[0]))}</span>`:"")
            +chip(w,`calkind ${c}`)
            +(q[2]&&!venue?`<span class="calwhere">${esc(roomWords(q[2]))}</span>`:"")
            +`</p>`);
        }
        out.push(`<ul class="calbills">`);
        items.forEach(b=>{
          const id=String(b.bill||"");
          const num=id.replace(/^([A-Za-z]+)(\d)/,"$1 $2");
          // billHref resolves the year the same way every other link on this
          // page does, so a calendar row and a card row cannot disagree.
          // The title from the row if the builder put one there, otherwise out
          // of the term index this page has already loaded. `upcoming` carries
          // no title, so without this the committee page would print a column
          // of bare bill numbers while the home page prints the same four with
          // their titles -- one component, two answers.
          const ti=b.title||billTitle(id);
          out.push(`<li><a class="cbn" href="${esc(billHref(id))}">${esc(num)}</a>`
            +(ti?`<span class="cbt">${esc(ti)}</span>`:"")+`</li>`);
        });
        out.push(`</ul>`);
      });
      out.push(`</div></details>`);
    });
    out.push(`</div>`);
  });
  // The sentences before the executive session's are build_pages.hearing_note,
  // word for word, and preflight holds the copies to it: the person's own (7
  // October 2026) for a House committee, and since 23 October 2026 the
  // Senate's for a Senate committee, whose online sign-in takes no testimony.
  const senate=rows.every(u=>String(u.body||"").trim().toUpperCase()==="S");
  out.push(`<p class="note">${senate?`Anyone may attend a public hearing and ask to
    speak. You can also sign in online to register a position. The page that
    confirms your sign-in says how to send written testimony.`:`Anyone may attend
    a public hearing and ask to speak. You can also sign in online to register a
    position and submit written testimony.`} An executive session is where the
    committee votes on what to recommend; it is open to watch but not to
    testify.</p></section>`);
  return out.join("");
}

// A bill's own page, by the year its number belongs to. yearOf is what the
// rest of this file uses, so a calendar link and a card link agree.
function billHref(id){
  const y=(typeof yearOf==="function"&&yearOf(id))||null;
  return y?`bill/${y}/${String(id).toLowerCase()}`
          :`${BASE}bills#${encodeURIComponent(id)}`;
}

function billTitle(id){
  if(!Array.isArray(IDX))return "";
  const b=IDX.find(x=>x.id===id&&(!term||x.term===term))||IDX.find(x=>x.id===id);
  return (b&&b.title)||"";
}

function renderCommitteeUpcoming(c){
  if(UPCOMING===null)return "";               // not asked yet: say nothing
  const rows=cmteUpcoming(c);
  // MOSTLY (the survey of 7 October 2026): both chambers sat until veto day,
  // 19 August, in 2026, and into the autumn in most years.
  if(!rows.length)
    return `<section class="cal"><h2>Upcoming meeting</h2>
      <p class="note">Nothing is scheduled for this committee in the next two
      weeks. The General Court sits mostly from January to June.</p></section>`;
  return calendarBlock(rows,"Upcoming meeting");
}

// ================================================== POLISH 2: A COMMITTEE
//
// THE COMMITTEE'S HEAD (the record head, C6; the person's question 11,
// approved 9 October 2026: Members and What It Does above the tabs). One
// line says whose committee it is and who chairs it, the chair as the
// person in a sentence (D14); the facts are where it meets and whom to ask;
// and, once what is scheduled has been read, whether it meets in the next
// two weeks and when it last met. Members and What It Does follow as W4
// sections, then the term, the tabs and the record.
function renderCommitteeHead(c){
  const ch=c.chamber==="S"?"Senate":"House";
  const members=c.members||[];
  const chairO=(c.officers||[]).find(o=>/^chair$/i.test(String(o.role||"").trim()));
  const chairM=chairO&&chairO.slug&&members.find(x=>x.slug===chairO.slug);
  const chair=chairO?personLink(chairM||{label:chairO.label||chairO.name,slug:chairO.slug||""}):"";
  const facts=[["Meets In",esc(roomWords(c.room))],["Phone",c.phone?`<a href="tel:${
      esc(String(c.phone).replace(/[^\d+]/g,""))}">${esc(c.phone)}</a>`:""],
    ["Committee Aide",esc(c.aide||"")],["Researcher",esc(c.researcher||"")]];
  const met=(c.sessions||[]).filter(s=>!s.ahead).map(s=>s.date).sort().pop();
  // ITS CHANNEL CAN BE AHEAD OF ITS DOCKET. The Senate's docket lists its
  // committees' hearings and not their executive sessions, so Senate
  // Finance's last meeting on the record is 7 April 2026 and its newest
  // recording 12 May (the Videos tab's list, build_committees). Both are
  // said, so the head and the tab below it do not disagree.
  const rec=(c.recordings||[]).reduce((a,r)=>!a||r.date>a.date?r:a,null);
  // Both dates in the one style, the site's: "on Apr 7, 2026 ... from May
  // 12, 2026", where the sentence mixed "Tuesday, April 7, 2026" with "May
  // 12, 2026" (the review of 29 October 2026; the manager's choice of style,
  // pending the owner's). A last meeting said alone keeps its long form.
  const ahead=rec&&met&&rec.date>met?`; its newest recording, on the <a href="${
    esc(`/committee/${encodeURIComponent(c.code)}/videos#v-${rec.id}`)}" data-vwgo="${esc(rec.id)}">Videos tab</a>, is from ${
    esc(dateWords(rec.date))}`:"";
  const next=UPCOMING===null?"":cmteUpcoming(c).length?""
    :`Nothing is scheduled in the next two weeks.${met?` Its last meeting${ahead?" on the record":""} was on <a href="${
      esc(dayHref(met))}">${esc(ahead?dateWords(met):dateWords(met,"long"))}</a>${ahead}.`:""}`;
  // "The House Special Committee on Housing", not "The House Committee on
  // Special Committee on Housing" (components.js's cmteTitle, 16 October 2026).
  const line=`The ${esc(cmteTitle(c.name||"",ch))}${chair?`, chaired by ${chair}${
    c.roster_of?` in ${esc(termWords(c.roster_of))}`:""}`:""}.`;
  // A FORMER COMMITTEE, SAID PLAINLY (the person, 16 October 2026). The note
  // this replaced explained what the records cannot say -- renamed, divided,
  // merged or ended -- and readers found it confusing. "No longer meets" is
  // the search's own line for the same committees.
  const ran=c.archived&&c.archived.years;
  const notes=[c.archived?`A former committee. It no longer meets${ran
      ?`; its bills and meetings here run from ${esc(ran)}`:""}.`:"",
    (c.names||[]).length?`Named ${c.names.map(n=>`<b>${esc(n.name)}</b> (${esc(n.years||"")})`)
      .join(" and ")} on this record&rsquo;s earlier bills and meetings, which the General
      Court&rsquo;s own records file under this committee.`:"",next].filter(Boolean);
  return recordHead({trail:[["Committees","committees"],[`${ch} Committee`,""]],
      title:esc(c.name||""),line,facts,rail:"",actions:"",kind:"committee cmtehead"})
    +notes.map(n=>`<p class="src fill rnote">${n}</p>`).join("")+sameCode(c);
}
function committeeSections(c){
  const officers=(c.officers||[]).filter(o=>o.name);
  const members=c.members||[];
  const rule=c.purpose||null;
  // ONE CHIP FOR A PERSON: the officers are in the roster with their role in
  // the chip's corner; an officer the roster lacks is a chip with no party.
  const extra=officers.filter(o=>!(o.slug&&members.some(x=>x.slug===o.slug)))
    .map(o=>mchip({name:o.name,label:o.label||o.name,slug:o.slug||"",role:o.role}));
  const S=[];
  // THE TERM BEFORE'S MEMBERS, SAID (the owner, 2 December 2026): from the switch day until
  // the new term's assignments are announced, the record lists the term before's members and
  // carries the note that says so (build_committees.roster_note).
  // THE OFFICERS NAMED BEFORE THE MEMBERS (the owner, 9 December 2026: "Chairs only, new members
  // will be assigned in a couple weeks"): a committee with officers and no members yet is headed
  // Leadership, not "Members 0", and its note cites the announcement (build_committees.named_note).
  // A source with no address yet is its title: the calendar a day before the night has listed it.
  const src=c.named_source&&c.named_source.url?` Source: <a href="${esc(c.named_source.url)}" target="_blank"
    rel="noopener">${esc(c.named_source.title||"the announcement")}</a>.`
    :c.named_source&&c.named_source.title?` Source: ${esc(c.named_source.title)}.`:"";
  const head=members.length?"Members":"Leadership";
  if(members.length||extra.length)S.push(section(head,`${c.roster_note?`<p class="src fill rnote">${
    esc(c.roster_note)}${src}</p>`:""}<p class="mlist">${
    members.map(mchip).concat(extra).join(" ")}</p>${emailCommittee(c)}`,"members")
    .replace('<h2 class="w4h">Members</h2>',`<h2 class="w4h">Members <span class="w4n">${members.length}</span></h2>`));
  if(rule)S.push(section("What It Does",`<p>${esc(rule.text||"")}</p>
      <p class="src">${esc(rule.rule||"")}, as the General Court publishes it.${
        c.url?` Source: <a href="${esc(c.url)}" target="_blank" rel="noopener">NH General Court</a>`:""}</p>`,
      "what"));
  else if(c.url)S.push(section("Source",`<p class="src"><a href="${esc(c.url)}" target="_blank"
      rel="noopener">This committee on gencourt</a></p>`,"source"));
  return S.length?`<div class="w4s">${S.join("")}</div>`:"";
}

// Everything above the tab's pane: the head, the sections, what is coming,
// the term and the tabs. renderPage draws this alone while a recording plays
// in the Videos pane (vwPaneKept).
function committeeTop(c){
  // Counted for the term the page is showing, not across every term. "Bills
  // (107)" over a list of 32 is the tab disagreeing with itself.
  const tabs=[["Bills",cmteBills(c).length],["Meetings",cmteSessions(c).length]];
  // VIDEOS, WHERE THE COMMITTEE HAS A RECORDING IN ANY TERM, counted as the
  // other two are, for the term shown: a term with none keeps the tab, with
  // no count, and its pane says so. A committee with none has no such tab,
  // and an address asking for it opens on Bills.
  if((c.recordings||[]).length)tabs.push(["Videos",cmteRecordings(c).length]);
  else if(PAGE_TAB===COMMITTEE_TABS.videos){PAGE_TAB=0;tabAddress("");}
  // Who they are, then what is coming, then the record. The calendar sits
  // above the term control because it is not about a term: it is about this
  // week, and a reader who came to find out whether they can still turn up
  // and speak should not have to scroll past nineteen years of bills. Where
  // nothing is coming the head says so, and when it last met.
  const up=UPCOMING!==null&&cmteUpcoming(c).length?renderCommitteeUpcoming(c):"";
  return renderCommitteeHead(c) + committeeSections(c) + up + termControl() + tabStrip(tabs);
}
function renderCommittee(c){
  const top=committeeTop(c);
  const body=[()=>renderCommitteeBills(c),()=>renderCommitteeSessions(c),
              ()=>renderCommitteeVideos(c)][PAGE_TAB]||(()=>"");
  return top + pagePane(body());
}
/* THE PANE IS LEFT AS IT IS WHILE A RECORDING PLAYS IN IT. The page is drawn
   again as the term's index, home.json and the officers arrive after the
   record, and a frame that is made again, or moved, starts over: so where the
   Videos pane of the term shown holds a frame, only what is above the pane is
   drawn again. Changing the term or the tab ends the playing, as it ends any
   other; and so does an address that names another recording (the head's
   "Videos tab", #v-<id>), which is a choice of it: the pane had been kept,
   playing the old one under an address naming the new. */
function vwPaneKept(el){
  if(!PAGE||PAGE.kind!=="committee"||PAGE_TAB!==COMMITTEE_TABS.videos||!PAGE.data)return null;
  const pane=el.querySelector("#ppane"), box=pane&&pane.querySelector(".vw");
  return box&&box.querySelector("iframe")
    &&box.dataset.vwkey===`${PAGE.data.code}|${pageTerm()}`
    &&!!VVIEW&&VVIEW.chosen===PAGE.vid&&pane.parentNode===el?pane:null;
}

// ------------------------------------------------------------------ boot ---
// THE LIST KEEPS ITS HEIGHT THROUGH A REDRAW. A redraw replaces the list's
// contents in one go, and for the length of the replacement the page can be
// shorter than the window, so the footer shows for a frame and the scroll
// place is clamped: the footer flash when a card is opened (the owner's walk
// of dry run 9, 8 November 2026). The height it had is held as a minimum
// until the next frame has painted, then let go, so a list that really is
// shorter shrinks a frame later.
function holdHeight(el){
  if(!el||!el.offsetHeight)return;
  el.style.minHeight=el.offsetHeight+"px";
  const free=()=>{el.style.minHeight="";};
  if(typeof requestAnimationFrame==="function")
    requestAnimationFrame(()=>requestAnimationFrame(free));
  else setTimeout(free,50);
}

function renderPage(){
  if(!PAGE)return;
  const el=$("#results");
  if(!el)return;
  const held=focusKey();
  holdHeight(el);
  parkActions();
  const kept=vwPaneKept(el);
  if(kept){
    while(el.firstChild&&el.firstChild!==kept)el.removeChild(el.firstChild);
    kept.insertAdjacentHTML("beforebegin",committeeTop(PAGE.data));
  }else{
    // The list's own place, kept through the drawing of the same list.
    const list=el.querySelector(".vwlist"), vw=list&&list.closest(".vw");
    const was=vw?[vw.dataset.vwkey,list.scrollTop]:null;
    el.innerHTML = PAGE.kind==="member" ? renderMember(PAGE.data)
                                        : renderCommittee(PAGE.data);
    const now=was&&el.querySelector(".vw");
    if(now&&now.dataset.vwkey===was[0])now.querySelector(".vwlist").scrollTop=was[1];
  }
  vwStick();
  placeActions();
  syncCards([...openCards]);
  showDay();
  showVideo();
  showSelectedTab(el);
  refocus(held);
}

// The tabs, the cards and the filter selects on these two pages. Kept apart
// from the bill list's handlers, which end at "if(PAGE)return" because they
// finish by calling render() and would draw the search over the record.
document.addEventListener("click",e=>{
  if(!PAGE)return;
  const t=e.target.closest("[data-pt]");
  if(t){PAGE_TAB=+t.dataset.pt;
    tabAddress(slugOf(PAGE.kind==="member"?MEMBER_TABS:COMMITTEE_TABS,PAGE_TAB));
    vwBackTo();
    renderPage();return;}
  // Not data-more: that one belongs to the bill list, is read by the
  // handler above this in the file, and calls render(), which would draw the
  // search over the member's record.
  // The keyboard goes to the first of the votes it brought, as "Show 3 more"
  // on a docket puts it on the first line it reveals: the button is drawn
  // again a page further down, and focus left on nothing sent the next Tab
  // press to the top of the member's page (the review of 2 October 2026).
  // Every term, or back to the one shown; and the search and filters cleared.
  const va=e.target.closest("[data-vall]");
  if(va&&PAGE){PAGE.vall=va.dataset.vall==="1";PAGE.vshow=0;voteAddress();
    renderPage();return;}
  const vc=e.target.closest("[data-vclear]");
  if(vc&&PAGE){PAGE.vq="";PAGE.vtopic="";PAGE.vfilter="";PAGE.vside="";PAGE.vshow=0;
    voteAddress();renderPage();
    const b=document.querySelector('input[data-pf="vq"]');if(b)b.focus({preventScroll:true});
    return;}
  const vm=e.target.closest("[data-vmore]");
  if(vm){
    const from=PAGE.vshow||VOTES_SHOWN;
    PAGE.vshow=from+VOTES_SHOWN;renderPage();
    const row=$("#results").querySelectorAll("table.vfull tbody tr")[from];
    if(row&&row.focus){row.tabIndex=-1;row.focus({preventScroll:true});}
    return;}
  // A committee's bills or days, twenty more (A COMMITTEE'S LONG LISTS), and
  // the keyboard on the first of them: a card's number, a day's summary.
  const pm=e.target.closest("[data-pmore]");
  if(pm){
    const from=+pm.dataset.from||0;
    PAGE[pm.dataset.pmore]=from+PAGED_SHOWN;renderPage();
    const box=document.getElementById(pm.getAttribute("aria-controls"));
    const first=box&&box.children?box.children[from]:null;
    const to=first&&((first.querySelector&&first.querySelector("summary,a[href],button"))||first);
    if(to&&to.focus){if(to===first)first.tabIndex=-1;to.focus();}
    return;}
  const ct=e.target.closest(".card .tab[data-t]");
  if(ct){openTab[ct.closest(".card").dataset.id]=ct.dataset.t;renderPage();return;}
  const head=e.target.closest(".card .ctitle")||cardBackground(e);
  if(head){
    const id=head.closest(".card").dataset.id;
    if(openCards.has(id)){openCards.delete(id);renderPage();}
    else openBill(id);
    return;}
});
// A RING OPENED OR SHUT under a member's vote (voteRing) stays so through the
// page's next drawing, as a committee's meetings do; opening one draws it, and
// the bill's record is asked for then. "toggle" does not bubble, so it is
// heard on the way down.
document.addEventListener("toggle",e=>{
  const d=e.target;
  if(!PAGE||!d||!d.matches||!d.matches("details[data-vring]"))return;
  const k=d.getAttribute("data-vring"), was=!!(PAGE.vopen&&PAGE.vopen[k]);
  if(was===d.open)return;
  PAGE.vopen=PAGE.vopen||{};
  if(d.open)PAGE.vopen[k]=true;else delete PAGE.vopen[k];
  if(d.open){const held=focusKey();renderPage();refocus(held);}
},true);
document.addEventListener("change",e=>{
  if(!PAGE)return;
  const f=e.target.dataset.pf;
  if(!f)return;
  PAGE[f]=e.target.value;
  // A status chosen in one term rarely exists in another, so keeping it
  // emptied the list while the control still read the old value -- a reader
  // seeing nothing, with nothing on screen saying why.
  //
  // The term also moves the GLOBAL term, because dkey and yearOf resolve a
  // bill number within it: a card opened on a 2023-2024 page would otherwise
  // have fetched the 2025-2026 bill of that number and shown its history.
  // THE TERM'S BILLS, FETCHED. idxRow looks a bill up in IDX, and IDX only
  // ever held the term the site opened on -- so choosing an earlier term
  // here left every bill on the page with no title and its number unspaced,
  // on the sponsored tabs as well as this one. Nothing asked for that term's
  // index because nothing on a record page ever had.
  if(f==="term"){PAGE.status="";term=PAGE.term;
    ensurePageTerm().then(renderPage);
    // A recording the address named is the old term's: the new term's
    // Videos tab opens on its newest, and the address stops naming it. A
    // committee's only: a member's page, its tabs not a committee's, had
    // its Votes tab's address rewritten as /videos (the review of 29
    // October 2026).
    if(PAGE.kind==="committee"&&/^#v-/.test(location.hash))tabAddress(slugOf(COMMITTEE_TABS,PAGE_TAB));}
  // A narrower filter over a list already expanded to 800 rows left the
  // reader at the bottom of a list of 40.
  if(f==="vfilter"||f==="vside"||f==="vq"||f==="vtopic"||f==="term")PAGE.vshow=0;
  // Choosing a term is choosing the one term.
  if(f==="term")PAGE.vall=false;
  if(f==="vq"||f==="vtopic"||f==="term")voteAddress();
  // And a committee's lists start again at twenty, under the new choice.
  if(f==="status"||f==="term")PAGE.bshow=0;
  if(f==="msort"||f==="term")PAGE.mshow=0;
  renderPage();
});

// THE PICKERS' WORDS ON A PHONE (Alice, 8 November 2026: on a phone the
// search box at full width, and under it the term picker and the Sort side
// by side in equal halves; app.css). Half of a 375px screen's row is 159px
// of select, and "2027 Bill Requests" asks for 185px, "2025–2026 Term"
// 173px and "Most recent action" 169px (Chrome, 8 November 2026): the words
// would be cut off. So at the phone's width an option with data-short shows
// those words -- "2025–2026", "2027 Requests", "Recent action" -- and its
// own again on a wider screen, a phone turned on its side among them.
// Where even those do not fit two to a row (320px), the row stacks them.
// AN OPTION REPLACED, NOT ITS WORDS: Chrome kept a select's width from the
// words an option had before, where only the words changed and the fonts
// were already in, so a reload of the requests at 390px stacked the two
// with "2027 Requests" in a select sized for "2027 Bill Requests" (8
// November 2026). The value chosen is kept.
const PHONE_ROW=typeof matchMedia==="function"?matchMedia("(max-width:45em)"):null;
function fitPickers(){
  const narrow=!!(PHONE_ROW&&PHONE_ROW.matches);
  for(const s of [$("#year"),$("#sort")]){
    if(!s||!s.options)continue;
    const was=s.value;
    for(const o of [...s.options]){
      const short=o.getAttribute("data-short");
      if(!short)continue;
      if(o.getAttribute("data-long")===null)o.setAttribute("data-long",o.textContent);
      const want=narrow?short:o.getAttribute("data-long");
      if(o.textContent===want)continue;
      const n=o.cloneNode(false);
      n.textContent=want;
      s.replaceChild(n,o);
    }
    if(s.value!==was)s.value=was;
  }
  // AND MET IN THE ORDER THEY ARE DRAWN (the review of 8 November 2026): on
  // a phone the term picker is drawn under the box, and Tab and a screen
  // reader met it first, above; so there it is put after the box in the
  // page, with its label, and back before the box's own label on a wider
  // screen, where it stands to the box's left.
  const y=$("#year"),qb=document.querySelector(".searchrow .qbox");
  if(y&&qb&&y.parentNode&&y.parentNode===qb.parentNode&&typeof qb.compareDocumentPosition==="function"){
    const prev=e=>e.previousElementSibling&&e.previousElementSibling.tagName==="LABEL"?e.previousElementSibling:null;
    const lab=prev(y),after=!!(qb.compareDocumentPosition(y)&4);
    if(narrow!==after){
      const ref=narrow?qb.nextSibling:(prev(qb)||qb);
      if(lab)qb.parentNode.insertBefore(lab,ref);
      qb.parentNode.insertBefore(y,ref);
    }
  }
}
if(PHONE_ROW&&PHONE_ROW.addEventListener)PHONE_ROW.addEventListener("change",fitPickers);

// The term and sort dropdowns order and filter a list of bills. On a page
// showing one member or one committee there is no such list, and a control
// that does nothing is worse than no control.
// A bill's own page is written this way already (shell.py's BILL_ROW, the
// preview check of 25 October 2026), so that its first paint is what this
// leaves: a control this takes down wants writing down there too.
function hideListControls(){
  ["#year","#sort"].forEach(sel=>{
    const el=$(sel); if(!el)return;
    el.hidden=true;
    const lab=el.previousElementSibling;
    if(lab&&lab.tagName==="LABEL")lab.hidden=true;
  });
  const hint=document.querySelector(".qhint");
  if(hint)hint.hidden=true;
  const q=$("#q");
  // The person's words for the box on a record's page (9 October 2026): it
  // finds any bill, by its number or the words of its title.
  if(q)q.placeholder="Bill number or title words";
}

/* AND ON A PAGE THAT IS NOT A LIST OF BILLS AT ALL, the box itself goes.
   A town page led with "Search all bills" above the name of the town; so did
   a member's page, a committee's, and every civics page. The Bills tab is
   one click away on all of them.
   Hidden rather than removed: app.js binds seven ids in this row when it
   loads and shell.py asserts every one of them is in the template, because a
   missing #q once drew 33,683 blank pages. [hidden] on the wrapper takes it
   out of the layout and out of what a screen reader walks, and leaves every
   binding where it was. */
function hideBillSearch(){
  const row=document.querySelector(".searchrow");
  if(row)row.hidden=true;
}

/* AND ON A PAGE THAT IS NOT A LIST OF BILLS, the whole of the search goes. A
   town page, a directory listing, a civics page, and a bill's, a member's or
   a committee's own page: the app's job there is to take down the rail, the
   counter and the two pickers that belong to a list it is not going to draw.
   Nothing in it reads the index, so it runs before the index is asked for
   (WHAT THIS PAGE IS). */
function staticChromeDown(){
  const fac=$("#facets"); if(fac){fac.innerHTML="";fac.hidden=true;}
  const sh=document.querySelector(".shell"); if(sh)sh.classList.add("nofacets");
  const c=$("#count"); if(c)c.textContent="";
  hideListControls();
  scrollStops();
}
/* A RECORD'S OWN PAGE THAT COULD NOT LOAD shows the record it was served
   (shell.page's static, hidden under html.js until now) under one plain line,
   where it showed a developer's error (the phone audit of 25 October 2026). */
function plainRecord(){
  const rec=document.getElementById("static-rec"), el=$("#results");
  const line=`<p class="src">Part of this page did not load, so here is its record in
    plain form. Reload the page to try again.</p>`;
  if(rec){rec.classList.add("shown");rec.innerHTML=line+rec.innerHTML;if(el)el.innerHTML="";}
  else if(el)el.innerHTML=line;
}
// A BOX THAT SCROLLS SIDEWAYS IS A TAB STOP WHILE IT SCROLLS, AND ONLY THEN.
// The exports page's coverage table is 420px in a 336px box on a phone, and a
// keyboard has to be able to reach the box to pan it; the page carried
// tabindex="0" on it at every width, so on a desktop, where the table fits
// with room to spare, the Tab key stopped on a box that does nothing (the
// review of 2 October 2026). The page marks the box and this gives it the
// stop where its content is wider than it is, again when the window changes.
// Without this script Chrome and Firefox make a scrolling box a stop
// themselves.
// A Learn table's box carries its name (data-scrolllabel) and is a region
// only while it scrolls, so a table that fits is no landmark: the glossary's
// sixteen letters were sixteen (the review of 30 October 2026). And a box in a
// fold is 0px wide until the fold opens, so each fold's opening measures again.
function scrollStops(){
  const boxes=[...document.querySelectorAll("[data-scrollstop]")];
  const set=()=>boxes.forEach(b=>{
    const wide=b.scrollWidth>b.clientWidth+1, name=b.getAttribute?b.getAttribute("data-scrolllabel"):null;
    if(wide)b.setAttribute("tabindex","0");
    else b.removeAttribute("tabindex");
    if(name!==null){
      if(wide){b.setAttribute("role","region");b.setAttribute("aria-label",name);}
      else{b.removeAttribute("role");b.removeAttribute("aria-label");}
    }});
  if(!boxes.length)return;
  set();
  window.addEventListener("resize",set);
  if(document.addEventListener)document.addEventListener("toggle",set,true);
}

// Every term this record has anything in, newest first. Worked out once,
// when the file lands, so every tab and the control above them agree.
function recordTerms(kind,d){
  const t=new Set();
  if(kind==="member"){
    (d.sponsored||[]).forEach(b=>b.term&&t.add(b.term));
    // The term the vote was cast in, as the Votes tab files it (voteYear): a
    // member whose only ballots of a term are on rules questions, which carry
    // no bill and so no bill year, otherwise had no term at all, and a page
    // with no term drew its attendance as a note with no figures in it.
    (d.votes||[]).forEach(v=>{const x=termOfYear(voteYear(v));if(x)t.add(x);});
    // Next session's requests, where build_lsrs matched any to this member
    // (meta.requests.by_slug), or where any names them a co-sponsor
    // (meta.requests.co_by_slug; the owner, 1 December 2026: "Yes,
    // co-sponsors too", and landingTab opens such a member on their
    // Co-sponsored tab). They sort after the term of their own session
    // and before every earlier one, so a member with requests opens on them
    // while 2025-2026 is the newest term (published counts the requests
    // term), and on 2027-2028 from the night it is published; one with none
    // opens on their newest term, as before (Alice, B4).
    const R=META.requests;
    if(R&&R.term&&d.slug&&((R.by_slug||{})[d.slug]||(R.co_by_slug||{})[d.slug]))t.add(R.term);
    const key=x=>isReqTerm(x)?`${reqYear()}-0000`:x;
    return [...t].sort((a,b)=>key(a)<key(b)?1:key(a)>key(b)?-1:0);
  }else{
    Object.keys(d.bills||{}).forEach(x=>x&&t.add(x));
    (d.sessions||[]).forEach(s=>s.term&&t.add(s.term));
    // A term the committee is on its channel in and on no bill row.
    (d.recordings||[]).forEach(r=>r.term&&t.add(r.term));
  }
  return [...t].sort().reverse();
}

// The address of one sitting on a committee's page. Built from the date
// alone, because that is the only thing about a sitting that a calendar
// entry elsewhere on the site already knows.
function dayId(date){ return "day-" + String(date || ""); }
// A LINK TO A DAY ON THIS PAGE NAMES THIS PAGE (23 October 2026). Every page
// carries <base href="/">, so a bare href="#day-2025-10-01" resolved to the
// home page: a bill card's "at its meeting of" date, a meeting's "voted at
// another meeting" date and the head's "Its last meeting was on" all left
// the committee page for the front page. Written with this document's own
// path and search, as skipHere writes the skip link, the link stays here;
// hashchange then runs showDay, which turns to the meetings tab and opens
// the day, and the link opened in a new tab lands on the same day.
function dayHref(date){ return location.pathname + location.search + "#" + dayId(date); }

/* LANDING ON A DAY. A committee page renders more than once -- the record
   arrives, then the term index, then home.json -- and each render replaces
   #results wholesale, so anything scrolled to is thrown away and rebuilt.
   This runs after every render: it re-marks the day named in the address,
   and scrolls to it ONCE per address, so a later render does not yank a
   reader back to where they arrived after they have started reading.

   It is needed at all because openPage returns before the hash reader that
   serves bills, and nothing else on a committee page has ever read the
   address. */
let dayLanded = "", dayTried = "", dayPaged = "";
// THE PAGE TURNED TO A TERM an address asks for without naming it -- the
// term a day (showDay) or a recording (showVideo) is in -- as choosing it in
// the Term control does (the change handler, data-pf="term"). Whether it
// moved: not where the page shows that term already, or does not have it.
function pageToTerm(t){
  if(!t||!PAGE||t===pageTerm()||!(PAGE.terms||[]).includes(t))return false;
  PAGE.term=t;term=t;PAGE.status="";PAGE.bshow=0;PAGE.mshow=0;PAGE.vshow=0;
  ensurePageTerm().then(renderPage);
  return true;
}
function showDay(){
  const want = decodeURIComponent(location.hash.slice(1) || "");
  if(!/^day-\d{4}-\d{2}-\d{2}$/.test(want)){ dayLanded=""; dayTried=""; dayPaged=""; return; }
  document.querySelectorAll(".cmeet.at").forEach(e=>e.classList.remove("at"));
  let el = document.getElementById(want);
  // THE SITTINGS ARE ON THE OTHER TAB. A committee page opens on Bills, and
  // the days live under Sessions -- so a calendar entry linking to a sitting
  // would have landed on a tab that does not contain it and found nothing at
  // all. Being asked for a day IS asking for that tab. Guarded so it is tried
  // once: a date the page genuinely does not hold must not bounce the reader
  // between tabs.
  // AND THE DAY IS IN ITS OWN TERM, which the address does not name: a link
  // to a meeting of 2021 opened in a new tab landed on the Meetings tab of
  // 2025-2026, where the day is not, and said nothing (the Videos tab's
  // "This committee's meeting that day", the review of 29 October 2026). The
  // term holding the day is turned to, as a recording's is (showVideo).
  if(!el && PAGE && PAGE.kind === "committee" && PAGE.data && dayTried !== want){
    dayTried = want;
    const s = (PAGE.data.sessions || []).find(x => dayId(x.date) === want);
    const moved = !!s && pageToTerm(s.term);
    if(moved || PAGE_TAB !== COMMITTEE_TABS.sessions){
      PAGE_TAB = COMMITTEE_TABS.sessions;
      // And the address names the tab it shows, the day kept.
      tabAddress("sessions", true);
      renderPage();                    // which calls this again, tab in hand
      return;
    }
  }
  if(!el) return;                      // no sitting of that date on this page
  // PAST THE TWENTY SHOWN (A COMMITTEE'S LONG LISTS): the address changed
  // while the Meetings tab was up, and the list is drawn again as far as the
  // day, which renderCommitteeSessions reads from the address. Once a date.
  if(el.classList.contains("unshown")){
    if(dayPaged!==want){dayPaged=want;renderPage();}
    return;
  }
  el.classList.add("at");
  // A meeting is folded since 10 October 2026: the one named is opened.
  if(el.tagName==="DETAILS"&&!el.open){el.open=true;
    if(PAGE){PAGE.mopen=PAGE.mopen||{};PAGE.mopen[el.id]=true;}}
  if(dayLanded === want) return;
  dayLanded = want;
  el.scrollIntoView({block:"start"});
}

/* LANDING ON A RECORDING. #v-<id> asks for the Videos tab, as #day-<date>
   asks for the Meetings tab (showDay), and for the term the recording is in,
   since the term is not in the address: tried once an address, so a reader
   is not bounced. A recording the page does not hold leaves the newest
   chosen and says nothing. The row is shown inside its list, and the view on
   the page, once. An id may begin with a dash (#v--vjHAnQ1eXM), so it is
   matched as a string and never put in a selector. */
const vwWanted=()=>{const m=/^#v-(.+)$/.exec(location.hash||"");
  try{return m?decodeURIComponent(m[1]):"";}catch(_){return "";}};
let vwTried="", vwLanded="";
function showVideo(){
  const want=vwWanted();
  if(!want||!PAGE||PAGE.kind!=="committee"||!PAGE.data){vwTried=vwLanded="";return;}
  const r=(PAGE.data.recordings||[]).find(x=>x.id===want);
  if(!r)return;
  if(vwTried!==want){
    vwTried=want;
    PAGE.vid=want;
    pageToTerm(r.term);
    if(PAGE_TAB!==COMMITTEE_TABS.videos){PAGE_TAB=COMMITTEE_TABS.videos;tabAddress("videos",true);}
    renderPage();                      // which calls this again, the tab in hand
    return;
  }
  if(vwLanded===want)return;
  const a=[...document.querySelectorAll(".vwlist a[data-vwpick]")].find(x=>x.dataset.vwpick===want);
  const box=a&&a.closest(".vw");
  if(!box)return;
  vwLanded=want;
  vwListShow(a);
  box.scrollIntoView({block:"start"});
  vwClearStrip(box);
}
window.addEventListener("hashchange", function(){ if(PAGE){ showDay(); showVideo(); } });
/* BACK AND FORWARD ON A RECORD PAGE bring back the tab the address names.
   Turning to a tab writes the address over the entry (tabAddress), so going
   back from a day the head's link opened -- /committee/S07/sessions#day-...,
   which had been /videos#day-... -- arrives at /committee/S07/videos#v-...
   with a popstate and, the path having changed, no hashchange: the address
   named the Videos tab and the Meetings tab stayed up (the review of 29
   October 2026). The tab is read from the path again, and the day or the
   recording the address names is landed on afresh. */
window.addEventListener("popstate", function(){
  if(!PAGE || !PAGE.data) return;
  const tabs_ = PAGE.kind === "member" ? MEMBER_TABS : COMMITTEE_TABS;
  let want = tabs_[tabFromPath()] || 0;
  // A committee with no recording has no Videos tab (committeeTop).
  if(want === COMMITTEE_TABS.videos && PAGE.kind === "committee" && !(PAGE.data.recordings || []).length) want = 0;
  vwTried = vwLanded = ""; dayTried = "";
  if(want !== PAGE_TAB){ PAGE_TAB = want; renderPage(); }
  else { showDay(); showVideo(); }
});
// A MEETING THE READER OPENED OR SHUT STAYS SO through the page's next
// drawing -- the term's index, home.json and the officers each arrive after
// the record and draw it again.
document.addEventListener("toggle",e=>{
  const d=e.target;
  if(!PAGE||!d||!d.classList||!d.classList.contains("cmeet"))return;
  PAGE.mopen=PAGE.mopen||{};PAGE.mopen[d.id]=d.open;
},true);

/* A TERM THAT HOLDS ONLY RECORDINGS OPENS ON THEM. A committee's recordings
   add their terms to its Term control (recordTerms), and the page opens on
   the newest: House Rules opened on 2025-2026 saying "No bills were referred
   to this committee in the 2025-2026 term", its three recordings of that
   term on a tab not shown, where before them it opened on 1997-1998 and its
   one bill (the review of 29 October 2026; six pages). Arriving at the page's
   own address, with no tab named, such a term opens on Videos, and the
   address says so.
   AND A MEMBER WHO ONLY CO-SPONSORS REQUESTS OPENS ON THEM (the owner,
   1 December 2026: "Yes, co-sponsors too"). recordTerms offers them the
   requests term and the page opens on it, where their Prime sponsored tab
   says none: arriving at their page's own address in that term, a member
   the requests name as a co-sponsor and never as the prime sponsor
   (meta.requests' co_by_slug and by_slug) opens on Co-sponsored, and the
   address says so. */
function landingTab(){
  if(!PAGE||!PAGE.data||PAGE_TAB!==0||tabFromPath())return;
  if(PAGE.kind==="member"){
    const R=META.requests||{},s=PAGE.data.slug;
    if(!s||!isReqTerm(PAGE.term)||(R.by_slug||{})[s]||!(R.co_by_slug||{})[s])return;
    PAGE_TAB=MEMBER_TABS.cosponsored;
    tabAddress("cosponsored",true);
    return;
  }
  if(PAGE.kind!=="committee")return;
  const c=PAGE.data;
  if(cmteBills(c).length||cmteSessions(c).length||!cmteRecordings(c).length)return;
  PAGE_TAB=COMMITTEE_TABS.videos;
  tabAddress("videos",true);
}
// The term a record's page opens on: the newest the site publishes. A
// member-elect's newest is the requests term, which has no votes, so their
// Votes tab's own address (a shared ?q= or ?term=all link) opens on the
// newest term that has them (dry run 16, 10 November 2026).
function landingTerm(kind,terms){
  const t=terms.find(published)||terms[0]||"";
  if(kind==="member"&&PAGE_TAB===MEMBER_TABS.votes&&isReqTerm(t))
    return terms.find(x=>!isReqTerm(x)&&published(x))||t;
  return t;
}
function openPage(kind,ref){
  PAGE={kind,data:null,terms:[],term:"",status:"",vfilter:"",vid:"",
        vside:"",vq:"",vtopic:"",vall:false,vopen:{},vshow:0,bshow:0,mshow:0};
  if(kind==="member")voteAddressRead();
  // A member's page has three tabs and a committee's two. Carried over, a
  // member's Votes tab (2) opened a committee on a tab it does not have, and
  // the page drew nothing under the strip.
  PAGE_TAB=0;
  // Or the tab its own address names.
  const tabs_=kind==="member"?MEMBER_TABS:COMMITTEE_TABS;
  if(tabs_[tabFromPath()])PAGE_TAB=tabs_[tabFromPath()];
  // The search chrome belongs to the search, and is down before the index
  // is asked for (staticChromeDown, from WHAT THIS PAGE IS). Left up, the
  // facet panel offered filters for a list that is not on screen and the
  // counter read "2,234 of 2,234 bills" beside one member's name.
  const url=DATA(kind==="member"?`legislators/${ref}.json`
                                :`committee/${ref}.json`);
  const el=$("#results");
  if(el)el.innerHTML=`<p class="src">Loading&hellip;</p>`;
  fetch(url).then(r=>{
    if(!r.ok)throw new Error(`the server answered HTTP ${r.status} for this file`);
    return r.json();
  }).then(d=>{
    PAGE.data=d;
    PAGE.terms=recordTerms(kind,d);
    // The global term follows the page's, because dkey and yearOf resolve a
    // bill number inside it and a card opened here fetches by that key.
    // THE NEWEST TERM THE SITE PUBLISHES, not the newest the record names
    // (6 November 2026): a committee with one meeting posted for the term
    // still to come opened on it, an empty "No bills were referred to this
    // committee in the 2027–2028 term", over the term it has a record of.
    // The new term stays in the Term control, its meeting under it.
    PAGE.term=landingTerm(kind,PAGE.terms);
    if(PAGE.term)term=PAGE.term;
    landingTab();
    renderPage();
    // And on the way in: a member whose newest term is not the site's opens
    // on their own, whose index nothing has asked for either.
    if(PAGE.term)ensurePageTerm().then(renderPage);
    // What is scheduled, for the committee page's own calendar. 13 KB, asked
    // once, and asked AFTER the record it belongs to -- the page is useful
    // without it and must not wait on it. A failure leaves UPCOMING null,
    // which draws nothing rather than claiming nothing is scheduled.
    if(kind==="committee"&&UPCOMING===null){
      fetch(DATA("home.json"))
        .then(r=>r.ok?r.json():null)
        .then(h=>{UPCOMING=(h&&h.upcoming)||[];renderPage();})
        .catch(()=>{});
    }
  })
    .catch(plainRecord);
}

// TWENTY-FIVE AT A TIME. render() drew the first 400 matches and told the
// reader to narrow the search to see the rest, which is the site asking a
// person to do its work: the 2025-2026 term alone matches 2,234 bills with no
// filters at all, and 400 cards is a slow first paint for a list nobody has
// scrolled yet. Then a hundred, which every letter typed drew again: about a
// second a letter on a mid-range phone (the phone audit of 25 October 2026;
// "housing" typed at a phone's pace, CPU slowed four times, held the page
// 6.5 seconds, and 2.2 with twenty-five cards and the shut filter panel left
// alone). Twenty-five cards are about 9,000px on a phone, ten screens, and
// 7,000px on a desktop (measured on the preview the same day); the observer
// below brings the next twenty-five before the reader reaches the end.
//
// This stays ONE renderer, which is the rule here -- render(true) draws the
// same list one page longer rather than a second function appending to it.
// The observer at the bottom of the list is what calls it.
// PAGE_SIZE, not PAGE: PAGE is already the member-or-committee page
// object declared above, and shadowing it emptied every legislator page.
const PAGE_SIZE = 25;
let SHOWN = PAGE_SIZE;
// THE LIST THE LAST DRAW SHOWED, as its rows' keys in order (render, below).
let SHOWN_OF = null;

// A TOPIC LEFT ON WHERE THE LIST HAS NONE (the webinar, 11 November 2026: a
// topic chosen on a past term hid every one of the 2027 bill requests, which
// carry no topics yet, and could be removed only with "clear all"). Taking a
// list whose bills say no topic at all, the filter is dropped, and the count
// line says so for as long as that list is the one on screen.
let TOPIC_NOTE=null;
function dropEmptyTopics(){
  if(!sel.topic.size||focused)return;
  const rows=IDX.filter(inTermOf);
  if(!rows.length||rows.some(b=>b.topic))return;
  TOPIC_NOTE={term,n:sel.topic.size};
  sel.topic.clear();
}
const topicNote=()=>TOPIC_NOTE&&TOPIC_NOTE.term===term&&!sel.topic.size
  ?` (the topic filter was removed: these ${termNoun()} have no topics yet)`:"";

function render(more){
  // A CHANGE TO THE RESULT SET STARTS AGAIN AT THE FIRST PAGE, AND NOTHING
  // ELSE DOES (the owner, 16 November 2026: opening a request card far down
  // the list flashed the footer and jumped back to LSR 2027-0025). Opening or
  // closing a card, a record arriving, a tab chosen inside a card: each
  // redraws through here with no argument, and each used to set the list back
  // to its first twenty-five, so the card opened forty cards down left the
  // page, the page shrank under the reader, and the scroll was clamped to the
  // last card of the first page. The first page is now taken again only where
  // the rows themselves changed (a search, a filter, a term, an order), read
  // where they are made, below; the observer's render(true) draws one page
  // more, as before.
  // A BILL REQUEST'S NUMBER OPENS THE REQUESTS' LIST (the owner, 11 November
  // 2026): a request is no term's (inTermOf), so on any term a search for
  // "2027-0002" listed nothing and offered the list in a sentence under
  // "No bills match". The term is switched to the requests' instead, and the
  // list shows the one request. (A bill's number found in another term is
  // not switched to: that is a different bill.) A bare "0002" is read as a
  // request only on the requests' list itself.
  {const R=META&&META.requests;
   REQ_BARE=!!(R&&term===R.term);
   if(R&&R.term&&term!==R.term&&!focused&&!PAGE&&!window.GR_STATIC
      &&query.trim()&&String((billNumbers(query)||[])[0]||"").startsWith("LSR")){
     term=R.term;const ys=$("#year");if(ys)ys.value=term;
     forgetCardState();REQ_BARE=true;
     ensureTerm(term).then(render);
     return;
   }}
  // A list still waiting for its term's bills says so, and nothing else: no
  // list of the bills that happen to be here (WAITING).
  if(WAITING&&!focused&&!PAGE){
    dropFocusActions();
    const r=$("#results"),c=$("#count");
    if(r)r.innerHTML=`<div class="empty">${esc(WAITING)}</div>`;
    if(c)c.textContent=WAITING;
    return;
  }
  // Page scroll only. The facet panel restores itself inside renderFacets,
  // synchronously, which is the only way it survives the repaint.
  const _y=window.scrollY;
  // And the keyboard's place: the control that has focus now, to be given it
  // back once the list is drawn again (focusKey, by repaint).
  const held=focusKey();
  // A search in words is ordered by how well each bill matches it, until the
  // reader picks an order themselves; a list with no search, or a search for
  // bill numbers, keeps number order -- but EVERY TERM'S BILLS WITH NO
  // SEARCH ARE THE NEWEST ACTION FIRST (Alice, 8 November 2026): in number
  // order they ran every term's HB 1, then every term's HB 2.
  if(!sortChosen){
    const want=query.trim()&&!billNumbers(query)?"best"
      :!query.trim()&&term===ALL_TERMS?"recent":"num";
    if(sortBy!==want){sortBy=want;const so=$("#sort");if(so)so.value=want;}
  }
  wantText();
  dropEmptyTopics();
  let rows=sortRows(IDX.filter(b=>matches(b)));
  // A CHOSEN SPONSOR'S OWN BILLS FIRST, then the bills they co-sponsored,
  // each part in the order chosen (the person, 12 October 2026).
  const bySponsor=sel.sponsor.size>0&&!billNumbers(query);
  if(bySponsor)rows=rows.filter(primeChosen).concat(rows.filter(b=>!primeChosen(b)));
  // THE FIRST PAGE AGAIN only for a list that is not the one last drawn
  // (render's first words): its rows' keys, in their order, with the term,
  // since one number names a bill in every term.
  {const of=rows.map(b=>b.id+"@"+(b.year||b.term||"")).join(",");
   if(!more&&of!==SHOWN_OF)SHOWN=PAGE_SIZE;
   SHOWN_OF=of;}
  const spN=bySponsor?rows.filter(primeChosen).length:0;
  const inTerm=IDX.filter(inTermOf).length;
  // What the search did with the words typed (searchHint), and nothing of why
  // a bill is listed. Nothing when nothing is listed: "the bills' text could
  // not be read" beside "0 of 2,243 bills" is a sentence about a list that is
  // not there.
  const sh=$("#synhint");
  if(sh)sh.textContent=rows.length&&query.trim()&&!billNumbers(query)
    ? searchHint(groupsFor(query.trim())) : "";
  const ids0=billNumbers(query);
  // A focused view is one bill. The count describes a list that is not on
  // screen, and on a bill's own page it read "2,234 of 2,234 bills in the
  // 2025-2026 term" above a single bill.
  // THE COUNT IS ALWAYS THERE. It was empty until a search or a filter took
  // something out, on the argument that "N of N" says nothing. The person,
  // 8 October 2026: "The bill search should always show what number of
  // bills are currently matching the search, even if there are no filters to
  // show the total number of bills for that term, and it also prevents the
  // best match from shifting when you search" -- the count appearing at the
  // first letter typed pushed the Sort select along the row under the
  // reader's eye. With nothing narrowing the list it is the term's whole
  // count, "2,243 bills in the 2025-2026 term" ("33,717 bills across all
  // terms" on the build of 7 October); narrowed, "31 of 2,243 bills in the
  // 2025-2026 term". The requests too, "302 bill requests for 2027": the
  // person said always, and their explainer says what a request is, not how
  // many there are.
  // WRITTEN ONLY WHEN IT SAYS SOMETHING NEW. The count is a live region, and
  // render() runs for far more than a new list -- each page of rows the
  // reader scrolls to, a card opened, a tab in a card, the Sort. While the
  // count was empty with nothing narrowing the list, writing "" over "" was
  // no change at all; a sentence written over the same sentence replaces its
  // text node, and a screen reader may read it out again each time.
  const narrowed=rows.length!==inTerm;
  const said=focused?""
    :ids0
    ?`${rows.length} matching ${termPhrase()}`
    :narrowed
    ?`${rows.length.toLocaleString()} of ${inTerm.toLocaleString()} ${termNoun()} ${termPhrase()}`
    :`${inTerm.toLocaleString()} ${inTerm===1?termNoun().replace(/s$/,""):termNoun()} ${
      termPhrase()}`;
  const ce=$("#count");
  const said2=said?said+topicNote():said;
  if(ce.textContent!==said2)ce.textContent=said2;
  // Same number, different term: say so instead of an empty page.
  const elsewhere=ids0&&!rows.length
    ? IDX.filter(b=>ids0.includes(b.id.toUpperCase())&&b.term&&b.term!==term)
    : [];
  const ids=billNumbers(query);
  // A focused bill is shown on its own, whether or not the current filters
  // would have listed it -- somebody arriving on a shared link has no filters
  // and should still see the bill.
  //
  // DECLARED BEFORE ITS FIRST USE, which is not a style point: const is in the
  // temporal dead zone until this line runs, so reading fb above it threw
  // "Cannot access 'fb' before initialization" and took the whole of render()
  // with it. The page loaded, the data loaded, and nothing listed.
  //
  // AND IT IS THE BILL ITS RECORD IS: the row of the year yearOf gives, which
  // is the year of the record fetched (dkey) and of the address pushed, and
  // not merely the first of its number. A search typed with 2020's HB 703
  // open leaves it out of the list, and Back to it drew the first HB 703 in
  // the index -- 2025's, where that term's index arrived first -- over 2020's
  // record: the owner's page of 6 November 2026, by another road (that day's
  // review).
  const fy=focused?yearOf(focused):"";
  const isFb=b=>b.id===focused&&(!fy||String(b.year)===fy);
  const fb=focused?(rows.find(isFb)||IDX.find(isFb)):null;
  document.querySelector(".shell").classList.toggle("focused",!!fb);
  // NO SORT ON A BILL'S OWN PAGE (the owner's walk of dry run 9, 8 November
  // 2026): Sort orders a list, and one bill is not a list. The search box
  // and the term picker stay; the list brings Sort back.
  {const so=$("#sort");
   if(so&&so.hidden!==!!fb){
     so.hidden=!!fb;
     const lab=so.previousElementSibling;
     if(lab&&lab.tagName==="LABEL")lab.hidden=!!fb;
   }}
  const shown=fb?[fb]:rows.slice(0,SHOWN);
  // WHAT AN LSR IS, in front of the list rather than behind a link, because
  // nobody who has not worked in the building knows the word. Asked for on 18
  // September: "A brief explainer of what LSRs are should appear at the top of
  // the page", and confirmed that it is right to say some are withdrawn.
  // SHORTER, IN ALICE'S WORDS (8 November 2026): three sentences in place of
  // five. innerHTML rather than textContent here because the explainer
  // carries markup; every value in it is the site's own, none is a reader's.
  const req=META.requests&&term===META.requests.term;
  $("#summary").className=req?"count lsrnote":"count";
  if(req){
    $("#summary").innerHTML=requestsNote(rows);
  }else if(!fb&&!(ids&&ids.length>1)&&requestsAhead()){
    // NEXT SESSION'S REQUESTS, OFFERED FROM THE TERM THE SEARCH OPENS ON
    // (Alice, 7 November 2026): the search stays on the newest term, and this
    // says how many requests stand for the next session and opens them. The
    // count is the standing ones (B1): meta's n less the withdrawn, who stay
    // listed in the requests themselves. Gone by itself the night the
    // requests' own session becomes the newest term (requestsAhead).
    const R=META.requests;
    $("#summary").className="count lsrnote";
    $("#summary").innerHTML=`<b>${standingRequests().toLocaleString()} bill requests filed for
      ${esc(reqYear())}</b> &mdash; <button class="link" data-term="${esc(R.term)}">see them<span
      class="sr">: the bill requests for ${esc(reqYear())}</span></button>`;
  }else{
    $("#summary").textContent=fb?"":(ids&&ids.length>1
      ?`Showing ${rows.length} of the ${ids.length} bills you listed.`:"");
  }
  // A heading is a category of the Status filter (statusCat), and a request,
  // which has none, is headed by its own word.
  // COUNTED OVER THE WHOLE RESULT, not over the cards drawn so far: the
  // person, 8 October 2026, "Full totals" -- each heading's number is how
  // many of the list are in that category, "Passed 686" as the sidebar's
  // Passed says 686. It was counted over what is on screen, so that the
  // number matched the cards under it, and the hundred drawn first in the
  // 2025-2026 term (the build of 7 October: one In Progress, then Passed)
  // headed its 686 "Passed 99", a number that grew as the reader scrolled
  // and agreed with nothing else on the page.
  const grpOf=b=>statusCat(b)||chipOf(b);
  const grpN={};
  if(sortBy==="status")for(const b of rows)grpN[grpOf(b)]=(grpN[grpOf(b)]||0)+1;
  // EVERY TERM'S BILLS BY BEST MATCH, A TERM AT A TIME (Alice, 8 November
  // 2026): sortRows puts the newest term's first, and each term is headed
  // as the picker names it, with how many of the whole result are in it,
  // as a Status heading is counted. Not under a chosen sponsor, whose own
  // headings lead the list, as the Status headings give way to them.
  const byTerm=!fb&&!bySponsor&&sortBy==="best"&&term===ALL_TERMS;
  const termN={};
  if(byTerm)for(const b of rows)termN[b.term]=(termN[b.term]||0)+1;
  const termHead=(b,gi,arr)=>byTerm&&(gi===0||arr[gi-1].term!==b.term)
    ?`<h2 class="grp">${esc(termDash(b.term))} Term
       <span>${termN[b.term]===1?"1 bill":`${(termN[b.term]||0).toLocaleString()} bills`}</span></h2>`:"";
  // A LINK, TO THE BILL SEARCH. It was a button that called history.back(),
  // under a label that names a place: opened directly, a bill's page left
  // the site; reached from a member's page, "Back to bill search" went back
  // to the member (the audit of 2 October 2026, S14). The click handler goes
  // back in history only where back IS the search (backIsSearch), so the
  // list returns as it was left; everywhere else this is an ordinary link.
  // The filters in use, above the list (drawFilterBar); none over one bill.
  FBAR_N=fb?null:rows.length;
  drawFilterBar(FBAR_N);
  parkActions(!fb);
  holdHeight($("#results"));
  const spHead=(b,gi,arr)=>!fb&&bySponsor&&(gi===0||primeChosen(arr[gi-1])!==primeChosen(b))
    ?`<h2 class="grp">${primeChosen(b)?"Prime sponsored":"Co-sponsored"}
       <span>${(primeChosen(b)?spN:rows.length-spN).toLocaleString()}</span></h2>`:"";
  $("#results").innerHTML=((rows.length||fb)?shown.map((b,gi,arr)=>`${spHead(b,gi,arr)}${termHead(b,gi,arr)}
    ${!fb&&!bySponsor&&sortBy==="status"&&(gi===0||grpOf(arr[gi-1])!==grpOf(b))
      ?`<h2 class="grp">${esc(grpOf(b)||"No status recorded")}
         <span>${(grpN[grpOf(b)]||0).toLocaleString()}</span></h2>`:""}
    ${b.lsr?lsrCardHtml(b):cardHtml(b,!!fb)}`).join("")+((!fb&&rows.length>SHOWN)?`<p class="more" id="more">Showing ${
      shown.length.toLocaleString()} of ${rows.length.toLocaleString()} — <button
      class="link" data-more="1">show ${Math.min(PAGE_SIZE,rows.length-SHOWN)} more</button></p>`:"")
    :(elsewhere.length
      ?`<div class="empty"><b>Not in the ${esc(termDash(term))} term.</b><br><br>
        ${elsewhere.map(b=>`${esc(b.n)} exists in the
          <button class="link" data-term="${esc(b.term)}">${esc(b.term)}</button>
          term — ${esc(b.title||"")}`).join("<br>")}</div>`
      :emptyResult()));
  // Reaching the end of the list is the request for more of it. The button
  // in the sentinel does the same thing for a keyboard or a reader that never
  // fires an intersection.
  const sentinel=$("#more");
  if(sentinel){
    if(window._moreObs)window._moreObs.disconnect();
    if(window.IntersectionObserver){
      window._moreObs=new IntersectionObserver(es=>{
        if(es.some(e=>e.isIntersecting)){SHOWN+=PAGE_SIZE;render(true);}
      },{rootMargin:"400px"});
      window._moreObs.observe(sentinel);
    }
  }
  syncCards(rows.filter(b=>openCards.has(b.id)).map(b=>b.id));
  if(fb){focusActions(fb.id);placeActions();mountTestify(fb,detail[dkey(fb.id)]);}
  else{dropFocusActions();addressList();}
  showSelectedTab($("#results"));
  // A bill's Hearings tab holds a view with one player (hearingView): its
  // band is measured for the phone, where the player stays at the top.
  vwStick();
  if(facetsShut())facetBadge();else renderFacets();
  refocus(held);
  if(window.scrollY!==_y)window.scrollTo(0,_y);
}

// Opening a bill pushes its own address, so the view can be shared and
// reloaded -- and a reload lands on the static page, which is the one a
// crawler and a reader without JavaScript get. Going back never reloads
// anything, so the search comes back exactly as it was: same filters, same
// query, same place on the page.
function focusBill(id,href){
  focusY=window.scrollY;
  savePlace(focusY);
  // THE BILL CLICKED, IN ITS OWN TERM (6 November 2026). A number is a bill
  // only within a term: under All Terms, HB 703 is 2020's prescription-drug
  // bill and 2025's school-meals bill, and everything that finds the open
  // bill finds it by its number in the term chosen. With All Terms chosen,
  // yearOf fell back to the HB 703 whose term's index arrived first and the
  // head to the first in the list's order, so the "(2020)" result opened
  // 2025's bill at /bill/2025/hb703, or the 2025 head over 2020's record (the
  // owner's report). The link's own year says which was clicked; while it is
  // open the term is its own -- as an address naming it already makes it,
  // and as THE OPEN BILL KEEPS ITS OWN TERM says of the picker -- and the
  // term the reader chose is held and put back when it is closed (unfocus).
  const hy=/(?:^|\/)bill\/(\d{4})\//.exec(href||"");
  const own=hy&&IDX.find(b=>b.id===id&&String(b.year)===hy[1]);
  if(own&&own.term&&own.term!==term){
    if(heldTerm===null)heldTerm=term;
    term=own.term;
  }
  const wasFocused=!!focused;
  focused=id;
  // /bill/2026/hb1123 -- the address a person would paste, and the same
  // shape a legislator's page uses.
  //
  // This used to push "?q=hb1123#2026/HB1123", because the static page's own
  // address belonged to a DIFFERENT document: reloading it fetched the same
  // facts in another layout with no charts, and a reader who pressed F5 got a
  // page that had changed under them. That stopped being true when the
  // renderer was unified. /bill/2026/hb1123.html is this app with one bill
  // open, so reloading the clean address reopens exactly this view.
  const _y=yearOf(id);
  if(_y){
    // The list being left keeps the words it was drawn with in its entry
    // (entryWords), and Back to it draws them (listFromAddress): Back twice
    // from a later search to /bills?status=Passed drew the later words over
    // it (the second review of 7 November 2026). Words typed in the moment
    // before the click, not yet drawn, are taken too.
    if(!wasFocused&&/^\/bills(?:\.html)?\/?$/.test(location.pathname)){
      const ns=entryWords();
      if(ns)try{history.replaceState(ns,"",location.pathname+location.search+location.hash);}catch(_){}
    }
    // The entry names the bill's term too, so Back and Forward open this
    // bill and not another of its number (the popstate handler, below).
    try{history.pushState({focus:id,term},"",
      `${BASE}bill/${_y}/${id.toLowerCase()}`);}catch(_){}
    addressed();
  }
  openBill(id);
  window.scrollTo(0,0);
}

// IS THE PAGE BEFORE THIS ONE THE BILL SEARCH? In the search itself it is
// where this bill's entry in history is the one focusBill pushed over the
// list, which the entry's own state says. A bill the address named when the
// page loaded -- /bills#2025/HB2, which the home page's Latest activity and
// the calendar link to -- pushed nothing: behind it is the home page, another
// site, or nothing at all, and "Back to bill search" did nothing in a new
// tab and went back to the home page from the home page (the review of
// 2 October 2026). There the click draws the list instead (unfocus). On a
// bill's own page back is the search only if the reader came from this
// site's /bills, which the referrer says; a page opened from a link
// elsewhere, a bookmark or a member's page has something else behind it, or
// nothing, and "Back to bill search" must not go there.
// BACK TO SEARCH RESULTS (the person, 10 October 2026: a reader browsing
// bills opens one, reads it, "and once they have the information they need,
// they'd want to back out to the search with their filters and page position
// where they'd left it"). Three parts:
//
// THE LIST'S STATE IS IN ITS ADDRESS (addressList): the term, the ticked
// filters and a chosen order, replaced into /bills as they change -- and the
// words searched where the address already names them (addressSearch's own
// rule: typing does not rewrite the address). So the list a bill was opened
// from can be opened again, by a reload, a link or a page load.
//
// ITS PLACE IS KEPT FOR THIS TAB (savePlace, restorePlace): how far down it
// was and how many bills were drawn, under that address, in sessionStorage,
// and the address itself as the tab's last search. A list opened again at
// that address, by Back or by the link, opens there.
//
// THE LINK (billHead): "Back to search results" above the trail, wherever a
// list is behind the bill -- over the search, always; on a bill's own page,
// where it came from the search (backIsSearch) or this tab has searched. It
// goes back in history where that is the search, which brings it back
// exactly; otherwise it opens the tab's last search at its place.
const PLACE_KEY="gr.place:",LAST_KEY="gr.search";
function ssGet(k){try{return sessionStorage.getItem(k);}catch(_){return null;}}
function ssSet(k,v){try{sessionStorage.setItem(k,v);}catch(_){}}
const onList=()=>!window.GR_STANDALONE&&!PAGE&&!focused
  &&/^\/bills(?:\.html)?\/?$/.test(location.pathname);
function addressList(){
  if(!onList())return;
  const was=new URLSearchParams(location.search),p=new URLSearchParams();
  if(was.get("q"))p.set("q",was.get("q"));
  const terms=(META&&META.terms)||[];
  if(term&&term!==defaultTerm(META))p.set("term",term);
  for(const k of ["status","type","topic","committee","sponsor","party","voteday","rsa"])
    for(const v of sel[k])p.append(k,v);
  // TAGS:BEGIN
  for(const v of sel.tag)p.append("tag",v);
  // TAGS:END
  if(withCosp)p.set("cosp","1");
  if(sortChosen&&sortBy)p.set("sort",sortBy);
  const s=p.toString(),want=location.pathname+(s?"?"+s:"");
  // The entry's words follow the list's at every drawing, so Back to it,
  // after Forward or after a reload, draws what the reader left (the third
  // review of 7 November 2026: they were kept only when a bill was opened,
  // and went stale when the box changed after Back).
  const ns=entryWords();
  if(want!==location.pathname+location.search||ns){
    try{history.replaceState(ns||history.state,"",want+location.hash);addressed();}catch(_){}
  }
  ssSet(LAST_KEY,want);
}
// THE LIST'S WORDS IN ITS OWN ENTRY (the reviews of 7 November 2026). A
// list's address names its words only where a search was run; words typed
// and not run are in no address. The entry holds them, beside its address,
// only where the address does not already say them: no q and no words is a
// list of no words. The state the entry should have, or null where it has it.
function entryWords(){
  const st=history.state&&typeof history.state==="object"?history.state:null;
  const aq=new URLSearchParams(location.search).get("q")||"";
  const want=query!==aq?query:undefined;
  const has=st&&typeof st.words==="string"?st.words:undefined;
  if(want===has)return null;
  const ns=Object.assign({},st||{});
  if(want===undefined)delete ns.words;else ns.words=want;
  return ns;
}
function savePlace(y){
  if(!onList())return;
  ssSet(PLACE_KEY+location.pathname+location.search,
    JSON.stringify({y:y===undefined?window.scrollY:y,shown:SHOWN}));
}
function restorePlace(){
  if(!onList())return;
  let at=null;
  try{at=JSON.parse(ssGet(PLACE_KEY+location.pathname+location.search)||"null");}catch(_){}
  const nav=(typeof performance!=="undefined"&&performance.getEntriesByType)
    ?(performance.getEntriesByType("navigation")[0]||{}).type:"";
  const asked=ssGet("gr.back")==="1";
  if(asked)ssSet("gr.back","");
  if(!at||!(asked||nav==="back_forward"))return;
  if(at.shown>SHOWN){SHOWN=at.shown;render(true);}
  requestAnimationFrame(()=>window.scrollTo(0,at.y||0));
}
if(typeof window!=="undefined"&&window.addEventListener)
  window.addEventListener("pagehide",()=>savePlace());
// Where the link leads when history cannot take the reader back: the tab's
// last search, else the search itself.
const lastSearch=()=>ssGet(LAST_KEY)||"";
function showBack(){
  return !window.GR_STANDALONE||backIsSearch()||!!lastSearch();
}

function backIsSearch(){
  if(!window.GR_STANDALONE)return !!(history.state&&history.state.focus);
  // A bill opened in a new tab came from the search and has no page behind
  // it in this tab: back would do nothing at all.
  if(history.length<2)return false;
  try{
    const r=new URL(document.referrer);
    return r.origin===location.origin&&/^\/bills(?:\.html)?\/?$/.test(r.pathname);
  }catch(_){return false;}
}

function unfocus(y,popped){
  // On a bill's own page there is no list behind it to back out to: the
  // reader arrived at that bill directly. Drawing two thousand cards under
  // an address that names one bill would be the wrong page at the wrong URL,
  // so leaving the bill means leaving the page.
  //
  // Unless Back has put a list's entry back into this page: a bill opened
  // from the search and then reloaded keeps the search's entry, and Back
  // reaches it without a load (the reviews of 7 November 2026). Sending the
  // reader to bare /bills there landed them on the newest term with an
  // empty box, the words gone -- the likeliest road to the empty box the
  // laptop saw. The address Back put back is loaded as it is.
  // A load is not Back to the browser, so the list is told it is
  // (restorePlace), and opens where the reader stood in it.
  if(window.GR_STANDALONE){
    if(popped){ssSet("gr.back","1");location.replace(location.pathname+location.search+location.hash);}
    else location.href=BASE+"bills";
    return;
  }
  // Back out to where the reader was standing when they opened the bill --
  // except when they got here by typing a new search, where the old position
  // belongs to a list that is no longer on screen.
  if(y===undefined)y=focusY;
  focused=null;
  // BUT NOT ON BACK (the laptop's test of 7 November 2026). Back has already
  // put the list's own entry back, /bills?q=HB+703&term=all, and pushing
  // /bills over it threw away the search's words -- the list still showed
  // HB 703's results under /bills?term=all, which a reload or a shared link
  // could not bring back -- and the bill's entry with them, so Forward went
  // nowhere. The list is drawn as that entry's address names it
  // (listFromAddress), so the box, the list and the address agree, and
  // nothing is written over it.
  if(popped){
    // A term the reader chose with the picker while the bill was open is
    // still theirs, and the list is drawn in it (its address follows); a
    // term only held while the bill was open gives way to the entry's.
    const picked=heldPicked?heldTerm:null,order=heldSort;
    heldTerm=null;heldPicked=false;heldSort=null;
    listFromAddress();
    if(picked!==null&&picked!==term){term=picked;forgetCardState();const ys=$("#year");if(ys)ys.value=term;}
    // ...and so is an order chosen there.
    if(order!==null){sortBy=order;sortChosen=true;const so=$("#sort");if(so)so.value=order;}
    // A term whose bills are still on their way is said to be loading, as
    // the picker says it, and drawn when they are here: one fetch each,
    // however many have asked (ensureTerm).
    const want=term===ALL_TERMS?((META&&META.terms)||[]):[term];
    // A term that fails is drawn as far as it came, never left "loading".
    if(want.some(x=>!LOADED.has(x))){
      WAITING=term===ALL_TERMS?"loading every term…":"loading "+term+"…";
      const done=()=>{WAITING="";render();};
      Promise.all(want.map(ensureTerm)).then(done,done);
    }
  }
  else{
    // The term the picker chose while the bill was open, taken now.
    if(heldTerm!==null){term=heldTerm;heldTerm=null;forgetCardState();}
    heldPicked=false;heldSort=null;
    // Leaving a bill named in the address would mean the next refresh
    // reopened it, which is not where the reader is standing. Back to the
    // list's own address rather than the bill's -- with the words where the
    // list's address already names them, as on a bill the address opened
    // over the search (/bills?q=HB+703#2020/HB703, "Back to search results").
    const keep=/^\/bills(?:\.html)?\/?$/.test(location.pathname)?location.search:"";
    try{history.pushState({},"",BASE+"bills"+keep);}catch(_){}
  }
  addressed();
  render();
  window.scrollTo(0,y);
}

// BACK AND FORWARD, WITHIN THIS DOCUMENT. An entry focusBill pushed carries
// the bill it opened; going back from it to the list arrives with no state,
// and that used to be the whole test: no state and a bill open meant "back
// to the list". But a link to a place on the page fires the same event, and
// "Skip to this bill" is one. On a bill's own page -- where it has been the
// first Tab stop since the box stopped taking focus on load -- pressing it
// ran unfocus(), which there leaves for /bills: the skip link threw the
// reader off the bill on all 33,717 bill pages, and on /bills#2025/HB2 it
// shut the bill (the review of 2 October 2026). So: where only the fragment
// moved, nothing is redrawn; and an address that is still a bill's own is
// that bill, whatever its fragment and whichever tab it names.
const BILL_PATH=/^\/bill\/\d{4}\/[a-z]{2,5}\d+(?:\.html)?(?:\/[a-z]+)?\/?$/i;
window.addEventListener("popstate",e=>{
  const f=e.state&&e.state.focus;
  const was=STOOD;
  addressed();
  if(f){
    // An entry focusBill pushed names the bill's term: back in it, with the
    // reader's own term held as focusBill held it, before the number is
    // looked up (THE BILL CLICKED, IN ITS OWN TERM).
    const t=e.state.term;
    const moved=!!t&&t!==term&&IDX.some(b=>b.id===f&&b.term===t);
    if(moved){if(heldTerm===null)heldTerm=term;term=t;}
    // ...on the tab its address names, as a page loaded there opens it: Back
    // to All Terms forgot each card's tab, and Forward to /bill/2020/hb703/text
    // drew the Summary under it (the deep walk of dry run 183).
    const tb=BILL_TABS[tabFromPath()];
    if(tb&&openTab[f]!==tb){
      openTab[f]=tb;
      if(tb==="6"){const y=yearOf(f);
        const row=IDX.find(x=>x.id===f&&(!y||String(x.year)===y))||IDX.find(x=>x.id===f);
        if(row)needVersions(row);}
    }
    // Back from a place on the bill's page to the entry that opened it: the
    // bill is already drawn, and the browser puts the scroll back itself.
    if(focused!==f||moved){focused=f;openBill(f);window.scrollTo(0,0);}
    return;
  }
  if(!focused||was===STOOD||BILL_PATH.test(location.pathname))return;
  unfocus(undefined,true);
});

function openBill(id){
  openCards.add(id);
  // A bill request has no record to ask for: its card opens onto what its row
  // holds (lsrBody).
  if(/^LSR\d/.test(String(id))){repaint();return;}
  // THE KEY OF THE BILL ASKED FOR, taken now and kept (the reviews of 6
  // November 2026). dkey follows the term, and the term moves while a record
  // is on its way: opened from All Terms, 2020's HB 703 holds its own term
  // until Back puts All Terms back, and a record that arrived after that was
  // stored under the key All Terms gives the number -- 2025's -- so 2025's
  // HB 703, opened next, drew 2025's head over 2020's record: the owner's
  // page, on a slow connection.
  const key=dkey(id);
  if(detail[key]){repaint();return;}
  repaint();
  // What went wrong, not merely that something did.
  //
  // This used to report "Detail unavailable" and nothing else, which is how a
  // refresh on a bill page stayed unexplained through two wrong guesses at the
  // cause. A 404, a file that is not JSON, and a refused connection all looked
  // identical from the outside, and they are three different problems.
  const yr=yearOf(id);
  // THE RECORD TRAVELS INSIDE THE PAGE unless it is large. A bill's page used
  // to be a 4.3 KB shell that fetched its record as a second round trip, and
  // for half the bills here that record is 1.3 KB -- so the envelope cost
  // more than the letter and took an extra journey to deliver it. 33,585 of
  // 33,683 records are now in the page; the 98 over 100 KB, which are almost
  // all roll call ballots, keep a file and the page says where it is.
  const url=DATA(`bill/${yr}/${id.toLowerCase()}`);
  const fail=(why)=>{
    detail[key]={events:[],rollcalls:[],stations:[],reports:[],sponsors:[],
      documents:[],amendments:[],next_step:"Detail unavailable",
      _error:why+"\n"+url};
    repaint();
  };
  const take=(txt,where)=>{
    let d;
    try{ d=JSON.parse(txt); }
    catch(_){ throw new Error(`${where} arrived but is not JSON. It starts: ${
      txt.slice(0,80).replace(/\s+/g," ")}`); }
    detail[key]=d; repaint();
  };

  // ON A BILL'S OWN PAGE THE ANSWER IS ALREADY HERE. Either the record
  // itself, or -- for the 98 too large to travel inside a page -- the address
  // of the file holding it. Reading the pointer from this document rather
  // than fetching the page again saves HB1442 from asking for itself before
  // asking for its votes.
  const mine=window.GR_BILL&&
    String(window.GR_BILL).toUpperCase()===`${yr}/${id}`.toUpperCase();
  if(mine){
    const own=document.getElementById("gr-data");
    if(own){
      try{ take(own.textContent,"this page's record"); }catch(e){ fail(e.message); }
      return;
    }
    const here=document.querySelector('meta[name="gr-data"]');
    if(here){
      const u=DATA(here.getAttribute("content").replace(/^\//,""));
      fetch(u).then(r=>{
        if(!r.ok)throw new Error(`the server answered HTTP ${r.status} for ${u}`);
        return r.text();
      }).then(txt=>take(txt,"the record file"))
        .catch(e=>fail(e.message||String(e)));
      return;
    }
  }

  // Otherwise fetch the bill's page and read the record out of it. A script
  // tag with an id is one DOMParser call; the alternative was pulling a
  // JavaScript assignment out of the text by hand.
  // Extensionless, because that is the address the host serves and the one
  // the canonical names. A plain static file server -- the one used to look
  // at this site locally -- serves only the .html form, so a 404 is retried
  // there. In production the first request succeeds and the retry never runs.
  fetch(url).then(r=>r.ok?r:fetch(url+".html")).then(r=>{
    if(!r.ok)throw new Error(`the server answered HTTP ${r.status} for this page`);
    return r.text();
  }).then(html=>{
    const doc=new DOMParser().parseFromString(html,"text/html");
    const node=doc.getElementById("gr-data");
    if(node)return take(node.textContent,"the record in that page");
    const ptr=doc.querySelector('meta[name="gr-data"]');
    if(!ptr)throw new Error("that page carries neither the record nor a link to it");
    const u=DATA(ptr.getAttribute("content").replace(/^\//,""));
    return fetch(u).then(r=>{
      if(!r.ok)throw new Error(`the server answered HTTP ${r.status} for ${u}`);
      return r.text();
    }).then(txt=>take(txt,"the record file"));
  }).catch(e=>fail(e.message||String(e)));
}

document.addEventListener("click",e=>{
  // Swap the still for a real player only when asked. Eight iframes on one
  // page would each pull YouTube's payload before anyone pressed play.
  const stub=e.target.closest("[data-embed]");
  if(stub){
    const [vid,from,pid]=stub.dataset.embed.split("|");
    // The button is replaced by the player, so where the button had focus
    // the player takes it: left on nothing, the next Tab press started from
    // the top of the record (S1). Only then -- a time pressed under the
    // player builds it through this same click and keeps its own focus.
    const had=document.activeElement===stub;
    stub.outerHTML=`<iframe id="yt_${pid}" allow="autoplay" allowfullscreen
      src="https://www.youtube-nocookie.com/embed/${vid}?start=${from}&autoplay=1&enablejsapi=1${stub.dataset.cc?"&cc_load_policy=1":""}"
      title="${esc(stub.dataset.title||"Hearing recording")}"></iframe>`;
    const frame=had&&document.getElementById("yt_"+pid);
    if(frame&&frame.focus)frame.focus({preventScroll:true});
    return;
  }
  const seek=e.target.closest("[data-seek]");
  if(seek){
    const [pid,t]=seek.dataset.seek.split("|");
    const box=document.querySelector(`[data-player="${pid}"]`);
    let f=document.getElementById("yt_"+pid);
    if(!f){
      // Load it AT the time that was asked for. This used to click the stub,
      // which builds the player at the opening offset -- a few seconds to five
      // minutes before the bill -- and then post seekTo to an iframe created
      // one line earlier. YouTube's API is not listening until the frame has
      // loaded, so the message went nowhere and the video sat at a different
      // time from the button that had just been pressed. That is the mismatch
      // between the player's own clock and the times printed beside it.
      const st=box&&box.querySelector("[data-embed]");
      if(st){
        const [vid,,p2]=st.dataset.embed.split("|");
        st.dataset.embed=`${vid}|${Math.max(0,Math.floor(Number(t)))}|${p2}`;
        st.click();
        f=document.getElementById("yt_"+pid);
        if(f)f.scrollIntoView({block:"nearest"});
        return;
      }
    }
    if(f){
      // seekTo over postMessage keeps playback going instead of reloading.
      f.contentWindow.postMessage(JSON.stringify(
        {event:"command",func:"seekTo",args:[Number(t),true]}),"*");
      f.scrollIntoView({block:"nearest"});
    }
    return;
  }
  // These three live INSIDE an expanded bill card, which a member's and a
  // committee's page now draw too, so they redraw whichever view is up.
  const an=e.target.closest(".anmore");
  if(an){
    const id=an.dataset.an;
    const opening=!anOpen.has(id);
    opening?anOpen.add(id):anOpen.delete(id);
    clampAnalysis();
    // THE KEYBOARD STAYS WITH WHAT THE READER IS LOOKING AT. The button sits
    // under the text it opens, so opening HB 2's analysis carried it, and
    // the focus on it, 12,000px down the page while the reader was still at
    // the top of the text (the audit of 2 October 2026, M13). Opened, focus
    // goes to the start of the text that has just been shown -- as "Show 3
    // more" below puts it on the first line it reveals -- and "Show less" is
    // at the end of it, a Tab away. Shut, the button is brought back into
    // view, since the text it was under has gone from above it.
    const text=an.closest(".anbox")&&an.closest(".anbox").querySelector(".antext");
    if(opening&&text){text.tabIndex=-1;text.focus({preventScroll:true});}
    else if(!opening&&an.scrollIntoView)an.scrollIntoView({block:"nearest"});
    return;
  }
  const seg=e.target.closest("[data-seg]");
  if(seg){const[bid,i,which]=seg.dataset.seg.split("|");const k=`${bid}|${i}`;
    segSel[k]=segSel[k]===which?null:which;repaint();return;}
  const rt=e.target.closest("[data-routine]");
  if(rt){const id=rt.dataset.routine;
    showRoutine.has(id)?showRoutine.delete(id):showRoutine.add(id);
    repaint();return;}
  const f=e.target.closest("[data-full]");
  if(f){const k=f.dataset.full;fullOpen.has(k)?fullOpen.delete(k):fullOpen.add(k);repaint();return;}
  // "Show 3 more", in How it got here: the hidden lines open where they are,
  // with no redraw, and the keyboard lands on the first of them, since the
  // button it was on is gone. jOpen keeps them open through the next redraw.
  const jm=e.target.closest("[data-jmore]");
  if(jm){
    jOpen.add(jm.dataset.jmore);
    const ul=jm.closest(".jl");
    const shut=ul?[...ul.querySelectorAll("li[hidden]")]:[];
    for(const li of shut)li.hidden=false;
    jm.closest("li").remove();
    if(shut[0]){shut[0].tabIndex=-1;shut[0].focus({preventScroll:true});}
    return;}
  // The bill search's own groups. The Laws page draws its filters with the
  // same classes and opens them itself (build_rsa's LANDING_JS).
  const g=e.target.closest("#facets .fhead");
  if(g){if(g.dataset.g==="rsa"&&!openGroups.has("rsa"))rsaReopen();
    openGroups.has(g.dataset.g)?openGroups.delete(g.dataset.g):openGroups.add(g.dataset.g);renderFacets();return;}
  // The phone's filter disclosure. The class goes on .shell rather than on
  // the panel because the stylesheet has to move three things -- the button,
  // the panel and the results -- and one of them is the element being shown.
  const ftb=e.target.closest("#ftoggle");
  if(ftb){
    const sh=document.querySelector(".shell");
    const open=sh.classList.toggle("fopen");
    ftb.setAttribute("aria-expanded",open?"true":"false");
    if(open)renderFacets();
    return;}
  const un=e.target.dataset.unpick;
  if(un){sel.sponsor.delete(un);render();return;}
  // A pill's × in the filters in use, and its Clear all (filterBarHtml).
  const ux=e.target.closest&&e.target.closest("[data-unfilter]");
  if(ux){unfilter(ux.dataset.unfilter,ux.dataset.v,e.detail===0,
    [...document.querySelectorAll(".fbar .fx")].indexOf(ux));return;}
  if(e.target.closest&&e.target.closest("[data-fclear]")){clearFilters(e.detail===0);return;}
  // Left click opens in place; a modified or middle click falls through to
  // the anchor and gets the static page in a new tab, which still works.
  // On a record page there is no search list to come back to, so the arrow
  // is left to be an ordinary link to the bill's own page.
  const dt=PAGE?null:e.target.closest("a.cnum");
  if(dt&&e.button===0&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){
    e.preventDefault();
    focusBill(dt.closest(".card").dataset.id,dt.getAttribute("href"));return;}
  // "Back to bill search" is a link to the search. Where the page before
  // this one in history is the search itself, a plain click goes back to it
  // instead, so the list comes back as the reader left it -- same filters,
  // same place. In the search with something else behind the bill, the list
  // is drawn here, where its bills already are, and not fetched again. A
  // modified or middle click, and a bill's own page with anything else
  // behind it, are left to the link.
  if(e.target.closest("[data-back]")){
    if(e.button===0&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){
      if(backIsSearch()){e.preventDefault();history.back();}
      else if(!window.GR_STANDALONE){e.preventDefault();unfocus();}
      else ssSet("gr.back","1");
    }
    return;}
  // The same thing the observer does, for a keyboard, a reader, or a
  // browser with no IntersectionObserver. The button is replaced by the rows
  // it asked for, so the keyboard goes to the first of them: left on nothing,
  // the next Tab press started from the top of a list two hundred bills long
  // (the review of 2 October 2026). The observer moves nothing.
  if(e.target.closest("[data-more]")){
    const from=SHOWN;
    SHOWN+=PAGE_SIZE;render(true);
    const next=$("#results").querySelectorAll(".card")[from];
    const head=next&&next.querySelector(".ctitle");
    if(head&&head.focus)head.focus({preventScroll:true});
    return;}
  // Everything below reads .card. A member's or a committee's page has none,
  // so a tab click here threw on tab.closest(".card").dataset and the tab did
  // nothing. Those pages have their own handler, registered above.
  if(PAGE)return;
  const head=e.target.closest(".card .ctitle")||cardBackground(e);
  if(head){const id=head.closest(".card").dataset.id;
    if(term===ALL_TERMS){const own=head.closest(".card").querySelector("a.cnum");
      if(own){location.href=own.href;return;}}
    if(openCards.has(id)){openCards.delete(id);render();}else openBill(id);return;}
  // A tally in the Summary: the Votes tab, at that vote's card, where the bill is open.
  const vl=e.target.closest("a[data-vote]");
  if(vl&&e.button===0&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){
    const vc=vl.closest(".card[data-id]");
    if(vc){
      e.preventDefault();
      const cid=vc.dataset.id;
      openTab[cid]="1";
      if(focused===cid)tabAddress("votes");
      try{history.replaceState(history.state,"",location.pathname+location.search+"#"+vl.dataset.vote);}catch(_){}
      VOTE_JUMP=vl.dataset.vote;
      render();jumpToVote();return;}}
  // A card's own tab: a chamber's page has tabs of its own (chamberStrip).
  const tab=e.target.closest(".card .tab");
  if(tab){
    const cid=tab.closest(".card").dataset.id;
    openTab[cid]=tab.dataset.t;
    // WHEREVER A BILL IS OPEN, not only on its own page. GR_BILL is set by
    // build_bill_pages and by nothing else, so opening a bill from the search
    // page and switching tabs left the address on /bill/2012/hb1181 however
    // many tabs you walked -- the reader could not link to what they were
    // looking at, and the same click on the same card put a different address
    // in the bar depending on how they arrived. focused===cid is the real
    // condition: it says this card is the one open, which is what makes its
    // tab the page's subject. openBill already pushes the bill's own address
    // in the search view, so there is a path here for tabAddress to append to.
    if(focused===cid)tabAddress(slugOf(BILL_TABS,tab.dataset.t));
    // The versions index is fetched when the tab is opened and not before,
    // which is the whole reason it is a separate file.
    if(tab.dataset.t==="6"){
      // The bill drawn, of the year its record is (yearOf), not the first of
      // its number in the index: 2025's HB 2 opened from All Terms asked for
      // 2023's versions and stayed on "Loading the versions…" (the reviews
      // of 6 November 2026).
      const y=yearOf(cid);
      const row=IDX.find(x=>x.id===cid&&(!y||String(x.year)===y))||IDX.find(x=>x.id===cid);
      if(row)needVersions(row);
    }
    render();return;}
  // Picking a version, or switching between what changed and the full text.
  const vb=e.target.closest("[data-ver]");
  if(vb){
    const [key,j]=vb.dataset.ver.split("|");
    VPICK[key]=+j;
    const row=IDX.find(x=>verKey(x)===key);
    if(row){needVersions(row);}
    render();return;}
  const vm=e.target.closest("[data-vmode]");
  if(vm){
    const [key,mode]=vm.dataset.vmode.split("|");
    VMODE[key]=mode;
    const row=IDX.find(x=>verKey(x)===key);
    if(row){needVersions(row);}
    render();return;}
  // An amendment's own text, opened one at a time.
  const va=e.target.closest("[data-vamd]");
  if(va){
    const [key,j]=va.dataset.vamd.split("|");
    const ix=VERS[key], a=ix&&(ix.amendments||[])[+j];
    if(a&&VTEXT[a.text_url]===undefined){
      VTEXT[a.text_url]=undefined;
      fetch(DATA(a.text_url.replace(/^\//,"")))
        .then(r=>r.ok?r.text():Promise.reject(new Error("HTTP "+r.status)))
        .then(x=>{VTEXT[a.text_url]=x;repaint();})
        .catch(()=>{VTEXT[a.text_url]=null;repaint();});
    }
    render();return;}
  // THE TERM BUTTONS AND NOTHING ELSE: "exists in the X term" and the
  // requests' offer are button.link[data-term]. A glossary mark is a
  // span[data-term] too, with its tooltip inside it (components.js, arm), and
  // a click on the tooltip's words set the term to "FN" -- an empty picker,
  // idx/FN.json asked for, and the open bill drawn as another of its number
  // (the review of 6 November 2026).
  const jt=e.target.closest("button[data-term]");
  // Its bills fetched first where they are not here yet: a request's
  // number is offered next session's requests (requestOffer), which no
  // search has loaded.
  if(jt){term=jt.dataset.term;$("#year").value=term;forgetCardState();ensureTerm(term).then(render);return;}
  // A part of a search that found nothing, offered on its own. Chosen from
  // the keyboard (a click with no pointer behind it), the focus goes to the
  // search box, which now holds the word: drawing the list again takes the
  // button away, and the focus was left on nothing.
  const jq=e.target.closest("[data-q]");
  if(jq){query=jq.dataset.q;$("#q").value=query;clearTimeout(QDRAW);addressSearch(query);render();
    if(e.detail===0)$("#q").focus();
    return;}
  // The Laws Changed box's words go with its filter: they named it.
  if(e.target.id==="clear"){Object.values(sel).forEach(s=>s.clear());withCosp=false;rsaText="";RSA_OFF.open=false;render();return;}
});
document.addEventListener("change",e=>{
  if(PAGE)return;                       // the facet checkboxes are not drawn there
  if(e.target.id==="cosp"){withCosp=!!e.target.checked;render();return;}
  const f=e.target.dataset.f;if(!f)return;
  e.target.checked?sel[f].add(e.target.value):sel[f].delete(e.target.value);render();});
// TAGS:BEGIN
// The Tags group's box (tagGroup), as the Topic group's is heard below.
document.addEventListener("input",e=>{
  if(PAGE||e.target.id!=="gbox")return;
  tagFilter=e.target.value;renderFacets();
  const b=document.getElementById("gbox");if(b){b.focus();b.setSelectionRange(b.value.length,b.value.length);}
});
// TAGS:END
// A law offered under the Laws Changed box, pressed, or its Clear (rsaGroup):
// the keyboard into the box only for a click with no pointer behind it.
document.addEventListener("click",e=>{
  const pk=e.target.closest&&e.target.closest("[data-rsapick]");
  if(!pk||PAGE)return;
  rsaChoose(pk.dataset.rsapick||"",e.detail===0);
});
// THE LAWS CHANGED BOX, heard where it is drawn (rsaGroup, the person, 26
// October 2026). #facets is drawn once and its groups into it, so these
// outlive every drawing of the box; and Escape on an open list is the list's
// before it reaches the document, whose Escape shuts the phone's panel.
{const fx=$("#facets");if(fx&&fx.addEventListener){
  const shut=()=>{clearTimeout(RSADRAW);RSA_OFF.open=false;RSA_OFF.act="";RSA_OFF.miss=null;rsaPaint();};
  // THE BOX SAYS WHAT IS CHOSEN once the reader is done with it (the review
  // of 26 October 2026). With RSA 91-A chosen, the box emptied, or "tax"
  // typed and left, still listed 91-A's 29 bills under ?rsa=91-A while the
  // box read as nothing chosen, or as tax. Now an emptied box takes the law
  // away, as Clear does, after the pause in typing, on Return or on leaving
  // it; and words that chose nothing give way to the chosen law's number when
  // the box is left or Escape is pressed.
  const back=()=>{const ch=sel.rsa.size?[...sel.rsa][0]:"";if(!ch||rsaText===ch)return;
    rsaText=ch;const b=document.getElementById("rsabox");if(b)b.value=ch;};
  const emptied=()=>!String(rsaText||"").trim()&&sel.rsa.size>0;
  // A NUMBER TYPED WHOLE IS CHOSEN ON LEAVING, as Return chooses it (the
  // review of 26 October 2026): "91-A" typed and the box left by a tap
  // elsewhere still read 91-A over a list that it did not filter, with no
  // badge and no line -- where before this filter's box, typing 91-A filtered
  // by itself. A number no bill changes ("91") is not, and words stay as
  // typed. The number is the one read as the box lost the focus (`was`), but
  // only while the box still reads what it read then: left by ticking
  // Withdrawn, the tick's click and change narrowed the list before the box
  // was heard to be left, and no bill left in it changed 91-A; but an offer,
  // a section, Clear or Clear all pressed after "540" or "91-A:" changes the
  // box's words, and what was pressed is what is chosen (the review of 26
  // October 2026), and a snapshot left by a press that brought no click is
  // never taken for words typed since.
  let was=null;
  const leave=()=>{const w=was;was=null;if(RSA_OFF.open)shut();
    if(emptied())return rsaChoose("");
    const a=w&&w.t===rsaText?w.a:rsaNumber();
    if(a&&!sel.rsa.has(a))return rsaChoose(a);
    back();};
  fx.addEventListener("input",e=>{
    if(!e.target||e.target.id!=="rsabox")return;
    rsaText=e.target.value;RSA_OFF.open=true;RSA_OFF.act="";RSA_OFF.miss=null;rsaLawsLoad();
    // A colon typed asks for the sections, which are offered by heading.
    const T=rsaTyped(rsaText);if(T&&T.sec)rsaHeadsLoad();
    clearTimeout(RSADRAW);RSADRAW=setTimeout(()=>{if(emptied())rsaChoose("");else rsaPaint(true);},FO_WAIT);
  });
  fx.addEventListener("keydown",e=>{
    if(!e.target||e.target.id!=="rsabox")return;
    const k=e.key;
    if(k==="ArrowDown"||k==="ArrowUp"){
      clearTimeout(RSADRAW);RSA_OFF.open=true;
      const rows=rsaOffers(rsaText).rows;
      if(!rows.length){rsaPaint(true);return;}
      e.preventDefault();
      const i=rows.findIndex(r=>r.a===RSA_OFF.act);
      RSA_OFF.act=rows[k==="ArrowDown"?(i+1)%rows.length:i<=0?rows.length-1:i-1].a;
      rsaPaint();
    }else if(k==="Enter"){
      e.preventDefault();
      const a=rsaEnter();
      if(a||emptied())rsaChoose(a,true);
      // Nothing to choose: the line under the box says why.
      else{clearTimeout(RSADRAW);RSA_OFF.open=true;RSA_OFF.miss=rsaText;rsaPaint(true);}
    }else if(k==="Escape"){
      const st=rsaState();
      if(st.rows.length||st.note){e.preventDefault();e.stopPropagation();shut();back();}
    }else if(k==="Tab"){
      // Tab leaves the box as its keydown is heard, before the focus moves:
      // what that chooses is drawn with the focus still in the box, so Tab
      // goes on from there to where it was sent (the review of 26 October
      // 2026: chosen once the focus had gone on, the drawing took away Read
      // the law, or the bill, it had gone to, and the focus fell to the page).
      leave();
    }
  });
  // Left otherwise -- a press, a tap, a phone's Done -- the list shuts and the
  // box says what is chosen, the focus left where it went; but not when the
  // box was only drawn again and the focus put back in it.
  const left=()=>{const b=document.getElementById("rsabox");if(!b||b!==document.activeElement)leave();else was=null;};
  // AND NOT UNTIL A PRESS'S CLICK IS HEARD (the review of 26 October 2026).
  // Pressed with the list open, Clear, an offer, "Read the law" and Clear all
  // filters took the focus from the box, the list shut under the pointer
  // before it was let go, what was pressed moved up from under it, and no
  // click came: Clear did not clear. A press and the focus it takes come in
  // one task, so `pressing` is true for that task alone and cannot outlast it
  // (a flag cleared by the release stayed set where the release never reached
  // the page, and the box left later by the keyboard waited on a press long
  // over). A tap's click comes in the same task as the focus it takes,
  // before anything set going by it.
  let pressing=false;
  const heard=()=>setTimeout(left,0);
  document.addEventListener("pointerdown",()=>{pressing=true;setTimeout(()=>{pressing=false;},0);},true);
  fx.addEventListener("focusout",e=>{
    if(!e.target||e.target.id!=="rsabox")return;
    was={t:rsaText,a:rsaNumber()};
    if(pressing)document.addEventListener("click",heard,{once:true});else heard();
  });
}}
// THE SPONSOR FILTER OFFERED FOR A NAME IS TAKEN IN PLACE (sponsorHint, 17
// October 2026). The name typed lists nothing, so it leaves the box, and the
// person is ticked as the one sponsor chosen; the list and its address follow.
// A click with a modifier key is left to the link, which opens the same
// address in a new tab.
document.addEventListener("click",e=>{
  const sp=e.target.closest&&e.target.closest("[data-sponsor]");
  if(!sp||PAGE||e.ctrlKey||e.metaKey||e.shiftKey||e.button)return;
  if(e.preventDefault)e.preventDefault();
  query="";$("#q").value="";clearTimeout(QDRAW);addressSearch("");
  sel.sponsor.clear();sel.sponsor.add(sp.dataset.sponsor);render();
  if(e.detail===0)$("#q").focus();
});
// THE VOTES TAB'S FIND, AS YOU TYPE (the webinar pass of 23 October 2026: it
// filtered only on Return or on leaving the box, and after Return the focus
// fell to the page). A pause in typing draws the list; the box keeps the
// focus and the caret, as the sponsor box below does.
let VQDRAW=null;
document.addEventListener("input",e=>{
  if(PAGE&&e.target.dataset&&e.target.dataset.pf==="vq"){
    const v=e.target.value;clearTimeout(VQDRAW);
    VQDRAW=setTimeout(()=>{if(!PAGE||PAGE.vq===v)return;PAGE.vq=v;PAGE.vshow=0;voteAddress();renderPage();
      const b=document.querySelector('input[data-pf="vq"]');
      if(b){b.focus({preventScroll:true});const n=b.value.length;b.setSelectionRange(n,n);}},250);
    return;}
  if(e.target.id==="sbox"||e.target.id==="tbox"){
    const id=e.target.id;
    if(id==="sbox")sponsorFilter=e.target.value;else topicFilter=e.target.value;
    renderFacets();
    const b=document.getElementById(id);if(b){b.focus();b.setSelectionRange(b.value.length,b.value.length);}}});
// AN OFFERED SEARCH, TAKEN, IS THE ONE THE ADDRESS NAMES. A reader who
// arrived at /bills?q=vacine%20exemption and took "vaccine exemption (12)"
// was shown the twelve bills under an address that still named the
// misspelling: a reload, or the link sent to somebody else, said "No bills
// match" (2 October). Only an address that names a search is rewritten; one
// that names none is left as it is, as typing in the box leaves it.
//
// AND A SEARCH THE READER RAN IS IN THE ADDRESS (`always`). Typing "HB 2" and
// Return on /bills left the address /bills, where the same search from the
// home page is /bills?q=HB%202: it could not be reloaded, bookmarked or sent
// to anybody (the audit of 2 October 2026, M16). Return and the Search button
// name the search in the address whether or not it named one; from then on
// it does name one, so typing keeps it in step, and an emptied box takes the
// search out of it again. Replaced, not pushed: the page is the same page.
function addressSearch(q,always){
  try{
    const p=new URLSearchParams(location.search);
    const had=p.get("q");
    if((had==null&&!always)||(had||"")===q)return;
    if(q)p.set("q",q);else p.delete("q");
    const s=p.toString();
    history.replaceState(history.state,"",location.pathname+(s?"?"+s:"")+location.hash);
    addressed();
  }catch(_){}
}
// Running a search from one bill's own view means leaving that bill, so it
// waits to be told. Everywhere else the list narrows as you type, which is
// what a search box on a list should do.
function submitSearch(){
  query=$("#q").value;
  // From a member's or a committee's page, searching means going to the bill
  // search -- that is where results are drawn. Running render() here wrote
  // the list over the record instead, and the only way back was a reload.
  //
  // AND FROM A BILL'S OWN PAGE, which keeps the box. There the search left
  // for /bills by unfocus(), which carries nothing: the words were thrown
  // away and the reader landed on the whole list with an empty box, and the
  // address written for the search went onto the bill's own entry in history
  // instead, /bill/2025/hb2?q=housing (the review of 2 October 2026). It goes
  // where the others go, with the words -- and with the term, where the
  // bill's is not the newest, since /bills opens on the newest unless told.
  // The term picker is not on a bill's own page (staticChromeDown hides it),
  // so the term is the bill's own.
  if(PAGE||window.GR_STATIC||window.GR_STANDALONE){
    const to=[];
    const newest=((META&&META.terms)||[])[0];
    if(window.GR_STANDALONE&&!PAGE&&term&&newest&&term!==newest)
      to.push("term="+encodeURIComponent(term));
    // Half an emoji is not an address: encodeURIComponent throws on a
    // surrogate with no partner (find.js, _fwell).
    if(query)to.push("q="+encodeURIComponent(
      query.replace(/[\uD800-\uDFFF]/gu,"\uFFFD")));
    location.href=BASE+"bills"+(to.length?"?"+to.join("&"):"");
    return;
  }
  // From a bill opened in the search, running the search means leaving that
  // bill. Back out to the top: the scroll position from before it was opened
  // belongs to a list that is no longer the one on screen. unfocus() has
  // pushed /bills by the time the search is written into the address, so it
  // is the list's entry that names it.
  if(focused){unfocus(0);addressSearch(query,true);return;}
  // On the list the results narrow as they type, a moment behind the typing
  // (QWAIT). Return means they have finished: draw now, let go of the
  // keyboard and bring the first result up to where they are looking.
  clearTimeout(QDRAW);
  addressSearch(query,true);
  render();
  $("#q").blur();
  const first=$("#results")&&$("#results").querySelector(".card");
  if(first)first.scrollIntoView({block:"start",behavior:"smooth"});
}
/* THE LIST IS DRAWN WHEN THE TYPING PAUSES, NOT ON EVERY LETTER. Each letter
   drew the whole list again before the next could be typed: across all
   terms that is 33,000 bills read for "s", "sc", "sch" ... and the letters
   of "college students voting rights act" kept a desktop busy for 36
   seconds, at five seconds a letter on a phone (2 October). /search has
   waited 120 ms since it was written; this box does now. Return, and the
   Search button, draw at once (submitSearch). */
let QDRAW=0;
const QWAIT=120;
// ACROSS EVERY TERM, LONGER. A drawing there reads 33,717 bills, and on a
// phone it held the page for one to three seconds; at 120 ms a letter typed
// at an ordinary pace started a fresh one every time, and "college tuition"
// took 13 seconds to type (the review of 2 October 2026). 400 ms is under the
// gap a reader leaves when they stop to look.
const QWAIT_ALL=400;
$("#q").addEventListener("input",e=>{
  // No live narrowing on a record page: there is no list under it to narrow,
  // and render() would replace the record with one.
  if(focused||PAGE||window.GR_STATIC)return;
  query=e.target.value;
  clearTimeout(QDRAW);
  // An address that names a search names the one on screen (addressSearch).
  QDRAW=setTimeout(()=>{addressSearch(query);render();},
                   term===ALL_TERMS?QWAIT_ALL:QWAIT);
});

// THE FILTERS OFFERED AS THE BOX IS TYPED IN (filterOffers, filterCombo): a
// topic or a committee by its name. Return takes the offer the arrow keys
// are on, and with none searches the words, as it did before there were any.
const QOFFERS=filterCombo($("#q"),{offers:billOffers,choose:takeOffer,label:"Filters that match the words typed"});
$("#q").addEventListener("keydown",e=>{
  if(e.key==="Enter"){e.preventDefault();if(QOFFERS.enter())return;submitSearch();}
});
$("#qgo").addEventListener("click",submitSearch);
// "/" JUMPS TO THE SEARCH BOX, BUT NEVER OUT OF SOMETHING BEING TYPED IN.
// The only exemption used to be the bill-search box itself, so anywhere else
// the key was eaten. Checked with a real keypress rather than a synthetic
// event, in the Report a problem box on /bill/2025/hb1.html: keydown key "/",
// target TEXTAREA, isTrusted true -- the textarea's value did not change and
// focus moved to #q. A reader typing "and/or", a date, or a citation into the
// box we give them for telling us the record is wrong loses the character and
// their place. The hint that taught this shortcut is no longer on any page, so
// nobody is pressing "/" on purpose; what remains is a key that goes missing.
//
// Every field that takes typing is left alone -- the header search (#findq) is
// an input and was eating it too, and select and contenteditable are here so
// the next field added does not have to rediscover this. The whole report box
// is exempt including its Send button: nothing inside the box a reader is
// filling in should move them out of it.
const typingIn=el=>!!el&&(/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)
  ||el.isContentEditable||!!(el.closest&&el.closest(".report")));
document.addEventListener("keydown",e=>{
  if(e.key==="/"&&!typingIn(e.target)){e.preventDefault();$("#q").focus();$("#q").select();}
  // ESCAPE SHUTS THE PHONE'S FILTER PANEL, from inside it or from its button,
  // and leaves the keyboard on the button that opens it -- as it does for the
  // sections menu and the search. It did nothing here (the audit of
  // 2 October 2026, M17).
  if(e.key==="Escape"&&e.target.closest&&e.target.closest("#facets,#ftoggle")){
    const sh=document.querySelector(".shell"),ftb=$("#ftoggle");
    if(sh&&ftb&&sh.classList.contains("fopen")){
      sh.classList.remove("fopen");ftb.setAttribute("aria-expanded","false");ftb.focus();}
  }
  // Tabs carry role="tab", and a screen reader user is told they are tabs, so
  // the arrow keys have to work. They did nothing before.
  const tab=e.target.closest&&e.target.closest(".tab");
  if(tab&&(e.key==="ArrowLeft"||e.key==="ArrowRight"||e.key==="Home"||e.key==="End")){
    const tabs=[...tab.parentElement.querySelectorAll(".tab")];
    const i=tabs.indexOf(tab);
    const to=e.key==="Home"?0:e.key==="End"?tabs.length-1
      :(i+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length;
    // The click redraws the strip, which destroyed the tab just focused and
    // sent focus to <body>: every arrow press lost the keyboard's place.
    // Focus goes back to the tab of the same identity in the new strip.
    const next=tabs[to];
    const again=next.id?`#${CSS.escape(next.id)}`
      :next.dataset.pt!==undefined?`.tab[data-pt="${next.dataset.pt}"]`:null;
    e.preventDefault();next.click();
    const fresh=again&&document.querySelector(again);
    (fresh||next).focus();
  }});


// THE SESSION DAY'S VOTES, DRAWN BY THE FUNCTIONS THE BILL PAGES USE.
//
// build_session_pages.py writes the day as static HTML and leaves each counted
// vote as an empty .svote with the count beside it in words. A ROLL CALL IS
// DRAWN WITH THE VOTES TAB'S OWN DISPLAY (the person, 9 October 2026, v2:
// "Don't add a click to see how each member voted, the live site already has
// that functionality in the votes tab by clicking the bar chart or the
// Democrat Yes, Democrat No ..."): its ring and its party rows, which show the
// members when pressed. The ballots are the bill's own record -- the day's
// .svote names the bill and the place of the roll call's card on its Votes tab
// (data-bill, data-card) -- fetched the first time the day is drawn, one
// record a bill. A division, and a roll call whose record will not come, is
// drawn as before with simpleDonut, from the payload at the foot of the page.
//
// Nothing here is required for the page to be true: the count, which side
// prevailed and what it did to the bill are all in the HTML already.
// ONE BILL'S RINGS WHEN ITS RECORD COMES (the phone audit of 25 October
// 2026): a day of 29 bills redrew all 40 rings as each record arrived, and a
// mid-range phone froze for seconds. `only` is the bill whose record came;
// with none, every ring is drawn.
let SESSV=null;        // {votes: payload}; the bills' records are BILL_RECS
function drawSessionVotes(only){
  if(!SESSV)return;
  const slots=document.querySelectorAll(".svote[data-vote]");
  for(const slot of slots){
    const key=slot.getAttribute("data-bill"), card=slot.getAttribute("data-card");
    if(only&&key!==only)continue;
    const n=parseInt(slot.getAttribute("data-vote"),10), v=SESSV.votes[n];
    let html="";
    try{
      if(key&&card!=null){
        // A term's roll calls on no bill ("nobill/2025-2026") are a record
        // of their own, drawn as the member Votes tab draws them.
        const nb=key.indexOf("nobill/")===0;
        (nb?nobillRecord:billRecord)(key,drawSessionVotes);
        const d=BILL_RECS[key], rc=d&&(d.rollcalls||[])[+card];
        if(rc&&(rc.members||[]).length){
          const id=nb?`NB-${key.split("/")[1]}`:key.split("/")[1];
          html=donut(id,+card,rc);
        }
      }
      if(!html&&v)html=simpleDonut(v,"session",n);
    }catch(e){html="";}
    if(html&&slot.innerHTML!==html)slot.innerHTML=html;
  }
}
// VIEW THE REPORT (the owner's words, 23 October 2026): a term's list of
// votes not on a bill links a session day's fold by its id, "#rep-2026-H-290"
// (vote_passage.report_html), and a link to a shut fold should open it.
(function(){
  function openReport(){
    var id="";
    try{ id=decodeURIComponent((location.hash||"").slice(1)); }catch(e){ return; }
    if(!/^rep-[\w-]+$/.test(id))return;
    var el=document.getElementById(id);
    if(el&&el.tagName==="DETAILS"&&!el.open){ el.open=true; el.scrollIntoView(); }
  }
  openReport();
  window.addEventListener("hashchange",openReport);
})();
(function(){
  var tag=document.getElementById("sessvotes");
  if(!tag||typeof simpleDonut!=="function")return;
  var votes;
  try{ votes=JSON.parse(tag.textContent||"[]"); }catch(e){ return; }
  if(!votes.length)return;
  SESSV={votes:votes};
  drawSessionVotes();
})();
// THE DAY'S INDEX (build_session_pages.day_index; the owner, 24 October
// 2026: "some sort of index on the left side below the video for each action
// and bill so you can more quickly look for the bill you're trying to
// find"). It is written shut. Beside the cards, on a wide screen, it is
// opened here and stays open; on a phone it is a bar above the cards, held
// at the top of the screen, that names the bill being read, opens when
// pressed and shuts when a line is chosen or Escape is pressed. As the page
// scrolls, the line of the card or section being read is marked
// (aria-current) and kept in view inside the index -- by scrolling the
// index, never the page. Without this the index is a fold of plain links.
(function(){
  var nav=document.getElementById("dayidx");
  var fold=nav&&nav.querySelector?nav.querySelector("details"):null;
  var list=fold&&fold.querySelector?fold.querySelector(".dilist"):null;
  // Each line links its place by the page's own address and the place's id,
  // "session/H/2026-03-11#HB1601": the page's <base href="/"> sends a bare
  // "#HB1601" to the home page.
  var as=nav&&nav.querySelectorAll?nav.querySelectorAll('a[href*="#"]'):[];
  if(!fold||!list||!as.length)return;
  var mq=window.matchMedia?window.matchMedia("(min-width:60em)"):null;
  var wide=function(){return !!(mq&&mq.matches);};
  if(wide())fold.open=true;
  if(mq&&mq.addEventListener)mq.addEventListener("change",function(){fold.open=wide();});
  var now=fold.querySelector(".dinow"),sum=fold.querySelector("summary");
  var links={};
  for(var i=0;i<as.length;i++)links[as[i].getAttribute("href").split("#")[1]]=as[i];
  nav.addEventListener("click",function(e){
    if(!wide()&&e.target&&e.target.closest&&e.target.closest("a"))fold.open=false;});
  document.addEventListener("keydown",function(e){
    if(e.key!=="Escape"||!fold.open||wide())return;
    fold.open=false;
    if(sum&&sum.focus)sum.focus();});
  if(!("IntersectionObserver" in window))return;
  // What is being read: the first card in the band near the top of the
  // screen, or failing a card, the first section there. A later card of a
  // bill taken up twice marks the bill's one line (data-at).
  var seen=[],cur=null;
  var targets=[].slice.call(document.querySelectorAll(".w4s > .w4[id], .wday .card[id]"));
  var lineOf=function(el){return links[el.getAttribute("data-at")||el.id];};
  var mark=function(){
    var pick=null;
    for(var j=0;j<targets.length&&!pick;j++)
      if(seen.indexOf(targets[j])>=0&&targets[j].classList.contains("card"))pick=targets[j];
    for(var k=0;k<targets.length&&!pick;k++)if(seen.indexOf(targets[k])>=0)pick=targets[k];
    var a=pick&&lineOf(pick);
    if(!a||a===cur)return;
    if(cur)cur.removeAttribute("aria-current");
    a.setAttribute("aria-current","location");cur=a;
    if(now){var n=a.querySelector(".dinum");now.textContent=(n||a).textContent;}
    keep();
  };
  // The box that scrolls is the index beside the cards, under its own line
  // (the summary, held at its top), and the list on a phone.
  var keep=function(){
    if(!cur||!fold.open)return;
    var box=list.scrollHeight>list.clientHeight+1?list:nav;
    if(box.scrollHeight<=box.clientHeight+1)return;
    var r=cur.getBoundingClientRect(),b=box.getBoundingClientRect();
    var top=b.top+(box===nav&&sum?sum.offsetHeight:0);
    if(r.top<top||r.bottom>b.bottom)box.scrollTop+=r.top-top-(b.bottom-top)/3;
  };
  fold.addEventListener("toggle",keep);
  var io=new IntersectionObserver(function(es){
    es.forEach(function(e){
      var at=seen.indexOf(e.target);
      if(e.isIntersecting&&at<0)seen.push(e.target);
      else if(!e.isIntersecting&&at>=0)seen.splice(at,1);});
    mark();},{rootMargin:"-15% 0px -75% 0px"});
  targets.forEach(function(t){io.observe(t);});
})();


// THE READER'S OWN DATE IN A CITATION, not the page's. shell.py writes into
// every .citeday the day the page's record last changed (the build day where
// it has none), so a page read without JavaScript still gives a true date for
// the page rather than "Accessed ." -- and a reader who has
// JavaScript gets the day they actually read it, which is what every one of
// those four formats means by "accessed".
//
// IN ONE FORM, "24 Sept. 2026", whatever language the browser is set to (the
// person, 24 September). This was toLocaleDateString(undefined, ...), so an
// English citation read "24 septembre 2026" in a French browser and
// "September 24, 2026" in an American one. CITE_MONTHS is shell.py's list,
// and preflight holds the two to one answer for every month.
const CITE_MONTHS=["Jan.","Feb.","Mar.","Apr.","May","June","July","Aug.",
  "Sept.","Oct.","Nov.","Dec."];
function citeDay(d){ return d.getDate()+" "+CITE_MONTHS[d.getMonth()]+" "+d.getFullYear(); }
// APA and Chicago: "October 30, 2026", the site's full date (dateWords), as
// shell.cite_day_full writes the build's (the cohesion audit, B-5).
function citeDayFull(d){
  return dateWords(d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"
    +String(d.getDate()).padStart(2,"0"),"full");
}
(function(){
  var els=document.querySelectorAll(".citeday");
  var now=new Date(), s=citeDay(now), full=citeDayFull(now);
  for(var i=0;i<els.length;i++)
    els[i].textContent=els[i].classList&&els[i].classList.contains("citefull")?full:s;
  // The note under the Cite box says which date is written in; with the
  // reader's own it says that instead.
  var rd=document.querySelectorAll(".citeread");
  for(var k=0;k<rd.length;k++)rd[k].textContent="The date below is the day you read this page.";
  // The Copy buttons are written hidden, so a page read without JavaScript
  // offers none that does nothing; here they work, so here they show.
  var bs=document.querySelectorAll("[data-citecopy]");
  for(var j=0;j<bs.length;j++)bs[j].hidden=false;
})();

// COPY, beside each form of "Cite this page" (the person, 24 September).
// writeText is called inside the click itself, which is what lets a browser
// allow it. Where it is refused or absent the form's text is selected
// instead, so Ctrl+C does the rest, and either way the result is said in the
// block's status line for a reader who cannot see the button change.
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-citecopy]");
  if(!b)return;
  const form=document.getElementById(b.getAttribute("data-citecopy"));
  if(!form)return;
  const name=b.getAttribute("data-citename")||"";
  const st=document.getElementById("citestate");
  const say=m=>{if(st)st.textContent=m;};
  // A form's text as it reads: BibTeX's line breaks are real ones, and a
  // no-break space is pasted as a space.
  const text=String(form.textContent||"").replace(/ /g," ").trim();
  const done=()=>{
    b.textContent="Copied";
    say(`The ${name} citation is copied.`);
    setTimeout(()=>{b.textContent="Copy";},2000);
  };
  const pick=()=>{
    try{
      const sel=window.getSelection&&window.getSelection();
      const r=document.createRange&&document.createRange();
      if(sel&&r){r.selectNodeContents(form);sel.removeAllRanges();sel.addRange(r);}
    }catch(_){}
    say(`The ${name} citation is selected: press Ctrl+C, or Command+C on a Mac, to copy it.`);
  };
  if(navigator.clipboard&&navigator.clipboard.writeText)
    navigator.clipboard.writeText(text).then(done,pick);
  else pick();
});
// ONE PANE OPEN AT A TIME in the row above a heading. Follow's pane and the
// citation's open over the page from the same corner, so opening one shuts
// the other rather than stacking one on top of it.
// A disclosure inside a pane -- Follow's "Follow by RSS instead" (18 October
// 2026) -- is part of that pane: opening it must not shut the pane it is in,
// and a press elsewhere in the pane must not fold it again.
const paneInPane=d=>!!(d.parentNode&&d.parentNode.closest&&d.parentNode.closest("details"));
document.addEventListener("toggle",e=>{
  const d=e.target;
  if(!d||!d.open||!d.closest||!d.closest("#pageacts"))return;
  document.querySelectorAll("#pageacts details[open]").forEach(o=>{
    if(o!==d&&!o.contains(d)&&!paneInPane(o))o.open=false;});
},true);
// AND A PRESS ANYWHERE ELSE SHUTS IT (the person, 10 October 2026: the
// buttons "should deselect when you click on the background since right now
// there isn't an easy way to deselect them"): Cite, Follow and Report a
// problem in the row, wherever the row is -- a bill's, a member's or a
// committee's head, a session day's, a chamber's -- and Escape does the same,
// putting the keyboard back on the button it opened from. Share's line
// ("Link copied") goes with them, unless the press was on the line itself,
// where an address it could not copy waits to be selected.
const ACT_PANES="#pageacts details[open], .pageacts details[open], .racts details[open]";
const SHARE_PRESS="[data-share]";   // named here: Share's own listener is the one that names it
// UNDER ITS OWN BUTTON, AS WIDE AS THE ROW (the owner, 6 November 2026; app.css
// at "AND ON A PHONE, UNDER ITS OWN BUTTON"). A head's pane is measured from
// the button that opens it, and on a phone the buttons are two to a row: CSS
// cannot know which of the two a button is, so this says where the row
// starts, from the button, and how wide it is (--pl, --pw), as it opens --
// on the press, before the pane is drawn, and on the toggle for a pane
// opened any other way -- and again when the window changes. A desktop's
// rule does not read them. Nothing here opens, shuts or moves focus.
// AND HOW FAR DOWN THE BUTTONS GO (--pdown): a short pane -- Testify's, one
// sentence -- lay over the buttons beneath it and left the foot of Report a
// problem showing under it, 8px of a button at 390 (the owner's follow-up,
// 6 November 2026). The pane is at least as tall as what is left of the
// actions below its button, so it covers what it lies on.
// AND WHERE THE BUTTON'S OWN BOX STARTS (--bl, --bt), for the band that a
// high-contrast mode draws with the button rather than the pane's shadow,
// which that mode takes away (app.css, at "IN FORCED COLOURS").
function placeActPane(d){
  if(!d||!d.closest||d.tagName!=="DETAILS"||!d.closest(".racts"))return;
  const row=d.closest(".pageacts")||d.closest(".racts");
  const r=row.getBoundingClientRect(), b=d.getBoundingClientRect();
  d.style.setProperty("--pl",Math.round(r.left-b.left)+"px");
  d.style.setProperty("--pw",Math.round(r.width)+"px");
  d.style.setProperty("--pdown",Math.max(0,Math.round(d.closest(".racts").getBoundingClientRect().bottom-b.bottom))+"px");
  const s=d.querySelector(":scope > summary");
  if(s){
    const sr=s.getBoundingClientRect();
    d.style.setProperty("--bl",Math.round(r.left-sr.left-s.clientLeft)+"px");
    d.style.setProperty("--bt",Math.round(sr.height-s.clientTop)+"px");
  }
}
document.addEventListener("click",e=>{
  const s=e.target&&e.target.closest&&e.target.closest(".racts details > summary");
  if(s)placeActPane(s.parentElement);
},true);
document.addEventListener("toggle",e=>{if(e.target&&e.target.open)placeActPane(e.target);},true);
window.addEventListener("resize",()=>document.querySelectorAll(".racts details[open]").forEach(placeActPane));
document.addEventListener("click",e=>{
  const at=e.target;
  if(!at||!at.closest)return;
  document.querySelectorAll(ACT_PANES).forEach(d=>{if(!d.contains(at)&&!paneInPane(d))d.open=false;});
  if(!at.closest(SHARE_PRESS)&&!at.closest(".sharestate"))
    document.querySelectorAll(".sharestate").forEach(s=>{if(s.textContent)s.textContent="";});
});
document.addEventListener("keydown",e=>{
  if(e.key!=="Escape")return;
  const open=[...document.querySelectorAll(ACT_PANES)];
  if(!open.length)return;
  const back=open.find(d=>d.contains(document.activeElement));
  open.forEach(d=>{d.open=false;});
  const s=back&&back.querySelector("summary");
  if(s&&s.focus)s.focus();
});

// A PAGE THAT CARRIES ITS OWN RECORDINGS -- a study committee's Videos tab, a
// chamber's -- draws them once the whole of this script has run
// (staticVideos): the parts of the view are defined above, after the branch
// that takes the search down on such a page. A study committee's tabs first
// (ssLand), so the view is drawn in the pane the address shows.
if(window.GR_STATIC){ssLand();staticVideos();}

// ===================================================== THE VOTES PAGE ======
//
// /votes (build_votes_page.py writes the page, build_votes.py the files it
// reads; reports/votes-search-design-2026-11.md, stage 3, under the owner's
// decisions of 12 November 2026):
//
//   - EVERY ROLL CALL FROM 1999, both chambers, a file a term (votes/<term>.json),
//     searched by the bill search's own matcher over the bill the vote was on
//     (billNumbers, queryGroups, readShort, matchScore: never a second one), and
//     for a vote on no bill by the Journal's words for it.
//   - NO LABEL OF HOW THE PARTIES DIVIDED, AND NO MARK ON A MEMBER FOR VOTING
//     AGAINST THEIRS: nothing below reads a party, and the counts of a party
//     in a row's file (pc) are not read at all.
//   - A CLOSE VOTE is the data's own: build_votes.py's `cl`, which is set where
//     5 or fewer voters in the House, or 2 or fewer in the Senate, would have
//     had to switch to change the outcome. A tie is shown as tied.
//   - THE TALLY IS THE COUNTED ONE (the owner's rule of 16 September 2026): y
//     and n are the members' ballots, and the clerk's stated figures (ys, ns)
//     are not drawn.
//   - THE SENATE RECORDS NO TIME OF DAY, and none is shown: a day is told in
//     the roll's own number.
//   - THE PAGE SAYS WHAT IT COVERS ("Roll calls from 1999") and nothing of
//     what came before: older roll calls are a later stage.
//   - THE MEMBER FILTER reads the term's ballot strings (votes/ballots-<term>.json,
//     one character a member), fetched when a member is chosen.
//   - EVERY FILTER IS IN THE ADDRESS: ?q=&term=&body=&from=&to=&day=&result=
//     &margin=&kind=&member=&sort=, so a link reproduces what is on the screen.
//     A filter of boxes takes a value a parameter, as the bill search's do
//     (?kind=Amendment&kind=Passage), so ?kind=Amendment, which every link
//     written before the boxes names, ticks the one box it names.
//   - A SESSION DAY (day=, the review of 14 November 2026) is the roll calls
//     its page counts, which the roll-call file may date a day or more later:
//     a row's `s` (build_votes.py) where it does. From and To are the dates
//     the file gives, as each row shows them.
//   - THE TERM FOLLOWS what is chosen where the reader has not picked one: the
//     term of the dates or the day, or of the member's votes, or every term
//     where they span several (votesTermDefault); the address and the
//     controls ask the same function, so a link opens on what was on screen.
//   - THE CONTROLS ARE THE BILL SEARCH'S (the owner on the bench, 24 November
//     2026: "The votes page filters should be more similar to the left
//     sidebar search filters on bill and law pages"; 25 November, start it):
//     the term picker, the box, the Sort and the count across the top, the
//     filters at the side in the bill search's groups, drawn by its own
//     pieces (fgroupFrame, fcheck), and on a narrow screen its Filter button
//     over them (votesFacets).
//
// A row is the member tab's own row (voteRow) -- the date, the bill and the
// question, the result -- and "How everyone voted" opens the bill page's ring
// and party rows in place (voteRing's body), from the bill's record or, for a
// vote on no bill, the term's nobill/ file.
const VT={idx:null,err:"",rows:{},rowsAsked:{},bal:{},balAsked:{},col:{},by:{},words:"",
  people:null,peopleAsked:false,st:null,open:{},kind:null,gs:null,note:"",
  openG:null,cnt:null,present:null,memText:"",drawn:"",termsDrawn:false,sortsDrawn:false};
const VOTES_KINDS=["Committee report","Amendment","Conference report","Veto override",
  "Passage","Motion on a bill","Procedural","Other"];
const VOTES_SORTS=["best","new","close"];
// The orders the list is drawn in, in the Sort's words (the design's: "Best
// match | Newest | Closest"): the best match where there are words, the
// newest roll call first, and the closest first.
const VOTES_SORT_WORDS=[["best","Best match"],["new","Newest"],["close","Closest"]];
const VOTES_SHOW=100;
const VOTES_BALLOT={Y:"Yea",N:"Nay",E:"Not Voting/Excused",X:"Not Voting/Not Excused",
  P:"Presiding",R:"No vote recorded"};
// THE FILTERS THAT ARE SETS OF VALUES, each a group of boxes at the side
// (votesFacets), in this order: the chamber, the result, close and tied, and
// the kind of question.
const VOTES_BODIES=["H","S"],VOTES_RESULTS=["passed","failed"],VOTES_MARGINS=["close","tied"];
const VOTES_TICKS={body:VOTES_BODIES,result:VOTES_RESULTS,margin:VOTES_MARGINS,kind:VOTES_KINDS};
// A row's values for each of them: its chamber, its result, close and tied
// where it is either -- a tie is close where one voter would have carried it,
// and not where the question needed two thirds -- and its kind of question.
function votesValsOf(r,k){
  if(k==="body")return [r.c];
  if(k==="result")return [r.p?"passed":"failed"];
  if(k==="margin")return [r.cl?"close":"",r.y>0&&r.y===r.n?"tied":""].filter(Boolean);
  return [r.k];
}
const votesDay=v=>/^\d{4}-\d{2}-\d{2}$/.test(String(v||""));
// The term a day falls in, from the terms the files name: its year's, or from
// Organization Day, the first Wednesday of December of an even year, the next
// term's, as the roll-call files keep them (proceedings.vote_term): the
// House's sitting of 7 December 2022 is 2023-2024's.
function votesTermOf(iso,terms){
  const s=String(iso||""),y=+s.slice(0,4);
  if(!y)return "";
  const org=y%2?0:1+(3-new Date(Date.UTC(y,11,1)).getUTCDay()+7)%7;
  const yy=org&&+s.slice(5,7)===12&&+s.slice(8,10)>=org?y+1:y;
  return (terms||[]).find(t=>{const [a,b]=String(t).split("-").map(Number);return yy>=a&&yy<=b;})||"";
}
// The terms a member's votes are in, of the terms the files name, where the
// member's record says (a former member's `served`); null where it does not.
const votesOwnTerms=(p,terms)=>p&&p.terms?p.terms.filter(t=>terms.includes(t)):null;
// The term a page opens on where the address names none: the newest; the one
// the session day or the dates name, or every term where they name two; and
// the one that holds a member's votes, or every term where several do and
// the newest is not one of them.
function votesTermDefault(st,terms){
  if(st.day)return votesTermOf(st.day,terms)||"all";
  if(st.from||st.to){
    const a=votesTermOf(st.from,terms),b=votesTermOf(st.to,terms);
    const t=a&&b?(a===b?a:"all"):(a||b);
    return t||"all";
  }
  const own=st.member?votesOwnTerms(votesPerson(st.member),terms):null;
  if(own&&own.length&&!own.includes(terms[0]))return own.length===1?own[0]:"all";
  return terms[0]||"";
}
const votesSortDefault=st=>st.q?"best":"new";
function votesDefault(terms){
  return {q:"",term:terms[0]||"",tauto:true,body:[],from:"",to:"",day:"",result:[],margin:[],
          kind:[],member:"",sort:"",show:0};
}
// The address read into the page's state. A value this does not know is no
// filter, so an old or a mistyped address opens the page as it opens bare. A
// term the address does not name follows what it does (tauto). A filter of
// boxes is each value it names that the filter has, in the filter's order.
function votesRead(search,terms){
  const u=new URLSearchParams(search||""),st=votesDefault(terms);
  const pick=(k,ok)=>{const v=u.get(k)||"";return ok(v)?v:"";};
  const ticked=k=>{const got=u.getAll(k);return VOTES_TICKS[k].filter(v=>got.includes(v));};
  st.q=(u.get("q")||"").trim();
  st.body=ticked("body");
  st.from=pick("from",votesDay);
  st.to=pick("to",votesDay);
  st.day=pick("day",votesDay);
  st.result=ticked("result");
  st.margin=ticked("margin");
  st.kind=ticked("kind");
  st.member=(u.get("member")||"").toLowerCase().replace(/[^a-z0-9-]/g,"");
  st.sort=pick("sort",v=>VOTES_SORTS.includes(v));
  const t=u.get("term")||"";
  st.tauto=!(t==="all"||terms.includes(t));
  st.term=st.tauto?votesTermDefault(st,terms):t;
  return st;
}
// The term again, where the reader has not picked one: after a member, a day
// or the dates are chosen or cleared, and when the members' records arrive.
function votesRetime(st,terms){
  if(st.tauto)st.term=votesTermDefault(st,terms);
}
// The state written into an address: only what differs from the page bare, so
// the address of a page with nothing chosen is /votes.
function votesAddr(st,terms){
  const u=new URLSearchParams(),set=(k,v)=>{if(v)u.set(k,v);},each=k=>st[k].forEach(v=>u.append(k,v));
  set("q",String(st.q||"").trim());
  if(st.term!==votesTermDefault(st,terms))set("term",st.term);
  each("body");set("from",st.from);set("to",st.to);set("day",st.day);each("result");
  each("margin");each("kind");set("member",st.member);
  if(st.sort&&st.sort!==votesSortDefault(st))set("sort",st.sort);
  return u.toString();
}
// How many filters the side has set -- each box ticked, each of the dates, a
// session day and a member: the number the Filter button carries on a
// narrow screen, as the bill search's counts what its groups have ticked.
// The term and the order are across the top, in sight at every width, and
// are not counted.
function votesActive(st){
  return Object.keys(VOTES_TICKS).reduce((n,k)=>n+st[k].length,0)
    +[st.from,st.to,st.day,st.member].filter(Boolean).length;
}
// The one chamber the filter names, "H" or "S", or "" where it names both or neither.
const votesOneBody=st=>st.body.length===1?st.body[0]:"";
// The session day a row's roll call is counted on: the file's date, or the
// day build_votes.py names (`s`), "" where no session day counts it.
const votesSitting=r=>Object.prototype.hasOwnProperty.call(r,"s")?String(r.s||""):r.d;
// The member's ballot on a roll call: Y, N, E, X, P, R, or "." where the member
// was not on it, and null where the ballots are not here (or the member never
// sat in that chamber that term). `ids` are the ids the member has been filed
// under.
function votesLetter(r,ids){
  const B=VT.bal[r.t];
  const ch=B&&B.chambers&&B.chambers[r.c];
  const s=ch&&ch.r&&ch.r[r.id];
  if(!s)return null;
  const k=r.t+"|"+r.c;
  const cols=VT.col[k]||(VT.col[k]=new Map(ch.m.map((m,i)=>[String(m),i])));
  for(const id of ids||[]){const i=cols.get(String(id));if(i!==undefined)return s[i];}
  return null;
}
// Whether a row passes every control but the words: the chamber, the days,
// the result, the margin, the kind of question and the member. `ids` is the
// chosen member's, or null; `ignore`, a filter of boxes left out, which is how
// each group's numbers are counted (votesCounts), as the bill search's are.
function votesPass(r,st,ids,ignore){
  for(const k in VOTES_TICKS){
    const want=st[k];
    if(k!==ignore&&want.length&&!votesValsOf(r,k).some(v=>want.includes(v)))return false;
  }
  if(st.from&&r.d<st.from)return false;
  if(st.to&&r.d>st.to)return false;
  if(st.day&&votesSitting(r)!==st.day)return false;
  if(ids){const l=votesLetter(r,ids);if(!l||l===".")return false;}
  return true;
}
const votesNum=r=>+String(r.id).split("-")[2]||0;
// A day's votes: the House before the Senate, and in each the roll's own
// number, which is the order they were taken in. Neither chamber's clock is
// read: the Senate records none.
const votesNewest=(a,b)=>b.d.localeCompare(a.d)||(a.c===b.c?0:a.c==="H"?-1:1)||votesNum(b)-votesNum(a);
// A bill's index row where its term's index is here, else what the vote
// itself says (a vote on no bill is asked about the Journal's words for it).
function votesBy(t){
  if(!VT.by[t]&&LOADED.has(t)){
    const m=new Map();
    IDX.forEach(b=>{if(b.term===t)m.set(b.id,b);});
    VT.by[t]=m;
  }
  return VT.by[t]||null;
}
// AND THE VOTE'S OWN WORDS (the review of 14 November 2026: "veto" found
// none of the 56 veto overrides of a term, which only the question says):
// the question as the row draws it -- the motion's name and gloss where the
// vote words name it, the record's words -- and its kind of question. A row
// is asked as its bill's index row with these beside the title, so a bill's
// own words and text still find it, and its title is still the title.
function votesOwnWords(r){
  const M=(WORDBOOK.votes||{}).motions||{},m=r.mk&&CMP.own(M,r.mk)?M[r.mk]:null;
  return [m&&m.motion,m&&m.abbr,m&&m.gloss,r.q,r.k].filter(Boolean).join(" ").replace(/[{}]/g," ");
}
function votesSubject(r){
  const m=r.b?votesBy(r.t):null,b=m&&m.get(String(r.b).toUpperCase());
  if(b){
    if(r._sb!==b){
      r._sb=b;r._s=Object.create(b);
      r._s.hayT=`${b.hayT||""} | ${voteNorm(votesOwnWords(r))}`;
    }
    return r._s;
  }
  if(!r._p){
    const id=String(r.b||"").toUpperCase();
    r._p={id,n:id,title:[r.w,r.q].filter(Boolean).join(" "),term:r.t,
      hayT:voteNorm([id,id,r.w,votesOwnWords(r)].join(" ")),hayC:"",_p:1};
  }
  return r._p;
}
function votesBillKey(r){
  try{return r.b?billKey(votesSubject(r)):[1e9,1e9];}catch(_){return [1e9,1e9];}
}
// Best match, as the bill search orders it (sortRows): the newest term, every
// word of the search as a word of the title before the start of a longer one,
// the most of the search, a bill still moving whose title has it, the most of
// the title that is the search, and then a bill's votes together, newest first.
function votesBest(rows,gs){
  const lo=new Map(),sc=new Map(),sh=new Map(),lv=new Map();
  rows.forEach(r=>{
    const s=votesSubject(r);
    if(lo.has(s))return;
    lo.set(s,looseness(s,gs));sc.set(s,matchScore(s,gs));sh.set(s,titleShare(s,gs));
    lv.set(s,sh.get(s)>0&&statusCat(s)==="In Progress"?1:0);
  });
  const sj=r=>votesSubject(r);
  return rows.slice().sort((a,b)=>{
    const x=sj(a),y=sj(b);
    return String(b.t).localeCompare(String(a.t))||lo.get(x)-lo.get(y)||sc.get(y)-sc.get(x)
      ||lv.get(y)-lv.get(x)||sh.get(y)-sh.get(x)
      ||votesBillKey(a)[0]-votesBillKey(b)[0]||votesBillKey(a)[1]-votesBillKey(b)[1]
      ||votesNewest(a,b);});
}
// The rows the words find, whatever the filters: `gs` is the search's groups
// and `ids` the bill numbers it names. The list is those the filters pass,
// and each group's numbers those the other filters pass (votesCounts).
function votesSearched(rows,st,gs,ids){
  if(!st.q)return rows;
  return ids?rows.filter(r=>!!r.b&&ids.includes(String(r.b).toUpperCase()))
    :rows.filter(r=>matchesGroups(votesSubject(r),gs));
}
// Rows in the order the state asks for.
function votesSorted(rows,st,gs){
  const how=st.sort||votesSortDefault(st);
  if(how==="best"&&st.q&&gs)return votesBest(rows,gs);
  if(how==="close")return rows.sort((a,b)=>(a.f==null)-(b.f==null)||(a.f||0)-(b.f||0)||votesNewest(a,b));
  return rows.sort(votesNewest);
}
// The rows of a state, in the order it asks for. `gs` is the search's groups,
// `ids` the bill numbers it names, `mem` the member's ids.
function votesRowsOf(all,st,gs,ids,mem){
  return votesSorted(votesSearched(all.filter(r=>votesPass(r,st,mem)),st,gs,ids),st,gs);
}
// THE NUMBER BESIDE EACH BOX, AS THE BILL SEARCH COUNTS ITS OWN (renderFacets):
// the roll calls the list would hold with that box ticked -- the words found,
// the term shown and every other filter kept, the box's own group left out --
// so a box at none is a box that would list nothing. `hit` is the rows the
// words find (votesSearched), `mem` the member's ids. {group: {value: n}}.
function votesCounts(hit,st,mem){
  const out={};
  for(const k of Object.keys(VOTES_TICKS)){
    const c={};
    for(const r of hit)if(votesPass(r,st,mem,k))for(const v of votesValsOf(r,k))c[v]=(c[v]||0)+1;
    out[k]=c;
  }
  return out;
}
// What "close" says, in the data's own terms: one line, above the list only
// while the Margin filter asks for close votes (the review of 14 November
// 2026: it stood above every list).
function votesCloseWords(){
  const c=(VT.idx&&VT.idx.close)||{H:5,S:2};
  return `Close: ${c.H} or fewer House voters, or ${c.S} or fewer senators, would have had to switch to change the outcome.`;
}
function votesClose(r){
  if(r.y>0&&r.y===r.n)return "Tied";
  if(!r.cl)return "";
  return r.f===1?"Close: 1 voter would have had to switch":`Close: ${r.f} voters would have had to switch`;
}

// ---- what the page fetches, each once; the list is drawn again as it arrives
function votesNeedRows(t){
  if(VT.rows[t]||VT.rowsAsked[t])return;
  VT.rowsAsked[t]=1;
  need(`votes/${encodeURIComponent(t)}.json`).then(j=>{
    VT.rows[t]=(j.rolls||[]).map(r=>{r.t=t;return r;});
    votesDraw();
  }).catch(e=>{VT.rows[t]=[];VT.err=e.message||String(e);votesDraw();});
}
function votesNeedBallots(t){
  if(VT.bal[t]||VT.balAsked[t])return;
  VT.balAsked[t]=1;
  need(`votes/ballots-${encodeURIComponent(t)}.json`).then(j=>{VT.bal[t]=j;votesDraw();})
    .catch(e=>{VT.bal[t]={chambers:{}};VT.err=e.message||String(e);votesDraw();});
}
// WHEN THE MEMBERS ARRIVE (the review of 14 November 2026): a name half typed
// in the Member box keeps its letters, its place and its suggestions, and the
// Filter button keeps its state (votesFacets); a member the address names
// and the lists do not is no filter, as a term or a kind it does not know is
// none, where the page hung on "Reading the votes"; and a term the reader
// has not picked moves to the member's votes (votesTermDefault).
// THE MEMBERS SITTING NOW (who_sat.write_sitting; the owner, 5 December 2026:
// "Switch them now"): while the seats are as the election left them, the page
// names the file of the members sitting now (#vpage's data-members), read in
// legislators.json's place -- a member not returning ("left") among those who
// have left, a former member elected again among the sitting. A new member has
// no number, and so no recorded vote, until the General Court gives one.
function votesNeedPeople(){
  if(VT.peopleAsked)return;
  VT.peopleAsked=true;
  const file=((document.getElementById("vpage")||{}).dataset||{}).members||"legislators.json";
  Promise.all([need(file).catch(()=>[]),need("former.json").catch(()=>[])]).then(([a,b])=>{
    if(a&&Array.isArray(a.members)){
      const sit=new Set(a.members.map(m=>String((m&&m.id)||"")));
      b=(b||[]).filter(m=>m&&!sit.has(String(m.id))).concat(a.left||[]);
      a=a.members.filter(m=>m&&m.id);
    }
    const norm=s=>String(s||"").toLowerCase().replace(/[^a-z0-9 ]/g," ").replace(/\s+/g," ").trim();
    VT.people=[].concat(a||[],b||[]).filter(m=>m&&m.slug).map(m=>({
      m,slug:m.slug,ids:(m.member_ids&&m.member_ids.length?m.member_ids:[m.id]).map(String),
      terms:m.served&&Array.isArray(m.served.terms)?m.served.terms.map(String):null,
      hay:norm([m.display_plain,m.name,m.district_label].join(" ")),former:!!m.former}));
    const st=VT.st;
    if(st&&VT.idx){
      if(st.member&&!votesPerson(st.member))st.member="";
      votesRetime(st,VT.idx.terms);
      votesAddress();
    }
    votesControls();votesDraw();
  });
}
const votesPerson=slug=>(VT.people||[]).find(p=>p.slug===slug)||null;

// A term's bill index, asked for ONCE however many times the list is drawn
// while it is on its way (each drawing would otherwise add a draw to the
// answer, and they multiply); and a term whose index cannot be had is not
// waited for, so the rows show with the bill's number alone.
const VT_ENS={};
const votesWants=t=>published(t)&&!LOADED.has(t)&&VT_ENS[t]!=="failed";
function votesEnsure(t){
  if(VT_ENS[t])return;
  VT_ENS[t]="asked";
  ensureTerm(t).then(()=>votesDraw(),()=>{VT_ENS[t]="failed";votesDraw();});
}

// ---- the controls across the top, written by the page (build_votes_page.py)
// An option as the bill search's pickers draw one: its words, and `short`,
// the words a phone shows (votesFit), where it has them.
function votesOptions(list,cur){
  return list.map(([v,w,short])=>`<option value="${esc(v)}"${short?` data-short="${esc(short)}"`:""}${
    v===cur?" selected":""}>${esc(w)}</option>`).join("");
}
// THE TOP OF THE PAGE AS THE BILL SEARCH'S (the owner, 24 November 2026): the
// term picker beside the box, and under them the Sort and the count beside
// it, as bills.html writes them; build_votes_page.py writes them into the
// page and this fills them once the terms are known. The box is the page's
// and is never written again, so what is typed in it, its focus and its caret
// stay; its words are the state's wherever it does not have the keyboard (a
// "Did you mean", Clear, Back). The terms as the bill search's picker words
// them, All Terms and "2025–2026 Term".
function votesControls(){
  const st=VT.st;
  if(!VT.idx||!st)return;
  const terms=VT.idx.terms;
  const ts=document.getElementById("vterm"),so=document.getElementById("vsort");
  if(ts){
    if(!VT.termsDrawn){
      ts.innerHTML=votesOptions([["all","All Terms"]].concat(terms.map(t=>[t,`${termDash(t)} Term`,termDash(t)])),st.term);
      VT.termsDrawn=true;
    }
    ts.value=st.term;
  }
  if(so){
    if(!VT.sortsDrawn){so.innerHTML=votesOptions(VOTES_SORT_WORDS,"");VT.sortsDrawn=true;}
    so.value=st.sort||votesSortDefault(st);
  }
  for(const id of ["vq","vgo"]){const n=document.getElementById(id);if(n)n.disabled=false;}
  const q=document.getElementById("vq");
  if(q&&document.activeElement!==q)q.value=st.q;
  const c=document.getElementById("vclose");
  if(c){c.textContent=votesCloseWords();c.hidden=!st.margin.includes("close");}
  votesFit();
  votesBadge();
}
// THE PICKERS ON A PHONE, AS THE BILL SEARCH'S ARE (fitPickers, Alice, 8
// November 2026): at a phone's width an option with shorter words shows them,
// "2025–2026" for "2025–2026 Term", in the half of the row each picker has;
// an option is replaced, not its words, and the value chosen kept. And the
// term picker is met in the order it is drawn: after the box on a phone,
// where it stands under it, before the box's label on a wider screen, where
// it stands to its left.
function votesFit(){
  const narrow=!!(PHONE_ROW&&PHONE_ROW.matches);
  for(const s of [document.getElementById("vterm"),document.getElementById("vsort")]){
    if(!s||!s.options)continue;
    const was=s.value;
    for(const o of [...s.options]){
      const short=o.getAttribute("data-short");
      if(!short)continue;
      if(o.getAttribute("data-long")===null)o.setAttribute("data-long",o.textContent);
      const want=narrow?short:o.getAttribute("data-long");
      if(o.textContent===want)continue;
      const n=o.cloneNode(false);
      n.textContent=want;
      s.replaceChild(n,o);
    }
    if(s.value!==was)s.value=was;
  }
  const y=document.getElementById("vterm"),qb=document.querySelector("#vform .qbox");
  if(y&&qb&&y.parentNode&&y.parentNode===qb.parentNode&&typeof qb.compareDocumentPosition==="function"){
    const lab=document.querySelector('label[for="vterm"]'),after=!!(qb.compareDocumentPosition(y)&4);
    if(narrow!==after){
      const ref=narrow?qb.nextSibling:(document.querySelector('label[for="vq"]')||qb);
      if(lab)qb.parentNode.insertBefore(lab,ref);
      qb.parentNode.insertBefore(y,ref);
    }
  }
}
// "The House, February 24, 2021": a session day as the page's filter names it.
function votesDayWords(st){
  const b=votesOneBody(st);
  const ch=b==="H"?"The House":b==="S"?"The Senate":"The House and the Senate";
  return `${ch}, ${dateWords(st.day,"full")}`;
}
// THE COUNT HAS TO BE VISIBLE WITH THE PANEL SHUT, as the bill search's is
// (facetBadge): the Filter button carries how many filters are set.
function votesBadge(){
  const b=document.querySelector("#vftoggle .badge");
  if(!b||!VT.st)return;
  const n=votesActive(VT.st);
  b.textContent=n?String(n):"";b.hidden=!n;
}
// The address keeps the page: replaced as the reader types, never pushed.
function votesAddress(){
  try{
    const qs=votesAddr(VT.st,VT.idx.terms);
    if(qs!==location.search.replace(/^\?/,""))
      history.replaceState(history.state,"",location.pathname+(qs?"?"+qs:"")+location.hash);
  }catch(_){}
}

// ---- the filters at the side
// THE FILTERS AT THE SIDE, AS THE BILL SEARCH'S AND THE LAWS PAGE'S (the
// owner, 24 November 2026): each filter a group that opens and shuts, drawn by
// the bill search's own pieces (fgroupFrame, fcheck) in its classes, 17rem
// wide as its column is -- Chamber, Dates, Result, Margin, Kind of Question
// and Member, in the order the row of them stood in. A filter that is a set of
// values is its boxes, each with the number it would list for the term shown
// (votesCounts), greyed at none, in a fixed order with its zeros in place, as
// Status keeps its own; the Result's words are the rows' own chips, as the
// Status filter's are. The two dates are one group, with a session day an
// address names and its Clear. The member is a name box and the members it
// finds, as the Sponsor group draws them, and the one chosen as their chip
// with its Clear.
// OPEN AS THE BILL SEARCH'S ARE (openGroups, 12 October 2026: Status alone):
// the first group alone at the start, at every width and inside the phone's
// panel too -- Chamber, short and shown whole, as Status is there -- and the
// rest shut, one tap away; and a group an address sets opens with it, as a
// tag or a party does there, so a filter a link brought is in sight with the
// way to take it off (votesOpenFor).
// DRAWN ONLY WHERE IT CAN BE SEEN, as the bill search's panel is (facetsShut):
// on a narrow screen with the panel shut, the Filter button's count alone.
const votesShut=()=>{const l=document.getElementById("vlay");
  return !!(FACETS_NARROW&&FACETS_NARROW.matches)&&!(l&&l.classList&&l.classList.contains("fopen"));};
function votesOpenFor(st){
  const o=VT.openG||(VT.openG=new Set(["body"]));
  for(const k of Object.keys(VOTES_TICKS))if(st[k].length)o.add(k);
  if(st.from||st.to||st.day)o.add("dates");
  if(st.member)o.add("member");
}
// The Dates group: a session day the address names, as the page's filter
// names it, and From and To, the dates the file gives.
function votesDatesHtml(st){
  const day=st.day?`<div class="vday"><div class="fsubh">Session day</div><span class="vmemchip">${
      esc(votesDayWords(st))} <button type="button" class="link" data-vdayclear="1">Clear</button></span></div>`:"";
  return day+`<label class="vdate"><span class="fsubh">From</span><input class="sbox" type="date" id="vf-from" data-vf="from" value="${esc(st.from)}"></label>
    <label class="vdate"><span class="fsubh">To</span><input class="sbox" type="date" id="vf-to" data-vf="to" value="${esc(st.to)}"></label>`;
}
// The Member group: the member chosen, as their chip, with its Clear; or the
// box, what is typed in it kept (VT.memText), and the members it finds.
function votesMemberHtml(st){
  if(st.member){
    const person=votesPerson(st.member);
    return `<div class="vmemchip">${person?pchip(person.m):esc(st.member)}
      <button type="button" class="link" data-vmemclear="1">Clear</button></div>`;
  }
  const sug=votesSugHtml(VT.memText);
  return `<input class="sbox" id="vmem" autocomplete="off" placeholder="Type a name…" value="${esc(VT.memText)}"
      aria-label="Filter to one member's votes" aria-controls="vsug">
    <ul class="vsug" id="vsug"${sug?"":" hidden"}>${sug}</ul>`;
}
// DRAWN AGAIN WITHOUT LOSING WHAT THE READER HAS IN HAND (the review of 14
// November 2026): the members' lists arrive about a second after the page,
// and the list's files after that, and each drawing of the side keeps what is
// typed in the Member box, the focus and the caret, the box or the group head
// that had the keyboard, and where the panel and each group were scrolled to,
// as renderFacets keeps the bill search's. A drawing that would write what is
// there already writes nothing. `cnt` is votesCounts' answer, or null where
// the list is still waiting for what it needs, and the numbers are blank;
// `present`, the kinds of question the term's roll calls hold.
function votesFacets(cnt,present){
  const fx=document.getElementById("vfacets"),st=VT.st;
  if(!fx||!st||!VT.idx||votesShut())return;
  const W=WORDBOOK.votes||{},open=VT.openG||(VT.openG=new Set(["body"]));
  const ticks=(k,label,vals,words)=>fgroupFrame(k,label,open.has(k),st[k].length,vals.map(v=>{
    const c=cnt?((cnt[k]||{})[v]||0):null,on=st[k].includes(v);
    return fcheck("data-vtick",k,v,on,c===0&&!on,false,words(v),c==null?"":c.toLocaleString());
  }).join(""),true);
  const kinds=present&&present.size?VOTES_KINDS.filter(k=>present.has(k)||st.kind.includes(k)):VOTES_KINDS;
  const result=v=>v==="passed"?chip(W.passed||"Motion Passed","rcres pass"):chip(W.failed||"Motion Failed","rcres fail");
  let h=ticks("body","Chamber",VOTES_BODIES,v=>esc(CHAMBER_SHORT[v]||v))
    +fgroupFrame("dates","Dates",open.has("dates"),[st.from,st.to,st.day].filter(Boolean).length,votesDatesHtml(st),true)
    +ticks("result","Result",VOTES_RESULTS,result)
    +ticks("margin","Margin",VOTES_MARGINS,v=>v==="close"?"Close":"Tied")
    +ticks("kind","Kind of Question",kinds,v=>esc(v))
    +fgroupFrame("member","Member",open.has("member"),st.member?1:0,votesMemberHtml(st),false);
  if(votesActive(st))h+=`<button type="button" class="link vclearall" data-vclearf="1">Clear all filters</button>`;
  if(h===VT.drawn&&fx.innerHTML)return;
  const act=document.activeElement,here=act&&act.id&&fx.contains&&fx.contains(act)?act.id:"";
  const caret=here&&typeof act.selectionStart==="number"?[act.selectionStart,act.selectionEnd]:null;
  const held=here?null:focusKey();
  const keep=fx.scrollTop,inner=[...fx.querySelectorAll(".fbody")].map(e=>e.scrollTop);
  fx.innerHTML=h;VT.drawn=h;
  fx.scrollTop=keep;
  [...fx.querySelectorAll(".fbody")].forEach((e,i)=>{if(inner[i]!==undefined)e.scrollTop=inner[i];});
  if(here){
    const n=document.getElementById(here);
    if(n){
      try{n.focus();}catch(_){}
      if(caret&&n.setSelectionRange)try{n.setSelectionRange(caret[0],caret[1]);}catch(_){}
    }
  }else refocus(held);
}
// The members a name typed finds, eight at most, the sitting before those who
// have left, as the Member box has always listed them; each as the Sponsor
// group draws a member, their chip, and a member who has left named as a
// search result names them, "Former Rep." (spLabel). "No match" where the
// lists are here and none fits; nothing while they are on their way.
function votesSugHtml(text){
  const t=String(text||"").toLowerCase().replace(/[^a-z0-9 ]/g," ").replace(/\s+/g," ").trim();
  if(!t||!VT.people)return "";
  const words=t.split(" ");
  const hit=VT.people.filter(p=>words.every(w=>p.hay.includes(w)))
    .sort((a,b)=>(a.former-b.former)||a.hay.localeCompare(b.hay)).slice(0,8);
  if(!hit.length)return `<li class="fnone">No match</li>`;
  return hit.map(p=>{
    const l=String(p.m.display_full||p.m.name||"");
    return `<li><button type="button" data-vpick="${esc(p.slug)}">${
      pchip({party:p.m.party_code||p.m.party,display_full:p.former&&/^(Rep|Sen)\. /.test(l)?"Former "+l:l})}</button></li>`;
  }).join("");
}

// ---- one row, as the member tab draws one (voteRow), and the ring under it
// A bill number as the site writes one, "SB 457" or "SR 1 (2009)", where the
// file has "SB457": for a bill the index does not hold, and for a bill's link
// here (renderVotes).
function votesBillWords(id){return String(id||"").replace(/^([A-Za-z]+)\s*(\d)/,"$1 $2");}
// WHETHER A QUESTION SAYS MORE THAN THE JOURNAL'S WORDS ABOVE IT, on a vote on
// no bill (the review of 14 November 2026): "Affirm The Report" under "Affirm
// the Committee Report (Censure Rep. Spillane)" said it twice. Drawn only
// where it has a word of its own -- a mover, a bill, the business of the day
// -- read as the words of each, their first five letters, the small ones left
// out.
const VOTES_SMALL=new Set("a an and as at by for from in into is of on or the to with".split(" "));
function votesSaysMore(q,w){
  const words=s=>String(s||"").toLowerCase().match(/[a-z0-9]+/g)||[];
  const has=new Set(words(w).map(x=>x.slice(0,5)));
  return words(q).some(x=>x.length>1&&!VOTES_SMALL.has(x)&&!has.has(x.slice(0,5)));
}
function votesRowHtml(r,i,letter){
  const rc=(RCX||{})[r.id]||null,b=r.b?(votesBy(r.t)||new Map()).get(String(r.b).toUpperCase()):null;
  const named=r.mk&&r.mk!=="unnamed";
  const question=named?voteHead(r.mk,r.q,rc&&rc.mf):esc(r.q);
  // ONE SET OF WORDS FOR THE RESULT (the review of 14 November 2026): the
  // Result filter's and every named motion's chip, "Motion Passed" and "Motion
  // Failed", where a motion the record does not name said "Adopted".
  const W=WORDBOOK.votes||{};
  const said=named?voteChip(r.mk,!!r.p,r.b||"",rc&&rc.mf)
    :chip(r.p?(W.passed||"Motion Passed"):(W.failed||"Motion Failed"),"rcres "+(r.p?"pass":"fail"));
  const close=votesClose(r);
  // The date the file gives, leading to the session day that counts the roll
  // call, where that is another (`s`), and to none where no page counts it.
  const day=r.d,sat=votesSitting(r);
  const who=r.b&&b?billMention(b.n||r.b,`bill/${String(b.year)}/${String(r.b).toLowerCase()}`)
    :r.b?esc(votesBillWords(r.b))
    :r.w?nobillWords({k:r.id},{w:r.w})
    :`<span class="none">no bill</span>`;
  // A named motion is asked by its name, as the row draws it, without the gloss.
  const M=W.motions||{},name=named&&CMP.own(M,r.mk)?String(M[r.mk].motion||""):"";
  const ask=!r.b&&r.w&&!votesSaysMore(name||r.q,r.w)?"":`<span class="vq">${question}</span>`;
  const mine=letter?`<td class="v" data-l="Their vote"><span class="vcast v-${
    esc(String(VOTES_BALLOT[letter]||"").slice(0,3).toLowerCase())}">${
    esc(ballotWord(VOTES_BALLOT[letter]||""))}</span></td>`:"";
  return `<tr>
    <td class="d" data-l="Date">${sat?sittingLink(r.c,sat,esc(dateWords(day)),b?r.b:"",r.id):esc(dateWords(day))}<span class="vch">${
      esc(CHAMBER_SHORT[r.c]||r.c)}</span></td>
    <td class="b" data-l="On">${who}${b&&b.title?`<span class="vt" translate="no">${esc(b.title)}</span>`:""}
      ${ask}</td>${mine}
    <td class="o" data-l="Result"><span class="vres"><i class="vtal">${r.y}–${r.n}</i>${said}</span>${close?`<i class="thr">${esc(close)}</i>`:""}${
      rc&&rc.tn?`<i class="thr">${esc(rc.tn)}</i>`:""}${rc&&rc.oc?`<i class="thr">${esc(rc.oc)}</i>`:""}</td></tr>`
    +votesRing(r,i,letter?5:4);
}
function votesRing(r,i,cols){
  const rc=(RCX||{})[r.id];
  if(!rc||rc.y==null||rc.n==null)return "";
  const open=!!VT.open[r.id];
  const b=r.b?(votesBy(r.t)||new Map()).get(String(r.b).toUpperCase()):null;
  const nb=!r.b&&rc.c!=null&&rc.ct?String(rc.ct):"";
  const bkey=r.b&&b?`${b.year}/${String(r.b).toUpperCase()}`:nb?`nobill/${nb}`:"";
  let body="";
  if(open){
    const d=bkey&&rc.c!=null?BILL_RECS[bkey]:null,card=d&&(d.rollcalls||[])[rc.c];
    if(bkey&&rc.c!=null&&!CMP.own(BILL_RECS,bkey))(nb?nobillRecord:billRecord)(bkey,votesDraw);
    body=card&&(card.members||[]).length
      ?donut(nb?`NB-${nb}`:String(r.b).toUpperCase(),rc.c,card)
      :simpleDonut({yeas:r.y,nays:r.n,passed:!!r.p,threshold_needed:rc.nd||null},"vs",i);
    if(b)body+=`<p class="src"><a href="bill/${esc(String(b.year))}/${esc(String(r.b).toLowerCase())}/votes">Every vote on ${
      esc(b.n||r.b)}, on its Votes tab</a></p>`;
  }
  return `<tr class="vring"><td colspan="${cols}"><details data-vring="${esc(r.id)}"${open?" open":""}>
    <summary data-vring-s="${esc(r.id)}">How everyone voted</summary>${open?`<div class="vringbody">${body}</div>`:""}
    </details></td></tr>`;
}

// THE COUNT LINE SAYS WHOSE VOTES AND WHICH DAY (the review of 14 November
// 2026): from a member's page on a phone the member's name was only inside
// the folded Filters, and the count was of the roll calls held, 591, where
// she voted on 397. A member's line counts the roll calls they voted yea or
// nay on, of those the list holds; a session day is named by its chamber
// and day, where the term would otherwise be.
function votesCountWords(n,st,person,voted){
  const ch={H:"the House’s session day",S:"the Senate’s session day"}[votesOneBody(st)]||"the session days";
  const where=st.day?`from ${ch} of ${dateWords(st.day,"full")}`
    :`in ${st.term==="all"?"every term":termDash(st.term)}`;
  const who=person?String(person.m.display_plain||person.m.name||st.member):"";
  const rcs=k=>`${k.toLocaleString()} roll call${k===1?"":"s"}`;
  if(who)return n?`${who} voted yea or nay on ${voted.toLocaleString()} of ${rcs(n)} ${where}`
    :`0 roll calls of ${who} ${where}`;
  return `${n.toLocaleString()} ${n===1?"vote":"votes"} ${where}`;
}
// ---- the page's list: everything asked for, then the filters at the side and the rows
function votesDraw(){
  const box=document.getElementById("vlist"),st=VT.st;
  if(!box||!VT.idx||!st)return;
  const terms=VT.idx.terms,scope=st.term==="all"?terms:[st.term];
  const cnt=document.getElementById("vcount");
  const q=st.q;
  scope.forEach(votesNeedRows);
  const loaded=scope.filter(t=>VT.rows[t]);
  const person=st.member?votesPerson(st.member):null;
  if(st.member){votesNeedPeople();scope.forEach(votesNeedBallots);}
  const ids=person?person.ids:null;
  const balReady=!st.member||(person&&scope.every(t=>VT.bal[t]));
  needRollcalls();
  // The search: a bill number is a number; anything else is words, read
  // against the bills of the terms in scope and their text.
  const num=q?billNumbers(q):null;
  let gs=null;
  const need_=[];
  if(q&&!num){
    scope.forEach(t=>{if(votesWants(t))need_.push(t);});
    need_.forEach(votesEnsure);
    wantText(scope,votesDraw);
    gs=voteGroups(q,IDX.filter(b=>scope.includes(b.term)));
  }
  const reading=loaded.length<scope.length||!balReady||need_.length||(q&&!num&&textState(scope)==="loading");
  const pool=[];
  loaded.forEach(t=>VT.rows[t].forEach(r=>pool.push(r)));
  // The rows the words find; the list is those the filters pass, and the
  // filters at the side count those the others pass.
  const held=reading&&(!balReady||need_.length);
  const hit=held?[]:votesSearched(pool,st,gs,num);
  let rows=held?[]:votesSorted(hit.filter(r=>votesPass(r,st,ids)),st,gs);
  VT.present=new Set(pool.map(r=>r.k));
  VT.cnt=held||votesShut()?null:votesCounts(hit,st,ids);
  votesFacets(VT.cnt,VT.present);
  const cap=(st.show||0)+VOTES_SHOW,shown=rows.slice(0,cap);
  // Each shown row's bill is named by its term's index: asked for, and the
  // rows drawn when it is here, so that a number is never drawn bare and then
  // changed.
  const unread=[...new Set(shown.filter(r=>r.b).map(r=>r.t))].filter(votesWants);
  unread.forEach(votesEnsure);
  const waiting=reading||unread.length;
  const where=st.term==="all"?"every term":termDash(st.term);
  if(cnt){
    const voted=ids?rows.filter(r=>{const l=votesLetter(r,ids);return l==="Y"||l==="N";}).length:0;
    cnt.textContent=waiting&&!shown.length?"Reading the votes…"
      :votesCountWords(rows.length,st,person,voted)+(waiting?", reading the rest…":"");
  }
  const clear=`<button type="button" class="link" data-vclear="1">Clear the search and filters</button>`;
  if(VT.err&&!pool.length){
    box.innerHTML=`<p class="note" role="alert">The votes could not be loaded. <code>${esc(VT.err)}</code></p>`;return;
  }
  if(waiting&&!shown.length){box.innerHTML="";return;}
  if(!rows.length){
    let did="";
    if(q&&!num&&gs){
      const sp=spelling(gs,IDX.filter(b=>scope.includes(b.term)));
      if(sp&&sp.need)votesWords();
      else if(sp)did=` Did you mean <button type="button" class="link" data-vq="${esc(sp.q)}">${esc(sp.q)}</button>?`;
    }
    box.innerHTML=`<p class="note" role="status">No recorded vote matches${q?` &ldquo;${esc(q)}&rdquo;`:""}
      in ${esc(where)}.${did} ${clear}.</p>`;
    return;
  }
  const withMember=!!ids;
  const left=rows.length-shown.length;
  box.innerHTML=`<table class="votes vfull${withMember?"":" vthree"}"><thead><tr><th>Date</th>
      <th>The bill and the question</th>${withMember?"<th>Their vote</th>":""}<th>Result</th>
      </tr></thead><tbody>${shown.map((r,i)=>votesRowHtml(r,i,withMember?votesLetter(r,ids):""))
        .join("")}</tbody></table>${left?`<p class="src"><button type="button" class="link" data-vmore="1">Show ${
      Math.min(VOTES_SHOW,left).toLocaleString()} more</button> &mdash; ${left.toLocaleString()} of ${
      rows.length.toLocaleString()} not yet shown.</p>`:""}`;
}
// Every word any bill has used, for "Did you mean" (the bill search's, once).
function votesWords(){
  if(VT.words)return;
  VT.words="loading";
  need("sidx/words.json").then(j=>{VT.words=wordsAdd(j)?"ready":"failed";})
    .catch(()=>{VT.words="failed";}).then(()=>{if(VT.words==="ready")votesDraw();});
}

// ---- the page's controls at work
// A term picked is the reader's; dates picked, or a session day or a member,
// move a term the reader has not picked to theirs (votesRetime), and dates
// picked replace a session day (the review of 14 November 2026: dates in
// 2003 or a former member showed "0 votes in 2025–2026"). The Sort is a
// control like the rest.
function votesChange(k,v){
  const st=VT.st;
  st[k]=v;st.show=0;
  if(k==="term")st.tauto=false;
  if(k==="from"||k==="to"){
    const had=!!st.day;
    st.day="";st.tauto=true;votesRetime(st,VT.idx.terms);
    if(had){votesControls();votesAddress();votesBadge();votesDraw();return;}
    votesTermShown();
  }
  votesAfter();
}
// A box ticked or unticked: its group's values, in the group's own order.
function votesTick(k,v,on){
  const st=VT.st;
  if(!VOTES_TICKS[k])return;
  st[k]=VOTES_TICKS[k].filter(x=>x===v?on:st[k].includes(x));st.show=0;
  votesAfter();
}
// The member chosen or cleared, from a click: the term follows them.
function votesMember(slug){
  const st=VT.st;
  st.member=slug;st.show=0;st.tauto=true;
  if(slug)VT.memText="";
  votesRetime(st,VT.idx.terms);
  votesControls();votesAfter();
}
// Clear all filters, as the bill search's does: every group's, the words, the
// term picked and the order kept; a term the reader has not picked follows.
function votesClearFilters(){
  const st=VT.st;
  for(const k of Object.keys(VOTES_TICKS))st[k]=[];
  st.from="";st.to="";st.day="";st.member="";st.show=0;VT.memText="";
  votesRetime(st,VT.idx.terms);
  votesControls();votesAfter();
}
// The Term select shows the term the dates moved it to.
function votesTermShown(){
  const sel=document.getElementById("vterm");
  if(sel&&VT.st)sel.value=VT.st.term;
}
// After a change: the close-vote line where Margin asks for close votes, the
// Sort's own order where the reader has picked none (a search is best match),
// the address, the Filter button's count and the list.
function votesAfter(){
  const st=VT.st,c=document.getElementById("vclose"),so=document.getElementById("vsort");
  if(c)c.hidden=!st.margin.includes("close");
  if(so&&document.activeElement!==so)so.value=st.sort||votesSortDefault(st);
  votesAddress();votesBadge();votesDraw();
}
function votesSuggest(text){
  VT.memText=String(text||"");
  const ul=document.getElementById("vsug");
  if(!ul)return;
  const h=votesSugHtml(VT.memText);
  ul.innerHTML=h;ul.hidden=!h;
}
document.addEventListener("input",e=>{
  if(!window.GR_VOTES||!VT.st)return;
  const t=e.target;
  if(t.id==="vq"){
    clearTimeout(VT.typing);
    VT.typing=setTimeout(()=>{VT.st.q=t.value.trim();VT.st.show=0;votesAfter();},160);
  }else if(t.id==="vmem"){votesNeedPeople();votesSuggest(t.value);}
});
document.addEventListener("change",e=>{
  if(!window.GR_VOTES||!VT.st)return;
  const t=e.target,d=t.dataset||{};
  if(d.vtick){votesTick(d.vtick,t.value,!!t.checked);return;}
  if(d.vf)votesChange(d.vf,t.value);
});
// RETURN, OR THE BOX'S OWN KEY, as the bill search's: the words now, without
// the pause the typing waits for, and the keyboard let go of.
document.addEventListener("submit",e=>{
  if(!window.GR_VOTES||!e.target||e.target.id!=="vform")return;
  e.preventDefault();
  const q=document.getElementById("vq");
  if(!q||!VT.st)return;
  clearTimeout(VT.typing);
  VT.st.q=q.value.trim();VT.st.show=0;votesAfter();
  if(q.blur)q.blur();
});
document.addEventListener("click",e=>{
  if(!window.GR_VOTES||!VT.st||!e.target.closest)return;
  const c=s=>e.target.closest(s);
  if(c("[data-vmore]")){VT.st.show=(VT.st.show||0)+VOTES_SHOW;votesDraw();return;}
  if(c("[data-vclear]")){
    const m=document.getElementById("vmem");
    if(m)m.value="";
    VT.memText="";
    VT.st=votesDefault(VT.idx.terms);votesControls();votesAfter();return;}
  if(c("[data-vclearf]")){votesClearFilters();return;}
  const vq=c("[data-vq]");
  if(vq){VT.st.q=vq.getAttribute("data-vq");VT.st.show=0;votesControls();votesAfter();return;}
  const pick=c("[data-vpick]");
  if(pick){votesMember(pick.getAttribute("data-vpick"));return;}
  if(c("[data-vmemclear]")){votesMember("");return;}
  if(c("[data-vdayclear]")){
    VT.st.day="";VT.st.show=0;VT.st.tauto=true;votesRetime(VT.st,VT.idx.terms);
    votesControls();votesAfter();return;}
  // A group's head opens or shuts it, and the side is drawn again as it was.
  const g=c("#vfacets .fhead");
  if(g){
    const k=g.getAttribute("data-g"),o=VT.openG||(VT.openG=new Set(["body"]));
    o.has(k)?o.delete(k):o.add(k);
    votesFacets(VT.cnt,VT.present);return;}
  // THE FILTER BUTTON, as the bill search's (#ftoggle): the class on the frame
  // round the button, the groups and the list, which the stylesheet moves,
  // and the groups drawn as they open.
  const ftb=c("#vftoggle");
  if(ftb){
    const l=document.getElementById("vlay");
    if(!l)return;
    const open=l.classList.toggle("fopen");
    ftb.setAttribute("aria-expanded",open?"true":"false");
    if(open)votesDraw();
  }
});
// ESCAPE SHUTS THE PANEL, from inside it or from its button, and leaves the
// keyboard on the button, as the bill search's does.
document.addEventListener("keydown",e=>{
  if(window.GR_VOTES&&e.key==="Escape"&&e.target.closest&&e.target.closest("#vfacets,#vftoggle")){
    const l=document.getElementById("vlay"),b=document.getElementById("vftoggle");
    if(l&&b&&l.classList.contains("fopen")){l.classList.remove("fopen");b.setAttribute("aria-expanded","false");b.focus();}
  }
});
// A ring opened or shut stays so through the list's next drawing.
document.addEventListener("toggle",e=>{
  const d=e.target;
  if(!window.GR_VOTES||!d||!d.matches||!d.matches("details[data-vring]"))return;
  const k=d.getAttribute("data-vring");
  if(!!VT.open[k]===d.open)return;
  if(d.open)VT.open[k]=true;else delete VT.open[k];
  if(d.open)votesDraw();
},true);
window.addEventListener("popstate",()=>{
  if(!window.GR_VOTES||!VT.idx)return;
  VT.st=votesRead(location.search,VT.idx.terms);votesOpenFor(VT.st);votesControls();votesDraw();
});
// A phone turned, or a window narrowed or widened: the pickers' words and
// order, and the side drawn where it has come into sight.
if(PHONE_ROW&&PHONE_ROW.addEventListener)PHONE_ROW.addEventListener("change",()=>{if(window.GR_VOTES)votesFit();});
if(FACETS_NARROW&&FACETS_NARROW.addEventListener)
  FACETS_NARROW.addEventListener("change",()=>{if(window.GR_VOTES&&VT.st&&!votesShut())votesDraw();});

function votesInit(){
  const root=document.getElementById("vpage"),box=document.getElementById("vlist");
  if(!root||!box)return;
  Promise.all([need("meta.json").then(m=>{META=m;}).catch(()=>{}),need("votes/index.json")])
    .then(([,idx])=>{
      if(!idx||!Array.isArray(idx.terms)||!idx.terms.length)throw new Error("votes/index.json names no term");
      VT.idx=idx;
      VT.st=votesRead(location.search,idx.terms);
      votesOpenFor(VT.st);
      if(VT.st.member)votesNeedPeople();
      votesControls();votesDraw();
    })
    .catch(e=>{
      const c=document.getElementById("vcount");
      if(c)c.textContent="";
      box.innerHTML=`<p class="note" role="alert">The votes could not be loaded. <code>${esc(e.message||String(e))}</code></p>`;
    });
}
if(window.GR_VOTES)votesInit();
