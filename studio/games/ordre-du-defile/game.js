"use strict";
const api = window.Defile;
const el = id => document.getElementById(id);
let state = api.start();

function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = state.attempts;
  el("goal").textContent = level.people.length +
    " participants, " + level.clues.length + " indices, un seul ordre valable.";
  const clues = el("clues");
  clues.replaceChildren();
  level.clues.forEach(clue => {
    const li = document.createElement("li");
    li.textContent = api.clueText(clue);
    clues.append(li);
  });
  const order = el("order");
  order.replaceChildren();
  level.people.forEach((_, position) => {
    const person = state.order[position];
    const button = document.createElement("button");
    button.type = "button";
    button.className = "slot" + (person ? " filled" : "");
    button.textContent = (position + 1) + ". " + (person || "…");
    button.setAttribute("aria-label", person
      ? "Position " + (position + 1) + " : " + person + ". Toucher pour retirer."
      : "Position " + (position + 1) + ", libre.");
    button.disabled = state.status !== "playing" || !person;
    button.addEventListener("click", () => {
      const outcome = api.remove(state, position);
      if (outcome.reason === "removed") {
        state = outcome.state;
        draw(person + " retiré du cortège.");
      }
    });
    order.append(button);
  });
  const bank = el("bank");
  bank.replaceChildren();
  level.people.filter(person => !state.order.includes(person)).forEach(person => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "person";
    button.textContent = person;
    button.setAttribute("aria-label", "Placer " + person +
      " en position " + (state.order.length + 1));
    button.disabled = state.status !== "playing";
    button.addEventListener("click", () => {
      const outcome = api.place(state, person);
      if (outcome.reason === "placed") {
        state = outcome.state;
        draw(state.order.length === level.people.length
          ? "Cortège complet : valide quand tu es prêt."
          : person + " placé en position " + state.order.length + ".");
      }
    });
    bank.append(button);
  });
  if (!bank.children.length) {
    const done = document.createElement("p");
    done.className = "bank-done";
    done.textContent = "Tout le monde est placé.";
    bank.append(done);
  }
  el("undo").disabled = !state.history.length;
  el("validate").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Cortège parfait : chaque indice est respecté, dans le seul ordre possible."
    : state.status === "lost"
      ? "Trois validations ratées : le cortège se disperse. Annule ou recommence."
      : message || "Lis les indices, puis place les participants un à un.";
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernier geste annulé.");
});
el("validate").addEventListener("click", () => {
  const outcome = api.validate(state);
  state = outcome.state;
  if (outcome.reason === "incomplete") {
    draw("Il reste des participants en attente.");
    return;
  }
  if (outcome.reason === "fault") {
    const texts = outcome.faults.map(i =>
      api.clueText(api.levels[state.index].clues[i]));
    draw("Indices non respectés : " + texts.join(" ") +
      " Validations restantes : " + state.attempts + ".");
  } else draw();
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    draw("Dernier geste annulé.");
  }
});
reset();
