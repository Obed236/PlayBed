"use strict";
/* Rimes croisées : logique pure, sans DOM.
   Placer quatre mots de fin de vers dans un quatrain :
   les vers 1 et 3 riment ensemble (A), les vers 2 et 4
   riment ensemble (B), A et B sont deux rimes différentes.
   Chaque vers impose un nombre de syllabes pour son mot
   final et un thème ; ce nombre correspond à la
   prononciation courante du mot final, pas au vers entier.
   Chaque mot affiche ses syllabes (le compte affiché fait
   foi) et ses thèmes. La rime, elle,
   s'entend : elle n'est pas affichée. */
(function (global) {
  var MAX_ATTEMPTS = 3;

  /* lines[i] : text (début du vers), syllables (mot final
     attendu), theme. words : candidats, syllables affichées,
     rhyme (clé interne, jamais affichée), themes. */
  var LEVELS = [
    { name: "Premier quatrain",
      lines: [
        { text: "L'aube déchire la brume :", syllables: 1,
          theme: "lumière" },
        { text: "Le pré respire au matin :", syllables: 1,
          theme: "nature" },
        { text: "Ce souvenir vivra :", syllables: 2,
          theme: "temps" },
        { text: "Ton sourire a la saveur :", syllables: 2,
          theme: "sentiment" }
      ],
      words: [
        { word: "jour", syllables: 1, rhyme: "our",
          themes: ["lumière", "nature"] },
        { word: "fleur", syllables: 1, rhyme: "eur",
          themes: ["nature", "lumière"] },
        { word: "toujours", syllables: 2, rhyme: "our",
          themes: ["temps", "lumière"] },
        { word: "douceur", syllables: 2, rhyme: "eur",
          themes: ["nature", "sentiment"] }
      ] },
    { name: "Rive et refuge",
      lines: [
        { text: "Au bord du chemin, un signe :", syllables: 1,
          theme: "lieu" },
        { text: "La rive garde un trésor :", syllables: 1,
          theme: "mer" },
        { text: "Derrière la grille, un refuge :",
          syllables: 2, theme: "nature" },
        { text: "Le port attend son départ :", syllables: 2,
          theme: "voyage" }
      ],
      words: [
        { word: "pin", syllables: 1, rhyme: "in",
          themes: ["nature", "lieu"] },
        { word: "eau", syllables: 1, rhyme: "eau",
          themes: ["mer", "nature"] },
        { word: "jardin", syllables: 2, rhyme: "in",
          themes: ["lieu", "nature"] },
        { word: "bateau", syllables: 2, rhyme: "eau",
          themes: ["mer", "voyage"] }
      ] },
    { name: "Souffle et chorale",
      lines: [
        { text: "Un souffle traverse les branches :",
          syllables: 1, theme: "air" },
        { text: "L'aube promet un retour :", syllables: 1,
          theme: "lumière" },
        { text: "La chorale commence :", syllables: 1,
          theme: "musique" },
        { text: "Je te suivrai, promis :", syllables: 2,
          theme: "temps" }
      ],
      words: [
        { word: "vent", syllables: 1, rhyme: "ent",
          themes: ["air", "nature"] },
        { word: "jour", syllables: 1, rhyme: "our",
          themes: ["lumière", "temps"] },
        { word: "chant", syllables: 1, rhyme: "ent",
          themes: ["musique", "air"] },
        { word: "toujours", syllables: 2, rhyme: "our",
          themes: ["temps", "musique"] },
        { word: "enfant", syllables: 2, rhyme: "ent",
          themes: ["jeunesse", "musique"] }
      ] },
    { name: "Soleil et voix",
      lines: [
        { text: "Au matin se lève :", syllables: 2,
          theme: "lumière" },
        { text: "Le sentier plonge sous les arbres :",
          syllables: 1, theme: "forêt" },
        { text: "La nuit apporte :", syllables: 2,
          theme: "nuit" },
        { text: "Au loin résonne :", syllables: 1,
          theme: "musique" }
      ],
      words: [
        { word: "soleil", syllables: 2, rhyme: "eil",
          themes: ["lumière", "ciel"] },
        { word: "bois", syllables: 1, rhyme: "ois",
          themes: ["forêt", "nature"] },
        { word: "sommeil", syllables: 2, rhyme: "eil",
          themes: ["nuit", "rêve"] },
        { word: "voix", syllables: 1, rhyme: "ois",
          themes: ["musique", "forêt"] },
        { word: "œil", syllables: 1, rhyme: "oeil",
          themes: ["lumière", "nuit"] },
        { word: "choix", syllables: 1, rhyme: "ois",
          themes: ["nuit", "décision"] }
      ] },
    { name: "Horizon et lettre",
      lines: [
        { text: "Le regard se perd vers :", syllables: 3,
          theme: "loin" },
        { text: "La valise annonce :", syllables: 2,
          theme: "départ" },
        { text: "Au bout du chemin, un abri :", syllables: 2,
          theme: "lieu" },
        { text: "La poste apporte :", syllables: 2,
          theme: "lettre" }
      ],
      words: [
        { word: "horizon", syllables: 3, rhyme: "on",
          themes: ["loin", "ciel"] },
        { word: "voyage", syllables: 2, rhyme: "age",
          themes: ["départ", "loin"] },
        { word: "maison", syllables: 2, rhyme: "on",
          themes: ["lieu", "départ"] },
        { word: "message", syllables: 2, rhyme: "age",
          themes: ["lettre", "départ"] },
        { word: "avion", syllables: 2, rhyme: "on",
          themes: ["départ", "ciel"] },
        { word: "passage", syllables: 2, rhyme: "age",
          themes: ["lieu", "chemin"] }
      ] },
    { name: "Lumière et rivière",
      lines: [
        { text: "La fenêtre laisse entrer :", syllables: 2,
          theme: "lumière" },
        { text: "Au milieu des flots, une terre :",
          syllables: 1, theme: "lieu" },
        { text: "Sous le pont coule :", syllables: 2,
          theme: "eau" },
        { text: "Le soir rend l'air :", syllables: 2,
          theme: "calme" }
      ],
      words: [
        { word: "lumière", syllables: 2, rhyme: "ère",
          themes: ["lumière", "ciel"] },
        { word: "île", syllables: 1, rhyme: "ile",
          themes: ["lieu", "eau"] },
        { word: "rivière", syllables: 2, rhyme: "ère",
          themes: ["eau", "lieu"] },
        { word: "tranquille", syllables: 2, rhyme: "ile",
          themes: ["calme", "lieu"] },
        { word: "clairière", syllables: 2, rhyme: "ère",
          themes: ["calme", "forêt"] },
        { word: "fragile", syllables: 2, rhyme: "ile",
          themes: ["eau", "objet"] }
      ] }
  ];

  function isInt(v) { return typeof v === "number" && isFinite(v) &&
    Math.floor(v) === v; }
  function levelAt(index) {
    if (!isInt(index) || index < 0 || index >= LEVELS.length)
      return null;
    return LEVELS[index];
  }
  function wordAt(level, index) {
    if (!isInt(index) || index < 0 || index >= level.words.length)
      return null;
    return level.words[index];
  }

  /* placements : indices de mots par vers, -1 si vide.
     Évalue chaque contrainte sans révéler la solution. */
  function evaluate(level, placements) {
    var lines = level.lines.map(function (line, i) {
      var w = wordAt(level, placements[i]);
      return {
        text: line.text, syllables: line.syllables,
        theme: line.theme,
        word: w ? w.word : null,
        syllableOk: !!w && w.syllables === line.syllables,
        themeOk: !!w && w.themes.indexOf(line.theme) >= 0
      };
    });
    var w = placements.map(function (p) {
      return wordAt(level, p);
    });
    var filled = w.every(function (x) { return !!x; });
    var distinct = filled &&
      new Set(placements).size === placements.length;
    var rhymeA = filled && w[0].rhyme === w[2].rhyme;
    var rhymeB = filled && w[1].rhyme === w[3].rhyme;
    var rhymeDistinct = filled && w[0].rhyme !== w[1].rhyme;
    var solved = filled && distinct && rhymeA && rhymeB &&
      rhymeDistinct &&
      lines.every(function (l) {
        return l.syllableOk && l.themeOk;
      });
    return { lines: lines, filled: filled, distinct: distinct,
             rhymeA: rhymeA, rhymeB: rhymeB,
             rhymeDistinct: rhymeDistinct, solved: solved };
  }

  /* Oracle exhaustif : toutes les affectations de quatre mots
     distincts aux quatre vers. Sert aux tests et à l'indice. */
  function oracle(level) {
    var solutions = [], used = {}, acc = [];
    function rec(pos) {
      if (pos === 4) {
        if (evaluate(level, acc).solved)
          solutions.push(acc.slice());
        return;
      }
      for (var i = 0; i < level.words.length; i++) {
        if (used[i]) continue;
        used[i] = true; acc.push(i); rec(pos + 1);
        acc.pop(); delete used[i];
      }
    }
    rec(0);
    return solutions;
  }

  function createState(levelIndex) {
    if (!levelAt(levelIndex)) return null;
    return { levelIndex: levelIndex,
             placements: [-1, -1, -1, -1],
             attempts: 0, hints: 0, status: "playing",
             history: [] };
  }
  function snapshot(state) {
    state.history.push(state.placements.slice());
    if (state.history.length > 200) state.history.shift();
  }
  function canPlay(state) {
    return !!state && state.status === "playing";
  }

  /* Place un mot sur un vers. Si le mot était déjà placé
     ailleurs, il déménage ; le mot remplacé retourne dans
     la réserve. */
  function place(state, lineIndex, wordIndex) {
    if (!canPlay(state) || !isInt(lineIndex) ||
        lineIndex < 0 || lineIndex > 3) return false;
    var level = levelAt(state.levelIndex);
    if (!wordAt(level, wordIndex)) return false;
    if (state.placements[lineIndex] === wordIndex) return false;
    snapshot(state);
    var from = state.placements.indexOf(wordIndex);
    if (from >= 0) state.placements[from] = -1;
    state.placements[lineIndex] = wordIndex;
    return true;
  }
  function remove(state, lineIndex) {
    if (!canPlay(state) || !isInt(lineIndex) ||
        lineIndex < 0 || lineIndex > 3) return false;
    if (state.placements[lineIndex] < 0) return false;
    snapshot(state);
    state.placements[lineIndex] = -1;
    return true;
  }
  function undo(state) {
    if (!canPlay(state) || state.history.length === 0)
      return false;
    state.placements = state.history.pop();
    return true;
  }

  /* Indice : place le mot de la solution unique sur le
     premier vers qui diffère. */
  function hint(state) {
    if (!canPlay(state)) return null;
    var level = levelAt(state.levelIndex);
    var sol = oracle(level)[0];
    for (var i = 0; i < 4; i++) {
      if (state.placements[i] !== sol[i]) {
        place(state, i, sol[i]);
        state.hints++;
        return { line: i, word: level.words[sol[i]].word };
      }
    }
    return null;
  }

  /* Validation incomplète : ne consomme pas d'essai. */
  function validate(state) {
    if (!canPlay(state)) return null;
    var level = levelAt(state.levelIndex);
    var result = evaluate(level, state.placements);
    if (!result.filled) return result;
    if (result.solved) {
      state.status = "won";
    } else {
      state.attempts++;
      if (state.attempts >= MAX_ATTEMPTS) state.status = "lost";
    }
    return result;
  }

  var api = {
    LEVELS: LEVELS, MAX_ATTEMPTS: MAX_ATTEMPTS,
    levelAt: levelAt, evaluate: evaluate, oracle: oracle,
    createState: createState, place: place, remove: remove,
    undo: undo, hint: hint, validate: validate
  };
  global.RimesRules = api;
  if (typeof module !== "undefined" && module.exports)
    module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
