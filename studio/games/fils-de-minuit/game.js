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
function initial(){return cartes[niveau].slice();}
function choisir(i){
  if(gagne||i===0)return;
  if(selection===null)selection=i;
  else{
    const suivant=echanger(historique.at(-1),selection,i);
    if(suivant)historique.push(suivant);
    selection=null;
  }
  afficher();
  if(!gagne)zone.querySelectorAll("button")[i].focus();
}
function dessiner(ordre){
  const {liens,touches,total}=conflits(ordre);
  const points=ordre.map((_,i)=>{
    const a=2*Math.PI*i/ordre.length;
    return [150+120*Math.sin(a),150-120*Math.cos(a)];
  });
  const ns="http://www.w3.org/2000/svg";
  const svg=document.createElementNS(ns,"svg");
  svg.setAttribute("viewBox","0 0 300 300");
  svg.setAttribute("aria-hidden","true");
  liens.forEach(([a,b],i)=>{
    const fil=document.createElementNS(ns,"line");
    ["x1","y1","x2","y2"].forEach((cle,k)=>fil.setAttribute(cle,[...points[a],...points[b]][k]));
    if(touches.has(i))fil.setAttribute("class","conflit");
    svg.append(fil);
  });
  zone.replaceChildren(svg);
  ordre.forEach((id,i)=>{
    const b=document.createElement("button");
    b.className="p"+ordre.length+"-"+i;
    b.textContent="AKFJCBIHED"[id];
    b.disabled=i===0 || total===0;
    b.setAttribute("aria-pressed",String(selection===i));
    b.setAttribute("aria-label",b.textContent+", reliée à "+liens.filter(l=>l.includes(i)).map(l=>"AKFJCBIHED"[ordre[l[0]===i?l[1]:l[0]]]).join(", "));
    b.onclick=()=>choisir(i);
    zone.append(b);
  });
  el("etat").textContent="Croisements : "+total+(selection===null?"":" · Choisis la seconde étoile");
  return total===0;
}
debut();
