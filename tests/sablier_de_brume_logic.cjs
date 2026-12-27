"use strict";
// Tests indépendants Sabliers en relais : flux partagé, limite de
// deux vannes, manche chronométrée rendant le relais simultané
// nécessaire, débordement, brume périodique, score, rejeu
// gagnant et perdant, refus d'états, annulation, verdict, et
// régressions de revue (vannes visibles sous la brume, niveaux
// affichés tronqués, règles du manifeste courtes, Espace sur
// bouton sélectionné, cible tactile fixe, aucun long tiret).
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const R = require("../studio/games/sablier-de-brume/rules.js");

assert.strictEqual(R.ROUNDS.length, 5, "cinq manches");
for (const [i, r] of R.ROUNDS.entries()) {
  assert.strictEqual(r.zones.length, 3, `trois coupes manche ${i + 1}`);
  const lowSum = r.zones.reduce((s, z) => s + z[0], 0);
  assert.ok(lowSum <= r.stock, `stock suffisant manche ${i + 1}`);
  // Preuve du relais nécessaire : en solo, même sans jamais
  // attendre, le temps de manche ne livre pas assez de sable
  // pour atteindre le bas des trois zones.
  assert.ok(R.SOLO_FLOW * r.time < lowSum,
    `solo insuffisant manche ${i + 1}`);
  assert.ok(R.DUAL_FLOW * r.time >= r.stock,
    `relais suffisant manche ${i + 1}`);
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

// Flux partagé : le solo coule à SOLO_FLOW, le relais à deux
// vannes se divise DUAL_FLOW, plus rapide au total.
{
  let s = R.begin(R.start()).state;
  s = R.toggle(s, 0).state;
  s = R.tick(s, 1).state;
  assert.strictEqual(s.current.levels[0], R.SOLO_FLOW);
  assert.strictEqual(s.current.stockLeft,
    R.ROUNDS[0].stock - R.SOLO_FLOW);
  assert.strictEqual(s.current.dualTime, 0);

  let t = R.begin(R.start()).state;
  t = R.toggle(t, 0).state;
  t = R.toggle(t, 1).state;
  const full = R.toggle(t, 2);
  assert.strictEqual(full.reason, "full", "troisième vanne refusée");
  assert.strictEqual(full.state, t);
  t = R.tick(t, 1).state;
  assert.strictEqual(t.current.levels[0], R.DUAL_FLOW / 2);
  assert.strictEqual(t.current.levels[1], R.DUAL_FLOW / 2);
  assert.strictEqual(t.current.levels[2], 0);
  assert.strictEqual(t.current.dualTime, 1);
  assert.ok(R.DUAL_FLOW > R.SOLO_FLOW, "relais plus rapide au total");
  assert.ok(R.DUAL_FLOW / 2 < R.SOLO_FLOW,
    "chaque vanne du relais coule moins vite qu'en solo");
  // Fermer une vanne rend le débit solo à l'autre.
  t = R.toggle(t, 1).state;
  t = R.tick(t, 1).state;
  assert.strictEqual(t.current.levels[0], R.DUAL_FLOW / 2 + R.SOLO_FLOW);
}

// Aucune vanne ouverte : le stock ne bouge pas, mais le temps
// de manche s'écoule et finit par la terminer.
{
  let s = R.begin(R.start()).state;
  s = R.tick(s, 0.5).state;
  assert.strictEqual(s.current.stockLeft, R.ROUNDS[0].stock);
  assert.deepStrictEqual(s.current.levels, [0, 0, 0]);
  let out;
  while (s.status === "running") {
    out = R.tick(s, 0.5);
    s = out.state;
  }
  assert.strictEqual(out.reason, "time", "attente sanctionnée");
  assert.strictEqual(s.results[0].points, 0);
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

// Le numérique est tronqué ; les indicateurs reflètent toujours
// les deux bornes réelles, même entre deux centièmes.
assert.strictEqual(R.displayLevel(23.96), 23.96);
assert.strictEqual(R.displayLevel(24), 24);
assert.strictEqual(R.displayLevel(32.04), 32.04);
assert.ok(R.displayLevel(32.04) > 32, "borne haute honnête");
assert.strictEqual(R.scoreRound(0, [32.04, 28, 28], 0).allIn, false);
assert.strictEqual(R.scoreRound(0, [23.96, 28, 28], 0).allIn, false);
assert.strictEqual(R.scoreRound(0, [24, 28, 28], 0).allIn, true);
assert.strictEqual(R.displayLevel(32.004), 32);
assert.strictEqual(R.zonePosition(32.004, [24, 32]), "above");
assert.strictEqual(R.zonePosition(23.999, [24, 32]), "below");
assert.strictEqual(R.zonePosition(24, [24, 32]), "inside");
assert.strictEqual(R.zonePosition(32, [24, 32]), "inside");
assert.deepStrictEqual(R.scoreRound(0, [32.004, 28, 28], 0).positions,
  ["above", "inside", "inside"]);
assert.strictEqual(R.scoreRound(0, [32.004, 28, 28], 0).allIn, false);
// Reproduce the precise boundary using only legal valve actions and ticks.
function pulse(s, mask, duration) {
  for (let i=0;i<3;i++) if(s.current.open[i]&&!mask.includes(i)) s=R.toggle(s,i).state;
  for (const i of mask) if(!s.current.open[i]) s=R.toggle(s,i).state;
  while(duration>1e-8&&s.status==="running") {
    const dt=Math.min(.037,duration);s=R.tick(s,dt).state;duration-=dt;
  }
  return s;
}
{
  let s=R.begin(R.start()).state;
  s=pulse(s,[0,1],56/R.DUAL_FLOW);
  s=pulse(s,[0,2],8.008/R.DUAL_FLOW);
  s=pulse(s,[2],(28-4.004)/R.SOLO_FLOW);
  const {result}=R.finish(s);
  assert.deepStrictEqual(result.levels,[32,28,28]);
  assert.deepStrictEqual(result.positions,["above","inside","inside"]);
  assert.equal(result.bonus,0);
}
// Independent pair-time witness: each pair supplies both at DUAL_FLOW/2.
{
  let s=R.start(), sequentialBound=0;
  for(const [index,r] of R.ROUNDS.entries()) {
    const targets=r.zones.map(([lo,hi])=>(lo+hi)/2);
    const required=r.zones.reduce((sum,z)=>sum+z[0],0);
    sequentialBound+=900-15*(required-R.SOLO_FLOW*r.time)+1.5;
    s=R.begin(s).state;
    for(const mask of [[0,1],[0,2],[1,2]]) {
      const other=[0,1,2].find(i=>!mask.includes(i));
      const time=(targets[mask[0]]+targets[mask[1]]-targets[other])/R.DUAL_FLOW;
      assert(time>0);s=pulse(s,mask,time);
    }
    if(s.status==="running") s=R.finish(s).state;
    assert.equal(s.results[index].points,1000);
    if(index<R.ROUNDS.length-1) s=R.next(s).state;
  }
  assert.equal(sequentialBound,4252.5);assert(sequentialBound<R.WIN_POINTS);
  assert.equal(s.total,5000);assert(R.verdict(s).won);
}


// Rejeu soigné en relais : toujours les deux coupes les plus
// loin de leur cible ouvertes ensemble.
function playCarefully() {
  let s = R.start();
  for (let round = 0; round < R.ROUNDS.length; round++) {
    s = R.begin(s).state;
    const r = R.ROUNDS[round];
    const targets = r.zones.map((z) => (z[0] + z[1]) / 2);
    while (s.status === "running" &&
           targets.some((t, i) => s.current.levels[i] < t)) {
      const wanted = [0, 1, 2]
        .filter((i) => s.current.levels[i] < targets[i])
        .sort((a, b) => (targets[b] - s.current.levels[b]) -
                        (targets[a] - s.current.levels[a]))
        .slice(0, 2);
      for (let i = 0; i < 3; i++) {
        if (s.current.open[i] !== wanted.includes(i))
          s = R.toggle(s, i).state;
      }
      s = R.tick(s, 0.01).state;
    }
    if (s.status === "running") s = R.finish(s).state;
    assert.ok(s.results[round].dualTime > 3,
      `relais simultané réel manche ${round + 1}`);
    if (round < R.ROUNDS.length - 1) s = R.next(s).state;
  }
  return s;
}

// Rejeu coupe par coupe : le temps manque, jamais le parfait.
function playSequentially() {
  let s = R.start();
  for (let round = 0; round < R.ROUNDS.length; round++) {
    s = R.begin(s).state;
    const r = R.ROUNDS[round];
    for (let cup = 0; cup < 3 && s.status === "running"; cup++) {
      const target = (r.zones[cup][0] + r.zones[cup][1]) / 2;
      s = R.toggle(s, cup).state;
      while (s.current.levels[cup] < target && s.status === "running")
        s = R.tick(s, 0.01).state;
      if (s.status === "running") s = R.toggle(s, cup).state;
    }
    if (s.status === "running") s = R.finish(s).state;
    assert.strictEqual(s.results[round].allIn, false,
      `pas de bonus en solo manche ${round + 1}`);
    assert.ok(s.results[round].points < 1000);
    if (round < R.ROUNDS.length - 1) s = R.next(s).state;
  }
  return s;
}
{
  const s = playSequentially();
  assert.strictEqual(s.status, "finished");
  assert.ok(s.total < 5000, "le solo ne fait pas le parfait");
  assert.strictEqual(R.verdict(s).won, false,
    "le solo coupe par coupe perd la partie");
}
// Preuve que même le solo optimal perd : en une vanne à la fois,
// le sable livré par manche est borné par SOLO_FLOW * temps.
// Les points d'une coupe valent au plus 300 moins 15 par unité
// manquante sous le bas de sa zone (arrondis compris, +2), donc
// le total solo est borné manche par manche, sous le seuil.
{
  let soloBound = 0;
  for (const r of R.ROUNDS) {
    const lowSum = r.zones.reduce((sum, z) => sum + z[0], 0);
    const delivered = R.SOLO_FLOW * r.time;
    soloBound += Math.min(900, 900 - 15 * (lowSum - delivered)) + 2;
  }
  assert.ok(soloBound < R.WIN_POINTS,
    `solo optimal borné à ${soloBound} < seuil ${R.WIN_POINTS}`);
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
  assert.ok(css.includes("min-height:64px"),
    "cible tactile des vannes fixe et grande");
  assert.ok(css.includes(".valve{position:relative;z-index:2"),
    "vannes au-dessus de la brume, visibles et utilisables");
  assert.ok(css.includes("height:calc(100% - 72px)"),
    "la brume ne recouvre pas la rangée des vannes");
  assert.ok(css.includes(".stage{position:relative;height:340px"),
    "scène à hauteur fixe tenant à 320 px, la brume ne déplace rien");
  assert.ok(css.includes("grid-template-rows:minmax(150px,1fr) 78px 72px"),
    "libellés à quatre lignes et vannes réservés, commandes fixes");
  assert.ok(css.includes(".goal{min-height:5.6em}") && css.includes("min-height:2.8em"),
    "goal et textes de brume/stock réservés à 320 px");
  assert.ok(css.includes("grid-template-rows:repeat(2,44px)") && !css.includes("translateY("),
    "historique et commandes stables jusqu'à la fin");
  assert.ok(game.includes("els.action.focus()"),
    "focus rendu au bouton principal en fin de manche");
  assert.ok(game.includes("isInteractiveTarget"),
    "le clavier respecte l'élément sélectionné");
  assert.ok(game.includes("displayLevel"),
    "niveaux affichés tronqués comme le score");
  const manifest = JSON.parse(
    fs.readFileSync(path.join(dir, "manifest.json"), "utf8"));
  for (const rule of manifest.rules)
    assert.ok(rule.length <= 200, `règle courte : ${rule}`);
  for (const control of manifest.controls)
    assert.ok(control.length <= 200, `commande courte : ${control}`);
  assert.ok(manifest.objective.length <= 200, "objectif court");
}
console.log("sablier_de_brume_logic: OK (relais simultané nécessaire, temps, deux vannes max, débordement, rejeux, refus, annulation, régressions de revue)");
