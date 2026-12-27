"use strict";

const grilles = [
  ["0.0.", "1..0", "0..1", ".100"],
  [".1.0", "...0", "..0.", "1..."],
  [".1..1.", "..11.1", ".....1", ".0011.", ".100.1", "101..0"],
  [".0..0.", "0...0.", "..1.1.", "...1.0", ".11.0.", "1.1.1."],
  [".....0", "..0.1.", "011...", "...1..", "1..1..", "...01."],
  ["0.0.0.", "......", "1.....", "..0..0", "0.0...", "....1."]
];

function erreur(valeurs, n) {
  for (const colonne of [false, true]) {
    const vues = new Map();
    for (let k = 0; k < n; k++) {
      const cases = Array.from({length:n}, (_,j) => colonne ? j*n+k : k*n+j);
      const ligne = cases.map(i => valeurs[i]).join("");
      const titre = (colonne ? "Colonne " : "Ligne ") + (k+1);
      const triple = ligne.search(/000|111/);
      if (triple >= 0) return {
        cases: cases.slice(triple, triple+3),
        texte: titre + " : trois " + ligne[triple] + " à la suite."
      };
      for (const v of ["0","1"]) {
        const prises = cases.filter(i => valeurs[i] === v);
        if (prises.length > n/2) return {cases: prises, texte: titre + " : trop de " + v + "."};
      }
      if (ligne.includes(".")) continue;
      if (vues.has(ligne)) {
        const autre = vues.get(ligne);
        return {
          cases: autre.cases.concat(cases),
          texte: (colonne ? "Colonnes " : "Lignes ") + (autre.k+1) + " et " + (k+1) + " identiques."
        };
      }
      vues.set(ligne, {k, cases});
    }
  }
  return null;
}

function remplacer(texte, i, v) {
  return texte.slice(0,i) + v + texte.slice(i+1);
}

// Recherche case par case. Deux solutions suffisent à rejeter une grille ambiguë.
function resoudre(grille) {
  const solutions = [];
  function chercher(valeurs) {
    if (solutions.length === 2 || erreur(valeurs, grille.length)) return;
    const i = valeurs.indexOf(".");
    if (i < 0) solutions.push(valeurs);
    else {
      chercher(remplacer(valeurs,i,"0"));
      chercher(remplacer(valeurs,i,"1"));
    }
  }
  chercher(grille.join(""));
  return solutions;
}

function debut(grille) {
  const solutions = resoudre(grille);
  if (solutions.length !== 1) throw new Error("Grille ambiguë ou impossible");
  const depart = grille.join("");
  return {n:grille.length, depart, valeurs:depart, solution:solutions[0], gagne:false};
}

function saisir(etat, i, v) {
  if (etat.gagne || !Number.isInteger(i) || etat.depart[i] !== "." ||
      ![".","0","1"].includes(v) || etat.valeurs[i] === v) return etat;
  const valeurs = remplacer(etat.valeurs, i, v);
  return {...etat, valeurs, gagne:valeurs === etat.solution};
}

function conseiller(etat) {
  if (etat.gagne) return null;
  const {valeurs, solution, n} = etat;
  const position = i => "L" + (Math.floor(i/n)+1) + " C" + (i%n+1);
  // Corriger une erreur avant d'expliquer un chiffre déduit des autres.
  for (let i=0; i<valeurs.length; i++) {
    if (valeurs[i] !== "." && valeurs[i] !== solution[i]) {
      return {i, texte:position(i) + " : remplace ce chiffre par " + solution[i] + "."};
    }
  }
  for (let i=0; i<valeurs.length; i++) {
    if (valeurs[i] !== ".") continue;
    const oppose = solution[i] === "0" ? "1" : "0";
    const conflit = erreur(remplacer(valeurs,i,oppose),n);
    if (conflit) return {i, texte:position(i) + " : mets " + solution[i] + ". Sinon, " + conflit.texte.toLowerCase()};
  }
  const i = valeurs.indexOf(".");
  return {i, texte:position(i) + " : seul " + solution[i] + " permet de finir."};
}

if (typeof module !== "undefined") module.exports = {grilles, erreur, resoudre, debut, saisir, conseiller};
