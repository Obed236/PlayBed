const assert=require('node:assert/strict');
const R=require('../studio/games/dalles-du-givre/rules.js');
const dirs=['N','E','S','O'];
// Independent oracle: each state represented by row and column, inspect an entire ray to the first obstacle; breadth by exact path length counts distinct sequences.
function oracleSlide(l,p,d){
 const grid=Array.from({length:l.size},(_,r)=>Array.from({length:l.size},(_,c)=>l.walls.includes(r*l.size+c)));
 const r=Math.floor(p/l.size),c=p%l.size;const line=[];
 if(d==='N')for(let y=r-1;y>=0;y--)line.push([y,c]);
 if(d==='S')for(let y=r+1;y<l.size;y++)line.push([y,c]);
 if(d==='E')for(let x=c+1;x<l.size;x++)line.push([r,x]);
 if(d==='O')for(let x=c-1;x>=0;x--)line.push([r,x]);
 const trail=[p];for(const [y,x] of line){if(grid[y][x])break;trail.push(y*l.size+x);}
 return trail.length<2?null:{position:trail.at(-1),trail};
}
function oracle(l){
 let active=new Map([[l.start,1]]),checks=0;
 for(let depth=1;depth<=l.budget;depth++){
  const next=new Map();
  for(const [p,count] of active)for(const d of dirs){checks++;const ray=oracleSlide(l,p,d);if(!ray)continue;next.set(ray.position,(next.get(ray.position)||0)+count);}
  if(next.has(l.goal))return {depth,count:next.get(l.goal),checks};
  active=next;
 }
 return {depth:null,count:0,checks};
}
let transitions=0,rayChecks=0,oracleChecks=0,solved=0,passGoal=0;
for(const l of R.LEVELS){
 const o=oracle(l);assert.equal(o.depth,l.budget);assert.equal(o.count,1);oracleChecks+=o.checks;
 const p=R.solve(l);assert.equal(p.length,l.budget);let s=R.initial(l);
 for(const d of p){const before=JSON.stringify(s),next=R.move(l,s,d);assert(next);assert.equal(JSON.stringify(s),before);assert.equal(next.moves,s.moves+1);s=next;}
 assert(R.evaluate(l,s).won);assert.equal(R.move(l,s,'N'),null);
 assert.equal(R.solve({...l,budget:l.budget-1}),null);
 for(let pos=0;pos<l.size*l.size;pos++)if(!l.walls.includes(pos))for(const d of dirs){assert.deepEqual(R.slide(l,pos,d),oracleSlide(l,pos,d));rayChecks++;}
 assert.equal(R.slide(l,-1,'N'),null);assert.equal(R.slide(l,l.start,'X'),null);assert.equal(R.slide(l,l.walls[0],'N'),null);assert.equal(R.move(l,{position:l.start,moves:l.budget,trail:[l.start]},'E'),null);
 let seed=127394,state=R.initial(l);
 for(let i=0;i<2000;i++){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;const d=dirs[(seed>>>8)%4],expected=oracleSlide(l,state.position,d),before=JSON.stringify(state);
  const next=R.move(l,state,d),valid=state.position!==l.goal&&state.moves<l.budget&&expected!==null;
  assert.equal(Boolean(next),valid);assert.equal(JSON.stringify(state),before);
  if(next){assert.equal(next.position,expected.position);assert.equal(next.moves,state.moves+1);assert.deepEqual(next.trail,expected.trail);if(next.trail.includes(l.goal)&&next.position!==l.goal){assert(!R.evaluate(l,next).won);passGoal++;}state=next;}
  if(i%11===0||R.evaluate(l,state).won||R.evaluate(l,state).dead)state=R.initial(l);
  transitions++;
 }solved++;
}
assert(passGoal>0);
console.log(solved+' labyrinthes optimaux uniques, '+oracleChecks+' transitions oracle, '+rayChecks+' rayons exhaustifs, '+transitions+' transitions déterministes, '+passGoal+' passages intermédiaires sur A refusés.');
