const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');const R=require('../studio/games/monnaie-du-comptoir/rules.js');const document={activeElement:null,handlers:{},elements:{}};
class Element{constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attributes={};this.listeners={};this.textContent='';this.value='';this._hidden=false;this._disabled=false;this.className='';}set hidden(v){this._hidden=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get hidden(){return this._hidden;}set disabled(v){this._disabled=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get disabled(){return this._disabled;}append(...xs){this.children.push(...xs);}replaceChildren(){if(this.children.some(x=>x.contains(document.activeElement)))document.activeElement=document.elements.body;this.children=[];}contains(x){return this===x||this.children.some(c=>c.contains(x));}addEventListener(k,f){this.listeners[k]=f;}setAttribute(k,v){this.attributes[k]=String(v);}focus(){if(!this.disabled&&!this.hidden)document.activeElement=this;}click(){if(!this.disabled&&!this.hidden){this.focus();this.listeners.click?.();}}}


for(const id of ['body','coins','level','target','amount','piece-count','progress-bar','difference','info','hint','undo','next','reset'])document.elements[id]=new Element(id==='level'?'select':['hint','undo','next','reset'].includes(id)?'button':'div');
document.activeElement=document.elements.body;document.getElementById=id=>document.elements[id];document.createElement=tag=>new Element(tag);document.addEventListener=(k,f)=>{document.handlers[k]=f;};const $=id=>document.elements[id];
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../studio/games/monnaie-du-comptoir/game.js'),'utf8'),{window:{MonnaieComptoirRules:R},document});
const c=i=>$('coins').children[i],minus=i=>c(i).children[2].children[0],plus=i=>c(i).children[2].children[1];
function undoKey(target,options={}){const e={key:'z',ctrlKey:true,metaKey:false,shiftKey:false,altKey:false,target,prevented:false,preventDefault(){this.prevented=true;},...options};document.handlers.keydown(e);return e.prevented;}
let checks=0;function check(v){assert(v);checks++;}function eq(a,b){assert.equal(a,b);checks++;}
for(let k=0;k<R.LEVELS.length;k++){
 $('level').value=String(k);$('level').listeners.change();
 const l=R.LEVELS[k],opt=R.optimum(l),sol=opt.solutions[0];
 eq($('coins').children.length,l.values.length);eq($('amount').textContent,'0 / '+l.target);eq($('piece-count').textContent,'0 / '+opt.cost);check($('undo').disabled);
 for(let i=0;i<l.values.length;i++){check(minus(i).disabled);check(!plus(i).disabled);}
 for(let j=0;j<l.stock[0];j++)plus(0).click();check(plus(0).disabled);eq(document.activeElement,minus(0));$('undo').click();check(!plus(0).disabled);eq(document.activeElement,plus(0));
 $('reset').click();eq(document.activeElement,$('level'));
 const before=$('amount').textContent;$('hint').click();eq($('amount').textContent,before);check($('info').textContent.startsWith('Indice'));
 let last=-1,amount=0;
 sol.forEach((v,i)=>{for(let j=0;j<v;j++){plus(i).click();amount+=l.values[i];eq($('amount').textContent,amount+' / '+l.target);last=i;}});
 eq($('info').dataset.outcome,'won');eq($('piece-count').textContent,opt.cost+' / '+opt.cost);check($('hint').disabled);
 eq(document.activeElement,k===R.LEVELS.length-1?$('reset'):$('next'));
 check(!undoKey($('level')));check(!undoKey(document.activeElement,{shiftKey:true}));check(!undoKey(document.activeElement,{altKey:true}));
 check(undoKey(document.activeElement));eq(document.activeElement,plus(last));check($('next').hidden);check(!plus(last).disabled);plus(last).click();eq($('info').dataset.outcome,'won');
 if(k<R.LEVELS.length-1){$('next').click();eq($('level').value,String(k+1));eq(document.activeElement,$('level'));}else{$('reset').click();eq($('amount').textContent,'0 / '+l.target);eq(document.activeElement,$('level'));}
}
console.log('DOM: '+checks+' assertions; six victoires, annulations et rejeux.');
