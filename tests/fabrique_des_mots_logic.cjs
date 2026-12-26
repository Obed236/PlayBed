"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/fabrique-des-mots/rules.js");

// Editorially verified intended words, spellings and exact fragments.
// Alternatives may form actual unrelated French words: the definition, not
// a finite pretend dictionary, is the semantic discriminator.
const expected=[
  ["invisiblement",["in","visible","ment"]],
  ["incroyable",["in","croy","able"]],
  ["surveillance",["sur","veill","ance"]],
  ["recommencer",["re","commenc","er"]],
  ["débranchement",["dé","branch","ement"]],
  ["préchauffage",["pré","chauff","age"]],
  ["international",["inter","nation","al"]],
  ["multicolore",["multi","color","e"]]
];
assert.deepEqual(api.levels.map(l=>[l.target,l.parts]),expected);
function seeded(seed) {
  let n=seed>>>0;
  return ()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/2**32);
}
function assemble(state,parts) {
  parts.forEach((part,slot)=>{
    if(state.chosen[slot]===part) return;
    const outcome=api.choose(state,slot,part);
    assert.equal(outcome.reason,"chosen");
    assert.equal(outcome.state.chosen[slot],part);
    state=outcome.state;
  });
  return state;
}
let combinations=0;
for(const [index,level] of api.levels.entries()) {
  assert.equal(level.parts.join(""),level.target);
  assert.equal(level.target,level.target.normalize("NFC"));
  assert.equal(level.clue,level.clue.normalize("NFC"));
  assert(level.explanation.length>20);
  level.options.forEach((options,slot)=>{
    assert.equal(options.length,4);
    assert.equal(new Set(options).size,4);
    assert(options.includes(level.parts[slot]));
  });
  // Independent exhaustive enumeration compares actual engine validation to
  // the manually reviewed intended spelling for every possible combination.
  let winners=0;
  for(const a of level.options[0]) for(const b of level.options[1]) for(const c of level.options[2]) {
    const parts=[a,b,c];
    combinations++;
    let state=assemble(api.start(index,seeded(combinations)),parts);
    assert.equal(api.word(state),parts.join(""));
    const old=JSON.stringify(state);
    const result=api.validate(state);
    const shouldWin=parts.join("")===expected[index][0];
    assert.equal(result.reason,shouldWin?"won":"wrong");
    assert.equal(result.state.attempts,shouldWin?3:2);
    assert.equal(JSON.stringify(state),old);
    if(shouldWin) {
      winners++;
      assert.equal(result.state.status,"won");
      assert.equal(api.undo(result.state),result.state);
    } else {
      assert.equal(result.state.status,"playing");
      assert.equal(api.validate(result.state).reason,"repeated");
      assert.equal(api.validate(result.state).state,result.state);
    }
  }
  assert.equal(winners,1);
  // Reject concrete near-synonyms from the answer options, while retaining
  // grammatically distinct decoys: recommencement is a noun, not the verb.
  if(index===4) assert(!level.options[2].includes("age"));
  if(index===5) assert(!level.options[2].includes("ment")&&!level.options[2].includes("e"));
  const positions=level.parts.map(()=>new Set());
  const layouts=new Set();
  for(let seed=1;seed<=500;seed++){
    const state=api.start(index,seeded(seed*9871+index));
    assert.deepEqual(state.options.map(row=>[...row].sort()),level.options.map(row=>[...row].sort()));
    state.options.forEach((row,slot)=>positions[slot].add(row.indexOf(level.parts[slot])));
    layouts.add(state.options.map(row=>row.join(",")).join("/"));
  }
  positions.forEach(seen=>assert.equal(seen.size,4));
  assert(layouts.size>400);
  console.log(`Mot ${index+1}: ${level.target}, unique parmi 64 combinaisons, positions mélangées`);
}
assert.equal(combinations,512);
let state=api.start(0,seeded(10));
assert.equal(api.validate(state).reason,"incomplete");
assert.equal(api.validate(state).state,state);
for(const [slot,part] of [[5,"in"],[-1,"in"],[0,"anti"],[1,null],[1,"visible "],[0,"IN"]]){
  assert.equal(api.choose(state,slot,part).reason,"refused");
  assert.equal(api.choose(state,slot,part).state,state);
}
assert.equal(api.undo(state),state);
// Selection / undo restores both value and hint provenance.
state=api.choose(state,0,"re").state;
assert.equal(api.choose(state,0,"re").state,state);
state=api.hint(state).state;
assert.deepEqual(state.hinted,[0]);
assert.equal(state.chosen[0],"in");
state=api.undo(state);
assert.deepEqual(state.hinted,[]);
assert.equal(state.chosen[0],"re");
state=api.undo(state);
assert.equal(state.chosen[0],null);
state=api.hint(state).state;
state=api.choose(state,0,"pré").state;
assert.deepEqual(state.hinted,[]);
state=api.undo(state);
assert.deepEqual(state.hinted,[0]);
assert.equal(state.chosen[0],"in");
for(let i=0;i<2;i++)state=api.hint(state).state;
assert.equal(api.word(state),"invisiblement");
assert.equal(api.hint(state).slot,null);
assert.equal(api.validate(state).reason,"won");
// Three distinct wrong submissions, then terminal state cannot reopen.
// Undo after a wrong (but not terminal) changes selection without restoring
// the spent attempt or forgetting the rejected word.
state=api.start(1,seeded(99));
state=assemble(state,["dé","visible","age"]);
state=api.validate(state).state;
assert.equal(state.attempts,2);
assert.equal(api.validate(state).reason,"repeated");
state=api.undo(state);
assert.equal(state.attempts,2);
state=assemble(state,["dé","visible","ance"]);
state=api.validate(state).state;
assert.equal(state.attempts,1);
state=assemble(state,["pré","visible","ance"]);
state=api.validate(state).state;
assert.equal(state.attempts,0);
assert.equal(state.status,"lost");
assert.equal(api.undo(state),state);
assert.equal(api.hint(state).state,state);
assert.equal(api.choose(state,0,"in").state,state);
assert.equal(api.validate(state).state,state);
const reset=api.start(1,seeded(99));
assert.equal(reset.attempts,3);
assert.equal(reset.status,"playing");
assert.deepEqual(reset.chosen,[null,null,null]);
assert.deepEqual(reset.rejected,[]);
assert.throws(()=>api.start(99),RangeError);
console.log("Fabrique des mots: 512 combinaisons, 4 000 mélanges, accents, indice, refus, trois échecs distincts et état terminal vérifiés.");
