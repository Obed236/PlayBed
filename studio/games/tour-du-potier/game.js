(function(){
  'use strict';
  const R=window.TourDuPotier,by=id=>document.getElementById(id);
  const scene=by('scene'),ctx=scene.getContext('2d'),play=by('play'),next=by('next'),replay=by('replay'),speed=by('speed'),status=by('status');
  const controls=Array.from(document.querySelectorAll('.shape')),keys=new Set(),pointers=new Map();
  let state=R.initial(),results=[],running=false,started=false,finished=false,last=null,raf=0;
  const sum=()=>results.reduce((a,b)=>a+b.score,0);
  const y=h=>312-264*h;
  function line(a,b,color,width,dash=[]){
    ctx.beginPath();ctx.setLineDash(dash);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.setLineDash([]);
  }
  function silhouette(cx,samples,fill,outline,dash=[]){
    if(samples.length===0)return;
    const side=samples.map(p=>[cx+p.r,y(p.h)]);
    const other=samples.map(p=>[cx-p.r,y(p.h)]).reverse();
    ctx.beginPath();ctx.moveTo(...side[0]);for(const p of [...side.slice(1),...other])ctx.lineTo(...p);
    ctx.closePath();
    if(fill){ctx.fillStyle=fill;ctx.fill();}
    ctx.setLineDash(dash);ctx.strokeStyle=outline;ctx.lineWidth=2;ctx.stroke();ctx.setLineDash([]);
  }
  function draw(){
    const bg=ctx.createLinearGradient(0,0,0,360);bg.addColorStop(0,'#1c3038');bg.addColorStop(1,'#36545a');ctx.fillStyle=bg;ctx.fillRect(0,0,640,360);
    line([320,18],[320,340],'#68868b',1,[4,5]);
    const goal=Array.from({length:R.SAMPLES},(_,i)=>({h:i/(R.SAMPLES-1),r:R.target(state.index,i/(R.SAMPLES-1))}));
    const model=state.profile.map((r,i)=>({r,h:i/(R.SAMPLES-1)}));
    if(!state.done&&model.at(-1).h<state.height)model.push({h:state.height,r:state.radius});
    for(const cx of [160,480]){
      ctx.fillStyle='#182a30';ctx.fillRect(cx-142,312,284,13);
      line([cx-143,326],[cx+143,326],'#88a4a4',2);
      line([cx,36],[cx,312],'#63838a',1,[3,7]);
    }
    const reference=ctx.createLinearGradient(35,0,285,0);
    reference.addColorStop(0,'#4c918d');reference.addColorStop(.48,'#a5d6c6');reference.addColorStop(1,'#477f83');
    silhouette(160,goal,reference,'#c7e8d9');
    const clay=ctx.createLinearGradient(355,0,605,0);
    clay.addColorStop(0,'#975c42');clay.addColorStop(.5,'#e1ae79');clay.addColorStop(1,'#865039');
    silhouette(480,model,clay,'#fff0c8');
    if(state.done)silhouette(480,goal,null,'#d9ece4',[7,5]);
    else{
      const py=y(state.height);
      line([20,py],[620,py],'#e9ebd0',1.5,[5,6]);
      const edge=480+state.radius;
      line([Math.min(630,edge+31),py-12],[edge,py],'#ffcf39',4);
      ctx.beginPath();ctx.arc(edge,py,5,0,Math.PI*2);ctx.fillStyle='#ffcf39';ctx.fill();
      line([480-state.radius,py],[480+state.radius,py],'#ffcf39',2);
    }
  }
  function direction(){
    let d=0;for(const k of keys)d+=k==='ArrowLeft'?-1:1;
    for(const v of pointers.values())d+=v;return d;
  }
  function pressed(){
    const active=[...keys].map(k=>k==='ArrowLeft'?-1:1).concat([...pointers.values()]);
    controls.forEach(b=>b.setAttribute('aria-pressed',String(active.includes(Number(b.dataset.direction)))));
  }
  function clear(){keys.clear();pointers.clear();pressed();}
  function render(message){
    by('level').textContent=(state.index+1)+' / 6';by('round-name').textContent=R.levels[state.index].name;
    by('score').textContent=sum()+' / 600';
    by('target').textContent=Math.round(R.target(state.index,state.height));
    by('radius').textContent=Math.round(state.radius);
    by('percent').textContent=Math.floor(state.height*100+1e-8)+' %';by('progress').value=state.height;
    play.hidden=state.done;play.textContent=running?'Pause':started?'Reprendre':'Commencer';
    next.hidden=!state.done||finished;next.textContent=state.index===R.levels.length-1?'Voir le résultat':'Forme suivante';
    speed.disabled=running||state.done;
    controls.forEach(b=>{b.disabled=!running;});pressed();draw();
    if(message!==undefined)status.textContent=message;
  }
  // Check real document state before stepping if events were not delivered.
  function inactive(){
    return document.hidden===true||document.visibilityState==='hidden'||
      (typeof document.hasFocus==='function'&&!document.hasFocus());
  }
  function frame(now){
    if(!running)return;
    if(inactive()){pause('En pause : page inactive.');return;}
    const dt=last===null?0:Math.min(.05,Math.max(0,(now-last)/1000));last=now;
    state=R.step(state,direction(),dt,speed.value);
    if(state.done){
      running=false;clear();results.push(state.result);
      render('Forme terminée : '+state.result.score+' / 100 points. Écart moyen : '+state.result.mean.toFixed(1).replace('.',',')+'. Le contour pointillé révèle le modèle.');next.focus();return;
    }
    render();raf=requestAnimationFrame(frame);
  }
  function pause(message){
    if(!running)return;
    running=false;cancelAnimationFrame(raf);last=null;clear();render(message||'En pause.');play.focus();
  }
  play.addEventListener('click',()=>{
    if(running){pause();return;}
    if(state.done)return;
    running=true;started=true;last=null;render('Ajuste le rayon au modèle pendant la montée.');scene.focus();raf=requestAnimationFrame(frame);
  });
  next.addEventListener('click',()=>{
    if(!state.done||finished)return;
    if(state.index===R.levels.length-1){finished=true;render('Partie terminée : '+sum()+' / 600 points.');replay.focus();return;}
    state=R.initial(state.index+1);started=false;clear();render('Choisis la vitesse puis commence.');play.focus();
  });
  replay.addEventListener('click',()=>{
    running=false;started=false;cancelAnimationFrame(raf);last=null;clear();state=R.initial();results=[];finished=false;render('Nouvelle partie.');play.focus();
  });
  for(const b of controls){
    const d=Number(b.dataset.direction);
    b.addEventListener('pointerdown',e=>{
      if(!running||e.button!==0)return;
      e.preventDefault();b.setPointerCapture(e.pointerId);pointers.set(e.pointerId,d);pressed();
    });
    for(const name of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(name,e=>{pointers.delete(e.pointerId);pressed();});
    b.addEventListener('click',e=>{if(running&&e.detail===0){state=R.nudge(state,d);render();}});
  }
  document.addEventListener('keydown',e=>{
    if(!running||e.ctrlKey||e.metaKey||e.altKey||!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();keys.add(e.key);pressed();
  });
  document.addEventListener('keyup',e=>{if(keys.delete(e.key)){e.preventDefault();pressed();}});
  document.addEventListener('visibilitychange',()=>{if(document.hidden||document.visibilityState==='hidden')pause('En pause : page masquée.');});
  // Focus changes inside the page must not pause keyboard or touch play.
  document.addEventListener('focusout',e=>{if(!e.relatedTarget&&inactive())pause('En pause : page inactive.');});
  document.addEventListener('freeze',()=>{if(inactive())pause('En pause : page inactive.');});
  window.addEventListener('blur',()=>pause('En pause : fenêtre inactive.'));
  window.addEventListener('pagehide',()=>pause('En pause : page masquée.'));
  render('Choisis la vitesse puis commence.');
})();
