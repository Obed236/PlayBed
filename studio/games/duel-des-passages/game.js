"use strict";
const A=window.Passages,el=id=>document.getElementById(id);
let state,cursor=32,action="move",anchor=null,side=null,timer=null,generation=0,message="",record=[0,0,0];
const board=el("board");
const dirLabels={N:"nord",E:"est",S:"sud",O:"ouest"};
const name=i=>state.mode==="local"?"Coureur "+(i===0?"A":"B"):i===0?"Toi (A)":"Robot (B)";
const locationText=i=>"ligne "+(Math.floor(i/A.SIZE)+1)+", colonne "+(i%A.SIZE+1);
const cells=Array.from({length:A.CELLS},(_,i)=>{
  const b=document.createElement("button");b.type="button";b.className="cell";b.dataset.index=String(i);
  const runners=document.createElement("span");runners.className="runners";runners.setAttribute("aria-hidden","true");
  for(let player=0;player<2;player++){
    const pawn=document.createElement("span");pawn.className="pawn "+(player===0?"a":"b");
    pawn.textContent=player===0?"A":"B";pawn.dataset.player=String(player);runners.append(pawn);
  }
  const dot=document.createElement("span");dot.className="move-dot";dot.setAttribute("aria-hidden","true");
  const coord=document.createElement("span");coord.className="coord";coord.textContent=(Math.floor(i/A.SIZE)+1)+"."+(i%A.SIZE+1);coord.setAttribute("aria-hidden","true");
  b.append(coord,dot,runners);
  for(const d of A.directions){
    const wall=document.createElement("i");wall.className="wall "+d.toLowerCase();wall.dataset.direction=d;
    wall.setAttribute("aria-hidden","true");b.append(wall);
  }
  b.addEventListener("click",()=>choose(i));
  b.addEventListener("focus",()=>{cursor=i;updateTab();});
  b.addEventListener("keydown",event=>{
    const d={ArrowLeft:-1,ArrowRight:1,ArrowUp:-A.SIZE,ArrowDown:A.SIZE}[event.key];
    if(d===undefined)return;event.preventDefault();
    if((d===-1&&cursor%A.SIZE===0)||(d===1&&cursor%A.SIZE===A.SIZE-1))return;
    const target=cursor+d;
    if(target>=0&&target<A.CELLS){cursor=target;updateTab();cells[target].focus();}
  });
  board.append(b);return b;
});
const sides=Array.from(document.querySelectorAll("[data-dir]"));
const available=()=>state.status==="playing"&&!(state.mode==="solo"&&state.player===1);
const canWall=()=>available()&&state.barriers[state.player]>0;
function updateTab(){cells.forEach((b,i)=>b.tabIndex=i===cursor?0:-1);}
function wallState(){
  if(anchor===null||side===null)return null;
  const edge=A.edgeFor(anchor,side);
  return {edge,...A.wallPreview(state,edge)};
}
function barrierMessage(p){
  if(!p)return "";
  if(p.ok)return "Passage valide : A "+p.distances[0]+" pas, B "+p.distances[1]+" pas.";
  return {route:"Refusé : il faut garder un chemin pour les deux coureurs.",occupied:"Ce passage est déjà fermé.",
    edge:"Ce côté est au bord de la place.",stock:"Il ne reste aucune barrière.",finished:"La manche est terminée."}[p.reason]||"Passage impossible.";
}
function draw(){
  const active=available(),legal=new Set(active&&action==="move"?A.legalMoves(state):[]),p=wallState();
  const dist=A.distances(state),status=state.status;
  for(let i=0;i<2;i++){
    el("name"+i).textContent=name(i);el("steps"+i).textContent=dist[i];
    el("stock"+i).textContent=state.barriers[i]+" barrière"+(state.barriers[i]===1?"":"s");
    el("card"+i).dataset.current=status==="playing"&&state.player===i?"yes":"no";
  }
  el("round").textContent=Math.min(A.MAX_ROUNDS,Math.floor(state.ply/2)+(status==="playing"?1:0))+" / "+A.MAX_ROUNDS;
  el("starter").textContent="Départ : "+name(state.starter);
  el("turn").textContent=status!=="playing"?"Manche terminée":
    state.pending!==null?"Dernier tour : "+name(state.player)+" peut encore égaliser.":
    active?"Tour : "+name(state.player):"Le robot prépare son passage.";
  const selectedEdge=p?.edge??-1;
  cells.forEach((b,i)=>{
    const has=state.pos.map(x=>x===i);
    b.querySelectorAll("[data-player]").forEach((pawn,j)=>pawn.hidden=!has[j]);
    b.dataset.occupied=has.filter(Boolean).length;
    b.dataset.legal=legal.has(i)?"yes":"no";
    b.dataset.selected=active&&action==="wall"&&anchor===i?"yes":"no";
    b.dataset.goal=i<A.SIZE?"a":i>=A.CELLS-A.SIZE?"b":"none";
    b.dataset.last=state.last?.type==="move"&&state.last.to===i?"yes":"no";
    b.setAttribute("aria-disabled",String(!active||(action==="move"&&!legal.has(i))));
    let closed=[];
    b.querySelectorAll(".wall").forEach(wall=>{
      const d=wall.dataset.direction,id=A.edgeFor(i,d);
      const isClosed=id>=0&&state.walls[id];
      wall.dataset.state=isClosed?"closed":selectedEdge>=0&&id===selectedEdge&&active&&action==="wall"?(p?.ok?"preview":"invalid"):"open";
      wall.dataset.last=state.last?.type==="wall"&&state.last.edge===id?"yes":"no";
      if(isClosed)closed.push(dirLabels[d]);
    });
    let text=locationText(i)+(has[0]?", coureur A":"")+(has[1]?", coureur B":"");
    if(i<A.SIZE)text+=", sortie A";
    else if(i>=A.CELLS-A.SIZE)text+=", sortie B";
    if(closed.length)text+=", passages fermés : "+closed.join(", ");
    if(legal.has(i))text+=", déplacement possible";
    if(active&&action==="wall"&&anchor===i)text+=", case sélectionnée";
    b.setAttribute("aria-label",text);
  });
  updateTab();
  el("move").setAttribute("aria-pressed",String(action==="move"));
  el("barrier").setAttribute("aria-pressed",String(action==="wall"));
  el("move").disabled=!active;el("barrier").disabled=!canWall();
  el("wallpanel").hidden=action!=="wall";
  el("guidance").textContent=status!=="playing"?"La manche est terminée. Rejoue pour une revanche.":!active?"Le prochain tour se prépare.":action==="move"?
    "Choisis une case marquée pour avancer.":"Choisis une case et un côté à fermer.";
  el("anchor").textContent=anchor===null?"Aucune case sélectionnée.":"Case choisie : "+locationText(anchor)+".";
  sides.forEach(b=>{
    const d=b.dataset.dir,id=anchor===null?-1:A.edgeFor(anchor,d);
    b.disabled=!canWall()||anchor===null||id===-1;
    b.setAttribute("aria-pressed",String(side===d));
    b.setAttribute("aria-label","Fermer le côté "+dirLabels[d]+(anchor===null?"":" de la "+locationText(anchor)));
  });
  el("preview").textContent=barrierMessage(p);
  el("confirm").disabled=!canWall()||!p?.ok;
  el("result").dataset.state=status;
  el("info").textContent=status==="draw"?"Manche nulle.":status==="won"?
    (state.mode==="solo"?"Victoire !":"Victoire du coureur A !"):status==="lost"?
    (state.mode==="solo"?"Le robot gagne la manche.":"Victoire du coureur B !"):
    message||"À toi de tracer ton chemin.";
  el("record").textContent="Manches gagnées : A "+record[0]+" / B "+record[1]+" / Nuls "+record[2];
}
function choose(i){
  if(!available())return;
  cursor=i;
  if(action==="wall"){
    anchor=i;side=null;draw();cells[i].focus({preventScroll:true});return;
  }
  if(!A.legalMoves(state).includes(i)){
    message="Choisis une case voisine accessible, marquée d’un point.";draw();return;
  }
  perform({type:"move",to:i});
}
function modeAction(next){
  if(!available()||(next==="wall"&&!canWall()))return;
  action=next;anchor=next==="wall"?state.pos[state.player]:null;side=null;
  cursor=state.pos[state.player];draw();
  cells[cursor].focus({preventScroll:true});
}
function selectSide(d){
  if(!canWall()||anchor===null)return;
  side=d;draw();
}
function resetChoice(){action="move";anchor=null;side=null;}
function perform(a){
  if(!available())return;
  const result=A.apply(state,a);
  if(result.reason==="refused")return;
  state=result.state;afterMove();
}
function afterMove(){
  resetChoice();
  const last=state.last;
  message=last.type==="move"?name(last.player)+" avance vers la "+locationText(last.to)+".":name(last.player)+" ferme un passage.";
  if(state.status!=="playing"){
    record[state.winner===null?2:state.winner]++;draw();
    el("reset").focus({preventScroll:true});return;
  }
  cursor=state.pos[state.player];draw();
  if(available())cells[cursor].focus({preventScroll:true});
  else scheduleRobot();
}
function scheduleRobot(){
  if(available()||state.status!=="playing")return;
  const epoch=generation;
  timer=setTimeout(()=>{
    if(epoch!==generation||state.mode!=="solo"||state.player!==1||state.status!=="playing")return;
    timer=null;
    const out=A.playRobot(state);
    if(out.reason==="refused"){
      message="La partie ne peut pas continuer. Rejoue pour recommencer.";draw();return;
    }
    state=out.state;afterMove();
  },matchMedia("(prefers-reduced-motion: reduce)").matches?0:160);
}
function reset(replay){
  if(timer!==null)clearTimeout(timer);timer=null;generation++;
  const first=replay&&state?1-state.starter:0;
  if(!replay)record=[0,0,0];
  const seed=Math.floor(Math.random()*4294967296);
  state=A.start(Number(el("scenario").value),el("mode").value,seed,first);
  resetChoice();cursor=state.pos[state.player];
  message="Chaque pas et chaque barrière comptent.";draw();
  if(!available())scheduleRobot();
}
A.scenarios.forEach((s,i)=>el("scenario").add(new Option(s.name,i)));
el("scenario").addEventListener("change",()=>reset(false));
el("mode").addEventListener("change",()=>reset(false));
el("reset").addEventListener("click",()=>reset(true));
el("move").addEventListener("click",()=>modeAction("move"));
el("barrier").addEventListener("click",()=>modeAction("wall"));
sides.forEach(b=>b.addEventListener("click",()=>selectSide(b.dataset.dir)));
el("confirm").addEventListener("click",()=>{
  const p=wallState();
  if(p?.ok)perform({type:"wall",edge:p.edge});
});
reset(false);
