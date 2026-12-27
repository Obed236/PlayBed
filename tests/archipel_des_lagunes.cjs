"use strict";
const assert=require("node:assert/strict");
const {LEVELS,UNKNOWN,ISLAND,SEA,isClue,neighbours,initial,assess,move,hint}=require("../studio/games/archipel-des-lagunes/rules.js");
assert.equal(LEVELS.length,6);
assert.deepEqual(neighbours(3,4),[2,7]);
assert.deepEqual(neighbours(4,4),[5,0,8]);
const sample={n:3,clues:{0:1,8:1}};
assert.match(assess(sample,[1,0,0,0,2,2,0,2,2]).message,/invalide/); // fixed clue
assert.match(assess({n:3,clues:{0:1}},[1,0,0,0,2,2,0,2,2]).message,/carré/);
assert.match(assess(sample,[1,1,1,0,0,1,0,0,1]).message,/touchent/);
assert.match(assess(sample,[1,1,0,0,0,0,0,0,1]).message,/grande/);
assert.match(assess({n:3,clues:{1:3}},[2,1,2,0,1,0,0,1,0]).message,/rejoindre/);
assert.match(assess({n:3,clues:{0:1}},[1,2,2,2,2,1,2,1,2]).message,/nombre/);
let checked=0;
for(const g of LEVELS){
  const first=initial(g), expected=first.map((_,i)=>g.land.includes(i)?ISLAND:SEA);
  assert(!assess(g,first).won);
  const sparse=first.slice();delete sparse[first.indexOf(UNKNOWN)];
  assert.match(assess(g,sparse).message,/invalide/);
  assert.equal(move(g,sparse,first.indexOf(UNKNOWN),SEA),null);assert.equal(hint(g,sparse),null);
  assert.equal(move(g,null,first.indexOf(UNKNOWN),SEA),null);
  assert(assess(g,expected).won);
  assert.equal(hint(g,expected),null);
  for(const key of Object.keys(g.clues)) assert.equal(move(g,first,Number(key),SEA),null);
  for(const i of [-1,g.n*g.n,1.2,NaN]) assert.equal(move(g,first,i,SEA),null);
  assert.equal(move(g,first,first.indexOf(UNKNOWN),3),null);
  const mutable=first.flatMap((v,i)=>v===UNKNOWN?[i]:[]);
  for(const i of mutable) {
    assert.equal(move(g,expected,i,UNKNOWN),null);
    const partial=expected.slice();partial[i]=UNKNOWN;
    assert(!assess(g,partial).won);
    assert.deepEqual(hint(g,partial),{i,value:expected[i]});
    const wrong=expected.slice();wrong[i]=expected[i]===SEA?ISLAND:SEA;
    assert(!assess(g,wrong).won); assert.deepEqual(hint(g,wrong),{i,value:expected[i]});
    assert(assess(g,move(g,wrong,i,expected[i])).won);
    checked+=2;
  }
  let play=first;
  for(let k=0;k<mutable.length;k++){
    const advice=hint(g,play);
    assert.equal(advice.value,expected[advice.i]);
    const old=play.slice();
    const next=move(g,play,advice.i,advice.value);
    assert(next);assert.deepEqual(play,old);
    play=next; checked++;
    assert.equal(assess(g,play).won,k===mutable.length-1);
  }
  assert.deepEqual(play,expected);
  // Correct partial boards are never flagged as contradictory, regardless
  // of the order in which the player reveals valid squares.
  for(let seed=0;seed<64;seed++){
    let p=first.slice();
    mutable.forEach((i,j)=>{if(((seed*29+j*17)%71)<35)p[i]=expected[i];});
    assert.equal(assess(g,p).message,"Complète les cases restantes.");
  }
}
console.log("Six solutions, "+checked+" indices et corrections, 384 préfixes sans faux conflit.");
