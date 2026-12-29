(function(root,factory){const r=factory();if(typeof module==='object'&&module.exports)module.exports=r;else root.TissageRubansRules=r;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const LEVELS=Object.freeze([{"name":"Premiers fils","rows":3,"cols":4,"pairs":[[9,5],[6,11],[7,2]]},{"name":"Trame carrée","rows":4,"cols":4,"pairs":[[7,8],[9,12],[10,11]]},{"name":"Métiers croisés","rows":4,"cols":4,"pairs":[[0,5],[6,2],[11,4],[12,15]]},{"name":"Étoffe longue","rows":4,"cols":5,"pairs":[[11,18],[17,10],[4,6],[5,3]]},{"name":"Atelier des couleurs","rows":5,"cols":5,"pairs":[[24,3],[8,6],[12,21],[16,23]]},{"name":"Tissu du maître","rows":5,"cols":5,"pairs":[[11,16],[17,6],[24,14],[18,22],[9,13]]}].map(l=>Object.freeze({...l,pairs:Object.freeze(l.pairs.map(p=>Object.freeze(p)))})));
function neighbors(l,v){const r=Math.floor(v/l.cols),c=v%l.cols;return [r>0?v-l.cols:null,c+1<l.cols?v+1:null,r+1<l.rows?v+l.cols:null,c>0?v-1:null].filter(v=>v!==null);}
const fresh=l=>l.pairs.map(p=>[p[0]]);
const complete=(l,paths,i)=>paths[i].at(-1)===l.pairs[i][1];
function valid(l,paths){
 if(!Array.isArray(paths)||paths.length!==l.pairs.length)return false;
 const seen=new Set(),ends=new Map();
 l.pairs.forEach((p,i)=>p.forEach(v=>ends.set(v,i)));
 for(let i=0;i<paths.length;i++){const p=paths[i],pair=l.pairs[i];
  if(!Array.isArray(p)||!p.length||p[0]!==pair[0])return false;
  for(let j=0;j<p.length;j++){const v=p[j];
   if(!Number.isInteger(v)||v<0||v>=l.rows*l.cols||seen.has(v)||(ends.has(v)&&ends.get(v)!==i)||(v===pair[1]&&j!==p.length-1)||(j&&!neighbors(l,p[j-1]).includes(v)))return false;
   seen.add(v);
  }
 }
 return true;
}
function extend(l,paths,i,v){
 if(!valid(l,paths)||!Number.isInteger(i)||i<0||i>=paths.length||complete(l,paths,i)||!Number.isInteger(v)||!neighbors(l,paths[i].at(-1)).includes(v))return null;
 const next=paths.map(p=>p.slice());next[i].push(v);return valid(l,next)?next:null;
}
function evaluate(l,paths){
 if(!valid(l,paths))return null;
 const occupied=paths.reduce((sum,p)=>sum+p.length,0);
 const connected=paths.filter((_,i)=>complete(l,paths,i)).length;
 return {occupied,total:l.rows*l.cols,connected,won:connected===paths.length&&occupied===l.rows*l.cols};
}
// Exact bounded backtracking: endpoints and existing prefixes are reserved.
function solve(l,paths=fresh(l),limit=2){
 if(!valid(l,paths)||!Number.isInteger(limit)||limit<1)return [];
 const all=l.rows*l.cols,used=new Set(l.pairs.flat()),out=[],p=paths.map(q=>q.slice());
 p.flat().forEach(v=>used.add(v));
 const pending=p.map((_,i)=>i).filter(i=>!complete(l,p,i));
 pending.sort((i,j)=>neighbors(l,p[i].at(-1)).filter(v=>!used.has(v)||v===l.pairs[i][1]).length-neighbors(l,p[j].at(-1)).filter(v=>!used.has(v)||v===l.pairs[j][1]).length);
 function visit(k){
  if(out.length>=limit)return;
  if(k===pending.length){if(used.size===all)out.push(p.map(q=>q.slice()));return;}
  const i=pending[k],target=l.pairs[i][1];
  function walk(){
   if(out.length>=limit)return;
   for(const v of neighbors(l,p[i].at(-1))){
    if(v===target){p[i].push(v);visit(k+1);p[i].pop();}
    else if(!used.has(v)){used.add(v);p[i].push(v);walk();p[i].pop();used.delete(v);}
   }
  }
  walk();
 }
 visit(0);return out;
}
function hint(l,paths,i){
 if(!valid(l,paths))return null;
 const solutions=solve(l,paths,1);if(!solutions.length)return null;
 const idx=Number.isInteger(i)&&i>=0&&i<paths.length&&!complete(l,paths,i)?i:paths.findIndex((_,j)=>!complete(l,paths,j));
 return idx<0?null:{ribbon:idx,cell:solutions[0][idx][paths[idx].length]};
}
return Object.freeze({LEVELS,neighbors,fresh,complete,valid,extend,evaluate,solve,hint});
});
