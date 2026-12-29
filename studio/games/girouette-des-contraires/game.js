/* La girouette des contraires - interface (tactile + clavier). */
(function () {
  'use strict';
  var R = window.GirouetteRules;
  var levelSelect = document.getElementById('level');
  var progress = document.getElementById('progress');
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
      ' (' + level.pairs.length + ' paires)';
    levelSelect.appendChild(opt);
  });

  function say(message) { info.textContent = message; }

  function render() {
    var level = R.LEVELS[state.level];
    levelSelect.value = String(state.level);
    progress.textContent = 'Paires : ' + R.foundCount(state) + '/' +
      level.pairs.length + ' · Erreurs : ' + state.errors +
      ' · Indices : ' + state.hints;
    board.innerHTML = '';
    level.order.forEach(function (word) {
      var idx = R.pairIndexOf(state.level, word);
      var found = idx !== -1 && state.found[idx];
      var intruder = idx === -1;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'word' +
        (state.selected === word ? ' chosen' : '') +
        (found ? ' found' : '') +
        (state.won && intruder ? ' intruder' : '');
      btn.textContent = found ? '✓ ' + word
        : (state.won && intruder ? word + ' (intrus)' : word);
      btn.disabled = found || state.won;
      btn.setAttribute('aria-pressed',
        state.selected === word ? 'true' : 'false');
      btn.setAttribute('aria-label', found
        ? word + ', paire trouvée'
        : (state.won && intruder
          ? word + ', intrus sans contraire dans la grille'
          : 'Toucher ' + word));
      btn.addEventListener('click', function () {
        var res = R.choose(state, word);
        say(res.reason);
        render();
      });
      board.appendChild(btn);
    });
    undoBtn.disabled = state.history.length === 0;
    nextBtn.hidden = !state.won || state.level >= R.LEVELS.length - 1;
  }

  levelSelect.addEventListener('change', function () {
    state = R.createState(Number(levelSelect.value));
    say('Nouveau niveau : ' + R.LEVELS[state.level].title +
      '. Trouve les ' + R.LEVELS[state.level].pairs.length +
      ' paires de contraires, deux intrus resteront seuls.');
    render();
  });
  hintBtn.addEventListener('click', function () {
    say(R.hint(state).reason);
    render();
  });
  undoBtn.addEventListener('click', function () {
    say(R.undo(state).reason);
    render();
  });
  resetBtn.addEventListener('click', function () {
    state = R.createState(state.level);
    say('Niveau recommencé : ' + R.LEVELS[state.level].title + '.');
    render();
  });
  nextBtn.addEventListener('click', function () {
    state = R.createState(state.level + 1);
    say('Niveau suivant : ' + R.LEVELS[state.level].title + '.');
    render();
  });
  document.addEventListener('keydown', function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
      event.preventDefault();
      undoBtn.click();
    }
  });

  say('Touche un mot, puis son contraire exact. Deux intrus n’ont pas de contraire dans la grille.');
  render();
})();
