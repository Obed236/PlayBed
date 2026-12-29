const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/la-barque-des-gardiens/rules.js");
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
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/la-barque-des-gardiens/game.js"),"utf8"),{document:doc,window:{BarqueRules:R}});
const shoreMask=side=>get(side).children.reduce((m,b)=>m|(1<<Number(b.dataset.item)),0);
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 assert.equal(shoreMask("right"),0);assert.equal(shoreMask("left"),l.all);assert(get("undo").disabled);
 get("cross").click();assert.equal(get("info").dataset.outcome,"invalid");assert.equal(shoreMask("right"),0);
 let state=R.fresh();get("hint").click();const h=R.hint(l,state);
 assert.equal(shoreMask("right"),0);
 const selected=get("left").children.filter(c=>c.attrs["aria-pressed"]==="true").reduce((m,b)=>m|(1<<Number(b.dataset.item)),0);
 assert.equal(selected,h);get("cross").click();assert.equal(shoreMask("right"),R.proposed(l,state,h).next.right);
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault(){}});assert.equal(shoreMask("right"),0);
 get("reset").click();state=R.fresh();
 for(let step=0;step<l.optimum;step++){
  get("hint").click();const move=R.hint(l,state);get("cross").click();state=R.proposed(l,state,move).next;
  assert.equal(shoreMask("right"),state.right);
 }
 assert(R.won(l,state));assert.equal(get("info").dataset.outcome,"won");assert(get("cross").disabled);
 assert.equal(doc.activeElement,get(i===5?"reset":"next"));
 get("undo").click();assert(!get("cross").disabled);assert.notEqual(shoreMask("right"),l.all);
 get("reset").click();assert.equal(shoreMask("right"),0);
}
console.log("Barque DOM simulé : six victoires, refus sans coup, indice, clavier, focus, annulation et rejeu OK");
