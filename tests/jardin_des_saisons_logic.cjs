"use strict";
// Tests indépendants Jardin des saisons : oracle de planification
// réimplémenté ici (énumération des plantations candidates et
// recherche par demande non satisfaite), résolubilité des six
// niveaux, rejeu gagnant, refus, indice, annulation, défaite.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const R = require("../studio/games/jardin-des-saisons/rules.js");

// Oracle indépendant : ne réutilise pas solveFrom.
function oracleSolve(level) {
  const candidates = [];
  for (const [key, sp] of Object.entries(R.SPECIES)) {
    if (!(key in level.seeds)) continue;
    for (let bed = 0; bed < level.beds; bed++)
      for (let start = 0; start < level.weeks; start++) {
        const bs = start + sp.growth, be = bs + sp.bloom - 1;
        if (be >= level.weeks) continue;
        let light = true;
        for (let w = bs; w <= be; w++)
          if (level.light[w] < sp.light[0] ||
              level.light[w] > sp.light[1]) light = false;
        if (light) candidates.push({ species: key, bed, start, bs, be });
      }
  }
  const chosen = [];
  function counts() {
    const c = Array(level.weeks).fill(0);
    for (const p of chosen)
      for (let w = p.bs; w <= p.be; w++) c[w]++;
    return c;
  }
  function legal(p) {
    if (chosen.filter(q => q.species === p.species).length >=
        level.seeds[p.species]) return false;
    const water = chosen.reduce(
      (s, q) => s + R.SPECIES[q.species].water, 0);
    if (water + R.SPECIES[p.species].water > level.water) return false;
    return !chosen.some(q => q.bed === p.bed &&
      !(p.be < q.start || q.be < p.start));
  }
  function search() {
    const c = counts();
    const unmet = Object.entries(level.requests)
      .find(([w, n]) => c[Number(w)] < n);
    if (!unmet) return true;
    const week = Number(unmet[0]);
    for (const p of candidates) {
      if (week < p.bs || week > p.be || !legal(p)) continue;
      chosen.push(p);
      if (search()) return true;
      chosen.pop();
    }
    return false;
  }
  return search() ? chosen.slice() : null;
}

assert.strictEqual(R.levels.length, 6, "six niveaux");
for (const [i, level] of R.levels.entries()) {
  const solution = oracleSolve(level);
  assert.ok(solution, `niveau ${i + 1} (${level.name}) résoluble (oracle)`);
  // Rejeu gagnant par l'API publique.
  let state = R.start(i);
  for (const p of solution) {
    const out = R.plant(state, p.species, p.bed, p.start);
    assert.strictEqual(out.reason, "planted",
      `niveau ${i + 1} : plantation ${p.species} acceptée`);
    state = out.state;
  }
  assert.ok(R.requestsMet(state), `niveau ${i + 1} : demandes satisfaites`);
  assert.strictEqual(R.check(state).reason, "won",
    `niveau ${i + 1} : validation gagnante`);
  // L'oracle du moteur trouve aussi une solution depuis zéro.
  const completion = R.solveFrom(R.start(i));
  assert.ok(completion && completion.length,
    `niveau ${i + 1} : solveFrom trouve un complément`);
  // Suivre les indices gagne.
  let guided = R.start(i), guard = 0;
  while (!R.requestsMet(guided) && guard++ < 30) {
    const h = R.hint(guided);
    assert.ok(h && h.type === "plant",
      `niveau ${i + 1} : indice de plantation`);
    guided = R.plant(guided, h.species, h.bed, h.start).state;
  }
  assert.strictEqual(R.check(guided).reason, "won",
    `niveau ${i + 1} : indices gagnants`);
}

