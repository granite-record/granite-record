// GRANITE_VERSION: 2026-12-26.2
/* ONE SEARCH OF CARDS WITH THE BILL SEARCH'S FILTERS (the owner, 25 December
   2026: "I think the bill filter style is what we should generally go with for
   the sites search functions in terms of filtering"). Two pages: Elections, a
   card a race, and All Members, a card a person. The frame is card_search.py's
   and the data each page's builder's (elections_search.py,
   build_member_search.py); this file finds, filters, orders and draws.

   KINDS holds what differs between the pages. Everything under THE SEARCH is
   the same code for both, and the groups, their boxes and the person chip are
   the bill search's own functions (fgroupFrame, fcheck, pchip, in app.js and
   components.js, which load before this).

   NOTHING IS WORKED OUT HERE THAT A READER COULD TAKE FOR A FACT: a margin, a
   winner, a seat and a year are the builders' and are drawn as they came. */
(function(){
"use strict";
const root=document.getElementById("cs");
if(!root)return;
const at=id=>document.getElementById(id);
const uniq=a=>a.filter((x,i)=>a.indexOf(x)===i);
const said=n=>Number(n).toLocaleString("en-US");
const STEP=25;

// ---- words, and what was typed ----------------------------------------------
// Letters without their accents, an apostrophe dropped inside a name ("O'Brien",
// "OBrien"), everything else a gap.
const fold=s=>String(s==null?"":s).normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase()
  .replace(/['\u2019.]/g,"").replace(/[^a-z0-9]+/g," ").trim();
const words=s=>{const f=fold(s);return f?f.split(" "):[];};
// Every word typed begins a word here; a number is a whole number, so "Dover 2"
// is not Dover Ward 21.
const holds=(have,typed)=>typed.every(w=>have.some(h=>/^\d+$/.test(w)?h===w:h.startsWith(w)));
// The titles a name is written after.
const TITLES=["rep","sen","representative","senator","former"];
let ABBR={};       // county name -> the short form the General Court prints
/* A SEAT, TYPED AS ONE: "Strafford 21", "Straf 21", "Straf. 21", "Strafford
   District 21", "SD 4", "Senate 4". Its county (or "S") and its number, or null.
   A town and a ward is not one: "Dover 2" names no county. */
function seatOf(q){
  const m=/^(?:(?:state )?(?:house|representative) )?([a-z]+)(?: county)?(?: district| no)? ?(\d{1,3})$/.exec(
    fold(q).replace(/^state senate/,"senate").replace(/^senate district/,"senate").replace(/^senatorial/,"senate"));
  if(!m)return null;
  const w=m[1],n=String(+m[2]);
  if(w==="sd"||w==="senate"||w==="sen")return {c:"S",n};
  const c=Object.keys(ABBR).filter(k=>fold(ABBR[k])===w||(w.length>=3&&fold(k).startsWith(w)));
  return c.length===1?{c:c[0],n}:null;
}
function ask(q){
  const typed=words(q);
  const rest=typed.filter(w=>!TITLES.includes(w));
  return {raw:q,seat:seatOf(q),w:rest.length?rest:typed};
}
const CHECK='<svg class="er-cksvg" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M2.6 8.7 6.3 12.3 13.4 4.3"/></svg>';
// The parties by app.js's own words (PARTY_NAME); X is any other, and a candidate of two.
const partyChip=v=>chip(PARTY_NAME[v],/^[RDI]$/.test(v)?"pt-"+v:"");
const code1=p=>p.length===1&&PARTY_NAME[p]?p:"X";

const KINDS={};

// ---- ELECTIONS ----------------------------------------------------------------
// A candidate's marks, elections_search.py's own: elected (in a primary, nominated),
// held a seat that day, a named write-in, tied for the last seat, and in a primary
// one the files do not settle.
const WON=1,INC=2,WRITE_IN=4,TIED=8,UNSETTLED=16;
// A primary by its party's ballot ("Democratic primary"), a member's Elections tab's own words.
const ballot=pp=>electionBallot({pp});
KINDS.elections={
  pick:"election",
  load(d){
    ABBR=d.abbr||{};
    this.years=d.years;
    // An election is picked by its year, a primary by its year and the word.
    d.years.forEach(y=>{y.y=y.d.slice(0,4);y.v=y.y+(y.pr?"-primary":"");});
    d.races.forEach((r,i)=>{
      r.i0=i;r.y=d.years[r.e].y;r.v=d.years[r.e].v;r.id=d.years[r.e].d+"."+r.i;
      r.wt=words(r.t+" "+(r.pp?ballot(r.pp):"")+" "+(r.o==="H"?"State House "+(ABBR[r.c]||""):r.o==="S"?"SD":"Ballot question"));
      // A winner linked to a member's page is found by the name in its address too: four
      // years' House files print surnames only. The address's seat at its end is not a name.
      r.wx=r.o==="Q"?[]:r.x.map(c=>words(c[0]+" "+c[5].replace(/-[a-z]+-\d+[a-z]?$/,"")));
      r.wn=r.w.map(words);
    });
    return d.races;
  },
  picks(){return this.years.map(y=>[y.v,y.y+(y.pr?" Primary":" General")])
    .concat([["all","All Elections"]]);},
  inPick:(r,v)=>v==="all"||r.v===v,
  where(v){
    const y=this.years.find(x=>x.v===v),p=this.years.filter(x=>x.pr).length,g=this.years.length-p;
    return y?`in the ${y.y} ${y.pr?"state primary":"general election"}`
      :`in ${g} general election${g===1?"":"s"}${p?` and ${p} state primar${p===1?"y":"ies"}`:""}`;},
  others:"in other elections",
  count(rows){
    const q=rows.filter(r=>r.o==="Q").length,n=rows.length-q,out=[];
    if(n||!q)out.push(`${said(n)} race${n===1?"":"s"}`);
    if(q)out.push(`${said(q)} ballot question${q===1?"":"s"}`);
    return out.join(" and ");
  },
  // 0 its district, 1 one candidate, 2 one town or ward, 3 a word from each; -1 not found.
  rank(r,Q){
    if(Q.seat)return r.o!=="Q"&&r.n===Q.seat.n&&(Q.seat.c==="S"?r.o==="S":r.c===Q.seat.c)?0:-1;
    if(holds(r.wt,Q.w))return 0;
    if(r.wx.some(c=>holds(c,Q.w)))return 1;
    if(r.wn.some(t=>holds(t,Q.w)))return 2;
    return !Q.w.some(w=>/^\d+$/.test(w))&&holds([].concat(r.wt,...r.wx,...r.wn),Q.w)?3:-1;
  },
  facets:[
    // Said only where there is more than one to pick from: a primary's parties, or every election.
    {k:"type",label:"Type of Election",open:true,all:["general","D","L","R"],few:true,most:true,vals:r=>[r.pp||"general"],
      text:v=>v==="general"?"General election":ballot(v)},
    {k:"office",label:"Office",open:true,all:["senate","house","question"],few:true,
      vals:r=>[r.o==="S"?"senate":r.o==="H"?"house":"question"],
      text:v=>({senate:"State Senate",house:"State House",question:"Ballot question"})[v]},
    {k:"margin",label:"Margin",open:true,all:["u5","5-10","10-20","20","unopposed"],vals:r=>r.b?[r.b]:[],
      text:v=>({"u5":"Under 5 points","5-10":"5 to 10 points","10-20":"10 to 20 points","20":"20 points or more",
        unopposed:"Unopposed"})[v]},
    {k:"party",label:"Party Elected",all:["R","D","I","L","X"],few:true,
      vals:r=>r.pp?[]:uniq(r.x.filter(c=>c[4]&WON).map(c=>code1(c[1]))),
      text:v=>v==="X"?"Other or cross-nominated":PARTY_NAME[v],word:v=>v==="X"?chip("Other or cross-nominated"):partyChip(v)},
    // Said only of a race that is decided and whole: one not final has no loser yet.
    {k:"incumbent",label:"Incumbents",all:["won","renamed","lost","none"],few:true,
      vals(r){
        if(r.o==="Q"||r.nf||r.h||r.s==="tie"||r.x.some(c=>c[4]&UNSETTLED))return [];
        const a=r.x.filter(c=>c[4]&INC),out=[];
        if(a.some(c=>c[4]&WON))out.push(r.pp?"renamed":"won");
        if(a.some(c=>!(c[4]&WON)))out.push("lost");
        return a.length?out:["none"];
      },
      text:v=>({won:"Re-elected",renamed:"Nominated again",lost:"Lost",none:"None running"})[v]},
    {k:"county",label:"County (House)",vals:r=>r.c?[r.c]:[],text:v=>v}],
  sorts:[["best","Best match","Best match"],["district","District order","By district"],
    ["close","Smallest margin first","Smallest margin"],["wide","Largest margin first","Largest margin"]],
  sort0:st=>st.q?"best":"district",
  order(k){
    const p=r=>r.s==="tie"?0:r.p==null?null:r.p;
    const by=sign=>(a,b)=>{const x=p(a),y=p(b);
      return x==null||y==null?(x==null)-(y==null)||a.i0-b.i0:sign*(x-y)||sign*((a.g||0)-(b.g||0))||a.i0-b.i0;};
    return k==="close"?by(1):k==="wide"?by(-1):null;
  },
  button:"Write-ins, towns and past results",
  buttonFor(r){return r.o==="Q"?"Counties and what it needed":this.button;},
  name(r){return `${r.t}, ${r.y}${r.pp?" "+ballot(r.pp):""}`;},
  gap(r){
    if(r.st)return r.st;
    if(r.s==="tie")return "Tied for the last seat";   // a primary's says its own (r.st)
    if(r.s!=="contested"||r.o==="Q")return "";
    return `${r.k>1?(r.pp?"Last nomination won":"Last seat won"):"Won"} by ${said(r.g)} vote${r.g===1?"":"s"}`;
  },
  one(c,share,mark){
    const p=c[1],name=p?`${c[0]} (${p})`:c[0];
    const who=pchip({party_code:code1(p),display_full:name,slug:c[5]});
    return `<li class="cs-c"><span class="cs-ck">${c[4]&WON?`<span title="${mark}">${CHECK}<span class="sr">${mark}</span></span>`:""}</span>`
      +`<span class="cs-who">${c[4]&INC?who.replace(/<\/span>$/,'<span class="er-inc" title="Incumbent">*<span class="sr"> Incumbent</span></span></span>'):who}`
      +`${c[4]&WRITE_IN?' <span class="er-wi">write-in</span>':""}${c[4]&TIED?" "+chip("Tied"):""}</span>`
      +`<span class="cs-v"><b>${said(c[2])}</b>${share&&c[3]?`<span class="cs-s"><i> \u00b7 </i>${esc(c[3])}</span>`:""}</span></li>`;
  },
  card(r,st){
    const y=this.years[r.e],won=r.x.filter(c=>c[4]&WON),
      lost=r.x.filter(c=>!(c[4]&WON)&&(r.o==="Q"||!(c[4]&WRITE_IN)||(c[4]&(INC|TIED|UNSETTLED))));
    const mark=r.pp?"Nominated":"Elected";
    const list=a=>`<ul class="cs-cs">${a.map(c=>this.one(c,r.k<2,mark)).join("")}</ul>`;
    // TWO COLUMNS ONLY WHERE EVERY SEAT IS DECIDED: "Not elected" is a thing to say of a
    // candidate only then.
    const two=r.k>1&&!r.nf&&!r.h&&won.length===r.k&&lost.length;
    const body=two
      ?`<div class="cs-two"><div><p class="cs-h">${mark}</p>${list(won)}</div><div><p class="cs-h">Not ${mark.toLowerCase()}</p>${list(lost)}</div></div>`
      :list(won.concat(lost));
    const towns=r.w.length>4?r.w.slice(0,3).join(", ")+` and ${r.w.length-3} more`:r.w.join(", ");
    return {head:`<h3 class="cnum">${esc(r.t)}</h3>`,
      chip:r.m?chip(r.m,"cstat"+(r.mp?" pt-"+r.mp:""),"m"):"",
      meta:[r.pp||st.pick==="all"?{html:electionKind(r.pp?ballot(r.pp):"General election",r.pp)+esc(dateWords(y.d,"medium"))}
        :dateWords(y.d,"medium"),r.o==="Q"?"Statewide":towns,
        r.o==="Q"?"":`${r.k} seat${r.k===1?"":"s"}`,r.rc?"Recounted":"",
        // Beside today's districts, a number of older lines is another place.
        st.pick==="all"&&r.o!=="Q"&&y.l!==this.years[0].l?`District lines of ${y.l}`:""],
      body,gap:this.gap(r)};
  },
  key(rows){
    const any=(f,p)=>rows.some(r=>(p==null||!!r.pp===p)&&r.x.some(c=>c[4]&f)),out=[];
    const marks=[any(WON,false)?"Elected":"",any(WON,true)?"Nominated":""].filter(Boolean);
    if(marks.length)out.push(`${CHECK} ${marks.join(" or ")}`);
    if(any(INC))out.push("* Incumbent");
    return out.join(' <span aria-hidden="true">\u00b7</span> ');
  },
  // A primary's own: folded under one line that says what it holds, so the list starts at the top.
  fold(v){
    const y=this.years.find(x=>x.v===v);
    return y&&y.notes?{h:y.notes.length>1?`Not every ${y.y} race is shown: which, and how nominees are read`:"How nominees are read",p:y.notes}:null;
  },
  notes(v){
    const ys=this.years.filter(y=>v==="all"||y.v===v),out=[];
    for(const y of ys)if(y.gone)out.push(`Not on file for ${y.y}: ${y.gone}, which the Secretary of State\u2019s site no longer serves.`);
    if(v==="all"){if(ys.some(y=>y.notes))out.push("Some races of the primaries are not shown: pick a primary to see which, and why.");}
    const u=ys.filter(y=>y.surnames),s=uniq(u.map(y=>y.y)).reverse();
    const of=[u.some(y=>!y.pr)&&"State House",u.some(y=>y.pr)&&"primary"].filter(Boolean).join(" and ");
    if(s.length)out.push(`The ${of} files of ${s.length>1?s.slice(0,-1).join(", ")+" and "+s[s.length-1]:s[0]} print most candidates\u2019 surnames only, so search for a candidate of ${s.length>1?"those years":"that year"} by surname.`);
    return out;
  },
  files:{},
  opened(r){
    const y=this.years[r.e],f=`elections/${y.d}-cards.json`;
    if(!this.files[y.d])this.files[y.d]=need(f).catch(e=>{delete this.files[y.d];throw e;});
    return this.files[y.d].then(cards=>{
      if(!cards[r.i])throw new Error(`${f} has no ${r.i}`);
      const same=r.o==="Q"?[]:ROWS.filter(x=>x!==r&&x.o===r.o&&x.n===r.n&&(x.c||"")===(r.c||""));
      const seat=r.t.replace(/ \(floterial\)$/,"");
      // A general's race on its year's page; a primary's in this search, which is its only page.
      const at=x=>x.pp?`elections/?election=${x.v}&amp;q=${encodeURIComponent(seat)}`:`${esc(this.years[x.e].u)}#${esc(x.i)}`;
      const past=list=>`<ul class="cs-past">${list.map(x=>{
        const u=this.years[x.e],w=x.x.filter(c=>c[4]&WON).map(c=>c[1]&&!x.pp?`${c[0]} (${c[1]})`:c[0]).join(", ");
        return `<li><a href="${at(x)}">${esc(x.y)}${x.pp?" "+esc(ballot(x.pp)):""}</a> ${esc([w,x.m,x.st].filter(Boolean).join(" \u00b7 "))}${
          u.l!==y.l?` <span class="cs-n">On the district lines drawn in ${esc(u.l)}, which may be other towns.</span>`:""}</li>`;}).join("")}</ul>`;
      const G=same.filter(x=>!x.pp),P=same.filter(x=>x.pp);
      return `<h4>Full results</h4>${cards[r.i]}`
        +(r.o==="Q"?"":`<h4>Towns and wards</h4><p>${esc(r.w.join(", "))}</p>`)
        +(G.length?`<h4>${esc(seat)} in ${r.pp?"":"other "}general elections</h4>${past(G)}`:"")
        +(P.length?`<h4>${esc(seat)} in ${r.pp?"other ":""}state primaries</h4>${past(P)}`:"")
        +(r.pp?`<p class="cs-src">From the Secretary of State\u2019s results files of the ${esc(dateWords(y.d,"full"))}, state primary.</p>`
          :`<p class="cs-src"><a href="${esc(y.u)}${r.o==="Q"?"":"#"+esc(r.i)}">The ${esc(r.y)} election\u2019s page</a>, with the Secretary of State\u2019s files it is read from.</p>`);
    });
  }
};

// ---- ALL MEMBERS -----------------------------------------------------------------
// A term's key as its years are written: "2015-2016", "2015\u20132016".
const dash=t=>t.replace("-","\u2013");
const years=ss=>ss.map(([a,b])=>a===b?String(a):`${a}\u2013${b}`).join(", ");
KINDS.members={
  pick:"term",
  load(d){
    ABBR=d.abbr||{};
    this.T=d.terms;this.whole=d.whole;this.lines=d.lines;
    d.members.forEach((r,i)=>{
      r.i0=i;r.id=r.u;
      r.w1=words(r.s.split(",")[0]);r.wa=words(r.s+" "+r.n);
      // [the term's key, chamber, seat], newest first
      r.t=r.t.map(([t,c,s])=>[d.terms[t],c,s]);
    });
    return d.members;
  },
  picks(){return [["all","All Terms"]].concat(this.T.map(t=>[t,`${dash(t)} Term`,dash(t)]));},
  // The terms of `r` the pick is about, and of them the ones at the seat typed.
  terms:(r,v)=>v==="all"?r.t:r.t.filter(t=>t[0]===v),
  atSeat(t,s){const x=seatOf(t[2]);return !!x&&x.c===s.c&&x.n===s.n;},
  inPick(r,v,Q){return this.terms(r,v).some(t=>!Q||!Q.seat||this.atSeat(t,Q.seat));},
  where(v){return v==="all"?`on record since ${this.T[this.T.length-1].slice(0,4)}`:`in the ${dash(v)} term`;},
  others:"in other terms",
  count:rows=>`${said(rows.length)} member${rows.length===1?"":"s"}`,
  // 0 the seat typed, or a surname; 1 a surname's beginning; 2 any part of the name.
  rank(r,Q){
    if(Q.seat)return r.t.some(t=>this.atSeat(t,Q.seat))?0:-1;
    if(!holds(r.wa,Q.w))return -1;
    return Q.w.some(w=>r.w1.includes(w))?0:Q.w.some(w=>r.w1.some(x=>x.startsWith(w)))?1:2;
  },
  facets:[
    {k:"status",label:"Status",open:true,all:["now","former"],vals:r=>[r.f?"former":"now"],
      text:v=>v==="now"?"Serving now":"Former"},
    {k:"chamber",label:"Chamber",open:true,all:["S","H"],vals:(r,st)=>uniq(KINDS.members.terms(r,st.pick).map(t=>t[1])),
      text:v=>v==="S"?"Senate":"House"},
    // ONE PARTY A PERSON is all the General Court's record gives, so under an earlier term's
    // members the group says which one it counts by.
    {k:"party",label:"Party (latest on record)",open:true,all:["R","D","I","L","X"],few:true,vals:r=>[code1(r.p)],
      text:v=>PARTY_NAME[v],word:partyChip},
    {k:"county",label:"County (House)",vals:(r,st)=>uniq(KINDS.members.terms(r,st.pick).map(t=>t[1]==="H"&&t[2]?(seatOf(t[2])||{}).c:"").filter(Boolean)),
      text:v=>v},
    {k:"seat",label:"Seat",find:"Find a seat",vals:(r,st)=>uniq(KINDS.members.terms(r,st.pick).map(t=>t[2]).filter(Boolean)),
      text:v=>v,is(v,s){return KINDS.members.atSeat(["","",v],s);}}],
  sorts:[["best","Best match","Best match"],["name","Last name, A to Z","Last name"],["recent","Most recent term first","Most recent term"]],
  sort0:st=>st.q&&!seatOf(st.q)?"best":"name",
  order:k=>k==="recent"?(a,b)=>a.t[0][0]<b.t[0][0]?1:a.t[0][0]>b.t[0][0]?-1:a.i0-b.i0:null,
  button:"Every term and seat",
  name:r=>r.n,
  lineOf(t){return this.lines.find(l=>+t.slice(0,4)>=l[0]);},
  // The terms' years run together: 1989-1998, 2001-2002.
  run(ts){
    const out=[];
    uniq(ts.map(t=>+t.slice(0,4))).sort((a,b)=>a-b).forEach(a=>{
      const l=out[out.length-1];
      if(l&&l[1]+1===a)l[1]=a+1;else out.push([a,a+1]);});
    return years(out);
  },
  /* THE YEARS, as the member's own page gives them ("On Record"), and for one serving now the
     run the term in session goes on with as "since": their page's years are its votes', and a
     term that has had none yet is not on it. */
  served(r){
    const now=this.T[0],y0=+now.slice(0,4),by=r.y.map(([c,ss])=>[c,ss.slice()]);
    if(!r.f){
      const c=r.t[0][1];
      let mine=by.find(x=>x[0]===c);
      if(!mine){mine=[c,[]];by.push(mine);}
      mine[2]=1;
    }
    return by.map(([c,ss,on])=>{
      const name=c==="S"?"Senate":"House";
      if(!on)return `${name} ${years(ss)}`;
      const l=ss[ss.length-1],goes=l&&l[1]>=y0-1,before=goes?ss.slice(0,-1):ss,
        last=goes&&l[0]<y0?`since ${l[0]}`:`${dash(now)} term`;
      return `${name} ${before.length?years(before)+" and ":""}${last}`;
    }).join(" \u00b7 ");
  },
  card(r,st,held){
    const picked=st.pick!=="all",ts=this.terms(r,st.pick),
      seats=uniq((picked?ts:r.t.slice(0,1)).map(t=>t[2]||""));
    const right=held?this.run(held.map(t=>t[0]))
      :seats.some(Boolean)?(picked||!r.f?"":"Last seat ")+seats.filter(Boolean).join(", ")
      :picked?"Seat not on record":"";
    return {cls:"cs-person",
      head:`<h3 class="cnum">${pchip({party_code:code1(r.p),display_full:`${r.f?"Former ":""}${r.n} (${r.p})`,slug:r.u})}</h3>`,
      chip:right?`<span class="cs-seat">${esc(right)}</span>`:"",
      meta:[this.served(r)],body:"",gap:""};
  },
  /* ONE SEAT'S HOLDERS, newest first, under the district lines each sat on: the number is
     another place once the lines are redrawn. Otherwise the two chambers apart. */
  groups(list,st){
    const Q=ask(st.q),one=st.sel.seat.length===1?seatOf(st.sel.seat[0]):!st.sel.seat.length&&Q.seat;
    const picked=r=>this.terms(r,st.pick);
    if(one){
      return this.lines.map(l=>{
        const held=r=>picked(r).filter(t=>this.atSeat(t,one)&&this.lineOf(t[0])===l);
        const rows=list.filter(r=>held(r).length).sort((a,b)=>{
          const x=held(a)[0][0],y=held(b)[0][0];return x<y?1:x>y?-1:a.i0-b.i0;});
        const seat=one.c==="S"?"SD"+one.n:`${ABBR[one.c]} ${one.n}`;
        return {k:"l"+l[0],h:l[1]?`${seat}, district lines of ${l[1]}`:`${seat}, district lines before ${this.lines[this.lines.length-2][1]}`,
          rows,at:held};
      }).filter(g=>g.rows.length);
    }
    const of=c=>st.sel.chamber.length&&!st.sel.chamber.includes(c)?[]:list.filter(r=>picked(r).some(t=>t[1]===c
      &&(!st.sel.seat.length||st.sel.seat.includes(t[2]))));
    const S=of("S"),H=of("H");
    return [{k:"S",h:"Senate",rows:S},{k:"H",h:"House of Representatives",rows:H}].filter(g=>g.rows.length);
  },
  notes(v,st){
    const seat=st.sel.seat.length||ask(st.q).seat,old=v==="all"?seat:v<this.whole;
    return old?[`Before ${this.whole.slice(0,4)} this lists only members who also served later, so ${
      seat?"a seat\u2019s earlier holders are not all here":"it is not everyone who sat in the term"}.`
      +(seat?" A member whose seat in a term is not on record is not listed under it.":"")]:[];
  },
  opened(r){
    return `<table class="cs-t"><thead><tr><th scope="col">Term</th><th scope="col">Chamber</th><th scope="col">Seat</th><th scope="col">District lines</th></tr></thead><tbody>${
      r.t.map(t=>{const l=this.lineOf(t[0]);return `<tr><td>${esc(dash(t[0]))}</td><td>${t[1]==="S"?"Senate":"House"}</td><td>${esc(t[2]||"Not on record")}</td><td>${
        esc(l[1]||"Before "+this.lines[this.lines.length-2][1])}</td></tr>`;}).join("")}</tbody></table>`
      +`<p><a href="legislator/${esc(r.u)}">${esc(r.n)}\u2019s page</a>: ${r.v||r.b?`${said(r.v)} recorded vote${r.v===1?"":"s"} and ${said(r.b)} sponsored bill${r.b===1?"":"s"}`:"no recorded votes or sponsored bills yet"}.</p>`;
  }
};

// ---- THE SEARCH -----------------------------------------------------------------
const K=KINDS[root.getAttribute("data-kind")];
let ROWS=[],st=null,openG=new Set(),find={},drawn="",typing=0;
const opened=new Map();        // a card's id -> its opened HTML, or "" while it loads
const facet=k=>K.facets.find(f=>f.k===k);
const blank=()=>({pick:K.picks()[0][0],q:"",sort:"",sel:Object.fromEntries(K.facets.map(f=>[f.k,[]])),show:STEP});
function read(){
  const u=new URLSearchParams(location.search),s=blank(),p=u.get(K.pick);
  if(p&&K.picks().some(x=>x[0]===p))s.pick=p;
  s.q=(u.get("q")||"").trim();
  const so=u.get("sort");
  if(K.sorts.some(x=>x[0]===so))s.sort=so;
  for(const f of K.facets){
    const ok=new Set(f.all||[].concat(...ROWS.map(r=>f.vals(r,{pick:"all"}))));
    s.sel[f.k]=uniq(u.getAll(f.k)).filter(v=>ok.has(v));
    if(s.sel[f.k].length)openG.add(f.k);
  }
  return s;
}
// EVERY FILTER IN THE ADDRESS, so a link or a bookmark shows the same list.
function address(){
  const u=new URLSearchParams();
  if(st.pick!==K.picks()[0][0])u.set(K.pick,st.pick);
  if(st.q)u.set("q",st.q);
  for(const f of K.facets)for(const v of st.sel[f.k])u.append(f.k,v);
  if(st.sort)u.set("sort",st.sort);
  const qs=u.toString();
  try{
    if(qs!==location.search.replace(/^\?/,""))
      history.replaceState(history.state,"",location.pathname+(qs?"?"+qs:"")+location.hash);
  }catch(_){}
}
const chosen=()=>K.facets.reduce((n,f)=>n+st.sel[f.k].length,0);
const pass=(r,skip,s=st)=>K.facets.every(f=>f.k===skip||!s.sel[f.k].length||f.vals(r,s).some(v=>s.sel[f.k].includes(v)));
const here=r=>K.inPick(r,st.pick,st.q?ask(st.q):null);
// The rows the words find, each with how well (rank), the pick aside.
function found(){
  if(!st.q)return ROWS.map(r=>({r,n:0}));
  const Q=ask(st.q);
  return ROWS.map(r=>({r,n:K.rank(r,Q)})).filter(x=>x.n>=0);
}
function sorted(list){
  const k=st.sort||K.sort0(st),cmp=K.order(k);
  const a=list.slice();
  if(cmp)a.sort((x,y)=>cmp(x.r,y.r));
  else if(k==="best")a.sort((x,y)=>x.n-y.n||x.r.i0-y.r.i0);
  return a.map(x=>x.r);
}
const narrowed=()=>!!(FACETS_NARROW&&FACETS_NARROW.matches&&!at("cslay").classList.contains("fopen"));

function side(base){
  const fx=at("csfacets");
  if(!fx||narrowed())return;
  let h="";
  for(const f of K.facets){
    const on=st.sel[f.k],n={};
    for(const r of base)if(pass(r,f.k))for(const v of f.vals(r,st))n[v]=(n[v]||0)+1;
    const has=new Set([].concat(...ROWS.filter(r=>K.inPick(r,st.pick)).map(r=>f.vals(r,st))));
    // A group with nothing to pick in this election or term is not drawn: a primary elects
    // no party, and one general election is of one kind (`most`).
    if(!on.length&&has.size<(f.most?2:1))continue;
    let vals=f.all?f.all.filter(v=>!f.few||has.has(v)||on.includes(v))
      :[...new Set([...has,...on])].sort((a,b)=>f.text(a).localeCompare(f.text(b),"en",{numeric:true}));
    let box="";
    if(f.find){
      const t=find[f.k]||"",w=words(t);
      box=`<label class="sr" for="csfind-${f.k}">${esc(f.find)}</label><input class="sbox" id="csfind-${f.k}" data-csfind="${f.k}" type="search" autocomplete="off" spellcheck="false" placeholder="${esc(f.find)}" value="${esc(t)}">`;
      const s=seatOf(t);
      vals=vals.filter(v=>on.includes(v)||(n[v]&&(s?f.is(v,s):holds(words(f.text(v)),w))));
      vals=vals.filter(v=>on.includes(v)).concat(vals.filter(v=>!on.includes(v)));
    }
    const inner=box+(vals.map(v=>fcheck("data-cf",f.k,v,on.includes(v),!n[v]&&!on.includes(v),false,
      f.word?f.word(v):esc(f.text(v)),said(n[v]||0))).join("")||`<p class="fnone">No match</p>`);
    h+=fgroupFrame(f.k,esc(f.label),openG.has(f.k),on.length,inner,!f.find);
  }
  if(chosen())h+='<button type="button" class="link vclearall" data-csclear="1">Clear all filters</button>';
  if(h===drawn&&fx.innerHTML)return;
  const act=document.activeElement,here=act&&act.id&&fx.contains(act)?act.id:"";
  const caret=here&&typeof act.selectionStart==="number"?[act.selectionStart,act.selectionEnd]:null;
  const held=here?null:focusKey();
  const keep=fx.scrollTop,inner=[...fx.querySelectorAll(".fbody")].map(e=>e.scrollTop);
  fx.innerHTML=h;drawn=h;
  fx.scrollTop=keep;
  [...fx.querySelectorAll(".fbody")].forEach((e,i)=>{if(inner[i])e.scrollTop=inner[i];});
  const back=here&&at(here);
  if(back){back.focus();if(caret)try{back.setSelectionRange(caret[0],caret[1]);}catch(_){}}
  else refocus(held);
}
// THE FILTERS IN USE, each with its ×, as the bill search shows them.
function bar(){
  const items=[].concat(...K.facets.map(f=>st.sel[f.k].map(v=>({f,v}))));
  at("csbar").innerHTML=items.length?`<div class="fbar" role="region" aria-label="Filters in use">${items.map(({f,v})=>
    `<span class="pill fpill"><span class="fv"><span class="fk">${esc(f.label)}:</span> ${esc(f.text(v))}</span>`
    +`<button type="button" class="fx" data-csoff="${esc(f.k)}" data-v="${esc(v)}" aria-label="${esc(`Remove filter: ${f.label}: ${f.text(v)}`)}">\u00d7</button></span>`).join("")}${
    items.length>1?'<button type="button" class="link fclear" data-csclear="1">Clear all</button>':""}</div>`:"";
  const b=document.querySelector("#cstoggle .badge");
  if(b){b.textContent=items.length?String(items.length):"";b.hidden=!items.length;}
}
let seq=0;                     // each drawn card's body has an id of its own: a person may be listed twice
function cardHtml(r,extra){
  const c=K.card(r,st,extra),on=opened.has(r.id),h=opened.get(r.id),body="cs-body-"+(++seq);
  return `<article class="card cs-card${on?" open":""}${c.cls?" "+c.cls:""}" data-id="${esc(r.id)}"><div class="chead">`
    +`<div class="crow">${c.head}${c.chip}</div>`
    +`<p class="cs-meta">${c.meta.filter(Boolean).map(m=>typeof m==="string"?esc(m):m.html).join(" \u00b7 ")}</p>`
    +c.body
    +`<div class="cs-foot">${c.gap?`<b>${esc(c.gap)}</b>`:""}<button type="button" class="cs-more" data-csopen="${esc(r.id)}" aria-expanded="${on}"${
      on?` aria-controls="${body}"`:""}>${on?"Show less":esc(K.buttonFor?K.buttonFor(r):K.button)}<span class="sr">, ${esc(K.name?K.name(r):r.t+", "+r.y)}</span><span class="chev" aria-hidden="true">▸</span></button></div></div>`
    +(on?`<div class="cbody" id="${body}">${h||'<p class="cs-wait">Loading\u2026</p>'}</div>`:"")+"</article>";
}
/* THE LIST RUNS ON AS IT IS SCROLLED, as the bill search's does (the owner, 26 December
   2026: "remove the show all 24 senators and show more ... and instead have it extend on
   scrolling down like the bill search does"). ITEMS is the whole list, each group's heading
   with its first card; LAID how many of its cards are on the page. The line after the last
   (#csend) is the bill search's own: reaching it lays the next cards before it, and its button
   does the same where nothing watches the scroll. */
let AT={},ITEMS=[],LAID=0,watch=null;   // AT: a card's id -> what its group told it, for drawing one card again
const laid=(from,to)=>ITEMS.slice(from,to).map(x=>x.h+cardHtml(x.r,x.at)).join("");
// Counted by the group the list has reached, as its heading counts it: a member of both
// chambers is a card in each, so the two together are more than the members found.
const endLine=()=>{
  const g=ITEMS[LAID-1].g,n=ITEMS.slice(0,LAID).filter(x=>x.g===g).length;
  return `Showing ${said(n)} of ${said(g.rows.length)}${g.h?" in the "+esc(g.h):""} \u2014 <button type="button" class="link" data-csmore="1">show more</button>`;
};
function extend(){
  const end=at("csend");
  if(!end||LAID>=ITEMS.length)return;
  const from=LAID,mine=end.contains(document.activeElement);
  LAID=st.show=Math.min(ITEMS.length,LAID+STEP);
  end.insertAdjacentHTML("beforebegin",laid(from,LAID));
  if(LAID<ITEMS.length){end.innerHTML=endLine();look();}
  else{end.remove();if(watch)watch.disconnect();}
  // The button went with the line it was in: the first card it asked for takes the keyboard.
  if(mine){const b=document.querySelectorAll("#cslist .card")[from];const o=b&&b.querySelector("[data-csopen]");if(o)o.focus({preventScroll:true});}
}
// Watched afresh after each batch: a line still in sight is not heard of twice.
function look(){
  if(watch)watch.disconnect();
  const end=at("csend");
  if(!end||!window.IntersectionObserver)return;
  watch=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting))extend();},{rootMargin:"600px"});
  watch.observe(end);
}
function draw(){
  const hit=found(),inHere=hit.filter(x=>here(x.r)),base=inHere.map(x=>x.r);
  const list=sorted(inHere.filter(x=>pass(x.r))),all=ROWS.filter(r=>K.inPick(r,st.pick));
  side(base);bar();address();
  const c=at("cscount"),w=K.where(st.pick);
  c.textContent=list.length<all.length?`${K.count(list)} of ${said(all.length)} ${w}`:`${K.count(all)} ${w}`;
  AT={};
  ITEMS=(K.groups?K.groups(list,st):[{h:"",rows:list}]).flatMap(g=>g.rows.map((r,i)=>{
    if(g.at)AT[r.id]=g.at(r);
    return {r,g,at:AT[r.id],h:i?"":g.h?`<h2 class="cs-g">${esc(g.h)} <span>${said(g.rows.length)}</span></h2>`:`<h2 class="sr">Results</h2>`};}));
  LAID=Math.min(st.show,ITEMS.length);
  const h=laid(0,LAID)+(LAID<ITEMS.length?`<p class="more" id="csend">${endLine()}</p>`:"");
  // WHAT THE SAME WORDS FIND ELSEWHERE: a name typed in one election, or one term, that is
  // in another is a press away and never taken for "not on file".
  const rest=st.q&&st.pick!==K.any?hit.filter(x=>!here(x.r)&&pass(x.r,"",{...st,pick:K.any})).length:0;
  const over=rest?`<p class="cs-over">${list.length?"The same search also finds":"The same search finds"} ${said(rest)} ${esc(K.others)}. <button type="button" class="link" data-csany="1">Search all of them</button></p>`:"";
  const none=list.length?"":`<p class="cs-none">Nothing ${esc(w)} matches ${st.q?`\u201c${esc(st.q)}\u201d`:"these filters"}${st.q&&chosen()?" with these filters":""}.</p>`;
  const key=K.key?K.key(list):"";
  const notes=K.notes?K.notes(st.pick,st):[],fold=K.fold?K.fold(st.pick):null;
  const held=focusKey();
  // What else the words find is over a list that runs on, whose end is a long way down.
  const far=LAID<ITEMS.length;
  const note=n=>`<p class="cs-note">${esc(n)}</p>`;
  at("cslist").innerHTML=(far?over:"")+notes.map(note).join("")
    +(fold?`<details class="cs-fold"><summary>${esc(fold.h)}</summary>${fold.p.map(note).join("")}</details>`:"")
    +(key?`<p class="cs-key">${key}</p>`:"")+none+h+(far?"":over);
  look();
  refocus(held);
}
const rowOf=id=>ROWS.find(r=>r.id===id);
const cardsOf=id=>[...document.querySelectorAll("#cslist .card[data-id]")].filter(e=>e.getAttribute("data-id")===id);
function redrawCard(id,focus){
  const el=cardsOf(id),r=rowOf(id);
  if(!el.length||!r)return;
  const n=el.indexOf((document.activeElement&&document.activeElement.closest)?document.activeElement.closest(".card"):null);
  el.forEach(e=>{e.outerHTML=cardHtml(r,AT[id]);});
  if(focus){
    const b=[...document.querySelectorAll("#cslist [data-csopen]")].filter(e=>e.getAttribute("data-csopen")===id)[Math.max(0,n)];
    if(b)b.focus({preventScroll:true});
  }
}
function toggle(id){
  const r=rowOf(id);
  if(!r)return;
  if(opened.has(id)){opened.delete(id);redrawCard(id,true);return;}
  opened.set(id,"");redrawCard(id,true);
  Promise.resolve().then(()=>K.opened(r)).then(h=>h,e=>`<p class="note" role="alert">This could not be loaded. <code>${esc(e.message||String(e))}</code></p>`)
    .then(h=>{if(!opened.has(id))return;opened.set(id,h);
      cardsOf(id).forEach(e=>{const b=e.querySelector(".cbody");if(b)b.innerHTML=h;});});
}

