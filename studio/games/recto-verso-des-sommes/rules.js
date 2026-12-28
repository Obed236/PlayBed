/* PlayBed Originals — règles pures, six puzzles de cartes à deux faces. */
(function(root,factory){const r=factory();if(typeof module==="object"&&module.exports)module.exports=r;else root.RectoRules=r;})(typeof globalThis==="object"?globalThis:this,()=>{
 "use strict";
 const LEVELS=Object.freeze([
  ["Premières faces",3,3,[[6,9],[8,7],[1,7],[9,8],[5,3],[1,8],[9,4],[9,5],[8,9]],[20,21,21],[18,21,23],48,32],
  ["Les cartes jumelles",3,3,[[2,7],[9,1],[8,2],[8,6],[8,9],[6,5],[5,7],[4,7],[3,1]],[5,22,12],[15,14,10],16,16],
  ["Grille oblique",3,4,[[1,8],[8,5],[3,5],[2,7],[5,4],[1,8],[5,1],[2,1],[9,5],[4,6],[9,2],[3,4]],[28,16,14],[18,20,8,12],16,0],
  ["Le grand tirage",4,4,[[7,3],[3,6],[5,8],[8,9],[1,4],[4,2],[2,1],[6,7],[5,7],[4,6],[8,6],[2,3],[4,5],[4,2],[3,2],[1,8]],[19,15,23,18],[19,13,18,25],16424,32],
  ["Sommes croisées",4,4,[[6,1],[8,7],[2,7],[2,8],[1,6],[1,7],[9,4],[1,5],[4,8],[5,7],[3,1],[1,7],[8,7],[9,8],[6,5],[2,7]],[18,21,17,23],[22,23,18,16],2048,0],
  ["Le dernier verso",4,4,[[2,6],[5,4],[2,4],[3,5],[7,5],[3,7],[8,6],[9,6],[7,9],[6,3],[1,9],[9,1],[7,6],[4,9],[2,3],[6,7]],[14,31,20,25],[22,24,14,30],0,0]
 ].map(([name,height,width,cards,rows,cols,fixed,initial])=>Object.freeze({name,height,width,
   cards:Object.freeze(cards.map(pair=>Object.freeze(pair))),rows:Object.freeze(rows),cols:Object.freeze(cols),fixed,initial})));
 const face=(mask,index)=>(mask>>index)&1;
 const locked=(level,index)=>!!(level.fixed&(1<<index));
 const fresh=level=>level.initial;
 function valid(level,mask){
   return Number.isInteger(mask)&&mask>=0&&mask<(1<<level.cards.length)&&(mask&level.fixed)===(level.initial&level.fixed);
 }
 function inspect(level,mask){
   if(!valid(level,mask))return {valid:false,won:false,rows:[],cols:[],values:[]};
   const rows=Array(level.height).fill(0),cols=Array(level.width).fill(0),values=[];
   level.cards.forEach((card,i)=>{const v=card[face(mask,i)];values.push(v);rows[Math.floor(i/level.width)]+=v;cols[i%level.width]+=v;});
   return {valid:true,rows,cols,values,won:rows.every((v,i)=>v===level.rows[i])&&cols.every((v,i)=>v===level.cols[i])};
 }
 function flip(level,mask,index){
   if(!valid(level,mask)||!Number.isInteger(index)||index<0||index>=level.cards.length||locked(level,index))return null;
   return mask^(1<<index);
 }
 // Independent row-wise options: respect locked faces and row sums then
 // combine the options against column targets. No stored solution.
 function solve(level,limit=2){
   const options=Array.from({length:level.height},(_,r)=>{
     const choices=[];
     for(let bits=0;bits<(1<<level.width);bits++){
       const mask=bits<<(r*level.width),vals=[];let allowed=true;
       for(let c=0;c<level.width;c++){
         const i=r*level.width+c;
         if(locked(level,i)&&face(mask,i)!==face(level.initial,i)){allowed=false;break;}
         vals.push(level.cards[i][face(mask,i)]);
       }
       if(allowed&&vals.reduce((a,b)=>a+b,0)===level.rows[r])choices.push({mask,vals});
     }
     return choices;
   });
   const answers=[];
   function visit(row,totals,mask){
     if(answers.length>=limit)return;
     if(row===level.height){if(totals.every((v,i)=>v===level.cols[i]))answers.push(mask);return;}
     for(const choice of options[row]){
       const next=totals.map((v,i)=>v+choice.vals[i]);
       if(next.every((v,i)=>v<=level.cols[i]))visit(row+1,next,mask|choice.mask);
     }
   }
   visit(0,Array(level.width).fill(0),0);return answers;
 }
 function hint(level,mask){
   if(!valid(level,mask)||inspect(level,mask).won)return null;
   const answer=solve(level,1)[0];if(answer===undefined)return null;
   const index=level.cards.findIndex((_,i)=>face(mask,i)!==face(answer,i));
   return index<0?null:{index,face:face(answer,index)};
 }
 return Object.freeze({LEVELS,face,locked,fresh,valid,inspect,flip,solve,hint});
});
