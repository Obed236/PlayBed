"use strict";
const assert = require("node:assert/strict");
const R = require("../studio/games/tournee-du-cavalier/rules.js");

// Distinguish a search cutoff from a complete unsuccessful search.
const initial = R.start(0);
assert.deepEqual(R.hintDetail(initial,1), { status: "cutoff", move: null });
assert.equal(R.hintDetail(initial).status, "found");
assert.deepEqual(R.hint(initial), R.hintDetail(initial).move);
assert.throws(() => R.hintDetail(initial,200001), RangeError);
let dead = R.move(R.move(initial,1,2).state,2,4).state;
assert.equal(dead.status, "playing");
assert.deepEqual(R.hintDetail(dead), { status: "exhausted", move: null });
assert.equal(R.hint(dead), null);
let cutoff = R.start(5);
for (const [r,c] of [[2,1],[4,2],[2,3],[0,2],[1,0]]) cutoff = R.move(cutoff,r,c).state;
assert.equal(cutoff.status,"playing");
assert.deepEqual(R.hintDetail(cutoff), { status: "cutoff", move: null });
assert.equal(R.hint(cutoff), null);
let ended = {...dead,status:"lost"};
assert.deepEqual(R.hintDetail(ended), { status: "ended", move: null });
assert.equal(R.hint(ended), null);
console.log("Indice Cavalier : solution, impossibilité prouvée, plafond de recherche et fin de partie distingués.");

// Verify stable UI node identity and the focus decisions in the actual game.js.
// This is a deliberately small DOM model, not a substitute for browser layout,
// CSP, accessibility-tree or real keyboard testing.
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
function launch(slug,name) {
  let doc;
  class Element {
    constructor(tag) {
      this.tag=tag;this.children=[];this.parent=null;this.dataset={};this.style={};
      this.attrs={};this.listeners={};this.className="";this.textContent="";this.value="";this.hidden=false;this._disabled=false;
      this.classList={contains: c=>this.className.split(/\s+/).includes(c)};
    }
    get disabled() {return this._disabled}
    set disabled(value) {this._disabled=value;if(value===true&&doc.activeElement===this)doc.activeElement=doc.body}
    appendChild(child){this.children.push(child);child.parent=this;return child}
    append(...children){children.forEach(child=>this.appendChild(child))}
    replaceChildren(){if(this.contains(doc.activeElement))doc.activeElement=doc.body;this.children.forEach(child=>child.parent=null);this.children=[]}
    contains(el){return el===this||this.children.some(child=>child.contains(el))}
    setAttribute(k,v){this.attrs[k]=String(v)}
    addEventListener(k,fn){(this.listeners[k]??=[]).push(fn)}
    focus(){if(!this.disabled&&!this.hidden)doc.activeElement=this}
    fire(k,e={}){if(!this.disabled)(this.listeners[k]||[]).forEach(fn=>fn(e))}
  }
  doc={body:null,listeners:{},elements:{},createElement: tag=>new Element(tag),getElementById(id){return this.elements[id]},addEventListener(k,fn){(this.listeners[k]??=[]).push(fn)}};
  doc.body=new Element("body");doc.activeElement=doc.body;
  for(const id of ["level","grid","info","result","left","goal","next","hint","undo","reset","check","situation","phrase"]) {
    const tag=id==="level"?"select":["next","hint","undo","reset","check"].includes(id)?"button":"div";
    doc.elements[id]=new Element(tag);
    doc.body.appendChild(doc.elements[id]);
  }
  const game=path.join(__dirname,"../studio/games",slug);
  const api=require(path.join(game,"rules.js"));
  vm.runInNewContext(fs.readFileSync(path.join(game,"game.js"),"utf8"),{document:doc,window:{[name]:api}});
  const $=id=>doc.elements[id], buttons=()=> $("grid").children.filter(el=>el.tag==="button");
  const key=(value,ctrl=false)=>{
    const target=doc.activeElement;
    const event={key:value,ctrlKey:ctrl,metaKey:false,target,preventDefault(){}};
    (doc.listeners.keydown||[]).forEach(fn=>fn(event));
    if(value==="Enter"&&!ctrl&&target.tag==="button"&&!target.disabled)target.fire("click");
  };
  return {$,buttons,key,doc};
}
{
 const ui=launch("tours-de-la-ville","Tours"), {buttons,key,doc,$}=ui;
 const cell=buttons()[0];cell.focus();key("Enter");key("Enter");
 assert.strictEqual(buttons()[0],cell);assert.strictEqual(doc.activeElement,cell);
 assert.equal(cell.children[1].textContent,2);key("ArrowRight");assert.strictEqual(doc.activeElement,buttons()[1]);
 key("z",true);assert.strictEqual(doc.activeElement,buttons()[1]);assert.equal(cell.children[1].textContent,1);
 $("hint").focus();key("Enter");assert.strictEqual(doc.activeElement,$("hint"));assert.strictEqual(buttons()[0],cell);
 $("check").focus();key("Enter");key("Enter");key("Enter");assert.equal($("result").dataset.state,"lost");assert.strictEqual(doc.activeElement,$("undo"));
 key("Enter");assert.equal($("result").dataset.state,"playing");assert.strictEqual(buttons()[0],cell);
}
{
 const {buttons,key,doc,$}=launch("tournee-du-cavalier","Cavalier");
 const first=buttons().find(b=>!b.disabled);first.focus();key("Enter");
 assert.equal($("left").textContent,"2 / 20");assert.ok(first.disabled);
 assert.notEqual(doc.activeElement,doc.body);assert.notEqual(doc.activeElement,first);assert.ok(!doc.activeElement.disabled);
 key("Enter");assert.equal($("left").textContent,"3 / 20");assert.ok(!doc.activeElement.disabled);
 key("z",true);assert.equal($("left").textContent,"2 / 20");assert.ok(!doc.activeElement.disabled);
 $("hint").focus();key("Enter");assert.strictEqual(doc.activeElement,$("hint"));assert.strictEqual(first,buttons().find(b=>b.dataset.r===first.dataset.r&&b.dataset.c===first.dataset.c));
}
{
 const {buttons,key,doc,$}=launch("expressions-en-scene","Expressions");
 const wrong=buttons()[0];wrong.focus();key("Enter");
 assert.ok(wrong.disabled);assert.strictEqual(doc.activeElement,buttons()[1]);
 key("Enter");assert.equal($("result").dataset.state,"won");assert.strictEqual(doc.activeElement,$("next"));
 key("z",true);assert.equal($("result").dataset.state,"playing");assert.strictEqual(doc.activeElement,buttons()[1]);
 key("Enter");key("Enter");assert.equal($("level").value,1);assert.strictEqual(doc.activeElement,buttons()[0]);
}
console.log("Modèle DOM : identités de boutons, deux Entrées, focus, annulation et commandes maintenus.");
