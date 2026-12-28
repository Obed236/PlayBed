(function(){
  'use strict';
  const R=globalThis.CasesRules,$=id=>document.getElementById(id);
  const board=$('board'),selector=$('level'),progress=$('progress'),message=$('message'),status=$('status'),result=$('result'),hintButton=$('hint'),undoButton=$('undo'),reset=$('reset'),next=$('next');
  let index=0,level=R.LEVELS[0],state=R.initial(level),focus=0,cells=[],help=null;
  for(let i=0;i<R.LEVELS.length;i++){const choice=document.createElement('option');choice.value=String(i);choice.textContent=(i+1)+' · '+R.LEVELS[i].size+' × '+R.LEVELS[i].size+' : '+R.LEVELS[i].name;selector.appendChild(choice);}
  function moveFocus(i,active=true){
    if(!R.valid(level,i))return;
    focus=i;cells.forEach((b,p)=>{b.tabIndex=p===i?0:-1;});
    if(active)cells[i].focus();
  }
  function apply(i,value){
    const changed=R.change(level,state,i,value);if(changed===state)return;
    state=changed;help=null;render();
    if(state.status==='won')(index<R.LEVELS.length-1?next:reset).focus();
  }
  function key(e,i){
    let target=i,n=level.size;
    if(e.key==='ArrowLeft'&&i%n>0)target--;
    else if(e.key==='ArrowRight'&&i%n<n-1)target++;
    else if(e.key==='ArrowUp'&&i>=n)target-=n;
    else if(e.key==='ArrowDown'&&i<n*n-n)target+=n;
    else if(e.key==='Home')target=i-i%n;
    else if(e.key==='End')target=i-i%n+n-1;
    else if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))target=i;
    else if(['n','N','c','C','Delete','Backspace'].includes(e.key)){
      e.preventDefault();apply(i,e.key.toLowerCase()==='n'?1:e.key.toLowerCase()==='c'?2:0);return;
    }else return;
    e.preventDefault();moveFocus(target);
  }
  function setup(i,active){
    index=i;level=R.LEVELS[i];state=R.initial(level);focus=0;help=null;selector.value=String(i);
    board.dataset.size=String(level.size);board.replaceChildren();cells=[];
    level.values.forEach((value,p)=>{
      const b=document.createElement('button'),number=document.createElement('span');
      b.type='button';b.className='cell';b.dataset.cell=String(p);
      number.textContent=String(value);b.appendChild(number);
      b.addEventListener('focus',()=>moveFocus(p,false));
      b.addEventListener('click',()=>{moveFocus(p,false);apply(p,(state.marks[p]+1)%3);});
      b.addEventListener('keydown',e=>key(e,p));board.appendChild(b);cells.push(b);
    });
    moveFocus(0,active);render();
  }
  function render(){
    const validation=R.inspect(level,state.marks),won=state.status==='won',black=state.marks.filter(x=>x===1).length;
    const conflicts=new Set([...validation.adjacent.flat(),...validation.disconnected]);
    cells.forEach((b,p)=>{
      const mark=state.marks[p],label=mark===1?'masquée':mark===2?'claire marquée':'claire';
      b.dataset.mark=String(mark);b.dataset.conflict=conflicts.has(p)?'yes':'no';b.dataset.hint=help?.cells.includes(p)?'yes':'no';
      b.setAttribute('aria-pressed',String(mark===1));
      b.setAttribute('aria-disabled',String(won));
      b.setAttribute('aria-label','Ligne '+(Math.floor(p/level.size)+1)+', colonne '+(p%level.size+1)+', chiffre '+level.values[p]+', '+label+(conflicts.has(p)?', conflit':''));
    });
    progress.textContent=black+' masquée'+(black===1?'':'s');
    result.dataset.state=state.status;undoButton.disabled=!state.history.length;hintButton.disabled=won;next.disabled=!won||index===R.LEVELS.length-1;
    if(won){message.textContent='Victoire !';status.textContent=index===R.LEVELS.length-1?'Les six défis sont disponibles : rejoue cette grille ou choisis un autre niveau.':'Les trois règles sont respectées. Passe à la grille suivante.';}
    else{
      message.textContent=validation.adjacent.length?'Cases noires voisines':!validation.connected?'Passage coupé':validation.duplicates.length+' doublon'+(validation.duplicates.length===1?'':'s')+' à résoudre';
      status.textContent=help?help.text:validation.adjacent.length?'Deux cases noires ne peuvent pas partager un côté.':!validation.connected?'Toutes les cases claires doivent communiquer par les côtés.':'Masque les chiffres répétés, en laissant les cases claires reliées.';
    }
  }
  selector.addEventListener('change',()=>setup(Number(selector.value),false));
  reset.addEventListener('click',()=>setup(index,true));
  next.addEventListener('click',()=>{if(state.status==='won'&&index<R.LEVELS.length-1)setup(index+1,true);});
  undoButton.addEventListener('click',()=>{if(!state.history.length)return;const last=state.history[state.history.length-1];state=R.undo(state);help=null;render();moveFocus(last.i);});
  hintButton.addEventListener('click',()=>{if(state.status==='won')return;help=R.hint(level,state);render();});
  setup(0,false);
})();
