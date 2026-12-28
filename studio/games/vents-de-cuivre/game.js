'use strict';
const el=id=>document.getElementById(id);
const c=document.querySelector('canvas').getContext('2d');
const historique=[];
let numero=0, vol,paused=false,frame=0,animation=null;
const reduced=()=>typeof matchMedia==='function'&&matchMedia('(prefers-reduced-motion: reduce)').matches;
const px=x=>83+60*Math.min(x,12),py=h=>394-82*h;
function ovale(x,y,a,b,couleur){c.fillStyle=couleur;c.beginPath();c.ellipse(x,y,a,b,0,0,Math.PI*2);c.fill();}
function drawBalloon(x,y){
  c.strokeStyle='#5e3325';c.lineWidth=3;c.beginPath();c.moveTo(x-17,y+14);c.lineTo(x-11,y+34);c.moveTo(x+17,y+14);c.lineTo(x+11,y+34);c.stroke();
  c.fillStyle='#653624';c.fillRect(x-12,y+32,24,17);c.fillStyle='#d5a26c';c.fillRect(x-9,y+34,18,8);
  ovale(x,y-8,26,30,'#992e1d');ovale(x,y-8,19,29,'#ffb44c');ovale(x,y-8,8,29,'#d33f20');
}
function dessiner(balloon=vol){
  const ciel=c.createLinearGradient(0,0,0,420);ciel.addColorStop(0,'#73c3d6');ciel.addColorStop(.8,'#ffe0ab');c.fillStyle=ciel;c.fillRect(0,0,840,420);ovale(670,88,58,58,'#fff2c4');
  for(let i=0;i<2;i++){c.fillStyle=['#cf8464','#904439'][i];c.beginPath();c.moveTo(0,420);for(let x=0;x<=850;x+=10)c.lineTo(x,321+34*i+25*Math.cos(x/78+i)+12*Math.sin(x/31));c.lineTo(840,420);c.fill();}
  c.textAlign='center';c.font='bold 30px sans-serif';
  for(let h=1;h<=4;h++){
    const y=py(h);c.strokeStyle='#637979';c.lineWidth=2;c.setLineDash([6,8]);c.beginPath();c.moveTo(57,y);c.lineTo(826,y);c.stroke();c.setLineDash([]);
    c.fillStyle='#233b4d';c.fillRect(0,y-23,57,46);c.fillStyle='#fff';c.fillText('+'+vol.carte.vents[h-1],28,y+10);
    for(let i=0;i<=12;i++){const x=px(i);ovale(x,y,5,5,'#304655');if(h===1){c.fillStyle='#42251e';c.fillRect(x-23,369,46,43);c.fillStyle='#fff';c.fillText(i,x,401);}}
  }
  // Draw the actual completed path, not a second or approximate trajectory.
  if(historique.length){c.strokeStyle='#8c4b35';c.lineWidth=5;c.setLineDash([9,7]);c.beginPath();const start=historique[0];c.moveTo(px(start.x),py(start.h));for(const s of historique.slice(1))c.lineTo(px(s.x),py(s.h));c.lineTo(px(balloon.x),py(balloon.h));c.stroke();c.setLineDash([]);}
  c.fillStyle='#145844';c.fillRect(774,338,58,9);c.fillRect(825,292,4,50);c.fillRect(802,292,26,15);
  for(const [col,h] of vol.carte.cibles.slice(balloon.pris??vol.pris)){
    const x=px(col),y=py(h);c.fillStyle='#653021';c.fillRect(x-25,y-18,50,36);c.fillStyle='#fff4db';c.fillRect(x-21,y-14,42,28);c.beginPath();c.moveTo(x-21,y-14);c.lineTo(x,y+3);c.lineTo(x+21,y-14);c.strokeStyle='#653021';c.lineWidth=4;c.stroke();
  }
  drawBalloon(px(balloon.x),py(balloon.h));
}
function stopAnimation(){if(frame&&typeof cancelAnimationFrame==='function')cancelAnimationFrame(frame);frame=0;animation=null;}
function transit(from){
  stopAnimation();
  if(reduced()||typeof requestAnimationFrame!=='function'||typeof performance==='undefined'){dessiner();return;}
  const start=performance.now(),goal=vol;animation={from,goal};
  const tick=now=>{
    if(!animation)return;
    const t=Math.max(0,Math.min(1,(now-start)/270));
    if(reduced()||paused||t===1){stopAnimation();dessiner();return;}
    dessiner({x:from.x+(goal.x-from.x)*t,h:from.h+(goal.h-from.h)*t,pris:from.pris});
    frame=requestAnimationFrame(tick);
  };
  frame=requestAnimationFrame(tick);
}
function afficher(from=null){
  const beforeFocus=document.activeElement;
  const cible=vol.carte.cibles[vol.pris]||[12,1];
  el('scenario').textContent=vol.carte.nom;
  el('val0').textContent=(numero+1)+' / '+Vol.cartes.length;
  el('val1').textContent=vol.gaz+' / '+vol.carte.gaz;
  el('val2').textContent=vol.pris+' / 2';
  el('legende').textContent='Vent, niveaux 1 à 4 : '+vol.carte.vents.map(v=>'+'+v).join(' / ')+'.';
  el('position').textContent='Colonne '+vol.x+' · niveau '+vol.h;
  el('target').textContent=(vol.pris===2?'Piste':'Lettre '+(vol.pris+1))+' : '+cible[0]+' · niveau '+cible[1];
  const objectives=el('objective-list');objectives.replaceChildren();
  vol.carte.cibles.forEach(([col,level],i)=>{const li=document.createElement('li');li.textContent='Lettre '+(i+1)+' : colonne '+col+', niveau '+level+' ('+(i<vol.pris?'récupérée':'à récupérer')+')';objectives.append(li);});
  const landing=document.createElement('li');landing.textContent='Piste : colonne 12, niveau 1 ('+(vol.fin==='Livraison réussie !'?'atteinte':'à atteindre après les deux lettres')+')';objectives.append(landing);
  el('etat').textContent=paused?'Vol en pause.':vol.fin ? vol.fin+' Colonne '+vol.x+', niveau '+vol.h+'.' : 'Vise la colonne '+cible[0]+', niveau '+cible[1]+'.';
  el('etat').className=vol.fin==='Livraison réussie !'?'won':vol.fin?'lost':'';
  [1,0,-1].forEach((d,i)=>{const s=Vol.avancer(vol,d);el('b'+i).disabled=paused||s===vol;el('preview'+i).textContent=s===vol?'Indisponible':s.fin&&s.fin!=='Livraison réussie !'?'Échec : '+s.x+' · N'+s.h:'Col. '+s.x+' · N'+s.h+(d===1?' · −1 gaz':'');});
  el('undo').disabled=paused||!historique.length;
  el('pause').disabled=Boolean(vol.fin);el('pause').textContent=paused?'Reprendre':'Pause';
  el('next').hidden=vol.fin!=='Livraison réussie !';el('next').disabled=el('next').hidden;
  el('next').textContent=numero===Vol.cartes.length-1?'Rejouer les quatre vols':'Vol suivant';
  if(from)transit(from);else{stopAnimation();dessiner();}
  if(from&&vol.fin){el(vol.fin==='Livraison réussie !'?'next':'undo').focus({preventScroll:true});}
  else if(beforeFocus&&(beforeFocus.disabled||beforeFocus.hidden)){
    const target=paused?el('pause'):[el('b1'),el('b0'),el('b2'),el('reset')].find(button=>!button.disabled&&!button.hidden);
    target?.focus({preventScroll:true});
  }
}
function debut(){stopAnimation();vol=Vol.depart(Vol.cartes[numero]);historique.length=0;paused=false;afficher();}
function pause(){if(vol.fin)return;paused=!paused;afficher();}
[1,0,-1].forEach((d,i)=>el('b'+i).onclick=()=>{if(paused)return;const suite=Vol.avancer(vol,d);if(suite===vol)return;const from=vol;historique.push(vol);vol=suite;afficher(from);});
el('undo').onclick=()=>{if(!paused&&historique.length){vol=historique.pop();afficher();}};
el('reset').onclick=debut;el('pause').onclick=pause;
el('next').onclick=()=>{if(vol.fin==='Livraison réussie !'){numero=(numero+1)%Vol.cartes.length;debut();[el('b1'),el('b0'),el('b2')].find(button=>!button.disabled)?.focus({preventScroll:true});}};
document.addEventListener('keydown',e=>{if(e.repeat||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;if(e.key==='Escape'){if(e.preventDefault)e.preventDefault();pause();}else if(/^[123]$/.test(e.key))el('b'+(Number(e.key)-1)).click();});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&!vol.fin&&!paused){paused=true;afficher();}});
debut();
