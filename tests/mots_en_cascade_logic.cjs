"use strict";
const assert = require("node:assert/strict");
const r = require("../studio/games/mots-en-cascade/rules.js");

// Editorially reviewed spellings; explicitly enumerate every intended pair.
const expected = [
  ["CHATON","TONNERRE"],["JARDIN","DINDE"],["POMME","MELON"],
  ["MAISON","SONNETTE"],["SOURIS","RISQUE"],["LAMPE","PETIT"],
  ["COUPE","PERLE"],["MARCHE","CHEVAL"],["CANARD","ARDOISE"],
  ["TRAIN","INDICE"],["SAPIN","PINCE"],["BIJOU","OURS"],
  ["REPAS","PASSAGE"],["SABLE","BLESSURE"],["ROBOT","BOTTE"],
  ["LUNE","NEIGE"],["VACHE","CHEMISE"],["SAVON","ONDE"],
  ["CHALET","LETTRE"],["POISON","SONGE"],["RADIO","DIODE"],
  ["LAPIN","PINCEAU"],["PANDA","DAME"]
];
assert.deepEqual(r.puzzles.map(([a,c,b])=>[a+c,c+b]), expected);
assert.equal(new Set(expected.map(words=>words.join("/"))).size,23);
for (const puzzle of r.puzzles) {
  const [a,c,b,d1,d2] = puzzle;
  assert.equal((a+c).slice(-c.length), (c+b).slice(0,c.length));
  assert.equal(d1.normalize("NFC"), d1);
  assert.equal(d2.normalize("NFC"), d2);
  assert(d1.length>8 && d2.length>8 && d1!==d2);
}
assert(r.puzzles.some(p => p[3].includes("œ") || p[4].includes("é")));
const vocabulary = new Set(expected.flat());
function random(seed) {
  let n = seed >>> 0;
  return () => ((n = (Math.imul(n,1664525) + 1013904223) >>> 0)/2**32);
}
const seen = new Set();
const combinations = new Set();
for (let seed=1;seed<=500;seed++) {
  const rng=random(seed);
  let state=r.start(rng);
  assert.equal(state.deck.length,10);
  assert.equal(new Set(state.deck.map(round=>round.puzzle)).size,10);
  combinations.add(state.deck.map(round=>round.puzzle[0]+round.puzzle[1]).join(","));
  for (const {puzzle,options} of state.deck) {
    const [a,c,b]=puzzle;
    seen.add(puzzle);
    assert.equal(options.length,4);
    assert.equal(new Set(options).size,4);
    assert.equal(options.filter(o=>o===c).length,1);
    assert(options.every(o=>o.length===c.length));
    for (const wrong of options.filter(o=>o!==c)) {
      assert(!(vocabulary.has(a+wrong) && vocabulary.has(wrong+b)));
      if(a==="RA") assert(!["DIN","TON"].includes(wrong));
      if(a==="SOU") assert.notEqual(wrong,"CHE");
    }
  }
  // Score independently from the formula, rather than a second engine call.
  for(let i=0;i<10;i++) {
    const old=state;
    const answer=r.current(state).puzzle[1];
    assert.equal(r.choose(state,"???"),state);
    state=r.choose(state,answer);
    assert.equal(state.score-old.score,[10,12,14,16,18,18,18,18,18,18][i]);
    assert.equal(state.lives,4);
    assert.equal(state.streak,i+1);
    assert.equal(state.outcome,i===9?"won":"correct");
    assert.equal(r.choose(state,answer),state);
    assert.equal(r.hint(state),state);
    state=r.next(state);
  }
  assert.equal(state.score,160);
  assert.equal(state.outcome,"won");
  assert.equal(r.next(state),state);
}
assert.equal(seen.size,23);
assert(combinations.size>490);
// Hint reveals one letter and eliminates one available decoy only; score reduced.
let state=r.start(random(99));
const first=r.current(state);
state=r.hint(state);
assert.equal(state.lives,4);
assert.equal(state.eliminated.length,1);
assert(!state.eliminated.includes(first.puzzle[1]));
assert.equal(r.hint(state),state);
assert.equal(r.choose(state,state.eliminated[0]),state);
state=r.choose(state,first.puzzle[1]);
assert.equal(state.score,5);
state=r.next(state);
assert(!state.hintUsed);
assert.deepEqual(state.eliminated,[]);
const wrong=r.current(state).options.find(o=>o!==r.current(state).puzzle[1]);
state=r.choose(state,wrong);
assert.equal(state.lives,3);
assert.equal(state.streak,0);
assert.equal(r.choose(state,wrong),state);
state=r.choose(state,r.current(state).puzzle[1]);
assert.equal(state.score,15);
state=r.next(state);
for(const value of r.current(state).options.filter(o=>o!==r.current(state).puzzle[1])) state=r.choose(state,value);
assert.equal(state.lives,0);
assert.equal(state.score,15);
assert.equal(state.outcome,"lost");
assert.equal(r.next(state),state);
assert.equal(r.hint(state),state);
assert.equal(r.choose(state,r.current(state).puzzle[1]),state);
const restarted=r.start(random(99));
assert.equal(restarted.index,0); assert.equal(restarted.score,0); assert.equal(restarted.lives,4);
assert.equal(restarted.streak,0); assert.equal(restarted.outcome,"playing");
console.log("Mots en cascade: 23 duos, 500 tirages, score 160, indices, erreurs, fins et relance vérifiés.");
