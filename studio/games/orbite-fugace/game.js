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
const manual = id("manual");
manual.checked = matchMedia("(prefers-reduced-motion: reduce)").matches;
function reset(level) {
  cancelAnimationFrame(frame);
  sector = level;
  shields = 3;
  ring = 0;
  phase = "ready";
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
  ctx.strokeStyle="#acbada";
  ctx.lineWidth=2;
  ctx.setLineDash([4,7]);
  ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(0,-230);ctx.stroke();
  ctx.setLineDash([]);
  gates.forEach((g,i)=>{
    const active = i===ring;
    arc(g.radius,g.angle+g.half,g.angle+360-g.half,
        i<ring ? "#263342" : active ? colors[i] : "#445472",active ? 14 : 6);
    if(active) {
      const open = distance(g.angle)<=g.half;
      ctx.fillStyle = open ? "#a3f7bf" : "#f5f6ff";
      ctx.beginPath();ctx.moveTo(0,-g.radius-12);
      ctx.lineTo(-8,-g.radius-25);ctx.lineTo(8,-g.radius-25);ctx.fill();
    }
  });
  const y = ring===0 ? 0 : -stops[ring-1]-16;
  ctx.fillStyle="#f1ecff";
  ctx.beginPath();ctx.moveTo(0,y-13);ctx.lineTo(10,y+10);ctx.lineTo(0,y+6);ctx.lineTo(-10,y+10);ctx.fill();
  const gate = gates[ring];
  const cue = gate ? (distance(gate.angle)<=gate.half ? "Passage ouvert" : "Passage fermé") : "En orbite";
  if (id("cue").textContent!==cue) id("cue").textContent = cue;
  if (manual.checked && gate) id("degrees").textContent = "Écart : "+Math.round(distance(gate.angle))+"° sur "+gate.half+"° permis";
  else if (id("degrees").textContent) id("degrees").textContent = "";
}
function advance(seconds) {
  for(const g of gates) g.angle = wrap(g.angle+seconds*g.speed);
  paint();
}
function tick(now) {
  if (phase!=="active" || manual.checked) return;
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
  notice="Partie en pause.";
  update();
}
function act() {
  if (phase==="ready" || phase==="paused") return resume();
  if (phase==="won" || phase==="lost") return reset(phase==="won" ? (sector+1)%3 : sector);
  const gate = gates[ring];
  if (distance(gate.angle)<=gate.half) {
    ring++;
    notice = "Anneau franchi. Repère la prochaine ouverture.";
    if (ring===gates.length) {
      phase="won";
      notice = sector===2 ? "Traversée réussie. Tu as quitté le dernier secteur !" : "Secteur traversé !";
    }
  } else {
    shields--;
    gate.angle=wrap(gate.angle+105);
    notice="Impact. L’anneau a changé de position.";
    if(!shields) {phase="lost"; notice="Boucliers épuisés. Retente ce secteur.";}
  }
  if(phase!=="active") cancelAnimationFrame(frame);
  update();
}
function update() {
  id("sector").textContent = sectorNames[sector];
  id("rings").textContent = ring+" / 5 anneaux";
  id("shields").textContent = shields+" bouclier"+(shields===1 ? "" : "s");
  id("action").textContent = {ready:"Décoller",active:"Traverser",paused:"Reprendre",
    lost:"Réessayer",won:sector===2 ? "Rejouer" : "Secteur suivant"}[phase];
  id("pause").disabled = phase!=="active";
  id("step").hidden = !manual.checked;
  id("step").disabled = phase!=="active";
  id("info").textContent = notice;
  paint();
}
ctx.translate(250,250);
id("action").onclick = act;
id("step").onclick = ()=>advance(.1);
id("pause").onclick = pause;
id("reset").onclick = ()=>reset(sector);
manual.onchange = ()=>{pause();update();};
document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
document.addEventListener("keydown",event=>{
  if(event.ctrlKey || event.altKey || event.metaKey || event.repeat) return;
  if(event.key==="Enter" && event.target===document.body) act();
  if(event.key==="ArrowRight" && manual.checked && phase==="active") {
    event.preventDefault();advance(.1);
  }
  if(event.key==="Escape") pause();
});
reset(0);
