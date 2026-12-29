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

// Le palet bloqué doit repartir sans modifier le score ni les règles du service.
{
function place(h,x,y,vx=0,vy=0){h.delay=0;h.resetNotice=false;Object.assign(h.puck,{x,y,vx,vy});h.stallAnchor={x,y};h.stallTime=0;}
function advance(h,n){for(let i=0;i<n;i++)h.step(1/60);}
function untilReset(h,max=300){for(let i=0;i<max;i++){h.step(1/60);if(h.resetNotice)return i+1;}throw Error('no reset');}
let total=0;
for(const mode of ['solo','local'])for(const difficulty of ['easy','normal','hard'])for(const x of [12,388])for(const y of [12,488]){const h=new Hockey(mode,difficulty);h.scores=[5,4];place(h,x,y);const t=untilReset(h);assert(t>=110&&t<=140);assert.equal(h.puck.x,200);assert.equal(h.puck.y,250);assert.equal(h.puck.vy,y<250?-150:150);assert.deepEqual(h.scores,[5,4]);assert.equal(h.mode,mode);assert.equal(h.difficulty,difficulty);assert.equal(h.winner,null);assert(h.delay>0);advance(h,10);assert.equal(h.stallTime,0);total++;}
// Pad pinning in local mode, both top corners, respect boundary until neutral service.
for(const x of [12,388]){const h=new Hockey('local');h.scores=[2,3];h.pads[0].x=x===12?28:372;h.pads[0].y=30;h.target(0,h.pads[0].x,30);place(h,x,12);for(let i=0;i<300&&!h.resetNotice;i++){h.step(1/60);assert(h.puck.x>=12&&h.puck.x<=388);if(!(h.puck.x>150&&h.puck.x<250))assert(h.puck.y>=12&&h.puck.y<=488);}assert(h.resetNotice);assert.deepEqual(h.scores,[2,3]);total++;}
// Slow shot crossing the goal line: must score instead of being reset.
for(const side of [0,1]){const h=new Hockey('local');h.scores=[1,1];place(h,200,side===0?-8:508,0,side===0?-20:20);advance(h,60);assert.equal(h.scores[side===0?1:0],2);assert.equal(h.resetNotice,false);total++;}
// Genuine ongoing movement has not stalled; no reset at 1.8 s.
{const h=new Hockey('local');place(h,100,170,20,0);advance(h,108);assert(!h.resetNotice);assert(h.puck.x>120);total++;}
// Delays and winner cannot create spurious resets.
{const h=new Hockey('local');h.delay=4;advance(h,180);assert(!h.resetNotice);assert.equal(h.stallTime,0);h.winner=1;let p={...h.puck};advance(h,300);assert.deepEqual(h.puck,p);total++;}
// Multiple neutral services and centre tie alternation, no score mutation.
{const h=new Hockey('local');h.scores=[3,3];place(h,200,250);untilReset(h);assert.equal(h.puck.vy,-150);place(h,200,250);untilReset(h);assert.equal(h.puck.vy,150);assert.deepEqual(h.scores,[3,3]);total++;}
// Real winning goal before or after recovery.
for(const side of [0,1]){const h=new Hockey('local');place(h,12,12);untilReset(h);h.scores[side]=5;place(h,200,side===0?510:-10,0,side===0?250:-250);advance(h,30);assert.equal(h.winner,side);assert.equal(h.scores[side],6);total++;}
console.log('PASS',total,'cases');

}
