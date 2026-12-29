(function(root,factory){const rules=factory();if(typeof module==='object'&&module.exports)module.exports=rules;else root.RavinRules=rules;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const LEVELS=Object.freeze([
  ['Les premiers pas',[1,3,7],11],
  ['Le pont des pins',[1,2,6,9],16],
  ['Les rochers gris',[2,3,8,11,15],36],
  ['La voie des brumes',[1,4,5,12,16,19],51],
  ['Le col nocturne',[2,5,7,9,13,16,23],74],
  ['Le dernier passage',[1,3,6,8,12,15,21,29],76]
].map(([name,times,budget])=>Object.freeze({name,times:Object.freeze(times),budget})));
const initial=()=>({mask:0,side:0,spent:0});
const full=l=>(1<<l.times.length)-1;
const onSide=(s,i)=>Number(Boolean(s.mask&(1<<i)));
function valid(l,s){return Boolean(s&&Number.isInteger(s.mask)&&s.mask>=0&&s.mask<=full(l)&&(s.side===0||s.side===1)&&Number.isInteger(s.spent)&&s.spent>=0&&s.spent<=l.budget);}
const won=(l,s)=>s.mask===full(l)&&s.side===1;
function riders(l,s){if(!valid(l,s)||won(l,s))return [];return l.times.map((_,i)=>i).filter(i=>onSide(s,i)===s.side);}
function crossing(l,s,crew){if(!valid(l,s)||won(l,s)||!Array.isArray(crew)||crew.length<1||crew.length>2)return null;const allowed=riders(l,s);if(new Set(crew).size!==crew.length)return null;for(let j=0;j<crew.length;j++)if(!(j in crew)||!Number.isInteger(crew[j])||!allowed.includes(crew[j]))return null;const cost=Math.max(...crew.map(i=>l.times[i]));const spent=s.spent+cost;if(spent>l.budget)return null;return {mask:s.mask^crew.reduce((m,i)=>m|(1<<i),0),side:1-s.side,spent};}
function choices(l,s){const a=riders(l,s);const out=[];for(let i=0;i<a.length;i++){out.push([a[i]]);for(let j=i+1;j<a.length;j++)out.push([a[i],a[j]]);}return out.filter(c=>crossing(l,s,c)!==null);}
function solve(l,start=initial()){
 if(!valid(l,start))return null;
 const n=1<<l.times.length,key=s=>s.mask+n*s.side;
 const best=new Map([[key(start),start.spent]]),queue=[{state:start,plan:[]}];
 while(queue.length){queue.sort((a,b)=>a.state.spent-b.state.spent);const {state,plan}=queue.shift();if(best.get(key(state))!==state.spent)continue;if(won(l,state))return {spent:state.spent,plan};for(const crew of choices(l,state)){const next=crossing(l,state,crew);const k=key(next);if(next.spent<(best.get(k)??Infinity)){best.set(k,next.spent);queue.push({state:next,plan:[...plan,crew]});}}}
 return null;
}
function evaluate(l,s){if(!valid(l,s))return null;return {won:won(l,s),remaining:l.budget-s.spent,arrived:l.times.filter((_,i)=>onSide(s,i)===1).length,dead:!won(l,s)&&choices(l,s).length===0};}
return Object.freeze({LEVELS,initial,valid,onSide,riders,crossing,choices,solve,evaluate});
});
