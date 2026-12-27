"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const dir=path.join(__dirname,"../studio/games/cribbage");
const html=fs.readFileSync(path.join(dir,"index.html"),"utf8");
let focused=null;
class El{
  constructor(){this.textContent="";this.disabled=false;this.dataset={};this.attrs={};this.handlers={};this.value="";}
  addEventListener(n,f){this.handlers[n]=f;}
  setAttribute(n,v){this.attrs[n]=String(v);}
  click(){if(!this.disabled){this.focus();this.handlers.click?.();}}
  focus(){if(!this.disabled)focused=this;}
}
const ids=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new El()]));
const buttons=[...html.matchAll(/data-index="(\d+)"/g)].map(()=>new El());
ids.hand.querySelectorAll=()=>buttons;
ids.mode.value="solo";
let timerId=0,timers=new Map();
const body=new El(),document={body,getElementById:id=>ids[id],get activeElement(){return focused||body;}};
const sandbox=vm.createContext({document,window:{},setTimeout(fn){const id=++timerId;timers.set(id,fn);return id;},clearTimeout(id){timers.delete(id);},Math:Object.assign(Object.create(Math),{random:()=>.042})});
vm.runInContext(fs.readFileSync(path.join(dir,"rules.js"),"utf8"),sandbox);
let rawMatch;
sandbox.window.Cribbage={...sandbox.Cribbage,create(...args){rawMatch=sandbox.Cribbage.create(...args);return rawMatch;}};
vm.runInContext(fs.readFileSync(path.join(dir,"game.js"),"utf8"),sandbox);
const flush=()=>{let guard=0;while(timers.size&&guard++<12){const [id,fn]=timers.entries().next().value;timers.delete(id);fn();}assert.equal(timers.size,0);};
const enabled=()=>buttons.filter(b=>!b.disabled);
const hidden=()=>buttons.every(b=>b.disabled&&b.textContent==="Cachée"&&b.attrs["aria-label"]==="Carte non affichée");
const select=()=>{const [a,b]=enabled();assert(a&&b);a.click();assert.equal(ids.action.disabled,true);b.click();assert.equal(ids.action.disabled,false);};
assert.equal(focused,null);assert.equal(enabled().length,6);
buttons[0].focus();buttons[0].handlers.keydown({key:"ArrowRight",preventDefault(){}});assert.equal(focused,buttons[1]);
buttons[2].focus();buttons[2].handlers.keydown({key:"ArrowRight",preventDefault(){assert.fail("hors rangée");}});assert.equal(focused,buttons[2]);
select();ids.action.click();assert(hidden());ids.mode.focus();flush();assert.equal(focused,ids.mode);
assert.match(ids.status.textContent,/Pose une carte/);assert(enabled().length>0);
// Reset with a scheduled robot action must cancel it, never restore old match.
enabled()[0].click();assert(timers.size>0);ids.restart.click();flush();assert.equal(ids.round.textContent,"Manche 1");assert(notTerminal());
function notTerminal(){return !/gagne/.test(ids.status.textContent);}
ids.mode.value="duel";ids.mode.handlers.change();assert(hidden());assert.match(ids.status.textContent,/Joueur 1/);
ids.action.click();assert.equal(enabled().length,6);select();ids.action.click();assert(hidden());
ids.action.click();assert.equal(enabled().length,6);select();ids.action.click();assert(hidden());
let count=0,steps=0,seenHands=0;
while(notTerminal()&&steps++<600){
  if(/Afficher ma main/.test(ids.action.textContent)){assert(hidden());ids.action.click();seenHands++;continue;}
  if(/Donner 2 cartes/.test(ids.action.textContent)){select();ids.action.click();continue;}
  if(/Choisis une carte/.test(ids.action.textContent)){
    assert(enabled().length>0);const b=enabled()[0];b.click();
    continue;
  }
  if(/Compter/.test(ids.action.textContent)){ids.action.click();assert(ids.revealed.textContent.includes("coupe"));count++;continue;}
  if(/Manche suivante/.test(ids.action.textContent)){const dealer=ids.dealer0.textContent;ids.action.click();assert.notEqual(ids.dealer0.textContent,dealer);continue;}
  assert.fail(ids.action.textContent);
}
assert.match(ids.status.textContent,/Joueur [12] gagne/);assert(hidden());
assert(rawMatch.scores[rawMatch.winner]>121,"témoin naturel de dépassement");
assert.equal(ids["score"+rawMatch.winner].textContent,"121 / 121");
assert.equal(ids["score"+(1-rawMatch.winner)].textContent,rawMatch.scores[1-rawMatch.winner]+" / 121");
assert.equal(ids.action.textContent,"Revanche");assert(count>0&&seenHands>0);
const winner=ids.status.textContent;buttons[0].click();assert.equal(ids.status.textContent,winner);
ids.action.click();assert.equal(ids.score0.textContent,"0 / 121");assert.equal(ids.score1.textContent,"0 / 121");assert(hidden());
assert.equal(ids.round.textContent,"Manche 1");
console.log("Cribbage DOM: main cachée, vrai clavier, bot sans vol de focus, annulation timer, match complet, décompte et revanche.");
