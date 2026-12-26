'use strict';
const assert=require('node:assert/strict');
const B=require('../studio/games/grand-plongeon/rules.js');
const S=require('../studio/games/safari-des-cimes/rules.js');
function saut(s,bon){
  const n=[0,5,14,23][s.manche];
  for(let i=0;i<16;i++) s=B.avancer(s,bon?Math.min(2,Math.max(0,n-i*2)):0);
  assert.equal(s.note,bon?100:0);
  assert.equal(B.avancer(s,2),s);
  return s;
}
for(const duo of [true,false]){
  for(let masque=0;masque<(duo?64:8);masque++){
    let s=B.debut(duo);
    for(let i=0;i<(duo?6:3);i++){
      assert.equal(s.joueur,duo?i%2:0);
      s=saut(s,Boolean(masque&(1<<i)));
      s=B.suivant(s);
    }
    assert(s.fin);
    const [a,b]=s.total;
    assert.equal(B.resultat(s),duo?(a===b?'Égalité !':a>b?'Victoire du joueur 1 !':'Victoire du joueur 2 !'):a>=240?'Défi réussi !':'Objectif manqué.');
  }
}
let essais=0;
for(let manche=1;manche<=3;manche++){
  let etats=[{...B.debut(),manche}];
  for(let t=0;t<16;t++){
    const suivants=new Map();
    for(const s of etats) for(const pose of [0,1,2]){
      const u=B.avancer(s,pose);
      assert.equal(u.angle,s.angle+5+pose*20);
      assert.equal(u.penalite,s.penalite+(t>=14 && pose?20:0));
      if(t===15) assert(u.note>=0 && u.note<=100);
      suivants.set([u.angle,u.penalite].join(),u);
      essais++;
    }
    etats=[...suivants.values()];
  }
}
let refus=0;
for(let t=0;t<500;t++){
  let s={...S.debut(),temps:t};
  while(!s.fin){
    const liste=S.oiseaux(s.temps),p=liste[S.album[s.prises]-1];
    const essai=S.photo(S.cadrer(s,p.x,p.y));
    if(essai.prises===s.prises){
      assert(liste.some(o=>o!==p && Math.abs(o.x-p.x)<=80 && Math.abs(o.y-p.y)<=56));
      refus++;s={...s,temps:s.temps+1};
    }else s=essai;
    assert(s.temps<t+200);
  }
  assert.equal(s.prises,6);
  assert.equal(S.photo(s),s);
}
let s=S.cadrer(S.debut(),-100,999);
assert.deepEqual([s.x,s.y],[80,304]);
for(let i=0;i<6;i++) s=S.photo(s);
assert.equal(s.fin,'Défi perdu.');
console.log(essais,'transitions de plongeon, 72 concours, 500 albums,',refus,'cadrages multiples refusés');

const vm=require('node:vm');
const fs=require('node:fs');
function ecran(slug){
  const lire=f=>fs.readFileSync(__dirname+'/../studio/games/'+slug+'/'+f,'utf8');
  const elements={},evenements={};
  for(const [,id] of lire('index.html').matchAll(/id="(\w+)"/g)){
    elements[id]={setAttribute(){},click(){if(!this.disabled)this.onclick();}};
  }
  const contexte=new Proxy({},{get:()=>()=>({addColorStop(){}})});
  const canvas={getContext:()=>contexte,addEventListener(k,f){this[k]=f;},
    getBoundingClientRect:()=>({width:420,height:180,left:0,top:0})};
  const document={querySelector:()=>canvas,getElementById:id=>elements[id],
    addEventListener(k,f){evenements[k]=f;}};
  let timer;
  const contexteJS=vm.createContext({document,matchMedia:()=>({matches:true}),
    setInterval:f=>{timer=f;},clearInterval:()=>{timer=null;}});
  for(const f of ['rules.js','game.js']) vm.runInContext(lire(f),contexteJS);
  return {elements,canvas,evenements,tick:()=>timer?.()};
}
const plongeon=ecran('grand-plongeon'),p=plongeon.elements;
p.duo.checked=true;p.duo.onchange();
for(let i=0;i<6;i++){
  p.go.click();
  const n=i%2?0:[5,14,23][i/2];
  for(let j=0;j<16;j++) p['b'+Math.min(2,Math.max(0,n-j*2))].click();
}
assert.match(p.etat.textContent,/Victoire du joueur 1/);
p.reset.click();p.step.checked=false;p.go.click();plongeon.tick();
plongeon.evenements.keydown({key:'Escape'});plongeon.tick();
assert.equal(p.val2.textContent,'5°');
const safari=ecran('safari-des-cimes'),q=safari.elements;
q.go.click();
for(let n=0;n<6;n++){
  const o=S.oiseaux(0)[S.album[n]-1];
  safari.canvas.pointerdown({clientX:o.x/2,clientY:o.y/2});
  safari.canvas.keydown({key:'Enter'});
}
assert.match(q.etat.textContent,/Album complet/);
q.reset.click();
assert.equal(q.val1.textContent,'9 / 9');
