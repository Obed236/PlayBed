"use strict";
/* Homophones a quai : choisir la seule orthographe qui
   convient au contexte. Six niveaux originaux de cinq
   phrases, validation libre, explication de chaque choix. */
(function (root) {
  function q(before, after, options, answer, why) {
    return { before: before, after: after, options: options,
             answer: answer, why: why };
  }
  var LEVELS = [
    { name: "Premiers quais", questions: [
      q("Il ", " mangé avant le départ.", ["a", "à"], "a",
        "« a » est le verbe avoir : on peut dire « il avait mangé »."),
      q("Elle va ", " la gare à pied.", ["a", "à"], "à",
        "« à » est une préposition qui indique le lieu."),
      q("Le train ", " rapide ce matin.", ["et", "est"], "est",
        "« est » est le verbe être : on peut dire « il était rapide »."),
      q("Paul ", " Marie attendent sur le quai.", ["et", "est"], "et",
        "« et » relie deux noms, comme « puis »."),
      q("Ils ", " contents de partir.", ["son", "sont"], "sont",
        "« sont » est le verbe être au pluriel : « ils étaient contents ».") ] },
    { name: "Ce, se et ses", questions: [
      q("", " train part dans cinq minutes.", ["Ce", "Se"], "Ce",
        "« Ce » désigne le train dont on parle, devant un nom."),
      q("Il ", " lève tôt pour voyager.", ["ce", "se"], "se",
        "« se » accompagne le verbe pronominal « se lever »."),
      q("Regarde ", " quais-ci : ils sont presque vides.", ["Ces", "Ses"], "Ces",
        "« Ces » est démonstratif : « ces quais-ci », ceux que l'on montre."),
      q("Elle range ", " propres billets dans son sac.", ["ces", "ses"], "ses",
        "« ses » est possessif : « ses propres billets », les siens."),
      q("", " le bon quai, regarde le panneau.", ["C'est", "S'est"], "C'est",
        "« C'est » présente quelque chose : cela est le bon quai.") ] },
    { name: "Mais, peut et sans", questions: [
      q("Je veux partir, ", " le train a du retard.",
        ["mais", "mes"], "mais",
        "« mais » marque une opposition entre les deux idées."),
      q("", " valises sont déjà prêtes.", ["Mais", "Mes"], "Mes",
        "« Mes » indique la possession : ce sont mes valises."),
      q("Il ", " monter dès l'ouverture des portes.",
        ["peu", "peut"], "peut",
        "« peut » est le verbe pouvoir : « il pouvait monter »."),
      q("Il reste ", " de place dans ce wagon.", ["peu", "peut"], "peu",
        "« peu » indique une petite quantité de place."),
      q("Elle voyage ", " bagage, les mains libres.",
        ["sans", "s'en"], "sans",
        "« sans » indique l'absence : elle n'a pas de bagage.") ] },
    { name: "Quel, quelle, qu'elle", questions: [
      q("", " train prend-on pour Lyon ?",
        ["Quel", "Quelle", "Qu'elle"], "Quel",
        "« Quel » s'accorde avec « train », masculin singulier."),
      q("", " heure est-il sur le panneau ?",
        ["Quel", "Quelle", "Qu'elle"], "Quelle",
        "« Quelle » s'accorde avec « heure », féminin singulier."),
      q("", " voyageurs descendent ici ?",
        ["Quels", "Quelles", "Qu'elles"], "Quels",
        "« Quels » s'accorde avec « voyageurs », masculin pluriel."),
      q("", " valises faut-il étiqueter ?",
        ["Quels", "Quelles", "Qu'elles"], "Quelles",
        "« Quelles » s'accorde avec « valises », féminin pluriel."),
      q("Je crois ", " arrive par le prochain train.",
        ["quelle", "qu'elle"], "qu'elle",
        "« qu'elle » = que + elle : je crois qu'elle arrive.") ] },
    { name: "Là, l'a et s'y", questions: [
      q("", " gare ouvre à cinq heures.", ["La", "Là", "L'a"], "La",
        "« La » est l'article devant le nom « gare »."),
      q("Attends-moi ", ", près du panneau.", ["la", "là", "l'a"], "là",
        "« là » indique le lieu : à cet endroit précis."),
      q("Le contrôleur ", " vu passer sans billet.",
        ["la", "là", "l'a"], "l'a",
        "« l'a » = le + a : le contrôleur l'a vu, il l'avait vu."),
      q("", " tu viens tôt, on aura de la place.", ["Si", "S'y"], "Si",
        "« Si » introduit une condition."),
      q("Le musée est loin, il ", " rend en bus.", ["si", "s'y"], "s'y",
        "« s'y » = se + y : il se rend à cet endroit.") ] },
    { name: "Derniers aiguillages", questions: [
      q("", " pars-tu pour la côte ?",
        ["Quand", "Quant", "Qu'en"], "Quand",
        "« Quand » pose une question sur le moment."),
      q("", " à moi, je préfère le train du matin.",
        ["Quand", "Quant", "Qu'en"], "Quant",
        "« Quant à » signifie « en ce qui concerne »."),
      q("Le conducteur est ", " à partir, le départ est proche.",
        ["prêt", "près"], "prêt",
        "« prêt » signifie préparé, disposé à partir."),
      q("Le train entre en ", " deux.", ["voie", "voix"], "voie",
        "« voie » désigne la voie ferrée du train."),
      q("Elle raconte un ", " avant de s'endormir.",
        ["conte", "compte", "comte"], "conte",
        "« conte » est une histoire que l'on raconte.") ] }
  ];

  function levelAt(index) {
    if (index < 0 || index >= LEVELS.length) return null;
    return LEVELS[index];
  }
  function createState(index) {
    var level = levelAt(index);
    if (!level) return null;
    return { levelIndex: index, level: level,
             choices: level.questions.map(function () { return null; }),
             hints: 0, validations: 0, status: "playing",
             lastResult: null };
  }
  function choose(state, qi, option) {
    if (!state || state.status === "won") return false;
    var question = state.level.questions[qi];
    if (!question || question.options.indexOf(option) < 0) return false;
    state.choices[qi] = option;
    state.lastResult = null;
    return true;
  }
  function answered(state) {
    return state.choices.filter(function (c) { return c !== null; }).length;
  }
  function validate(state) {
    if (!state || state.status === "won") return null;
    var missing = [];
    var wrong = [];
    state.level.questions.forEach(function (question, i) {
      if (state.choices[i] === null) missing.push(i);
      else if (state.choices[i] !== question.answer) wrong.push(i);
    });
    state.validations += 1;
    var result = { complete: missing.length === 0,
                   missing: missing, wrong: wrong,
                   correct: state.level.questions.length -
                            missing.length - wrong.length,
                   solved: missing.length === 0 && wrong.length === 0 };
    state.lastResult = result;
    if (result.solved) state.status = "won";
    return result;
  }
  function hint(state) {
    if (!state || state.status === "won") return -1;
    for (var i = 0; i < state.level.questions.length; i++) {
      if (state.choices[i] !== state.level.questions[i].answer) {
        state.choices[i] = state.level.questions[i].answer;
        state.hints += 1;
        state.lastResult = null;
        return i;
      }
    }
    return -1;
  }
  function reset(state) {
    if (!state) return null;
    return createState(state.levelIndex);
  }
  var api = { LEVELS: LEVELS, levelAt: levelAt,
              createState: createState, choose: choose,
              answered: answered, validate: validate,
              hint: hint, reset: reset };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  root.HomophonesAQuai = api;
})(typeof window !== "undefined" ? window : globalThis);
