'use strict';
const assert=require('node:assert/strict'),{performance}=require('node:perf_hooks'),R=require('../studio/games/toits-du-soleil/rules.js'),fixtures=require('./toits_du_soleil_fixtures.json');
const directions=['N','E','S','O'],coords=i=>[Math.floor(i/4),i%4],p=v=>v<1?-1:v<=2?0:1,high=v=>v===2||v===4;
const key=a=>a.type==='place'?(a.kind==='low'?'L':'H')+a.to:'M'+a.from+':'+a.to;
function decode(t){return t[0]==='M'?{type:'move',from:Number(t.slice(1).split(':')[0]),to:Number(t.split(':')[1])}:{type:'place',kind:t[0]==='L'?'low':'high',to:Number(t.slice(1))};}
// Oracle computes each square independently by looking for tall panels strictly
// between its coordinates and the incoming sun edge, rather than scanning rays.
function oracleRay(board,dir){
  const points=[0,0],cellPoints=[],shadow=[];
  for(let i=0;i<16;i++){
    const [y,x]=coords(i);
    const shade=board.some((v,j)=>{if(!high(v))return false;const [r,c]=coords(j);return dir==='N'?c===x&&r<y:dir==='S'?c===x&&r>y:dir==='E'?r===y&&c>x:r===y&&c<x;});
    const n=shade||!board[i]?0:high(board[i])?2:1;shadow.push(shade);cellPoints.push(n);if(n)points[p(board[i])]+=n;
  }return {dir,points,cellPoints,shadow};
}
function independentOptions(s){if(s.status!=='playing')return [];const moves=[];
  for(let to=0;to<16;to++)if(s.board[to]===0){
    for(let k=0;k<2;k++)if(s.board.filter(v=>v===1+2*s.player+k).length<2)moves.push((k?'H':'L')+to);
    for(let from=0;from<16;from++)if(p(s.board[from])===s.player)moves.push('M'+from+':'+to);
  }return moves.sort();}
