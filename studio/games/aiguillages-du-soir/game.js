"use strict";
const api=window.Aiguillages;
const el=id=>document.getElementById(id);
const levelSelect=el("level"),map=el("rail-map"),switchesEl=el("switches"),fleet=el("fleet");
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
let state=api.ready(0),timer=null;
function stop(){if(timer!==null){clearInterval(timer);timer=null;}}
function renderMap(){
  const level=api.scenarios[state.index];
  map.replaceChildren();
  const ns="http://www.w3.org/2000/svg";
  function svg(name,attrs,text){
    const node=document.createElementNS(ns,name);
    Object.entries(attrs).forEach(([key,value])=>node.setAttribute(key,value));
    if(text!==undefined)node.textContent=text;
    return node;
  }
  level.edges.forEach(([a,b])=>{
    const one=level.nodes.find(n=>n.id===a),two=level.nodes.find(n=>n.id===b);
    map.appendChild(svg("line",{x1:one.x,y1:one.y,x2:two.x,y2:two.y,class:"track"}));
  });
  level.nodes.forEach(node=>{
    const switchNode=level.switches[node.id];
    map.appendChild(svg("circle",{cx:node.x,cy:node.y,r:switchNode?3.1:2.2,class:switchNode?"junction":"station"}));
    map.appendChild(svg("text",{x:node.x,y:node.y+(node.y>70?7:-7),"text-anchor":"middle",class:"station-label"},node.label));
  });
  level.trains.forEach(template=>{
    const train=state.trains.find(t=>t.id===template.id);
    const arrived=state.arrived.includes(template.id);
    if(!train&&!arrived)return;
    if(arrived){
      const dest=level.nodes.find(n=>n.id===template.destination);
      map.appendChild(svg("circle",{cx:dest.x,cy:dest.y,r:4.5,class:"train-arrived"}));
      return;
    }
    const node=level.nodes.find(n=>n.id===train.position);
    map.appendChild(svg("circle",{cx:node.x,cy:node.y,r:4.3,fill:template.color,class:"train"}));
  });
}
function render(){
  const level=api.scenarios[state.index];
  el("arrivals").textContent=state.arrived.length+" / "+level.trains.length;
  el("tick").textContent=String(state.ticks);
  el("phase").textContent={ready:"Prêt",active:"En marche",paused:"Pause",won:"Arrivé",lost:"Incident"}[state.phase];
  levelSelect.value=String(state.index);
  el("objective").textContent=level.subtitle+". "+level.trains.map(t=>t.name+" vers "+t.destination).join(", ")+".";
  switchesEl.replaceChildren();
  Object.keys(level.switches).forEach((id,index)=>{
    const button=document.createElement("button");
    button.type="button";button.dataset.switch=id;
    button.disabled=state.phase==="won"||state.phase==="lost";
    button.innerHTML="<strong>"+level.nodes.find(n=>n.id===id).label+"</strong><small>"+(state.switches[id]==="left"?"Voie gauche":"Voie droite")+" · "+(index+1)+"</small>";
    button.addEventListener("click",()=>{state=api.toggle(state,id);render();});
    switchesEl.appendChild(button);
  });
  fleet.replaceChildren();
  level.trains.forEach(template=>{
    const train=state.trains.find(t=>t.id===template.id),arrived=state.arrived.includes(template.id);
    const item=document.createElement("div");
    item.className="train-row"+(arrived?" arrived":"");
    const location=arrived?"Arrivé à "+template.destination:train?"Position "+train.position:"Au départ";
    item.innerHTML="<i style=\"background:"+template.color+"\"></i><strong>"+template.name+"</strong><span>"+template.destination+" · "+location+"</span>";
    fleet.appendChild(item);
  });
  if(state.phase==="ready")el("feedback").textContent="Choisis les voies, puis démarre ou avance d’un créneau.";
  if(state.phase==="paused")el("feedback").textContent="Partie en pause. Les convois restent à leur position.";
  if(state.phase==="active"){
    el("feedback").textContent=state.last?.kind==="collision"?"Attention : risque de collision.":"Créneau "+state.ticks+" : les aiguillages sont prêts.";
  }
  if(state.phase==="lost"){
    el("feedback").textContent=state.last?.kind==="impasse"?"Impasse : un convoi n’a trouvé aucune voie libre. Recommence.":"Collision : deux convois occupent la même zone. Recommence.";
  }
  if(state.phase==="won")el("feedback").textContent="Victoire ! Tous les convois sont arrivés à destination.";
  el("start").textContent={ready:"Démarrer",active:"Pause",paused:"Reprendre",won:"Rejouer",lost:"Rejouer"}[state.phase];
  el("advance").disabled=state.phase!=="active";
  renderMap();
}
function advance(){
  if(state.phase!=="active")return;
  state=api.tick(state);render();
  if(state.phase==="won"||state.phase==="lost"){
    stop();
  }
}
function start(){
  if(state.phase==="won"||state.phase==="lost"){state=api.reset(state);render();return;}
  if(state.phase==="active"){stop();state=api.pause(state);render();return;}
  state=api.start(state);render();
  if(!reduced.matches)timer=setInterval(advance,700);
  else el("advance").focus();
}
el("start").addEventListener("click",start);
el("advance").addEventListener("click",advance);
el("reset").addEventListener("click",()=>{stop();state=api.reset(state);render();});
levelSelect.addEventListener("change",()=>{stop();state=api.select(state,Number(levelSelect.value));render();});
document.addEventListener("keydown",event=>{
  if(event.altKey||event.ctrlKey||event.metaKey||event.shiftKey||event.repeat||event.target.closest("input,textarea,select,[contenteditable]"))return;
  if(event.key==="Enter"){event.preventDefault();advance();}
  if(event.key==="Escape"){event.preventDefault();if(state.phase==="active"){stop();state=api.pause(state);render();}}
  if(event.key.toLowerCase()==="g"||event.key.toLowerCase()==="d"){
    event.preventDefault();
    const ids=Object.keys(api.scenarios[state.index].switches);
    if(ids.length){
      const id=event.key.toLowerCase()==="g"?ids[0]:ids[ids.length-1];
      state=api.toggle(state,id);render();
    }
  }
});
render();
