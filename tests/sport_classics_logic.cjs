const assert=require('node:assert/strict');
const {Bowling,bowlingScore,Darts,dartScore,Penalty,Pool,Race,Slalom}=require('../static/js/sport-classics.js');
assert.equal(bowlingScore([...Array(9).fill([10]),[10,10,10]]),300);
assert.equal(bowlingScore([...Array(9).fill([5,5]),[5,5,5]]),150);
assert.equal(bowlingScore([[10],[3,4]]),24);
const b=new Bowling();assert(b.launch());assert(!b.launch());for(let i=0;i<350;i++)b.step(.01);
assert(b.frames[0][0]>0);const first=b.frames[0][0];if(first<10){b.launch();for(let i=0;i<350;i++)b.step(.01);assert(b.frames[0][1]<=10-first);}
const perfect=new Bowling();
for(let i=0;i<12;i++)perfect.recordRoll(10);
assert(perfect.done);assert.equal(perfect.score,300);assert.equal(perfect.frames.length,10);
assert.deepEqual(dartScore(200,100),{score:60,double:false});
assert.deepEqual(dartScore(200,25),{score:40,double:true});
assert.deepEqual(dartScore(200,200),{score:50,double:true});
assert.equal(dartScore(0,0).score,0);
const d=new Darts();d.remaining=40;d.turnStart=40;d.record({score:20,double:false});d.record({score:20,double:false});assert.equal(d.remaining,40);assert.equal(d.inTurn,0);
d.record({score:40,double:true});assert(d.done);
const pen=new Penalty('local');assert(pen.choose(0));assert.equal(pen.phase,'save');assert(pen.choose(0));assert.equal(pen.scores[1],0);pen.step(2);assert.equal(pen.shooter,0);
const solo=new Penalty('solo',()=>0);for(let n=0;n<10;n++){solo.choose(1);solo.step(2);}assert.equal(solo.scores[1],5);assert.equal(solo.scores[0],5);assert.equal(solo.winner,null);
solo.choose(1);solo.step(2);solo.choose(0);solo.step(2);assert.equal(solo.winner,1);
const pool=new Pool('local');assert(pool.launch());assert(!pool.launch());
pool.balls[1].x=22;pool.balls[1].y=22;pool.balls[1].vx=0;pool.balls[1].vy=0;pool.substep(.01);assert.equal(pool.sunk,1);assert.equal(pool.scores[1],1);
pool.cue.x=22;pool.cue.y=478;pool.cue.vx=0;pool.cue.vy=0;pool.substep(.01);assert.equal(pool.fouls,1);assert(pool.settled);assert(!pool.cue.dead);assert.equal(pool.player,0);
const race=new Race(()=>.5);race.traffic=[{x:200,y:409,hit:false}];race.step(.02);assert.equal(race.hits,1);assert(race.penalty>0);race.distance=5399;race.step(.05);assert(race.done);
const ski=new Slalom();ski.x=ski.gates[0].x;ski.targetX=ski.x;ski.distance=ski.gates[0].at-1;ski.step(.01);assert.equal(ski.passed,1);ski.x=30;ski.targetX=30;ski.distance=ski.gates[1].at-1;ski.step(.01);assert.equal(ski.missed,1);assert(ski.time>=2);
for(const gate of ski.gates.filter(g=>!g.checked)){ski.x=gate.x;ski.targetX=gate.x;ski.distance=gate.at-1;ski.step(.01);}
assert(ski.done);assert.equal(ski.passed,11);
console.log('Bowling, Darts, Penalty, Pool, Race and Slalom rules: OK');
