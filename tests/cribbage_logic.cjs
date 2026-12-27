"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/cribbage/rules.js");
// Independent oracle: count rank multiplicities; enumerate sum coefficients
// of the product of (1+x^value) by dynamic programming (not masks).
const r=c=>1+c%13, v=c=>Math.min(r(c),10), suit=c=>Math.floor(c/13);
function oracle(hand,cut,crib=false){
  const cards=[...hand,cut],counts=Array(14).fill(0),dp=Array(16).fill(0);dp[0]=1;
  for(const card of cards){counts[r(card)]++;for(let n=15;n>=v(card);n--)dp[n]+=dp[n-v(card)];}
  let pairs=counts.reduce((sum,n)=>sum+n*(n-1),0),runs=0,best=2;
  for(let a=1;a<=13;a++)if(counts[a]&&(a===1||!counts[a-1])){
    let b=a,mult=1;while(b<14&&counts[b])mult*=counts[b++];
    const len=b-a;if(len>=3&&len>=best){if(len>best)runs=0;runs+=mult*len;best=len;}
  }
  const flush=new Set(hand.map(suit)).size===1?(suit(hand[0])===suit(cut)?5:crib?0:4):0;
  const nobs=Number(hand.some(c=>r(c)===11&&suit(c)===suit(cut)));
  return {fifteens:2*dp[15],pairs,runs,flush,nobs,total:2*dp[15]+pairs+runs+flush+nobs};
}
function pegOracle(seq){
  const total=seq.reduce((a,c)=>a+v(c),0);
  let repeats=0;for(let i=seq.length-1;i>=0&&r(seq[i])===r(seq.at(-1));i--)repeats++;
  let runs=0;
  for(let i=0;i<seq.length-2;i++){
    const a=seq.slice(i).map(r),unique=new Set(a);
    if(unique.size===a.length&&Math.max(...a)-Math.min(...a)===a.length-1){runs=a.length;break;}
  }
  return (total===15||total===31?2:0)+repeats*(repeats-1)+runs;
}
const card=(rank,suit)=>rank-1+13*suit;
assert.equal(R.scoreHand([card(5,0),card(5,1),card(5,2),card(11,3)],card(5,3)).total,29);
assert.equal(R.scoreHand([card(3,0),card(3,1),card(4,0),card(5,0)],card(6,1)).runs,8);
assert.equal(R.scoreHand([card(1,0),card(2,0),card(3,0),card(4,0)],card(9,1),true).flush,0);
assert.equal(R.scoreHand([card(1,0),card(2,0),card(3,0),card(4,0)],card(9,1)).flush,4);
assert.equal(R.pegScore([card(7,0),card(6,0),card(5,1)]).runs,3);
assert.equal(R.pegScore([card(4,0),card(4,1),card(4,2),card(4,3)]).pairs,12);
let x=23517;
function rnd(n){x=(Math.imul(x,1664525)+1013904223)>>>0;return x%n;}
function sample(n){const a=R.deck();for(let i=51;i>0;i--){const j=rnd(i+1);[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,n);}
for(let i=0;i<20000;i++){
  const cards=sample(5);
  for(const crib of [false,true])assert.deepEqual(R.scoreHand(cards.slice(0,4),cards[4],crib),oracle(cards.slice(0,4),cards[4],crib));
  const seq=[];let total=0;for(const c of sample(8)){if(total+v(c)>31)break;seq.push(c);total+=v(c);assert.equal(R.pegScore(seq).total,pegOracle(seq));}
}
function conserve(s){
  const cards=[...s.stock,...s.crib,...s.hands.flat(),...(s.cut===null?[]:[s.cut])];
  assert.equal(cards.length,52);assert.equal(new Set(cards).size,52);
  if(s.cut!==null){
    assert.equal(s.remaining.flat().length+s.played.length,8);
    assert.deepEqual(new Set([...s.remaining.flat(),...s.played.map(p=>p.card)]),new Set(s.hands.flat()));
  }
}
let games=0,rounds=0,pegs=0,wins=[0,0],go=0,exact31=0,heel=0,terminalPhases={};
for(let seed=1;seed<=75;seed++){
  const s=R.create(seed,seed%2);let guard=0;
  while(s.phase!=='finished'&&guard++<700){
    conserve(s);const prev=s.scores.slice(),phase=s.phase,player=s.actor;
    if(phase==='discard'){
      const hand=s.hands[player].slice(),pair=R.chooseDiscard(hand,player===s.dealer);
      assert.equal(pair.length,2);assert.notEqual(pair[0],pair[1]);assert(pair.every(c=>hand.includes(c)));
      assert.equal(R.discard(s,1-player,pair),false);
      assert.equal(R.discard(s,player,[pair[0],pair[0]]),false);
      assert.equal(R.discard(s,player,pair),true);
      if(s.cut!==null){assert.equal(s.scores[s.dealer]-prev[s.dealer],r(s.cut)===11?2:0);if(r(s.cut)===11)heel++;if(s.phase==='peg')assert.equal(s.actor,1-s.dealer);}
    }else if(phase==='peg'){
      const moves=s.remaining[player].filter(c=>s.count+v(c)<=31);
      assert(moves.length>0);assert.deepEqual(R.legalCards(s,player),moves);
      const c=R.choosePlay(s.remaining[player],s.sequence,s.count);assert(moves.includes(c));
      assert.equal(R.play(s,1-player,c),false);
      const seq=[...s.sequence,c],total=s.count+v(c),hands=s.remaining.map(h=>h.slice());
      hands[player]=hands[player].filter(k=>k!==c);
      let expected=pegOracle(seq);
      if(prev[player]+expected<121&&total!==31&&!hands.flat().some(k=>total+v(k)<=31)){expected++;go++;}
      if(total===31)exact31++;
      assert(R.play(s,player,c));assert.equal(s.scores[player]-prev[player],expected);assert.equal(s.scores[1-player],prev[1-player]);pegs++;
      if(s.phase==='peg'){
        if(total===31||!hands.flat().some(k=>total+v(k)<=31)){
          assert.equal(s.count,0);assert.equal(s.actor,hands[1-player].length?1-player:player);
        }else assert.equal(s.actor,hands[1-player].some(k=>total+v(k)<=31)?1-player:player);
      }
    }else if(phase==='count'){
      const recipient=s.countStep===0?1-s.dealer:s.dealer,isCrib=s.countStep===2;
      const expected=oracle(isCrib?s.crib:s.hands[recipient],s.cut,isCrib).total;
      assert(R.countNext(s));assert.equal(s.scores[recipient]-prev[recipient],expected);assert.equal(s.scores[1-recipient],prev[1-recipient]);
    }else if(phase==='round-end'){
      const d=s.dealer,n=s.round;assert(R.nextRound(s));assert.equal(s.dealer,1-d);assert.equal(s.round,n+1);assert.deepEqual(s.scores,prev);rounds++;
    }else assert.fail(phase);
    conserve(s);
    if(s.phase==='finished')terminalPhases[phase]=(terminalPhases[phase]||0)+1;
  }
  assert.equal(s.phase,'finished');assert(s.scores[s.winner]>=121);assert(s.scores[1-s.winner]<121);
  const old=JSON.stringify(s.scores);assert(!R.countNext(s));assert(!R.nextRound(s));assert(!R.discard(s,0,[1,2]));assert(!R.play(s,0,1));assert.equal(JSON.stringify(s.scores),old);
  wins[s.winner]++;games++;
}
assert(wins.every(n=>n>0));assert(go&&exact31&&heel);
console.log('Cribbage: 40000 scores oracle, 75 parties, '+rounds+' manches relancées, '+pegs+' cartes jouées, '+go+' fins de série sous 31, '+exact31+' exacts 31, '+heel+' Valets coupe, victoires '+wins.join('/')+', fins '+JSON.stringify(terminalPhases));
// The cut may win before pegging. Start from the exact legal score threshold
// of a hypothetical previous match; deal, discard and cut remain legal.
{
  let witness=false;
  for(let seed=1;seed<150&&!witness;seed++){
    const s=R.create(seed,0);
    s.scores[0]=119;
    for(let i=0;i<2;i++){const p=s.actor;assert(R.discard(s,p,s.hands[p].slice(0,2)));}
    if(r(s.cut)===11){
      assert.equal(s.phase,'finished');assert.equal(s.winner,0);assert.equal(s.scores[0],121);assert.equal(s.played.length,0);
      assert.equal(R.play(s,1,s.remaining[1][0]),false);assert.equal(R.countNext(s),false);conserve(s);witness=true;
    }
  }
  assert(witness);
}
// Fixed synthetic opponent using first legal choices. This is a regression
// of usefulness, not a measured skill rating against real people.
{
  const wins=[0,0];
  for(let seed=1;seed<=24;seed++){
    const bot=seed%2,dealer=(seed>>1)%2,s=R.create(seed,dealer);let guard=0;
    while(s.phase!=='finished'&&guard++<700){
      const p=s.actor;
      if(s.phase==='discard')assert(R.discard(s,p,p===bot?R.chooseDiscard(s.hands[p],p===s.dealer):s.hands[p].slice(0,2)));
      else if(s.phase==='peg')assert(R.play(s,p,p===bot?R.choosePlay(s.remaining[p],s.sequence,s.count):R.legalCards(s,p)[0]));
      else if(s.phase==='count')assert(R.countNext(s));
      else assert(R.nextRound(s));
    }
    assert.equal(s.phase,'finished');
    if(s.winner===bot)wins[Number(bot===dealer)]++;
  }
  assert(wins.every(n=>n>=8));
  console.log('Bot vs premier coup légal, synthétique: '+wins.join('/')+' sur 12/12 par position.');
}
