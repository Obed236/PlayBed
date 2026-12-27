"use strict";

// Test-only simulation, not a generic replay engine. Read the one authored
// fixture below, never a caller-provided file, URL, candidate or real log.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const PB = require("../sdk/engine.js");

assert.equal(process.argv.length, 2, "This test accepts no input path or option");
const fixture = JSON.parse(fs.readFileSync(
  path.join(__dirname, "../sdk/examples/replay/pas-fixes.json"), "utf8"));
const STEP = 0.1;
const TICKS = 12;

// A line of seven integer positions, not a catalogue game. Each tick moves
// by -1/0/+1, clamps to 0..6, and gains two points only on moving into 5.
// Both directions held cancel. The seed determines just the starting slot.
function simulate(trace, chunks) {
  assert.equal(trace.schema, "playbed.sdk.replay/1");
  assert.equal(trace.seed, 31);
  assert.equal(trace.events.length, 12);
  for (let i=0; i<trace.events.length; i++) {
    const event=trace.events[i];
    assert.equal(event.type,"key");
    assert.ok(["ArrowLeft","ArrowRight"].includes(event.key));
    assert.ok(["down","up"].includes(event.action));
    assert.ok(Number.isInteger(event.tick) && event.tick>=0 && event.tick<TICKS);
    if(i)assert.ok(event.tick>=trace.events[i-1].tick);
  }
  const input = PB.createInput({left:["ArrowLeft"],right:["ArrowRight"]});
  let position=trace.seed%7, score=0, tick=0, eventIndex=0;
  const positions=[], scores=[];
  const loop=PB.createLoop({update(dt) {
    assert.equal(dt, STEP);
    assert.ok(tick<TICKS,"No extra updates");
    while(eventIndex<trace.events.length && trace.events[eventIndex].tick===tick){
      const event=trace.events[eventIndex++];
      input.handleKey(event.key,event.action==="down");
    }
    const before=position;
    const direction=Number(input.isDown("right"))-Number(input.isDown("left"));
    position=Math.max(0,Math.min(6,before+direction));
    if(position===5 && before!==5)score+=2;
    positions.push(position);
    scores.push(score);
    input.endFrame();
    tick++;
  }},{step:STEP,maxSteps:4});
  for(const dt of chunks)loop.tick(dt);
  assert.equal(tick,TICKS);
  assert.equal(eventIndex,trace.events.length);
  assert.equal(loop.isRunning(),false);
  input.releaseAll();
  return {ticks:tick,positions,scores,outcome:"complete",final_score:score};
}

const before=JSON.stringify(fixture);
const regular=simulate(fixture,Array(TICKS).fill(STEP));
const grouped=simulate(fixture,[.2,.3,.1,.2,.4]);
assert.deepEqual(regular,grouped);
assert.equal(JSON.stringify(fixture),before);
assert.deepEqual({outcome:regular.outcome,final_score:regular.final_score},fixture.expected);

// Same-tick ordering matters. The in-memory variant reverses the final
// down/up events. It is not a second file or an arbitrary replay interface.
const altered=JSON.parse(before);
altered.events.splice(10,2,altered.events[11],altered.events[10]);
altered.expected.final_score=8;
const variant=simulate(altered,[.2,.3,.1,.2,.4]);
assert.deepEqual({outcome:variant.outcome,final_score:variant.final_score},altered.expected);
console.log(JSON.stringify({regular,grouped,variant}));
