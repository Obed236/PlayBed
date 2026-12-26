(() => {
  'use strict';
  const MAPS=[
    ["######","#    #","# @$ #","#  . #","######"],
    ["#######","#     #","# . . #","# $ $ #","#  @  #","#######"],
    ["########","#      #","# .  . #","# $$   #","#  # @ #","#      #","########"],
    ["#########","# . .   #","#   $#  #","#  $$   #","# #  .  #","#  @    #","#########"],
    ["#########","#   .   #","#   .#  #","# $$ $  #","# #  .  #","#  @    #","#########"],
  ];
  const DIAGRAMS=[
    ["00100","01110","11111","00100","00100"],
    ["00100","01110","11111","11011","11011"],
    ["001100","011110","111111","011110","001100","001100"],
    ["00011000","00111100","01111110","11111111","00011000","00011000","00111100","01111110"],
    ["01100110","11111111","11111111","11111111","01111110","00111100","00011000","00000000"],
    ["00011000","00111100","10111101","11111111","01111110","00111100","00100100","01100110"],
    ["0000100000","0001110000","0011111000","0111111100","1111111110","0000100000","0000100000","0000100000","0001110000","0011111000"],
    ["1111111111","1000000001","1011111101","1010000101","1010110101","1010110101","1010000101","1011111101","1000000001","1111111111"],
  ];
  function sokoLevel(index){
    const map=MAPS[index],w=map[0].length,h=map.length,walls=new Set(),goals=new Set(),boxes=[];
    let player=-1;
    map.forEach((row,y)=>[...row].forEach((ch,x)=>{
      const i=y*w+x;
      if(ch==='#')walls.add(i);if(ch==='.')goals.add(i);if(ch==='$')boxes.push(i);if(ch==='@')player=i;
    }));
    return {w,h,walls,goals,player,boxes,moves:0};
  }
  function neighbor(id,w,h,direction){
    const x=id%w,y=Math.floor(id/w),d={left:[-1,0],right:[1,0],up:[0,-1],down:[0,1]}[direction];if(!d)return -1;
    const nx=x+d[0],ny=y+d[1];return nx>=0&&nx<w&&ny>=0&&ny<h?ny*w+nx:-1;
  }
  function sokoMove(state,direction){
    const n=neighbor(state.player,state.w,state.h,direction);
    if(n<0||state.walls.has(n))return null;
    const boxes=state.boxes.slice(),index=boxes.indexOf(n);
    if(index>=0){
      const target=neighbor(n,state.w,state.h,direction);
      if(target<0||state.walls.has(target)||boxes.includes(target))return null;
      boxes[index]=target;
    }
    return {...state,boxes,player:n,moves:state.moves+1};
  }
  function sokoWin(state){return state.boxes.every(i=>state.goals.has(i));}
  function runs(line){
    const out=[];let count=0;
    for(const n of line){if(Number(n)===1)count++;else if(count){out.push(count);count=0;}}
    if(count)out.push(count);return out.length?out:[0];
  }
  function nonogram(index){
    const rows=DIAGRAMS[index],h=rows.length,w=rows[0].length;
    return {w,h,answer:rows.join('').split('').map(Number),rowClues:rows.map(runs),colClues:Array.from({length:w},(_,x)=>runs(rows.map(r=>r[x])))};
  }
  function nonoSector(game,index){
    if(game.w!==10||game.h!==10||!Number.isInteger(index)||index<0||index>=100)return null;
    const x=Math.floor(index%10/5)*5,y=Math.floor(index/10/5)*5;
    return {x,y,id:y/5*2+x/5,indices:Array.from({length:25},(_,i)=>(y+Math.floor(i/5))*10+x+i%5)};
  }
  function sameClues(a,b){return a.length===b.length&&a.every((n,i)=>n===b[i]);}
  function nonoWin(game,marks){return marks.every((n,i)=>(n===1?1:0)===game.answer[i]);}
  function layout(){
    const out=[];const add=(x,y,z)=>out.push({id:out.length,x,y,z,type:0});
    for(let y=0;y<5;y++)for(let x=0;x<8;x++)add(x,y,0);
    for(let y=1;y<4;y++)for(let x=1;x<7;x++)add(x,y,1);
    for(let x=2;x<6;x++)add(x,2,2);
    return out;
  }
  function freeTile(tile,tiles){
    if(!tile||!tiles.some(t=>t.id===tile.id))return false;
    const overlap=(a,b)=>Math.abs(a.x-b.x)<1&&Math.abs(a.y-b.y)<1;
    if(tiles.some(t=>t.z>tile.z&&overlap(t,tile)))return false;
    const left=tiles.some(t=>t.z===tile.z&&t.x===tile.x-1&&Math.abs(t.y-tile.y)<1),
          right=tiles.some(t=>t.z===tile.z&&t.x===tile.x+1&&Math.abs(t.y-tile.y)<1);
    return !left||!right;
  }
  function shuffle(array,rand){for(let i=array.length-1;i>0;i--){const j=Math.floor(rand()*(i+1));[array[i],array[j]]=[array[j],array[i]];}return array;}
  function buildMatching(tiles,random=Math.random){
    // Assign identical faces to pairs removed along a legal path. Retry only
    // when an uneven partial layout happens to expose a single free tile.
    for(let attempt=0;attempt<24;attempt++){
      let remaining=tiles.slice(),pairIndex=0;
      const types=new Map();
      while(remaining.length){
        const free=shuffle(remaining.filter(t=>freeTile(t,remaining)),random);
        if(free.length<2)break;
        const [a,b]=free;types.set(a.id,pairIndex%16);types.set(b.id,pairIndex%16);pairIndex++;
        remaining=remaining.filter(t=>t.id!==a.id&&t.id!==b.id);
      }
      if(!remaining.length)return tiles.map(t=>({...t,type:types.get(t.id)}));
    }
    return null;
  }
  function mahPair(tiles,a,b){
    if(a===b)return null;
    const first=tiles.find(t=>t.id===a),second=tiles.find(t=>t.id===b);
    if(!first||!second||first.type!==second.type||!freeTile(first,tiles)||!freeTile(second,tiles))return null;
    return tiles.filter(t=>t.id!==a&&t.id!==b);
  }
  function findPair(tiles){
    const seen=new Map();
    for(const t of tiles.filter(t=>freeTile(t,tiles))){
      if(seen.has(t.type))return [seen.get(t.type),t.id];seen.set(t.type,t.id);
    }
    return null;
  }
  if(typeof module!=='undefined'&&module.exports){
    module.exports={MAPS,DIAGRAMS,sokoLevel,sokoMove,sokoWin,neighbor,runs,nonogram,nonoSector,sameClues,nonoWin,layout,freeTile,buildMatching,mahPair,findPair};return;
  }
  const main=document.querySelector('[data-brain]');if(!main)return;
  const $=id=>document.getElementById(id),board=$('brain-board'),overlay=$('brain-overlay'),status=$('brain-status'),undo=$('brain-undo');
  const get=(key,fallback=0)=>{try {const n=localStorage.getItem('playbed-brain-'+key);return n===null?fallback:Number(n)||fallback;}catch{return fallback;}};
  const save=(key,value)=>{try {localStorage.setItem('playbed-brain-'+key,String(value));}catch{/* optional storage */}};
  const fmt=t=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0');
  function stats(labelA,a,labelB,b){$('brain-label-a').textContent=labelA;$('brain-a').textContent=a;$('brain-label-b').textContent=labelB;$('brain-b').textContent=b;}
  function show(title,detail,button){
    window.PlayBedMotion?.result($('brain-result'));
    window.PlayBedMotion?.result($('brain-result'),'win');
    $('brain-result').textContent=title;$('brain-detail').textContent=detail;$('brain-next').textContent=button;
    overlay.hidden=false;status.textContent=title;$('brain-next').focus();
  }
  $('brain-inspect').addEventListener('click',()=>{overlay.hidden=true;$('brain-reset').focus();});
  if(main.dataset.brain==='sokoban'){
    let state,history,complete;
    const level=$('brain-level');MAPS.forEach((_,i)=>level.add(new Option('Entrepôt '+(i+1),String(i))));
    function reset(){
      state=sokoLevel(Number(level.value));history=[];complete=false;overlay.hidden=true;status.textContent='';render();
    }
    function render(){
      board.style.gridTemplateColumns='repeat('+state.w+',minmax(0,1fr))';
      board.replaceChildren();
      for(let i=0;i<state.w*state.h;i++){
        const cell=document.createElement('div');cell.className='soko-tile';
        [['wall',state.walls.has(i)],['goal',state.goals.has(i)],['box',state.boxes.includes(i)],['player',state.player===i]].forEach(([name,condition])=>{if(condition)cell.classList.add('is-'+name);});
        cell.setAttribute('aria-label',(state.player===i?'Personnage':state.boxes.includes(i)?'Caisse':state.walls.has(i)?'Mur':state.goals.has(i)?'Cible':'Sol')+' '+(Math.floor(i/state.w)+1)+', '+(i%state.w+1));
        if(state.player===i||state.boxes.includes(i)){const piece=document.createElement('span');piece.className='soko-piece '+(state.player===i?'soko-player':'soko-box');piece.dataset.motionKey=state.player===i?'player':'box';piece.setAttribute('aria-hidden','true');cell.append(piece);}
        board.append(cell);
      }
      const best=get('soko-'+level.value);
      stats('Déplacements',state.moves,'Record local',best||'--');undo.disabled=complete||!history.length;
    }
    function go(dir){
      if(complete)return;
      const next=sokoMove(state,dir);if(!next){status.textContent='Passage bloqué.';return;}
      history.push(state);state=next;status.textContent='';render();
      if(sokoWin(state)){
        complete=true;const best=get('soko-'+level.value);
        if(!best||state.moves<best)save('soko-'+level.value,state.moves);
        render();show('Entrepôt rangé !',state.moves+' déplacements',Number(level.value)<MAPS.length-1?'Niveau suivant':'Rejouer');
      }
    }
    let pointer=null;
    board.addEventListener('pointerdown',e=>{if(pointer)return;pointer={id:e.pointerId,x:e.clientX,y:e.clientY};board.setPointerCapture(e.pointerId);});
    board.addEventListener('pointercancel',()=>pointer=null);
    board.addEventListener('pointerup',e=>{
      if(!pointer||pointer.id!==e.pointerId)return;const dx=e.clientX-pointer.x,dy=e.clientY-pointer.y;pointer=null;
      if(Math.max(Math.abs(dx),Math.abs(dy))>=15)go(Math.abs(dx)>Math.abs(dy)?(dx>0?'right':'left'):(dy>0?'down':'up'));
    });
    main.querySelectorAll('[data-move]').forEach(b=>b.addEventListener('click',()=>go(b.dataset.move)));
    document.addEventListener('keydown',e=>{if(e.target.closest('input,select,textarea')||e.ctrlKey||e.altKey||e.metaKey||!e.key.startsWith('Arrow'))return;e.preventDefault();go(e.key.slice(5).toLowerCase());});
    undo.addEventListener('click',()=>{if(!complete&&history.length){state=history.pop();render();status.textContent='Coup annulé.';}});
    level.addEventListener('change',reset);$('brain-reset').addEventListener('click',reset);
    $('brain-next').addEventListener('click',()=>{if(Number(level.value)<MAPS.length-1)level.value=String(Number(level.value)+1);reset();});
    reset();
  } else if(main.dataset.brain==='nonogramme'){
    let game,marks,history,complete,cross,cellButtons,rowClues,colClues,focusIndex;
    let sectorOpen=false,sectorId=-1,sectorButtons=new Map(),sectorRows=new Map(),sectorCols=new Map();
    const level=$('brain-level'),sectorToggle=$('brain-sector-toggle'),sectorPanel=$('brain-sector-panel'),
      sectorBoard=$('brain-sector-board'),sectorUndo=$('brain-sector-undo'),sectorMark=$('brain-sector-mark');
    const sectorNav=[...sectorPanel.querySelectorAll('[data-nono-sector]')];
    DIAGRAMS.forEach((rows,i)=>level.add(new Option('N° '+(i+1)+' · '+rows.length+'×'+rows[0].length,String(i))));
    function clue(numbers,kind,index,prefix='nono-clue-'){
      const el=document.createElement('div');el.className='nono-clue-'+kind;
      const description=document.createElement('span');description.id=prefix+kind+'-'+index;description.className='sr-only';
      description.textContent='Indices '+(kind==='row'?'ligne ':'colonne ')+(index+1)+' : '+numbers.join(', ');el.append(description);
      numbers.forEach(n=>{const s=document.createElement('span');s.textContent=n;s.setAttribute('aria-hidden','true');el.append(s);});return el;
    }
    function makeCell(i,expanded=false){
      const x=i%game.w,y=Math.floor(i/game.w),b=document.createElement('button');
      b.type='button';b.className='nono-cell';b.dataset.cell=String(i);
      const prefix=expanded?'nono-sector-clue-':'nono-clue-';
      b.tabIndex=-1;b.setAttribute('aria-describedby',prefix+'row-'+y+' '+prefix+'col-'+x);
      if(!expanded&&(x+1)%5===0&&x+1<game.w)b.classList.add('is-group-right');
      if(!expanded&&(y+1)%5===0&&y+1<game.h)b.classList.add('is-group-bottom');
      b.addEventListener('focus',()=>moveFocus(i));
      b.addEventListener('click',()=>{if(complete)return;moveFocus(i,true,true);choose(i,cross?2:1);});
      b.addEventListener('contextmenu',e=>{e.preventDefault();if(complete)return;moveFocus(i,true,true);choose(i,2);});
      b.addEventListener('keydown',e=>{
        if(e.key==='x'||e.key==='X'){e.preventDefault();choose(i,2);return;}
        const direction={ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down'}[e.key];if(!direction)return;
        e.preventDefault();const n=neighbor(i,game.w,game.h,direction);if(n>=0)moveFocus(n,true);
      });
      return b;
    }
    function reset(){
      const wasInGrid=board.contains(document.activeElement)||sectorBoard.contains(document.activeElement);
      closeSector(false);
      game=nonogram(Number(level.value));marks=Array(game.w*game.h).fill(0);history=[];complete=false;cross=false;cellButtons=[];rowClues=[];colClues=[];focusIndex=0;
      sectorToggle.hidden=!nonoSector(game,0);
      board.replaceChildren();overlay.hidden=true;status.textContent='';
      const left=Math.max(...game.rowClues.map(r=>r.length)),top=Math.max(...game.colClues.map(r=>r.length));
      board.style.gridTemplateColumns=Math.max(36,left*13)+'px repeat('+game.w+',minmax(0,1fr))';
      board.style.gridTemplateRows='minmax('+Math.max(30,top*14)+'px,auto) repeat('+game.h+',auto)';
      const corner=document.createElement('div');corner.className='nono-corner';board.append(corner);
      game.colClues.forEach((c,x)=>{const el=clue(c,'col',x);colClues.push(el);board.append(el);});
      for(let y=0;y<game.h;y++){
        const el=clue(game.rowClues[y],'row',y);rowClues.push(el);board.append(el);
        for(let x=0;x<game.w;x++){
          const b=makeCell(y*game.w+x);cellButtons.push(b);board.append(b);
        }
      }
      moveFocus(0);render();if(wasInGrid)cellButtons[focusIndex].focus({preventScroll:true});
    }
    function buildSector(sector){
      sectorId=sector.id;sectorButtons=new Map();sectorRows=new Map();sectorCols=new Map();
      sectorBoard.replaceChildren();
      const corner=document.createElement('div');corner.className='nono-corner';sectorBoard.append(corner);
      for(let x=sector.x;x<sector.x+5;x++){
        const el=clue(game.colClues[x],'col',x,'nono-sector-clue-');sectorCols.set(x,el);sectorBoard.append(el);
      }
      for(let y=sector.y;y<sector.y+5;y++){
        const el=clue(game.rowClues[y],'row',y,'nono-sector-clue-');sectorRows.set(y,el);sectorBoard.append(el);
        for(let x=sector.x;x<sector.x+5;x++){
          const i=y*game.w+x,b=makeCell(i,true);sectorButtons.set(i,b);sectorBoard.append(b);
        }
      }
      sectorNav.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===sectorId)));
      $('brain-sector-range').textContent='Lignes '+(sector.y+1)+' à '+(sector.y+5)+' · Colonnes '+(sector.x+1)+' à '+(sector.x+5);
      render();
    }
    function openSector(){
      if(complete||!nonoSector(game,focusIndex))return;
      sectorOpen=true;sectorPanel.hidden=false;sectorToggle.setAttribute('aria-expanded','true');
      board.setAttribute('inert','');
      moveFocus(focusIndex,true);
    }
    function closeSector(restore=true){
      if(!sectorOpen)return;
      sectorOpen=false;sectorPanel.hidden=true;sectorToggle.setAttribute('aria-expanded','false');
      board.removeAttribute('inert');sectorBoard.replaceChildren();
      sectorId=-1;sectorButtons.clear();sectorRows.clear();sectorCols.clear();
      moveFocus(focusIndex);
      if(restore)sectorToggle.focus();
    }
    function moveFocus(i,focus=false,preventScroll=false){
      const previous=focusIndex;focusIndex=i;
      if(cellButtons[previous])cellButtons[previous].tabIndex=-1;
      cellButtons[i].tabIndex=sectorOpen?-1:0;
      let target=cellButtons[i];
      if(sectorOpen){
        const sector=nonoSector(game,i);
        if(sector.id!==sectorId)buildSector(sector);
        if(sectorButtons.get(previous))sectorButtons.get(previous).tabIndex=-1;
        target=sectorButtons.get(i);target.tabIndex=0;
      }
      if(focus&&document.activeElement!==target)target.focus({preventScroll});
    }
    function renderCell(b,i){
      b.classList.toggle('is-filled',marks[i]===1);b.classList.toggle('is-cross',marks[i]===2);
      b.setAttribute('aria-label','Ligne '+(Math.floor(i/game.w)+1)+', colonne '+(i%game.w+1)+', '+['vide','remplie','croix'][marks[i]]);
    }
    function render(){
      cellButtons.forEach(renderCell);sectorButtons.forEach(renderCell);
      const rows=game.rowClues.map((c,y)=>sameClues(c,runs(marks.slice(y*game.w,(y+1)*game.w).map(n=>n===1?1:0))));
      const cols=game.colClues.map((c,x)=>sameClues(c,runs(Array.from({length:game.h},(_,y)=>marks[y*game.w+x]===1?1:0))));
      rows.forEach((done,i)=>{rowClues[i].classList.toggle('is-done',done);sectorRows.get(i)?.classList.toggle('is-done',done);});
      cols.forEach((done,i)=>{colClues[i].classList.toggle('is-done',done);sectorCols.get(i)?.classList.toggle('is-done',done);});
      stats('Lignes complètes',rows.filter(Boolean).length+' / '+game.h,'Colonnes complètes',cols.filter(Boolean).length+' / '+game.w);
      undo.disabled=sectorUndo.disabled=complete||!history.length;
      $('brain-mark').setAttribute('aria-pressed',String(cross));sectorMark.setAttribute('aria-pressed',String(cross));
      sectorToggle.disabled=complete;
    }
    function choose(i,mark){
      if(complete)return;
      history.push(marks.slice());marks[i]=marks[i]===mark?0:mark;render();
      if(sectorButtons.has(i))window.PlayBedMotion?.pop(sectorButtons.get(i));
      if(nonoWin(game,marks)){
        complete=true;save('nono-'+level.value,1);closeSector(false);render();
        show('Dessin révélé !','Toutes les lignes et colonnes sont exactes.',Number(level.value)<DIAGRAMS.length-1?'Dessin suivant':'Rejouer');
      }
    }
    function revert(){
      if(complete||!history.length)return;
      const previous=marks;marks=history.pop();render();
      const changed=marks.findIndex((mark,i)=>mark!==previous[i]);
      if(sectorButtons.has(changed))window.PlayBedMotion?.pop(sectorButtons.get(changed));
    }
    function toggleMark(){cross=!cross;render();status.textContent=cross?'Mode croix.':'Mode remplissage.';}
    undo.addEventListener('click',revert);sectorUndo.addEventListener('click',revert);
    $('brain-mark').addEventListener('click',toggleMark);sectorMark.addEventListener('click',toggleMark);
    sectorToggle.addEventListener('click',()=>sectorOpen?closeSector():openSector());
    $('brain-sector-close').addEventListener('click',()=>closeSector());
    sectorPanel.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();closeSector();}});
    sectorNav.forEach((b,i)=>b.addEventListener('click',()=>moveFocus(Math.floor(i/2)*50+(i%2)*5,true)));
    level.addEventListener('change',reset);$('brain-reset').addEventListener('click',reset);
    $('brain-next').addEventListener('click',()=>{if(Number(level.value)<DIAGRAMS.length-1)level.value=String(Number(level.value)+1);reset();});
    reset();
  } else {
    let tiles,selected,history,hint,complete,start,stop,timer,assisted,best;
    const symbols=['一','二','三','四','五','六','七','八','九','東','南','西','北','發','中','白'];
    const symbolNames=['Un','Deux','Trois','Quatre','Cinq','Six','Sept','Huit','Neuf','Est','Sud','Ouest','Nord','Vert','Rouge','Blanc'];
    function elapsed(){return start?Math.floor(((stop||Date.now())-start)/1000):0;}
    function updateStats(){stats('Tuiles restantes',tiles.length,'Temps',fmt(elapsed()));}
    function begin(){if(!start){start=Date.now();timer=setInterval(updateStats,250);}}
    function reset(){
      clearInterval(timer);tiles=buildMatching(layout());if(!tiles)tiles=buildMatching(layout(),()=>0);
      if(!tiles){status.textContent='Impossible de créer le plateau. Recommence.';return;}
      selected=null;history=[];hint=[];complete=false;assisted=false;start=0;stop=0;best=get('mahjong');overlay.hidden=true;status.textContent=best?'Record local : '+fmt(best):'';render();
    }
    function render(){
      const focused=document.activeElement?.dataset.tile;board.replaceChildren();
      tiles.forEach(t=>{
        const b=document.createElement('button');b.type='button';b.className='mah-tile';b.dataset.tile=t.id;b.dataset.type=t.type;b.dataset.motionKey=String(t.id)+':'+t.type;
        b.style.left=((t.x+.16+t.z*.105)/8.5*100)+'%';b.style.top=((t.y+.13-t.z*.065)/5.5*100)+'%';
        b.style.width=(.92/8.5*100)+'%';b.style.height=(.91/5.5*100)+'%';b.style.zIndex=String(1+t.z*15);
        const symbol=document.createElement('span');symbol.textContent=symbols[t.type];const mark=document.createElement('span');mark.className='mah-mark';mark.textContent=String(t.type+1).padStart(2,'0');b.append(symbol,mark);
        const free=freeTile(t,tiles);b.classList.toggle('is-blocked',!free);b.classList.toggle('is-selected',selected===t.id);b.classList.toggle('is-hinted',hint.includes(t.id));
        b.setAttribute('aria-label',symbolNames[t.type]+', niveau '+(t.z+1)+(free?', libre':', bloquée'));b.setAttribute('aria-pressed',String(selected===t.id));
        b.disabled=!free||complete;b.addEventListener('click',()=>choose(t.id));board.append(b);
      });
      undo.disabled=complete||!history.length;$('brain-hint').disabled=complete;$('brain-shuffle').disabled=complete;updateStats();
      const focus=board.querySelector('[data-tile="'+focused+'"]');if(focus&&!focus.disabled)focus.focus({preventScroll:true});
    }
    function choose(id){
      if(complete)return;
      begin();hint=[];
      if(selected===id){selected=null;render();return;}
      if(selected===null){selected=id;status.textContent='Choisis une tuile identique.';render();return;}
      const next=mahPair(tiles,selected,id);
      if(!next){selected=id;status.textContent='Sélection modifiée.';render();return;}
      for(const tileId of [selected,id])window.PlayBedMotion?.vanish(board.querySelector('[data-tile="'+tileId+'"]'));
      history.push(tiles);tiles=next;selected=null;status.textContent=findPair(tiles)?'Paire retirée.':tiles.length?'Plus de paire libre. Annule ou mélange.':'';
      if(!tiles.length){
        complete=true;stop=Date.now();clearInterval(timer);const time=Math.max(1,elapsed());
        if(!assisted&&(!best||time<best)){best=time;save('mahjong',time);}
        render();show('Plateau vidé !','Temps : '+fmt(time)+(assisted?' · avec aide':''),'Nouvelle partie');return;
      }
      render();
    }
    undo.addEventListener('click',()=>{if(!complete&&history.length){tiles=history.pop();selected=null;hint=[];render();status.textContent='Coup annulé.';}});
    $('brain-hint').addEventListener('click',()=>{
      if(complete)return;assisted=true;hint=findPair(tiles)||[];selected=null;status.textContent=hint.length?'Paire disponible surlignée.':'Aucune paire disponible. Annule ou mélange.';render();
    });
    $('brain-shuffle').addEventListener('click',()=>{
      if(complete)return;const next=buildMatching(tiles);
      if(!next){status.textContent='Impossible de mélanger ce plateau. Annule un coup.';return;}
      begin();assisted=true;history.push(tiles);tiles=next;selected=null;hint=[];status.textContent='Tuiles mélangées, une solution est disponible.';render();
    });
    $('brain-next').addEventListener('click',reset);$('brain-reset').addEventListener('click',reset);reset();
  }
})();
