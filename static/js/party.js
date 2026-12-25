(() => {
    const byId = id => document.getElementById(id);
    const root = document.querySelector("main.party");
    const host = root.dataset.role === "host";
    const endpoint = "/party/" + root.dataset.code + "/state";
    const keys = byId("keys");
    const next = byId("next");
    let current, timer, request, pending = false, previous = "";

    let keyboard = "";
    function render(view) {
        current = view;
        const {phase, players, mine, turn, rounds, options, game} = view;
        const lobby = phase === "lobby", vote = phase === "vote", end = phase === "end";
        byId("clock").textContent = vote ? Math.ceil(view.left) + " s" : "";
        const signature = JSON.stringify({...view, left: 0});
        if (signature === previous) return;
        previous = signature;
        const sorted = players.slice().sort((a, b) => b.score - a.score);
        const title = lobby ? view.title : end ? "Résultats" : view.title + " · " + turn + " / " + rounds;
        if (byId("phase").textContent !== title) byId("phase").textContent = title;
        byId("question").textContent = view.prompt;
        byId("mission").textContent = vote ? view.secret : "";
        byId("rule").textContent = view.rule;
        byId("count").textContent = lobby ? players.length + " / 12 joueurs" :
            vote ? players.filter(p => p.ready).length + " / " + players.filter(p => !p.out).length + " votes" : "Classement";
        const nodes = sorted.map(p => {
            const row = document.createElement("li");
            if (Number.isInteger(p.avatar)) {
                const icon = byId("face-" + p.avatar).content.cloneNode(true);
                row.append(icon);
            }
            const name = document.createElement("span");
            const score = document.createElement("b");
            name.textContent = p.name + (p.me ? " (toi)" : "");
            if (vote) score.textContent = p.out ? "Éliminé" : p.ready ? "A voté" : "En jeu";
            if (!vote && !lobby) {
                name.textContent += p.number ? " · " + options[p.number - 1] + " (+" + p.gain + ")" : p.out ? " · éliminé" : " · absent";
                score.textContent = p.score + " pts";
            }
            row.append(name, score);
            return row;
        });
        byId("players").replaceChildren(...nodes);
        let message;
        if (lobby) message = host ? view.minimum + " joueurs minimum." : "Tu es dans le salon. Regarde le grand écran.";
        else if (vote) message = host ? "À vos téléphones !" : !view.can_vote ? "Tu es éliminé. Suis la fin de la partie." :
            mine ? "Choix enregistré : " + options[mine - 1] : "À toi de jouer.";
        else if (end) {
            const winners = sorted.filter(p => p.score === sorted[0].score);
            message = (winners.length > 1 ? "Ex æquo : " : "Victoire de ") + winners.map(p => p.name).join(", ");
        } else message = host ? "Les scores sont à jour." : "La prochaine manche se lance sur le grand écran.";
        if (byId("prompt").textContent !== message) byId("prompt").textContent = message;
        if (host) {
            byId("invite").hidden = !lobby;
            next.hidden = vote;
            next.disabled = players.length < view.minimum;
            next.textContent = lobby ? "Lancer la partie" : end ? "Rejouer" : "Manche suivante";
        } else {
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

    async function sync(action, number) {
        if (pending) return;
        clearTimeout(timer);
        if (request) request.abort();
        const active = request = new AbortController();
        const timeout = setTimeout(() => active.abort(), 8000);
        const options = {signal: active.signal, cache: "no-store"};
        if (action) {
            pending = true;
            options.method = "POST";
            options.headers = {"Content-Type": "application/json"};
            options.body = JSON.stringify({action, number, turn: current.turn, match: current.match});
        }
        let delay = 1500;
        try {
            const response = await fetch(endpoint, options);
            if (active !== request) return;
            if ([403, 404].includes(response.status)) {
                byId("problem").textContent = "Ce salon a expiré ou ta session est terminée.";
                byId("console").hidden = true;
                delay = 0;
                return;
            }
            if (!response.ok && response.status !== 409) throw new Error();
            const view = await response.json();
            if (active !== request) return;
            render(view);
            byId("problem").textContent = "";
            if (view.phase === "vote") delay = 900;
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
    if (host) {
        next.onclick = () => sync("next");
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
