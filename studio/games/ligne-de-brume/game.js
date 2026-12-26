"use strict";
const api=window.Ligne;
const el=id=>document.getElementById(id);
const canvas=el("water"),ctx=canvas.getContext("2d");
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
const buttons=[0,1,2].map(i=>el("b"+i));
const names=["Mouliner","Freiner","Rendre du fil"];
let state=api.ready(),timer=null;
function stop(){if(timer!==null){clearInterval(timer);timer=null;}}
function reset(){stop();state=api.ready();render();}
function pause(){
  if(state.phase!=="active")return;
  stop();state=api.pause(state);render();
}
function start(){
  if(state.phase==="active"){pause();return;}
  if(document.hidden)return;
  stop();state=api.start(state);
  if(!el("step").checked)timer=setInterval(tick,250);
  render();
}
function act(i){
  if(state.phase!=="active")return;
  state=api.action(state,i);
  if(el("step").checked)tick();
  else render();
}
function tick(){
  if(document.hidden){pause();return;}
  const previous=state.phase;
  state=api.tick(state);
  if(state.phase!=="active")stop();
  render();
  if(previous==="active"&&state.phase!=="active")el("start").focus();
}
function rounded(x,y,w,h,r){ctx.beginPath();if(typeof ctx.roundRect==="function")ctx.roundRect(x,y,w,h,r);else ctx.rect(x,y,w,h);}
function draw(){
  const sky=ctx.createLinearGradient(0,0,0,160);
  sky.addColorStop(0,"#29384e");sky.addColorStop(1,"#86acaf");
  ctx.fillStyle=sky;ctx.fillRect(0,0,840,336);
  ctx.fillStyle="#ffdf9a";ctx.beginPath();ctx.arc(652,64,43,0,Math.PI*2);ctx.fill();
  for(let layer=0;layer<2;layer++){
    ctx.fillStyle=layer?"#365f6e":"#587987";
    ctx.beginPath();ctx.moveTo(0,164);
    for(let i=0;i<17;i++)ctx.lineTo(i*56,94+layer*21+Math.sin(i*1.14+layer)*23);
    ctx.lineTo(840,164);ctx.closePath();ctx.fill();
  }
  const water=ctx.createLinearGradient(0,132,0,336);
  water.addColorStop(0,"#557f8b");water.addColorStop(1,"#0c344c");
  ctx.fillStyle=water;ctx.fillRect(0,132,840,204);
  ctx.fillStyle="#f6d5a333";
  for(let i=0;i<10;i++)ctx.fillRect(580+i%3*15,140+i*13,150-i*11,2);
  for(let i=0;i<38;i++){
    ctx.fillStyle="#b9dbe04a";ctx.fillRect((i*177)%840,142+(i*31)%176,18+i%22,2);
  }
  // Wooden jetty and rod, with the line visibly responding to tension.
  ctx.fillStyle="#182b35";rounded(0,108,124,23,4);ctx.fill();ctx.fillRect(25,126,14,94);ctx.fillRect(89,126,14,80);
  ctx.strokeStyle="#b77c48";ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(0,110);ctx.lineTo(120,110);ctx.stroke();
  ctx.strokeStyle="#ffcf39";ctx.lineWidth=7;ctx.lineCap="round";
  ctx.beginPath();ctx.moveTo(96,114);ctx.quadraticCurveTo(146,52,219,43);ctx.stroke();
  ctx.fillStyle="#b9c9dc";ctx.beginPath();ctx.arc(103,106,9,0,Math.PI*2);ctx.fill();
  const x=225+(state.line/4)*11, y=195+(reduced.matches?0:Math.sin(state.ticks*.35)*17);
  if(state.phase!=="won"){
    ctx.strokeStyle="#eff7fc";ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(219,43);
    ctx.quadraticCurveTo(240,265-Math.max(0,Math.min(100,state.tension))*1.65,x-42,y);ctx.stroke();
    ctx.fillStyle=["#86e4c4","#f6c184","#f6a287"][Math.min(2,state.caught)];
    ctx.beginPath();ctx.ellipse(x,y,47,24,-.12,0,Math.PI*2);ctx.fill();
    ctx.beginPath();ctx.moveTo(x+31,y-4);ctx.lineTo(x+75,y-28);ctx.lineTo(x+72,y+23);ctx.closePath();ctx.fill();
    ctx.fillStyle="#d1f6e099";ctx.beginPath();ctx.moveTo(x-3,y+1);ctx.lineTo(x+24,y+22);ctx.lineTo(x+25,y-3);ctx.closePath();ctx.fill();
    ctx.fillStyle="#17384b";ctx.beginPath();ctx.arc(x-29,y-4,5,0,Math.PI*2);ctx.fill();
    ctx.strokeStyle="#203d4e";ctx.lineWidth=2;ctx.beginPath();ctx.arc(x-18,y,9,-1.1,1.1);ctx.stroke();
  } else {
    ctx.fillStyle="#ffe28b";ctx.font="bold 42px system-ui";ctx.textAlign="center";ctx.fillText("3 prises réussies",480,220);ctx.textAlign="start";
  }
}
function outcome(){
  if(state.phase==="paused")return "En pause. La ligne ne bouge plus.";
  if(state.phase==="won")return "Victoire ! Tu as ramené les trois poissons.";
  if(state.phase==="lost")return (state.last.kind==="slack"?"Fil détendu.":"Fil cassé.")+" Partie perdue.";
  if(state.last?.kind==="catch")return "Prise réussie ! Lance la ligne pour le prochain poisson.";
  if(state.last)return (state.last.kind==="slack"?"Fil détendu.":"Fil cassé.")+" Tu peux retenter cette prise.";
  return "Choisis ton mode puis lance la ligne.";
}
function render(){
  const active=state.phase==="active",pull=api.current(state);
  const cue=["Accalmie","Calme","Ruée"][pull+1];
  const distance=(state.line/4).toLocaleString("fr-FR")+" m";
  el("s0").textContent=state.caught+" / 3";
  el("loss").textContent=state.lost+" / 2";
  el("s1").textContent=state.tension;
  el("s2").textContent=distance;
  el("gauge").value=Math.max(0,Math.min(100,state.tension));
  el("gauge").setAttribute("aria-valuetext",String(state.tension)+", zone sûre de 10 à 90");
  el("cue").textContent=active?cue:state.phase==="paused"?"En pause":"Ligne à l’arrêt";
  el("cue").dataset.pull=active?String(pull):"none";
  el("action-label").textContent=active?names[state.mode]:state.phase==="paused"?names[state.mode]:"Choisis une action";
  const tip=state.tension>=70?"Rends du fil.":state.tension<=30?"Mouline.":"";
  const status=active?cue+". "+tip:outcome();
  let info=status+" Prises perdues "+state.lost+" / 2.";
  if(active&&el("step").checked)info+=" Tension "+state.tension+". Fil restant "+distance+".";
  if(el("info").textContent!==info)el("info").textContent=info;
  el("result").dataset.state=state.phase;
  el("start").textContent={ready:"Lancer",paused:"Reprendre",active:"Pause",won:"Rejouer",lost:"Rejouer"}[state.phase];
  el("step").disabled=active||state.phase==="paused";
  buttons.forEach((b,i)=>{b.disabled=!active;b.setAttribute("aria-pressed",String(active&&state.mode===i));});
  draw();
}
buttons.forEach((b,i)=>b.addEventListener("click",()=>act(i)));
el("start").addEventListener("click",start);
el("reset").addEventListener("click",reset);
el("step").checked=reduced.matches;
document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
document.addEventListener("keydown",e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.repeat||e.target.closest("input,textarea,select,[contenteditable]"))return;
  if(/^[123]$/.test(e.key)){e.preventDefault();act(Number(e.key)-1);}
  if(e.key==="Escape"){e.preventDefault();pause();}
});
reset();
