"use strict";
const assert=require("node:assert/strict"),R=require("../studio/games/cuisine-en-cadence/rules.js");
const recipes=[[[0,1],[1,2],[2,1]],[[1,2],[0,1],[2,1]],[[0,2],[2,1]],[[0,1],[1,1],[2,2]]];
const orders=[
[[0,0,5],[2,0,6],[1,2,8]],
[[3,0,6],[0,0,7],[1,1,7],[2,3,10],[3,4,12]],
[[1,0,5],[0,0,6],[3,1,8],[2,2,9],[1,4,10],[3,5,12]]];
const winPlans=[
[[0,null,null],[null,0,null],[null,null,null],[1,2,null],[null,null,0],[2,null,1],[null,null,2]],
[[0,null,null],[null,0,null],[null,2,null],[1,null,0],[2,1,null],[4,null,2],[null,4,1],[3,null,4],[null,null,null],[null,null,3]],
[[null,0,null],[1,null,null],[0,1,null],[2,null,0],[3,2,1],[null,4,2],[5,null,null],[4,null,3],[null,5,4],[null,null,5],[null,null,null]]];
// Independent station eligibility and a simultaneous-end-of-tick oracle.
function available(s,i){
 const o=orders[s.index][i],chain=o&&recipes[o[0]],step=chain&&chain[s.progress[i]];
 if(s.status!=="playing"||!step||s.tick<o[1]||s.servedAt[i]!==null||s.running.some(x=>x&&x.order===i)||s.running[step[0]])return null;
 return {station:step[0],duration:step[1]};
}
function choices(s){
 const sets=[[null],[null],[null]];
 for(let i=0;i<orders[s.index].length;i++){const a=available(s,i);if(a)sets[a.station].push(i);}
 const choices=[];for(let i of sets[0])for(let j of sets[1])for(let k of sets[2])choices.push([i,j,k]);return choices;
}
function oracle(s,plan){
 const tick=s.tick+1,done=s.progress.slice(),finish=s.servedAt.slice(),run=[];
 for(let station=0;station<3;station++){
  const work=s.running[station],i=work?work.order:plan[station];
  if(i===null){run.push(null);continue;}
  const remaining=work?work.left-1:available(s,i).duration-1;
  if(remaining>0){run.push({order:i,left:remaining});continue;}
  run.push(null);done[i]++;
  if(done[i]===recipes[orders[s.index][i][0]].length)finish[i]=tick;
 }
 const late=[];for(let i=0;i<finish.length;i++)if(finish[i]===null&&tick>=orders[s.index][i][2])late.push(i);
 return {index:s.index,tick,progress:done,servedAt:finish,running:run,planned:[null,null,null],status:late.length?"lost":finish.every(x=>x!==null)?"won":"playing",late};
}
let states=0,transitions=0,maxParallel=0;
const minimal=[],winRatios=[];
for(let i=0;i<3;i++){
 const start=R.start(i);assert.deepEqual(R.missions[i].orders,orders[i]);
 assert.deepEqual(R.recipes.map(r=>r.steps),recipes);
 const search=[{state:start,path:[]}], visited=new Set([JSON.stringify(start)]);let shortest=null;
 for(let cursor=0;cursor<search.length;cursor++){
  const {state,path}=search[cursor];
  if(state.status==="won"){shortest=path;break;}
  if(state.status!=="playing")continue;
  for(const plan of choices(state)){
   const next=oracle(state,plan),key=JSON.stringify(next);
   if(!visited.has(key)){visited.add(key);search.push({state:next,path:[...path,plan]});}
  }
 }
 assert(shortest&&shortest.length<=winPlans[i].length);
 minimal.push(shortest.length);
 let oracleSolved=start;
 for(const plan of shortest){
  for(const order of plan)if(order!==null)oracleSolved=R.schedule(oracleSolved,order);
  assert.deepEqual(oracleSolved.planned,plan);
  oracleSolved=R.advance(oracleSolved);
 }
 assert.equal(oracleSolved.status,"won");
 console.log(R.missions[i].name,"minimum",shortest.length,"pulsations",JSON.stringify(shortest));
 let solved=start;for(const plan of winPlans[i]){for(const n of plan)if(n!==null)solved=R.schedule(solved,n);assert.deepEqual(solved.planned,plan);solved=R.advance(solved);}
 assert.equal(solved.status,"won");
 let q=[start],seen=new Set(),won=0,lost=0;
 while(q.length){const s=q.pop(),key=JSON.stringify(s);if(seen.has(key))continue;seen.add(key);states++;
  if(s.status!=="playing"){if(s.status==="won"){won++;assert(s.servedAt.every((x,j)=>x<=orders[i][j][2]));}else{lost++;assert(s.late.length);assert(s.late.every(j=>s.tick>=orders[i][j][2]&&s.servedAt[j]===null));}
   assert.equal(R.advance(s),s);assert.equal(R.schedule(s,0),s);assert.equal(R.cancel(s,0),s);continue;}
  const runs=s.running.filter(Boolean);assert.equal(new Set(runs.map(r=>r.order)).size,runs.length);
  assert.deepEqual(R.choices(s),choices(s));
  for(let n=0;n<orders[i].length;n++){assert.deepEqual(R.ready(s,n),available(s,n));const ready=available(s,n);if(ready){const planned=R.schedule(s,n);assert.equal(planned.planned[ready.station],n);assert.deepEqual(R.schedule(planned,n),s);assert.deepEqual(R.cancel(planned,ready.station),s);}else assert.equal(R.schedule(s,n),s);}
  for(const plan of R.choices(s)){const out=R.advance({...s,planned:plan});assert.deepEqual(out,oracle(s,plan));transitions++;maxParallel=Math.max(maxParallel,runs.length+plan.filter(n=>n!==null).length);q.push(out);}
 }
 assert(won&&lost);winRatios.push(won/(won+lost));console.log(R.missions[i].name,seen.size,won,lost);
}
assert.equal(maxParallel,3);assert.throws(()=>R.start(4));
assert(minimal[0]<minimal[1]&&minimal[1]<minimal[2]);
assert(winRatios[0]>winRatios[1]&&winRatios[1]>winRatios[2]);
for(const i of [-1,3,1.5,"0",null,undefined,NaN,{},[]]){
 const s=R.start(0);assert.equal(R.ready(s,i),null);assert.equal(R.schedule(s,i),s);
}
for(const st of [-1,3,"0",null,NaN]){const s=R.start(0);assert.equal(R.cancel(s,st),s);}

