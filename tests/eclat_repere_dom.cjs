const assert = require("node:assert/strict"), fs = require("node:fs"), vm = require("node:vm");
const R = require("../studio/games/eclat-repere/rules.js");
class El {
  constructor(tagName = "DIV") {
    this.tagName = tagName; this.dataset = {}; this.handlers = {}; this.attrs = {};
    this.children = []; this.hidden = false; this.disabled = false; this.textContent = "";
    this.value = ""; this.checked = false; this.className = ""; this.type = "";
    this.isContentEditable = false;
  }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  addEventListener(k, f) { this.handlers[k] = f; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = [...nodes]; }
  click() { if (!this.disabled) { this.focus(); this.handlers.click?.(); } }
  focus() { doc.activeElement = this; }
}
const by = new Map();
const get = (id) => {
  if (!by.has(id)) by.set(id, new El(id === "level" || id === "duration" ? "SELECT" : "BUTTON"));
  return by.get(id);
};
get("duration").value = "1600";
const doc = { getElementById: get, createElement: (t) => new El(t.toUpperCase()), addEventListener: (k, f) => { doc[k] = f; } };
let pendingTimer = null;
const fakeSetTimeout = (fn, ms) => { pendingTimer = { fn, ms }; return 1; };
const fakeClearTimeout = () => { pendingTimer = null; };
vm.runInNewContext(
  fs.readFileSync(require.resolve("../studio/games/eclat-repere/game.js"), "utf8"),
  { document: doc, EclatRules: R, setTimeout: fakeSetTimeout, clearTimeout: fakeClearTimeout }
);
const cells = () => get("board").children;
let checks = 0;
for (const [i, level] of R.levels.entries()) {
  assert.equal(get("level").value, String(i));
  assert.equal(cells().length, R.size(level));
  assert.equal(get("progress").textContent, `0 / ${level.need}`);
  // Manche 1 : flash visible, grille verrouillée, puis réponse correcte.
  get("start").click();
  assert.equal(pendingTimer.ms, 1600, "durée réglable transmise au minuteur");
  const flashed = cells().filter((c) => c.dataset.flash === "true");
  assert.equal(flashed.length, 1, "une seule case brille");
  assert.equal(Number(flashed[0].dataset.index), R.targetAt(level, 0));
  assert.ok(cells().every((c) => c.disabled), "grille verrouillée pendant l'éclat");
  pendingTimer.fn();
  assert.ok(cells().every((c) => !c.disabled && c.dataset.flash === "false"));
  assert.equal(doc.activeElement, cells()[0]);
  get("hint").click();
  assert.match(get("info").textContent, new RegExp(`ligne ${R.hintRow(level, 0)}`));
  assert.equal(get("hint").disabled, true, "indice unique par manche");
  cells()[R.targetAt(level, 0)].click();
  assert.equal(get("progress").textContent, `1 / ${level.need}`);
  assert.equal(doc.activeElement, get("start"));
  // Manche 2 : erreur, nouvel éclat ailleurs.
  get("start").click(); pendingTimer.fn();
  const wrong = (R.targetAt(level, 1) + 1) % R.size(level);
  cells()[wrong].click();
  assert.equal(get("info").dataset.outcome, "invalid");
  assert.equal(get("progress").textContent, `1 / ${level.need}`);
  // Manches suivantes : deux réussites pour valider le niveau.
  for (const attempt of [2, 3]) {
    get("start").click(); pendingTimer.fn();
    cells()[R.targetAt(level, attempt)].click();
  }
  assert.equal(get("info").dataset.outcome, "won");
  const victory = get(i === R.levels.length - 1 ? "reset" : "next");
  assert.equal(doc.activeElement, victory);
  if (i < R.levels.length - 1) {
    get("next").click();
    assert.equal(doc.activeElement, get("level"));
    assert.equal(get("level").value, String(i + 1));
  } else {
    get("reset").click();
    assert.equal(get("progress").textContent, `0 / ${level.need}`);
  }
  checks++;
}
// Alternative accessible : annonce des coordonnées pendant l'éclat.
get("announce").checked = true;
get("start").click();
assert.match(get("info").textContent, /Éclat ligne \d+, colonne \d+/);
pendingTimer.fn();
console.log(`DOM simulé Éclat repéré : ${checks} niveaux gagnés, flash unique verrouillé, indice, erreur et annonce accessibles`);
