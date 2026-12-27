"use strict";
// Simulation des actions. Les mesures de rendu sont réservées au test navigateur.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
let focus;
class Element {
  children = [];
  attrs = {};
  selectedIndex = 0;
  add(a) { this.children.push(a); }
  append(a) { this.children.push(a); }
  replaceChildren() { this.children = []; }
  setAttribute(n,v) { this.attrs[n] = v; }
  focus() { assert(!this.disabled); focus = this; }
}
const lire = nom => fs.readFileSync(path.join(__dirname,"../studio/games/tentes-et-arbres",nom),"utf8");
const ids = Object.fromEntries([...lire("index.html").matchAll(/id="(.*?)"/g)].map(m=>[m[1],new Element()]));
const contexte = vm.createContext({document:{getElementById:id=>ids[id],createElement:()=>new Element()},Option:Element});
for (const fichier of ["rules.js","game.js"]) vm.runInContext(lire(fichier),contexte);
const {grilles,resoudre} = require("../studio/games/tentes-et-arbres/rules.js");
const {plateau,niveau,annuler,reset,indice,suite,etat} = ids;
const touche = (bouton,key) => bouton.onkeydown({key,preventDefault(){}});
const boutons = ()=>plateau.children.filter(b=>b.onclick);
const [ancien,,arbre] = boutons();
touche(ancien,"ArrowRight");
assert.equal(focus,boutons()[1]);
arbre.onclick();
touche(arbre,"t");
assert.equal(arbre.className,"arbre");
assert(annuler.disabled);
ancien.onclick();
assert.match(etat.textContent,/arbre/);
indice.onclick();
assert.equal(focus,ancien);
assert.equal(ancien.className,"tente cible");
annuler.onclick();
assert.equal(ancien.className,"vide");
for (const v of ["tente","herbe","vide"]) {
  ancien.onclick();
  assert.equal(ancien.className,v);
}
reset.onclick();
ancien.onclick();
assert.equal(boutons()[0].className,"vide");
for (const [k,g] of grilles.entries()) {
  assert.equal(niveau.selectedIndex,k);
  assert(suite.disabled && annuler.disabled);
  const [solution]=resoudre(g);
  const b=boutons();
  assert.equal(b.length,g.lignes.length**2);
  assert.equal(b.filter(x=>x.tabIndex===0).length,1);
  touche(b[solution[0]],"H");
  indice.onclick();
  assert.match(etat.textContent,/herbe/);
  touche(b[solution[0]],"Delete");
  for (const i of solution) {
    indice.onclick();
    assert.equal(focus,b[i]);
    assert.match(b[i].className,/vide cible/);
    if (k%2) b[i].onclick(); else touche(b[i],"t");
  }
  assert(b.every(x=>x.disabled));
  assert.equal(focus,k===5 ? reset : suite);
  assert.match(etat.textContent,/réussi/);
  const annonce=etat.textContent;
  annuler.onclick();
  indice.onclick();
  touche(b[solution[0]],"Delete");
  assert.equal(etat.textContent,annonce);
  suite.onclick();
}
assert.equal(niveau.selectedIndex,5);
reset.onclick();
assert.equal(ids.compte.textContent,"0 / 9");
console.log("Simulation OK : six victoires, clavier, clic, indices, annulation et reprise.");
