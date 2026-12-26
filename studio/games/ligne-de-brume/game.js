'use strict';
const el = id => document.getElementById(id);
const ctx = document.querySelector('canvas').getContext('2d');
const patterns = [[0,1,0,-1,1],[1,-1,0,1,-1,1],[-1,1,1,0,-1,1]];
const buttons = [0,1,2].map(i=>el('b'+i));
let caught, lost, lineMeters, tension, ticks, mode, state, timer, message;
function current() {
  const pattern=patterns[Math.min(2,caught)];
  return pattern[Math.floor(ticks/6)%pattern.length];
}
function prepare() {
  lineMeters=18+6*caught;
  tension=50;
  ticks=0;
  mode=1;
}
function stop() {
  clearInterval(timer);
  timer=null;
}
function reset() {
  stop();
  caught=lost=0;
  prepare();
  state='ready';
  message='Choisis ton mode puis lance la ligne.';
  render();
}
function pause() {
  if (state!=='active') return;
  stop();
  state='paused';
  render();
}
function start() {
  if (state==='active') return pause();
  if (state==='over') return reset();
  state='active';
  if (!el('step').checked) timer=setInterval(tick,250);
  render();
}
function act(i) {
  if (state!=='active') return;
  mode=i;
  if (el('step').checked) tick();
  else render();
}
function tick() {
  if (state!=='active') return;
  const pull=current();
  tension+=pull*(6+caught*2)+[8,(50-tension)*.16,-12][mode];
  tension=Math.round(tension);
  lineMeters=Math.min(45,Math.max(0,lineMeters+[ -1,0,.5 ][mode]+pull*.25));
  ticks++;
  if (tension<10 || tension>90 || !lineMeters) {
    stop();
    if (tension<10 || tension>90) {
      lost++;
      message=tension<10?'Fil détendu.':'Fil cassé.';
    } else {
      caught++;
      message='Prise réussie !';
    }
    state=lost===2 || caught===3?'over':'ready';
    if (state==='over') message+=caught===3?' Victoire !':' Partie perdue.';
    else prepare();
  }
  render();
}
function draw() {
  const water=ctx.createLinearGradient(0,0,0,336);
  water.addColorStop(0,'#96cdbc'); water.addColorStop(.38,'#528b97'); water.addColorStop(1,'#0a334e');
  ctx.fillStyle=water;ctx.fillRect(0,0,840,336);
  ctx.fillStyle='#ffdc96';ctx.beginPath();ctx.arc(655,79,46,0,7);ctx.fill();
  for(let i=0;i<32;i++){
    const x=i*28, y=90+26*Math.sin(i*.35);
    ctx.fillStyle='#326978';
    ctx.beginPath();ctx.moveTo(x-60,140);ctx.lineTo(x,y);ctx.lineTo(x+65,140);ctx.fill();
  }
  ctx.fillStyle='#082937';ctx.fillRect(0,98,125,18);ctx.fillRect(84,108,13,91);
  ctx.lineWidth=6;ctx.strokeStyle='#ffdb9a';ctx.beginPath();ctx.moveTo(99,101);ctx.lineTo(212,37);ctx.stroke();
  for(let i=0;i<45;i++){
    ctx.fillStyle='#badcda66';
    ctx.fillRect((i*177)%840,142+(i*31)%148,16+i%20,2);
  }
  const x=230+lineMeters*11, y=187+Math.sin(ticks*.35)*22;
  ctx.lineWidth=3;ctx.strokeStyle='white';ctx.beginPath();ctx.moveTo(212,37);
  ctx.quadraticCurveTo(240,245-tension*1.6,x-46,y);ctx.stroke();
  ctx.fillStyle=['#a8ffe5','#f6c184','#ff9772'][Math.min(2,caught)];
  ctx.beginPath();ctx.ellipse(x,y,48,21,-.12,0,7);ctx.fill();
  ctx.beginPath();ctx.moveTo(x+32,y-4);ctx.lineTo(x+76,y-32);ctx.lineTo(x+76,y+20);ctx.fill();
  ctx.fillStyle='#082937';ctx.beginPath();ctx.arc(x-29,y,5,0,7);ctx.fill();
  ctx.fillStyle='#ff8267';ctx.fillRect(50,283,740,18);
  ctx.fillStyle='#80e5c4';ctx.fillRect(124,283,592,18);
  ctx.fillStyle='white';ctx.fillRect(45+7.4*Math.min(100,Math.max(0,tension)),274,10,36);
}
function render() {
  el('s0').textContent=caught+' / 3';
  el('s1').textContent=tension;
  el('s2').textContent=lineMeters.toLocaleString('fr-FR')+' m';
  const active=state==='active';
  const cue=['Accalmie','Calme','Ruée'][current()+1];
  const tip=tension>=70?'Rends du fil.':tension<=30?'Mouline.':'';
  const status=active?cue+'. '+tip:state==='paused'?'En pause.':message;
  const info=status+' Prises perdues '+lost+' / 2.';
  if(el('info').textContent!==info) el('info').textContent=info;
  el('start').textContent={ready:'Lancer',paused:'Reprendre',active:'Pause',over:'Rejouer'}[state];
  el('step').disabled=active || state==='paused';
  buttons.forEach((b,i)=>{
    b.disabled=!active;
    b.setAttribute('aria-pressed',String(active && mode===i));
  });
  draw();
}
buttons.forEach((b,i)=>b.onclick=()=>act(i));
el('start').onclick=start;
el('reset').onclick=reset;
document.addEventListener('visibilitychange',()=>{if(document.hidden) pause()});
document.addEventListener('keydown',e=>{
  if (e.altKey || e.ctrlKey || e.metaKey || e.repeat) return;
  if (/^[123]$/.test(e.key)) act(Number(e.key)-1);
  if (e.key==='Escape') pause();
});
reset();
