(function(root,factory){const rules=factory();if(typeof module==="object"&&module.exports)module.exports=rules;else root.BalancierRules=rules;})(typeof globalThis==="object"?globalThis:this,function(){
"use strict";
const courses=[
 {name:"L'atelier",description:"Des charges glissent régulièrement. Passe les deux points de contrôle à l'horizontale.",loads:[0,2,4,4,2,0,-2,-4,-4,-2,0,0],gates:[5,11],limit:38,shift:1},
 {name:"Le quai",description:"Des rafales alternent avec des caisses lourdes. Les contrôles sont rapprochés.",loads:[2,4,0,-4,-6,-2,2,6,4,0,-4,-2,0,0],gates:[3,7,13],limit:46,shift:2},
 {name:"Le verre",description:"Manipule le verre avec précision. Le contrepoids se déplace lentement et les oscillations coûtent davantage.",loads:[0,-2,-4,-6,-4,-2,0,2,4,6,4,0,-2,-4,-2,0],gates:[5,10,15],limit:34,shift:1}
];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function create(course=0){if(!Number.isInteger(course)||!courses[course])throw new RangeError("Parcours invalide");return {course,tick:0,weight:0,angle:0,velocity:0,stress:0,quality:0,status:"playing",reason:""};}
function step(state,action){
 if(state.status!=="playing"||![-1,0,1].includes(action))return state;
 const c=courses[state.course],weight=clamp(state.weight+action*c.shift,-4,4);
 const torque=c.loads[state.tick]+weight*2;
 const velocity= Math.trunc(state.velocity/2)+torque-Math.trunc(state.angle/3);
 const angle=state.angle+velocity;
 const stress=state.stress+Math.max(0,Math.abs(angle)-2)+(state.course===2?Math.max(0,Math.abs(velocity)-1):0);
 const tick=state.tick+1, gate=c.gates.includes(state.tick);
 const balanced=Math.abs(angle)<=3&&Math.abs(velocity)<=3;
 let status="playing",reason="";
 if(Math.abs(angle)>11){status="lost";reason="La poutre a basculé.";}
 else if(stress>c.limit){status="lost";reason="Les charges ont subi trop de secousses.";}
 else if(gate&&!balanced){status="lost";reason="Le contrôle exige une poutre stable.";}
 else if(tick===c.loads.length){status="won";reason="Toutes les charges sont arrivées.";}
 return {course:state.course,tick,weight,angle,velocity,stress,quality:state.quality+(balanced?1:0),status,reason};
}
// A route may be doomed before it actually fails a control. Report this
// without changing the gameplay state or granting an early loss/victory.
// Quality does not affect future legality, so omit it from the search key.
const finishMemo=new Map();
function canFinish(state){
 if(state.status!=="playing")return state.status==="won";
 const key=[state.course,state.tick,state.weight,state.angle,state.velocity,state.stress].join(",");
 if(finishMemo.has(key))return finishMemo.get(key);
 const possible=[-1,0,1].some(a=>canFinish(step(state,a)));
 finishMemo.set(key,possible);
 return possible;
}
return {courses,create,step,canFinish};
});
