"use strict";
const api=window.Motifs;
const el=id=>document.getElementById(id);
let state=api.start();
let buttons=[];

function focusChoice(){
  const item=buttons.find(item=>!item.button.disabled);
  if(item)item.button.focus({preventScroll:true});
}

function build(){
  const round=api.rounds[state.index];
  el("pattern").replaceChildren();
  round.pattern.forEach((number,i)=>{
    const tile=document.createElement("span");
    tile.className="pattern-tile p"+number;
    tile.textContent=number;
    tile.setAttribute("aria-label","Position "+(i+1)+", chiffre "+number);
    el("pattern").append(tile);
  });
  el("options").replaceChildren();
  buttons=state.options.map((word,i)=>{
    const button=document.createElement("button");
    button.type="button";
    button.className="word";
    button.dataset.word=word;
    const key=document.createElement("small");
    key.className="word-key";
    key.textContent=i+1;
    key.setAttribute("aria-hidden","true");
    const label=document.createElement("strong");
    label.textContent=word;
    const note=document.createElement("span");
    note.className="word-note";
    button.append(key,label,note);
    button.addEventListener("click",()=>select(word));
    el("options").append(button);
    return {word,button,note};
  });
}

function select(word){
  const result=api.select(state,word);
  if(result.reason==="refused")return;
  state=result.state;
  draw(state.selected?"Mot proposé : « "+state.selected+" ». Valide quand tu es prêt.":"Sélection retirée.");
}

function draw(message=""){
  const round=api.rounds[state.index];
  const terminal=state.status!=="playing";
  el("left").textContent=state.attempts;
  el("try-progress").value=state.attempts;
  el("score").textContent=state.completed.length+" / "+api.rounds.length;
  el("goal").textContent=round.definition;
  el("hint-text").hidden=!state.hinted;
  el("hint-text").textContent=state.hinted?api.hintText(round):"";
  buttons.forEach(({word,button,note})=>{
    const wrong=state.wrong.includes(word),answer=terminal&&word===round.answer,selected=state.selected===word;
    button.classList.toggle("wrong",wrong);
    button.classList.toggle("answer",answer);
    button.classList.toggle("selected",selected);
    note.textContent=answer?"Solution":wrong?(api.matches(word,round.pattern)?"Autre définition":"Motif différent"):selected?"Choisi":"";
    button.setAttribute("aria-pressed",String(selected));
    button.setAttribute("aria-label",word+(note.textContent?", "+note.textContent:""));
    button.disabled=terminal||wrong;
  });
  el("undo").disabled=terminal||!state.history.length;
  el("hint").disabled=terminal||state.hinted;
  el("hint").textContent=state.hinted?"Indice utilisé":"Indice";
  el("validate").disabled=terminal;
  el("next").hidden=state.status!=="won"||state.index===api.rounds.length-1;
  el("new-series").hidden=state.completed.length!==api.rounds.length;
  el("result").dataset.state=state.status;
  el("pattern").dataset.state=state.status;
  el("info").textContent=state.status==="won"
    ?(state.completed.length===api.rounds.length?"Série complète ! ":"Exact ! ")+"« "+round.answer+" » répond à la définition et suit le motif "+round.pattern.join("-")+"."
    :state.status==="lost"
      ?"Trois essais ratés. Le mot était « "+round.answer+" ». Recommence la manche."
      :message||"Compare le motif et la définition, puis propose un mot.";
}

function reset(index=state.index,focus=false,series=false){
  state=series?api.start(index):api.resetRound(state,index);
  el("level").value=String(index);
  build();
  draw();
  if(focus)focusChoice();
}

function undo(){
  const previous=api.undo(state);
  if(previous===state)return;
  state=previous;
  draw("Dernière sélection annulée.");
  if(el("undo").disabled&&document.activeElement===el("undo"))focusChoice();
}

api.rounds.forEach((_,i)=>el("level").add(new Option((i+1)+" / "+api.rounds.length,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset(state.index,true));
el("undo").addEventListener("click",undo);
el("hint").addEventListener("click",()=>{
  const result=api.hint(state);
  if(result.reason==="refused")return;
  state=result.state;
  draw("Indice affiché. Il ne consomme aucun essai.");
  focusChoice();
});
el("validate").addEventListener("click",()=>{
  const proposed=state.selected;
  const result=api.submit(state);
  state=result.state;
  if(result.reason==="incomplete")draw("Choisis un mot avant de valider.");
  else if(result.reason==="wrong"){
    const round=api.rounds[state.index],fits=api.matches(proposed,round.pattern);
    draw("« "+proposed+" » "+(fits?"suit le motif, mais pas la définition.":"ne suit pas le motif : "+api.patternOf(proposed).join("-")+".")+" Essais restants : "+state.attempts+".");
  }else if(result.reason==="won")draw();
  else return;
  if(state.status!=="playing"){
    const target=!el("next").hidden?el("next"):!el("new-series").hidden?el("new-series"):el("reset");
    target.focus({preventScroll:true});
  }else if(result.reason==="wrong")focusChoice();
});
el("next").addEventListener("click",()=>{
  const next=api.next(state);
  if(next===state)return;
  state=next;
  el("level").value=String(state.index);
  build();draw();focusChoice();
});
el("new-series").addEventListener("click",()=>{
  if(state.completed.length===api.rounds.length)reset(0,true,true);
});
document.addEventListener("keydown",event=>{
  if(event.repeat||event.target.closest("input,textarea,select,[contenteditable=true]"))return;
  if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){
    event.preventDefault();undo();
  }else if(!event.ctrlKey&&!event.metaKey&&!event.altKey){
    const i=["1","2","3","4","5","6"].indexOf(event.key);
    if(i>=0&&buttons[i]){
      event.preventDefault();
      select(buttons[i].word);
    }
  }
});
el("level").value=String(state.index);
build();draw();
