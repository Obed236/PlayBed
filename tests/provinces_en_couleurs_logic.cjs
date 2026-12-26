"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/provinces-en-couleurs/rules.js");

// Solveur indépendant : énumère les colorations respectant indices,
// quotas exacts et voisinages, sans passer par l'API de jeu.
function solutions(level) {
  const regs = [...new Set(level.rows.join(""))].sort();
  const adj = {};
  regs.forEach(r => { adj[r] = new Set(); });
  level.rows.forEach((row, y) => [...row].forEach((ch, x) => {
    [[1, 0], [0, 1]].forEach(([dx, dy]) => {
      const nx = x + dx, ny = y + dy;
      if (ny < level.rows.length && nx < level.rows[ny].length) {
        const other = level.rows[ny][nx];
        if (other !== ch) { adj[ch].add(other); adj[other].add(ch); }
      }
    });
  }));
  const found = [];
  const colors = {};
  const used = [0, 0, 0, 0];
  const order = regs.slice().sort((a, b) => adj[b].size - adj[a].size);
  (function visit(i) {
    if (i === order.length) {
      if (used.every((n, c) => n === level.quota[c])) found.push({ ...colors });
      return;
    }
    const region = order[i];
    const values = region in level.clues ? [level.clues[region]] : [0, 1, 2, 3];
    for (const color of values) {
      if (used[color] >= level.quota[color]) continue;
      if ([...adj[region]].some(n => colors[n] === color)) continue;
      colors[region] = color; used[color] += 1;
      visit(i + 1);
      delete colors[region]; used[color] -= 1;
    }
  })(0);
  return found;
}

assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  const regs = api.regions(level);
  assert.equal(level.quota.reduce((a, b) => a + b, 0), regs.length,
    "quotas = provinces, carte " + (index + 1));
  const found = solutions(level);
  assert.equal(found.length, 1, "solution unique, carte " + (index + 1));
  let state = api.start(index);
  regs.forEach(region => {
    if (api.isClue(state, region)) {
      assert.equal(state.colors[region], found[0][region]);
      assert.equal(api.paint(state, region, (found[0][region] + 1) % 4).reason,
        "refused", "indice verrouillé");
    } else {
      const outcome = api.paint(state, region, found[0][region]);
      assert.equal(outcome.reason, "painted");
      state = outcome.state;
    }
  });
  assert.deepEqual(api.faults(state), []);
  const validated = api.validate(state);
  assert.equal(validated.reason, "won");
  assert.equal(validated.state.status, "won");
  console.log("Carte " + (index + 1) + " : " + regs.length +
    " provinces, solution unique, quotas " + level.quota.join("/"));
});

// Refus, gomme, annulation, validation incomplète.
let state = api.start(3); // un seul indice (A)
assert.equal(api.validate(state).reason, "incomplete");
assert.equal(api.paint(state, "Z", 0).reason, "refused");
assert.equal(api.paint(state, "B", 7).reason, "refused");
state = api.paint(state, "B", 1).state;
assert.equal(api.paint(state, "B", 1).reason, "unchanged");
state = api.paint(state, "B", null).state;
assert.equal(state.colors.B, null);
state = api.undo(state);
assert.equal(state.colors.B, 1);
state = api.undo(state);
assert.equal(state.colors.B, null);

// Défaite : carte complète mais fautive, trois validations, annulation.
state = api.start(0);
state = api.paint(state, "D", 0).state; // A et D voisines en rouge, quotas faux
assert.ok(api.faults(state).length >= 1);
for (let i = 0; i < 3; i++) state = api.validate(state).state;
assert.equal(state.status, "lost");
assert.equal(api.validate(state).reason, "refused");
assert.equal(api.undo(state),state, "La défaite ne peut pas être annulée");
assert.equal(api.paint(state,"D",3).reason,"refused");
assert.equal(state.attempts,0);
state=api.start(0);
assert.equal(state.attempts,3);
assert.equal(state.status,"playing");
assert.throws(() => api.start(99), RangeError);
console.log("Provinces en couleurs : solveur, refus, défaite et annulation OK");
