'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../studio/games/duel-de-nim');
class El{constructor(tag='div',id=''){this.tagName=tag.toUpperCase();this.id=id;this.textContent='';this.dataset={};this.attributes={};this.children=[];this.handlers={};this.hidden=false;this.value='';this.className='';}
 append(...nodes){for(const node of nodes){node.parent=this;this.children.push(node);if(this.tagName==='SELECT'&&this.children.length===1)this.value=node.value;}}
 setAttribute(k,v){this.attributes[k]=String(v);}getAttribute(k){return this.attributes[k]??null;}addEventListener(k,f){this.handlers[k]=f;}focus(){document.activeElement=this;}
 fire(k,extra={}){const event={target:this,prevented:false,preventDefault(){this.prevented=true;},...extra};this.handlers[k]?.(event);return event;}}
const tags={level:'select',mode:'select',heaps:'div',quantities:'div',take:'button',reset:'button',turn:'strong',starter:'small',remaining:'strong',status:'p',preview:'p',last:'p',result:'section','result-title':'h2'};
const els={};for(const [id,tag] of Object.entries(tags))els[id]=new El(tag,id);els.mode.value='solo';
const document={activeElement:null,createElement:tag=>new El(tag),getElementById:id=>els[id]};let seq=0,timers=new Map(),callbacks=[];
const ctx=vm.createContext({document,setTimeout:fn=>{const id=++seq;timers.set(id,fn);callbacks.push(fn);return id;},clearTimeout:id=>timers.delete(id)});ctx.window=ctx;ctx.matchMedia=()=>({matches:false});
for(const file of ['rules.js','game.js'])vm.runInContext(fs.readFileSync(path.join(root,file),'utf8'),ctx,{filename:file});
const pile=i=>els.heaps.children[i],qty=n=>els.quantities.children[n-1];const enabled=e=>e.getAttribute('aria-disabled')==='false';
const count=()=>els.heaps.children.filter(e=>!e.hidden).map(e=>Number(e.children[2].textContent));
function click(e){e.focus();e.fire('click');}function flush(){const items=[...timers.values()];timers.clear();items.forEach(f=>f());}
function setup(index,mode){els.level.value=String(index);els.mode.value=mode;els.mode.fire('change');}
function move(i,n){assert.ok(enabled(pile(i)));click(pile(i));assert.ok(enabled(qty(n)));click(qty(n));click(els.take);}
assert.deepEqual(count(),[3,4,5]);assert.equal(els.level.children.length,5);assert.equal(els.quantities.children.length,8);assert.ok(pile(3).hidden);
assert.equal(els.turn.textContent,'Toi');assert.equal(els.starter.textContent,'Départ : Toi');assert.match(els.status.textContent,/Tu commences/);assert.equal(pile(0).getAttribute('aria-pressed'),'true');assert.equal(pile(0).children[1].children.filter(x=>x.dataset.preview==='true').length,1);
assert.ok(!enabled(qty(8)));click(qty(8));assert.equal(qty(1).getAttribute('aria-pressed'),'true');
pile(0).focus();assert.ok(pile(0).fire('keydown',{key:'ArrowDown'}).prevented);assert.equal(document.activeElement,pile(1));assert.equal(pile(1).getAttribute('aria-pressed'),'true');
qty(1).focus();assert.ok(qty(1).fire('keydown',{key:'3'}).prevented);assert.equal(document.activeElement,qty(3));assert.match(els.preview.textContent,/Tas B : 3 jetons/);
click(els.take);assert.deepEqual(count(),[3,1,5]);assert.equal(els.turn.textContent,'Robot');assert.equal(timers.size,1);assert.ok(!enabled(els.take));els.take.fire('click');assert.deepEqual(count(),[3,1,5]);
// A player can move focus to configuration while the robot is in flight.
els.level.focus();flush();assert.equal(document.activeElement,els.level);assert.equal(els.turn.textContent,'Toi');assert.equal(timers.size,0);
// Stable DOM identity, selection, and no stale robot action after reset/mode.
const originalPiles=els.heaps.children.slice(),originalQuantities=els.quantities.children.slice();
setup(1,'solo');assert.equal(els.turn.textContent,'Robot');assert.equal(els.starter.textContent,'Départ : Robot');assert.match(els.status.textContent,/robot commence/);assert.equal(timers.size,1);const stale=callbacks.at(-1);setup(0,'local');assert.equal(timers.size,0);const snapshot=count();stale();assert.deepEqual(count(),snapshot);assert.deepEqual(els.heaps.children,originalPiles);assert.deepEqual(els.quantities.children,originalQuantities);
assert.equal(els.turn.textContent,'Joueur A');move(0,3);assert.equal(els.turn.textContent,'Joueur B');assert.equal(pile(0).getAttribute('aria-disabled'),'true');click(pile(0));assert.equal(pile(1).getAttribute('aria-pressed'),'true');move(1,4);assert.equal(els.turn.textContent,'Joueur A');move(2,5);assert.equal(els.result.dataset.state,'won');assert.match(els.status.textContent,/Victoire du joueur A/);assert.equal(document.activeElement,els.reset);assert.deepEqual(count(),[0,0,0]);els.take.fire('click');assert.deepEqual(count(),[0,0,0]);click(els.reset);assert.equal(els.turn.textContent,'Joueur B');assert.equal(els.starter.textContent,'Départ : Joueur B');move(0,3);move(1,4);move(2,5);assert.match(els.status.textContent,/Victoire du joueur B/);
// Real solo controls: optimal human as well as a mistake causing a fair loss.
setup(0,'solo');let guard=0;while(els.result.dataset.state==='playing'){if(timers.size){flush();continue;}const best=ctx.NimRules.choose({heaps:count(),status:'playing'});move(best.heap,best.take);assert.ok(++guard<20);}assert.match(els.status.textContent,/Victoire/);
setup(0,'solo');let lost=false;while(els.result.dataset.state==='playing'){if(timers.size){flush();continue;}const h=count().findIndex(n=>n);move(h,1);}lost=els.result.dataset.state==='lost';assert.ok(lost);assert.match(els.status.textContent,/Tu as perdu/);assert.equal(document.activeElement,els.reset);
// If focus moved outside the controls before the robot's final turn, do not
// steal it. Force the same losing strategy through the real controls again.
setup(0,'solo');while(els.result.dataset.state==='playing'){if(timers.size){els.mode.focus();flush();assert.equal(document.activeElement,els.mode);continue;}const h=count().findIndex(n=>n);move(h,1);}assert.equal(els.result.dataset.state,'lost');assert.equal(document.activeElement,els.mode);
assert.equal(timers.size,0);console.log('Nim DOM : écran réel, sélections/clavier, victoire A/B, robot fort, victoire et défaite solo, focus, revanche et annulation de callback.');
