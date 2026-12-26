"use strict";
const assert=require("node:assert/strict");
const A=require("../studio/games/depeches-codees/rules.js");

// Independent exhaustive oracle using only ciphertext, displayed bank,
// and revealed mappings. No access to solution while searching.
function solutions(messages,bank,givens){
  const words=[...new Set(messages.flatMap(row=>row.split(" ")))];
  const choices=new Map(words.map(w=>[w,bank.filter(v=>v.length===w.length)]));
  let visits=0,rejected=0;const maps=[];
  function compatible(word,plain,fwd,rev){
    const f=new Map(fwd),r=new Map(rev);
    for(let i=0;i<word.length;i++){
      const c=word[i],p=plain[i];
      if((f.has(c)&&f.get(c)!==p)||(r.has(p)&&r.get(p)!==c))return null;
      f.set(c,p);r.set(p,c);
    }
    return [f,r];
  }
  function search(left,fwd,rev){
    visits++;
    if(!left.length){maps.push(Object.fromEntries(fwd));return;}
    // Most constrained word first, recomputing after each assignment.
    let index=0,possible=null;
    for(let i=0;i<left.length;i++){
      const word=left[i],fits=[];
      for(const plain of choices.get(word)){
        const pair=compatible(word,plain,fwd,rev);
        if(pair)fits.push(pair);else rejected++;
      }
      if(possible===null||fits.length<possible.length){index=i;possible=fits;}
      if(!fits.length)return;
    }
    const rest=left.filter((_,i)=>i!==index);
    for(const [f,r] of possible)search(rest,f,r);
  }
  const fwd=new Map(Object.entries(givens)),rev=new Map([...fwd].map(([c,p])=>[p,c]));
  assert.equal(fwd.size,rev.size);
  search(words,fwd,rev);
  return {maps,visits,rejected};
}
const expected=[
 ["LE SAC","LE SEL"],["LE CHAT DORT","LE CHAT SORT"],["UN RAT COURT","LE RAT SE CACHE"],
 ["LE TRAIN PART","LA PORTE GRINCE","LE TRAIN ROULE"],["UN CHAT NOIR DORT","UN CHIEN BRUN JOUE","LE CHAT SUIT LE CHIEN"],
 ["LE VENT SOUFFLE","LA MER MONTE","LE PHARE BRILLE"],["LA PLUIE TOMBE","LE CIEL RESTE GRIS","LE CHEMIN BRILLE"],
 ["LE FACTEUR SONNE","UN VOISIN OUVRE","LA LETTRE ARRIVE","LE GRAND JOURNAL GLISSE"]
];
function preserved(s,call){
  const before=JSON.stringify(s),result=call();
  assert.equal(JSON.stringify(s),before,"rules must not mutate previous state");
  return result;
}
function fill(s,level){
  for(const sym of level.symbols){
    if(A.locked(s,sym))continue;
    const result=preserved(s,()=>A.assign(s,sym,level.solution[sym]));
    assert.equal(result.reason,"assigned");s=result.state;
  }
  return s;
}
let totalVisits=0,totalRejected=0,transitionChecks=0;
assert.equal(A.levels.length,8);
A.levels.forEach((level,i)=>{
  const oracle=solutions(level.messages,level.bank,level.givens);
  assert.equal(oracle.maps.length,1,"puzzle "+i+" must have exactly one full mapping on used symbols");
  assert.deepEqual(oracle.maps[0],level.solution);
  assert.deepEqual(new Set(Object.keys(oracle.maps[0])),new Set(level.symbols));
  assert.equal(new Set(Object.values(oracle.maps[0])).size,level.symbols.length);
  assert.equal(new Set(level.bank).size,level.bank.length);
  assert(level.bank.length>new Set(expected[i].flatMap(row=>row.split(" "))).size);
  assert(level.messages.every(row=>/^[A-Z ]+$/.test(row)));
  assert(level.symbols.every(sym=>level.solution[sym]!==sym),"cipher has no identity letters");
  totalVisits+=oracle.visits;totalRejected+=oracle.rejected;
  let s=A.start(i);
  assert.equal(A.validate(s).state,s);assert.equal(A.undo(s).state,s);
  const editable=level.symbols.filter(sym=>!A.locked(s,sym));
  const first=editable[0],second=editable[1];
  for(const [sym,letter] of [[null,"A"],["?",level.letters[0]],[first,"?"],[first,"a"],[first,undefined]]){
    assert.equal(A.assign(s,sym,letter).state,s);
  }
  for(const sym of Object.keys(level.givens)){
    assert.equal(A.assign(s,sym,level.letters[0]).state,s);
    assert.equal(A.clear(s,sym).state,s);
    assert.equal(A.assign(s,first,level.givens[sym]).reason,"collision");
  }
  // The target of a hint depends only on which editable signs are empty,
  // not on correctness of any filled correspondence, even if the preferred
  // sign is filled and the hinted letter is occupied by a wrong choice.
  const right=A.assign(s,first,level.solution[first]).state;
  const wrong=A.assign(s,first,level.solution[second]).state;
  const hintedRight=A.hint(right,first),hintedWrong=A.hint(wrong,first);
  assert.equal(hintedRight.reason,"hint");assert.equal(hintedWrong.reason,"hint");
  assert.equal(hintedRight.symbol,second);assert.equal(hintedWrong.symbol,second);
  assert.equal(hintedRight.letter,hintedWrong.letter);
  assert.equal(hintedRight.other,null);assert.equal(hintedWrong.other,first);
  assert.equal(hintedRight.state.mapping[first],level.solution[first]);
  assert.equal(hintedWrong.state.mapping[first],undefined);
  // One last empty sign: a full set of correct choices and a different,
  // wrong but bijective partial map must reveal the same remaining sign.
  let almost=fill(A.start(i),level);
  const last=editable.at(-1),a=editable[0],b=editable[1];
  almost=A.clear(almost,last).state;
  let altered=A.clear(A.clear(almost,a).state,b).state;
  altered=A.assign(altered,a,level.solution[b]).state;
  altered=A.assign(altered,b,level.solution[a]).state;
  assert.equal(A.hint(almost,a).symbol,last);
  assert.equal(A.hint(altered,a).symbol,last);
  assert.equal(A.hint(almost,a).letter,A.hint(altered,a).letter);
  // Wrong correspondence that blocks the intended hint. The hint clears
  // precisely the conflicting symbol and locks the correct revealed one.
  s=A.assign(s,second,level.solution[first]).state;
  const collision=A.assign(s,first,level.solution[first]);
  assert.equal(collision.reason,"collision");assert.equal(collision.other,second);assert.equal(collision.state,s);
  let hinted=preserved(s,()=>A.hint(s,first));
  assert.equal(hinted.reason,"hint");assert.equal(hinted.symbol,first);assert.equal(hinted.other,second);
  assert.equal(hinted.state.mapping[first],level.solution[first]);assert.equal(hinted.state.mapping[second],undefined);
  assert.equal(A.locked(hinted.state,first),true);
  assert.equal(A.clear(hinted.state,first).state,hinted.state);
  assert.equal(A.assign(hinted.state,first,level.solution[second]).state,hinted.state);
  let restored=A.undo(hinted.state).state;
  assert.deepEqual(restored.mapping,s.mapping);assert.equal(restored.hintsUsed,1);
  assert.equal(A.locked(restored,first),false);assert.equal(A.hint(restored,first).state,restored);
  // Fill the correct mapping and verify the actual plaintext, then terminal.
  let correct=fill(A.start(i),level);
  assert.deepEqual(A.decoded(correct),expected[i]);
  assert.equal(A.progress(correct).filled,level.symbols.length);
  assert.equal(A.hint(correct,first).state,correct);
  const win=preserved(correct,()=>A.validate(correct)).state;
  assert.equal(win.status,"won");
  for(const action of [A.assign(win,first,level.solution[first]),A.clear(win,first),A.hint(win,first),A.undo(win),A.validate(win)])
    assert.equal(action.state,win);
  // Three distinct complete wrong maps by swapping two non-given letters.
  let trial=correct;
  const pairs=[[editable[0],editable[1]],[editable[0],editable[2]],[editable[1],editable[2]]];
  function putMap(s,a,b,swapped){
    s=A.clear(s,a).state;s=A.clear(s,b).state;
    s=A.assign(s,a,level.solution[swapped?b:a]).state;
    s=A.assign(s,b,level.solution[swapped?a:b]).state;
    return s;
  }
  pairs.forEach(([a,b],n)=>{
    trial=putMap(trial,a,b,true);
    assert.equal(A.hint(trial,a).state,trial); // no oracle before validation
    const bad=preserved(trial,()=>A.validate(trial));
    trial=bad.state;
    assert.equal(trial.mistakes,n+1);
    assert.equal(trial.status,n===2?"lost":"playing");
    if(n<2){
      const repeat=A.validate(trial);
      assert.equal(repeat.reason,"already-tried");assert.equal(repeat.state,trial);
      const undone=A.undo(trial).state;
      assert.equal(undone.mistakes,n+1);assert.deepEqual(undone.tried,trial.tried);
      trial=putMap(undone,a,b,false);
    }
  });
  assert.equal(trial.status,"lost");assert.equal(trial.tried.length,3);
  assert.equal(A.progress(trial).attempts,0);
  for(const action of [A.assign(trial,first,level.solution[first]),A.clear(trial,first),A.hint(trial,first),A.undo(trial),A.validate(trial)])
    assert.equal(action.state,trial);
  assert.deepEqual(A.start(i),A.start(i),"reset is deterministic");
  // Exercise every initial symbol/letter assignment and undo. Even a failed
  // selection must never create a duplicate plaintext letter or spend a try.
  s=A.start(i);
  for(const symbol of level.symbols)for(const letter of level.letters){
    const result=preserved(s,()=>A.assign(s,symbol,letter));
    const vals=Object.values(result.state.mapping);
    assert.equal(vals.length,new Set(vals).size);assert.equal(result.state.mistakes,0);
    if(result.reason==="assigned")assert.deepEqual(A.undo(result.state).state,s);
    else assert.equal(result.state,s);
    transitionChecks++;
  }
  console.log(level.name+": "+oracle.maps.length+" solution, "+level.symbols.length+" signes, "+Object.keys(level.givens).length+" donnés, "+oracle.visits+" nœuds, "+oracle.rejected+" rejets.");
});
assert.throws(()=>A.start(-1),RangeError);assert.throws(()=>A.start(8),RangeError);
console.log("Dépeches : huit solutions uniques, "+totalVisits+" nœuds, "+totalRejected+" rejets, "+transitionChecks+" transitions initiales, collisions, indices et fins contrôlés.");
