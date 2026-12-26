"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/passerelle-des-lettres/rules.js");

// Editorially checked French words and accepted inflections; no accents are
// omitted from these spellings (MURS, plural of mur, not the adjective mûrs).
const lexicon = new Set("MONT PART PONT PORT PARE PORE MORT ROSE LOGE ROBE LOBE RASE ROUE VENT MURS VERT VERS MERS MARS MORS LITRE VIVRE VITRE LIVRE VOTRE PORTE LISTE POSTE PISTE FORTE LESTE TERRE VERRE VERTE PERTE SERRE".split(" "));
const expectedBest = [3,3,4,2,3,4];
function adjacent(a,b) {
  return a.length===b.length && [...a].filter((letter,i) => letter!==b[i]).length===1;
}
// Independent oracle: enumerate ALL simple paths from the current prefix,
// excluding words already used. No call to the production API or its BFS.
function solutions(level, prefix) {
  const wins=[];
  function walk(path) {
    const last=path.at(-1);
    if(last===level.target){wins.push(path);return;}
    if(path.length-1>=level.limit)return;
    for(const word of level.bank) {
      if(!path.includes(word)&&adjacent(last,word))walk([...path,word]);
    }
  }
  walk(prefix);
  return wins.sort((a,b)=>a.length-b.length);
}
assert.equal(api.levels.length,6);
assert.equal(new Set(api.levels.flatMap(l=>[l.start,...l.bank])).size,lexicon.size);
let checked=0,terminal=0,budgetFailures=0,deadEnds=0;
for(const [index,level] of api.levels.entries()) {
  assert.equal(new Set(level.bank).size,level.bank.length);
  assert(level.bank.includes(level.target));
  assert(!level.bank.includes(level.start));
  for(const word of [level.start,...level.bank]) {
    assert(lexicon.has(word),word);
    assert.equal(word,word.normalize("NFC").toLocaleUpperCase("fr"));
    assert.equal(word.length,level.start.length);
  }
  for(const a of [level.start,...level.bank]) for(const b of [level.start,...level.bank]) {
    assert.equal(api.distance(a,b)===1,adjacent(a,b));
  }
  const winning=solutions(level,[level.start]);
  assert(winning.length);
  assert.equal(winning[0].length-1,expectedBest[index]);
  let root=api.start(index);
  const local=new Set();
  function visit(state) {
    const prefix=state.chain;
    const id=prefix.join(",");
    assert(!local.has(id));
    local.add(id);checked++;
    const current=prefix.at(-1);
    const moves=prefix.length-1;
    const free=level.bank.filter(word=>!prefix.includes(word)&&adjacent(current,word));
    const expected=current===level.target?"won":moves>=level.limit||!free.length?"lost":"playing";
    assert.equal(state.status,expected,id);
    assert.equal(api.current(state),current);
    assert.equal(api.moves(state),moves);
    if(expected==="lost") {
      if(moves>=level.limit)budgetFailures++;
      else deadEnds++;
    }
    const before=JSON.stringify(state);
    const possible=expected==="playing"?solutions(level,prefix):[];
    const hint=api.hint(state);
    if(possible.length) {
      const minimum=possible[0].length;
      const shortestNext=new Set(possible.filter(path=>path.length===minimum).map(path=>path[prefix.length]));
      assert(shortestNext.has(hint),`Indice ${hint} hors meilleur trajet ${id}`);
      assert(minimum-1<=level.limit);
    } else assert.equal(hint,null,id);
    for(const word of [...level.bank,level.start,"XXXX","mont",null,undefined,123]) {
      const allowed=expected==="playing"&&moves<level.limit&&free.includes(word);
      assert.equal(api.canPlay(state,word),allowed,id);
      const result=api.play(state,word);
      if(allowed) {
        assert.equal(result.reason,"played");
        assert.deepEqual(result.state.chain,[...prefix,word]);
        assert.deepEqual(api.undo(result.state),state);
        visit(result.state);
      } else {
        assert.equal(result.reason,"refused");
        assert.equal(result.state,state);
      }
    }
    if(expected!=="playing") terminal++;
    if(moves===0) assert.equal(api.undo(state),state);
    assert.equal(JSON.stringify(state),before);
  }
  visit(root);
  // Repeated production hints also reach the independently derived shortest
  // path. Reset is fresh and deterministic; state never mutates its level.
  while(root.status==="playing") root=api.play(root,api.hint(root)).state;
  assert.equal(root.status,"won");
  assert.equal(api.moves(root),expectedBest[index]);
  assert.deepEqual(api.start(index).chain,[level.start]);
  console.log(`Passerelle ${index+1}: ${winning.length} chemin(s) gagnant(s), meilleur ${expectedBest[index]} pas, ${local.size} états`);
}
assert(terminal>0&&deadEnds>0&&budgetFailures>0);
assert.throws(()=>api.start(99),RangeError);
assert.throws(()=>api.start("0"),RangeError);
assert.equal(api.distance(null,"A"),Infinity);
assert.equal(api.distance("A","AB"),Infinity);
// Regression: former hint proposed PARE despite only one step remaining.
// MONT-MORT-PORT-PORE can reach PART via PARE, but not within the budget.
let state=api.start();
for(const word of ["MORT","PORT","PORE"])state=api.play(state,word).state;
assert.equal(state.status,"playing");
assert.equal(api.hint(state),null);
state=api.play(state,"PARE").state;
assert.equal(state.status,"lost");
assert.equal(api.undo(state).status,"playing");
console.log(`Passerelle: ${checked} états, ${terminal} terminaux, ${deadEnds} impasses et ${budgetFailures} dépassements vérifiés.`);
