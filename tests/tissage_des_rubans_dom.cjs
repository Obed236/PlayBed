const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');const R=require('../studio/games/tissage-des-rubans/rules.js');const document={activeElement:null,handlers:{},elements:{}};
class Element{constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attributes={};this.listeners={};this.textContent='';this.value='';this._hidden=false;this._disabled=false;this.className='';}set hidden(v){this._hidden=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get hidden(){return this._hidden;}set disabled(v){this._disabled=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get disabled(){return this._disabled;}append(...xs){this.children.push(...xs);}replaceChildren(){if(this.children.some(x=>x.contains(document.activeElement)))document.activeElement=document.elements.body;this.children=[];}contains(x){return this===x||this.children.some(c=>c.contains(x));}addEventListener(k,f){this.listeners[k]=f;}setAttribute(k,v){this.attributes[k]=String(v);}focus(){if(!this.disabled&&!this.hidden)document.activeElement=this;}click(){if(!this.disabled&&!this.hidden){this.focus();this.listeners.click?.();}}}

for(const id of ['body','board','ribbons','level','progress','progress-bar','connections','info','hint','undo','next','reset'])document.elements[id]=new Element(id==='level'?'select':['hint','undo','next','reset'].includes(id)?'button':'div');
document.activeElement=document.elements.body;document.getElementById=id=>document.elements[id];document.createElement=tag=>new Element(tag);document.addEventListener=(k,f)=>{document.handlers[k]=f;};const $=id=>document.elements[id];
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../studio/games/tissage-des-rubans/game.js'),'utf8'),{window:{TissageRubansRules:R},document});
const cells=()=>$('board').children,choices=()=>$('ribbons').children;
function undoKey(target,options={}){const e={key:'z',ctrlKey:true,metaKey:false,shiftKey:false,altKey:false,target,prevented:false,preventDefault(){this.prevented=true;},...options};document.handlers.keydown(e);return e.prevented;}
let checks=0;
function check(v){assert(v);checks++;}
function eq(a,b){assert.equal(a,b);checks++;}
for(let k=0;k<R.LEVELS.length;k++){
 $('level').value=String(k);$('level').listeners.change();
 const l=R.LEVELS[k],sol=R.solve(l)[0];
 eq(cells().length,l.rows*l.cols);eq(choices().length,l.pairs.length);check($('undo').disabled);
 eq($('progress').textContent,l.pairs.length+' / '+l.rows*l.cols);
 const cell0=cells()[0];let prevented=false;
 for(const modifier of ['ctrlKey','metaKey','altKey','shiftKey']){
  cell0.focus();prevented=false;
  cell0.listeners.keydown({key:'ArrowRight',[modifier]:true,preventDefault(){prevented=true;}});
  check(!prevented);eq(document.activeElement,cell0);
 }
 prevented=false;
 cell0.listeners.keydown({key:'ArrowRight',preventDefault(){prevented=true;}});
 check(prevented);eq(document.activeElement,cells()[1]);
 cell0.listeners.keydown({key:'ArrowLeft',preventDefault(){}});eq(document.activeElement,cells()[1]);
 for(let i=0;i<sol.length;i++){
  choices()[i].click();eq(document.activeElement,cells()[sol[i][0]]);
  const hintBefore=$('progress').textContent;$('hint').click();eq($('progress').textContent,hintBefore);check($('info').textContent.startsWith('Indice'));
  for(let j=1;j<sol[i].length;j++){
   cells()[sol[i][j]].click();check(cells()[sol[i][j]].dataset.drawn==='true');
  }
  check(choices()[i].textContent.includes('relié'));
 }
 eq($('info').dataset.outcome,'won');eq($('progress').textContent,(l.rows*l.cols)+' / '+(l.rows*l.cols));
 eq(document.activeElement,k===R.LEVELS.length-1?$('reset'):$('next'));
 check(cells().every(b=>b.disabled));check($('hint').disabled);
 check(!undoKey($('level')));check(!undoKey(document.activeElement,{shiftKey:true}));check(!undoKey(document.activeElement,{altKey:true}));
 check(undoKey(document.activeElement));check(!$('undo').disabled);check(!cells()[0].disabled);check($('next').hidden);
 const p=sol.at(-1);eq(document.activeElement,cells()[p.at(-2)]);
 cells()[p.at(-1)].click();eq($('info').dataset.outcome,'won');
 if(k<R.LEVELS.length-1){$('next').click();eq($('level').value,String(k+1));eq(document.activeElement,$('level'));}else{$('reset').click();eq($('progress').textContent,l.pairs.length+' / '+l.rows*l.cols);eq(document.activeElement,$('level'));}
}
console.log('DOM: '+checks+' assertions; six victoires, annulations et rejeux.');
