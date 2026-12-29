const assert=require("node:assert/strict"),R=require("../studio/games/collier-des-sommes/rules.js");
let visited=0;
function* perms(xs){if(!xs.length){yield [];return;}for(let i=0;i<xs.length;i++)for(const p of perms(xs.slice(0,i).concat(xs.slice(i+1))))yield [xs[i],...p];}
for(const [i,l] of R.LEVELS.entries()){
 assert.equal(l.tokens.length,i+4);assert.equal(new Set(l.tokens).size,l.tokens.length);
 const solutions=[];
 for(const suffix of perms(l.tokens.filter(t=>t!==l.anchor))){
  const s=[l.anchor,...suffix],oracle=s.every((x,j)=>x+s[(j+1)%s.length]===l.sums[j]);visited++;
  assert.equal(R.won(l,s),oracle);if(oracle)solutions.push(s);
 }
 assert.equal(solutions.length,1);let state=R.fresh(l);assert(R.valid(l,state));assert(!R.won(l,state));
 const sparse=R.fresh(l);delete sparse[1];
 assert.equal(R.valid(l,sparse),false);assert.equal(R.judge(l,sparse),null);assert.equal(R.won(l,sparse),false);
 assert.equal(R.hint(l,sparse),null);assert.equal(R.move(l,sparse,1,l.tokens.find(x=>x!==l.anchor)),null);
 const implicit=R.fresh(l);implicit[1]=undefined;assert.equal(R.valid(l,implicit),false);

 assert.equal(R.move(l,state,0,l.tokens[1]),null);assert.equal(R.move(l,state,1,l.anchor),null);
 for(let j=1;j<state.length;j++){let h=R.hint(l,state);assert.deepEqual(h,{slot:j,token:solutions[0][j]});const next=R.move(l,state,j,h.token);assert.equal(state[j],null);state=next;}
 assert(R.won(l,state));assert.equal(R.hint(l,state),null);
 const moved=R.move(l,state,1,state[2]);assert.equal(moved[2],null);assert(R.valid(l,moved));assert(!R.won(l,moved));
 assert.equal(R.move(l,moved,1,null)[1],null);
}
console.log("Collier : six solutions uniques, "+visited+" permutations");
