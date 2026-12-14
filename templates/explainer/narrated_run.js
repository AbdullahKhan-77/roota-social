/* Assembles the film from S.beats: scene per beat, backgrounds, transitions, grain, fitting and seeking. */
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
