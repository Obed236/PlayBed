"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/aiguillages-du-soir/rules.js");
const direct=["tick tick tick J tick","tick tick tick tick J2 tick tick J3 tick","tick tick tick tick J1 tick tick J2 tick tick J3 tick"];
const detours=[null,"J1 tick tick tick tick tick J2 tick tick J3 tick","J0 tick tick tick tick tick J1 tick tick J2 tick tick J3 tick"];
const collisionPaths=[null,"J1 tick tick tick J1 tick","J0 tick tick tick J0 tick"];
const failPaths=["J tick tick tick","tick tick tick tick tick","tick tick tick tick tick"];
function execute(index,path){let s=r.start(r.ready(index));for(const a of path.split(" "))s=a==="tick"?r.tick(s):r.toggle(s,a);return s;}
// Independent oracle: evaluate every directed segment and collision in one
// simultaneous slot. It does not call any movement helper from the engine.
function oracle(s,c){
 if(s.phase!=="active")return s;
 const ticks=s.ticks+1,proposals=s.trains.map(t=>{
   const options=c.edges.filter(([a])=>a===t.position).map(([,b])=>b);
   const chosen=Object.hasOwn(c.switches,t.position)?c.switches[t.position][s.switches[t.position]]:options.length===1?options[0]:null;
   return options.includes(chosen)?{...t,previous:t.position,position:chosen}:{...t,impasse:true};
 });
 function lost(last,trainList=proposals,arrivals=s.arrived){return {...s,phase:"lost",ticks,trains:trainList,arrived:arrivals,last};}
 const common=proposals.find(t=>proposals.filter(u=>u.position===t.position).length>1);
 if(common)return lost({kind:"collision",node:common.position});
 for(const proposal of proposals){if(proposal.impasse||!proposal.previous)continue;
   const same=proposals.filter(t=>!t.impasse&&t.previous&&((t.previous===proposal.previous&&t.position===proposal.position)||(t.previous===proposal.position&&t.position===proposal.previous)));
   if(same.length>1)return lost({kind:"collision",edge:[proposal.previous,proposal.position].sort().join("-")});}
 const dead=proposals.find(t=>t.impasse||(t.position!==t.destination&&!c.edges.some(e=>e[0]===t.position)));
 if(dead)return lost({kind:"impasse",train:dead.id,node:dead.position});
 const reached=[...s.arrived,...proposals.filter(t=>t.position===t.destination).map(t=>t.id)];
 const active=proposals.filter(t=>t.position!==t.destination);
 for(const t of c.trains.filter(t=>t.spawn===s.ticks)){
  active.push({id:t.id,name:t.name,destination:t.destination,position:c.entry,previous:null});
  if(active.filter(t=>t.position===c.entry).length>1)return lost({kind:"collision",node:c.entry},active,reached);
 }
 const all=c.trains.every(t=>reached.includes(t.id));
 if(!all&&ticks>=c.limit)return lost({kind:"timeout"},active,reached);
 return {...s,phase:all?"won":"active",ticks,trains:active,arrived:reached,last:{kind:all?"victory":"tick"}};
}
assert.equal(r.scenarios.length,3);
for(const bad of [-1,3,1.5,"1",NaN]){assert.throws(()=>r.ready(bad),RangeError);assert.strictEqual(r.select(r.ready(0),bad).index,0);}
assert.equal(r.ready().index,0);
let allStates=0,allTransitions=0;
for(let idx=0;idx<3;idx++){
 const c=r.scenarios[idx],won=execute(idx,direct[idx]);assert.equal(won.phase,"won");assert.equal(won.arrived.length,c.trains.length);
 if(detours[idx]){const delayed=execute(idx,detours[idx]);assert.equal(delayed.phase,"won");assert.equal(delayed.ticks,won.ticks+1);}
 if(collisionPaths[idx]){const incident=execute(idx,collisionPaths[idx]);assert.equal(incident.phase,"lost");assert.equal(incident.last.kind,"collision");}
 const failed=execute(idx,failPaths[idx]);assert.equal(failed.phase,"lost");assert.equal(failed.last.kind,"impasse");
 let q=[r.start(r.ready(idx))],seen=new Set(),wins=0,losses=new Map(),transitions=0;
 for(let k=0;k<q.length;k++){
   const s=q[k],key=JSON.stringify(s);if(seen.has(key))continue;seen.add(key);
   assert.ok(s.ticks<=c.limit);assert.ok(new Set(s.arrived).size===s.arrived.length);
   if(s.phase!=="active"){
      if(s.phase==="won"){wins++;assert.equal(s.arrived.length,c.trains.length);}else losses.set(s.last.kind,(losses.get(s.last.kind)||0)+1);
      assert.strictEqual(r.tick(s),s);assert.strictEqual(r.pause(s),s);for(const id of Object.keys(s.switches))assert.strictEqual(r.toggle(s,id),s);continue;
   }
   assert.ok(new Set(s.trains.map(t=>t.position)).size===s.trains.length);
   assert.ok(s.trains.every(t=>c.nodes.some(n=>n.id===t.position)));
   const before=JSON.stringify(s),expected=oracle(s,c),next=r.tick(s);assert.deepEqual(next,expected);assert.equal(JSON.stringify(s),before);q.push(next);transitions++;
   const paused=r.pause(s);assert.equal(paused.phase,"paused");assert.strictEqual(r.tick(paused),paused);assert.deepEqual(r.start(paused),s);
   for(const id of Object.keys(s.switches)){const n=r.toggle(s,id);assert.equal(n.ticks,s.ticks);assert.equal(n.switches[id],s.switches[id]==="left"?"right":"left");assert.equal(JSON.stringify(s),before);q.push(n);transitions++;}
   for(const bad of ["constructor","__proto__","invalid",null])assert.strictEqual(r.toggle(s,bad),s);
 }
 assert.equal(seen.size,[11,224,878][idx]);assert.ok(wins&&losses.get("impasse"));if(idx>0)assert.ok(losses.get("collision"));
 allStates+=seen.size;allTransitions+=transitions;
 console.log(c.name,seen.size,"états",transitions,"transitions",wins,"victoires",Object.fromEntries(losses),"solution directe",won.ticks,"créneaux");
}
// Synthetic in-memory edge-swap fixture only: both trains would arrive at
// their destinations, but the shared physical segment takes priority.
const fake={entry:"X",limit:5,nodes:[{id:"A"},{id:"B"}],edges:[["A","B"],["B","A"]],switches:{},trains:[]};
r.scenarios.push(fake);
try{let s={...r.start(r.ready(3)),trains:[{id:"T1",position:"A",destination:"B",previous:null},{id:"T2",position:"B",destination:"A",previous:null}]};s=r.tick(s);assert.equal(s.last.kind,"collision");assert.equal(s.last.edge,"A-B");assert.deepEqual(s.arrived,[]);}finally{r.scenarios.pop();}
let sameDestination={...r.start(r.ready(0)),trains:[{id:"T1",position:"J",destination:"N"},{id:"T2",position:"J",destination:"N"}]};assert.equal(r.tick(sameDestination).last.kind,"collision");
let badNode={...r.start(r.ready(0)),trains:[{id:"T1",position:"NUL",destination:"N"}]};assert.equal(r.tick(badNode).last.kind,"impasse");
let timeout={...r.start(r.ready(0)),ticks:r.scenarios[0].limit-1,trains:[]};assert.equal(r.tick(timeout).last.kind,"timeout");
console.log("Total",allStates,"états /",allTransitions,"transitions ; impasses, convergences réelles, collision sur segment avant arrivée, pause et limites OK");
