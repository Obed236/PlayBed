"use strict";
function depart(aleatoire=Math.random){
  const file=[2,3,5,7,9,12,-2,-4,-6,-8,-10,-12];
  for(let i=file.length-1;i>0;i--){
    const j=Math.floor(aleatoire()*(i+1));
    [file[i],file[j]]=[file[j],file[i]];
  }
  return {file,scores:[0,0],jetons:[true,true],tour:0};
}
function jouer(etat,cote,inverser=false){
  const {file,tour,jetons,scores}=etat;
  if(!file.length||!["g","d"].includes(cote)||typeof inverser!=="boolean"||
      (inverser&&!jetons[tour]))return null;
  const reste=file.slice();
  const brut=cote==="g"?reste.shift():reste.pop();
  const gain=inverser?-brut:brut;
  const suite={file:reste,scores:scores.slice(),jetons:jetons.slice(),tour:1-tour};
  suite.scores[tour]+=gain;
  if(inverser)suite.jetons[tour]=false;
  return suite;
}
function meilleur(etat){
  // Chaque sous-problème évalue l'écart de points restant pour le joueur actif.
  const cache=new Map();
  function calcul(e){
    if(!e.file.length)return {ecart:0};
    const cle=[e.file.join(","),e.jetons[e.tour],e.jetons[1-e.tour]].join("/");
    if(cache.has(cle))return cache.get(cle);
    let choix={ecart:-Infinity};
    for(const cote of ["g","d"])for(const inverser of [false,true]){
      const suite=jouer(e,cote,inverser);
      if(!suite)continue;
      const gain=suite.scores[e.tour]-e.scores[e.tour];
      const ecart=gain-calcul(suite).ecart;
      if(ecart>choix.ecart)choix={cote,inverser,ecart};
    }
    cache.set(cle,choix);
    return choix;
  }
  return etat.file.length?calcul(etat):null;
}
if(typeof module!=="undefined")module.exports={depart,jouer,meilleur};
