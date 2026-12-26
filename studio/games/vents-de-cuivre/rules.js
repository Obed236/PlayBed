'use strict';
const Vol = (() => {
  const cartes = [
    { nom:'Le val ocre', vents:[1,2,3,1], cibles:[[3,2],[8,2]], gaz:3 },
    { nom:'Les cheminées', vents:[2,1,3,2], cibles:[[4,3],[7,2]], gaz:3 },
    { nom:'La crête', vents:[1,3,1,2], cibles:[[4,3],[7,4]], gaz:4 },
    { nom:'L’estuaire', vents:[2,1,2,3], cibles:[[3,3],[8,3]], gaz:4 }
  ].map(c=>Object.freeze({...c,vents:Object.freeze(c.vents),cibles:Object.freeze(c.cibles.map(Object.freeze))}));
  Object.freeze(cartes);
  function depart(carte) {
    return {carte,x:0,h:1,gaz:carte.gaz,pris:0,fin:''};
  }
  function avancer(s,d) {
    if(s.fin || ![-1,0,1].includes(d)) return s;
    const h=s.h+d;
    if(h<1 || h>4 || (d===1 && s.gaz<=0)) return s;
    const x=s.x+s.carte.vents[h-1];
    const cible=s.carte.cibles[s.pris];
    const pris=s.pris+Number(Boolean(cible && x===cible[0] && h===cible[1]));
    let fin='';
    if(cible && x>=cible[0] && pris===s.pris) fin='Courrier manqué.';
    else if(x>12) fin='Terrain dépassé.';
    else if(x===12) fin=h===1 && pris===s.carte.cibles.length?'Livraison réussie !':'Trop haut pour atterrir.';
    return {...s,x,h,pris,gaz:s.gaz-Number(d===1),fin};
  }
  return Object.freeze({cartes,depart,avancer});
})();
if(typeof module!=='undefined') module.exports=Vol;
