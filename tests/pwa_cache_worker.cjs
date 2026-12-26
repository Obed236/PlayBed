'use strict';
// Run the exact committed worker in a controlled service-worker-like VM.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const worker = fs.readFileSync(path.join(__dirname,'..','static','service-worker.js'),'utf8');
const origin = 'https://playbed.test';
const css = '/static/css/style.css?v=abc';
const offline = '/static/offline.html';
function harness() {
  const handlers = {}, events = [], writes = [], reads = [], network = [];
  const stored = new Map(), faults = {};
  const response = {ok:true,type:'basic',redirected:false,body:'NETWORK',clone(){ return this; }};
  const offlineBody = {body:'STATIC OFFLINE'};
  const cache = {
    async addAll(items) { if(faults.addAll) throw Error('install'); events.push('install'); items.forEach(item=>stored.set(item,item===offline?offlineBody:response)); },
    async match(req) { if(faults.match) throw Error('match'); const key=typeof req==='string'?req:req.url; reads.push(key); return stored.get(key); },
    async put(req,value) { if(faults.put) throw Error('put'); writes.push(req.url); stored.set(req.url,value); },
  };
  const self = {playbedVersion:'new',playbedAssets:[css,offline],playbedShell:[css,offline],location:{origin},
    addEventListener:(key,handler)=>handlers[key]=handler, clients:{claim:async()=>events.push('claim')}};
  const caches = {
    async open(name) { assert.equal(name,'playbed-static-new'); if(faults.open) throw Error('open'); return cache; },
    async keys() { if(faults.keys) throw Error('keys'); return ['playbed-static-old','playbed-static-new','unrelated']; },
    async delete(key) { if(faults.delete) throw Error('delete'); events.push('delete:'+key); },
  };
  const fetch = async req=>{network.push(req.url);if(faults.network) throw Error('network');return response;};
  vm.runInNewContext(worker,{self,caches,fetch,URL,Set,Promise,Response});
  const run = name=>{let p;handlers[name]({waitUntil:value=>p=value});return p;};
  const req = (url,mode='cors',method='GET')=>({url:url.startsWith('http')?url:origin+url,mode,method});
  const dispatch = (url,mode,method)=>{let p;handlers.fetch({request:req(url,mode,method),respondWith:value=>p=value});return p;};
  return {events,writes,reads,network,stored,faults,response,offlineBody,run,dispatch};
}
(async()=>{
  let h=harness();
  await h.run('install'); await h.run('activate');
  assert.deepEqual(h.events,['install','delete:playbed-static-old','claim']);
  for (const failure of ['open','addAll']) {
    h=harness();h.faults[failure]=true;await assert.rejects(h.run('install'));
    assert.equal(h.stored.size,0);
  }
  for(const failure of ['keys','delete']) {
    h=harness();h.faults[failure]=true;await h.run('activate');
    assert.equal(h.events.at(-1),'claim');
  }
  h=harness();
  for(const route of ['/compte','/profil','/ludo','/salles','/api/partie','/jeux','/arcade/originals/solitaire-de-billes/','/arcade/originals/solitaire-de-billes/game.js']) {
    assert.equal((await h.dispatch(route,'navigate')).body,'NETWORK');
    assert.equal(h.dispatch(route,'cors'),undefined);
  }
  assert.equal(h.dispatch('/compte','navigate','POST'),undefined);
  assert.equal(h.dispatch('https://outside.test'+css),undefined);
  assert.equal(h.dispatch(css.split('?')[0]),undefined);
  assert.equal(h.dispatch(css.split('?')[0]+'?v=wrong'),undefined);
  assert.equal(h.writes.length,0); assert.equal(h.reads.length,0);
  assert.equal((await h.dispatch(css)).body,'NETWORK');
  assert.deepEqual(h.writes,[origin+css]);
  let n=h.network.length;
  assert.equal((await h.dispatch(css)).body,'NETWORK');
  assert.equal(h.network.length,n); // cache hit
  for(const field of ['open','match','put']) {
    h=harness();h.faults[field]=true;
    assert.equal((await h.dispatch(css)).body,'NETWORK');
    assert.deepEqual(h.network,[origin+css]); // never retry twice
  }
  for(const invalid of [{ok:false},{type:'cors'},{type:'opaque'},{redirected:true}]) {
    h=harness();Object.assign(h.response,invalid);
    assert.equal(await h.dispatch(css),h.response);
    assert.equal(h.writes.length,0);
  }
  h=harness(); h.faults.network=true;
  await assert.rejects(h.dispatch(css),/network/); // no HTML in a failed CSS request
  await h.run('install');
  assert.equal(await h.dispatch('/profil','navigate'),h.offlineBody);
  assert.deepEqual(h.reads.slice(-1),[offline]);
  for(const reason of ['missing','open','match']) {
    h=harness();if(reason!=='missing')h.faults[reason]=true;
    h.faults.network=true;
    for(const route of ['/','/compte','/profil','/salles','/ludo']) {
      const result=await h.dispatch(route,'navigate');
      assert.equal(result.status,503);
      assert.equal(result.headers.get('Cache-Control'),'no-store');
      assert.match(result.headers.get('Content-Type'),/^text\/html/);
      assert.match(await result.text(),/Tu es hors connexion/);
      assert.equal(h.writes.length,0);
    }
  }
  console.log('PWA worker: installation atomique, activation résiliente, réseau privé, cache statique, stockage en échec, secours navigation 503 OK');
})().catch(err=>{console.error(err);process.exitCode=1;});
