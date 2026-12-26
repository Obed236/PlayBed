'use strict';
const assert=require('node:assert/strict'),V=require('../studio/games/vents-de-cuivre/rules.js');
const paths=['21133222','113222223','1121333','1113323'];
// Independent specification of the four maps and trajectories.
const expected=[[[1,2,3,1],[[3,2],[8,2]],3,12],[[2,1,3,2],[[4,3],[7,2]],3,3],[[1,3,1,2],[[4,3],[7,4]],4,1],[[2,1,2,3],[[3,3],[8,3]],4,4]];
let transitions=0,terminal=0;
for(let i=0;i<4;i++){
 const c=V.cartes[i],[wind,mail,gas,winCount]=expected[i];assert.deepEqual(c.vents,wind);assert.deepEqual(c.cibles,mail);assert.equal(c.gaz,gas);
 let won=0,lost=0,reasons=new Set();
 function oracle(s,d){
  if(s.fin||![-1,0,1].includes(d))return s;const level=s.h+d;
  if(level<1||level>4||d===1&&s.gaz===0)return s;
  const position=s.x+wind[level-1],need=mail[s.pris];
  const hit=need&&need[0]===position&&need[1]===level;
  const picked=s.pris+(hit?1:0);
  let fin='';
  if(need&&position>=need[0]&&!hit)fin='Courrier manqué.';
  else if(position>12)fin='Terrain dépassé.';
  else if(position===12)fin=level===1&&picked===2?'Livraison réussie !':'Trop haut pour atterrir.';
  return {carte:c,x:position,h:level,gaz:s.gaz-(d===1?1:0),pris:picked,fin};
 }
 function walk(s){
  if(s.fin){terminal++;if(s.fin==='Livraison réussie !'){won++;assert.deepEqual([s.x,s.h,s.pris],[12,1,2]);}else{lost++;reasons.add(s.fin);}assert.equal(V.avancer(s,0),s);return;}
  Object.freeze(s);for(const d of [1,0,-1,'1',NaN,null,2]){const n=V.avancer(s,d);assert.deepEqual(n,oracle(s,d));if(n!==s){transitions++;walk(n);}}
 }
 walk(V.depart(c));assert.equal(won,winCount);assert(lost);assert.equal(reasons.size,3);
 let s=V.depart(c);for(const k of paths[i])s=V.avancer(s,2-Number(k));assert.equal(s.fin,'Livraison réussie !');
 console.log(c.nom,won,lost);
}
console.log(transitions,'transitions',terminal,'arrivées vérifiées');
