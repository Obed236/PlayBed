"use strict";
const assert=require("node:assert/strict"),G=require("../studio/games/duel-des-greniers/rules.js");
// Independent oracle sums values and sorts each family, awarding one bonus
// for every second lot. It does not call the engine's scoring or bot methods.
function score(level,picks){
 const values=picks.map(i=>level.lots[i]),base=values.reduce((sum,v)=>sum+v[1],0);
 const families=values.map(v=>v[0]).sort(),counts=[0,0,0,0];let bonus=0;
 for(const f of families){counts[f]++;if(counts[f]%2===0)bonus+=3;}
 return {base,counts,pairs:bonus/3,bonus,total:base+bonus};
}
function bot(level,taken,mine){
 const own=score(level,mine),options=level.lots.map((v,i)=>({i,margin:v[1]+(own.counts[v[0]]%2?3:0)})).filter(x=>!taken.includes(x.i));
 options.sort((a,b)=>b.margin-a.margin||a.i-b.i);return options[0]?.i??null;
}
function outcome(level,a,b){const diff=score(level,a).total-score(level,b).total;return diff>0?"won":diff<0?"lost":"draw";}
let soloTransitions=0,soloEnds=0,duoSplits=0;
const winPaths=[[0,2,3,6,7,10],[0,1,2,3,4,6],[0,1,3,5,8,6],[0,1,3,4,5,11],[0,1,3,4,5,10],[0,2,3,6,7,10]];
for(let ix=0;ix<6;ix++){
 const level=G.levels[ix],counts={won:0,lost:0,draw:0},paths={};let best=-Infinity;
 function explore(s,human=[],robot=[]){
  assert.deepEqual(s.picks,[human,robot]);assert.equal(s.turn,0);
  assert.equal(new Set(s.taken).size,s.taken.length);
  assert.deepEqual(G.scores(s),[score(level,human).total,score(level,robot).total]);
  if(s.status!=="playing"){
   soloEnds++;counts[s.status]++;paths[s.status]??=human;assert.equal(s.status,outcome(level,human,robot));assert.equal(s.taken.length,12);
   best=Math.max(best,score(level,human).total-score(level,robot).total);assert.equal(G.take(s,0).state,s);return;
  }
  for(let i=0;i<12;i++)if(!s.taken.includes(i)){
   const r=bot(level,[...s.taken,i],robot),after=G.take(s,i);
   assert.equal(after.robotLot,r);assert.deepEqual(after.state.taken,[...s.taken,i,r]);assert.deepEqual(G.undo(after.state),s);soloTransitions++;
   explore(after.state,[...human,i],[...robot,r]);
  }
 }
 explore(G.start(ix));
 assert.equal(counts.won+counts.lost+counts.draw,46080);assert(counts.won>0&&counts.draw>0&&counts.lost>counts.won);
 let win=G.start(ix);for(const n of winPaths[ix])win=G.take(win,n).state;assert.equal(win.status,"won");
 console.log(level.name,counts,"best margin",best);
 // Every possible six/six split; alternate one per turn. Scoring is order
 // invariant, so this covers every possible legal local result exactly once
 // per first-player ownership set, not 12! redundant sequences.
 let splitCounts={won:0,lost:0,draw:0};
 for(let mask=0;mask<4096;mask++){
  const first=[],second=[];for(let i=0;i<12;i++)((mask>>i)&1?first:second).push(i);if(first.length!==6)continue;
  let s=G.start(ix,"duo");
  for(let j=0;j<6;j++)for(const [team,lot] of [[0,first[j]],[1,second[j]]]){
   assert.equal(s.turn,team);const before=s,after=G.take(s,lot);assert.equal(after.robotLot,null);s=after.state;assert.deepEqual(G.undo(s),before);
  }
  const result=outcome(level,first,second);assert.equal(s.status,result);splitCounts[result]++;duoSplits++;
  assert.deepEqual(G.scores(s),[score(level,first).total,score(level,second).total]);assert.deepEqual(G.scoreDetails(first,level),score(level,first));assert.deepEqual(G.scoreDetails(second,level),score(level,second));
 }
 assert.equal(splitCounts.won+splitCounts.lost+splitCounts.draw,924);assert.equal(splitCounts.won,splitCounts.lost);assert(splitCounts.draw>0);
 console.log("duel",splitCounts);
}
const s=G.start();assert.equal(G.take(s,-1).state,s);assert.equal(G.take(s,12).state,s);assert.equal(G.take(s,"1").state,s);
const impossible={...s,turn:1};assert.equal(G.take(impossible,0).state,impossible);assert.equal(G.undo(s),s);
console.log(soloTransitions,"transitions solo,",soloEnds,"fins solo,",duoSplits,"répartitions locales; score et robot vérifiés indépendamment.");
