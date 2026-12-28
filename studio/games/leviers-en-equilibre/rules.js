/* PlayBed Originals — règles pures du puzzle. Aucune entrée/sortie. */
(function(root,factory){
  const rules=factory();
  if(typeof module==="object"&&module.exports)module.exports=rules;
  else root.LeverRules=rules;
})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const DISTANCES=Object.freeze([-3,-1,1,2]);
 const LEVELS=Object.freeze([
  ["Les premiers poids",[26,10],[[5,0,0,8],[0,1,2,0]]],
  ["Deux charges",[23,13],[[0,0,8,5],[0,0,7,0]]],
  ["La traverse",[14,22],[[0,0,0,2],[0,0,0,4]]],
  ["Trois leviers",[26,28,24],[[0,2,11,6],[5,0,0,12],[0,0,9,0]]],
  ["Charges croisées",[22,37,19],[[3,8,0,0],[0,0,0,11],[0,9,0,7]]],
  ["Le grand atelier",[23,28,27],[[0,0,0,5],[0,0,10,0],[0,0,6,11]]]
 ].map(([name,targets,fixed])=>Object.freeze({name,targets:Object.freeze(targets),
     fixed:Object.freeze(fixed.map(row=>Object.freeze(row))),count:fixed.length*4})));
 const copy=grid=>grid.map(row=>row.slice());
 const fresh=level=>copy(level.fixed);
 function valid(level,grid){
   if(!Array.isArray(grid)||grid.length!==level.fixed.length)return false;
   const used=new Set();
   return grid.every((row,i)=>Array.isArray(row)&&row.length===4&&row.every((value,j)=>{
     if(!Number.isInteger(value)||value<0||value>level.count||
        (level.fixed[i][j]&&value!==level.fixed[i][j]))return false;
     if(!value)return true;
     if(used.has(value))return false;
     used.add(value);return true;
   }));
 }
 function beam(row,target){
   const left=3*row[0]+row[1],right=row[2]+2*row[3],load=row.reduce((a,b)=>a+b,0);
   const full=row.every(v=>v>0);
   return {left,right,load,target,full,balanced:full&&left===right&&load===target};
 }
 function inspect(level,grid){
   if(!valid(level,grid))return {valid:false,won:false,placed:0,beams:[]};
   const beams=grid.map((row,i)=>beam(row,level.targets[i]));
   return {valid:true,beams,placed:grid.flat().filter(Boolean).length,won:beams.every(b=>b.balanced)};
 }
 function available(level,grid){
   if(!valid(level,grid))return [];
   const used=new Set(grid.flat());
   return Array.from({length:level.count},(_,i)=>i+1).filter(v=>!used.has(v));
 }
 function put(level,grid,row,slot,value){
   if(!valid(level,grid)||!Number.isInteger(row)||row<0||row>=grid.length||
      !Number.isInteger(slot)||slot<0||slot>=4||level.fixed[row][slot]||
      !Number.isInteger(value)||value<0||value>level.count||grid[row][slot]===value)return null;
   if(value&&!available(level,grid).includes(value))return null;
   const next=copy(grid);next[row][slot]=value;return next;
 }
 // Solve row by row using load and torque, then consume the common stock.
 // This is a bounded search over the finite level, not a stored answer.
 function solve(level,limit=2){
   const choices=level.fixed.map((fixed,i)=>{
     const rows=[];
     function build(row,used){
       if(row.length===4){if(beam(row,level.targets[i]).balanced)rows.push(row);return;}
       const locked=fixed[row.length];
       for(let v=1;v<=level.count;v++){
         if((locked&&v!==locked)||used.has(v))continue;
         build([...row,v],new Set([...used,v]));
       }
     }
     build([],new Set());return rows;
   });
   const answers=[];
   function visit(i,used,path){
     if(answers.length>=limit)return;
     if(i===choices.length){answers.push(path);return;}
     for(const row of choices[i])if(row.every(v=>!used.has(v)))
       visit(i+1,new Set([...used,...row]),[...path,row]);
   }
   visit(0,new Set(),[]);return answers;
 }
 function hint(level,grid){
   if(!valid(level,grid)||inspect(level,grid).won)return null;
   const answer=solve(level,1)[0];if(!answer)return null;
   for(let r=0;r<grid.length;r++)for(let s=0;s<4;s++)
     if(grid[r][s]&&grid[r][s]!==answer[r][s])return {row:r,slot:s,kind:"remove",value:grid[r][s]};
   for(let r=0;r<grid.length;r++)for(let s=0;s<4;s++)
     if(!grid[r][s])return {row:r,slot:s,kind:"place",value:answer[r][s]};
   return null;
 }
 return Object.freeze({DISTANCES,LEVELS,fresh,valid,beam,inspect,available,put,solve,hint});
});
