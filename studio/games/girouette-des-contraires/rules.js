/* La girouette des contraires - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : une grille de mots contient des
   paires d'antonymes exacts et deux intrus dont le contraire
   n'est pas dans la grille. Le joueur touche deux mots pour
   former une paire ; une paire juste se verrouille, une paire
   fausse compte une erreur sans faire perdre. Chaque paire
   releve d'une dimension distincte dans le niveau (temperature,
   taille, vitesse...) et les intrus d'aucune de ces dimensions :
   la solution est donc unique par construction, ce que les
   tests verifient (mots uniques, dimensions distinctes, ordre
   d'affichage = permutation sans paire adjacente). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.GirouetteRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* pairs: [mot, contraire, dimension] - dimensions toutes
     distinctes dans un niveau. intruders: [mot, dimension]
     hors des dimensions des paires. order: ordre d'affichage
     deterministe, permutation de tous les mots, sans paire
     adjacente. */
  var LEVELS = [
    { title: 'Premiers contraires', pairs: [
      ['chaud', 'froid', 'température'],
      ['grand', 'petit', 'taille'],
      ['haut', 'bas', 'hauteur']
    ], intruders: [['rond', 'forme'], ['violet', 'couleur']],
    order: ['froid', 'grand', 'rond', 'bas', 'chaud', 'violet', 'petit', 'haut'] },
    { title: 'Quatre vents', pairs: [
      ['plein', 'vide', 'remplissage'],
      ['rapide', 'lent', 'vitesse'],
      ['fort', 'faible', 'force'],
      ['jeune', 'vieux', 'âge']
    ], intruders: [['carré', 'forme'], ['orange', 'couleur']],
    order: ['lent', 'plein', 'faible', 'carré', 'jeune', 'vide', 'fort',
      'orange', 'rapide', 'vieux'] },
    { title: 'Sens et distances', pairs: [
      ['ouvert', 'fermé', 'ouverture'],
      ['clair', 'sombre', 'luminosité'],
      ['léger', 'lourd', 'poids'],
      ['proche', 'lointain', 'distance'],
      ['doux', 'amer', 'goût']
    ], intruders: [['triangulaire', 'forme'], ['turquoise', 'couleur']],
    order: ['sombre', 'ouvert', 'lourd', 'turquoise', 'proche', 'amer',
      'clair', 'fermé', 'lointain', 'doux', 'triangulaire', 'léger'] },
    { title: 'Verbes en girouette', pairs: [
      ['entrer', 'sortir', 'passage'],
      ['gagner', 'perdre', 'résultat'],
      ['rire', 'pleurer', 'émotion'],
      ['commencer', 'terminer', 'déroulement'],
      ['monter', 'descendre', 'direction']
    ], intruders: [['danser', 'activité'], ['chanter', 'activité']],
    order: ['sortir', 'gagner', 'danser', 'pleurer', 'commencer',
      'descendre', 'entrer', 'perdre', 'chanter', 'rire', 'terminer',
      'monter'] },
    { title: 'Noms opposés', pairs: [
      ['jour', 'nuit', 'moment'],
      ['début', 'fin', 'ordre'],
      ['ami', 'ennemi', 'relation'],
      ['bruit', 'silence', 'son'],
      ['question', 'réponse', 'échange']
    ], intruders: [['jardin', 'lieu'], ['fenêtre', 'objet']],
    order: ['nuit', 'début', 'jardin', 'ennemi', 'bruit', 'réponse',
      'jour', 'fin', 'ami', 'fenêtre', 'silence', 'question'] },
    { title: 'La grande girouette', pairs: [
      ['public', 'privé', 'accès'],
      ['visible', 'invisible', 'perception'],
      ['possible', 'impossible', 'faisabilité'],
      ['certain', 'incertain', 'certitude'],
      ['intérieur', 'extérieur', 'position'],
      ['premier', 'dernier', 'rang']
    ], intruders: [['hebdomadaire', 'fréquence'], ['ovale', 'forme']],
    order: ['privé', 'visible', 'ovale', 'impossible', 'certain',
      'extérieur', 'public', 'invisible', 'dernier', 'possible',
      'hebdomadaire', 'incertain', 'intérieur', 'premier'] }
  ];

  function allWords(levelIndex) {
    var level = LEVELS[levelIndex];
    var words = [];
    level.pairs.forEach(function (pair) { words.push(pair[0], pair[1]); });
    level.intruders.forEach(function (item) { words.push(item[0]); });
    return words;
  }

  function pairIndexOf(levelIndex, word) {
    var pairs = LEVELS[levelIndex].pairs;
    for (var i = 0; i < pairs.length; i++) {
      if (pairs[i][0] === word || pairs[i][1] === word) return i;
    }
    return -1;
  }

  function createState(levelIndex) {
    return {
      level: levelIndex,
      selected: null,
      found: LEVELS[levelIndex].pairs.map(function () { return false; }),
      lockedByHint: LEVELS[levelIndex].pairs.map(function () { return false; }),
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
    if (foundCount(state) === LEVELS[state.level].pairs.length) {
      state.won = true;
      state.selected = null;
    }
    return state.won;
  }

  /* Toucher un mot : premier toucher = selection, second
     toucher = tentative de paire. Retoucher le mot selectionne
     annule la selection. Une paire juste se verrouille ; une
     paire fausse compte une erreur, sans perte ni blocage. */
  function choose(state, word) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    if (allWords(state.level).indexOf(word) === -1) {
      return { ok: false, reason: 'Ce mot n’est pas dans la grille.' };
    }
    var idx = pairIndexOf(state.level, word);
    if (idx !== -1 && state.found[idx]) {
      return { ok: false, reason: 'Cette paire est déjà trouvée.' };
    }
    if (state.selected === null) {
      state.selected = word;
      return { ok: true, selected: word,
        reason: '« ' + word + ' » sélectionné : touche son contraire.' };
    }
    if (state.selected === word) {
      state.selected = null;
      return { ok: true, selected: null, reason: 'Sélection annulée.' };
    }
    var first = state.selected;
    state.selected = null;
    var firstIdx = pairIndexOf(state.level, first);
    if (idx !== -1 && idx === firstIdx) {
      state.found[idx] = true;
      state.history.push(idx);
      var won = checkWin(state);
      return { ok: true, paired: true, pair: idx, won: won,
        reason: won
          ? 'Dernière paire : « ' + first + ' » / « ' + word +
            ' ». Niveau gagné, les deux intrus sont « ' +
            LEVELS[state.level].intruders[0][0] + ' » et « ' +
            LEVELS[state.level].intruders[1][0] + ' » !'
          : 'Paire trouvée : « ' + first + ' » / « ' + word + ' ».' };
    }
    state.errors += 1;
    return { ok: true, paired: false, errors: state.errors,
      reason: '« ' + first + ' » et « ' + word +
        ' » ne sont pas des contraires. Réessaie, sans pénalité.' };
  }

  /* Indice : verrouille la premiere paire non trouvee. Elle ne
     pourra pas etre defaite par l'annulation. */
  function hint(state) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    for (var i = 0; i < state.found.length; i++) {
      if (!state.found[i]) {
        state.found[i] = true;
        state.lockedByHint[i] = true;
        state.hints += 1;
        if (state.selected !== null &&
            pairIndexOf(state.level, state.selected) === i) {
          state.selected = null;
        }
        var won = checkWin(state);
        var pair = LEVELS[state.level].pairs[i];
        return { ok: true, pair: i, won: won,
          reason: 'Indice : « ' + pair[0] + ' » / « ' + pair[1] +
            ' » (' + pair[2] + ') verrouillée.' +
            (won ? ' Niveau gagné !' : '') };
      }
    }
    return { ok: false, reason: 'Toutes les paires sont trouvées.' };
  }

  /* Annulation : defait la derniere paire trouvee par le
     joueur (jamais une paire d'indice). */
  function undo(state) {
    var idx = state.history.pop();
    if (idx === undefined) {
      return { ok: false, reason: 'Rien à annuler.' };
    }
    state.found[idx] = false;
    state.won = false;
    state.selected = null;
    var pair = LEVELS[state.level].pairs[idx];
    return { ok: true, pair: idx,
      reason: 'Paire « ' + pair[0] + ' » / « ' + pair[1] + ' » défaite.' };
  }

  return {
    LEVELS: LEVELS,
    allWords: allWords,
    pairIndexOf: pairIndexOf,
    createState: createState,
    foundCount: foundCount,
    choose: choose,
    hint: hint,
    undo: undo
  };
});
