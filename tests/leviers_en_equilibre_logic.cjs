const assert=require("node:assert/strict");
const R=require("../studio/games/leviers-en-equilibre/rules.js");
// Independent oracle: fill unassigned slots globally, no per-beam solver or
// product inspector until the independent answer has been established.
function oracle(level){
 const board=level.fixed.flat(),empty=[],used=new Set();
 board.forEach((v,i)=>{if(v)used.add(v);else empty.push(i);});
 let count=0,solution=null,nodes=0;
 function visit(i){
   nodes++;
   if(i===empty.length){
     for(let r=0;r<level.targets.length;r++){
       const [a,b,c,d]=board.slice(4*r,4*r+4);
       if(3*a+b!==c+2*d||a+b+c+d!==level.targets[r])return;
     }
     count++;solution=Array.from({length:level.targets.length},(_,r)=>board.slice(4*r,4*r+4));return;
   }
   for(let v=1;v<=level.count;v++)if(!used.has(v)){
     board[empty[i]]=v;used.add(v);visit(i+1);used.delete(v);board[empty[i]]=0;
   }
 }
 visit(0);return {count,solution,nodes};
}
assert.equal(R.LEVELS.length,6);
for(const level of R.LEVELS){
 const initial=R.fresh(level),snap=JSON.stringify(initial);
 assert(R.valid(level,initial));assert(!R.inspect(level,initial).won);
 const truth=oracle(level);
 assert.equal(truth.count,1,level.name);
 assert.deepEqual(R.solve(level),[truth.solution]);assert(R.inspect(level,truth.solution).won);
 assert.equal(JSON.stringify(initial),snap);
 let grid=initial;
 for(let r=0;r<grid.length;r++)for(let s=0;s<4;s++){
   if(level.fixed[r][s]){
     assert.equal(R.put(level,grid,r,s,0),null);continue;
   }
   const hint=R.hint(level,grid);assert(hint);
   assert(R.available(level,grid).includes(truth.solution[r][s]));
   const next=R.put(level,grid,r,s,truth.solution[r][s]);assert(next);
   assert.equal(grid[r][s],0);grid=next;
 }
 assert.deepEqual(grid,truth.solution);assert(R.inspect(level,grid).won);
 assert.equal(R.hint(level,grid),null);assert.deepEqual(R.available(level,grid),[]);
 const open=level.fixed.flat().findIndex(v=>!v),r=Math.floor(open/4),s=open%4;
 const removed=R.put(level,grid,r,s,0);assert(removed);assert(!R.inspect(level,removed).won);
 assert.equal(R.put(level,removed,r,s,-1),null);assert.equal(R.put(level,removed,r,s,level.count+1),null);
 assert.equal(R.put(level,removed,r,s,0),null);
 const duplicate=R.fresh(level);for(let i=0;i<duplicate.length;i++)for(let j=0;j<4;j++)if(!level.fixed[i][j])duplicate[i][j]=1;
 assert(!R.valid(level,duplicate));assert(!R.inspect(level,duplicate).won);
 assert.deepEqual(R.available(level,duplicate),[]);
 const wrong=R.available(level,initial).find(v=>v!==truth.solution[r][s]);
 const bad=R.put(level,initial,r,s,wrong);
 assert(bad);assert.deepEqual(R.hint(level,bad),{row:r,slot:s,kind:"remove",value:wrong});
 console.log(level.name, "solution unique",truth.nodes,"noeuds indépendants");
}
console.log("6/6 solutions uniques, stock, immutabilité, contraintes, indice, victoire.");
