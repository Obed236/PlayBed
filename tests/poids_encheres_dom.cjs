const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");

class Element {
  children = [];
  classList = {toggle(){},add(){},remove(){}};
  setAttribute(){}
  focus(){}
  append(child){ this.children.push(child); }
  add(option){
    if (!this.children.length) this.value=option.value;
    this.append(option);
  }
  replaceChildren(){ this.children=[]; this.value=""; }
  click(){
    assert.ok(!this.disabled && !this.hidden);
    this.onclick();
  }
}
function ouvrir(slug){
  const dossier=path.join(__dirname,"../studio/games",slug);
  const lire=nom=>fs.readFileSync(path.join(dossier,nom),"utf8");
  const elements={};
  for(const [,id] of lire("index.html").matchAll(/id="([^"]+)"/g)) elements[id]=new Element();
  const contexte=vm.createContext({
    document:{getElementById:id=>elements[id],createElement:()=>new Element()},
    Option:class {constructor(label,value){this.value=String(value);}}
  });
  vm.runInContext("Math.random=()=>0.94",contexte);
  for(const fichier of ["rules.js","game.js"]) vm.runInContext(lire(fichier),contexte);
  return elements;
}
const p=ouvrir("le-poids-du-doute");
for(const groupe of [[1,2,3,4,4,5,5,6,6],[7,8,8]]){
  assert.ok(p.peser.disabled);
  for(const n of groupe) p.pieces.children[n-1].click();
  p.peser.click();
}
p.pieces.children[8].click();
assert.match(p.etat.textContent,/Bravo/);
p.nouveau.click();
assert.equal(p.journal.children.length,0);
p.choisir.click();
p.pieces.children[0].click();
assert.match(p.etat.textContent,/Raté/);
const v=ouvrir("les-encheres-du-phare");
for(const duo of [false,true]){
  if(duo) v.duo.click();
  for(let i=0;i<9;i++){
    v.mise.value="2";
    v.valider.click();
    if(duo){
      assert.ok(v.offre.hidden);
      assert.equal(v.mise.children.length,0);
      v.passer.click();
      v.mise.value="1";
      v.valider.click();
      if(i<8) v.passer.click();
    }
  }
  assert.equal(v.journal.children.length,9);
  assert.ok(v.offre.hidden);
}
assert.match(v.joueurs.children[0].textContent,/33 pts/);
console.log("Interfaces simulées : pesées, victoire, défaite, reprise, solo et duo validés");
