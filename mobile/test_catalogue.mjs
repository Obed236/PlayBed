import assert from 'node:assert/strict';
import {test} from 'node:test';
import {catalogueIndex, filterCatalogue, pageCatalogue, localEntry} from './src/catalogue.js';
const base={slug:'jeu', name:'Échecs', tag:'Stratégie', short:'Réfléchir', path:'/start/jeu', offline:false, online_mode:true, access:'direct', studio_credit:false, cover:'a'.repeat(24)+'.svg'};
test('index all chunked metadata, normalize search and retain canonical destinations',()=>{
  const records=Array.from({length:33600},(_,i)=>({...base,slug:'jeu-'+i,name:'Épreuve '+i,path:'/start/jeu-'+i}));
  records[33599]={...base,slug:'party-quiz',path:'/salles?jeu=party&party_game=quiz',offline:false,access:'account'};
  const chunks=[];for(let i=0;i<records.length;i+=1000)chunks.push(records.slice(i,i+1000));
  const index=catalogueIndex(chunks,33600);
  assert.equal(index.all.length,33600);
  assert.equal(index.bySlug.get('party-quiz').href,'https://playbed.fr/salles?jeu=party&party_game=quiz');
  assert.equal(filterCatalogue(index,'echecs strategie','online',[]).length,1);
  assert.equal(filterCatalogue(index,'','favorite',['party-quiz'])[0].slug,'party-quiz');
  const finalPage=pageCatalogue(index.all,99999,24);assert.equal(finalPage.pages,1400);assert.equal(finalPage.items.at(-1).slug,'party-quiz');
});
test('reject missing, duplicate records and unsafe routes or cover references',()=>{
  for(const record of [{...base,path:'//evil.test/'},{...base,path:'/\\evil.test/'},{...base,path:'https://evil.test/'},{...base,path:'/start/jeu#foo'},{...base,path:'/compte/supprimer'},{...base,path:'/start/other'},{...base,cover:'../../evil.svg'},{...base,slug:'../jeu'},{...base,access:'guest-maybe'},{...base,offline:true,access:'account'},{...base,studio_credit:'true'}])assert.throws(()=>catalogueIndex([[record]],1));
  assert.throws(()=>catalogueIndex([[base,base]],2));assert.throws(()=>catalogueIndex([[base]],2));
});
test('bounded pages and offline references',()=>{
  const entry={...base,offline:true};const index=catalogueIndex([[entry]],1);
  assert.equal(filterCatalogue(index,'','offline',[])[0].href,'games/jeu.html');
  assert.deepEqual(pageCatalogue([],0,24),{page:1,pages:1,start:0,items:[]});
});

test('direct offline return accepts only one known local slug, not an arbitrary redirect',()=>{
  const local={...base,slug:'jeu',offline:true};const web={...base,slug:'remote',path:'/start/remote',offline:false};const index=catalogueIndex([[local,web]],2);
  assert.equal(localEntry(index,'?pseudo=1&game=jeu').href,'games/jeu.html');
  for(const q of ['?pseudo=1','?game=jeu','?pseudo=0&game=jeu','?pseudo=1&game=remote','?pseudo=1&game=unknown','?pseudo=1&game=..%2Fjeu','?pseudo=1&game=https%3A%2F%2Fexample.invalid','?pseudo=1&game=jeu&game=remote','?pseudo=1&pseudo=1&game=jeu'])assert.equal(localEntry(index,q),null,q);
});
