/* Motion is strictly presentational: no timers gate turns, requests or input.
 * Track semantic changes rather than DOM recreation (online polling and
 * selections frequently rebuild entire boards). Never inspect hidden hands. */
(() => {
  'use strict';
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const enabled = () => !reduced.matches && !document.hidden && typeof Element.prototype.animate === 'function';
  let resetEpoch=0;
  const EASE = 'cubic-bezier(.18,.78,.28,1)';
  const running = new WeakMap(), canvasState = new WeakMap(), lastScore = new WeakMap();
  const flights=new Set(), byTarget=new WeakMap(), activeEffects=new Set();
  let flightLayer=null;
  function release(f, cancel=true){
    if(!flights.delete(f))return;
    if(byTarget.get(f.target)===f){
      byTarget.delete(f.target);f.target.removeAttribute('data-motion-in-transit');
    }
    if(cancel)f.animation?.cancel();
    f.ghost.remove();
    if(!flights.size&&flightLayer){flightLayer.remove();flightLayer=null;}
  }
  function stop(el){
    for(const f of [...flights])if(f.target===el)release(f);
    const animation=running.get(el);if(animation){activeEffects.delete(animation);animation.cancel();}running.delete(el);
  }
  function clearFlights(){for(const f of [...flights])release(f);}
  function clearEffects(){for(const animation of [...activeEffects])animation.cancel();activeEffects.clear();}
  window.addEventListener('resize',clearFlights,{passive:true});
  window.addEventListener('scroll',clearFlights,{passive:true,capture:true});
  document.addEventListener('visibilitychange',clearFlights);
  document.addEventListener('fullscreenchange',clearFlights);
  if(reduced.addEventListener)reduced.addEventListener('change',()=>{clearFlights();if(reduced.matches)clearEffects();});
  document.addEventListener('pagehide',clearFlights);
  function transfer(f,el){
    if(f.target===el)return;
    if(byTarget.get(f.target)===f){byTarget.delete(f.target);f.target.removeAttribute('data-motion-in-transit');}
    const other=byTarget.get(el);if(other&&other!==f)release(other);
    f.target=el;byTarget.set(el,f);el.setAttribute('data-motion-in-transit','');
  }
  // Only decorative nodes may change geometry. Include disabled controls and
  // roving-tabindex targets: a roll or turn can re-enable them before the
  // animation finishes. A wrapper containing any of these controls is also a
  // hit area, so shrinking the wrapper is just as unsafe as shrinking a button.
  const roles=['button','link','checkbox','radio','switch','tab','option','menuitem','menuitemcheckbox','menuitemradio',
    'slider','spinbutton','textbox','searchbox','combobox','treeitem','gridcell'];
  const interactiveSelector='button,input,select,textarea,a[href],area[href],summary,label,[tabindex],[contenteditable]:not([contenteditable="false"]),audio[controls],video[controls],'+
    roles.map(role=>'[role~="'+role+'"]').join(',');
  // A denylist misses CSS shorthands, logical dimensions, motion paths,
  // custom properties and kebab-case keys. Only retain properties that
  // cannot move or resize these targets, or change their pointer behavior.
  const visualKeys=new Set(['opacity','filter','color','background-color','border-color','outline-color','box-shadow','text-shadow']);
  const timingKeys=new Set(['offset','easing','composite']);
  const cssKey=key=>key.replace(/[A-Z]/g,ch=>'-'+ch.toLowerCase());
  function safeFrames(el,frames){
    if(!frames)return frames;
    const containsControl=Boolean(el.querySelector(interactiveSelector));
    if(!el.matches(interactiveSelector)&&!containsControl)return frames;
    // A filter on an ancestor creates a containing block for fixed-position
    // descendants. Use opacity/colour instead on any wrapper with targets.
    const visual=key=>visualKeys.has(cssKey(key))&&(!containsControl||cssKey(key)!=='filter');
    const keep=key=>timingKeys.has(key)||visual(key);
    const strip=frame=>Object.fromEntries(Object.entries(frame).filter(([key])=>keep(key)));
    const hasUnsafe=frame=>Object.keys(frame).some(key=>!keep(key));
    if(Array.isArray(frames)){
      if(!frames.some(hasUnsafe))return frames;
      const cleaned=frames.map(strip);
      if(!cleaned.some(frame=>Object.keys(frame).some(visual))) {
        if(cleaned.length===1)return [{opacity:.82},{...cleaned[0],opacity:1}];
        cleaned.forEach((frame,i)=>{frame.opacity=i===0?.82:1;});
      }
      return cleaned;
    }
    if(!hasUnsafe(frames))return frames;
    const cleaned=strip(frames);
    if(!Object.keys(cleaned).some(visual))
      cleaned.opacity=Array.from({length:Math.max(2,...Object.values(frames).map(value=>Array.isArray(value)?value.length:1))},(_,i)=>i===0?.82:1);
    return cleaned;
  }
  function effect(el, frames, options={}) {
    if (!enabled() || !el?.isConnected) return;
    stop(el);
    try {
      const a=el.animate(safeFrames(el,frames),{duration:180,easing:EASE,...options});
      running.set(el,a);activeEffects.add(a);
      const finish=()=>{activeEffects.delete(a);if(running.get(el)===a)running.delete(el);};
      a.onfinish=finish;a.oncancel=finish;
      return a;
    } catch (_) { /* Older browsers keep the exact final state. */ }
  }
  const pop=(el,delay=0)=>effect(el,[{scale:'.84',opacity:.68},{scale:'1.045',opacity:1,offset:.72},{scale:'1',opacity:1}],{duration:210,delay});
  const reveal=(el,delay=0)=>effect(el,[{opacity:.55,translate:'0 5px'},{opacity:1,translate:'0 0'}],{duration:190,delay});
  const flash=(el,delay=0)=>effect(el,[{filter:'brightness(1.34)'},{filter:'brightness(1)'}],{duration:240,delay});
  // Use an inert, visual-only copy above the grid. Translating a child of a
  // destination cell moves it underneath adjacent stacking contexts (and
  // clips it in some Safari layouts). The real final cell remains in place,
  // focusable and interactive; it is merely transparent during the flight.
  // Freeze the visible appearance, including SVG strokes, card decoration
  // and pseudo-elements, without copying interactive identity or listeners.
  const paintProps=('display position top right bottom left width height min-width min-height max-width max-height box-sizing margin padding border border-top border-right border-bottom border-left border-radius background background-color background-image background-position background-size background-repeat box-shadow color font font-size font-weight font-style line-height letter-spacing text-align text-decoration text-transform text-shadow white-space vertical-align align-items align-content align-self justify-content justify-items flex flex-direction flex-wrap gap grid-template-columns grid-template-rows grid-area overflow opacity filter clip-path transform transform-origin scale rotate translate fill fill-opacity fill-rule stroke stroke-width stroke-linecap stroke-linejoin stroke-opacity stroke-dasharray stroke-dashoffset vector-effect object-fit object-position').split(' ');
  function copyPaint(style,to){
    for(const prop of paintProps){
      const value=style.getPropertyValue(prop);if(value)to.style.setProperty(prop,value);
    }
    to.style.setProperty('animation','none','important');to.style.setProperty('transition','none','important');
    to.style.setProperty('pointer-events','none','important');
  }
  function visualCopy(source){
    const clone=source.cloneNode(true);
    function freeze(from,to){
      if(from.nodeType!==1)return;
      copyPaint(getComputedStyle(from),to);
      for(const attr of [...to.attributes]){
        if(attr.name==='id'||attr.name==='class'||attr.name==='name'||attr.name==='tabindex'||attr.name==='role'||attr.name==='draggable'||attr.name.startsWith('aria-')||attr.name.startsWith('data-')||attr.name.startsWith('on'))to.removeAttribute(attr.name);
      }
      const originals=[...from.children],copies=[...to.children];
      originals.forEach((c,i)=>freeze(c,copies[i]));
      if(from.namespaceURI==='http://www.w3.org/1999/xhtml'){
        for(const pseudo of ['::before','::after']){
          const style=getComputedStyle(from,pseudo),content=style.content;
          if(!content||content==='none'||content==='normal')continue;
          const part=document.createElement('span');copyPaint(style,part);
          if(/^["'].*["']$/.test(content))part.textContent=content.slice(1,-1);
          if(pseudo==='::before')to.prepend(part);else to.append(part);
        }
      }
    }
    freeze(source,clone);
    return clone;
  }
  function snapshot(el){
    if(!enabled()||!visible(el))return null;
    const r=el.getBoundingClientRect();
    let copy=visualCopy(el);
    if(el.namespaceURI==='http://www.w3.org/2000/svg'&&el.localName!=='svg'){
      // An SVG polygon is not drawable when detached from its SVG viewport.
      const bounds=el.getBBox(),svg=document.createElementNS(el.namespaceURI,'svg');
      svg.setAttribute('viewBox',[bounds.x,bounds.y,bounds.width||1,bounds.height||1].join(' '));
      svg.setAttribute('preserveAspectRatio','none');svg.style.overflow='visible';svg.append(copy);copy=svg;
    }
    return {copy,rect:{left:r.left,top:r.top,width:r.width,height:r.height},kind:el.getAttribute('class')||'',key:el.dataset.motionKey||''};
  }
  function layer(){
    if(!flightLayer){
      flightLayer=document.createElement('div');flightLayer.className='pb-motion-flight-layer';flightLayer.setAttribute('aria-hidden','true');flightLayer.setAttribute('inert','');
      (document.fullscreenElement||document.body).append(flightLayer);
    }return flightLayer;
  }
  function fly(el,source,dx,dy,options={}){
    if(!enabled()||!el?.isConnected||!source||(!dx&&!dy&&!options.via?.length&&!options.allowStationary))return;
    const r=el.getBoundingClientRect();
    if(!r.width||!r.height)return;
    const ghost=document.createElement('div');ghost.className='pb-motion-flight';ghost.dataset.motionKind=source.kind;ghost.dataset.motionKey=source.key;
    Object.assign(ghost.style,{left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px'});
    const copy=source.copy;
    Object.assign(copy.style,{position:'relative',inset:'auto',margin:'0',width:'100%',height:'100%',minWidth:'0',minHeight:'0',maxWidth:'none',maxHeight:'none',transform:'none',translate:'none',scale:'none',rotate:'none'});
    ghost.append(copy);layer().append(ghost);
    const points=[[dx,dy],...(options.via||[]),[0,0]];
    const distances=points.slice(1).map((p,i)=>Math.hypot(p[0]-points[i][0],p[1]-points[i][1]));
    const total=distances.reduce((a,b)=>a+b,0)||1;
    ghost.style.transformOrigin='top left';
    let length=0;
    const sx=source.rect.width/r.width,sy=source.rect.height/r.height;
    const frames=points.map((p,i)=>{
      if(i)length+=distances[i-1];
      const offset=i===points.length-1?1:length/total;
      return {transform:'translate3d('+p[0]+'px,'+p[1]+'px,0) scale('+(sx+(1-sx)*offset)+','+(sy+(1-sy)*offset)+')',offset};
    });
    const duration=options.duration||Math.min(780,Math.max(260,240+total*.64+(points.length-2)*85));
    const f={target:el,ghost,animation:null};
    flights.add(f);
    if(!options.decoration){byTarget.set(el,f);el.setAttribute('data-motion-in-transit','');}
    try{
      f.animation=ghost.animate(frames,{duration,easing:points.length>2?'linear':'cubic-bezier(.25,.65,.35,1)',fill:'both'});
      f.animation.finished.then(()=>release(f,false),()=>release(f,false));return f.animation;
    }catch(_){release(f);}
  }
  function slide(el,dx,dy,options={}){
    if(!enabled()||!el?.isConnected)return;
    stop(el);
    return fly(el,snapshot(el),dx,dy,options);
  }
  // 2048 and other exact moves can freeze the pre-move appearance as well.
  async function settle(){
    if(!enabled())return;
    // Rendering the intermediate authoritative snapshot gives the viewer time
    // to see each turn. No requests, rules or timers depend on this promise.
    await Promise.race([new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))),new Promise(r=>setTimeout(r,80))]);
    if(!enabled())return;
    const pending=[...flights].map(f=>f.animation?.finished.catch(()=>{})).filter(Boolean);
    if(pending.length)await Promise.race([Promise.all(pending),new Promise(r=>setTimeout(r,820))]);
    else await new Promise(r=>setTimeout(r,170));
  }
  function slideFrom(el,source,options={}){
    if(!source||!enabled()||!el?.isConnected)return;
    if(!options.decoration)stop(el);
    const r=el.getBoundingClientRect();
    return fly(el,source,source.rect.left-r.left,source.rect.top-r.top,options);
  }
  const flip=(el,delay=0)=>effect(el,[{scale:'1 .12',opacity:.7},{scale:'1 1',opacity:1}],{duration:230,delay});
  const touchRoot = [
    '.play-shell','.party[data-role]','.av-shell','.im-room-grid','.ludo-shell',
    '.ag-shell','.bp-shell','.classics-shell','.strategy-shell','.nc-shell','.tt-shell','.tabletop-shell','.cc-shell',
    '.classic-shell','.brain-shell','.plus-shell','.wl-shell','.gg-shell','.casual-shell','.puzzle-shell',
    '.action-arcade','.ma','.sa','.sc'
  ].join(',');
  document.querySelectorAll(touchRoot).forEach(el=>el.classList.add('pb-motion-game'));
  const resets='.ag-rematch,.bp-rematch,.classics-rematch,.strategy-rematch,#nc-rematch,#cc-new,#cc-again,#tt-again,#brain-reset,#classic-new,#plus-reset,#wl-new,#gg-new,#puzzle-new,#casual-reset,[data-mode]';
  document.addEventListener('click',e=>{if(e.target.closest?.(resets)?.closest('.pb-motion-game')){resetEpoch++;clearFlights();}},true);
  document.addEventListener('change',e=>{if(e.target.matches?.('select')&&e.target.closest('.pb-motion-game')){resetEpoch++;clearFlights();}},true);
  function visible(el) { return !!el && !el.closest('[hidden]') && el.getClientRects().length>0; }
  const near=(a,b)=>Math.abs(a.x-b.x)<2 && Math.abs(a.y-b.y)<2;
  const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
  const meaningfulClasses = /^(is-(filled|cross|conflict|powered|given|revealed|flagged|mine|facedown|done)|marked|good|maybe|miss|hit|sunk|ship|correct|wrong|win|active|is-active|found|player|finished|red|black|white|king|p[12])$/;
  function stamp(el) {
    return [el.dataset.motionKey||'',el.dataset.value||'',el.dataset.gem||'',el.dataset.count||'',el.dataset.type||'',(el.matches('input')?el.value:el.textContent).trim().slice(0,160),
      [...el.classList].filter(c=>meaningfulClasses.test(c)).sort().join(' '),
      el.style.getPropertyValue('--rot')||'',el.style.getPropertyValue('--rotation')||''].join('|');
  }
  function rect(el,anchor) {
    const b=el.getBoundingClientRect();
    return {x:b.left-anchor.left,y:b.top-anchor.top,w:b.width,h:b.height};
  }
  // A group has a stable outer board, even when its cells are recreated.
  // Moves are matched by visible piece identity, never by private state.
  // Exact-location matches take priority, then the nearest unmatched piece.
  function watch(scope,selector,kind='cell',key=stamp) {
    const host=document.querySelector(scope);if(!host)return;
    let last=null,frame=0;
    const discard=()=>{for(const x of last?.items||[]){const f=byTarget.get(x.el);if(f)release(f);}last=null;};
    function tick() {
      frame=0;
      if(!visible(host)){discard();return;}
      if((scope==='#tt-match'&&visible(document.getElementById('tt-handoff')))||(scope==='.nc-play'&&visible(document.getElementById('nc-handoff')))){discard();return;}
      const anchor=host.getBoundingClientRect();
      const lastByNode=new Map(last?.items.map(x=>[x.el,x])||[]);
      let items=Array.from(host.querySelectorAll(selector)).filter(visible).map((el,i)=>{
        const sig=key(el);
        const old=lastByNode.get(el);
        const pos=old&&running.has(el)?old.pos:rect(el,anchor);
        return {el,i,sig,pos,slot:el.closest('[data-index]')?.dataset.index};
      });
      const previous=last;
      last={items,w:anchor.width,h:anchor.height,epoch:resetEpoch};
      if(!previous||previous.epoch!==resetEpoch||!enabled()||Math.abs(previous.w-anchor.width)>3||Math.abs(previous.h-anchor.height)>Math.max(24,anchor.height*.35)){
        for(const x of previous?.items||[]){const f=byTarget.get(x.el);if(f)release(f);}return;
      }
      if(kind==='move'){
        const before=previous.items.slice(),after=items.slice();
        for(let i=after.length-1;i>=0;i--){
          const index=before.findIndex(x=>x.sig===after[i].sig&&near(x.pos,after[i].pos));
          if(index>=0){
            const old=before[index],f=byTarget.get(old.el);
            if(f)transfer(f,after[i].el);
            before.splice(index,1);after.splice(i,1);
          }
        }
        // A fresh deal or rematch is not a long sequence of false moves.
        if(after.length>Math.max(10,Math.ceil(items.length*.65))) {
          for(const x of before){const f=byTarget.get(x.el);if(f)release(f);}
          reveal(host);return;
        }
        after.forEach((now,i)=>{
          let path=[];
          try{path=JSON.parse(now.el.dataset.motionPath||'[]').map(String);}catch(_){}
          // A declared real path disambiguates identical pieces and handles
          // promotion (a pawn turning into a queen or a crowned disc).
          const explicit=path.length>1&&path.at(-1)===now.slot?before.findIndex(x=>path.slice(0,-1).includes(x.slot)&&(x.sig===now.sig||now.el.dataset.motionPromote===x.sig)):-1;
          const matches=before.map((old,j)=>({old,j})).filter(x=>x.old.sig===now.sig).sort((a,b)=>distance(a.old.pos,now.pos)-distance(b.old.pos,now.pos));
          const copied=now.el.dataset.motionCopy==='true'&&path.length>1&&path.at(-1)===now.slot?previous.items.find(x=>x.slot===path[0]&&x.sig===now.sig):null;
          const match=explicit>=0?{old:before[explicit],j:explicit}:copied?{old:copied,j:-1}:matches[0];
          if(match){
            const {old,j}=match;if(j>=0)before.splice(j,1);
            let dx=old.pos.x-now.pos.x,dy=old.pos.y-now.pos.y;
            const oldFlight=byTarget.get(old.el);
            if(oldFlight&&j>=0){
              const current=oldFlight.ghost.getBoundingClientRect(),to=now.el.getBoundingClientRect();
              dx=current.left-to.left;dy=current.top-to.top;release(oldFlight);
            }
            const via=[];
            // If another legal move arrives before this flight settles,
            // finish through the previous logical landing, not a diagonal
            // shortcut from an interpolated point.
            if(oldFlight&&j>=0&&Math.hypot(dx-(old.pos.x-now.pos.x),dy-(old.pos.y-now.pos.y))>2){
              via.push([old.pos.x-now.pos.x,old.pos.y-now.pos.y]);
            }
            if(explicit>=0){
              const from=path.lastIndexOf(old.slot,path.length-2);
              for(const slot of path.slice(from+1,-1)){
                const cell=Array.from(host.querySelectorAll('[data-index]')).find(el=>el.dataset.index===slot);
                if(cell){
                  const b=rect(cell,anchor);
                  via.push([b.x+(b.w-now.pos.w)/2-now.pos.x,b.y+(b.h-now.pos.h)/2-now.pos.y]);
                }
              }
            }
            if(Math.hypot(dx,dy)>1||via.length)slide(now.el,dx,dy,{via});
          }else if(i<14)pop(now.el,Math.min(i*15,90));
        });
        // A piece removed during a capture must not leave a stale ghost.
        for(const x of before){const f=byTarget.get(x.el);if(f)release(f);}
        return;
      }
      if(kind==='dice'){
        if(items.length&&items.map(x=>x.sig).join(',')!==previous.items.map(x=>x.sig).join(',')){
          items.forEach((x,i)=>effect(x.el,[{rotate:'-55deg',scale:'.72',opacity:.65},{rotate:'14deg',scale:'1.1',opacity:1,offset:.72},{rotate:'0deg',scale:'1',opacity:1}],{duration:270,delay:i*35}));
        }return;
      }
      if(kind==='panel'){
        const old=new Map(previous.items.map(x=>[x.el,x.sig]));
        for(const x of items)if(!old.has(x.el))reveal(x.el);
        return;
      }
      const changed=items.filter((x,i)=>previous.items[i]&&previous.items[i].sig!==x.sig);
      if(!changed.length||changed.length>Math.max(18,items.length*.65))return;
      changed.slice(0,18).forEach((x,i)=>{
        if(kind==='score') {
          if(/^(?:[\s\d:./-]+)$/.test(x.el.textContent.trim()) && x.el.textContent.includes(':'))return; // clocks
          const now=performance.now();if(now-(lastScore.get(x.el)||-1000)>280){lastScore.set(x.el,now);flash(x.el);}
        } else if(kind==='turn'){
          if(!x.el.classList.contains('active')&&/(?:gagne|victoire|bravo|objectif atteint|partie terminée|grille reconstituée|plateau vidé|silhouette complète)/i.test(x.el.textContent))
            effect(x.el,[{opacity:.6,translate:'0 4px',filter:'brightness(1.05)'},{opacity:1,translate:'0 0',filter:'brightness(1.22)',offset:.65},{opacity:1,filter:'brightness(1)'}],{duration:360});
          else reveal(x.el);
        }
        else if(kind==='flip')flip(x.el,Math.min(i*36,150));
        else if(kind==='hit')flash(x.el,Math.min(i*22,120));
        else if(!x.el.matches('input'))pop(x.el,Math.min(i*16,100));else flash(x.el);
      });
    }
    const queue=()=>{if(!frame)frame=requestAnimationFrame(tick);};
    const matches=node=>node.nodeType===1&&(node.matches(selector)||node.querySelector(selector));
    new MutationObserver(records=>{
      if(records.some(r=>{
        const el=r.target.nodeType===1?r.target:r.target.parentElement;
        if(el?.closest(selector))return true;
        if(r.type==='attributes')return r.attributeName==='hidden'&&el?.querySelector(selector);
        if(r.type==='childList')return [...r.addedNodes,...r.removedNodes].some(matches);
        return false;
      }))queue();
    }).observe(host,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['class','hidden','data-value','data-gem','data-count','data-type','data-motion-key','data-motion-path','style','aria-pressed']});
    // A hidden enclosing screen becoming active is handled separately.
    const parent=host.parentElement;
    if(parent)new MutationObserver(queue).observe(parent,{attributes:true,attributeFilter:['hidden','class']});
    if(selector.includes('input'))host.addEventListener('input',queue);
    window.addEventListener('resize',()=>{discard();queue();},{passive:true});
    document.addEventListener('visibilitychange',()=>{discard();queue();});
    queue();
  }
  const pieceKey=el=>el.dataset.motionKey||(el.matches('.casual-cell.tile')?el.textContent:el.getAttribute('class'))||el.textContent;
  // Sliding pieces / cards. Keep selection style out of the identity.
  [
    ['.classics-board','.classics-piece,.classics-disc'],
    ['.ag-board','.ag-stone'],['.bp-board','.bp-stone'],['.bp-board[data-board="awale"]','.bp-seed'],
    ['#cc-board','.cc-card:not(.cc-back)'],['.classic-boardwrap','.sol-card:not(.is-facedown)'],
    ['.nc-play','.nc-card'],['#tt-match','.tt-card,.tt-domino'],
    ['#brain-board','.mah-tile,.soko-piece'],['#wl-towers','.wl-disk'],['#wl-maze','.wl-maze-player'],
    ['#casual-field','.casual-cell.tile'],['#players','li[data-motion-key]'],['#plus-board','.jigsaw-piece'],
  ].forEach(([scope,selector])=>watch(scope,selector,'move',pieceKey));
  [
    ['#nc-own','button','hit'],['#nc-enemy','button','hit'],
    ['#classic-board','.sudoku-cell','cell'],['#brain-board','.nono-cell','cell'],
    ['#puzzle-grid','.puzzle-mine','hit'],['#wl-word-grid','.wl-tile','flip'],['#wl-search-grid','.wl-cell','hit'],
    ['#plus-board','.pipe-cell,.futo-cell,.kak-cell,.pont-island','cell'],
    ['#casual-field','.casual-cell[data-value],.code-peg,.code-hints,.yams-dice button,.score-cell','cell'],
    ['.bp-dice-faces','.bp-die','dice'],['#keys','button','cell'],['#bingo-card','button','hit'],['#gg-crossword','input','cell'],['#gg-rack','.gg-letter','cell'],['#gg-found','span','cell'],
  ].forEach(([scope,selector,kind])=>watch(scope,selector,kind));
  [
    ['.ag-shell','.ag-status,.ag-score .active'],['.bp-shell','.bp-message,.bp-score .active'],
    ['.classics-shell','.classics-status,.classics-score .active'],['.strategy-shell','.strategy-turn,.strategy-player.active'],
    ['.nc-shell','#nc-turn,.nc-player.active'],['.tabletop-shell','#tt-status,.tt-player.active'],
    ['.cc-shell','#cc-status'],['.casual-shell','#casual-status'],['.classic-shell','#classic-status'],
    ['.brain-shell','#brain-status'],['.plus-shell','#plus-status'],['.wl-shell','#wl-status'],
    ['.gg-shell','#gg-status'],['.puzzle-shell','#puzzle-status'],['.party[data-role]','#phase,#question,#prompt'],
    ['.av-shell','.av-prompt,.av-response-card,.av-players-strip'],['.im-room-grid','.im-status,.im-message'],
    ['.ludo-shell','#ludo-status']
  ].forEach(([scope,selector])=>watch(scope,selector,'turn'));
  [
    ['.action-arcade','#aaScore,#aaLives,#aaLevel'],['.ma','#maTopScore,#maBottomScore,#maScore,#maLines,#maLevel'],
    ['.sa:not([data-game=runner])','#saStat1,#saStat2,#saStat3'],['.sa[data-game=runner]','#saStat2'],['.sc:not([data-game=course-auto]):not([data-game=slalom])','#scStat1,#scStat2,#scStat3'],['.sc[data-game=course-auto],.sc[data-game=slalom]','#scStat1,#scStat3'],
    ['.gg-shell','#gg-stat1'],['.puzzle-shell','#puzzle-score'],['.casual-shell','.casual-stat strong'],
    ['.party[data-role]','#players b'],['.classic-shell','#classic-count'],['.brain-shell','#brain-a'],
  ].forEach(([scope,selector])=>watch(scope,selector,'score'));
  const panels = '.ag-play,.bp-play,.classics-play,.strategy-play,.nc-play,#tt-match,#tt-result,#cc-result,.classic-overlay,.brain-overlay,.plus-overlay,.puzzle-overlay,.aa-overlay,.ma-overlay,.sa-overlay,.sc-overlay,#nc-handoff,#tt-handoff,.strategy-lobby';
  document.querySelectorAll(touchRoot).forEach(host=>{
    // State visibility changes, not repeated polling. Do not animate drawings,
    // editable inputs, or any of the Ludo board's timed movement itself.
    if(!host.querySelector(panels))return;
    const seen=new WeakMap();
    const update=()=>host.querySelectorAll(panels).forEach(el=>{
      const now=visible(el);
      if(seen.has(el)&&!seen.get(el)&&now)reveal(el);
      seen.set(el,now);
    });
    update();
    new MutationObserver(records=>{if(records.some(r=>r.target.matches?.(panels)||r.target.querySelector?.(panels)))update();}).observe(host,{subtree:true,attributes:true,attributeFilter:['hidden']});
  });
  // Small stable API for custom canvas feedback, and exact 2048 tile paths.
  function canvasImpact(ctx, owner, marker, point, color='#ffe2a0') {
    let entry=canvasState.get(ctx);
    if(!entry||entry.owner!==owner){entry={owner,marker,impacts:[]};canvasState.set(ctx,entry);return;}
    if(entry.marker!==marker){
      entry.marker=marker;
      if(enabled()&&point&&Number.isFinite(point.x)&&Number.isFinite(point.y)){
        entry.impacts.push({...point,color,at:performance.now()});
        if(entry.impacts.length>6)entry.impacts.shift();
      }
    }
    if(!enabled()){entry.impacts.length=0;return;}
    const now=performance.now();
    entry.impacts=entry.impacts.filter(p=>now-p.at<320);
    if(!entry.impacts.length)return;
    ctx.save();
    for(const p of entry.impacts){
      const f=(now-p.at)/320;
      ctx.globalAlpha=(1-f)*.78;ctx.strokeStyle=p.color;ctx.lineWidth=2.5;
      ctx.beginPath();ctx.arc(p.x,p.y,8+32*f,0,Math.PI*2);ctx.stroke();
      ctx.globalAlpha=(1-f)*.5;
      for(let i=0;i<5;i++){const angle=i*Math.PI*2/5;ctx.beginPath();ctx.moveTo(p.x+Math.cos(angle)*(12+20*f),p.y+Math.sin(angle)*(12+20*f));ctx.lineTo(p.x+Math.cos(angle)*(17+23*f),p.y+Math.sin(angle)*(17+23*f));ctx.stroke();}
    }ctx.restore();
  }
  function vanish(el,options={}){
    if(!enabled()||!visible(el))return;
    stop(el);
    const source=snapshot(el);if(!source)return;
    const r=source.rect,ghost=document.createElement('div');ghost.className='pb-motion-flight';
    ghost.dataset.motionKind='capture '+source.kind;ghost.dataset.motionKey=source.key;
    Object.assign(ghost.style,{left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px',transformOrigin:'center'});
    Object.assign(source.copy.style,{position:'relative',inset:'auto',margin:'0',width:'100%',height:'100%',transform:'none',translate:'none',scale:'none',rotate:'none'});
    ghost.append(source.copy);layer().append(ghost);
    const f={target:el,ghost,animation:null};flights.add(f);
    try{
      f.animation=ghost.animate([{transform:'scale(1)',opacity:1},{transform:'scale(.72)',opacity:0}],{duration:options.duration||180,delay:options.delay||0,fill:'both',easing:EASE});
      f.animation.finished.then(()=>release(f,false),()=>release(f,false));
    }catch(_){release(f);}
  }
  function text(el,value){const next=String(value);if(el&&el.textContent!==next)el.textContent=next;}
  // Only game engines call this with their real outcome. Keep the existing
  // status/score/replay controls intact, including their accessible names.
  const results=new WeakMap();
  const resultLabels={win:'Tu as gagné !',loss:'Tu as perdu',draw:'Match nul',complete:'Partie terminée'};
  function result(anchor,kind=null,label=null){
    if(!anchor)return;
    let banner=results.get(anchor);
    if(!kind){if(banner){banner.remove();results.delete(anchor);}return;}
    if(!Object.prototype.hasOwnProperty.call(resultLabels,kind))return;
    const title=label||resultLabels[kind];
    if(banner?.dataset.outcome===kind&&banner.textContent===title)return;
    if(!banner){banner=document.createElement('div');banner.className='pb-game-result';banner.setAttribute('role','status');banner.setAttribute('aria-live','polite');results.set(anchor,banner);anchor.before(banner);}
    banner.dataset.outcome=kind;banner.textContent=title;
    if(enabled())effect(banner,[{opacity:.5,transform:'scale(.96)'},{opacity:1,transform:'scale(1)'}],{duration:320});
  }
  function duelResult(anchor,winner,seat,mode,names,draw){
    if(winner===null||winner===undefined)return result(anchor);
    if(winner===draw)return result(anchor,'draw');
    if(mode==='local'||mode==='duel')return result(anchor,'win','Victoire de '+names[winner]);
    if(seat===null||seat===undefined)return result(anchor,'win','Victoire de '+names[winner]);
    return result(anchor,winner===seat?'win':'loss');
  }
  window.PlayBedMotion=Object.freeze({enabled,effect,pop,reveal,flash,slide,slideFrom,snapshot,settle,flip,canvasImpact,text,stop,vanish,result,duelResult});
})();
