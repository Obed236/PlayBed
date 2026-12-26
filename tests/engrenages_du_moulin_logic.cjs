"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/engrenages-du-moulin/rules.js");

// Solveur indépendant : énumère toutes les affectations du stock exact et
// recalcule les vitesses sans passer par l'API.
function solutions(level) {
  const found = [];
  const stock = { ...level.stock };
  const placed = [];
  (function visit(peg) {
    if (peg === level.pegs.length) {
      let rpm = 24, prev = 12, ok = true;
      placed.forEach((teeth, i) => {
        rpm = -rpm * prev / teeth;
        prev = teeth;
        if (teeth > level.pegs[i].maxTeeth || Math.abs(rpm) > level.pegs[i].maxRpm) ok = false;
      });
      if (ok) found.push(placed.slice());
      return;
    }
    for (const size of [8, 12, 16, 24]) {
      if (!stock[size]) continue;
      stock[size] -= 1;
      placed.push(size);
      visit(peg + 1);
      placed.pop();
      stock[size] += 1;
    }
  })(0);
  return found;
}

assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  const total = Object.values(level.stock).reduce((a, b) => a + b, 0);
  assert.equal(total, level.pegs.length, "stock exact au niveau " + (index + 1));
  const found = solutions(level);
  assert.ok(found.length >= 1, "niveau " + (index + 1) + " soluble");
  // Jouer une solution du solveur doit gagner, meule à la vitesse visée.
  let state = api.start(index);
  found[0].forEach((size, peg) => {
    const outcome = api.place(state, peg, size);
    assert.equal(outcome.reason, "placed");
    state = outcome.state;
  });
  assert.equal(api.speeds(state).mill, api.targetRpm(index));
  assert.deepEqual(api.faults(state), []);
  const launched = api.launch(state);
  assert.equal(launched.reason, "won");
  assert.equal(launched.state.status, "won");
  console.log("Niveau " + (index + 1) + " : " + found.length +
    " solution(s), meule à " + api.targetRpm(index) + " tours/min");
});

// Refus : stock épuisé, axe occupé, taille inconnue, lancement incomplet.
let state = api.start(0);
assert.equal(api.launch(state).reason, "incomplete");
state = api.place(state, 0, 12).state;
assert.equal(api.place(state, 0, 8).reason, "refused"); // axe occupé
assert.equal(api.place(state, 1, 12).reason, "refused"); // stock épuisé
assert.equal(api.place(state, 1, 10).reason, "refused"); // taille inconnue
assert.equal(api.remaining(state, 12), 0);
state = api.undo(state);
assert.deepEqual(state.placed, [null, null, null]);
assert.equal(api.remaining(state, 12), 1);
// Retrait direct d'une roue posée.
state = api.place(state, 2, 24).state;
state = api.remove(state, 2).state;
assert.deepEqual(state.placed, [null, null, null]);

// Échecs : file complète mais fautive, trois lancements puis défaite,
// terminal jusqu’au redémarrage.
state = api.start(0);
[24, 12, 8].forEach((size, peg) => { state = api.place(state, peg, size).state; });
assert.ok(api.faults(state).length >= 1);
for (let i = 0; i < 3; i++) state = api.launch(state).state;
assert.equal(state.status, "lost");
assert.equal(api.launch(state).reason, "refused");
assert.equal(api.undo(state),state);
assert.equal(state.attempts,0);
assert.equal(api.remove(state,0).reason,"refused");
assert.equal(api.start(0).attempts,3);
assert.throws(() => api.start(99), RangeError);
console.log("Engrenages du moulin : solveur, refus, défaite et annulation OK");

// On an ordered shaft, conserved angular velocity times teeth is +/-288.
// Independently verify all distinct partial and full exact-stock allocations.
let checked=0;
for(const [index,level] of api.levels.entries()){
 const seen=new Set(),counts={win:0,loss:0,partial:0};
 function visit(s){
  const key=s.placed.join(",");
  if(seen.has(key))return;
  seen.add(key);
  let broken=false;
  const expected=s.placed.map((t,i)=>{
   if(t===null)broken=true;
   return broken?null:(i%2===0?-1:1)*288/t;
  });
  assert.deepEqual(api.speeds(s).pegs,expected);
  assert.equal(api.speeds(s).mill,broken?null:(s.placed.length%2===0?-18:18));
  const faults=[];
  s.placed.forEach((v,i)=>{
   if(v===null){faults.push({peg:i,kind:"empty"});return;}
   if(v>level.pegs[i].maxTeeth)faults.push({peg:i,kind:"size"});
   if(expected[i]!==null&&Math.abs(expected[i])>level.pegs[i].maxRpm)faults.push({peg:i,kind:"speed"});
  });
  assert.deepEqual(api.faults(s),faults);
  const started=api.launch(s);
  if(s.placed.includes(null)){
   counts.partial++;assert.equal(started.state,s);assert.equal(started.reason,"incomplete");
  }else if(!faults.length){
   counts.win++;assert.equal(started.reason,"won");assert.equal(api.undo(started.state),started.state);
  }else{
   counts.loss++;assert.equal(started.reason,"fault");assert.equal(started.state.attempts,2);
   const second=api.launch(started.state).state;
   const third=api.launch(second).state;
   assert.equal(third.status,"lost");assert.equal(third.attempts,0);assert.equal(api.launch(third).state,third);assert.equal(api.undo(third),third);
  }
  for(let i=0;i<level.pegs.length;i++)for(const size of [8,12,16,24]){
   checked++;
   const available=(level.stock[size]||0)-s.placed.filter(v=>v===size).length;
   const legal=s.placed[i]===null&&available>0;
   assert.equal(api.canPlace(s,i,size),legal);
   const out=api.place(s,i,size);
   if(legal){
    assert.equal(out.reason,"placed");assert.deepEqual(api.undo(out.state),s);
    assert.deepEqual(api.remove(out.state,i).state,s);
    visit(out.state);
   }else{assert.equal(out.state,s);assert.equal(out.reason,"refused");}
  }
 }
 visit(api.start(index));
 assert.equal(counts.win,solutions(level).length);assert(counts.loss>0&&counts.partial>0);
 console.log("Niveau",index+1,seen.size,"états",counts);
}
for(const bad of [null,undefined,NaN,Infinity,-1,0.5,"0",9]){
 const state=api.place(api.start(),0,12).state;
 assert.equal(api.remove(state,bad).state,state);
 assert.equal(api.place(state,bad,8).state,state);
}
for(const bad of [null,undefined,NaN,Infinity,8.5,"8",10]){
 const state=api.start();
 assert.equal(api.place(state,0,bad).state,state);
}
console.log("Comparaisons oracle indépendantes :",checked);
