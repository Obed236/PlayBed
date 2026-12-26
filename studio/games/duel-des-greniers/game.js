"use strict";
const api=window.Greniers,el=id=>document.getElementById(id);
let state=api.start(),recent=[];
const drawings=[
 '<path d="M32 57V11M32 17Q18 7 15 16Q17 28 32 30M32 29Q45 13 49 24Q49 36 32 40M32 39Q18 27 15 38Q17 48 32 50" fill="#e1b45e" stroke="#906b38" stroke-width="2.5" stroke-linecap="round"/><path d="M32 12q-9-13 0-10 9 2 0 10Z" fill="#f3d37e"/>',
 '<path d="M32 17C17 6 8 19 11 36c3 15 13 22 21 16 8 6 18-1 21-16 3-17-6-30-21-19Z" fill="#c95b4c" stroke="#8f382e" stroke-width="2.5"/><path d="M32 17Q31 5 35 5" stroke="#654532" stroke-width="3"/><path d="M32 13Q44 0 51 9Q42 18 32 13Z" fill="#7b9750"/>',
 '<rect x="14" y="12" width="36" height="43" rx="8" fill="#e5ae55" stroke="#9e7034" stroke-width="2.5"/><rect x="11" y="8" width="42" height="10" rx="3" fill="#a96c3a" stroke="#68442d" stroke-width="2"/><rect x="19" y="28" width="26" height="16" rx="3" fill="#f9edc3"/><path d="m32 30 5 4v5l-5 4-5-4v-5Z" fill="#c39446"/>',
 '<path d="M32 56C15 56 7 45 11 29c3-10 8-18 17-22 8-5 18 2 23 14 8 18 0 34-19 35Z" fill="#936341" stroke="#5d4332" stroke-width="2.5"/><path d="M32 9q-8 12 0 23t0 23M21 17q-7 11 1 17m19-15q8 11 0 20" fill="none" stroke="#d4aa78" stroke-width="2.5" stroke-linecap="round"/>'
];
const artwork=(family,cls="lot-art")=>'<svg class="'+cls+'" viewBox="0 0 64 64" aria-hidden="true">'+drawings[family]+'</svg>';
function names(){return state.mode==="solo"?["Toi","Robot"]:["Joueur 1","Joueur 2"];}
function focusAvailable(after=-1){
 const buttons=[...el("grid").querySelectorAll("button:not(:disabled)")];if(!buttons.length)return false;
 const b=buttons.find(b=>Number(b.dataset.lot)>after)||buttons[0];b.focus();return true;
}
function draw(message="",focusAfter=null){
 const level=api.levels[state.index],n=names(),playing=state.status==="playing",details=state.picks.map(p=>api.scoreDetails(p,level));
 el("left").textContent=details[0].total+" : "+details[1].total;
 el("goal").textContent=(playing?"Tour : "+n[state.turn]+". ":"Marché terminé. ")+(level.lots.length-state.taken.length)+" lots restants.";
 const score=el("scorecards");score.replaceChildren();
 for(let side=0;side<2;side++){
  const d=details[side],card=document.createElement("article");card.className="scorecard owner"+side+(playing&&state.turn===side?" active":"");
  const title=document.createElement("h2");title.textContent=n[side];const value=document.createElement("strong");value.textContent=d.total+" pts";value.className="score-value";
  const summary=document.createElement("p");summary.textContent=d.base+" valeurs + "+d.bonus+" bonus ("+d.pairs+" paire"+(d.pairs!==1?"s":"")+")";
  const counts=document.createElement("div");counts.className="counts";counts.setAttribute("aria-label","Lots par famille");
  d.counts.forEach((v,f)=>{const chip=document.createElement("span");chip.className="count";chip.innerHTML=artwork(f,"mini-art");chip.append(document.createTextNode(String(v)));chip.setAttribute("aria-label",api.FAMILIES[f]+" : "+v);counts.append(chip);});
  card.append(title,value,summary,counts);score.append(card);
 }
 const grid=el("grid");grid.replaceChildren();
 level.lots.forEach(([family,value],lot)=>{
  const owner=state.picks[0].includes(lot)?0:state.picks[1].includes(lot)?1:-1;
  const bonus=playing&&owner<0&&details[state.turn].counts[family]%2===1?3:0;
  const b=document.createElement("button");b.type="button";b.dataset.lot=lot;b.className="lot f"+family+(owner>=0?" taken owner"+owner:"")+(recent.includes(lot)?" recent":"");
  b.innerHTML=artwork(family);const title=document.createElement("span");title.className="lot-name";title.textContent=api.FAMILIES[family];
  const valueEl=document.createElement("strong");valueEl.textContent=String(value);valueEl.className="lot-value";
  const sub=document.createElement("small");sub.className="lot-sub";sub.textContent=owner>=0?n[owner]:bonus?"+3 paire":"Valeur";
  b.append(title,valueEl,sub);
  b.setAttribute("aria-label","Lot "+(lot+1)+", "+api.FAMILIES[family]+", valeur "+value+(owner>=0?", pris par "+n[owner]:bonus?", gain "+(value+3)+" avec paire":", disponible"));
  b.disabled=owner>=0||!playing;
  b.addEventListener("click",()=>act(lot));
  grid.append(b);
 });
 el("undo").disabled=!state.history.length;el("next").hidden=playing||state.index===api.levels.length-1;
 el("result").dataset.state=state.status;
 const [a,b]=details.map(d=>d.total);
 el("info").textContent=state.status==="won"?(state.mode==="solo"?"Victoire !":"Victoire de Joueur 1 !")+" "+a+" à "+b+".":state.status==="lost"?(state.mode==="solo"?"Défaite : le robot gagne.":"Victoire de Joueur 2 !")+" "+b+" à "+a+".":state.status==="draw"?"Égalité, "+a+" points partout.":message||"Choisis un lot : chaque paire d'une même famille rapporte 3 points bonus.";
 recent=[];
 if(!playing&&focusAfter!==null)(el("next").hidden?el("reset"):el("next")).focus();
 else if(focusAfter!==null)focusAvailable(focusAfter);
}
function act(lot){
 const level=api.levels[state.index],out=api.take(state,lot);
 if(out.state===state)return;
 const [f,v]=level.lots[lot];state=out.state;recent=[lot];
 let message="Lot pris : "+api.FAMILIES[f]+" ("+v+").";
 if(out.robotLot!==null&&out.robotLot!==undefined){const [rf,rv]=level.lots[out.robotLot];message+=" Le robot prend "+api.FAMILIES[rf]+" ("+rv+").";recent.push(out.robotLot);}
 draw(message,lot);
}
function reset(index=state.index,mode=state.mode){state=api.start(index,mode);recent=[];el("level").value=String(index);el("mode").value=mode;draw();}
function undo(){
 const next=api.undo(state);if(next===state)return;
 const first=state.taken.find(i=>!next.taken.includes(i));state=next;recent=[];draw("Dernier "+(state.mode==="solo"?"tour complet":"choix")+" annulé.");
 if(first!==undefined)el("grid").querySelector('[data-lot="'+first+'"]')?.focus();
}
api.levels.forEach((level,i)=>el("level").add(new Option((i+1)+" · "+level.name,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("mode").addEventListener("change",()=>reset(state.index,el("mode").value));
el("reset").addEventListener("click",()=>reset());
el("undo").addEventListener("click",undo);
el("next").addEventListener("click",()=>{if(state.status!=="playing"&&state.index<api.levels.length-1){reset(state.index+1);el("level").focus();}});
document.addEventListener("keydown",event=>{
 if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&!event.repeat&&event.key.toLowerCase()==="z"&&!event.target.closest("input,textarea,select,[contenteditable]")){event.preventDefault();undo();}
});
reset();
