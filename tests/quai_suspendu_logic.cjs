'use strict';
const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.join(__dirname,'../studio/games/quai-suspendu');
const R=require(path.join(root,'rules.js'));
test('les treuils sont indépendants, déplacements bornés, pas de temps invalide rejetés',()=>{
  const start=R.initial();
  const moved=R.step(start,[1,0],.1);
  assert(moved.ends[0]>start.ends[0]);assert.equal(moved.ends[1],start.ends[1]);
  const right=R.step(start,[0,-1],.1);
  assert(right.ends[1]<start.ends[1]);assert.equal(right.ends[0],start.ends[0]);
  assert.equal(R.step(start,[1,1],NaN),start);assert.equal(R.step(start,[1,1],-1),start);
  let s=start;
  for(let i=0;i<200;i++)s=R.step(s,[-1,1],.25);
  assert.deepEqual(s.ends,[R.MIN,R.MAX]);
  const n=R.nudge(start,1,1);assert.equal(n.ends[0],start.ends[0]);assert(n.ends[1]>start.ends[1]);
  assert.equal(R.nudge(start,3,1),start);
});
function track(s,dt){
  const next=R.targets(s.index,s.t+dt);
  const axes=s.ends.map((y,i)=>Math.abs(y-next[i])<R.SPEED*dt/2?0:Math.sign(next[i]-y));
  return R.step(s,axes,dt);
}
test('maintien réellement simultané, rupture remet à zéro, pas de victoire instantanée',()=>{
  let s=R.initial();s={...s,ends:R.targets(0,0)};
  assert(R.contacts(s).every(Boolean));
  for(let i=0;i<45;i++)s=track(s,1/60);
  assert(s.hold>.70&&s.hold<1);assert.equal(s.won,false);
  // Déplacement hors de la zone gauche : perte immédiate, même si le côté droit reste aligné.
  const before=s;
  s=R.step({...s,ends:[R.MIN,s.ends[1]]},[0,0],1/60);
  assert.equal(s.hold,0);assert.equal(s.won,false);
  assert(R.contacts(s)[1]);assert(!R.contacts(s)[0]);
  s=before;
  for(let i=0;i<18;i++)s=track(s,1/60);
  assert(s.won);assert.equal(s.hold,1);
  assert.equal(R.step(s,[1,1],.25),s);
});
test('les six amarrages sont réalisables avec une commande indépendante, à 30/60/120 Hz',()=>{
  assert.equal(R.levels.length,6);
  assert(R.levels.every((l,i)=>i===0||l.tolerance< R.levels[i-1].tolerance));
  for(let i=0;i<R.levels.length;i++){
    for(const hz of [30,60,120]){
      let s=R.initial(i);
      for(let f=0;f<30*hz&&!s.won;f++)s=track(s,1/hz);
      assert(s.won,'échec niveau '+(i+1)+' fréquence '+hz);
      assert(s.t>=1);assert.equal(s.hold,1);assert(R.contacts(s).every(Boolean));
    }
  }
});
test('manifeste scellé et interface autonome',()=>{
  const m=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
  assert.equal(m.design_id,'treuils-independants-amarrage-double');
  assert.deepEqual(Object.keys(m.files).sort(),['game.js','index.html','rules.js','style.css']);
  for(const [name,hash] of Object.entries(m.files))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,name))).digest('hex'),hash);
  const html=fs.readFileSync(path.join(root,'index.html'),'utf8'),css=fs.readFileSync(path.join(root,'style.css'),'utf8'),js=fs.readFileSync(path.join(root,'game.js'),'utf8');
  for(const marker of ['role="status"','aria-live="polite"','<progress','pointer','Treuil gauche','Treuil droit'])assert((html+js).includes(marker));
  for(const marker of ['min-height:44px',':focus-visible','#f4f4f1','#151619','#ffcf39','data-theme=light','data-theme=dark'])assert(css.includes(marker));
  for(const marker of ['pointercancel','lostpointercapture','visibilitychange','cancelAnimationFrame','keyup'])assert(js.includes(marker));
});
test('DOM simulé : multitouch, clavier simultané, pause, perte de focus, progression et rejeu',()=>{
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
  const buttons=['left-up','left-down','right-up','right-down'].map((id,i)=>{const b=get(id);b.dataset={side:String(i>>1),direction:i%2?'1':'-1'};return b;});
  const doc={getElementById:get,querySelectorAll:()=>buttons,addEventListener(k,f){this[k]=f;}};
  let active=null,now=0,current;
  const wrapped={...R,initial(i){current=R.initial(i);return current;},step(...args){current=R.step(...args);return current;},nudge(...args){current=R.nudge(...args);return current;}};
  const win={QuaiSuspendu:wrapped,addEventListener(k,f){this[k]=f;}};
  vm.runInNewContext(fs.readFileSync(path.join(root,'game.js'),'utf8'),{window:win,document:doc,requestAnimationFrame(fn){active=fn;return 1;},cancelAnimationFrame(){active=null;}});
  function tick(){const f=active;active=null;now+=1000/60;f?.(now);}
  function key(k,down=true){doc[down?'keydown':'keyup']({key:k,preventDefault(){}});}
  const play=get('play');
  assert(buttons.every(b=>b.disabled));play.emit('click');tick();
  buttons[1].emit('pointerdown',{pointerId:1,pointerType:'touch'});
  buttons[3].emit('pointerdown',{pointerId:2,pointerType:'touch'});
  const both=[...current.ends];tick();assert(current.ends.every((y,i)=>y>both[i]));
  buttons[1].emit('pointercancel',{pointerId:1});buttons[3].emit('lostpointercapture',{pointerId:2});
  const still=[...current.ends];tick();assert.deepEqual(current.ends,still);
  key('2');key('ArrowDown');tick();assert(current.ends.every((y,i)=>y>still[i]));
  play.emit('click');const frozen=current;tick();assert.equal(current,frozen);assert(buttons.every(b=>b.disabled));
  play.emit('click');tick();tick();assert.deepEqual(current.ends,frozen.ends);
  win.blur();assert.equal(active,null);assert.equal(play.textContent,'Reprendre');
  get('restart').emit('click');assert.equal(current.t,0);
  for(let i=0;i<6;i++){
    play.emit('click');tick();
    for(let f=0;f<1800&&!current.won;f++){
      const target=R.targets(i,current.t+1/60);
      const groups=[['1','2'],['ArrowUp','ArrowDown']];
      for(let j=0;j<2;j++){
        groups[j].forEach(k=>key(k,false));
        const error=target[j]-current.ends[j];if(Math.abs(error)>R.SPEED/120)key(groups[j][error<0?0:1]);
      }
      tick();
    }
    assert(current.won,'échec DOM niveau '+(i+1));assert.equal(doc.activeElement,get('next'));
    assert.equal(get('hold').value,1);get('next').emit('click');
    assert.equal(doc.activeElement,get(i===5?'restart':'play'));
  }
  assert(get('next').hidden);assert.match(get('status').textContent,/Six amarrages réussis/);
  get('restart').emit('click');assert.equal(get('level').textContent,'1 / 6');
  assert.equal(get('hold').value,0);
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
  const buttons=['left-up','left-down','right-up','right-down'].map((id,i)=>{const b=get(id);b.dataset={side:String(i>>1),direction:i%2?'1':'-1'};return b;});
  let pageFocused=true;
  const doc={hidden:false,visibilityState:'visible',hasFocus:()=>pageFocused,getElementById:get,querySelectorAll:()=>buttons,addEventListener(k,f){this[k]=f;}};
  let active=null,now=0,current;
  const wrapped={...R,initial(i){current=R.initial(i);return current;},step(...args){current=R.step(...args);return current;},nudge(...args){current=R.nudge(...args);return current;}};
  const win={QuaiSuspendu:wrapped,addEventListener(k,f){this[k]=f;}};
  vm.runInNewContext(fs.readFileSync(path.join(root,'game.js'),'utf8'),{window:win,document:doc,requestAnimationFrame(fn){active=fn;return 1;},cancelAnimationFrame(){active=null;}});
  function tick(){const f=active;active=null;now+=1000/60;f?.(now);}
  function key(k,down=true){doc[down?'keydown':'keyup']({key:k,preventDefault(){}});}

  const play=get('play'),restart=get('restart');
  const begin=()=>{play.emit('click');tick();tick();assert.equal(play.textContent,'Pause');assert(current.t>0);};
  const reset=()=>{pageFocused=true;doc.hidden=false;doc.visibilityState='visible';restart.emit('click');assert.equal(play.textContent,'Commencer');};
  begin();key('2');key('ArrowDown');tick();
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
  assert.deepEqual(current.ends,frozen.ends,'aucune entrée clavier/tactile résiduelle');
  reset();begin();const invisible=current;doc.hidden=true;tick();
  assert.equal(play.textContent,'Reprendre');assert.equal(current,invisible);assert.equal(active,null);
  reset();begin();const hidden=current;doc.visibilityState='hidden';tick();
  assert.equal(play.textContent,'Reprendre');assert.equal(current,hidden);assert.equal(active,null);
  reset();begin();const lost=current;pageFocused=false;doc.focusout?.({relatedTarget:null});
  assert.equal(current,lost);assert.equal(play.textContent,'Reprendre');assert.equal(active,null);
  reset();begin();const pageHidden=current;win.pagehide();assert.equal(current,pageHidden);assert.equal(play.textContent,'Reprendre');
  reset();play.emit('click');pageFocused=false;tick();assert.equal(current.t,0);assert.equal(play.textContent,'Reprendre');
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
