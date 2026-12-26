(()=>{
  "use strict";
  const A=window.AtelierDesPlis, el=id=>document.getElementById(id);
  const scenario=el("scenario"),side=el("side"),depth=el("depth"),board=el("board");
  const sideName={left:"gauche",right:"droite",top:"haut",bottom:"bas"};
  let state=A.start(),mode="fold",focusIndex=0,notice="";
  let buttons=[],targetCells=[],outcomeCells=[],modelSize=0;
  const setDisabled=(node,value)=>node.setAttribute("aria-disabled",String(value));
  A.levels.forEach((s,i)=>scenario.add(new Option((i+1)+". "+s.name,i)));
  function say(text){notice=text;el("info").textContent=text;}
  function ensureBoard(){
    if(buttons.length)return;
    for(let i=0;i<36;i++){
      const button=document.createElement("button"),count=document.createElement("span");
      button.type="button";button.className="cell";button.dataset.index=String(i);
      count.setAttribute("aria-hidden","true");button.append(count);
      button.tabIndex=-1;button.hidden=true;
      button.addEventListener("click",()=>chooseCell(i));
      button.addEventListener("focus",()=>setRoving(i,false));
      buttons.push({button,count});board.append(button);
    }
  }
  function ensureModels(size){
    if(modelSize===size)return;
    modelSize=size;targetCells=[];outcomeCells=[];
    for(const [id,cells] of [["target",targetCells],["outcome",outcomeCells]]){
      const host=el(id);host.dataset.cols=String(size);host.replaceChildren();
      for(let i=0;i<size*size;i++){const cell=document.createElement("span");cell.setAttribute("aria-hidden","true");cells.push(cell);host.append(cell);}
    }
  }
  function coordsText(indices,size){
    return indices.length?indices.map(i=>"ligne "+(Math.floor(i/size)+1)+", colonne "+(i%size+1)).join("; "):"aucun trou";
  }
  function setRoving(index,focus){
    if(index<0||index>=state.cells.length)return;
    focusIndex=index;
    buttons.forEach(({button},i)=>button.tabIndex=i===focusIndex&&i<state.cells.length?0:-1);
    if(focus)buttons[focusIndex].button.focus();
  }
  function foldOptions(){
    const available=A.legalFolds(state);
    const validSides=new Set(available.map(m=>m.side));
    const previous=side.value;
    for(const option of side.options)option.disabled=!validSides.has(option.value);
    if(validSides.size&&!validSides.has(previous))side.value=available[0].side;
    const values=available.filter(m=>m.side===side.value).map(m=>m.depth);
    const selected=Number(depth.value);
    if(values.join(",")!==Array.from(depth.options).map(o=>o.value).join(",")){
      depth.replaceChildren();
      if(!values.length)depth.add(new Option("Aucun pli",""));
      else values.forEach(n=>depth.add(new Option(n+(side.value==="left"||side.value==="right"?" col.":" rang."),n)));
    }else if(values.length){
      for(const option of depth.options)option.text=option.value+(side.value==="left"||side.value==="right"?" col.":" rang.");
    }
    if(values.includes(selected))depth.value=String(selected);
    else if(values.length)depth.value=String(values[0]);
    const locked=mode==="punch"||state.status!=="playing"||!available.length;
    side.disabled=locked;depth.disabled=locked;setDisabled(el("fold"),locked);
    return locked?null:A.preview(state,side.value,Number(depth.value));
  }
  function render(){
    ensureBoard();
    const level=A.levels[state.index],terminal=state.status!=="playing";
    ensureModels(level.size);
    const target=new Set(level.target),holes=new Set(state.holes),punched=new Set(state.punched);
    targetCells.forEach((cell,i)=>cell.dataset.hole=target.has(i)?"yes":"no");
    outcomeCells.forEach((cell,i)=>{
      cell.dataset.hole=holes.has(i)?"yes":"no";
      cell.dataset.match=holes.has(i)&&target.has(i)?"yes":"no";
      cell.dataset.extra=holes.has(i)&&!target.has(i)?"yes":"no";
    });
    el("target").setAttribute("aria-label","Modèle : "+coordsText(level.target,level.size));
    el("outcome").setAttribute("aria-label","Résultat déplié : "+coordsText(state.holes,level.size));
    const result=A.matching(state);
    el("matches").textContent=result.correct+" / "+result.total+" trous corrects"+(result.extra?" ; "+result.extra+" en trop":"");
    el("folds").textContent=(level.folds-state.folds)+" / "+level.folds;
    el("punches").textContent=(level.punches-state.punches)+" / "+level.punches;
    el("dimensions").textContent=state.cols+" col. × "+state.rows+" rang.";
    const preview=foldOptions();
    const flap=new Set(preview?.moving||[]),arrival=new Set(preview?.receiving||[]);
    board.dataset.cols=String(state.cols);
    board.dataset.mode=mode;
    focusIndex=Math.min(focusIndex,state.cells.length-1);
    buttons.forEach(({button,count},i)=>{
      const visible=i<state.cells.length;
      button.hidden=!visible;
      button.tabIndex=visible&&i===focusIndex?0:-1;
      if(!visible)return;
      const layers=state.cells[i].length, pierced=punched.has(i);
      button.dataset.flap=flap.has(i)?"yes":"no";
      button.dataset.receiving=arrival.has(i)?"yes":"no";
      button.dataset.layer=layers>1?"many":"one";
      button.dataset.punched=pierced?"yes":"no";
      setDisabled(button,terminal||mode!=="punch"||pierced);
      count.textContent=String(layers);
      const r=Math.floor(i/state.cols)+1,c=i%state.cols+1;
      button.setAttribute("aria-label","Rangée "+r+", colonne "+c+", "+layers+(layers>1?" couches":" couche")+
        (pierced?", percée":flap.has(i)?", rabat":arrival.has(i)?", arrivée":""));
    });
    const modeButton=el("mode");
    modeButton.textContent=state.punches?"Perforation":mode==="punch"?"Retour aux plis":"Perforer";
    modeButton.setAttribute("aria-pressed",String(mode==="punch"));
    setDisabled(modeButton,terminal||state.punches>0);
    setDisabled(el("undo"),!state.history.length);
    el("next").hidden=state.status!=="won"||state.index===A.levels.length-1;
    el("result").dataset.state=state.status;
    el("heading").textContent=state.status==="won"?"Motif réussi":state.status==="lost"?"Motif à reprendre":
      mode==="punch"?"Choisis une case à percer":"Prépare tes plis";
    el("info").textContent=notice;
  }
  function reset(index=state.index){
    state=A.start(index);mode="fold";focusIndex=0;side.value="left";
    notice="Choisis le bord à rabattre. Le rabat hachuré se pose sur les cases bordées.";
    render();
  }
  function chooseCell(index){
    if(state.status!=="playing"||index>=state.cells.length)return;
    setRoving(index,false);
    if(mode!=="punch"){say("Sélectionne Perforer pour choisir un trou.");return;}
    const action=A.punch(state,index);
    if(action.reason==="refused"){say("Cette case est déjà percée.");return;}
    state=action.state;
    notice=state.status==="won"?"Tous les trous correspondent au modèle.":
      state.status==="lost"?(state.last.extra?"Un trou est en trop. Annule pour corriger le motif.":"Le budget de perforations est épuisé. Annule pour réessayer."):
      state.last.count+" "+(state.last.count===1?"couche percée.":"couches percées.")+" Le résultat est déplié au-dessus.";
    render();
  }
  side.addEventListener("change",()=>{notice="Choisis la profondeur du rabat.";render();});
  depth.addEventListener("change",()=>{notice="Vérifie le rabat puis appuie sur Plier.";render();});
  el("fold").addEventListener("click",()=>{
    if(mode!=="fold")return;
    const action=A.fold(state,side.value,Number(depth.value));
    if(action.reason==="refused"){say("Ce pli n'est pas disponible.");return;}
    state=action.state;
    notice="Bord "+sideName[state.last.side]+" plié. "+(A.legalFolds(state).length?
      "Prépare le prochain pli ou passe à la perforation.":"Choisis Perforer pour terminer le motif.");
    render();
  });
  el("mode").addEventListener("click",()=>{
    if(state.status!=="playing"||state.punches)return;
    mode=mode==="fold"?"punch":"fold";
    notice=mode==="punch"?"Chaque case ouverte sera percée à travers toutes ses couches.":"Tu peux encore plier tant que tu n'as pas percé.";
    render();
    if(mode==="punch")setRoving(focusIndex,true);
  });
  function goBack(keepGrid=false){
    const was=state.last?.type;
    const action=A.undo(state);
    if(action.reason==="refused"){say("Aucune action à annuler.");return;}
    state=action.state;
    mode=was==="punch"?"punch":"fold";
    const index=Math.min(focusIndex,state.cells.length-1);
    notice=was==="punch"?"Perforation annulée.":"Pli annulé.";
    focusIndex=index;render();
    if(keepGrid)setRoving(index,true);
  }
  el("undo").addEventListener("click",()=>goBack());
  el("reset").addEventListener("click",()=>reset());
  el("next").addEventListener("click",()=>{
    if(state.status!=="won"||state.index===A.levels.length-1)return;
    scenario.value=String(state.index+1);reset(state.index+1);scenario.focus();
  });
  scenario.addEventListener("change",()=>reset(Number(scenario.value)));
  board.addEventListener("keydown",event=>{
    const d={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[-1,0],ArrowDown:[1,0]}[event.key];
    if(!d)return;
    event.preventDefault();
    const r=Math.floor(focusIndex/state.cols)+d[0],c=focusIndex%state.cols+d[1];
    if(r>=0&&r<state.rows&&c>=0&&c<state.cols)setRoving(r*state.cols+c,true);
  });
  document.addEventListener("keydown",event=>{
    if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){
      event.preventDefault();
      goBack(board.contains(document.activeElement));
    }
  });
  reset();
})();
