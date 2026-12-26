'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const R=require('../studio/games/rosace-des-eclats/rules.js');
const source=fs.readFileSync(require.resolve('../studio/games/rosace-des-eclats/game.js'),'utf8');
function model(value='timed',level=0,seed=12){
  let focused,now=0,id=0;const tasks=new Map(),captured=new Map(),el=new Map();
  class Element{
    constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.value=undefined;this._text='';this.hidden=false;this.disabled=false;}
    set textContent(t){this._text=String(t);}get textContent(){return this._text;}
    add(o){this.children.push(o);if(this.value===undefined)this.value=o.value;}
    addEventListener(event,handler){this.handlers[event]=handler;}
    setAttribute(k,v){this.attrs[k]=String(v);}
    focus(){focused=this;}
    click(){if(!this.disabled){this.focus();this.handlers.click?.();}}
    closest(){return null;}
  }
  const get=id=>{if(!el.has(id))el.set(id,new Element());return el.get(id);};
  const document=new Element(),window=new Element();document.getElementById=get;document.hidden=false;window.Rosace=R;
  get('mode').value=value;get('level').value=String(level);
  const math=Object.create(Math);math.random=()=>seed/4294967296;
  const add=(fn,ms,type)=>{const n=++id,t={fn,at:now+Math.max(0,ms),type};tasks.set(n,t);captured.set(n,t);return n;};
  const context=vm.createContext({document,window,Option:class {constructor(name,value){this.textContent=name;this.value=value;}},Math:math,
    performance:{now:()=>now},setTimeout:(fn,ms)=>add(fn,ms,'timeout'),clearTimeout:n=>tasks.delete(n),requestAnimationFrame:fn=>add(fn,16,'frame'),cancelAnimationFrame:n=>tasks.delete(n)});
  vm.runInContext(source,context);
  function tick(ms){const end=now+ms;while(1){const next=[...tasks.entries()].filter(([,t])=>t.at<=end).sort((a,b)=>a[1].at-b[1].at||a[0]-b[0])[0];if(!next)break;const [k,t]=next;tasks.delete(k);now=Math.max(now,t.at);t.fn(now);}now=end;}
  function key(key,target=get('stay'),opts={}){let prevented=false;document.handlers.keydown({key,target,preventDefault(){prevented=true;},...opts});return prevented;}
  function hidden(v){document.hidden=v;document.handlers.visibilitychange();}
  return {get,document,window,tasks,captured,tick,key,hidden,focused:()=>focused,skip:ms=>{now+=ms;}};
}
const button=choice=>['left','stay','right'][choice+1];
function desired(state){return [-1,0,1].find(a=>state.waves[state.index].tokens.every(t=>R.symbolAt(t.dir,R.mod(state.orientation+a))===t.symbol));}
const getWave=m=>m.get('wave').textContent;
// Real timing of the production UI with a virtual monotonic clock. No browser
// or actual wall-time claim. Pressing two rotations only replaces the choice.
{
 const m=model(),s=R.start(0,'timed',12),correct=desired(s),g=m.get;
 assert.equal(getWave(m),'1 / 12');assert.equal(m.tasks.size,0);assert.equal(g('result').dataset.state,'idle');
 g('toggle').click();assert.equal(m.focused(),g('stay'));assert.equal(g('result').dataset.state,'running');
 g('left').click();g('right').click();assert.equal(g('right').attrs['aria-pressed'],'true');assert.equal(g('left').attrs['aria-pressed'],'false');
 g(button(correct)).click();assert.equal(m.focused(),g(button(correct)));m.tick(1399);assert.equal(getWave(m),'1 / 12');assert.equal(g('score').textContent,'0');
 m.tick(1);const after=R.resolve(s,correct).state;assert.equal(getWave(m),'2 / 12');assert.equal(g('score').textContent,String(after.score));assert.equal(m.focused(),g(button(correct)));assert.equal(g('stay').attrs['aria-pressed'],'true');
 // The remaining time really freezes, foreground return is not auto resume.
 const c=desired(after);g(button(c)).click();m.tick(400);m.hidden(true);assert.equal(g('result').dataset.state,'paused');assert.equal(m.tasks.size,0);const left=g('clock').value;assert.equal(left,1000);m.tick(10000);m.hidden(false);m.tick(10000);assert.equal(getWave(m),'2 / 12');assert.equal(g('clock').value,left);assert.equal(g(button(c)).attrs['aria-pressed'],'true');
 g('toggle').click();m.tick(999);assert.equal(getWave(m),'2 / 12');m.tick(1);assert.equal(getWave(m),'3 / 12');
 const stale=[...m.tasks.entries()].find(([,t])=>t.type==='timeout')[1].fn;
 g('reset').click();assert.equal(m.tasks.size,0);assert.equal(getWave(m),'1 / 12');stale();assert.equal(getWave(m),'1 / 12');m.tick(20000);assert.equal(g('score').textContent,'0');
}
// Delayed timer callbacks may consume one wave, not fast-forward or accept a
// retroactive rotation at the expired deadline; the next deadline is fresh.
{
 const m=model(),g=m.get,s=R.start(0,'timed',12);g('toggle').click();const wanted=desired(s),wrong=[-1,0,1].find(a=>a!==wanted);g(button(wrong)).click();m.skip(6000);g(button(wanted)).click();
 assert.equal(getWave(m),'2 / 12');assert.equal(g('lives').textContent,'2 / 3');assert.equal(g('score').textContent,'0');assert.match(g('feedback').textContent,/réalignée/);
 m.tick(1399);assert.equal(getWave(m),'2 / 12');m.tick(1);assert.equal(getWave(m),'3 / 12');
 m.window.handlers.pagehide();assert.equal(g('result').dataset.state,'paused');m.tick(10000);assert.equal(getWave(m),'3 / 12');
}
// Timed loss stops the actual timer and ignores stale callbacks after terminal.
{
 const m=model(),g=m.get;let s=R.start(0,'timed',12);g('toggle').click();
 for(let i=0;i<3;i++){const wrong=[-1,0,1].find(a=>a!==desired(s));g(button(wrong)).click();s=R.resolve(s,wrong).state;m.tick(1400);}
 assert.equal(s.status,'lost');assert.equal(g('result').dataset.state,'lost');assert.equal(g('lives').textContent,'0 / 3');assert.equal(m.tasks.size,0);assert.equal(m.focused(),g('reset'));
 for(const t of m.captured.values())t.fn();m.tick(20000);assert.equal(getWave(m),'3 / 12');assert.equal(g('score').textContent,'0');assert.equal(m.tasks.size,0);
}
// Step-by-step has the same rules without timers, a stable focus across a
// complete perfect run, and a hard lock after victory or defeat.
for(const terminal of ['won','lost']){
 const m=model('step',2,45),g=m.get;let s=R.start(2,'step',45);
 assert.equal(g('score-label').textContent,'Points indicatifs');assert.ok(g('clock').hidden);assert.equal(m.tasks.size,0);g('toggle').click();
 while(s.status==='playing'){
   const correct=desired(s),choice=terminal==='won'?correct:[-1,0,1].find(a=>a!==correct);
   assert.equal(getWave(m),(s.index+1)+' / 20');assert.equal(m.key('ArrowRight',g('stay'),{repeat:true}),false);assert.equal(m.key('ArrowLeft',g('stay'),{ctrlKey:true}),false);assert.equal(m.key('ArrowRight',{closest:()=>true}),false);
   const arrow=['ArrowLeft','ArrowDown','ArrowRight'][choice+1];assert.equal(m.key(arrow),true);assert.equal(g(button(choice)).attrs['aria-pressed'],'true');m.tick(100000);assert.equal(getWave(m),(s.index+1)+' / 20');
   g('step').click();s=R.resolve(s,choice).state;assert.equal(g('score').textContent,String(s.score));assert.equal(g('lives').textContent,s.lives+' / 3');if(s.status==='playing')assert.equal(m.focused(),g('step'));
 }
 assert.equal(s.status,terminal);assert.equal(g('result').dataset.state,terminal);assert.equal(m.focused(),g('reset'));assert.equal(m.tasks.size,0);assert.ok(g('toggle').disabled&&g('left').disabled&&g('step').disabled);
 const before=getWave(m);g('step').click();m.tick(100000);assert.equal(getWave(m),before);g('reset').click();assert.equal(g('result').dataset.state,'idle');assert.equal(getWave(m),'1 / 20');
}
console.log('Rosace UI : choix unique, délai borné, pause/visibilité, reset race, focus stable, pas à pas et fins verrouillées vérifiés.');
