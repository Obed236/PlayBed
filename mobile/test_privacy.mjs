import test from 'node:test';
import assert from 'node:assert/strict';
import { readPrivacy, writePrivacy, forgetRecent, mayRegisterPush,
         notificationDestination, PUSH_SERVICE } from './src/privacy.js';

function fakeStorage() {
  const values = new Map();
  return {getItem: key => values.get(key) ?? null,
          setItem: (key, value) => values.set(key, value),
          removeItem: key => values.delete(key)};
}
test('privacy defaults and malformed values are opt-out', () => {
  const storage = fakeStorage();
  const off = {rememberRecent: false, invitationInterest: false, turnInterest: false};
  assert.deepEqual(readPrivacy(storage), off);
  storage.setItem('pb-mobile:privacy:v1', '{"rememberRecent":"true","invitationInterest":1,"turnInterest":null,"token":"not accepted"}');
  assert.deepEqual(readPrivacy(storage), off);
  storage.setItem('pb-mobile:privacy:v1', '{');
  assert.deepEqual(readPrivacy(storage), off);
});
test('only explicit booleans and known settings may be saved or changed', () => {
  const storage = fakeStorage();
  assert.equal(writePrivacy(storage, 'invitationInterest', true), true);
  assert.equal(writePrivacy(storage, 'turnInterest', false), true);
  assert.equal(writePrivacy(storage, 'token', true), false);
  assert.equal(writePrivacy(storage, 'rememberRecent', 1), false);
  assert.deepEqual(readPrivacy(storage), {rememberRecent:false,invitationInterest:true,turnInterest:false});
  assert.equal(writePrivacy(storage, 'invitationInterest', false), true);
  assert.equal(readPrivacy(storage).invitationInterest, false);
  assert.equal(storage.getItem('pb-mobile:privacy:v1').includes('token'), false);
});
test('forgetting recent games does not touch manually chosen favorites or local account', () => {
  const storage = fakeStorage();
  for (const key of ['recent','favorites','account']) storage.setItem('pb-mobile:'+key,'test value');
  forgetRecent(storage);
  assert.equal(storage.getItem('pb-mobile:recent'), null);
  assert.equal(storage.getItem('pb-mobile:account'), 'test value');
  assert.equal(storage.getItem('pb-mobile:favorites'), 'test value');
});
test('storage failures do not pretend to save preferences', () => {
  const storage = { getItem(){throw Error('disabled');}, setItem(){throw Error('disabled');}, removeItem(){throw Error('disabled');} };
  assert.equal(readPrivacy(storage).rememberRecent,false);
  assert.equal(writePrivacy(storage,'invitationInterest',true),false);
  assert.doesNotThrow(()=>forgetRecent(storage));
});
test('draft choices cannot activate a push registration', () => {
  assert.equal(PUSH_SERVICE.configured,false);
  const future = {providerConfigured:true,native:true,systemPermission:'granted',
    verifiedAccountBinding:true,confirmedActiveService:true,categories:['invitation','turn']};
  assert.equal(mayRegisterPush(future), true);
  assert.equal(mayRegisterPush(), false);
  assert.equal(mayRegisterPush(null), false);
  assert.equal(mayRegisterPush({...future,providerConfigured:PUSH_SERVICE.configured}),false);
  for (const key of ['native','verifiedAccountBinding','confirmedActiveService'])
    assert.equal(mayRegisterPush({...future,[key]:false}),false,key);
  for (const systemPermission of ['prompt','denied','unknown',true])
    assert.equal(mayRegisterPush({...future,systemPermission}),false);
  for(const categories of [[],['promotion'],['invitation','invitation'],['invitation','turn','promotion'],null])
    assert.equal(mayRegisterPush({...future,categories}),false);
  assert.equal(mayRegisterPush({providerConfigured:true,native:true,systemPermission:'granted',localAccount:'@alice',invitationInterest:true}),false);
});
test('future notification taps admit only a small versioned envelope and fixed destination', () => {
  const good = {v:1,kind:'invitation',eventId:'AbCdEfGhIjKlMnOpQrStUv'};
  assert.equal(notificationDestination(good),'https://playbed.fr/salles');
  assert.equal(notificationDestination({...good,kind:'turn'}),'https://playbed.fr/salles');
  for(const bad of [null,undefined,[], 'https://evil.invalid', {...good,kind:'promotion'},
    {...good,url:'https://evil.invalid'}, {...good,room:'12345'}, {...good,eventId:'../../compte'},
    {...good,eventId:'a'.repeat(65)}, {...good,token:'secret'}, {...good,v:2}]) {
    assert.equal(notificationDestination(bad),null);
  }
});
