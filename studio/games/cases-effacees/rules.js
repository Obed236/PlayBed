(function(root){
  'use strict';
  const LEVELS=Object.freeze([
    [4,'Premiers doublons',[3,2,1,1,2,3,4,3,2,3,2,3,1,4,3,2]],
    [4,'Coins voisins',[4,4,3,3,2,3,4,3,3,2,1,4,4,4,2,2]],
    [5,'Chemins clairs',[1,2,5,4,2,3,5,3,2,3,3,2,1,3,5,5,4,5,1,3,2,5,3,5,2]],
    [5,'Les croisements',[2,2,5,1,4,5,1,3,2,5,2,5,1,4,2,4,2,3,1,1,1,1,2,3,3]],
    [6,'Place ouverte',[4,2,5,6,4,1,4,5,5,1,6,5,6,4,4,2,2,5,1,4,2,5,2,3,5,1,2,1,3,6,2,2,1,3,3,4]],
    [6,'Dernier passage',[4,6,1,1,4,6,2,3,6,5,6,1,2,4,2,6,3,5,1,5,3,2,3,5,6,2,5,6,2,3,4,2,3,1,2,6]]
  ].map(([size,name,values])=>Object.freeze({size,name,values:Object.freeze(values)})));
  const valid=(level,i)=>Number.isInteger(i)&&i>=0&&i<level.values.length;
  function neighbors(level,i){
    const n=level.size,r=Math.floor(i/n),c=i%n,near=[];
    if(r>0)near.push(i-n);if(r<n-1)near.push(i+n);
    if(c>0)near.push(i-1);if(c<n-1)near.push(i+1);
    return near;
  }
  function inspect(level,marks){
    const n=level.size,duplicates=[],adjacent=[],clear=[];
    for(let i=0;i<marks.length;i++){
      if(marks[i]===1){for(const j of neighbors(level,i))if(j>i&&marks[j]===1)adjacent.push([i,j]);continue;}
      clear.push(i);
      for(let j=i+1;j<marks.length;j++){
        if(marks[j]!==1&&level.values[i]===level.values[j]&&(Math.floor(i/n)===Math.floor(j/n)||i%n===j%n))duplicates.push([i,j]);
      }
    }
    const seen=new Set(clear.length?[clear[0]]:[]),stack=[...seen];
    while(stack.length){for(const j of neighbors(level,stack.pop()))if(marks[j]!==1&&!seen.has(j)){seen.add(j);stack.push(j);}}
    const disconnected=clear.filter(i=>!seen.has(i)),connected=clear.length>0&&disconnected.length===0;
    return {duplicates,adjacent,disconnected,connected,won:connected&&!adjacent.length&&!duplicates.length};
  }
  function initial(level){return {marks:Array(level.values.length).fill(0),history:[],status:'playing'};}
  function change(level,state,i,value){
    if(state.status!=='playing'||!valid(level,i)||![0,1,2].includes(value)||state.marks[i]===value)return state;
    const marks=state.marks.slice();marks[i]=value;
    return {marks,history:[...state.history,{i,previous:state.marks[i]}],status:inspect(level,marks).won?'won':'playing'};
  }
  function undo(state){
    if(!state.history.length)return state;
    const last=state.history[state.history.length-1],marks=state.marks.slice();marks[last.i]=last.previous;
    return {marks,history:state.history.slice(0,-1),status:'playing'};
  }
  // Boolean constraint search. Variables: black 1, white 0. Every identical
  // row/column pair needs >=1 black; each adjacent pair needs >=1 white.
  // Propagate these binary clauses; connectivity is independently checked at
  // complete assignments. Unique-number cells are NOT assumed white.
  function solve(level,forcedIndex=-1,forcedValue=0){
    const n=level.size,N=n*n,links=Array.from({length:N},()=>[]);
    function pair(i,j,v){links[i].push([j,v]);links[j].push([i,v]);}
    for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){
      if(level.values[i]===level.values[j]&&(Math.floor(i/n)===Math.floor(j/n)||i%n===j%n))pair(i,j,1);
      if(neighbors(level,i).includes(j))pair(i,j,0);
    }
    function assign(values,i,v){
      const todo=[[i,v]];
      while(todo.length){const [p,x]=todo.pop();if(values[p]!==-1){if(values[p]!==x)return false;continue;}
        values[p]=x;for(const [q,y] of links[p])if(x!==y)todo.push([q,y]);}
      return true;
    }
    function search(values){
      let next=-1,best=-1;
      for(let i=0;i<N;i++)if(values[i]===-1){
        const score=links[i].filter(([j])=>values[j]===-1).length;
        if(score>best){best=score;next=i;}
      }
      if(next===-1)return inspect(level,values).won?values:null;
      for(const value of [0,1]){const copy=values.slice();if(assign(copy,next,value)){const answer=search(copy);if(answer)return answer;}}
      return null;
    }
    const start=Array(N).fill(-1);
    return forcedIndex!==-1&&(!valid(level,forcedIndex)||![0,1].includes(forcedValue)||!assign(start,forcedIndex,forcedValue))?null:search(start);
  }
  function hint(level,state){
    if(state.status==='won')return null;
    const check=inspect(level,state.marks);
    if(check.adjacent.length)return {cells:check.adjacent[0],text:'Deux cases noires se touchent. L’une doit rester claire.'};
    if(!check.connected)return {cells:check.disconnected,text:'Les cases claires ne communiquent plus. Rouvre un passage orthogonal.'};
    const answer=solve(level);
    if(!answer)return null;
    // Show one forced correction, never alter a mark. Independently search
    // the opposite assignment to verify the statement made to the player.
    const i=state.marks.findIndex((v,p)=>(v===1)!==(answer[p]===1));
    if(i<0||solve(level,i,1-answer[i]))return null;
    const coord='ligne '+(Math.floor(i/level.size)+1)+', colonne '+(i%level.size+1);
    return {cells:[i],text:'Indice : '+coord+'. '+(answer[i]?'Cette case doit être noire':'Cette case doit être claire')+' pour qu’une solution reste possible.'};
  }
  const api=Object.freeze({LEVELS,valid,neighbors,inspect,initial,change,undo,solve,hint});
  if(typeof module==='object'&&module.exports)module.exports=api;else root.CasesRules=api;
})(typeof globalThis==='object'?globalThis:this);
