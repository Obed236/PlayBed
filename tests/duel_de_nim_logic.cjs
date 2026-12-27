'use strict';
const assert=require('node:assert/strict');
const R=require('../studio/games/duel-de-nim/rules.js');
// Independent game-tree oracle: no XOR, no implementation move generator.
const outcomes=new Map();let arcs=0,positions=0,optimal=0,forced=0,transitions=0;
function oracle(heaps){const key=heaps.join(',');if(outcomes.has(key))return outcomes.get(key);let won=false;for(let i=0;i<heaps.length;i++)for(let n=1;n<=heaps[i];n++){const after=heaps.slice();after[i]-=n;arcs++;if(!oracle(after))won=true;}outcomes.set(key,won);return won;}
function reachable(limit,fn,at=0,current=[]){if(at===limit.length){fn(current.slice());return;}for(let n=0;n<=limit[at];n++){current.push(n);reachable(limit,fn,at+1,current);current.pop();}}
assert.equal(R.CONFIGS.length,5);
const unique=new Set();
for(const [index,c] of R.CONFIGS.entries()){
  assert.ok(c.heaps.length>=3&&c.heaps.length<=4&&c.heaps.every(n=>n>0&&n<=8));assert.ok(!unique.has(c.heaps.join(',')));unique.add(c.heaps.join(','));
  const solo=R.start(index,'solo');assert.equal(solo.starter,oracle(c.heaps)?0:1);assert.equal(solo.turn,solo.starter);
  for(const starter of [0,1])assert.equal(R.start(index,'local',starter).turn,starter);
  reachable(c.heaps,heaps=>{
    const total=heaps.reduce((a,b)=>a+b,0);if(!total)return;positions++;
    for(const turn of [0,1]){
      const state={...R.start(index,'local',turn),heaps,turn},before=JSON.stringify(state);
      const legal=R.legalMoves(state);assert.equal(legal.length,total);
      const keys=new Set();for(const m of legal){assert.ok(m.heap>=0&&m.heap<heaps.length&&m.take>0&&m.take<=heaps[m.heap]);keys.add(`${m.heap}/${m.take}`);const next=R.play(state,m.heap,m.take);assert.ok(next);transitions++;
        assert.equal(next.heaps[m.heap],heaps[m.heap]-m.take);assert.deepEqual(next.heaps.filter((_,i)=>i!==m.heap),heaps.filter((_,i)=>i!==m.heap));assert.equal(next.moves,state.moves+1);assert.deepEqual(next.last,{player:turn,heap:m.heap,take:m.take});
        if(total===m.take){assert.equal(next.status,'won');assert.equal(next.winner,turn);assert.equal(next.turn,turn);assert.equal(R.choose(next),null);assert.equal(R.play(next,m.heap,1),null);}else{assert.equal(next.status,'playing');assert.equal(next.turn,1-turn);assert.equal(next.winner,null);}
      }
      assert.equal(keys.size,total);const move=R.choose(state);assert.ok(keys.has(`${move.heap}/${move.take}`));const after=R.play(state,move.heap,move.take);
      if(oracle(heaps)){assert.equal(oracle(after.heaps),false);optimal++;}else{assert.equal(oracle(after.heaps),true);forced++;}
      for(const [h,n] of [[-1,1],[heaps.length,1],[0,0],[0,-1],[0,heaps[0]+1],[0.2,1],[0,1.1],[0,NaN],[0,Infinity],[0,'1']])assert.equal(R.play(state,h,n),null);
      assert.equal(JSON.stringify(state),before);
    }
  });
  // Play a full optimal human/robot match: the designated human can win
  // against the same strong opponent on every offered solo table.
  let s=solo;let turns=0;while(s.status==='playing'){const m=R.choose(s);s=R.play(s,m.heap,m.take);assert.ok(++turns<=c.heaps.reduce((a,b)=>a+b,0));}assert.equal(s.winner,0);
  // Local first player changes; game result follows normal-play (last wins).
  for(const starter of [0,1]){let s=R.start(index,'local',starter);while(s.status==='playing'){const m=R.choose(s);s=R.play(s,m.heap,m.take);}assert.equal(s.winner,oracle(c.heaps)?starter:1-starter);}
}
assert.throws(()=>R.start(-1),RangeError);assert.throws(()=>R.start(0,'online'),RangeError);assert.throws(()=>R.start(0,'local',3),RangeError);
console.log(JSON.stringify({configurations:R.CONFIGS.length,oracleStates:outcomes.size,oracleArcs:arcs,positions,transitions,optimal,forced}));
