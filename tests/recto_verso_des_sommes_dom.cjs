const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/recto-verso-des-sommes/rules.js");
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
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/recto-verso-des-sommes/game.js"),"utf8"),{document:doc,window:{RectoRules:R}});
const card=i=>get("board").children.find(e=>e.dataset.index===i);
const mask=l=>l.cards.reduce((m,_,i)=>m|(Number(card(i).dataset.face)<<i),0);
for(const [i,l] of R.LEVELS.entries()){
 get("level").value=String(i);get("level").handlers.change();
 const start=R.fresh(l),answer=R.solve(l,1)[0];assert.equal(mask(l),start);assert(get("undo").disabled);
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");
 get("hint").click();assert.equal(mask(l),start);
 const first=R.hint(l,start).index;card(first).click();const changed=mask(l);assert.notEqual(changed,start);
 let prevented=0;doc.keydown({key:"z",ctrlKey:true,target:{closest:q=>q.includes("a[href]")?{}:null},preventDefault:()=>prevented++});
 assert.equal(mask(l),changed);assert.equal(prevented,0);
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault:()=>prevented++});
 assert.equal(mask(l),start);assert.equal(doc.activeElement,get("check"));assert.equal(prevented,1);
 for(let j=0;j<l.cards.length;j++){
  if(R.locked(l,j)){assert(card(j).disabled);continue;}
  if(R.face(mask(l),j)!==R.face(answer,j))card(j).click();
 }
 assert.equal(mask(l),answer);
 get("check").click();assert.equal(get("info").dataset.outcome,"won");assert(get("check").disabled);
 for(let j=0;j<l.cards.length;j++)assert(card(j).disabled);
 assert.equal(doc.activeElement,get(i===5?"reset":"next"));
 if(i<5)doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault(){}});
 else get("undo").click();
 assert(!get("check").disabled);assert(get("next").hidden);
 if(i<5)assert.equal(doc.activeElement,get("check"));
 get("reset").click();assert.equal(mask(l),start);
}
console.log("Recto-verso : six victoires, indice, clavier, focus, verrouillage, annulation et reset.");
