/* Tests de règles du moteur PlayBed SDK (sans navigateur).
 * Exécution : node tests/sdk_engine_logic.cjs
 */
'use strict';

var PB = require('../sdk/engine.js');

var failures = 0;
function check(label, cond) {
  if (cond) { console.log('ok - ' + label); } else { failures += 1; console.error('ECHEC - ' + label); }
}

var a = PB.createRng(42), b = PB.createRng(42), c = PB.createRng(43);
var seqA = [a(), a(), a()], seqB = [b(), b(), b()];
check('rng deterministe', JSON.stringify(seqA) === JSON.stringify(seqB));
check('rng graine differente', c() !== seqA[0]);
check('rng dans [0,1)', seqA.every(function (v) { return v >= 0 && v < 1; }));
check('rngInt borne', (function () {
  var r = PB.createRng(7);
  for (var i = 0; i < 500; i++) {
    var v = PB.rngInt(r, 6);
    if (!(v >= 0 && v < 6 && v === Math.floor(v))) { return false; }
  }
  return true;
})());
check('rngPick non vide', PB.rngPick(PB.createRng(5), ['x', 'y']) !== undefined);

var updates = 0, renders = 0;
var loop = PB.createLoop({
  update: function () { updates += 1; },
  render: function () { renders += 1; }
}, { step: 0.1, maxSteps: 5 });
var steps = loop.tick(1.0);
check('boucle rattrapage plafonne', steps === 5 && updates === 5 && renders === 1);
loop.reset();
check('boucle reset puis petit dt', loop.tick(0.05) === 0 && loop.tick(0.06) === 1);
check('boucle dt invalide => pas par defaut', (function () {
  var n = 0;
  var l = PB.createLoop({ update: function () { n += 1; }, render: function () {} }, { step: 0.1, maxSteps: 5 });
  l.tick(NaN);
  return n === 1;
})());

var input = PB.createInput({ left: ['ArrowLeft', 'KeyA'], right: ['ArrowRight'] }, { pointer: ['pointer'] });
check('input action inconnue', input.handleKey('KeyZ', true) === null);
check('input appui', input.handleKey('ArrowLeft', true) === 'left' && input.wasPressed('left') && input.isDown('left'));
input.endFrame();
check('input endFrame', !input.wasPressed('left') && input.isDown('left'));
input.releaseAll();
check('input releaseAll', !input.isDown('left'));
check('input pointer', input.handlePointer('pointer', true) === 'pointer' && input.isDown('pointer'));
check('input pointer inconnu', input.handlePointer('yaw', true) === null);
input.releaseAll();

var storage = PB.createStorage();
check('storage repli memoire', storage.persistent === false);
check('storage aller-retour', storage.set('pb-test', { score: 3 }) && storage.get('pb-test', null).score === 3);
check('storage defaut', storage.get('pb-absent', 'defaut') === 'defaut');
storage.remove('pb-test');
check('storage suppression', storage.get('pb-test', 'absent') === 'absent');

var a11y = PB.createA11y();
check('a11y annonce sans dom', a11y.announce('test') === false);
check('a11y reduced motion booleen', typeof a11y.prefersReducedMotion() === 'boolean');

check('version exposee', PB.VERSION === '0.1.0');
check('exports attendus', ['createRng', 'rngInt', 'rngPick', 'createLoop', 'createInput', 'createStorage', 'createA11y']
  .every(function (name) { return typeof PB[name] === 'function'; }));

if (failures > 0) { console.error(failures + ' echec(s)'); process.exit(1); }
console.log('Tous les tests du moteur PlayBed SDK passent.');
