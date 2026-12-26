const assert=require('node:assert/strict');
const S=require('../static/js/classic-puzzles.js');
function rng(seed){return ()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);}
for(const level of ['easy','normal','hard']){
 for(let i=1;i<=5;i++){
  const result=S.sudoku(level,rng(i));
  assert.equal(S.solve(result.puzzle,2).count,1);
  assert.deepEqual(S.solve(result.puzzle,2).solution,result.solution);
  assert.ok(result.clues>=28&&result.clues<=42);
  assert.ok(result.solution.every((n,i)=>n>=1&&n<=9&&!S.conflicts(result.solution,i)));
 }
}
const covered=new Set();
for(let block=0;block<9;block++){
 const start=Math.floor(block/3)*27+(block%3)*3;
 const region=S.sudokuBlock(start);assert.equal(region.id,block);assert.equal(region.indices.length,9);
 for(const i of region.indices){
  assert.equal(S.sudokuBlock(i).id,block);assert.ok(!covered.has(i));covered.add(i);
  assert.equal(Math.floor(i/9/3)*3,region.y);assert.equal(Math.floor(i%9/3)*3,region.x);
 }
}
assert.equal(covered.size,81);
for(const i of [-1,81,1.5,NaN])assert.equal(S.sudokuBlock(i),null);
const initial=S.deal(rng(9));
const all=initial.stock.concat(initial.tableau.flat().map(c=>c.id));
assert.equal(new Set(all).size,52);
initial.tableau.forEach((pile,i)=>{assert.equal(pile.length,i+1);assert.equal(pile.at(-1).up,true);assert.ok(pile.slice(0,-1).every(c=>!c.up));});
const empty={tableau:Array.from({length:7},()=>[]),stock:[],waste:[],foundations:Array.from({length:4},()=>[]),moves:0};
const state=JSON.parse(JSON.stringify(empty));
state.tableau[0]=[{id:20,up:false},{id:12,up:true},{id:24,up:true}]; // black king, red queen
state.tableau[1]=[{id:11,up:true}]; // black queen
assert.equal(S.canPlace(state,{kind:'tableau',col:0,index:0},{kind:'tableau',col:2}),false);
assert.equal(S.canPlace(state,{kind:'tableau',col:0,index:1},{kind:'tableau',col:1}),false);
assert.equal(S.canPlace(state,{kind:'tableau',col:0,index:2},{kind:'tableau',col:2}),false);
const moved=S.transfer(state,{kind:'tableau',col:0,index:1},{kind:'tableau',col:2});
assert.equal(moved.tableau[0][0].up,true);
assert.deepEqual(moved.tableau[2].map(c=>c.id),[12,24]);
assert.equal(state.tableau[0][0].up,false);
state.waste=[0];const founded=S.transfer(state,{kind:'waste'},{kind:'foundation',col:0});
assert.deepEqual(founded.foundations[0],[0]);
assert.equal(S.transfer(state,{kind:'waste'},{kind:'foundation',col:1}),null);
founded.waste=[1];assert.equal(S.autoFoundation(founded).to.col,0);
const completed=JSON.parse(JSON.stringify(empty));
completed.foundations=Array.from({length:4},(_,i)=>Array.from({length:13},(_,j)=>i*13+j));
assert.equal(S.win(completed),true);
assert.equal(S.win(initial),false);
let drawn=JSON.parse(JSON.stringify(empty));drawn.stock=[1,2,3];
for(let i=0;i<3;i++)drawn=S.draw(drawn);
assert.deepEqual(drawn.waste,[3,2,1]);drawn=S.draw(drawn);assert.deepEqual(drawn.stock,[1,2,3]);assert.equal(S.draw(drawn).waste[0],3);
console.log('Sudoku uniqueness and Solitaire mechanics verified');
