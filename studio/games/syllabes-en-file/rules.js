(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Syllabes = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Remettre les syllabes dans l'ordre pour former le mot de la
  // définition. Des syllabes leurres traînent dans la file.
  const rounds = [
    { clue: "Dessert glacé surtout composé de fruits, d'eau et de sucre, sans lait.",
      syllables: ["sor", "bet"], decoys: ["sa", "bon", "dé"] },
    { clue: "Instrument rond à peau tendue que l'on frappe avec des mains ou des baguettes.",
      syllables: ["tam", "bour"], decoys: ["ton", "ban", "dou"] },
    { clue: "Fruit orange à peau veloutée, qui contient un noyau.",
      syllables: ["a", "bri", "cot"], decoys: ["mi", "po", "ra"] },
    { clue: "Petit oiseau qui peut voler sur place pour boire le nectar des fleurs.",
      syllables: ["co", "li", "bri"], decoys: ["ca", "ri", "pin"] },
    { clue: "Grand mammifère gris à trompe et défenses.",
      syllables: ["é", "lé", "phant"], decoys: ["gi", "ra", "che"] },
    { clue: "Plante tropicale qui porte un régime de fruits jaunes et courbés.",
      syllables: ["ba", "na", "nier"], decoys: ["ne", "pa", "lier"] },
    { clue: "Navire conçu pour naviguer entièrement sous la surface de la mer.",
      syllables: ["sous-", "ma", "rin"], decoys: ["sur", "vo", "ton"] },
    { clue: "Reptile à longue langue, qui peut changer de couleur et bouger les yeux séparément.",
      syllables: ["ca", "mé", "lé", "on"], decoys: ["ma", "ra", "li"] }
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
  function start(index = 0, mode = "entrainement") {
    if (!Number.isInteger(index) || !rounds[index]) throw new RangeError("Manche inconnue");
    if(!["entrainement","defi"].includes(mode)) throw new RangeError("Mode inconnu");
    return { index, mode, placed: [], errors: 0, hints: 0, history: [], status: "playing" };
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
          { placed: state.placed, errors: state.errors, kind:"wrong" }],
        status: errors >= MAX_ERRORS ? "lost" : "playing" },
        reason: errors >= MAX_ERRORS ? "lost" : "wrong" };
    }
    const placed = [...state.placed, tileIndex];
    const won = placed.length === round.syllables.length;
    return { state: { ...state, placed,
      history: [...state.history,
        { placed: state.placed, errors: state.errors, kind:"placed" }],
      status: won ? "won" : "playing" },
      reason: won ? "won" : "placed" };
  }
  function hint(state) {
    const round = rounds[state.index];
    if (state.status !== "playing" || state.mode==="defi"&&state.hints>=1) return null;
    return round.syllables[state.placed.length] || null;
  }
  function reveal(state){
    const text=hint(state);
    return text?{state:state.mode==="defi"?{...state,hints:state.hints+1}:state,text}:{state,text:null};
  }
  function canUndo(state){
    if(!state.history.length)return false;
    return state.mode==="entrainement"||(state.status==="playing"&&state.history.at(-1).kind==="placed");
  }
  function wordOf(round) { return round.syllables.join(""); }
  function undo(state) {
    if (!canUndo(state)) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, placed:last.placed, errors:last.errors, history: state.history.slice(0, -1),
             status: "playing" };
  }
  return { rounds, MAX_ERRORS, tilesOf, start, pick, hint, reveal, canUndo, wordOf, undo };
});
