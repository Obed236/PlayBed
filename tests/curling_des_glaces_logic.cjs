"use strict";
const assert=require("node:assert/strict"),R=require("../studio/games/curling-des-glaces/rules.js");
const stone=(id,team,x,y)=>({id,team,x,y});
function oracle(stones){
 const valid=stones.map(s=>({team:s.team,d2:s.x*s.x+(s.y-18)**2})).filter(s=>s.d2<=(1.83+.17)**2);
 const near=[0,1].map(t=>Math.min(Infinity,...valid.filter(s=>s.team===t).map(s=>s.d2)));
 if(near[0]===near[1])return [0,0];
 const a=near[0]<near[1]?0:1,op=Math.sqrt(near[1-a]),n=valid.filter(s=>s.team===a&&Math.sqrt(s.d2)<op-1e-8).length;
 return a===0?[n,0]:[0,n];
}
for(const stones of [[],[stone(1,0,0,18)],[stone(1,0,0,18),stone(2,1,0,18.2),stone(3,0,.1,18)],[stone(1,0,.1,18),stone(2,1,-.1,18)],[stone(1,1,1.99,18),stone(2,1,2.01,18)]]){
 assert.deepEqual(R.score(stones),oracle(stones));
}
const basic={aim:0,power:7,curl:0,sweep:0};
let tested=0;
for(let aim=-10;aim<=10;aim++)for(let power=1;power<=10;power++)for(const curl of [-1,0,1])for(const sweep of [0,1,2]){
 const shot={aim,power,curl,sweep},out=R.launch([],shot,0,true),again=R.launch([],shot,0);
 assert.deepEqual(out.stones,again.stones);assert.deepEqual(out.frames.at(-1),out.stones);
 for(const s of out.stones){assert(Number.isFinite(s.x)&&Number.isFinite(s.y));assert(Math.abs(s.x)+R.R<R.EDGE);assert(s.y-R.R<=R.BACK);assert(s.y-R.R>=R.HOG-1e-8);}
 tested++;
}
const short=R.launch([], {...basic,power:1},0),straight=R.launch([],basic,0).stones[0],swept=R.launch([],{...basic,sweep:1},0).stones[0];
assert(!short.delivered);assert(swept.y>straight.y);
const cur=R.launch([],{...basic,curl:1},0).stones[0],sweepCur=R.launch([],{...basic,curl:1,sweep:1},0).stones[0];
assert(cur.x>0&&sweepCur.x>0&&sweepCur.x<cur.x);
const contact=R.launch([stone(1,1,0,18)],{...basic,power:9},0,true);
assert(contact.contact);assert(contact.stones.some(s=>s.team===0));assert(!contact.stones.some(s=>s.team===1&&s.y===18));
// Check complete games, scoring per end, hammer rule, local win and blank draw.
for(const mode of ["local","solo"]){
 let s=R.start(mode),ends=0,turns=0;
 for(let e=0;e<R.ENDS;e++){
  let previous=s;
  for(let n=0;n<8;n++){
   const before=s,shot=s.turn===0?{...basic,aim:[0,-4,4,0][s.shots[0]]}:{...basic,power:1};
   assert.equal(s.turn,n%2===0?1-s.hammer:s.hammer);
   Object.freeze(s.stones);Object.freeze(s.shots);const out=R.play(s,shot,true);s=out.state;turns++;
   assert.notEqual(s,before);assert.equal(s.shots[0]+s.shots[1],n+1);
   assert.deepEqual(R.score(s.stones),oracle(s.stones));
   for(let j=0;j<s.stones.length;j++)for(let k=j+1;k<s.stones.length;k++)assert(Math.hypot(s.stones[j].x-s.stones[k].x,s.stones[j].y-s.stones[k].y)>=2*R.R-.001);
  }
  ends++;assert.deepEqual(s.last,oracle(s.stones));assert.equal(s.total[0],previous.total[0]+s.last[0]);assert.equal(s.total[1],previous.total[1]+s.last[1]);
  assert.equal(R.play(s,basic).state,s);
  if(e<2){assert.equal(s.status,"between");s=R.next(s);assert.equal(s.hammer,1);assert.equal(s.stones.length,0);}
 }
 assert.equal(ends,3);assert.equal(turns,24);assert.equal(s.status,"finished");assert.equal(s.winner,0);assert.equal(R.next(s),s);
}
let blank=R.start("local");
for(let e=0;e<3;e++){for(let n=0;n<8;n++)blank=R.play(blank,{...basic,power:1}).state;assert.deepEqual(blank.last,[0,0]);if(e<2){blank=R.next(blank);assert.equal(blank.hammer,1);}}
assert.equal(blank.winner,"draw");
// Deterministic adversary considers board position and improves a draw/takeout.
let solo=R.start();
solo=R.play(solo,basic).state;const b=R.bot(solo);assert.deepEqual(b,R.bot(solo));assert(R.validShot(b));
const reply=R.play(solo,b).state;assert.equal(reply.shots[1],1);assert(R.evaluate(reply.stones,1)>=R.evaluate(solo.stones,1));
assert.notEqual(R.bot(R.start()).power,1);
assert.equal(R.play(solo,{aim:99,power:7,curl:0,sweep:0}).state,solo);
console.log(tested,"lancers exhaustifs, collisions, score indépendant, manches/hammer, victoire et nul, robot déterministe.");

