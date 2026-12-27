// Poke the Boss, probe 2: the four-armed oni. Written by Claude (Opus 5.6).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {Arm,Trail,WIND,CUT} from './arms.js';
export default async function(host,shell){
const $=s=>host.querySelector(s), stage=host, V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z), clamp=THREE.MathUtils.clamp, ss=THREE.MathUtils.smoothstep, P=new URLSearchParams(location.search);
for(const [k,v] of [['bg','--bg'],['nm','--name']])if(P.get(k))host.style.setProperty(v,'#'+P.get(k));
let run=false; const touch=matchMedia('(pointer:coarse)').matches;
const R=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'}); R.setPixelRatio(Math.min(devicePixelRatio,touch?1.75:2)); R.shadowMap.enabled=true; R.shadowMap.type=THREE.PCFSoftShadowMap; R.toneMapping=THREE.ACESFilmicToneMapping; stage.insertBefore(R.domElement,$('.hint'));
const S=new THREE.Scene, cam=new THREE.PerspectiveCamera(24,1,.1,30), look=V(0,.5,0);
{const e=new THREE.Scene, box=(p,s,c,i)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(...s),new THREE.MeshBasicMaterial({color:new THREE.Color(c).multiplyScalar(i),side:2})); m.position.set(...p); m.lookAt(0,0,0); e.add(m);};
 e.add(new THREE.Mesh(new THREE.SphereGeometry(12,24,16),new THREE.MeshBasicMaterial({side:THREE.BackSide,color:'#8a7358'})));
 box([-5,5,6],[4,5],'#fff4e2',8); box([7,2,3],[1.6,8],'#ffe0b0',6); box([-7,2,-3],[2,8],'#ffd08a',7); box([6,4,-6],[4,6],'#ffd08a',8); box([0,-6,3],[8,3],'#d98a10',1.6);
 S.environment=new THREE.PMREMGenerator(R).fromScene(e,.02).texture; S.environmentIntensity=1.05;}
const key=new THREE.DirectionalLight('#fff1dd',3.4); key.position.set(-1.5,2.6,2.5); key.castShadow=true; key.shadow.mapSize.set(touch?1024:2048,touch?1024:2048); Object.assign(key.shadow.camera,{left:-1.2,right:1.2,top:1.3,bottom:-1.1,near:.4,far:7}); key.shadow.radius=4; key.shadow.normalBias=.008; key.shadow.bias=-.0004; S.add(key);
for(const [p,c,i] of [[[1.8,1.7,-2],'#ffcf80',3.2],[[-2.2,1.4,-1.6],'#ffcf80',2.4]]){const l=new THREE.DirectionalLight(c,i); l.position.set(...p); S.add(l);}
const fl=new THREE.Mesh(new THREE.PlaneGeometry(14,14),new THREE.ShadowMaterial({color:'#5a2400',opacity:.42})); fl.rotation.x=-Math.PI/2; fl.receiveShadow=true; S.add(fl);

