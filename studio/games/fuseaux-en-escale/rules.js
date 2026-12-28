"use strict";
/* Fuseaux en escale : logique pure, sans DOM.
   Le joueur choisit l'heure de départ UTC et la durée de chaque
   escale. Chaque étape doit tomber dans sa fenêtre locale, et la
   durée totale du voyage ne doit pas dépasser le budget. Les
   décalages affichés font foi : ce sont ceux du jeu, sans heure
   d'été ni changement de date à gérer. */
(function (global) {
  var MAX_ATTEMPTS = 3;

  /* windows : [début inclus, fin exclue) en heure locale.
     flights[i] : durée du vol de l'étape i vers l'étape i + 1. */
  var LEVELS = [
    { name: "Premier saut", layoverMax: 3, budget: 16,
      stops: [
        { city: "Almaty", offset: 6, window: [4, 8] },
        { city: "Jakarta", offset: 7, window: [10, 14] },
        { city: "Brisbane", offset: 10, window: [1, 5] }
      ],
      flights: [3, 8] },
    { name: "Cap sur l'Atlantique", layoverMax: 3, budget: 22,
      stops: [
        { city: "Anchorage", offset: -9, window: [20, 24] },
        { city: "Denver", offset: -7, window: [0, 4] },
        { city: "São Paulo", offset: -3, window: [16, 20] },
        { city: "Açores", offset: -1, window: [1, 5] }
      ],
      flights: [5, 6, 4] },
    { name: "Nuit sur le Pacifique", layoverMax: 4, budget: 29,
      stops: [
        { city: "Jakarta", offset: 7, window: [8, 11] },
        { city: "Séoul", offset: 9, window: [15, 18] },
        { city: "Nouméa", offset: 11, window: [6, 9] },
        { city: "Auckland", offset: 12, window: [17, 20] }
      ],
      flights: [7, 7, 6] },
    { name: "Quatre fuseaux", layoverMax: 3, budget: 28,
      stops: [
        { city: "São Paulo", offset: -3, window: [20, 23] },
        { city: "Madrid", offset: 1, window: [8, 11] },
        { city: "Istanbul", offset: 3, window: [14, 17] },
        { city: "Tachkent", offset: 5, window: [2, 5] },
        { city: "Bangkok", offset: 7, window: [7, 10] }
      ],
      flights: [7, 5, 5, 4] },
    { name: "Le long détour", layoverMax: 4, budget: 41,
      stops: [
        { city: "Santiago", offset: -4, window: [20, 23] },
        { city: "São Paulo", offset: -3, window: [5, 8] },
        { city: "Reykjavik", offset: 0, window: [15, 18] },
        { city: "Tachkent", offset: 5, window: [10, 13] },
        { city: "Séoul", offset: 9, window: [2, 5] }
      ],
      flights: [6, 8, 8, 8] },
    { name: "Tour du cadran", layoverMax: 3, budget: 46,
      stops: [
        { city: "Santiago", offset: -4, window: [16, 19] },
        { city: "Lisbonne", offset: 0, window: [3, 6] },
        { city: "Nairobi", offset: 3, window: [17, 20] },
        { city: "Almaty", offset: 6, window: [6, 9] },
        { city: "Singapour", offset: 8, window: [15, 18] },
        { city: "Nouméa", offset: 11, window: [1, 4] }
      ],
      flights: [9, 8, 5, 4, 8] }
  ];

  function mod24(h) { return ((h % 24) + 24) % 24; }
  function isInt(v) { return typeof v === "number" && isFinite(v) &&
    Math.floor(v) === v; }
  function levelAt(index) {
    if (!isInt(index) || index < 0 || index >= LEVELS.length)
      return null;
    return LEVELS[index];
  }
  function cloneChoices(state) {
    return { departure: state.departure,
             layovers: state.layovers.slice() };
  }

  function evaluate(level, departure, layovers) {
    var stops = [], t = departure, i, local;
    for (i = 0; i < level.stops.length; i++) {
      if (i > 0) t += level.flights[i - 1];
      local = mod24(t + level.stops[i].offset);
      stops.push({
        city: level.stops[i].city, offset: level.stops[i].offset,
        window: level.stops[i].window.slice(), local: local,
        utc: mod24(t),
        ok: local >= level.stops[i].window[0] &&
            local < level.stops[i].window[1]
      });
      if (i > 0 && i < level.stops.length - 1) t += layovers[i - 1];
    }
    var flightTotal = level.flights.reduce(function (a, b) {
      return a + b; }, 0);
    var layoverTotal = layovers.reduce(function (a, b) {
      return a + b; }, 0);
    var total = flightTotal + layoverTotal;
    var allOk = stops.every(function (s) { return s.ok; });
    return { stops: stops, total: total, budget: level.budget,
             budgetOk: total <= level.budget,
             solved: allOk && total <= level.budget };
  }

  /* Oracle exhaustif : toutes les combinaisons départ UTC et
     escales. Sert aux tests et à l'indice. */
  function oracle(level) {
    var solutions = [], dep;
    var count = level.stops.length - 2;
    function rec(pos, acc) {
      if (pos === count) {
        if (evaluate(level, dep, acc).solved)
          solutions.push({ departure: dep, layovers: acc.slice() });
        return;
      }
      for (var i = 1; i <= level.layoverMax; i++) {
        acc.push(i); rec(pos + 1, acc); acc.pop();
      }
    }
    for (dep = 0; dep < 24; dep++) rec(0, []);
    return solutions;
  }

  function createState(levelIndex) {
    var level = levelAt(levelIndex);
    if (!level) return null;
    var sol = oracle(level)[0];
    var layovers = [];
    for (var i = 0; i < level.stops.length - 2; i++) layovers.push(1);
    return {
      levelIndex: levelIndex,
      /* Départ initial décalé de la solution : jamais résolu
         d'emblée, vérifié par les tests. */
      departure: mod24(sol.departure + 6),
      layovers: layovers,
      attempts: 0, hints: 0, status: "playing", history: []
    };
  }

  function snapshot(state) {
    state.history.push(cloneChoices(state));
    if (state.history.length > 200) state.history.shift();
  }
  function canPlay(state) {
    return !!state && state.status === "playing";
  }

  function setDeparture(state, hour) {
    if (!canPlay(state) || !isInt(hour)) return false;
    hour = mod24(hour);
    if (hour === state.departure) return false;
    snapshot(state); state.departure = hour; return true;
  }
  function shiftDeparture(state, delta) {
    if (!canPlay(state) || !isInt(delta)) return false;
    return setDeparture(state, state.departure + delta);
  }
  function setLayover(state, index, hours) {
    if (!canPlay(state) || !isInt(index) || !isInt(hours))
      return false;
    var level = levelAt(state.levelIndex);
    if (index < 0 || index >= state.layovers.length) return false;
    if (hours < 1 || hours > level.layoverMax) return false;
    if (hours === state.layovers[index]) return false;
    snapshot(state); state.layovers[index] = hours; return true;
  }
  function undo(state) {
    if (!canPlay(state) || state.history.length === 0) return false;
    var prev = state.history.pop();
    state.departure = prev.departure;
    state.layovers = prev.layovers.slice();
    return true;
  }

  /* Indice : applique la première valeur qui diffère de la
     solution unique. Renvoie une description ou null. */
  function hint(state) {
    if (!canPlay(state)) return null;
    var level = levelAt(state.levelIndex);
    var sol = oracle(level)[0];
    if (state.departure !== sol.departure) {
      snapshot(state); state.departure = sol.departure;
      state.hints++;
      return { kind: "departure", value: sol.departure };
    }
    for (var i = 0; i < state.layovers.length; i++) {
      if (state.layovers[i] !== sol.layovers[i]) {
        snapshot(state); state.layovers[i] = sol.layovers[i];
        state.hints++;
        return { kind: "layover", index: i,
                 city: level.stops[i + 1].city,
                 value: sol.layovers[i] };
      }
    }
    return null;
  }

  function validate(state) {
    if (!canPlay(state)) return null;
    var level = levelAt(state.levelIndex);
    var result = evaluate(level, state.departure, state.layovers);
    if (result.solved) {
      state.status = "won";
    } else {
      state.attempts++;
      if (state.attempts >= MAX_ATTEMPTS) state.status = "lost";
    }
    return result;
  }

  function formatHour(h) {
    return (h < 10 ? "0" : "") + h + " h";
  }
  function formatOffset(offset) {
    if (offset === 0) return "UTC";
    return "UTC" + (offset > 0 ? "+" : "-") + Math.abs(offset);
  }

  var api = {
    LEVELS: LEVELS, MAX_ATTEMPTS: MAX_ATTEMPTS,
    mod24: mod24, levelAt: levelAt, evaluate: evaluate,
    oracle: oracle, createState: createState,
    setDeparture: setDeparture, shiftDeparture: shiftDeparture,
    setLayover: setLayover, undo: undo, hint: hint,
    validate: validate, formatHour: formatHour,
    formatOffset: formatOffset
  };
  global.FuseauxRules = api;
  if (typeof module !== "undefined" && module.exports)
    module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
