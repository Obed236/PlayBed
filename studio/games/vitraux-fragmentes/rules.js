(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.VitrauxFragmentes=api;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const symbols=['Cercle','Triangle','Carré','Losange','Croix'];
  const designs=[
    {name:'La verrière basse',size:3,motif:[0,1,2,3,2,0,1,3,4],a:[0,1,3,6,7],changes:2,order:[2,0,3,1]},
    {name:'Le passage des archets',size:3,motif:[1,3,0,2,4,1,0,2,3],a:[0,2,4,6],changes:2,order:[3,1,2,0]},
    {name:'La galerie de pierre',size:4,motif:[0,3,1,2,4,1,0,3,3,0,2,4,2,4,3,1],a:[0,2,5,7,8,11,13,14],changes:2,order:[0,3,1,2]},
    {name:'La rose du matin',size:4,motif:[3,0,2,4,1,2,3,0,0,4,1,3,2,1,4,0],a:[1,2,4,7,9,10,12,15],changes:1,order:[2,1,0,3]},
    {name:'Les cinq piliers',size:5,motif:[1,2,0,4,3,3,4,1,0,2,0,3,4,2,1,2,0,3,1,4,4,1,2,3,0],a:[0,2,4,6,8,10,12,14,16,18,20,22,24],changes:1,order:[1,0,3,2]},
    {name:'Le jardin de verre',size:5,motif:[4,0,2,1,3,1,3,4,2,0,2,4,1,0,3,0,2,3,4,1,3,1,0,2,4],a:[0,1,5,7,9,11,12,13,15,17,19,23],changes:1,order:[3,2,1,0]}
  ];
  function build(d,index){
    const maskA=new Set(d.a),maskB=d.motif.map((_,i)=>i).filter(i=>!maskA.has(i));
    function modified(cells,phase){
      const m=d.motif.slice();
      for(let j=0;j<d.changes;j++){
        const cell=cells[(index*3+phase+j*2)%cells.length];
        m[cell]=(m[cell]+1+((index+phase+j)%4))%symbols.length;
      }
      return m;
    }
    const a=modified(d.a,1),b=modified(maskB,2),both=a.map((v,i)=>maskA.has(i)?v:b[i]);
    return {name:d.name,size:d.size,views:[
      d.motif.map((v,i)=>maskA.has(i)?v:null),
      d.motif.map((v,i)=>maskA.has(i)?null:v)
    ],choices:d.order.map(i=>[d.motif.slice(),a,b,both][i])};
  }
  const levels=designs.map(build);
  const matches=(view,candidate)=>view.length===candidate.length&&view.every((v,i)=>v===null||candidate[i]===v);
  function compatible(level,choice){return level.views.every(view=>matches(view,level.choices[choice]||[]));}
  function initial(random=Math.random){
    // Fresh independent display order for every level and replay; the underlying puzzles stay fixed.
    const orders=levels.map(()=>{
      const order=[0,1,2,3];
      for(let i=order.length-1;i>0;i--){
        const j=Math.floor(random()*(i+1));[order[i],order[j]]=[order[j],order[i]];
      }
      return order;
    });
    return {index:0,orders,selected:null,rejected:[],scores:[],won:false,finished:false};
  }
  function choose(s,index){
    if(s.won||s.finished||!Number.isInteger(index)||index<0||index>=4||s.rejected.includes(index))return s;
    return {...s,selected:index};
  }
  function submit(s){
    if(s.won||s.finished||s.selected===null)return s;
    if(compatible(levels[s.index],s.orders[s.index][s.selected]))return {...s,won:true,scores:[...s.scores,100-25*s.rejected.length]};
    return {...s,rejected:[...s.rejected,s.selected],selected:null};
  }
  function next(s){
    if(!s.won||s.finished)return s;
    if(s.index===levels.length-1)return {...s,finished:true};
    return {...s,index:s.index+1,selected:null,rejected:[],won:false};
  }
  const score=s=>s.scores.reduce((a,b)=>a+b,0);
  return {symbols,levels,matches,compatible,initial,choose,submit,next,score};
});
