(() => {
  'use strict';
  function mergeLine(line) {
    const source = line.filter(Boolean), out = [];
    let points = 0;
    for (let i=0;i<source.length;i++) {
      if (source[i] === source[i+1]) {
        const value = source[i]*2; out.push(value); points += value; i++;
      } else out.push(source[i]);
    }
    while(out.length < 4) out.push(0);
    return {line:out, points};
  }
  function move(board, direction) {
    const next = Array(16).fill(0), paths=[];
    let points=0;
    for(let i=0;i<4;i++){
      const indexes=Array.from({length:4},(_,j) => {
        if(direction==='left') return i*4+j;
        if(direction==='right') return i*4+3-j;
        if(direction==='up') return j*4+i;
        return (3-j)*4+i;
      });
      const merged=mergeLine(indexes.map(i=>board[i]));
      indexes.forEach((i,j)=>{next[i]=merged.line[j];});
      points+=merged.points;
      const occupied=indexes.filter(j=>board[j]);
      let dest=0;
      for(let j=0;j<occupied.length;j++){
        const from=occupied[j],to=indexes[dest++],sources=[from];
        if(board[from]===board[occupied[j+1]])sources.push(occupied[++j]);
        paths.push({sources,to});
      }
    }
    return {board:next,points,paths,changed:next.some((v,i)=>v!==board[i])};
  }
  function addTile(board, random=Math.random) {
    const open=board.map((v,i)=>v===0?i:-1).filter(i=>i>=0);
    if(!open.length) return -1;
    const i=open[Math.floor(random()*open.length)];
    board[i]=random()<.9?2:4; return i;
  }
  function canMove(board){return ['left','right','up','down'].some(d=>move(board,d).changed);}
  function neighbors(i,size){
    const row=Math.floor(i/size), col=i%size, list=[];
    for(let dr=-1;dr<=1;dr++) for(let dc=-1;dc<=1;dc++){
      if(!dr&&!dc) continue;
      const r=row+dr,c=col+dc;
      if(r>=0&&r<size&&c>=0&&c<size) list.push(r*size+c);
    }
    return list;
  }
  function generateMines(size,count,first,random=Math.random) {
    const safe=new Set([first,...neighbors(first,size)]);
    const choices=Array.from({length:size*size},(_,i)=>i).filter(i=>!safe.has(i));
    for(let i=choices.length-1;i>0;i--){
      const j=Math.floor(random()*(i+1));[choices[i],choices[j]]=[choices[j],choices[i]];
    }
    return new Set(choices.slice(0,count));
  }
  function reveal(start,size,mines,revealed,flags){
    if(revealed.has(start)||flags.has(start)) return false;
    if(mines.has(start)) return true;
    const queue=[start];
    while(queue.length){
      const i=queue.pop();
      if(revealed.has(i)||flags.has(i)||mines.has(i)) continue;
      revealed.add(i);
      if(!neighbors(i,size).some(n=>mines.has(n))) queue.push(...neighbors(i,size));
    }
    return false;
  }
  if(typeof module!=='undefined'&&module.exports) {
    module.exports={mergeLine,move,addTile,canMove,neighbors,generateMines,reveal};
    return;
  }
  const shell=document.querySelector('[data-puzzle]');
  if(!shell) return;
  const $=id=>document.getElementById(id);
  const grid=$('puzzle-grid'), status=$('puzzle-status'), overlay=$('puzzle-overlay');
  const get=(key,fallback)=>{try {const s=localStorage.getItem('playbed-puzzle-'+key);return s===null?fallback:Number(s)||fallback;}catch{return fallback;}};
  const save=(key,value)=>{try{localStorage.setItem('playbed-puzzle-'+key,String(value));}catch{/* optional storage */}};
  const show=(title,detail,focus,outcome)=>{
    window.PlayBedMotion?.result($('puzzle-result'));
    window.PlayBedMotion?.result($('puzzle-result'),outcome);
    $('puzzle-result').textContent=title;
    $('puzzle-result-detail').textContent=detail;
    overlay.hidden=false; status.textContent=title+' '+detail;
    focus.focus();
  };
  if(shell.dataset.puzzle==='2048'){
    let board,score,won,finished,best=get('2048',0),pointer=null;
    const tiles=[];
    for(let r=0;r<4;r++){
      const row=document.createElement('div');row.className='puzzle-row';row.setAttribute('role','row');
      for(let c=0;c<4;c++){
        const cell=document.createElement('div');cell.className='puzzle-tile';cell.setAttribute('role','gridcell');tiles.push(cell);row.append(cell);
      }
      grid.append(row);
    }
    function draw(pop=-1,paths=[]){
      const motion=window.PlayBedMotion;
      let origins=null;
      if(paths.length&&motion?.enabled()){
        tiles.forEach(c=>motion.stop(c));origins=new Map();
        for(const {sources} of paths)for(const source of sources)if(!origins.has(source))origins.set(source,motion.snapshot(tiles[source]));
      }
      tiles.forEach((cell,i)=>{
        const value=board[i];cell.textContent=value||'';cell.dataset.value=value;
        cell.dataset.large=value>2048?'true':'false';
        cell.setAttribute('aria-label',value?String(value):'Vide');
        cell.classList.remove('puzzle-pop');
        if(i===pop){void cell.offsetWidth;cell.classList.add('puzzle-pop');}
      });
      if(origins)for(const {sources,to} of paths){
        if(sources.length>1){
          // Both real, pre-merge values remain visible until they meet.
          sources.forEach((source,index)=>motion.slideFrom(tiles[to],origins.get(source),{duration:220,allowStationary:true,decoration:index>0}));
        }else if(sources[0]!==to)motion.slideFrom(tiles[to],origins.get(sources[0]),{duration:210});
      }
      $('puzzle-score').textContent=score;
      $('puzzle-best').textContent=best;
    }
    function reset(restoreFocus=false){
      pointer=null;
      for(const tile of tiles)window.PlayBedMotion?.stop(tile);
      board=Array(16).fill(0);addTile(board);addTile(board);
      score=0;won=false;finished=false;overlay.hidden=true;
      draw();status.textContent='Nouvelle partie.';if(restoreFocus)grid.focus({preventScroll:true});
    }
    function go(direction){
      if(finished||!overlay.hidden) return;
      const result=move(board,direction);
      if(!result.changed) return;
      board=result.board;score+=result.points;
      if(score>best){best=score;save('2048',best);}
      draw(addTile(board),result.paths);status.textContent='Score '+score;
      if(!won&&board.includes(2048)){
        pointer=null;won=true;$('puzzle-continue').hidden=false;
        show('2048 atteint !','Score : '+score+'. Jusqu’où peux-tu aller ?',$('puzzle-continue'),'win');
      }else if(!canMove(board)){
        pointer=null;finished=true;$('puzzle-continue').hidden=true;
        show('Grille pleine','Score final : '+score,$('puzzle-restart'),won?'win':'loss');
      }
    }
    $('puzzle-continue').addEventListener('click',()=>{
      pointer=null;overlay.hidden=true;
      if(!canMove(board)){finished=true;$('puzzle-continue').hidden=true;show('Grille pleine','Score final : '+score,$('puzzle-restart'),won?'win':'loss');}
      else grid.focus({preventScroll:true});
    });
    $('puzzle-new').addEventListener('click',()=>reset(true));
    $('puzzle-restart').addEventListener('click',()=>reset(true));
    shell.querySelectorAll('[data-direction]').forEach(b=>b.addEventListener('click',()=>go(b.dataset.direction)));
    document.addEventListener('keydown',e=>{
      if(!e.key.startsWith('Arrow') || e.altKey || e.ctrlKey || e.metaKey || !shell.contains(document.activeElement) || e.target.closest('input,select,textarea')) return;
      const d=e.key.slice(5).toLowerCase();if(!['left','right','up','down'].includes(d))return;
      e.preventDefault();go(d);
    });
    grid.addEventListener('pointerdown',e=>{
      if(pointer||finished||!overlay.hidden)return;
      pointer={id:e.pointerId,x:e.clientX,y:e.clientY};
      try{grid.setPointerCapture(e.pointerId);}catch{pointer=null;}
    });
    const clearPointer=e=>{if(pointer?.id===e.pointerId)pointer=null;};
    grid.addEventListener('pointercancel',clearPointer);
    grid.addEventListener('lostpointercapture',clearPointer);
    grid.addEventListener('pointerup',e=>{
      if(!pointer||e.pointerId!==pointer.id)return;
      const dx=e.clientX-pointer.x,dy=e.clientY-pointer.y;pointer=null;
      if(Math.max(Math.abs(dx),Math.abs(dy))<18)return;
      go(Math.abs(dx)>Math.abs(dy)?(dx>0?'right':'left'):(dy>0?'down':'up'));
    });
    reset();
  } else {
    const levels={easy:[8,10],normal:[10,18],hard:[12,32]};
    let size,count,mines,flags,revealed,begun,finished,flagMode,started,timer,best,exploded;
    const fmt=t=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0');
    const elapsed=()=>begun?Math.floor((Date.now()-started)/1000):0;
    function tick(){$('puzzle-time').textContent=fmt(elapsed());}
    function draw(){
      for(let i=0;i<size*size;i++){
        const b=grid.children[i];
        const shown=revealed.has(i),flag=flags.has(i),isMine=finished&&mines?.has(i);
        b.classList.toggle('is-revealed',shown);
        b.classList.toggle('is-flagged',flag&&!isMine);
        b.classList.toggle('is-mine',Boolean(isMine));
        let label='Case '+(Math.floor(i/size)+1)+', '+(i%size+1)+', ';
        delete b.dataset.count;
        if(isMine){b.textContent=i===exploded?'×':'•';label+='mine';}
        else if(shown){
          const n=neighbors(i,size).filter(n=>mines.has(n)).length;
          b.textContent=n||'';b.dataset.count=n;label+=n+' mine'+(n===1?'':'s')+' à proximité';
        }else if(flag){b.textContent='⚐';label+='marquée';}
        else{b.textContent='';label+='fermée';}
        if(finished&&!isMine&&flag){b.textContent='×';label+=' à tort';}
        b.setAttribute('aria-label',label);
      }
      $('puzzle-score').textContent=count-flags.size;
      $('puzzle-best').textContent=best?fmt(best):'--';
    }
    function reset(){
      clearInterval(timer);[size,count]=levels[$('puzzle-level').value];flags=new Set();revealed=new Set();
      begun=false;mines=null;finished=false;flagMode=false;exploded=-1;started=0;
      best=get('mines-'+$('puzzle-level').value,0);
      grid.style.gridTemplateColumns='repeat('+size+',minmax(0,1fr))';
      grid.style.gridTemplateRows='repeat('+size+',minmax(0,1fr))';
      grid.replaceChildren();
      for(let i=0;i<size*size;i++){
        const b=document.createElement('button');b.type='button';b.className='puzzle-mine';
        b.addEventListener('click',()=>choose(i,flagMode));
        b.addEventListener('contextmenu',e=>{e.preventDefault();choose(i,true);});
        b.addEventListener('keydown',e=>{
          const offsets={ArrowLeft:-1,ArrowRight:1,ArrowUp:-size,ArrowDown:size};
          if(e.key==='f'||e.key==='F'){e.preventDefault();choose(i,true);return;}
          if(!(e.key in offsets))return;
          e.preventDefault();const n=i+offsets[e.key];
          if(n>=0&&n<size*size&&!(e.key==='ArrowLeft'&&i%size===0)&&!(e.key==='ArrowRight'&&i%size===size-1))grid.children[n].focus();
        });
        grid.append(b);
      }
      $('puzzle-flag').setAttribute('aria-pressed','false');
      overlay.hidden=true;$('puzzle-time').textContent='0:00';draw();
    }
    function finish(win){
      finished=true;clearInterval(timer);tick();
      if(win){const record=Math.max(1,elapsed());if(!best||record<best){best=record;save('mines-'+$('puzzle-level').value,best);}}
      draw();show(win?'Terrain sécurisé !':'Une mine !',win?'Temps : '+fmt(elapsed()):'Réessaie, chaque indice compte.',$('puzzle-restart'),win?'win':'loss');
    }
    function choose(i,flag){
      if(finished||revealed.has(i))return;
      if(flag){
        if(flags.has(i))flags.delete(i);
        else if(flags.size<count)flags.add(i);
        else {status.textContent='Tous les drapeaux sont placés.';return;}
        draw();status.textContent=flags.has(i)?'Drapeau posé.':'Drapeau retiré.';return;
      }
      if(flags.has(i))return;
      if(!begun){
        mines=generateMines(size,count,i);started=Date.now();begun=true;timer=setInterval(tick,250);
      }
      if(reveal(i,size,mines,revealed,flags)){exploded=i;finish(false);return;}
      if(revealed.size===size*size-count){finish(true);return;}
      draw();status.textContent=revealed.size+' cases révélées.';
    }
    $('puzzle-flag').addEventListener('click',()=>{flagMode=!flagMode;$('puzzle-flag').setAttribute('aria-pressed',String(flagMode));status.textContent=flagMode?'Mode drapeau.':'Mode révélation.';});
    $('puzzle-level').addEventListener('change',reset);
    $('puzzle-new').addEventListener('click',reset);
    $('puzzle-restart').addEventListener('click',reset);
    $('puzzle-inspect').addEventListener('click',()=>{overlay.hidden=true;grid.children[exploded>=0?exploded:0].focus();});
    reset();
  }
})();
