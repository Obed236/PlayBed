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
const lire = nom => fs.readFileSync(path.join(__dirname,"../studio/games/grille-binaire",nom),"utf8");
const ids = Object.fromEntries([...lire("index.html").matchAll(/id="(.*?)"/g)].map(m=>[m[1],new Element()]));
const contexte = vm.createContext({document:{getElementById:id=>ids[id],createElement:()=>new Element()},Option:Element});
for (const fichier of ["rules.js","game.js"]) vm.runInContext(lire(fichier),contexte);
const {grilles,resoudre} = require("../studio/games/grille-binaire/rules.js");
const {plateau,niveau,annuler,reset,indice,suite,etat} = ids;
const touche = (bouton,key) => bouton.onkeydown({key,preventDefault(){}});
const [fixe,ancien] = plateau.children;
touche(fixe,"1");
fixe.onclick();
assert.equal(fixe.textContent,"0");
touche(fixe,"ArrowLeft");
assert.equal(focus,fixe);
touche(fixe,"ArrowRight");
assert.equal(focus,ancien);
ancien.onclick();
assert.match(etat.textContent,/trois/);
indice.onclick();
assert.equal(focus,ancien);
assert.equal(ancien.textContent,"0");
annuler.onclick();
assert.equal(ancien.textContent,"");
for (const v of ["0","1",""]) {
  ancien.onclick();
  assert.equal(ancien.textContent,v);
}
reset.onclick();
ancien.onclick();
touche(ancien,"1");
assert.equal(plateau.children[1].textContent,"");
for (const [k,g] of grilles.entries()) {
  assert.equal(niveau.selectedIndex,k);
  assert(suite.disabled && annuler.disabled);
  const [solution] = resoudre(g);
  assert.equal(plateau.children.filter(b=>b.tabIndex===0).length,1);
  plateau.children.forEach((b,i) => {
    if (g.join("")[i] === ".") touche(b,solution[i]);
  });
  assert(plateau.children.every(b=>b.disabled));
  assert.equal(focus,k===5 ? reset : suite);
  const annonce = etat.textContent;
  indice.onclick();
  annuler.onclick();
  touche(plateau.children[0],"Delete");
  assert.equal(etat.textContent,annonce);
  suite.onclick();
}
assert.equal(niveau.selectedIndex,5);
reset.onclick();
assert.equal(plateau.children.map(b=>b.textContent||".").join(""),grilles[5].join(""));
console.log("Simulation OK : verrouillage, indices, annulation, focus, six victoires et reprise.");
