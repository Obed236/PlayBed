'use strict';
const assert=require('node:assert/strict');
const B=require('../studio/games/grand-plongeon/rules.js');
// Independent discrete model: each posture contributes units of 20 degrees in
// addition to the baseline of five degrees per pulse. Count all 3^16 schedules,
// with the last two postures distinguished for the penalty.
const target=[180,360,540], counts=new Map();
let sums=new Map([[0,1]]);
for(let i=0;i<14;i++){
 const next=new Map();
 for(const [sum,n] of sums) for(let j=0;j<3;j++) next.set(sum+j,(next.get(sum+j)||0)+n);
 sums=next;
}
for(const [sum,n] of sums) for(let a=0;a<3;a++) for(let b=0;b<3;b++){
 const key=[80+20*(sum+a+b),20*(Number(a!==0)+Number(b!==0))].join(':');
 counts.set(key,(counts.get(key)||0)+n);
}
assert.equal([...counts.values()].reduce((a,b)=>a+b),3**16);
let transitions=0;
for(let round=1;round<=3;round++){
 let states=new Map([['0:0:0',{...B.debut(),manche:round}]]);
 for(let pulse=1;pulse<=16;pulse++){
  const next=new Map();
  for(const s of states.values()) for(let posture=0;posture<3;posture++){
   const snapshot=JSON.stringify(s),r=B.avancer(s,posture);
   assert.equal(JSON.stringify(s),snapshot);
   assert.equal(r.temps,pulse);assert.equal(r.pose,posture);
   assert.equal(r.angle,s.angle+5+20*posture);
   assert.equal(r.penalite,s.penalite+(pulse>14&&posture>0?20:0));
   if(pulse<16){assert.equal(r.note,null);assert.equal(B.suivant(r),r);}
   else{
    const expected=Math.max(0,100-2*Math.abs(r.angle-target[round-1])-r.penalite);
    assert.equal(r.note,expected);assert.equal(r.total[0],expected);
    assert(counts.has([r.angle,r.penalite].join(':')));
    assert.equal(B.avancer(r,posture),r);
   }
   next.set([r.angle,r.penalite,r.pose].join(':'),r);transitions++;
  }
  states=next;
 }
 const histogram=new Map();
 for(const [key,n] of counts){
  const [angle,penalty]=key.split(':').map(Number);
  const score=Math.max(0,100-2*Math.abs(angle-target[round-1])-penalty);
  histogram.set(score,(histogram.get(score)||0)+n);
 }
 assert(histogram.get(100)>0);
 const perfect=[...states.values()].filter(s=>s.note===100);
 assert(perfect.length>0);
 console.log('Saut',round, 'horaires possibles',3**16,'horaires parfaits',histogram.get(100));
}
function execute(s,score){
 // Perfect schedules have total posture-units (target−80)/20 and two final zeroes.
 // For an intermediate score, force one unit under-target (40 points penalty).
 const units=(target[s.manche-1]-80)/20-(score===60?1:0);
 let remain=units;
 for(let i=0;i<16;i++){
  const choice=score===0?0:Math.min(2,Math.max(0,remain));
  remain-=choice;s=B.avancer(s,choice);
 }
 assert.equal(s.note,score);return s;
}
for(const invalid of [-1,3,NaN,null,undefined,'1',{},Infinity]){
 const s=B.debut();assert.equal(B.avancer(s,invalid),s);assert.equal(B.suivant(s),s);
}
for(const duo of [false,true]){
 const rounds=duo?6:3;
 // All combinations of representative exact scores 0,60,100 across the match,
 // include tie, solo threshold 240? (100+100+60 = 260; test exact below).
 for(let code=0;code<3**rounds;code++){
  let s=B.debut(duo),n=code,totals=[0,0];
  for(let turn=0;turn<rounds;turn++){
   const score=[0,60,100][n%3];n=Math.floor(n/3);
   const p=duo?turn%2:0;
   assert.equal(s.joueur,p);assert.equal(s.manche,1+Math.floor(turn/(duo?2:1)));
   s=execute(s,score);totals[p]+=score;
   assert.deepEqual(s.total,totals);assert.equal(s.fin,turn===rounds-1);
   if(!s.fin) s=B.suivant(s);else assert.equal(B.suivant(s),s);
  }
  const [a,b]=totals;
  assert.equal(B.resultat(s),duo?(a===b?'Égalité !':a>b?'Victoire du joueur 1 !':'Victoire du joueur 2 !'):a>=240?'Défi réussi !':'Objectif manqué.');
 }
}
// Exact threshold: three 80-point jumps are attainable with one final nonzero
// posture and exact angle per jump.
let s=B.debut();
for(let round=1;round<=3;round++){
 let remain=(target[round-1]-80)/20-1;
 for(let i=0;i<16;i++){const choice=i===15?1:Math.min(2,Math.max(0,remain));remain-=choice;s=B.avancer(s,choice);}
 assert.equal(s.note,80);if(round<3)s=B.suivant(s);
}
assert.equal(s.total[0],240);assert.equal(B.resultat(s),'Défi réussi !');
console.log(transitions,'transitions,',3**3+3**6,'concours, seuil exact 240.');
