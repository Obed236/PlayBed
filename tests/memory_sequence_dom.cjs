/* Exercise the actual browser script using a DOM and deterministic virtual timer. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require.resolve('../static/js/general-games.js'),'utf8');
async function scenario(value='classic'){
 const nodes=new Map(),events={},timers=[],storage={'gg-sequence-best':'0'},writes=[],results=[];
 let now=0,id=0;
 let document;
 class Element{
  constructor(tag='button'){this.tag=tag;this.listeners={};this.attrs={};this._text='';this.textWrites=[];this.classes=new Set();this.disabled=false;this.value='';
   this.classList={add:c=>this.classes.add(c),remove:c=>this.classes.delete(c)};}
  get textContent(){return this._text;}
  set textContent(t){this._text=String(t);this.textWrites.push([now,this._text]);}
  addEventListener(name,fn){this.listeners[name]=fn;}
  setAttribute(name,val){this.attrs[name]=String(val);}
  focus(){document.activeElement=this;}
  closest(selector){return selector.split(',').includes(this.tag)?this:null;}
  click(){if(!this.disabled){this.onclick?.();this.listeners.click?.();}}
 }
 const get=k=>{if(!nodes.has(k))nodes.set(k,new Element(k==='gg-presentation'?'select':'button'));return nodes.get(k);};
 const pads=Array.from({length:4},()=>new Element()),body=new Element('body'),root={dataset:{generalGame:'memoire-sequentielle'},querySelectorAll:()=>pads};
 document={body,activeElement:body,getElementById:get,querySelector:()=>root,addEventListener:(name,fn)=>events[name]=fn};
 const math=Object.create(Math);math.random=()=>.5;
 const clock=(fn,ms)=>{timers.push({fn,at:now+ms,id:++id});return id;};
 const start=get('gg-start'),presentation=get('gg-presentation'),step=get('gg-sequence-step'),status=get('gg-status'),score=get('gg-stat1');presentation.value=value;
 vm.runInNewContext(source,{document,window:{PlayBedMotion:{result:(_anchor,kind)=>results.push(kind)}},Math:math,
  localStorage:{getItem:k=>storage[k],setItem:(k,v)=>{writes.push([k,v]);storage[k]=v;}},setTimeout:clock});
 async function tick(ms){const end=now+ms;while(1){timers.sort((a,b)=>a.at-b.at||a.id-b.id);const t=timers[0];if(!t||t.at>end)break;timers.shift();now=t.at;t.fn();await Promise.resolve();await Promise.resolve();}now=end;}
 function key(k,opts={}){let prevented=false;events.keydown({key:k,target:document.activeElement,preventDefault(){prevented=true;},...opts});return prevented;}
 return {get,pads,document,start,presentation,step,status,score,results,writes,storage,tick,key};
}
(async()=>{
 const c=await scenario();c.start.focus();c.start.click();assert.equal(c.status.textContent,'Observe la séquence.');
 assert.ok(c.pads.every(p=>p.attrs['aria-disabled']==='true'));assert.equal(c.presentation.disabled,true);
 assert.equal(c.key('3'),false);c.pads[2].click();assert.equal(c.score.textContent,'0');
 await c.tick(399);assert.equal(c.pads[2].classes.has('flash'),false);
 await c.tick(1);assert.equal(c.pads[2].classes.has('flash'),true);await c.tick(487);assert.equal(c.pads[2].classes.has('flash'),true);
 await c.tick(1);assert.equal(c.pads[2].classes.has('flash'),false);await c.tick(129);assert.equal(c.status.textContent,'Observe la séquence.');
 await c.tick(1);assert.equal(c.status.textContent,'À toi.');assert.equal(c.document.activeElement,c.pads[0]);
 assert.ok(c.pads.every(p=>p.attrs['aria-disabled']==='false'));assert.equal(c.step.textContent,'');
 assert.equal(c.key('3',{repeat:true}),false);assert.equal(c.key('3',{ctrlKey:true}),false);
 assert.equal(c.key('3'),true);assert.equal(c.score.textContent,'1');assert.equal(c.storage['gg-sequence-best'],'1');
 assert.deepEqual(c.writes,[['gg-sequence-best','1']]);assert.equal(c.key('3'),false);
 await c.tick(549);assert.equal(c.status.textContent,'Bien joué !');await c.tick(1);assert.equal(c.status.textContent,'Observe la séquence.');
 c.get('gg-new').click();await c.tick(5000);assert.equal(c.status.textContent,'');assert.equal(c.start.disabled,false);
 assert.ok(c.pads.every(p=>!p.classes.has('flash')&&p.attrs['aria-disabled']==='true'));
 c.presentation.value='announced';c.presentation.listeners.change();assert.equal(c.get('gg-stat2').textContent,'Entraînement');
 c.start.focus();c.start.click();assert.equal(c.status.textContent,'Mémorise les numéros annoncés.');
 await c.tick(1199);assert.equal(c.step.textContent,'');await c.tick(1);assert.equal(c.step.textContent,'Numéro 3, étape 1 sur 1');
 await c.tick(1799);assert.equal(c.pads[2].classes.has('flash'),true);await c.tick(1);await c.tick(299);assert.equal(c.step.textContent,'Numéro 3, étape 1 sur 1');
 assert.equal(c.key('3'),false);await c.tick(1);assert.equal(c.status.textContent,'À toi. Reproduis les numéros.');assert.equal(c.step.textContent,'');
 c.pads[2].click();assert.equal(c.score.textContent,'1');assert.equal(c.storage['gg-sequence-best'],'1');
 await c.tick(550+1200);assert.equal(c.step.textContent,'Numéro 3, étape 1 sur 2');
 await c.tick(2100);assert.equal(c.step.textContent,'Numéro 3, étape 2 sur 2');
 await c.tick(2100);assert.equal(c.step.textContent,'');assert.equal(c.status.textContent,'À toi. Reproduis les numéros.');
 c.pads[1].focus();assert.equal(c.key('3'),true);assert.equal(c.key('3'),true);assert.equal(c.score.textContent,'2');
 assert.deepEqual(c.writes,[['gg-sequence-best','1']],'training never writes classic best, even after beating it');
 const prompts=c.step.textWrites.map(x=>x[1]).filter(Boolean);assert.deepEqual(prompts,['Numéro 3, étape 1 sur 1','Numéro 3, étape 1 sur 2','Numéro 3, étape 2 sur 2']);
 await c.tick(550+1200+2100*3);assert.equal(c.key('1'),true);assert.match(c.status.textContent,/Séquence incorrecte. 2 manches réussies/);
 assert.equal(c.document.activeElement,c.start);assert.equal(c.presentation.disabled,false);assert.equal(c.start.textContent,'Recommencer');
 c.presentation.value='classic';c.presentation.listeners.change();assert.equal(c.get('gg-stat2').textContent,'1');assert.equal(c.score.textContent,'0');
 const stop=await scenario('announced');stop.start.focus();stop.start.click();await stop.tick(1200);assert.notEqual(stop.step.textContent,'');
 stop.get('gg-new').click();await stop.tick(10000);assert.equal(stop.step.textContent,'');assert.equal(stop.status.textContent,'');assert.deepEqual(stop.writes,[]);
 console.log('Memory sequence: classic exact tempo & local record, announced training, repeated steps, live phases, key/focus and reset verified.');
})().catch(err=>{console.error(err);process.exitCode=1;});
