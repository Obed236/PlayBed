const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/telegraphe-des-lucioles/rules.js");
class El {
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
 setAttribute(k,v){this.attrs[k]=String(v);}addEventListener(k,f){this.handlers[k]=f;}append(...nodes){this.children.push(...nodes);}replaceChildren(...nodes){this.children=[...nodes];}click(){if(!this.disabled)this.handlers.click?.();}focus(){doc.activeElement=this;}
}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El());return by.get(id);};
const doc={getElementById:get,createElement:()=>new El(),addEventListener:(k,f)=>doc[k]=f};
const source=process.argv[2]||require.resolve("../studio/games/telegraphe-des-lucioles/game.js");
vm.runInNewContext(fs.readFileSync(source,"utf8"),{document:doc,window:{TelegrapheRules:R}});
const controls=()=>get("inputs").children;
const current=()=>controls().map(b=>Number(b.attrs["aria-pressed"]==="true"));
for(const [i,l] of R.LEVELS.entries()){
 assert.equal(get("level").value,String(i));
 const solution=R.solve(l)[0];
 solution.forEach((v,j)=>{if(v)controls()[j].click();});
 get("check").click();assert.equal(get("info").dataset.outcome,"won");assert.deepEqual(current(),solution);
 const victoryFocus=get(i===R.LEVELS.length-1?"reset":"next");
 assert.equal(doc.activeElement,victoryFocus);
 let prevented=false;
 doc.keydown({key:"z",ctrlKey:true,target:victoryFocus,preventDefault(){prevented=true;}});
 assert(prevented);assert.equal(get("next").hidden,true);assert.equal(get("check").disabled,false);
 assert.equal(doc.activeElement,get("check"),"focus restored from victory on level "+(i+1));
 const j=solution.lastIndexOf(1);assert.equal(current()[j],0);assert(!R.evaluate(l,current()).won);
 controls()[j].click();get("check").click();assert.equal(get("info").dataset.outcome,"won");assert.equal(doc.activeElement,victoryFocus);
 if(i<R.LEVELS.length-1){get("next").click();assert.equal(doc.activeElement,get("level"));assert.deepEqual(current(),R.fresh(R.LEVELS[i+1]));}
 else{get("reset").click();assert.deepEqual(current(),R.fresh(l));}
}
console.log("Télégraphe DOM simulé : six victoires, six annulations avec restitution focus, six re-victoires et progression OK");
