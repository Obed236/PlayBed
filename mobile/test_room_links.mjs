import test from 'node:test';
import assert from 'node:assert/strict';
import {parseInvitation} from './src/room-links.js';
const host='https://playbed.fr';
test('valid invitations resolve only to canonical web routes',()=>{
  const targets={ludo:'/ludo/01234',party:'/party/ABCD23',imposteur:'/imposteur/ABCD23','action-verite':'/action-verite/classe/rejoindre?code=0123',puissance4:'/arcade/strategy/puissance4?join=01234',reversi:'/arcade/strategy/reversi?join=01234',echecs:'/arcade/classics/echecs?join=01234',dames:'/arcade/classics/dames?join=01234','bataille-navale':'/arcade/naval-cards/bataille-navale?join=01234','huit-americain':'/arcade/naval-cards/huit-americain?join=01234'};
  for(const [game,path] of Object.entries(targets)){
    const code=['party','imposteur'].includes(game)?'ABCD23':game==='action-verite'?'0123':'01234';
    assert.equal(parseInvitation(host+'/mobile/invitation/'+game+'/'+code).href,host+path);
    assert.equal(parseInvitation(host+path).href,host+path);
  }
});
test('legacy Ludo invitations accept only the exact old code alphabet',()=>{
  const canonical=host+'/ludo/ABCD2345';
  assert.equal(parseInvitation(canonical).href,canonical);
  assert.equal(parseInvitation(host+'/mobile/invitation/ludo/ABCD2345').href,canonical);
  for(const code of ['abcd2345','ABCI2345','ABCO2345','ABCD0134','ABCD234','ABCD23456','12345678','A'.repeat(32)]){
    assert.equal(parseInvitation(host+'/ludo/'+code),null);
    assert.equal(parseInvitation(host+'/mobile/invitation/ludo/'+code),null);
  }
  assert.equal(parseInvitation(host+'/ludo/01234').href,host+'/ludo/01234');
  assert.equal(parseInvitation(host+'/arcade/naval-cards/huit-americain?join=ABCD2345'),null);
});
test('guest Party link preserves canonical admission surface without authorizing membership',()=>{
  const url=host+'/party/invite/ABCD23';
  assert.deepEqual(parseInvitation(url),{game:'party',name:'PlayBed Party',href:url,guestInvitation:true});
  for(const bad of [host+'/party/invite/ABCD23?token=secret',host+'/party/invite/ABC123',host+'/party/invite/ABCD23#x',host+'/party/invite/ABCD234',host+'/party/invite/abcd23'])assert.equal(parseInvitation(bad),null);
});
test('rejects credentials, private room identifiers, redirects and normalization',()=>{
  for(const url of [
    '',undefined,'/mobile/invitation/ludo/01234','http://playbed.fr/mobile/invitation/ludo/01234',
    'https://playbed.fr.evil.test/mobile/invitation/ludo/01234','https://playbed.fr@evil.test/mobile/invitation/ludo/01234',
    'https://user@playbed.fr/mobile/invitation/ludo/01234','https://playbed.fr:443/mobile/invitation/ludo/01234',
    host+'/mobile/invitation/ludo/01234?token=secret',host+'/mobile/invitation/ludo/01234#yes',
    host+'/mobile/invitation/ludo/012345',host+'/mobile/invitation/party/000000',host+'/mobile/invitation/party/ABC123',
    host+'/mobile/invitation/ludo/%301234',host+'/mobile/invitation/ludo/../01234',
    host+'/mobile/liaison?c='+('a'.repeat(64)),host+'/ludo/'+('a'.repeat(32)),
    host+'/api/ludo/01234',host+'/compte?next=/ludo/01234',host+'/arcade/classics/ludo?join=01234',
    host+'/arcade/classics/echecs?join=01234&join=12345', host+'/mobile/invitation/constructor/01234'
  ])assert.equal(parseInvitation(url),null,url);
});
