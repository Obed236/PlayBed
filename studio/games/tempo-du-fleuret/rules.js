(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.TempoFleuret=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const ACTIONS=["avance","retrait","fente","parade","feinte"];
  const LABELS={avance:"Avancer",retrait:"Reculer",fente:"Fente",parade:"Parade",feinte:"Feinte"};
  const POINTS=5, LIMIT=24;
  const opposite=i=>1-i;
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  function start(seed=1){
    if(!Number.isInteger(seed)||seed<0||seed>0xffffffff)throw new RangeError("Graine invalide");
    return {distance:3,priority:0,score:[0,0],rest:[false,false],turn:0,idle:0,
      status:"playing",seed:seed>>>0,last:null,history:[0,0,0,0,0]};
  }
  function legal(s,i){
    return s.status==="playing"&&[0,1].includes(i)?ACTIONS.filter(a=>(a!=="fente"||!s.rest[i])&&(a!=="retrait"||s.distance<4)):[];
  }
  function exchange(s,a,b){
    if(!legal(s,0).includes(a)||!legal(s,1).includes(b))return {state:s,reason:"refused"};
    const moves=[a,b], d=clamp(s.distance+moves.reduce((v,m)=>v+(m==="retrait"?1:m==="avance"?-1:0),0),1,4);
    let point=null, reason="distance", priority=s.priority;
    if(d<=2){
      if(a==="fente"&&b==="fente"){point=priority;reason="priorite";}
      else if(a==="fente"||b==="fente"){
        const attacker=a==="fente"?0:1, defender=opposite(attacker);
        point=moves[defender]==="parade"?defender:attacker;
        reason=moves[defender]==="parade"?"riposte":"fente";
      }else if(a==="feinte"&&b==="parade"){point=0;reason="feinte";}
      else if(b==="feinte"&&a==="parade"){point=1;reason="feinte";}
    }else if(a==="fente"||b==="fente")reason="hors-portee";
    if(point===null){
      const intent=moves.map(m=>m==="feinte"?2:m==="avance"?1:m==="fente"?-1:0);
      if(intent[0]!==intent[1])priority=intent[0]>intent[1]?0:1;
      else priority=opposite(priority);
    }else priority=opposite(point);
    const score=s.score.slice();if(point!==null)score[point]++;
    const turn=s.turn+1;
    const regroup=point===null&&s.idle===2;
    const idle=point!==null||regroup?0:s.idle+1;
    const finished=score.some(n=>n>=POINTS)||turn>=LIMIT;
    const status=!finished?"playing":score[0]>score[1]?"won":score[1]>score[0]?"lost":"draw";
    return {reason,state:{...s,distance:point!==null?3:regroup?1:d,priority,idle,
      rest:point===null?moves.map(m=>m==="fente"):[false,false],score,turn,status,
      last:{moves,point,reason,from:s.distance,to:d,regroup}}};
  }
  // Bot must choose before seeing the current human command. This seeded,
  // weighted policy responds only to public state and past human choices.
  function robot(s){
    const choices=legal(s,1), human=legal(s,0);
    if(!choices.length)return null;
    const seed=(Math.imul(s.seed,1664525)+1013904223)>>>0;
    const weights=human.map(a=>1+Math.min(4,s.history[ACTIONS.indexOf(a)])*.35);
    const total=weights.reduce((a,b)=>a+b,0);
    const values=choices.map(b=>human.reduce((sum,a,i)=>{
      const t=exchange(s,a,b).state;
      const gain=t.score[1]-s.score[1]-(t.score[0]-s.score[0]);
      const utility=gain*5+(t.priority===1?.4:-.4)+(t.distance===2?.35:0)
        -(t.rest[1]?.2:0)-(b==="retrait"&&s.score[1]<=s.score[0]?.35:0);
      return sum+weights[i]*utility/total;
    },0));
    const max=Math.max(...values);
    // Exploration ensures no fixed counter can win every exchange.
    const probs=values.map(v=>Math.exp((v-max)*.9)+.25);
    let r=seed/4294967296*probs.reduce((a,b)=>a+b,0), chosen=choices.at(-1);
    for(let i=0;i<choices.length;i++){r-=probs[i];if(r<0){chosen=choices[i];break;}}
    return {action:chosen,seed};
  }
  function play(s,action){
    if(!legal(s,0).includes(action))return {state:s,reason:"refused"};
    const bot=robot(s);
    const out=exchange(s,action,bot.action);
    const history=s.history.slice();history[ACTIONS.indexOf(action)]++;
    return {reason:out.reason,state:{...out.state,seed:bot.seed,history}};
  }
  return {ACTIONS,LABELS,POINTS,LIMIT,start,legal,exchange,robot,play};
});
