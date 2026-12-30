(() => {
  const root = document.querySelector("[data-ludo-room]");
  if (!root || !root.dataset.ludoRoom) return;
  const by = id => document.getElementById("ludo-" + id);
  const api = "/ludo/" + encodeURIComponent(root.dataset.ludoRoom) + "/state";
  const colorNames = ["Rouge", "Vert", "Jaune", "Bleu"];
  const colors = ["#d75a60", "#4cad81", "#e7b24a", "#5795d0"];
  const base = [[1,6],[2,6],[3,6],[4,6],[5,6],[6,5],[6,4],[6,3],[6,2],[6,1],[6,0],[7,0],[8,0]];
  const safe = new Set([0,8,13,21,26,34,39,47]);
  const rotate = (p, n) => { let [x,y] = p; while(n--) [x,y] = [14-y,x]; return [x,y]; };
  const path = Array.from({length:52}, (_,i) => rotate(base[i%13],Math.floor(i/13)));
  const svg = by("grid"), ns = "http://www.w3.org/2000/svg";
  function shape(tag, attrs, parent=svg) {
    const node = document.createElementNS(ns,tag);
    Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,String(v)));
    parent.append(node); return node;
  }
  let palette=[0,1,2,3];
  const rect=(x,y,w,h,fill,stroke="#b5ac99",sw=.045,rx=0)=>shape("rect",{x,y,width:w,height:h,fill,stroke,"stroke-width":sw,rx});
  const baseCenter = [[1.5,1.5],[3.5,1.5],[1.5,3.5],[3.5,3.5]];
  const corners = [[0,0],[9,0],[9,9],[0,9]];
  function drawBoard(){
  svg.replaceChildren();
  shape("rect",{width:15,height:15,fill:"#f1ebda"});
  for(let i=0;i<4;i++){
    const [x,y]=corners[i]; rect(x+.12,y+.12,5.76,5.76,colors[palette[i]],"#1b243044",.08,.44);
    rect(x+.65,y+.65,4.7,4.7,"#fffbef","#fff7",.06,.34);
    baseCenter.forEach(p=>{const [cx,cy]=rotate(p,i);shape("circle",{cx:cx+.5,cy:cy+.5,r:.54,fill:colors[palette[i]],"fill-opacity":.28,stroke:colors[palette[i]],"stroke-width":.07});});
  }
  path.forEach(([x,y],i)=>{
    const cell=rect(x,y,1,1,i%13===0?colors[palette[Math.floor(i/13)]]:"#fffaf0");
    if(i%13===0)cell.setAttribute("data-protected-start",i);
    if(safe.has(i) && i%13!==0){
      const points=Array.from({length:10},(_,k)=>{
        const a=-Math.PI/2+k*Math.PI/5,r=k%2?.17:.38;
        return [x+.5+Math.cos(a)*r,y+.5+Math.sin(a)*r].join(",");
      }).join(" ");
      shape("polygon",{points,fill:"#fffaf0",stroke:"#706c65","stroke-width":.055,"data-protected-star":i});
    }
  });
  for (let i=0;i<4;i++) {
    for(let j=1;j<=5;j++){
      const [x,y]=rotate([j,7],i);rect(x,y,1,1,colors[palette[i]],"#fff8",.07);
    }
    const [x,y]=rotate([0,7],i);
    shape("path",{d:"M .25 .5 H .75 M .55 .28 L .77 .5 .55 .72",fill:"none",stroke:colors[palette[i]],"stroke-width":.07,"stroke-linecap":"round","stroke-linejoin":"round",transform:`translate(${x} ${y}) rotate(${i*90} .5 .5)`,"data-home-arrow":i});
  }
  const triangles=["6,9 6,6 7.5,7.5","6,6 9,6 7.5,7.5","9,6 9,9 7.5,7.5","9,9 6,9 7.5,7.5"];
  triangles.forEach((points,i)=>shape("polygon",{points,fill:colors[palette[i]],stroke:"#f5ead1","stroke-width":.045}));
  shape("circle",{cx:7.5,cy:7.5,r:.52,fill:"#242a33",stroke:"#fff8","stroke-width":.07});
  }
  drawBoard();
  for(let i=0;i<9;i++)by("dice").append(document.createElement("span"));
  const faces=[[],[4],[0,8],[0,4,8],[0,2,6,8],[0,2,4,6,8],[0,2,3,5,6,8]];
  let state=null, busy=false, loading=false, botTimer=null, dead=false, countdownTimer=null, pollTimer=null, authRequired=false;
  const nodes=new Map();
  const slotOf = (seat,n) => state?.slots?.length===n ? state.slots[seat] : ((n===2 && seat===1 ? 2 : seat)+3)%4;
  const colorOf = (seat,n) => palette[slotOf(seat,n)];
  const pointFor = (p,index,c,track=state.track_steps||52) => {
    if(p<0)return rotate(baseCenter[index],c);
    if(p<track)return path[(c*13+p)%52];
    return rotate([1+p-track,7],c);
  };
  const position=(node,point,dx=0,dy=0)=>{
    node.style.setProperty("--x",(point[0]+.5+dx)*100/15+"%");
    node.style.setProperty("--y",(point[1]+.5+dy)*100/15+"%");
  };
  const reduced=()=>window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const tickText = (node,value) => {if(node.textContent!==value)node.textContent=value;};
  function showFace(value, announce=true){
    by("dice").dataset.face=String(value);
    if(announce)by("dice").setAttribute("aria-label",value?`Dé : ${value}`:"Dé non lancé");
    [...by("dice").children].forEach((v,i)=>v.classList.toggle("is-on",faces[value].includes(i)));
  }
  async function rollAnimation(value){
    const dice=by("dice");
    dice.setAttribute("aria-label","Dé en cours");
    dice.classList.remove("rolling");void dice.offsetWidth;dice.classList.add("rolling");
    for(let i=0;i<7;i++){
      showFace((value+i*5+2)%6+1,false);
      await delay(85);
      if(authRequired)return;
    }
    showFace(value);dice.classList.remove("rolling");
  }
  function renderCountdown(next){
    if(countdownTimer!==null){clearInterval(countdownTimer);countdownTimer=null;}
    by("countdown").hidden=!next.starting;
    if(!next.starting)return;
    const finish=performance.now()+next.start_remaining_ms;
    const tick=()=>{
      const seconds=Math.max(0,Math.ceil((finish-performance.now())/1000));
      tickText(by("count-number"),seconds?String(seconds):"GO");
      if(!seconds){
        clearInterval(countdownTimer);countdownTimer=null;
        fetchState();
      }
    };
    countdownTimer=setInterval(tick,100);tick();
  }
  function render(next){
    if(authRequired)return;
    state=next;
    const proposed=next.palette||[0,1,2,3];
    if(proposed.join(",")!==palette.join(",")){palette=proposed;drawBoard();}
    const n=state.players.length;
    const modeNames={solo:"Contre les robots",local:"En local",online:"Salon privé en ligne"};
    tickText(by("mode"),modeNames[state.mode]);
    const table=root.querySelector(".ludo-table"),previousPhase=table.dataset.phase;
    table.dataset.phase=state.starting?"starting":state.started?"playing":"lobby";
    table.dataset.finished=String(state.winner!==null);
    const newRules=(state.rules_version??3)>=4;
    if(by("rules-no-blockade"))by("rules-no-blockade").hidden=!newRules;
    if(by("rules-legacy-blockade"))by("rules-legacy-blockade").hidden=newRules;
    window.PlayBedLaunch?.phase(state.winner!==null?"finished":state.started&&!state.starting?"playing":"waiting",state.mode!=="online"&&root.dataset.ludoFresh==="true");
    if(table.dataset.phase==="playing"&&previousPhase!=="playing")requestAnimationFrame(()=>{
      if(root.classList.contains("ludo-focus-mode"))root.scrollTop=0;
      else window.scrollTo({top:0,behavior:"instant"});
    });
    // Move the existing chat node, preserving its listeners, call and unread state.
    const chatNode=by("chat"), chatTarget=by(state.started&&!state.starting&&state.winner===null?"chat-anchor":"chat-lobby");
    if(chatNode&&chatTarget&&chatNode.parentElement!==chatTarget){
      if(chatTarget===by("chat-anchor")&&!by("chat-panel").hidden)by("chat-toggle").click();
      chatTarget.append(chatNode);
    }
    renderCountdown(state);
    by("lobby").hidden=state.started;
    tickText(by("lobby-count"),state.players.length+" / "+state.capacity+" joueurs");
    if(by("code-block"))by("code-block").hidden=state.started;
    by("start").hidden=!state.host;
    by("start").disabled=n<2||busy;
    by("controls").hidden=!state.started||state.starting||state.winner!==null;
    by("fullscreen").hidden=!state.started||state.starting;
    by("victory").hidden=state.winner===null;
    by("rematch").hidden=!state.host;
    const rankNow=state.ranking||[];
    const personalPlace=rankNow.indexOf(state.you);
    // During a four-player match, a placed player may continue watching.
    // The compact status is not a dialog, and must never block the board.
    let earlyOutcome=null,earlyLabel=null;
    if(state.winner===null&&rankNow.length&&state.mode==="local"){
      earlyOutcome="win";earlyLabel="Victoire de "+state.players[rankNow[0]].name;
    }else if(state.winner===null&&personalPlace>=0){
      earlyOutcome=personalPlace===0?"win":"complete";
      earlyLabel=personalPlace===0?"Tu as gagné ! Tu peux regarder la suite.":`${personalPlace+1}e place. Tu peux regarder la suite.`;
    }
    window.PlayBedMotion?.result(by("controls"),earlyOutcome,earlyLabel);
    if(state.winner!==null){
      tickText(by("winner"),state.players[state.winner].name+" gagne !");
      if(state.mode==='local'||state.winner===state.you||personalPlace<0){
        window.PlayBedMotion?.duelResult(by("winner"),state.winner,state.you,state.mode,state.players.map(p=>p.name),-1);
      }else{
        // A placed runner-up has finished the race successfully: state the
        // actual rank instead of calling every non-first place a defeat.
        window.PlayBedMotion?.result(by("winner"),"complete",`Tu termines en ${personalPlace+1}e place.`);
      }
      by("rematch").disabled=busy;
      const rank=state.ranking||[state.winner],key=rank.join(",");
      if(by("ranking").dataset.positions!==key){
        by("ranking").dataset.positions=key;
        by("ranking").replaceChildren(...rank.map((seat,index)=>{
          const li=document.createElement("li");li.className="ludo-player";li.dataset.color=colorOf(seat,n);
          li.style.setProperty("--rank",index);
          const dot=document.createElement("i");dot.setAttribute("aria-hidden","true");
          const name=document.createElement("strong");name.textContent=state.players[seat].name;
          const place=document.createElement("small");place.textContent=index===0?"1re place":`${index+1}e place`;
          li.append(dot,name,place);return li;
        }));
      }
    }else{
      window.PlayBedMotion?.result(by("winner"));
      by("ranking").dataset.positions="";by("ranking").replaceChildren();
    }
    by("players").replaceChildren(...state.players.map((p,i)=>{
      const li=document.createElement("li");li.className="ludo-player"+(state.turn===i?" active":"");li.dataset.color=colorOf(i,n);
      const dot=document.createElement("i");dot.setAttribute("aria-hidden","true");const name=document.createElement("strong");
      name.textContent=p.name+(state.you===i?" (toi)":"");const scores=document.createElement("small");
      const finished=state.started?state.pieces[i].filter(v=>v===state.finish).length:0;
      const place=(state.ranking||[]).indexOf(i);
      scores.textContent=place>=0?`${place+1}${place===0?"re":"e"} place`:`${finished}/4 · ${state.wins[i]||0} V`;
      li.setAttribute("aria-label",colorNames[colorOf(i,n)]+", "+name.textContent+", "+scores.textContent);
      li.append(dot,name,scores);return li;
    }));
    const seatLabels=by("seat-labels");
    const labelKey=JSON.stringify([state.players.map(p=>p.name),state.slots,palette,state.turn]);
    if(seatLabels.dataset.key!==labelKey){
      seatLabels.dataset.key=labelKey;
      seatLabels.replaceChildren(...state.players.map((p,i)=>{
        const label=document.createElement("span");
        label.className="ludo-seat-label"+(state.turn===i?" is-turn":"");
        label.dataset.seat=i;label.dataset.slot=slotOf(i,n);
        const guestSuffix=" (invité)";
        label.textContent=p.name.endsWith(guestSuffix)?"Invité : "+p.name.slice(0,-guestSuffix.length):p.name;
        label.title=p.name;
        return label;
      }));
    }
    if(!state.started||state.starting)return;
    tickText(by("turn"),state.players[state.turn].name);
    const finished=(state.ranking||[]).indexOf(state.you);
    tickText(by("instruction"),finished>=0&&state.mode!=="local"?
      `Ta place : ${finished+1}${finished===0?"re":"e"} · Spectateur`:
      state.can_play?(state.die?"Choisis un pion":"Lance le dé"):state.can_bot?"Le robot réfléchit":"Tour adverse");
    tickText(by("message"),state.message);
    by("roll").disabled=busy||!state.can_play||!!state.die;
    showFace(state.last_die);
    const placements=[];
    state.pieces.forEach((row,seat)=>row.forEach((p,index)=>{
      const slot=slotOf(seat,n),c=colorOf(seat,n),point=pointFor(p,index,slot);
      placements.push({seat,index,c,point,p,id:seat+":"+index});
    }));
    const groups=new Map();
    placements.forEach(item=>{const k=item.point.join(":");if(!groups.has(k))groups.set(k,[]);groups.get(k).push(item);});
    placements.forEach(item=>{
      let b=nodes.get(item.id);
      if(!b){b=document.createElement("button");b.type="button";b.className="ludo-piece";
        b.addEventListener("click",()=>act("move",item.index));nodes.set(item.id,b);by("pieces").append(b);}
      b.dataset.color=item.c;b.dataset.slot=slotOf(item.seat,n);b.dataset.piece=item.id;b.dataset.progress=item.p;
      b.disabled=busy||!state.can_play||state.turn!==item.seat||!state.legal.includes(item.index);
      b.setAttribute("aria-label",`${colorNames[item.c]}, pion ${item.index+1}, ${item.p<0?"en base":item.p===state.finish?"arrivé":"case "+(item.p+1)}`);
      const g=groups.get(item.point.join(":")),idx=g.indexOf(item);
      const barrier=(state.rules_version??3)<4 && item.p>=0 && item.p<(state.track_steps||52) && g.filter(o=>o.seat===item.seat).length>=2;
      b.classList.toggle("ludo-barrier",barrier);
      if(barrier)b.setAttribute("aria-label",b.getAttribute("aria-label")+", barrage");
      const angle=idx*2*Math.PI/g.length,rad=g.length>1?.23:0;
      position(b,item.point,Math.cos(angle)*rad,Math.sin(angle)*rad);
    });
    if(!busy && state.can_bot && !botTimer && !dead){
      botTimer=setTimeout(()=>{botTimer=null;act("bot");},state.die?550:850);
    }
  }
  async function animateEvent(event, working, next){
    if(authRequired)return;
    if(event.kind==="roll"){
      tickText(by("instruction"),"Le dé roule");
      await rollAnimation(event.value);
      if(authRequired)return;
      tickText(by("message"),next.players[event.seat].name+" obtient "+event.value+".");
      return;
    }
    if(event.kind!=="move" || working[event.seat]?.[event.piece]!==event.origin)return;
    const node=nodes.get(event.seat+":"+event.piece);
    if(!node)return;
    const slot=slotOf(event.seat,next.players.length);
    node.classList.add("travelling");
    tickText(by("instruction"),"Déplacement");
    for(let step=event.origin<0?0:event.origin+1;step<=event.target;step++){
      position(node,pointFor(step,event.piece,slot,next.track_steps));
      node.dataset.progress=step;
      await delay(180);
      if(authRequired)return;
    }
    working[event.seat][event.piece]=event.target;
    node.classList.remove("travelling");
    const captured=event.captured||[];
    if(captured.length){
      tickText(by("instruction"),"Capture !");
      tickText(by("message"),next.players[event.seat].name+" capture "+captured.length+" pion(s).");
      for(const victim of captured){
        const piece=nodes.get(victim.seat+":"+victim.piece);
        if(!piece)continue;
        piece.classList.add("captured");
      }
      await delay(220);
      if(authRequired)return;
      await Promise.all(captured.map(async victim=>{
        const piece=nodes.get(victim.seat+":"+victim.piece);
        if(!piece)return;
        const slot=slotOf(victim.seat,next.players.length);
        const speed=Math.max(42,Math.min(135,Math.round(2300/(victim.origin+1))));
        piece.style.setProperty("--capture-speed",Math.max(30,speed-8)+"ms");
        // A captured pawn retraces its own route, not the captor's route.
        for(let step=victim.origin-1;step>=0;step--){
          position(piece,pointFor(step,victim.piece,slot,next.track_steps));
          piece.dataset.progress=step;
          await delay(speed);
          if(authRequired)return;
        }
        piece.style.setProperty("--capture-speed","230ms");
        position(piece,pointFor(-1,victim.piece,slot,next.track_steps));
        piece.dataset.progress=-1;
        working[victim.seat][victim.piece]=-1;
        await delay(250);
        if(authRequired)return;
        piece.classList.remove("captured");
        piece.style.removeProperty("--capture-speed");
      }));
    }
  }
  async function applyState(next){
    if(authRequired)return;
    const previous=state;
    if(!previous||next.revision<=previous.revision||!previous.started||!next.started||reduced()){
      busy=false;render(next);return;
    }
    busy=true;render(previous);
    try{
      const events=(next.events||[]).filter(event=>event.revision>previous.revision).sort((a,b)=>a.revision-b.revision);
      const working=previous.pieces.map(row=>row.slice());
      // A missed history window (or a new match) should snap to the authoritative state, never invent a movement.
      if(events.length && events.length<=4 && events[0].revision===previous.revision+1){
        for(const event of events)await animateEvent(event,working,next);
      }
    }finally{
      busy=false;render(next);
    }
  }
  async function requestState(options = {}){
    const controller = new AbortController();
    const timeout = setTimeout(()=>controller.abort(), 12000);
    try {
      const response = await fetch(api,{cache:"no-store",redirect:"error",...options,signal:controller.signal});
      const data = (response.ok || response.status===409)?await response.json():null;
      return {response,data};
    }finally{clearTimeout(timeout);}
  }
  function requireAuthentication(){
    if(authRequired)return;
    authRequired=true;dead=true;busy=false;
    if(pollTimer!==null){clearInterval(pollTimer);pollTimer=null;}
    if(countdownTimer!==null){clearInterval(countdownTimer);countdownTimer=null;}
    if(botTimer!==null){clearTimeout(botTimer);botTimer=null;}
    by("countdown").hidden=true;
    by("dice").classList.remove("rolling");
    for(const id of ["roll","start","rematch","copy"]){const control=by(id);if(control)control.disabled=true;}
    for(const node of nodes.values()){
      node.disabled=true;
      node.classList.remove("travelling","captured");
      node.style.removeProperty("--capture-speed");
    }
    tickText(by("status"),root.dataset.ludoGuest==="true"
      ? "Ta session invitée a expiré. Un nouveau pseudo ne récupère pas cette place."
      : "Ta session a expiré. Reconnecte-toi pour retrouver ta place.");
    // The server-rendered link targets the account page and this room only.
    // Never follow a URL returned by a failed mutation or replay the action.
    by("reauth").hidden=false;
  }
  async function fetchState(){
    if(busy||loading||dead)return;
    loading=true;
    try{
      const {response,data}=await requestState();
      if(authRequired)return;
      if(response.status===401){requireAuthentication();return;}
      if(!response.ok){if([403,404].includes(response.status))dead=true;throw Error();}
      if(!busy && (!state || data.revision>state.revision || (data.revision===state.revision && data.starting!==state.starting)))await applyState(data);
      if(!busy&&!authRequired)tickText(by("status"),"");
    }catch{if(!authRequired)tickText(by("status"),dead?"Le salon n’est plus disponible.":"Connexion interrompue. Nouvelle tentative…");}
    finally{loading=false;}
  }
  async function act(action,piece){
    if(busy||!state||dead)return;busy=true;render(state);
    try{
      const {response,data}=await requestState({method:"POST",headers:{"Content-Type":"application/json","X-Ludo-Token":root.dataset.token},
      body:JSON.stringify({action,piece,revision:state.revision})});
      if(authRequired)return;
      if(response.status===401){requireAuthentication();return;}
      if(![200,409].includes(response.status))throw Error();
      await applyState(data);if(!authRequired)tickText(by("status"),response.status===409?"La table a été actualisée.":"");
    }catch{if(!authRequired){busy=false;render(state);tickText(by("status"),"Action non confirmée. Synchronisation de la table.");fetchState();}}
  }
  by("roll").addEventListener("click",()=>act("roll"));
  by("start").addEventListener("click",()=>act("start"));
  by("rematch").addEventListener("click",()=>act("rematch"));
  by("copy")?.addEventListener("click",async()=>{
    if(authRequired)return;
    try{await navigator.clipboard.writeText(location.href);if(!authRequired)tickText(by("status"),"Lien copié.");}
    catch{if(!authRequired)tickText(by("status"),"Partage le code ou l’adresse de cette page.");}
  });
  // Accidental taps on the fixed navigation must not silently abandon a
  // live online game. Explicit confirmation preserves all normal links and
  // does not modify browser history or trap its native Back gesture.
  document.addEventListener("click",event=>{
    if(!state || state.mode!=="online" || !state.started || state.winner!==null ||
       event.defaultPrevented || event.button!==0 || event.ctrlKey || event.metaKey ||
       event.shiftKey || event.altKey)return;
    const link=event.target.closest?.("a[href]");
    if(!link || link===by("reauth") || link.hasAttribute("download") || (link.target && link.target!=="_self"))return;
    const target=new URL(link.href,location.href);
    if(target.origin!==location.origin || (target.pathname===location.pathname && target.search===location.search))return;
    if(!window.confirm("Quitter cette partie en cours ? Tu pourras revenir avec le même lien."))event.preventDefault();
  });
  function setFocusMode(enabled){
    root.classList.toggle("ludo-focus-mode",enabled);
    by("fullscreen").setAttribute("aria-pressed",String(enabled));
    tickText(by("fullscreen"),enabled?"Quitter le plein écran":"Plein écran");
    if(enabled)root.scrollTop=0;
  }
  by("fullscreen").addEventListener("click",()=>setFocusMode(!root.classList.contains("ludo-focus-mode")));
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape" && root.classList.contains("ludo-focus-mode")){
      event.preventDefault();setFocusMode(false);by("fullscreen").focus();
    }
  });
  window.addEventListener("online",fetchState);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)fetchState();});
  pollTimer=setInterval(fetchState,1800);fetchState();
})();
