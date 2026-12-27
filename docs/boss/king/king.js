// Poke the Boss, probe 3: the puppet king swears your 2027 promise, and his nose tells the truth. Written by Claude (Opus 5.6).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {Nose} from './nose.js';
export default async function(host,shell){
const $=s=>host.querySelector(s), stage=host, form=$('form'), inp=$('input'), btn=$('button'), h1=$('h1'), V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z), Q=()=>new THREE.Quaternion, clamp=THREE.MathUtils.clamp, ss=THREE.MathUtils.smoothstep, mix=THREE.MathUtils.lerp, P=new URLSearchParams(location.search);
for(const [k,v] of [['bg','--bg'],['nm','--name']])if(P.get(k))host.style.setProperty(v,'#'+P.get(k));
let run=false; const touch=matchMedia('(pointer:coarse)').matches;
const R=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'}); R.setPixelRatio(Math.min(devicePixelRatio,touch?1.75:2)); R.shadowMap.enabled=true; R.shadowMap.type=THREE.PCFSoftShadowMap; R.toneMapping=THREE.ACESFilmicToneMapping; stage.insertBefore(R.domElement,$('.load'));
const S=new THREE.Scene, cam=new THREE.PerspectiveCamera(24,1,.05,30);
{const e=new THREE.Scene, box=(p,s,c,i)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(...s),new THREE.MeshBasicMaterial({color:new THREE.Color(c).multiplyScalar(i),side:2})); m.position.set(...p); m.lookAt(0,0,0); e.add(m);};
 e.add(new THREE.Mesh(new THREE.SphereGeometry(12,24,16),new THREE.MeshBasicMaterial({side:THREE.BackSide,color:'#5f8f88'})));
 box([-5,5,6],[4,5],'#fff4e2',9); box([7,2,3],[1.6,8],'#ffe6c4',7); box([-7,2,-3],[2,8],'#c8fff4',7); box([6,4,-6],[4,6],'#c8fff4',8); box([0,-6,3],[8,3],'#1f9e8f',1.4);
 S.environment=new THREE.PMREMGenerator(R).fromScene(e,.02).texture; S.environmentIntensity=.95;}
const key=new THREE.DirectionalLight('#fff1dd',3.2); key.position.set(-1.3,2.6,2.7); key.castShadow=true; key.shadow.mapSize.set(touch?1024:2048,touch?1024:2048); Object.assign(key.shadow.camera,{left:-1.3,right:1.7,top:1.3,bottom:-1.1,near:.4,far:7}); key.shadow.radius=4; key.shadow.normalBias=.008; key.shadow.bias=-.0004; S.add(key);
for(const [p,c,i] of [[[1.8,1.7,-2],'#d8fff6',3],[[-2.2,1.4,-1.6],'#d8fff6',2.4]]){const l=new THREE.DirectionalLight(c,i); l.position.set(...p); S.add(l);}
const fl=new THREE.Mesh(new THREE.PlaneGeometry(14,14),new THREE.ShadowMaterial({color:'#00302c',opacity:.42})); fl.rotation.x=-Math.PI/2; fl.receiveShadow=true; S.add(fl);

const dl=new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/');
const [g,info]=await Promise.all([new GLTFLoader().setDRACOLoader(dl).loadAsync('king/king.glb'),fetch('king/king.json').then(r=>r.json()),document.fonts.load('60px "Dela Gothic One"')]);
const root=g.scene, body=new THREE.Group, B={}, wind={t:{value:0},s:{value:new THREE.Vector2}}; S.add(body); body.add(root);
root.traverse(o=>{if(o.isBone)B[o.name.replace('mixamorig','')]=o; if(!o.isMesh)return; o.castShadow=o.receiveShadow=true; o.frustumCulled=false; const m=o.material; if(m.name==='KING'){m.emissive.set('#ff5a0c'); m.emissiveIntensity=1.1;} if(m.name==='CAPE'||m.name==='TABARD'){m.side=2; m.onBeforeCompile=s=>{s.uniforms.wt=wind.t;s.uniforms.ws=wind.s; s.vertexShader='uniform float wt;uniform vec2 ws;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n{float w=smoothstep(.74,.08,position.y);w*=w;transformed.x+=w*(ws.x+.014*sin(wt*1.3+position.y*7.));transformed.z+=w*(ws.y+.016*sin(wt*1.9+position.x*9.+position.y*5.));}');};}});
root.updateMatrixWorld(true);
const mx=new THREE.AnimationMixer(root), A={}; for(const c of g.animations){const a=A[c.name]=mx.clipAction(c); a.play(); a.setEffectiveWeight(c.name==='idle'?1:0);}
// the nose sits on the mask and belongs to the head
const nose=new Nose(info.surf), back=new Nose(info.surf), nb=new THREE.Group; nb.position.set(...info.nose); nb.add(nose.mesh); S.add(nb); nb.updateMatrixWorld(); const headRest=B.Head.getWorldQuaternion(Q()).invert(); B.Head.attach(nb); const poll=new THREE.Object3D; poll.position.set(0,.905,-.088); S.add(poll); poll.updateMatrixWorld(); B.Head.attach(poll); S.add(back.mesh); back.mesh.visible=false;

