"use strict";

// Les lignes regroupent les formes, les colonnes regroupent les couleurs.
// Chaque chiffre compte les particules d'une même espèce.
const niveaux = [
  { nom: "Déclic", budget: 2, stock: ["010","011","010"], a: [0,2,0], b: [0,2,0] },
  { nom: "Le coude", budget: 2, stock: ["100","100","111"], a: [1,1,1], b: [0,1,1] },
  { nom: "Ricochet", budget: 3, stock: ["001","111","111"], a: [1,0,1], b: [2,2,1] },
  { nom: "Le peigne", budget: 3, stock: ["1100","0100","1100","1111"], a: [2,1,2,1], b: [0,1,1,1] },
  { nom: "Double fond", budget: 4, stock: ["1112","1020","1000","1111"], a: [1,3,1,2], b: [0,2,1,3] },
  { nom: "La cascade", budget: 5, stock: ["0100","1221","1112","2110"], a: [0,5,3,0], b: [4,2,2,0] }
];

function initialiser(niveau) {
  return {
    stock: niveau.stock.join("").split("").map(Number),
    besoins: [niveau.a.slice(), niveau.b.slice()],
    reste: niveau.budget, statut: "jeu"
  };
}

function indices(etat, filtre) {
  const n = etat.besoins[0].length;
  if (!Number.isInteger(filtre) || filtre < 0 || filtre >= 2*n) return [];
  const ligne = filtre < n;
  const cases = [];
  for (let j = 0; j < n; j++) {
    const i = ligne ? filtre*n + j : j*n + filtre - n;
    if (etat.stock[i]) cases.push(i);
  }
  return cases;
}

function trier(etat, filtre, bac) {
  if (etat.statut !== "jeu" || etat.reste <= 0 || (bac !== 0 && bac !== 1)) return etat;
  const lot = indices(etat, filtre);
  if (!lot.length) return etat;
  const stock = etat.stock.slice();
  const besoins = etat.besoins.map(b => b.slice());
  const n = besoins[0].length;
  for (const i of lot) {
    const categorie = bac === 0 ? Math.floor(i/n) : i%n;
    besoins[bac][categorie] -= stock[i];
    stock[i] = 0;
  }
  const reste = etat.reste - 1;
  let statut = "jeu";
  if (besoins[bac].some(v => v < 0)) statut = "surplus";
  else if (besoins.every(b => b.every(v => v === 0))) statut = "gagne";
  else if (!reste) statut = "epuise";
  return { stock, besoins, reste, statut };
}

if (typeof module !== "undefined") module.exports = { niveaux, initialiser, indices, trier };
