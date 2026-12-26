(function () {
  "use strict";
  const R = window.Expressions;
  const $ = id => document.getElementById(id);
  const select = $("level"), gridEl = $("grid"), info = $("info"),
        result = $("result"), left = $("left"), goal = $("goal"), next = $("next");
  R.rounds.forEach((round, i) => {
    const o = document.createElement("option");
    o.value = i; o.textContent = "Manche " + (i + 1);
    select.appendChild(o);
  });
  let state = R.start(0), renderedIndex = -1, tiles = [];
  function say(msg) { info.textContent = msg; }
  function build(round) {
    renderedIndex = state.index; tiles = [];
    gridEl.replaceChildren();
    round.choices.forEach(choice => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = choice;
      b.setAttribute("aria-label", "Compléter avec « " + choice + " »");
      b.addEventListener("click", () => act(R.pick(state,choice), b));
      tiles.push({b,choice});
      gridEl.appendChild(b);
    });
  }
  function render() {
    const round = R.rounds[state.index];
    if (renderedIndex !== state.index) build(round);
    select.value = state.index;
    left.textContent = R.MAX_ERRORS - state.errors;
    goal.textContent = "Lis la situation, puis complète l'expression avec le bon mot.";
    $("situation").textContent = round.situation;
    $("phrase").textContent = state.status === "won" ? R.completed(round)
      : round.before + " ___" + (round.after.startsWith(".") ? "" : " ") + round.after;
    result.dataset.state = state.status;
    next.hidden = !(state.status === "won" && state.index + 1 < R.rounds.length);
    for (const {b,choice} of tiles) {
      b.className = "tile" + (state.wrong.includes(choice) ? " wrong" : "") +
        (state.status === "won" && choice === round.answer ? " right" : "");
      b.disabled = state.status !== "playing" || state.wrong.includes(choice);
    }
  }
  function focusPlayable(from = null) {
    const index = tiles.findIndex(tile => tile.b === from);
    for (let offset = 1; offset <= tiles.length; offset++) {
      const b = tiles[(index + offset) % tiles.length].b;
      if (!b.disabled) { b.focus(); return; }
    }
    (next.hidden ? $("undo") : next).focus();
  }
  function act(out, cell) {
    if (out.reason === "refused") return;
    state = out.state;
    const round = R.rounds[state.index];
    if (out.reason === "won") say("Exact ! " + round.meaning);
    else if (out.reason === "lost") say("Trois erreurs : la manche est perdue. Annule ou recommence, l'indice peut t'aider.");
    else if (out.reason === "wrong") say("Ce mot ne forme pas l'expression usuelle. Il reste " + (R.MAX_ERRORS - state.errors) + " erreur(s) possible(s).");
    render(); focusPlayable(cell);
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value));
    say("Nouvelle manche : lis la situation et complète l'expression."); render();
  });
  $("hint").addEventListener("click", () => {
    const h = R.hint(state);
    say(h ? "Indice : " + h : "Aucun indice : la manche est terminée.");
  });
  function undo() {
    if (!state.history.length) { say("Aucun choix à annuler."); return; }
    const wasNext = document.activeElement === next;
    state = R.undo(state); say("Dernier choix annulé."); render();
    if (wasNext && next.hidden) focusPlayable();
  }
  $("undo").addEventListener("click", undo);
  $("reset").addEventListener("click", () => {
    state = R.start(state.index);
    say("Manche recommencée."); render();
  });
  next.addEventListener("click", () => {
    if (state.status !== "won" || state.index + 1 >= R.rounds.length) return;
    state = R.start(state.index + 1);
    say("Manche suivante : nouvelle situation, nouvelle expression."); render(); focusPlayable();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && e.target !== select) {
      e.preventDefault(); undo();
    }
  });
  say("Lis la situation, puis touche le mot qui complète l'expression.");
  render();
})();
