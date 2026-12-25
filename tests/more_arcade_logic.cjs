const assert=require('node:assert/strict');
const {Pong,Blocks}=require('../static/js/more-arcade.js');
const pong=new Pong('local','normal',()=>.5);
pong.move(0,-100);assert.equal(pong.paddles[0],42);
pong.move(1,600);assert.equal(pong.paddles[1],358);
pong.move(1,200);pong.delay=0;pong.ball={x:200,y:451,vx:0,vy:260,r:7};
pong.step(.04);
assert(pong.ball.vy<0);assert.equal(pong.rally,1);
pong.ball={x:5,y:-10,vx:0,vy:-260,r:7};pong.step(.01);
assert.equal(pong.scores[1],1);assert(pong.delay>0);
pong.scores[0]=6;pong.delay=0;pong.ball={x:200,y:510,vx:0,vy:260,r:7};pong.step(.02);
assert.equal(pong.winner,0);assert.equal(pong.scores[0],7);
const easy=new Pong('solo','easy'), hard=new Pong('solo','hard');
for(const p of [easy,hard]){p.ball.x=350;p.ball.vy=-250;p.step(.1);}
assert(hard.paddles[0]>easy.paddles[0]);

const blocks=new Blocks(()=>.42);
const seen=[blocks.piece.type];for(let i=0;i<6;i++){blocks.spawn();seen.push(blocks.piece.type);}
assert.equal(new Set(seen).size,7,'seven piece bag');
blocks.piece={type:0,cells:[[0,0],[1,0],[2,0],[3,0]],x:0,y:0};
assert.equal(blocks.move(-1),false);
assert(blocks.rotate());assert.equal(blocks.piece.cells[3][0],0);
blocks.board[19].fill(1);blocks.board[19][4]=0;blocks.board[19][5]=0;
blocks.piece={type:1,cells:[[0,0],[1,0],[0,1],[1,1]],x:4,y:0};
assert.equal(blocks.ghostY(),18);
blocks.drop();assert.equal(blocks.lines,1);assert(blocks.score>=100);
assert(blocks.board[0].every(v=>v===0));
blocks.lines=9;blocks.board[19].fill(1);blocks.board[19][4]=0;blocks.board[19][5]=0;
blocks.piece={type:1,cells:[[0,0],[1,0],[0,1],[1,1]],x:4,y:0};blocks.board[18].fill(0);
blocks.drop();assert.equal(blocks.level,2);assert(blocks.delay<850);
blocks.board[0].fill(1);blocks.spawn();assert.equal(blocks.done,true);
console.log('Pong and Blocs rules: OK');
