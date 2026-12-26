"use strict";
const assert=require("node:assert/strict"),R=require("../studio/games/balancier-acier/rules.js");
const paths=["221133332112","13232121233122","3232121112333311"];
// Independent scalar oracle and manually encoded winning sequences, comparing all state fields.
function oracle(c,s,a){
 if(s.status!=="playing"||![-1,0,1].includes(a))return s;
 const w=Math.min(4,Math.max(-4,s.weight+c.shift*a)),v=(s.velocity<0?Math.ceil(s.velocity/2):Math.floor(s.velocity/2))+c.loads[s.tick]+2*w-(s.angle<0?Math.ceil(s.angle/3):Math.floor(s.angle/3)),x=s.angle+v;
 const q=s.stress+Math.max(0,Math.abs(x)-2)+(s.course===2?Math.max(0,Math.abs(v)-1):0),b=Math.abs(x)<=3&&Math.abs(v)<=3;
 let status="playing",reason="";
 if(Math.abs(x)>11){status="lost";reason="La poutre a basculé.";}
 else if(q>c.limit){status="lost";reason="Les charges ont subi trop de secousses.";}
 else if(c.gates.indexOf(s.tick)>=0&&!b){status="lost";reason="Le contrôle exige une poutre stable.";}
 else if(s.tick+1===c.loads.length){status="won";reason="Toutes les charges sont arrivées.";}
 return {course:s.course,tick:s.tick+1,weight:w,angle:x,velocity:v,stress:q,quality:s.quality+Number(b),status,reason};
}
let transitions=0;
for(let i=0;i<3;i++){
 const c=R.courses[i];let s=R.create(i);
 for(const ch of paths[i])s=R.step(s,Number(ch)-2);
 assert.equal(s.status,"won");assert.equal(s.tick,c.loads.length);assert.equal(R.step(s,1),s);
 let todo=[R.create(i)],seen=new Set(),won=0,lost=0,reasons=new Set();
 while(todo.length){const u=todo.pop(),key=JSON.stringify(u);if(seen.has(key))continue;seen.add(key);
 if(u.status!=="playing"){u.status==="won"?won++:lost++;reasons.add(u.reason);continue;}
 for(const a of [-1,0,1]){const actual=R.step(Object.freeze(u),a);assert.deepEqual(actual,oracle(c,u,a));transitions++;todo.push(actual);}
 assert.equal(R.step(u,5),u);
 }
 assert(won&&lost);assert(reasons.has("La poutre a basculé.")&&reasons.has("Le contrôle exige une poutre stable."));
 console.log(c.name,seen.size,won,lost);
}
assert.throws(()=>R.create(3));console.log(transitions+" transitions comparées");