const dl=new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/');
const [g,info]=await Promise.all([new GLTFLoader().setDRACOLoader(dl).loadAsync('oni/oni.glb'),fetch('oni/oni.json').then(r=>r.json())]);
const root=g.scene, B={}; S.add(root); root.traverse(o=>{if(o.isBone)B[o.name.replace('mixamorig','')]=o; if(o.isMesh){o.castShadow=o.receiveShadow=true;o.frustumCulled=false;const m=o.material; m.metalness=.55; m.roughness=.95; if(o.name==='BLADES'){const b=o.material=m.clone(); b.color.setScalar(1.7); b.metalness=.35; b.roughness=.6; b.emissive.set('#fff3dc'); b.emissiveMap=b.map; b.emissiveIntensity=.55;}}}); root.updateMatrixWorld(true);
const rest={}; for(const n of ['Spine','Spine1','Spine2','Neck','Head','Hips'])rest[n]=B[n].quaternion.clone();
const arms=[['LeftUpper',1,1,17],['RightLower',-1,0,13],['RightUpper',-1,1,15],['LeftLower',1,0,12]].map(([n,sg,up,w],i)=>{const sd=sg>0?'Left':'Right'; return new Arm(up?[sd+'UpperArmC',sd+'UpperForeC',sd+'UpperHandC']:[sd+'Arm',sd+'ForeArm',sd+'Hand'],B,info[up?sd+'UpperHandC':'mixamorig:'+sd+'Hand'],{sg,up,w,i,eye:cam.position});});
// dark stuffing inside the armour: hairline cracks and wrists show iron, not the page
{const dark=new THREE.MeshStandardMaterial({color:'#17110e',roughness:.7,metalness:.2}), wp=n=>B[n].getWorldPosition(V()), put=(n,m)=>{m.castShadow=false;m.receiveShadow=true;S.add(m);m.updateMatrixWorld();B[n].attach(m);};
 const rod=(n,e,rad,x=0)=>{const p=wp(n),q=e.isVector3?e:wp(e),d=q.clone().sub(p),L=d.length(); const m=new THREE.Mesh(new THREE.CapsuleGeometry(rad,Math.max(.001,L-x),4,12),dark); m.position.copy(p).add(q).multiplyScalar(.5); m.quaternion.setFromUnitVectors(V(0,1,0),d.normalize()); put(n,m);};
 const egg=(n,c,r)=>{const m=new THREE.Mesh(new THREE.SphereGeometry(1,20,14),dark); m.position.set(...c); m.scale.set(...r); put(n,m);};
 egg('Spine2',[0,.645,-.055],[.082,.075,.044]); egg('Spine',[0,.565,-.045],[.075,.075,.050]); egg('Hips',[0,.475,-.045],[.080,.075,.050]); egg('Head',[0,.822,-.040],[.026,.036,.030]);
 for(const s of ['Left','Right']){rod(s+'UpLeg',s+'Leg',.040); rod(s+'Leg',s+'Foot',.026); rod(s+'UpperArmC',s+'UpperForeC',.026); rod(s+'UpperForeC',s+'UpperHandC',.012,.02); const h=wp(s+'UpperHandC'); egg(s+'UpperHandC',[h.x,h.y,h.z],[.011,.011,.011]);}}
const trails=arms.map(()=>new Trail(S,'#fff8e6'));

// ---------- pointer: a point floating in front of him
const ray=new THREE.Raycaster, ptr=new THREE.Vector2, px={x:innerWidth/2,y:innerHeight*.45}, plane=new THREE.Plane(V(0,0,1),-.72), cur=V(0,.6,.72), aimAt=V(0,.6,.72), t1=V(),t2=V(); let used=false,down=false,first=true,hits=[],next=0,queue=[],kick=V(),kv=V(),sayT;
function point(out){ray.setFromCamera(ptr,cam); ray.ray.intersectPlane(plane,out); out.x=clamp(out.x,-1.3,1.3); out.y=clamp(out.y,.02,1.35); return out;}
function say(t,ms=0){const h=$('.hint'); clearTimeout(sayT); h.textContent=t; h.style.opacity=1; if(ms)sayT=setTimeout(()=>h.style.opacity=0,ms);}
const sfx={}; let AC; function audio(){if(AC)return; AC=shell.ac(); for(const n of ['cut1','cut2','cut3','all'])fetch(`oni/sfx/${n}.mp3`).then(r=>r.ok?r.arrayBuffer():Promise.reject()).then(b=>AC.decodeAudioData(b)).then(b=>sfx[n]=b).catch(()=>{});}
function play(n,g=1,r=1){shell.log?.push([T,n,g,r]); if(!AC||!sfx[n])return; const s=AC.createBufferSource(),v=AC.createGain(); s.buffer=sfx[n]; s.playbackRate.value=r; v.gain.value=g; s.connect(v).connect(shell.out); s.start();}
function move(e){px.x=e.clientX;px.y=e.clientY; ptr.set(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2); used=true; if(e.pointerType==='mouse')$('.cur').style.opacity=1;}
// the cut is real for the page too: the name splits along it
const halves=[...host.querySelectorAll('h1 span')], marks=Array.from({length:6},()=>{const d=document.createElement('div');d.className='cut';stage.append(d);return d;}); let mk=0; const split={x:0,v:0,on:0,dx:1,dy:0}; halves[1].style.visibility='hidden';
function slash(x,y,an){const m=marks[mk++%marks.length]; m.dataset.t=T; m.style.transform=`translate(${x}px,${y}px) rotate(${an}rad)`; m._a=[x,y,an]; m._t=T;
  const dx=Math.cos(an),dy=Math.sin(an),F=4000,pt=(u,v)=>`${(x+dx*u-dy*v).toFixed(1)}px ${(y+dy*u+dx*v).toFixed(1)}px`; halves[0].style.clipPath=`polygon(${pt(-F,0)},${pt(F,0)},${pt(F,-F)},${pt(-F,-F)})`; halves[1].style.clipPath=`polygon(${pt(-F,-.5)},${pt(F,-.5)},${pt(F,F)},${pt(-F,F)})`; halves[1].style.visibility='visible'; Object.assign(split,{on:T+.75,dx,dy});}
