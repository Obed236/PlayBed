"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const R=require("../studio/games/cartographe-des-echos/rules.js"),folder=path.join(__dirname,"../studio/games/cartographe-des-echos");
let focus,body;
class Element{
 constructor(tag="DIV"){this.tagName=tag;this.children=[];this.handlers={};this.dataset={};this.attrs={};this._text="";this._disabled=false;this.tabIndex=0;}
 get disabled(){return this._disabled;}set disabled(v){this._disabled=v;if(v&&focus===this)focus=body;}
 get textContent(){return this._text+this.children.map(c=>c.textContent).join("");}
 set textContent(v){this._text=String(v);this.children=[];}
 append(...nodes){this.children.push(...nodes);}replaceChildren(...nodes){this.children=nodes;this._text="";}
 setAttribute(k,v){this.attrs[k]=String(v);}removeAttribute(k){delete this.attrs[k];}
 addEventListener(k,f){this.handlers[k]=f;}focus(){if(this.disabled)return;focus=this;this.handlers.focus?.();}
 click(){assert.ok(!this.disabled);this.focus();this.handlers.click();}
}
body=new Element("BODY");focus=body;
const ids={};for(const [,id] of fs.readFileSync(path.join(folder,"index.html"),"utf8").matchAll(/id="([^"]+)"/g))ids[id]=new Element(id==="level"?"SELECT":"DIV");
const doc={getElementById:id=>ids[id],createElement:tag=>new Element(tag.toUpperCase()),body,get activeElement(){return focus;}};
vm.runInNewContext(fs.readFileSync(path.join(folder,"game.js"),"utf8"),{document:doc,window:{Echos:R}});
const click=p=>ids.board.children[p].click();
const marks=()=>ids.board.children.filter(b=>b.dataset.mark==="yes").map(b=>Number(b.dataset.cell));
const setLevel=i=>{ids.level.value=String(i);ids.level.handlers.change();};
function key(p,k){let prevented=false;ids.board.children[p].handlers.keydown({key:k,preventDefault(){prevented=true;}});return prevented;}
assert.equal(ids.board.children.length,25);assert.equal(ids.remaining.textContent,"1 / 1");assert.equal(ids.possible.textContent,"4");
assert.equal(ids.board.children[17].dataset.open,"yes");assert.equal(ids.board.children[17].attrs["aria-pressed"],undefined);
ids.board.children[0].focus();assert.ok(key(0,"ArrowRight"));assert.equal(focus,ids.board.children[1]);assert.equal(ids.board.children[0].tabIndex,-1);assert.equal(ids.board.children[1].tabIndex,0);
assert.ok(key(1,"End"));assert.equal(focus,ids.board.children[24]);assert.ok(key(24,"Home"));assert.equal(focus,ids.board.children[0]);
const stable=ids.board.children.slice();click(17);assert.equal(ids.remaining.textContent,"1 / 1");assert.match(ids.status.textContent,/déjà ouvert/);
click(13);assert.equal(ids.result.dataset.state,"lost");assert.equal(focus,ids.reset);assert.equal(ids.possible.textContent,"2");
const lost=ids.status.textContent;ids.board.children[10].handlers.click();ids.hint.handlers.click();assert.equal(ids.status.textContent,lost);
ids.undo.click();assert.equal(ids.result.dataset.state,"playing");assert.equal(ids.remaining.textContent,"1 / 1");assert.equal(focus,ids.board.children[13]);assert.deepEqual(ids.board.children,stable);
ids.hint.click();assert.equal(ids.board.children[10].dataset.hint,"yes");assert.equal(ids.remaining.textContent,"1 / 1");
click(10);assert.equal(ids.possible.textContent,"1");click(0);assert.equal(ids.validate.disabled,false);ids.validate.click();assert.equal(ids.result.dataset.state,"lost");assert.equal(focus,ids.reset);
ids.undo.click();assert.equal(ids.result.dataset.state,"playing");click(0);assert.equal(ids.validate.disabled,true);
click(5);ids.validate.click();assert.equal(ids.result.dataset.state,"won");assert.equal(focus,ids.next);
ids.undo.click();assert.equal(ids.result.dataset.state,"playing");ids.validate.click();ids.next.click();assert.equal(ids.level.value,"1");
for(let i=1;i<6;i++){
 assert.equal(ids.level.value,String(i));let state=R.start(i);const stable=ids.board.children.slice();
 while(R.candidates(state).length>1){
  const hint=R.hint(state);assert.equal(hint.type,"scan");ids.hint.click();assert.equal(ids.board.children[hint.cell].dataset.hint,"yes");
  click(hint.cell);state=R.cell(state,hint.cell).state;assert.equal(ids.possible.textContent,String(R.candidates(state).length));assert.equal(ids.remaining.textContent,R.remaining(state)+" / "+R.LEVELS[i].budget);
 }
 while(state.marks.length<R.LEVELS[i].count){const h=R.hint(state);ids.hint.click();click(h.cell);state=R.cell(state,h.cell).state;assert.deepEqual(marks(),state.marks);}
 ids.validate.click();assert.equal(ids.result.dataset.state,"won");assert.deepEqual(ids.board.children,stable);assert.equal(focus,i<5?ids.next:ids.reset);
 if(i<5)ids.next.click();
}
ids.reset.click();assert.equal(ids.result.dataset.state,"playing");assert.equal(ids.remaining.textContent,"3 / 3");assert.equal(ids.board.children.length,36);
setLevel(0);assert.equal(ids.board.children.length,25);assert.equal(ids.level.value,"0");
console.log("Cartographe DOM : six victoires, échec budget, mauvaise carte, annulation et focus clavier vérifiés.");
