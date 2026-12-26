(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.Derives=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const SIZE=5,CELLS=25,ROUNDS=8,DIRS=Object.freeze(['N','E','S','O']),REEFS=Object.freeze([6,12,18]),FLEET=Object.freeze([1,8,15,20]);
const vector=Object.freeze({N:Object.freeze([-1,0]),E:Object.freeze([0,1]),S:Object.freeze([1,0]),O:Object.freeze([0,-1])});
// Processing positions from the leading edge is equivalent to simultaneous
// movement: a boat can follow a boat whose destination has become free, but
// the boat that moved earlier cannot move twice in the current wind.
const orders=Object.fromEntries(DIRS.map(dir=>{const [dy,dx]=vector[dir];return [dir,Array.from({length:CELLS},(_,i)=>i).sort((a,b)=>(Math.floor(b/SIZE)-Math.floor(a/SIZE))*dy+(b%SIZE-a%SIZE)*dx||a-b)];}));
function shift(board,dir){
  if(!DIRS.includes(dir))throw new RangeError('Vent inconnu');
  const next=board.slice(),points=[0,0],moves=[],[dy,dx]=vector[dir];
  for(const from of orders[dir]){
    const boat=next[from];if(boat!==1&&boat!==2)continue;
    const y=Math.floor(from/SIZE)+dy,x=from%SIZE+dx;
    if(y<0||y>=SIZE||x<0||x>=SIZE){
      if(boat===1&&y<0||boat===2&&y>=SIZE){next[from]=0;points[boat-1]++;moves.push({from,to:null,player:boat-1});}
      continue;
    }
    const to=y*SIZE+x;if(next[to]===0){next[to]=boat;next[from]=0;moves.push({from,to,player:boat-1});}
  }
  return {board:next,points,moves};
}
function start(mode='solo',starter=0){
  if(!['solo','local'].includes(mode)||![0,1].includes(starter))throw new RangeError('Partie inconnue');
  const board=Array(CELLS).fill(0);for(const r of REEFS)board[r]=-1;for(const i of FLEET){board[i]=1;board[CELLS-1-i]=2;}
  return {mode,starter,round:0,slot:0,player:starter,board,scores:[0,0],stock:[[3,3,3,3],[3,3,3,3]],turns:[0,0],status:'playing',winner:null,last:null};
}
function opposite(dir){return DIRS[(DIRS.indexOf(dir)+2)%4];}
function blocked(s,dir){return !!(s.last&&DIRS.includes(dir)&&dir===opposite(s.last.dir));}
function options(s){return s.status==='playing'?DIRS.filter((d,i)=>s.stock[s.player][i]>0&&!blocked(s,d)):[];}
function apply(s,dir){
  if(!options(s).includes(dir))return {state:s,reason:'refused'};
  const actor=s.player,stock=s.stock.map(a=>a.slice()),turns=s.turns.slice(),out=shift(s.board,dir);
  stock[actor][DIRS.indexOf(dir)]--;turns[actor]++;
  const scores=s.scores.map((n,p)=>n+out.points[p]);
  const next={...s,board:out.board,stock,turns,scores,last:{dir,actor,points:out.points,moves:out.moves}};
  if(s.slot===0)return {state:{...next,slot:1,player:1-actor},reason:'moved'};
  next.round=s.round+1;next.slot=0;
  // The maximum 4-4 is settled only at an equal-turn boundary; otherwise
  // play all eight rounds, including a final reply if one fleet is already out.
  if(next.round===ROUNDS||scores[0]===4&&scores[1]===4){
    next.winner=scores[0]===scores[1]?null:scores[0]>scores[1]?0:1;
    next.status=next.winner===null?'draw':next.winner===0?'won':'lost';next.player=actor;
  }else next.player=(s.starter+next.round)%2;
  return {state:next,reason:next.status==='playing'?'moved':next.status};
}
function evaluate(s,root){
  const other=1-root,delta=s.scores[root]-s.scores[other];
  if(s.status!=='playing')return delta===0?0:Math.sign(delta)*10000+delta*100;
  let potential=[0,0],open=[0,0];
  for(let i=0;i<CELLS;i++){
    const v=s.board[i];if(v!==1&&v!==2)continue;const y=Math.floor(i/SIZE),p=v-1;
    potential[p]+=p===0?SIZE-y:y+1;
    // Clear path to the exit along this column rewards avoiding reefs and
    // rival obstructions, without claiming to predict all future winds.
    let clear=true;for(let j=i+(p===0?-SIZE:SIZE);j>=0&&j<CELLS;j+=p===0?-SIZE:SIZE){if(s.board[j]===-1||s.board[j]===2-p){clear=false;break;}}
    if(clear)open[p]++;
  }
  const reserves=s.stock[root][root===0?0:2]-s.stock[other][other===0?0:2];
  return delta*100+(potential[root]-potential[other])*6+(open[root]-open[other])*8+reserves*4;
}
function search(s,root,depth,alpha,beta){
  if(!depth||s.status!=='playing')return evaluate(s,root);
  const max=s.player===root;let best=max?-Infinity:Infinity;
  const children=options(s).map((dir,i)=>{const child=apply(s,dir).state;return {child,i,v:evaluate(child,root)};}).sort((a,b)=>(max?b.v-a.v:a.v-b.v)||a.i-b.i);
  for(const c of children){const value=search(c.child,root,depth-1,alpha,beta);if(max){best=Math.max(best,value);alpha=Math.max(alpha,best);}else{best=Math.min(best,value);beta=Math.min(beta,best);}if(alpha>=beta)break;}
  return best;
}
function robot(s){
  if(s.status!=='playing'||s.mode!=='solo'||s.player!==1)return null;
  let best=null,value=-Infinity;
  const children=options(s).map((dir,i)=>{const child=apply(s,dir).state;return {dir,child,i,v:evaluate(child,1)};}).sort((a,b)=>b.v-a.v||a.i-b.i);
  for(const c of children){const v=search(c.child,1,2,value,Infinity);if(v>value){best=c.dir;value=v;}}
  return best;
}
return Object.freeze({SIZE,CELLS,ROUNDS,DIRS,REEFS,FLEET,shift,start,opposite,blocked,options,apply,robot});
});
