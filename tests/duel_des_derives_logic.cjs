'use strict';
const assert=require('node:assert/strict'),{performance}=require('node:perf_hooks'),R=require('../studio/games/duel-des-derives/rules.js'),fixtures=require('./duel_des_derives_fixtures.json');
const DIR=['N','E','S','O'],V=[[-1,0],[0,1],[1,0],[0,-1]],forward=Array.from({length:25},(_,i)=>i),back=forward.slice().reverse();
const opposite=d=>DIR[(DIR.indexOf(d)+2)%4];
let seed=123,rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed*n/4294967296);};
function permute(){let a=forward.slice();for(let i=24;i>0;i--){const j=rand(i+1);[a[i],a[j]]=[a[j],a[i]];}return a;}
const boat=v=>v===1||v===2;
// Independent simultaneous oracle: recursively determine whether a boat can
// move from the original board, then place all outcomes in a fresh board.
// This does not scan the wind-leading edge or mutate a destination in place.
function oracleShift(board,d,order=forward){
 const [dy,dx]=V[DIR.indexOf(d)],memo=new Map();
 function target(i){const r=Math.floor(i/5)+dy,c=i%5+dx;return r<0||r>=5||c<0||c>=5?null:r*5+c;}
 function allowed(i){if(memo.has(i))return memo.get(i);const to=target(i),v=board[i];let can;
  if(to===null)can=v===1&&d==='N'||v===2&&d==='S';
  else can=board[to]===0||boat(board[to])&&allowed(to);
  memo.set(i,can);return can;
 }
 const next=board.map(v=>v===-1?-1:0),points=[0,0],moves=[];
 for(const i of order){const v=board[i];if(!boat(v))continue;const to=allowed(i)?target(i):i;if(to===null){points[v-1]++;moves.push({from:i,to:null,player:v-1});}else{assert.equal(next[to],0,'oracle collision');next[to]=v;if(to!==i)moves.push({from:i,to,player:v-1});}}
 return {board:next,points,moves};
}
const moveKey=m=>m.from+':'+m.to+':'+m.player;
function same(a,b){assert.deepEqual(a.board,b.board);assert.deepEqual(a.points,b.points);assert.deepEqual(a.moves.map(moveKey).sort(),b.moves.map(moveKey).sort());}
let lineStates=0,permutations=0,states=0,transitions=0,botTurns=0,botMaxMs=0;
// Every possible five-cell line with empty cells, reefs and both fleets, both
// axes and four winds. Check that independent reverse/shuffled processing
// yields exactly the same simultaneous result.
for(let lane=0;lane<5;lane++)for(let pattern=0;pattern<1024;pattern++){
 let n=pattern,digits=[];for(let i=0;i<5;i++){digits.push(n%4-1);n=Math.floor(n/4);}
 for(const axis of [0,1]){const b=Array(25).fill(0);digits.forEach((v,i)=>b[axis?i*5+lane:lane*5+i]=v);
  for(const d of DIR){const expected=oracleShift(b,d);same(R.shift(b,d),expected);same(oracleShift(b,d,back),expected);same(oracleShift(b,d,permute()),expected);lineStates++;permutations+=2;}
 }
}
const rotate=b=>b.slice().reverse().map(v=>boat(v)?3-v:v);
function rotateMoves(moves){return moves.map(m=>({from:24-m.from,to:m.to===null?null:24-m.to,player:1-m.player}));}
function mirrorState(s){return {...s,starter:1-s.starter,player:1-s.player,board:rotate(s.board),scores:s.scores.slice().reverse(),turns:s.turns.slice().reverse(),stock:s.stock.slice().reverse().map(a=>[a[2],a[3],a[0],a[1]]),winner:s.winner===null?null:1-s.winner,status:s.status==='won'?'lost':s.status==='lost'?'won':s.status,last:s.last?{dir:opposite(s.last.dir),actor:1-s.last.actor,points:s.last.points.slice().reverse(),moves:rotateMoves(s.last.moves)}:null};}
function independentOptions(s){if(s.status!=='playing')return [];return DIR.filter((d,i)=>s.stock[s.player][i]>0&&(!s.last||d!==opposite(s.last.dir)));}
function check(s){states++;assert.deepEqual(R.options(s),independentOptions(s));assert.equal(s.board.filter(v=>v===-1).length,3);for(const r of R.REEFS)assert.equal(s.board[r],-1);
 for(let p=0;p<2;p++){assert.equal(s.board.filter(v=>v===p+1).length+s.scores[p],4);assert.equal(s.stock[p].reduce((a,b)=>a+b,0),12-s.turns[p]);assert.ok(s.stock[p].every(n=>Number.isInteger(n)&&n>=0&&n<=3));}
 assert.equal(s.turns[0]+s.turns[1],s.round*2+s.slot);assert.ok(Math.abs(s.turns[0]-s.turns[1])<=1);
 if(s.status==='playing'){assert.equal(s.player,(s.starter+s.round+s.slot)%2);assert.ok(R.options(s).length>0,'no deadlock');assert.ok(s.stock[s.player].reduce((a,b)=>a+b,0)>=5);}
 else{assert.equal(s.turns[0],s.turns[1]);assert.ok(s.round===8||s.scores.every(n=>n===4));assert.equal(s.status,s.scores[0]===s.scores[1]?'draw':s.scores[0]>s.scores[1]?'won':'lost');}
 const mirrored=mirrorState(s);assert.deepEqual(R.options(mirrored).slice().sort(),R.options(s).map(opposite).sort());
 if(s.status==='playing'){const d=R.options(s)[0],a=mirrorState(R.apply(s,d).state),b=R.apply(mirrored,opposite(d)).state;for(const k of ['starter','player','board','scores','turns','stock','round','slot','status','winner'])assert.deepEqual(a[k],b[k]);same({board:a.board,points:a.last.points,moves:a.last.moves},{board:b.board,points:b.last.points,moves:b.last.moves});}
 for(const d of DIR){let expected=oracleShift(s.board,d);same(R.shift(s.board,d),expected);same(oracleShift(s.board,d,permute()),expected);permutations++;same(R.shift(rotate(s.board),opposite(d)),{board:rotate(expected.board),points:expected.points.slice().reverse(),moves:rotateMoves(expected.moves)});}
}
function advance(s,d,full=true){let snap=JSON.stringify(s),expected=oracleShift(s.board,d),actor=s.player,stock=s.stock.map(x=>x.slice()),turns=s.turns.slice();stock[actor][DIR.indexOf(d)]--;turns[actor]++;
 assert.ok(independentOptions(s).includes(d));const n=R.apply(s,d).state;transitions++;assert.equal(JSON.stringify(s),snap);assert.deepEqual(n.board,expected.board);assert.deepEqual(n.scores,s.scores.map((n,p)=>n+expected.points[p]));assert.deepEqual(n.stock,stock);assert.deepEqual(n.turns,turns);assert.equal(n.last.dir,d);same({board:n.board,points:n.last.points,moves:n.last.moves},expected);if(full)check(n);return n;}
