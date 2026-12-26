"use strict";
((root,factory)=>{
 const rules=factory();
 if(typeof module==="object"&&module.exports) module.exports=rules;
 else root.ColAzur=rules;
})(globalThis,()=>{
 const stages=Object.freeze([[0,1,1,-1,0,1,-1,-1,0,1,0,1],[1,0,-1,1,0,-1,1,1,-1,0,1,0],[0,-1,1,1,0,1,-1,0,1,-1,0,1]].map(Object.freeze));
 const names=Object.freeze(["Toi","Nora","Sami"]);
 const costs=Object.freeze([-3,1,4]);
 const gears=Object.freeze(["Roue libre","Tempo","Attaque"]);
 const terrain=s=>["Descente","Plat","Montée"][s+1];
 function start(course=0){
  if(!Number.isInteger(course)||course<0||course>=stages.length) return null;
  return {course,turn:0,riders:names.map(()=>({m:0,e:10}))};
 }
 function drafting(state,i){
  return state.riders.some(r=>r.m>state.riders[i].m&&r.m<=state.riders[i].m+2);
 }
 function gain(state,i,g){
  if(!Number.isInteger(g)||g<0||g>2||state.turn>=12)return null;
  return [[9,10,11],[5,7,10],[2,5,10]][stages[state.course][state.turn]+1][g]+Number(drafting(state,i)&&g!==2);
 }
 function rival(state,i){
  const e=state.riders[i].e,slope=stages[state.course][state.turn];
  if(e>=4&&(state.turn>=10||slope===1||(i===2&&e>=8&&slope===0)))return 2;
  if(!e||(e<=9&&(slope<0||(slope===0&&e<4))))return 0;
  return 1;
 }
 function legal(state,g){return Number.isInteger(g)&&g>=0&&g<=2&&state.turn<12&&state.riders[0].e>=costs[g];}
 function ride(state,g){
  if(!legal(state,g))return null;
  const moves=[g,rival(state,1),rival(state,2)];
  const meters=moves.map((gear,i)=>gain(state,i,gear));
  return {course:state.course,turn:state.turn+1,riders:state.riders.map((r,i)=>({
    m:r.m+meters[i],e:Math.min(12,r.e-costs[moves[i]])
  }))};
 }
 function result(state){
  if(state.turn!==12)return null;
  const gap=state.riders[0].m-Math.max(state.riders[1].m,state.riders[2].m);
  return gap>0?"win":gap===0?"tie":"loss";
 }
 return Object.freeze({stages,names,costs,gears,terrain,start,drafting,gain,legal,ride,result});
});
