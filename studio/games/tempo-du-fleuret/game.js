"use strict";
const A=window.TempoFleuret,el=id=>document.getElementById(id),reduced=matchMedia("(prefers-reduced-motion: reduce)");
let state, animations=[];
const reasons={distance:"Pas de touche.",priorite:"Deux fentes : l'initiative départage.",riposte:"Parade et riposte.",fente:"Fente à portée.",feinte:"La feinte déjoue la parade.","hors-portee":"Fente hors de portée."};
function stopAnimations(){for(const item of animations)item.cancel();animations=[];}
function revealMove(i,action,scored){
  if(reduced.matches)return;
  const dir=i===0?1:-1;
  // Brief symbolic feedback for the commands, not instruction in fencing technique.
  const nudges={avance:[8,0],retrait:[-8,0],fente:[scored?18:12,0],parade:[-4,-3],feinte:[6,-2]};
  const [x,y]=nudges[action],middle={translate:(dir*x)+"px "+y+"px"};
  const frames=[{translate:"0px 0px"},middle];
  if(action==="feinte")frames.push({translate:(-dir*3)+"px 0px"});
  frames.push({translate:"0px 0px"});
  animations.push(el("fighter"+i).querySelector(".body").animate(frames,{duration:260,easing:"ease-out"}));
}
function draw(reveal=false){
  stopAnimations();
  el("score0").textContent=state.score[0];el("score1").textContent=state.score[1];
  el("round").textContent=Math.min(A.LIMIT,state.turn+(state.status==="playing"?1:0))+" / "+A.LIMIT;
  el("distance").textContent="Distance : "+state.distance+" / 4"+(state.distance<=2?" (à portée)":" (loin)");
  el("distance-meter").dataset.distance=String(state.distance);
  el("priority").textContent="Initiative : "+(state.priority===0?"toi":"adversaire");
  el("priority").dataset.player=String(state.priority);
  el("human-rest").textContent=state.rest[0]?"Toi : récupération":"Toi : prêt";
  el("opponent-rest").textContent=state.rest[1]?"Adversaire en récupération":"Adversaire prêt";
  el("human-rest").dataset.rest=String(state.rest[0]);el("opponent-rest").dataset.rest=String(state.rest[1]);
  el("piste").dataset.distance=String(state.distance);
  const last=state.last;
  for(let i=0;i<2;i++){
    const f=el("fighter"+i);f.dataset.point=String(last?.point===i);f.dataset.action=last?last.moves[i]:"garde";
    if(last&&reveal)revealMove(i,last.moves[i],last.point===i);
  }
  el("human-last").textContent=last?A.LABELS[last.moves[0]]:"En garde";
  el("robot-last").textContent=last?A.LABELS[last.moves[1]]:"En garde";
  let outcome=last?reasons[last.reason]+(last.point===null?"":last.point===0?" Touche pour toi.":" Touche pour l'adversaire."):"Choisis une action. Les choix seront révélés ensemble.";
  if(last?.regroup)outcome+=" La piste se resserre à distance 1.";
  el("moves").textContent=outcome;
  for(const a of A.ACTIONS)el(a).disabled=!A.legal(state,0).includes(a);
  el("retrait").querySelector("small").textContent=state.distance===4?"2 · Limite de piste":"2 · Élargir la distance";
  el("fente").dataset.inRange=String(state.distance<=2&&!state.rest[0]);
  el("fente").querySelector("small").textContent=state.rest[0]?"3 · Récupération":state.distance===4?"3 · Hors portée":state.distance===3?"3 · Si l'autre avance":"3 · Toucher à portée";
  el("result").dataset.state=state.status;
  const score=state.score.join(" à ");
  const terminal=state.status==="won"?"Victoire ! "+score:state.status==="lost"?"Défaite. "+score:state.status==="draw"?"Égalité. "+score:null;
  el("result-title").textContent=terminal||"Choisis le prochain mouvement.";
  const advice=state.rest[0]?"Récupération : choisis un autre mouvement.":state.distance===4?"Hors portée, rapproche-toi.":state.distance===3?"Un rapprochement peut ouvrir la portée.":"À portée avant les mouvements.";
  el("advice").textContent=terminal?"":advice;
  // Single atomic announcement includes the simultaneous reveal and outcome.
  el("info").textContent=(last?"Échange "+state.turn+". Toi : "+A.LABELS[last.moves[0]]+". Adversaire : "+A.LABELS[last.moves[1]]+". "+outcome+" ":"")+(terminal||("Score "+score+". "+el("distance").textContent+". "+el("priority").textContent+". "+el("opponent-rest").textContent+". "+advice));
}
function reset(){state=A.start((Math.random()*4294967296)>>>0);draw();el("avance").focus({preventScroll:true});}
function play(a){
  const outcome=A.play(state,a);if(outcome.reason==="refused")return;
  state=outcome.state;draw(true);
  if(state.status!=="playing")el("restart").focus({preventScroll:true});
  else if(document.activeElement?.disabled)el("avance").focus({preventScroll:true});
}
for(const a of A.ACTIONS)el(a).addEventListener("click",()=>play(a));
el("restart").addEventListener("click",reset);
document.addEventListener("keydown",event=>{
  if(event.ctrlKey||event.metaKey||event.altKey||event.repeat||! /^[1-5]$/.test(event.key))return;
  if(event.target.closest?.("input,textarea,select,[contenteditable]"))return;
  event.preventDefault();play(A.ACTIONS[Number(event.key)-1]);
});
reduced.addEventListener?.("change",()=>{if(reduced.matches)stopAnimations();});
window.addEventListener("pagehide",stopAnimations);
state=A.start((Math.random()*4294967296)>>>0);draw();
