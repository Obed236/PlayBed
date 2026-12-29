(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  root.EclatRules = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Six niveaux originaux : une seule case s'illumine brièvement, puis le
  // joueur doit la retrouver de mémoire. Trois réussites valident un niveau.
  // Les cibles sont fixes et déterministes ; aucune ne se répète d'affilée.
  const levels = [
    { title: "Première lueur", cols: 3, rows: 3, need: 3, targets: [4, 0, 8, 2, 6, 1, 7, 3, 5] },
    { title: "Coin de ciel", cols: 4, rows: 3, need: 3, targets: [5, 11, 0, 9, 3, 6, 10, 1, 8] },
    { title: "Fenêtre du phare", cols: 4, rows: 4, need: 3, targets: [6, 15, 0, 10, 3, 12, 5, 9, 14] },
    { title: "Constellation courte", cols: 5, rows: 4, need: 3, targets: [7, 19, 2, 13, 5, 16, 0, 11, 18] },
    { title: "Voûte étoilée", cols: 5, rows: 5, need: 3, targets: [12, 24, 3, 18, 6, 21, 0, 14, 9] },
    { title: "Nuit profonde", cols: 6, rows: 5, need: 3, targets: [14, 29, 4, 22, 8, 26, 1, 17, 11] }
  ];
  function size(level) { return level.cols * level.rows; }
  function coords(level, index) {
    return { row: Math.floor(index / level.cols) + 1, col: (index % level.cols) + 1 };
  }
  function targetAt(level, attempt) {
    return level.targets[attempt % level.targets.length];
  }
  function isCorrect(level, attempt, cell) {
    return Number.isInteger(cell) && cell >= 0 && cell < size(level) && cell === targetAt(level, attempt);
  }
  // Indice non divulgateur : la ligne seulement, jamais la colonne.
  function hintRow(level, attempt) { return coords(level, targetAt(level, attempt)).row; }
  return { levels, size, coords, targetAt, isCorrect, hintRow };
});
