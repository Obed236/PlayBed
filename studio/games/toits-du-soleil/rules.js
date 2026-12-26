(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.Toits=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const SIZE=4,CELLS=16,ROUNDS=8,DIRS=Object.freeze(['N','E','S','O']),KINDS=Object.freeze(['low','high']);
const code=(player,kind)=>1+2*player+(kind==='high'?1:0);
const owner=v=>v?Math.floor((v-1)/2):-1;
const kind=v=>!v?null:v%2?'low':'high';
const valid=i=>Number.isInteger(i)&&i>=0&&i<CELLS;
function stocks(board,player){return KINDS.map(k=>2-board.filter(v=>v===code(player,k)).length);}
function direction(round){return DIRS[round%4];}
// All four rays scan from the edge named by direction. A high panel has
// already collected its two points when it stops the light behind itself.
function harvest(board,dir){
  if(!DIRS.includes(dir))throw new RangeError('Direction inconnue');
  const points=[0,0],cellPoints=Array(CELLS).fill(0),shadow=Array(CELLS).fill(false);
  for(let lane=0;lane<SIZE;lane++){
    let blocked=false;
    for(let d=0;d<SIZE;d++){
      const pos=dir==='N'?d*SIZE+lane:dir==='S'?(SIZE-1-d)*SIZE+lane:dir==='O'?lane*SIZE+d:lane*SIZE+SIZE-1-d;
      if(blocked){shadow[pos]=true;continue;}
      const v=board[pos];if(!v)continue;
      const amount=kind(v)==='high'?2:1;points[owner(v)]+=amount;cellPoints[pos]=amount;
      if(amount===2)blocked=true;
    }
  }
  return {dir,points,cellPoints,shadow};
}
function start(mode='solo',starter=0){
  if(!['solo','local'].includes(mode)||![0,1].includes(starter))throw new RangeError('Partie inconnue');
  return {mode,starter,round:0,slot:0,player:starter,board:Array(CELLS).fill(0),scores:[0,0],turns:[0,0],status:'playing',winner:null,lastHarvest:null,last:null};
}
function options(s){
  if(s.status!=='playing')return [];
  const empty=s.board.flatMap((v,i)=>!v?[i]:[]),stock=stocks(s.board,s.player),out=[];
  KINDS.forEach((k,i)=>{if(stock[i]>0)for(const to of empty)out.push({type:'place',kind:k,to});});
  for(let from=0;from<CELLS;from++)if(owner(s.board[from])===s.player)for(const to of empty)out.push({type:'move',from,to});
  return out;
}
function apply(s,a){
  if(s.status!=='playing'||!a||!valid(a.to)||s.board[a.to])return {state:s,reason:'refused'};
  const player=s.player,board=s.board.slice(),turns=s.turns.slice();
  if(a.type==='place'){
    const k=KINDS.indexOf(a.kind);if(k<0||stocks(board,player)[k]<=0)return {state:s,reason:'refused'};
    board[a.to]=code(player,a.kind);
  }else if(a.type==='move'){
    if(!valid(a.from)||owner(board[a.from])!==player)return {state:s,reason:'refused'};
    board[a.to]=board[a.from];board[a.from]=0;
  }else return {state:s,reason:'refused'};
  turns[player]++;
  const next={...s,board,turns,last:a.type==='place'?{type:'place',kind:a.kind,to:a.to,player}:{type:'move',from:a.from,to:a.to,player}};
  if(s.slot===0)return {state:{...next,slot:1,player:1-player},reason:'acted'};
  const ray=harvest(board,direction(s.round)),scores=s.scores.map((n,i)=>n+ray.points[i]),round=s.round+1;
  next.round=round;next.slot=0;next.scores=scores;next.lastHarvest={...ray,round};
  if(round===ROUNDS){
    next.winner=scores[0]===scores[1]?null:scores[0]>scores[1]?0:1;
    next.status=next.winner===null?'draw':next.winner===0?'won':'lost';next.player=player;
  }else next.player=(s.starter+round)%2;
  return {state:next,reason:next.status==='playing'?'harvested':next.status};
}
function evaluate(s,player){
  const other=1-player,delta=s.scores[player]-s.scores[other];
  if(s.status!=='playing')return delta===0?0:Math.sign(delta)*10000+delta*20;
  const diff=dir=>{const p=harvest(s.board,dir).points;return p[player]-p[other];};
  // Score already banked dominates; future directional light and deployed
  // panels supply a short-horizon heuristic, not private knowledge.
  const remaining=ROUNDS-s.round;
  let future=diff(direction(s.round))*3;
  if(remaining>1)future+=diff(direction(s.round+1))*2;
  const count=p=>s.board.filter(v=>owner(v)===p).length;
  return delta*8+future+(count(player)-count(other))*4;
}
function ordered(s,root){
  const sign=s.player===root?1:-1;
  return options(s).map((a,i)=>{const child=apply(s,a).state;return {a,child,i,value:evaluate(child,root)};})
    .sort((a,b)=>sign*(b.value-a.value)||a.i-b.i);
}
function search(s,root,depth,alpha,beta){
  if(!depth||s.status!=='playing')return evaluate(s,root);
  const max=s.player===root;let best=max?-Infinity:Infinity;
  // At interior nodes use a fixed, deterministic top-12 beam. The root
  // considers every legal action; no random hidden advantage or extra turn.
  for(const x of ordered(s,root).slice(0,12)){
    const value=search(x.child,root,depth-1,alpha,beta);
    if(max){best=Math.max(best,value);alpha=Math.max(alpha,best);}else{best=Math.min(best,value);beta=Math.min(beta,best);}
    if(alpha>=beta)break;
  }
  return best;
}
function robot(s){
  if(s.status!=='playing'||s.mode!=='solo'||s.player!==1)return null;
  let best=null,value=-Infinity;
  for(const x of ordered(s,1)){
    const score=search(x.child,1,2,value,Infinity);
    if(score>value){best=x.a;value=score;}
  }
  return best;
}
return Object.freeze({SIZE,CELLS,ROUNDS,DIRS,KINDS,code,owner,kind,stocks,direction,harvest,start,options,apply,robot});
});
