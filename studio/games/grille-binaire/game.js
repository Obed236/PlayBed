"use strict";
const el = id => document.getElementById(id);
const niveau = el("niveau");
const plateau = el("plateau");
const indice = el("indice");
const annuler = el("annuler");
const reset = el("reset");
const suite = el("suite");
let partie, historique, boutons, curseur;

function viser(i) {
  if (partie.gagne) return;
  boutons[curseur].tabIndex = -1;
  curseur = i;
  boutons[i].tabIndex = 0;
  boutons[i].focus();
}

function afficher(aide = null) {
  const {valeurs, n, depart, gagne} = partie;
  const conflit = erreur(valeurs,n);
  const vides = valeurs.split(".").length - 1;
  el("compte").textContent = (valeurs.length - vides) + " / " + valeurs.length;
  boutons.forEach((b,i) => {
    const fixe = depart[i] !== ".";
    const v = valeurs[i];
    const probleme = conflit && conflit.cases.includes(i);
    const cible = aide && aide.i === i;
    b.textContent = v === "." ? "" : v;
    b.className = (fixe ? "fixe " : "") + (v === "." ? "vide" : "v"+v) +
      (probleme ? " erreur" : "") + (cible ? " cible" : "");
    b.disabled = gagne;
    b.tabIndex = !gagne && i === curseur ? 0 : -1;
    b.setAttribute("aria-disabled",String(fixe || gagne));
    b.setAttribute("aria-label", "Ligne " + (Math.floor(i/n)+1) + ", colonne " + (i%n+1) +
      ", " + (v === "." ? "vide" : v) + (fixe ? ", fixe" : "") +
      (probleme ? ", conflit" : "") + (cible ? ", indice" : ""));
  });
  annuler.disabled = gagne || historique.length === 0;
  indice.disabled = gagne;
  suite.disabled = !gagne || niveau.selectedIndex === grilles.length - 1;
  reset.textContent = gagne ? "Rejouer" : "Recommencer";
  let texte = "Cherche deux chiffres identiques côte à côte ou séparés par un trou.";
  if (historique.length) texte = "Il reste " + vides + (vides === 1 ? " case." : " cases.");
  if (conflit) texte = conflit.texte;
  if (aide) texte = aide.texte;
  if (gagne) texte = suite.disabled ? "Dernière grille réussie !" : "Grille réussie !";
  el("etat").textContent = texte;
  if (gagne) (suite.disabled ? reset : suite).focus();
}

function modifier(i,v) {
  const apres = saisir(partie,i,v);
  if (apres === partie) return;
  historique.push({partie,i});
  if (historique.length > 200) historique.shift();
  partie = apres;
  curseur = i;
  afficher();
}

function clavier(e,i) {
  if (partie.gagne || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  const n = partie.n;
  const touche = e.key;
  if (["0","1","Backspace","Delete"].includes(touche)) {
    e.preventDefault();
    modifier(i,touche.length === 1 ? touche : ".");
    return;
  }
  let j = i;
  switch (touche) {
    case "ArrowLeft": if (i%n > 0) j--; break;
    case "ArrowRight": if (i%n < n-1) j++; break;
    case "ArrowUp": if (i >= n) j -= n; break;
    case "ArrowDown": if (i < n*(n-1)) j += n; break;
    default: return;
  }
  e.preventDefault();
  viser(j);
}

function commencer() {
  partie = debut(grilles[niveau.selectedIndex]);
  historique = [];
  curseur = partie.depart.indexOf(".");
  boutons = [];
  plateau.className = partie.n === 4 ? "quatre" : "six";
  plateau.replaceChildren();
  for (let i=0; i<partie.valeurs.length; i++) {
    const b = document.createElement("button");
    b.onclick = () => {
      if (boutons[i] !== b || partie.gagne || partie.depart[i] !== ".") return;
      const v = partie.valeurs[i];
      modifier(i,v === "." ? "0" : v === "0" ? "1" : ".");
    };
    b.onkeydown = e => { if (boutons[i] === b) clavier(e,i); };
    boutons.push(b);
    plateau.append(b);
  }
  afficher();
}

grilles.forEach((g,i) => niveau.add(new Option("Grille " + (i+1) + " · " + g.length + " × " + g.length, i)));
niveau.onchange = commencer;
reset.onclick = () => { commencer(); viser(curseur); };
annuler.onclick = () => {
  if (partie.gagne || !historique.length) return;
  const avant = historique.pop();
  partie = avant.partie;
  curseur = avant.i;
  afficher();
  viser(curseur);
};
indice.onclick = () => {
  const aide = conseiller(partie);
  if (!aide) return;
  afficher(aide);
  viser(aide.i);
};
suite.onclick = () => {
  if (!partie.gagne || niveau.selectedIndex === grilles.length - 1) return;
  niveau.selectedIndex++;
  commencer();
  viser(curseur);
};
commencer();
