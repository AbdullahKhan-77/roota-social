/* 3D story engine for the Dex episodes.
   Reusable toon sets (devroom, office, serverroom, cafe, stage), the recurring cast (assets/3d/cast.glb),
   a camera director, speech bubbles, live screens, pops and packets. The 2D story engine (story.js) runs on top:
   whenever it shows teaching visuals (arrays, code, tables) the 3D picture dims behind them.

   3D ops (all carry "who" or no id, so the 2D engine ignores them):
     {"op":"scene","set":"devroom|office|serverroom|cafe|stage","time":"day|night"}
     {"op":"cast","who":"dex","at":"desk","sit":true,"pose":"type","face":"camera|screen|left|right|<who>"}
     {"op":"shot","type":"wide|medium|close|over|screen|two|top|board|rack","on":"dex","with":"maya","move":"push|pull|orbit|still"}
     {"op":"act","who":"dex","do":"wave|point|explain|think|shrug|shocked|happy|sad|type|facepalm|cross|phone|idle"}
     {"op":"say","who":"maya","text":"Try binary search."}      speech bubble + talking mouth
     {"op":"walk","who":"dex","to":"board"}    {"op":"look","who":"dex","at":"maya|camera|screen"}
     {"op":"stand","who":"dex"}   {"op":"leave","who":"vex"}
     {"op":"screen","name":"main|main2|board|menu|big","lines":["..."],"tone":"ok|error|code|title"}
     {"op":"rack","state":"error|ok","unit":3}   {"op":"pop","text":"500 ms","tone":"bad|good|focus","at":"top|center"}
     {"op":"label","on":"rack|dex|main","text":"API server"}   {"op":"packet","from":"dex","to":"rack","label":"GET /"}
*/
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { loadCast, outlineMat, GRAD } from '/templates/explainer/cast3d.js';

const W = window.W || 1080, H = window.H || 1920;
const canvas = document.getElementById('gl3d');
const renderer = new THREE.WebGLRenderer({canvas, antialias:true, preserveDrawingBuffer:true});
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#0b1020'); scene.fog = new THREE.Fog('#0b1020', 16, 40);
const cam = new THREE.PerspectiveCamera(36, W/H, 0.05, 200);
const tl = gsap.timeline({paused:true});
const grad = GRAD(THREE), OUT = outlineMat(THREE, 0.016);
const D = Math.PI/180;
const toonCache = new Map();
const toon = (c) => { if (!toonCache.has(c)) toonCache.set(c, new THREE.MeshToonMaterial({color:c, gradientMap:grad})); return toonCache.get(c); };
function mesh(geo, color, parent, {outline=true, shadow=true}={}){ const m = new THREE.Mesh(geo, typeof color==='string' ? toon(color) : color);
  m.castShadow = shadow; m.receiveShadow = true; parent.add(m); if (outline){ const o = new THREE.Mesh(geo, OUT); m.add(o); } return m; }
const box = (w,h,d,r=0.04) => new RoundedBoxGeometry(w,h,d,2,Math.min(r, w/2-0.001, h/2-0.001, d/2-0.001));
const at = (m, x, y, z) => { m.position.set(x, y, z); return m; };

/* ---------------- screens: canvas textures that can show logs, code, errors or a title ---------------- */
const SCREENS = {};
function makeScreen(name, parent, w, h, pos, rotY=0, glow=true){
  const cv = document.createElement('canvas'); cv.width = 768; cv.height = Math.round(768*h/w); const cx = cv.getContext('2d');
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({map:tex, toneMapped:false}));
  m.position.copy(pos); m.rotation.y = rotY; parent.add(m);
  const light = glow ? new THREE.PointLight('#7fb0ff', 3, 3.5, 1.6) : null;
  if (light){ light.position.copy(pos).add(new THREE.Vector3(Math.sin(rotY)*0.6, 0, Math.cos(rotY)*0.6)); parent.add(light); }
  const s = {name, cv, cx, tex, mesh:m, light, keys:[], cur:null};
  s.draw = (st) => { const {lines=[], tone='ok'} = st || {}; const W2 = cv.width, H2 = cv.height;
    const bg = {ok:'#0d1424', code:'#0e1118', error:'#3a0b10', title:'#101624', good:'#0b2a1c', board:'#e6e2d6'}[tone] || '#0d1424';
    cx.fillStyle = bg; cx.fillRect(0, 0, W2, H2);
    if (tone === 'board'){ cx.strokeStyle = '#c9c4b8'; cx.lineWidth = 10; cx.strokeRect(5, 5, W2-10, H2-10); }
    if (tone === 'title' || tone === 'board'){ const fs = Math.min(110, W2/Math.max(6, Math.max(...lines.map(l=>l.length)) * 0.62));
      cx.font = `700 ${fs}px Geist, sans-serif`; cx.textAlign = 'center'; cx.textBaseline = 'middle';
      lines.forEach((l, i) => { cx.fillStyle = tone==='board' ? (i ? '#2f5bd8' : '#1b1e25') : (i ? '#9fd0ff' : '#ffffff');
        cx.fillText(l, W2/2, H2/2 + (i - (lines.length-1)/2) * fs * 1.25); }); cx.textAlign = 'left'; }
    else { const fs = Math.min(40, (H2-40)/Math.max(6, lines.length)/1.35); cx.font = `500 ${fs}px "Geist Mono", monospace`; cx.textBaseline = 'alphabetic';
      lines.forEach((l, i) => { cx.fillStyle = tone==='error' ? (i===0 ? '#ffb3b3' : '#ff6b6b') : tone==='good' ? '#7ee2b8' : tone==='code' ? (l.trim().startsWith('#')||l.trim().startsWith('//') ? '#7e8391' : '#e6e9f2') : (i%2 ? '#7ee2b8' : '#9fd0ff');
        cx.fillText(l, 28, 50 + i * fs * 1.35); }); }
    tex.needsUpdate = true;
    if (light) light.color.set(tone==='error' ? '#ff4050' : tone==='good' ? '#5dffb0' : '#7fb0ff'); };
  s.set = (t, st) => s.keys.push([t, st]);
  s.apply = (t) => { let cur = s.keys[0] ? s.keys[0][1] : null; for (const [tt, st] of s.keys) if (tt <= t) cur = st; if (cur !== s.cur){ s.cur = cur; s.draw(cur || {}); } };
  SCREENS[name] = s; return s;
}

