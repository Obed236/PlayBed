/* Nim classique : moteur déterministe, indépendant du navigateur. */
(function(root,factory){const game=factory();if(typeof module==='object'&&module.exports)module.exports=game;else root.NimRules=game;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const CONFIGS=Object.freeze([
  {name:'Le trio',heaps:[3,4,5]},
  {name:'Les quatre tours',heaps:[1,3,5,7]},
  {name:'La marche',heaps:[2,3,4,6]},
  {name:'Les grandes piles',heaps:[1,2,4,8]},
  {name:'Les jumeaux',heaps:[2,2,3,3]}
].map(c=>Object.freeze({name:c.name,heaps:Object.freeze(c.heaps)})));
const MAX=8;
const nimSum=heaps=>heaps.reduce((sum,n)=>sum^n,0);
const remaining=heaps=>heaps.reduce((sum,n)=>sum+n,0);
function config(index){if(!Number.isInteger(index)||!CONFIGS[index])throw new RangeError('Configuration inconnue');return CONFIGS[index];}
function start(index=0,mode='solo',starter=0){
  const c=config(index);
  if(!['solo','local'].includes(mode)||![0,1].includes(starter))throw new RangeError('Mode inconnu');
  // Une position symétrique (XOR nul) est perdante pour celui qui commence.
  // En solo le robot démarre dans cette position, pour qu'une stratégie
  // parfaite permette toujours au joueur de gagner, quelle que soit la table.
  const first=mode==='solo'?(nimSum(c.heaps)===0?1:0):starter;
  return {index,mode,starter:first,turn:first,heaps:[...c.heaps],status:'playing',winner:null,last:null,moves:0};
}
function legalMoves(state){
  if(!state||state.status!=='playing')return [];
  const moves=[];
  state.heaps.forEach((n,heap)=>{for(let take=1;take<=n;take++)moves.push({heap,take});});
  return moves;
}
function play(state,heap,take){
  if(!state||state.status!=='playing'||!Number.isInteger(heap)||!Number.isInteger(take)||heap<0||heap>=state.heaps.length||take<1||take>state.heaps[heap])return null;
  const heaps=state.heaps.map((n,i)=>i===heap?n-take:n),won=remaining(heaps)===0;
  return {...state,heaps,turn:won?state.turn:1-state.turn,status:won?'won':'playing',winner:won?state.turn:null,
    last:{player:state.turn,heap,take},moves:state.moves+1};
}
function choose(state){
  if(!state||state.status!=='playing')return null;
  const sum=nimSum(state.heaps);
  // Dans une position gagnante, ramener le XOR à zéro. Départage
  // déterministe : le plus grand retrait puis le tas de gauche.
  let best=null;
  if(sum){state.heaps.forEach((n,heap)=>{const rest=n^sum;if(rest<n&&(!best||n-rest>best.take))best={heap,take:n-rest};});}
  if(best)return best;
  // Une position équilibrée n'a aucun coup gagnant face à un jeu parfait.
  // Prendre un objet du plus grand tas conserve le plus de choix au tour suivant.
  let heap=-1;state.heaps.forEach((n,i)=>{if(n>0&&(heap<0||n>state.heaps[heap]))heap=i;});
  return heap<0?null:{heap,take:1};
}
return Object.freeze({CONFIGS,MAX,config,nimSum,remaining,start,legalMoves,play,choose});
});
