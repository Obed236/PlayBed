(()=>{
'use strict';
const R=globalThis.PointsCarresRules,$=id=>document.getElementById(id),grid=$('board'),arena=grid.parentElement;
const arrows={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
let state,edges=[],squares=[],timer=null,epoch=0,message='',restoreAfterBot=false;
const name=(player,mode=state.mode)=>mode==='solo'?(player===0?'Toi':'Le robot'):`Joueur ${player===0?'A':'B'}`;
const robotTurn=()=>state.status==='playing'&&state.mode==='solo'&&state.turn===1;
function text(id,value){const el=$(id);if(el.textContent!==value)el.textContent=value;}
function edgeLabel(e){const n=state.size,h=e.orientation==='h',r=(e.y>>1)+1,c=(e.x>>1)+1;
  const base=h?`Trait horizontal ligne ${r}, colonnes ${c} et ${c+1}`:`Trait vertical colonne ${c}, lignes ${r} et ${r+1}`;
  if(state.edgeOwners[e.id]!==null)return `${base}, posé par ${state.edgeOwners[e.id]===0?'A':'B'}`;
  return `${base}, libre. `+e.boxes.map(box=>`Carré ligne ${Math.floor(box/n)+1}, colonne ${box%n+1} : ${R.sides(R.board(n),state.mask,box)} côtés sur 4`).join('. ');
}
function build(){
  grid.replaceChildren();edges=[];squares=[];grid.dataset.size=String(state.size);grid.setAttribute('aria-label',`Plateau de ${state.size} sur ${state.size} carrés`);
  const n=state.size,b=R.board(n);
  for(let y=0;y<=2*n;y++)for(let x=0;x<=2*n;x++){
    const evenX=x%2===0,evenY=y%2===0;
    if(evenX&&evenY){const dot=document.createElement('span');dot.className='dot';dot.setAttribute('aria-hidden','true');grid.append(dot);}
    else if(!evenX&&!evenY){const square=document.createElement('div'),id=((y-1)/2)*n+(x-1)/2;square.className='square';square.dataset.box=String(id);square.setAttribute('role','img');squares[id]=square;grid.append(square);}
    else{const id=b.at[`${x},${y}`],edge=document.createElement('button');edge.className='edge';edge.type='button';edge.dataset.edge=String(id);edge.dataset.orientation=b.edges[id].orientation;
      edge.addEventListener('click',()=>human(id));edge.addEventListener('keydown',e=>navigate(e,id));edges[id]=edge;grid.append(edge);}
  }
}
function render(){
  const playing=state.status==='playing',bot=robotTurn(),b=R.board(state.size);
  for(let p=0;p<2;p++){text(`label${p}`,state.mode==='solo'?(p===0?'Toi (A)':'Robot (B)'):`Joueur ${p===0?'A':'B'}`);text(`score${p}`,String(state.scores[p]));$(`card${p}`).dataset.active=playing&&p===state.turn?'yes':'no';}
  text('turn',playing?(bot?'Le robot réfléchit':state.mode==='solo'?'À toi de jouer':`Au joueur ${state.turn===0?'A':'B'}`):'Partie terminée');
  for(const e of b.edges){const el=edges[e.id],owner=state.edgeOwners[e.id];el.dataset.owner=owner===null?'':String(owner);el.dataset.last=state.last===e.id?'yes':'no';el.disabled=!playing||bot||owner!==null;el.setAttribute('aria-label',edgeLabel(e));}
  squares.forEach((sq,id)=>{const owner=state.boxOwners[id],value=owner===null?'':owner===0?'A':'B';sq.dataset.owner=owner===null?'':String(owner);sq.textContent=value;sq.setAttribute('aria-label',`Carré ligne ${Math.floor(id/state.size)+1}, colonne ${id%state.size+1} : ${owner===null?'libre, '+R.sides(b,state.mask,id)+' côtés sur 4':`gagné par ${value}`}`);});
  arena.dataset.result=state.status==='won'&&state.mode==='solo'&&state.winner===1?'lost':state.status;
  let status=message||'Choisis un trait libre.';
  if(!playing)status=state.status==='draw'?`Égalité ! A ${state.scores[0]}, B ${state.scores[1]}.`:state.mode==='solo'?(state.winner===0?'Victoire !':'Le robot gagne.')+` A ${state.scores[0]}, B ${state.scores[1]}.`:`Victoire du joueur ${state.winner===0?'A':'B'} ! A ${state.scores[0]}, B ${state.scores[1]}.`;
  text('status',status);
}
function focusFree(from){
  if(state.status!=='playing'){ $('reset').focus({preventScroll:true});return; }
  if(robotTurn())return;
  const b=R.board(state.size),origin=b.edges[from],free=R.legal(state);
  free.sort((a,c)=>origin?(Math.abs(b.edges[a].x-origin.x)+Math.abs(b.edges[a].y-origin.y))-(Math.abs(b.edges[c].x-origin.x)+Math.abs(b.edges[c].y-origin.y))||a-c:a-c);
  if(free.length)edges[free[0]].focus({preventScroll:true});
}
function navigate(event,id){const d=arrows[event.key];if(!d||robotTurn()||state.status!=='playing')return;event.preventDefault();const e=R.board(state.size).edges[id];
  const candidates=R.legal(state).map(i=>R.board(state.size).edges[i]).filter(o=>d[0]?(o.x-e.x)*d[0]>0:(o.y-e.y)*d[1]>0);
  candidates.sort((a,b)=>{const score=o=>Math.abs(o.x-e.x)+Math.abs(o.y-e.y)+(d[0]?Math.abs(o.y-e.y):Math.abs(o.x-e.x));return score(a)-score(b)||a.id-b.id;});
  if(candidates.length)edges[candidates[0].id].focus({preventScroll:true});
}
function commit(id){const actor=state.turn,result=R.play(state,id);if(!result)return false;state=result.state;const n=result.captured.length;
  const you=state.mode==='solo'&&actor===0, next=state.mode==='solo'?(state.turn===0?'À toi.':'Le robot joue.'):`Au joueur ${state.turn===0?'A':'B'}.`;
  message=n?(you?`Tu gagnes ${n} carré${n===1?'':'s'}.`:`${name(actor)} gagne ${n} carré${n===1?'':'s'}.`)+` ${state.status==='playing'?(you?'Tu rejoues.':`${name(actor)} rejoue.`):''}`:(you?'Tu as posé un trait.':`${name(actor)} a posé un trait.`)+` ${state.status==='playing'?next:''}`;
  render();return true;
}
function cancel(){epoch++;if(timer!==null)clearTimeout(timer);timer=null;restoreAfterBot=false;}
function schedule(){if(!robotTurn()||document.hidden||timer!==null)return;const tag=epoch;timer=setTimeout(()=>{if(tag!==epoch)return;timer=null;if(!robotTurn()||document.hidden)return;
  const id=R.botChoice(state);if(id===null)return;const active=document.activeElement,restore=restoreAfterBot&&(active===document.body||!active||edges.includes(active));
  commit(id);if(!robotTurn()){restoreAfterBot=false;if(restore)focusFree(id);}schedule();
},window.matchMedia('(prefers-reduced-motion: reduce)').matches?30:220);}
function human(id){if(robotTurn()||state.status!=='playing')return;const focused=document.activeElement===edges[id];if(!commit(id))return;
  if(robotTurn()){restoreAfterBot=focused;schedule();}else if(focused)focusFree(id);
}
function reset(revenge){const starter=revenge&&state?1-state.starter:0;cancel();state=R.start(Number($('size').value),$('mode').value,starter);message=robotTurn()?'Le robot commence. Patiente un instant.':'';build();render();schedule();}
$('reset').addEventListener('click',()=>reset(true));$('size').addEventListener('change',()=>reset(false));$('mode').addEventListener('change',()=>reset(false));
document.addEventListener('visibilitychange',()=>{if(document.hidden){if(timer!==null)clearTimeout(timer);timer=null;epoch++;}else schedule();});
reset(false);
})();
