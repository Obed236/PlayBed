"use strict";
// Interface Golf des cartes : solo contre le robot ou duel local
// à tour de rôle. Toute la logique vit dans rules.js (GolfCartes).
(function () {
  const R = window.GolfCartes;
  const $ = (id) => document.getElementById(id);
  let mode = "solo";
  let state = null;
  let totals = [0, 0];
  let botTimer = null;
  // Après une pioche, deux actions possibles : échanger, ou
  // défausser et dévoiler. Le bouton d'action bascule le mode ;
  // l'échange reste le mode par défaut à chaque tour.
  let actionMode = "exchange";
  let modeButton = null;
  function refreshModeButton() {
    if (!modeButton) return;
    modeButton.textContent = actionMode === "exchange"
      ? "Action : échanger (toucher pour défausser et dévoiler)"
      : "Action : défausser et dévoiler (toucher pour échanger)";
    modeButton.setAttribute("aria-pressed",
      String(actionMode === "reveal"));
  }

  const names = () => mode === "solo" ? ["Vous", "Robot"]
    : ["Joueur 1", "Joueur 2"];
  const isBotTurn = () => mode === "solo" && state && !state.over &&
    state.current === 1;

  function newRound() {
    clearTimeout(botTimer);
    state = R.createGame({ names: names() });
    render();
    maybeBot();
  }

  function cardLabel(slot, index) {
    const pos = "colonne " + (index % 3 + 1) + ", rangée " +
      (Math.floor(index / 3) + 1);
    if (!slot.faceUp) return "Carte cachée, " + pos;
    return R.cardName(slot.card) + ", valeur " +
      R.cardValue(slot.card) + ", " + pos;
  }
  function pairedIndexes(player) {
    const out = new Set();
    for (let col = 0; col < 3; col++) {
      const a = player.grid[col], b = player.grid[col + 3];
      if (a.faceUp && b.faceUp && a.card.rank === b.card.rank) {
        out.add(col); out.add(col + 3);
      }
    }
    return out;
  }
  function humanCanActOn(playerIndex) {
    return state && !state.over && state.current === playerIndex &&
      !isBotTurn();
  }

  function renderGrid(playerIndex) {
    const player = state.players[playerIndex];
    const grid = $("grid-" + playerIndex);
    grid.innerHTML = "";
    const paired = pairedIndexes(player);
    player.grid.forEach((slot, index) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "card" + (slot.faceUp ? "" : " face-down") +
        (slot.faceUp && (slot.card.suit === 1 || slot.card.suit === 2)
          ? " red" : "") + (paired.has(index) ? " paired" : "");
      btn.setAttribute("aria-label", cardLabel(slot, index));
      btn.dataset.index = index;
      if (slot.faceUp) {
        const rank = R.RANKS[slot.card.rank - 1];
        const sign = R.SUIT_SIGNS[slot.card.suit];
        btn.innerHTML =
          '<span class="corner">' + rank + "<br>" + sign + "</span>" +
          '<span class="value">' + R.cardValue(slot.card) + "</span>" +
          '<span class="pip" aria-hidden="true">' + sign + "</span>" +
          '<span class="corner bottom" aria-hidden="true">' + rank +
          "<br>" + sign + "</span>";
      } else {
        btn.innerHTML = '<span class="back-mark" aria-hidden="true">⛳</span>';
      }
      const playable = humanCanActOn(playerIndex) && (
        (state.phase === "setup" && !slot.faceUp) ||
        state.phase === "act");
      btn.disabled = !playable;
      if (playable) btn.classList.add("playable");
      btn.addEventListener("click", () => onCard(playerIndex, index));
      btn.addEventListener("keydown", (event) =>
        onGridKey(event, playerIndex, index));
      grid.appendChild(btn);
    });
    $("name-" + playerIndex).textContent = player.name +
      (state.current === playerIndex && !state.over ? " — à jouer" : "");
    $("player-" + playerIndex).classList.toggle("active",
      state.current === playerIndex && !state.over);
    const hidden = R.hiddenIndexes(player).length;
    $("score-" + playerIndex).textContent = state.over
      ? "Score de la manche : " + R.scoreGrid(player, true)
      : "Score dévoilé : " + R.scoreGrid(player, false) +
        " · " + hidden + " carte" + (hidden > 1 ? "s" : "") + " cachée" +
        (hidden > 1 ? "s" : "");
  }

  function renderPiles() {
    $("deck-count").textContent = state.deck.length;
    const top = state.discard[state.discard.length - 1];
    const dc = $("discard-card");
    if (top) {
      dc.textContent = R.RANKS[top.rank - 1] + " " + R.SUIT_SIGNS[top.suit] +
        " (" + R.cardValue(top) + ")";
      dc.className = (top.suit === 1 || top.suit === 2) ? "red" : "";
      $("discard").setAttribute("aria-label",
        "Prendre la défausse : " + R.cardName(top) + ", valeur " +
        R.cardValue(top));
    } else {
      dc.textContent = "—"; dc.className = "";
    }
    const canDraw = state.phase === "draw" && !isBotTurn() && !state.over;
    $("deck").disabled = !canDraw;
    $("discard").disabled = !canDraw || !top;
    $("deck").classList.toggle("playable", canDraw);
    $("discard").classList.toggle("playable", canDraw && !!top);
    const drawn = $("drawn");
    if (state.drawn) {
      const c = state.drawn;
      drawn.innerHTML = '<div class="card' +
        ((c.suit === 1 || c.suit === 2) ? " red" : "") +
        '" role="img" aria-label="Carte en main : ' + R.cardName(c) +
        ', valeur ' + R.cardValue(c) + '">' +
        '<span class="corner">' + R.RANKS[c.rank - 1] + "<br>" +
        R.SUIT_SIGNS[c.suit] + "</span>" +
        '<span class="value">' + R.cardValue(c) + "</span>" +
        '<span class="pip" aria-hidden="true">' + R.SUIT_SIGNS[c.suit] +
        "</span></div>";
    } else {
      drawn.textContent = state.over ? "Manche terminée" : "";
    }
  }

  function message() {
    const current = state.players[state.current].name;
    if (state.over) {
      const { scores, winners } = R.standings(state);
      const detail = state.players.map((p, i) =>
        p.name + " : " + scores[i]).join(" · ");
      if (winners.length > 1) return "Égalité ! " + detail + ".";
      const w = state.players[winners[0]].name;
      return (mode === "solo"
        ? (winners[0] === 0 ? "Vous gagnez la manche ! "
                            : "Le robot gagne la manche. ")
        : w + " gagne la manche ! ") + detail + ".";
    }
    if (isBotTurn()) return "Le robot joue…";
    if (state.phase === "setup")
      return current + " : dévoile " + state.setupLeft +
        " carte" + (state.setupLeft > 1 ? "s" : "") + " de ta grille.";
    if (state.phase === "draw") {
      const final = state.finisher !== null
        ? "Dernier tour ! " : "";
      return final + current + " : pioche ou prends la défausse.";
    }
    if (state.drawnFrom === "discard")
      return current + " : échange la carte prise avec une carte " +
        "de ta grille.";
    return current + " : échange la carte piochée avec une carte de " +
      "ta grille, ou touche une carte cachée pour la dévoiler et " +
      "défausser la carte piochée.";
  }

  function render() {
    renderGrid(0); renderGrid(1); renderPiles();
    $("info").textContent = message();
    $("total-0").textContent = names()[0] + " : " + totals[0];
    $("total-1").textContent = names()[1] + " : " + totals[1];
    refreshModeButton();
  }

  function afterAction() {
    if (state.over) {
      const { scores } = R.standings(state);
      totals = [totals[0] + scores[0], totals[1] + scores[1]];
    }
    render();
    maybeBot();
  }
  function maybeBot() {
    if (!isBotTurn()) return;
    botTimer = setTimeout(() => {
      if (!isBotTurn()) return;
      R.botPlayTurn(state);
      afterAction();
    }, 650);
  }

  function onCard(playerIndex, index) {
    if (!humanCanActOn(playerIndex)) return;
    try {
      if (state.phase === "setup") R.setupFlip(state, index);
      else if (state.phase === "act") {
        const slot = state.players[playerIndex].grid[index];
        if (actionMode === "reveal" && state.drawnFrom === "deck") {
          if (slot.faceUp) {
            $("info").textContent =
              "Choisis une carte cachée à dévoiler, ou repasse " +
              "en mode échange.";
            return;
          }
          R.discardAndReveal(state, index);
        } else {
          R.exchange(state, index);
        }
        actionMode = "exchange";
      } else return;
    } catch (error) {
      $("info").textContent = error.message;
      return;
    }
    afterAction();
  }

  function onGridKey(event, playerIndex, index) {
    const moves = { ArrowLeft: -1, ArrowRight: 1,
                    ArrowUp: -3, ArrowDown: 3 };
    if (!(event.key in moves)) return;
    const next = index + moves[event.key];
    if (next < 0 || next > 5) return;
    if (Math.abs(moves[event.key]) === 1 &&
        Math.floor(next / 3) !== Math.floor(index / 3)) return;
    event.preventDefault();
    const target = $("grid-" + playerIndex)
      .querySelector('[data-index="' + next + '"]');
    if (target) target.focus();
  }

  $("deck").addEventListener("click", () => {
    if (state.phase !== "draw" || isBotTurn()) return;
    actionMode = "exchange";
    R.drawFrom(state, "deck");
    afterAction();
  });
  $("discard").addEventListener("click", () => {
    if (state.phase !== "draw" || isBotTurn()) return;
    actionMode = "exchange";
    R.drawFrom(state, "discard");
    afterAction();
  });
  modeButton = document.createElement("button");
  modeButton.type = "button";
  modeButton.id = "action-mode";
  modeButton.addEventListener("click", () => {
    actionMode = actionMode === "exchange" ? "reveal" : "exchange";
    refreshModeButton();
  });
  document.querySelector(".controls").appendChild(modeButton);

  $("mode").addEventListener("change", (event) => {
    mode = event.target.value;
    totals = [0, 0];
    newRound();
  });
  $("new-round").addEventListener("click", newRound);
  $("reset-totals").addEventListener("click", () => {
    totals = [0, 0]; render();
  });

  newRound();
})();
