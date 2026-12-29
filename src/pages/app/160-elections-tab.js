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

