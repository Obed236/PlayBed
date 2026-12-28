"use strict";
const el=id=>document.getElementById(id);
const lettre=n=>String.fromCharCode(65+n);
let niveau, dessin, chemin, termine;
motifs.forEach(([nom],i)=>el("dessin").add(new Option((i+1)+" · "+nom,i)));
function afficher(){
  const ici=chemin.at(-1), choix=disponibles(dessin,chemin);
  const compte=chemin.length-1, n=dessin.taille;
  termine=compte===dessin.liens.length&&ici===dessin.arrivee;
  el("compte").textContent=compte+" / "+dessin.liens.length+" traits";
  el("retour").disabled=compte===0;
  el("aide").disabled=termine||!choix.length;
  el("suite").hidden=!termine||niveau===motifs.length-1;
  el("suite").disabled=el("suite").hidden;
  el("trait-position").textContent="Départ : "+lettre(dessin.depart)+". Arrivée : "+lettre(dessin.arrivee)+". Position actuelle : "+lettre(ici)+".";
  el("trait-list").replaceChildren();
  const traceReste=dessin.liens.filter(([a,b])=>!chemin.some((x,i)=>i>0&&((x===a&&chemin[i-1]===b)||(x===b&&chemin[i-1]===a))));
  for(const [a,b] of traceReste){const li=document.createElement("li");li.textContent=lettre(a)+" vers "+lettre(b);el("trait-list").append(li);}
  el("trait-empty").hidden=traceReste.length!==0;
  el("traits").replaceChildren();
  el("points").replaceChildren();
  for(const [a,b] of dessin.liens){
    const l=document.createElementNS("http://www.w3.org/2000/svg","line");
    const coord=v=>36+228*v/(n-1);
    l.setAttribute("x1",coord(a%n));
    l.setAttribute("y1",coord(Math.floor(a/n)));
    l.setAttribute("x2",coord(b%n));
    l.setAttribute("y2",coord(Math.floor(b/n)));
    if(chemin.some((x,i)=>i>0&&((x===a&&chemin[i-1]===b)||(x===b&&chemin[i-1]===a))))l.setAttribute("class","encre");
    el("traits").append(l);
  }
  for(const id of dessin.sommets){
    const bouton=document.createElement("button");
    bouton.textContent=lettre(id);
    bouton.id="point"+id;
    bouton.className="p"+n+"-"+id;
    const but=id===dessin.arrivee;
    if(but)bouton.classList.add("but");
    if(id===ici)bouton.classList.add("ici");
    bouton.disabled=!choix.includes(id);
    if(!bouton.disabled)bouton.classList.add("choix");
    bouton.setAttribute("aria-label",lettre(id)+(but?", arrivée":"")+(id===ici?", position actuelle":""));
    bouton.onclick=()=>{
      const suite=tracer(dessin,chemin,id);
      if(!suite||termine)return;
      chemin=suite;
      afficher();
      const prochain=el("points").querySelector("button:enabled");
      (prochain||el(termine?(el("suite").hidden?"reset":"suite"):"retour")).focus({preventScroll:true});
    };
    el("points").append(bouton);
  }
  el("etat").textContent=termine?"Dessin terminé !":!choix.length?"Impasse. Annule ton dernier trait.":"Depuis "+lettre(ici)+", choisis "+choix.map(lettre).join(" ou ")+".";
}
function debut(){
  niveau=Number(el("dessin").value);
  dessin=plan(niveau);
  chemin=[dessin.depart];
  afficher();
}
el("aide").onclick=()=>{
  if(termine||!disponibles(dessin,chemin).length)return;
  const id=indice(dessin,chemin);
  if(id===null){el("etat").textContent="Aucune sortie possible. Annule un trait.";return;}
  el("point"+id).classList.add("indice");
  el("etat").textContent="Essaie le point "+lettre(id)+".";
};
el("retour").onclick=()=>{
  if(chemin.length<=1)return;
  const avantFocus=document.activeElement;
  chemin.pop();afficher();
  if(avantFocus===el("retour")&&el("retour").disabled){
    (el("points").querySelector("button:enabled")||el("reset")).focus({preventScroll:true});
  }
};
el("suite").onclick=()=>{
  if(!termine||niveau>=motifs.length-1)return;
  el("dessin").value=String(niveau+1);
  debut();
  el("dessin").focus();
};
el("reset").onclick=el("dessin").onchange=debut;
debut();
