/* L'acrostiche du phare - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : chaque ligne propose un champ
   semantique et deux mots qui y appartiennent tous les deux.
   Un seul choix par ligne fait epeler, par les initiales lues
   de haut en bas, le mot cache annonce par l'indice de theme.
   Oracle exhaustif : les 2^n combinaisons sont enumerees et
   exactement une epelle le mot cache (initiale du leurre
   toujours differente de l'initiale juste, verifie par test).
   Validation libre et illimitee : elle informe sans faire
   perdre, les choix restent modifiables. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.AcrosticheRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* rows: [champ semantique, mot juste, mot leurre] - les deux
     mots appartiennent au champ ; seul le juste donne la bonne
     initiale du mot cache. L'ordre d'affichage est melange de
     facon deterministe par niveau (voir optionsFor). */
  var LEVELS = [
    { target: 'PHARE', theme: 'Il guide les bateaux la nuit.', rows: [
      ['Bateau', 'Pirogue', 'Voilier'],
      ['État de la mer', 'Houle', 'Calme'],
      ['Oiseau marin', 'Albatros', 'Mouette'],
      ['Mouvement de la mer', 'Ressac', 'Marée'],
      ['Ce que l’on voit sur les vagues', 'Écume', 'Reflet']
    ] },
    { target: 'SABLE', theme: 'On le trouve sur la plage.', rows: [
      ['Poisson', 'Sardine', 'Thon'],
      ['Arbre fruitier', 'Abricotier', 'Cerisier'],
      ['Oiseau', 'Buse', 'Corbeau'],
      ['Fleur', 'Lys', 'Rose'],
      ['Animal', 'Écureuil', 'Renard']
    ] },
    { target: 'FORÊT', theme: 'Les arbres y poussent serrés.', rows: [
      ['Animal sauvage', 'Fouine', 'Blaireau'],
      ['Arbre', 'Orme', 'Hêtre'],
      ['Oiseau', 'Rouge-gorge', 'Merle'],
      ['Saison', 'Été', 'Automne'],
      ['Animal', 'Taupe', 'Lapin']
    ] },
    { target: 'RIVAGE', theme: 'Là où la terre rencontre l’eau.', rows: [
      ['Poisson', 'Raie', 'Sole'],
      ['Terre entourée d’eau', 'Île', 'Atoll'],
      ['Plante grimpante', 'Vigne', 'Lierre'],
      ['Oiseau', 'Aigrette', 'Héron'],
      ['Pierre précieuse', 'Grenat', 'Rubis'],
      ['Arbre', 'Érable', 'Peuplier']
    ] },
    { target: 'CABANE', theme: 'Petit abri de bois.', rows: [
      ['Arbre', 'Chêne', 'Hêtre'],
      ['Animal', 'Âne', 'Cheval'],
      ['Fleur', 'Bleuet', 'Coquelicot'],
      ['Fruit', 'Abricot', 'Pêche'],
      ['Quand il fait noir', 'Nuit', 'Minuit'],
      ['Dans le ciel', 'Étoile', 'Lune']
    ] },
    { target: 'LANTERNE', theme: 'Elle éclaire le chemin la nuit.', rows: [
      ['Animal', 'Lynx', 'Renard'],
      ['Fleur', 'Anémone', 'Pivoine'],
      ['Fruit sec', 'Noisette', 'Amande'],
      ['Oiseau', 'Tourterelle', 'Pigeon'],
      ['Arbre', 'Épicéa', 'Sapin'],
      ['Poisson', 'Rouget', 'Bar'],
      ['Dans le ciel', 'Nuage', 'Éclair'],
      ['Saison', 'Été', 'Printemps']
    ] }
  ];

  function normalize(word) {
    return String(word).normalize('NFD').replace(/[̀-ͯ]/g, '')
      .toUpperCase();
  }
  function initial(word) { return normalize(word).charAt(0); }

  /* Options affichees pour une ligne : ordre deterministe
     alterne selon (niveau + ligne) pour ne pas toujours
     placer le mot juste en premier. */
  function optionsFor(levelIndex, rowIndex) {
    var row = LEVELS[levelIndex].rows[rowIndex];
    var pair = [row[1], row[2]];
    if ((levelIndex + rowIndex) % 2 === 1) pair.reverse();
    return pair;
  }

  /* Oracle exhaustif : compte les combinaisons (un mot par
     ligne) dont les initiales epellent le mot cache. */
  function countSolutions(levelIndex, cap) {
    var level = LEVELS[levelIndex];
    var target = normalize(level.target);
    var n = level.rows.length;
    var count = 0;
    var total = Math.pow(2, n);
    for (var mask = 0; mask < total; mask++) {
      var spelled = '';
      for (var i = 0; i < n; i++) {
        var pick = (mask >> i) & 1 ? level.rows[i][2] : level.rows[i][1];
        spelled += initial(pick);
      }
      if (spelled === target) {
        count++;
        if (cap && count >= cap) return count;
      }
    }
    return count;
  }

  function createState(levelIndex) {
    return {
      level: levelIndex,
      picks: LEVELS[levelIndex].rows.map(function () { return null; }),
      locked: LEVELS[levelIndex].rows.map(function () { return false; }),
      history: [],
      won: false
    };
  }

  function spelled(state) {
    return state.picks.map(function (p) { return p ? initial(p) : '·'; })
      .join('');
  }

  function choose(state, rowIndex, word) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    if (state.locked[rowIndex]) {
      return { ok: false, reason: 'Cette ligne est verrouillée par un indice.' };
    }
    if (optionsFor(state.level, rowIndex).indexOf(word) === -1) {
      return { ok: false, reason: 'Ce mot n’est pas proposé sur cette ligne.' };
    }
    state.history.push({ row: rowIndex, prev: state.picks[rowIndex] });
    state.picks[rowIndex] = word;
    return { ok: true };
  }

  function undo(state) {
    /* Une ligne verrouillee par un indice ne doit jamais etre
       videe par l'annulation : on ecarte toute entree d'historique
       qui la concerne et on annule le choix precedent non verrouille. */
    var last = state.history.pop();
    while (last && state.locked[last.row]) last = state.history.pop();
    if (!last) return { ok: false, reason: 'Rien à annuler.' };
    state.picks[last.row] = last.prev;
    state.won = false;
    return { ok: true };
  }

  /* Indice : verrouille la premiere ligne fausse ou vide sur
     le mot juste. */
  function hint(state) {
    var rows = LEVELS[state.level].rows;
    for (var i = 0; i < rows.length; i++) {
      if (state.picks[i] !== rows[i][1]) {
        state.picks[i] = rows[i][1];
        state.locked[i] = true;
        /* L'indice remplace le choix du joueur sur cette ligne :
           son historique est purge pour que l'annulation ne puisse
           pas laisser une ligne vide verrouillee. */
        state.history = state.history.filter(function (entry) {
          return entry.row !== i;
        });
        return { ok: true, row: i };
      }
    }
    return { ok: false, reason: 'Tout est déjà juste : valide !' };
  }

  /* Validation libre et illimitee : informe, ne fait jamais
     perdre, les choix restent modifiables tant que ce n’est
     pas gagne. */
  function validate(state) {
    var rows = LEVELS[state.level].rows;
    var filled = state.picks.filter(Boolean).length;
    if (filled < rows.length) {
      return { ok: false, filled: filled, total: rows.length,
        reason: 'Il reste ' + (rows.length - filled) + ' ligne(s) à compléter.' };
    }
    var good = spelled(state) === normalize(LEVELS[state.level].target);
    if (good) state.won = true;
    return { ok: good, filled: filled, total: rows.length,
      reason: good ? 'Mot caché trouvé : ' + LEVELS[state.level].target + ' !'
        : 'Les initiales forment « ' + spelled(state) +
          ' », ce n’est pas le mot caché. Change un mot et réessaie.' };
  }

  return {
    LEVELS: LEVELS,
    normalize: normalize,
    initial: initial,
    optionsFor: optionsFor,
    countSolutions: countSolutions,
    createState: createState,
    spelled: spelled,
    choose: choose,
    undo: undo,
    hint: hint,
    validate: validate
  };
});
