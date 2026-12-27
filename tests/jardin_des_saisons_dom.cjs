"use strict";
// Vrais tests DOM Jardin des saisons (sans dépendance) : on charge
// rules.js puis game.js dans un contexte vm, sur un DOM minimal
// mais fidèle (éléments créés depuis les id réels de index.html,
// événements click/keydown/change, focus, disabled/hidden,
// classList, dataset, querySelector). On assert les comportements
// observables — annonces, focus, contrôles autorisés, labels —
// pas des chaînes du code source.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const DIR = path.join(__dirname, "..", "studio", "games",
                      "jardin-des-saisons");

class ClassList {
  constructor(el) { this.el = el; }
  contains(name) { return this.el._classes.has(name); }
}
class El {
  constructor(tag, doc) {
    this.tagName = tag.toUpperCase();
    this.ownerDocument = doc;
    this.children = [];
    this.parentNode = null;
    this._classes = new Set();
    this.classList = new ClassList(this);
    this.dataset = {};
    this.style = { setProperty() {} };
    this._listeners = {};
    this._attrs = {};
    this._text = "";
    this.id = "";
    this.disabled = false;
    this.hidden = false;
    this.value = "";
    this.type = "";
  }
  get className() { return [...this._classes].join(" "); }
  set className(v) {
    this._classes = new Set(String(v).split(/\s+/).filter(Boolean));
  }
  get textContent() {
    return this._text + this.children.map(c => c.textContent).join("");
  }
  set textContent(v) { this._text = String(v); this.children = []; }
  set innerHTML(v) {
    assert.strictEqual(v, "", "shim DOM : innerHTML seulement pour vider");
    this.children = []; this._text = "";
  }
  get innerHTML() { return ""; }
  appendChild(child) {
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  append(...nodes) { nodes.forEach(n => this.appendChild(n)); }
  setAttribute(name, value) { this._attrs[name] = String(value); }
  getAttribute(name) { return this._attrs[name]; }
  addEventListener(type, fn) {
    (this._listeners[type] ||= []).push(fn);
  }
  dispatch(type, event = {}) {
    event.type = type;
    event.target = this;
    event.preventDefault ||= () => { event.defaultPrevented = true; };
    for (const fn of this._listeners[type] || []) fn(event);
    return event;
  }
  click() {
    if (this.disabled) return; // comme un navigateur
    this.focus();
    this.dispatch("click");
  }
  focus() {
    if (this.disabled) return; // un contrôle inactif ne prend pas le focus
    this.ownerDocument.activeElement = this;
  }
  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || null;
  }
  querySelectorAll(selector) {
    // Sélecteurs utilisés par game.js : ".classe" et
    // '.classe[data-x="v"][data-y="v"]'.
    const m = selector.match(/^\.([\w-]+)((?:\[data-[\w-]+="[^"]*"\])*)$/);
    assert.ok(m, "sélecteur supporté par le shim : " + selector);
    const wantedClass = m[1];
    const wantedData = [...m[2].matchAll(/\[data-([\w-]+)="([^"]*)"\]/g)]
      .map(([, k, v]) => [k, v]);
    const out = [];
    const walk = el => {
      for (const child of el.children) {
        if (child._classes.has(wantedClass) &&
            wantedData.every(([k, v]) => String(child.dataset[k]) === v))
          out.push(child);
        walk(child);
      }
    };
    walk(this);
    return out;
  }
}

function buildPage() {
  const html = fs.readFileSync(path.join(DIR, "index.html"), "utf8");
  const doc = {
    activeElement: null,
    _listeners: {},
    _byId: {},
    createElement(tag) { return new El(tag, doc); },
    getElementById(id) { return doc._byId[id] || null; },
    addEventListener(type, fn) {
      (doc._listeners[type] ||= []).push(fn);
    },
    dispatchKey(event) {
      event.preventDefault ||= () => { event.defaultPrevented = true; };
      for (const fn of doc._listeners.keydown || []) fn(event);
      return event;
    }
  };
  doc.body = new El("body", doc);
  doc.activeElement = doc.body;
  // Éléments réels de index.html (tag, id, classe, hidden/disabled,
  // texte des boutons), à plat sous body : game.js ne dépend que
  // des id et de ses propres conteneurs.
  const tagRe = /<(button|select|div|p|strong|small|span)\b([^>]*)>([^<]*)/g;
  for (const [, tag, attrs, text] of html.matchAll(tagRe)) {
    const id = (attrs.match(/\bid="([^"]+)"/) || [])[1];
    if (!id) continue;
    const el = new El(tag, doc);
    el.id = id;
    const cls = (attrs.match(/\bclass="([^"]+)"/) || [])[1];
    if (cls) el.className = cls;
    if (/\bhidden\b/.test(attrs)) el.hidden = true;
    if (/\bdisabled\b/.test(attrs)) el.disabled = true;
    if (text.trim()) el._text = text.trim();
    doc._byId[id] = el;
    doc.body.appendChild(el);
  }
  const window = {};
  const sandbox = { window, document: doc, console };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(path.join(DIR, "rules.js"), "utf8"),
                  sandbox, { filename: "rules.js" });
  window.JardinSaisons = sandbox.JardinSaisons;
  assert.ok(window.JardinSaisons, "rules.js expose JardinSaisons");
  vm.runInContext(fs.readFileSync(path.join(DIR, "game.js"), "utf8"),
                  sandbox, { filename: "game.js" });
  return doc;
}

const doc = buildPage();
const $ = id => doc.getElementById(id);
const info = () => $("info").textContent;
const cell = (bed, week) => $("calendar").querySelector(
  `.cell[data-bed="${bed}"][data-week="${week}"]`);
const seeds = () => $("species").querySelectorAll(".seed");
const cells = () => $("calendar").querySelectorAll(".cell");
const key = (k, opts = {}) => doc.dispatchKey({ key: k, ...opts });

// --- État initial : slot Suivant réservé, labels courts -----------
assert.strictEqual($("next").hidden, false,
  "slot Suivant réservé dès le départ (jamais masqué)");
assert.strictEqual($("next").disabled, true,
  "Suivant inactif avant victoire");
assert.strictEqual($("next").textContent, "Suivant", "label court");
assert.strictEqual($("check").textContent, "Valider", "label court");
assert.strictEqual($("left").textContent, "3", "3 validations au départ");
assert.strictEqual($("recovery").textContent, "récup. dispo");
assert.strictEqual($("undo").disabled, true,
  "Annuler inactif sans historique");
assert.strictEqual($("result").dataset.state, "playing");
for (const b of [$("check"), $("hint"), $("undo"), $("reset"), $("next")])
  assert.ok(b.textContent.length <= 12,
    "label de contrôle court : " + b.textContent);
for (const h of $("calendar").querySelectorAll(".week-head"))
  assert.ok(h.textContent.length <= 4,
    "en-tête court : " + h.textContent);
for (const l of $("calendar").querySelectorAll(".week-label"))
  for (const line of l.children)
    assert.ok(line.textContent.length <= 8,
      "ligne label semaine courte : " + line.textContent);
for (const sd of seeds()) {
  assert.ok(sd.children[1].textContent.length <= 32,
    "détail graine court : " + sd.children[1].textContent);
  assert.strictEqual(sd.disabled, false, "graines actives en partie");
}

// --- Première défaite : récupération unique proposée --------------
cell(0, 0).click(); // perce-neige par défaut, semaine 1
assert.ok(cell(0, 0).textContent.length <= 4,
  "texte cellule court : " + cell(0, 0).textContent);
assert.match(info(), /Plantation enregistrée/);
assert.strictEqual($("undo").disabled, false);
$("check").click();
assert.match(info(), /Pas encore/);
assert.strictEqual($("left").textContent, "2");
$("check").click();
$("check").click(); // 3e échec
assert.strictEqual($("result").dataset.state, "lost");
assert.match(info(), /Une seule récupération par niveau/);
assert.strictEqual($("left").textContent, "0",
  "compteur borné à 0, jamais négatif");
assert.strictEqual($("check").disabled, true, "Valider inactif");
assert.strictEqual($("hint").disabled, true, "Indice inactif");
assert.strictEqual($("undo").disabled, false,
  "Annuler autorisé pour la récupération");
assert.strictEqual($("next").hidden, false, "slot Suivant toujours là");
assert.strictEqual($("next").disabled, true);
assert.ok(cells().every(c => c.disabled), "cases inactives hors partie");
assert.ok(seeds().every(sd => sd.disabled), "graines inactives");
assert.strictEqual(doc.activeElement, $("undo"),
  "focus déplacé vers le contrôle autorisé (Annuler)");

// Clavier « 2 » à la défaite : annonce non écrasée, rien ne change.
const lostAnnouncement = info();
const chosenBefore = seeds().find(sd => sd._classes.has("chosen"))
  .dataset.species;
key("2");
assert.strictEqual(info(), lostAnnouncement,
  "touche 2 hors partie : annonce préservée");
assert.strictEqual(
  seeds().find(sd => sd._classes.has("chosen")).dataset.species,
  chosenBefore, "touche 2 hors partie : graine inchangée");

// Ctrl+Z : récupération unique, une validation restante.
key("z", { ctrlKey: true });
assert.strictEqual($("result").dataset.state, "playing");
assert.match(info(), /Récupération unique utilisée/);
assert.strictEqual($("left").textContent, "1",
  "une seule validation restante après récupération");
assert.strictEqual($("recovery").textContent, "récup. utilisée");
assert.strictEqual(cell(0, 0).textContent, "·",
  "dernier coup annulé par la récupération");
assert.strictEqual($("undo").disabled, true,
  "plus d'historique : Annuler inactif");
assert.strictEqual(doc.activeElement, $("check"),
  "focus replacé sur un contrôle autorisé après récupération");
assert.ok(cells().every(c => !c.disabled), "cases réactives");

// Undo ordinaire ensuite : ne rend pas la récupération.
cell(0, 0).click(); // même plantation
$("undo").click();  // undo ordinaire en partie
assert.match(info(), /Dernier coup annulé/);
assert.strictEqual($("recovery").textContent, "récup. utilisée",
  "undo ordinaire : récupération toujours consommée");
cell(0, 0).click(); // même plantation encore
$("check").click(); // échec : défaite définitive
assert.strictEqual($("result").dataset.state, "lost");
assert.match(info(), /défaite définitive/);
assert.strictEqual($("undo").disabled, true,
  "Annuler inactif après défaite définitive");
assert.strictEqual($("check").disabled, true);
assert.strictEqual($("hint").disabled, true);
assert.strictEqual($("next").hidden, false, "slot Suivant réservé");
assert.strictEqual(doc.activeElement, $("reset"),
  "focus visible sur Recommencer, contrôle autorisé");

// Terminal : 2 et Ctrl+Z répétés n'écrasent rien, état identique.
const definitiveAnnouncement = info();
const definitiveCell = cell(0, 0).textContent;
for (let i = 0; i < 5; i++) {
  key("2");
  key("z", { ctrlKey: true });
  assert.strictEqual(info(), definitiveAnnouncement,
    "terminal : annonce jamais écrasée");
  assert.strictEqual(cell(0, 0).textContent, definitiveCell,
    "terminal : plantation intacte");
  assert.strictEqual($("result").dataset.state, "lost");
  assert.strictEqual($("left").textContent, "0");
}
$("undo").click(); // inactif : aucun effet
assert.strictEqual(info(), definitiveAnnouncement);

// Recommencer rend la récupération et les 3 validations.
$("reset").click();
assert.strictEqual($("result").dataset.state, "playing");
assert.strictEqual($("left").textContent, "3");
assert.strictEqual($("recovery").textContent, "récup. dispo",
  "Recommencer rend la récupération");
assert.strictEqual(cell(0, 0).textContent, "·", "parterres vides");

// --- Victoire via les indices : terminal, focus Suivant -----------
for (let guard = 0; guard < 30; guard++) {
  $("hint").click();
  const hinted = cells().find(c => c._classes.has("hinted"));
  if (!hinted) break;
  hinted.click();
}
$("check").click();
assert.strictEqual($("result").dataset.state, "won", "victoire par indices");
assert.match(info(), /Bravo/);
assert.strictEqual($("next").hidden, false, "slot Suivant toujours réservé");
assert.strictEqual($("next").disabled, false,
  "Suivant actif après victoire");
assert.strictEqual($("undo").disabled, true, "Annuler inactif à la victoire");
assert.strictEqual($("check").disabled, true);
assert.strictEqual($("hint").disabled, true);
assert.ok(cells().every(c => c.disabled), "cases inactives à la victoire");
assert.strictEqual(doc.activeElement, $("next"),
  "focus visible sur Suivant, contrôle autorisé");
const wonAnnouncement = info();
for (let i = 0; i < 3; i++) {
  key("2");
  key("z", { ctrlKey: true });
  assert.strictEqual(info(), wonAnnouncement,
    "victoire : annonce jamais écrasée par 2/Ctrl+Z");
  assert.strictEqual($("result").dataset.state, "won");
}

// Suivant : niveau 2, slot de nouveau réservé et inactif.
$("next").click();
assert.strictEqual($("result").dataset.state, "playing");
assert.match(info(), /Niveau suivant/);
assert.strictEqual($("next").hidden, false);
assert.strictEqual($("next").disabled, true);
assert.strictEqual($("left").textContent, "3");
assert.strictEqual($("recovery").textContent, "récup. dispo");

// Niveau 6 (4 parterres, 12 semaines) : labels toujours courts.
const select = $("level");
select.value = "5";
select.dispatch("change");
assert.strictEqual(cells().length, 48, "niveau 6 : 4x12 cases");
for (const c of cells())
  assert.ok(c.textContent.length <= 4,
    "cellule niveau 6 courte : " + c.textContent);
for (const l of $("calendar").querySelectorAll(".week-label"))
  for (const line of l.children)
    assert.ok(line.textContent.length <= 8,
      "ligne label semaine niveau 6 courte : " + line.textContent);
for (const h of $("calendar").querySelectorAll(".week-head"))
  assert.ok(h.textContent.length <= 4,
    "en-tête niveau 6 court : " + h.textContent);
// Planter au niveau 6 : texte de cellule occupée court aussi.
cell(3, 0).click();
assert.ok(cell(3, 0).textContent.length <= 4,
  "cellule occupée niveau 6 courte : " + cell(3, 0).textContent);
assert.notStrictEqual(cell(3, 0).textContent, "·",
  "plantation niveau 6 enregistrée");

console.log("jardin_des_saisons_dom: OK (récupération unique, " +
            "terminal clavier/focus, slot Suivant réservé, " +
            "labels courts, victoire par indices)");
