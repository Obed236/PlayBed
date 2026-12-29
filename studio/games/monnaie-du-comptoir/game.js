(()=>{
'use strict';const R=window.MonnaieComptoirRules,$=id=>document.getElementById(id);
let index=0,state=[],history=[],cards=[],won=false;
const level=()=>R.LEVELS[index];
function set(node,v){v=String(v);if(node.textContent!==v)node.textContent=v;}
function message(v,o='playing'){set($('info'),v);$('info').dataset.outcome=o;}
function mount(){
 const box=$('coins');box.replaceChildren();cards=[];
 level().values.forEach((v,i)=>{
  const card=document.createElement('section');card.className='coin-card';
  const face=document.createElement('div');face.className='coin-face';face.textContent=v;face.setAttribute('aria-label','Pièce de '+v+' éclats');
  const data=document.createElement('div');data.className='coin-data';
  const quantity=document.createElement('strong');quantity.className='coin-quantity';data.append(quantity);
  const stock=document.createElement('span');stock.className='coin-stock';data.append(stock);
  const controls=document.createElement('div');controls.className='coin-controls';
  const remove=document.createElement('button');remove.type='button';remove.textContent='−';remove.setAttribute('aria-label','Retirer une pièce de '+v+' éclats');remove.addEventListener('click',()=>play(i,-1));controls.append(remove);
  const add=document.createElement('button');add.type='button';add.textContent='+';add.setAttribute('aria-label','Ajouter une pièce de '+v+' éclats');add.addEventListener('click',()=>play(i,1));controls.append(add);
  card.append(face,data,controls);box.append(card);cards.push({card,quantity,stock,add,remove});
 });
}
function render(){
 const l=level(),e=R.evaluate(l,state);won=e.won;
 set($('target'),l.target+' éclats');set($('amount'),e.amount+' / '+l.target);set($('piece-count'),e.pieces+' / '+e.budget);
 $('progress-bar').max=l.target;$('progress-bar').value=Math.min(l.target,e.amount);
 set($('difference'),e.remaining>0?'Reste à rendre : '+e.remaining+' éclats':e.remaining<0?'Excédent : '+(-e.remaining)+' éclats':'Montant exact');
 cards.forEach((c,i)=>{set(c.quantity,state[i]+' choisie'+(state[i]===1?'':'s'));set(c.stock,(l.stock[i]-state[i])+' disponible'+(l.stock[i]-state[i]===1?'':'s'));c.card.dataset.selected=String(state[i]>0);c.add.disabled=won||state[i]>=l.stock[i];c.remove.disabled=won||state[i]===0;});
 $('undo').disabled=!history.length;$('hint').disabled=won;$('next').hidden=!(won&&index<R.LEVELS.length-1);
}
function report(){
 const e=R.evaluate(level(),state);
 if(won){message(index===R.LEVELS.length-1?'Toutes les commandes sont servies, bravo !':'Rendu exact avec un minimum de pièces. Bravo !','won');($('next').hidden?$('reset'):$('next')).focus();}
 else if(e.exact)message('Montant exact, mais trop de pièces. Trouve une combinaison plus courte.','invalid');
 else if(e.remaining<0)message('Le montant dépasse la commande. Retire des pièces.','invalid');
 else if(e.pieces>=e.budget)message('Il manque des éclats et le nombre optimal est atteint. Essaie une autre combinaison.','invalid');
 else message('Compose le rendu de monnaie avec le nombre minimal indiqué.');
}
function play(i,d){
 if(won)return;const next=R.move(level(),state,i,d);if(!next)return;
 history.push({state,i,d});state=next;render();report();
 if(!won){const chosen=d===1?cards[i].add:cards[i].remove;const alt=d===1?cards[i].remove:cards[i].add;if(chosen.disabled)alt.focus();}
}
function undo(){
 if(!history.length)return;const previous=history.pop();state=previous.state;render();message('Dernière sélection annulée.');const c=cards[previous.i];(previous.d===1?c.add:c.remove).focus();
}
function start(i,focus=false){index=i;state=R.fresh(level());history=[];won=false;$('level').value=String(i);mount();render();message('Rends le montant exact avec le nombre minimal de pièces.');if(focus)$('level').focus();}
R.LEVELS.forEach((l,i)=>{const o=document.createElement('option');o.value=String(i);o.textContent=(i+1)+'. '+l.name;$('level').append(o);});
$('level').addEventListener('change',()=>start(Number($('level').value),true));
$('undo').addEventListener('click',undo);
$('hint').addEventListener('click',()=>{const h=R.hint(level(),state);message(h?'Indice : '+(h.delta===1?'ajoute':'retire')+' une pièce de '+level().values[h.index]+' éclats.':'La combinaison est optimale.');});
$('reset').addEventListener('click',()=>start(index,true));
$('next').addEventListener('click',()=>{if(won&&index<R.LEVELS.length-1)start(index+1,true);});
document.addEventListener('keydown',e=>{const t=e.target,tag=t?.tagName;if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey&&e.key.toLowerCase()==='z'&&history.length&&!['INPUT','SELECT','TEXTAREA','A','SUMMARY'].includes(tag)&&!t?.isContentEditable){e.preventDefault();undo();}});
start(0);
})();
