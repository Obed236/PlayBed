/* PlayBed Originals — tactical card game, finite state, no I/O. */
(function(root,factory){const rules=factory();if(typeof module==="object"&&module.exports)module.exports=rules;else root.BlasonRules=rules;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const NAMES=Object.freeze(["Lune","Soleil","Étoile"]);
 const CARDS=Object.freeze([[0,1,1],[0,2,2],[1,0,1],[1,2,1],[2,0,2],[2,1,1]]
  .map(([from,to,power],id)=>Object.freeze({id,from,to,power})));
 const LEVELS=Object.freeze([
  ["La place commune",[0,0,0],[0,2,3,5,1,4]],
  ["Les hauteurs",[1,-1,0],[3,5,2,1,4,0]],
  ["Le dernier sceau",[-1,2,-1],[4,1,5,3,0,2]]
 ].map(([name,initial,order],i)=>Object.freeze({name,initial:Object.freeze(initial),order:Object.freeze(order),first:i<2?1:0})));
 const LIMIT=3, TURNS=6;
 const fresh=level=>({tracks:level.initial.slice(),hands:[63,63],turn:level.first,round:0,last:-1,log:[]});
 function score(tracks){return [tracks.filter(x=>x>0).length,tracks.filter(x=>x<0).length];}
 function outcome(state){if(state.round<TURNS)return "playing";const [a,b]=score(state.tracks);return a>b?"won":a<b?"lost":"draw";}
 function preview(state,id){
   if(!Number.isInteger(id)||id<0||id>=CARDS.length||state.round>=TURNS||
      id===state.last||!(state.hands[state.turn]&(1<<id)))return null;
   const c=CARDS[id],direction=state.turn===0?1:-1,tracks=state.tracks.slice();
   tracks[c.from]-=direction*c.power;tracks[c.to]+=direction*c.power;
   return tracks.some(x=>Math.abs(x)>LIMIT)?null:tracks;
 }
 function legal(state){return CARDS.filter(c=>preview(state,c.id)!==null).map(c=>c.id);}
 function play(state,id){
   if(state.round>=TURNS)return null;
   const pass=id===null;
   if(pass&&legal(state).length)return null;
   const next=pass?state.tracks.slice():preview(state,id);if(!next)return null;
   const hands=state.hands.slice();if(!pass)hands[state.turn]&=~(1<<id);
   return {tracks:next,hands,turn:1-state.turn,round:state.round+1,last:pass?-1:id,
      log:[...state.log,{side:state.turn,id,tracks:next.slice()}]};
 }
 function value(s){const [a,b]=score(s.tracks);return 12*(b-a)+s.tracks.reduce((acc,v)=>acc+(v<0?Math.abs(v):0),0);}
 // Deterministic tactical choice with stable level order. It chooses the
 // strongest current banner position, not the entire match; no hidden chance.
 function bot(level,state){
   if(state.turn!==1||outcome(state)!=="playing")return null;
   const ids=legal(state);if(!ids.length)return null;
   let best=null,bestValue=-Infinity;
   for(const id of level.order)if(ids.includes(id)){
     const next=play(state,id),evaluation=value(next);
     if(evaluation>bestValue){bestValue=evaluation;best=id;}
   }
   return best;
 }
 return Object.freeze({NAMES,CARDS,LEVELS,LIMIT,TURNS,fresh,score,outcome,preview,legal,play,bot});
});
