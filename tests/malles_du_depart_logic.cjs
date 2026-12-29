/* Tests logique Les malles du depart : oracle independant. */
'use strict';
const assert = require('assert');
const R = require('../studio/games/malles-du-depart/rules.js');

assert.strictEqual(R.LEVELS.length, 6);
let subsets = 0;
R.LEVELS.forEach((level, li) => {
  const n = level.items.length;
  assert.ok(n >= 8 && n <= 13, 'taille niveau ' + li);
  const names = level.items.map(i => i.name);
  assert.strictEqual(new Set(names).size, n, 'noms uniques');
  let best = -1, sols = [];
  for (let mask = 0; mask < (1 << n); mask++) {
    subsets++;
    let w = 0, v = 0;
    for (let i = 0; i < n; i++) if (mask & (1 << i)) {
      w += level.items[i].weight; v += level.items[i].value;
    }
    if (w > level.capacity) continue;
    if (v > best) { best = v; sols = [mask]; }
    else if (v === best) sols.push(mask);
  }
  assert.strictEqual(sols.length, 1, 'optimum unique niveau ' + li);
  assert.strictEqual(R.OPTIMA[li].value, best, 'valeur optimum');
  const solIdx = [];
  for (let i = 0; i < n; i++) if (sols[0] & (1 << i)) solIdx.push(i);
  assert.deepStrictEqual(R.OPTIMA[li].picks, solIdx, 'ensemble optimum');
  // le glouton par ratio ne suffit jamais
  const order = [...Array(n).keys()].sort((a, b) =>
    level.items[b].value / level.items[b].weight -
    level.items[a].value / level.items[a].weight);
  let gw = 0, gv = 0;
  for (const i of order) {
    if (gw + level.items[i].weight <= level.capacity) {
      gw += level.items[i].weight; gv += level.items[i].value;
    }
  }
  assert.ok(gv < best, 'glouton insuffisant niveau ' + li);
  // hint-loop depuis le vide et depuis tout choisi
  for (const start of [[], [...Array(n).keys()]]) {
    const st = R.createState(li);
    start.forEach(i => R.toggle(st, i));
    let steps = 0;
    while (!st.won && steps < 40) { assert.ok(R.hint(st).ok); steps++; }
    assert.ok(st.won, 'hint-loop gagne niveau ' + li);
    const t = R.totals(st);
    assert.ok(t.weight <= t.capacity && t.value === best);
  }
  // invariants deterministes : bascules + annulations
  let seed = 12345 + li;
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const st = R.createState(li);
  for (let k = 0; k < 20000; k++) {
    if (rnd() < 0.25) R.undo(st);
    else R.toggle(st, Math.floor(rnd() * n));
    const t = R.totals(st);
    assert.strictEqual(st.won, t.weight <= t.capacity && t.value === best);
    assert.strictEqual(new Set(st.chosen).size, st.chosen.length);
  }
});
console.log('malles-du-depart logic OK (' + subsets + ' sous-ensembles)');
