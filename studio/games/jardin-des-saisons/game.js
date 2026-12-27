(function () {
  "use strict";
  const R = window.JardinSaisons;
  const $ = id => document.getElementById(id);
  const select = $("level"), calendarEl = $("calendar"),
        speciesEl = $("species"), info = $("info"),
        result = $("result"), left = $("left"), goal = $("goal"),
        recovery = $("recovery"), next = $("next");
  R.levels.forEach((level, i) => {
    const o = document.createElement("option");
    o.value = i;
    o.textContent = (i + 1) + ". " + level.name;
    select.appendChild(o);
  });
  let state = R.start(0), selected = null, hinted = null;
  function say(msg) { info.textContent = msg; }
  function speciesKeys() { return Object.keys(R.levels[state.index].seeds); }
  function render() {
    const level = R.levels[state.index];
    const active = document.activeElement;
    const focusCell = active && active.classList.contains("cell")
      ? { bed: active.dataset.bed, week: active.dataset.week } : null;
    const focusSeed = active && active.classList.contains("seed")
      ? active.dataset.species : null;
    const focusId = active && active.id ? active.id : null;
    select.value = state.index;
    left.textContent = Math.max(0, R.MAX_CHECKS - state.checks);
    recovery.textContent = state.recoveryUsed
      ? "récup. utilisée" : "récup. dispo";
    const demands = Object.entries(level.requests)
      .map(([w, n]) => n + " fleur(s) semaine " + (Number(w) + 1))
      .join(", ");
    goal.textContent = level.name + " : " + level.beds +
      " parterres, " + level.weeks + " semaines, eau " +
      R.usedWater(state) + "/" + level.water +
      ". Demandes : " + demands + ".";
    result.dataset.state = state.status;
    // Slot « Suivant » réservé en permanence : jamais masqué, donc
    // la carte ne se déplace pas à la victoire ; il n'est actif
    // qu'après une victoire avec un niveau suivant.
    next.hidden = false;
    next.disabled = !(state.status === "won" &&
                      state.index + 1 < R.levels.length);
    if (!selected || !speciesKeys().includes(selected))
      selected = speciesKeys()[0];
    speciesEl.innerHTML = "";
    speciesKeys().forEach((key, i) => {
      const sp = R.SPECIES[key];
      const rest = level.seeds[key] - R.usedSeeds(state, key);
      const b = document.createElement("button");
      b.type = "button";
      b.className = "seed" + (key === selected ? " chosen" : "");
      b.dataset.species = key;
      b.disabled = state.status !== "playing" || rest <= 0;
      b.setAttribute("aria-pressed", key === selected ? "true" : "false");
      b.setAttribute("aria-label", sp.name + ", croissance " + sp.growth +
        " semaine(s), floraison " + sp.bloom + " semaine(s), lumière " +
        sp.light[0] + " à " + sp.light[1] + ", eau " + sp.water +
        ", graines restantes " + rest);
      b.innerHTML = "";
      const title = document.createElement("strong");
      title.textContent = (i + 1) + ". " + sp.name + " ×" + rest;
      const detail = document.createElement("span");
      detail.textContent = "pousse " + sp.growth + " · fl. " +
        sp.bloom + " · L" + sp.light[0] + "-" + sp.light[1] +
        " · eau " + sp.water;
      b.append(title, detail);
      b.addEventListener("click", () => {
        selected = key;
        say(sp.name + " choisie : touche un parterre à la semaine " +
            "de plantation.");
        render();
      });
      speciesEl.appendChild(b);
    });
    const counts = R.bloomsPerWeek(state);
    calendarEl.style.gridTemplateColumns =
      "52px repeat(" + level.beds + ", minmax(44px, 1fr))";
    calendarEl.innerHTML = "";
    const head = document.createElement("div");
    head.className = "week-head";
    head.textContent = "Sem.";
    calendarEl.appendChild(head);
    for (let bed = 0; bed < level.beds; bed++) {
      const h = document.createElement("div");
      h.className = "week-head";
      h.textContent = "P" + (bed + 1);
      calendarEl.appendChild(h);
    }
    for (let week = 0; week < level.weeks; week++) {
      const label = document.createElement("div");
      label.className = "week-label";
      const need = level.requests[week];
      const main = document.createElement("span");
      main.textContent = "S" + (week + 1) + " L" + level.light[week];
      label.appendChild(main);
      if (need) {
        const sub = document.createElement("span");
        sub.className = "need";
        sub.textContent = "fl. " + counts[week] + "/" + need;
        label.appendChild(sub);
      }
      calendarEl.appendChild(label);
      for (let bed = 0; bed < level.beds; bed++) {
        const p = R.plantingAt(state, bed, week);
        const b = document.createElement("button");
        b.type = "button";
        b.dataset.bed = bed; b.dataset.week = week;
        let cls = "cell", text = "·", desc = "parterre libre";
        if (p) {
          const sp = R.SPECIES[p.species];
          const span = R.bloomSpan(p.species, p.start);
          const blooming = week >= span[0] && week <= span[1];
          cls += blooming ? " bloom" : " growing";
          text = sp.short + (blooming ? " ●" : " ○");
          desc = sp.name + (blooming ? " en fleur" : " en croissance") +
            ", plantée semaine " + (p.start + 1) +
            ", floraison semaines " + (span[0] + 1) + " à " +
            (span[1] + 1) + ". Toucher pour retirer";
          b.style.setProperty("--plant", sp.color);
        }
        if (hinted && hinted.bed === bed && hinted.start === week)
          cls += " hinted";
        b.className = cls;
        b.textContent = text;
        b.disabled = state.status !== "playing";
        b.setAttribute("aria-label", "Semaine " + (week + 1) +
          ", lumière " + level.light[week] + ", parterre " + (bed + 1) +
          " : " + desc);
        b.addEventListener("click", () => {
          if (p) act(R.removeAt(state, bed, week));
          else act(R.plant(state, selected, bed, week));
        });
        calendarEl.appendChild(b);
      }
    }
    $("check").disabled = state.status !== "playing";
    $("hint").disabled = state.status !== "playing";
    $("undo").disabled = !R.canUndo(state);
    // Focus : restauré s'il vise encore un contrôle autorisé ;
    // sinon (terminal, défaite, contrôle devenu inactif) déplacé
    // vers un contrôle autorisé visible, jamais perdu sur body.
    // Le select de niveau reste autorisé : on n'y touche pas.
    const hadBoardFocus = Boolean(focusCell || focusSeed ||
      (focusId && ["check", "hint", "undo", "reset", "next"]
        .includes(focusId)));
    let restored = false;
    if (focusSeed) {
      const el = speciesEl.querySelector(
        '.seed[data-species="' + focusSeed + '"]');
      if (el && !el.disabled) {
        el.focus({ preventScroll: true }); restored = true;
      }
    } else if (focusId && ["check", "hint", "undo", "reset", "next"]
                 .includes(focusId)) {
      const el = $(focusId);
      if (el && !el.disabled && !el.hidden) {
        el.focus({ preventScroll: true }); restored = true;
      }
    }
    if (focusCell) {
      const el = calendarEl.querySelector(
        '.cell[data-bed="' + focusCell.bed +
        '"][data-week="' + focusCell.week + '"]');
      if (el && !el.disabled) {
        el.focus({ preventScroll: true }); restored = true;
      } else restored = false;
    }
    if (hadBoardFocus && !restored) {
      const fallback = state.status === "won" && !next.disabled
        ? next
        : state.status === "lost" && R.canUndo(state)
          ? $("undo")
          : state.status === "playing" ? $("check") : $("reset");
      fallback.focus({ preventScroll: true });
    }
  }
  const REFUSALS = {
    light: "Refusé : la lumière des semaines de floraison sort de la fenêtre de cette graine.",
    seed: "Refusé : plus de graines de cette espèce.",
    water: "Refusé : pas assez d'eau restante.",
    overlap: "Refusé : ce parterre est déjà occupé sur cette période.",
    calendar: "Refusé : la floraison dépasserait la fin du calendrier.",
    species: "Refusé : graine indisponible dans ce niveau.",
    bed: "Refusé : parterre inconnu.",
    finished: "Le niveau est terminé : recommence ou passe au suivant."
  };
  function act(out) {
    if (out.reason === "refused") {
      say(REFUSALS[out.why] || "Coup refusé.");
      return;
    }
    state = out.state; hinted = null;
    if (out.reason === "won")
      say("Toutes les demandes sont satisfaites : le jardin fleurit " +
          "aux bonnes semaines. Bravo !");
    else if (out.reason === "lost" && R.canUndo(state))
      say("Trois validations ratées : niveau perdu. Une seule " +
          "récupération par niveau : annule un coup pour rouvrir " +
          "avec une validation restante, ou recommence.");
    else if (out.reason === "lost")
      say(state.recoveryUsed
        ? "Trois validations ratées : défaite définitive, la " +
          "récupération unique est déjà utilisée. Recommence " +
          "pour retenter."
        : "Trois validations ratées : défaite définitive, aucun " +
          "coup à annuler. Recommence pour retenter.");
    else if (out.reason === "wrong")
      say("Pas encore : une demande n'est pas satisfaite. Il reste " +
          (R.MAX_CHECKS - state.checks) + " validation(s).");
    else if (out.reason === "removed") say("Plante retirée.");
    else say("Plantation enregistrée.");
    render();
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value)); hinted = null; selected = null;
    say("Nouveau niveau : " + R.levels[state.index].name + ".");
    render();
  });
  $("check").addEventListener("click", () => {
    if (state.status !== "playing") return;
    act(R.check(state));
  });
  $("hint").addEventListener("click", () => {
    if (state.status !== "playing") return;
    const h = R.hint(state);
    if (!h) { say("Aucun indice à donner."); return; }
    if (h.type === "validate") {
      say("Indice : toutes les demandes sont satisfaites, valide le jardin.");
      return;
    }
    if (h.type === "remove") {
      say("Indice : ce plan ne peut pas aboutir, retire la " +
          R.SPECIES[h.species].name + " du parterre " + (h.bed + 1) +
          " plantée semaine " + (h.start + 1) + ".");
      return;
    }
    hinted = h; selected = h.species;
    say("Indice : plante " + R.SPECIES[h.species].name +
        " au parterre " + (h.bed + 1) + " en semaine " + (h.start + 1) +
        " (case entourée en jaune).");
    render();
  });
  function doUndo() {
    if (!R.canUndo(state)) {
      // Terminal (victoire, défaite définitive) : ne rien dire,
      // ne pas écraser l'annonce. En partie sans historique,
      // réponse honnête.
      if (state.status === "playing") say("Rien à annuler.");
      return;
    }
    const recovering = state.status === "lost";
    state = R.undo(state); hinted = null;
    say(recovering
      ? "Récupération unique utilisée : dernier coup annulé, " +
        "une validation restante. Un nouvel échec sera définitif."
      : "Dernier coup annulé.");
    render();
  }
  $("undo").addEventListener("click", doUndo);
  $("reset").addEventListener("click", () => {
    state = R.start(state.index); hinted = null;
    say("Niveau recommencé : parterres vides."); render();
  });
  next.addEventListener("click", () => {
    state = R.start(state.index + 1); hinted = null; selected = null;
    say("Niveau suivant : " + R.levels[state.index].name + ".");
    render();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault(); doUndo(); return;
    }
    if (/^[1-6]$/.test(e.key)) {
      // Hors partie (défaite, victoire) : touche sans effet,
      // l'annonce terminale n'est pas écrasée.
      if (state.status !== "playing") return;
      if (document.activeElement &&
          document.activeElement.tagName === "SELECT") return;
      const keys = speciesKeys(), i = Number(e.key) - 1;
      if (keys[i]) {
        selected = keys[i];
        say(R.SPECIES[selected].name + " choisie.");
        render();
      }
      return;
    }
    const cell = document.activeElement;
    if (!cell || !cell.classList.contains("cell")) return;
    const bed = Number(cell.dataset.bed), week = Number(cell.dataset.week);
    const level = R.levels[state.index];
    let nb = bed, nw = week;
    if (e.key === "ArrowLeft") nb = Math.max(0, bed - 1);
    else if (e.key === "ArrowRight") nb = Math.min(level.beds - 1, bed + 1);
    else if (e.key === "ArrowUp") nw = Math.max(0, week - 1);
    else if (e.key === "ArrowDown") nw = Math.min(level.weeks - 1, week + 1);
    else return;
    e.preventDefault();
    const el = calendarEl.querySelector(
      '.cell[data-bed="' + nb + '"][data-week="' + nw + '"]');
    if (el) el.focus();
  });
  say("Choisis une graine, puis plante-la au bon parterre et à la " +
      "bonne semaine pour fleurir quand les demandes l'exigent.");
  render();
})();
