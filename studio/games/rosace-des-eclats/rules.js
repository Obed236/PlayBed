(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.Rosace=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const SYMBOLS=Object.freeze(['circle','triangle','square','diamond']),DIRS=Object.freeze(['N','E','S','O']),ACTIONS=Object.freeze([-1,0,1]);
const SCENARIOS=Object.freeze([
  Object.freeze({name:'Atelier',length:12,doubles:3,tempo:1400}),
  Object.freeze({name:'Atelier ouvert',length:16,doubles:8,tempo:1100}),
  Object.freeze({name:'Grand carrousel',length:20,doubles:12,tempo:900})
]);
const mod=n=>((n%4)+4)%4;
const symbolAt=(direction,orientation)=>SYMBOLS[mod(direction-orientation)];
function rng(seed){let state=seed>>>0;return n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return Math.floor(state*n/4294967296);};}
function shuffled(list,random){const copy=list.slice();for(let i=copy.length-1;i>0;i--){const j=random(i+1);[copy[i],copy[j]]=[copy[j],copy[i]];}return copy;}
function generate(level,seed){
  if(!Number.isInteger(level)||!SCENARIOS[level]||!Number.isInteger(seed)||seed<0||seed>4294967295)throw new RangeError('Parcours inconnu');
  const scenario=SCENARIOS[level],random=rng(seed),steps=shuffled(Array.from({length:scenario.length},(_,i)=>ACTIONS[i%3]),random);
  const pairs=new Set(shuffled(Array.from({length:scenario.length},(_,i)=>i),random).slice(0,scenario.doubles));
  let orientation=0;
  return Object.freeze(steps.map((step,i)=>{
    orientation=mod(orientation+step);
    const directions=shuffled([0,1,2,3],random).slice(0,pairs.has(i)?2:1).sort((a,b)=>a-b);
    const tokens=directions.map(dir=>Object.freeze({dir,symbol:symbolAt(dir,orientation)}));
    return Object.freeze({tokens:Object.freeze(tokens),target:orientation});
  }));
}
function start(level=0,mode='timed',seed=0){
  if(!['timed','step'].includes(mode))throw new RangeError('Mode inconnu');
  return {level,mode,seed,waves:generate(level,seed),index:0,orientation:0,score:0,lives:3,successes:0,status:'playing',last:null};
}
function resolve(s,action){
  if(!s||s.status!=='playing'||!ACTIONS.includes(action))return {state:s,reason:'refused'};
  const wave=s.waves[s.index],chosen=mod(s.orientation+action),hit=wave.tokens.every(t=>symbolAt(t.dir,chosen)===t.symbol);
  const gain=hit?(wave.tokens.length===2?3:1):0,lives=s.lives-(hit?0:1),index=s.index+1;
  // Even after a miss a deterministic realignment preserves the solvability of
  // the next wave. It never gives points or life back.
  const state={...s,index,orientation:wave.target,score:s.score+gain,lives,successes:s.successes+(hit?1:0),
    status:lives===0?'lost':index===s.waves.length?'won':'playing',last:{index,hit,gain,chosen,expected:wave.target,tokens:wave.tokens}};
  return {state,reason:state.status==='playing'?(hit?'caught':'missed'):state.status};
}
function maxScore(level){const s=SCENARIOS[level];return s?s.length+2*s.doubles:0;}
return Object.freeze({SYMBOLS,DIRS,ACTIONS,SCENARIOS,mod,symbolAt,generate,start,resolve,maxScore});
});
