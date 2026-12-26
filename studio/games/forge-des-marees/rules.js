"use strict";
// First-party deterministic rules. No network, storage, timers or random inputs.
((root) => {
const orders = [
  {"ore":[4,7,7,8,2,2],"plans":[[10],[24]]},
  {"ore":[5,2,4,6,5,2,4,3],"plans":[[12,11],[7,7]]},
  {"ore":[7,2,3,7,3,3,2,2,3,6],"plans":[[19,8],[9,10]]},
  {"ore":[2,6,4,8,4,6,3,2,5,2,6,7],"plans":[[8,10,13],[16,7,9]]},
  {"ore":[4,2,8,6,3,8,7,2,4,5,3,7,6,5],"plans":[[13,15,11],[11,16,12]]}
];

  function evaluate(order, choices) {
    const plans = order.plans.map(row => row.slice());
    let outcome = "playing";
    let i = 0;
    for (const lane of choices) {
      // Ignore no history: corrupted or impossible prefixes are invalid.
      if (outcome !== "playing" || ![0, 1].includes(lane) || !plans[lane].length ||
          i >= order.ore.length) return {plans, i, outcome: "invalid"};
      plans[lane][0] -= order.ore[i] + Number(i % 2 === lane);
      i++;
      if (plans[lane][0] < 0) outcome = "overflow";
      else {
        if (plans[lane][0] === 0) plans[lane].shift();
        if (plans.every(row => !row.length)) {
          outcome = i === order.ore.length ? "won" : "surplus";
        } else if (i === order.ore.length) outcome = "shortage";
      }
    }
    return {plans, i, outcome};
  }

  function canAssign(order, choices, lane) {
    const state = evaluate(order, choices);
    return [0, 1].includes(lane) && state.outcome === "playing" &&
      state.i < order.ore.length && state.plans[lane].length > 0;
  }

  // Freezing the data makes level reset and undo deterministic.
  orders.forEach(order => {
    Object.freeze(order.ore);
    order.plans.forEach(Object.freeze);
    Object.freeze(order.plans);
    Object.freeze(order);
  });
  const api = Object.freeze({orders: Object.freeze(orders), evaluate, canAssign});
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ForgeRules = api;
})(globalThis);
