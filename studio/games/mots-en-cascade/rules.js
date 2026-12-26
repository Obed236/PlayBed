"use strict";
// First-party, local and deterministic when provided a random-number source.
((root) => {
const puzzles=[
  ["CHA","TON","NERRE","Jeune félin","Grondement pendant un orage"],
  ["JAR","DIN","DE","Espace où poussent les légumes","Volaille souvent servie à Noël"],
  ["POM","ME","LON","Fruit du pommier","Fruit d’été à peau épaisse, chair souvent orange et pépins au centre"],
  ["MAI","SON","NETTE","Habitation","On appuie dessus devant une porte"],
  ["SOU","RIS","QUE","Petit rongeur","Possibilité qu’un événement dangereux survienne"],
  ["LAM","PE","TIT","Objet qui éclaire une table de nuit","Contraire de grand"],
  ["COU","PE","RLE","Trophée du vainqueur","Trésor nacré d’une huître"],
  ["MAR","CHE","VAL","Degré d’un escalier","Monture du cavalier"],
  ["CAN","ARD","OISE","Oiseau qui cancane","Petite tablette sur laquelle on écrit à la craie"],
  ["TRA","IN","DICE","Il roule sur des rails","Piste laissée à un enquêteur"],
  ["SA","PIN","CE","Arbre décoré en décembre","Outil pour serrer ou saisir"],
  ["BIJ","OU","RS","Objet précieux que l’on porte","Plantigrade qui peut hiverner dans une tanière"],
  ["RE","PAS","SAGE","Déjeuner ou dîner","Ouverture ou chemin permettant d’aller d’un lieu à un autre"],
  ["SA","BLE","SSURE","Il recouvre la plage","Lésion après une chute"],
  ["RO","BOT","TE","Machine programmable","Chaussure montant au-dessus de la cheville"],
  ["LU","NE","IGE","Satellite naturel de la Terre","Elle tombe en flocons"],
  ["VA","CHE","MISE","Femelle du taureau","Vêtement à col et à boutons"],
  ["SAV","ON","DE","Produit qui mousse en se lavant les mains","Vibration qui se propage"],
  ["CHA","LET","TRE","Maison de montagne","Courrier dans une enveloppe"],
  ["POI","SON","GE","Substance toxique","Rêve pendant le sommeil"],
  ["RA","DIO","DE","Appareil pour écouter des stations","Composant qui laisse passer le courant dans un sens"],
  ["LA","PIN","CEAU","Animal aux longues oreilles","Outil du peintre"],
  ["PAN","DA","ME","Mammifère amateur de bambou","Pièce qui parcourt autant de cases libres qu’elle veut en ligne ou en diagonale"]
];

  puzzles.forEach(Object.freeze);
  Object.freeze(puzzles);
  const fragments = Object.freeze([...new Set(puzzles.map(p => p[1]))]);
  function shuffle(items, random = Math.random) {
    const copy = items.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }
  function optionsFor(puzzle, random = Math.random) {
    const answer = puzzle[1];
    // Avoid decoys that could produce two other French words (even ignoring
    // accents). RADIN/DINDE, RATON/TONDE and SOUCHE/CHÈQUE are examples.
    const exclusions = puzzle[0] === "RA" && puzzle[2] === "DE" ? ["DIN", "TON"] :
      puzzle[0] === "SOU" && puzzle[2] === "QUE" ? ["CHE"] : [];
    const decoys = shuffle(fragments.filter(s => s !== answer && s.length === answer.length &&
      !exclusions.includes(s)), random);
    return shuffle([answer, ...decoys.slice(0, 3)], random);
  }
  function round(puzzle, random) {
    return {puzzle, options: optionsFor(puzzle, random)};
  }
  function start(random = Math.random) {
    const deck = shuffle(puzzles, random).slice(0, 10).map(puzzle => round(puzzle, random));
    return {deck, index: 0, lives: 4, score: 0, streak: 0, outcome: "playing", hintUsed: false,
      eliminated: [], wrong: []};
  }
  function current(state) { return state.deck[state.index]; }
  function choose(state, value) {
    const {puzzle, options} = current(state);
    if (state.outcome !== "playing" || !options.includes(value) || state.eliminated.includes(value)) return state;
    if (value !== puzzle[1]) {
      const lives = state.lives - 1;
      return {...state, lives, streak: 0, eliminated: [...state.eliminated, value],
        wrong: [...state.wrong, value], outcome: lives === 0 ? "lost" : "playing"};
    }
    const streak = state.streak + 1;
    const points = (state.hintUsed ? 5 : 10) + Math.min(streak - 1, 4) * 2;
    return {...state, streak, score: state.score + points, outcome: state.index === state.deck.length - 1 ? "won" : "correct"};
  }
  function hint(state) {
    if (state.outcome !== "playing" || state.hintUsed) return state;
    const {puzzle, options} = current(state);
    const wrong = options.find(s => s !== puzzle[1] && !state.eliminated.includes(s));
    return {...state, hintUsed: true, eliminated: wrong ? [...state.eliminated, wrong] : state.eliminated};
  }
  function next(state) {
    if (state.outcome !== "correct") return state;
    return {...state, index: state.index + 1, outcome: "playing", hintUsed: false, eliminated: [], wrong: []};
  }
  const api = Object.freeze({puzzles, shuffle, optionsFor, start, current, choose, hint, next});
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.CascadeRules = api;
})(globalThis);
