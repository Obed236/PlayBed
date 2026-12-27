(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.JardinSaisons = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Jardin des saisons : planification de floraisons sur un petit
  // calendrier. On choisit quand planter chaque graine, dans quel
  // parterre, pour que les fleurs soient ouvertes les semaines
  // demandées. Chaque espèce a une durée de croissance, une durée
  // de floraison, une fenêtre de lumière saisonnière et un coût
  // en eau. Graines et eau sont limitées, un parterre ne porte
  // qu'une plante à la fois, de la plantation à la fin de la
  // floraison. Distinct des Toits du soleil (capteurs et récolte
  // de lumière) et de Cuisine en cadence (postes et échéances) :
  // ici, la décision est le moment de planter.
  const SPECIES = {
    perce:     { name: "Perce-neige", short: "Pe", growth: 1, bloom: 2,
                 light: [1, 2], water: 1, color: "#eef4ff" },
    tulipe:    { name: "Tulipe", short: "Tu", growth: 2, bloom: 2,
                 light: [2, 3], water: 2, color: "#ff8fab" },
    lavande:   { name: "Lavande", short: "La", growth: 3, bloom: 3,
                 light: [3, 4], water: 2, color: "#b79ced" },
    tournesol: { name: "Tournesol", short: "To", growth: 2, bloom: 2,
                 light: [4, 4], water: 3, color: "#ffd166" },
    aster:     { name: "Aster", short: "As", growth: 2, bloom: 2,
                 light: [1, 2], water: 2, color: "#9ad1ff" },
    souci:     { name: "Souci", short: "So", growth: 1, bloom: 3,
                 light: [2, 4], water: 3, color: "#ffb35c" }
  };
  // requests : semaine (0 = première) -> nombre minimal de fleurs
  // ouvertes cette semaine-là. light : lumière de chaque semaine.
  const LEVELS = [
    { name: "Premier printemps", weeks: 8, beds: 2,
      light: [1, 1, 2, 2, 2, 3, 3, 3],
      seeds: { perce: 2, tulipe: 2 }, water: 5,
      requests: { 2: 1, 5: 1 } },
    { name: "Fenêtre de lumière", weeks: 9, beds: 2,
      light: [1, 2, 2, 3, 3, 4, 4, 3, 2],
      seeds: { perce: 2, tulipe: 2, lavande: 1, souci: 1 }, water: 9,
      requests: { 3: 1, 6: 2 } },
    { name: "Relais des saisons", weeks: 10, beds: 3,
      light: [1, 1, 2, 2, 3, 3, 4, 4, 3, 2],
      seeds: { perce: 2, tulipe: 2, lavande: 2, aster: 1 }, water: 10,
      requests: { 2: 1, 5: 2, 8: 1 } },
    { name: "Plein été compté", weeks: 10, beds: 3,
      light: [2, 2, 3, 3, 4, 4, 4, 3, 3, 2],
      seeds: { tulipe: 2, lavande: 2, tournesol: 2, souci: 1 }, water: 11,
      requests: { 4: 2, 7: 2 } },
    { name: "Automne tardif", weeks: 11, beds: 3,
      light: [2, 3, 3, 4, 4, 3, 3, 2, 2, 1, 1],
      seeds: { lavande: 2, tournesol: 1, aster: 3, souci: 2 }, water: 12,
      requests: { 5: 2, 8: 2, 10: 1 } },
    { name: "Année entière", weeks: 12, beds: 4,
      light: [1, 1, 2, 2, 3, 3, 4, 4, 3, 2, 2, 1],
      seeds: { perce: 2, tulipe: 2, lavande: 2, tournesol: 2,
               aster: 2, souci: 1 }, water: 14,
      requests: { 2: 1, 5: 2, 8: 2, 11: 1 } }
  ];
  const MAX_CHECKS = 3;
  function levelAt(index) {
    if (!Number.isInteger(index) || !LEVELS[index])
      throw new RangeError("Niveau inconnu");
    return LEVELS[index];
  }
  function bloomSpan(species, start) {
    const sp = SPECIES[species];
    return [start + sp.growth, start + sp.growth + sp.bloom - 1];
  }
  function endWeek(species, start) { return bloomSpan(species, start)[1]; }
  function lightOk(level, species, start) {
    const sp = SPECIES[species], span = bloomSpan(species, start);
    for (let w = span[0]; w <= span[1]; w++)
      if (level.light[w] < sp.light[0] || level.light[w] > sp.light[1])
        return false;
    return true;
  }
  function clone(state) {
    return { index: state.index,
      plantings: state.plantings.map(p => ({ ...p })),
      checks: state.checks, status: state.status,
      recoveryUsed: state.recoveryUsed === true,
      history: state.history.map(h => h.map(p => ({ ...p }))) };
  }
  function start(index) {
    levelAt(index);
    return { index, plantings: [], checks: 0,
             status: "playing", recoveryUsed: false, history: [] };
  }
  function usedSeeds(state, species) {
    return state.plantings.filter(p => p.species === species).length;
  }
  function usedWater(state) {
    return state.plantings.reduce(
      (sum, p) => sum + SPECIES[p.species].water, 0);
  }
  // Raison de refus d'une plantation, ou null si elle est légale.
  function refusal(state, species, bed, week) {
    const level = levelAt(state.index);
    if (state.status !== "playing") return "finished";
    if (!Object.hasOwn(SPECIES, species) ||
        !Object.hasOwn(level.seeds, species)) return "species";
    if (!Number.isInteger(bed) || bed < 0 || bed >= level.beds)
      return "bed";
    if (!Number.isInteger(week) || week < 0 || week >= level.weeks)
      return "calendar";
    if (endWeek(species, week) >= level.weeks) return "calendar";
    if (!lightOk(level, species, week)) return "light";
    if (usedSeeds(state, species) >= level.seeds[species]) return "seed";
    if (usedWater(state) + SPECIES[species].water > level.water)
      return "water";
    const end = endWeek(species, week);
    if (state.plantings.some(p => p.bed === bed &&
        !(end < p.start || endWeek(p.species, p.start) < week)))
      return "overlap";
    return null;
  }
  function plant(state, species, bed, week) {
    const why = refusal(state, species, bed, week);
    if (why) return { state, reason: "refused", why };
    const next = clone(state);
    next.history.push(state.plantings.map(p => ({ ...p })));
    next.plantings.push({ species, bed, start: week });
    return { state: next, reason: "planted" };
  }
  function plantingAt(state, bed, week) {
    return state.plantings.find(p => p.bed === bed &&
      week >= p.start && week <= endWeek(p.species, p.start)) || null;
  }
  function removeAt(state, bed, week) {
    if (state.status !== "playing") return { state, reason: "refused" };
    const target = plantingAt(state, bed, week);
    if (!target) return { state, reason: "refused" };
    const next = clone(state);
    next.history.push(state.plantings.map(p => ({ ...p })));
    next.plantings = next.plantings.filter(p => p !==
      next.plantings.find(q => q.species === target.species &&
        q.bed === target.bed && q.start === target.start));
    return { state: next, reason: "removed" };
  }
  // Règle de récupération (une seule par niveau) : après la
  // troisième validation ratée, annuler rouvre le niveau une
  // unique fois, avec une seule validation restante (compteur
  // borné à MAX_CHECKS - 1, jamais négatif à l'affichage). Le
  // flag recoveryUsed est consommé à cette réouverture et n'est
  // jamais réinitialisé par un undo ordinaire : un nouvel échec
  // est alors une défaite définitive jusqu'à Recommencer (start
  // remet le flag à false). Victoire et défaite définitive sont
  // terminales : undo y est sans effet. Sans coup à annuler,
  // une défaite ne peut pas être récupérée.
  function canUndo(state) {
    if (!state.history.length) return false;
    if (state.status === "playing") return true;
    return state.status === "lost" && state.recoveryUsed !== true;
  }
  function isTerminal(state) {
    return state.status === "won" ||
      (state.status === "lost" && !canUndo(state));
  }
  function undo(state) {
    if (!canUndo(state)) return state;
    const next = clone(state);
    next.plantings = next.history.pop();
    if (next.status === "lost") {
      next.checks = MAX_CHECKS - 1;
      next.recoveryUsed = true;
    }
    next.status = "playing";
    return next;
  }
  function bloomsPerWeek(state) {
    const level = levelAt(state.index);
    const counts = Array(level.weeks).fill(0);
    for (const p of state.plantings) {
      const span = bloomSpan(p.species, p.start);
      for (let w = span[0]; w <= span[1]; w++) counts[w]++;
    }
    return counts;
  }
  function requestsMet(state) {
    const level = levelAt(state.index), counts = bloomsPerWeek(state);
    return Object.entries(level.requests)
      .every(([week, need]) => counts[Number(week)] >= need);
  }
  function check(state) {
    if (state.status !== "playing") return { state, reason: "refused" };
    const next = clone(state);
    if (requestsMet(next)) {
      next.status = "won";
      return { state: next, reason: "won" };
    }
    next.checks++;
    if (next.checks >= MAX_CHECKS) {
      next.status = "lost";
      return { state: next, reason: "lost" };
    }
    return { state: next, reason: "wrong" };
  }
  // Oracle : cherche un complément de plantations qui satisfait
  // toutes les demandes depuis l'état courant, en respectant
  // graines, eau, parterres et lumière. Retourne la liste des
  // plantations à ajouter, ou null si c'est impossible.
  function solveFrom(state) {
    const level = levelAt(state.index);
    const candidates = [];
    for (const species of Object.keys(level.seeds))
      for (let bed = 0; bed < level.beds; bed++)
        for (let week = 0; week < level.weeks; week++)
          if (!refusal(state, species, bed, week))
            candidates.push({ species, bed, start: week });
    const chosen = [];
    function legalWithChosen(p) {
      const probe = { index: state.index,
        plantings: state.plantings.concat(chosen),
        checks: 0, status: "playing", recoveryUsed: false,
        history: [] };
      return !refusal(probe, p.species, p.bed, p.start);
    }
    function search() {
      const probe = { index: state.index,
        plantings: state.plantings.concat(chosen),
        checks: 0, status: "playing", recoveryUsed: false,
        history: [] };
      const counts = bloomsPerWeek(probe);
      const unmet = Object.entries(level.requests)
        .find(([week, need]) => counts[Number(week)] < need);
      if (!unmet) return true;
      const week = Number(unmet[0]);
      for (const p of candidates) {
        const span = bloomSpan(p.species, p.start);
        if (week < span[0] || week > span[1]) continue;
        if (!legalWithChosen(p)) continue;
        chosen.push(p);
        if (search()) return true;
        chosen.pop();
      }
      return false;
    }
    return search() ? chosen.slice() : null;
  }
  function hint(state) {
    if (state.status !== "playing") return null;
    if (requestsMet(state)) return { type: "validate" };
    const completion = solveFrom(state);
    if (completion && completion.length)
      return { type: "plant", ...completion[0] };
    if (state.plantings.length)
      return { type: "remove",
               ...state.plantings[state.plantings.length - 1] };
    return null;
  }
  return { SPECIES, LEVELS, levels: LEVELS, MAX_CHECKS,
           levelAt, bloomSpan, endWeek, lightOk, start, refusal,
           plant, plantingAt, removeAt, undo, canUndo, isTerminal,
           bloomsPerWeek,
           requestsMet, check, solveFrom, hint,
           usedSeeds, usedWater };
});
