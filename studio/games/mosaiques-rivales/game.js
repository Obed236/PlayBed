"use strict";
const A=window.Mosaiques,el=id=>document.getElementById(id);
let state,slot=0,rotation=0,anchor=null,cursor=0,timer=null,generation=0,message="",shownMove=null;
const board=el("board"),pieces=el("pieces");
const cells=Array.from({length:36},(_,i)=>{
 const b=document.createElement("button");b.type="button";b.className="cell";b.dataset.index=String(i);
 b.addEventListener("click",()=>choose(i));
 b.addEventListener("focus",()=>{cursor=i;updateTab();});
 b.addEventListener("keydown",event=>{
  const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-6,ArrowDown:6}[event.key];
  if(delta===undefined)return;event.preventDefault();
  const next=cursor+delta;if((delta===-1&&cursor%6===0)||(delta===1&&cursor%6===5))return;if(next>=0&&next<36){cursor=next;updateTab();cells[next].focus();}
 });
 board.append(b);return b;
});
const available=()=>state.status==="playing"&&!(state.mode==="solo"&&state.player===1);
const name=i=>state.mode==="local"?"Joueur "+(i+1):i===0?"Toi":"Robot";
const tile=(ink,ghost=false)=>{const s=document.createElement("i");s.className="tile ink"+ink+(ghost?" ghost":"");s.setAttribute("aria-hidden","true");return s;};
function updateTab(){cells.forEach((b,i)=>b.tabIndex=i===cursor?0:-1);}
function draw(){
 const active=available(),preview=anchor===null?null:A.preview(state,slot,Math.floor(anchor/6),anchor%6,rotation);
 el("name0").textContent=name(0);el("name1").textContent=name(1);
 el("p0").dataset.current=state.status==="playing"&&state.player===0?"yes":"no";
 el("p1").dataset.current=state.status==="playing"&&state.player===1?"yes":"no";
 el("score0").textContent=state.score[0];el("score1").textContent=state.score[1];
 el("turn").textContent=Math.min(A.LIMIT,state.turn+(state.status==="playing"?1:0))+" / "+A.LIMIT;
 el("active").textContent=state.status==="playing"?(active?"Tour : "+name(state.player):"Le robot choisit une pièce."):"Partie terminée";
 const fresh=state.last!==shownMove;shownMove=state.last;
 const forecast=preview?preview.patterns.flatMap(p=>p.cells):[];
 const ghost=active&&anchor!==null?A.cells(state,slot,Math.floor(anchor/6),anchor%6,rotation):[];
 const last=state.last?state.last.placed.map(t=>t.r*6+t.c):[], patterns=state.last?state.last.patterns.flatMap(p=>p.cells):[];
 cells.forEach((b,i)=>{
  const ink=state.board[i],r=Math.floor(i/6),c=i%6,t=ghost.find(x=>x.r===r&&x.c===c);
  if(fresh||b.dataset.ink!==String(ink)||b.dataset.ghost!==String(t?.ink??"")){b.replaceChildren();if(ink>=0)b.append(tile(ink));else if(t)b.append(tile(t.ink,true));}
  b.dataset.ink=String(ink);b.dataset.ghost=String(t?.ink??"");
  b.dataset.filled=ink>=0?"yes":"no";b.dataset.preview=t?(preview?"valid":"invalid"):"none";
  b.dataset.last=last.includes(i)?"yes":"no";b.dataset.pattern=patterns.includes(i)?"yes":"no";
  b.dataset.forecast=forecast.includes(i)?"yes":"no";
  b.dataset.anchor=active&&anchor===i?"yes":"no";
  b.setAttribute("aria-disabled",String(!active));
  b.setAttribute("aria-label","Ligne "+(r+1)+", colonne "+(c+1)+": "+(ink>=0?A.SYMBOLS[ink]:"vide")+(t?", aperçu "+A.SYMBOLS[t.ink]+(preview?" valide":" impossible"):"")+(forecast.includes(i)?", motif à compléter":"")+(anchor===i?", ancrage":""));
 });
 updateTab();
 const prior=document.activeElement?.dataset.piece;
 pieces.replaceChildren();
 state.hand.forEach((id,j)=>{
  const b=document.createElement("button");b.type="button";b.className="piece";b.dataset.piece=String(j);
  const piece=A.DECK[id],coords=A.rotated(piece,j===slot?rotation:0),mini=document.createElement("span");mini.className="mini";
  for(let n=0;n<9;n++){const q=document.createElement("span"),t=coords.find(t=>t.r*3+t.c===n);if(t)q.append(tile(t.ink));mini.append(q);}
  b.append(mini,document.createTextNode((j+1)+" · "+piece.shape));
  b.disabled=!active;b.setAttribute("aria-pressed",String(slot===j));
  b.setAttribute("aria-label","Pièce "+(j+1)+", "+piece.shape+", "+coords.map(t=>"ligne "+(t.r+1)+", colonne "+(t.c+1)+", "+A.SYMBOLS[t.ink]).join("; "));
  b.addEventListener("click",()=>select(j));pieces.append(b);
 });
 if(prior!==undefined&&active)pieces.querySelector('[data-piece="'+prior+'"]')?.focus({preventScroll:true});
 el("rotate").disabled=!active;el("place").disabled=!active||!preview;
 el("preview").textContent=!active?"":anchor===null?"Choisis une case d’ancrage sur la grille.":preview?"Pose valide : "+preview.points+" point(s), "+preview.patterns.length+" motif(s).":"Pose impossible à cet endroit.";
 el("forecast").textContent=preview&&preview.patterns.length?preview.patterns.map(p=>{
  const i=p.cells[0];return "Ligne "+(Math.floor(i/6)+1)+", colonne "+(i%6+1)+" : +"+p.points;
 }).join(" · "):"";
 el("result").dataset.state=state.status;
 const score=state.score.join(" à ");
 el("info").textContent=state.status==="draw"?"Égalité ! "+score:state.status==="won"?(state.mode==="solo"?"Victoire ! ":"Victoire du joueur 1 ! ")+score:state.status==="lost"?(state.mode==="solo"?"Défaite. ":"Victoire du joueur 2 ! ")+score:message||"À toi de composer.";
}
function choose(i){if(!available())return;cursor=i;anchor=i;draw();cells[i].focus({preventScroll:true});}
function select(i){if(!available()||i>=state.hand.length)return;slot=i;rotation=0;draw();}
function rotate(){if(!available())return;rotation=(rotation+1)%4;draw();}
function clear(){slot=0;rotation=0;anchor=null;}
function reset(){
 if(timer!==null)clearTimeout(timer);timer=null;generation++;
 state=A.start(Number(el("scenario").value),el("mode").value,Math.floor(Math.random()*4294967296));clear();cursor=0;shownMove=null;message="Choisis une pièce et compose ton premier motif.";draw();
}
function afterMove(){
 const l=state.last;message=name(l.player)+" : "+l.points+" point(s), "+l.patterns.length+" motif(s).";
 clear();draw();
 if(state.status!=="playing"){el("reset").focus({preventScroll:true});return;}
 if(available()){cells[cursor].focus({preventScroll:true});return;}
 const epoch=generation;
 timer=setTimeout(()=>{if(epoch!==generation||state.status!=="playing"||state.player!==1)return;timer=null;state=A.playRobot(state).state;afterMove();},matchMedia("(prefers-reduced-motion: reduce)").matches?0:180);
}
function confirm(){
 if(!available()||anchor===null)return;
 const out=A.place(state,slot,Math.floor(anchor/6),anchor%6,rotation);
 if(out.reason==="refused")return;state=out.state;afterMove();
}
A.scenarios.forEach((x,i)=>el("scenario").add(new Option(x.name,i)));
el("scenario").addEventListener("change",reset);el("mode").addEventListener("change",reset);el("reset").addEventListener("click",reset);el("rotate").addEventListener("click",rotate);el("place").addEventListener("click",confirm);
document.addEventListener("keydown",event=>{
 if(event.repeat||event.ctrlKey||event.metaKey||event.altKey||event.target.closest("input,textarea,select,[contenteditable]"))return;
 if(/^[1-3]$/.test(event.key)){event.preventDefault();select(Number(event.key)-1);}
 else if(event.key.toLowerCase()==="r"){event.preventDefault();rotate();}
 else if(event.key.toLowerCase()==="p"){event.preventDefault();confirm();}
});
reset();
