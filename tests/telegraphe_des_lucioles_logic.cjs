"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/telegraphe-des-lucioles/rules.js");
const expected=[[0,1,0],[0,1,1],[0,1,1,1],[1,1,0,1],[1,0,0,1,0],[0,1,0,1,0,1]];
const table={ET:{"00":0,"01":0,"10":0,"11":1},OU:{"00":0,"01":1,"10":1,"11":1},XOR:{"00":0,"01":1,"10":1,"11":0}};
let checked=0;
function oracle(level,bits){
 const values=bits.slice();
 for(const [op,a,b] of level.gates)values.push(table[op][String(values[a])+values[b]]);
 return {values,outputs:level.outputs.map(i=>values[i])};
}
R.LEVELS.forEach((l,i)=>{
 assert.deepEqual(R.solve(l),[expected[i]],l.name);
 const initial=R.fresh(l);assert.equal(R.evaluate(l,initial).won,false);
 let n=0;
 const columns=[];
 for(let mask=0;mask<2**l.n;mask++){
  const bits=Array.from({length:l.n},(_,j)=>(mask>>j)&1),old=bits.slice();
  const a=oracle(l,bits),b=R.evaluate(l,bits);assert.deepEqual(a.values,b.values);assert.deepEqual(a.outputs,b.outputs);
  const win=a.outputs.every((v,j)=>v===l.targets[j]);assert.equal(b.won,win);if(win)n++;
  columns.push(a.values);
  assert.deepEqual(bits,old);
  const hint=R.hint(l,bits);
  if(win)assert.equal(hint,null);else{
    assert.equal(hint.value,expected[i][hint.index]);assert.notEqual(hint.value,bits[hint.index]);
    assert.deepEqual(bits,old);
  }
  checked++;
 }
 assert.equal(n,1);
 const signatures=Array.from({length:l.n+l.gates.length},(_,j)=>columns.map(row=>row[j]).join(""));
 assert.equal(new Set(signatures).size,signatures.length);assert(signatures.every(s=>s.includes("0")&&s.includes("1")));
 assert.equal(R.evaluate(l,[...initial,0]),null);assert.equal(R.evaluate(l,initial.map(()=>2)),null);
 for(const invalid of [-1,l.n,0.5,"0",NaN])assert.equal(R.toggle(l,initial,invalid),null);
 let bits=initial;const history=[];
 for(let step=0;step<l.n;step++){const h=R.hint(l,bits);if(!h)break;history.push(bits);bits=R.toggle(l,bits,h.index);}
 assert.deepEqual(bits,expected[i]);assert(R.evaluate(l,bits).won);assert(history.every(a=>a!==bits));
});
assert.equal(checked,144);
console.log("Télégraphe : 6 solutions uniques, "+checked+" affectations exhaustives comparées à une table indépendante, indices et invalides OK");
