/* Les vigies du marche - interface (tactile + clavier). */
(function () {
  'use strict';
  var R = window.VigiesRules;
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
    opt.textContent = R.levelLabel(i);
    levelSelect.appendChild(opt);
  });

  function say(message) { info.textContent = message; }

  function refocus(index) {
    if (state.won) {
      if (!nextBtn.hidden) { nextBtn.focus(); return true; }
      resetBtn.focus();
      return true;
    }
    var btn = board.querySelector('button.pick[data-index="' + index + '"]');
    if (btn && !btn.disabled) { btn.focus(); return true; }
    hintBtn.focus();
    return false;
  }

  function render() {
    levelSelect.value = String(state.level);
    progress.textContent = R.progressLabel(state);
    shelf.textContent = R.shelfLabel(state);
    board.innerHTML = R.boardMarkup(state);
    var buttons = board.querySelectorAll('button.pick');
    buttons.forEach(function (btn) {
      btn.style.left = btn.getAttribute('data-x') + '%';
      btn.style.top = btn.getAttribute('data-y') + '%';
    });
    buttons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var index = Number(btn.getAttribute('data-index'));
        var res = R.toggle(state, index);
        say(res.reason);
        render();
        refocus(index);
      });
    });
    undoBtn.disabled = state.history.length === 0;
    nextBtn.hidden = !state.won || state.level >= R.LEVELS.length - 1;
  }

  levelSelect.addEventListener('change', function () {
    state = R.createState(Number(levelSelect.value));
    say(R.startMessage(state));
    render();
  });
  hintBtn.addEventListener('click', function () {
    var res = R.hint(state);
    say(res.reason);
    render();
    if (res.ok) refocus(res.index);
  });
  undoBtn.addEventListener('click', function () {
    var res = R.undo(state);
    say(res.reason);
    render();
    if (res.ok) refocus(res.index); else hintBtn.focus();
  });
  resetBtn.addEventListener('click', function () {
    state = R.createState(state.level);
    say(R.startMessage(state));
    render();
    hintBtn.focus();
  });
  nextBtn.addEventListener('click', function () {
    state = R.createState(state.level + 1);
    say(R.startMessage(state));
    render();
    hintBtn.focus();
  });
  document.addEventListener('keydown', function (event) {
    var tag = event.target && event.target.tagName;
    var editable = event.target && event.target.isContentEditable;
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey &&
        !event.altKey && event.key.toLowerCase() === 'z' &&
        tag !== 'SELECT' && tag !== 'INPUT' && tag !== 'TEXTAREA' &&
        tag !== 'A' && tag !== 'SUMMARY' &&
        !editable && !undoBtn.disabled) {
      event.preventDefault();
      undoBtn.click();
    }
  });

  say(R.startMessage(state));
  render();
})();
