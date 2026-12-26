'use strict';
const Mine = (() => {
  function depart() {
    return {sac:[6,4,3],total:0,butin:0,manche:1,fissure:false,etai:true,fin:'',trace:[],message:'Le puits est ouvert.'};
  }
  function remonter(s,chute=false) {
    if(s.fin || !s.trace.length) return s;
    const total=s.total+(chute?0:s.butin);
    const fin=total>=30?'Victoire !':s.manche===3?'Expéditions terminées.':'';
    const message=chute?'Éboulement, chargement perdu.':'Remontée de '+s.butin+' points.';
    return {...depart(),total,manche:s.manche+Number(!fin),etai:s.etai,fin,message};
  }
  function soutenir(s) {
    if(s.fin || !s.etai || !s.fissure) return s;
    return {...s,etai:false,fissure:false,message:'Galerie consolidée. L’étai est utilisé.'};
  }
  function extraire(s,tirage) {
    const [bleu,or,pierre]=s.sac;
    if(s.fin || !Number.isInteger(tirage) || tirage<0 || tirage>=bleu+or+pierre) return s;
    const i=tirage<bleu?0:tirage<bleu+or?1:2;
    if(i===2 && s.fissure) return remonter(s,true);
    const sac=s.sac.map((v,k)=>v-Number(i===k));
    const message=['Azur, +2 points.','Or, +4 points.','Fissure ! La prochaine roche provoquera un éboulement.'][i];
    const suite={...s,sac,message,fissure:s.fissure || i===2,butin:s.butin+[2,4,0][i],trace:[...s.trace,i]};
    return sac[0]+sac[1]===0?remonter(suite):suite;
  }
  return {depart,remonter,extraire,soutenir};
})();
if(typeof module!=='undefined') module.exports=Mine;
