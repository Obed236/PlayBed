const assert=require('node:assert/strict');
const R=require('../studio/games/tissage-des-rubans/rules.js');
// Oracle uses independent full path enumeration per pair, then joins compatible cell masks.
function oracle(l){
 const n=l.rows*l.cols,full=(1<<n)-1,terminals=new Set(l.pairs.flat());let enumerated=0,comb=0,solutions=[];
 const adjacency=Array.from({length:n},(_,a)=>Array.from({length:n},(_,b)=>b).filter(b=>Math.abs(Math.floor(a/l.cols)-Math.floor(b/l.cols))+Math.abs(a%l.cols-b%l.cols)===1));
 const all=l.pairs.map(([start,end])=>{
  const paths=[];
  function rec(p,m){if(p.at(-1)===end){paths.push({p,m});enumerated++;return;}
   adjacency[p.at(-1)].forEach(v=>{if(!(m&(1<<v))&&(!terminals.has(v)||v===end))rec([...p,v],m|(1<<v));});
  }
  rec([start],1<<start);return paths;
 });
 function join(i,m,p){
  if(i===all.length){if(m===full)solutions.push(p);return;}
  for(const candidate of all[i]){comb++;if(!(candidate.m&m))join(i+1,m|candidate.m,[...p,candidate.p]);}
 }
 join(0,0,[]);return {solutions,enumerated,comb};
}
let pathsCount=0,joins=0,transitions=0,seed=83571;
const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
assert.equal(R.LEVELS.length,6);
for(const l of R.LEVELS){
 const o=oracle(l);pathsCount+=o.enumerated;joins+=o.comb;
 assert.equal(o.solutions.length,1,l.name);
 assert.deepEqual(R.solve(l),o.solutions);
 const a=o.solutions[0];let s=R.fresh(l);
 assert(R.valid(l,s));assert(!R.evaluate(l,s).won);
 for(let i=0;i<a.length;i++)for(let j=1;j<a[i].length;j++){
  const before=JSON.stringify(s),h=R.hint(l,s,i);assert.deepEqual(h,{ribbon:i,cell:a[i][j]});assert.equal(JSON.stringify(s),before);
  let t=R.extend(l,s,i,a[i][j]);assert(t);assert.equal(JSON.stringify(s),before);assert(R.valid(l,t));s=t;
 }
 assert.equal(R.evaluate(l,s).connected,l.pairs.length);assert.equal(R.evaluate(l,s).occupied,l.rows*l.cols);assert(R.evaluate(l,s).won);
 assert.equal(R.hint(l,s,0),null);assert.equal(R.extend(l,s,0,0),null);
 assert.equal(R.extend(l,R.fresh(l),-1,2),null);assert.equal(R.extend(l,R.fresh(l),999,2),null);
 assert.equal(R.valid(l,[]),false);assert.equal(R.evaluate(l,[]),null);
 for(let k=0;k<2000;k++){
  if(k%17===0)s=R.fresh(l);const i=rand(s.length);const v=rand(l.rows*l.cols+4)-2;
  const before=JSON.stringify(s),next=R.extend(l,s,i,v);
  assert.equal(JSON.stringify(s),before);
  if(next){assert(R.valid(l,next));assert.equal(next[i].at(-1),v);assert.equal(next[i].length,s[i].length+1);for(let j=0;j<s.length;j++)if(j!==i)assert.deepEqual(next[j],s[j]);s=next;}
  if(R.evaluate(l,s).won)assert(l.pairs.every(([_,b],j)=>s[j].at(-1)===b));
  transitions++;
 }
}
console.log('6 niveaux uniques : '+pathsCount+' chemins oracle indépendants, '+joins+' assemblages examinés, '+transitions+' transitions déterministes.');
