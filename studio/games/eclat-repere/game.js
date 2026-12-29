(function () {
  "use strict";
  const R = globalThis.EclatRules, $ = (id) => document.getElementById(id);
  const level = $("level"), board = $("board"), info = $("info"), count = $("progress"),
    bar = $("progress-bar"), start = $("start"), next = $("next"), hint = $("hint"),
    reset = $("reset"), duration = $("duration"), announce = $("announce");
  let current = 0, attempt = 0, successes = 0, errors = 0, phase = "idle",
    timer = null, hintUsed = false, cells = [];
  const model = () => R.levels[current];
  function message(text, kind = "") { info.textContent = text; info.dataset.outcome = kind; }
  function build() {
    const l = model();
    board.replaceChildren(); board.dataset.cols = String(l.cols); cells = [];
    for (let i = 0; i < R.size(l); i++) {
      const cell = document.createElement("button");
      cell.type = "button"; cell.className = "cell"; cell.dataset.index = String(i);
      cell.dataset.flash = "false"; cell.dataset.state = "idle";
      const c = R.coords(l, i);
      cell.setAttribute("aria-label", `Ligne ${c.row}, colonne ${c.col}`);
      cell.addEventListener("click", () => choose(i));
      cells.push(cell); board.append(cell);
    }
  }
  function render() {
    const l = model();
    cells.forEach((cell) => { cell.disabled = phase !== "answer"; });
    count.textContent = `${successes} / ${l.need}`;
    bar.max = l.need; bar.value = successes;
    start.disabled = phase === "flash" || phase === "answer" || phase === "won";
    start.textContent = attempt === 0 && successes === 0 ? "Montrer l'éclat" : "Nouvel éclat";
    hint.disabled = phase !== "answer" || hintUsed;
    next.hidden = phase !== "won" || current === R.levels.length - 1;
  }
  function showFlash() {
    if (phase === "flash" || phase === "answer" || phase === "won") return;
    const l = model(), target = R.targetAt(l, attempt), c = R.coords(l, target);
    phase = "flash"; hintUsed = false;
    cells.forEach((cell, i) => {
      cell.dataset.flash = String(i === target);
      cell.dataset.state = i === target ? "flash" : "idle";
    });
    // Alternative accessible : annoncer les coordonnées pendant l'éclat,
    // pour jouer sans dépendre de la perception visuelle du flash.
    message(announce.checked
      ? `Éclat ligne ${c.row}, colonne ${c.col}. Mémorise-le…`
      : "Observe l'éclat, puis mémorise sa case…");
    render();
    const ms = Number(duration.value) || 1600;
    timer = setTimeout(hideFlash, ms);
  }
  function hideFlash() {
    timer = null;
    if (phase !== "flash") return;
    phase = "answer";
    cells.forEach((cell) => { cell.dataset.flash = "false"; cell.dataset.state = "idle"; });
    message("À toi : touche la case où l'éclat a brillé.");
    render();
    if (cells[0]) cells[0].focus();
  }
  function choose(i) {
    if (phase !== "answer") return;
    const l = model();
    if (R.isCorrect(l, attempt, i)) {
      successes += 1; attempt += 1;
      cells[i].dataset.state = "found";
      if (successes >= l.need) {
        phase = "won";
        message(current === R.levels.length - 1
          ? "Nuit profonde maîtrisée : tous les éclats retrouvés !"
          : `Niveau réussi en ${successes + errors} éclats !`, "won");
        render();
        (next.hidden ? reset : next).focus();
        return;
      }
      phase = "idle";
      message(`Éclat retrouvé ! Encore ${l.need - successes} à repérer.`, "won");
      render(); start.focus();
    } else {
      errors += 1; attempt += 1; phase = "idle";
      cells[i].dataset.state = "missed";
      message("Ce n'était pas cette case. Un nouvel éclat va briller ailleurs.", "invalid");
      render(); start.focus();
    }
  }
  function load(i, focus = false) {
    if (timer !== null) { clearTimeout(timer); timer = null; }
    current = i; level.value = String(i);
    attempt = 0; successes = 0; errors = 0; phase = "idle"; hintUsed = false;
    build();
    message("Quand tu es prêt, montre l'éclat : une seule case brillera, sans répétition rapide.");
    render();
    if (focus) level.focus();
  }
  level.addEventListener("change", () => {
    const n = Number(level.value);
    if (Number.isInteger(n) && n >= 0 && n < R.levels.length) load(n);
  });
  start.addEventListener("click", showFlash);
  hint.addEventListener("click", () => {
    if (phase !== "answer" || hintUsed) return;
    hintUsed = true;
    message(`Indice : l'éclat était sur la ligne ${R.hintRow(model(), attempt)}.`);
    render();
  });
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
