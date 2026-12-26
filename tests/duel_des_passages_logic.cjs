"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/duel-des-passages/rules.js");
const N=6,C=36,edgePairs=[];
for(let row=0;row<N;row++)for(let col=0;col<N;col++){
  const i=row*N+col;
  if(col<5)edgePairs.push([i,i+1]);
  if(row<5)edgePairs.push([i,i+N]);
}
assert.deepEqual(R.edges,edgePairs);
const index=new Map(edgePairs.map(([a,b],id)=>[a+":"+b,id]));
function edge(a,b){return index.get(Math.min(a,b)+":"+Math.max(a,b));}
function neighbors(a){
  const r=Math.floor(a/N),c=a%N,out=[];
  if(r)out.push(a-N);if(r<5)out.push(a+N);
  if(c)out.push(a-1);if(c<5)out.push(a+1);
  return out;
}
function oracleDistance(s,p,extra=-1,from=s.pos[p]){
  const queue=[[from,0]],seen=new Set([from]);
  for(let i=0;i<queue.length;i++){
    const [a,d]=queue[i];
    if(Math.floor(a/N)===(p===0?0:5))return d;
    for(const b of neighbors(a)){
      const id=edge(a,b);
      if(seen.has(b)||s.walls[id]||id===extra)continue;
      seen.add(b);queue.push([b,d+1]);
    }
  }
  return Infinity;
}
function distances(s,extra=-1){return [oracleDistance(s,0,extra),oracleDistance(s,1,extra)];}
function independentOptions(s){
  if(s.status!=="playing")return [];
  const moves=neighbors(s.pos[s.player]).filter(b=>!s.walls[edge(s.pos[s.player],b)]).map(to=>"m"+to);
  if(s.barriers[s.player])for(let e=0;e<edgePairs.length;e++){
    if(!s.walls[e]&&distances(s,e).every(Number.isFinite))moves.push("w"+e);
  }
  return moves.sort();
}
const actionKey=a=>a.type==="move"?"m"+a.to:"w"+a.edge;
function check(s){
  assert.deepEqual(R.distances(s),distances(s));
  assert.ok(distances(s).every(Number.isFinite),"all states retain routes");
  assert.deepEqual(R.options(s).map(actionKey).sort(),independentOptions(s),"legal actions match independent graph traversal");
  assert.equal(s.ply,s.turns[0]+s.turns[1]);
  assert.ok(Math.abs(s.turns[0]-s.turns[1])<=1);
  assert.ok(s.barriers.every(n=>n>=0&&n<=5));
  if(s.status!=="playing"){assert.equal(s.turns[0],s.turns[1],"all terminal states have equal turns");assert.equal(s.pending,null);}
}
for(const [i,scenario] of R.scenarios.entries()){
  const s=R.start(i,"local",17,0);
  assert.deepEqual(R.distances(s),[oracleDistance(s,0),oracleDistance(s,1)]);
  assert.equal(R.distances(s)[0],R.distances(s)[1],"rotational symmetry of routes");
  for(let id=0;id<edgePairs.length;id++){
    const [a,b]=edgePairs[id],mirrored=edge(C-1-a,C-1-b);
    assert.equal(s.walls[mirrored],s.walls[id],"rotational symmetry of barriers");
  }
  for(let a=0;a<C;a++)for(const [d,b] of Object.entries({N:a-N,E:a+1,S:a+N,O:a-1})){
    const expected=neighbors(a).includes(b)?edge(a,b):-1;
    assert.equal(R.edgeFor(a,d),expected);
  }
  assert.equal(R.edgeFor(-1,"N"),-1);assert.equal(R.edgeFor(0,"bad"),-1);
  assert.equal(s.starter,0);assert.equal(R.start(i,"local",17,1).player,1);
  check(s);
}
// Three ordinary legal actions almost surround A; the last passage must be
// rejected by the rules, even if a player has spare barriers.
let trap=R.start(0,"local",2);
const north=edge(32,26),west=edge(31,32),east=edge(32,33);
trap=R.apply(trap,{type:"wall",edge:north}).state;
trap=R.apply(trap,{type:"wall",edge:west}).state;
assert.equal(trap.player,0);
assert.deepEqual(R.wallPreview(trap,east),{ok:false,reason:"route"});
assert.equal(R.apply(trap,{type:"wall",edge:east}).state,trap);
assert.equal(R.apply(trap,{type:"wall",edge:north}).state,trap);
assert.equal(R.apply(trap,{type:"move",to:33}).reason,"moved");
assert.equal(R.apply(trap,{type:"move",to:26}).state,trap);
assert.equal(R.apply(trap,{type:"move",to:0}).state,trap);
assert.equal(R.apply(trap,{type:"wall",edge:1.5}).state,trap);
const exhausted={...trap,barriers:[0,trap.barriers[1]]};
assert.equal(R.wallPreview(exhausted,east).reason,"stock");
assert.ok(R.options(exhausted).every(a=>a.type==="move"));
// Equal-turn result logic: draw if both reach in five moves, regardless of
// starter; victory when the other misses the response. A can cross B's cell.
function straight(s,divert){
  while(s.status==="playing"){
    const p=s.player;
    let to=s.pos[p]+(p===0?-6:6);
    if(divert===p&&s.turns[p]===0)to=s.pos[p]+(p===0?1:-1);
    const out=R.apply(s,{type:"move",to});assert.notEqual(out.reason,"refused");
    s=out.state;
    if(s.pending!==null){
      assert.equal(s.status,"playing");assert.equal(s.pending,s.starter);
      assert.equal(s.turns[s.pending],s.turns[1-s.pending]+1);
    }
  }
  return s;
}
for(const starter of [0,1]){
  const draw=straight(R.start(0,"local",10,starter),null);
  assert.equal(draw.status,"draw");assert.equal(draw.ply,10);check(draw);
  for(const p of [0,1]){
    const final=straight(R.start(0,"local",10,starter),1-p);
    assert.equal(final.winner,p);check(final);
    assert.equal(R.apply(final,{type:"wall",edge:12}).state,final);
    assert.equal(R.apply(final,{type:"move",to:17}).state,final);
    assert.equal(R.robot(final),null);
  }
}
// Shared cells can be crossed without blocking, with legal topology.
let crossing=R.start(0,"local",6);
for(const to of [33,9,27,15,21,21]){
  const out=R.apply(crossing,{type:"move",to});assert.notEqual(out.reason,"refused");crossing=out.state;
}
assert.equal(crossing.pos[0],crossing.pos[1]);
assert.ok(R.legalMoves(crossing).includes(15));
// Repeated lateral moves end the match after exactly fifty turns each.
let cap=R.start(0,"local",1);
while(cap.status==="playing"){
  const p=cap.player;
  const to=p===0?(cap.pos[p]===32?33:32):(cap.pos[p]===3?2:3);
  cap=R.apply(cap,{type:"move",to}).state;
}
assert.equal(cap.status,"draw");assert.equal(cap.ply,100);check(cap);
assert.deepEqual(R.start(0,"local",1),R.start(0,"local",1),"restart produces an independent identical initial position");
assert.equal(R.start(0,"local",1).barriers[0],5);
assert.throws(()=>R.start(9));assert.throws(()=>R.start(0,"online"));assert.throws(()=>R.start(0,"solo",-1));assert.throws(()=>R.start(0,"solo",1,2));
// Diverse real state transitions, legal wall previews compared with the
// independent route oracle, no mutation on accepted or rejected actions.
let seed=315091,transitions=0,wallCount=0,states=0;
const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed;};
for(let game=0;game<24;game++){
  let s=R.start(game%3,"local",rand(),game%2);
  while(s.status==="playing"){
    check(s);states++;
    const all=R.options(s),moves=all.filter(a=>a.type==="move"),walls=all.filter(a=>a.type==="wall");
    const choices=walls.length&&rand()%4===0?walls:moves;
    const a=choices[rand()%choices.length],before=JSON.stringify(s);
    if(a.type==="wall"){
      assert.deepEqual(R.wallPreview(s,a.edge).distances,distances(s,a.edge));
      wallCount++;
    }
    const next=R.apply(s,a).state;
    assert.equal(JSON.stringify(s),before,"accepted action must not mutate previous state");
    assert.notEqual(next,s);
    assert.equal(next.ply,s.ply+1);
    assert.deepEqual(next.barriers,s.barriers.map((v,i)=>i===s.player&&a.type==="wall"?v-1:v));
    assert.deepEqual(next.pos,s.pos.map((v,i)=>i===s.player&&a.type==="move"?a.to:v));
    assert.ok(distances(next).every(Number.isFinite));
    s=next;transitions++;
  }
  check(s);
}
// Actual solo games: replay known human routes without state injection.
// A stronger bot need not be unbeatable. These fixtures verify all outcomes
// against the real, deterministic three-ply opponent and terminal stops.
const soloFixtures=[
  {scenario:0,seed:20,starter:0,status:"draw",moves:[26,20,14,8,2]},
  {scenario:1,seed:21,starter:1,status:"lost",moves:[26,20,14,15,14,15,14,13,19,13]},
  {scenario:2,seed:22,starter:0,status:"won",moves:[26,20,21,27,28,29,"w26","w7","w9",28,29,35,34,33,32,26,25,19,13,12,6,"w12","w13",0]}
];
let botTurns=0,botWalls=0,botMoves=0;
function advanceRobot(s){
  const before=JSON.stringify(s),a=R.robot(s);
  assert.ok(a,"bot must have an action");
  assert.ok(independentOptions(s).includes(actionKey(a)),"bot action is independently legal");
  assert.equal(JSON.stringify(s),before);
  if(a.type==="wall"){botWalls++;assert.ok(distances(s,a.edge).every(Number.isFinite));}
  else botMoves++;
  const next=R.playRobot(s);
  assert.equal(JSON.stringify(s),before);
  assert.deepEqual(next.state,{...R.apply(s,a).state,seed:a.seed},"playRobot uses the same legal action");
  if(botTurns%19===0)assert.deepEqual(R.robot(s),a,"seeded bot is deterministic");
  botTurns++;check(next.state);return next.state;
}
for(const f of soloFixtures){
  let s=R.start(f.scenario,"solo",f.seed,f.starter),i=0;
  while(s.status==="playing"){
    if(s.player===1){s=advanceRobot(s);continue;}
    const v=f.moves[i++];assert.notEqual(v,undefined);
    const a=typeof v==="number"?{type:"move",to:v}:{type:"wall",edge:Number(v.slice(1))};
    const out=R.apply(s,a);assert.notEqual(out.reason,"refused");s=out.state;
  }
  assert.equal(i,f.moves.length);assert.equal(s.status,f.status);check(s);
}
// A bot one step from an unopposed win moves to the exit instead of
// needlessly closing a passage. The graph and position fixture is explicit.
const base=R.start(0,"solo",55,0);
const imminent={...base,player:1,pos:[20,27],turns:[4,3],ply:7};
const winning=R.robot(imminent);
assert.equal(winning.type,"move");assert.ok(winning.to>=30);
assert.equal(R.playRobot(imminent).state.status,"lost");
assert.equal(R.robot(R.start(0,"local",2,1)),null);
// Bounded seeded weaker opponents play actual games. They sometimes spend
// barriers, sometimes walk, but cannot beat the lookahead bot consistently.
let tally={won:0,lost:0,draw:0};
for(let i=0;i<6;i++){
  let s=R.start(i%3,"solo",i+100,i%2),random=i+500;
  while(s.status==="playing"){
    if(s.player===1){s=advanceRobot(s);continue;}
    random=(Math.imul(random,1664525)+1013904223)>>>0;
    const o=R.options(s),m=o.filter(x=>x.type==="move"),a=random%3===0?o:m;
    s=R.apply(s,a[random%a.length]).state;
  }
  tally[s.status]++;check(s);
}
assert.ok(tally.lost>=5,"competitive robot against seeded weaker choices");
assert.ok(botMoves>0&&botWalls>0,"bot exercises both meaningful turn types");
console.log(JSON.stringify({scenarios:R.scenarios.length,states,transitions,wallCount,soloFixtures:soloFixtures.map(x=>x.status),botTurns,botMoves,botWalls,weakOpponent:tally}));
