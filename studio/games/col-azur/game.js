"use strict";
const byId=id=>document.getElementById(id);
const {stages,names,costs,gears,terrain,start,drafting,gain,legal,ride,result}=ColAzur;
const canvas=document.querySelector("canvas");
const ctx=canvas.getContext("2d");
const colors=["#ffe06a","#ff9f91","#9ceaff"];
const motion=matchMedia("(prefers-reduced-motion: reduce)");
let state=start(), paused=false, frame=0, shown=[0,0,0], from=[0,0,0], animStart=0;

function polygon(color, points){
  ctx.fillStyle=color;ctx.beginPath();
  points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.fill();
}
function draw(){
  ctx.fillStyle="#94d5d2";ctx.fillRect(0,0,840,408);
  ctx.fillStyle="#fff4bf";ctx.beginPath();ctx.arc(632,53,35,0,Math.PI*2);ctx.fill();
  for(let x=-80;x<900;x+=170){
    const y=25+Math.abs(x%73);
    polygon("#53989b",[[x-130,200],[x+60,y],[x+230,200]]);
    polygon("#347882",[[x+60,y],[x+75,200],[x+230,200]]);
    polygon("#fff9eb",[[x+19,y+(200-y)*.22],[x+60,y],[x+94,y+(200-y)*.2],[x+53,y+17]]);
  }
  ctx.fillStyle="#26394a";ctx.fillRect(0,132,840,276);
  ctx.fillStyle="#bac7cb";ctx.fillRect(0,132,840,4);
  const lead=Math.max(...shown), span=Math.max(14,lead-Math.min(...shown));
  shown.forEach((meter,i)=>{
    const x=710-520*(lead-meter)/span,y=202+i*88;
    ctx.strokeStyle="#8fa2ad";ctx.lineWidth=2;ctx.setLineDash([14,12]);
    ctx.beginPath();ctx.moveTo(20,y+22);ctx.lineTo(820,y+22);ctx.stroke();ctx.setLineDash([]);
    ctx.strokeStyle=colors[i];ctx.lineWidth=5;
    for(const dx of [-28,28]){
      ctx.beginPath();ctx.arc(x+dx,y,16,0,Math.PI*2);ctx.stroke();
    }
    ctx.lineJoin="round";ctx.lineCap="round";
    ctx.beginPath();
    for(const [a,b] of [[-28,0],[-10,-20],[0,0],[20,-20],[-10,-20],[6,-36],[25,-24],[28,0]]) ctx.lineTo(x+a,y+b);
    ctx.stroke();
    ctx.fillStyle=colors[i];ctx.beginPath();ctx.arc(x+12,y-45,8,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#142536";ctx.beginPath();ctx.arc(x-68,y-7,18,0,Math.PI*2);ctx.fill();
    ctx.fillStyle=colors[i];ctx.font="bold 22px system-ui";ctx.textAlign="center";ctx.fillText(String(i+1),x-68,y+1);
  });
}
function stopAnimation(){cancelAnimationFrame(frame);frame=0;shown=state.riders.map(r=>r.m);draw();}
function animate(){
  cancelAnimationFrame(frame);
  if(motion.matches||paused){stopAnimation();return;}
  from=shown.slice();animStart=performance.now();
  function tick(now){
    const t=Math.min(1,Math.max(0,(now-animStart)/340)),ease=1-(1-t)**3;
    shown=from.map((v,i)=>v+(state.riders[i].m-v)*ease);draw();
    frame=t<1?requestAnimationFrame(tick):0;
  }
  frame=requestAnimationFrame(tick);
}
function profile(){
  const target=byId("profile");target.replaceChildren();
  stages[state.course].forEach((s,i)=>{
    const item=document.createElement("span");item.className="sector";
    item.dataset.slope=String(s);item.dataset.status=i<state.turn?"done":i===state.turn?"current":"future";
    item.setAttribute("role","listitem");
    item.setAttribute("aria-label","Secteur "+(i+1)+", "+terrain(s)+(i<state.turn?", terminé":i===state.turn?", actuel":""));
    if(i===state.turn)item.setAttribute("aria-current","step");
    const number=document.createElement("span");number.textContent=i+1;number.className="sector-number";
    const line=document.createElement("span");line.className="slope-line";line.setAttribute("aria-hidden","true");
    item.append(line,number);target.append(item);
  });
}
function show(){
  const done=state.turn===12;
  const [human,nora,sami]=state.riders;
  byId("s0").textContent=Math.min(state.turn+1,12)+" / 12";
  byId("s1").textContent=human.e+" / 12";byId("energy").value=human.e;
  byId("s2").textContent=human.m+" m";
  const standings=byId("riders");standings.replaceChildren();
  state.riders.forEach((r,i)=>{
    const row=document.createElement("div");row.className="rider";row.dataset.rider=String(i);
    const label=document.createElement("span");label.textContent=(i+1)+". "+names[i];
    const distance=document.createElement("strong");distance.textContent=r.m+" m";
    const behind=Math.max(...state.riders.map(v=>v.m))-r.m;
    const rank=document.createElement("span");rank.textContent=behind?"+"+behind+" m":"En tête";
    row.append(label,distance,rank);standings.append(row);
  });
  const next=state.turn<11?" Puis "+terrain(stages[state.course][state.turn+1]).toLowerCase()+".":" Dernier secteur.";
  const final={win:"Victoire !",tie:"Égalité en tête.",loss:"Course perdue."}[result(state)];
  const draft=!done&&drafting(state,0)?" Aspiration : +1 m en roue libre ou au tempo.":"";
  byId("info").textContent=(done?final:paused?"Course en pause.":terrain(stages[state.course][state.turn])+"."+next+draft)+
   " Nora "+nora.m+" m, Sami "+sami.m+" m.";
  gears.forEach((label,g)=>{
    const b=byId("b"+g);b.disabled=paused||!legal(state,g);
    b.replaceChildren();
    const text=document.createElement("strong");text.textContent=label;
    const meters=document.createElement("span");meters.className="gain";meters.textContent=done?"":("+"+gain(state,0,g)+" m");
    const cost=document.createElement("small");cost.className="cost";cost.textContent=g===0?("+"+Math.min(3,12-human.e)+" énergie"):"−"+costs[g]+" énergie";
    b.append(text,meters,cost);
    b.setAttribute("aria-label",label+(done?"":", "+meters.textContent+", "+cost.textContent));
  });
  profile();
  byId("pause").textContent=paused?"Reprendre":"Pause";
  byId("pause").disabled=done;
  byId("reset").textContent=done?"Parcours suivant":"Recommencer";
  byId("retry").hidden=!done;
}
function changeCourse(course){
  state=start(course);paused=false;byId("course").value=String(course);stopAnimation();show();
}
function onRide(g){
  if(paused)return;
  const next=ride(state,g);if(!next)return;
  state=next;show();animate();
}
function pause(value=!paused){
  if(result(state))return;
  paused=value;if(paused)stopAnimation();show();
}
gears.forEach((_,g)=>byId("b"+g).onclick=()=>onRide(g));
byId("reset").onclick=()=>changeCourse(state.turn===12?(state.course+1)%stages.length:state.course);
byId("retry").onclick=()=>changeCourse(state.course);
byId("course").onchange=event=>changeCourse(Number(event.target.value));
byId("pause").onclick=()=>pause();
document.addEventListener("visibilitychange",()=>{if(document.hidden)pause(true);});
motion.addEventListener("change",()=>{if(motion.matches)stopAnimation();});
document.addEventListener("keydown",event=>{
  if(event.altKey||event.ctrlKey||event.metaKey||event.shiftKey)return;
  if(event.repeat && ["Enter"," ","1","2","3"].includes(event.key)){event.preventDefault();return;}
  if(event.target instanceof HTMLSelectElement || event.target instanceof HTMLInputElement)return;
  if(event.key==="Escape"){event.preventDefault();pause(true);}
  if(/^[123]$/.test(event.key)){event.preventDefault();onRide(Number(event.key)-1);}
});
changeCourse(0);
