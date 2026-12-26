"use strict";
const api = window.Syllabes;
const el = id => document.getElementById(id);
let state = api.start(0,"defi");
function draw(message = "") {
  const round = api.rounds[state.index];
  const tiles = api.tilesOf(round);
  el("left").textContent = api.MAX_ERRORS - state.errors;
  el("goal").textContent = "« " + round.clue + " » · syllabes placées : " +
    state.placed.length + " / " + round.syllables.length +
    " · erreurs : " + state.errors + " / " + api.MAX_ERRORS + ".";
  const word=el("word");word.replaceChildren();
  for(let n=0;n<round.syllables.length;n++){
    const block=document.createElement("span");block.className="word-block"+(n<state.placed.length?" filled":"");
    block.textContent=n<state.placed.length?tiles[state.placed[n]].text:"";
    block.setAttribute("aria-label",n<state.placed.length?tiles[state.placed[n]].text:"Syllabe "+(n+1)+" à trouver");
    word.append(block);
  }
  word.setAttribute("aria-label",state.placed.length?state.placed.map(i=>tiles[i].text).join(" · "):"Mot à compléter");
  const grid = el("grid");const oldFocus=document.activeElement?.dataset.tile;grid.replaceChildren();
  tiles.forEach((tile, i) => {
    const placed = state.placed.includes(i);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tile" + (placed ? " placed" : "");
    button.dataset.tile=String(i);
    const text=document.createElement("b");text.textContent=tile.text;
    const number=document.createElement("small");number.textContent=String(i+1);number.setAttribute("aria-hidden","true");button.append(text,number);
    button.setAttribute("aria-label", "Syllabe " + tile.text +
      (placed ? ", déjà placée" : ". Toucher pour la placer à la suite."));
    button.disabled = placed || state.status !== "playing";
    button.addEventListener("click", () => pick(i));
    grid.append(button);
  });
  if(oldFocus!==undefined&&state.status==="playing"){const target=grid.querySelector('[data-tile="'+oldFocus+'"]:enabled')||grid.querySelector("button:enabled");target?.focus({preventScroll:true});}
  el("undo").disabled = !api.canUndo(state);
  el("hint").disabled = !api.hint(state);
  el("hint").textContent=state.mode==="defi"?"Indice ("+(1-state.hints)+")":"Indice";
  el("next").hidden = state.status !== "won" || state.index === api.rounds.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Victoire ! Mot trouvé : " + api.wordOf(round) + "."
    : state.status === "lost"
      ? "Défaite : le mot était " + api.wordOf(round) + (state.mode==="entrainement"?". Annule ou recommence.":". Recommence la manche.")
      : message || "Touche les syllabes dans l'ordre du mot. Attention aux leurres !";
}
function pick(i){
  const tile=api.tilesOf(api.rounds[state.index])[i],outcome=api.pick(state,i);
  if(outcome.reason==="refused")return;
  state=outcome.state;
  draw(outcome.reason==="wrong"?"« "+tile.text+" » n'est pas la syllabe suivante. Erreurs restantes : "+(api.MAX_ERRORS-state.errors)+".":outcome.reason==="placed"?"« "+tile.text+" » en place.":"");
  if(state.status!=="playing")(el("next").hidden?(api.canUndo(state)?el("undo"):el("reset")):el("next")).focus({preventScroll:true});
  else if(!document.activeElement?.dataset.tile)el("grid").querySelector("button:enabled")?.focus({preventScroll:true});
}
function reset(index = state.index) {
  state = api.start(index,el("mode").value); el("level").value = String(index); draw();
}
api.rounds.forEach((_, i) =>
  el("level").add(new Option("Manche " + (i + 1), i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("mode").addEventListener("change",()=>reset());
el("undo").addEventListener("click", () => { if(!api.canUndo(state))return;state = api.undo(state); draw("Dernier coup annulé.");if(el("undo").disabled)el("grid").querySelector("button:enabled")?.focus({preventScroll:true}); });
el("hint").addEventListener("click", () => {
  const hint = api.reveal(state);state=hint.state;
  if (hint.text) {draw("Indice : la prochaine syllabe est « " + hint.text + " ».");if(el("hint").disabled)el("grid").querySelector("button:enabled")?.focus({preventScroll:true});}
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.rounds.length - 1) {reset(state.index + 1);el("grid").querySelector("button:enabled")?.focus({preventScroll:true});}
});
document.addEventListener("keydown", event => {
  if(!event.ctrlKey&&!event.metaKey&&!event.altKey&&!event.repeat&&/^[1-7]$/.test(event.key)&&!event.target.closest("input,textarea,select,[contenteditable]")){event.preventDefault();pick(Number(event.key)-1);return;}
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault(); if(!api.canUndo(state))return;state = api.undo(state); draw("Dernier coup annulé.");if(el("undo").disabled)el("grid").querySelector("button:enabled")?.focus({preventScroll:true});
  }
});
reset();
