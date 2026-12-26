(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Courrier = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  const islands = [
    { id: "port", name: "Port Azur", x: 14, y: 48 },
    { id: "dune", name: "Dune", x: 35, y: 19 },
    { id: "jade", name: "Jade", x: 35, y: 79 },
    { id: "phare", name: "Grand Phare", x: 65, y: 19 },
    { id: "brume", name: "Brume", x: 65, y: 79 },
    { id: "corail", name: "Corail", x: 86, y: 48 },
  ];
  const edges = [
    ["port", "dune", 2], ["port", "jade", 3], ["dune", "jade", 2],
    ["dune", "phare", 3], ["jade", "brume", 2], ["phare", "brume", 3],
    ["phare", "corail", 2], ["brume", "corail", 2],
  ];
  const missions = [
    { name: "Première traversée", start: "port", budget: 15, cargo: [
      { id: "a", label: "Courrier", from: "port", to: "phare", deadline: 8 },
      { id: "b", label: "Vivres", from: "dune", to: "corail", deadline: 11 },
      { id: "c", label: "Carte", from: "jade", to: "port", deadline: 15 },
    ] },
    { name: "Urgences du matin", start: "jade", budget: 14, cargo: [
      { id: "a", label: "Balise", from: "jade", to: "brume", deadline: 5 },
      { id: "b", label: "Pièces", from: "brume", to: "dune", deadline: 10 },
      { id: "c", label: "Médicaments", from: "phare", to: "port", deadline: 14 },
    ] },
    { name: "Les trois colis", start: "corail", budget: 16, cargo: [
      { id: "a", label: "Clé", from: "corail", to: "jade", deadline: 10 },
      { id: "b", label: "Outils", from: "phare", to: "port", deadline: 10 },
      { id: "c", label: "Lettres", from: "brume", to: "dune", deadline: 16 },
    ] },
  ];
  const capacity = 2;
  function neighbors(id) {
    return edges.flatMap(([a, b, cost]) => a === id ? [{ id: b, cost }] :
      b === id ? [{ id: a, cost }] : []);
  }
  function arrive(state) {
    const cargo = state.cargo.map(item => ({ ...item }));
    for (const item of cargo) {
      if (item.status === "aboard" && item.to === state.island && state.day <= item.deadline) {
        item.status = "delivered";
      }
    }
    let aboard = cargo.filter(item => item.status === "aboard").length;
    for (const item of cargo) {
      if (item.status === "waiting" && item.from === state.island &&
          aboard < capacity && state.day <= item.deadline) {
        item.status = "aboard";
        aboard++;
      }
    }
    let status = "playing";
    if (cargo.every(item => item.status === "delivered")) status = "won";
    else if (!neighbors(state.island).some(edge => state.day + edge.cost <= state.budget) ||
      cargo.some(item => item.status !== "delivered" && state.day >= item.deadline)) status = "lost";
    return { ...state, cargo, status };
  }
  function start(mission = 0) {
    if (!Number.isInteger(mission) || !missions[mission]) throw new RangeError("Mission inconnue");
    const level = missions[mission];
    return arrive({
      mission, island: level.start, day: 0, budget: level.budget,
      cargo: level.cargo.map(item => ({ ...item, status: "waiting" })),
      path: [level.start], status: "playing",
    });
  }
  function move(state, destination) {
    if (state.status !== "playing") return state;
    const edge = neighbors(state.island).find(item => item.id === destination);
    if (!edge || state.day + edge.cost > state.budget) return state;
    return arrive({ ...state, island: destination, day: state.day + edge.cost,
      path: [...state.path, destination] });
  }
  return { islands, edges, missions, capacity, neighbors, start, move };
});
