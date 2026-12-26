"use strict";
const assert=require("node:assert/strict");
const A=require("../studio/games/marche-aux-epices/rules.js");
let checked=0;
for(let i=0;i<A.levels.length;i++){
 const L=A.levels[i], inventories=[];
 for(let a=0;a<=4;a++)for(let b=0;b<=4;b++)for(let c=0;c<=4;c++)if(a+b+c<=L.capacity)inventories.push([a,b,c]);
 const dot=(x,p)=>x.reduce((s,n,j)=>s+n*p[j],0);
 let states=new Map([["0,0,0",{s:A.start(i),wealth:L.cash}]]);
 for(let day=0;day<5;day++){
  const p=L.prices[day],q=L.prices[day+1], next=new Map();
  for(const {s,wealth} of states.values())for(const x of inventories){
   const cost=dot(x,p);if(cost>wealth)continue;
   let t=s;
   for(let j=0;j<3;j++)while(t.stock[j]>x[j]){const r=A.sell(t,j);assert.equal(r.reason,"sold");t=r.state;}
   for(let j=0;j<3;j++)while(t.stock[j]<x[j]){const r=A.buy(t,j);assert.equal(r.reason,"bought");t=r.state;}
   assert.equal(t.cash,wealth-cost); assert.deepEqual(t.stock,x);
   const v=A.nextDay(t).state, w=wealth-cost+dot(x,q);
   assert.equal(A.wealth(v),w);assert.equal(v.day,day+1);checked++;
   if(!next.has(x.join())||next.get(x.join()).wealth<w)next.set(x.join(),{s:v,wealth:w});
  }
  states=next;
 }
 const opt=Math.max(...[...states.values()].map(v=>v.wealth));
 assert.ok(opt>=L.target&&L.target>=Math.round(opt*.85));
 const best=[...states.values()].find(x=>x.wealth===opt).s;
 const win=A.nextDay(best).state;
 assert.equal(win.status,"won");assert.equal(win.finalCash,opt);assert.deepEqual(win.stock,[0,0,0]);
 assert.strictEqual(A.buy(win,0).state,win);
 assert.strictEqual(A.sell(win,0).state,win);
 assert.strictEqual(A.nextDay(win).state,win);
 assert.deepEqual(A.undo(win),best);
 // Single-epice simplistic strategy must not win final market.
 let simple=A.start(i);
 while(simple.status==="playing"){
  for(let j=0;j<3;j++)while(simple.stock[j])simple=A.sell(simple,j).state;
  if(simple.day<5){while(A.buy(simple,0).reason==="bought")simple=A.buy(simple,0).state;}
  simple=A.nextDay(simple).state;
 }
 if(i===5)assert.equal(simple.status,"lost");
 assert.ok(inventories.some(x=>x.reduce((a,b)=>a+b)===L.capacity));
 console.log(i+1, "optimum",opt,"objectif",L.target,"mono-épice",simple.finalCash);
}
console.log("Transitions vérifiées:",checked);
