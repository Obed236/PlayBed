const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/binomes-du-calcul/rules.js");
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
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/binomes-du-calcul/game.js"),"utf8"),{document:doc,window:{BinomesRules:R}});
const slot=(kind,i)=>get("board").children[kind==="ops"?i:Math.floor(i/2)].children[kind==="ops"?1:i%2?2:0];
const pool=(kind,i)=>get(kind).children[i];
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 assert.equal(get("progress").textContent,"0 / "+l.targets.length);
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");
 pool("numbers",0).click();slot("ops",0).click();assert.equal(slot("ops",0).textContent,"?");
 slot("numbers",0).click();assert.equal(slot("numbers",0).textContent,String(l.numbers[0]));
 pool("numbers",0).click();slot("numbers",1).click();assert.equal(slot("numbers",0).textContent,"?");
 assert.equal(slot("numbers",1).textContent,String(l.numbers[0]));
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault(){}});
 assert.equal(slot("numbers",1).textContent,"?");assert.equal(slot("numbers",0).textContent,String(l.numbers[0]));
 get("reset").click();get("hint").click();assert.equal(slot("numbers",0).textContent,"?");assert.equal(slot("ops",0).textContent,"?");
 const goal=R.solve(l)[0];
 for(const kind of ["numbers","ops"])goal[kind].forEach((value,i)=>{pool(kind,value).click();slot(kind,i).click();});
 get("check").click();assert.equal(get("info").dataset.outcome,"won");assert(get("check").disabled);
 assert.equal(doc.activeElement,get(i===5?"reset":"next"));
 get("undo").click();assert(!get("check").disabled);
 get("reset").click();assert.equal(get("progress").textContent,"0 / "+l.targets.length);
}
console.log("Binômes DOM simulé : six victoires, jeton déplacé, refus, indice, clavier, focus, annulation et rejeu OK");
