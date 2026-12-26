"use strict";
const A=window.SkateDunes,el=id=>document.getElementById(id),SVG="http://www.w3.org/2000/svg";
const reduced=matchMedia("(prefers-reduced-motion: reduce)"),number=new Intl.NumberFormat("fr-FR",{maximumFractionDigits:1});
let state=A.start(),paused=false,shown=-1,frame=0;
const X=x=>17+x*28.6,Y=y=>150-y*11;
function shape(parent,tag,attrs,text){const e=document.createElementNS(SVG,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(text!==undefined)e.textContent=text;parent.append(e);return e;}
const messages={start:"Prépare ton premier mouvement.",roll:"Trajectoire avancée.",land:"Atterrissage réussi.",finish:"Victoire ! Toutes les zones validées et arrivée au sol.",rock:"Défaite : obstacle touché.",gap:"Défaite : trajectoire tombée dans un creux.",ridge:"Défaite : collision avec une dune.","hard-landing":"Défaite : atterrissage trop rapide sur une hauteur.","air-finish":"Défaite : l'arrivée doit être franchie au sol.","missed-pad":"Défaite : une zone d'atterrissage n'a pas été validée.",limit:"Défaite : limite de coups atteinte."};
function buildTrack(){
 const L=A.levels[state.index],terrain=el("terrain"),rider=el("rider");terrain.replaceChildren();rider.replaceChildren();
 for(let x=0;x<=L.length;x++){
  const h=L.ground[x],rock=L.rocks[x]||0,px=X(x);
  if(h===null){shape(terrain,"rect",{x:px-14,y:151,width:28,height:79,fill:"#272239"});shape(terrain,"path",{d:`M${px-11} 159l22 24m-22 0 22-24`,stroke:"#b17a76","stroke-width":1,opacity:.5});continue;}
  shape(terrain,"rect",{x:px-14.3,y:Y(h),width:28.6,height:230-Y(h),fill:"url(#sand)"});
  shape(terrain,"path",{d:`M${px-14} ${Y(h)}h28`,stroke:"#ffdc9b","stroke-width":2});
  const pad=L.pads.findIndex(([a,b])=>x>=a&&x<=b);
  if(pad>=0){
   shape(terrain,"rect",{x:px-13,y:Y(h)-3,width:26,height:6,rx:2,class:"pad","data-pad":pad});
   if(x===L.pads[pad][0]){shape(terrain,"path",{d:`M${px} ${Y(h)-3}v-17h14l-5 5 5 5h-14`,class:"pad-flag","data-pad":pad});
    shape(terrain,"text",{x:px+5,y:Y(h)-23,"text-anchor":"middle",class:"pad-number"},String(pad+1));}
  }
  if(rock){shape(terrain,"path",{d:`M${px-10} ${Y(h)}l6 ${-rock*11}h9l5 ${rock*11}z`,fill:"#5b5562",stroke:"#e0ad91","stroke-width":1.2});}
  if(x===L.length){shape(terrain,"path",{d:`M${px} ${Y(h)}v-26h-18l5 6-5 6h18`,fill:"#f2f1e7",stroke:"#353444","stroke-width":1.5});}
 }
 const g=shape(rider,"g",{id:"skater"});
 shape(g,"path",{d:"M-13 -2q13 5 26-2",stroke:"#ffe59a","stroke-width":4,fill:"none","stroke-linecap":"round"});
 shape(g,"circle",{cx:-8,cy:3,r:2.6,fill:"#293147",stroke:"#f2d394"});shape(g,"circle",{cx:8,cy:3,r:2.6,fill:"#293147",stroke:"#f2d394"});
 shape(g,"path",{d:"M-2 -18l-5 10 5 8m-1-14 8 7 3 6",stroke:"#283147","stroke-width":4,"stroke-linecap":"round",fill:"none"});
 shape(g,"path",{d:"M-5 -19l8 3 3-9-8-4z",fill:"#f5bd61",stroke:"#ffe6a5"});
 shape(g,"path",{d:"M0 -21l-10 5m13-3 9-1",stroke:"#f6d29a","stroke-width":3,"stroke-linecap":"round"});
 shape(g,"circle",{cx:1,cy:-32,r:5,fill:"#f5d3a6",stroke:"#253146","stroke-width":1.5});
 shape(g,"path",{d:"M-4 -34q5-7 11 0",fill:"#253146",stroke:"#ffcf77","stroke-width":1.3});
 shown=state.index;
}
function position(x,y){
 const L=A.levels[state.index],camera=Math.max(0,Math.min((L.length-10)*28.6,(x-2)*28.6));
 el("world").setAttribute("transform",`translate(${-camera} 0)`);
 el("skater").setAttribute("transform",`translate(${X(x)} ${Y(y)})`);
}
function drawTrack(previous){
 cancelAnimationFrame(frame);frame=0;
 if(shown!==state.index)buildTrack();
 for(const marker of el("terrain").querySelectorAll("[data-pad]"))marker.dataset.valid=String(!!(state.landed&(1<<Number(marker.dataset.pad))));
 const points=previous?[[previous.x,previous.y],...state.trace]:[];
 el("trail").setAttribute("points",points.map(([x,y])=>`${X(x)},${Y(y)}`).join(" "));
 if(!previous||paused||reduced.matches||points.length<2){position(state.x,state.y);return;}
 // Every crossed column, including the actual landing or failed contact, is
 // rendered along the swept polyline. A fast new input settles the prior
 // move at its exact state before replaying the new sweep, with no stale RAF.
 position(previous.x,previous.y);const began=performance.now(),duration=130+state.trace.length*45;
 function animate(now){
  const t=Math.max(0,Math.min(1,(now-began)/duration));
  if(t===1){position(state.x,state.y);frame=0;return;}
  const progress=t*(points.length-1),i=Math.floor(progress),f=progress-i,[x0,y0]=points[i],[x1,y1]=points[i+1];
  position(x0+(x1-x0)*f,y0+(y1-y0)*f);frame=requestAnimationFrame(animate);
 }
 frame=requestAnimationFrame(animate);
}
function groupedHazards(L){
 const groups=[];
 for(let x=state.x+1;x<=Math.min(L.length,state.x+9);x++){
  const h=L.ground[x],rock=L.rocks[x],p=L.pads.findIndex(([a,b])=>x>=a&&x<=b),labels=[];
  if(h===null)labels.push("creux");else{
   if(h>0||h!==L.ground[x-1])labels.push("hauteur "+h);
   if(rock)labels.push("rocher "+rock);
   if(p>=0)labels.push("zone "+(p+1)+(state.landed&(1<<p)?" validée":" à valider"));
  }
  if(!labels.length)continue;
  const text=labels.join(", "),last=groups.at(-1);
  if(last&&last.end===x-1&&last.text===text)last.end=x;else groups.push({start:x,end:x,text});
 }
 return groups.map(g=>(g.start===g.end?String(g.start):g.start+" à "+g.end)+" : "+g.text);
}
function draw(previous){
 const L=A.levels[state.index],count=L.pads.filter((_,i)=>state.landed&(1<<i)).length;
 el("speed").textContent=state.speed+" / 3";el("pads").textContent=count+" / "+L.pads.length;el("turn").textContent=state.turn+" / "+L.limit;
 const location="Position "+state.x+" / "+L.length+" · "+(state.air?"En l’air, altitude "+number.format(state.y)+", évolution verticale "+number.format(state.vy):"Au sol, hauteur "+number.format(state.y));
 el("position").textContent=location;el("route").max=L.length;el("route").value=state.x;
 el("pad-list").replaceChildren();L.pads.forEach(([a,b],i)=>{const chip=document.createElement("span"),ok=!!(state.landed&(1<<i));chip.dataset.valid=String(ok);chip.textContent="Zone "+(i+1)+" · "+(ok?"Validée":a+" à "+b);el("pad-list").append(chip);});
 const ahead=groupedHazards(L);el("look").textContent=ahead.length?"Devant : "+ahead.join(" · "):"Devant : piste libre sur les prochaines colonnes.";
 for(const a of A.ACTIONS)el(a).disabled=paused||!A.legal(state).includes(a);
 el("pause").disabled=state.status!=="playing";el("pause").textContent=paused?"Reprendre":"Pause";el("pause").setAttribute("aria-pressed",String(paused));
 el("result").dataset.state=state.status;el("next").hidden=state.status!=="won"||state.index===A.levels.length-1;
 const result=paused?"En pause. Aucun mouvement n'avance.":messages[state.reason];
 el("feedback").textContent=result;el("info").textContent=result+" "+location+". Vitesse "+state.speed+", coup "+state.turn+", zones "+count+" sur "+L.pads.length+".";
 el("preview").hidden=state.status!=="playing";el("preview-list").replaceChildren();
 for(const action of A.legal(state)){
  const t=A.step(state,action).state,li=document.createElement("li");
  li.textContent=A.LABELS[action]+" : "+(t.status!=="playing"?messages[t.reason]:"colonne "+t.x+", "+(t.air?"en l’air, altitude "+number.format(t.y):"au sol")+(t.landed!==state.landed?", zone validée":""));el("preview-list").append(li);
 }
 drawTrack(previous);
}
function reset(index=state.index,focus=false){state=A.start(index);paused=false;el("level").value=String(index);draw();if(focus)el("rouler").focus({preventScroll:true});}
function play(a){if(paused)return;const out=A.step(state,a);if(out.reason==="refused")return;const previous=state;state=out.state;draw(previous);if(state.status!=="playing")(el("next").hidden?el("reset"):el("next")).focus({preventScroll:true});else if(document.activeElement?.disabled)el("rouler").focus({preventScroll:true});}
function toggle(){if(state.status!=="playing")return;paused=!paused;draw();(paused?el("pause"):el("rouler")).focus({preventScroll:true});}
A.levels.forEach((L,i)=>el("level").add(new Option((i+1)+" · "+L.name,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value),true));el("pause").addEventListener("click",toggle);el("reset").addEventListener("click",()=>reset(state.index,true));
el("next").addEventListener("click",()=>{if(state.status==="won"&&state.index<A.levels.length-1)reset(state.index+1,true);});
for(const a of A.ACTIONS)el(a).addEventListener("click",()=>play(a));
document.addEventListener("keydown",event=>{if(event.repeat||event.ctrlKey||event.metaKey||event.altKey||event.target.closest?.("input,textarea,select,[contenteditable]"))return;if(/^[1-5]$/.test(event.key)){event.preventDefault();play(A.ACTIONS[Number(event.key)-1]);}else if(event.key.toLowerCase()==="p"){event.preventDefault();toggle();}});
function settle(){cancelAnimationFrame(frame);frame=0;position(state.x,state.y);}
reduced.addEventListener?.("change",()=>{if(reduced.matches)settle();});document.addEventListener("visibilitychange",()=>{if(document.hidden)settle();});window.addEventListener("pagehide",settle);
reset();
