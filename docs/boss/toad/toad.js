// Poke the Boss, probe 1: the sumo toad. Written by Claude (Opus 5.6).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {FatField,FatBones,EL,RA} from './fat.js';
export default async function(host,shell){
const $=s=>host.querySelector(s), stage=host, V=(x,y,z)=>new THREE.Vector3(x,y,z), clamp=THREE.MathUtils.clamp, ss=THREE.MathUtils.smoothstep, P=new URLSearchParams(location.search);
if(P.get('bg'))host.style.setProperty('--bg','#'+P.get('bg')); if(P.get('nm'))host.style.setProperty('--name','#'+P.get('nm'));
let run=false; const touch=matchMedia('(pointer:coarse)').matches;
const R=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'}); R.setPixelRatio(Math.min(devicePixelRatio,touch?1.75:2)); R.shadowMap.enabled=true; R.shadowMap.type=THREE.PCFSoftShadowMap; R.toneMapping=THREE.ACESFilmicToneMapping; R.toneMappingExposure=1.0; stage.insertBefore(R.domElement,$('.hint'));
const S=new THREE.Scene, cam=new THREE.PerspectiveCamera(24,1,.1,30), look=V(0,.452,0);
// soft boxes for the shine, painted once
{const e=new THREE.Scene, box=(p,s,c,i)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(...s),new THREE.MeshBasicMaterial({color:new THREE.Color(c).multiplyScalar(i),side:2})); m.position.set(...p); m.lookAt(0,0,0); e.add(m);};
 const room=new THREE.Mesh(new THREE.SphereGeometry(12,24,16),new THREE.MeshBasicMaterial({side:THREE.BackSide,vertexColors:true})), c=[],top=new THREE.Color('#6d5a50'),bot=new THREE.Color('#8a2c18'); const a=room.geometry.attributes.position; for(let i=0;i<a.count;i++){const q=top.clone().lerp(bot,ss(-a.getY(i)/12,-.4,.5)); c.push(q.r,q.g,q.b);} room.geometry.setAttribute('color',new THREE.Float32BufferAttribute(c,3)); e.add(room);
 box([-5,6,6],[5,4],'#fff0dc',9); box([7,3,2],[2,6],'#ffd9b8',5); box([-6,3,-6],[4,6],'#ffe2c4',7); box([6,5,-6],[4,5],'#ffe2c4',7);
 const g=new THREE.PMREMGenerator(R); S.environment=g.fromScene(e,.03).texture; S.environmentIntensity=.62;}
const key=new THREE.DirectionalLight('#fff0dd',3.1); key.position.set(-1.5,2.7,2.4); key.castShadow=true; key.shadow.mapSize.set(touch?1024:2048,touch?1024:2048); Object.assign(key.shadow.camera,{left:-1.1,right:1.1,top:1.5,bottom:-.9,near:.5,far:7}); key.shadow.radius=5; key.shadow.normalBias=.012; key.shadow.bias=-.0004; S.add(key);
const rim=new THREE.DirectionalLight('#ffd2a6',2.6); rim.position.set(1.8,1.7,-2); S.add(rim); const rim2=new THREE.DirectionalLight('#ffe6cf',1.7); rim2.position.set(-2.2,1.4,-1.6); S.add(rim2);
const fl=new THREE.Mesh(new THREE.PlaneGeometry(14,14),new THREE.ShadowMaterial({color:'#5a0f05',opacity:.42})); fl.rotation.x=-Math.PI/2; fl.receiveShadow=true; S.add(fl);
const ring=new THREE.Mesh(new THREE.RingGeometry(.86,.885,128),new THREE.MeshBasicMaterial({color:'#fff1dc',toneMapped:false,transparent:true,opacity:.9})); ring.rotation.x=-Math.PI/2; ring.position.y=.001; S.add(ring);

