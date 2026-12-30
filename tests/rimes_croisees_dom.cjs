"use strict";
// Test DOM Rimes croisées (sans dépendance) : rules.js +
// game.js chargés dans un contexte vm sur un DOM minimal fidèle
// aux id réels de index.html.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const DIR = path.join(__dirname, "..", "studio", "games",
                      "rimes-croisees");

class El {
  constructor(tag, doc) {
    this.tagName = tag.toUpperCase(); this.ownerDocument = doc;
    this.children = []; this._classes = new Set();
    this.dataset = {}; this._listeners = {}; this._attrs = {};
    this._text = ""; this._html = ""; this.id = "";
    this.disabled = false; this.value = ""; this.type = "";
    const self = this;
    this.classList = {
      add: (n) => self._classes.add(n),
      contains: (n) => self._classes.has(n),
      toggle: (n, force) => {
        if (force === undefined) force = !self._classes.has(n);
        if (force) self._classes.add(n); else self._classes.delete(n);
        return force;
      }
    };
  }
  get className() { return [...this._classes].join(" "); }
  set className(v) {
    this._classes = new Set(String(v).split(/\s+/).filter(Boolean));
  }
  get textContent() {
    return this._text + this.children.map((c) => c.textContent).join("");
  }
  set textContent(v) { this._text = String(v); this.children = []; }
  set innerHTML(v) {
    this._html = String(v);
    if (v === "") { this.children = []; this._text = ""; }
  }
  get innerHTML() { return this._html; }
  appendChild(child) { this.children.push(child); return child; }
  setAttribute(name, value) { this._attrs[name] = String(value); }
  getAttribute(name) { return this._attrs[name]; }
  addEventListener(type, fn) {
    (this._listeners[type] ||= []).push(fn);
  }
  dispatch(type, event = {}) {
    event.type = type; event.target = this;
    event.preventDefault ||= () => {};
    for (const fn of this._listeners[type] || []) fn(event);
    return event;
  }
  click() { if (!this.disabled) this.dispatch("click"); }
  focus() { this.ownerDocument.activeElement = this; }
  querySelector(selector) {
    const match = selector.match(/\[data-index="(\d+)"\]/);
    if (match)
      return this.children.find(
        (c) => String(c.dataset.index) === match[1]) || null;
    if (selector.startsWith("."))
      return this.children.find(
        (c) => c._classes.has(selector.slice(1))) || null;
    return null;
  }
}


const byId = {};
const docListeners = {};
const documentShim = {
  activeElement: null,
  createElement: (tag) => new El(tag, documentShim),
  getElementById: (id) => byId[id] || null,
  addEventListener: (type, fn) => {
    (docListeners[type] ||= []).push(fn);
  }
};
function register(id, tag) {
  const el = new El(tag || "div", documentShim);
  el.id = id; byId[id] = el; return el;
}
["level", "attempts", "board", "pool", "info", "validate",
 "hint", "undo", "reset", "next"].forEach((id) => register(id));
byId["next"].hidden = true;

const sandbox = { console, document: documentShim };
sandbox.window = sandbox;
vm.createContext(sandbox);
for (const file of ["rules.js", "game.js"])
  vm.runInContext(fs.readFileSync(path.join(DIR, file), "utf8"),
                  sandbox, { filename: file });

function allButtons(node, out) {
  out = out || [];
  if (node.tagName === "BUTTON") out.push(node);
  (node.children || []).forEach((c) => allButtons(c, out));
  return out;
}
function boardButton(focusId) {
  return allButtons(byId["board"])
    .find((b) => b.dataset.focusId === focusId);
}
function poolButton(focusId) {
  return allButtons(byId["pool"])
    .find((b) => b.dataset.focusId === focusId);
}

