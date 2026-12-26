(()=>{
  "use strict";
  const A=window.DepechesCodees,el=id=>document.getElementById(id);
  const scenario=el("scenario"),symbolGrid=el("symbols"),letterGrid=el("letters");
  let state=A.start(),selected=null,symbolFocus=null,letterFocus=null,notice="";
  let symbolButtons=new Map(),letterButtons=new Map(),messageRows=[];
  const setDisabled=(node,value)=>node.setAttribute("aria-disabled",String(value));
  const level=()=>A.levels[state.index];
  A.levels.forEach((s,i)=>scenario.add(new Option((i+1)+". "+s.name,i)));
  function say(text){notice=text;el("info").textContent=text;}
  function nextEditable(after){
    const symbols=level().symbols,start=symbols.indexOf(after);
    const order=[...symbols.slice(start+1),...symbols.slice(0,start+1)];
    return order.find(s=>!A.locked(state,s)&&!state.mapping[s])||null;
  }
  function ensureSelection(){
    if(!level().symbols.includes(selected)||A.locked(state,selected))
      selected=nextEditable(selected)||level().symbols.find(s=>!A.locked(state,s))||null;
    if(!level().symbols.includes(symbolFocus))symbolFocus=selected||level().symbols[0];
    if(!level().letters.includes(letterFocus))letterFocus=level().letters[0];
  }
  function rove(kind,value,focus=false){
    const buttons=kind==="symbols"?symbolButtons:letterButtons;
    if(!buttons.has(value))return;
    if(kind==="symbols")symbolFocus=value;else letterFocus=value;
    buttons.forEach((entry,k)=>entry.button.tabIndex=k===value?0:-1);
    if(focus)buttons.get(value).button.focus();
  }
  function buildPalettes(){
    symbolGrid.replaceChildren();letterGrid.replaceChildren();
    symbolButtons=new Map();letterButtons=new Map();
    for(const symbol of level().symbols){
      const button=document.createElement("button"),code=document.createElement("strong"),value=document.createElement("span");
      button.type="button";button.className="symbol";button.dataset.symbol=symbol;
      code.textContent=symbol;code.setAttribute("aria-hidden","true");value.setAttribute("aria-hidden","true");
      button.append(code,value);button.tabIndex=-1;
      button.addEventListener("focus",()=>rove("symbols",symbol));
      button.addEventListener("click",()=>chooseSymbol(symbol));
      symbolButtons.set(symbol,{button,value});symbolGrid.append(button);
    }
    for(const letter of level().letters){
      const button=document.createElement("button");button.type="button";button.className="letter";
      button.dataset.letter=letter;button.textContent=letter;button.tabIndex=-1;
      button.addEventListener("focus",()=>rove("letters",letter));
      button.addEventListener("click",()=>chooseLetter(letter));
      letterButtons.set(letter,{button});letterGrid.append(button);
    }
  }
  function buildMessages(){
    const host=el("messages");host.replaceChildren();messageRows=[];
    for(const line of level().messages){
      const row=document.createElement("div");row.className="dispatch-row";row.setAttribute("role","group");
      const glyphs=[];
      for(const [kind,title] of [["code","Code"],["reading","Lecture"]]){
        const block=document.createElement("div"),tag=document.createElement("span"),text=document.createElement("div");
        block.className="dispatch-line";block.dataset.kind=kind;
        tag.className="line-tag";tag.textContent=title;tag.setAttribute("aria-hidden","true");
        text.className="line-text";text.setAttribute("aria-hidden","true");
        for(const word of line.split(" ")){
          const part=document.createElement("span");part.className="word";
          for(const symbol of word){
            const glyph=document.createElement("span");glyph.className="glyph";
            glyph.dataset.symbol=symbol;part.append(glyph);glyphs.push({kind,symbol,glyph});
          }
          text.append(part);
        }
        block.append(tag,text);row.append(block);
      }
      host.append(row);messageRows.push({row,line,glyphs});
    }
  }
  function buildBank(){
    const host=el("bank");host.replaceChildren();
    const groups=new Map();
    for(const word of level().bank){
      if(!groups.has(word.length))groups.set(word.length,[]);
      groups.get(word.length).push(word);
    }
    for(const [length,words] of groups){
      const group=document.createElement("div"),label=document.createElement("strong"),items=document.createElement("div");
      group.className="bank-group";label.textContent=length+" l.";label.setAttribute("aria-label",length+" lettres");
      items.className="bank-words";
      for(const word of words){const item=document.createElement("span");item.textContent=word;items.append(item);}
      group.append(label,items);host.append(group);
    }
  }
  function render(){
    ensureSelection();
    const done=state.status!=="playing",p=A.progress(state),readings=A.decoded(state);
    el("filled").textContent=p.filled+" / "+p.total;
    el("attempts").textContent=p.attempts+" / "+level().attempts;
    el("selection").textContent=selected?selected+" = "+(state.mapping[selected]||"?"):"Tous les signes lus";
    messageRows.forEach(({row,line,glyphs},i)=>{
      row.setAttribute("aria-label","Message "+(i+1)+". Code : "+line+". Lecture : "+readings[i].replace(/·/g,"?")+".");
      for(const {kind,symbol,glyph} of glyphs){
        glyph.textContent=kind==="code"?symbol:state.mapping[symbol]||"·";
        glyph.dataset.selected=symbol===selected?"yes":"no";
        glyph.dataset.known=state.mapping[symbol]?"yes":"no";
      }
    });
    symbolButtons.forEach(({button,value},sym)=>{
      const locked=A.locked(state,sym),mapped=state.mapping[sym];
      button.dataset.locked=locked?"yes":"no";button.dataset.filled=mapped?"yes":"no";
      value.textContent=mapped||"?";
      button.setAttribute("aria-pressed",String(sym===selected));
      button.setAttribute("aria-label","Signe "+sym+(mapped?", lettre "+mapped:", à trouver")+
        (locked?", donnée":", modifiable"));
      setDisabled(button,done||locked);
    });
    letterButtons.forEach(({button},letter)=>{
      const owner=A.owner(state,letter),taken=Boolean(owner&&owner!==selected);
      button.dataset.taken=taken?"yes":"no";
      button.dataset.current=owner===selected&&owner?"yes":"no";
      button.setAttribute("aria-label","Lettre "+letter+(taken?", prise par "+owner:owner?", choix actuel":", disponible"));
      setDisabled(button,done||!selected||A.locked(state,selected)||taken);
    });
    rove("symbols",symbolFocus);rove("letters",letterFocus);
    setDisabled(el("clear"),done||!selected||!A.editable(state,selected)||!state.mapping[selected]);
    setDisabled(el("hint"),done||!p.hints||p.filled===p.total);
    el("hint").textContent="Indice ("+p.hints+")";
    setDisabled(el("validate"),done||p.filled!==p.total);
    setDisabled(el("undo"),done||!state.history.length);
    el("next").hidden=state.status!=="won"||state.index===A.levels.length-1;
    el("result").dataset.state=state.status;
    el("heading").textContent=state.status==="won"?"Dépêches déchiffrées":state.status==="lost"?"Lot à recommencer":"Déchiffre les messages";
    el("info").textContent=notice;
  }
  function launch(index=state.index){
    state=A.start(index);selected=nextEditable(null);symbolFocus=selected;letterFocus=level().letters[0];
    notice="Choisis un signe, puis sa lettre. Les mots disponibles sont dans la banque.";
    buildPalettes();buildMessages();buildBank();render();
  }
  function chooseSymbol(symbol){
    if(state.status!=="playing")return;
    if(A.locked(state,symbol)){say("Cette correspondance est donnée. Choisis un autre signe.");return;}
    selected=symbol;symbolFocus=symbol;
    letterFocus=state.mapping[symbol]||level().letters.find(ch=>!A.owner(state,ch))||level().letters[0];
    notice="Choisis la lettre du signe "+symbol+".";
    render();rove("letters",letterFocus,true);
  }
  function afterChoice(current,moveFocus){
    const next=nextEditable(current);
    if(next){selected=next;symbolFocus=next;}
    else if(!A.locked(state,current)){selected=current;symbolFocus=current;}
    else ensureSelection();
    render();
    if(moveFocus){
      if(A.progress(state).filled===A.progress(state).total)el("validate").focus();
      else if(selected)rove("symbols",selected,true);
    }
  }
  function chooseLetter(letter){
    if(state.status!=="playing"||!selected)return;
    const symbol=selected,action=A.assign(state,symbol,letter);
    if(action.reason==="collision"){say("La lettre "+letter+" est déjà prise par le signe "+action.other+".");return;}
    if(action.reason==="refused")return;
    if(action.reason==="unchanged"){say("Ce signe représente déjà "+letter+".");return;}
    state=action.state;
    notice=symbol+" représente "+letter+" dans tous les messages.";
    afterChoice(symbol,true);
  }
  el("clear").addEventListener("click",()=>{
    if(!selected)return;
    const action=A.clear(state,selected);
    if(action.reason==="refused")return;
    state=action.state;notice="Choix effacé pour "+selected+".";render();
  });
  el("hint").addEventListener("click",()=>{
    const action=A.hint(state,selected);
    if(action.reason==="refused")return;
    state=action.state;
    notice="Indice : "+action.symbol+" représente "+action.letter+"."+ (action.other?" Le signe "+action.other+" a été libéré.":"");
    afterChoice(action.symbol,false);
  });
  function goBack(keepGrid=false){
    const action=A.undo(state);
    if(action.reason==="refused")return;
    const restored=level().symbols.find(sym=>state.mapping[sym]!==action.state.mapping[sym]&&A.editable(action.state,sym));
    state=action.state;notice="Dernier choix annulé. Les essais et indices dépensés restent comptés.";
    if(restored){selected=restored;symbolFocus=restored;}
    ensureSelection();render();
    if(keepGrid&&selected)rove("symbols",selected,true);
  }
  el("undo").addEventListener("click",()=>goBack());
  el("validate").addEventListener("click",()=>{
    if(state.status!=="playing")return;
    const action=A.validate(state);
    if(action.reason==="refused"){say("Complète tous les signes avant de valider.");return;}
    if(action.reason==="already-tried"){say("Cette composition a déjà été essayée. Change un choix.");return;}
    state=action.state;
    notice=action.reason==="won"?"Tu as retrouvé chaque message, avec le même alphabet.":
      action.reason==="lost"?"Les trois essais sont épuisés. Recommence le lot pour réessayer.":
      "Composition incorrecte. Compare les mots de la banque et change un choix.";
    render();
  });
  el("reset").addEventListener("click",()=>launch());
  el("next").addEventListener("click",()=>{
    if(state.status!=="won"||state.index===A.levels.length-1)return;
    scenario.value=String(state.index+1);launch(state.index+1);scenario.focus();
  });
  scenario.addEventListener("change",()=>launch(Number(scenario.value)));
  function paletteKey(event,kind){
    const values=kind==="symbols"?level().symbols:level().letters;
    const current=values.indexOf(kind==="symbols"?symbolFocus:letterFocus);
    const shifts={ArrowLeft:-1,ArrowRight:1,ArrowUp:-6,ArrowDown:6};
    if(Object.hasOwn(shifts,event.key)){
      event.preventDefault();
      const next=current+shifts[event.key];
      if(next>=0&&next<values.length)rove(kind,values[next],true);
      return;
    }
    if(!event.ctrlKey&&!event.metaKey&&!event.altKey&&/^[a-zA-Z]$/.test(event.key)){
      event.preventDefault();chooseLetter(event.key.toUpperCase());
    }
  }
  symbolGrid.addEventListener("keydown",event=>paletteKey(event,"symbols"));
  letterGrid.addEventListener("keydown",event=>paletteKey(event,"letters"));
  document.addEventListener("keydown",event=>{
    if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"){
      event.preventDefault();goBack(symbolGrid.contains(document.activeElement)||letterGrid.contains(document.activeElement));
    }
  });
  launch();
})();
