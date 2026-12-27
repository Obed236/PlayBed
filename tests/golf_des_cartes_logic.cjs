"use strict";
// Tests Golf des cartes : distribution, dévoilement initial,
// tours (pioche/défausse, échange, défausse + dévoilement),
// fin de manche (tout dévoilé + dernier tour, pioche épuisée),
// score et paires verticales, robot qui termine ses parties.
const assert = require("node:assert");
const R = require("../studio/games/golf-des-cartes/rules.js");

const C = (rank, suit) => ({ rank, suit: suit || 0 });

// Barème
assert.strictEqual(R.cardValue(C(13)), 0, "Roi = 0");
assert.strictEqual(R.cardValue(C(1)), 1, "As = 1");
assert.strictEqual(R.cardValue(C(2)), -2, "2 = -2");
assert.strictEqual(R.cardValue(C(11)), 10, "Valet = 10");
assert.strictEqual(R.cardValue(C(12)), 10, "Dame = 10");
assert.strictEqual(R.cardValue(C(7)), 7);
assert.strictEqual(R.cardValue(C(10)), 10);

// Distribution : 6 cartes chacun, 1 défausse, 39 en pioche,
// 52 cartes distinctes au total.
{
  const s = R.createGame({ seed: 42 });
  assert.strictEqual(s.players[0].grid.length, 6);
  assert.strictEqual(s.players[1].grid.length, 6);
  assert.strictEqual(s.discard.length, 1);
  assert.strictEqual(s.deck.length, 39);
  const seen = new Set();
  const add = (c) => seen.add(c.rank + "/" + c.suit);
  s.players.forEach((p) => p.grid.forEach((slot) => {
    assert.strictEqual(slot.faceUp, false);
    add(slot.card);
  }));
  s.deck.forEach(add); s.discard.forEach(add);
  assert.strictEqual(seen.size, 52, "52 cartes distinctes");
  assert.strictEqual(s.phase, "setup");
}

// Dévoilement initial : 2 cartes chacun, puis phase de pioche.
{
  const s = R.createGame({ seed: 7 });
  R.setupFlip(s, 0);
  assert.throws(() => R.setupFlip(s, 0), /déjà dévoilée/);
  R.setupFlip(s, 4);
  assert.strictEqual(s.current, 1);
  R.setupFlip(s, 1); R.setupFlip(s, 2);
  assert.strictEqual(s.phase, "draw");
  assert.strictEqual(s.current, 0);
  assert.strictEqual(R.hiddenIndexes(s.players[0]).length, 4);
  assert.strictEqual(R.hiddenIndexes(s.players[1]).length, 4);
}

// Score : paires verticales annulées, score dévoilé partiel.
{
  const player = { name: "T", grid: [
    { card: C(9, 0), faceUp: true }, { card: C(13, 1), faceUp: true },
    { card: C(2, 2), faceUp: true },
    { card: C(9, 3), faceUp: true }, { card: C(5, 0), faceUp: true },
    { card: C(12, 1), faceUp: false }
  ] };
  // Colonne 1 : paire de 9 annulée. Colonne 2 : 0 + 5.
  // Colonne 3 : -2 dévoilé, Dame cachée non comptée.
  assert.strictEqual(R.scoreGrid(player, false), 3);
  // Final : -2 + 10 dans la colonne 3.
  assert.strictEqual(R.scoreGrid(player, true), 13);
  // Paire de 2 : annulée (0), pas -4.
  const twos = { name: "T", grid: [
    { card: C(2, 0), faceUp: true }, { card: C(3, 0), faceUp: true },
    { card: C(4, 0), faceUp: true }, { card: C(2, 1), faceUp: true },
    { card: C(3, 1), faceUp: true }, { card: C(4, 1), faceUp: true }
  ] };
  assert.strictEqual(R.scoreGrid(twos, true), 0);
}

