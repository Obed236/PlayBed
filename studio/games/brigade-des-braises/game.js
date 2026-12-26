"use strict";
(()=>{
const R=window.BrigadeRules,$=id=>document.getElementById(id);
let state=R.create(),paused=false,focused=0;
const windNames={N:"Nord",E:"Est",S:"Sud",O:"Ouest"};
const art={
 ".":'<path d="M12 48l3-14 3 14m6 0 4-24 4 24m8 0 4-16 4 16" stroke="#bfd09e" stroke-width="2.5" stroke-linecap="round"/>',
 "#":'<path d="M7 43l9-21 17-8 19 14 4 22H7Z" fill="#9ea5a0" stroke="#e1e2d7" stroke-width="2"/><path d="M16 22l18 13 18-7M34 35l-4 15" stroke="#606963" stroke-width="2" fill="none"/>',
 "~":'<path d="M8 21Q20 12 32 21T56 21M8 32Q20 23 32 32T56 32M8 43Q20 34 32 43T56 43" stroke="#bce9ee" stroke-width="3" fill="none" stroke-linecap="round"/>',
 "M":'<path d="M11 28l21-18 21 18v23H11Z" fill="#f3d9ae" stroke="#d7a865" stroke-width="2"/><path d="M6 29l26-22 26 22" stroke="#d98460" stroke-width="6" stroke-linejoin="round" fill="none"/><rect x="28" y="34" width="13" height="17" rx="1" fill="#5a5945"/><rect x="15" y="32" width="9" height="9" rx="1" fill="#9bbfc5"/>',
 ash:'<path d="M10 48l10-17 13 9 10-17 10 25ZM16 23l8-5 8 8" stroke="#b6ae94" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
 flame:'<g class="fire"><path d="M32 6C36 19 47 20 48 31c2 15-7 24-17 24-14 0-23-9-21-22 1-7 6-14 13-19-2 9 0 13 4 15 5-7 3-15 5-23Z" fill="#ffb05f" stroke="#ffe0a2" stroke-width="2"/><path d="M31 29c2 8 11 11 8 19-2 7-13 9-17 0-3-7 6-12 9-19Z" fill="#ffe4a0"/></g>',
 wet:'<path d="M32 10C25 22 17 31 17 40a15 15 0 0030 0c0-9-8-18-15-30Z" fill="#9adaef" stroke="#e3f8ff" stroke-width="2" opacity=".8"/>'
};
function winds(m,n){return n<m.winds.length?[...m.winds[n]].map(x=>windNames[x]).join(" + "):"Fin";}
const tiles=Array.from({length:25},(_,i)=>{const b=document.createElement("button");b.type="button";b.className="tile";b.dataset.cell=i;b.addEventListener("click",()=>act(i));b.addEventListener("focus",()=>setFocus(i,false));b.addEventListener("keydown",event=>{const map={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};if(!map[event.key]||event.altKey||event.ctrlKey||event.metaKey||event.shiftKey)return;event.preventDefault();const [dx,dy]=map[event.key],x=i%5+dx,y=Math.floor(i/5)+dy;if(x>=0&&x<5&&y>=0&&y<5)setFocus(y*5+x,true);});$("board").append(b);return b;});
function setFocus(i,focus){focused=i;tiles.forEach((b,j)=>b.tabIndex=j===i?0:-1);if(focus)tiles[i].focus();}
function render(actionMessage=""){
 const m=R.missions[state.mission],ended=state.status!=="playing",legal=new Set(R.actions(state)),danger=new Set(R.targets(state));
 $("board").classList.toggle("frozen",paused||ended);
 $("mission").value=String(state.mission);$("description").textContent=m.description;$("turn").textContent=state.turn+" / "+m.winds.length;$("water").textContent=state.water+" / "+m.water;
 const houses=m.terrain.filter(x=>x==="M").length,alive=m.terrain.filter((x,i)=>x==="M"&&[0,-1,-2].includes(state.cells[i])).length;
 $("houses").textContent=alive+" / "+houses;
 $("wind").textContent=ended?"Fin":winds(m,state.turn);$("nextWind").textContent=ended?"Fin":winds(m,state.turn+1);
 tiles.forEach((b,i)=>{const terrain=m.terrain[i],value=state.cells[i],classes=["tile",terrain==="M"?"house":terrain==="#"?"rock":terrain==="~"?"pond":"brush"];
 let label=terrain==="M"?"Bâtiment":terrain==="#"?"Pierre":terrain==="~"?"Citerne":"Végétation";
 let picture=value===-3?art.ash:art[terrain],extra="";
 if(value>0){classes.push("flame");picture=terrain==="M"?art.M+art.flame:art.flame;label+=", en feu";}
 else if(value===-3){classes.push("ash");label+=", terrain brûlé";}
 else if(value===-2||value===-1){classes.push("wet");picture+=art.wet;label+=", case protégée pour encore "+(-value)+" tour"+(-value===1?"":"s");extra='<span class="veil" aria-hidden="true">'+(-value)+'</span>';}
 if(danger.has(i)){classes.push("danger");label+=", menacé";}
 b.className=classes.join(" ");const available=!paused&&legal.has(i);b.setAttribute("aria-disabled",String(!available));b.setAttribute("aria-label","Ligne "+(Math.floor(i/5)+1)+", colonne "+(i%5+1)+", "+label+(available?", arrosable":", non arrosable"));b.innerHTML='<svg viewBox="0 0 64 64" aria-hidden="true">'+picture+'</svg>'+extra;
 });setFocus(focused,false);
 const threatText=danger.size?danger.size+" case"+(danger.size===1?" menacée":"s menacées")+".":"Aucune nouvelle propagation prévue.";
 $("cue").textContent=ended?"Mission terminée.":paused?"Partie en pause.":threatText+" "+(state.water===0?(legal.has("refill")?"Recharge à la citerne ou attends.":"Plus d’eau. Attends si les bâtiments sont à l’abri."):(danger.size?"Arrose une flamme ou une case entourée.":"Choisis une action."));
 $("refill").disabled=paused||!legal.has("refill");$("refills").textContent=state.refills+" recharge"+(state.refills!==1?"s":"");$("wait").disabled=paused||!legal.has("wait");$("pause").disabled=ended;$("pause").textContent=paused?"Reprendre":"Pause";$("pause").setAttribute("aria-pressed",String(paused));
 $("result").hidden=!ended;$("result").dataset.state=state.status;$("next").hidden=state.status!=="won"||state.mission===R.missions.length-1;
 if(ended){$("resultTitle").textContent=state.status==="won"?"Victoire !":"Mission perdue";$("resultText").textContent=state.reason+" Eau restante : "+state.water+".";}
 const fires=state.cells.filter(x=>x>0).length;
 $("status").textContent=ended?$("resultTitle").textContent+" "+state.reason:paused?"Pause.":(actionMessage?actionMessage+" ":"")+"Tour "+(state.turn+1)+". "+fires+" case"+(fires===1?"":"s")+" en feu. "+state.water+" unité"+(state.water===1?"":"s")+" d’eau. "+threatText;
}
function act(action){
 if(paused||state.status!=="playing")return;
 const next=R.step(state,action);
 if(next===state){
   if(Number.isInteger(action)) $("status").textContent=state.water===0?"Réserve d’eau vide. Aucun tour consommé.":"Cette case ne peut pas être arrosée maintenant. Aucun tour consommé.";
   return;
 }
 state=next;
 render(Number.isInteger(action)?"Case arrosée.":action==="refill"?"Réserve remplie.":"Tour passé.");
 if(state.status!=="playing")($("next").hidden?$("retry"):$("next")).focus({preventScroll:true});
}
function reset(mission=state.mission){state=R.create(mission);paused=false;focused=0;render();}
function pause(){if(state.status==="playing"){paused=!paused;render();}}
$("mission").addEventListener("change",()=>reset(Number($("mission").value)));$("reset").addEventListener("click",()=>reset());$("retry").addEventListener("click",()=>{reset();setFocus(0,true);});$("next").addEventListener("click",()=>{if(state.status==="won"&&state.mission<R.missions.length-1){reset(state.mission+1);setFocus(0,true);}});$("pause").addEventListener("click",pause);$("refill").addEventListener("click",()=>act("refill"));$("wait").addEventListener("click",()=>act("wait"));
document.addEventListener("keydown",event=>{if(event.key==="Escape"&&!event.repeat&&!event.altKey&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey){event.preventDefault();pause();}});
document.addEventListener("visibilitychange",()=>{if(document.hidden&&state.status==="playing"&&!paused){paused=true;render();}});
render();
})();
