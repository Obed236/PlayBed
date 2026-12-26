"use strict";
const assert=require("node:assert/strict");
const A=require("../studio/games/atelier-des-plis/rules.js");

// Independent fixtures, with a different positional oracle: one coordinate
// per original square, not one array of layers per current square.
const fixtures=[
  [4,1,1,[5,6],[["left",2]],[2]],
  [4,2,1,[5,6,9,10],[["left",2],["top",2]],[0]],
  [4,2,1,[8,9,12,13],[["left",1],["bottom",1]],[6]],
  [4,2,2,[2,3,6,7,14,15],[["right",1],["top",1]],[2,8]],
  [6,2,1,[0,3,6,9],[["left",2],["top",1]],[1]],
  [6,2,2,[2,5,15,16,21,22,32,35],[["bottom",3],["right",2]],[2,11]],
  [6,3,1,[12,13,16,17,30,31,34,35],[["left",3],["bottom",2],["right",1]],[5]],
  [6,3,2,[2,3,20,21,24,29,30,35],[["top",2],["left",3],["bottom",1]],[3,8]],
];
const integerRange=n=>Array.from({length:n},(_,i)=>i);
const startOracle=n=>({rows:n,cols:n,points:integerRange(n*n).map(i=>[i%n,Math.floor(i/n)]),folds:0});
function options(o,F){
  if(o.folds===F)return [];
  const moves=[];
  for(const [side,length] of [["left",o.cols],["right",o.cols],["top",o.rows],["bottom",o.rows]])
    for(let d=1;d*2<=length;d++)moves.push({side,depth:d});
  return moves;
}
function reflect(o,side,depth){
  const vertical=side==="top"||side==="bottom",leading=side==="left"||side==="top";
  const length=vertical?o.rows:o.cols;
  assert(depth>0&&2*depth<=length);
  // Represent the crease between square centres as a half integer.
  const crease=leading?depth-.5:length-depth-.5;
  const points=o.points.map(old=>{
    const xy=[...old],axis=vertical?1:0;
    const rel=xy[axis]-crease;
    // Fold one half-space across the crease, then rebase the rectangle.
    xy[axis]=crease+(leading?Math.abs(rel):-Math.abs(rel))-(leading?depth:0);
    return xy;
  });
  return {rows:o.rows-Number(vertical)*depth,cols:o.cols-Number(!vertical)*depth,points,folds:o.folds+1};
}
function stacks(o){
  const cells=Array.from({length:o.rows*o.cols},()=>[]);
  o.points.forEach(([x,y],i)=>{
    assert(Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&x<o.cols&&y>=0&&y<o.rows);
    cells[y*o.cols+x].push(i);
  });
  return cells;
}
let checkedFolds=0,checkedPunches=0,checkedStates=0,losses=0,wins=0;
function checkState(s,o,n){
  assert.equal(s.rows,o.rows);assert.equal(s.cols,o.cols);assert.equal(s.folds,o.folds);
  assert.deepEqual(s.cells,stacks(o));
  assert(s.cells.every(c=>c.length>0));
  assert.deepEqual(s.cells.flat().sort((a,b)=>a-b),integerRange(n*n));
}
function comparePunch(s,o,used,target,limit,stats){
  for(let i=0;i<o.rows*o.cols;i++){
    const before=JSON.stringify(s);
    const action=A.punch(s,i);
    assert.equal(JSON.stringify(s),before);
    if(used.includes(i)||s.status!=="playing"){
      assert.equal(action.state,s);assert.equal(action.reason,"refused");continue;
    }
    const nextUsed=[...used,i];
    const holes=o.points.flatMap(([x,y],idx)=>nextUsed.includes(y*o.cols+x)?[idx]:[]);
    const extra=holes.filter(x=>!target.includes(x));
    const status=extra.length?"lost":holes.length===target.length?"won":nextUsed.length===limit?"lost":"playing";
    assert.equal(action.state.status,status);assert.deepEqual(action.state.holes,holes);
    assert.deepEqual(action.state.punched,nextUsed);assert.equal(action.state.punches,nextUsed.length);
    assert.equal(action.state.last.count,o.points.filter(([x,y])=>y*o.cols+x===i).length);
    assert.deepEqual(action.state.cells,s.cells);
    assert.deepEqual(A.matching(action.state),{correct:holes.length-extra.length,extra:extra.length,total:target.length});
    assert.deepEqual(A.legalFolds(action.state),[]);
    assert.deepEqual(A.undo(action.state).state,s);
    assert.equal(A.fold(action.state,"left",1).state,action.state);
    assert.equal(A.punch(action.state,i).state,action.state);
    checkedPunches++;
    if(status==="won"){wins++;stats.wins++;stats.minF=Math.min(stats.minF,o.folds);stats.minP=Math.min(stats.minP,nextUsed.length);}
    if(status==="lost")losses++;
    if(status==="playing")comparePunch(action.state,o,nextUsed,target,limit,stats);
    else assert.equal(A.punch(action.state,(i+1)%(o.rows*o.cols)).state,action.state);
  }
}
function explore(s,o,n,F,P,T,stats){
  checkedStates++;checkState(s,o,n);
  const moves=options(o,F);
  assert.deepEqual(A.legalFolds(s),moves);
  comparePunch(s,o,[],T,P,stats);
  for(const m of moves){
    const before=JSON.stringify(s),q=reflect(o,m.side,m.depth);
    const preview=A.preview(s,m.side,m.depth);
    assert.equal(preview.rows,q.rows);assert.equal(preview.cols,q.cols);
    assert.equal(preview.moving.length,preview.receiving.length);
    assert(preview.moving.every(i=>!preview.receiving.includes(i)));
    const moved=A.fold(s,m.side,m.depth);
    assert.equal(JSON.stringify(s),before);assert.equal(moved.reason,"fold");
    checkState(moved.state,q,n);assert.deepEqual(A.undo(moved.state).state,s);
    checkedFolds++;
    explore(moved.state,q,n,F,P,T,stats);
  }
}
assert.equal(A.levels.length,8);
fixtures.forEach(([n,F,P,T,folds,punches],i)=>{
  const level=A.levels[i];
  assert.deepEqual([level.size,level.folds,level.punches,level.target],[n,F,P,T]);
  assert.equal(new Set(T).size,T.length);
  const initial=A.start(i);
  assert.deepEqual(A.undo(initial).state,initial);
  for(const [side,depth] of [["wrong",1],["left",0],["left",n],["left",.5],["left","1"]]){
    assert.equal(A.preview(initial,side,depth),null);
    assert.equal(A.fold(initial,side,depth).state,initial);
  }
  for(const i of [-1,.5,"1",n*n,NaN])assert.equal(A.punch(initial,i).state,initial);
  const stats={wins:0,minF:Infinity,minP:Infinity};
  explore(initial,startOracle(n),n,F,P,T,stats);
  assert(stats.wins>0,"niveau insoluble");
  assert.equal(stats.minF,F,"un niveau doit exiger tous ses plis");
  assert.equal(stats.minP,P,"un niveau doit exiger toutes ses perforations");
  let s=initial;
  for(const [side,depth] of folds)s=A.fold(s,side,depth).state;
  for(const at of punches)s=A.punch(s,at).state;
  assert.equal(s.status,"won");assert.deepEqual(s.holes,T);
  while(s.history.length)s=A.undo(s).state;
  assert.deepEqual(s,initial);
  console.log(level.name+": "+stats.wins+" parcours gagnants ordonnés, "+F+" pli(s) et "+P+" perforation(s) nécessaires.");
});
assert(losses>0&&wins>0);
assert.throws(()=>A.start(-1),RangeError);
assert.throws(()=>A.start(8),RangeError);
console.log("Atelier des plis : "+checkedStates+" états de pliage, "+checkedFolds+" plis, "+checkedPunches+" perforations, "+wins+" victoires et "+losses+" défaites vérifiés par oracle indépendant.");
