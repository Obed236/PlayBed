const assert = require('node:assert/strict');
const {mergeLine,move,addTile,canMove,neighbors,generateMines,reveal}=require('../static/js/puzzle-games.js');
assert.deepEqual(mergeLine([2,2,2,2]), {line:[4,4,0,0],points:8});
assert.deepEqual(mergeLine([2,0,2,4]), {line:[4,4,0,0],points:4});
assert.deepEqual(mergeLine([4,4,8,0]), {line:[8,8,0,0],points:8});
const row=[2,2,0,2,...Array(12).fill(0)];
assert.deepEqual(move(row,'right').board.slice(0,4),[0,0,2,4]);
assert.deepEqual(move(row,'right').paths,[{sources:[3,1],to:3},{sources:[0],to:2}]);
assert.deepEqual(move(row,'left').paths,[{sources:[0,1],to:0},{sources:[3],to:1}]);
assert.equal(move(row,'up').changed,false);
assert.equal(move(row,'down').board[12],2);
assert.equal(canMove([2,4,2,4,4,2,4,2,2,4,2,4,4,2,4,2]),false);
const blank=Array(16).fill(0);assert.equal(addTile(blank,()=>0),0);assert.equal(blank[0],2);
assert.deepEqual(neighbors(0,8),[1,8,9]);
for (const [size,count] of [[8,10],[10,18],[12,32]]) {
  for(const first of [0,size+1,size*size-1]){
    const mines=generateMines(size,count,first,()=>.5);
    assert.equal(mines.size,count);
    assert.equal(mines.has(first),false);
    assert.ok(neighbors(first,size).every(i=>!mines.has(i)));
    const revealed=new Set(), flags=new Set();
    assert.equal(reveal(first,size,mines,revealed,flags),false);
    assert.ok(revealed.has(first));
    assert.ok([...revealed].every(i=>!mines.has(i)));
    assert.equal(reveal([...mines][0],size,mines,revealed,flags),true);
    flags.add([...mines][0]);
    assert.equal(reveal([...mines][0],size,mines,revealed,flags),false);
  }
}
console.log('Puzzle mechanics verified');