const sfx={}; let AC; function audio(){if(AC)return; AC=shell.ac(); for(const n of ['grow','shot','clang','back','pluck'])fetch(`king/sfx/${n}.mp3`).then(r=>r.ok?r.arrayBuffer():Promise.reject()).then(b=>AC.decodeAudioData(b)).then(b=>sfx[n]=b).catch(()=>{});}
function play(n,g=1,r=1){shell.log?.push([T,n,g,r]); if(!AC||!sfx[n])return; const s=AC.createBufferSource(),v=AC.createGain(); s.buffer=sfx[n]; s.playbackRate.value=r; v.gain.value=g; s.connect(v).connect(shell.out); s.start();}
let word=''; function name(w){if(word===w)return; const first=!word; word=w; h1.setAttribute('aria-label',w[0]+w.slice(1).toLowerCase()); const put=()=>{h1.innerHTML=`<span aria-hidden="true">${w}</span>`;}; if(first)return put(); h1.classList.add('flip'); setTimeout(()=>{put(); h1.classList.add('flip'); void h1.offsetWidth; h1.classList.remove('flip');},160);} name('KING');

// ---------- the scene is a short play: rest -> oath -> nose -> shrug
const ANG=1.30, REST=.155; let T=0, act='rest', t0=0, said='', cues=[], L=REST, LT=REST, Lv=0, soft=1, fat=1, bend=0, bv=0, L2=0, pull=0, tall=false, vis=1.2, nod=0, nv=0, yawB=.34, oath=0, shrug=0, wd=0;
const ptr=new THREE.Vector2, view=[{p:V(),q:V()},{p:V(),q:V()}], dir=V(0,0,1), want=V(), kick=V(), kv=V(), a=V(),b=V(),c=V(), q=Q(),q2=Q(), swayV=new THREE.Vector2;
const out=()=>V(Math.sin(ANG),tall?-.05:-.012,Math.cos(ANG)).normalize();
function size(){const w=innerWidth,h=innerHeight; tall=w/h<.8; R.setSize(w,h,false); cam.aspect=w/h; cam.updateProjectionMatrix(); const t=Math.tan(cam.fov*Math.PI/360), D0=Math.max(.68/t,(tall?.40:.58)/(t*cam.aspect))+.15, D1=tall?.45/(t*cam.aspect):Math.max(.48/t,.62/(t*cam.aspect));
  view[0].q.set(0,tall?.50:.385,0); view[0].p.set(0,.47,D0); if(tall){view[1].q.set(.05,.62,0);view[1].p.set(.05,.68,D1);}else{const hw=D1*t*cam.aspect; view[1].q.set(hw*.35,.665,0);view[1].p.set(hw*.35,.71,D1);}
  // how much nose fits between the face and the edge of the screen
  cam.position.copy(view[1].p); cam.lookAt(view[1].q); cam.updateMatrixWorld(); const o=V(.09,.885,.03),d=out(); vis=.3; while(vis<4&&a.copy(d).multiplyScalar(vis).add(o).project(cam).x<1)vis+=.02;}
