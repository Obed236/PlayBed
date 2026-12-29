const assert=require("node:assert/strict"),R=require("../studio/games/dominos-du-registre/rules.js");
let tilings=0,transitions=0,seed=192873;
const rand=n=>(seed=(1664525*seed+1013904223)>>>0)%n;
function oracle(l){
 const out=[],all=new Set(Array.from({length:l.cells.length},(_,i)=>i));
 const key=(a,b)=>Math.min(l.cells[a],l.cells[b])+":"+Math.max(l.cells[a],l.cells[b]);
 function go(free,pairs){
  if(!free.size){tilings++;const types=new Set(pairs.map(p=>key(...p)));if(types.size===l.cells.length/2)out.push(pairs.map(p=>p.slice()));return;}
  const a=Math.min(...free),r=Math.floor(a/l.cols),c=a%l.cols;
  for(const [dr,dc] of [[1,0],[0,1],[-1,0],[0,-1]]){const nr=r+dr,nc=c+dc,b=nr*l.cols+nc;if(nr<0||nr>=l.rows||nc<0||nc>=l.cols||!free.has(b))continue;const next=new Set(free);next.delete(a);next.delete(b);go(next,[...pairs,[a,b]]);}
 }
 go(all,[]);return out;
}
const canon=p=>p.map(([a,b])=>[Math.min(a,b),Math.max(a,b)].join(":")).sort().join("|");
assert.equal(R.levels.length,6);
for(const l of R.levels){
 assert.equal(l.cells.length,l.rows*l.cols);const expected=oracle(l);assert.equal(expected.length,1,l.title);
 const actual=R.solve(l,[],20);assert.equal(actual.length,1);assert.equal(canon(actual[0]),canon(expected[0]));
 assert.equal(R.inventory(l).length,l.cells.length/2);
 let p=[];for(const [a,b] of actual[0]){const before=JSON.stringify(p),q=R.add(l,p,b,a);assert(q.ok);assert.equal(JSON.stringify(p),before);assert(!R.add(l,q.pairs,a,b).ok);p=q.pairs;}
 assert(R.complete(l,p));assert(!R.complete(l,p.slice(1)));assert(!R.valid(l,Array(1)));assert(!R.valid(l,[[0,0]]));assert(!R.valid(l,[[0,l.cells.length]]));assert(!R.valid(l,[[0,"1"]]));
 p=[];for(let i=0;i<l.cells.length/2;i++){const old=JSON.stringify(p),h=R.hint(l,p);assert(h.pair);assert.equal(JSON.stringify(p),old);const q=R.add(l,p,...h.pair);assert(q.ok);p=q.pairs;}
 assert(R.complete(l,p));assert.equal(R.hint(l,p).pair,null);
 p=[];for(let i=0;i<2500;i++){const a=rand(l.cells.length),b=rand(l.cells.length);if(rand(5)===0)p=p.slice(0,-1);else{const old=JSON.stringify(p),q=R.add(l,p,a,b);assert.equal(JSON.stringify(p),old);if(q.ok)p=q.pairs;else assert.equal(q.pairs,p);}assert(R.valid(l,p));transitions++;}
}
console.log("Dominos : 6 solutions uniques ; "+tilings+" pavages exhaustifs ; "+transitions+" transitions et indices sans mutation");
