'use strict';
const assert=require('node:assert/strict');
const Vol=require('../studio/games/vents-de-cuivre/rules.js');
const Mine=require('../studio/games/la-veine-bleue/rules.js');
for(const carte of Vol.cartes){
  let victoires=0,pertes=0;
  function verifier(s){
    if(s.fin){
      assert.equal(Vol.avancer(s,0),s);
      if(s.fin.includes('réussie')){
        assert.deepEqual([s.x,s.h,s.pris],[12,1,2]);
        victoires++;
      }else pertes++;
      return;
    }
    for(const d of [-1,0,1]){
      const t=Vol.avancer(s,d);
      if(t===s) continue;
      assert(t.gaz>=0 && t.x>s.x && t.h>=1 && t.h<=4);
      verifier(t);
    }
  }
  verifier(Vol.depart(carte));
  console.log(carte.cibles,victoires,pertes);
  assert(victoires && pertes);
}
const vus=new Set();
let gains=0,defaites=0,chutes=0;
function explorer(s){
  const cle=[s.manche,s.total,...s.sac,s.fissure,s.etai,s.fin].join('/');
  if(vus.has(cle)) return;
  vus.add(cle);
  if(s.fin){
    assert.equal(Mine.extraire(s,0),s);
    assert.equal(Mine.remonter(s),s);
    assert.equal(Mine.soutenir(s),s);
    if(s.total>=30){assert.equal(s.fin,'Victoire !');gains++;}
    else{assert.equal(s.manche,3);defaites++;}
    return;
  }
  const [a,o,r]=s.sac;
  assert.equal(s.butin,2*(6-a)+4*(4-o));
  assert.equal(s.trace.length,13-a-o-r);
  const retour=Mine.remonter(s);
  assert.equal(retour.total,s.total+s.butin);
  if(retour!==s) explorer(retour);
  const fixe=Mine.soutenir(s);
  if(s.fissure && s.etai){
    assert(!fixe.etai && !fixe.fissure);
    explorer(fixe);
  }else assert.equal(fixe,s);
  const compte=[0,0,0];
  for(let i=0;i<a+o+r;i++){
    const t=Mine.extraire(s,i);
    const k=i<a?0:i<a+o?1:2;
    compte[k]++;
    if(k===2 && s.fissure){
      chutes++;
      assert.equal(t.total,s.total);
      assert.equal(t.butin,0);
      assert(t.fin || t.manche===s.manche+1);
    }else{
      assert.equal(t.butin+t.total,s.butin+s.total+[2,4,0][k]);
      if(t.trace.length) assert.equal(t.trace.at(-1),k);
    }
    assert.equal(t.etai,s.etai);
    if(compte[k]===1) explorer(t);
  }
  assert.deepEqual(compte,s.sac);
}
explorer(Mine.depart());
assert(gains && defaites && chutes);
console.log(vus.size,'états miniers distincts,',chutes,'tirages avec éboulement');

const vm=require('node:vm');
const fs=require('node:fs');
function interfaceJeu(slug){
  const dossier=__dirname+'/../studio/games/'+slug+'/';
  const lire=f=>fs.readFileSync(dossier+f,'utf8');
  const boutons={};
  let focus=null;
  function element(){return {children:[],append(...items){this.children.push(...items);},replaceChildren(...items){this.children=items;},focus(){if(!this.disabled&&!this.hidden)focus=this;},click(){if(!this.disabled){this.focus();this.onclick();}}};}
  for(const [,id] of lire('index.html').matchAll(/id="([^"]+)"/g)){
    boutons[id]=element();
  }
  const pinceau=new Proxy({},{get:()=>()=>({addColorStop(){}})});
  const document={
    getElementById:id=>boutons[id],
    createElement:()=>element(),
    get activeElement(){return focus;},
    querySelector:()=>({getContext:()=>pinceau}),
    addEventListener(type,fn){this[type]=fn;}
  };
  const contexte=vm.createContext({document});
  vm.runInContext('Math.random=()=>0',contexte);
  for(const script of ['rules.js','game.js']) vm.runInContext(lire(script),contexte);
  return {boutons,jouer:key=>document.keydown({key})};
}
const ballon=interfaceJeu('vents-de-cuivre');
assert(ballon.boutons.b2.disabled);
for(const k of '222') ballon.jouer(k);
assert.match(ballon.boutons.etat.textContent,/manqué/);
ballon.boutons.undo.click();
assert(!ballon.boutons.b0.disabled);
ballon.boutons.reset.click();
for(const k of '21133222') ballon.jouer(k);
assert.match(ballon.boutons.etat.textContent,/réussie/);
ballon.boutons.next.click();
assert.equal(ballon.boutons.val0.textContent,'2 / 4');
const puits=interfaceJeu('la-veine-bleue');
assert(puits.boutons.b1.disabled && puits.boutons.b2.disabled);
for(let n=0;n<11;n++) puits.jouer('1');
puits.jouer('3');
assert.match(puits.boutons.etat.textContent,/Victoire/);
puits.boutons.reset.click();
assert.equal(puits.boutons.val2.textContent,'0 / 30');
