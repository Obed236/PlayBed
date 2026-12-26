/* Independent reflected-coordinate oracle (no stepping or wall checks from engine). */
'use strict';
const assert=require('node:assert/strict'),R=require('../studio/games/ricochets-du-quai/rules.js');
const V={N:[-1,0],NE:[-1,1],E:[0,1],SE:[1,1],S:[1,0],SO:[1,-1],O:[0,-1],NO:[-1,-1]};
const directions=Object.keys(V),powers=[3,5,7],opposite={N:'S',NE:'SO',E:'O',SE:'NO',S:'N',SO:'NE',O:'E',NO:'SE'};
const fold=v=>{const m=((v%10)+10)%10;return m>5?10-m:m;};
function oracleTrajectory(pos,dir,power){
  const [dr,dc]=V[dir],r=Math.floor(pos/6),c=pos%6;let pr=r,pc=c,pdr=dr,pdc=dc,bounces=0;
  return Array.from({length:power},(_,i)=>{const n=i+1,row=fold(r+dr*n),col=fold(c+dc*n),vr=row-pr,vc=col-pc,bounce=vr!==pdr||vc!==pdc;bounces+=Number(bounce);pr=row;pc=col;pdr=vr;pdc=vc;return {pos:row*6+col,bounce,bounces};});
}
function oracleShot(board,dir,power){
  const steps=oracleTrajectory(board.pos,dir,power),hits=[];
  for(const [pos,value] of board.targets.map(t=>[t.pos,t.value])){
    const i=steps.findIndex(s=>s.pos===pos);if(i<0)continue;const bonus=Number(steps[i].bounces>0);hits.push({pos,step:i+1,value,bonus,points:value+bonus});
  }
  hits.sort((a,b)=>a.step-b.step);return {steps,hits,points:hits.reduce((n,h)=>n+h.points,0),landing:steps.at(-1).pos,bounces:steps.at(-1).bounces};
}
function oracleBoard(board,dir,power){const s=oracleShot(board,dir,power);return {pos:s.landing,targets:board.targets.filter(t=>!s.hits.some(h=>h.pos===t.pos)),score:board.score+s.points,shots:board.shots+1};}
let traces=0,steps=0,corner=0,repeat=0;
for(let pos=0;pos<36;pos++)for(const d of directions)for(const p of powers){
 const actual=R.trajectory(pos,d,p),expect=oracleTrajectory(pos,d,p);assert.deepEqual(actual,expect);traces++;steps+=actual.length;
 assert.deepEqual(R.trajectory(35-pos,opposite[d],p),actual.map(s=>({...s,pos:35-s.pos})));
 assert.equal(actual.length,p);assert.ok(actual.every(s=>s.pos>=0&&s.pos<36));
 if([0,5,30,35].includes(pos)&&actual[0].bounce)corner++;
 // Every possible square carrying a balise, including the origin and revisits.
 for(let t=0;t<36;t++)for(const value of [1,2]){
  const board={pos,targets:[{pos:t,value}],score:0,shots:0};const got=R.preview(board,d,p);assert.deepEqual(got,oracleShot(board,d,p));assert.ok(got.hits.length<=1);
  if(actual.filter(s=>s.pos===t).length>1){repeat++;assert.equal(got.hits.length,1);}
 }
}
assert.deepEqual(R.trajectory(0,'NO',3),[{pos:7,bounce:true,bounces:1},{pos:14,bounce:false,bounces:1},{pos:21,bounce:false,bounces:1}]);
for(const args of [[-1,'N',3],[36,'N',3],[0,'invalid',3],[0,'N',4]])assert.throws(()=>R.trajectory(...args),RangeError);
assert.throws(()=>R.start(0,'online'),RangeError);assert.throws(()=>R.start(-1),RangeError);
let transfers=0,leaves=0,winShort=0;const courses=[];let witnesses=[];
for(let index=0;index<R.COURSES.length;index++){
 const c=R.course(index),initial=R.start(index),record={goal:c.goal,min:Infinity,max:-Infinity,wins:0,losses:0,shortWins:0};let best=null,worst=null,short=null;
 assert.equal(c.targets.length,new Set(c.targets.map(t=>t[0])).size);assert.ok(c.targets.every(t=>t[0]!==c.origin&&t[0]>=0&&t[0]<36&&[1,2].includes(t[1])));
 function visit(state,actions){
  const b=state.boards[0];if(actions.length===3){leaves++;const win=b.score>=c.goal;assert.equal(state.status,win?'won':'lost');assert.equal(state.winner,win?0:null);assert.equal(R.play(state,'N',3),null);record[win?'wins':'losses']++;if(b.score<record.min){record.min=b.score;worst=actions;}if(b.score>record.max){record.max=b.score;best=actions;}if(win&&actions.some(a=>a[1]!==7)){record.shortWins++;winShort++;short=actions;}return;}
  for(const d of directions)for(const p of powers){
   const before=JSON.stringify(state),expected=oracleBoard(b,d,p),shot=R.preview(b,d,p),result=R.play(state,d,p);transfers++;
   assert.deepEqual(shot,oracleShot(b,d,p));assert.deepEqual(result.shot,shot);assert.deepEqual(result.state.boards[0],expected);assert.equal(JSON.stringify(state),before);
   assert.equal(expected.targets.length+shot.hits.length,b.targets.length);assert.equal(result.state.player,0);assert.equal(expected.shots,b.shots+1);
   visit(result.state,[...actions,[d,p]]);
  }
 }
 visit(initial,[]);assert.ok(record.wins>0&&record.losses>0&&record.shortWins>0);assert.equal(record.wins+record.losses,24**3);courses.push(record);witnesses.push({best,worst,short});
 // Actual equal-budget local matches, independent mirrored starting budgets and outcomes.
 for(const starter of [0,1])for(const [a,b,winner] of [[best,worst,0],[worst,best,1],[short,short,null]]){
  let s=R.start(index,'local',starter),turns=[0,0];assert.notEqual(s.boards[0],s.boards[1]);assert.deepEqual(s.boards[0],s.boards[1]);
  for(let turn=0;turn<6;turn++){
   assert.equal(s.player,(starter+turn)%2);const active=s.player,other=1-active,oldOther=JSON.stringify(s.boards[other]);const [d,p]=(active===0?a:b)[turns[active]++];
   const m=R.play(s,d,p);s=m.state;assert.equal(JSON.stringify(s.boards[other]),oldOther);assert.equal(s.boards[active].shots,turns[active]);assert.equal(s.status,turn<5?'playing':winner===null?'draw':'won');
  }
  assert.deepEqual(turns,[3,3]);assert.equal(s.winner,winner);assert.equal(R.play(s,'N',3),null);
 }
}
assert.equal(leaves,41472);assert.ok(repeat>0&&corner>0&&winShort>0);
console.log(JSON.stringify({traces,steps,corner,repeat,transfers,leaves,courses,witnesses}));
