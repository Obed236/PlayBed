"use strict";
const el = id => document.getElementById(id);
const niveau = el("niveau");
const tamis = el("tamis");
const bacs = [el("a"), el("b")];
const reset = el("reset");
const suite = el("suite");
const formes = ["Rond", "Carré", "Triangle", "Losange"];
const couleurs = ["Or", "Bleu", "Rose", "Vert"];
let etat, n, choix, filtres, cases;

function nom(f) {
  return f < n ? formes[f] : couleurs[f-n];
}

function creerFiltre(f) {
  const bouton = document.createElement("button");
  bouton.id = "filtre" + f;
  bouton.textContent = f < n ? ["Rond","Carré","Tri.","Los."][f] : couleurs[f-n];
  bouton.setAttribute("aria-label", (f < n ? "Ligne " : "Colonne ") + nom(f));
  bouton.onclick = () => {
    if (filtres[f] !== bouton || etat.statut !== "jeu" || !indices(etat,f).length) return;
    choix = choix === f ? null : f;
    afficher();
  };
  filtres[f] = bouton;
  tamis.append(bouton);
}

function afficherBac(bac, actif) {
  const bouton = bacs[bac];
  const noms = bac === 0 ? formes : couleurs;
  const titre = bac === 0 ? "A · Formes" : "B · Couleurs";
  const entete = document.createElement("strong");
  entete.textContent = titre;
  bouton.replaceChildren(entete);
  const compteurs = etat.besoins[bac].map((v,i) => {
    const bloc = document.createElement("span");
    const chiffre = document.createElement("b");
    chiffre.textContent = String(v);
    bloc.textContent = noms[i];
    bloc.append(chiffre);
    bloc.className = v < 0 ? "trop" : v === 0 ? "plein" : "";
    bouton.append(bloc);
    return noms[i] + " " + v;
  });
  bouton.setAttribute("aria-label", titre + ", besoins restants : " + compteurs.join(", "));
  bouton.disabled = !actif;
}

function afficher() {
  const fini = etat.statut !== "jeu";
  const lot = indices(etat,choix);
  el("budget").textContent = etat.reste + (etat.reste > 1 ? " passages" : " passage");
  filtres.forEach((bouton,f) => {
    bouton.disabled = fini || !indices(etat,f).length;
    bouton.setAttribute("aria-pressed", String(f === choix));
  });
  cases.forEach((bloc,i) => {
    const ligne = Math.floor(i/n);
    const colonne = i%n;
    const q = etat.stock[i];
    bloc.className = "case teinte" + colonne + (lot.includes(i) ? " lot" : "");
    bloc.setAttribute("aria-label", formes[ligne] + ", " + couleurs[colonne] + ", quantité " + q);
    bloc.replaceChildren();
    for (let k=0; k<q; k++) {
      const grain = document.createElement("i");
      grain.className = "forme" + ligne;
      bloc.append(grain);
    }
  });
  afficherBac(0, !fini && lot.length > 0);
  afficherBac(1, !fini && lot.length > 0);
  suite.disabled = etat.statut !== "gagne" || niveau.selectedIndex === niveaux.length - 1;
  reset.textContent = etat.statut === "gagne" ? "Rejouer" : "Recommencer";
  let texte = "Choisis une forme ou une couleur.";
  if (lot.length) {
    const q = lot.reduce((s,i) => s + etat.stock[i], 0);
    texte = nom(choix) + " · " + q + (q > 1 ? " pièces. " : " pièce. ") + "Bac A ou B ?";
  }
  if (etat.statut === "surplus") texte = "Bac dépassé. Le nombre négatif indique le surplus.";
  if (etat.statut === "epuise") texte = "Plus de passage. Essaie un autre ordre.";
  if (etat.statut === "gagne") texte = suite.disabled ? "Dernier tri réussi !" : "Tri parfait !";
  el("etat").textContent = texte;
  if (fini) (suite.disabled ? reset : suite).focus();
}

function commencer() {
  etat = initialiser(niveaux[niveau.selectedIndex]);
  n = etat.besoins[0].length;
  choix = null;
  cases = [];
  filtres = [];
  tamis.className = n === 3 ? "petit" : "grand";
  tamis.replaceChildren(document.createElement("span"));
  for (let j=0; j<n; j++) creerFiltre(n+j);
  for (let i=0; i<n; i++) {
    creerFiltre(i);
    for (let j=0; j<n; j++) {
      const bloc = document.createElement("div");
      bloc.setAttribute("role","img");
      tamis.append(bloc);
      cases.push(bloc);
    }
  }
  afficher();
}

function premierFiltre() {
  filtres.find(bouton => !bouton.disabled).focus();
}

bacs.forEach((bouton,bac) => {
  bouton.onclick = () => {
    const suivant = trier(etat,choix,bac);
    if (suivant === etat) return;
    etat = suivant;
    choix = null;
    afficher();
    if (etat.statut === "jeu") premierFiltre();
  };
});
niveaux.forEach((carte,i) => niveau.add(new Option((i+1) + " · " + carte.nom, i)));
niveau.onchange = commencer;
reset.onclick = () => { commencer(); premierFiltre(); };
suite.onclick = () => {
  if (etat.statut !== "gagne" || niveau.selectedIndex >= niveaux.length-1) return;
  niveau.selectedIndex++;
  commencer();
  premierFiltre();
};
commencer();
