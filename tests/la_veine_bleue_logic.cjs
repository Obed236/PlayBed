"use strict";
const assert=require("node:assert/strict");
const Mine=require("../studio/games/la-veine-bleue/rules.js");
const initial={sac:[6,4,3],total:0,butin:0,manche:1,fissure:false,etai:true,fin:"",trace:[],last:null,message:"Le puits est ouvert."};
assert.deepEqual(Mine.depart(),initial);
// Independent weighted, finite-urn oracle. State keys omit displayed history
// only; history ordering does not affect the legal future or probabilities.
const key=s=>[s.manche,s.total,...s.sac,s.fissure,s.etai,s.fin].join("/");
function settle(s,collapsed){
 const earned=collapsed?0:s.butin,total=s.total+earned;
 const fin=total>=30?"Victoire !":s.manche>=3?"Défaite : trois descentes terminées.":"";
 return {...initial,sac:[6,4,3],trace:[],total,manche:s.manche+(fin?0:1),etai:s.etai,fin,
   last:{manche:s.manche,kind:collapsed?"collapse":"bank",earned,lost:collapsed?s.butin:0,trace:[...s.trace],sac:[...s.sac]},
   message:collapsed?"Éboulement : "+s.butin+" points non remontés sont perdus.":"Remontée de "+s.butin+" points."};
}
function drawOre(s,i){
 const bag=s.sac.map((v,k)=>v-(k===i?1:0));
 const next={...s,sac:bag,butin:s.butin+(i===0?2:i===1?4:0),fissure:s.fissure||i===2,trace:[...s.trace,i],
   message:["Azur : +2 points.","Pépite : +4 points.","Fissure ! La prochaine roche provoquera un éboulement."][i]};
 if(i===2&&s.fissure)return settle(next,true);
 return bag[0]+bag[1]===0?settle(next,false):next;
}
function support(s){return {...s,etai:false,fissure:false,message:"Galerie consolidée. L’étai est utilisé."};}
const seen=new Set(),memo=new Map(),nodes=[Mine.depart()];
let wins=0,losses=0,draws=0,collapses=0,bank=0,shores=0;
for(let i=0;i<nodes.length;i++){
 const s=nodes[i],k=key(s);
 if(seen.has(k))continue;seen.add(k);
 assert.ok(s.total>=0&&s.total%2===0&&s.manche>=1&&s.manche<=3);
 if(s.fin){
  if(s.total>=30){wins++;assert.equal(s.fin,"Victoire !");}
  else{losses++;assert.equal(s.manche,3);}
  assert.strictEqual(Mine.extraire(s,0),s);assert.strictEqual(Mine.remonter(s),s);assert.strictEqual(Mine.soutenir(s),s);
  continue;
 }
 const [a,o,r]=s.sac,total=a+o+r,odds=Mine.odds(s);
 assert.equal(odds.rocks,r);assert.equal(odds.remaining,total);assert.equal(odds.collapse,s.fissure);
 assert.equal(odds.percent,100*r/total);
 assert.equal(s.butin,2*(6-a)+4*(4-o));
 assert.equal(s.trace.length,13-total);
 assert.ok(s.trace.filter(v=>v===0).length===6-a&&s.trace.filter(v=>v===1).length===4-o&&s.trace.filter(v=>v===2).length===3-r);
 // Every index in the current urn maps to exactly one remaining ore.
 const counts=[0,0,0];
 for(let draw=0;draw<total;draw++){
  const ore=draw<a?0:draw<a+o?1:2,before=JSON.stringify(s);
  const actual=Mine.extraire(s,draw),expected=drawOre(s,ore);
  assert.deepEqual(actual,expected);assert.equal(JSON.stringify(s),before);
  counts[ore]++;draws++;
  if(ore===2&&s.fissure){collapses++;assert.equal(actual.last.trace.at(-1),2);assert.equal(actual.total,s.total);}
  if(counts[ore]===1)nodes.push(actual);
 }
 assert.deepEqual(counts,s.sac);
 for(const invalid of [-1,total,0.5,"0",NaN,null])assert.strictEqual(Mine.extraire(s,invalid),s);
 if(s.trace.length){const t=Mine.remonter(s);assert.deepEqual(t,settle(s,false));nodes.push(t);bank++;}
 else assert.strictEqual(Mine.remonter(s),s);
 if(s.fissure&&s.etai){const t=Mine.soutenir(s);assert.deepEqual(t,support(s));nodes.push(t);shores++;}
 else assert.strictEqual(Mine.soutenir(s),s);
}
assert.equal(seen.size,6342);
assert.ok(wins&&losses&&collapses&&bank&&shores);
function optimal(s){
 if(s.fin)return s.total>=30?1:0;
 const k=key(s);if(memo.has(k))return memo.get(k);
 const total=s.sac.reduce((a,b)=>a+b,0);
 let expected=0;
 for(let ore=0;ore<3;ore++)if(s.sac[ore])expected+=s.sac[ore]/total*optimal(drawOre(s,ore));
 if(s.trace.length)expected=Math.max(expected,optimal(settle(s,false)));
 if(s.fissure&&s.etai)expected=Math.max(expected,optimal(support(s)));
 memo.set(k,expected);return expected;
}
const probability=optimal(initial);
assert.ok(Math.abs(probability-0.8242037066950308)<1e-12);
assert.ok(probability>.5&&probability<.95);
console.log(seen.size,"états, ",draws,"tirages individuels, ",collapses,"éboulements,",wins,"états gagnants,",losses,"défaits,",bank,"remontées,",shores,"consolidations ; probabilité optimale théorique",(probability*100).toFixed(2)+" %.");
