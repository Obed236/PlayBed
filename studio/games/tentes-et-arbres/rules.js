"use strict";

const grilles = [
  {nom:"La clairière", arbres:[2,11,13,21], lignes:[1,1,1,0,1], colonnes:[1,1,0,1,1]},
  {nom:"Le ruisseau", arbres:[7,9,16,18,21], lignes:[1,1,1,1,1], colonnes:[1,1,1,1,1]},
  {nom:"La hêtraie", arbres:[2,16,20,25,27,35], lignes:[1,1,1,0,2,1], colonnes:[1,1,1,1,1,1]},
  {nom:"Le refuge", arbres:[7,9,13,17,21,24,29], lignes:[1,2,1,1,1,1], colonnes:[1,1,1,1,1,2]},
  {nom:"Les crêtes", arbres:[1,6,9,19,21,29,31,34], lignes:[2,1,1,1,1,2], colonnes:[1,2,1,1,2,1]},
  {nom:"Le grand col", arbres:[2,10,13,15,17,20,24,28,33], lignes:[1,2,1,2,0,3], colonnes:[2,1,1,2,1,2]}
];

function voisin(a,b,n,diagonale=false) {
  const x = Math.abs(a%n - b%n);
  const y = Math.abs(Math.floor(a/n) - Math.floor(b/n));
  return diagonale ? Math.max(x,y) === 1 : x+y === 1;
}

// Une tente peut côtoyer plusieurs arbres. Chercher une attribution sans partage.
function associer(g,tentes) {
  const pris = new Map();
  function placer(i,vus) {
    for (const a of g.arbres) {
      if (vus.has(a) || !voisin(a,i,g.lignes.length)) continue;
      vus.add(a);
      if (!pris.has(a) || placer(pris.get(a),vus)) {
        pris.set(a,i);
        return true;
      }
    }
    return false;
  }
  return tentes.every(i => placer(i,new Set()));
}

function bilan(g,tentes) {
  const n = g.lignes.length;
  const lignes = Array(n).fill(0), colonnes = Array(n).fill(0);
  let erreur = "";
  for (const i of tentes) {
    if (!Number.isInteger(i) || i<0 || i>=n*n || g.arbres.includes(i)) {
      erreur = "Cette case ne peut pas accueillir de tente.";
      break;
    }
    lignes[Math.floor(i/n)]++;
    colonnes[i%n]++;
  }
  if (!erreur) {
    if (new Set(tentes).size !== tentes.length || tentes.some(i=>tentes.some(j=>voisin(i,j,n,true))))
      erreur = "Deux tentes se touchent. Vérifie aussi les diagonales.";
    else if (lignes.some((v,i)=>v>g.lignes[i]) || colonnes.some((v,i)=>v>g.colonnes[i]))
      erreur = "Une ligne ou une colonne contient trop de tentes.";
    else if (!associer(g,tentes))
      erreur = "Chaque tente doit avoir son propre arbre sur un côté.";
  }
  const gagne = !erreur && tentes.length === g.arbres.length &&
    lignes.every((v,i)=>v===g.lignes[i]) && colonnes.every((v,i)=>v===g.colonnes[i]);
  return {lignes,colonnes,erreur,gagne};
}

// Énumérer les emplacements par ligne, indépendamment des associations possibles.
function resoudre(g) {
  const n = g.lignes.length;
  const solutions = [], tentes = [], reste = [...g.colonnes];
  function chercher(y,x,nb) {
    if (y === n) {
      if (bilan(g,tentes).gagne) solutions.push([...tentes]);
      return;
    }
    if (!nb) return chercher(y+1,0,g.lignes[y+1]);
    for (let c=x; c<=n-nb; c++) {
      const i = y*n+c;
      if (!reste[c] || g.arbres.includes(i) || !g.arbres.some(a=>voisin(i,a,n))) continue;
      if (tentes.some(j=>voisin(i,j,n,true))) continue;
      reste[c]--;
      tentes.push(i);
      chercher(y,c+2,nb-1);
      tentes.pop();
      reste[c]++;
    }
  }
  chercher(0,0,g.lignes[0]);
  return solutions;
}

function conseiller(solution,tentes,herbe) {
  const retrait = tentes.find(i=>!solution.includes(i));
  if (retrait !== undefined) return {i:retrait,texte:"Retire la tente"};
  const i = solution.find(j=>!tentes.includes(j));
  if (i === undefined) return null;
  return {i,texte:herbe.includes(i) ? "Remplace l’herbe par une tente" : "Pose une tente"};
}

if (typeof module !== "undefined") module.exports = {grilles,bilan,associer,resoudre,conseiller};
