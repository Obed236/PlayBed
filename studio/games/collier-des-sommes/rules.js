(function(root,factory){const game=factory();if(typeof module==="object"&&module.exports)module.exports=game;else root.CollierRules=game;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const levels=[
  ["Premier anneau",[3,8,1,6]],
  ["Perles d'ambre",[7,2,9,4,6]],
  ["Six éclats",[4,11,2,8,5,13]],
  ["Tour de cuivre",[10,3,14,6,1,9,5]],
  ["Huit facettes",[6,15,2,11,4,13,8,1]],
  ["Le grand collier",[12,3,17,6,1,14,8,4,10]]
 ];
 const LEVELS=Object.freeze(levels.map(([name,arr])=>Object.freeze({name,anchor:arr[0],tokens:Object.freeze([...arr].sort((a,b)=>a-b)),sums:Object.freeze(arr.map((x,i)=>x+arr[(i+1)%arr.length]))})));
 function fresh(l){return [l.anchor,...Array(l.tokens.length-1).fill(null)];}
 function valid(l,s){
  if(!Array.isArray(s)||s.length!==l.tokens.length||s[0]!==l.anchor)return false;
  const seen=new Set();
  for(let i=0;i<s.length;i++){
   if(!Object.prototype.hasOwnProperty.call(s,i))return false;
   const x=s[i];if(x===null)continue;if(!l.tokens.includes(x)||seen.has(x))return false;seen.add(x);
  }
  return true;
 }
 function judge(l,s){if(!valid(l,s))return null;return s.map((x,i)=>{const y=s[(i+1)%s.length];return x===null||y===null?null:x+y===l.sums[i];});}
 function won(l,s){return judge(l,s)?.every(x=>x===true)===true;}
 function move(l,s,slot,token){
  if(!valid(l,s)||!Number.isInteger(slot)||slot<1||slot>=s.length||token!==null&&(!l.tokens.includes(token)||token===l.anchor))return null;
  const next=s.slice(),old=next.indexOf(token);
  if(token!==null&&old>=1)next[old]=null;
  next[slot]=token;
  return next;
 }
 function hint(l,s){if(!valid(l,s))return null;let x=l.anchor;for(let i=1;i<s.length;i++){x=l.sums[i-1]-x;if(s[i]!==x)return {slot:i,token:x};}return null;}
 return Object.freeze({LEVELS,fresh,valid,judge,won,move,hint});
});
