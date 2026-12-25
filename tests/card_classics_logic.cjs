const assert=require('node:assert/strict');
const t=require('../static/js/card-classics.js');
let f=t.freecell();assert.equal(f.cols.flat().length,52);assert.equal(new Set(f.cols.flat()).size,52);
f.cols=[[2,14],[1],[],[],[],[],[],[]];f.cells=[null,null,null,null];f.found=[[],[],[],[]];
assert.equal(t.freeMove(f,{type:'col',col:0,index:1},{type:'cell',col:0}),true);
assert.equal(t.freeMove(f,{type:'cell',col:0},{type:'found',col:1}),false);
f.cells[0]=13;assert.equal(t.freeMove(f,{type:'cell',col:0},{type:'found',col:1}),true);
const sp=t.spider(2);assert.equal(sp.cols.flat().length,54);assert.equal(sp.stock.length,50);assert.equal(t.spiderDeal(sp),true);assert.equal(sp.stock.length,40);
const run=Array.from({length:13},(_,i)=>({c:12-i,up:true}));sp.cols[0]=run.slice(1);sp.cols[1]=[run[0]];assert.equal(t.spiderMove(sp,{col:0,index:0},{col:1}),true);assert.equal(sp.completed,1);
const py=t.pyramid();assert.equal(py.rows.flat().length,28);assert.equal(py.stock.length,24);
py.rows[6][0]=12;assert(t.pyrRemove(py,{type:'row',row:6,col:0}));assert.equal(py.rows[6][0],null);
py.rows[6][1]=5;py.rows[6][2]=6;assert(t.pyrRemove(py,{type:'row',row:6,col:1},{type:'row',row:6,col:2}));
for(const kind of ['coeurs','whist','belote'])for(let i=0;i<30;i++){
 const s=t.trickGame(kind);let turns=0;
 while(!s.win&&turns++<100){if(s.trick.length===4)assert(t.finishTrick(s));else{const card=t.botCard(s);assert(t.legalTrick(s).includes(card));assert(t.trickPlay(s,card));}}
 assert(s.win);assert.equal(s.tricks,kind==='belote'?8:13);
 const sum=s.score.reduce((a,b)=>a+b,0);if(kind==='whist')assert.equal(sum,13);else if(kind==='coeurs')assert([26,78].includes(sum));else assert([162,182].includes(sum));
}
console.log('Six card-classic engines, legal moves and completed simulation games OK');
