'use strict';
const el=id=>document.getElementById(id);
const c=document.querySelector('canvas').getContext('2d');
let mine=Mine.depart();
function forme(teinte,points){
  c.fillStyle=teinte;
  c.beginPath();
  points.forEach(([x,y])=>c.lineTo(x,y));
  c.closePath();
  c.fill();
}
function cristal(x,y,t,k){
  const [ombre,face,lumiere]=[
    ['#1853ae','#348bee','#9befff'],
    ['#a85c27','#f4ac37','#ffed95'],
    ['#494359','#827f95','#bbbccf']
  ][k];
  c.save();
  c.translate(x,y);
  c.scale(t,t);
  const haut=k===2?-16:-35;
  forme(ombre,[[-22,-7],[0,haut],[23,-5],[14,22],[-13,22]]);
  forme(face,[[-22,-7],[0,haut],[6,0],[-13,22]]);
  forme(lumiere,[[0,haut],[23,-5],[6,0]]);
  c.restore();
}
function dessin(){
  const halo=c.createRadialGradient(420,180,15,420,180,430);
  halo.addColorStop(0,mine.fissure?'#873f48':'#205277');
  halo.addColorStop(1,'#111a36');
  c.fillStyle=halo;c.fillRect(0,0,840,360);
  for(let i=0;i<18;i++){
    const x=i*50, bas=40+Math.sin(i*4)*30;
    forme('#11172f',[[x-50,0],[x,bas],[x+40,0]]);
    forme('#182343',[[x-6,bas],[x+40,0],[x+17,0]]);
  }
  for(const x of [65,743]){
    c.fillStyle='#774535';c.fillRect(x,64,32,280);
    c.fillStyle='#c98552';c.fillRect(x,64,10,280);
  }
  c.fillStyle='#b5734c'; c.fillRect(32,43,776,36);
  c.fillStyle='#f6b579'; c.fillRect(32,43,776,6);
  if(mine.fissure) forme('#fff1bd',[[430,30],[388,60],[420,65],[397,105],[454,58],[415,55]]);
  c.textAlign='center';c.font='bold 28px sans-serif';
  if(mine.fin){
    c.fillStyle='#fff';c.font='bold 44px sans-serif';
    c.fillText(mine.total+' points',420,195);
    return;
  }
  mine.sac.forEach((v,i)=>{
    const x=210+210*i;
    cristal(x,159,1.8,i);
    c.fillStyle='#ffffff';c.fillText(['Azur','Or','Roche'][i]+' × '+v,x,246);
  });
  c.fillStyle='#090f22';c.fillRect(0,275,840,85);
  for(let i=0;i<13;i++){
    c.fillStyle='#202e4a'; c.fillRect(34+60*i,290,52,54);
    if(i<mine.trace.length) cristal(60+60*i,321,.83,mine.trace[i]);
  }
}
function afficher(){
  el('val0').textContent=mine.manche+' / 3';
  el('val1').textContent=mine.butin;
  el('val2').textContent=mine.total+' / 30';
  const [a,o,r]=mine.sac;
  const danger=Math.round(100*r/(a+o+r));
  el('legende').textContent=mine.fin?'Score final : '+mine.total+' points.':
    'Azur × '+a+' (+2), or × '+o+' (+4), roches × '+r+'.';
  el('etat').textContent=mine.message+' '+(mine.fin ||
    (mine.fissure?'Risque d’éboulement : ':'Risque de fissure : ')+danger+' %.');
  el('outil').textContent=mine.etai?'Étai disponible':'Étai utilisé';
  el('b0').disabled=Boolean(mine.fin);
  el('b1').disabled=!mine.fissure || !mine.etai || Boolean(mine.fin);
  el('b2').disabled=!mine.trace.length || Boolean(mine.fin);
  dessin();
}
el('b0').onclick=()=>{
  const taille=mine.sac.reduce((a,b)=>a+b,0);
  mine=Mine.extraire(mine,Math.floor(Math.random()*taille));
  afficher();
};
el('b1').onclick=()=>{mine=Mine.soutenir(mine);afficher();};
el('b2').onclick=()=>{mine=Mine.remonter(mine);afficher();};
el('reset').onclick=()=>{mine=Mine.depart();afficher();};
document.addEventListener('keydown',e=>{
  if(!e.repeat && !e.altKey && !e.ctrlKey && !e.metaKey && /^[123]$/.test(e.key)) el('b'+(Number(e.key)-1)).click();
});
afficher();
