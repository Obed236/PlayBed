"use strict";
const assert=require("node:assert/strict");
const r=require("../studio/games/garde-des-caps/rules.js");

const initial=r.emptyBoard();
assert.equal(r.actions(initial,0).length,20);
assert.deepEqual(r.influence([2,null,null,null,null]),[1,2,0,0,0]);
assert.deepEqual(r.influence([null,null,null,null,2]),[0,0,0,2,1]);
assert.deepEqual(r.influence([null,1,0,3,null]),[1,3,7,2,1]);
assert.deepEqual(r.scores(initial,r.maps[0]),[0,0]);
const b=r.place(initial,0,[0,2]);
assert.deepEqual(initial,r.emptyBoard());
assert.equal(r.actions(b,0).length,12);
assert.equal(r.place(b,0,[1,2]),null);
assert.equal(r.place(b,0,[0,0]),null);
for(const move of [null,[9,0],[0,9],[-1,0],[1.5,2],["1",2],[2],[2,2,2]])assert.equal(r.place(b,0,move),null);
assert.equal(r.place(b,3,[1,1]),null);
const mirror=r.place(b,1,[0,2]);
assert.deepEqual(r.scores(mirror,r.maps[0]),[0,0]);
assert.equal(mirror[0][2],mirror[1][2]);

// Independent influence and score oracle; terminal game uses only cap values.
const powers=[[0,5,0],[1,3,1],[2,1,2],[1,2,1]];
function independent(b,w){
  const force=b.map(row=>{
    const f=[0,0,0,0,0];
    row.forEach((v,pos)=>{if(v===null)return;for(let j=0;j<3;j++){const i=pos+j-1;if(i>=0&&i<5)f[i]+=powers[v][j];}});
    return f;
  });
  const result=[0,0];
  for(let i=0;i<5;i++){
    if(force[0][i]>force[1][i])result[0]+=w[i];
    if(force[1][i]>force[0][i])result[1]+=w[i];
  }
  assert.deepEqual(b.map(r.influence),force);
  assert.deepEqual(r.scores(b,w),result);
  return result;
}
function oracle(b,w,side){
  let moves=r.actions(b,side);
  if(!moves.length){
    if(r.actions(b,1-side).length)return oracle(b,w,1-side);
    const [h,z]=independent(b,w);return z-h;
  }
  return (side===1?Math.max:Math.min)(...moves.map(move=>oracle(r.place(b,side,move),w,1-side)));
}
for(const [map,w] of r.maps.entries())for(const starter of [0,1]){
  const cache=new Map();
  function reply(b){
    const key=JSON.stringify(b);
    if(!cache.has(key)){
      const move=r.choose(b,w);
      const legal=r.actions(b,1);
      if(!legal.length)assert.equal(move,null);
      else {
        assert(legal.some(m=>JSON.stringify(m)===JSON.stringify(move)));
        // Confirm exact endgame choices whenever <=3 pieces remain.
        const remaining=8-b.flat().filter(x=>x!==null).length;
        if(remaining<=3)assert.equal(oracle(r.place(b,1,move),w,0),oracle(b,w,1));
      }
      cache.set(key,move);
    }
    const move=cache.get(key);
    return move?r.place(b,1,move):b;
  }
  const distribution={win:0,loss:0,tie:0};
  function path(b){
    const moves=r.actions(b,0);
    for(const move of moves)path(reply(r.place(b,0,move)));
    if(moves.length)return;
    for(const side of b){
      assert.equal(side.filter(v=>v!==null).length,4);
      assert.equal(new Set(side.filter(v=>v!==null)).size,4);
    }
    const [h,z]=independent(b,w);
    distribution[h>z?"win":h<z?"loss":"tie"]++;
  }
  const root=r.emptyBoard();path(starter?reply(root):root);
  assert.equal(Object.values(distribution).reduce((a,v)=>a+v,0),2880);
  assert(distribution.win>0 && distribution.tie>0 && distribution.loss>0);
  assert(distribution.loss>distribution.win); // deliberate play rewarded against competent robot
  console.log("Carte",map+1,"premier",starter?"robot":"joueur",distribution);
}
console.log("Garde des caps: 17280 parcours exhaustifs, score oracle et fin de partie minimax exacts.");
