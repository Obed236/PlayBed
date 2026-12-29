/* Tests logique Les vigies du marche : oracle independant. */
'use strict';
const assert = require('assert');
const R = require('../studio/games/vigies-du-marche/rules.js');

assert.strictEqual(R.LEVELS.length, 6);
let subsets = 0;
R.LEVELS.forEach((level, li) => {
  const n = level.nodes.length;
  assert.ok(n >= 8 && n <= 14, 'taille niveau ' + li);
  const names = level.nodes.map(x => x.name);
  assert.strictEqual(new Set(names).size, n, 'noms uniques');
  const adj = level.nodes.map((_, i) => new Set([i]));
  const seenEdge = new Set();
  for (const [a, b] of level.edges) {
    assert.ok(a !== b && a >= 0 && b >= 0 && a < n && b < n);
    const key = Math.min(a, b) + '-' + Math.max(a, b);
    assert.ok(!seenEdge.has(key), 'arete en double');
    seenEdge.add(key);
    adj[a].add(b); adj[b].add(a);
  }
  // graphe connexe
  const seen = new Set([0]); const stack = [0];
  while (stack.length) {
    const u = stack.pop();
    for (const v of adj[u]) if (!seen.has(v)) { seen.add(v); stack.push(v); }
  }
  assert.strictEqual(seen.size, n, 'connexe niveau ' + li);
  let best = n + 1, sols = [];
  for (let mask = 0; mask < (1 << n); mask++) {
    subsets++;
    const cov = new Set(); let k = 0;
    for (let i = 0; i < n; i++) if (mask & (1 << i)) {
      k++; for (const j of adj[i]) cov.add(j);
    }
    if (cov.size !== n) continue;
    if (k < best) { best = k; sols = [mask]; }
    else if (k === best) sols.push(mask);
  }
  assert.strictEqual(sols.length, 1, 'minimum unique niveau ' + li);
  assert.strictEqual(R.OPTIMA[li].count, best, 'minimum');
  const solIdx = [];
  for (let i = 0; i < n; i++) if (sols[0] & (1 << i)) solIdx.push(i);
  assert.deepStrictEqual(R.OPTIMA[li].picks, solIdx, 'ensemble minimum');
  for (const start of [[], [...Array(n).keys()]]) {
    const st = R.createState(li);
    start.forEach(i => R.toggle(st, i));
    let steps = 0;
    while (!st.won && steps < 40) { assert.ok(R.hint(st).ok); steps++; }
    assert.ok(st.won, 'hint-loop gagne niveau ' + li);
    assert.strictEqual(st.chosen.length, best);
  }
  let seed = 98765 + li;
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const st = R.createState(li);
  for (let k = 0; k < 20000; k++) {
    if (rnd() < 0.25) R.undo(st);
    else R.toggle(st, Math.floor(rnd() * n));
    const c = R.coverage(st);
    assert.strictEqual(st.won,
      c.coveredCount === n && st.chosen.length === best);
    assert.strictEqual(new Set(st.chosen).size, st.chosen.length);
    // couverture recalculée indépendamment
    const cov = new Set();
    for (const i of st.chosen) for (const j of adj[i]) cov.add(j);
    assert.strictEqual(c.coveredCount, cov.size);
  }
});
console.log('vigies-du-marche logic OK (' + subsets + ' sous-ensembles)');
