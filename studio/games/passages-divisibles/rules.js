(function(root,factory){const r=factory();if(typeof module==="object"&&module.exports)module.exports=r;else root.PassagesDivisiblesRules=r;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";

 const LEVELS=Object.freeze([{"name":"Les rails","tokens":[1,2,5],"clues":[[2,15],[3,19]]},{"name":"La première écluse","tokens":[0,2,3,5],"clues":[[2,2],[3,8],[4,11]]},{"name":"Les balises","tokens":[1,2,6,9],"clues":[[2,19],[3,6],[4,9]]},{"name":"Le virage","tokens":[2,3,6,7,8],"clues":[[2,7],[3,4],[4,19],[5,2]]},{"name":"Le carrefour","tokens":[0,1,5,8,9],"clues":[[2,15],[3,3],[4,10],[5,2]]},{"name":"La grande traversée","tokens":[2,3,4,5,6,7],"clues":[[2,9],[3,3],[4,9],[5,13],[6,3]]}].map(l=>Object.freeze({name:l.name,tokens:Object.freeze(l.tokens.slice()),clues:Object.freeze(l.clues.map(c=>Object.freeze(c.slice())))})));
 const fresh=l=>Array(l.tokens.length).fill(null);
 function valid(l,s){if(!Array.isArray(s)||s.length!==l.tokens.length)return false;const seen=new Set();for(let i=0;i<s.length;i++){if(!(i in s))return false;const v=s[i];if(v===null)continue;if(!Number.isInteger(v)||!l.tokens.includes(v)||seen.has(v))return false;seen.add(v);}return s[0]!==0;}
 function place(l,s,slot,value){if(!valid(l,s)||!Number.isInteger(slot)||slot<0||slot>=s.length||!(value===null||l.tokens.includes(value)))return null;const t=s.slice();if(value!==null){const prior=t.indexOf(value);if(prior===slot)return null;if(prior>=0)t[prior]=t[slot];}if(t[slot]===value)return null;t[slot]=value;return valid(l,t)?t:null;}
 function solve(l){const out=[];function visit(s,remaining){if(!remaining.length){const e=evaluate(l,s);if(e&&e.won)out.push(s);return;}for(let i=0;i<remaining.length;i++){const v=remaining[i];if(s.length===0&&v===0)continue;visit(s.concat(v),remaining.slice(0,i).concat(remaining.slice(i+1)));}}visit([],l.tokens);return out;}
 function hint(l,s){if(!valid(l,s))return null;const choices=solve(l);if(choices.length!==1)return null;const i=choices[0].findIndex((v,i)=>v!==s[i]);return i<0?null:{slot:i,value:choices[0][i]};}

 function prefix(s,k){if(s.slice(0,k).some(v=>v===null)||s[0]===0)return null;return s.slice(0,k).reduce((a,v)=>a*10+v,0);}
 function evaluate(l,s){if(!valid(l,s))return null;const results=l.clues.map(([k,divisor])=>{const actual=prefix(s,k);return {k,divisor,actual,remainder:actual===null?null:actual%divisor,match:actual===null?null:actual%divisor===0};});const count=results.filter(c=>c.match===true).length;return {results,count,won:s.every(v=>v!==null)&&count===results.length};}
 return Object.freeze({LEVELS,fresh,valid,place,evaluate,solve,hint});
});
