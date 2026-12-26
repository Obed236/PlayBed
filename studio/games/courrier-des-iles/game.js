"use strict";
const api = window.Courrier;
const q = (id) => document.getElementById(id);
let state = api.start();
const islandName = (id) => api.islands.find(island => island.id === id).name;
function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
for (const [i, mission] of api.missions.entries()) {
  const option = element("option", mission.name);
  option.value = String(i);
  q("mission").append(option);
}
const svgNS = "http://www.w3.org/2000/svg";
for (const [a, b] of api.edges) {
  const start = api.islands.find(island => island.id === a);
  const end = api.islands.find(island => island.id === b);
  const line = document.createElementNS(svgNS, "line");
  for (const [key, value] of Object.entries({ x1: start.x, y1: start.y, x2: end.x, y2: end.y })) {
    line.setAttribute(key, value);
  }
  document.querySelector(".routes").append(line);
}
for (const island of api.islands) {
  const marker = element("div", island.name, "island");
  marker.dataset.island = island.id;
  q("markers").append(marker);
}
function render(message = "") {
  q("day").textContent = state.day;
  q("remaining").textContent = state.budget - state.day;
  q("deliveries").textContent = state.cargo.filter(x => x.status === "delivered").length + "/3";
  q("position").textContent = "Escale : " + islandName(state.island);
  q("cargo-count").textContent = state.cargo.filter(x => x.status === "aboard").length + "/2 colis à bord";
  q("moves").replaceChildren();
  q("cargo").replaceChildren();
  const neighbors = api.neighbors(state.island);
  for (const marker of q("markers").children) {
    marker.classList.toggle("current", marker.dataset.island === state.island);
    marker.classList.toggle("reachable", neighbors.some(x => x.id === marker.dataset.island));
  }
  for (const cargo of state.cargo) {
    const item = element("li");
    item.append(element("strong", cargo.label));
    item.append(element("span", islandName(cargo.from) + " vers " + islandName(cargo.to)));
    item.append(element("small", "Jour limite : " + cargo.deadline));
    item.append(element("span", { waiting: "À récupérer", aboard: "À bord", delivered: "Livré" }[cargo.status],
      "cargo-status " + cargo.status));
    q("cargo").append(item);
  }
  for (const neighbor of neighbors) {
    const button = element("button", islandName(neighbor.id) + " · " + neighbor.cost +
      (neighbor.cost === 1 ? " jour" : " jours"));
    button.type = "button";
    button.disabled = state.status !== "playing" || state.day + neighbor.cost > state.budget;
    button.addEventListener("click", () => {
      const previous = state;
      state = api.move(state, neighbor.id);
      if (previous !== state) {
        render("Arrivée à " + islandName(state.island) + ".");
        q("moves").querySelector("button:not(:disabled)")?.focus();
        if (state.status !== "playing") q("restart").focus();
      }
    });
    q("moves").append(button);
  }
  if (state.status === "won") message = "Mission réussie ! Tous les colis sont livrés en " + state.day + " jours.";
  if (state.status === "lost") message = "Mission terminée. Une échéance n’a pas été respectée. Essaie un autre trajet.";
  q("feedback").textContent = message;
  q("feedback").dataset.status = state.status;
  q("next").hidden = state.status !== "won" || state.mission === api.missions.length - 1;
}
function reset(mission) {
  state = api.start(mission);
  q("mission").value = String(mission);
  render("Mission prête.");
}
q("mission").addEventListener("change", () => reset(Number(q("mission").value)));
q("restart").addEventListener("click", () => reset(state.mission));
q("next").addEventListener("click", () => reset(state.mission + 1));
render();
