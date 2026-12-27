"use strict";
const byId=id=>document.getElementById(id);
const level=byId("level"), board=byId("board"), undo=byId("undo"), restart=byId("restart"), next=byId("next"), hintButton=byId("hint");
const labels=["vide","terre","mer"];
let g,cells,history,buttons,cursor,won;
function coordinate(i) {return "ligne "+(Math.floor(i/g.n)+1)+", colonne "+(i%g.n+1);}
function focusCell(i) {
  if(won)return;
  buttons[cursor].tabIndex=-1; cursor=i;
  buttons[i].tabIndex=0; buttons[i].focus();
}
function render(advice=null) {
  const result=assess(g,cells);
  won=result.won;
  byId("remaining").textContent=cells.filter(v=>v===UNKNOWN).length+" à placer";
  buttons.forEach((b,i)=>{
    const clue=isClue(g,i), marked=advice?.i===i;
    b.className=labels[cells[i]]+(clue?" clue":"")+(result.indices.includes(i)?" conflict":"")+(marked?" indicated":"");
    b.textContent=clue?String(g.clues[i]):cells[i]===ISLAND?"I":cells[i]===SEA?"M":"·";
    b.disabled=won;
    b.tabIndex=!won && i===cursor?0:-1;
    b.setAttribute("aria-disabled",String(clue||won));
    b.setAttribute("aria-label",coordinate(i)+", "+(clue?"île de taille "+g.clues[i]:labels[cells[i]])+
      (result.indices.includes(i)?", erreur":"")+(marked?", indice":""));
  });
  hintButton.disabled=won;
  undo.disabled=won||!history.length;
  restart.textContent=won?"Rejouer":"Recommencer";
  next.disabled=!won||level.selectedIndex===LEVELS.length-1;
  byId("status").textContent=advice?"Indice : "+coordinate(advice.i)+", choisis "+labels[advice.value]+".":result.message;
  if(won)(next.disabled?restart:next).focus();
}
function apply(i,value) {
  const changed=move(g,cells,i,value);
  if(!changed)return;
  history.push({cells,cursor:i}); cells=changed; cursor=i;
  render();
  if(!won)focusCell(i);
}
function keys(e,i) {
  if(won||e.altKey||e.ctrlKey||e.metaKey)return;
  const key=e.key.toLowerCase(), n=g.n;
  if(["i","m","delete","backspace"].includes(key)) {
    e.preventDefault(); apply(i,key==="i"?ISLAND:key==="m"?SEA:UNKNOWN); return;
  }
  let j=i;
  switch(key) {
    case "arrowleft":if(i%n>0)j--;break;
    case "arrowright":if(i%n<n-1)j++;break;
    case "arrowup":if(i>=n)j-=n;break;
    case "arrowdown":if(i+n<n*n)j+=n;break;
    default:return;
  }
  e.preventDefault();focusCell(j);
}
function start(focus=false) {
  g=LEVELS[level.selectedIndex]; cells=initial(g); history=[];
  cursor=cells.indexOf(UNKNOWN); buttons=[];board.replaceChildren();board.className="n"+g.n;
  for(let i=0;i<cells.length;i++) {
    const b=document.createElement("button");
    b.type="button";
    b.onclick=()=>{if(buttons[i]===b)apply(i,(cells[i]+1)%3);};
    b.onkeydown=e=>{if(buttons[i]===b)keys(e,i);};
    b.onfocus=()=>{
      if(buttons[i]!==b||won)return;
      buttons[cursor].tabIndex=-1;cursor=i;b.tabIndex=0;
    };
    buttons.push(b);board.append(b);
  }
  render();
  if(focus)focusCell(cursor);
}
LEVELS.forEach((g,i)=>level.add(new Option((i+1)+" · "+g.name,i)));
level.onchange=()=>start();
restart.onclick=()=>start(true);
next.onclick=()=>{if(!next.disabled){level.selectedIndex++; start(true);}};
undo.onclick=()=>{
  if(won||!history.length)return;
  const previous=history.pop();cells=previous.cells;cursor=previous.cursor;render();focusCell(cursor);
};
hintButton.onclick=()=>{if(won)return;const advice=hint(g,cells);if(advice){render(advice);focusCell(advice.i);}};
start();
