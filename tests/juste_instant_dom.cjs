const assert = require("node:assert/strict"), fs = require("node:fs"), vm = require("node:vm");
const R = require("../studio/games/juste-instant/rules.js");
class El {
  constructor(tagName = "DIV") {
    this.tagName = tagName; this.dataset = {}; this.handlers = {}; this.attrs = {};
    this.children = []; this.hidden = false; this.disabled = false; this.textContent = "";
    this.value = ""; this.className = ""; this.type = ""; this.style = {};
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
  if (!by.has(id)) by.set(id, new El(id === "level" || id === "speed" ? "SELECT" : "BUTTON"));
  return by.get(id);
};
get("speed").value = "2600";
const doc = { getElementById: get, createElement: (t) => new El(t.toUpperCase()), addEventListener: (k, f) => { doc[k] = f; } };
let now = 0, rafCallback = null;
const performance = { now: () => now };
const requestAnimationFrame = (fn) => { rafCallback = fn; return 1; };
const cancelAnimationFrame = () => { rafCallback = null; };
vm.runInNewContext(
  fs.readFileSync(require.resolve("../studio/games/juste-instant/game.js"), "utf8"),
  { document: doc, JusteInstantRules: R, performance, requestAnimationFrame, cancelAnimationFrame }
);
// Avance l'horloge simulée jusqu'à la position voulue pendant l'aller (0 → 100).
function advanceTo(position, expected = position) {
  const period = 2600;
  const elapsed = position / 200 * period;
  now += elapsed;
  const cb = rafCallback; rafCallback = null;
  cb(now);
  assert.ok(Math.abs(Number(get("track").dataset.position) - expected) <= 1, "position du curseur");
}
let checks = 0;
for (const [i, level] of R.levels.entries()) {
  assert.equal(get("level").value, String(i));
  assert.equal(get("progress").textContent, `0 / ${level.need}`);
  const z0 = R.zone(level, 0);
  assert.equal(get("zone").style.left, `${z0.from}%`);
  assert.equal(get("zone").style.width, `${z0.to - z0.from}%`);
  // Manche 1 : arrêt au centre, avec pause/reprise en chemin.
  now = 0;
  get("start").click();
  assert.equal(get("start").textContent, "Arrêter !");
  advanceTo(z0.center / 2);
  get("pause").click();
  assert.equal(get("pause").textContent, "Reprendre");
  assert.equal(get("start").disabled, true);
  now += 5000; // le temps de pause ne déplace pas le curseur
  get("pause").click();
  assert.equal(doc.activeElement, get("start"));
  advanceTo(z0.center / 2, z0.center); // seconde moitié du trajet après la pause
  get("start").click(); // arrêt au centre
  assert.match(get("info").textContent, /parfait/);
  assert.equal(get("progress").textContent, `1 / ${level.need}`);
  // Manche 2 : arrêt trop tôt.
  now = 0;
  get("start").click();
  advanceTo(Math.max(0, R.zone(level, 1).from - 5));
  get("start").click();
  assert.equal(get("info").dataset.outcome, "invalid");
  assert.match(get("info").textContent, /Trop tôt/);
  // Manches 3 et 4 : deux arrêts justes pour valider.
  for (const attempt of [2, 3]) {
    now = 0;
    get("start").click();
    advanceTo(R.centerAt(level, attempt));
    get("start").click();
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
// Régression HOLD Neo : changement de vitesse en manche active sans saut de
// position (repro exact : 2600 → 1800 ms à position 50), pause + changement
// de vitesse, et verdict correct au retour oscillant.
function tickAt(t) { now = t; const cb = rafCallback; rafCallback = null; cb(now); }
get("speed").value = "2600"; get("speed").handlers.change();
get("reset").click();
now = 0;
get("start").click();
tickAt(650); // quart de période 2600 : position 50, aller
assert.equal(get("track").dataset.position, "50");
get("speed").value = "1800"; get("speed").handlers.change();
tickAt(650); // même horodatage après changement : aucun saut
assert.equal(get("track").dataset.position, "50", "pas de saut au changement de vitesse");
tickAt(650 + 225); // 225/1800 de cycle : phase 0,375, position 75
assert.equal(get("track").dataset.position, "75");
get("pause").click();
get("speed").value = "3600"; get("speed").handlers.change(); // en pause aussi
now += 5000;
get("pause").click(); // reprise
tickAt(now);
assert.equal(get("track").dataset.position, "75", "pause + vitesse : position conservée");
const resumeAt = now;
tickAt(resumeAt + 900); // phase 0,625 : retour, position 75
assert.equal(get("track").dataset.position, "75");
tickAt(resumeAt + 900 + 720); // phase 0,825 : retour, position 35, à gauche de la zone 37–63
assert.equal(get("track").dataset.position, "35");
get("start").click(); // arrêt au retour, zone déjà dépassée
assert.equal(get("info").dataset.outcome, "invalid");
assert.match(get("info").textContent, /Trop tard/, "verdict retour correct");
// Régression HOLD Neo 8189857048 : pause entre frames. Lancement 2600 ms,
// dernière frame RAF à t=600 (position 46), pause à t=650 sans nouvelle
// frame : l'affichage doit figer la position réelle 50, et un changement de
// durée pendant la pause ne doit pas déplacer le curseur.
get("speed").value = "2600"; get("speed").handlers.change();
get("reset").click();
now = 0;
get("start").click();
tickAt(600);
assert.equal(get("track").dataset.position, "46");
now = 650; // aucune frame RAF entre 600 et la pause
get("pause").click();
assert.equal(get("track").dataset.position, "50", "pause entre frames : position réelle figée");
get("speed").value = "1800"; get("speed").handlers.change();
assert.equal(get("track").dataset.position, "50", "changement de durée en pause : curseur immobile");
now += 5000;
get("pause").click(); // reprise
tickAt(now);
assert.equal(get("track").dataset.position, "50", "reprise sans saut après pause entre frames");
tickAt(now + 225); // 225/1800 de cycle : phase 0,375, position 75
assert.equal(get("track").dataset.position, "75");
console.log(`DOM simulé Le juste instant : ${checks} niveaux gagnés, pause/reprise, arrêt parfait et trop tôt vérifiés, vitesse sans saut, verdict retour et pause entre frames vérifiés`);
