"use strict";
(function () {
  var R = window.FuseauxRules;
  var els = {};
  ["level", "budget", "board", "info", "validate", "hint", "undo",
   "reset", "next"].forEach(function (id) {
    els[id] = document.getElementById(id);
  });
  var state = R.createState(0);

  R.LEVELS.forEach(function (level, i) {
    var opt = document.createElement("option");
    opt.value = String(i);
    opt.textContent = (i + 1) + ". " + level.name;
    els.level.appendChild(opt);
  });
  els.level.value = "0";

  function say(text) { els.info.textContent = text; }
  function level() { return R.levelAt(state.levelIndex); }

  function stepper(label, valueText, minusLabel, plusLabel,
                   onMinus, onPlus, minusDisabled, plusDisabled,
                   focusId) {
    var wrap = document.createElement("div");
    wrap.className = "stepper";
    var lab = document.createElement("span");
    lab.className = "stepper-label";
    lab.textContent = label;
    var minus = document.createElement("button");
    minus.type = "button";
    minus.textContent = "-";
    minus.setAttribute("aria-label", minusLabel);
    minus.dataset.focusId = focusId + "-minus";
    minus.disabled = !!minusDisabled;
    minus.addEventListener("click", onMinus);
    var val = document.createElement("span");
    val.className = "value";
    val.textContent = valueText;
    var plus = document.createElement("button");
    plus.type = "button";
    plus.textContent = "+";
    plus.setAttribute("aria-label", plusLabel);
    plus.dataset.focusId = focusId + "-plus";
    plus.disabled = !!plusDisabled;
    plus.addEventListener("click", onPlus);
    wrap.appendChild(lab);
    wrap.appendChild(minus);
    wrap.appendChild(val);
    wrap.appendChild(plus);
    return wrap;
  }

  function render(keepFocus) {
    var active = document.activeElement;
    var focusId = keepFocus && active && active.dataset
      ? active.dataset.focusId : null;
    var activeId = keepFocus && active && active.id
      ? active.id : null;
    var lv = level();
    var result = R.evaluate(lv, state.departure, state.layovers);
    var playing = state.status === "playing";
    els.budget.textContent = "Durée " + result.total + " h / budget " +
      result.budget + " h" + (result.budgetOk ? "" : " (dépassé)") +
      " · validations " + state.attempts + "/" + R.MAX_ATTEMPTS +
      " · escale max " + lv.layoverMax + " h";
    els.validate.disabled = !playing;
    els.hint.disabled = !playing;
    els.undo.disabled = !playing || state.history.length === 0;
    els.next.hidden = !(state.status === "won" &&
      state.levelIndex < R.LEVELS.length - 1);

    els.board.innerHTML = "";
    result.stops.forEach(function (stop, i) {
      var card = document.createElement("section");
      card.className = "stop " + (stop.ok ? "ok" : "bad");
      var title = document.createElement("h2");
      title.textContent = stop.city + " ";
      var offset = document.createElement("span");
      offset.className = "offset";
      offset.textContent = R.formatOffset(stop.offset);
      title.appendChild(offset);
      card.appendChild(title);
      var times = document.createElement("p");
      times.className = "times";
      times.textContent =
        (i === 0 ? "Départ " : "Arrivée ") +
        R.formatHour(stop.local) + " locale (" +
        R.formatHour(stop.utc) + " UTC) · fenêtre " +
        R.formatHour(stop.window[0]) + " à " +
        R.formatHour(stop.window[1] % 24) + " exclue";
      card.appendChild(times);
      var status = document.createElement("p");
      status.className = "status";
      status.textContent = stop.ok
        ? "Dans la fenêtre" : "Hors fenêtre";
      card.appendChild(status);
      if (i === 0) {
        card.appendChild(stepper(
          "Départ UTC", R.formatHour(state.departure),
          "Reculer le départ d'une heure",
          "Avancer le départ d'une heure",
          function () {
            if (R.shiftDeparture(state, -1)) {
              say("Départ reculé à " +
                  R.formatHour(state.departure) + " UTC.");
              render(true);
            }
          },
          function () {
            if (R.shiftDeparture(state, 1)) {
              say("Départ avancé à " +
                  R.formatHour(state.departure) + " UTC.");
              render(true);
            }
          },
          !playing, !playing, "departure"));
      }
      if (i > 0 && i < result.stops.length - 1) {
        (function (index) {
          card.appendChild(stepper(
            "Escale (1 à " + lv.layoverMax + " h)",
            state.layovers[index] + " h",
            "Raccourcir l'escale à " + stop.city +
              " (minimum 1 h)",
            "Allonger l'escale à " + stop.city +
              " (maximum " + lv.layoverMax + " h)",
            function () {
              if (R.setLayover(state, index,
                               state.layovers[index] - 1)) {
                say("Escale à " + stop.city + " : " +
                    state.layovers[index] + " h" +
                    (state.layovers[index] <= 1
                      ? ", minimum du niveau." : "."));
                render(true);
              }
            },
            function () {
              if (R.setLayover(state, index,
                               state.layovers[index] + 1)) {
                say("Escale à " + stop.city + " : " +
                    state.layovers[index] + " h" +
                    (state.layovers[index] >= lv.layoverMax
                      ? ", maximum du niveau (" +
                        lv.layoverMax + " h)." : "."));
                render(true);
              }
            },
            !playing || state.layovers[index] <= 1,
            !playing || state.layovers[index] >= lv.layoverMax,
            "layover-" + index));
        })(i - 1);
      }
      els.board.appendChild(card);
      if (i < result.stops.length - 1) {
        var leg = document.createElement("div");
        leg.className = "leg";
        leg.textContent = "Vol de " + lv.flights[i] + " h vers " +
          result.stops[i + 1].city;
        els.board.appendChild(leg);
      }
    });

    if (focusId) {
      /* Aux bornes, le bouton atteint devient désactivé : le
         focus passe alors au bouton opposé du même réglage,
         jamais au corps de page. */
      var wanted = [focusId];
      if (focusId.slice(-6) === "-minus")
        wanted.push(focusId.slice(0, -6) + "-plus");
      if (focusId.slice(-5) === "-plus")
        wanted.push(focusId.slice(0, -5) + "-minus");
      var target = null;
      function search(node) {
        if (!node || (target &&
            target.dataset.focusId === focusId)) return;
        if (node.dataset && !node.disabled &&
            wanted.indexOf(node.dataset.focusId) >= 0 &&
            (!target ||
             node.dataset.focusId === focusId)) {
          target = node;
          if (node.dataset.focusId === focusId) return;
        }
        var kids = node.children || [];
        for (var k = 0; k < kids.length; k++) search(kids[k]);
      }
      search(els.board);
      if (target) target.focus();
      else if (!els.validate.disabled) els.validate.focus();
      else els.info.focus();
    } else if (activeId && els[activeId] &&
               (els[activeId].disabled || els[activeId].hidden)) {
      /* Exemple : Annuler devient désactivé quand l'historique
         se vide, Suivant se masque après le clic. */
      if (!els.validate.disabled) els.validate.focus();
      else els.info.focus();
    }
  }

  function startLevel(index, announce) {
    var next = R.createState(index);
    if (!next) return;
    state = next;
    els.level.value = String(index);
    render(false);
    if (announce)
      say("Niveau " + (index + 1) + " : " + level().name + ". " +
          level().stops.length + " étapes, budget " +
          level().budget + " h, escale de 1 à " +
          level().layoverMax + " h. " +
          "Règle le départ et les escales.");
  }

  els.level.addEventListener("change", function () {
    startLevel(parseInt(els.level.value, 10), true);
  });
  els.validate.addEventListener("click", function () {
    var result = R.validate(state);
    if (!result) return;
    if (state.status === "won") {
      say("Voyage validé en " + result.total + " h. " +
          (state.levelIndex < R.LEVELS.length - 1
            ? "Niveau suivant disponible."
            : "Dernier niveau terminé, bravo."));
    } else {
      var bad = result.stops.filter(function (s) {
        return !s.ok; }).length;
      var reasons = [];
      if (bad) reasons.push(bad + (bad > 1
        ? " étapes hors fenêtre" : " étape hors fenêtre"));
      if (!result.budgetOk)
        reasons.push("budget dépassé (" + result.total + " h sur " +
                     result.budget + " h)");
      say((state.status === "lost"
            ? "Trois validations épuisées : niveau perdu. "
            : "Pas encore : ") + reasons.join(", ") + "." +
          (state.status === "lost"
            ? " Recommence le niveau pour réessayer." : ""));
    }
    render(false);
    els.info.focus();
  });
  els.hint.addEventListener("click", function () {
    var applied = R.hint(state);
    if (!applied) {
      say("Tout est déjà réglé comme la solution : valide le voyage.");
    } else if (applied.kind === "departure") {
      say("Indice : départ réglé à " + R.formatHour(applied.value) +
          " UTC.");
    } else {
      say("Indice : escale à " + applied.city + " réglée à " +
          applied.value + " h.");
    }
    render(true);
  });
  els.undo.addEventListener("click", function () {
    if (R.undo(state)) {
      say("Dernier réglage annulé.");
      render(true);
    }
  });
  els.reset.addEventListener("click", function () {
    startLevel(state.levelIndex, true);
  });
  els.next.addEventListener("click", function () {
    startLevel(state.levelIndex + 1, true);
    /* Suivant se masque : focus rendu au message du niveau. */
    els.info.focus();
  });
  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) &&
        (event.key === "z" || event.key === "Z")) {
      event.preventDefault();
      if (R.undo(state)) {
        say("Dernier réglage annulé.");
        render(true);
      }
    }
  });

  render(false);
  say("Niveau 1 : " + level().name + ". Règle le départ UTC et " +
      "l'escale (1 à " + level().layoverMax + " h) pour tomber " +
      "dans chaque fenêtre locale.");
})();
