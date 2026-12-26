(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.CircuitDesCiternes=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const levels=Object.freeze([
    ["Premier circuit",[5,6,5],[0,3,5],[0,6,2],2,[[0,1,3],[2,0,3]]],
    ["Le triangle",[4,4,4],[1,4,0],[3,1,1],3,[[0,2,3],[0,1,2],[1,2,4]]],
    ["Retour de débit",[4,6,4],[4,2,3],[2,4,3],4,[[0,2,1],[1,2,2],[1,0,3]]],
    ["La vanne centrale",[5,3,8,8],[2,3,2,2],[1,2,4,2],5,[[2,0,2],[1,2,1],[2,3,1]]],
    ["Double parcours",[6,3,4,8],[4,0,4,3],[4,2,3,2],6,[[3,0,2],[2,0,2],[2,1,2],[0,1,2]]],
    ["Circuit serré",[4,3,3,3],[3,3,1,2],[2,3,2,2],7,[[0,1,3],[2,1,2],[2,0,4],[0,3,4],[1,3,2]]],
    ["Vannes croisées",[3,8,8,7],[0,6,1,0],[1,4,1,1],8,[[2,0,4],[1,0,1],[2,1,2],[0,3,3],[3,1,2]]],
    ["Dernière réserve",[5,5,4,3],[2,3,2,2],[4,1,2,2],9,[[3,1,3],[0,3,1],[2,3,2],[2,0,3],[0,1,1],[2,1,1]]]
  ].map(([name,capacity,initial,target,budget,valves])=>Object.freeze({name,
    capacity:Object.freeze(capacity),initial:Object.freeze(initial),target:Object.freeze(target),budget,
    valves:Object.freeze(valves.map(([from,to,limit])=>Object.freeze({from,to,limit})))})));
  function start(index=0){
    if(!Number.isInteger(index)||!levels[index])throw new RangeError("Circuit inconnu");
    const level=levels[index];
    return {index,volumes:[...level.initial],reversed:level.valves.map(()=>false),moves:0,
      status:"playing",history:[],last:null};
  }
  function view(state,id){
    const level=levels[state.index];
    if(!Number.isInteger(id)||!level.valves[id])return null;
    const valve=level.valves[id],flipped=state.reversed[id];
    const from=flipped?valve.to:valve.from,to=flipped?valve.from:valve.to;
    const free=level.capacity[to]-state.volumes[to],liquid=state.volumes[from];
    const amount=Math.min(liquid,free,valve.limit);
    return {id,from,to,limit:valve.limit,amount,
      blocked:amount>0?null:liquid===0?"empty":"full"};
  }
  function legalMoves(state){
    if(state.status!=="playing")return [];
    return levels[state.index].valves.map((_,id)=>view(state,id)).filter(v=>v.amount>0);
  }
  function progress(state){
    const level=levels[state.index];
    return {correct:state.volumes.filter((v,i)=>v===level.target[i]).length,total:level.target.length,
      remaining:level.budget-state.moves,water:state.volumes.reduce((a,b)=>a+b,0)};
  }
  function open(state,id){
    if(state.status!=="playing")return {state,reason:"refused"};
    const valve=view(state,id);
    if(!valve||valve.amount<=0)return {state,reason:"refused"};
    const volumes=[...state.volumes],reversed=[...state.reversed],moves=state.moves+1;
    volumes[valve.from]-=valve.amount;volumes[valve.to]+=valve.amount;reversed[id]=!reversed[id];
    const level=levels[state.index];
    const won=volumes.every((v,i)=>v===level.target[i]);
    const status=won?"won":moves>=level.budget?"lost":"playing";
    const {history,...before}=state;
    return {state:{...before,volumes,reversed,moves,status,last:valve,history:[...history,before]},
      reason:status==="playing"?"transfer":status};
  }
  function undo(state){
    if(!state.history.length)return {state,reason:"refused"};
    return {state:{...state.history[state.history.length-1],history:state.history.slice(0,-1)},reason:"undo"};
  }
  return Object.freeze({levels,start,view,legalMoves,progress,open,undo});
});
