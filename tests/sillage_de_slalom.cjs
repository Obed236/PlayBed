"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const K = vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../studio/games/sillage-de-slalom/rules.js"),"utf8")+";Kayak");
const paths=["DGDGGGGGGDDDGGGGGGG","GDGDDDDGDDDGDDGGGGGGGGGD","GDDDDDDDGGGGGGGGDGGGGGGDDDDGDGGGGGG"];
paths.forEach((path,level)=>{
  let state=K.start(level);
  for(const key of path) state=K.step(Object.freeze(state),key==="D"?1:-1);
  assert.equal(state.result,"Victoire");
  assert.equal(state.cost,path.length);
  assert.equal(state.count,K.courses[level].gates.length);
  assert.equal(K.step(state,1),state);
  state=K.start(level);
  for(let i=0;i<50;i++)state=K.step(state,-1);
  assert.match(state.result,/Budget/);
});
const go = values=>K.step({...K.start(),...values},1);
assert.equal(go({x:2,y:1,h:7}).count,1);
assert.equal(go({x:2,y:2,h:3}).count,0);
assert.equal(go({x:1,y:1,h:7}).cost,2);
assert.equal(go({x:1,y:1,h:7}).count,0);
assert.equal(go({x:3,y:1,h:1,turn:2}).count,1);
assert.equal(go({x:4,y:4,h:3,count:1}).count,2);
assert.equal(go({x:4,y:4,h:3,count:0}).count,0);
assert.equal(go({x:0,y:0,h:1}).cost,2);
assert.equal(go({x:3,y:5,h:7,count:2,cost:25}).result,"Victoire");
console.log("3 parcours, courant, sens, ordre, pénalités et fin vérifiés");

// Exercise the actual event handlers with a minimal DOM and drawing surface.
const source = name => fs.readFileSync(path.join(__dirname,"../studio/games/sillage-de-slalom",name),"utf8");
const html = source("index.html");
const element = () => ({focus(){document.activeElement=this;},addEventListener(key,fn){this[key]=fn;}});
const nodes = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],element()]));
const options = [...html.matchAll(/<option value="(\d+)"/g)].map(m=>m[1]);
assert.deepEqual(options,["0","1","2"]);
nodes.level.value=options[0];
const pen = {createLinearGradient(){return {addColorStop(){}};}};
for(const name of "fillRect beginPath arc fill fillText save translate rotate moveTo quadraticCurveTo stroke restore".split(" ")) pen[name]=()=>{};
const canvas={getContext:()=>pen,setAttribute(k,v){this[k]=v;}};
const document = {...element(),getElementById:id=>nodes[id],querySelector:()=>canvas};
vm.runInNewContext(source("rules.js")+"\n"+source("game.js"),{document});
for(const option of options){
  nodes.level.value=option;
  nodes.level.change();
  assert.match(canvas["aria-label"],/colonne 4, ligne 1, cap sud.*Porte 1/);
  const startScore=nodes.score.textContent;
  for(const target of [nodes.reset,nodes.level,element()]){
    document.keydown({target,key:"ArrowRight",preventDefault(){assert.fail();}});
  }
  assert.equal(nodes.score.textContent,startScore);
  nodes.left.focus();
  paths[option].split("").forEach((key,i)=>{
    const dir=key==="D"?"Right":"Left";
    if(i%2)document.keydown({target:nodes.left,key:"Arrow"+dir,preventDefault(){}});
    else nodes[dir.toLowerCase()].click();
  });
  assert.equal(document.activeElement,nodes.reset);
  assert.match(canvas["aria-label"],/Victoire/);
  assert.equal(nodes.info.textContent,"Victoire");
  assert.ok(nodes.left.disabled && nodes.right.disabled);
  nodes.reset.click();
  assert.ok(!nodes.left.disabled && !nodes.right.disabled);
}
console.log("DOM simulé : boutons, clavier, sélection et reprise OK");
