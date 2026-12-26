"use strict";
const assert=require("node:assert/strict");
const api=require("../studio/games/coffre-des-archivistes/rules.js");

// Independent truth-table oracle, using sets and a separate predicate for
// truthfulness. Every (culprit, liar) pair must establish exactly one false
// statement from the declared liar. Also validate the actual accusation API.
const truth=(claim,c,l)=>{
  const members=new Set([claim.a,claim.b]);
  switch(claim.kind){
    case "culprit_is":return c===claim.a;
    case "culprit_not":return c!==claim.a;
    case "liar_is":return l===claim.a;
    case "liar_not":return l!==claim.a;
    case "culprit_in":return members.has(c);
    case "culprit_not_in":return !members.has(c);
    case "same":return c===l;
    case "different":return c!==l;
    default:throw Error("Prédicat inconnu "+claim.kind);
  }
};
const select=(s,c,l)=>api.choose(api.choose(s,"culprit",c).state,"liar",l).state;
const expected=[[2,0],[4,1],[0,3],[3,3],[1,4],[4,2]];
let pairs=0,comparisons=0;
assert.equal(api.people.length,5);assert.equal(new Set(api.people).size,5);assert.equal(api.cases.length,6);
for(const [index,affair] of api.cases.entries()){
  assert.equal(affair.claims.length,5);
  for(const claim of affair.claims){
    assert.ok(api.claimText(claim).length>5);
    assert.ok(!api.claimText(claim).includes("undefined"));
    for(const field of ["a","b"])if(claim[field]!==undefined)assert.ok(Number.isInteger(claim[field])&&claim[field]>=0&&claim[field]<5);
  }
  const solutions=[];
  for(let c=0;c<5;c++)for(let l=0;l<5;l++){
    const falses=[];
    for(const [speaker,claim] of affair.claims.entries()){
      const independent=truth(claim,c,l);
      assert.equal(api.claimTruth(claim,c,l),independent);
      if(!independent)falses.push(speaker);comparisons++;
    }
    const valid=falses.length===1&&falses[0]===l;
    if(valid)solutions.push({culprit:c,liar:l});
    const state=select(api.start(index),c,l),before=JSON.stringify(state);
    const result=api.accuse(state);
    assert.equal(JSON.stringify(state),before);
    assert.equal(result.reason,valid?"won":"wrong");
    assert.equal(result.state.attempts,valid?3:2);
    assert.equal(result.state.status,valid?"won":"playing");
    if(valid){
      assert.strictEqual(api.undo(result.state),result.state);
      assert.strictEqual(api.accuse(result.state).state,result.state);
      assert.strictEqual(api.choose(result.state,"culprit",(c+1)%5).state,result.state);
    }else{
      assert.deepEqual(result.state.rejected,[{culprit:c,liar:l}]);
      assert.equal(api.alreadyRejected(result.state),true);
      assert.equal(api.accuse(result.state).reason,"duplicate");
      assert.strictEqual(api.accuse(result.state).state,result.state);
    }
    pairs++;
  }
  assert.deepEqual(solutions,[{culprit:expected[index][0],liar:expected[index][1]}]);
  assert.deepEqual(api.solutions(index),solutions);
  assert.deepEqual(solutions,[{culprit:affair.culprit,liar:affair.liar}]);
  console.log("Affaire",index+1,": solution unique",api.people[affair.culprit],"/",api.people[affair.liar],"sur 25 couples.");
}
assert.equal(pairs,150);assert.equal(comparisons,750);

// Selection refusal, reversible history, different false accusations,
// duplicates, no refund from undo, and no playing state with zero attempts.
let s=api.start();
assert.strictEqual(api.undo(s),s);
assert.equal(api.accuse(s).reason,"incomplete");
for(const v of [-1,5,0.5,"0",NaN,null])assert.strictEqual(api.choose(s,"culprit",v).state,s);
assert.strictEqual(api.choose(s,"judge",0).state,s);
let selected=api.choose(s,"culprit",0).state;
assert.equal(api.accuse(selected).reason,"incomplete");
assert.strictEqual(api.choose(selected,"culprit",0).state,selected);
assert.deepEqual(api.undo(selected),s);
s=select(s,0,1);
s=api.accuse(s).state;assert.equal(s.attempts,2);
assert.strictEqual(api.accuse(s).state,s);
const back=api.undo(s);assert.equal(back.attempts,2);assert.equal(back.liar,null);
assert.deepEqual(back.rejected,[{culprit:0,liar:1}]);
s=api.choose(back,"liar",2).state;
s=api.accuse(s).state;assert.equal(s.attempts,1);
s=api.choose(s,"liar",3).state;
s=api.accuse(s).state;assert.equal(s.status,"lost");assert.equal(s.attempts,0);
assert.strictEqual(api.undo(s),s);
assert.strictEqual(api.choose(s,"culprit",2).state,s);
assert.strictEqual(api.accuse(s).state,s);
assert.deepEqual(api.start(0).rejected,[]);
assert.equal(api.start(0).attempts,3);
for(const v of [-1,6,"0",NaN])assert.throws(()=>api.start(v),RangeError);
console.log("150 couples, 750 déclarations comparées, 6 solutions uniques ; refus, doublons, historique et limite de 3 essais vérifiés.");
