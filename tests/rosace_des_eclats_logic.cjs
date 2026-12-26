'use strict';
const assert=require('node:assert/strict'),R=require('../studio/games/rosace-des-eclats/rules.js');
// Independent oracle: rotate the explicit array of four shapes by physically
// moving the last item to the front, then match the visible tokens.
const names=['circle','triangle','square','diamond'];
function slots(orientation){let a=names.slice();for(let i=0;i<orientation;i++)a.unshift(a.pop());return a;}
function turn(a,choice){const b=a.slice();if(choice===1)b.unshift(b.pop());if(choice===-1)b.push(b.shift());return b;}
const match=(a,tokens)=>tokens.every(t=>a[t.dir]===t.symbol);
const unique=wave=>Array.from({length:4},(_,i)=>i).filter(i=>match(slots(i),wave.tokens));
let layouts=0,waves=0,transitions=0,states=0,wins=0,losses=0;
// Every possible incoming single and pair under every orientation. Exactly one
// rotation solves each layout, and a quarter-turn from the previous correct
// orientation is always available to the generator's witness.
for(let o=0;o<4;o++){
  const a=slots(o);
  for(let d=0;d<4;d++)for(let second=d;second<4;second++){
    const tokens=[d,...(second===d?[]:[second])].map(dir=>({dir,symbol:a[dir]}));
    assert.deepEqual(unique({tokens}),[o]);layouts++;
    for(let i=0;i<4;i++)assert.equal(R.symbolAt(i,o),a[i]);
  }
}
function oracle(s,choice){const wave=s.waves[s.index],a=turn(slots(s.orientation),choice),hit=match(a,wave.tokens),target=unique(wave)[0];assert.ok(Number.isInteger(target));const gain=hit?(wave.tokens.length===2?3:1):0,lives=s.lives-(hit?0:1),index=s.index+1;return {index,orientation:target,score:s.score+gain,lives,successes:s.successes+(hit?1:0),status:lives===0?'lost':index===s.waves.length?'won':'playing',last:{index,hit,gain,chosen:Array.from({length:4},(_,i)=>i).find(i=>slots(i).every((v,j)=>v===a[j])),expected:target,tokens:wave.tokens}};}
function advance(s,choice){const snapshot=JSON.stringify(s),expected=oracle(s,choice),out=R.resolve(s,choice),n=out.state;transitions++;assert.equal(JSON.stringify(s),snapshot);for(const k of Object.keys(expected))assert.deepEqual(n[k],expected[k]);assert.equal(n.waves,s.waves);return n;}
function perfect(s){while(s.status==='playing'){const choices=[-1,0,1].filter(a=>match(turn(slots(s.orientation),a),s.waves[s.index].tokens));assert.equal(choices.length,1);s=advance(s,choices[0]);}return s;}
const seeds=[0,1,2,3,2147483648,4294967295,...Array.from({length:90},(_,i)=>(Math.imul(i+11,2654435761)>>>0))];
for(let level=0;level<3;level++)for(const seed of seeds){
  const s=R.start(level,'timed',seed),sc=R.SCENARIOS[level];assert.deepEqual(s.waves,R.generate(level,seed));assert.ok(Object.isFrozen(s.waves));assert.equal(s.waves.length,[12,16,20][level]);assert.equal(sc.tempo,[1400,1100,900][level]);
  assert.equal(s.waves.filter(w=>w.tokens.length===2).length,[3,8,12][level]);assert.equal(s.waves.filter(w=>w.tokens.length===1).length,sc.length-sc.doubles);
  let previous=slots(0),used=new Set();for(const w of s.waves){assert.ok(Object.isFrozen(w)&&Object.isFrozen(w.tokens));assert.equal(new Set(w.tokens.map(t=>t.dir)).size,w.tokens.length);const target=unique(w);assert.deepEqual(target,[w.target]);const actions=[-1,0,1].filter(a=>match(turn(previous,a),w.tokens));assert.equal(actions.length,1,'quarter-turn witness reachable');used.add(actions[0]);previous=slots(target[0]);waves++;}assert.equal(used.size,3);
  // Exhaustively enumerate each reachable state (merged only when index, life,
  // score and successes are equal). Every branch tests all three rotations;
  // misses cannot make the suffix unsolvable because alignment is restored.
  const stack=[s],seen=new Set();while(stack.length){const a=stack.pop(),key=[a.index,a.lives,a.score,a.successes,a.status].join(':');if(seen.has(key))continue;seen.add(key);states++;if(a.status!=='playing'){assert.strictEqual(R.resolve(a,0).state,a);if(a.status==='won')wins++;else losses++;continue;}for(const choice of [-1,0,1])stack.push(advance(a,choice));}
  const final=perfect(s);assert.equal(final.status,'won');assert.equal(final.lives,3);assert.equal(final.score,[18,32,44][level]);assert.equal(final.score,R.maxScore(level));assert.equal(final.successes,sc.length);
  const training=perfect(R.start(level,'step',seed));assert.equal(training.score,final.score);assert.equal(training.status,final.status);assert.equal(training.mode,'step');
}
for(const bad of [null,undefined,'1',2,-2,NaN,{},Infinity]){const s=R.start();assert.strictEqual(R.resolve(s,bad).state,s);}
assert.throws(()=>R.start(-1),RangeError);assert.throws(()=>R.start(1,'unknown'),RangeError);assert.throws(()=>R.start(1,'timed',-1),RangeError);assert.throws(()=>R.start(1,'timed',4294967296),RangeError);
console.log(JSON.stringify({seeds:seeds.length,layouts,waves,states,transitions,wins,losses,levels:3}));
