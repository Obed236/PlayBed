"use strict";
const el = id => document.getElementById(id);
const niveau = el("niveau"), plateau = el("plateau");
const indice = el("indice"), annuler = el("annuler"), reset = el("reset"), suite = el("suite");
let g,n,solution,cases,boutons,curseur,historique,lignes,colonnes,gagne;

function viser(i) {
  if (gagne) return;
  boutons[curseur].tabIndex = -1;
  curseur = i;
  boutons[i].tabIndex = 0;
  boutons[i].focus();
}

function positions(type) {
  return cases.flatMap((v,i)=>v===type ? [i] : []);
}

function coord(i) {
  return "ligne " + (Math.floor(i/n)+1) + ", colonne " + (i%n+1);
}

function afficher(aide=null) {
  const tentes = positions("tente");
  const b = bilan(g,tentes);
  gagne = b.gagne;
  el("compte").textContent = tentes.length + " / " + g.arbres.length;
  for (const [elements,totaux,quotas] of [[lignes,b.lignes,g.lignes],[colonnes,b.colonnes,g.colonnes]]) {
    elements.forEach((s,i)=>{
      s.className = totaux[i]===quotas[i] ? "ok" : totaux[i]>quotas[i] ? "trop" : "";
    });
  }
  boutons.forEach((btn,i)=>{
    const cible = aide && i===aide.i;
    btn.className = cases[i]+(cible?" cible":"");
    btn.disabled = gagne;
    btn.tabIndex = !gagne && i===curseur ? 0 : -1;
    btn.setAttribute("aria-disabled",String(gagne || cases[i]==="arbre"));
    const y = Math.floor(i/n), x = i%n;
    btn.setAttribute("aria-label",coord(i)+", "+cases[i]+", ligne "+b.lignes[y]+" sur "+g.lignes[y]+
      ", colonne "+b.colonnes[x]+" sur "+g.colonnes[x]+(cible?", indice":""));
  });
  annuler.disabled = gagne || !historique.length;
  indice.disabled = gagne;
  suite.disabled = !gagne || niveau.selectedIndex===grilles.length-1;
  reset.textContent = gagne ? "Rejouer" : "Recommencer";
  let texte = b.erreur || "Les nombres barrés indiquent les quotas atteints.";
  if (aide) texte = aide.texte+" en "+coord(aide.i)+".";
  if (gagne) texte = suite.disabled ? "Dernier campement réussi !" : "Campement réussi !";
  el("etat").textContent = texte;
  if (gagne) (suite.disabled ? reset : suite).focus();
}

function jouer(i,v) {
  if (gagne || cases[i]==="arbre" || cases[i]===v) return;
  historique.push({i,v:cases[i]});
  cases[i]=v;
  curseur=i;
  afficher();
}

function clavier(e,i) {
  if (gagne || e.altKey || e.ctrlKey || e.metaKey) return;
  const k = e.key.toLowerCase();
  if (["t","h","delete","backspace"].includes(k)) {
    e.preventDefault();
    jouer(i,k==="t"?"tente":k==="h"?"herbe":"vide");
    return;
  }
  let j=i;
  switch (k) {
    case "arrowleft": if (i%n>0) j--; break;
    case "arrowright": if (i%n<n-1) j++; break;
    case "arrowup": if (i>=n) j-=n; break;
    case "arrowdown": if (i+n<n*n) j+=n; break;
    default: return;
  }
  e.preventDefault();
  viser(j);
}

function etiquette(v) {
  const s=document.createElement("span");
  s.textContent=String(v);
  plateau.append(s);
  return s;
}

function commencer() {
  g=grilles[niveau.selectedIndex];
  n=g.lignes.length;
  solution=resoudre(g)[0];
  cases=Array(n*n).fill("vide");
  for (const a of g.arbres) cases[a]="arbre";
  curseur=cases.indexOf("vide");
  historique=[];
  boutons=[];
  lignes=[];
  plateau.replaceChildren();
  plateau.className=n===5?"cinq":"six";
  etiquette("");
  colonnes=g.colonnes.map(etiquette);
  for (let i=0;i<n*n;i++) {
    if (i%n===0) lignes.push(etiquette(g.lignes[i/n]));
    const b=document.createElement("button");
    b.onclick=()=>{
      if (boutons[i]===b) jouer(i,cases[i]==="vide"?"tente":cases[i]==="tente"?"herbe":"vide");
    };
    b.onkeydown=e=>{ if (boutons[i]===b) clavier(e,i); };
    boutons.push(b);
    plateau.append(b);
  }
  afficher();
}

grilles.forEach((grille,i)=>niveau.add(new Option((i+1)+" · "+grille.nom,i)));
niveau.onchange=commencer;
reset.onclick=()=>{ commencer(); viser(curseur); };
annuler.onclick=()=>{
  if (gagne || !historique.length) return;
  const {i,v}=historique.pop();
  cases[i]=v;
  afficher();
  viser(i);
};
indice.onclick=()=>{
  if (gagne) return;
  const aide=conseiller(solution,positions("tente"),positions("herbe"));
  afficher(aide);
  viser(aide.i);
};
suite.onclick=()=>{
  if (suite.disabled) return;
  niveau.selectedIndex++;
  commencer();
  viser(curseur);
};
commencer();
