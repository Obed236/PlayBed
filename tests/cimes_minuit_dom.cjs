const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");

let focus;
class Element {
  children = [];
  classList = {toggle(){},add(){},remove(){}};
  setAttribute(){}
  focus(){focus=this;}
  append(child){ this.children.push(child); }
  add(option){
    if (!this.children.length) this.value=option.value;
    this.append(option);
  }
  querySelectorAll(){return this.children.slice(1);}
  replaceChildren(...items){ this.children=items; this.value=""; }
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
    document:{addEventListener(){},createElementNS:()=>new Element(),getElementById:id=>elements[id],createElement:()=>new Element()},
    Option:class {constructor(label,value){this.value=String(value);}}
  });
  vm.runInContext("Math.random=()=>0.94",contexte);
  for(const fichier of ["rules.js","game.js"]) vm.runInContext(lire(fichier),contexte);
  return elements;
}
function verifierFin(jeu,commandes){
  assert.ok(commandes.every(b=>b.disabled));
  const dernier=jeu.niveau.value==="5";
  assert.equal(focus,dernier?jeu.reset:jeu.suite);
  if(!dernier)jeu.suite.click();
  const valeur=jeu.niveau.value;
  jeu.suite.onclick();
  assert.equal(jeu.niveau.value,valeur);
}
const de=ouvrir("le-de-des-cimes");
for(const chemin of ["EESSSE","ESOSEESESE","SSENONESEESSSE","EEESENOOOSSEESES","SSSSEENNNEEESSS","SSEESSOSONEESEEE"]){
  for(const d of chemin)de.touches.children["NOSE".indexOf(d)].click();
  assert.match(de.etat.textContent,/réussi/);
  de.retour.click();
  assert.doesNotMatch(de.etat.textContent,/réussi/);
  de.touches.children["NOSE".indexOf(chemin.at(-1))].click();
  verifierFin(de,de.touches.children);
}
const f=ouvrir("fils-de-minuit");
const {cartes}=require("../studio/games/fils-de-minuit/rules.js");
for(const carte of cartes){
  const ordre=carte.slice();
  assert.ok(f.zone.children[1].disabled);
  for(let i=1;i<ordre.length;i++){
    const j=ordre.indexOf(i);
    if(i===j)continue;
    f.zone.children[i+1].click();
    f.zone.children[j+1].click();
    [ordre[i],ordre[j]]=[ordre[j],ordre[i]];
  }
  assert.match(f.etat.textContent,/réussi/);
  verifierFin(f,f.zone.children.slice(1));
}
console.log("12 niveaux terminés en simulation DOM");
