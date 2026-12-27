"use strict";
// Test DOM Fuseaux en escale (sans dépendance) : rules.js +
// game.js chargés dans un contexte vm sur un DOM minimal fidèle
// aux id réels de index.html.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const DIR = path.join(__dirname, "..", "studio", "games",
                      "fuseaux-en-escale");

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
["level", "budget", "board", "info", "validate", "hint", "undo",
 "reset", "next"].forEach((id) => register(id));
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

// Niveau 1 : 3 étapes, 2 vols, info et budget affichés.
assert.strictEqual(byId["level"].children.length, 6);
assert.match(byId["info"].textContent, /Niveau 1/);
assert.match(byId["budget"].textContent, /budget 16 h/);
assert.strictEqual(byId["board"].children.length, 5);
assert.match(byId["board"].textContent, /Almaty/);
assert.match(byId["board"].textContent, /Brisbane/);
assert.strictEqual(byId["next"].hidden, true);
assert.strictEqual(byId["undo"].disabled, true);

// Stepper départ : focus préservé après re-rendu.
const plus = boardButton("departure-plus");
plus.focus();
plus.click();
assert.match(byId["info"].textContent, /Départ avancé/);
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "departure-plus");
assert.strictEqual(byId["undo"].disabled, false);

// Ctrl+Z annule.
docListeners["keydown"].forEach((fn) =>
  fn({ ctrlKey: true, key: "z", preventDefault() {} }));
assert.match(byId["info"].textContent, /annulé/);

// Validation ratée : raison affichée, compteur incrémenté.
byId["validate"].click();
assert.match(byId["info"].textContent, /Pas encore/);
assert.match(byId["budget"].textContent, /validations 1\/3/);
assert.strictEqual(documentShim.activeElement, byId["info"]);

// Indices jusqu'à la solution, puis victoire et niveau suivant.
let guard = 0;
while (!/déjà réglé/.test(byId["info"].textContent) && guard < 8) {
  byId["hint"].click();
  guard++;
}
byId["validate"].click();
assert.match(byId["info"].textContent, /Voyage validé/);
assert.strictEqual(byId["next"].hidden, false);
assert.strictEqual(byId["validate"].disabled, true);

// Niveau suivant puis changement de niveau par le sélecteur.
byId["next"].click();
assert.match(byId["info"].textContent, /Niveau 2/);
assert.strictEqual(byId["level"].value, "1");
byId["level"].value = "5";
byId["level"].dispatch("change");
assert.match(byId["info"].textContent, /Niveau 6/);
assert.match(byId["board"].textContent, /Nouméa/);
// Escale bornée : le bouton moins est désactivé à 1 h.
assert.strictEqual(boardButton("layover-0-minus").disabled, true);
boardButton("layover-0-plus").click();
assert.match(byId["info"].textContent, /Escale à Lisbonne : 2 h/);
// Recommencer remet le niveau à zéro.
byId["reset"].click();
assert.match(byId["info"].textContent, /Niveau 6/);
assert.strictEqual(boardButton("layover-0-minus").disabled, true);

console.log("fuseaux_en_escale_dom OK");
