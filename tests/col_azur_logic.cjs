"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/col-azur/rules.js");
const slopes=[[0,1,1,-1,0,1,-1,-1,0,1,0,1],[1,0,-1,1,0,-1,1,1,-1,0,1,0],[0,-1,1,1,0,1,-1,0,1,-1,0,1]];
const gains=[[9,10,11],[5,7,10],[2,5,10]], costs=[-3,1,4];
function oracle(s,gear){
 if(gear<0||gear>2||s.turn===12||s.riders[0].e<costs[gear])return null;
 const slope=slopes[s.course][s.turn];
 let choices=[gear];
 for(const i of [1,2]){
  const e=s.riders[i].e;
  if(e>=4&&(s.turn>=10||slope===1||(i===2&&e>=8&&slope===0)))choices.push(2);
  else if(e===0||(e<=9&&(slope<0||(slope===0&&e<4))))choices.push(0);
  else choices.push(1);
 }
 const meters=s.riders.map((r,i)=>{
  const d=s.riders.some(v=>v.m-r.m===1||v.m-r.m===2);
  return gains[slope+1][choices[i]]+(d&&choices[i]!==2?1:0);
 });
 return {course:s.course,turn:s.turn+1,riders:s.riders.map((r,i)=>({m:r.m+meters[i],e:Math.min(12,r.e-costs[choices[i]])}))};
}
for(const bad of [null,-1,3,1.2,"1",NaN])assert.equal(r.ride(r.start(),bad),null);
for(const bad of [-1,3,"1"])assert.equal(r.start(bad),null);
const sample={course:0,turn:0,riders:[{m:10,e:11},{m:12,e:1},{m:13,e:10}]};
assert.equal(r.gain(sample,0,0),6);assert.equal(r.gain(sample,0,1),8);assert.equal(r.gain(sample,0,2),10);
assert.equal(r.ride(sample,0).riders[0].e,12);
assert.equal(sample.riders[0].e,11);
let checked=0;
for(let c=0;c<3;c++){
 const outcomes={win:0,loss:0,tie:0};
 // Memoize equivalent states, while visiting every legal decision edge.
 const seen=new Set();
 function visit(s){
  const key=JSON.stringify(s);
  if(seen.has(key))return;
  seen.add(key);
  if(s.turn===12){
   const [a,b,z]=s.riders.map(x=>x.m);
   const answer=a>Math.max(b,z)?"win":a===Math.max(b,z)?"tie":"loss";
   assert.equal(r.result(s),answer);outcomes[answer]++;
  }else{
   assert.equal(r.result(s),null);
  }
  for(let gear=0;gear<3;gear++){
   const next=r.ride(s,gear);
   assert.deepEqual(next,oracle(s,gear));
   if(!next)continue;
   checked++;
   for(let i=0;i<3;i++){assert(next.riders[i].m>s.riders[i].m);assert(next.riders[i].e>=0&&next.riders[i].e<=12);}
   visit(next);
  }
 }
 visit(r.start(c));
 assert(outcomes.win>0&&outcomes.tie>0&&outcomes.loss>0);
 console.log("Parcours",c+1,seen.size,"états distincts",outcomes);
}
console.log("Col Azur: "+checked+" transitions légales validées contre oracle indépendant.");
