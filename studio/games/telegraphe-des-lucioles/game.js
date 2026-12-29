(()=>{
 "use strict";
 const R=window.TelegrapheRules,$=id=>document.getElementById(id);
 let index=0,bits=[],history=[],won=false,inputs=[],relays=[],outputs=[];
 const level=()=>R.LEVELS[index];
 const make=(tag,cls,label)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(label!==undefined)e.textContent=label;return e;};
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 function message(value,outcome="playing"){text($("info"),value);$("info").dataset.outcome=outcome;}
 function mount(){
   inputs=[];relays=[];outputs=[];$("inputs").replaceChildren();$("relays").replaceChildren();$("outputs").replaceChildren();
   const l=level();
   for(let i=0;i<l.n;i++){
     const b=make("button"),name=make("strong","",R.label(l,i)),bit=make("span","bit");
     b.type="button";b.dataset.input=i;b.append(name,bit);b.addEventListener("click",()=>act(i));
     $("inputs").append(b);inputs.push({b,bit});
   }
   l.gates.forEach(([op,a,b],i)=>{
     const card=make("div","relay"),name=make("strong","",R.label(l,l.n+i)),formula=make("span","formula"),bit=make("span","bit");
     card.append(name,formula,bit);$("relays").append(card);relays.push({card,formula,bit,op,a,b});
   });
   l.outputs.forEach((v,i)=>{
     const card=make("div","output"),title=make("strong","",R.label(l,v)),actual=make("span"),verdict=make("span","verdict");
     card.append(title,actual,verdict);$("outputs").append(card);outputs.push({card,actual,verdict});
   });
 }
 function render(){
   const l=level(),s=R.evaluate(l,bits);
   inputs.forEach(({b,bit},i)=>{
     const v=bits[i];b.setAttribute("aria-label","Entrée "+R.label(l,i)+", "+(v?"allumée":"éteinte"));b.setAttribute("aria-pressed",String(!!v));b.disabled=won;text(bit,v);bit.dataset.value=String(v);
   });
   relays.forEach(({card,formula,bit,op,a,b},i)=>{
     const v=s.values[l.n+i];text(formula,R.label(l,a)+" ("+s.values[a]+") "+op+" "+R.label(l,b)+" ("+s.values[b]+")");bit.dataset.value=String(v);text(bit,v);
     card.setAttribute("aria-label",R.label(l,l.n+i)+" : "+formula.textContent+" donne "+v);
   });
   outputs.forEach(({card,actual,verdict},i)=>{
     card.dataset.match=String(s.matches[i]);text(actual,"Actuel "+s.outputs[i]+" · Cible "+l.targets[i]);text(verdict,s.matches[i]?"✓ Conforme":"× À régler");
   });
   text($("progress"),s.count+" / "+l.outputs.length);$("progress-bar").max=l.outputs.length;$("progress-bar").value=s.count;
   $("check").disabled=won;$("hint").disabled=won;$("undo").disabled=!history.length;$("next").hidden=!(won&&index<R.LEVELS.length-1);
 }
 function act(i){if(won)return;const next=R.toggle(level(),bits,i);if(!next)return;history.push(bits);bits=next;render();message("Entrée "+R.label(level(),i)+(bits[i]?" allumée.":" éteinte."));}
 function check(){
   if(won)return;
   const s=R.evaluate(level(),bits);
   if(s.won){won=true;message(index===R.LEVELS.length-1?"Tous les télégraphes sont prêts !":"Signal parfait, bravo !","won");render();($("next").hidden?$("reset"):$("next")).focus();}
   else message("Il reste "+(level().outputs.length-s.count)+" lampe(s) à régler.","invalid");
 }
 function hint(){if(won)return;const h=R.hint(level(),bits);message(h?"Indice : "+(h.value?"allume":"éteins")+" l’entrée "+R.label(level(),h.index)+".":"Toutes les lampes correspondent. Valide le signal.");}
 function undo(){if(!history.length)return;const wasWon=won;bits=history.pop();won=false;render();message("Dernier changement annulé.");if(wasWon||$("undo").disabled)$("check").focus();}
 function reset(i=index){index=i;bits=R.fresh(level());history=[];won=false;$("level").value=String(index);mount();render();message("Règle les entrées pour atteindre les lampes cibles.");}
 R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);$("level").append(o);});
 $("level").addEventListener("change",()=>{const i=Number($("level").value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 $("check").addEventListener("click",check);$("hint").addEventListener("click",hint);$("undo").addEventListener("click",undo);$("reset").addEventListener("click",()=>reset());
 $("next").addEventListener("click",()=>{if(won&&index<R.LEVELS.length-1){reset(index+1);$("level").focus();}});
 document.addEventListener("keydown",event=>{if(event.target?.closest?.("a[href],details,input,select,textarea,[contenteditable]"))return;
   if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&history.length){event.preventDefault();undo();}
 });
 reset(0);
})();
