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
  let state = R.start(0);
  function say(msg) { info.textContent = msg; }
  function render() {
    const round = R.rounds[state.index];
    select.value = state.index;
    left.textContent = R.MAX_ERRORS - state.errors;
    goal.textContent = "Lis la situation, puis complète l'expression avec le bon mot.";
    $("situation").textContent = round.situation;
    $("phrase").textContent = state.status === "won"
      ? R.completed(round)
      : round.before + " ___" + (round.after.startsWith(".") ? "" : " ") + round.after;
    result.dataset.state = state.status;
    next.hidden = !(state.status === "won" && state.index + 1 < R.rounds.length);
    gridEl.innerHTML = "";
    round.choices.forEach(choice => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "tile" +
        (state.wrong.includes(choice) ? " wrong" : "") +
        (state.status === "won" && choice === round.answer ? " right" : "");
      b.textContent = choice;
      b.setAttribute("aria-label", "Compléter avec « " + choice + " »");
      b.disabled = state.status !== "playing" || state.wrong.includes(choice);
      b.addEventListener("click", () => act(R.pick(state, choice)));
      gridEl.appendChild(b);
    });
  }
  function act(out) {
    if (out.reason === "refused") return;
    state = out.state;
    const round = R.rounds[state.index];
    if (out.reason === "won") say("Exact ! " + round.meaning);
    else if (out.reason === "lost") say("Trois erreurs : la manche est perdue. Annule ou recommence, l'indice peut t'aider.");
    else if (out.reason === "wrong") say("Ce mot ne forme pas l'expression usuelle. Il reste " + (R.MAX_ERRORS - state.errors) + " erreur(s) possible(s).");
    render();
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value));
    say("Nouvelle manche : lis la situation et complète l'expression."); render();
  });
  $("hint").addEventListener("click", () => {
    const h = R.hint(state);
    say(h ? "Indice : " + h : "Aucun indice : la manche est terminée.");
  });
  $("undo").addEventListener("click", () => {
    state = R.undo(state); say("Dernier choix annulé."); render();
  });
  $("reset").addEventListener("click", () => {
    state = R.start(state.index);
    say("Manche recommencée."); render();
  });
  next.addEventListener("click", () => {
    state = R.start(state.index + 1);
    say("Manche suivante : nouvelle situation, nouvelle expression."); render();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault(); state = R.undo(state);
      say("Dernier choix annulé."); render();
    }
  });
  say("Lis la situation, puis touche le mot qui complète l'expression.");
  render();
})();
