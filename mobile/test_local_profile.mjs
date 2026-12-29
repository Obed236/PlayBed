import assert from 'node:assert/strict';
import {test} from 'node:test';
import './src/local-profile.js';
const {KEY,validAlias,readProfile,saveProfile}=globalThis.PlayBedLocalProfile;
const storage=()=>{const values=new Map();return {getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v),removeItem:k=>values.delete(k),values};};
test('old account record never unlocks local play, and explicit local choice preserves existing device records',()=>{
  const s=storage();s.setItem('pb-mobile:account',JSON.stringify({handle:'@legacyqa',expiresAt:Date.now()+604800000}));s.setItem('playbed-puzzle-best','42');s.setItem('pb-mobile:favorites','["2048"]');
  const old=s.getItem('pb-mobile:account');assert.equal(readProfile(s),null);
  assert.equal(saveProfile(s,'Guest_123'),true);assert.equal(readProfile(s),'Guest_123');assert.deepEqual(JSON.parse(s.getItem(KEY)),{alias:'Guest_123'});
  assert.equal(saveProfile(s,'same_alias'),true);assert.equal(readProfile(s),'same_alias');assert.equal(s.getItem('pb-mobile:account'),old);assert.equal(s.getItem('playbed-puzzle-best'),'42');assert.equal(s.getItem('pb-mobile:favorites'),'["2048"]');
});
test('bounded local alias validation, no credentials or account metadata',()=>{
  const s=storage();for(const bad of [null,undefined,123,'ab','a'.repeat(19),'@account','A B','école','x/y','<script>','a\nb']){assert.equal(validAlias(bad),false);assert.equal(saveProfile(s,bad),false);}
  for(const bad of [null,[],{alias:'valid',token:'not-a-credential'},{handle:'@account'},{alias:'ab'}]){s.setItem(KEY,JSON.stringify(bad));assert.equal(readProfile(s),null);}
  s.setItem(KEY,'{');assert.equal(readProfile(s),null);assert.equal(saveProfile(s,'abc'),true);assert.equal(validAlias('a'.repeat(18)),true);
});
test('storage denied or silently failing never reports a saved local alias',()=>{
  const denied={getItem(){throw Error('disabled');},setItem(){throw Error('disabled');}};assert.equal(readProfile(denied),null);assert.equal(saveProfile(denied,'guestqa'),false);
  assert.equal(saveProfile({getItem(){return null;},setItem(){}},'guestqa'),false);
});

test('direct offline entry uses only the validated local alias, including page restore', async()=>{
  const {readFileSync}=await import('node:fs');const {runInNewContext}=await import('node:vm');
  const script=readFileSync(new URL('./src/offline-gate.js',import.meta.url),'utf8');
  function model(s,pathname='/games/2048.html'){const redirects=[],handlers={},doc={documentElement:{style:{}},addEventListener:(name,f)=>handlers[name]=f};runInNewContext(script,{PlayBedLocalProfile:globalThis.PlayBedLocalProfile,window:{localStorage:s},document:doc,location:{pathname,replace:p=>redirects.push(p)},addEventListener:(name,f)=>handlers[name]=f});return {redirects,handlers,doc};}
  const s=storage();s.setItem('pb-mobile:account',JSON.stringify({handle:'@legacyqa',expiresAt:Date.now()+604800000}));let m=model(s);assert.deepEqual(m.redirects,['../index.html?pseudo=1&game=2048']);assert.equal(m.doc.documentElement.style.visibility,'hidden');
  assert.equal(saveProfile(s,'Guest_qa'),true);m=model(s);assert.equal(m.redirects.length,0);s.removeItem(KEY);m.handlers.pageshow();assert.deepEqual(m.redirects,['../index.html?pseudo=1&game=2048']);
  m=model(s,'/games/%2e%2e.html');assert.deepEqual(m.redirects,['../index.html?pseudo=1']);
});

test('game hydration touches only marked names before engine startup, never records or unrelated labels', async()=>{
  const {readFileSync}=await import('node:fs');const {runInNewContext}=await import('node:vm');
  const script=readFileSync(new URL('./src/local-player.js',import.meta.url),'utf8');const s=storage();s.setItem('pb-mobile:account','legacy pairing');s.setItem('playbed-action-best:snake','42');
  function model(){const data={dataset:{player:'Joueur local'}},text={textContent:'Joueur local'},label={textContent:'Joueur local'},other={dataset:{player:'2'},textContent:'Ordinateur'};const doc={querySelectorAll:q=>q==='[data-local-player="true"]'?[data]:q==='[data-local-player-text="true"]'?[text,label]:[other]};runInNewContext(script,{PlayBedLocalProfile:globalThis.PlayBedLocalProfile,window:{localStorage:s},document:doc});return {data,text,label,other};}
  let m=model();assert.equal(m.data.dataset.player,'Joueur local');assert.equal(m.text.textContent,'Joueur local');
  assert.equal(saveProfile(s,'Guest_qa'),true);m=model();assert.equal(m.data.dataset.player,'Guest_qa');assert.equal(m.text.textContent,'Guest_qa');assert.equal(m.label.textContent,'Guest_qa');assert.deepEqual(m.other,{dataset:{player:'2'},textContent:'Ordinateur'});
  assert.equal(saveProfile(s,'Other_qa'),true);m=model();assert.equal(m.data.dataset.player,'Other_qa');assert.equal(m.text.textContent,'Other_qa');assert.equal(m.label.textContent,'Other_qa');assert.equal(s.getItem('playbed-action-best:snake'),'42');assert.equal(s.getItem('pb-mobile:account'),'legacy pairing');
});
