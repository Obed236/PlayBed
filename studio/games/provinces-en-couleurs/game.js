"use strict";
const api=window.Provinces,el=id=>document.getElementById(id);
let state=api.start(),selected=0,lastFaults=[];
const NS="http://www.w3.org/2000/svg";
function svg(tag,attrs={}){const node=document.createElementNS(NS,tag);for(const [key,val] of Object.entries(attrs))node.setAttribute(key,val);return node;}
function activeKey(){return document.activeElement?.dataset?.focusKey||"";}
function restoreFocus(key){if(key){const node=document.querySelector('[data-focus-key="'+key+'"]');if(node&&!node.disabled)node.focus({preventScroll:true});}}
function choose(color){
 if(state.status!=="playing")return;
 selected=color;draw(color===null?"Gomme choisie : touche une province à effacer.":"Couleur "+api.COLORS[color].name+" choisie : touche une province.");
}
function makeButton(text,key,classes,label,disabled,click){
 const b=document.createElement("button");b.type="button";b.className=classes;b.textContent=text;b.dataset.focusKey=key;b.setAttribute("aria-label",label);b.disabled=disabled;b.addEventListener("click",click);return b;
}
function makeMap(level,adj){
 const map=el("map");map.replaceChildren();
 const width=level.rows[0].length,height=level.rows.length;
 map.setAttribute("viewBox","0 0 "+width*60+" "+height*60);
 for(const region of api.regions(level)){
  const color=state.colors[region],clue=api.isClue(state,region),group=svg("g",{class:"province"+(color===null?"":" c"+color)+(clue?" clue":"")+(state.status==="playing"&&!clue?" editable":""),"data-region":region});
  const cells=[];
  level.rows.forEach((row,y)=>[...row].forEach((ch,x)=>{if(ch===region)cells.push({x,y});}));
  let boundary="";
  for(const {x,y} of cells){
   group.append(svg("rect",{x:x*60,y:y*60,width:60,height:60,class:"district"}));
   if(level.rows[y-1]?.[x]!==region)boundary+="M"+x*60+" "+y*60+"h60";
   if(level.rows[y+1]?.[x]!==region)boundary+="M"+x*60+" "+(y+1)*60+"h60";
   if(level.rows[y]?.[x-1]!==region)boundary+="M"+x*60+" "+y*60+"v60";
   if(level.rows[y]?.[x+1]!==region)boundary+="M"+(x+1)*60+" "+y*60+"v60";
  }
  group.append(svg("path",{d:boundary,class:"frontier"}));
  const cx=cells.reduce((sum,c)=>sum+c.x,0)/cells.length,cy=cells.reduce((sum,c)=>sum+c.y,0)/cells.length;
  const anchor=cells.slice().sort((a,b)=>(a.x-cx)**2+(a.y-cy)**2-((b.x-cx)**2+(b.y-cy)**2))[0];
  const text=svg("text",{x:anchor.x*60+30,y:anchor.y*60+36,class:"district-label"});
  text.textContent=(color===null?"":api.COLORS[color].symbol+" ")+region;group.append(text);
  if(clue){const mark=svg("text",{x:anchor.x*60+30,y:anchor.y*60+53,class:"locked-label"});mark.textContent="INDICE";group.append(mark);}
  if(state.status==="playing"&&!clue)group.addEventListener("click",()=>act(region));
  map.append(group);
 }
 const list=el("regions");list.replaceChildren();
 for(const region of api.regions(level)){
  const color=state.colors[region],clue=api.isClue(state,region),suffix=clue?", indice verrouillé en "+api.COLORS[color].name:color===null?", sans couleur":", coloriée en "+api.COLORS[color].name;
  const b=makeButton((color===null?"":api.COLORS[color].symbol+" ")+region,"region-"+region,"region-button"+(color===null?"":" c"+color),"Province "+region+suffix+", voisines : "+[...adj[region]].sort().join(", "),state.status!=="playing"||clue,()=>act(region));
  b.dataset.province=region;list.append(b);
 }
}
function draw(message=""){
 const key=activeKey(),level=api.levels[state.index],used=api.counts(state),playing=state.status==="playing",adj=api.neighbours(level);
 el("left").textContent=state.attempts;el("goal").textContent="Provinces coloriées : "+Object.values(state.colors).filter(c=>c!==null).length+" / "+api.regions(level).length+". Les quotas sont comptés par province.";
 const palette=el("palette");palette.replaceChildren();
 api.COLORS.forEach((color,i)=>{
  const b=makeButton(color.symbol+" "+color.name+" "+used[i]+"/"+level.quota[i],"color-"+i,"swatch c"+i+(selected===i?" selected":"")+(used[i]>level.quota[i]?" over":""),"Couleur "+color.name+", "+used[i]+" province(s) sur un quota de "+level.quota[i]+(used[i]>level.quota[i]?", quota dépassé":""),!playing,()=>choose(i));
  b.setAttribute("aria-pressed",String(selected===i));palette.append(b);
 });
 const eraser=makeButton("Gomme","eraser","swatch eraser"+(selected===null?" selected":""),"Gomme : effacer la couleur d'une province",!playing,()=>choose(null));
 eraser.setAttribute("aria-pressed",String(selected===null));palette.append(eraser);
 makeMap(level,adj);
 el("undo").disabled=!playing||!state.history.length;
 el("validate").disabled=!playing;
 el("next").hidden=state.status!=="won"||state.index===api.levels.length-1;
 el("result").dataset.state=state.status;
 el("info").textContent=state.status==="won"?"Victoire ! La carte respecte tous les voisinages et quotas.":state.status==="lost"?"Carte perdue : trois validations ratées. Recommence pour réessayer.":message||"Choisis une couleur, puis colorie les provinces une à une.";
 const faults=el("faults");faults.replaceChildren();
 if(lastFaults.length){for(const f of lastFaults){const li=document.createElement("li");li.textContent=f.kind==="neighbours"?f.regions.join(" et ")+" : deux voisines de même couleur.":"Quota "+api.COLORS[f.color].name+" : "+f.used+"/"+f.quota+".";faults.append(li);}}
 restoreFocus(key);
}
function act(region){
 const outcome=api.paint(state,region,selected);
 if(outcome.reason==="refused")return;
 if(outcome.reason==="unchanged"){draw("La province "+region+" a déjà cette couleur.");return;}
 state=outcome.state;lastFaults=[];
 draw(Object.values(state.colors).every(c=>c!==null)?"Carte complète : valide quand tu es prêt.":"Province "+region+(selected===null?" effacée.":" coloriée en "+api.COLORS[selected].name+"."));
}
function reset(index=state.index){state=api.start(index);selected=0;lastFaults=[];el("level").value=String(index);draw();}
function undo(){
 const next=api.undo(state);if(next===state)return;state=next;lastFaults=[];draw("Dernier coloriage annulé.");
}
api.levels.forEach((level,i)=>el("level").add(new Option((i+1)+" · "+level.name,i)));
el("level").addEventListener("change",()=>reset(Number(el("level").value)));
el("reset").addEventListener("click",()=>reset());
el("undo").addEventListener("click",undo);
el("validate").addEventListener("click",()=>{
 const outcome=api.validate(state);state=outcome.state;
 if(outcome.reason==="incomplete"){lastFaults=[];draw("Il reste des provinces sans couleur. Aucune validation consommée.");return;}
 if(outcome.reason==="fault"){lastFaults=outcome.faults;draw("Carte incorrecte. Validations restantes : "+state.attempts+".");}
 else{lastFaults=[];draw();}
 if(state.status!=="playing")(el("next").hidden?el("reset"):el("next")).focus();
});
el("next").addEventListener("click",()=>{if(state.status==="won"&&state.index<api.levels.length-1){reset(state.index+1);el("level").focus();}});
document.addEventListener("keydown",event=>{
 if(event.target.closest("input,textarea,select,[contenteditable]")||event.repeat)return;
 if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"){event.preventDefault();undo();}
 else if(!event.ctrlKey&&!event.metaKey&&!event.altKey&&!event.shiftKey&&/^[0-4]$/.test(event.key)){event.preventDefault();choose(event.key==="0"?null:Number(event.key)-1);}
});
reset();
