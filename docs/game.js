// Solen Arena: three characters Claude built from one sentence each (Tripo mesh, Claude's rig and cloth physics in Blender).
// Written by Claude (Opus 5.5). Plain three.js, no build step.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const CHARS = [
  { id: 'ronin', file: 'models/ronin.glb', name: 'Ashen Ronin',
    line: '"a lone ronin swordsman: wide conical straw hat, cracked white oni half-mask, long tattered crimson scarf…"',
    stats: ['1 sentence', '1,932,936 → 60k triangles', '27 bones · 8 in the scarf', 'scarf on physics'],
    hit: 1.62, reach: 2.3, light: null },
  { id: 'alchemist', file: 'models/alchemist.glb', name: 'Plague Alchemist',
    line: '"a plague alchemist: bird-beak mask, waxed coat, a brass lantern with glowing green glass on a long chain…"',
    stats: ['1 sentence', '1,926,892 → 60k triangles', '32 bones · 13 in the chains', 'lantern on physics'],
    hit: 1.30, reach: 2.6, light: { bone: /lantern/i, color: 0x5cff8a, power: 1.4, dist: 1.4 },
    glow: { expr: 'bc.g - max(bc.r, bc.b)', lo: 0.14, hi: 0.35, color: [0.35, 1.0, 0.55], k: 2.5 } },
  { id: 'knight', file: 'models/knight.glb', name: 'Ember Knight',
    line: '"an ember knight, a furnace stoker in armour… a long royal-blue cloak… a forge-hot two-handed greatsword…"',
    stats: ['1 sentence', '1,970,892 → 60k triangles', '56 bones · 36 in the cloak', 'cloak on physics'],
    hit: 1.0, reach: 2.6, light: { bone: /sword/i, color: 0xff7a2a, power: 5, dist: 2.2 },
    glow: { expr: 'bc.r - bc.b', lo: 0.22, hi: 0.55, color: [1.0, 0.36, 0.04], k: 3.0 } },
];
const HEIGHT = 1.8, WALK_SPEED = 1.45, TURN = 10;

// ---------- renderer / scene ----------
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x07090b);
scene.fog = new THREE.Fog(0x07090b, 9, 26);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);

scene.add(new THREE.HemisphereLight(0x9fb8ff, 0x1a120c, 0.65));
const key = new THREE.DirectionalLight(0xfff1e0, 2.2);
key.position.set(4, 8, 5);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 30 });
key.shadow.bias = -0.0004; key.shadow.normalBias = 0.03;
scene.add(key, key.target);
const rimA = new THREE.DirectionalLight(0xff7a2a, 1.4); rimA.position.set(-6, 3, -4); scene.add(rimA);
const rimB = new THREE.DirectionalLight(0x3f7bff, 1.2); rimB.position.set(6, 2.5, -6); scene.add(rimB);

// arena floor: dark disc, rings, faint grid
const floorMat = new THREE.MeshStandardMaterial({ color: 0x14181a, roughness: 0.92, metalness: 0.0 });
const floor = new THREE.Mesh(new THREE.CircleGeometry(14, 96), floorMat);
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
const grid = new THREE.PolarGridHelper(12, 16, 8, 96, 0x1f3a2a, 0x18221d);
grid.position.y = 0.002; scene.add(grid);
const ring = new THREE.Mesh(new THREE.RingGeometry(11.9, 12.05, 128), new THREE.MeshBasicMaterial({ color: 0x5cff8a, transparent: true, opacity: 0.35 }));
ring.rotation.x = -Math.PI / 2; ring.position.y = 0.004; scene.add(ring);
const ARENA_R = 11.4;

