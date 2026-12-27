(function(){
  'use strict';
  const R=globalThis.RectangleRules,$=id=>document.getElementById(id),board=$('board'),select=$('level'),progress=$('progress'),selection=$('selection'),result=$('result'),status=$('status'),cancel=$('cancel'),undo=$('undo'),hint=$('hint'),reset=$('reset'),next=$('next');
  let index=0,level=R.LEVELS[0],state=R.initial(),first=null,cursor=0,shownHint=null,cells=[];
  const name=p=>`Ligne ${Math.floor(p/level.size)+1}, colonne ${p%level.size+1}`;
  const message=text=>{status.textContent=text;};
  function render(){
    const n=level.size,covered=state.placed.reduce((sum,p)=>sum+p.cells.length,0),preview=first===null?null:R.rectangle(level,first,cursor);
    progress.textContent=`${covered} / ${n*n}`;
    selection.textContent=state.status==='won'?'Grille terminée. Annule un coup ou choisis une autre grille.':first===null?'Choisis le premier coin du rectangle.':`${name(first)} : choisis le coin opposé.`;
    result.dataset.state=state.status;
    cancel.disabled=first===null;undo.disabled=!state.placed.length;hint.disabled=state.status!=='playing';next.disabled=state.status!=='won'||index===R.LEVELS.length-1;
    cells.forEach((b,p)=>{
      const clue=level.clues.find(([c])=>c===p),region=state.placed.findIndex(r=>r.cells.includes(p)),rect=state.placed[region],r=Math.floor(p/n),c=p%n;
      b.dataset.region=region<0?'':String(region);b.dataset.first=p===first?'yes':'no';b.dataset.preview=preview&&preview.cells.includes(p)?'yes':'no';b.dataset.hint=shownHint&&shownHint.cells.includes(p)?'yes':'no';
      b.className='cell'+(rect?`${!rect.cells.includes(p-n)||r===0?' edge-top':''}${!rect.cells.includes(p+n)||r===n-1?' edge-bottom':''}${!rect.cells.includes(p-1)||c===0?' edge-left':''}${!rect.cells.includes(p+1)||c===n-1?' edge-right':''}`:'');
      b.tabIndex=p===cursor?0:-1;
      b.setAttribute('aria-pressed',String(p===first));
      b.setAttribute('aria-disabled',String(state.status==='won'));
      b.setAttribute('aria-label',`${name(p)}${clue?', indice '+clue[1]:''}${rect?', rectangle '+(region+1)+', aire '+rect.cells.length:', libre'}${p===first?', premier coin':''}${shownHint&&shownHint.cells.includes(p)?', zone de l’indice':''}`);
    });
  }
  function focusCell(p){cursor=p;render();cells[p].focus();}
  function choose(p){
    if(state.status!=='playing'||!R.validCell(level,p))return;
    cursor=p;shownHint=null;
    if(first===null){
      if(state.placed.some(q=>q.cells.includes(p))){message('Cette case est déjà couverte.');render();return;}
      first=p;message('Premier coin choisi.');render();return;
    }
    const move=R.place(level,state,first,p);
    if(!move.ok){
      message({indice:'Il faut exactement un chiffre.',aire:`Aire incorrecte : ${move.rect.cells.length} au lieu de ${move.expected}.`,chevauchement:'Ce rectangle recouvre une case déjà prise.'}[move.reason]||'Choix impossible.');render();return;
    }
    state=move.state;first=null;render();
    if(state.status==='won'){message('Grille résolue ! Tous les rectangles sont corrects.');(next.disabled?reset:next).focus();}
    else message(`Rectangle validé : ${move.rect.cells.length} cases.`);
  }
  function clearChoice(refocus=true){if(first===null)return;const p=first;first=null;shownHint=null;message('Choix annulé.');if(refocus)focusCell(p);else render();}
  function start(i,focus){
    if(!Number.isInteger(i)||i<0||i>=R.LEVELS.length)return;
    index=i;level=R.LEVELS[i];state=R.initial();first=null;shownHint=null;cursor=0;select.value=String(i);board.dataset.size=String(level.size);board.setAttribute('aria-label',`Grille de ${level.size} lignes et ${level.size} colonnes`);board.replaceChildren();cells=[];
    for(let p=0;p<level.size**2;p++){
      const b=document.createElement('button');b.type='button';b.className='cell';b.dataset.cell=String(p);const clue=level.clues.find(([c])=>c===p);b.textContent=clue?String(clue[1]):'';
      b.addEventListener('click',()=>choose(p));b.addEventListener('focus',()=>{cursor=p;render();});b.addEventListener('keydown',e=>{
        const n=level.size,r=Math.floor(p/n),c=p%n;let to=p;
        if(e.key==='ArrowRight')to=r*n+Math.min(n-1,c+1);else if(e.key==='ArrowLeft')to=r*n+Math.max(0,c-1);else if(e.key==='ArrowDown')to=Math.min(n-1,r+1)*n+c;else if(e.key==='ArrowUp')to=Math.max(0,r-1)*n+c;else if(e.key==='Escape'){e.preventDefault();clearChoice();return;}else return;
        e.preventDefault();focusCell(to);
      });cells.push(b);board.append(b);
    }
    message('Touche deux coins opposés.');render();if(focus)focusCell(0);
  }
  R.LEVELS.forEach((l,i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=`${i+1}. ${l.name}`;select.append(option);});
  select.addEventListener('change',()=>start(Number(select.value),false));cancel.addEventListener('click',()=>clearChoice());
  undo.addEventListener('click',()=>{if(!state.placed.length)return;const last=state.placed[state.placed.length-1];state=R.undo(state);first=null;shownHint=null;message('Dernier rectangle retiré.');focusCell(last.a);});
  hint.addEventListener('click',()=>{
    if(state.status!=='playing')return;first=null;const remaining=R.solution(level,state.placed);shownHint=remaining&&remaining[0]||null;
    if(shownHint)message(`Indice : ${name(shownHint.a)} puis ${name(shownHint.b)}.`);else message('Aucune solution avec ces rectangles. Annule un coup puis réessaie.');render();
  });
  reset.addEventListener('click',()=>start(index,true));next.addEventListener('click',()=>{if(state.status==='won'&&index<R.LEVELS.length-1)start(index+1,true);});start(0,false);
})();
