(()=>{
'use strict';
const R=window.TissageRubansRules,$=id=>document.getElementById(id),letters='ABCDE';
let index=0,paths=[],active=0,history=[],cells=[],choices=[],won=false;
const level=()=>R.LEVELS[index];
function set(node,v){v=String(v);if(node.textContent!==v)node.textContent=v;}
function message(v,state='playing'){set($('info'),v);$('info').dataset.outcome=state;}
function coord(l,v){return 'ligne '+(Math.floor(v/l.cols)+1)+', colonne '+(v%l.cols+1);}
function mount(){
 const l=level(),board=$('board'),bank=$('ribbons');board.replaceChildren();bank.replaceChildren();
 board.className='ribbon-board cols-'+l.cols;cells=[];choices=[];
 for(let i=0;i<l.pairs.length;i++){
  const b=document.createElement('button');b.type='button';b.className='ribbon-choice';b.dataset.ribbon=letters[i];b.addEventListener('click',()=>select(i,true));bank.append(b);choices.push(b);
 }
 for(let v=0;v<l.rows*l.cols;v++){
  const b=document.createElement('button');b.type='button';b.className='ribbon-cell';
  const label=document.createElement('span');label.className='cell-label';b.append(label);
  for(const d of ['north','east','south','west']){const edge=document.createElement('span');edge.className='edge edge-'+d;edge.setAttribute('aria-hidden','true');b.append(edge);}
  b.addEventListener('click',()=>clickCell(v));
  b.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;const r=Math.floor(v/l.cols),c=v%l.cols;const offsets={ArrowUp:r>0?v-l.cols:null,ArrowRight:c+1<l.cols?v+1:null,ArrowDown:r+1<l.rows?v+l.cols:null,ArrowLeft:c>0?v-1:null};if(Object.hasOwn(offsets,e.key)){e.preventDefault();if(offsets[e.key]!==null)cells[offsets[e.key]].button.focus();}});
  board.append(b);cells.push({button:b,label});
 }
}
function select(i,focus=false){
 if(won)return;
 active=i;render();message(R.complete(level(),paths,i)?'Ruban '+letters[i]+' relié. Choisis un ruban non terminé.':'Ruban '+letters[i]+' sélectionné. Avance vers une case voisine.');
 if(focus)cells[paths[i].at(-1)].button.focus();
}
function render(){
 const l=level(),e=R.evaluate(l,paths);won=e.won;
 for(let v=0;v<cells.length;v++){
  const {button:b,label}=cells[v],pi=paths.findIndex(p=>p.includes(v)),ep=l.pairs.findIndex(p=>p.includes(v));
  const owner=pi>=0?pi:ep,part=pi>=0?paths[pi]:[],at=part.indexOf(v),prev=at>0?part[at-1]:-1,next=at>=0&&at+1<part.length?part[at+1]:-1;
  b.dataset.ribbon=owner<0?'':letters[owner];
  b.dataset.endpoint=String(ep>=0);b.dataset.drawn=String(pi>=0);b.dataset.active=String(pi===active&&v===paths[active].at(-1)&&!R.complete(l,paths,active));
  for(const [d,neighbor] of [['north',v-l.cols],['east',v+1],['south',v+l.cols],['west',v-1]])b.dataset[d]=String(R.neighbors(l,v).includes(neighbor)&&(prev===neighbor||next===neighbor));
  const txt=ep>=0?letters[ep]+(v===l.pairs[ep][0]?'1':'2'):pi>=0?letters[pi]:'';
  set(label,txt);
  b.setAttribute('aria-label',coord(l,v)+(ep>=0?', '+(v===l.pairs[ep][0]?'départ ':'arrivée ')+letters[ep]:pi>=0?', ruban '+letters[pi]:', libre')+(b.dataset.active==='true'?', extrémité active':''));
  b.setAttribute('aria-pressed',b.dataset.active);b.disabled=won;
 }
 choices.forEach((b,i)=>{set(b,'Ruban '+letters[i]+(R.complete(l,paths,i)?' · relié':''));b.setAttribute('aria-pressed',String(i===active));b.disabled=won;});
 set($('progress'),e.occupied+' / '+e.total);$('progress-bar').max=e.total;$('progress-bar').value=e.occupied;
 set($('connections'),e.connected+' / '+paths.length+' rubans reliés');
 $('hint').disabled=won;$('undo').disabled=!history.length;$('next').hidden=!(won&&index<R.LEVELS.length-1);
}
function clickCell(v){
 if(won)return;const l=level(),owner=paths.findIndex(p=>p.includes(v));
 if(owner>=0){select(owner);return;}
 const next=R.extend(l,paths,active,v);
 if(!next){message('Cette case ne prolonge pas le ruban '+letters[active]+'. Choisis une voisine libre ou son arrivée.','invalid');return;}
 history.push({paths,active});paths=next;render();
 if(won){message(index===R.LEVELS.length-1?'Tous les tissus sont terminés, bravo !':'Tissu terminé, chaque case est couverte.','won');($('next').hidden?$('reset'):$('next')).focus();return;}
 if(R.complete(l,paths,active)){
  const nextActive=paths.findIndex((_,i)=>!R.complete(l,paths,i));
  if(nextActive>=0){active=nextActive;render();message('Ruban relié. À présent, poursuis le ruban '+letters[active]+'.');cells[paths[active].at(-1)].button.focus();}
  else message('Tous les rubans sont reliés mais des cases restent libres. Annule pour allonger un chemin.','invalid');
 }else message('Ruban '+letters[active]+' prolongé.');
}
function undo(){
 if(!history.length)return;const last=history.pop();paths=last.paths;active=last.active;render();
 message('Dernier prolongement annulé.');cells[paths[active].at(-1)].button.focus();
}
function start(i,focus=false){index=i;paths=R.fresh(level());active=0;history=[];won=false;$('level').value=String(i);mount();render();message('Départ A1 : choisis une case voisine pour tisser le premier ruban.');if(focus)$('level').focus();}
R.LEVELS.forEach((l,i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=(i+1)+'. '+l.name;$('level').append(option);});
$('level').addEventListener('change',()=>start(Number($('level').value),true));
$('undo').addEventListener('click',undo);
$('hint').addEventListener('click',()=>{const h=R.hint(level(),paths,active);if(!h){message('Aucun tissage complet depuis cet état. Annule un prolongement ou recommence.','invalid');return;}message('Indice : prolonge le ruban '+letters[h.ribbon]+' vers '+coord(level(),h.cell)+'.');});
$('reset').addEventListener('click',()=>start(index,true));
$('next').addEventListener('click',()=>{if(won&&index<R.LEVELS.length-1)start(index+1,true);});
document.addEventListener('keydown',e=>{const t=e.target,tag=t?.tagName;if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey&&e.key.toLowerCase()==='z'&&history.length&&!['INPUT','SELECT','TEXTAREA','A','SUMMARY'].includes(tag)&&!t?.isContentEditable){e.preventDefault();undo();}});
start(0);
})();
