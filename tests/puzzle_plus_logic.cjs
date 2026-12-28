const assert=require('node:assert/strict');const P=require('../static/js/puzzle-plus.js');
function rng(seed){return ()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);}
for(let i=0;i<3;i++){
 const shapes=P.tangram(i);
 assert.equal(shapes.length,7);
 shapes.forEach((s,j)=>assert.ok(Array.from({length:8},(_,turn)=>P.fits(j,turn,s)).some(Boolean)));
 const area=p=>Math.abs(p.reduce((a,[x,y],j)=>{const [u,v]=p[(j+1)%p.length];return a+x*v-y*u;},0)/2);
 assert.equal(shapes.reduce((a,p)=>a+area(p),0),16);
}
for(const n of [4,5,6])for(let i=1;i<=5;i++){
 const result=P.pipeNetwork(n,rng(i));assert.equal(P.pipeCheck(result.solution,n).won,true);assert.equal(P.pipeCheck(result.masks,n).won,false);
 const f=P.futoshiki(n,rng(i));assert.equal(P.latinSolve(f.givens,n,f.relations).count,1);assert.deepEqual(P.latinSolve(f.givens,n,f.relations).solution,f.solution);
}
for(const n of [3,4,5]){
 const pieces=P.jigsaw(n,rng(n));assert.equal(new Set(pieces).size,n*n);assert.equal(P.solvedPuzzle(pieces),false);
 let ordered=pieces.slice();for(let i=0;i<ordered.length;i++)ordered=P.swap(ordered,i,ordered.indexOf(i));assert.equal(P.solvedPuzzle(ordered),true);
}
function kakuroCount(game){
 const options=game.runs.map(r=>{
  const out=[];function go(list,total){if(list.length===r.cells.length){if(total===r.sum)out.push(list);return;}for(let v=1;v<=9;v++)if(!list.includes(v)&&total+v<=r.sum)go([...list,v],total+v);}go([],0);return out;
 });
 const cells=game.solution.map((v,i)=>v>0?i:-1).filter(i=>i>=0);
 const map=new Map(cells.map(i=>[i,game.runs.map((r,j)=>[j,r.cells.indexOf(i)]).filter(a=>a[1]>=0)]));
 function search(rem,opts){
  if(!rem.length)return 1;
  function domain(i){const [a,b]=map.get(i);return [...new Set(opts[a[0]].map(t=>t[a[1]]))].filter(v=>opts[b[0]].some(t=>t[b[1]]===v));}
  const i=rem.slice().sort((a,b)=>domain(a).length-domain(b).length)[0];let count=0;
  for(const v of domain(i)){const next=opts.slice();map.get(i).forEach(([r,j])=>next[r]=opts[r].filter(t=>t[j]===v));count+=search(rem.filter(j=>j!==i),next);if(count>=2)return count;}
  return count;
 }
 return search(cells,options);
}
P.KAKURO.forEach((_,i)=>{const game=P.kakuro(i);assert.equal(kakuroCount(game),1);assert.equal(P.kakuroWin(game.solution,game),true);});
// Conflit Kakuro : un groupe incomplet ayant déjà atteint son total est impossible
// (les cases libres restantes exigent des chiffres positifs, donc un dépassement).
{const run={cells:[0,1],sum:8};
 assert.deepEqual(P.kakuroRun([8,0],run),{bad:true,done:false});
 assert.deepEqual(P.kakuroRun([0,8],run),{bad:true,done:false});
 assert.deepEqual(P.kakuroRun([7,0],run),{bad:false,done:false});
 assert.deepEqual(P.kakuroRun([0,0],run),{bad:false,done:false});
 assert.deepEqual(P.kakuroRun([7,1],run),{bad:false,done:true});
 assert.deepEqual(P.kakuroRun([6,1],run),{bad:true,done:false});
 assert.deepEqual(P.kakuroRun([9,0],run),{bad:true,done:false});
 assert.deepEqual(P.kakuroRun([4,4],run),{bad:true,done:false});
 const game=P.kakuro(0),board=game.solution.map(v=>v<0?-1:0);board[5]=8;
 assert.equal(P.kakuroRun(board,game.runs.find(r=>r.direction==='right'&&r.sum===8)).bad,true);
 assert.equal(P.kakuroWin(board,game),false);}
function hashiCount(game){
 let count=0,solution=null;const vals=game.edges.map(()=>0),rem=game.nodes.map(n=>n.n);
 function scan(i){
  if(count>=2)return;
  if(i>=vals.length){if(rem.every(n=>n===0)&&P.hashiWin(game,vals)){count++;solution=vals.slice();}return;}
  const [a,b]=game.edges[i];for(let n=0;n<=Math.min(2,rem[a],rem[b]);n++){
   if(n&&vals.some((v,j)=>j<i&&v&&P.crosses(game,i,j)))continue;
   vals[i]=n;rem[a]-=n;rem[b]-=n;
   if(rem.every((v,k)=>v>=0&&v<=2*game.edges.slice(i+1).filter(e=>e.includes(k)).length))scan(i+1);
   rem[a]+=n;rem[b]+=n;vals[i]=0;
  }
 }
 scan(0);return {count,solution};
}
P.HASHI.forEach((_,i)=>{const game=P.hashi(i),r=hashiCount(game);assert.equal(r.count,1);assert.equal(P.hashiWin(game,r.solution),true);let vals=game.edges.map(()=>0);r.solution.forEach((v,j)=>{for(let k=0;k<v;k++)vals=P.bridge(game,vals,...game.edges[j]);});assert.deepEqual(vals,r.solution);});
console.log('Tangram geometry, 15 generated pipe networks, 15 unique Futoshiki, 5 unique Kakuro and 3 unique Hashi boards verified.');
