"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const root=path.join(__dirname,"../studio/games/archipel-des-lagunes");
let active;
class Element {
  children=[];attrs={};selectedIndex=0;
  add(a){this.children.push(a)} append(a){this.children.push(a)} replaceChildren(){this.children=[]}
  setAttribute(n,v){this.attrs[n]=v}
  focus(){assert(!this.disabled);active=this;this.onfocus?.()}
}
const ids=Object.fromEntries([...fs.readFileSync(path.join(root,"index.html"),"utf8").matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
const context=vm.createContext({document:{getElementById:id=>ids[id],createElement:()=>new Element()},Option:Element});
for(const f of ["rules.js","game.js"])vm.runInContext(fs.readFileSync(path.join(root,f),"utf8"),context);
const {LEVELS,isClue}=require(path.join(root,"rules.js"));
const {board,level,undo,restart,next,hint,status}=ids;
const key=(b,k)=>b.onkeydown({key:k,preventDefault(){}});
const click=b=>{b.focus();b.onclick()};
for(const [k,g] of LEVELS.entries()){
  assert.equal(level.selectedIndex,k);assert.equal(board.children.length,g.n*g.n);
  const b=board.children, first=b.findIndex((_,i)=>!isClue(g,i));
  assert.equal(b.filter(x=>x.tabIndex===0).length,1);assert(undo.disabled&&next.disabled);
  b[first].focus();const oldFocus=active;key(active,"ArrowRight");
  assert.equal(active,first%g.n===g.n-1?oldFocus:b[first+1]);
  const clue=Number(Object.keys(g.clues)[0]); key(b[clue],"m");assert.match(b[clue].className,/clue/);assert(undo.disabled);
  click(b[first]);assert.match(b[first].className,/terre/);assert(!undo.disabled);
  click(b[first]);assert.match(b[first].className,/mer/);assert.equal(active,b[first]);
  undo.onclick();assert.match(b[first].className,/terre/);assert.equal(active,b[first]);
  key(b[first],"Delete");assert.equal(b[first].className,"vide");
  restart.onclick();b[first].onclick();assert.equal(board.children[first].className,"vide");
  const fresh=board.children;
  for(let i=0;i<fresh.length;i++){
    if(isClue(g,i))continue;
    hint.onclick();assert.match(status.textContent,/Indice :/);assert.equal(active,fresh[i]);assert.match(fresh[i].className,/vide indicated/);
    const value=g.land.includes(i)?"i":"m";key(fresh[i],value);
  }
  assert.equal(status.textContent,"Archipel réussi !");
  assert(fresh.every(x=>x.disabled));assert(undo.disabled&&hint.disabled);
  assert.equal(active,k===5?restart:next);
  const terminal=fresh.map(x=>x.className); key(fresh[first],"Delete");undo.onclick();hint.onclick();fresh[first].onclick();
  assert.deepEqual(fresh.map(x=>x.className),terminal);
  next.onclick();
}
assert.equal(level.selectedIndex,5);restart.onclick();assert(!board.children[2].disabled);assert.match(status.textContent,/Complète/);
console.log("DOM : six victoires, focus, clavier, tactile, annulation, reprise et terminal.");
