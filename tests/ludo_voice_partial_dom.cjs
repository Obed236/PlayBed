/* Exercise actual handlers with synthetic peers, clock and audio only. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
async function scenario(capacity){
  let now=100000,id=0,serial=0,allowPlayback=false,plays=0,delayLeave=false,resolveLeave;
  const tasks=new Map(),calls=[],pcs=[],tracks=[],elements=new Map();
  const schedule=(fn,delay)=>{tasks.set(++id,{fn,at:now+delay,delay});return id;};
  const clear=key=>tasks.delete(key);
  function elapsed(ms){now+=ms;for(const [key,t] of [...tasks])if(t.delay===5000&&t.at<=now&&tasks.has(key)){tasks.delete(key);t.fn();}}
  class Element{constructor(){this.dataset={};this.handlers={};this.attrs={};this.hidden=false;this.textContent='';this.classList={toggle(){}};}addEventListener(e,h){this.handlers[e]=h;}setAttribute(n,v){this.attrs[n]=v;}replaceChildren(){}append(){}querySelector(){return null;}remove(){}play(){plays++;return allowPlayback?Promise.resolve():Promise.reject(Error('blocked'));}}
  const get=key=>{if(!elements.has(key))elements.set(key,new Element());return elements.get(key);};
  const root=new Element(),window=new Element(),doc=new Element();root.dataset={ludoRoom:'12345',token:'fake-local'};doc.querySelector=()=>root;doc.getElementById=get;doc.createElement=()=>new Element();doc.hidden=false;
  class Peer{constructor(){this.connectionState='new';pcs.push(this);}addTransceiver(){}close(){this.closed=true;}state(value){this.connectionState=value;this.onconnectionstatechange?.();this.oniceconnectionstatechange?.();}}
  class Media{constructor(ts){this.tracks=ts;}getAudioTracks(){return this.tracks;}}
  window.isSecureContext=true;window.RTCPeerConnection=Peer;
  const self=capacity-1;
  let roster=Array.from({length:capacity},(_,seat)=>({seat,id:`fake-${seat}`,name:`Joueur ${seat+1}`,muted:true}));
  const payload=()=>({you:self,messages:[],voices:roster,voice_active:true,signals:[],ice_servers:[]});
  const navigator={mediaDevices:{getUserMedia:async opts=>{assert.equal(opts.video,false);const track={kind:'audio',enabled:true,readyState:'live',stop(){this.readyState='ended';},addEventListener(){}};tracks.push(track);return {getTracks:()=>[track],getAudioTracks:()=>[track]};}}};
  const context=vm.createContext({document:doc,window,RTCPeerConnection:Peer,MediaStream:Media,navigator,Date:{now:()=>now},crypto:{randomUUID:()=>`synthetic-${++serial}`},AbortController,setTimeout:schedule,clearTimeout:clear,fetch:async(url,opts)=>{const body=opts.body?JSON.parse(opts.body):null;calls.push(body);if(delayLeave&&body?.action==="leave")await new Promise(resolve=>{resolveLeave=resolve;});return {ok:true,json:async()=>payload()};}});
  vm.runInContext(fs.readFileSync(require.resolve('../static/js/ludo-chat.js'),'utf8'),context);
  const board={closest:s=>s==='.ludo-board, #ludo-controls'};
  const tap=(isTrusted=true,detail=1)=>root.handlers.click({isTrusted,detail,target:board});
  const retry=()=>get('ludo-voice-listen').handlers.click({isTrusted:true});
  const flush=async()=>{for(let i=0;i<60;i++)await Promise.resolve();};
  const events=action=>calls.filter(c=>c?.action===action);
  const button=get('ludo-voice-listen'),status=get('ludo-voice-status'),mic=get('ludo-voice-toggle');
  tap(false);await flush();assert.equal(events('join').length,0);
  tap(true,0);tap();await flush();
  assert.equal(events('join').length,1);assert.equal(pcs.length,self);assert.equal(tracks.length,0);
  for(const pc of pcs)pc.state('connected');
  // Play fails for one peer; trusted click retries only playback.
  pcs[0].ontrack({track:{kind:'audio'}});await flush();assert.equal(button.hidden,false);assert.equal(button.textContent,'Réessayer le son');assert.match(status.textContent,/Son bloqué/);
  allowPlayback=true;tap();tap();await flush();assert.equal(plays,2);assert.equal(button.hidden,true);assert.equal(tracks.length,0);assert.equal(events('join').length,1);
  // Transient recovery leaves the epoch and healthy links intact.
  const broken=pcs.at(-1),healthy=pcs[0];broken.state('disconnected');elapsed(4000);broken.state('connected');elapsed(2000);assert.equal(button.hidden,true);assert.equal(events('leave').length,0);
  broken.state('disconnected');elapsed(3000);broken.oniceconnectionstatechange();elapsed(1999);assert.equal(button.hidden,true);elapsed(1);assert.equal(button.hidden,false);assert.equal(button.textContent,'Réessayer la connexion vocale');assert.match(status.textContent,/coupe brièvement/);
  tap();await flush();assert.equal(events('leave').length,0);assert.equal(healthy.closed,undefined);assert.equal(broken.closed,undefined);assert.equal(events('join').length,1);
  // Explicit retry is the sole reconstruction and always silent.
  await mic.handlers.click();assert.equal(mic.attrs['aria-pressed'],'true');assert.equal(tracks.length,1);
  button.handlers.click({isTrusted:false});await flush();assert.equal(events('leave').length,0);
  retry();retry();await flush();assert.equal(events('leave').length,1);assert.equal(events('join').length,2);assert.equal(events('join').at(-1).muted,true);assert.equal(tracks[0].readyState,'ended');assert.equal(mic.attrs['aria-pressed'],'false');assert.equal(tracks.length,1);assert.equal(healthy.closed,true);
  const current=pcs.slice(-self);current.forEach(pc=>pc.state('connected'));current.at(-1).state('failed');assert.equal(button.hidden,false);
  retry();await flush();assert.equal(events('join').length,2);assert.match(status.textContent,/Patiente/);elapsed(8000);
  retry();await flush();assert.equal(events('join').length,3);assert.equal(tracks.length,1);assert.equal(events('mute').filter(c=>!c.muted).length,1);
  // The pending leave must not rejoin after an intervening background cycle,
  // even when the page is already visible again at the time leave resolves.
  pcs.slice(-self).forEach(pc=>pc.state('connected'));pcs.at(-1).state('failed');elapsed(8000);
  delayLeave=true;retry();retry();await flush();assert.equal(events('leave').length,3);assert.equal(events('join').length,3);
  doc.hidden=true;doc.handlers.visibilitychange();doc.hidden=false;doc.handlers.visibilitychange();
  assert.match(status.textContent,/Vocal en pause/);
  tap();await flush();assert.equal(events('join').length,3);
  resolveLeave();delayLeave=false;await flush();assert.equal(events('join').length,3);
  assert.match(status.textContent,/Vocal en pause/);assert.equal(tracks.length,1);
  tap();await flush();assert.equal(events('join').length,4);assert.equal(events('join').at(-1).muted,true);assert.equal(tracks.length,1);

}
(async()=>{for(const capacity of [3,4])await scenario(capacity);console.log('Ludo voix 3/4 : perte partielle, reprise volontaire, 5s/8s, clavier/tap, aucun micro implicite et flux sain conservé avant réessai.');})().catch(err=>{console.error(err);process.exitCode=1;});
