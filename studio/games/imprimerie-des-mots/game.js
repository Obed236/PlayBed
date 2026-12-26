(function(){
  "use strict";
  const R=globalThis.ImprimerieRules;
  const by=id=>document.getElementById(id);
  const levelSelect=by("level"),remaining=by("remaining"),matched=by("matched"),head=by("board-head"),body=by("board-body");
  const clues=by("clues"),bank=by("bank"),levers=by("levers"),result=by("result"),heading=by("heading"),notice=by("notice");
  const undo=by("undo"),reset=by("reset"),next=by("next");
  let state=R.create(),rows=[],cells=[],buttons=[];
  const el=(tag,text=null)=>{const node=document.createElement(tag);if(text!==null)node.textContent=text;return node;};
  const guard=(node,disabled)=>node.setAttribute("aria-disabled",String(disabled));
  for(const [i,level] of R.levels.entries()){const option=el("option",(i+1)+". "+level.name);option.value=String(i);levelSelect.append(option);}
  function build(){
    const level=R.levels[state.level];
    levelSelect.value=String(state.level);
    const top=el("tr"),corner=el("th","N°");corner.scope="col";top.append(corner);
    for(let c=0;c<level.cols;c++){const th=el("th",String(c+1));th.scope="col";top.append(th);}
    head.replaceChildren(top);
    rows=[];cells=[];
    for(let r=0;r<level.rows;r++){
      const row=el("tr"),th=el("th",String(r+1));th.scope="row";row.append(th);
      const line=[];
      for(let c=0;c<level.cols;c++){const td=el("td");row.append(td);line.push(td);}
      cells.push(line);rows.push(row);
    }
    body.replaceChildren(...rows);
    clues.replaceChildren(...level.clues.map(clue=>el("li",clue)));
    bank.replaceChildren(...level.bank.map(word=>el("li",word)));
    levers.dataset.count=String(level.cols-1);
    buttons=[];
    const groups=[];
    for(let i=0;i<level.cols-1;i++){
      const group=el("div");group.className="lever";
      const label=el("span",(i+1)+" / "+(i+2));label.className="pair";group.append(label);
      for(const dir of [1,-1]){
        const button=el("button",dir===1?"↓ ↑":"↑ ↓");button.type="button";
        button.dataset.lever=String(i);button.dataset.dir=String(dir);
        button.setAttribute("aria-label",dir===1?
          "Colonne "+(i+1)+" descend, colonne "+(i+2)+" monte":
          "Colonne "+(i+1)+" monte, colonne "+(i+2)+" descend");
        button.addEventListener("click",()=>act(i,dir));
        buttons.push(button);group.append(button);
      }
      groups.push(group);
    }
    levers.replaceChildren(...groups);
  }
  function render(message="",changed=-1){
    const level=R.levels[state.level],count=R.matchCount(level,state.board);
    state.board.forEach((line,r)=>{
      rows[r].dataset.exact=String(line.join("")===level.words[r]);
      // Row identity and correctness are announced without relying on colour.
      rows[r].firstElementChild.setAttribute("aria-label","Ligne "+(r+1)+(line.join("")===level.words[r]?", mot exact":", mot à composer"));
      line.forEach((value,c)=>{
        cells[r][c].textContent=value;
        cells[r][c].dataset.change=String(changed>=0&&(c===changed||c===changed+1));
      });
    });
    remaining.textContent=String(level.budget-state.moves);matched.textContent=count+" / "+level.rows;
    result.dataset.state=state.status;
    heading.textContent=state.status==="won"?"Édition réussie !":state.status==="lost"?"Plus de coups disponibles":"Le tirage est en préparation";
    let detail=count+" mot"+(count===1?" exact":"s exacts")+" sur "+level.rows+". "+(level.budget-state.moves)+" coup"+(level.budget-state.moves===1?" restant.":"s restants.");
    if(state.status==="won")detail="Les "+level.rows+" mots sont exacts en "+state.moves+" coup"+(state.moves===1?".":"s.")+" Bravo !";
    if(state.status==="lost")detail="Il reste des mots à composer. Annule le dernier coup ou recommence cette édition.";
    notice.textContent=(message?message+" ":"")+detail;
    for(const button of buttons)guard(button,state.status!=="playing");
    guard(undo,!state.history.length);
    guard(next,state.status!=="won"||state.level>=R.levels.length-1);
    next.textContent=state.level===R.levels.length-1?"Dernière édition":"Édition suivante";
  }
  function act(lever,dir){
    const after=R.move(state,lever,dir);
    if(after===state)return;
    state=after;render("",lever);
  }
  function back(){
    const after=R.undo(state);if(after===state)return;
    state=after;render("Dernier coup annulé.");
  }
  function start(index,focus=false){
    state=R.create(index);build();render("Nouvelle édition.");
    if(focus)buttons[0]?.focus();
  }
  levelSelect.addEventListener("change",()=>start(Number(levelSelect.value)));
  undo.addEventListener("click",back);
  reset.addEventListener("click",()=>{state=R.create(state.level);render("Édition recommencée.");});
  next.addEventListener("click",()=>{if(state.status==="won"&&state.level<R.levels.length-1)start(state.level+1,true);});
  document.addEventListener("keydown",event=>{
    if((event.ctrlKey||event.metaKey)&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==="z"&&!event.target?.closest?.("select,input,textarea,[contenteditable=true]")){
      event.preventDefault();back();
    }
  });
  build();render();
})();
