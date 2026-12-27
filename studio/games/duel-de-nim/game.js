(()=>{
'use strict';
const R=globalThis.NimRules,$=id=>document.getElementById(id),letters='ABCD';
const level=$('level'),mode=$('mode'),heaps=$('heaps'),quantities=$('quantities'),take=$('take'),reset=$('reset');
let state,selected=0,amount=1,timer=null,generation=0;
const pileButtons=[],quantityButtons=[];
const name=player=>state.mode==='solo'?(player===0?'Toi':'Robot'):`Joueur ${letters[player]}`;
const noun=n=>`${n} jeton${n===1?'':'s'}`;
const say=(id,text)=>{if($(id).textContent!==text)$(id).textContent=text;};
const isHuman=()=>state.status==='playing'&&(state.mode==='local'||state.turn===0);
function guard(button,allowed){button.setAttribute('aria-disabled',String(!allowed));}
function makeNode(tag,text){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;}
for(const [i,c] of R.CONFIGS.entries()){const option=makeNode('option',c.name);option.value=String(i);level.append(option);}
// Four persistent rows and eight persistent quantity targets keep geometry and
// focus stable throughout a game. Empty heaps remain visible; only the unused
// fourth heap in a three-heap configuration is hidden.
for(let i=0;i<4;i++){
  const button=makeNode('button');button.type='button';button.className='pile';button.dataset.heap=String(i);
  const label=makeNode('span','Tas '+letters[i]);label.className='pile-label';const stones=makeNode('span');stones.className='stones';stones.setAttribute('aria-hidden','true');
  const chips=[];for(let j=0;j<R.MAX;j++){const chip=makeNode('i');chips.push(chip);stones.append(chip);}
  const count=makeNode('strong','0');count.className='pile-count';button.append(label,stones,count);heaps.append(button);
  pileButtons.push({button,chips,count});button.addEventListener('click',()=>selectHeap(i));
  button.addEventListener('keydown',e=>{if(!isHuman()||!['ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();const valid=state.heaps.map((n,k)=>n?k:-1).filter(k=>k>=0);const pos=valid.indexOf(i);const next=pos<0?valid[e.key==='ArrowDown'?0:valid.length-1]:valid[(pos+(e.key==='ArrowDown'?1:valid.length-1))%valid.length];selectHeap(next,true);});
}
for(let n=1;n<=R.MAX;n++){
  const button=makeNode('button',String(n));button.type='button';button.dataset.amount=String(n);button.setAttribute('aria-label','Retirer '+noun(n));quantities.append(button);quantityButtons.push(button);
  button.addEventListener('click',()=>selectAmount(n));
  button.addEventListener('keydown',e=>{if(!isHuman())return;const max=state.heaps[selected];let value=null;if(/^[1-8]$/.test(e.key))value=Number(e.key);else if(['ArrowRight','ArrowDown','ArrowLeft','ArrowUp'].includes(e.key))value=(n+(e.key==='ArrowRight'||e.key==='ArrowDown'?1:max-1)-1)%max+1;if(value===null)return;e.preventDefault();if(value<=max)selectAmount(value,true);});
}
function ensureSelection(){if(!state.heaps[selected])selected=state.heaps.findIndex(n=>n>0);amount=selected<0?1:Math.max(1,Math.min(amount,state.heaps[selected]));}
function draw(){
  ensureSelection();const human=isHuman(),playing=state.status==='playing';
  say('turn',playing?name(state.turn):'Terminé');say('starter','Départ : '+name(state.starter));say('remaining',String(R.remaining(state.heaps)));
  for(const [i,p] of pileButtons.entries()){
    const n=state.heaps[i]||0,initial=R.CONFIGS[state.index].heaps[i]||0;
    p.button.hidden=i>=state.heaps.length;p.count.textContent=String(n);
    p.button.setAttribute('aria-label',`Tas ${letters[i]}, ${noun(n)}`);
    p.button.setAttribute('aria-pressed',String(playing&&selected===i));guard(p.button,human&&n>0);
    p.button.dataset.last=String(!!state.last&&state.last.heap===i);
    p.chips.forEach((chip,k)=>{chip.dataset.state=k<n?'present':k<initial?'removed':'unused';chip.dataset.preview=String(human&&selected===i&&k>=n-amount&&k<n);});
  }
  for(const [i,button] of quantityButtons.entries()){const n=i+1;guard(button,human&&n<=state.heaps[selected]);button.setAttribute('aria-pressed',String(human&&n===amount));}
  guard(take,human&&selected>=0);
  say('preview',human?`Tas ${letters[selected]} : ${noun(amount)} à retirer, ${state.heaps[selected]-amount} après le coup.`:playing?'Le robot choisit son retrait.':'La table est vide.');
  const actor=state.last?(state.mode==='solo'?(state.last.player===0?'Tu as retiré':'Le robot a retiré'):`Joueur ${letters[state.last.player]} a retiré`):'';
  const last=state.last?`${actor} ${noun(state.last.take)} du tas ${letters[state.last.heap]}.`:'Aucun retrait pour le moment.';
  say('last',last);
  $('result').dataset.state=playing?'playing':state.mode==='solo'&&state.winner===1?'lost':'won';
  if(!playing){const result=state.mode==='solo'?(state.winner===0?'Victoire ! Tu as pris le dernier jeton.':'Tu as perdu. Le robot a pris le dernier jeton.'):`Victoire du joueur ${letters[state.winner]} !`;
    say('status',result);say('result-title',result);
  }else{
    say('result-title','Le duel est en cours.');
    const prompt=state.mode==='solo'?(state.turn===0?'À toi de jouer.':'Le robot réfléchit.'): `Au joueur ${letters[state.turn]}.`;
    const opening=state.mode==='solo'?(state.starter===0?'Tu commences. À toi de jouer.':'Le robot commence sur cette table équilibrée.'): `Le joueur ${letters[state.starter]} commence.`;
    say('status',state.last?last+' '+prompt:opening);
  }
}
function selectHeap(i,focus=false){if(!isHuman()||!state.heaps[i])return;selected=i;amount=1;draw();if(focus)pileButtons[i].button.focus({preventScroll:true});}
function selectAmount(n,focus=false){if(!isHuman()||n<1||n>state.heaps[selected])return;amount=n;draw();if(focus)quantityButtons[n-1].focus({preventScroll:true});}
function cancel(){generation++;if(timer!==null)clearTimeout(timer);timer=null;}
function bot(){
  if(state.mode!=='solo'||state.turn!==1||state.status!=='playing')return;
  const epoch=generation;
  timer=setTimeout(()=>{if(epoch!==generation||state.mode!=='solo'||state.turn!==1||state.status!=='playing')return;timer=null;const move=R.choose(state);if(!move)return;const next=R.play(state,move.heap,move.take);if(!next)return;state=next;selected=state.heaps.findIndex(n=>n>0);amount=1;draw();if(state.status==='won'&&document.activeElement===take)reset.focus({preventScroll:true});},window.matchMedia('(prefers-reduced-motion: reduce)').matches?0:280);
}
function restart(revenge){
  const starter=revenge&&state&&state.mode==='local'?1-state.starter:0;
  cancel();state=R.start(Number(level.value),mode.value,starter);selected=state.heaps.findIndex(n=>n>0);amount=1;draw();bot();
}
take.addEventListener('click',()=>{if(!isHuman()||selected<0)return;const next=R.play(state,selected,amount);if(!next)return;state=next;selected=state.heaps.findIndex(n=>n>0);amount=1;draw();if(state.status==='won'&&document.activeElement===take)reset.focus({preventScroll:true});else bot();});
reset.addEventListener('click',()=>restart(true));level.addEventListener('change',()=>restart(false));mode.addEventListener('change',()=>restart(false));
restart(false);
})();
