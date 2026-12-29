const slides=[...document.querySelectorAll('.slide')],stage=document.getElementById('stage');
let cur=0;
slides.forEach((s,i)=>{s.insertAdjacentHTML('beforeend',`<div class="ft">NeuralNest · Smart Chat</div><div class="pg">${String(i+1).padStart(2,'0')} / ${String(slides.length).padStart(2,'0')}</div>`)});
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
