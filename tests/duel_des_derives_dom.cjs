'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const R=require('../studio/games/duel-des-derives/rules.js'),fixtures=require('./duel_des_derives_fixtures.json');
let focused;
class Element{constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.value='local';this._text='';this.small={textContent:''};}set textContent(t){this._text=String(t);}get textContent(){return this._text;}append(...children){this.children.push(...children);}addEventListener(e,h){this.handlers[e]=h;}setAttribute(k,v){this.attrs[k]=String(v);}querySelector(s){return s==='small'?this.small:null;}focus(){focused=this;this.handlers.focus?.();}click(){if(!this.disabled){this.focus();this.handlers.click?.();}}closest(){return null;}contains(other){return this===other||this.children.some(c=>c.contains(other));}}
const el=new Map(),get=id=>{if(!el.has(id))el.set(id,new Element());return el.get(id);};
let tasks=[],id=0;const document=new Element();document.getElementById=get;document.createElement=()=>new Element();document.body=new Element();Object.defineProperty(document,"activeElement",{get:()=>focused||document.body});
const context=vm.createContext({window:{Derives:R},document,matchMedia:()=>({matches:true}),setTimeout:fn=>{tasks.push([++id,fn]);return id;},clearTimeout:n=>{tasks=tasks.filter(x=>x[0]!==n);}});vm.runInContext(fs.readFileSync(require.resolve('../studio/games/duel-des-derives/game.js'),'utf8'),context);
const wind=d=>get('wind-'+d),round=get('round'),result=get('result'),reset=get('reset'),board=get('board');
function key(k,opts={}){let prevented=false;document.handlers.keydown({key:k,target:wind('N'),preventDefault(){prevented=true;},...opts});return prevented;}
assert.equal(board.children.length,25);assert.equal(round.textContent,'1 / 8');assert.equal(board.children.filter(b=>b.dataset.reef==='yes').length,3);assert.equal(board.children.filter(b=>b.dataset.boat==='a').length,4);
wind('N').click();assert.equal(get('score0').textContent,'1 / 4');assert.equal(get('reserve0').textContent,'N 2 · E 3 · S 3 · O 3');assert.equal(wind('S').disabled,true);assert.match(wind('S').attrs['aria-label'],/Vent opposé interdit/);const s=get('reserve1').textContent;
assert.equal(key('ArrowDown'),true);assert.match(get('info').textContent,/opposé.*interdit/);assert.equal(get('reserve1').textContent,s);assert.equal(round.textContent,'1 / 8');assert.equal(key('ArrowRight',{repeat:true}),false);assert.equal(key('ArrowRight',{ctrlKey:true}),false);
wind('E').click();assert.equal(round.textContent,'2 / 8');assert.match(get('turn').textContent,/joueur B/i);assert.equal(focused,wind('E'));assert.equal(wind('O').disabled,true);
for(const f of fixtures.local){get('mode').handlers.change();for(const d of f.path){assert.equal(wind(d).disabled,false);wind(d).click();if(result.dataset.state==='playing'){assert.ok(R.DIRS.some(x=>focused===wind(x)&&!wind(x).disabled));if(get('score0').textContent==='4 / 4'&&get('score1').textContent==='4 / 4')assert.match(get('guidance').textContent,/Dernier vent pour égaliser/);}}
 assert.equal(result.dataset.state,f.status);assert.equal(round.textContent,f.round+' / 8');assert.deepEqual([get('score0').textContent,get('score1').textContent],f.scores.map(n=>n+' / 4'));assert.equal(focused,reset);assert.ok(R.DIRS.every(d=>wind(d).disabled));const record=get('record').textContent;key('ArrowUp');assert.equal(get('record').textContent,record);
 reset.click();assert.equal(round.textContent,'1 / 8');assert.equal(result.dataset.state,'playing');assert.match(get('turn').textContent,/joueur B/i);assert.equal(get('record').textContent,record);}
// Mode switch and reset while a bot is queued cannot advance a new game using
// an old generation's callback. A new bot may play only its own legal turn.
get('mode').value='solo';get('mode').handlers.change();wind('N').click();assert.equal(tasks.length,1);const stale=tasks[0][1];reset.click();assert.equal(tasks.length,1);stale();assert.equal(get('score0').textContent,'0 / 4');assert.equal(get('score1').textContent,'0 / 4');while(tasks.length)tasks.shift()[1]();assert.match(get('turn').textContent,/À toi/);assert.equal(focused,reset,'replay keeps deliberately focused reset');
// A pending robot must not take away focus from a different control, including
// during its terminal response. Wind focus/body loss still restore normally.
function drain(){while(tasks.length)tasks.shift()[1]();}
for(const target of [get('mode'),reset,get('rules-summary')]){
 get('mode').handlers.change();wind('N').click();assert.ok(tasks.length);target.focus();drain();assert.match(get('turn').textContent,/À toi/);assert.equal(focused,target,'preserve focus chosen before robot callback');
}
for(const target of [wind('N'),document.body]){
 get('mode').handlers.change();wind('N').click();target.focus();drain();assert.ok(R.DIRS.some(d=>focused===wind(d)&&!wind(d).disabled),'restore board controls after robot');
}
for(const preserve of [true,false]){
 const fixture=fixtures.solo.find(f=>f.starter===1&&f.status==='won');get('mode').handlers.change();reset.click();drain();
 for(let i=0;i<fixture.path.length;i++){wind(fixture.path[i]).click();if(preserve&&i===fixture.path.length-1)get('mode').focus();drain();}
 assert.equal(result.dataset.state,'won');assert.equal(focused,preserve?get('mode'):reset,'terminal callback respects deliberate external focus');
}
console.log('Dérives UI : vrais handlers, vent opposé refusé avec cause, réserves, focus, fins, revanche et génération robot vérifiés.');
