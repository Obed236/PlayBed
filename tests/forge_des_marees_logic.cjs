"use strict";
const assert = require("node:assert/strict");
const {orders, evaluate, canAssign} = require("../studio/games/forge-des-marees/rules.js");

// Independent exhaustive oracle: turn sequences are enumerated as bitmasks.
// For each forge, cumulative assigned metal must hit every cumulative mold target
// exactly (cannot jump a target). All targets must be reached, using all ore.
function oracle(order, sequence) {
  const limits = order.plans.map(molds => molds.map((_, i) =>
    molds.slice(0, i + 1).reduce((a, b) => a + b, 0)));
  const sums = [0, 0];
  const next = [0, 0];
  for (let i = 0; i < sequence.length; i++) {
    const lane = sequence[i];
    if (next[lane] === limits[lane].length) return false;
    sums[lane] += order.ore[i] + (i % 2 === lane ? 1 : 0);
    if (sums[lane] > limits[lane][next[lane]]) return false;
    if (sums[lane] === limits[lane][next[lane]]) next[lane]++;
  }
  return next.every((value, lane) => value === limits[lane].length);
}

const expected = ["ABBBAA", "ABBAABAB", "ABAAABBBAB", "ABABBAABABBA", "ABBBBAAAABAABB"];
assert.equal(orders.length, expected.length);
for (const [index, order] of orders.entries()) {
  const winners = [];
  const checked = {};
  const initial = JSON.stringify(order);
  for (let mask = 0; mask < 2 ** order.ore.length; mask++) {
    const seq = Array.from(order.ore, (_, i) => (mask >> i) & 1);
    const independent = oracle(order, seq);
    const result = evaluate(order, seq);
    assert.equal(result.outcome === "won", independent, "oracle mismatch");
    if (independent) winners.push(seq.map(lane => "AB"[lane]).join(""));
    checked[result.outcome] = (checked[result.outcome] || 0) + 1;
    // Every legal prefix yields a definitive step or terminal state, with
    // impossible choices rejected rather than reading another ingot.
    let prefix = [];
    for (const lane of seq) {
      const current = evaluate(order, prefix);
      const legal = current.outcome === "playing" && current.plans[lane].length !== 0;
      assert.equal(canAssign(order, prefix, lane), legal);
      if (!legal) break;
      prefix = [...prefix, lane];
      assert.equal(evaluate(order, prefix).i, prefix.length);
      const rewound = evaluate(order, prefix.slice(0, -1));
      assert.deepEqual(rewound, current);
    }
    const last = evaluate(order, prefix);
    if (last.outcome !== "playing") {
      assert(!canAssign(order, prefix, 0));
      assert(!canAssign(order, prefix, 1));
      assert.equal(evaluate(order, [...prefix, 0]).outcome, "invalid");
    }
  }
  assert.deepEqual(winners, [expected[index]]);
  assert.equal(JSON.stringify(order), initial);
  for (const invalid of [-1, 2, NaN, "0", null]) assert(!canAssign(order, [], invalid));
  console.log("Commande", index + 1, "unique", winners[0], JSON.stringify(checked));
}
// Explicit terminal edge cases, independent of production level data.
assert.equal(evaluate({ore:[2],plans:[[4],[1]]},[0]).outcome,"shortage");
assert.equal(evaluate({ore:[2],plans:[[2],[1]]},[0]).outcome,"overflow");
assert.equal(evaluate({ore:[2,3],plans:[[3],[]]},[0]).outcome,"surplus");
assert.equal(evaluate({ore:[2],plans:[[3],[]]},[0]).outcome,"won");
console.log("Forge des marées: unique solutions, legal moves, terminal states and undo verified.");
