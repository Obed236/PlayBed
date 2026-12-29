const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/rubans-retournes/rules.js");
class El{
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
 setAttribute(k,v){this.attrs[k]=String(v);}
 addEventListener(k,f){this.handlers[k]=f;}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=[...nodes];}
 click(){if(!this.disabled)this.handlers.click?.();}
 focus(){doc.activeElement=this;}
}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El());return by.get(id);};
const doc={getElementById:get,createElement:()=>new El(),addEventListener:(k,f)=>doc[k]=f};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/rubans-retournes/game.js"),"utf8"),{document:doc,window:{RubansRules:R}});
const board=()=>get("board").children.map(c=>Number(c.children[0].textContent)*(c.dataset.front==="true"?1:-1));
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 assert.deepEqual(board(),l.start);assert(get("undo").disabled);assert.equal(get("score").textContent,"0 · minimum "+l.optimum);
 get("board").children[1].click();assert.equal(get("board").children[1].attrs["aria-pressed"],"true");
 get("flip").click();assert.deepEqual(board(),R.flip(l.start,2));assert.equal(get("score").textContent,"1 · minimum "+l.optimum);
 let prevented=0;doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>({})},preventDefault:()=>prevented++});assert.equal(prevented,0);
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault:()=>prevented++});assert.equal(prevented,1);
 assert.deepEqual(board(),l.start);assert.equal(get("score").textContent,"0 · minimum "+l.optimum);
 for(let j=0;j<l.optimum;j++){
  const before=board(),score=get("score").textContent;get("hint").click();
  assert.deepEqual(board(),before);assert.equal(get("score").textContent,score);
  const selected=get("board").children.findIndex(c=>c.attrs["aria-pressed"]==="true")+1;
  assert.equal(R.distance(R.flip(before,selected)),R.distance(before)-1);
  get("flip").click();
 }
 assert(R.won(board()));assert.equal(get("info").dataset.outcome,"won");assert(get("flip").disabled);
 assert.equal(doc.activeElement,get(i===5?"reset":"next"));assert.equal(get("score").textContent,l.optimum+" · minimum "+l.optimum);
 get("undo").click();assert(!R.won(board()));assert(!get("flip").disabled);
 get("hint").click();get("flip").click();assert(R.won(board()));
 get("reset").click();assert.deepEqual(board(),l.start);
}
console.log("Rubans DOM simulé : six victoires, indice, clavier, focus, annulation et rejeu OK");
