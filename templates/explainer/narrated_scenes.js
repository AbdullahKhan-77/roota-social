/* Scene library for the narrated explainer. Each builder fills a scene element for one beat.
   Times are absolute seconds on the master timeline. Words appear exactly when the voice says them. */

const SC = {};
const P = S.product || {}, F = S.features || {}, PR = S.problem || {}, HW = S.how || {};
const items = (b, fb) => (b.data.items || b.data.steps || b.data.pains || fb || []).slice(0, 6);

/* ---------- full-screen kinetic text ---------- */
SC.kinetic = (b, sc, th) => {
  deco(sc, th, b, ['horizon','dots','lines','ring','none','lines'][b.variant % 6]);
  textBlock(sc, b.chunks, {box: Z.full, size: LAND ? 112 : 96, align: (b.variant % 4 === 3 && LAND) ? 'left' : 'center'});
};
SC.glitch = (b, sc, th) => {
  const sl = $('div','',sc); css(sl,{position:'absolute',inset:0,background:'repeating-linear-gradient(0deg, rgba(255,255,255,.035) 0 2px, transparent 2px 5px)',zIndex:5});
  const g = $('div','blob',sc); const d = W*1.6; css(g,{width:d+'px',height:d*.6+'px',left:(W/2-d/2)+'px',top:(H*.82)+'px',borderRadius:'50%',
    background:`radial-gradient(ellipse, rgba(236,94,84,.55) 0%, rgba(236,94,84,.15) 40%, rgba(236,94,84,0) 70%)`});
  tl.fromTo(g,{opacity:0,scaleX:.6},{opacity:1,scaleX:1,duration:1.4,ease:'power2.out'},b.s);
  const dot = $('div','',sc); css(dot,{position:'absolute',width:'26px',height:'26px',borderRadius:'50%',background:th.danger,boxShadow:`0 0 40px ${th.danger}`,left:W*.5+'px',top:H*(LAND?.3:.34)+'px'});
  tl.fromTo(dot,{opacity:0,scale:0},{opacity:1,scale:1,duration:.4,ease:'back.out(3)'},b.s+.1);
  tl.to(dot,{x:LAND?-W*.25:-W*.2,y:H*.08,duration:b.d,ease:'sine.inOut'},b.s+.5);
  textBlock(sc, b.chunks, {box: Z.full, size: LAND ? 116 : 98, align:'center', glitch:true, mode:0});
};

/* ---------- problem: red ✗ pills ---------- */
SC.pills_x = (b, sc, th) => {
  caption(sc, b);
  const list = items(b, PR.pains).slice(0, 3), art = artboard(sc, 900, 640);
  const ts = spread(b, list.length);
  list.forEach((txt, i) => {
    const p = $('div','pill',art); css(p,{position:'absolute',left:'50%',top:(120+i*150)+'px',transform:'translateX(-50%)',fontSize:'40px',padding:'22px 40px 22px 24px',
      background:`linear-gradient(180deg, ${th.danger}, #c9372e)`,color:'#fff',boxShadow:`0 24px 60px -12px rgba(236,94,84,.55), inset 0 2px 0 rgba(255,255,255,.25)`});
    p.innerHTML = `<span class="badge" style="width:52px;height:52px;background:rgba(255,255,255,.2)">${icon('x',30,'#fff',3)}</span>${esc(txt)}`;
    const rot = rr(-4,4);
    tl.fromTo(p,{opacity:0,scale:.4,rotation:rot*3,y:40},{opacity:1,scale:1,rotation:rot,y:0,duration:.55,ease:'back.out(2.2)'},ts[i]); cue(ts[i],'red');
  });
  tl.to(art,{x:'+=10',duration:.06,repeat:5,yoyo:true,ease:'none'},ts[ts.length-1]+.6);
};

/* ---------- cost: line chart that keeps climbing ---------- */
SC.chart = (b, sc, th) => {
  caption(sc, b);
  const art = artboard(sc, 1000, 640), sv = document.createElementNS('http://www.w3.org/2000/svg','svg'); art.appendChild(sv);
  sv.setAttribute('viewBox','0 0 1000 640'); css(sv,{position:'absolute',inset:0,width:'1000px',height:'640px'});
  const n = 9, pts = []; for (let i = 0; i < n; i++) pts.push([60 + i*110, 560 - (i/(n-1))*360 - (i%2 ? rr(30,90) : 0) + rr(-20,20)]);
  let d = `M ${pts[0][0]} ${pts[0][1]}`; for (let i = 1; i < n; i++){ const [x0,y0]=pts[i-1],[x1,y1]=pts[i]; d += ` C ${x0+55} ${y0}, ${x1-55} ${y1}, ${x1} ${y1}`; }
  const ns = 'http://www.w3.org/2000/svg';
  for (let i = 0; i < n; i++){ const l=document.createElementNS(ns,'line'); l.setAttribute('x1',pts[i][0]); l.setAttribute('x2',pts[i][0]); l.setAttribute('y1',600); l.setAttribute('y2',pts[i][1]);
    l.setAttribute('stroke',th.line); l.setAttribute('stroke-dasharray','4 8'); sv.appendChild(l); tl.fromTo(l,{opacity:0},{opacity:1,duration:.4},b.s+.4+i*.12); }
  const gid='cf'+Math.floor(R()*1e9); sv.insertAdjacentHTML('afterbegin',`<defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${th.danger}" stop-opacity=".35"/><stop offset="1" stop-color="${th.danger}" stop-opacity="0"/></linearGradient></defs>`);
  const fill=document.createElementNS(ns,'path'); fill.setAttribute('d', d+` L ${pts[n-1][0]} 600 L ${pts[0][0]} 600 Z`); fill.setAttribute('fill',`url(#${gid})`); sv.appendChild(fill);
  const path=document.createElementNS(ns,'path'); path.setAttribute('d',d); path.setAttribute('fill','none'); path.setAttribute('stroke',th.danger); path.setAttribute('stroke-width',6); path.setAttribute('stroke-linecap','round'); sv.appendChild(path);
  const L=path.getTotalLength(); css(path,{strokeDasharray:L,strokeDashoffset:L});
  const t0 = Math.max(b.s+.4, firstWordT(b)-.2), dur = Math.max(1.8, Math.min(3.2, lastWordT(b)-t0+.3));
  tl.to(path,{strokeDashoffset:0,duration:dur,ease:'power1.inOut'},t0); tl.fromTo(fill,{opacity:0},{opacity:1,duration:dur,ease:'power1.in'},t0);
  pts.forEach((p,i)=>{ if(i%2===0) return; const c=$('div','',art); css(c,{position:'absolute',left:p[0]-14+'px',top:p[1]-14+'px',width:'28px',height:'28px',borderRadius:'50%',background:th.danger,boxShadow:`0 0 0 8px rgba(236,94,84,.18), 0 0 30px ${th.danger}`});
    const tt=t0+dur*(i/(n-1)); tl.fromTo(c,{scale:0},{scale:1,duration:.35,ease:'back.out(3)'},tt); cue(tt,'tick'); });
  const lab=$('div','chip',art); css(lab,{position:'absolute',right:'30px',top:'40px',fontSize:'24px',padding:'10px 20px'}); lab.innerHTML=`<span style="width:12px;height:12px;border-radius:50%;background:${th.danger}"></span>${esc(b.data.label||'Same crash, again')}`;
  tl.fromTo(lab,{opacity:0,y:-20},{opacity:1,y:0,duration:.5,ease:'power3.out'},t0+dur*.6);
};

/* ---------- reveal ---------- */
function wordmark(parent, th, size){ const w=$('div','',parent); css(w,{display:'flex',alignItems:'center',gap:size*.28+'px',font:`600 ${size}px Geist`,letterSpacing:'-.03em',color:th.fg});
  w.innerHTML = `<span class="lg">${logo(size*1.05, th.acc, th.fg)}</span><span class="nm">${esc(B.name||'Roota')}</span>`; return w; }
