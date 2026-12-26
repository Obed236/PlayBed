const assert=require('node:assert/strict');
const G=require('../static/js/brain-games.js');
function rng(seed){return ()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);}
function shortest(initial){
 const queue=[initial],visited=new Set();let head=0;
 const key=s=>s.player+'|'+s.boxes.slice().sort((a,b)=>a-b).join(',');
 visited.add(key(initial));
 while(head<queue.length){
  const s=queue[head++];if(G.sokoWin(s))return s.moves;
  for(const d of ['left','right','up','down']){
   const next=G.sokoMove(s,d);if(!next)continue;
   const k=key(next);if(!visited.has(k)){visited.add(k);queue.push(next);}
  }
 }
 return null;
}
assert.deepEqual(G.MAPS.map((_,i)=>shortest(G.sokoLevel(i))),[3,6,11,22,26]);
assert.deepEqual(G.runs('11001011'),[2,1,2]);assert.deepEqual(G.runs('000'),[0]);
function candidates(n,clue){
 return Array.from({length:1<<n},(_,bits)=>Array.from({length:n},(_,i)=>(bits>>i)&1)).filter(a=>G.sameClues(G.runs(a),clue));
}
function solutionCount(game){
 const rows=game.rowClues.map(c=>candidates(game.w,c)),cols=game.colClues.map(c=>candidates(game.h,c));
 function search(y,options){
  if(y===game.h)return 1;
  let count=0;
  for(const row of rows[y]){
   const next=options.map((col,x)=>col.filter(c=>c[y]===row[x]));
   if(next.every(c=>c.length)){count+=search(y+1,next);if(count>1)return count;}
  }
  return count;
 }
 return search(0,cols);
}
for(let i=0;i<G.DIAGRAMS.length;i++){
 const game=G.nonogram(i);assert.equal(solutionCount(game),1);
 assert.equal(G.nonoWin(game,game.answer),true);
 assert.equal(G.nonoWin(game,game.answer.map((n,j)=>j===0?1-n:n)),false);
}
for(let i=0;i<G.DIAGRAMS.length;i++){
 const game=G.nonogram(i);
 if(game.w!==10){assert.equal(G.nonoSector(game,0),null);continue;}
 const covered=new Set();
 for(const start of [0,5,50,55]){
  const sector=G.nonoSector(game,start);
  assert.equal(sector.indices.length,25);
  for(const index of sector.indices){
   assert.equal(G.nonoSector(game,index).id,sector.id);
   assert.ok(!covered.has(index));covered.add(index);
   assert.equal(Math.floor(index/10/5)*5,sector.y);
   assert.equal(Math.floor(index%10/5)*5,sector.x);
  }
 }
 assert.equal(covered.size,100);
 for(const invalid of [-1,100,NaN,1.5])assert.equal(G.nonoSector(game,invalid),null);
}
const base=G.layout();assert.equal(base.length,62);
assert.equal(G.freeTile(base.find(t=>t.x===3&&t.y===2&&t.z===0),base),false);
assert.equal(G.freeTile(base.find(t=>t.x===0&&t.y===0&&t.z===0),base),true);
assert.equal(G.freeTile(base.find(t=>t.x===1&&t.y===0&&t.z===0),base),false);
function replayBuild(tiles,random){
 let remaining=tiles.slice(),pairs=[];
 while(remaining.length){
  const free=remaining.filter(t=>G.freeTile(t,remaining));
  for(let i=free.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[free[i],free[j]]=[free[j],free[i]];}
  if(free.length<2)return null;const [a,b]=free;pairs.push([a.id,b.id]);
  remaining=remaining.filter(t=>t.id!==a.id&&t.id!==b.id);
 }
 return pairs;
}
for(let seed=1;seed<=15;seed++){
 const tiles=G.buildMatching(base,rng(seed));assert.ok(tiles);
 const pair=G.findPair(tiles);assert.ok(pair);
 assert.equal(G.mahPair(tiles,pair[0],pair[0]),null);
 assert.equal(G.mahPair(tiles,pair[0],pair[1]).length,60);
 // Replay the generator on identical randomness and verify each guaranteed move.
 const gen=rng(seed);let path=null;for(let i=0;i<24&&!path;i++)path=replayBuild(base,gen);
 assert.ok(path);
 let state=tiles;for(const ids of path){state=G.mahPair(state,...ids);assert.ok(state);}
 assert.equal(state.length,0);
}
console.log('Five Sokoban shortest solutions, eight unique nonograms, and 15 complete layered Mahjong solutions verified.');
