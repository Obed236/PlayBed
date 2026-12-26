/* Discrete, deterministic game rules. No browser dependencies. */
(function(root,factory){const game=factory();if(typeof module==='object'&&module.exports)module.exports=game;else root.RicochetsRules=game;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const SIZE=6, LIMIT=3, POWERS=Object.freeze([3,5,7]);
const DIRECTIONS=Object.freeze(['N','NE','E','SE','S','SO','O','NO']);
const VECTORS=Object.freeze([[-1,0],[-1,1],[0,1],[1,1],[1,0],[1,-1],[0,-1],[-1,-1]].map(Object.freeze));
const COURSES=Object.freeze([
  {name:'Le bassin',origin:20,goal:7,targets:[[1,1],[7,2],[9,1],[15,1],[22,2],[31,1],[33,2]]},
  {name:'Le grand quai',origin:7,goal:10,targets:[[0,2],[5,1],[8,1],[12,2],[17,2],[21,1],[24,1],[28,2],[35,2]]},
  {name:'La jetée',origin:28,goal:12,targets:[[2,1],[4,2],[6,2],[10,1],[13,1],[18,2],[23,1],[26,2],[30,2],[32,1],[35,2]]}
].map(c=>Object.freeze({...c,targets:Object.freeze(c.targets.map(Object.freeze))})));
function course(index){if(!Number.isInteger(index)||!COURSES[index])throw new RangeError('Parcours inconnu');return COURSES[index];}
function fresh(index){const c=course(index);return {pos:c.origin,targets:c.targets.map(([pos,value])=>({pos,value})),score:0,shots:0};}
function start(index=0,mode='solo',starter=0){
  course(index);if(!['solo','local'].includes(mode)||![0,1].includes(starter))throw new RangeError('Mode inconnu');
  return {index,mode,starter:mode==='solo'?0:starter,player:mode==='solo'?0:starter,boards:Array.from({length:mode==='solo'?1:2},()=>fresh(index)),status:'playing',winner:null};
}
function trajectory(pos,dir,power){
  if(!Number.isInteger(pos)||pos<0||pos>=SIZE*SIZE||!DIRECTIONS.includes(dir)||!POWERS.includes(power))throw new RangeError('Impulsion inconnue');
  let row=Math.floor(pos/SIZE),col=pos%SIZE,[dr,dc]=VECTORS[DIRECTIONS.indexOf(dir)],bounces=0;
  const steps=[];
  for(let i=0;i<power;i++){
    const vertical=row+dr<0||row+dr>=SIZE,horizontal=col+dc<0||col+dc>=SIZE;
    if(vertical)dr=-dr;if(horizontal)dc=-dc;
    if(vertical||horizontal)bounces++;
    row+=dr;col+=dc;steps.push({pos:row*SIZE+col,bounce:vertical||horizontal,bounces});
  }
  return steps;
}
function preview(board,dir,power){
  const steps=trajectory(board.pos,dir,power),left=new Map(board.targets.map(t=>[t.pos,t.value])),hits=[];
  let points=0;
  for(let i=0;i<steps.length;i++){
    const s=steps[i];if(!left.has(s.pos))continue;
    const value=left.get(s.pos),bonus=s.bounces>0?1:0;left.delete(s.pos);points+=value+bonus;
    hits.push({pos:s.pos,step:i+1,value,bonus,points:value+bonus});
  }
  return {steps,hits,points,landing:steps.at(-1).pos,bounces:steps.at(-1).bounces};
}
function play(state,dir,power){
  if(state.status!=='playing'||!DIRECTIONS.includes(dir)||!POWERS.includes(power))return null;
  const player=state.player,board=state.boards[player];if(board.shots>=LIMIT)return null;
  const shot=preview(board,dir,power),collected=new Set(shot.hits.map(h=>h.pos));
  const boards=state.boards.map((b,i)=>i===player?{pos:shot.landing,targets:b.targets.filter(t=>!collected.has(t.pos)),score:b.score+shot.points,shots:b.shots+1}:b);
  let status='playing',winner=null,next=state.mode==='local'?1-player:0;
  if(boards.every(b=>b.shots===LIMIT)){
    if(state.mode==='solo'){status=boards[0].score>=course(state.index).goal?'won':'lost';winner=status==='won'?0:null;}
    else{status=boards[0].score===boards[1].score?'draw':'won';winner=status==='draw'?null:boards[0].score>boards[1].score?0:1;}
    next=player;
  }
  return {state:{...state,boards,player:next,status,winner},shot};
}
return Object.freeze({SIZE,LIMIT,POWERS,DIRECTIONS,VECTORS,COURSES,course,start,trajectory,preview,play});
});
