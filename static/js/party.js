(() => {
    const byId = id => document.getElementById(id);
    const root = document.querySelector("main.party");
    const host = root.dataset.role === "host";
    const captain = root.dataset.role === "captain";
    const classroom = root.dataset.classroom === "true";
    const endpoint = "/party/" + root.dataset.code + "/state";
    const keys = byId("keys");
    const next = byId("next");
    let current, timer, request, pending = false, previous = "";

    let keyboard = "";
    const drawing = byId("party-drawing"), canvas = byId("party-drawing-canvas");
    const drawingActions = byId("party-drawing-actions"), drawSubmit = byId("party-drawing-submit");
    let drawingTurn = "", strokes = [], stroke = null, activePointer = null, activePath = null;
    let drawingEditable = false;
    const svgNS = "http://www.w3.org/2000/svg";
    function strokePath(line) {
        const path = document.createElementNS(svgNS, "polyline");
        path.setAttribute("points", line.map(p => p.join(",")).join(" "));
        path.setAttribute("fill", "none");
        path.setAttribute("stroke", "#18171b");
        path.setAttribute("stroke-width", "12");
        path.setAttribute("stroke-linecap", "round");
        path.setAttribute("stroke-linejoin", "round");
        return path;
    }
    function paint(lines) {
        canvas.replaceChildren(...lines.filter(line => line.length > 1).map(strokePath));
    }
    function point(event) {
        const rect = canvas.getBoundingClientRect();
        return [event.clientX - rect.left, event.clientY - rect.top].map((v,i) =>
            Math.round(Math.max(0, Math.min(1000, v * 1000 / (i ? rect.height : rect.width)))));
    }
    function appendPoint(event) {
        if (!stroke || stroke.length >= (current.chain_draw ? 50 : 100)) return;
        const p = point(event), last = stroke.at(-1);
        if (Math.hypot(p[0]-last[0],p[1]-last[1]) < 8) return;
        stroke.push(p);
        activePath.setAttribute("points",stroke.map(p=>p.join(",")).join(" "));
        drawSubmit.disabled = false;
    }
    canvas.addEventListener("pointerdown", event => {
        if (!current?.can_draw || pending || strokes.length >= (current.chain_draw ? 12 : 25) ||
            activePointer !== null || event.button !== 0 || !event.isPrimary) return;
        event.preventDefault();
        activePointer = event.pointerId;
        stroke = [point(event)]; strokes.push(stroke);
        // Keep the live SVG path mounted. Replacing the subtree during a
        // pointer stream or a status poll can interrupt browser pointer capture.
        activePath = strokePath(stroke); canvas.append(activePath);
        try { canvas.setPointerCapture(event.pointerId); } catch (_) { /* pointer ended */ }
    });
    canvas.addEventListener("pointermove", event => {
        if (event.pointerId === activePointer) appendPoint(event);
    });
    function finishStroke(event=null, complete=false) {
        if (!stroke || (event && event.pointerId !== activePointer)) return;
        if (complete) appendPoint(event);
        if (stroke.length < 2) {
            if (complete) {
                // A deliberate tap is a dot, not a lost drawing. Store a tiny
                // real line for both local and remote SVG renderers.
                const [x,y]=stroke[0];
                stroke.push([x===1000?999:x+1,y]);
                activePath.setAttribute("points",stroke.map(p=>p.join(",")).join(" "));
            } else {
                strokes.pop(); activePath.remove();
            }
        }
        activePointer=null; activePath=null; stroke=null;
        drawSubmit.disabled = !strokes.length;
    }
    canvas.addEventListener("pointerup", event => finishStroke(event,true));
    canvas.addEventListener("pointercancel", event => finishStroke(event));
    canvas.addEventListener("lostpointercapture", event => finishStroke(event));
    // Some mobile engines may reject capture if a pointer ends during the
    // initial event. Clear that stream even if its final event lands outside.
    window.addEventListener("pointerup", event => finishStroke(event,true));
    window.addEventListener("pointercancel", event => finishStroke(event));
    byId("party-drawing-clear").onclick = () => {
        finishStroke(); strokes=[]; paint(strokes); drawSubmit.disabled=true;
    };
    drawSubmit.onclick = () => { finishStroke(); if (strokes.length) sync(current.chain_draw?"chain_draw":"draw", null, strokes,{stage:current.chain_stage}); };
    function renderDrawing(view) {
        const turnKey = view.match + ":" + view.turn + ":" + (view.chain_stage??"");
        const changed = turnKey !== drawingTurn;
        if (changed) {
            finishStroke(); drawingTurn=turnKey; strokes=[]; drawSubmit.disabled=true;
        }
        const editable=Boolean(view.can_draw);
        if (!editable && drawingEditable) finishStroke();
        drawing.hidden = !view.drawing;
        drawingActions.hidden = !editable;
        canvas.classList.toggle("editable", editable);
        // Polls may update the clock, other players' readiness and phase
        // labels. They must never replace a player's active drawing.
        if (view.drawing && (changed || !editable || !drawingEditable)) paint(editable ? strokes : view.strokes || []);
        drawingEditable=editable;
    }
    const group = byId("party-group"), groupForm = byId("party-group-write");
    const groupFields = byId("party-group-fields"), groupReview = byId("party-group-review");
    let groupTurn = "";
    function actionButton(text, callback) {
        const button = document.createElement("button");
        button.type = "button"; button.textContent = text; button.onclick = callback;
        return button;
    }
    function setText(node, value) { if (node.textContent !== value) node.textContent=value; }
    function setAttr(node, name, value) { if (node.getAttribute(name) !== value) node.setAttribute(name,value); }
    // Keep each adjudication control attached to its own round and answer.
    // Changed vote totals update the existing button, rather than replacing
    // it and losing keyboard focus (or leaving an outdated click handler).
    function reviewNode(parent, key, tag) {
        let node=Array.from(parent.children).find(el=>el.dataset.reviewKey===key);
        if (!node) { node=document.createElement(tag); node.dataset.reviewKey=key; }
        return node;
    }
    function reviewChildren(parent, nodes) {
        nodes.forEach((node,i)=>{ if (parent.children[i]!==node) parent.insertBefore(node,parent.children[i]||null); });
        for (const child of Array.from(parent.children)) if (!nodes.includes(child)) child.remove();
    }
    function reviewButton(row, label, callback, peer=null) {
        const button=reviewNode(row,"action","button"); button.type="button";
        setText(button,peer?(peer.mine?"Retirer mon vote":label)+" ("+peer.count+"/"+peer.needed+")":label);
        if (peer) setAttr(button,"aria-pressed",String(peer.mine));
        else button.removeAttribute("aria-pressed");
        button.onclick=callback;
        return button;
    }
    function peerControl(row,peer,label,callback) {
        if (!peer || peer.needed===null) return null;
        if (peer.can_vote) return reviewButton(row,label,callback,peer);
        if (!peer.count) return null;
        const status=reviewNode(row,"status","small");
        setText(status,label+" : "+peer.count+"/"+peer.needed); return status;
    }
    let bingoTurn="", disqualifyKey="";
    function announceBingo(view,turnKey,active) {
        const number=byId("bingo-live-number"), available=byId("bingo-live-claim");
        const playing=active&&view.group_game==="bingo";
        if (bingoTurn!==(playing?turnKey:"")) {
            bingoTurn=playing?turnKey:""; setText(number,""); setText(available,"");
        }
        const latest=playing?view.bingo_draws?.at(-1):null;
        setText(number,latest==null?"":"Dernier numéro : "+latest);
        setText(available,playing&&view.bingo_claim?"Tu peux annoncer Bingo !":"");
    }
    function renderGroup(view) {
        const focus=document.activeElement, disqualify=byId("party-group-disqualify");
        const wasReview=groupReview.contains(focus)||focus===disqualify;
        const previousDisqualify=disqualifyKey;
        const game = view.group_game, active = view.phase === "vote";
        const turnKey=view.game+":"+view.match+":"+view.turn;
        announceBingo(view,turnKey,active);
        group.hidden = !game;
        if (!game) {
            reviewChildren(groupReview,[]); disqualifyKey="";
            if (wasReview) focusAfterReview();
            return;
        }
        const draws = byId("bingo-draws"), card = byId("bingo-card"), claim = byId("bingo-claim");
        draws.hidden = game !== "bingo";
        card.hidden = game !== "bingo" || !view.bingo_card;
        claim.hidden = game !== "bingo" || !active || !view.bingo_card;
        claim.disabled = !view.bingo_claim;
        claim.onclick = () => sync("bingo");
        if (game === "bingo") {
            draws.replaceChildren(...view.bingo_draws.map((number,i) => {
                const span=document.createElement("span"); span.textContent=number;
                if(i===view.bingo_draws.length-1) span.className="last";
                return span;
            }));
            card.replaceChildren(...(view.bingo_card||[]).map(number => {
                const span=document.createElement("span"); span.textContent=number;
                span.classList.toggle("drawn",view.bingo_draws.includes(number));
                span.setAttribute("aria-label",number+(view.bingo_draws.includes(number)?" tiré":" non tiré"));
                return span;
            }));
        }
        if (turnKey!==groupTurn) {
            groupTurn=turnKey; groupFields.replaceChildren();
            if (game==="petitbac" || game==="mimes" || game==="motinterdit") {
                const fields=game==="petitbac" ? view.categories : ["Ta proposition"];
                for (const title of fields) {
                    const label=document.createElement("label"), input=document.createElement("input");
                    label.textContent=title; input.type="text"; input.maxLength=60;
                    input.autocomplete="off"; input.setAttribute("autocapitalize","sentences");
                    if (game!=="petitbac") input.required=true;
                    label.append(input); groupFields.append(label);
                }
            }
        }
        groupForm.hidden=!view.group_can_write;
        byId("party-group-submit").textContent=game==="petitbac"?"Valider mes réponses":"Envoyer ma proposition";
        groupForm.onsubmit=event=>{
            event.preventDefault();
            const fields=[...groupFields.querySelectorAll("input")];
            if (game==="petitbac") sync("bac",null,null,{answers:fields.map(el=>el.value)});
            else {
                const guess=fields[0].value;
                if (guess.trim()) sync("guess",null,null,{guess});
            }
        };
        byId("party-group-feedback").textContent=(view.group_guesses||[]).length ? "Propositions envoyées : "+view.group_guesses.join(" · ") : "";
        const finish=byId("party-finish-group");
        finish.hidden=!(host&&active&&["mimes","motinterdit"].includes(game));
        finish.onclick=()=>sync("finish_group");
        groupReview.hidden=!(view.review||view.guess_review);
        const review=[];
        if (view.review) {
            for (const [categoryIndex, category] of view.review.entries()) {
                const section=reviewNode(groupReview,turnKey+":bac:"+categoryIndex,"section");
                const h=reviewNode(section,"title","h3"); setText(h,category.category);
                const entries=[h];
                for(const entry of category.entries){
                    const row=reviewNode(section,"seat:"+entry.seat,"div"), text=reviewNode(row,"text","span");
                    setText(text,entry.name+" : "+(entry.text||"Sans réponse")+" (+"+entry.gain+")");
                    row.classList.toggle("invalid",!entry.valid&&!(view.group_judge&&entry.eligible));
                    const control=view.group_judge&&entry.eligible?
                        reviewButton(row,entry.rejected?"Rétablir":"Refuser",()=>sync("judge_bac",null,null,{seat:entry.seat,category:categoryIndex})):
                        peerControl(row,entry.peer,"Contester",()=>sync("judge_bac",null,null,{seat:entry.seat,category:categoryIndex,reject:!entry.peer.mine}));
                    reviewChildren(row,control?[text,control]:[text]); entries.push(row);
                }
                reviewChildren(section,entries); review.push(section);
            }
        }
        if (view.guess_review) {
            for(const guess of view.guess_review){
                const row=reviewNode(groupReview,turnKey+":guess:"+guess.index,"div"), text=reviewNode(row,"text","span");
                setText(text,guess.name+" : "+guess.text); row.classList.toggle("approved",Boolean(guess.approved));
                const control=view.group_judge?
                    reviewButton(row,guess.approved?"Refuser":"Valider",()=>sync("judge_guess",null,null,{index:guess.index})):
                    peerControl(row,guess.peer,"Valider",()=>sync("judge_guess",null,null,{index:guess.index,approve:!guess.peer.mine}));
                reviewChildren(row,control?[text,control]:[text]); review.push(row);
            }
        }
        reviewChildren(groupReview,review);
        const peer=view.group_peer_disqualify;
        disqualify.hidden=!(view.guess_review&&view.group_judge) && !peer?.can_vote;
        disqualifyKey=disqualify.hidden?"":turnKey+":"+(peer?.can_vote?peer.index:"host");
        if (peer?.can_vote) {
            setText(disqualify,(peer.mine?"Retirer mon vote":"Contester les points")+" ("+peer.count+"/"+peer.needed+")");
            setAttr(disqualify,"aria-pressed",String(peer.mine));
            disqualify.onclick=()=>sync("disqualify",null,null,{index:peer.index,disqualify:!peer.mine});
        } else {
            disqualify.removeAttribute("aria-pressed");
            setText(disqualify,view.group_disqualified?"Rétablir les points de la manche":"Annuler les points de la manche");
            disqualify.onclick=()=>sync("disqualify");
        }
        if (wasReview && (focus===disqualify ? disqualify.hidden||previousDisqualify!==disqualifyKey : !groupReview.contains(focus)||groupReview.hidden)) focusAfterReview();
    }
    function focusAfterReview() {
        // If a round expires while the player is focused on a removed vote,
        // do not move them to a different person's answer by mistake.
        const target=next&&!next.hidden&&!next.disabled?next:byId("prompt");
        target.focus({preventScroll:true});
    }

    const extraForm=byId("party-extra-write"),extraFields=byId("party-extra-fields");
    const extraControls=byId("party-extra-controls"),extraResults=byId("party-extra-results");
    let extraTurn="",whoTurn="";
    function renderExtra(view) {
        const game=view.group_game, action=view.extra_write;
        const nextWhoTurn=view.game+":"+view.match+":"+view.turn;
        if(nextWhoTurn!==whoTurn){whoTurn=nextWhoTurn;whoDraft={};}
        const turnKey=[view.game,view.match,view.turn,view.chain_stage,action].join(":");
        extraForm.hidden=!action;
        if(turnKey!==extraTurn){
            extraTurn=turnKey;extraFields.replaceChildren();
            for(const title of view.extra_fields||[]){
                const label=document.createElement("label"),input=document.createElement("input");
                input.required=true;input.maxLength=action==="common"?35:120;input.autocomplete="off";
                label.textContent=title;label.append(input);extraFields.append(label);
            }
        }
        byId("party-extra-lie-label").hidden=action!=="truth";
        extraForm.onsubmit=event=>{
            event.preventDefault();
            const values=[...extraFields.querySelectorAll("input")].map(el=>el.value);
            if(action==="truth") sync("truth",null,null,{answers:values,lie:Number(byId("party-extra-lie").value)});
            else sync(action,null,null,{guess:values[0],stage:view.chain_stage});
        };
        extraControls.replaceChildren();extraResults.replaceChildren();
        const control= (title,action,fields={})=>extraControls.append(actionButton(title,()=>sync(action,null,null,fields)));
        if(view.extra_advance) control(view.extra_advance,"extra_advance",{stage:view.chain_stage??view.village_stage,day:view.village_day});
        if(view.never_options) view.never_options.forEach((option,i)=>control(option,"never",{answer:i+1}));
        if(view.village_targets) view.village_targets.forEach(target=>control(target.name,"village_vote",{seat:target.seat,stage:view.village_stage,day:view.village_day}));
        if(view.who_answer) ["Oui","Non","Incertain"].forEach((option,i)=>control(option,"who_answer",{answer:i+1,question:view.who_questions.length}));
        for(const [enabled,title,kind] of [[view.who_ask,"Ta question","who_ask"],[view.who_guess,"Ton personnage","who_guess"]]){
            if(!enabled) continue;
            const form=document.createElement("form"),input=document.createElement("input"),button=document.createElement("button"),label=document.createElement("label");
            label.textContent=title; input.required=true;input.maxLength=60; input.autocomplete="off"; label.append(input);
            input.value=whoDraft[kind]||"";input.oninput=()=>{whoDraft[kind]=input.value};
            button.textContent=kind==="who_ask"?"Poser la question":"Faire une proposition";
            form.append(label,button);form.onsubmit=e=>{e.preventDefault();sync(kind,null,null,{guess:input.value});};
            extraControls.append(form);
        }
        if(view.who_review && view.who_guesses.length) control(view.who_won?"Refuser la réponse":"Accepter la réponse","who_review");
        function line(text){ const p=document.createElement("p");p.textContent=text;extraResults.append(p); }
        if(view.who_questions) view.who_questions.forEach(q=>line(q.text+" · "+(q.answer||"En attente")));
        if(view.who_guesses?.length) line("Propositions : "+view.who_guesses.join(" · "));
        if(view.never_counts) view.never_counts.forEach((count,i)=>line(["Déjà","Jamais","Je passe"][i]+" : "+count));
        if(view.chain_stage!=null && view.phase==="vote") line(view.chain_ready+" / "+view.chain_total+" contributions");
        if(view.chain_results) for(const chain of view.chain_results){
            const section=document.createElement("section"),title=document.createElement("h3");
            title.textContent=chain.original;section.append(title);
            for(const stage of chain.stages){
                const name=document.createElement("p");name.textContent=stage.name;section.append(name);
                if(stage.drawing&&stage.value?.length){
                    const svg=document.createElementNS(svgNS,"svg");svg.setAttribute("viewBox","0 0 1000 1000");svg.setAttribute("role","img");svg.setAttribute("aria-label","Dessin de "+stage.name);
                    for(const stroke of stage.value){
                        const path=document.createElementNS(svgNS,"polyline");path.setAttribute("points",stroke.map(p=>p.join(",")).join(" "));path.setAttribute("fill","none");path.setAttribute("stroke","#18171b");path.setAttribute("stroke-width","12");path.setAttribute("stroke-linecap","round");svg.append(path);
                    }
                    section.append(svg);
                } else {
                    const value=document.createElement("p");value.textContent=stage.value||"Sans réponse";section.append(value);
                }
            }
            extraResults.append(section);
        }
        extraControls.hidden=!extraControls.children.length;
        extraResults.hidden=!extraResults.children.length;
    }
    let whoDraft={};
    function render(view) {
        current = view;
        const {phase, players, mine, turn, rounds, options, game} = view;
        const lobby = phase === "lobby", vote = phase === "vote", end = phase === "end";
        window.PlayBedLaunch?.phase(lobby?"waiting":end?"finished":"playing");
        const waitingReview = view.group_review_remaining > 0;
        byId("clock").textContent = vote && !view.hide_clock ? Math.ceil(view.left) + " s" : waitingReview ? "Validation collective : " + view.group_review_remaining + " s" : "";
        // Refresh the countdown without remounting controls every second. A
        // change from open to closed review still triggers a full render.
        if (host || captain) {
            next.hidden=vote;
            next.disabled=players.length < view.minimum || waitingReview;
            next.textContent=waitingReview?"Validation collective":lobby?"Lancer la partie":end?"Rejouer":"Manche suivante";
        }
        const signature = JSON.stringify({...view, left: 0, group_review_remaining: waitingReview?1:0});
        if (signature === previous) return;
        previous = signature;
        const sorted = players.slice().sort((a, b) => b.score - a.score);
        const title = waitingReview ? "Résultats provisoires" : lobby ? view.title : end ? "Résultats" : view.title + " · " + turn + " / " + rounds;
        if (byId("phase").textContent !== title) byId("phase").textContent = title;
        byId("question").textContent = view.prompt;
        const visual = byId("visual");
        visual.replaceChildren();
        visual.hidden = !(view.grid || view.sequence || view.word);
        visual.className = view.grid ? "dots" : "letters";
        if (view.sequence) visual.textContent = view.sequence.join(" ");
        if (view.word) {
            visual.textContent = view.word;
            visual.dataset.ink = view.ink;
        }
        if (view.grid) view.grid.forEach(disc => {
            const cell = document.createElement("i");
            if (disc) cell.className = "disc";
            visual.append(cell);
        });
        root.classList.toggle("signal", vote && Boolean(view.signal));
        renderDrawing(view);
        renderGroup(view);
        renderExtra(view);
        byId("mission").textContent = vote ? view.secret : "";
        byId("rule").textContent = view.rule;
        byId("count").textContent = lobby ? players.length + " / 25 joueurs" :
            vote ? players.filter(p => p.ready).length + " / " + players.filter(p => !p.out).length + " votes" : waitingReview ? "Classement provisoire" : "Classement";
        const nodes = sorted.map(p => {
            const row = document.createElement("li");
            row.dataset.motionKey=p.name;
            if (Number.isInteger(p.avatar)) {
                const icon = byId("face-" + p.avatar).content.cloneNode(true);
                row.append(icon);
            }
            const name = document.createElement("span");
            const score = document.createElement("b");
            name.textContent = p.name + (p.me ? " (toi)" : "");
            if (vote) score.textContent = p.out ? "Éliminé" : p.ready ? "A voté" : "En jeu";
            if (!vote && !lobby) {
                name.textContent += p.number || p.detail ? " · " + (p.detail || options[p.number - 1]) + " (+" + p.gain + ")" : p.out ? " · éliminé" : " · absent";
                score.textContent = p.score + " pts";
            }
            row.append(name, score);
            return row;
        });
        byId("players").replaceChildren(...nodes);
        let message;
        if (lobby) message = host ? view.minimum + " joueurs minimum." : classroom ? "Tu es dans la classe. La partie démarre sur ton téléphone quand le capitaine lance la manche." : "Tu es dans le salon. Regarde le grand écran.";
        else if (vote && view.group_game && !view.can_vote) message = view.group_game==="bingo" ? "Observe les numéros tirés." :
            view.group_actor ? (game==="verites"?"Prépare tes affirmations.":game==="qui"?"Pose des questions pour trouver ton personnage.":"Fais deviner le mot au groupe.") :
            (view.group_can_write||view.extra_write||view.can_draw||view.never_options||view.village_targets?.length||view.who_answer) ? "À toi de jouer." : host ? "Les joueurs sont en train de jouer." : "En attente des autres joueurs.";
        else if (vote) message = view.preview ? "Les choix vont apparaître." : host ? "À vos téléphones !" : !view.can_vote ? (view.drawing ? (view.can_draw ? "À toi de dessiner." : "En attente du dessin ou des réponses.") : "Tu es éliminé. Suis la fin de la partie.") :
            mine ? "Choix enregistré : " + options[mine - 1] : "À toi de jouer.";
        else if (waitingReview) message = "Les scores sont provisoires. Vote sur les réponses des autres joueurs si tu peux participer à la validation.";
        else if (end && (game==="jamais"||game==="telephone")) message="Fin de la partie. Rejouez quand vous voulez."
        else if (end && sorted.length) {
            const winners = sorted.filter(p => p.score === sorted[0].score);
            message = (winners.length > 1 ? "Ex æquo : " : "Victoire de ") + winners.map(p => p.name).join(", ");
        } else message = host ? "Les scores sont à jour." : classroom ? "Le capitaine lance la prochaine manche sur les téléphones." : "La prochaine manche se lance sur le grand écran.";
        if (byId("prompt").textContent !== message) byId("prompt").textContent = message;
        let outcome=null,label=null;
        if(end && !waitingReview){
            if(game==="jamais"||game==="telephone"||!sorted.length)outcome="complete";
            else {
                const winners=game==="village"?sorted.filter(p=>p.gain>0):sorted.filter(p=>p.score===sorted[0].score);
                const me=sorted.find(p=>p.me);
                if(game==="village"){
                    outcome=me?(winners.includes(me)?"win":"loss"):"win";
                    if(!me)label=view.prompt;
                }else if(!me){outcome=winners.length>1?"draw":"win";label=message;}
                else if(winners.includes(me)){outcome=winners.length>1?"draw":"win";if(winners.length>1)label="Tu es premier ex æquo !";}
                else outcome="loss";
            }
        }
        window.PlayBedMotion?.result(byId("prompt"),outcome,label);
        if (host || captain) {
            if (host) byId("invite").hidden = !lobby || Boolean(view.admission_closed);
        }
        const codeLabel = byId("party-code");
        if (codeLabel) codeLabel.hidden = !lobby || Boolean(view.admission_closed);
        if (!host) {
            keys.hidden = !vote || Boolean(mine) || !view.can_vote;
            const key = JSON.stringify([options, view.banned]);
            if (keyboard !== key) {
                keyboard = key;
                keys.classList.toggle("text-keys", game !== "solo");
                keys.replaceChildren();
                options.forEach((value, i) => {
                    const button = document.createElement("button");
                    button.textContent = value;
                    button.disabled = i + 1 === view.banned;
                    button.onclick = () => sync("vote", i + 1);
                    keys.append(button);
                });
            }
        }
    }

    async function sync(action, number, drawingStrokes, fields={}) {
        if (pending) return;
        clearTimeout(timer);
        if (request) request.abort();
        const active = request = new AbortController();
        const timeout = setTimeout(() => active.abort(), 8000);
        const options = {signal: active.signal, cache: "no-store"};
        if (action) {
            pending = true;
            options.method = "POST";
            options.headers = {"Content-Type": "application/json", "X-Party-Token": root.dataset.partyToken || ""};
            options.body = JSON.stringify({action, number, strokes: drawingStrokes, ...fields, turn: current.turn, match: current.match});
        }
        let delay = 1500;
        try {
            const response = await fetch(endpoint, options);
            if (active !== request) return;
            if ([401, 403, 404].includes(response.status)) {
                if (root.dataset.code.length === 5 && response.status === 404) {
                    const state = await fetch(location.pathname + "/etat", {cache: "no-store"});
                    if (state.ok && (await state.json()).status !== "party") {
                        location.reload();
                        return;
                    }
                }
                byId("problem").textContent = "Ce salon a expiré ou ta session est terminée.";
                byId("console").hidden = true;
                delay = 0;
                return;
            }
            if (!response.ok && response.status !== 409) throw new Error();
            const view = await response.json();
            if (active !== request) return;
            render(view);
            if (response.ok && view.phase !== "lobby" && typeof view.game === "string") window.PlayBedRecents?.recordParty(view.game);
            if (["who_ask","who_guess"].includes(action) && response.ok) {delete whoDraft[action]; document.querySelectorAll("#party-extra-controls input").forEach(i=>i.value="");}
            if (action==="guess" && response.ok) {const input=groupFields.querySelector("input");if(input)input.value="";}
            byId("problem").textContent = response.status===409 && ["guess","bac","bingo"].includes(action)
                ? "Proposition déjà envoyée, manche terminée ou action non disponible." : "";
            if (view.phase === "vote") delay = 900;
            if (view.phase === "vote" && view.signal === false && !view.mine) {
                delay = Math.max(100, Math.min(900, view.until_signal * 1000));
            }
        } catch {
            if (active === request) {
                byId("problem").textContent = "Connexion interrompue. Nouvelle tentative en cours.";
                delay = 3000;
            }
        } finally {
            clearTimeout(timeout);
            if (active === request) {
                pending = false;
                if (delay) timer = setTimeout(() => sync(), delay);
            }
        }
    }
    if (host || captain) next.onclick = () => sync("next");
    if (host) {
        const full = byId("full");
        full.hidden = !document.fullscreenEnabled;
        full.onclick = async () => {
            try {
                if (document.fullscreenElement) await document.exitFullscreen();
                else await root.requestFullscreen();
            } catch {
                full.hidden = true;
            }
        };
        document.addEventListener("fullscreenchange", () => {
            full.textContent = document.fullscreenElement ? "Réduire" : "Plein écran";
        });
    }
    document.addEventListener("visibilitychange", () => { if (!document.hidden) sync(); });
    sync();
})();
