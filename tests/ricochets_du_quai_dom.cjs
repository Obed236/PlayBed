'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const R=require('../studio/games/ricochets-du-quai/rules.js');
const script=fs.readFileSync(require.resolve('../studio/games/ricochets-du-quai/game.js'),'utf8');
let focused;
class Element{
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.value='';this.hidden=false;this.disabled=false;this.textContent='';}
 append(...nodes){this.children.push(...nodes);}
 addEventListener(event,handler){this.handlers[event]=handler;}
 setAttribute(name,value){this.attrs[name]=String(value);}
 focus(){focused=this;}
 click(){if(!this.disabled)this.handlers.click?.();}
 key(key){let prevented=false;this.handlers.keydown?.({key,preventDefault(){prevented=true;}});return prevented;}
}
function start(reduced=true){
 const elements=new Map(),get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
 get('mode').value='solo';get('level').value='0';const dirs=R.DIRECTIONS.map(dir=>Object.assign(new Element(),{dataset:{dir}})),powers=R.POWERS.map(power=>Object.assign(new Element(),{dataset:{power:String(power)}}));
 const body=new Element(),events={},timers=new Map();let seq=0;focused=body;
 const doc={getElementById:get,createElement:()=>new Element(),querySelectorAll:s=>s==='[data-dir]'?dirs:powers,body,get activeElement(){return focused;},hidden:false,addEventListener:(e,fn)=>{events[e]=fn;}};
 vm.runInNewContext(script,{RicochetsRules:R,document:doc,window:{matchMedia:()=>({matches:reduced})},setTimeout:(fn,delay)=>{timers.set(++seq,{fn,delay});return seq;},clearTimeout:id=>timers.delete(id)});
 const set=(id,value)=>{get(id).value=value;get(id).handlers.change();};
 const button=d=>dirs.find(b=>b.dataset.dir===d),launch=(d,p)=>{button(d).click();powers.find(b=>Number(b.dataset.power)===p).click();get('fire').focus();get('fire').click();};
 return {get,dirs,powers,button,doc,events,timers,set,launch,drain(){let elapsed=0,n=0;while(timers.size){const [id,t]=timers.entries().next().value;timers.delete(id);elapsed+=t.delay;t.fn();assert.ok(++n<20,'bounded animation');}return elapsed;}};
}
function visibleBoard(s){const cells=s.get('board').children;return {pos:cells.findIndex(c=>c.dataset.palet==='yes'),targets:cells.flatMap((c,pos)=>c.dataset.value==='0'?[]:[{pos,value:Number(c.dataset.value)}])};}
const best=[[['SE',7],['N',7],['SE',7]],[['NO',7],['E',7],['SE',7]],[['SO',7],['O',7],['SE',7]]];
const worst=[[['N',3],['N',3],['N',3]],[['N',3],['N',3],['N',3]],[['E',3],['N',3],['N',3]]];
let s=start();assert.equal(s.get('board').children.length,36);assert.equal(s.dirs.filter(b=>b.attrs['aria-pressed']==='true').length,1);assert.equal(s.powers.filter(b=>b.attrs['aria-pressed']==='true').length,1);
assert.ok(s.button('N').key('PageUp'));assert.equal(focused,s.button('NE'));assert.ok(s.button('NE').key('End'));assert.equal(focused,s.button('SO'));assert.ok(s.button('SO').key('ArrowRight'));assert.equal(focused,s.button('E'));
for(let level=0;level<3;level++)for(const [path,status] of [[best[level],'won'],[worst[level],'lost']]){
 s.set('level',String(level));let state=R.start(level),cells=s.get('board').children.slice();
 for(const [d,p] of path){
  const old=state.boards[0],expected=R.play(state,d,p);s.button(d).click();s.powers.find(b=>Number(b.dataset.power)===p).click();
  assert.equal(s.get('preview-points').textContent,`+${expected.shot.points} point${expected.shot.points>1?'s':''}`);assert.ok(s.get('board').children[expected.shot.landing].dataset.landing==='yes');assert.equal(s.get('board').children.filter(c=>c.dataset.path==='yes').length,new Set(expected.shot.steps.map(t=>t.pos)).size);
  assert.equal(visibleBoard(s).pos,old.pos);s.get('fire').focus();s.get('fire').click();state=expected.state;
  assert.equal(visibleBoard(s).pos,state.boards[0].pos);assert.deepEqual(visibleBoard(s).targets,state.boards[0].targets);assert.equal(s.get('score0').textContent,String(state.boards[0].score));assert.deepEqual(s.get('board').children,cells);assert.equal(s.timers.size,0);
 }
 assert.equal(s.get('result').dataset.state,status);assert.equal(s.get('fire').disabled,true);assert.ok(s.dirs.every(b=>b.disabled));assert.equal(focused,s.get('reset'));
 const snapshot=JSON.stringify(visibleBoard(s));s.get('fire').handlers.click();assert.equal(JSON.stringify(visibleBoard(s)),snapshot);
 s.get('reset').click();assert.equal(s.get('result').dataset.state,'playing');assert.equal(s.get('score0').textContent,'0');assert.equal(visibleBoard(s).pos,R.course(level).origin);
}
for(const [a,b,winner] of [[best[0],worst[0],0],[worst[0],best[0],1],[best[0],best[0],null]]){
 s.set('level','0');s.set('mode','local');let state=R.start(0,'local');let moves=[0,0];
 for(let t=0;t<6;t++){
  const player=state.player,action=(player===0?a:b)[moves[player]++];assert.equal(visibleBoard(s).pos,state.boards[player].pos);assert.match(s.get('turn').textContent,new RegExp('joueur '+(player===0?'A':'B')));s.launch(...action);state=R.play(state,...action).state;
  assert.deepEqual([s.get('score0').textContent,s.get('score1').textContent],state.boards.map(b=>String(b.score)));assert.equal(s.get('result').dataset.state,t<5?'playing':winner===null?'draw':'won');
 }
 assert.match(s.get('status').textContent,winner===null?/Égalité/:new RegExp('Victoire du joueur '+(winner===0?'A':'B')));s.get('reset').click();assert.match(s.get('turn').textContent,/joueur B/);assert.equal(s.get('shots0').textContent,'0/3 impulsions');assert.equal(s.get('shots1').textContent,'0/3 impulsions');
 s.get('reset').click();assert.match(s.get('turn').textContent,/joueur A/);
}
// Finite motion, no repeated shot, stale callback rejected after reset/mode switch,
// no focus theft if the user reads another control while the palet moves.
s=start(false);s.launch('SE',7);assert.equal(s.get('result').dataset.state,'moving');assert.equal(s.get('fire').disabled,true);assert.equal(s.get('score0').textContent,'0');assert.equal(s.timers.size,1);
const stale=[...s.timers.values()][0].fn;s.get('fire').handlers.click();assert.equal(s.timers.size,1);s.get('reset').click();stale();assert.equal(s.timers.size,0);assert.equal(s.get('score0').textContent,'0');
s.launch('SE',7);s.get('mode').focus();assert.equal(s.drain(),475);assert.equal(focused,s.get('mode'));assert.equal(s.get('result').dataset.state,'playing');assert.equal(s.get('shots0').textContent,'1/3 impulsions');
s.launch('N',5);s.doc.hidden=true;s.events.visibilitychange();assert.equal(s.timers.size,0);assert.equal(s.get('shots0').textContent,'2/3 impulsions');s.doc.hidden=false;s.events.visibilitychange();assert.equal(s.get('shots0').textContent,'2/3 impulsions');
s.launch('O',3);s.set('mode','local');assert.equal(s.timers.size,0);assert.equal(s.get('score0').textContent,'0');assert.equal(s.get('score1').textContent,'0');assert.match(s.get('turn').textContent,/joueur A/);
console.log('Ricochets DOM : aperçu exact, parcours victoire/défaite, deux bassins et trois issues, revanche, claviers, animation 475 ms bornée, reset et arrière-plan.');
