(()=>{
 "use strict";
 const R=window.CollierRules,$=id=>document.getElementById(id);
 let i=0,state=R.fresh(R.LEVELS[0]),selected=null,history=[],finished=false,cells=[],edges=[],tokens=[];
 const level=()=>R.LEVELS[i];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const message=(v,outcome="playing")=>{$("info").textContent=v;$("info").dataset.outcome=outcome;};
 function mount(){
  const l=level();cells=[];edges=[];tokens=[];$("board").replaceChildren();$("pool").replaceChildren();
  l.sums.forEach((sum,j)=>{
   const row=make("div","link-row"),badge=make("span","position",String(j+1));
   const b=make("button","bead");b.type="button";b.dataset.slot=j;b.addEventListener("click",()=>place(j));cells.push(b);
   const edge=make("span","edge");edge.textContent="+";edges.push(edge);
   row.append(badge,b,edge);$("board").append(row);
  });
  l.tokens.filter(t=>t!==l.anchor).forEach(t=>{
   const b=make("button","token",String(t));b.type="button";b.dataset.token=t;b.addEventListener("click",()=>choose(t));tokens.push(b);$("pool").append(b);
  });
 }
 function render(){
  const l=level(),judgment=R.judge(l,state);
  cells.forEach((b,j)=>{b.textContent=state[j]===null?"?":String(state[j]);b.disabled=j===0||finished;b.dataset.empty=String(state[j]===null);b.setAttribute("aria-label","Place "+(j+1)+": "+(state[j]===null?"vide":state[j])+(j===0?", fixe":""));});
  edges.forEach((e,j)=>{const label=j===state.length-1?"retour à 1":"vers "+(j+2),status=judgment[j]===null?"à compléter":judgment[j]?"correct":"à revoir";e.dataset.match=String(judgment[j]);e.textContent="Somme "+l.sums[j]+" · "+label+" · "+status;});
  tokens.forEach(b=>{const t=Number(b.dataset.token),position=state.indexOf(t);b.disabled=finished;b.dataset.used=String(position>=0);b.setAttribute("aria-pressed",String(t===selected));b.setAttribute("aria-label","Perle "+t+(position>=0?", place "+(position+1):", libre"));});
  $("score").textContent=judgment.filter(Boolean).length+" / "+state.length;
  $("check").disabled=finished;$("hint").disabled=finished;$("undo").disabled=!history.length;$("next").hidden=!(finished&&i<R.LEVELS.length-1);
 }
 function choose(t){if(finished)return;selected=selected===t?null:t;render();message(selected===null?"Sélection annulée.":"Perle "+selected+" : choisis une place.");}
 function place(j){if(finished||j===0)return;const next=R.move(level(),state,j,selected);if(!next||next.every((v,k)=>v===state[k]))return;history.push(state);state=next;selected=null;render();message("Collier mis à jour.");}
 function check(){if(finished)return;if(!R.won(level(),state)){message(state.includes(null)?"Il reste des places à compléter.":"Vérifie les liens indiqués à revoir.","invalid");return;}
  finished=true;selected=null;render();message(i===R.LEVELS.length-1?"Bravo ! Tu as fermé le dernier collier.":"Bravo ! Toutes les sommes sont exactes.","won");($("next").hidden?$("reset"):$("next")).focus();}
 function hint(){if(finished)return;const h=R.hint(level(),state);message(h?"Indice : essaie la perle "+h.token+" à la place "+(h.slot+1)+".":"Toutes les perles sont en place : valide.");}
 function undo(){if(!history.length)return;state=history.pop();finished=false;selected=null;render();message("Dernier placement annulé.");if($("undo").disabled)$("check").focus();}
 function reset(j=i){i=j;state=R.fresh(level());selected=null;history=[];finished=false;$("level").value=String(i);mount();render();message("Choisis une perle, puis une place.");}
 R.LEVELS.forEach((l,j)=>{const o=make("option","",String(j+1)+". "+l.name);o.value=String(j);$("level").append(o);});
 $("level").addEventListener("change",()=>{const j=Number($("level").value);if(Number.isInteger(j)&&j>=0&&j<R.LEVELS.length)reset(j);});
 $("check").addEventListener("click",check);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);$("reset").addEventListener("click",()=>reset());
 $("next").addEventListener("click",()=>{if(finished&&i<R.LEVELS.length-1){reset(i+1);$("level").focus();}});
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}});
 reset(0);
})();
