"use strict";
const api=window.Prismes;
const el=id=>document.getElementById(id);
const canvas=el("light"),pen=canvas.getContext("2d");
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
let state=api.start();
const center=n=>80+n*100;
const edge=n=>n===-1?15:n===6?645:center(n);
const directions=(x,y)=>x===6?"droite, ligne "+(y+1):x===-1?"gauche, ligne "+(y+1):
    (y===-1?"haut":"bas")+", colonne "+"ABCDEF"[x];
function rounded(x,y,w,h,r){pen.beginPath();if(typeof pen.roundRect==="function")pen.roundRect(x,y,w,h,r);else pen.rect(x,y,w,h);}
function paint(animate=false){
  const map=api.maps[state.index],ray=state.ray;
  pen.clearRect(0,0,660,660);
  pen.fillStyle="#111923";rounded(0,0,660,660,18);pen.fill();
  for(let n=0;n<36;n++){
    const x=30+n%6*100,y=30+Math.floor(n/6)*100;
    pen.fillStyle=(n+Math.floor(n/6))%2?"#233148":"#202c40";
    rounded(x+2,y+2,96,96,12);pen.fill();
    pen.strokeStyle="#34445a";pen.lineWidth=2;pen.stroke();
  }
  // Coordinates use board margins. Leave the two active ports unobscured.
  pen.font="bold 17px system-ui";pen.textAlign="center";pen.textBaseline="middle";
  pen.fillStyle="#a5b7cd";
  for(let i=0;i<6;i++){
    if(!(map.exit[1]===-1&&map.exit[0]===i))pen.fillText("ABCDEF"[i],center(i),15);
    if(!(map.row===i||map.exit[0]===-1&&map.exit[1]===i))pen.fillText(String(i+1),15,center(i));
    if(map.row===i||map.exit[0]===-1&&map.exit[1]===i){
      if(!(map.exit[0]===6&&map.exit[1]===i))pen.fillText(String(i+1),645,center(i));
    }
  }
  // The target is a square with bright border, the emitter a blue ring.
  const exitX=edge(map.exit[0]),exitY=edge(map.exit[1]);
  pen.fillStyle="#ffc06d";rounded(exitX-12,exitY-12,24,24,4);pen.fill();
  pen.strokeStyle="#fff0b7";pen.lineWidth=3;pen.stroke();
  pen.beginPath();pen.moveTo(15,center(map.row));
  for (const pos of ray.path)pen.lineTo(center(pos%6),center(Math.floor(pos/6)));
  if(!ray.loop)pen.lineTo(edge(ray.x),edge(ray.y));
  pen.lineCap="round";pen.lineJoin="round";
  pen.lineWidth=13;pen.strokeStyle=ray.won?"#7cc59c66":"#55d8ff66";pen.stroke();
  pen.lineWidth=6;pen.strokeStyle=ray.won?"#c0ffce":"#8beeff";
  pen.shadowColor=pen.strokeStyle;pen.shadowBlur=14;pen.stroke();pen.shadowBlur=0;
  pen.beginPath();pen.arc(15,center(map.row),11,0,2*Math.PI);
  pen.fillStyle="#8beeff";pen.fill();pen.lineWidth=3;pen.strokeStyle="#caffff";pen.stroke();
  for(const pos of map.gems){
    pen.save();pen.translate(center(pos%6),center(Math.floor(pos/6)));pen.rotate(Math.PI/4);
    const lit=ray.active.includes(pos);
    if(lit){pen.shadowColor="#ffde7f";pen.shadowBlur=22;}
    pen.fillStyle=lit?"#ffe59b":"#49395e";pen.fillRect(-18,-18,36,36);pen.shadowBlur=0;
    pen.strokeStyle=lit?"#fff1c1":"#c89ae9";pen.lineWidth=4;pen.strokeRect(-18,-18,36,36);
    if(lit){pen.strokeStyle="#bd8c29";pen.lineWidth=2;pen.strokeRect(-10,-10,20,20);}
    pen.restore();
  }
  map.mirrors.forEach((p,i)=>{
    const button=el("tiles").children[p];
    button.dataset.orientation=state.bits[i]?"down":"up";
    button.setAttribute("aria-label",api.coord(p)+", miroir "+(state.bits[i]?"descendant (haut gauche vers bas droite)":"montant (bas gauche vers haut droite)")+", tourner");
    button.disabled=ray.won;
  });
  const crystals=ray.active.length;
  el("info").textContent=ray.won?"Chambre réussie ! Signal reçu en "+state.turns+" rotations. Trois cristaux éclairés.":
    (ray.loop?"Le rayon tourne en boucle.":ray.hit?"Sortie atteinte, mais il manque des cristaux.":"Dirige le rayon vers la sortie orange.")+
    " Cristaux éclairés : "+crystals+" sur 3.";
  el("result").dataset.state=ray.won?"won":"playing";
  el("next").hidden=!ray.won||state.index===api.maps.length-1;
  el("turns").textContent=state.turns;
  el("gems").textContent=crystals+"/3";
  el("path").textContent="Départ à gauche, ligne "+(map.row+1)+". Cristaux : "+
    map.gems.map(p=>api.coord(p)+(ray.active.includes(p)?" éclairé":" éteint")).join(", ")+
    ". Sortie attendue : "+directions(...map.exit)+". Trajet : "+ray.path.map(api.coord).join(", ")+
    ". "+(ray.loop?"Le rayon tourne en boucle.":"Le rayon sort "+directions(ray.x,ray.y)+".");
  if(animate&&!reduced.matches){
    canvas.getAnimations().forEach(a=>a.cancel());
    canvas.animate([{opacity:.86},{opacity:1}],{duration:160,easing:"ease-out"});
  }
}
function turn(index){
  const next=api.rotate(state,index);
  if(next===state)return;
  state=next;
  paint(true);
  if(state.ray.won)(el("next").hidden?el("reset"):el("next")).focus();
}
function reset(index=state.index){
  state=api.start(index);
  el("level").value=String(index);
  const map=api.maps[index];
  el("tiles").replaceChildren();
  for(let p=0;p<36;p++){
    const i=map.mirrors.indexOf(p);
    const tile=document.createElement(i<0?"span":"button");
    if(i>=0){
      tile.type="button";
      tile.dataset.mirror=String(i);
      tile.dataset.orientation=state.bits[i]?"down":"up";
      tile.addEventListener("click",()=>turn(i));
    }else tile.setAttribute("aria-hidden","true");
    el("tiles").append(tile);
  }
  paint();
}
api.maps.forEach((_,i)=>el("level").add(new Option("Chambre "+(i+1),i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("next").addEventListener("click",()=>{if(state.ray.won&&state.index<api.maps.length-1){reset(state.index+1);el("level").focus();}});
reset();
