"use strict";
const assert=require("node:assert/strict");
const api=require("../studio/games/quatre-familles/rules.js");

// Independent editorial membership for the six French word grids. The oracle
// proves the intended partitions, not unrestricted natural-language semantics.
const reviewed=[
  ["violon|flûte|trompette|harpe","chêne|érable|saule|bouleau","brie|comté|roquefort|munster","Mars|Vénus|Jupiter|Saturne"],
  ["carotte|poireau|courgette|aubergine","mésange|rouge-gorge|hirondelle|pinson","bêche|râteau|sécateur|arrosoir","tulipe|jonquille|pivoine|lavande"],
  ["train|ferry|montgolfière|tramway","Lisbonne|Varsovie|Athènes|Dublin","passeport|brosse à dents|pyjama|chargeur","Atlantique|Pacifique|Méditerranée|Baltique"],
  ["abricot|figue|prune|coing","cannelle|muscade|curcuma|cardamome","louche|spatule|passoire|râpe","café|thé|chocolat chaud|infusion"],
  ["infirmière|dentiste|pharmacien|sage-femme","théâtre|opéra|cinéma|cirque","tennis|badminton|squash|padel","tour|fou|cavalier|pion"],
  ["Orion|Cassiopée|Lyre|Cygne","rubis|saphir|émeraude|topaze","valse|tango|salsa|polka","euro|yen|franc|couronne"]
].map(grid=>grid.map(group=>group.split("|")));
function combinations(items,k){
  const out=[];
  (function walk(start,chosen){
    if(chosen.length===k){out.push(chosen.slice());return;}
    for(let i=start;i<items.length;i++){
      chosen.push(items[i]);walk(i+1,chosen);chosen.pop();
    }
  })(0,[]);
  return out;
}
function seeded(seed){
  let n=seed>>>0;
  return ()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/2**32);
}
function pick(state,words){
  for(const word of words){
    const result=api.toggle(state,word);
    assert.equal(result.reason,"added");
    state=result.state;
  }
  return state;
}
let checked=0;
assert.equal(api.puzzles.length,6);
for(const [index,puzzle] of api.puzzles.entries()){
  const groups=reviewed[index],all=groups.flat();
  assert.deepEqual(puzzle.groups.map(g=>g.words),groups);
  assert.equal(new Set(all).size,16);
  assert.equal(new Set(puzzle.groups.map(g=>g.theme)).size,4);
  for(const word of all)assert.equal(word,word.normalize("NFC"));
  const exact=[];
  for(const chosen of combinations(all,4)){
    checked++;
    // Count against separately reviewed membership: all 1,820 subsets,
    // distinguishing correct, one away, and wrong independent of engine IDs.
    const counts=groups.map(group=>chosen.filter(word=>group.includes(word)).length);
    const best=Math.max(...counts);
    const expected=best===4?"found":best===3?"one-away":"wrong";
    const state=pick(api.start(index,seeded(checked)),chosen);
    const before=JSON.stringify(state);
    const result=api.submit(state);
    assert.equal(result.reason,expected,chosen.join("/"));
    assert.equal(result.state.errors,best===4?4:3);
    assert.equal(JSON.stringify(state),before);
    assert.deepEqual(result.state.selected,[]);
    if(best===4) {
      exact.push(chosen);
      assert.equal(result.group,counts.indexOf(4));
      for(const word of chosen)assert.equal(api.toggle(result.state,word).reason,"refused");
    }
  }
  assert.equal(exact.length,4);
  // One unordered partition using the exact semantic families: disjoint,
  // covering all 16. Verify all 24 order permutations reach victory.
  const permutations=[];
  (function permute(prefix,left){
    if(!left.length){permutations.push(prefix);return;}
    left.forEach(g=>permute([...prefix,g],left.filter(x=>x!==g)));
  })([],[0,1,2,3]);
  for(const order of permutations){
    let state=api.start(index,seeded(99));
    for(const g of order)state=api.submit(pick(state,groups[g])).state;
    assert.equal(state.status,"won");
    assert.equal(state.errors,4);
    assert.equal(api.undo(state),state);
    assert.equal(api.submit(state).state,state);
  }
  const arrangements=new Set(),positions=all.map(()=>new Set());
  for(let seed=1;seed<=250;seed++){
    const state=api.start(index,seeded(seed*9871+index)),shown=api.words(puzzle,state.order);
    assert.deepEqual([...shown].sort(),[...all].sort());
    arrangements.add(shown.join("|"));
    all.forEach((word,i)=>positions[i].add(shown.indexOf(word)));
  }
  assert(arrangements.size>245);
  positions.forEach(seen=>assert(seen.size>14));
  console.log(`Grille ${index+1}: 1820 combinaisons, 4 familles, 24 ordres de résolution`);
}
assert.equal(checked,10920);
let state=api.start(0,seeded(1));
assert.equal(api.submit(state).reason,"incomplete");
assert.equal(api.toggle(state,"absent").state,state);
assert.equal(api.toggle(state,null).state,state);
assert.equal(api.undo(state),state);
state=pick(state,["violon","flûte","trompette","chêne"]);
assert.equal(api.toggle(state,"harpe").reason,"full");
state=api.toggle(state,"flûte").state;
assert.deepEqual(state.selected,["violon","trompette","chêne"]);
state=api.undo(state);
assert.deepEqual(state.selected,["violon","flûte","trompette","chêne"]);
let outcome=api.submit(state);
assert.equal(outcome.reason,"one-away");
state=outcome.state;
assert.equal(state.errors,3);
// The same set in an entirely different order cannot spend another attempt.
state=pick(state,["chêne","trompette","flûte","violon"]);
outcome=api.submit(state);
assert.equal(outcome.reason,"repeated");
assert.equal(outcome.state,state);
assert.equal(state.errors,3);
state=api.toggle(state,"violon").state;
state=api.undo(state);
assert.equal(state.errors,3);
for(const word of state.selected.slice())state=api.toggle(state,word).state;
const wrongs=[
  ["violon","chêne","brie","Mars"],
  ["flûte","érable","comté","Vénus"],
  ["harpe","saule","roquefort","Jupiter"]
];
for(const wrong of wrongs){
  state=api.submit(pick(state,wrong)).state;
}
assert.equal(state.status,"lost");
assert.equal(state.errors,0);
assert.equal(api.undo(state),state);
assert.equal(api.toggle(state,"violon").state,state);
assert.equal(api.submit(state).state,state);
const reset=api.start(0,seeded(2));
assert.equal(reset.errors,4);
assert.deepEqual(reset.found,[]);
assert.deepEqual(reset.rejected,[]);
assert.deepEqual(reset.history,[]);
assert.throws(()=>api.start(99),RangeError);
console.log("Quatre familles: 10 920 sous-ensembles, 144 ordres de victoire, 1 500 mélanges, refus, erreurs distinctes, annulation et fin vérifiés.");
