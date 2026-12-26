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
      { theme: "Légumes de cuisine", words: ["carotte", "poireau", "courgette", "aubergine"] },
      { theme: "Oiseaux", words: ["mésange", "rouge-gorge", "hirondelle", "pinson"] },
      { theme: "Outils de jardin", words: ["bêche", "râteau", "sécateur", "arrosoir"] },
      { theme: "Plantes à fleurs décoratives", words: ["tulipe", "jonquille", "pivoine", "lavande"] } ] },
    { name: "En voyage", groups: [
      { theme: "Moyens de transport", words: ["train", "ferry", "montgolfière", "tramway"] },
      { theme: "Capitales européennes", words: ["Lisbonne", "Varsovie", "Athènes", "Dublin"] },
      { theme: "Affaires à emporter en voyage", words: ["passeport", "brosse à dents", "pyjama", "chargeur"] },
      { theme: "Mers et océans", words: ["Atlantique", "Pacifique", "Méditerranée", "Baltique"] } ] },
    { name: "À table", groups: [
      { theme: "Fruits", words: ["abricot", "figue", "prune", "coing"] },
      { theme: "Épices", words: ["cannelle", "muscade", "curcuma", "cardamome"] },
      { theme: "Ustensiles de cuisine", words: ["louche", "spatule", "passoire", "râpe"] },
      { theme: "Boissons chaudes", words: ["café", "thé", "chocolat chaud", "infusion"] } ] },
    { name: "Métiers et lieux", groups: [
      { theme: "Métiers de la santé", words: ["infirmière", "dentiste", "pharmacien", "sage-femme"] },
      { theme: "Lieux de spectacle", words: ["théâtre", "opéra", "cinéma", "cirque"] },
      { theme: "Sports de raquette", words: ["tennis", "badminton", "squash", "padel"] },
      { theme: "Pièces et pions d’échecs", words: ["tour", "fou", "cavalier", "pion"] } ] },
    { name: "Grande grille", groups: [
      { theme: "Constellations", words: ["Orion", "Cassiopée", "Lyre", "Cygne"] },
      { theme: "Gemmes de joaillerie", words: ["rubis", "saphir", "émeraude", "topaze"] },
      { theme: "Danses", words: ["valse", "tango", "salsa", "polka"] },
      { theme: "Noms de monnaies", words: ["euro", "yen", "franc", "couronne"] } ] }
  ];
  // Keep the original display helper, but give each new play session an
  // independently shuffled layout to avoid repeating the same position key.
  const ORDER = Object.freeze([5,12,1,9,14,3,7,0,10,15,4,8,2,13,6,11]);
  puzzles.forEach(puzzle => {
    puzzle.groups.forEach(group => { Object.freeze(group.words); Object.freeze(group); });
    Object.freeze(puzzle.groups);
    Object.freeze(puzzle);
  });
  Object.freeze(puzzles);
  const ERRORS = 4;
  const HISTORY_LIMIT = 128;
  function words(puzzle, order = ORDER) {
    const flat = puzzle.groups.flatMap(g => g.words);
    return order.map(i => flat[i]);
  }
  function shuffled(random) {
    const order = Array.from({length:16}, (_,i) => i);
    for (let i=order.length-1;i>0;i--) {
      const j=Math.floor(random()*(i+1));
      [order[i],order[j]]=[order[j],order[i]];
    }
    return Object.freeze(order);
  }
  function start(index = 0, random = Math.random) {
    if (!Number.isInteger(index) || !puzzles[index]) throw new RangeError("Grille inconnue");
    return { index, order: shuffled(random), selected: [], found: [], errors: ERRORS,
      history: [], rejected: [], status: "playing" };
  }
  function groupOf(state, word) {
    return puzzles[state.index].groups.findIndex(g => g.words.includes(word));
  }
  function record(state, selected) {
    return {...state, selected, history: [...state.history,state.selected.slice()].slice(-HISTORY_LIMIT)};
  }
  function toggle(state, word) {
    if (state.status !== "playing" || state.errors <= 0 || groupOf(state, word) < 0 ||
        state.found.includes(groupOf(state, word))) return { state, reason: "refused" };
    if (state.selected.includes(word))
      return {state:record(state,state.selected.filter(w=>w!==word)),reason:"removed"};
    if (state.selected.length >= 4) return { state, reason: "full" };
    return {state:record(state,[...state.selected,word]),reason:"added"};
  }
  function undo(state) {
    if (state.status !== "playing" || !state.history.length) return state;
    return {...state, selected: state.history.at(-1).slice(), history: state.history.slice(0,-1)};
  }
  function submit(state) {
    if (state.status !== "playing" || state.errors <= 0) return {state,reason:"refused"};
    if (state.selected.length !== 4) return {state,reason:"incomplete"};
    const groups=state.selected.map(w=>groupOf(state,w));
    if(new Set(state.selected).size!==4||groups.some(g=>g<0||state.found.includes(g)))
      return {state,reason:"refused"};
    const counts=new Map();
    groups.forEach(g=>counts.set(g,(counts.get(g)||0)+1));
    const best=Math.max(...counts.values());
    if(best===4){
      const found=[...state.found,groups[0]];
      return {state:{...state,found,selected:[],history:[],status:found.length===4?"won":"playing"},
        reason:"found",group:groups[0]};
    }
    // A previous rejected combination is independent of selection order.
    // The player can modify it immediately without losing another attempt.
    const key=JSON.stringify([...state.selected].sort());
    if(state.rejected.includes(key))return {state,reason:"repeated"};
    const errors=state.errors-1;
    return {state:{...state,errors,selected:[],history:[],rejected:[...state.rejected,key],
      status:errors>0?"playing":"lost"},reason:best===3?"one-away":"wrong"};
  }
  return Object.freeze({puzzles,ORDER,ERRORS,words,start,groupOf,toggle,undo,submit});
});