// ---- the controls ------------------------------------------------------------------
const narrowRow=()=>!!(PHONE_ROW&&PHONE_ROW.matches);
function options(sel,list,cur){
  sel.innerHTML=list.map(([v,long,short])=>`<option value="${esc(v)}">${esc(narrowRow()&&short?short:long)}</option>`).join("");
  sel.value=cur;
}
function controls(){
  options(at("csyear"),K.picks(),st.pick);
  options(at("cssort"),K.sorts,st.sort||K.sort0(st));
  const q=at("csq");
  q.disabled=false;at("csgo").disabled=false;
  if(document.activeElement!==q)q.value=st.q;
}
// A change of the words or the filters starts the list again from its top.
function changed(){
  st.show=STEP;
  const so=at("cssort");
  if(document.activeElement!==so)so.value=st.sort||K.sort0(st);
  draw();
}
const typedNow=()=>{clearTimeout(typing);const v=at("csq").value.trim();if(v!==st.q){st.q=v;changed();}};
root.addEventListener("input",e=>{
  if(!st)return;
  if(e.target.id==="csq"){clearTimeout(typing);typing=setTimeout(typedNow,160);}
  const k=e.target.getAttribute("data-csfind");
  if(k){find[k]=e.target.value;side(found().filter(x=>here(x.r)).map(x=>x.r));}
});
root.addEventListener("change",e=>{
  if(!st)return;
  const t=e.target,k=t.getAttribute("data-cf");
  if(k){
    const f=facet(k),a=st.sel[k].filter(v=>v!==t.value);
    if(t.checked)a.push(t.value);
    st.sel[k]=f.all?f.all.filter(v=>a.includes(v)):a;
    changed();
  }else if(t.id==="csyear"){st.pick=t.value;changed();}
  else if(t.id==="cssort"){st.sort=t.value===K.sort0(st)?"":t.value;changed();}
});
root.addEventListener("submit",e=>{
  if(e.target.id!=="csform")return;
  e.preventDefault();
  if(st){typedNow();at("csq").blur();}
});
root.addEventListener("click",e=>{
  if(!st)return;
  const near=s=>e.target.closest(s);
  const o=near("[data-csopen]");
  if(o){toggle(o.getAttribute("data-csopen"));return;}
  const g=near("#csfacets .fhead");
  if(g){const k=g.getAttribute("data-g");openG.has(k)?openG.delete(k):openG.add(k);
    side(found().filter(x=>here(x.r)).map(x=>x.r));return;}
  const x=near("[data-csoff]");
  if(x){
    const k=x.getAttribute("data-csoff"),v=x.getAttribute("data-v"),i=[...document.querySelectorAll("#csbar .fx")].indexOf(x);
    st.sel[k]=st.sel[k].filter(y=>y!==v);changed();
    if(e.detail===0){const xs=document.querySelectorAll("#csbar .fx");(xs[Math.min(i,xs.length-1)]||at("csq")).focus();}
    return;
  }
  if(near("[data-csclear]")){
    for(const f of K.facets)st.sel[f.k]=[];
    find={};changed();
    if(e.detail===0)at("csq").focus();
    return;
  }
  if(near("[data-csmore]")){extend();return;}
  if(near("[data-csany]")){st.pick=K.any;at("csyear").value=K.any;changed();window.scrollTo(0,Math.min(window.scrollY,root.offsetTop));return;}
  if(near("#cstoggle")){
    const l=at("cslay"),on=l.classList.toggle("fopen");
    at("cstoggle").setAttribute("aria-expanded",String(on));
    if(on)draw();
    return;
  }
  // The whole head of a card opens it, as a bill's does: not a link in it, nor words being picked.
  const h=near(".cs-card .chead");
  if(h&&!near("a,button,input,label")&&!String(window.getSelection&&window.getSelection()||""))
    toggle(h.parentNode.getAttribute("data-id"));
});
root.addEventListener("keydown",e=>{
  if(e.key!=="Escape"||!e.target.closest("#csfacets,#cstoggle"))return;
  const l=at("cslay"),b=at("cstoggle");
  if(l.classList.contains("fopen")){l.classList.remove("fopen");b.setAttribute("aria-expanded","false");b.focus();}
});
window.addEventListener("popstate",()=>{if(st){st=read();controls();draw();}});
/* BACK TO THE LIST AS IT WAS LEFT: how much of it was laid, and the place on it, kept for this
   address while the tab is open, since a list that runs on starts again at its first cards. */