let lineStates=0,states=0,edges=0,botTurns=0,botMaxMs=0;
for(let lane=0;lane<4;lane++)for(let k=0;k<625;k++){
  let digits=k;const pattern=[];for(let i=0;i<4;i++){pattern.push(digits%5);digits=Math.floor(digits/5);}
  for(const axis of [0,1]){const board=Array(16).fill(0);pattern.forEach((v,i)=>board[axis?i*4+lane:lane*4+i]=v);
    for(const dir of directions){assert.deepEqual(R.harvest(board,dir),oracleRay(board,dir));lineStates++;}
  }
}
function check(s){
  states++;assert.deepEqual(R.options(s).map(key).sort(),independentOptions(s));
  for(const d of directions)assert.deepEqual(R.harvest(s.board,d),oracleRay(s.board,d));
  for(let player=0;player<2;player++)for(let k=0;k<2;k++)assert.ok(s.board.filter(v=>v===1+2*player+k).length<=2);
  assert.equal(s.turns[0]+s.turns[1],s.round*2+s.slot);assert.ok(Math.abs(s.turns[0]-s.turns[1])<=1);
  if(s.status==='playing')assert.equal(s.player,(s.starter+s.round+s.slot)%2);else {assert.equal(s.round,8);assert.deepEqual(s.turns,[8,8]);assert.equal(s.status,s.scores[0]===s.scores[1]?'draw':s.scores[0]>s.scores[1]?'won':'lost');}
}
function advance(s,a,full=true){
  const before=JSON.stringify(s),expected=independentOptions(s);assert.ok(expected.includes(key(a)));
  const board=s.board.slice(),actor=s.player;
  if(a.type==='place')board[a.to]=1+2*actor+(a.kind==='high'?1:0);else{board[a.to]=board[a.from];board[a.from]=0;}
  const out=R.apply(s,a),n=out.state;edges++;assert.notEqual(out.reason,'refused');assert.equal(JSON.stringify(s),before);assert.deepEqual(n.board,board);
  if(s.slot===0){assert.deepEqual(n.scores,s.scores);assert.equal(n.round,s.round);assert.equal(n.slot,1);}
  else{const ray=oracleRay(board,directions[s.round%4]);assert.deepEqual(n.scores,s.scores.map((x,i)=>x+ray.points[i]));assert.deepEqual(n.lastHarvest,{...ray,round:s.round+1});assert.equal(n.round,s.round+1);assert.equal(n.slot,0);}
  if(full)check(n);return n;
}
for(const starter of [0,1]){const start=R.start('local',starter);check(start);for(const first of R.options(start)){const s=advance(start,first);for(const second of R.options(s))advance(s,second);}}
let seed=47;const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
for(let i=0;i<120;i++){let s=R.start('local',i%2);while(s.status==='playing'){const a=R.options(s);s=advance(s,a[rand(a.length)]);}assert.equal(R.apply(s,{type:'place',kind:'low',to:0}).state,s);}
// Rotate each board 90 degrees: north becomes east, and scores are invariant.
for(let i=0;i<100;i++){const b=Array.from({length:16},()=>rand(5)),rot=Array(16);b.forEach((v,j)=>rot[(j%4)*4+3-Math.floor(j/4)]=v);for(let d=0;d<4;d++)assert.deepEqual(R.harvest(b,directions[d]).points,R.harvest(rot,directions[(d+1)%4]).points);const swapped=b.map(v=>v?((v+1)%4)+1:0);for(const d of directions)assert.deepEqual(R.harvest(b,d).points,R.harvest(swapped,d).points.slice().reverse());}
let initial=R.start('local');for(const a of [null,{}, {type:'place',kind:'bad',to:0},{type:'place',kind:'high',to:16},{type:'place',kind:'high',to:'2'},{type:'move',from:0,to:1}])assert.strictEqual(R.apply(initial,a).state,initial);
let occupied=advance(initial,decode('H0'));assert.strictEqual(R.apply(occupied,decode('L0')).state,occupied);assert.strictEqual(R.apply(occupied,decode('M0:1')).state,occupied);
// Both local and actual solo outcomes use documented, reachable witness paths.
for(const f of fixtures.local){let s=R.start('local',f.starter);for(const t of f.path)s=advance(s,decode(t));assert.equal(s.status,f.status);assert.deepEqual(s.scores,f.scores);assert.equal(R.options(s).length,0);}
function robot(s){let t=performance.now(),a=R.robot(s);botMaxMs=Math.max(botMaxMs,performance.now()-t);botTurns++;assert.ok(a&&independentOptions(s).includes(key(a)));return a;}
for(const f of fixtures.solo){let s=R.start('solo',f.starter),i=0;while(s.status==='playing')s=advance(s,s.player===1?robot(s):decode(f.path[i++]));assert.equal(i,f.path.length);assert.equal(s.status,f.status);assert.deepEqual(s.scores,f.scores);}
// Independent greedy opponents, different deterministic tie-breaks, both start orders.
function greedy(s,k){const choices=independentOptions(s).map(decode).map((a,i)=>{const board=s.board.slice();if(a.type==='place')board[a.to]=a.kind==='low'?1:2;else{board[a.to]=board[a.from];board[a.from]=0;}const current=oracleRay(board,directions[s.round%4]).points,next=oracleRay(board,directions[(s.round+1)%4]).points;return {a,v:3*(current[0]-current[1])+next[0]-next[1]+2*board.filter(v=>p(v)===0).length,t:((i*2654435761+k*2246822519)>>>0)};});choices.sort((a,b)=>b.v-a.v||a.t-b.t);return choices[0].a;}
const outcomes={won:0,lost:0,draw:0};for(let k=0;k<8;k++){let s=R.start('solo',k%2);while(s.status==='playing')s=advance(s,s.player===1?robot(s):greedy(s,k));outcomes[s.status]++;}
assert.ok(outcomes.lost>=5&&outcomes.lost>=outcomes.won,'bot competitive against independent greedy baseline');
assert.equal(R.robot(R.start('local',1)),null);assert.equal(R.robot(R.start('solo',0)),null);
console.log(JSON.stringify({lineStates,states,edges,botTurns,botMaxMs:Math.round(botMaxMs),greedyOpponent:outcomes,localOutcomes:fixtures.local.map(f=>f.status),soloOutcomes:fixtures.solo.map(f=>f.status)}));
