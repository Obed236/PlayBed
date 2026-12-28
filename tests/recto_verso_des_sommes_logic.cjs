const assert=require("node:assert/strict");
const R=require("../studio/games/recto-verso-des-sommes/rules.js");
// Independent exhaustive oracle: every allowed bit mask, direct weighted
// row/column sums, no calls to the candidate solver or inspector.
function oracle(l){
 let tested=0,answers=[];
 for(let mask=0;mask<2**l.cards.length;mask++){
   if((mask&l.fixed)!==(l.initial&l.fixed))continue;
   tested++;
   const values=l.cards.map((pair,i)=>pair[Math.floor(mask/2**i)%2]);
   const rows=Array.from({length:l.height},(_,r)=>values.slice(r*l.width,(r+1)*l.width).reduce((a,b)=>a+b,0));
   const cols=Array.from({length:l.width},(_,c)=>values.filter((_,i)=>i%l.width===c).reduce((a,b)=>a+b,0));
   if(rows.every((v,i)=>v===l.rows[i])&&cols.every((v,i)=>v===l.cols[i]))answers.push(mask);
   const report=R.inspect(l,mask);assert(report.valid);assert.deepEqual(report.rows,rows);assert.deepEqual(report.cols,cols);
   assert.equal(report.won,rows.every((v,i)=>v===l.rows[i])&&cols.every((v,i)=>v===l.cols[i]));
 }
 return {tested,answers};
}
const solutions=[110,54,1389,46001,14235,61992];
assert.equal(R.LEVELS.length,6);
for(const [i,l] of R.LEVELS.entries()){
 const {tested,answers}=oracle(l);
 assert.deepEqual(answers,[solutions[i]],l.name);assert.deepEqual(R.solve(l),answers);
 let mask=R.fresh(l);assert(R.valid(l,mask));assert(!R.inspect(l,mask).won);
 for(const invalid of [-1,1<<l.cards.length,1.3,NaN]){assert(!R.valid(l,invalid));assert.equal(R.flip(l,invalid,0),null);}
 for(const idx of [-1,l.cards.length,1.5,"0"])assert.equal(R.flip(l,mask,idx),null);
 let count=0;
 while(!R.inspect(l,mask).won){
   const h=R.hint(l,mask);assert(h&&!R.locked(l,h.index));assert.equal(h.face,R.face(answers[0],h.index));
   const old=mask;mask=R.flip(l,mask,h.index);assert.notEqual(mask,old);assert.equal(R.flip(l,mask,h.index),old);
   assert(++count<=l.cards.length);
 }
 assert.equal(mask,answers[0]);assert.equal(R.hint(l,mask),null);
 for(let j=0;j<l.cards.length;j++)if(R.locked(l,j))assert.equal(R.flip(l,mask,j),null);
 console.log(l.name,tested,"états autorisés, unique",mask,"retournements",count);
}
