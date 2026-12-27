(function(){
  'use strict';
  const R=globalThis.PearlRules,$=id=>document.getElementById(id),board=$('board'),select=$('level'),progress=$('progress'),selection=$('selection'),result=$('result'),status=$('status'),cancel=$('cancel'),undo=$('undo'),hint=$('hint'),reset=$('reset'),next=$('next');
  let index=0,level=R.LEVELS[0],state=R.initial(),first=null,cursor=0,shownHint=null,cells=[];
  const name=p=>`Ligne ${Math.floor(p/level.size)+1}, colonne ${p%level.size+1}`;
  const message=text=>{status.textContent=text;};
  function render(){
    const n=level.size,g=R.graph(level,state.edges);
    progress.textContent=String(state.edges.length);selection.textContent=state.status==='won'?'Boucle terminée. Tu peux annuler ou rejouer.':first===null?'Choisis une case pour commencer un trait.':`${name(first)} : choisis une case voisine.`;
    result.dataset.state=state.status;cancel.disabled=first===null;undo.disabled=!state.history.length;hint.disabled=state.status!=='playing';next.disabled=state.status!=='won'||index===R.LEVELS.length-1;
    cells.forEach((b,p)=>{
      const pearl=level.pearls.find(([c])=>c===p),neighbors=g[p],dirs=[];
      for(const [d,q,label] of [['n',p-n,'haut'],['e',p+1,'droite'],['s',p+n,'bas'],['w',p-1,'gauche']]){const drawn=neighbors.includes(q)&&R.adjacent(level,p,q);b.dataset[d]=drawn?'yes':'no';if(drawn)dirs.push(label);}
      b.dataset.first=p===first?'yes':'no';b.dataset.hint=shownHint&&shownHint.cells.includes(p)?'yes':'no';b.tabIndex=p===cursor?0:-1;
      b.setAttribute('aria-pressed',String(p===first));b.setAttribute('aria-disabled',String(state.status==='won'));
      b.setAttribute('aria-label',`${name(p)}${pearl?', perle '+(pearl[1]==='W'?'blanche':'noire'):', case vide'}${dirs.length?', traits '+dirs.join(' et '):', aucun trait'}${p===first?', première case':''}${shownHint&&shownHint.cells.includes(p)?', indice':''}`);
    });
  }
  function focusCell(p){cursor=p;render();cells[p].focus();}
  function choose(p){
    if(state.status!=='playing'||!R.validCell(level,p))return;
    cursor=p;shownHint=null;
    if(first===null){first=p;message('Première case choisie.');render();return;}
    if(p===first){clearChoice(false);return;}
    const move=R.toggle(level,state,first,p);
    if(!move.ok){message(move.reason==='degree'?'Deux traits touchent déjà cette case. Retire un trait.':'Choisis une case voisine, sans diagonale.');render();return;}
    state=move.state;first=null;render();
    const check=move.check;
    if(state.status==='won'){message('Boucle réussie ! Toutes les perles sont respectées.');(next.disabled?reset:next).focus();return;}
    if(check.reason==='multiple')message('Plusieurs boucles fermées. Il en faut une seule.');
    else if(check.reason==='missing')message(`Perle oubliée : ${name(check.pearl)}.`);
    else if(check.reason==='white')message(`Perle blanche à corriger : ${name(check.pearl)}.`);
    else if(check.reason==='black')message(`Perle noire à corriger : ${name(check.pearl)}.`);
    else message(move.reason==='removed'?'Trait retiré.':'Trait ajouté.');
  }
  function clearChoice(refocus=true){if(first===null)return;const p=first;first=null;shownHint=null;message('Choix annulé.');if(refocus)focusCell(p);else render();}
  function start(i,focus){
    if(!Number.isInteger(i)||i<0||i>=R.LEVELS.length)return;
    index=i;level=R.LEVELS[i];state=R.initial();first=null;shownHint=null;cursor=0;select.value=String(i);board.dataset.size=String(level.size);board.setAttribute('aria-label',`Grille de ${level.size} lignes et ${level.size} colonnes`);board.replaceChildren();cells=[];
    for(let p=0;p<level.size**2;p++){
      const b=document.createElement('button');b.type='button';b.className='cell';b.dataset.cell=String(p);
      for(const d of ['n','e','s','w']){const arm=document.createElement('span');arm.className='arm '+d;arm.setAttribute('aria-hidden','true');b.append(arm);}
      const pearl=level.pearls.find(([c])=>c===p),symbol=document.createElement('span');symbol.className=pearl?'pearl '+(pearl[1]==='W'?'white':'black'):'dot';symbol.setAttribute('aria-hidden','true');b.append(symbol);
      b.addEventListener('click',()=>choose(p));b.addEventListener('focus',()=>{cursor=p;render();});b.addEventListener('keydown',e=>{
        const n=level.size,r=Math.floor(p/n),c=p%n;let to=p;
        if(e.key==='ArrowRight')to=r*n+Math.min(n-1,c+1);else if(e.key==='ArrowLeft')to=r*n+Math.max(0,c-1);else if(e.key==='ArrowDown')to=Math.min(n-1,r+1)*n+c;else if(e.key==='ArrowUp')to=Math.max(0,r-1)*n+c;else if(e.key==='Escape'){e.preventDefault();clearChoice();return;}else return;
        e.preventDefault();focusCell(to);
      });cells.push(b);board.append(b);
    }
    message('Trace une boucle fermée.');render();if(focus)focusCell(0);
  }
  R.LEVELS.forEach((l,i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=`${i+1}. ${l.name}`;select.append(option);});
  select.addEventListener('change',()=>start(Number(select.value),false));cancel.addEventListener('click',()=>clearChoice());
  undo.addEventListener('click',()=>{if(!state.history.length)return;state=R.undo(state);first=null;shownHint=null;message('Dernier coup annulé.');focusCell(cursor);});
  hint.addEventListener('click',()=>{if(state.status!=='playing')return;first=null;shownHint=R.hint(level,state);if(shownHint)message(`Indice : ${shownHint.kind==='remove'?'retire':'ajoute'} le trait entre ${name(shownHint.cells[0])} et ${name(shownHint.cells[1])}.`);render();});
  reset.addEventListener('click',()=>start(index,true));next.addEventListener('click',()=>{if(state.status==='won'&&index<R.LEVELS.length-1)start(index+1,true);});start(0,false);
})();
