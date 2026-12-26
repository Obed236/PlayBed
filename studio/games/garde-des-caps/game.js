"use strict";
const $ = id => document.getElementById(id);
const pieces = [
  {name:"Bastion", power:[0,5,0]},
  {name:"Vigie", power:[1,3,1]},
  {name:"Relais", power:[2,1,2]},
  {name:"Fanal", power:[1,2,1]}
];
const caps = ["Nord","Dune","Anse","Roc","Sud"];
const maps = [[2,3,5,3,2],[4,2,3,2,4],[1,5,3,5,1]];
let board, selected, weights, log, starter=0;
function influence(side) {
  return caps.map((_,i)=>side.reduce((sum,id,j)=>{
    if (id===null || Math.abs(i-j)>1) return sum;
    return sum+pieces[id].power[i-j+1];
  },0));
}
function scores(b) {
  const [a,z] = b.map(influence);
  return [a,z].map((row,side)=>row.reduce((sum,v,i)=>
    sum+(v>(side===0?z:a)[i]?weights[i]:0),0));
}
function actions(b,side) {
  const out=[];
  pieces.forEach((_,id)=>{
    if (!b[side].includes(id)) b[side].forEach((value,i)=>{
      if (value===null) out.push([id,i]);
    });
  });
  return out;
}
function place(b,side,[id,i]) {
  const next = b.map(row=>row.slice());
  next[side][i]=id;
  return next;
}
function evaluate(b) {
  const [a,z]=scores(b), [left,right]=b.map(influence);
  return 100*(z-a)+right.reduce((s,v,i)=>s+Math.sign(v-left[i])*Math.min(3,Math.abs(v-left[i])),0);
}
function search(b,side,depth,alpha,beta) {
  const moves=actions(b,side);
  if (!depth || !moves.length) return evaluate(b);
  let best=side===1 ? -Infinity : Infinity;
  for (const move of moves) {
    const score=search(place(b,side,move),1-side,depth-1,alpha,beta);
    if (side===1) {best=Math.max(best,score);alpha=Math.max(alpha,best);}
    else {best=Math.min(best,score);beta=Math.min(beta,best);}
    if (beta<=alpha) break;
  }
  return best;
}
function reply() {
  const moves=actions(board,1);
  if (!moves.length) return "";
  let best=-Infinity, choice;
  for(const move of moves) {
    const value=search(place(board,1,move),0,moves.length<=6?4:2,-Infinity,Infinity);
    if(value>best) {best=value;choice=move;}
  }
  board=place(board,1,choice);
  return "Le robot pose "+pieces[choice[0]].name+" sur "+caps[choice[1]]+".";
}
function draw(message) {
  const [a,z]=board.map(influence), [human,bot]=scores(board);
  $("score").textContent="Toi "+human+" · Robot "+bot;
  const done=actions(board,0).length===0;
  $("turn").textContent=done?"Fin de partie":"Tour "+(log.length+1)+" / 4";
  Array.from($("hand").children).forEach((button,id)=>{
    button.disabled=board[0].includes(id);
    button.setAttribute("aria-pressed",String(selected===id));
  });
  Array.from($("coast").children).forEach((button,i)=>{
    const label=side=>board[side][i]===null?"Libre":pieces[board[side][i]].name;
    button.className=a[i]>z[i]?"mine":a[i]<z[i]?"rival":"";
    button.disabled=done || board[0][i]!==null;
    const owner=a[i]>z[i]?"Toi":a[i]<z[i]?"Robot":"Neutre";
    button.replaceChildren();
    for(const text of [caps[i],weights[i]+" pts",label(1),z[i],owner,a[i],label(0)]) {
      const span=document.createElement("span");
      span.textContent=text;button.append(span);
    }
    button.setAttribute("aria-label",caps[i]+", "+weights[i]+" points. Robot : "+label(1)+
      ", force "+z[i]+". Toi : "+label(0)+", force "+a[i]+". Contrôle : "+owner);
  });
  $("undo").disabled=!log.length;
  $("info").textContent=done ? (human===bot?"Égalité.":human>bot?"Victoire !":"Défaite.")+
    " Score final : "+human+" à "+bot+". "+message : message+" Choisis un cap pour "+pieces[selected].name+".";
}
function play(i) {
  if(selected===null || board[0][i]!==null || board[0].includes(selected)) return;
  log.push({board,selected});
  board=place(board,0,[selected,i]);
  const message=reply();
  selected=pieces.findIndex((_,id)=>!board[0].includes(id));
  if(selected<0) selected=null;
  draw(message);
  ($("hand").querySelector('[aria-pressed="true"]') || $("again")).focus();
}
function reset() {
  weights=maps[$("map").selectedIndex];
  board=[Array(5).fill(null),Array(5).fill(null)];
  selected=0;log=[];
  draw(starter ? reply() : "À toi de commencer.");
}
pieces.forEach((piece,id)=>{
  const button=document.createElement("button");
  button.textContent=piece.name;
  const power=document.createElement("span");
  power.textContent=piece.power.join(" · ");
  button.append(power);
  button.onclick=()=>{selected=id;draw("");};
  $("hand").append(button);
});
caps.forEach((_,i)=>{
  const button=document.createElement("button");
  button.onclick=()=>play(i);$("coast").append(button);
});
$("map").onchange=reset;
$("undo").onclick=()=>{if(log.length){({board,selected}=log.pop());draw("Tour annulé.");}};
$("again").onclick=()=>{starter=1-starter;reset();};
$("reset").onclick=reset;
reset();
