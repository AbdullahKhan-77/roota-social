/* The recurring cast (built once in Blender, assets/3d/cast.glb) as toon-shaded, poseable characters.
   const cast = await loadCast(THREE, GLTFLoader);  const dex = cast.get('dex');  scene.add(dex.root);
   dex.pose('point', tl, t)   dex.face('open', tl, t)   dex.blinks(tl, t0, t1)   dex.walk(tl, t0, t1) */

export const GRAD = (THREE) => { const g = new THREE.DataTexture(new Uint8Array([80,80,80,255, 170,170,170,255, 255,255,255,255]), 3, 1);
  g.minFilter = g.magFilter = THREE.NearestFilter; g.needsUpdate = true; return g; };

export function outlineMat(THREE, w=0.018){ return new THREE.ShaderMaterial({side:THREE.BackSide, uniforms:{w:{value:w}},
  vertexShader:`uniform float w; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); vec3 n = normalize(normalMatrix * normal);
    mv.xyz += n * w * (0.6 + 0.08 * -mv.z); gl_Position = projectionMatrix * mv; }`,
  fragmentShader:`void main(){ gl_FragColor = vec4(0.04,0.04,0.06,1.0); }`}); }

/* pose = [armL x,z, foreL x, armR x,z, foreR x, torso x, head x,y]  (radians-ish, degrees below) */
const D = Math.PI/180;
export const POSES = {
  idle:    {armL:[0,8],   foreL:[-8],  armR:[0,-8],   foreR:[-8],  torso:[0,0], head:[0,0]},
  wave:    {armL:[0,8],   foreL:[-8],  armR:[0,-150], foreR:[-20], torso:[0,0], head:[0,-8]},
  point:   {armL:[0,8],   foreL:[-8],  armR:[-80,-20],foreR:[0],   torso:[0,0], head:[0,0]},
  explain: {armL:[-50,20],foreL:[-50], armR:[-50,-20],foreR:[-50], torso:[4,0], head:[0,0]},
  think:   {armL:[-20,15],foreL:[-90], armR:[-40,-10],foreR:[-130],torso:[0,0], head:[-8,10]},
  shrug:   {armL:[0,50],  foreL:[-90], armR:[0,-50],  foreR:[-90], torso:[0,0], head:[0,8]},
  shocked: {armL:[-30,40],foreL:[-120],armR:[-30,-40],foreR:[-120],torso:[-6,0],head:[-6,0]},
  happy:   {armL:[0,150], foreL:[-10], armR:[0,-150], foreR:[-10], torso:[-4,0],head:[-10,0]},
  sad:     {armL:[0,4],   foreL:[-4],  armR:[0,-4],   foreR:[-4],  torso:[14,0],head:[18,0]},
  type:    {armL:[-60,10],foreL:[-40], armR:[-60,-10],foreR:[-40], torso:[6,0], head:[10,0]},
  facepalm:{armL:[0,8],   foreL:[-8],  armR:[-70,-30],foreR:[-120],torso:[8,0], head:[14,0]},
  cross:   {armL:[-40,-30],foreL:[-100],armR:[-40,30],foreR:[-100],torso:[0,0], head:[0,0]},
  phone:   {armL:[0,8],   foreL:[-8],  armR:[-30,-10],foreR:[-110],torso:[0,0], head:[14,0]},
};
const FACES = {idle:'smile', wave:'grin', point:'smile', explain:'open', think:'flat', shrug:'flat', shocked:'open', happy:'grin', sad:'frown',
  type:'flat', facepalm:'frown', cross:'flat', phone:'smile'};

export async function loadCast(THREE, GLTFLoader, url='/assets/3d/cast.glb'){
  const gltf = await new Promise((res, rej) => new GLTFLoader().load(url, res, undefined, rej));
  const grad = GRAD(THREE), outline = outlineMat(THREE), cache = new Map();
  const toonOf = (m) => { const key = m.color.getHexString(); if (!cache.has(key)) cache.set(key, new THREE.MeshToonMaterial({color:m.color.clone(), gradientMap:grad})); return cache.get(key); };
  const meshes = []; gltf.scene.traverse(o => { if (o.isMesh) meshes.push(o); });
  meshes.forEach(o => { o.material = toonOf(o.material); o.castShadow = o.receiveShadow = true;
      const n = o.name || ''; if (!/glint|shine|pupil|lens|bridge|_m_/.test(n)){ const ol = new THREE.Mesh(o.geometry, outline); ol.name = n+'_ol'; o.add(ol); } });
  const roots = {};
  gltf.scene.children.slice().forEach(r => { roots[r.name] = r; r.position.x = 0; });
  return { names: Object.keys(roots), get: (name) => roots[name] ? new Person(THREE, roots[name], name) : null };
}

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const n1 = (t, s) => Math.sin(t*1.3 + s) * 0.5 + Math.sin(t*2.7 + s*1.7) * 0.3 + Math.sin(t*0.6 + s*0.3) * 0.2;   // cheap smooth noise

