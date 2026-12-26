"use strict";
const A=require("../studio/games/mosaiques-rivales/rules.js"),assert=require("node:assert/strict");
// Independent finite oracle for all four symbols including empty.
function ref(a,b,c,d){
 if(Math.min(a,b,c,d)<0)return 0;
 const same=(a===d)+(b===c);
 if(same===2&&a!==b)return 2;
 if(same===1&&new Set([a,b,c,d]).size===3)return 3;
 return 0;
}
for(let a=-1;a<3;a++)for(let b=-1;b<3;b++)for(let c=-1;c<3;c++)for(let d=-1;d<3;d++)assert.equal(A.motif([a,b,c,d]),ref(a,b,c,d));
function total(board){let out=0;for(let r=0;r<5;r++)for(let c=0;c<5;c++){const i=r*6+c;out+=ref(board[i],board[i+1],board[i+6],board[i+7]);}return out;}
function geometry(id,rot,r,c){
 const P=A.DECK[id],angles=[[[0,0],[0,1],[1,0]],[[0,1],[1,1],[0,0]],[[1,1],[1,0],[0,1]],[[1,0],[0,0],[1,1]]],
 lines=[[[0,0],[0,1],[0,2]],[[0,0],[1,0],[2,0]],[[0,2],[0,1],[0,0]],[[2,0],[1,0],[0,0]]];
 return (P.shape==="angle"?angles:lines)[rot].map(([dr,dc],i)=>({r:r+dr,c:c+dc,ink:P.ink[i]}));
}
let checked=0,transitions=0,early=0,counts={won:0,lost:0,draw:0},fixtures={};
function validate(s){
 const actual=A.options(s);let expected=0;
 for(let slot=0;slot<s.hand.length;slot++)for(let rot=0;rot<4;rot++)for(let r=0;r<6;r++)for(let c=0;c<6;c++){
  const coords=geometry(s.hand[slot],rot,r,c);
  const legal=coords.every(t=>t.r<6&&t.c<6&&s.board[t.r*6+t.c]===-1)&&s.status==="playing";
  assert.equal(A.valid(s,slot,r,c,rot),legal);checked++;
  const p=A.preview(s,slot,r,c,rot);
  if(!legal){assert.strictEqual(p,null);continue;}
  expected++;const newBoard=s.board.slice();coords.forEach(t=>newBoard[t.r*6+t.c]=t.ink);
  assert.deepEqual(p.board,newBoard);assert.equal(p.points,total(newBoard)-total(s.board));transitions++;
 }
 assert.equal(actual.length,expected);
}
for(let i=0;i<60;i++){
 const mode=i<30?"local":"solo",scenario=i%3,seed=(i*9387)>>>0;
 let s=A.start(scenario,mode,seed),moves=[];
 while(s.status==="playing"){
  validate(s);
  const opts=A.options(s);let m;
  if(mode==="solo"&&s.player===1){m=A.robot(s);assert.deepEqual(m,A.robot(s));assert.ok(A.valid(s,m.slot,m.r,m.c,m.rot));}
  else{
   const max=Math.max(...opts.map(m=>A.preview(s,m.slot,m.r,m.c,m.rot).points));
   const candidates=i%2?opts:opts.filter(m=>A.preview(s,m.slot,m.r,m.c,m.rot).points===max);
   m=candidates[(i*791+s.turn*91)%candidates.length];
   moves.push(m);
  }
  const old=JSON.stringify(s),out=mode==="solo"&&s.player===1?A.playRobot(s):A.place(s,m.slot,m.r,m.c,m.rot);
  assert.equal(JSON.stringify(s),old);
  assert.equal(out.state.turn,s.turn+1);assert.equal(out.state.score[0]+out.state.score[1],total(out.state.board)-total(A.start(scenario).board));
  assert.equal(out.state.hand.length,3);assert.equal(out.state.board.filter(n=>n>=0).length,s.board.filter(n=>n>=0).length+3);
  assert.strictEqual(A.place(s,0,-1,0,0).state,s);s=out.state;
 }
 assert.equal(A.options(s).length,0);assert.strictEqual(A.place(s,0,0,0,0).state,s);counts[s.status]++;
 if(s.turn<10)early++;
 const k=mode+"-"+s.status;if(!fixtures[k])fixtures[k]={scenario,seed,moves,score:s.score,turn:s.turn};
}
assert.ok(counts.won&&counts.lost&&counts.draw&&early);console.log({checked,transitions,early,counts});
console.log(JSON.stringify(fixtures));
// Reject malformed public move requests, including numeric strings and nonfinite values.
for(const scenario of [0,1,2]){
 const s=A.start(scenario,"local",1);
 for(const args of [[-1,0,0,0],[3,0,0,0],[0,6,0,0],[0,0,6,0],[0,0,0,-1],[0,0,0,4],["0",0,0,0],[0,NaN,0,0],[0,0,0,1.5],[0,Infinity,0,0],[0,null,0,0],[0,0,0,null]]){
  assert.strictEqual(A.preview(s,...args),null);assert.strictEqual(A.place(s,...args).state,s);
 }
}
// Independent uniform physical choices; duplicate rotations never increase sampling probability.
let scorecards={human:0,robot:0,draw:0},latencies=[];
for(let i=0;i<36;i++){
 let s=A.start(i%3,"solo",i*31337),rng=i+1;
 while(s.status==="playing"){
  if(s.player===1){const before=performance.now(),m=A.robot(s);latencies.push(performance.now()-before);s=A.place(s,m.slot,m.r,m.c,m.rot).state;s={...s,seed:m.seed};}
  else{
   const distinct=new Map();
   for(const m of A.options(s)){const key=geometry(s.hand[m.slot],m.rot,m.r,m.c).map(t=>[t.r,t.c,t.ink].join(",")).sort().join(";")+"/"+m.slot;distinct.set(key,m);}
   const all=[...distinct.values()];rng=(Math.imul(rng,1664525)+1013904223)>>>0;const m=all[rng%all.length];s=A.place(s,m.slot,m.r,m.c,m.rot).state;
  }
 }
 scorecards[s.status==="won"?"human":s.status==="lost"?"robot":"draw"]++;
}
latencies.sort((a,b)=>a-b);
assert.ok(scorecards.robot>scorecards.human,JSON.stringify(scorecards));
console.log("Robot vs independent uniform placements",scorecards,"median milliseconds",latencies[Math.floor(latencies.length/2)],"p95 milliseconds",latencies[Math.floor(latencies.length*.95)]);
