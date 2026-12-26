"use strict";
const A=require("../studio/games/syllabes-en-file/rules.js"),assert=require("node:assert/strict");
// Curated French forms and spoken syllable boundaries, independent of engine.
const expected=[["sor","bet"],["tam","bour"],["a","bri","cot"],["co","li","bri"],["é","lé","phant"],["ba","na","nier"],["sous-","ma","rin"],["ca","mé","lé","on"]];
let permutations=0,states=0,transitions=0,wins=0,losses=0,undo=0;
A.rounds.forEach((round,index)=>{
 assert.deepEqual(round.syllables,expected[index]);
 const tiles=A.tilesOf(round),texts=tiles.map(t=>t.text);
 assert.equal(new Set(texts).size,texts.length);
 let unique=0;
 function arrange(seq){
  if(seq.length===expected[index].length){permutations++;if(seq.map(i=>texts[i]).join("")===expected[index].join(""))unique++;return;}
  for(let i=0;i<texts.length;i++)if(!seq.includes(i))arrange([...seq,i]);
 }
 arrange([]);assert.equal(unique,1);
 for(const mode of ["defi","entrainement"]){
  const visit=(s,seq,errors)=>{
   states++;
   assert.deepEqual(s.placed,seq);assert.equal(s.errors,errors);
   const term=errors===3?"lost":seq.length===expected[index].length?"won":"playing";
   assert.equal(s.status,term);
   const remaining=term==="playing"?expected[index][seq.length]:null;
   assert.equal(A.hint(s),mode==="defi"&&s.hints?null:remaining);
   for(let i=-1;i<=texts.length;i++){
    const outcome=A.pick(s,i);
    if(term!=="playing"||i<0||i===texts.length||seq.includes(i)){assert.strictEqual(outcome.state,s);assert.equal(outcome.reason,"refused");continue;}
    const valid=texts[i]===remaining;
    const exSeq=valid?[...seq,i]:seq, exErrors=errors+Number(!valid);
    assert.deepEqual(outcome.state.placed,exSeq);assert.equal(outcome.state.errors,exErrors);
    const can=mode==="entrainement"||valid&&outcome.state.status==="playing";
    assert.equal(A.canUndo(outcome.state),can);
    if(can){assert.deepEqual(A.undo(outcome.state),s);undo++;}
    else assert.strictEqual(A.undo(outcome.state),outcome.state);
    transitions++;visit(outcome.state,exSeq,exErrors);
   }
   if(term==="won")wins++;if(term==="lost")losses++;
  };
  const initial=A.start(index,mode);visit(initial,[],0);
  const reveal=A.reveal(initial);assert.equal(reveal.text,expected[index][0]);
  assert.equal(reveal.state.hints,mode==="defi"?1:0);
  assert.equal(A.reveal(reveal.state).text,mode==="defi"?null:expected[index][0]);
  const first=texts.indexOf(expected[index][0]),placed=A.pick(reveal.state,first).state;
  assert.equal(A.undo(placed).hints,reveal.state.hints); // no hint reimbursement
 }
 console.log(index+1,expected[index].join(""));
});
assert.throws(()=>A.start(0,"other"),RangeError);
console.log({permutations,states,transitions,wins,losses,undo});
