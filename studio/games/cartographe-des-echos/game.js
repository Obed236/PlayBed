(function(){
"use strict";
const R=window.Echos,$=id=>document.getElementById(id);
const board=$("board"),level=$("level"),remaining=$("remaining"),marked=$("marked"),possible=$("possible"),status=$("status"),result=$("result"),outcome=$("outcome"),validate=$("validate"),hint=$("hint"),undo=$("undo"),reset=$("reset"),next=$("next");
let state=R.start(0),history=[],focusCell=0,cells=[],suggested=-1;
const l=()=>R.LEVELS[state.level];
const coord=p=>String.fromCharCode(65+p%l().size)+(Math.floor(p/l().size)+1);
const notes={
 scan:"Écho relevé. Compare les distances.",already:"Cet écho est déjà ouvert. Aucune sonde dépensée.",budget:"Plus de sonde. Annule un geste si nécessaire.",
 mark:"Hypothèse marquée.",unmark:"Hypothèse retirée.",full:"Retire une hypothèse avant d’en marquer une autre.",
 ambiguous:"Il reste plusieurs combinaisons. Compare les échos.",incomplete:"Marque toutes les balises avant de valider.",
 won:"Carte exacte. Toutes les balises sont localisées.",lost:"Les balises marquées ne correspondent pas aux échos.",invalid:"Case indisponible."
};
function focusAt(p){
 focusCell=p;
 cells.forEach((b,i)=>b.tabIndex=i===p?0:-1);
 if(state.status==="playing")cells[p].focus();
}
function build(){
 board.dataset.size=String(l().size);
 board.replaceChildren();
 cells=Array.from({length:l().size*l().size},(_,p)=>{
  const b=document.createElement("button"),strong=document.createElement("strong"),small=document.createElement("small");
  b.type="button";b.className="cell";b.dataset.cell=String(p);
  b.append(strong,small);
  b.addEventListener("click",()=>{focusCell=p;choose(p);});
  b.addEventListener("focus",()=>{focusCell=p;cells.forEach((x,i)=>x.tabIndex=i===p?0:-1);});
  b.addEventListener("keydown",event=>{
   const n=l().size;let moved=p;
   if(event.key==="ArrowLeft"&&p%n>0)moved=p-1;
   else if(event.key==="ArrowRight"&&p%n<n-1)moved=p+1;
   else if(event.key==="ArrowUp"&&p>=n)moved=p-n;
   else if(event.key==="ArrowDown"&&p<n*(n-1))moved=p+n;
   else if(event.key==="Home")moved=0;
   else if(event.key==="End")moved=n*n-1;
   else if(!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(event.key))return;
   event.preventDefault();focusAt(moved);
  });
  board.append(b);return b;
 });
}
function render(message){
 const map=l(),isLive=state.status==="playing",compatible=R.candidates(state);
 cells.forEach((b,p)=>{
  const station=map.stations.indexOf(p),isStation=station!==-1,open=state.scanned.includes(p),isMarked=state.marks.includes(p);
  b.dataset.kind=isStation?"station":"free";b.dataset.open=open?"yes":"no";b.dataset.mark=isMarked?"yes":"no";b.dataset.hint=suggested===p?"yes":"no";
  const values=open?R.distances(map.size,p,map.target):[];
  b.children[0].textContent=isStation?"S"+(station+1):isMarked?"B":"•";
  b.children[1].textContent=isStation?(open?values.join("·"):"?"):coord(p);
  b.setAttribute("aria-label",isStation?coord(p)+", station "+(station+1)+", "+(open?"échos "+values.join(", "):"fermée, sonder"):coord(p)+", "+(isMarked?"balise supposée":"case libre"));
  if(!isStation)b.setAttribute("aria-pressed",String(isMarked));else b.removeAttribute("aria-pressed");
  b.disabled=!isLive;b.tabIndex=isLive&&p===focusCell?0:-1;
 });
 remaining.textContent=R.remaining(state)+" / "+map.budget;
 marked.textContent=state.marks.length+" / "+map.count;
 possible.textContent=String(compatible.length);
 validate.disabled=!isLive||compatible.length!==1||state.marks.length!==map.count;
 hint.disabled=!isLive;undo.disabled=history.length===0;next.disabled=state.status!=="won"||state.level===R.LEVELS.length-1;
 result.dataset.state=state.status;
 status.textContent=message;
 outcome.textContent=state.status==="won"?(state.level===R.LEVELS.length-1?"Bravo, dernière carte résolue !":"Carte réussie ! Passe à la suivante."):state.status==="lost"?"Carte perdue. Annule le dernier geste ou recommence.":"Fais converger les échos, puis valide tes balises.";
}
function act(action){
 if(state.status!=="playing")return;
 const prev=state;const resultAction=action();
 if(resultAction.changed){history.push({state:prev,focusCell});state=resultAction.state;suggested=-1;}
 let message=notes[resultAction.reason]||"";
 if(state.status==="lost"&&resultAction.reason==="ambiguous")message="Sondes épuisées : plusieurs combinaisons restent possibles.";
 render(message);
 if(state.status!=="playing")(state.status==="won"&&!next.disabled?next:reset).focus();
}
function choose(p){act(()=>R.cell(state,p));}
function initialize(index,moveFocus){
 state=R.start(index);history=[];focusCell=0;suggested=-1;level.value=String(index);build();
 render("Écho initial ouvert. Choisis une station ou marque une hypothèse.");
 if(moveFocus)focusAt(0);
}
for(const [i,map] of R.LEVELS.entries()){const option=document.createElement("option");option.value=String(i);option.textContent=(i+1)+" · "+map.name;level.append(option);}
level.addEventListener("change",()=>{const value=Number(level.value);if(Number.isInteger(value)&&R.LEVELS[value])initialize(value,false);});
validate.addEventListener("click",()=>act(()=>R.validate(state)));
hint.addEventListener("click",()=>{
 if(state.status!=="playing")return;
 const h=R.hint(state);if(!h)return;suggested=h.cell??-1;
 const message=h.type==="scan"?"Indice : sonde la station "+coord(h.cell)+".":h.type==="mark"?"Indice : essaie la case "+coord(h.cell)+".":h.type==="unmark"?"Indice : retire la marque "+coord(h.cell)+".":h.type==="validate"?"Indice : la carte est prête à être validée.":"Indice : annule une sonde pour changer de piste.";
 render(message);
});
undo.addEventListener("click",()=>{
 if(!history.length)return;const previous=history.pop();state=previous.state;focusCell=previous.focusCell;suggested=-1;render("Dernier geste annulé.");focusAt(focusCell);
});
reset.addEventListener("click",()=>initialize(state.level,true));
next.addEventListener("click",()=>{if(state.status==="won"&&state.level+1<R.LEVELS.length)initialize(state.level+1,true);});
initialize(0,false);
})();
