"use strict";
const orders = [
  {
    "ore": [
      4,
      7,
      7,
      8,
      2,
      2
    ],
    "plans": [
      [
        10
      ],
      [
        24
      ]
    ]
  },
  {
    "ore": [
      5,
      2,
      4,
      6,
      5,
      2,
      4,
      3
    ],
    "plans": [
      [
        12,
        11
      ],
      [
        7,
        7
      ]
    ]
  },
  {
    "ore": [
      7,
      2,
      3,
      7,
      3,
      3,
      2,
      2,
      3,
      6
    ],
    "plans": [
      [
        19,
        8
      ],
      [
        9,
        10
      ]
    ]
  },
  {
    "ore": [
      2,
      6,
      4,
      8,
      4,
      6,
      3,
      2,
      5,
      2,
      6,
      7
    ],
    "plans": [
      [
        8,
        10,
        13
      ],
      [
        16,
        7,
        9
      ]
    ]
  },
  {
    "ore": [
      4,
      2,
      8,
      6,
      3,
      8,
      7,
      2,
      4,
      5,
      3,
      7,
      6,
      5
    ],
    "plans": [
      [
        13,
        15,
        11
      ],
      [
        11,
        16,
        12
      ]
    ]
  }
];
const get = id=>document.getElementById(id);
let order, choices;
function replay() {
  const plans = order.plans.map(row=>row.slice());
  let overflow = false;
  choices.forEach((lane,i)=>{
    const value = order.ore[i] + Number(i%2===lane);
    plans[lane][0] -= value;
    if (plans[lane][0]===0) plans[lane].shift();
    else if (plans[lane][0]<0) overflow = true;
  });
  return {plans, overflow, won:plans.every(row=>!row.length), i:choices.length};
}
function assign(lane) {
  const {plans,overflow,won} = replay();
  if (overflow || won || !plans[lane].length) return;
  choices.push(lane);
  render();
}
function render() {
  const {plans,overflow,won,i} = replay();
  const finished = won || overflow || i===order.ore.length;
  get("progress").textContent = i+" / "+order.ore.length+" lingots";
  get("belt").replaceChildren();
  order.ore.forEach((value,k)=>{
    const metal = document.createElement("li");
    metal.textContent = value;
    metal.className = k<i ? "spent" : k===i ? "current" : "";
    const caption = document.createElement("small");
    caption.textContent = k<i ? "→ "+("AB"[choices[k]]) : "+1 "+("AB"[k%2]);
    metal.append(caption);
    if(k===i) metal.setAttribute("aria-current","step");
    get("belt").append(metal);
  });
  plans.forEach((queue,lane)=>{
    const panel = get("lane"+lane);
    const required = order.plans[lane].at(-queue.length);
    panel.querySelector("meter").max = queue.length ? required : 1;
    panel.querySelector("meter").value = queue.length ? Math.min(required,required-queue[0]) : 1;
    panel.querySelector("b").textContent = !queue.length ? "Terminé" :
      queue[0]<0 ? "Excès de "+(-queue[0]) : "Reste "+queue[0]+" sur "+required;
    panel.querySelector("p").textContent = queue.length>1 ? "Ensuite : "+queue.slice(1).join(", ") :
       queue.length ? "Dernier moule" : "Tous les moules sont pleins.";
    const button = panel.querySelector("button");
    button.disabled = finished || !queue.length;
    button.textContent = "Forge "+"AB"[lane]+(button.disabled ? "" : " +"+(order.ore[i]+Number(i%2===lane)));
  });
  get("next").hidden = !won || order===orders.at(-1);
  get("undo").disabled = !choices.length;
  get("info").textContent = won ? "Commande parfaite ! Tous les moules sont remplis." :
    overflow ? "Le métal a débordé. Annule ton choix pour reprendre." :
    finished ? "Il manque du métal. Reviens sur tes choix." :
    "La marée ajoute une unité à la forge "+"AB"[i%2]+".";
}
function start() {
  order = orders[get("level").selectedIndex];
  choices = [];
  render();
}
orders.forEach((_,i)=>get("level").add(new Option("Commande "+(i+1),i)));
get("level").onchange = start;
get("reset").onclick = start;
get("next").onclick = ()=>{get("level").selectedIndex++;start();get("level").focus();};
get("undo").onclick = ()=>{ choices.pop();render(); };
[0,1].forEach(i=>get("lane"+i).querySelector("button").onclick=()=>assign(i));
document.addEventListener("keydown",event=>{
  if (event.repeat || event.ctrlKey || event.altKey || event.metaKey || event.target.tagName==="SELECT") return;
  const lane = ["a","b"].indexOf(event.key.toLowerCase());
  if (lane!==-1) assign(lane);
});
start();
