"use strict";
const el = id => document.getElementById(id);
let partie, choix, fini;
const pieces = Array.from({length:9},(_,i)=>{
  const bouton=document.createElement("button");
  bouton.onclick=()=>clic(i+1);
  el("pieces").append(bouton);
  return bouton;
});
function afficher() {
  const g=partie.plateau(1), d=partie.plateau(2);
  el("g").textContent="G · "+(g.join(" ")||"vide");
  el("d").textContent="D · "+(d.join(" ")||"vide");
  pieces.forEach((b,i)=>{
    const place=g.includes(i+1)?"G":d.includes(i+1)?"D":"";
    b.textContent=(i+1)+(choix?"":place);
    b.classList.toggle("place",!!place&&!choix);
    b.setAttribute("aria-label","Pièce "+(i+1)+(choix?"":place==="G"?", gauche":place==="D"?", droite":", table"));
    b.disabled=fini;
  });
  el("restant").textContent="Pesées restantes : "+partie.reste;
  el("peser").disabled=fini||choix||!partie.possible();
  el("peser").hidden=choix;
  el("choisir").hidden=fini||!partie.reste;
  el("choisir").textContent=choix?"Retour aux pesées":"Donner ma réponse";
  el("aide").hidden=choix;
  if(!fini) el("etat").textContent=choix?"Sélectionne la pièce la plus lourde.":partie.possible()?"Les plateaux sont prêts.":"Place autant de pièces de chaque côté.";
}
function clic(n){
  if(fini) return;
  if(choix){
    const reponse=partie.accuser(n);
    fini=true;
    pieces[reponse-1].classList.add("solution");
    el("etat").textContent=(n===reponse?"Bravo ! ":"Raté. ")+"La pièce "+reponse+" était la plus lourde.";
  }else partie.placer(n);
  afficher();
  if(fini) el("nouveau").focus();
}
el("choisir").onclick=()=>{if(fini||!partie.reste) return;choix=!choix;afficher();pieces[0].focus();};
el("peser").onclick=()=>{
  if(fini||choix) return;
  const r=partie.peser();
  if(!r) return;
  const ligne=document.createElement("li");
  ligne.textContent=r.gauche.join(", ")+" contre "+r.droite.join(", ")+" : "+["équilibre","plateau gauche plus lourd","plateau droit plus lourd"][r.cote];
  el("journal").append(ligne);
  choix=!partie.reste;
  afficher();
  el("etat").textContent=ligne.textContent+". "+el("etat").textContent;
  pieces[0].focus();
};
function debut(){
  partie=enquete(1+Math.floor(Math.random()*9));
  choix=fini=false;
  el("journal").replaceChildren();
  pieces.forEach(b=>b.classList.remove("solution"));
  afficher();
}
el("nouveau").onclick=()=>{debut();pieces[0].focus();};
debut();
