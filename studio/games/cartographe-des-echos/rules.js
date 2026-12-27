(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.Echos=api;})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const LEVELS=[
 {name:"Première écoute",size:5,count:1,stations:[10,13,16,17,21],initial:[17],target:[5],budget:1},
 {name:"Deux directions",size:5,count:1,stations:[6,11,13,16,21,24],initial:[11],target:[7],budget:2},
 {name:"Échos jumeaux",size:5,count:2,stations:[6,8,13,19,22,24],initial:[13],target:[4,9],budget:2},
 {name:"Carte étendue",size:6,count:2,stations:[0,13,14,15,28,33,35],initial:[14],target:[3,22],budget:3},
 {name:"Doubles repères",size:6,count:2,stations:[0,9,15,16,19,20,28,35],initial:[15,35],target:[12,23],budget:2},
 {name:"Trois balises",size:6,count:3,stations:[0,8,15,17,18,20,24,33],initial:[18,24],target:[2,12,14],budget:3}
].map(l=>Object.freeze({...l,stations:Object.freeze(l.stations),initial:Object.freeze(l.initial),target:Object.freeze(l.target)}));
Object.freeze(LEVELS);
function distances(size,station,targets){return targets.map(t=>Math.abs(Math.floor(station/size)-Math.floor(t/size))+Math.abs(station%size-t%size)).sort((a,b)=>a-b);}
function same(a,b){return a.length===b.length&&a.every((v,i)=>v===b[i]);}
function combinations(cells,count){const out=[];function add(from,picked){if(picked.length===count){out.push(picked);return;}for(let i=from;i<=cells.length-(count-picked.length);i++)add(i+1,picked.concat(cells[i]));}add(0,[]);return out;}
const choices=LEVELS.map(l=>combinations(Array.from({length:l.size*l.size},(_,i)=>i).filter(i=>!l.stations.includes(i)),l.count));
function start(level=0){if(!Number.isInteger(level)||!LEVELS[level])throw RangeError("Niveau");return {level,scanned:LEVELS[level].initial.slice(),marks:[],status:"playing"};}
const cache=LEVELS.map(()=>new Map());
function candidates(s){
 const l=LEVELS[s.level],id=s.scanned.join(","),memo=cache[s.level];
 if(!memo.has(id)){
  const observed=s.scanned.map(p=>[p,distances(l.size,p,l.target)]);
  memo.set(id,choices[s.level].filter(c=>observed.every(([p,d])=>same(d,distances(l.size,p,c)))));
 }
 return memo.get(id).map(c=>c.slice());
}
function remaining(s){const l=LEVELS[s.level];return l.budget-s.scanned.length+l.initial.length;}
function result(state,changed,reason){return {state,changed,reason};}
function cell(s,p){
 const l=LEVELS[s.level];if(s.status!=="playing")return result(s,false,"terminal");
 if(!Number.isInteger(p)||p<0||p>=l.size*l.size)return result(s,false,"invalid");
 if(l.stations.includes(p)){
  if(s.scanned.includes(p))return result(s,false,"already");
  if(remaining(s)<=0)return result(s,false,"budget");
  const next={...s,scanned:s.scanned.concat(p).sort((a,b)=>a-b)};
  if(remaining(next)===0&&candidates(next).length!==1)next.status="lost";
  return result(next,true,next.status==="lost"?"ambiguous":"scan");
 }
 if(s.marks.includes(p))return result({...s,marks:s.marks.filter(x=>x!==p)},true,"unmark");
 if(s.marks.length===l.count)return result(s,false,"full");
 return result({...s,marks:s.marks.concat(p).sort((a,b)=>a-b)},true,"mark");
}
function validate(s){
 if(s.status!=="playing")return result(s,false,"terminal");
 if(candidates(s).length!==1)return result(s,false,"ambiguous");
 if(s.marks.length!==LEVELS[s.level].count)return result(s,false,"incomplete");
 const status=same(s.marks,LEVELS[s.level].target)?"won":"lost";
 return result({...s,status},true,status);
}
function hint(s){
 if(s.status!=="playing")return null;
 const l=LEVELS[s.level],compatible=candidates(s);
 if(compatible.length===1){const wrong=s.marks.find(p=>!compatible[0].includes(p));if(wrong!==undefined)return {type:"unmark",cell:wrong};const missing=compatible[0].find(p=>!s.marks.includes(p));return missing===undefined?{type:"validate"}:{type:"mark",cell:missing};}
 const stations=l.stations.filter(p=>!s.scanned.includes(p)),budget=remaining(s);
 function find(available,pool,left){
  if(pool.length===1)return [];
  if(!left)return null;
  let best=null;
  for(const p of available){
   const answer=distances(l.size,p,l.target),next=pool.filter(c=>same(answer,distances(l.size,p,c)));
   if(next.length===pool.length)continue;
   const tail=find(available.filter(x=>x!==p),next,left-1);
   if(tail&&(!best||tail.length+1<best.length))best=[p,...tail];
  }
  return best;
 }
 const route=find(stations,compatible,budget);return route?.length?{type:"scan",cell:route[0]}:{type:"undo"};
}
return Object.freeze({LEVELS,distances,start,candidates,remaining,cell,validate,hint});
});
