"use strict";
const api = window.Engrenages;
const el = id => document.getElementById(id);
let state = api.start();
let selected = null;

function gearLabel(teeth) { return teeth + " dents"; }
function direction(rpm) { return rpm > 0 ? "sens horaire" : "sens inverse"; }
function draw(message = "") {
  const level = api.levels[state.index];
  const { pegs, mill } = api.speeds(state);
  el("left").textContent = state.attempts;
  el("goal").textContent = "Moteur +24 tours/min → meule visée : " +
    (api.targetRpm(state.index) > 0 ? "+" : "") + api.targetRpm(state.index) +
    " tours/min (" + direction(api.targetRpm(state.index)) + ").";
  const chain = el("chain");
  chain.replaceChildren();
  const motor = document.createElement("div");
  motor.className = "fixed";
  motor.innerHTML = "<span class=\"wheel motor\" aria-hidden=\"true\">⚙</span><strong>Moteur</strong><small>12 dents · +24</small>";
  motor.setAttribute("aria-label", "Moteur, 12 dents, plus 24 tours par minute");
  chain.append(motor);
  level.pegs.forEach((peg, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "peg" + (state.placed[i] !== null ? " filled" : "");
    const speed = pegs[i] === null ? "" :
      "<small>" + (pegs[i] > 0 ? "+" : "") + Math.round(pegs[i]) + " tours/min</small>";
    button.innerHTML = "<span class=\"wheel\" aria-hidden=\"true\">" +
      (state.placed[i] === null ? "○" : "⚙") + "</span><strong>" +
      (state.placed[i] === null ? "Axe " + (i + 1) : gearLabel(state.placed[i])) +
      "</strong><small>max " + peg.maxRpm + " tours/min · max " + peg.maxTeeth +
      " dents</small>" + speed;
    button.setAttribute("aria-label", state.placed[i] === null
      ? "Axe " + (i + 1) + " libre, vitesse maximale " + peg.maxRpm +
        " tours par minute, roue de " + peg.maxTeeth + " dents au plus" +
        (selected ? ". Poser la roue de " + selected + " dents" : "")
      : "Axe " + (i + 1) + ", roue de " + state.placed[i] + " dents" +
        (pegs[i] === null ? "" : ", " + Math.round(pegs[i]) + " tours par minute") +
        ". Toucher pour retirer");
    button.disabled = state.status !== "playing";
    button.addEventListener("click", () => actPeg(i));
    chain.append(button);
  });
  const millBox = document.createElement("div");
  millBox.className = "fixed";
  millBox.innerHTML = "<span class=\"wheel mill\" aria-hidden=\"true\">◎</span><strong>Meule</strong><small>16 dents" +
    (mill === null ? "" : " · " + (mill > 0 ? "+" : "") + Math.round(mill)) + "</small>";
  millBox.setAttribute("aria-label", "Meule, 16 dents" +
    (mill === null ? "" : ", " + Math.round(mill) + " tours par minute"));
  chain.append(millBox);
  const stock = el("stock");
  stock.replaceChildren();
  api.SIZES.forEach(size => {
    if (!level.stock[size]) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "gear-choice" + (selected === size ? " selected" : "");
    button.textContent = gearLabel(size) + " × " + api.remaining(state, size);
    button.setAttribute("aria-pressed", selected === size ? "true" : "false");
    button.setAttribute("aria-label", "Roue de " + size + " dents, " +
      api.remaining(state, size) + " restante(s) dans le stock");
    button.disabled = state.status !== "playing" || api.remaining(state, size) <= 0;
    button.addEventListener("click", () => {
      selected = selected === size ? null : size;
      draw(selected ? "Roue de " + size + " dents choisie : touche un axe libre."
                    : "Choisis une taille de roue dans le stock.");
    });
    stock.append(button);
  });
  el("undo").disabled = !state.history.length;
  el("launch").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Le moulin tourne ! La meule atteint " + Math.round(mill) +
      " tours/min sans dépasser aucun axe."
    : state.status === "lost"
      ? "Trois lancements ratés : un axe force toujours. Annule ou recommence le niveau."
      : message || "Choisis une roue du stock, puis pose-la sur un axe libre.";
}
function actPeg(peg) {
  if (state.placed[peg] !== null) {
    const outcome = api.remove(state, peg);
    if (outcome.reason === "removed") {
      state = outcome.state;
      draw("Roue retirée de l'axe " + (peg + 1) + ".");
    }
    return;
  }
  if (selected === null) {
    draw("Choisis d'abord une taille de roue dans le stock.");
    return;
  }
  const outcome = api.place(state, peg, selected);
  if (outcome.reason === "refused") {
    draw("Cette roue ne peut pas être posée ici.");
    return;
  }
  state = outcome.state;
  if (api.remaining(state, selected) <= 0) selected = null;
  draw(state.placed.every(t => t !== null)
    ? "File complète : lance le moulin quand tu es prêt."
    : "Roue posée sur l'axe " + (peg + 1) + ".");
}
function reset(index = state.index) {
  state = api.start(index);
  selected = null;
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernière pose annulée.");
});
el("launch").addEventListener("click", () => {
  const outcome = api.launch(state);
  state = outcome.state;
  if (outcome.reason === "incomplete") {
    draw("Il reste des axes libres : pose toutes les roues du stock.");
    return;
  }
  if (outcome.reason === "fault") {
    const kinds = { speed: "dépasse sa vitesse maximale", size: "reçoit une roue trop grande" };
    draw("Ça force : " + outcome.faults.map(f =>
      "l'axe " + (f.peg + 1) + " " + kinds[f.kind]).join(" ; ") +
      ". Lancements restants : " + state.attempts + ".");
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
    draw("Dernière pose annulée.");
  }
});
reset();
