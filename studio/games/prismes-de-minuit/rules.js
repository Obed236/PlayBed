(function (root,factory) {
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Prismes=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
const maps = [
  {"row": 0, "exit": [3, -1], "mirrors": [0, 18, 21], "initial": [1, 0, 1], "gems": [15, 19, 20]},
  {"row": 1, "exit": [6, 5], "mirrors": [6, 12, 14, 32], "initial": [1, 0, 0, 0], "gems": [26, 33, 34]},
  {"row": 2, "exit": [1, 6], "mirrors": [1, 3, 14, 26, 27], "initial": [1, 1, 0, 0, 1], "gems": [15, 25, 31]},
  {"row": 0, "exit": [-1, 5], "mirrors": [2, 8, 10, 15, 16, 33], "initial": [0, 0, 0, 0, 1, 1], "gems": [0, 9, 21]},
  {"row": 2, "exit": [5, 6], "mirrors": [4, 5, 16, 18, 23, 24, 29], "initial": [1, 1, 1, 1, 1, 0, 0], "gems": [20, 21, 35]},
  {"row": 4, "exit": [6, 5], "mirrors": [7, 8, 12, 14, 18, 21, 27, 31], "initial": [1, 0, 1, 1, 1, 0, 1, 0], "gems": [24, 25, 35]}
];
  const coord=p=>"ABCDEF"[p%6]+(1+Math.floor(p/6));
  function trace(map,bits) {
    if(!Array.isArray(bits)||bits.length!==map.mirrors.length||bits.some(bit=>bit!==0&&bit!==1))throw new RangeError("Orientation inconnue");
    let x=0,y=map.row,dx=1,dy=0;
    const seen=new Set(),path=[];
    while(x>=0&&x<6&&y>=0&&y<6){
      const key=[x,y,dx,dy].join();
      if(seen.has(key))return {path,hit:false,loop:true,active:map.gems.filter(p=>path.includes(p)),won:false};
      seen.add(key);
      const pos=y*6+x;
      path.push(pos);
      const index=map.mirrors.indexOf(pos);
      if(index>=0)[dx,dy]=bits[index]?[dy,dx]:[-dy,-dx];
      x+=dx;y+=dy;
    }
    const hit=x===map.exit[0]&&y===map.exit[1],active=map.gems.filter(p=>path.includes(p));
    return {path,hit,loop:false,x,y,active,won:hit&&active.length===map.gems.length};
  }
  function start(index=0){
    if(!Number.isInteger(index)||!maps[index])throw new RangeError("Chambre inconnue");
    const bits=[...maps[index].initial];
    return {index,bits,turns:0,ray:trace(maps[index],bits)};
  }
  function rotate(state,index){
    if(state.ray.won||!Number.isInteger(index)||index<0||index>=state.bits.length)return state;
    const bits=state.bits.slice();bits[index]^=1;
    return {index:state.index,bits,turns:state.turns+1,ray:trace(maps[state.index],bits)};
  }
  return {maps,coord,trace,start,rotate};
});
