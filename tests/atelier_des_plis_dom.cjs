"use strict";
// Actual production event handlers in a small, isolated DOM model. Browser
// geometry and trusted input still require the separate sandboxed suite.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const A=require("../studio/games/atelier-des-plis/rules.js");
let document;
class Node {
  constructor(tag="div"){
    this.tag=tag;this.children=[];this.handlers={};this.attrs={};this.dataset={};
    this.hidden=false;this.disabled=false;this.tabIndex=0;this.textContent="";this._value="";
  }
  append(node){this.children.push(node);}
  replaceChildren(...children){this.children=children;this._value=children[0]?.value||"";}
  add(node){this.append(node);if(this.children.length===1)this._value=node.value;}
  get options(){return this.children;}
  set value(value){this._value=String(value);}
  get value(){return this._value;}
  setAttribute(n,v){this.attrs[n]=String(v);}
  addEventListener(n,f){this.handlers[n]=f;}
  focus(){document.activeElement=this;this.handlers.focus?.();}
  contains(node){return this===node||this.children.some(c=>c.contains(node));}
  click(){this.focus();this.handlers.click?.();}
  change(value){this.value=value;this.handlers.change?.();}
}
class Option extends Node {constructor(text,value){super("option");this.text=text;this.value=value;}}
const nodes=new Map();
const get=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id);};
document={activeElement:null,handlers:{},getElementById:get,createElement:tag=>new Node(tag),
          addEventListener(n,f){this.handlers[n]=f;}};
["left","right","top","bottom"].forEach(s=>get("side").add(new Option(s,s)));
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/atelier-des-plis/game.js"),"utf8"),
  {window:{AtelierDesPlis:A},document,Option,Set,Array,Math,Number,String,Boolean});
const board=get("board"),visible=()=>board.children.filter(b=>!b.hidden);
const cell=i=>board.children[i];
const key=key=>board.handlers.keydown({key,preventDefault(){}});
const ctrlZ=()=>document.handlers.keydown({key:"z",ctrlKey:true,metaKey:false,preventDefault(){}});
function fold(side,depth){
  get("side").change(side);get("depth").change(depth);
  assert(visible().some(b=>b.dataset.flap==="yes"));
  get("fold").click();assert.equal(document.activeElement,get("fold"));
}
assert.equal(visible().length,16);
assert.equal(board.dataset.cols,"4");
assert.equal(get("scenario").options.length,8);
assert.equal(get("folds").textContent,"1 / 1");
cell(0).click();assert.equal(get("punches").textContent,"1 / 1");
assert.match(get("info").textContent,/Sélectionne Perforer/);
fold("left",2);
assert.equal(board.dataset.cols,"2");assert.equal(visible().length,8);
assert.equal(get("fold").attrs["aria-disabled"],"true");
assert.equal(visible().filter(b=>b.dataset.layer==="many").length,8);
get("mode").click();
assert.equal(board.dataset.mode,"punch");assert.equal(document.activeElement,cell(0));
key("ArrowDown");assert.equal(document.activeElement,cell(2));
document.activeElement.click();
assert.equal(get("result").dataset.state,"won");
assert.equal(document.activeElement,cell(2));
assert.equal(get("matches").textContent,"2 / 2 trous corrects");
ctrlZ();assert.equal(get("result").dataset.state,"playing");assert.equal(document.activeElement,cell(2));
document.activeElement.click();assert.equal(get("result").dataset.state,"won");
get("next").click();assert.equal(get("scenario").value,"1");assert.equal(document.activeElement,get("scenario"));
get("scenario").change("0");
get("mode").click();cell(0).click();
assert.equal(get("result").dataset.state,"lost");
get("undo").click();assert.equal(get("result").dataset.state,"playing");assert.equal(document.activeElement,get("undo"));
get("mode").click();assert.equal(board.dataset.mode,"fold");
get("scenario").change("7");assert.equal(visible().length,36);assert.equal(board.dataset.cols,"6");
fold("top",2);fold("left",3);fold("bottom",1);
assert.equal(board.dataset.cols,"3");assert.equal(visible().length,9);
get("mode").click();key("ArrowDown");assert.equal(document.activeElement,cell(3));
document.activeElement.click();assert.equal(get("result").dataset.state,"playing");
key("ArrowDown");key("ArrowRight");key("ArrowRight");assert.equal(document.activeElement,cell(8));
document.activeElement.click();assert.equal(get("result").dataset.state,"won");
assert.equal(get("next").hidden,true);
assert.equal(visible().filter(b=>b.tabIndex===0).length,1);
get("reset").click();assert.equal(get("result").dataset.state,"playing");assert.equal(visible().length,36);
assert.equal(get("matches").textContent,"0 / 8 trous corrects");
const css=fs.readFileSync(require.resolve("../studio/games/atelier-des-plis/style.css"),"utf8");
assert(!/translate[XYZ]?\(/.test(css),"feedback must not translate any interactive element");
assert.match(css,/\.result\{border-width:2px\}/);
assert.match(css,/#next\{grid-column:1\/-1/);
assert.match(css,/grid-template-rows:auto minmax\(64px,auto\)/);
assert.match(css,/\.fold-controls>button\{min-height:64px/);
console.log("Atelier des plis DOM : focus continu, deux perforations au clavier, victoire/perte, Ctrl+Z, niveaux, reset OK.");
