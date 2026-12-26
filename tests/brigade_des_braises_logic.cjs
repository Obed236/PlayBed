"use strict";
const assert=require("node:assert/strict"),R=require("../studio/games/brigade-des-braises/rules.js");
// Independent oracle scans candidate destinations from every source (rather than source neighbors).
const paths=[[5,17,"refill",23],[16,0,2,"refill",7,14],[12,"wait",21,1]];
const layout=["..#.....M...#......M~....","..M......#M.#.....M...~..","M......#.....M...#......M"];
const offsets={N:-5,S:5,E:1,O:-1};
function predicted(s,board=s.cells){
 const m=R.missions[s.mission],out=[];
 for(let j=0;j<25;j++){if(board[j]!==0||![".","M"].includes(m.terrain[j]))continue;
 for(let i=0;i<25;i++){
 if(board[i]<=0)continue;
 const dir=Object.keys(offsets).find(d=>j-i===offsets[d]&&((d==="N"||d==="S")||Math.floor(i/5)===Math.floor(j/5)));
 if(dir&&m.winds[s.turn].includes(dir)){out.push(j);break;}
 }
 }
 return out;
}
function allowed(s){
 if(s.status!=="playing")return [];
 const m=R.missions[s.mission],a=["wait"],threat=predicted(s);
 if(s.water)for(let i=0;i<25;i++)if(s.cells[i]>0||threat.includes(i))a.push(i);
 if(s.refills&&s.water<m.water&&m.terrain.includes("~"))a.push("refill");return a;
}
function oracle(s,a){
 if(!allowed(s).includes(a))return s;
 const m=R.missions[s.mission],work=s.cells.slice();
 let water=s.water,refills=s.refills;
 if(a==="refill"){water=m.water;refills--;}else if(typeof a==="number"){work[a]=-2;water--;}
 const fire=new Set(predicted(s,work)),converted=work.map((v,i)=>fire.has(i)?2:v===2?1:v===1?-3:v===-1?0:v===-2?-1:v);
 let status="playing",reason="";
 if([...fire].some(i=>m.terrain[i]==="M")){status="lost";reason="Un bâtiment a pris feu.";}
 else if(converted.every(x=>x<=0)){status="won";reason="Tous les bâtiments sont sauvés.";}
 else if(s.turn+1>=m.winds.length){status="lost";reason="Le front n'est pas maîtrisé à temps.";}
 return {mission:s.mission,turn:s.turn+1,water,refills,cells:converted,status,reason};
}
let states=0,transitions=0;
for(let i=0;i<3;i++){
 const c=R.missions[i],start=R.create(i);
 // Independent breadth-first solver explores only oracle transitions and
 // returns the shortest winning action sequence, not a supplied solution.
 const search=[{state:start,path:[]}], visited=new Set([JSON.stringify(start)]);let shortest=null;
 for(let cursor=0;cursor<search.length;cursor++){
   const {state,path}=search[cursor];
   if(state.status==="won"){shortest=path;break;}
   if(state.status!=="playing")continue;
   for(const action of allowed(state)){
     const next=oracle(state,action),key=JSON.stringify(next);
     if(!visited.has(key)){visited.add(key);search.push({state:next,path:[...path,action]});}
   }
 }
 assert(shortest&&shortest.length<=paths[i].length);
 let solved=start;for(const action of shortest)solved=R.step(solved,action);
 assert.equal(solved.status,"won");
 console.log(c.name,"meilleur parcours",JSON.stringify(shortest),shortest.length,"tours");
 assert.equal(c.terrain.length,25);assert(c.fires.every(f=>c.terrain[f]==="."));
 assert(c.terrain.join("")===layout[i],c.terrain.join(""));
 let win=start;for(const a of paths[i])win=R.step(win,a);assert.equal(win.status,"won");
 let q=[start],seen=new Set(),won=0,lost=0,reasons=new Set();
 while(q.length){const s=q.pop(),key=JSON.stringify(s);if(seen.has(key))continue;seen.add(key);states++;
 assert(s.water>=0&&s.water<=c.water);assert(s.refills>=0&&s.refills<=c.refills);
 assert.deepEqual(R.actions(s),allowed(s));
 if(s.status!=="playing"){if(s.status==="won"){won++;assert(!s.cells.some(x=>x>0));assert(c.terrain.every((t,j)=>t!=="M"||s.cells[j]<=0));}else{lost++;reasons.add(s.reason);}assert.equal(R.step(s,"wait"),s);continue;}
 assert.deepEqual(R.targets(s),predicted(s));Object.freeze(s.cells);Object.freeze(s);
 for(const a of allowed(s)){const x=R.step(s,a);assert.deepEqual(x,oracle(s,a));transitions++;q.push(x);}
 for(const a of [-1,25,1.5,"5","refill now",null,undefined,NaN,{},[]])assert.equal(R.step(s,a),s);
 }
 assert(won&&lost);assert.equal(reasons.size,2);console.log(c.name,seen.size,won,lost);
}
// Concrete timing and boundaries in addition to all reachable-state checks.
let shield=R.create(0);
assert.deepEqual(R.targets(shield),[6,10,17,21]);
shield=R.step(shield,5);
assert.equal(shield.cells[5],-1); // watered this turn, protected next turn
assert.equal(shield.cells[16],1); // old flame ages; new flames start at two
assert.equal(shield.cells[17],2);
assert.equal(shield.cells[21],2);
assert.equal(shield.cells[6],0); // simultaneous spread excludes extinguished source
assert.equal(shield.cells[10],0);
shield=R.step(shield,17);
assert.equal(shield.cells[5],0); // protection has lasted exactly two turns
assert.equal(shield.cells[16],-3); // spent flame becomes ash
assert.equal(shield.cells[17],-1);
const reserve=R.step(shield,"refill");
assert.equal(reserve.water,2);
assert.equal(reserve.refills,0);
assert(!R.actions(reserve).includes("refill"));
assert(Object.isFrozen(R.missions)&&Object.isFrozen(R.missions[0].terrain));
assert.deepEqual(R.actions({...R.create(0),turn:7}),[]);
assert.deepEqual(R.targets({...R.create(0),turn:7}),[]);
assert.throws(()=>R.create(3));console.log(states, "états et",transitions,"transitions vérifiés indépendamment");
