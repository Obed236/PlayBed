"use strict";
const api=window.Engrenages;
const el=id=>document.getElementById(id);
let state=api.start(),selected=null,lastFaults=[];
function gearLabel(teeth){return teeth+" dents";}
function direction(rpm){return rpm>0?"sens horaire":"sens inverse";}
function signed(rpm){return (rpm>0?"+":"")+Math.round(rpm);}
function node(tag,text,className){
  const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(className)n.className=className;return n;
}
function gear(teeth,rpm,animate){
  const NS="http://www.w3.org/2000/svg";
  const svg=document.createElementNS(NS,"svg");
  svg.setAttribute("viewBox","0 0 64 64");svg.setAttribute("aria-hidden","true");svg.setAttribute("focusable","false");
  svg.setAttribute("class",teeth?"wheel gear-wheel":"wheel empty-wheel");
  const hole=document.createElementNS(NS,"circle");
  hole.setAttribute("cx","32");hole.setAttribute("cy","32");
  if(teeth){
    const points=[];
    const outer=teeth===8?21:teeth===12?24:teeth===16?27:29;
    for(let i=0;i<teeth;i++){
      for(const [offset,radius] of [[0,outer-5],[.18,outer],[.72,outer],[.90,outer-5]]){
        const angle=(i+offset)*Math.PI*2/teeth;
        points.push((32+Math.cos(angle)*radius).toFixed(2)+","+(32+Math.sin(angle)*radius).toFixed(2));
      }
    }
    const p=document.createElementNS(NS,"polygon");p.setAttribute("points",points.join(" "));
    svg.append(p);
    hole.setAttribute("r","9");
    svg.dataset.rpm=String(Math.abs(rpm||0));
    if(animate&&rpm)svg.dataset.spin=rpm>0?"forward":"reverse";
  }else hole.setAttribute("r","22");
  svg.append(hole);return svg;
}
function fixed(label,teeth,rpm){
  const box=node("div",undefined,"fixed");box.append(gear(teeth,rpm,state.status==="won"),node("strong",label),
    node("small",gearLabel(teeth)),node("small",rpm===null?"Vitesse inconnue":signed(rpm)+" tours/min"));
  box.setAttribute("aria-label",label+", "+gearLabel(teeth)+(rpm===null?", vitesse inconnue":", "+signed(rpm)+" tours/min, "+direction(rpm)));
  return box;
}
function draw(message="",focusTarget=null){
  const level=api.levels[state.index];
  const {pegs,mill}=api.speeds(state);
  el("left").textContent=state.attempts;
  el("goal").textContent="Meule visée : "+signed(api.targetRpm(state.index))+" tours/min ("+direction(api.targetRpm(state.index))+").";
  el("progress-label").textContent=state.placed.filter(v=>v!==null).length+" / "+state.placed.length+" roues posées";
  const chain=el("chain");chain.replaceChildren();
  chain.append(fixed("Moteur",12,24));
  level.pegs.forEach((peg,i)=>{
    const teeth=state.placed[i],rpm=pegs[i];
    const button=node("button",undefined,"peg"+(teeth!==null?" filled":""));button.type="button";button.dataset.peg=i;
    const problems=lastFaults.filter(f=>f.peg===i).map(f=>f.kind==="speed"?"Trop rapide":"Trop grande");
    if(problems.length)button.classList.add("fault");
    const number=node("span","Axe "+(i+1),"step-number");
    button.append(number,gear(teeth,rpm,state.status==="won"),node("strong",teeth===null?"Libre":gearLabel(teeth)),
      node("small","Max. "+peg.maxRpm+" tr/min"),node("small",peg.maxTeeth+" dents au plus"),
      node("small",rpm===null?"Non relié":signed(rpm)+" tr/min","rpm"));
    if(problems.length)button.append(node("span",problems.join(", "),"fault-label"));
    button.setAttribute("aria-label","Axe "+(i+1)+(teeth===null?", libre":", roue de "+teeth+" dents")+
      ", vitesse maximale "+peg.maxRpm+" tours par minute, roue de "+peg.maxTeeth+" dents au plus"+
      (rpm===null?", non relié":", "+signed(rpm)+" tours par minute, "+direction(rpm))+
      (problems.length?", "+problems.join(", "):"")+
      (teeth!==null?", retirer la roue":selected?", poser la roue de "+selected+" dents":""));
    button.disabled=state.status!=="playing";button.onclick=()=>actPeg(i);
    chain.append(button);
  });
  chain.append(fixed("Meule",16,mill));
  const stock=el("stock");stock.replaceChildren();
  api.SIZES.forEach(size=>{
    if(!level.stock[size])return;
    const left=api.remaining(state,size);
    const button=node("button",undefined,"gear-choice"+(selected===size?" selected":""));button.type="button";button.dataset.size=size;
    button.append(gear(size,null,false),node("strong",gearLabel(size)),node("span","× "+left,"stock-count"));
    button.setAttribute("aria-pressed",String(selected===size));
    button.setAttribute("aria-label","Roue de "+size+" dents, "+left+" restante(s) dans le stock");
    button.disabled=state.status!=="playing"||left<=0;
    button.onclick=()=>{
      if(state.status!=="playing"||api.remaining(state,size)<=0)return;
      selected=selected===size?null:size;
      draw(selected?"Roue de "+size+" dents choisie : touche un axe libre.":"Choisis une taille de roue dans le stock.",
        selected?nextPeg():'[data-size="'+size+'"]');
    };
    stock.append(button);
  });
  el("undo").disabled=state.status!=="playing"||!state.history.length;
  el("launch").disabled=state.status!=="playing";
  el("next").hidden=state.status!=="won"||state.index===api.levels.length-1;
  el("result").dataset.state=state.status;
  el("info").textContent=state.status==="won"?"Le moulin tourne ! La meule atteint "+signed(mill)+" tours/min sans dépasser aucun axe.":
    state.status==="lost"?"Trois lancements ratés. Recommence le niveau pour obtenir trois nouveaux essais.":
    message||"Choisis une roue du stock, puis pose-la sur un axe libre.";
  if(focusTarget){const target=document.querySelector(focusTarget);if(target&&!target.disabled)target.focus();}
}
function nextPeg(){
  const index=state.placed.indexOf(null);return index>=0?'[data-peg="'+index+'"]':'#launch';
}
function actPeg(peg){
  if(state.status!=="playing")return;
  if(state.placed[peg]!==null){
    const outcome=api.remove(state,peg);
    if(outcome.reason==="removed"){state=outcome.state;lastFaults=[];draw("Roue retirée de l’axe "+(peg+1)+".",'[data-peg="'+peg+'"]');}
    return;
  }
  if(selected===null){draw("Choisis d’abord une taille de roue dans le stock.",".gear-choice:not(:disabled)");return;}
  const outcome=api.place(state,peg,selected);
  if(outcome.reason==="refused")return;
  state=outcome.state;lastFaults=[];
  if(api.remaining(state,selected)<=0)selected=null;
  const full=state.placed.every(t=>t!==null);
  draw(full?"File complète : lance le moulin quand tu es prêt.":"Roue posée sur l’axe "+(peg+1)+".",
    full?"#launch":selected?nextPeg():".gear-choice:not(:disabled)");
}
function reset(index=state.index){
  state=api.start(index);selected=null;lastFaults=[];el("level").value=String(index);draw();
}
function undo(){
  if(state.status!=="playing"||!state.history.length)return;
  const peg=state.history[state.history.length-1],size=state.placed[peg];
  state=api.undo(state);selected=size;lastFaults=[];draw("Dernière pose annulée.",'[data-peg="'+peg+'"]');
}
const shortNames=["Entraînement","Axe étroit","Quatre roues","Petite d’abord","Deux douze","Grand moulin"];
api.levels.forEach((level,i)=>{
  const option=new Option((i+1)+" · "+shortNames[i],i);option.title=level.name;el("level").add(option);
});
el("level").onchange=()=>reset(Number(el("level").value));
el("reset").onclick=()=>reset();
el("undo").onclick=undo;
el("launch").onclick=()=>{
  const outcome=api.launch(state);
  if(outcome.reason==="refused")return;
  state=outcome.state;
  if(outcome.reason==="incomplete"){draw("Il reste des axes libres : pose toutes les roues du stock.",nextPeg());return;}
  if(outcome.reason==="fault"){
    selected=null;lastFaults=outcome.faults;
    const kinds={speed:"dépasse sa vitesse maximale",size:"reçoit une roue trop grande"};
    draw("Ça force : "+lastFaults.map(f=>"l’axe "+(f.peg+1)+" "+kinds[f.kind]).join(" ; ")+". Lancements restants : "+state.attempts+".",
      state.status==="lost"?"#reset":'[data-peg="'+lastFaults[0].peg+'"]');
  }else{
    lastFaults=[];selected=null;draw("",state.index===api.levels.length-1?"#reset":"#next");
  }
};
el("next").onclick=()=>{if(state.status==="won"&&state.index<api.levels.length-1)reset(state.index+1);};
document.addEventListener("keydown",event=>{
  if(event.target.closest("select,input,textarea,[contenteditable]"))return;
  if(event.repeat&&["Enter"," ","z","Z"].includes(event.key)){event.preventDefault();return;}
  if((event.ctrlKey||event.metaKey)&&(event.key==="z"||event.key==="Z")){event.preventDefault();undo();}
});
reset();
