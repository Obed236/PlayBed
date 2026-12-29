const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/galaxies-symetriques/rules.js");
class El {
 constructor(tagName="DIV"){this.tagName=tagName;this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";this.isContentEditable=false;}
 setAttribute(k,v){this.attrs[k]=String(v);} addEventListener(k,f){this.handlers[k]=f;} append(...nodes){this.children.push(...nodes);} replaceChildren(...nodes){this.children=[...nodes];} click(){if(!this.disabled){this.focus();this.handlers.click?.();}} focus(){doc.activeElement=this;}
}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El(id==="level"?"SELECT":"BUTTON"));return by.get(id);};
const doc={getElementById:get,createElement:t=>new El(t.toUpperCase()),addEventListener:(k,f)=>doc[k]=f};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/galaxies-symetriques/game.js"),"utf8"),{document:doc,GalaxiesRules:R});
const cells=()=>get("board").children.filter(x=>x.dataset.index!==undefined);
const progress=()=>get("progress").textContent;
function key(target,other={}){let p=false;doc.keydown({key:"z",ctrlKey:true,target,preventDefault(){p=true;},...other});return p;}
let checks=0;
for(const [i,l] of R.levels.entries()){
 assert.equal(get("level").value,String(i)); const solution=R.solve(l,R.fresh(l))[0];const initial=progress();const start=R.fresh(l);
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");assert.equal(progress(),initial);
 assert(!key(get("check")));get("hint").click();assert.equal(progress(),initial);
 const first=start.indexOf(-1);let last=-1;
 const apply=(at)=>{get("legend").children[solution[at]].click();cells()[at].click();last=at;};
 apply(first);assert.equal(cells()[first].dataset.region,String(solution[first]));assert.equal(doc.activeElement,cells()[first]);
 const after=progress();assert(!key(get("level")));assert(!key(cells()[first],{shiftKey:true}));assert(!key(cells()[first],{altKey:true}));assert.equal(progress(),after);
 assert(key(cells()[first]));assert.equal(cells()[first].dataset.region,"none");assert.equal(doc.activeElement,cells()[first]);
 for(let a=0;a<start.length;a++)if(cells()[a].dataset.region==="none")apply(a);
 const placed=cells().map(b=>Number(b.dataset.region));assert.deepEqual(placed,solution);
 const completed=progress();get("hint").click();assert.equal(progress(),completed);
 get("check").click();assert.equal(get("info").dataset.outcome,"won");const victory=get(i===5?"reset":"next");assert.equal(doc.activeElement,victory);assert(key(victory));assert.equal(get("next").hidden,true);assert.equal(get("check").disabled,false);assert.equal(doc.activeElement,get("check"));assert.notEqual(progress(),completed);
 apply(last);
 assert.equal(progress(),completed);get("check").click();assert.equal(get("info").dataset.outcome,"won");assert.equal(doc.activeElement,victory);
 if(i<5){get("next").click();assert.equal(doc.activeElement,get("level"));assert.equal(get("level").value,String(i+1));}
 else{get("reset").click();assert.equal(doc.activeElement,get("level"));}
 assert.deepEqual(cells().map(b=>b.dataset.region==="none"?-1:Number(b.dataset.region)),R.fresh(R.levels[Math.min(i+1,5)]));
 checks++;
}
console.log("DOM simulé : "+checks+" victoires/annulations avec focus, re-victoires, Suite et rejeu final ; raccourcis filtrés");
