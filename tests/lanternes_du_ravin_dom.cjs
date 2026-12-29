const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const R=require('../studio/games/lanternes-du-ravin/rules.js'),document={activeElement:null,handlers:{},elements:{}};
class Element{
 constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.parent=null;this.dataset={};this.attributes={};this.listeners={};this.textContent='';this.value='';this._hidden=false;this._disabled=false;this.className='';}
 set hidden(v){this._hidden=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get hidden(){return this._hidden;}
 set disabled(v){this._disabled=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get disabled(){return this._disabled;}
 append(...xs){for(const x of xs){if(x.parent){x.parent.children=x.parent.children.filter(c=>c!==x);}x.parent=this;this.children.push(x);}}
 replaceChildren(){if(this.children.some(x=>x.contains(document.activeElement)))document.activeElement=document.elements.body;this.children.forEach(c=>c.parent=null);this.children=[];}
 contains(x){return this===x||this.children.some(c=>c.contains(x));}
 addEventListener(k,f){this.listeners[k]=f;}setAttribute(k,v){this.attributes[k]=String(v);}focus(){if(!this.disabled&&!this.hidden)document.activeElement=this;}
 click(){if(!this.disabled&&!this.hidden){this.focus();this.listeners.click?.();}}
}
for(const id of ['body','left','right','left-bank','right-bank','left-lantern','right-lantern','progress','progress-bar','arrived','selection','cross','hint','undo','next','reset','info','level'])document.elements[id]=new Element(id==='level'?'select':['cross','hint','undo','next','reset'].includes(id)?'button':'div');
document.activeElement=document.elements.body;document.getElementById=id=>document.elements[id];document.createElement=tag=>new Element(tag);document.addEventListener=(k,f)=>{document.handlers[k]=f;};
const $=id=>document.elements[id];vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../studio/games/lanternes-du-ravin/game.js'),'utf8'),{window:{RavinRules:R},document});
const names=['Ari','Bela','Célia','Dany','Éli','Flore','Gabin','Hana'];
function b(i){return [...$('left').children,...$('right').children].find(x=>x.textContent.startsWith(names[i]+' ('));}
function key(target,options={}){const e={key:'z',ctrlKey:true,metaKey:false,shiftKey:false,altKey:false,target,prevented:false,preventDefault(){this.prevented=true;},...options};document.handlers.keydown(e);return e.prevented;}
let checks=0;
for(let i=0;i<R.LEVELS.length;i++){
 $('level').value=String(i);$('level').listeners.change();
 const l=R.LEVELS[i],plan=R.solve(l).plan;
 assert($('cross').disabled);assert($('undo').disabled);assert(!key($('cross')));checks+=3;
 $('hint').click();assert($('info').textContent.startsWith('Indice :'));assert.equal($('progress').textContent,'0 / '+l.budget+' min');checks+=2;
 for(const crew of plan){
   for(const p of crew){assert(!b(p).disabled);b(p).click();assert.equal(b(p).attributes['aria-pressed'],'true');checks+=2;}
   assert(!$('cross').disabled);$('cross').click();assert($('cross').disabled);checks+=2;
 }
 assert.equal($('info').dataset.outcome,'won');assert.equal(document.activeElement,i===R.LEVELS.length-1?$('reset'):$('next'));assert.equal($('right').children.length,l.times.length);assert.equal($('left').children.length,0);checks+=4;
 assert(!key($('level')));assert(!key(document.activeElement,{shiftKey:true}));assert(!key(document.activeElement,{altKey:true}));checks+=3;
 assert(key(document.activeElement));assert(!$('undo').disabled);assert(!document.activeElement.disabled);checks+=3;
 for(const p of plan.at(-1))b(p).click();$('cross').click();assert.equal($('info').dataset.outcome,'won');checks++;
 if(i<R.LEVELS.length-1){$('next').click();assert.equal($('level').value,String(i+1));assert.equal(document.activeElement,$('level'));checks+=2;}
 else{$('reset').click();assert.equal($('progress').textContent,'0 / '+l.budget+' min');assert.equal(document.activeElement,$('level'));checks+=2;}
}
console.log('DOM : '+checks+' assertions ; six victoires, annulations et rejeux.');
