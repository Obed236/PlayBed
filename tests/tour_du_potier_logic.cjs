'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm');
const root=path.join(__dirname,'../studio/games/tour-du-potier');
const R=require(path.join(root,'rules.js'));
test('six profils originaux, 101 mesures, le score dépend de la silhouette entière',()=>{
  assert.equal(R.levels.length,6);assert.equal(new Set(R.levels.map(l=>l.knots.join(','))).size,6);
  for(let i=0;i<6;i++){
    const exact=Array.from({length:R.SAMPLES},(_,j)=>R.target(i,j/(R.SAMPLES-1)));
    assert(exact.every(r=>r>=R.MIN&&r<=R.MAX));assert.equal(R.evaluate(i,exact).score,100);
    const quantized=exact.map(r=>Math.min(R.MAX,r+1.5));assert.equal(R.evaluate(i,quantized).score,100);
    const wrong=exact.map((r,j)=>j===0||j===100?r:Math.max(R.MIN,r-25));
    assert(R.evaluate(i,wrong).score<70);assert.equal(R.evaluate(i,[]),null);
    assert.equal(R.evaluate(i,exact.map((r,j)=>j===50?NaN:r)),null);
  }
});
test('échantillonnage, bornes, gel de l’historique, vitesse modifiable',()=>{
  let s=R.initial();const start=s;
  s=R.step(s,1,.25,'normal');assert(s.radius>start.radius);assert(s.height>0);assert.equal(s.profile[0],start.profile[0]);
  const prior=s.profile.slice();s=R.nudge(s,-1);assert.deepEqual(s.profile,prior);
  const slow=R.step(s,0,.2,'slow'),fast=R.step(s,0,.2,'fast');
  assert(fast.height>slow.height);assert.deepEqual(slow.profile.slice(0,prior.length),prior);
  assert.equal(R.step(s,0,NaN,'normal'),s);assert.equal(R.step(s,0,.1,'invalide'),s);
  for(let i=0;i<100;i++)s=R.step(s,1,.2,'slow');
  assert(s.radius<=R.MAX);assert(s.profile.every(r=>r>=R.MIN&&r<=R.MAX));
});
function axis(s,dt,speed){
  const next=R.target(s.index,Math.min(1,s.height+dt/R.speeds[speed]));
  const e=next-s.radius;return Math.abs(e)<R.RADIAL*dt/2?0:Math.sign(e);
}
test('54 simulations : six formes × trois vitesses × 30/60/120 Hz, score parfait à toutes les fréquences',()=>{
  let count=0,minScore=100;
  for(let i=0;i<6;i++)for(const speed of Object.keys(R.speeds))for(const hz of [30,60,120]){
    let s=R.initial(i);const dt=1/hz;
    for(let f=0;f<(R.speeds[speed]+1)*hz&&!s.done;f++)s=R.step(s,axis(s,dt,speed),dt,speed);
    assert(s.done,'niveau '+i+' '+speed+' '+hz);assert.equal(s.profile.length,101);assert.equal(s.height,1);
    assert(Math.abs(s.t-R.speeds[speed])<1e-6);
    minScore=Math.min(minScore,s.result.score);assert.equal(s.result.score,100,'score '+s.result.score);
    assert.equal(R.step(s,1,dt,speed),s);assert.equal(R.nudge(s,1),s);count++;
  }
  assert.equal(count,54);
});
test('manifeste scellé et contrat autonome',()=>{
  const m=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
  assert.equal(m.design_id,'coordination-profil-continu-rayon-modelage');
  assert.deepEqual(Object.keys(m.files).sort(),['game.js','index.html','rules.js','style.css']);
  for(const [name,hash] of Object.entries(m.files))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,name))).digest('hex'),hash);
  const html=fs.readFileSync(path.join(root,'index.html'),'utf8'),css=fs.readFileSync(path.join(root,'style.css'),'utf8'),js=fs.readFileSync(path.join(root,'game.js'),'utf8');
  for(const v of ['role="status"','aria-live="polite"','<progress','Content-Security-Policy','id="speed"'])assert(html.includes(v));
  for(const v of ['min-height:44px',':focus-visible','#f4f4f1','#151619','#ffcf39','data-theme=light','data-theme=dark'])assert(css.includes(v));
  for(const v of ['pointercancel','lostpointercapture','visibilitychange','cancelAnimationFrame','keyup'])assert(js.includes(v));
  assert(!/https?:\/\//.test(html));
});
test('DOM simulé : commande tenue tactile/clavier, pause, vitesse, six formes, focus et rejeu',()=>{
  const ids=new Map(),paint=new Proxy({}, {get(target,key){if(key==='createLinearGradient')return ()=>({addColorStop(){}});return target[key]||(()=>{});}});
  class El{
    constructor(){this.handlers={};this.dataset={};this.attrs={};this.hidden=false;this.disabled=false;this.textContent='';this.value='normal';}
    addEventListener(k,f){this.handlers[k]=f;}setAttribute(k,v){this.attrs[k]=String(v);}
    getContext(){return paint;}setPointerCapture(){}focus(){doc.activeElement=this;}
    emit(k,e={}){if(!this.disabled||k!=='click')this.handlers[k]?.({preventDefault(){},button:0,...e});}
  }
  const get=id=>{if(!ids.has(id))ids.set(id,new El());return ids.get(id);};
  const controls=['narrow','widen'].map((id,i)=>{const b=get(id);b.dataset.direction=i?'1':'-1';return b;});
  const doc={getElementById:get,querySelectorAll:()=>controls,addEventListener(k,f){this[k]=f;}};
  let active=null,now=0,current;
  const wrapped={...R,initial(i){current=R.initial(i);return current;},step(...args){current=R.step(...args);return current;},nudge(...args){current=R.nudge(...args);return current;}};
  const win={TourDuPotier:wrapped,addEventListener(k,f){this[k]=f;}};
  vm.runInNewContext(fs.readFileSync(path.join(root,'game.js'),'utf8'),{window:win,document:doc,requestAnimationFrame(fn){active=fn;return 1;},cancelAnimationFrame(){active=null;}});
  function tick(){const f=active;active=null;now+=1000/60;f?.(now);}
  function key(k,down=true){doc[down?'keydown':'keyup']({key:k,preventDefault(){}});}
  const play=get('play'),speed=get('speed');assert(controls.every(b=>b.disabled));
  play.emit('click');tick();assert(speed.disabled);
  controls[1].emit('pointerdown',{pointerId:1,pointerType:'touch'});
  const radius=current.radius;tick();assert(current.radius>radius);
  assert(Math.abs(current.radius-radius-R.RADIAL/60)<1e-8);
  controls[1].emit('pointercancel',{pointerId:1});
  const released=current.radius;tick();assert.equal(current.radius,released);
  key('ArrowLeft');tick();assert(current.radius<released);key('ArrowLeft',false);
  play.emit('click');const frozen=current;tick();assert.equal(current,frozen);assert(!speed.disabled);
  speed.value='slow';play.emit('click');tick();tick();assert(current.height>frozen.height);
  key('ArrowRight');tick();win.blur();assert.equal(active,null);assert.equal(play.textContent,'Reprendre');
  const blurred=current;play.emit('click');tick();tick();assert.equal(current.radius,blurred.radius);
  doc.hidden=true;doc.visibilitychange();assert.equal(active,null);doc.hidden=false;
  get('replay').emit('click');assert.equal(current.height,0);speed.value='fast';
  for(let i=0;i<6;i++){
    play.emit('click');tick();
    for(let f=0;f<720&&!current.done;f++){
      key('ArrowLeft',false);key('ArrowRight',false);
      const a=axis(current,1/60,'fast');if(a)key(a<0?'ArrowLeft':'ArrowRight');tick();
    }
    assert(current.done,'niveau DOM '+i);assert.equal(current.result.score,100);
    assert.equal(doc.activeElement,get('next'));assert.equal(get('progress').value,1);get('next').emit('click');
    assert.equal(doc.activeElement,get(i===5?'replay':'play'));
  }
  assert.match(get('status').textContent,/Partie terminée/);
  assert(get('next').hidden);get('replay').emit('click');assert.equal(get('score').textContent,'0 / 600');assert.equal(get('progress').value,0);
});

