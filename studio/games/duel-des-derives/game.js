'use strict';
const R=window.Derives,$=id=>document.getElementById(id),board=$('board'),labels={N:'Nord',E:'Est',S:'Sud',O:'Ouest'},destinations={N:'le nord',E:'l’est',S:'le sud',O:'l’ouest'};
const controls=Object.fromEntries(R.DIRS.map(d=>[d,$('wind-'+d)]));
let state,timer=null,generation=0,record=[0,0,0],message='',preferred='N';
const name=p=>state.mode==='local'?'Joueur '+(p===0?'A':'B'):p===0?'Toi (A)':'Robot (B)';
const active=()=>state.status==='playing'&&!(state.mode==='solo'&&state.player===1);
const say=(id,text)=>{if($(id).textContent!==text)$(id).textContent=text;};
const coord=i=>'Ligne '+(Math.floor(i/R.SIZE)+1)+', colonne '+(i%R.SIZE+1);
const cells=Array.from({length:R.CELLS},(_,i)=>{
  const cell=document.createElement('div');cell.className='cell';cell.dataset.index=String(i);cell.setAttribute('role','img');
  const boat=document.createElement('span');boat.className='boat';boat.setAttribute('aria-hidden','true');
  const reef=document.createElement('span');reef.className='reef';reef.textContent='R';reef.setAttribute('aria-hidden','true');cell.append(boat,reef);board.append(cell);return {cell,boat};
});
function draw(){
  const playing=state.status==='playing',last=state.last,available=R.options(state),moved=new Set(last?.moves.flatMap(m=>m.to===null?[]:[m.to])||[]);
  for(let player=0;player<2;player++){
    $('name'+player).textContent=name(player);$('score'+player).textContent=state.scores[player]+' / 4';$('card'+player).dataset.current=playing&&state.player===player?'yes':'no';
    $('reserve'+player).textContent=R.DIRS.map((d,i)=>d+' '+state.stock[player][i]).join(' · ');
  }
  $('round').textContent=(playing?state.round+1:state.round)+' / '+R.ROUNDS;
  $('starter').textContent=playing?'1er : '+name((state.starter+state.round)%2):'Partie achevée';
  const turn=!playing?'Partie terminée.':active()?(state.mode==='solo'?'À toi (A)':'Tour du joueur '+(state.player===0?'A':'B'))+' ('+(state.slot+1)+'/2).':'Le robot choisit son vent.';
  say('turn',turn+(last?' Dernier vent : '+labels[last.dir]+'.':' Aucun vent joué.'));
  cells.forEach(({cell,boat},i)=>{const v=state.board[i];cell.dataset.reef=v===-1?'yes':'no';cell.dataset.boat=v===1?'a':v===2?'b':'none';cell.dataset.moved=moved.has(i)?'yes':'no';boat.textContent=v===1?'A':v===2?'B':'';cell.setAttribute('aria-label',coord(i)+(v===-1?', récif':v===1?', barque A':v===2?', barque B':', eau libre')+(moved.has(i)?', déplacée au dernier vent':''));});
  for(const [i,d] of R.DIRS.entries()){
    const b=controls[d],n=state.stock[state.player][i],inverse=R.blocked(state,d),legal=active()&&available.includes(d),points=R.shift(state.board,d).points;
    const count=n+' restant'+(n>1?'s':'');
    const reason=!playing?'Partie terminée':inverse?'Vent opposé interdit':n===0?'Réserve épuisée':!active()?'Tour du robot':'A +'+points[0]+' / B +'+points[1];
    b.querySelector('small').textContent=count+'\n'+reason;b.disabled=!legal;b.setAttribute('aria-label',labels[d]+', '+count+', '+reason);
    b.dataset.reason=reason;
  }
  say('guidance',!playing?'Rejoue pour une revanche.':state.scores.every(n=>n===4)?'Toutes les barques sont sorties. Dernier vent pour égaliser les tours.':!active()?'Attends le choix du robot.':last?'Vent inverse interdit : '+labels[R.opposite(last.dir)]+'. Les gains indiqués sont ceux du prochain vent.':'Choisis un vent. Il déplace les deux flottilles d’une case.');
  $('result').dataset.state=state.status;
  const info=!playing?(state.status==='draw'?(state.scores.every(n=>n===4)?'Égalité maximale, huit barques sorties.':'Partie nulle.'):(state.status==='won'?state.mode==='solo'?'Victoire !':'Victoire du joueur A.':state.mode==='solo'?'Le robot gagne.':'Victoire du joueur B.'))+' A '+state.scores[0]+' / B '+state.scores[1]+'.':message||'La flottille A vise le nord, la B le sud.';
  say('info',info);$('record').textContent='Parties : A '+record[0]+' / B '+record[1]+' / Nuls '+record[2];
}
function focusWind(){if(!active())return;const available=R.options(state);if(!available.length)return;if(!available.includes(preferred))preferred=available[0];controls[preferred].focus({preventScroll:true});}
function play(dir){
  if(!active())return;
  if(!R.options(state).includes(dir)){message=R.blocked(state,dir)?'Le vent opposé au précédent est interdit.':'Il ne reste plus de réserve dans cette direction.';draw();return;}
  preferred=dir;const result=R.apply(state,dir);if(result.reason==='refused')return;state=result.state;afterMove();
}
function afterMove(fromBot=false){
  // When the robot finishes asynchronously, restore focus only if the player
  // stayed with the wind controls, or focus was lost when they were disabled.
  // A deliberate focus on Mode, Rejouer or the rules must not be stolen.
  const focused=document.activeElement;
  const restore=!fromBot||!focused||focused===document.body||focused===document.documentElement||Object.values(controls).includes(focused)||board.contains(focused);
  const last=state.last,actor=state.mode==='solo'&&last.actor===0?'Tu':state.mode==='solo'?'Le robot':'Le joueur '+(last.actor===0?'A':'B');
  message=actor+(actor==='Tu'?' souffles':' souffle')+' vers '+destinations[last.dir]+'. '+last.moves.length+' barque'+(last.moves.length===1?'':'s')+' en mouvement. A +'+last.points[0]+' / B +'+last.points[1]+'.';
  if(state.status!=='playing'){record[state.winner===null?2:state.winner]++;draw();if(restore)$('reset').focus({preventScroll:true});return;}
  draw();if(active()){if(restore)focusWind();}else scheduleBot();
}
function scheduleBot(){
  if(active()||state.status!=='playing')return;
  const epoch=generation;
  timer=setTimeout(()=>{if(epoch!==generation||state.status!=='playing'||state.mode!=='solo'||state.player!==1)return;
    timer=null;const dir=R.robot(state),out=R.apply(state,dir);if(out.reason==='refused'){message='Le robot ne peut pas jouer. Rejoue pour recommencer.';draw();return;}state=out.state;afterMove(true);
  },matchMedia('(prefers-reduced-motion: reduce)').matches?0:160);
}
function reset(replay){
  if(timer!==null)clearTimeout(timer);timer=null;generation++;
  const starter=replay&&state?1-state.starter:0;if(!replay)record=[0,0,0];
  state=R.start($('mode').value,starter);message='';preferred='N';draw();if(!active())scheduleBot();
}
for(const d of R.DIRS){controls[d].addEventListener('focus',()=>{preferred=d;});controls[d].addEventListener('click',()=>play(d));}
document.addEventListener('keydown',e=>{if(!active()||e.repeat||e.ctrlKey||e.altKey||e.metaKey||e.target.closest?.('input,select,textarea,[contenteditable=true]'))return;const d={ArrowUp:'N',ArrowRight:'E',ArrowDown:'S',ArrowLeft:'O'}[e.key];if(d){e.preventDefault();play(d);}});
$('mode').addEventListener('change',()=>reset(false));$('reset').addEventListener('click',()=>reset(true));reset(false);
