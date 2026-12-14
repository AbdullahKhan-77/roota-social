/* Teaching scenes for the lesson channel. Same engine as the explainers (narrated.html.j2 + narrated_run.js):
   words appear as the narrator says them; every visual step is timed across the beat's narration. */

const ACCENT2 = th => th.acc2;
const ok = th => th === TH.dark ? '#3DDC97' : '#13A46A';
const bad = th => th.danger || '#FF6B6B';
const svgNS = 'http://www.w3.org/2000/svg';
function svgEl(parent, w, h){ const s=document.createElementNS(svgNS,'svg'); parent.appendChild(s); s.setAttribute('viewBox',`0 0 ${w} ${h}`); css(s,{position:'absolute',left:0,top:0,width:w+'px',height:h+'px'}); return s; }
function sv(tag, parent, attrs){ const e=document.createElementNS(svgNS,tag); for (const k in attrs) e.setAttribute(k, attrs[k]); parent.appendChild(e); return e; }
function drawIn(path, t, d){ const L=path.getTotalLength(); css(path,{strokeDasharray:L,strokeDashoffset:L}); tl.to(path,{strokeDashoffset:0,duration:d||.6,ease:'power2.inOut'},t); }
function arrowHead(svg, th, id){ svg.insertAdjacentHTML('afterbegin',`<defs><marker id="${id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="${th.acc}"/></marker></defs>`); }
const LBL = (th) => ({font:'500 22px "Geist Mono"',letterSpacing:'.12em',textTransform:'uppercase',color:th.mute});

