'use strict';
const assert=require('node:assert/strict');
const R=require('../studio/games/points-et-carres/rules.js');
let seed=0x9e3779b9;const random=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};
// Independent representation: name each physical side by its two grid vertices.
function oracle(n){
  const lines=[];for(let r=0;r<=n;r++){for(let c=0;c<n;c++)lines.push(`h${r},${c}`);if(r<n)for(let c=0;c<=n;c++)lines.push(`v${r},${c}`);}
  const boxes=[];for(let r=0;r<n;r++)for(let c=0;c<n;c++)boxes.push([`h${r},${c}`,`h${r+1},${c}`,`v${r},${c}`,`v${r},${c+1}`]);
  const keys=boxes.map(x=>x.reduce((m,l)=>m|(1<<lines.indexOf(l)),0));
  return {lines,boxes,keys,full:(1<<lines.length)-1};
}
function completed(o,mask){const result=[];o.keys.forEach((key,i)=>{if((mask&key)===key)result.push(i);});return result;}
function oracleCapture(o,mask,id){const old=new Set(completed(o,mask));return completed(o,mask|(1<<id)).filter(i=>!old.has(i));}
function oracleValue(o,mask,memo){if(mask===o.full)return 0;if(memo.has(mask))return memo.get(mask);let best=-Infinity;
  for(let i=0;i<o.lines.length;i++)if(!(mask&(1<<i))){const k=oracleCapture(o,mask,i).length,v=oracleValue(o,mask|(1<<i),memo);best=Math.max(best,k?k+v:-v);}memo.set(mask,best);return best;}
