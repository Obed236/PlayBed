"use strict";
const assert=require("node:assert/strict"),P=require("../studio/games/provinces-en-couleurs/rules.js");
let assignments=0;
for(let i=0;i<6;i++){
 const l=P.levels[i],coords={};
 l.rows.forEach((row,y)=>[...row].forEach((r,x)=>(coords[r]??=[]).push([x,y])));
 const keys=Object.keys(coords).sort(),dist=(a,b)=>Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1]);
 const graph=Object.fromEntries(keys.map(a=>[a,keys.filter(b=>a!==b&&coords[a].some(x=>coords[b].some(y=>dist(x,y)===1)))]));
 for(const k of keys){
  assert.deepEqual([...P.neighbours(l)[k]].sort(),graph[k]);
  let q=[coords[k][0]],seen=new Set();while(q.length){const a=q.pop();if(seen.has(a))continue;seen.add(a);q.push(...coords[k].filter(b=>dist(a,b)===1));}
  assert.equal(seen.size,coords[k].length,"Chaque province doit être connexe");
 }
 const unknown=keys.filter(k=>!Object.hasOwn(l.clues,k)),winners=[];
 for(let n=0;n<4**unknown.length;n++){
  let v=n,colors={...l.clues};for(const k of unknown){colors[k]=v%4;v=Math.floor(v/4);}assignments++;
  const count=[0,0,0,0];for(const k of keys)count[colors[k]]++;
  if(count.some((v,c)=>l.quota[c]!==v))continue;
  if(keys.some(k=>graph[k].some(j=>colors[k]===colors[j])))continue;
  winners.push(colors);
 }
 assert.equal(winners.length,1);const win=winners[0];console.log(i+1,keys.map(k=>win[k]).join(""));
 let s=P.start(i);assert.equal(P.validate(s).state,s);
 for(const k of unknown){const before=s;s=P.paint(s,k,win[k]).state;assert.deepEqual(P.undo(s),before);}
 const w=P.validate(s).state;assert.equal(w.status,"won");assert.equal(P.undo(w),w);assert.equal(P.validate(w).state,w);assert.equal(P.paint(w,unknown[0],null).state,w);
 // Complete wrong map, expend all attempts. Undo on the second attempt cannot restore budget.
 s=P.start(i);for(const k of unknown)s=P.paint(s,k,(win[k]+1)%4).state;
 s=P.validate(s).state;assert.equal(s.attempts,2);s=P.undo(s);assert.equal(s.attempts,2);
 const k=unknown.at(-1);s=P.paint(s,k,(win[k]+1)%4).state;s=P.validate(s).state;assert.equal(s.attempts,1);
 s=P.validate(s).state;assert.equal(s.status,"lost");assert.equal(s.attempts,0);
 assert.equal(P.undo(s),s);assert.equal(P.validate(s).state,s);assert.equal(P.paint(s,k,win[k]).state,s);
 assert.equal(P.paint(P.start(i),"__proto__",0).reason,"refused");
}
console.log(assignments,"colorations testées intégralement, six solutions uniques et budgets terminaux étanches.");
