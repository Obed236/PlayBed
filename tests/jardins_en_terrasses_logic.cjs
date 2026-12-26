"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/jardins-en-terrasses/rules.js");

// Solveur indépendant : recherche exhaustive des poses, dans l'ordre de la
// file, avec mémoïsation sur (prochaine tuile, plateau). Il prouve que
// chaque terrasse peut être complétée et compte les solutions trouvées.
function countSolutions(level, cap = 200) {
  const seen = new Set();
  let found = 0;
  function search(state) {
    if (found >= cap) return;
    if (state.status === "won") { found += 1; return; }
    if (state.status !== "playing") return;
    const key = state.next + "|" + state.board.map(t => t ? t.join("") : "....").join("/");
    if (seen.has(key)) return;
    seen.add(key);
    for (let cell = 0; cell < state.board.length; cell++) {
      for (let rotation = 0; rotation < 4; rotation++) {
        if (api.placementScore(state, cell, rotation) < 0) continue;
        search(api.place(state, cell, rotation).state);
        if (found >= cap) return;
      }
    }
  }
  search(api.start(api.levels.indexOf(level)));
  return found;
}

assert.equal(api.levels.length, 4);
for (const [index, level] of api.levels.entries()) {
  assert.equal(level.queue.length, level.cols * level.rows, "une tuile par case");
  for (const tile of level.queue) {
    assert.equal(tile.length, 4);
    for (const edge of tile) assert.ok(Number.isInteger(edge) && edge >= 0 && edge <= 4);
  }
  const solutions = countSolutions(level);
  assert.ok(solutions >= 1, "terrasse " + (index + 1) + " soluble");
  console.log("Terrasse " + (index + 1) + " : au moins " + solutions + " solution(s)");
}

// Règles de pose : première tuile libre, ensuite contact obligatoire et
// bords assortis, refus sans consommer la tuile, annulation restauratrice.
let state = api.start(0);
assert.equal(api.place(state, 99, 0).reason, "refused");
let outcome = api.place(state, 4, 0);
assert.equal(outcome.reason, "placed");
state = outcome.state;
assert.equal(state.next, 1);
const far = api.place(state, 8, 0); // case 8 ne touche pas la case 4
assert.equal(far.reason, "refused");
assert.equal(far.state.next, 1, "un refus ne consomme pas la tuile");
let refusedMismatch = false;
for (let cell = 0; cell < 9 && !refusedMismatch; cell++) {
  for (let rotation = 0; rotation < 4; rotation++) {
    const touching = [1, 3, 5, 7].includes(cell);
    if (touching && api.placementScore(state, cell, rotation) < 0) refusedMismatch = true;
  }
}
assert.ok(refusedMismatch, "un bord contradictoire doit être refusé");
const before = JSON.stringify(state.board);
state = api.undo(state);
assert.equal(state.next, 0);
assert.ok(state.board.every(cell => cell === null));
assert.notEqual(JSON.stringify(state.board), before);
assert.equal(api.score(state), 0);
assert.throws(() => api.start(99), RangeError);
console.log("Jardins en terrasses : règles, refus, annulation et solubilité OK");

// Cross-check every candidate placement of every reachable board against
// independent edge comparisons, without using the game's neighbour helper.
function oracle(level,board,next,cell,rot){
  if(!Number.isInteger(cell)||cell<0||cell>=board.length||
    !Number.isInteger(rot)||rot<0||rot>3||board[cell]||next>=level.queue.length)return -1;
  let tile=level.queue[next].slice();
  for(let i=0;i<rot;i++)tile.unshift(tile.pop());
  const row=Math.floor(cell/level.cols),col=cell%level.cols;
  let match=0,touch=0;
  const border=[row===0?level.frame.north[col]:null,col===level.cols-1?level.frame.east[row]:null,
    row===level.rows-1?level.frame.south[col]:null,col===0?level.frame.west[row]:null];
  for(let i=0;i<4;i++){if(border[i]!==null){if(tile[i]!==border[i])return -1;match++;}}
  const neighbors=[row>0?board[cell-level.cols]:null,col<level.cols-1?board[cell+1]:null,
    row<level.rows-1?board[cell+level.cols]:null,col>0?board[cell-1]:null];
  for(let i=0;i<4;i++){if(neighbors[i]){touch++;if(neighbors[i][(i+2)%4]!==tile[i])return -1;match++;}}
  return next>0&&!touch?-1:match;
}
for(const bad of [NaN,Infinity,-1,4,0.5,"0",undefined,null]){
  const original=api.start();
  assert.equal(api.place(original,4,bad).state,original);
  assert.equal(api.placementScore(original,4,bad),-1);
  assert.throws(()=>api.rotated(api.levels[0].queue[0],bad),RangeError);
}
let total=0;
for(const [index,level] of api.levels.entries()){
  const visited=new Set(),counts={won:0,lost:0,playing:0};let witness=null;
  function inspect(s,path,score){
    assert.equal(api.score(s),score);
    const key=s.next+"|"+s.board.map(t=>t?t.join(""):"....").join("/");
    if(visited.has(key))return;
    visited.add(key);counts[s.status]++;
    if(s.status==="lost"&&!witness)witness=path;
    let valid=0;
    for(let i=0;i<s.board.length;i++)for(let rot=0;rot<4;rot++){
      const expected=oracle(level,s.board,s.next,i,rot);total++;
      assert.equal(api.placementScore(s,i,rot),expected,JSON.stringify({index,path,i,rot}));
      const out=api.place(s,i,rot);
      if(expected<0){
        assert.equal(out.state,s);
        assert.equal(out.reason,"refused");
        continue;
      }
      valid++;
      assert.equal(out.reason,"placed");assert.equal(out.matched,expected);
      const n=out.state;
      assert.equal(n.next,s.next+1);
      assert.equal(n.history.length,n.next);
      assert.deepEqual(api.undo(n),s);
      let tile=level.queue[s.next].slice();
      for(let j=0;j<rot;j++)tile.unshift(tile.pop());
      assert.deepEqual(n.board[i],tile);
      assert.equal(s.board[i],null);
      inspect(n,[...path,[i,rot]],score+10+15*expected);
    }
    assert.equal(s.status==="playing",valid>0);
    if(s.status==="won")assert(s.board.every(Boolean));
    if(s.status==="lost")assert(s.board.some(x=>x===null));
  }
  inspect(api.start(index),[],0);
  assert(counts.won>0&&counts.lost>0&&counts.playing>0);
  console.log("Terrasse",index+1,visited.size,counts,"impasse témoin",JSON.stringify(witness));
}
console.log("Comparaisons oracle indépendantes :",total);