/* ---------------- sets ---------------- */
const SETS = {}; let setIndex = 0;
function newSet(name){ const g = new THREE.Group(); g.position.set(setIndex++ * 60, 0, 0); scene.add(g); return {name, g, marks:{}, center:new THREE.Vector3(0,1.6,0)}; }
function mark(set, k, x, z, face=0, sit=false){ set.marks[k] = {pos:new THREE.Vector3(x,0,z).add(set.g.position), face, sit}; }
function room(set, wall, floor, side){ const g = set.g;
  mesh(new THREE.BoxGeometry(16,0.2,14), floor, g, {outline:false}).position.set(0,-0.1,0);
  mesh(new THREE.BoxGeometry(16,9,0.2), wall, g, {outline:false}).position.set(0,4.5,-4);
  mesh(new THREE.BoxGeometry(0.2,9,14), side||wall, g, {outline:false}).position.set(-6,4.5,0);
  mesh(new THREE.BoxGeometry(0.2,9,14), side||wall, g, {outline:false}).position.set(6.5,4.5,0); }
function desk(g, x, z, color='#8a6a4a'){ mesh(box(3.0,0.14,1.4), color, g).position.set(x,1.5,z);
  [[-1.35,-0.6],[1.35,-0.6],[-1.35,0.6],[1.35,0.6]].forEach(([dx,dz])=> mesh(new THREE.BoxGeometry(0.1,1.5,0.1), color, g).position.set(x+dx,0.75,z+dz)); }
function chair(g, x, z){ mesh(box(0.95,0.12,0.95), '#2c3346', g).position.set(x,0.95,z); mesh(box(0.95,1.05,0.12), '#2c3346', g).position.set(x,1.5,z+0.46);
  mesh(new THREE.CylinderGeometry(0.06,0.06,0.9,8), '#1c2232', g).position.set(x,0.45,z); }
function workstation(set, name, x, z, side, color='#8a6a4a'){   /* side -1: monitor on the left, person faces -x */
  const g = set.g, mx = x + side*0.55;
  mesh(box(1.4,0.14,2.8), color, g).position.set(x,1.5,z);
  [[-0.6,-1.25],[0.6,-1.25],[-0.6,1.25],[0.6,1.25]].forEach(([dx,dz])=> mesh(new THREE.BoxGeometry(0.1,1.5,0.1), color, g).position.set(x+dx,0.75,z+dz));
  const mon = new THREE.Group(); mon.position.set(mx, 0, z); mon.rotation.y = side < 0 ? Math.PI/2 : -Math.PI/2; g.add(mon);
  mesh(box(1.7,1.05,0.08), '#1c2130', mon).position.set(0,2.25,0); mesh(new THREE.BoxGeometry(0.12,0.55,0.12), '#1c2130', mon).position.set(0,1.8,-0.05);
  mesh(box(0.6,0.05,0.4), '#1c2130', mon).position.set(0,1.59,-0.05);
  mesh(box(0.5,0.04,1.2), '#2b3040', g).position.set(x - side*0.15,1.59,z);            // keyboard
  const sc = makeScreen(name, mon, 1.56, 0.92, new THREE.Vector3(0,2.25,0.045));
  const cx = x - side*1.25; mesh(box(0.95,0.12,0.95), '#2c3346', g).position.set(cx,0.95,z); mesh(box(0.12,1.05,0.95), '#2c3346', g).position.set(cx - side*0.46,1.5,z);
  mesh(new THREE.CylinderGeometry(0.06,0.06,0.9,8), '#1c2232', g).position.set(cx,0.45,z);
  return {screen:sc, seat:{x:cx - side*0.05, z, face: side < 0 ? -Math.PI/2 : Math.PI/2}}; }
function monitor(set, name, x, z){ const g = set.g; mesh(box(1.7,1.05,0.08), '#1c2130', g).position.set(x,2.25,z);
  mesh(new THREE.BoxGeometry(0.12,0.55,0.12), '#1c2130', g).position.set(x,1.8,z+0.05); mesh(box(0.6,0.05,0.4), '#1c2130', g).position.set(x,1.59,z+0.05);
  return makeScreen(name, g, 1.56, 0.92, new THREE.Vector3(x,2.25,z+0.045)); }
function plant(g, x, z){ mesh(new THREE.CylinderGeometry(0.28,0.22,0.55,16), '#c96f4a', g).position.set(x,0.28,z);
  [[0,1.0,0,0.42],[0.2,1.25,0.1,0.3],[-0.18,1.2,-0.05,0.32]].forEach(([dx,y,dz,r])=> mesh(new THREE.SphereGeometry(r,16,12), '#4fae6a', g).position.set(x+dx,y,z+dz)); }

