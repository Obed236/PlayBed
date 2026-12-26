(() => {
  const box = document.getElementById("ludo-chat"), root = document.querySelector("[data-ludo-room]");
  if (!box || !root?.dataset.ludoRoom) return;
  const chat = id => document.getElementById("ludo-chat-" + id);
  const voice = id => document.getElementById("ludo-voice-" + id);
  const api = "/ludo/" + encodeURIComponent(root.dataset.ludoRoom) + "/chat";
  const toggle = chat("toggle"), panel = chat("panel"), log = chat("log");
  let messages = [], you = null, knownMessage = 0, unread = 0, first = true;
  let polling = false, timer = null, stopped = false, sending = false;
  const seenMessages = new Set();
  let toastTimer = null;
  const toastQueue = [];
  let voiceId = null, stream = null, micOn = false, generation = 0, joining = false, joinPromise = null, speakingPending = false, permissionPending = false;
  let iceServers = [], after = 0, voiceRoster = [], reconnectNotice = false, autoplayBlocked = false;
  let retryingVoice=false,lastVoiceRetry=0;
  const peers = new Map();
  const connectionState = pc => pc.connectionState || (pc.iceConnectionState === "completed" ? "connected" : pc.iceConnectionState);
  const status = (node, text) => {
    if (node.textContent !== text) node.textContent = text;
    if (node === voice("status")) node.classList.toggle("is-routine",
      text === "Écoute active. Micro coupé." || text === "Micro actif. Tu peux parler.");
  };
  function nextToast() {
    const toast=chat("toast"),message=toastQueue.shift();
    toast.replaceChildren();
    if(!message){toastTimer=null;return;}
    const author=document.createElement("strong"),body=document.createElement("span");
    author.textContent=message.name;
    body.textContent=message.text;
    toast.append(author,body);
    toastTimer=setTimeout(nextToast,4500);
  }
  function flashMessages(rows) {
    if(root.querySelector(".ludo-table")?.dataset.phase!=="playing"||!rows.length)return;
    toastQueue.push(...rows);
    // Keep a short backlog during bursts; all other messages remain in history.
    if(toastQueue.length>8)toastQueue.splice(0,toastQueue.length-8);
    if(!toastTimer)nextToast();
  }

  async function request(data = null, keepalive = false) {
    const controller = keepalive ? null : new AbortController();
    const timeout = controller ? setTimeout(()=>controller.abort(),12000) : null;
    const options = {cache: "no-store", credentials: "same-origin"};
    if(controller)options.signal=controller.signal;
    if (data) Object.assign(options, {
      method: "POST", headers: {"Content-Type": "application/json", "X-Ludo-Token": root.dataset.token},
      body: JSON.stringify(data), keepalive
    });
    try {
      const res = await fetch(api, options);
      if (!res.ok) {
        let result = {};
        if (res.headers.get("Content-Type")?.includes("application/json")) {
          try { result = await res.json(); } catch { /* use status code */ }
        }
        const error = Error(result.error || "http");
        error.status = res.status;
        throw error;
      }
      return await res.json();
    } finally { clearTimeout(timeout); }
  }

  function showUnread() {
    chat("badge").hidden = !unread;
    chat("badge").textContent = String(Math.min(unread, 40));
  }

  let moderationKey="";
  async function moderate(action,target,message_id=null) {
    if(action==="report"&&!window.confirm("Envoyer ce signalement à l’administrateur ?"))return;
    if(action==="block"&&!window.confirm("Bloquer les messages et le vocal de ce joueur ?"))return;
    try {
      const activeId=voiceId;
      const result=await request({action,target,message_id,voice:activeId});
      if(action==="block") {removePeer(target);toastQueue.length=0;chat("toast").replaceChildren();}
      await applyView(result,activeId);
      status(chat("status"),action==="report"?"Signalement envoyé.":action==="block"?"Joueur bloqué.":"Joueur débloqué.");
    } catch {status(chat("status"),"Action impossible. Réessaie.");}
  }
  function moderation(data) {
    const rows=data.moderation||[];
    const key=JSON.stringify(rows);if(key===moderationKey)return;moderationKey=key;
    chat("moderation").hidden=!rows.length;
    chat("moderation-list").replaceChildren(...rows.map(p=>{
      const line=document.createElement("div"),name=document.createElement("span"),block=document.createElement("button"),report=document.createElement("button");
      name.textContent=p.name;block.type=report.type="button";
      block.textContent=p.blocked?"Débloquer":"Bloquer";report.textContent="Signaler";
      block.addEventListener("click",()=>moderate(p.blocked?"unblock":"block",p.seat));report.addEventListener("click",()=>moderate("report",p.seat));
      line.append(name,block,report);return line;
    }));
  }
  function renderMessages(data, sent = false) {
    moderation(data);
    you = data.you;
    const rows = data.messages;
    const fresh = rows.filter(message=>{
      const key = message.id+":"+message.at+":"+message.sender;
      if(seenMessages.has(key))return false;
      seenMessages.add(key);
      return true;
    });
    while(seenMessages.size>80)seenMessages.delete(seenMessages.values().next().value);
    // Initial history is never announced. If the first response is our own
    // send, announce that message only; subsequent polls deduplicate it.
    const notifications=first?(sent?fresh.filter(message=>message.sender===you).slice(-1):[]):fresh;
    flashMessages(notifications);
    const latest = rows.at(-1)?.id || 0;
    if (latest < knownMessage) { knownMessage = 0; unread = 0; }
    if (!first && panel.hidden) unread += rows.filter(m => m.id > knownMessage && m.sender !== you).length;
    first = false;
    knownMessage = Math.max(knownMessage, latest);
    showUnread();
    const previous = JSON.stringify(messages);
    messages = rows;
    if (previous === JSON.stringify(rows)) return;
    const wasBottom = log.scrollHeight - log.clientHeight - log.scrollTop < 28;
    const oldScroll = log.scrollTop;
    if (rows.length === 0) {
      const empty = document.createElement("p");
      empty.className = "ludo-chat-empty";
      empty.textContent = "Aucun message pour le moment.";
      log.replaceChildren(empty);
    } else {
      log.replaceChildren(...rows.map(msg => {
        const row = document.createElement("p"), name = document.createElement("strong");
        row.className = "ludo-chat-line" + (msg.sender === you ? " is-mine" : "");
        name.textContent = msg.sender === you ? "Toi" : msg.name;
        row.append(name, document.createTextNode(msg.text));
        if(msg.sender!==you&&(data.moderation||[]).some(p=>p.seat===msg.sender)) {
          const report=document.createElement("button");report.type="button";report.className="ludo-report-message";report.textContent="Signaler";
          report.addEventListener("click",()=>moderate("report",msg.sender,msg.id));row.append(report);
        }
        return row;
      }));
    }
    log.scrollTop = wasBottom ? log.scrollHeight : oldScroll;
  }

  function updateVoiceUI() {
    voice("toggle").disabled = speakingPending || retryingVoice || stopped;
    voice("toggle").setAttribute("aria-label", micOn ? "Couper mon micro" : "Activer mon micro");
    voice("toggle").setAttribute("aria-pressed", String(micOn));
    chat("voice-mini").textContent = speakingPending ? "Micro…" : micOn ? "Micro actif" : voiceId ? "Écoute active" : "Micro coupé";
    voice("listen").hidden = !voiceId || !autoplayBlocked;
    const connected = [...peers.values()].filter(p => connectionState(p.pc) === "connected").length;
    voice("count").textContent = voiceRoster.length + (voiceRoster.length > 1 ? " connectés" : " connecté")
      + (voiceId && connected ? " · " + connected + " lien" + (connected > 1 ? "s audio" : " audio") : "");
    voice("players").replaceChildren(...voiceRoster.map(p => {
      const li = document.createElement("li"), name = document.createElement("span"), mic = document.createElement("span");
      name.textContent = p.seat === you ? "Toi" : p.name;
      mic.textContent = p.muted ? "Micro coupé" : "Micro ouvert";
      li.append(name, mic);
      return li;
    }));
    box.dataset.voiceConnected = String(connected);
  }

  function removePeer(seat) {
    const p = peers.get(seat);
    if (!p) return;
    peers.delete(seat);
    clearTimeout(p.watch);
    p.pc.ontrack = p.pc.onicecandidate = p.pc.onconnectionstatechange = p.pc.oniceconnectionstatechange = null;
    p.pc.close();
    if (p.audio) { p.audio.srcObject = null; p.audio.remove(); }
  }

  function stopVoice(notify = true, message = "") {
    generation++;
    const old = voiceId;
    voiceId = null;
    joining = false;
    joinPromise = null;
    speakingPending = false;
    permissionPending = false;
    micOn = false;
    after = 0;
    reconnectNotice = false;
    autoplayBlocked = false;
    if (stream) { stream.getTracks().forEach(track => track.stop()); stream = null; }
    [...peers.keys()].forEach(removePeer);
    voice("listen").hidden = true;
    voiceRoster = voiceRoster.filter(p => p.seat !== you);
    updateVoiceUI();
    status(voice("status"), message);
    if (old && notify) request({action: "leave", voice: old}, true).catch(() => {});
  }

  // Send gathered candidates in the initial description when available.
  // Trickle ICE still forwards candidates arriving after this short wait.
  async function gatherBriefly(pc) {
    if (pc.iceGatheringState === "complete") return;
    await new Promise(resolve => {
      let timeout;
      const done = () => {
        clearTimeout(timeout);
        pc.removeEventListener("icegatheringstatechange", changed);
        resolve();
      };
      const changed = () => { if (pc.iceGatheringState === "complete") done(); };
      pc.addEventListener("icegatheringstatechange", changed);
      timeout = setTimeout(done, 1800);
    });
  }

  async function sendSignal(peer, kind, payload) {
    const activeId = voiceId;
    if (!activeId || peers.get(peer.seat) !== peer) return;
    try {
      await request({action: "signal", voice: activeId, target: peer.seat, target_id: peer.id, kind, payload});
    } catch (error) {
      if (voiceId !== activeId || peers.get(peer.seat) !== peer) return;
      if (error.message !== "peer_inactive") {
        reconnectNotice = true;
        status(voice("status"), "La connexion vocale rencontre un problème. Quitte puis rejoins le vocal pour réessayer.");
      }
    }
  }

  function makePeer(entry) {
    const pc = new RTCPeerConnection({iceServers});
    const p = {seat: entry.seat, id: entry.id, pc, pending: [], audio: null, watch: null};
    peers.set(entry.seat, p);
    p.watch = setTimeout(() => {
      if (peers.get(p.seat) === p && connectionState(pc) !== "connected") {
        reconnectNotice = true;
        status(voice("status"), "Le lien audio ne s'établit pas. Un relais TURN peut être nécessaire sur ce réseau.");
      }
    }, 16000);
    p.sender = null;
    pc.onicecandidate = event => {
      if (event.candidate) {
        const c=event.candidate;
        sendSignal(p,"candidate",typeof c.toJSON==="function"?c.toJSON():{
          candidate:c.candidate,sdpMid:c.sdpMid,sdpMLineIndex:c.sdpMLineIndex,
          usernameFragment:c.usernameFragment||null
        });
      }
    };
    const attachRemoteAudio = track => {
      if (peers.get(p.seat) !== p || !voiceId || track.kind !== "audio") return;
      if (!p.audio) {
        p.audio = document.createElement("audio");
        p.audio.autoplay = true;
        p.audio.playsInline = true;
        voice("audio").append(p.audio);
      }
      if (!p.audio.srcObject || p.audio.srcObject.getAudioTracks()[0] !== track) {
        p.audio.srcObject = new MediaStream([track]);
      }
      p.audio.play().catch(() => { if(voiceId && peers.get(p.seat)===p){autoplayBlocked=true;updateVoiceUI();} });
    };
    // A silent peer has a receiver before its sender has a track. Attach it
    // proactively so later replaceTrack() is audible without renegotiation.
    pc.ontrack = event => attachRemoteAudio(event.track);
    p.attachRemoteAudio=attachRemoteAudio;
    const connectionChanged = () => {
      if (peers.get(p.seat) !== p) return;
      if (connectionState(pc) === "failed") {
        reconnectNotice = true;
        status(voice("status"), "Lien audio impossible pour un joueur. Un relais TURN peut être nécessaire sur ce réseau.");
      } else if (connectionState(pc) === "connected") {
        clearTimeout(p.watch);
        if ([...peers.values()].every(peer => connectionState(peer.pc) === "connected")) {
          reconnectNotice = false;
          status(voice("status"), micOn ? "Micro actif. Tu peux parler." : "Écoute active. Micro coupé.");
        }
      }
      updateVoiceUI();
    };
    pc.onconnectionstatechange=connectionChanged;
    pc.oniceconnectionstatechange=connectionChanged;
    if (you < entry.seat) {
      (async () => {
        try {
          const transceiver=pc.addTransceiver("audio",{direction:"sendrecv"});
          p.sender=transceiver.sender;
          attachRemoteAudio(transceiver.receiver.track);
          const track=stream?.getAudioTracks()[0];
          if(track&&micOn)await p.sender.replaceTrack(track);
          await pc.setLocalDescription(await pc.createOffer());
          await gatherBriefly(pc);
          await sendSignal(p, "offer", {type: "offer", sdp: pc.localDescription.sdp});
        } catch {
          if (peers.get(p.seat) === p) status(voice("status"), "Impossible de préparer le lien audio.");
        }
      })();
    }
    return p;
  }

  function syncPeers(roster) {
    if (!voiceId) return;
    const others = roster.filter(p => p.seat !== you && p.id);
    for (const [seat, p] of peers) {
      if (!others.some(entry => entry.seat === seat && entry.id === p.id)) removePeer(seat);
    }
    for (const p of others) {
      if (!peers.has(p.seat)) {
        try { makePeer(p); }
        catch { status(voice("status"), "Impossible de créer un lien audio sur ce navigateur."); }
      }
    }
  }

  async function applySignal(signal) {
    const p = peers.get(signal.sender);
    if (!p || p.id !== signal.sender_id) return;
    const pc = p.pc;
    try {
      if (signal.kind === "candidate") {
        if (pc.remoteDescription) await pc.addIceCandidate(signal.payload);
        else if (p.pending.length < 36) p.pending.push(signal.payload);
        return;
      }
      if (signal.kind === "offer" && you < signal.sender) return;
      if (signal.kind === "answer" && you > signal.sender) return;
      await pc.setRemoteDescription(signal.payload);
      for (const candidate of p.pending.splice(0)) await pc.addIceCandidate(candidate);
      if (signal.kind === "offer") {
        // Adopt the transceiver actually negotiated by the remote offer.
        // Pre-creating one on the answering side can leave an unmatched
        // sender, so replacing its track would not send audio to the peer.
        const transceiver=pc.getTransceivers().find(t=>t.mid!==null&&t.receiver.track.kind==="audio");
        if(!transceiver)throw Error();
        transceiver.direction="sendrecv";
        p.sender=transceiver.sender;
        p.attachRemoteAudio(transceiver.receiver.track);
        const track=stream?.getAudioTracks()[0];
        if(track&&micOn)await p.sender.replaceTrack(track);
        await pc.setLocalDescription(await pc.createAnswer());
        await gatherBriefly(pc);
        await sendSignal(p, "answer", {type: "answer", sdp: pc.localDescription.sdp});
      }
    } catch {
      if (peers.get(p.seat) === p) status(voice("status"), "Le lien vocal n'a pas pu être établi.");
    }
  }

  async function applyView(data, activeId = null) {
    renderMessages(data);
    if (activeId && activeId !== voiceId) return;
    // A GET response may arrive after joining; only an active voice POST may
    // change the active roster or peers while a call is in progress.
    if (!activeId && voiceId) return;
    voiceRoster = data.voices || [];
    if (activeId) {
      if (!data.voice_active) { stopVoice(false, "Vocal interrompu. Rejoins-le pour continuer."); return; }
      syncPeers(voiceRoster);
      for (const signal of (data.signals || []).sort((a,b) => a.id-b.id)) {
        if (voiceId !== activeId) break;
        if (signal.id > after) {
          await applySignal(signal);
          if (voiceId === activeId) after = Math.max(after, signal.id);
        }
      }
    }
    updateVoiceUI();
  }

  function schedule(delay) {
    clearTimeout(timer);
    if (!stopped) timer = setTimeout(poll, delay);
  }

  async function poll() {
    if (polling || stopped) return;
    polling = true;
    const activeId = voiceId;
    try {
      const data = await request(activeId ? {action: "poll", voice: activeId, after, muted: !micOn} : null);
      await applyView(data, activeId);
      status(chat("status"), "");
    } catch (error) {
      if ([403,404].includes(error.status)) {
        stopped = true;
        stopVoice(false, "Le salon n'est plus disponible.");
        chat("message").disabled = true;
        chat("form").querySelector("button").disabled = true;
      } else if (activeId && activeId === voiceId) {
        stopVoice(true, "Connexion interrompue. Le vocal et le micro ont été coupés. Rejoins-le pour continuer.");
      } else status(chat("status"), "Connexion interrompue. Nouvelle tentative.");
    } finally {
      polling = false;
      schedule(voiceId ? 1100 : panel.hidden ? 4000 : 1600);
    }
  }

  toggle.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    toggle.setAttribute("aria-expanded", String(!panel.hidden));
    chat("chevron").textContent = panel.hidden ? "+" : "−";
    if (!panel.hidden) {
      unread = 0;
      showUnread();
      log.scrollTop = log.scrollHeight;
      schedule(0);
    }
  });

  chat("form").addEventListener("submit", async event => {
    event.preventDefault();
    if (sending || stopped) return;
    const input = chat("message"), text = input.value.trim();
    if (!text || text.length > 280) return;
    sending = true;
    chat("form").querySelector("button").disabled = true;
    try {
      const data = await request({action: "message", text});
      if (input.value.trim() === text) input.value = "";
      renderMessages(data, true);
      log.scrollTop = log.scrollHeight;
      status(chat("status"), "");
    } catch (error) {
      status(chat("status"), error.status === 429 ? "Envoie moins de messages à la fois." : "Message non envoyé. Réessaie.");
    } finally {
      sending = false;
      chat("form").querySelector("button").disabled = stopped;
    }
  });

  function enterVoice() {
    if (voiceId) return Promise.resolve(voiceId);
    if (joinPromise) return joinPromise;
    if (stopped || !window.isSecureContext || !window.RTCPeerConnection ||
        typeof RTCPeerConnection.prototype.addTransceiver!=="function") {
      status(voice("status"), "Vocal indisponible ici. Ouvre PlayBed en HTTPS dans Safari, Chrome, Firefox ou Edge à jour.");
      return Promise.resolve(null);
    }
    const currentGeneration = generation;
    const requestedVoice = crypto.randomUUID ? crypto.randomUUID() :
      Array.from(crypto.getRandomValues(new Uint8Array(24)), n => n.toString(16).padStart(2, "0")).join("");
    joining = true;
    updateVoiceUI();
    const pending = (async ()=>{
      try {
        const result = await request({action:"join",voice:requestedVoice,muted:true});
        if(currentGeneration!==generation || stopped){
          request({action:"leave",voice:requestedVoice},true).catch(()=>{});
          return null;
        }
        voiceId=requestedVoice;
        after=0;
        iceServers=result.ice_servers||[];
        status(voice("status"),"Écoute active. Micro coupé.");
        await applyView(result,voiceId);
        schedule(0);
        return voiceId;
      }catch(error){
        if(currentGeneration===generation)status(voice("status"),error.message==="voice_already_active"
          ? "Vocal déjà ouvert sur un autre appareil. Réessaie dans quelques secondes."
          : "Écoute indisponible. Réessaie.");
        return null;
      }finally{
        if(currentGeneration===generation){joining=false;joinPromise=null;updateVoiceUI();}
      }
    })();
    joinPromise=pending;
    return pending;
  }

  function stopSpeaking(notify=true,message="Écoute active. Micro coupé.") {
    const activeId=voiceId;
    micOn=false;
    if(stream){stream.getTracks().forEach(track=>{track.enabled=false;track.stop();});stream=null;}
    for(const peer of peers.values())peer.sender?.replaceTrack(null).catch(()=>{});
    updateVoiceUI();
    status(voice("status"),message);
    if(activeId&&notify)request({action:"mute",voice:activeId,muted:true}).catch(()=>{});
  }

  voice("toggle").addEventListener("click",async()=>{
    if(micOn){stopSpeaking();return;}
    if(speakingPending||stopped)return;
    if(!navigator.mediaDevices?.getUserMedia){
      status(voice("status"),"Microphone indisponible ici. Ouvre PlayBed dans ton navigateur habituel plutôt que dans une application intégrée.");return;
    }
    const currentGeneration=generation;
    speakingPending=true;permissionPending=true;updateVoiceUI();
    let media=null;
    try{
      // Only this explicit microphone click can request capture. The listener
      // handshake may run in parallel while the OS permission is displayed.
      const joiningVoice=enterVoice();
      try {
        try {
          media=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true},video:false});
        } catch(error) {
          if(error.name!=="OverconstrainedError")throw error;
          media=await navigator.mediaDevices.getUserMedia({audio:true,video:false});
        }
      } finally { if(currentGeneration===generation)permissionPending=false; }
      media.getAudioTracks().forEach(track=>{track.enabled=false;});
      // Some mobile permission sheets temporarily hide the page. A late
      // permission result may never activate a microphone in the background.
      if(document.hidden){media.getTracks().forEach(track=>track.stop());media=null;stopVoice(true,"Micro coupé : reviens dans la partie pour l'activer.");return;}
      const activeId=await joiningVoice;
      if(!activeId || currentGeneration!==generation || stopped){media.getTracks().forEach(track=>track.stop());return;}
      const track=media.getAudioTracks()[0];
      if(!track)throw Error();
      await request({action:"mute",voice:activeId,muted:false});
      if(activeId!==voiceId||currentGeneration!==generation||stopped){media.getTracks().forEach(track=>track.stop());return;}
      stream=media;media=null;micOn=true;
      const links=[...peers.values()].filter(peer=>peer.sender);
      const outcomes=await Promise.allSettled(links.map(peer=>peer.sender.replaceTrack(track)));
      if(outcomes.some((result,i)=>result.status==="rejected" && peers.get(links[i].seat)===links[i]))throw Error("audio-track");
      if(activeId!==voiceId||currentGeneration!==generation||!micOn)return;
      track.enabled=true;
      const currentTrack=()=>stream?.getAudioTracks()[0]===track;
      track.addEventListener("ended",()=>{if(currentTrack())stopSpeaking(true,"Microphone déconnecté. Tu continues à écouter.");},{once:true});
      track.addEventListener("mute",()=>{if(currentTrack())status(voice("status"),"Micro temporairement interrompu par ton appareil.");});
      track.addEventListener("unmute",()=>{if(currentTrack()&&micOn)status(voice("status"),"Micro actif. Tu peux parler.");});
      status(voice("status"),"Micro actif. Tu peux parler.");
    }catch(error){
      if(media)media.getTracks().forEach(track=>track.stop());
      const explanation = {
        NotAllowedError:"Micro bloqué. Autorise-le dans les réglages du site et de l’appareil, ou ouvre PlayBed dans Safari/Chrome plutôt que dans une application intégrée.",
        NotFoundError:"Aucun microphone détecté.",
        NotReadableError:"Microphone indisponible ou utilisé par une autre application.",
        SecurityError:"Le navigateur bloque l'accès au microphone.",
        AbortError:"Connexion interrompue. Réessaie d'activer le micro."
      }[error.name]||"Micro indisponible. Tu peux continuer à écouter.";
      if(currentGeneration===generation)stopSpeaking(true,explanation);
    }finally{
      if(currentGeneration===generation){speakingPending=false;permissionPending=false;updateVoiceUI();}
    }
  });

  async function retryFailedVoice() {
    // A genuine game gesture may rebuild a dead connection. The microphone
    // stays off until a new explicit activation, even if it was open before.
    if(retryingVoice||speakingPending||!voiceId||Date.now()-lastVoiceRetry<8000)return;
    const old=voiceId;
    lastVoiceRetry=Date.now();
    retryingVoice=true;
    stopVoice(false,"Reconnexion du vocal. Micro coupé.");
    const retryGeneration=generation;
    try{
      await request({action:"leave",voice:old});
    }catch{/* The old server-side presence also expires automatically. */}
    if(!stopped&&!document.hidden&&generation===retryGeneration)await enterVoice();
    retryingVoice=false;
    updateVoiceUI();
  }

  // User's first real tap on the active game establishes a silent listener.
  // Never request microphone permission from this path.
  root.addEventListener("pointerdown",event=>{
    if(!event.isTrusted||event.target.closest?.("#ludo-voice-toggle"))return;
    const controls=document.getElementById("ludo-controls");
    if(!controls||controls.hidden)return;
    if(event.target.closest?.(".ludo-board, #ludo-controls")){
      const links=[...peers.values()];
      if(voiceId&&reconnectNotice&&links.length&&links.every(peer=>["failed","disconnected","new"].includes(connectionState(peer.pc)))){
        retryFailedVoice();
      }else if (voiceId && autoplayBlocked) retryPlayback();
      else if(!retryingVoice)enterVoice();
    }
  });

  async function retryPlayback() {
    if (!voiceId || !autoplayBlocked) return;
    const activeId = voiceId;
    const audio = [...peers.values()].filter(p => p.audio).map(p => p.audio);
    const results = await Promise.allSettled(audio.map(element => element.play()));
    if (voiceId !== activeId) return;
    autoplayBlocked = results.some(r => r.status === "rejected");
    updateVoiceUI();
  }
  voice("listen").addEventListener("click", retryPlayback);

  window.addEventListener("online",()=>{if(!stopped)schedule(0);});
  window.addEventListener("pagehide", () => {
    stopped = true;
    clearTimeout(timer);
    clearTimeout(toastTimer);
    toastTimer=null;
    toastQueue.length=0;
    chat("toast").replaceChildren();
    stopVoice(true);
  });
  window.addEventListener("pageshow",event=>{
    if(event.persisted){stopped=false;chat("message").disabled=false;chat("form").querySelector("button").disabled=false;updateVoiceUI();schedule(0);}
  });
  // Stop transmitting as soon as the user backgrounds the game. A new
  // explicit click is necessary to return to the vocal.
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && (voiceId || joining) && !(permissionPending && !micOn)) {
      stopVoice(true, "Vocal quitté lorsque la page est passée en arrière-plan.");
    }
  });
  updateVoiceUI();
  schedule(0);
})();
