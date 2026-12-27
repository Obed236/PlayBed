"use strict";
// Simulation des événements et du focus. Les mesures réelles relèvent de tamis_browser.py.
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
let focus;
class Element {
  children = [];
  attrs = {};
  selectedIndex = 0;
  add(a) { this.children.push(a); }
  append(...a) { this.children.push(...a); }
  replaceChildren(...a) { this.children = a; }
  setAttribute(n,v) { this.attrs[n] = v; }
  focus() { assert(!this.disabled); focus = this; }
}
const lire = nom => fs.readFileSync(path.join(__dirname, "../studio/games/atelier-des-tamis", nom), "utf8");
const ids = Object.fromEntries([...lire("index.html").matchAll(/id="(.*?)"/g)].map(m => [m[1],new Element()]));
const contexte = vm.createContext({
  document: { getElementById: id => ids[id], createElement: () => new Element() },
  Option: Element
});
for (const fichier of ["rules.js","game.js"]) vm.runInContext(lire(fichier),contexte);
const { a,b,reset,suite,tamis,niveau,etat,budget } = ids;
const filtre = f => tamis.children.find(c => c.id === "filtre" + f);
function envoyer(f, bac) {
  assert(!filtre(f).disabled);
  filtre(f).onclick();
  assert(!bac.disabled);
  bac.onclick();
  assert(a.disabled && b.disabled);
}
assert.equal(niveau.children.length,6);
function verifierLibelles(n) {
  const formes = ["Rond", "Carré", "Tri.", "Los."];
  const complets = ["Rond", "Carré", "Triangle", "Losange"];
  const couleurs = ["Or", "Bleu", "Rose", "Vert"];
  for (let i=0; i<n; i++) {
    assert.equal(filtre(i).textContent, formes[i]);
    assert.equal(filtre(i).attrs["aria-label"], "Ligne " + complets[i]);
    assert.equal(filtre(n+i).textContent, couleurs[i]);
    assert.equal(filtre(n+i).attrs["aria-label"], "Colonne " + couleurs[i]);
  }
}
verifierLibelles(3);
assert(filtre(3).disabled);
const ancien = filtre(1);
ancien.onclick();
ancien.onclick();
assert(a.disabled && b.disabled);
envoyer(0,a);
assert.match(etat.textContent,/dépassé/);
assert.equal(focus,reset);
const annonce = etat.textContent;
filtre(1).onclick();
a.onclick();
suite.onclick();
assert.equal(etat.textContent,annonce);
assert.equal(niveau.selectedIndex,0);
reset.onclick();
ancien.onclick();
assert(a.disabled && b.disabled);
envoyer(0,b);
envoyer(1,a);
assert.match(etat.textContent,/Plus de passage/);
assert.equal(focus,reset);
reset.onclick();
const chemins = [
  [[1,a],[4,b]], [[3,a],[2,b]], [[1,b],[5,a],[2,b]],
  [[4,a],[3,b],[5,a]], [[4,a],[0,b],[6,a],[3,b]], [[4,b],[1,a],[6,b],[2,a],[5,b]]
];
for (const [i,chemin] of chemins.entries()) {
  assert.equal(niveau.selectedIndex,i);
  verifierLibelles(i < 3 ? 3 : 4);
  assert(suite.disabled);
  for (const [f,bac] of chemin) envoyer(f,bac);
  assert.match(etat.textContent,/parfait|réussi/);
  assert.equal(focus,i === 5 ? reset : suite);
  assert(tamis.children.filter(c => c.onclick).every(c => c.disabled));
  suite.onclick();
}
assert.equal(niveau.selectedIndex,5);
reset.onclick();
assert.equal(budget.textContent,"5 passages");
niveau.selectedIndex = 0;
niveau.onchange();
assert.equal(budget.textContent,"2 passages");
console.log("Simulation des six tris, échecs, focus, événements tardifs et reprise réussie.");
