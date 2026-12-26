/* Run the real growth click handler and local game-entry script. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const growth=fs.readFileSync(require.resolve('../static/js/growth.js'),'utf8');
const recent=fs.readFileSync(require.resolve('../static/js/recent-games.js'),'utf8');
const KEY='playbed-recent-v1',FAVORITES='playbed-favorites-v1';
function surface(initial={},options={}){
 const store={...initial},writes=[],reads=[],listeners={};
 const storage={getItem(key){reads.push(key);if(options.getThrows)throw Error('Storage denied');return store[key]??null;},
   setItem(key,val){writes.push([key,val]);if(options.setThrows)throw Error('Storage denied');store[key]=val;}};
 const document={currentScript:null,querySelectorAll:()=>[],getElementById:()=>null,querySelector:()=>null,addEventListener:(name,fn)=>listeners[name]=fn};
 const context={document,window:{}};Object.defineProperty(context,'localStorage',{get(){if(options.propertyThrows)throw Error('Storage denied');return storage;}});
 function click(slug,favorite=false){listeners.click({preventDefault(){},target:{closest(s){return s===('[data-'+(favorite?'favorite-game':'game-start')+']')?{dataset:favorite?{favoriteGame:slug}:{gameStart:slug,source:'home'}}:null;}}});}
 function start(){vm.runInNewContext(growth,context);}
 function enter(slug,party){document.currentScript={dataset:slug===undefined?{recentParty:party}:{recentGame:slug}};vm.runInNewContext(recent,context);}
 return {store,writes,reads,click,start,enter,window:context.window};
}
const old=['sudoku','pong','memoire-sequentielle'];
const s=surface({[KEY]:JSON.stringify(old),[FAVORITES]:'["demineur"]'});s.start();s.click('duel-des-passages');
assert.deepEqual(JSON.parse(s.store[KEY]),old,'abandoned login does not alter recents');assert.equal(s.writes.length,0);
s.click('ludo');assert.equal(s.writes.length,0);s.click('pong',true);assert.deepEqual(JSON.parse(s.store[FAVORITES]),['pong','demineur']);assert.deepEqual(JSON.parse(s.store[KEY]),old);
s.enter('duel-des-passages');assert.deepEqual(JSON.parse(s.store[KEY]),['duel-des-passages',...old]);
s.enter('pong');assert.deepEqual(JSON.parse(s.store[KEY]),['pong','duel-des-passages','sudoku','memoire-sequentielle']);
const before=s.writes.length;s.enter(undefined,'bingo petitbac');assert.equal(s.writes.length,before);
s.window.PlayBedRecents.recordParty('legacy-hidden');assert.equal(s.writes.length,before);
s.window.PlayBedRecents.recordParty('bingo');assert.deepEqual(JSON.parse(s.store[KEY]),['party-bingo','pong','duel-des-passages','sudoku','memoire-sequentielle']);
const once=s.writes.length;s.window.PlayBedRecents.recordParty('bingo');assert.equal(s.writes.length,once,'polling must not rewrite the entry');
s.enter('ludo');s.enter('imposteur');assert.deepEqual(JSON.parse(s.store[KEY]),['imposteur','ludo','party-bingo','pong','duel-des-passages','sudoku']);
assert.deepEqual(JSON.parse(s.store[FAVORITES]),['pong','demineur']);
for(const opts of [{getThrows:true},{setThrows:true},{propertyThrows:true}]){const u=surface({[KEY]:JSON.stringify(old),[FAVORITES]:'["demineur"]'},opts);u.start();u.click('snake');u.enter('snake');assert.deepEqual(JSON.parse(u.store[KEY]),old);assert.equal(u.store[FAVORITES],'["demineur"]');if(opts.getThrows||opts.propertyThrows)assert.equal(u.writes.length,0);}
const corrupt=surface({[KEY]:'legacy-invalid'});corrupt.enter('ludo');assert.equal(corrupt.store[KEY],'legacy-invalid');assert.equal(corrupt.writes.length,0);
const fresh=surface();fresh.enter('sudoku');assert.deepEqual(JSON.parse(fresh.store[KEY]),['sudoku']);
const invalid=surface();invalid.enter('/compte?next=/game');assert.equal(invalid.writes.length,0);
console.log('Recents: no click or login write, exact game entry, dedupe/cap, existing favorites/history and denied storage verified.');
