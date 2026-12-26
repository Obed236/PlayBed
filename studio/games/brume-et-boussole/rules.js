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
  const voyages = [
    { name: "Première brume", start: [5, 5, 5], nights: [
      night("Un vent franc se lève au crépuscule.", "Hisser toute la toile", [2,-1,0], "Rationner et chanter", [-1,2,-1]),
      night("L’équipage demande une soirée de repos.", "Relâche et musique", [-1,0,2], "Forcer l’allure", [1,-2,0]),
      night("Un banc de poissons suit le sillage.", "Pêcher au filet", [0,2,-1], "Garder le cap", [-2,0,1]),
      night("La brume avale les étoiles.", "Avancer à la boussole", [1,0,-2], "Jeter l’ancre flottante", [-1,1,1]),
      night("Une voile commence à se déchirer.", "Coudre toute la nuit", [-2,1,0], "Serrer les dents", [0,-1,2]),
      night("Le vent tourne en notre faveur.", "Profiter du vent", [2,0,-1], "Économiser les bras", [-1,-1,2]),
      night("Les réserves d’eau douce baissent.", "Distiller l’eau de mer", [0,-2,1], "Partager la dernière gourde", [1,1,-2]),
      night("Un phare inconnu clignote au loin.", "Mettre le cap dessus", [-1,2,0], "L’ignorer prudemment", [2,-1,-1]),
      night("La mer se creuse, le bateau tangue.", "Forcer malgré la houle", [1,-1,1], "Réduire la toile et rassurer", [-2,0,2]),
      night("L’aube teinte la brume en rose.", "Dernière ligne droite", [0,1,-2], "Laisser dériver en chantant", [-1,0,2])
    ]},
    { name: "Le long détroit", start: [6, 4, 5], nights: [
      night("Le détroit se resserre entre les rochers.", "Passer au ralenti", [-2,1,0], "Filer entre les récifs", [1,-1,-1]),
      night("Un village de pêcheurs offre l’hospitalité.", "Accepter le repas", [0,2,-1], "Repartir aussitôt", [2,-2,0]),
      night("Le moral flanche après trois jours gris.", "Ignorer et forcer l’allure", [1,0,-2], "Raconter les anciennes traversées", [-1,1,1]),
      night("Une tempête gronde derrière nous.", "La laisser passer au mouillage", [-1,-1,2], "Fuir devant elle", [2,0,-1]),
      night("Les vivres sentent le renfermé.", "Tout trier et jeter", [0,-2,2], "Manger quand même", [1,1,-1]),
      night("Un courant favorable nous porte.", "Le suivre à pleines voiles", [2,-1,0], "Le suivre en se reposant", [-2,0,1]),
      night("La boussole semble hésiter.", "Recaler sur les étoiles", [-1,2,-1], "Faire confiance au cap", [0,-1,2]),
      night("Le cuisinier tombe malade.", "Cuisiner à tour de rôle", [1,-2,1], "Pain sec pour tous", [-1,0,0]),
      night("Des dauphins escortent le bateau.", "Les suivre un moment", [-2,0,2], "Garder la route", [0,2,-2]),
      night("La côte est en vue, encore loin.", "Tout donner", [1,1,-2], "Arriver en douceur", [-1,-1,2])
    ]},
    { name: "Retour au port", start: [4, 6, 4], nights: [
      night("Le port est à dix nuits, pas une de moins.", "Partir fort", [2,0,-1], "Partir prudemment", [-1,1,1]),
      night("La cale regorge de provisions.", "Banquet improvisé", [0,-2,2], "Garder pour plus tard", [1,0,-1]),
      night("Un cordage casse net.", "Réparer avec les vivres du bord", [-1,1,0], "Improviser une voile de fortune", [2,-2,1]),
      night("Le vent tombe complètement.", "Ramer en chantant", [1,-1,2], "Attendre en silence", [-2,0,0]),
      night("On croise un bateau marchand.", "Échanger des vivres", [0,2,-2], "Échanger des nouvelles", [-1,-1,2]),
      night("La brume revient, plus épaisse.", "Forcer le passage", [2,-1,-1], "Contourner par le large", [-1,2,0]),
      night("L’équipage rêve du port à voix haute.", "Promettre une prime", [-2,1,1], "Rappeler les dangers", [1,0,-2]),
      night("Une nuit claire, enfin.", "Veillée sous les étoiles", [0,-1,2], "Navigation de nuit", [2,1,-2]),
      night("Les dernières réserves sont comptées.", "Tout partager", [1,2,-2], "Tout rationner", [-2,-1,1]),
      night("Le phare du port perce la brume.", "Entrer au petit matin", [-1,0,2], "Entrer dès ce soir", [0,1,-1])
    ]}
  ];
  function start(index = 0) {
    if (!Number.isInteger(index) || !voyages[index]) throw new RangeError("Traversée inconnue");
    return { index, gauges: voyages[index].start.slice(), night: 0, history: [], status: "playing" };
  }
  function choose(state, choice) {
    const voyage = voyages[state.index];
    if (state.status !== "playing" || (choice !== 0 && choice !== 1))
      return { state, reason: "unavailable" };
    const delta = voyage.nights[state.night].choices[choice].delta;
    const gauges = state.gauges.map((value, i) => value + delta[i]);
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
  // Jauge la plus fragile, pour aider le joueur à lire sa situation.
  function weakest(state) {
    let worst = 0, distance = Infinity;
    state.gauges.forEach((value, i) => {
      const d = Math.min(value - MIN, MAX - value);
      if (d < distance) { distance = d; worst = i; }
    });
    return worst;
  }
  return { GAUGES, MIN, MAX, voyages, start, choose, undo, weakest };
});
