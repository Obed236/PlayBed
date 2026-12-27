"use strict";
const assert = require("node:assert/strict");
const {grilles,bilan,associer,resoudre,conseiller} = require("../studio/games/tentes-et-arbres/rules.js");

// Second calcul, sans les fonctions du jeu. Affecter à chaque arbre un de ses quatre côtés.
function enumerer(g) {
  const n = g.lignes.length, resultats = [];
  const ligne = i=>Math.floor(i/n), colonne = i=>i%n;
  function parcourir(t) {
    if (t.length === g.arbres.length) {
      if (g.lignes.every((q,i)=>t.filter(x=>ligne(x)===i).length===q) &&
          g.colonnes.every((q,i)=>t.filter(x=>colonne(x)===i).length===q))
        resultats.push([...t].sort((a,b)=>a-b));
      return;
    }
    const a = g.arbres[t.length];
    for (const [dy,dx] of [[1,0],[-1,0],[0,1],[0,-1]]) {
      const y = ligne(a)+dy, x = colonne(a)+dx;
      if (x<0 || y<0 || x>=n || y>=n || g.arbres.includes(y*n+x)) continue;
      if (t.some(i=>Math.abs(ligne(i)-y)<=1 && Math.abs(colonne(i)-x)<=1)) continue;
      parcourir([...t,y*n+x]);
    }
  }
  parcourir([]);
  return resultats;
}

assert.equal(grilles.length,6);
assert.equal(associer({lignes:[0,0,0],arbres:[1,3]},[0,2]),true);
assert.equal(associer({lignes:[0,0,0],arbres:[1,8]},[0,2]),false);
assert.equal(associer({lignes:[0,0,0],arbres:[2]},[3]),false);
assert.match(bilan(grilles[0],[3,9]).erreur,/diagonales/);
assert.match(bilan(grilles[0],[1,3]).erreur,/trop/);
assert.match(bilan(grilles[0],[0]).erreur,/arbre/);
assert.equal(resoudre({lignes:[1,0,1],colonnes:[1,0,1],arbres:[1,7]}).length,2);
assert.equal(resoudre({lignes:[1,0,1],colonnes:[1,0,1],arbres:[1,4]}).length,0);
let indices=0;
for (const g of grilles) {
  const attendu=enumerer(g);
  assert.equal(attendu.length,1);
  assert.deepEqual(resoudre(g),attendu);
  const [s]=attendu;
  assert(bilan(g,s).gagne);
  for (const i of [-1,0.5,g.lignes.length**2,...g.arbres,...s]) assert(bilan(g,[...s,i]).erreur);
  for (const i of s) {
    const reste=s.filter(j=>j!==i);
    assert(!bilan(g,reste).gagne);
    for (const herbe of [[],[i]]) {
      assert.equal(conseiller(s,reste,herbe).i,i);
      indices++;
    }
  }
  assert.equal(conseiller(s,s,[]),null);
  for (let i=0;i<g.lignes.length**2;i++) {
    if (!s.includes(i) && !g.arbres.includes(i)) {
      assert.equal(conseiller(s,[i],[]).i,i);
      indices++;
    }
  }
  console.log(g.nom,s.join(","));
}
console.log("Six placements et associations uniques, "+indices+" indices vérifiés.");
