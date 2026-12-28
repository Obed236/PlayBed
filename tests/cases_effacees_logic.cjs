'use strict';
const assert=require('node:assert/strict'),R=require('../studio/games/cases-effacees/rules.js');
const witnesses=[[3,5,8,11],[0,3,5,13,15],[1,7,9,10,17,21,24],[1,7,9,10,18,21,24],[0,8,11,13,16,20,27,31,34],[0,3,5,8,12,16,20,23,25,27,34]];
// Independent oracle: enumerate legal row bitmasks, track visible values by
// column, check orthogonal connectivity independently; no game solver calls.
function verdict(l,m){
  const n=l.size,unique=line=>{const a=line.filter(i=>m[i]!==1).map(i=>l.values[i]);return new Set(a).size===a.length;};
  let dup=false,adj=false;
  for(let r=0;r<n;r++){
    if(!unique(Array.from({length:n},(_,c)=>r*n+c))||!unique(Array.from({length:n},(_,c)=>c*n+r)))dup=true;
    for(let c=0;c<n;c++){const i=r*n+c;if(m[i]===1&&((c<n-1&&m[i+1]===1)||(r<n-1&&m[i+n]===1)))adj=true;}
  }
  const remaining=new Set(m.flatMap((x,i)=>x===1?[]:[i]));
  const total=remaining.size;if(total===0)return {dup,adj,connected:false,won:false};
  const q=[remaining.values().next().value];remaining.delete(q[0]);
  for(let k=0;k<q.length;k++)for(const p of remaining){
    if(Math.abs(Math.floor(p/n)-Math.floor(q[k]/n))+Math.abs(p%n-q[k]%n)===1){remaining.delete(p);q.push(p);}
  }
  const connected=!remaining.size;return {dup,adj,connected,won:connected&&!dup&&!adj};
}
function exhaustive(l){
  const n=l.size,solutions=[];let nodes=0;
  const masks=Array.from({length:1<<n},(_,i)=>i).filter(m=>!(m&(m<<1)));
  function visit(rows,columns){
    nodes++;const r=rows.length;
    if(r===n){
      const marks=rows.flatMap(m=>Array.from({length:n},(_,c)=>(m>>c)&1));
      if(verdict(l,marks).won)solutions.push(marks.flatMap((v,i)=>v?[i]:[]));
      return;
    }
    for(const mask of masks){
      if(r&&rows.at(-1)&mask)continue;
      const visible=[];const cols=columns.map(x=>new Set(x));let ok=true;
      for(let c=0;c<n;c++)if(!(mask&(1<<c))){
        const value=l.values[r*n+c];if(visible.includes(value)||cols[c].has(value)){ok=false;break;}
        visible.push(value);cols[c].add(value);
      }
      if(ok)visit([...rows,mask],cols);
    }
  }
  visit([],Array.from({length:n},()=>new Set()));return {nodes,solutions};
}
let comparisons=0,turns=0,hints=0,seed=19291;
for(let i=0;i<6;i++){
  const l=R.LEVELS[i],expected=witnesses[i],n=l.size,N=n*n;
  const {nodes,solutions}=exhaustive(l);assert.deepEqual(solutions,[expected],l.name);
  const witness=R.solve(l);assert.deepEqual(witness.flatMap((v,p)=>v?[p]:[]),expected);
  // Opposite color for each of the 154 cells must be impossible, including
  // unique-number cells; the solver may not assume them white.
  for(let p=0;p<N;p++)assert.equal(R.solve(l,p,1-witness[p]),null);
  for(let trial=0;trial<(n===4?65536:5000);trial++){
    let marks;
    if(n===4)marks=Array.from({length:N},(_,p)=>(trial>>p)&1);
    else marks=Array.from({length:N},()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%3;});
    const v=verdict(l,marks),got=R.inspect(l,marks);
    assert.deepEqual({dup:!!got.duplicates.length,adj:!!got.adjacent.length,connected:got.connected,won:got.won},v);
    comparisons++;
  }
  let state=R.initial(l);assert.equal(R.change(l,state,-1,1),state);assert.equal(R.change(l,state,0,9),state);
  const mark=R.change(l,state,expected[0],2);assert.equal(mark.marks[expected[0]],2);assert.deepEqual(R.undo(mark),state);
  for(const p of expected){
    const old=state,copy=state.marks.slice(),history=JSON.stringify(state.history);
    const h=R.hint(l,state);assert.ok(h&&h.cells.length&&h.text);hints++;
    assert.deepEqual(state.marks,copy);assert.equal(JSON.stringify(state.history),history);
    state=R.change(l,state,p,1);assert.deepEqual(R.undo(state),old);turns++;
  }
  assert.equal(state.status,'won');assert.equal(R.hint(l,state),null);assert.equal(R.change(l,state,0,2),state);assert.equal(R.undo(state).status,'playing');
  const adjacent=R.change(l,R.change(l,R.initial(l),0,1),1,1);assert.deepEqual(R.hint(l,adjacent).cells,[0,1]);
  console.log(l.name,nodes,'branches; solution unique',expected.join(','));
}
console.log(JSON.stringify({comparisons,turns,hints,levels:6}));
