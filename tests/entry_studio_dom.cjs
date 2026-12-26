/* Exercise the exact inline opening initializer with a deterministic clock. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(require.resolve('../templates/partials/entry_head.html'),'utf8');
const script=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
function start({seen=false,reduced=false,blocked=false,nav='navigate',referrer='',domAt=100}={}){
  let now=0,index=0;const classes=new Set(),pending=[],events=new Map(),storage=new Map();if(seen)storage.set('pb-entry-seen','1');
  const register=(name,cb)=>events.set(name,cb);
  const document={documentElement:{classList:{add:name=>classes.add(name),remove:(...names)=>names.forEach(n=>classes.delete(n))}},referrer,addEventListener:register};
  const context={document,window:{addEventListener:register},location:{origin:'https://local.invalid'},URL,
    performance:{now:()=>now,getEntriesByType:()=>[{type:nav}]},
    sessionStorage:{getItem:key=>{if(blocked)throw Error('storage');return storage.get(key);},setItem:(key,val)=>storage.set(key,val)},
    matchMedia:()=>({matches:reduced}),setTimeout:(fn,delay)=>pending.push({fn,at:now+delay,index:++index})};
  vm.runInNewContext(script,context);
  const advance=to=>{while(true){pending.sort((a,b)=>a.at-b.at||a.index-b.index);if(!pending.length||pending[0].at>to)break;const task=pending.shift();now=task.at;task.fn();}now=to;};
  const fire=event=>events.get(event)?.();
  if(domAt!==null){advance(domAt);fire('DOMContentLoaded');}
  return {advance,fire,classes,storage};
}
const open='pb-entry-open',leaving='pb-entry-leaving';
let s=start();assert.ok(s.classes.has(open));assert.equal(s.storage.get('pb-entry-seen'),'1');s.advance(2249);assert.ok(s.classes.has(open));assert.ok(!s.classes.has(leaving));s.advance(2250);assert.ok(s.classes.has(leaving));s.advance(2529);assert.ok(s.classes.has(open));s.advance(2530);assert.equal(s.classes.size,0);
s=start({domAt:null});s.advance(2949);assert.ok(s.classes.has(open));s.advance(2950);assert.equal(s.classes.size,0);
for(const event of ['pointerdown','keydown','focusin','pagehide']){s=start();s.fire(event);assert.equal(s.classes.size,0);s.advance(3000);assert.equal(s.classes.size,0);}
for(const opts of [{seen:true},{reduced:true},{blocked:true},{nav:'reload'},{nav:'back_forward'},{referrer:'https://local.invalid/jeux'}]){s=start(opts);assert.equal(s.classes.size,0);s.advance(3000);assert.equal(s.classes.size,0);}
console.log('Opening initializer unchanged: once per tab, reduced motion and blocked storage skip, pointer/key/focus/pagehide immediate, 2530ms and 2950ms virtual deadlines.');
