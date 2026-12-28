'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),R=require('../studio/games/cases-effacees/rules.js');
const folder=path.join(__dirname,'../studio/games/cases-effacees');let focused=null;
class Element{constructor(){this.children=[];this.dataset={};this.handlers={};this.attrs={};this.textContent='';this.disabled=false;}appendChild(e){this.children.push(e);}replaceChildren(){this.children=[];}setAttribute(k,v){this.attrs[k]=String(v);}addEventListener(k,f){this.handlers[k]=f;}focus(){if(!this.disabled){focused=this;this.handlers.focus?.();}}click(){assert.ok(!this.disabled);this.focus();this.handlers.click();}}
const ids={};for(const [,id] of fs.readFileSync(path.join(folder,'index.html'),'utf8').matchAll(/id="([^"]+)"/g))ids[id]=new Element();
vm.runInNewContext(fs.readFileSync(path.join(folder,'game.js'),'utf8'),{CasesRules:R,document:{getElementById:id=>ids[id],createElement:()=>new Element()}});
const cell=p=>ids.board.children[p],key=(p,k)=>{let prevented=false;cell(p).handlers.keydown({key:k,preventDefault(){prevented=true;}});assert.ok(prevented);};
assert.equal(ids.progress.textContent,'0 masquées');assert.equal(cell(0).tabIndex,0);cell(0).focus();key(0,'ArrowRight');assert.equal(focused,cell(1));assert.equal(cell(1).tabIndex,0);
cell(0).click();assert.equal(cell(0).dataset.mark,'1');cell(1).click();assert.match(ids.message.textContent,/noires voisines/);assert.equal(cell(0).dataset.conflict,'yes');ids.hint.click();assert.match(ids.status.textContent,/touchent/);ids.undo.click();assert.equal(focused,cell(1));assert.equal(cell(1).dataset.mark,'0');ids.undo.click();assert.equal(cell(0).dataset.mark,'0');
key(0,'C');assert.equal(cell(0).dataset.mark,'2');assert.match(cell(0).attrs['aria-label'],/claire marquée/);key(0,'Delete');assert.equal(cell(0).dataset.mark,'0');ids.reset.click();
for(let i=0;i<6;i++){
  const level=R.LEVELS[i],stable=ids.board.children.slice();assert.equal(ids.level.value,String(i));ids.hint.click();assert.match(ids.status.textContent,/Indice :/);assert.equal(ids.progress.textContent,'0 masquées');assert.ok(stable.some(b=>b.dataset.hint==='yes'));
  const moves=R.solve(level).flatMap((v,p)=>v?[p]:[]);for(const p of moves)cell(p).click();
  assert.equal(ids.result.dataset.state,'won');assert.match(ids.message.textContent,/Victoire/);assert.equal(focused,i===5?ids.reset:ids.next);assert.ok(stable.every(b=>b.attrs['aria-disabled']==='true'));assert.equal(stable.filter(b=>b.tabIndex===0).length,1);assert.deepEqual(ids.board.children,stable);
  const msg=ids.status.textContent;cell(0).handlers.click();ids.hint.handlers.click();assert.equal(ids.status.textContent,msg);
  ids.undo.click();assert.equal(ids.result.dataset.state,'playing');assert.equal(focused,cell(moves.at(-1)));assert.ok(stable.every(b=>b.attrs['aria-disabled']==='false'));cell(moves.at(-1)).click();assert.equal(ids.result.dataset.state,'won');if(i<5)ids.next.click();
}
ids.reset.click();assert.equal(ids.progress.textContent,'0 masquées');assert.equal(focused,cell(0));ids.level.value='0';ids.level.handlers.change();assert.equal(ids.board.children.length,16);
console.log('DOM: états, six victoires, clavier, focus, indices non mutatifs, annulation et reset.');
