(() => {
 "use strict";
 const R=window.BlasonRules,$=id=>document.getElementById(id);
 const board=$("board"),hand=$("hand"),levelSelect=$("level"),playButton=$("play"),passButton=$("pass"),nextButton=$("next"),resetButton=$("reset");
 const info=$("info"),history=$("history");
 let levelIndex=0,state=R.fresh(R.LEVELS[0]),selected=null;
 const banners=[],cards=[];
 const text=(node,v)=>{const s=String(v);if(node.textContent!==s)node.textContent=s;};
 const make=(tag,cls,label)=>{const node=document.createElement(tag);if(cls)node.className=cls;if(label!==undefined)node.textContent=label;return node;};
 const level=()=>R.LEVELS[levelIndex];
 const signed=v=>v>0?"+"+v:String(v);
 const owner=v=>v>0?"Toi":v<0?"Rival":"Neutre";
 const cardLabel=c=>R.NAMES[c.from]+" vers "+R.NAMES[c.to];
 function status(message,outcome=R.outcome(state)){text(info,message);info.dataset.outcome=outcome;}
 function mount(){
   R.LEVELS.forEach((l,i)=>{const o=make("option","",String(i+1)+". "+l.name);o.value=String(i);levelSelect.append(o);});
   R.NAMES.forEach((name,i)=>{
     const panel=make("section","banner"),title=make("h2","",name),value=make("strong"),who=make("small"),scale=make("div","scale");
     panel.dataset.banner=i;scale.setAttribute("aria-hidden","true");const ticks=[];
     for(let q=-R.LIMIT;q<=R.LIMIT;q++){const tick=make("span");scale.append(tick);ticks.push(tick);}
     panel.append(title,value,scale,who);board.append(panel);banners.push({panel,value,who,ticks});
   });
   R.CARDS.forEach(c=>{
     const b=make("button","tactic-card"),route=make("span","",R.NAMES[c.from]+" → "+R.NAMES[c.to]),quantity=make("strong","",c.power+" unité"+(c.power===1?"":"s")),reason=make("span","card-reason");
     b.type="button";b.dataset.card=c.id;b.append(route,quantity,reason);
     b.addEventListener("click",()=>select(c.id));hand.append(b);cards.push({b,reason});
   });
 }
 function why(id,allowed){
   if(!(state.hands[0]&(1<<id)))return "Jouée";
   if(id===state.last)return "Trajet en pause";
   if(!allowed.has(id))return "Hors limite";
   return "Disponible";
 }
 function paint(){
   const result=R.outcome(state),active=result==="playing"&&state.turn===0,allowed=new Set(active?R.legal(state):[]);
   if(!allowed.has(selected))selected=null;
   const [you,rival]=R.score(state.tracks);
   text($("progress"),state.round+" / "+R.TURNS);text($("player-score"),you+" / 3");text($("rival-score"),rival+" / 3");
   banners.forEach(({panel,value,who,ticks},i)=>{
     const v=state.tracks[i];panel.dataset.owner=v>0?"player":v<0?"rival":"neutral";
     text(value,signed(v));text(who,owner(v));panel.setAttribute("aria-label",R.NAMES[i]+", influence "+signed(v)+", "+owner(v));
     ticks.forEach((tick,k)=>tick.dataset.current=String(k===v+R.LIMIT));
   });
   const remaining=R.CARDS.filter(c=>state.hands[1]&(1<<c.id)).length;
   text($("rival-cards"),"Rival : "+remaining+" carte"+(remaining===1?"":"s"));
   cards.forEach(({b,reason},id)=>{
     const c=R.CARDS[id],label=active?why(id,allowed):result==="playing"?"Attends":"Duel terminé";
     b.disabled=!active||!allowed.has(id);b.setAttribute("aria-pressed",String(id===selected));
     b.setAttribute("aria-label",cardLabel(c)+", "+c.power+" unité"+(c.power===1?"":"s")+", "+label);
     text(reason,label);
   });
   if(selected===null){text($("selection"),active?(allowed.size?"Choisis une carte disponible.":"Aucune carte jouable. Passe ton tour."):"");}
   else {
     const next=R.preview(state,selected),c=R.CARDS[selected];
     text($("selection"),R.NAMES[c.from]+" "+signed(state.tracks[c.from])+" → "+signed(next[c.from])+" ; "+R.NAMES[c.to]+" "+signed(state.tracks[c.to])+" → "+signed(next[c.to])+".");
   }
   playButton.disabled=!active||selected===null;passButton.hidden=!active||allowed.size>0;
   nextButton.hidden=!(result==="won"&&levelIndex<R.LEVELS.length-1);
   history.replaceChildren(...state.log.map(entry=>{
     const side=entry.side===0?"Toi":"Rival",move=entry.id===null?"passe":cardLabel(R.CARDS[entry.id])+" · "+R.CARDS[entry.id].power;
     return make("li","",side+" : "+move+" | "+entry.tracks.map((v,i)=>R.NAMES[i]+" "+signed(v)).join(", "));
   }));
 }
 function rivalTurn(){
   if(R.outcome(state)!=="playing"||state.turn!==1)return "";
   const id=R.bot(level(),state),next=R.play(state,id);if(!next)return "";
   state=next;return id===null?"Le rival passe.":"Rival : "+cardLabel(R.CARDS[id])+" · "+R.CARDS[id].power+".";
 }
 function finishMessage(){
   const result=R.outcome(state),[a,b]=R.score(state.tracks);
   return result==="won"?"Victoire ! "+a+" blason"+(a===1?"":"s")+" contre "+b+".":result==="lost"?"Le rival remporte le duel, "+b+" à "+a+".":"Égalité, "+a+" à "+b+".";
 }
 function select(id){
   if(state.turn!==0||R.outcome(state)!=="playing"||!R.legal(state).includes(id))return;
   selected=selected===id?null:id;paint();
 }
 function commit(id){
   if(state.turn!==0||R.outcome(state)!=="playing")return;
   const next=R.play(state,id);if(!next)return;
   state=next;selected=null;
   const response=rivalTurn(),result=R.outcome(state);paint();
   if(result!=="playing"){
     status(finishMessage(),result);(nextButton.hidden?resetButton:nextButton).focus();return;
   }
   const allowed=R.legal(state);
   status((response?response+" ":"")+(allowed.length?"À toi de jouer.":"Aucune carte jouable ; passe."));
   (allowed.length?cards[allowed[0]].b:passButton).focus();
 }
 function reset(index=levelIndex){
   levelIndex=index;levelSelect.value=String(index);selected=null;state=R.fresh(level());
   const response=rivalTurn();paint();
   status((response?response+" ":"")+"Choisis ta première carte.");
 }
 mount();
 levelSelect.addEventListener("change",()=>{const i=Number(levelSelect.value);if(Number.isInteger(i)&&i>=0&&i<R.LEVELS.length)reset(i);});
 playButton.addEventListener("click",()=>{if(selected!==null)commit(selected);});
 passButton.addEventListener("click",()=>commit(null));resetButton.addEventListener("click",()=>reset());
 nextButton.addEventListener("click",()=>{if(R.outcome(state)==="won"&&levelIndex<R.LEVELS.length-1){reset(levelIndex+1);levelSelect.focus();}});
 reset(0);
})();
