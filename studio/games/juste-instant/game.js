(function () {
  "use strict";
  const R = globalThis.JusteInstantRules, $ = (id) => document.getElementById(id);
  const level = $("level"), info = $("info"), count = $("progress"), bar = $("progress-bar"),
    start = $("start"), next = $("next"), pause = $("pause"), reset = $("reset"),
    speed = $("speed"), zoneEl = $("zone"), cursor = $("cursor"), track = $("track");
  let current = 0, attempt = 0, successes = 0, errors = 0, phase = "idle",
    raf = null, startedAt = 0, offset = 0, position = 0,
    currentPeriod = Number(speed.value) || 2600;
  const model = () => R.levels[current];
  const elapsedNow = () => phase === "running" ? offset + (performance.now() - startedAt) : offset;
  function syncPosition() {
    const elapsed = elapsedNow();
    position = R.positionAt(elapsed, currentPeriod);
    return R.directionAt(elapsed, currentPeriod);
  }
  // Changement de vitesse sans saut : on conserve la fraction de cycle
  // parcourue (position et sens inchangés), seule la cadence change.
  function applySpeedChange() {
    const nextPeriod = Number(speed.value) || 2600;
    if (nextPeriod === currentPeriod) return;
    if (phase === "running" || phase === "paused") {
      const fraction = R.phaseAt(elapsedNow(), currentPeriod);
      offset = fraction * nextPeriod;
      if (phase === "running") startedAt = performance.now();
    }
    currentPeriod = nextPeriod;
    syncPosition();
    draw();
  }
  function message(text, kind = "") { info.textContent = text; info.dataset.outcome = kind; }
  function draw() {
    const z = R.zone(model(), attempt);
    zoneEl.style.left = `${z.from}%`;
    zoneEl.style.width = `${z.to - z.from}%`;
    cursor.style.left = `${position}%`;
    track.dataset.position = String(Math.round(position));
    track.setAttribute("aria-label",
      `Curseur à ${Math.round(position)} sur 100, zone cible de ${Math.round(z.from)} à ${Math.round(z.to)}`);
  }
  function render() {
    const l = model();
    count.textContent = `${successes} / ${l.need}`;
    bar.max = l.need; bar.value = successes;
    start.textContent = phase === "running" ? "Arrêter !" : "Lancer le curseur";
    start.disabled = phase === "won" || phase === "paused";
    pause.disabled = phase !== "running" && phase !== "paused";
    pause.textContent = phase === "paused" ? "Reprendre" : "Pause";
    next.hidden = phase !== "won" || current === R.levels.length - 1;
    draw();
  }
  function tick(now) {
    if (phase !== "running") return;
    position = R.positionAt(offset + (now - startedAt), currentPeriod);
    draw();
    raf = requestAnimationFrame(tick);
  }
  function launch() {
    phase = "running"; offset = 0; position = 0;
    startedAt = performance.now();
    message("Le curseur oscille : arrête-le dans la zone dorée !");
    render(); start.focus();
    raf = requestAnimationFrame(tick);
  }
  function stop() {
    if (raf !== null) { cancelAnimationFrame(raf); raf = null; }
    const direction = syncPosition();
    const l = model(), verdict = R.verdict(l, attempt, position, direction);
    attempt += 1;
    if (verdict === "parfait" || verdict === "dans-la-zone") {
      successes += 1;
      if (successes >= l.need) {
        phase = "won";
        message(current === R.levels.length - 1
          ? "Instant parfait maîtrisé : tous les niveaux validés !"
          : `Niveau réussi en ${successes + errors} arrêts !`, "won");
        render();
        (next.hidden ? reset : next).focus();
        return;
      }
      phase = "idle";
      message(verdict === "parfait"
        ? `Arrêt parfait, près du centre ! Encore ${l.need - successes}.`
        : `Dans la zone ! Encore ${l.need - successes} ${l.need - successes > 1 ? "arrêts justes" : "arrêt juste"}.`, "won");
      render(); start.focus();
    } else {
      errors += 1; phase = "idle";
      message(verdict === "trop-tot"
        ? "Trop tôt : le curseur n'avait pas encore atteint la zone."
        : "Trop tard : le curseur avait déjà dépassé la zone.", "invalid");
      render(); start.focus();
    }
  }
  function togglePause() {
    if (phase === "running") {
      offset += performance.now() - startedAt;
      phase = "paused";
      syncPosition(); // fige la position réelle à l'instant de la pause, même sans frame RAF
      if (raf !== null) { cancelAnimationFrame(raf); raf = null; }
      message("Pause : le curseur est figé. Reprends quand tu veux.");
      render(); pause.focus();
    } else if (phase === "paused") {
      phase = "running";
      startedAt = performance.now();
      message("Le curseur repart : arrête-le dans la zone dorée !");
      render(); start.focus();
      raf = requestAnimationFrame(tick);
    }
  }
  function load(i, focus = false) {
    if (raf !== null) { cancelAnimationFrame(raf); raf = null; }
    current = i; level.value = String(i);
    attempt = 0; successes = 0; errors = 0; phase = "idle"; offset = 0; position = 0;
    message("Lance le curseur, puis arrête-le dans la zone dorée. Vitesse réglable, pause à tout moment.");
    render();
    if (focus) level.focus();
  }
  level.addEventListener("change", () => {
    const n = Number(level.value);
    if (Number.isInteger(n) && n >= 0 && n < R.levels.length) load(n);
  });
  start.addEventListener("click", () => {
    if (phase === "running") stop();
    else if (phase === "idle") launch();
  });
  pause.addEventListener("click", togglePause);
  speed.addEventListener("change", applySpeedChange);
  next.addEventListener("click", () => {
    if (phase === "won" && current < R.levels.length - 1) load(current + 1, true);
  });
  reset.addEventListener("click", () => load(current, true));
  R.levels.forEach((l, i) => {
    const opt = document.createElement("option");
    opt.textContent = `${i + 1}. ${l.title}`; opt.value = String(i);
    level.append(opt);
  });
  load(0);
})();
