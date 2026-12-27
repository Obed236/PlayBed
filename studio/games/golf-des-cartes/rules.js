(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.GolfCartes = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Golf des cartes : variante six cartes du golf de cartes.
  // Chaque joueur a une grille 2 x 3 (deux rangées de trois,
  // trois colonnes). On dévoile deux cartes au départ, puis à
  // chaque tour on pioche ou on prend la défausse, on échange
  // avec une carte de sa grille, ou on défausse la carte piochée
  // et on dévoile une carte cachée. Score minimal : la paire
  // verticale de même valeur s'annule. Aucun argent en jeu.
  const RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10",
                 "V", "D", "R"];
  const SUITS = ["pique", "cœur", "carreau", "trèfle"];
  const SUIT_SIGNS = ["♠", "♥", "♦", "♣"];
  // Espérance d'une carte inconnue, pour le robot.
  // Valeurs 1, -2, 3 a 10, 10, 10, 0 : total 71 sur 13 rangs.
  const HIDDEN_EV = 71 / 13;
  // Borne dure : 48 tours au total (24 par joueur), meme si la
  // defausse est reprise sans fin et que la pioche ne baisse pas.
  const MAX_TURNS = 48;

  function cardValue(card) {
    if (card.rank === 13) return 0;   // Roi
    if (card.rank === 1) return 1;    // As
    if (card.rank === 2) return -2;   // le 2 est un bonus
    if (card.rank >= 11) return 10;   // Valet, Dame
    return card.rank;
  }
  function cardName(card) {
    const names = { 1: "As", 11: "Valet", 12: "Dame", 13: "Roi" };
    return (names[card.rank] || String(card.rank)) + " de " +
      SUITS[card.suit];
  }
  function makeDeck() {
    const deck = [];
    for (let suit = 0; suit < 4; suit++)
      for (let rank = 1; rank <= 13; rank++) deck.push({ rank, suit });
    return deck;
  }
  // Générateur déterministe (mulberry32) : parties reproductibles
  // en test, graine aléatoire en jeu réel.
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function shuffle(deck, rand) {
    const out = deck.slice();
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }

  // options : { seed, deck (ordre imposé, pour les tests),
  //             names: [nom0, nom1], firstPlayer: 0 ou 1 }
  // Le premier joueur dévoile en premier et ouvre la manche ;
  // l'interface alterne ce rôle d'une manche à l'autre.
  function createGame(options) {
    const opts = options || {};
    const rand = rng(opts.seed == null
      ? Math.floor(Math.random() * 2 ** 31) : opts.seed);
    const deck = opts.deck ? opts.deck.slice()
      : shuffle(makeDeck(), rand);
    const names = opts.names || ["Joueur 1", "Joueur 2"];
    const players = names.map((name) => ({ name, grid: [] }));
    for (let i = 0; i < 6; i++)
      for (const p of players)
        p.grid.push({ card: deck.pop(), faceUp: false });
    const firstPlayer = opts.firstPlayer === 1 ? 1 : 0;
    const state = {
      players, deck, discard: [deck.pop()],
      firstPlayer, current: firstPlayer,
      phase: "setup", setupLeft: 2,
      drawn: null, drawnFrom: null,
      finisher: null, finalLeft: 0, turns: 0, over: false,
      endReason: null, rand
    };
    return state;
  }

  function hiddenIndexes(player) {
    const out = [];
    player.grid.forEach((slot, i) => { if (!slot.faceUp) out.push(i); });
    return out;
  }
  function allFaceUp(player) { return hiddenIndexes(player).length === 0; }

  // Score d'une grille. final=true : toutes les cartes comptent
  // (fin de manche, tout est dévoilé). Sinon seules les cartes
  // dévoilées comptent. Une paire verticale (même colonne,
  // même valeur) s'annule : 0 pour les deux cartes.
  function scoreGrid(player, final) {
    let total = 0;
    for (let col = 0; col < 3; col++) {
      const top = player.grid[col], bottom = player.grid[col + 3];
      const pair = top.card.rank === bottom.card.rank &&
        (final || (top.faceUp && bottom.faceUp));
      if (pair) continue;
      if (final || top.faceUp) total += cardValue(top.card);
      if (final || bottom.faceUp) total += cardValue(bottom.card);
    }
    return total;
  }
  // Estimation pour le robot : cartes cachées à l'espérance,
  // paires connues annulées, paire possible avec une carte
  // dévoilée de même valeur prise en compte partiellement.
  function estimateGrid(player) {
    let total = 0;
    for (let col = 0; col < 3; col++) {
      const top = player.grid[col], bottom = player.grid[col + 3];
      if (top.faceUp && bottom.faceUp) {
        if (top.card.rank !== bottom.card.rank)
          total += cardValue(top.card) + cardValue(bottom.card);
      } else if (!top.faceUp && !bottom.faceUp) {
        total += 2 * HIDDEN_EV - 0.8; // chance de paire
      } else {
        const known = top.faceUp ? top : bottom;
        total += cardValue(known.card) + HIDDEN_EV -
          (known.card.rank === 2 ? 0 : 0.5);
      }
    }
    return total;
  }

  function fail(message) { throw new Error(message); }

  function setupFlip(state, index) {
    if (state.phase !== "setup") fail("Dévoilement initial terminé.");
    const player = state.players[state.current];
    const slot = player.grid[index];
    if (!slot || slot.faceUp) fail("Carte déjà dévoilée.");
    slot.faceUp = true;
    state.setupLeft--;
    if (state.setupLeft === 0) {
      if (state.current === state.firstPlayer) {
        state.current = 1 - state.firstPlayer; state.setupLeft = 2;
      } else {
        state.current = state.firstPlayer; state.phase = "draw";
      }
    }
    return state;
  }

  function drawFrom(state, source) {
    if (state.phase !== "draw") fail("Ce n'est pas le moment de piocher.");
    if (source === "discard") {
      if (!state.discard.length) fail("Défausse vide.");
      state.drawn = state.discard.pop();
    } else if (source === "deck") {
      if (!state.deck.length) {
        // Pendant le dernier tour, la pioche vide ne termine pas
        // la manche : le joueur doit prendre la défausse.
        if (state.finisher !== null)
          fail("Pioche épuisée : prends la défausse pour ton dernier tour.");
        endRound(state, "pioche-epuisee"); return state;
      }
      state.drawn = state.deck.pop();
    } else fail("Source inconnue.");
    state.drawnFrom = source;
    state.phase = "act";
    return state;
  }

  // Fin de manche, priorité explicite, sans contradiction :
  // - si le dernier tour est aussi le 48e, il est joué et la
  //   raison est "dernier-tour" ;
  // - si le finisseur termine au 48e tour, la limite s'applique
  //   aussitôt, raison "limite-tours", sans tour supplémentaire ;
  // - sinon, tout dévoilé donne exactement un dernier tour à
  //   l'autre (pioche vide : il prend la défausse) ;
  // - sans finisseur, pioche épuisée : fin immédiate.
  function endTurn(state) {
    state.drawn = null; state.drawnFrom = null; state.turns++;
    const player = state.players[state.current];
    if (state.finisher === null && allFaceUp(player)) {
      state.finisher = state.current;
      state.finalLeft = state.players.length - 1;
    } else if (state.finisher !== null && state.current !== state.finisher) {
      state.finalLeft--;
      if (state.finalLeft <= 0) { endRound(state, "dernier-tour"); return; }
    }
    if (state.turns >= MAX_TURNS) { endRound(state, "limite-tours"); return; }
    if (state.deck.length === 0 && state.finisher === null) {
      endRound(state, "pioche-epuisee"); return;
    }
    state.current = (state.current + 1) % state.players.length;
    state.phase = "draw";
  }
  function endRound(state, reason) {
    state.over = true; state.phase = "over";
    state.endReason = reason || state.endReason;
    state.drawn = null; state.drawnFrom = null;
    for (const p of state.players)
      for (const slot of p.grid) slot.faceUp = true;
  }

  function exchange(state, index) {
    if (state.phase !== "act") fail("Pioche d'abord une carte.");
    const player = state.players[state.current];
    const slot = player.grid[index];
    if (!slot) fail("Emplacement inconnu.");
    const replaced = slot.card;
    slot.card = state.drawn; slot.faceUp = true;
    state.discard.push(replaced);
    endTurn(state);
    return state;
  }
  // Défausser la carte piochée (pioche uniquement) et dévoiler
  // une de ses cartes cachées.
  function discardAndReveal(state, index) {
    if (state.phase !== "act") fail("Pioche d'abord une carte.");
    if (state.drawnFrom !== "deck")
      fail("Une carte prise à la défausse doit être échangée.");
    const player = state.players[state.current];
    const slot = player.grid[index];
    if (!slot || slot.faceUp) fail("Choisis une carte cachée à dévoiler.");
    state.discard.push(state.drawn);
    slot.faceUp = true;
    endTurn(state);
    return state;
  }

  function standings(state) {
    const scores = state.players.map((p) => scoreGrid(p, true));
    const best = Math.min(...scores);
    return {
      scores,
      winners: scores.map((s, i) => (s === best ? i : -1))
        .filter((i) => i >= 0)
    };
  }

  // --- Robot : heuristique simple, évalue chaque action légale
  // par l'estimation de sa grille après le coup. ---
  function botSetup(state) {
    const player = state.players[state.current];
    const hidden = hiddenIndexes(player);
    // Dévoile deux cartes de colonnes différentes.
    const first = hidden[Math.floor(state.rand() * hidden.length)];
    setupFlip(state, first);
    const rest = hiddenIndexes(player)
      .filter((i) => i % 3 !== first % 3);
    setupFlip(state, rest[Math.floor(state.rand() * rest.length)]);
  }
  function botDecideDraw(state) {
    // Pioche épuisée (dernier tour compris) : la défausse est la
    // seule source légale, jamais un tirage dans le vide.
    if (state.deck.length === 0) return "discard";
    const player = state.players[state.current];
    const top = state.discard[state.discard.length - 1];
    if (!top) return "deck";
    // Prendre la défausse si elle complète une paire verticale
    // connue, ou si elle vaut nettement moins que l'espérance.
    const completesPair = player.grid.some((slot, i) =>
      slot.faceUp && slot.card.rank === top.rank &&
      !player.grid[i < 3 ? i + 3 : i - 3].faceUp);
    if (completesPair) return "discard";
    if (cardValue(top) <= 2) return "discard";
    if (cardValue(top) <= 4 && hiddenIndexes(player).length >= 3)
      return "discard";
    return "deck";
  }
  function clonePlayer(player) {
    return { name: player.name,
      grid: player.grid.map((s) => ({ card: s.card, faceUp: s.faceUp })) };
  }
  function botDecideAction(state) {
    const player = state.players[state.current];
    let best = null;
    const consider = (action, index, estimate) => {
      if (!best || estimate < best.estimate)
        best = { action, index, estimate };
    };
    for (let i = 0; i < 6; i++) {
      const copy = clonePlayer(player);
      copy.grid[i] = { card: state.drawn, faceUp: true };
      consider("exchange", i, estimateGrid(copy));
    }
    if (state.drawnFrom === "deck") {
      // Informations connues seulement : on ne retourne jamais la
      // carte cachée pour l'évaluer. L'estimation reste celle de
      // la grille actuelle (cartes cachées à HIDDEN_EV), avec un
      // bonus d'avancement, un bonus si la carte d'en face est
      // dévoilée (chance de paire lisible publiquement) et un
      // bonus si la carte défaussée est mauvaise pour l'autre.
      const base = estimateGrid(player);
      for (const i of hiddenIndexes(player)) {
        const opposite = player.grid[i < 3 ? i + 3 : i - 3];
        consider("discardReveal", i,
          base - 0.35 - (opposite.faceUp ? 0.2 : 0) -
          (cardValue(state.drawn) >= 9 ? 0.15 : 0));
      }
    }
    return best;
  }
  function botPlayTurn(state) {
    if (state.phase === "setup") { botSetup(state); return state; }
    if (state.phase !== "draw") fail("Tour du robot impossible ici.");
    drawFrom(state, botDecideDraw(state));
    if (state.over) return state;
    const move = botDecideAction(state);
    if (move.action === "exchange") exchange(state, move.index);
    else discardAndReveal(state, move.index);
    return state;
  }

  return {
    RANKS, SUITS, SUIT_SIGNS, HIDDEN_EV, MAX_TURNS,
    cardValue, cardName, makeDeck,
    createGame, setupFlip, drawFrom, exchange, discardAndReveal,
    scoreGrid, estimateGrid, standings, hiddenIndexes, allFaceUp,
    botSetup, botDecideDraw, botDecideAction, botPlayTurn
  };
});
