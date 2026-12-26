'use strict';
const el=id=>document.getElementById(id);
const toile=document.querySelector('#view'),c=toile.getContext('2d');
let s=Safari.debut(),actif=false,chrono,stableUntil=0,lockBlockedUntil=0;
const STABILISATION=650, REPOS=250;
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
  const liste=Safari.oiseaux(s.temps,s.mode);
  for(const {x,y,n} of liste){
    const couleur=['','#ad332c','#115ba1','#603272'][n];
    c.save();c.translate(x,y);
    if(Math.cos(s.temps*(s.mode==="expedition"?1.35:1)*.022*n+n*2)<0)c.scale(-1,1);
    if(n===1)forme(couleur,[-12,2],[-46,-12],[-35,15]);
    if(n===2)forme(couleur,[-12,0],[-32,-11],[-27,8]);
    if(n===3)forme(couleur,[-12,2],[-42,-3],[-37,11],[-44,18]);
    ellipse(0,0,n===2?21:24,n===3?17:14,couleur);
    ellipse(17,-9,12,12,couleur);
    if(n===3)forme(couleur,[9,-17],[11,-36],[18,-22],[23,-34],[24,-15]);
    forme('#472f23',[26,-13],[40,-8],[26,-5]);
    ellipse(20,-12,3,3,'white');
    forme('#192e38',[6,-4],[-28,-24+18*Math.sin(n+s.temps*.3)],[-14,4]);
    c.restore();
    // A precise, visible reference point, independent of the wing animation.
    ellipse(x,y,5,5,'#fff6dd');ellipse(x,y,2,2,'#182a2c');
    ellipse(x,y+32,19,19,'#102927');
    c.fillStyle='#fff';c.font='bold 28px sans-serif';c.textAlign='center';c.fillText(n,x,y+42);
  }
  c.fillStyle='#142a3740';
  c.beginPath();c.rect(0,0,840,360);c.rect(s.x-80,s.y-56,160,112);c.fill('evenodd');
  for(const [couleur,largeur] of [['#102927',7],['white',3]]){
    c.strokeStyle=couleur;c.lineWidth=largeur;c.strokeRect(s.x-80,s.y-56,160,112);
  }
  c.strokeStyle='#102927';c.lineWidth=2;c.setLineDash([6,4]);
  c.strokeRect(s.x-46,s.y-36,92,72);c.setLineDash([]);
  const diagnostic=Safari.diagnostic(s);
  const stabilise=actif&&!el('step').checked&&Date.now()<stableUntil;
  el('legende').textContent=s.fin?'Fin de séance.': 'Écart du sujet : '+(diagnostic.cible.x-s.x)+' horizontal, '+(diagnostic.cible.y-s.y)+' vertical. '+(diagnostic.centre?(diagnostic.seul?'Cadrage prêt.':'Autre oiseau dans le cadre.'):'Recentre le sujet.')+(diagnostic.intrus.length?' Dans le cadre : '+diagnostic.intrus.map(p=>'oiseau '+p.n+' ('+(p.x-s.x)+', '+(p.y-s.y)+')').join(', ')+'.':'')+(stabilise?' Visée stabilisée, déclenche maintenant.':'');
  toile.setAttribute?.('data-stable',stabilise?'yes':'no');

}
function afficher(){
  el('val0').textContent=s.prises+' / 6';
  el('val1').textContent=s.reste+' / 9';
  el('val2').textContent=Safari.album[s.prises] || 'Fin';
  el('score').textContent='1 Rouge, longue queue · 2 Bleu, ailes courtes · 3 Violet, huppe';
  el('album').setAttribute('aria-label','Album de '+s.prises+' portraits sur 6');
  Safari.album.forEach((n,i)=>{el('caption'+i).textContent=i<s.prises?'Photo '+n:i===s.prises?'Sujet '+n:'À venir';});
  el('etat').textContent=s.fin?s.message+' '+(s.fin==='Défi perdu.'?'Défaite.':s.fin==='Album complet !'?'Victoire ! Album complet !':'Victoire ! Défi réussi !'):actif?(s.message || 'Place le sujet seul dans le cadre pointillé.'):'Lance ou reprends la séance.';
  el('go').textContent=s.fin?'Rejouer':actif?'Pause':s.temps || s.reste<9?'Reprendre':'Commencer';
  el('step').disabled=actif;
  el('mode').disabled=actif;
  el('b0').disabled=el('b2').disabled=!actif;
  el('b1').disabled=!actif || !el('step').checked;
  scene();
}
function arret(){clearInterval(chrono);actif=false;stableUntil=0;lockBlockedUntil=0;}
function tick(){
  if(!actif||s.fin) return;
  if(!el('step').checked&&Date.now()<stableUntil)return;
  s={...s,temps:s.temps+1};
  scene();
}
function reset(){
  arret();s=Safari.debut(el('mode').value);
  Safari.album.forEach((n,i)=>{const pic=el('portrait'+i);pic.getContext?.('2d')?.clearRect(0,0,80,56);});
  afficher();
}
el('mode').onchange=reset;
el('reset').onclick=reset;
el('go').onclick=()=>{
  if(s.fin) return reset();
  if(actif) arret();
  else{
    actif=true;
    if(!el('step').checked) chrono=setInterval(tick,55);
    toile.focus?.({preventScroll:true});
  }
  afficher();
};
el('step').onchange=afficher;
el('b0').onclick=()=>{
  const next=Safari.photo(s);
  stableUntil=0;lockBlockedUntil=0;
  // Capture only the fictional drawing currently visible in the game.
  if(next.prises>s.prises){
    const pic=el('portrait'+s.prises);
    pic.getContext?.('2d')?.drawImage(toile,s.x-80,s.y-56,160,112,0,0,80,56);
  }
  s=next;
  if(s.fin) arret();
  afficher();
  if(s.fin)el('go').focus?.({preventScroll:true});
};
function annoncerPas(){if(el('step').checked&&actif)el('etat').textContent=el('legende').textContent;}
function viser(x,y){
  s=Safari.cadrer(s,x,y);
  const d=Safari.diagnostic(s),now=Date.now();
  if(!el('step').checked&&d){
    if(d.centre&&d.seul&&now>=lockBlockedUntil){
      stableUntil=now+STABILISATION;lockBlockedUntil=stableUntil+REPOS;
    }else if(!d.centre||!d.seul)stableUntil=0;
  }
  scene();annoncerPas();
}
el('b1').onclick=()=>{tick();annoncerPas();};
el('b2').onclick=()=>viser(420,180);
toile.addEventListener('pointerdown',e=>{
  if(!actif) return;
  const r=toile.getBoundingClientRect();
  viser((e.clientX-r.left)*840/r.width,(e.clientY-r.top)*360/r.height);
});
toile.addEventListener('keydown',e=>{
  if(!actif) return;
  if(e.key==='Enter' && !e.repeat) {e.preventDefault?.();return el('b0').click();}
  const d={ArrowLeft:[-15,0],ArrowRight:[15,0],ArrowUp:[0,-15],ArrowDown:[0,15]}[e.key];
  if(d){e.preventDefault();viser(s.x+d[0],s.y+d[1]);}
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){arret();afficher();}});
document.addEventListener('visibilitychange',()=>{if(document.hidden){arret();afficher();}});
el('step').checked=matchMedia('(prefers-reduced-motion: reduce)').matches;
reset();
