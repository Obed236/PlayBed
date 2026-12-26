'use strict';
const Mine = (() => {
  const INITIAL=[6,4,3],POINTS=[2,4,0],TARGET=30,MAX_DESCENTS=3;
  function depart() {
    return {sac:[...INITIAL],total:0,butin:0,manche:1,fissure:false,etai:true,fin:'',trace:[],last:null,message:'Le puits est ouvert.'};
  }
  function remonter(s,chute=false) {
    if(s.fin || !s.trace.length) return s;
    const earned=chute?0:s.butin,total=s.total+earned;
    const fin=total>=TARGET?'Victoire !':s.manche===MAX_DESCENTS?'Défaite : trois descentes terminées.':'';
    const message=chute?'Éboulement : '+s.butin+' points non remontés sont perdus.':'Remontée de '+s.butin+' points.';
    const last={manche:s.manche,kind:chute?'collapse':'bank',earned,lost:chute?s.butin:0,trace:[...s.trace],sac:[...s.sac]};
    return {...depart(),total,manche:s.manche+Number(!fin),etai:s.etai,fin,last,message};
  }
  function soutenir(s) {
    if(s.fin || !s.etai || !s.fissure) return s;
    return {...s,etai:false,fissure:false,message:'Galerie consolidée. L’étai est utilisé.'};
  }
  function extraire(s,tirage) {
    const [bleu,or,pierre]=s.sac;
    if(s.fin || !Number.isInteger(tirage) || tirage<0 || tirage>=bleu+or+pierre) return s;
    const i=tirage<bleu?0:tirage<bleu+or?1:2;
    const sac=s.sac.map((v,k)=>v-Number(i===k));
    const message=['Azur : +2 points.','Pépite : +4 points.','Fissure ! La prochaine roche provoquera un éboulement.'][i];
    const suite={...s,sac,message,fissure:s.fissure || i===2,butin:s.butin+POINTS[i],trace:[...s.trace,i]};
    // Account for the final rock in the descent history before the gallery
    // collapses. It is not replaced within that descent.
    if(i===2 && s.fissure) return remonter(suite,true);
    return sac[0]+sac[1]===0?remonter(suite):suite;
  }
  function odds(s){
    const total=s.sac.reduce((a,b)=>a+b,0);
    return {rocks:s.sac[2],remaining:total,collapse:s.fissure,percent:total?100*s.sac[2]/total:0};
  }
  return {depart,remonter,extraire,soutenir,odds};
})();
if(typeof module!=='undefined') module.exports=Mine;
