/* La boussole des articles - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : des noms francais s'affichent
   sans article, le joueur choisit « un » ou « une » pour
   chacun. Juste, la carte se verrouille avec son article ;
   faux, l'erreur est comptee sans faire perdre. Tous les noms
   retenus ont un genre grammatical univoque (aucun nom epicene
   ni a double genre), chaque niveau equilibre un/une, et
   l'ordre d'affichage est deterministe sans longue serie du
   meme article : la solution est unique par construction, ce
   que les tests verifient. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.BoussoleRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* words: [nom, article] - article 'un' ou 'une', genre
     univoque. order: ordre d'affichage deterministe,
     permutation des noms, jamais plus de deux cartes du meme
     article a la suite. */
  var LEVELS = [
    { title: 'Animaux de la ferme', words: [
      ['chat', 'un'], ['vache', 'une'], ['chien', 'un'],
      ['poule', 'une'], ['cheval', 'un'], ['chèvre', 'une'],
      ['lapin', 'un'], ['souris', 'une']
    ], order: ['vache', 'chat', 'poule', 'lapin', 'chèvre',
      'chien', 'souris', 'cheval'] },
    { title: 'Dans la maison', words: [
      ['table', 'une'], ['fauteuil', 'un'], ['lampe', 'une'],
      ['miroir', 'un'], ['chaise', 'une'], ['canapé', 'un'],
      ['fenêtre', 'une'], ['tapis', 'un'], ['bureau', 'un'],
      ['porte', 'une']
    ], order: ['miroir', 'fenêtre', 'tapis', 'table', 'canapé',
      'lampe', 'fauteuil', 'porte', 'bureau', 'chaise'] },
    { title: 'Nature et ciel', words: [
      ['soleil', 'un'], ['lune', 'une'], ['arbre', 'un'],
      ['fleur', 'une'], ['nuage', 'un'], ['rivière', 'une'],
      ['vent', 'un'], ['montagne', 'une'], ['lac', 'un'],
      ['forêt', 'une']
    ], order: ['lune', 'arbre', 'forêt', 'nuage', 'montagne',
      'soleil', 'fleur', 'lac', 'rivière', 'vent'] },
    { title: 'À table', words: [
      ['pain', 'un'], ['pomme', 'une'], ['fromage', 'un'],
      ['banane', 'une'], ['gâteau', 'un'], ['fraise', 'une'],
      ['miel', 'un'], ['soupe', 'une'], ['riz', 'un'],
      ['salade', 'une']
    ], order: ['fraise', 'pain', 'banane', 'riz', 'soupe',
      'fromage', 'pomme', 'miel', 'salade', 'gâteau'] },
    { title: 'Pièges classiques', words: [
      ['squelette', 'un'], ['planète', 'une'], ['incendie', 'un'],
      ['autoroute', 'une'], ['pétale', 'un'], ['étoile', 'une'],
      ['parapluie', 'un'], ['ombre', 'une'], ['problème', 'un'],
      ['horloge', 'une']
    ], order: ['planète', 'pétale', 'ombre', 'incendie',
      'autoroute', 'problème', 'étoile', 'squelette', 'horloge',
      'parapluie'] },
    { title: 'Mots abstraits', words: [
      ['courage', 'un'], ['patience', 'une'], ['bonheur', 'un'],
      ['liberté', 'une'], ['silence', 'un'], ['musique', 'une'],
      ['voyage', 'un'], ['confiance', 'une'], ['travail', 'un'],
      ['lumière', 'une'], ['sourire', 'un'], ['victoire', 'une']
    ], order: ['musique', 'voyage', 'patience', 'silence',
      'lumière', 'courage', 'victoire', 'travail', 'confiance',
      'bonheur', 'liberté', 'sourire'] }
  ];

  function wordIndexOf(levelIndex, word) {
    var words = LEVELS[levelIndex].words;
    for (var i = 0; i < words.length; i++) {
      if (words[i][0] === word) return i;
    }
    return -1;
  }

  function createState(levelIndex) {
    return {
      level: levelIndex,
      found: LEVELS[levelIndex].words.map(function () { return false; }),
      lockedByHint: LEVELS[levelIndex].words.map(function () { return false; }),
      history: [],
      errors: 0,
      hints: 0,
      won: false
    };
  }

  function foundCount(state) {
    return state.found.filter(Boolean).length;
  }

  function checkWin(state) {
    if (foundCount(state) === LEVELS[state.level].words.length) {
      state.won = true;
    }
    return state.won;
  }

  /* Choisir un article pour un nom : juste, la carte se
     verrouille ; faux, erreur comptee, sans perte ni blocage,
     la carte reste a jouer. */
  function choose(state, word, article) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    if (article !== 'un' && article !== 'une') {
      return { ok: false, reason: 'Choisis « un » ou « une ».' };
    }
    var idx = wordIndexOf(state.level, word);
    if (idx === -1) {
      return { ok: false, reason: 'Ce nom n’est pas dans le niveau.' };
    }
    if (state.found[idx]) {
      return { ok: false, reason: 'Cette carte est déjà trouvée.' };
    }
    var correct = LEVELS[state.level].words[idx][1];
    if (article === correct) {
      state.found[idx] = true;
      state.history.push(idx);
      var won = checkWin(state);
      return { ok: true, correct: true, index: idx, won: won,
        reason: won
          ? '« ' + article + ' ' + word + ' » : dernière carte, ' +
            'niveau gagné avec ' + state.errors + ' erreur' +
            (state.errors > 1 ? 's' : '') + ' !'
          : 'Oui, on dit « ' + article + ' ' + word + ' ».' };
    }
    state.errors += 1;
    return { ok: true, correct: false, index: idx,
      errors: state.errors,
      reason: '« ' + article + ' ' + word + ' » ne sonne pas ' +
        'juste. Réessaie, sans pénalité.' };
  }

  /* Indice : verrouille la premiere carte non trouvee avec son
     article. Elle ne pourra pas etre defaite par l'annulation. */
  function hint(state) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    for (var i = 0; i < state.found.length; i++) {
      if (!state.found[i]) {
        state.found[i] = true;
        state.lockedByHint[i] = true;
        state.hints += 1;
        var won = checkWin(state);
        var entry = LEVELS[state.level].words[i];
        return { ok: true, index: i, won: won,
          reason: 'Indice : on dit « ' + entry[1] + ' ' + entry[0] +
            ' », carte verrouillée.' + (won ? ' Niveau gagné !' : '') };
      }
    }
    return { ok: false, reason: 'Toutes les cartes sont trouvées.' };
  }

  /* Annulation : defait la derniere carte trouvee par le
     joueur (jamais une carte d'indice). */
  function undo(state) {
    var idx = state.history.pop();
    if (idx === undefined) {
      return { ok: false, reason: 'Rien à annuler.' };
    }
    state.found[idx] = false;
    state.won = false;
    var entry = LEVELS[state.level].words[idx];
    return { ok: true, index: idx,
      reason: 'Carte « ' + entry[0] + ' » remise en jeu : ' +
        'à toi de retrouver son article.' };
  }

  return {
    LEVELS: LEVELS,
    wordIndexOf: wordIndexOf,
    createState: createState,
    foundCount: foundCount,
    choose: choose,
    hint: hint,
    undo: undo
  };
});
