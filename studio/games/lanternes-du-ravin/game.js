(()=>{
'use strict';
const R=window.RavinRules,$=id=>document.getElementById(id);
let index=0,state=R.initial(),selected=[],history=[],buttons=[];
const names=['Ari','Bela','Célia','Dany','Éli','Flore','Gabin','Hana'];
const level=()=>R.LEVELS[index];
const label=i=>names[i]+' ('+level().times[i]+' min)';
function set(e,v){if(e.textContent!==String(v))e.textContent=String(v);}
function msg(text,outcome='playing'){set($('info'),text);$('info').dataset.outcome=outcome;}
function mount(){buttons=[];$('left').replaceChildren();$('right').replaceChildren();for(let i=0;i<level().times.length;i++){const b=document.createElement('button');b.type='button';b.className='traveler';b.addEventListener('click',()=>select(i));buttons.push(b);}}
function render(){
 const l=level(),e=R.evaluate(l,state),allowed=R.riders(l,state);
 for(let i=0;i<buttons.length;i++){
  const b=buttons[i],side=R.onSide(state,i);set(b,label(i));b.disabled=!allowed.includes(i);b.setAttribute('aria-pressed',String(selected.includes(i)));b.setAttribute('aria-label',label(i)+', rive '+(side?'d’arrivée':'de départ')+(selected.includes(i)?', sélectionné':''));
  const box=$(side?'right':'left');if(!box.contains(b))box.append(b);
 }
 set($('left-lantern'),state.side===0?'Lanterne présente':'Lanterne absente');
 set($('right-lantern'),state.side===1?'Lanterne présente':'Lanterne absente');
 $('left-bank').dataset.lantern=String(state.side===0);$('right-bank').dataset.lantern=String(state.side===1);
 set($('progress'),state.spent+' / '+l.budget+' min');$('progress-bar').max=l.budget;$('progress-bar').value=state.spent;
 set($('arrived'),e.arrived+' / '+l.times.length+' voyageurs arrivés');
 const cost=selected.length?Math.max(...selected.map(i=>l.times[i])):0;
 set($('selection'),selected.length?selected.map(label).join(' + ')+' : '+cost+' min':'Choisis un ou deux voyageurs du côté de la lanterne.');
 set($('cross'),state.side?'Revenir':'Traverser');$('cross').disabled=R.crossing(l,state,selected)===null;$('hint').disabled=e.won;$('undo').disabled=!history.length;$('next').hidden=!(e.won&&index<R.LEVELS.length-1);
}
function select(i){if(!R.riders(level(),state).includes(i))return;if(selected.includes(i))selected=selected.filter(j=>j!==i);else if(selected.length<2)selected=[...selected,i];else{msg('Deux voyageurs au maximum. Désélectionne-en un.','invalid');return;}render();msg(selected.length&&R.crossing(level(),state,selected)===null?'Cette traversée dépasserait le budget.':'Prépare la traversée.');}
function focusRider(){const i=R.riders(level(),state)[0];(i===undefined?$('reset'):buttons[i]).focus();}
function cross(){
 const next=R.crossing(level(),state,selected);if(!next)return;
 history.push(state);state=next;selected=[];render();const e=R.evaluate(level(),state);
 if(e.won){msg(index===R.LEVELS.length-1?'Tous les défis sont réussis !':'Tout le monde est arrivé dans le temps imparti !','won');($('next').hidden?$('reset'):$('next')).focus();}
 else if(e.dead){msg('Plus de traversée possible dans le budget. Annule ou recommence.','invalid');$('undo').focus();}
 else{msg('Traversée effectuée. Il reste '+e.remaining+' min.');focusRider();}
}
function undo(){if(!history.length)return;state=history.pop();selected=[];render();msg('Dernière traversée annulée.');focusRider();}
function hint(){const plan=R.solve(level(),state);msg(plan&&plan.plan.length?'Indice : '+plan.plan[0].map(label).join(' et ')+' doivent '+(state.side?'revenir.':'traverser.'):'Aucun plan gagnant depuis cet état. Annule ou recommence.');}
function start(i,focus=false){index=i;state=R.initial();selected=[];history=[];$('level').value=String(i);mount();render();msg('Fais traverser tout le monde sans dépasser le budget.');if(focus)$('level').focus();}
R.LEVELS.forEach((l,i)=>{const o=document.createElement('option');o.value=String(i);o.textContent=(i+1)+'. '+l.name;$('level').append(o);});
$('cross').addEventListener('click',cross);$('undo').addEventListener('click',undo);$('hint').addEventListener('click',hint);$('next').addEventListener('click',()=>{if(R.evaluate(level(),state).won&&index<R.LEVELS.length-1)start(index+1,true);});$('reset').addEventListener('click',()=>start(index,true));$('level').addEventListener('change',()=>start(Number($('level').value),true));
document.addEventListener('keydown',e=>{const t=e.target,tag=t?.tagName;if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey&&e.key.toLowerCase()==='z'&&history.length&&!['INPUT','SELECT','TEXTAREA','A','SUMMARY'].includes(tag)&&!t?.isContentEditable){e.preventDefault();undo();}});
start(0);
})();
