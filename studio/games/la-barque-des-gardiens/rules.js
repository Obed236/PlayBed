/* La barque des gardiens — traversées à contraintes de coexistence. */
(function(root,factory){const game=factory();if(typeof module==="object"&&module.exports)module.exports=game;else root.BarqueRules=game;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const ITEMS=Object.freeze(["Verre","Pigments","Tissu","Cire","Papier","Argile","Laine"]);
 const LEVELS=Object.freeze([
  ["Première traversée",3,2,[[0,1],[0,2],[1,2]],3],
  ["Quatre caisses",4,2,[[0,1],[0,2],[0,3],[1,2],[2,3]],5],
  ["Barque étroite",3,1,[[0,1],[0,2]],7],
  ["Rive encombrée",5,2,[[0,2],[0,3],[1,4],[2,4]],7],
  ["Six chargements",6,2,[[0,2],[0,4],[0,5],[1,4],[2,4],[3,4]],9],
  ["Le grand passage",7,2,[[0,2],[0,3],[0,5],[0,6],[1,2],[2,4],[2,6]],11]
 ].map(([name,n,capacity,edges,optimum])=>Object.freeze({name,n,capacity,edges:Object.freeze(edges.map(e=>Object.freeze(e))),
    optimum,items:Object.freeze(ITEMS.slice(0,n)),all:(1<<n)-1})));
 function count(mask){let c=0;while(mask){mask&=mask-1;c++;}return c;}
 function conflicts(l,right,side){
  const unattended=side?(l.all^right):right;
  return l.edges.filter(([a,b])=>(unattended&(1<<a))&&(unattended&(1<<b)));
 }
 function valid(l,s){return !!s&&Number.isInteger(s.right)&&s.right>=0&&s.right<=l.all&&(s.side===0||s.side===1)&&!conflicts(l,s.right,s.side).length;}
 const fresh=()=>({right:0,side:0});
 function proposed(l,s,passengers){
  if(!valid(l,s)||!Number.isInteger(passengers)||passengers<0||passengers>l.all)return null;
  const shore=s.side?s.right:(l.all^s.right);
  if((passengers&~shore)||count(passengers)>l.capacity)return {ok:false,reason:"capacity",conflicts:[]};
  const next={right:s.right^passengers,side:1-s.side},bad=conflicts(l,next.right,next.side);
  return bad.length?{ok:false,reason:"conflict",conflicts:bad}:{ok:true,next,conflicts:[]};
 }
 const won=(l,s)=>valid(l,s)&&s.right===l.all&&s.side===1;
 const encode=s=>s.right*2+s.side;
 const decode=code=>({right:code>>1,side:code&1});
 const cache=new Map();
 function moves(l,s){
  if(!valid(l,s))return [];
  const result=[];
  for(let m=0;m<=l.all;m++){const p=proposed(l,s,m);if(p&&p.ok)result.push({passengers:m,next:p.next});}
  return result;
 }
 function distances(l){
  if(cache.has(l))return cache.get(l);
  const goal={right:l.all,side:1},key=encode(goal),dist=new Map([[key,0]]),queue=[key];
  for(let i=0;i<queue.length;i++){
   const k=queue[i],d=dist.get(k);
   for(const p of moves(l,decode(k))){const n=encode(p.next);if(!dist.has(n)){dist.set(n,d+1);queue.push(n);}}
  }
  cache.set(l,dist);return dist;
 }
 function distance(l,s){if(!valid(l,s))return null;return distances(l).get(encode(s))??null;}
 function hint(l,s){
  const d=distance(l,s);if(d===null||d===0)return null;
  const move=moves(l,s).find(p=>distance(l,p.next)===d-1);
  return move?move.passengers:null;
 }
 return Object.freeze({LEVELS,fresh,valid,conflicts,count,proposed,moves,won,distance,hint});
});
