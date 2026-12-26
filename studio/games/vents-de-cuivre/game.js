'use strict';
const el=id=>document.getElementById(id);
const c=document.querySelector('canvas').getContext('2d');
const historique=[];
let numero=0, vol;
function ovale(x,y,a,b,couleur){
  c.fillStyle=couleur;
  c.beginPath();
  c.ellipse(x,y,a,b,0,0,Math.PI*2);
  c.fill();
}
function dessiner(){
  const ciel=c.createLinearGradient(0,0,0,360);
  ciel.addColorStop(0,'#73c3d6');
  ciel.addColorStop(.8,'#ffe0ab');
  c.fillStyle=ciel;
  c.fillRect(0,0,840,360);
  ovale(672,85,58,58,'#fff2c4');
  for(let i=0;i<2;i++){
    c.fillStyle=['#cf8464','#904439'][i];
    c.beginPath();
    c.moveTo(0,360);
    for(let x=0;x<=850;x+=10) c.lineTo(x,276+34*i+25*Math.cos(x/78+i)+12*Math.sin(x/31));
    c.lineTo(840,360);
    c.fill();
  }
  c.textAlign='center';
  c.font='bold 23px sans-serif';
  for(let h=1;h<=4;h++){
    const y=345-73*h;
    c.fillStyle='#192e44';
    c.fillRect(0,y-18,55,36);
    c.fillStyle='white';
    c.fillText('+'+vol.carte.vents[h-1],28,y+8);
    for(let i=0;i<=12;i++){
      const x=83+60*i;
      ovale(x,y,5,5,'#304655');
      if(h===1){
        c.fillStyle='#42251e';
        c.fillRect(x-18,321,36,36);
        c.fillStyle='white';
        c.fillText(i,x,347);
      }
    }
  }
  c.fillStyle='#145844';
  c.fillRect(774,288,58,9);
  c.fillRect(825,245,4,50);
  c.fillRect(802,245,26,15);
  for(const [col,h] of vol.carte.cibles.slice(vol.pris)){
    const x=83+60*col,y=345-73*h;
    c.fillStyle='#653021'; c.fillRect(x-24,y-18,48,36);
    c.fillStyle='white'; c.fillRect(x-20,y-14,40,28);
    c.beginPath();c.moveTo(x-21,y-14);c.lineTo(x,y+3);c.lineTo(x+21,y-14);
    c.strokeStyle='#653021';c.lineWidth=4;c.stroke();
  }
  const x=83+60*Math.min(vol.x,12),y=345-73*vol.h;
  c.fillStyle='#532f20';c.fillRect(x-10,y+13,20,16);
  ovale(x,y-8,26,29,'#992e1d');
  ovale(x,y-8,18,28,'#ffb44c');
  ovale(x,y-8,8,28,'#d33f20');
}
function afficher(){
  const cible=vol.carte.cibles[vol.pris] || [12,1];
  el('val0').textContent=(numero+1)+' / '+Vol.cartes.length;
  el('val1').textContent=vol.gaz;
  el('val2').textContent=vol.pris+' / 2';
  el('legende').textContent='Vent du bas vers le haut : '+vol.carte.vents.map(v=>'+'+v).join(' / ')+'.';
  el('etat').textContent=vol.fin ? vol.fin+' Colonne '+vol.x+', niveau '+vol.h+'.' : 'Colonne '+vol.x+', niveau '+vol.h+'. Vise la colonne '+cible[0]+', niveau '+cible[1]+'.';
  [1,0,-1].forEach((d,i)=>{el('b'+i).disabled=Vol.avancer(vol,d)===vol;});
  el('undo').disabled=!historique.length;
  el('next').hidden=vol.fin!=='Livraison réussie !';
  el('next').textContent=numero===Vol.cartes.length-1?'Rejouer les quatre vols':'Vol suivant';
  dessiner();
}
function debut(){
  vol=Vol.depart(Vol.cartes[numero]);
  historique.length=0;
  afficher();
}
[1,0,-1].forEach((d,i)=>el('b'+i).onclick=()=>{
  const suite=Vol.avancer(vol,d);
  if(suite===vol) return;
  historique.push(vol);
  vol=suite;
  afficher();
});
el('undo').onclick=()=>{if(historique.length){vol=historique.pop();afficher();}};
el('reset').onclick=debut;
el('next').onclick=()=>{numero=(numero+1)%Vol.cartes.length;debut();};
document.addEventListener('keydown',e=>{
  if(!e.repeat && !e.altKey && !e.ctrlKey && !e.metaKey && /^[123]$/.test(e.key)) el('b'+(Number(e.key)-1)).click();
});
debut();
