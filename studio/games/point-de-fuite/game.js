(function(){
  'use strict';
  const R=window.PointDeFuite;
  const by=id=>document.getElementById(id);
  const scene=by('scene'),ctx=scene.getContext('2d');
  const validate=by('validate'),next=by('next'),restart=by('restart'),status=by('status');
  const palettes=[
    ['#1b2b40','#314b63','#e8c597','#6b9db6'],
    ['#30243e','#544160','#e8c9ac','#c3a0d4'],
    ['#163d44','#2f606b','#e2c47d','#9bd4cd'],
    ['#2b354b','#435972','#e7d2a4','#9cc5eb'],
    ['#412b31','#65424b','#f4cfa8','#d3a9a0'],
    ['#243143','#3d5065','#ffd08b','#a9c5e1']
  ];
  let state=R.initial();
  function line(a,b,color,width,dash=[]){
    ctx.beginPath();ctx.setLineDash(dash);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.setLineDash([]);
  }
  function cross(p,color){
    const [x,y]=p;
    ctx.beginPath();ctx.arc(x,y,12,0,Math.PI*2);ctx.strokeStyle='#10151f';ctx.lineWidth=5;ctx.stroke();
    ctx.strokeStyle=color;ctx.lineWidth=2.5;ctx.stroke();
    line([x-17,y],[x+17,y],color,2);line([x,y-17],[x,y+17],color,2);
  }
  function draw(){
    const level=R.levels[state.index],p=palettes[state.index],segments=R.segments(level);
    const gradient=ctx.createLinearGradient(0,0,0,R.H);
    gradient.addColorStop(0,p[0]);gradient.addColorStop(1,p[1]);ctx.fillStyle=gradient;ctx.fillRect(0,0,R.W,R.H);
    // Flat architectural strips emphasize the visible segments without revealing the meeting point.
    for(const s of segments){
      const offset=s.group<2?-8:8;
      ctx.fillStyle=p[0];ctx.beginPath();ctx.moveTo(...s.from);ctx.lineTo(...s.to);
      ctx.lineTo(s.to[0],s.to[1]+offset);ctx.lineTo(s.from[0],s.from[1]+offset*3);ctx.closePath();ctx.fill();
      line(s.from,s.to,s.group<2?p[2]:p[3],3.2);
    }
    if(state.revealed){
      for(const s of segments)line(s.to,level.target,'#f3eadb',1.8,[7,6]);
      const [x,y]=level.target;
      ctx.beginPath();ctx.arc(x,y,7,0,Math.PI*2);ctx.fillStyle='#fff';ctx.fill();ctx.strokeStyle='#111827';ctx.lineWidth=2;ctx.stroke();
      line(state.marker,level.target,'#ffcf39',2,[3,5]);
    }
    cross(state.marker,'#ffcf39');
  }
  function render(message){
    by('level').textContent=(state.index+1)+' / '+R.levels.length;
    by('score').textContent=R.total(state)+' / 600';
    by('scene-name').textContent=R.levels[state.index].name;
    by('position').textContent=Math.round(state.marker[0]/R.W*100)+' % · '+Math.round(state.marker[1]/R.H*100)+' %';
    validate.hidden=state.revealed;next.hidden=!state.revealed||state.finished;
    next.textContent=state.index===R.levels.length-1?'Voir le résultat':'Décor suivant';
    scene.setAttribute('aria-disabled',String(state.revealed));
    if(message!==undefined)status.textContent=message;
    draw();
  }
  function move(x,y){state=R.move(state,x,y);render();}
  scene.addEventListener('pointerdown',e=>{
    if(e.button!==0||state.revealed)return;
    const rect=scene.getBoundingClientRect();
    move((e.clientX-rect.left)*R.W/rect.width,(e.clientY-rect.top)*R.H/rect.height);scene.focus();
  });
  scene.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||state.revealed)return;
    const d=e.shiftKey?16:4;
    const offsets={ArrowLeft:[-d,0],ArrowRight:[d,0],ArrowUp:[0,-d],ArrowDown:[0,d]};
    if(!offsets[e.key])return;
    e.preventDefault();move(state.marker[0]+offsets[e.key][0],state.marker[1]+offsets[e.key][1]);
  });
  validate.addEventListener('click',()=>{
    if(state.revealed)return;
    state=R.submit(state);const result=state.results.at(-1);
    render(result.score+' / 100 points. Écart : '+Math.round(result.distance)+' unités. Le point blanc indique la rencontre exacte.');
    next.focus();
  });
  next.addEventListener('click',()=>{
    state=R.next(state);
    if(state.finished){render('Partie terminée : '+R.total(state)+' / 600 points.');restart.focus();}
    else{render('Place ton repère dans ce nouveau décor.');scene.focus();}
  });
  restart.addEventListener('click',()=>{state=R.initial();render('Nouvelle partie.');scene.focus();});
  render('Place un repère puis valide.');
})();
