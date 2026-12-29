(()=>{
'use strict';
const R=window.GivreRules,$=id=>document.getElementById(id);
const labels={N:'Nord',E:'Est',S:'Sud',O:'Ouest'},arrows={ArrowUp:'N',ArrowRight:'E',ArrowDown:'S',ArrowLeft:'O'};
let index=0,state=R.initial(R.LEVELS[0]),history=[],cells=[];
const level=()=>R.LEVELS[index];
const coord=p=>'ligne '+(Math.floor(p/level().size)+1)+', colonne '+(p%level().size+1);
function set(e,v){if(e.textContent!==String(v))e.textContent=String(v);}
function msg(text,outcome='playing'){set($('info'),text);$('info').dataset.outcome=outcome;}
function mount(){const l=level(),board=$('board');board.className='iceboard size-'+l.size;board.replaceChildren();cells=[];
 for(let p=0;p<l.size*l.size;p++){const el=document.createElement('div');el.className='ice';board.append(el);cells.push(el);}
 set($('map-text'),'Grille '+l.size+' par '+l.size+'. Départ : '+coord(l.start)+'. Arrivée : '+coord(l.goal)+'. Rochers : '+l.walls.map(coord).join(' ; ')+'.');
}
function render(){
 const l=level(),e=R.evaluate(l,state),opts=R.options(l,state);
 for(let p=0;p<cells.length;p++){const c=cells[p],rock=l.walls.includes(p),goal=p===l.goal,here=p===state.position;
  c.dataset.rock=String(rock);c.dataset.goal=String(goal);c.dataset.here=String(here);c.dataset.trail=String(state.trail.includes(p));c.dataset.start=String(p===l.start);
  set(c,here?(goal?'★':'●'):rock?'×':goal?'A':p===l.start?'D':'');
  c.setAttribute('aria-label',coord(p)+(rock?', rocher':goal?', arrivée':p===l.start?', départ':'')+(here?', pion ici':''));
 }
 for(const d of Object.keys(labels))$(d).disabled=!opts.includes(d);
 set($('position'),'Pion : '+coord(state.position)+'.');set($('progress'),state.moves+' / '+l.budget);$('progress-bar').max=l.budget;$('progress-bar').value=state.moves;
 $('next').hidden=!(e.won&&index<R.LEVELS.length-1);$('hint').disabled=e.won;$('undo').disabled=!history.length;
}
function focusAvailable(){const d=R.options(level(),state)[0];(d?$(d):$('reset')).focus();}
function move(d){
 const next=R.move(level(),state,d);if(!next){return;}
 history.push(state);state=next;render();const e=R.evaluate(level(),state);
 if(e.won){msg(index===R.LEVELS.length-1?'Tous les parcours sont réussis !':'Arrivée atteinte, bravo !','won');($('next').hidden?$('reset'):$('next')).focus();}
 else if(e.dead){msg('Budget épuisé. Annule ou recommence.','invalid');$('undo').focus();}
 else{msg('Glissade vers le '+labels[d].toLowerCase()+'. Il reste '+e.remaining+' glissade'+(e.remaining>1?'s':'')+'.');if($(d).disabled)focusAvailable();}
}
function undo(){if(!history.length)return;state=history.pop();render();msg('Dernière glissade annulée.');focusAvailable();}
function start(i,focus=false){index=i;state=R.initial(level());history=[];$('level').value=String(i);mount();render();msg('Atteins A en t’arrêtant exactement dessus.');if(focus)$('level').focus();}
R.LEVELS.forEach((l,i)=>{const o=document.createElement('option');o.value=String(i);o.textContent=(i+1)+'. '+l.name;$('level').append(o);});
for(const d of Object.keys(labels))$(d).addEventListener('click',()=>move(d));
$('hint').addEventListener('click',()=>{const p=R.solve(level(),state);msg(p&&p.length?'Indice : glisse vers le '+labels[p[0]].toLowerCase()+'.':'Aucun trajet gagnant depuis cet état. Annule ou recommence.');});
$('undo').addEventListener('click',undo);$('next').addEventListener('click',()=>{if(R.evaluate(level(),state).won&&index<R.LEVELS.length-1)start(index+1,true);});$('reset').addEventListener('click',()=>start(index,true));$('level').addEventListener('change',()=>start(Number($('level').value),true));
document.addEventListener('keydown',e=>{const t=e.target,tag=t?.tagName;if(['INPUT','SELECT','TEXTAREA','A','SUMMARY'].includes(tag)||t?.isContentEditable)return;if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey&&e.key.toLowerCase()==='z'&&history.length){e.preventDefault();undo();return;}
 if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey&&Object.hasOwn(arrows,e.key)&&R.options(level(),state).includes(arrows[e.key])){e.preventDefault();move(arrows[e.key]);}
});
start(0);
})();
