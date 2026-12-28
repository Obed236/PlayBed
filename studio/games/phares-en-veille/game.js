(()=>{
 "use strict";
 const R=window.PhareRules,$=id=>document.getElementById(id);
 const board=$("board"),levelSelect=$("level");
 let index=0,state=R.fresh(),history=[],won=false,cells=[];
 const level=()=>R.LEVELS[index];
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const coordinate=i=>"Ligne "+(Math.floor(i/level().size)+1)+", colonne "+(i%level().size+1);
 function message(value,outcome="playing"){text($("info"),value);$("info").dataset.outcome=outcome;}
 function mount(){
   cells=[];board.replaceChildren();board.dataset.size=level().size;
   level().grid.forEach((v,i)=>{
     if(v==="."){
       const b=make("button","tile");b.type="button";b.dataset.cell=i;b.addEventListener("click",()=>act(i));
       board.append(b);cells.push({node:b,open:true});
     }else{
       const e=make("div","rock"),value=make("span", "", v==="#"?"":v),actual=make("small");
       e.dataset.cell=i;e.setAttribute("role","img");e.append(value,actual);board.append(e);cells.push({node:e,open:false,actual});
     }
   });
 }
 function render(){
   const l=level(),s=R.inspect(l,state);
   cells.forEach(({node,open,actual},i)=>{
     if(open){
       const bit=1<<l.index[i],lamp=!!(state.lamps&bit),mark=!!(state.marks&bit),lit=!!(s.lit&bit),conflict=!!(s.conflicts&bit);
       node.dataset.lamp=String(lamp);node.dataset.mark=String(mark);node.dataset.lit=String(lit);node.dataset.conflict=String(conflict);
       text(node,lamp?"✦":mark?"×":lit?"●":"·");
       node.disabled=won;node.setAttribute("aria-label",coordinate(i)+", "+(lamp?"phare":mark?"repère":"vide")+", "+(lit?"éclairée":"non éclairée")+(conflict?", conflit de phares":""));
     }else{
       const clue=s.clues.find(c=>c.cell===i);
       if(!clue){text(actual,"");node.dataset.state="none";node.setAttribute("aria-label",coordinate(i)+", rocher sans chiffre");return;}
       text(actual,clue.count+"/"+clue.target);node.dataset.state=clue.count>clue.target?"over":clue.exact?"exact":"under";
       node.setAttribute("aria-label",coordinate(i)+", rocher "+clue.target+", "+clue.count+" phares adjacents");
     }
   });
   text($("progress"),s.litCount+" / "+l.opens.length);$("progress-bar").max=l.opens.length;$("progress-bar").value=s.litCount;
   $("check").disabled=won;$("hint").disabled=won;$("undo").disabled=!history.length;$("next").hidden=!(won&&index<R.LEVELS.length-1);
 }
 function act(i){
   if(won)return;const next=R.cycle(level(),state,i);if(!next)return;
   history.push(state);state=next;const bit=1<<level().index[i];
   message(state.lamps&bit?"Phare posé.":state.marks&bit?"Repère posé.":"Case vidée.");render();
 }
 function check(){
   if(won)return;const s=R.inspect(level(),state);
   if(s.won){won=true;message(index===R.LEVELS.length-1?"Toutes les baies sont éclairées !":"Baie éclairée, bravo !","won");render();($("next").hidden?$("reset"):$("next")).focus();return;}
   if(s.conflicts){message("Deux phares se voient. Retire l'un d'eux.","invalid");return;}
   const clue=s.clues.find(c=>!c.exact);
   if(clue){message(coordinate(clue.cell)+" : "+clue.count+" phare(s) au lieu de "+clue.target+".","invalid");return;}
   message("Il reste "+(level().opens.length-s.litCount)+" case(s) d'eau non éclairée(s).","invalid");
 }
 function hint(){
   if(won)return;const h=R.hint(level(),state);
   if(!h){message("La baie est correctement éclairée. Appuie sur Vérifier.");return;}
   message("Indice : "+(h.kind==="remove"?"retire le phare":"pose un phare")+" en "+coordinate(h.cell).toLowerCase()+".");
 }
 function undo(){
   if(!history.length)return;const wasNext=document.activeElement===$("next");state=history.pop();won=false;message("Dernier changement annulé.");render();
   if(wasNext||$("undo").disabled)$("check").focus();
 }
 function reset(i=index){index=i;levelSelect.value=String(i);state=R.fresh();history=[];won=false;mount();message("Éclaire toute la baie sans conflit.");render();}
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);levelSelect.append(o);});
 levelSelect.addEventListener("change",()=>{const i=Number(levelSelect.value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("check").addEventListener("click",check);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);
 $("reset").addEventListener("click",()=>reset());$("next").addEventListener("click",()=>{if(won&&index<R.LEVELS.length-1){reset(index+1);levelSelect.focus();}});
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
   if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
