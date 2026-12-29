"use strict";
(function () {
  var R = window.HomophonesAQuai;
  var levelSelect = document.getElementById("level");
  var progress = document.getElementById("progress");
  var info = document.getElementById("info");
  var questionsEl = document.getElementById("questions");
  var validateBtn = document.getElementById("validate");
  var hintBtn = document.getElementById("hint");
  var resetBtn = document.getElementById("reset");
  var state = R.createState(0);

  R.LEVELS.forEach(function (level, i) {
    var opt = document.createElement("option");
    opt.value = String(i);
    opt.textContent = (i + 1) + " · " + level.name;
    levelSelect.appendChild(opt);
  });

  function setInfo(text) { info.textContent = text; }

  function render() {
    var total = state.level.questions.length;
    progress.textContent = "Niveau " + (state.levelIndex + 1) + " sur " +
      R.LEVELS.length + " · " + R.answered(state) + "/" + total +
      " phrases remplies" +
      (state.hints ? " · " + state.hints + " indice(s)" : "");
    validateBtn.textContent = state.status === "won"
      ? (state.levelIndex + 1 < R.LEVELS.length
         ? "Niveau suivant" : "Rejouer le niveau 1")
      : "Valider mes choix";
    hintBtn.disabled = state.status === "won";
    questionsEl.textContent = "";
    state.level.questions.forEach(function (question, qi) {
      var card = document.createElement("article");
      card.className = "question";
      var result = state.lastResult;
      if (result && state.choices[qi] !== null) {
        card.className += result.wrong.indexOf(qi) >= 0
          ? " wrong" : " correct";
      }
      var sentence = document.createElement("p");
      sentence.className = "sentence";
      sentence.appendChild(document.createTextNode(question.before));
      var blank = document.createElement("span");
      blank.className = "blank";
      blank.textContent = state.choices[qi] || "…";
      blank.setAttribute("aria-label", state.choices[qi]
        ? "choix actuel : " + state.choices[qi] : "trou à remplir");
      sentence.appendChild(blank);
      sentence.appendChild(document.createTextNode(question.after));
      card.appendChild(sentence);
      var options = document.createElement("div");
      options.className = "options";
      options.setAttribute("role", "group");
      options.setAttribute("aria-label",
        "Choix pour la phrase " + (qi + 1));
      question.options.forEach(function (option) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = option;
        btn.setAttribute("aria-pressed",
          state.choices[qi] === option ? "true" : "false");
        btn.disabled = state.status === "won";
        btn.addEventListener("click", function () {
          if (R.choose(state, qi, option)) {
            setInfo("Phrase " + (qi + 1) + " : « " + option +
                    " ». Valide quand les cinq phrases sont remplies.");
            render();
            var again = questionsEl.children[qi]
              .querySelectorAll("button");
            question.options.forEach(function (o, oi) {
              if (o === option) again[oi].focus();
            });
          }
        });
        options.appendChild(btn);
      });
      card.appendChild(options);
      if (result && state.choices[qi] !== null) {
        var why = document.createElement("p");
        why.className = "why";
        why.textContent = (result.wrong.indexOf(qi) >= 0
          ? "Pas encore : " : "Juste : ") + question.why;
        card.appendChild(why);
      }
      questionsEl.appendChild(card);
    });
  }

  function startLevel(index, message) {
    state = R.createState(index);
    levelSelect.value = String(index);
    setInfo(message);
    render();
  }

  levelSelect.addEventListener("change", function () {
    startLevel(Number(levelSelect.value),
      "Niveau " + (Number(levelSelect.value) + 1) +
      " : complète les cinq phrases.");
  });
  validateBtn.addEventListener("click", function () {
    if (state.status === "won") {
      var next = state.levelIndex + 1 < R.LEVELS.length
        ? state.levelIndex + 1 : 0;
      startLevel(next, "Niveau " + (next + 1) +
        " : complète les cinq phrases.");
      return;
    }
    var result = R.validate(state);
    if (!result) return;
    if (!result.complete) {
      setInfo("Il manque " + result.missing.length +
        " phrase(s) à remplir (phrase(s) " +
        result.missing.map(function (i) { return i + 1; }).join(", ") +
        "). Tu as déjà " + result.correct + " réponse(s) juste(s).");
    } else if (result.solved) {
      setInfo("Bravo, cinq sur cinq ! " +
        (state.hints ? "Indices utilisés : " + state.hints + ". " : "") +
        (state.levelIndex + 1 < R.LEVELS.length
          ? "Lis les explications, puis passe au niveau suivant."
          : "Dernier niveau terminé : lis les explications, " +
            "puis rejoue le niveau 1 si tu veux."));
    } else {
      setInfo(result.correct + " réponse(s) juste(s) sur cinq. " +
        "Les phrases entourées en rouge sont à revoir : " +
        "lis leur explication et réessaie, sans pénalité.");
    }
    render();
  });
  hintBtn.addEventListener("click", function () {
    var qi = R.hint(state);
    if (qi < 0) {
      setInfo("Toutes les phrases sont déjà justes : valide !");
      return;
    }
    setInfo("Indice : la phrase " + (qi + 1) + " prend « " +
      state.level.questions[qi].answer + " ». " +
      state.level.questions[qi].why);
    render();
  });
  resetBtn.addEventListener("click", function () {
    state = R.reset(state);
    setInfo("Niveau recommencé : complète les cinq phrases.");
    render();
  });

  startLevel(0, "Complète les cinq phrases, puis valide tes choix.");
})();
