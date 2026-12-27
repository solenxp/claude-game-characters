// Live fat: a wave field wrapped around the belly + the big slow wobble on bones. Written by Claude (Opus 5.6).
import * as THREE from 'three';
export const EL=new THREE.Vector3(0,.35,.02), RA=new THREE.Vector3(.268,.243,.243);   // belly ellipsoid, model space, front = +z
const N=88, R=1.32, H=2*R/N;
export class FatField{
  constructor(){
    this.h=new Float32Array(N*N); this.v=new Float32Array(N*N); this.lap=new Float32Array(N*N); this.half=new Uint16Array(N*N); this.mask=new Float32Array(N*N);
    for(let j=0;j<N;j++)for(let i=0;i<N;i++){const r=Math.hypot((i+.5)*H-R,(j+.5)*H-R); this.mask[j*N+i]=1-THREE.MathUtils.smoothstep(r,1.02,1.28);}
    this.tex=new THREE.DataTexture(this.half,N,N,THREE.RedFormat,THREE.HalfFloatType); this.tex.minFilter=this.tex.magFilter=THREE.LinearFilter; this.tex.needsUpdate=true;
    this.finger={on:false,u:0,v:0,depth:0,size:.25}; this.acc=0; this.energy=0;
  }
  uv(p,o){const x=(p.x-EL.x)/RA.x,y=(p.y-EL.y)/RA.y,z=(p.z-EL.z)/RA.z,l=Math.hypot(x,y,z)||1,d=1/Math.max(.12,1+z/l); o.x=x/l*d;o.y=y/l*d;return o;}
  // a slap: throws the skin inwards and lets it travel
  hit(u,v,s,size=.2){for(let j=0;j<N;j++)for(let i=0;i<N;i++){const r=((i+.5)*H-R-u)**2+((j+.5)*H-R-v)**2,q=r/(size*size); this.v[j*N+i]+=-s*(1-.55*q)*Math.exp(-q*.5)*this.mask[j*N+i];}}
  drop(s){for(let j=0;j<N;j++)for(let i=0;i<N;i++){const y=(j+.5)*H-R,x=(i+.5)*H-R; this.v[j*N+i]+=s*Math.exp(-((y+.75)**2)/.09)*(1+.25*Math.sin(x*5))*this.mask[j*N+i];}}
  step(dt){
    this.acc=Math.min(this.acc+dt,.05); const S=1/300,h=this.h,v=this.v,L=this.lap,m=this.mask,f=this.finger;
    const c2=(1.75/H)**2, k=70, d=2.0, visc=.0062/(H*H);
    while(this.acc>=S){this.acc-=S;
      for(let j=1;j<N-1;j++)for(let i=1,a=j*N+1;i<N-1;i++,a++)L[a]=(h[a-1]+h[a+1]+h[a-N]+h[a+N]-4*h[a])*c2+(v[a-1]+v[a+1]+v[a-N]+v[a+N]-4*v[a])*visc;
      let e=0;
      for(let j=1;j<N-1;j++)for(let i=1,a=j*N+1;i<N-1;i++,a++){
        if(!m[a])continue; let F=L[a]-k*h[a]-d*v[a]-1.6e5*h[a]*h[a]*h[a];
        if(f.on){const x=(i+.5)*H-R-f.u,y=(j+.5)*H-R-f.v,q=(x*x+y*y)/(f.size*f.size); if(q<9){const g=Math.exp(-q*.5),t=-f.depth*g*(1-.33*q); F+=(t-h[a])*2600*Math.min(1,g*1.6)-v[a]*70*g;}}
        v[a]+=F*S; e+=v[a]*v[a];
      }
      for(let a=0;a<h.length;a++){v[a]*=m[a]>.99?1:.9+.1*m[a]; h[a]=(h[a]+v[a]*S)*(m[a]?1:0);}
      this.energy=e;
    }
    for(let a=0;a<h.length;a++)this.half[a]=THREE.DataUtils.toHalfFloat(h[a]*m[a]); this.tex.needsUpdate=true;
  }
  at(u,v){const i=Math.round((u+R)/H-.5),j=Math.round((v+R)/H-.5); return i<0||j<0||i>=N||j>=N?0:this.h[j*N+i];}
  // same bend for the visible skin and for its shadow
  patch(mat,amt=1){const U={uFat:{value:this.tex},uEL:{value:EL},uRA:{value:RA},uAmt:{value:amt},uBreath:this.breath??={value:0}};
    const old=mat.onBeforeCompile; mat.onBeforeCompile=(s,r)=>{old?.call(mat,s,r); Object.assign(s.uniforms,U);
      s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
attribute float aFat; uniform sampler2D uFat; uniform vec3 uEL,uRA; uniform float uAmt,uBreath; varying float vDent;
vec2 fUV(vec3 p){vec3 q=normalize((p-uEL)/uRA);return q.xy/max(.12,1.+q.z);}
float fH(vec2 u){return texture2D(uFat,u/${(2*R).toFixed(3)}+.5).r;}`)
      .replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>
vec3 fN=normalize((position-uEL)/(uRA*uRA)); vec2 fu=fUV(position); float fa=aFat*uAmt;
if(fa>.001){const float e=${(H*1.1).toFixed(4)}; float hu=(fH(fu+vec2(e,0.))-fH(fu-vec2(e,0.)))/(2.*e),hv=(fH(fu+vec2(0.,e))-fH(fu-vec2(0.,e)))/(2.*e);
 const float q=.004; vec3 gu,gv; vec2 a=(fUV(position+vec3(q,0.,0.))-fu)/q,b=(fUV(position+vec3(0.,q,0.))-fu)/q,c=(fUV(position+vec3(0.,0.,q))-fu)/q; gu=vec3(a.x,b.x,c.x);gv=vec3(a.y,b.y,c.y);
 vec3 g=(hu*gu+hv*gv)*fa; g-=fN*dot(g,fN); objectNormal=normalize(objectNormal-g);}`)
      .replace('#include <begin_vertex>',`#include <begin_vertex>
{vDent=aFat*uAmt*fH(fUV(position)); vec3 n_=normalize((position-uEL)/(uRA*uRA)); transformed+=n_*aFat*uAmt*(fH(fUV(position))+uBreath);}`);
    }; mat.customProgramCacheKey=()=>'fat'+amt; return mat;}
}
// slow wobble: every fat bone is a weight on a spring, dragged by the body
const OM={belly:[2.05,.115],low:[2.4,.13],up:[2.6,.13],sL:[2.3,.12],sR:[2.42,.12],bL:[2.8,.13],bR:[2.9,.13],back:[3.4,.17],throat:[3.6,.12]};
export class FatBones{
  constructor(root){this.b=[];root.traverse(o=>{if(o.isBone&&/^fat_/.test(o.name)){const n=o.name.slice(4),[f,z]=OM[n]; this.b.push({n,o,rest:o.position.clone(),om:2*Math.PI*f*.92,z,p:null,v:new THREE.Vector3,x:new THREE.Vector3,last:new THREE.Vector3});}}); this.q=new THREE.Quaternion;this.t=new THREE.Vector3;}
  push(dir,s,at){for(const b of this.b){if(b.n==='throat'||b.n==='back')continue; const w=at?Math.exp(-b.last.distanceToSquared(at)/(2*.17**2)):1; b.v.addScaledVector(dir,s*w);}}
  step(dt){const n=Math.max(1,Math.ceil(dt*240)),h=dt/n,a=this.t;
    for(const b of this.b){b.x.copy(b.rest).applyMatrix4(b.o.parent.matrixWorld); if(!b.p||b.p.distanceTo(b.x)>.6){b.p=b.x.clone();b.last.copy(b.x);b.v.set(0,0,0);}
      const vx=(b.x.x-b.last.x)/dt,vy=(b.x.y-b.last.y)/dt,vz=(b.x.z-b.last.z)/dt;
      for(let i=1;i<=n;i++){const k=i/n; a.lerpVectors(b.last,b.x,k); const w=b.om*b.om,c=2*b.z*b.om; b.v.x+=h*(w*(a.x-b.p.x)-c*(b.v.x-vx));b.v.y+=h*(w*(a.y-b.p.y)-c*(b.v.y-vy));b.v.z+=h*(w*(a.z-b.p.z)-c*(b.v.z-vz));b.p.addScaledVector(b.v,h);}
      b.last.copy(b.x); a.subVectors(b.p,b.x); const l=a.length(),m=b.n==='throat'?.03:.07; if(l>1e-6)a.multiplyScalar(m*Math.tanh(l/m)/l);
      a.applyQuaternion(b.o.parent.getWorldQuaternion(this.q).invert()); b.o.position.copy(b.rest).add(a);}
  }
}
