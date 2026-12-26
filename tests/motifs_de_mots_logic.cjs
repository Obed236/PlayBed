"use strict";
const assert=require("node:assert/strict");
const api=require("../studio/games/motifs-de-mots/rules.js");

// Independent editorial keys: definition answer and the real second word
// with exactly the same repetition pattern. No unrestricted semantic claim.
const reviewed=[
  ["pomme","balle","12334"],
  ["papaye","tatami","121234"],
  ["kayak","radar","12321"],
  ["maman","papas","12123"],
  ["aurore","raisin","123435"],
  ["église","érable","123451"],
  ["tatou","pépin","12134"],
  ["citron","marche","123456"]
];
// Independently reviewed plausible meanings for the clue. A second word
// fits the definition but NOT the motif in every round; the learner truly
// needs both constraints. Words outside these sets were manually reviewed.
const semantic=[
  ["pomme","poire","prune","figue"],
  ["papaye","banane","orange","citron"],
  ["kayak","canoë"],
  ["maman","tante"],
  ["aurore","comète","étoile","soleil"],
  ["église","temple"],
  ["tatou","panda","koala","bison","zèbre"],
  ["citron","pomelo"]
];
function letters(word){
  const accents={"é":"e","è":"e","ê":"e","ë":"e","à":"a","â":"a","ä":"a","î":"i","ï":"i","ô":"o","ö":"o","ù":"u","û":"u","ü":"u","ç":"c","œ":"oe","æ":"ae"};
  return [...word.toLocaleLowerCase("fr")].map(c=>accents[c]||c).join("");
}
// Equality relation on all position pairs is independent of the production
// first-occurrence Map. Same digits iff same normalized letters.
function oracle(word,pattern){
  const normalized=letters(word);
  if(normalized.length!==pattern.length)return false;
  for(let i=0;i<normalized.length;i++)for(let j=0;j<normalized.length;j++){
    if((normalized[i]===normalized[j])!==(pattern[i]===pattern[j]))return false;
  }
  return true;
}
function seeded(seed){
  let n=seed>>>0;
  return ()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/2**32);
}
assert.equal(api.rounds.length,8);
let attempts=0;
for(const [index,round] of api.rounds.entries()){
  const [answer,decoy,pattern]=reviewed[index];
  assert.equal(round.answer,answer);
  assert.equal(round.pattern.join(""),pattern);
  assert.equal(round.options.length,6);
  assert.equal(new Set(round.options.map(letters)).size,6);
  assert.equal(round.definition,round.definition.normalize("NFC"));
  const fitting=round.options.filter(word=>oracle(word,round.pattern));
  assert.deepEqual([...fitting].sort(),[answer,decoy].sort());
  assert(semantic[index].length>=2);
  assert(semantic[index].every(word=>round.options.includes(word)));
  assert.deepEqual(fitting.filter(word=>semantic[index].includes(word)),[answer]);
  for(const word of round.options){
    assert.equal(word,word.normalize("NFC"));
    assert.equal(letters(word).length,round.pattern.length);
    assert.equal(api.matches(word,round.pattern),oracle(word,round.pattern));
    const state=api.start(index,seeded(++attempts));
    const selected=api.select(state,word);
    assert.equal(selected.reason,"selected");
    assert.equal(selected.state.attempts,3);
    const result=api.submit(selected.state);
    assert.equal(result.reason,word===answer?"won":"wrong");
    assert.equal(result.state.attempts,word===answer?3:2);
    assert.equal(result.state.completed.length,word===answer?1:0);
    assert.equal(result.state.selected,null);
    assert.equal(api.undo(result.state),result.state);
  }
  const positions=new Set(),arrangements=new Set();
  for(let seed=1;seed<=250;seed++){
    const state=api.start(index,seeded(seed*9871+index));
    assert.deepEqual([...state.options].sort(),[...round.options].sort());
    positions.add(state.options.indexOf(answer));
    arrangements.add(state.options.join("|"));
  }
  assert.equal(positions.size,6);
  assert(arrangements.size>150);
  const hinted=api.hint(api.start(index));
  assert.equal(hinted.state.attempts,3);
  assert(hinted.text.includes([...answer][0].toLocaleUpperCase("fr")));
  assert.equal(api.hint(hinted.state).reason,"refused");
  assert.equal(api.undo(hinted.state),hinted.state); // hint not unlearned
  console.log(`Manche ${index+1}: ${answer}, leurre exact ${decoy}, 6 propositions et positions mélangées`);
}
assert.equal(attempts,48);
assert.equal(api.normalize("ÉTÉ"),"ete");
assert.equal(api.normalize("cœur"),"coeur");
assert.equal(api.normalize("canoe\u0308"),"canoe");
assert.equal(api.matches(null,[1]),false);
assert.equal(api.matches("pomme",null),false);
assert.equal(api.hintText(api.rounds[5]).includes("É"),true);
assert.equal(api.hintText(api.rounds[7]).includes("différentes"),true);

// Selection / replacement / undo, no attempt consumption until validation.
let state=api.start(0,seeded(10));
assert.equal(api.submit(state).reason,"incomplete");
assert.equal(api.select(state,"banane").state,state);
state=api.select(state,"pomme").state;
state=api.select(state,"balle").state;
assert.equal(state.attempts,3);
state=api.undo(state);
assert.equal(state.selected,"pomme");
state=api.select(state,"pomme").state; // toggle off
assert.equal(state.selected,null);
state=api.undo(state);
assert.equal(state.selected,"pomme");
state=api.select(state,"balle").state;
state=api.submit(state).state;
assert.equal(state.attempts,2);
assert.equal(api.undo(state),state);
assert.equal(api.select(state,"balle").state,state);
state=api.submit(api.select(state,"poire").state).state;
state=api.submit(api.select(state,"prune").state).state;
assert.equal(state.status,"lost");
assert.equal(state.attempts,0);
assert.equal(api.undo(state),state);
assert.equal(api.choose(state,"pomme").state,state);
assert.equal(api.next(state),state);
assert.equal(api.hint(state).state,state);
state=api.resetRound(state);
assert.equal(state.attempts,3);
assert.deepEqual(state.wrong,[]);
assert.equal(state.status,"playing");
// Eight unique solved rounds, no global score and no double credit on retry.
for(let i=0;i<8;i++){
  assert.equal(state.index,i);
  state=api.submit(api.select(state,reviewed[i][0]).state).state;
  assert.equal(state.status,"won");
  assert.equal(state.completed.length,i+1);
  assert.equal(api.undo(state),state);
  const replay=api.resetRound(state,i);
  const solvedAgain=api.submit(api.select(replay,reviewed[i][0]).state).state;
  assert.equal(solvedAgain.completed.length,i+1);
  if(i<7)state=api.next(state,seeded(i+1));
}
assert.equal(api.next(state),state);
assert.equal(api.start().completed.length,0);
assert.throws(()=>api.start(99),RangeError);
console.log("Motifs de mots: 48 validations, 2 000 mélanges, accents, leurres exacts, 8 réussites uniques, indice et terminal vérifiés.");
