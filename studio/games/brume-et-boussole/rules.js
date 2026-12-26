(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Brume = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Trois jauges : voiles, vivres, moral. Une jauge à 0 ou à 10 met fin à la
  // traversée. Chaque nuit propose deux décisions aux effets affichés :
  // c'est l'équilibre sur dix nuits, pas un coup isolé, qui fait gagner.
  const GAUGES = ["Voiles", "Vivres", "Moral"];
  const MIN = 1, MAX = 9;
  function night(text, a, da, b, db) {
    return { text, choices: [{ label: a, delta: da }, { label: b, delta: db }] };
  }
  // Vary choice placement between nights so endlessly selecting the same
  // button cannot win. The decisions, deltas and route balance are unchanged.
  const voyages = [
    { name: "Première brume", start: [5, 5, 5], nights: [
      night("Un vent franc se lève au crépuscule.", "Rationner et chanter", [-1,2,-1], "Hisser toute la toile", [2,-1,0]),
      night("L’équipage demande une soirée de repos.", "Relâche et musique", [-1,0,2], "Forcer l’allure", [1,-2,0]),
      night("Un banc de poissons suit le sillage.", "Garder le cap", [-2,0,1], "Pêcher au filet", [0,2,-1]),
      night("La brume avale les étoiles.", "Avancer à la boussole", [1,0,-2], "Jeter l’ancre flottante", [-1,1,1]),
      night("Une voile commence à se déchirer.", "Coudre toute la nuit", [-2,1,0], "Serrer les dents", [0,-1,2]),
      night("Le vent tourne en notre faveur.", "Économiser les bras", [-1,-1,2], "Profiter du vent", [2,0,-1]),
      night("Les réserves d’eau douce baissent.", "Partager la dernière gourde", [1,1,-2], "Distiller l’eau de mer", [0,-2,1]),
      night("Un phare inconnu clignote au loin.", "Mettre le cap dessus", [-1,2,0], "L’ignorer prudemment", [2,-1,-1]),
      night("La mer se creuse, le bateau tangue.", "Réduire la toile et rassurer", [-2,0,2], "Forcer malgré la houle", [1,-1,1]),
      night("L’aube teinte la brume en rose.", "Dernière ligne droite", [0,1,-2], "Laisser dériver en chantant", [-1,0,2])
    ]},
    { name: "Le long détroit", start: [6, 4, 5], nights: [
      night("Le détroit se resserre entre les rochers.", "Passer au ralenti", [-2,1,0], "Filer entre les récifs", [1,-1,-1]),
      night("Un village de pêcheurs offre l’hospitalité.", "Repartir aussitôt", [2,-2,0], "Accepter le repas", [0,2,-1]),
      night("Le moral flanche après trois jours gris.", "Raconter les anciennes traversées", [-1,1,1], "Ignorer et forcer l’allure", [1,0,-2]),
      night("Une tempête gronde derrière nous.", "La laisser passer au mouillage", [-1,-1,2], "Fuir devant elle", [2,0,-1]),
      night("Les vivres sentent le renfermé.", "Manger quand même", [1,1,-1], "Tout trier et jeter", [0,-2,2]),
      night("Un courant favorable nous porte.", "Le suivre à pleines voiles", [2,-1,0], "Le suivre en se reposant", [-2,0,1]),
      night("La boussole semble hésiter.", "Recaler sur les étoiles", [-1,2,-1], "Faire confiance au cap", [0,-1,2]),
      night("Le cuisinier tombe malade.", "Pain sec pour tous", [-1,0,0], "Cuisiner à tour de rôle", [1,-2,1]),
      night("Des dauphins escortent le bateau.", "Les suivre un moment", [-2,0,2], "Garder la route", [0,2,-2]),
      night("La côte est en vue, encore loin.", "Arriver en douceur", [-1,-1,2], "Tout donner", [1,1,-2])
    ]},
    { name: "Retour au port", start: [4, 6, 4], nights: [
      night("Le port est à dix nuits, pas une de moins.", "Partir prudemment", [-1,1,1], "Partir fort", [2,0,-1]),
      night("La cale regorge de provisions.", "Banquet improvisé", [0,-2,2], "Garder pour plus tard", [1,0,-1]),
      night("Un cordage casse net.", "Réparer avec les vivres du bord", [-1,1,0], "Improviser une voile de fortune", [2,-2,1]),
      night("Le vent tombe complètement.", "Attendre en silence", [-2,0,0], "Ramer en chantant", [1,-1,2]),
      night("On croise un bateau marchand.", "Échanger des vivres", [0,2,-2], "Échanger des nouvelles", [-1,-1,2]),
      night("La brume revient, plus épaisse.", "Contourner par le large", [-1,2,0], "Forcer le passage", [2,-1,-1]),
      night("L’équipage rêve du port à voix haute.", "Promettre une prime", [-2,1,1], "Rappeler les dangers", [1,0,-2]),
      night("Une nuit claire, enfin.", "Navigation de nuit", [2,1,-2], "Veillée sous les étoiles", [0,-1,2]),
      night("Les dernières réserves sont comptées.", "Tout rationner", [-2,-1,1], "Tout partager", [1,2,-2]),
      night("Le phare du port perce la brume.", "Entrer au petit matin", [-1,0,2], "Entrer dès ce soir", [0,1,-1])
    ]}
  ];
  function start(index = 0) {
    if (!Number.isInteger(index) || !voyages[index]) throw new RangeError("Traversée inconnue");
    return { index, gauges: voyages[index].start.slice(), night: 0, history: [], status: "playing" };
  }
  function preview(state, choice) {
    const voyage = voyages[state.index];
    if (state.status !== "playing" || (choice !== 0 && choice !== 1)) return null;
    const delta = voyage.nights[state.night].choices[choice].delta;
    const gauges = state.gauges.map((value, i) => value + delta[i]);
    return { gauges, unsafe: gauges.map((value, i) => value < MIN || value > MAX ? i : -1).filter(i => i >= 0) };
  }
  function choose(state, choice) {
    const voyage = voyages[state.index];
    const projected = preview(state, choice);
    if (!projected) return { state, reason: "unavailable" };
    const gauges = projected.gauges;
    const history = [...state.history, { gauges: state.gauges.slice(), choice }];
    const nightIndex = state.night + 1;
    let status = "playing";
    if (gauges.some(value => value < MIN || value > MAX)) status = "lost";
    else if (nightIndex >= voyage.nights.length) status = "won";
    return { state: { index: state.index, gauges, night: nightIndex, history, status }, reason: "chosen" };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { index: state.index, gauges: last.gauges.slice(), night: state.night - 1,
             history: state.history.slice(0, -1), status: "playing" };
  }
  // A doomed route remains a playable state until a gauge is broken.
  // Indicate that an undo is needed without giving away which safe choice wins.
  function canComplete(state) {
    if (state.status !== "playing") return state.status === "won";
    const voyage = voyages[state.index], seen = new Map();
    function visit(nightIndex, gauges) {
      if (nightIndex === voyage.nights.length) return true;
      const key = nightIndex + ":" + gauges.join(",");
      if (seen.has(key)) return seen.get(key);
      const possible = voyage.nights[nightIndex].choices.some(({delta}) => {
        const next = gauges.map((v, i) => v + delta[i]);
        return next.every(v => v >= MIN && v <= MAX) && visit(nightIndex + 1, next);
      });
      seen.set(key, possible);
      return possible;
    }
    return visit(state.night, state.gauges);
  }
  // Jauge la plus fragile, pour aider le joueur à lire sa situation.
  function weakest(state) {
    let worst = 0, distance = Infinity;
    state.gauges.forEach((value, i) => {
      const d = Math.min(value - MIN, MAX - value);
      if (d < distance) { distance = d; worst = i; }
    });
    return worst;
  }
  return { GAUGES, MIN, MAX, voyages, start, preview, choose, undo, canComplete, weakest };
});