// Independent straight-line oracle for all legal aims, powers and sweep
// strengths. Closed-form discrete friction sum, not a second R.launch.
function straightOracle(shot){
 const dt=.05,drag=.94-shot.sweep*.065,speed=Math.sqrt(2*.94*(8+shot.power*1.4));
 const theta=shot.aim*.012;
 let n=0,dist=0;
 while(speed-n*drag*dt>=.015){
  n++;
  dist+=Math.max(0,speed-n*drag*dt)*dt;
 }
 const x=Math.sin(theta)*dist,y=Math.cos(theta)*dist;
 if(Math.abs(x)+.17>=2.35||y-.17>21.6||y-.17<10)return null;
 return {x,y};
}
for(let aim=-10;aim<=10;aim++)for(let power=1;power<=10;power++)for(let sweep=0;sweep<=2;sweep++){
 const shot={aim,power,curl:0,sweep},expected=straightOracle(shot),out=R.launch([],shot,0);
 assert.equal(out.delivered,Boolean(expected),JSON.stringify(shot));
 if(expected){
  assert(Math.abs(out.stones[0].x-expected.x)<1e-8);
  assert(Math.abs(out.stones[0].y-expected.y)<1e-8);
 }
}
// Regression: the former discrete integrator skipped this grazing collision
// because the endpoints of its 0.05 s step were outside the stone.
const grazing=R.launch([stone(1,1,.339,10.25)],basic,0,true);
assert(grazing.contact);
assert(grazing.stones.some(s=>s.id===1&&Math.hypot(s.x-.339,s.y-10.25)>1e-5));
assert(!R.launch([stone(1,1,.341,10.25)],basic,0).contact);
assert(R.launch([stone(1,1,0,10.25)],{...basic,power:4},0).contact);
const back=R.launch([], {...basic,power:10,sweep:2},0);
assert(!back.delivered);
const side=R.launch([], {...basic,power:10,aim:10,curl:1,sweep:2},0);
assert(!side.delivered);
// Hammer must change both ways and persist through a blank end.
let switching=R.start("local");
for(let i=0;i<8;i++)switching=R.play(switching,switching.turn===0?{...basic,power:1}:basic).state;
assert(switching.last[1]>0&&switching.last[0]===0);
switching=R.next(switching);
assert.equal(switching.hammer,0);
assert.equal(switching.turn,1);
for(let i=0;i<8;i++){
 assert.equal(switching.turn,i%2===0?1:0);
 switching=R.play(switching,{...basic,power:1}).state;
}
assert.deepEqual(switching.last,[0,0]);
switching=R.next(switching);
assert.equal(switching.hammer,0);
assert.equal(switching.turn,1);
// Independent scoring and geometry across deterministic complete matches.
let seed=123,random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
let transitions=0;
for(let game=0;game<500;game++){
 let state=R.start("local");
 while(state.status!=="finished"){
  if(state.status==="between"){state=R.next(state);continue;}
  const shot={aim:Math.floor(random()*21)-10,power:4+Math.floor(random()*7),curl:Math.floor(random()*3)-1,sweep:Math.floor(random()*3)};
  const before=JSON.stringify(state);
  const out=R.play(state,shot);
  assert.equal(JSON.stringify(state),before);
  state=out.state;transitions++;
  assert.deepEqual(R.score(state.stones),oracle(state.stones));
  for(let i=0;i<state.stones.length;i++){
   const a=state.stones[i];
   assert(Math.abs(a.x)+R.R<R.EDGE&&a.y-R.R<=R.BACK&&a.y>=0);
   for(let j=i+1;j<state.stones.length;j++)assert(Math.hypot(a.x-state.stones[j].x,a.y-state.stones[j].y)>=2*R.R-.001);
  }
 }
 assert([0,1,"draw"].includes(state.winner));
}
// The robot's rating is independently computed for every candidate shot.
function rating(stones,team){
 const points=oracle(stones),own=stones.filter(s=>s.team===team).map(s=>Math.hypot(s.x,s.y-18)),other=stones.filter(s=>s.team!==team).map(s=>Math.hypot(s.x,s.y-18));
 return (points[team]-points[1-team])*14+5*(Math.min(4,...other)-Math.min(4,...own))
   +own.reduce((sum,d)=>sum+Math.max(0,2-d),0)-other.reduce((sum,d)=>sum+Math.max(0,2-d),0);
}
for(const stones of [[],[stone(1,0,0,18)],[stone(1,0,.4,18),stone(2,1,-1.2,18.3)]]){
 const state={...R.start(),turn:1,stones},shot=R.bot(state);
 assert.deepEqual(shot,R.bot(state));
 const result=R.launch(stones,shot,1),value=rating(result.stones,1)+(result.delivered?.01:0);
 for(let power=4;power<=10;power++)for(let aim=-10;aim<=10;aim+=2)for(const curl of [-1,0,1])for(const sweep of [0,1,2]){
  const trial=R.launch(stones,{aim,power,curl,sweep},1);
  assert(rating(trial.stones,1)+(trial.delivered?.01:0)<=value+1e-8);
 }
 assert(rating(result.stones,1)>rating(stones,1));
 if(stones.length===1)assert(result.contact,"robot doit déblayer la pierre centrale adverse");
}
console.log("630 glisses analytiques, contact rasant, sortie, deux changements de dernier lancer, "+transitions+" transitions de matchs, robot optimal parmi ses 693 candidats vérifiés.");
