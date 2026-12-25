const assert=require('node:assert/strict');
const t=require('../static/js/tabletop-games.js');
for(let i=0;i<20;i++){const s=t.create('dominos',4,'local');assert.equal(new Set([...s.deck,...s.hands.flat()].map(p=>p.join(','))).size,28);let n=0;while(s.winner===null&&n++<250)t.bot(s);assert.notEqual(s.winner,null);}
assert.equal(t.validMeld([0,1,2]),true);assert.equal(t.validMeld([1,14,27]),true);assert.equal(t.validMeld([0,2,3]),false);
assert.equal(t.allMeld([0,1,2,7,20,33,46]),true);
assert.equal(t.allMeld([0,1,2,7,20,33,40]),false);
assert.equal(t.power(2),0);assert.equal(t.power(1),12);
for(const kind of ['rami','president'])for(let i=0;i<30;i++){const s=t.create(kind,4,'solo');for(let j=0;j<1000&&s.winner===null;j++)t.bot(s);assert.notEqual(s.winner,null);}
console.log('Dominos, Rami, Président : règles et fin de partie OK');