function buildDevroom(){ const s = newSet('devroom'), g = s.g; room(s, '#2a3550', '#3a4258', '#263048');
  const win = new THREE.Mesh(new THREE.PlaneGeometry(2.8,2.2), new THREE.MeshBasicMaterial({color:'#7fa6ff'})); win.position.set(-2.6,5.0,-3.88); g.add(win);
  mesh(new THREE.BoxGeometry(3,0.12,0.1), '#1b2235', g).position.set(-2.6,5.0,-3.85); mesh(new THREE.BoxGeometry(0.12,2.4,0.1), '#1b2235', g).position.set(-2.6,5.0,-3.85);
  for (let i=0;i<14;i++){ const st = new THREE.Mesh(new THREE.SphereGeometry(0.03,6,6), new THREE.MeshBasicMaterial({color:'#ffffff'})); st.position.set(-3.8+Math.random()*2.4, 4.0+Math.random()*2, -3.86); g.add(st); }
  const ws = workstation(s, 'main', -1.9, -1.2, -1); s.screen = ws.screen;
  mesh(new THREE.CylinderGeometry(0.12,0.11,0.26,16), '#e9e4da', g).position.set(-1.7,1.7,-2.2);
  mesh(box(1.6,0.1,0.5), '#5a4636', g).position.set(3.4,2.8,-3.7);
  ['#e2675f','#5b8cff','#e9a93b','#4fbf7c','#8e74e8'].forEach((c,i)=> mesh(box(0.18,0.55+(i%2)*0.12,0.4,0.02), c, g).position.set(2.8+i*0.24,3.15+(i%2)*0.06,-3.7));
  plant(g, 4.4, -2.8);
  s.lamp = new THREE.PointLight('#ffcf8a', 7, 9, 1.6); s.lamp.position.set(1.2,5.5,0.5); g.add(s.lamp);
  s.light = {bg:'#0b1020', hemi:['#6f86c9','#1a1f33',0.95], key:['#9db8ff',2.0], keyPos:[-5,9,4], exposure:1.1};
  mark(s,'desk',ws.seat.x,ws.seat.z,ws.seat.face,true); mark(s,'center',1.2,-0.2,0); mark(s,'left',-2.3,1.5,0.3); mark(s,'right',2.6,0.6,-0.4); mark(s,'front',0.4,2.0,0); mark(s,'door',4.4,2.4,-0.9); mark(s,'stand',1.2,-0.6,-0.5);
  s.center.set(0.1,1.8,-0.3).add(g.position); SETS.devroom = s; return s; }

function buildOffice(){ const s = newSet('office'), g = s.g; room(s, '#b9c3d1', '#a8957c', '#aeb8c7');
  for (let i=0;i<3;i++){ const w = new THREE.Mesh(new THREE.PlaneGeometry(1.9,3.2), new THREE.MeshBasicMaterial({color:'#a9d4ff'})); w.position.set(-5.9,4.2,-2.6+i*2.3); w.rotation.y = Math.PI/2; g.add(w); }
  mesh(box(4.6,2.6,0.1), '#d9d5ca', g).position.set(0.4,4.3,-3.86); s.board = makeScreen('board', g, 4.4, 2.4, new THREE.Vector3(0.4,4.3,-3.8), 0, false);
  mesh(box(4.7,0.1,0.18), '#9aa0ac', g).position.set(0.4,2.95,-3.8);
  const w1 = workstation(s, 'main', -2.1, -0.6, -1, '#e2dccf'); s.screen = w1.screen;
  const w2 = workstation(s, 'main2', 2.7, -0.6, 1, '#e2dccf');
  plant(g, 5.4, -3.0); plant(g, -5.2, 3.0);
  for (let i=0;i<3;i++){ mesh(new THREE.CylinderGeometry(0.5,0.5,0.08,24), '#ffffff', g, {outline:false, shadow:false}).position.set(-3+i*3,8.6,0); }
  s.light = {bg:'#9fb0c6', hemi:['#f4f6ff','#6a7388',1.15], key:['#fff1d6',2.1], keyPos:[-6,10,6], exposure:0.92};
  mark(s,'desk',w1.seat.x,w1.seat.z,w1.seat.face,true); mark(s,'desk2',w2.seat.x,w2.seat.z,w2.seat.face,true); mark(s,'board',-1.9,-2.7,0.35); mark(s,'board2',2.5,-2.7,-0.35);
  mark(s,'center',1.1,-0.1,0); mark(s,'left',-2.3,1.5,0.3); mark(s,'right',2.6,0.8,-0.3); mark(s,'front',0.4,2.2,0); mark(s,'door',4.8,2.6,-0.9);
  s.center.set(0.3,1.9,-0.4).add(g.position); SETS.office = s; return s; }

function buildServerroom(){ const s = newSet('serverroom'), g = s.g; room(s, '#161c2c', '#1f2638', '#141a28');
  s.leds = []; s.units = [];
  const rack = (x, z, rot, special) => { const r = new THREE.Group(); r.position.set(x,0,z); r.rotation.y = rot; g.add(r);
    const body = mesh(box(1.4,3.8,1.1,0.05), '#1c2232', r); body.position.set(0,1.9,0);
    for (let i=0;i<6;i++){ const u = mesh(box(1.2,0.44,0.06,0.02), '#2b3449', r); u.position.set(0,0.6+i*0.55,0.56);
      if (special) s.units.push(u);
      for (let k=0;k<3;k++){ const led = new THREE.Mesh(new THREE.SphereGeometry(0.04,8,8), new THREE.MeshBasicMaterial({color:'#4dff9a', toneMapped:false})); led.position.set(0.3+k*0.11,0.6+i*0.55,0.6); r.add(led); s.leds.push({led, special, i}); } }
    return r; };
  [-3.4,-1.6].forEach(z=>{ rack(-4.6, z, Math.PI/2); rack(4.9, z, -Math.PI/2); });
  [1.2].forEach(z=>{ rack(-4.6, z, Math.PI/2); rack(4.9, z, -Math.PI/2); });
  s.rack = rack(0.3, -2.9, 0, true);
  const glow = new THREE.PointLight('#4fd8ff', 6, 10, 1.5); glow.position.set(0,6,0); g.add(glow);
  s.light = {bg:'#070b14', hemi:['#4a6aa8','#0a0e18',0.8], key:['#7fb0ff',1.5], keyPos:[3,10,5], exposure:1.15};
  mark(s,'rack',-1.3,-1.4,0.7); mark(s,'center',0,1.6,0); mark(s,'left',-2.2,1.2,0.3); mark(s,'right',2.4,1.2,-0.3); mark(s,'door',0,4.5,Math.PI);
  s.center.set(0,2.0,-1).add(g.position); SETS.serverroom = s; return s; }

