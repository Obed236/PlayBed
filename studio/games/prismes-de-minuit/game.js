"use strict";
const maps = [
  {"row": 0, "exit": [3, -1], "mirrors": [0, 18, 21], "initial": [1, 0, 1], "gems": [15, 19, 20]},
  {"row": 1, "exit": [6, 5], "mirrors": [6, 12, 14, 32], "initial": [1, 0, 0, 0], "gems": [26, 33, 34]},
  {"row": 2, "exit": [1, 6], "mirrors": [1, 3, 14, 26, 27], "initial": [1, 1, 0, 0, 1], "gems": [15, 25, 31]},
  {"row": 0, "exit": [-1, 5], "mirrors": [2, 8, 10, 15, 16, 33], "initial": [0, 0, 0, 0, 1, 1], "gems": [0, 9, 21]},
  {"row": 2, "exit": [5, 6], "mirrors": [4, 5, 16, 18, 23, 24, 29], "initial": [1, 1, 1, 1, 1, 0, 0], "gems": [20, 21, 35]},
  {"row": 4, "exit": [6, 5], "mirrors": [7, 8, 12, 14, 18, 21, 27, 31], "initial": [1, 0, 1, 1, 1, 0, 1, 0], "gems": [24, 25, 35]}
];
const el = id=>document.getElementById(id);
const pen=el("light").getContext("2d");
const coord=p=>"ABCDEF"[p%6]+(1+Math.floor(p/6));
let map, bits, turns, solved;
function trace() {
  let x=0,y=map.row,dx=1,dy=0;
  const seen=new Set(), path=[];
  while(x>=0 && x<6 && y>=0 && y<6) {
    const key=[x,y,dx,dy].join();
    if(seen.has(key)) return {path,hit:false,loop:true};
    seen.add(key);
    const pos=y*6+x;
    path.push(pos);
    const index=map.mirrors.indexOf(pos);
    if(index>=0) [dx,dy]=bits[index]?[dy,dx]:[-dy,-dx];
    x+=dx;y+=dy;
  }
  return {path,hit:x===map.exit[0] && y===map.exit[1],x,y};
}
const center=n=>80+n*100;
const edge=n=>n===-1?15:n===6?645:center(n);
function paint() {
  const ray=trace(), active=map.gems.filter(p=>ray.path.includes(p));
  solved=ray.hit && active.length===3;
  pen.clearRect(0,0,660,660);
  pen.fillStyle="#10152b";
  pen.fillRect(30,30,600,600);
  pen.strokeStyle="#30385c";
  pen.lineWidth=2;
  for(let n=0;n<36;n++) pen.strokeRect(30+n%6*100,30+Math.floor(n/6)*100,100,100);
  pen.fillStyle="#fdbd78";
  pen.fillRect(edge(map.exit[0])-13,edge(map.exit[1])-13,26,26);
  pen.beginPath();
  pen.moveTo(12,center(map.row));
  for (const pos of ray.path) pen.lineTo(center(pos%6),center(Math.floor(pos/6)));
  if(!ray.loop) pen.lineTo(edge(ray.x),edge(ray.y));
  pen.lineWidth=7;
  pen.strokeStyle=solved?"#8effc0":"#80ebff";
  pen.shadowColor=pen.strokeStyle;pen.shadowBlur=14;pen.stroke();pen.shadowBlur=0;
  pen.beginPath();pen.arc(14,center(map.row),12,0,2*Math.PI);pen.fillStyle="#88f4ff";pen.fill();
  for(const pos of map.gems) {
    pen.save();pen.translate(center(pos%6),center(Math.floor(pos/6)));
    pen.rotate(Math.PI/4);pen.fillStyle=active.includes(pos)?"#fff0af":"#483269";
    pen.fillRect(-18,-18,36,36);pen.strokeStyle="#f9b9ff";pen.lineWidth=5;pen.strokeRect(-18,-18,36,36);
    pen.restore();
  }
  map.mirrors.forEach((p,i)=>{
    const button=el("tiles").children[p];
    button.textContent=bits[i]?String.fromCharCode(92):"/";
    button.setAttribute("aria-label",coord(p)+", miroir "+(bits[i]?"descendant":"montant")+", tourner");
    button.setAttribute("aria-disabled",String(solved));
  });
  el("info").textContent=solved?"Signal reçu en "+turns+" rotations !":
    (ray.hit?"Sortie atteinte, mais il manque des cristaux.":"Dirige le rayon vers le carré orange.")+
    " Cristaux éclairés : "+active.length+" sur 3.";
  el("next").hidden=!solved || map===maps.at(-1);
  el("turns").textContent="Rotations : "+turns;
  el("path").textContent="Départ à gauche, ligne "+(map.row+1)+". Cristaux : "+map.gems.map(coord).join(", ")+
    ". Sortie : "+(map.exit[0]===6?"droite, ligne "+(map.exit[1]+1):map.exit[0]===-1?"gauche, ligne "+(map.exit[1]+1):
    (map.exit[1]===-1?"haut":"bas")+", colonne "+"ABCDEF"[map.exit[0]])+
    ". Trajet : "+ray.path.map(coord).join(", ")+".";
}
function start() {
  map=maps[el("level").selectedIndex];
  bits=map.initial.slice();turns=0;
  el("tiles").replaceChildren();
  for(let p=0;p<36;p++) {
    const i=map.mirrors.indexOf(p);
    const tile=document.createElement(i<0?"span":"button");
    if(i>=0) tile.onclick=()=>{if(!solved){bits[i]^=1;turns++;paint();}};
    el("tiles").append(tile);
  }
  paint();
}
maps.forEach((_,i)=>el("level").add(new Option("Chambre "+(i+1),i)));
el("level").onchange=start;
el("reset").onclick=start;
el("next").onclick=()=>{el("level").selectedIndex++;start();el("level").focus();};
start();
