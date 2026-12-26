"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/ligne-de-brume/rules.js");
const fresh=r.ready();
assert.deepEqual(fresh,{caught:0,lost:0,line:72,tension:50,ticks:0,mode:1,phase:"ready",last:null});
assert.strictEqual(r.tick(fresh),fresh);
assert.strictEqual(r.action(fresh,0),fresh);
let s=r.start(fresh);
assert.strictEqual(r.start(s),s);
for(const bad of [-1,3,0.5,"1",NaN])assert.strictEqual(r.action(s,bad),s);
let paused=r.pause(s);
assert.strictEqual(r.tick(paused),paused);
assert.strictEqual(r.action(paused,0),paused);
assert.deepEqual(r.start(paused),s);
assert.strictEqual(r.pause(paused),paused);

// Independent calculation in metres, not quarter-metre units.
function checkTick(s){
  const before=JSON.stringify(s);
  const out=r.tick(s);
  const pull=r.patterns[s.caught][Math.floor(s.ticks/6)%r.patterns[s.caught].length];
  const tension=Math.round(s.tension+pull*(6+s.caught*2)+(s.mode===0?8:s.mode===1?(50-s.tension)*.16:-12));
  const meters=Math.min(45,Math.max(0,s.line/4+(s.mode===0?-1:s.mode===1?0:.5)+pull*.25));
  assert.equal(JSON.stringify(s),before);
  if(tension<10||tension>90){
    assert.equal(out.lost,s.lost+1);assert.equal(out.caught,s.caught);
    assert.deepEqual(out.last,{kind:tension<10?"slack":"break",tension,line:meters*4});
    if(out.lost===2){
      assert.equal(out.phase,"lost");assert.equal(out.tension,tension);assert.equal(out.line,meters*4);
    }else{
      assert.equal(out.phase,"ready");assert.equal(out.tension,50);assert.equal(out.line,(18+6*s.caught)*4);
    }
    return meters===0?"loss-before-catch":out.last.kind;
  }
  if(meters===0){
    assert.equal(out.caught,s.caught+1);assert.equal(out.lost,s.lost);
    assert.equal(out.last.kind,"catch");assert.equal(out.last.tension,tension);
    if(out.caught===3){assert.equal(out.phase,"won");assert.equal(out.line,0);}
    else{assert.equal(out.phase,"ready");assert.equal(out.line,(18+6*out.caught)*4);assert.equal(out.tension,50);}
    return "catch";
  }
  assert.equal(out.phase,"active");assert.equal(out.tension,tension);assert.equal(out.line,meters*4);
  assert.equal(out.ticks,s.ticks+1);assert.equal(out.mode,s.mode);
  return "active";
}
const counts={};
for(let caught=0;caught<3;caught++){
  for(let lost=0;lost<2;lost++){
    for(let ticks=0;ticks<r.patterns[caught].length*6;ticks++){
      for(let tension=10;tension<=90;tension++){
        for(const line of [1,4,5,72,179,180]){
          for(let mode=0;mode<3;mode++){
            const outcome=checkTick({caught,lost,ticks,tension,line,mode,phase:"active",last:null});
            counts[outcome]=(counts[outcome]||0)+1;
          }
        }
      }
    }
  }
}
assert.ok(counts["loss-before-catch"]>0&&counts.catch>0&&counts.slack>0&&counts.break>0);
console.log("Physics",Object.values(counts).reduce((a,b)=>a+b,0),"deterministic edge cases",counts);

function play(modeFor,s=r.ready()){
  let ticks=0;
  while(s.phase!=="won"&&s.phase!=="lost"){
    if(s.phase==="ready")s=r.start(s);
    s=r.tick(r.action(s,modeFor(s)));
    if(++ticks>1000)throw new Error("Unterminated scenario");
  }
  return {state:s,ticks};
}
const victory=play(s=>s.tension>=68?2:0);
assert.equal(victory.state.phase,"won");assert.equal(victory.state.caught,3);assert.equal(victory.state.lost,0);
for(const mode of [0,2]){
  const loss=play(()=>mode);
  assert.equal(loss.state.phase,"lost");assert.equal(loss.state.lost,2);assert.equal(loss.state.caught,0);
  assert.strictEqual(r.tick(loss.state),loss.state);
  assert.strictEqual(r.action(loss.state,1),loss.state);
  assert.deepEqual(r.start(loss.state),r.start(fresh));
}
assert.deepEqual(r.start(victory.state),r.start(fresh));
console.log("Full victory:",victory.ticks,"ticks, two separate defeat routes, restart, pause and terminal guards OK");