// training dummies: post + crossbar + sack, they wobble and flash when hit
const dummies = [];
const wood = new THREE.MeshStandardMaterial({ color: 0x5a3f2a, roughness: 0.85 });
const sack = new THREE.MeshStandardMaterial({ color: 0x9a8566, roughness: 0.95 });
function makeDummy(x, z) {
  const g = new THREE.Group(); g.position.set(x, 0, z);
  const pivot = new THREE.Group(); g.add(pivot);
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, 1.7, 10), wood); post.position.y = 0.85;
  const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.0, 8), wood); bar.rotation.z = Math.PI / 2; bar.position.y = 1.32;
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.55, 6, 12), sack.clone()); body.position.y = 1.05;
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.17, 14, 10), sack.clone()); head.position.y = 1.62;
  for (const m of [post, bar, body, head]) { m.castShadow = true; m.receiveShadow = true; pivot.add(m); }
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.4, 0.08, 16), wood); base.position.y = 0.04; base.receiveShadow = true; g.add(base);
  scene.add(g);
  dummies.push({ g, pivot, mats: [body.material, head.material], wob: 0, wv: 0, axis: new THREE.Vector3(1, 0, 0), flash: 0 });
}
[[3.2, 2.4], [-3.4, 3.0], [0.5, 5.2], [5.6, -1.5], [-5.4, -2.2], [2.0, -5.0]].forEach(p => makeDummy(...p));

// embers drifting up for mood
const EMB = 240, embGeo = new THREE.BufferGeometry(), embPos = new Float32Array(EMB * 3), embSpd = new Float32Array(EMB);
for (let i = 0; i < EMB; i++) { resetEmber(i, true); }
function resetEmber(i, any) {
  const r = Math.sqrt(Math.random()) * 12, a = Math.random() * Math.PI * 2;
  embPos[i * 3] = Math.cos(a) * r; embPos[i * 3 + 1] = any ? Math.random() * 6 : 0; embPos[i * 3 + 2] = Math.sin(a) * r;
  embSpd[i] = 0.15 + Math.random() * 0.35;
}
embGeo.setAttribute('position', new THREE.BufferAttribute(embPos, 3));
const embers = new THREE.Points(embGeo, new THREE.PointsMaterial({ color: 0xff8a3c, size: 0.04, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending }));
scene.add(embers);

// ---------- loading ----------
const draco = new DRACOLoader().setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
const loader = new GLTFLoader().setDRACOLoader(draco);
const progress = new Array(CHARS.length).fill(0);
const prog = document.getElementById('prog');
function setProg() { prog.style.width = (100 * progress.reduce((a, b) => a + b, 0) / CHARS.length).toFixed(0) + '%'; }

