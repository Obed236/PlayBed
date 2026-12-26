"use strict";
(()=>{
const R=window.Cadence,$=id=>document.getElementById(id);
let state=R.start(),paused=false,message="",pauseFocus;
const stationArt=[
 '<rect x="7" y="12" width="50" height="41" rx="6" fill="#dfbc86" stroke="#fff1d2" stroke-width="2"/><path d="M15 19h34M15 29h34M15 39h34M15 46h34" stroke="#876c48" stroke-width="3"/><path d="M26 7v9h12V7" stroke="#fff1d2" stroke-width="3" fill="none"/>',
 '<rect x="7" y="10" width="50" height="44" rx="6" fill="#8a9592" stroke="#e4eee6" stroke-width="2"/><rect x="13" y="24" width="38" height="24" rx="3" fill="#4a534f"/><path d="M25 42q-6-10 3-13-1 6 4 8 4-5 4-10 8 7 3 15Z" fill="#efb164"/><circle cx="18" cy="17" r="3" fill="#f3b97a"/><circle cx="28" cy="17" r="3" fill="#f3b97a"/>',
 '<ellipse cx="32" cy="37" rx="26" ry="15" fill="#f4e3bf" stroke="#c3a97b" stroke-width="2"/><ellipse cx="32" cy="35" rx="15" ry="8" fill="#be9d68"/><path d="M32 9v20M22 18h20" stroke="#f4dcaa" stroke-width="3" stroke-linecap="round"/>'
];
const recipeArt=[
 '<circle cx="32" cy="32" r="24" fill="#d89e53"/><path d="M39 12c-18 5-24 20-12 33 5 5 12 7 19 5-10 10-28 7-35-6-8-16 4-34 28-32Z" fill="#fff0b9"/>',
 '<circle cx="32" cy="32" r="24" fill="#3c82a0"/><path d="m13 43 23-25 13 13-27 21Z" fill="#b9e8ef"/><circle cx="43" cy="24" r="10" fill="#e1f4ee"/>',
 '<circle cx="32" cy="32" r="24" fill="#578e67"/><path d="M15 37q-4-10 7-14 3-11 13-8 9 2 9 11 13 1 11 12-1 7-10 7H25q-8 0-10-8Z" fill="#d7f0c6"/>',
 '<circle cx="32" cy="32" r="24" fill="#a44d51"/><path d="m32 9 8 15 15 8-15 8-8 15-8-15-15-8 15-8Z" fill="#ffe1ce"/>'
];
const art=(body,cls)=>'<svg viewBox="0 0 64 64" class="'+cls+'" aria-hidden="true">'+body+'</svg>';
function key(){return document.activeElement?.dataset?.order;}
function focus(i){if(i!==undefined){const b=[...document.querySelectorAll("button[data-order]")].find(x=>x.dataset.order===i);if(b&&!b.disabled)b.focus({preventScroll:true});}}
function text(name,value){const e=document.createElement(name);e.textContent=value;return e;}
function render(newlyServed=[]){
 const oldFocus=key(),m=R.missions[state.index],ended=state.status!=="playing",served=state.servedAt.filter(x=>x!==null).length;
 $("mission").value=String(state.index);$("description").textContent=m.description+" Durées en unités de jeu, pas de consignes de cuisson réelles.";
 $("tick").textContent=state.tick+" / "+Math.max(...m.orders.map(o=>o[2]));$("served").textContent=served+" / "+m.orders.length;$("busy").textContent=(state.running.filter(Boolean).length+state.planned.filter(x=>x!==null).length)+" / 3";
 $("stations").replaceChildren();
 for(let st=0;st<3;st++){
  const r=state.running[st],i=state.planned[st],box=document.createElement("article");box.className="station";box.dataset.station=st;box.dataset.state=r?"running":i!==null?"planned":"free";
  box.innerHTML=art(stationArt[st],"station-icon");box.append(text("h3",R.stations[st]));
  if(r){box.append(text("p","Commande "+(r.order+1)+" · "+r.left+" puls. restante"+(r.left===1?"":"s")));const progress=document.createElement("progress");progress.max=R.recipe(state,r.order).steps[state.progress[r.order]][1];progress.value=progress.max-r.left;progress.setAttribute("aria-label","Progression du poste "+R.stations[st]);box.append(progress);}
  else if(i!==null){box.append(text("p","Commande "+(i+1)+" planifiée"));const b=text("button","Annuler");b.type="button";b.disabled=paused||ended;b.setAttribute("aria-label","Annuler "+R.stations[st]);b.addEventListener("click",()=>cancel(st));box.append(b);}
  else box.append(text("p","Libre"));
  $("stations").append(box);
 }
 $("orders").replaceChildren();
 for(let i=0;i<m.orders.length;i++){
  const [rec,arrival,due]=m.orders[i],recipe=R.recipes[rec],completed=state.servedAt[i],running=state.running.find(r=>r?.order===i),ready=R.ready(state,i),planned=state.planned.includes(i),future=state.tick<arrival,late=state.late.includes(i);
  const card=document.createElement("article");card.className="ticket"+(newlyServed.includes(i)?" just-served":"");card.dataset.ticket=i;
  card.dataset.state=late?"late":completed!==null?"served":future?"waiting":due-state.tick<=2?"urgent":"active";
  const head=document.createElement("div");head.className="ticket-head";head.innerHTML=art(recipeArt[rec],"ticket-icon");const title=document.createElement("div");title.append(text("small","Commande "+(i+1)),text("h3",recipe.name));head.append(title);card.append(head);
  card.append(text("p",completed!==null?"Servie à la pulsation "+completed+" / "+due:late?"En retard · échéance "+due:future?"Arrivée "+arrival+" · échéance "+due:"Échéance "+due+" · "+(due-state.tick)+" puls. restante"+(due-state.tick===1?"":"s")));
  const tasks=document.createElement("div");tasks.className="tasks";tasks.setAttribute("aria-label","Étapes de la commande");
  recipe.steps.forEach(([station,duration],j)=>{
   const done=j<state.progress[i],active=running&&j===state.progress[i],queued=planned&&j===state.progress[i];
   const chip=text("span",R.stations[station]+" "+duration+(done?" · fait":active?" · "+running.left+" restante"+(running.left===1?"":"s"):queued?" · prévu":""));
   chip.className="task"+(done?" done":j===state.progress[i]&&!future?" current":"")+(active?" running":"");
   if(done)chip.setAttribute("aria-label",R.stations[station]+", terminée");
   else if(active)chip.setAttribute("aria-label",R.stations[station]+", en cours, "+running.left+" pulsation"+(running.left===1?"":"s")+" restante"+(running.left===1?"":"s"));
   else if(queued)chip.setAttribute("aria-label",R.stations[station]+", planifiée, "+duration+" pulsation"+(duration===1?"":"s"));
   else chip.setAttribute("aria-label",R.stations[station]+", "+duration+" pulsation"+(duration===1?"":"s"));
   tasks.append(chip);
  });card.append(tasks);
  const label=completed!==null?"Servie":late?"En retard":future?"En attente d'arrivée":running?"En cours : "+running.left+" puls.":planned?"Retirer la planification":ready?"Planifier : "+R.stations[ready.station]:"Poste occupé";
  const b=text("button",label);b.type="button";b.dataset.order=i;b.disabled=paused||ended||!ready;b.setAttribute("aria-label","Commande "+(i+1)+" : "+label);b.setAttribute("aria-pressed",String(planned));b.addEventListener("click",()=>schedule(i));card.append(b);$("orders").append(card);
 }
 const nextArrival=m.orders.find(o=>o[1]>state.tick);$("soon").textContent=nextArrival?"Prochaine arrivée "+nextArrival[1]:"Toutes arrivées";
 $("advance").disabled=$("advanceBottom").disabled=paused||ended;$("pause").disabled=ended;$("pause").textContent=paused?"Reprendre":"Pause";$("pause").setAttribute("aria-pressed",String(paused));
 $("advanceBottom").hidden=ended;$("result").hidden=!ended;$("result").dataset.state=state.status;$("next").hidden=state.status!=="won"||state.index===R.missions.length-1;
 if(ended){$("resultTitle").textContent=state.status==="won"?"Victoire !":"Service perdu";$("resultText").textContent=state.status==="won"?"Toutes les commandes sont servies à temps.":(state.late.length===1?"Commande en retard : ":"Commandes en retard : ")+state.late.map(i=>i+1).join(", ")+". Recommence le service.";}
 $("status").textContent=ended?$("resultTitle").textContent+" "+$("resultText").textContent:paused?"Service en pause.":message||"Planifie les étapes disponibles, puis avance d'une pulsation.";
 focus(oldFocus);
}
function schedule(i){
 if(paused||state.status!=="playing")return;
 const ready=R.ready(state,i),next=R.schedule(state,i);
 if(next===state){
   if(Number.isInteger(i)&&R.missions[state.index].orders[i])$("status").textContent="Commande "+(i+1)+" indisponible à cette pulsation. Le temps n’a pas avancé.";
   return;
 }
 const previous=state.planned[ready.station];state=next;
 message=state.planned.includes(i)
   ?"Commande "+(i+1)+" planifiée au poste de "+R.stations[ready.station].toLowerCase()+(previous!==null?" à la place de la commande "+(previous+1):"")+"."
   :"Commande "+(i+1)+" retirée du plan.";
 render();
}
function cancel(st){
 if(paused)return;
 const previous=state.planned[st],next=R.cancel(state,st);if(next===state)return;
 state=next;message="Plan retiré du poste "+R.stations[st].toLowerCase()+".";render();focus(String(previous));
}
function advance(){
 if(paused)return;
 const next=R.advance(state);if(next===state)return;
 const newlyServed=next.servedAt.map((x,i)=>x!==null&&state.servedAt[i]===null?i:null).filter(i=>i!==null);
 state=next;const n=newlyServed.length;
 message="Pulsation "+state.tick+(n?" : "+n+" commande"+(n===1?" servie.":"s servies."):".");
 render(newlyServed);
 if(state.status!=="playing")(state.status==="won"&&state.index<R.missions.length-1?$("next"):$("retry")).focus();
}
function reset(index=state.index){state=R.start(index);paused=false;pauseFocus=undefined;message="";render();}
function pause(){
 if(state.status!=="playing")return;
 if(!paused){pauseFocus=key();paused=true;render();$("pause").focus({preventScroll:true});}
 else{paused=false;render();focus(pauseFocus);pauseFocus=undefined;}
}
$("mission").addEventListener("change",()=>reset(Number($("mission").value)));$("reset").addEventListener("click",()=>reset());$("retry").addEventListener("click",()=>reset());$("next").addEventListener("click",()=>{if(state.status==="won"&&state.index<R.missions.length-1)reset(state.index+1);});$("pause").addEventListener("click",pause);$("advance").addEventListener("click",advance);$("advanceBottom").addEventListener("click",advance);
document.addEventListener("keydown",event=>{if(event.repeat||event.altKey||event.metaKey||event.ctrlKey||event.shiftKey)return;if(event.key==="Escape"){event.preventDefault();pause();}else if(!event.target.closest("select,input,textarea,[contenteditable]")&&/^[1-6]$/.test(event.key)){event.preventDefault();schedule(Number(event.key)-1);}});
document.addEventListener("visibilitychange",()=>{if(document.hidden&&state.status==="playing"&&!paused)pause();});
render();
})();
