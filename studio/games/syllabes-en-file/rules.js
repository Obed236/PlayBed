(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Syllabes = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Remettre les syllabes dans l'ordre pour former le mot de la
  // définition. Des syllabes leurres traînent dans la file.
  const rounds = [
    { clue: "Fruit jaune et courbé, en grappe sur son régime.",
      syllables: ["ba", "na", "ne"], decoys: ["po", "ri"] },
    { clue: "Insecte coloré qui butine de fleur en fleur.",
      syllables: ["pa", "pi", "llon"], decoys: ["mo", "tu"] },
    { clue: "Grand mammifère gris à trompe et défenses.",
      syllables: ["é", "lé", "phant"], decoys: ["gi", "ra"] },
    { clue: "Instrument à cordes que l'on pince ou gratte.",
      syllables: ["gui", "ta", "re"], decoys: ["vio", "lon"] },
    { clue: "Légume orange que les lapins adorent croquer.",
      syllables: ["ca", "ro", "tte"], decoys: ["po", "me"] },
    { clue: "Bateau qui navigue sous la surface de la mer.",
      syllables: ["sous-", "ma", "rin"], decoys: ["vo", "lier"] },
    { clue: "Petit animal qui tisse sa toile dans les coins.",
      syllables: ["a", "rai", "gnée"], decoys: ["mou", "che"] },
    { clue: "Dessert glacé servi en boule ou en bâtonnet.",
      syllables: ["sor", "bet"], decoys: ["gla", "çon", "crè"] }
  ];
  const MAX_ERRORS = 3;
  function tilesOf(round) {
    // Ordre d'affichage fixe et mélangé, leurres compris.
    const all = [...round.syllables.map((s, i) => ({ text: s, order: i })),
                 ...round.decoys.map(s => ({ text: s, order: -1 }))];
    const seed = round.clue.length;
    return all.map((t, i) => ({ ...t, key: (i * 7 + seed) % 11 }))
              .sort((a, b) => a.key - b.key || a.text.localeCompare(b.text))
              .map(({ text, order }) => ({ text, order }));
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !rounds[index]) throw new RangeError("Manche inconnue");
    return { index, placed: [], errors: 0, history: [], status: "playing" };
  }
  function pick(state, tileIndex) {
    const round = rounds[state.index];
    const tiles = tilesOf(round);
    if (state.status !== "playing" || !Number.isInteger(tileIndex) ||
        !tiles[tileIndex] || state.placed.includes(tileIndex))
      return { state, reason: "refused" };
    const expected = state.placed.length;
    if (tiles[tileIndex].order !== expected) {
      const errors = state.errors + 1;
      return { state: { ...state, errors,
        history: [...state.history,
          { placed: state.placed, errors: state.errors }],
        status: errors >= MAX_ERRORS ? "lost" : "playing" },
        reason: errors >= MAX_ERRORS ? "lost" : "wrong" };
    }
    const placed = [...state.placed, tileIndex];
    const won = placed.length === round.syllables.length;
    return { state: { ...state, placed,
      history: [...state.history,
        { placed: state.placed, errors: state.errors }],
      status: won ? "won" : "playing" },
      reason: won ? "won" : "placed" };
  }
  function hint(state) {
    const round = rounds[state.index];
    if (state.status !== "playing") return null;
    return round.syllables[state.placed.length] || null;
  }
  function wordOf(round) { return round.syllables.join(""); }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, ...last, history: state.history.slice(0, -1),
             status: "playing" };
  }
  return { rounds, MAX_ERRORS, tilesOf, start, pick, hint, wordOf, undo };
});
