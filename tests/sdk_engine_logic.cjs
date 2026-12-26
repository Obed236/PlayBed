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

var assert = require('node:assert/strict');
check('rng seed zero distinct and deterministic', PB.createRng(0)() === PB.createRng(0)() && PB.createRng(0)() !== PB.createRng(0x9e3779b9)());
check('rng invalid bounds and invalid samples', [NaN, Infinity, -1, 0, 1.5].every(n => PB.rngInt(()=>0.5,n)===0) && PB.rngInt(()=>1,6)===0 && PB.rngPick(()=>0.5,[])===undefined);
check('loop finite cap and invalid step', (function(){
  var n=0, alpha=-1;var l=PB.createLoop({update(){n++;},render(a){alpha=a;}},{step:0.001,maxSteps:Infinity});
  assert.equal(l.tick(1),5);assert.ok(alpha>=0&&alpha<=1);assert.equal(n,5);
  assert.equal(PB.createLoop({},{step:Infinity,maxSteps:1e9}).tick(1),60);
  assert.equal(PB.createLoop({},{step:0.00000000001,maxSteps:5}).tick(1),5);return true;
})());
check('loop decimal step and no runaway reentry',(function(){var l,n=0;l=PB.createLoop({update(){n++;assert.equal(l.tick(1),0);}},{step:0.1,maxSteps:10});assert.equal(l.tick(0.3),3);assert.equal(n,3);return true;})());
check('loop exactly one RAF and stop/restart inside callback',(function(){
  var queue=new Map(),seq=0,n=0;
  global.requestAnimationFrame=cb=>{queue.set(++seq,cb);return seq;};global.cancelAnimationFrame=id=>queue.delete(id);
  function frame(t){assert.equal(queue.size,1);var [id,cb]=queue.entries().next().value;queue.delete(id);cb(t);}
  var l=PB.createLoop({update(){n++;if(n===1){l.stop();l.start();}else l.stop();}},{step:0.1});
  l.start();l.start();frame(0);frame(110);assert.equal(n,1);assert.equal(queue.size,1);frame(120);frame(230);assert.equal(n,2);assert.equal(queue.size,0);assert.equal(l.isRunning(),false);
  delete global.requestAnimationFrame;delete global.cancelAnimationFrame;assert.equal(l.start(),false);return true;
})());
check('input two keys one action and multiple pointers', (function(){
  var i=PB.createInput({left:['ArrowLeft','KeyA']},{pointer:['pointer','left']});
  i.handleKey('ArrowLeft',true);i.handleKey('KeyA',true);i.endFrame();i.handleKey('ArrowLeft',false);assert.equal(i.isDown('left'),true);assert.equal(i.wasPressed('left'),false);
  i.handlePointer('left',true,1);i.handleKey('KeyA',false);assert.equal(i.isDown('left'),true);i.handlePointer('left',false,1);assert.equal(i.isDown('left'),false);
  i.handlePointer('pointer',true,1);i.handlePointer('pointer',true,2);i.handlePointer('pointer',false,1);assert.ok(i.isDown('pointer'));i.releaseAll();assert.equal(i.isDown('pointer'),false);
  assert.equal(i.handleKey('toString',true),null);assert.equal(i.wasPressed('__proto__'),false);return true;
})());
check('storage namespace, no probe writes, memory fallback and invalid values',(function(){
  var store=new Map([['__pb_probe__','keep'],['site-account','keep']]);var fail=false;
  var backend={getItem:k=>store.has(k)?store.get(k):null,setItem(k,v){if(fail)throw Error('quota');store.set(k,v);},removeItem:k=>store.delete(k)};
  var one=PB.createStorage('one',backend),two=PB.createStorage('two',backend),anonymous=PB.createStorage(backend);
  assert.ok(one.persistent);assert.equal(anonymous.persistent,false);assert.equal(store.size,2);
  one.set('record',10);two.set('record',20);assert.equal(one.get('record'),10);assert.equal(two.get('record'),20);assert.equal(store.get('__pb_probe__'),'keep');assert.equal(store.get('site-account'),'keep');
  assert.equal(one.set('record',undefined),false);assert.equal(one.set('record','x'.repeat(65537)),false);assert.equal(one.set('foo:bar',1),false);
  fail=true;assert.ok(one.set('record',30));assert.equal(one.persistent,false);assert.equal(one.get('record'),30);assert.equal(two.get('record'),20);return true;
})());

check('version exposee', PB.VERSION === '0.1.0');
check('exports attendus', ['createRng', 'rngInt', 'rngPick', 'createLoop', 'createInput', 'createStorage', 'createA11y']
  .every(function (name) { return typeof PB[name] === 'function'; }));

if (failures > 0) { console.error(failures + ' echec(s)'); process.exit(1); }
console.log('Tous les tests du moteur PlayBed SDK passent.');
