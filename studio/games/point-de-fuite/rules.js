(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports) module.exports=api;
  else root.PointDeFuite=api;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const W=640,H=420;
  const levels=[
    {name:'La galerie',target:[294,196],anchors:[[0,36],[0,113],[0,330],[0,404],[640,36],[640,113],[640,330],[640,404]],reach:.53},
    {name:'Le passage',target:[240,170],anchors:[[0,8],[0,158],[0,390],[115,420],[640,0],[640,130],[640,330],[520,420]],reach:.49},
    {name:'Les quais',target:[412,254],anchors:[[0,26],[0,80],[0,350],[95,420],[640,28],[640,84],[640,360],[560,420]],reach:.45},
    {name:'Les verrières',target:[365,126],anchors:[[0,0],[112,0],[0,340],[0,417],[640,0],[530,0],[640,340],[630,420]],reach:.42},
    {name:'Les arcades',target:[186,282],anchors:[[0,30],[0,101],[0,379],[160,420],[640,25],[640,125],[640,330],[450,420]],reach:.37},
    {name:'La cité',target:[468,176],anchors:[[0,21],[128,0],[0,345],[230,420],[640,0],[640,118],[640,375],[510,420]],reach:.31}
  ];
  const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
  function point(x,y){return [clamp(Number.isFinite(x)?x:W/2,0,W),clamp(Number.isFinite(y)?y:H/2,0,H)];}
  function lerp(a,b,t){return [a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];}
  function segments(level){
    return level.anchors.map((a,i)=>({from:lerp(a,level.target,.025),to:lerp(a,level.target,level.reach-(i%3)*.035),group:i%4}));
  }
  function evaluate(level,marker){
    const p=point(...marker);
    const distance=Math.hypot(p[0]-level.target[0],p[1]-level.target[1]);
    return {distance,score:Math.max(0,100-Math.round(distance*1.35))};
  }
  function initial(){return {index:0,marker:[W/2,H/2],results:[],revealed:false,finished:false};}
  function move(state,x,y){return state.revealed||state.finished?state:{...state,marker:point(x,y)};}
  function submit(state){
    if(state.revealed||state.finished) return state;
    return {...state,revealed:true,results:[...state.results,evaluate(levels[state.index],state.marker)]};
  }
  function next(state){
    if(!state.revealed||state.finished) return state;
    if(state.index===levels.length-1) return {...state,finished:true};
    return {...state,index:state.index+1,marker:[W/2,H/2],revealed:false};
  }
  const total=state=>state.results.reduce((sum,r)=>sum+r.score,0);
  return {W,H,levels,point,segments,evaluate,initial,move,submit,next,total};
});
