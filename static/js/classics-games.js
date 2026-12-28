(() => {
  "use strict";
  const root=document.querySelector("[data-classics]"); if(!root)return;
  const $=s=>root.querySelector(s), game=root.dataset.game, chess=game==="echecs", size=chess?8:10, endpoint=root.dataset.endpoint;
  const menu=$(".classics-menu"), lobby=$(".classics-lobby"), play=$(".classics-play"), grid=$(".classics-board"), resume=$(".classics-resume");
  let state=null,saved=root.dataset.resume,busy=false,polling=false,prefix=[],promotion=[],claimMode=false,errors=0;
  let cells=[],orientation=0,renderedCode="";
  let actionIssue=null,noticeEpoch=0;
  const pieceNames={p:"pion",n:"cavalier",b:"fou",r:"tour",q:"dame",k:"roi"};
  const shapes={
    p:"M17 16a7 7 0 1 1 14 0c0 3-2 5-4 6 1 5 4 9 8 12H13c4-3 7-7 8-12-2-1-4-3-4-6ZM13 34h22l3 6H10Z",
    n:"M11 39h27l-2-7c1-5 1-13-3-17l-7-8-2 7-5-3-6 7-4 8 9 2 6-7 2 4-10 9Z M24 15l3 1-2 3Z",
    b:"M24 7c-5 4-9 10-9 16 0 5 4 8 9 8s9-3 9-8c0-6-4-12-9-16Z M24 13l-6 11 3 2 6-11Z M16 31h16l4 4H12Z M12 35h24l2 5H10Z",
    r:"M11 10h7v7h4v-7h4v7h4v-7h7v12l-5 5v8H16v-8l-5-5Z M13 35h22l3 5H10Z",
    q:"M8 16l7 8 4-12 5 11 5-11 4 12 7-8-5 17H13Z M14 33h20l4 7H10Z M6 13a3 3 0 1 1 6 0 3 3 0 0 1-6 0Z M15 9a3 3 0 1 1 6 0 3 3 0 0 1-6 0Z M27 9a3 3 0 1 1 6 0 3 3 0 0 1-6 0Z M36 13a3 3 0 1 1 6 0 3 3 0 0 1-6 0Z",
    k:"M22 5h4v6h6v4h-6v5h-4v-5h-6v-4h6Z M24 19c-4-5-10-6-13-1-4 5 2 13 5 16h16c3-3 9-11 5-16-3-5-9-4-13 1Z M15 34h18l5 6H10Z"
  };
  const msg=t=>{const el=$(".classics-error"),text=t||"";if(el.textContent!==text)el.textContent=text;if(el.hidden!==!t)el.hidden=!t};
  function resetNotice(){actionIssue=null;noticeEpoch++;errors=0;msg("")}
  function syncNotice(next,code){
    const issue=actionIssue?.code===code?actionIssue:null;
    if(issue?.uncertain){
      // A newer authoritative revision resolves the uncertainty, not the
      // HTTP success alone. Never claim that an unconfirmed move was accepted.
      if(next.revision>issue.revision){actionIssue=null;msg("")}
      else {issue.message="Coup non confirmé. Vérifie la table avant de réessayer.";msg(issue.message)}
    }else if(errors){msg(issue?.message||"")}
    errors=0;
  }
  const screen=s=>{menu.hidden=s!==menu;lobby.hidden=s!==lobby;play.hidden=s!==play};
  const name=()=>$("#classics-name")?.value.trim()||"";
  function piece(p) {
      if(!p)return null;
      if(!chess){const disc=document.createElement("span");disc.dataset.motionKey=String(p);disc.className="classics-disc"+(p<0?" black":"")+(Math.abs(p)===2?" king":"");return disc}
      const ns="http://www.w3.org/2000/svg", svg=document.createElementNS(ns,"svg"), path=document.createElementNS(ns,"path");
      svg.dataset.motionKey=p;svg.setAttribute("viewBox","0 0 48 48");svg.setAttribute("class","classics-piece "+(p===p.toUpperCase()?"white":"black"));svg.setAttribute("aria-hidden","true");
      path.setAttribute("d",shapes[p.toLowerCase()]);path.setAttribute("fill","currentColor");path.setAttribute("fill-rule","evenodd");path.setAttribute("stroke","var(--edge)");path.setAttribute("stroke-width","1.5");path.setAttribute("stroke-linejoin","round");svg.append(path);return svg
  }
  // An HTTP success is not an authoritative table until its body can be read
  // and contains the shape used by render. Keep the existing room on failure.
  function validSnapshot(next,code){
    return !!next&&typeof next.code==="string"&&/^(?:[0-9]{5}|[0-9a-f]{32})$/.test(next.code)&&
      (!code||next.code===code)&&(next.game===undefined||next.game===game)&&
      Number.isSafeInteger(next.revision)&&next.revision>=0&&
      ["solo","local","online"].includes(next.mode)&&typeof next.ready==="boolean"&&
      [1,2].includes(next.seat)&&[1,2].includes(next.turn)&&[null,0,1,2].includes(next.winner)&&
      Array.isArray(next.players)&&next.players.length===(next.ready?2:1)&&next.players.every(p=>typeof p==="string")&&
      Array.isArray(next.wins)&&next.wins.length===2&&
      Array.isArray(next.board)&&next.board.length===size*size&&next.board.every(p=>chess?typeof p==="string"&&(p===""||/^[prnbqkPRNBQK]$/.test(p)):[-2,-1,0,1,2].includes(p))&&
      Array.isArray(next.legal)&&next.legal.every(Array.isArray)&&Array.isArray(next.claim_moves)&&next.claim_moves.every(Array.isArray)&&
      (next.last===null||Array.isArray(next.last))&&(next.motion_frames===undefined||Array.isArray(next.motion_frames));
  }
  function currentSnapshot(next,code,epoch){
    return state?.code===code&&!busy&&epoch===noticeEpoch&&validSnapshot(next,code)&&next.revision>=state.revision;
  }
  async function api(data,code,pollEpoch){
    const res=await fetch(endpoint+(data?"":"?code="+encodeURIComponent(code)),{method:data?"POST":"GET",headers:data?{"Content-Type":"application/json","X-Classics-Token":root.dataset.token}:{},body:data?JSON.stringify(data):undefined,cache:"no-store"});
    let out;try{out=await res.json()}catch(e){if(res.ok)throw e;out={}}
    const expected=data?.action==="create"?null:data?.code||code;
    if(!res.ok){
      if(validSnapshot(out?.state,expected)&&(pollEpoch===undefined||currentSnapshot(out.state,code,pollEpoch))) render(out.state);
      const e=new Error(out?.error||(res.status===404?"Salon indisponible.":res.status===429?"Trop de tentatives. Réessaie bientôt.":"Coup indisponible ou connexion interrompue."));
      e.status=res.status;throw e;
    }
    if(pollEpoch===undefined&&!validSnapshot(out,expected))throw new Error("Réponse de la table incomplète.");
    return out
  }
  function same(a,b){return a.length===b.length&&a.every((v,i)=>v===b[i])}
  function validPrefix(path){return (claimMode?state.claim_moves:state.legal).filter(move=>path.every((value,index)=>move[index]===value))}
  function coordinate(i){return chess?String.fromCharCode(97+i%size)+(size-Math.floor(i/size)):"Ligne "+(Math.floor(i/size)+1)+", colonne "+(i%size+1)}
  function ensureGrid(flip){
    if(cells.length&&orientation===flip)return;
    orientation=flip;cells=[];grid.replaceChildren();
    grid.style.setProperty("grid-template-columns","repeat("+size+", minmax(0,1fr))");
    for(let i=0;i<size*size;i++){
      const index=flip?size*size-1-i:i, btn=document.createElement("button");
      btn.type="button";btn.dataset.index=index;btn.className="classics-square"+((Math.floor(index/size)+index%size)%2?" dark":"");
      btn.addEventListener("click",()=>choose(index));grid.append(btn);cells[index]=btn;
    }
    const label=(ranks,container)=>{container.replaceChildren();if(ranks)container.style.setProperty("grid-template-rows","repeat("+size+",1fr)");else container.style.setProperty("grid-template-columns","repeat("+size+",1fr)");
      for(let i=0;i<size;i++){const span=document.createElement("span");span.textContent=ranks?(flip?i+1:size-i):String.fromCharCode(97+(flip?size-1-i:i));container.append(span)}};
    label(true,$(".classics-ranks"));label(false,$(".classics-files.top"));label(false,$(".classics-files.bottom"))
  }
  function redraw(){
    if(!state||!state.ready)return;
    const available=validPrefix(prefix), targets=new Set(prefix.length?available.map(m=>m[prefix.length]).filter(v=>Number.isInteger(v)):[]);
    const origins=new Set((claimMode?state.claim_moves:state.legal).map(m=>m[0]));
    const preview=state.board.slice();
    const captured=new Set();
    if(!chess&&prefix.length>1){
      for(let j=1;j<prefix.length;j++){
        const from=prefix[j-1],dest=prefix[j],dr=Math.sign(Math.floor(dest/size)-Math.floor(from/size)),dc=Math.sign(dest%size-from%size);
        let r=Math.floor(from/size)+dr,c=from%size+dc;
        while(r*size+c!==dest){if(preview[r*size+c])captured.add(r*size+c);r+=dr;c+=dc}
        preview[dest]=preview[from];preview[from]=0;
      }
    }
    cells.forEach((b,i)=>{
      const p=preview[i];b.replaceChildren();const obj=piece(p);
      if(obj){
        const trail=!chess&&prefix.length>1?prefix:(Array.isArray(state.last)?state.last.filter(Number.isInteger):[]);
        if(trail.length>1&&trail.at(-1)===i){
          obj.dataset.motionPath=JSON.stringify(trail);
          if(chess&&state.last?.length===3)obj.dataset.motionPromote=p===p.toUpperCase()?'P':'p';
          if(!chess&&Math.abs(p)===2)obj.dataset.motionPromote=String(Math.sign(p));
        }
        b.append(obj);
      }
      const selected=prefix.includes(i);
      b.classList.toggle("captured-preview",captured.has(i));b.classList.toggle("selected",selected);b.classList.toggle("target",targets.has(i));b.classList.toggle("occupied",!!p);
      b.classList.toggle("last",Array.isArray(state.last)&&state.last.includes(i));
      b.disabled=!(origins.has(i)||targets.has(i)||selected);
      let label=coordinate(i)+": "+(p?(chess?pieceNames[p.toLowerCase()]+(p===p.toUpperCase()?" blanc":" noir"):(Math.abs(p)===2?"dame":"pion")+(p>0?" blanc":" noir")):"vide");
      if(targets.has(i))label+=", destination possible";b.setAttribute("aria-label",label)
    });
    $(".classics-cancel").hidden=!prefix.length&&!claimMode;
    $(".classics-promotion").hidden=!promotion.length;
  }
  function render(next,launchFresh=false,trackLaunch=true){
    const fresh=!state||next.code!==state.code||next.revision!==state.revision;
    // Keep a captured piece visible at its old square until the incoming
    // movement is underway. No ghost is made from missed/poll-replayed moves.
    if(fresh&&state?.code===next.code&&next.revision===state.revision+1&&next.last?.length>1&&window.PlayBedMotion?.enabled()){
      const old=state.board,src=next.last[0],mover=old[src];
      const side=v=>chess?(v===v.toUpperCase()?1:2):Math.sign(v);
      if(mover)for(let i=0;i<old.length;i++){
        if(old[i]&&side(old[i])!==side(mover)&&old[i]!==next.board[i]){
          const target=cells[i]?.querySelector('.classics-piece,.classics-disc');
          if(target)window.PlayBedMotion.vanish(target,{delay:160,duration:190});
        }
      }
    }
    state=next;saved=next.code;
    if(trackLaunch)window.PlayBedLaunch?.phase(!next.ready?"waiting":next.winner!==null?"finished":"playing",false,launchFresh);
    if(fresh){prefix=[];promotion=[];claimMode=false}
    if(!next.ready){screen(lobby);$(".classics-room-code").textContent=next.code;const label=next.players.join(" · "),members=$(".classics-lobby-members");if(members.textContent!==label)members.textContent=label;return}
    screen(play);ensureGrid(next.mode==="online"&&next.seat===2?1:0);
    for(let i=0;i<2;i++){
      const box=$('[data-player="'+(i+1)+'"]');box.querySelector("strong").textContent=next.players[i];box.querySelector("small").textContent=next.wins[i]+" victoire(s)";
      box.classList.toggle("active",next.winner===null&&next.turn===i+1);
    }
    const st=$(".classics-status");
    st.textContent=next.winner===null?"Tour de "+next.players[next.turn-1]+(next.check?" · Échec":""):next.winner===0?"Match nul · "+next.reason:next.players[next.winner-1]+" gagne · "+next.reason;
    window.PlayBedMotion?.duelResult(st,next.winner,next.seat,next.mode,[null,...next.players],0);
    $(".classics-rematch").hidden=!(next.winner!==null&&next.seat===1);
    $(".classics-resign").hidden=next.winner!==null;
    $(".classics-offer").hidden=next.winner!==null||next.mode==="solo"||next.offer!==null;
    $(".classics-accept").hidden=$(".classics-decline").hidden=next.winner!==null||next.mode!=="online"||next.offer!==3-next.seat;
    if(next.winner===null&&next.offer!==null)st.textContent+=" · Nulle proposée par "+next.players[next.offer-1];
    $(".classics-claim").hidden=!(next.claim||next.claim_moves.length);
    redraw()
  }
  async function act(data){
    if(busy)return;busy=true;resetNotice();
    let received=false;
    try{
      const next=await api(data);received=true;
      const freshLaunch=data.action==="create"||(data.action==="join"&&saved!==next.code);
      if(freshLaunch)window.PlayBedLaunch?.reset();
      if(state&&next.code===state.code&&window.PlayBedMotion?.enabled()){
        for(const frame of next.motion_frames||[]){
          render({...next,...frame,legal:[],claim_moves:[],claim:false,winner:null,reason:null,check:false,offer:null},false,false);
          await window.PlayBedMotion.settle();
        }
      }
      render(next,freshLaunch);errors=0
    }
    catch(e){
      prefix=[];promotion=[];if(state?.ready)redraw();
      const uncertain=!received&&e.status===undefined&&data.action==="move"&&state?.mode==="online"&&data.code===state.code;
      actionIssue={code:state?.code,revision:data.revision,uncertain,
        message:uncertain?"Réponse du coup non reçue. Actualisation de la table…":e.message};
      msg(actionIssue.message);
    }
    finally{busy=false}
  }
  function submit(move){
    const data={action:claimMode?"claim":"move",code:state.code,revision:state.revision,move};
    // Keep an already previewed jump visible until the authoritative result.
    act(data)
  }
  function choose(i){
    if(busy||!state||state.winner!==null)return;
    if(prefix.length&&validPrefix([...prefix,i]).length){
      prefix.push(i);
      const candidates=validPrefix(prefix);
      if(chess&&prefix.length===2&&candidates.some(m=>m.length===3)){
        promotion=candidates;redraw();return
      }
      const complete=candidates.find(m=>same(m,prefix));
      if(complete){submit(complete);return}
      $(".classics-status").textContent="Poursuis la prise";redraw();return;
    }
    if(validPrefix([i]).length){prefix=[i];promotion=[];redraw()}
  }
  root.querySelectorAll("[data-promote]").forEach(b=>b.addEventListener("click",()=>{const mv=promotion.find(m=>m[2]===b.dataset.promote);if(mv)submit(mv)}));
  $(".classics-cancel").addEventListener("click",()=>{prefix=[];promotion=[];claimMode=false;render(state)});
  $(".classics-claim").addEventListener("click",()=>{
    if(state.claim){act({action:"claim",code:state.code,revision:state.revision});return}
    claimMode=true;prefix=[];promotion=[];$(".classics-status").textContent="Choisis le coup permettant de réclamer la nulle";redraw()
  });
  root.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>act({action:"create",mode:b.dataset.mode,level:$("#classics-level").value,name:name()})));
  $(".classics-join").addEventListener("submit",e=>{e.preventDefault();act({action:"join",code:$("#classics-code").value.trim(),name:name()})});
  $(".classics-rematch").addEventListener("click",()=>act({action:"rematch",code:state.code,revision:state.revision}));
  $(".classics-resign").addEventListener("click",()=>{if(confirm("Abandonner cette partie ?"))act({action:"resign",code:state.code,revision:state.revision})});
  $(".classics-offer").addEventListener("click",()=>{if(state.mode==="local"&&!confirm("Les deux joueurs acceptent la partie nulle ?"))return;act({action:"offer_draw",code:state.code,revision:state.revision})});
  $(".classics-accept").addEventListener("click",()=>act({action:"accept_draw",code:state.code,revision:state.revision}));
  $(".classics-decline").addEventListener("click",()=>act({action:"decline_draw",code:state.code,revision:state.revision}));
  root.querySelectorAll(".classics-back").forEach(b=>b.addEventListener("click",()=>{if(busy)return;resume.hidden=!state||state.winner!==null;state=null;prefix=[];window.PlayBedLaunch?.reset();screen(menu);resetNotice()}));
  $(".classics-copy").addEventListener("click",async()=>{
    const url=new URL(location.pathname,location.origin);url.searchParams.set("join",state.code);
    try{await navigator.clipboard.writeText(url.href);$(".classics-copy").textContent="Lien copié"}catch{msg("Code : "+state.code)}
  });
  async function restore(){if(!saved||busy)return;busy=true;resetNotice();try{render(await api(null,saved));msg("")}catch(e){msg(e.message);if(e.status===404)resume.hidden=true}finally{busy=false}}
  resume.addEventListener("click",restore);
  const query=new URLSearchParams(location.search),incoming=query.get("join");
  if(incoming&&/^[0-9]{5}$/.test(incoming))$("#classics-code").value=incoming;
  if(saved&&!incoming){
      if(query.get("resume")==="1")restore();
      else api(null,saved).then(n=>{if(!state)resume.hidden=n.winner!==null}).catch(()=>{})
  }
  async function sync(){
    if(state&&state.mode==="online"&&!polling&&!busy&&!document.hidden){
      polling=true;const code=state.code,epoch=noticeEpoch;
      try{
        const next=await api(null,code,epoch);
        if(currentSnapshot(next,code,epoch)){
          if(next.revision>state.revision)render(next);
          syncNotice(next,code);
        }
      }
      catch(e){if(state?.code===code&&!busy&&epoch===noticeEpoch&&++errors>=2)msg(e.message)}
      finally{polling=false}
    }setTimeout(sync,1300)
  }
  setTimeout(sync,1300)
})();
