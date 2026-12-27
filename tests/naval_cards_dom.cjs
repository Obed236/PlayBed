"use strict";
// Real client handlers exercised with deterministic local responses.
// Browser focus/geometry is tested separately with the sandboxed suite.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const script=fs.readFileSync(require.resolve("../static/js/naval-cards.js"),"utf8");
class Node{
 constructor(tag="div"){this.tag=tag;this.children=[];this.handlers={};this.dataset={};this.hidden=false;this.disabled=false;this.textContent="";this.value="";this.classList={toggle(){}}}
 addEventListener(n,f){this.handlers[n]=f}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(){}
 click(){if(this.onclick)this.onclick();else this.handlers.click?.()}
}
const code="a".repeat(32);
const base={game:"huit-americain",mode:"local",phase:"play",turn:0,winner:null,wins:[0,0],revision:1,last:null,capacity:2,code,seat:0,players:["Faux A","Faux B"],hand:[7,1],hand_seat:0,counts:[2,1],top:0,suit:0,deck_count:48,legal:[7,1]};
const next={...base,turn:1,revision:2,last:{seat:0,result:"pioche"},hand:[13],hand_seat:1,counts:[3,1],deck_count:47,legal:[13]};
const end={...next,phase:"end",winner:1,wins:[0,1],revision:3,last:{seat:1,result:"joue"},hand:[],counts:[3,0],top:13,suit:1,legal:[]};
const fresh={...base,revision:4,wins:[0,1]};
const flush=async()=>{for(let i=0;i<35;i++)await Promise.resolve()};
function harness({game="huit-americain",resume="",search="",initial=[]}={}){
 const nodes=new Map(),get=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)};
 const root=new Node(),mode=new Node("button"),back=new Node("button");
 root.dataset={ncGame:game,endpoint:"/api/naval-cards/"+game,token:"fake",resume};mode.dataset.mode="local";
 root.querySelectorAll=s=>s==="[data-mode]"?[mode]:s==="[data-back]"?[back]:[];
 const document={hidden:false,querySelector:()=>root,getElementById:id=>game==="bataille-navale"&&id==="nc-cap"?null:get(id),createElement:n=>new Node(n)};
 if(game==="huit-americain"){
  const input=get("nc-cap");input.value="3";
  Object.defineProperty(input,"valueAsNumber",{get(){return input.value===""?NaN:Number(input.value)}});
  input.reportValidity=()=>Number.isInteger(input.valueAsNumber)&&input.valueAsNumber>=2&&input.valueAsNumber<=4;
 }
 for(const id of ["nc-choose","nc-handoff","nc-resume","nc-game","nc-lobby"])get(id).hidden=true;
 const calls=[],queue=[...initial];let poll;
 const fetch=async(url,options)=>{
  const request=options.body?JSON.parse(options.body):null;calls.push(request);
  const item=queue.shift();if(!item)throw Error("unexpected local request "+JSON.stringify(request));
  return {ok:item.status===200,status:item.status,json:async()=>item.body};
 };
 vm.runInNewContext(script,{document,window:{},fetch,
  location:{search,pathname:"/arcade/naval-cards/"+game,origin:"http://127.0.0.1"},
  URL,URLSearchParams,navigator:{},setInterval:handler=>{poll=handler;return 1}});
 return {get,mode,back,calls,queue,poll:()=>poll()};
}
const success=body=>({status:200,body});
(async()=>{
 // Number input must gate create, forwarding exact integer capacity only.
 const capacity=harness(),field=capacity.get("nc-cap");
 for(const bad of ["","1","5","2.5"]){
  field.value=bad;capacity.mode.click();await flush();assert.equal(capacity.calls.length,0);
 }
 for(const good of [2,3,4]){
  field.value=String(good);capacity.queue.push(success({...base,capacity:good}));
  capacity.mode.click();await flush();assert.equal(capacity.calls.at(-1).capacity,good);
 }
 assert.equal(capacity.calls.length,3);
 // Local handoff: drawing after selecting a wild card invalidates the
 // old selector immediately; even a synthetic click can't send it.
 const h=harness();
 h.queue.push(success(base));h.mode.click();await flush();
 h.get("nc-reveal").click();h.get("nc-hand").children.find(b=>b.dataset.motionKey==="7").click();
 assert.equal(h.get("nc-choose").hidden,false);
 h.queue.push(success(next));h.get("nc-draw").click();
 assert.equal(h.get("nc-choose").hidden,true);
 await flush();assert.equal(h.get("nc-handoff").hidden,false);assert.equal(h.get("nc-hand-wrap").hidden,true);
 const count=h.calls.length;h.get("nc-suits").children[0].click();await flush();assert.equal(h.calls.length,count);
 h.get("nc-reveal").click();h.queue.push(success(end));h.get("nc-hand").children[0].click();await flush();
 assert.equal(h.get("nc-turn").textContent,"Faux B gagne !");
 assert.equal(h.get("nc-resume").hidden,true);
 assert.equal(h.get("nc-rematch").hidden,false);
 // Revanche inside the ended match still works and starts a fresh handoff.
 h.queue.push(success(fresh));h.get("nc-rematch").click();await flush();
 assert.equal(h.get("nc-handoff").hidden,false);assert.equal(h.get("nc-choose").hidden,true);
 assert.equal(h.get("nc-resume").hidden,false);
 h.get("nc-reveal").click();
 // A valid 8 chosen in the current revision is not accidentally dropped.
 h.get("nc-hand").children.find(b=>b.dataset.motionKey==="7").click();
 h.queue.push(success({...next,revision:5}));h.get("nc-suits").children[2].click();await flush();
 assert.equal(h.calls.at(-1).card,7);assert.equal(h.calls.at(-1).suit,2);assert.equal(h.calls.at(-1).revision,4);
 assert.equal(h.get("nc-choose").hidden,true);
 // End once more, then returning to modes cannot resume that match.
 h.get("nc-reveal").click();h.queue.push(success({...end,revision:6}));h.get("nc-hand").children[0].click();await flush();
 h.back.click();assert.equal(h.get("nc-menu").hidden,false);assert.equal(h.get("nc-resume").hidden,true);
 const after=h.calls.length;h.get("nc-resume").click();await flush();assert.equal(h.calls.length,after);
 assert.equal(h.queue.length,0);
 // Stale backend resume marker: even an explicit ?resume=1 cannot enter
 // an ended game. A background probe also clears the stored marker.
 const resume=harness({resume:code,search:"?resume=1",initial:[success(end)]});
 await flush();assert.equal(resume.get("nc-game").hidden,true);assert.equal(resume.get("nc-resume").hidden,true);
 assert.match(resume.get("nc-error").textContent,/terminée/);
 const remembered=harness({resume:code,initial:[success(end)]});
 await flush();assert.equal(remembered.get("nc-resume").hidden,true);
 const before=remembered.calls.length;remembered.get("nc-resume").click();await flush();assert.equal(remembered.calls.length,before);
 // Online poll changes revision/tour while a choice is open. The old
 // context must be discarded even if the same card remains in own hand.
 const online={...base,mode:"online"};
 const onlineChanged={...online,revision:2,turn:1,hand_seat:0,legal:[]};
 const x=harness();x.queue.push(success(online));x.mode.click();await flush();
 x.get("nc-hand").children.find(b=>b.dataset.motionKey==="7").click();assert.equal(x.get("nc-choose").hidden,false);
 x.queue.push(success(onlineChanged));await x.poll();await flush();
 assert.equal(x.get("nc-choose").hidden,true);
 const n=x.calls.length;x.get("nc-suits").children[1].click();await flush();assert.equal(x.calls.length,n);
 // A revision-only update is also a new context, even if the same
 // online player still owns that eight and its play remains legal.
 const sameTurn=harness();sameTurn.queue.push(success(online));sameTurn.mode.click();await flush();
 sameTurn.get("nc-hand").children.find(b=>b.dataset.motionKey==="7").click();
 sameTurn.queue.push(success({...online,revision:2}));await sameTurn.poll();await flush();
 assert.equal(sameTurn.get("nc-choose").hidden,true);
 const noRevisionRequest=sameTurn.calls.length;
 sameTurn.get("nc-suits").children[0].click();await flush();
 assert.equal(sameTurn.calls.length,noRevisionRequest);
 // A normal legal card closes the wild selector before the POST.
 const regular=harness();regular.queue.push(success(base));regular.mode.click();await flush();
 regular.get("nc-reveal").click();regular.get("nc-hand").children.find(b=>b.dataset.motionKey==="7").click();
 regular.queue.push(success(next));regular.get("nc-hand").children.find(b=>b.dataset.motionKey==="1").click();
 assert.equal(regular.get("nc-choose").hidden,true);await flush();
 assert.equal(regular.calls.at(-1).card,1);
 // Returning to modes abandons the old selection; another game with the
 // same card and revision cannot inherit the prior player's color choice.
 const session=harness();session.queue.push(success(base));session.mode.click();await flush();
 session.get("nc-reveal").click();session.get("nc-hand").children.find(b=>b.dataset.motionKey==="7").click();
 session.back.click();assert.equal(session.get("nc-choose").hidden,true);
 session.queue.push(success({...base,code:"b".repeat(32)}));session.mode.click();await flush();
 session.get("nc-reveal").click();assert.equal(session.get("nc-choose").hidden,true);
 const noSessionRequest=session.calls.length;session.get("nc-suits").children[0].click();await flush();
 assert.equal(session.calls.length,noSessionRequest);
 // The naval game uses the same resume guard but no card chooser.
 const navalEnd={game:"bataille-navale",mode:"online",phase:"end",code,seat:0,players:["A","B"],winner:0,wins:[1,0],revision:7};
 const naval=harness({game:"bataille-navale",resume:code,search:"?resume=1",initial:[success(navalEnd)]});
 await flush();assert.equal(naval.get("nc-game").hidden,true);assert.equal(naval.get("nc-resume").hidden,true);
 console.log("Naval/cards DOM: stale 8 suppressed after draw/poll, valid choice preserved, no ended resume, rematch retained.");
})().catch(err=>{console.error(err);process.exitCode=1;});
