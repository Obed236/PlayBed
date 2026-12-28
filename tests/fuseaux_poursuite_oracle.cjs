'use strict';
const assert=require('node:assert/strict');
const F=require('../studio/games/fuseaux-en-escale/rules.js');
const P=require('../studio/games/poursuite-sur-piste/rules.js');
let settings=0;
for(const level of F.LEVELS){
  const found=[];const places=level.stops.length-2,M=level.layoverMax;
  for(let d=0;d<24;d++)for(let code=0;code<M**places;code++){
    const escales=Array.from({length:places},(_,i)=>1+Math.floor(code/M**i)%M);
    const total=level.flights.reduce((a,b)=>a+b,0)+escales.reduce((a,b)=>a+b,0);
    const local=level.stops.map((s,i)=>((144+d+s.offset+level.flights.slice(0,i).reduce((a,b)=>a+b,0)+escales.slice(0,Math.max(0,i-1)).reduce((a,b)=>a+b,0))%24));
    const valid=local.map((t,i)=>t>=level.stops[i].window[0]&&t<level.stops[i].window[1]);
    const solved=total<=level.budget&&valid.every(Boolean);
    const actual=F.evaluate(level,d,escales);
    assert.deepEqual(actual.stops.map(s=>s.local),local);assert.deepEqual(actual.stops.map(s=>s.ok),valid);
    assert.equal(actual.total,total);assert.equal(actual.solved,solved);
    if(solved)found.push({departure:d,layovers:escales});settings++;
  }
  assert.equal(found.length,1,level.name);assert.deepEqual(F.oracle(level),found);
}
let states=0,transitions=0;
const costs=[[4,2,1,1],[6,3,2,2],[9,5,4,4]],time=[18,16,14],limits=[132,130,128];
for(let lv=0;lv<3;lv++){
  const seen=new Set(),pending=[P.start(lv)],outcomes=new Set();
  while(pending.length){
    const s=pending.pop(),key=JSON.stringify(s);if(seen.has(key))continue;seen.add(key);states++;
    if(s.result){outcomes.add(s.result);assert.equal(P.turn(s,2,true),s);continue;}
    for(let pace=0;pace<3;pace++)for(const relay of [false,true]){
      const {lap,time:elapsed}=s,N=s.team.length,team=[];
      for(let pos=0;pos<N;pos++){
        const rider=s.team[(pos+Number(relay))%N],energy=rider.energy-costs[pace][pos];
        if(energy>=0)team.push({id:rider.id,energy});
      }
      const t=elapsed+time[pace],l=lap+1;
      const result=team.length<3?'drop':l===8?(t<=limits[lv]?'win':'late'):'';
      const snapshot=JSON.stringify(s),actual=P.turn(s,pace,relay);
      assert.deepEqual(actual,{level:lv,lap:l,time:t,team,result});assert.equal(JSON.stringify(s),snapshot);
      pending.push(actual);transitions++;
    }
  }
  assert.deepEqual([...outcomes].sort(),['drop','late','win']);console.log('Poursuite',lv,seen.size,'états');
}
console.log(JSON.stringify({settings,states,transitions}));
