const assert=require("node:assert/strict"),R=require("../studio/games/binomes-du-calcul/rules.js");
const known=[
 [[8,13,6,5],["+","-"]],[[8,9,6,11],["+","×"]],[[6,2,8,4],["÷","-"]],
 [[19,18,7,12,4,13],["-","+","×"]],[[9,15,10,5,7,6],["×","÷","-"]],[[6,15,14,2,4,16],["×","÷","+"]]
];
function* perms(xs){if(!xs.length){yield [];return;}for(let i=0;i<xs.length;i++)for(const p of perms(xs.slice(0,i).concat(xs.slice(i+1))))yield [xs[i],...p];}
const arithmetic={"+":(a,b)=>a+b,"-":(a,b)=>a-b,"×":(a,b)=>a*b,"÷":(a,b)=>a/b};
let assignments=0;
R.LEVELS.forEach((l,i)=>{
 const answers=[];
 for(const a of perms(l.numbers))for(const ops of perms(l.ops)){
  assignments++;
  const values=ops.map((op,j)=>arithmetic[op](a[2*j],a[2*j+1]));
  if(values.every((v,j)=>v===l.targets[j])&&ops.every((op,j)=>!["+","×"].includes(op)||a[2*j]<a[2*j+1]))answers.push([a,ops]);
 }
 assert.deepEqual(answers,[known[i]]);
 const target={numbers:known[i][0].map(n=>l.numbers.indexOf(n)),ops:known[i][1].map(o=>l.ops.indexOf(o))};
 assert.deepEqual(R.solve(l),[target]);assert(R.evaluate(l,target).won);
 for(let j=0;j<l.ops.length;j++)if(["+","×"].includes(known[i][1][j])){
  const mirrored={numbers:target.numbers.slice(),ops:target.ops.slice()};
  [mirrored.numbers[j*2],mirrored.numbers[j*2+1]]=[mirrored.numbers[j*2+1],mirrored.numbers[j*2]];
  assert(R.evaluate(l,mirrored).won);assert.equal(R.hint(l,mirrored),null);
 }
 let state=R.fresh(l);assert.equal(R.evaluate(l,state).won,false);
 let n=0;
 while(!R.evaluate(l,state).won&&n<20){const h=R.hint(l,state);assert(h);const before=JSON.stringify(state);const next=R.assign(l,state,h.kind,h.slot,h.value);assert.equal(JSON.stringify(state),before);state=next;n++;}
 assert(R.evaluate(l,state).won);assert.equal(n,l.numbers.length+l.ops.length);
 assert.equal(R.hint(l,state),null);
 const moved=R.assign(l,state,"numbers",1,state.numbers[0]);assert.equal(moved.numbers[0],null);
 assert.equal(moved.numbers[1],state.numbers[0]);assert.equal(R.evaluate(l,moved).won,false);
 assert.equal(R.assign(l,state,"numbers",999,0),null);
 assert.equal(R.assign(l,state,"ops",0,999),null);
 assert.equal(R.evaluate(l,{numbers:Array(l.numbers.length).fill(0),ops:state.ops}),null);
});
assert.equal(R.calculate(5,"÷",2),null);assert.equal(R.calculate(4,"÷",2),2);
assert.equal(assignments,13104);
console.log("Binômes : 6 solutions uniques modulo commutation, "+assignments+" permutations exhaustives indépendantes, indice et déplacement vérifiés");
