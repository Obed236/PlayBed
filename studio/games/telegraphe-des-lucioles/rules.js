/* Télégraphe des lucioles — circuits booléens originaux PlayBed. */
(function(root,factory){const r=factory();if(typeof module==="object"&&module.exports)module.exports=r;else root.TelegrapheRules=r;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const OPS=Object.freeze({
   ET:(a,b)=>a&b,
   OU:(a,b)=>a|b,
   XOR:(a,b)=>a^b
 });
 function build(name,n,gates,outputs,targets){
   if(!Number.isInteger(n)||n<2||n>8||outputs.length!==targets.length)throw Error("Circuit invalide");
   gates.forEach(([op,a,b],i)=>{
     if(!Object.hasOwn(OPS,op)||!Number.isInteger(a)||!Number.isInteger(b)||a<0||b<0||a===b||a>=n+i||b>=n+i)throw Error("Relais invalide");
   });
   if(new Set(outputs).size!==outputs.length||outputs.some(i=>!Number.isInteger(i)||i<n||i>=n+gates.length)||targets.some(t=>t!==0&&t!==1))throw Error("Sorties invalides");
   return Object.freeze({name,n,gates:Object.freeze(gates.map(g=>Object.freeze(g))),outputs:Object.freeze(outputs),targets:Object.freeze(targets)});
 }
 const LEVELS=Object.freeze([
   ["Première dépêche",3,[["XOR",1,2],["ET",0,1],["ET",2,3],["XOR",4,5],["OU",3,4]],[4,6,7],[0,0,1]],
   ["Boîte aux signaux",3,[["ET",0,1],["OU",0,2],["XOR",3,4],["OU",0,1],["XOR",1,5]],[3,6,7],[0,1,0]],
   ["La ligne du matin",4,[["ET",0,3],["ET",1,3],["XOR",1,4],["ET",1,2],["OU",0,7],["ET",0,2]],[5,6,7,8,9],[1,1,1,1,0]],
   ["Relais des collines",4,[["ET",0,1],["XOR",2,3],["XOR",0,2],["XOR",1,4],["ET",1,5],["ET",3,8],["ET",2,5]],[5,6,7,9,10],[1,1,0,1,0]],
   ["Station des aurores",5,[["XOR",0,4],["OU",1,3],["XOR",1,4],["OU",2,7],["ET",4,8],["ET",0,6],["OU",0,9],["OU",2,5]],[6,8,9,10,11,12],[1,0,0,1,1,1]],
   ["Le grand télégraphe",6,[["XOR",0,1],["XOR",0,4],["ET",3,7],["OU",4,8],["ET",6,7],["OU",5,10],["ET",3,11],["OU",10,12],["OU",2,10]],[6,7,8,9,10,13,14],[1,0,0,0,0,1,0]]
 ].map(row=>build(...row)));
 const valid=(level,bits)=>Array.isArray(bits)&&bits.length===level.n&&bits.every(b=>b===0||b===1);
 const fresh=level=>Array(level.n).fill(0);
 function evaluate(level,bits){
   if(!valid(level,bits))return null;
   const values=bits.slice();
   level.gates.forEach(([op,a,b])=>values.push(OPS[op](values[a],values[b])));
   const outputs=level.outputs.map(i=>values[i]),matches=outputs.map((v,i)=>v===level.targets[i]);
   return {values,outputs,matches,count:matches.filter(Boolean).length,won:matches.every(Boolean)};
 }
 function toggle(level,bits,index){
   if(!valid(level,bits)||!Number.isInteger(index)||index<0||index>=level.n)return null;
   const next=bits.slice();next[index]=1-next[index];return next;
 }
 function solve(level){
   const out=[];
   for(let mask=0;mask<(1<<level.n);mask++){
     const bits=Array.from({length:level.n},(_,i)=>(mask>>i)&1);
     if(evaluate(level,bits).won)out.push(bits);
   }
   return out;
 }
 function hint(level,bits){
   if(!valid(level,bits))return null;
   const choices=solve(level);
   if(choices.length!==1)return null;
   const i=choices[0].findIndex((value,i)=>value!==bits[i]);
   return i<0?null:{index:i,value:choices[0][i]};
 }
 const label=(level,index)=>index<level.n?String.fromCharCode(65+index):"R"+(index-level.n+1);
 return Object.freeze({LEVELS,fresh,evaluate,toggle,solve,hint,label});
});
