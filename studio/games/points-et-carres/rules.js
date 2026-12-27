/* Standard dots-and-boxes rules; deterministic independent PlayBed implementation. */
(function(root,factory){const game=factory();if(typeof module==='object'&&module.exports)module.exports=game;else root.PointsCarresRules=game;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const SIZES=Object.freeze([2,3]);
function topology(n){
  if(!SIZES.includes(n))throw new RangeError('Format inconnu');
  const edges=[],boxes=Array.from({length:n*n},()=>[]),at={};
  for(let y=0;y<=2*n;y++)for(let x=0;x<=2*n;x++)if((x+y)%2===1){
    const adjacent=[];
    if(y%2===0){const r=y/2,c=(x-1)/2;if(r>0)adjacent.push((r-1)*n+c);if(r<n)adjacent.push(r*n+c);}
    else{const r=(y-1)/2,c=x/2;if(c>0)adjacent.push(r*n+c-1);if(c<n)adjacent.push(r*n+c);}
    const id=edges.length;edges.push(Object.freeze({id,x,y,orientation:y%2===0?'h':'v',boxes:Object.freeze(adjacent)}));at[`${x},${y}`]=id;
    adjacent.forEach(box=>boxes[box].push(id));
  }
  const boxMasks=boxes.map(es=>es.reduce((mask,e)=>mask|(1<<e),0));
  return Object.freeze({n,edges:Object.freeze(edges),boxes:Object.freeze(boxes.map(Object.freeze)),at:Object.freeze(at),boxMasks:Object.freeze(boxMasks),full:(1<<edges.length)-1});
}
const BOARDS=Object.freeze(Object.fromEntries(SIZES.map(n=>[n,topology(n)])));
function board(size){if(!SIZES.includes(size))throw new RangeError('Format inconnu');return BOARDS[size];}
function start(size=3,mode='solo',starter=0){
  const b=board(size);if(!['solo','local'].includes(mode)||![0,1].includes(starter))throw new RangeError('Mode inconnu');
  return {size,mode,starter,turn:starter,mask:0,edgeOwners:b.edges.map(()=>null),boxOwners:b.boxes.map(()=>null),scores:[0,0],status:'playing',winner:null,last:null};
}
function legal(s){return s.status==='playing'?board(s.size).edges.filter(e=>!(s.mask&(1<<e.id))).map(e=>e.id):[];}
function captures(b,mask,id){const next=mask|(1<<id);return b.edges[id].boxes.filter(box=>(next&b.boxMasks[box])===b.boxMasks[box]);}
function play(s,id){
  if(s.status!=='playing'||!Number.isInteger(id)||id<0||id>=board(s.size).edges.length||(s.mask&(1<<id)))return null;
  const b=board(s.size),captured=captures(b,s.mask,id),mask=s.mask|(1<<id),edgeOwners=s.edgeOwners.slice(),boxOwners=s.boxOwners.slice(),scores=s.scores.slice();
  edgeOwners[id]=s.turn;captured.forEach(box=>boxOwners[box]=s.turn);scores[s.turn]+=captured.length;
  const ended=mask===b.full,winner=ended&&scores[0]!==scores[1]?(scores[0]>scores[1]?0:1):null;
  return {state:{...s,mask,edgeOwners,boxOwners,scores,turn:ended||captured.length?s.turn:1-s.turn,status:ended?(winner===null?'draw':'won'):'playing',winner,last:id},captured};
}
function countBits(x){let n=0;while(x){x&=x-1;n++;}return n;}
function sides(b,mask,box){return countBits(mask&b.boxMasks[box]);}
function moves(b,mask){
  const result=[];
  for(const e of b.edges){if(mask&(1<<e.id))continue;let gain=0,risk=0,pressure=0;
    for(const box of e.boxes){const k=sides(b,mask,box);if(k===3)gain++;else if(k===2)risk++;else if(k===1)pressure++;}
    result.push({id:e.id,gain,risk,pressure});
  }
  return result.sort((a,b)=>b.gain-a.gain||a.risk-b.risk||a.pressure-b.pressure||a.id-b.id);
}
// Exact endgame negamax: capture retains the same player, otherwise turns alternate.
function exactValue(b,mask,memo){
  if(mask===b.full)return 0;if(memo.has(mask))return memo.get(mask);
  let best=-b.boxes.length;
  for(const m of moves(b,mask)){const v=exactValue(b,mask|(1<<m.id),memo);best=Math.max(best,m.gain?m.gain+v:-v);}
  memo.set(mask,best);return best;
}
function estimate(b,mask){
  const options=moves(b,mask);if(!options.length)return 0;
  const threats=b.boxMasks.reduce((sum,_,i)=>sum+(sides(b,mask,i)===3?1:0),0);
  if(threats)return Math.min(3,threats)*.65;
  return options.some(m=>m.risk===0)?0:-.7;
}
function boundedValue(b,mask,depth,memo){
  if(mask===b.full)return 0;if(depth===0)return estimate(b,mask);
  const key=mask*8+depth;if(memo.has(key))return memo.get(key);
  let best=-b.boxes.length;
  // Include all immediate captures and all choices at a narrow end of the tree.
  const options=moves(b,mask),limit=options.length<=8?options.length:7;
  for(const m of options.slice(0,limit)){const v=boundedValue(b,mask|(1<<m.id),depth-1,memo);best=Math.max(best,m.gain?m.gain+v:-v);}
  memo.set(key,best);return best;
}
function botChoice(s){
  if(s.status!=='playing')return null;const b=board(s.size),options=moves(b,s.mask);if(!options.length)return null;
  const exact=options.length<=14,memo=new Map();let best=-Infinity,choice=null;
  for(const m of options){const next=s.mask|(1<<m.id),v=exact?exactValue(b,next,memo):boundedValue(b,next,4,memo),value=m.gain?m.gain+v:-v;
    if(value>best){best=value;choice=m.id;}
  }return choice;
}
return Object.freeze({SIZES,board,start,legal,play,sides,botChoice});
});
