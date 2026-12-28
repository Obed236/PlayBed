const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/phares-en-veille/rules.js");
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
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/phares-en-veille/game.js"),"utf8"),{document:doc,window:{PhareRules:R}});
const cell=i=>get("board").children[i];
const lamps=l=>l.opens.reduce((m,c,i)=>m|(cell(c).dataset.lamp==="true"?1<<i:0),0);
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 const sol=R.solve(l)[0];assert.equal(lamps(l),0);assert(get("undo").disabled);
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");
 get("hint").click();assert.equal(lamps(l),0);
 const start=l.opens[0];cell(start).click();assert.equal(cell(start).dataset.lamp,"true");
 cell(start).click();assert.equal(cell(start).dataset.mark,"true");assert.equal(lamps(l),0);
 cell(start).click();assert.equal(cell(start).dataset.mark,"false");
 let prevented=0;doc.keydown({key:"z",ctrlKey:true,target:{closest:q=>q.includes("a[href]")?{}:null},preventDefault:()=>prevented++});assert.equal(prevented,0);
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault:()=>prevented++});assert.equal(prevented,1);assert.equal(cell(start).dataset.mark,"true");
 get("reset").click();
 for(let j=0;j<l.opens.length;j++)if(sol&(1<<j))cell(l.opens[j]).click();
 assert.equal(lamps(l),sol);assert.equal(get("progress").textContent,l.opens.length+" / "+l.opens.length);
 get("check").click();assert.equal(get("info").dataset.outcome,"won");assert(get("check").disabled);
 assert(l.opens.every(c=>cell(c).disabled));assert.equal(doc.activeElement,get(i===5?"reset":"next"));
 if(i<5)doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault(){}});else get("undo").click();
 assert(!get("check").disabled);assert(get("next").hidden);if(i<5)assert.equal(doc.activeElement,get("check"));
 get("reset").click();assert.equal(lamps(l),0);
}
console.log("Phares : six victoires, cycle, indice inerte, focus terminal, annulation et reset.");
