"use strict";
const assert = require("node:assert/strict");
const { cartes, debut, jouer } = require("../studio/games/atelier-des-temperatures/rules.js");

// Oracle indépendant par cellule : somme des contributions de ses voisins.
function oracle(grille, largeur, indice, force) {
  const pulse = grille.map((x,i) => i === indice ? x + force : x);
  return pulse.map((v,i) => {
    let valeur = v;
    for (let j = 0; j < pulse.length; j++) {
      const dx = Math.abs(i % largeur - j % largeur);
      const dy = Math.abs(Math.floor(i / largeur) - Math.floor(j / largeur));
      if (dx + dy !== 1) continue;
      if (pulse[j] >= v + 3) valeur++;
      if (pulse[j] <= v - 3) valeur--;
    }
    return valeur;
  });
}

assert.equal(cartes.length, 6);
assert.equal(new Set(cartes.map(c => c.depart.join())).size, 6);
for (const carte of cartes) {
  const solutions = [];
  let essais = 0;
  const initial = debut(carte);
  assert.notDeepEqual(initial.valeurs, carte.cible);
  assert.equal(jouer(carte, initial, -1, 4), initial);
  assert.equal(jouer(carte, initial, carte.bornes[0], 0), initial);
  function verifier(etat, chemin) {
    Object.freeze(etat.valeurs);
    Object.freeze(etat);
    if (etat.gagne || !etat.reste) {
      assert.equal(jouer(carte, etat, carte.bornes[0], 4), etat);
      if (etat.gagne) solutions.push(chemin);
      return;
    }
    for (const i of carte.bornes) {
      for (const force of [-4, 4]) {
        const attendu = oracle(etat.valeurs, carte.largeur, i, force);
        const nouveau = jouer(carte, etat, i, force);
        assert.deepEqual(nouveau.valeurs, attendu);
        assert.equal(nouveau.reste, etat.reste - 1);
        assert.equal(nouveau.gagne, attendu.every((v,k) => v === carte.cible[k]));
        essais++;
        verifier(nouveau, chemin.concat(Math.sign(force) * (i+1)));
      }
    }
  }
  verifier(initial, []);
  assert.equal(solutions.length, 1);
  assert.equal(solutions[0].length, carte.budget);
  console.log(carte.nom, essais, solutions[0]);
}
