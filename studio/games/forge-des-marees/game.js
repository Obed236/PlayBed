"use strict";
const {orders, evaluate, canAssign} = ForgeRules;
const get = id => document.getElementById(id);
const laneName = lane => "AB"[lane];
let order = orders[0], choices = [], ingots = [];

function forgeButtons() { return [0,1].map(i=>get("lane"+i).querySelector("button")); }
function availableForge() { return forgeButtons().find(button=>!button.disabled); }
function restoreForgeFocus(before) {
  const buttons=forgeButtons(), outcome=evaluate(order, choices).outcome;
  if (!buttons.includes(before) && before!==document.body) return;
  if (outcome!=="playing") {
    const target=outcome==="won" ? (get("next").hidden?get("reset"):get("next")) : get("undo");
    target.focus({preventScroll:true});
  } else if (buttons.includes(before) && before.disabled) availableForge()?.focus({preventScroll:true});
}
function assign(lane) {
  if (!canAssign(order, choices, lane)) return;
  const before=document.activeElement;
  const previous = evaluate(order, choices).plans[lane].length;
  choices.push(lane);
  const completedMold = previous > evaluate(order, choices).plans[lane].length;
  render(lane, completedMold);
  restoreForgeFocus(before);
}

function buildBelt() {
  get("belt").replaceChildren();
  ingots = order.ore.map((value, i) => {
    const element = document.createElement("li");
    const number = document.createElement("strong");
    number.textContent = value;
    const caption = document.createElement("small");
    element.append(number, caption);
    element.dataset.tide = laneName(i % 2);
    get("belt").append(element);
    return {element, caption};
  });
}

function render(lastLane = null, completedMold = false) {
  const {plans, outcome, i} = evaluate(order, choices);
  const finished = outcome !== "playing";
  get("progress").textContent = i + " / " + order.ore.length;
  get("runProgress").max = order.ore.length;
  get("runProgress").value = i;
  get("currentOre").textContent = finished ? "File arrêtée" : "Lingot " + order.ore[i];
  get("currentTide").textContent = finished ? "Commande " + (outcome === "won" ? "réussie" : "interrompue") :
    "Bonus de marée : +1 " + laneName(i % 2);
  get("currentTide").dataset.tide = finished ? "" : laneName(i % 2);
  ingots.forEach(({element, caption}, k) => {
    element.className = k < i ? "spent" : k === i && !finished ? "current" : "";
    caption.textContent = k < i ? "→ " + laneName(choices[k]) : "+1 " + laneName(k % 2);
    element.setAttribute("aria-label", "Lingot " + (k + 1) + ", valeur " + order.ore[k] +
      (k < i ? ", envoyé à la forge " + laneName(choices[k]) : ", bonus à la forge " + laneName(k % 2)));
    if (k === i && !finished) element.setAttribute("aria-current", "step");
    else element.removeAttribute("aria-current");
  });

  plans.forEach((queue, lane) => {
    const panel = get("lane" + lane);
    const complete = !queue.length;
    const moldCount = order.plans[lane].length;
    const required = order.plans[lane][moldCount - queue.length];
    const over = !complete && queue[0] < 0;
    panel.dataset.state = complete ? "complete" : over ? "overflow" : "active";
    panel.querySelector(".mold-index").textContent = (moldCount - queue.length) + " / " + moldCount + " moulés";
    const meter = panel.querySelector("meter");
    meter.max = complete ? 1 : required;
    meter.value = complete ? 1 : Math.min(required, required - queue[0]);
    panel.querySelector(".mold-value").textContent = complete ? "TERMINÉ" :
      (required - queue[0]) + " / " + required;
    panel.querySelector(".mold-remaining").textContent = complete ? "Moules pleins." :
      over ? "Excès de " + (-queue[0]) : "Encore " + queue[0] + " à verser";
    panel.querySelector(".mold-next").textContent = queue.length > 1 ?
      "Ensuite : " + queue.slice(1).join(", ") : queue.length ? "Dernier moule" : "Forge prête";
    const button = panel.querySelector("button");
    button.disabled = finished || complete;
    button.textContent = "Forge " + laneName(lane) + (button.disabled ? "" : " +" + (order.ore[i] + Number(i % 2 === lane)));
    // A real assignment is the only event animating the casting surface.
    panel.classList.remove("casting");
    if (lastLane === lane) {
      // Restart the short CSS effect even for consecutive choices of one forge.
      void panel.offsetWidth;
      panel.classList.add("casting");
    }
  });
  get("next").hidden = outcome !== "won" || order === orders.at(-1);
  get("undo").disabled = !choices.length;
  get("info").dataset.outcome = outcome;
  const eventText = lastLane === null ? "" : (completedMold ? "Moule " + laneName(lastLane) + " rempli. " : "Lingot versé dans la forge " + laneName(lastLane) + ". ");
  const message = {
    won: order === orders.at(-1) ? "Dernière commande réussie ! Tous les moules sont remplis." : "Commande réussie ! Tous les moules sont remplis.",
    overflow: "Le métal a débordé. Annule ton choix pour reprendre.",
    shortage: "Il manque du métal. Reviens sur tes choix.",
    surplus: "Il reste du métal après le dernier moule. Annule ton choix.",
    invalid: "Recommence cette commande.",
    playing: "La marée ajoute une unité à la forge " + laneName(i % 2) + "."
  };
  get("info").textContent = eventText + message[outcome];
}

function start() {
  order = orders[get("level").selectedIndex] || orders[0];
  choices = [];
  buildBelt();
  render();
}

orders.forEach((_, i) => get("level").add(new Option((i + 1) + " / " + orders.length, i)));
get("level").onchange = start;
get("reset").onclick = start;
get("next").onclick = () => {
  if (evaluate(order, choices).outcome !== "won" || order === orders.at(-1)) return;
  get("level").selectedIndex++;
  start();
  get("level").focus();
};
get("undo").onclick = () => {
  if (!choices.length) return;
  const before=document.activeElement;
  choices.pop();
  render();
  if(before===get("undo") && before.disabled) availableForge()?.focus({preventScroll:true});
};
[0, 1].forEach(i => get("lane" + i).querySelector("button").onclick = () => assign(i));
document.addEventListener("keydown", event => {
  if (event.repeat || event.ctrlKey || event.altKey || event.metaKey ||
      event.shiftKey || /^(SELECT|INPUT|TEXTAREA)$/.test(event.target.tagName) || event.target.isContentEditable ||
      event.target.closest?.("summary,details,a[href],[contenteditable]")) return;
  const lane = ["a", "b"].indexOf(event.key.toLowerCase());
  if (lane !== -1 && canAssign(order, choices, lane)) {
    event.preventDefault();
    assign(lane);
  }
});
start();
