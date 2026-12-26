"use strict";
const A=require("../studio/games/skate-des-dunes/rules.js"),assert=require("node:assert/strict");
const key=s=>JSON.stringify([s.x,s.y,s.speed,s.vy,s.air,s.landed,s.turn,s.status,s.reason]);
function oracle(s,command){
 const L=A.levels[s.index];
 if(s.status!=="playing"||!A.ACTIONS.includes(command)||s.air&&(command==="saut"||command==="grand-saut"))return null;
 const speed=Math.max(1,Math.min(3,s.speed+({freiner:-1,accelerer:1}[command]||0)));
 const launch={saut:3,"grand-saut":4}[command], v=launch||s.vy;
 let inAir=s.air||!!launch, y=s.y,vy=inAir?v-2:0, mask=s.landed,reason="roll",status="playing",last=s.x;
 // Integer-height sweep, using exact scaled numerators for collisions.
 for(let dx=1;dx<=speed&&s.x+dx<=L.length;dx++){
  const x=s.x+dx,h=L.ground[x],rock=L.rocks[x]??0;
  last=x;
  if(inAir){
   const z=s.y*speed+v*dx;
   y=z/speed;
   if(h===null){if(z<0){status="lost";reason="gap";break;}continue;}
   if(rock>0&&z<=speed*(h+rock)){status="lost";reason="rock";y=Math.max(h,y);break;}
   if(z<=speed*h){
    if(v>=0){if(z<speed*h){status="lost";reason="ridge";y=h;break;}continue;}
    if(h>0&&speed===3){status="lost";reason="hard-landing";y=h;break;}
    inAir=false;vy=0;y=h;reason="land";
    L.pads.forEach(([a,b],i)=>{if(x>=a&&x<=b)mask|=1<<i;});
   }
  }else{
   if(h===null||rock){status="lost";reason=h===null?"gap":"rock";if(rock&&h!==null)y=h;break;}
   y=h;
  }
 }
 if(status==="playing"&&last===L.length){status=!inAir&&mask===(1<<L.pads.length)-1?"won":"lost";reason=status==="won"?"finish":inAir?"air-finish":"missed-pad";}
 else if(status==="playing"&&s.turn+1>=L.limit){status="lost";reason="limit";}
 return {x:last,y,speed,vy,air:inAir,landed:mask,turn:s.turn+1,status,reason};
}
let states=0,transitions=0,winning=0,loss=new Set(),paths=[];
for(let i=0;i<A.levels.length;i++){
 const queue=[[A.start(i),[]]], seen=new Set(), wins=[];
 for(let k=0;k<queue.length;k++){
  const [s,path]=queue[k],sig=key(s);
  if(seen.has(sig))continue;seen.add(sig);states++;
  if(s.status!=="playing"){
   assert.strictEqual(A.step(s,"rouler").state,s);
   if(s.status==="won"){wins.push(path);winning++;}else loss.add(s.reason);
   continue;
  }
  for(const a of [...A.ACTIONS,"impossible"]){
   const old=JSON.stringify(s),r=oracle(s,a),out=A.step(s,a);
   assert.equal(JSON.stringify(s),old);
   if(!r){assert.equal(out.reason,"refused");assert.strictEqual(out.state,s);continue;}
   for(const p of ["x","speed","vy","air","landed","turn","status","reason"])assert.equal(out.state[p],r[p],p+" "+sig+" "+a);
   assert.ok(Math.abs(out.state.y-r.y)<1e-8);
   assert.ok(out.state.x>s.x&&out.state.x-s.x<=3);
   assert.ok((out.state.landed&s.landed)===s.landed);
   assert.equal(out.state.trace.length,out.state.x-s.x);
   assert.deepEqual(out.state.trace.map(p=>p[0]),Array.from({length:out.state.x-s.x},(_,k)=>s.x+k+1));
   assert.equal(out.state.trace.at(-1)[1],out.state.y);
   if(out.state.landed!==s.landed){assert.ok(s.air&&s.vy<0,"Landing cannot be awarded while rising");}
   if(out.state.status==="won"){assert.equal(out.state.x,A.levels[i].length);assert.equal(out.state.air,false);assert.equal(out.state.landed,(1<<A.levels[i].pads.length)-1);}

   transitions++;queue.push([out.state,[...path,a]]);
  }
 }
 assert.ok(wins.length);paths.push(wins[0]);console.log(i+1,seen.size,wins.length,wins[0]);
}
assert.ok(loss.size>=6);assert.throws(()=>A.start(99),RangeError);
console.log({states,transitions,winning,loss:[...loss]});
console.log(JSON.stringify(paths));
// A real tangent contact on the third course stays airborne and cannot
// count as a landing. Previously equality on an ascending ledge snapped down.
let tangent=A.start(2);for(const a of ['saut','accelerer','accelerer','rouler','saut','freiner','accelerer','rouler','freiner'])tangent=A.step(tangent,a).state;
const mask=tangent.landed,contact=A.step(tangent,'grand-saut').state;
assert.equal(contact.status,'playing');assert.equal(contact.air,true);assert.equal(contact.landed,mask);assert.deepEqual(contact.trace,[[23,2],[24,4]]);
// Rolling across a landing strip or hitting a swept obstacle cannot teleport.
let swept=A.start(0);swept=A.step(swept,'accelerer').state;swept=A.step(swept,'accelerer').state;
assert.equal(swept.status,'lost');assert.equal(swept.reason,'rock');assert.equal(swept.x,3);assert.deepEqual(swept.trace,[[3,0]]);
assert.strictEqual(A.step(swept,'rouler').state,swept);
console.log('Real tangent and swept obstacle regression fixtures OK');
// Count distinct fastest trajectories, deduplicating commands that produce
// identical physical successor states (e.g. braking already at speed 1).
const minima=[9,14,14],distinctPaths=[1n,26n,17n];
for(let idx=0;idx<A.levels.length;idx++){
 let s=A.start(idx),layer=new Map([[key(s),{s,n:1n}]]),result;
 for(let t=1;t<=A.levels[idx].limit;t++){
  const next=new Map;let wins=0n;
  for(const {s,n} of layer.values()){
   const children=new Map(A.legal(s).map(a=>{const v=A.step(s,a).state;return[key(v),v];}));
   for(const [k,v] of children){if(v.status==='won'){wins+=n;continue;}if(v.status!=='playing')continue;const prev=next.get(k);if(prev)prev.n+=n;else next.set(k,{s:v,n});}
  }
  if(wins){result={t,wins};break;}layer=next;
 }
 assert.deepEqual(result,{t:minima[idx],wins:distinctPaths[idx]});
 console.log(A.levels[idx].name+': '+result.wins+' trajectoires optimales distinctes en '+result.t+' coups, budget '+A.levels[idx].limit);
}
