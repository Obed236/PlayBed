// Run with node scripts/check_col_ligne.cjs from the repository root.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');

function load(slug) {
  const dir = 'studio/games/'+slug+'/';
  const html = fs.readFileSync(dir+'index.html','utf8');
  const ids = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{setAttribute(){}}]));
  const canvas = new Proxy({}, {get:()=>()=>({addColorStop(){}})});
  const handlers = {};
  const document = {
    querySelector:()=>({getContext:()=>canvas}),
    getElementById:id=>ids[id],
    addEventListener:(type,fn)=>handlers[type]=fn
  };
  let timer;
  vm.runInNewContext(fs.readFileSync(dir+'game.js','utf8'),{
    document,setInterval:fn=>{assert(!timer);timer=fn;return 1},clearInterval:()=>{timer=null}
  });
  return {ids,key:key=>handlers.keydown({key}),hide:()=>{document.hidden=true;handlers.visibilitychange()},advance:()=>timer?.()};
}

const race=load('col-azur');
for (const [sequence,distance] of [['332113113313',104],['311321331133',106],['213313113133',105]]) {
  for (const key of sequence) race.key(key);
  assert.match(race.ids.info.textContent,/Victoire/);
  race.key('1');
  assert.equal(race.ids.s2.textContent,distance+' m');
  race.ids.reset.onclick();
}
race.key('3'); race.key('3');
assert(race.ids.b2.disabled);
race.key('3');
assert.equal(race.ids.s0.textContent,'3 / 12');
race.ids.reset.onclick();
for(let i=0;i<12;i++) race.key('1');
assert.match(race.ids.info.textContent,/perdue/);

const fish=load('ligne-de-brume');
const f=fish.ids;
f.start.onclick();
f.b0.onclick();
fish.advance();
assert.equal(f.s2.textContent,'17 m');
fish.hide();
fish.advance();
assert.equal(f.s2.textContent,'17 m');
f.start.onclick();
fish.advance();
assert.equal(f.s2.textContent,'16 m');
f.reset.onclick();
f.step.checked=true;
for(const k of ['3','1']){
  f.start.onclick();
  for(let n=0;n<16;n++) fish.key(k);
}
assert.match(f.info.textContent,/Partie perdue/);
f.reset.onclick();
for(let i=1;i<=3;i++){
  f.start.onclick();
  for(let j=0;j<250 && !f.b0.disabled;j++) fish.key(Number(f.s1.textContent)>=68?'3':'1');
  assert.equal(f.s0.textContent,i+' / 3');
}
assert.match(f.info.textContent,/Victoire/);
console.log('Col Azur et Ligne de brume • scénarios de règles réussis');