test('pause même si événement absent, uniquement sur état natif inactif; pas de pause intra-page',()=>{
  const vm=require('node:vm');
  const ids=new Map(),paint=new Proxy({}, {get(target,key){if(key==='createLinearGradient')return ()=>({addColorStop(){}});return target[key]||(()=>{});}});
  class Element{
    constructor(){this.handlers={};this.dataset={};this.attrs={};this.hidden=false;this.disabled=false;this.textContent='';}
    addEventListener(k,f){this.handlers[k]=f;}
    setAttribute(k,v){this.attrs[k]=String(v);}
    getContext(){return paint;}
    setPointerCapture(){}
    focus(){doc.activeElement=this;}
    emit(k,e={}){this.handlers[k]?.({preventDefault(){},button:0,...e});}
  }
  const get=id=>{if(!ids.has(id))ids.set(id,new Element());return ids.get(id);};
  const buttons=['narrow','widen'].map((id,i)=>{const b=get(id);b.dataset={direction:i?'1':'-1'};return b;});
  let pageFocused=true;
  const doc={hidden:false,visibilityState:'visible',hasFocus:()=>pageFocused,getElementById:get,querySelectorAll:()=>buttons,addEventListener(k,f){this[k]=f;}};
  let active=null,now=0,current;
  const wrapped={...R,initial(i){current=R.initial(i);return current;},step(...args){current=R.step(...args);return current;},nudge(...args){current=R.nudge(...args);return current;}};
  const win={TourDuPotier:wrapped,addEventListener(k,f){this[k]=f;}};
  vm.runInNewContext(fs.readFileSync(path.join(root,'game.js'),'utf8'),{window:win,document:doc,requestAnimationFrame(fn){active=fn;return 1;},cancelAnimationFrame(){active=null;}});
  function tick(){const f=active;active=null;now+=1000/60;f?.(now);}
  function key(k,down=true){doc[down?'keydown':'keyup']({key:k,preventDefault(){}});}

  const play=get('play'),restart=get('replay');
  const begin=()=>{play.emit('click');tick();tick();assert.equal(play.textContent,'Pause');assert(current.height>0);};
  const reset=()=>{pageFocused=true;doc.hidden=false;doc.visibilityState='visible';restart.emit('click');assert.equal(play.textContent,'Commencer');};
  begin();key('ArrowLeft');key('ArrowRight');tick();
  // Moving focus between controls or pointer use while the document remains focused.
  buttons[0].focus();doc.focusout?.({relatedTarget:buttons[0]});tick();
  assert.equal(play.textContent,'Pause');
  buttons[1].emit('pointerdown',{pointerId:17,pointerType:'touch'});
  doc.focusout?.({relatedTarget:null});tick();assert.equal(play.textContent,'Pause');
  const frozen=current;pageFocused=false;tick();
  assert.equal(play.textContent,'Reprendre');assert.equal(active,null);
  assert.equal(current,frozen);assert.equal(doc.activeElement,play);
  assert(buttons.every(b=>b.disabled&&b.attrs['aria-pressed']==='false'));
  tick();assert.equal(current,frozen);
  pageFocused=true;play.emit('click');tick();tick();
  assert.equal(current.radius,frozen.radius,'aucune entrée clavier/tactile résiduelle');
  reset();begin();const invisible=current;doc.hidden=true;tick();
  assert.equal(play.textContent,'Reprendre');assert.equal(current,invisible);assert.equal(active,null);
  reset();begin();const hidden=current;doc.visibilityState='hidden';tick();
  assert.equal(play.textContent,'Reprendre');assert.equal(current,hidden);assert.equal(active,null);
  reset();begin();const lost=current;pageFocused=false;doc.focusout?.({relatedTarget:null});
  assert.equal(current,lost);assert.equal(play.textContent,'Reprendre');assert.equal(active,null);
  reset();begin();const pageHidden=current;win.pagehide();assert.equal(current,pageHidden);assert.equal(play.textContent,'Reprendre');
  reset();play.emit('click');pageFocused=false;tick();assert.equal(current.height,0);assert.equal(play.textContent,'Reprendre');
  reset();assert.deepEqual(current,R.initial());
});
test('actions avec largeur et retour à la ligne sûrs, seuil statique toutes tailles',()=>{
  const css=fs.readFileSync(path.join(root,'style.css'),'utf8');
  assert(css.includes('.actions{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,135px),1fr));gap:8px}'));
  const actions=css.match(/\.actions button\{([^}]*)\}/)[1];
  for(const token of ['width:100%','min-width:44px','min-height:44px','white-space:normal','overflow-wrap:anywhere'])assert(actions.includes(token));
  for(const width of [320,390,430,720,844,932]){
    const outer=Math.min(width,760)-2*Math.max(12,Math.min(width*.04,25));
    // Actions may be inside the padded panel; allow the tighter content width.
    const available=outer-2*(Math.max(9,Math.min(width*.025,16))+1);
    const tracks=Math.max(1,Math.floor((available+8)/(135+8)));
    const columns=(available-(tracks-1)*8)/tracks;
    assert(columns>=135,JSON.stringify({width,available,tracks,columns}));
  }
});
