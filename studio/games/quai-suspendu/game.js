(function(){
  'use strict';
  const R=window.QuaiSuspendu,by=id=>document.getElementById(id);
  const scene=by('scene'),ctx=scene.getContext('2d'),play=by('play'),next=by('next'),restart=by('restart'),status=by('status');
  const buttons=Array.from(document.querySelectorAll('.winch-button'));
  const keys=new Map(),pointers=new Map();
  const keyMap={'1':[0,-1],'2':[0,1],ArrowUp:[1,-1],ArrowDown:[1,1]};
  let state=R.initial(),running=false,started=false,finished=false,total=0,last=null,raf=0;
  function line(a,b,color,width,dash=[]){
    ctx.beginPath();ctx.setLineDash(dash);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.setLineDash([]);
  }
  function draw(){
    const t=R.targets(state.index,state.t),contact=R.contacts(state),tol=R.levels[state.index].tolerance;
    const sky=ctx.createLinearGradient(0,0,0,360);sky.addColorStop(0,'#1c344b');sky.addColorStop(1,'#426a79');ctx.fillStyle=sky;ctx.fillRect(0,0,640,360);
    ctx.fillStyle='#153d50';ctx.fillRect(0,334,640,26);
    for(let i=0;i<8;i++)line([i*92-18,345+(i%2)*7],[i*92+35,345+(i%2)*7],'#4f8191',2);
    line([118,35],[522,35],'#d2dbe3',8);
    const xs=[160,480];
    xs.forEach((x,i)=>{
      const y=t[i],end=state.ends[i];
      ctx.fillStyle='#263a4d';ctx.fillRect(x-19,18,38,38);
      ctx.strokeStyle='#c2d1d8';ctx.lineWidth=2;ctx.strokeRect(x-19,18,38,38);
      ctx.beginPath();ctx.arc(x,37,11,0,Math.PI*2);ctx.strokeStyle='#edc67b';ctx.lineWidth=3;ctx.stroke();
      line([x,48],[x,end],'#f4dfb6',2);
      const supportX=i===0?x-70:x;
      ctx.fillStyle='#26323d';ctx.fillRect(supportX,y+6,70,334-y-6);
      ctx.fillStyle=contact[i]?'#93e7ae':'#ffce77';ctx.fillRect(supportX,y,70,7);
      ctx.strokeStyle=contact[i]?'#93e7ae':'#fff0c9';ctx.lineWidth=2;ctx.setLineDash([6,5]);
      ctx.strokeRect(x-18,y-tol,36,tol*2);ctx.setLineDash([]);
      ctx.fillStyle='#f8f2df';ctx.font='bold 15px system-ui';ctx.textAlign='center';ctx.fillText(i===0?'G':'D',x,13);
    });
    line([160,state.ends[0]],[480,state.ends[1]],'#15202b',18);
    line([160,state.ends[0]],[480,state.ends[1]],'#f6d69d',12);
    xs.forEach((x,i)=>{
      const y=state.ends[i];ctx.beginPath();ctx.arc(x,y,8,0,Math.PI*2);ctx.fillStyle=contact[i]?'#aaf4b5':'#ffcf39';ctx.fill();ctx.strokeStyle='#17222c';ctx.lineWidth=3;ctx.stroke();
      if(contact[i]){line([x-4,y],[x-1,y+3],'#163328',2);line([x-1,y+3],[x+5,y-4],'#163328',2);}
    });
  }
  function axes(){
    const a=[0,0];
    for(const [side,d] of [...keys.values(),...pointers.values()])a[side]+=d;
    return a;
  }
  function pressed(){
    const active=[...keys.values(),...pointers.values()];
    for(const b of buttons)b.setAttribute('aria-pressed',String(active.some(([s,d])=>s===Number(b.dataset.side)&&d===Number(b.dataset.direction))));
  }
  function clear(){keys.clear();pointers.clear();pressed();}
  function render(message){
    by('level').textContent=(state.index+1)+' / '+R.levels.length;
    by('round-name').textContent=R.levels[state.index].name;
    by('time').textContent=((total+state.t).toFixed(1)).replace('.',',')+' s';
    R.contacts(state).forEach((value,i)=>{
      const el=by(i?'right-contact':'left-contact');
      el.dataset.contact=String(value);el.textContent=value?'Contact':'Hors contact';
    });
    by('hold').value=state.hold;
    by('hold-text').textContent=(Math.floor(state.hold*10+1e-8)/10).toFixed(1).replace('.',',')+' s / 1 s';
    play.hidden=state.won;play.textContent=running?'Pause':started?'Reprendre':'Commencer';
    next.hidden=!state.won||finished;
    next.textContent=state.index===R.levels.length-1?'Voir le résultat':'Amarrage suivant';
    buttons.forEach(b=>{b.disabled=!running;});
    if(message!==undefined)status.textContent=message;
    pressed();draw();
  }
  // Events are primary; check the same native state before advancing as a
  // fallback when a browser changes focus/visibility without delivering them.
  function inactive(){
    return document.hidden===true||document.visibilityState==='hidden'||
      (typeof document.hasFocus==='function'&&!document.hasFocus());
  }
  function frame(now){
    if(!running)return;
    if(inactive()){pause('En pause : page inactive.');return;}
    const dt=last===null?0:Math.min(.05,Math.max(0,(now-last)/1000));last=now;
    state=R.step(state,axes(),dt);
    if(state.won){
      running=false;clear();render('Passerelle amarrée ! Les deux contacts ont tenu une seconde.');next.focus();return;
    }
    render();raf=requestAnimationFrame(frame);
  }
  function pause(message){
    if(!running)return;
    running=false;cancelAnimationFrame(raf);last=null;clear();render(message||'En pause.');play.focus();
  }
  play.addEventListener('click',()=>{
    if(running){pause();return;}
    if(state.won)return;
    running=true;started=true;last=null;render('Aligne les deux extrémités sur les appuis.');scene.focus();raf=requestAnimationFrame(frame);
  });
  next.addEventListener('click',()=>{
    if(!state.won||finished)return;
    if(state.index===R.levels.length-1){
      finished=true;render('Six amarrages réussis. Temps actif : '+(total+state.t).toFixed(1).replace('.',',')+' s.');restart.focus();return;
    }
    total+=state.t;state=R.initial(state.index+1);started=false;clear();render('Prêt pour le prochain amarrage.');play.focus();
  });
  restart.addEventListener('click',()=>{
    running=false;started=false;cancelAnimationFrame(raf);last=null;clear();total=0;finished=false;state=R.initial();render('Nouvelle partie.');play.focus();
  });
  for(const b of buttons){
    const input=[Number(b.dataset.side),Number(b.dataset.direction)];
    b.addEventListener('pointerdown',e=>{
      if(!running||e.button!==0)return;
      e.preventDefault();b.setPointerCapture(e.pointerId);pointers.set(e.pointerId,input);
      state=R.nudge(state,...input);render();
    });
    for(const event of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(event,e=>{pointers.delete(e.pointerId);pressed();});
    b.addEventListener('click',e=>{if(running&&e.detail===0){state=R.nudge(state,...input);render();}});
  }
  document.addEventListener('keydown',e=>{
    if(!running||e.ctrlKey||e.metaKey||e.altKey||!keyMap[e.key])return;
    e.preventDefault();if(!keys.has(e.key)){keys.set(e.key,keyMap[e.key]);pressed();}
  });
  document.addEventListener('keyup',e=>{if(keys.delete(e.key)){e.preventDefault();pressed();}});
  document.addEventListener('visibilitychange',()=>{if(document.hidden||document.visibilityState==='hidden')pause('En pause : page masquée.');});
  // A move between controls inside this page (keyboard or touch) is not a pause.
  document.addEventListener('focusout',e=>{if(!e.relatedTarget&&inactive())pause('En pause : page inactive.');});
  document.addEventListener('freeze',()=>{if(inactive())pause('En pause : page inactive.');});
  window.addEventListener('blur',()=>pause('En pause : fenêtre inactive.'));
  window.addEventListener('pagehide',()=>pause('En pause : page masquée.'));
  render('Commence quand tu es prêt.');
})();
