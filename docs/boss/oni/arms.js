// Four sword arms: each one follows a point with its own spring, and cuts through it on demand. Written by Claude (Opus 5.6).
import * as THREE from 'three';
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z), Q=()=>new THREE.Quaternion, ss=THREE.MathUtils.smoothstep;
const a=V(),b=V(),c=V(),t=V(),q=Q(),p=Q();
// turn direction d toward e, at most max radians, by share k
function toward(d,e,k,max,out){const an=d.angleTo(e); if(an<1e-4)return out.copy(d); const s=Math.min(an*k,max); a.crossVectors(d,e); if(a.lengthSq()<1e-8)a.set(0,1,0); return out.copy(d).applyAxisAngle(a.normalize(),s);}
export const WIND=.12, CUT=.10, HOLD=.13;
export class Arm{
  constructor(names,B,blade,o){Object.assign(this,o); this.b=names.map(n=>B[n]); const [A,F,H]=this.b; this.rest=this.b.map(x=>x.quaternion.clone());
    const wp=x=>x.getWorldPosition(V()); this.A0=wp(A);this.E0=wp(F);this.H0=wp(H); this.l1=this.A0.distanceTo(this.E0); this.l2=this.E0.distanceTo(this.H0);
    this.dl=F.position.clone().normalize(); this.dl2=H.position.clone().normalize(); const tip=V(...blade.tip), d=tip.clone().sub(this.H0); this.L=d.length(); this.bl=d.clone().normalize().applyQuaternion(H.getWorldQuaternion(Q()).invert());
    this.pr=A.parent.getWorldQuaternion(Q()).invert(); this.r0=this.H0.clone().sub(this.A0); this.pole=this.E0.clone().sub(this.A0); this.R=this.r0.length();
    this.h=this.H0.clone();this.hv=V();this.d=d.normalize();this.dv=V();this.s=-1;this.C=V();this.trail=[]; this.S=V();this.E=V(); this.shoulder=V();this.turn=Q();
  }
  strike(C){this.s=0;this.C.copy(C); const u=this.up?1:-1; this.S.set(this.sg*.62,u*.60,-.25).add(C); this.E.set(-this.sg*.62,-u*.52,-.18).add(C); this.trail.length=0;}
  get busy(){return this.s>=0;}
  // one small step of time; returns the tip
  step(h,cur,T){
    const st=this.s>=0; if(st)this.s+=h; const s=this.s, cutting=st&&s>WIND&&s<WIND+CUT+.05; let aim=c,k=this.up?.42:.45,mx=this.up?.62:.8,w=this.w;
    if(st){const u=s<WIND?0:ss(s,WIND,WIND+CUT); aim.lerpVectors(this.S,this.E,u); aim.z+=.22*Math.sin(Math.PI*u); k=.75; mx=this.up?.8:1.05; w=s<WIND?46:62; if(s>WIND+CUT+HOLD)this.s=-1;}
    else {aim.copy(cur); const u=(.36-cur.z)/(this.eye.z-cur.z); aim.lerp(this.eye,u); if(this.up)aim.y-=.16*ss(-aim.x*this.sg,-.05,.30)*ss(aim.y,.45,.65); aim.x+=this.sg*.045+.012*Math.sin(T*1.7+this.i*2); aim.y+=(this.up?.05:-.05)+.012*Math.sin(T*2.1+this.i);}
    // hand: swings round the shoulder toward the target
    t.copy(this.r0).applyQuaternion(this.turn).normalize(); b.copy(aim).sub(this.shoulder).normalize(); toward(t,b,k,mx,t); t.multiplyScalar(this.R*(st?1.02:.97)).add(this.shoulder);
    const z=st?.95:.62; b.copy(t).sub(this.h).multiplyScalar(w*w).addScaledVector(this.hv,-2*z*w); this.hv.addScaledVector(b,h); this.h.addScaledVector(this.hv,h);
    // blade: points at the target, springs on a sphere
    b.copy(aim).sub(this.h).normalize(); if(b.dot(this.d)<-.9)b.addScaledVector(t.set(0,0,1),.6).normalize(); b.sub(this.d).multiplyScalar(w*w).addScaledVector(this.dv,-2*z*w); this.dv.addScaledVector(b,h); this.d.addScaledVector(this.dv,h).normalize(); this.dv.addScaledVector(this.d,-this.dv.dot(this.d));
    if(cutting)this.trail.push({b:this.h.clone().addScaledVector(this.d,this.L*.55),t:this.h.clone().addScaledVector(this.d,this.L*1.03),a:0}); for(const x of this.trail)x.a+=h; while(this.trail.length&&this.trail[0].a>.17)this.trail.shift();
  }
  frame(){const P=this.b[0].parent; P.getWorldQuaternion(q); this.turn.copy(q).multiply(this.pr); this.b[0].getWorldPosition(this.shoulder);}
  apply(){const [A,F,H]=this.b,l1=this.l1,l2=this.l2; A.parent.getWorldQuaternion(q);
    a.copy(this.h).sub(this.shoulder); const L=THREE.MathUtils.clamp(a.length(),Math.abs(l1-l2)*1.05,(l1+l2)*.998); a.normalize(); const x=(l1*l1-l2*l2+L*L)/(2*L), y=Math.sqrt(Math.max(0,l1*l1-x*x));
    b.copy(this.pole).applyQuaternion(this.turn); b.addScaledVector(a,-b.dot(a)).normalize(); const e=b.multiplyScalar(y).addScaledVector(a,x), end=a.multiplyScalar(L).sub(e).normalize(); e.normalize();
    const set=(bone,r,dl,want)=>{p.copy(q).multiply(r); t.copy(dl).applyQuaternion(p); const n=Q().setFromUnitVectors(t,want).multiply(p); bone.quaternion.copy(q.invert()).multiply(n); q.copy(n);};
    set(A,this.rest[0],this.dl,e); set(F,this.rest[1],this.dl2,end); set(H,this.rest[2],this.bl,this.d);}
}
// white crescent behind a cutting blade
export class Trail{
  constructor(S,color){this.n=48; const n=this.n,g=this.g=new THREE.BufferGeometry; g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*6),3)); g.setAttribute('k',new THREE.BufferAttribute(new Float32Array(n*4),2)); const ix=[]; for(let i=0;i<n-1;i++)ix.push(2*i,2*i+1,2*i+2,2*i+1,2*i+3,2*i+2); g.setIndex(ix);
    this.m=new THREE.Mesh(g,new THREE.ShaderMaterial({side:2,transparent:true,depthWrite:false,uniforms:{c:{value:new THREE.Color(color)}},vertexShader:'attribute vec2 k;varying vec2 v;void main(){v=k;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 v;uniform vec3 c;void main(){float w=pow(clamp(1.-v.x,0.,1.),.8);float e=1.-w;float a=smoothstep(e-.02,e+.04,v.y);if(a*w<.01)discard;gl_FragColor=vec4(c,a*min(1.,w*2.2));}'})); this.m.frustumCulled=false; this.m.renderOrder=5; S.add(this.m);}
  draw(tr){const n=this.n,p=this.g.attributes.position,k=this.g.attributes.k; this.m.visible=tr.length>2; if(!this.m.visible)return; for(let i=0;i<n;i++){const f=i/(n-1)*(tr.length-1),j=Math.min(tr.length-2,f|0),u=f-j; a.lerpVectors(tr[j].b,tr[j+1].b,u); b.lerpVectors(tr[j].t,tr[j+1].t,u); const g=(tr[j].a+(tr[j+1].a-tr[j].a)*u)/.17; p.setXYZ(2*i,a.x,a.y,a.z);p.setXYZ(2*i+1,b.x,b.y,b.z);k.setXY(2*i,g,0);k.setXY(2*i+1,g,1);} p.needsUpdate=k.needsUpdate=true;}
}
