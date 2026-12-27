'use strict';
const assert=require('node:assert/strict'),R=require('../studio/games/boucle-des-perles/rules.js');
// Independent oracle: walk every simple orthogonal cycle through a mandatory
// pearl, retain one orientation, prune only fully determined local constraints.
// This never calls the engine graph, victory or hint functions for enumeration.
let visits=0,cycles=0,checks=0,actions=0,rejected=0,hints=0,terminal=0;
function oracle(level){
  const n=level.size,clues=new Map(level.pearls),start=level.pearls.find(p=>p[1]==='B')[0],all=(1n<<BigInt(n*n))-1n,required=level.pearls.reduce((m,[p])=>m|1n<<BigInt(p),0n),neighbors=[];
  for(let p=0;p<n*n;p++){const r=Math.floor(p/n),c=p%n;neighbors.push([[r-1,c],[r+1,c],[r,c-1],[r,c+1]].filter(([y,x])=>y>=0&&y<n&&x>=0&&x<n).map(([y,x])=>y*n+x));}
  const turn=(a,b,c)=>((Math.floor(a/n)===Math.floor(b/n))!==(Math.floor(b/n)===Math.floor(c/n)));
  function local(a,b,c,d,e){const t=clues.get(c);if(!t)return true;const at=turn(b,c,d),before=turn(a,b,c),after=turn(c,d,e);return t==='W'?!at&&(before||after):at&&!before&&!after;}
  const path=[start],answers=[];let count=0;
  function search(mask){count++;for(const q of neighbors[path.at(-1)]){
    const len=path.length,p=path[len-1];
    if(q===start){
      if(len<4||path[1]>p||(mask&required)!==required)continue;cycles++;
      if(path.every((_,i)=>local(...[-2,-1,0,1,2].map(d=>path[(i+d+len)%len]))))answers.push(path.slice());
      continue;
    }
    if(mask&(1n<<BigInt(q)))continue;
    if(len>=2){const current=clues.get(p),prior=clues.get(path[len-2]),t=turn(path[len-2],p,q);if(current==='W'&&t||current==='B'&&!t||prior==='B'&&t)continue;}
    path.push(q);if(path.length<5||local(...path.slice(-5)))search(mask|1n<<BigInt(q));path.pop();
  }}
  search(1n<<BigInt(start));assert.ok(required<=all);visits+=count;return {answers,count,neighbors};
}
const edge=(a,b)=>a<b?`${a}:${b}`:`${b}:${a}`;
const cycleEdges=path=>path.map((p,i)=>edge(p,path[(i+1)%path.length])).sort();
let seed=7321;const random=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
for(const l of R.LEVELS){const {answers,count,neighbors}=oracle(l);assert.equal(answers.length,1,l.name);const expected=cycleEdges(answers[0]);assert.deepEqual(cycleEdges(l.witness),expected);assert.equal(R.examine(l,expected).won,true);
  for(let a=0;a<l.size**2;a++)for(let b=0;b<l.size**2;b++){assert.equal(R.adjacent(l,a,b),neighbors[a].includes(b));checks++;}
  let s=R.initial();for(const k of expected){const [a,b]=k.split(':').map(Number),m=R.toggle(l,s,a,b);assert.ok(m.ok);assert.deepEqual(R.undo(m.state),s);s=m.state;assert.equal(s.status,s.edges.length===expected.length?'won':'playing');}
  terminal++;assert.equal(R.toggle(l,s,0,1).state,s);assert.equal(R.hint(l,s),null);assert.equal(R.undo(s).status,'playing');
  for(let run=0;run<100;run++){s=R.initial();for(let j=0;j<90;j++){
    const a=random(l.size**2),b=random(3)===0?random(l.size**2):neighbors[a][random(neighbors[a].length)],k=edge(a,b),degree=p=>s.edges.filter(e=>e.split(':').map(Number).includes(p)).length;
    const legal=s.status==='playing'&&neighbors[a].includes(b)&&(s.edges.includes(k)||(degree(a)<2&&degree(b)<2));const m=R.toggle(l,s,a,b);assert.equal(m.ok,legal);actions++;
    if(!legal){rejected++;assert.equal(m.state,s);}else{assert.deepEqual(R.undo(m.state),s);s=m.state;assert.equal(s.status,JSON.stringify([...s.edges].sort())===JSON.stringify(expected)?'won':'playing');}
    const h=R.hint(l,s);if(s.status==='playing'){assert.ok(h);const hk=edge(...h.cells);if(h.kind==='remove')assert.ok(s.edges.includes(hk)&&!expected.includes(hk));else assert.ok(!s.edges.includes(hk)&&expected.includes(hk)&&s.edges.every(e=>expected.includes(e)));hints++;}
  }}
  console.log(l.name, 'unique', count,'préfixes',expected.length,'traits',JSON.stringify(answers[0]));
}
const l=R.LEVELS[1];assert.equal(R.examine(l,cycleEdges([0,1,5,4])).won,false);assert.equal(R.examine(l,cycleEdges([0,1,5,4])).reason,'black');
assert.equal(R.examine(l,[...cycleEdges([0,1,5,4]),...cycleEdges([10,11,15,14])]).reason,'multiple');assert.equal(R.examine(l,['0:1']).reason,'open');
assert.equal(R.toggle(l,R.initial(),-1,0).ok,false);assert.equal(R.toggle(l,R.initial(),0,1.1).ok,false);
console.log(JSON.stringify({visits,cycles,checks,actions,rejected,hints,terminal}));
