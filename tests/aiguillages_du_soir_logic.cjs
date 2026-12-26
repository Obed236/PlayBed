"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/aiguillages-du-soir/rules.js");

assert.equal(r.scenarios.length,3);
for(const bad of [-1,3,1.5,"1",NaN]){
  assert.deepEqual(r.select(r.ready(0),bad),r.ready(0));
}
assert.deepEqual(r.tick(r.ready(0)),r.ready(0));
function key(s){return JSON.stringify({ticks:s.ticks,trains:s.trains.map(t=>[t.id,t.position]),switches:s.switches,arrived:s.arrived});}
function solve(index){
  let start=r.start(r.ready(index));
  const queue=[{state:start,path:[]}],seen=new Set([key(start)]);
  const level=r.scenarios[index];
  const switchIds=Object.keys(level.switches);
  while(queue.length){
    const current=queue.shift(),s=current.state;
    if(s.phase==="won")return current.path;
    if(s.phase==="lost")continue;
    for(const id of switchIds){
      const next=r.toggle(s,id);
      if(next!==s){
        const k=key(next);
        if(!seen.has(k)){seen.add(k);queue.push({state:next,path:[...current.path,{type:"toggle",id}]});}
      }
    }
    const next=r.tick(s),k=key(next);
    if(!seen.has(k)){seen.add(k);queue.push({state:next,path:[...current.path,{type:"tick"}]});}
  }
  throw new Error("No deterministic solution for scenario "+index);
}
const solutions=[];
for(let index=0;index<3;index++){
  const path=solve(index);
  let s=r.start(r.ready(index));
  for(const step of path){
    s=step.type==="toggle"?r.toggle(s,step.id):r.tick(s);
  }
  assert.equal(s.phase,"won");
  assert.equal(s.arrived.length,r.scenarios[index].trains.length);
  solutions.push(path.length);
  s=r.pause(s);assert.equal(s.phase,"won");
  assert.deepEqual(r.start(r.ready(index)),r.start(r.ready(index)));
}
console.log("Aiguillages",solutions,"three scenarios solved by deterministic oracle",solutions);

let collision=r.start(r.ready(0));
collision={...collision,trains:[
  {id:"T1",name:"A",destination:"N",position:"J",previous:"G"},
  {id:"T2",name:"B",destination:"N",position:"J",previous:"G"}
]};
collision=r.tick(collision);
assert.equal(collision.phase,"lost");
assert.equal(collision.last.kind,"collision");

let impasse=r.start(r.ready(0));
impasse={...impasse,trains:[
  {id:"T1",name:"A",destination:"N",position:"NUL",previous:null}
]};
impasse=r.tick(impasse);
assert.equal(impasse.phase,"lost");
assert.equal(impasse.last.kind,"impasse");

console.log("Collision and impasse guards OK");
