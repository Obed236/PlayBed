"use strict";
const api = window.Provinces;
const el = id => document.getElementById(id);
let state = api.start();
let selected = 0; // couleur choisie, ou null pour la gomme

function draw(message = "") {
  const level = api.levels[state.index];
  const used = api.counts(state);
  el("left").textContent = state.attempts;
  el("goal").textContent = "Quotas exacts : " + api.COLORS.map((c, i) =>
    c.symbol + " " + c.name + " × " + level.quota[i]).join(" · ") + ".";
  const palette = el("palette");
  palette.replaceChildren();
  api.COLORS.forEach((color, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "swatch c" + i + (selected === i ? " selected" : "");
    button.textContent = color.symbol + " " + color.name + " " + used[i] + "/" + level.quota[i];
    button.setAttribute("aria-pressed", selected === i ? "true" : "false");
    button.setAttribute("aria-label", "Couleur " + color.name + ", " + used[i] +
      " province(s) sur un quota de " + level.quota[i]);
    button.disabled = state.status !== "playing";
    button.addEventListener("click", () => {
      selected = i;
      draw("Couleur " + color.name + " choisie : touche une province.");
    });
    palette.append(button);
  });
  const eraser = document.createElement("button");
  eraser.type = "button";
  eraser.className = "swatch eraser" + (selected === null ? " selected" : "");
  eraser.textContent = "⌫ gomme";
  eraser.setAttribute("aria-pressed", selected === null ? "true" : "false");
  eraser.setAttribute("aria-label", "Gomme : effacer la couleur d'une province");
  eraser.disabled = state.status !== "playing";
  eraser.addEventListener("click", () => {
    selected = null;
    draw("Gomme choisie : touche une province à effacer.");
  });
  palette.append(eraser);
  const map = el("map");
  map.replaceChildren();
  map.style.setProperty("--cols", level.rows[0].length);
  level.rows.forEach(row => {
    [...row].forEach(region => {
      const color = state.colors[region];
      const clue = api.isClue(state, region);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "cell" + (color === null ? "" : " c" + color) + (clue ? " clue" : "");
      button.textContent = (color === null ? "" : api.COLORS[color].symbol + " ") + region;
      button.setAttribute("aria-label", "Province " + region + (clue
        ? ", indice verrouillé en " + api.COLORS[color].name
        : color === null ? ", sans couleur"
        : ", coloriée en " + api.COLORS[color].name));
      button.disabled = state.status !== "playing" || clue;
      button.addEventListener("click", () => act(region));
      map.append(button);
    });
  });
  el("undo").disabled = !state.history.length;
  el("validate").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Carte parfaite : aucune voisine ne partage sa couleur et les quotas sont exacts."
    : state.status === "lost"
      ? "Trois validations ratées : la carte force encore. Annule ou recommence."
      : message || "Choisis une couleur, puis colorie les provinces une à une.";
}
function act(region) {
  const outcome = api.paint(state, region, selected);
  if (outcome.reason === "refused") {
    draw("Cette province ne peut pas être coloriée ainsi.");
    return;
  }
  if (outcome.reason === "unchanged") {
    draw("La province " + region + " a déjà cette couleur.");
    return;
  }
  state = outcome.state;
  draw(Object.values(state.colors).every(c => c !== null)
    ? "Carte complète : valide quand tu es prêt."
    : "Province " + region + (selected === null ? " effacée." :
        " coloriée en " + api.COLORS[selected].name + "."));
}
function reset(index = state.index) {
  state = api.start(index);
  selected = 0;
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernier coloriage annulé.");
});
el("validate").addEventListener("click", () => {
  const outcome = api.validate(state);
  state = outcome.state;
  if (outcome.reason === "incomplete") {
    draw("Il reste des provinces sans couleur.");
    return;
  }
  if (outcome.reason === "fault") {
    const parts = outcome.faults.map(f => f.kind === "neighbours"
      ? f.regions.join(" et ") + " voisines en même couleur"
      : "quota " + api.COLORS[f.color].name + " : " + f.used + "/" + f.quota);
    draw("Ça force : " + parts.join(" ; ") +
      ". Validations restantes : " + state.attempts + ".");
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
    draw("Dernier coloriage annulé.");
  }
});
reset();
