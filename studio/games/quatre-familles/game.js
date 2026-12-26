"use strict";
const api = window.QuatreFamilles;
const el = id => document.getElementById(id);
let state = api.start();
let buttons = [];
let revealed = false;

function focusWord() {
  const button = buttons.find(item => !item.button.hidden && !item.button.disabled);
  if (button) button.button.focus({preventScroll:true});
}

function familyCard(groupIndex, solution = false) {
  const group = api.puzzles[state.index].groups[groupIndex];
  const box = document.createElement("div");
  box.className = "family g" + groupIndex + (solution ? " solution" : "");
  box.dataset.family = groupIndex;
  const title = document.createElement("strong");
  title.textContent = group.theme;
  const list = document.createElement("small");
  list.textContent = group.words.join(" · ");
  if (solution) {
    const label = document.createElement("span");
    label.className = "solution-label";
    label.textContent = "Solution restante";
    box.append(label);
  }
  box.append(title, list);
  return box;
}

function build() {
  const puzzle = api.puzzles[state.index];
  el("found").replaceChildren();
  el("solutions").replaceChildren();
  el("grid").replaceChildren();
  buttons = api.words(puzzle,state.order).map(word => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "word" + (word.length>8?" long-word":"");
    button.dataset.word = word;
    const label = document.createElement("span");
    label.className = "word-text";
    label.textContent = word;
    const marker = document.createElement("span");
    marker.className = "selection-mark";
    marker.setAttribute("aria-hidden","true");
    button.append(label,marker);
    button.addEventListener("click",()=>toggle(word));
    el("grid").append(button);
    return {word,button,marker};
  });
}

function toggle(word) {
  const outcome = api.toggle(state,word);
  if(outcome.reason==="full"){
    draw("Quatre mots déjà sélectionnés. Valide ou retire-en un.");
    return;
  }
  if(outcome.reason==="refused")return;
  state=outcome.state;
  draw(state.selected.length===4?"Quatre mots choisis. Valide la famille quand tu es prêt.":"Sélection : "+(state.selected.join(", ")||"aucun mot")+".");
}

function draw(message = "") {
  el("left").textContent=state.errors;
  el("error-progress").value=state.errors;
  el("families-count").textContent=state.found.length+" / 4";
  el("selection-count").textContent=state.selected.length+" / 4";
  el("goal").textContent=state.found.length+" famille"+(state.found.length===1?"":"s")+" trouvée"+(state.found.length===1?"":"s")+" ; "+state.selected.length+" mot"+(state.selected.length===1?"":"s")+" sélectionné"+(state.selected.length===1?"":"s")+".";
  state.found.forEach(g=>{
    if(!el("found").querySelector('[data-family="'+g+'"]'))el("found").append(familyCard(g));
  });
  buttons.forEach(({word,button,marker})=>{
    const found=state.found.includes(api.groupOf(state,word));
    const selected=state.selected.includes(word);
    button.hidden=found;
    button.classList.toggle("selected",selected);
    button.setAttribute("aria-pressed",String(selected));
    button.setAttribute("aria-label",word+(selected?", sélectionné, retirer":", sélectionner"));
    button.disabled=state.status!=="playing"||found;
    marker.textContent=selected?String(state.selected.indexOf(word)+1):"";
  });
  el("grid").hidden=state.status==="won"||revealed;
  el("undo").disabled=state.status!=="playing"||!state.history.length;
  el("submit").disabled=state.status!=="playing";
  el("next").hidden=state.status!=="won"||state.index===api.puzzles.length-1;
  el("reveal").hidden=state.status!=="lost"||revealed;
  el("solutions").hidden=!revealed;
  el("result").dataset.state=state.status;
  el("info").textContent=state.status==="won"
    ?"Les quatre familles sont retrouvées !"
    :state.status==="lost"
      ?revealed?"Voici les familles qui restaient à trouver.":"Quatre erreurs. Recommence la grille ou regarde les solutions."
      :message||"Sélectionne quatre mots qui partagent un thème.";
}

function reset(index=state.index,focus=false) {
  state=api.start(index);
  revealed=false;
  el("level").value=String(index);
  build();
  draw();
  if(focus)focusWord();
}
function undo() {
  const previous=api.undo(state);
  if(previous===state)return;
  state=previous;
  draw("Dernière sélection annulée.");
  if(el("undo").disabled&&document.activeElement===el("undo"))focusWord();
}

api.puzzles.forEach((puzzle,i)=>el("level").add(new Option((i+1)+" / "+api.puzzles.length,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset(state.index,true));
el("undo").addEventListener("click",undo);
el("submit").addEventListener("click",()=>{
  const outcome=api.submit(state);
  state=outcome.state;
  if(outcome.reason==="incomplete")draw("Sélectionne exactement quatre mots avant de valider.");
  else if(outcome.reason==="repeated")draw("Ces quatre mots ont déjà été essayés. Change au moins un mot.");
  else if(outcome.reason==="found")draw("Famille trouvée : "+api.puzzles[state.index].groups[outcome.group].theme+" !");
  else if(outcome.reason==="one-away")draw("À un mot près : trois des quatre mots partagent un thème. Erreurs restantes : "+state.errors+".");
  else if(outcome.reason==="wrong")draw("Ces mots ne forment pas une famille. Erreurs restantes : "+state.errors+".");
  else return;
  if(state.status!=="playing")(el("next").hidden?el("reset"):el("next")).focus({preventScroll:true});
  else if(["found","wrong","one-away"].includes(outcome.reason))focusWord();
});
el("next").addEventListener("click",()=>{
  if(state.status==="won"&&state.index<api.puzzles.length-1)reset(state.index+1,true);
});
el("reveal").addEventListener("click",()=>{
  if(state.status!=="lost"||revealed)return;
  revealed=true;
  api.puzzles[state.index].groups.forEach((_,g)=>{
    if(!state.found.includes(g))el("solutions").append(familyCard(g,true));
  });
  draw();
  el("solutions").focus({preventScroll:true});
});
document.addEventListener("keydown",event=>{
  if(event.repeat||event.target.closest("input,textarea,select,[contenteditable=true]"))return;
  if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){
    event.preventDefault();
    undo();
  }
});
reset();
