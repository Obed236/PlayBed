"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/elan-de-corde/rules.js");
const paths=[
 "coast right release catch coast left release coast coast coast",
 "right coast release catch left right release catch coast left release coast coast coast",
 "coast right release catch left right coast release catch coast right coast release catch right release coast coast"
].map(p=>p.split(" "));
const choices=["left","coast","right","release","catch"];
const cap=(n,lo,hi)=>n<lo?lo:n>hi?hi:n;
const point=(a,k)=>({x:a.x+Math.round(70*Math.sin(k*Math.PI/12)),y:a.y+Math.round(70*Math.cos(k*Math.PI/12))});
// Independent oracle recomputes geometric positions from trigonometry rather
// than the engine lookup tables, uses distance and projected tangent vectors.
function nearest(s,c){
 if(s.mode!=="flight"||s.status!=="playing"||!c.anchors[s.anchor+1])return null;
 const a=c.anchors[s.anchor+1];let best=null;
 for(let k=-6;k<=6;k++){
  const p=point(a,k),dx=p.x-s.x,dy=p.y-s.y,d=dx*dx+dy*dy;
  if(d>c.tolerance*c.tolerance||best&&d>=best.d)continue;
  const tangentX=p.y-a.y,tangentY=a.x-p.x;
  best={angle:k,omega:cap(Math.round((s.vx*tangentX+s.vy*tangentY)/1260),-3,3),...p,d};
 }
 return best;
}
function oracle(s,a,c){
 if(s.status!=="playing")return s;
 const turn=s.turn+1;
 function timeout(n){return n.status==="playing"&&turn>=c.limit?{...n,status:"lost",reason:"L'élan est épuisé. Recommence la mission."}:n;}
 function flight(f){
  const nextVy=f.vy+5,x=f.x+f.vx,y=f.y+nextVy,p=c.platform;
  const n={...f,x,y,vy:nextVy,turn};
  if(nextVy>0&&f.y<=p.y&&y>=p.y){
   const ratio=(p.y-f.y)/(y-f.y),cross=f.x+f.vx*ratio;
   if(cross>=p.x&&cross<=p.x+p.width){
    const won=f.anchor===c.anchors.length-1;
    return {...n,x:Math.round(cross),y:p.y,status:won?"won":"lost",reason:won?"Plateforme atteinte !":"Un ancrage a été oublié."};
   }
  }
  if(x< -30||x>p.x+p.width+50||y>235||y< -180)return {...n,status:"lost",reason:"La plateforme est hors de portée."};
  return timeout(n);
 }
 if(s.mode==="rope"){
  if(a==="release"){
   if(s.omega===0)return s;
   const anchor=c.anchors[s.anchor],p=point(anchor,s.angle);
   return flight({...s,mode:"flight",vx:Math.round((p.y-anchor.y)*s.omega*18/70),vy:Math.round((anchor.x-p.x)*s.omega*18/70)});
  }
  const impulse=choices.indexOf(a)-1;
  if(impulse< -1||impulse>1)return s;
  if(!["left","coast","right"].includes(a))return s;
  let omega=cap(s.omega+impulse+(s.angle>0?-1:s.angle<0?1:0),-3,3),angle=s.angle+omega;
  if(angle>6||angle< -6){angle=cap(angle,-6,6);omega=omega>0?-1:1;}
  return timeout({...s,angle,omega,...point(c.anchors[s.anchor],angle),turn});
 }
 if(a==="coast")return flight(s);
 if(a==="catch"){
  const p=nearest(s,c);
  if(!p)return s;
  return timeout({...s,anchor:s.anchor+1,angle:p.angle,omega:p.omega,x:p.x,y:p.y,vx:0,vy:0,mode:"rope",turn});
 }
 return s;
}
assert.equal(R.courses.length,3);
for(const v of [-1,3,0.5,"0",NaN])assert.throws(()=>R.start(v),RangeError);
let allStates=0,allTransitions=0;
const expected=[16576,40980,76300];
for(let index=0;index<3;index++){
 const c=R.courses[index];
 let route=R.start(index);
 for(const a of paths[index])route=R.move(route,a);
 assert.equal(route.status,"won");assert.equal(route.anchor,c.anchors.length-1);
 const queue=[R.start(index)],seen=new Set(),reasons=new Set();
 let won=0,lost=0,min=Infinity,transitions=0,catches=0;
 for(let i=0;i<queue.length;i++){
  const s=queue[i],key=[s.turn,s.anchor,s.mode,s.status,s.angle,s.omega,s.x,s.y,s.vx,s.vy].join(",");
  if(seen.has(key))continue;seen.add(key);
  assert.ok(s.turn<=c.limit&&s.anchor>=0&&s.anchor<c.anchors.length);
  assert.ok([s.x,s.y,s.vx,s.vy,s.angle,s.omega,s.turn].every(Number.isInteger));
  if(s.status!=="playing"){
   if(s.status==="won"){won++;min=Math.min(min,s.turn);assert.equal(s.anchor,c.anchors.length-1);assert.equal(s.y,c.platform.y);assert.ok(s.x>=c.platform.x&&s.x<=c.platform.x+c.platform.width);}
   else{lost++;reasons.add(s.reason);}
   for(const a of choices)assert.strictEqual(R.move(s,a),s);
   assert.deepEqual(R.allowed(s),[]);
   continue;
  }
  assert.equal(s.mode==="rope"?s.x:0,s.mode==="rope"?point(c.anchors[s.anchor],s.angle).x:0);
  assert.equal(s.mode==="rope"?s.y:0,s.mode==="rope"?point(c.anchors[s.anchor],s.angle).y:0);
  assert.deepEqual(R.catchTarget(s),nearest(s,c));
  const legal=[];
  for(const a of choices){
   const before=JSON.stringify(s),n=R.move(s,a),expectedState=oracle(s,a,c);
   assert.deepEqual(n,expectedState);assert.equal(JSON.stringify(s),before);
   if(n!==s){legal.push(a);assert.equal(n.turn,s.turn+1);if(a==="catch"){assert.equal(n.anchor,s.anchor+1);catches++;}else assert.equal(n.anchor,s.anchor);queue.push(n);transitions++;}
  }
  assert.deepEqual(new Set(R.allowed(s)),new Set(legal));
  for(const invalid of ["jump",null,0,"constructor",undefined])assert.strictEqual(R.move(s,invalid),s);
 }
 assert.equal(seen.size,expected[index]);assert.equal(min,paths[index].length);assert.ok(won&&lost&&catches);
 assert.ok(reasons.has("La plateforme est hors de portée."));
 assert.ok(reasons.has("L'élan est épuisé. Recommence la mission."));
 assert.ok(reasons.has("Un ancrage a été oublié."));
 allStates+=seen.size;allTransitions+=transitions;
 console.log(c.name,seen.size,"états ;",transitions,"transitions ; solution minimale",min,"coups ;",won,"victoires,",lost,"défaites.");
}
console.log("Total",allStates,"états et",allTransitions,"transitions comparés à un oracle indépendant.");

// Independently count action sequences ending in a win at the first viable depth.
const minima=[10,14,18], alternatives=[3n,2n,26n];
for(let idx=0;idx<R.courses.length;idx++){
  const s=R.start(idx);let layer=new Map([[JSON.stringify(s),{s,count:1n}]]),result;
  for(let turn=1;turn<=R.courses[idx].limit;turn++){
    const next=new Map();let wins=0n;
    for(const {s,count} of layer.values())for(const action of R.allowed(s)){
      const after=R.move(s,action);
      if(after.status==='won'){wins+=count;continue;}
      if(after.status!=='playing')continue;
      const key=JSON.stringify(after), previous=next.get(key);
      if(previous)previous.count+=count;else next.set(key,{s:after,count});
    }
    if(wins){result={turn,wins};break;}
    layer=next;
  }
  assert.deepEqual(result,{turn:minima[idx],wins:alternatives[idx]});
  assert.ok(R.courses[idx].limit>=result.turn*2);
  console.log(R.courses[idx].name+': '+result.wins+' solutions minimales en '+result.turn+' coups, budget '+R.courses[idx].limit);
}