function hit(arm,C,x,y,dt=0){queue.push({t:T+dt,arm,C:C.clone(),x,y});}
function press(){down=true; const C=point(V()), now=T; hits=hits.filter(t=>now-t<2.6); hits.push(now);
  if(first){first=false;say('Faster');}
  if(hits.length>=5&&!queue.length){hits=[];say('All four',1800); play('all',.9); shell.done('oni'); arms.forEach((a,i)=>hit(a,C,px.x,px.y,.02+i*.085)); return;}
  const side=C.x>=0?1:-1, order=[[side,1],[-side,0],[-side,1],[side,0]]; for(let k=0;k<4;k++){const [sg,up]=order[(next+k)%4], a=arms.find(a=>a.sg===sg&&a.up===up); if(!a.busy){next=(next+k+1)%4; hit(a,C,px.x,px.y); break;}}}
const lift=()=>{down=false;};
stage.addEventListener('pointermove',move); stage.addEventListener('pointerdown',e=>{audio();AC?.resume?.();move(e);press();try{stage.setPointerCapture(e.pointerId)}catch{}}); addEventListener('pointerup',lift); addEventListener('pointercancel',lift);

function size(){const w=innerWidth,h=innerHeight,tall=w/h<.8; R.setSize(w,h,false); cam.aspect=w/h; const t=Math.tan(cam.fov*Math.PI/360); cam.userData.d=Math.max(.535/t,(tall?.44:.58)/(t*cam.aspect))+.15; look.y=tall?.60:.49; cam.updateProjectionMatrix();} addEventListener('resize',size); size();
const X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1),q1=new THREE.Quaternion, turn=(n,ax,a)=>B[n].quaternion.multiply(q1.setFromAxisAngle(ax,a)); let T=0,cx=0,cy=0,yaw=0,pit=0,hy=0,hp=0,lean=0,lv=0,tw=0,twv=0;
function tick(dt){T+=dt; const e=r=>1-Math.exp(-dt*r);
  if(used)point(aimAt); else aimAt.set(.55*Math.sin(T*.9),.62+.24*Math.sin(T*1.43),.72); cur.lerp(aimAt,e(20));
  for(let i=queue.length-1;i>=0;i--)if(queue[i].t<=T){const k=queue.splice(i,1)[0]; k.arm.strike(k.C); k.arm.mark={x:k.x,y:k.y}; lv-=1.6; twv-=k.arm.sg*2.2;}
  // body looks at the point, coils before a cut and throws its weight into it
  const busy=arms.filter(a=>a.busy), a0=busy[0]; let L=0,W=0; if(a0){const w=a0.s<WIND; L=w?-.05:.17; W=(w?.16:-.24)*a0.sg;} lv+=(170*(L-lean)-17*lv)*dt; lean+=lv*dt; twv+=(210*(W-tw)-19*twv)*dt; tw+=twv*dt;
  yaw+=(clamp(cur.x*.5,-.42,.42)-yaw)*e(5); pit+=(clamp((.6-cur.y)*.22,-.1,.16)-pit)*e(5); hy+=(clamp(Math.atan2(cur.x,1.0)*.75,-.6,.6)-hy)*e(9); hp+=(clamp((.86-cur.y)*.45,-.22,.38)-hp)*e(9); const br=Math.sin(T*1.6);
  for(const n in rest)B[n].quaternion.copy(rest[n]); turn('Spine',Y,(yaw+tw)*.5); turn('Spine1',Y,(yaw+tw)*.5); turn('Spine',X,pit*.5+lean*.6); turn('Spine1',X,pit*.5+lean*.4+br*.012); turn('Neck',Y,(hy-yaw)*.4-tw*.4); turn('Head',Y,(hy-yaw)*.6-tw*.4); turn('Head',X,hp-pit-lean*.7-br*.01);
  root.updateMatrixWorld(true); for(const a of arms)a.frame(); const n=Math.max(1,Math.round(dt*360)),h=dt/n;
  for(let i=0;i<n;i++)for(const a of arms){const s0=a.s; a.step(h,cur,T); if(a.busy&&s0<WIND+CUT*.42&&a.s>=WIND+CUT*.42){t1.copy(a.S).project(cam);t2.copy(a.E).project(cam); const an=Math.atan2(-(t2.y-t1.y)*innerHeight,(t2.x-t1.x)*innerWidth); slash(a.mark.x,a.mark.y,an); play(['cut1','cut2','cut3'][a.i%3],.75,.94+.04*a.i); kv.set((t2.x-t1.x)*.22,(t2.y-t1.y)*.22,-.5);}}
  for(const a of arms)a.apply(); root.updateMatrixWorld(true); arms.forEach((a,i)=>trails[i].draw(a.trail));
  // page: slash lines and the split name
  for(const m of marks){const k=T-(m._t??-9); if(k<.24){m.style.opacity=1; m.style.transform=`translate(${m._a[0]}px,${m._a[1]}px) rotate(${m._a[2]}rad) scale(${.25+.75*ss(k,0,.05)},${Math.max(.02,1-k/.22)})`;} else m.style.opacity=0;}
  const to=T<split.on?1:0; split.v+=((to?900:160)*(to-split.x)-(to?42:22)*split.v)*dt; split.x+=split.v*dt; const o=split.x*Math.min(innerWidth,innerHeight)*.045; halves[0].style.transform=`translate(${split.dx*o}px,${split.dy*o}px)`; halves[1].style.transform=`translate(${-split.dx*o}px,${-split.dy*o}px)`; if(!to&&Math.abs(split.x)<.002&&Math.abs(split.v)<.02&&halves[1].style.visibility==='visible'){halves[1].style.visibility='hidden';halves[0].style.clipPath='none';}
  kv.addScaledVector(kick,-260*dt).multiplyScalar(Math.exp(-13*dt)); kick.addScaledVector(kv,dt);
  const k=e(4); cx+=(ptr.x*.13-cx)*k; cy+=(ptr.y*.05-cy)*k; const D=cam.userData.d; cam.position.set(Math.sin(cx)*D+kick.x,.34+cy+kick.y,Math.cos(cx)*D+kick.z); t2.copy(look); t2.x+=kick.x*.7; t2.y+=kick.y*.7; cam.lookAt(t2); cam.updateMatrixWorld();
  $('.cur').style.transform=`translate(${px.x}px,${px.y}px) scale(${down?.62:1})`;
}
let last=performance.now(); function loop(n){const dt=Math.min(.05,Math.max(.001,(n-last)/1000)); last=n; tick(dt); R.render(S,cam); if(run)requestAnimationFrame(loop);}
tick(1/60); await shell.warm(R,S,cam,THREE); R.render(S,cam); $('.load').remove(); say(touch?'Tap to strike':'Click to strike'); 
const t_={tick,render:()=>R.render(S,cam),R,S,cam,B,arms,press,lift,at:(x,y)=>move({clientX:x,clientY:y}),get T(){return T}};
return {t:t_,start(){if(!run){run=true;last=performance.now();requestAnimationFrame(loop);}},stop(){run=false;lift();}};
}
