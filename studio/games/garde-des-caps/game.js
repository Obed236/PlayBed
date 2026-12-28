"use strict";
const $ = id => document.getElementById(id);
const {pieces,caps,maps,emptyBoard,influence,scores,actions,place,choose}=GardeCaps;
let board, selected, weights, log, starter=0, lastHuman=null, lastRobot=null;
function reply() {
  const choice=choose(board,weights);
  if(!choice) return "";
  board=place(board,1,choice);
  lastRobot=choice[1];
  return "Le robot pose "+pieces[choice[0]].name+" sur "+caps[choice[1]]+".";
}
function draw(message, animate=false) {
  const [a,z]=board.map(influence), [human,bot]=scores(board,weights);
  $("human-score").textContent=human;
  $("robot-score").textContent=bot;
  $("neutral-score").textContent=weights.reduce((sum,n)=>sum+n,0)-human-bot;
  $("human-score").closest(".score-card").dataset.leading=String(human>bot);
  $("robot-score").closest(".score-card").dataset.leading=String(bot>human);
  const done=actions(board,0).length===0;
  $("turn").textContent=done?"Fin de partie":"Tour "+(log.length+1)+" / 4";
  Array.from($("hand").children).forEach((button,id)=>{
    button.disabled=board[0].includes(id);
    button.setAttribute("aria-pressed",String(selected===id));
  });
  Array.from($("coast").children).forEach((button,i)=>{
    const label=side=>board[side][i]===null?"Libre":pieces[board[side][i]].name;
    button.className=a[i]>z[i]?"mine":a[i]<z[i]?"rival":"neutral";
    button.dataset.placed=lastHuman===i?"human":"";
    button.dataset.reply=lastRobot===i?"robot":"";
    button.disabled=done || board[0][i]!==null;
    const owner=a[i]>z[i]?"Toi":a[i]<z[i]?"Robot":"Neutre";
    button.replaceChildren();
    for(const text of [caps[i],weights[i]+" pts",label(1),z[i],owner,a[i],label(0)]) {
      const span=document.createElement("span");
      span.textContent=text;button.append(span);
      if(animate && ((i===lastRobot&&button.children.length===3)||(i===lastHuman&&button.children.length===7))) span.className="new-post";
    }
    button.setAttribute("aria-label",caps[i]+", "+weights[i]+" points. Robot : "+label(1)+
      ", force "+z[i]+". Toi : "+label(0)+", force "+a[i]+". Contrôle : "+owner);
  });
  $("undo").disabled=!log.length;
  $("info").textContent=done ? (human===bot?"Égalité.":human>bot?"Victoire !":"Défaite.")+
    " Score final : "+human+" à "+bot+". "+message : message+" Choisis un cap pour "+pieces[selected].name+".";
}
function play(i) {
  if(selected===null) return;
  const next=place(board,0,[selected,i]);
  if(!next) return;
  log.push({board,selected,lastHuman,lastRobot});
  board=next;lastHuman=i;lastRobot=null;
  const message=reply();
  selected=pieces.findIndex((_,id)=>!board[0].includes(id));
  if(selected<0) selected=null;
  draw(message,true);
  ($("hand").querySelector('[aria-pressed="true"]') || $("again")).focus();
}
function reset() {
  weights=maps[$("map").selectedIndex];
  board=emptyBoard();lastHuman=null;lastRobot=null;
  selected=0;log=[];
  draw(starter ? reply() : "À toi de commencer.",Boolean(starter));
}
pieces.forEach((piece,id)=>{
  const button=document.createElement("button");
  button.textContent=piece.name;
  const power=document.createElement("span");
  power.textContent=piece.power.join(" · ");
  button.append(power);
  button.setAttribute("aria-label",piece.name+", force gauche "+piece.power[0]+", sur place "+piece.power[1]+", droite "+piece.power[2]);
  button.onclick=event=>{
    if(board[0].includes(id)) return;
    selected=id;draw("");
    // Native keyboard/assistive activation has detail 0; a pointer choice
    // must not unexpectedly scroll the page back to the coast.
    if(event?.detail===0) Array.from($("coast").children).find(cap=>!cap.disabled)?.focus({preventScroll:true});
  };
  $("hand").append(button);
});
caps.forEach((_,i)=>{
  const button=document.createElement("button");
  button.onclick=()=>play(i);$("coast").append(button);
});
$("map").onchange=reset;
$("undo").onclick=()=>{if(log.length){
  const before=document.activeElement;
  ({board,selected,lastHuman,lastRobot}=log.pop());draw("Tour annulé.");
  if(before===$("undo") && before.disabled) ($("hand").querySelector('[aria-pressed="true"]')||$("reset")).focus({preventScroll:true});
}};
$("again").onclick=()=>{starter=1-starter;reset();};
$("reset").onclick=reset;
reset();
