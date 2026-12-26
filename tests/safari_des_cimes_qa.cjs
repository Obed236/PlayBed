"use strict";
const A=require("../studio/games/safari-des-cimes/rules.js"),assert=require("node:assert/strict");
// Independent arithmetic oracle. Inclusive outer boundary and strict inner.
// Test all critical integer center offsets around every target, and all 6 album states.
let cases=0,isolated=0,crowded=0,off=0;
for(const mode of ["balade","expedition"])for(let time=0;time<500;time++){
 const scale=mode==="expedition"?1.35:1,t=time*scale;
 const birds=[1,2,3].map(n=>({n,x:Math.round(420+310*Math.sin(t*.022*n+n*2)),y:Math.round(180+101*Math.cos(t*.037+n*2.7))}));
 assert.deepEqual(A.oiseaux(time,mode),birds);
 for(let i=0;i<6;i++){
  const target=birds[A.album[i]-1];
  for(const dx of [-81,-80,-46,-45,0,45,46,80,81])for(const dy of [-57,-56,-36,-35,0,35,36,56,57]){
   const s=A.cadrer({...A.debut(mode),temps:time,prises:i},target.x+dx,target.y+dy);
   const inner=Math.abs(target.x-s.x)<=45&&Math.abs(target.y-s.y)<=35;
   const intruders=birds.filter(p=>p.n!==target.n&&Math.abs(p.x-s.x)<=80&&Math.abs(p.y-s.y)<=56);
   const overlap=intruders.length>0;
   assert.deepEqual(A.diagnostic(s).intrus,intruders);
   const next=A.photo(s);
   assert.equal(next.prises,i+Number(inner&&!overlap));assert.equal(next.reste,8);
   assert.equal(next.temps,time+(mode==="expedition"&&!next.fin?10:0));
   assert.strictEqual(A.cadrer(s,NaN,1),s);
   cases++;if(inner&&!overlap)isolated++;else if(inner)crowded++;else off++;
  }
 }
}
// Enumerate all success/fail histories to verify early loss and partial win logic.
let terminal=0,full=0,partial=0,loss=0;
for(const mode of ["balade","expedition"])for(let mask=0;mask<512;mask++){
 let s=A.debut(mode);
 for(let shot=0;shot<9&&!s.fin;shot++){
  const success=!!(mask&(1<<shot));
  let chosen=null;
  for(let t=s.temps;t<s.temps+300;t++){
   const st={...s,temps:t},p=A.oiseaux(t,mode)[A.album[s.prises]-1];
   const q=A.cadrer(st,success?p.x:80,success?p.y:304);
   const d=A.diagnostic(q);
   if(Boolean(d.centre&&d.seul)===success){chosen=q;break;}
  }
  assert.ok(chosen);
  const old=chosen.prises;s=A.photo(chosen);assert.equal(s.prises,old+Number(success));
  assert.equal(s.reste,8-shot);
  const expected=s.prises===6?"Album complet !":s.prises+s.reste<4?"Défi perdu.":s.reste===0?"Défi réussi !":"";
  assert.equal(s.fin,expected);
 }
 assert.ok(s.fin);terminal++;
 if(s.fin==="Album complet !")full++;
 else if(s.fin==="Défi réussi !"){assert.ok(s.prises===4||s.prises===5);partial++;}
 else {assert.ok(s.prises+s.reste<4);loss++;}
 assert.strictEqual(A.photo(s),s);assert.strictEqual(A.cadrer(s,100,100),s);
}
console.log({cases,isolated,crowded,off,terminal,full,partial,loss});
