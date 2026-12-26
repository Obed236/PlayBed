"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/reflets-polaires/rules.js");
const keys={G:"ArrowLeft",D:"ArrowRight",H:"ArrowUp",B:"ArrowDown"};
const samples=["BBDH","DHHGBH","HDBBHGGG","BBGHGGGHDB","GGGHHGBBDDDB","GGBGGHDHHHBDDH"];
const dirs={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
function oracle(level,positions,dir){
  const [dx,dy]=dirs[dir];
  function step(pos,x,y){
    let col=pos%5+x,row=Math.floor(pos/5)+y;
    if(col<0||col>4||row<0||row>4)return pos;
    const dest=row*5+col;
    return level.walls.includes(dest)?pos:dest;
  }
  const [a,b]=positions, pair=[step(a,dx,dy),step(b,-dx,dy)];
  if(pair[0]===pair[1]||(pair[0]===b&&pair[1]===a))return {pair:positions,reason:"collision"};
  if(pair[0]===a&&pair[1]===b)return {pair:positions,reason:"blocked"};
  return {pair,reason:"moved"};
}
let total=0, blocked=0, collisions=0, singles=0;
assert.throws(()=>r.start(-1),RangeError);
assert.throws(()=>r.start(6),RangeError);
assert.throws(()=>r.start(0.5),RangeError);
assert.equal(r.levels.length,6);
for(let index=0;index<r.levels.length;index++){
  const level=r.levels[index],first=r.start(index);
  assert.equal(new Set(level.walls).size,level.walls.length);
  assert.equal(new Set(level.start).size,2);assert.equal(new Set(level.goal).size,2);
  assert.ok([...level.walls,...level.start,...level.goal].every(n=>Number.isInteger(n)&&n>=0&&n<25));
  assert.ok([...level.start,...level.goal].every(n=>!level.walls.includes(n)));
  assert.equal(r.undo(first),first);
  assert.equal(r.move(first,"bogus").state,first);
  let sample=first;
  for(const key of samples[index])sample=r.move(sample,keys[key]).state;
  assert.equal(sample.status,"won");
  assert.equal(r.undo(sample).status,"playing");
  const queue=[first],seen=new Set();let won=0,lost=0,shortest=Infinity;
  for(let i=0;i<queue.length;i++){
    const state=queue[i],key=JSON.stringify([state.positions,state.history.length]);
    if(seen.has(key))continue;seen.add(key);
    assert.ok(state.positions.every(n=>n>=0&&n<25&&!level.walls.includes(n)));
    assert.notEqual(state.positions[0],state.positions[1]);
    assert.ok(state.history.length<=level.limit);
    if(state.status==="won"){won++;shortest=Math.min(shortest,state.history.length);assert.deepEqual(state.positions,level.goal);}
    else if(state.status==="lost"){lost++;assert.equal(state.history.length,level.limit);assert.notDeepEqual(state.positions,level.goal);}
    else {
      assert.ok(state.history.length<level.limit);assert.notDeepEqual(state.positions,level.goal);
      for(const dir of Object.keys(dirs)){
        const before=JSON.stringify(state),expected=oracle(level,state.positions,dir),actual=r.move(state,dir);
        assert.equal(JSON.stringify(state),before);assert.equal(actual.reason,expected.reason);
        assert.deepEqual(actual.state.positions,expected.pair);
        if(expected.reason==="moved"){
          if(expected.pair.filter((n,j)=>n===state.positions[j]).length===1)singles++;
          assert.equal(actual.state.history.length,state.history.length+1);
          assert.deepEqual(r.undo(actual.state),state);
          queue.push(actual.state);
        } else {
          assert.equal(actual.state,state);
          if(expected.reason==="blocked")blocked++;else collisions++;
        }
      }
    }
    if(state.status!=="playing"){
      for(const dir of Object.keys(dirs))assert.equal(r.move(state,dir).state,state);
      assert.equal(r.undo(state).status,"playing");
    }
  }
  assert.ok(won>0&&lost>0,"all levels need both outcomes");
  assert.equal(shortest,samples[index].length,"sample is a shortest solution");
  total+=seen.size;
  console.log("Banquise",index+1,":",seen.size,"états ; solution minimale",shortest,"coups ;",won,"victoires,",lost,"défaites");
}
assert.ok(blocked&&collisions&&singles);
console.log("Total",total,"états ;",blocked,"blocages doubles,",collisions,"collisions,",singles,"mouvements d’un seul explorateur testés.");
