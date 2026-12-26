/* Exercise the exact navigation handlers without a browser or external network. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require.resolve('../static/js/navigation-swipe.js'), 'utf8');
const paths = ['/', '/jeux', '/salles', '/classement', '/profil'];
const origin = 'http://localhost';
function surface(path='/jeux', active=[1]) {
    const handlers = {}, windows = {}, tasks = new Map(), classes = new Set();
    const media = {coarse:true,mobile:true};
    let next=0, modal=false, hidden=false;
    const body = {classList:{contains:c=>classes.has(c),add:c=>classes.add(c),remove:c=>classes.delete(c)}};
    const links = paths.map((href,i)=>({href:origin+href,classList:{contains:c=>c==='is-active'&&active.includes(i)},
        getAttribute:name=>name==='aria-current'&&active.includes(i)?(href===path?'page':'location'):null}));
    const nav = {inert:false,getClientRects:()=>hidden?[]:[{}],querySelectorAll:()=>links};
    const location = new URL(origin+path);
    const document = {body,querySelector:s=>s==='.pb-mobile-nav'?nav:modal&&s.includes('dialog[open]')?{}:null,
        addEventListener:(type,fn)=>handlers[type]=fn};
    const window = {location,matchMedia:q=>({get matches(){return q.includes('coarse')?media.coarse:media.mobile;}}),
        addEventListener:(type,fn)=>windows[type]=fn,setTimeout:fn=>{tasks.set(++next,fn);return next;},clearTimeout:id=>tasks.delete(id)};
    vm.runInNewContext(source,{document,window});
    const target = token=>({closest:selector=>token&&selector.includes(token)?{}:null});
    const touch=(x=160,y=120,id=1)=>({identifier:id,clientX:x,clientY:y});
    return {location,classes,nav,media,links,tasks,modal:value=>{modal=value;},hidden:value=>{hidden=value;},
        start:(token=null,touches=[touch()])=>handlers.touchstart({target:target(token),touches}),
        end:(dx=-90,dy=0,token=null,id=1,touches=[])=>handlers.touchend({target:target(token),touches,changedTouches:[touch(160+dx,120+dy,id)]}),
        cancel:()=>handlers.touchcancel(),hide:()=>windows.pagehide(),drain:()=>{const pending=[...tasks.values()];tasks.clear();for(const f of pending)f();},touch};
}
function unchanged(s,original=s.location.href){s.drain();assert.equal(s.location.href,original);assert.equal(s.tasks.size,0);assert.ok(!s.classes.has('pb-swipe-left')&&!s.classes.has('pb-swipe-right'));}
// All five top-level tabs navigate adjacent destinations, but not beyond edges.
for(let i=0;i<paths.length;i++)for(const dx of [-90,90]){
    const s=surface(paths[i],[i]),j=i+(dx<0?1:-1);s.start();s.end(dx);s.drain();
    assert.equal(s.location.href,origin+paths[j>=0&&j<paths.length?j:i]);
}
// Home fragment /#games is still the Home tab, not a second current tab.
{const s=surface('/',[0]);s.location.hash='#games';s.start();s.end();s.drain();assert.equal(s.location.pathname,'/jeux');}
// Concrete previous failure: swipe the backdrop while the menu/dialog is open.
{const s=surface();s.classes.add('pb-drawer-open');s.start('.pb-mobile-drawer-backdrop');s.end();unchanged(s);}
// Private and gameplay paths are inert even if an old DOM has an active tab.
for(const path of ['/party','/party/ABC123','/action-verite/local','/action-verite/classe/1234','/imposteur/ABC123','/affronter/abc','/play/pom','/arcade/puzzle/2048','/ludo/12345','/compte','/jeux/action-verite','/jeux/imposteur','/classement/periode/jour','/contact','/joueur/exemple']){
    const s=surface(path,[1]);s.links[1].getAttribute=()=> 'page';s.start();s.end();unchanged(s);
}
// No swipe on interactive starts/ends, including forms, summary and a game zone.
for(const token of ['form','input','button','a,','label','summary','canvas','iframe','[contenteditable]','[role="button"]','[role="slider"]','[data-no-swipe]','[inert]']){
    // contenteditable selector deliberately accepts all except explicit false.
    const t=token==='[contenteditable]'?'[contenteditable]:not':token;
    let s=surface();s.start(t);s.end();unchanged(s);
    s=surface();s.start();s.end(-90,0,t);unchanged(s);
}
// The ranking and profile tables intentionally scroll horizontally. Do not
// turn a swipe on a cell or on the scroll container padding into tab navigation.
for(const [path,index] of [['/classement',3],['/profil',4]])for(const token of ['.table-wrap','table,']){
    const s=surface(path,[index]);s.start(token);s.end(90);unchanged(s);
}
for(const [dx,dy] of [[-60,0],[-100,100],[0,130]]){const s=surface();s.start();s.end(dx,dy);unchanged(s);}
{const s=surface();s.start();s.cancel();s.end();unchanged(s);}
{const s=surface();s.start();s.start(null,[s.touch(),s.touch(210,150,2)]);s.end();unchanged(s);}
{const s=surface();s.start();s.end(-90,0,null,2);unchanged(s);}
{const s=surface();s.start();s.end(-90,0,null,1,[s.touch(210,150,2)]);unchanged(s);}
// Modal, visibility, pointer, viewport and route mutations are rechecked both
// at touchend and during the short scheduled navigation delay.
for(const mutate of [s=>s.classes.add('pb-drawer-open'),s=>s.modal(true),s=>{s.nav.inert=true;},s=>s.hidden(true),s=>{s.media.mobile=false;},s=>{s.media.coarse=false;},s=>{s.location.pathname='/party/ABC123';},s=>{s.location.hash='#new';}]){
    for(const duringDelay of [false,true]){const s=surface();s.start();if(duringDelay)s.end();mutate(s);if(!duringDelay)s.end();unchanged(s);}
}
{const s=surface();s.start();s.end();s.cancel();unchanged(s);}
{const s=surface();s.start();s.end();s.hide();unchanged(s);}
{const s=surface();s.start();s.end();s.start('button');unchanged(s);}
// Missing/current markers fail closed; no fallback to Home or first of two.
{const s=surface('/jeux',[]);s.start();s.end();unchanged(s);}
{const s=surface('/jeux',[1,2]);s.start();s.end();unchanged(s);}
{const s=surface('/jeux',[1]);s.links[2].getAttribute=()=> 'location';s.start();s.end();unchanged(s);}
console.log('Navigation : onglets adjacents, gestes annulés/interactifs, modales, parties et revalidation route/viewport OK.');
