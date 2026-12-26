'use strict';
const assert=require('node:assert/strict');
const api=require('../studio/games/signaux-du-port/rules');
const word=lamps=>lamps.reduce((n,lit,i)=> n|(lit<<i),0);
const indices=word=>Array.from({length:16},(_,i)=>i).filter(i=>word&(1<<i));
const masks=Array.from({length:16},(_,i)=>(0xf<<(4*(i>>2)))|(0x1111<<(i%4)));
// Independent linear-map oracle: enumerate each parity vector exactly once,
// recursively using the lowest set bit. No use of game.toggled in the oracle.
const effects=new Uint16Array(65536), inverse=new Map([[0,0]]);
for(let n=1;n<65536;n++){
 const low=n&-n, i=31-Math.clz32(low);
 effects[n]=effects[n^low]^masks[i];
 assert(!inverse.has(effects[n]),'linear map must be bijective');
 inverse.set(effects[n],n);
}
assert.equal(inverse.size,65536);
let moves=0,paths=0;
function permute(a,fn,n=0){
 if(n===a.length){fn(a);return;}
 for(let i=n;i<a.length;i++){[a[n],a[i]]=[a[i],a[n]];permute(a,fn,n+1);[a[n],a[i]]=[a[i],a[n]];}
}
function follow(level,route,expected){
 let s=api.start(level),g=word(s.lamps),stack=[];
 for(const cell of route){
  assert.equal(s.status,'playing');
  const before=JSON.stringify(s);stack.push(s);
  g^=masks[cell]; const next=api.press(s,cell).state;
  assert.equal(JSON.stringify(s),before);
  assert.equal(word(next.lamps),g);assert.equal(api.litCount(next),indices(g).length);
  assert.equal(next.presses,s.presses+1);
  assert.deepEqual(api.undo(next),s);s=next;moves++;
 }
 assert.equal(s.status,expected);
 assert.equal(api.press(s,1).state,s);
 while(stack.length){s=api.undo(s);assert.deepEqual(s,stack.pop());}
 assert.deepEqual(s,api.start(level));paths++;
}
api.levels.forEach((level,i)=>{
 const start=api.start(i),goal=65535^word(start.lamps),solution=indices(inverse.get(goal));
 assert.equal(solution.length,[3,4,5,5,6,7][i]);
 assert.equal(level.budget,solution.length+2);
 permute(solution.slice(),route=>follow(i,route,'won'));
 // Exact budget solution: spend a reversible pair before the minimum path.
 const redundant=indices(65535^inverse.get(goal))[0];
 follow(i,[redundant,redundant,...solution],'won');
 // Repeat one cell to waste the entire budget: no goal before terminal.
 follow(i,Array(level.budget).fill(redundant),'lost');
 for(const cell of [-1,16,2.2,NaN,null,'0',Infinity]){
  assert.equal(api.press(start,cell).state,start);
 }
 for(let cell=0;cell<16;cell++){
  const result=api.press(start,cell).state;
  assert.equal(word(result.lamps),word(start.lamps)^masks[cell]);
  assert.equal(word(result.lamps)^word(start.lamps),masks[cell]);
  assert.equal(indices(masks[cell]).length,7);
 }
});
console.log(inverse.size,'parités,',paths,'parcours',moves,'transitions vérifiées');
