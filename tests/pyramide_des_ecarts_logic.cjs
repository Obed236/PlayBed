const assert=require('node:assert/strict');
const R=require('../studio/games/pyramide-des-ecarts/rules.js');
function* permutations(a){if(a.length===0){yield [];return;}for(let i=0;i<a.length;i++)for(const tail of permutations(a.filter((_,k)=>k!==i)))yield [a[i],...tail];}
function oracle(l,s){const rows=[s];while(rows.at(-1).length>1){let a=rows.at(-1);const b=[];for(let j=1;j<a.length;j++)b.push(Math.max(a[j-1],a[j])-Math.min(a[j-1],a[j]));rows.push(b);}return l.clues.every(([r,c,v])=>rows[r][c]===v);}
let total=0,transitions=0;let seed=29;const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
for(const l of R.LEVELS){const solutions=[];for(const s of permutations(l.tokens)){total++;const expected=oracle(l,s),e=R.evaluate(l,s);assert.equal(Boolean(e?.won),expected);if(expected)solutions.push(s);}
 assert.equal(solutions.length,1,l.name);assert.deepEqual(R.solve(l),solutions);let current=R.fresh(l);assert(R.valid(l,current));assert(!R.evaluate(l,current).won);
 const empty=current.slice();assert.equal(R.place(l,current,-1,l.tokens[0]),null);assert.equal(R.place(l,current,0,999),null);assert.deepEqual(current,empty);
 const malformed=Array(current.length);assert.equal(R.evaluate(l,malformed),null);assert.equal(R.hint(l,malformed),null);
 for(let t=0;t<2000;t++){const before=current.slice();const v=rand(5)===0?null:l.tokens[rand(l.tokens.length)];const next=R.place(l,current,rand(l.tokens.length),v);assert.deepEqual(current,before);if(next){assert(R.valid(l,next));assert.equal(new Set(next.filter(v=>v!==null)).size,next.filter(v=>v!==null).length);current=next;}transitions++;if(t%50===0){let s=current;for(let steps=0;steps<=l.tokens.length;steps++){const h=R.hint(l,s);if(!h){assert(R.evaluate(l,s).won);break;}const previous=s,old=previous.slice();s=R.place(l,previous,h.slot,h.value);assert(s);assert.deepEqual(previous,old);}assert(R.evaluate(l,s).won);}}
 let s=R.fresh(l);for(const [i,v] of solutions[0].entries())s=R.place(l,s,i,v);assert.deepEqual(s,solutions[0]);assert(R.evaluate(l,s).won);assert.equal(R.hint(l,s),null);
 const duplicate=s.slice();duplicate[1]=duplicate[0];assert.equal(R.evaluate(l,duplicate),null);assert.equal(R.place(l,duplicate,0,l.tokens[0]),null);
}
console.log('6 niveaux uniques; '+total+' permutations; '+transitions+' transitions.');
