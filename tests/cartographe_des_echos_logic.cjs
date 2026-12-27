"use strict";
const assert=require("node:assert/strict"),R=require("../studio/games/cartographe-des-echos/rules.js");
const witnesses=[[10],[6,13],[8,19],[0,13,33],[9,16],[0,15,20]];
const failures=[[13],[6,16],[6,8],[0,13,15],[0,9],[0,8,15]];
const sort=a=>a.slice().sort((x,y)=>x-y),key=a=>a.join(",");
function bfs(n,origin){
 const d=Array(n*n).fill(-1),q=[origin];d[origin]=0;
 for(const p of q){
  const adjacent=[p%n>0?p-1:-1,p%n<n-1?p+1:-1,p>=n?p-n:-1,p<n*(n-1)?p+n:-1];
  for(const a of adjacent)if(a>=0&&d[a]===-1){d[a]=d[p]+1;q.push(a);}
 }
 return d;
}
function universe(l){
 const out=[],cells=Array.from({length:l.size*l.size},(_,i)=>i).filter(i=>!l.stations.includes(i));
 if(l.count===1){for(const a of cells)out.push([a]);}
 else if(l.count===2){for(const a of cells)for(const b of cells)if(a<b)out.push([a,b]);}
 else if(l.count===3){for(const a of cells)for(const b of cells)for(const c of cells)if(a<b&&b<c)out.push([a,b,c]);}
 return out;
}
let states=0,transitions=0,refusals=0,distances=0,hints=0,winningSubsets=0,losingSubsets=0,validations=0,universes=0;
for(const [i,l] of R.LEVELS.entries()){
 assert.equal(new Set([...l.target,...l.stations]).size,l.count+l.stations.length);assert.equal(l.target.length,l.count);
 const all=universe(l),D=Array.from({length:l.size*l.size},(_,p)=>bfs(l.size,p));universes+=all.length;
 const echo=(p,targets)=>sort(targets.map(t=>D[p][t]));
 for(const p of l.stations)for(const targets of all){assert.deepEqual(R.distances(l.size,p,targets),echo(p,targets));distances++;}
 const oracle=s=>all.filter(t=>s.scanned.every(p=>key(echo(p,t))===key(echo(p,l.target))));
 const pending=l.stations.filter(p=>!l.initial.includes(p));const queue=[R.start(i)],seen=new Set();let won=0,lost=0,min=Infinity;
 function canWin(s){
  const pool=oracle(s);if(pool.length===1)return true;
  if(R.remaining(s)===0)return false;
  const left=l.stations.filter(p=>!s.scanned.includes(p));
  return left.some(p=>canWin({...s,scanned:sort(s.scanned.concat(p))}));
 }
 while(queue.length){
  const s=queue.shift(),id=key(s.scanned);if(seen.has(id))continue;seen.add(id);states++;
  const actual=oracle(s),budget=l.budget-s.scanned.length+l.initial.length;
  assert.equal(R.remaining(s),budget);assert.deepEqual(R.candidates(s),actual);assert.ok(actual.length>0&&actual.some(t=>key(t)===key(l.target)));
  if(s.status==="lost"){
   assert.equal(budget,0);assert.ok(actual.length>1);lost++;losingSubsets++;
   for(const p of pending){assert.equal(R.cell(s,p).state,s);refusals++;}
   assert.equal(R.validate(s).state,s);assert.equal(R.hint(s),null);
   continue;
  }
  if(actual.length===1){assert.deepEqual(actual[0],l.target);won++;winningSubsets++;min=Math.min(min,l.budget-budget);
   for(const marks of all){
    let marked=s;
    for(const p of marks){const r=R.cell(marked,p);assert.ok(r.changed);marked=r.state;}
    const r=R.validate(marked);assert.ok(r.changed);assert.equal(r.state.status,key(marks)===key(l.target)?"won":"lost");validations++;
    assert.equal(R.cell(r.state,marks[0]).state,r.state);assert.equal(R.validate(r.state).state,r.state);
   }
  }else assert.equal(R.validate(s).reason,"ambiguous");
  const hint=R.hint(s);hints++;
  if(actual.length===1){assert.deepEqual(hint,{type:"mark",cell:l.target[0]});}
  else if(canWin(s)){assert.equal(hint.type,"scan");assert.ok(canWin(R.cell(s,hint.cell).state));}
  else assert.deepEqual(hint,{type:"undo"});
  for(const p of l.stations){
   const r=R.cell(s,p);
   if(s.scanned.includes(p)||budget===0){assert.equal(r.state,s);assert.equal(r.changed,false);refusals++;continue;}
   const next={...s,scanned:sort(s.scanned.concat(p))};
   const expectedLost=budget===1&&oracle(next).length!==1;
   assert.equal(r.changed,true);assert.equal(r.state.status,expectedLost?"lost":"playing");assert.deepEqual(r.state.scanned,next.scanned);assert.equal(s.status,"playing");transitions++;queue.push(r.state);
  }
  const free=Array.from({length:l.size*l.size},(_,p)=>p).filter(p=>!l.stations.includes(p));
  for(const p of free){const r=R.cell(s,p);assert.equal(r.changed,true);assert.deepEqual(r.state.marks,[p]);assert.deepEqual(R.cell(r.state,p).state,s);transitions+=2;}
  for(const p of [-1,l.size*l.size,0.5,"0",null]){assert.equal(R.cell(s,p).state,s);refusals++;}
 }
 assert.ok(won&&lost);assert.equal(min,l.budget);
 let good=R.start(i);for(const p of witnesses[i])good=R.cell(good,p).state;
 assert.equal(R.candidates(good).length,1);assert.equal(good.status,"playing");
 for(const p of l.target)good=R.cell(good,p).state;
 assert.equal(R.hint(good).type,"validate");assert.equal(R.validate(good).state.status,"won");
 const extra=Array.from({length:l.size*l.size},(_,i)=>i).find(p=>!l.stations.includes(p)&&!l.target.includes(p));
 assert.equal(R.cell(good,extra).reason,"full");
 let bad=R.start(i);for(const p of failures[i])bad=R.cell(bad,p).state;assert.equal(bad.status,"lost");
 console.log(i+1,"minimum",min,"unique",won,"ambiguous",lost);
}
console.log(JSON.stringify({universes,distances,states,transitions,refusals,hints,winningSubsets,losingSubsets,validations}));
