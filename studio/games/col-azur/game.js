'use strict';
const byId = id => document.getElementById(id);
const ctx = document.querySelector('canvas').getContext('2d');
const stages = [[0,1,1,-1,0,1,-1,-1,0,1,0,1],[1,0,-1,1,0,-1,1,1,-1,0,1,0],[0,-1,1,1,0,1,-1,0,1,-1,0,1]];
const names = ['Toi','Nora','Sami'];
const colors = ['#ffda57','#ff8267','#a1edff'];
const costs = [-3,1,4];
const gears = ['Roue libre','Tempo','Attaque'];
let course = -1, slopes, turn, riders;

function gain(i,g) {
  const draft = riders.some(r => r.m > riders[i].m && r.m <= riders[i].m+2);
  return [[9,10,11],[5,7,10],[2,5,10]][slopes[turn]+1][g] + Number(draft && g !== 2);
}
function rival(i) {
  const e = riders[i].e, slope = slopes[turn];
  if (e >= 4 && (turn >= 10 || slope === 1 || (i === 2 && e >= 8 && slope === 0))) return 2;
  if (!e || (e <= 9 && (slope < 0 || (slope === 0 && e < 4)))) return 0;
  return 1;
}
function ride(g) {
  if (turn >= 12 || riders[0].e < costs[g]) return;
  const moves = [g,rival(1),rival(2)];
  const meters = moves.map((gear,i) => gain(i,gear));
  riders.forEach((r,i) => {
    r.m += meters[i];
    r.e = Math.min(12,r.e-costs[moves[i]]);
  });
  turn++;
  show();
}
function polygon(color, points) {
  ctx.fillStyle = color;
  ctx.beginPath();
  points.forEach(([x,y]) => ctx.lineTo(x,y));
  ctx.closePath();
  ctx.fill();
}
function draw() {
  ctx.fillStyle='#92d7d4';
  ctx.fillRect(0,0,840,336);
  ctx.fillStyle='#fff4bf';
  ctx.beginPath(); ctx.arc(632,75,47,0,7); ctx.fill();
  for (let x=-80; x<900; x+=170) {
    const y=25+Math.abs(x%73);
    polygon('#53989b',[[x-130,200],[x+60,y],[x+230,200]]);
    polygon('#347882',[[x+60,y],[x+75,200],[x+230,200]]);
    polygon('#fff9eb',[[x+19,y+(200-y)*.22],[x+60,y],[x+94,y+(200-y)*.2],[x+53,y+17]]);
  }
  ctx.fillStyle='#162c42'; ctx.fillRect(0,140,840,196);
  const lead = Math.max(...riders.map(r=>r.m));
  riders.forEach((r,i)=>{
    const x=710-520*(lead-r.m)/Math.max(14,lead-Math.min(...riders.map(v=>v.m)));
    const y=180+i*64;
    ctx.fillStyle=colors[i]; ctx.font='bold 24px sans-serif'; ctx.fillText(names[i],24,y);
    ctx.fillText(r.m,770,y);
    ctx.strokeStyle=colors[i]; ctx.lineWidth=4;
    for(const dx of [-22,22]) {
      ctx.beginPath(); ctx.arc(x+dx,y,13,0,7); ctx.stroke();
    }
    ctx.beginPath();
    for(const [a,b] of [[-22,0],[-8,-17],[0,0],[16,-17],[-8,-17],[6,-30],[20,-21],[22,0]]) ctx.lineTo(x+a,y+b);
    ctx.stroke();
    ctx.beginPath(); ctx.arc(x+10,y-39,7,0,7); ctx.fill();
  });
  slopes.forEach((s,i)=>{
    const x=20+i*67;
    ctx.fillStyle=i===turn?'#ffda57':i<turn?'#386978':'#162c42';
    ctx.fillRect(x,80,61,48);
    ctx.strokeStyle=i===turn?'#162c42':'white';
    ctx.beginPath();ctx.moveTo(x+10,104+s*12);ctx.lineTo(x+50,104-s*12);ctx.stroke();
  });
}
function show() {
  const done=turn===12;
  byId('s0').textContent=Math.min(turn+1,12)+' / 12';
  byId('s1').textContent=riders[0].e+' / 12';
  byId('s2').textContent=riders[0].m+' m';
  const gap = riders[0].m-Math.max(riders[1].m,riders[2].m);
  const terrain=s=>['Descente','Plat','Montée'][s+1];
  const result=gap>0?'Victoire !':gap===0?'Égalité en tête.':'Course perdue.';
  const next=turn<11?' Puis '+terrain(slopes[turn+1]).toLowerCase()+'.':' Dernier secteur.';
  byId('info').textContent=(done?result:terrain(slopes[turn])+'.'+next)+' Nora '+riders[1].m+' m, Sami '+riders[2].m+' m.';
  gears.forEach((label,g)=>{
    const b=byId('b'+g);
    b.disabled=done || riders[0].e<costs[g];
    b.textContent=label+(done?'':' +'+gain(0,g)+' m');
  });
  byId('reset').textContent=done?'Autre parcours':'Recommencer';
  draw();
}
function reset() {
  if (course<0 || turn===12) course=(course+1)%stages.length;
  slopes=stages[course];
  turn=0;
  riders=names.map(()=>({m:0,e:10}));
  show();
}
gears.forEach((_,g)=>byId('b'+g).onclick=()=>ride(g));
byId('reset').onclick=reset;
document.addEventListener('keydown',e=>{
  if (!e.repeat && !e.altKey && !e.ctrlKey && !e.metaKey && /^[123]$/.test(e.key)) ride(Number(e.key)-1);
});
reset();
