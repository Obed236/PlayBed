(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.Mosaiques=api;})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const SIZE=6, LIMIT=10, SYMBOLS=["Rond","Triangle","Carré"];
const SHAPES={angle:[[0,0],[0,1],[1,0]],ligne:[[0,0],[0,1],[0,2]]};
const DECK=[
{shape:"angle",ink:[0,1,2]},{shape:"ligne",ink:[0,1,0]},{shape:"angle",ink:[2,0,2]},
{shape:"ligne",ink:[1,2,1]},{shape:"angle",ink:[1,1,0]},{shape:"ligne",ink:[2,0,1]},
{shape:"angle",ink:[2,1,2]},{shape:"ligne",ink:[0,0,2]},{shape:"angle",ink:[0,2,1]},
{shape:"ligne",ink:[1,0,2]},{shape:"angle",ink:[1,2,1]},{shape:"ligne",ink:[2,2,0]},
{shape:"angle",ink:[0,1,0]},{shape:"ligne",ink:[2,1,2]},{shape:"angle",ink:[1,0,2]}
];
const scenarios=[
{name:"Atelier ouvert",fixed:[[2,2,0],[3,3,1]],offset:0},
{name:"Rosace centrale",fixed:[[1,1,2],[1,4,0],[4,1,1],[4,4,2]],offset:4},
{name:"Galerie en damier",fixed:[[0,2,1],[2,0,0],[2,3,2],[3,2,1],[5,3,0]],offset:8}];
const index=(r,c)=>r*SIZE+c;
function rotated(piece,rotation){
 if(!piece||!Number.isInteger(rotation)||rotation<0||rotation>3)return [];
 const coords=SHAPES[piece.shape].map(([r,c],i)=>{
  for(let k=0;k<rotation;k++)[r,c]=[c,-r];
  return {r,c,ink:piece.ink[i]};
 });
 const minR=Math.min(...coords.map(x=>x.r)),minC=Math.min(...coords.map(x=>x.c));
 return coords.map(x=>({...x,r:x.r-minR,c:x.c-minC}));
}
function motif([a,b,c,d]){
 if([a,b,c,d].some(x=>x<0))return 0;
 const n=new Set([a,b,c,d]).size;
 // Distinct pattern values: three symbols with a repeated diagonal score 3,
 // and a two-symbol checkerboard scores 2. Other squares do not score.
 if(n===3&&(a===d||b===c))return 3;
 if(n===2&&a===d&&b===c&&a!==b)return 2;
 return 0;
}
function start(scenario=0,mode="solo",seed=1){
 if(!Number.isInteger(scenario)||!scenarios[scenario]||!["solo","local"].includes(mode)||!Number.isInteger(seed)||seed<0||seed>0xffffffff)throw new RangeError("Partie inconnue");
 const S=scenarios[scenario],board=Array(SIZE*SIZE).fill(-1);
 for(const [r,c,ink] of S.fixed)board[index(r,c)]=ink;
 const deck=Array.from({length:DECK.length},(_,i)=>(i+S.offset)%DECK.length);
 return {scenario,mode,seed,board,score:[0,0],turn:0,player:0,hand:deck.slice(0,3),queue:deck.slice(3),status:"playing",last:null};
}
function cells(s,slot,r,c,rotation){
 if(!Number.isInteger(slot)||slot<0||slot>=s.hand.length||!Number.isInteger(r)||!Number.isInteger(c))return [];
 const offsets=rotated(DECK[s.hand[slot]],rotation);
 if(offsets.length!==3)return [];
 return offsets.map(t=>({...t,r:r+t.r,c:c+t.c}));
}
function valid(s,slot,r,c,rotation){
 if(s.status!=="playing")return false;
 const coords=cells(s,slot,r,c,rotation);
 return coords.length===3&&coords.every(t=>t.r>=0&&t.r<SIZE&&t.c>=0&&t.c<SIZE&&s.board[index(t.r,t.c)]===-1);
}
function options(s){
 if(s.status!=="playing")return [];
 const out=[];
 for(let slot=0;slot<s.hand.length;slot++)for(let rot=0;rot<4;rot++)
 for(let r=0;r<SIZE;r++)for(let c=0;c<SIZE;c++)if(valid(s,slot,r,c,rot))out.push({slot,r,c,rot});
 return out;
}
function scoreMove(before,after,placed){
 const adjacent=new Set();
 for(const t of placed)for(const r of [t.r-1,t.r])for(const c of [t.c-1,t.c])
 if(r>=0&&c>=0&&r<SIZE-1&&c<SIZE-1)adjacent.add(index(r,c));
 let points=0;const patterns=[];
 for(const a of adjacent){
  const box=[a,a+1,a+SIZE,a+SIZE+1];
  const old=motif(box.map(i=>before[i])),now=motif(box.map(i=>after[i]));
  if(!old&&now){points+=now;patterns.push({cells:box,points:now});}
 }
 return {points,patterns};
}
function preview(s,slot,r,c,rot){
 if(!valid(s,slot,r,c,rot))return null;
 const placed=cells(s,slot,r,c,rot),board=s.board.slice();
 for(const t of placed)board[index(t.r,t.c)]=t.ink;
 return {board,placed,...scoreMove(s.board,board,placed)};
}
function place(s,slot,r,c,rot){
 const p=preview(s,slot,r,c,rot);
 if(!p)return {state:s,reason:"refused"};
 const hand=s.hand.slice(),queue=s.queue.slice();
 if(queue.length)hand[slot]=queue.shift();else hand.splice(slot,1);
 const score=s.score.slice();score[s.player]+=p.points;
 const player=1-s.player,turn=s.turn+1;
 let state={...s,board:p.board,score,hand,queue,player,turn,last:{player:s.player,placed:p.placed,patterns:p.patterns,points:p.points}};
 if(turn===LIMIT||!options(state).length){
  state={...state,status:score[0]>score[1]?"won":score[1]>score[0]?"lost":"draw"};
 }
 return {state,reason:state.status==="playing"?"placed":state.status};
}
function robot(s){
 if(s.status!=="playing"||s.player!==1)return null;
 const moves=options(s);if(!moves.length)return null;
 // Rank every move by actual immediate gain, then look one opponent reply ahead
 // for the strongest 16 moves. Robot sees only shared board and shared pieces.
 const scored=moves.map(m=>({m,p:preview(s,m.slot,m.r,m.c,m.rot)}));
 scored.sort((a,b)=>b.p.points-a.p.points||a.m.r-b.m.r||a.m.c-b.m.c);
 let best=-Infinity,choices=[];
 for(const {m,p} of scored.slice(0,16)){
  const next=place(s,m.slot,m.r,m.c,m.rot).state;
  let answer=0;
  if(next.status==="playing")for(const reply of options(next)){
   const points=preview(next,reply.slot,reply.r,reply.c,reply.rot).points;
   if(points>answer)answer=points;
  }
  const value=p.points*2-answer*1.25+(next.status==="won"?-100:next.status==="lost"?100:0);
  if(value>best){best=value;choices=[m];}else if(value===best)choices.push(m);
 }
 const rand=(Math.imul(s.seed>>>0,1664525)+1013904223)>>>0;
 return {...choices[rand%choices.length],seed:rand};
}
function playRobot(s){
 const m=robot(s);if(!m)return {state:s,reason:"refused"};
 const out=place(s,m.slot,m.r,m.c,m.rot);
 return {...out,state:{...out.state,seed:m.seed}};
}
return {SIZE,LIMIT,SYMBOLS,SHAPES,DECK,scenarios,rotated,motif,start,cells,valid,options,preview,place,robot,playRobot};
});
