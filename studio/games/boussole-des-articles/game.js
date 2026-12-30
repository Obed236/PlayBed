/* La boussole des articles - interface (tactile + clavier). */
(function () {
  'use strict';
  var R = window.BoussoleRules;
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
      ' (' + level.words.length + ' noms)';
    levelSelect.appendChild(opt);
  });

  function say(message) { info.textContent = message; }

  function render() {
    var level = R.LEVELS[state.level];
    levelSelect.value = String(state.level);
    progress.textContent = 'Cartes : ' + R.foundCount(state) + '/' +
      level.words.length + ' · Erreurs : ' + state.errors +
      ' · Indices : ' + state.hints;
    board.innerHTML = '';
    level.order.forEach(function (word) {
      var idx = R.wordIndexOf(state.level, word);
      var entry = level.words[idx];
      var found = state.found[idx];
      var card = document.createElement('div');
      card.className = 'card' + (found ? ' found' : '');
      var label = document.createElement('div');
      label.className = 'card-word';
      label.textContent = found ? '✓ ' + entry[1] + ' ' + word : word;
      card.appendChild(label);
      var choices = document.createElement('div');
      choices.className = 'choices';
      ['un', 'une'].forEach(function (article) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'choice';
        btn.textContent = article;
        btn.disabled = found || state.won;
        btn.setAttribute('aria-label',
          'Choisir « ' + article + ' ' + word + ' »');
        btn.addEventListener('click', function () {
          var res = R.choose(state, word, article);
          say(res.reason);
          render();
        });
        choices.appendChild(btn);
      });
      card.appendChild(choices);
      board.appendChild(card);
    });
    undoBtn.disabled = state.history.length === 0;
    nextBtn.hidden = !state.won || state.level >= R.LEVELS.length - 1;
  }

  levelSelect.addEventListener('change', function () {
    state = R.createState(Number(levelSelect.value));
    say('Nouveau niveau : ' + R.LEVELS[state.level].title +
      '. Pour chaque nom, choisis « un » ou « une ».');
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

  say('Pour chaque nom, choisis « un » ou « une ». ' +
    'Une erreur ne fait pas perdre : réessaie librement.');
  render();
})();
