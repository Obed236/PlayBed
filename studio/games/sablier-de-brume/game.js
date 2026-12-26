(function () {
  "use strict";
  const R = window.Sablier;
  const $ = (id) => document.getElementById(id);
  const els = {
    round: $("round"), score: $("score"), goal: $("goal"),
    stage: $("stage"), sandTop: $("sand-top"), sandBottom: $("sand-bottom"),
    stream: $("stream"), veil: $("veil"), veilNote: $("veil-note"),
    action: $("action"), chips: $("chips"), result: $("result"),
    info: $("info"), undo: $("undo"), reset: $("reset")
  };
  let state = R.start();
  let startedAt = 0, raf = 0, veiled = false;

  const fmtSec = (ms) => (ms / 1000).toFixed(2).replace(".", ",") + " s";
  const fmtErr = (ms) => (ms > 0 ? "+" : ms < 0 ? "−" : "") +
    Math.abs(ms) + " ms";
  const GRADES = { parfait: "Parfait !", excellent: "Excellent !",
    bien: "Bien visé.", proche: "Proche…", loin: "Loin de la cible." };

  function renderSand(progress) {
    // progress : fraction de la durée cible écoulée (0 → 1+).
    const p = Math.min(1, Math.max(0, progress));
    els.sandTop.style.height = ((1 - p) * 100) + "%";
    els.sandBottom.style.height = (p * 100) + "%";
  }
  function render() {
    const r = R.ROUNDS[state.round];
    els.round.textContent = (Math.min(state.round + 1, R.ROUNDS.length)) +
      " / " + R.ROUNDS.length;
    els.score.textContent = state.total + " pts";
    els.stage.dataset.state = state.status;
    els.chips.replaceChildren(...state.results.map((x) => {
      const li = document.createElement("li");
      li.className = "chip chip-" + x.grade;
      li.textContent = "M" + (x.round + 1) + " " + fmtErr(x.errorMs);
      return li;
    }));
    els.undo.disabled = !state.results.length || state.status === "running";
    if (state.status === "ready") {
      els.goal.textContent = r.name + " — cible : " + fmtSec(r.targetMs) +
        ". Le voile tombe à " + fmtSec(R.veilMs(state.round)) + ".";
      els.action.textContent = "Lancer le sablier";
      els.action.disabled = false;
      els.veil.classList.remove("on");
      els.veilNote.textContent = "";
      renderSand(0);
      els.result.dataset.state = "playing";
    } else if (state.status === "running") {
      els.goal.textContent = "Cible : " + fmtSec(r.targetMs) +
        " — arrête au bon moment !";
      els.action.textContent = "Arrêter !";
      els.action.disabled = false;
    } else if (state.status === "between") {
      els.action.textContent = "Manche suivante";
      els.action.disabled = false;
    } else if (state.status === "finished") {
      const v = R.verdict(state);
      els.goal.textContent = "Partie terminée.";
      els.action.textContent = "Rejouer";
      els.action.disabled = false;
      els.result.dataset.state = v.won ? "won" : "lost";
      const last = state.results[state.results.length - 1];
      els.info.textContent = "Dernière manche : écart " +
        fmtErr(last.errorMs) + ", +" + last.points + " points. " + (v.won
        ? "Gagné ! Ton sens du temps perce la brume. "
        : "La brume gagne cette fois. ") +
        "Score final : " + v.total + " / " + v.maxTotal + " points. " +
        "Meilleure manche : la " + (v.best.round + 1) + " à " +
        fmtErr(v.best.errorMs) + " de la cible.";
    }
  }
  function tick(now) {
    if (state.status !== "running") return;
    const elapsed = now - startedAt;
    const r = R.ROUNDS[state.round];
    if (!veiled && elapsed >= R.veilMs(state.round)) {
      veiled = true;
      els.veil.classList.add("on");
      els.veilNote.textContent = "La brume voile le sablier… à l'instinct !";
    }
    if (!veiled) renderSand(elapsed / r.targetMs);
    if (elapsed >= R.maxMs(state.round)) { stopRound(elapsed); return; }
    raf = requestAnimationFrame(tick);
  }
  function beginRound() {
    const out = R.begin(state);
    if (out.reason === "refused") return;
    state = out.state;
    veiled = false;
    els.veil.classList.remove("on");
    els.veilNote.textContent = "";
    els.info.textContent = "Le sable coule…";
    render();
    startedAt = performance.now();
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(tick);
  }
  function stopRound(elapsed) {
    cancelAnimationFrame(raf);
    const out = R.stop(state, elapsed);
    if (out.reason === "refused") return;
    state = out.state;
    const x = out.result;
    els.veil.classList.remove("on");
    els.veilNote.textContent = "";
    renderSand(x.measuredMs / x.targetMs);
    els.info.textContent = (x.timedOut
      ? "Temps écoulé, le sablier s'arrête d'office. "
      : GRADES[x.grade] + " ") +
      "Tu as arrêté à " + fmtSec(x.measuredMs) + " pour une cible de " +
      fmtSec(x.targetMs) + " : écart " + fmtErr(x.errorMs) +
      ", +" + x.points + " points.";
    render();
    if (state.status === "finished") render(); // verdict dans info
  }
  function press() {
    if (state.status === "ready") beginRound();
    else if (state.status === "running") {
      const elapsed = performance.now() - startedAt;
      if (elapsed < 250) return; // anti double-déclenchement
      stopRound(elapsed);
    } else if (state.status === "between") {
      state = R.next(state).state;
      els.info.textContent = "Prêt pour la manche " + (state.round + 1) + " ?";
      render();
    } else if (state.status === "finished") {
      state = R.start();
      els.info.textContent = "Nouvelle partie : huit manches dans la brume.";
      render();
    }
  }
  els.action.addEventListener("click", press);
  document.addEventListener("keydown", (e) => {
    if (e.code !== "Space" || e.repeat) return;
    const t = e.target;
    if (t && (t.tagName === "SELECT" || t.tagName === "SUMMARY" ||
              t.tagName === "INPUT" || t.tagName === "TEXTAREA")) return;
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
      state = { ...state, status: "ready" };
      els.info.textContent =
        "Manche annulée : l'onglet est passé en arrière-plan. Relance-la.";
      render();
    }
  });
  els.info.textContent =
    "Huit manches : lance le sablier, puis arrête-le à l'instinct " +
    "quand la durée cible te semble écoulée.";
  render();
})();
