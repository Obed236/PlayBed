"use strict";
const api = window.Motifs;
const el = id => document.getElementById(id);
let state = api.start();
let hintText = "";

function draw(message = "") {
  const round = api.rounds[state.index];
  el("left").textContent = state.attempts;
  el("goal").textContent = "Définition : " + round.definition;
  el("pattern").textContent = round.pattern.join(" – ");
  el("pattern").setAttribute("aria-label",
    "Motif de lettres imposé : " + round.pattern.join(", "));
  const options = el("options");
  options.replaceChildren();
  round.options.forEach(word => {
    const wrong = state.wrong.includes(word);
    const isAnswer = state.status === "won" &&
      api.normalize(word) === api.normalize(round.answer);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "word" + (wrong ? " wrong" : "") + (isAnswer ? " answer" : "");
    button.textContent = word + (wrong ? " ✗" : isAnswer ? " ✓" : "");
    button.setAttribute("aria-label", "Choisir le mot " + word +
      (wrong ? " (déjà essayé, faux)" : ""));
    button.disabled = state.status !== "playing" || wrong;
    button.addEventListener("click", () => {
      const outcome = api.choose(state, word);
      state = outcome.state;
      if (outcome.reason === "wrong") {
        const fits = api.matches(word, round.pattern);
        draw("« " + word + " » " + (fits
          ? "respecte le motif, mais ne répond pas à la définition."
          : "ne respecte pas le motif.") +
          " Essais restants : " + state.attempts + ".");
      } else draw();
      if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
    });
    options.append(button);
  });
  el("undo").disabled = !state.history.length;
  el("hint").disabled = state.status !== "playing" || state.hinted;
  el("next").hidden = state.status !== "won" || state.index === api.rounds.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Exact : « " + round.answer + " » répond à la définition et suit le motif " +
      round.pattern.join("-") + "."
    : state.status === "lost"
      ? "Trois essais ratés : le mot était « " + round.answer +
        " ». Annule ou recommence."
      : message || hintText ||
        "Compare chaque proposition au motif, puis à la définition.";
}
function reset(index = state.index) {
  state = api.start(index);
  hintText = "";
  el("level").value = String(index);
  draw();
}
api.rounds.forEach((round, i) =>
  el("level").add(new Option("Manche " + (i + 1), i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state);
  if (!state.hinted) hintText = "";
  draw("Dernier choix annulé.");
});
el("hint").addEventListener("click", () => {
  const outcome = api.hint(state);
  state = outcome.state;
  hintText = outcome.text;
  draw(outcome.text);
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.rounds.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    if (!state.hinted) hintText = "";
    draw("Dernier choix annulé.");
  }
});
reset();
