/* Binômes du calcul — contraintes de paires et jetons d'opérations. */
(function(root,factory){const game=factory();if(typeof module==="object"&&module.exports)module.exports=game;else root.BinomesRules=game;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const LEVELS=Object.freeze([
  ["Premiers binômes",[5,6,8,13],["+","-"],[21,1]],
  ["Multiples en duo",[6,8,9,11],["×","+"],[17,66]],
  ["Partages exacts",[2,4,6,8],["÷","-"],[3,4]],
  ["Trois cibles",[4,7,12,13,18,19],["+","-","×"],[1,19,52]],
  ["Le grand partage",[5,6,7,9,10,15],["×","÷","-"],[135,2,1]],
  ["L'atelier des trois",[2,4,6,14,15,16],["+","×","÷"],[90,7,20]]
 ].map(([name,numbers,ops,targets])=>Object.freeze({name,numbers:Object.freeze(numbers),ops:Object.freeze(ops),targets:Object.freeze(targets)})));
 function calculate(a,op,b){
  if(op==="+")return a+b;
  if(op==="-")return a-b;
  if(op==="×")return a*b;
  if(op==="÷")return b!==0&&a%b===0?a/b:null;
  return null;
 }
 const fresh=l=>({numbers:Array(l.numbers.length).fill(null),ops:Array(l.ops.length).fill(null)});
 function valid(l,s){
  if(!s||!Array.isArray(s.numbers)||!Array.isArray(s.ops))return false;
  return ["numbers","ops"].every(kind=>{
   const a=s[kind],n=l[kind].length,filled=a.filter(v=>v!==null);
   return a.length===n&&filled.every(v=>Number.isInteger(v)&&v>=0&&v<n)&&new Set(filled).size===filled.length;
  });
 }
 function evaluate(l,s){
  if(!valid(l,s))return null;
  const rows=l.targets.map((target,i)=>{
   const a=s.numbers[2*i],b=s.numbers[2*i+1],op=s.ops[i];
   const complete=a!==null&&b!==null&&op!==null;
   const value=complete?calculate(l.numbers[a],l.ops[op],l.numbers[b]):null;
   return {complete,value,match:complete&&value===target};
  });
  return {rows,count:rows.filter(r=>r.match).length,won:rows.every(r=>r.match)};
 }
 function assign(l,s,kind,slot,value){
  if(!valid(l,s)||!["numbers","ops"].includes(kind)||!Number.isInteger(slot)||slot<0||slot>=s[kind].length)return null;
  if(value!==null&&(!Number.isInteger(value)||value<0||value>=l[kind].length))return null;
  if(s[kind][slot]===value)return null;
  const next={numbers:s.numbers.slice(),ops:s.ops.slice()};
  if(value!==null){const old=next[kind].indexOf(value);if(old>=0)next[kind][old]=null;}
  next[kind][slot]=value;return next;
 }
 function solve(l){
  const results=[];
  function visit(row,nums,ops,chosenNums,chosenOps){
   if(row===l.targets.length){results.push({numbers:chosenNums.slice(),ops:chosenOps.slice()});return;}
   for(const a of nums)for(const b of nums){
    if(a===b)continue;
    for(const o of ops){
     const op=l.ops[o];
     if((op==="+"||op==="×")&&l.numbers[a]>l.numbers[b])continue;
     if(calculate(l.numbers[a],op,l.numbers[b])!==l.targets[row])continue;
     visit(row+1,nums.filter(n=>n!==a&&n!==b),ops.filter(n=>n!==o),chosenNums.concat(a,b),chosenOps.concat(o));
    }
   }
  }
  visit(0,l.numbers.map((_,i)=>i),l.ops.map((_,i)=>i),[],[]);
  return results;
 }
 const cache=new Map();
 function hint(l,s){
  if(!valid(l,s)||evaluate(l,s).won)return null;
  if(!cache.has(l))cache.set(l,solve(l));
  const canonical=cache.get(l);if(canonical.length!==1)return null;
  const goal={numbers:canonical[0].numbers.slice(),ops:canonical[0].ops.slice()};
  // Treat commutative pairs as equivalent; keep any already correct orientation.
  goal.ops.forEach((op,i)=>{
   if(!["+","×"].includes(l.ops[op]))return;
   const a=goal.numbers[i*2],b=goal.numbers[i*2+1],x=s.numbers[i*2],y=s.numbers[i*2+1];
   if(Number(x===b)+Number(y===a)>Number(x===a)+Number(y===b)){goal.numbers[i*2]=b;goal.numbers[i*2+1]=a;}
  });
  for(const kind of ["ops","numbers"]){
   const slot=goal[kind].findIndex((value,i)=>value!==s[kind][i]);
   if(slot>=0)return {kind,slot,value:goal[kind][slot]};
  }
  return null;
 }
 return Object.freeze({LEVELS,calculate,fresh,valid,assign,evaluate,solve,hint});
});
