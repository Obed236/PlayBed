"use strict";
const api = window.Brume;
const el = id => document.getElementById(id);
let state = api.start();

const gaugeRows = api.GAUGES.map((name, i) => {
  const row = document.createElement("div");
  row.className = "gauge";
  const label = document.createElement("span");
  label.className = "gauge-name";
  label.textContent = name;
  const track = document.createElement("div");
  track.className = "track";
  track.setAttribute("role", "meter");
  track.setAttribute("aria-label", name);
  track.setAttribute("aria-valuemin", "0");
  track.setAttribute("aria-valuemax", "10");
  const fill = document.createElement("i");
  fill.className = "fill g" + i;
  track.append(fill);
  const value = document.createElement("strong");
  value.className = "gauge-value";
  row.append(label, track, value);
  el("gauges").append(row);
  return { row, track, fill, value };
});

function deltaText(delta) {
  return api.GAUGES.map((name, i) =>
    delta[i] === 0 ? null : name + " " + (delta[i] > 0 ? "+" : "−") + Math.abs(delta[i])
  ).filter(Boolean).join(" · ") || "Aucun effet";
}
function draw(message = "") {
  const voyage = api.voyages[state.index];
  el("night").textContent = Math.min(state.night + 1, voyage.nights.length) + " / " + voyage.nights.length;
  const fragile = api.weakest(state);
  gaugeRows.forEach(({ row, track, fill, value }, i) => {
    const v = state.gauges[i];
    fill.style.width = Math.max(0, Math.min(100, v * 10)) + "%";
    value.textContent = v;
    track.setAttribute("aria-valuenow", String(v));
    track.setAttribute("aria-valuetext", v + " sur 10");
    row.classList.toggle("fragile", state.status === "playing" && i === fragile &&
      Math.min(v - api.MIN, api.MAX - v) <= 1);
    row.classList.toggle("broken", v < api.MIN || v > api.MAX);
  });
  const playing = state.status === "playing";
  if (playing) {
    const card = voyage.nights[state.night];
    el("event").textContent = card.text;
    card.choices.forEach((choice, i) => {
      const button = el("choice" + i);
      button.replaceChildren();
      const label = document.createElement("span");
      label.className = "choice-label";
      label.textContent = choice.label;
      const effects = document.createElement("span");
      effects.className = "choice-effects";
      effects.textContent = deltaText(choice.delta);
      button.append(label, effects);
      button.disabled = false;
    });
  } else {
    el("event").textContent = state.status === "won"
      ? "Le port se dessine dans la brume. Traversée réussie !"
      : "La traversée s’arrête ici, dans la brume.";
    [0, 1].forEach(i => { el("choice" + i).disabled = true; });
  }
  el("undo").disabled = !state.history.length;
  el("next").hidden = state.status !== "won" || state.index === api.voyages.length - 1;
  el("result").dataset.state = state.status;
  const broken = state.gauges.findIndex(v => v < api.MIN || v > api.MAX);
  el("info").textContent = state.status === "won"
    ? (state.index === api.voyages.length - 1 ? "Dernière traversée réussie !" : "Traversée réussie !") +
      " Voiles " + state.gauges[0] + ", vivres " + state.gauges[1] + ", moral " + state.gauges[2] + "."
    : state.status === "lost"
      ? "Naufrage : la jauge " + api.GAUGES[broken].toLowerCase() + " est sortie de ses limites. Annule ou recommence."
      : message || "Jauge la plus fragile : " + api.GAUGES[fragile].toLowerCase() +
        ". Choisis la décision qui tiendra jusqu’au port.";
}
function act(choice) {
  const outcome = api.choose(state, choice);
  if (outcome.reason !== "chosen") return;
  state = outcome.state;
  draw();
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.voyages.forEach((voyage, i) => el("level").add(new Option(voyage.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => { state = api.undo(state); draw("Dernière décision annulée."); });
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.voyages.length - 1) reset(state.index + 1);
});
[0, 1].forEach(i => el("choice" + i).addEventListener("click", () => act(i)));
document.addEventListener("keydown", event => {
  if (event.target.closest("select,input,textarea,[contenteditable]")) return;
  if (event.key === "1" || event.key === "2") act(Number(event.key) - 1);
  else if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z")) {
    event.preventDefault();
    state = api.undo(state);
    draw("Dernière décision annulée.");
  }
});
reset();
