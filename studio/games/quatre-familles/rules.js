(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.QuatreFamilles = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Seize mots, quatre familles cachées de quatre mots par thème.
  // Sélectionner quatre mots puis valider : une famille exacte se
  // verrouille et révèle son thème, sinon une erreur est comptée
  // (avec l'indice « à un mot près » quand trois mots sont bons).
  const puzzles = [
    { name: "Première grille", groups: [
      { theme: "Instruments de musique", words: ["violon", "flûte", "trompette", "harpe"] },
      { theme: "Arbres", words: ["chêne", "érable", "saule", "bouleau"] },
      { theme: "Fromages", words: ["brie", "comté", "roquefort", "munster"] },
      { theme: "Planètes", words: ["Mars", "Vénus", "Jupiter", "Saturne"] } ] },
    { name: "Au jardin", groups: [
      { theme: "Légumes", words: ["carotte", "poireau", "courgette", "aubergine"] },
      { theme: "Oiseaux", words: ["mésange", "rouge-gorge", "hirondelle", "pinson"] },
      { theme: "Outils de jardin", words: ["bêche", "râteau", "sécateur", "arrosoir"] },
      { theme: "Fleurs", words: ["tulipe", "jonquille", "pivoine", "lavande"] } ] },
    { name: "En voyage", groups: [
      { theme: "Moyens de transport", words: ["train", "ferry", "montgolfière", "tramway"] },
      { theme: "Capitales européennes", words: ["Lisbonne", "Varsovie", "Athènes", "Dublin"] },
      { theme: "Objets de valise", words: ["passeport", "brosse à dents", "pyjama", "chargeur"] },
      { theme: "Mers et océans", words: ["Atlantique", "Pacifique", "Méditerranée", "Baltique"] } ] },
    { name: "À table", groups: [
      { theme: "Fruits", words: ["abricot", "figue", "prune", "coing"] },
      { theme: "Épices", words: ["cannelle", "muscade", "curcuma", "cardamome"] },
      { theme: "Ustensiles de cuisine", words: ["louche", "spatule", "passoire", "râpe"] },
      { theme: "Boissons chaudes", words: ["café", "thé", "cacao", "infusion"] } ] },
    { name: "Métiers et lieux", groups: [
      { theme: "Métiers de la santé", words: ["infirmière", "dentiste", "pharmacien", "sage-femme"] },
      { theme: "Lieux de spectacle", words: ["théâtre", "opéra", "cinéma", "cirque"] },
      { theme: "Sports de raquette", words: ["tennis", "badminton", "squash", "padel"] },
      { theme: "Pièces d'échecs", words: ["tour", "fou", "cavalier", "pion"] } ] },
    { name: "Grande grille", groups: [
      { theme: "Constellations", words: ["Orion", "Cassiopée", "Lyre", "Cygne"] },
      { theme: "Pierres précieuses", words: ["rubis", "saphir", "émeraude", "topaze"] },
      { theme: "Danses", words: ["valse", "tango", "salsa", "polka"] },
      { theme: "Monnaies", words: ["euro", "yen", "franc", "couronne"] } ] }
  ];
  // Ordre d'affichage fixe et mélangé (indices dans la liste aplatie).
  const ORDER = [5, 12, 1, 9, 14, 3, 7, 0, 10, 15, 4, 8, 2, 13, 6, 11];
  const ERRORS = 4;
  function words(puzzle) {
    const flat = puzzle.groups.flatMap(g => g.words);
    return ORDER.map(i => flat[i]);
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !puzzles[index]) throw new RangeError("Grille inconnue");
    return { index, selected: [], found: [], errors: ERRORS,
             history: [], status: "playing" };
  }
  function groupOf(state, word) {
    return puzzles[state.index].groups.findIndex(g => g.words.includes(word));
  }
  function toggle(state, word) {
    if (state.status !== "playing" || groupOf(state, word) < 0 ||
        state.found.includes(groupOf(state, word)))
      return { state, reason: "refused" };
    if (state.selected.includes(word))
      return { state: { ...state,
        selected: state.selected.filter(w => w !== word),
        history: [...state.history, { word, added: false }] },
        reason: "removed" };
    if (state.selected.length >= 4) return { state, reason: "full" };
    return { state: { ...state, selected: [...state.selected, word],
      history: [...state.history, { word, added: true }] }, reason: "added" };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    const selected = last.added
      ? state.selected.filter(w => w !== last.word)
      : [...state.selected, last.word];
    return { ...state, selected, history: state.history.slice(0, -1) };
  }
  function submit(state) {
    if (state.status !== "playing") return { state, reason: "refused" };
    if (state.selected.length !== 4) return { state, reason: "incomplete" };
    const groups = state.selected.map(w => groupOf(state, w));
    const counts = {};
    groups.forEach(g => { counts[g] = (counts[g] || 0) + 1; });
    const best = Math.max(...Object.values(counts));
    if (best === 4) {
      const found = [...state.found, groups[0]];
      return { state: { ...state, found, selected: [], history: [],
        status: found.length === 4 ? "won" : "playing" },
        reason: "found", group: groups[0] };
    }
    const errors = state.errors - 1;
    return { state: { ...state, errors, selected: [], history: [],
      status: errors > 0 ? "playing" : "lost" },
      reason: best === 3 ? "one-away" : "wrong" };
  }
  return { puzzles, ORDER, ERRORS, words, start, groupOf, toggle, undo, submit };
});
