"use strict";
const api=window.Elan,el=id=>document.getElementById(id);
const svg=el("scene"),ns="http://www.w3.org/2000/svg";
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
let state=api.start(),frame=0,visual=null,shownIndex=-1;
const buttons=["left","coast","right","release","catch"];
const sign=n=>n>0?"+"+n:String(n);
function node(tag,attrs,text){
  const n=document.createElementNS(ns,tag);
  Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));
  if(text)n.textContent=text;return n;
}
function geometry(c){
  el("anchors").replaceChildren();
  c.anchors.forEach((a,i)=>{
    const g=node("g",{"data-anchor":i});
    g.append(node("path",{d:"M"+(a.x-70)+" "+a.y+"A70 70 0 0 0 "+(a.x+70)+" "+a.y,class:"anchor-arc",fill:"none",stroke:"#b3d4d8","stroke-width":1,"stroke-dasharray":"3 5","opacity":.55}));
    g.append(node("circle",{cx:a.x,cy:a.y,r:9,class:"anchor-ring"}));
    g.append(node("circle",{cx:a.x,cy:a.y,r:3,fill:"#dff3ea"}));
    g.append(node("text",{x:a.x,y:a.y-17,"text-anchor":"middle",fill:"#e2f0f3","font-size":13,"font-weight":800},String(i+1)));
    el("anchors").append(g);
  });
  const p=c.platform;
  for(const [k,v] of Object.entries({x:p.x,y:p.y,width:p.width}))el("platform-top").setAttribute(k,v);
  el("platform-leg").setAttribute("d","M"+(p.x+8)+" "+(p.y+10)+"V235M"+(p.x+p.width-8)+" "+(p.y+10)+"V235");
  el("platform-label").setAttribute("x",p.x+p.width/2);
  el("platform-label").setAttribute("y",p.y-9);
  shownIndex=state.index;
}
function drawPosition(x,y){
  const c=api.courses[state.index],a=c.anchors[state.anchor];
  // Keep the entire player in view, including a valid leftward swing or a terminal fall.
  const min=Math.min(-35,x-18),max=Math.max(c.platform.x+c.platform.width+35,x+18);
  const camera=Math.max(min,Math.min(max-420,Math.max(a.x-85,x-130),x-18));
  const top=Math.max(Math.min(-40,y-32),y-282);
  svg.setAttribute("viewBox",camera+" "+top+" 420 300");
  el("player").setAttribute("transform","translate("+x+" "+y+")");
  el("rope").setAttribute("x1",a.x);el("rope").setAttribute("y1",a.y);
  el("rope").setAttribute("x2",x);el("rope").setAttribute("y2",y);
  el("rope").setAttribute("visibility",state.mode==="rope"?"visible":"hidden");
  visual={x,y};
}
function animatePosition(previous){
  cancelAnimationFrame(frame);
  const target={x:state.x,y:state.y};
  if(!previous||reduced.matches||!visual){drawPosition(target.x,target.y);return;}
  const from={...visual},start=performance.now();
  function sample(now){
    const t=Math.max(0,Math.min(1,(now-start)/180)),e=t*(2-t);
    if(t===1){drawPosition(target.x,target.y);return;}
    // Interpolate angle along the arc while connected to the same anchor.
    if(previous.mode==="rope"&&state.mode==="rope"&&previous.anchor===state.anchor){
      const a=api.courses[state.index].anchors[state.anchor];
      // A new input may interrupt an animation. Resume from its actual angle
      // rather than drawing a chord that visibly shortens the rope.
      const startAngle=Math.atan2(from.x-a.x,from.y-a.y),endAngle=state.angle*Math.PI/12;
      const theta=startAngle+(endAngle-startAngle)*e;
      const startRadius=Math.hypot(from.x-a.x,from.y-a.y),radius=startRadius+(70-startRadius)*e;
      drawPosition(a.x+radius*Math.sin(theta),a.y+radius*Math.cos(theta));
    }else drawPosition(from.x+(target.x-from.x)*e,from.y+(target.y-from.y)*e);
    frame=requestAnimationFrame(sample);
  }
  frame=requestAnimationFrame(sample);
}
function locationText(s){
  if(s.mode==="rope")return "Angle "+sign(s.angle*15)+" degrés, élan "+sign(s.omega)+".";
  return "En vol : position "+s.x+", "+s.y+", vitesse horizontale "+sign(s.vx)+", verticale "+sign(s.vy)+".";
}
function render(previous=null){
  const c=api.courses[state.index],allowed=api.allowed(state),ended=state.status!=="playing";
  if(shownIndex!==state.index)geometry(c);
  el("remaining").textContent=Math.max(0,c.limit-state.turn);
  el("anchor").textContent=(state.anchor+1)+"/"+c.anchors.length;
  el("angle").textContent=state.mode==="rope"?sign(state.angle*15)+"°":"Vol";
  el("speed").textContent=state.mode==="rope"?sign(state.omega):sign(state.vx);
  el("anchors").querySelectorAll("[data-anchor]").forEach((g,i)=>{g.dataset.state=i<state.anchor?"passed":i===state.anchor?"current":i===state.anchor+1?"target":"later";});
  const catchable=!!api.catchTarget(state),next=c.anchors[state.anchor+1];
  el("cue").textContent=ended?"Mission terminée.":state.mode==="rope"?
    (state.omega?"Lâcher est possible. Observe ton élan.":"Prends de l’élan avant de lâcher."):
    catchable?"À portée : accroche la corde suivante.":next?"Approche l’ancrage "+(state.anchor+2)+" avant de le saisir.":"Dirige-toi vers la plateforme.";
  el("cue").classList.toggle("ready",catchable&&!ended);
  buttons.forEach(id=>el(id).disabled=!allowed.includes(id));
  for(const action of ["left","coast","right"]){
    const n=api.move(state,action);
    el(action+"-preview").textContent=n===state?"":n.status==="lost"?"Arrêt du parcours":n.status==="won"?"Arrivée":
      n.mode==="rope"?sign(n.angle*15)+"° · Élan "+sign(n.omega):
      "Position "+n.x+", "+n.y;
  }
  // With the rope attached, preview a release; in flight, preview waiting.
  // Stop at the first phase transition/end, and don't imply auto-capture.
  let projected=state.mode==="rope"?api.move(state,"release"):state,points=[state];
  if(projected!==state)points.push(projected);
  if(projected.mode==="flight")for(let i=0;i<5&&projected.status==="playing";i++){
    projected=api.move(projected,"coast");points.push(projected);
  }
  el("forecast").setAttribute("d",points.length>1&&!ended?points.map((p,i)=>(i?"L":"M")+p.x+" "+p.y).join(" "):"");
  const forecastCatch=points.slice(1).findIndex(p=>api.catchTarget(p));
  let forecastText="Aucun trajet prévu.";
  if(!ended&&points.length>1){
    const count=points.length-1,mode=state.mode==="rope"?"En lâchant puis en avançant si nécessaire":"En avançant sans accrocher";
    if(forecastCatch>=0){const n=forecastCatch+1;forecastText=mode+", accrochage prévu dans "+n+(n===1?" coup.":" coups.");}
    else if(projected.status==="won")forecastText=mode+", arrivée prévue dans "+count+(count===1?" coup.":" coups.");
    else if(projected.status==="lost")forecastText=mode+", fin du parcours prévue : "+projected.reason;
    else forecastText=mode+", aucun accrochage prévu sur les "+count+" prochains coups.";
  }
  el("visual-desc").textContent=locationText(state)+" "+(next?"Ancrage suivant "+(state.anchor+2)+" en "+next.x+", "+next.y+".":"Plateforme de "+c.platform.x+" à "+(c.platform.x+c.platform.width)+", hauteur "+c.platform.y+".")+(catchable?" Accrochage possible.":"");
  el("position-help").textContent=el("visual-desc").textContent+(state.mode==="rope"?" Position actuelle : "+state.x+", "+state.y+".":"")+" Les coordonnées augmentent vers la droite et vers le bas. La corde mesure 70 unités.";
  el("forecast-help").textContent=forecastText;
  el("result").dataset.state=state.status;
  el("next").hidden=state.status!=="won"||state.index===api.courses.length-1;
  el("info").textContent=ended?(state.status==="won"?"Victoire ! ":"Mission perdue. ")+state.reason:
    locationText(state)+" "+(c.limit-state.turn)+" coups restants. "+el("cue").textContent;
  animatePosition(previous);
}
function act(action){
  const before=state,next=api.move(before,action);
  if(next===before)return;
  state=next;render(before);
  if(state.status!=="playing")(el("next").hidden?el("reset"):el("next")).focus();
  else if(el(action).disabled)(state.mode==="flight"&&api.catchTarget(state)?el("catch"):el("coast")).focus();
}
function reset(index=state.index){
  cancelAnimationFrame(frame);state=api.start(index);el("level").value=String(index);render();
}
api.courses.forEach((c,i)=>el("level").add(new Option(c.name,i)));
buttons.forEach(id=>el(id).addEventListener("click",()=>act(id)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("next").addEventListener("click",()=>{if(state.status==="won"&&state.index<api.courses.length-1){reset(state.index+1);el("coast").focus();}});
document.addEventListener("keydown",event=>{
  if(event.altKey||event.ctrlKey||event.metaKey||event.shiftKey||event.target.closest?.("input,textarea,select,[contenteditable]"))return;
  if(event.repeat){if(event.key==="Enter"||event.key===" ")event.preventDefault();return;}
  const keys={ArrowLeft:"left",ArrowRight:"right",r:"release",a:"catch"};
  const key=event.key.length===1?event.key.toLowerCase():event.key;
  let action=Object.hasOwn(keys,key)?keys[key]:null;
  if((key==="Enter"||key===" ")&&!event.target.closest?.("button,summary"))action="coast";
  if(action){event.preventDefault();act(action);}
});
reduced.addEventListener?.("change",()=>{cancelAnimationFrame(frame);drawPosition(state.x,state.y);});
reset();