function buildCafe(){ const s = newSet('cafe'), g = s.g; room(s, '#5a3e2e', '#8a6648', '#4e3526');
  mesh(box(6,1.6,1.2), '#7a4f34', g).position.set(0,0.8,-2.4); mesh(box(6.2,0.14,1.4), '#e9e4da', g).position.set(0,1.66,-2.4);
  mesh(box(1.0,1.2,0.8), '#2b2f38', g).position.set(-1.8,2.3,-2.5); mesh(new THREE.CylinderGeometry(0.15,0.15,0.3,16), '#e9e4da', g).position.set(-1.8,1.9,-2.1);
  s.board = makeScreen('menu', g, 4.2, 2.0, new THREE.Vector3(0.6,5.0,-3.85), 0, false);
  mesh(box(4.4,2.2,0.1), '#2b211a', g).position.set(0.6,5.0,-3.9);
  monitor(s, 'pos', 1.6, -2.4);
  for (let i=0;i<3;i++){ const l = new THREE.PointLight('#ffc27a', 4, 6, 1.6); l.position.set(-2+i*2,5.2,-1.2); g.add(l);
    mesh(new THREE.ConeGeometry(0.4,0.45,16,1,true), '#2b211a', g).position.set(-2+i*2,6.0,-1.2); }
  [[3.6,1.2],[-3.8,1.6]].forEach(([x,z])=>{ mesh(new THREE.CylinderGeometry(0.8,0.8,0.08,24), '#e9e4da', g).position.set(x,1.4,z); mesh(new THREE.CylinderGeometry(0.08,0.08,1.4,8), '#2b211a', g).position.set(x,0.7,z); });
  plant(g, 5.4, -3.0);
  s.light = {bg:'#24160f', hemi:['#ffd9b0','#3a2a20',1.1], key:['#ffd6a0',1.8], keyPos:[-4,10,6], exposure:1.1};
  mark(s,'counter',0,-3.15,0); mark(s,'line1',0,-1.2,Math.PI); mark(s,'line2',0,0.3,Math.PI); mark(s,'line3',0,1.8,Math.PI); mark(s,'line4',0,3.3,Math.PI);
  mark(s,'table',3.6,2.4,-0.6); mark(s,'center',0,1.8,0); mark(s,'left',-2.4,1.8,0.3); mark(s,'right',2.4,1.8,-0.3); mark(s,'door',5.2,3.4,-1.2);
  s.center.set(0,2.0,-0.6).add(g.position); SETS.cafe = s; return s; }

function buildStage(){ const s = newSet('stage'), g = s.g;
  const fl = new THREE.Mesh(new THREE.CircleGeometry(14,64), toon('#151a26')); fl.rotation.x = -Math.PI/2; fl.receiveShadow = true; g.add(fl);
  const ring = new THREE.Mesh(new THREE.RingGeometry(3.2,3.35,64), new THREE.MeshBasicMaterial({color:'#F2B84B', toneMapped:false})); ring.rotation.x = -Math.PI/2; ring.position.y = 0.01; g.add(ring);
  mesh(box(6.4,3.8,0.12), '#0f131c', g).position.set(0,4.4,-4.2); s.board = makeScreen('big', g, 6.1, 3.5, new THREE.Vector3(0,4.4,-4.13), 0, true);
  s.light = {bg:'#0c0e12', hemi:['#8a96b8','#0c0e12',0.9], key:['#ffffff',1.9], keyPos:[4,10,7], exposure:1.1};
  mark(s,'center',0,0.6,0); mark(s,'left',-2.6,0.4,0.35); mark(s,'right',2.6,0.4,-0.35); mark(s,'board',-3.6,-2.8,0.5);
  s.center.set(0,2.2,-1).add(g.position); SETS.stage = s; return s; }

const BUILD = {devroom:buildDevroom, office:buildOffice, serverroom:buildServerroom, cafe:buildCafe, stage:buildStage};

/* ---------------- lights ---------------- */
const hemi = new THREE.HemisphereLight('#6f86c9','#1a1f33',0.9); scene.add(hemi);
const key = new THREE.DirectionalLight('#9db8ff', 2); key.castShadow = true; key.shadow.mapSize.set(2048,2048);
key.shadow.bias = -0.0006; key.shadow.normalBias = 0.03; Object.assign(key.shadow.camera, {left:-9,right:9,top:9,bottom:-9,near:0.5,far:40}); scene.add(key); scene.add(key.target);
const rim = new THREE.DirectionalLight('#9fc0ff', 1.3); scene.add(rim); scene.add(rim.target);

/* ---------------- overlay: bubbles, pops, labels ---------------- */
const ov = document.getElementById('ov3d');
function el(cls, html){ const e = document.createElement('div'); e.className = cls; if (html !== undefined) e.innerHTML = html; ov.appendChild(e); return e; }
const anchors = [];   // {el, get:()=>Vector3, dy}

