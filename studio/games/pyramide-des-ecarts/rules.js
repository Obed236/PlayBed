(function(root,factory){const r=factory();if(typeof module==="object"&&module.exports)module.exports=r;else root.PyramideEcartsRules=r;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";

 const LEVELS=Object.freeze([{"name":"Le socle","tokens":[2,9,21],"clues":[[1,0,7],[1,1,19]]},{"name":"Les marches","tokens":[8,13,20,23],"clues":[[1,0,12],[1,1,15]]},{"name":"Le passage","tokens":[1,5,15,16],"clues":[[1,0,4],[2,0,6]]},{"name":"La terrasse","tokens":[4,9,19,20,21],"clues":[[1,2,2],[2,0,7]]},{"name":"La tour","tokens":[1,8,9,13,17],"clues":[[1,0,1],[1,2,4],[2,1,4]]},{"name":"Le sommet","tokens":[3,5,7,10,12,26],"clues":[[1,1,4],[3,0,17],[3,2,7]]}].map(l=>Object.freeze({name:l.name,tokens:Object.freeze(l.tokens.slice()),clues:Object.freeze(l.clues.map(c=>Object.freeze(c.slice())))})));
 const fresh=l=>Array(l.tokens.length).fill(null);
 function valid(l,s){if(!Array.isArray(s)||s.length!==l.tokens.length)return false;const seen=new Set();for(let i=0;i<s.length;i++){if(!(i in s))return false;const v=s[i];if(v===null)continue;if(!Number.isInteger(v)||!l.tokens.includes(v)||seen.has(v))return false;seen.add(v);}return true;}
 function place(l,s,slot,value){if(!valid(l,s)||!Number.isInteger(slot)||slot<0||slot>=s.length||!(value===null||l.tokens.includes(value)))return null;const t=s.slice();if(value!==null){const prior=t.indexOf(value);if(prior===slot)return null;if(prior>=0)t[prior]=t[slot];}if(t[slot]===value)return null;t[slot]=value;return valid(l,t)?t:null;}
 function solve(l){const out=[];function visit(s,remaining){if(!remaining.length){const e=evaluate(l,s);if(e&&e.won)out.push(s);return;}for(let i=0;i<remaining.length;i++){const v=remaining[i];if(false)continue;visit(s.concat(v),remaining.slice(0,i).concat(remaining.slice(i+1)));}}visit([],l.tokens);return out;}
 function hint(l,s){if(!valid(l,s))return null;const choices=solve(l);if(choices.length!==1)return null;const i=choices[0].findIndex((v,i)=>v!==s[i]);return i<0?null:{slot:i,value:choices[0][i]};}

 function pyramid(s){const rows=[s.slice()];while(rows[rows.length-1].length>1){const a=rows[rows.length-1];rows.push(a.slice(0,-1).map((v,i)=>v===null||a[i+1]===null?null:Math.abs(v-a[i+1])));}return rows;}
 function evaluate(l,s){if(!valid(l,s))return null;const rows=pyramid(s);const results=l.clues.map(([row,col,target])=>({row,col,target,actual:rows[row][col],match:rows[row][col]===null?null:rows[row][col]===target}));const count=results.filter(c=>c.match===true).length;return {rows,results,count,won:s.every(v=>v!==null)&&count===results.length};}
 return Object.freeze({LEVELS,fresh,valid,place,evaluate,solve,hint});
});
