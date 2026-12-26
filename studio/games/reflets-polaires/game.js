"use strict";
const levels = [
  {
    "walls": [
      2,
      12,
      20,
      21,
      22,
      24
    ],
    "start": [
      11,
      13
    ],
    "goal": [
      17,
      18
    ],
    "limit": 7
  },
  {
    "walls": [
      3,
      6,
      8,
      15,
      22,
      24
    ],
    "start": [
      21,
      19
    ],
    "goal": [
      5,
      14
    ],
    "limit": 9
  },
  {
    "walls": [
      9,
      12,
      13,
      16,
      20,
      24
    ],
    "start": [
      23,
      5
    ],
    "goal": [
      14,
      8
    ],
    "limit": 11
  },
  {
    "walls": [
      4,
      6,
      9,
      15,
      19,
      24
    ],
    "start": [
      14,
      0
    ],
    "goal": [
      8,
      18
    ],
    "limit": 13
  },
  {
    "walls": [
      2,
      6,
      7,
      9,
      19,
      24
    ],
    "start": [
      15,
      20
    ],
    "goal": [
      23,
      16
    ],
    "limit": 15
  },
  {
    "walls": [
      0,
      3,
      9,
      13,
      23,
      24
    ],
    "start": [
      17,
      10
    ],
    "goal": [
      8,
      12
    ],
    "limit": 17
  }
];
const el = id => document.getElementById(id);
let level, positions, historyStack;
const directions = {ArrowUp:[0,-1], ArrowDown:[0,1], ArrowLeft:[-1,0], ArrowRight:[1,0]};
const win = () => positions.every((square,i) => square === level.goal[i]);
function step(square, dx, dy) {
  const x = square%5 + dx, y = Math.floor(square/5) + dy;
  if (x<0 || y<0 || x>=5 || y>=5 || level.walls.includes(5*y+x)) return square;
  return 5*y+x;
}
function move(key) {
  if (win() || historyStack.length >= level.limit) return;
  const [dx,dy] = directions[key];
  const [a,b] = positions;
  const x = step(a,dx,dy), y = step(b,-dx,dy);
  if (x===y || (x===b && y===a)) return draw("Collision. Ce mouvement ne coûte rien.");
  if (x===a && y===b) return draw("Les deux explorateurs sont bloqués.");
  historyStack.push(positions);
  positions = [x,y];
  draw();
}
function draw(message) {
  const remaining = level.limit-historyStack.length;
  el("count").textContent = remaining+" coups restants";
  el("grid").replaceChildren();
  for (let n=0;n<25;n++) {
    const cell = document.createElement("div");
    const goal = level.goal.indexOf(n), token = positions.indexOf(n);
    const label = ["A","B"];
    cell.className = level.walls.includes(n) ? "ice" : "snow";
    if (goal>=0) {
      const target = document.createElement("span");
      target.textContent = label[goal];
      target.className = "goal t"+goal;
      cell.append(target);
    }
    if (token>=0) {
      const piece = document.createElement("strong");
      piece.textContent = label[token];
      piece.className = "t"+token;
      cell.append(piece);
    }
    cell.setAttribute("role","img");
    cell.setAttribute("aria-label",["Ligne "+(1+Math.floor(n/5))+", colonne "+(1+n%5),
      level.walls.includes(n) ? "glace" : "passage", goal>=0 ? "abri "+label[goal] : "",
      token>=0 ? "explorateur "+label[token] : ""].filter(Boolean).join(", "));
    el("grid").append(cell);
  }
  el("undo").disabled = !historyStack.length;
  el("next").hidden = !win() || level===levels.at(-1);
  el("info").textContent = win() ? (level===levels.at(-1) ? "Dernière traversée réussie !" :
    "Les deux explorateurs sont à l’abri en "+historyStack.length+" coups.") :
    !remaining ? "Plus de coups. Annule le dernier ou recommence." :
    message || "A suit tes flèches. B inverse la gauche et la droite.";
}
function reset() {
  level = levels[el("level").selectedIndex];
  positions = [...level.start];
  historyStack = [];
  draw();
}
levels.forEach((_,i)=>el("level").add(new Option("Banquise "+(i+1),i)));
el("level").onchange = reset;
el("reset").onclick = reset;
el("undo").onclick = () => { if (historyStack.length) positions = historyStack.pop(); draw(); };
el("next").onclick = () => { el("level").selectedIndex++; reset(); el("level").focus(); };
document.querySelectorAll("[data-dir]").forEach(b=>b.onclick=()=>move(b.dataset.dir));
document.addEventListener("keydown",event=>{
  if (!Object.hasOwn(directions,event.key) || event.target.tagName==="SELECT" ||
      event.ctrlKey || event.metaKey || event.altKey) return;
  event.preventDefault();
  if (!event.repeat) move(event.key);
});
reset();
