const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/dominos-du-registre/rules.js");
class El {
 constructor(tagName="DIV"){this.tagName=tagName;this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";this.isContentEditable=false;}
 setAttribute(k,v){this.attrs[k]=String(v);} addEventListener(k,f){this.handlers[k]=f;} append(...nodes){this.children.push(...nodes);} replaceChildren(...nodes){this.children=[...nodes];} click(){if(!this.disabled){this.focus();this.handlers.click?.();}} focus(){doc.activeElement=this;}
}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El(id==="level"?"SELECT":"BUTTON"));return by.get(id);};
const doc={getElementById:get,createElement:t=>new El(t.toUpperCase()),addEventListener:(k,f)=>doc[k]=f};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/dominos-du-registre/game.js"),"utf8"),{document:doc,DominosRules:R});
const cells=()=>get("board").children;
const progress=()=>get("progress").textContent;
function key(target,other={}){let p=false;doc.keydown({key:"z",ctrlKey:true,target,preventDefault(){p=true;},...other});return p;}
let checks=0;
for(const [i,l] of R.levels.entries()){
 assert.equal(get("level").value,String(i)); const solution=R.solve(l)[0]; const initial=progress();
 get("check").click();assert.equal(get("info").dataset.outcome,"invalid");assert.equal(progress(),initial);
 assert(!key(get("check")));get("hint").click();assert.equal(progress(),initial);
 const first=solution[0];cells()[first[0]].click();assert.equal(cells()[first[0]].attrs["aria-pressed"],"true");assert.equal(doc.activeElement,cells()[first[0]]);
 cells()[first[1]].click();assert.equal(cells()[first[0]].dataset.paired,"true");assert.equal(doc.activeElement,cells()[first[1]]);
 const after=progress();assert(!key(get("level")));assert(!key(cells()[first[1]],{shiftKey:true}));assert(!key(cells()[first[1]],{altKey:true}));assert.equal(progress(),after);
 assert(key(cells()[first[1]]));assert.equal(progress(),initial);assert.equal(doc.activeElement,cells()[first[1]]);
 function playPair(p){cells()[p[0]].click();cells()[p[1]].click();}
 solution.forEach(playPair);const completed=progress();get("hint").click();assert.equal(progress(),completed);
 get("check").click();assert.equal(get("info").dataset.outcome,"won");const victory=get(i===5?"reset":"next");assert.equal(doc.activeElement,victory);assert(key(victory));assert.equal(get("next").hidden,true);assert.equal(get("check").disabled,false);assert.equal(doc.activeElement,get("check"));assert.notEqual(progress(),completed);
 playPair(solution.at(-1));
 assert.equal(progress(),completed);get("check").click();assert.equal(get("info").dataset.outcome,"won");assert.equal(doc.activeElement,victory);
 if(i<5){get("next").click();assert.equal(doc.activeElement,get("level"));assert.equal(get("level").value,String(i+1));assert(progress().startsWith("0 /"));}
 else{get("reset").click();assert.equal(doc.activeElement,get("level"));assert(progress().startsWith("0 /"));}
 checks++;
}
console.log("DOM simulé : "+checks+" victoires/annulations avec focus, re-victoires, Suite et rejeu final ; raccourcis filtrés");
