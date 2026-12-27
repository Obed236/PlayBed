"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const source=fs.readFileSync(path.join(__dirname,"../static/js/game-launch.js"),"utf8");
let created=0;
function setup({mode="entry",kind="",phase="",nav="navigate",hidden=false,reduced=false,ready="complete",storage=new Map(),storageDenied=false,referrer="https://local.invalid/room"}={}){
 const windowEvents={},documentEvents={},timers=new Map(),mediaEvents={};let id=0;
 class Node{
  constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.handlers={};this.textContent="";this.parent=null;created++;}
  append(...nodes){for(const node of nodes){node.parent=this;this.children.push(node);}}
  remove(){if(this.parent){this.parent.children=this.parent.children.filter(x=>x!==this);this.parent=null;}}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,f){this.handlers[k]=f;}
 }
 const body=new Node("body"),media={matches:reduced,addEventListener:(e,f)=>mediaEvents[e]=f};
 const document={body,referrer,currentScript:{dataset:{launchMode:mode,launchKind:kind,launchPhase:phase}},hidden,readyState:ready,
  createElement:tag=>new Node(tag),addEventListener:(e,f)=>documentEvents[e]=f};
 const window={matchMedia:()=>media,addEventListener:(e,f,opts)=>{windowEvents[e]={f,opts};}};
 const sessionStorage={getItem:k=>{if(storageDenied)throw Error("denied");return storage.get(k)||null;},
  setItem:(k,v)=>{if(storageDenied)throw Error("denied");storage.set(k,v);}};
 const performance={getEntriesByType:()=>[{type:nav}]};
 vm.runInNewContext(source,{document,window,sessionStorage,performance,URL,location:{origin:"https://local.invalid",pathname:"/room"},setTimeout:(f,ms)=>{assert.equal(ms,1150);timers.set(++id,f);return id;},clearTimeout:i=>timers.delete(i)});
 return {window,document,body,media,timers,storage,
  cards:()=>body.children.filter(x=>x.className==="pb-game-launch"),
  event:e=>windowEvents[e].f({preventDefault(){throw Error("input blocked");},stopPropagation(){throw Error("input blocked");}}),
  docEvent:e=>documentEvents[e]?.(),mediaEvent:()=>mediaEvents.change?.({matches:true}),
  timeout:()=>{for(const f of [...timers.values()])f();},
  options:windowEvents};
}
function assertCard(s){const c=s.cards();assert.equal(c.length,1);assert.equal(c[0].attrs["aria-hidden"],"true");assert.equal(c[0].attrs.inert,"");assert.equal(c[0].children[1].children[0].textContent,"PLAYBED");assert.equal(c[0].children[1].children[1].textContent,"STUDIO");}
for(const event of ["pointerdown","keydown","focusin","pagehide"]){const s=setup();assertCard(s);assert.equal(s.options[event].opts.passive,true);s.event(event);assert.equal(s.cards().length,0);assert.equal(s.timers.size,0);}
let s=setup();assertCard(s);s.timeout();assert.equal(s.cards().length,0);
s=setup();s.cards()[0].handlers.animationend();assert.equal(s.cards().length,0);
s=setup();s.document.hidden=true;s.docEvent("visibilitychange");assert.equal(s.cards().length,0);
s=setup();s.mediaEvent();assert.equal(s.cards().length,0);
for(const opts of [{nav:"reload"},{nav:"back_forward"},{hidden:true},{reduced:true}])assert.equal(setup(opts).cards().length,0);
s=setup({ready:"interactive"});assert.equal(s.cards().length,0);s.event("focusin");s.docEvent("DOMContentLoaded");assertCard(s);
s=setup({ready:"interactive"});s.event("pointerdown");s.docEvent("DOMContentLoaded");assert.equal(s.cards().length,0);
s=setup({mode:"room"});let phase=s.window.PlayBedLaunch.phase;
phase("waiting");assert.equal(s.cards().length,0);phase("playing");assertCard(s);s.timeout();phase("playing");assert.equal(s.cards().length,0);
phase("finished");assert.equal(s.cards().length,0);phase("playing");assertCard(s);s.event("pagehide");phase("playing");assert.equal(s.cards().length,0);
s=setup({mode:"room"});phase=s.window.PlayBedLaunch.phase;phase("playing");assert.equal(s.cards().length,0); // reconnect online
s=setup({mode:"room"});s.window.PlayBedLaunch.phase("playing",true);assertCard(s);
// The authorized creation HTML passes true once; a normal revisit passes
// false even when the previous match is active, while a genuine rematch works.
s=setup({mode:"room"});phase=s.window.PlayBedLaunch.phase;phase("playing",false);assert.equal(s.cards().length,0);
phase("finished",false);phase("playing",false);assertCard(s);

s=setup({mode:"room",nav:"reload"});s.window.PlayBedLaunch.phase("playing",true);assert.equal(s.cards().length,0);
s=setup({mode:"room",nav:"reload"});phase=s.window.PlayBedLaunch.phase;
phase("playing",false,true);assertCard(s);s.window.PlayBedLaunch.reset();assert.equal(s.cards().length,0);
phase("playing");assert.equal(s.cards().length,0);s.window.PlayBedLaunch.reset();phase("waiting");phase("playing");assertCard(s);
s=setup({mode:"room",hidden:true});phase=s.window.PlayBedLaunch.phase;phase("waiting");phase("playing");s.document.hidden=false;phase("playing");assert.equal(s.cards().length,0);
const storage=new Map();
for(const kind of ["av-local","av-room","imposteur"]){
 let a=setup({mode:"server-room",kind,phase:"waiting",storage});assert.equal(a.cards().length,0);
 a=setup({mode:"server-room",kind,phase:"playing",storage});assertCard(a);
 a=setup({mode:"server-room",kind,phase:"playing",storage});assert.equal(a.cards().length,0);
 a=setup({mode:"server-room",kind,phase:"finished",storage});assert.equal(a.cards().length,0);
 a=setup({mode:"server-room",kind,phase:"playing",storage,nav:"reload"});assertCard(a);
 a=setup({mode:"server-room",kind,phase:"playing",storage,nav:"reload"});assert.equal(a.cards().length,0);
}
assert.deepEqual([...storage.values()],["playing","playing","playing"]);
let roomStorage=new Map();
setup({mode:"server-room",kind:"av-room",phase:"waiting",storage:roomStorage});
s=setup({mode:"server-room",kind:"av-room",phase:"playing",nav:"reload",storage:roomStorage});assertCard(s);
s=setup({mode:"server-room",kind:"av-room",phase:"playing",nav:"reload",storage:roomStorage});assert.equal(s.cards().length,0);
setup({mode:"server-room",kind:"imposteur",phase:"waiting",storage:roomStorage});
s=setup({mode:"server-room",kind:"imposteur",phase:"playing",referrer:"https://local.invalid/other-room",storage:roomStorage});assert.equal(s.cards().length,0);

assert.equal(setup({mode:"server-room",kind:"av-local",phase:"playing",storageDenied:true}).cards().length,0);
console.log("Signature DOM : entrée, vrai départ salle, rejeu, absence de blocage/duplication, PRG, visibilité, BFCache et reduced motion vérifiés.");
