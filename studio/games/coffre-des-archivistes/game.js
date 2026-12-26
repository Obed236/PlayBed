"use strict";
const api = window.Archivistes;
const el = id => document.getElementById(id);
let state = api.start();

function drawPeople(containerId, field) {
  const box = el(containerId);
  box.replaceChildren();
  api.people.forEach((name, person) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "person" + (state[field] === person ? " selected" : "");
    button.textContent = name;
    button.setAttribute("aria-pressed", state[field] === person ? "true" : "false");
    button.setAttribute("aria-label", name + (field === "culprit"
      ? " comme coupable" : " comme menteur"));
    button.disabled = state.status !== "playing";
    button.addEventListener("click", () => {
      const outcome = api.choose(state, field, person);
      if (outcome.reason === "chosen") {
        state = outcome.state;
        draw();
      }
    });
    box.append(button);
  });
}
function draw(message = "") {
  const affair = api.cases[state.index];
  el("left").textContent = state.attempts;
  const claims = el("claims");
  claims.replaceChildren();
  affair.claims.forEach((claim, speaker) => {
    const item = document.createElement("li");
    const who = document.createElement("strong");
    who.textContent = api.people[speaker] + " : ";
    item.append(who, document.createTextNode("« " + api.claimText(claim) + " »"));
    claims.append(item);
  });
  drawPeople("culprits", "culprit");
  drawPeople("liars", "liar");
  el("undo").disabled = !state.history.length;
  el("accuse").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.cases.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Affaire résolue : " + api.people[affair.culprit] + " avait pris la clé, et " +
      api.people[affair.liar] + " mentait."
    : state.status === "lost"
      ? "Trois accusations fausses : le coffre reste fermé. Annule ou recommence l'affaire."
      : message || (state.culprit === null || state.liar === null
        ? "Lis les cinq déclarations, puis désigne un coupable et un menteur."
        : "Tu accuses " + api.people[state.culprit] + " d'avoir pris la clé, et " +
          api.people[state.liar] + " de mentir. Accuse quand tu es sûr.");
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.cases.forEach((affair, i) =>
  el("level").add(new Option((i + 1) + " · " + affair.title, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernier choix annulé.");
});
el("accuse").addEventListener("click", () => {
  const outcome = api.accuse(state);
  state = outcome.state;
  if (outcome.reason === "incomplete")
    draw("Désigne d'abord un coupable et un menteur.");
  else if (outcome.reason === "wrong")
    draw("Accusation fausse : au moins un des deux noms est mauvais. " +
      "Accusations restantes : " + state.attempts + ".");
  else draw();
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.cases.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    draw("Dernier choix annulé.");
  }
});
reset();