/* ---------- title card ---------- */
SC.title = (b, sc, th) => {
  { const D = LAND ? ['lines','dots','ring','horizon'] : ['lines','dots','horizon']; deco(sc, th, b, D[b.variant % D.length]); }   // the orb sits on the caption in portrait
  const k=$('div','',sc); css(k,{position:'absolute',left:'0',right:'0',top:H*(LAND?.26:.3)+'px',textAlign:'center',...LBL(th),fontSize:'26px'});
  k.innerHTML = `<span style="display:inline-flex;align-items:center;gap:14px;padding:12px 24px;border:1.5px solid ${th.cardb};border-radius:999px;background:${th.chip}"><span style="width:10px;height:10px;border-radius:50%;background:${th.acc};box-shadow:0 0 16px ${th.acc}"></span>${esc(b.data.kicker||'Lesson')}</span>`;
  tl.fromTo(k,{opacity:0,y:20},{opacity:1,y:0,duration:.6,ease:'power3.out'},b.s+.1);
  const t=$('div','',sc); const box = LAND?{x:W*.12,y:H*.36,w:W*.76,h:H*.34}:{x:W*.07,y:H*.37,w:W*.86,h:H*.3};
  css(t,{position:'absolute',left:box.x+'px',top:box.y+'px',width:box.w+'px',height:box.h+'px',display:'flex',alignItems:'center',justifyContent:'center',textAlign:'center',
    font:`600 ${LAND?128:112}px Geist`,letterSpacing:'-.045em',lineHeight:1.0,color:th.fg});
  const words = String(b.data.title||'').split(' ');
  t.innerHTML = `<div class="chunk" style="position:static;justify-content:center">${words.map(w=>`<span class="w">${esc(w)}</span>`).join(' ')}</div>`;
  FITS.push({el:t.firstChild, box, size: LAND?128:112});
  t.querySelectorAll('.w').forEach((w,i)=> tl.fromTo(w,{opacity:0,y:50,filter:'blur(14px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'power3.out'},b.s+.3+i*.07));
  cue(b.s+.35,'pop');
  const capBox = LAND?{x:W*.2,y:H*.72,w:W*.6,h:H*.14}:{x:W*.1,y:H*.7,w:W*.8,h:H*.14};
  textBlock(sc, b.chunks, {box:capBox, size:LAND?46:44, align:'center', color:'var(--mute)'});
};

/* ---------- definition ---------- */
SC.definition = (b, sc, th) => {
  caption(sc, b, {box: Z.top, size: LAND?60:54, align:'center'});
  const art = artboard(sc, 1100, 700, LAND?{x:W*.12,y:H*.3,w:W*.76,h:H*.62}:{x:W*.05,y:H*.3,w:W*.9,h:H*.55});
  const term=$('div','',art); css(term,{position:'absolute',left:'0',right:'0',top:'40px',textAlign:'center',font:'400 150px Serif',fontStyle:'italic',color:th.acc,letterSpacing:'-.02em',whiteSpace:'nowrap'});
  term.textContent = b.data.term||''; FITS.push({el:term, box:{w:1100,h:220}, size:150});
  const card=$('div','card',art); css(card,{position:'absolute',left:'60px',right:'60px',top:'290px',padding:'44px 52px',borderRadius:'30px',font:'500 44px Geist',lineHeight:1.35,color:th.fg});
  const lab=$('div','',card); css(lab,{...LBL(th),marginBottom:'18px'}); lab.textContent='Definition';
  const tx=$('div','',card);
  tl.fromTo(term,{opacity:0,scale:.8,filter:'blur(16px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.8,ease:'power3.out'},b.s+.2); cue(b.s+.25,'pop');
  tl.fromTo(card,{opacity:0,y:60},{opacity:1,y:0,duration:.7,ease:'expo.out'},b.s+.8);
  typeText(tx, b.data.definition||'', b.s+1.1, Math.max(34, (b.data.definition||'').length/Math.max(1.5,b.d-2)));
};

/* ---------- numbered steps ---------- */
SC.steps = (b, sc, th) => {
  caption(sc, b);
  const RH = LAND ? 150 : 190, st=(b.data.steps||[]).slice(0,5), art=artboard(sc, LAND?1000:900, RH*st.length+40), ts=spread(b, st.length);
  st.forEach((s,i)=>{ const r=$('div','card',art); css(r,{position:'absolute',left:'0',right:'0',top:(i*RH)+'px',height:RH-26+'px',borderRadius:'26px',display:'flex',alignItems:'center',gap:'30px',padding:'0 36px',font:`500 ${LAND?40:50}px Geist`});
    r.innerHTML=`<span class="badge" style="width:72px;height:72px;background:linear-gradient(135deg,${th.deep},${th.acc2});color:#fff;font:700 34px Geist">${i+1}</span><span>${esc(s)}</span>`;
    tl.fromTo(r,{opacity:0,x:-80,filter:'blur(10px)'},{opacity:1,x:0,filter:'blur(0px)',duration:.55,ease:'power3.out'},ts[i]); cue(ts[i],'row');
    tl.to(r,{borderColor:th.acc,boxShadow:`0 0 0 3px rgba(${th.glow},.3), 0 30px 70px -20px rgba(${th.glow},.45)`,duration:.3},ts[i]);
    if (i) tl.to(art.children[i-1],{borderColor:th.cardb,boxShadow:'0 40px 100px -30px rgba(0,0,0,.45)',opacity:.6,duration:.3},ts[i]); });
};

/* ---------- code walkthrough ---------- */
const KW = /\b(int|void|auto|const|return|if|else|for|while|class|struct|new|delete|nullptr|true|false|std|def|in|import|from|lambda|None|True|False|function|let|var|public|private|static|template|typename|break|continue|null|self|this)\b/g;
function hiLine(s, th){ let x = esc(s);
  x = x.replace(/(\/\/.*|#(?!include).*)$/,'<span style="color:#6B7484">$1</span>');
  x = x.replace(/(&quot;[^&]*?&quot;|"[^"]*"|'[^']*')/g,'<span style="color:#F2C879">$1</span>');
  x = x.replace(KW, m => `<span style="color:#C792EA">${m}</span>`);
  x = x.replace(/\b(\d+)\b/g,'<span style="color:#F78C6C">$1</span>');
  return x; }
SC.code = SC.code_lesson = (b, sc, th) => {
  if (!b.data || !b.data.code) return;
  caption(sc, b);
  const code=(b.data.code||[]).slice(0,12), n=code.length, lh=56, NT=(b.data.notes||{}), AW=Math.max(760, Math.min(1500, Math.max(...code.map((c,k)=>150+Math.max(20,c.length)*18.2+(NT[String(k+1)]?70+String(NT[String(k+1)]).length*11.5:0))))), art=artboard(sc, AW, 120+n*lh+40);
  const ed=$('div','card',art); css(ed,{position:'absolute',inset:0,background:'#0B0D14',border:'1px solid rgba(255,255,255,.1)',color:'#E6E9F2',overflow:'hidden'});
  const tb=$('div','',ed); css(tb,{height:'70px',display:'flex',alignItems:'center',gap:'12px',padding:'0 26px',borderBottom:'1px solid rgba(255,255,255,.08)',font:'500 22px Geist',color:'#8A90A3'});
  tb.innerHTML=`<i style="width:14px;height:14px;border-radius:50%;background:#FF6B6B"></i><i style="width:14px;height:14px;border-radius:50%;background:#F2C879"></i><i style="width:14px;height:14px;border-radius:50%;background:#3DDC97"></i><span style="margin-left:16px;color:#E6E9F2">${esc(b.data.file || ({cpp:'main.cpp',python:'main.py',py:'main.py',js:'main.js',java:'Main.java',go:'main.go'}[b.data.lang]||'main.cpp'))}</span>`;
  const body=$('div','mono',ed); css(body,{position:'absolute',left:0,right:0,top:'92px',font:'400 30px "Geist Mono"',lineHeight:lh+'px'});
  const rows = code.map((ln,i)=>{ const r=$('div','',body); css(r,{display:'flex',padding:'0 28px',whiteSpace:'pre',position:'relative'});
    r.innerHTML=`<span style="width:58px;color:#4A5063">${i+1}</span><span class="tx">${hiLine(ln, th)}</span>`; return r; });
  rows.forEach((r,i)=> tl.fromTo(r,{opacity:0,x:-14},{opacity:1,x:0,duration:.25,ease:'power2.out'},b.s+.3+i*.07));
  tl.fromTo(ed,{opacity:0,y:50,rotationX:14},{opacity:1,y:0,rotationX:0,duration:.7,ease:'power3.out'},b.s+.05);
  const focus=(b.data.focus||[]).map(x=>+x).filter(x=>x>=1&&x<=n).slice(0,4), notes=b.data.notes||{};
  const ts = spread(b, Math.max(1,focus.length));
  const bar=$('div','',body); css(bar,{position:'absolute',left:0,right:0,height:lh+'px',top:'0',background:`rgba(${th.glow},.16)`,borderLeft:`4px solid ${th.acc}`,opacity:0,zIndex:-1});
  focus.forEach((ln,i)=>{ tl.to(bar,{opacity:1,top:(ln-1)*lh,duration:.4,ease:'power3.inOut'},ts[i]); cue(ts[i],'tick');
    rows.forEach((r,j)=> tl.to(r,{opacity: j===ln-1 ? 1 : .38, duration:.3}, ts[i]));
    const note = notes[String(ln)]; if (note){ const bub=$('div','',rows[ln-1]); css(bub,{position:'relative',marginLeft:'22px',flexShrink:0,alignSelf:'center',lineHeight:'normal',font:'500 22px Geist',padding:'6px 14px',borderRadius:'10px',background:th.acc,color:'#fff',whiteSpace:'nowrap'});
      bub.textContent=note; tl.fromTo(bub,{opacity:0,scale:.6,x:20},{opacity:1,scale:1,x:0,duration:.4,ease:'back.out(2)'},ts[i]+.15); if (i < focus.length-1) tl.to(bub,{opacity:0,duration:.2},ts[i+1]-.1); } });
  if (focus.length) tl.to(rows,{opacity:1,duration:.4},Math.min(b.s+b.d-.6, ts[ts.length-1]+1.6));
};

/* ---------- compare (wrong vs right, A vs B) ---------- */
SC.compare = (b, sc, th) => {
  caption(sc, b, LAND ? {} : {box: Z.top});
  const L=b.data.left||{}, Rr=b.data.right||{}, art= LAND ? artboard(sc, 1200, 760) : artboard(sc, 940, 1180, {x:W*.04,y:H*.27,w:W*.92,h:H*.68});
  const ts = spread(b, 2);
  [[L,0,bad(th),'x'],[Rr,1,ok(th),'check']].forEach(([side,k0,col,ic],k)=>{ const c=$('div','card',art);
    css(c, LAND ? {position:'absolute',left:(k*620)+'px',top:'0',width:'580px',height:'760px',borderRadius:'32px',padding:'40px 40px',borderTop:`6px solid ${col}`}
                : {position:'absolute',left:'0',top:(k*610)+'px',width:'940px',height:'570px',borderRadius:'32px',padding:'40px 46px',borderLeft:`8px solid ${col}`});
    c.innerHTML=`<div style="display:flex;align-items:center;gap:18px;font:600 ${LAND?42:52}px Geist;margin-bottom:26px"><span class="badge" style="width:${LAND?58:68}px;height:${LAND?58:68}px;background:${col}">${icon(ic,LAND?32:38,'#fff',3)}</span>${esc(side.label||'')}</div>`;
    (side.items||[]).slice(0,4).forEach((it,i)=>{ const r=$('div','',c); css(r,{font:`500 ${LAND?34:44}px Geist`,lineHeight:1.3,padding:'20px 0',borderTop:`1px solid ${th.cardb}`,color:th.fg});
      r.textContent=it; tl.fromTo(r,{opacity:0,x:k?30:-30},{opacity:1,x:0,duration:.4,ease:'power3.out'},ts[k]+.3+i*.25); });
    tl.fromTo(c,{opacity:0,y:60,rotationY:k?-14:14},{opacity:1,y:0,rotationY:0,duration:.7,ease:'expo.out'},ts[k]); cue(ts[k], k?'success':'red'); });
};

/* ---------- flow / pipeline / architecture ---------- */
SC.flow = (b, sc, th) => {
  caption(sc, b);
  const nodes=(b.data.nodes||[]).slice(0,5), n=nodes.length, vertical=!LAND;
  const AW = vertical ? 900 : 1100, AH = vertical ? 200*n : 900, art=artboard(sc, AW, AH);
  const svg=svgEl(art, AW, AH), mid='ah'+Math.floor(R()*1e9); arrowHead(svg, th, mid);
  const pos = nodes.map((_,i)=> vertical ? [AW/2, 90+i*200] : [AW/2 + (i%2? 230 : -230), 110 + i*(AH-220)/Math.max(1,n-1)]);
  const ts = spread(b, n);
  nodes.forEach((lab,i)=>{ const [x,y]=pos[i]; const e=$('div','card',art);
    css(e,{position:'absolute',left:x+'px',top:y+'px',transform:'translate(-50%,-50%)',padding:'26px 40px',borderRadius:'24px',font:'600 38px Geist',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:'18px'});
    e.innerHTML=`<span class="badge" style="width:54px;height:54px;background:rgba(${th.glow},.16);color:${th.acc};font:700 26px 'Geist Mono'">${i+1}</span>${esc(lab)}`;
    tl.fromTo(e,{opacity:0,scale:.6},{opacity:1,scale:1,duration:.5,ease:'back.out(2)'},ts[i]); cue(ts[i],'row');
    if(i){ const [x0,y0]=pos[i-1]; const p=sv('path',svg,{d: vertical? `M ${x0} ${y0+46} L ${x} ${y-50}` : `M ${x0} ${y0+44} C ${x0} ${(y0+y)/2}, ${x} ${(y0+y)/2}, ${x} ${y-46}`, fill:'none', stroke:th.acc, 'stroke-width':4, 'marker-end':`url(#${mid})`});
      drawIn(p, ts[i]-.45, .45);
      const dot=$('div','',art); css(dot,{position:'absolute',width:'18px',height:'18px',borderRadius:'50%',background:th.acc,boxShadow:`0 0 24px ${th.acc}`,left:x0-9+'px',top:y0-9+'px',opacity:0});
      tl.fromTo(dot,{x:0,y:0,opacity:1},{x:x-x0,y:y-y0,opacity:0,duration:.9,ease:'power1.inOut'},ts[i]-.4); } });
};

/* ---------- array with pointers (two pointers, binary search, sliding window, sorting) ---------- */
SC.array = (b, sc, th) => {
  caption(sc, b);
  const vals=(b.data.values||[]).slice(0,10), n=vals.length, cw=LAND?104:96, gap=14, AW=n*(cw+gap)+60, art=artboard(sc, Math.max(AW,900), 560);
  const x0=(Math.max(AW,900)-n*(cw+gap)+gap)/2, cells=vals.map((v,i)=>{ const c=$('div','card',art);
    css(c,{position:'absolute',left:x0+i*(cw+gap)+'px',top:'180px',width:cw+'px',height:cw+'px',borderRadius:'20px',display:'grid',placeItems:'center',font:`600 ${cw*.4}px "Geist Mono"`});
    c.textContent=v; const ix=$('div','',art); css(ix,{position:'absolute',left:x0+i*(cw+gap)+'px',width:cw+'px',top:'180px',marginTop:cw+14+'px',textAlign:'center',font:'400 22px "Geist Mono"',color:th.mute}); ix.textContent=i;
    tl.fromTo(c,{opacity:0,y:-40},{opacity:1,y:0,duration:.4,ease:'back.out(2)'},b.s+.3+i*.05); return c; });
  const ptr={}, cx = i => x0 + i*(cw+gap) + cw/2;
  const lab=$('div','chip',art); css(lab,{position:'absolute',left:'50%',top:'40px',transform:'translateX(-50%)',fontSize:'30px',padding:'12px 26px',opacity:0});
  const ops=(b.data.ops||[]).slice(0,12), ts=spread(b, Math.max(1,ops.length));
  const tone = (t) => t==='good'? ok(th) : t==='bad'? bad(th) : th.acc;
  ops.forEach((o,k)=>{ const t=ts[k];
    if (o.op==='pointer' || o.op==='move'){ let p=ptr[o.name];
      if(!p){ p=$('div','',art); ptr[o.name]=p; const below = Object.keys(ptr).length % 2 === 0;
        css(p,{position:'absolute',top: below? 180+cw+60+'px' : '96px',width:'110px',marginLeft:'-55px',textAlign:'center',font:'600 28px "Geist Mono"',color:th.acc,opacity:0,left:cx(o.at ?? o.to ?? 0)+'px'});
        p.innerHTML = below ? `▲<br>${esc(o.name)}` : `${esc(o.name)}<br>▼`; tl.to(p,{opacity:1,duration:.3},t); }
      else tl.to(p,{left:cx(o.to ?? o.at)+'px',duration:.45,ease:'power3.inOut'},t);
      cue(t,'tick'); }
    else if (o.op==='highlight'){ [].concat(o.at).forEach(i=> cells[i] && tl.to(cells[i],{borderColor:tone(o.tone),boxShadow:`0 0 0 4px ${tone(o.tone)}55, 0 20px 50px -10px ${tone(o.tone)}88`,duration:.3},t)); cue(t,'row'); }
    else if (o.op==='dim'){ [].concat(o.at).forEach(i=> cells[i] && tl.to(cells[i],{opacity:.25,duration:.3},t)); }
    else if (o.op==='swap' && cells[o.a] && cells[o.b]){ const A=cells[o.a], Bc=cells[o.b], d=(o.b-o.a)*(cw+gap);
      tl.to(A,{x:'+='+d,y:-30,duration:.5,ease:'power2.inOut'},t); tl.to(Bc,{x:'-='+d,y:30,duration:.5,ease:'power2.inOut'},t);
      tl.to([A,Bc],{y:0,duration:.2},t+.5); cells[o.a]=Bc; cells[o.b]=A; cue(t,'row'); }
    else if (o.op==='set' && cells[o.at]){ const c=cells[o.at]; tl.to(c,{scale:1.15,duration:.15,yoyo:true,repeat:1},t); tl.call(()=>{},null,t);
      typers.push({el:c, text:String(o.value), t0:t+.1, cps:99, caret:false, hold:true}); }
    if (o.op==='label' || o.text){ tl.to(lab,{opacity:1,duration:.2},t); typers.push({el:lab, text:String(o.text||''), t0:t, cps:60, caret:false, hold:true}); }
  });
};

/* ---------- binary tree (search path, traversal) ---------- */
SC.tree_lesson = (b, sc, th) => {
  caption(sc, b);
  const vals=(b.data.nodes||[]).slice(0,15), art=artboard(sc, 1100, 760), svg=svgEl(art,1100,760), pos=[];
  vals.forEach((v,i)=>{ const d=Math.floor(Math.log2(i+1)), k=i-(2**d-1), cnt=2**d; pos[i]=[(k+.5)*1100/cnt, 90+d*190]; });
  const els=[];
  vals.forEach((v,i)=>{ if (v===null || v==='' || v===undefined) return; const [x,y]=pos[i];
    if (i){ const p=Math.floor((i-1)/2); if (vals[p]!==null && vals[p]!==undefined){ const ln=sv('line',svg,{x1:pos[p][0],y1:pos[p][1],x2:x,y2:y,stroke:th.line,'stroke-width':4}); drawIn(ln, b.s+.3+d0(i)*.2, .4);} }
    const e=$('div','badge',art); css(e,{position:'absolute',left:x-52+'px',top:y-52+'px',width:'104px',height:'104px',background:th.card,border:`3px solid ${th.cardb}`,font:'600 38px "Geist Mono"',color:th.fg,boxShadow:'0 20px 50px -20px rgba(0,0,0,.5)'});
    e.textContent=v; els[i]=e; tl.fromTo(e,{scale:0},{scale:1,duration:.4,ease:'back.out(2.4)'},b.s+.3+d0(i)*.2); });
  function d0(i){ return Math.floor(Math.log2(i+1)); }
  const path=(b.data.path||[]).filter(i=>els[i]), ts=spread(b, Math.max(1,path.length));
  path.forEach((i,k)=>{ tl.to(els[i],{borderColor:th.acc,background:`rgba(${th.glow},.18)`,scale:1.12,duration:.3},ts[k]); tl.to(els[i],{scale:1,duration:.2},ts[k]+.3); cue(ts[k],'tick');
    if (k) tl.to(els[path[k-1]],{scale:1,duration:.2},ts[k]); });
  const f=b.data.found; if (els[f]!==undefined && els[f]) { const t=ts[ts.length-1]+.4; tl.to(els[f],{background:ok(th),borderColor:ok(th),color:'#fff',duration:.3},t); cue(t,'success'); }
};

/* ---------- stack / queue ---------- */
SC.stack = (b, sc, th) => {
  caption(sc, b);
  const isQ = (b.data.kind||'stack')==='queue', art=artboard(sc, isQ?1100:700, isQ?520:900), ops=(b.data.ops||[]).slice(0,10), ts=spread(b, Math.max(1,ops.length));
  const box=$('div','',art); css(box,isQ?{position:'absolute',left:'40px',right:'40px',top:'170px',height:'180px',border:`4px solid ${th.line}`,borderLeft:'none',borderRight:'none'}
                                         :{position:'absolute',left:'170px',width:'360px',top:'60px',bottom:'40px',border:`4px solid ${th.line}`,borderTop:'none',borderRadius:'0 0 24px 24px'});
  const lab=$('div','',art); css(lab,{position:'absolute',...(isQ?{left:'40px',top:'110px'}:{left:'170px',top:'10px'}),...LBL(th)}); lab.textContent=isQ?'front ← queue ← back':'stack · top';
  const items=[];
  ops.forEach((o,k)=>{ const t=ts[k];
    if (o.push!==undefined || o.enqueue!==undefined){ const v=o.push ?? o.enqueue, e=$('div','card',art); const idx=items.length;
      css(e,isQ?{position:'absolute',top:'190px',width:'150px',height:'140px',left:(60+idx*165)+'px',display:'grid',placeItems:'center',font:'600 40px "Geist Mono"',borderRadius:'20px'}
               :{position:'absolute',left:'190px',width:'320px',height:'100px',bottom:(60+idx*112)+'px',display:'grid',placeItems:'center',font:'600 40px "Geist Mono"',borderRadius:'18px'});
      e.textContent=v; items.push(e); tl.fromTo(e,isQ?{opacity:0,x:200}:{opacity:0,y:-300},{opacity:1,x:0,y:0,duration:.5,ease:'back.out(1.6)'},t); cue(t,'row'); }
    else if ((o.pop || o.dequeue) && items.length){ const e = isQ ? items.shift() : items.pop();
      tl.to(e,isQ?{x:-260,opacity:0,duration:.45,ease:'power2.in'}:{y:-420,opacity:0,duration:.45,ease:'power2.in'},t); cue(t,'tick');
      if (isQ) items.forEach((it)=> tl.to(it,{left:'-=165',duration:.4,ease:'power2.inOut'},t+.2)); } });
};

/* ---------- memory: stack frame vs heap with pointers (C/C++ lessons) ---------- */
SC.memory = (b, sc, th) => {
  caption(sc, b);
  const st=(b.data.stack||[]).slice(0,4), hp=(b.data.heap||[]).slice(0,4), V = !LAND;
  if (V) return memoryV(b, sc, th, st, hp);
  const art=artboard(sc, 1180, 760), svg=svgEl(art,1180,760), mid='mh'+Math.floor(R()*1e9);
  arrowHead(svg, th, mid);
  [['Stack',40],['Heap',640]].forEach(([t,x])=>{ const l=$('div','',art); css(l,{position:'absolute',left:x+'px',top:'20px',...LBL(th),fontSize:'26px'}); l.textContent=t; });
  const ts=spread(b, st.length+hp.length), hpos={};
  hp.forEach((h,i)=>{ const e=$('div','card',art); const y=80+i*165; hpos[h.id||i]=[640,y+60];
    css(e,{position:'absolute',left:'640px',top:y+'px',width:'500px',height:'135px',borderRadius:'20px',padding:'18px 26px',font:'500 26px "Geist Mono"'});
    e.innerHTML=`<div style="color:${th.mute};font-size:20px">${esc(h.label||'')}</div><div style="font-size:32px;margin-top:8px">${esc(h.value||'')}</div>`;
    tl.fromTo(e,{opacity:0,x:60},{opacity:1,x:0,duration:.45,ease:'power3.out'},ts[st.length+i]); cue(ts[st.length+i],'row');
    if (h.freed){ tl.to(e,{borderColor:bad(th),background:'rgba(255,107,107,.08)',duration:.3},ts[st.length+i]+.6);
      const f=$('div','',e); css(f,{position:'absolute',right:'18px',top:'16px',font:'600 18px "Geist Mono"',color:'#fff',background:bad(th),padding:'4px 10px',borderRadius:'8px',opacity:0}); f.textContent='FREED';
      tl.to(f,{opacity:1,duration:.3},ts[st.length+i]+.6); } });
  st.forEach((s,i)=>{ const e=$('div','card',art); const y=80+i*150;
    css(e,{position:'absolute',left:'40px',top:y+'px',width:'440px',height:'120px',borderRadius:'20px',padding:'18px 26px',font:'500 26px "Geist Mono"',display:'flex',alignItems:'center',justifyContent:'space-between'});
    e.innerHTML=`<span style="color:${th.acc}">${esc(s.name||'')}</span><span>${esc(s.value||'')}</span>`;
    tl.fromTo(e,{opacity:0,x:-60},{opacity:1,x:0,duration:.45,ease:'power3.out'},ts[i]); cue(ts[i],'row');
    const tgt = s.points_to!==undefined ? hpos[s.points_to] : null;
    if (tgt){ const p=sv('path',svg,{d:`M 480 ${y+60} C 560 ${y+60}, 560 ${tgt[1]}, ${tgt[0]-6} ${tgt[1]}`,fill:'none',stroke:s.dangling?bad(th):th.acc,'stroke-width':4,'stroke-dasharray':s.dangling?'10 8':'none','marker-end':`url(#${mid})`});
      const tt = Math.max(ts[i], ts[st.length + Math.max(0, hp.findIndex(h=>(h.id??'')===s.points_to))]) + .3; drawIn(p, tt, .6); } });
};

function memoryV(b, sc, th, st, hp){
  const art=artboard(sc, 880, 1200, {x:W*.06,y:H*.29,w:W*.88,h:H*.66}), svg=svgEl(art,880,1200), mid='mv'+Math.floor(R()*1e9); arrowHead(svg, th, mid);
  [['Stack',0],['Heap',640]].forEach(([t,y])=>{ const l=$('div','',art); css(l,{position:'absolute',left:'0',top:y+'px',...LBL(th),fontSize:'30px'}); l.textContent=t; });
  const ts=spread(b, st.length+hp.length), hpos={};
  st.forEach((s0,i)=>{ const e=$('div','card',art); const x=i*440; css(e,{position:'absolute',left:x+'px',top:'60px',width:'420px',height:'150px',borderRadius:'22px',padding:'22px 28px',font:'500 34px "Geist Mono"'});
    e.innerHTML=`<div style="color:${th.acc}">${esc(s0.name||'')}</div><div style="margin-top:10px">${esc(s0.value||'')}</div>`; e.dataset.cx = x+210;
    tl.fromTo(e,{opacity:0,y:-40},{opacity:1,y:0,duration:.45,ease:'power3.out'},ts[i]); cue(ts[i],'row'); });
  hp.forEach((h,i)=>{ const e=$('div','card',art); const y=700+i*190; hpos[h.id||i]=[440,y];
    css(e,{position:'absolute',left:'0',right:'0',top:y+'px',height:'160px',borderRadius:'22px',padding:'22px 30px',font:'500 34px "Geist Mono"'});
    e.innerHTML=`<div style="color:${th.mute};font-size:26px">${esc(h.label||'')}</div><div style="font-size:42px;margin-top:10px">${esc(h.value||'')}</div>`;
    const t=ts[st.length+i]; tl.fromTo(e,{opacity:0,y:40},{opacity:1,y:0,duration:.45,ease:'power3.out'},t); cue(t,'row');
    if (h.freed){ tl.to(e,{borderColor:bad(th),background:'rgba(255,107,107,.08)',duration:.3},t+.6); const f=$('div','',e);
      css(f,{position:'absolute',right:'24px',top:'22px',font:'600 24px "Geist Mono"',color:'#fff',background:bad(th),padding:'6px 14px',borderRadius:'10px',opacity:0}); f.textContent='FREED'; tl.to(f,{opacity:1,duration:.3},t+.6); } });
  st.forEach((s0,i)=>{ const tgt = s0.points_to!==undefined ? hpos[s0.points_to] : null; if (!tgt) return; const x=i*440+210;
    const p=sv('path',svg,{d:`M ${x} 210 C ${x} 450, ${tgt[0]} 460, ${tgt[0]} ${tgt[1]-8}`,fill:'none',stroke:s0.dangling?bad(th):th.acc,'stroke-width':5,'marker-end':`url(#${mid})`});
    drawIn(p, Math.max(ts[i], ts[ts.length-1]) + .3, .6); });
}

/* ---------- Big-O growth chart ---------- */
SC.bigo = (b, sc, th) => {
  caption(sc, b);
  const art=artboard(sc, 1000, 760), svg=svgEl(art,1000,760), X0=90, Y0=680, Wc=860, Hc=600;
  sv('path',svg,{d:`M ${X0} ${Y0-Hc} L ${X0} ${Y0} L ${X0+Wc} ${Y0}`,fill:'none',stroke:th.line,'stroke-width':3});
  const ax=$('div','',art); css(ax,{position:'absolute',left:X0+Wc-160+'px',top:Y0+16+'px',...LBL(th)}); ax.textContent='input size n';
  const ay=$('div','',art); css(ay,{position:'absolute',left:'0',top:Y0-Hc-40+'px',...LBL(th)}); ay.textContent='time';
  const F={'1':n=>1,'log n':n=>Math.log2(n+1)*1.4,'n':n=>n,'n log n':n=>n*Math.log2(n+1)/3.2,'n^2':n=>n*n/9,'n²':n=>n*n/9,'2^n':n=>Math.pow(2,n/2.2)};
  const labs=[]; const curves=(b.data.curves||['1','log n','n','n log n','n^2']).filter(c=>F[c]).slice(0,5), hl=b.data.highlight, ts=spread(b, curves.length);
  curves.forEach((c,i)=>{ const pts=[]; for(let k=0;k<=30;k++){ const n=k; const v=Math.min(Hc, F[c](n)/30*Hc*.95+ (c==='1'?30:0)); pts.push(`${X0+k/30*Wc} ${Y0-v}`); }
    const isH = c===hl, col = isH ? th.acc : (i%2? th.mute : th.fg);
    const p=sv('path',svg,{d:'M '+pts.join(' L '),fill:'none',stroke:col,'stroke-width':isH?7:3.5,'stroke-linecap':'round',opacity:isH?1:.65}); drawIn(p, ts[i], .9);
    const P=pts.map(q=>q.split(' ').map(Number)), last=P[P.length-1], hit=P.findIndex(q=>q[1]<=Y0-Hc+0.5); const l=$('div','',art);
    const sat = hit>=0 && hit<P.length-2;                 // curve runs off the top: label it where it leaves the chart
    css(l,{position:'absolute',font:`600 ${isH?36:28}px "Geist Mono"`,color:col,whiteSpace:'nowrap',
      background: isH ? `rgba(${th.glow},.14)` : 'transparent', padding: isH ? '4px 12px' : '0', borderRadius:'10px'}); l.textContent='O('+c+')';
    if (sat) css(l,{right:1000-P[hit][0]+16+'px',top:Y0-Hc-(isH?52:44)+'px'});
    else { css(l,{right:'40px'}); labs.push([l,last[1]-(isH?48:40)]); }
    tl.fromTo(l,{opacity:0},{opacity:1,duration:.3},ts[i]+.7); cue(ts[i],'tick'); });
  labs.sort((a,b)=>a[1]-b[1]); let prev=-1e9;             // keep labels on the right edge from overlapping
  labs.forEach(([l,y])=>{ y=Math.max(y,prev+46,0); prev=y; l.style.top=y+'px'; });
};

/* ---------- quiz ---------- */
SC.quiz = (b, sc, th) => {
  const q=$('div','',sc); const box=LAND?{x:W*.1,y:H*.1,w:W*.8,h:H*.24}:{x:W*.07,y:H*.12,w:W*.86,h:H*.2};
  css(q,{position:'absolute',left:box.x+'px',top:box.y+'px',width:box.w+'px',height:box.h+'px',display:'flex',alignItems:'center',justifyContent:'center',textAlign:'center',font:`600 ${LAND?64:58}px Geist`,letterSpacing:'-.03em',lineHeight:1.1});
  q.innerHTML=`<div class="chunk" style="position:static;justify-content:center">${esc(b.data.question||'')}</div>`; FITS.push({el:q.firstChild, box, size:LAND?64:58});
  const tag=$('div','chip',sc); css(tag,{position:'absolute',left:'50%',top:(box.y-60)+'px',transform:'translateX(-50%)',fontSize:'24px'}); tag.textContent='Quick check';
  tl.fromTo([tag,q],{opacity:0,y:30},{opacity:1,y:0,duration:.6,stagger:.1,ease:'power3.out'},b.s+.1);
  const opts=(b.data.options||[]).slice(0,4), art=artboard(sc, 1000, opts.length*150, LAND?{x:W*.2,y:H*.4,w:W*.6,h:H*.52}:{x:W*.06,y:H*.38,w:W*.88,h:H*.46});
  const els=opts.map((o,i)=>{ const e=$('div','card',art); css(e,{position:'absolute',left:0,right:0,top:i*150+'px',height:'124px',borderRadius:'24px',display:'flex',alignItems:'center',gap:'26px',padding:'0 34px',font:'500 38px Geist'});
    e.innerHTML=`<span class="badge" style="width:62px;height:62px;border:2px solid ${th.cardb};font:600 30px 'Geist Mono';color:${th.mute}">${'ABCD'[i]}</span><span>${esc(o)}</span>`;
    tl.fromTo(e,{opacity:0,x:60},{opacity:1,x:0,duration:.45,ease:'power3.out'},b.s+.8+i*.25); return e; });
  const ans=+b.data.answer||0, tA = Math.max(b.s+b.d-1.6, lastWordT(b)+.2);
  const cd=$('div','',sc); css(cd,{position:'absolute',right:LAND?W*.08+'px':'60px',top:(box.y-66)+'px',font:'600 34px "Geist Mono"',color:th.acc});
  [['3',2.4],['2',1.6],['1',.8],['',0]].forEach(([x,d])=> typers.push({el:cd, text:x, t0:tA-d, cps:99, hold:true}));
  els.forEach((e,i)=> tl.to(e, i===ans ? {borderColor:ok(th),background:`${ok(th)}22`,scale:1.04,duration:.35} : {opacity:.35,duration:.35}, tA));
  if (els[ans]) { const bdg=els[ans].querySelector('.badge'); tl.to(bdg,{background:ok(th),color:'#fff',borderColor:ok(th),duration:.3},tA); } cue(tA,'success');
};

/* ---------- recap ---------- */
SC.recap = (b, sc, th) => {
  caption(sc, b, {box: Z.top, size: LAND?60:54, align:'center'});
  const RH = LAND ? 140 : 170, pts=(b.data.points||[]).slice(0,4), art=artboard(sc, LAND?1000:860, pts.length*RH, LAND?{x:W*.2,y:H*.32,w:W*.6,h:H*.58}:{x:W*.06,y:H*.32,w:W*.88,h:H*.5}), ts=spread(b, pts.length);
  pts.forEach((p,i)=>{ const e=$('div','',art); css(e,{position:'absolute',left:0,right:0,top:i*RH+'px',display:'flex',alignItems:'center',gap:'26px',font:`500 ${LAND?42:52}px Geist`});
    e.innerHTML=`<span class="badge" style="width:60px;height:60px;background:${ok(th)}">${icon('check',34,'#fff',3)}</span><span>${esc(p)}</span>`;
    tl.fromTo(e,{opacity:0,x:-50},{opacity:1,x:0,duration:.45,ease:'power3.out'},ts[i]); cue(ts[i],'success'); });
};

/* ---------- follow (end card) ---------- */
SC.follow = (b, sc, th) => {
  deco(sc, th, b, 'dots');
  const tile=$('div','badge',sc); const ts=LAND?220:210, cy=H*(LAND?.36:.36);
  css(tile,{position:'absolute',width:ts+'px',height:ts+'px',left:W/2-ts/2+'px',top:cy-ts/2+'px',borderRadius:ts*.26+'px',background:th===TH.dark?'#12141C':'#fff',border:`1px solid ${th.cardb}`,boxShadow:`0 40px 120px -20px rgba(${th.glow},.6)`});
  tile.innerHTML = logo(ts*.66, th.acc, th.fg); tl.fromTo(tile,{scale:0,rotation:-25},{scale:1,rotation:0,duration:.8,ease:'back.out(1.8)'},b.s+.1); cue(b.s+.15,'pop');
  const nm=$('div','',sc); css(nm,{position:'absolute',left:0,right:0,top:cy+ts/2+50+'px',textAlign:'center',font:`600 ${LAND?92:84}px Geist`,letterSpacing:'-.04em'}); nm.textContent=B.name||'';
  const hd=$('div','',sc); css(hd,{position:'absolute',left:0,right:0,top:cy+ts/2+(LAND?160:155)+'px',textAlign:'center',font:'500 40px "Geist Mono"',color:th.acc}); hd.textContent=(B.handles&&B.handles.instagram)||'';
  tl.fromTo([nm,hd],{opacity:0,y:30,filter:'blur(12px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.7,stagger:.12,ease:'power3.out'},b.s+.5);
  const box = LAND?{x:W*.15,y:H*.78,w:W*.7,h:H*.14}:{x:W*.08,y:H*.74,w:W*.84,h:H*.14};
  textBlock(sc, b.chunks, {box, size:LAND?52:50, align:'center', color:'var(--mute)'});
  const btn=$('div','pill',sc); css(btn,{position:'absolute',left:'50%',top:(LAND?H*.62:H*.62)+'px',transform:'translateX(-50%)',background:th.fg,color:th.bg,fontSize:'38px',fontWeight:600,padding:'22px 46px'});
  btn.innerHTML=`${icon('plus',34,th.bg,3)} Follow`; tl.fromTo(btn,{opacity:0,scale:.7},{opacity:1,scale:1,duration:.5,ease:'back.out(2)'},b.s+1.1);
  const cur=makeCursor(sc, th); css(cur,{left:W*.8+'px',top:H*.9+'px'}); tl.to(cur,{left:W/2+40+'px',top:(H*.62+40)+'px',duration:.8,ease:'power3.inOut'},b.s+1.3);
  tl.to(btn,{scale:.92,duration:.1,yoyo:true,repeat:1},b.s+2.15); tl.to(btn,{background:th.acc,color:'#fff',duration:.2},b.s+2.2); cue(b.s+2.15,'cta');
  typers.push({el:btn, text:'✓ Following', t0:b.s+2.25, cps:99, hold:true});
};
