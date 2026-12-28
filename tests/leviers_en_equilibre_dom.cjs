const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/leviers-en-equilibre/rules.js");
class El{
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
 setAttribute(k,v){this.attrs[k]=String(v);}
 addEventListener(k,f){this.handlers[k]=f;}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=[...nodes];}
 click(){if(!this.disabled){this.handlers.click?.();}}
 focus(){doc.activeElement=this;}
}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El());return by.get(id);};
const doc={getElementById:get,createElement:()=>new El(),addEventListener:(k,f)=>doc[k]=f};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/leviers-en-equilibre/game.js"),"utf8"),{document:doc,window:{LeverRules:R}});
const slot=(r,s)=>get("beams").children[r].children[1].children[s<2?s:s+1];
const mass=v=>get("stock").children[v-1];
function snapshot(){
 return get("beams").children.map((_,r)=>[0,1,2,3].map(s=>Number(slot(r,s).children[1].textContent)||0));
}
for(let i=0;i<R.LEVELS.length;i++){
 const l=R.LEVELS[i],sol=R.solve(l,1)[0];
 get("level").value=String(i);get("level").handlers.change();
 assert.deepEqual(snapshot(),R.fresh(l));assert(get("undo").disabled);assert(get("next").hidden);
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");
 const before=snapshot();get("hint").click();assert.deepEqual(snapshot(),before);
 const idx=l.fixed.flat().findIndex(v=>!v),r=Math.floor(idx/4),s=idx%4,v=sol[r][s];
 assert.equal(slot(r,s).children[1].textContent,"Vide");
 mass(v).click();assert.equal(mass(v).attrs["aria-pressed"],"true");
 slot(r,s).click();assert.equal(snapshot()[r][s],v);assert.equal(mass(v).disabled,true);
 let prevented=0;doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>true},preventDefault:()=>prevented++});
 assert.equal(prevented,0);assert.equal(snapshot()[r][s],v);
 doc.keydown({key:"z",ctrlKey:true,target:{closest:query=>query.includes("a[href]")?{}:null},preventDefault:()=>prevented++});
 assert.equal(prevented,0);assert.equal(snapshot()[r][s],v);
 doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault:()=>prevented++});
 assert.equal(prevented,1);assert.deepEqual(snapshot(),before);assert.equal(doc.activeElement,get("check"));
 for(let r=0;r<l.fixed.length;r++)for(let s=0;s<4;s++){
   if(l.fixed[r][s]){assert(slot(r,s).disabled);continue;}
   mass(sol[r][s]).click();slot(r,s).click();
 }
 assert.deepEqual(snapshot(),sol);
 get("check").click();assert.equal(get("info").dataset.outcome,"won");assert(get("check").disabled);
 assert(get("stock").children.every(b=>b.disabled));
 for(let r=0;r<l.fixed.length;r++)for(let s=0;s<4;s++)assert(slot(r,s).disabled);
 assert.equal(doc.activeElement,get(i===R.LEVELS.length-1?"reset":"next"));
 // Undo after victory makes the last weight available and enables verifying.
 if(i<R.LEVELS.length-1){
   doc.keydown({key:"z",ctrlKey:true,target:{closest:()=>null},preventDefault:()=>{}});
   assert.equal(doc.activeElement,get("check"),"hidden Suite must transfer focus");
 }else get("undo").click();
 assert(!get("check").disabled);assert(get("next").hidden);
 get("reset").click();assert.deepEqual(snapshot(),R.fresh(l));
}
console.log("Leviers : six niveaux, sélection/pose, indice non mutant, clavier, focus, victoire, undo et reset.");
