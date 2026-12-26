"use strict";
const api=window.Brume;
const el=id=>document.getElementById(id);
let state=api.start();
const progress=Array.from({length:10},()=>{const dot=document.createElement("i");el("progress").append(dot);return dot;});
const gaugeRows=api.GAUGES.map((name,i)=>{
  const row=document.createElement("div");row.className="gauge";
  const label=document.createElement("span");label.className="gauge-name";label.textContent=name;
  const track=document.createElement("div");track.className="track";
  track.setAttribute("role","meter");track.setAttribute("aria-label",name);
  track.setAttribute("aria-valuemin","0");track.setAttribute("aria-valuemax","10");
  const fill=document.createElement("i");fill.className="fill g"+i;track.append(fill);
  const value=document.createElement("strong");value.className="gauge-value";
  row.append(label,track,value);el("gauges").append(row);
  return {row,track,fill,value};
});
function deltaText(delta){
  return api.GAUGES.map((name,i)=>delta[i]===0?null:name+" "+(delta[i]>0?"+":"−")+Math.abs(delta[i])).filter(Boolean).join(" · ")||"Aucun effet";
}
function draw(message="",animate=true){
  const board=document.querySelector(".fieldboard");
  if(!animate)board.classList.add("instant");
  const voyage=api.voyages[state.index],playing=state.status==="playing",fragile=api.weakest(state);
  el("night").textContent=Math.min(state.night+1,voyage.nights.length)+" / "+voyage.nights.length;
  progress.forEach((dot,i)=>{dot.dataset.step=i<state.night?"done":i===state.night&&playing?"current":"pending";});
  gaugeRows.forEach(({row,track,fill,value},i)=>{
    const v=state.gauges[i],clamped=Math.max(0,Math.min(10,v)),broken=v<api.MIN||v>api.MAX;
    fill.dataset.fill=String(clamped);value.textContent=v;
    track.setAttribute("aria-valuenow",String(clamped));
    track.setAttribute("aria-valuetext",v+" sur 10"+(broken?", hors limites":""));
    row.classList.toggle("fragile",playing&&Math.min(v-api.MIN,api.MAX-v)<=1);
    row.classList.toggle("broken",broken);
  });
  el("choices").hidden=!playing;
  if(playing){
    const card=voyage.nights[state.night];
    el("event").textContent=card.text;
    card.choices.forEach((choice,i)=>{
      const button=el("choice"+i),preview=api.preview(state,i);
      button.replaceChildren();button.disabled=false;
      const label=document.createElement("span");label.className="choice-label";label.textContent=(i+1)+". "+choice.label;
      const effects=document.createElement("span");effects.className="choice-effects";effects.textContent=deltaText(choice.delta);
      button.append(label,effects);
      button.classList.toggle("unsafe",preview.unsafe.length>0);
      if(preview.unsafe.length){
        const danger=document.createElement("span");danger.className="choice-danger";
        danger.textContent="Hors limites : "+preview.unsafe.map(i=>api.GAUGES[i]+" "+preview.gauges[i]).join(", ");
        button.append(danger);
      }
    });
  }else{
    el("event").textContent=state.status==="won"?"Le port se dessine dans la brume.":"La traversée s’arrête ici, dans la brume.";
    [0,1].forEach(i=>{el("choice"+i).disabled=true;});
  }
  el("undo").disabled=!state.history.length;
  el("next").hidden=state.status!=="won"||state.index===api.voyages.length-1;
  el("result").dataset.state=state.status;
  const broken=state.gauges.map((v,i)=>v<api.MIN||v>api.MAX?api.GAUGES[i].toLowerCase():null).filter(Boolean);
  const gauges=" Voiles "+state.gauges[0]+", vivres "+state.gauges[1]+", moral "+state.gauges[2]+".";
  if(state.status==="won"){
    el("info").textContent=(state.index===api.voyages.length-1?"Dernière traversée réussie !":"Traversée réussie !")+gauges;
  }else if(state.status==="lost"){
    el("info").textContent="Naufrage : "+broken.join(", ")+" hors limites. Annule ou recommence."+gauges;
  }else{
    const hint=!api.canComplete(state)?"Cette route ne peut plus atteindre le port. Annule une décision.":
      Math.min(state.gauges[fragile]-api.MIN,api.MAX-state.gauges[fragile])<=1?
        "Jauge fragile : "+api.GAUGES[fragile].toLowerCase()+".":"Choisis la décision qui tiendra jusqu’au port.";
    el("info").textContent=(message?message+" ":"")+hint+" Nuit "+(state.night+1)+"/10."+gauges;
  }
  if(!animate){void board.offsetWidth;board.classList.remove("instant");}
}
function act(choice){
  const outcome=api.choose(state,choice);
  if(outcome.reason!=="chosen")return;
  state=outcome.state;draw();
  if(state.status!=="playing")(el("next").hidden?el("undo"):el("next")).focus();
}
function reset(index=state.index){
  state=api.start(index);el("level").value=String(index);draw("",false);
}
function undo(){
  if(!state.history.length)return;
  state=api.undo(state);draw("Dernière décision annulée.");
  if(el("undo").disabled)el("reset").focus();
}
api.voyages.forEach((voyage,i)=>el("level").add(new Option(voyage.name,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("undo").addEventListener("click",undo);
el("next").addEventListener("click",()=>{
  if(state.status==="won"&&state.index<api.voyages.length-1){reset(state.index+1);el("level").focus();}
});
[0,1].forEach(i=>el("choice"+i).addEventListener("click",()=>act(i)));
document.addEventListener("keydown",event=>{
  if(event.target.closest?.("select,input,textarea,[contenteditable]")||event.repeat||event.altKey||event.shiftKey)return;
  if(!event.ctrlKey&&!event.metaKey&&(event.key==="1"||event.key==="2")){
    event.preventDefault();act(Number(event.key)-1);
  }else if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){
    event.preventDefault();undo();
  }
});
reset();
