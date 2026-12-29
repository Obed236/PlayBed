(function(root,factory){const r=factory();if(typeof module==='object'&&module.exports)module.exports=r;else root.MonnaieComptoirRules=r;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const LEVELS=Object.freeze([
{name:"Première commande",values:[1,3,5,9],stock:[2,3,2,3],target:21},
{name:"Le panier pressé",values:[1,4,6,9],stock:[3,5,5,2],target:26},
{name:"La petite boutique",values:[1,5,8,12],stock:[2,2,2,2],target:22},
{name:"La caisse encombrée",values:[1,3,7,10,14],stock:[3,2,4,2,3],target:34},
{name:"Le stock du soir",values:[2,4,7,11,16],stock:[5,6,3,4,2],target:46},
{name:"Le dernier client",values:[1,4,9,13,20],stock:[2,2,4,4,2],target:38}
].map(l=>Object.freeze({...l,values:Object.freeze(l.values),stock:Object.freeze(l.stock)})));
const fresh=l=>l.values.map(()=>0);
function valid(l,s){if(!Array.isArray(s)||s.length!==l.values.length)return false;for(let i=0;i<s.length;i++)if(!Number.isInteger(s[i])||s[i]<0||s[i]>l.stock[i])return false;return true;}
function move(l,s,i,d){
 if(!valid(l,s)||!Number.isInteger(i)||i<0||i>=s.length||(d!==1&&d!==-1))return null;
 const n=s.slice();n[i]+=d;return valid(l,n)?n:null;
}
function total(l,s){return s.reduce((sum,c,i)=>sum+c*l.values[i],0);}
function count(s){return s.reduce((sum,c)=>sum+c,0);}
// Dynamic programming with bounded stock and all optimal vectors.
const cache=new WeakMap();
function optimum(l){
 if(cache.has(l))return cache.get(l);
 let dp=new Map([[0,{cost:0,solutions:[[]]}]]);
 for(let i=0;i<l.values.length;i++){
  const next=new Map();
  for(const [amount,entry] of dp)for(let k=0;k<=l.stock[i];k++){
   const sum=amount+k*l.values[i];if(sum>l.target)break;
   const cost=entry.cost+k,old=next.get(sum);if(old&&old.cost<cost)continue;
   const vectors=entry.solutions.map(s=>[...s,k]);
   next.set(sum,{cost,solutions:old&&old.cost===cost?[...old.solutions,...vectors]:vectors});
  }
  dp=next;
 }
 const entry=dp.get(l.target);const res=entry?Object.freeze({cost:entry.cost,solutions:Object.freeze(entry.solutions.map(p=>Object.freeze(p)))}):null;
 if(Object.isFrozen(l))cache.set(l,res);return res;
}
function evaluate(l,s){
 if(!valid(l,s))return null;
 const amount=total(l,s),pieces=count(s),best=optimum(l),exact=amount===l.target;
 return {amount,pieces,remaining:l.target-amount,budget:best?.cost??null,exact,won:exact&&pieces===best?.cost};
}
function hint(l,s){
 if(!valid(l,s))return null;const p=optimum(l)?.solutions[0];if(!p)return null;
 const excess=s.findIndex((v,i)=>v>p[i]);if(excess>=0)return {index:excess,delta:-1};
 const missing=s.findIndex((v,i)=>v<p[i]);return missing<0?null:{index:missing,delta:1};
}
return Object.freeze({LEVELS,fresh,valid,move,total,count,optimum,evaluate,hint});
});
