'use strict';
const R=window.Rosace,$=id=>document.getElementById(id);
const shapeNames={circle:'Cercle',triangle:'Triangle',square:'Carré',diamond:'Losange'},dirNames=['Nord','Est','Sud','Ouest'];
const buttons=[ $('left'),$('stay'),$('right') ],scenario=$('level'),mode=$('mode'),clock=$('clock'),toggle=$('toggle'),step=$('step'),reset=$('reset'),wheel=$('wheel');
let state,phase='idle',choice=0,remaining=0,deadline=0,epoch=0,timer=null,frame=null,message='',feedback='';
R.SCENARIOS.forEach((s,i)=>scenario.add(new Option(s.name+' ('+s.length+' vagues)',String(i))));
const tempo=()=>R.SCENARIOS[state.level].tempo;
const timed=()=>state.mode==='timed';
const say=(id,text)=>{if($(id).textContent!==text)$(id).textContent=text;};
const waveText=wave=>wave?wave.tokens.map(t=>dirNames[t.dir]+' : '+shapeNames[t.symbol].toLowerCase()).join(' ; '):'Aucune';
const running=()=>phase==='running'&&state.status==='playing';
function draw(){
  const live=state.status==='playing',current=live?state.waves[state.index]:null,orientation=R.mod(state.orientation+(live?choice:0));
  $('score-label').textContent=timed()?'Points':'Points indicatifs';$('score').textContent=state.score;$('maximum').textContent=timed()?'sur '+R.maxScore(state.level):'Entraînement';
  $('wave').textContent=(live?state.index+1:state.index)+' / '+state.waves.length;$('lives').textContent=state.lives+' / 3';
  $('tempo').textContent=timed()?(tempo()/1000).toLocaleString('fr-FR')+' s / vague':'Sans chrono';
  say('arrival',current?'Vague '+(state.index+1)+' : '+waveText(current):'Parcours terminé.');
  clock.hidden=!timed()||!live;clock.max=tempo();clock.value=remaining;
  const descriptions=[];
  for(let d=0;d<4;d++){
    const symbol=R.symbolAt(d,orientation),incoming=current?.tokens.find(t=>t.dir===d);
    $('shape'+d).dataset.symbol=symbol;$('symbol'+d).textContent=shapeNames[symbol];
    $('socket'+d).dataset.incoming=incoming?'yes':'no';$('incoming'+d).textContent=incoming?'Éclat : '+shapeNames[incoming.symbol].toLowerCase():'';
    descriptions.push(dirNames[d]+' '+shapeNames[symbol].toLowerCase());
  }
  wheel.setAttribute('aria-label',(phase==='running'?'Orientation prévue : ':'Orientation : ')+descriptions.join(', '));
  $('orientation').textContent=live?(choice===-1?'Quart à gauche':choice===1?'Quart à droite':'Position gardée'):'Arrêt';
  $('next1').textContent=live&&state.waves[state.index+1]?'Vague '+(state.index+2)+' : '+waveText(state.waves[state.index+1]):'Aucune';
  $('next2').textContent=live&&state.waves[state.index+2]?'Vague '+(state.index+3)+' : '+waveText(state.waves[state.index+2]):'Aucune';
  buttons.forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===choice+1));b.disabled=!running();});
  scenario.disabled=mode.disabled=phase==='running'||phase==='paused';
  toggle.disabled=!live;toggle.textContent=phase==='running'?'Pause':phase==='paused'?'Reprendre':live?'Commencer':'Terminé';
  step.hidden=timed();step.disabled=!running();
  $('guide').textContent=!live?'Recommence pour un nouveau parcours.':phase==='idle'?'Commence quand tu es prêt.':phase==='paused'?'Ton choix est conservé. Reprends quand tu es prêt.':timed()?'Choisis un quart de tour ou garde la position avant l’impact.':'Choisis la position, puis valide la vague.';
  $('result').dataset.state=live?phase:state.status;
  say('info',!live?(state.status==='won'?'Parcours réussi ! ':'Trois vies perdues. ')+state.successes+' vagues réussies, '+state.score+' points'+(timed()?'.':' indicatifs.'):message);
  say('feedback',feedback);
  wheel.dataset.feedback=state.last?state.last.hit?'hit':'miss':'none';
}
function stopClock(){
  epoch++;if(timer!==null)clearTimeout(timer);if(frame!==null)cancelAnimationFrame(frame);timer=frame=null;
}
function schedule(){
  stopClock();if(!running()||!timed())return;
  remaining=Math.max(0,Math.min(tempo(),remaining));deadline=performance.now()+remaining;
  const token=epoch;
  function tick(){
    if(token!==epoch||!running())return;
    if(document.hidden){pause('Partie en pause. Reprends quand tu reviens.');return;}
    const left=deadline-performance.now();
    if(left>0){timer=setTimeout(tick,left);return;}
    impact();
  }
  function animate(){
    if(token!==epoch||!running())return;
    clock.value=Math.max(0,Math.min(tempo(),deadline-performance.now()));
    if(clock.value>0)frame=requestAnimationFrame(animate);
  }
  timer=setTimeout(tick,remaining);frame=requestAnimationFrame(animate);
}
function begin(){
  if(phase!=='idle'&&phase!=='paused'||state.status!=='playing'||document.hidden)return;
  phase='running';message=timed()?'Observe les éclats.':'Prépare la prochaine vague à ton rythme.';draw();buttons[choice+1].focus({preventScroll:true});schedule();
}
function pause(reason='Partie en pause.'){
  if(!running())return;
  if(timed())remaining=Math.max(0,Math.min(tempo(),deadline-performance.now()));
  stopClock();phase='paused';message=reason;draw();
}
function impact(){
  if(!running()||document.hidden)return;
  stopClock();const out=R.resolve(state,choice);
  if(out.reason==='refused')return;
  state=out.state;const last=state.last;choice=0;remaining=tempo();
  feedback='Vague '+last.index+' : '+(last.hit?'+'+last.gain+' point'+(last.gain===1?'':'s')+'.':'Ratée, une vie perdue. Rosace réalignée.');
  message=last.hit?'Bien joué. Regarde la vague suivante.':'Le prochain éclat est à toi.';
  if(state.status!=='playing'){phase='terminal';draw();reset.focus({preventScroll:true});return;}
  draw();schedule();
}
function choose(n){
  if(!running()||!R.ACTIONS.includes(n)||document.hidden)return;
  // If a timer callback was delayed, a late choice cannot retroactively catch
  // the previous wave. Resolve it once, never compensate missed time in bulk.
  if(timed()&&performance.now()>=deadline){impact();return;}
  choice=n;draw();if(timed())clock.value=Math.max(0,Math.min(tempo(),deadline-performance.now()));
}
function restart(){
  stopClock();state=R.start(Number(scenario.value),mode.value,Math.floor(Math.random()*4294967296));
  phase='idle';choice=0;remaining=tempo();deadline=0;message=timed()?'Choisis le parcours, puis commence.':'Entraînement à ton rythme, sans record comparé.';feedback='';draw();
}
buttons.forEach((b,i)=>b.addEventListener('click',()=>choose(i-1)));
toggle.addEventListener('click',()=>{if(running())pause();else begin();});
step.addEventListener('click',()=>{if(!timed())impact();});reset.addEventListener('click',restart);
scenario.addEventListener('change',restart);mode.addEventListener('change',restart);
document.addEventListener('keydown',e=>{
  if(!running()||e.repeat||e.ctrlKey||e.altKey||e.metaKey||e.target.closest?.('input,select,textarea,[contenteditable=true]'))return;
  const action={ArrowLeft:-1,ArrowDown:0,ArrowRight:1}[e.key];if(action===undefined)return;
  e.preventDefault();choose(action);
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause('Partie en pause. Reprends quand tu reviens.');});
window.addEventListener('pagehide',()=>pause('Partie en pause. Reprends quand tu reviens.'));
restart();
