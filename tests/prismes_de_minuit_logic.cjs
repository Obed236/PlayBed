"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/prismes-de-minuit/rules.js");
const samples=[
  ["A4","D4"],["A3","C3","C6"],["B1","C3","C5","D5"],
  ["C1","C2","E2","E3","D6"],["E1","E3","A4","F4","A5","F5"],
  ["B2","C2","A3","C3","D4","D5","B6"]
];
// Independent cardinal-direction oracle: E=0,S=1,W=2,N=3.
// A descending mirror maps E→S and N→W; ascending E→N, S→W.
function oracle(map,bits){
  let x=0,y=map.row,dir=0;
  const path=[],seen=new Set(),offsets=[[1,0],[0,1],[-1,0],[0,-1]];
  while(x>=0&&x<6&&y>=0&&y<6){
    const key=(y*6+x)*4+dir;
    if(seen.has(key))return {path,hit:false,loop:true,active:map.gems.filter(p=>path.includes(p)),won:false};
    seen.add(key);const pos=y*6+x;path.push(pos);
    const i=map.mirrors.indexOf(pos);
    if(i>=0)dir=(bits[i]?[1,0,3,2]:[3,2,1,0])[dir];
    const [dx,dy]=offsets[dir];x+=dx;y+=dy;
    assert.ok(path.length<=144);
  }
  const hit=map.exit[0]===x&&map.exit[1]===y,active=map.gems.filter(p=>path.includes(p));
  return {path,hit,loop:false,x,y,active,won:hit&&active.length===map.gems.length};
}
assert.throws(()=>r.start(-1),RangeError);assert.throws(()=>r.start(6),RangeError);assert.equal(r.maps.length,6);
let total=0,incomplete=0,allWithoutExit=0,turns=0;
for(let i=0;i<r.maps.length;i++){
  const map=r.maps[i],first=r.start(i),n=map.mirrors.length;
  assert.equal(new Set([...map.mirrors,...map.gems]).size,n+3);
  assert.ok([...map.mirrors,...map.gems].every(p=>Number.isInteger(p)&&p>=0&&p<36));
  assert.equal(map.gems.length,3);assert.equal(map.initial.length,n);assert.equal(first.ray.won,false);
  assert.throws(()=>r.trace(map,[2]),RangeError);
  const winBits=[];
  for(let mask=0;mask<2**n;mask++){
    const bits=Array.from({length:n},(_,j)=>(mask>>j)&1),actual=r.trace(map,bits);
    assert.deepEqual(actual,oracle(map,bits));
    if(actual.hit&&!actual.won)incomplete++;
    if(actual.active.length===3&&!actual.hit)allWithoutExit++;
    if(actual.won)winBits.push(bits);
    const arbitrary={index:i,bits,turns:5,ray:actual};
    for(let j=0;j<n;j++){
      const before=JSON.stringify(arbitrary),next=r.rotate(arbitrary,j);
      assert.equal(JSON.stringify(arbitrary),before);
      if(actual.won)assert.strictEqual(next,arbitrary);
      else{
        assert.equal(next.turns,6);assert.equal(next.bits[j],bits[j]^1);
        assert.equal(next.bits.filter((v,k)=>v!==bits[k]).length,1);
        assert.deepEqual(next.ray,oracle(map,next.bits));turns++;
      }
    }
    for(const bad of [-1,n,0.5,"0",NaN])assert.strictEqual(r.rotate(arbitrary,bad),arbitrary);
    total++;
  }
  assert.equal(winBits.length,1,"unique winning orientation");
  let s=first;
  for(const coord of samples[i]){
    const j=map.mirrors.findIndex(p=>r.coord(p)===coord);assert.ok(j>=0);
    s=r.rotate(s,j);
  }
  assert.equal(s.ray.won,true);assert.equal(s.ray.active.length,3);assert.equal(s.turns,samples[i].length);
  assert.deepEqual(s.bits,winBits[0]);
  assert.equal(winBits[0].filter((v,j)=>v!==first.bits[j]).length,samples[i].length);
  console.log("Chambre",i+1,":",2**n,"orientations, une solution unique,",s.turns,"rotations minimales");
}
assert.equal(total,504);assert.equal(incomplete,0);assert.ok(allWithoutExit>0);
// The six designed maps each have a unique target-exit trajectory. A
// synthetic test verifies that exit alone never satisfies the win predicate.
const exitOnly={row:0,exit:[6,0],mirrors:[],initial:[],gems:[0,1,7]};
assert.deepEqual(r.trace(exitOnly,[]),oracle(exitOnly,[]));
assert.equal(r.trace(exitOnly,[]).hit,true);assert.equal(r.trace(exitOnly,[]).won,false);
console.log("Total",total,"orientations,",turns,"transitions légales,",allWithoutExit,"trajets avec trois cristaux sans sortie ; tous les trajets correspondent à un moteur indépendant.");
