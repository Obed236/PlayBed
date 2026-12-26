(() => {
  'use strict';
  const DIGITS=[1,2,3,4,5,6,7,8,9];
  function shuffle(array,rand=Math.random){
    for(let i=array.length-1;i>0;i--){const j=Math.floor(rand()*(i+1));[array[i],array[j]]=[array[j],array[i]];}
    return array;
  }
  function related(a,b){
    const ar=Math.floor(a/9),br=Math.floor(b/9),ac=a%9,bc=b%9;
    return ar===br||ac===bc||(Math.floor(ar/3)===Math.floor(br/3)&&Math.floor(ac/3)===Math.floor(bc/3));
  }
  function sudokuBlock(index){
    if(!Number.isInteger(index)||index<0||index>=81)return null;
    const x=Math.floor(index%9/3)*3,y=Math.floor(index/9/3)*3;
    return {x,y,id:y/3*3+x/3,indices:Array.from({length:9},(_,i)=>(y+Math.floor(i/3))*9+x+i%3)};
  }
  const peers=Array.from({length:81},(_,i)=>Array.from({length:81},(_,j)=>j).filter(j=>i!==j&&related(i,j)));
  function options(board,i){const forbidden=new Set(peers[i].map(j=>board[j]));return DIGITS.filter(n=>!forbidden.has(n));}
  function conflicts(board,i){return Boolean(board[i]&&peers[i].some(j=>board[j]===board[i]));}
  // Minimum remaining values makes uniqueness checks practical even on mobile.
  function solve(board,limit=2,random=null){
    board=board.slice();
    if(board.some((n,i)=>n&&(!DIGITS.includes(n)||conflicts(board,i))))return {count:0,solution:null};
    let count=0,solution=null;
    function search(){
      if(count>=limit)return;
      let pos=-1,choices=null;
      for(let i=0;i<81;i++)if(!board[i]){
        const available=options(board,i);
        if(!available.length)return;
        if(!choices||available.length<choices.length){pos=i;choices=available;if(available.length===1)break;}
      }
      if(pos===-1){count++;if(!solution)solution=board.slice();return;}
      if(random)shuffle(choices,random);
      for(const n of choices){board[pos]=n;search();board[pos]=0;if(count>=limit)return;}
    }
    search();return {count,solution};
  }
  const levelClues={easy:42,normal:35,hard:28};
  function sudoku(level='easy',rand=Math.random){
    const solution=solve(Array(81).fill(0),1,rand).solution;
    const puzzle=solution.slice(),target=levelClues[level]||levelClues.easy;
    let clues=81;
    for(const i of shuffle(Array.from({length:81},(_,i)=>i),rand)){
      if(clues<=target)break;
      const n=puzzle[i];puzzle[i]=0;
      if(solve(puzzle,2).count===1)clues--;else puzzle[i]=n;
    }
    return {puzzle,solution,clues};
  }
  // 0..51, one unique rank/suit combination per id; all hidden state stays local.
  const SUITS=['♠','♥','♣','♦'],SUIT_NAMES=['pique','cœur','trèfle','carreau'],RANKS=['A','2','3','4','5','6','7','8','9','10','V','D','R'];
  const rank=id=>id%13+1, suit=id=>Math.floor(id/13), red=id=>suit(id)%2===1;
  const cardName=id=>RANKS[rank(id)-1]+' de '+SUIT_NAMES[suit(id)];
  const clone=state=>JSON.parse(JSON.stringify(state));
  function deal(rand=Math.random){
    const deck=shuffle(Array.from({length:52},(_,i)=>i),rand),tableau=Array.from({length:7},()=>[]);
    for(let c=0;c<7;c++)for(let r=0;r<=c;r++)tableau[c].push({id:deck.pop(),up:r===c});
    return {tableau,stock:deck,waste:[],foundations:Array.from({length:4},()=>[]),moves:0};
  }
  function sequence(state,from){
    if(!from)return null;
    if(from.kind==='waste')return state.waste.length?[state.waste.at(-1)]:null;
    if(from.kind==='foundation'){
      const pile=state.foundations[from.col];return pile?.length?[pile.at(-1)]:null;
    }
    if(from.kind==='tableau'){
      const pile=state.tableau[from.col];
      if(!pile||!Number.isInteger(from.index)||from.index<0||from.index>=pile.length)return null;
      const cards=pile.slice(from.index);
      if(!cards.every(c=>c.up))return null;
      if(cards.some((c,i)=>i>0&&(rank(cards[i-1].id)!==rank(c.id)+1||red(cards[i-1].id)===red(c.id))))return null;
      return cards.map(c=>c.id);
    }
    return null;
  }
  function canPlace(state,from,to){
    const cards=sequence(state,from);if(!cards||!to)return false;
    const first=cards[0];
    if(from.kind===to.kind&&from.col===to.col)return false;
    if(to.kind==='tableau'){
      const pile=state.tableau[to.col];if(!pile)return false;
      if(!pile.length)return rank(first)===13;
      const top=pile.at(-1);
      return top.up&&rank(top.id)===rank(first)+1&&red(top.id)!==red(first);
    }
    if(to.kind==='foundation'){
      const pile=state.foundations[to.col];if(!pile||cards.length!==1)return false;
      return suit(first)===to.col&&rank(first)===pile.length+1;
    }
    return false;
  }
  function transfer(state,from,to){
    if(!canPlace(state,from,to))return null;
    const next=clone(state),cards=sequence(next,from);
    if(from.kind==='waste')next.waste.pop();
    else if(from.kind==='foundation')next.foundations[from.col].pop();
    else{
      const pile=next.tableau[from.col];pile.splice(from.index);
      if(pile.length)pile.at(-1).up=true;
    }
    if(to.kind==='foundation')next.foundations[to.col].push(cards[0]);
    else next.tableau[to.col].push(...cards.map(id=>({id,up:true})));
    next.moves++;
    return next;
  }
  function draw(state){
    if(!state.stock.length&&!state.waste.length)return null;
    const next=clone(state);
    if(next.stock.length)next.waste.push(next.stock.pop());
    else {next.stock=next.waste.slice().reverse();next.waste=[];}
    next.moves++;return next;
  }
  function win(state){return state.foundations.every(p=>p.length===13);}
  function autoFoundation(state){
    const candidates=[{kind:'waste'},...state.tableau.map((p,col)=>({kind:'tableau',col,index:p.length-1}))];
    for(const from of candidates){
      const ids=sequence(state,from);
      if(ids?.length===1){const to={kind:'foundation',col:suit(ids[0])};if(canPlace(state,from,to))return {from,to};}
    }
    return null;
  }
  if(typeof module!=='undefined'&&module.exports){
    module.exports={shuffle,related,options,conflicts,solve,sudoku,sudokuBlock,rank,suit,red,deal,sequence,canPlace,transfer,draw,win,autoFoundation};
    return;
  }
  const shell=document.querySelector('[data-classic]');if(!shell)return;
  const $=id=>document.getElementById(id);
  const board=$('classic-board'),status=$('classic-status'),overlay=$('classic-overlay'),undo=$('classic-undo');
  const get=(key,fallback=0)=>{try {const v=localStorage.getItem('playbed-classic-'+key);return v===null?fallback:Number(v)||fallback;}catch{return fallback;}};
  const save=(key,value)=>{try{localStorage.setItem('playbed-classic-'+key,String(value));}catch{/* optional storage */}};
  const fmt=t=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0');
  let started=0,ended=0,timer;
  const elapsed=()=>started?Math.floor(((ended||Date.now())-started)/1000):0;
  const tick=()=>{$('classic-time').textContent=fmt(elapsed());};
  const resetClock=()=>{clearInterval(timer);started=0;ended=0;tick();};
  const begin=()=>{if(!started){started=Date.now();timer=setInterval(tick,250);}};
  const stop=()=>{ended=Date.now();clearInterval(timer);tick();};
  const show=(title,detail)=>{
    window.PlayBedMotion?.result($('classic-result'));
    window.PlayBedMotion?.result($('classic-result'),'win');
    $('classic-result').textContent=title;$('classic-detail').textContent=detail;
    overlay.hidden=false;status.textContent=title;$('classic-restart').focus();
  };
  $('classic-inspect').addEventListener('click',()=>{overlay.hidden=true;$('classic-new').focus();});
  if(shell.dataset.classic==='sudoku'){
    let givens,answer,values,notes,selected,mode,history,complete,assisted,best;
    let blockOpen=false,blockId=-1,blockCells=new Map();
    const cells=[],blockToggle=$('classic-block-toggle'),blockPanel=$('classic-block-panel'),blockGrid=$('classic-block-grid'),
      blockNotes=$('classic-block-notes'),blockUndo=$('classic-block-undo');
    const blockNav=[...blockPanel.querySelectorAll('[data-sudoku-block]')];
    function makeCell(i){
      const b=document.createElement('button');b.type='button';b.className='sudoku-cell';b.dataset.cell=String(i);
      b.addEventListener('focus',()=>{if(selected!==i){selected=i;render();}});
      b.addEventListener('click',()=>selectCell(i,true,true));
      b.addEventListener('keydown',e=>{
        const offset={ArrowLeft:-1,ArrowRight:1,ArrowUp:-9,ArrowDown:9};
        if(!(e.key in offset))return;
        e.preventDefault();const n=i+offset[e.key];
        if(n>=0&&n<81&&!(e.key==='ArrowLeft'&&i%9===0)&&!(e.key==='ArrowRight'&&i%9===8))selectCell(n,true);
      });
      return b;
    }
    for(let i=0;i<81;i++){const b=makeCell(i);cells.push(b);board.append(b);}
    const key=()=>'sudoku-'+$('classic-level').value;
    function buildBlock(block){
      blockId=block.id;blockCells=new Map();blockGrid.replaceChildren();
      for(const i of block.indices){const b=makeCell(i);blockCells.set(i,b);blockGrid.append(b);}
      blockNav.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===blockId)));
      $('classic-block-range').textContent='Lignes '+(block.y+1)+' à '+(block.y+3)+' · Colonnes '+(block.x+1)+' à '+(block.x+3);
    }
    function selectCell(i,focus=false,preventScroll=false){
      selected=i;render();
      if(focus)(blockOpen?blockCells.get(i):cells[i]).focus({preventScroll});
    }
    function openBlock(){
      if(complete)return;
      blockOpen=true;blockPanel.hidden=false;blockToggle.setAttribute('aria-expanded','true');board.setAttribute('inert','');
      selectCell(selected,true);
    }
    function closeBlock(restore=true){
      if(!blockOpen)return;
      blockOpen=false;blockPanel.hidden=true;blockToggle.setAttribute('aria-expanded','false');board.removeAttribute('inert');
      blockGrid.replaceChildren();blockId=-1;blockCells.clear();render();
      if(restore)(blockToggle.getClientRects().length?blockToggle:cells[selected]).focus();
    }
    function renderCell(b,i,activeGrid){
      const value=values[i];
      b.classList.toggle('is-given',Boolean(givens[i]));
      b.classList.toggle('is-peer',related(i,selected));
      b.classList.toggle('is-match',Boolean(values[selected]&&value===values[selected]));
      b.classList.toggle('is-selected',i===selected);
      b.classList.toggle('is-conflict',conflicts(values,i));
      b.tabIndex=activeGrid&&i===selected?0:-1;
      b.setAttribute('aria-pressed',String(i===selected));
      b.setAttribute('aria-label','Ligne '+(Math.floor(i/9)+1)+', colonne '+(i%9+1)+', '+(value?String(value)+(givens[i]?' donné':''):notes[i].length?'notes : '+notes[i].join(', '):'vide'));
      if(value)b.textContent=value;
      else if(notes[i].length){
        const n=document.createElement('span');n.className='sudoku-notegrid';n.setAttribute('aria-hidden','true');
        DIGITS.forEach(d=>{const s=document.createElement('span');s.textContent=notes[i].includes(d)?d:'';n.append(s);});b.replaceChildren(n);
      }else b.textContent='';
    }
    function render(){
      if(blockOpen){
        const block=sudokuBlock(selected);
        if(block.id!==blockId)buildBlock(block);
      }
      cells.forEach((b,i)=>renderCell(b,i,!blockOpen));
      blockCells.forEach((b,i)=>renderCell(b,i,true));
      $('classic-cell-coordinate').textContent='Ligne '+(Math.floor(selected/9)+1)+', colonne '+(selected%9+1);
      $('classic-cell-notes').textContent=values[selected]?(givens[selected]?'Donné : ':'Chiffre : ')+values[selected]:notes[selected].length?'Notes : '+notes[selected].join(', '):'Case vide';
      $('classic-count').textContent=values.filter(v=>!v).length;
      $('classic-best').textContent=best?fmt(best):'--';
      undo.disabled=blockUndo.disabled=complete||!history.length;
      $('classic-notes').setAttribute('aria-pressed',String(mode));blockNotes.setAttribute('aria-pressed',String(mode));
      $('classic-hint').disabled=complete;
      $('classic-erase').disabled=complete;blockToggle.disabled=complete;
    }
    function reset(){
      const wasInGrid=board.contains(document.activeElement)||blockGrid.contains(document.activeElement);
      closeBlock(false);
      const generated=sudoku($('classic-level').value);
      givens=generated.puzzle;answer=generated.solution;values=givens.slice();
      notes=Array.from({length:81},()=>[]);history=[];selected=values.indexOf(0);
      mode=false;complete=false;assisted=false;best=get(key());resetClock();
      overlay.hidden=true;
      status.textContent='Nouvelle grille.';render();if(wasInGrid)cells[selected].focus({preventScroll:true});
    }
    function mark(){history.push({values:values.slice(),notes:notes.map(n=>n.slice()),selected});}
    function finish(){
      if(values.some((n,i)=>n!==answer[i]))return;
      complete=true;stop();const t=Math.max(1,elapsed());
      if(!assisted&&(!best||t<best)){best=t;save(key(),t);}
      closeBlock(false);render();show('Grille résolue !','Temps : '+fmt(t)+(assisted?' · avec indice':''));
    }
    function input(n,isHint=false){
      if(complete||givens[selected])return;
      if(n===0&&!values[selected]&&!notes[selected].length)return;
      if(n!==0&&!isHint&&mode&&values[selected])return;
      if(n!==0&&(isHint||!mode)&&values[selected]===n)return;
      begin();mark();
      if(n===0){values[selected]=0;notes[selected]=[];}
      else if(mode&&!isHint){
        const list=notes[selected];if(list.includes(n))notes[selected]=list.filter(x=>x!==n);
        else notes[selected]=[...list,n].sort((a,b)=>a-b);
      }else{
        values[selected]=n;notes[selected]=[];
        peers[selected].forEach(i=>{notes[i]=notes[i].filter(x=>x!==n);});
      }
      status.textContent=conflicts(values,selected)?'Ce chiffre est déjà présent dans cette zone.':'';
      render();if(blockCells.has(selected))window.PlayBedMotion?.pop(blockCells.get(selected));finish();
    }
    function toggleNotes(){mode=!mode;render();status.textContent=mode?'Mode notes.':'Mode chiffres.';}
    $('classic-notes').addEventListener('click',toggleNotes);blockNotes.addEventListener('click',toggleNotes);
    blockToggle.addEventListener('click',()=>blockOpen?closeBlock():openBlock());
    $('classic-block-close').addEventListener('click',()=>closeBlock());
    blockNav.forEach((b,i)=>b.addEventListener('click',()=>selectCell(Math.floor(i/3)*27+(i%3)*3,true)));
    $('classic-keypad').querySelectorAll('[data-number]').forEach(b=>b.addEventListener('click',()=>input(Number(b.dataset.number))));
    $('classic-erase').addEventListener('click',()=>input(0));
    $('classic-hint').addEventListener('click',()=>{
      if(complete)return;
      if(givens[selected]||values[selected]===answer[selected]){const next=values.findIndex((v,i)=>!givens[i]&&v!==answer[i]);if(next<0)return;selected=next;}
      assisted=true;input(answer[selected],true);status.textContent='Indice utilisé : le record ne sera pas modifié.';
    });
    function revert(){
      if(complete||!history.length)return;
      ({values,notes,selected}=history.pop());render();status.textContent='Coup annulé.';
      if(blockCells.has(selected))window.PlayBedMotion?.pop(blockCells.get(selected));
    }
    undo.addEventListener('click',revert);blockUndo.addEventListener('click',revert);
    $('classic-new').addEventListener('click',reset);$('classic-restart').addEventListener('click',reset);$('classic-level').addEventListener('change',reset);
    document.addEventListener('keydown',e=>{
      if(e.target.closest('input,textarea,select')||e.ctrlKey||e.altKey||e.metaKey||!overlay.hidden)return;
      if(e.key==='Escape'&&blockOpen){e.preventDefault();closeBlock();return;}
      if(/^[1-9]$/.test(e.key)){e.preventDefault();input(Number(e.key));}
      if(e.key==='Backspace'||e.key==='Delete'||e.key==='0'){e.preventDefault();input(0);}
    });
    reset();
  } else {
    let state,selected,history,complete,best,dragOrigin=null,dragged=false;
    const top=$('sol-top'),columns=$('sol-columns');
    const same=(a,b)=>a&&b&&a.kind===b.kind&&a.col===b.col&&a.index===b.index;
    function reset(){
      state=deal();selected=null;history=[];complete=false;best=get('solitaire');resetClock();
      overlay.hidden=true;status.textContent='Nouvelle donne.';render();
    }
    function render(){
      const active=document.activeElement?.dataset.focus;
      top.replaceChildren();columns.replaceChildren();
      function attach(b,source,dest,focusKey){
        b.dataset.focus=focusKey;
        if(source){
          b.draggable=true;
          b.addEventListener('dragstart',e=>{
            if(complete){e.preventDefault();return;}
            dragOrigin=source;dragged=true;e.dataTransfer.setData('text/plain','playbed-card');e.dataTransfer.effectAllowed='move';
          });
          b.addEventListener('dragend',()=>{dragOrigin=null;setTimeout(()=>{dragged=false;},0);});
          if(same(source,selected)||(source.kind==='tableau'&&selected?.kind==='tableau'&&source.col===selected.col&&source.index>=selected.index))b.classList.add('is-selected');
        }
        b.addEventListener('click',()=>{if(!dragged)choose(source,dest);});
        if(dest){
          b.addEventListener('dragover',e=>{if(dragOrigin&&canPlace(state,dragOrigin,dest)){e.preventDefault();e.dataTransfer.dropEffect='move';}});
          b.addEventListener('drop',e=>{e.preventDefault();if(dragOrigin)attempt(dragOrigin,dest);dragOrigin=null;});
        }
      }
      function makeCard(id,up=true){
        const b=document.createElement('button');b.type='button';b.className='sol-card';
        if(!up){b.classList.add('is-facedown');b.setAttribute('aria-label','Carte cachée');b.disabled=true;return b;}
        b.dataset.motionKey=String(id);if(red(id))b.classList.add('is-red');
        const corner=document.createElement('span');corner.className='sol-corner';corner.textContent=RANKS[rank(id)-1];
        const small=document.createElement('span');small.className='sol-suit';small.textContent=SUITS[suit(id)];corner.append(small);
        const large=document.createElement('span');large.className='sol-big-suit';large.textContent=SUITS[suit(id)];
        b.append(corner,large);b.setAttribute('aria-label',cardName(id));return b;
      }
      function slot(label,text){
        const b=document.createElement('button');b.type='button';b.className='sol-slot';b.textContent=text;b.setAttribute('aria-label',label);return b;
      }
      const stock=slot(state.stock.length?'Piocher une carte, '+state.stock.length+' restantes':'Retourner la défausse',state.stock.length?String(state.stock.length):'↻');
      stock.classList.add('is-stock');if(state.stock.length)stock.classList.add('is-facedown');
      stock.dataset.focus='stock';stock.addEventListener('click',()=>{if(complete)return;const next=draw(state);if(next)record(next,'Pioche.');else status.textContent='La pioche est vide.';});top.append(stock);
      if(state.waste.length){const b=makeCard(state.waste.at(-1));attach(b,{kind:'waste'},null,'waste');top.append(b);}
      else{const b=slot('Défausse vide','');b.disabled=true;top.append(b);}
      const spacer=document.createElement('div');spacer.className='sol-spacer';top.append(spacer);
      state.foundations.forEach((pile,col)=>{
        const b=pile.length?makeCard(pile.at(-1)):slot('Fondation '+SUIT_NAMES[col],SUITS[col]);
        if(!pile.length){const sym=document.createElement('span');sym.className='sol-suit';sym.textContent=SUITS[col];b.replaceChildren(sym);}
        attach(b,pile.length?{kind:'foundation',col}:null,{kind:'foundation',col},'f'+col);top.append(b);
      });
      state.tableau.forEach((pile,col)=>{
        const column=document.createElement('div');column.className='sol-column';
        if(!pile.length){
          const b=slot('Colonne '+(col+1)+', vide','R');attach(b,null,{kind:'tableau',col},'c'+col);column.append(b);
        }else pile.forEach(({id,up},index)=>{
          const b=makeCard(id,up);
          if(up)attach(b,{kind:'tableau',col,index},{kind:'tableau',col},'t'+col+'-'+id);
          column.append(b);
        });
        column.addEventListener('dragover',e=>{if(dragOrigin&&canPlace(state,dragOrigin,{kind:'tableau',col}))e.preventDefault();});
        column.addEventListener('drop',e=>{if(e.defaultPrevented)return;e.preventDefault();if(dragOrigin)attempt(dragOrigin,{kind:'tableau',col});dragOrigin=null;});
        columns.append(column);
      });
      $('classic-count').textContent=state.moves;
      $('classic-best').textContent=best?fmt(best):'--';
      $('classic-progress').textContent=state.foundations.reduce((n,p)=>n+p.length,0)+' / 52';
      undo.disabled=complete||!history.length;$('classic-auto').disabled=complete;
      if(active){const next=Array.from(board.querySelectorAll('[data-focus]')).find(b=>b.dataset.focus===active);if(next)next.focus({preventScroll:true});}
    }
    function record(next,message){
      begin();history.push(state);state=next;selected=null;status.textContent=message;
      if(win(state)){
        complete=true;stop();const time=Math.max(1,elapsed());if(!best||time<best){best=time;save('solitaire',time);}
        render();show('Solitaire terminé !','Temps : '+fmt(time)+' · '+state.moves+' coups');
      }else render();
    }
    function attempt(from,to){
      if(complete)return false;
      const next=transfer(state,from,to);
      if(!next){status.textContent='Ce déplacement n’est pas possible.';return false;}
      record(next,to.kind==='foundation'?'Carte rangée.':'Carte déplacée.');return true;
    }
    function choose(source,dest){
      if(complete)return;
      if(selected&&dest&&attempt(selected,dest))return;
      if(same(selected,source)){selected=null;status.textContent='Sélection annulée.';}
      else if(source&&sequence(state,source)){
        selected=source;status.textContent=cardName(sequence(state,source)[0])+' sélectionné. Choisis sa destination.';
      }else if(!selected){status.textContent='Sélectionne d’abord une carte.';}
      render();
    }
    undo.addEventListener('click',()=>{if(complete||!history.length)return;state=history.pop();selected=null;status.textContent='Coup annulé.';render();});
    $('classic-auto').addEventListener('click',()=>{
      const next=autoFoundation(state);if(next)attempt(next.from,next.to);else status.textContent='Aucune carte disponible pour les fondations.';
    });
    $('classic-new').addEventListener('click',reset);$('classic-restart').addEventListener('click',reset);
    reset();
  }
})();
