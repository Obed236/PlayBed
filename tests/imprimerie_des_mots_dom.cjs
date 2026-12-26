/* Exercise actual game.js event handlers, focus and UI updates in an isolated DOM model. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const R=require('../studio/games/imprimerie-des-mots/rules.js');
let document;
class Element{
  constructor(tag='div'){this.tagName=tag.toUpperCase();this.dataset={};this.attrs={};this.children=[];this.handlers={};this.textContent='';this.value='';}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=nodes;}
  get firstElementChild(){return this.children[0]??null;}
  setAttribute(name,value){this.attrs[name]=String(value);}
  getAttribute(name){return this.attrs[name]??null;}
  addEventListener(name,fn){this.handlers[name]=fn;}
  click(){this.handlers.click?.({target:this});}
  focus(){document.activeElement=this;}
  closest(selector){return selector.includes('select')&&this.tagName==='SELECT'?this:null;}
}
const ids=['level','remaining','matched','board-head','board-body','clues','bank','levers','result','heading','notice','undo','reset','next'];
const nodes=Object.fromEntries(ids.map(id=>[id,new Element(id==='level'?'select':['undo','reset','next'].includes(id)?'button':'div')]));
const events={};document={activeElement:null,createElement:tag=>new Element(tag),getElementById:id=>nodes[id],addEventListener:(name,fn)=>events[name]=fn};
const context={document,ImprimerieRules:R};
vm.runInNewContext(fs.readFileSync(require.resolve('../studio/games/imprimerie-des-mots/game.js'),'utf8'),context);
const buttons=()=>nodes.levers.children.flatMap(group=>group.children.slice(1));
const board=()=>nodes['board-body'].children.map(row=>row.children.slice(1).map(cell=>cell.textContent).join(''));
const choose=(i,dir)=>buttons().find(b=>b.dataset.lever===String(i)&&b.dataset.dir===String(dir));
const click=(i,dir)=>{const b=choose(i,dir);b.focus();b.click();return b;};
const keyUndo=(target=nodes.undo)=>{let prevented=false;events.keydown({ctrlKey:true,key:'z',target,preventDefault:()=>{prevented=true;}});return prevented;};
assert.equal(nodes.level.children.length,8);assert.equal(nodes.clues.children.length,3);assert.equal(nodes.bank.children.length,3);
assert.deepEqual(board(),['RUNS','COIT','LHAE']);
assert.equal(nodes.remaining.textContent,'3');assert.equal(nodes.matched.textContent,'0 / 3');
assert.equal(nodes.undo.attrs['aria-disabled'],'true');assert.equal(nodes.next.attrs['aria-disabled'],'true');
const sameBoard=nodes['board-body'].children,sameLevers=buttons();
const one=click(0,-1);
assert.strictEqual(document.activeElement,one);assert.equal(nodes.remaining.textContent,'2');
assert.strictEqual(nodes['board-body'].children,sameBoard);assert.deepEqual(buttons(),sameLevers);
assert.ok(one.attrs['aria-label'].includes('monte'));
const two=click(2,1);
assert.strictEqual(document.activeElement,two);assert.equal(nodes.result.dataset.state,'won');
assert.deepEqual(board(),['CHAT','LUNE','ROIS']);assert.equal(nodes.matched.textContent,'3 / 3');
assert.ok(nodes.heading.textContent.includes('réussie'));
assert.ok(nodes.notice.textContent.includes('2 coups'));
for(const row of nodes['board-body'].children){assert.equal(row.dataset.exact,'true');assert.ok(row.firstElementChild.attrs['aria-label'].includes('mot exact'));}
for(const b of buttons())assert.equal(b.attrs['aria-disabled'],'true');
assert.equal(nodes.next.attrs['aria-disabled'],'false');
two.click();assert.deepEqual(board(),['CHAT','LUNE','ROIS']);
assert.equal(keyUndo(),true);assert.equal(nodes.result.dataset.state,'playing');assert.equal(nodes.remaining.textContent,'2');
assert.strictEqual(document.activeElement,two);assert.equal(two.attrs['aria-disabled'],'false');
assert.equal(keyUndo(nodes.level),false);assert.equal(nodes.remaining.textContent,'2');
two.click();nodes.next.focus();nodes.next.click();assert.equal(nodes.level.value,'1');
assert.strictEqual(document.activeElement,buttons()[0]);assert.deepEqual(board(),['VEDA','SOEL','MINT']);
nodes.level.value='0';nodes.level.focus();nodes.level.handlers.change();
assert.strictEqual(document.activeElement,nodes.level);assert.equal(nodes.remaining.textContent,'3');
for(let i=0;i<3;i++)click(0,1);
assert.equal(nodes.result.dataset.state,'lost');assert.equal(nodes.remaining.textContent,'0');assert.equal(nodes.next.attrs['aria-disabled'],'true');
assert.ok(nodes.notice.textContent.includes('Annule'));
nodes.undo.focus();nodes.undo.click();assert.strictEqual(document.activeElement,nodes.undo);assert.equal(nodes.result.dataset.state,'playing');assert.equal(nodes.remaining.textContent,'1');
nodes.reset.focus();nodes.reset.click();assert.strictEqual(document.activeElement,nodes.reset);assert.deepEqual(board(),['RUNS','COIT','LHAE']);assert.equal(nodes.remaining.textContent,'3');
nodes.level.value='7';nodes.level.handlers.change();
assert.equal(nodes.levers.dataset.count,'5');assert.equal(buttons().length,10);assert.equal(nodes.clues.children.length,4);assert.equal(nodes.bank.children.length,4);
for(let i=0;i<5;i++){click(i,1);click(i,1);}
assert.equal(nodes.result.dataset.state,'won');assert.equal(nodes.remaining.textContent,'0');assert.deepEqual(board(),['PLANTE','FOURMI','BATEAU','MIROIR']);
assert.equal(nodes.next.attrs['aria-disabled'],'true');assert.equal(nodes.next.textContent,'Dernière édition');
console.log('Imprimerie DOM : réel script, focus stable, victoire, défaite, budget final, undo clavier, reset et 8 éditions contrôlés.');
