"use strict";
const api=window.Archivistes;
const el=id=>document.getElementById(id);
let state=api.start();
let shownCase=-1;
const personButtons={};
for(const [container,field] of [["culprits","culprit"],["liars","liar"]]){
  personButtons[field]=api.people.map((name,person)=>{
    const button=document.createElement("button");
    button.type="button";button.className="person";button.textContent=name;
    button.setAttribute("aria-label","Choisir "+name+(field==="culprit"?" comme personne ayant pris la clé":" comme personne qui ment"));
    button.addEventListener("click",()=>{
      const outcome=api.choose(state,field,person);
      if(outcome.reason==="chosen"){state=outcome.state;draw();}
    });
    el(container).append(button);return button;
  });
}
function displayClaims(affair){
  const claims=el("claims");claims.replaceChildren();
  affair.claims.forEach((claim,speaker)=>{
    const item=document.createElement("li"), who=document.createElement("strong"), quote=document.createElement("span");
    who.textContent=api.people[speaker];quote.textContent="« "+api.claimText(claim)+" »";
    item.append(who,quote);claims.append(item);
  });
  shownCase=state.index;
}
function draw(message="",animate=true){
  const board=document.querySelector(".fieldboard");
  if(!animate)board.classList.add("instant");
  const affair=api.cases[state.index],playing=state.status==="playing";
  el("left").textContent=state.attempts;el("file-title").textContent=affair.title;
  if(shownCase!==state.index)displayClaims(affair);
  [...el("claims").children].forEach((item,i)=>{
    const old=item.querySelector(".verdict");
    if(state.status==="won"){
      if(!old){const verdict=document.createElement("small");verdict.className="verdict";verdict.textContent=i===affair.liar?"Fausse":"Vraie";item.append(verdict);}
      item.dataset.verdict=i===affair.liar?"false":"true";
    }else{old?.remove();delete item.dataset.verdict;}
  });
  for(const field of ["culprit","liar"]){
    personButtons[field].forEach((button,person)=>{
      const selected=state[field]===person;
      button.classList.toggle("selected",selected);
      button.setAttribute("aria-pressed",String(selected));button.disabled=!playing;
    });
  }
  el("rejected-panel").hidden=!state.rejected.length;
  el("rejected").replaceChildren(...state.rejected.map(pair=>{
    const item=document.createElement("li");
    item.textContent=api.people[pair.culprit]+" a pris la clé · "+api.people[pair.liar]+" ment";
    return item;
  }));
  el("undo").disabled=!playing||!state.history.length;
  const complete=state.culprit!==null&&state.liar!==null,duplicate=api.alreadyRejected(state);
  el("accuse").disabled=!playing||!complete||duplicate;
  el("accuse").hidden=!playing;
  el("next").hidden=state.status!=="won"||state.index===api.cases.length-1;
  el("result").dataset.state=state.status;
  el("info").textContent=state.status==="won"?
    "Affaire résolue ! "+api.people[affair.culprit]+" avait pris la clé, et "+api.people[affair.liar]+" mentait.":
    state.status==="lost"?"Trois accusations incorrectes : le coffre reste fermé. Recommence pour réessayer.":
    message||(duplicate?"Cette accusation a déjà été écartée. Change un des deux noms. "+
      state.attempts+" essai"+(state.attempts===1?"":"s")+" restant"+(state.attempts===1?"":"s")+".":
    (complete?"Tu accuses "+api.people[state.culprit]+" d’avoir pris la clé, et "+api.people[state.liar]+" de mentir.":
      "Lis les cinq déclarations, puis désigne un nom dans chaque rangée."));
  if(!animate){void board.offsetWidth;board.classList.remove("instant");}
}
function reset(index=state.index){
  state=api.start(index);el("level").value=String(index);draw("",false);
}
function undo(){
  const previous=state;state=api.undo(state);
  if(state===previous)return;
  draw("Dernier choix annulé. Les essais utilisés restent décomptés.");
  if(el("undo").disabled)el("reset").focus();
}
api.cases.forEach((affair,i)=>el("level").add(new Option((i+1)+" · "+affair.title,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("undo").addEventListener("click",undo);
el("accuse").addEventListener("click",()=>{
  const outcome=api.accuse(state);state=outcome.state;
  if(outcome.reason==="incomplete")draw("Désigne d’abord un nom dans chaque rangée.");
  else if(outcome.reason==="wrong")draw("Accusation incorrecte : au moins un des deux choix est faux. Change un nom. Essais restants : "+state.attempts+".");
  else draw();
  if(state.status!=="playing")(el("next").hidden?el("reset"):el("next")).focus();
  else if(el("accuse").disabled)personButtons.culprit[state.culprit??0].focus();
});
el("next").addEventListener("click",()=>{
  if(state.status==="won"&&state.index<api.cases.length-1){reset(state.index+1);el("level").focus();}
});
document.addEventListener("keydown",event=>{
  if(event.repeat){if(event.key==="Enter"||event.key===" ")event.preventDefault();return;}
  if(event.altKey||event.shiftKey||event.target.closest?.("input,textarea,select,[contenteditable]"))return;
  if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){event.preventDefault();undo();}
});
reset();
