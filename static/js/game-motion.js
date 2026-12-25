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
  function stop(el){running.get(el)?.cancel();running.delete(el);}
  function effect(el, frames, options={}) {
    if (!enabled() || !el?.isConnected) return;
    stop(el);
    try {
      const a=el.animate(frames,{duration:180,easing:EASE,...options});
      running.set(el,a);
      a.onfinish=()=>{if(running.get(el)===a)running.delete(el);};
      return a;
    } catch (_) { /* Older browsers keep the exact final state. */ }
  }
  const pop=(el,delay=0)=>effect(el,[{scale:'.84',opacity:.68},{scale:'1.045',opacity:1,offset:.72},{scale:'1',opacity:1}],{duration:210,delay});
  const reveal=(el,delay=0)=>effect(el,[{opacity:.55,translate:'0 5px'},{opacity:1,translate:'0 0'}],{duration:190,delay});
  const flash=(el,delay=0)=>effect(el,[{filter:'brightness(1.34)'},{filter:'brightness(1)'}],{duration:240,delay});
  const slide=(el,dx,dy)=>effect(el,[{translate:dx+'px '+dy+'px'},{translate:'0 0'}],{duration:Math.min(280,Math.max(145,150+Math.hypot(dx,dy)*.28))});
  const flip=(el,delay=0)=>effect(el,[{scale:'1 .12',opacity:.7},{scale:'1 1',opacity:1}],{duration:230,delay});
  const touchRoot = [
    '.play-shell','.party[data-role]','.av-shell','.im-room-grid','.ludo-shell',
    '.ag-shell','.bp-shell','.classics-shell','.strategy-shell','.nc-shell','.tt-shell','.tabletop-shell','.cc-shell',
    '.classic-shell','.brain-shell','.plus-shell','.wl-shell','.gg-shell','.casual-shell','.puzzle-shell',
    '.action-arcade','.ma','.sa','.sc'
  ].join(',');
  document.querySelectorAll(touchRoot).forEach(el=>el.classList.add('pb-motion-game'));
  const resets='.ag-rematch,.bp-rematch,.classics-rematch,.strategy-rematch,#nc-rematch,#cc-new,#cc-again,#tt-again,#brain-reset,#classic-new,#plus-reset,#wl-new,#gg-new,#puzzle-new,#casual-reset,[data-mode]';
  document.addEventListener('click',e=>{if(e.target.closest?.(resets)?.closest('.pb-motion-game'))resetEpoch++;},true);
  document.addEventListener('change',e=>{if(e.target.matches?.('select')&&e.target.closest('.pb-motion-game'))resetEpoch++;},true);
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
    function tick() {
      frame=0;
      if(!visible(host)){last=null;return;}
      if((scope==='#tt-match'&&visible(document.getElementById('tt-handoff')))||(scope==='.nc-play'&&visible(document.getElementById('nc-handoff')))){last=null;return;}
      const anchor=host.getBoundingClientRect();
      const lastByNode=new Map(last?.items.map(x=>[x.el,x])||[]);
      let items=Array.from(host.querySelectorAll(selector)).filter(visible).map((el,i)=>{
        const sig=key(el);
        const old=lastByNode.get(el);
        const pos=old&&running.has(el)?old.pos:rect(el,anchor);
        return {el,i,sig,pos};
      });
      const previous=last;
      last={items,w:anchor.width,h:anchor.height,epoch:resetEpoch};
      if(!previous||previous.epoch!==resetEpoch||!enabled()||Math.abs(previous.w-anchor.width)>3||Math.abs(previous.h-anchor.height)>Math.max(24,anchor.height*.35))return;
      if(kind==='move'){
        const before=previous.items.slice(),after=items.slice();
        for(let i=after.length-1;i>=0;i--){
          const index=before.findIndex(x=>x.sig===after[i].sig&&near(x.pos,after[i].pos));
          if(index>=0){before.splice(index,1);after.splice(i,1);}
        }
        // A fresh deal or rematch is not a long sequence of false moves.
        if(after.length>Math.max(10,Math.ceil(items.length*.65))) { reveal(host);return; }
        after.forEach((now,i)=>{
          const matches=before.map((old,j)=>({old,j})).filter(x=>x.old.sig===now.sig).sort((a,b)=>distance(a.old.pos,now.pos)-distance(b.old.pos,now.pos));
          if(matches.length){
            const {old,j}=matches[0];before.splice(j,1);
            if(!near(old.pos,now.pos))slide(now.el,old.pos.x-now.pos.x,old.pos.y-now.pos.y);
          }else if(i<14)pop(now.el,Math.min(i*15,90));
        });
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
    }).observe(host,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['class','hidden','data-value','data-gem','data-count','data-type','data-motion-key','style','aria-pressed']});
    // A hidden enclosing screen becoming active is handled separately.
    const parent=host.parentElement;
    if(parent)new MutationObserver(queue).observe(parent,{attributes:true,attributeFilter:['hidden','class']});
    if(selector.includes('input'))host.addEventListener('input',queue);
    window.addEventListener('resize',()=>{last=null;queue();},{passive:true});
    document.addEventListener('visibilitychange',()=>{last=null;queue();});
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
    ['#plus-board','.pipe-cell,.futo-cell,.kak-cell,.pont-island,.tangram-target','cell'],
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
  function vanish(el){
    if(!enabled()||!visible(el))return;
    const r=el.getBoundingClientRect(),cs=getComputedStyle(el),ghost=document.createElement('span');
    ghost.textContent=el.querySelector('span')?.textContent||el.textContent;
    ghost.setAttribute('aria-hidden','true');
    Object.assign(ghost.style,{position:'fixed',left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px',
      background:cs.background,border:cs.border,borderRadius:cs.borderRadius,color:cs.color,boxShadow:cs.boxShadow,
      font:cs.font,display:'grid',placeItems:'center',pointerEvents:'none',zIndex:'100',boxSizing:'border-box'});
    document.body.append(ghost);
    const a=effect(ghost,[{scale:'1',opacity:1},{scale:'.68',opacity:0}],{duration:180});
    if(a){a.finished.then(()=>ghost.remove(),()=>ghost.remove());}else ghost.remove();
  }
  function text(el,value){const next=String(value);if(el&&el.textContent!==next)el.textContent=next;}
  window.PlayBedMotion=Object.freeze({enabled,effect,pop,reveal,flash,slide,flip,canvasImpact,text,stop,vanish});
})();
