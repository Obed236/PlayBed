"use strict";
const assert = require("node:assert/strict");
const r = require("../studio/games/courrier-des-iles/rules.js");
let visitedStates = 0;
for (let mission = 0; mission < r.missions.length; mission++) {
  const first = r.start(mission);
  assert.throws(() => r.start(-1), RangeError);
  assert.strictEqual(r.move(first, "absent"), first);
  const queue = [first], seen = new Set();
  let wins = 0, losses = 0;
  for (let i = 0; i < queue.length; i++) {
    const state = queue[i];
    const key = JSON.stringify([state.island, state.day, state.cargo.map(c => c.status)]);
    if (seen.has(key)) continue;
    seen.add(key);
    assert.ok(state.day <= state.budget);
    assert.ok(state.cargo.filter(c => c.status === "aboard").length <= r.capacity);
    if (state.status === "won") {
      assert.ok(state.cargo.every(c => c.status === "delivered"));
      wins++;
    } else if (state.status === "lost") {
      losses++;
    } else {
      let validMoves = 0;
      for (const edge of r.neighbors(state.island)) {
        const before = JSON.stringify(state);
        const next = r.move(state, edge.id);
        assert.equal(JSON.stringify(state), before);
        if (next === state) {
          assert.ok(state.day + edge.cost > state.budget);
          continue;
        }
        validMoves++;
        assert.equal(next.day, state.day + edge.cost);
        assert.equal(next.island, edge.id);
        assert.equal(next.path.length, state.path.length + 1);
        for (const [j, item] of next.cargo.entries()) {
          if (item.status === "delivered" && state.cargo[j].status !== "delivered") {
            assert.equal(item.to, next.island);
            assert.ok(next.day <= item.deadline);
          }
        }
        queue.push(next);
      }
      assert.ok(validMoves > 0, "une partie active doit permettre un déplacement");
    }
    if (state.status !== "playing") {
      for (const edge of r.neighbors(state.island)) assert.strictEqual(r.move(state, edge.id), state);
    }
  }
  assert.ok(wins > 0, "mission insoluble " + mission);
  assert.ok(losses > 0, "aucune défaite possible " + mission);
  console.log("Mission", mission + 1, ":", seen.size, "états, ", wins, "victoires,", losses, "défaites");
  visitedStates += seen.size;
}
console.log("Total :", visitedStates, "états vérifiés");
