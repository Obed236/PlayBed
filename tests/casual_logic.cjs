const assert=require('node:assert/strict');
const {ticWinner,ticBot,codeFeedback,adjacent,solvedTaquin,scrambleTaquin,matchSet,swap,matchMove,matchBoard,collapse,yamsScore,yamsTotal}=require('../static/js/casual-games.js');
assert.equal(ticWinner(['X','X','X','','O','','','','']).winner,'X');assert.equal(ticBot(['X','X','','O','','','','',''],'O'),2);assert.equal(ticBot(['O','O','','X','X','','','',''],'O'),2);
assert.deepEqual(codeFeedback([1,1,2,3],[1,2,1,1]),{exact:1,near:2});assert.deepEqual(codeFeedback([0,0,1,1],[2,2,2,2]),{exact:0,near:0});
for(const w of [3,4,5]){const b=scrambleTaquin(w);assert.equal(b.length,w*w);assert.equal(new Set(b).size,w*w);assert(!solvedTaquin(b));assert(adjacent(0,1,w));assert(!adjacent(w-1,w,w));}
for(let tries=0;tries<20;tries++){const b=matchBoard();assert.equal(b.length,64);assert.equal(matchSet(b).size,0);const [i,j]=matchMove(b);assert(adjacent(i,j,8));const n=swap(b,i,j),set=matchSet(n);assert(set.size>=3);assert.equal(collapse(n,set).length,64);}
assert.equal(yamsScore([2,2,2,2,2],11),50);assert.equal(yamsScore([2,2,3,3,3],8),25);assert.equal(yamsScore([1,2,3,4,6],9),30);assert.equal(yamsScore([1,2,3,4,5],10),40);assert.equal(yamsScore([6,6,6,6,6],12),30);assert.equal(yamsTotal([3,6,9,12,15,18,...Array(7).fill(null)]).total,98);
console.log('Casual rules: OK');
