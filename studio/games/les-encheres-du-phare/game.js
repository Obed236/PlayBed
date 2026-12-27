"use strict";
const el=id=>document.getElementById(id);
const types=["Lentille","Huile","Mèche"];
let partie, duo, premier, robot, noms, actif, phase;
function dessiner(){
  const t=partie.tour, lots=partie.lots[t];
  el("tour").textContent=lots?"Tour "+(t+1)+" / 9":"Vente terminée";
  el("lot").textContent=lots?"Départ : "+types[t%3]:"Bilan";
  el("suite").textContent=lots?"Priorité : "+noms[partie.priorite]:"";
  el("piste").replaceChildren();
  if(lots) for(let i=0;i<3;i++){
    const lot=lots[(t+i)%3];
    const caseLot=document.createElement("div");
    caseLot.textContent=i+" / "+types[lot.type]+"\n"+lot.points+" pts";
    el("piste").append(caseLot);
  }
  el("joueurs").replaceChildren();
  partie.joueurs.forEach((j,i)=>{
    const carte=document.createElement("div");
    carte.textContent=noms[i]+" · "+j.score+" pts\n"+j.solde+" pièces\n"+types.map((s,k)=>s+" : "+j.stock[k]).join("\n");
    el("joueurs").append(carte);
  });
}
function proposer(message=""){
  phase="mise";
  el("offre").hidden=false;
  el("passer").hidden=true;
  el("passer").disabled=true;
  el("mise").disabled=false;
  el("valider").disabled=false;
  el("mise").replaceChildren();
  for(let i=0;i<=partie.joueurs[actif].solde;i++) el("mise").add(new Option(i,i));
  el("etat").textContent=message+(duo?noms[actif]+", à toi de miser.":"Le gardien a fait son offre.");
}
function rideau(message){
  phase="passage";
  el("mise").replaceChildren();
  el("mise").disabled=true;
  el("valider").disabled=true;
  el("offre").hidden=true;
  el("etat").textContent=message+" Passe l’appareil à "+noms[actif]+".";
  el("passer").hidden=false;
  el("passer").disabled=false;
  el("passer").focus();
}
el("passer").onclick=()=>{if(phase!=="passage")return;proposer();el("mise").focus();};
el("valider").onclick=()=>{
  if(phase!=="mise"||partie.tour===9)return;
  const mise=Number(el("mise").value);
  if(el("mise").value===""||!Number.isInteger(mise)||mise<0||mise>partie.joueurs[actif].solde)return;
  if(duo && actif===0){
    premier=mise;
    actif=1;
    rideau("Offre enregistrée.");
    return;
  }
  const a=duo?premier:mise, b=duo?mise:robot;
  const r=partie.jouer(a,b);
  if(!r) return;
  const ligne=document.createElement("li");
  const lot=r.lot;
  ligne.textContent=a+" + "+b+" = "+(a+b)+", case "+((a+b)%3)+" : "+types[lot.type]+" pour "+noms[r.gagnant]+(r.bonus?" (+5 pour le trio)":"")+".";
  el("journal").append(ligne);
  dessiner();
  actif=0;
  if(partie.tour===9){
    const [x,y]=partie.joueurs;
    el("etat").textContent=ligne.textContent+" "+(x.score===y.score?"Égalité !":noms[Number(y.score>x.score)]+" remporte la vente !");
    phase="fini";
    el("mise").replaceChildren();
    el("mise").disabled=true;
    el("valider").disabled=true;
    el("passer").hidden=true;
    el("passer").disabled=true;
    el("offre").hidden=true;
    el("solo").focus();
  }else if(duo) rideau(ligne.textContent);
  else{
    robot=partie.robot();
    proposer(ligne.textContent+" ");
    el("mise").focus();
  }
};
function debut(local){
  partie=vente();
  duo=local;
  actif=0;
  noms=duo?["Joueur 1","Joueur 2"]:["Moi","Gardien"];
  if(!duo) robot=partie.robot();
  el("journal").replaceChildren();
  dessiner();
  proposer();
}
el("solo").onclick=()=>debut(false);
el("duo").onclick=()=>debut(true);
debut(false);
