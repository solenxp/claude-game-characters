// One carved piece of wood that gets longer without stretching: every ring knows how far it is from the face. Written by Claude (Opus 5.6).
import * as THREE from 'three';
const NB=18,NS=84,NR=28,H=.026,R0=.0118;
export class Nose{
  constructor(surf){this.surf=surf; const n=(NB+NS+1)*NR+1,g=this.g=new THREE.BufferGeometry; for(const k of ['position','normal','grain'])g.setAttribute(k,new THREE.BufferAttribute(new Float32Array(n*3),3).setUsage(THREE.DynamicDrawUsage));
    const ix=[]; for(let i=0;i<NB+NS;i++)for(let j=0;j<NR;j++){const a=i*NR+j,b=i*NR+(j+1)%NR; ix.push(a,b,b+NR,a,b+NR,a+NR);} for(let j=0;j<NR;j++)ix.push((NB+NS)*NR+j,(NB+NS)*NR+(j+1)%NR,n-1); g.setIndex(ix);
    const cv=this.cv=document.createElement('canvas'); cv.width=2048; cv.height=96; this.tex=new THREE.CanvasTexture(cv); this.tex.anisotropy=8; this.tex.colorSpace=THREE.NoColorSpace;
    const u=this.u={tx:{value:this.tex},box:{value:new THREE.Vector4(.1,1,.02,0)},heat:{value:0},face:{value:new THREE.Vector2(-1,0)}}, m=new THREE.MeshPhysicalMaterial({roughness:.42,clearcoat:.35,clearcoatRoughness:.15});
    m.onBeforeCompile=s=>{Object.assign(s.uniforms,u); s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nattribute vec3 grain;varying vec3 vG;').replace('#include <begin_vertex>','#include <begin_vertex>\nvG=grain;');
      s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 vG;uniform sampler2D tx;uniform vec4 box;uniform float heat;uniform vec2 face;float burn;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`)
      .replace('#include <color_fragment>',`#include <color_fragment>
{vec3 q=vG*vec3(330.,330.,9.);float g=n3(q)*.55+n3(q*2.3)*.3+n3(q*vec3(4.7,4.7,2.))*.15;vec3 w=mix(vec3(.44,.29,.18),vec3(.76,.59,.43),smoothstep(.3,.62,g));w=mix(w,vec3(.66,.49,.35),.25*n3(vG*30.));w=mix(vec3(.65,.49,.36),w,smoothstep(.002,.03,vG.z));
 vec2 t=vec2((vG.z-box.x)/box.y,dot(vG.xy,vec2(face.y,-face.x))/box.z*.5+.5);burn=(dot(vG.xy,face)>0.&&t.x>0.&&t.x<1.&&t.y>0.&&t.y<1.)?texture2D(tx,t).r*box.w:0.;diffuseColor.rgb=mix(w,vec3(.045,.014,.006),burn*.96);}`)
      .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=burn*heat*vec3(.95,.085,.0);');};
    this.mesh=new THREE.Mesh(g,m); this.mesh.castShadow=true; this.mesh.frustumCulled=false; this.len=0;}
  // s0 = where the text starts, max = room it has, r = radius of the shaft there
  write(text,s0,max,r){const c=this.cv.getContext('2d'),W=2048; c.fillStyle='#000'; c.fillRect(0,0,W,96); let fs=74; const font=()=>c.font=`${fs}px "Dela Gothic One",sans-serif`; font(); const h=r*1.72; let w=c.measureText(text).width,k=h/96,sc=Math.min(1,(W-8)/w,max/(w*k)); fs*=sc; font(); w=c.measureText(text).width; c.fillStyle='#fff'; c.textBaseline='middle'; c.fillText(text,2,46); this.tex.needsUpdate=true; this.u.box.value.set(s0,W*k,h/2,1);}
  radius(s,L,fat){const T=Math.min(L-H,.42),e=L-s; return R0*fat*(e>=T?1:.16+.84*Math.max(0,e)/T);}
  set(L,fat,bend){const p=this.g.attributes.position.array,q=this.g.attributes.grain.array,S=this.surf,sy=(x,y)=>-(S[0]+S[1]*x*x+S[2]*y+S[3]*y*y),y0=sy(0,0); let o=0; const put=(x,y,z,s)=>{p[o]=q[o]=x; q[o+1]=y; p[o+1]=y+bend*s*s; p[o+2]=z; q[o+2]=s; o+=3;}, f1=1+(fat-1)*.35;
    for(let i=0;i<NB;i++){const w=i/NB,b=w*w*(3-2*w),e=(1-w)**2.6,r=R0*(f1+(fat-f1)*b); for(let j=0;j<NR;j++){const t=2*Math.PI*j/NR,c=Math.cos(t),n=Math.sin(t),x=(r+.0125*e)*c,y=(r+(n>0?.0190:.0135)*e)*n; put(x,y,(sy(x,y)-.0012*(1-w)**4)*(1-b)+y0*b+H*w**1.9,H*w);}}
    for(let i=0;i<=NS;i++){const u=i/NS,k=1-(1-u)**1.25,s=H+(L-H)*k,r=this.radius(s,L,fat)*(u<.97?1:Math.sqrt(Math.max(0,1-((u-.97)/.03)**2))*.98+.02); for(let j=0;j<NR;j++){const t=2*Math.PI*j/NR; put(r*Math.cos(t),r*Math.sin(t),y0+s,s);}}
    put(0,0,y0+L,L); this.g.attributes.position.needsUpdate=this.g.attributes.grain.needsUpdate=true; this.g.computeVertexNormals(); this.len=L; this.tip=y0+L;}
}
