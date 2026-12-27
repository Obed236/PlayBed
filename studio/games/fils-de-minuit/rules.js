"use strict";
const cartes=[
  [0,2,1,3,4],
  [0,3,2,5,4,1],
  [0,4,2,6,3,1,5],
  [0,3,6,1,4,7,2,5],
  [0,6,1,7,4,2,8,3,5],
  [0,7,2,9,4,1,8,3,6,5]
];
function fils(n){
  const liens=Array.from({length:n},(_,i)=>[i,(i+1)%n]);
  for(let i=2;i<n-1;i+=2)liens.push([0,i]);
  return liens;
}
function conflits(ordre){
  const liens=fils(ordre.length).map(l=>l.map(a=>ordre.indexOf(a)));
  const touches=new Set();
  let total=0;
  liens.forEach(([a,b],i)=>{
    const entre=x=>Math.min(a,b)<x&&x<Math.max(a,b);
    for(let j=0;j<i;j++){
      const [c,d]=liens[j];
      if([c,d].includes(a)||[c,d].includes(b))continue;
      if(entre(c)!==entre(d)){touches.add(i);touches.add(j);total++;}
    }
  });
  return {liens,touches,total};
}
function echanger(ordre,a,b){
  if(![a,b].every(i=>Number.isInteger(i)&&i>0&&i<ordre.length)||a===b)return null;
  const copie=ordre.slice();
  [copie[a],copie[b]]=[copie[b],copie[a]];
  return copie;
}
if(typeof module!=="undefined")module.exports={cartes,conflits,echanger};
