"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/balancier-acier/rules.js");
const expected=[{wins:1634,losses:9019,states:10340,doomed:1690},{wins:140,losses:1303,states:2061,doomed:335},{wins:123,losses:4102,states:5899,doomed:1612}];
// Independent recurrence, using integer division toward zero and physical
// torque before integrating angular velocity. Count complete terminal paths,
// not levels or unique state hashes presented as extra games.
function oracle(course,s,action){
  const n=s.weight+course.shift*action;
  const w=n>4?4:n< -4?-4:n;
  const half=s.velocity<0?-Math.floor(-s.velocity/2):Math.floor(s.velocity/2);
  const correction=s.angle<0?-Math.floor(-s.angle/3):Math.floor(s.angle/3);
  const velocity=half+course.loads[s.tick]+2*w-correction;
  const angle=s.angle+velocity,stable=Math.abs(angle)<=3&&Math.abs(velocity)<=3;
  const additional=Math.abs(angle)>2?Math.abs(angle)-2:0;
  const stress=s.stress+additional+(s.course===2&&Math.abs(velocity)>1?Math.abs(velocity)-1:0);
  let status="playing",reason="";
  if(Math.abs(angle)>11){status="lost";reason="La poutre a basculé.";}
  else if(stress>course.limit){status="lost";reason="Les charges ont subi trop de secousses.";}
  else if(course.gates.includes(s.tick)&&!stable){status="lost";reason="Le contrôle exige une poutre stable.";}
  else if(s.tick+1===course.loads.length){status="won";reason="Toutes les charges sont arrivées.";}
  return {course:s.course,tick:s.tick+1,weight:w,angle,velocity,stress,quality:s.quality+Number(stable),status,reason};
}
assert.equal(R.courses.length,3);
let allStates=0,allTransitions=0;
for(let i=0;i<3;i++){
  const course=R.courses[i],first=R.create(i),memo=new Map(),reasons=new Set();
  assert.ok(R.canFinish(first));assert.deepEqual(R.create(i),first);
  let doomed=0;
  function visit(s){
    const key=JSON.stringify(s);
    if(memo.has(key))return memo.get(key);
    let count;
    if(s.status!=="playing"){
      assert.equal(R.canFinish(s),s.status==="won");
      for(const a of [-1,0,1])assert.strictEqual(R.step(s,a),s);
      if(s.status==="lost")reasons.add(s.reason);
      else assert.equal(s.tick,course.loads.length);
      count={wins:Number(s.status==="won"),losses:Number(s.status==="lost")};
    }else{
      assert.ok(s.stress<=course.limit);
      assert.ok(Math.abs(s.angle)<=11);
      assert.ok(s.weight>=-4&&s.weight<=4);
      assert.ok(s.quality>=0&&s.quality<=s.tick);
      for(const a of [-2,2,"0",NaN,null,undefined])assert.strictEqual(R.step(s,a),s);
      count={wins:0,losses:0};
      for(const a of [-1,0,1]){
        const before=JSON.stringify(s),next=oracle(course,s,a);
        assert.deepEqual(R.step(s,a),next);
        assert.equal(JSON.stringify(s),before);
        const child=visit(next);count.wins+=child.wins;count.losses+=child.losses;allTransitions++;
      }
      assert.equal(R.canFinish(s),count.wins>0);
      if(!count.wins)doomed++;
    }
    memo.set(key,count);return count;
  }
  const paths=visit(first);
  assert.deepEqual({...paths,states:memo.size,doomed},expected[i]);
  assert.equal(reasons.size,3);
  for(const a of [-1,0,1]){
    let s=R.create(i);while(s.status==="playing")s=R.step(s,a);
    assert.equal(s.status,"lost","repeating one input may not win");
  }
  allStates+=memo.size;
  console.log(course.name,memo.size,"states",paths.wins,"winning routes",paths.losses,"losing routes",doomed,"doomed states detected");
}
assert.equal(allStates,18300);assert.equal(allTransitions,19620);
console.log(allStates,"states and",allTransitions,"transitions independently verified, all 3 loss modes and balance confirmed.");
