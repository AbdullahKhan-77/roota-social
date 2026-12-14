/* Story engine for the teaching channel.
   One stage for the whole film. Objects ("actors") are created once and then changed by timed operations,
   so the picture evolves with the narration instead of cutting to a new card every sentence.
   Bottom subtitles with coloured key words, chapter headers at the top, a follow card at the end.
   S = {total, seed, beats:[{s,d,chapter:{n,label}|null, chunks:[{t0,t1,words:[{w,key}]}], ops:[{op,..,t}]}], end:{s,d}} */

/* ---------------- basics ---------------- */
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const R = rng(S.seed || 7), rr=(a,b)=>a+(b-a)*R();
const tl = gsap.timeline({paused:true});
const cues = [], typers = [];
const stage = document.getElementById('stage');
function $(tag, cls, parent, html){const e=document.createElement(tag); if(cls) e.className=cls; if(html!==undefined) e.innerHTML=html; if(parent) parent.appendChild(e); return e;}
function css(e, o){Object.assign(e.style, o); return e;}
const esc = s => String(s??'').replace(/[&<>]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const cue = (t, n) => cues.push([+(+t).toFixed(3), n]);
const NS='http://www.w3.org/2000/svg';
function sv(tag, parent, attrs){ const e=document.createElementNS(NS,tag); for(const k in attrs) e.setAttribute(k, attrs[k]); parent.appendChild(e); return e; }
function svgBox(parent, w, h){ const s=sv('svg', parent, {width:w, height:h, viewBox:`0 0 ${w} ${h}`}); css(s,{position:'absolute',left:0,top:0}); return s; }

const C = Object.assign({bg:'#0C0E12', bg2:'#07080B', fg:'#EDEAE3', mute:'#7E8391', dim:'#3A3F4B', acc:'#F2B84B', acc2:'#5FD0C5',
  good:'#62D48F', bad:'#F06A6A', violet:'#A78BFA', card:'#13161C', cardb:'rgba(255,255,255,.09)', line:'rgba(255,255,255,.14)', glow:'242,184,75', glow2:'95,208,197'},
  (THO && THO.story) || {});
const TONE = {focus:C.acc, good:C.good, bad:C.bad, info:C.acc2, dim:C.dim, acc:C.acc, warn:C.acc, new:C.violet};
const tone = k => TONE[k] || TONE.focus;
const hexA = (hex, a) => { const h=hex.replace('#',''); const n=parseInt(h.length===3?h.split('').map(c=>c+c).join(''):h,16); return `rgba(${n>>16&255},${n>>8&255},${n&255},${a})`; };

/* ---------------- line icons ---------------- */
const ICON = {
 user:'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0', users:'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M16 3.5a4 4 0 0 1 0 7.5M18 14a7 7 0 0 1 4 7',
 phone:'M7 2h10v20H7zM11 18h2', laptop:'M4 5h16v10H4zM2 19h20', db:'M12 3c4.4 0 8 1.3 8 3s-3.6 3-8 3-8-1.3-8-3 3.6-3 8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3',
 server:'M4 4h16v6H4zM4 14h16v6H4zM8 7h.01M8 17h.01', lock:'M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3', key:'M8 15a4 4 0 1 1 0-8 4 4 0 0 1 0 8zM11.5 11H21M18 11v3M21 11v2',
 globe:'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18', cloud:'M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19 10a4 4 0 0 1-1 8z',
 cpu:'M7 7h10v10H7zM10 10h4v4h-4zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4', file:'M6 3h9l4 4v14H6zM14 3v5h5',
 mail:'M3 5h18v14H3zM3 6l9 7 9-7', clock:'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2', bulb:'M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z',
 gear:'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1',
 warn:'M12 3 2 20h20zM12 10v4M12 17h.01', check:'M4 12l5 5L20 6', x:'M6 6l12 12M18 6L6 18', search:'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4',
 terminal:'M4 6l6 6-6 6M12 18h8', bug:'M8 6a4 4 0 0 1 8 0M6 10h12v4a6 6 0 0 1-12 0zM12 10v10M3 13h3M18 13h3', book:'M4 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H4zM20 4h-6M20 4v14h-6',
 brain:'M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3h1V4zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3h-1V4z',
 chart:'M4 20V10M10 20V4M16 20v-7M22 20H2', shield:'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z', box:'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10',
 blender:'M7 3h10l-1.5 11h-7zM8.5 14h7l1 3h-9zM7.5 17h9v4h-9zM12 19h.01', hash:'M5 9h14M5 15h14M10 3 8 21M16 3l-2 18',
 arrow:'M5 12h14M13 6l6 6-6 6', send:'M4 12 20 4l-6 16-3-7z', link:'M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1'
};
const icon = (n, size, col, sw) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${col}" stroke-width="${sw||1.7}" stroke-linecap="round" stroke-linejoin="round"><path d="${ICON[n]||ICON.box}"/></svg>`;
const avatarImg = (size) => `<img src="${B.avatar}" style="width:${size}px;height:${size}px;border-radius:50%;display:block">`;
const logo0 = (size, acc, fg) => `<svg width="${size}" height="${size}" viewBox="0 0 32 32"><rect x="2" y="2" width="28" height="28" rx="8" fill="none" stroke="${acc}" stroke-width="2.4"/><text x="16" y="21.2" text-anchor="middle" font-family="Geist" font-weight="700" font-size="${(MARK||'').length > 2 ? 10 : 13}" fill="${fg}">${esc(MARK||'')}</text></svg>`;
const logo = (size, acc, fg) => B.avatar ? avatarImg(size) : logo0(size, acc, fg);

/* ---------------- typing (evaluated every frame) ---------------- */
function typeText(el, text, t0, cps){ el.textContent=''; typers.push({el, text:String(text), t0, cps:cps||40}); return t0 + String(text).length/(cps||40); }
function evalTypers(t){ for(const ty of typers){ if (t < ty.t0 - .05) { ty.el.textContent=''; continue; } const n=Math.max(0, Math.min(ty.text.length, Math.floor((t-ty.t0)*ty.cps))); ty.el.textContent = ty.text.slice(0,n); } }

/* ---------------- layout ---------------- */
const SAFE = {x:56, top:360, bottom:1330};
const PL = {
  main:   {x:56, y:400, w:968, h:920}, full:{x:40, y:380, w:1000, h:950},
  top:    {x:56, y:390, w:968, h:430}, bottom:{x:56, y:860, w:968, h:460},
  upper:  {x:56, y:390, w:968, h:300}, middle:{x:56, y:700, w:968, h:300}, lower:{x:56, y:1010, w:968, h:310},
  left:   {x:40, y:430, w:490, h:860}, right:{x:550, y:430, w:490, h:860},
  center: {x:56, y:560, w:968, h:600}
};
const MAXS = {character:1.5, title:1, formula:1.1, counter:1.15, card:1.25, table:1.2, array:1.15, code:1.05, term:1.05};
const A = {};          // live actors by id
const THREED = S.mode === '3d'; window.__teach = [];
const teachMark = (t) => window.__teach.push([+(+t).toFixed(3), Object.keys(A).length]);

/* camera group: everything that is part of the story */
const world = $('div','',stage); css(world,{position:'absolute',inset:0,transformOrigin:'50% 45%'});
tl.fromTo(world,{scale:1},{scale:1.035,duration:S.total,ease:'none'},0);

const RANK = {upper:0, top:1, middle:2, main:3, center:3, full:3, lower:4, bottom:5};
const AREA = {x:56, y:396, w:968, h:925, gap:44};
function makeActor(id, type, aw, ah, place, t){
  if (A[id]) remove(id, t-.01, true);
  const auto = Object.values(A).filter(o=>o.auto);
  if (RANK[place||'main'] !== undefined && auto.length >= 3) remove(auto.sort((x,y)=>x.born-y.born)[0].id, t-.02, true);
  const slot=$('div','slot',world), art=$('div','art',slot);
  css(art,{width:aw+'px',height:ah+'px'});
  const a = {id, type, slot, art, aw, ah, place: place||'main', born:t, auto: RANK[place||'main'] !== undefined};
  A[id] = a; teachMark(t);
  if (a.auto) relayout(t, a); else layout(a, a.place, t, false);
  tl.fromTo(slot,{autoAlpha:0,y:36,filter:'blur(10px)'},{autoAlpha:1,y:0,filter:'blur(0px)',duration:.6,ease:'power3.out',immediateRender:true},t);
  cue(t,'pop');
  return a;
}
/* stack everything on screen top to bottom, as big as it fits */
function relayout(t, fresh){
  const list = Object.values(A).filter(o=>o.auto).sort((x,y)=> (RANK[x.place]-RANK[y.place]) || (x.born-y.born));
  if (!list.length) return;
  const want = list.map(o=> Math.min(AREA.w/o.aw, MAXS[o.type]||1.4));
  const gaps = AREA.gap*(list.length-1);
  let need = list.reduce((s,o,i)=> s + o.ah*want[i], 0);
  const f = Math.min(1, (AREA.h-gaps)/need);
  const hs = list.map((o,i)=> o.ah*want[i]*f); const tot = hs.reduce((a,b)=>a+b,0)+gaps;
  let y = AREA.y + Math.max(0, (AREA.h - tot)/2)*.8;
  list.forEach((o,i)=>{ const box={x:AREA.x, y:y, w:AREA.w, h:hs[i]}; y += hs[i]+AREA.gap;
    layout(o, box, t, o!==fresh && o.placed); o.placed = true; });
}
function boxOf(place){ return typeof place === 'object' ? place : (PL[place] || PL.main); }
function layout(a, place, t, animate){
  const b = boxOf(place); const s = Math.min(b.w/a.aw, b.h/a.ah, MAXS[a.type]||1.6);
  if (typeof place !== 'object') a.place = place; a.s = s; a.box = b;
  const props = {left:b.x+'px', top:b.y+'px', width:b.w+'px', height:b.h+'px'};
  if (!animate) { if (!a.placed) { css(a.slot, props); css(a.art,{transform:`scale(${s})`}); } tl.set(a.slot, props, Math.max(0,t-.001)); tl.set(a.art,{scale:s}, Math.max(0,t-.001)); }
  else { tl.to(a.slot,{...props,duration:.8,ease:'power3.inOut'},t); tl.to(a.art,{scale:s,duration:.8,ease:'power3.inOut'},t); }
}
/* screen rectangle of a point inside an actor's art (for notes and arrows) */
function screenPt(a, x, y){ const b=a.box; return {x: b.x + b.w/2 + (x - a.aw/2)*a.s, y: b.y + b.h/2 + (y - a.ah/2)*a.s}; }
function remove(id, t, quiet){ const a=A[id]; if(!a) return; tl.to(a.slot,{autoAlpha:0,y:-24,filter:'blur(8px)',duration:.45,ease:'power2.in'},t); delete A[id]; teachMark(t); if(!quiet) relayout(t+.1); }
const pulse = (el, t) => tl.fromTo(el,{scale:1.14},{scale:1,duration:.5,ease:'back.out(2)',immediateRender:false},t);

/* =================================================================== actors */
const MK = {};

/* big hook / statement text */
MK.title = (o, t) => {
  const words = String(o.text||'').split(/\s+/).filter(Boolean), keys = new Set((o.keys||[]).map(k=>k.toLowerCase().replace(/[^\w]/g,'')));
  const a = makeActor(o.id||'title','title',940,520,o.place||'center',t);
  if (o.kicker) { const k=$('div','lab',a.art); css(k,{position:'absolute',left:0,right:0,top:'40px',textAlign:'center',color:C.acc}); k.textContent=o.kicker; }
  const box=$('div','serif',a.art); css(box,{position:'absolute',left:0,right:0,top:o.kicker?'100px':'0',bottom:0,display:'flex',flexWrap:'wrap',justifyContent:'center',alignContent:'center',gap:'0 .24em',
    fontSize:(o.size|| (words.join(' ').length>40?96:118))+'px',lineHeight:1.02,letterSpacing:'-.02em',textAlign:'center'});
  words.forEach((w,i)=>{ const s=$('span','',box); s.textContent=w; const k=keys.has(w.toLowerCase().replace(/[^\w]/g,''));
    css(s,{display:'inline-block',color:k?C.acc:C.fg,fontStyle:k?'italic':'normal'});
    tl.fromTo(s,{opacity:0,y:40,filter:'blur(12px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'power3.out'},t+.1+i*.06); });
  if (o.sub){ const s=$('div','serif',a.art); css(s,{position:'absolute',left:0,right:0,bottom:'-70px',textAlign:'center',fontStyle:'italic',fontSize:'44px',color:C.mute}); s.textContent=o.sub;
    tl.fromTo(s,{opacity:0},{opacity:1,duration:.6},t+.6+words.length*.06); }
  a.box2 = box; return a;
};

/* binary tree (level order, null for gaps) */
MK.tree = (o, t) => {
  const vals=(o.nodes||[]).slice(0,31); let levels=0; while((1<<levels)-1 < vals.length) levels++;
  const named = vals.some(v=>v!=null && String(v).length>2);
  const r = named? 54 : 46, lh = 190, aw = 980, ah = levels*lh + 40;
  const a = makeActor(o.id,'tree',aw,ah,o.place||'main',t); a.pos=[]; a.nodes=[]; a.r=r;
  const svg = svgBox(a.art, aw, ah); a.svg=svg; a.edges=[];
  vals.forEach((v,i)=>{ const d=Math.floor(Math.log2(i+1)), k=i-((1<<d)-1), n=1<<d;
    a.pos[i] = {x: aw*(k+.5)/n, y: 30 + r + d*lh}; });
  vals.forEach((v,i)=>{ if(v==null||i===0) return; const p=Math.floor((i-1)/2); if(vals[p]==null) return;
    const A0=a.pos[p], B0=a.pos[i]; const e=sv('line',svg,{x1:A0.x,y1:A0.y,x2:B0.x,y2:B0.y,stroke:C.line,'stroke-width':3});
    a.edges[i]=e; const L=Math.hypot(B0.x-A0.x,B0.y-A0.y); css(e,{strokeDasharray:L,strokeDashoffset:L}); tl.to(e,{strokeDashoffset:0,duration:.5,ease:'power2.out'},t+.25+Math.floor(Math.log2(i+1))*.18); });
  const hues=[C.acc,C.acc2,C.violet,C.good,'#F59E8B','#7FB2FF'];
  vals.forEach((v,i)=>{ if(v==null) return; const p=a.pos[i], el=$('div','',a.art);
    const col = named ? hues[i%hues.length] : C.fg;
    css(el,{position:'absolute',left:p.x-r+'px',top:p.y-r+'px',width:2*r+'px',height:2*r+'px',borderRadius:'50%',background:C.card,border:`3px solid ${named?hexA(col,.7):C.line}`,
      display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',font:`600 ${named?24:34}px ${named?'Geist':"'Geist Mono'"}`,color:C.fg,boxShadow:'0 14px 30px -12px rgba(0,0,0,.8)'});
    if (named) { const av=$('div','',el); css(av,{width:'30px',height:'30px',borderRadius:'50%',background:hexA(col,.85),marginBottom:'4px',boxShadow:`0 0 0 4px ${hexA(col,.18)}`}); }
    const tx=$('div','',el); tx.textContent=v;
    a.nodes[i]=el; tl.fromTo(el,{scale:0,opacity:0},{scale:1,opacity:1,duration:.45,ease:'back.out(2)'},t+.15+Math.floor(Math.log2(i+1))*.18+(i%2)*.05); });
  return a;
};

/* array of cells */
MK.array = (o, t) => {
  const vals=(o.values||[]).slice(0,12), n=vals.length, cw=Math.min(130, 900/n), gap=12, aw=n*(cw+gap)-gap, ah=cw+170;
  const a = makeActor(o.id,'array',aw,ah,o.place||'main',t); a.cells=[]; a.vals=vals.slice(); a.cw=cw; a.gap=gap; a.ptrs={};
  if (o.label){ const l=$('div','lab',a.art); css(l,{position:'absolute',left:0,top:'-8px',color:C.mute}); l.textContent=o.label; }
  vals.forEach((v,i)=>{ const c=$('div','mono',a.art); css(c,{position:'absolute',left:i*(cw+gap)+'px',top:'80px',width:cw+'px',height:cw+'px',borderRadius:'18px',background:C.card,border:`2px solid ${C.cardb}`,
      display:'flex',alignItems:'center',justifyContent:'center',fontSize:Math.min(44,cw*.4)+'px',fontWeight:500,color:C.fg});
    c.textContent = v ?? ''; a.cells.push(c);
    if (o.index !== false){ const ix=$('div','mono',a.art); css(ix,{position:'absolute',left:i*(cw+gap)+'px',top:80+cw+12+'px',width:cw+'px',textAlign:'center',fontSize:'20px',color:C.mute}); ix.textContent=i; }
    tl.fromTo(c,{y:30,opacity:0},{y:0,opacity:1,duration:.4,ease:'power3.out'},t+.1+i*.05); });
  return a;
};

/* bars (values as heights), good for sorting */
MK.bars = (o, t) => {
  const vals=(o.values||[]).slice(0,14).map(Number), n=vals.length, bw=Math.min(90, 880/n), gap=14, mx=Math.max(...vals,1), aw=n*(bw+gap)-gap, ah=620;
  const a = makeActor(o.id,'bars',aw,ah,o.place||'main',t); a.cells=[]; a.order=vals.map((_,i)=>i); a.bw=bw; a.gap=gap;
  vals.forEach((v,i)=>{ const h=Math.max(30, v/mx*520); const c=$('div','',a.art);
    css(c,{position:'absolute',left:i*(bw+gap)+'px',bottom:'60px',width:bw+'px',height:h+'px',borderRadius:'14px 14px 6px 6px',background:`linear-gradient(180deg, ${hexA(C.acc2,.9)}, ${hexA(C.acc2,.35)})`});
    const l=$('div','mono',c); css(l,{position:'absolute',left:0,right:0,bottom:'-50px',textAlign:'center',fontSize:'26px',color:C.fg}); l.textContent=v;
    a.cells.push(c); tl.fromTo(c,{scaleY:0,transformOrigin:'50% 100%'},{scaleY:1,duration:.6,ease:'power3.out'},t+.1+i*.05); });
  return a;
};

/* table (database, hash table, cache ...) */
MK.table = (o, t) => {
  const cols=(o.cols||[]).slice(0,4), rows=(o.rows||[]).slice(0,8), rh=74, aw=780, ah=150+Math.max(rows.length+ (o.room||2), 3)*rh;
  const a = makeActor(o.id,'table',aw,ah,o.place||'main',t); a.rows=[]; a.cols=cols; a.rh=rh;
  const p=$('div','panel',a.art); css(p,{position:'absolute',inset:0}); a.panel=p;
  const hd=$('div','',p); css(hd,{position:'absolute',left:'32px',top:'26px',display:'flex',alignItems:'center',gap:'14px',color:C.acc2}); hd.innerHTML=icon(o.icon||'db',38,C.acc2,2)+`<span class="lab" style="color:${C.acc2};font-size:24px">${esc(o.title||'table')}</span>`;
  a.colW = cols.map((_,i)=> i===0 ? 0.3 : 0.7/(Math.max(1,cols.length-1)));
  const ch=$('div','mono',p); css(ch,{position:'absolute',left:'32px',right:'32px',top:'84px',display:'flex',fontSize:'24px',color:C.mute});
  cols.forEach((c,i)=>{ const s=$('div','',ch); css(s,{width:a.colW[i]*100+'%'}); s.textContent=c; });
  a.addRow = (vals, tt, tn) => { const k=a.rows.length; const r=$('div','mono',p);
    css(r,{position:'absolute',left:'20px',right:'20px',top:128+k*rh+'px',height:rh-10+'px',display:'flex',alignItems:'center',padding:'0 12px',borderRadius:'12px',fontSize:'36px',color:C.fg,background:'rgba(255,255,255,.03)'});
    const cells = cols.map((_,i)=>{ const s=$('div','',r); css(s,{width:a.colW[i]*100+'%',whiteSpace:'nowrap',overflow:'hidden',textOverflow:'ellipsis',paddingRight:'10px',color:i===0?C.fg:C.acc}); s.textContent=vals[i]??''; return s; });
    a.rows.push({el:r,cells}); tl.fromTo(r,{opacity:0,x:-30},{opacity:1,x:0,duration:.45,ease:'power3.out'},tt);
    if (tn) tl.fromTo(r,{background:hexA(tone(tn),.25)},{background:'rgba(255,255,255,.03)',duration:1.4},tt+.3); };
  rows.forEach((r,i)=> a.addRow(r, t+.3+i*.12));
  return a;
};

/* code panel */
const KW = /\b(int|long|float|double|char|bool|void|auto|const|return|if|else|for|while|do|break|continue|def|class|struct|new|delete|nullptr|NULL|None|True|False|true|false|import|from|in|not|and|or|function|let|var|public|private|static|template|typename|using|namespace|std|self|lambda|yield|async|await|func|package|go|fn|mut|match)\b/g;
function hiLine(s){ let h=esc(s);
  h=h.replace(/(\/\/.*$|#(?!include).*$)/,'\u0001$1\u0002');
  const parts=h.split(/(\u0001[^\u0002]*\u0002)/);
  return parts.map(p=> p.startsWith('\u0001') ? `<span style="color:${C.mute};font-style:italic">${p.slice(1,-1)}</span>` :
    p.replace(/(&quot;|")(.*?)(\1)/g,`<span style="color:${C.good}">$1$2$3</span>`).replace(KW,`<span style="color:${C.violet}">$1</span>`)
     .replace(/\b(\d+)\b/g,`<span style="color:${C.acc}">$1</span>`).replace(/\b([A-Za-z_]\w*)(?=\()/g,`<span style="color:${C.acc2}">$1</span>`)).join(''); }
MK.code = (o, t) => {
  const lines=(o.lines||o.code||[]).slice(0,14), lh=60, longest=Math.max(18,...lines.map(l=>l.length));
  const aw=Math.min(1300, 130+longest*19.2+250), ah=100+lines.length*lh+30;
  const a = makeActor(o.id,'code',aw,ah,o.place||'main',t); a.rows=[]; a.lh=lh;
  const p=$('div','panel',a.art); css(p,{position:'absolute',inset:0,background:'#0E1015'});
  const tb=$('div','',p); css(tb,{height:'62px',display:'flex',alignItems:'center',gap:'10px',padding:'0 24px',borderBottom:'1px solid rgba(255,255,255,.07)',font:'500 20px Geist',color:C.mute});
  tb.innerHTML=`<i style="width:13px;height:13px;border-radius:50%;background:#F06A6A"></i><i style="width:13px;height:13px;border-radius:50%;background:#F2B84B"></i><i style="width:13px;height:13px;border-radius:50%;background:#62D48F"></i><span style="margin-left:14px">${esc(o.file||({cpp:'main.cpp',c:'main.c',python:'main.py',py:'main.py',js:'index.js',java:'Main.java',go:'main.go',rust:'main.rs',sql:'query.sql'}[o.lang]||'code'))}</span>`;
  const body=$('div','mono',p); css(body,{position:'absolute',left:0,right:0,top:'82px',fontSize:'32px',lineHeight:lh+'px'});
  a.bar=$('div','',body); css(a.bar,{position:'absolute',left:0,right:0,height:lh+'px',top:0,background:hexA(C.acc,.12),borderLeft:`4px solid ${C.acc}`,opacity:0});
  lines.forEach((ln,i)=>{ const r=$('div','',body); css(r,{display:'flex',alignItems:'center',padding:'0 26px',whiteSpace:'pre',position:'relative',height:lh+'px'});
    r.innerHTML=`<span style="width:50px;color:${C.dim};flex:none">${i+1}</span><span>${hiLine(ln)}</span>`; a.rows.push(r);
    tl.fromTo(r,{opacity:0,x:-12},{opacity:1,x:0,duration:.25},t+.25+i*.05); });
  a.notes=[]; return a;
};

/* formula / one-liner at the top (e.g. depth = max(left, right) + 1) */
MK.formula = (o, t) => {
  const a = makeActor(o.id,'formula',940,200,o.place||'upper',t);
  a.setText = (text, note, tt) => {
    const old = a.cur; if (old) tl.to(old,{opacity:0,y:-20,duration:.3},tt);
    const g=$('div','',a.art); css(g,{position:'absolute',inset:0,display:'flex',flexDirection:'column',justifyContent:'center',alignItems:o.align==='center'?'center':'flex-start'});
    const f=$('div','mono',g); css(f,{fontSize:(String(text).length>26?44:56)+'px',fontWeight:500,whiteSpace:'nowrap',color:C.fg}); f.innerHTML=hiLine(text);
    if (note){ const n=$('div','serif',g); css(n,{fontStyle:'italic',fontSize:'40px',color:C.mute,marginTop:'10px'}); n.textContent=note; }
    tl.fromTo(g,{opacity:0,y:24},{opacity:1,y:0,duration:.5,ease:'power3.out'},tt+.05); a.cur=g; };
  a.setText(o.text||'', o.note, t); return a;
};

/* big counter: 17 flips, O(n), 3 comparisons */
MK.counter = (o, t) => {
  const a = makeActor(o.id,'counter',560,330,o.place||'upper',t); a.val = o.value;
  const v=$('div','serif',a.art); css(v,{position:'absolute',left:0,right:0,top:'10px',textAlign:'center',fontSize:'190px',lineHeight:1,color:tone(o.tone||'focus')});
  const l=$('div','lab',a.art); css(l,{position:'absolute',left:0,right:0,top:'230px',textAlign:'center',color:C.mute,fontSize:'24px'}); l.textContent=o.label||'';
  a.v=v; a.l=l; v.textContent=o.value; return a;
};

/* graph with positioned nodes (x,y in 0..100) */
MK.graph = (o, t) => {
  const aw=900, ah=Math.round(900*(o.aspect||0.85)), r=46;
  const a = makeActor(o.id,'graph',aw,ah,o.place||'main',t); a.n={}; a.e={}; a.pos={};
  const svg=svgBox(a.art,aw,ah); a.svg=svg;
  (o.nodes||[]).forEach(n=>{ a.pos[n.id]={x:r+ (aw-2*r)*n.x/100, y:r+(ah-2*r)*n.y/100}; });
  (o.edges||[]).forEach((e,i)=>{ const [u,v,w]=e; const P=a.pos[u], Q=a.pos[v]; if(!P||!Q) return;
    const ln=sv('line',svg,{x1:P.x,y1:P.y,x2:Q.x,y2:Q.y,stroke:C.line,'stroke-width':3.5});
    const L=Math.hypot(Q.x-P.x,Q.y-P.y); css(ln,{strokeDasharray:L,strokeDashoffset:L}); tl.to(ln,{strokeDashoffset:0,duration:.5},t+.3+i*.06);
    if (o.directed){ const ang=Math.atan2(Q.y-P.y,Q.x-P.x), ex=Q.x-Math.cos(ang)*(r+6), ey=Q.y-Math.sin(ang)*(r+6);
      const hd=sv('path',svg,{d:`M ${ex} ${ey} l ${-18*Math.cos(ang-0.45)} ${-18*Math.sin(ang-0.45)} M ${ex} ${ey} l ${-18*Math.cos(ang+0.45)} ${-18*Math.sin(ang+0.45)}`,stroke:C.line,'stroke-width':3.5,fill:'none'});
      tl.fromTo(hd,{opacity:0},{opacity:1,duration:.3},t+.6+i*.06); a.e[u+'>'+v+'h']=hd; }
    a.e[u+'>'+v]=ln; if(!o.directed) a.e[v+'>'+u]=ln;
    if (w!=null){ const mx=(P.x+Q.x)/2, my=(P.y+Q.y)/2; const lb=$('div','mono',a.art); css(lb,{position:'absolute',left:mx-26+'px',top:my-20+'px',width:'52px',textAlign:'center',fontSize:'24px',color:C.mute,background:C.bg,borderRadius:'8px'}); lb.textContent=w;
      tl.fromTo(lb,{opacity:0},{opacity:1,duration:.3},t+.7+i*.06); } });
  (o.nodes||[]).forEach((n,i)=>{ const p=a.pos[n.id], el=$('div','',a.art);
    css(el,{position:'absolute',left:p.x-r+'px',top:p.y-r+'px',width:2*r+'px',height:2*r+'px',borderRadius:'50%',background:C.card,border:`3px solid ${C.line}`,display:'flex',alignItems:'center',justifyContent:'center',font:`600 ${String(n.label??n.id).length>3?22:32}px Geist`,color:C.fg});
    el.textContent = n.label ?? n.id; a.n[n.id]=el; tl.fromTo(el,{scale:0},{scale:1,duration:.45,ease:'back.out(2)'},t+.1+i*.05); });
  return a;
};

/* flow of boxes with connectors; packets can travel along it */
MK.flow = (o, t) => {
  const items=(o.nodes||o.items||[]).slice(0,5).map(x=> typeof x==='string'?{label:x}:x), n=items.length;
  const horiz = o.dir==='right', bw=horiz? Math.min(250, 900/n-40): 560, bh=horiz?170:110, gap=horiz?60:56;
  const aw = horiz? n*bw+(n-1)*gap : bw, ah = horiz? bh+60 : n*bh+(n-1)*gap;
  const a = makeActor(o.id,'flow',aw,ah,o.place||'main',t); a.box=[]; a.centers=[];
  const svg=svgBox(a.art,aw,ah);
  items.forEach((it,i)=>{ const x=horiz? i*(bw+gap):0, y=horiz?0:i*(bh+gap); a.centers.push({x:x+bw/2,y:y+bh/2});
    const b=$('div','panel',a.art); css(b,{position:'absolute',left:x+'px',top:y+'px',width:bw+'px',height:bh+'px',borderRadius:'22px',display:'flex',flexDirection:horiz?'column':'row',alignItems:'center',justifyContent:'center',gap:'16px',font:`600 ${horiz?28:34}px Geist`,color:C.fg,textAlign:'center',padding:'0 14px'});
    b.innerHTML=(it.icon?icon(it.icon,horiz?52:44,C.acc2,1.8):'')+`<span>${esc(it.label)}</span>`+(it.sub?`<span class="mono" style="font-size:20px;color:${C.mute};font-weight:400">${esc(it.sub)}</span>`:'');
    a.box.push(b); tl.fromTo(b,{opacity:0,scale:.85},{opacity:1,scale:1,duration:.45,ease:'back.out(1.7)'},t+.15+i*.16);
    if (i>0){ const P=a.centers[i-1]; const x1=horiz?P.x+bw/2:P.x, y1=horiz?P.y:P.y+bh/2, x2=horiz?x:P.x, y2=horiz?P.y:y;
      const ln=sv('path',svg,{d:`M ${x1} ${y1} L ${x2} ${y2}`,stroke:C.line,'stroke-width':3,fill:'none','stroke-dasharray':'8 9'}); tl.fromTo(ln,{opacity:0},{opacity:1,duration:.3},t+.1+i*.16); } });
  return a;
};

/* stack frames vs heap blocks */
MK.memory = (o, t) => {
  const aw=940, ah=760; const a=makeActor(o.id,'memory',aw,ah,o.place||'main',t); a.vars={}; a.blocks={};
  const mk=(x,title)=>{ const l=$('div','lab',a.art); css(l,{position:'absolute',left:x+'px',top:'0',color:C.mute}); l.textContent=title; };
  mk(0,'stack'); mk(520,'heap');
  const svg=svgBox(a.art,aw,ah); a.svg=svg;
  a.addVar=(v,tt)=>{ const k=Object.keys(a.vars).length, y=60+k*150; const e=$('div','panel',a.art);
    css(e,{position:'absolute',left:0,top:y+'px',width:'380px',height:'120px',borderRadius:'20px',padding:'18px 26px',font:"500 30px 'Geist Mono'"});
    e.innerHTML=`<div style="color:${C.acc2}">${esc(v.name)}</div><div class="val" style="color:${C.fg};margin-top:8px">${esc(v.value??'')}</div>`;
    a.vars[v.name]={el:e,y}; tl.fromTo(e,{opacity:0,x:-30},{opacity:1,x:0,duration:.45},tt); };
  a.addBlock=(b,tt)=>{ const k=Object.keys(a.blocks).length, y=60+k*200; const e=$('div','panel',a.art);
    css(e,{position:'absolute',left:'520px',top:y+'px',width:'420px',height:'160px',borderRadius:'20px',padding:'18px 26px',font:"500 28px 'Geist Mono'"});
    e.innerHTML=`<div style="color:${C.mute};font-size:20px">${esc(b.label||b.id)}</div><div style="color:${C.fg};margin-top:12px">${esc(b.value??'')}</div><div class="tag" style="position:absolute;right:18px;top:16px;font:700 18px Geist;padding:4px 12px;border-radius:8px;background:${C.bad};color:#fff;opacity:0">FREED</div>`;
    a.blocks[b.id]={el:e,y}; tl.fromTo(e,{opacity:0,x:30},{opacity:1,x:0,duration:.45},tt); };
  (o.stack||[]).forEach((v,i)=>a.addVar(v,t+.2+i*.15)); (o.heap||[]).forEach((b,i)=>a.addBlock(b,t+.3+i*.15));
  return a;
};

/* grid / matrix / DP table */
MK.grid = (o, t) => {
  const rows=Math.min(8,o.rows||(o.values||[]).length||3), cols=Math.min(9,o.cols||((o.values||[[]])[0]||[]).length||3), hasH=!!(o.colh||o.rowh);
  const cs=Math.min(110, 860/(cols+(o.rowh?1:0))), aw=(cols+(o.rowh?1:0))*cs, ah=(rows+(o.colh?1:0))*cs;
  const a=makeActor(o.id,'grid',aw,ah,o.place||'main',t); a.c=[];
  const ox=o.rowh?cs:0, oy=o.colh?cs:0;
  (o.colh||[]).slice(0,cols).forEach((h,j)=>{ const e=$('div','mono',a.art); css(e,{position:'absolute',left:ox+j*cs+'px',top:0,width:cs+'px',height:cs+'px',display:'flex',alignItems:'center',justifyContent:'center',fontSize:'24px',color:C.mute}); e.textContent=h; });
  (o.rowh||[]).slice(0,rows).forEach((h,i)=>{ const e=$('div','mono',a.art); css(e,{position:'absolute',left:0,top:oy+i*cs+'px',width:cs+'px',height:cs+'px',display:'flex',alignItems:'center',justifyContent:'center',fontSize:'24px',color:C.mute}); e.textContent=h; });
  for(let i=0;i<rows;i++){ a.c[i]=[]; for(let j=0;j<cols;j++){ const e=$('div','mono',a.art);
    css(e,{position:'absolute',left:ox+j*cs+4+'px',top:oy+i*cs+4+'px',width:cs-8+'px',height:cs-8+'px',borderRadius:'12px',background:C.card,border:`1.5px solid ${C.cardb}`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:Math.min(34,cs*.36)+'px',color:C.fg});
    const v=((o.values||[])[i]||[])[j]; e.textContent=v??''; a.c[i][j]=e; tl.fromTo(e,{opacity:0,scale:.7},{opacity:1,scale:1,duration:.3},t+.1+(i+j)*.03); } }
  return a;
};

/* stack / queue */
MK.stack = (o, t) => {
  const q=o.kind==='queue', aw=q?900:420, ah=q?220:760; const a=makeActor(o.id,'stack',aw,ah,o.place||'main',t); a.items=[]; a.q=q;
  const svg=svgBox(a.art,aw,ah);
  if(q) sv('path',svg,{d:`M 0 20 L ${aw} 20 M 0 200 L ${aw} 200`,stroke:C.line,'stroke-width':3}); else sv('path',svg,{d:`M 20 40 L 20 ${ah-10} L ${aw-20} ${ah-10} L ${aw-20} 40`,stroke:C.line,'stroke-width':3,fill:'none'});
  const l=$('div','lab',a.art); css(l,{position:'absolute',left:q?0:'20px',top:q?'-40px':'0',color:C.mute}); l.textContent=o.label||(q?'queue · front →':'stack · top');
  a.push=(v,tt)=>{ const k=a.items.length, e=$('div','mono',a.art);
    css(e,q?{position:'absolute',left:aw-150-k*150+'px',top:'40px',width:'136px',height:'140px'}:{position:'absolute',left:'40px',top:ah-10-110*(k+1)+'px',width:aw-80+'px',height:'98px'});
    css(e,{borderRadius:'16px',background:C.card,border:`2px solid ${hexA(C.acc2,.6)}`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:'32px',color:C.fg});
    e.textContent=v; a.items.push(e); tl.fromTo(e,q?{opacity:0,x:-120}:{opacity:0,y:-160},{opacity:1,x:0,y:0,duration:.5,ease:'power3.out'},tt); cue(tt,'tick'); };
  a.pop=(tt)=>{ const e=q? a.items.shift() : a.items.pop(); if(!e) return; tl.to(e,q?{x:180,opacity:0,duration:.45,ease:'power2.in'}:{y:-200,opacity:0,duration:.45,ease:'power2.in'},tt);
    if(q) a.items.forEach(x=> tl.to(x,{x:'+=150',duration:.4,ease:'power2.out'},tt+.2)); };
  (o.items||[]).forEach((v,i)=>a.push(v,t+.2+i*.12)); return a;
};

/* terminal */
MK.term = (o, t) => {
  const aw=960, ah=110+Math.max(4,(o.rows||6))*48; const a=makeActor(o.id,'term',aw,ah,o.place||'main',t); a.k=0;
  const p=$('div','panel',a.art); css(p,{position:'absolute',inset:0,background:'#0A0B0E'});
  const tb=$('div','',p); css(tb,{height:'56px',display:'flex',alignItems:'center',gap:'10px',padding:'0 22px',borderBottom:'1px solid rgba(255,255,255,.07)',font:'500 20px Geist',color:C.mute});
  tb.innerHTML=`<i style="width:13px;height:13px;border-radius:50%;background:#F06A6A"></i><i style="width:13px;height:13px;border-radius:50%;background:#F2B84B"></i><i style="width:13px;height:13px;border-radius:50%;background:#62D48F"></i><span style="margin-left:14px">terminal</span>`;
  a.add=(text, tn, tt)=>{ const e=$('div','mono',p); css(e,{position:'absolute',left:'28px',right:'28px',top:76+a.k*48+'px',fontSize:'26px',whiteSpace:'pre',overflow:'hidden',color:tn?tone(tn):C.fg});
    const isCmd=String(text).startsWith('$'); a.k++; typeText(e, text, tt, isCmd?32:120); if (tn) tl.fromTo(e,{opacity:.4},{opacity:1,duration:.3},tt); };
  (o.lines||[]).forEach((l,i)=> a.add(l, null, t+.3+i*.5)); return a;
};

/* labelled card: HASH FUNCTION / SHA-256 */
MK.card = (o, t) => {
  const aw=o.wide?900:560, ah=o.sub?260:220; const a=makeActor(o.id,'card',aw,ah,o.place||'main',t);
  const p=$('div','panel',a.art); css(p,{position:'absolute',inset:0,display:'flex',flexDirection:'column',justifyContent:'center',alignItems:'center',gap:'14px'}); a.p=p;
  const h=$('div','',p); css(h,{display:'flex',alignItems:'center',gap:'12px'}); h.innerHTML=(o.icon?icon(o.icon,32,C.acc,2):'')+`<span class="lab" style="color:${C.acc}">${esc(o.title||'')}</span>`;
  const v=$('div','mono',p); css(v,{fontSize:'52px',fontWeight:500,color:C.fg}); v.textContent=o.text||''; a.v=v;
  if (o.sub){ const s=$('div','serif',p); css(s,{fontStyle:'italic',fontSize:'34px',color:C.mute}); s.textContent=o.sub; }
  return a;
};

/* a row of icons with labels (people, devices, servers) */
MK.icons = (o, t) => {
  const items=(o.items||[]).slice(0,5), n=items.length, cw=Math.min(240, 940/n), aw=n*cw, ah=260;
  const a=makeActor(o.id,'icons',aw,ah,o.place||'main',t); a.items=[];
  items.forEach((it,i)=>{ const e=$('div','',a.art); css(e,{position:'absolute',left:i*cw+'px',top:0,width:cw+'px',display:'flex',flexDirection:'column',alignItems:'center',gap:'16px'});
    const col=tone(it.tone||['info','focus','new','good','info'][i%5]);
    e.innerHTML=`<div style="width:150px;height:150px;border-radius:40px;display:flex;align-items:center;justify-content:center;background:${hexA(col,.1)};border:2px solid ${hexA(col,.45)}">${icon(it.icon||'user',84,col,1.6)}</div><div style="font:600 30px Geist;color:${C.fg}">${esc(it.label||'')}</div>`+(it.sub?`<div class="mono" style="font-size:22px;color:${C.mute}">${esc(it.sub)}</div>`:'');
    a.items.push(e); tl.fromTo(e,{opacity:0,y:40},{opacity:1,y:0,duration:.5,ease:'back.out(1.6)'},t+.1+i*.12); });
  return a;
};

/* scatter plot (x,y in 0..10), classes 0/1/2 */
MK.plot = (o, t) => {
  const aw=900, ah=760, X0=80, Y0=680, Wd=780, Hd=620; const a=makeActor(o.id,'plot',aw,ah,o.place||'main',t);
  const svg=svgBox(a.art,aw,ah); a.svg=svg; a.map=(x,y)=>({x:X0+x/10*Wd, y:Y0-y/10*Hd});
  const ax=sv('path',svg,{d:`M ${X0} ${Y0-Hd} L ${X0} ${Y0} L ${X0+Wd} ${Y0}`,stroke:C.line,'stroke-width':3,fill:'none'}); tl.fromTo(ax,{opacity:0},{opacity:1,duration:.4},t);
  if (o.xlabel){ const l=$('div','lab',a.art); css(l,{position:'absolute',right:'40px',top:Y0+20+'px',color:C.mute}); l.textContent=o.xlabel; }
  if (o.ylabel){ const l=$('div','lab',a.art); css(l,{position:'absolute',left:X0+10+'px',top:'20px',color:C.mute}); l.textContent=o.ylabel; }
  const cls=[C.acc2,C.bad,C.acc,C.violet]; a.dots=[];
  a.add=(pts,tt)=> pts.forEach((p,i)=>{ const q=a.map(p[0],p[1]); const c=sv('circle',svg,{cx:q.x,cy:q.y,r:13,fill:cls[(p[2]||0)%4]}); a.dots.push(c);
    tl.fromTo(c,{attr:{r:0}},{attr:{r:13},duration:.35,ease:'back.out(2)'},tt+i*.035); });
  a.add(o.points||[], t+.3); return a;
};

/* =================================================================== operations */
const OP = {};
const need = (o, ...types) => { const a=A[o.id]; if(!a) return null; return (!types.length || types.includes(a.type)) ? a : null; };
const at = (o) => [].concat(o.at ?? o.i ?? o.node ?? []).map(Number);

OP.clear = (o,t)=>{ const ids = o.id==='all'||!o.id ? Object.keys(A) : [].concat(o.id); ids.forEach(id=>remove(id,t,true)); relayout(t+.1); };
OP.move  = (o,t)=>{ const a=A[o.id]; if(!a) return; const p=o.place||o.to||'main'; if (RANK[p]!==undefined && a.auto){ a.place=p; relayout(t); } else { a.auto=false; layout(a,p,t,true); } };
OP.focus = (o,t)=>{ const keep=new Set([].concat(o.id)); Object.values(A).forEach(a=> tl.to(a.slot,{opacity:keep.has(a.id)?1:.22,duration:.5},t)); };
OP.unfocus = (o,t)=>{ Object.values(A).forEach(a=> tl.to(a.slot,{opacity:1,duration:.5},t)); };
OP.stamp = (o,t)=>{ const a=A[o.id]; if(!a) return; const ok=(o.kind||'check')==='check', col=ok?C.good:C.bad; const e=$('div','',a.art);
  css(e,{position:'absolute',right:'-30px',top:'-40px',width:'110px',height:'110px',borderRadius:'50%',background:col,display:'flex',alignItems:'center',justifyContent:'center',boxShadow:`0 0 0 10px ${hexA(col,.18)}`,zIndex:5});
  e.innerHTML=icon(ok?'check':'x',64,'#0C0E12',3.2); tl.fromTo(e,{scale:0,rotation:-30},{scale:1,rotation:0,duration:.5,ease:'back.out(2.4)'},t); cue(t, ok?'pop':'tick'); };
OP.note = (o,t)=>{ /* serif italic annotation under (or above) an actor */
  const a=A[o.id]; const e=$('div','serif',world); let x=W/2, y;
  if (a){ const top=screenPt(a,a.aw/2,0), bot=screenPt(a,a.aw/2,a.ah); y = o.side==='above' ? top.y-80 : bot.y+26; }
  else y = (PL[o.place]||PL.lower).y + 40;
  css(e,{position:'absolute',left:'60px',right:'60px',top:Math.max(SAFE.top, Math.min(SAFE.bottom-60,y))+'px',textAlign:'center',fontStyle:'italic',fontSize:(o.size||44)+'px',color:o.tone?tone(o.tone):C.mute});
  e.textContent=o.text||''; tl.fromTo(e,{opacity:0,y:14},{opacity:1,y:0,duration:.5},t);
  const until = o.until ?? (t+ (o.hold||4)); tl.to(e,{opacity:0,duration:.4},until); };

/* tree */
OP.visit = (o,t)=>{ const a=need(o,'tree','graph'); if(!a) return; const col=tone(o.tone);
  if (a.type==='tree') at(o).forEach((i,k)=>{ const el=a.nodes[i]; if(!el) return; const tt=t+k*(o.step||.5);
    tl.to(el,{borderColor:col,boxShadow:`0 0 0 8px ${hexA(col,.2)}, 0 0 40px ${hexA(col,.45)}`,duration:.35},tt); pulse(el,tt); cue(tt,'tick');
    const e=a.edges[i]; if(e && o.edges!==false) tl.to(e,{attr:{stroke:col,'stroke-width':5},duration:.35},tt); });
  else [].concat(o.node).forEach((id,k)=>{ const el=a.n[id]; if(!el) return; const tt=t+k*(o.step||.5);
    tl.to(el,{borderColor:col,background:hexA(col,.18),boxShadow:`0 0 36px ${hexA(col,.5)}`,duration:.35},tt); pulse(el,tt); cue(tt,'tick'); }); };
OP.reset = (o,t)=>{ const a=need(o); if(!a) return;
  if (a.type==='tree') a.nodes.forEach((el,i)=>{ if(!el) return; tl.to(el,{borderColor:C.line,boxShadow:'0 14px 30px -12px rgba(0,0,0,.8)',duration:.3},t); if(a.edges[i]) tl.to(a.edges[i],{attr:{stroke:C.line,'stroke-width':3},duration:.3},t); });
  if (a.type==='graph') Object.values(a.n).forEach(el=> tl.to(el,{borderColor:C.line,background:C.card,boxShadow:'none',duration:.3},t));
  if (a.type==='array'||a.type==='bars') a.cells.forEach(el=> tl.to(el,{borderColor:C.cardb,opacity:1,boxShadow:'none',duration:.3},t)); };
OP.badge = (o,t)=>{ const a=need(o,'tree','graph'); if(!a) return; const col=tone(o.tone||'info');
  const items = o.values ? Object.entries(o.values) : [[o.node??o.at, o.value]];
  items.forEach(([nk,val],k)=>{ const tt=t+k*(o.step||.35); let x,y;
    if (a.type==='tree'){ const p=a.pos[+nk]; if(!p) return; x=p.x+a.r*.72; y=p.y-a.r*1.25; } else { const p=a.pos[nk]; if(!p) return; x=p.x+34; y=p.y-80; }
    const key='b'+nk; a[key] && tl.to(a[key],{opacity:0,duration:.2},tt);
    const e=$('div','mono',a.art); css(e,{position:'absolute',left:x+'px',top:y+'px',minWidth:'46px',height:'46px',padding:'0 10px',borderRadius:'12px',background:col,color:'#0C0E12',font:"700 26px 'Geist Mono'",display:'flex',alignItems:'center',justifyContent:'center',zIndex:4});
    e.textContent=val; a[key]=e; tl.fromTo(e,{scale:0,opacity:0},{scale:1,opacity:1,duration:.4,ease:'back.out(2.5)'},tt); cue(tt,'tick'); }); };
OP.ghost = (o,t)=>{ const a=need(o,'tree'); if(!a) return; /* dashed empty children under leaves: "null" or "0" */
  const list = o.nodes ? o.nodes.map(Number) : a.nodes.map((e,i)=>e?i:-1).filter(i=>i>=0);
  list.forEach((i,k)=>{ [2*i+1,2*i+2].forEach((c,s)=>{ if (a.nodes[c]) return; const p=a.pos[i], cx=p.x+(s?1:-1)*Math.max(52, 260/Math.pow(2,Math.floor(Math.log2(i+1)))), cy=p.y+120;
      const ln=sv('line',a.svg,{x1:p.x,y1:p.y+a.r,x2:cx,y2:cy-30,stroke:C.dim,'stroke-width':2.5,'stroke-dasharray':'6 7'});
      const e=$('div','mono',a.art); css(e,{position:'absolute',left:cx-30+'px',top:cy-30+'px',width:'60px',height:'60px',borderRadius:'50%',border:`2px dashed ${C.dim}`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:'26px',color:C.mute});
      e.textContent=o.label??'0'; const tt=t+k*.08; tl.fromTo([ln,e],{opacity:0},{opacity:1,duration:.35},tt); }); }); };

/* array / bars / grid / table / memory */
OP.mark = (o,t)=>{ const a=A[o.id]; if(!a) return; const col=tone(o.tone);
  if (a.type==='array'||a.type==='bars') at(o).forEach((i,k)=>{ const el=a.cells[i]; if(!el) return; const tt=t+k*(o.step||0);
    if (a.type==='bars') tl.to(el,{background:`linear-gradient(180deg, ${hexA(col,.95)}, ${hexA(col,.35)})`,duration:.3},tt);
    else tl.to(el,{borderColor:col,boxShadow:`0 0 0 6px ${hexA(col,.18)}, 0 0 30px ${hexA(col,.35)}`,color:o.tone==='dim'?C.dim:C.fg,duration:.3},tt); pulse(el,tt); });
  else if (a.type==='grid') [].concat(o.cells||[[o.r,o.c]]).forEach(([r,c],k)=>{ const el=a.c[r]&&a.c[r][c]; if(!el) return; const tt=t+k*(o.step||.12);
    tl.to(el,{borderColor:col,background:hexA(col,.2),duration:.3},tt); pulse(el,tt); });
  else if (a.type==='table') at(o).forEach(i=>{ const r=a.rows[i]; if(r) tl.to(r.el,{background:hexA(col,.18),boxShadow:`inset 4px 0 0 ${col}`,duration:.35},t); });
  else if (a.type==='code') OP.line(o,t);
  else if (a.type==='icons') at(o).forEach(i=>{ const e=a.items[i]; if(e) pulse(e,t); });
  else if (a.type==='flow') at(o).forEach(i=>{ const b=a.box[i]; if(b){ tl.to(b,{borderColor:col,boxShadow:`0 0 40px ${hexA(col,.35)}`,duration:.3},t); pulse(b,t);} });
  cue(t,'tick'); };
OP.dim = (o,t)=> OP.mark({...o,tone:'dim'},t);
OP.set = (o,t)=>{ const a=A[o.id]; if(!a) return;
  const flash=(el,v,tn)=>{ tl.to(el,{opacity:0,y:-10,duration:.15},t); tl.call(()=>{},null,t+.15);
    tl.set(el,{textContent:String(v)},t+.16); /* textContent via set works on seek */ tl.fromTo(el,{opacity:0,y:12},{opacity:1,y:0,duration:.25,immediateRender:false},t+.17);
    if (tn) tl.to(el,{color:tone(tn),duration:.2},t+.17); cue(t,'tick'); };
  if (a.type==='array'){ const el=a.cells[+o.at]; if(el) flash(el,o.value,o.tone); }
  else if (a.type==='grid'){ const el=a.c[o.r]&&a.c[o.r][o.c]; if(el){ flash(el,o.value); if(o.tone){ const col=tone(o.tone); tl.to(el,{borderColor:col,background:hexA(col,.16),duration:.3},t);} } }
  else if (a.type==='table'){ const r=a.rows[+o.row]; if(r&&r.cells[+o.col]) flash(r.cells[+o.col],o.value,o.tone); }
  else if (a.type==='counter'){ const from=parseFloat(a.val), to=parseFloat(o.value);
    if (o.strike){ const s=$('div','serif',a.art); css(s,{position:'absolute',right:'10px',top:'0',fontSize:'64px',color:C.mute,textDecoration:'line-through'}); s.textContent=a.val; tl.fromTo(s,{opacity:0},{opacity:.7,duration:.3},t); }
    if (!isNaN(from)&&!isNaN(to)&&String(+o.value)===String(o.value)){ const prox={v:from}; tl.to(prox,{v:to,duration:Math.min(1.4,.3+Math.abs(to-from)*.05),ease:'power2.out',onUpdate:()=>{a.v.textContent=Math.round(prox.v);}},t); }
    else flash(a.v,o.value);
    if (o.label!=null) tl.set(a.l,{textContent:o.label},t); if (o.tone) tl.to(a.v,{color:tone(o.tone),duration:.3},t); a.val=o.value; pulse(a.v,t); cue(t,'tick'); }
  else if (a.type==='card'){ flash(a.v,o.value??o.text,o.tone); }
  else if (a.type==='formula'){ a.setText(o.text??o.value, o.note, t); }
  else if (a.type==='memory'){ const v=a.vars[o.name]; if(v){ const el=v.el.querySelector('.val'); flash(el,o.value,o.tone);} }
};
OP.text = (o,t)=> OP.set(o,t);
OP.swap = (o,t)=>{ const a=A[o.id]; if(!a||!(a.type==='array'||a.type==='bars')) return; const i=+o.a, j=+o.b, ei=a.cells[i], ej=a.cells[j]; if(!ei||!ej) return;
  const step=(a.type==='array'?a.cw:a.bw)+a.gap, dx=(j-i)*step;
  tl.to(ei,{x:'+='+dx,y:a.type==='array'?-60:0,duration:.6,ease:'power3.inOut'},t); tl.to(ej,{x:'-='+dx,y:a.type==='array'?60:0,duration:.6,ease:'power3.inOut'},t);
  if(a.type==='array') tl.to([ei,ej],{y:0,duration:.3,ease:'power2.out'},t+.6);
  a.cells[i]=ej; a.cells[j]=ei; cue(t,'whoosh'); };
OP.ptr = (o,t)=>{ const a=need(o,'array'); if(!a) return; const name=o.name||'i', i=+o.at, x=i*(a.cw+a.gap)+a.cw/2, col=tone(o.tone||(Object.keys(a.ptrs).length%2?'info':'focus'));
  let p=a.ptrs[name];
  if(!p){ p=$('div','',a.art); css(p,{position:'absolute',top:'-6px',left:x-60+'px',width:'120px',display:'flex',flexDirection:'column',alignItems:'center',font:"700 34px 'Geist Mono'",color:col});
    p.innerHTML=`<span>${esc(name)}</span><svg width="24" height="22" viewBox="0 0 24 22"><path d="M12 22 2 6h20z" fill="${col}"/></svg>`; a.ptrs[name]=p;
    tl.fromTo(p,{opacity:0,y:-20},{opacity:1,y:0,duration:.4,ease:'back.out(2)'},t); }
  else tl.to(p,{left:x-60+'px',duration:.55,ease:'power3.inOut'},t);
  cue(t,'tick'); };
OP.range = (o,t)=>{ const a=need(o,'array'); if(!a) return; const s=+o.from, e=+o.to, x0=s*(a.cw+a.gap), x1=e*(a.cw+a.gap)+a.cw, col=tone(o.tone||'info');
  if(!a.rng){ a.rng=$('div','',a.art); css(a.rng,{position:'absolute',top:80+a.cw+50+'px',height:'16px',borderLeft:`3px solid ${col}`,borderRight:`3px solid ${col}`,borderBottom:`3px solid ${col}`,borderRadius:'0 0 8px 8px'});
    a.rl=$('div','mono',a.rng); css(a.rl,{position:'absolute',left:0,right:0,top:'22px',textAlign:'center',fontSize:'24px',color:col,whiteSpace:'nowrap'});
    tl.fromTo(a.rng,{opacity:0,left:x0+'px',width:(x1-x0)+'px'},{opacity:1,duration:.4},t); }
  else tl.to(a.rng,{left:x0+'px',width:(x1-x0)+'px',duration:.6,ease:'power3.inOut'},t);
  tl.set(a.rl,{textContent:o.label||''},t);
  a.cells.forEach((c,i)=> tl.to(c,{opacity:(i<s||i>e)?.28:1,duration:.4},t)); };
OP.add = (o,t)=>{ const a=A[o.id]; if(!a) return;
  if (a.type==='table') a.addRow(o.row||o.values||[], t, o.tone);
  else if (a.type==='stack') a.push(o.value, t);
  else if (a.type==='term') a.add(o.text||o.value||'', o.tone, t);
  else if (a.type==='plot') a.add(o.points||[], t);
  else if (a.type==='memory'){ if(o.var) a.addVar(o.var,t); if(o.block) a.addBlock(o.block,t); } };
OP.push = OP.add;
OP.pop = (o,t)=>{ const a=need(o,'stack'); if(a){ a.pop(t); cue(t,'whoosh'); } };
OP.line = (o,t)=>{ const a=need(o,'code'); if(!a) return; const ln=+(o.line??o.at); const r=a.rows[ln-1]; if(!r) return;
  tl.to(a.bar,{opacity:1,top:(ln-1)*a.lh,duration:.4,ease:'power3.inOut'},t);
  a.rows.forEach((x,j)=> tl.to(x,{opacity:j===ln-1?1:.35,duration:.3},t));
  a.notes.forEach(n=> tl.to(n,{opacity:0,duration:.2},t));
  if (o.note){ const n=$('span','',r); css(n,{marginLeft:'22px',flex:'none',font:'600 22px Geist',padding:'5px 14px',borderRadius:'10px',background:tone(o.tone||'focus'),color:'#0C0E12'}); n.textContent=o.note; a.notes.push(n);
    tl.fromTo(n,{opacity:0,x:-10},{opacity:1,x:0,duration:.35,ease:'back.out(2)'},t+.15); }
  cue(t,'tick'); };
OP.lines = (o,t)=>{ const a=need(o,'code'); if(!a) return; tl.to(a.bar,{opacity:0,duration:.3},t); a.rows.forEach(x=> tl.to(x,{opacity:1,duration:.3},t)); a.notes.forEach(n=> tl.to(n,{opacity:0,duration:.2},t)); };
OP.edge = (o,t)=>{ const a=need(o,'graph'); if(!a) return; const col=tone(o.tone); [].concat(o.edges||[[o.a,o.b]]).forEach(([u,v],k)=>{ const e=a.e[u+'>'+v]; if(e) tl.to(e,{attr:{stroke:col,'stroke-width':7},duration:.35},t+k*(o.step||.35)); }); cue(t,'tick'); };
OP.packet = (o,t)=>{ const a=need(o,'flow','graph'); if(!a) return;
  const P = a.type==='flow' ? a.centers[+o.from] : a.pos[o.from], Q = a.type==='flow' ? a.centers[+o.to] : a.pos[o.to]; if(!P||!Q) return;
  const col=tone(o.tone||'focus'), e=$('div','mono',a.art);
  css(e,{position:'absolute',left:P.x+'px',top:P.y+'px',transform:'translate(-50%,-50%)',padding:o.label?'8px 16px':'0',minWidth:'26px',height:o.label?'auto':'26px',borderRadius:'999px',background:col,color:'#0C0E12',font:"700 22px 'Geist Mono'",boxShadow:`0 0 30px ${hexA(col,.8)}`,zIndex:6,whiteSpace:'nowrap'});
  e.textContent=o.label||''; tl.fromTo(e,{opacity:0,scale:.4},{opacity:1,scale:1,duration:.25},t);
  tl.to(e,{left:Q.x+'px',top:Q.y+'px',duration:o.dur||1.1,ease:'power2.inOut'},t+.2); cue(t+.2,'whoosh');
  if (!o.stay) tl.to(e,{opacity:0,scale:.5,duration:.25},t+.25+(o.dur||1.1)); };
OP.link = (o,t)=>{ const a=need(o,'memory'); if(!a) return; const v=a.vars[o.from], b=a.blocks[o.to]; if(!v||!b) return; const col=tone(o.tone||'info');
  const p=sv('path',a.svg,{d:`M 380 ${v.y+60} C 450 ${v.y+60}, 450 ${b.y+80}, 520 ${b.y+80}`,stroke:col,'stroke-width':4,fill:'none'}); const L=260;
  css(p,{strokeDasharray:L,strokeDashoffset:L}); tl.to(p,{strokeDashoffset:0,duration:.6},t); a['l'+o.from]=p; };
OP.free = (o,t)=>{ const a=need(o,'memory'); if(!a) return; const b=a.blocks[o.target||o.block]; if(!b) return;
  tl.to(b.el,{borderColor:C.bad,background:hexA(C.bad,.12),duration:.4},t); tl.to(b.el.querySelector('.tag'),{opacity:1,duration:.3},t+.1);
  Object.keys(a).filter(k=>k.startsWith('l')&&a[k] instanceof SVGElement).forEach(k=> tl.to(a[k],{attr:{stroke:C.bad,'stroke-dasharray':'10 10'},duration:.3},t+.2)); cue(t,'tick'); };
OP.draw = (o,t)=>{ const a=need(o,'plot'); if(!a) return; const P=a.map(o.x1,o.y1), Q=a.map(o.x2,o.y2), col=tone(o.tone||'focus');
  const ln=sv('line',a.svg,{x1:P.x,y1:P.y,x2:Q.x,y2:Q.y,stroke:col,'stroke-width':5,'stroke-linecap':'round'}); const L=Math.hypot(Q.x-P.x,Q.y-P.y);
  css(ln,{strokeDasharray:L,strokeDashoffset:L}); tl.to(ln,{strokeDashoffset:0,duration:.8,ease:'power2.inOut'},t);
  if (a.line) tl.to(a.line,{opacity:0,duration:.4},t); a.line=ln; };
OP.circle = (o,t)=>{ const a=need(o,'plot'); if(!a) return; const P=a.map(o.x,o.y), r=(o.r||1.5)/10*780, col=tone(o.tone||'info');
  const c=sv('circle',a.svg,{cx:P.x,cy:P.y,r:r,fill:hexA(col,.08),stroke:col,'stroke-width':3,'stroke-dasharray':'10 8'}); tl.fromTo(c,{attr:{r:0}},{attr:{r:r},duration:.7,ease:'power3.out'},t); };

/* =================================================================== characters
   Flat, friendly people (our own design) who can talk, point, think, shrug, panic, celebrate and type.
   {"op":"character","id":"ch","people":[{"name":"Alex","look":"hoodie|shirt|cap|bun|glasses|hacker","color":"teal|gold|violet|red|green|blue","skin":0-3,"holds":"laptop|phone|coffee"}]} */
const SKIN = ['#F2CBA4','#DDA47C','#B07650','#7D5034'];
const CLOTH = {teal:'#3FB6AA', gold:'#E9A93B', violet:'#8E74E8', red:'#E2675F', green:'#4FBF7C', blue:'#5B8CFF', grey:'#5A6070', dark:'#262A33'};
const MOUTH = {smile:'M112 168 Q130 186 148 168', flat:'M115 173 L145 173', open:'M121 168 Q130 190 139 168 Z', frown:'M113 180 Q130 165 147 180',
  wavy:'M110 174 q7 -7 14 0 t14 0 t14 0', grin:'M108 164 Q130 196 152 164 Z'};
/* [left upper, left forearm, right upper, right forearm] in degrees */
const POSE = { idle:[8,0,-8,0], wave:[8,0,-150,0], point:[8,0,-95,0], think:[8,0,-55,200], happy:[150,0,-150,0], shrug:[35,100,-35,-100],
  shocked:[120,120,-120,-120], type:[-25,-55,25,55], hold:[8,0,-10,120], sad:[4,0,-4,0] };
const FACE = { idle:'smile', wave:'grin', point:'smile', think:'flat', happy:'grin', shrug:'wavy', shocked:'open', type:'flat', hold:'smile', sad:'frown', talk:'open' };
MK.character = (o, t) => {
  const ppl=(o.people||[{name:o.name||''}]).slice(0,3), n=ppl.length, cw=330, aw=n*cw, ah=700;
  const a=makeActor(o.id,'character',aw,ah,o.place||'main',t); a.p=[];
  ppl.forEach((pp,i)=>{
    const col=CLOTH[pp.color]||Object.values(CLOTH)[(i*2+1)%6], skin=SKIN[(pp.skin??(i*3+1))%4], look=pp.look||['hoodie','shirt','bun'][i%3];
    const wrap=$('div','',a.art); css(wrap,{position:'absolute',left:i*cw+'px',top:'150px',width:cw+'px',height:'550px'});
    const s=svgBox(wrap,330,550); const g=sv('g',s,{transform:'translate(35,30)'});
    sv('ellipse',g,{cx:130,cy:468,rx:78,ry:12,fill:'rgba(0,0,0,.45)'});
    const body=sv('g',g,{});
    const dark='#20242D', shade=hexA('#000000',.18);
    /* legs + shoes */
    sv('path',body,{d:'M112 330 L108 446 M148 330 L152 446',stroke:dark,'stroke-width':24,'stroke-linecap':'round'});
    sv('path',body,{d:'M92 452 h30 M140 452 h30',stroke:'#E8E6E1','stroke-width':16,'stroke-linecap':'round'});
    /* back arm (left) */
    const armL=sv('g',body,{}); sv('path',armL,{d:'M88 222 L81 272',stroke:col,'stroke-width':22,'stroke-linecap':'round'}); const foreL=sv('g',armL,{}); sv('path',foreL,{d:'M81 272 L74 318',stroke:col,'stroke-width':20,'stroke-linecap':'round'}); sv('path',armL,{d:'M88 222 L81 272',stroke:shade,'stroke-width':22,'stroke-linecap':'round'}); sv('circle',foreL,{cx:74,cy:322,r:12,fill:skin});
    /* torso */
    sv('path',body,{d:'M82 236 Q82 198 130 198 Q178 198 178 236 L182 338 Q130 350 78 338 Z',fill:col});
    if (look==='shirt') sv('path',body,{d:'M116 200 L130 222 L144 200',stroke:'#F4F1EA','stroke-width':6,fill:'none','stroke-linejoin':'round'});
    if (look==='hoodie'||look==='hacker') { sv('path',body,{d:'M120 214 L118 262 M140 214 L142 262',stroke:'rgba(255,255,255,.55)','stroke-width':4,'stroke-linecap':'round'}); sv('path',body,{d:'M104 286 h52 v26 h-52 z',fill:shade}); }
    /* prop */
    const prop=sv('g',body,{opacity:pp.holds?1:0});
    if (pp.holds==='laptop') { sv('path',prop,{d:'M70 262 L190 262 L182 316 L78 316 Z',fill:'#C9CDD6'}); sv('path',prop,{d:'M62 316 L198 316 L204 326 L56 326 Z',fill:'#9AA0AC'}); sv('circle',prop,{cx:130,cy:288,r:6,fill:'#7A808C'}); }
    /* front arm (right) */
    const armR=sv('g',body,{}); sv('path',armR,{d:'M172 222 L179 272',stroke:col,'stroke-width':22,'stroke-linecap':'round'}); const foreR=sv('g',armR,{}); sv('path',foreR,{d:'M179 272 L186 318',stroke:col,'stroke-width':20,'stroke-linecap':'round'});
    if (pp.holds==='phone') sv('rect',foreR,{x:172,y:300,width:30,height:50,rx:7,fill:'#2B3040',stroke:'#C9CDD6','stroke-width':3});
    if (pp.holds==='coffee') { sv('path',foreR,{d:'M171 306 h30 l-4 38 h-22 z',fill:'#F4F1EA'}); sv('path',foreR,{d:'M201 314 q12 0 12 10 t-12 10',stroke:'#F4F1EA','stroke-width':4,fill:'none'}); }
    sv('circle',foreR,{cx:186,cy:322,r:12,fill:skin});
    /* head */
    const head=sv('g',body,{});
    sv('rect',head,{x:118,y:182,width:24,height:24,fill:skin});
    if (look==='hacker') sv('path',head,{d:'M60 150 Q60 62 130 62 Q200 62 200 150 L194 214 Q130 236 66 214 Z',fill:CLOTH.dark});
    sv('circle',head,{cx:130,cy:140,r:58,fill:skin});
    const hair='#2A2420';
    if (look==='bun') { sv('circle',head,{cx:130,cy:72,r:24,fill:hair}); sv('path',head,{d:'M72 138 Q72 82 130 82 Q188 82 188 138 Q170 106 130 104 Q90 106 72 138 Z',fill:hair}); }
    else if (look==='cap') { sv('path',head,{d:'M74 124 Q76 78 130 78 Q184 78 186 124 Z',fill:col}); sv('path',head,{d:'M150 120 L214 124 Q200 136 150 132 Z',fill:col}); sv('path',head,{d:'M74 124 Q76 78 130 78 Q184 78 186 124 Z',fill:shade}); }
    else if (look==='hacker') { sv('path',head,{d:'M72 132 Q74 84 130 84 Q186 84 188 132 Q160 112 130 112 Q100 112 72 132 Z',fill:hair}); }
    else sv('path',head,{d:'M72 132 Q70 80 128 78 Q180 76 190 122 Q176 98 150 102 Q120 92 96 108 Q80 116 72 132 Z',fill:hair});
    sv('circle',head,{cx:73,cy:146,r:9,fill:skin}); sv('circle',head,{cx:187,cy:146,r:9,fill:skin});
    const eyes=sv('g',head,{}); sv('ellipse',eyes,{cx:111,cy:142,rx:6.5,ry:8,fill:'#1B1E25'}); sv('ellipse',eyes,{cx:149,cy:142,rx:6.5,ry:8,fill:'#1B1E25'});
    sv('circle',eyes,{cx:113,cy:139,r:2,fill:'#fff'}); sv('circle',eyes,{cx:151,cy:139,r:2,fill:'#fff'});
    if (look==='glasses') { sv('circle',head,{cx:111,cy:142,r:17,fill:'none',stroke:'#1B1E25','stroke-width':4}); sv('circle',head,{cx:149,cy:142,r:17,fill:'none',stroke:'#1B1E25','stroke-width':4}); sv('path',head,{d:'M128 142 h4',stroke:'#1B1E25','stroke-width':4}); }
    const brows=sv('path',head,{d:'M100 122 q11 -6 22 0 M138 122 q11 -6 22 0',stroke:'#1B1E25','stroke-width':4.5,fill:'none','stroke-linecap':'round'});
    sv('ellipse',head,{cx:100,cy:162,rx:9,ry:5,fill:'rgba(230,110,110,.28)'}); sv('ellipse',head,{cx:160,cy:162,rx:9,ry:5,fill:'rgba(230,110,110,.28)'});
    const mouths={}; Object.entries(MOUTH).forEach(([k,d])=>{ mouths[k]=sv('path',head,{d,stroke:'#1B1E25','stroke-width':4.5,fill:(k==='open'||k==='grin')?'#3A1E22':'none','stroke-linecap':'round','stroke-linejoin':'round',opacity:k==='smile'?1:0}); });
    /* name tag */
    if (pp.name){ const nt=$('div','',wrap); css(nt,{position:'absolute',left:0,right:0,top:'512px',textAlign:'center',font:'600 30px Geist',color:C.fg}); nt.textContent=pp.name; }
    /* bubble */
    const bub=$('div','',a.art); css(bub,{position:'absolute',left:i*cw+cw/2+'px',top:'4px',transform:'translateX(-50%)',width:'max-content',maxWidth:(n>1?cw+60:560)+'px',padding:'18px 26px',borderRadius:'26px',
      background:'#EDEAE3',color:'#14161B',font:'600 32px Geist',lineHeight:1.2,textAlign:'center',opacity:0,zIndex:5,boxShadow:'0 20px 40px -16px rgba(0,0,0,.7)'});
    const tail=$('div','',bub); css(tail,{position:'absolute',left:'50%',bottom:'-14px',width:'28px',height:'28px',background:'#EDEAE3',transform:'translateX(-50%) rotate(45deg)',borderRadius:'4px',zIndex:-1});
    const txt=$('span','',bub);
    const P={wrap,armL,armR,foreL,foreR,head,eyes,brows,mouths,body,bub,txt,face:'smile',prop};
    a.p.push(P);
    /* enter, idle life */
    tl.fromTo(wrap,{x:(i<n/2?-1:1)*260,opacity:0},{x:0,opacity:1,duration:.9,ease:'power3.out'},t+.1+i*.15);
    tl.fromTo(body,{y:0},{y:-10,duration:.18,yoyo:true,repeat:5,ease:'sine.inOut'},t+.1+i*.15);
    const ip = pp.holds==='laptop' ? 'type' : (pp.holds ? 'hold' : 'idle');
    setPose(P, ip, t, true);
    const life = Math.max(0, S.total - t);
    tl.to(body,{y:-5,duration:1.4,ease:'sine.inOut',yoyo:true,repeat:Math.floor(life/1.4)},t+1.1+i*.3);
    for (let bt=t+1.5+R()*2; bt<S.total; bt+=2.8+R()*2.4) tl.to(eyes,{scaleY:.1,svgOrigin:'130 142',duration:.07,yoyo:true,repeat:1},bt);
    if (ip==='type') { tl.to(foreL,{y:-5,duration:.11,yoyo:true,repeat:Math.floor(life/0.11),ease:'none'},t+1); tl.to(foreR,{y:-5,duration:.13,yoyo:true,repeat:Math.floor(life/0.13),ease:'none'},t+1.05); }
  });
  return a;
};
function setMouth(P, k, t){ if (P.face===k) return; tl.set(P.mouths[P.face],{opacity:0},t); tl.set(P.mouths[k]||P.mouths.smile,{opacity:1},t); P.face=k; }
function setPose(P, pose, t, instant){ const [lu,lf,ru,rf]=POSE[pose]||POSE.idle, d=instant?0:.5;
  tl.to(P.armL,{rotation:lu,svgOrigin:'88 222',duration:d,ease:'back.out(1.4)'},t); tl.to(P.foreL,{rotation:lf,svgOrigin:'81 272',duration:d,ease:'back.out(1.4)'},t);
  tl.to(P.armR,{rotation:ru,svgOrigin:'172 222',duration:d,ease:'back.out(1.4)'},t); tl.to(P.foreR,{rotation:rf,svgOrigin:'179 272',duration:d,ease:'back.out(1.4)'},t);
  setMouth(P, FACE[pose]||'smile', t);
  const tilt = pose==='think'?-8: pose==='shrug'?6: 0;
  tl.to(P.head,{rotation:tilt,svgOrigin:'130 200',duration:d+.1},t);
  tl.to(P.brows,{y: pose==='shocked'||pose==='happy' ? -8 : pose==='think' ? 3 : 0, duration:.3},t);
  if (pose==='wave') tl.to(P.foreR,{rotation:-28,svgOrigin:'179 272',duration:.22,yoyo:true,repeat:5,ease:'sine.inOut'},t+.5);
  if (pose==='shocked') tl.fromTo(P.body,{x:-6},{x:6,duration:.06,yoyo:true,repeat:7,ease:'none',immediateRender:false},t);
  if (pose==='happy') tl.to(P.body,{y:-30,duration:.25,yoyo:true,repeat:3,ease:'power2.out'},t);
  P.pose=pose; }
OP.pose = (o,t)=>{ const a=need(o,'character'); if(!a) return; const P=a.p[+(o.who||0)]; if(!P) return; setPose(P, o.pose||'idle', t); cue(t,'tick');
  if (o.pose==='think'||o.pose==='shrug'){ const q=$('div','serif',P.wrap); css(q,{position:'absolute',left:'230px',top:'20px',fontSize:'90px',color:C.acc,opacity:0}); q.textContent=o.pose==='think'?'…':'?';
    tl.fromTo(q,{opacity:0,y:20},{opacity:1,y:0,duration:.4,immediateRender:false},t+.1); tl.to(q,{opacity:0,duration:.3},t+(o.hold||2.6)); } };
OP.say = (o,t)=>{ const a=need(o,'character'); if(!a) return; const P=a.p[+(o.who||0)]; if(!P) return;
  tl.set(P.txt,{textContent:o.text||''},t);
  tl.fromTo(P.bub,{opacity:0,scale:.6,y:20},{opacity:1,scale:1,y:0,duration:.35,ease:'back.out(2.2)',immediateRender:false},t); cue(t,'pop');
  const talk = Math.min(2.4, .4+String(o.text||'').length*.05), base=P.face;
  for (let k=0;k<talk/0.16;k++){ const tt=t+k*.16; tl.set(P.mouths.open,{opacity:k%2?0:1},tt); tl.set(P.mouths[base],{opacity:k%2?1:0},tt); }
  tl.set(P.mouths.open,{opacity:base==='open'?1:0},t+talk); tl.set(P.mouths[base],{opacity:1},t+talk);
  tl.to(P.bub,{opacity:0,scale:.9,duration:.25},t+(o.hold||3.2)); };
OP.react = (o,t)=> OP.pose(o,t);

/* creation ops route to MK */
Object.keys(MK).forEach(k=>{ OP[k] = (o,t)=> MK[k](o,t); });

/* =================================================================== chrome: handle, chapters, subtitles */
const hd=$('div','',stage); css(hd,{position:'absolute',left:'64px',top:'72px',display:'flex',alignItems:'center',gap:'14px',font:'500 24px Geist',color:C.fg,opacity:.55,zIndex:50});
hd.innerHTML = logo(36, C.acc, C.fg) + `<span>${esc((B.handles&&B.handles.instagram)||'')}</span>`;
tl.fromTo(hd,{opacity:0},{opacity:.55,duration:.8},.2);

let chapEl=null;
function chapter(c, t){
  if (THREED) return;                 /* 3D episodes: no chapter titles on screen */
  if (chapEl) tl.to(chapEl,{opacity:0,y:-30,filter:'blur(8px)',duration:.4,ease:'power2.in'},t-.05);
  const g=$('div','',stage); css(g,{position:'absolute',left:'64px',right:'64px',top:'150px',zIndex:40});
  const k=$('div','lab',g); css(k,{color:C.acc,fontSize:'24px',display:'flex',alignItems:'center',gap:'16px'}); k.innerHTML=`<span>${String(c.n).padStart(2,'0')}</span><span style="width:46px;height:2px;background:${C.acc};opacity:.7"></span><span>${esc(c.kicker||'')}</span>`;
  const h=$('div','serif',g); css(h,{fontSize:'92px',lineHeight:1,marginTop:'18px',color:C.fg,letterSpacing:'-.01em'}); h.textContent=c.label;
  tl.fromTo(k,{opacity:0,x:-30},{opacity:1,x:0,duration:.5,ease:'power3.out'},t);
  tl.fromTo(h,{opacity:0,y:40,filter:'blur(12px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.7,ease:'power3.out'},t+.08);
  chapEl=g; cue(t,'whoosh');
}

const subs=$('div','',stage); css(subs,{position:'absolute',left:'70px',right:'70px',top:'1372px',height:'170px',zIndex:60});
let keyN=0;
function subtitle(ch, next){
  const el=$('div','',subs); css(el,{position:'absolute',inset:0,display:'flex',flexWrap:'wrap',justifyContent:'center',alignContent:'flex-start',gap:'0 .28em',
    font:'600 50px Geist',lineHeight:1.18,letterSpacing:'-.015em',textAlign:'center',color:C.fg,textShadow:'0 4px 24px rgba(0,0,0,.85)'});
  ch.words.forEach(w=>{ const s=$('span','',el); s.textContent=w.w; css(s,{display:'inline-block'}); if (w.key) { s.style.color = (keyN++ % 3 === 2) ? C.acc2 : C.acc; } });
  tl.fromTo(el,{opacity:0,y:18},{opacity:1,y:0,duration:.22,ease:'power2.out'},ch.t0-.04);
  const out = next ? Math.min(next.t0-.06, ch.t1+1.2) : ch.t1+.9;
  tl.to(el,{opacity:0,duration:.16},out);
}

/* =================================================================== end card */
function endCard(s, d){
  Object.keys(A).forEach(id=>remove(id, s, true));
  if (THREED){ const bd=$('div','',stage); css(bd,{position:'absolute',inset:0,zIndex:65,background:C.bg}); tl.fromTo(bd,{opacity:0},{opacity:1,duration:.5},s); }
  if (chapEl) tl.to(chapEl,{opacity:0,duration:.4},s);
  const g=$('div','',stage); css(g,{position:'absolute',inset:0,zIndex:70,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',gap:'26px'});
  const tile=$('div','',g); css(tile,{width:'190px',height:'190px',borderRadius:'50px',background:'#12151B',border:`1px solid ${C.cardb}`,display:'flex',alignItems:'center',justifyContent:'center',boxShadow:`0 40px 120px -20px rgba(${C.glow},.45)`});
  tile.innerHTML=logo(B.avatar?190:120,C.acc,C.fg); if (B.avatar) css(tile,{borderRadius:'50%',background:'none',border:'none',boxShadow:`0 30px 100px -10px rgba(242,140,56,.55)`});
  const nm=$('div',B.accent?'':'serif',g); css(nm,B.accent?{font:'700 104px Geist',letterSpacing:'-.045em',color:C.fg,lineHeight:1}:{fontSize:'96px',color:C.fg,lineHeight:1});
  if (B.accent && String(B.name||'').startsWith(B.accent)) nm.innerHTML=`<span style="color:#F28C38">${esc(B.accent)}</span>${esc(String(B.name).slice(B.accent.length))}`; else nm.textContent=B.name||'';
  const hh=$('div','mono',g); css(hh,{fontSize:'34px',color:C.acc}); hh.textContent=(B.handles&&B.handles.instagram)||'';
  const btn=$('div','',g); css(btn,{marginTop:'40px',padding:'22px 52px',borderRadius:'999px',background:C.fg,color:'#0C0E12',font:'600 38px Geist'}); btn.textContent='+ Follow';
  const tag=$('div','serif',g); css(tag,{fontStyle:'italic',fontSize:'42px',color:C.mute,marginTop:'20px'}); tag.textContent=B.tagline||'';
  [tile,nm,hh,btn,tag].forEach((e,i)=> tl.fromTo(e,{opacity:0,y:40,filter:'blur(10px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'power3.out'},s+.3+i*.12));
  tl.to(btn,{scale:.92,duration:.12},s+2.1); tl.to(btn,{scale:1,background:C.acc,duration:.25,ease:'back.out(2)'},s+2.22); tl.set(btn,{textContent:'✓ Following'},s+2.22); cue(s+2.15,'click');
}

/* =================================================================== build */
const ops = [];
S.beats.forEach(b=>{ if (b.chapter) ops.push({op:'__chapter', t:b.s+.05, c:b.chapter}); (b.ops||[]).forEach(o=> ops.push(o)); });
ops.sort((x,y)=> x.t-y.t);
ops.forEach(o=>{ try { if (o.op==='__chapter') chapter(o.c, o.t); else if (OP[o.op]) OP[o.op](o, o.t); } catch(e){ console.error('op failed', o.op, e); } });
const allChunks = S.beats.flatMap(b=>b.chunks||[]);
allChunks.forEach((c,i)=> subtitle(c, allChunks[i+1]));
if (S.end) endCard(S.end.s, S.end.d);

if (!THREED) {
/* soft glow behind the stage */
const glow=$('div','',stage); css(glow,{position:'absolute',left:'-20%',top:'18%',width:'140%',height:'60%',borderRadius:'50%',zIndex:-1,
  background:`radial-gradient(ellipse at 50% 50%, rgba(${C.glow},.07), rgba(${C.glow2},.04) 40%, rgba(0,0,0,0) 70%)`});
stage.style.background=`linear-gradient(180deg, ${C.bg} 0%, ${C.bg2} 100%)`;
const dots=$('div','',stage); css(dots,{position:'absolute',inset:'-40px',zIndex:-1,opacity:.5,
  backgroundImage:`radial-gradient(rgba(255,255,255,.07) 1.6px, transparent 1.8px)`,backgroundSize:'44px 44px',
  maskImage:'radial-gradient(ellipse at 50% 45%, #000 20%, transparent 75%)',webkitMaskImage:'radial-gradient(ellipse at 50% 45%, #000 20%, transparent 75%)'});
tl.fromTo(dots,{y:0},{y:-44,duration:S.total,ease:'none'},0);
tl.fromTo(glow,{x:-40},{x:40,duration:S.total,ease:'sine.inOut'},0);

} else {
  const top=$('div','',stage); css(top,{position:'absolute',left:0,right:0,top:0,height:'220px',zIndex:30,background:'linear-gradient(180deg, rgba(5,7,12,.55), rgba(5,7,12,0))'});
  const bot=$('div','',stage); css(bot,{position:'absolute',left:0,right:0,top:'1250px',height:'480px',zIndex:30,background:'linear-gradient(180deg, rgba(5,7,12,0), rgba(5,7,12,.72) 45%, rgba(5,7,12,0))'});
  const scrim=$('div','',stage); css(scrim,{position:'absolute',inset:0,zIndex:-1,background:'rgba(8,10,15,.0)'});
}
/* grain */
const gc=document.getElementById('grain'); gc.width=W/2; gc.height=H/2; const g2=gc.getContext('2d');
const tiles=[0,1,2,3].map(k=>{ const c=document.createElement('canvas'); c.width=256; c.height=256; const x=c.getContext('2d'); const im=x.createImageData(256,256); const r=rng(99+k);
  for(let i=0;i<im.data.length;i+=4){ const v=Math.floor(r()*255); im.data[i]=im.data[i+1]=im.data[i+2]=v; im.data[i+3]=255; } x.putImageData(im,0,0); return c; });
function drawGrain(t){ const f=Math.floor(t*30), tile=tiles[f%4], ox=(f*73)%256, oy=(f*151)%256; g2.save(); g2.translate(-ox,-oy); g2.fillStyle=g2.createPattern(tile,'repeat'); g2.fillRect(0,0,W/2+256,H/2+256); g2.restore(); }

window.__fit = () => {};
window.__seek = t => { tl.seek(t, false); evalTypers(t); drawGrain(t); };
if (THREED) { window.__seek2d = window.__seek; }
window.__total = S.total; window.__cues = cues;
document.fonts.ready.then(()=>{ window.__seek(0); if (THREED) window.__story2dReady = true; else window.__ready = true; });
