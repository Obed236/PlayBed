(function () {
  "use strict";
  const R = window.SolitaireBilles;
  const $ = id => document.getElementById(id);
  const select = $("scenario"), boardEl = $("board"), info = $("info");
  const remaining = $("remaining"), moves = $("moves"), progress = $("progress");
  const result = $("result"), heading = $("heading"), undoButton = $("undo"), next = $("next"), reset = $("reset");
  R.scenarios.forEach((s, i) => {
    const option = document.createElement("option");
    option.value = i;
    option.textContent = s.name + " (" + (s.pegs ? s.pegs.length : 32) + " billes)";
    select.appendChild(option);
  });
  let state = R.start(), selected = null, focusIndex = null, buttons = new Map();
  function say(text) { info.textContent = text; }
  function coord(i) {
    const size = R.scenarios[state.index].size;
    return "ligne " + (Math.floor(i / size) + 1) + ", colonne " + (i % size + 1);
  }
  function setFocus(index, focus) {
    if (!buttons.has(index)) return;
    focusIndex = index;
    buttons.forEach((button, i) => { button.tabIndex = i === index ? 0 : -1; });
    if (focus) buttons.get(index).focus();
  }
  function makeBoard() {
    const s = R.scenarios[state.index];
    boardEl.className = "board board-" + s.size;
    boardEl.setAttribute("aria-label", "Plateau " + s.name + ", " + s.size + " lignes et colonnes");
    boardEl.replaceChildren();
    buttons = new Map();
    state.board.forEach((v, i) => {
      if (v === -1) {
        const blank = document.createElement("span");
        blank.setAttribute("aria-hidden", "true");
        boardEl.appendChild(blank);
        return;
      }
      const button = document.createElement("button");
      button.type = "button";
      button.className = "hole";
      button.dataset.index = i;
      const peg = document.createElement("span");
      peg.className = "peg";
      peg.setAttribute("aria-hidden", "true");
      button.appendChild(peg);
      button.tabIndex = -1;
      button.addEventListener("focus", () => setFocus(i, false));
      button.addEventListener("click", () => act(i));
      boardEl.appendChild(button);
      buttons.set(i, button);
    });
    const first = R.legalMoves(state)[0];
    setFocus(first ? first.from : s.goal, false);
  }
  function render() {
    const s = R.scenarios[state.index], left = R.count(state.board);
    const targets = new Set(selected === null ? [] : R.legalMoves(state, selected).map(j => j.to));
    select.value = String(state.index);
    remaining.textContent = String(left);
    moves.textContent = String(state.history.length);
    // Progress is decorative; numeric counts are always present in the scoreboard.
    const max = s.pegs ? s.pegs.length - 1 : 31;
    progress.max = max;
    progress.value = state.history.length;
    result.dataset.state = state.status;
    heading.textContent = state.status === "won" ? "Plateau réussi" : state.status === "lost" ? "Plateau bloqué" : "À toi de jouer";
    undoButton.setAttribute("aria-disabled", String(!state.history.length));
    next.hidden = !(state.status === "won" && state.index + 1 < R.scenarios.length);
    buttons.forEach((button, i) => {
      const filled = state.board[i] === 1, goal = i === s.goal, target = targets.has(i);
      button.dataset.filled = filled ? "yes" : "no";
      button.dataset.goal = goal ? "yes" : "no";
      button.dataset.target = target ? "yes" : "no";
      button.dataset.last = i === state.last ? "yes" : "no";
      button.dataset.movable = filled && R.legalMoves(state, i).length ? "yes" : "no";
      button.setAttribute("aria-pressed", String(selected === i));
      button.setAttribute("aria-disabled", String(state.status !== "playing"));
      button.setAttribute("aria-label", coord(i) + (filled ? ", bille" : ", trou vide") +
        (goal ? ", centre" : "") + (target ? ", destination possible" : "") +
        (button.dataset.movable === "yes" ? ", saut possible" : ""));
    });
  }
  function initialMessage() { say("Choisis une bille qui peut sauter, puis un trou indiqué."); }
  function change(index, focus) {
    state = R.start(index);
    selected = null;
    makeBoard();
    render();
    initialMessage();
    if (focus) setFocus(focusIndex, true);
  }
  function act(i) {
    setFocus(i, true);
    if (state.status !== "playing") {
      say("La partie est terminée. Annule un saut ou recommence.");
      return;
    }
    if (state.board[i] === 1) {
      if (selected === i) { selected = null; say("Sélection annulée."); }
      else {
        const legal = R.legalMoves(state, i);
        selected = legal.length ? i : null;
        say(legal.length
          ? "Bille sélectionnée. " + (legal.length === 1 ? "Choisis le trou indiqué." : "Choisis l'un des " + legal.length + " trous indiqués.")
          : "Cette bille ne peut pas sauter pour le moment.");
      }
      render();
      return;
    }
    if (selected === null) { say("Sélectionne d'abord une bille."); return; }
    const out = R.move(state, selected, i);
    if (out.reason === "refused") { say("Ce saut n'est pas possible. Choisis un trou indiqué."); return; }
    state = out.state;
    selected = null;
    render();
    if (state.status === "won") {
      say("Bravo ! La dernière bille est au centre.");
      (next.hidden ? reset : next).focus();
    } else if (state.status === "lost") {
      say(R.count(state.board) === 1
        ? "La dernière bille n'est pas au centre. Annule un saut pour tenter un autre chemin."
        : "Il reste " + R.count(state.board) + " billes, mais aucun saut possible. Annule ou recommence.");
      undoButton.focus();
    } else say("Bille capturée. Il en reste " + R.count(state.board) + ".");
  }
  function undo() {
    if (!state.history.length) { say("Aucun saut à annuler."); return; }
    const jump = state.history[state.history.length - 1];
    const restoreBoard = state.status !== "playing" || boardEl.contains(document.activeElement);
    state = R.undo(state);
    selected = null;
    render();
    // Restore a playable hole after terminal actions, before Suite disappears.
    if (restoreBoard) setFocus(jump.from, true);
    say("Dernier saut annulé.");
  }
  select.addEventListener("change", () => change(Number(select.value), false));
  undoButton.addEventListener("click", undo);
  reset.addEventListener("click", () => change(state.index, false));
  next.addEventListener("click", () => {
    if (state.status === "won" && state.index + 1 < R.scenarios.length) change(state.index + 1, true);
  });
  boardEl.addEventListener("keydown", event => {
    if (!buttons.has(focusIndex) || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (event.key === "Escape") {
      event.preventDefault(); selected = null; render(); say("Sélection annulée."); return;
    }
    const arrows = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] };
    const delta = arrows[event.key];
    if (!delta) return;
    event.preventDefault();
    const size = R.scenarios[state.index].size;
    let r = Math.floor(focusIndex / size) + delta[0], c = focusIndex % size + delta[1];
    while (r >= 0 && c >= 0 && r < size && c < size) {
      if (buttons.has(r * size + c)) { setFocus(r * size + c, true); return; }
      r += delta[0]; c += delta[1];
    }
  });
  document.addEventListener("keydown", event => {
    const t = event.target, tag = t?.tagName;
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey &&
        event.key.toLowerCase() === "z" && state.history.length &&
        !["SELECT", "INPUT", "TEXTAREA", "A", "SUMMARY"].includes(tag) && !t?.isContentEditable) {
      event.preventDefault(); undo();
    }
  });
  change(0, false);
})();