// Niveau 1 : quatrain vide, quatre candidats, schéma ABAB.
assert.strictEqual(byId["level"].children.length, 6);
assert.match(byId["info"].textContent, /Niveau 1/);
assert.match(byId["attempts"].textContent, /schéma ABAB/);
assert.strictEqual(byId["board"].children.length, 4);
assert.match(byId["board"].textContent, /rime A/);
assert.match(byId["board"].textContent, /rime B/);
assert.match(byId["board"].textContent, /thème : lumière/);
assert.strictEqual(allButtons(byId["pool"]).length, 4);
assert.match(byId["pool"].textContent, /toujours/);
assert.strictEqual(byId["next"].hidden, true);
assert.strictEqual(byId["undo"].disabled, true);

// Vers vide sans mot choisi : message, aucun placement.
boardButton("slot-0").click();
assert.match(byId["info"].textContent, /Choisis d'abord/);

// Choisir un mot puis un vers : focus préservé sur le vers.
poolButton("chip-0").focus();
poolButton("chip-0").click();
assert.match(byId["info"].textContent, /choisi/);
assert.strictEqual(poolButton("chip-0").getAttribute("aria-pressed"),
                   "true");
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "chip-0");
boardButton("slot-0").focus();
boardButton("slot-0").click();
assert.match(byId["info"].textContent, /placé au vers 1/);
assert.strictEqual(boardButton("slot-0").textContent, "jour");
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "slot-0");
assert.strictEqual(byId["undo"].disabled, false);

// Ctrl+Z annule et préserve le focus.
docListeners["keydown"].forEach((fn) =>
  fn({ ctrlKey: true, key: "z", preventDefault() {} }));
assert.match(byId["info"].textContent, /annulé/);
assert.strictEqual(boardButton("slot-0").textContent, "à placer");
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "slot-0");

// Validation incomplète : aucun essai consommé.
byId["validate"].click();
assert.match(byId["info"].textContent, /incomplet/);
assert.match(byId["attempts"].textContent, /Validations 0\/3/);

// Placement faux complet, validation motivée, retrait au clic.
function placeWord(chip, slot) {
  poolButton(chip).click();
  boardButton(slot).click();
}
placeWord("chip-1", "slot-0"); // fleur
placeWord("chip-0", "slot-1"); // jour
placeWord("chip-3", "slot-2"); // douceur
placeWord("chip-2", "slot-3"); // toujours
byId["validate"].click();
assert.match(byId["info"].textContent, /Pas encore/);
assert.match(byId["info"].textContent, /hors thème/);
assert.match(byId["attempts"].textContent, /Validations 1\/3/);
assert.strictEqual(documentShim.activeElement, byId["info"]);
boardButton("slot-0").click();
assert.match(byId["info"].textContent, /retiré du vers 1/);

// Indices jusqu'à la solution, victoire, niveau suivant.
let guard = 0;
while (!/déjà placé/.test(byId["info"].textContent) && guard < 8) {
  byId["hint"].click();
  guard++;
}
byId["validate"].click();
assert.match(byId["info"].textContent, /Quatrain validé/);
assert.strictEqual(byId["next"].hidden, false);
assert.strictEqual(byId["validate"].disabled, true);
byId["next"].focus();
byId["next"].click();
assert.match(byId["info"].textContent, /Niveau 2/);
assert.strictEqual(byId["level"].value, "1");
assert.strictEqual(byId["next"].hidden, true);
assert.strictEqual(documentShim.activeElement, byId["info"]);

// Niveau 6 : six candidats, recommencer remet à zéro.
byId["level"].value = "5";
byId["level"].dispatch("change");
assert.match(byId["info"].textContent, /Niveau 6/);
assert.strictEqual(allButtons(byId["pool"]).length, 6);
assert.match(byId["board"].textContent, /Sous le pont coule/);
placeWord("chip-0", "slot-0");
assert.strictEqual(boardButton("slot-0").textContent, "lumière");
byId["reset"].click();
assert.match(byId["info"].textContent, /Niveau 6/);
assert.strictEqual(boardButton("slot-0").textContent, "à placer");
assert.strictEqual(byId["undo"].disabled, true);

console.log("rimes_croisees_dom OK");
