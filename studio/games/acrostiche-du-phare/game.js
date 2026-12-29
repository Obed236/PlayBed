/* L'acrostiche du phare - interface (tactile + clavier). */
(function () {
  'use strict';
  var R = window.AcrosticheRules;
  var levelSelect = document.getElementById('level');
  var progress = document.getElementById('progress');
  var board = document.getElementById('board');
  var info = document.getElementById('info');
  var validateBtn = document.getElementById('validate');
  var hintBtn = document.getElementById('hint');
  var undoBtn = document.getElementById('undo');
  var resetBtn = document.getElementById('reset');
  var nextBtn = document.getElementById('next');
  var state = R.createState(0);

  R.LEVELS.forEach(function (level, i) {
    var opt = document.createElement('option');
    opt.value = String(i);
    opt.textContent = 'Niveau ' + (i + 1) + ' (' + level.rows.length + ' lignes)';
    levelSelect.appendChild(opt);
  });

  function say(message) { info.textContent = message; }

  function focusWord(rowIndex, word) {
    var buttons = board.querySelectorAll('button.word');
    for (var k = 0; k < buttons.length; k++) {
      if (buttons[k].getAttribute('data-row') === String(rowIndex) &&
          buttons[k].getAttribute('data-word') === word &&
          !buttons[k].disabled) {
        buttons[k].focus();
        return;
      }
    }
    validateBtn.focus();
  }

  function render() {
    var level = R.LEVELS[state.level];
    levelSelect.value = String(state.level);
    var filled = state.picks.filter(Boolean).length;
    progress.textContent = 'Mot caché : ' + level.theme +
      ' Initiales : ' + R.spelled(state) + ' (' + filled + '/' +
      level.rows.length + ' lignes)';
    board.innerHTML = '';
    level.rows.forEach(function (row, i) {
      var line = document.createElement('div');
      line.className = 'row';
      var letter = document.createElement('span');
      letter.className = 'letter' + (state.picks[i] ? ' filled' : '');
      letter.textContent = state.picks[i] ? R.initial(state.picks[i]) : '·';
      letter.setAttribute('aria-hidden', 'true');
      var field = document.createElement('span');
      field.className = 'field';
      field.textContent = row[0];
      line.appendChild(letter);
      line.appendChild(field);
      R.optionsFor(state.level, i).forEach(function (word) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'word' + (state.picks[i] === word ? ' chosen' : '');
        btn.textContent = word;
        btn.disabled = state.locked[i] || state.won;
        btn.setAttribute('aria-pressed', state.picks[i] === word ? 'true' : 'false');
        btn.setAttribute('aria-label', 'Ligne ' + (i + 1) + ', ' + row[0] +
          ' : choisir ' + word);
        btn.setAttribute('data-row', String(i));
        btn.setAttribute('data-word', word);
        btn.addEventListener('click', function () {
          var res = R.choose(state, i, word);
          say(res.ok ? 'Initiales : ' + R.spelled(state) + '.' : res.reason);
          render();
          /* Le plateau est reconstruit : restituer le focus au bouton
             equivalent pour ne pas le perdre au clavier. */
          focusWord(i, word);
        });
        line.appendChild(btn);
      });
      board.appendChild(line);
    });
    undoBtn.disabled = state.history.length === 0;
    nextBtn.hidden = !state.won || state.level >= R.LEVELS.length - 1;
  }

  levelSelect.addEventListener('change', function () {
    state = R.createState(Number(levelSelect.value));
    say('Nouveau niveau. Indice : ' + R.LEVELS[state.level].theme);
    render();
  });
  validateBtn.addEventListener('click', function () {
    var res = R.validate(state);
    say(res.reason);
    render();
    if (state.won) (nextBtn.hidden ? resetBtn : nextBtn).focus();
  });
  hintBtn.addEventListener('click', function () {
    var res = R.hint(state);
    say(res.ok ? 'Indice : ligne ' + (res.row + 1) + ' verrouillée sur le bon mot.'
      : res.reason);
    render();
  });
  undoBtn.addEventListener('click', function () {
    var wasNextFocused = document.activeElement === nextBtn;
    var wasUndoFocused = document.activeElement === undoBtn;
    var activeRow = document.activeElement &&
      document.activeElement.getAttribute &&
      document.activeElement.getAttribute('data-row');
    var activeWord = document.activeElement &&
      document.activeElement.getAttribute &&
      document.activeElement.getAttribute('data-word');
    var res = R.undo(state);
    say(res.ok ? 'Choix annulé. Initiales : ' + R.spelled(state) + '.' : res.reason);
    render();
    if ((wasNextFocused && nextBtn.hidden) ||
        (wasUndoFocused && undoBtn.disabled)) {
      validateBtn.focus();
    } else if (activeRow !== null && activeRow !== undefined && activeWord) {
      focusWord(Number(activeRow), activeWord);
    }
  });
  resetBtn.addEventListener('click', function () {
    state = R.createState(state.level);
    say('Niveau recommencé. Indice : ' + R.LEVELS[state.level].theme);
    render();
  });
  nextBtn.addEventListener('click', function () {
    state = R.createState(state.level + 1);
    say('Niveau suivant. Indice : ' + R.LEVELS[state.level].theme);
    render();
    levelSelect.focus();
  });
  document.addEventListener('keydown', function (event) {
    var tag = event.target && event.target.tagName;
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey &&
        !event.altKey && event.key.toLowerCase() === 'z' &&
        tag !== 'SELECT' && tag !== 'INPUT' && tag !== 'TEXTAREA' &&
        !(event.target && event.target.isContentEditable) &&
        state.history.length > 0) {
      event.preventDefault();
      undoBtn.click();
    }
  });

  say('Choisis un mot par ligne : les initiales, de haut en bas, doivent épeler le mot caché.');
  render();
})();
