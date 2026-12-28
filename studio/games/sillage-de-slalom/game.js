"use strict";
const byId = id => document.getElementById(id);
const river = document.querySelector("canvas");
const ctx = river.getContext("2d");
const level = byId("level");
let state;
function dot(x,y,r,color) {
  ctx.fillStyle=color;
  ctx.beginPath();
  ctx.arc(x,y,r,0,Math.PI*2);
  ctx.fill();
}
function render() {
  const {x,y,h,turn,count,cost,result,note} = state;
  const {limit,gates} = Kayak.courses[state.level];
  const next = gates[count];
  byId("score").textContent="Portes "+count+"/"+gates.length+" · Budget "+Math.max(0,limit-cost)+" · Courant ↓ dans "+(3-turn%3);
  byId("info").textContent=result || (note ? note+" · " : "")+"Porte "+(count+1)+(next[2]>0?" ↓":" ↑");
  const caps = ["sud","sud-ouest","ouest","nord-ouest","nord","nord-est","est","sud-est"];
  const goal = result || ("Porte "+(count+1)+", colonne "+(next[0]+1)+
    ", entre lignes "+next[1]+" et "+(next[1]+1)+", vers le "+(next[2]>0?"sud":"nord"));
  river.setAttribute("aria-label","Kayak colonne "+(x+1)+", ligne "+(y+1)+", cap "+caps[h]+". "+goal);
  const moveFocus = result && [byId("left"),byId("right")].includes(document.activeElement);
  byId("left").disabled=byId("right").disabled=Boolean(result);
  if(moveFocus) byId("reset").focus();
  const water=ctx.createLinearGradient(0,0,700,800);
  water.addColorStop(0,"#075569");
  water.addColorStop(1,"#07394d");
  ctx.fillStyle=water;
  ctx.fillRect(0,0,700,800);
  for (let i=0;i<56;i++) {
    const a=50+i%7*100,b=50+Math.floor(i/7)*100;
    dot(a,b,5,"#5ba5ac");
    ctx.fillStyle="#86ece825";
    ctx.fillRect(a-26,b-20,3,23+i%4*6);
  }
  gates.forEach(([col,row,d],i)=>{
    if(i<count)return;
    const a=50+col*100,b=row*100;
    const ink=i===count?"#ffe144":"#9ccdd3";
    ctx.fillStyle=ink;
    ctx.fillRect(a-100,b-4,200,8);
    for(const k of [-1,1]) {
      dot(a+k*100,b,17,"#092838");
      dot(a+k*100,b,12,ink);
    }
    ctx.font="bold 36px system-ui";
    ctx.textAlign="center";
    ctx.fillStyle=ink;
    ctx.fillText((i+1)+(d>0?"↓":"↑"),a,b-9);
  });
  const a=50+x*100,b=50+y*100;
  if(!result) for(const side of [7,1]) {
    const [dx,dy]=Kayak.vectors[(h+side)%8];
    dot(a+dx*100,b+dy*100,10,"white");
  }
  ctx.save();
  ctx.translate(a,b);
  ctx.rotate(h*Math.PI/4);
  ctx.fillStyle="#ff723e";
  ctx.strokeStyle="#fff";
  ctx.lineWidth=4;
  ctx.beginPath();
  ctx.moveTo(0,44);
  ctx.quadraticCurveTo(-34,4,0,-38);
  ctx.quadraticCurveTo(34,4,0,44);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle="#fff";
  ctx.fillRect(-32,-3,64,6);
  dot(0,-5,12,"#152230");
  dot(0,-5,8,"#ffdf40");
  ctx.restore();
}
function reset(){state=Kayak.start(Number(level.value));render();}
function paddle(side){state=Kayak.step(state,side);render();}
byId("reset").addEventListener("click",reset);
level.addEventListener("change",reset);
byId("left").addEventListener("click",()=>paddle(-1));
byId("right").addEventListener("click",()=>paddle(1));
document.addEventListener("keydown",event=>{
  if(state.result || ![byId("left"),byId("right")].includes(event.target) ||
     event.shiftKey || event.altKey || event.ctrlKey || event.metaKey || event.repeat)return;
  if(event.key==="ArrowLeft" || event.key==="ArrowRight"){
    event.preventDefault();
    paddle(event.key==="ArrowLeft"?-1:1);
  }
});
reset();