// the forge-hot blade and the lantern glass glow: emission picked from the base colour, like the Blender render
function addGlow(mat, g) {
  mat.onBeforeCompile = sh => {
    sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      { vec3 bc = diffuseColor.rgb; float hot = smoothstep(${g.lo.toFixed(3)}, ${g.hi.toFixed(3)}, ${g.expr});
        totalEmissiveRadiance += vec3(${g.color.map(v => v.toFixed(3)).join(',')}) * hot * ${g.k.toFixed(2)}; }`);
  };
  mat.needsUpdate = true;
}

function loadChar(c, i) {
  return new Promise((res, rej) => loader.load(c.file, gltf => {
    progress[i] = 1; setProg();
    const model = gltf.scene;
    model.rotation.y = -Math.PI / 2;               // Blender built them facing +X; the game's forward is +Z
    model.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; if (c.glow) addGlow(o.material, c.glow); } });
    const root = new THREE.Group(); root.add(model);
    const mixer = new THREE.AnimationMixer(model);
    const clips = {}; for (const a of gltf.animations) clips[a.name] = a;
    const act = {};
    for (const n of ['idle', 'walk', 'attack']) if (clips[n]) act[n] = mixer.clipAction(clips[n]);
    if (act.attack) { act.attack.setLoop(THREE.LoopOnce, 1); act.attack.clampWhenFinished = true; }
    act.idle.play(); mixer.update(0);
    // scale to a common height from the idle pose
    const box = new THREE.Box3().setFromObject(model, true);
    const s = HEIGHT / Math.max(0.01, box.max.y - box.min.y);
    model.scale.setScalar(s);
    model.updateMatrixWorld(true);
    const box2 = new THREE.Box3().setFromObject(model, true);
    model.position.y -= box2.min.y;
    if (c.light) {
      let bone = null; model.traverse(o => { if (!bone && o.isBone && c.light.bone.test(o.name)) bone = o; });
      if (bone) { const L = new THREE.PointLight(c.light.color, c.light.power, c.light.dist, 1.8); bone.add(L); c.lamp = L; }
    }
    scene.add(root);
    res({ ...c, root, model, mixer, act, cur: 'idle', attacking: 0, hitDone: false, speed: 0 });
  }, e => { if (e.total) { progress[i] = e.loaded / e.total; setProg(); } }, rej));
}

let chars = [], me = 0, hits = 0;
const hitsEl = document.getElementById('hits');
Promise.allSettled(CHARS.map(loadChar)).then(rs => {
  chars = rs.filter(r => r.status === 'fulfilled').map(r => r.value);
  rs.filter(r => r.status === 'rejected').forEach(r => console.warn('model failed', r.reason));
  if (!chars.length) throw new Error('no model loaded');
  const spots = [[-2.2, 0], [0, -0.4], [2.2, 0]];
  chars.forEach((c, i) => { c.root.position.set(spots[i][0], 0, spots[i][1]); });
  buildRoster(); select(chars.length - 1);
  const L = document.getElementById('loader'); L.style.opacity = 0; setTimeout(() => L.remove(), 600);
}).catch(err => { document.getElementById('ltxt').textContent = 'could not load the models: ' + err.message; console.error(err); });

// ---------- UI ----------
function buildRoster() {
  const r = document.getElementById('roster'); r.innerHTML = '';
  chars.forEach((c, i) => {
    const b = document.createElement('button'); b.innerHTML = `<b>${i + 1}</b>${c.name}`;
    b.onclick = e => { e.stopPropagation(); select(i); }; r.appendChild(b);
  });
}
function select(i) {
  me = i; const c = chars[i];
  document.querySelectorAll('#roster button').forEach((b, j) => b.classList.toggle('on', j === i));
  document.getElementById('cname').textContent = c.name;
  document.getElementById('cline').textContent = c.line;
  document.getElementById('cstats').innerHTML = c.stats.map(s => `<span>${s}</span>`).join('');
  camYaw = c.root.rotation.y + Math.PI;
}

// ---------- input ----------
const keys = new Set();
addEventListener('keydown', e => {
  const k = e.key.toLowerCase(); keys.add(k);
  if (k === ' ' || k === 'j' || k === 'enter') { e.preventDefault(); attack(); }
  if (['1', '2', '3'].includes(k) && chars[+k - 1]) select(+k - 1);
});
addEventListener('keyup', e => keys.delete(e.key.toLowerCase()));
addEventListener('blur', () => keys.clear());
let camYaw = Math.PI, camPitch = 0.32, camDist = 5.2, drag = null, moved = 0;
canvas.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') return; drag = { x: e.clientX, y: e.clientY }; moved = 0; });
addEventListener('pointermove', e => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y; moved += Math.abs(dx) + Math.abs(dy);
  camYaw -= dx * 0.006; camPitch = THREE.MathUtils.clamp(camPitch + dy * 0.004, 0.05, 1.1); drag = { x: e.clientX, y: e.clientY };
});
addEventListener('pointerup', e => { if (drag && moved < 6 && e.target === canvas) attack(); drag = null; });
// touch: joystick + attack button + one-finger camera swipe elsewhere
const stick = document.getElementById('stick'), knob = document.getElementById('knob');
let joy = { x: 0, y: 0, id: null };
stick.addEventListener('pointerdown', e => { joy.id = e.pointerId; stick.setPointerCapture(e.pointerId); joyMove(e); });
stick.addEventListener('pointermove', e => { if (e.pointerId === joy.id) joyMove(e); });
const joyEnd = e => { if (e.pointerId === joy.id) { joy = { x: 0, y: 0, id: null }; knob.style.transform = ''; } };
stick.addEventListener('pointerup', joyEnd); stick.addEventListener('pointercancel', joyEnd);
function joyMove(e) {
  const r = stick.getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / (r.width / 2), y = (e.clientY - r.top - r.height / 2) / (r.height / 2);
  const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
  joy.x = x; joy.y = y; knob.style.transform = `translate(${x * 40}px, ${y * 40}px)`;
}
document.getElementById('atk').addEventListener('pointerdown', e => { e.preventDefault(); attack(); });
let swipe = null;
canvas.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') swipe = { id: e.pointerId, x: e.clientX }; });
canvas.addEventListener('pointermove', e => { if (swipe && e.pointerId === swipe.id) { camYaw -= (e.clientX - swipe.x) * 0.008; swipe.x = e.clientX; } });
canvas.addEventListener('pointerup', e => { if (swipe && e.pointerId === swipe.id) swipe = null; });

// ---------- actions ----------
function play(c, name, fade = 0.22) {
  if (c.cur === name) return;
  const to = c.act[name], from = c.act[c.cur];
  to.reset(); to.setEffectiveWeight(1); to.play();
  if (from) from.crossFadeTo(to, fade, false);
  c.cur = name;
}
function attack() {
  const c = chars[me]; if (!c || c.attacking > 0) return;
  c.attacking = c.act.attack.getClip().duration; c.hitDone = false;
  c.act.attack.reset(); play(c, 'attack', 0.12); c.act.attack.play();
}

// ---------- loop ----------
const clock = new THREE.Clock(), tmp = new THREE.Vector3(), fwd = new THREE.Vector3();
function resize() {
  const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

let manual = false;
function tick() {
  if (manual) return;
  frame(Math.min(clock.getDelta(), 1 / 20));
  requestAnimationFrame(tick);
}
function frame(dt) {
  if (chars.length) {
    const c = chars[me];
    // movement relative to the camera
    let ix = 0, iz = 0;
    if (keys.has('w') || keys.has('arrowup')) iz += 1;
    if (keys.has('s') || keys.has('arrowdown')) iz -= 1;
    if (keys.has('a') || keys.has('arrowleft')) ix += 1;
    if (keys.has('d') || keys.has('arrowright')) ix -= 1;
    if (keys.has('q')) camYaw += dt * 1.8;
    if (keys.has('e')) camYaw -= dt * 1.8;
    if (joy.id !== null) { ix = -joy.x; iz = -joy.y; }
    let mag = Math.min(1, Math.hypot(ix, iz));
    let autoDir = null;
    if (c.auto) {                       // autopilot for the trailer: walk to a point, then stop
      const dx = c.auto.x - c.root.position.x, dz = c.auto.z - c.root.position.z, l = Math.hypot(dx, dz);
      if (l < 0.08) { c.auto = null; mag = 0; } else { autoDir = new THREE.Vector3(dx / l, 0, dz / l); mag = 1; }
    }
    if (c.attacking > 0) {
      c.attacking -= dt;
      const t = c.act.attack.time;
      if (!c.hitDone && t >= c.hit) { c.hitDone = true; strike(c); }
      if (c.attacking <= 0) play(c, mag > 0.1 ? 'walk' : 'idle', 0.3);
    } else if (mag > 0.1) {
      const camF = new THREE.Vector3(Math.sin(camYaw + Math.PI), 0, Math.cos(camYaw + Math.PI));
      const camR = new THREE.Vector3(camF.z, 0, -camF.x);
      const dir = autoDir || camF.multiplyScalar(iz).add(camR.multiplyScalar(ix)).normalize();
      const target = Math.atan2(dir.x, dir.z);
      let d = target - c.root.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d));
      c.root.rotation.y += d * Math.min(1, TURN * dt);
      const sp = WALK_SPEED * mag;
      c.root.position.addScaledVector(dir, sp * dt * (Math.abs(d) < 1.2 ? 1 : 0.35));
      c.act.walk.timeScale = 0.6 + 0.4 * mag;
      play(c, 'walk');
    } else play(c, 'idle', 0.3);
    // stay inside the arena and out of the dummies and the others
    const p = c.root.position; const r = Math.hypot(p.x, p.z);
    if (r > ARENA_R) { p.x *= ARENA_R / r; p.z *= ARENA_R / r; }
    for (const d of dummies) push(p, d.g.position, 0.62);
    for (const o of chars) if (o !== c) push(p, o.root.position, 0.7);
    for (const o of chars) o.mixer.update(dt);
    for (const o of chars) if (o.lamp) o.lamp.intensity = o.light.power * (0.82 + 0.18 * Math.sin(performance.now() * 0.013 + o.root.position.x));
    // camera follows
    const head = tmp.set(p.x, 1.25, p.z);
    const dist = camDist;
    const want = new THREE.Vector3(p.x + Math.sin(camYaw) * Math.cos(camPitch) * dist, 1.25 + Math.sin(camPitch) * dist, p.z + Math.cos(camYaw) * Math.cos(camPitch) * dist);
    camera.position.lerp(want, 1 - Math.pow(0.0008, dt));
    camera.lookAt(head);
    key.position.set(p.x + 4, 8, p.z + 5); key.target.position.set(p.x, 0, p.z);
  }
  for (const d of dummies) {
    d.wv += (-d.wob * 38 - d.wv * 4.2) * dt; d.wob += d.wv * dt;
    d.pivot.quaternion.setFromAxisAngle(d.axis, d.wob);
    if (d.flash > 0) { d.flash -= dt * 2.5; for (const m of d.mats) m.emissive.setRGB(Math.max(0, d.flash), Math.max(0, d.flash) * 0.45, 0); }
  }
  for (let i = 0; i < EMB; i++) { embPos[i * 3 + 1] += embSpd[i] * dt; embPos[i * 3] += Math.sin(performance.now() * 0.0007 + i) * dt * 0.05; if (embPos[i * 3 + 1] > 6) resetEmber(i, false); }
  embGeo.attributes.position.needsUpdate = true;
  renderer.render(scene, camera);
}
function push(p, q, rad) {
  const dx = p.x - q.x, dz = p.z - q.z, l = Math.hypot(dx, dz);
  if (l < rad && l > 1e-4) { p.x = q.x + dx / l * rad; p.z = q.z + dz / l * rad; }
}
function strike(c) {
  fwd.set(Math.sin(c.root.rotation.y), 0, Math.cos(c.root.rotation.y));
  for (const d of dummies) {
    tmp.subVectors(d.g.position, c.root.position); tmp.y = 0;
    const l = tmp.length(); if (l > c.reach) continue;
    if (tmp.normalize().dot(fwd) < 0.25) continue;
    d.axis.set(tmp.z, 0, -tmp.x).normalize(); d.wv += 3.2; d.flash = 1;
    hits++; hitsEl.textContent = hits;
  }
}
// handles for recording the trailer and for debugging
window.arena = { setManual(v) { manual = v; if (!v) { clock.getDelta(); requestAnimationFrame(tick); } }, step: frame, walkTo(x, z) { chars[me].auto = { x, z }; }, face(a) { chars[me].root.rotation.y = a; }, get yaw() { return camYaw; }, set yaw(v) { camYaw = v; }, get pitch() { return camPitch; }, set pitch(v) { camPitch = v; }, set dist(v) { camDist = v; }, select, attack, get chars() { return chars; }, get me() { return me; } };
requestAnimationFrame(tick);
