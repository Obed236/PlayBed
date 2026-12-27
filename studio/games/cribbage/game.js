(function(){
  'use strict';
  const R=window.Cribbage,$=id=>document.getElementById(id);
  const buttons=Array.from($('hand').querySelectorAll('button'));
  const ranks=['A','2','3','4','5','6','7','8','9','10','V','D','R'];
  const suits=['Pique','Cœur','Trèfle','Carreau'];
  const compact=['P','Cœ','T','Ca'];
  const cardName=c=>ranks[R.rank(c)-1]+' '+suits[R.suit(c)];
  const short=c=>ranks[R.rank(c)-1]+' '+compact[R.suit(c)];
  let state,mode='solo',starter=1,selected=new Set(),shown=false,serial=0,timer=null;
  function who(p){return mode==='solo'?(p===0?'Toi':'Robot'):'Joueur '+(p+1);}
  function botTurn(){return mode==='solo'&&state.actor===1&&['discard','peg'].includes(state.phase);}
  function currentCards(){return state.phase==='discard'?state.hands[state.actor]:state.phase==='peg'?state.hands[state.actor]:[];}
  function visible(){return ['discard','peg'].includes(state.phase)&&!botTurn()&&(mode==='solo'||shown);}
  function seed(){return Math.floor(Math.random()*4294967296);}
  function reset(alternate=true){
    if(alternate)starter=1-starter;
    serial++;if(timer!==null)clearTimeout(timer);timer=null;
    state=R.create(seed(),starter);selected.clear();shown=false;render();schedule();
  }
  function changeActor(previous){
    if(state.actor!==previous||!['discard','peg'].includes(state.phase)){shown=false;selected.clear();}
  }
  function focusAfter(previousFocus){
    if(previousFocus===document.body||previousFocus===null||previousFocus=== $('action')||buttons.includes(previousFocus)){
      const target=buttons.find(b=>!b.disabled);
      (target||$('action')).focus();
    }
  }
  function schedule(){
    if(!botTurn()||timer!==null)return;
    const generation=serial;
    timer=setTimeout(()=>{
      if(generation!==serial)return;
      timer=null;
      if(!botTurn())return;
      const previousFocus=document.activeElement,actor=state.actor;
      if(state.phase==='discard'){
        R.discard(state,actor,R.chooseDiscard(state.hands[actor],state.dealer===actor));
      }else{
        const choice=R.choosePlay(state.remaining[actor],state.sequence,state.count);
        if(choice===null)return;
        R.play(state,actor,choice);
      }
      changeActor(actor);render();focusAfter(previousFocus);schedule();
    },250);
  }
  function render(){
    for(let i=0;i<2;i++){
      $('name'+i).textContent=who(i);
      $('score'+i).textContent=Math.min(state.scores[i],R.TARGET)+' / '+R.TARGET;
      $('dealer'+i).textContent=i===state.dealer?'Donneur · crib':'Non-donneur';
    }
    $('round').textContent='Manche '+state.round;
    $('cut').textContent=state.cut===null?'Cachée':cardName(state.cut);
    $('count').textContent=state.count+' / 31';
    $('sequence').textContent=state.sequence.length?'Série : '+state.sequence.map(short).join(' · '):'Série vide.';
    // Event generated exclusively by local rules; no hidden cards shown.
    $('event').textContent=(state.played.length&&['peg','count'].includes(state.phase)?'Dernière carte : '+cardName(state.played.at(-1).card)+'. ':'')+state.event.replace(/Joueur [12]/g,name=>who(Number(name.at(-1))-1)).replace('Toi joue.','Tu joues.').replace('Robot joue.','Le robot joue.');
    const r=state.reveal;
    $('revealed').textContent=r?(r.crib?'Crib':who(r.player))+' : '+r.cards.map(short).join(' · ')+' + coupe. 15 : '+r.points.fifteens+' · paires : '+r.points.pairs+' · suites : '+r.points.runs+' · famille : '+r.points.flush+' · Valet : '+r.points.nobs:'Crib : '+state.crib.length+' carte(s) cachée(s).';
    const action=$('action');
    action.disabled=false;
    let status='',title='Main',button='Continuer';
    if(state.phase==='finished'){status=mode==='solo'?(state.winner===0?'Tu gagnes la partie.':'Le robot gagne la partie.'):who(state.winner)+' gagne la partie.';title='Partie terminée';button='Revanche';}
    else if(state.phase==='round-end'){status='Manche terminée. Le donneur change.';button='Manche suivante';}
    else if(state.phase==='count'){status='Décompte '+(state.countStep+1)+' sur 3.';button=state.countStep===2?'Compter le crib':'Compter la main';}
    else if(botTurn()){status='Le robot joue.';title='Main du robot';button='Robot en cours';action.disabled=true;}
    else if(!visible()){status='Passe l’écran à '+who(state.actor)+'.';title='Main cachée';button='Afficher ma main';}
    else{
      title=who(state.actor)+' · '+(state.phase==='peg'?state.remaining[state.actor].length:currentCards().length)+' cartes';
      if(state.phase==='discard'){status='Choisis deux cartes pour le crib ('+selected.size+'/2).';button='Donner 2 cartes';action.disabled=selected.size!==2;}
      else {status='Pose une carte sans dépasser 31.';button='Choisis une carte';action.disabled=true;}
    }
    $('status').textContent=status;$('hand-title').textContent=title;action.textContent=button;
    const cards=visible()?currentCards():[];
    buttons.forEach((b,i)=>{
      const c=cards[i],open=c!==undefined,played=open&&state.phase==='peg'&&!state.remaining[state.actor].includes(c),legal=open&&!played&&(state.phase==='discard'||R.legalCards(state,state.actor).includes(c));
      b.textContent=open?(played?'Jouée':cardName(c)):'Cachée';
      b.dataset.hidden=open&&!played?'no':'yes';b.dataset.red=open&&[1,3].includes(R.suit(c))?'yes':'no';
      b.setAttribute('aria-label',open?(played?'Carte jouée':cardName(c)+(legal?'':', dépasse 31')):'Carte non affichée');
      b.setAttribute('aria-pressed',String(open&&selected.has(c)));
      b.disabled=!legal;
    });
  }
  buttons.forEach((b,i)=>{
    b.addEventListener('click',()=>{
      if(!visible()||b.disabled)return;
      const c=currentCards()[i],actor=state.actor;
      if(state.phase==='discard'){
        if(selected.has(c))selected.delete(c);else if(selected.size<2)selected.add(c);
        render();
      }else if(R.play(state,actor,c)){
        changeActor(actor);render();focusAfter(b);schedule();
      }
    });
    b.addEventListener('keydown',e=>{
      const step={ArrowLeft:-1,ArrowRight:1,ArrowUp:-3,ArrowDown:3}[e.key];
      if(!step)return;
      for(let j=i+step;j>=0&&j<buttons.length;j+=step){
        if(Math.abs(step)===1&&Math.floor(j/3)!==Math.floor(i/3))break;
        if(!buttons[j].disabled){e.preventDefault();buttons[j].focus();break;}
      }
    });
  });
  $('action').addEventListener('click',()=>{
    if($('action').disabled)return;
    if(state.phase==='finished'){reset();return;}
    if(state.phase==='round-end'){R.nextRound(state);selected.clear();shown=false;render();schedule();return;}
    if(state.phase==='count'){R.countNext(state);render();return;}
    if(!visible()){shown=true;render();buttons.find(b=>!b.disabled)?.focus();return;}
    if(state.phase==='discard'&&selected.size===2){
      const actor=state.actor;
      R.discard(state,actor,[...selected]);selected.clear();changeActor(actor);render();focusAfter($('action'));schedule();
    }
  });
  $('mode').addEventListener('change',()=>{mode=$('mode').value;starter=1;reset(false);});
  $('restart').addEventListener('click',()=>reset());
  reset(false);
})();
