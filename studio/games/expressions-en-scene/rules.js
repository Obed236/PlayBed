(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Expressions = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Expressions françaises usuelles à compléter depuis une
  // situation concrète. Un seul choix forme l'expression usuelle.
  const rounds = [
    { situation: "Pour préparer la fête du village, tout le monde aide : les uns montent les stands, les autres épluchent les légumes.",
      before: "Tout le monde met la main à la", after: ".",
      choices: ["farine", "pâte", "soupe", "table"], answer: "pâte",
      hint: "L'expression signifie participer activement à un travail collectif, comme on pétrit ensemble.",
      meaning: "« Mettre la main à la pâte » : participer activement à une tâche commune." },
    { situation: "Dès qu'un voisin a un souci, Nadia est la première à proposer son aide, sans rien attendre en retour.",
      before: "Nadia a le cœur sur la", after: ".",
      choices: ["main", "table", "manche", "poche"], answer: "main",
      hint: "L'expression décrit une personne généreuse, toujours prête à donner.",
      meaning: "« Avoir le cœur sur la main » : être généreux et serviable." },
    { situation: "Le devis du garagiste vient d'arriver : la réparation va coûter une petite fortune.",
      before: "Cette réparation va coûter les yeux de la", after: ".",
      choices: ["poche", "bourse", "tête", "figure"], answer: "tête",
      hint: "L'expression dit qu'une chose coûte extrêmement cher.",
      meaning: "« Coûter les yeux de la tête » : coûter très cher." },
    { situation: "En plein cours, Hugo regarde par la fenêtre et n'entend pas la question du professeur.",
      before: "Hugo est dans la", after: ".",
      choices: ["brume", "pluie", "ombre", "lune"], answer: "lune",
      hint: "L'expression décrit quelqu'un de distrait, perdu dans ses pensées.",
      meaning: "« Être dans la lune » : être distrait, rêveur." },
    { situation: "À peine le chien du voisin a-t-il aboyé que le chat a filé à toute vitesse par-dessus la clôture.",
      before: "Le chat a pris ses", after: "à son cou.",
      choices: ["pattes", "jambes", "griffes", "oreilles"], answer: "jambes",
      hint: "L'expression signifie s'enfuir très vite, même pour un animal.",
      meaning: "« Prendre ses jambes à son cou » : s'enfuir précipitamment." },
    { situation: "Ce matin, la chanteuse a le timbre rauque et peine à sortir une note claire.",
      before: "Elle a un chat dans la", after: ".",
      choices: ["voix", "gorge", "bouche", "poitrine"], answer: "gorge",
      hint: "L'expression décrit une gêne dans la voix, comme un enrouement.",
      meaning: "« Avoir un chat dans la gorge » : être enroué, avoir la voix voilée." },
    { situation: "Sans le savoir, Karim a parlé du cadeau surprise juste devant la personne à qui il était destiné.",
      before: "Karim a mis les pieds dans le", after: ".",
      choices: ["plat", "sable", "jardin", "tapis"], answer: "plat",
      hint: "L'expression signifie commettre une gaffe, aborder un sujet délicat sans s'en rendre compte.",
      meaning: "« Mettre les pieds dans le plat » : commettre une gaffe, dire ce qu'il ne fallait pas." },
    { situation: "Depuis dix minutes, Sofia hésite et parle de tout sauf de la vraie raison de sa visite.",
      before: "Sofia tourne autour du", after: ".",
      choices: ["jardin", "pot", "sujet", "table"], answer: "pot",
      hint: "L'expression signifie hésiter à dire ou à faire l'essentiel, sans aller droit au but.",
      meaning: "« Tourner autour du pot » : hésiter, ne pas aller droit au but." }
  ];
  const MAX_ERRORS = 3;
  function start(index = 0) {
    if (!Number.isInteger(index) || !rounds[index]) throw new RangeError("Manche inconnue");
    return { index, errors: 0, wrong: [], history: [], status: "playing" };
  }
  function pick(state, choice) {
    const round = rounds[state.index];
    if (state.status !== "playing" || !round.choices.includes(choice) ||
        state.wrong.includes(choice))
      return { state, reason: "refused" };
    const snapshot = { errors: state.errors, wrong: [...state.wrong] };
    if (choice !== round.answer) {
      const errors = state.errors + 1;
      const lost = errors >= MAX_ERRORS;
      return { state: { ...state, errors, wrong: [...state.wrong, choice],
        history: [...state.history, snapshot],
        status: lost ? "lost" : "playing" },
        reason: lost ? "lost" : "wrong" };
    }
    return { state: { ...state, history: [...state.history, snapshot],
      status: "won" }, reason: "won" };
  }
  function hint(state) {
    if (state.status !== "playing") return null;
    return rounds[state.index].hint;
  }
  function completed(round) {
    return (round.before + " " + round.answer +
            (round.after.startsWith(".") ? "" : " ") + round.after).trim();
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, errors: last.errors, wrong: [...last.wrong],
             history: state.history.slice(0, -1), status: "playing" };
  }
  return { rounds, MAX_ERRORS, start, pick, hint, completed, undo };
});
