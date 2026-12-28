(()=>{
 "use strict";
 const R=window.RectoRules,$=id=>document.getElementById(id);
 const board=$("board"),levelSelect=$("level");
 let levelIndex=0,mask=R.fresh(R.LEVELS[0]),history=[],won=false,cards=[],rowSums=[],colSums=[];
 const level=()=>R.LEVELS[levelIndex];
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const coordinates=i=>[Math.floor(i/level().width)+1,i%level().width+1];
 function message(message,outcome="playing"){text($("info"),message);$("info").dataset.outcome=outcome;}
 function makeSum(label){
   const e=make("div","sum"),actual=make("strong"),target=make("small");e.setAttribute("role","group");e.append(actual,target);board.append(e);return {e,actual,target,label};
 }
 function mount(){
   cards=[];rowSums=[];colSums=[];board.replaceChildren();board.dataset.cols=level().width;
   for(let r=0;r<level().height;r++){
     for(let c=0;c<level().width;c++){
       const i=r*level().width+c,b=make("button","tile"),side=make("span","side"),value=make("strong"),other=make("small");
       b.type="button";b.dataset.index=i;b.dataset.fixed=String(R.locked(level(),i));
       b.append(side,value,other);b.addEventListener("click",()=>flip(i));board.append(b);cards.push({b,side,value,other});
     }
     rowSums.push(makeSum("Ligne "+(r+1)));
   }
   for(let c=0;c<level().width;c++)colSums.push(makeSum("Colonne "+(c+1)));
   board.append(make("span","corner","Cibles"));
 }
 function updateSum(item,actual,target){
   text(item.actual,actual);text(item.target,"/ "+target);item.e.dataset.exact=String(actual===target);
   item.e.setAttribute("aria-label",item.label+", somme "+actual+", cible "+target+(actual===target?", exacte":""));
 }
 function render(){
   const l=level(),s=R.inspect(l,mask);
   cards.forEach(({b,side,value,other},i)=>{
     const f=R.face(mask,i),fixed=R.locked(l,i),[r,c]=coordinates(i);
     b.dataset.face=String(f);b.disabled=won||fixed;text(side,(fixed?"Fixe · ":"")+(f?"V":"R"));text(value,s.values[i]);text(other,"Autre "+l.cards[i][1-f]);
     b.setAttribute("aria-label","Ligne "+r+", colonne "+c+", "+(f?"verso":"recto")+" "+s.values[i]+", autre face "+l.cards[i][1-f]+(fixed?", fixe":""));
   });
   rowSums.forEach((sum,i)=>updateSum(sum,s.rows[i],l.rows[i]));
   colSums.forEach((sum,i)=>updateSum(sum,s.cols[i],l.cols[i]));
   const count=s.rows.filter((v,i)=>v===l.rows[i]).length+s.cols.filter((v,i)=>v===l.cols[i]).length,total=l.height+l.width;
   text($("progress"),count+" / "+total);$("progress-bar").max=total;$("progress-bar").value=count;
   $("check").disabled=won;$("hint").disabled=won;$("undo").disabled=!history.length;
   $("next").hidden=!(won&&levelIndex<R.LEVELS.length-1);
 }
 function flip(i){
   if(won)return;const next=R.flip(level(),mask,i);if(next===null)return;
   history.push(mask);mask=next;message("Carte retournée.");render();
 }
 function check(){
   if(won)return;const s=R.inspect(level(),mask);
   if(s.won){won=true;message(levelIndex===R.LEVELS.length-1?"Toutes les grilles sont résolues !":"Toutes les sommes sont exactes !","won");render();($("next").hidden?$("reset"):$("next")).focus();return;}
   const r=s.rows.findIndex((v,i)=>v!==level().rows[i]),c=s.cols.findIndex((v,i)=>v!==level().cols[i]);
   message(r>=0?"Ligne "+(r+1)+" : "+s.rows[r]+" au lieu de "+level().rows[r]+".":"Colonne "+(c+1)+" : "+s.cols[c]+" au lieu de "+level().cols[c]+".","invalid");
 }
 function hint(){
   if(won)return;const h=R.hint(level(),mask);
   if(!h){message("Toutes les sommes sont exactes. Appuie sur Vérifier.");return;}
   const [r,c]=coordinates(h.index);message("Indice : retourne la carte ligne "+r+", colonne "+c+" vers le "+(h.face?"verso.":"recto."));
 }
 function undo(){
   if(!history.length)return;const wasNext=document.activeElement===$("next");mask=history.pop();won=false;message("Dernier retournement annulé.");render();
   if(wasNext||$("undo").disabled)$("check").focus();
 }
 function reset(i=levelIndex){levelIndex=i;levelSelect.value=String(i);mask=R.fresh(level());history=[];won=false;mount();message("Retourne les cartes pour atteindre les sommes cibles.");render();}
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);levelSelect.append(o);});
 levelSelect.addEventListener("change",()=>{const i=Number(levelSelect.value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("check").addEventListener("click",check);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);
 $("reset").addEventListener("click",()=>reset());$("next").addEventListener("click",()=>{if(won&&levelIndex<R.LEVELS.length-1){reset(levelIndex+1);levelSelect.focus();}});
 document.addEventListener("keydown",event=>{
   if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
   if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