// Refus : lumière, chevauchement, graines, eau, calendrier.
{
  let s = R.start(0);
  // Tulipe plantée semaine 1 : floraison semaines 3-4, lumière 2-2 OK ;
  // plantée semaine 4 : floraison 6-7, lumière 3-3 OK ; semaine 5 :
  // floraison 7-8 hors calendrier (8 semaines, indices 0..7).
  assert.strictEqual(R.plant(s, "tulipe", 0, 5).why, "calendar");
  // Perce-neige plantée semaine 4 : floraison 5-6, lumière 3-3,
  // hors fenêtre 1-2.
  assert.strictEqual(R.plant(s, "perce", 0, 4).why, "light");
  s = R.plant(s, "perce", 0, 0).state;
  assert.strictEqual(R.plant(s, "tulipe", 0, 1).why, "overlap");
  s = R.plant(s, "perce", 1, 0).state;
  assert.strictEqual(R.plant(s, "perce", 1, 0).why, "seed");
  // Eau : niveau 1, budget 5 ; deux perce (1+1) + tulipe (2) = 4,
  // une deuxième tulipe (2) dépasserait.
  s = R.plant(s, "tulipe", 0, 3).state;
  assert.strictEqual(R.usedWater(s), 4);
  assert.strictEqual(R.plant(s, "tulipe", 1, 3).why, "water");
  // Retrait et annulation.
  const removed = R.removeAt(s, 0, 1);
  assert.strictEqual(removed.reason, "removed");
  assert.strictEqual(removed.state.plantings.length, 2);
  const undone = R.undo(removed.state);
  assert.strictEqual(undone.plantings.length, 3);
  assert.strictEqual(R.removeAt(s, 1, 7).reason, "refused");
}
// Défaite : trois validations ratées, puis annulation rouvre.
{
  let s = R.start(0);
  assert.strictEqual(R.check(s).reason, "wrong");
  s = R.check(s).state;
  s = R.check(s).state;
  const lost = R.check(s);
  assert.strictEqual(lost.reason, "lost");
  assert.strictEqual(R.plant(lost.state, "perce", 0, 0).why, "finished");
}
// Indice de retrait quand le plan est impossible.
{
  let s = R.start(0);
  // Gaspiller l'eau : deux tulipes tardives bloquent le budget.
  s = R.plant(s, "tulipe", 0, 3).state;
  s = R.plant(s, "tulipe", 1, 3).state;
  const h = R.hint(s);
  assert.ok(h && (h.type === "remove" || h.type === "plant"),
    "indice donné sur plan contraint");
}
// Manifeste scellé et règles courtes.
{
  const dir = path.join(__dirname, "..", "studio", "games",
                        "jardin-des-saisons");
  const manifest = JSON.parse(
    fs.readFileSync(path.join(dir, "manifest.json"), "utf8"));
  assert.strictEqual(manifest.slug, "jardin-des-saisons");
  for (const rule of manifest.rules)
    assert.ok(rule.length <= 200, "règle du manifeste ≤ 200 caractères");
  for (const [file, hash] of Object.entries(manifest.files)) {
    const actual = crypto.createHash("sha256")
      .update(fs.readFileSync(path.join(dir, file))).digest("hex");
    assert.strictEqual(actual, hash, `empreinte ${file}`);
  }
  const css = fs.readFileSync(path.join(dir, "style.css"), "utf8");
  assert.ok(/min-height:44px/.test(css), "cibles tactiles ≥44px");
  assert.ok(!/transform:scale/.test(css),
    "aucun scale sur les cibles pendant les animations");
  const html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
  assert.ok(!/https?:\/\//.test(html), "aucune ressource externe");
  // HOLD visuel Dot (2026-12-27) : commandes avant l'annonce,
  // donc #info (six lignes à 320 px en défaite récupérable) ne
  // déplace jamais les boutons ; slot Suivant toujours présent ;
  // goal réservé par paliers ; gamebar figée (budget nowrap,
  // select rétrécissable sans débordement).
  assert.ok(html.indexOf('class="controls"') <
            html.indexOf('id="info"'),
    "commandes avant annonce #info");
  assert.ok(/id="next" disabled>Suivant</.test(html) &&
            !/id="next"[^>]*hidden/.test(html),
    "slot Suivant réservé, jamais masqué");
  assert.ok(/role="status" aria-live="polite"/.test(html),
    "annonce aria-live conservée");
  for (const reserve of ["min-height:4.35em", "min-height:5.8em",
                         "min-height:7.25em", "min-height:8.7em"])
    assert.ok(css.includes(reserve), `réserve goal ${reserve}`);
  assert.ok(/\.budget small\{[^}]*white-space:nowrap/.test(css),
    "récupération gamebar sur une ligne");
  assert.ok(/\.level-label select\{min-width:0\}/.test(css),
    "select niveau rétrécissable");
}
// Régressions QA Dot (2026-12-27).
{
  // Récupération unique : annuler après la première défaite rouvre
  // une fois (compteur borné, une validation restante, flag
  // consommé) ; l'échec suivant est définitif.
  let s = R.start(0);
  assert.strictEqual(s.recoveryUsed, false, "récupération dispo au départ");
  s = R.plant(s, "perce", 0, 0).state;
  s = R.check(s).state; s = R.check(s).state;
  const lost = R.check(s).state;
  assert.strictEqual(lost.status, "lost");
  assert.strictEqual(lost.checks, 3);
  assert.strictEqual(R.canUndo(lost), true, "récupération possible");
  assert.strictEqual(R.isTerminal(lost), false, "pas encore terminal");
  const reopened = R.undo(lost);
  assert.strictEqual(reopened.status, "playing");
  assert.strictEqual(reopened.checks, R.MAX_CHECKS - 1);
  assert.strictEqual(reopened.recoveryUsed, true, "flag consommé");
  assert.ok(R.MAX_CHECKS - reopened.checks >= 0, "jamais de -1 affiché");
  const relost = R.check(reopened).state;
  assert.strictEqual(relost.status, "lost");
  assert.strictEqual(R.canUndo(relost), false, "plus de récupération");
  assert.strictEqual(R.isTerminal(relost), true, "défaite définitive");
  assert.strictEqual(R.undo(relost), relost,
    "undo sans effet après défaite définitive");
  // Recommencer (start) rend la récupération.
  assert.strictEqual(R.start(0).recoveryUsed, false);
}
{
  // Cycle oracle rejoué 10 fois : planter -> 3e échec -> annuler
  // -> même plantation -> échec. Il ne doit plus boucler : après
  // la récupération unique, l'état reste identique et définitif.
  let s = R.start(0);
  s = R.plant(s, "perce", 0, 0).state;
  s = R.check(s).state; s = R.check(s).state;
  s = R.check(s).state;
  assert.strictEqual(s.status, "lost", "3e échec initial");
  let definitive = null;
  for (let i = 1; i <= 10; i++) {
    const undone = R.undo(s);
    if (i === 1) {
      assert.strictEqual(undone.status, "playing",
        "1re annulation : récupération unique");
      assert.strictEqual(undone.checks, R.MAX_CHECKS - 1);
      assert.strictEqual(undone.plantings.length, 0);
      const replanted = R.plant(undone, "perce", 0, 0);
      assert.strictEqual(replanted.reason, "planted",
        "même plantation rejouée");
      s = R.check(replanted.state).state;
      assert.strictEqual(s.status, "lost", "échec après récupération");
      assert.strictEqual(s.checks, R.MAX_CHECKS);
      definitive = JSON.stringify(s);
    } else {
      assert.strictEqual(undone, s,
        `cycle ${i} : annuler sans effet, état identique`);
      assert.strictEqual(R.plant(s, "perce", 0, 0).why, "finished",
        `cycle ${i} : planter refusé`);
      assert.strictEqual(R.check(s).reason, "refused",
        `cycle ${i} : valider refusé`);
      assert.strictEqual(JSON.stringify(s), definitive,
        `cycle ${i} : état définitif inchangé`);
      assert.strictEqual(s.recoveryUsed, true,
        `cycle ${i} : flag jamais réinitialisé`);
    }
  }
}
{
  // Un undo ordinaire ne réinitialise pas le flag consommé.
  let s = R.start(0);
  s = R.plant(s, "perce", 0, 0).state;
  s = R.check(s).state; s = R.check(s).state; s = R.check(s).state;
  s = R.undo(s); // récupération consommée, checks = 2
  s = R.plant(s, "perce", 0, 0).state;
  s = R.plant(s, "perce", 1, 0).state;
  s = R.undo(s); // undo ordinaire en partie
  assert.strictEqual(s.status, "playing");
  assert.strictEqual(s.checks, R.MAX_CHECKS - 1,
    "undo ordinaire : compteur inchangé");
  assert.strictEqual(s.recoveryUsed, true,
    "undo ordinaire : flag toujours consommé");
  s = R.undo(s);
  assert.strictEqual(s.recoveryUsed, true);
  s = R.plant(s, "perce", 0, 0).state;
  const lost = R.check(s).state;
  assert.strictEqual(lost.status, "lost");
  assert.strictEqual(R.undo(lost), lost,
    "défaite définitive malgré les undo ordinaires");
}
{
  // Victoire terminale : undo sans effet. Défaite sans coup à
  // annuler : définitive aussi.
  const solution = oracleSolve(R.levels[0]);
  let s = R.start(0);
  for (const p of solution) s = R.plant(s, p.species, p.bed, p.start).state;
  const won = R.check(s).state;
  assert.strictEqual(won.status, "won");
  assert.strictEqual(R.canUndo(won), false, "pas d'undo après victoire");
  assert.strictEqual(R.isTerminal(won), true);
  assert.strictEqual(R.undo(won), won, "undo sans effet après victoire");
  let empty = R.start(0);
  empty = R.check(empty).state; empty = R.check(empty).state;
  empty = R.check(empty).state;
  assert.strictEqual(empty.status, "lost");
  assert.strictEqual(R.canUndo(empty), false,
    "aucun coup à annuler : pas de récupération");
  assert.strictEqual(R.isTerminal(empty), true);
  assert.strictEqual(R.undo(empty), empty);
}
{
  // Espèces inconnues / prototype rejetées (own-property).
  for (const bad of ["constructor", "toString", "__proto__", "rose", ""])
    assert.strictEqual(R.plant(R.start(0), bad, 0, 0).why, "species",
      `espèce rejetée : ${bad}`);
  // Invariants de style : pas d'emoji, pas de transform déplaçant.
  // Les comportements (focus, contrôles désactivés, annonces,
  // clavier terminal, labels courts) sont couverts par les vrais
  // tests DOM de jardin_des_saisons_dom.cjs, pas par des chaînes.
  const dir2 = path.join(__dirname, "..", "studio", "games",
                         "jardin-des-saisons");
  const game = fs.readFileSync(path.join(dir2, "game.js"), "utf8");
  const css2 = fs.readFileSync(path.join(dir2, "style.css"), "utf8");
  assert.ok(!/[\u{1F300}-\u{1FAFF}]/u.test(game), "aucun emoji dans le jeu");
  assert.ok(!/(^|[;{])\s*transform\s*:/.test(css2), "aucun transform déplaçant");
}
console.log("jardin_des_saisons_logic: OK (6 niveaux résolubles, " +
            "rejeux gagnants, indices, refus, récupération unique " +
            "cycle x10, terminal, manifeste)");
