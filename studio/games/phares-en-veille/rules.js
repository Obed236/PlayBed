/* PlayBed Originals — puzzle d'éclairage. Règles pures et grilles originales. */
(function(root,factory){const r=factory();if(typeof module==="object"&&module.exports)module.exports=r;else root.PhareRules=r;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const DIRECTIONS=[[1,0],[-1,0],[0,1],[0,-1]];
 const count=v=>{let n=0;while(v){v&=v-1;n++;}return n;};
 function build(name,rows){
   const size=rows.length,grid=rows.join("").split(""),opens=[],index=Array(grid.length).fill(-1);
   grid.forEach((v,i)=>{if(v==="."){index[i]=opens.length;opens.push(i);}});
   const inside=(y,x)=>y>=0&&y<size&&x>=0&&x<size;
   const visibility=opens.map((cell,j)=>{
     let mask=1<<j;const y=Math.floor(cell/size),x=cell%size;
     for(const [dy,dx] of DIRECTIONS){
       let a=y+dy,b=x+dx;
       while(inside(a,b)&&index[a*size+b]>=0){mask|=1<<index[a*size+b];a+=dy;b+=dx;}
     }return mask;
   });
   const clues=[];grid.forEach((v,cell)=>{
     if(!/^[0-4]$/.test(v))return;
     const y=Math.floor(cell/size),x=cell%size;let mask=0;
     for(const [dy,dx] of DIRECTIONS){const a=y+dy,b=x+dx;if(inside(a,b)&&index[a*size+b]>=0)mask|=1<<index[a*size+b];}
     clues.push(Object.freeze({cell,mask,target:Number(v)}));
   });
   return Object.freeze({name,size,grid:Object.freeze(grid),opens:Object.freeze(opens),index:Object.freeze(index),visibility:Object.freeze(visibility),clues:Object.freeze(clues),all:(1<<opens.length)-1});
 }
 const LEVELS=Object.freeze([
   ["Anse calme",["..2.","...#","2#.#","..2."]],
   ["Le chenal",["....","..4.",".4..","#..0"]],
   ["Rochers clairs",["....1",".2.##","#....","##..3",".###."]],
   ["Passe nocturne",["....0","1..2.",".1...",".#.#.",".#.##"]],
   ["Grande jetée",["###..#","..3..#","...##.",".##...","#.2.#0","####.."]],
   ["Cap au matin",["..#..#","1#..1.",".....#","#1#1.#","##1#..",".....#"]]
 ].map(([name,rows])=>build(name,rows)));
 const fresh=()=>({lamps:0,marks:0});
 function valid(level,state){
   return !!state&&Number.isInteger(state.lamps)&&Number.isInteger(state.marks)&&state.lamps>=0&&state.marks>=0&&state.lamps<=level.all&&state.marks<=level.all&&!(state.lamps&state.marks);
 }
 function inspect(level,state){
   if(!valid(level,state))return {valid:false,won:false,lit:0,conflicts:0,clues:[]};
   let lit=0,conflicts=0;
   level.visibility.forEach((mask,i)=>{
     const bit=1<<i;if(!(state.lamps&bit))return;
     lit|=mask;const other=(mask&state.lamps)&~bit;
     if(other)conflicts|=bit|other;
   });
   const clues=level.clues.map(c=>({...c,count:count(state.lamps&c.mask),exact:count(state.lamps&c.mask)===c.target}));
   return {valid:true,lit,litCount:count(lit),conflicts,clues,won:lit===level.all&&!conflicts&&clues.every(c=>c.exact)};
 }
 function cycle(level,state,cell){
   if(!valid(level,state)||!Number.isInteger(cell)||cell<0||cell>=level.grid.length||level.index[cell]<0)return null;
   const bit=1<<level.index[cell];
   if(state.lamps&bit)return {lamps:state.lamps&~bit,marks:state.marks|bit};
   if(state.marks&bit)return {lamps:state.lamps,marks:state.marks&~bit};
   return {lamps:state.lamps|bit,marks:state.marks};
 }
 // Branch on candidate lamps, prune a numbered rock's attainable count
 // and unlit cells that can no longer be illuminated by any candidate.
 function solve(level,limit=2){
   const solutions=[];
   function visit(left,lamps,lit){
     if(solutions.length>=limit)return;
     for(const c of level.clues){
       const have=count(lamps&c.mask);
       if(have>c.target||have+count(left&c.mask)<c.target)return;
     }
     for(let i=0;i<level.opens.length;i++)if(!(lit&(1<<i))&&!(left&level.visibility[i]))return;
     if(!left){if(lit===level.all)solutions.push(lamps);return;}
     const bit=left&-left,i=31-Math.clz32(bit),mask=level.visibility[i];
     visit(left^bit,lamps,lit);
     visit(left&~mask,lamps|bit,lit|mask);
   }
   visit(level.all,0,0);return solutions;
 }
 function hint(level,state){
   if(!valid(level,state)||inspect(level,state).won)return null;
   const answer=solve(level,1)[0];if(answer===undefined)return null;
   const extra=state.lamps&~answer;
   if(extra){const i=31-Math.clz32(extra&-extra);return {cell:level.opens[i],kind:"remove"};}
   const missing=answer&~state.lamps;
   if(missing){const i=31-Math.clz32(missing&-missing);return {cell:level.opens[i],kind:"place"};}
   return null;
 }
 return Object.freeze({LEVELS,fresh,valid,inspect,cycle,solve,hint,count});
});
