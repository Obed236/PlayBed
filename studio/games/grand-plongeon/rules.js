'use strict';
const Bassin=(()=>{
  function debut(duo=false){
    return {duo,joueur:0,manche:1,total:[0,0],temps:0,angle:0,pose:0,penalite:0,note:null,fin:false};
  }
  function avancer(s,pose){
    if(s.temps>=16 || ![0,1,2].includes(pose)) return s;
    const temps=s.temps+1;
    const angle=s.angle+[5,25,45][pose];
    const penalite=s.penalite+(temps>=15 && pose!==0?20:0);
    const t={...s,pose,angle,temps,penalite};
    if(temps===16){
      t.note=Math.max(0,100-2*Math.abs(angle-s.manche*180)-penalite);
      t.total=s.total.slice();
      t.total[s.joueur]+=t.note;
      t.fin=s.manche===3 && (!s.duo || s.joueur===1);
    }
    return t;
  }
  function suivant(s){
    if(s.temps!==16 || s.fin) return s;
    const joueur=s.duo?1-s.joueur:0;
    return {...debut(s.duo),joueur,total:s.total,manche:s.manche+Number(joueur===0)};
  }
  function resultat(s){
    if(!s.fin) return '';
    const [a,b]=s.total;
    if(!s.duo) return a>=240?'Défi réussi !':'Objectif manqué.';
    return a===b?'Égalité !':'Victoire du joueur '+(a>b?1:2)+' !';
  }
  return {debut,avancer,suivant,resultat};
})();
if(typeof module!=='undefined') module.exports=Bassin;
