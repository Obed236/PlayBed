"use strict";
const el=id=>document.getElementById(id);
const signe=x=>x>0?"+"+x:String(x);
let partie, noms, inverse, fileInitiale, retourFocus, premier=0, generation=0;
const commandes=()=>[el("g"),el("d"),el("inverse")];
const focusJeu=node=>!node||node===document.body||commandes().includes(node);
function automatique(){
  return el("mode").value==="solo" && partie.tour===1;
}
function afficher(message=""){
  const {file,scores,jetons,tour}=partie;
  const fin=!file.length;
  el("scores").replaceChildren();
  noms.forEach((nom,i)=>{
    const carte=document.createElement("div");
    const total=document.createElement("strong");
    total.textContent=scores[i]+" pts";
    carte.textContent=nom;
    carte.append(total,jetons[i]?"Inversion prête":"Inversion jouée");
    if(!fin&&tour===i)carte.className="actif";
    el("scores").append(carte);
  });
  el("file").replaceChildren();
  for(let i=0;i<12;i++){
    const disque=document.createElement("span");
    if(i>=file.length)disque.className="vide";
    else{
      disque.textContent=signe(file[i]);
      if(file[i]<0)disque.classList.add("moins");
      if(i===0||i===file.length-1)disque.classList.add("bout");
    }
    el("file").append(disque);
  }
  el("actions").hidden=fin;
  el("reset").disabled=!fin;
  if(fin){
    for(const bouton of commandes())bouton.disabled=true;
    el("etat").textContent=message+(scores[0]===scores[1]?"Égalité !":noms[Number(scores[1]>scores[0])]+" gagne !");
    return;
  }
  el("inverse").disabled=!jetons[tour]||automatique();
  el("inverse").setAttribute("aria-pressed",String(inverse));
  el("inverse").textContent=inverse?"Annuler l’inversion":jetons[tour]?"Inverser le signe":"Inversion jouée";
  el("g").disabled=el("d").disabled=automatique();
  el("g").textContent="Gauche "+signe(file[0]*(inverse?-1:1));
  el("d").textContent="Droite "+signe(file.at(-1)*(inverse?-1:1));
  el("etat").textContent=message+(automatique()?"Le robot réfléchit.":"Au tour de "+noms[tour]+".");
}
function prendre(cote,changer){
  const robot=automatique();
  const avantFocus=document.activeElement;
  const precedent=partie;
  const suivant=jouer(partie,cote,changer);
  if(!suivant)return;
  partie=suivant;
  inverse=false;
  const i=precedent.tour;
  const texte=noms[i]+" prend "+signe(partie.scores[i]-precedent.scores[i])+
    (cote==="g"?" à gauche":" à droite")+(changer?" (inversion)":"")+". ";
  const ligne=document.createElement("li");
  ligne.textContent=texte;
  el("journal").append(ligne);
  afficher(texte);
  if(robot){
    // Laisser le joueur qui parcourt le mode ou les règles tranquille.
    if(focusJeu(document.activeElement)){
      const cible=!partie.file.length?el("reset"):
        retourFocus&&!retourFocus.disabled?retourFocus:el("g");
      cible.focus({preventScroll:true});
    }
    retourFocus=null;
  }else if(!partie.file.length){
    el("reset").focus({preventScroll:true});
  }else if(automatique()){
    retourFocus=el(cote);
  }else if(commandes().includes(avantFocus)&&avantFocus.disabled){
    el("g").focus({preventScroll:true});
  }
  programmer();
}
function programmer(){
  if(!partie.file.length||!automatique())return;
  const version=generation;
  const avant=partie;
  setTimeout(()=>{
    if(version!==generation||avant!==partie||!automatique())return;
    const choix=meilleur(partie);
    prendre(choix.cote,choix.inverser);
  },450);
}
function humain(){return partie.file.length&&!automatique();}
for(const cote of ["g","d"])el(cote).onclick=()=>{if(humain())prendre(cote,inverse);};
el("inverse").onclick=()=>{
  if(!humain()||!partie.jetons[partie.tour])return;
  inverse=!inverse;
  afficher();
};
function debut(revanche){
  generation++;
  premier=revanche?1-premier:0;
  partie=depart();
  if(revanche)partie.file=fileInitiale.slice();
  else fileInitiale=partie.file.slice();
  partie.tour=premier;
  retourFocus=null;
  inverse=false;
  noms=el("mode").value==="duo"?["Joueur 1","Joueur 2"]:["Joueur 1","Robot"];
  el("journal").replaceChildren();
  afficher();
  programmer();
}
el("reset").onclick=()=>{
  if(partie.file.length)return;
  debut(true);
  (automatique()?el("nouveau"):el("g")).focus({preventScroll:true});
};
el("nouveau").onclick=()=>debut(false);
el("mode").onchange=()=>debut(false);
debut(false);