// Exact first four plies from both start orders and every legal branch.
for(const starter of [0,1]){let s=R.start('local',starter);check(s);assert.deepEqual(rotate(s.board),s.board);const walk=(a,n)=>{if(n)for(const d of R.options(a))walk(advance(a,d),n-1);};walk(s,4);}
for(let k=0;k<200;k++){let s=R.start('local',k%2);while(s.status==='playing'){const a=R.options(s);for(const d of DIR.filter(d=>!a.includes(d)))assert.strictEqual(R.apply(s,d).state,s);s=advance(s,a[rand(a.length)]);}assert.strictEqual(R.apply(s,'N').state,s);}
// Explicit file follows, correct exit, reef, wrong edge, and no movement twice.
let b=Array(25).fill(0);b[0]=1;b[5]=2;b[10]=1;b[15]=-1;
let n=R.shift(b,'N');assert.deepEqual(n.points,[1,0]);assert.equal(n.board[0],2);assert.equal(n.board[5],1);assert.equal(n.board[10],0);assert.equal(n.board[15],-1);
b=Array(25).fill(0);b[0]=2;b[5]=1;b[10]=-1;b[15]=1;n=R.shift(b,'N');assert.deepEqual(n.board,b);assert.deepEqual(n.points,[0,0]);
let s=R.start();for(const bad of [null,undefined,'NW',0,{},NaN])assert.strictEqual(R.apply(s,bad).state,s);s=advance(s,'N');assert.strictEqual(R.apply(s,'S').state,s);
for(const f of fixtures.local){let s=R.start('local',f.starter);for(const d of f.path)s=advance(s,d);assert.equal(s.status,f.status);assert.deepEqual(s.scores,f.scores);assert.equal(s.round,f.round);assert.deepEqual(s.turns,[f.round,f.round]);assert.equal(R.options(s).length,0);}
function bot(s){let t=performance.now(),a=R.robot(s);botMaxMs=Math.max(botMaxMs,performance.now()-t);botTurns++;assert.ok(independentOptions(s).includes(a));return a;}
for(const f of fixtures.solo){let s=R.start('solo',f.starter),index=0;while(s.status==='playing')s=advance(s,s.player===1?bot(s):f.path[index++]);assert.equal(index,f.path.length);assert.equal(s.status,f.status);assert.deepEqual(s.scores,f.scores);assert.equal(s.round,f.round);}
function greedy(s,k){const options=independentOptions(s).map((d,i)=>{const a=oracleShift(s.board,d),points=s.scores.map((p,j)=>p+a.points[j]),progress=a.board.reduce((n,v,j)=>n+(v===1?5-Math.floor(j/5):v===2?-(Math.floor(j/5)+1):0),0);return {d,v:100*(points[0]-points[1])+6*progress,t:((i*2654435761+k*2246822519)>>>0)};});options.sort((a,b)=>b.v-a.v||a.t-b.t);return options[0].d;}
const baseline={random:{won:0,lost:0,draw:0},greedy:{won:0,lost:0,draw:0}};seed=123;for(const type of ['random','greedy'])for(let k=0;k<16;k++){let s=R.start('solo',k%2);while(s.status==='playing'){let a=independentOptions(s);s=advance(s,s.player===1?bot(s):type==='greedy'?greedy(s,k):a[rand(a.length)]);}baseline[type][s.status]++;}
assert.ok(baseline.random.lost>=12&&baseline.greedy.lost>=10,'fixed bot competitive against independent baselines');assert.equal(R.robot(R.start('solo',0)),null);assert.equal(R.robot(R.start('local',1)),null);assert.equal(R.robot(R.start('solo',1)),R.robot(R.start('solo',1)));
console.log(JSON.stringify({lineStates,permutations,states,transitions,botTurns,botMaxMs:Math.round(botMaxMs),baseline,localOutcomes:fixtures.local.map(f=>f.status),soloOutcomes:fixtures.solo.map(f=>f.status)}));
