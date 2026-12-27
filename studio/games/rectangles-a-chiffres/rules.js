(function(root){
  'use strict';
  const LEVELS=Object.freeze([
    [4,'Premiers traits',[[3,2],[11,2],[12,4],[13,4],[14,4]]],
    [4,'Coins croisés',[[2,2],[3,4],[4,2],[9,6],[12,2]]],
    [5,'La grande place',[[0,3],[3,2],[6,2],[8,2],[12,4],[14,4],[15,8]]],
    [5,'Le plan morcelé',[[1,2],[3,3],[4,3],[6,2],[17,4],[19,2],[20,5],[22,2],[24,2]]],
    [6,'Les longues parcelles',[[5,2],[8,12],[17,4],[19,6],[24,4],[27,4],[32,4]]],
    [6,'Dernier quartier',[[1,3],[4,3],[6,3],[9,3],[17,6],[18,2],[21,4],[29,12]]]
  ].map(([size,name,clues])=>Object.freeze({size,name,clues:Object.freeze(clues.map(pair=>Object.freeze(pair)))})));
  function validCell(level,p){return Number.isInteger(p)&&p>=0&&p<level.size*level.size;}
  function rectangle(level,a,b){
    if(!validCell(level,a)||!validCell(level,b))return null;
    const n=level.size,r0=Math.min(Math.floor(a/n),Math.floor(b/n)),r1=Math.max(Math.floor(a/n),Math.floor(b/n)),c0=Math.min(a%n,b%n),c1=Math.max(a%n,b%n),cells=[];
    for(let r=r0;r<=r1;r++)for(let c=c0;c<=c1;c++)cells.push(r*n+c);
    return {a:r0*n+c0,b:r1*n+c1,cells};
  }
  function examine(level,placed,a,b){
    const rect=rectangle(level,a,b);
    if(!rect)return {ok:false,reason:'case'};
    const clues=level.clues.filter(([p])=>rect.cells.includes(p));
    if(clues.length!==1)return {ok:false,reason:'indice',rect};
    if(rect.cells.length!==clues[0][1])return {ok:false,reason:'aire',rect,expected:clues[0][1]};
    if(placed.some(p=>p.cells.some(c=>rect.cells.includes(c))))return {ok:false,reason:'chevauchement',rect};
    return {ok:true,rect:{...rect,clue:clues[0][0]}};
  }
  function options(level){
    const all=[];
    for(let a=0;a<level.size**2;a++)for(let b=a;b<level.size**2;b++){
      if(a%level.size>b%level.size)continue;
      const test=examine(level,[],a,b);if(test.ok)all.push(test.rect);
    }
    return all;
  }
  function solution(level,placed){
    const all=options(level),covered=new Set(placed.flatMap(p=>p.cells));
    function search(used,rest){
      if(used.size===level.size**2)return rest;
      let best=null;
      for(let cell=0;cell<level.size**2;cell++)if(!used.has(cell)){
        const fits=all.filter(p=>p.cells.includes(cell)&&p.cells.every(c=>!used.has(c)));
        if(!fits.length)return null;
        if(best===null||fits.length<best.length)best=fits;
      }
      for(const p of best){const found=search(new Set([...used,...p.cells]),[...rest,p]);if(found!==null)return found;}
      return null;
    }
    return search(covered,[]);
  }
  function initial(){return {placed:[],status:'playing'};}
  function place(level,state,a,b){
    if(state.status!=='playing')return {ok:false,reason:'termine',state};
    const test=examine(level,state.placed,a,b);if(!test.ok)return {...test,state};
    const placed=[...state.placed,test.rect],status=placed.reduce((sum,p)=>sum+p.cells.length,0)===level.size**2?'won':'playing';
    return {ok:true,state:{placed,status},rect:test.rect};
  }
  function undo(state){return state.placed.length?{placed:state.placed.slice(0,-1),status:'playing'}:state;}
  const api=Object.freeze({LEVELS,rectangle,examine,options,solution,initial,place,undo,validCell});
  if(typeof module==='object'&&module.exports)module.exports=api;else root.RectangleRules=api;
})(typeof globalThis==='object'?globalThis:this);
