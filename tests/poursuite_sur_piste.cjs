const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const root = __dirname+"/../studio/games/poursuite-sur-piste/";
const p = require(root+"rules.js");
const routes = ["21 11 10 10 10 10 11 00","21 10 10 10 11 11 10 01","21 10 10 10 01 11 10 10"];
for (const [level,route] of routes.entries()) {
  let s = p.start(level);
  for (const [pace,relay] of route.split(" ")) s = p.turn(s,+pace,+relay);
  assert.equal(s.result,"win");
  assert.equal(s.time,128);
  assert.equal(s.lap,8);
  assert.equal(p.turn(s,2,true),s);
}
const start = p.start();
assert.deepEqual(p.turn(start,1,true).team.map(r=>r.id),[1,2,3,0]);
assert.equal(start.team[0].energy,25);
let slow = start, fast = start;
for(let i=0;i<8;i++){
  slow = p.turn(slow,0,true);
  fast = p.turn(fast,2,false);
}
assert.equal(slow.result,"late");
assert.equal(fast.result,"drop");
const edge = {...start,lap:7,time:114,team:[4,2,1,0].map((energy,id)=>({energy,id}))};
assert.equal(p.turn(edge,0,false).result,"win");
assert.equal(p.turn(edge,0,false).team.length,3);
function element(){
  return {children:[],append(...items){this.children.push(...items)},
    replaceChildren(){this.children=[]},style:{},setAttribute(k,v){this[k]=v},
    getTotalLength:()=>740,getPointAtLength:x=>({x,y:0}),focus(){this.focused=true}};
}
const html = fs.readFileSync(root+"index.html","utf8");
const nodes = Object.fromEntries([...html.matchAll(/id="(\w+)"/g)].map(m=>[m[1],element()]));
const select = html.match(/<select id="level">([\s\S]*?)<\/select>/)[1];
const values = [...select.matchAll(/<option value="([^"]+)">/g)].map(m=>m[1]);
assert.deepEqual(values,["0","1","2"]);
nodes.level.value = values[0];
nodes.paces.children = [element(),element(),element()];
const context = vm.createContext({document:{getElementById:id=>nodes[id],createElement:element,createElementNS:element}});
for(const file of ["rules.js","game.js"]) vm.runInContext(fs.readFileSync(root+file,"utf8"),context);
assert.equal(nodes.clock.textContent,"0 s / 132 s");
nodes.relay.onclick();
assert.match(nodes.team.children[0].children[0].textContent,/Bao/);
nodes.relay.onclick();
assert.match(nodes.team.children[0].children[0].textContent,/Alix/);
nodes.level.value = values[2];
nodes.level.onchange();
for(const [a,b] of routes[2].split(" ")){
  if(+b) nodes.relay.onclick();
  nodes.paces.children[a].onclick();
}
assert.match(nodes.status.textContent,/Victoire/);
assert.ok(nodes.paces.children.every(b=>b.disabled));
assert.ok(nodes.reset.focused);
nodes.reset.onclick();
assert.equal(nodes.team.children.length,4);
assert.ok(nodes.paces.children.every(b=>!b.disabled));
console.log("Poursuite : logique et DOM simulé OK");
