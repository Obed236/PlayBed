"use strict";
(()=>{
const R=window.Curling,$=id=>document.getElementById(id),ctx=document.querySelector("canvas").getContext("2d");
let state=R.start(),paused=false,pending=null,frame=0,timer=0,epoch=0,message="";
const controls=["aim","power","curl","sweep"],reduced=()=>matchMedia("(prefers-reduced-motion: reduce)").matches;
const colors=["#d64c55","#e8bc43"],names=()=>state.mode==="solo"?["Toi","Robot"]:["Rouge","Jaune"];
const X=x=>220+x*72,Y=y=>397-(y-10)*30;
function circle(x,y,rx,ry,fill,stroke=null,line=1){ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=line;ctx.stroke();}}
function shotInput(){return {aim:Number($("aim").value),power:Number($("power").value),curl:Number($("curl").value),sweep:Number($("sweep").value)};}
function draw(stones=state.stones,forecast=null){
 const sky=ctx.createLinearGradient(0,0,0,460);sky.addColorStop(0,"#cfeaf1");sky.addColorStop(1,"#e8f7f9");ctx.fillStyle=sky;ctx.fillRect(0,0,440,460);
 ctx.fillStyle="#a5c3d1";ctx.fillRect(25,0,390,400);ctx.fillStyle="#eaf4f5";ctx.fillRect(X(-R.EDGE),0,2*R.EDGE*72,397);
 ctx.strokeStyle="#345a6e";ctx.lineWidth=3;ctx.strokeRect(X(-R.EDGE),1,2*R.EDGE*72,396);
 ctx.strokeStyle="#527a8b";ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(220,0);ctx.lineTo(220,397);ctx.stroke();
 const cy=Y(R.CENTER);
 for(const [rad,color] of [[R.HOUSE,"#4f81a6"],[1.22,"#eff8f8"],[.61,"#c85c62"],[.15,"#f9f8f2"]])circle(220,cy,rad*72,rad*30,color,"#446c80",1);
 ctx.strokeStyle="#527a8b";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(X(-R.EDGE),cy);ctx.lineTo(X(R.EDGE),cy);ctx.stroke();
 ctx.fillStyle="#214c61";ctx.fillRect(X(-R.EDGE),Y(R.BACK),2*R.EDGE*72,3);ctx.fillRect(X(-R.EDGE),397,2*R.EDGE*72,4);
 ctx.font="700 18px system-ui";ctx.fillStyle="#274c5b";ctx.textAlign="left";ctx.fillText("MAISON",36,24);ctx.fillText("LIGNE DE JEU",36,384);
 const project=forecast&&forecast.stones[0];
 if(project&&project.y>=R.HOG&&project.y<=R.BACK){
  ctx.beginPath();ctx.setLineDash([6,5]);let began=false;
  for(const snapshot of forecast.frames){
   const stone=snapshot[0];
   if(!stone||stone.y<R.HOG||stone.y>R.BACK)continue;
   if(!began){ctx.moveTo(X(stone.x),Y(stone.y));began=true;}
   else ctx.lineTo(X(stone.x),Y(stone.y));
  }
  ctx.strokeStyle="#4a8d98";ctx.stroke();ctx.setLineDash([]);
  circle(X(project.x),Y(project.y),R.R*72,R.R*30,"#ffffff80","#28646d",2);
 }
 for(const s of stones){
  if(s.y<R.HOG||s.y>R.BACK+.3)continue;
  const x=X(s.x),y=Y(s.y);circle(x,y,R.R*72+1,R.R*30+4,"#183447","#183447",1);circle(x,y-2,R.R*72,R.R*30+3,colors[s.team],"#554f4a",1.3);
  ctx.strokeStyle="#f8f2dc";ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x-5,y-3);ctx.lineTo(x+5,y-3);ctx.stroke();
 }
 // Inset shows the whole sheet and moving stone before it crosses the hog line.
 ctx.fillStyle="#153448";ctx.fillRect(0,405,440,55);ctx.fillStyle="#d6e8ed";ctx.fillRect(24,422,390,18);
 ctx.fillStyle="#6a91a6";ctx.fillRect(24+R.HOG/R.BACK*390,422,3,18);ctx.fillStyle="#b9676b";ctx.fillRect(24+(R.CENTER-R.HOUSE)/R.BACK*390,422,2*R.HOUSE/R.BACK*390,18);
 for(const s of stones){circle(24+s.y/R.BACK*390,431+s.x*3,5,5,colors[s.team],"#304452",1);}
 ctx.fillStyle="#b7dbe8";ctx.font="600 11px system-ui";ctx.fillText("DÉPART",24,417);ctx.fillText("PISTE COMPLÈTE",322,454);
}
const format=(value,digits=1)=>value.toLocaleString("fr-FR",{minimumFractionDigits:digits,maximumFractionDigits:digits});
const horizontal=s=>Math.abs(s.x)<.005?"sur l’axe":format(Math.abs(s.x),2)+" m "+(s.x<0?"à gauche":"à droite");
const vertical=s=>Math.abs(s.y-R.CENTER)<.005?"à hauteur du centre":format(Math.abs(s.y-R.CENTER),2)+" m "+(s.y<R.CENTER?"avant":"après")+" le centre";
const remaining=n=>n+" pierre"+(n===1?"":"s");
function display(){
 const n=names(),active=state.status==="playing",human=state.mode==="local"||state.turn===0,enabled=active&&human&&!paused&&!pending;
 $("redName").textContent=n[0];$("yellowName").textContent=n[1];$("redScore").textContent=state.total[0];$("yellowScore").textContent=state.total[1];
 $("redShots").textContent=remaining(R.PER_TEAM-state.shots[0]);$("yellowShots").textContent=remaining(R.PER_TEAM-state.shots[1]);
 $("end").textContent=(state.end+1)+" / "+R.ENDS;$("hammer").textContent="Dernier : "+n[state.hammer];
 controls.forEach(id=>$(id).disabled=!enabled);$("shoot").disabled=!enabled;
 $("pause").disabled=!active&&!pending;$("pause").textContent=paused?"Reprendre":"Pause";$("pause").setAttribute("aria-pressed",String(paused));
 $("turn").textContent=paused?"Partie en pause":pending?"Lancer : "+n[state.turn]:active?"Tour : "+n[state.turn]:"Manche terminée";
 const shot=shotInput();
 $("aimValue").textContent=shot.aim===0?"Centre":Math.abs(shot.aim)+(shot.aim<0?" gauche":" droite");
 $("powerValue").textContent=shot.power+" / 10";
 $("aim").setAttribute("aria-valuetext",$("aimValue").textContent);
 $("power").setAttribute("aria-valuetext",shot.power+" sur 10");
 const forecast=enabled?R.launch([],shot,state.turn,true):null,project=forecast&&forecast.stones[0];
 $("projection").textContent=enabled?project?"Sans obstacle : "+format(project.y)+" m depuis le départ, "+horizontal(project)+".":"Sans obstacle : pierre hors jeu.":"";
 const points=R.score(state.stones);
 $("caption").textContent=pending?"Lancer en cours. Les positions et le score seront confirmés à l’arrêt.":"Dans la maison : "+n[0]+" "+state.stones.filter(s=>s.team===0&&R.inHouse(s)).length+" · "+n[1]+" "+state.stones.filter(s=>s.team===1&&R.inHouse(s)).length+". Points provisoires : "+points[0]+" / "+points[1]+".";
 $("stones").replaceChildren();
 const descriptions=state.stones.length?state.stones.map(s=>n[s.team]+" : "+format(R.distance(s),2)+" m du centre, "+horizontal(s)+", "+vertical(s)+(R.inHouse(s)?" (dans la maison)":" (hors maison)")+"."):["Aucune pierre sur la glace."];
 for(const description of descriptions){const item=document.createElement("li");item.textContent=description;$("stones").append(item);}
 $("result").hidden=active||Boolean(pending);$("result").dataset.state=state.status;$("next").hidden=state.status!=="between";$("retry").hidden=state.status!=="finished";
 if(state.status!=="playing"){
  $("resultTitle").textContent=state.status==="finished"?(state.winner==="draw"?"Match nul":state.mode==="solo"?(state.winner===0?"Victoire !":"Défaite"):"Victoire : "+n[state.winner]):"Manche terminée";
  $("resultText").textContent="Points de la manche : "+state.last[0]+" / "+state.last[1]+". Total : "+state.total[0]+" / "+state.total[1]+".";
 }
 $("status").textContent=paused?"Partie en pause.":pending?"Lancer de "+n[state.turn]+".":active?(message?message+" ":"")+"Tour : "+n[state.turn]+".":$("resultTitle").textContent+" "+$("resultText").textContent;
 if(pending)draw(pending.out.frames[pending.index]);else draw(state.stones,forecast);
}
function cancel(){
 epoch++;
 if(frame)cancelAnimationFrame(frame);
 if(timer)clearTimeout(timer);
 frame=0;timer=0;pending=null;
}
function settle(){
 if(!pending)return;
 const {out,team}=pending;
 state=out.state;pending=null;frame=0;
 message=names()[team]+" : "+(out.contact?"contact entre pierres.":out.delivered?"pierre en jeu.":"pierre hors jeu.");
 display();
 if(state.status!=="playing"){(state.status==="between"?$("next"):$("retry")).focus({preventScroll:true});return;}
 scheduleBot();
}
function animate(){
 if(paused||!pending||frame)return;
 const token=epoch;
 pending.last=null;
 function tick(now){
  frame=0;
  if(token!==epoch||paused||!pending)return;
  if(pending.last!==null)pending.elapsed+=Math.max(0,now-pending.last);
  pending.last=now;
  const progress=Math.min(1,pending.elapsed/950);
  pending.index=Math.min(pending.out.frames.length-1,Math.floor(progress*(pending.out.frames.length-1)));
  draw(pending.out.frames[pending.index]);
  if(progress<1&&!reduced())frame=requestAnimationFrame(tick);
  else settle();
 }
 frame=requestAnimationFrame(tick);
}
function perform(shot){
 if(paused||pending||state.status!=="playing")return;
 const team=state.turn,out=R.play(state,shot,true);
 if(out.state===state)return;
 pending={out,team,index:0,elapsed:0,last:null};
 if(reduced()){settle();return;}
 display();animate();
}
function scheduleBot(){
 if(timer||paused||pending||state.status!=="playing"||state.mode!=="solo"||state.turn!==1)return;
 const token=epoch;
 timer=setTimeout(()=>{
  timer=0;
  if(token!==epoch||paused||pending||state.status!=="playing"||state.mode!=="solo"||state.turn!==1)return;
  const shot=R.bot(state);
  if(shot)perform(shot);
 },100);
}
function reset(){cancel();paused=false;state=R.start($("mode").value);message="";display();scheduleBot();}
function pause(){
 if(state.status!=="playing"&&!pending)return;
 if(paused){paused=false;display();if(pending){if(reduced())settle();else animate();}else scheduleBot();return;}
 paused=true;
 if(frame)cancelAnimationFrame(frame);
 if(timer)clearTimeout(timer);
 frame=0;timer=0;
 if(pending)pending.last=null;
 display();
}
controls.forEach(id=>{const redraw=()=>{if(!pending)display();};$(id).addEventListener("input",redraw);$(id).addEventListener("change",redraw);});
$("mode").addEventListener("change",reset);$("reset").addEventListener("click",reset);$("retry").addEventListener("click",reset);$("pause").addEventListener("click",pause);
$("shoot").addEventListener("click",()=>{if(!$("shoot").disabled)perform(shotInput());});
$("next").addEventListener("click",()=>{if(paused||pending)return;const s=R.next(state);if(s!==state){state=s;message="";display();scheduleBot();}});
document.addEventListener("keydown",event=>{if(event.key==="Escape"&&!event.repeat&&!event.altKey&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey){event.preventDefault();pause();}});
document.addEventListener("visibilitychange",()=>{if(document.hidden&&!paused&&(state.status==="playing"||pending))pause();});
reset();
})();