SC.logo_reveal = (b, sc, th) => {
  const v = b.variant % 4, cx = W/2, cy = H*(LAND?.42:.4);
  if (v === 0){ const r=$('div','',sc); const d=Math.max(W,H)*2.2; css(r,{position:'absolute',width:d+'px',height:d+'px',left:cx-d/2+'px',top:cy-d/2+'px',borderRadius:'50%',
      background:`repeating-conic-gradient(from 0deg, rgba(${th.glow},.22) 0deg 9deg, rgba(${th.glow},0) 9deg 22deg)`, WebkitMaskImage:'radial-gradient(circle, #000 0%, #000 30%, transparent 62%)'});
    tl.fromTo(r,{opacity:0,scale:.4,rotation:-20},{opacity:1,scale:1,rotation:25,duration:b.d+.6,ease:'power2.out'},b.s); }
  else if (v === 1){ deco(sc, th, b, 'horizon'); }
  else if (v === 2){ [[-.05,.5],[1.05,.5],[.5,-.06],[.5,1.06]].forEach(([x,y],i)=>{ const d=LAND?560:520; const e=$('div','badge',sc);
      css(e,{position:'absolute',width:d+'px',height:d+'px',left:x*W-d/2+'px',top:y*H-d/2+'px',background:glossy(d,th.acc2,th.deep),opacity:.95});
      tl.fromTo(e,{scale:0},{scale:1,duration:1.2,ease:'expo.out'},b.s+.1+i*.08); tl.to(e,{scale:1.12,duration:b.d,ease:'sine.inOut'},b.s+1.3); }); }
  else { deco(sc, th, b, 'dots'); }
  const tile=$('div','badge',sc); const ts=LAND?250:230;
  css(tile,{position:'absolute',width:ts+'px',height:ts+'px',left:cx-ts/2+'px',top:cy-ts/2-(LAND?90:120)+'px',borderRadius:ts*.26+'px',background:th===TH.dark?'#121514':'#FFFFFF',
    border:`1px solid ${th.cardb}`,boxShadow:`0 40px 100px -20px rgba(${th.glow},.55), inset 0 2px 0 rgba(255,255,255,.08)`});
  tile.innerHTML = logo(ts*.62, th.acc, th.fg);
  tl.fromTo(tile,{scale:0,rotation:-30,opacity:0},{scale:1,rotation:0,opacity:1,duration:.9,ease:'back.out(1.8)'},b.s+.25); cue(b.s+.3,'pop');
  const wm=wordmark(sc, th, LAND?120:112); css(wm,{position:'absolute',left:'50%',top:cy+(LAND?70:40)+'px',transform:'translateX(-50%)'}); wm.querySelector('.lg').style.display='none';
  tl.fromTo(wm,{opacity:0,y:40,filter:'blur(16px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.7,ease:'power3.out'},b.s+.7);
  const box = LAND ? {x:W*.15,y:cy+230,w:W*.7,h:150} : {x:W*.08,y:cy+230,w:W*.84,h:240};
  textBlock(sc, b.chunks, {box, size:LAND?56:52, align:'center', color:'var(--mute)'});
};
SC.toggle = (b, sc, th) => {
  caption(sc, b);
  const art = artboard(sc, 1000, 760), cx=500, cy=380;
  const wm = wordmark(art, th, 92); css(wm,{position:'absolute',left:cx-260+'px',top:cy-52+'px'}); wm.querySelector('.lg').style.display='none';
  const tr=$('div','',art); css(tr,{position:'absolute',left:cx+80+'px',top:cy-44+'px',width:'176px',height:'92px',borderRadius:'60px',background:th.chip,border:`2px solid ${th.line}`});
  const kn=$('div','badge',tr); css(kn,{position:'absolute',left:'8px',top:'8px',width:'72px',height:'72px',background:th===TH.dark?'#5d6361':'#c9ccca',boxShadow:'0 6px 14px rgba(0,0,0,.25)'});
  tl.fromTo([wm,tr],{opacity:0,y:30},{opacity:1,y:0,duration:.6,stagger:.1,ease:'power3.out'},b.s+.2);
  const bad = (PR.pains||[]).slice(0,3), good = (F.items||[]).slice(0,3);
  const spots=[[120,130],[700,120],[150,620],[690,630]];
  const tOn = spread(b, 3)[1];
  bad.forEach((t,i)=>{ const p=$('div','chip',art); css(p,{position:'absolute',left:spots[i][0]+'px',top:spots[i][1]+'px',fontSize:'26px',padding:'12px 22px',color:th.mute});
    p.textContent=t; tl.fromTo(p,{opacity:0,scale:.7},{opacity:.85,scale:1,duration:.5,ease:'back.out(2)'},b.s+.5+i*.15);
    tl.to(p,{opacity:0,filter:'blur(12px)',scale:.85,duration:.45},tOn+.1); });
  tl.to(kn,{left:'96px',background:'#ffffff',duration:.45,ease:'back.out(2)'},tOn); tl.to(tr,{background:th.acc,borderColor:th.acc,boxShadow:`0 0 50px rgba(${th.glow},.6)`,duration:.3},tOn); cue(tOn,'cta');
  good.forEach((t,i)=>{ const p=$('div','pill',art); css(p,{position:'absolute',left:spots[(i+1)%4][0]+'px',top:spots[(i+1)%4][1]+'px',background:th.acc,color:th===TH.dark?'#06120c':'#fff',fontSize:'28px',boxShadow:`0 16px 40px -10px rgba(${th.glow},.7)`});
    p.textContent=t; tl.fromTo(p,{opacity:0,scale:.5,y:20},{opacity:1,scale:1,y:0,duration:.55,ease:'back.out(2.2)'},tOn+.35+i*.22); cue(tOn+.35+i*.22,'row'); });
};

/* ---------- how it works ---------- */
function node(parent, th, label, ic, big){ const n=$('div','card',parent); css(n,{position:'absolute',display:'flex',alignItems:'center',gap:'18px',padding:big?'26px 38px':'20px 30px',borderRadius:'26px',font:`500 ${big?40:34}px Geist`,whiteSpace:'nowrap'});
  n.innerHTML = `<span class="badge" style="width:${big?64:56}px;height:${big?64:56}px;background:rgba(${th.glow},.14)">${icon(ic, big?34:30, th.acc, 2.2)}</span>${esc(label)}`; return n; }
const STEP_ICONS = ['dump','search','file','ai','check','shield'];
SC.tree = (b, sc, th) => {
  caption(sc, b);
  const st = items(b, HW.steps).slice(0, 4), art = artboard(sc, 1100, 980), world=$('div','',art); css(world,{position:'absolute',inset:0,transformOrigin:'0 0'});
  const pos = [[470,70],[90,330],[560,560],[180,800]].slice(0, st.length);
  const sv=document.createElementNS('http://www.w3.org/2000/svg','svg'); world.appendChild(sv); sv.setAttribute('viewBox','0 0 1100 980'); css(sv,{position:'absolute',inset:0,width:'1100px',height:'980px'});
  const ts = spread(b, st.length), nodes=[];
  st.forEach((lab,i)=>{ const n=node(world, th, lab, STEP_ICONS[i]); css(n,{left:pos[i][0]+'px',top:pos[i][1]+'px'}); nodes.push(n);
    tl.fromTo(n,{opacity:0,scale:.6,y:30},{opacity:1,scale:1,y:0,duration:.5,ease:'back.out(2)'},ts[i]); cue(ts[i],'row');
    tl.to(n,{borderColor:th.acc,boxShadow:`0 0 0 3px rgba(${th.glow},.35), 0 30px 80px -20px rgba(${th.glow},.5)`,duration:.3},ts[i]);
    if(i>0) tl.to(nodes[i-1],{borderColor:th.cardb,boxShadow:'0 40px 100px -30px rgba(0,0,0,.45)',duration:.3},ts[i]);
    if(i>0){ const [x0,y0]=[pos[i-1][0]+120,pos[i-1][1]+90], [x1,y1]=[pos[i][0]+40,pos[i][1]+46];
      const p=document.createElementNS('http://www.w3.org/2000/svg','path'); const midY=(y0+y1)/2;
      p.setAttribute('d',`M ${x0} ${y0} L ${x0} ${midY-24} Q ${x0} ${midY} ${x0+(x1>x0?24:-24)} ${midY} L ${x1+(x1>x0?-24:24)} ${midY} Q ${x1} ${midY} ${x1} ${midY+24} L ${x1} ${y1}`);
      p.setAttribute('fill','none'); p.setAttribute('stroke',th.acc); p.setAttribute('stroke-width',3); p.setAttribute('stroke-linecap','round'); sv.appendChild(p);
      const L=p.getTotalLength(); css(p,{strokeDasharray:L,strokeDashoffset:L}); tl.to(p,{strokeDashoffset:0,duration:.5,ease:'power2.inOut'},ts[i]-.45); }
  });
  /* camera: follow each node, then pull back */
  ts.forEach((t,i)=>{ const z=1.12, fx=pos[i][0]+160, fy=pos[i][1]+50; const x=Math.max(1100-1100*z, Math.min(0, 550-fx*z)), y=Math.max(980-980*z, Math.min(0, 490-fy*z));
    tl.to(world,{scale:z,x,y,duration:.8,ease:'power3.inOut'},t-.35); });
  tl.to(world,{scale:1,x:0,y:0,duration:1,ease:'power3.inOut'},ts[ts.length-1]+.9);
};
SC.hub = (b, sc, th) => {
  caption(sc, b);
  const st = items(b, HW.steps).slice(0, 6), art = artboard(sc, 1000, 1000), c=500;
  const sv=document.createElementNS('http://www.w3.org/2000/svg','svg'); art.appendChild(sv); sv.setAttribute('viewBox','0 0 1000 1000'); css(sv,{position:'absolute',inset:0,width:'1000px',height:'1000px'});
  const tile=$('div','badge',art); css(tile,{position:'absolute',left:c-95+'px',top:c-95+'px',width:'190px',height:'190px',borderRadius:'48px',background:th===TH.dark?'#121514':'#fff',border:`1px solid ${th.cardb}`,boxShadow:`0 30px 90px -10px rgba(${th.glow},.6)`,zIndex:3});
  tile.innerHTML=logo(118, th.acc, th.fg); tl.fromTo(tile,{scale:0},{scale:1,duration:.7,ease:'back.out(2)'},b.s+.3); cue(b.s+.35,'pop');
  const ts = spread(b, st.length), off = rr(0, Math.PI*2);
  st.forEach((lab,i)=>{ const a = off + i*2*Math.PI/st.length, R0=370, x=c+Math.cos(a)*R0, y=c+Math.sin(a)*R0*0.9;
    const l=document.createElementNS('http://www.w3.org/2000/svg','line'); l.setAttribute('x1',c); l.setAttribute('y1',c); l.setAttribute('x2',x); l.setAttribute('y2',y); l.setAttribute('stroke',th.acc); l.setAttribute('stroke-width',2.5); l.setAttribute('stroke-opacity',.6); sv.appendChild(l);
    const L=Math.hypot(x-c,y-c); css(l,{strokeDasharray:L,strokeDashoffset:L}); tl.to(l,{strokeDashoffset:0,duration:.5,ease:'power2.out'},ts[i]-.3);
    const n=$('div','pill card',art); css(n,{position:'absolute',left:x+'px',top:y+'px',transform:'translate(-50%,-50%)',fontSize:'30px',padding:'16px 26px',borderRadius:'999px'});
    n.innerHTML=`${icon(STEP_ICONS[i%6],28,th.acc)}${esc(lab)}`; tl.fromTo(n,{opacity:0,scale:.5},{opacity:1,scale:1,duration:.5,ease:'back.out(2.2)'},ts[i]); cue(ts[i],'row');
    const dot=$('div','',art); css(dot,{position:'absolute',left:c-8+'px',top:c-8+'px',width:'16px',height:'16px',borderRadius:'50%',background:th.acc,boxShadow:`0 0 24px ${th.acc}`});
    tl.fromTo(dot,{x:0,y:0,opacity:0},{x:x-c,y:y-c,opacity:1,duration:1.1,ease:'power1.inOut',repeat:2},ts[i]); });
};
SC.bars = (b, sc, th) => {
  caption(sc, b);
  const st = items(b, HW.steps).slice(0, 4), art = artboard(sc, 1000, 160*st.length+80), ts = spread(b, st.length);
  st.forEach((lab,i)=>{ const y=40+i*160;
    const l=$('div','',art); css(l,{position:'absolute',left:'0',top:y+'px',font:'500 34px Geist',color:th.fg}); l.innerHTML=`${esc(lab)}`;
    const trk=$('div','',art); css(trk,{position:'absolute',left:'0',top:y+58+'px',width:'880px',height:'34px',borderRadius:'20px',background:th.chip,border:`1px solid ${th.cardb}`,overflow:'hidden'});
    const f=$('div','',trk); css(f,{height:'100%',width:'0%',borderRadius:'20px',background:`linear-gradient(90deg, ${th.deep}, ${th.acc2})`,boxShadow:`0 0 30px rgba(${th.glow},.7)`});
    const ck=$('div','badge',art); css(ck,{position:'absolute',left:'910px',top:y+50+'px',width:'50px',height:'50px',background:th.acc}); ck.innerHTML=icon('check',28,'#fff',3);
    tl.fromTo([l,trk],{opacity:0,x:-30},{opacity:1,x:0,duration:.45,ease:'power3.out'},ts[i]-.25);
    tl.to(f,{width:'100%',duration:.9,ease:'power2.inOut'},ts[i]); tl.fromTo(ck,{scale:0},{scale:1,duration:.4,ease:'back.out(3)'},ts[i]+.85); cue(ts[i]+.85,'success'); });
};
SC.chips_wall = (b, sc, th) => {
  const list = items(b, (F.items||[]).concat(HW.steps||[])), rows = LAND ? 4 : 6;
  const wall=$('div','',sc); css(wall,{position:'absolute',left:'-10%',width:'120%',top:LAND?'28%':'30%',height:LAND?'62%':'62%',display:'flex',flexDirection:'column',justifyContent:'space-around',
    WebkitMaskImage:'linear-gradient(90deg, transparent 0%, #000 18%, #000 82%, transparent 100%)'});
  const hlT = spread(b, Math.min(list.length, rows)), HK = Math.round((W*.6 + 300)/(LAND?380:330) - .5);
  for(let r=0;r<rows;r++){ const row=$('div','',wall); css(row,{display:'flex',gap:'26px',whiteSpace:'nowrap'});
    for(let k=0;k<9;k++){ const t=list[(r+k)%list.length]; const c=$('div','pill',row); css(c,{fontSize:LAND?'44px':'40px',padding:'20px 38px',border:`2px solid ${th.line}`,color:th.mute,background:'transparent'});
      c.innerHTML=`${icon(STEP_ICONS[(r+k)%6],34,th.mute)}${esc(t)}`;
      if(k===HK && r<hlT.length){ tl.to(c,{background:`linear-gradient(135deg, ${th.deep}, ${th.acc2})`,color:'#fff',borderColor:'transparent',boxShadow:`0 20px 60px -10px rgba(${th.glow},.8)`,scale:1.08,duration:.4},hlT[r]);
        tl.set(c.querySelector('path'),{attr:{stroke:'#fff'}},hlT[r]); cue(hlT[r],'tick'); } }
    const dir = r%2 ? 1 : -1; tl.fromTo(row,{x:dir*120 - 300},{x:-dir*120 - 300,duration:b.d+.8,ease:'none'},b.s); }
  tl.fromTo(wall,{opacity:0,scale:1.08},{opacity:1,scale:1,duration:.8,ease:'power3.out'},b.s);
  caption(sc, b, {box: Z.top, size: LAND ? 62 : 56, align:'center'});
};

/* ---------- product moments (all marked EXAMPLE) ---------- */
function exTag(parent, x, y){ const e=$('div','ex',parent); css(e,{left:x+'px',top:y+'px'}); e.textContent='EXAMPLE'; return e; }
function click(cur, art, x, y, t){ tl.to(cur,{left:x+'px',top:y+'px',duration:.8,ease:'power3.inOut'},t-.85);
  tl.to(cur,{scale:.82,duration:.09,yoyo:true,repeat:1,ease:'power1.inOut'},t); const r=$('div','ripple',art); css(r,{left:x+8+'px',top:y+8+'px'});
  tl.fromTo(r,{opacity:.9,scale:.2},{opacity:0,scale:1.6,duration:.6,ease:'power2.out'},t); cue(t,'tick'); }
SC.dashboard = (b, sc, th) => {
  caption(sc, b);
  const art = artboard(sc, 1240, 820, null, LAND ? 1.02 : 1.0), persp=$('div','',art); css(persp,{position:'absolute',inset:0,perspective:'2200px'});
  const card=$('div','card',persp); css(card,{position:'absolute',left:'20px',top:'20px',width:'1200px',height:'780px',overflow:'hidden',transformOrigin:'60% 40%'});
  const side=$('div','',card); css(side,{position:'absolute',left:0,top:0,bottom:0,width:'230px',borderRight:`1px solid ${th.cardb}`,padding:'34px 26px',display:'flex',flexDirection:'column',gap:'16px',font:'500 22px Geist'});
  side.innerHTML = `<div style="display:flex;align-items:center;gap:12px;font:600 28px Geist;margin-bottom:26px">${logo(36,th.acc,th.fg)}${esc(B.name||'Roota')}</div>` +
    ['Crashes','Services','Evidence','Settings'].map((t,i)=>`<div style="padding:12px 16px;border-radius:12px;${i===0?`background:rgba(${th.glow},.14);color:${th.acc}`:`color:${th.mute}`}">${t}</div>`).join('');
  const main=$('div','',card); css(main,{position:'absolute',left:'230px',right:0,top:0,bottom:0,padding:'36px 40px'});
  main.innerHTML=`<div style="font:600 34px Geist;letter-spacing:-.02em">Crashes <span style="color:${th.mute};font-weight:400;font-size:24px">· last 24h</span></div>`;
  exTag(card, 1030, 34);
  const rows=(P.crashes||[]).slice(0,4), rowEls=[];
  rows.forEach((r,i)=>{ const e=$('div','',main); css(e,{position:'absolute',left:'40px',right:'40px',top:(118+i*112)+'px',height:'94px',borderRadius:'18px',border:`1px solid ${th.cardb}`,background:th.chip,display:'flex',alignItems:'center',gap:'20px',padding:'0 24px'});
    e.innerHTML=`<span style="font:600 18px 'Geist Mono';padding:8px 12px;border-radius:10px;background:rgba(236,94,84,.14);color:${th.danger}">${esc(r.sig)}</span>
      <div style="flex:1;min-width:0"><div class="mono" style="font-size:24px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.title)}</div><div style="font:400 19px Geist;color:${th.mute};margin-top:4px">${esc(r.svc)}</div></div>
      <span class="mono" style="font-size:24px;color:${th.mute}">${esc(r.n)}</span>`; rowEls.push(e);
    tl.fromTo(e,{opacity:0,y:24},{opacity:1,y:0,duration:.45,ease:'power3.out'},b.s+.5+i*.12); });
  const panel=$('div','card',card); css(panel,{position:'absolute',top:'96px',right:'28px',width:'560px',bottom:'28px',padding:'30px 32px',borderRadius:'24px',boxShadow:'-30px 0 80px -20px rgba(0,0,0,.35)'});
  panel.innerHTML=`<div style="display:flex;align-items:center;gap:12px;font:600 28px Geist">${icon('search',28,th.acc)}Why it crashed</div>`;
  const ev=(P.evidence||[]).slice(0,3), evEls = ev.map((r,i)=>{ const e=$('div','',panel); css(e,{marginTop:i?'14px':'26px',padding:'16px 18px',borderRadius:'14px',background:th.chip,border:`1px solid ${th.cardb}`});
    e.innerHTML=`<div style="font:500 17px 'Geist Mono';letter-spacing:.08em;color:${th.mute};text-transform:uppercase">${esc(r.k)}</div><div class="mono" style="font-size:23px;margin-top:6px;color:${i===1?th.danger:th.fg}">${esc(r.v)}</div>`; return e; });
  const rc=$('div','',panel); css(rc,{marginTop:'22px',font:'500 24px Geist',lineHeight:1.35,color:th.fg});
  const cur=makeCursor(card, th); css(cur,{left:'1260px',top:'900px'});
  let [t1,t2,t3] = spread(b, 3, .6); t1 = Math.max(t1, b.s+1.8); t2 = Math.max(t2, t1+1.6);
  tl.fromTo(card,{rotationX:24,rotationY:-20,rotationZ:5,scale:.92,y:60,opacity:0},{rotationX:14,rotationY:-12,rotationZ:2,scale:.96,y:0,opacity:1,duration:1.1,ease:'power3.out'},b.s+.15);
  tl.to(card,{rotationX:4,rotationY:-4,rotationZ:0,scale:1.0,duration:b.d-1,ease:'sine.inOut'},b.s+1.2);
  if(rowEls[0]){ click(cur, card, 640, 190, t1); tl.to(rowEls[0],{borderColor:th.acc,background:`rgba(${th.glow},.10)`,duration:.25},t1); }
  tl.fromTo(panel,{x:620,opacity:0},{x:0,opacity:1,duration:.7,ease:'expo.out'},t1+.25); cue(t1+.3,'ping');
  evEls.forEach((e,i)=>{ tl.fromTo(e,{opacity:0,x:40},{opacity:1,x:0,duration:.4,ease:'power3.out'},t1+.6+i*.28); cue(t1+.6+i*.28,'row'); });
  typeText(rc, (P.answer||'').replace(/`/g,''), t2, 34);
  tl.to(card,{scale:1.16,x:-170,y:20,duration:1.4,ease:'power3.inOut'},t2-.2);
};
SC.prompt = (b, sc, th) => {
  caption(sc, b);
  const art = artboard(sc, 1100, 860), box=$('div','card',art);
  css(box,{position:'absolute',left:'50px',top:'300px',width:'1000px',height:'210px',borderRadius:'36px',padding:'34px 38px',boxShadow:`0 40px 120px -30px rgba(${th.glow},.45), 0 20px 60px -20px rgba(0,0,0,.35)`});
  const q=$('div','',box); css(q,{font:'500 36px Geist',color:th.fg,letterSpacing:'-.01em'});
  const ph=$('div','',box); css(ph,{position:'absolute',left:'38px',top:'34px',font:'500 36px Geist',color:th.mute}); ph.textContent='Ask Roota about a crash…';
  const bar=$('div','',box); css(bar,{position:'absolute',left:'30px',right:'30px',bottom:'26px',display:'flex',alignItems:'center',gap:'14px'});
  bar.innerHTML=`<span class="chip" style="font-size:22px">${icon('plus',22,th.mute)}Attach dump</span><span class="chip" style="font-size:22px">${icon('bug',22,th.mute)}${esc(S.service||'orders-api')}</span><span style="flex:1"></span>`;
  const send=$('div','badge',bar); css(send,{width:'66px',height:'66px',background:th.acc,boxShadow:`0 10px 30px rgba(${th.glow},.6)`}); send.innerHTML=icon('send',32,'#fff',2.6);
  exTag(art, 960, 250);
  const cur=makeCursor(art, th); css(cur,{left:'1150px',top:'820px'});
  const [t1,t2] = spread(b, 2, .5);
  tl.fromTo(box,{opacity:0,y:60,scale:.94,filter:'blur(12px)'},{opacity:1,y:0,scale:1,filter:'blur(0px)',duration:.8,ease:'power3.out'},b.s+.15);
  const qEnd = typeText(q, P.question || 'Why did it crash?', b.s+.9, 26, true); tl.to(ph,{opacity:0,duration:.1},b.s+.9);
  const tc = Math.min(Math.max(qEnd+.25, t1), b.s+b.d-2.6);
  click(cur, art, 1010, 446, tc); tl.to(send,{scale:.85,duration:.1,yoyo:true,repeat:1},tc);
  tl.to(box,{y:-250,scale:.86,duration:.8,ease:'power3.inOut'},tc+.15);
  const ans=$('div','card',art); css(ans,{position:'absolute',left:'90px',top:'330px',width:'920px',padding:'34px 38px',borderRadius:'30px'});
  ans.innerHTML=`<div style="display:flex;align-items:center;gap:14px;font:600 28px Geist;color:${th.acc}">${logo(34,th.acc,th.fg)}Root cause</div>`;
  const at=$('div','',ans); css(at,{marginTop:'18px',font:'500 32px Geist',lineHeight:1.35});
  const chips=$('div','',ans); css(chips,{display:'flex',flexWrap:'wrap',gap:'12px',marginTop:'24px'});
  tl.fromTo(ans,{opacity:0,y:80},{opacity:1,y:0,duration:.7,ease:'expo.out'},tc+.55); cue(tc+.6,'ping');
  typeText(at, (P.answer||'').replace(/`/g,''), tc+.9, 40);
  (P.evidence||[]).slice(0,3).forEach((r,i)=>{ const c=$('div','chip',chips); css(c,{fontSize:'21px'}); c.innerHTML=`<span style="color:${th.mute}">${esc(r.k)}</span><span class="mono" style="color:${i===1?th.danger:th.fg}">${esc(r.v)}</span>`;
    tl.fromTo(c,{opacity:0,scale:.7},{opacity:1,scale:1,duration:.4,ease:'back.out(2)'},Math.max(tc+1.6, t2)+i*.25); cue(Math.max(tc+1.6, t2)+i*.25,'row'); });
};
SC.phone = (b, sc, th) => {
  caption(sc, b);
  const art = artboard(sc, 900, 1100), persp=$('div','',art); css(persp,{position:'absolute',inset:0,perspective:'2000px'});
  const ph=$('div','',persp); css(ph,{position:'absolute',left:'230px',top:'60px',width:'440px',height:'900px',borderRadius:'64px',background:th===TH.dark?'#0f1211':'#fff',
    border:`12px solid ${th===TH.dark?'#262a29':'#e4e6e4'}`,boxShadow:`0 60px 140px -30px rgba(0,0,0,.5), 0 0 0 2px ${th.cardb}`,overflow:'hidden',transformStyle:'preserve-3d'});
  const notch=$('div','',ph); css(notch,{position:'absolute',left:'50%',top:'14px',width:'120px',height:'32px',marginLeft:'-60px',borderRadius:'20px',background:'#000'});
  const top=$('div','',ph); css(top,{position:'absolute',left:'30px',right:'30px',top:'70px',display:'flex',alignItems:'center',gap:'12px',font:'600 30px Geist'}); top.innerHTML=`${logo(36,th.acc,th.fg)}${esc(B.name||'Roota')}`;
  exTag(ph, 300, 76);
  const s1=$('div','',ph); css(s1,{position:'absolute',left:'22px',right:'22px',top:'150px'});
  const crashes=(P.crashes||[]).slice(0,3), cards=crashes.map((r,i)=>{ const c=$('div','card',s1); css(c,{padding:'20px 22px',borderRadius:'22px',marginBottom:'14px'});
    c.innerHTML=`<div style="display:flex;align-items:center;gap:10px;font:600 20px Geist"><span style="width:12px;height:12px;border-radius:50%;background:${th.danger}"></span>${esc(r.svc)} crashed<span style="margin-left:auto;font:400 18px Geist;color:${th.mute}">${i? (i*7+3)+'m':'now'}</span></div><div class="mono" style="font-size:18px;color:${th.mute};margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.title)}</div>`; return c; });
  const s2=$('div','',ph); css(s2,{position:'absolute',left:'22px',right:'22px',top:'150px',opacity:0});
  s2.innerHTML=`<div style="font:600 30px Geist;margin:6px 6px 18px">Why it crashed</div>`;
  (P.evidence||[]).slice(0,3).forEach((r,i)=>{ const e=$('div','card',s2); css(e,{padding:'16px 20px',borderRadius:'18px',marginBottom:'12px'});
    e.innerHTML=`<div style="font:500 15px 'Geist Mono';letter-spacing:.1em;color:${th.mute};text-transform:uppercase">${esc(r.k)}</div><div class="mono" style="font-size:20px;margin-top:6px;color:${i===1?th.danger:th.fg}">${esc(r.v)}</div>`; });
  const rc=$('div','',s2); css(rc,{font:'500 21px Geist',lineHeight:1.4,margin:'10px 6px'});
  const cur=makeCursor(persp, th); css(cur,{left:'760px',top:'1060px'});
  let [t1,t2] = spread(b, 2, .5); t1 = Math.max(t1, b.s+2.2); t2 = Math.max(t2, t1+1.2);
  tl.fromTo(ph,{rotationY:-38,rotationX:14,y:140,opacity:0},{rotationY:-18,rotationX:8,y:0,opacity:1,duration:1.1,ease:'power3.out'},b.s+.1);
  tl.to(ph,{rotationY:-4,rotationX:2,duration:b.d-1,ease:'sine.inOut'},b.s+1.2);
  cards.forEach((c,i)=>{ tl.fromTo(c,{opacity:0,y:-40,scale:.9},{opacity:1,y:0,scale:1,duration:.5,ease:'back.out(1.6)'},b.s+.6+i*.25); cue(b.s+.6+i*.25,'alert'); });
  click(cur, persp, 420, 270, t1); tl.to(cards[0]||{},{scale:.97,duration:.1,yoyo:true,repeat:1},t1);
  tl.to(s1,{x:-460,opacity:0,duration:.5,ease:'power3.in'},t1+.2); tl.fromTo(s2,{x:460,opacity:0},{x:0,opacity:1,duration:.6,ease:'expo.out'},t1+.45); cue(t1+.5,'ping');
  typeText(rc, (P.answer||'').replace(/`/g,''), Math.max(t1+1.1, t2-.4), 36);
  tl.to(cur,{left:'900px',top:'1200px',duration:.8,ease:'power2.in'},t1+.6);
};
SC.code = (b, sc, th) => {
  caption(sc, b);
  const dark = true, art = artboard(sc, 1080, 700), ed=$('div','card',art);
  css(ed,{position:'absolute',left:'40px',top:'40px',width:'1000px',height:'620px',background:'#0a0d0c',border:'1px solid rgba(255,255,255,.1)',color:'#e6ece9',overflow:'hidden'});
  const tabs=$('div','',ed); css(tabs,{height:'64px',display:'flex',alignItems:'center',gap:'12px',padding:'0 22px',borderBottom:'1px solid rgba(255,255,255,.08)',font:'500 20px Geist',color:'#8c9391'});
  tabs.innerHTML=`<span style="width:14px;height:14px;border-radius:50%;background:#EC5E54"></span><span style="width:14px;height:14px;border-radius:50%;background:#f3c454"></span><span style="width:14px;height:14px;border-radius:50%;background:#34E28A"></span><span style="margin-left:18px;color:#ecefee">pool.cpp</span>`;
  exTag(ed, 860, 16); ed.querySelector('.ex').style.color='#8c9391';
  const code=[`// ${S.service||'orders-api'}: ${S.crash_fn||'ConnectionPool::acquire()'}`].concat(P.code||[]);
  const fix=(P.fix||[]).slice(0,3), body=$('div','mono',ed); css(body,{position:'absolute',left:0,right:0,top:'84px',font:'400 27px "Geist Mono"',lineHeight:'52px'});
  const culprit = Math.max(1, code.findIndex(l=>/->|\*|\[/.test(l)) >= 1 ? code.findIndex(l=>/->|\*|\[/.test(l)) : code.length-1);
  const lines = code.map((txt,i)=>{ const r=$('div','',body); css(r,{display:'flex',padding:'0 26px',whiteSpace:'pre',position:'relative'});
    r.innerHTML=`<span style="width:56px;color:#4b5250">${i+1}</span><span class="tx" style="color:${i===0?'#6b7570':'#e6ece9'}"></span>`; return r; });
  const cps = Math.max(46, code.join('').length / Math.max(1.6, Math.min(2.6, b.d*.4)));
  let t = b.s+.6; lines.forEach((r,i)=>{ t = typeText(r.querySelector('.tx'), code[i], t, cps) + .06; });
  const tBad = Math.max(t+.1, spread(b,2)[1]-.6);
  const bad=lines[culprit]; if(bad){ const hl=$('div','',bad); css(hl,{position:'absolute',left:0,right:0,top:0,bottom:0,background:'rgba(236,94,84,.16)',borderLeft:'4px solid #EC5E54',zIndex:-1});
    tl.fromTo(hl,{opacity:0},{opacity:1,duration:.2},tBad); const tag=$('span','',bad); css(tag,{marginLeft:'18px',font:'600 18px "Geist Mono"',color:'#fff',background:'#EC5E54',padding:'2px 10px',borderRadius:'8px',alignSelf:'center'}); tag.textContent=(S.signal||'SIGSEGV').split(' ')[0];
    tl.fromTo(tag,{opacity:0,scale:.5},{opacity:1,scale:1,duration:.35,ease:'back.out(3)'},tBad+.1); cue(tBad,'red');
    tl.fromTo(ed,{x:-14},{x:0,duration:.3,ease:'steps(6)'},tBad); }
  fix.forEach((f,i)=>{ const r=$('div','',body); css(r,{display:'flex',padding:'0 26px',whiteSpace:'pre',background:'rgba(52,226,138,.12)',borderLeft:'4px solid #34E28A',marginTop:i?0:'14px'});
    r.innerHTML=`<span style="width:56px;color:#34E28A">+</span><span style="color:#9ff5c7">${esc(f)}</span>`;
    tl.fromTo(r,{opacity:0,x:-30},{opacity:1,x:0,duration:.4,ease:'power3.out'},tBad+1+i*.3); cue(tBad+1+i*.3,'success'); });
  tl.fromTo(ed,{opacity:0,rotationX:20,y:50,scale:.94},{opacity:1,rotationX:0,y:0,scale:1,duration:.8,ease:'power3.out'},b.s+.1);
};

/* ---------- real product screen (from the Figma file), tilted card + push-ins + cursor ---------- */
SC.screen = (b, sc, th) => {
  caption(sc, b);
  const D = b.data.screen; if (!D) return SC.dashboard(b, sc, th);
  const art = artboard(sc, 1920, 1080, null, LAND ? 1.0 : 1.0), persp = $('div','',art); css(persp,{position:'absolute',inset:0,perspective:'3200px'});
  const vis = art.parentElement, k = +art.dataset.s; css(vis,{overflow:'hidden',borderRadius:'28px'});
  if (!LAND) css(vis,{top:Z.vis.y + (Z.vis.h - 1080*k*1.6)/2 + 'px', height: 1080*k*1.6 + 'px'});   /* portrait: a window a bit taller than the screen */
  const card = $('div','',persp); css(card,{position:'absolute',left:0,top:0,width:'1920px',height:'1080px',borderRadius:'26px',overflow:'hidden',transformOrigin:'0 0',
    boxShadow:`0 80px 160px -40px rgba(0,0,0,.65), 0 0 0 2px rgba(255,255,255,.08), 0 0 120px rgba(${th.glow},.18)`});
  const img = $('img','',card); img.src = D.img; css(img,{width:'1920px',height:'1080px',display:'block'});
  const tag = $('div','',persp); css(tag,{position:'absolute',left:'40px',top:'24px',display:'flex',gap:'14px',zIndex:5});
  tag.innerHTML = `<span class="ex" style="position:static;font-size:22px;padding:8px 16px">EXAMPLE</span>` +
    (D.roadmap ? `<span class="ex" style="position:static;font-size:22px;padding:8px 16px;color:${th.acc};border-color:${th.acc}">IN DEVELOPMENT</span>` : '');
  const rings = (D.focus||[]).slice(0,2).map(r => { const e=$('div','',card); css(e,{position:'absolute',left:r[0]-10+'px',top:r[1]-10+'px',width:r[2]+20+'px',height:r[3]+20+'px',
    borderRadius:'16px',border:'3px solid #34E28A',boxShadow:'0 0 0 8px rgba(52,226,138,.16), 0 0 60px rgba(52,226,138,.45)',opacity:0}); return e; });
  const cur = makeCursor(card, th); css(cur,{left:'2050px',top:'1200px',transform:'scale(1.6)',transformOrigin:'0 0'});
  let [t1,t2] = spread(b, 2, .6); t1 = Math.max(t1, b.s+1.5); t2 = Math.max(t2, t1+1.8);
  const zoomTo = (r, t) => { const pad = 140, zw = LAND ? 1.0 : 0.94;
    const z = Math.min(LAND ? 2.0 : 2.3, Math.max(1.15, Math.min(1920*zw/(r[2]+pad), 1080*(LAND?1:1.7)/(r[3]+pad))));
    const cx = r[0]+r[2]/2, cy = r[1]+r[3]/2;
    tl.to(card,{scale:z,x:960-cx*z,y:540-cy*z,rotationX:0,rotationY:0,rotationZ:0,duration:1.1,ease:'power3.inOut'},t-.5); };
  tl.fromTo(card,{rotationX:26,rotationY:-24,rotationZ:6,scale:.78,x:160,y:120,opacity:0},{rotationX:12,rotationY:-12,rotationZ:2,scale:.9,x:96,y:54,opacity:1,duration:1.2,ease:'power3.out'},b.s+.1);
  tl.fromTo(tag,{opacity:0,y:20},{opacity:1,y:0,duration:.5,ease:'power3.out'},b.s+.6);
  if (D.focus && D.focus[0]) { zoomTo(D.focus[0], t1); tl.to(rings[0],{opacity:1,duration:.4},t1+.5); tl.to(rings[0],{opacity:0,duration:.3},t2-.2); cue(t1+.5,'row'); }
  if (D.click) { const [x,y] = D.click; tl.to(cur,{left:x+'px',top:y+'px',duration:.9,ease:'power3.inOut'},t1+.2);
    tl.to(cur,{scale:1.35,duration:.09,yoyo:true,repeat:1},t1+1.1); const rp=$('div','ripple',card); css(rp,{left:x+10+'px',top:y+10+'px'});
    tl.fromTo(rp,{opacity:.9,scale:.2},{opacity:0,scale:1.8,duration:.6},t1+1.1); cue(t1+1.1,'tick'); }
  if (D.focus && D.focus[1]) { zoomTo(D.focus[1], t2); tl.to(rings[1],{opacity:1,duration:.4},t2+.5); cue(t2+.5,'row'); }
  tl.to(card,{scale:.92,x:77,y:43,duration:1,ease:'power3.inOut'},Math.min(b.s+b.d-1.1, t2+1.8));
  tl.to(tag,{opacity:0,duration:.3},t1-.6);
};

/* ---------- features ---------- */
SC.orbit = (b, sc, th) => {
  caption(sc, b);
  const list = items(b, F.items).slice(0, 4), art = artboard(sc, 1000, 1000), c=500, sys=$('div','',art); css(sys,{position:'absolute',inset:0});
  [190,300,410].forEach((r,i)=>{ const o=$('div','',sys); css(o,{position:'absolute',left:c-r+'px',top:c-r+'px',width:2*r+'px',height:2*r+'px',borderRadius:'50%',border:`2px solid ${i===1?`rgba(${th.glow},.55)`:th.line}`});
    tl.fromTo(o,{scale:.3,opacity:0},{scale:1,opacity:1,duration:.9,ease:'expo.out'},b.s+.2+i*.12); });
  const sw=$('div','',sys); css(sw,{position:'absolute',left:c+'px',top:c-2+'px',width:'410px',height:'4px',transformOrigin:'0 50%',background:`linear-gradient(90deg, rgba(${th.glow},.9), rgba(${th.glow},0))`});
  tl.fromTo(sw,{rotation:0,opacity:0},{rotation:360*1.5,opacity:1,duration:b.d,ease:'none'},b.s+.3);
  const tile=$('div','badge',sys); css(tile,{position:'absolute',left:c-90+'px',top:c-90+'px',width:'180px',height:'180px',background:th===TH.dark?'#121514':'#fff',border:`3px solid ${th.acc}`,boxShadow:`0 0 80px rgba(${th.glow},.55)`});
  tile.innerHTML=logo(100, th.acc, th.fg); tl.fromTo(tile,{scale:0},{scale:1,duration:.7,ease:'back.out(2)'},b.s+.3); cue(b.s+.35,'pop');
  const cols=[[th.acc2,th.deep],['#ffffff','#9aa3a0'],['#7DEFB6','#1FB8A0'],['#34E28A','#0B7A45']], ts=spread(b, list.length);
  list.forEach((lab,i)=>{ const a=-Math.PI/2 + i*2*Math.PI/list.length + rr(-.2,.2), r=[300,410,300,410][i], x=c+Math.cos(a)*r, y=c+Math.sin(a)*r;
    const s=$('div','badge',sys); css(s,{position:'absolute',left:x-34+'px',top:y-34+'px',width:'68px',height:'68px',background:glossy(68,cols[i][0],cols[i][1]),boxShadow:`0 10px 30px rgba(0,0,0,.3)`});
    const l=$('div','chip',sys); css(l,{position:'absolute',left:x+'px',top:(y>c+150? y-100 : y+44)+'px',fontSize:'28px',padding:'10px 20px',transform:'translateX(-50%)',background:th.card});
    l.textContent=lab; tl.fromTo(s,{scale:0},{scale:1,duration:.5,ease:'back.out(3)'},ts[i]); tl.fromTo(l,{opacity:0,y:16},{opacity:1,y:0,duration:.45,ease:'power3.out'},ts[i]+.12); cue(ts[i],'row'); });
  tl.fromTo(sys,{rotation:-8},{rotation:6,duration:b.d,ease:'sine.inOut'},b.s);
};
SC.float_icons = (b, sc, th) => {
  textBlock(sc, b.chunks, {box: LAND?{x:W*.2,y:H*.3,w:W*.6,h:H*.4}:{x:W*.1,y:H*.36,w:W*.8,h:H*.28}, size: LAND?104:88, align:'center'});
  const ic = S.icons || ['bug','server','lock','cpu','branch','check','terminal','shield'];
  const n = LAND ? 9 : 8, cols=[[th.acc2,th.deep],['#ffffff','#a9b3af'],['#7DEFB6','#1FB8A0'],[th.acc,'#0B7A45']];
  for(let i=0;i<n;i++){ const half = i < n/2, k = half ? i : i - Math.ceil(n/2), m = half ? Math.ceil(n/2) : Math.floor(n/2);
    const a = LAND ? i/n*Math.PI*2 + rr(-.2,.2) : (half ? -Math.PI*.88 + (k+.5)/m*Math.PI*.76 : Math.PI*.12 + (k+.5)/m*Math.PI*.76) + rr(-.1,.1);
    const rx = W*(LAND?.38:.36), ry = H*(LAND?.36:.37), x = W/2 + Math.cos(a)*rx, y = H/2 + Math.sin(a)*ry;
    const s = rr(110,190), e=$('div','badge',sc), cc=cols[i%4];
    css(e,{position:'absolute',left:x-s/2+'px',top:y-s/2+'px',width:s+'px',height:s+'px',background:glossy(s,cc[0],cc[1]),boxShadow:`0 30px 60px -10px rgba(0,0,0,.4), inset 0 -10px 20px rgba(0,0,0,.18)`});
    e.innerHTML = icon(ic[i%ic.length], s*.42, i%4===1?'#2a302d':'#fff', 2.4);
    const t0 = b.s + .2 + i*.09; tl.fromTo(e,{scale:0,rotation:rr(-90,90),x:(W/2-x)*.5,y:(H/2-y)*.5},{scale:1,rotation:rr(-15,15),x:0,y:0,duration:1,ease:'expo.out'},t0);
    tl.to(e,{y:rr(-60,60),x:rr(-40,40),rotation:rr(-25,25),duration:b.d,ease:'sine.inOut'},t0+1); }
  cue(b.s+.3,'pop');
};
SC.sticker = (b, sc, th) => {
  const bg=$('div','bgl',sc); bg.style.background=`radial-gradient(circle at 30% 20%, #A6F5CB 0%, #5BE79F 40%, #2BC97A 100%)`;
  const list = items(b, F.items).slice(0, 3), ts = spread(b, list.length);
  list.forEach((t,i)=>{ const e=$('div','',sc); const fs = i===0 ? (LAND?170:150) : (LAND?96:84);
    css(e,{position:'absolute',left:'50%',top: (LAND? [.3,.58,.74][i] : [.3,.52,.64][i])*H+'px',transform:'translate(-50%,-50%)',font:`900 ${fs}px Geist`,letterSpacing:'-.04em',color:'#ffffff',whiteSpace:'nowrap',
      textShadow: Array.from({length:12},(_,k)=>`0 ${k+1}px 0 #0B7A45`).join(',')+`, 0 26px 40px rgba(0,60,30,.45)`, WebkitTextStroke:'2px #0B5C35'});
    e.textContent = t;
    tl.fromTo(e,{opacity:0,scale:.3,rotation:rr(-25,25),rotationX:60},{opacity:1,scale:1,rotation:rr(-6,6),rotationX:0,duration:.7,ease:'back.out(2.4)'},ts[i]); cue(ts[i],'pop');
    tl.to(e,{rotation:'+='+rr(-4,4),y:rr(-14,14),duration:b.d,ease:'sine.inOut'},ts[i]+.7); });
  const cap = LAND ? {x:W*.12,y:H*.84,w:W*.76,h:H*.12} : {x:W*.08,y:H*.8,w:W*.84,h:H*.14};
  textBlock(sc, b.chunks, {box:cap, size:LAND?50:46, align:'center', color:'#06301a'});
};

/* ---------- vision: lines converging into the logo ---------- */
SC.converge = (b, sc, th) => {
  textBlock(sc, b.chunks, {box: LAND?{x:W*.15,y:H*.07,w:W*.7,h:H*.22}:{x:W*.08,y:H*.1,w:W*.84,h:H*.22}, size: LAND?76:68, align:'center'});
  const sv=document.createElementNS('http://www.w3.org/2000/svg','svg'); sc.appendChild(sv); sv.setAttribute('viewBox',`0 0 ${W} ${H}`); css(sv,{position:'absolute',left:0,top:0,width:W+'px',height:H+'px'});
  const cx=W/2, cy=H*(LAND?.62:.58);
  for(let i=0;i<16;i++){ const left = i%2===0, y0 = cy + rr(-H*.3, H*.3), x0 = left ? -40 : W+40;
    const p=document.createElementNS('http://www.w3.org/2000/svg','path');
    p.setAttribute('d',`M ${x0} ${y0} C ${left?W*.25:W*.75} ${y0}, ${left?W*.32:W*.68} ${cy}, ${cx} ${cy}`);
    p.setAttribute('fill','none'); p.setAttribute('stroke', i%4===0 ? th.acc : th.line); p.setAttribute('stroke-width', i%4===0 ? 3 : 1.6); sv.appendChild(p);
    const L=p.getTotalLength(); css(p,{strokeDasharray:L,strokeDashoffset:L}); tl.to(p,{strokeDashoffset:0,duration:rr(1.2,2),ease:'power2.inOut'},b.s+.2+rr(0,.6)); }
  const ts=LAND?200:190, tile=$('div','badge',sc); css(tile,{position:'absolute',left:cx-ts/2+'px',top:cy-ts/2+'px',width:ts+'px',height:ts+'px',borderRadius:'50px',background:th===TH.dark?'#121514':'#fff',border:`1px solid ${th.cardb}`,boxShadow:`0 0 120px rgba(${th.glow},.55)`});
  tile.innerHTML=logo(ts*.6, th.acc, th.fg); tl.fromTo(tile,{scale:0,rotation:-20},{scale:1,rotation:0,duration:.8,ease:'back.out(2)'},b.s+1.2); cue(b.s+1.25,'pop');
  tl.to(tile,{boxShadow:`0 0 200px rgba(${th.glow},.85)`,duration:.8,yoyo:true,repeat:3,ease:'sine.inOut'},b.s+2);
};

/* ---------- CTA: typed URL + button ---------- */
SC.cta_url = (b, sc, th) => {
  deco(sc, th, b, 'dots');
  textBlock(sc, b.chunks, {box: LAND?{x:W*.15,y:H*.12,w:W*.7,h:H*.22}:{x:W*.08,y:H*.16,w:W*.84,h:H*.2}, size: LAND?84:78, align:'center'});
  const art = artboard(sc, 1100, 520, LAND?{x:W*.2,y:H*.38,w:W*.6,h:H*.52}:{x:W*.05,y:H*.42,w:W*.9,h:H*.4});
  const bar=$('div','card',art); css(bar,{position:'absolute',left:'60px',top:'40px',width:'980px',height:'150px',borderRadius:'90px',display:'flex',alignItems:'center',gap:'30px',padding:'0 34px',
    border:`3px solid rgba(${th.glow},.65)`,boxShadow:`0 0 0 10px rgba(${th.glow},.10), 0 30px 90px -20px rgba(${th.glow},.6)`});
  const g=$('div','badge',bar); css(g,{width:'96px',height:'96px',background:glossy(96,th.acc2,th.deep)}); g.innerHTML=icon('globe',52,'#fff',2.2);
  const url=$('div','',bar); css(url,{font:'500 64px Geist',letterSpacing:'-.02em',color:th.fg});
  const btn=$('div','pill',art); css(btn,{position:'absolute',left:'50%',top:'280px',transform:'translateX(-50%)',fontSize:'44px',padding:'26px 52px',background:th.fg,color:th.bg,fontWeight:600,boxShadow:'0 24px 60px -16px rgba(0,0,0,.45)'});
  btn.innerHTML=`${esc(B.cta||'Join the waitlist')} ${icon('arrow',40,th.bg,2.6)}`;
  const cur=makeCursor(art, th); css(cur,{left:'1100px',top:'560px'});
  tl.fromTo(bar,{opacity:0,scaleX:.3},{opacity:1,scaleX:1,duration:.7,ease:'expo.out'},b.s+.3);
  const tEnd = typeText(url, B.website || 'tryroota.dev', b.s+.9, 14, true);
  tl.fromTo(btn,{opacity:0,y:40,scale:.8},{opacity:1,y:0,scale:1,duration:.6,ease:'back.out(2)'},tEnd+.2); cue(tEnd+.2,'pop');
  click(cur, art, 640, 330, Math.min(tEnd+1.5, b.s+b.d-.6)); tl.to(btn,{scale:.94,duration:.1,yoyo:true,repeat:1},Math.min(tEnd+1.5, b.s+b.d-.6)); cue(Math.min(tEnd+1.5, b.s+b.d-.6),'cta');
};

/* ---------- outro ---------- */
SC.outro = (b, sc, th) => {
  [[LAND?-.04:-.16,.5],[LAND?1.04:1.16,.5],[.5,-.05],[.5,1.05]].forEach(([x,y],i)=>{ const d=LAND?520:440, e=$('div','badge',sc);
    css(e,{position:'absolute',width:d+'px',height:d+'px',left:x*W-d/2+'px',top:y*H-d/2+'px',background:glossy(d,th.acc2,th.deep),opacity:.9});
    tl.fromTo(e,{scale:0},{scale:1,duration:1,ease:'expo.out'},b.s+i*.06); });
  const wm=wordmark(sc, th, LAND?110:100); css(wm,{position:'absolute',left:'50%',top:H*.42+'px',transform:'translate(-50%,-50%)'});
  tl.fromTo(wm,{opacity:0,scale:.8,filter:'blur(16px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.8,ease:'power3.out'},b.s+.2); cue(b.s+.25,'pop');
  const tag=$('div','',sc); const hl=B.tagline_highlight||'', tg=B.tagline||'';
  tag.innerHTML = hl && tg.includes(hl) ? esc(tg.replace(hl,'')) + `<span style="font-family:Serif;font-style:italic;color:${th.acc};font-size:1.15em">${esc(hl)}</span>` : esc(tg);
  css(tag,{position:'absolute',left:0,right:0,top:H*.42+(LAND?100:110)+'px',textAlign:'center',font:`500 ${LAND?50:46}px Geist`,color:th.mute,letterSpacing:'-.01em'});
  tl.fromTo(tag,{opacity:0,y:20},{opacity:1,y:0,duration:.6,ease:'power3.out'},b.s+.7);
  const u=$('div','',sc); css(u,{position:'absolute',left:0,right:0,top:H*.42+(LAND?190:210)+'px',textAlign:'center',font:'500 34px "Geist Mono"',color:th.acc,letterSpacing:'.04em'});
  u.textContent=B.website||'tryroota.dev'; tl.fromTo(u,{opacity:0},{opacity:1,duration:.6},b.s+1);
  tl.to(sc.querySelectorAll('.cam > *'),{opacity:0,duration:.55,ease:'power1.in'},b.s+b.d-.6);
};

/* ================= assemble ================= */
let prev = null;
S.beats.forEach((b, i) => {
  const th = TH[b.inv ? (BASE==='dark'?'light':'dark') : BASE];
  const sc = $('div','scene',stage); sc.style.zIndex = 10 + i;
  for (const [k,v] of Object.entries({bg:th.bg,fg:th.fg,mute:th.mute,acc:th.acc,card:th.card,cardb:th.cardb,chip:th.chip})) sc.style.setProperty('--'+k, v);
  if (b.type !== 'sticker') background(sc, th, b);
  const cam = $('div','cam',sc);
  (SC[b.type] || SC.kinetic)(b, cam, th);
  if (b.type !== 'outro') watermark(sc, th);
  tl.fromTo(cam,{scale:1},{scale:1.03 + R()*.03,duration:b.d+.8,ease:'none'},b.s);
  /* transitions */
  const T = .6, s = b.s;
  if (!prev) { tl.fromTo(sc,{autoAlpha:0,filter:'blur(20px)'},{autoAlpha:1,filter:'blur(0px)',duration:.8,ease:'power2.out'},0); }
  else {
    const kind = b.trans, dir = R() < .5 ? 1 : -1;
    if (kind === 'whip') { tl.set(sc,{autoAlpha:1},s); tl.fromTo(sc,{x:dir*W*.7,filter:'blur(36px)'},{x:0,filter:'blur(0px)',duration:T,ease:'expo.out',immediateRender:false},s);
      tl.to(prev,{x:-dir*W*.6,filter:'blur(36px)',duration:T*.9,ease:'expo.in'},s-T*.45); }
    else if (kind === 'zoom') { tl.fromTo(sc,{autoAlpha:0,scale:.82,filter:'blur(18px)'},{autoAlpha:1,scale:1,filter:'blur(0px)',duration:T+.1,ease:'power3.out'},s);
      tl.to(prev,{scale:1.25,filter:'blur(18px)',autoAlpha:0,duration:T,ease:'power2.in'},s-.1); }
    else if (kind === 'iris') { const cx = 50 + rr(-20,20), cy = 50 + rr(-20,20);
      tl.set(sc,{autoAlpha:1},s); tl.fromTo(sc,{clipPath:`circle(0% at ${cx}% ${cy}%)`},{clipPath:`circle(150% at ${cx}% ${cy}%)`,duration:T+.25,ease:'power3.inOut'},s); }
    else if (kind === 'rise') { tl.fromTo(sc,{autoAlpha:0,yPercent:14,filter:'blur(18px)'},{autoAlpha:1,yPercent:0,filter:'blur(0px)',duration:T+.1,ease:'power3.out'},s);
      tl.to(prev,{yPercent:-10,autoAlpha:0,duration:T,ease:'power2.in'},s-.1); }
    else { tl.fromTo(sc,{autoAlpha:0,scale:1.06,filter:'blur(26px)'},{autoAlpha:1,scale:1,filter:'blur(0px)',duration:T+.1,ease:'power2.out'},s);
      tl.to(prev,{autoAlpha:0,filter:'blur(18px)',duration:T,ease:'power2.in'},s); }
    tl.set(prev,{autoAlpha:0},s+T+.3);
  }
  prev = sc;
});

/* ---------------- grain + vignette ---------------- */
const gc = document.getElementById('grain'); gc.width = W/2; gc.height = H/2; const g2 = gc.getContext('2d');
const tiles = [0,1,2,3].map(k=>{ const c=document.createElement('canvas'); c.width=256; c.height=256; const x=c.getContext('2d'); const im=x.createImageData(256,256); const r=rng(99+k);
  for(let i=0;i<im.data.length;i+=4){ const v=Math.floor(r()*255); im.data[i]=im.data[i+1]=im.data[i+2]=v; im.data[i+3]=255; } x.putImageData(im,0,0); return c; });
gc.style.opacity = BASE==='dark' ? .09 : .06;
function drawGrain(t){ const f=Math.floor(t*30), tile=tiles[f%4], ox=(f*73)%256, oy=(f*151)%256;
  g2.save(); g2.translate(-ox,-oy); g2.fillStyle=g2.createPattern(tile,'repeat'); g2.fillRect(0,0,W/2+256,H/2+256); g2.restore(); }
document.getElementById('vig').style.background = BASE==='dark' ? 'radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%)' : 'none';

/* ---------------- fit text to its box ---------------- */
function extent(el){ let t=1e9,b=-1e9,l=1e9,r=-1e9; for (const c of el.children){ t=Math.min(t,c.offsetTop); b=Math.max(b,c.offsetTop+c.offsetHeight); l=Math.min(l,c.offsetLeft); r=Math.max(r,c.offsetLeft+c.offsetWidth); }
  return {h: b-t, w: r-l}; }
window.__fit = () => { for (const f of FITS) { let s = f.size; f.el.style.fontSize = s+'px';
  for (let k=0; k<45; k++) { const e = extent(f.el); if (e.h <= f.box.h*.98 && e.w <= f.box.w) break; s *= .95; f.el.style.fontSize = s+'px'; } } };
window.__seek = t => { evalTypers(t); tl.seek(t, false); drawGrain(t); };
window.__total = S.total; window.__cues = cues;
document.fonts.ready.then(()=>{ window.__fit(); window.__seek(0); window.__ready = true; });