export class Person {
  constructor(THREE, root, name){
    this.THREE = THREE; this.root = root; this.name = name; this.seed = [...name].reduce((a, c) => a + c.charCodeAt(0), 0) * 0.37;
    const f = (k) => root.getObjectByName(`${name}_${k}`);
    this.j = {hips:f('hips'), torso:f('torso'), head:f('head'), armL:f('armL'), armR:f('armR'), foreL:f('foreL'), foreR:f('foreR'),
              legL:f('legL'), legR:f('legR'), shinL:f('shinL'), shinR:f('shinR'), eyeL:f('eyeL'), eyeR:f('eyeR'), browL:f('browL'), browR:f('browR')};
    this.pupils = [f('pupilL'), f('pupilR'), f('glintL'), f('glintR')].filter(Boolean).map(o => ({o, x:o.position.x, y:o.position.y}));
    this.mouths = {}; ['smile','open','frown','flat','grin'].forEach(k=>{ this.mouths[k] = f('m_'+k); });
    this.base = {}; Object.entries(this.j).forEach(([k,o])=>{ if(o) this.base[k] = {r:o.rotation.clone(), p:o.position.clone(), s:o.scale.clone()}; });
    Object.entries(this.mouths).forEach(([k,m])=>{ if(m) m.visible = k==='smile'; });
    this._mouthKeys = []; this._talk = []; this._walks = []; this._poses = [[0, 'idle']]; this._sits = [];
  }
  /* make every joint channel belong to the timeline, so seeking always restores it before the life layer adds motion */
  own(tl){ Object.values(this.j).forEach(o => { if (!o) return; tl.set(o.rotation, {x:o.rotation.x, y:o.rotation.y, z:o.rotation.z}, 0); tl.set(o.position, {x:o.position.x, y:o.position.y, z:o.position.z}, 0); }); }
  face(k, tl, t){ this._mouthKeys.push([t, k in this.mouths && this.mouths[k] ? k : 'smile']); this._mouthKeys.sort((a,b)=>a[0]-b[0]); }
  talk(tl, t0, t1){ this._talk.push([t0, t1]); }
  poseAt(t){ let k = 'idle'; for (const [tt, kk] of this._poses) if (tt <= t) k = kk; else break; return k; }
  pose(name, tl, t, d=0.55){
    this._poses.push([t, name]); this._poses.sort((a,b)=>a[0]-b[0]);
    const p = POSES[name] || POSES.idle, j = this.j, ease = 'power3.inOut', over = 'back.out(1.6)';
    const rot = (o, x, z, e) => o && tl.to(o.rotation, {x:(x||0)*D, z:(z||0)*D, duration:d, ease:e||over}, t);
    /* anticipation: the body dips a little before a big move */
    if (d > 0.1 && j.torso) tl.to(j.torso.rotation, {x:(p.torso[0]+5)*D, duration:d*0.35, ease:'power2.in'}, t - d*0.1);
    rot(j.armL, p.armL[0], p.armL[1]); rot(j.armR, p.armR[0], p.armR[1]);
    j.foreL && tl.to(j.foreL.rotation, {x:p.foreL[0]*D, duration:d*1.15, ease:over}, t + d*0.08);   // forearms follow a beat later
    j.foreR && tl.to(j.foreR.rotation, {x:p.foreR[0]*D, duration:d*1.15, ease:over}, t + d*0.08);
    j.torso && tl.to(j.torso.rotation, {x:p.torso[0]*D, duration:d*0.8, ease}, t + d*0.25);
    j.head && tl.to(j.head.rotation, {x:p.head[0]*D, z:p.head[1]*D, duration:d, ease}, t + d*0.1);
    const browY = name==='shocked'||name==='happy' ? 0.06 : name==='sad'||name==='think'||name==='facepalm' ? -0.03 : 0;
    [j.browL, j.browR].forEach((b, i) => b && tl.to(b.position, {y:this.base[i ? 'browR' : 'browL'].p.y + browY, duration:.3}, t));
    const es = name==='shocked' ? 1.3 : name==='happy' ? 1.05 : name==='sad' ? 0.9 : 1;
    [j.eyeL, j.eyeR].forEach(e => e && tl.to(e.scale, {x:es, y:es, z:es, duration:.25, ease:'back.out(3)'}, t));
    if (name==='wave' && j.foreR) tl.to(j.foreR.rotation, {z:0.55, duration:.22, yoyo:true, repeat:5, ease:'sine.inOut'}, t+d);
    if (name==='happy') tl.to(this.root.position, {y:'+=0.45', duration:.24, yoyo:true, repeat:3, ease:'power2.out'}, t+0.1);
    if (name==='shocked') tl.fromTo(this.root.position, {z:'+=0'}, {z:'-=0.25', duration:.18, yoyo:true, repeat:1, ease:'power2.out', immediateRender:false}, t);
    this.face(FACES[name] || 'smile', tl, t);
  }
  blinks(tl, t0, t1, seed=1){ let r = seed; const rnd = () => (r = (r*9301+49297)%233280)/233280;
    for (let t=t0+0.8+rnd()*2; t<t1; t+=2.2+rnd()*2.8){ [this.j.eyeL, this.j.eyeR].forEach(e=> e && tl.to(e.scale, {y:0.08, duration:.07, yoyo:true, repeat:1, ease:'power1.inOut'}, t));
      if (rnd() < 0.2) [this.j.eyeL, this.j.eyeR].forEach(e=> e && tl.to(e.scale, {y:0.08, duration:.07, yoyo:true, repeat:1}, t+0.32)); } }
  breathe(tl, t0, t1){ const j=this.j; if (j.torso) tl.to(j.torso.scale, {y:1.018, x:1.008, duration:1.7, yoyo:true, repeat:Math.max(0,Math.floor((t1-t0)/1.7)), ease:'sine.inOut'}, t0); }
  /* walking is procedural: legs, arms, bounce and sway are computed every frame from the distance travelled */
  walk(tl, t0, t1, to){ this._walks.push({t0, t1}); if (to) tl.to(this.root.position, {x:to.x, z:to.z, duration:t1-t0, ease:'power1.inOut'}, t0); }
  turn(tl, t, y, d=0.45){ tl.to(this.root.rotation, {y, duration:d, ease:'power2.inOut'}, t); }
  look(tl, t, y, d=0.35){ this.j.head && tl.to(this.j.head.rotation, {y, duration:d, ease:'power2.out'}, t); }
  sitKey(t, on){ this._sits.push([t, on]); this._sits.sort((a,b)=>a[0]-b[0]); }
  sittingAt(t){ let on = false; for (const [tt, v] of this._sits) if (tt <= t) on = v; return on; }