export async function start(S){
  const cast = await loadCast(THREE, GLTFLoader);
  const people = {};
  const getP = (who) => { who = String(who||'dex').toLowerCase(); if (!people[who]){ const p = cast.get(who); if (!p) return null;
      scene.add(p.root); p.root.visible = false; p.st = {pos:new THREE.Vector3(0,0,0), face:0, sit:false, set:null}; people[who] = p;
      p.own(tl); p.blinks(tl, 0, S.total, who.length*7); p.breathe(tl, 0, S.total); } return people[who]; };
  const ops = [];
  (S.beats||[]).forEach(b => (b.ops||[]).forEach(o => ops.push(o)));
  ops.sort((a,b)=> a.t - b.t);
  /* which sets are needed */
  const used = new Set(ops.filter(o=>o.op==='scene').map(o=>o.set in BUILD ? o.set : 'devroom')); if (!used.size) used.add('devroom');
  used.forEach(n => BUILD[n]());
  let cur = SETS[[...used][0]];
  const visibleUntil = new Map();
  const headPos = (p) => p.root.position.clone().add(new THREE.Vector3(0, p.st.sit ? 2.1 : 2.5, 0));
  const chestPos = (p) => p.root.position.clone().add(new THREE.Vector3(0, p.st.sit ? 1.5 : 1.9, 0));
  const facing = (ang) => new THREE.Vector3(Math.sin(ang), 0, Math.cos(ang));
  const target = (on) => { if (!on) return cur.center.clone();
    const p = people[String(on).toLowerCase()]; if (p) return chestPos(p);
    if (on==='rack' && cur.rack){ const v = new THREE.Vector3(); cur.rack.getWorldPosition(v); return v.add(new THREE.Vector3(0,2,0)); }
    const sc = SCREENS[on] || (on==='screen' && cur.screen) || (on==='board' && cur.board); if (sc){ const v = new THREE.Vector3(); sc.mesh.getWorldPosition(v); return v; }
    const m = cur.marks[on]; if (m) return m.pos.clone().add(new THREE.Vector3(0,1.9,0)); return cur.center.clone(); };

  /* camera keys */
  const C = {x:0,y:3,z:10,tx:0,ty:1.6,tz:0,fov:38};
  let lastShotEnd = 0;
  function shot(o, t){
    const type = o.type || 'medium', move = o.move || (type==='wide' ? 'push' : 'still');
    const subj = people[String(o.on||'dex').toLowerCase()];
    let pos, look, fov = 34;
    if (type === 'wide'){ const here = Object.values(people).filter(q => q.st.set === cur.name);
      look = cur.center.clone(); let D = 13.5;
      if (here.length){ const xs = here.map(q => q.st.pos.x), zs = here.map(q => q.st.pos.z); const mid = (Math.min(...xs) + Math.max(...xs)) / 2;
        look.x = mid; look.z = Math.min(look.z, (Math.min(...zs) + Math.max(...zs))/2); D = Math.max(12.5, (Math.max(...xs) - Math.min(...xs)) * 2.6 + 9); }
      pos = look.clone().add(new THREE.Vector3(0.5, 3.2, D)); fov = 40; }
    else if (type === 'top'){ look = cur.center.clone(); pos = look.clone().add(new THREE.Vector3(0, 11, 4)); fov = 40; }
    else if ((type === 'medium' || type === 'close') && subj){
      const f = subj.st.faceTo ?? subj.st.face, d = facing(f), side = new THREE.Vector3(d.z, 0, -d.x);
      const camFace = d.clone().multiplyScalar(0.55).add(new THREE.Vector3(0,0,1)).normalize();   // from the audience side, turned toward the face
      if (type === 'medium'){ look = chestPos(subj).add(new THREE.Vector3(0,0.25,0)); pos = look.clone().add(camFace.clone().multiplyScalar(7.6)).add(side.multiplyScalar(0.5)).add(new THREE.Vector3(0,0.55,0)); fov = 34; }
      else { look = headPos(subj).add(new THREE.Vector3(0,-0.15,0)); pos = look.clone().add(camFace.clone().multiplyScalar(4.8)).add(new THREE.Vector3(0,0.2,0)); fov = 30; } }
    else if (type === 'two'){ const a = subj || people.dex, b = people[String(o.with||'').toLowerCase()];
      if (a && b){ const A = chestPos(a), Bp = chestPos(b), M = A.clone().add(Bp).multiplyScalar(0.5), sep = A.distanceTo(Bp);
        let perp = new THREE.Vector3(-(Bp.z-A.z), 0, Bp.x-A.x).normalize(); if (perp.z < 0) perp.negate();
        look = M.clone().add(new THREE.Vector3(0,0.1,0)); pos = M.clone().add(perp.multiplyScalar(Math.max(7, sep*3.4))).add(new THREE.Vector3(0,0.9,0)); fov = 36; }
      else { look = cur.center.clone(); pos = look.clone().add(new THREE.Vector3(0,2.5,9)); } }
    else if (type === 'over' && subj){ const sc = cur.screen; const sp = new THREE.Vector3(); (sc ? sc.mesh : subj.root).getWorldPosition(sp);
      const h = headPos(subj); const back = h.clone().sub(sp).setY(0).normalize(); const side = new THREE.Vector3(back.z,0,-back.x);
      const sd = side.z > 0 ? side : side.negate(); pos = h.clone().add(back.multiplyScalar(2.3)).add(sd.multiplyScalar(1.7)).add(new THREE.Vector3(0,0.85,0)); look = sp; fov = 34; }
    else if (type === 'screen' || type === 'board'){ const sc = type==='board' ? cur.board : (SCREENS[o.on] || cur.screen); const sp = new THREE.Vector3();
      if (sc){ sc.mesh.getWorldPosition(sp); const n = new THREE.Vector3(0,0,1).applyQuaternion(sc.mesh.getWorldQuaternion(new THREE.Quaternion()));
        const w = sc.mesh.geometry.parameters.width; look = sp; pos = sp.clone().add(n.multiplyScalar(w*1.35 + 0.6)).add(new THREE.Vector3(0,0.1,0)); fov = 34; }
      else { look = cur.center.clone(); pos = look.clone().add(new THREE.Vector3(0,2,8)); } }
    else if (type === 'rack' && cur.rack){ const rp = new THREE.Vector3(); cur.rack.getWorldPosition(rp); look = rp.clone().add(new THREE.Vector3(0,2.0,0)); pos = look.clone().add(new THREE.Vector3(1.6,0.6,4.6)); fov = 36; }
    else { look = target(o.on); pos = look.clone().add(new THREE.Vector3(0.8,1.2,6)); }
    if (subj && type !== 'wide' && type !== 'top'){ pos = clearView(pos, look, subj); }
    let p0 = pos.clone(), p1 = pos.clone(); const dir = pos.clone().sub(look);
    if (move === 'push'){ p0 = look.clone().add(dir.clone().multiplyScalar(1.14)); p1 = look.clone().add(dir.clone().multiplyScalar(0.9)); }
    else if (move === 'pull'){ p0 = look.clone().add(dir.clone().multiplyScalar(0.88)); p1 = look.clone().add(dir.clone().multiplyScalar(1.12)); }
    else if (move === 'orbit'){ const r1 = dir.clone().applyAxisAngle(new THREE.Vector3(0,1,0), -0.22), r2 = dir.clone().applyAxisAngle(new THREE.Vector3(0,1,0), 0.22);
      p0 = look.clone().add(r1); p1 = look.clone().add(r2); }
    else { p1 = look.clone().add(dir.clone().multiplyScalar(0.96)); }
    tl.set(C, {x:p0.x, y:p0.y, z:p0.z, tx:look.x, ty:look.y, tz:look.z, fov}, t);
    tl.to(C, {x:p1.x, y:p1.y, z:p1.z, duration:o.dur || 4.5, ease:'power1.inOut'}, t);
    lastShotEnd = t;
  }
  function blocked(pos, look, subj){ const seg = look.clone().sub(pos), L = seg.length(); seg.normalize();
    return Object.values(people).some(q => { if (q === subj || q.st.set !== cur.name) return false;
      return [chestPos(q), headPos(q)].some(c => { const k = c.clone().sub(pos).dot(seg); if (k < 0.2 || k > L - 0.5) return false;
        const off = pos.clone().add(seg.clone().multiplyScalar(k)).distanceTo(c); return off < 0.9 + 0.12 * k; }); }); }   /* wider cone near the subject: frame edges count too */
  function clearView(pos, look, subj){ if (!blocked(pos, look, subj)) return pos; const r = pos.clone().sub(look);
    for (const a of [0.3, -0.3, 0.55, -0.55, 0.8, -0.8]){ const q = look.clone().add(r.clone().applyAxisAngle(new THREE.Vector3(0,1,0), a)); if (!blocked(q, look, subj)) return q; }
    return look.clone().add(r.clone().setY(r.y + 1.6)); }
  function useSet(name, t){ const s = SETS[name] || cur; cur = s; const L = s.light;
    tl.set(scene.background, new THREE.Color(L.bg), t); tl.set(scene.fog.color, new THREE.Color(L.bg), t);
    tl.set(hemi.color, new THREE.Color(L.hemi[0]), t); tl.set(hemi.groundColor, new THREE.Color(L.hemi[1]), t); tl.set(hemi, {intensity:L.hemi[2]}, t);
    tl.set(key.color, new THREE.Color(L.key[0]), t); tl.set(key, {intensity:L.key[1]}, t);
    const kp = new THREE.Vector3(...L.keyPos).add(s.g.position); tl.set(key.position, {x:kp.x, y:kp.y, z:kp.z}, t);
    tl.set(key.target.position, {x:s.g.position.x, y:0, z:s.g.position.z}, t);
    tl.set(rim.position, {x:s.g.position.x + 4, y:7, z:s.g.position.z - 9}, t); tl.set(rim.target.position, {x:s.g.position.x, y:1.5, z:s.g.position.z}, t);
    tl.set(rim.color, new THREE.Color(L.rim || '#9fc0ff'), t); tl.set(rim, {intensity:L.rimI ?? 1.4}, t);
    tl.set(renderer, {toneMappingExposure:L.exposure}, t);
    Object.values(people).forEach(p => { if (p.st.set !== name) tl.set(p.root, {visible:false}, t); });
    flash(t); }
  function flash(t){ }
  function place(p, m, t, o){ const pos = m.pos, sitting = o.sit ?? m.sit;
    if (p.st.sit && !sitting) stand(p, t, true); if (sitting && !p.st.sit) sit(p, t);
    tl.set(p.root.position, {x:pos.x, z:pos.z, y: sitting ? -0.42 : 0}, t); tl.set(p.root, {visible:true}, t);
    p.st.pos = pos.clone(); p.st.face = m.face; p.st.set = cur.name; p.st.faceTo = null;
    p.root.position.set(pos.x, sitting ? -0.42 : 0, pos.z);            /* move first, then work out which way to face */
    let f = m.face; if (o.face && o.face !== 'screen' && !sitting){ f = faceAngle(p, o.face, m.face); } tl.set(p.root.rotation, {y:f}, t); p.st.face = f; p.root.rotation.y = f; }
  function faceAngle(p, toward, dflt){ if (toward === 'camera') return 0; if (toward === 'left') return -Math.PI/2.2; if (toward === 'right') return Math.PI/2.2;
    const q = people[String(toward).toLowerCase()]; if (q){ const d = q.root.position.clone().sub(p.root.position); const a = Math.atan2(d.x, d.z);
      return Math.atan2(Math.sin(a), Math.cos(a)) * 0.72; }   /* face the other person, cheated a little toward the camera */
    return dflt; }
  function sit(p, t){ p.sitKey(t, true); const j = p.j; [j.legL, j.legR].forEach(l => l && tl.set(l.rotation, {x:-88*D}, t)); [j.shinL, j.shinR].forEach(s => s && tl.set(s.rotation, {x:88*D}, t)); p.st.sit = true; }
  function stand(p, t, instant){ const j = p.j, d = instant ? 0 : 0.55;
    if (instant){ [j.legL, j.legR, j.shinL, j.shinR].forEach(l => l && tl.set(l.rotation, {x:0}, t)); tl.set(p.root.position, {y:0}, t); }
    else { [j.legL, j.legR, j.shinL, j.shinR].forEach(l => l && tl.to(l.rotation, {x:0, duration:d, ease:'power2.inOut'}, t));
      tl.to(p.root.position, {y:0, duration:d, ease:'back.out(1.4)'}, t); if (j.torso) tl.to(j.torso.rotation, {x:0.35, duration:d*0.45, yoyo:true, repeat:1, ease:'sine.inOut'}, t); }
    p.sitKey(t + d*0.6, false); p.st.sit = false; p.root.position.y = 0; }

  /* bubbles */
  const speaking = [];
  let lastSpeaker = null;
  function addressee(p, o){ const want = o.to ? people[String(o.to).toLowerCase()] : null; if (want && want !== p) return want;
    if (lastSpeaker && lastSpeaker !== p && lastSpeaker.st.set === cur.name) return lastSpeaker;
    const here = Object.values(people).filter(q => q !== p && q.st.set === cur.name);
    if (people.dex && people.dex !== p && here.includes(people.dex)) return people.dex;
    return here.sort((a,b) => a.root.position.distanceTo(p.root.position) - b.root.position.distanceTo(p.root.position))[0] || null; }
  function say(p, text, t, hold, o={}){
    const to = addressee(p, o);
    if (to && !p.st.sit){ const f = faceAngle(p, to.name, p.st.face); if (Math.abs(f - p.st.face) > 0.15){ p.turn(tl, t - 0.1, f, 0.45); p.st.face = f; p.root.rotation.y = f; } }
    lastSpeaker = p; const b = el('bub3d'); b.innerHTML = `<span>${String(text).replace(/[&<>]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}</span><i></i>`;
    const dur = hold || Math.min(4.2, 1.4 + String(text).length * 0.055);
    tl.fromTo(b, {opacity:0, scale:0.6}, {opacity:1, scale:1, duration:0.3, ease:'back.out(2.2)', immediateRender:true}, t); tl.to(b, {opacity:0, duration:0.2}, t + dur);
    anchors.filter(a => a.bubble && a.t1 > t && a.t0 < t).forEach(a => { tl.to(a.el, {opacity:0, duration:0.12}, t); a.t1 = t + 0.12; });
    anchors.push({el:b, bubble:true, get:()=>headPos(p).add(new THREE.Vector3(0,0.95,0)), t0:t, t1:t+dur+0.2}); const tEnd = t + Math.min(dur, 0.5 + String(text).length*0.045); p.talk(tl, t, tEnd); speaking.push({p, t0:t, t1:tEnd + 0.6}); }
  function pop(o, t){ const e = el('pop3d ' + (o.tone||'bad')); e.textContent = o.text || ''; const y = o.at === 'center' ? 760 : 470;
    e.style.top = y + 'px'; tl.fromTo(e, {opacity:0, scale:0.2, rotation:-10}, {opacity:1, scale:1, rotation:-3, duration:0.45, ease:'back.out(3)', immediateRender:true}, t);
    tl.to(e, {opacity:0, scale:0.85, duration:0.2}, t + (o.hold || 2.2)); }
  function label(o, t){ const e = el('lab3d'); e.textContent = o.text || ''; const pos = target(o.on);
    tl.fromTo(e, {opacity:0}, {opacity:1, duration:0.3, immediateRender:true}, t); tl.to(e, {opacity:0, duration:0.2}, t + (o.hold || 3));
    anchors.push({el:e, get:()=>pos.clone().add(new THREE.Vector3(0, 1.0, 0)), t0:t, t1:t+(o.hold||3)+0.2}); }
  function packet(o, t){ const A = target(o.from), Bp = target(o.to), col = o.tone==='bad' ? '#ff4b4b' : o.tone==='good' ? '#5dffb0' : '#ffc94a';
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.22, 20, 16), new THREE.MeshBasicMaterial({color:col, toneMapped:false})); m.visible = false; scene.add(m);
    const gl = new THREE.PointLight(col, 4, 3, 1.5); m.add(gl);
    const d = o.dur || 1.4; tl.set(m, {visible:true}, t); tl.fromTo(m.position, {x:A.x, y:A.y, z:A.z}, {x:Bp.x, y:Bp.y, z:Bp.z, duration:d, ease:'power1.inOut', immediateRender:false}, t);
    tl.to(m.position, {y:'+=0.8', duration:d/2, yoyo:true, repeat:1, ease:'sine.out'}, t); tl.set(m, {visible:false}, t + d + 0.1);
    if (o.label){ const e = el('lab3d small'); e.textContent = o.label; tl.fromTo(e, {opacity:0}, {opacity:1, duration:0.2, immediateRender:true}, t); tl.to(e, {opacity:0, duration:0.2}, t+d);
      anchors.push({el:e, get:()=>m.position.clone().add(new THREE.Vector3(0,0.55,0)), t0:t, t1:t+d+0.2}); } }

  /* run the ops in time order */
  let hadShot = false;
  for (const o of ops){ const t = o.t;
    try {
      if (o.op === 'scene'){ useSet(o.set in SETS ? o.set : 'devroom', t); hadShot = false; continue; }
      if (o.op === 'shot'){ shot(o, t); hadShot = true; continue; }
      if (o.op === 'screen'){ const sc = SCREENS[o.name] || (o.name==='board' && cur.board) || cur.screen; if (sc) sc.set(t, {lines:o.lines||[], tone:o.tone||'ok'}); continue; }
      if (o.op === 'rack'){ const s = SETS.serverroom; if (s){ const k = Math.max(0, Math.min(5, o.unit ?? 3)); const u = s.units[k]; if (u){ const bad = o.state !== 'ok';
          const mat = u.material.clone(); u.material = mat; tl.to(mat.color, bad ? {r:1, g:0.22, b:0.28, duration:0.3} : {r:0.17, g:0.2, b:0.29, duration:0.3}, t);
          s.leds.filter(x => x.special && x.i === k).forEach(x => { x.badFrom = bad ? t : null; x.okFrom = bad ? null : t; }); } } continue; }
      if (o.op === 'pop'){ pop(o, t); continue; }
      if (o.op === 'label'){ label(o, t); continue; }
      if (o.op === 'packet'){ packet(o, t); continue; }
      const p = getP(o.who); if (!p) continue;
      if (o.op === 'cast'){ const m = cur.marks[o.at] || cur.marks.center; place(p, m, t, o); if (o.pose) p.pose(o.pose, tl, t, 0.01); else p.pose(m.sit ? 'type' : 'idle', tl, t, 0.01);
        if (!hadShot) { shot({type:'wide'}, t); hadShot = true; } }
      else if (o.op === 'act' || o.op === 'pose'){ p.pose(o.do || o.pose || 'idle', tl, t); }
      else if (o.op === 'say'){ say(p, o.text || '', t, o.hold, o); if (o.do) p.pose(o.do, tl, t); }
      else if (o.op === 'look'){ const raw = faceAngle(p, o.at, p.st.face) / 0.72; let f = raw - p.st.face; f = Math.atan2(Math.sin(f), Math.cos(f)); p.look(tl, t, Math.max(-1.2, Math.min(1.2, f))); }
      else if (o.op === 'turn'){ const f = faceAngle(p, o.to || o.at, p.st.face); p.turn(tl, t, f); p.st.face = f; }
      else if (o.op === 'stand'){ stand(p, t); p.pose('idle', tl, t); }
      else if (o.op === 'leave'){ tl.to(p.root.position, {y:-6, duration:0.01}, t + 0.6); p.st.set = null; }
      else if (o.op === 'walk'){ const m = cur.marks[o.to] || cur.marks.center; let t = o.t; if (p.st.sit){ stand(p, o.t); t = o.t + 0.6; }
        const from = p.root.position.clone(), to = m.pos.clone(), dist = from.distanceTo(to), dur = Math.max(0.8, Math.min(3, dist / 2.2));
        const heading = Math.atan2(to.x - from.x, to.z - from.z); p.turn(tl, t, heading, 0.25); p.walk(tl, t + 0.2, t + 0.2 + dur, {x:to.x, z:to.z});
        const f = o.face ? faceAngle(p, o.face, m.face) : m.face; p.turn(tl, t + 0.25 + dur, f, 0.35);
        p.root.position.set(to.x, 0, to.z); p.st.pos = to; p.st.face = f; }
    } catch (e) { console.error('3d op failed', o.op, e); }
  }
  if (!ops.some(o => o.op === 'scene')) { useSet(cur.name, 0); shot({type:'wide'}, 0); }
  /* gestures finish and relax back to a resting pose, like real acting (unless the next pose comes soon) */
  const GESTURE = new Set(['wave','point','explain','shrug','shocked','happy','facepalm','think','sad','cross','phone']);
  Object.values(people).forEach(p => { const list = p._poses.slice();
    list.forEach(([t, name], i) => { if (!GESTURE.has(name)) return; const next = list[i+1] ? list[i+1][0] : Infinity, hold = name === 'think' || name === 'cross' ? 3.2 : 2.3;
      if (next > t + hold + 0.4){ const rest = p.sittingAt(t) ? 'type' : 'idle'; p.pose(rest, tl, t + hold, 0.7); } }); });
  /* start of film: first scene at t=0 */
  Object.values(SCREENS).forEach(s => { if (!s.keys.length) s.keys.push([0, s === (SETS.office||{}).board ? {lines:[''], tone:'board'} : {lines:['$ ./run', 'all good', '', ''], tone:'ok'}]); });

  /* ---------------- per frame ---------------- */
  const teach = (window.__teach || []).slice().sort((a,b)=>a[0]-b[0]);
  const teachLevel = (t) => { let n = 0, since = 0, prevN = 0; for (const [tt, nn] of teach){ if (tt <= t){ prevN = n; n = nn; since = tt; } else break; }
    const target = n > 0 ? 1 : 0, from = prevN > 0 ? 1 : 0, k = Math.min(1, (t - since) / 0.5); return from + (target - from) * (since ? k : 1); };
  const v = new THREE.Vector3();
  function render(t){
    Object.values(people).forEach(p => p.unlife());
    tl.seek(t, false);
    const sp = speaking.filter(x => t >= x.t0 && t < x.t1).pop();
    Object.values(people).forEach(p => { if (!p.root.visible) return; p.life(t, sp ? {speaker:sp.p, since:sp.t0} : null); p.applyFace(t); });
    Object.values(SCREENS).forEach(s => s.apply(t));
    if (SETS.serverroom) SETS.serverroom.leds.forEach(({led, special, i, badFrom}, k) => { const bad = badFrom != null && t >= badFrom;
      led.material.color.setHSL(bad ? 0.0 : 0.38, 1, (Math.sin(t*(bad?14:5) + k*1.7) > 0.1) ? 0.55 : 0.2); });
    const hx = Math.sin(t*0.71)*0.035 + Math.sin(t*1.93)*0.012, hy = Math.sin(t*0.53+1)*0.025 + Math.sin(t*2.3)*0.01;
    cam.position.set(C.x + hx, C.y + hy, C.z); cam.fov = C.fov; cam.updateProjectionMatrix(); cam.lookAt(C.tx + hx*0.5, C.ty + hy*0.5, C.tz);
    renderer.render(scene, cam);
    anchors.forEach(a => { if (t < a.t0 - 0.05 || t > a.t1){ a.el.style.visibility = 'hidden'; return; } a.el.style.visibility = 'visible';
      v.copy(a.get()); v.project(cam); if (a.bubble && (Math.abs(v.x) > 1.05 || v.z > 1)) { a.el.style.visibility = 'hidden'; return; } const hw = (a.el.offsetWidth || 300)/2 + 36; const x = Math.max(hw, Math.min(W-hw, (v.x+1)/2*W)), y = Math.max(300, Math.min(1300, (1-v.y)/2*H));
      a.el.style.left = x + 'px'; a.el.style.top = y + 'px'; });
    const L = teachLevel(t); canvas.style.filter = L > 0.01 ? `brightness(${1 - 0.68*L}) blur(${(7*L).toFixed(1)}px) saturate(${1 - 0.3*L})` : 'none';
  }
  window.__people = () => Object.fromEntries(Object.entries(people).map(([k,p]) => [k, {x:+p.root.position.x.toFixed(2), z:+p.root.position.z.toFixed(2), ry:+p.root.rotation.y.toFixed(2), vis:p.root.visible}]));
  window.__cam = () => ({x:+C.x.toFixed(2), z:+C.z.toFixed(2), tx:+C.tx.toFixed(2), tz:+C.tz.toFixed(2)});
  return {render, total:S.total};
}
