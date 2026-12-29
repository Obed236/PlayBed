(()=>{
 "use strict";
 const R=window.RubansRules,$=id=>document.getElementById(id);
 let index=0,values=[],moves=0,chosen=1,history=[],cards=[];
 const level=()=>R.LEVELS[index];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 function message(v,outcome="playing"){text($("info"),v);$("info").dataset.outcome=outcome;}
 function mount(){
  const n=level().start.length;cards=[];$("board").replaceChildren();$("target").replaceChildren();
  $("board").dataset.size=n;$("target").dataset.size=n;
  for(let i=0;i<n;i++){
   const t=make("span","target-item",String(i+1)+" ✓");$("target").append(t);
   const b=make("button","ribbon"),num=make("strong"),face=make("small"),pos=make("small","position","↶ "+(i+1));
   b.type="button";b.dataset.position=i+1;b.append(num,face,pos);
   b.addEventListener("click",()=>choose(i+1));$("board").append(b);cards.push({b,num,face});
  }
 }
 function render(){
  const won=R.won(values);
  cards.forEach(({b,num,face},i)=>{
   const v=values[i],front=v>0;
   text(num,Math.abs(v));text(face,front?"✓ Clair":"↻ Sombre");b.dataset.front=String(front);b.dataset.prefix=String(i<chosen&&!won);
   b.setAttribute("aria-label","Position "+(i+1)+", ruban "+Math.abs(v)+", face "+(front?"claire":"sombre")+". Choisir les "+(i+1)+" premiers.");
   b.setAttribute("aria-pressed",String(chosen===i+1&&!won));b.disabled=won;
  });
  text($("score"),moves+" · minimum "+level().optimum);
  text($("selection"),won?"Tous les rubans sont dans l'ordre et face claire.":"Sélection : "+chosen+" premier"+(chosen>1?"s rubans":" ruban")+".");
  $("flip").disabled=won; $("undo").disabled=!history.length; $("hint").disabled=won;
  $("next").hidden=!(won&&index<R.LEVELS.length-1);
 }
 function choose(k){if(R.won(values))return;chosen=k;render();message("Retourne les "+k+" premier"+(k>1?"s rubans.":" ruban."));}
 function apply(){
  if(R.won(values))return;
  const next=R.flip(values,chosen);if(!next)return;
  history.push({values:values.slice(),moves,chosen});values=next;moves++;
  if(R.won(values)){
   render();
   const extra=moves-level().optimum;
   message(extra===0?"Bravo ! Solution minimale en "+moves+" retournements.":"Bravo ! "+moves+" retournements, soit "+extra+" au-dessus du minimum.","won");
   ($("next").hidden?$("reset"):$("next")).focus();
  }else{render();message("Retournement effectué. Choisis la suite.");}
 }
 function undo(){
  if(!history.length)return;const previous=history.pop();values=previous.values;moves=previous.moves;chosen=previous.chosen;
  render();message("Dernier retournement annulé."); if($("undo").disabled)$("flip").focus();
 }
 function hint(){
  const k=R.hint(values);if(k===null)return;
  chosen=k;render();message("Indice : retourne les "+k+" premier"+(k>1?"s rubans.":" ruban."));
 }
 function reset(i=index){
  index=i;values=level().start.slice();moves=0;chosen=1;history=[];$("level").value=String(index);mount();render();
  message("Retourne les rubans pour atteindre l'ordre cible.");
 }
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);$("level").append(o);});
 $("level").addEventListener("change",()=>{const i=Number($("level").value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("flip").addEventListener("click",apply);$("undo").addEventListener("click",undo);$("hint").addEventListener("click",hint);$("reset").addEventListener("click",()=>reset());
 $("next").addEventListener("click",()=>{if(R.won(values)&&index<R.LEVELS.length-1){reset(index+1);$("level").focus();}});
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
  if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
