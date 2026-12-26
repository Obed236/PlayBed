"use strict";
const assert=require("node:assert/strict");
const api=require("../studio/games/brume-et-boussole/rules.js");

// Separate arithmetic oracle. Enumerate every complete decision sequence,
// regardless of whether it ends early, and every live prefix to verify
// previews, terminal enforcement, undo and recovery from doomed routes.
const outside=v=>v<1||v>9;
function step(voyage,night,gauges,choice){
  const next=voyage.nights[night].choices[choice].delta.map((d,i)=>d+gauges[i]);
  const unsafe=next.flatMap((v,i)=>outside(v)?[i]:[]);
  return {gauges:next,night:night+1,status:unsafe.length?"lost":night===9?"won":"playing",unsafe};
}
function oracle(voyage,choices){
  let s={gauges:[...voyage.start],night:0,status:"playing"};
  for(const choice of choices){if(s.status!=="playing")break;s=step(voyage,s.night,s.gauges,choice);}
  return s;
}
function suffix(voyage,night,gauges){
  if(gauges.some(outside))return false;
  const n=10-night;
  for(let mask=0;mask<2**n;mask++){
    let g=[...gauges],valid=true;
    for(let i=0;i<n;i++){
      const delta=voyage.nights[night+i].choices[(mask>>i)&1].delta;
      g=g.map((v,j)=>v+delta[j]);
      if(g.some(outside)){valid=false;break;}
    }
    if(valid)return true;
  }
  return false;
}
assert.equal(api.voyages.length,3);
for(const value of [-1,3,NaN,0.5,"0"])assert.throws(()=>api.start(value),RangeError);
let total=0,totalPrefixes=0,totalDoomed=0,totalImmediate=0;
for(const [index,voyage] of api.voyages.entries()){
  assert.equal(voyage.nights.length,10);
  const first=api.start(index);assert.strictEqual(api.undo(first),first);
  assert.ok(api.canComplete(first));
  let wins=0;
  for(let mask=0;mask<1024;mask++){
    const choices=Array.from({length:10},(_,i)=>(mask>>i)&1);
    const expected=oracle(voyage,choices);
    let s=api.start(index);
    for(const choice of choices){if(s.status!=="playing")break;s=api.choose(s,choice).state;}
    assert.equal(s.status,expected.status);assert.deepEqual(s.gauges,expected.gauges);assert.equal(s.night,expected.night);
    if(expected.status==="won"){wins++;assert.equal(s.night,10);assert.ok(s.gauges.every(v=>!outside(v)));}
    else assert.ok(s.gauges.some(outside));
    total++;
  }
  assert.equal(wins,[285,223,226][index]); // preserve original balance.
  for(const choice of [0,1])assert.equal(oracle(voyage,Array(10).fill(choice)).status,"lost");
  let doomed=0,immediate=0,prefixes=0;
  const queue=[first];
  while(queue.length){
    const s=queue.pop();prefixes++;
    assert.equal(s.history.length,s.night);
    if(s.status!=="playing"){
      for(const choice of [0,1]){assert.equal(api.preview(s,choice),null);assert.strictEqual(api.choose(s,choice).state,s);}
      assert.equal(api.canComplete(s),s.status==="won");
      assert.equal(api.undo(s).status,"playing");
      continue;
    }
    for(const bad of [-1,2,"0",NaN,null,0.5]){assert.strictEqual(api.choose(s,bad).state,s);assert.equal(api.preview(s,bad),null);}
    const expectedViable=suffix(voyage,s.night,s.gauges);
    assert.equal(api.canComplete(s),expectedViable);
    if(!expectedViable){
      doomed++;
      // A poor earlier choice is never an unrecoverable trap: undo
      // reaches at least one state with a valid continuation.
      let back=s;
      while(back.history.length&&!api.canComplete(back))back=api.undo(back);
      assert.ok(api.canComplete(back));
    }
    const p0=api.preview(s,0),p1=api.preview(s,1);
    if(p0.unsafe.length&&p1.unsafe.length)immediate++;
    for(const choice of [0,1]){
      const before=JSON.stringify(s),expected=step(voyage,s.night,s.gauges,choice);
      const p=api.preview(s,choice);assert.deepEqual(p,{gauges:expected.gauges,unsafe:expected.unsafe});
      const out=api.choose(s,choice);
      assert.equal(JSON.stringify(s),before);
      assert.equal(out.reason,"chosen");assert.deepEqual(out.state.gauges,expected.gauges);
      assert.equal(out.state.night,expected.night);assert.equal(out.state.status,expected.status);
      assert.deepEqual(api.undo(out.state),s);
      queue.push(out.state);
    }
  }
  totalPrefixes+=prefixes;totalDoomed+=doomed;totalImmediate+=immediate;
  console.log("Traversée",index+1,":",wins,"victoires sur 1024 parcours,",prefixes,"préfixes,",doomed,"impasses récupérables,",immediate,"doubles choix dangereux");
}
assert.equal(total,3072);
assert.equal(totalDoomed,31);
assert.equal(totalImmediate,23);
console.log("Total",total,"parcours complets,",totalPrefixes,"préfixes ; 31 impasses détectées et récupérables par annulation.");
