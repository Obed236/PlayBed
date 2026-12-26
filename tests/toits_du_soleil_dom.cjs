'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const R=require('../studio/games/toits-du-soleil/rules.js'),fixtures=require('./toits_du_soleil_fixtures.json');
let focused;
class Element{
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.value='local';this.parentElement={dataset:{}};}
 append(...children){this.children.push(...children);children.forEach(c=>c.parentElement=this);}
 addEventListener(event,handler){this.handlers[event]=handler;}
 setAttribute(k,v){this.attrs[k]=String(v);}
 focus(){focused=this;this.handlers.focus?.();}
 click(){if(!this.disabled)this.handlers.click?.();}
 key(key){this.handlers.keydown?.({key,preventDefault(){}});}
}
const el=new Map(),get=id=>{if(!el.has(id))el.set(id,new Element());return el.get(id);};
let timers=[],timerId=0;
const document={getElementById:get,createElement:()=>new Element()};
const context=vm.createContext({window:{Toits:R},document,matchMedia:()=>({matches:true}),setTimeout:fn=>{timers.push([++timerId,fn]);return timerId;},clearTimeout:id=>{timers=timers.filter(t=>t[0]!==id);}});
vm.runInContext(fs.readFileSync(require.resolve('../studio/games/toits-du-soleil/game.js'),'utf8'),context);
const board=get('board'),cell=i=>board.children[i],reset=get('reset'),round=get('round'),result=get('result');
function act(t){if(t[0]==='M'){const [a,b]=t.slice(1).split(':').map(Number);get('move').click();cell(a).click();assert.equal(cell(a).dataset.selected,'yes');assert.equal(cell(b).dataset.legal,'yes');cell(b).click();}else{get(t[0]==='L'?'low':'high').click();const target=cell(Number(t.slice(1)));assert.equal(target.dataset.legal,'yes');target.click();}}
assert.equal(board.children.length,16);assert.equal(round.textContent,'1 / 8');assert.match(get('sun').textContent,/Nord/);assert.equal(get('next-sun').textContent,'Ensuite : Est, Sud');
get('low').click();cell(0).focus();cell(0).key('ArrowRight');assert.equal(focused,cell(1));assert.equal(board.children.filter(b=>b.tabIndex===0).length,1);cell(1).click();assert.equal(cell(1).dataset.owner,'a');assert.match(get('turn').textContent,/joueur B/i);assert.equal(get('score0').textContent,0);
get('high').click();cell(1).click();assert.match(get('info').textContent,/toit libre/);assert.equal(get('score1').textContent,0);cell(2).click();assert.equal(round.textContent,'2 / 8');assert.match(get('turn').textContent,/joueur B/i);assert.equal(get('score0').textContent,1);assert.equal(get('score1').textContent,2);assert.match(get('harvest').textContent,/A \+1 \/ B \+2/);
get('move').click();cell(2).click();assert.equal(cell(2).dataset.selected,'yes');cell(2).key('Escape');assert.equal(cell(2).dataset.selected,'no');assert.equal(get('score1').textContent,2);
for(const f of fixtures.local){
 get('mode').handlers.change();for(const t of f.path)act(t);
 assert.equal(result.dataset.state,f.status);assert.equal(round.textContent,'8 / 8');assert.deepEqual([get('score0').textContent,get('score1').textContent],f.scores);assert.equal(focused,reset);assert.match(get('info').textContent,new RegExp('A '+f.scores[0]+' / B '+f.scores[1]));
 assert.ok(['low','high','move'].every(k=>get(k).disabled));assert.ok(board.children.every(b=>b.attrs['aria-disabled']==='true'));const record=get('record').textContent;cell(0).click();assert.equal(get('record').textContent,record);
 reset.click();assert.equal(round.textContent,'1 / 8');assert.equal(result.dataset.state,'playing');assert.match(get('turn').textContent,/joueur B/i);assert.equal(get('record').textContent,record);
}
// Queue a bot, immediately replay, then run only live generation callbacks.
get('mode').value='solo';get('mode').handlers.change();act('L0');assert.equal(timers.length,1);const stale=timers[0][1];reset.click();assert.equal(timers.length,1);stale();assert.ok(board.children.every(b=>b.dataset.owner==='empty'));while(timers.length){timers.shift()[1]();}assert.equal(board.children.filter(b=>b.dataset.owner==='b').length,1);assert.match(get('turn').textContent,/toi/i);
console.log('Toits UI : vrai script, choix et refus, focus, récolte, trois résultats, revanche et génération robot vérifiés.');
