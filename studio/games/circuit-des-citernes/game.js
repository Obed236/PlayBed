(()=>{
  "use strict";
  const A=window.CircuitDesCiternes,el=id=>document.getElementById(id);
  const scenario=el("scenario"),tanks=el("tanks"),valves=el("valves");
  const name=i=>"ABCD"[i];
  let state=A.start(),notice="",focusIndex=0,cards=[],buttons=[];
  const level=()=>A.levels[state.index],setDisabled=(node,value)=>node.setAttribute("aria-disabled",String(value));
  A.levels.forEach((s,i)=>scenario.add(new Option((i+1)+". "+s.name,i)));
  function say(text){notice=text;el("info").textContent=text;}
  function rove(index,focus=false){
    if(index<0||index>=buttons.length)return;
    focusIndex=index;buttons.forEach(({button},i)=>button.tabIndex=i===index?0:-1);
    if(focus)buttons[index].button.focus();
  }
  function build(){
    tanks.replaceChildren();valves.replaceChildren();cards=[];buttons=[];
    const l=level();
    l.capacity.forEach((capacity,i)=>{
      const card=document.createElement("article"),title=document.createElement("h3"),
        tube=document.createElement("div"),data=document.createElement("div"),current=document.createElement("strong"),
        goal=document.createElement("span"),difference=document.createElement("span"),segments=[];
      card.className="tank";card.dataset.tank=name(i);card.setAttribute("role","group");
      title.textContent="Citerne "+name(i);tube.className="tube";tube.setAttribute("aria-hidden","true");
      for(let j=0;j<capacity;j++){
        const segment=document.createElement("span");segment.className="segment";tube.append(segment);segments.push(segment);
      }
      data.className="tank-data";goal.className="goal";difference.className="difference";
      data.append(current,goal,difference);card.append(title,tube,data);tanks.append(card);
      cards.push({card,tube,segments,current,goal,difference});
    });
    l.valves.forEach((_,id)=>{
      const button=document.createElement("button"),direction=document.createElement("strong"),
        amount=document.createElement("span"),limit=document.createElement("span");
      button.type="button";button.className="valve";button.dataset.valve=String(id);button.tabIndex=-1;
      amount.className="amount";limit.className="limit";
      button.append(direction,amount,limit);
      button.addEventListener("click",()=>operate(id));
      button.addEventListener("focus",()=>rove(id));
      valves.append(button);buttons.push({button,direction,amount,limit});
    });
  }
  function render(){
    const l=level(),p=A.progress(state),done=state.status!=="playing";
    el("remaining").textContent=p.remaining+" / "+l.budget;el("water").textContent=p.water+" L";
    el("matches").textContent=p.correct+" / "+p.total+" objectifs";
    cards.forEach(({card,tube,segments,current,goal,difference},i)=>{
      const volume=state.volumes[i],target=l.target[i],capacity=l.capacity[i],delta=target-volume;
      card.dataset.match=delta===0?"yes":"no";card.dataset.volume=String(volume);
      card.setAttribute("aria-label","Citerne "+name(i)+", "+volume+" litres sur "+capacity+
        ", objectif "+target+" litres");
      current.textContent=volume+" / "+capacity+" L";goal.textContent="But "+target+" L";
      difference.textContent=delta===0?"But atteint":delta>0?"Manque "+delta+" L":"Excédent "+(-delta)+" L";
      tube.dataset.zero=target===0?"yes":"no";
      segments.forEach((segment,j)=>{
        segment.dataset.filled=j<volume?"yes":"no";
        segment.dataset.target=j===target-1?"yes":"no";
      });
    });
    buttons.forEach(({button,direction,amount,limit},id)=>{
      const v=A.view(state,id),ready=v.amount>0;
      direction.textContent=name(v.from)+" vers "+name(v.to);
      amount.textContent=ready?"Verse "+v.amount+" L":v.blocked==="empty"?"Source vide":"Citerne pleine";
      limit.textContent="Débit max. "+v.limit+" L";
      button.dataset.from=name(v.from);button.dataset.to=name(v.to);button.dataset.amount=String(v.amount);
      button.dataset.ready=ready?"yes":"no";button.dataset.last=state.last?.id===id?"yes":"no";
      button.setAttribute("aria-label","Vanne "+(id+1)+", "+name(v.from)+" vers "+name(v.to)+", débit maximal "+v.limit+
        " litres, "+(ready?"transfert "+v.amount+" litres, puis inverse le sens":v.blocked==="empty"?"source vide":"destination pleine"));
      setDisabled(button,done||!ready);
    });
    rove(focusIndex);
    setDisabled(el("undo"),!state.history.length);
    el("next").hidden=state.status!=="won"||state.index===A.levels.length-1;
    el("result").dataset.state=state.status;
    el("heading").textContent=state.status==="won"?"Circuit équilibré":state.status==="lost"?"Circuit à reprendre":"Équilibre le circuit";
    el("info").textContent=notice;
  }
  function launch(index=state.index){
    state=A.start(index);focusIndex=A.legalMoves(state)[0]?.id||0;
    notice="Observe les objectifs. Ouvre une vanne pour transférer l'eau et inverser son sens.";
    build();render();
  }
  function operate(id){
    if(state.status!=="playing")return;
    rove(id);
    const v=A.view(state,id);
    if(!v)return;
    const action=A.open(state,id);
    if(action.reason==="refused"){
      say(v.blocked==="empty"?"La citerne "+name(v.from)+" est vide. Aucun coup dépensé.":
        "La citerne "+name(v.to)+" est pleine. Aucun coup dépensé.");return;
    }
    state=action.state;
    notice=v.amount+" L "+(v.amount===1?"transféré":"transférés")+" de "+name(v.from)+" à "+name(v.to)+". Vanne "+(id+1)+" inversée."+
      (state.status==="won"?" Tous les buts sont atteints.":state.status==="lost"?" Coups épuisés. Annule pour réessayer.":"");
    render();
  }
  function goBack(keepGrid=false){
    const action=A.undo(state);
    if(action.reason==="refused"){say("Aucun transfert à annuler.");return;}
    const last=state.last;state=action.state;
    focusIndex=last?.id??focusIndex;
    notice="Transfert annulé. La vanne "+(focusIndex+1)+" retrouve son sens précédent.";
    render();if(keepGrid)rove(focusIndex,true);
  }
  el("undo").addEventListener("click",()=>goBack());
  el("reset").addEventListener("click",()=>launch());
  el("next").addEventListener("click",()=>{
    if(state.status!=="won"||state.index===A.levels.length-1)return;
    scenario.value=String(state.index+1);launch(state.index+1);scenario.focus();
  });
  scenario.addEventListener("change",()=>launch(Number(scenario.value)));
  valves.addEventListener("keydown",event=>{
    const d={ArrowLeft:-1,ArrowRight:1,ArrowUp:-2,ArrowDown:2}[event.key];
    if(d===undefined)return;event.preventDefault();rove(focusIndex+d,true);
  });
  document.addEventListener("keydown",event=>{
    if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){
      event.preventDefault();goBack(valves.contains(document.activeElement));
    }
  });
  launch();
})();
