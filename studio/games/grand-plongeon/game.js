'use strict';
const el=id=>document.getElementById(id);
const c=document.querySelector('canvas').getContext('2d');
const poses=['Allongé','Carpé','Groupé'];
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let s=Bassin.debut(),actif=false,chrono=null,pose=0,frame=null;
function focusGo(){el('go').focus?.();}
function stopFrame(){if(frame!==null && typeof cancelAnimationFrame==='function') cancelAnimationFrame(frame);frame=null;}
function animate(previous){
  stopFrame();
  if(reduced.matches || el('step').checked || typeof requestAnimationFrame!=='function'){scene();return;}
  let start=null;
  function draw(now){
    if(start===null) start=now;
    const fraction=Math.min(1,(now-start)/210);
    scene(previous.temps+(s.temps-previous.temps)*fraction,previous.angle+(s.angle-previous.angle)*fraction);
    frame=fraction<1?requestAnimationFrame(draw):null;
  }
  frame=requestAnimationFrame(draw);
}
function trait(couleur,largeur,...points){
  c.strokeStyle=couleur;c.lineWidth=largeur;c.lineCap='round';
  c.beginPath();points.forEach(([x,y])=>c.lineTo(x,y));c.stroke();
}
function rond(x,y,r,couleur){
  c.fillStyle=couleur;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
}
function scene(temps=s.temps,angle=s.angle){
  const ciel=c.createLinearGradient(0,0,0,360);
  ciel.addColorStop(0,'#83d8ed');ciel.addColorStop(1,'#fff2bf');
  c.fillStyle=ciel;c.fillRect(0,0,840,360);
  rond(695,79,49,'#fff3b5');
  for(let i=0;i<18;i++){
    c.fillStyle=i%2?'#75b8be':'#67a8b7';
    c.fillRect(i*50,222+Math.cos(i)*20,49,100);
  }
  c.fillStyle='#00789e';c.fillRect(0,300,840,60);
  for(let i=0;i<20;i++) trait('#86e0df',4,[i*44,309+i%4*11],[i*44+22,309+i%4*11]);
  trait('#17435b',25,[37,290],[37,188],[128,188]);
  trait('#fffdf0',10,[0,175],[165,175]);
  const t=temps/16;
  c.save();c.translate(154+482*t,123-400*t*(1-t)+142*t);
  c.rotate(angle*Math.PI/180);
  const peau='#8a462f',maillot=s.joueur?'#b82e4f':'#14305a';
  rond(0,-29,11,peau);rond(-2,-34,9,maillot);
  trait(maillot,19,[0,-14],[0,13]);
  for(const cote of [-1,1]){
    const x=cote*5;
    if(!s.pose){
      trait(peau,8,[x,-11],[cote*10,-26],[x,-50]);
      trait(peau,10,[x,13],[x,46]);
    }else{
      trait(peau,8,[x,-11],[23+x,-6],[29+x,11]);
      trait(peau,10,[x,13],[25+x,6],s.pose===1?[45+x,-1]:[8+x,26]);
    }
  }
  c.restore();
  if(temps===16) for(let j=-4;j<=4;j++) rond(636+j*13,290-28*Math.abs(Math.sin(j)),6,'#ffffff');
  for(let i=0;i<16;i++){
    c.fillStyle=i<s.temps?'#ffd36a':'#164761';
    c.fillRect(24+50*i,336,43,12);
  }
}
function afficher(draw=true){
  el('val0').textContent=s.manche+' / 3';
  el('val1').textContent=(s.manche*180)+'°';
  el('val2').textContent=s.angle+'°';
  el('score').textContent=s.duo?'J1 bleu '+s.total[0]+' • J2 rose '+s.total[1]:'Total '+s.total[0]+' / 300';
  el('legende').textContent=(16-s.temps)+' temps restants. Posture : '+poses[pose]+'.';
  el('detail').textContent=s.note!==null?'Écart : '+Math.abs(s.angle-s.manche*180)+'° · Pénalité finale : '+s.penalite+' pts.':
    (s.angle>s.manche*180?'Cible dépassée de : '+(s.angle-s.manche*180):'Rotation restante : '+(s.manche*180-s.angle))+'° · Pénalité : '+s.penalite+' pts.';
  const status=(s.duo?'Joueur '+(s.joueur+1)+'. ':'')+(s.note!==null?s.note+' points. '+Bassin.resultat(s):
    actif?'Saut en cours.':s.temps?'En pause.':'Prêt pour le saut ?');
  if(el('etat').textContent!==status) el('etat').textContent=status;
  el('go').textContent=s.fin?'Rejouer':actif?'Pause':s.note!==null?'Saut suivant':s.temps?'Reprendre':'Démarrer';
  el('duo').disabled=actif || s.temps>0 || s.manche!==1 || s.joueur!==0;
  el('step').disabled=actif;
  poses.forEach((_,i)=>{
    el('b'+i).disabled=!actif;
    el('b'+i).setAttribute('aria-pressed',String(i===pose));
  });
  if(draw) scene();
}
function arret(){clearInterval(chrono);chrono=null;actif=false;stopFrame();}
function tick(){
  if(!actif) return;
  const previous=s;
  s=Bassin.avancer(s,pose);
  if(s.note!==null){arret();focusGo();}
  afficher(false);
  animate(previous);
}
function reset(){arret();s=Bassin.debut(el('duo').checked);pose=0;afficher();}
el('duo').onchange=el('reset').onclick=reset;
el('go').onclick=()=>{
  if(s.fin) return reset();
  if(actif){arret();afficher();focusGo();return;}
  if(s.note!==null){stopFrame();s=Bassin.suivant(s);pose=0;}
  actif=true;
  if(!el('step').checked) chrono=setInterval(tick,420);
  afficher();
  el('b'+pose).focus?.();
};
poses.forEach((_,i)=>el('b'+i).onclick=()=>{
  if(!actif) return;
  pose=i;
  if(el('step').checked) tick(); else afficher(false);
});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && actif){arret();afficher();focusGo();}
  if(!e.target?.matches?.('input,textarea,select,[contenteditable=true]') && !e.repeat && !e.altKey && !e.ctrlKey && !e.metaKey && /^[123]$/.test(e.key)) el('b'+(Number(e.key)-1)).click();
});
document.addEventListener('visibilitychange',()=>{if(document.hidden){arret();afficher();}});
if(typeof window!=='undefined') window.addEventListener('pagehide',()=>{arret();afficher();});
reduced.addEventListener?.('change',()=>{if(reduced.matches){arret();el('step').checked=true;afficher();}});
el('step').checked=reduced.matches;
reset();