  /* -------- the life layer: added on top of the timeline every frame -------- */
  applyFace(t){ let k='smile'; for (const [tt, kk] of this._mouthKeys) { if (tt<=t) k=kk; else break; }
    const tk = this._talk.find(([a,b]) => t>=a && t<b);
    if (tk){ const ph = (t - tk[0]) * 11 + Math.sin(t*23)*1.3; const v = Math.sin(ph) + Math.sin(ph*0.37)*0.6; k = v > 0.55 ? 'open' : v > -0.2 ? (k==='frown' ? 'frown' : 'flat') : (k==='open' ? 'smile' : k); }
    Object.entries(this.mouths).forEach(([kk,m])=>{ if(m) m.visible = kk===k; }); }
  unlife(){ for (const [o, a, v] of this._off || []) o[a] -= v; this._off = []; }
  life(t, ctx){
    this._off = []; const add = (o, k, a, v) => { if (!o || !isFinite(v)) return; o[k][a] += v; this._off.push([o[k], a, v]); };
    const j = this.j, s = this.seed, pose = this.poseAt(t), sitting = this.sittingAt(t);
    const walk = this._walks.find(w => t >= w.t0 && t <= w.t1 + 0.25);
    const talking = this._talk.some(([a,b]) => t >= a && t < b);
    /* idle: weight shift, sway, slow look-around */
    if (!walk && !sitting){ add(j.hips, 'rotation', 'z', (n1(t*0.7, s) * 0.03)); add(j.hips, 'position', 'x', (n1(t*0.5, s+3) * 0.03)); }
    add(j.torso, 'rotation', 'y', (n1(t*0.5, s+1) * 0.06)); add(j.torso, 'rotation', 'z', (n1(t*0.6, s+2) * 0.02));
    add(j.head, 'rotation', 'y', (n1(t*0.4, s+4) * 0.1)); add(j.head, 'rotation', 'z', (n1(t*0.55, s+5) * 0.04)); add(j.head, 'rotation', 'x', (n1(t*0.5, s+6) * 0.03));
    if (pose === 'idle' && !walk){ add(j.armL, 'rotation', 'x', (n1(t*0.8, s+7)*0.05)); add(j.armR, 'rotation', 'x', (n1(t*0.8, s+8)*0.05));
      add(j.foreL, 'rotation', 'x', (n1(t*0.9, s+9)*0.06)); add(j.foreR, 'rotation', 'x', (n1(t*0.9, s+10)*0.06)); }
    /* talking: nods, eyebrow lifts, hand gestures */
    if (talking){ const g = Math.sin(t*6.2 + s); add(j.head, 'rotation', 'x', (Math.sin(t*7.3)*0.045 + Math.max(0, g)*0.05));
      [j.browL, j.browR].forEach(b => add(b, 'position', 'y', Math.max(0, Math.sin(t*3.1 + s)) * 0.035));
      if (!sitting && (pose === 'idle' || pose === 'explain' || pose === 'point')){
        add(j.foreR, 'rotation', 'x', (-0.35 * smooth(0.5 + 0.5*Math.sin(t*3.3 + s)) - 0.15));
        add(j.armR, 'rotation', 'x', (-0.2 * smooth(0.5 + 0.5*Math.sin(t*2.1 + s)))); add(j.armR, 'rotation', 'z', (-0.12 * Math.sin(t*2.7 + s)));
        add(j.foreL, 'rotation', 'x', (-0.22 * smooth(0.5 + 0.5*Math.sin(t*2.6 + s + 1)) - 0.08)); }
      add(j.torso, 'rotation', 'x', (Math.sin(t*3.7 + s) * 0.02)); }
    /* listening: turn the head (and eyes) toward whoever is talking */
    let gaze = 0;
    if (ctx && ctx.speaker && ctx.speaker !== this && !walk){ const sp = ctx.speaker.root.position, me = this.root.position;
      const world = Math.atan2(sp.x - me.x, sp.z - me.z), local = Math.atan2(Math.sin(world - this.root.rotation.y), Math.cos(world - this.root.rotation.y));
      const k = smooth((t - ctx.since) / 0.4); gaze = clamp(local, -1.0, 1.0); add(j.head, 'rotation', 'y', (gaze * 0.75 * k)); }
    else if (ctx && ctx.camLocal != null && talking){ gaze = clamp(ctx.camLocal, -0.8, 0.8) * 0.5; }
    /* eyes: small saccades plus gaze */
    const sx = Math.round(n1(t*0.9, s+11) * 2) / 2 * 0.012 + gaze * 0.02, sy = Math.round(n1(t*0.7, s+12) * 2) / 2 * 0.008;
    this.pupils.forEach(p => { p.o.position.x = p.x + sx; p.o.position.y = p.y + sy; });
    /* typing at a desk */
    if (sitting && pose === 'type'){ add(j.foreL, 'rotation', 'x', (Math.max(0, Math.sin(t*17 + s)) * 0.09)); add(j.foreR, 'rotation', 'x', (Math.max(0, Math.sin(t*15 + s + 2)) * 0.09));
      add(j.head, 'rotation', 'x', (0.05 + Math.sin(t*1.1)*0.03)); }
    /* walk cycle */
    if (walk){ const ph = (t - walk.t0) * 7.2, k = smooth((t - walk.t0) / 0.25) * (1 - smooth((t - walk.t1) / 0.25)), sw = Math.sin(ph);
      add(j.legL, 'rotation', 'x', (sw * 0.55 * k)); add(j.legR, 'rotation', 'x', -(sw * 0.55 * k));
      add(j.shinL, 'rotation', 'x', (Math.max(0, -Math.sin(ph - 0.6)) * 0.75 * k)); add(j.shinR, 'rotation', 'x', (Math.max(0, Math.sin(ph - 0.6)) * 0.75 * k));
      add(j.armL, 'rotation', 'x', -(sw * 0.45 * k)); add(j.armR, 'rotation', 'x', (sw * 0.45 * k));
      add(j.foreL, 'rotation', 'x', -(0.35 * k)); add(j.foreR, 'rotation', 'x', -(0.35 * k));
      add(j.hips, 'position', 'y', (Math.abs(Math.cos(ph)) * 0.09 * k - 0.04 * k)); add(j.hips, 'rotation', 'y', (sw * 0.12 * k));
      add(j.torso, 'rotation', 'y', -(sw * 0.16 * k)); add(j.torso, 'rotation', 'x', (0.06 * k));
      add(j.head, 'rotation', 'y', (sw * 0.06 * k)); }
  }
}
