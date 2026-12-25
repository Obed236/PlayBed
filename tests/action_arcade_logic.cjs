const assert = require('node:assert/strict');
const { Snake, Bricks } = require('../static/js/action-arcade.js');
const s = new Snake(34);
assert.deepEqual(s.food, new Snake(34).food, 'duel uses the same seed');
s.food = [10,10];
s.step();
assert.equal(s.score,10);
assert.equal(s.body.length,4);
s.turn('left');s.step();
assert.deepEqual(s.body[0],[11,10], 'cannot immediately reverse direction');
s.turn('up');s.step();
assert.deepEqual(s.body[0],[11,9]);
s.body=[[0,0],[1,0],[1,1]];s.turn('left');s.step();assert.equal(s.done,true);
const tail=new Snake(34);
tail.body=[[1,1],[1,2],[0,2],[0,1]];tail.dir=[0,-1];tail.next=[-1,0];tail.food=[19,19];
tail.step();assert.equal(tail.done,false,'may move onto vacating tail');
const bounded = new Snake(34);
for(let i=0;i<20;i++)bounded.step();assert.equal(bounded.done,true);

const b=new Bricks();assert.equal(b.bricks.length,32);assert.equal(b.lives,3);
b.move(-100);assert.equal(b.paddle,b.width/2);
b.move(600);assert.equal(b.paddle,400-b.width/2);
b.move(200);b.launch();
assert.equal(b.launched,true);
b.ball={x:34,y:162,vx:0,vy:-200,r:6};
b.step(.03);assert.equal(b.score,10);assert.equal(b.bricks.length,31);assert(b.ball.vy>0);
b.ball={x:200,y:453,vx:0,vy:200,r:6};b.step(.04);assert(b.ball.vy<0);
for(let n=0;n<3;n++) {
    b.launched=true;b.ball={x:5,y:507,vx:0,vy:200,r:6};b.step(.01);
    assert.equal(b.lives,2-n);
}
assert.equal(b.done,true);
const stage=new Bricks();stage.bricks=[{x:14,y:52,w:43,h:22,row:0,hp:1}];
stage.launched=true;stage.ball={x:34,y:81,vx:0,vy:-200,r:6};stage.step(.03);
assert.equal(stage.level,2);assert.equal(stage.score,60);assert.equal(stage.launched,false);assert.equal(stage.bricks.length,32);
console.log('Arcade rules: OK');
