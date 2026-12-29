const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'..'),R=require(root+'/studio/games/solitaire-de-billes/rules.js');
function boot(index=0){
 const doc={activeElement:null,els:{},handlers:{}};
 class El{constructor(tag){this.tagName=tag.toUpperCase();this.dataset={};this.handlers={};this.attrs={};this.children=[];this.value='';this.textContent='';this._hidden=false;this.disabled=false;this.tabIndex=0;this.isContentEditable=false;}
 set hidden(v){this._hidden=Boolean(v);if(v&&doc.activeElement===this)doc.activeElement=doc.body;}get hidden(){return this._hidden;}
 setAttribute(k,v){this.attrs[k]=String(v);}addEventListener(k,f){this.handlers[k]=f;}appendChild(e){this.children.push(e);}contains(x){return this===x||this.children.some(c=>c.contains(x));}replaceChildren(...xs){if(this.children.some(c=>c.contains(doc.activeElement)))doc.activeElement=doc.body;this.children=xs;}focus(){if(!this.disabled&&!this.hidden){doc.activeElement=this;this.handlers.focus?.();}}click(){if(!this.disabled&&!this.hidden){this.focus();this.handlers.click?.();}}}
 doc.body=new El('body');doc.activeElement=doc.body;
 const $=id=>doc.els[id]??(doc.els[id]=new El(id==='scenario'?'select':['undo','reset','next'].includes(id)?'button':'div'));
 doc.getElementById=$;doc.createElement=t=>new El(t);doc.addEventListener=(k,f)=>doc.handlers[k]=f;
 vm.runInNewContext(fs.readFileSync(root+'/studio/games/solitaire-de-billes/game.js','utf8'),{document:doc,window:{SolitaireBilles:R}});
 if(index){$('scenario').value=String(index);$('scenario').handlers.change();}
 const cell=i=>$('board').children.find(b=>b.dataset.index===i),jump=(a,b)=>{cell(a).click();cell(b).click();};
 const key=(target,options={},local=false)=>{const e={target,key:'z',ctrlKey:true,metaKey:false,altKey:false,shiftKey:false,prevented:false,preventDefault(){this.prevented=true;},...options};(local?$('board').handlers:doc.handlers).keydown(e);return e.prevented;};
 return {doc,$,El,cell,jump,key};
}
const paths=[
 [[22,12],[11,13],[18,8],[1,3],[3,13],[14,12]],
 [[1,11],[7,17],[10,12],[9,7],[12,2],[22,12],[21,11],[11,13],[19,17],[14,12],[17,7],[2,12]],
 [[10,24],[15,17],[2,16],[24,10],[22,24],[3,17],[37,23],[28,30],[24,22],[21,23],[39,37],[17,15],[19,17],[4,18],[14,16],[23,9],[18,16],[9,23],[25,39],[34,32],[31,29],[44,30],[23,37],[20,34],[46,44],[44,30],[29,31],[31,33],[34,32],[39,25],[26,24]]
];
let violations=[];
for(const [name,opts,targetTag] of [['Ctrl+Shift+Z',{shiftKey:true},'button'],['Ctrl+Alt+Z',{altKey:true},'button'],['Ctrl+Z on link',{},'a'],['Ctrl+Z on summary',{},'summary'],['Ctrl+Z on input',{},'input'],['Ctrl+Z on textarea',{},'textarea'],['Ctrl+Z on editable',{},'div']]){
 const p=boot();p.jump(1,3);const target=new p.El(targetTag);if(name.includes('editable'))target.isContentEditable=true;
 const before=p.$('moves').textContent,prevented=p.key(target,opts);if(prevented||p.$('moves').textContent!==before)violations.push({name,before,after:p.$('moves').textContent,prevented});
}
{const p=boot();const a=p.cell(1);a.focus();const prev=p.doc.activeElement;const prevent=p.key(a,{key:'ArrowRight',ctrlKey:true},true);if(prevent||p.doc.activeElement!==prev)violations.push({name:'Ctrl+ArrowRight on board',prevent,focus:p.doc.activeElement.dataset.index});}
{const p=boot();if(p.key(p.doc.body))violations.push({name:'Ctrl+Z no history consumed'});}
for(let i=0;i<3;i++){const p=boot(i);for(const [a,b] of paths[i])p.jump(a,b);assert.equal(p.$('result').dataset.state,'won');assert.equal(p.$('remaining').textContent,'1');const wanted=p.$(i===2?'reset':'next');
 if(p.doc.activeElement!==wanted)violations.push({name:'Victory focus '+i,actual:p.doc.activeElement.dataset.index,expected:i===2?'reset':'next'});
 wanted.focus();p.key(wanted);assert.equal(p.$('result').dataset.state,'playing');if(!p.$('board').contains(p.doc.activeElement))violations.push({name:'Undo from victory CTA '+i,actual:p.doc.activeElement.tagName});
 const last=paths[i].at(-1);p.jump(...last);assert.equal(p.$('result').dataset.state,'won');if(i<2){p.$('next').click();assert.equal(p.$('scenario').value,String(i+1));assert.equal(p.$('moves').textContent,'0');}
 else{p.$('reset').click();assert.equal(p.$('moves').textContent,'0');assert.equal(p.$('remaining').textContent,'32');}
}
console.log(JSON.stringify({violations},null,2));assert.deepEqual(violations,[]);
