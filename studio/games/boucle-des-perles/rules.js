(function(root){
  'use strict';
  // Hand-reviewed original grids; witnesses are used ONLY for an optional hint.
  const LEVELS=Object.freeze([
    [4,'Premiers virages',[[1,'B'],[3,'B'],[5,'W'],[7,'W'],[9,'W'],[15,'B']],[9,5,1,2,3,7,11,15,14,13]],
    [4,'Le petit détour',[[1,'B'],[2,'W'],[10,'W'],[13,'W'],[14,'B']],[13,12,8,9,5,1,2,3,7,6,10,14]],
    [5,'Le carrefour',[[7,'W'],[10,'W'],[12,'B'],[13,'W'],[17,'W'],[18,'W']],[12,7,2,1,6,5,10,15,20,21,16,17,18,19,14,13]],
    [5,'La grande traverse',[[4,'B'],[5,'W'],[6,'W'],[11,'B'],[15,'W'],[20,'B'],[24,'B']],[5,0,1,6,11,12,13,8,7,2,3,4,9,14,19,24,23,22,21,20,15,10]],
    [6,'Les longues lignes',[[1,'W'],[4,'W'],[7,'W'],[9,'B'],[10,'W'],[13,'W'],[15,'W'],[19,'W'],[20,'B'],[26,'W'],[27,'W']],[4,3,2,1,0,6,7,8,14,13,12,18,19,20,26,32,33,27,21,15,9,10,11,5]],
    [6,'Dernière boucle',[[10,'W'],[11,'W'],[18,'B'],[19,'W'],[20,'W'],[22,'W'],[29,'W'],[33,'W'],[35,'B']],[35,29,23,17,11,5,4,10,16,22,28,27,21,20,19,18,24,30,31,25,26,32,33,34]]
  ].map(([size,name,pearls,witness])=>Object.freeze({size,name,pearls:Object.freeze(pearls.map(p=>Object.freeze(p))),witness:Object.freeze(witness)})));
  function validCell(level,p){return Number.isInteger(p)&&p>=0&&p<level.size**2;}
  function adjacent(level,a,b){const n=level.size;return validCell(level,a)&&validCell(level,b)&&Math.abs(Math.floor(a/n)-Math.floor(b/n))+Math.abs(a%n-b%n)===1;}
  const key=(a,b)=>a<b?`${a}:${b}`:`${b}:${a}`;
  const endpoints=k=>k.split(':').map(Number);
  function graph(level,edges){
    const out=Array.from({length:level.size**2},()=>[]);
    for(const k of edges){const [a,b]=endpoints(k);if(!adjacent(level,a,b))throw new Error('Trait invalide');out[a].push(b);out[b].push(a);}
    return out;
  }
  function straight(g,p){return g[p].length===2&&g[p][0]+g[p][1]===2*p;}
  function examine(level,edges){
    const g=graph(level,edges),active=g.map((v,p)=>v.length?p:-1).filter(p=>p>=0),closed=active.length>=4&&active.every(p=>g[p].length===2);
    if(!closed)return {won:false,reason:'open'};
    const seen=new Set(),pending=[active[0]];
    while(pending.length){const p=pending.pop();if(seen.has(p))continue;seen.add(p);pending.push(...g[p]);}
    if(seen.size!==active.length)return {won:false,reason:'multiple'};
    for(const [p,t] of level.pearls){
      if(g[p].length!==2)return {won:false,reason:'missing',pearl:p};
      const [a,b]=g[p],s=straight(g,p),left=straight(g,a),right=straight(g,b);
      if(t==='W'&&(!s||(left&&right)))return {won:false,reason:'white',pearl:p};
      if(t==='B'&&(s||!left||!right))return {won:false,reason:'black',pearl:p};
    }
    return {won:true,reason:'won'};
  }
  function initial(){return {edges:[],history:[],status:'playing'};}
  function toggle(level,state,a,b){
    if(state.status!=='playing')return {ok:false,reason:'terminal',state};
    if(!adjacent(level,a,b))return {ok:false,reason:'adjacent',state};
    const edge=key(a,b),exists=state.edges.includes(edge),g=graph(level,state.edges);
    if(!exists&&(g[a].length>=2||g[b].length>=2))return {ok:false,reason:'degree',state};
    const edges=exists?state.edges.filter(k=>k!==edge):[...state.edges,edge].sort(),check=examine(level,edges);
    return {ok:true,reason:exists?'removed':'added',check,state:{edges,history:[...state.history,state.edges],status:check.won?'won':'playing'}};
  }
  function undo(state){return state.history.length?{edges:state.history[state.history.length-1],history:state.history.slice(0,-1),status:'playing'}:state;}
  function hint(level,state){
    if(state.status!=='playing')return null;
    const solution=level.witness.map((p,i)=>key(p,level.witness[(i+1)%level.witness.length]));
    const bad=state.edges.find(k=>!solution.includes(k));if(bad)return {kind:'remove',cells:endpoints(bad)};
    const missing=solution.find(k=>!state.edges.includes(k));return missing?{kind:'add',cells:endpoints(missing)}:null;
  }
  const api=Object.freeze({LEVELS,validCell,adjacent,key,endpoints,graph,examine,initial,toggle,undo,hint});
  if(typeof module==='object'&&module.exports)module.exports=api;else root.PearlRules=api;
})(typeof globalThis==='object'?globalThis:this);
