"use strict";
// Tests indépendants Sabliers en relais : flux partagé, limite de
// deux vannes, débordement, brume périodique, score, rejeu
// gagnant et perdant, refus d'états, annulation, verdict, et
// régressions UX demandées en revue (Espace sur bouton
// sélectionné, cible tactile fixe, aucun long tiret visible).
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const R = require("../studio/games/sablier-de-brume/rules.js");

assert.strictEqual(R.ROUNDS.length, 5, "cinq manches");
for (const [i, r] of R.ROUNDS.entries()) {
  assert.strictEqual(r.zones.length, 3, `trois coupes manche ${i + 1}`);
  const lowSum = r.zones.reduce((s, z) => s + z[0], 0);
  assert.ok(lowSum <= r.stock, `stock suffisant manche ${i + 1}`);
  for (const z of r.zones) {
    assert.ok(z[0] < z[1] && z[1] <= R.CAPACITY, "zone valide");
  }
  assert.ok(r.fogOn > 0 && r.fogOn < r.fogPeriod, "brume partielle");
}
assert.throws(() => R.fogOn(5, 0), RangeError);

// Brume périodique : visible au début du cycle, voilée à la fin.
assert.strictEqual(R.fogOn(0, 0), false);
assert.strictEqual(R.fogOn(0, 5), true);
assert.strictEqual(R.fogOn(0, 6), false);
assert.strictEqual(R.fogOn(0, -1), false);

// Flux partagé : une vanne reçoit tout, deux se le divisent.
{
  let s = R.begin(R.start()).state;
  s = R.toggle(s, 0).state;
  s = R.tick(s, 1).state;
  assert.strictEqual(s.current.levels[0], R.FLOW_PER_SEC);
  assert.strictEqual(s.current.stockLeft,
    R.ROUNDS[0].stock - R.FLOW_PER_SEC);

  let t = R.begin(R.start()).state;
  t = R.toggle(t, 0).state;
  t = R.toggle(t, 1).state;
  const full = R.toggle(t, 2);
  assert.strictEqual(full.reason, "full", "troisième vanne refusée");
  assert.strictEqual(full.state, t);
  t = R.tick(t, 1).state;
  assert.strictEqual(t.current.levels[0], R.FLOW_PER_SEC / 2);
  assert.strictEqual(t.current.levels[1], R.FLOW_PER_SEC / 2);
  assert.strictEqual(t.current.levels[2], 0);
  // Fermer une vanne rend tout le flux à l'autre.
  t = R.toggle(t, 1).state;
  t = R.tick(t, 1).state;
  assert.strictEqual(t.current.levels[0], R.FLOW_PER_SEC / 2 + R.FLOW_PER_SEC);
}

// Aucune vanne ouverte : le stock ne bouge pas.
{
  let s = R.begin(R.start()).state;
  s = R.tick(s, 0.5).state;
  assert.strictEqual(s.current.stockLeft, R.ROUNDS[0].stock);
  assert.deepStrictEqual(s.current.levels, [0, 0, 0]);
}

// Débordement : une coupe pleine perd du sable et des points.
{
  let s = R.begin(R.start()).state;
  s = R.toggle(s, 0).state;
  for (let i = 0; i < 10 && s.status === "running"; i++)
    s = R.tick(s, 0.5).state;
  assert.strictEqual(s.current.levels[0], R.CAPACITY);
  assert.ok(s.current.overflow > 0, "débordement compté");
  const out = R.finish(s);
  assert.ok(out.result.penalty > 0, "pénalité de débordement");
}

// Score : zone, proximité, bonus des trois, plancher.
assert.strictEqual(R.cupPoints(28, [24, 32]), 300);
assert.strictEqual(R.cupPoints(24, [24, 32]), 300);
assert.strictEqual(R.cupPoints(14, [24, 32]), 150);
assert.strictEqual(R.cupPoints(0, [24, 32]), 0);
{
  const perfect = R.scoreRound(0, [28, 28, 28], 0);
  assert.strictEqual(perfect.points, 1000);
  assert.strictEqual(perfect.allIn, true);
  const spilled = R.scoreRound(0, [28, 28, 28], 5);
  assert.strictEqual(spilled.points, 950);
}

