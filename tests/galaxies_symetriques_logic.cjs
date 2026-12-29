const assert=require("node:assert/strict"),R=require("../studio/games/galaxies-symetriques/rules.js");
let candidateRegions=0,coverNodes=0,steps=0,seed=871122;const rand=n=>(seed=(1664525*seed+1013904223)>>>0)%n;
function oracle(l){
 const n=l.rows*l.cols,w=l.cols,all=Array.from({length:n},(_,i)=>i);
 const anchorSets=l.centers.map(([y,x])=>all.filter(i=>Math.abs(2*Math.floor(i/w)-y)<=1&&Math.abs(2*(i%w)-x)<=1));
 const other=(k,i)=>{const [y,x]=l.centers[k],a=y-Math.floor(i/w),b=x-i%w;return a>=0&&a<l.rows&&b>=0&&b<w?a*w+b:-1;};
 const adj=(a,b)=>Math.abs(Math.floor(a/w)-Math.floor(b/w))+Math.abs(a%w-b%w)===1;
 // Generate connected regions by symmetric growth from the center, not powerset enumeration.
 const options=anchorSets.map((anchors,k)=>{
  const allowed=new Set(all.filter(i=>!anchorSets.some((a,j)=>j!==k&&a.includes(i)))),seen=new Map(),initial=new Set(anchors);
  const stack=[initial];while(stack.length){const g=stack.pop(),key=[...g].sort((a,b)=>a-b).join(",");if(seen.has(key))continue;seen.set(key,g);candidateRegions++;
   for(const a of all){if(!allowed.has(a)||g.has(a)||![...g].some(x=>adj(x,a)))continue;const b=other(k,a);if(!allowed.has(b))continue;const next=new Set([...g,a,b]);if([...next].every(i=>next.has(other(k,i))))stack.push(next);}
  }
  return [...seen.values()];
 });
 const out=[];function visit(k,used,regions){coverNodes++;if(k===options.length){if(used.size===n){const a=Array(n).fill(-1);regions.forEach((g,j)=>g.forEach(i=>a[i]=j));out.push(a);}return;}
  for(const s of options[k])if([...s].every(i=>!used.has(i)))visit(k+1,new Set([...used,...s]),[...regions,s]);
 }visit(0,new Set(),[]);return out;
}
assert.equal(R.levels.length,6);
for(const l of R.levels){
 const expected=oracle(l);assert.equal(expected.length,1,l.title);assert.deepEqual(R.solve(l,R.fresh(l),20),expected);
 let p=R.fresh(l);assert(R.valid(l,p));assert(!R.evaluate(l,p).won);assert(!R.valid(l,Array(p.length)));assert(!R.valid(l,p.map(()=>-1)));assert(!R.assign(l,p,0,-1).ok);
 for(let i=0;i<p.length;i++){if(p[i]>=0)continue;const k=expected[0][i],j=R.mirror(l,k,i),old=JSON.stringify(p),q=R.assign(l,p,k,i);assert(q.ok);assert.equal(JSON.stringify(p),old);assert.equal(q.cells[i],k);assert.equal(q.cells[j],k);p=q.cells;}
 assert(R.evaluate(l,p).won);assert.equal(R.hint(l,p).at,null);
 p=R.fresh(l);while(p.includes(-1)){const old=JSON.stringify(p),h=R.hint(l,p);assert(Number.isInteger(h.at));assert.equal(JSON.stringify(p),old);p=R.assign(l,p,h.region,h.at).cells;}assert(R.evaluate(l,p).won);
 p=R.fresh(l);for(let t=0;t<2500;t++){const i=rand(p.length),k=rand(l.centers.length),old=JSON.stringify(p),q=R.assign(l,p,k,i);assert.equal(JSON.stringify(p),old);if(q.ok)p=q.cells;else assert.equal(q.cells,p);assert(R.valid(l,p));steps++;}
}
console.log("Galaxies : 6 solutions uniques ; "+candidateRegions+" possibilités connexes, "+coverNodes+" nœuds de couverture exacte ; "+steps+" transitions et indices sans mutation");
