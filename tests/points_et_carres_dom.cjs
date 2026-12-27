'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const R=require('../studio/games/points-et-carres/rules.js');
const script=fs.readFileSync(require.resolve('../studio/games/points-et-carres/game.js'),'utf8');
let focused;
class Element{
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.value='';this.disabled=false;this.textContent='';}
 append(...nodes){for(const node of nodes)node.parentElement=this;this.children.push(...nodes);}
 replaceChildren(){this.children=[];}
 addEventListener(event,handler){this.handlers[event]=handler;}
 setAttribute(name,value){this.attrs[name]=String(value);}
 focus(){focused=this;}
 click(){if(!this.disabled)this.handlers.click?.();}
 key(key){let prevented=false;this.handlers.keydown?.({key,preventDefault(){prevented=true;}});return prevented;}
}
function start(reduced=true){
 const elements=new Map(),get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};get('size').value='3';get('mode').value='solo';get('board').parentElement=get('arena');
 const events={},timers=new Map(),body=new Element();let seq=0;focused=body;
 const doc={getElementById:get,createElement:()=>new Element(),body,get activeElement(){return focused;},hidden:false,addEventListener:(e,fn)=>events[e]=fn};
 vm.runInNewContext(script,{PointsCarresRules:R,document:doc,window:{matchMedia:()=>({matches:reduced})},setTimeout:(fn,delay)=>{timers.set(++seq,{fn,delay});return seq;},clearTimeout:id=>timers.delete(id)});
 const set=(id,value)=>{get(id).value=value;get(id).handlers.change();},edge=id=>get('board').children.find(e=>e.dataset.edge===String(id)),play=id=>{edge(id).focus();edge(id).click();};
 return {get,doc,events,timers,set,edge,play,drain(){let steps=0;while(timers.size){assert(timers.size===1);const [id,t]=timers.entries().next().value;timers.delete(id);assert.equal(t.delay,reduced?30:220);t.fn();assert(++steps<=24,'bounded bot turn');}return steps;}};
}
const witnesses={a:{seq:[0,11,1,10,6,7,2,5,3,8,4,9],scores:[4,0]},b:{seq:[8,6,2,1,0,10,3,4,5,7,9,11],scores:[1,3]},draw:{seq:[0,4,1,10,7,5,6,3,2,11,8,9],scores:[2,2]}};
let t=start();assert.equal(t.get('board').children.length,49);assert.equal(t.get('board').children.filter(e=>e.className==='edge').length,24);
for(const [result,w] of Object.entries(witnesses)){
 t.set('size','2');t.set('mode','local');let s=R.start(2,'local'),nodes=t.get('board').children.slice();assert.equal(nodes.length,25);assert.equal(t.get('board').children.filter(e=>e.className==='edge').length,12);
 for(const id of w.seq){assert(!t.edge(id).disabled);const actual=R.play(s,id);t.play(id);s=actual.state;assert(t.edge(id).disabled);assert.equal(t.edge(id).dataset.owner,String(s.edgeOwners[id]));assert.deepEqual([0,1].map(i=>Number(t.get('score'+i).textContent)),s.scores);assert.deepEqual(t.get('board').children,nodes);if(actual.captured.length&&s.status==='playing')assert.match(t.get('status').textContent,/rejoue/);}
 assert.deepEqual([0,1].map(i=>Number(t.get('score'+i).textContent)),w.scores);assert.match(t.get('status').textContent,result==='draw'?/Égalité/:new RegExp(`Victoire du joueur ${result.toUpperCase()}`));assert(t.get('board').children.filter(e=>e.className==='edge').every(e=>e.disabled));assert.equal(focused,t.get('reset'));
 const terminal=t.get('status').textContent;t.edge(1).handlers.click();assert.equal(t.get('status').textContent,terminal);assert.equal(t.timers.size,0);
 t.get('reset').click();assert.match(t.get('turn').textContent,/joueur B/);assert.equal(t.get('score0').textContent,'0');t.get('reset').click();assert.match(t.get('turn').textContent,/joueur A/);
}
const solo={win:{seq:[0,2,3,11,6,8,10],scores:[3,1]},loss:{seq:[0,2,3,4,11],scores:[0,4]},draw:{seq:[0,2,3,4,8,11],scores:[2,2]}};
for(const [result,w] of Object.entries(solo)){
 t.set('mode','solo');t.set('size','2');for(const id of w.seq){assert(!t.edge(id).disabled);t.play(id);t.drain();}
 assert.deepEqual([0,1].map(i=>Number(t.get('score'+i).textContent)),w.scores);assert.match(t.get('status').textContent,result==='win'?/Victoire !/:result==='loss'?/robot gagne/:/Égalité/);assert.equal(t.get('arena').dataset.result,result==='win'?'won':result==='loss'?'lost':'draw');assert.equal(t.timers.size,0);
}
t=start(false);t.set('size','2');t.edge(0).focus();assert(t.edge(0).key('ArrowRight'));assert(focused!==t.edge(0));assert.equal(focused.className,'edge');
t.play(0);assert.equal(t.timers.size,1);const stale=[...t.timers.values()][0].fn;t.get('reset').focus();t.get('reset').click();assert.equal(t.timers.size,1);stale();assert.equal(t.timers.size,1,'stale callback cannot clear the new timer');t.drain();assert.equal(focused,t.get('reset'));
t.set('size','2');t.play(0);t.get('mode').focus();t.drain();assert.equal(focused,t.get('mode'),'robot does not steal focus outside grid');
t.set('size','2');t.play(0);t.doc.hidden=true;t.events.visibilitychange();assert.equal(t.timers.size,0);const snapshot=t.get('board').children.map(e=>e.dataset.owner);stale();assert.deepEqual(t.get('board').children.map(e=>e.dataset.owner),snapshot);t.doc.hidden=false;t.events.visibilitychange();assert.equal(t.timers.size,1);t.drain();assert.equal(t.timers.size,0);
t.set('size','3');assert.equal(t.get('board').children.length,49);t.play(0);t.set('mode','local');assert.equal(t.timers.size,0);assert.equal(t.get('score0').textContent,'0');assert.equal(t.get('score1').textContent,'0');
console.log('Points et carrés DOM : solo victoire/défaite/égalité, duel 3 issues, extra turn et terminal, taille, clavier, focus, annulation et retour visibilité.');
