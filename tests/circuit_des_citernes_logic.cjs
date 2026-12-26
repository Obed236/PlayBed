"use strict";
const assert=require("node:assert/strict");
const A=require("../studio/games/circuit-des-citernes/rules.js");
// Independent fixtures and explicit directed-edge oracle. Each transfer
// is simulated one litre at a time; no min formula or reversal mask.
const fixtures=[
 [[5,6,5],[0,3,5],[0,6,2],2,[[0,1,3],[2,0,3]],[1,0]],
 [[4,4,4],[1,4,0],[3,1,1],3,[[0,2,3],[0,1,2],[1,2,4]],[0,2,0]],
 [[4,6,4],[4,2,3],[2,4,3],4,[[0,2,1],[1,2,2],[1,0,3]],[0,2,2,0]],
 [[5,3,8,8],[2,3,2,2],[1,2,4,2],5,[[2,0,2],[1,2,1],[2,3,1]],[2,0,0,1,2]],
 [[6,3,4,8],[4,0,4,3],[4,2,3,2],6,[[3,0,2],[2,0,2],[2,1,2],[0,1,2]],[2,3,3,0,2,3]],
 [[4,3,3,3],[3,3,1,2],[2,3,2,2],7,[[0,1,3],[2,1,2],[2,0,4],[0,3,4],[1,3,2]],[2,2,3,3,2,4,0]],
 [[3,8,8,7],[0,6,1,0],[1,4,1,1],8,[[2,0,4],[1,0,1],[2,1,2],[0,3,3],[3,1,2]],[1,2,2,3,0,1,0,1]],
 [[5,5,4,3],[2,3,2,2],[4,1,2,2],9,[[3,1,3],[0,3,1],[2,3,2],[2,0,3],[0,1,1],[2,1,1]],[2,2,1,2,3,2,0,0,1]],
];
const total=vs=>vs.reduce((a,b)=>a+b,0);
const goal=(v,t)=>v.length===t.length&&v.every((x,i)=>x===t[i]);
const oracleKey=o=>o.volumes.join(",")+"|"+o.edges.map(e=>e.join(":")).join(";");
const init=(volumes,edges)=>({volumes:[...volumes],edges:edges.map(e=>[...e])});
function simulate(o,id,capacity){
  const [from,to,limit]=o.edges[id],volumes=[...o.volumes];let transferred=0;
  while(transferred<limit&&volumes[from]>0&&volumes[to]<capacity[to]){
    volumes[from]--;volumes[to]++;transferred++;
  }
  const edges=o.edges.map((e,i)=>i===id&&transferred?[e[1],e[0],e[2]]:[...e]);
  return {id,from,to,limit,amount:transferred,volumes,edges,
    blocked:transferred?null:o.volumes[from]===0?"empty":"full"};
}
function bfs(o,capacity,target){
  const queue=[{o,d:0}],seen=new Set([oracleKey(o)]),volumes=new Set([o.volumes.join(",")]),usable=new Set();
  let shortest=Infinity,transitions=0;
  for(let at=0;at<queue.length;at++){
    const {o,d}=queue[at];
    if(goal(o.volumes,target))shortest=Math.min(shortest,d);
    for(let id=0;id<o.edges.length;id++){
      const n=simulate(o,id,capacity);if(!n.amount)continue;
      usable.add(id);transitions++;const key=oracleKey(n);
      volumes.add(n.volumes.join(","));
      if(!seen.has(key)){seen.add(key);queue.push({o:n,d:d+1});}
    }
  }
  return {states:seen.size,volumes:volumes.size,shortest,usable:usable.size,transitions};
}
let allStates=0,allTransitions=0,engineStates=0,engineTransitions=0,winning=0,losing=0,blocked=0;
function compare(s,o,c,t,edges,budget){
  assert.deepEqual(s.volumes,o.volumes);assert.equal(total(s.volumes),total(c.initial));
  assert(s.volumes.every((x,i)=>Number.isInteger(x)&&x>=0&&x<=c.capacity[i]));
  assert.deepEqual(s.reversed,edges.map(([a,b],i)=>o.edges[i][0]===b&&o.edges[i][1]===a));
  assert.deepEqual(A.progress(s),{correct:s.volumes.filter((v,i)=>v===t[i]).length,total:t.length,remaining:budget-s.moves,water:total(c.initial)});
  const moves=[];
  for(let id=0;id<o.edges.length;id++){
    const n=simulate(o,id,c.capacity),view={id,from:n.from,to:n.to,limit:n.limit,amount:n.amount,blocked:n.blocked};
    assert.deepEqual(A.view(s,id),view);
    if(n.amount&&s.status==="playing")moves.push(view);
  }
  assert.deepEqual(A.legalMoves(s),moves);
}
function bounded(initial,oracle,c,t,edges,budget){
  const queue=[{s:initial,o:oracle}],seen=new Set();
  for(let at=0;at<queue.length;at++){
    const {s,o}=queue[at],key=oracleKey(o)+"|"+s.moves;
    if(seen.has(key))continue;seen.add(key);engineStates++;
    compare(s,o,c,t,edges,budget);
    for(let id=0;id<edges.length;id++){
      const prev=JSON.stringify(s),expected=simulate(o,id,c.capacity),action=A.open(s,id);
      assert.equal(JSON.stringify(s),prev);
      if(!expected.amount||s.status!=="playing"){
        assert.equal(action.state,s);assert.equal(action.reason,"refused");blocked++;continue;
      }
      const n=action.state;
      const status=goal(expected.volumes,t)?"won":s.moves+1===budget?"lost":"playing";
      assert.equal(n.status,status);assert.equal(n.moves,s.moves+1);
      assert.equal(n.reversed.filter((v,i)=>v!==s.reversed[i]).length,1);
      assert.equal(n.reversed[id],!s.reversed[id]);assert.equal(n.last.amount,expected.amount);
      compare(n,expected,c,t,edges,budget);
      assert.deepEqual(A.undo(n).state,s);
      engineTransitions++;
      if(status==="won")winning++;
      if(status==="lost")losing++;
      queue.push({s:n,o:expected});
    }
  }
}
assert.equal(A.levels.length,8);
fixtures.forEach(([capacity,initial,target,budget,edges,witness],index)=>{
  const l=A.levels[index];
  assert.deepEqual([l.capacity,l.initial,l.target,l.budget,l.valves.map(e=>[e.from,e.to,e.limit])],
    [capacity,initial,target,budget,edges]);
  assert.equal(total(initial),total(target));assert(!goal(initial,target));
  const o=init(initial,edges),s=A.start(index),proof=bfs(o,capacity,target);
  assert.equal(proof.shortest,budget,"budget must be the shortest possible exact volume target");
  assert.equal(proof.usable,edges.length,"no permanently idle valve");
  allStates+=proof.states;allTransitions+=proof.transitions;
  for(const id of [-1,.5,"1",edges.length,NaN,null]){
    assert.equal(A.view(s,id),null);assert.equal(A.open(s,id).state,s);
  }
  assert.equal(A.undo(s).state,s);
  bounded(s,o,l,target,edges,budget);
  let current=s;
  for(const id of witness){const action=A.open(current,id);assert.notEqual(action.reason,"refused");current=action.state;}
  assert.equal(current.status,"won");assert.deepEqual(current.volumes,target);assert.equal(current.moves,budget);
  if(index>=2)assert(new Set(witness).size<witness.length,"later witness uses a reversed valve");
  while(current.history.length)current=A.undo(current).state;
  assert.deepEqual(current,s);
  console.log(l.name+": "+proof.states+" états, "+proof.volumes+" distributions, minimum "+proof.shortest+" coups.");
});
assert(winning>0&&losing>0&&blocked>0);
assert.throws(()=>A.start(-1),RangeError);assert.throws(()=>A.start(8),RangeError);
console.log("Citernes : "+allStates+" états et "+allTransitions+" transitions oracle, "+engineStates+" états bornés / "+engineTransitions+" transitions moteur, "+winning+" victoires, "+losing+" défaites, "+blocked+" refus.");
