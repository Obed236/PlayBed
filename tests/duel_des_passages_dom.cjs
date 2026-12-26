"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const base=path.join(__dirname,"../studio/games/duel-des-passages");
const R=require(path.join(base,"rules.js"));
// Minimal DOM model: dispatch the actual UI event handlers and use the real rules.
let focused;
class Element {
  constructor(){this.dataset={};this.children=[];this.handlers={};this.attrs={};this.value="0";}
  append(...children){this.children.push(...children);}
  add(child){this.append(child);}
  addEventListener(event,handler){this.handlers[event]=handler;}
  setAttribute(name,value){this.attrs[name]=value;}
  focus(){focused=this;this.handlers.focus?.();}
  click(){if(!this.disabled)this.handlers.click?.();}
  querySelectorAll(selector){const all=this.children.flatMap(c=>[c,...c.querySelectorAll(selector)]);return all.filter(c=>selector==="[data-player]"?Object.hasOwn(c.dataset,"player"):selector===".wall"?(c.className||"").split(" ").includes("wall"):false);}
}
const elements=new Map(), get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
get("mode").value="local";
const dirs=R.directions.map(dir=>Object.assign(new Element(),{dataset:{dir}}));
const document={getElementById:get,createElement:()=>new Element(),querySelectorAll:()=>dirs};
const context=vm.createContext({window:{Passages:R},document,Option:class extends Element {constructor(name,value){super();this.textContent=name;this.value=value;}},Math,setTimeout,clearTimeout});
vm.runInContext(fs.readFileSync(path.join(base,"game.js"),"utf8"),context);
const board=get("board"),round=get("round"),guidance=get("guidance"),result=get("result"),reset=get("reset");
const paths=[[[26,9,20,15,14,21,8,27,2,33],"draw"],[[26,2,20,8,14,14,8,20,2,26],"won"],[[33,9,27,15,21,21,15,27,9,33],"lost"]];
for(const [moves,status] of paths){
  get("scenario").handlers.change();
  assert.equal(round.textContent,"1 / 50");
  for(let i=0;i<moves.length;i++){
    const cell=board.children[moves[i]];
    assert.equal(cell.dataset.legal,"yes");cell.click();
    const expected=Math.min(50,i===moves.length-1?5:Math.floor((i+1)/2)+1);
    assert.equal(round.textContent,expected+" / 50");
  }
  assert.equal(result.dataset.state,status);
  assert.equal(guidance.textContent,"La manche est terminée. Rejoue pour une revanche.");
  assert.equal(focused,reset);
  assert.equal(get("move").disabled,true);assert.equal(get("barrier").disabled,true);
  const record=get("record").textContent;
  board.children[0].click();
  assert.equal(round.textContent,"5 / 50");assert.equal(get("record").textContent,record);
  reset.click();
  assert.equal(result.dataset.state,"playing");assert.equal(round.textContent,"1 / 50");
  assert.equal(guidance.textContent,"Choisis une case marquée pour avancer.");
}
console.log("Duel UI modèle DOM : 3 fins en 5 tours, guidage, verrouillage et revanche vérifiés.");
