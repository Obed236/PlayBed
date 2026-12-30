"use strict";
const Kayak = (() => {
  // Gate [column, lower row, direction]. Coordinates start at zero.
  const courses = [
    {limit:26, gates:[[2,2,1],[4,4,-1],[3,6,1]]},
    {limit:34, gates:[[4,2,1],[1,4,1],[3,3,-1],[5,6,1]]},
    {limit:46, gates:[[1,3,1],[4,2,-1],[5,5,1],[2,4,-1],[1,6,1]]}
  ];
  const vectors = [[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1],[1,0],[1,1]];
  function start(level=0) {
    return {level,x:3,y:0,h:0,count:0,turn:0,cost:0,result:"",note:""};
  }
  function step(state, side) {
    if (state.result || ![-1,1].includes(side)) return state;
    const s = {...state, turn:state.turn+1, cost:state.cost+1, note:""};
    const {gates,limit} = courses[s.level];
    s.h = (s.h+side+8)%8;
    function move(dx,dy) {
      const x = s.x+dx, y = s.y+dy;
      if (x<0 || x>6 || y<0 || y>7) {
        s.note = "Bord touché (+1)";
        s.cost++;
        return;
      }
      const [col,row,dir] = gates[s.count];
      if (dy && Math.max(s.y,y)===row) {
        const distance = Math.abs((x+s.x)/2-col);
        if (distance===1) {
          s.cost++;
          s.note = "Piquet touché (+1)";
        } else if (distance<1 && dy===dir) {
          s.count++;
          s.note = "Porte validée";
        }
      }
      s.x=x;
      s.y=y;
    }
    move(...vectors[s.h]);
    if (s.count<gates.length && s.turn%3===0) move(0,1);
    if (s.cost>limit) s.result="Budget dépassé";
    else if (s.count===gates.length) s.result="Victoire";
    else if (s.cost===limit) s.result="Budget épuisé";
    return s;
  }
  return {courses,start,step,vectors};
})();
