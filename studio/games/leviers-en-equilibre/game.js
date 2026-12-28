(() => {
 "use strict";
 const R=window.LeverRules,$=id=>document.getElementById(id);
 const levelSelect=$("level"),stock=$("stock"),beams=$("beams"),info=$("info");
 let levelIndex=0,grid=R.fresh(R.LEVELS[0]),history=[],selected=0,won=false;
 let stockButtons=[],beamRows=[];
 const text=(node,value)=>{const s=String(value);if(node.textContent!==s)node.textContent=s;};
 const level=()=>R.LEVELS[levelIndex];
 const make=(tag,cls,content)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(content!==undefined)e.textContent=content;return e;};
 const letter=i=>String.fromCharCode(65+i);
 const placeName=s=>(R.DISTANCES[s]<0?"gauche":"droite")+" ×"+Math.abs(R.DISTANCES[s]);
 function message(value,outcome="playing"){text(info,value);info.dataset.outcome=outcome;}
 function rebuild(){
   stock.replaceChildren();beams.replaceChildren();stockButtons=[];beamRows=[];
   for(let i=1;i<=level().count;i++){
     const b=make("button","mass",i);b.type="button";b.dataset.mass=i;
     b.addEventListener("click",()=>{if(!won){selected=selected===i?0:i;render();}});stock.append(b);stockButtons.push(b);
   }
   level().fixed.forEach((row,r)=>{
     const section=make("section","lever"),header=make("div","lever-heading");
     const h=make("h2","", "Levier "+letter(r)),load=make("span","load");
     header.append(h,load);section.append(header);
     const slots=make("div","beam-slots"),buttons=[];
     row.forEach((_,s)=>{
       if(s===2){const pivot=make("span","pivot");pivot.setAttribute("aria-hidden","true");slots.append(pivot);}
       const b=make("button","slot"),label=make("span","slot-label"),value=make("strong","mass-value");
       b.type="button";b.dataset.row=r;b.dataset.slot=s;b.dataset.side=s<2?"left":"right";b.dataset.fixed=String(!!row[s]);
       b.append(label,value);b.addEventListener("click",()=>place(r,s));slots.append(b);buttons.push({b,label,value});
     });
     section.append(slots);
     const totals=make("div","beam-info"),left=make("span"),right=make("span");totals.append(left,right);section.append(totals);
     beams.append(section);beamRows.push({section,load,buttons,left,right});
   });
 }
 function render(){
   const state=R.inspect(level(),grid),available=new Set(R.available(level(),grid));
   text($("progress"),state.placed+" / "+level().count);$("progress-bar").max=level().count;$("progress-bar").value=state.placed;
   text($("selection"),selected?"Masse "+selected+" sélectionnée":"Choisis une masse");
   stockButtons.forEach((b,i)=>{const v=i+1;b.disabled=won||!available.has(v);b.setAttribute("aria-label","Masse "+v+(available.has(v)?" disponible":" installée"));b.setAttribute("aria-pressed",String(v===selected));});
   beamRows.forEach((view,r)=>{
     const stats=state.beams[r];
     text(view.load,"Charge "+stats.load+" / "+stats.target);
     text(view.left,"Gauche : "+stats.left);text(view.right,"Droite : "+stats.right);
     view.section.dataset.state=stats.balanced?"balanced":stats.full?"unbalanced":"incomplete";
     view.buttons.forEach(({b,label,value},s)=>{
       const fixed=!!level().fixed[r][s],v=grid[r][s];
       text(label,(fixed?"Fixe · ":"")+placeName(s));text(value,v||"Vide");
       b.disabled=won||fixed; b.setAttribute("aria-label","Levier "+letter(r)+", "+placeName(s)+", "+(v?"masse "+v:"vide")+(fixed?", fixe":""));
     });
   });
   $("check").disabled=won;$("hint").disabled=won;$("undo").disabled=!history.length;
   $("next").hidden=!(won&&levelIndex<R.LEVELS.length-1);
 }
 function place(r,s){
   if(won)return;
   const next=R.put(level(),grid,r,s,selected);
   if(!next){if(!selected&&!grid[r][s])message("Sélectionne d'abord une masse du stock.");return;}
   history.push(grid);grid=next;selected=0;message("Masse "+(grid[r][s]?"installée.":"rendue au stock."));render();
 }
 function check(){
   if(won)return;
   const state=R.inspect(level(),grid);
   if(state.won){
     won=true;selected=0;message(levelIndex===R.LEVELS.length-1?"Tous les ateliers sont équilibrés !":"Tous les leviers sont équilibrés !","won");render();
     ($("next").hidden?$("reset"):$("next")).focus();return;
   }
   if(state.placed<level().count){message("Place toutes les masses avant de vérifier.","invalid");return;}
   const i=state.beams.findIndex(b=>!b.balanced),b=state.beams[i];
   message("Levier "+letter(i)+" : "+(b.load!==b.target?"charge à corriger.":"moments gauche et droite différents."),"invalid");
 }
 function hint(){
   if(won)return;const h=R.hint(level(),grid);if(!h)return;
   message(h.kind==="remove"?"Indice : retire la masse "+h.value+" du levier "+letter(h.row)+" ("+placeName(h.slot)+").":
     "Indice : place la masse "+h.value+" sur le levier "+letter(h.row)+" ("+placeName(h.slot)+").");
 }
 function undo(){
   if(!history.length)return;const wasNext=document.activeElement===$("next");grid=history.pop();won=false;selected=0;message("Dernier changement annulé.");render();
   if(wasNext||$("undo").disabled)$("check").focus();
 }
 function reset(index=levelIndex){
   levelIndex=index;levelSelect.value=String(index);grid=R.fresh(level());history=[];selected=0;won=false;
   rebuild();message("Place les masses libres sur les leviers.");render();
 }
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);levelSelect.append(o);});
 levelSelect.addEventListener("change",()=>{const i=Number(levelSelect.value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("check").addEventListener("click",check);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);
 $("reset").addEventListener("click",()=>reset());$("next").addEventListener("click",()=>{if(won&&levelIndex<R.LEVELS.length-1){reset(levelIndex+1);levelSelect.focus();}});
 document.addEventListener("keydown",event=>{
   if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
   if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"){
     if(history.length){event.preventDefault();undo();}
   }else if(event.key==="Escape"&&selected){event.preventDefault();selected=0;render();}
 });
 reset(0);
})();
