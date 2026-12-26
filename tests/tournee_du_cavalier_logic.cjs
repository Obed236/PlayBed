"use strict";
// Tests indépendants Tournée du cavalier : recherche exhaustive
// (Warnsdorff + backtracking) d'une tournée complète par plateau,
// rejeu via l'API publique, sauts illégaux refusés, blocage,
// indice cohérent et annulation.
const assert = require("node:assert");
const R = require("../studio/games/tournee-du-cavalier/rules.js");

const JUMPS = [[1,2],[2,1],[-1,2],[-2,1],[1,-2],[2,-1],[-1,-2],[-2,-1]];
function findTour(level) {
  const blocked = new Set(level.blocked.map(([r, c]) => r + "," + c));
  const total = level.rows * level.cols - level.blocked.length;
  const seen = new Set([level.start.join(",")]);
  const path = [[...level.start]];
  const neigh = ([r, c]) => JUMPS
    .map(([dr, dc]) => [r + dr, c + dc])
    .filter(([nr, nc]) => nr >= 0 && nc >= 0 && nr < level.rows &&
      nc < level.cols && !blocked.has(nr + "," + nc) && !seen.has(nr + "," + nc));
  let nodes = 0;
  (function bt() {
    if (path.length === total || ++nodes > 500000) return path.length === total;
    const cand = neigh(path[path.length - 1])
      .sort((a, b) => neigh(a).length - neigh(b).length);
    for (const [nr, nc] of cand) {
      seen.add(nr + "," + nc); path.push([nr, nc]);
      if (bt()) return true;
      path.pop(); seen.delete(nr + "," + nc);
    }
    return false;
  })();
  return path.length === total ? path : null;
}

assert.strictEqual(R.levels.length, 6, "six plateaux");
for (const [i, level] of R.levels.entries()) {
  const tour = findTour(level);
  assert.ok(tour, `plateau ${i + 1} (${level.name}) : tournée complète existante`);
  assert.strictEqual(tour.length, R.totalCells(level));
  // Chaque pas est un saut de cavalier, aucune case répétée.
  const seen = new Set();
  tour.forEach(([r, c], k) => {
    assert.ok(!seen.has(r + "," + c), "case répétée");
    seen.add(r + "," + c);
    if (k > 0) {
      const dr = Math.abs(r - tour[k - 1][0]), dc = Math.abs(c - tour[k - 1][1]);
      assert.ok((dr === 1 && dc === 2) || (dr === 2 && dc === 1), "saut en L");
    }
  });
  // Rejeu gagnant via l'API publique.
  let state = R.start(i);
  for (const [r, c] of tour.slice(1)) {
    const out = R.move(state, r, c);
    assert.notStrictEqual(out.reason, "refused", `saut ${r},${c} accepté`);
    state = out.state;
  }
  assert.strictEqual(state.status, "won", `plateau ${i + 1} gagné au rejeu`);
  // Annulation depuis la victoire relance la partie.
  state = R.undo(state);
  assert.strictEqual(state.status, "playing");
  assert.strictEqual(state.path.length, tour.length - 1);

  // Sauts illégaux refusés : case de départ, case adjacente, hors plateau.
  const s0 = R.start(i);
  assert.strictEqual(R.move(s0, level.start[0], level.start[1]).reason, "refused");
  assert.strictEqual(R.move(s0, level.start[0], level.start[1] + 1).reason, "refused");
  assert.strictEqual(R.move(s0, -1, 2).reason, "refused");
  for (const [br, bc] of level.blocked)
    assert.strictEqual(R.move(s0, br, bc).reason, "refused", "case barrée refusée");

  // L'indice depuis le départ mène à une tournée complète :
  // on suit les indices jusqu'au bout, ils doivent gagner.
  let guided = R.start(i);
  let guard = 0;
  while (guided.status === "playing" && guard++ < 100) {
    const h = R.hint(guided);
    assert.ok(h, `plateau ${i + 1} : indice disponible à l'étape ${guard}`);
    guided = R.move(guided, h.r, h.c).state;
  }
  assert.strictEqual(guided.status, "won",
    `plateau ${i + 1} : suivre les indices gagne la tournée`);
}

// Blocage réel : sur la Petite cour, un mauvais enchaînement perd,
// puis l'annulation relance. On cherche un chemin perdant par
// exploration indépendante.
{
  const level = R.levels[0];
  const blocked = new Set();
  let losingPath = null;
  const seen = new Set([level.start.join(",")]);
  const path = [[...level.start]];
  (function bt() {
    if (losingPath) return;
    const [cr, cc] = path[path.length - 1];
    const cand = JUMPS.map(([dr, dc]) => [cr + dr, cc + dc])
      .filter(([nr, nc]) => nr >= 0 && nc >= 0 && nr < level.rows &&
        nc < level.cols && !seen.has(nr + "," + nc));
    if (!cand.length) {
      if (path.length < R.totalCells(level)) losingPath = path.map(p => [...p]);
      return;
    }
    for (const [nr, nc] of cand) {
      seen.add(nr + "," + nc); path.push([nr, nc]); bt();
      path.pop(); seen.delete(nr + "," + nc);
      if (losingPath) return;
    }
  })();
  assert.ok(losingPath, "un enchaînement bloquant existe sur la Petite cour");
  let state = R.start(0);
  for (const [r, c] of losingPath.slice(1)) state = R.move(state, r, c).state;
  assert.strictEqual(state.status, "lost", "cavalier bloqué = tournée perdue");
  assert.strictEqual(R.hint(state), null, "pas d'indice une fois bloqué");
  state = R.undo(state);
  assert.strictEqual(state.status, "playing", "annulation relance après blocage");
}
console.log("tournee_du_cavalier_logic: OK (6 tournées complètes prouvées, indices gagnants)");
