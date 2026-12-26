'use strict';
const R=window.Toits,$=id=>document.getElementById(id),board=$('board');
const labels={N:'Nord',E:'Est',S:'Sud',O:'Ouest'},arrows={N:'↓',E:'←',S:'↑',O:'→'},kindLabel={low:'bas',high:'haut'};
let state,action='low',anchor=null,cursor=0,timer=null,generation=0,record=[0,0,0],message='',renderedRound=-1;
const say=(id,text)=>{if($(id).textContent!==text)$(id).textContent=text;};
const name=p=>state.mode==='local'?'Joueur '+(p===0?'A':'B'):p===0?'Toi (A)':'Robot (B)';
const coord=i=>'ligne '+(Math.floor(i/4)+1)+', colonne '+(i%4+1);
const active=()=>state.status==='playing'&&!(state.mode==='solo'&&state.player===1);
const cells=Array.from({length:R.CELLS},(_,i)=>{
  const b=document.createElement('button');b.type='button';b.className='cell';b.dataset.index=String(i);
  const tag=document.createElement('span');tag.className='coord';tag.textContent=(Math.floor(i/4)+1)+'.'+(i%4+1);tag.setAttribute('aria-hidden','true');
  const cap=document.createElement('span');cap.className='cap';cap.setAttribute('aria-hidden','true');
  const mark=document.createElement('strong');mark.className='mark';const height=document.createElement('span');height.className='height';cap.append(mark,height);
  const gain=document.createElement('span');gain.className='gain';gain.setAttribute('aria-hidden','true');b.append(tag,cap,gain);
  b.addEventListener('focus',()=>{cursor=i;tab();});b.addEventListener('click',()=>choose(i));
  b.addEventListener('keydown',e=>{
    if(e.key==='Escape'){e.preventDefault();if(active()&&action==='move'){anchor=null;draw();}return;}
    const offset={ArrowLeft:-1,ArrowRight:1,ArrowUp:-4,ArrowDown:4}[e.key];if(offset===undefined)return;
    e.preventDefault();if(offset===-1&&cursor%4===0||offset===1&&cursor%4===3)return;
    const n=cursor+offset;if(n>=0&&n<16)focus(n);
  });
  board.append(b);return {b,cap,mark,height,gain};
});
function tab(){cells.forEach(({b},i)=>b.tabIndex=i===cursor?0:-1);}
function focus(i){cursor=i;tab();cells[i].b.focus({preventScroll:true});}
function chooseDefault(){
  const stock=R.stocks(state.board,state.player);action=stock[0]>0?'low':stock[1]>0?'high':'move';anchor=null;
  const first=R.options(state).find(a=>a.type==='place'&&a.kind===action)||R.options(state)[0];cursor=first?(first.type==='place'?first.to:first.from):0;
}
function choices(){
  if(!active())return [];
  if(action==='move')return state.board.flatMap((v,i)=>R.owner(v)===state.player||anchor!==null&&!v?[i]:[]);
  return R.options(state).filter(a=>a.type==='place'&&a.kind===action).map(a=>a.to);
}
function draw(){
  const playing=state.status==='playing',dir=playing?R.direction(state.round):state.lastHarvest.dir,ray=R.harvest(state.board,dir),legal=new Set(choices()),stock=R.stocks(state.board,state.player);
  for(let p=0;p<2;p++){
    $('name'+p).textContent=name(p);$('score'+p).textContent=state.scores[p];const left=R.stocks(state.board,p);
    $('stock'+p).textContent='Réserve : '+left[0]+' bas, '+left[1]+' haut'+(left[1]>1?'s':'');$('card'+p).dataset.current=playing&&state.player===p?'yes':'no';
  }
  $('round').textContent=(playing?state.round+1:R.ROUNDS)+' / '+R.ROUNDS;
  $('starter').textContent=playing?'1er : '+name((state.starter+state.round)%2):'Partie achevée';
  say('turn',!playing?'Partie terminée':active()?(state.mode==='solo'?'À toi (A)':'Tour du joueur '+(state.player===0?'A':'B'))+' ('+(state.slot+1)+'/2)':'Le robot choisit son toit.');
  $('sun').textContent=(playing?'Soleil : ':'Dernier soleil : ')+labels[dir]+' '+arrows[dir];
  const next=[];if(playing)for(let i=1;i<=2&&state.round+i<R.ROUNDS;i++)next.push(labels[R.direction(state.round+i)]);
  $('next-sun').textContent=next.length?'Ensuite : '+next.join(', '):playing?'Dernière manche':'';
  board.dataset.direction=dir;
  cells.forEach(({b,cap,mark,height,gain},i)=>{
    const v=state.board[i],p=R.owner(v),kind=R.kind(v);b.dataset.owner=p<0?'empty':p?'b':'a';b.dataset.kind=kind||'empty';b.dataset.shadow=ray.shadow[i]?'yes':'no';b.dataset.legal=legal.has(i)?'yes':'no';b.dataset.selected=anchor===i?'yes':'no';b.dataset.last=state.last?.to===i?'yes':'no';
    cap.hidden=!v;mark.textContent=v?(p===0?'A':'B'):'';height.textContent=v?(kind==='low'?'Bas':'Haut'):'';gain.hidden=!v;gain.textContent=v?ray.cellPoints[i]+' pt':'';
    b.setAttribute('aria-pressed',String(anchor===i));b.setAttribute('aria-disabled',String(!legal.has(i)));
    b.setAttribute('aria-label',coord(i)+(v?', joueur '+(p===0?'A':'B')+', capteur '+kindLabel[kind]+', '+ray.cellPoints[i]+' point'+(ray.cellPoints[i]===2?'s':''):', toit libre')+(ray.shadow[i]?', ombre':', éclairé')+(anchor===i?', sélectionné':'')+(legal.has(i)?', action possible':''));
  });
  tab();
  for(const k of ['low','high','move']){$(k).setAttribute('aria-pressed',String(action===k));$(k).disabled=!active()||(k==='move'?!state.board.some(v=>R.owner(v)===state.player):stock[k==='low'?0:1]<=0);}
  $('guidance').textContent=!playing?'Rejoue pour une revanche.':!active()?'Attends le choix du robot.':action==='move'?(anchor===null?'Choisis un de tes capteurs.':'Choisis un toit libre pour ce capteur, ou Échap pour annuler.'):'Choisis un toit libre pour poser ton capteur '+kindLabel[action]+'.';
  $('preview').textContent=(playing?'Si la lumière se déclenche maintenant : ':'Dernière récolte : ')+'A +'+ray.points[0]+' / B +'+ray.points[1];
  const last=state.lastHarvest;
  $('preview').parentElement.dataset.pulse=last&&last.round!==renderedRound?'yes':'no';
  renderedRound=last?.round??-1;
  say('harvest',last&&playing?'Manche '+last.round+' ('+labels[last.dir]+') : A +'+last.points[0]+' / B +'+last.points[1]+' ajoutés au score.':!last?'Les gains sont ajoutés après les deux tours.':'');
  $('result').dataset.state=state.status;
  const info=state.status==='draw'?'Égalité !':state.status==='won'?(state.mode==='solo'?'Victoire !':'Victoire du joueur A !'):state.status==='lost'?(state.mode==='solo'?'Le robot gagne.':'Victoire du joueur B !'):message||'La lumière change de côté après chaque manche.';
  say('info',info+(!playing?' A '+state.scores[0]+' / B '+state.scores[1]+'.':''));
  $('record').textContent='Parties : A '+record[0]+' / B '+record[1]+' / Nuls '+record[2];
}
function chooseAction(k){
  if(!active()||$(k).disabled)return;
  action=k;anchor=null;message='';const legal=choices();if(legal.length)cursor=legal[0];draw();if(legal.length)focus(cursor);
}
function choose(i){
  if(!active())return;
  cursor=i;
  if(action==='move'&&R.owner(state.board[i])===state.player){anchor=anchor===i?null:i;message='';draw();focus(i);return;}
  const a=action==='move'?{type:'move',from:anchor,to:i}:{type:'place',kind:action,to:i};
  if(action==='move'&&anchor===null){message='Choisis d’abord un de tes capteurs.';draw();return;}
  const out=R.apply(state,a);if(out.reason==='refused'){message='Choisis un toit libre indiqué.';draw();return;}
  state=out.state;afterMove(out.reason);
}
function afterMove(reason){
  const last=state.last;
  message=state.mode==='solo'&&last.player===0?(last.type==='place'?'Tu poses un capteur.':'Tu déplaces un capteur.'):(state.mode==='local'?'Le joueur '+(last.player===0?'A':'B'):'Le robot')+(last.type==='place'?' pose un capteur.':' déplace un capteur.');
  if(state.status!=='playing'){
    record[state.winner===null?2:state.winner]++;anchor=null;draw();$('reset').focus({preventScroll:true});return;
  }
  chooseDefault();draw();
  if(active())focus(cursor);else scheduleBot();
}
function scheduleBot(){
  if(active()||state.status!=='playing')return;
  const epoch=generation;
  timer=setTimeout(()=>{
    if(epoch!==generation||state.status!=='playing'||state.mode!=='solo'||state.player!==1)return;
    timer=null;const a=R.robot(state),out=R.apply(state,a);
    if(out.reason==='refused'){message='Le robot ne peut pas jouer. Rejoue pour recommencer.';draw();return;}
    state=out.state;afterMove(out.reason);
  },matchMedia('(prefers-reduced-motion: reduce)').matches?0:160);
}
function reset(replay){
  if(timer!==null)clearTimeout(timer);timer=null;generation++;
  const starter=replay&&state?1-state.starter:0;if(!replay)record=[0,0,0];
  state=R.start($('mode').value,starter);message='';renderedRound=-1;chooseDefault();draw();if(!active())scheduleBot();
}
for(const k of ['low','high','move'])$(k).addEventListener('click',()=>chooseAction(k));$('mode').addEventListener('change',()=>reset(false));$('reset').addEventListener('click',()=>reset(true));reset(false);
