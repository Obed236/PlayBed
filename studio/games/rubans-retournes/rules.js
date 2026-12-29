/* Rubans retournés – permutations signées et retournement de préfixe. */
(function(root,factory){const game=factory();if(typeof module==="object"&&module.exports)module.exports=game;else root.RubansRules=game;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const LEVELS=Object.freeze([
   ["Premiers plis",[-1,3,2],3],
   ["Double face",[2,-1,-3],5],
   ["Le ruban bleu",[-2,-3,4,1],6],
   ["Le grand revers",[2,1,-3,-4],8],
   ["Cinq couleurs",[-4,-5,3,2,1],9],
   ["La ronde des six",[-1,-3,-4,2,-5,-6],11]
 ].map(([name,start,optimum])=>Object.freeze({name,start:Object.freeze(start),optimum})));
 const supported=n=>Number.isInteger(n)&&n>=3&&n<=6;
 function valid(values){
   if(!Array.isArray(values)||!supported(values.length))return false;
   return values.every(v=>Number.isInteger(v)&&Math.abs(v)>=1&&Math.abs(v)<=values.length)&&
     new Set(values.map(Math.abs)).size===values.length;
 }
 function flip(values,k){
   if(!valid(values)||!Number.isInteger(k)||k<1||k>values.length)return null;
   return values.slice(0,k).reverse().map(v=>-v).concat(values.slice(k));
 }
 const won=values=>valid(values)&&values.every((v,i)=>v===i+1);
 // Each signed tile occupies four bits: magnitude minus one, then face bit.
 function pack(values){
   return values.reduce((key,v,i)=>key|(((Math.abs(v)-1)*2+(v<0?1:0))<<(4*i)),0);
 }
 function flipKey(key,k){
   let out=key;
   for(let i=0;i<k;i++){
     const face=((key>>>(4*(k-i-1)))&15)^1, shift=4*i;
     out=(out&~(15<<shift))|(face<<shift);
   }
   return out>>>0;
 }
 const maps=new Map();
 function distances(n){
   if(maps.has(n))return maps.get(n);
   const target=pack(Array.from({length:n},(_,i)=>i+1));
   const result=new Map([[target,0]]),queue=[target];
   for(let at=0;at<queue.length;at++){
     const current=queue[at],distance=result.get(current);
     for(let k=1;k<=n;k++){
       const next=flipKey(current,k);
       if(!result.has(next)){result.set(next,distance+1);queue.push(next);}
     }
   }
   maps.set(n,result);return result;
 }
 function distance(values){
   if(!valid(values))return null;
   return distances(values.length).get(pack(values));
 }
 function hint(values){
   if(!valid(values)||won(values))return null;
   const d=distance(values);
   for(let k=1;k<=values.length;k++){
     if(distance(flip(values,k))===d-1)return k;
   }
   return null;
 }
 return Object.freeze({LEVELS,valid,flip,won,distance,hint});
});
