(()=>{
 "use strict";
 const R=window.EmpreintesRules,$=id=>document.getElementById(id);
 let index=0,phase="study",state=[],history=[],reviews=0,hints=0,cells=[];
 const level=()=>R.LEVELS[index];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 function message(v,outcome="playing"){text($("info"),v);$("info").dataset.outcome=outcome;}
 function cellLabel(i){return "Ligne "+(Math.floor(i/level().n)+1)+", colonne "+(i%level().n+1);}
 function mount(){
  const n=level().n;cells=[];$("board").replaceChildren();$("board").dataset.size=n;
  for(let i=0;i<n*n;i++){
   const e=make(phase==="study"?"div":"button","cell");e.dataset.cell=i;
   if(phase==="study")e.setAttribute("role","img");
   else{e.type="button";e.addEventListener("click",()=>act(i));}
   $("board").append(e);cells.push(e);
  }
 }
 function render(){
  const visual=phase==="study"?level().pattern:state;
  cells.forEach((e,i)=>{
   const marked=visual[i]===1;e.dataset.marked=String(marked);text(e,marked?"●":"○");
   e.setAttribute("aria-label",cellLabel(i)+", "+(marked?"marquée":"vide"));
   if(phase!=="study"){e.setAttribute("aria-pressed",String(marked));e.disabled=phase==="won";}
  });
  text($("board-title"),phase==="study"?"Empreinte à observer":"Empreinte reconstruite");
  text($("board-help"),phase==="study"?"● = marquée, ○ = vide.":"Touche une case pour la marquer ou la vider.");
  text($("score"),"Revues "+reviews+" · indices "+hints);
  text($("primary"),phase==="study"?"Masquer et reconstruire":phase==="playing"?"Valider l'empreinte":index<R.LEVELS.length-1?"Niveau suivant":"Rejouer");
  $("review").disabled=phase!=="playing";$("hint").disabled=phase!=="playing";$("undo").disabled=phase!=="playing"||!history.length;
 }
 function act(i){if(phase!=="playing")return;const next=R.toggle(level(),state,i);if(!next)return;history.push(state);state=next;render();message(cellLabel(i)+(state[i]?" marquée.":" vidée."));}
 function primary(){
  if(phase==="study"){phase="playing";mount();render();message("Reconstruis le motif après la transformation indiquée.");cells[0].focus();return;}
  if(phase==="won"){reset(index<R.LEVELS.length-1?index+1:index);$("level").focus();return;}
  const s=R.evaluate(level(),state);
  if(s.won){phase="won";render();message(index===R.LEVELS.length-1?"Toutes les empreintes sont parfaites !":"Empreinte parfaite, bravo !","won");$("primary").focus();}
  else message(s.count+" case"+(s.count>1?"s différentes.":" différente."),"invalid");
 }
 function review(){
  if(phase!=="playing")return;reviews++;phase="study";mount();render();message("Observe encore le modèle. Ta reconstruction sera conservée.");$("primary").focus();
 }
 function hint(){
  if(phase!=="playing")return;const h=R.hint(level(),state);
  if(!h){message("Toutes les cases correspondent. Valide l'empreinte.");return;}
  hints++;render();message("Indice : "+cellLabel(h.index)+(h.value?" doit être marquée.":" doit être vide."));
 }
 function undo(){if(phase!=="playing"||!history.length)return;state=history.pop();render();message("Dernier changement annulé.");if($("undo").disabled)cells[0].focus();}
 function reset(i=index){index=i;phase="study";state=R.fresh(level());history=[];reviews=0;hints=0;$("level").value=String(index);text($("instruction"),R.instructions(level()));mount();render();message("Observe le motif original, puis masque-le.");}
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);$("level").append(o);});
 $("level").addEventListener("change",()=>{const i=Number($("level").value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("primary").addEventListener("click",primary);$("review").addEventListener("click",review);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);$("reset").addEventListener("click",()=>reset());
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
  if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&phase==="playing"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
