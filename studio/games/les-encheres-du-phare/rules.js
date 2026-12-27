"use strict";
function vente(alea = Math.random) {
  const lots = Array.from({length:9}, (_,i)=>({type:i%3, points:1+Math.floor(i/3)}));
  for (let i=8;i>0;i--) {
    const j = Math.floor(alea()*(i+1));
    [lots[i],lots[j]]=[lots[j],lots[i]];
  }
  const joueurs = [0,1].map(()=>({solde:18,stock:[0,0,0],score:0}));
  let tour = 0, priorite = Math.floor(alea()*2);
  function robot() {
    const lot = lots[tour], moi = joueurs[1], autre = joueurs[0];
    if (!lot) return null;
    const rare = j => j.stock[lot.type] === Math.min(...j.stock);
    const valeur = lot.points + (rare(moi)?2:0) + (rare(autre)?1:0);
    const plafond = autre.solde + (priorite===1 ? 0 : 1);
    const cible = tour===8 ? moi.solde : Math.floor(valeur*moi.solde/(9-tour)/4 + alea()*2);
    return Math.min(moi.solde,plafond,cible);
  }
  return {
    joueurs, lots, robot,
    get tour(){return tour;},
    get priorite(){return priorite;},
    jouer(a,b) {
      if (tour===9 || ![a,b].every((v,i)=>Number.isInteger(v)&&v>=0&&v<=joueurs[i].solde)) return null;
      const gagnant = a===b ? priorite : Number(b>a);
      const j = joueurs[gagnant], lot = lots[tour++];
      const avant = Math.min(...j.stock);
      j.solde -= [a,b][gagnant];
      j.stock[lot.type]++;
      const bonus = 5*(Math.min(...j.stock)-avant);
      j.score += lot.points + bonus;
      priorite = 1-gagnant;
      return {gagnant,bonus};
    }
  };
}
if (typeof module !== "undefined") module.exports = vente;
