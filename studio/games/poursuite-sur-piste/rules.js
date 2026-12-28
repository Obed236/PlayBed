"use strict";
const Piste = (() => {
  const starts = [[25,25,25,25],[28,21,26,22],[30,22,28,20]];
  const targets = [132,130,128];
  const speeds = [
    {name:"Souple", seconds:18, cost:[4,2,1,1]},
    {name:"Train", seconds:16, cost:[6,3,2,2]},
    {name:"Sprint", seconds:14, cost:[9,5,4,4]}
  ];
  function start(level = 0) {
    return {level, lap:0, time:0, team:starts[level].map((energy,id)=>({id,energy})), result:""};
  }
  function turn(state, pace, relay) {
    if (state.result) return state;
    const speed = speeds[pace];
    const line = state.team.slice();
    if (relay) line.push(line.shift());
    // Each rider has committed to the effort before any gaps open.
    const riders = line.map(({id,energy},i)=>({id,energy:energy-speed.cost[i]}));
    const team = riders.filter(r=>r.energy >= 0);
    const lap = state.lap+1, time = state.time+speed.seconds;
    const result = team.length < 3 ? "drop" :
      lap < 8 ? "" : time <= targets[state.level] ? "win" : "late";
    return {level:state.level,lap,time,team,result};
  }
  return {start,turn,speeds,targets,starts};
})();
if (typeof module !== "undefined") module.exports = Piste;
