"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/rubans-retournes/rules.js");
const expected={3:48,4:384,5:3840,6:46080};
const key=v=>v.join(",");
function oracleFlip(v,k){const result=v.slice();for(let i=0;i<k;i++)result[i]=-v[k-i-1];return result;}
let states=0,transitions=0;
for(let n=3;n<=6;n++){
 const start=Array.from({length:n},(_,i)=>i+1),queue=[start],d=new Map([[key(start),0]]);
 for(let i=0;i<queue.length;i++){
  const v=queue[i],dist=d.get(key(v));
  for(let k=1;k<=n;k++){
   const w=oracleFlip(v,k),id=key(w);
   if(!d.has(id)){d.set(id,dist+1);queue.push(w);}
  }
 }
 assert.equal(queue.length,expected[n]);
 for(const v of queue){
  const before=v.slice(),distance=d.get(key(v));assert.equal(R.distance(v),distance);
  assert.equal(R.won(v),distance===0);
  for(let k=1;k<=n;k++){
   const next=R.flip(v,k);assert.deepEqual(next,oracleFlip(v,k));assert.deepEqual(R.flip(next,k),v);
   transitions++;
  }
  const h=R.hint(v);if(distance===0)assert.equal(h,null);
  else assert.equal(d.get(key(oracleFlip(v,h))),distance-1);
  assert.deepEqual(v,before);states++;
 }
}
assert.deepEqual(R.LEVELS.map(l=>l.optimum),[3,5,6,8,9,11]);
for(const l of R.LEVELS){
 let state=l.start.slice(),steps=0;assert.equal(R.distance(state),l.optimum);
 while(!R.won(state)&&steps<=l.optimum){state=R.flip(state,R.hint(state));steps++;}
 assert.equal(steps,l.optimum);assert(R.won(state));
}
for(const v of [[],[1,2], [1,1,2],[0,2,3], [1,2,-4], [1,2,3.5], [1,2,3,4,5,6,7]]) {
 assert.equal(R.distance(v),null);assert.equal(R.hint(v),null);assert.equal(R.flip(v,1),null);assert.equal(R.won(v),false);
}
for(const k of [0,4,-1,1.5,"2",NaN])assert.equal(R.flip([1,-3,2],k),null);
console.log("Rubans : six optima exacts, "+states+" états et "+transitions+" transitions comparés à un BFS indépendant");
