(()=>{
'use strict';
const R=globalThis.RicochetsRules,$=id=>document.getElementById(id);
const dirs=[...document.querySelectorAll('[data-dir]')],powers=[...document.querySelectorAll('[data-power]')];
const labels={N:'Nord',NE:'Nord-est',E:'Est',SE:'Sud-est',S:'Sud',SO:'Sud-ouest',O:'Ouest',NO:'Nord-ouest'};
const keys={ArrowUp:'N',ArrowDown:'S',ArrowLeft:'O',ArrowRight:'E',Home:'NO',PageUp:'NE',End:'SO',PageDown:'SE'};
const coord=p=>String.fromCharCode(65+Math.floor(p/R.SIZE))+(p%R.SIZE+1);
const count=(n,word)=>`${n} ${word}${n>1?'s':''}`;
const cells=[];let state,dir='N',power=5,pending=null,generation=0,timer=null,message='';
for(let i=0;i<R.SIZE*R.SIZE;i++){
  const cell=document.createElement('div');cell.className='cell';cell.dataset.cell=String(i);cell.setAttribute('aria-hidden','true');
  const beacon=document.createElement('span'),path=document.createElement('span'),landing=document.createElement('span'),stone=document.createElement('span');
  beacon.className='beacon';path.className='route-number';landing.className='landing-mark';landing.textContent='L';stone.className='stone';
  cell.append(beacon,path,landing,stone);$('board').append(cell);cells.push({cell,beacon,path,landing,stone});
}
function say(id,text){const el=$(id);if(el.textContent!==text)el.textContent=text;}
function paint(board,shot,step=0){
  const collected=new Set(shot?shot.hits.filter(h=>h.step<=step).map(h=>h.pos):[]);
  const targets=new Map(board.targets.filter(t=>!collected.has(t.pos)).map(t=>[t.pos,t.value]));
  const pos=shot&&step?shot.steps[step-1].pos:board.pos;
  const path=new Map();if(shot)shot.steps.forEach((s,i)=>{const a=path.get(s.pos)||[];a.push(i+1);path.set(s.pos,a);});
  cells.forEach(({cell,beacon,path:badge,landing,stone},i)=>{
    const value=targets.get(i),route=path.get(i),end=!!shot&&shot.landing===i;
    cell.dataset.path=route?'yes':'no';cell.dataset.landing=end?'yes':'no';cell.dataset.palet=pos===i?'yes':'no';cell.dataset.value=value?String(value):'0';
    beacon.hidden=!value;beacon.dataset.value=value?String(value):'0';beacon.textContent=value?String(value):'';
    badge.hidden=!route;badge.textContent=route?route.join('/') : '';landing.hidden=!end;stone.hidden=pos!==i;
  });
  const remaining=[...targets].map(([p,v])=>`${coord(p)} (${count(v,'point')})`).join(', ')||'aucune';
  $('board').setAttribute('aria-label',`Palet ${coord(pos)}. Balises restantes : ${remaining}.`);
}
function live(){return state.status==='playing'&&!pending;}
function draw(){
  const local=state.mode==='local',playing=state.status==='playing',board=state.boards[state.player];
  for(let i=0;i<2;i++){
    const b=state.boards[i];say(`label${i}`,local?`Joueur ${i===0?'A':'B'}`:i===0?'Points':'Objectif');
    say(`score${i}`,b?String(b.score):String(R.course(state.index).goal));
    say(`shots${i}`,b?`${b.shots}/${R.LIMIT} impulsions`:'À atteindre');
  }
  say('turn',playing?(local?`Bassin du joueur ${state.player===0?'A':'B'}`:'Ton bassin')+` · impulsion ${board.shots+1}/${R.LIMIT}`:(local?`Bassin du joueur ${state.player===0?'A':'B'}`:'Ton bassin')+' · partie terminée');
  const shot=playing?R.preview(board,dir,power):null;
  paint(board,shot,pending?pending.step:0);
  for(const button of dirs){button.setAttribute('aria-pressed',String(button.dataset.dir===dir));button.disabled=!live();}
  for(const button of powers){button.setAttribute('aria-pressed',String(Number(button.dataset.power)===power));button.disabled=!live();}
  $('fire').disabled=!live();$('result').dataset.state=pending?'moving':state.status;
  say('preview-points',shot?`+${count(shot.points,'point')}`:'Impulsions finies');
  say('preview-rebounds',shot?count(shot.bounces,'rebond'):'');
  say('preview-end',shot?`Arrivée ${coord(shot.landing)} · ${count(shot.hits.length,'balise')}`:'Rejoue pour une nouvelle partie.');
  say('route',shot?`${labels[dir]} · ${shot.steps.map(s=>coord(s.pos)+(s.bounce?' (rebond)':'')).join(' › ')}. ${shot.hits.length?'Balises : '+shot.hits.map(h=>`${coord(h.pos)} +${h.points}${h.bonus?' (dont 1 bonus)':''}`).join(', ')+'.':'Aucune balise sur ce trajet.'}`:'');
  let status=message||'Choisis ta direction et ta puissance.';
  if(pending)status='Impulsion en cours.';
  else if(!playing){
    if(local)status=state.status==='draw'?`Égalité ! A ${state.boards[0].score}, B ${state.boards[1].score}.`:`Victoire du joueur ${state.winner===0?'A':'B'} ! A ${state.boards[0].score}, B ${state.boards[1].score}.`;
    else status=state.status==='won'?`Victoire ! ${board.score} points pour un objectif de ${R.course(state.index).goal}.`:`Objectif non atteint : ${board.score} / ${R.course(state.index).goal} points.`;
  }
  say('status',status);
}
function selectDirection(value,focus=false){if(!live()||!R.DIRECTIONS.includes(value))return;dir=value;draw();if(focus)dirs.find(b=>b.dataset.dir===value)?.focus({preventScroll:true});}
function selectPower(value){if(!live()||!R.POWERS.includes(value))return;power=value;draw();}
function cancel(){generation++;if(timer!==null)clearTimeout(timer);timer=null;pending=null;}
function reset(revenge){
  const starter=revenge&&state&&state.mode==='local'?1-state.starter:0;
  cancel();state=R.start(Number($('level').value),$('mode').value,starter);dir='N';power=5;message='';draw();
}
const reduced=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches;
function finish(epoch){
  if(epoch!==generation||!pending)return;
  if(timer!==null)clearTimeout(timer);timer=null;
  const old=pending,actor=state.player,local=state.mode==='local';pending=null;state=old.move.state;dir='N';power=5;
  const active=document.activeElement,restore=old.restore&&(active===$('fire')||active===document.body||!active);
  message=(local?`Joueur ${actor===0?'A':'B'} : `:'')+`${count(old.move.shot.points,'point')} gagné${old.move.shot.points>1?'s':''}. `+(state.status==='playing'&&local?`Au joueur ${state.player===0?'A':'B'}.`:'');
  draw();if(restore)(state.status==='playing'?$('fire'):$('reset')).focus({preventScroll:true});
}
function advance(epoch){
  if(epoch!==generation||!pending)return;
  pending.step++;paint(state.boards[state.player],pending.move.shot,pending.step);
  if(pending.step>=pending.move.shot.steps.length){timer=setTimeout(()=>finish(epoch),90);return;}
  timer=setTimeout(()=>advance(epoch),55);
}
function launch(){
  if(!live())return;const move=R.play(state,dir,power);if(!move)return;
  const epoch=++generation;pending={move,step:0,restore:document.activeElement===$('fire')};
  if(reduced()||document.hidden){finish(epoch);return;}
  draw();timer=setTimeout(()=>advance(epoch),55);
}
for(const button of dirs){button.addEventListener('click',()=>selectDirection(button.dataset.dir));button.addEventListener('keydown',e=>{if(keys[e.key]&&live()){e.preventDefault();selectDirection(keys[e.key],true);}});}
for(const button of powers)button.addEventListener('click',()=>selectPower(Number(button.dataset.power)));
$('fire').addEventListener('click',launch);$('reset').addEventListener('click',()=>reset(true));$('level').addEventListener('change',()=>reset(false));$('mode').addEventListener('change',()=>reset(false));
document.addEventListener('visibilitychange',()=>{if(document.hidden&&pending)finish(generation);});
reset(false);
})();
