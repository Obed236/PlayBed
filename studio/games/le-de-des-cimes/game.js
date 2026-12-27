"use strict";
const el=id=>document.getElementById(id);
const zone=el("zone");
let niveau=0, historique=[], selection=null, gagne=false;
function afficher(){
  const courant=historique.at(-1);
  el("compteur").textContent="Coups : "+(historique.length-1);
  el("retour").disabled=historique.length===1;
  gagne=dessiner(courant);
  const suivant=gagne && niveau<5;
  el("suite").hidden=!suivant;
  el("suite").disabled=!suivant;
  el("reset").textContent=gagne?"Rejouer":"Recommencer";
  if(gagne)el(suivant?"suite":"reset").focus();
  if(gagne)el("etat").textContent=niveau===5?"Dernier niveau réussi !":"Niveau réussi !";
}
function debut(){
  niveau=Number(el("niveau").value);
  historique=[initial()];
  selection=null;
  afficher();
}
for(let i=0;i<6;i++)el("niveau").add(new Option(i+1,i));
el("niveau").onchange=el("reset").onclick=debut;
el("suite").onclick=()=>{
  if(!gagne || niveau>=5)return;
  el("niveau").value=String(niveau+1);
  debut();
  el("niveau").focus();
};
el("retour").onclick=()=>{if(historique.length>1)historique.pop();selection=null;afficher();};
const directions={N:["↑","Nord"],O:["←","Ouest"],S:["↓","Sud"],E:["→","Est"]};
function initial(){return depart();}
function orientation(p){
  return "Dessus "+p.faces[0]+" · Nord "+p.faces[1]+" · Est "+p.faces[2];
}
function jouer(d){
  if(gagne)return;
  const p=historique.at(-1);
  const q=avancer(sommets[niveau],p,d);
  if(!q){
    el("etat").textContent=orientation(p)+"\nPassage fermé. Face prévue : "+rouler(p.faces,d)[0]+".";
    return;
  }
  historique.push(q);
  afficher();
}
function dessiner(p){
  zone.replaceChildren();
  const carte=sommets[niveau];
  carte.forEach((ligne,y)=>{
    const rang=document.createElement("div");
    rang.className="ligne";
    [...ligne].forEach((v,x)=>{
      const cellule=document.createElement("span");
      const ici=p.x===x&&p.y===y;
      cellule.className=ici?"de":v==="#"?"vide":v==="F"?"fin":+v?"porte":"";
      cellule.textContent=ici?p.faces[0]:v==="."||v==="#"?"":v;
      if(ici)cellule.setAttribute("aria-label","Dé, face "+p.faces[0]);
      rang.append(cellule);
    });
    zone.append(rang);
  });
  el("etat").textContent=orientation(p);
  const fin=carte[p.y][p.x]==="F";
  for(const bouton of el("touches").children)bouton.disabled=fin;
  return fin;
}
for(const [d,[fleche,nom]] of Object.entries(directions)){
  const b=document.createElement("button");
  b.textContent=fleche;
  b.setAttribute("aria-label",nom);
  b.onclick=()=>jouer(d);
  el("touches").append(b);
}
document.addEventListener("keydown",e=>{
  if(e.target.tagName==="SELECT"||e.altKey||e.ctrlKey||e.metaKey)return;
  const d={ArrowLeft:"O",ArrowRight:"E",ArrowDown:"S",ArrowUp:"N"}[e.key];
  if(d){e.preventDefault();jouer(d);}
});
debut();
