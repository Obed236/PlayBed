"use strict";
// Test DOM Chemin des nombres (sans dépendance) : rules.js +
// game.js chargés dans un contexte vm sur un DOM minimal fidèle
// aux id réels de index.html.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const DIR = path.join(__dirname, "..", "studio", "games",
                      "chemin-des-nombres");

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
["level", "progress", "board", "pool", "info", "validate",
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
function cellButton(focusId) {
  return allButtons(byId["board"])
    .find((b) => b.dataset.focusId === focusId);
}
function chipButton(focusId) {
  return allButtons(byId["pool"])
    .find((b) => b.dataset.focusId === focusId);
}

// Niveau 1 : 4x4, 7 indices, 2 suggéré, aucun conflit.
assert.strictEqual(byId["level"].children.length, 6);
assert.match(byId["info"].textContent, /Niveau 1/);
assert.match(byId["info"].textContent, /Nombre suggéré : 2/);
assert.match(byId["progress"].textContent, /7\/16 nombres placés/);
assert.match(byId["progress"].textContent, /aucun conflit/);
assert.strictEqual(byId["board"].children.length, 16);
assert.strictEqual(byId["board"].className, "board cols-4");
assert.strictEqual(cellButton("cell-2").textContent, "6");
assert.ok(cellButton("cell-2").className.includes("clue"));
assert.match(cellButton("cell-2").getAttribute("aria-label"),
             /indice fixe : 6/);
assert.strictEqual(allButtons(byId["pool"]).length, 16);
assert.strictEqual(chipButton("chip-6").disabled, true);
assert.strictEqual(chipButton("chip-2").getAttribute("aria-pressed"),
                   "true");
assert.strictEqual(byId["next"].hidden, true);
assert.strictEqual(byId["undo"].disabled, true);

// Indice fixe : toucher ne déplace rien, message motivé.
cellButton("cell-2").click();
assert.match(byId["info"].textContent, /Indice fixe : le 6/);
assert.strictEqual(cellButton("cell-2").textContent, "6");
assert.strictEqual(byId["undo"].disabled, true);

// Placer le nombre suggéré : focus préservé, suggestion avance.
cellButton("cell-14").focus();
cellButton("cell-14").click();
assert.match(byId["info"].textContent, /2 placé/);
assert.match(byId["info"].textContent, /Nombre suggéré : 3/);
assert.strictEqual(cellButton("cell-14").textContent, "2");
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "cell-14");
assert.strictEqual(chipButton("chip-3").getAttribute("aria-pressed"),
                   "true");
assert.strictEqual(byId["undo"].disabled, false);

// Ctrl+Z annule et préserve le focus.
docListeners["keydown"].forEach((fn) =>
  fn({ ctrlKey: true, key: "z", preventDefault() {} }));
assert.match(byId["info"].textContent, /annulé/);
assert.strictEqual(cellButton("cell-14").textContent, "");
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "cell-14");

// Placement en conflit : signalé en direct (info, classe, aria).
cellButton("cell-0").click(); // 2 loin du 1
assert.match(byId["info"].textContent, /1 et 2 ne sont pas voisins/);
assert.ok(cellButton("cell-0").className.includes("conflict"));
assert.match(cellButton("cell-0").getAttribute("aria-label"),
             /en conflit avec 1/);
assert.match(byId["progress"].textContent, /1 conflit/);
// Retrait au toucher, le nombre redevient le choix courant.
cellButton("cell-0").click();
assert.match(byId["info"].textContent, /2 retiré/);
assert.strictEqual(cellButton("cell-0").textContent, "");
assert.strictEqual(chipButton("chip-2").getAttribute("aria-pressed"),
                   "true");

// Flèches du clavier dans la grille.
cellButton("cell-0").focus();
cellButton("cell-0").dispatch("keydown", { key: "ArrowRight" });
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "cell-1");
cellButton("cell-1").dispatch("keydown", { key: "ArrowDown" });
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "cell-5");
cellButton("cell-5").dispatch("keydown", { key: "ArrowUp" });
assert.strictEqual(documentShim.activeElement.dataset.focusId,
                   "cell-1");

// Validation incomplète : libre, aucun essai consommé.
byId["validate"].click();
assert.match(byId["info"].textContent, /Chemin incomplet/);
assert.match(byId["info"].textContent, /aucun essai consommé/);
assert.strictEqual(documentShim.activeElement, byId["info"]);

// Indices jusqu'à la solution, victoire, niveau suivant.
let guard = 0;
while (!/déjà placé/.test(byId["info"].textContent) && guard < 20) {
  byId["hint"].click();
  guard++;
}
assert.strictEqual(guard, 10); // 9 cases libres + message final
byId["validate"].click();
assert.match(byId["info"].textContent, /Chemin validé/);
assert.strictEqual(byId["next"].hidden, false);
assert.strictEqual(byId["validate"].disabled, true);
byId["next"].focus();
byId["next"].click();
assert.match(byId["info"].textContent, /Niveau 2/);
assert.strictEqual(byId["level"].value, "1");
assert.strictEqual(byId["board"].children.length, 20);
assert.match(byId["progress"].textContent, /9\/20 nombres placés/);
assert.strictEqual(byId["next"].hidden, true);
assert.strictEqual(documentShim.activeElement, byId["info"]);

// Niveau 6 : 6x7, 42 cases et nombres, recommencer remet à zéro.
byId["level"].value = "5";
byId["level"].dispatch("change");
assert.match(byId["info"].textContent, /Niveau 6/);
assert.strictEqual(byId["board"].children.length, 42);
assert.strictEqual(byId["board"].className, "board cols-7");
assert.strictEqual(allButtons(byId["pool"]).length, 42);
cellButton("cell-1").click(); // 2 suggéré, à sa place
assert.strictEqual(cellButton("cell-1").textContent, "2");
byId["reset"].click();
assert.match(byId["info"].textContent, /Niveau 6/);
assert.strictEqual(cellButton("cell-1").textContent, "");
assert.strictEqual(byId["undo"].disabled, true);

// Choix puis annulation du choix : case libre sans nombre choisi.
chipButton("chip-4").click();
assert.match(byId["info"].textContent, /4 choisi/);
chipButton("chip-4").click();
assert.match(byId["info"].textContent, /Choix annulé/);
cellButton("cell-5").click();
assert.match(byId["info"].textContent, /Choisis d'abord un nombre/);

console.log("chemin_des_nombres_dom OK");
