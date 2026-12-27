"use strict";
const assert = require("node:assert/strict");
const { niveaux, initialiser, trier } = require("../studio/games/atelier-des-tamis/rules.js");

// Oracle : une particule par objet, sans indexation de grille ni sélection du moteur.
let essais = 0;
const fins = new Set();
function verifier(niveau) {
  const n = niveau.stock.length;
  const particules = [];
  niveau.stock.forEach((ligne, forme) => {
    assert.equal(ligne.length, n);
    [...ligne].forEach((q, couleur) => {
      for (let k=0; k<Number(q); k++) particules.push({forme, couleur});
    });
  });
  const demande = [...niveau.a, ...niveau.b];
  assert.equal(particules.length, demande.reduce((a,b) => a+b));
  const solutions = [];
  function explorer(etat, libres, remplis, coups) {
    Object.freeze(etat.stock);
    etat.besoins.forEach(Object.freeze);
    Object.freeze(etat.besoins);
    Object.freeze(etat);
    const attendu = demande.map((q,i) => q - remplis[i]);
    assert.deepEqual(etat.besoins.flat(), attendu);
    assert.equal(etat.reste, niveau.budget - coups.length);
    assert.deepEqual(etat.stock, Array.from({length:n*n}, (_,i) =>
      libres.filter(p => p.forme*n + p.couleur === i).length));
    const fin = attendu.some(q => q < 0) ? "surplus" : libres.length === 0 ? "gagne"
      : coups.length === niveau.budget ? "epuise" : "jeu";
    assert.equal(etat.statut, fin);
    fins.add(fin);
    if (fin === "gagne") solutions.push(coups);
    for (let f=0; f<2*n; f++) {
      const lot = libres.filter(p => p.forme === f || n + p.couleur === f);
      for (const bac of [0,1]) {
        const suivant = trier(etat, f, bac);
        essais++;
        if (!lot.length || fin !== "jeu") {
          assert.equal(suivant, etat);
          continue;
        }
        const total = remplis.slice();
        for (const p of lot) total[bac ? n+p.couleur : p.forme]++;
        explorer(suivant, libres.filter(p => !lot.includes(p)), total, coups.concat([[f,bac]]));
      }
    }
  }
  const depart = initialiser(niveau);
  for (const invalide of [-1, 2*n, 0.1, null, "0", NaN, {}, "__proto__"]) {
    assert.equal(trier(depart, invalide, 0), depart);
    assert.equal(trier(depart, 0, invalide), depart);
  }
  explorer(depart, particules, demande.map(() => 0), []);
  assert.equal(solutions.length, 1);
  assert.equal(solutions[0].length, niveau.budget);
  console.log(niveau.nom, JSON.stringify(solutions[0]));
}
assert.equal(niveaux.length, 6);
assert.equal(new Set(niveaux.map(n => n.stock.join())).size, 6);
niveaux.forEach(verifier);
assert.deepEqual(fins, new Set(["jeu","surplus","epuise","gagne"]));
console.log(essais, "actions contrôlées");
