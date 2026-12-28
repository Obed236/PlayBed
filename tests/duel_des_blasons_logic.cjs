const assert=require("node:assert/strict");
const R=require("../studio/games/duel-des-blasons/rules.js");
// Independent transition and oracle: explicit cards and stock; no product
// preview/score/AI calls when enumerating the reference tree.
const cards=[[0,1,1],[0,2,2],[1,0,1],[1,2,1],[2,0,2],[2,1,1]];
const deep=v=>JSON.parse(JSON.stringify(v));
function reference(s,id){
 if(s.round===6)return null;
 if(id===null){
   if(refLegal(s).length)return null;
   return {tracks:[...s.tracks],hands:[...s.hands],turn:1-s.turn,round:s.round+1,last:-1,log:[...s.log,{side:s.turn,id:null,tracks:[...s.tracks]}]};
 }
 if(!Number.isInteger(id)||!cards[id]||id===s.last||!(s.hands[s.turn]&(2**id)))return null;
 const [a,b,n]=cards[id],tracks=s.tracks.map((v,i)=>v+(i===a?-n:i===b?n:0)*(s.turn===0?1:-1));
 if(tracks.find(v=>v>3||v<-3)!==undefined)return null;
 const hands=s.hands.map((v,i)=>i===s.turn?v-2**id:v);
 return {tracks,hands,turn:1-s.turn,round:s.round+1,last:id,log:[...s.log,{side:s.turn,id,tracks:[...tracks]}]};
}
function refLegal(s){return [0,1,2,3,4,5].filter(id=>reference(s,id));}
function refOutcome(s){if(s.round<6)return "playing";const diff=s.tracks.map(Math.sign).reduce((a,b)=>a+b,0);return diff>0?"won":diff<0?"lost":"draw";}
function refBot(l,s){
 const possible=refLegal(s);if(!possible.length)return null;
 let best=null,high=-Infinity;
 for(const id of l.order)if(possible.includes(id)){
  const next=reference(s,id);
  const score=next.tracks.reduce((acc,v)=>acc-12*Math.sign(v)+Math.max(-v,0),0);
  if(score>high){high=score;best=id;}
 }
 return best;
}
const expected=[[5,10,10],[4,6,14],[2,10,20]];
for(const [i,l] of R.LEVELS.entries()){
 const initial=R.fresh(l),counts={won:0,lost:0,draw:0},witnesses={};let nodes=0;
 function walk(s,path){
   nodes++;const snap=deep(s);
   assert.equal(s.tracks.reduce((a,b)=>a+b,0),0);
   assert(s.tracks.every(v=>Number.isInteger(v)&&Math.abs(v)<=3));
   assert.deepEqual(R.legal(s),refLegal(s));assert.equal(R.outcome(s),refOutcome(s));
   for(const id of [-1,6,1.5,"0",undefined])assert.equal(R.play(s,id),null);
   if(s.round===6){
     const result=refOutcome(s);counts[result]++;witnesses[result]??=path;
     assert.equal(R.play(s,null),null);assert.equal(s.log.length,6);
     for(const side of [0,1])assert.equal(s.log.filter(e=>e.side===side).length,3);
     return;
   }
   const legal=refLegal(s);
   if(legal.length)assert.equal(R.play(s,null),null);
   const actions=s.turn===1?[refBot(l,s)]:(legal.length?legal:[null]);
   if(s.turn===1)assert.equal(R.bot(l,s),refBot(l,s));
   for(const id of actions){
     const next=R.play(s,id);assert.deepEqual(next,reference(s,id));assert.deepEqual(s,snap);
     walk(next,s.turn===0?[...path,id]:path);
   }
 }
 walk(initial,[]);
 assert.deepEqual([counts.won,counts.lost,counts.draw],expected[i]);
 assert(witnesses.won&&witnesses.lost&&witnesses.draw);
 console.log(l.name,counts,"gagnant",witnesses.won,"perdant",witnesses.lost,"nul",witnesses.draw,"noeuds",nodes);
}
assert.equal(R.preview(R.fresh(R.LEVELS[0]),-1),null);
// Blocking a directed route does not block its inverse.
const directed=R.play(R.fresh(R.LEVELS[0]),0);
assert(!R.legal(directed).includes(0));assert(R.legal(directed).includes(2));
// Forced pass fixture: all cards spent or the only remaining card blocked.
let s={...R.fresh(R.LEVELS[0]),hands:[1,63],turn:0,last:0,round:4};
assert.deepEqual(R.legal(s),[]);const passed=R.play(s,null);assert(passed);assert.equal(passed.round,5);assert.equal(passed.last,-1);assert.deepEqual(passed.tracks,s.tracks);
console.log("Conservation, stock, limites, blocage du trajet, passe et états terminaux : OK.");
