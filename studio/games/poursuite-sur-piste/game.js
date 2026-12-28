"use strict";
const el = id => document.getElementById(id);
const buttons = [...el("paces").children];
const names = ["Alix","Bao","Cléo","Dany"];
const colors = ["#d4fc86","#84e1ff","#ffc680","#fcb4e6"];
let race, relay;
function reset() {
  race = Piste.start(Number(el("level").value));
  relay = false;
  render();
}
function render() {
  const {team,time,level,lap,result} = race;
  const target = Piste.targets[level];
  el("clock").textContent = time+" s / "+target+" s";
  el("goal").textContent = "TOURS  "+lap+" / 8";
  const line = team.slice();
  if (relay) line.push(line.shift());
  const messages = {
    drop:"Équipe incomplète ! Il faut trois arrivants.",
    late:"Hors délai de "+(time-target)+" s. Essaie un relais plus tôt.",
    win:level === 2 ? "Victoire en finale !" : "Qualifié ! Choisis l’épreuve suivante."
  };
  el("status").textContent = messages[result] || (names[line[0].id]+" en tête · "+(target-time)+" s pour "+(8-lap)+" tour(s)");
  el("team").replaceChildren();
  el("markers").replaceChildren();
  const lane = el("lane"), length = lane.getTotalLength();
  line.forEach(({id,energy},i)=>{
    const row = document.createElement("div");
    const label = document.createElement("span");
    label.textContent = (i+1)+" · "+names[id];
    label.style.color = colors[id];
    const meter = document.createElement("meter");
    meter.max = Piste.starts[level][id];
    meter.value = energy;
    meter.setAttribute("aria-label","Énergie de "+names[id]);
    row.append(label,meter,String(energy));
    el("team").append(row);
    const dot = document.createElementNS("http://www.w3.org/2000/svg","circle");
    const point = lane.getPointAtLength((length+length*lap/8-i*15)%length);
    for(const [key,value] of Object.entries({cx:point.x,cy:point.y,r:6,fill:colors[id],stroke:"#081e26"}))
      dot.setAttribute(key,value);
    el("markers").append(dot);
  });
  el("relay").disabled = !!result;
  el("relay").setAttribute("aria-pressed",String(relay));
  el("relay").textContent = relay ? "Annuler le relais" : "Passer le relais";
  buttons.forEach((button,i)=>{
    const speed = Piste.speeds[i];
    const lost = line.filter((r,j)=>r.energy < speed.cost[j]).length;
    button.textContent = speed.name+"\n"+speed.seconds+" s"+(lost ? " (−"+lost+")" : "");
    button.disabled = !!result;
  });
}
buttons.forEach((button,i)=>button.onclick = ()=>{
  race = Piste.turn(race,i,relay);
  relay = false;
  render();
  if (race.result) el("reset").focus();
});
el("relay").onclick = ()=>{relay = !relay;render();};
el("reset").onclick = reset;
el("level").onchange = reset;
reset();
