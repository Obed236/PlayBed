/* Exercise production polling and mutation handlers, with fictitious HTTP responses. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class El {
  constructor(){this.classes=new Set();this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=true;this.disabled=false;this.textContent='';this.style={setProperty(){},removeProperty(){}};this.classList={toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c),add:(...cs)=>cs.forEach(c=>this.classes.add(c)),remove:(...cs)=>cs.forEach(c=>this.classes.delete(c)),contains:c=>this.classes.has(c)};}
  addEventListener(name,fn){this.handlers[name]=fn;}
  setAttribute(name,val){this.attrs[name]=String(val);}
  getAttribute(name){return this.attrs[name];}
  append(...children){this.children.push(...children);children.forEach(child=>child.parentElement=this);}
  replaceChildren(...children){this.children=[];this.append(...children);}
}
const script=fs.readFileSync(require.resolve('../static/js/ludo.js'),'utf8');
const state={mode:'online',players:[{name:'@testhost'},{name:'@testguest'}],you:0,capacity:4,host:true,started:true,starting:false,revision:8,can_play:true,can_bot:false,turn:0,die:0,last_die:0,winner:null,legal:[],pieces:[[-1,-1,-1,-1],[-1,-1,-1,-1]],wins:[0,0],ranking:[],track_steps:52,finish:56,slots:[0,2],palette:[0,1,2,3],message:'Tour du joueur'};
const ok={ok:true,status:200,json:async()=>state};
// Untrusted API link must not enter the DOM: the template owns the safe target.
const denied={ok:false,status:401,json:async()=>({login_url:'https://invalid.example/steal'})};
const noMember={ok:false,status:403,json:async()=>({})};
const flush=async()=>{for(let i=0;i<30;i++)await Promise.resolve();};
function start(responses,{clipboard=()=>Promise.resolve(),reduced=true,guest=false}={}){
  const elements=new Map(), get=id=>{if(!elements.has(id))elements.set(id,new El());return elements.get(id);};
  const root=new El(),doc=new El(),window=new El(),table=new El();root.dataset={ludoRoom:'12345',token:'old-fixture-token'};if(guest)root.dataset.ludoGuest='true';root.querySelector=()=>table;
  doc.querySelector=()=>root;doc.getElementById=id=>get(id.replace(/^ludo-/,''));doc.createElement=()=>new El();doc.createElementNS=()=>new El();doc.hidden=false;
  window.matchMedia=()=>({matches:reduced});window.scrollTo=()=>{};window.confirm=()=>{throw Error('reauth link must not trigger quit dialog');};
  const requests=[],intervals=new Map(),timeouts=new Map();let sequence=0;
  vm.runInNewContext(script,{document:doc,window,AbortController,performance:{now:()=>0},requestAnimationFrame:cb=>cb(),navigator:{clipboard:{writeText:clipboard}},location:{href:"https://local.invalid/ludo/12345"},setTimeout:fn=>{timeouts.set(++sequence,fn);return sequence;},clearTimeout:id=>timeouts.delete(id),setInterval:fn=>{intervals.set(++sequence,fn);return sequence;},clearInterval:id=>intervals.delete(id),fetch:async(url,options)=>{
    requests.push({url,method:options.method||'GET',body:options.body,headers:options.headers});
    const result=await responses.shift();if(result instanceof Error)throw result;assert.ok(result,'unexpected request');return result;
  }});
  return {get,doc,window,requests,intervals,timeouts};
}
function assertStopped(s,guest=false){
  assert.equal(s.get('status').textContent,guest?'Ta session invitée a expiré. Un nouveau pseudo ne récupère pas cette place.':'Ta session a expiré. Reconnecte-toi pour retrouver ta place.');
  assert.equal(s.get('reauth').hidden,false);assert.equal(s.get('reauth').attrs.href,undefined,'never use untrusted API URL');
  for(const id of ['roll','start','rematch','copy'])assert.equal(s.get(id).disabled,true);
  for(const node of s.get('pieces').children)assert.equal(node.disabled,true);
  assert.equal(s.intervals.size,0,'poll/countdown interval canceled');
  assert.equal(s.get('countdown').hidden,true,'frozen countdown hidden');
  assert.equal(s.get('dice').classList.contains('rolling'),false,'no stale roll animation');
  const before=s.requests.length;
  s.window.handlers.online();s.doc.handlers.visibilitychange();s.get('roll').handlers.click();s.get('rematch').handlers.click();
  s.doc.handlers.click({button:0,target:{closest:()=>s.get('reauth')}});
  assert.equal(s.requests.length,before,'no mutation replay or poll after 401');
}
(async()=>{
  let s=start([denied]);await flush();assertStopped(s);assert.equal(s.requests.length,1);
  s=start([denied],{guest:true});await flush();assertStopped(s,true);assert.equal(s.requests.length,1);
  s=start([ok,denied]);await flush();assert.equal(s.get('roll').disabled,false);assert.equal(s.get('reauth').hidden,true);
  await s.get('roll').handlers.click();await flush();assertStopped(s);assert.equal(s.requests.length,2);
  assert.equal(s.requests[1].method,'POST');assert.equal(JSON.parse(s.requests[1].body).revision,8);assert.equal(s.requests[1].headers['X-Ludo-Token'],'old-fixture-token');
  s=start([ok,denied]);await flush();const poll=[...s.intervals.values()][0];await poll();await flush();assertStopped(s);assert.equal(s.requests.length,2);
  s=start([new Error('offline'),ok]);await flush();assert.match(s.get('status').textContent,/Nouvelle tentative/);assert.equal(s.get('reauth').hidden,true);await s.window.handlers.online();await flush();assert.equal(s.get('status').textContent,'');assert.equal(s.get('roll').disabled,false);
  // An in-flight poll must not clear the 401 status or re-enable actions.
  let finishPoll;const delayed=new Promise(resolve=>{finishPoll=resolve;});
  s=start([ok,delayed,denied]);await flush();const pendingPoll=s.window.handlers.online();await flush();await s.get('roll').handlers.click();await flush();assertStopped(s);
  finishPoll({ok:true,status:200,json:async()=>({...state,revision:9})});await pendingPoll;await flush();assertStopped(s);assert.equal(s.requests.length,3);
  // Inverse race: a successful POST completing after an earlier GET 401
  // must not render or animate its old response.
  let finishGet,finishPost;const pendingGet=new Promise(r=>{finishGet=r;}),pendingPost=new Promise(r=>{finishPost=r;});
  const advance={...state,revision:9,last_die:6,events:[{kind:'roll',seat:0,value:6,revision:9}]};
  s=start([ok,pendingGet,pendingPost],{reduced:false});await flush();const waitingGet=s.window.handlers.online();await flush();const waitingPost=s.get('roll').handlers.click();await flush();
  finishGet(denied);await waitingGet;await flush();assertStopped(s);
  finishPost({ok:true,status:200,json:async()=>advance});await waitingPost;await flush();assertStopped(s);assert.equal(s.get('dice').dataset.face,'0');assert.equal(s.timeouts.size,0);
  // If a valid response already started animating before the GET 401, the
  // animation's pending delay cannot re-enable controls or alter the status.
  let expire;const laterExpire=new Promise(r=>{expire=r;});
  s=start([ok,laterExpire,{ok:true,status:200,json:async()=>advance}],{reduced:false});await flush();const expiring=s.window.handlers.online();await flush();const animating=s.get('roll').handlers.click();await flush();assert.equal(s.get('dice').classList.contains('rolling'),true);
  expire(denied);await expiring;assertStopped(s);
  for(const [id,cb] of [...s.timeouts]){s.timeouts.delete(id);cb();}await animating;await flush();assertStopped(s);assert.equal(s.timeouts.size,0);
  // Countdown and clipboard have their own UI callbacks. They must not
  // restore an active status after authentication expires.
  s=start([{ok:true,status:200,json:async()=>({...state,starting:true,start_remaining_ms:3000})},denied]);await flush();assert.equal(s.get('countdown').hidden,false);assert.equal(s.intervals.size,2);await s.window.handlers.online();await flush();assertStopped(s);
  for(const reject of [false,true]){
    let finishCopy;const clipboardPending=new Promise((resolve,fail)=>{finishCopy=()=>reject?fail(Error('denied')):resolve();});let writes=0;
    s=start([{ok:true,status:200,json:async()=>({...state,started:false})},denied],{clipboard:()=>{writes++;return clipboardPending;}});await flush();const copying=s.get('copy').handlers.click();await flush();assert.equal(writes,1);
    await s.window.handlers.online();await flush();assertStopped(s);await s.get('copy').handlers.click();assert.equal(writes,1);
    finishCopy();await copying;await flush();assertStopped(s);
  }
  s=start([noMember]);await flush();assert.match(s.get('status').textContent,/n’est plus disponible/);assert.equal(s.get('reauth').hidden,true);
  console.log('Ludo real JS: poll/POST 401 stops without replay, trusted template link, network retry and membership refusal preserved.');
})().catch(err=>{console.error(err);process.exitCode=1;});
