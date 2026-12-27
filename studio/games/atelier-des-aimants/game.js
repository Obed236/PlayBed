(function(){
  "use strict";
  const R=window.Aimants,$=id=>document.getElementById(id);
  const el={level:$("level"),board:$("board"),remaining:$("remaining"),selection:$("selection"),
    pull:$("pull"),push:$("push"),undo:$("undo"),hint:$("hint"),reset:$("reset"),next:$("next"),
    result:$("result"),status:$("status"),tip:$("tip")};
  const names={pull:"attire",push:"repousse",both:"réversible"};
  const symbols={pull:"+",push:"−",both:"±"};
  let state,history,selected,cells=[],poles=[];
  R.LEVELS.forEach((l,i)=>el.level.add(new Option((i+1)+" · "+l.name,String(i))));
  const cellName=id=>"ligne "+(Math.floor(id/R.SIZE)+1)+", colonne "+(id%R.SIZE+1);
  function message(text){if(el.status.textContent!==text)el.status.textContent=text;}
  function build(){
    const l=R.LEVELS[state.level];
    el.board.replaceChildren();cells=[];poles=[];
    for(let id=0;id<R.SIZE*R.SIZE;id++){
      const index=l.poles.findIndex(p=>p.cell===id);
      const cell=document.createElement(index<0?"div":"button");
      cell.className="cell";cell.dataset.cell=String(id);
      if(index>=0){
        cell.type="button";cell.classList.add("pole");
        cell.dataset.pole=String(index);cell.dataset.type=l.poles[index].type;
        cell.textContent=(index+1)+" "+symbols[l.poles[index].type];
        cell.addEventListener("click",()=>select(index));
        poles[index]=cell;
      }else{
        cell.setAttribute("role","img");
        const disc=document.createElement("span");
        disc.className="disc";disc.setAttribute("aria-hidden","true");cell.append(disc);
      }
      cells.push(cell);el.board.append(cell);
    }
  }
  function previewText(button,dir,enabled,preview){
    button.disabled=state.status!=="playing"||!enabled||!preview;
    button.querySelector("small").textContent=state.status!=="playing"?"Partie terminée":
      !enabled?"Pôle fixe":!preview?"Aucun déplacement":
        preview.moves.length+" pièce"+(preview.moves.length===1?"":"s");
  }
  function render(){
    const l=R.LEVELS[state.level],p=l.poles[selected];
    const visible=new Set(R.field(state.level,selected));
    cells.forEach((node,id)=>{
      const index=l.poles.findIndex(x=>x.cell===id),steel=state.pieces.includes(id),target=l.targets.includes(id);
      node.classList.toggle("field",visible.has(id));
      node.classList.toggle("steel",steel);node.classList.toggle("target",target);
      node.classList.toggle("wall",l.walls.includes(id));node.classList.toggle("filled",steel&&target);
      if(index>=0){
        node.disabled=state.status!=="playing";
        node.setAttribute("aria-pressed",String(index===selected));
        node.setAttribute("aria-label","Aimant "+(index+1)+", "+names[l.poles[index].type]+", "+cellName(id));
      }else{
        let text=l.walls.includes(id)?"Mur":steel&&target?"Cible occupée":steel?"Pièce d’acier":target?"Cible vide":"Case vide";
        if(visible.has(id))text+=", dans le champ";
        node.setAttribute("aria-label",text+", "+cellName(id));
      }
    });
    el.remaining.textContent=String(l.budget-state.used)+" / "+l.budget;
    const filled=state.pieces.filter(id=>l.targets.includes(id)).length;
    el.selection.textContent="Aimant "+(selected+1)+" · "+names[p.type]+" · Cibles "+filled+"/"+l.targets.length;
    previewText(el.pull,"pull",p.type!=="push",R.pulse(state,selected,"pull"));
    previewText(el.push,"push",p.type!=="pull",R.pulse(state,selected,"push"));
    el.undo.disabled=history.length===1;
    el.hint.disabled=state.status!=="playing";
    el.next.hidden=state.status!=="won"||state.level===R.LEVELS.length-1;
    el.next.disabled=el.next.hidden;
    el.reset.textContent=state.status==="playing"?"Recommencer":"Rejouer";
    el.result.dataset.state=state.status;
    el.tip.textContent=l.tip;
  }
  function select(index){
    if(state.status!=="playing"||!Number.isInteger(index)||!poles[index])return;
    selected=index;render();
  }
  function begin(index){
    if(!Number.isInteger(index)||index<0||index>=R.LEVELS.length)return;
    state=R.start(index);history=[state];selected=0;el.level.value=String(index);
    build();render();message("Choisis un aimant puis une impulsion.");
  }
  function fire(direction){
    if(state.status!=="playing")return;
    const p=R.LEVELS[state.level].poles[selected];
    if(p.type!=="both"&&p.type!==direction){
      message("Cet aimant "+names[p.type]+" : l’autre sens est indisponible.");return;
    }
    const active=document.activeElement,out=R.act(state,selected,direction);
    if(out.reason!=="moved"){message("Cette impulsion ne déplace aucune pièce.");return;}
    state=out.state;history.push(state);render();
    if(state.status==="won"){
      message(state.level===R.LEVELS.length-1?"Dernier atelier réussi !":"Atelier réussi !");
      (el.next.hidden?el.reset:el.next).focus({preventScroll:true});
    }else if(state.status==="lost"){
      message(state.used>=R.LEVELS[state.level].budget?"Plus d’impulsions. Annule un coup ou rejoue.":"Plus aucun déplacement possible. Annule un coup ou rejoue.");
      el.reset.focus({preventScroll:true});
    }else{
      message(out.moves.length+" pièce"+(out.moves.length===1?"":"s")+" déplacée"+(out.moves.length===1?"":"s")+".");
      if((active===el.pull||active===el.push)&&active.disabled)poles[selected].focus({preventScroll:true});
    }
  }
  el.pull.addEventListener("click",()=>fire("pull"));
  el.push.addEventListener("click",()=>fire("push"));
  el.undo.addEventListener("click",()=>{
    if(history.length<=1)return;
    const active=document.activeElement;
    history.pop();state=history.at(-1);render();message("Dernière impulsion annulée.");
    if(active===el.undo&&el.undo.disabled)poles[selected].focus({preventScroll:true});
  });
  el.hint.addEventListener("click",()=>{
    if(state.status!=="playing")return;
    const suggestion=R.hint(state);
    if(!suggestion){message("Aucune solution dans le budget restant. Annule un coup.");return;}
    select(suggestion.pole);
    message("Indice : "+(suggestion.direction==="pull"?"attire":"repousse")+" avec l’aimant "+(suggestion.pole+1)+".");
  });
  el.reset.addEventListener("click",()=>{begin(state.level);poles[0].focus({preventScroll:true});});
  el.next.addEventListener("click",()=>{
    if(state.status!=="won"||state.level>=R.LEVELS.length-1)return;
    begin(state.level+1);poles[0].focus({preventScroll:true});
  });
  el.level.addEventListener("change",()=>begin(Number(el.level.value)));
  document.addEventListener("keydown",event=>{
    if(event.repeat||event.altKey||event.ctrlKey||event.metaKey||state.status!=="playing")return;
    const target=event.target;
    if(target&&(["SELECT","INPUT","TEXTAREA","SUMMARY","A"].includes(target.tagName)||target.isContentEditable))return;
    const key=event.key.toLowerCase();
    if(/^[1-4]$/.test(key)&&poles[Number(key)-1]){
      event.preventDefault();select(Number(key)-1);poles[selected].focus({preventScroll:true});
    }else if(key==="a"||key==="r"){
      event.preventDefault();fire(key==="a"?"pull":"push");
    }
  });
  begin(0);
})();
