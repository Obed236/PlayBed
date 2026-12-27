"use strict";
// Actual game UI script with a deterministic rAF clock and focusable DOM model.
const assert=require("node:assert/strict");
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const folder=path.join(__dirname,"../studio/games/sablier-de-brume");
const R=require(path.join(folder,"rules.js"));
const source=fs.readFileSync(path.join(folder,"game.js"),"utf8");
function fixture(){
  let now=0,frame=null,focused=null;
  const ids=new Map(),eventHandlers={};
  class Node {
    constructor(id,tagName="DIV") {this.id=id;this.tagName=tagName;this.children=[];this.style={};this.dataset={};this.events={};this.attrs={};this.textContent="";this._disabled=false;this.classes=new Set();this.classList={toggle:(key,flag)=>flag?this.classes.add(key):this.classes.delete(key)};}
    append(...items){this.children.push(...items)}
    replaceChildren(...items){this.children=items}
    setAttribute(k,v){this.attrs[k]=v}
    addEventListener(k,f){this.events[k]=f}
    get disabled(){return this._disabled}
    set disabled(value){this._disabled=value;if(value&&focused===this)focused=body;}
    focus(){if(!this.disabled)focused=this}
    click(){if(!this.disabled)this.events.click?.()}
  }
  const body=new Node("body","BODY");focused=body;
  const doc={getElementById(id){if(!ids.has(id))ids.set(id,new Node(id,["action","reset","undo"].includes(id)?"BUTTON":"DIV"));return ids.get(id)},
    createElement(tag){return new Node(tag,tag.toUpperCase())},addEventListener(k,f){eventHandlers[k]=f},hidden:false,get activeElement(){return focused},body};
  vm.runInNewContext(source,{window:{Sabliers:R},document:doc,performance:{now:()=>now},requestAnimationFrame(fn){assert.equal(frame,null,"one RAF only");frame=fn;return 1},cancelAnimationFrame(){frame=null}});
  const get=id=>ids.get(id),valve=i=>get("cups").children[i].children[2],label=i=>get("cups").children[i].children[1];
  function elapsed(ms){while(ms>1e-8){const step=Math.min(ms,25);now+=step;ms-=step;if(frame){const f=frame;frame=null;f(now)}}}
  function key(key,target=doc.activeElement){let prevented=false;eventHandlers.keydown({key,code:key===" "?"Space":key,target,repeat:false,preventDefault(){prevented=true}});return prevented;}
  return {get,valve,label,doc,key,elapsed,focused:()=>focused,changeVisibility(value){doc.hidden=value;eventHandlers.visibilitychange()},pending:()=>Boolean(frame),external:new Node("rules","SUMMARY")};
}
{
  const f=fixture(),{get,valve,label}=f;const action=get("action"),reset=get("reset");
  action.click();valve(0).click();valve(0).focus();f.elapsed(4500);assert(get("veil").classes.has("on"));assert.equal(f.focused(),valve(0));assert(!valve(0).disabled);
  f.elapsed(1600);assert(!get("veil").classes.has("on"));reset.focus();f.elapsed(1500);
  assert.equal(action.textContent,"Manche suivante");assert.equal(f.focused(),reset,"keep external enabled focus at timeout");assert(!f.pending());
  action.click();action.click();valve(1).focus();f.elapsed(8000);assert.equal(f.focused(),action,"restore disabled valve focus at timeout");
  action.click();action.click();valve(2).focus();f.changeVisibility(true);assert.equal(f.focused(),action,"restore disabled valve on hidden cancellation");assert.equal(action.textContent,"Lancer la manche");assert(!f.pending());
  f.changeVisibility(false);action.click();f.external.focus();f.changeVisibility(true);assert.equal(f.focused(),f.external,"keep rules focus on hidden cancellation");f.changeVisibility(false);
  reset.focus();assert.equal(f.key(" ",reset),false,"native space on reset not intercepted");reset.click();assert.equal(get("round").textContent,"1 / 5");
  action.click();action.click();const undo=get("undo");undo.focus();assert.equal(f.key(" ",undo),false);undo.click();assert.equal(f.focused(),action,"restore disabled undo after last result");
  assert.equal(get("round").textContent,"1 / 5");assert.equal(get("score").textContent,"0 pts");
  // Drive the real UI to the precise high-boundary case; all actions legitimate.
  action.click();valve(0).click();valve(1).click();f.elapsed(56/R.DUAL_FLOW*1000);valve(1).click();valve(2).click();f.elapsed(8.008/R.DUAL_FLOW*1000);valve(0).click();f.elapsed((28-4.004)/R.SOLO_FLOW*1000);
  assert.equal(label(0).dataset.position,"above");assert.match(label(0).textContent,/32\n24 à 32\nTrop haut/);
  action.click();assert.match(get("info").textContent,/coupe 1 à 32 \(trop haut\)/);assert(!get("info").textContent.includes("bonus de 100"));assert(!f.pending());
}
{
  const f=fixture(),action=f.get("action");
  for(let i=0;i<5;i++){action.click();action.click();if(i<4)action.click()}
  assert.equal(f.get("result").dataset.state,"lost");assert.equal(action.textContent,"Rejouer");assert(!f.pending());
  action.click();assert.equal(f.get("score").textContent,"0 pts");assert.equal(action.textContent,"Lancer la manche");
}
console.log("Sabliers DOM: precision/status, fog, timeout, hidden cancellation, native space, undo and loss/replay OK");
