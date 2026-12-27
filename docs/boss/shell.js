// Poke the Boss: one boss at a time, the others sleep. Written by Claude (Opus 5.6).
const NAMES=['toad','oni','king'], $=s=>document.querySelector(s), el=Object.fromEntries(NAMES.map(n=>[n,$('#s-'+n)])), tab=Object.fromEntries(NAMES.map(n=>[n,$(`nav a[href="#${n}"]`)])), Q=new URLSearchParams(location.search);
// the post that opens the page: its number once it is out; while empty, any @Solenxp post will do
const POST='2137283823591174456';
const fits=t=>{const m=/(?:x|twitter)\.com\/(\w+)(?:\/web)?\/status(?:es)?\/(\d{5,20})/i.exec(t); return !!m&&(POST?m[2]===POST:m[1].toLowerCase()==='solenxp');};
const shut=()=>document.body.classList.contains('shut');
let AC,gain,on=true; const live={}, wait={}; let now=null, sleep=0, lock=0;
const shell={log:null,get out(){return gain;},
  ac(){if(!AC){AC=new(window.AudioContext||window.webkitAudioContext); gain=AC.createGain(); gain.gain.value=on?1:0; gain.connect(AC.destination);} return AC;},
  // shaders compile in the background and textures go up one per frame, so the boss on screen never freezes
  async warm(R,S,cam,T){const ms=[],tx=new Set; S.traverse(o=>{if(o.isMesh){ms.push(o); for(const m of [o.material].flat())for(const v of Object.values(m))if(v?.isTexture&&v.image)tx.add(v);}});
    await R.compileAsync(S,cam); const rt=new T.WebGLRenderTarget(4,4), dm=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking}), old=ms.map(m=>m.material);
    ms.forEach(m=>{if(m.castShadow&&!Array.isArray(m.material))m.material=m.customDepthMaterial||dm;}); R.setRenderTarget(rt); const c=R.compileAsync(S,cam); ms.forEach((m,i)=>m.material=old[i]); R.setRenderTarget(null); await c; rt.dispose();
    for(const t of tx){R.initTexture(t); await new Promise(r=>requestAnimationFrame(r));}},
  done(n){const k=NAMES[NAMES.indexOf(n)+1]; if(k&&n===now&&!live[n].done){live[n].done=true; tab[k].classList.add('next');}}};
$('#snd').onclick=e=>{on=!on; if(gain)gain.gain.value=on?1:0; e.currentTarget.setAttribute('aria-pressed',on); e.currentTarget.textContent=on?'Sound on':'Sound off';};
// a boss is fetched once; a failed try can be repeated
function wake(n){return wait[n]??=import(`./${n}/${n}.js`).then(m=>m.default(el[n],shell)).then(b=>{live[n]=b; if(now===n&&!Q.has('still'))b.start(); return b;}).catch(e=>{console.error(e); wait[n]=null; const l=el[n].querySelector('.load'); if(l)l.textContent='He did not wake up. Reload the page to try again.';});}
function go(n,push=true){if(!el[n]||n===now)return; const old=now,i=NAMES.indexOf(n); now=n; clearTimeout(sleep);
  NAMES.forEach((k,j)=>{el[k].classList.toggle('past',j<i); el[k].classList.toggle('now',j===i); el[k].inert=j!==i; j===i?tab[k].setAttribute('aria-current','page'):tab[k].removeAttribute('aria-current');}); tab[n].classList.remove('next');
  document.body.dataset.boss=n; $('meta[name=theme-color]').content=getComputedStyle(el[n]).getPropertyValue('--bg').trim(); if(push)history.replaceState(null,'','#'+n);
  if(!Q.has('still'))live[n]?.start(); wake(n); sleep=setTimeout(()=>NAMES.forEach(k=>k!==now&&live[k]?.stop()),old?700:0);}
const step=d=>{if(shut())return; const k=NAMES[NAMES.indexOf(now)+d]; if(k&&performance.now()-lock>900){lock=performance.now(); go(k);}};
for(const n of NAMES){tab[n].onclick=e=>{e.preventDefault();go(n);}; el[n].addEventListener('pointerleave',()=>{const c=el[n].querySelector('.cur'); if(c)c.style.opacity=0;});}
// one flick of the wheel = one boss, whatever the device sends after it
let sum=0,lastW=0; addEventListener('wheel',e=>{if(e.ctrlKey)return; const t=performance.now(); if(t-lastW>180)sum=0; lastW=t; if(t-lock<900)return; sum+=e.deltaMode?e.deltaY*30:e.deltaY; if(Math.abs(sum)>45){step(Math.sign(sum));sum=0;}},{passive:true});
addEventListener('keydown',e=>{if(e.target.matches('input')||e.altKey||e.ctrlKey||e.metaKey)return; const d={ArrowDown:1,PageDown:1,ArrowRight:1,ArrowUp:-1,PageUp:-1,ArrowLeft:-1}[e.key]; if(d){e.preventDefault();step(d);}});
addEventListener('hashchange',()=>shut()||go(location.hash.slice(1),false));
go(!shut()&&el[location.hash.slice(1)]?location.hash.slice(1):'toad',false);
const gate=$('#gate'), url=$('#url'), how=$('#gate-how'), want=location.hash.slice(1);
function open_(){if(!shut())return; if(!fits(url.value)){how.textContent=url.value.trim()?'That is not my post. On X: Share, then Copy link':'Paste the link first. On X: Share, then Copy link'; gate.classList.remove('no'); void gate.offsetWidth; gate.classList.add('no'); url.select(); return;}
  try{localStorage.poke='in';}catch{} document.body.classList.remove('shut'); url.blur(); live.toad?.t.fat.drop(-1.6); if(el[want]&&want!=='toad')go(want);}
gate.addEventListener('submit',e=>{e.preventDefault();open_();});
url.addEventListener('input',()=>{if(fits(url.value))open_();});
if(window.visualViewport)visualViewport.addEventListener('resize',()=>{const k=innerHeight-visualViewport.height; gate.style.bottom=k>120?k+10+'px':'';});
let busy=performance.now(); addEventListener('pointerdown',()=>busy=performance.now(),true);
// the next ones load quietly in a pause between pokes, unless the visitor saves data
wake(now).then(async()=>{if(navigator.connection?.saveData||Q.has('still'))return; for(const n of NAMES)if(!wait[n]){const t0=performance.now(); do await new Promise(r=>setTimeout(r,300)); while(performance.now()-t0<15000&&performance.now()-busy<1500); await wake(n);}});
window.__site={go,step,wake,live,shell,get now(){return now;}};
