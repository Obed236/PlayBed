"use strict";
// Test DOM Golf des cartes (sans dépendance) : rules.js + game.js
// chargés dans un contexte vm sur un DOM minimal fidèle aux id
// réels de index.html. On vérifie les comportements observables :
// dévoilement initial, pioche, échange, tour du robot, duel.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const DIR = path.join(__dirname, "..", "studio", "games",
                      "golf-des-cartes");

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
const documentShim = {
  activeElement: null,
  createElement: (tag) => new El(tag, documentShim),
  getElementById: (id) => byId[id] || null,
  querySelector: (selector) => byId["__controls"]
};
function register(id, tag) {
  const el = new El(tag || "div", documentShim);
  el.id = id; byId[id] = el; return el;
}
["mode", "total-0", "total-1", "info", "player-0", "player-1",
 "name-0", "name-1", "grid-0", "grid-1", "score-0", "score-1",
 "deck", "deck-count", "drawn", "discard", "discard-card",
 "new-round", "reset-totals"].forEach((id) => register(id));
byId["mode"].value = "solo";
const controls = register("__controls");
controls._classes.add("controls");

const timers = [];
const sandbox = {
  console, document: documentShim,
  setTimeout: (fn) => { timers.push(fn); return timers.length; },
  clearTimeout: () => {}
};
sandbox.window = sandbox;
vm.createContext(sandbox);
for (const file of ["rules.js", "game.js"])
  vm.runInContext(fs.readFileSync(path.join(DIR, file), "utf8"),
                  sandbox, { filename: file });
const flushTimers = () => { while (timers.length) timers.shift()(); };

// Départ solo : 6 cartes chacun, info de dévoilement, pioche fermée.
assert.strictEqual(byId["grid-0"].children.length, 6);
assert.strictEqual(byId["grid-1"].children.length, 6);
assert.match(byId["info"].textContent, /dévoile 2 cartes/);
assert.strictEqual(byId["deck"].disabled, true);
assert.ok(byId["grid-0"].children[0].getAttribute("aria-label")
  .includes("Carte cachée"));

// Le joueur dévoile 2 cartes, le robot fait de même (minuteur).
byId["grid-0"].children[0].click();
byId["grid-0"].children[4].click();
flushTimers();
assert.match(byId["info"].textContent, /pioche ou prends la défausse/);
assert.strictEqual(byId["deck"].disabled, false);
const robotRevealed = byId["grid-1"].children
  .filter((c) => !c._classes.has("face-down")).length;
assert.strictEqual(robotRevealed, 2, "robot : 2 cartes dévoilées");

// Pioche puis échange avec la première carte : la main se vide,
// le robot joue son tour via le minuteur.
byId["deck"].click();
assert.match(byId["info"].textContent, /échange la carte piochée/);
assert.ok(byId["drawn"].innerHTML.includes("Carte en main"));
byId["grid-0"].children[0].click();
flushTimers();
assert.match(byId["info"].textContent, /pioche ou prends la défausse/);
assert.strictEqual(byId["deck-count"].textContent.length > 0, true);

// Bascule duel local : totaux remis à zéro, joueur 1 dévoile.
byId["mode"].value = "duel";
byId["mode"].dispatch("change");
assert.match(byId["info"].textContent, /Joueur 1 : dévoile 2 cartes/);
assert.match(byId["total-0"].textContent, /Joueur 1 : 0/);
byId["grid-0"].children[0].click();
byId["grid-0"].children[1].click();
assert.match(byId["info"].textContent, /Joueur 2 : dévoile 2 cartes/);
byId["grid-1"].children[0].click();
byId["grid-1"].children[1].click();
assert.match(byId["info"].textContent,
  /Joueur 1 : pioche ou prends la défausse/);
// Flèches : les cases désactivées sont évitées (phase pioche,
// grille inactive : aucun déplacement de focus).
byId["deck"].focus();
byId["grid-0"].children[0].dispatch("keydown", { key: "ArrowRight" });
assert.strictEqual(documentShim.activeElement, byId["deck"],
  "flèche sans case active : focus inchangé");


// --- Corrections HOLD Dot : focus, mode interdit, alternance ---
const modeButton = controls.children.find((c) => c.id === "action-mode");
assert.ok(modeButton, "bouton Action présent");
// Focus dirigé : pioche au clavier, focus sur la première carte.
byId["deck"].focus();
byId["deck"].click();
assert.strictEqual(documentShim.activeElement,
  byId["grid-0"].children[0], "focus sur la grille après pioche");
assert.strictEqual(modeButton.disabled, false,
  "mode défausser et dévoiler autorisé après pioche");
modeButton.click();
assert.match(modeButton.textContent, /défausser et dévoiler/);
assert.ok(documentShim.activeElement.getAttribute("aria-label")
  .includes("Carte cachée"), "focus sur une carte cachée en mode dévoiler");
modeButton.click();
assert.match(modeButton.textContent, /Action : échanger/);
byId["grid-0"].children[0].focus();
byId["grid-0"].children[0].click();
assert.strictEqual(documentShim.activeElement, byId["deck"],
  "focus sur la pioche du joueur suivant");
// Joueur 2 prend la défausse : mode interdit et désactivé.
byId["discard"].focus();
byId["discard"].click();
assert.strictEqual(modeButton.disabled, true,
  "mode défausser et dévoiler interdit après prise à la défausse");
assert.match(modeButton.textContent, /carte prise à la défausse/);
assert.strictEqual(documentShim.activeElement,
  byId["grid-1"].children[0], "focus sur la grille pour échanger");
modeButton.click();
assert.match(modeButton.textContent, /Action : échanger/,
  "aucun échange silencieux, mode inchangé");
byId["grid-1"].children[0].click();
assert.match(byId["info"].textContent,
  /Joueur 1 : pioche ou prends la défausse/);
// Nouvelle manche : premier joueur alterné.
byId["new-round"].click();
assert.match(byId["info"].textContent,
  /Manche 2\. Joueur 2 : dévoile 2 cartes/,
  "premier joueur alterné à la manche 2");

console.log("golf_des_cartes_dom OK");

// HOLD 17h51 : focus préservé (Mode pendant callback robot),
// flèches sautant les cases désactivées.
{
  byId["mode"].value = "solo";
  byId["mode"].dispatch("change");
  // Rendu initial : aucun vol de focus.
  byId["mode"].focus();
  byId["reset-totals"].click();
  assert.strictEqual(documentShim.activeElement, byId["mode"],
    "reset ne vole pas le focus");
  // Une seule case dévoilée au milieu : saute réellement la case 1 désactivée.
  byId["grid-0"].children[1].click();
  assert.strictEqual(byId["grid-0"].children[1].disabled, true);
  byId["grid-0"].children[2].dispatch("keydown", { key: "ArrowLeft" });
  assert.strictEqual(documentShim.activeElement,
    byId["grid-0"].children[0], "flèche saute la case désactivée");
  byId["grid-0"].children[4].click();
  byId["mode"].focus();
  flushTimers(); // callback robot
  assert.strictEqual(documentShim.activeElement, byId["mode"],
    "callback robot ne vole pas le focus à Mode");
}
console.log("golf_des_cartes_dom HOLD 17h51 OK");
