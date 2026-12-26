/* Dependency-free DOM contract, exercising the real Sudoku UI script.
   This is not a browser or layout test. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const S=require('../static/js/classic-puzzles.js');
const rng=seed=>()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
let document;
class Element{
  constructor(tag='div'){
    this.tag=tag;this.children=[];this.dataset={};this.style={};this.attrs={};this.events={};
    this.classes=new Set();this.tabIndex=0;this.hidden=false;this._text='';
    this.classList={toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c),add:c=>this.classes.add(c)};
  }
  set className(value){this.classes=new Set(value.split(/\s+/).filter(Boolean));}
  get className(){return [...this.classes].join(' ');}
  set textContent(value){this.replaceChildren();this._text=String(value);}
  get textContent(){return this._text+this.children.map(c=>c.textContent).join('');}
  setAttribute(k,v){this.attrs[k]=String(v);}
  removeAttribute(k){delete this.attrs[k];}
  append(...children){for(const c of children){c.parent=this;this.children.push(c);}}
  replaceChildren(...children){for(const c of this.children)c.parent=null;this.children=[];this._text='';this.append(...children);}
  contains(node){return this===node||this.children.some(c=>c.contains(node));}
  addEventListener(name,fn){(this.events[name]??=[]).push(fn);}
  emit(name,props={}){
    const e={preventDefault(){},target:this,...props};
    for(let n=this;n;n=n.parent)for(const handler of n.events[name]||[])handler(e);
    for(const handler of document.events[name]||[])handler(e);
  }
  focus(){if(document.activeElement===this)return;document.activeElement=this;this.emit('focus');}
  getClientRects(){return this.hidden?[]:[{}];}
  closest(selector){return selector.split(',').includes(this.tag)?this:null;}
  querySelectorAll(selector){
    const all=this.children.flatMap(c=>[c,...c.querySelectorAll(selector)]);
    return all.filter(c=>(selector==='[data-sudoku-block]'&&c.dataset.sudokuBlock!==undefined)||(selector==='[data-number]'&&c.dataset.number!==undefined));
  }
}
const ids={};const get=id=>ids[id]??(ids[id]=new Element());
document={activeElement:null,events:{},getElementById:get,createElement:t=>new Element(t),querySelector:()=>shell,
 addEventListener(name,fn){(this.events[name]??=[]).push(fn);}};
const shell=new Element(),board=get('classic-board'),panel=get('classic-block-panel'),grid=get('classic-block-grid'),keypad=get('classic-keypad');
shell.dataset.classic='sudoku';panel.hidden=true;get('classic-overlay').hidden=true;
get('classic-level').value='easy';
panel.append(grid,get('classic-block-close'),get('classic-block-notes'),get('classic-block-undo'));
const nav=Array.from({length:9},(_,i)=>{const b=new Element('button');b.dataset.sudokuBlock=String(i);panel.append(b);return b;});
const keys=Array.from({length:9},(_,i)=>{const b=new Element('button');b.dataset.number=String(i+1);keypad.append(b);return b;});
const saved={};const storage={getItem:k=>saved[k]??null,setItem:(k,v)=>saved[k]=v};
const expected=S.sudoku('easy',rng(123));
const math=Object.create(Math);math.random=rng(123);
vm.runInNewContext(fs.readFileSync(require.resolve('../static/js/classic-puzzles.js'),'utf8'),
 {document,localStorage:storage,window:{},Math:math,Date,setInterval:()=>1,clearInterval(){}});
const cells=b=>b.children.filter(c=>c.tag==='button');
const cell=(b,i)=>cells(b).find(c=>c.dataset.cell===String(i));
const first=expected.puzzle.indexOf(0);
assert.equal(cells(board).length,81);assert.equal(cell(board,first).tabIndex,0);
get('classic-block-toggle').emit('click');assert.equal(panel.hidden,false);
assert.equal(board.attrs.inert,'');assert.equal(cells(grid).length,9);
assert.equal(document.activeElement,cell(grid,first));assert.equal(cells(board).filter(c=>c.tabIndex===0).length,0);
assert.equal(cells(grid).filter(c=>c.tabIndex===0).length,1);
get('classic-block-notes').emit('click');cell(grid,first).emit('keydown',{key:'3'});keys[3].emit('click');
assert.match(cell(board,first).attrs['aria-label'],/notes : 3, 4$/);
assert.equal(cell(board,first).attrs['aria-label'],cell(grid,first).attrs['aria-label']);
assert.equal(get('classic-notes').attrs['aria-pressed'],'true');
get('classic-block-undo').emit('click');assert.match(cell(grid,first).attrs['aria-label'],/notes : 3$/);
get('classic-undo').emit('click');assert.match(cell(grid,first).attrs['aria-label'],/vide$/);
get('classic-block-notes').emit('click');
const original=cells(board).map(c=>c.attrs['aria-label']);
nav[0].emit('click');cell(grid,2).focus();cell(grid,2).emit('keydown',{key:'ArrowRight'});
assert.equal(document.activeElement,cell(grid,3));assert.equal(nav[1].attrs['aria-pressed'],'true');
assert.deepEqual(cells(board).map(c=>c.attrs['aria-label']),original);assert.equal(get('classic-undo').disabled,true);
nav[S.sudokuBlock(first).id].emit('click');cell(grid,first).emit('click');keys[expected.solution[first]-1].emit('click');
assert.match(cell(board,first).attrs['aria-label'],new RegExp(', '+expected.solution[first]+'$'));
assert.equal(get('classic-count').textContent,String(expected.puzzle.filter(n=>!n).length-1));
nav[(S.sudokuBlock(first).id+1)%9].emit('click');get('classic-block-undo').emit('click');
assert.equal(cell(grid,first).tabIndex,0);assert.match(cell(grid,first).attrs['aria-label'],/vide$/);
assert.equal(get('classic-undo').disabled,true);assert.equal(get('classic-count').textContent,String(expected.puzzle.filter(n=>!n).length));
const given=expected.puzzle.findIndex(Boolean);
nav[S.sudokuBlock(given).id].emit('click');cell(grid,given).emit('click');keys[0].emit('click');
assert.equal(cell(board,given).attrs['aria-label'],original[given]);assert.equal(get('classic-undo').disabled,true);
keys[0].emit('keydown',{key:'Escape'});assert.equal(panel.hidden,true);
assert.equal(document.activeElement,get('classic-block-toggle'));assert.equal(board.attrs.inert,undefined);assert.equal(cell(board,given).tabIndex,0);
get('classic-block-toggle').emit('click');
for(let block=0;block<9;block++){
 nav[block].emit('click');
 for(const b of cells(grid)){
  const i=Number(b.dataset.cell);
  if(!expected.puzzle[i]){b.emit('click');keys[expected.solution[i]-1].emit('click');}
 }
}
assert.equal(get('classic-overlay').hidden,false);assert.equal(panel.hidden,true);
assert.equal(document.activeElement,get('classic-restart'));assert.equal(get('classic-count').textContent,'0');
assert.equal(get('classic-block-toggle').disabled,true);assert.ok(Number(saved['playbed-classic-sudoku-easy'])>=1);
get('classic-restart').emit('click');assert.equal(get('classic-block-toggle').disabled,false);assert.equal(get('classic-overlay').hidden,true);
console.log('Sudoku: actual UI VM, nine blocks, shared notes/values/history, focus, exact full-board victory verified.');
