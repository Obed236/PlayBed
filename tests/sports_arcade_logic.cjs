const assert=require('node:assert/strict');
const {Basket,Hockey,Runner,Golf,holes}=require('../static/js/sports-arcade.js');
const basket=new Basket();
const t=1.3, vx=(basket.hoop.x-basket.ball.x)/t,vy=(basket.hoop.y-basket.ball.y-350*t*t)/t;
basket.aim(Math.atan2(vy,vx)*180/Math.PI,Math.hypot(vx,vy)/9);
assert(basket.launch());assert(!basket.launch());
for(let i=0;i<500&&basket.flying;i++)basket.step(.01);
assert.equal(basket.score,1);assert.equal(basket.shots,1);
for(let shot=1;shot<10;shot++){basket.aim(-90,10);basket.launch();for(let i=0;i<500&&basket.flying;i++)basket.step(.01);}
assert.equal(basket.shots,10);assert.equal(basket.done,true);assert(!basket.launch());
const hockey=new Hockey('local');
hockey.target(0,20,480);hockey.target(1,370,20);hockey.step(.5);
assert.equal(hockey.pads[0].y,222);assert.equal(hockey.pads[1].y,278);
hockey.delay=0;hockey.puck={x:200,y:-15,vx:0,vy:-200,r:12};hockey.step(.01);
assert.equal(hockey.scores[1],1);assert(hockey.delay>0);
hockey.scores[0]=5;hockey.delay=0;hockey.puck={x:200,y:515,vx:0,vy:200,r:12};hockey.step(.01);
assert.equal(hockey.winner,0);
const bounce=new Hockey('local');bounce.delay=0;bounce.puck={x:200,y:380,vx:0,vy:150,r:12};bounce.step(.03);assert(bounce.puck.vy<0);
const easy=new Hockey('solo','easy'), hard=new Hockey('solo','hard');
for(const p of [easy,hard]){p.puck.x=350;p.puck.y=100;p.step(.2);}
assert(hard.pads[0].x>easy.pads[0].x);
const runner=new Runner(()=>0.4);assert(runner.jump());runner.step(.2);assert(runner.y<runner.ground);assert(!runner.jump());runner.step(.7);assert.equal(runner.y,runner.ground);
const hurdle=new Runner(()=>0.4);hurdle.obstacles=[{x:160,y:220,w:25,h:44,passed:false}];hurdle.spawnRemaining=9999;hurdle.jump();hurdle.step(.6);assert(!hurdle.done);assert.equal(hurdle.passed,1);
const crash=new Runner(()=>0.4);crash.obstacles=[{x:90,y:220,w:25,h:44,passed:false}];crash.step(.15);assert(crash.done);
const golf=new Golf();assert(golf.launch());assert(!golf.launch());
for(let i=0;i<1000&&!golf.settled;i++)golf.step(.01);assert(golf.settled);assert.equal(golf.total,1);
const wall=new Golf();wall.ball={x:135,y:190,vx:200,vy:0,r:8};wall.settled=false;wall.step(.04);assert(wall.ball.vx<0);
const hole=new Golf();
for(let n=0;n<holes.length;n++){
  hole.ball={x:hole.cup.x,y:hole.cup.y+9,vx:0,vy:-60,r:8};hole.settled=false;
  hole.step(.02);assert(hole.holed);hole.step(1);
}
assert(hole.done);assert.equal(hole.index,5);
console.log('Basket, Hockey, Runner and Mini-golf rules: OK');
