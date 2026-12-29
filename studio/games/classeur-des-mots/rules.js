/* Le classeur des mots - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : les mots d'un niveau
   s'affichent melanges, le joueur les touche dans l'ordre
   alphabetique du dictionnaire. Le bon mot suivant se range
   dans la file ; un mot hors ordre compte une erreur sans
   faire perdre. Les accents sont ignores pour comparer
   (ecole se classe a "ecole"), regle affichee au joueur.
   Chaque niveau est strictement trie selon cette comparaison
   normalisee : la solution est unique par construction, ce
   que les tests verifient, et les mots ranges forment
   toujours un prefixe de la solution. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.ClasseurRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* words: ordre solution (alphabetique, accents ignores).
     order: ordre d'affichage deterministe, permutation sans
     mot a sa place solution et sans deux mots consecutifs de
     la solution cote a cote, dans aucun des deux sens. Aucun mot repete d'un niveau a
     l'autre : 48 mots au total. */
  var LEVELS = [
    { title: 'Premières lettres', words: [
      'banane', 'citron', 'fraise', 'kiwi', 'melon', 'pêche'
    ], order: ['fraise', 'melon', 'banane', 'pêche', 'kiwi',
      'citron'] },
    { title: 'Animaux en L', words: [
      'lama', 'lapin', 'lièvre', 'lion', 'loup', 'loutre', 'lynx'
    ], order: ['loup', 'lynx', 'lama', 'lièvre', 'loutre',
      'lapin', 'lion'] },
    { title: 'Mots en MA', words: [
      'magie', 'maison', 'maman', 'manche', 'marin', 'marteau',
      'masque', 'matin'
    ], order: ['marteau', 'magie', 'masque', 'maman', 'matin',
      'marin', 'maison', 'manche'] },
    { title: 'Accents ignorés', words: [
      'école', 'élan', 'éléphant', 'érable', 'escargot',
      'étoile', 'étude', 'évier'
    ], order: ['éléphant', 'escargot', 'école', 'étude', 'érable',
      'évier', 'étoile', 'élan'] },
    { title: 'Mots en CH', words: [
      'chapeau', 'charbon', 'château', 'chaton', 'chaussure',
      'chemin', 'chemise', 'cheval', 'chèvre'
    ], order: ['chaton', 'cheval', 'chaussure', 'château',
      'chapeau', 'chèvre', 'chemin', 'charbon', 'chemise'] },
    { title: 'Grand classeur en P', words: [
      'papillon', 'parapluie', 'parc', 'pardon', 'parfum',
      'partage', 'passage', 'passion', 'pastèque', 'patience'
    ], order: ['parapluie', 'pardon', 'passage', 'papillon',
      'partage', 'parc', 'pastèque', 'parfum', 'patience',
      'passion'] }
  ];

  /* Normalisation dictionnaire : minuscules, accents retires,
     ligatures developpees. */
  function normalize(word) {
    return String(word).toLowerCase()
      .replace(/œ/g, 'oe').replace(/æ/g, 'ae')
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  function compareWords(a, b) {
    var na = normalize(a);
    var nb = normalize(b);
    if (na < nb) return -1;
    if (na > nb) return 1;
    return 0;
  }

  function createState(levelIndex) {
    return {
      level: levelIndex,
      placed: [],
      history: [],
      errors: 0,
      hints: 0,
      won: false
    };
  }

  function placedCount(state) {
    return state.placed.length;
  }

  function nextWord(state) {
    var words = LEVELS[state.level].words;
    return state.placed.length < words.length
      ? words[state.placed.length] : null;
  }

  function checkWin(state) {
    if (state.placed.length === LEVELS[state.level].words.length) {
      state.won = true;
    }
    return state.won;
  }

  function place(state, word, byHint) {
    state.placed.push(word);
    state.history.push({ word: word, byHint: byHint });
    return checkWin(state);
  }

  /* Toucher un mot : c'est le suivant de l'ordre alphabetique,
     il se range ; sinon erreur comptee, sans perte ni blocage,
     le mot reste a jouer. */
  function choose(state, word) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    var words = LEVELS[state.level].words;
    if (words.indexOf(word) === -1) {
      return { ok: false, reason: 'Ce mot n’est pas dans le niveau.' };
    }
    if (state.placed.indexOf(word) !== -1) {
      return { ok: false, reason: '« ' + word + ' » est déjà rangé.' };
    }
    if (word === nextWord(state)) {
      var won = place(state, word, false);
      return { ok: true, correct: true, word: word, won: won,
        reason: won
          ? '« ' + word + ' » : dernier mot, niveau gagné avec ' +
            state.errors + ' erreur' + (state.errors > 1 ? 's' : '') +
            ' !'
          : 'Oui, « ' + word + ' » se range ici. Au suivant !' };
    }
    state.errors += 1;
    return { ok: true, correct: false, word: word,
      errors: state.errors,
      reason: '« ' + word + ' » ne vient pas encore : un autre ' +
        'mot passe avant lui dans le dictionnaire. Réessaie, ' +
        'sans pénalité.' };
  }

  /* Indice : range le mot suivant de la solution. Il ne pourra
     pas etre defait par l'annulation tant qu'il est le dernier
     range, pour garder la file un prefixe de la solution. */
  function hint(state) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    var word = nextWord(state);
    if (word === null) {
      return { ok: false, reason: 'Tous les mots sont rangés.' };
    }
    state.hints += 1;
    var won = place(state, word, true);
    return { ok: true, word: word, won: won,
      reason: 'Indice : « ' + word + ' » se range maintenant.' +
        (won ? ' Niveau gagné !' : '') };
  }

  /* Annulation : retire le dernier mot range par le joueur.
     Si le dernier mot range vient d'un indice, on refuse :
     retirer un mot plus ancien casserait l'ordre de la file. */
  function undo(state) {
    var last = state.history[state.history.length - 1];
    if (!last) {
      return { ok: false, reason: 'Rien à annuler.' };
    }
    if (last.byHint) {
      return { ok: false,
        reason: 'Le dernier mot rangé vient d’un indice : ' +
          'il reste en place.' };
    }
    state.history.pop();
    state.placed.pop();
    state.won = false;
    return { ok: true, word: last.word,
      reason: '« ' + last.word + ' » ressort du classeur : ' +
        'à toi de le ranger au bon moment.' };
  }

  return {
    LEVELS: LEVELS,
    normalize: normalize,
    compareWords: compareWords,
    createState: createState,
    placedCount: placedCount,
    nextWord: nextWord,
    choose: choose,
    hint: hint,
    undo: undo
  };
});
