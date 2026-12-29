const assert=require("node:assert/strict"),R=require("../studio/games/empreintes-en-rotation/rules.js");
const matrix=(n,a)=>Array.from({length:n},(_,i)=>a.slice(i*n,(i+1)*n));
const transpose=m=>m[0].map((_,j)=>m.map(row=>row[j]));
function oracle(n,a,op){
 const m=matrix(n,a);
 if(op==="right")return transpose(m.slice().reverse()).flat();
 if(op==="left")return transpose(m).reverse().flat();
 if(op==="half")return m.slice().reverse().map(row=>row.slice().reverse()).flat();
 if(op==="mirrorX")return m.map(row=>row.slice().reverse()).flat();
 if(op==="mirrorY")return m.slice().reverse().flat();
 throw Error("unknown");
}
const ops=["right","left","half","mirrorX","mirrorY"];
let transforms=0;
for(const n of [3,4,5]){
 const count=n===3?512:1024;
 for(let i=0;i<count;i++){
  const a=Array.from({length:n*n},(_,j)=>n===3?(i>>j)&1:((Math.imul(i+1,0x45d9f3b)^Math.imul(j+13,0x119de1f3))>>((j+i)%23))&1);
  const old=a.slice();
  for(const op of ops){
   const b=R.transform(n,a,op);assert.deepEqual(b,oracle(n,a,op));assert.equal(b.reduce((x,y)=>x+y),a.reduce((x,y)=>x+y));transforms++;
  }
  assert.deepEqual(R.transform(n,R.transform(n,a,"right"),"left"),a);
  assert.deepEqual(R.transform(n,R.transform(n,a,"mirrorX"),"mirrorX"),a);
  assert.deepEqual(a,old);
 }
}
for(const l of R.LEVELS){
 const goal=l.ops.reduce((a,op)=>oracle(l.n,a,op),l.pattern);
 assert.deepEqual(R.target(l),goal);assert.notDeepEqual(goal,l.pattern);assert(goal.includes(0)&&goal.includes(1));
 let state=R.fresh(l);assert(!R.evaluate(l,state).won);
 for(let i=0;i<goal.length;i++)if(goal[i])state=R.toggle(l,state,i);
 assert(R.evaluate(l,state).won);assert.equal(R.hint(l,state),null);
 for(let i=0;i<goal.length;i++){
  const wrong=R.toggle(l,state,i);assert.deepEqual(R.evaluate(l,wrong).wrong,[i]);assert.deepEqual(R.hint(l,wrong),{index:i,value:goal[i]});
 }
 assert.equal(R.toggle(l,state,-1),null);assert.equal(R.toggle(l,state,goal.length),null);
 assert.equal(R.evaluate(l,[]),null);
}
assert.equal(R.transform(3,Array(9).fill(0),"invalid"),null);
assert.equal(transforms,12800);
console.log("Empreintes : 6 cibles distinctes, "+transforms+" transformations comparées à une transposition indépendante");
