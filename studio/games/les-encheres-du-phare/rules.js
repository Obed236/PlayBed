"use strict";
function vente(alea = Math.random) {
  const lots = Array.from({length:9}, (_,t) =>
    [0,1,2].map(type=>({type, points:1+(type+t)%3})));
  function cible(a,b) {
    return lots[tour][(tour+a+b)%3];
  }
  const joueurs = [0,1].map(()=>({solde:18,stock:[0,0,0],score:0}));
  let tour = 0, priorite = Math.floor(alea()*2);
  function robot() {
    if (tour===9) return null;
    const [autre,moi]=joueurs;
    // Le gardien évalue chaque mise sans connaître celle de son adversaire.
    const limite = tour===8 ? autre.solde : Math.min(autre.solde, Math.ceil(2*autre.solde/(9-tour)));
    let meilleure=0, maximum=-Infinity;
    for(let b=0;b<=moi.solde;b++){
      let total=0;
      for(let a=0;a<=limite;a++){
        const gagne=b>a || (a===b && priorite===1);
        const j=gagne?moi:autre;
        const lot=cible(a,b);
        const stock=j.stock;
        const trio=stock.every((v,k)=>k===lot.type || v>stock[lot.type]);
        const cout=tour===8?0:(gagne?b:a)*0.63;
        total+=(gagne?1:-1)*(lot.points+(trio?5:0)-cout);
      }
      const note=total/(limite+1)+alea()*0.32;
      if(note>maximum){maximum=note;meilleure=b;}
    }
    return meilleure;
  }
  return {
    joueurs, lots, robot,
    get tour(){return tour;},
    get priorite(){return priorite;},
    jouer(a,b) {
      if (tour===9 || ![a,b].every((v,i)=>Number.isInteger(v)&&v>=0&&v<=joueurs[i].solde)) return null;
      const gagnant = a===b ? priorite : Number(b>a);
      const j = joueurs[gagnant], lot = cible(a,b);
      tour++;
      const avant = Math.min(...j.stock);
      j.solde -= [a,b][gagnant];
      j.stock[lot.type]++;
      const bonus = 5*(Math.min(...j.stock)-avant);
      j.score += lot.points + bonus;
      priorite = 1-gagnant;
      return {gagnant,bonus,lot};
    }
  };
}
if (typeof module !== "undefined") module.exports = vente;