let s=R.start(0),replaced=R.schedule(R.schedule(s,0),1);
assert.deepEqual(replaced.planned,[1,null,null]);
assert.equal(replaced.tick,0);
assert.deepEqual(R.cancel(replaced,0),s); // planning is reversible without time
assert.equal(R.schedule(s,2),s); // future order
let running=R.advance(replaced);
assert.equal(running.tick,1);
assert.equal(running.running[0].order,1);
assert.equal(running.running[0].left,1);
assert.equal(R.cancel(running,0),running);
assert.equal(R.schedule(running,0),running); // no interruption
assert.deepEqual(running.planned,[null,null,null]);
running=R.advance(running);
assert.equal(running.progress[1],1);
assert.equal(running.running[0],null);
assert.equal(R.ready(running,1).station,2);
assert.equal(R.ready(running,2).station,1); // arrived at tick 2, not earlier
// A command finishing exactly at its due tick counts as served, not late.
let onTime=R.start(0);
for(const plan of winPlans[0]){for(const n of plan)if(n!==null)onTime=R.schedule(onTime,n);onTime=R.advance(onTime);}
assert.equal(onTime.status,"won");
assert.equal(onTime.servedAt[0],5);
assert.equal(onTime.servedAt[1],6);
assert.equal(onTime.servedAt[2],7);

console.log(states,"états et",transitions,"transitions indépendantes; échéances, ordonnancement simultané et trois services solubles.");