addEventListener('resize',size); size();
const cue=(t,f)=>cues.push([T+t,f]);
function grow(to,g,r){LT=to; soft=1; nv-=1.7; bv+=.5*(Math.random()<.5?-1:1); play('grow',g,r);}
function swear(text){said=text; audio(); AC?.resume?.(); const again=act!=='rest'; cues=[]; if(again)retract(); act='oath'; form.classList.add('busy'); inp.blur(); const d=again?.55:0;
  cue(d,()=>{act='oath';t0=T;}); const full=(tall?'':'in 2027 i will ')+text.toLowerCase();
  cue(d+.05,()=>{const r=.0118*FAT(); nose.write(full,.10,vis-.10-(tall?.02:.10),r);});
  cue(d+.95,()=>grow(.30,.7,1)); cue(d+1.35,()=>grow(vis*.42,.85,.95)); cue(d+1.85,()=>grow(vis*.70,1,.88));
  cue(d+2.75,()=>{LT=vis+.75; soft=0; nv-=3.4; kv.set(-.35,.1,-.2); play('shot',1); name('LIAR'); h1.classList.add('aside');});
  cue(d+3.95,()=>{pull=1; play('grow',.5,1.25);}); cue(d+4.20,()=>{nv+=6.5; bv+=2.6; kv.set(.3,-.12,0); play('clang',.9);});
  cue(d+4.75,()=>{act='shrug'; shell.done('king'); form.classList.remove('busy'); btn.textContent='Swear again'; inp.value=''; inp.placeholder=tall?'something else':'promise something else';});}
const FAT=()=>tall?2.7:2.3;
function retract(){act='rest'; LT=REST; soft=2; pull=0; bv=0; play('back',.8); name('KING'); h1.classList.remove('aside');}
form.addEventListener('submit',e=>{e.preventDefault(); if(!form.classList.contains('busy'))swear((inp.value.trim()||(act==='rest'?inp.placeholder:'try again')).replace(/[.!]+$/,''));});
inp.addEventListener('input',()=>{if(act==='shrug'){cues=[];retract();btn.textContent='Swear it';} else if(act==='rest'){LT=REST+.0022*inp.value.length; soft=1; bv+=.12;}});
if(window.visualViewport)visualViewport.addEventListener('resize',()=>{const k=innerHeight-visualViewport.height; form.style.bottom=k>120?k+10+'px':'';});
// the long nose is a string: cross it and it hums
if(tall)inp.placeholder='go to the gym'; let last=null; function move(x,y){ptr.set(x/innerWidth*2-1,1-y/innerHeight*2); if(L<.4){last=null;return;} nose.mesh.getWorldPosition(a); a.project(cam); b.set(0,0,nose.tip); nose.mesh.localToWorld(b); if(b.z>cam.position.z-.1)return; b.project(cam); const u=(ptr.x-a.x)/(b.x-a.x), s=u>.05&&u<1?Math.sign(ptr.y-mix(a.y,b.y,u)):null; if(s&&last&&s!==last){bv+=s*2.2*Math.min(1,u+.3); play('pluck',.5,1.5-u*.7);} last=s;}
stage.addEventListener('pointermove',e=>move(e.clientX,e.clientY)); stage.addEventListener('pointerdown',e=>{last=null;move(e.clientX,e.clientY);});

