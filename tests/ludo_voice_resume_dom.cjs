/* Exercise the actual production event handlers in an offline DOM model. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
  constructor(){this.dataset={};this.handlers={};this.attrs={};this.hidden=false;this.textContent='';this.classes=new Set();this.classList={toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c)};}
  addEventListener(event,handler){this.handlers[event]=handler;}
  setAttribute(name,value){this.attrs[name]=String(value);}
  replaceChildren(){} append(){} querySelector(){return null;}
}
const elements=new Map(), get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
const root=new Element(),window=new Element(),doc=new Element();root.dataset={ludoRoom:'12345',token:'fake-local'};
doc.querySelector=()=>root;doc.getElementById=get;doc.createElement=()=>new Element();doc.hidden=false;
const calls=[],tracks=[];let serial=0;
class Peer {addTransceiver(){}}
window.isSecureContext=true;window.RTCPeerConnection=Peer;
const mediaDevices={getUserMedia:async options=>{
  assert.equal(options.video,false);const track={enabled:true,readyState:'live',stop(){this.readyState='ended';},addEventListener(){}};
  tracks.push(track);return {getTracks:()=>[track],getAudioTracks:()=>[track]};
}};
const payload={you:0,messages:[],voices:[],voice_active:true,signals:[],ice_servers:[]};
const context=vm.createContext({document:doc,window,RTCPeerConnection:Peer,navigator:{mediaDevices},crypto:{randomUUID:()=>`fake-${++serial}`},AbortController,
  setTimeout:()=>1,clearTimeout(){},fetch:async(url,options)=>{
    calls.push({url,body:options.body?JSON.parse(options.body):null});return {ok:true,json:async()=>payload};
  }});
vm.runInContext(fs.readFileSync(require.resolve('../static/js/ludo-chat.js'),'utf8'),context);
const mic=get('ludo-voice-toggle'),status=get('ludo-voice-status'),mini=get('ludo-chat-voice-mini');
const boardTarget={closest:selector=>selector==='.ludo-board, #ludo-controls'?true:null};
async function flush(){for(let i=0;i<20;i++)await Promise.resolve();}
(async()=>{
  assert.equal(mic.attrs['aria-pressed'],'false');assert.equal(tracks.length,0);
  root.handlers.pointerdown({isTrusted:false,target:boardTarget});await flush();assert.equal(calls.length,0);
  root.handlers.pointerdown({isTrusted:true,target:boardTarget});await flush();
  assert.equal(mini.textContent,'Écoute active');assert.equal(tracks.length,0);
  assert.equal(calls[0].body.action,'join');assert.equal(calls[0].body.muted,true);
  await mic.handlers.click();assert.equal(tracks.length,1);assert.equal(tracks[0].enabled,true);assert.equal(mic.attrs['aria-pressed'],'true');
  doc.hidden=true;doc.handlers.visibilitychange();
  assert.equal(tracks[0].readyState,'ended','capture stops synchronously');assert.equal(mic.attrs['aria-pressed'],'false');
  assert.equal(status.textContent,'Vocal en pause. Touche le plateau pour écouter.');assert.equal(status.classes.has('is-routine'),false);
  assert.equal(mini.textContent,'Micro coupé');assert.equal(calls.at(-1).body.action,'leave');
  doc.hidden=false;doc.handlers.visibilitychange();await flush();assert.equal(calls.at(-1).body.action,'leave');assert.equal(tracks.length,1);
  root.handlers.pointerdown({isTrusted:true,target:boardTarget});await flush();
  assert.equal(mini.textContent,'Écoute active');assert.equal(mic.attrs['aria-pressed'],'false');assert.equal(tracks.length,1);
  assert.equal(calls.at(-1).body.action,'join');assert.equal(calls.at(-1).body.muted,true);
  assert.notEqual(calls[0].body.voice,calls.at(-1).body.voice);
  assert.equal(status.textContent,'Écoute active. Micro coupé.');
  assert.equal(calls.filter(x=>x.body?.action==='mute'&&!x.body.muted).length,1);
  console.log('Ludo resume cue: real event handlers, immediate track stop, muted board resume, no automatic capture verified (DOM model).');
})().catch(err=>{console.error(err);process.exitCode=1;});
