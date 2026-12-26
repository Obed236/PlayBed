/* Independent matrix oracle: no implementation rotation is imported. */
const assert=require('node:assert/strict');
const R=require('../studio/games/imprimerie-des-mots/rules.js');
const fixtures=[
  [['RUNS','COIT','LHAE'],['CHAT','LUNE','ROIS'],2,3],
  [['VEDA','SOEL','MINT'],['MIEL','VENT','SODA'],3,4],
  [['LAPIS','PUNDI','TOMME'],['POMME','TAPIS','LUNDI'],3,4],
  [['LAAIN','BRPSE','CHIUD'],['BRISE','CHAUD','LAPIN'],4,5],
  [['CAPE','BUEL','PIOC','JLIN'],['PAIN','JUPE','CIEL','BLOC'],5,6],
  [['THBEN','CLRUR','FOIOT','RAEIF'],['FLEUR','ROBOT','TARIF','CHIEN'],6,7],
  [['BANTL','VÉTRX','GOCAS','MIEUO'],['GANTS','MÉTRO','BOCAL','VIEUX'],8,9],
  [['BLANTU','MOURMR','PATEAE','FIROII'],['PLANTE','FOURMI','BATEAU','MIROIR'],10,10],
];
const key=rows=>rows.join('|'), rows=state=>state.board.map(row=>row.join(''));
function turn(matrix,lever,dir){
  const grid=matrix.map(word=>Array.from(word));
  const columns=Array.from(grid[0],(_,index)=>grid.map(row=>row[index]));
  const [a,b]=[columns[lever],columns[lever+1]];
  if(dir===1){a.unshift(a.pop());b.push(b.shift());}
  else {a.push(a.shift());b.unshift(b.pop());}
  return grid.map((_,r)=>columns.map(col=>col[r]).join(''));
}
const acts=cols=>Array.from({length:cols-1},(_,i)=>[[i,1],[i,-1]]).flat();
function search(initial,cols){
  const known=new Map([[key(initial),{matrix:initial,d:0,path:[]}]]);
  const queue=[known.get(key(initial))];
  for(let i=0;i<queue.length;i++){
    const current=queue[i];
    for(const action of acts(cols)){
      const matrix=turn(current.matrix,...action), id=key(matrix);
      if(!known.has(id)){
        const next={matrix,d:current.d+1,path:[...current.path,action]};known.set(id,next);queue.push(next);
      }
    }
  }
  return known;
}
let graphStates=0, graphEdges=0, bounded=0, movesChecked=0, won=0,lost=0;
assert.equal(R.levels.length,8);
for(const [id,[initial,goal,minimum,budget]] of fixtures.entries()){
  const level=R.levels[id],r=goal.length,c=Array.from(goal[0]).length;
  assert.equal(level.rows,r);assert.equal(level.cols,c);assert.equal(level.budget,budget);
  assert.deepEqual(level.words,goal);assert.deepEqual(rows(R.create(id)),initial);
  assert.equal(new Set(level.bank).size,r);assert.deepEqual(new Set(level.bank),new Set(goal));
  assert.equal(level.clues.length,r);assert.equal(new Set(level.clues).size,r);
  for(let col=0;col<c;col++)assert.equal(new Set(goal.map(x=>Array.from(x)[col])).size,r,'each column must distinguish all orientations');
  const graph=search(initial,c);graphStates+=graph.size;graphEdges+=graph.size*2*(c-1);
  assert.equal(graph.size,r**(c-1));assert.equal(graph.get(key(goal)).d,minimum);
  assert.ok(minimum<=budget);
  const targetStates=[...graph.values()].filter(x=>x.matrix.every((word,i)=>word===goal[i]));
  assert.equal(targetStates.length,1);
  // Even without clues, identify every possible word-bank permutation; clues
  // select the documented exact row order, not a hidden second answer.
  const permutations=[...graph.values()].filter(x=>x.matrix.every(word=>level.bank.includes(word))&&new Set(x.matrix).size===r);
  assert.ok(permutations.some(x=>key(x.matrix)===key(goal)));
  let state=R.create(id);
  const queue=[state],seen=new Set([key(rows(state))+'|0']);
  for(let i=0;i<queue.length;i++){
    const before=queue[i];bounded++;
    const board=rows(before),snapshot=JSON.stringify(before);
    const count=board.filter((word,index)=>word===goal[index]).length;
    assert.equal(R.matchCount(level,before.board),count);
    assert.equal(before.history.length,before.moves);
    assert.equal(before.status,count===r?'won':before.moves>=budget?'lost':'playing');
    if(before.status==='won')won++;
    if(before.status==='lost')lost++;
    for(const [lever,dir] of acts(c)){
      const next=R.move(before,lever,dir);movesChecked++;
      assert.equal(JSON.stringify(before),snapshot,'no mutation');
      if(before.status!=='playing'){assert.strictEqual(next,before);continue;}
      assert.deepEqual(rows(next),turn(board,lever,dir));
      assert.equal(next.moves,before.moves+1);assert.equal(next.level,id);
      const restored=R.undo(next);
      assert.deepEqual(rows(restored),board);assert.equal(restored.moves,before.moves);
      assert.deepEqual(restored.history,before.history);assert.equal(restored.status,'playing');
      const code=key(rows(next))+'|'+next.moves;
      if(!seen.has(code)){seen.add(code);queue.push(next);}
    }
    for(const [lever,dir] of [[-1,1],[c-1,1],[0,0],[0,2],[0.5,1],['0',1]])assert.strictEqual(R.move(before,lever,dir),before);
  }
  const route=graph.get(key(goal)).path;
  assert.strictEqual(R.undo(state),state);
  for(const action of route)state=R.move(state,...action);
  assert.equal(state.status,'won');assert.equal(state.moves,minimum);
  assert.equal(R.undo(state).status,'playing');assert.deepEqual(rows(R.create(id)),initial);
  console.log(level.name,graph.size+' états',minimum+' coups minimaux',budget+' budget',permutations.length+' permutations de banque (indices fixent une seule cible).');
}
assert.ok(won>=8&&lost>0);assert.throws(()=>R.create(-1),RangeError);assert.throws(()=>R.create(100),RangeError);
console.log(JSON.stringify({graphStates,graphEdges,bounded,movesChecked,won,lost}));