const FEEL={depth:.105,slap:2.0,size:.15,rel:1.7,wob:1.0}; const fat=new FatField; fat.finger.size=FEEL.size; let bones,wob,mixer,jump,info,body,cloth,base={},root,ready=false,beads=[],hangs=[];
const dl=new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/');
const [g,inf]=await Promise.all([new GLTFLoader().setDRACOLoader(dl).loadAsync('toad/toad.glb'),fetch('toad/toad.json').then(r=>r.json())]);
info=inf; root=g.scene; S.add(root); const B={}; root.traverse(o=>{if(o.isBone)B[o.name.replace('mixamorig','')]=o;}); body=root.getObjectByName('BODY'); cloth=root.getObjectByName('CLOTH');
for(const m of [body,cloth]){ // how much of every point is fat
  const geo=m.geometry,si=geo.attributes.skinIndex,sw=geo.attributes.skinWeight,p=geo.attributes.position,f=new Float32Array(p.count),fb=m.skeleton.bones.map(b=>/^fat_(?!throat)/.test(b.name));
  for(let i=0;i<p.count;i++){let w=0,s=0; for(let k=0;k<4;k++){const q=sw.getComponent(i,k); s+=q; if(fb[si.getComponent(i,k)])w+=q;} const y=p.getY(i),z=p.getZ(i); f[i]=ss(w/(s||1),.08,.5)*(1-ss(y,.47,.545))*ss(z,-.2,-.02)*(m===cloth?.55:1);}
  geo.setAttribute('aFat',new THREE.BufferAttribute(f,1)); m.castShadow=m.receiveShadow=true; m.frustumCulled=false; fat.patch(m.material); m.customDepthMaterial=fat.patch(new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking}));
  const mt=m.material; mt.normalScale.setScalar(m===body?1.15:1); mt.envMapIntensity=1;
  if(m===body){mt.roughness=.92; const o=mt.onBeforeCompile; mt.onBeforeCompile=(s,r)=>{o(s,r); s.fragmentShader='varying float vDent;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
float dn_=clamp(-vDent/.07,0.,1.); diffuseColor.rgb*=mix(vec3(1.),vec3(.80,.47,.40),dn_); diffuseColor.rgb*=1.+clamp(vDent/.05,0.,1.)*.10;`).replace('#include <opaque_fragment>',`float fr_=1.-saturate(dot(normal,normalize(vViewPosition))); outgoingLight+=diffuseColor.rgb*vec3(1.,.34,.16)*(.10+.55*fr_*fr_*fr_);
#include <opaque_fragment>`);};}
}
for(const o of Object.values(B))base[o.name]={o,q:o.quaternion.clone(),p:o.position.clone(),q0:o.quaternion.clone(),p0:o.position.clone()};
mixer=new THREE.AnimationMixer(root); jump=mixer.clipAction(g.animations[0]); jump.setLoop(THREE.LoopOnce); 
root.updateMatrixWorld(true); wob=new FatBones(root);
const inv=body.skeleton.boneInverses[body.skeleton.bones.indexOf(B.Spine)], skinM=new THREE.Matrix4;
// a point that rides on the skin: takes the weights of the nearest vertex
function pin(m,p,wave=1){const a=m.geometry.attributes,q=V();let b=0,d=1e9;for(let i=0;i<a.position.count;i++){const e=q.fromBufferAttribute(a.position,i).distanceToSquared(p);if(e<d){d=e;b=i;}} const j=[],w=[];for(let k=0;k<4;k++){j.push(a.skinIndex.getComponent(b,k));w.push(a.skinWeight.getComponent(b,k));} const s=w.reduce((x,y)=>x+y);
  const o={}; fat.uv(p,o); const f=a.aFat.getX(b)*wave, n=p.clone().sub(EL).divide(RA).divide(RA).normalize(), t=V(), r=V();
  return out=>{out.set(0,0,0); r.copy(p).addScaledVector(n,f*fat.at(o.u??o.x,o.v??o.y)); for(let k=0;k<4;k++){if(!w[k])continue; skinM.multiplyMatrices(m.skeleton.bones[j[k]].matrixWorld,m.skeleton.boneInverses[j[k]]); out.addScaledVector(t.copy(r).applyMatrix4(skinM),w[k]/s);} return out;};}
const proto=n=>{const m=root.getObjectByName(n);m.removeFromParent();return m;}, bp=proto('BEAD_W'),tp=proto('TASSEL_W'),pp=proto('PAPER_W');
for(const b of info.bead){const m=bp.clone(); m.scale.setScalar(b.r/.033); m.quaternion.setFromEuler(new THREE.Euler(b.r*90,b.pin[0]*20,b.pin[2]*9)); m.castShadow=m.receiveShadow=true; S.add(m); const f=pin(body,V(...b.pin),0); beads.push({m,f,r:b.r,x:f(V()),l:f(V()),v:V(),d:V()});}
beads.forEach((b,i)=>b.seg=b.x.distanceTo(beads[(i+1)%beads.length].x));
for(const h of info.hang){const t=/TASSEL/.test(h.n),m=(t?tp:pp).clone(); m.castShadow=m.receiveShadow=true; S.add(m); const q0=info.hang.find(e=>e.n==='PAPER0').pin, ya=t?(h.pin[0]>0?.7:0):Math.atan2(h.pin[0],h.pin[2])-Math.atan2(q0[0],q0[2]); const f=pin(cloth,V(...h.pin)),x=f(V()); hangs.push({m,f,L:h.L,x,q:x.clone().add(V(0,-h.L,0)),v:V(),yaw:new THREE.Quaternion().setFromAxisAngle(V(0,1,0),ya)});}

// ---------- pointer
const ray=new THREE.Raycaster, ptr=new THREE.Vector2(0,0), px={x:innerWidth/2,y:innerHeight/2}, M=new THREE.Matrix4, Mi=new THREE.Matrix4, o_=V(), d_=V(), hitP=V(), uv={}; let down=false,over=false,pokes=[],calm=0,recoil={x:0,y:0,vx:0,vy:0},head={x:0,y:0},puff={x:0,v:0},shake=0,first=true,pressT=0,lastUV=null;
function bellyHit(){ray.setFromCamera(ptr,cam); M.multiplyMatrices(B.Spine.matrixWorld,inv); Mi.copy(M).invert(); o_.copy(ray.ray.origin).applyMatrix4(Mi).sub(EL).divide(RA); d_.copy(ray.ray.direction).transformDirection(Mi).multiplyScalar(1).divide(RA);
  const a=d_.dot(d_),b=o_.dot(d_),c=o_.dot(o_)-1.03,D=b*b-a*c; if(D<0)return false; const t=(-b-Math.sqrt(D))/a; hitP.copy(d_).multiplyScalar(t).add(o_).multiply(RA).add(EL); if(hitP.y>.5&&hitP.y<.6)hitP.y=.5; return hitP.y>.125&&hitP.y<.6;}
let sayT; function say(t,ms=0){const h=$('.hint'); clearTimeout(sayT); h.textContent=t; h.style.opacity=1; if(ms)sayT=setTimeout(()=>h.style.opacity=0,ms);}
const sfx={}; let AC,snd=true; async function audio(){if(AC)return; AC=shell.ac(); for(const n of ['poke1','poke2','let','slam'])fetch(`toad/sfx/${n}.mp3`).then(r=>r.ok?r.arrayBuffer():Promise.reject()).then(b=>AC.decodeAudioData(b)).then(b=>sfx[n]=b).catch(()=>{});}
function play(n,g=1,r=1){shell.log?.push([T,n,g,r]);if(!AC||!sfx[n]||!snd)return; const s=AC.createBufferSource(),v=AC.createGain(); s.buffer=sfx[n]; s.playbackRate.value=r; v.gain.value=g; s.connect(v).connect(shell.out); s.start();}
function move(e){px.x=e.clientX;px.y=e.clientY; ptr.set(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2); if(e.pointerType==='mouse')$('.cur').style.opacity=1;}
function press(){down=true; const now=performance.now(); if(bellyHit()){const f=fat.finger; fat.uv(hitP,uv); f.on=true;f.u=uv.x;f.v=uv.y;f.depth=.03;pressT=now; lastUV={x:uv.x,y:uv.y}; const n=hitP.clone().sub(EL).normalize().negate().transformDirection(M); wob.push(n,FEEL.wob,hitP.clone().applyMatrix4(M)); fat.hit(f.u,f.v,FEEL.slap,.17); recoil.vx+=n.z*-1.1; recoil.vy+=n.x*.9; play(Math.random()<.5?'poke1':'poke2',.7,.92+Math.random()*.2);
    pokes=pokes.filter(t=>now-t<4200); pokes.push(now); if(first){first=false;say('Keep poking');} if(pokes.length>=6&&!jump.isRunning()){pokes=[];leap();}}
  else {ray.setFromCamera(ptr,cam); B.Head.getWorldPosition(o_); o_.y+=.09;o_.z+=.05; if(ray.ray.distanceToPoint(o_)<.17){puff.v+=7; recoil.vx-=1.2; play('let',.4,.7);}}}
function lift(){if(fat.finger.on){fat.finger.on=false; const s=Math.min(1,(performance.now()-pressT)/350); fat.hit(fat.finger.u,fat.finger.v,-FEEL.rel*(.45+.55*s),.17); wob.push(V(0,0,1),.5+.6*s); play('let',.25+.3*s,1);} down=false;}
let landed=true; function leap(){fat.finger.on=false; say('Now he is awake',2600); shell.done('toad'); jump.reset().play(); jump.time=.35; landed=false; puff.v+=5;}
stage.addEventListener('pointermove',move); stage.addEventListener('pointerdown',e=>{audio();AC?.resume?.();move(e);press();try{stage.setPointerCapture(e.pointerId)}catch{}}); addEventListener('pointerup',lift); addEventListener('pointercancel',lift);

function size(){const w=innerWidth,h=innerHeight; R.setSize(w,h,false); cam.aspect=w/h; const t=Math.tan(cam.fov*Math.PI/360), dh=.525/t, dw=(cam.aspect<.8?.515:.585)/(t*cam.aspect); look.y=cam.aspect<.8?.53:.452; cam.userData.d=Math.max(dh,dw)+.25; cam.updateProjectionMatrix();} addEventListener('resize',size); size();
const X=V(1,0,0),Y=V(0,1,0),Q=new THREE.Quaternion, add=(n,ax,a)=>B[n]?.quaternion.multiply(Q.setFromAxisAngle(ax,a)), t1=V(),t2=V(),t3=V();
const HIP=B.Hips.getWorldPosition(V()).y; let T=0,cx=0,cy=0;
function tick(dt){T+=dt;
  // body: rest or jump, then small live moves on top
  for(const b of Object.values(base)){b.o.quaternion.copy(b.q);if(!/^fat_/.test(b.o.name))b.o.position.copy(b.p);}
  if(jump.isRunning())mixer.update(dt); else if(!landed||mixer.time){for(const b of Object.values(base)){b.o.quaternion.slerp(b.q0,1-Math.exp(-dt*8));if(!/^fat_/.test(b.o.name))b.o.position.lerp(b.p0,1-Math.exp(-dt*8));}}
  for(const b of Object.values(base)){b.q.copy(b.o.quaternion);b.p.copy(b.o.position);}
  const on=jump.isRunning(), hold=fat.finger.on?1:0; if(on&&!landed&&jump.time>info.LD){landed=true;shake=1;fat.drop(-1.6);puff.v+=6;play('slam',1);for(const b of beads)b.v.y+=.7+Math.random()*.5;}
  recoil.vx+=(-110*recoil.x-9*recoil.vx+hold*3.2)*dt;recoil.x+=recoil.vx*dt; recoil.vy+=(-110*recoil.y-9*recoil.vy)*dt;recoil.y+=recoil.vy*dt; puff.v+=(-170*puff.x-8*puff.v)*dt;puff.x+=puff.v*dt;
  const br=Math.sin(T*1.5); const k=1-Math.exp(-dt*5); head.x+=(clamp(-ptr.y+.1,-1,1)*.16-head.x)*k; head.y+=(clamp(ptr.x*1.2,-1,1)*.30-head.y)*k;
  add('Spine',X,-recoil.x*.5+br*.008); add('Spine',Y,recoil.y*.5); add('Spine1',X,-recoil.x*.4-br*.012); add('Neck',Y,head.y*.4); add('Head',Y,head.y*.6); add('Head',X,head.x+recoil.x*.6); add('LeftArm',X,br*.02+recoil.x*.25); add('RightArm',X,br*.02+recoil.x*.25);
  const th=B.fat_throat; if(th)th.scale.setScalar(1+clamp(puff.x*.9+(.5+.5*Math.sin(T*2.3))*.05,-.1,.5));
  fat.breath.value=.0045*br; root.updateMatrixWorld(true);
  // finger
  const f=fat.finger; if(f.on){if(bellyHit()){fat.uv(hitP,uv); const kk=1-Math.exp(-dt*22); f.u+=(clamp(uv.x,-.95,.95)-f.u)*kk;f.v+=(clamp(uv.y,-.95,.95)-f.v)*kk; const mu=(uv.x-lastUV.x),mv=(uv.y-lastUV.y); if(Math.abs(mu)+Math.abs(mv)>.002){t1.set(mu,mv,0).multiplyScalar(1.6); wob.push(t1,1);} lastUV.x=uv.x;lastUV.y=uv.y;} f.depth+=(FEEL.depth-f.depth)*(1-Math.exp(-dt*14)); wob.push(t1.set(0,0,-1),dt*3.2);}
  fat.step(dt); wob.step(dt); root.updateMatrixWorld(true);
  // beads hop, strings swing
  for(const b of beads){b.f(t1); const n=Math.ceil(dt*200),h=dt/n; t2.subVectors(t1,b.l).divideScalar(dt); if(t2.length()>9)t2.set(0,0,0); for(let i=0;i<n;i++){t3.lerpVectors(b.l,t1,(i+1)/n); b.v.x+=h*(420*(t3.x-b.x.x)-13*(b.v.x-t2.x));b.v.y+=h*(270*(t3.y-b.x.y)-7*(b.v.y-t2.y));b.v.z+=h*(420*(t3.z-b.x.z)-13*(b.v.z-t2.z));b.x.addScaledVector(b.v,h);} b.l.copy(t1); b.d.subVectors(b.x,t1); if(b.d.y<-.006){b.d.y=-.006;b.v.y=Math.max(b.v.y,t2.y);} b.d.clampLength(0,.07); b.x.addVectors(t1,b.d); b.m.position.copy(b.x);}
  // one string through all beads
  for(let q=0;q<4;q++)for(let i=0;i<beads.length;i++){const a=beads[i],b=beads[(i+1)%beads.length]; t1.subVectors(b.x,a.x); const l=t1.length(),e=l-clamp(l,a.seg*.96,a.seg*1.05); if(Math.abs(e)>1e-5){t1.multiplyScalar(e/l*.5);a.x.add(t1);b.x.sub(t1);}}
  for(const b of beads)b.m.position.copy(b.x);
  for(const h of hangs){h.f(h.x); const n=Math.ceil(dt*240),s=dt/n; for(let i=0;i<n;i++){h.v.y-=14*s; h.v.multiplyScalar(1-4*s); t1.copy(h.q); h.q.addScaledVector(h.v,s); t2.subVectors(h.q,h.x).setLength(h.L); if(t2.z<-.01&&h.x.z>0)t2.z=-.01; h.q.addVectors(h.x,t2); if(h.q.y<.02)h.q.y=.02; h.v.subVectors(h.q,t1).divideScalar(s).clampLength(0,5);} h.m.position.copy(h.x); h.m.quaternion.setFromUnitVectors(t3.set(0,-1,0),t2.subVectors(h.q,h.x).normalize()).multiply(h.yaw);}
  // camera
  cx+=(ptr.x*.16-cx)*k; cy+=(ptr.y*.07-cy)*k; shake*=Math.exp(-dt*6); const D=cam.userData.d, up=on?Math.max(0,B.Hips.getWorldPosition(t1).y-HIP)*.8:0; cam.position.set(Math.sin(cx)*D,.33+cy,Math.cos(cx)*D); cam.position.y+=shake*.05*Math.sin(T*61); t2.copy(look); t2.y+=up+shake*.03*Math.sin(T*47); cam.lookAt(t2);
  $('.cur').style.transform=`translate(${px.x}px,${px.y}px) scale(${down?.62:1})`;
}
let last=performance.now(); const perf=[]; function loop(n){const dt=Math.min(.05,Math.max(.001,(n-last)/1000)); perf.push(n-last); if(perf.length>120)perf.shift(); last=n; tick(dt); R.render(S,cam); if(run)requestAnimationFrame(loop);}
tick(1/60); await shell.warm(R,S,cam,THREE); R.render(S,cam); $('.load').remove(); $('.hint').style.opacity=1; 
// test handles: step time by hand, press at a screen point
const t_={FEEL,tick,render:()=>R.render(S,cam),R,S,cam,fat,wob,B,leap,jump,perf,body,cloth,run:(s)=>{for(let i=0;i<s*60;i++)tick(1/60);R.render(S,cam);},at:(x,y)=>move({clientX:x,clientY:y}),press,lift,look,key};
return {t:t_,start(){if(!run){run=true;last=performance.now();requestAnimationFrame(loop);}},stop(){run=false;lift();}};
}
