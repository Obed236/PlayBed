(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Reflets = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
const levels = [
  {
    "walls": [
      2,
      12,
      20,
      21,
      22,
      24
    ],
    "start": [
      11,
      13
    ],
    "goal": [
      17,
      18
    ],
    "limit": 7
  },
  {
    "walls": [
      3,
      6,
      8,
      15,
      22,
      24
    ],
    "start": [
      21,
      19
    ],
    "goal": [
      5,
      14
    ],
    "limit": 9
  },
  {
    "walls": [
      9,
      12,
      13,
      16,
      20,
      24
    ],
    "start": [
      23,
      5
    ],
    "goal": [
      14,
      8
    ],
    "limit": 11
  },
  {
    "walls": [
      4,
      6,
      9,
      15,
      19,
      24
    ],
    "start": [
      14,
      0
    ],
    "goal": [
      8,
      18
    ],
    "limit": 13
  },
  {
    "walls": [
      2,
      6,
      7,
      9,
      19,
      24
    ],
    "start": [
      15,
      20
    ],
    "goal": [
      23,
      16
    ],
    "limit": 15
  },
  {
    "walls": [
      0,
      3,
      9,
      13,
      23,
      24
    ],
    "start": [
      17,
      10
    ],
    "goal": [
      8,
      12
    ],
    "limit": 17
  }
];
  const directions = Object.freeze({ArrowUp:[0,-1], ArrowDown:[0,1], ArrowLeft:[-1,0], ArrowRight:[1,0]});
  const result = (level, positions, moves) => positions.every((square,i)=>square===level.goal[i]) ? "won" :
      moves >= level.limit ? "lost" : "playing";
  function start(index=0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Banquise inconnue");
    return {index, positions:[...levels[index].start], history:[], status:"playing"};
  }
  function step(level, square, dx, dy) {
    const x=square%5+dx, y=Math.floor(square/5)+dy;
    if (x<0 || y<0 || x>=5 || y>=5 || level.walls.includes(5*y+x)) return square;
    return 5*y+x;
  }
  function move(state,key) {
    if(state.status!=="playing" || !Object.hasOwn(directions,key)) return {state,reason:"unavailable"};
    const level=levels[state.index], [dx,dy]=directions[key], [a,b]=state.positions;
    const x=step(level,a,dx,dy), y=step(level,b,-dx,dy);
    if(x===y || (x===b && y===a)) return {state,reason:"collision"};
    if(x===a && y===b) return {state,reason:"blocked"};
    const positions=[x,y], history=[...state.history,state.positions];
    return {state:{index:state.index,positions,history,status:result(level,positions,history.length)},reason:"moved"};
  }
  function undo(state) {
    if(!state.history.length) return state;
    const history=state.history.slice(0,-1), positions=[...state.history.at(-1)];
    return {index:state.index,positions,history,status:result(levels[state.index],positions,history.length)};
  }
  return {levels,directions,start,move,undo};
});
