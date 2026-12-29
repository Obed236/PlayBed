const assert=require('node:assert/strict');
const R=require('../studio/games/lanternes-du-ravin/rules.js');
// Independent oracle: relaxed graph distances, not Dijkstra, no engine transitions.
function oracle(times){
 const n=times.length,full=(1<<n)-1,N=2*(1<<n),states=Array(N).fill(Infinity);states[0]=0;let edges=0,passes=0;
 const edgesList=[];
 for(let mask=0;mask<=full;mask++)for(let side=0;side<2;side++)for(let bits=1;bits<=full;bits++){
  const chars=times.map((_,i)=>i).filter(i=>(bits>>i)&1);
  if(chars.length>2||chars.some(i=>((mask>>i)&1)!==side))continue;
  const from=mask+side*(full+1),to=(mask^bits)+(1-side)*(full+1);
  edgesList.push([from,to,Math.max(...chars.map(i=>times[i]))]);
 }
 for(let pass=0;pass<N;pass++){let changed=false;passes++;for(const [a,b,t] of edgesList){edges++;if(states[a]+t<states[b]){states[b]=states[a]+t;changed=true;}}if(!changed)break;}
 return {best:states[N-1],edgeChecks:edges,passes};
}
let checks=0,edgeChecks=0,passed=0;
for(const l of R.LEVELS){
 const o=oracle(l.times);assert.equal(o.best,l.budget);edgeChecks+=o.edgeChecks;
 const solution=R.solve(l);assert(solution);assert.equal(solution.spent,l.budget);let state=R.initial();
 for(const group of solution.plan){const before=JSON.stringify(state);const next=R.crossing(l,state,group);assert(next);assert.equal(next.spent-state.spent,Math.max(...group.map(i=>l.times[i])));assert.equal(next.side,1-state.side);assert.equal(JSON.stringify(state),before);state=next;}
 assert(R.evaluate(l,state).won);assert.equal(R.evaluate(l,state).arrived,l.times.length);assert.equal(R.evaluate(l,state).remaining,0);assert.equal(R.crossing(l,state,[0]),null);
 const impossible={...l,budget:l.budget-1};assert.equal(R.solve(impossible),null);assert.equal(R.crossing(l,R.initial(),[]),null);assert.equal(R.crossing(l,R.initial(),[0,0]),null);assert.equal(R.crossing(l,R.initial(),[0,1,2]),null);assert.equal(R.crossing(l,R.initial(),[99]),null);assert.equal(R.crossing(l,R.initial(),['0']),null);assert.equal(R.crossing(l,R.initial(),Array(1)),null);assert.equal(R.crossing(l,R.initial(),Array(2)),null);
 const gone=R.crossing(l,R.initial(),[0]);assert.equal(R.crossing(l,gone,[1]),null);assert(R.crossing(l,gone,[0]));
 assert.equal(R.crossing(l,{...R.initial(),spent:l.budget},[0]),null);
 // deterministic random legal and illegal transitions with an independent checker.
 let seed=84021,state2=R.initial();for(let i=0;i<2000;i++){
   seed=(Math.imul(seed,1664525)+1013904223)>>>0;const a=seed%l.times.length;seed=(Math.imul(seed,1664525)+1013904223)>>>0;const b=seed%l.times.length;const crew=(seed&8)?[a,b]:[a];const cost=Math.max(...crew.map(j=>l.times[j]));
   const valid=!(state2.mask===(1<<l.times.length)-1&&state2.side===1)&&new Set(crew).size===crew.length&&crew.every(j=>((state2.mask>>j)&1)===state2.side)&&state2.spent+cost<=l.budget;
   const before=JSON.stringify(state2);const next=R.crossing(l,state2,crew);assert.equal(Boolean(next),valid);assert.equal(JSON.stringify(state2),before);
   if(next){assert.equal(next.mask,state2.mask^crew.reduce((m,j)=>m|(1<<j),0));assert.equal(next.spent,state2.spent+cost);assert.equal(next.side,1-state2.side);state2=next;}
   if(i%11===0||R.evaluate(l,state2).won||R.evaluate(l,state2).dead)state2=R.initial();checks++;
 }
 passed++;
}
console.log(passed+' défis optimaux, '+edgeChecks+' relaxations oracle, '+checks+' transitions déterministes.');
