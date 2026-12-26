"use strict";
((root,factory)=>{
  const rules=factory();
  if(typeof module==="object" && module.exports) module.exports=rules;
  else root.GardeCaps=rules;
})(globalThis,()=>{
  const pieces=Object.freeze([
    Object.freeze({name:"Bastion",power:Object.freeze([0,5,0])}),
    Object.freeze({name:"Vigie",power:Object.freeze([1,3,1])}),
    Object.freeze({name:"Relais",power:Object.freeze([2,1,2])}),
    Object.freeze({name:"Fanal",power:Object.freeze([1,2,1])})
  ]);
  const caps=Object.freeze(["Nord","Dune","Anse","Roc","Sud"]);
  const maps=Object.freeze([[2,3,5,3,2],[4,2,3,2,4],[1,5,3,5,1]].map(Object.freeze));
  function emptyBoard() {return [Array(5).fill(null),Array(5).fill(null)];}
  function influence(side) {
    return caps.map((_,i)=>side.reduce((sum,id,j)=>{
      if(id===null || Math.abs(i-j)>1) return sum;
      return sum+pieces[id].power[i-j+1];
    },0));
  }
  function scores(b,weights) {
    const [a,z]=b.map(influence);
    return [a,z].map((row,side)=>row.reduce((sum,v,i)=>
      sum+(v>(side===0?z:a)[i]?weights[i]:0),0));
  }
  function actions(b,side) {
    const out=[];
    pieces.forEach((_,id)=>{
      if(!b[side].includes(id)) b[side].forEach((value,i)=>{
        if(value===null) out.push([id,i]);
      });
    });
    return out;
  }
  function place(b,side,move) {
    if(!Array.isArray(move) || move.length!==2 || ![0,1].includes(side)) return null;
    const [id,i]=move;
    if(!Number.isInteger(id) || id<0 || id>=pieces.length ||
       !Number.isInteger(i) || i<0 || i>=caps.length ||
       b[side][i]!==null || b[side].includes(id)) return null;
    const next=b.map(row=>row.slice());
    next[side][i]=id;
    return next;
  }
  function evaluate(b,weights,terminal=false) {
    const [a,z]=scores(b,weights);
    if(terminal) return 100*(z-a);
    const [left,right]=b.map(influence);
    return 100*(z-a)+right.reduce((s,v,i)=>s+Math.sign(v-left[i])*Math.min(3,Math.abs(v-left[i])),0);
  }
  function search(b,weights,side,depth,alpha=-Infinity,beta=Infinity) {
    const moves=actions(b,side);
    if(!moves.length) {
      // Only a side that has spent all four pieces can pass.
      if(actions(b,1-side).length) return search(b,weights,1-side,depth,alpha,beta);
      return evaluate(b,weights,true);
    }
    if(!depth) return evaluate(b,weights);
    const ordered=moves.map(move=>{
      const next=place(b,side,move);
      return {move,next,estimate:evaluate(next,weights)};
    }).sort((a,z)=>(side===1?z.estimate-a.estimate:a.estimate-z.estimate));
    let best=side===1?-Infinity:Infinity;
    for(const {next} of ordered) {
      const value=search(next,weights,1-side,depth-1,alpha,beta);
      if(side===1){best=Math.max(best,value);alpha=Math.max(alpha,best);}
      else{best=Math.min(best,value);beta=Math.min(beta,best);}
      if(beta<=alpha) break;
    }
    return best;
  }
  function choose(b,weights) {
    const moves=actions(b,1);
    // Exact endgame; a four-ply lookahead earlier keeps touch response snappy.
    const remain=4-b[0].filter(v=>v!==null).length+4-b[1].filter(v=>v!==null).length;
    const depth=remain<=3?remain:remain<=5?2:4;
    let best=-Infinity,choice=null;
    const ordered=moves.map(move=>{
      const next=place(b,1,move);
      return {move,next,estimate:evaluate(next,weights)};
    }).sort((a,z)=>z.estimate-a.estimate);
    for(const {move,next} of ordered) {
      const value=search(next,weights,0,depth-1,best,Infinity);
      if(value>best){best=value;choice=move;}
    }
    return choice;
  }
  return Object.freeze({pieces,caps,maps,emptyBoard,influence,scores,actions,place,choose});
});
