(function(){
  'use strict';
  const R=window.VitrauxFragmentes,by=id=>document.getElementById(id);
  const cards=Array.from(document.querySelectorAll('.option'));
  const check=by('validate'),next=by('next'),replay=by('replay'),status=by('status');
  const glyphs=['○','△','□','◇','+'];
  let state=R.initial(),shown=-1;
  function describe(values,size){
    const rows=[];
    for(let i=0;i<size;i++)rows.push('Ligne '+(i+1)+' : '+values.slice(i*size,(i+1)*size).map(v=>v===null?'masqué':R.symbols[v]).join(', '));
    return rows.join('. ');
  }
  function draw(node,values,size){
    node.dataset.size=String(size);node.replaceChildren();
    for(const v of values){
      const c=document.createElement('span');c.className='cell';c.dataset.symbol=v===null?'masked':String(v);
      c.textContent=v===null?'·':glyphs[v];c.setAttribute('aria-hidden','true');node.append(c);
    }
  }
  function displayLevel(){
    const l=R.levels[state.index];
    by('round-name').textContent=l.name;
    l.views.forEach((v,i)=>{
      const el=by(i?'view-b':'view-a');draw(el,v,l.size);el.setAttribute('aria-label','Fenêtre '+(i?'B':'A')+'. '+describe(v,l.size));
    });
    cards.forEach((card,i)=>{
      draw(card.querySelector('.pattern'),l.choices[state.orders[state.index][i]],l.size);
      card.setAttribute('aria-label','Vitrail '+(i+1)+'. '+describe(l.choices[state.orders[state.index][i]],l.size));
    });
    shown=state.index;
  }
  function render(message){
    if(shown!==state.index)displayLevel();
    by('level').textContent=(state.index+1)+' / 6';
    by('score').textContent=R.score(state)+' / 600';
    cards.forEach((card,i)=>{
      const rejected=state.rejected.includes(i);
      card.disabled=state.won||rejected;
      card.dataset.rejected=String(rejected);
      card.querySelector('.option-label').textContent='Vitrail '+(i+1)+(rejected?' (écarté)':'');
      card.setAttribute('aria-pressed',String(state.selected===i));
    });
    check.hidden=state.won;check.disabled=state.selected===null||state.won;
    next.hidden=!state.won||state.finished;
    next.textContent=state.index===R.levels.length-1?'Voir le résultat':'Verrière suivante';
    if(message!==undefined)status.textContent=message;
  }
  cards.forEach((card,i)=>card.addEventListener('click',()=>{
    state=R.choose(state,i);render('Vitrail '+(i+1)+' sélectionné.');
  }));
  check.addEventListener('click',()=>{
    const old=state;state=R.submit(state);
    if(state===old)return;
    if(state.won){
      render('Les deux fenêtres correspondent. '+state.scores.at(-1)+' / 100 points.');next.focus();
    }else{
      render('Ce vitrail contredit au moins une fenêtre. Compare les symboles et essaie une autre proposition.');
      cards.find(c=>!c.disabled)?.focus();
    }
  });
  next.addEventListener('click',()=>{
    state=R.next(state);
    if(state.finished){render('Partie terminée : '+R.score(state)+' / 600 points.');replay.focus();}
    else{render('Compare les deux nouvelles fenêtres.');cards[0].focus();}
  });
  replay.addEventListener('click',()=>{state=R.initial();shown=-1;render('Nouvelle partie.');cards[0].focus();});
  render('Observe les fenêtres A et B.');
})();
