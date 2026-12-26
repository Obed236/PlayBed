/* A dependency-free DOM contract, not a layout or browser substitute.
   Run the actual production UI module in a separate VM. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const G=require('../static/js/brain-games.js');
let document;
class Element {
  constructor(tag='div'){
    this.tag=tag;this.children=[];this.dataset={};this.style={};this.attrs={};
    this.events={};this.classes=new Set();this.tabIndex=0;this.hidden=false;
    this.classList={toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c),add:c=>this.classes.add(c)};
  }
  set className(value){this.classes=new Set(value.split(/\s+/).filter(Boolean));}
  get className(){return [...this.classes].join(' ');}
  setAttribute(k,v){this.attrs[k]=String(v);}
  removeAttribute(k){delete this.attrs[k];}
  append(...children){for(const c of children){c.parent=this;this.children.push(c);}}
  replaceChildren(...children){for(const c of this.children)c.parent=null;this.children=[];this.append(...children);}
  contains(node){return this===node||this.children.some(c=>c.contains(node));}
  addEventListener(name,fn){(this.events[name]??=[]).push(fn);}
  emit(name,props={}){
    const e={preventDefault(){},target:this,...props};
    for(let n=this;n;n=n.parent)for(const handler of n.events[name]||[])handler(e);
  }
  focus(){if(document.activeElement===this)return;document.activeElement=this;this.emit('focus');}
  add(option){this.append(option);if(this.value===undefined)this.value=option.value;}
  querySelectorAll(selector){
    const all=this.children.flatMap(c=>[c,...c.querySelectorAll(selector)]);
    return all.filter(c=>selector==='[data-nono-sector]'&&c.dataset.nonoSector!==undefined);
  }
}
const ids={};
const get=id=>ids[id]??(ids[id]=new Element());
document={activeElement:null,getElementById:get,createElement:t=>new Element(t),querySelector:()=>main};
const main=new Element();main.dataset.brain='nonogramme';
const panel=get('brain-sector-panel'),sector=get('brain-sector-board'),overview=get('brain-board');
panel.hidden=true;panel.append(sector,get('brain-sector-close'),get('brain-sector-mark'),get('brain-sector-undo'));
const nav=Array.from({length:4},(_,i)=>{const b=new Element('button');b.dataset.nonoSector=String(i);panel.append(b);return b;});
const saved={};const storage={getItem:k=>saved[k]??null,setItem:(k,v)=>saved[k]=v};
class Option extends Element{constructor(text,value){super('option');this.textContent=text;this.value=value;}}
vm.runInNewContext(fs.readFileSync(require.resolve('../static/js/brain-games.js'),'utf8'),{document,Option,localStorage:storage,window:{}});
const cells=board=>board.children.filter(b=>b.tag==='button');
const cell=(board,i)=>cells(board).find(b=>b.dataset.cell===String(i));
const select=i=>{get('brain-level').value=String(i);get('brain-level').emit('change');};
assert.equal(get('brain-sector-toggle').hidden,true);
select(7);assert.equal(cells(overview).length,100);
assert.equal(get('brain-sector-toggle').hidden,false);
cell(overview,4).focus();get('brain-sector-toggle').emit('click');
assert.equal(panel.hidden,false);assert.equal(document.activeElement,cell(sector,4));
assert.equal(overview.attrs.inert,'');assert.equal(cells(sector).length,25);
assert.equal(cell(sector,4).attrs['aria-describedby'],'nono-sector-clue-row-0 nono-sector-clue-col-4');
assert.equal(cells(overview).filter(c=>c.tabIndex===0).length,0);
assert.equal(cells(sector).filter(c=>c.tabIndex===0).length,1);
cell(sector,4).emit('click');assert.ok(cell(overview,4).classes.has('is-filled'));
cell(sector,4).emit('keydown',{key:'ArrowRight'});assert.equal(document.activeElement,cell(sector,5));
assert.equal(nav[1].attrs['aria-pressed'],'true');
assert.ok(!cell(overview,5).classes.has('is-filled'));
assert.ok(cell(overview,4).classes.has('is-filled'));
cell(sector,5).emit('keydown',{key:'x'});assert.ok(cell(overview,5).classes.has('is-cross'));
get('brain-sector-undo').emit('click');assert.ok(!cell(overview,5).classes.has('is-cross'));
nav[3].emit('click');assert.equal(document.activeElement,cell(sector,55));
get('brain-sector-mark').emit('click');cell(sector,55).emit('click');
assert.ok(cell(overview,55).classes.has('is-cross'));
cell(sector,55).emit('keydown',{key:'Escape'});
assert.equal(panel.hidden,true);assert.equal(document.activeElement,get('brain-sector-toggle'));
assert.equal(cell(overview,55).tabIndex,0);assert.equal(overview.attrs.inert,undefined);
assert.equal(get('brain-mark').attrs['aria-pressed'],'true');
get('brain-undo').emit('click');assert.ok(!cell(overview,55).classes.has('is-cross'));
select(6);get('brain-sector-toggle').emit('click');
const solution=G.nonogram(6).answer;
for(let sid=0;sid<4;sid++){
  nav[sid].emit('click');
  for(const b of cells(sector))if(solution[Number(b.dataset.cell)]===1)b.emit('click');
}
assert.equal(get('brain-overlay').hidden,false);assert.equal(panel.hidden,true);
assert.equal(document.activeElement,get('brain-next'));assert.equal(saved['playbed-brain-nono-6'],'1');
assert.equal(get('brain-a').textContent,'10 / 10');assert.equal(get('brain-b').textContent,'10 / 10');
assert.equal(get('brain-sector-toggle').disabled,true);
get('brain-next').emit('click');assert.equal(get('brain-sector-toggle').disabled,false);
assert.equal(get('brain-overlay').hidden,true);assert.equal(cells(overview).length,100);
console.log('Nonogramme: UI VM, shared marks/undo, 4 sectors, focus, exact full-board victory verified.');
