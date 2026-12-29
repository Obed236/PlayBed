(()=>{
 "use strict";
 const R=window.BinomesRules,$=id=>document.getElementById(id);
 let index=0,state=null,selected=null,history=[],won=false,rows=[],pools={};
 const level=()=>R.LEVELS[index];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 function message(v,outcome="playing"){text($("info"),v);$("info").dataset.outcome=outcome;}
 const kindLabel=k=>k==="numbers"?"nombre":"opération";
 function position(kind,i){return "équation "+(kind==="ops"?i+1:Math.floor(i/2)+1)+(kind==="numbers"?(i%2?" à droite":" à gauche"):"");}
 function mount(){
  rows=[];pools={numbers:[],ops:[]};$("board").replaceChildren();$("numbers").replaceChildren();$("ops").replaceChildren();
  const l=level();
  l.targets.forEach((target,i)=>{
   const card=make("div","equation"),targetNode=make("strong","target","= "+target),verdict=make("div","verdict");
   const controls=[["numbers",2*i],["ops",i],["numbers",2*i+1]].map(([kind,slot])=>{
    const b=make("button");b.type="button";b.dataset.kind=kind;b.dataset.slot=slot;b.addEventListener("click",()=>act(kind,slot));card.append(b);return {b,kind,slot};
   });
   card.append(targetNode,verdict);$("board").append(card);rows.push({card,controls,verdict});
  });
  for(const kind of ["numbers","ops"])l[kind].forEach((value,i)=>{
   const b=make("button"),label=make("strong","",String(value)),detail=make("small");
   b.type="button";b.dataset.token=i;b.dataset.pool=kind;b.append(label,detail);b.addEventListener("click",()=>choose(kind,i));$(kind).append(b);pools[kind].push({b,detail,value});
  });
 }
 function render(){
  const l=level(),s=R.evaluate(l,state);
  rows.forEach(({card,controls,verdict},i)=>{
   const r=s.rows[i];card.dataset.match=String(r.match);card.dataset.invalid=String(r.complete&&!r.match);
   controls.forEach(({b,kind,slot})=>{
    const id=state[kind][slot];b.dataset.empty=String(id===null);text(b,id===null?"?":l[kind][id]);b.disabled=won;
    b.setAttribute("aria-label",position(kind,slot)+", "+kindLabel(kind)+", "+(id===null?"vide":l[kind][id])+(selected?.kind===kind?", poser le jeton choisi":id===null?", choisir un jeton":", retirer le jeton"));
   });
   text(verdict,!r.complete?"À compléter":r.value===null?"Division non entière":r.match?"✓ Cible atteinte":"Résultat : "+r.value+" · cible "+l.targets[i]);
  });
  for(const kind of ["numbers","ops"])pools[kind].forEach(({b,detail,value},i)=>{
   const at=state[kind].indexOf(i),isSelected=selected?.kind===kind&&selected.index===i;
   b.dataset.used=String(at>=0);b.setAttribute("aria-pressed",String(isSelected));b.disabled=won;
   text(detail,at<0?"Libre":"Éq. "+(kind==="ops"?at+1:Math.floor(at/2)+1));
   b.setAttribute("aria-label",kindLabel(kind)+" "+value+", "+(at<0?"libre":position(kind,at))+(isSelected?", choisi":""));
  });
  text($("progress"),s.count+" / "+l.targets.length);$("check").disabled=won;$("hint").disabled=won;$("undo").disabled=!history.length;
  $("next").hidden=!(won&&index<R.LEVELS.length-1);
 }
 function choose(kind,i){if(won)return;selected=selected?.kind===kind&&selected.index===i?null:{kind,index:i};render();message(selected?kindLabel(kind)+" "+level()[kind][i]+" choisi. Touche sa case.":"Choix annulé.");}
 function act(kind,slot){
  if(won)return;
  if(selected&&selected.kind!==kind){message("Choisis un jeton de type "+kindLabel(kind)+".","invalid");return;}
  if(!selected&&state[kind][slot]===null){message("Choisis d'abord un jeton.");return;}
  const value=selected?selected.index:null,next=R.assign(level(),state,kind,slot,value);
  if(!next){selected=null;render();message("Jeton déjà à cette place.");return;}
  history.push(state);state=next;selected=null;render();message(value===null?"Jeton retiré.":"Jeton placé.");
 }
 function check(){
  if(won)return;const s=R.evaluate(level(),state);
  if(s.won){won=true;selected=null;render();message(index===R.LEVELS.length-1?"Tous les binômes sont résolus !":"Bravo, toutes les cibles sont atteintes !","won");($("next").hidden?$("reset"):$("next")).focus();}
  else message(s.rows.some(r=>!r.complete)?"Équations incomplètes.":"Il reste des cibles à corriger.","invalid");
 }
 function hint(){if(won)return;const h=R.hint(level(),state);message(h?"Indice : "+level()[h.kind][h.value]+" dans "+position(h.kind,h.slot)+".":"Toutes les cibles correspondent. Valide les équations.");}
 function undo(){if(!history.length)return;state=history.pop();selected=null;won=false;render();message("Dernier placement annulé.");if($("undo").disabled)$("check").focus();}
 function reset(i=index){index=i;state=R.fresh(level());selected=null;history=[];won=false;$("level").value=String(index);mount();render();message("Place chaque jeton dans une équation.");}
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);$("level").append(o);});
 $("level").addEventListener("change",()=>{const i=Number($("level").value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("check").addEventListener("click",check);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);$("reset").addEventListener("click",()=>reset());
 $("next").addEventListener("click",()=>{if(won&&index<R.LEVELS.length-1){reset(index+1);$("level").focus();}});
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
  if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
