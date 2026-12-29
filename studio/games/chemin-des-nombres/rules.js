"use strict";
/* Chemin des nombres : logique pure, sans DOM.
   Compléter une grille avec les nombres de 1 à N, chacun
   exactement une fois. Chaque nombre doit toucher le
   précédent et le suivant par un côté ou par un coin
   (voisins du roi). Les indices affichés sont fixes et
   non modifiables. Chaque niveau a exactement une
   solution, prouvée par l'oracle ci-dessous.
   Validation libre et illimitée : les conflits d'adjacence
   sont signalés en direct et corrigeables sans perte, donc
   valider ne consomme aucun essai et ne fait jamais perdre. */
(function (global) {

  /* rows, cols, clues et solution en tableaux plats ligne
     par ligne ; 0 = case vide dans les indices. */
  var LEVELS = [
    { name: "Premier chemin", rows: 4, cols: 4,
      clues: [0,0,6,0, 10,11,0,0, 14,0,0,0, 16,13,0,1],
      solution: [9,8,6,5, 10,11,7,4, 14,15,12,3, 16,13,2,1] },
    { name: "Le gué", rows: 4, cols: 5,
      clues: [2,0,0,0,0, 0,1,0,0,8, 0,0,15,0,10,
              18,20,16,0,11],
      solution: [2,4,5,6,7, 3,1,14,9,8, 19,17,15,13,10,
                 18,20,16,12,11] },
    { name: "La clairière", rows: 5, cols: 5,
      clues: [0,7,0,0,0, 5,0,0,0,12, 0,25,0,20,0,
              3,0,24,0,15, 2,1,0,0,0],
      solution: [6,7,9,10,11, 5,8,21,13,12, 4,25,22,20,14,
                 3,23,24,19,15, 2,1,18,17,16] },
    { name: "Le sentier", rows: 5, cols: 6,
      clues: [0,0,0,0,0,7, 0,19,20,0,9,0, 0,21,0,0,10,0,
              0,0,27,28,1,0, 23,0,30,0,0,2],
      solution: [16,15,14,13,8,7, 17,19,20,12,9,6,
                 18,21,26,11,10,5, 22,25,27,28,1,4,
                 23,24,30,29,3,2] },
    { name: "La traversée", rows: 6, cols: 6,
      clues: [0,1,0,7,27,0, 0,5,0,0,0,0, 0,0,0,34,36,24,
              10,0,0,33,0,0, 0,0,0,32,22,0, 0,0,14,18,0,20],
      solution: [2,1,6,7,27,26, 3,5,8,29,28,25,
                 4,9,30,34,36,24, 10,16,31,33,35,23,
                 11,15,17,32,22,21, 12,13,14,18,19,20] },
    { name: "Le grand chemin", rows: 6, cols: 7,
      clues: [3,0,1,8,9,0,42, 0,0,0,0,0,40,0,
              0,0,0,0,37,36,0, 13,0,0,24,0,0,34,
              0,0,21,0,0,31,0, 0,17,0,0,26,0,29],
      solution: [3,2,1,8,9,39,42, 4,6,7,10,38,40,41,
                 5,12,11,23,37,36,35, 13,14,22,24,32,33,34,
                 15,18,21,25,27,31,30, 16,17,19,20,26,28,29] }
  ];

  function isInt(v) { return typeof v === "number" && isFinite(v) &&
    Math.floor(v) === v; }
  function levelAt(index) {
    if (!isInt(index) || index < 0 || index >= LEVELS.length)
      return null;
    return LEVELS[index];
  }
  function size(level) { return level.rows * level.cols; }
  function rowOf(level, cell) { return Math.floor(cell / level.cols); }
  function colOf(level, cell) { return cell % level.cols; }
  function isClue(level, cell) { return level.clues[cell] > 0; }

  /* Voisins du roi : distance de Chebyshev exactement 1. */
  function adjacent(level, a, b) {
    if (a === b) return false;
    return Math.max(Math.abs(rowOf(level, a) - rowOf(level, b)),
                    Math.abs(colOf(level, a) - colOf(level, b))) === 1;
  }
  function chebyshev(level, a, b) {
    return Math.max(Math.abs(rowOf(level, a) - rowOf(level, b)),
                    Math.abs(colOf(level, a) - colOf(level, b)));
  }

  /* Évalue une grille (0 = vide) sans révéler la solution :
     conflits = paires (n, n+1) placées mais non voisines. */
  function evaluate(level, grid) {
    var n = size(level), pos = {}, filled = 0, i, v;
    var distinct = true, cluesOk = true, valuesOk = true;
    for (i = 0; i < n; i++) {
      v = grid[i];
      if (level.clues[i] > 0 && v !== level.clues[i])
        cluesOk = false;
      if (!v) continue;
      filled++;
      if (!isInt(v) || v < 1 || v > n) { valuesOk = false; continue; }
      if (pos[v] !== undefined) distinct = false;
      else pos[v] = i;
    }
    var conflicts = [];
    for (v = 1; v < n; v++) {
      if (pos[v] !== undefined && pos[v + 1] !== undefined &&
          !adjacent(level, pos[v], pos[v + 1]))
        conflicts.push([v, v + 1]);
    }
    var complete = filled === n;
    return { filled: filled, total: n, complete: complete,
             distinct: distinct, cluesOk: cluesOk,
             valuesOk: valuesOk, conflicts: conflicts,
             solved: complete && distinct && cluesOk && valuesOk &&
                     conflicts.length === 0 };
  }

  /* Oracle exhaustif : placement séquentiel de 1 à N, voisins
     du roi, élagage par distance de Chebyshev jusqu'au
     prochain indice. Comptage plafonné à cap (2 par défaut) ;
     renvoie aussi la première solution trouvée. */
  function search(level, cap) {
    var n = size(level), cluePos = {}, grid = [], i;
    for (i = 0; i < n; i++) {
      grid.push(level.clues[i]);
      if (level.clues[i] > 0) cluePos[level.clues[i]] = i;
    }
    var count = 0, first = null;
    function nextClue(from) {
      for (var m = from; m <= n; m++)
        if (cluePos[m] !== undefined) return m;
      return 0;
    }
    function dfs(value, last) {
      if (count >= cap) return;
      if (value > n) {
        count++;
        if (!first) first = grid.slice();
        return;
      }
      if (cluePos[value] !== undefined) {
        var cell = cluePos[value];
        if (last >= 0 && !adjacent(level, last, cell)) return;
        dfs(value + 1, cell);
        return;
      }
      var upcoming = nextClue(value + 1);
      var r, c, dr, dc, cand;
      function tryCell(cell) {
        if (grid[cell]) return;
        if (upcoming &&
            chebyshev(level, cell, cluePos[upcoming]) >
              upcoming - value) return;
        grid[cell] = value;
        dfs(value + 1, cell);
        grid[cell] = 0;
      }
      if (last < 0) {
        for (cand = 0; cand < n && count < cap; cand++) tryCell(cand);
      } else {
        r = rowOf(level, last); c = colOf(level, last);
        for (dr = -1; dr <= 1 && count < cap; dr++)
          for (dc = -1; dc <= 1 && count < cap; dc++) {
            if (!dr && !dc) continue;
            if (r + dr < 0 || r + dr >= level.rows ||
                c + dc < 0 || c + dc >= level.cols) continue;
            tryCell((r + dr) * level.cols + (c + dc));
          }
      }
    }
    dfs(1, -1);
    return { count: count, solution: first };
  }
  function countSolutions(level, cap) {
    return search(level, cap || 2).count;
  }
  function solve(level) { return search(level, 1).solution; }

  function createState(levelIndex) {
    var level = levelAt(levelIndex);
    if (!level) return null;
    return { levelIndex: levelIndex,
             grid: level.clues.slice(),
             hints: 0, validations: 0, status: "playing",
             history: [] };
  }
  function snapshot(state) {
    state.history.push(state.grid.slice());
    if (state.history.length > 400) state.history.shift();
  }
  function canPlay(state) {
    return !!state && state.status === "playing";
  }
  /* Plus petit nombre pas encore placé : suggestion. */
  function nextSuggested(state) {
    var level = levelAt(state.levelIndex), n = size(level);
    for (var v = 1; v <= n; v++)
      if (state.grid.indexOf(v) < 0) return v;
    return 0;
  }

  /* Place value sur cell. Refuse les cases indices et les
     valeurs indices. Si la valeur était ailleurs, elle
     déménage ; la valeur remplacée retourne dans la réserve. */
  function place(state, cell, value) {
    if (!canPlay(state) || !isInt(cell) || !isInt(value))
      return false;
    var level = levelAt(state.levelIndex), n = size(level);
    if (cell < 0 || cell >= n || value < 1 || value > n)
      return false;
    if (isClue(level, cell)) return false;
    if (level.clues.indexOf(value) >= 0) return false;
    if (state.grid[cell] === value) return false;
    snapshot(state);
    var from = state.grid.indexOf(value);
    if (from >= 0) state.grid[from] = 0;
    state.grid[cell] = value;
    return true;
  }
  function remove(state, cell) {
    if (!canPlay(state) || !isInt(cell)) return false;
    var level = levelAt(state.levelIndex);
    if (cell < 0 || cell >= size(level)) return false;
    if (isClue(level, cell) || !state.grid[cell]) return false;
    snapshot(state);
    state.grid[cell] = 0;
    return true;
  }
  function undo(state) {
    if (!canPlay(state) || state.history.length === 0)
      return false;
    state.grid = state.history.pop();
    return true;
  }

  /* Indice : place le nombre de la solution unique sur la
     première case qui diffère (jamais une case indice). */
  function hint(state) {
    if (!canPlay(state)) return null;
    var level = levelAt(state.levelIndex);
    for (var cell = 0; cell < size(level); cell++) {
      if (state.grid[cell] !== level.solution[cell]) {
        var value = level.solution[cell];
        if (!place(state, cell, value)) return null;
        state.hints++;
        return { cell: cell, value: value,
                 row: rowOf(level, cell), col: colOf(level, cell) };
      }
    }
    return null;
  }

  /* Validation libre : incomplète ou en conflit, elle informe
     sans consommer d'essai ni faire perdre. */
  function validate(state) {
    if (!canPlay(state)) return null;
    var level = levelAt(state.levelIndex);
    var result = evaluate(level, state.grid);
    state.validations++;
    if (result.solved) state.status = "won";
    return result;
  }

  var api = {
    LEVELS: LEVELS, levelAt: levelAt, size: size,
    rowOf: rowOf, colOf: colOf, isClue: isClue,
    adjacent: adjacent, evaluate: evaluate,
    countSolutions: countSolutions, solve: solve,
    createState: createState, nextSuggested: nextSuggested,
    place: place, remove: remove, undo: undo,
    hint: hint, validate: validate
  };
  global.CheminRules = api;
  if (typeof module !== "undefined" && module.exports)
    module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
