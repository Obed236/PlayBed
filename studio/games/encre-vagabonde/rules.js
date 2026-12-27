"use strict";
const motifs = [
  ["La plume",3,"1584012"],
  ["Le papillon",3,"478421036"],
  ["Le moulin",3,"76401257851"],
  ["La maison",3,"3784213410367"],
  ["Les marches",4,"05a9c84012367be"],
  ["La verrière",4,"27326bfaedc941045"],
  ["La tresse",4,"aedc8405afb6127ba9d"],
  ["Le sceau",4,"defb623769dc9840125149"]
];
function plan(niveau){
  const [nom,taille,trace]=motifs[niveau];
  const points=[...trace].map(x=>parseInt(x,16));
  const liens=points.slice(1).map((b,i)=>[points[i],b].sort((a,b)=>a-b))
    .sort(([a,b],[c,d])=>a-c||b-d);
  return {nom,taille,liens,depart:points[0],arrivee:points.at(-1),sommets:[...new Set(points)].sort((a,b)=>a-b)};
}
function disponibles(p,chemin){
  return disponiblesDepuis(p,chemin,chemin.at(-1));
}
function tracer(p,chemin,cible){
  return disponibles(p,chemin).includes(cible)?[...chemin,cible]:null;
}
function indice(p,chemin){
  // Évite de couper le chemin vers les traits restant à parcourir.
  for(const voisin of disponibles(p,chemin)){
    const suite=[...chemin,voisin];
    const atteints=new Set([voisin]);
    for(const a of atteints){
      for(const b of disponiblesDepuis(p,suite,a))atteints.add(b);
    }
    if(p.sommets.every(a=>atteints.has(a)||!disponiblesDepuis(p,suite,a).length))return voisin;
  }
  return null;
}
function disponiblesDepuis(p,chemin,ici){
  return p.liens.filter(([a,b])=>(a===ici||b===ici)&&!chemin.some((x,i)=>i>0&&
    ((x===a&&chemin[i-1]===b)||(x===b&&chemin[i-1]===a)))).map(([a,b])=>ici===a?b:a);
}
if(typeof module!=="undefined")module.exports={motifs,plan,disponibles,tracer,indice};
