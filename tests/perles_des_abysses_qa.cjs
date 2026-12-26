"use strict";
const A=require("../studio/games/perles-des-abysses/rules.js"),assert=require("node:assert/strict");
let states=0, edges=0, wins=0, short=0, stranded=0;
A.levels.forEach((L,index)=>{
 let levelWins=0,optimal=0,paths=[];
 function visit(s,path,spent,pearls){
  states++;assert.deepEqual(s.path,path.map((c,r)=>[r,c]));assert.equal(s.oxygen,L.oxygen-spent);assert.equal(s.pearls,pearls);
  const row=path.length-1,col=path.at(-1)??2;
  const can=s.status==="playing"&&row>=0&&L.oxygen-spent>=path.length;
  assert.equal(A.canSurface(s),can);
  if(s.status!=="playing"){
    assert.equal(s.status,"lost");assert.equal(s.returned,false);assert.ok(L.oxygen-spent<path.length);
    assert.deepEqual(A.moves(s),[]);stranded++;
    assert.strictEqual(A.dive(s,0).state,s);assert.strictEqual(A.surface(s).state,s);
    return;
  }
  if(can){
   const out=A.surface(s),won=pearls>=L.target;
   assert.equal(out.state.status,won?"won":"lost");assert.equal(out.state.returned,true);
   assert.equal(out.state.oxygen,L.oxygen-spent-path.length);
   assert.deepEqual(A.undo(out.state),s);assert.equal(A.canSurface(out.state),false);
   assert.strictEqual(A.surface(out.state).state,out.state);
   if(won){wins++;levelWins++;paths.push(path);}else short++;
   optimal=Math.max(optimal,pearls);
  } else assert.strictEqual(A.surface(s).state,s);
  const legal=[];
  for(let c=0;c<5;c++){
   const cell=L.grid[row+1]?.[c];
   if(cell&&Math.abs(c-col)<=1&&spent+2+cell[1]<=L.oxygen){
    legal.push(c);
    const out=A.dive(s,c);
    const abort=L.oxygen-spent-2-cell[1]<path.length+1;
    assert.equal(out.reason,abort?"stranded":"dived");edges++;
    assert.deepEqual(A.undo(out.state),s);
    visit(out.state,[...path,c],spent+2+cell[1],pearls+cell[0]);
   }else assert.strictEqual(A.dive(s,c).state,s);
  }
  assert.deepEqual(A.moves(s),legal);
 }
 visit(A.start(index),[],0,0);
 assert.ok(levelWins>0&&optimal>L.target);
 console.log(L.name, "objectif",L.target,"optimum",optimal,"routes gagnantes",levelWins, "exemple",paths[0]);
});
assert.ok(stranded&&short&&wins);console.log({states,edges,wins,short,stranded});
