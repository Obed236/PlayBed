(function () {
  "use strict";
  const R = window.Sabliers;
  const $ = (id) => document.getElementById(id);
  const els = {
    round: $("round"), score: $("score"), goal: $("goal"),
    stockfill: $("stockfill"), stockNote: $("stock-note"),
    stage: $("stage"), cups: $("cups"), veil: $("veil"),
    veilNote: $("veil-note"), action: $("action"), chips: $("chips"),
    result: $("result"), info: $("info"), undo: $("undo"),
    reset: $("reset")
  };
  let state = R.start();
  let raf = 0, lastNow = 0;

  // Trois colonnes fixes : coupe, libellé, vanne. Leur taille ne
  // dépend jamais du texte affiché, la cible tactile reste en place.
  const cols = [0, 1, 2].map((i) => {
    const col = document.createElement("div");
    col.className = "cupcol";
    const cup = document.createElement("div");
    cup.className = "cup";
    const zone = document.createElement("div");
    zone.className = "zone";
    const sand = document.createElement("div");
    sand.className = "sand";
    const stream = document.createElement("div");
    stream.className = "stream";
    cup.append(zone, sand, stream);
    const label = document.createElement("p");
    label.className = "cup-label";
    const valve = document.createElement("button");
    valve.type = "button";
    valve.className = "valve";
    valve.setAttribute("aria-pressed", "false");
    valve.addEventListener("click", () => toggleValve(i));
    col.append(cup, label, valve);
    els.cups.append(col);
    return { zone, sand, stream, label, valve };
  });

  // Nombres approchés ; le statut de zone conserve la précision du moteur.
  const formatNumber = (x) => x.toString().replace(".", ",");
  const fmt = (x) => formatNumber(R.displayLevel(x));

  const zoneLabel = { below: "Trop bas", inside: "En zone", above: "Trop haut" };
  function render() {
    const previousFocus = document.activeElement;
    const r = R.ROUNDS[state.round];
    const c = state.current;
    els.round.textContent = (state.round + 1) + " / " + R.ROUNDS.length;
    els.score.textContent = state.total + " pts";
    els.stage.dataset.state = state.status;
    els.stockfill.style.width =
      Math.max(0, Math.min(100, c.stockLeft / r.stock * 100)) + "%";
    els.stockNote.textContent = "Stock : " + fmt(c.stockLeft) +
      "/" + r.stock + " · Temps : " +
      fmt(Math.max(0, r.time - c.elapsed)) + " s";
    cols.forEach((col, i) => {
      const zone = r.zones[i];
      col.zone.style.bottom = (zone[0] / R.CAPACITY * 100) + "%";
      col.zone.style.height =
        ((zone[1] - zone[0]) / R.CAPACITY * 100) + "%";
      col.sand.style.height =
        Math.min(100, c.levels[i] / R.CAPACITY * 100) + "%";
      col.stream.classList.toggle("on",
        state.status === "running" && c.open[i]);
      const position = R.zonePosition(c.levels[i], zone);
      col.label.dataset.position = position;
      col.label.textContent = "Coupe " + (i + 1) + "\n" +
        fmt(c.levels[i]) + "\n" + zone[0] + " à " + zone[1] + "\n" + zoneLabel[position];
      const verb = c.open[i] ? "Fermer" : "Ouvrir";
      col.valve.textContent = verb + "\nVanne " + (i + 1);
      col.valve.setAttribute("aria-label", verb + " la vanne " + (i + 1));
      col.valve.setAttribute("aria-pressed", String(c.open[i]));
      col.valve.disabled = state.status !== "running";
    });
    els.chips.replaceChildren(...state.results.map((x) => {
      const li = document.createElement("li");
      li.className = "chip" + (x.allIn ? " chip-good" : "");
      li.textContent = "M" + (x.round + 1) + " " + x.points + " pts";
      return li;
    }));
    els.undo.disabled = !state.results.length || state.status === "running";
    const fog = state.status === "running" &&
      R.fogOn(state.round, c.elapsed);
    els.veil.classList.toggle("on", fog);
    els.veilNote.textContent = fog
      ? "Brume : vannes visibles."
      : "Niveaux visibles.";
    if (state.status === "ready") {
      els.goal.textContent = r.name + " : zones " + r.zones.map((z) => z[0] + " à " + z[1]).join(", ") +
        ".";
      els.action.textContent = "Lancer la manche";
      els.result.dataset.state = "playing";
    } else if (state.status === "running") {
      els.goal.textContent = r.name +
        " : à deux vannes, le flux total accélère.";
      els.action.textContent = "Valider la manche";
    } else if (state.status === "between") {
      els.goal.textContent = "Manche " + (state.round + 1) +
        " terminée. La suivante change de zones et de stock.";
      els.action.textContent = "Manche suivante";
    } else if (state.status === "finished") {
      const v = R.verdict(state);
      els.goal.textContent = "Partie terminée.";
      els.action.textContent = "Rejouer";
      els.result.dataset.state = v.won ? "won" : "lost";
      els.info.textContent = (v.won
        ? "Gagné ! Les relais ont tenu malgré la brume. "
        : "La brume gagne cette fois. ") +
        "Score final : " + v.total + " / " + v.maxTotal + " points. " +
        "Meilleure manche : la " + (v.best.round + 1) + " avec " +
        v.best.points + " points.";
    }
    els.action.disabled = false;
    // Ne reprendre le focus que si le contrôle focalisé vient d'être désactivé.
    // Le navigateur peut déjà l'avoir rendu au body ; conserver le nœud d'avant.
    if (previousFocus && previousFocus.disabled &&
        (previousFocus === els.undo || cols.some((col) => col.valve === previousFocus))) {
      els.action.focus();
    }
  }

  function describe(result, reason) {
    const parts = result.levels.map((level, i) =>
      "coupe " + (i + 1) + " à " + formatNumber(level) + " (" +
      zoneLabel[result.positions[i]].toLowerCase() + ")").join(", ");
    return (reason === "empty"
      ? "Stock épuisé, la manche se termine. "
      : reason === "time"
        ? "Temps écoulé, la manche se termine. "
        : "Manche validée. ") +
      "Niveaux : " + parts + ". " +
      "Relais à deux vannes : " + fmt(result.dualTime || 0) +
      " s. " +
      (result.allIn
        ? "Les trois coupes sont dans leur zone, bonus de 100 points. "
        : "") +
      (result.penalty
        ? "Débordement de " + fmt(result.overflow) +
          ", moins " + result.penalty + " points. "
        : "") +
      "+" + result.points + " points.";
  }

  function frame(now) {
    if (state.status !== "running") return;
    const dt = Math.min(0.1, Math.max(0, (now - lastNow) / 1000));
    lastNow = now;
    if (dt > 0) {
      const out = R.tick(state, dt);
      state = out.state;
      if (out.result) {
        els.info.textContent = describe(out.result, out.reason);
        render();
        return;
      }
    }
    render();
    raf = requestAnimationFrame(frame);
  }
  function beginRound() {
    const out = R.begin(state);
    if (out.reason === "refused") return;
    state = out.state;
    els.info.textContent =
      "Ouvre deux vannes : chacune coule moins vite qu'en solo, " +
      "mais le total va plus vite et le temps presse.";
    render();
    lastNow = performance.now();
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(frame);
  }
  function toggleValve(i) {
    const out = R.toggle(state, i);
    if (out.reason === "full") {
      els.info.textContent =
        "Deux vannes sont déjà ouvertes. Ferme-en une d'abord.";
      return;
    }
    if (out.reason === "refused") return;
    state = out.state;
    render();
  }
  function press() {
    if (state.status === "ready") beginRound();
    else if (state.status === "running") {
      cancelAnimationFrame(raf);
      const out = R.finish(state);
      if (out.reason === "refused") return;
      state = out.state;
      els.info.textContent = describe(out.result, out.reason);
      render();
    } else if (state.status === "between") {
      state = R.next(state).state;
      els.info.textContent = "Manche " + (state.round + 1) +
        " : nouvelles zones, nouveau stock. Prêt quand tu veux.";
      render();
    } else if (state.status === "finished") {
      state = R.start();
      els.info.textContent = "Nouvelle partie : cinq manches en relais.";
      render();
    }
  }
  els.action.addEventListener("click", press);
  document.addEventListener("keydown", (e) => {
    if (e.repeat) return;
    if (["1", "2", "3"].includes(e.key)) {
      if (state.status === "running") toggleValve(Number(e.key) - 1);
      return;
    }
    if (e.code !== "Space") return;
    const t = e.target;
    // Un bouton ou un lien sélectionné garde son action Espace
    // native, par exemple « Retenter la manche ».
    if (t && R.isInteractiveTarget(t.tagName, t.isContentEditable))
      return;
    e.preventDefault();
    press();
  });
  els.undo.addEventListener("click", () => {
    if (state.status === "running") return;
    state = R.undo(state);
    els.info.textContent = "Manche annulée : à retenter quand tu veux.";
    render();
  });
  els.reset.addEventListener("click", () => {
    cancelAnimationFrame(raf);
    state = R.start();
    els.info.textContent = "Partie recommencée.";
    render();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && state.status === "running") {
      cancelAnimationFrame(raf);
      state = { ...state, status: "ready", current: {
        levels: [0, 0, 0], stockLeft: R.ROUNDS[state.round].stock,
        open: [false, false, false], overflow: 0, elapsed: 0,
        dualTime: 0 } };
      els.info.textContent =
        "Manche annulée : l'onglet est passé en arrière-plan. " +
        "Relance-la quand tu veux.";
      render();
    }
  });
  els.info.textContent =
    "Cinq manches : répartis le stock commun entre les trois " +
    "coupes, deux vannes au plus, le flux se partage.";
  render();
})();
