"use strict";
const api=window.Defile,el=id=>document.getElementById(id);
let state=api.start(),lastFaults=[],recent=null;
const NS="http://www.w3.org/2000/svg";
function svg(name,attrs={}){const e=document.createElementNS(NS,name);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e;}
function avatar(person){
 const index=api.levels[state.index].people.indexOf(person),pic=svg("svg",{viewBox:"0 0 42 42","aria-hidden":"true",class:"avatar avatar"+index});
 pic.append(svg("circle",{cx:21,cy:21,r:20,class:"medallion"}),svg("circle",{cx:21,cy:13,r:7,class:"head"}),svg("path",{d:"M9 35v-4c0-7 5-11 12-11s12 4 12 11v4Z",class:"coat"}),svg("path",{d:"M17 25l4 4 4-4M21 29v6",class:"trim"}));return pic;
}
function makeButton(person,position=null){
 const filled=Boolean(person),slot=position!==null,b=document.createElement("button");b.type="button";b.className=slot?"slot"+(filled?" filled":"")+(filled&&person===recent?" arrived":""):"person";
 if(slot){const no=document.createElement("span");no.className="number";no.textContent=position+1;b.append(no);}
 if(filled)b.append(avatar(person));
 const name=document.createElement("span");name.className="name";name.textContent=person||"Libre";b.append(name);
 const key=slot?"slot-"+position:"bank-"+person;
 b.dataset.focusKey=key;if(filled)b.dataset.person=person;if(slot)b.dataset.position=position;
 b.setAttribute("aria-label",slot?(filled?"Position "+(position+1)+" : "+person+". Retirer.":"Position "+(position+1)+", libre."):"Placer "+person+" en position "+(state.order.length+1));
 b.disabled=state.status!=="playing"||slot&&!filled;
 if(filled)b.addEventListener("click",()=>slot?remove(position,person):place(person));
 return b;
}
function focusKey(key){if(!key)return;const node=[...document.querySelectorAll("[data-focus-key]")].find(b=>b.dataset.focusKey===key);if(node&&!node.disabled)node.focus();}
function draw(message="",focus=null){
 const old=document.activeElement?.dataset?.focusKey,level=api.levels[state.index],playing=state.status==="playing";
 el("left").textContent=state.attempts;el("goal").textContent=state.order.length+" / "+level.people.length+" placés · "+level.clues.length+" indices";
 const clues=el("clues");clues.replaceChildren();
 level.clues.forEach((clue,i)=>{
  const li=document.createElement("li");li.className=lastFaults.includes(i)?"fault":"";li.textContent=api.clueText(clue);
  if(lastFaults.includes(i)){const badge=document.createElement("span");badge.className="fault-label";badge.textContent="À revoir";li.append(badge);}
  clues.append(li);
 });
 const order=el("order");order.replaceChildren();level.people.forEach((_,i)=>order.append(makeButton(state.order[i],i)));
 const bank=el("bank");bank.replaceChildren();level.people.filter(person=>!state.order.includes(person)).forEach(person=>bank.append(makeButton(person)));
 if(!bank.children.length){const done=document.createElement("p");done.className="bank-done";done.textContent="Tout le monde est placé.";bank.append(done);}
 el("undo").disabled=!playing||!state.history.length;el("validate").disabled=!playing;el("next").hidden=state.status!=="won"||state.index===api.levels.length-1;
 el("result").dataset.state=state.status;
 el("info").textContent=state.status==="won"?"Victoire ! Le cortège respecte tous les indices.":state.status==="lost"?"Défilé perdu : trois validations ratées. Recommence pour réessayer.":message||"Lis les indices, puis place les participants un à un.";
 if(focus==="validate")el("validate").focus();else focusKey(focus||old);recent=null;
}
function remove(position,person){
 const outcome=api.remove(state,position);
 if(outcome.reason==="removed"){state=outcome.state;lastFaults=[];draw(person+" retiré du cortège.","bank-"+person);}
}
function place(person){
 const outcome=api.place(state,person);
 if(outcome.reason!=="placed")return;
 state=outcome.state;lastFaults=[];recent=person;
 const level=api.levels[state.index],remaining=level.people.filter(p=>!state.order.includes(p));
 draw(remaining.length?person+" placé en position "+state.order.length+".":"Cortège complet : valide quand tu es prêt.",remaining.length?"bank-"+remaining[0]:"validate");
}
function reset(index=state.index){state=api.start(index);lastFaults=[];el("level").value=String(index);draw();}
function undo(){
 const next=api.undo(state);if(next===state)return;
 const removed=state.order.find(p=>!next.order.includes(p)),restored=next.order.find(p=>!state.order.includes(p));
 state=next;lastFaults=[];draw("Dernier geste annulé.",removed?"bank-"+removed:restored?"slot-"+state.order.indexOf(restored):null);
}
api.levels.forEach((level,i)=>el("level").add(new Option((i+1)+" · "+level.name,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("undo").addEventListener("click",undo);
el("validate").addEventListener("click",()=>{
 const outcome=api.validate(state);state=outcome.state;
 if(outcome.reason==="incomplete"){lastFaults=[];draw("Il reste des participants en attente. Aucun essai consommé.");return;}
 if(outcome.reason==="fault"){lastFaults=outcome.faults;el("cluePanel").open=true;draw(lastFaults.length+" indice(s) à revoir. Validations restantes : "+state.attempts+".");}
 else{lastFaults=[];draw();}
 if(state.status!=="playing")(el("next").hidden?el("reset"):el("next")).focus();
});
el("next").addEventListener("click",()=>{if(state.status==="won"&&state.index<api.levels.length-1){reset(state.index+1);el("level").focus();}});
document.addEventListener("keydown",event=>{
 if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&!event.repeat&&event.key.toLowerCase()==="z"&&!event.target.closest("input,textarea,select,[contenteditable]")){
  event.preventDefault();undo();
 }
});
reset();
