"use strict";
const assert = require("node:assert/strict");
const R = require("../studio/games/solitaire-de-billes/rules.js");

// Winning witnesses from reverse construction (small boards) and an independent
// off-line bitboard DFS (the 31-jump classic), never used by the game itself.
const paths = [
  [[22,12],[11,13],[18,8],[1,3],[3,13],[14,12]],
  [[1,11],[7,17],[10,12],[9,7],[12,2],[22,12],[21,11],[11,13],[19,17],[14,12],[17,7],[2,12]],
  [[10,24],[15,17],[2,16],[24,10],[22,24],[3,17],[37,23],[28,30],[24,22],[21,23],
   [39,37],[17,15],[19,17],[4,18],[14,16],[23,9],[18,16],[9,23],[25,39],[34,32],
   [31,29],[44,30],[23,37],[20,34],[46,44],[44,30],[29,31],[31,33],[34,32],[39,25],[26,24]]
];
const starts = [[1,2,11,14,17,18,22],[1,6,7,8,9,10,12,14,16,18,19,21,22], null];
function layout(index) {
  // Independent geometric hole definition and explicit initial arrangements.
  const n = index === 2 ? 7 : 5, mid = Math.floor(n*n/2);
  const corners = index === 2 ? new Set([0,1,5,6,7,8,12,13,35,36,40,41,42,43,47,48])
    : new Set([0,4,20,24]);
  return Array.from({length:n*n},(_,i) => corners.has(i) ? -1
    : index===2 ? Number(i!==mid) : Number(starts[index].includes(i)));
}
function oracle(board,n) {
  const edges=[];
  for(let f=0;f<board.length;f++) for(let t=0;t<board.length;t++) {
    if(board[f]!==1||board[t]!==0) continue;
    const dr=Math.abs(Math.floor(f/n)-Math.floor(t/n)), dc=Math.abs(f%n-t%n);
    if(!(dr===2&&dc===0||dr===0&&dc===2)) continue;
    const over=(f+t)/2;
    if(board[over]===1) edges.push({from:f,over,to:t});
  }
  return edges;
}
function status(board,n) {
  const occupied=board.flatMap((v,i)=>v===1?[i]:[]);
  if(occupied.length===1&&occupied[0]===Math.floor(n*n/2))return "won";
  return oracle(board,n).length ? "playing":"lost";
}
const key = jump => jump.from+":"+jump.over+":"+jump.to;
function compare(state,n) {
  assert.equal(state.status,status(state.board,n));
  assert.deepEqual(R.legalMoves(state).map(key).sort(),oracle(state.board,n).map(key).sort());
  assert.equal(R.count(state.board),state.board.filter(v=>v===1).length);
}
function advance(state,n,from,to) {
  const board=state.board.slice(), history=JSON.stringify(state.history);
  const jump=oracle(board,n).find(j=>j.from===from&&j.to===to);
  assert.ok(jump,"independent oracle accepts the witness");
  const out=R.move(state,from,to);
  assert.notEqual(out.reason,"refused");
  const expected=board.slice();
  expected[from]=expected[jump.over]=0;expected[to]=1;
  assert.deepEqual(out.state.board,expected);
  assert.deepEqual(state.board,board,"old board must not mutate");
  assert.equal(JSON.stringify(state.history),history,"old history must not mutate");
  assert.equal(R.count(out.state.board),R.count(state.board)-1);
  assert.deepEqual(R.undo(out.state),state,"undo restores complete state");
  compare(out.state,n);
  return out.state;
}
for(let i=0;i<3;i++){
  const n=i===2?7:5, initial=R.start(i);
  assert.deepEqual(initial.board,layout(i));
  assert.equal(initial.board.filter(v=>v!==-1).length,i===2?33:21);
  assert.equal(R.count(initial.board),[7,13,32][i]);
  assert.strictEqual(R.undo(initial),initial);
  compare(initial,n);
  let state=initial;
  for(const [f,t] of paths[i])state=advance(state,n,f,t);
  assert.equal(state.status,"won");
  assert.equal(state.board[Math.floor(n*n/2)],1);
  assert.equal(R.count(state.board),1);
  assert.equal(state.history.length,[6,12,31][i]);
  assert.strictEqual(R.move(state,0,2).state,state);
  while(state.history.length)state=R.undo(state);
  assert.deepEqual(state,initial);
  console.log("Plateau "+(i+1)+": solution vérifiée, "+paths[i].length+" captures et annulation complète");
}
let traversed=0, edges=0, won=0, lost=0;
for(let i=0;i<2;i++){
  const initial=R.start(i), n=5, seen=new Set(), stack=[initial];
  while(stack.length){
    const state=stack.pop(), k=state.board.join(",");
    if(seen.has(k))continue;
    seen.add(k);compare(state,n);
    if(state.status==="won")won++;
    if(state.status==="lost")lost++;
    for(const j of oracle(state.board,n)){
      const child=advance(state,n,j.from,j.to);
      edges++;stack.push(child);
    }
  }
  traversed+=seen.size;
  console.log("Plateau "+(i+1)+": "+seen.size+" états, oracle indépendant intégral");
}
assert.ok(won>=2&&lost>0);
// Legal loss, with exact prior state recovered and another branch possible.
let state=R.start(0);
for(const [f,t] of [[1,3],[17,19],[19,9]])state=advance(state,5,f,t);
assert.equal(state.status,"lost");
assert.equal(R.count(state.board),4);
assert.equal(R.legalMoves(state).length,0);
assert.strictEqual(R.move(state,3,13).state,state);
assert.equal(R.undo(state).status,"playing");
// A legal jump which leaves only a peg outside the center cannot be a win.
const board=layout(0).map(v=>v===-1?-1:0);board[1]=board[2]=1;
const offcenter={index:0,board,history:[],last:null,status:"playing"};
const wrong=R.move(offcenter,1,3).state;
assert.equal(wrong.status,"lost");assert.equal(R.count(wrong.board),1);assert.equal(wrong.board[3],1);
const fresh=R.start(0);
for(const [from,to] of [[1,1],[1,2],[1,7],[1,13],[1,4],[12,2],[undefined,3],[null,3],["1",3],[1,"3"],[NaN,3],[-1,3],[999,3]]){
  const out=R.move(fresh,from,to);assert.equal(out.reason,"refused");assert.strictEqual(out.state,fresh);
}
assert.throws(()=>R.start(-1),RangeError);assert.throws(()=>R.start("0"),RangeError);
console.log("Total des petits plateaux : "+traversed+" états, "+edges+" transitions, "+won+" victoires et "+lost+" états bloqués ; invalides refusés.");
