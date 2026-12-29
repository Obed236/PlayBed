const assert=require('node:assert/strict');
const vm=require('node:vm');const fs=require('node:fs');const path=require('node:path');
const R=require('../studio/games/passages-divisibles/rules.js');
const app=path.join(__dirname,'../studio/games/passages-divisibles/game.js');
const document={activeElement:null,handlers:{},elements:{}};
class Element{constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attributes={};this.listeners={};this.textContent='';this.value='';this._hidden=false;this._disabled=false;this.className='';}
 set hidden(v){this._hidden=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get hidden(){return this._hidden;}
 set disabled(v){this._disabled=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get disabled(){return this._disabled;}
 append(...items){this.children.push(...items);}replaceChildren(){if(this.children.some(x=>x.contains(document.activeElement)))document.activeElement=document.elements.body;this.children=[];}contains(x){return this===x||this.children.some(c=>c.contains(x));}
 addEventListener(k,f){this.listeners[k]=f;}setAttribute(k,v){this.attributes[k]=String(v);}focus(){if(!this.disabled&&!this.hidden)document.activeElement=this;}click(){if(!this.disabled&&!this.hidden){this.focus();this.listeners.click?.();}}
}
for(const id of ['body','bank','board','progress','progress-bar','info','level','hint','undo','check','next','reset'])document.elements[id]=new Element(id==='level'?'select':['check','next','hint','undo','reset'].includes(id)?'button':'div');document.activeElement=document.elements.body;
document.getElementById=id=>document.elements[id];document.createElement=tag=>new Element(tag);document.addEventListener=(k,f)=>{document.handlers[k]=f;};
const $=id=>document.elements[id];const win={PassagesDivisiblesRules:R};vm.runInNewContext(fs.readFileSync(app,'utf8'),{window:win,document});
function key(target,options={}){const e={key:'z',ctrlKey:true,metaKey:false,shiftKey:false,altKey:false,target,prevented:false,preventDefault(){this.prevented=true;},...options};document.handlers.keydown(e);return e.prevented;}
function slots(){return $('board').children.find(e=>e.className==='slots').children;}
function values(){return slots().map(b=>b.children[0].textContent);}
let checks=0;
for(let i=0;i<R.LEVELS.length;i++){
 $('level').value=String(i);$('level').listeners.change();let l=R.LEVELS[i],s=R.solve(l)[0];assert.equal(slots().length,s.length);assert.equal($('undo').disabled,true);assert.equal($('check').hidden,false);assert.equal($('next').hidden,true);checks+=2;assert(!key($('check')));assert(!key($('level')));checks+=4;
 for(const [j,v] of s.entries()){const token=$('bank').children[l.tokens.indexOf(v)];token.click();assert.equal(token.attributes['aria-pressed'],'true');slots()[j].click();assert.equal(slots()[j].children[0].textContent,String(v));assert.equal(document.activeElement,slots()[j]);checks+=3;}
 const valuesBefore=values();$('hint').click();assert.deepEqual(values(),valuesBefore);assert(!key($('level')));assert(!key(slots()[0],{shiftKey:true}));assert(!key(slots()[0],{altKey:true}));checks+=4;
 $('check').click();assert.equal($('info').dataset.outcome,'won');assert.equal(document.activeElement,i===R.LEVELS.length-1?$('reset'):$('next'));assert.equal($('hint').disabled,true);assert.equal($('check').hidden,i<R.LEVELS.length-1);assert.equal($('next').hidden,i===R.LEVELS.length-1);checks+=5;
 assert(key(document.activeElement));assert.equal(document.activeElement,$('check'));assert.equal($('hint').disabled,false);assert.equal($('check').hidden,false);assert.equal($('next').hidden,true);assert.equal(values()[values().length-1],'?');checks+=6;
 const v=s[s.length-1];$('bank').children[l.tokens.indexOf(v)].click();slots()[s.length-1].click();$('check').click();assert.equal($('info').dataset.outcome,'won');checks++;
 if(i<R.LEVELS.length-1){$('next').click();assert.equal($('level').value,String(i+1));assert.equal(document.activeElement,$('level'));assert.equal($('check').hidden,false);assert.equal($('next').hidden,true);checks+=4;}else{$('reset').click();assert(values().every(v=>v==='?'));assert.equal(document.activeElement,$('level'));assert.equal($('check').hidden,false);assert.equal($('next').hidden,true);checks+=4;}
}
console.log('DOM: '+checks+' assertions, six victoires et annulations avec focus.');
