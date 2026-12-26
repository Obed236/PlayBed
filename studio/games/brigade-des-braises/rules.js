(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.BrigadeRules=api;})(typeof globalThis==="object"?globalThis:this,function(){
"use strict";
const W=5,DIR={N:[0,-1],E:[1,0],S:[0,1],O:[-1,0]};
const missions=[
 {name:"Les vergers",description:"Un vent régulier incline le front vers les maisons. Une citerne permet de recharger une seule fois.",terrain:["..#..","...M.","..#..","....M","~...."],fires:[5,16],winds:["ES","ES","ES","ES","ES","ES","ES"],water:2,refills:1},
 {name:"Le hameau",description:"Le vent tourne au fil des manches. Protège les trois bâtiments en choisissant le bon moment pour les arroser.",terrain:["..M..","....#","M.#..","...M.","..~.."],fires:[4,0,16],winds:["NO","SE","SO","NE","NO","SE","SO","NE"],water:3,refills:1},
 {name:"Les serres",description:"Pas de recharge sur ce terrain. Le vent change et ta réserve est limitée : coupe le front avant qu'il ne s'étende.",terrain:["M....","..#..","...M.","..#..","....M"],fires:[12,11,5],winds:["SE","SO","NE","NO","SE","SO","NE","NO"],water:3,refills:0}
].map(m=>Object.freeze({...m,terrain:Object.freeze(m.terrain.join("").split("")),fires:Object.freeze(m.fires),winds:Object.freeze(m.winds)}));
Object.freeze(missions);
function create(mission=0){if(!Number.isInteger(mission)||!missions[mission])throw new RangeError("Mission invalide");const m=missions[mission],cells=Array(25).fill(0);for(const n of m.fires)cells[n]=2;return {mission,turn:0,water:m.water,refills:m.refills,cells,status:"playing",reason:""};}
function neighbors(i,wind){const x=i%W,y=Math.floor(i/W),out=[];for(const d of wind){const [dx,dy]=DIR[d],nx=x+dx,ny=y+dy;if(nx>=0&&nx<W&&ny>=0&&ny<W)out.push(ny*W+nx);}return out;}
function targets(s){const m=missions[s.mission],out=new Set();if(!m||s.status!=="playing"||!Number.isInteger(s.turn)||s.turn<0||s.turn>=m.winds.length)return [];for(let i=0;i<25;i++)if(s.cells[i]>0)for(const j of neighbors(i,m.winds[s.turn]))if(s.cells[j]===0&&[".","M"].includes(m.terrain[j]))out.add(j);return [...out].sort((a,b)=>a-b);}
function actions(s){const m=missions[s.mission];if(!m||s.status!=="playing"||!Number.isInteger(s.turn)||s.turn<0||s.turn>=m.winds.length)return [];const a=["wait"];if(s.water>0){const threatened=new Set(targets(s));for(let i=0;i<25;i++)if(s.cells[i]>0||threatened.has(i))a.push(i);}if(s.refills>0&&s.water<m.water&&m.terrain.includes("~"))a.push("refill");return a;}
function step(s,action){
 if(!actions(s).includes(action))return s;
 const m=missions[s.mission],cells=s.cells.slice();let water=s.water,refills=s.refills;
 if(Number.isInteger(action)){cells[action]=-2;water--;}
 if(action==="refill"){water=m.water;refills--;}
 const current={...s,cells},spread=targets(current);
 // Existing flames burn for two turns. Wet shields protect this turn and the next.
 for(let i=0;i<25;i++){if(cells[i]>0)cells[i]=cells[i]===1?-3:1;else if(cells[i]===-2)cells[i]=-1;else if(cells[i]===-1)cells[i]=0;}
 for(const j of spread)cells[j]=2;
 const turn=s.turn+1;let status="playing",reason="";
 if(spread.some(i=>m.terrain[i]==="M")){status="lost";reason="Un bâtiment a pris feu.";}
 else if(!cells.some(c=>c>0)){status="won";reason="Tous les bâtiments sont sauvés.";}
 else if(turn>=m.winds.length){status="lost";reason="Le front n'est pas maîtrisé à temps.";}
 return {mission:s.mission,turn,water,refills,cells,status,reason};
}
return Object.freeze({W,missions,create,targets,actions,step});
});
