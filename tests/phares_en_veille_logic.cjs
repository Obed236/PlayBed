const assert=require("node:assert/strict");
const R=require("../studio/games/phares-en-veille/rules.js");
// Independent oracle builds horizontal and vertical segments (not ray masks
// from product). Enumerate all lamp subsets; clues first, then segments.
function oracle(l){
 const rows=[],cols=[],cellMap=new Map(l.opens.map((cell,i)=>[cell,i]));
 for(let y=0;y<l.size;y++){let group=0;for(let x=0;x<=l.size;x++){const i=cellMap.get(y*l.size+x);if(x===l.size||i===undefined){if(group)rows.push(group);group=0;}else group|=1<<i;}}
 for(let x=0;x<l.size;x++){let group=0;for(let y=0;y<=l.size;y++){const i=cellMap.get(y*l.size+x);if(y===l.size||i===undefined){if(group)cols.push(group);group=0;}else group|=1<<i;}}
 const clues=[];for(let cell=0;cell<l.grid.length;cell++)if(/^[0-4]$/.test(l.grid[cell])){
   const y=Math.floor(cell/l.size),x=cell%l.size;let mask=0;
   for(const [a,b] of [[y-1,x],[y+1,x],[y,x-1],[y,x+1]])if(a>=0&&b>=0&&a<l.size&&b<l.size){const i=cellMap.get(a*l.size+b);if(i!==undefined)mask|=1<<i;}
   clues.push([mask,Number(l.grid[cell])]);
 }
 const segments=[...rows,...cols],answers=[];
 const pop=v=>{let n=0;for(;v;v&=v-1)n++;return n;};
 for(let lamp=0;lamp<=l.all;lamp++){
   if(!clues.every(([m,k])=>pop(lamp&m)===k))continue;
   if(segments.some(m=>pop(lamp&m)>1))continue;
   let lit=0;for(const m of segments)if(lamp&m)lit|=m;
   if(lit===l.all)answers.push(lamp);
 }
 // Independent inspector sampling covers both valid and invalid placements.
 let seed=2503;for(let j=0;j<3000;j++){
   seed=(Math.imul(seed,1664525)+1013904223)>>>0;const lamp=seed&l.all;
   let lit=0,conflict=0;
   for(const m of segments){const lamps=lamp&m;if(lamps)lit|=m;if(pop(lamps)>1)conflict|=lamps;}
   const s=R.inspect(l,{lamps:lamp,marks:0});
   assert.equal(s.lit,lit);assert.equal(s.conflicts,conflict);
   assert.deepEqual(s.clues.map(c=>c.count),clues.map(([m])=>pop(lamp&m)));
 }
 return answers;
}
const expected=[718,1508,14904,8866,120602,151893];
for(const [i,l] of R.LEVELS.entries()){
 assert.deepEqual(oracle(l),[expected[i]]);assert.deepEqual(R.solve(l),[expected[i]]);
 let s=R.fresh();assert(!R.inspect(l,s).won);
 for(const cell of [-1,l.grid.length,1.3,"0"])assert.equal(R.cycle(l,s,cell),null);
 for(const cell of l.grid.keys())if(l.index[cell]<0)assert.equal(R.cycle(l,s,cell),null);
 let n=0;while(!R.inspect(l,s).won){const h=R.hint(l,s);assert(h&&h.kind==="place");
  const old=JSON.stringify(s);const next=R.cycle(l,s,h.cell);assert.equal(JSON.stringify(s),old);s=next;assert(++n<=l.opens.length);
 }
 assert.equal(s.lamps,expected[i]);assert.equal(R.hint(l,s),null);
 const j=l.opens.findIndex((_,k)=>!(expected[i]&(1<<k)));const wrong=R.cycle(l,s,l.opens[j]);
 assert.equal(R.hint(l,wrong).kind,"remove");
 const marked=R.cycle(l,wrong,l.opens[j]);assert(R.inspect(l,marked).won);
 assert.equal(marked.lamps,s.lamps);assert.equal(R.cycle(l,marked,l.opens[j]).marks,0);
 console.log(l.name,l.all+1,"masques indépendants, solution",expected[i],"phares",n);
}
