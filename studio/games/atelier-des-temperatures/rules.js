"use strict";

const cartes = [
  { nom: "Étincelle", largeur: 2, budget: 1, bornes: [0,3],
    depart: [0,0, 0,0], cible: [2,1, 1,0] },
  { nom: "Contrepoint", largeur: 3, budget: 2, bornes: [0,2,4],
    depart: [0,2,0, 0,0,0], cible: [3,1,-2, 1,0,-1] },
  { nom: "Dégel", largeur: 3, budget: 3, bornes: [1,3,5],
    depart: [0,-2,0, 0,-2,0, 0,-2,0], cible: [-1,0,1, -1,0,1, -1,-2,1] },
  { nom: "Couronne", largeur: 3, budget: 4, bornes: [0,4,8],
    depart: [3,0,3, 0,0,0, 3,0,3], cible: [3,0,1, 0,0,2, 1,2,3] },
  { nom: "Front froid", largeur: 3, budget: 5, bornes: [2,3,5,6],
    depart: [3,2,1, 1,0,-1, -1,-2,-3], cible: [1,2,2, 1,0,-1, 1,0,-2] },
  { nom: "Équinoxe", largeur: 3, budget: 6, bornes: [0,2,4,7],
    depart: [2,-1,2, -1,-3,-1, 2,-1,2], cible: [-1,0,3, -1,1,1, -1,0,-1] }
];

function debut(carte) {
  return { valeurs: carte.depart.slice(), reste: carte.budget, gagne: false };
}

function jouer(carte, etat, caseId, impulsion) {
  if (etat.gagne || etat.reste <= 0 || !carte.bornes.includes(caseId)
      || ![4, -4].includes(impulsion)) return etat;
  const avant = etat.valeurs.slice();
  avant[caseId] += impulsion;
  const valeurs = avant.slice();
  // Chaque arête est traitée une fois sur la même grille avant diffusion.
  function transferer(a, b) {
    const ecart = avant[a] - avant[b];
    if (Math.abs(ecart) < 3) return;
    valeurs[a] -= Math.sign(ecart);
    valeurs[b] += Math.sign(ecart);
  }
  for (let i = 0; i < avant.length; i++) {
    if ((i + 1) % carte.largeur) transferer(i, i + 1);
    if (i + carte.largeur < avant.length) transferer(i, i + carte.largeur);
  }
  return { valeurs, reste: etat.reste - 1, gagne: valeurs.every((v,i) => v === carte.cible[i]) };
}

if (typeof module !== "undefined") module.exports = { cartes, debut, jouer };
