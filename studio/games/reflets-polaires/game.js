"use strict";
const api = window.Reflets;
const el = id => document.getElementById(id);
const letters=["A","B"];
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
const grid = el("grid");
const cells = Array.from({length:25},()=>{
  const cell=document.createElement("div");
  cell.setAttribute("role","img");
  grid.append(cell);
  return cell;
});
const pieces=letters.map((letter,index)=>{
  const piece=document.createElement("strong");
  piece.textContent=letter;
  piece.className="explorer t"+index;
  piece.setAttribute("aria-hidden","true");
  return piece;
});
const moves=[...document.querySelectorAll("[data-dir]")];
let state=api.start();
const coords=square=>"ligne "+(1+Math.floor(square/5))+", colonne "+(1+square%5);
function draw(message="",animate=false) {
  const level=api.levels[state.index];
  const remaining=level.limit-state.history.length;
  const oldRects=pieces.map(piece=>piece.isConnected?piece.getBoundingClientRect():null);
  for(const piece of pieces)piece.getAnimations().forEach(animation=>animation.cancel());
  el("count").textContent=remaining;
  for(let n=0;n<25;n++){
    const cell=cells[n],goal=level.goal.indexOf(n), token=state.positions.indexOf(n);
    cell.className=level.walls.includes(n)?"ice":"snow";
    cell.replaceChildren();
    if(goal>=0){
      const target=document.createElement("span");
      target.textContent=letters[goal];
      target.className="goal t"+goal;
      target.setAttribute("aria-hidden","true");
      cell.append(target);
    }
    if(token>=0)cell.append(pieces[token]);
    cell.classList.toggle("arrived",goal>=0&&goal===token);
    cell.setAttribute("aria-label",[coords(n),level.walls.includes(n)?"glace":"passage",
      goal>=0?"abri "+letters[goal]:"",token>=0?"explorateur "+letters[token]:""].filter(Boolean).join(", "));
  }
  if(animate&&!reduced.matches){
    pieces.forEach((piece,i)=>{
      const before=oldRects[i], after=piece.getBoundingClientRect();
      if(before&&(before.x!==after.x||before.y!==after.y))
        piece.animate([{transform:"translate("+(before.x-after.x)+"px,"+(before.y-after.y)+"px)"},
          {transform:"translate(0,0)"}],{duration:190,easing:"cubic-bezier(.2,.8,.2,1)"});
    });
  }
  const done=state.status!=="playing";
  for(const button of moves)button.disabled=done;
  el("undo").disabled=!state.history.length;
  el("next").hidden=state.status!=="won"||state.index===api.levels.length-1;
  el("result").dataset.state=state.status;
  const positions=" A : "+coords(state.positions[0])+". B : "+coords(state.positions[1])+".";
  el("info").textContent=state.status==="won"?
    (state.index===api.levels.length-1?"Dernière traversée réussie !":"Mission réussie !")+
      " Les deux explorateurs sont à l’abri en "+state.history.length+" coups.":
    state.status==="lost"?"Mission perdue. Plus de coups. Annule ou recommence."+positions:
    (message||"A suit tes flèches. B inverse la gauche et la droite.")+positions+" "+remaining+" coups restants.";
}
function act(key){
  const next=api.move(state,key);
  if(next.reason==="unavailable")return;
  state=next.state;
  const message=next.reason==="collision"?"Collision évitée. Aucun coup utilisé.":
    next.reason==="blocked"?"Les deux explorateurs sont bloqués. Aucun coup utilisé.":"";
  draw(message,next.reason==="moved");
  if(state.status!=="playing"){
    const fallback=state.status==="won"&&!el("next").hidden?el("next"):el("undo");
    fallback.focus();
  }
}
function reset(index=state.index){
  state=api.start(index);
  el("level").value=String(index);
  draw();
}
api.levels.forEach((_,i)=>el("level").add(new Option("Banquise "+(i+1),i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("undo").addEventListener("click",()=>{state=api.undo(state);draw("Dernier coup annulé.",true);if(el("undo").disabled)el("reset").focus();});
el("next").addEventListener("click",()=>{if(state.status==="won"&&state.index<api.levels.length-1){reset(state.index+1);el("level").focus();}});
moves.forEach(b=>b.addEventListener("click",()=>act(b.dataset.dir)));
document.addEventListener("keydown",event=>{
  if(state.status!=="playing" || !Object.hasOwn(api.directions,event.key) || event.target.closest("select,input,textarea,[contenteditable],summary,details,a[href]") ||
     event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
  event.preventDefault();
  if(!event.repeat)act(event.key);
});
reset();