function tick(dt){T+=dt; const e=r=>1-Math.exp(-dt*r); for(let i=0;i<cues.length;)if(cues[i][0]<=T)cues.splice(i,1)[0][1]();else i++;
  const on=act!=='rest'; oath+=((act==='oath'?1:0)-oath)*e(6.5); shrug+=((act==='shrug'?1:0)-shrug)*e(7); A.oath.setEffectiveWeight(oath); A.shrug.setEffectiveWeight(shrug); A.idle.setEffectiveWeight(Math.max(0,1-oath-shrug)); mx.update(dt);
  // nose length: a dry spring while it creaks out, a straight shot at the end, a snap on the way back
  const n=Math.max(1,Math.round(dt*240)),h=dt/n,[k1,c1]=soft===0?[260,34]:soft===2?[520,26]:[900,42]; for(let i=0;i<n;i++){Lv+=(k1*(LT-L)-c1*Lv)*h; L=Math.max(.06,L+Lv*h); const wn=mix(46,17,clamp((L-.3)/1.2,0,1)); bv+=(-wn*wn*bend-2.6*bv)*h; bend+=bv*h; nv+=(-190*nod-15*nv)*h; nod+=nv*h;}
  fat+=((L>.25?1+(FAT()-1)*clamp((L-.2)/.4,0,1):1)-fat)*e(18); nose.set(L,fat,clamp(bend,-.35,.35)*.45); nose.u.heat.value+=((soft===0&&act==='oath'?0:act==='oath'&&L>.25?1:0)-nose.u.heat.value)*e(soft===0?1.3:14); nose.u.box.value.w=act==='rest'?Math.max(0,nose.u.box.value.w-dt*8):1;
  // body turns with the lie, the mask aims the nose
  const yb=on?.62:.30+ptr.x*.16; yawB+=(yb-yawB)*e(5); body.rotation.y=yawB; body.updateMatrixWorld(true); if(on)want.copy(out()); else want.set(Math.sin(.42+ptr.x*.55),clamp((ptr.y-.1)*.30,-.28,.2),Math.cos(.42+ptr.x*.55)).normalize(); dir.lerp(want,e(on?9:7)).normalize();
  B.Head.getWorldQuaternion(q).multiply(headRest); a.set(0,0,1).applyQuaternion(q); c.copy(dir); q2.setFromUnitVectors(a,c); const ax=V(q2.x,q2.y,q2.z), an=2*Math.atan2(ax.length(),q2.w); if(an>1e-4)ax.normalize(); else ax.set(0,1,0);
  const spin=(bone,ang,axis)=>{bone.parent.getWorldQuaternion(q); const w=q.clone().invert(); bone.quaternion.premultiply(w.multiply(q2.setFromAxisAngle(axis,ang)).multiply(q)); bone.updateMatrixWorld(true);};
  spin(B.Neck,an*.4,ax); spin(B.Head,an*.6,ax); const side=c.set(-dir.z,0,dir.x).normalize().negate(); spin(B.Neck,nod*.35,side); spin(B.Head,nod*.65,side);
  // the letters are burned into whichever side the viewer sees
  nose.mesh.worldToLocal(a.copy(cam.position)); a.z=0; a.normalize(); nose.u.face.value.set(a.x,a.y);
  // it leaves on the right and comes back from the left
  L2+=((pull?1.7:0)-L2)*(pull?e(16):e(20)); back.mesh.visible=L2>.05; if(back.mesh.visible){poll.getWorldPosition(b); const d=out(); d.y=0; d.normalize(); if(Math.abs(L2-back.len)>.0008)back.set(Math.max(.1,L2),FAT(),0); back.mesh.position.copy(b).addScaledVector(d,-1.7-info.surf[0]*-1); back.mesh.quaternion.setFromUnitVectors(a.set(0,0,1),d);}
  swayV.set(-(yb-yawB)*.10+oath*.02,-.02*on-nod*.12); wind.s.value.lerp(swayV,e(4)); wind.t.value=T;
  wd+=((on?1:0)-wd)*e(on?3.2:4.2); const w=ss(wd,0,1); kv.addScaledVector(kick,-240*dt).multiplyScalar(Math.exp(-12*dt)); kick.addScaledVector(kv,dt); cam.position.lerpVectors(view[0].p,view[1].p,w).add(kick); cam.position.x+=ptr.x*.10*(1-w*.6); cam.position.y+=ptr.y*.03; a.lerpVectors(view[0].q,view[1].q,w).addScaledVector(kick,.8); cam.lookAt(a); cam.updateMatrixWorld();
}
let pt=performance.now(); function loop(n){const dt=clamp((n-pt)/1000,.001,.05); pt=n; tick(dt); R.render(S,cam); if(run)requestAnimationFrame(loop);}
tick(1/60); await shell.warm(R,S,cam,THREE); R.render(S,cam); $('.load').remove(); 
const t_={tick,render:()=>R.render(S,cam),R,S,cam,B,nose,swear,at:move,get T(){return T},get L(){return [L,vis,act]}};
return {t:t_,start(){if(!run){run=true;pt=performance.now();requestAnimationFrame(loop);}},stop(){run=false;inp.blur();}};
}
