"use strict";
// Actual production event handlers in an offline DOM model; browser
// geometry and trusted input are covered by the separate sandboxed suite.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const A=require("../studio/games/depeches-codees/rules.js");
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
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/depeches-codees/game.js"),"utf8"),
  {window:{DepechesCodees:A},document,Option,Map,Set,Array,Math,Number,String,Boolean,Object});
const sg=get("symbols"),lg=get("letters"),select=get("scenario");
const sym=s=>sg.children.find(b=>b.dataset.symbol===s),letter=l=>lg.children.find(b=>b.dataset.letter===l);
const key=(host,key)=>host.handlers.keydown({key,preventDefault(){}});
const ctrlZ=()=>document.handlers.keydown({key:"z",ctrlKey:true,metaKey:false,preventDefault(){}});
const selected=()=>sg.children.find(b=>b.attrs["aria-pressed"]==="true");
const read=b=>b?.children[1]?.textContent;
const flat=node=>[node,...node.children.flatMap(flat)];
function choose(s,l){sym(s).click();letter(l).click();}
assert.equal(select.options.length,8);
assert.equal(get("filled").textContent,"1 / 5");
assert.equal(get("validate").attrs["aria-disabled"],"true");
let level=A.levels[0],editable=level.symbols.filter(s=>!Object.hasOwn(level.givens,s));
let first=selected().dataset.symbol;
selected().click();
assert(lg.contains(document.activeElement));
key(lg,level.solution[first].toLowerCase());
assert.equal(read(sym(first)),level.solution[first]);
assert(sg.contains(document.activeElement));
let second=document.activeElement.dataset.symbol;
document.activeElement.click();
key(lg,level.solution[second].toLowerCase());
assert.equal(read(sym(second)),level.solution[second]);
assert.equal(get("filled").textContent,"3 / 5");
ctrlZ();
assert.equal(read(sym(second)),"?");
assert.equal(document.activeElement,sym(second));
document.activeElement.click();
const givenLetter=Object.values(level.givens)[0];
letter(givenLetter).click();
assert.match(get("info").textContent,/déjà prise/);
assert.equal(read(sym(second)),"?");
get("reset").click();
// Selecting an already filled sign before the hint cannot reveal whether
// that filled choice was right. Both maps reveal the same empty sign.
choose(editable[0],level.solution[editable[0]]);
sym(editable[0]).click();get("hint").click();
assert.equal(sym(editable[1]).dataset.locked,"yes");
const revealed=read(sym(editable[1]));
assert.equal(sym(editable[0]).dataset.locked,"no");
get("reset").click();
choose(editable[0],level.solution[editable[1]]);
sym(editable[0]).click();get("hint").click();
assert.equal(sym(editable[1]).dataset.locked,"yes");
assert.equal(read(sym(editable[1])),revealed);
assert.equal(read(sym(editable[0])),"?");
get("reset").click();
choose(editable[1],level.solution[editable[0]]);
sym(editable[0]).click();get("hint").click();
assert.equal(read(sym(editable[0])),level.solution[editable[0]]);
assert.equal(sym(editable[0]).dataset.locked,"yes");
assert.equal(read(sym(editable[1])),"?");
assert.match(get("info").textContent,/libéré/);
assert.equal(get("hint").textContent,"Indice (0)");
get("undo").click();
assert.equal(read(sym(editable[1])),level.solution[editable[0]]);
assert.equal(read(sym(editable[0])),"?");
assert.equal(get("hint").textContent,"Indice (0)");
get("reset").click();
// No forced focus between successive cipher/letter actions after the first.
selected().focus();
while(get("validate").attrs["aria-disabled"]==="true"){
  const s=document.activeElement.dataset.symbol;
  assert(s);document.activeElement.click();
  key(lg,level.solution[s].toLowerCase());
}
assert.equal(document.activeElement,get("validate"));
assert.equal(get("hint").attrs["aria-disabled"],"true");
assert.equal(flat(get("messages")).filter(n=>n.className==="glyph"&&n.dataset.known==="no").length,0);
get("validate").click();assert.equal(get("result").dataset.state,"won");
const notice=get("info").textContent;
get("validate").click();assert.equal(get("info").textContent,notice);
get("next").click();assert.equal(select.value,"1");assert.equal(document.activeElement,select);
select.change("7");level=A.levels[7];
assert.equal(get("filled").textContent,"0 / 16");
assert.equal(flat(get("bank")).filter(n=>n.tag==="span").length,level.bank.length);
const start=selected();start.focus();key(sg,"ArrowRight");
assert.notEqual(document.activeElement,start);
assert.equal(sg.children.filter(b=>b.tabIndex===0).length,1);
assert.equal(lg.children.filter(b=>b.tabIndex===0).length,1);
assert.equal(get("undo").attrs["aria-disabled"],"true");
const css=fs.readFileSync(require.resolve("../studio/games/depeches-codees/style.css"),"utf8");
assert(!/translate[XYZ]?\(/.test(css));
assert.match(css,/grid-template-columns:repeat\(6,minmax\(44px,1fr\)\)/);
console.log("Dépêches DOM : focus continu, deux actions clavier successives, collision, indice/undo, propagation, victoire et niveau suivant OK.");
