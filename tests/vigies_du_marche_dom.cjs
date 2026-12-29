/* Tests DOM simules vigies-du-marche : focus victoire 6/6, Ctrl+Z. */
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const R = require('../studio/games/vigies-du-marche/rules.js');

let active = null;
function makeEl(tag) {
  const el = { tagName: tag, children: [], listeners: {}, style: {},
    disabled: false, hidden: false, value: '', textContent: '', attrs: {},
    appendChild(c) { this.children.push(c); },
    addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); },
    dispatch(t, ev) { (this.listeners[t] || []).forEach(f => f(ev || { target: this })); },
    click() { this.dispatch('click', { target: this }); },
    focus() { active = this; },
    getAttribute(n) { return this.attrs[n]; } };
  return el;
}
const els = {};
['level','progress','shelf','board','info','hint','undo','reset','next']
  .forEach(id => { els[id] = makeEl(id === 'level' ? 'SELECT' : 'BUTTON'); els[id].id = id; });
els.board.tagName = 'DIV';
let boardButtons = [];
Object.defineProperty(els.board, 'innerHTML', {
  set(html) {
    assert.ok(!/style=/.test(html), 'aucun style inline dans le plateau');
    boardButtons = [...html.matchAll(/data-index="(\d+)"(?: data-x="([\d.]+)" data-y="([\d.]+)")?/g)]
      .map(m => { const b = makeEl('BUTTON'); b.attrs['data-index'] = m[1];
        if (m[2] !== undefined) { b.attrs['data-x'] = m[2]; b.attrs['data-y'] = m[3]; }
        return b; });
  },
  get() { return ''; }
});
els.board.querySelectorAll = () => boardButtons;
els.board.querySelector = sel => {
  const m = sel.match(/data-index="(\d+)"/);
  return boardButtons.find(b => b.attrs['data-index'] === m[1]) || null;
};
let keydown = null;
global.window = { VigiesRules: R };
global.document = {
  getElementById: id => els[id],
  createElement: tag => makeEl(tag.toUpperCase()),
  addEventListener: (t, f) => { if (t === 'keydown') keydown = f; }
};
eval(fs.readFileSync(path.join(__dirname, '..', 'studio', 'games',
  'vigies-du-marche', 'game.js'), 'utf8'));

function ctrlZ(target) {
  let prevented = false;
  keydown({ ctrlKey: true, metaKey: false, shiftKey: false, altKey: false,
    key: 'z', target, preventDefault() { prevented = true; } });
  return prevented;
}
for (let li = 0; li < 6; li++) {
  els.level.value = String(li);
  els.level.dispatch('change', { target: els.level });
  // positions CSSOM appliquees quand data-x/data-y presents
  boardButtons.forEach(b => {
    if (b.attrs['data-x'] !== undefined) {
      assert.strictEqual(b.style.left, b.attrs['data-x'] + '%');
      assert.strictEqual(b.style.top, b.attrs['data-y'] + '%');
    }
  });
  let guard = 0;
  while (els.next.hidden && guard < 40) {
    const before = els.progress.textContent;
    els.hint.click(); guard++;
    if (els.next.hidden && li < 5) assert.ok(els.progress.textContent !== before || guard > 1);
    if (li === 5 && active === els.reset) break;
  }
  // victoire atteinte : focus Suite (niveaux 1-5) ou Recommencer (6)
  if (li < 5) {
    assert.strictEqual(els.next.hidden, false, 'Suite visible niveau ' + li);
    assert.strictEqual(active, els.next, 'focus Suite niveau ' + li);
  } else {
    assert.strictEqual(active, els.reset, 'focus Recommencer niveau 6');
  }
  // Ctrl+Z depuis A et SUMMARY : aucun annulation
  const prog = els.progress.textContent;
  assert.strictEqual(ctrlZ({ tagName: 'A' }), false);
  assert.strictEqual(ctrlZ({ tagName: 'SUMMARY' }), false);
  assert.strictEqual(els.progress.textContent, prog, 'pas d annulation A/SUMMARY');
  // Ctrl+Z depuis Suite/Recommencer : annule le dernier choix
  assert.strictEqual(ctrlZ(li < 5 ? els.next : els.reset), true);
  assert.strictEqual(els.next.hidden, true, 'victoire annulee niveau ' + li);
}
console.log('vigies-du-marche DOM OK (focus victoire 6/6, Ctrl+Z Suite/A/SUMMARY)');
