(() => {
    "use strict";
    const root = document.querySelector("[data-strategy]");
    if (!root) return;
    const find = (selector) => root.querySelector(selector);
    const menu = find(".strategy-menu"), lobby = find(".strategy-lobby"), play = find(".strategy-play");
    const error = find(".strategy-error"), board = find(".strategy-board");
    const endpoint = root.dataset.endpoint, token = root.dataset.token, game = root.dataset.game;
    const resume = find(".strategy-resume");
    let state = null, saved = root.dataset.resume, pending = false, polling = false, cells = [], failures = 0, lastRevision = -1;
    const name = () => find("#strategy-name")?.value.trim() || "";
    const message = (text) => { error.hidden = !text; error.textContent = text || ""; };
    const screen = (chosen) => {
        menu.hidden = chosen !== menu; lobby.hidden = chosen !== lobby; play.hidden = chosen !== play;
    };
    async function api(data, code) {
        const response = await fetch(endpoint + (data ? "" : "?code=" + encodeURIComponent(code)), {
            method: data ? "POST" : "GET",
            headers: data ? {"Content-Type":"application/json","X-Strategy-Token": token} : {},
            body: data ? JSON.stringify(data) : undefined,
            cache:"no-store"
        });
        let result;
        try { result = await response.json(); } catch (_) { result = {}; }
        if (!response.ok) {
            if (result.state) render(result.state);
            const err = new Error(result.error || (response.status === 404 ? "Salon indisponible." : response.status === 429 ? "Réessaie dans une minute." : "Connexion momentanément indisponible."));
            err.status = response.status;
            throw err;
        }
        return result;
    }
    function render(next, launchFresh=false, trackLaunch=true) {
        const animate = state && state.code === next.code && lastRevision !== next.revision;
        const oldBoard=animate?state.board.flat():[];
        const changed = animate ? next.changed : [];
        state = next; saved = next.code; lastRevision = next.revision;
        if(trackLaunch)window.PlayBedLaunch?.phase(!next.ready?"waiting":next.winner!==null?"finished":"playing",false,launchFresh);
        if (!next.ready) {
            screen(lobby);
            find(".strategy-code-display").textContent = next.code;
            const members = find(".strategy-lobby-members");
            const label = next.players.join(" · ");
            if (members.textContent !== label) members.textContent = label;
            return;
        }
        screen(play);
        for (let i=0; i<2; i++) {
            const player = find('[data-player="'+(i+1)+'"]');
            player.querySelector("strong").textContent = next.players[i];
            const count = next.board.flat().filter(x => x === i+1).length;
            player.querySelector("small").textContent = game === "reversi" ? count + " disques · " + next.wins[i] + " victoire(s)" : next.wins[i] + " victoire(s)";
            player.classList.toggle("active", next.winner === null && next.turn === i+1);
        }
        const flat = next.board.flat(), width = next.board[0].length;
        if (cells.length !== flat.length) {
            board.replaceChildren();
            cells = flat.map((_, index) => {
                const b = document.createElement("button");
                b.type = "button"; b.className = "strategy-cell"; b.dataset.index = index;
                b.addEventListener("click", () => move(game === "puissance4" ? index % width : index));
                board.append(b);
                return b;
            });
        }
        flat.forEach((value,i) => {
            const b = cells[i], m = game === "puissance4" ? i%width : i;
            // Each column has a single keyboard stop, but all cells accept taps.
            const available = next.legal.includes(m), primary = game !== "puissance4" || i<width;
            b.disabled = !available;
            b.tabIndex = available && primary ? 0 : -1;
            b.dataset.value = value;
            let disc=b.querySelector('.strategy-disc');
            if(value){
                if(!disc){disc=document.createElement('span');disc.className='strategy-disc';disc.setAttribute('aria-hidden','true');b.append(disc);}
                disc.dataset.motionKey=String(value);
                if(animate&&changed.includes(i)&&oldBoard[i]!==value)disc.dataset.animate='true';
            }else if(disc)disc.remove();
            b.classList.toggle("legal", available && !value);
            if (animate) { b.classList.remove("changed"); if (changed.includes(i)) { void b.offsetWidth; b.classList.add("changed"); } }
            b.setAttribute("aria-label", game === "puissance4" ? "Colonne "+(i%width+1)+(value ? ", jeton "+next.players[value-1] : ", vide") : "Ligne "+(Math.floor(i/width)+1)+", colonne "+(i%width+1)+(value ? ", disque "+next.players[value-1] : ", vide"));
        });
        // The Connect Four token travels down its column from the entry
        // rather than popping up from inside the destination hole.
        for(const b of cells){
            const disc=b.querySelector('.strategy-disc[data-animate]');
            if(!disc)continue;
            delete disc.dataset.animate;
            const i=Number(b.dataset.index),motion=window.PlayBedMotion;
            if(game==='puissance4'){
                const entry=cells[i%width].getBoundingClientRect(),at=b.getBoundingClientRect();
                motion?.slide(disc,0,entry.top-at.top-entry.height*.75,{duration:310+Math.floor(i/width)*30});
            }else{
                motion?.effect(disc,[{transform:'scaleX(.06)',opacity:.75},{transform:'scaleX(1)',opacity:1}],{duration:280});
            }
        }
        const turn = find(".strategy-turn");
        const win = next.winner;
        if (win !== null) turn.textContent = win === 0 ? "Match nul" : next.players[win-1] + " remporte la partie !";
        else turn.textContent = (next.passed ? next.players[next.passed-1]+" passe. " : "") + "Tour de "+next.players[next.turn-1];
        window.PlayBedMotion?.duelResult(turn,win,next.seat,next.mode,[null,...next.players],0);
        const rematch = find(".strategy-rematch");
        rematch.hidden = !(win !== null && next.seat === 1);
        if (win !== null && next.seat !== 1) turn.textContent += " En attente d’une revanche.";
    }
    async function act(data) {
        if (pending) return;
        pending = true; message("");
        try {
            const next=await api(data);
            const freshLaunch=data.action==="create"||(data.action==="join"&&saved!==next.code);
            if(freshLaunch)window.PlayBedLaunch?.reset();
            if(state&&next.code===state.code&&window.PlayBedMotion?.enabled()){
                for(const frame of next.motion_frames||[]){
                    render({...next,...frame,legal:[]},false,false);await window.PlayBedMotion.settle();
                }
            }
            render(next,freshLaunch);failures=0;
        }
        catch(e) { message(e.message); }
        finally { pending = false; }
    }
    function move(index) {
        if (!state || !state.legal.includes(index)) return;
        act({action:"move",code:state.code,revision:state.revision,move:index});
    }
    root.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>act({action:"create",mode:b.dataset.mode,name:name()})));
    find(".strategy-join").addEventListener("submit",e=>{
        e.preventDefault(); act({action:"join",code:find("#strategy-code").value.trim(),name:name()});
    });
    const incoming = new URLSearchParams(location.search).get("join");
    if (incoming && /^[0-9]{5}$/.test(incoming)) find("#strategy-code").value = incoming;
    find(".strategy-copy").addEventListener("click",async()=>{
        if (!state) return;
        const share = new URL(location.pathname,location.origin);
        share.searchParams.set("join",state.code);
        try { await navigator.clipboard.writeText(share.href); find(".strategy-copy").textContent = "Lien copié"; }
        catch(_) { message("Code du salon : "+state.code); }
    });
    find(".strategy-rematch").addEventListener("click",()=>state && act({action:"rematch",code:state.code,revision:state.revision}));
    root.querySelectorAll(".strategy-menu-back").forEach(b=>b.addEventListener("click",()=>{
        if (pending) return;
        if (state) saved=state.code;
        resume.hidden = !state || state.winner !== null;
        state=null; lastRevision=-1; window.PlayBedLaunch?.reset(); screen(menu); message("");
    }));
    resume.addEventListener("click", async()=>{
        if (!saved || pending) return;
        pending=true;
        try { render(await api(null,saved)); message(""); }
        catch(e) { message(e.message); if(e.status===404)resume.hidden=true; }
        finally{pending=false;}
    });
    if (saved && !incoming) {
        api(null,saved).then(next=>{if(!state){if(new URLSearchParams(location.search).get("hub")==="1" && next.winner===null)render(next);else resume.hidden=next.winner!==null;}}).catch(()=>{});
    }
    async function sync() {
        if (state && state.mode==="online" && !pending && !polling && !document.hidden) {
            polling=true;
            const code=state.code;
            try {
                const next=await api(null,code);
                if (state && state.code===code && next.revision>lastRevision && !pending) render(next);
                if (failures) message("");
                failures=0;
            } catch(e) { if(++failures>=2) message(e.message); }
            finally{polling=false;}
        }
        setTimeout(sync,1300);
    }
    setTimeout(sync,1300);
})();
