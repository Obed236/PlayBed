/* Empreintes en rotation — mémoire et transformations spatiales. */
(function(root,factory){const game=factory();if(typeof module==="object"&&module.exports)module.exports=game;else root.EmpreintesRules=game;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const INSTRUCTIONS=Object.freeze({
  right:"Tourne le motif d'un quart de tour vers la droite (sens des aiguilles d'une montre).",
  left:"Tourne le motif d'un quart de tour vers la gauche.",
  half:"Tourne le motif d'un demi-tour : haut et bas, gauche et droite s'inversent.",
  mirrorX:"Miroir gauche-droite : les colonnes s'inversent, les lignes ne bougent pas.",
  mirrorY:"Miroir haut-bas : les lignes s'inversent, les colonnes ne bougent pas."
 });
 const LEVELS=Object.freeze([
  ["Tour de départ",["#..","##.","..#"],["right"]],
  ["Miroir du matin",[".#.","#..",".##"],["mirrorX"]],
  ["Demi-tour",["##..","...#",".#..","#..#"],["half"]],
  ["Sens inverse",["#.#.","...#",".##.","##.."],["left"]],
  ["Reflet de l'étang",["#..#.",".##..","....#","#.#..","..##."],["mirrorY"]],
  ["Double empreinte",["##...","...#.",".#..#","..##.","#...#"],["right","mirrorX"]]
 ].map(([name,pattern,ops])=>Object.freeze({name,n:pattern.length,
     pattern:Object.freeze(pattern.join("").split("").map(x=>x==="#"?1:0)),ops:Object.freeze(ops)})));
 function valid(n,a){return Number.isInteger(n)&&n>=3&&n<=5&&Array.isArray(a)&&a.length===n*n&&a.every(v=>v===0||v===1);}
 function transform(n,pattern,op){
  if(!valid(n,pattern)||!Object.hasOwn(INSTRUCTIONS,op))return null;
  const output=Array(n*n).fill(0);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
   let yy=y,xx=x;
   if(op==="right"){yy=x;xx=n-1-y;}
   else if(op==="left"){yy=n-1-x;xx=y;}
   else if(op==="half"){yy=n-1-y;xx=n-1-x;}
   else if(op==="mirrorX"){xx=n-1-x;}
   else if(op==="mirrorY"){yy=n-1-y;}
   output[yy*n+xx]=pattern[y*n+x];
  }
  return output;
 }
 function target(level){return level.ops.reduce((pattern,op)=>transform(level.n,pattern,op),level.pattern.slice());}
 const fresh=l=>Array(l.n*l.n).fill(0);
 function toggle(l,state,i){
  if(!valid(l.n,state)||!Number.isInteger(i)||i<0||i>=state.length)return null;
  const result=state.slice();result[i]=1-result[i];return result;
 }
 function evaluate(l,state){
  if(!valid(l.n,state))return null;
  const expected=target(l),wrong=[];
  expected.forEach((v,i)=>{if(v!==state[i])wrong.push(i);});
  return {wrong,count:wrong.length,won:wrong.length===0};
 }
 function hint(l,state){
  const result=evaluate(l,state);
  if(!result||result.won)return null;
  const i=result.wrong[0];return {index:i,value:target(l)[i]};
 }
 function instructions(l){return l.ops.map((op,i)=>(l.ops.length>1?(i===0?"1. ":"2. "):"")+INSTRUCTIONS[op]).join(" ");}
 return Object.freeze({LEVELS,valid,transform,target,fresh,toggle,evaluate,hint,instructions});
});