function arbitrary(n,mask,turn=0){const o=oracle(n),full=completed(o,mask),s=R.start(n,'local',turn);s.mask=mask;s.edgeOwners=o.lines.map((_,i)=>mask&(1<<i)?0:null);s.boxOwners=o.boxes.map((_,i)=>full.includes(i)?0:null);s.scores=[full.length,0];if(mask===o.full){s.status='won';s.winner=0;}return s;}
function verifyMove(s,id,o){const before=JSON.stringify(s),expected=oracleCapture(o,s.mask,id),actual=R.play(s,id);assert(actual);assert.equal(JSON.stringify(s),before,'immutable state');assert.deepEqual(actual.captured,expected);const a=actual.state;assert.equal(a.mask,s.mask|(1<<id));assert.equal(a.edgeOwners[id],s.turn);assert.equal(a.scores[s.turn],s.scores[s.turn]+expected.length);assert.equal(a.scores[1-s.turn],s.scores[1-s.turn]);assert.equal(a.turn,(a.mask===o.full||expected.length)?s.turn:1-s.turn);assert.equal(a.status==='playing',a.mask!==o.full);assert.equal(a.scores[0]+a.scores[1],completed(o,a.mask).length);for(const box of expected)assert.equal(a.boxOwners[box],s.turn);assert.equal(R.play(a,id),null);return actual;}
let total=0,double=0,exactChecks=0;
for(const n of [2,3]){
  const o=oracle(n),b=R.board(n);assert.equal(b.edges.length,2*n*(n+1));assert.equal(b.boxes.length,n*n);
  b.edges.forEach((e,i)=>assert.equal(`${e.orientation}${e.y>>1},${e.x>>1}`,o.lines[i]));
  b.boxes.forEach((es,i)=>assert.deepEqual(es.map(id=>o.lines[id]).sort(),o.boxes[i].slice().sort()));
  const masks=n===2?Array.from({length:o.full+1},(_,i)=>i):Array.from({length:5000},()=>random(o.full+1));
  const memo=new Map();for(const mask of masks){const s=arbitrary(n,mask,mask%2),legal=o.lines.map((_,i)=>i).filter(i=>!(mask&(1<<i)));assert.deepEqual(R.legal(s),legal);for(const id of legal){const move=verifyMove(s,id,o);total++;if(move.captured.length===2)double++;}
    if(n===2&&legal.length){const best=R.botChoice(s),gain=oracleCapture(o,mask,best).length,rest=oracleValue(o,mask|(1<<best),memo);assert.equal(gain?gain+rest:-rest,oracleValue(o,mask,memo));exactChecks++;}
  }
  if(n===3)for(let i=0;i<64;i++){let mask=o.full;for(let k=0;k<8;k++){let id=random(o.lines.length);while(!(mask&(1<<id)))id=(id+1)%o.lines.length;mask^=1<<id;}const s=arbitrary(n,mask),best=R.botChoice(s),gain=oracleCapture(o,mask,best).length,m=new Map(),rest=oracleValue(o,mask|(1<<best),m);assert.equal(gain?gain+rest:-rest,oracleValue(o,mask,m));exactChecks++;}
}
assert(double>0);assert.equal(R.play(R.start(2),-1),null);assert.equal(R.play(R.start(2),'0'),null);assert.throws(()=>R.start(4));assert.throws(()=>R.start('2'));assert.throws(()=>R.start('__proto__'));
// Generate complete witness paths using the independent turn/capture oracle.
const outcomes={};for(let k=0;k<2000&&Object.keys(outcomes).length<3;k++){
  const o=oracle(2);let turn=0,mask=0,scores=[0,0],seq=[];
  while(mask!==o.full){const free=o.lines.map((_,i)=>i).filter(i=>!(mask&(1<<i))),id=free[random(free.length)],gain=oracleCapture(o,mask,id).length;seq.push(id);scores[turn]+=gain;mask|=1<<id;if(!gain)turn=1-turn;}
  const key=scores[0]===scores[1]?'draw':scores[0]>scores[1]?'a':'b';outcomes[key]??={seq,scores};
}
assert.deepEqual(Object.keys(outcomes).sort(),['a','b','draw']);
for(const [key,w] of Object.entries(outcomes)){for(const starter of [0,1]){let s=R.start(2,'local',starter),o=oracle(2);for(const id of w.seq)s=verifyMove(s,id,o).state;const expected=starter?w.scores.slice().reverse():w.scores;assert.deepEqual(s.scores,expected);assert.equal(s.status,key==='draw'?'draw':'won');assert.equal(s.winner,key==='draw'?null:expected[0]>expected[1]?0:1);assert.equal(R.play(s,0),null);assert.equal(R.botChoice(s),null);}}
console.log('Independent witnesses',JSON.stringify(outcomes));
// Actual bot vs deterministic opponents; compare scores and all moves against independent geometry.
const competition=[];for(const n of [2,3])for(const opponent of ['random','greedy']){
  let wins=0,draws=0,losses=0,maxMs=0;const o=oracle(n);
  for(let trial=0;trial<20;trial++){const bot=trial%2;let s=R.start(n,'local',(trial>>1)%2);
    while(s.status==='playing'){let id,free=R.legal(s);if(s.turn===bot){let t=performance.now();id=R.botChoice(s);maxMs=Math.max(maxMs,performance.now()-t);assert(free.includes(id));}else if(opponent==='random')id=free[random(free.length)];else{
      const heuristic=i=>o.keys.reduce((sum,key)=>{if(!(key&(1<<i)))return sum;const used=o.boxes[o.keys.indexOf(key)].filter(l=>s.mask&(1<<o.lines.indexOf(l))).length;return sum+(used===3?10:used===2?-1:0);},0);const best=Math.max(...free.map(heuristic));free=free.filter(i=>heuristic(i)===best);id=free[random(free.length)];}
      s=verifyMove(s,id,o).state;
    }assert.equal(s.scores[0]+s.scores[1],n*n);if(s.winner===bot)wins++;else if(s.winner===null)draws++;else losses++;
  }assert(wins+draws>=14,`${n} ${opponent} ${wins}/${draws}/${losses}`);competition.push({n,opponent,wins,draws,losses,maxMs:Math.round(maxMs)});
}
console.log(`${total} geometric transitions, ${double} double captures, ${exactChecks} independent exact choices`,JSON.stringify(competition));
