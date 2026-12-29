const assert=require('node:assert/strict'),R=require('../studio/games/monnaie-du-comptoir/rules.js');
function oracle(l){let examined=0;const matches=[];function rec(p){if(p.length===l.values.length){examined++;if(p.map((c,i)=>c*l.values[i]).reduce((a,b)=>a+b,0)===l.target)matches.push(p);return;}for(let n=0;n<=l.stock[p.length];n++)rec([...p,n]);}
 rec([]);const cost=Math.min(...matches.map(p=>p.reduce((a,b)=>a+b,0)));return {cost,solutions:matches.filter(p=>p.reduce((a,b)=>a+b,0)===cost),matches,examined};}
let examined=0,matches=0,transitions=0,seed=18271;
const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
assert.equal(R.LEVELS.length,6);
for(const l of R.LEVELS){
 const q=oracle(l);examined+=q.examined;matches+=q.matches.length;
 assert.equal(q.solutions.length,1);assert.deepEqual(R.optimum(l),{cost:q.cost,solutions:q.solutions});
 assert(q.matches.length>1);const inferior=q.matches.find(p=>p.reduce((a,b)=>a+b,0)>q.cost);assert(inferior);assert.equal(R.evaluate(l,inferior).exact,true);assert.equal(R.evaluate(l,inferior).won,false);
 let s=R.fresh(l);assert(R.valid(l,s));assert(!R.evaluate(l,s).won);
 for(let i=0;i<q.cost;i++){const before=JSON.stringify(s),h=R.hint(l,s);assert(h);assert.equal(h.delta,1);s=R.move(l,s,h.index,h.delta);assert.equal(JSON.stringify(JSON.parse(before)),before);}
 assert.deepEqual(s,q.solutions[0]);assert(R.evaluate(l,s).won);assert.equal(R.hint(l,s),null);
 assert.equal(R.move(l,s,-1,1),null);assert.equal(R.move(l,s,100,-1),null);assert.equal(R.move(l,s,1,2),null);assert.equal(R.move(l,R.fresh(l),0,-1),null);
 const full=l.stock.slice();assert.equal(R.move(l,full,0,1),null);assert(!R.evaluate(l,full).won);assert.equal(R.hint(l,full).delta,-1);
 assert.equal(R.evaluate(l,[]),null);assert.equal(R.valid(l,l.values.map(()=>NaN)),false);
 for(let k=0;k<2000;k++){
  if(k%43===0)s=R.fresh(l);
  const i=rand(s.length+2)-1,d=rand(3)-1,before=JSON.stringify(s),next=R.move(l,s,i,d);
  assert.equal(JSON.stringify(s),before);
  if(next){assert(R.valid(l,next));assert.equal(next[i],s[i]+d);for(let j=0;j<s.length;j++)if(j!==i)assert.equal(next[j],s[j]);s=next;}
  const e=R.evaluate(l,s);assert.equal(e.amount,s.reduce((a,c,j)=>a+c*l.values[j],0));assert.equal(e.won,e.exact&&e.pieces===q.cost);transitions++;
 }
}
console.log('6 commandes uniques : '+examined+' combinaisons exhaustives, '+matches+' rendus exacts, '+transitions+' transitions déterministes.');
