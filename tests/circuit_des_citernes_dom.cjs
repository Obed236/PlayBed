"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const A=require("../studio/games/circuit-des-citernes/rules.js");
let document;
class Node{
  constructor(tag="div"){
    this.tag=tag;this.children=[];this.handlers={};this.attrs={};this.dataset={};
    this.hidden=false;this.tabIndex=0;this.textContent="";this._value="";
  }
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=nodes;this._value=nodes[0]?.value||"";}
  add(node){this.append(node);if(this.children.length===1)this._value=node.value;}
  set value(v){this._value=String(v);}get value(){return this._value;}
  get options(){return this.children;}
  setAttribute(n,v){this.attrs[n]=String(v);}
  addEventListener(n,f){this.handlers[n]=f;}
  focus(){document.activeElement=this;this.handlers.focus?.();}
  click(){this.focus();this.handlers.click?.();}
  contains(node){return this===node||this.children.some(c=>c.contains(node));}
  change(v){this.value=v;this.handlers.change?.();}
}
class Option extends Node{constructor(text,value){super("option");this.text=text;this.value=value;}}
const nodes=new Map(),get=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id);};
document={activeElement:null,handlers:{},getElementById:get,createElement:n=>new Node(n),addEventListener(n,f){this.handlers[n]=f;}};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/circuit-des-citernes/game.js"),"utf8"),
  {window:{CircuitDesCiternes:A},document,Option,Map,Set,Array,Math,Number,String,Boolean,Object});
const sg=get("valves"),tg=get("tanks"),select=get("scenario");
const valve=i=>sg.children[i],volumes=()=>tg.children.map(c=>Number(c.dataset.volume));
const key=key=>sg.handlers.keydown({key,preventDefault(){}});
const ctrlZ=()=>document.handlers.keydown({key:"z",ctrlKey:true,metaKey:false,preventDefault(){}});
assert.equal(select.options.length,8);
assert.deepEqual(volumes(),[0,3,5]);
assert.equal(get("remaining").textContent,"2 / 2");
assert.equal(get("water").textContent,"8 L");
assert.equal(valve(0).attrs["aria-disabled"],"true");
valve(0).click();assert.equal(get("remaining").textContent,"2 / 2");
assert.match(get("info").textContent,/A est vide/);
valve(1).focus();document.activeElement.click();
assert.equal(document.activeElement,valve(1));
assert.deepEqual(volumes(),[3,3,2]);
assert.equal(valve(1).dataset.from,"A");assert.equal(valve(1).dataset.to,"C");
assert.match(get("info").textContent,/Vanne 2 inversée/);
key("ArrowLeft");assert.equal(document.activeElement,valve(0));
document.activeElement.click();
assert.equal(document.activeElement,valve(0));
assert.deepEqual(volumes(),[0,6,2]);
assert.equal(get("result").dataset.state,"won");
assert.equal(valve(0).dataset.from,"B");assert.equal(valve(0).dataset.to,"A");
ctrlZ();assert.equal(document.activeElement,valve(0));
assert.equal(get("result").dataset.state,"playing");assert.deepEqual(volumes(),[3,3,2]);
assert.equal(valve(0).dataset.from,"A");assert.equal(valve(0).dataset.to,"B");
document.activeElement.click();assert.equal(get("result").dataset.state,"won");
get("next").click();assert.equal(select.value,"1");assert.equal(document.activeElement,select);
select.change("0");
valve(1).click();document.activeElement.click();
assert.deepEqual(volumes(),[0,3,5]);assert.equal(get("result").dataset.state,"lost");
get("undo").click();assert.equal(get("result").dataset.state,"playing");
assert.deepEqual(volumes(),[3,3,2]);assert.equal(valve(1).dataset.from,"A");
get("reset").click();assert.deepEqual(volumes(),[0,3,5]);
select.change("7");
assert.equal(tg.children.length,4);assert.equal(sg.children.length,6);
for(const i of [2,2,1,2,3,2,0,0,1]){
  const old=valve(i).dataset.from,next=valve(i).dataset.to;
  valve(i).click();assert.equal(document.activeElement,valve(i));
  assert.equal(valve(i).dataset.from,next);assert.equal(valve(i).dataset.to,old);
}
assert.equal(get("result").dataset.state,"won");assert.deepEqual(volumes(),[4,1,2,2]);
assert.equal(get("next").hidden,true);assert.equal(sg.children.filter(b=>b.tabIndex===0).length,1);
get("reset").click();assert.deepEqual(volumes(),[2,3,2,2]);
const css=fs.readFileSync(require.resolve("../studio/games/circuit-des-citernes/style.css"),"utf8");
assert(!/translate[XYZ]?\(/.test(css));
assert.match(css,/\.valve\{[^}]*min-width:44px;min-height:82px/);
assert.match(css,/#next\{grid-column:1\/-1/);
console.log("Citernes DOM : vannes bloquées, deux transferts clavier, inversion, focus, victoire/perte, Ctrl+Z, 4 citernes/6 vannes, reset OK.");
