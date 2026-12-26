"use strict";
(()=>{
const R=window.BalancierRules,$=id=>document.getElementById(id);
let state=R.create(),paused=false;
const actions=[[-1,"left","previewLeft"],[0,"hold","previewHold"],[1,"right","previewRight"]];
function signed(n){return n>0?"+"+n:String(n);}
function render(animate=true){
 const machine=$("machine");if(!animate)machine.classList.add("instant");
 const c=R.courses[state.course],ended=state.status!=="playing",next=ended?Math.max(0,state.tick-1):Math.min(state.tick,c.loads.length-1),load=c.loads[next],gate=!ended&&c.gates.includes(next);
 $("course").value=String(state.course);$("description").textContent=c.description;
 $("progress").textContent=state.tick+" / "+c.loads.length;$("stress").textContent=state.stress+" / "+c.limit;$("angle").textContent=signed(state.angle)+"°";$("velocity").textContent="Rotation "+signed(state.velocity)+"°";
 $("beam").style.transform="rotate("+state.angle+"deg)";$("weight").style.transform="translateX("+(300+state.weight*45)+"px)";$("cargo").style.transform="translateX("+(300+load*28)+"px)";
 $("loadLabel").textContent=ended?"Dernière charge":"Charge suivante";$("load").textContent=signed(load)+" N";$("weightText").textContent=signed(state.weight);
 $("visualDesc").textContent="Inclinaison "+signed(state.angle)+" degrés, vitesse "+signed(state.velocity)+", contrepoids "+signed(state.weight)+".";
 $("gateLabel").textContent=ended?"FIN":gate?"CONTRÔLE":"TRANSFERT";
 $("timeline").replaceChildren(...c.loads.map((_,i)=>{const s=document.createElement("span");s.className=(c.gates.includes(i)?"gate ":"")+(i<state.tick?"done":"");s.setAttribute("role","img");s.setAttribute("aria-label","Étape "+(i+1)+(c.gates.includes(i)?", contrôle":"")+(i<state.tick?", terminée":""));if(i===state.tick&&!ended)s.setAttribute("aria-current","step");return s;}));
 const doomed=!ended&&!paused&&!R.canFinish(state);
 $("cue").textContent=ended?"Mission terminée.":paused?"Partie en pause.":doomed?"Cette position ne permet plus de finir. Recommence pour trouver une autre trajectoire.":gate?"Contrôle : inclinaison et vitesse de rotation entre −3 et +3.":"Anticipe la prochaine charge et limite les oscillations.";
 $("cue").classList.toggle("danger",doomed);
 for(const [a,id,p] of actions){$(id).disabled=paused||ended;const s=R.step(state,a);const button=$(id),loss=s.status==="lost";button.classList.toggle("danger",!ended&&loss);
 $(p).textContent=ended?"":signed(s.angle)+"° · Rotation "+signed(s.velocity)+"° · Secousses "+s.stress+"/"+c.limit+(loss?" · Échec":"");}
 $("pause").disabled=ended;$("pause").textContent=paused?"Reprendre":"Pause";
 $("result").hidden=!ended;$("next").hidden=state.status!=="won"||state.course===R.courses.length-1;
 if(ended){$("resultTitle").textContent=state.status==="won"?"Victoire !":"Mission perdue";$("resultText").textContent=state.reason+" Étapes stables : "+state.quality+" / "+c.loads.length+".";}
 $("status").textContent=ended?$("resultTitle").textContent+" "+state.reason:paused?"Pause.":"Étape "+(state.tick+1)+". Inclinaison "+signed(state.angle)+"°. Rotation "+signed(state.velocity)+"°. Secousses "+state.stress+" sur "+c.limit+". "+(doomed?"Trajectoire impossible, recommence.":gate?"Contrôle.":"");
 if(!animate){void machine.getBoundingClientRect();machine.classList.remove("instant");}
}
function move(a){if(paused||state.status!=="playing")return;state=R.step(state,a);render();if(state.status!=="playing")($("next").hidden?$("retry"):$("next")).focus();}
function reset(course=state.course){state=R.create(course);paused=false;render(false);}
function pause(){if(state.status==="playing"){paused=!paused;render();}}
for(let i=-4;i<=4;i++){const tick=document.createElementNS("http://www.w3.org/2000/svg","path");tick.setAttribute("d","M"+(300+i*45)+" 142v12");tick.setAttribute("stroke","#e0e9df");$("ticks").append(tick);}
for(const [a,id] of actions)$(id).addEventListener("click",()=>move(a));
$("course").addEventListener("change",()=>reset(Number($("course").value)));$("reset").addEventListener("click",()=>reset());$("retry").addEventListener("click",()=>{reset();$("hold").focus();}); $("next").addEventListener("click",()=>{if(state.status==="won"&&state.course<R.courses.length-1){reset(state.course+1);$("hold").focus();}});$("pause").addEventListener("click",pause);
document.addEventListener("keydown",event=>{if(event.repeat||event.shiftKey||event.altKey||event.metaKey||event.ctrlKey||event.target.closest?.("select,input,textarea,[contenteditable]"))return;const key=event.key;if(key==="Escape"){event.preventDefault();pause();}else if(key==="ArrowLeft"||key==="ArrowRight"||(key==="Enter"&&!["BUTTON","SUMMARY"].includes(event.target.tagName))){event.preventDefault();move(key==="ArrowLeft"?-1:key==="ArrowRight"?1:0);}});
document.addEventListener("visibilitychange",()=>{if(document.hidden&&state.status==="playing"&&!paused){paused=true;render();}});
render(false);
})();
