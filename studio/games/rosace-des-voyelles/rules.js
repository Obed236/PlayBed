/* La rosace des voyelles - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : chaque niveau affiche une
   suite de voyelles (par exemple A puis E). Parmi dix mots,
   quatre exactement ont pour voyelles, lues lettre a lettre
   et accents replies, cette suite et aucune autre. Les
   leurres partagent un prefixe ou portent une voyelle en
   trop. Toucher un bon mot le pose sur la rosace ; toucher
   un leurre compte une erreur sans faire perdre. L'ensemble
   solution est unique par construction : l'extraction des
   voyelles de chaque mot est deterministe, et les tests
   verifient qu'exactement quatre mots par niveau donnent la
   suite cible. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.RosaceRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* pattern: suite cible. words: les dix mots affiches dans
     l'ordre d'affichage deterministe (cibles et leurres
     entrelaces, jamais deux cibles cote a cote). Aucun mot
     repete d'un niveau a l'autre : 60 mots au total. */
  var LEVELS = [
    { title: 'A puis E', pattern: ['a', 'e'], words: [
      'pomme', 'table', 'jardin', 'carte', 'maison', 'lampe',
      'soleil', 'vache', 'banane', 'porte'] },
    { title: 'I puis O', pattern: ['i', 'o'], words: [
      'violon', 'lion', 'piano', 'citron', 'pigeon', 'pion',
      'citrouille', 'mignon', 'pivoine', 'olive'] },
    { title: 'E puis A', pattern: ['e', 'a'], words: [
      'fenêtre', 'regard', 'brebis', 'cheval', 'serpent',
      'renard', 'chemin', 'levant', 'grenade', 'velours'] },
    { title: 'A puis O', pattern: ['a', 'o'], words: [
      'raison', 'ballon', 'avion', 'salon', 'saison', 'dragon',
      'camion', 'savon', 'pantalon', 'mouton'] },
    { title: 'E, I, E', pattern: ['e', 'i', 'e'], words: [
      'bergère', 'cerise', 'cerisier', 'chemise', 'cheminée',
      'remise', 'merisier', 'devise', 'petit', 'désir'] },
    { title: 'I, A, E', pattern: ['i', 'a', 'e'], words: [
      'piraterie', 'pirate', 'girafon', 'girafe', 'miroir',
      'miracle', 'tiroir', 'tirage', 'pianiste', 'diamant'] }
  ];
  var TARGETS_PER_LEVEL = 4;

  /* Voyelles d'un mot, lettre a lettre : minuscules, accents
     replies (e accentue compte pour e), ligatures developpees.
     Le y n'est pas une voyelle ici, et aucun niveau n'en
     contient. */
  function vowelsOf(word) {
    var folded = String(word).toLowerCase()
      .replace(/œ/g, 'oe').replace(/æ/g, 'ae')
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    var out = [];
    for (var i = 0; i < folded.length; i++) {
      if ('aeiou'.indexOf(folded[i]) !== -1) out.push(folded[i]);
    }
    return out;
  }

  function samePattern(a, b) {
    if (a.length !== b.length) return false;
    for (var i = 0; i < a.length; i++) {
      if (a[i] !== b[i]) return false;
    }
    return true;
  }

  function isTarget(levelIndex, word) {
    return samePattern(vowelsOf(word), LEVELS[levelIndex].pattern);
  }

  function patternLabel(levelIndex) {
    return LEVELS[levelIndex].pattern.map(function (v) {
      return v.toUpperCase();
    }).join(' → ');
  }

  function createState(levelIndex) {
    return {
      level: levelIndex,
      found: [],
      history: [],
      errors: 0,
      hints: 0,
      won: false
    };
  }

  function checkWin(state) {
    if (state.found.length === TARGETS_PER_LEVEL) state.won = true;
    return state.won;
  }

  function place(state, word, byHint) {
    state.found.push(word);
    state.history.push({ word: word, byHint: byHint });
    return checkWin(state);
  }

  /* Toucher un mot : si ses voyelles forment exactement la
     suite cible, il rejoint la rosace ; sinon erreur comptee,
     sans perte, et le message montre la suite reelle du mot
     pour apprendre la regle. */
  function choose(state, word) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    var level = LEVELS[state.level];
    if (level.words.indexOf(word) === -1) {
      return { ok: false, reason: 'Ce mot n’est pas dans le niveau.' };
    }
    if (state.found.indexOf(word) !== -1) {
      return { ok: false, reason: '« ' + word + ' » est déjà sur la rosace.' };
    }
    if (isTarget(state.level, word)) {
      var won = place(state, word, false);
      return { ok: true, correct: true, word: word, won: won,
        reason: won
          ? '« ' + word + ' » : quatrième pétale, rosace complète avec ' +
            state.errors + ' erreur' + (state.errors > 1 ? 's' : '') + ' !'
          : 'Oui, « ' + word + ' » donne ' + patternLabel(state.level) +
            '. Encore ' + (TARGETS_PER_LEVEL - state.found.length) +
            ' à trouver.' };
    }
    state.errors += 1;
    var actual = vowelsOf(word).map(function (v) {
      return v.toUpperCase();
    }).join(' → ');
    return { ok: true, correct: false, word: word,
      errors: state.errors,
      reason: '« ' + word + ' » donne ' + actual + ', pas ' +
        patternLabel(state.level) + '. Réessaie, sans pénalité.' };
  }

  /* Indice : pose le premier mot cible pas encore trouve,
     dans l'ordre d'affichage. Il ne pourra pas etre defait
     tant qu'il est le dernier pose. */
  function hint(state) {
    if (state.won) return { ok: false, reason: 'Niveau déjà gagné.' };
    var level = LEVELS[state.level];
    for (var i = 0; i < level.words.length; i++) {
      var word = level.words[i];
      if (state.found.indexOf(word) === -1 &&
          isTarget(state.level, word)) {
        state.hints += 1;
        var won = place(state, word, true);
        return { ok: true, word: word, won: won,
          reason: 'Indice : « ' + word + ' » donne ' +
            patternLabel(state.level) + '.' +
            (won ? ' Rosace complète !' : '') };
      }
    }
    return { ok: false, reason: 'Tous les pétales sont posés.' };
  }

  /* Annulation : retire le dernier petale pose par le joueur.
     Un petale d'indice reste en place. */
  function undo(state) {
    var last = state.history[state.history.length - 1];
    if (!last) return { ok: false, reason: 'Rien à annuler.' };
    if (last.byHint) {
      return { ok: false,
        reason: 'Le dernier pétale vient d’un indice : il reste en place.' };
    }
    state.history.pop();
    state.found.pop();
    state.won = false;
    return { ok: true, word: last.word,
      reason: '« ' + last.word + ' » quitte la rosace : à toi de le retrouver.' };
  }

  return {
    LEVELS: LEVELS,
    TARGETS_PER_LEVEL: TARGETS_PER_LEVEL,
    vowelsOf: vowelsOf,
    isTarget: isTarget,
    patternLabel: patternLabel,
    createState: createState,
    choose: choose,
    hint: hint,
    undo: undo
  };
});
