/* Le classeur des mots - interface (tactile + clavier). */
(function () {
  'use strict';
  var R = window.ClasseurRules;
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
      ' (' + level.words.length + ' mots)';
    levelSelect.appendChild(opt);
  });

  function say(message) { info.textContent = message; }

  /* Apres un rendu, le bouton touche est recree : on rend le
     focus a un mot encore a jouer (le suivant dans l'ordre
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
      var order = R.LEVELS[state.level].order;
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

  function render() {
    var level = R.LEVELS[state.level];
    levelSelect.value = String(state.level);
    progress.textContent = 'Mots rangés : ' + R.placedCount(state) +
      '/' + level.words.length + ' · Erreurs : ' + state.errors +
      ' · Indices : ' + state.hints;
    shelf.textContent = state.placed.length
      ? state.placed.map(function (word, i) {
          return (i + 1) + '. ' + word;
        }).join('  →  ')
      : 'Le classeur est vide : quel mot vient en premier ?';
    board.innerHTML = '';
    level.order.forEach(function (word) {
      var rank = state.placed.indexOf(word);
      var placed = rank !== -1;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'word' + (placed ? ' placed' : '');
      btn.setAttribute('data-word', word);
      btn.textContent = placed ? '✓ ' + (rank + 1) + '. ' + word : word;
      btn.disabled = placed || state.won;
      btn.setAttribute('aria-label', placed
        ? '« ' + word + ' », rangé en position ' + (rank + 1)
        : 'Ranger « ' + word + ' » maintenant');
      btn.addEventListener('click', function () {
        var res = R.choose(state, word);
        say(res.reason);
        render();
        if (res.correct) focusAfter(word);
        else {
          var again = board.querySelector(
            'button.word[data-word="' + word + '"]');
          if (again) again.focus();
        }
      });
      board.appendChild(btn);
    });
    var last = state.history[state.history.length - 1];
    undoBtn.disabled = !last || last.byHint;
    nextBtn.hidden = !state.won || state.level >= R.LEVELS.length - 1;
  }

  levelSelect.addEventListener('change', function () {
    state = R.createState(Number(levelSelect.value));
    say('Nouveau niveau : ' + R.LEVELS[state.level].title +
      '. Touche les mots dans l’ordre alphabétique.');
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
      /* Ctrl+Z depuis un mot jouable : le plateau est reconstruit,
         rendre le focus au nouveau bouton du meme mot. */
      var again = board.querySelector(
        'button.word[data-word="' + activeWord + '"]');
      if (again && !again.disabled) again.focus();
      else focusAfter(activeWord);
    } else if (wasUndoFocused && undoBtn.disabled) hintBtn.focus();
  });
  resetBtn.addEventListener('click', function () {
    state = R.createState(state.level);
    say('Niveau recommencé : ' + R.LEVELS[state.level].title + '.');
    render();
  });
  nextBtn.addEventListener('click', function () {
    state = R.createState(state.level + 1);
    say('Niveau suivant : ' + R.LEVELS[state.level].title +
      '. Touche les mots dans l’ordre alphabétique.');
    render();
    focusAfter(null);
  });
  document.addEventListener('keydown', function (event) {
    var tag = event.target && event.target.tagName;
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey &&
        !event.altKey && event.key.toLowerCase() === 'z' &&
        tag !== 'SELECT' && tag !== 'INPUT' && tag !== 'TEXTAREA' &&
        !undoBtn.disabled) {
      event.preventDefault();
      undoBtn.click();
    }
  });

  say('Touche les mots dans l’ordre alphabétique du dictionnaire. ' +
    'Les accents sont ignorés : « école » se classe comme « ecole ». ' +
    'Une erreur ne fait pas perdre : réessaie librement.');
  render();
})();
