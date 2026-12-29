"use strict";
(function () {
  var R = window.CheminRules;
  var els = {};
  ["level", "progress", "board", "pool", "info", "validate",
   "hint", "undo", "reset", "next"].forEach(function (id) {
    els[id] = document.getElementById(id);
  });
  var state = R.createState(0);
  var selected = R.nextSuggested(state);

  R.LEVELS.forEach(function (level, i) {
    var opt = document.createElement("option");
    opt.value = String(i);
    opt.textContent = (i + 1) + ". " + level.name +
      " (" + level.rows + "×" + level.cols + ")";
    els.level.appendChild(opt);
  });
  els.level.value = "0";

  function say(text) { els.info.textContent = text; }
  function level() { return R.levelAt(state.levelIndex); }
  function cellName(lv, cell) {
    return "ligne " + (R.rowOf(lv, cell) + 1) +
      ", colonne " + (R.colOf(lv, cell) + 1);
  }

  function render(keepFocus) {
    var active = document.activeElement;
    var focusId = keepFocus && active && active.dataset
      ? active.dataset.focusId : null;
    var activeId = keepFocus && active && active.id
      ? active.id : null;
    var lv = level();
    var playing = state.status === "playing";
    var result = R.evaluate(lv, state.grid);
    var conflictValues = {};
    result.conflicts.forEach(function (pair) {
      conflictValues[pair[0]] = pair[1];
      conflictValues[pair[1]] = pair[0];
    });
    els.progress.textContent = result.filled + "/" + result.total +
      " nombres placés · grille " + lv.rows + "×" + lv.cols +
      (result.conflicts.length
        ? " · " + result.conflicts.length +
          (result.conflicts.length > 1 ? " conflits" : " conflit")
        : " · aucun conflit");
    els.validate.disabled = !playing;
    els.hint.disabled = !playing;
    els.undo.disabled = !playing || state.history.length === 0;
    els.next.hidden = !(state.status === "won" &&
      state.levelIndex < R.LEVELS.length - 1);

    /* Cases voisines du prédécesseur et du successeur du
       nombre choisi : cibles d'adjacence suggérées. */
    var targets = {};
    if (playing && selected > 0) {
      [selected - 1, selected + 1].forEach(function (v) {
        if (v < 1 || v > result.total) return;
        var at = state.grid.indexOf(v);
        if (at < 0) return;
        for (var cell = 0; cell < result.total; cell++)
          if (!state.grid[cell] && R.adjacent(lv, at, cell))
            targets[cell] = v;
      });
    }

    els.board.className = "board cols-" + lv.cols;
    els.board.innerHTML = "";
    state.grid.forEach(function (value, cell) {
      var btn = document.createElement("button");
      btn.type = "button";
      var clue = R.isClue(lv, cell);
      var conflict = value > 0 &&
        conflictValues[value] !== undefined;
      btn.className = "cell" +
        (clue ? " clue" : value ? " filled" : "") +
        (conflict ? " conflict" : "") +
        (targets[cell] ? " target" : "");
      btn.textContent = value ? String(value) : "";
      btn.dataset.focusId = "cell-" + cell;
      btn.disabled = !playing;
      var label = "Case " + cellName(lv, cell);
      if (clue) {
        label += ", indice fixe : " + value +
          ". Non modifiable.";
      } else if (value) {
        label += ", nombre placé : " + value +
          (conflict
            ? ", en conflit avec " + conflictValues[value] +
              " qui n'est pas voisin"
            : "") + ". Toucher pour retirer.";
      } else {
        label += ", vide" +
          (targets[cell]
            ? ", voisine de " + targets[cell] : "") +
          (selected > 0
            ? ". Toucher pour placer " + selected + "."
            : ". Choisis d'abord un nombre.");
      }
      btn.setAttribute("aria-label", label);
      btn.addEventListener("click", function () {
        if (clue) {
          say("Indice fixe : le " + value + " (" +
              cellName(lv, cell) + ") ne peut pas bouger.");
          render(true);
        } else if (value) {
          if (R.remove(state, cell)) {
            selected = value;
            say(value + " retiré (" + cellName(lv, cell) +
                "). Il est choisi : touche une case libre " +
                "pour le replacer.");
            render(true);
          }
        } else if (selected > 0) {
          var placed = selected;
          if (R.place(state, cell, placed)) {
            selected = R.nextSuggested(state);
            var after = R.evaluate(lv, state.grid);
            say(placed + " placé (" + cellName(lv, cell) + ")." +
                (after.conflicts.length
                  ? " Attention : " + after.conflicts.map(
                      function (pair) {
                        return pair[0] + " et " + pair[1] +
                          " ne sont pas voisins";
                      }).join(" ; ") + "."
                  : "") +
                (selected > 0
                  ? " Nombre suggéré : " + selected + "."
                  : " Grille complète : valide le chemin."));
            render(true);
          }
        } else {
          say("Choisis d'abord un nombre dans la réserve, " +
              "puis cette case.");
          render(true);
        }
      });
      btn.addEventListener("keydown", function (event) {
        var dr = 0, dc = 0;
        if (event.key === "ArrowUp") dr = -1;
        else if (event.key === "ArrowDown") dr = 1;
        else if (event.key === "ArrowLeft") dc = -1;
        else if (event.key === "ArrowRight") dc = 1;
        else return;
        event.preventDefault();
        var r = R.rowOf(lv, cell) + dr;
        var c = R.colOf(lv, cell) + dc;
        if (r < 0 || r >= lv.rows || c < 0 || c >= lv.cols)
          return;
        var targetId = "cell-" + (r * lv.cols + c);
        var kids = els.board.children || [];
        for (var k = 0; k < kids.length; k++)
          if (kids[k].dataset &&
              kids[k].dataset.focusId === targetId) {
            kids[k].focus();
            return;
          }
      });
      els.board.appendChild(btn);
    });

    els.pool.innerHTML = "";
    for (var v = 1; v <= result.total; v++) {
      (function (value) {
        var chip = document.createElement("button");
        chip.type = "button";
        var clueAt = lv.clues.indexOf(value);
        var usedAt = state.grid.indexOf(value);
        chip.className = "chip" +
          (clueAt >= 0 ? " clue-chip"
            : usedAt >= 0 ? " used" : "");
        chip.dataset.focusId = "chip-" + value;
        chip.disabled = !playing || clueAt >= 0;
        chip.setAttribute("aria-pressed",
          selected === value ? "true" : "false");
        chip.setAttribute("aria-label",
          "Nombre " + value +
          (clueAt >= 0
            ? ", indice fixe en " + cellName(lv, clueAt)
            : usedAt >= 0
              ? ", placé en " + cellName(lv, usedAt) +
                ". Toucher pour le choisir et le déplacer"
              : ". Toucher pour choisir") + ".");
        var num = document.createElement("span");
        num.textContent = String(value);
        var detail = document.createElement("span");
        detail.className = "detail";
        detail.textContent = clueAt >= 0 ? "indice"
          : usedAt >= 0 ? "placé" : "à placer";
        chip.appendChild(num);
        chip.appendChild(detail);
        chip.addEventListener("click", function () {
          selected = selected === value ? 0 : value;
          say(selected > 0
            ? value + " choisi : touche une case libre" +
              (usedAt >= 0 ? " pour le déplacer." : ".")
            : "Choix annulé.");
          render(true);
        });
        els.pool.appendChild(chip);
      })(v);
    }

    if (focusId) {
      var target = null;
      function search(node) {
        if (!node || target) return;
        if (node.dataset && !node.disabled &&
            node.dataset.focusId === focusId) {
          target = node; return;
        }
        var kids = node.children || [];
        for (var k = 0; k < kids.length; k++) search(kids[k]);
      }
      search(els.board);
      search(els.pool);
      if (target) target.focus();
      else if (!els.validate.disabled) els.validate.focus();
      else els.info.focus();
    } else if (activeId && els[activeId] &&
               (els[activeId].disabled || els[activeId].hidden)) {
      if (!els.validate.disabled) els.validate.focus();
      else els.info.focus();
    }
  }

  function startLevel(index, announce) {
    var next = R.createState(index);
    if (!next) return;
    state = next;
    selected = R.nextSuggested(state);
    els.level.value = String(index);
    render(false);
    if (announce)
      say("Niveau " + (index + 1) + " : " + level().name +
          ". Complète la grille de 1 à " +
          R.size(level()) + " : chaque nombre touche le " +
          "suivant, même en diagonale. Nombre suggéré : " +
          selected + ".");
  }

  els.level.addEventListener("change", function () {
    startLevel(parseInt(els.level.value, 10), true);
  });
  els.validate.addEventListener("click", function () {
    var result = R.validate(state);
    if (!result) return;
    if (!result.complete) {
      say("Chemin incomplet : " + result.filled + "/" +
          result.total + " nombres placés, il en manque " +
          (result.total - result.filled) +
          ". Validation libre : aucun essai consommé.");
    } else if (state.status === "won") {
      say("Chemin validé, de 1 à " + result.total +
          " sans rupture. " +
          (state.levelIndex < R.LEVELS.length - 1
            ? "Niveau suivant disponible."
            : "Dernier niveau terminé, bravo."));
    } else {
      say("Pas encore : " + result.conflicts.map(function (pair) {
            return pair[0] + " et " + pair[1] +
              " ne sont pas voisins";
          }).join(" ; ") +
          ". Corrige les cases en rouge, validation libre.");
    }
    render(false);
    els.info.focus();
  });
  els.hint.addEventListener("click", function () {
    var applied = R.hint(state);
    if (!applied) {
      say("Tout est déjà placé comme la solution : " +
          "valide le chemin.");
    } else {
      selected = R.nextSuggested(state);
      say("Indice : " + applied.value + " placé en " +
          cellName(level(), applied.cell) + ".");
    }
    render(true);
  });
  els.undo.addEventListener("click", function () {
    if (R.undo(state)) {
      selected = R.nextSuggested(state);
      say("Dernier placement annulé.");
      render(true);
    }
  });
  els.reset.addEventListener("click", function () {
    startLevel(state.levelIndex, true);
  });
  els.next.addEventListener("click", function () {
    startLevel(state.levelIndex + 1, true);
    els.info.focus();
  });
  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) &&
        (event.key === "z" || event.key === "Z")) {
      event.preventDefault();
      if (R.undo(state)) {
        selected = R.nextSuggested(state);
        say("Dernier placement annulé.");
        render(true);
      }
    }
  });

  render(false);
  say("Niveau 1 : " + level().name + ". Choisis un nombre, " +
      "puis une case libre : chaque nombre touche le suivant, " +
      "même en diagonale. Nombre suggéré : " + selected + ".");
})();
