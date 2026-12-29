const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/empreintes-en-rotation/rules.js");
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
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/empreintes-en-rotation/game.js"),"utf8"),{document:doc,window:{EmpreintesRules:R}});
const board=()=>get("board").children.map(c=>c.dataset.marked==="true"?1:0);
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 assert.deepEqual(board(),l.pattern);assert(get("hint").disabled);assert(get("review").disabled);
 get("primary").click();assert.deepEqual(board(),R.fresh(l));assert.equal(doc.activeElement,get("board").children[0]);
 get("board").children[0].click();const draft=board();
 get("review").click();assert.deepEqual(board(),l.pattern);assert.equal(get("score").textContent,"Revues 1 · indices 0");
 get("primary").click();assert.deepEqual(board(),draft);
 get("hint").click();assert.deepEqual(board(),draft);assert.equal(get("score").textContent,"Revues 1 · indices 1");
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault(){}});assert.deepEqual(board(),R.fresh(l));
 get("primary").click();assert.equal(get("info").dataset.outcome,"invalid");
 const goal=R.target(l);goal.forEach((v,j)=>{if(v)get("board").children[j].click();});
 get("primary").click();assert.equal(get("info").dataset.outcome,"won");assert.deepEqual(board(),goal);
 assert.equal(doc.activeElement,get("primary"));assert(get("hint").disabled);
 get("primary").click();assert.equal(get("level").value,String(i<5?i+1:i));
 get("reset").click();assert.equal(get("score").textContent,"Revues 0 · indices 0");
}
console.log("Empreintes DOM simulé : six victoires, modèle masqué, reconstruction conservée, indice, focus et rejeu OK");
