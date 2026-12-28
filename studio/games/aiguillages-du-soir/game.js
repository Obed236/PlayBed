"use strict";
const api=window.Aiguillages,el=id=>document.getElementById(id);
const map=el("rail-map"),switchesEl=el("switches"),fleet=el("fleet"),paced=el("paced");
const reduced=matchMedia("(prefers-reduced-motion: reduce)"),ns="http://www.w3.org/2000/svg";
let state=api.ready(),timer=null,frame=0,displayLevel=-1,signature="",positions=new Map();
const colors=["#8ed8c4","#f1c27d","#a7b8ef","#dc9db1"];
const level=()=>api.scenarios[state.index];
const label=id=>level().nodes.find(n=>n.id===id)?.label||id;
const trainName=id=>level().trains.find(t=>t.id===id)?.name||id;
const coord=id=>{const n=level().nodes.find(node=>node.id===id);return {x:n.x*3.6,y:n.y*2.2};};
function html(tag,text,className){const n=document.createElement(tag);if(text!==null)n.textContent=text;if(className)n.className=className;return n;}
function svg(tag,attrs,text){const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text!==undefined)n.textContent=text;return n;}
function stop(){if(timer!==null){clearTimeout(timer);timer=null;}}
function schedule(){stop();if(state.phase==="active"&&paced.checked&&!reduced.matches)timer=setTimeout(advance,1500);}
function buildMap(){
  el("tracks").replaceChildren();el("stations").replaceChildren();el("trains").replaceChildren();el("incident").replaceChildren();
  cancelAnimationFrame(frame);positions.clear();signature="";
  for(const [a,b] of level().edges){const p=coord(a),q=coord(b);
    const group=svg("g",{"data-from":a,"data-to":b});
    const attrs={x1:p.x,y1:p.y,x2:q.x,y2:q.y};
    group.append(svg("line",{...attrs,class:"track-base"}),svg("line",{...attrs,class:"track"}));
    el("tracks").append(group);
  }
  for(const node of level().nodes){const p=coord(node.id),junction=Object.hasOwn(level().switches,node.id),terminal=!api.neighbors(level(),node.id).length;
    const g=svg("g",{"data-node":node.id});
    g.append(svg("circle",{cx:p.x,cy:p.y,r:junction?6:5,class:junction?"junction":terminal?"terminal":"station"}));
    g.append(svg("text",{x:p.x,y:p.y+(node.y>70?17:-11),"text-anchor":"middle",class:"station-label"},node.label));
    el("stations").append(g);
  }
  const routeList=el("route-list"),departures=el("departures");
  routeList.replaceChildren();departures.replaceChildren();
  for(const [a,b] of level().edges){
    const kind=Object.hasOwn(level().switches,a)?"choix d'aiguillage":"liaison fixe";
    routeList.append(html("li",label(a)+" vers "+label(b)+" : "+kind+"."));
  }
  for(const train of level().trains){departures.append(html("li",train.name+" : départ "+label(level().entry)+", créneau "+(train.spawn+1)+", destination "+label(train.destination)+"."));}
  switchesEl.replaceChildren();
  Object.keys(level().switches).forEach((id,index)=>{
    const button=html("button",null,"switch");button.type="button";button.dataset.switch=id;button.setAttribute("aria-keyshortcuts",String(index+1));
    button.append(html("strong",label(id)),html("span",null,"selected-route"),html("small",null,"alternate-route"));
    button.addEventListener("click",()=>toggle(id));switchesEl.append(button);
  });
  displayLevel=state.index;
}
function renderTracks(){
  for(const group of el("tracks").children){const {from,to}=group.dataset,config=level().switches[from];
    group.dataset.active=!config||config[state.switches[from]]===to?"yes":"no";
    group.dataset.incident=state.phase==="lost"&&state.last?.edge===[from,to].sort().join("-")?"yes":"no";
  }
  for(const g of el("stations").children)g.dataset.incident=state.phase==="lost"&&state.last?.node===g.dataset.node?"yes":"no";
  el("incident").replaceChildren();
  if(state.phase==="lost"&&state.last?.node&&level().nodes.some(n=>n.id===state.last.node)){
    const p=coord(state.last.node);el("incident").append(svg("circle",{cx:p.x,cy:p.y,r:16,class:"incident-ring"}));
  }
}
function renderTrains(){
  const tokens=level().trains.flatMap((template,index)=>{
    const moving=state.trains.find(t=>t.id===template.id),arrived=state.arrived.includes(template.id);
    if(!moving&&!arrived)return [];
    return [{id:template.id,index,place:arrived?template.destination:moving.position,arrived}];
  });
  const nextSignature=tokens.map(t=>[t.id,t.place,t.arrived].join(":")).join("|");
  if(signature===nextSignature)return;signature=nextSignature;cancelAnimationFrame(frame);
  const previous=new Map(positions);positions.clear();el("trains").replaceChildren();
  const records=tokens.map(t=>{
    const pos=coord(t.place),same=tokens.filter(other=>other.place===t.place),offset=same.length>1?(same.indexOf(t)-(same.length-1)/2)*13:0;
    const dest={x:pos.x+offset,y:pos.y},from=previous.get(t.id)||dest;
    const g=svg("g",{"data-train":t.id,class:t.arrived?"train-arrived":"train"});
    g.append(svg("rect",{x:-9,y:-7,width:18,height:14,rx:4,fill:colors[t.index]}),svg("text",{x:0,y:3.5,"text-anchor":"middle",class:"train-number"},String(t.index+1)));
    el("trains").append(g);return {id:t.id,g,from,dest};
  });
  function draw(fraction){for(const item of records){const p=fraction===1?item.dest:{x:item.from.x+(item.dest.x-item.from.x)*fraction,y:item.from.y+(item.dest.y-item.from.y)*fraction};item.g.setAttribute("transform",`translate(${p.x} ${p.y})`);positions.set(item.id,p);}}
  if(reduced.matches||records.every(t=>t.from.x===t.dest.x&&t.from.y===t.dest.y)){draw(1);return;}
  draw(0);const start=performance.now();
  function animate(now){const t=Math.min(1,Math.max(0,(now-start)/220));draw(t*(2-t));if(t<1)frame=requestAnimationFrame(animate);}
  frame=requestAnimationFrame(animate);
}
function render(){
  const c=level(),ended=state.phase==="won"||state.phase==="lost";
  if(displayLevel!==state.index)buildMap();
  el("arrivals").textContent=state.arrived.length+" / "+c.trains.length;
  el("tick").textContent=state.ticks+" / "+c.limit;
  el("phase").textContent={ready:"Prêt",active:"En marche",paused:"Pause",won:"Arrivée",lost:"Incident"}[state.phase];
  levelSelect.value=String(state.index);el("objective").textContent=c.subtitle+". Oriente les convois avant chaque créneau.";
  for(const [index,button] of [...switchesEl.children].entries()){
    const id=button.dataset.switch,config=c.switches[id],right=state.switches[id]==="right",selected=config[state.switches[id]],alternate=config[right?"left":"right"];
    button.disabled=ended;button.setAttribute("aria-pressed",String(right));
    button.setAttribute("aria-label",label(id)+", voie active vers "+label(selected)+", basculer vers "+label(alternate));
    button.querySelector(".selected-route").textContent="Vers "+label(selected);
    button.querySelector(".alternate-route").textContent="Autre voie : "+label(alternate)+" · "+(index+1);
  }
  fleet.replaceChildren();
  const descriptions=[];
  c.trains.forEach((template,index)=>{
    const train=state.trains.find(t=>t.id===template.id),arrived=state.arrived.includes(template.id);
    const location=arrived?"Arrivé":train?"À "+label(train.position):"Départ au créneau "+(template.spawn+1);
    const row=html("div",null,"train-row"+(arrived?" arrived":""));row.setAttribute("role","listitem");
    const marker=html("span",String(index+1),"fleet-marker train-color-"+index);marker.setAttribute("aria-hidden","true");
    row.append(marker,html("strong",template.name+" vers "+label(template.destination)),html("span",location));fleet.append(row);
    descriptions.push(template.name+" vers "+label(template.destination)+" : "+location);
  });
  const activeRoutes=Object.keys(c.switches).map(id=>label(id)+" vers "+label(c.switches[id][state.switches[id]]));
  el("map-desc").textContent=activeRoutes.join(". ")+". "+descriptions.join(". ")+".";
  const waiting=state.trains.filter(t=>Object.hasOwn(c.switches,t.position)).map(t=>t.name+" à "+label(t.position));
  let feedback={ready:"Choisis les voies puis démarre. Tu avances à ton rythme.",paused:"Partie en pause. Les convois restent à leur position.",active:waiting.length?"Prochain créneau : "+waiting.join(", ")+".":"Les convois avancent d'une gare au prochain créneau.",won:"Victoire ! Tous les convois sont arrivés à destination."}[state.phase];
  if(state.phase==="lost"){
    const last=state.last;
    feedback=last.kind==="collision"?"Collision "+(last.node?"à "+label(last.node):"sur une voie")+". Recommence.":last.kind==="impasse"?"Impasse : "+trainName(last.train)+" arrive à "+label(last.node)+" au lieu de sa destination. Recommence.":"Tous les créneaux sont écoulés. Recommence.";
  }
  el("feedback").textContent=feedback;el("feedback").dataset.state=state.phase;
  el("start").textContent={ready:"Démarrer",active:"Pause",paused:"Reprendre",won:"Rejouer",lost:"Rejouer"}[state.phase];
  el("advance").disabled=state.phase!=="active";
  el("next").hidden=state.phase!=="won"||state.index===api.scenarios.length-1;
  renderTracks();renderTrains();
}
function toggle(id){const next=api.toggle(state,id);if(next!==state){state=next;render();}}
function advance(){
  if(state.phase!=="active")return;
  state=api.tick(state);render();schedule();
  if(state.phase==="won"||state.phase==="lost")(el("next").hidden?el("start"):el("next")).focus();
}
function start(){
  if(state.phase==="active"){stop();state=api.pause(state);render();return;}
  if(state.phase==="won"||state.phase==="lost")state=api.reset(state);
  state=api.start(state);render();schedule();if(!paced.checked)el("advance").focus();
}
const levelSelect=el("level");
el("start").addEventListener("click",start);el("advance").addEventListener("click",advance);
el("reset").addEventListener("click",()=>{stop();state=api.reset(state);render();});
el("next").addEventListener("click",()=>{if(state.phase==="won"&&state.index<api.scenarios.length-1){stop();state=api.select(state,state.index+1);render();el("start").focus();}});
levelSelect.addEventListener("change",()=>{stop();state=api.select(state,Number(levelSelect.value));render();});
paced.addEventListener("change",schedule);
function motionPreference(){paced.disabled=reduced.matches;if(reduced.matches){paced.checked=false;stop();cancelAnimationFrame(frame);signature="";renderTrains();}el("paced-note").textContent=reduced.matches?"Mouvement réduit : avance manuellement.":"Facultatif, un créneau toutes les 1,5 seconde.";}
reduced.addEventListener?.("change",motionPreference);
document.addEventListener("visibilitychange",()=>{if(document.hidden&&state.phase==="active"){stop();state=api.pause(state);render();}});
window.addEventListener("pagehide",()=>{stop();cancelAnimationFrame(frame);});
document.addEventListener("keydown",event=>{
  if(event.altKey||event.ctrlKey||event.metaKey||event.shiftKey||event.target.closest?.("input:not([type=checkbox]),textarea,select,[contenteditable]"))return;
  const key=event.key.toLowerCase();
  if(event.target.closest?.("input[type=checkbox]")&&key!=="escape")return;
  if(event.repeat){if(key==="enter"&&!event.target.closest?.("button,summary,a[href]"))event.preventDefault();return;}
  if(key==="enter"&&!event.target.closest?.("button,summary,a[href]")){event.preventDefault();advance();}
  else if(key==="escape"&&state.phase==="active"){event.preventDefault();stop();state=api.pause(state);render();el("start").focus();}
  else if(/^[1-4]$/.test(key)||key==="g"||key==="d"){
    const ids=Object.keys(level().switches),id=key==="g"?ids[0]:key==="d"?ids.at(-1):ids[Number(key)-1];
    if(id){event.preventDefault();toggle(id);}
  }
});
render();motionPreference();
