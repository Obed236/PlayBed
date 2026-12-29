const assert=require("node:assert/strict"),R=require("../studio/games/etoiles-des-secteurs/rules.js");
let permutations=0,transitions=0,seed=192744;const rand=n=>(seed=(1664525*seed+1013904223)>>>0)%n;
function oracle(l){
 const out=[],n=l.size;
 function go(cols){
  if(cols.length===n){permutations++;if(cols.some((c,r)=>r>0&&Math.abs(c-cols[r-1])<2))return;const cells=cols.map((c,r)=>r*n+c);if(new Set(cells.map(i=>l.regions[i])).size===n)out.push(cells);return;}
  for(let c=0;c<n;c++)if(!cols.includes(c))go([...cols,c]);
 }
 go([]);return out;
}
function connected(l,k){
 const a=l.regions.indexOf(k),n=l.size,q=[a],seen=new Set(q);while(q.length){const i=q.shift(),r=Math.floor(i/n),c=i%n;for(const [dr,dc] of [[0,1],[0,-1],[1,0],[-1,0]]){const nr=r+dr,nc=c+dc,j=nr*n+nc;if(nr>=0&&nc>=0&&nr<n&&nc<n&&l.regions[j]===k&&!seen.has(j)){seen.add(j);q.push(j);}}}return seen.size===l.regions.filter(v=>v===k).length;
}
assert.equal(R.levels.length,6);
for(const l of R.levels){
 assert.equal(l.regions.length,l.size**2);assert.equal(new Set(l.regions).size,l.size);
 for(let k=0;k<l.size;k++)assert(connected(l,k),"Disconnected sector");
 const expected=oracle(l);assert.equal(expected.length,1,l.title);assert.deepEqual(R.solve(l,[],20),expected);
 let stars=[];for(const i of expected[0]){const old=JSON.stringify(stars),q=R.toggle(l,stars,i);assert(q.ok);assert.equal(JSON.stringify(stars),old);stars=q.stars;}
 assert(R.complete(l,stars));assert(!R.complete(l,stars.slice(1)));assert(!R.valid(l,Array(1)));assert(!R.valid(l,[0,0]));assert(!R.valid(l,[l.size**2]));assert(!R.valid(l,["1"]));
 const removed=R.toggle(l,stars,stars[0]);assert(removed.ok);assert.equal(removed.stars.length,stars.length-1);
 stars=[];for(let i=0;i<l.size;i++){const old=JSON.stringify(stars),h=R.hint(l,stars);assert(Number.isInteger(h.cell));assert.equal(JSON.stringify(stars),old);stars=R.toggle(l,stars,h.cell).stars;}
 assert(R.complete(l,stars));assert.equal(R.hint(l,stars).cell,null);
 stars=[];for(let i=0;i<2500;i++){const a=rand(l.size**2),old=JSON.stringify(stars),q=R.toggle(l,stars,a);assert.equal(JSON.stringify(stars),old);if(q.ok)stars=q.stars;else assert.equal(q.stars,stars);assert(R.valid(l,stars));transitions++;}
}
console.log("Étoiles : 6 solutions uniques ; "+permutations+" permutations exhaustives ; "+transitions+" transitions, secteurs connexes et indices sans mutation");
