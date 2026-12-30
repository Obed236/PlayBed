"use strict";
(function () {
  var R = window.RimesRules;
  var els = {};
  ["level", "attempts", "board", "pool", "info", "validate",
   "hint", "undo", "reset", "next"].forEach(function (id) {
    els[id] = document.getElementById(id);
  });
  var state = R.createState(0);
  var selected = -1;

  R.LEVELS.forEach(function (level, i) {
    var opt = document.createElement("option");
    opt.value = String(i);
    opt.textContent = (i + 1) + ". " + level.name;
    els.level.appendChild(opt);
  });
  els.level.value = "0";

  function say(text) { els.info.textContent = text; }
  function level() { return R.levelAt(state.levelIndex); }
  function scheme(i) { return i % 2 === 0 ? "A" : "B"; }

  function render(keepFocus) {
    var active = document.activeElement;
    var focusId = keepFocus && active && active.dataset
      ? active.dataset.focusId : null;
    var activeId = keepFocus && active && active.id
      ? active.id : null;
    var lv = level();
    var playing = state.status === "playing";
    els.attempts.textContent = "Validations " + state.attempts +
      "/" + R.MAX_ATTEMPTS + " · schéma ABAB · " +
      lv.words.length + " mots candidats";
    els.validate.disabled = !playing;
    els.hint.disabled = !playing;
    els.undo.disabled = !playing || state.history.length === 0;
    els.next.hidden = !(state.status === "won" &&
      state.levelIndex < R.LEVELS.length - 1);

    els.board.innerHTML = "";
    lv.lines.forEach(function (line, i) {
      var card = document.createElement("section");
      card.className = "verse";
      var meta = document.createElement("p");
      meta.className = "meta";
      var tag = document.createElement("span");
      tag.className = scheme(i) === "A" ? "scheme-a" : "scheme-b";
      tag.textContent = "Vers " + (i + 1) + " · rime " + scheme(i);
      meta.appendChild(tag);
      var metaRest = document.createElement("span");
      metaRest.textContent =
        " · mot de " + line.syllables +
        (line.syllables > 1 ? " syllabes" : " syllabe") +
        " · thème : " + line.theme;
      meta.appendChild(metaRest);
      card.appendChild(meta);
      var row = document.createElement("p");
      row.className = "line";
      var start = document.createElement("span");
      start.textContent = line.text;
      row.appendChild(start);
      var slot = document.createElement("button");
      slot.type = "button";
      var placed = state.placements[i];
      slot.className = "slot" + (placed >= 0 ? " filled" : "");
      slot.textContent = placed >= 0
        ? lv.words[placed].word : "à placer";
      slot.dataset.focusId = "slot-" + i;
      slot.disabled = !playing;
      slot.setAttribute("aria-label",
        "Vers " + (i + 1) + ", rime " + scheme(i) + ", mot de " +
        line.syllables + " syllabes, thème " + line.theme +
        (placed >= 0
          ? ", mot placé : " + lv.words[placed].word +
            ". Toucher pour " +
            (selected >= 0 ? "remplacer" : "retirer") + "."
          : ", vide. Toucher pour placer le mot choisi."));
      slot.addEventListener("click", function () {
        if (selected >= 0) {
          var word = lv.words[selected].word;
          if (R.place(state, i, selected)) {
            say("« " + word + " » placé au vers " + (i + 1) + ".");
            selected = -1;
            render(true);
          } else {
            say("Ce mot est déjà à cette place.");
            render(true);
          }
        } else if (state.placements[i] >= 0) {
          var removed = lv.words[state.placements[i]].word;
          if (R.remove(state, i)) {
            say("« " + removed + " » retiré du vers " +
                (i + 1) + ".");
            render(true);
          }
        } else {
          say("Choisis d'abord un mot candidat, puis ce vers.");
          render(true);
        }
      });
      row.appendChild(slot);
      card.appendChild(row);
      els.board.appendChild(card);
    });

    els.pool.innerHTML = "";
    lv.words.forEach(function (candidate, j) {
      var chip = document.createElement("button");
      chip.type = "button";
      var usedAt = state.placements.indexOf(j);
      chip.className = "chip" + (usedAt >= 0 ? " used" : "");
      chip.dataset.focusId = "chip-" + j;
      chip.disabled = !playing;
      chip.setAttribute("aria-pressed",
        selected === j ? "true" : "false");
      chip.setAttribute("aria-label",
        candidate.word + ", " + candidate.syllables +
        (candidate.syllables > 1 ? " syllabes" : " syllabe") +
        ", thèmes : " + candidate.themes.join(", ") +
        (usedAt >= 0
          ? ", placé au vers " + (usedAt + 1) : "") +
        ". Toucher pour choisir.");
      var word = document.createElement("span");
      word.className = "word";
      word.textContent = candidate.word;
      var detail = document.createElement("span");
      detail.className = "detail";
      detail.textContent = candidate.syllables +
        (candidate.syllables > 1 ? " syllabes" : " syllabe") +
        " · " + candidate.themes.join(", ") +
        (usedAt >= 0 ? " · vers " + (usedAt + 1) : "");
      chip.appendChild(word);
      chip.appendChild(detail);
      chip.addEventListener("click", function () {
        selected = selected === j ? -1 : j;
        say(selected >= 0
          ? "« " + candidate.word +
            " » choisi : touche maintenant un vers."
          : "Choix annulé.");
        render(true);
      });
      els.pool.appendChild(chip);
    });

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
    selected = -1;
    els.level.value = String(index);
    render(false);
    if (announce)
      say("Niveau " + (index + 1) + " : " + level().name +
          ". Place quatre mots : rimes ABAB, syllabes et " +
          "thèmes de chaque vers.");
  }

  els.level.addEventListener("change", function () {
    startLevel(parseInt(els.level.value, 10), true);
  });
  els.validate.addEventListener("click", function () {
    var result = R.validate(state);
    if (!result) return;
    if (!result.filled) {
      say("Quatrain incomplet : place un mot sur chaque vers. " +
          "Cette validation ne compte pas.");
    } else if (state.status === "won") {
      say("Quatrain validé, rimes croisées parfaites. " +
          (state.levelIndex < R.LEVELS.length - 1
            ? "Niveau suivant disponible."
            : "Dernier niveau terminé, bravo."));
    } else {
      var reasons = [];
      var badSyll = result.lines.filter(function (l) {
        return !l.syllableOk; }).length;
      var badTheme = result.lines.filter(function (l) {
        return !l.themeOk; }).length;
      if (!result.rhymeA)
        reasons.push("les vers 1 et 3 ne riment pas");
      if (!result.rhymeB)
        reasons.push("les vers 2 et 4 ne riment pas");
      if (result.rhymeA && result.rhymeB &&
          !result.rhymeDistinct)
        reasons.push("les deux rimes sont les mêmes");
      if (badSyll)
        reasons.push(badSyll + (badSyll > 1
          ? " vers avec un mauvais nombre de syllabes"
          : " vers avec un mauvais nombre de syllabes"));
      if (badTheme)
        reasons.push(badTheme + (badTheme > 1
          ? " vers hors thème" : " vers hors thème"));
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
    selected = -1;
    if (!applied) {
      say("Tout est déjà placé comme la solution : " +
          "valide le quatrain.");
    } else {
      say("Indice : « " + applied.word + " » placé au vers " +
          (applied.line + 1) + ".");
    }
    render(true);
  });
  els.undo.addEventListener("click", function () {
    if (R.undo(state)) {
      selected = -1;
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
        selected = -1;
        say("Dernier placement annulé.");
        render(true);
      }
    }
  });

  render(false);
  say("Niveau 1 : " + level().name + ". Choisis un mot, puis " +
      "le vers où le placer : rimes ABAB, syllabes et thèmes.");
})();
