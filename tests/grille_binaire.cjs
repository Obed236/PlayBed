"use strict";
const assert = require("node:assert/strict");
const {grilles, erreur, resoudre, debut, saisir, conseiller} = require("../studio/games/grille-binaire/rules.js");

// Oracle indépendant : énumérer des lignes entières puis vérifier leurs transposées.
function toutes(n) {
  const motifs = new Set();
  for (let i=0; i<2**n; i++) {
    const bits = i.toString(2).padStart(n,"0");
    if (bits.split("1").length !== n/2+1) continue;
    if ([...bits].some((v,j) => v === bits[j+1] && v === bits[j+2])) continue;
    motifs.add(bits);
  }
  const prefixes = new Set();
  for (const motif of motifs) {
    for (let k=1; k<=n; k++) prefixes.add(motif.slice(0,k));
  }
  const resultats = [];
  function chercher(lignes, colonnes) {
    if (lignes.length === n) {
      if (new Set(colonnes).size === n) resultats.push(lignes.join(""));
      return;
    }
    for (const motif of motifs) {
      if (lignes.includes(motif)) continue;
      const suite = colonnes.map((col,i) => col + motif[i]);
      if (suite.every(col => prefixes.has(col))) chercher([...lignes,motif],suite);
    }
  }
  chercher([],Array(n).fill(""));
  return resultats;
}

const listes = {4:toutes(4), 6:toutes(6)};
assert.equal(listes[4].length,72);
assert.equal(listes[6].length,4140);
assert.equal(grilles.length,6);
assert.equal(resoudre(Array(4).fill("....")).length,2);
assert.equal(resoudre(["111.", "....", "....", "...."]).length,0);
assert.match(erreur("00110011........",4).texte,/Lignes/);
assert.match(erreur("00..00..11..11..",4).texte,/Colonnes/);
assert.match(erreur("1...1...1.......",4).texte,/trois/);
assert.match(erreur("001010" + ".".repeat(30),6).texte,/trop/);
const uniques = new Set();
let indices = 0;
for (const grille of grilles) {
  const masque = grille.join("");
  const compatibles = listes[grille.length].filter(s => [...masque].every((v,i) => v === "." || s[i] === v));
  assert.equal(compatibles.length,1);
  assert.deepEqual(resoudre(grille),compatibles);
  const [solution] = compatibles;
  uniques.add(solution);
  let jeu = debut(grille);
  for (const i of [-1,0.5,"1",null,NaN,masque.length]) assert.equal(saisir(jeu,i,"0"),jeu);
  for (let i=0; i<masque.length; i++) {
    const autre = solution[i] === "0" ? "1" : "0";
    if (masque[i] !== ".") {
      assert.equal(saisir(jeu,i,autre),jeu);
      continue;
    }
    for (const v of ["x",null,0,"",false]) assert.equal(saisir(jeu,i,v),jeu);
    const fautif = saisir(jeu,i,autre);
    assert.equal(conseiller(fautif).i,i);
    assert.equal(saisir(fautif,i,".").valeurs,masque);
  }
  while (!jeu.gagne) {
    Object.freeze(jeu);
    const {i,texte} = conseiller(jeu);
    assert.equal(jeu.valeurs[i],".");
    assert(texte.includes("mets "+solution[i]) || texte.includes("seul "+solution[i]));
    jeu = saisir(jeu,i,solution[i]);
    indices++;
  }
  assert.equal(jeu.valeurs,solution);
  assert.equal(conseiller(jeu),null);
  assert.equal(saisir(jeu,masque.indexOf("."),"."),jeu);
  assert.equal(debut(grille).valeurs,masque);
}
assert.equal(uniques.size,6);
console.log("6 solutions uniques, 72 + 4140 grilles complètes contrôlées,",indices,"indices vérifiés.");
