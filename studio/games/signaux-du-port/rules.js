(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Signaux = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Grille 4x4 de lampes du port. Toucher une lampe inverse toute sa
  // ligne et toute sa colonne. But : allumer les seize lampes sans
  // dépasser le nombre de touches autorisé.
  const levels = [
    { name: "Premier quai", budget: 5, start: "0110101011000001" },
    { name: "Marée basse", budget: 6, start: "1011110111100111" },
    { name: "Brouillard léger", budget: 7, start: "1000101011001111" },
    { name: "Chenal étroit", budget: 7, start: "1001110111111111" },
    { name: "Nuit sans lune", budget: 8, start: "0011011111101100" },
    { name: "Grand phare", budget: 9, start: "0010110100101010" }
  ];
  const SIZE = 4;
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Quai inconnu");
    return { index, lamps: levels[index].start.split("").map(Number),
             presses: 0, history: [], status: "playing" };
  }
  function toggled(lamps, cell) {
    const row = Math.floor(cell / SIZE), col = cell % SIZE;
    return lamps.map((v, i) =>
      (Math.floor(i / SIZE) === row || i % SIZE === col) ? v ^ 1 : v);
  }
  function litCount(state) { return state.lamps.reduce((a, b) => a + b, 0); }
  function press(state, cell) {
    if (state.status !== "playing" || !Number.isInteger(cell) ||
        cell < 0 || cell >= SIZE * SIZE)
      return { state, reason: "refused" };
    const lamps = toggled(state.lamps, cell);
    const presses = state.presses + 1;
    const won = lamps.every(v => v === 1);
    const lost = !won && presses >= levels[state.index].budget;
    return { state: { ...state, lamps, presses,
      history: [...state.history, { lamps: state.lamps, presses: state.presses }],
      status: won ? "won" : lost ? "lost" : "playing" },
      reason: won ? "won" : lost ? "lost" : "pressed" };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, ...last, history: state.history.slice(0, -1),
             status: "playing" };
  }
  return { levels, SIZE, start, toggled, litCount, press, undo };
});