// Rejeu soigné : chaque coupe remplie au milieu de sa zone.
function playCarefully() {
  let s = R.start();
  for (let round = 0; round < R.ROUNDS.length; round++) {
    s = R.begin(s).state;
    const r = R.ROUNDS[round];
    for (let cup = 0; cup < 3; cup++) {
      const target = (r.zones[cup][0] + r.zones[cup][1]) / 2;
      s = R.toggle(s, cup).state;
      while (s.current.levels[cup] < target && s.status === "running")
        s = R.tick(s, 0.01).state;
      if (s.status === "running") s = R.toggle(s, cup).state;
    }
    if (s.status === "running") s = R.finish(s).state;
    if (round < R.ROUNDS.length - 1) s = R.next(s).state;
  }
  return s;
}
{
  const s = playCarefully();
  assert.strictEqual(s.status, "finished");
  assert.strictEqual(s.total, 5000, "rejeu parfait");
  const v = R.verdict(s);
  assert.strictEqual(v.won, true);
  assert.strictEqual(v.maxTotal, 5000);
  assert.strictEqual(v.best.points, 1000,
    "meilleure manche alignée sur le score");
}
// Rejeu négligent : tout dans une seule coupe, défaite.
{
  let s = R.start();
  for (let round = 0; round < R.ROUNDS.length; round++) {
    s = R.begin(s).state;
    s = R.toggle(s, 0).state;
    while (s.status === "running") s = R.tick(s, 0.5).state;
    if (round < R.ROUNDS.length - 1) s = R.next(s).state;
  }
  assert.strictEqual(R.verdict(s).won, false);
  assert.ok(s.total < R.WIN_POINTS);
}

// Refus d'états et entrées invalides.
{
  let s = R.start();
  assert.strictEqual(R.toggle(s, 0).reason, "refused");
  assert.strictEqual(R.tick(s, 0.1).reason, "refused");
  assert.strictEqual(R.finish(s).reason, "refused");
  assert.strictEqual(R.next(s).reason, "refused");
  assert.strictEqual(R.verdict(s), null);
  s = R.begin(s).state;
  assert.strictEqual(R.begin(s).reason, "refused", "double begin");
  assert.strictEqual(R.toggle(s, 3).reason, "refused");
  assert.strictEqual(R.toggle(s, -1).reason, "refused");
  assert.strictEqual(R.tick(s, NaN).reason, "refused");
  assert.strictEqual(R.tick(s, 0).reason, "refused");
  assert.strictEqual(R.tick(s, 2).reason, "refused", "pas de temps borné");
  assert.strictEqual(R.undo(s), s, "pas d'annulation en cours de manche");
}

// Annulation : retenter la dernière manche, y compris après la fin.
{
  let s = R.begin(R.start()).state;
  s = R.finish(s).state;
  s = R.undo(s);
  assert.strictEqual(s.status, "ready");
  assert.strictEqual(s.round, 0);
  assert.strictEqual(s.results.length, 0);
  assert.strictEqual(R.undo(s), s, "rien à annuler au départ");
  const done = playCarefully();
  const back = R.undo(done);
  assert.strictEqual(back.status, "ready");
  assert.strictEqual(back.round, 4);
  assert.strictEqual(back.results.length, 4);
}

// Régressions UX de la revue Dot.
assert.strictEqual(R.isInteractiveTarget("BUTTON", false), true,
  "Espace sur Retenter garde l'action du bouton");
assert.strictEqual(R.isInteractiveTarget("A", false), true);
assert.strictEqual(R.isInteractiveTarget("SELECT", false), true);
assert.strictEqual(R.isInteractiveTarget("DIV", true), true);
assert.strictEqual(R.isInteractiveTarget("BODY", false), false);
{
  const dir = path.join(__dirname, "..", "studio", "games",
    "sablier-de-brume");
  const html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
  const game = fs.readFileSync(path.join(dir, "game.js"), "utf8");
  const css = fs.readFileSync(path.join(dir, "style.css"), "utf8");
  assert.ok(!html.includes("\u2014") && !game.includes("\u2014"),
    "aucun long tiret visible");
  assert.ok(!css.includes("translateY(1px)"),
    "aucun déplacement de bouton au toucher");
  assert.ok(css.includes(".valve{min-height:64px"),
    "cible tactile des vannes fixe et grande");
  assert.ok(css.includes(".stage{position:relative;height:300px"),
    "scène à hauteur fixe, la brume ne déplace rien");
  assert.ok(game.includes("isInteractiveTarget"),
    "le clavier respecte l'élément sélectionné");
}
console.log("sablier_de_brume_logic: OK (flux partagé, deux vannes max, débordement, rejeux, refus, annulation, régressions UX)");
