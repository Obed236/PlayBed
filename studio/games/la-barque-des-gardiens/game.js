(()=>{
 "use strict";
 const R=window.BarqueRules,$=id=>document.getElementById(id);
 let index=0,state=R.fresh(),selected=0,trips=0,history=[],cards=[];
 const level=()=>R.LEVELS[index];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 function message(v,outcome="playing"){text($("info"),v);$("info").dataset.outcome=outcome;}
 function mount(){
  const l=level();cards=[];$("left").replaceChildren();$("right").replaceChildren();$("pairs").replaceChildren();
  l.edges.forEach(([a,b])=>$("pairs").append(make("span","pair",l.items[a]+" + "+l.items[b])));
  l.items.forEach((name,i)=>{
   const b=make("button","crate",name);b.type="button";b.dataset.item=i;b.addEventListener("click",()=>choose(i));cards.push(b);
  });
 }
 function render(){
  const l=level(),won=R.won(l,state);
  // Reinsert the same controls on their current shores, preserving identity.
  const left=[],right=[];
  cards.forEach((b,i)=>{
   const onRight=!!(state.right&(1<<i)),available=Number(onRight)===state.side;
   b.dataset.side=onRight?"right":"left";b.disabled=won||!available;b.setAttribute("aria-pressed",String(!!(selected&(1<<i))));
   b.setAttribute("aria-label",l.items[i]+", rive "+(onRight?"droite":"gauche")+(available?", disponible":", gardien absent")+(selected&(1<<i)?", sélectionnée":""));
   (onRight?right:left).push(b);
  });
  const active=document.activeElement;
  $("left").replaceChildren(...left);$("right").replaceChildren(...right);
  if(cards.includes(active)&&!active.disabled)active.focus();
  text($("left-guard"),state.side===0?"Gardien et barque ici":"Rive non surveillée");
  text($("right-guard"),state.side===1?"Gardien et barque ici":"Rive non surveillée");
  text($("score"),trips+" · minimum "+l.optimum+" · "+R.count(state.right)+"/"+l.n);
  text($("selection"),won?"Toutes les caisses sont arrivées.":"Capacité "+l.capacity+" · "+R.count(selected)+" sélectionnée(s). Traversée à vide permise.");
  $("cross").disabled=won;$("hint").disabled=won;$("undo").disabled=!history.length;$("next").hidden=!(won&&index<R.LEVELS.length-1);
 }
 function choose(i){
  if(R.won(level(),state)||cards[i].disabled)return;
  const next=selected^(1<<i);
  if(R.count(next)>level().capacity){message("La barque est pleine. Désélectionne une caisse.","invalid");return;}
  selected=next;render();message(level().items[i]+(selected&(1<<i)?" sélectionnée.":" désélectionnée."));
 }
 function cross(){
  if(R.won(level(),state))return;
  const p=R.proposed(level(),state,selected);
  if(!p||!p.ok){
   if(p?.reason==="conflict"){const [a,b]=p.conflicts[0],items=level().items;message(items[a]+" et "+items[b]+" ne peuvent rester sans gardien.","invalid");}
   else message("Chargement impossible.","invalid");
   return;
  }
  history.push({state,trips,selected});state=p.next;trips++;selected=0;render();
  if(R.won(level(),state)){
   const extra=trips-level().optimum;message(extra===0?"Bravo ! Trajet minimal en "+trips+" traversées.":"Bravo ! "+trips+" traversées, "+extra+" au-dessus du minimum.","won");
   ($("next").hidden?$("reset"):$("next")).focus();
  }else message("Traversée réussie. Le gardien est sur l'autre rive.");
 }
 function undo(){
  if(!history.length)return;const previous=history.pop();state=previous.state;trips=previous.trips;selected=previous.selected;render();message("Dernière traversée annulée.");if($("undo").disabled)$("cross").focus();
 }
 function hint(){
  const h=R.hint(level(),state);if(h===null)return;
  selected=h;render();
  const names=level().items.filter((_,i)=>h&(1<<i));
  message(names.length?"Indice : traverse avec "+names.join(" et ")+".":"Indice : traverse à vide.");
 }
 function reset(i=index){index=i;state=R.fresh();selected=0;trips=0;history=[];$("level").value=String(index);mount();render();message("Choisis jusqu'à "+level().capacity+" caisse(s), puis traverse.");}
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);$("level").append(o);});
 $("level").addEventListener("change",()=>{const i=Number($("level").value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("cross").addEventListener("click",cross);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);$("reset").addEventListener("click",()=>reset());
 $("next").addEventListener("click",()=>{if(R.won(level(),state)&&index<R.LEVELS.length-1){reset(index+1);$("level").focus();}});
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
  if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
