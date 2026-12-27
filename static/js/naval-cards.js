(() => {
 const root=document.querySelector('[data-nc-game]'); if(!root)return;
 const $=id=>document.getElementById(id),game=root.dataset.ncGame,naval=game==='bataille-navale';
 const endpoint=root.dataset.endpoint,token=root.dataset.token;
 let state=null, saved=root.dataset.resume, pending=false, polling=false, selected=0,vertical=false, revealSeat=null, chosen=null;
 const suits=['Pique','Cœur','Carreau','Trèfle'], ranks=['A','2','3','4','5','6','7','8','9','10','V','D','R'];
 const message=text=>{$('nc-error').textContent=text||'';$('nc-error').hidden=!text;};
 const screen=id=>['nc-menu','nc-lobby','nc-game'].forEach(x=>$(x).hidden=x!==id);
 // A pending eight belongs only to one visible hand at one revision.
 const clearChoice=()=>{chosen=null;if(!naval)$('nc-choose').hidden=true;};
 const choiceMatches=s=>Boolean(chosen&&s&&s.phase==='play'&&s.code===chosen.code&&s.revision===chosen.revision&&
   s.turn===chosen.turn&&s.hand_seat===chosen.handSeat&&s.legal?.includes(chosen.card));
 async function api(data,code){
  const res=await fetch(endpoint+(data?'':'?code='+encodeURIComponent(code)),{method:data?'POST':'GET',headers:data?{'Content-Type':'application/json','X-Naval-Token':token}:{},body:data?JSON.stringify(data):undefined,cache:'no-store'});
  let v={};try{v=await res.json();}catch(_){}
  if(!res.ok){if(v.state)render(v.state);throw Error(v.error|| (res.status===404?'Salon indisponible.':'Action impossible. Vérifie ta connexion.'));}
  return v;
 }
 function button(text,cb){const b=document.createElement('button');b.type='button';b.textContent=text;b.addEventListener('click',cb);return b;}
 function render(next,launchFresh=false){
  if(state && next.code===state.code && next.revision<state.revision)return;
  if(!naval){
   if(chosen&&!choiceMatches(next))clearChoice();
   if(state&&(next.code!==state.code||(state.phase==='end'&&next.phase==='play')))revealSeat=null;
  }
  state=next;saved=next.phase==='end'?'':next.code;$('nc-resume').hidden=next.phase==='end';
  window.PlayBedLaunch?.phase(next.phase==="lobby"?"waiting":next.phase==="end"?"finished":"playing",false,launchFresh);
  if(next.phase==='lobby'){
   screen('nc-lobby');$('nc-lobby-code').textContent=next.code;$('nc-lobby-players').replaceChildren(...next.players.map(n=>{const p=document.createElement('span');p.textContent=n;return p;}));
   const status=$('nc-lobby-status'),label=next.players.length+'/'+next.capacity+' joueurs · '+(naval?'En attente du deuxième joueur':next.players.length<2?'En attente des autres joueurs':next.seat===0?'Tu peux lancer la partie':'En attente de l’hôte');
   if(status.textContent!==label)status.textContent=label;
   $('nc-start').hidden=next.seat!==0 || next.players.length<2;return;
  }
  screen('nc-game');$('nc-game').dataset.phase=next.phase;
  $('nc-players').replaceChildren(...next.players.map((n,i)=>{const d=document.createElement('div');d.className='nc-player'+(next.turn===i&&next.phase==='play'?' active':'');const b=document.createElement('strong');b.textContent=n;d.append(b);const s=document.createElement('small');s.textContent=next.counts?next.counts[i]+' cartes · '+next.wins[i]+' victoire(s)':next.wins[i]+' victoire(s)';d.append(s);return d;}));
  $('nc-turn').textContent=next.phase==='end'?(next.winner===-1?'Match nul':next.players[next.winner]+' gagne !'):next.phase==='placement'?(next.ready[next.seat]?'En attente de l’autre flotte':'Prépare ta flotte'):('Tour de '+next.players[next.turn]+(next.last?' · '+next.players[next.last.seat]+' : '+next.last.result:''));
  window.PlayBedMotion?.duelResult($('nc-turn'),next.phase==='end'?next.winner:null,next.seat,next.mode,next.players,-1);
  $('nc-rematch').hidden=next.phase!=='end'||next.seat!==0;
  if(naval)renderNaval(next);else renderCards(next);
 }
 function grid(id,s,enemy){
  const board=$(id), ship=enemy?(s.enemy_fleet||[]).flat():s.fleet.flat(), shots=enemy?s.shots:s.incoming, hits=enemy?s.hits:ship.filter(c=>shots.includes(c)), sunk=enemy?s.sunk.flat():s.fleet.filter(a=>a.every(c=>shots.includes(c))).flat();
  board.replaceChildren(...Array.from({length:100},(_,i)=>{
   const b=button('',()=>enemy?act({action:'shot',cell:i}):act({action:'place',ship:selected,vertical,cell:i}));
   const at=String.fromCharCode(65+Math.floor(i/10))+(i%10+1);
   const css=sunk.includes(i)?'sunk':hits.includes(i)?'hit':shots.includes(i)?'miss':ship.includes(i)?'ship':'';
   b.className=css+(id==='nc-own'&&s.phase==='placement'&&s.fleet[selected].includes(i)?' selected-ship':'');b.textContent=css==='hit'||css==='sunk'?'×':css==='miss'?'·':'';
   b.setAttribute('aria-label',at+(css?' '+css:' libre'));b.disabled=enemy?(s.phase!=='play'||s.turn!==s.seat||shots.includes(i)):(s.phase!=='placement'||s.ready[s.seat]);return b;
  }));
 }
 function renderNaval(s){ grid('nc-own',s,false);$('nc-enemy-panel').hidden=s.phase==='placement';if(s.phase!=='placement')grid('nc-enemy',s,true);$('nc-place').hidden=s.phase!=='placement'||s.ready[s.seat];
 $('nc-ships').replaceChildren(...[5,4,3,3,2].map((n,i)=>{const b=button('Navire '+(i+1)+' ('+n+')',()=>{selected=i;renderNaval(s)});b.classList.toggle('active',i===selected);return b;}));}
 function cardFace(card,click){const b=click?button('',click):document.createElement('div');b.dataset.motionKey=String(card);b.className='nc-card'+([1,2].includes(Math.floor(card/13))?' red':'');const a=document.createElement('strong');a.textContent=ranks[card%13];const c=document.createElement('small');c.textContent=suits[Math.floor(card/13)];b.append(a,c);return b;}
 function renderCards(s){
  $('nc-top-card').replaceChildren(cardFace(s.top));$('nc-suit').textContent='Couleur : '+suits[s.suit];$('nc-deck-count').textContent=s.deck_count+' cartes';
  const handoff=s.mode==='local'&&s.phase==='play'&&revealSeat!==s.hand_seat;
  $('nc-handoff').hidden=!handoff;$('nc-handoff-name').textContent='Passe le téléphone à '+s.players[s.hand_seat];
  $('nc-hand-wrap').hidden=handoff;$('nc-draw').disabled=handoff||s.phase!=='play'||(s.mode!=='local'&&s.turn!==s.seat);
  if(handoff){clearChoice();$('nc-hand').replaceChildren();return;}
  $('nc-hand').replaceChildren(...s.hand.map(c=>{const b=cardFace(c,()=>{
   if(pending||!state||state.phase!=='play'||state.code!==s.code||state.revision!==s.revision||
      state.turn!==s.turn||state.hand_seat!==s.hand_seat||!state.legal?.includes(c))return;
   if(c%13===7){chosen={card:c,code:s.code,revision:s.revision,turn:s.turn,handSeat:s.hand_seat};$('nc-choose').hidden=false;}
   else act({action:'card',card:c});
  });b.disabled=!s.legal.includes(c);b.classList.toggle('playable',!b.disabled);return b;}));
 }
 async function act(data){if(pending)return;if(!naval)clearChoice();pending=true;message('');try{const next=await api({...data,...(state&&data.action!=='create'&&data.action!=='join'?{code:state.code,revision:state.revision}:{})});const freshLaunch=data.action==='create'||(data.action==='join'&&saved!==next.code);if(freshLaunch)window.PlayBedLaunch?.reset();render(next,freshLaunch);}catch(e){message(e.message);}finally{pending=false;}}
 function create(mode){
  const capacity=$('nc-cap');
  if(capacity&&!capacity.reportValidity())return;
  revealSeat=null;act({action:'create',mode,name:$('nc-name')?.value,capacity:capacity?capacity.valueAsNumber:2});
 }
 root.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>create(b.dataset.mode));
 $('nc-join').onsubmit=e=>{e.preventDefault();act({action:'join',code:$('nc-code').value,name:$('nc-name')?.value});};
 $('nc-resume').onclick=async()=>{
  if(pending||!saved)return;
  const code=saved;pending=true;if(!naval)clearChoice();
  try{
   const next=await api(null,code);
   if(next.phase==='end'){
    saved='';state=null;revealSeat=null;window.PlayBedLaunch?.reset();$('nc-resume').hidden=true;screen('nc-menu');
    message("Cette partie est terminée. Choisis un nouveau mode.");return;
   }
   render(next);
  }catch(e){saved='';message(e.message);$('nc-resume').hidden=true;}finally{pending=false;}
 };
 $('nc-copy').onclick=async()=>{const u=new URL(location.pathname,location.origin);u.searchParams.set('join',state.code);try{await navigator.clipboard.writeText(u.href);$('nc-copy').textContent='Lien copié';}catch(_){message('Code : '+state.code);}};
 $('nc-start').onclick=()=>act({action:'start'});$('nc-rematch').onclick=()=>{revealSeat=null;act({action:'rematch'});};
 root.querySelectorAll('[data-back]').forEach(b=>b.onclick=()=>{if(pending)return;if(!naval)clearChoice();state=null;revealSeat=null;window.PlayBedLaunch?.reset();screen('nc-menu');message('');});
 if(naval){$('nc-orient').onclick=()=>{vertical=!vertical;$('nc-orient').textContent=vertical?'Vertical':'Horizontal';};$('nc-shuffle').onclick=()=>act({action:'shuffle'});$('nc-ready').onclick=()=>act({action:'ready'});}
 else{
  $('nc-draw').onclick=()=>act({action:'draw'});
  $('nc-reveal').onclick=()=>{if(!state||state.mode!=='local'||state.phase!=='play')return;revealSeat=state.hand_seat;renderCards(state);};
  $('nc-suits').replaceChildren(...suits.map((s,i)=>button(s,()=>{
   if(pending||!choiceMatches(state)){clearChoice();return;}
   const card=chosen.card;clearChoice();act({action:'card',card,suit:i});
  })));
  $('nc-cancel').onclick=clearChoice;
 }
 const params=new URLSearchParams(location.search),incoming=params.get('join');
 if(incoming&&/^\d{5}$/.test(incoming)){$('nc-code').value=incoming;if(!$('nc-name'))act({action:'join',code:incoming});}
 else if(params.get('resume')==='1'&&saved)$('nc-resume').click();
 else if(params.get('auto')==='online')create('online');
 else if(saved){
  const code=saved;api(null,code).then(s=>{
   if(saved!==code||state)return;
   $('nc-resume').hidden=s.phase==='end';
   if(s.phase==='end')saved='';
  }).catch(()=>{});
 }
 setInterval(async()=>{if(!state||state.mode!=='online'||pending||polling||document.hidden)return;let code=state.code;polling=true;try{const next=await api(null,code);if(state&&code===state.code&&next.revision>state.revision&&!pending)render(next);}catch(e){if(!pending)message(e.message);}finally{polling=false;}},1300);
})();
