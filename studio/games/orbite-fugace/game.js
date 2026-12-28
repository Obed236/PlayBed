"use strict";
const id = key => document.getElementById(key);
const canvas = id("sky");
const ctx = canvas.getContext("2d");
const tau = 2*Math.PI;
const radians = degrees => degrees*tau/360;
const wrap = angle => ((angle%360)+360)%360;
const distance = angle => Math.min(wrap(angle),360-wrap(angle));
const stops = [48,88,128,168,208];
const colors = ["#9aeee3","#cbb8ff","#ffc779","#ff9cba","#adcbff"];
const sectorNames = ["Aube","Zénith","Éclipse"];
let sector, ring, shields, gates, phase, last, frame, notice;
let feedback="", shipY=0, shipFrom=0, shipTo=0, slideStart=0;
const reducedMotion=matchMedia("(prefers-reduced-motion: reduce)");
const radar=id("radar");
const manual = id("manual");
manual.checked = reducedMotion.matches;
function reset(level) {
  cancelAnimationFrame(frame);
  sector = level;
  shields = 3;
  ring = 0;
  phase = "ready";
  feedback=""; shipY=0; shipFrom=0; shipTo=0; slideStart=0;
  gates = stops.map((radius,i)=>({
    radius, angle:wrap(90+i*77+sector*51),
    speed:(i%2 ? -1 : 1)*(48+i*12+sector*13),
    half:26-i*2-sector*4
  }));
  notice = "Vise l’ouverture en haut du cercle intérieur.";
  update();
}
function arc(radius,from,to,color,width) {
  ctx.beginPath();
  ctx.arc(0,0,radius,radians(from-90),radians(to-90));
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}
function paint() {
  ctx.clearRect(-250,-250,500,500);
  // Fixed, original star grid: purely decorative and never a moving target.
  ctx.fillStyle="#8ca4c4";
  for(let i=0;i<38;i++) {
    const x=(i*127+13)%480-240, y=(i*173+71)%480-240;
    if(x*x+y*y<235*235) { ctx.globalAlpha=.16+(i%3)*.10;ctx.fillRect(x,y,2,2); }
  }
  ctx.globalAlpha=1;
  for(let a=0;a<360;a+=15) {
    ctx.strokeStyle=a%90===0?"#647a96":"#3f516c";
    ctx.lineWidth=1;ctx.beginPath();
    ctx.moveTo(231*Math.sin(radians(a)),-231*Math.cos(radians(a)));
    ctx.lineTo(239*Math.sin(radians(a)),-239*Math.cos(radians(a)));ctx.stroke();
  }
  ctx.strokeStyle="#acbada";
  ctx.lineWidth=2;
  ctx.setLineDash([4,7]);
  ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(0,-230);ctx.stroke();
  ctx.setLineDash([]);
  gates.forEach((g,i)=>{
    const active = i===ring;
    if(active) {
      arc(g.radius,g.angle+g.half,g.angle+360-g.half,"#203b56",22);
      arc(g.radius,g.angle-g.half,g.angle+g.half,"#7193ad",2);
    }
    arc(g.radius,g.angle+g.half,g.angle+360-g.half,
        i<ring ? "#33465b" : active ? colors[i] : "#4b5c75",active ? 14 : 6);
    if(active) {
      for(const edge of [g.angle-g.half,g.angle+g.half]){
        ctx.fillStyle=colors[i];ctx.beginPath();
        ctx.arc(g.radius*Math.sin(radians(edge)),-g.radius*Math.cos(radians(edge)),4,0,tau);ctx.fill();
      }
    }
    if(active) {
      const open = distance(g.angle)<=g.half;
      ctx.fillStyle = open ? "#a3f7bf" : "#f5f6ff";
      ctx.beginPath();ctx.moveTo(0,-g.radius-12);
      ctx.lineTo(-8,-g.radius-25);ctx.lineTo(8,-g.radius-25);ctx.fill();
    }
  });
  const y = shipY;
  ctx.fillStyle="#52bfde";ctx.beginPath();ctx.moveTo(-4,y+8);ctx.lineTo(0,y+18);ctx.lineTo(4,y+8);ctx.fill();
  ctx.fillStyle="#eaf3ff";
  ctx.beginPath();ctx.moveTo(0,y-13);ctx.lineTo(10,y+10);ctx.lineTo(0,y+6);ctx.lineTo(-10,y+10);ctx.fill();
  ctx.fillStyle="#49678e";ctx.beginPath();ctx.moveTo(0,y-6);ctx.lineTo(3,y+3);ctx.lineTo(-3,y+3);ctx.fill();
  const gate = gates[ring];
  const cue = gate ? (distance(gate.angle)<=gate.half ? "Passage ouvert" : "Passage fermé") : "En orbite";
  radar.dataset.open=String(Boolean(gate && distance(gate.angle)<=gate.half));
  if (id("cue").textContent!==cue) id("cue").textContent = cue;
  if (manual.checked && gate) {
    const label="Écart : "+Math.round(distance(gate.angle))+"° sur "+gate.half+"° permis";
    if(id("degrees").textContent!==label) id("degrees").textContent=label;
  } else if (id("degrees").textContent) id("degrees").textContent = "";
}
function advance(seconds) {
  for(const g of gates) g.angle = wrap(g.angle+seconds*g.speed);
  paint();
}
function tick(now) {
  if (phase!=="active" || manual.checked) return;
  if(shipY!==shipTo) {
    const fraction=Math.min(1,Math.max(0,(now-slideStart)/180));
    shipY=shipFrom+(shipTo-shipFrom)*(1-(1-fraction)**3);
  }
  advance(Math.min(.08, Math.max(0,(now-last)/1000)));
  last = now;
  frame = requestAnimationFrame(tick);
}
function resume() {
  phase = "active";
  notice = manual.checked ? "Avance le temps jusqu’à l’ouverture du passage." : "Appuie quand le passage est ouvert.";
  last = performance.now();
  update();
  if(!manual.checked) frame = requestAnimationFrame(tick);
}
function pause() {
  if (phase!=="active") return;
  cancelAnimationFrame(frame);
  phase="paused";
  shipY=shipTo;
  notice="Partie en pause.";
  update();
}
function act() {
  if (phase==="ready" || phase==="paused") return resume();
  if (phase==="won" || phase==="lost") return reset(phase==="won" ? (sector+1)%3 : sector);
  const gate = gates[ring];
  if (distance(gate.angle)<=gate.half) {
    ring++;
    shipFrom=shipY;shipTo=-stops[ring-1]-16;slideStart=performance.now();
    if(manual.checked || reducedMotion.matches || ring===gates.length) shipY=shipTo;
    feedback="pass";
    notice = "Anneau franchi. Repère la prochaine ouverture.";
    if (ring===gates.length) {
      phase="won";
      notice = sector===2 ? "Traversée réussie. Tu as quitté le dernier secteur !" : "Secteur traversé !";
    }
  } else {
    shields--;
    feedback="hit";
    gate.angle=wrap(gate.angle+105);
    notice="Impact. L’anneau a changé de position.";
    if(!shields) {phase="lost"; notice="Boucliers épuisés. Retente ce secteur.";}
  }
  if(phase!=="active") cancelAnimationFrame(frame);
  update();
}
function update() {
  const before=document.activeElement;
  id("sector").textContent = sectorNames[sector];
  id("sector-count").textContent=(sector+1)+" / 3";
  id("ring-progress").value=ring;
  id("shield-progress").value=shields;
  radar.dataset.feedback=feedback;
  id("flight-state").textContent={ready:"EN ATTENTE",active:"EN VOL",paused:"PAUSE",won:"SECTEUR FRANCHI",lost:"VOL INTERROMPU"}[phase];
  id("rings").textContent = ring+" / 5 anneaux";
  id("shields").textContent = shields+" bouclier"+(shields===1 ? "" : "s");
  id("action").textContent = {ready:"Décoller",active:"Traverser",paused:"Reprendre",
    lost:"Réessayer",won:sector===2 ? "Rejouer" : "Secteur suivant"}[phase];
  id("pause").disabled = phase!=="active";
  id("readout").setAttribute("aria-live", manual.checked ? "polite" : "off");
  id("step").hidden = !manual.checked;
  id("step").disabled = phase!=="active";
  id("info").textContent = notice;
  paint();
  if((before===id("pause")||before===id("step"))&&(before.disabled||before.hidden)) id("action").focus({preventScroll:true});
}
ctx.translate(250,250);
id("action").onclick = act;
id("step").onclick = ()=>{if(phase==="active" && manual.checked) advance(.1);};
id("pause").onclick = pause;
id("reset").onclick = ()=>reset(sector);
manual.onchange = ()=>{pause();update();};
reducedMotion.addEventListener("change",event=>{
  if(event.matches){manual.checked=true;pause();update();}
});
document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
document.addEventListener("keydown",event=>{
  if(event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
  const target=event.target;
  if(target!==document.body && ![id("action"),id("step"),id("pause"),id("reset")].includes(target)) return;
  if(event.repeat && ["Enter"," ","ArrowRight"].includes(event.key)) {
    if(event.target instanceof HTMLButtonElement || event.key==="ArrowRight") event.preventDefault();
    return;
  }
  if(event.key==="Enter" && event.target===document.body) {event.preventDefault();act();}
  if(event.key==="ArrowRight" && manual.checked && phase==="active") {
    event.preventDefault();advance(.1);
  }
  if(event.key==="Escape") pause();
});
reset(0);
