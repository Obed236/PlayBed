const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");

let focused;
class Element {
  children = [];
  classList = {toggle(){},add(){},remove(){}};
  setAttribute(){}
  focus(){focused=this;}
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
assert.equal(p.restant.textContent,"Pesées restantes : 2");
for(const groupe of [[1,2,3,4,4,5,5,6,6],[7,8,8]]){
  assert.ok(p.peser.disabled);
  for(const n of groupe) p.pieces.children[n-1].click();
  p.peser.click();
  assert.match(p.restant.textContent,/Pesées restantes : [01]/);
}
p.pieces.children[8].click();
assert.match(p.etat.textContent,/Bravo/);
assert.equal(focused,p.nouveau);
assert.equal(p.restant.textContent,"Pesées restantes : 0");
const won=p.etat.textContent;
p.peser.onclick();p.choisir.onclick();p.pieces.children[0].onclick();
assert.equal(p.etat.textContent,won);
p.nouveau.click();
assert.equal(focused,p.pieces.children[0]);
assert.equal(p.journal.children.length,0);
assert.equal(p.restant.textContent,"Pesées restantes : 2");
p.choisir.click();
p.pieces.children[0].click();
assert.match(p.etat.textContent,/Raté/);
assert.equal(focused,p.nouveau);
const v=ouvrir("les-encheres-du-phare");
for(const duo of [false,true]){
  if(duo) v.duo.click();
  for(let i=0;i<9;i++){
    for(const invalid of [""," ","-1","1.5","19","abc"]){
      v.mise.value=invalid;v.valider.onclick();
      assert.equal(v.journal.children.length,i);
      assert.ok(!v.offre.hidden);
    }
    v.mise.value="2";
    v.valider.click();
    if(duo){
      assert.ok(v.offre.hidden);
      assert.equal(v.mise.children.length,0);
      const before=v.journal.children.length;
      v.valider.onclick();
      assert.equal(v.journal.children.length,before);
      assert.ok(v.offre.hidden);
      assert.equal(focused,v.passer);
      v.passer.click();
      assert.equal(focused,v.mise);
      for(const invalid of [""," ","-1","1.5","19","abc"]){
        v.mise.value=invalid;v.valider.onclick();
        assert.equal(v.journal.children.length,before);
      }
      v.passer.onclick();
      v.mise.value="1";
      v.valider.click();
      if(i<8) v.passer.click();
    }
  }
  assert.equal(v.journal.children.length,9);
  assert.ok(v.offre.hidden);
  assert.equal(focused,duo?v.duo:v.solo);
  const terminal=v.etat.textContent;
  v.passer.onclick();v.valider.onclick();
  assert.ok(v.offre.hidden&&v.passer.hidden);
  assert.equal(v.journal.children.length,9);
  assert.equal(v.etat.textContent,terminal);
}
assert.match(v.joueurs.children[0].textContent,/33 pts/);
console.log("Interfaces simulées : pesées, victoire, défaite, reprise, solo et duo validés");
