"use strict";
const el = id => document.getElementById(id);
const niveau = el("niveau");
const grille = el("grille");
const chaud = el("chaud");
const froid = el("froid");
const suite = el("suite");
const reset = el("reset");
let carte, etat, force;

function terminer() {
  return etat.gagne || etat.reste === 0;
}

function choisir(valeur) {
  if (terminer()) return;
  force = valeur;
  chaud.setAttribute("aria-pressed", String(force > 0));
  froid.setAttribute("aria-pressed", String(force < 0));
}

function afficher() {
  const fini = terminer();
  const dernier = carte === cartes.at(-1);
  chaud.disabled = froid.disabled = fini;
  suite.disabled = !etat.gagne || dernier;
  reset.textContent = etat.gagne ? "Rejouer" : "Recommencer";
  el("budget").textContent = etat.reste + (etat.reste > 1 ? " impulsions" : " impulsion");
  let exactes = 0;
  etat.valeurs.forEach((v, i) => {
    const caseJeu = grille.children[i];
    const cible = carte.cible[i];
    const ok = v === cible;
    if (ok) exactes++;
    const ligne = Math.floor(i / carte.largeur) + 1;
    const colonne = i % carte.largeur + 1;
    const info = "Ligne " + ligne + ", colonne " + colonne + ", valeur " + v + ", cible " + cible;
    caseJeu.setAttribute("aria-label", info + (ok ? ", atteinte" : ""));
    caseJeu.className = "case " + (v > 0 ? "positive" : v < 0 ? "negative" : "neutre");
    caseJeu.children[0].textContent = String(v);
    caseJeu.children[1].textContent = (ok ? "= " : "But ") + cible;
    if (carte.bornes.includes(i)) caseJeu.disabled = fini;
  });
  let message = exactes + " / " + carte.cible.length + " cases exactes";
  if (etat.gagne) message = dernier ? "Dernière plaque équilibrée !" : "Plaque équilibrée !";
  else if (fini) message = "Impulsions épuisées. Réessaie !";
  el("etat").textContent = message;
  if (fini) (suite.disabled ? reset : suite).focus();
}

function commencer() {
  carte = cartes[niveau.selectedIndex];
  etat = debut(carte);
  choisir(4);
  grille.className = carte.largeur === 2 ? "deux" : "trois";
  grille.replaceChildren();
  carte.depart.forEach((_, i) => {
    const actif = carte.bornes.includes(i);
    const bloc = document.createElement(actif ? "button" : "div");
    bloc.append(document.createElement("strong"), document.createElement("span"));
    if (actif) {
      bloc.onclick = () => {
        if (terminer() || grille.children[i] !== bloc) return;
        etat = jouer(carte, etat, i, force);
        afficher();
      };
    } else bloc.setAttribute("role", "img");
    grille.append(bloc);
  });
  afficher();
}

cartes.forEach((c,i) => niveau.add(new Option((i+1) + " · " + c.nom, i)));
niveau.onchange = commencer;
chaud.onclick = () => choisir(4);
froid.onclick = () => choisir(-4);
reset.onclick = () => { commencer(); chaud.focus(); };
suite.onclick = () => {
  if (!etat.gagne || carte === cartes.at(-1)) return;
  niveau.selectedIndex++;
  commencer();
  chaud.focus();
};
commencer();
