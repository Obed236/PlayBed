"use strict";
const rules = CascadeRules;
const el = id => document.getElementById(id);
let session;
let buttons = [];
const defaultMessage = "Trouve le fragment commun aux deux mots.";

function status() {
  el("progress").textContent = (session.index + 1) + " / " + session.deck.length;
  el("runProgress").max = session.deck.length;
  el("runProgress").value = session.index + Number(["correct","won"].includes(session.outcome));
  el("score").textContent = session.score + " pts";
  el("lives").textContent = session.lives + " / 4";
  el("lives").setAttribute("aria-label", session.lives + " erreurs encore possibles sur 4");
  el("streak").textContent = session.streak;
}

function render(message = defaultMessage) {
  const {puzzle} = rules.current(session);
  const [prefix, answer, suffix] = puzzle;
  const revealed = session.outcome !== "playing";
  const fragment = revealed ? answer : session.hintUsed ? answer[0] + "·".repeat(answer.length - 1) : "·".repeat(answer.length);
  el("left").textContent = fragment;
  el("right").textContent = fragment;
  el("leftWord").setAttribute("aria-label", revealed ? prefix + answer :
    "Début " + prefix + ", fragment de " + answer.length + " lettres" + (session.hintUsed ? " commençant par " + answer[0] : ""));
  el("rightWord").setAttribute("aria-label", revealed ? answer + suffix :
    "Fragment de " + answer.length + " lettres, fin " + suffix + (session.hintUsed ? ", première lettre " + answer[0] : ""));
  el("words").dataset.outcome = session.outcome;
  buttons.forEach(({button, value, note}) => {
    const wrong = session.wrong.includes(value);
    const excluded = session.eliminated.includes(value);
    button.disabled = revealed || excluded;
    const solution = revealed && value === answer;
    button.dataset.state = solution ? "solution" : wrong ? "wrong" : excluded ? "excluded" : "available";
    note.textContent = solution ? "Solution" : wrong ? "Incorrect" : excluded ? "Écarté" : "";
    button.setAttribute("aria-label", value + (note.textContent ? ", " + note.textContent : ""));
  });
  el("hint").disabled = revealed || session.hintUsed;
  el("hint").textContent = session.hintUsed ? "Indice utilisé" : "Indice";
  el("next").hidden = !revealed;
  el("next").textContent = session.outcome === "correct" ? "Duo suivant" : "Rejouer";
  el("info").dataset.outcome = session.outcome;
  el("info").textContent = message;
  status();
}

function focusChoice() {
  const available = buttons.find(item => !item.button.disabled);
  if (available) available.button.focus({preventScroll:true});
}

function choose(value) {
  const old = session;
  const updated = rules.choose(session, value);
  if (updated === old) return;
  session = updated;
  if (session.outcome === "playing") {
    render("Ce fragment ne convient pas. Un essai en moins.");
    focusChoice();
    return;
  }
  const [a, answer, b] = rules.current(session).puzzle;
  const words = a + answer + " et " + answer + b + ". ";
  const message = session.outcome === "lost" ? "Partie terminée. " + words + "Total : " + session.score + " points." :
    session.outcome === "won" ? "Dix duos terminés ! " + words + "Score final : " + session.score + " points." :
    "Bien joué ! " + words + "+" + (session.score - old.score) + " points.";
  render(message);
  el("next").focus({preventScroll:true});
}

function show() {
  const {puzzle, options} = rules.current(session);
  el("prefix").textContent = puzzle[0];
  el("suffix").textContent = puzzle[2];
  el("first").textContent = puzzle[3];
  el("second").textContent = puzzle[4];
  el("options").replaceChildren();
  buttons = options.map((value, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.fragment = value;
    const key = document.createElement("small");
    key.className = "choice-key";
    key.textContent = String(i + 1);
    key.setAttribute("aria-hidden", "true");
    const text = document.createElement("strong");
    text.textContent = value;
    const note = document.createElement("span");
    note.className = "choice-note";
    button.append(key, text, note);
    button.addEventListener("click", () => choose(value));
    el("options").append(button);
    return {button, value, note};
  });
  render();
}

function begin(focus = false) {
  session = rules.start();
  show();
  if (focus) focusChoice();
}

el("hint").addEventListener("click", () => {
  const updated = rules.hint(session);
  if (updated === session) return;
  session = updated;
  const answer = rules.current(session).puzzle[1];
  render("Le fragment commence par " + answer[0] + ". Ce duo vaut cinq points de base.");
  focusChoice();
});
el("next").addEventListener("click", () => {
  if (session.outcome === "correct") {
    session = rules.next(session);
    show();
    focusChoice();
  } else if (session.outcome === "lost" || session.outcome === "won") begin(true);
});
el("reset").addEventListener("click", () => begin(true));
document.addEventListener("keydown", event => {
  if (event.repeat || event.altKey || event.ctrlKey || event.metaKey ||
      /^(INPUT|SELECT|TEXTAREA)$/.test(event.target.tagName) || event.target.isContentEditable) return;
  const index = ["1","2","3","4"].indexOf(event.key);
  if (index >= 0 && buttons[index]) {
    event.preventDefault();
    choose(buttons[index].value);
  }
});
begin();