// Tour complet imposé : pioche, échange, défausse + dévoilement,
// refus (défausse prise non défaussable, double pioche).
{
  // Paquet imposé : createGame distribue depuis la fin du tableau.
  const deck = R.makeDeck();
  const s = R.createGame({ deck, seed: 1 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  const discardTop = s.discard[s.discard.length - 1];
  R.drawFrom(s, "discard");
  assert.deepStrictEqual(s.drawn, discardTop);
  assert.throws(() => R.discardAndReveal(s, 2),
    /doit être échangée/);
  assert.throws(() => R.drawFrom(s, "deck"));
  const replaced = s.players[0].grid[2].card;
  R.exchange(s, 2);
  assert.deepStrictEqual(s.players[0].grid[2].card, discardTop);
  assert.strictEqual(s.players[0].grid[2].faceUp, true);
  assert.deepStrictEqual(s.discard[s.discard.length - 1], replaced);
  assert.strictEqual(s.current, 1, "au joueur 2");
  // Joueur 2 : pioche puis défausse et dévoile.
  R.drawFrom(s, "deck");
  const drawn = s.drawn;
  R.discardAndReveal(s, 3);
  assert.strictEqual(s.players[1].grid[3].faceUp, true);
  assert.deepStrictEqual(s.discard[s.discard.length - 1], drawn);
  assert.strictEqual(s.current, 0);
}

// Fin de manche : tout dévoilé => dernier tour pour l'autre,
// puis tout est dévoilé et les scores sont calculés.
{
  const s = R.createGame({ seed: 99 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  // Le joueur 0 dévoile tout sauf une carte (état forcé).
  s.players[0].grid.forEach((slot, i) => { slot.faceUp = i !== 5; });
  R.drawFrom(s, "deck");
  R.discardAndReveal(s, 5);
  assert.strictEqual(s.finisher, 0);
  assert.strictEqual(s.over, false, "dernier tour pour le joueur 2");
  assert.strictEqual(s.current, 1);
  R.drawFrom(s, "deck");
  R.exchange(s, 0);
  assert.strictEqual(s.over, true);
  assert.ok(s.players.every((p) =>
    p.grid.every((slot) => slot.faceUp)), "tout dévoilé");
  const { scores, winners } = R.standings(s);
  assert.strictEqual(scores[0], R.scoreGrid(s.players[0], true));
  assert.ok(winners.length >= 1);
  assert.throws(() => R.drawFrom(s, "deck"));
}

// Pioche épuisée : la manche se termine.
{
  const s = R.createGame({ seed: 5 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  s.deck.length = 1;
  R.drawFrom(s, "deck");
  R.exchange(s, 0);
  assert.strictEqual(s.over, true, "pioche épuisée = fin de manche");
}

// Robot : termine des parties complètes des deux côtés,
// sans boucle infinie, scores dans des bornes plausibles.
{
  for (let seed = 1; seed <= 60; seed++) {
    const s = R.createGame({ seed });
    let guard = 0;
    while (!s.over && guard++ < 500) {
      if (s.phase === "setup") R.botPlayTurn(s);
      else R.botPlayTurn(s);
    }
    assert.ok(s.over, "partie terminée, graine " + seed);
    assert.ok(s.turns <= 80, "tours bornés : " + s.turns);
    const { scores } = R.standings(s);
    for (const score of scores)
      assert.ok(score >= -12 && score <= 60, "score plausible " + score);
  }
  // Le robot prend une défausse qui complète une paire connue.
  const s = R.createGame({ seed: 3 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  s.players[0].grid[0] = { card: C(8, 0), faceUp: true };
  s.players[0].grid[3] = { card: C(4, 1), faceUp: false };
  s.discard.push(C(8, 2));
  assert.strictEqual(R.botDecideDraw(s), "discard");
  // Et il échange une mauvaise carte dévoilée contre un Roi.
  s.players[0].grid[1] = { card: C(12, 0), faceUp: true };
  R.drawFrom(s, "discard"); // prend le 8
  s.drawn = C(13, 3);
  const move = R.botDecideAction(s);
  assert.strictEqual(move.action, "exchange");
  assert.strictEqual(move.index, 1, "le Roi remplace la Dame");
}

console.log("golf_des_cartes_logic OK");

// --- Corrections HOLD Dot ---
// Espérance exacte d'une carte inconnue.
assert.strictEqual(R.HIDDEN_EV, 71 / 13, "HIDDEN_EV = 71/13");

// Invariance du robot : à informations publiques égales, permuter
// les cartes cachées (les siennes, celles de l'autre, la pioche)
// ne change ni la source choisie ni l'action choisie.
{
  const permuteHidden = (s) => {
    for (const p of s.players) {
      const hidden = p.grid.filter((slot) => !slot.faceUp);
      const cards = hidden.map((slot) => slot.card).reverse();
      hidden.forEach((slot, i) => { slot.card = cards[i]; });
    }
    s.deck.reverse();
  };
  for (let seed = 1; seed <= 200; seed++) {
    const a = R.createGame({ seed });
    R.setupFlip(a, 0); R.setupFlip(a, 4);
    R.setupFlip(a, 1); R.setupFlip(a, 3);
    const b = JSON.parse(JSON.stringify({ ...a, rand: undefined }));
    b.rand = a.rand;
    permuteHidden(b);
    assert.strictEqual(R.botDecideDraw(b), R.botDecideDraw(a),
      "source invariante, graine " + seed);
    for (const from of ["deck", "discard"]) {
      const drawn = { rank: (seed % 13) + 1, suit: seed % 4 };
      a.drawn = { ...drawn }; a.drawnFrom = from; a.phase = "act";
      b.drawn = { ...drawn }; b.drawnFrom = from; b.phase = "act";
      const ma = R.botDecideAction(a), mb = R.botDecideAction(b);
      assert.strictEqual(mb.action, ma.action,
        "action invariante, graine " + seed + " " + from);
      assert.strictEqual(mb.index, ma.index,
        "index invariant, graine " + seed + " " + from);
      assert.strictEqual(mb.estimate, ma.estimate,
        "estimation invariante, graine " + seed + " " + from);
    }
  }
}

// Fin bornée : 200 échanges à la défausse sont impossibles, la
// manche se termine à MAX_TURNS tours.
{
  const s = R.createGame({ seed: 11 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  let guard = 0;
  while (!s.over && guard++ < 200) {
    R.drawFrom(s, "discard");
    R.exchange(s, 0);
  }
  assert.strictEqual(s.over, true, "manche bornée");
  assert.strictEqual(s.turns, R.MAX_TURNS, "48 tours au total");
  assert.strictEqual(s.endReason, "limite-tours");
}

// Dernier tour contre pioche vide : le dernier tour a lieu, via
// la défausse ; piocher dans le vide est refusé sans finir.
{
  const s = R.createGame({ seed: 12 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  s.players[0].grid.forEach((slot, i) => { slot.faceUp = i !== 5; });
  s.deck.length = 1;
  R.drawFrom(s, "deck");
  R.discardAndReveal(s, 5);
  assert.strictEqual(s.finisher, 0);
  assert.strictEqual(s.over, false, "dernier tour malgré pioche vide");
  assert.strictEqual(s.current, 1);
  assert.throws(() => R.drawFrom(s, "deck"), /Pioche épuisée/);
  assert.strictEqual(s.over, false, "refus sans fin de manche");
  R.drawFrom(s, "discard");
  R.exchange(s, 0);
  assert.strictEqual(s.over, true);
  assert.strictEqual(s.endReason, "dernier-tour");
}

// Pioche épuisée sans finisseur : fin immédiate, raison distincte.
{
  const s = R.createGame({ seed: 13 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  s.deck.length = 1;
  R.drawFrom(s, "deck");
  R.exchange(s, 0);
  assert.strictEqual(s.endReason, "pioche-epuisee");
}

// Alternance du premier joueur : dévoilement et ouverture.
{
  const s = R.createGame({ seed: 14, firstPlayer: 1 });
  assert.strictEqual(s.current, 1, "joueur 2 dévoile en premier");
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  assert.strictEqual(s.current, 0);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  assert.strictEqual(s.phase, "draw");
  assert.strictEqual(s.current, 1, "joueur 2 ouvre la manche");
}
console.log("golf_des_cartes_hold OK");

// HOLD 17h51 : robot, pioche vide au dernier tour, défausse forcée.
{
  const s = R.createGame({ seed: 1 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  // 39 pioches légales épuisent la pioche sans finisseur forcé :
  // on simule l'état exact signalé (dernier tour, Dame à la
  // défausse, current = robot).
  s.deck.length = 0;
  s.discard.push({ rank: 12, suit: 1 });
  s.finisher = 0; s.finalLeft = 1; s.current = 1; s.phase = "draw";
  assert.strictEqual(R.botDecideDraw(s), "discard",
    "pioche vide : robot forcé sur la défausse");
  R.botPlayTurn(s);
  assert.strictEqual(s.over, true, "dernier tour robot terminé");
  assert.strictEqual(s.endReason, "dernier-tour");
}
// Priorité cap48 / dernier tour, les deux cas.
{
  // Finisseur au 48e tour : limite aussitôt, pas de tour bonus.
  const s = R.createGame({ seed: 21 });
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  R.setupFlip(s, 0); R.setupFlip(s, 1);
  s.players[0].grid.forEach((slot, i) => { slot.faceUp = i !== 5; });
  s.turns = R.MAX_TURNS - 1;
  R.drawFrom(s, "deck"); R.discardAndReveal(s, 5);
  assert.strictEqual(s.over, true);
  assert.strictEqual(s.endReason, "limite-tours");
  // Dernier tour = 48e tour : joué, raison dernier-tour.
  const t = R.createGame({ seed: 22 });
  R.setupFlip(t, 0); R.setupFlip(t, 1);
  R.setupFlip(t, 0); R.setupFlip(t, 1);
  t.players[0].grid.forEach((slot, i) => { slot.faceUp = i !== 5; });
  t.turns = R.MAX_TURNS - 2;
  R.drawFrom(t, "deck"); R.discardAndReveal(t, 5);
  assert.strictEqual(t.over, false, "dernier tour à jouer");
  R.drawFrom(t, "deck"); R.exchange(t, 0);
  assert.strictEqual(t.turns, R.MAX_TURNS);
  assert.strictEqual(t.endReason, "dernier-tour");
}
console.log("golf_des_cartes_logic HOLD 17h51 OK");

// Reach the three boundary states using only legal moves, without editing
// the deck, ranks, counters, or revealed flags. Check conservation every turn.
function assertConservation(s) {
  const cards = [...s.deck, ...s.discard,
    ...s.players.flatMap(p => p.grid.map(slot => slot.card))];
  if (s.drawn) cards.push(s.drawn);
  assert.strictEqual(cards.length, 52);
  assert.strictEqual(new Set(cards.map(c => c.rank + "/" + c.suit)).size, 52);
}
function freshBoundary() {
  const s = R.createGame({seed: 1});
  for (let i=0;i<2;i++) { R.setupFlip(s,0); R.setupFlip(s,1); }
  assertConservation(s);
  return s;
}
{
  const s=freshBoundary();
  for(let turn=0;turn<39;turn++) {
    assert.strictEqual(s.over,false);
    R.drawFrom(s,"deck");
    const reveal=[0,2,4,38].indexOf(turn);
    if(reveal>=0) R.discardAndReveal(s,2+reveal);
    else R.exchange(s,0);
    assertConservation(s);
  }
  assert.strictEqual(s.deck.length,0);
  assert.strictEqual(s.finisher,0);
  assert.strictEqual(s.current,1);
  assert.strictEqual(s.over,false);
  assert.strictEqual(R.botDecideDraw(s),"discard");
  R.botPlayTurn(s);
  assertConservation(s);
  assert.strictEqual(s.turns,40);
  assert.strictEqual(s.endReason,"dernier-tour");
}
for (const finisher of [0,1]) {
  const s=freshBoundary();
  const revealTurns=finisher===0 ? [0,2,4,46] : [1,3,5,47];
  for(let turn=0;turn<48;turn++) {
    assert.strictEqual(s.over,false);
    R.drawFrom(s,"discard");
    const reveal=revealTurns.indexOf(turn);
    R.exchange(s,reveal>=0 ? reveal+2 : 0);
    assertConservation(s);
  }
  assert.strictEqual(s.over,true);
  assert.strictEqual(s.turns,48);
  assert.strictEqual(s.endReason,finisher===0 ? "dernier-tour" : "limite-tours");
}
console.log("golf_des_cartes legal boundary OK");
