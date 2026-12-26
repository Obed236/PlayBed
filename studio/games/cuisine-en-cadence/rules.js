(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.Cadence=api;})(typeof globalThis==="object"?globalThis:this,function(){
"use strict";
const stations=Object.freeze(["Préparation","Cuisson","Dressage"]);
const recipes=Object.freeze([
 {name:"Lune d'ambre",steps:[[0,1],[1,2],[2,1]]},
 {name:"Comète azur",steps:[[1,2],[0,1],[2,1]]},
 {name:"Nuage de jade",steps:[[0,2],[2,1]]},
 {name:"Éclat rubis",steps:[[0,1],[1,1],[2,2]]}
].map(r=>Object.freeze({...r,steps:Object.freeze(r.steps.map(Object.freeze))})));
const missions=Object.freeze([
 {name:"Petit service",description:"Trois commandes se chevauchent. Apprends à faire travailler les trois postes en parallèle.",orders:[[0,0,5],[2,0,6],[1,2,8]]},
 {name:"Coup de feu",description:"Les commandes arrivent par vagues. Garde une place au dressage pour éviter les retards.",orders:[[3,0,6],[0,0,7],[1,1,7],[2,3,10],[3,4,12]]},
 {name:"Service de gala",description:"Six commandes aux échéances serrées. Le poste de cuisson et le dressage doivent alterner sans se bloquer.",orders:[[1,0,5],[0,0,6],[3,1,8],[2,2,9],[1,4,10],[3,5,12]]}
].map(m=>Object.freeze({...m,orders:Object.freeze(m.orders.map(Object.freeze))})));
function start(index=0){if(!Number.isInteger(index)||!missions[index])throw new RangeError("Service inconnu");const n=missions[index].orders.length;return {index,tick:0,progress:Array(n).fill(0),servedAt:Array(n).fill(null),running:[null,null,null],planned:[null,null,null],status:"playing",late:[]};}
function recipe(s,i){return recipes[missions[s.index].orders[i][0]];}
function ready(s,i){
 const m=missions[s.index];
 if(!m||s.status!=="playing"||!Number.isInteger(i)||i<0||i>=m.orders.length)return null;
 const o=m.orders[i];
 if(!o||s.tick<o[1]||s.servedAt[i]!==null||s.running.some(r=>r?.order===i))return null;
 const step=recipe(s,i).steps[s.progress[i]];
 if(!step||s.running[step[0]])return null;
 return {station:step[0],duration:step[1]};
}
function schedule(s,i){
 const r=ready(s,i);if(!r)return s;
 const planned=s.planned.slice();planned[r.station]=planned[r.station]===i?null:i;return {...s,planned};
}
function cancel(s,station){
 if(s.status!=="playing"||![0,1,2].includes(station)||s.planned[station]===null)return s;
 const planned=s.planned.slice();planned[station]=null;return {...s,planned};
}
function advance(s){
 if(s.status!=="playing")return s;
 const m=missions[s.index],running=s.running.map(r=>r&&({...r})),progress=s.progress.slice(),servedAt=s.servedAt.slice(),tick=s.tick+1;
 for(let st=0;st<3;st++){if(!running[st]&&s.planned[st]!==null){const i=s.planned[st],r=ready(s,i);if(r&&r.station===st)running[st]={order:i,left:r.duration};}}
 for(let st=0;st<3;st++){const r=running[st];if(!r)continue;if(--r.left===0){progress[r.order]++;if(progress[r.order]===recipe(s,r.order).steps.length)servedAt[r.order]=tick;running[st]=null;}}
 const late=m.orders.map((o,i)=>servedAt[i]===null&&tick>=o[2]?i:null).filter(i=>i!==null);
 const status=late.length?"lost":servedAt.every(n=>n!==null)?"won":"playing";
 return {...s,tick,running,progress,servedAt,planned:[null,null,null],status,late};
}
function choices(s){
 if(s.status!=="playing")return [];
 const candidates=[[null],[null],[null]];
 for(let i=0;i<missions[s.index].orders.length;i++){const r=ready(s,i);if(r)candidates[r.station].push(i);}
 const out=[];for(const a of candidates[0])for(const b of candidates[1])for(const c of candidates[2])out.push([a,b,c]);
 return out;
}
return Object.freeze({stations,recipes,missions,start,recipe,ready,schedule,cancel,advance,choices});
});
