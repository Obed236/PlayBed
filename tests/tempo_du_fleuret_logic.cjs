"use strict";
const assert=require("node:assert/strict"), A=require("../studio/games/tempo-du-fleuret/rules.js");
const commands=["avance","retrait","fente","parade","feinte"];
const signature=s=>JSON.stringify([s.distance,s.priority,s.score,s.rest,s.turn,s.idle,s.status]);
function ref(s,a,b){
 const moves=[a,b], steps={avance:-1,retrait:1,fente:0,parade:0,feinte:0};
 const dist=Math.max(1,Math.min(4,s.distance+steps[a]+steps[b]));
 const attack={"fente/fente":s.priority,"fente/avance":0,"fente/retrait":0,"fente/feinte":0,"fente/parade":1,
  "avance/fente":1,"retrait/fente":1,"feinte/fente":1,"parade/fente":0,"feinte/parade":0,"parade/feinte":1};
 const point=dist<3?(attack[a+"/"+b]??null):null;
 const tempo={fente:0,retrait:1,parade:1,avance:2,feinte:3};
 const newPriority=point!==null?1-point:tempo[a]>tempo[b]?0:tempo[b]>tempo[a]?1:1-s.priority;
 const idle=point!==null||s.idle===2?0:s.idle+1;
 const score=s.score.map((n,i)=>n+(i===point?1:0));
 const turn=s.turn+1,done=turn===24||score.includes(5);
 return {distance:point!==null?3:s.idle===2?1:dist,priority:newPriority,score,
  rest:point!==null?[false,false]:moves.map(m=>m==="fente"),turn,idle,
  status:done?score[0]>score[1]?"won":score[1]>score[0]?"lost":"draw":"playing"};
}
let todo=new Map([[signature(A.start()),A.start()]]),states=0,transitions=0,finals={won:0,lost:0,draw:0},reasons=new Set();
for(let tick=0;tick<=24;tick++){
 const next=new Map();
 for(const s of todo.values()){
  states++;
  if(s.status!=="playing"){
   finals[s.status]++;assert.strictEqual(A.play(s,"avance").state,s);continue;
  }
  for(const a of commands)for(const b of commands){
   const out=A.exchange(s,a,b);
   const invalid=(a==="fente"&&s.rest[0])||(b==="fente"&&s.rest[1])||(s.distance===4&&(a==="retrait"||b==="retrait"));
   if(invalid){assert.equal(out.reason,"refused");assert.strictEqual(out.state,s);continue;}
   const expect=ref(s,a,b);assert.equal(signature(out.state),signature(expect));
   assert.ok(out.state.score[0]+out.state.score[1]<=out.state.turn);
   transitions++;reasons.add(out.reason);next.set(signature(out.state),out.state);
   // Symmetry under swapping players and priority.
   const swap=t=>({...t,priority:1-t.priority,score:[...t.score].reverse(),rest:[...t.rest].reverse(),
     status:t.status==="won"?"lost":t.status==="lost"?"won":t.status});
   assert.equal(signature(A.exchange(swap(s),b,a).state),signature(swap(out.state)));
  }
 }
 todo=next;
}
assert.ok(finals.won&&finals.lost&&finals.draw);
assert.equal(reasons.size,6);
assert.throws(()=>A.start(-1),RangeError);
assert.strictEqual(A.play(A.start(),"invalid").state.status,"playing");
// Seeded real robot: one prechosen action for every human choice, no input leak,
// legal moves only, exact history, all terminal types achievable.
const fixtures={}, outcomes={won:0,lost:0,draw:0};
for(let i=0;i<300;i++){
 let s=A.start((i*1234567)>>>0),seq=[];
 while(s.status==="playing"){
  const bot=A.robot(s);assert.deepEqual(bot,A.robot(s));assert.ok(A.legal(s,1).includes(bot.action));
  const options=A.legal(s,0);
  for(const a of options)assert.equal(A.play(s,a).state.last.moves[1],bot.action);
  const a=options[(Math.imul(i+1,31)+Math.imul(s.turn+1,17)+s.seed%13)%options.length];
  seq.push(a);s=A.play(s,a).state;
 }
 outcomes[s.status]++;
 if(!fixtures[s.status])fixtures[s.status]={seed:(i*1234567)>>>0,seq,score:s.score};
}
assert.ok(outcomes.won&&outcomes.lost&&outcomes.draw);
console.log({states,transitions,finals,reasons:[...reasons],outcomes,fixtures});
let tactical=0;
for(let i=0;i<300;i++){
 let s=A.start((i*1234567)>>>0);
 while(s.status==="playing"){
  const a=s.distance>2?(s.distance===3&&!s.rest[0]?"fente":"avance"):
    s.rest[1]&&!s.rest[0]?"fente":s.rest[0]?"parade":s.priority===0?"fente":"parade";
  s=A.play(s,a).state;
 }
 tactical+=Number(s.status==="won");
}
assert.ok(tactical>outcomes.won*2);console.log("Lecture de la distance, récupération et initiative :",tactical,"/ 300 victoires contre",outcomes.won,"/ 300 sans lecture.");
// Independent random source: the human's unstructured policy never reads
// the bot's seed, current action or future draws. Compare to a public-state policy.
function freeze(s){Object.freeze(s.score);Object.freeze(s.rest);Object.freeze(s.history);if(s.last){Object.freeze(s.last.moves);Object.freeze(s.last);}return Object.freeze(s);}
let independent={random:{won:0,lost:0,draw:0},tactical:{won:0,lost:0,draw:0}};
for(let sample=0;sample<512;sample++)for(const strategy of ['random','tactical']){
 let source=(0x9e3779b9^Math.imul(sample+1,0x85ebca6b))>>>0;
 let s=A.start((Math.imul(sample+17,2654435761))>>>0);
 while(s.status==='playing'){
  const before=JSON.stringify(s),legal=A.legal(s,0),chosen=A.robot(s);freeze(s);
  source=(Math.imul(source,1103515245)+12345)>>>0;
  let a=legal[Math.floor(source/4294967296*legal.length)];
  if(strategy==='tactical')a=s.distance===4?'avance':s.distance===3?(s.rest[0]?'avance':'fente'):s.rest[0]?'parade':s.rest[1]||s.priority===0?'fente':'parade';
  assert.ok(legal.includes(a));
  const result=A.play(s,a).state;
  assert.equal(JSON.stringify(s),before);
  assert.equal(result.seed,(Math.imul(s.seed,1664525)+1013904223)>>>0);
  assert.equal(result.last.moves[1],chosen.action);
  assert.deepEqual(result.history,s.history.map((n,i)=>n+(commands[i]===a?1:0)));
  assert.equal(result.turn,s.turn+1);assert.ok(result.turn<=A.LIMIT);
  assert.ok(result.score.every(n=>n>=0&&n<=A.POINTS));
  s=result;
 }
 assert.deepEqual(A.legal(s,0),[]);assert.deepEqual(A.legal(s,1),[]);assert.equal(A.robot(s),null);
 for(const a of commands){assert.strictEqual(A.play(s,a).state,s);assert.strictEqual(A.exchange(s,a,a).state,s);}
 independent[strategy][s.status]++;
}
assert.ok(independent.tactical.won>independent.random.won*2);
assert.ok(independent.tactical.won<512&&independent.random.lost>0&&independent.random.draw>0);
console.log('Independent seeded samples with immutable states, no seed/history leak:',independent);
