const assert=require("node:assert/strict"),R=require("../studio/games/reliefs-en-projection/rules.js");
let boards=0,steps=0,seed=43117;const rand=n=>(seed=(1664525*seed+1013904223)>>>0)%n;
// Transpose the search: independent enumeration of column vectors, then test rows.
function oracle(l){
 const options=[];
 for(let c=0;c<l.cols;c++){
  const all=[];function go(v){if(v.length===l.rows){boards++;if(v.reduce((a,b)=>a+b,0)===l.colSums[c]&&Math.max(...v)===l.colMax[c]&&v.every((x,r)=>l.fixed[r*l.cols+c]<0||x===l.fixed[r*l.cols+c]))all.push(v);return;}for(let x=0;x<=3;x++)go([...v,x]);}
  go([]);options.push(all);
 }
 const out=[];function visit(c,columns){
  if(c===l.cols){const a=Array.from({length:l.rows*l.cols},(_,i)=>columns[i%l.cols][Math.floor(i/l.cols)]);
   for(let r=0;r<l.rows;r++){const v=a.slice(r*l.cols,(r+1)*l.cols);if(v.reduce((a,b)=>a+b,0)!==l.rowSums[r]||Math.max(...v)!==l.rowMax[r])return;}
   out.push(a);return;}
  for(const vec of options[c]){if(vec.some((x,r)=>x>l.rowMax[r]||x+columns.reduce((s,v)=>s+v[r],0)>l.rowSums[r]))continue;visit(c+1,[...columns,vec]);}
 }
 visit(0,[]);return out;
}
assert.equal(R.levels.length,6);
for(const l of R.levels){
 const expected=oracle(l);assert.equal(expected.length,1,l.title);assert.deepEqual(R.solve(l,R.fresh(l),20),expected);
 let p=R.fresh(l);assert(!R.evaluate(l,p).won);assert(!R.valid(l,Array(p.length)));assert(!R.valid(l,p.map(()=>4)));
 for(const [i,v] of expected[0].entries()){if(l.fixed[i]>=0){assert(!R.assign(l,p,i,3).ok);continue;}const old=JSON.stringify(p),q=R.assign(l,p,i,v);assert(q.ok);assert.equal(JSON.stringify(p),old);p=q.cells;}
 assert(R.evaluate(l,p).won);assert.equal(R.hint(l,p).at,null);
 p=R.fresh(l);while(p.includes(-1)){const old=JSON.stringify(p),h=R.hint(l,p);assert(Number.isInteger(h.at));assert.equal(JSON.stringify(p),old);p=R.assign(l,p,h.at,h.value).cells;}assert(R.evaluate(l,p).won);
 p=R.fresh(l);for(let n=0;n<2500;n++){const i=rand(p.length),v=rand(5)-1,old=JSON.stringify(p),q=R.assign(l,p,i,v);assert.equal(JSON.stringify(p),old);if(q.ok)p=q.cells;else assert.equal(q.cells,p);assert(R.valid(l,p));steps++;}
}
console.log("Reliefs : 6 solutions uniques ; "+boards+" vecteurs-colonnes exhaustifs ; "+steps+" transitions et indices sans mutation");
