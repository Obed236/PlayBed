/* La rosace des voyelles - interface (tactile + clavier). */
(function () {
  'use strict';
  var R = window.RosaceRules;
  var levelSelect = document.getElementById('level');
  var progress = document.getElementById('progress');
  var shelf = document.getElementById('shelf');
  var board = document.getElementById('board');
  var info = document.getElementById('info');
  var hintBtn = document.getElementById('hint');
  var undoBtn = document.getElementById('undo');
  var resetBtn = document.getElementById('reset');
  var nextBtn = document.getElementById('next');
  var state = R.createState(0);

  R.LEVELS.forEach(function (level, i) {
    var opt = document.createElement('option');
    opt.value = String(i);
    opt.textContent = 'Niveau ' + (i + 1) + ' : ' + level.title +
      ' (4 mots à trouver)';
    levelSelect.appendChild(opt);
  });

  function say(message) { info.textContent = message; }

  /* Apres un rendu, le bouton touche est recree : on rend le
     focus a un mot encore jouable (le suivant dans l'ordre
     d'affichage, jamais un indice sur la solution), ou au
     bouton Niveau suivant / Indice si plus rien n'est jouable. */
  function focusAfter(afterWord) {
    var buttons = board.querySelectorAll('button.word:not(:disabled)');
    if (buttons.length === 0) {
      (nextBtn.hidden ? hintBtn : nextBtn).focus();
      return;
    }
    var target = buttons[0];
    if (afterWord) {
      var order = R.LEVELS[state.level].words;
      var start = order.indexOf(afterWord);
      for (var step = 1; step <= order.length; step++) {
        var candidate = order[(start + step) % order.length];
        for (var i = 0; i < buttons.length; i++) {
          if (buttons[i].getAttribute('data-word') === candidate) {
            target = buttons[i];
            step = order.length + 1;
            break;
          }
        }
      }
    }
    target.focus();
  }

  function refocusWord(word) {
    var again = board.querySelector(
      'button.word[data-word="' + word + '"]');
    if (again && !again.disabled) { again.focus(); return true; }
    return false;
  }

  function render() {
    var level = R.LEVELS[state.level];
    levelSelect.value = String(state.level);
    progress.textContent = 'Pétales posés : ' + state.found.length +
      '/' + R.TARGETS_PER_LEVEL + ' · Erreurs : ' + state.errors +
      ' · Indices : ' + state.hints;
    shelf.textContent = 'Suite à trouver : ' +
      R.patternLabel(state.level) +
      (state.found.length
        ? '  ·  Sur la rosace : ' + state.found.join(', ')
        : '  ·  Trouve les 4 mots dont les voyelles donnent ' +
          'exactement cette suite.');
    board.innerHTML = '';
    level.words.forEach(function (word) {
      var found = state.found.indexOf(word) !== -1;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'word' + (found ? ' placed' : '');
      btn.setAttribute('data-word', word);
      btn.textContent = found ? '✓ ' + word : word;
      btn.disabled = found || state.won;
      btn.setAttribute('aria-label', found
        ? '« ' + word + ' », déjà sur la rosace'
        : 'Essayer « ' + word + ' »');
      btn.addEventListener('click', function () {
        var res = R.choose(state, word);
        say(res.reason);
        render();
        if (res.correct) focusAfter(word);
        else refocusWord(word);
      });
      board.appendChild(btn);
    });
    var last = state.history[state.history.length - 1];
    undoBtn.disabled = !last || last.byHint;
    nextBtn.hidden = !state.won || state.level >= R.LEVELS.length - 1;
  }

  levelSelect.addEventListener('change', function () {
    state = R.createState(Number(levelSelect.value));
    say('Nouveau niveau : trouve les 4 mots en ' +
      R.patternLabel(state.level) + '.');
    render();
  });
  hintBtn.addEventListener('click', function () {
    var res = R.hint(state);
    say(res.reason);
    render();
    if (state.won) focusAfter(null);
  });
  undoBtn.addEventListener('click', function () {
    var wasNextFocused = document.activeElement === nextBtn;
    var wasUndoFocused = document.activeElement === undoBtn;
    var activeWord = document.activeElement &&
      document.activeElement.getAttribute &&
      document.activeElement.getAttribute('data-word');
    var res = R.undo(state);
    say(res.reason);
    render();
    if (wasNextFocused && nextBtn.hidden) focusAfter(null);
    else if (activeWord) {
      if (!refocusWord(activeWord)) focusAfter(activeWord);
    } else if (wasUndoFocused && undoBtn.disabled) hintBtn.focus();
  });
  resetBtn.addEventListener('click', function () {
    state = R.createState(state.level);
    say('Niveau recommencé : trouve les 4 mots en ' +
      R.patternLabel(state.level) + '.');
    render();
  });
  nextBtn.addEventListener('click', function () {
    state = R.createState(state.level + 1);
    say('Niveau suivant : trouve les 4 mots en ' +
      R.patternLabel(state.level) + '.');
    render();
    focusAfter(null);
  });
  document.addEventListener('keydown', function (event) {
    var tag = event.target && event.target.tagName;
    var editable = event.target && event.target.isContentEditable;
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey &&
        !event.altKey && event.key.toLowerCase() === 'z' &&
        tag !== 'SELECT' && tag !== 'INPUT' && tag !== 'TEXTAREA' &&
        !editable && !undoBtn.disabled) {
      event.preventDefault();
      undoBtn.click();
    }
  });

  say('Chaque niveau affiche une suite de voyelles, par exemple ' +
    'A → E. Trouve les 4 mots dont les voyelles, lues lettre à ' +
    'lettre, donnent exactement cette suite. Les accents ' +
    'comptent pour leur voyelle : « école » donne E → O → E. ' +
    'Une erreur ne fait pas perdre : réessaie librement.');
  render();
})();
