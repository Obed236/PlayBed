const assert=require("node:assert/strict"),R=require("../studio/games/la-barque-des-gardiens/rules.js");
const asSet=(mask,n)=>new Set(Array.from({length:n},(_,i)=>i).filter(i=>mask>>i&1));
const maskOf=s=>[...s].reduce((m,i)=>m+(1<<i),0);
function oracle(l,s,passengers){
 const here=asSet(s.right,l.n),cargo=asSet(passengers,l.n);
 if(cargo.size>l.capacity||[...cargo].some(i=>here.has(i)!==Boolean(s.side)))return null;
 const next=new Set(here);
 for(const i of cargo){if(s.side)next.delete(i);else next.add(i);}
 const side=1-s.side;
 if(l.edges.some(([a,b])=>next.has(a)===!Boolean(side)&&next.has(b)===!Boolean(side)))return null;
 return {right:maskOf(next),side};
}
function safe(l,s){const here=asSet(s.right,l.n);return !l.edges.some(([a,b])=>here.has(a)===!Boolean(s.side)&&here.has(b)===!Boolean(s.side));}
let states=0,proposals=0;
R.LEVELS.forEach((l,i)=>{
 const start={right:0,side:0},goal={right:l.all,side:1},key=s=>s.right*2+s.side;
 const d=new Map([[key(goal),0]]),queue=[goal];
 for(let k=0;k<queue.length;k++){
  const s=queue[k];for(let m=0;m<=l.all;m++){const t=oracle(l,s,m);if(t&&!d.has(key(t))){d.set(key(t),d.get(key(s))+1);queue.push(t);}}
 }
 assert.equal(d.get(key(start)),l.optimum);assert.equal(R.distance(l,start),l.optimum);
 for(let right=0;right<=l.all;right++)for(let side=0;side<2;side++){
  const s={right,side};assert.equal(R.valid(l,s),safe(l,s));states++;
  if(!safe(l,s))continue;
  assert.equal(R.distance(l,s),d.get(key(s))??null);
  for(let m=0;m<=l.all;m++){
   const t=oracle(l,s,m),p=R.proposed(l,s,m);
   assert.equal(Boolean(t),p.ok);if(t)assert.deepEqual(p.next,t);proposals++;
  }
 }
 let state=start,steps=0;
 while(!R.won(l,state)&&steps<=l.optimum){const p=R.hint(l,state);assert(p!==null);state=R.proposed(l,state,p).next;steps++;}
 assert(R.won(l,state));assert.equal(steps,l.optimum);
 assert.equal(R.hint(l,state),null);assert.equal(R.proposed(l,start,-1),null);
});
assert.deepEqual(R.LEVELS.map(l=>l.optimum),[3,5,7,7,9,11]);
console.log("Barque : 6 minima exacts, "+states+" états et "+proposals+" propositions comparés à un oracle de rives indépendant");
