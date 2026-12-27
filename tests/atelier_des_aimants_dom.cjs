"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const R=require("../studio/games/atelier-des-aimants/rules.js");
const folder=path.join(__dirname,"../studio/games/atelier-des-aimants");
let focus,body;
class Element{
  constructor(tag="DIV"){this.tagName=tag;this.children=[];this.dataset={};this.handlers={};this.attrs={};this.hidden=false;this._disabled=false;this._text="";this.classes=new Set();this.classList={add:c=>this.classes.add(c),toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c)};}
  get textContent(){return this._text+this.children.map(x=>x.textContent).join("");}
  set textContent(v){this._text=String(v);this.children=[];}
  get disabled(){return this._disabled;}
  set disabled(v){this._disabled=v;if(v&&focus===this)focus=body;}
  focus(){if(!this.disabled)focus=this;}
  append(...x){this.children.push(...x);}
  replaceChildren(...x){this.children=x;this._text="";}
  setAttribute(k,v){this.attrs[k]=String(v);}
  addEventListener(k,f){this.handlers[k]=f;}
  add(o){if(!this.children.length)this.value=o.value;this.append(o);}
  querySelector(){return this.children.find(x=>x.tagName==="SMALL");}
  click(){assert.ok(!this.disabled&&!this.hidden);this.focus();this.handlers.click();}
}
body=new Element("BODY");focus=body;
const ids={};for(const [,id] of fs.readFileSync(path.join(folder,"index.html"),"utf8").matchAll(/id="([^"]+)"/g))ids[id]=new Element(id==="level"?"SELECT":"DIV");
for(const id of ["pull","push"])ids[id].append(new Element("SMALL"));
const handlers={},doc={getElementById:id=>ids[id],createElement:tag=>new Element(tag.toUpperCase()),addEventListener:(k,f)=>handlers[k]=f,get activeElement(){return focus;},body};
vm.runInNewContext(fs.readFileSync(path.join(folder,"game.js"),"utf8"),{document:doc,window:{Aimants:R},Option:class{constructor(l,v){this.value=String(v);}}});
const pole=i=>ids.board.children.find(x=>x.dataset.pole===String(i));
function keypress(key,target=focus){let prevented=false;handlers.keydown({key,target,repeat:false,preventDefault(){prevented=true;}});return prevented;}
function setLevel(i){ids.level.value=String(i);ids.level.handlers.change();}
const pieces=()=>ids.board.children.filter(x=>x.classes.has("steel")).map(x=>Number(x.dataset.cell));
const assertBoard=s=>assert.deepEqual(pieces(),s.pieces);
assert.equal(ids.board.children.length,25);
assert.equal(ids.remaining.textContent,"3 / 3");
assert.equal(pole(0).attrs["aria-pressed"],"true");
assert.equal(ids.push.disabled,true);
assert.equal(keypress("r"),true);assert.match(ids.status.textContent,/sens est indisponible/);assert.equal(ids.remaining.textContent,"3 / 3");
ids.pull.click();assert.equal(ids.remaining.textContent,"2 / 3");
ids.undo.click();assert.equal(ids.remaining.textContent,"3 / 3");assert.equal(focus,pole(0));
assert.equal(keypress("1"),true);
assert.equal(keypress("a"),true);
assert.equal(keypress("a"),true);assert.equal(ids.result.dataset.state,"lost");
assert.match(ids.status.textContent,/Plus aucun déplacement/);assert.equal(focus,ids.reset);
const fail=ids.status.textContent;ids.hint.handlers.click();ids.next.handlers.click();assert.equal(ids.status.textContent,fail);
ids.undo.click();assert.equal(ids.result.dataset.state,"playing");assert.equal(ids.remaining.textContent,"2 / 3");
ids.reset.click();assert.equal(ids.remaining.textContent,"3 / 3");assert.equal(focus,pole(0));
assert.equal(keypress("a",ids.level),false);
const stableCells=ids.board.children.slice();ids.hint.click();assert.equal(ids.remaining.textContent,"3 / 3");
assert.deepEqual(ids.board.children,stableCells,"selection does not recreate targets");
for(let i=0;i<6;i++){
  assert.equal(ids.level.value,String(i));let state=R.start(i);assertBoard(state);
  while(state.status==="playing"){
    const hint=R.hint(state);assert.ok(hint);
    ids.hint.click();assert.match(ids.status.textContent,/Indice/);
    assert.equal(pole(hint.pole).attrs["aria-pressed"],"true");
    ids[hint.direction].click();state=R.act(state,hint.pole,hint.direction).state;assertBoard(state);
  }
  assert.equal(state.status,"won");assert.equal(ids.result.dataset.state,"won");
  assert.match(ids.status.textContent,/atelier réussi/i);
  assert.equal(focus,i<5?ids.next:ids.reset);
  const win=ids.status.textContent;ids.pull.handlers.click();ids.hint.handlers.click();assert.equal(ids.status.textContent,win);
  ids.undo.click();assert.equal(ids.result.dataset.state,"playing");
  ids.next.handlers.click();assert.equal(ids.level.value,String(i));
  ids.hint.click();
  const h=ids.status.textContent;assert.match(h,/Indice/);
  const chosen=ids.pull.disabled?"push":ids.push.disabled?"pull":h.includes("attire")?"pull":"push";
  ids[chosen].click();assert.equal(ids.result.dataset.state,"won");
  if(i<5)ids.next.click();
}
ids.reset.click();assert.equal(ids.result.dataset.state,"playing");assert.equal(ids.remaining.textContent,"9 / 9");
console.log("Atelier DOM: six victoires, impasse, undo terminal, indication, clavier, focus et reprise vérifiés.");
