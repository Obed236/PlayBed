(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.AtelierDesPlis=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const sides=Object.freeze(["left","right","top","bottom"]);
  const levels=Object.freeze([
    {name:"Première trace",size:4,folds:1,punches:1,target:[5,6]},
    {name:"Fenêtre centrale",size:4,folds:2,punches:1,target:[5,6,9,10]},
    {name:"Coin de carnet",size:4,folds:2,punches:1,target:[8,9,12,13]},
    {name:"Frise brisée",size:4,folds:2,punches:2,target:[2,3,6,7,14,15]},
    {name:"Deux échos",size:6,folds:2,punches:1,target:[0,3,6,9]},
    {name:"Deux rivages",size:6,folds:2,punches:2,target:[2,5,15,16,21,22,32,35]},
    {name:"Rosace décalée",size:6,folds:3,punches:1,target:[12,13,16,17,30,31,34,35]},
    {name:"Dentelle finale",size:6,folds:3,punches:2,target:[2,3,20,21,24,29,30,35]}
  ].map(level=>Object.freeze({...level,target:Object.freeze(level.target)})));
  const byIndex=(a,b)=>a-b;
  function start(index=0){
    if(!Number.isInteger(index)||!levels[index])throw new RangeError("Niveau inconnu");
    const {size}=levels[index];
    return {index,rows:size,cols:size,cells:Array.from({length:size*size},(_,i)=>[i]),
      folds:0,punches:0,holes:[],punched:[],status:"playing",last:null,history:[]};
  }
  function legalFolds(state){
    if(state.status!=="playing"||state.punches||state.folds>=levels[state.index].folds)return [];
    return sides.flatMap(side=>Array.from({length:Math.floor((side==="left"||side==="right"?state.cols:state.rows)/2)},
      (_,i)=>({side,depth:i+1})));
  }
  function geometry(state,side,depth){
    const horizontal=side==="left"||side==="right", leading=side==="left"||side==="top";
    const dim=horizontal?state.cols:state.rows, boundary=leading?depth:dim-depth;
    const rows=state.rows-(horizontal?0:depth),cols=state.cols-(horizontal?depth:0);
    const moving=[],receiving=[],dest=[];
    for(let i=0;i<state.cells.length;i++){
      const r=Math.floor(i/state.cols),c=i%state.cols,axis=horizontal?c:r;
      const isMoving=leading?axis<boundary:axis>=boundary;
      let target=isMoving?2*boundary-1-axis:axis;
      if(isMoving){
        moving.push(i);
        receiving.push(horizontal?r*state.cols+target:target*state.cols+c);
      }
      if(leading)target-=depth;
      const rr=horizontal?r:target,cc=horizontal?target:c;
      dest.push(rr*cols+cc);
    }
    return {rows,cols,moving,receiving,dest};
  }
  function preview(state,side,depth){
    if(!legalFolds(state).some(move=>move.side===side&&move.depth===depth))return null;
    return geometry(state,side,depth);
  }
  function next(state,change){
    const {history,...old}=state;
    return {...old,...change,history:[...history,old]};
  }
  function fold(state,side,depth){
    const shape=preview(state,side,depth);
    if(!shape)return {state,reason:"refused"};
    const cells=Array.from({length:shape.rows*shape.cols},()=>[]);
    for(let i=0;i<state.cells.length;i++)cells[shape.dest[i]].push(...state.cells[i]);
    cells.forEach(stack=>stack.sort(byIndex));
    return {state:next(state,{rows:shape.rows,cols:shape.cols,cells,folds:state.folds+1,
      last:{type:"fold",side,depth}}),reason:"fold"};
  }
  function matching(state){
    const target=new Set(levels[state.index].target);
    return {correct:state.holes.filter(i=>target.has(i)).length,extra:state.holes.filter(i=>!target.has(i)).length,total:target.size};
  }
  function punch(state,index){
    const level=levels[state.index];
    if(state.status!=="playing"||!Number.isInteger(index)||index<0||index>=state.cells.length||
       state.punches>=level.punches||state.punched.includes(index))return {state,reason:"refused"};
    const added=state.cells[index];
    const holes=[...state.holes,...added].sort(byIndex),punches=state.punches+1;
    const target=new Set(level.target),extra=holes.some(i=>!target.has(i));
    const status=extra?"lost":holes.length===target.size?"won":punches===level.punches?"lost":"playing";
    return {state:next(state,{holes,punches,punched:[...state.punched,index],status,
      last:{type:"punch",index,count:added.length,extra}}),reason:status==="playing"?"punch":status};
  }
  function undo(state){
    if(!state.history.length)return {state,reason:"refused"};
    return {state:{...state.history[state.history.length-1],history:state.history.slice(0,-1)},reason:"undo"};
  }
  return Object.freeze({levels,start,legalFolds,preview,fold,punch,matching,undo});
});
