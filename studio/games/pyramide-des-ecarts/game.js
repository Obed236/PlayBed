(()=>{
 "use strict";
 const R=window.PyramideEcartsRules,$=id=>document.getElementById(id);
 let index=0,base=[],selected=null,history=[],won=false,bank=[],slots=[],cards=[];
 const level=()=>R.LEVELS[index];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const set=(node,text)=>{if(node.textContent!==String(text))node.textContent=String(text);};
 const msg=(text,outcome='playing')=>{set($('info'),text);$('info').dataset.outcome=outcome;};
 function mount(){
  const l=level();bank=[];slots=[];cards=[];$('bank').replaceChildren();$('board').replaceChildren();
  l.tokens.forEach(v=>{const b=make('button','',v);b.type='button';b.addEventListener('click',()=>selectToken(v));$('bank').append(b);bank.push({b,v});});
  for(let r=l.tokens.length-1;r>=1;r--){const row=make('div','row');for(let c=0;c<l.tokens.length-r;c++){const card=make('div','cell'),value=make('strong','','?'),target=make('span','target');const clue=l.clues.find(x=>x[0]===r&&x[1]===c);card.dataset.clue=String(!!clue);if(clue)set(target,'Cible '+clue[2]);card.append(value,target);row.append(card);cards.push({card,value,target,r,c,clue});}$('board').append(row);}
  const row=make('div','slots');for(let i=0;i<l.tokens.length;i++){const b=make('button'),value=make('strong','','?'),position=make('span','',String(i+1));b.type='button';b.append(value,position);b.addEventListener('click',()=>chooseSlot(i));row.append(b);slots.push({b,value});}$('board').append(row);
  
 }
 function render(){
  const l=level(),e=R.evaluate(l,base);
  for(const {b,v} of bank){const at=base.indexOf(v);b.disabled=won;b.dataset.placed=String(at!==-1);b.setAttribute('aria-pressed',String(selected===v));b.setAttribute('aria-label','Jeton '+v+(at>=0?', en place '+(at+1):', disponible'));}
  slots.forEach(({b,value},i)=>{const v=base[i];b.disabled=won;b.dataset.filled=String(v!==null);set(value,v===null?'?':v);b.setAttribute('aria-label','Place '+(i+1)+(v===null?', vide':', jeton '+v));});
  for(const a of cards){const v=e.rows[a.r][a.c];set(a.value,v===null?'?':v);if(a.clue){if(v===null)delete a.card.dataset.match;else a.card.dataset.match=String(v===a.clue[2]);a.card.setAttribute('aria-label','Étage '+a.r+', case '+(a.c+1)+', valeur '+(v===null?'inconnue':v)+', cible '+a.clue[2]);}else a.card.setAttribute('aria-label','Étage '+a.r+', case '+(a.c+1)+', valeur '+(v===null?'inconnue':v));}
  set($('progress'),e.count+' / '+e.results.length);$('progress-bar').max=e.results.length;$('progress-bar').value=e.count;
  $('check').disabled=won;$('hint').disabled=won;$('undo').disabled=!history.length;$('next').hidden=!(won&&index<R.LEVELS.length-1);$('check').hidden=!$('next').hidden;
 }
 function selectToken(v){if(won)return;selected=selected===v?null:v;render();if(selected===null){msg('Sélection annulée.');return;}msg('Jeton '+v+' sélectionné. Choisis une place.');const i=base.findIndex(x=>x===null);(slots[i<0?0:i]).b.focus();}
 function chooseSlot(i){if(won)return;const v=selected===null?null:selected;const next=R.place(level(),base,i,v);if(!next){msg("Ce déplacement ne change rien ou n'est pas autorisé.",'invalid');return;}
  history.push(base);base=next;selected=null;render();msg(v===null?'Place '+(i+1)+' libérée.':'Jeton '+v+' placé.');slots[i].b.focus();}
 function check(){if(won)return;const e=R.evaluate(level(),base);if(e.won){won=true;selected=null;render();msg(index===R.LEVELS.length-1?'Tous les défis sont réussis !':'Défi réussi, bravo !','won');($('next').hidden?$('reset'):$('next')).focus();}
  else msg(base.includes(null)?'Complète toutes les places avant de valider.':'Encore '+(e.results.length-e.count)+' cible(s) à régler.','invalid');}
 function hint(){if(won)return;const h=R.hint(level(),base);msg(h?'Indice : le jeton '+h.value+' va en place '+(h.slot+1)+'.':'Toutes les cibles conviennent. Valide !');}
 function undo(){if(!history.length)return;const wasWon=won,active=document.activeElement;base=history.pop();won=false;selected=null;render();msg('Dernier déplacement annulé.');if(wasWon||active===$('next')||active===$('undo')&&$('undo').disabled)$('check').focus();}
 function start(i,focus=false){index=i;base=R.fresh(level());selected=null;history=[];won=false;$('level').value=String(index);mount();render();msg('Choisis un jeton, puis sa place.');if(focus)$('level').focus();}
 R.LEVELS.forEach((l,i)=>{const opt=make('option','',(i+1)+'. '+l.name);opt.value=String(i);$('level').append(opt);});
 $('level').addEventListener('change',()=>start(Number($('level').value),true));$('check').addEventListener('click',check);$('hint').addEventListener('click',hint);$('undo').addEventListener('click',undo);$('next').addEventListener('click',()=>{if(won&&index<R.LEVELS.length-1)start(index+1,true);});$('reset').addEventListener('click',()=>start(index,true));
 document.addEventListener('keydown',e=>{const t=e.target,tag=t?.tagName;if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey&&e.key.toLowerCase()==='z'&&history.length&&!['INPUT','SELECT','TEXTAREA','A','SUMMARY'].includes(tag)&&!t?.isContentEditable){e.preventDefault();undo();}});
 start(0);
})();
