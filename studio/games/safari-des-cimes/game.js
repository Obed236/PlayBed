'use strict';
const el=id=>document.getElementById(id);
const toile=document.querySelector('canvas'),c=toile.getContext('2d');
let s=Safari.debut(),actif=false,chrono;
function ellipse(x,y,a,b,couleur){
  c.fillStyle=couleur;c.beginPath();c.ellipse(x,y,a,b,0,0,Math.PI*2);c.fill();
}
function forme(couleur,...points){
  c.fillStyle=couleur;c.beginPath();points.forEach(([x,y])=>c.lineTo(x,y));c.fill();
}
function scene(){
  const ciel=c.createLinearGradient(0,0,0,360);
  ciel.addColorStop(0,'#ffb66c');ciel.addColorStop(1,'#ffeed1');
  c.fillStyle=ciel;c.fillRect(0,0,840,360);
  ellipse(180,124,77,77,'#fff1c0');
  for(let i=0;i<8;i++){
    const x=i*120;
    forme('#93a98d',[x-200,360],[x,185+60*Math.sin(i)],[x+220,360]);
  }
  for(let i=0;i<26;i++){
    const x=i*34;
    forme('#37695d',[x-44,360],[x,285+45*Math.sin(i*3.4)],[x+44,360]);
  }
  const liste=Safari.oiseaux(s.temps);
  for(const {x,y,n} of liste){
    const couleur=['','#ad332c','#115ba1','#603272'][n];
    c.save();c.translate(x,y);
    if(Math.cos(s.temps*.022*n+n*2)<0)c.scale(-1,1);
    forme(couleur,[-12,2],[-42,-8],[-36,11]);
    ellipse(0,0,24,14,couleur);
    ellipse(17,-9,12,12,couleur);
    forme('#472f23',[26,-13],[40,-8],[26,-5]);
    ellipse(20,-12,3,3,'white');
    forme('#192e38',[6,-4],[-28,-24+18*Math.sin(n+s.temps*.3)],[-14,4]);
    c.restore();
    ellipse(x,y+24,15,15,'#102927');
    c.fillStyle='#fff';c.font='bold 23px sans-serif';c.textAlign='center';c.fillText(n,x,y+32);
  }
  c.fillStyle='#142a3740';
  c.beginPath();c.rect(0,0,840,360);c.rect(s.x-80,s.y-56,160,112);c.fill('evenodd');
  for(const [couleur,largeur] of [['#102927',7],['white',3]]){
    c.strokeStyle=couleur;c.lineWidth=largeur;c.strokeRect(s.x-80,s.y-56,160,112);
  }
  c.strokeStyle='#102927';c.lineWidth=2;c.setLineDash([6,4]);
  c.strokeRect(s.x-46,s.y-36,92,72);c.setLineDash([]);
  const cible=liste[Safari.album[s.prises]-1];
  el('legende').textContent=s.fin?'Fin de séance.': 'Écart du sujet (x, y) : '+(cible.x-s.x)+', '+(cible.y-s.y)+'.';
}
function afficher(){
  el('val0').textContent=s.prises+' / 6';
  el('val1').textContent=s.reste+' / 9';
  el('val2').textContent=Safari.album[s.prises] || 'Fin';
  el('score').textContent='1 Rouge • 2 Bleu • 3 Violet';
  el('etat').textContent=s.fin?s.message+' '+s.fin:actif?(s.message || 'Place le sujet seul dans le cadre pointillé.'):'Lance ou reprends la séance.';
  el('go').textContent=s.fin?'Rejouer':actif?'Pause':s.temps || s.reste<9?'Reprendre':'Commencer';
  el('step').disabled=actif;
  el('b0').disabled=el('b2').disabled=!actif;
  el('b1').disabled=!actif || !el('step').checked;
  scene();
}
function arret(){clearInterval(chrono);actif=false;}
function tick(){
  if(!actif) return;
  s={...s,temps:s.temps+1};
  scene();
}
function reset(){arret();s=Safari.debut();afficher();}
el('reset').onclick=reset;
el('go').onclick=()=>{
  if(s.fin) return reset();
  if(actif) arret();
  else{
    actif=true;
    if(!el('step').checked) chrono=setInterval(tick,55);
  }
  afficher();
};
el('step').onchange=afficher;
el('b0').onclick=()=>{
  s=Safari.photo(s);
  if(s.fin) arret();
  afficher();
};
el('b1').onclick=tick;
el('b2').onclick=()=>{s=Safari.cadrer(s,420,180);scene();};
toile.addEventListener('pointerdown',e=>{
  if(!actif) return;
  const r=toile.getBoundingClientRect();
  s=Safari.cadrer(s,(e.clientX-r.left)*840/r.width,(e.clientY-r.top)*360/r.height);
  scene();
});
toile.addEventListener('keydown',e=>{
  if(!actif) return;
  if(e.key==='Enter' && !e.repeat) return el('b0').click();
  const d={ArrowLeft:[-15,0],ArrowRight:[15,0],ArrowUp:[0,-15],ArrowDown:[0,15]}[e.key];
  if(d){e.preventDefault();s=Safari.cadrer(s,s.x+d[0],s.y+d[1]);scene();}
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){arret();afficher();}});
document.addEventListener('visibilitychange',()=>{if(document.hidden){arret();afficher();}});
el('step').checked=matchMedia('(prefers-reduced-motion: reduce)').matches;
reset();
