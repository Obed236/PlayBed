"use strict";
const api = window.Courrier;
const q = (id) => document.getElementById(id);
let state = api.start();
const islandName = (id) => api.islands.find(island => island.id === id).name;
const duration = cost => cost + (cost === 1 ? " jour" : " jours");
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
const routes = [];
for (const [a, b, cost] of api.edges) {
  const start = api.islands.find(island => island.id === a);
  const end = api.islands.find(island => island.id === b);
  const line = document.createElementNS(svgNS, "line");
  for (const [key, value] of Object.entries({ x1: start.x, y1: start.y, x2: end.x, y2: end.y })) {
    line.setAttribute(key, value);
  }
  document.querySelector(".routes").append(line);
  const badge = element("span", String(cost), "route-cost");
  badge.dataset.route = a + "-" + b;
  q("route-costs").append(badge);
  const route = element("li");
  route.append(element("span", islandName(a) + " et " + islandName(b)));
  route.append(element("strong", duration(cost)));
  q("route-list").append(route);
  routes.push({a, b, cost, line, badge});
}
for (const island of api.islands) {
  const marker = element("div", island.name, "island");
  marker.dataset.island = island.id;
  q("markers").append(marker);
}
function affordable(cost) {
  return state.status === "playing" && state.day + cost <= state.budget;
}
function render(message = "") {
  q("mission-number").textContent = (state.mission + 1) + "/" + api.missions.length;
  q("day").textContent = state.day;
  q("remaining").textContent = state.budget - state.day;
  q("deliveries").textContent = state.cargo.filter(x => x.status === "delivered").length + "/3";
  q("position").textContent = "Escale : " + islandName(state.island);
  const aboard = state.cargo.filter(x => x.status === "aboard").length;
  q("cargo-count").textContent = aboard + "/2 colis à bord";
  const waiting = state.cargo.filter(x => x.status === "waiting").length;
  q("summary-aboard").textContent = aboard + "/" + api.capacity;
  q("summary-waiting").textContent = waiting;
  const urgent = state.cargo.reduce((first, parcel) => {
    if (parcel.status === "delivered") return first;
    return !first || parcel.deadline < first.deadline ? parcel : first;
  }, null);
  q("summary-deadline").textContent = !urgent ? "Tous les colis livrés." : urgent.status === "aboard" ?
    "À livrer : " + urgent.label + " à " + islandName(urgent.to) + " (J" + urgent.deadline + " au plus tard)" :
    "À récupérer : " + urgent.label + " à " + islandName(urgent.from) + " (livraison J" + urgent.deadline + " au plus tard)";
  document.querySelectorAll(".cargo-slots span").forEach((slot, i) => slot.classList.toggle("occupied", i < aboard));
  q("moves").replaceChildren();
  q("cargo").replaceChildren();
  const neighbors = api.neighbors(state.island);
  for (const marker of q("markers").children) {
    marker.classList.toggle("current", marker.dataset.island === state.island);
    marker.classList.toggle("reachable", neighbors.some(x => x.id === marker.dataset.island && affordable(x.cost)));
  }
  for (const route of routes) {
    const available = (route.a === state.island || route.b === state.island) && affordable(route.cost);
    route.line.classList.toggle("available", available);
    route.badge.classList.toggle("available", available);
  }
  for (const cargo of state.cargo) {
    const item = element("li", undefined, "cargo-item " + cargo.status);
    item.append(element("strong", cargo.label));
    item.append(element("span", islandName(cargo.from) + " vers " + islandName(cargo.to), "cargo-route"));
    let deadline = "Jour limite : " + cargo.deadline;
    if (cargo.status !== "delivered") {
      const remaining = cargo.deadline - state.day;
      deadline += remaining >= 0 ? " · " + duration(remaining) + " avant l’échéance" : " · Échéance passée";
      item.classList.toggle("urgent", remaining <= 2);
    }
    item.append(element("small", deadline));
    item.append(element("span", { waiting: "À récupérer", aboard: "À bord", delivered: "Livré" }[cargo.status],
      "cargo-status " + cargo.status));
    q("cargo").append(item);
  }
  for (const neighbor of neighbors) {
    const button = element("button", islandName(neighbor.id) + " · " + duration(neighbor.cost));
    button.type = "button";
    button.disabled = !affordable(neighbor.cost);
    button.addEventListener("click", () => {
      const previous = state;
      state = api.move(state, neighbor.id);
      if (previous !== state) {
        render("Arrivée à " + islandName(state.island) + ".");
        if (state.status === "playing") q("moves").querySelector("button:not(:disabled)")?.focus({preventScroll:true});
        else q("feedback").focus();
      }
    });
    q("moves").append(button);
  }
  const feedback = q("feedback");
  feedback.dataset.status = state.status;
  delete feedback.dataset.lossReason;
  let title = "", detail = message || "Le bateau est prêt à partir.";
  if (state.status === "won") {
    title = "Mission réussie !";
    detail = "Tous les colis sont livrés en " + duration(state.day) + ".";
  }
  if (state.status === "lost") {
    // The rules engine is authoritative. Explain which of its two terminal
    // conditions was reached without changing the state machine.
    const missed = state.cargo.filter(item => item.status !== "delivered" && state.day >= item.deadline);
    const exhausted = !neighbors.some(edge => state.day + edge.cost <= state.budget);
    const conditions = [];
    if (missed.length) conditions.push("Échéance non respectée : " + missed.map(item => item.label).join(", ") + ".");
    if (exhausted) {
      const remaining = state.budget - state.day;
      conditions.push(remaining === 0 ? "Le temps est écoulé." :
        "Il ne reste que " + duration(remaining) + ", insuffisant pour une autre traversée.");
    }
    feedback.dataset.lossReason = missed.length && exhausted ? "both" : missed.length ? "deadline" : exhausted ? "budget" : "unknown";
    title = missed.length ? "Échéance manquée" : exhausted ? "Temps insuffisant" : "Mission terminée";
    detail = conditions.join(" ") + " Essaie un autre trajet.";
  }
  q("feedback-title").textContent = title;
  q("feedback-detail").textContent = detail;
  q("result-actions").hidden = state.status === "playing";
  q("next").hidden = state.status !== "won" || state.mission === api.missions.length - 1;
}
function reset(mission) {
  state = api.start(mission);
  q("mission").value = String(mission);
  render("Mission prête.");
}
q("mission").addEventListener("change", () => reset(Number(q("mission").value)));
q("restart").addEventListener("click", () => reset(state.mission));
q("replay").addEventListener("click", () => {
  reset(state.mission);
  q("moves").querySelector("button:not(:disabled)")?.focus();
});
q("next").addEventListener("click", () => {
  reset(state.mission + 1);
  q("moves").querySelector("button:not(:disabled)")?.focus();
});
render();
