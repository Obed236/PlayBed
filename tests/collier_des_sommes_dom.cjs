const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/collier-des-sommes/rules.js");
class El{constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
 setAttribute(k,v){this.attrs[k]=String(v);}addEventListener(k,f){this.handlers[k]=f;}append(...nodes){this.children.push(...nodes);}replaceChildren(...nodes){this.children=[...nodes];}click(){if(!this.disabled)this.handlers.click?.();}focus(){doc.activeElement=this;}}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El());return by.get(id);};
const doc={getElementById:get,createElement:()=>new El(),addEventListener:(k,f)=>doc[k]=f};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/collier-des-sommes/game.js"),"utf8"),{document:doc,window:{CollierRules:R}});
const slot=j=>get("board").children[j].children[1],token=t=>get("pool").children.find(b=>Number(b.dataset.token)===t);
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 assert(slot(0).disabled);assert.equal(slot(0).textContent,String(l.anchor));
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");assert.equal(get("score").textContent,"0 / "+l.tokens.length);
 get("hint").click();assert.equal(slot(1).textContent,"?");
 let state=R.fresh(l);let h=R.hint(l,state);token(h.token).click();slot(1).click();assert.equal(slot(1).textContent,String(h.token));
 token(h.token).click();slot(2).click();assert.equal(slot(1).textContent,"?");assert.equal(slot(2).textContent,String(h.token));
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault(){}});assert.equal(slot(1).textContent,String(h.token));
 get("reset").click();state=R.fresh(l);
 for(let j=1;j<state.length;j++){h=R.hint(l,state);token(h.token).click();slot(j).click();state=R.move(l,state,j,h.token);assert.equal(slot(j).textContent,String(state[j]));}
 get("check").click();assert.equal(get("info").dataset.outcome,"won");assert.equal(get("score").textContent,l.tokens.length+" / "+l.tokens.length);assert.equal(doc.activeElement,get(i===5?"reset":"next"));
 get("undo").click();assert(!get("check").disabled);assert.equal(slot(state.length-1).textContent,"?");
 get("reset").click();assert.equal(slot(1).textContent,"?");
}
console.log("Collier DOM simulé : six victoires, refus, déplacement, annulation et reset");
