"use strict";
const assert = require("node:assert/strict");
const r = require("../studio/games/courrier-des-iles/rules.js");
let visitedStates = 0;
for (let mission = 0; mission < r.missions.length; mission++) {
  const first = r.start(mission);
  assert.throws(() => r.start(-1), RangeError);
  assert.strictEqual(r.move(first, "absent"), first);
  const queue = [first], seen = new Set();
  let wins = 0, losses = 0;
  for (let i = 0; i < queue.length; i++) {
    const state = queue[i];
    const key = JSON.stringify([state.island, state.day, state.cargo.map(c => c.status)]);
    if (seen.has(key)) continue;
    seen.add(key);
    assert.ok(state.day <= state.budget);
    assert.ok(state.cargo.filter(c => c.status === "aboard").length <= r.capacity);
    if (state.status === "won") {
      assert.ok(state.cargo.every(c => c.status === "delivered"));
      wins++;
    } else if (state.status === "lost") {
      losses++;
    } else {
      let validMoves = 0;
      for (const edge of r.neighbors(state.island)) {
        const before = JSON.stringify(state);
        const next = r.move(state, edge.id);
        assert.equal(JSON.stringify(state), before);
        if (next === state) {
          assert.ok(state.day + edge.cost > state.budget);
          continue;
        }
        validMoves++;
        assert.equal(next.day, state.day + edge.cost);
        assert.equal(next.island, edge.id);
        assert.equal(next.path.length, state.path.length + 1);
        for (const [j, item] of next.cargo.entries()) {
          if (item.status === "delivered" && state.cargo[j].status !== "delivered") {
            assert.equal(item.to, next.island);
            assert.ok(next.day <= item.deadline);
          }
        }
        queue.push(next);
      }
      assert.ok(validMoves > 0, "une partie active doit permettre un déplacement");
    }
    if (state.status !== "playing") {
      for (const edge of r.neighbors(state.island)) assert.strictEqual(r.move(state, edge.id), state);
    }
  }
  assert.ok(wins > 0, "mission insoluble " + mission);
  assert.ok(losses > 0, "aucune défaite possible " + mission);
  console.log("Mission", mission + 1, ":", seen.size, "états, ", wins, "victoires,", losses, "défaites");
  visitedStates += seen.size;
}
console.log("Total :", visitedStates, "états vérifiés");

// Exercise the real interface rendering in a minimal DOM simulator, not only
// the pure rules. Browser geometry and focus behavior are tested separately.
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const folder = path.join(__dirname, '../studio/games/courrier-des-iles');
let focused = null;
class Element {
  constructor() {
    this.children = []; this.dataset = {}; this.handlers = {}; this.attrs = {};
    this.textContent = ''; this.disabled = false; this.hidden = false;
    this.classList = { toggle() {} };
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren() { this.children = []; }
  setAttribute(name, val) { this.attrs[name] = String(val); }
  addEventListener(name, fn) { this.handlers[name] = fn; }
  querySelector() { return this.children.find(node => !node.disabled); }
  focus() { if (!this.disabled) focused = this; }
  click() { assert.ok(!this.disabled); this.focus(); this.handlers.click(); }
}
const ids = {};
const html = fs.readFileSync(path.join(folder, 'index.html'), 'utf8');
for (const [, id] of html.matchAll(/id="([^"]+)"/g)) ids[id] = new Element();
const routes = new Element(), slots = [new Element(), new Element()];
vm.runInNewContext(fs.readFileSync(path.join(folder, 'game.js'), 'utf8'), {
  window: { Courrier: r }, document: {
    getElementById: id => ids[id], createElement: () => new Element(),
    createElementNS: () => new Element(), querySelector: () => routes,
    querySelectorAll: () => slots,
  },
});
function summary(aboard, waiting, deadline) {
  assert.equal(ids['summary-aboard'].textContent, `${aboard}/${r.capacity}`);
  assert.equal(ids['summary-waiting'].textContent, waiting);
  assert.equal(ids['summary-deadline'].textContent, deadline);
  assert.equal(ids.cargo.children.length, 3);
}
function sail(label) {
  const button = ids.moves.children.find(x => x.textContent.startsWith(label + ' ·'));
  assert.ok(button, label); button.click();
}
summary(1,2,'À livrer : Courrier à Grand Phare (J8 au plus tard)');
sail('Dune');
summary(2,1,'À livrer : Courrier à Grand Phare (J8 au plus tard)');
assert.equal(focused, ids.moves.children.find(x=>!x.disabled));
sail('Grand Phare');
summary(1,1,'À livrer : Vivres à Corail (J11 au plus tard)');
for (const label of ['Corail','Brume','Jade','Port Azur']) sail(label);
summary(0,0,'Tous les colis livrés.');
assert.equal(ids.feedback.dataset.status,'won'); assert.equal(focused,ids.feedback);
ids.replay.click();
summary(1,2,'À livrer : Courrier à Grand Phare (J8 au plus tard)');
for (const label of ['Jade','Port Azur','Jade']) sail(label);
assert.equal(ids.feedback.dataset.lossReason,'deadline');
summary(1,1,'À livrer : Courrier à Grand Phare (J8 au plus tard)');
ids.replay.click();
for (const label of ['Dune','Grand Phare','Corail','Brume','Grand Phare','Corail']) sail(label);
assert.equal(ids.feedback.dataset.lossReason,'budget');
summary(0,1,'À récupérer : Carte à Jade (livraison J15 au plus tard)');
ids.replay.click();
summary(1,2,'À livrer : Courrier à Grand Phare (J8 au plus tard)');
assert.equal(focused,ids.moves.children[0]);
ids.mission.value='2'; ids.mission.handlers.change();
summary(1,2,'À livrer : Clé à Jade (J10 au plus tard)'); // deadline tie preserves carnet order
console.log('Résumé des colis : départ, chargement, livraison, victoire, deux défaites, reprise et égalité vérifiés en DOM simulé.');
