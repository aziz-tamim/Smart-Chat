const slides=[...document.querySelectorAll('.slide')],stage=document.getElementById('stage');
let cur=0;
slides.forEach((s,i)=>{s.insertAdjacentHTML('beforeend',`<div class="ft">NeuralNest · Smart Chat</div><div class="pg">${i<MAIN_COUNT?String(i+1).padStart(2,'0')+' / '+String(MAIN_COUNT).padStart(2,'0'):'ব্যাকআপ'}</div>`)});
function fit(){if(document.body.classList.contains('grid')||document.body.classList.contains('export'))return;
 const k=Math.min(innerWidth/1920,innerHeight/1080);stage.style.transform=`scale(${k})`;stage.style.left=((innerWidth-1920*k)/2)+'px';stage.style.top=((innerHeight-1080*k)/2)+'px';}
function show(i){cur=Math.max(0,Math.min(slides.length-1,i));slides.forEach((s,j)=>s.classList.toggle('on',j===cur));
 history.replaceState(null,'','#'+slides[cur].id);const n=NOTES[slides[cur].id];const el=document.getElementById('notes');
 if(n){el.querySelector('.who').textContent=`স্লাইড ${cur+1}/${slides.length} · বলবে: ${n.who} · সময়: ${n.time}`;el.querySelector('.body').textContent=n.text;}}
window.__show=show;window.__count=slides.length;
addEventListener('resize',fit);
addEventListener('keydown',e=>{const k=e.key;
 if(['ArrowRight','PageDown',' ','Enter'].includes(k)){e.preventDefault();show(cur+1)}
 else if(['ArrowLeft','PageUp','Backspace'].includes(k)){e.preventDefault();show(cur-1)}
 else if(k==='Home')show(0);else if(k==='End')show(slides.length-1);
 else if(k==='f'||k==='F'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()}
 else if(k==='n'||k==='N'){const el=document.getElementById('notes');el.hidden=!el.hidden}
 else if(k==='g'||k==='G'){document.body.classList.toggle('grid');slides.forEach(s=>s.classList.add('on'));if(!document.body.classList.contains('grid')){show(cur);fit()}}
 else if(k==='?'||k==='h'){const h=document.getElementById('help');h.hidden=!h.hidden}
 else if(k==='Escape'&&document.body.classList.contains('grid')){document.body.classList.remove('grid');show(cur);fit()}});
addEventListener('click',e=>{if(document.body.classList.contains('grid')){const s=e.target.closest('.slide');if(s){cur=slides.indexOf(s);document.body.classList.remove('grid');show(cur);fit()}return}
 if(e.target.closest('#notes,#help'))return;e.clientX>innerWidth*0.35?show(cur+1):show(cur-1)});
const start=slides.findIndex(s=>'#'+s.id===location.hash);show(start>=0?start:0);fit();
const hp=document.getElementById('help');hp.hidden=false;setTimeout(()=>hp.hidden=true,4500);

// ---- falling snow (winter theme): white on dark slides, soft ice-blue on light ones
(()=>{const cv=document.getElementById('snow');if(!cv)return;const cx=cv.getContext('2d');let W=0,H=0,fl=[];
 const mk=(r)=>({x:Math.random()*W,y:r?Math.random()*H:-12,r:(Math.random()*2.6+1.2),vy:Math.random()*0.8+0.55,ph:Math.random()*6.28,sw:Math.random()*0.7+0.2,a:Math.random()*0.4+0.5});
 function rs(){const d=Math.min(devicePixelRatio||1,2);W=innerWidth;H=innerHeight;cv.width=W*d;cv.height=H*d;cx.setTransform(d,0,0,d,0,0);fl=Array.from({length:Math.round(W*H/7500)},()=>mk(true))}
 function draw(t){cx.clearRect(0,0,W,H);const dark=(document.querySelector('.slide.on')||{classList:{contains:()=>true}}).classList.contains('dark');const k=W/1920+0.35;
  for(const f of fl){const x=f.x+Math.sin(t/1400*f.sw+f.ph)*22;cx.beginPath();cx.arc(x,f.y,f.r*k,0,6.283);
   if(dark){cx.fillStyle=`rgba(255,255,255,${f.a})`;}else{cx.fillStyle=`rgba(150,175,235,${f.a*0.85})`;cx.strokeStyle='rgba(255,255,255,.9)';cx.lineWidth=1;}
   cx.fill();if(!dark)cx.stroke();}}
 function step(t){for(const f of fl){f.y+=f.vy*(H/1080+0.3);if(f.y>H+10){Object.assign(f,mk(false));}}draw(t);if(!document.body.classList.contains('export'))requestAnimationFrame(step)}
 addEventListener('resize',rs);rs();
 if(document.body.classList.contains('export')||matchMedia('(prefers-reduced-motion: reduce)').matches)draw(0);else requestAnimationFrame(step);
 window.__snowOnce=()=>{rs();draw(0)};
})();