const PLACE="gr.cards";
window.addEventListener("pagehide",()=>{
  if(st&&LAID>STEP)ssSet(PLACE,JSON.stringify([location.pathname+location.search,LAID,window.scrollY]));
});
function returned(){
  let was=null;
  try{
    const nav=performance.getEntriesByType("navigation")[0];
    if(nav&&nav.type==="back_forward")was=JSON.parse(ssGet(PLACE)||"null");
  }catch(_){}
  return was&&was[0]===location.pathname+location.search?was:null;
}
if(PHONE_ROW&&PHONE_ROW.addEventListener)PHONE_ROW.addEventListener("change",()=>{if(st)controls();});
if(FACETS_NARROW&&FACETS_NARROW.addEventListener)FACETS_NARROW.addEventListener("change",()=>{if(st)draw();});

if(!K)return;
K.any=K.any||"all";
need(root.getAttribute("data-file")).then(d=>{
  ROWS=K.load(d);
  if(!ROWS.length)throw new Error("the list is empty");
  openG=new Set(K.facets.filter(f=>f.open).map(f=>f.k));
  const was=returned();
  st=read();if(was)st.show=was[1];
  controls();draw();
  if(was)window.scrollTo(0,was[2]);
}).catch(e=>{
  at("cscount").textContent="";
  at("cslist").innerHTML=`<p class="note" role="alert">The list could not be loaded. <code>${esc(e.message||String(e))}</code></p>`;
});
})();
